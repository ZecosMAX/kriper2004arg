"""Спектрограмма экрана и сравнение с дорожкой YouTube по данным check.py."""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from check import SR, read


def plot(x, rows, font):
    page = Image.new("RGB", (1440, 780), "#101c2d")
    draw = ImageDraw.Draw(page)

    def label(x, y, s, size=22, color="#eaf3ff", anchor="lt"):
        draw.text((x, y), s, font=ImageFont.truetype(font, size), fill=color, anchor=anchor)

    teal, gold, muted = "#65e2cc", "#ffcb68", "#aac1d9"
    label(56, 38, "В записи экрана слышны обе дорожки", 39)
    label(58, 103, "Telegram №7459   /   17 декабря 2026, 15:24 UTC+7   /   переключение звука в ролике «?»", 22, muted)

    window = 2400
    hop = 120
    frames = np.lib.stride_tricks.sliding_window_view(np.pad(x, window//2), window)[::hop]
    mag = abs(np.fft.rfft(frames * np.hanning(window), axis=1))[:, :61] / (window/4)
    t = np.clip((20*np.log10(1e-8 + mag) + 70)/60, 0, 1)
    palette = np.array([[6, 12, 24], [17, 45, 70], [26, 124, 149], [95, 220, 205], [255, 207, 100]])
    rgb = np.stack([np.interp(t*4, np.arange(5), c) for c in palette.T], axis=-1)
    spec = Image.fromarray(rgb.transpose(1, 0, 2)[::-1].astype("uint8"))
    left, top, width, height = 145, 202, 1230, 232
    pos = lambda sec: left + round(width*sec*SR/len(x))
    page.paste(spec.resize((width, height)), (left, top))
    for f in (0, 300, 600, 900, 1200):
        label(left-14, top+height*(1-f/1200), str(f) + " Гц", 18, gold if f == 600 else muted, "rm")
    for s in range(11):
        label(pos(s), top+height+14, str(s)+" с", 18, muted, "mt")
    for start, end, title, color in [(0.25, 2.7, "Русский", gold), (3.3, 7.8, "Оригинал", teal), (8.3, 9.55, "Русский", gold)]:
        label((pos(start)+pos(end))/2, top-30, title, 21, color, "mm")
        draw.line((pos(start), top-6, pos(end), top-6), fill=color, width=4)

    label(58, 513, "Поиск фрагментов в доступной дорожке YouTube", 28)
    for i, r in enumerate(rows):
        a,b = r["screen_s"]
        px = 55+i*224
        color = gold if "peak_hz" in r else teal
        label(px, 576, f"{a:.2f}–{b:.2f} с".replace(".", ","), 21, muted)
        label(px, 617, f"|r|  {abs(r['r']):.4f}".replace(".", ","), 26, color)
        label(px, 663, "тон 600 Гц" if "peak_hz" in r else f"с {r['start_s']:.3f} с".replace(".", ","), 20)
    label(58, 730, "Чем ближе |r| к единице, тем точнее совпадение. Под каждым совпадением указано его начало на YouTube.", 20, muted)
    return page


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("screen", type=Path)
    parser.add_argument("--ffmpeg", default="ffmpeg")
    parser.add_argument("--font", default="arial.ttf")
    args = parser.parse_args()
    folder = Path(__file__).resolve().parent
    data = json.loads((folder/"audio.json").read_text(encoding="utf-8"))
    plot(read(args.screen, args.ffmpeg), data["windows"], args.font).save(folder/"comparison.png")
