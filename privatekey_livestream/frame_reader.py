"""Local, single-image OCR for text typeset in Blue Frame Study.

Import extract_text(size, image) for plain text or read_image(size, image)
for lines and review locations. Pass a PIL image and a pixel size or None.
Run python frame_reader.py [picture.png] [-o result.txt] [--size 32]
Requires numpy and Pillow. No system font installation or network access.
"""
import argparse
from functools import lru_cache
from numbers import Real
from pathlib import Path
import string
import sys

try:
    import numpy as np
    from PIL import Image, ImageFont
except ImportError:
    if __name__ != "__main__":
        raise
    sys.exit("Install the two dependencies with: python -m pip install numpy Pillow")

__all__ = ["extract_text", "read_image", "read_picture"]

FONT = Path(__file__).resolve().with_name("BlueFrameStudy-Regular.otf")
ALPHABET = string.ascii_letters + string.digits + "+/=-"
EM = 32
Reading = tuple[list[str], list[tuple[int, int, int, int]]]


def spans(active):
    """Return pairs of inclusive start and exclusive end coordinates."""
    edges = np.diff(np.r_[False, active, False].astype(np.int8))
    return np.flatnonzero(edges).reshape(-1, 2)


def line_ranges(ink, em):
    rows = (ink > .42).sum(axis=1) >= max(1, round(em * .045))
    merged = []
    for top, end in spans(rows):
        if merged and top - merged[-1][1] <= em * .18:
            merged[-1][1] = end
        else:
            merged.append([top, end])
    for top, end in merged:
        if end - top >= .055 * em:
            yield max(0, top - 3), min(len(ink), end + 3)


def center(profile):
    """Use fractional edge crossings, so half-pixel offsets stay meaningful."""
    p = np.pad(profile, 1)
    level = .485 * p.max()
    lo, hi = np.flatnonzero(p >= level)[[0, -1]]
    left = lo - (p[lo] - level) / max(p[lo] - p[lo - 1], 1e-6)
    right = hi + (p[hi] - level) / max(p[hi] - p[hi + 1], 1e-6)
    return .5 * (left + right) - 1


def feature(a, scale):
    """Sample an isolated letter on a fixed grid without stretching its width."""
    def coords(profile, n):
        t = center(profile) + (np.arange(n) - .5 * (n - 1)) * scale
        i = np.floor(t).astype(int)
        return (i.clip(0, len(profile)-1), (i+1).clip(0, len(profile)-1),
                t-i, (t > -0.5) & (t < len(profile)-0.5))
    x, x1, dx, in_x = coords(a.max(0), 30)
    y, y1, dy, in_y = coords(a.max(1), 38)
    horizontal = (a[:, x] * (1-dx) + a[:, x1] * dx) * in_x
    b = ((1-dy[:, None])*horizontal[y] + dy[:, None]*horizontal[y1]) * in_y[:, None]
    b = np.maximum(b.ravel() - .055*b.max(), 0)
    return (b / max(np.linalg.norm(b), 1e-8)).astype(np.float32)


@lru_cache(maxsize=1)
def references():
    """Render the local typeface with both sharp and soft edge profiles."""
    up = 6
    face = ImageFont.truetype(str(FONT), EM * up)
    banks = []
    for sigma in (.45, 1.31):
        t = np.arange(-4*up, 4*up+1) / up
        weights = np.exp(-.5 * (t/sigma)**2)
        weights /= weights.sum()
        def weighted(v):
            return np.convolve(v, weights, mode="same")
        bank = []
        for ch in ALPHABET:
            m = face.getmask(ch, mode="L")
            a = np.array(m, dtype=float).reshape(m.size[::-1]) / 255.
            a = np.pad(a, 5*up)
            a = np.apply_along_axis(weighted, 0, np.apply_along_axis(weighted, 1, a))
            bank.append(feature(a, up))
        banks.append(bank)
    return np.vstack(banks)


def letter_boxes(line, em):
    projection = line.max(axis=0)
    # A stricter horizontal cut separates letters that almost touch.
    level = .605 * np.percentile(projection[projection > .36], 85)
    boxes = []
    for a, b in spans(projection > level):
        if b-a < max(1, round(.031*em)):
            continue
        if b-a > .88*em:
            # Prefer valleys near the middle of a connected pair.
            s, t = a+int(em*.19), b-int(em*.19)
            cut = s + int(np.argmin(projection[s:t]))
            if projection[cut] < level*1.23:
                boxes.extend([(a, cut), (cut+1, b)])
                continue
        boxes.append((a, b))
    return boxes


def extract_text(size: float | None, image: Image.Image) -> str:
    """Return one string, preserving line breaks without a trailing newline.

    size is the font size in pixels. Use None to estimate it per line.
    The caller retains ownership of image. No text is printed or saved.
    """
    lines, _ = read_image(size, image)
    return "\n".join(lines)


