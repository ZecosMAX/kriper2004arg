"""Сравнить внешние силуэты обложки «?» и аватара @kriper2004."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps


def silhouette(path, threshold):
    rgb = np.asarray(Image.open(path).convert("RGB"))
    ink = Image.fromarray((rgb.mean(axis=2) < threshold).astype("uint8") * 255)
    border = ImageOps.expand(ink, 1, fill=0)
    ImageDraw.floodfill(border, (0, 0), 127)
    filled = Image.fromarray((np.asarray(border) != 127).astype("uint8") * 255)
    return filled.crop(filled.getbbox())


def iou(a, b):
    return round(float(np.count_nonzero(a & b) / np.count_nonzero(a | b)), 6)


def measure(cover, avatar, threshold):
    shape = silhouette(avatar, threshold)
    a = np.asarray(cover) > 0
    b = np.asarray(shape.resize(cover.size, Image.Resampling.NEAREST)) > 0
    result = {
        "threshold": threshold, "avatar_crop": shape.size,
        "intersection_px": int((a & b).sum()), "union_px": int((a | b).sum()),
        "iou": iou(a, b), "mirrored": iou(a, np.fliplr(b)),
        "upside_down": iou(a, np.flipud(b)), "rotated_180": iou(a, b[::-1, ::-1]),
        "rectangle": iou(a, np.ones_like(b))
    }
    return result, a, b


def render(a, b, score, font, output):
    bg, both, cover, avatar = "#101c2e", "#cee6f2", "#fcaf45", "#33d5bd"
    page = Image.new("RGB", (1190, 586), bg)
    pen = ImageDraw.Draw(page)

    def label(x, y, text, size, color="white"):
        pen.text((x, y), text, font=ImageFont.truetype(font, size), fill=color)

    label(30, 20, "Обложка «?» и аватар Крипера", 34)
    label(938, 21, f"IoU  {100 * score:.2f} %".replace(".", ","), 28, avatar)
    for index, (title, first, second) in enumerate([
        ("Обложка", a, a), ("Аватар", b, b), ("Наложение", a, b)
    ]):
        left = 32 + index * 386
        label(left, 84, title, 23)
        layer = Image.new("RGB", (a.shape[1], a.shape[0]), bg)
        for mask, color in [(first & second, both), (first & ~second, cover), (second & ~first, avatar)]:
            layer.paste(color, mask=Image.fromarray(mask))
        layer.thumbnail((347, 350), Image.Resampling.LANCZOS)
        page.paste(layer, (left, 136))
    for x, name, color in [(32, "Общая площадь", both), (417, "Только обложка", cover),
                           (804, "Только аватар", avatar)]:
        pen.rectangle((x, 520, x + 23, 543), fill=color)
        label(x + 36, 515, name, 22)
    page.save(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("thumbnail", type=Path)
    parser.add_argument("avatar", type=Path)
    parser.add_argument("--figure", type=Path)
    parser.add_argument("--font", default="DejaVuSans.ttf")
    args = parser.parse_args()
    cover = silhouette(args.thumbnail, 128)
    results = []
    for threshold in (160, 175, 185, 195, 205, 215):
        row, x, y = measure(cover, args.avatar, threshold)
        results.append(row)
        if threshold == 185 and args.figure:
            render(x, y, row["iou"], args.font, args.figure)
    print(json.dumps({
        "thumbnail_sha256": hashlib.sha256(args.thumbnail.read_bytes()).hexdigest(),
        "avatar_sha256": hashlib.sha256(args.avatar.read_bytes()).hexdigest(),
        "cover_crop": cover.size, "cover_threshold": 128, "comparisons": results
    }, indent=2))
