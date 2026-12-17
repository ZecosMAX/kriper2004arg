"""Проверка трёх отрывков Морзе по кадрам записи №7459 и ролика «?»."""
import argparse
import json
import subprocess
from pathlib import Path

import numpy as np


PHRASE = "ПАТОЛОГИЧЕСКАЯ ЛГУНЬЯ ЗНАЕТ СЛИШКОМ МНОГО..."
ABC = dict(zip("АБВГДЕЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯ.",
               (".- -... .-- --. -.. . ...- --.. .. .--- -.- .-.. -- -. --- .--. "
                ".-. ... - ..- ..-. .... -.-. ---. ---- --.- --.-- -.-- -..- "
                "..-.. ..-- .-.- .-.-.-").split()))
UNIT = 0.060
# Разрывы воспроизведения видны на шкале времени и при смене языка.
WINDOWS = [(0.25, 1.34), (1.45, 2.67), (8.30, 9.55)]


def decode(args, path, *options):
    return subprocess.check_output([args.ffmpeg, "-v", "error", "-i", str(path), *options, "-"])


def signal_edges(args):
    raw = decode(args, args.screen, "-vn", "-ac", "1", "-ar", "48000", "-f", "f32le")
    x = np.frombuffer(raw, "<f4")
    x = x[:len(x) // 96 * 96]
    # Амплитуда вблизи 600 Гц, прямоугольное окно 2 мс.
    z = x * np.exp(2j * np.pi * 600 * np.arange(len(x)) / 48000)
    tone = np.abs(z.reshape(-1, 96).mean(axis=1)) > 0.08
    edges = np.flatnonzero(np.diff(np.r_[False, tone, False])).reshape(-1, 2)
    return [(i / 500, (j - i) / 500) for i, j in edges if j - i >= 10]


def vectors(args, source, filters):
    raw = decode(args, source, "-an", "-vf", filters, "-pix_fmt", "rgb24", "-f", "rawvideo")
    images = np.frombuffer(raw, "uint8").reshape(-1, 144, 192, 3)
    # Нижняя шкала плеера, меню и кнопка паузы исключены.
    keep = np.zeros((144, 192), bool)
    keep[25:113:5, ::5] = True
    keep[44:96, 65:128] = False
    pixels = images[:, keep].astype(float)
    centered = (pixels - pixels.mean(axis=1, keepdims=True)).reshape(len(images), -1)
    return centered / np.maximum(np.linalg.norm(centered, axis=1, keepdims=True), 1e-10)


def timeline():
    t = 0
    events = []
    for pos, char in enumerate(PHRASE):
        if char == " ":
            t += 4
            continue
        for symbol in ABC[char]:
            events.append((t, symbol, pos))
            t += 2 if symbol == "." else 4
        t += 2
    return events


def measure(args):
    screen = vectors(args, args.screen, "fps=35,crop=432:324:72:0,scale=192:144:flags=area")
    video = vectors(args, args.video, "fps=49/5")
    matches = screen @ video.T
    best = matches.argmax(axis=1)
    corr = matches.max(axis=1)
    times = np.arange(len(best)) / 35
    edges = signal_edges(args)
    events = timeline()
    rows = []
    for start, end in WINDOWS:
        pulses = [(s, w) for s, w in edges if start <= s < end]
        sample_times, widths = np.array(pulses).T
        use = (times >= start) & (times < end) & (corr >= 0.9)
        offsets = best[use] / 9.8 - times[use]
        offset = np.median(offsets)
        predicted = sample_times + offset
        # Сравниваем с фразой из чата при старте от нуля и при старте от 0,86 с.
        def fit(delay):
            def error(i):
                starts = [tick * UNIT + delay for tick, _, _ in events[i:i + len(pulses)]]
                return float(np.mean(np.abs(starts - predicted)))
            return min((error(i), i) for i in range(len(events) - len(pulses) + 1))

        error, index = fit(0)
        section = events[index:index + len(pulses)]
        code = "".join(symbol for _, symbol, _ in section)
        rows.append({
            "screen_window_s": [start, end],
            "matched_frames": int(use.sum()),
            "frames": int(((times >= start) & (times < end)).sum()),
            "median_offset_s": round(float(offset), 3),
            "observed_ms": (sample_times * 1000).round().astype(int).tolist(),
            "width_ms": (widths * 1000).round().astype(int).tolist(),
            "inferred_video_s": predicted.round(3).tolist(),
            "expected_video_s": [round(tick * UNIT, 3) for tick, _, _ in section],
            "mean_absolute_error_ms": round(error * 1000, 1),
            "error_start_at_086_ms": round(fit(.86)[0] * 1000, 1),
            "letters_touched": PHRASE[section[0][2]:section[-1][2] + 1],
            "observed": "".join("." if w < 0.12 else "-" for w in widths),
            "expected": code,
        })
    return {"hypothesis": PHRASE, "unit_seconds": UNIT, "pulses_in_hypothesis": len(events),
            "pulses_in_recording": sum(len(r["observed"]) for r in rows), "windows": rows}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video", type=Path, help="JpeMDfj9VTc, формат 133")
    parser.add_argument("screen", type=Path, help="Запись из сообщения №7459")
    parser.add_argument("--ffmpeg", default="ffmpeg")
    print(json.dumps(measure(parser.parse_args()), ensure_ascii=False, indent=2))