def read_picture(path, size: float | None = None) -> Reading:
    """Read an image file and return the same pair as read_image."""
    with Image.open(path) as image:
        return read_image(size, image)


def read_image(size: float | None, image: Image.Image) -> Reading:
    """Read one PIL image in memory, returning (lines, review_locations).

    Each location is (line, column, x, y). Line and column count from 1.
    Pixel coordinates count from 0, relative to the image's top left.
    A blank or low-contrast image raises ValueError.
    """
    if not isinstance(image, Image.Image):
        raise TypeError("image must be a PIL.Image.Image object")
    if size is not None:
        if isinstance(size, bool) or not isinstance(size, Real):
            raise TypeError("size must be a number in pixels or None")
        if not 10 <= size <= 180:
            raise ValueError("size must be between 10 and 180 pixels")
        size = float(size)
    if not image.width or not image.height:
        raise ValueError("image must have a nonzero width and height")
    if not FONT.is_file():
        raise FileNotFoundError(f"Keep {FONT.name} beside frame_reader.py")
    rgb = np.asarray(image.convert("RGB"), dtype=np.float32)
    background = np.median(rgb[::3, ::3], axis=(0, 1))
    contrast = np.abs(rgb-background)
    peak = np.percentile(contrast, 99.5, axis=(0, 1))
    channel = int(peak.argmax())
    if peak[channel] < 12:
        raise ValueError("Too little contrast. Choose a tighter crop of the text.")
    ink = np.clip(contrast[:, :, channel] / peak[channel], 0, 1.3)
    del rgb, contrast
    recognized, uncertain = [], []
    for start, end in line_ranges(ink, size or EM):
        line = ink[start:end]
        boxes = letter_boxes(line, size or EM)
        if not boxes:
            continue
        em = size
        if em is None:
            heights = []
            for a, b in boxes:
                yy = np.flatnonzero(line[:, a:b].max(1) > .47)
                if len(yy):
                    heights.append(yy[-1]-yy[0]+1)
            if not heights:
                continue
            em = float(np.percentile(heights, 75)) / .765
            if 30 <= em <= 34:
                em = EM
        features = []
        for a, b in boxes:
            part = line[:, max(a-1, 0):b+1]
            features.append(feature(part, em/EM))
        sim = np.vstack(features) @ references().T
        sim = sim.reshape(len(boxes), -1, len(ALPHABET)).max(axis=1)
        out = []
        previous = None
        for (a, b), scores in zip(boxes, sim):
            if previous is not None and a - previous > .255*em:
                out.append(" ")
            previous = b
            runner, best = np.argsort(scores)[-2:]
            if scores[best] < .86 or scores[best]-scores[runner] < .027:
                uncertain.append((len(recognized)+1, len(out)+1, int(a), int(start)))
            out.append(ALPHABET[best] if scores[best] >= .68 else "?")
        recognized.append("".join(out))
    if not recognized:
        raise ValueError("No text lines found. Crop to a uniform background and try again.")
    return recognized, uncertain


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("picture", nargs="?", type=Path)
    parser.add_argument("-o", "--output", type=Path, help="New .txt path")
    parser.add_argument("--size", type=float, help="Font size in pixels, e.g. 32")
    args = parser.parse_args()
    if args.size is not None and not 10 <= args.size <= 180:
        parser.error("--size must be in the range 10 to 180 pixels")
    if not FONT.is_file():
        parser.error(f"Keep {FONT.name} beside this script.")
    if args.picture is None:
        try:
            from tkinter import Tk, filedialog, TclError
        except ImportError:
            parser.error("No Tk file picker. Pass the picture path on the command line.")
        try:
            window = Tk()
        except TclError:
            parser.error("The file picker could not start. Pass the picture path as an argument.")
        window.withdraw()
        selected = filedialog.askopenfilename(title="Select a screenshot of the text",
            filetypes=[("Screenshots", "*.png *.jpg *.jpeg *.bmp *.webp"), ("All files", "*.*")])
        window.destroy()
        if not selected:
            return
        args.picture = Path(selected)
    target = args.output or args.picture.with_suffix(".ocr.txt")
    if target.suffix.lower() != ".txt":
        parser.error("Choose a .txt output name.")
    if not args.output:
        index = 2
        while target.exists():
            target = args.picture.with_suffix(f".ocr-{index}.txt")
            index += 1
    elif target.exists():
        parser.error(f"File already exists: {target}. Choose a new name with -o.")
    lines, flags = read_picture(args.picture, args.size)
    with target.open("x", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines)+"\n")
    print(f"Saved {len(lines)} lines to {target}")
    print(f"Characters to review: {len(flags)}")
    for row, col, x, y in flags:
        print(f"  Line {row}, column {col} (near x={x}, y={y})")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as err:
        sys.exit(f"Could not read the screenshot or save the text: {err}")
