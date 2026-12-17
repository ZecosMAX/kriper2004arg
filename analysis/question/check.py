"""Сверка дорожки «?» с записью экрана №7459. Python 3, NumPy, FFmpeg."""
import argparse
import hashlib
import json
import subprocess
from pathlib import Path

import numpy as np

SR = 48000
HUM = [(3.30, 3.80), (4.25, 4.95), (5.15, 6.25), (6.60, 7.80)]
BEEPS = [(0.25, 2.70), (8.30, 9.55)]


def read(path, ffmpeg):
    raw = subprocess.check_output([ffmpeg, "-v", "error", "-i", str(path),
                                   "-vn", "-ar", str(SR), "-ac", "2",
                                   "-f", "f32le", "-"])
    return np.frombuffer(raw, "<f4").reshape(-1, 2).mean(axis=1, dtype=float)


def clip(x, a, b):
    return x[round(a * SR):round(b * SR)]


def compare(x, y):
    """Корреляция с вычитанием локальных средних. Все полные сдвиги."""
    m = len(y)
    if m > len(x) or not np.std(y):
        raise ValueError("Нужны полная дорожка и фрагмент с ненулевой дисперсией")
    n = 1 << (len(x) + m - 2).bit_length()
    y = y - y.mean()
    dots = np.fft.irfft(np.fft.rfft(x, n) * np.fft.rfft(y[::-1], n), n)[m-1:len(x)]
    s = np.r_[0., np.cumsum(x)]
    q = np.r_[0., np.cumsum(x*x)]
    var = q[m:] - q[:-m] - (s[m:] - s[:-m])**2 / m
    den = np.sqrt(np.maximum(0., var) * np.sum(y*y))
    r = np.divide(dots, den, out=np.zeros_like(dots), where=var > 1e-10)
    i = int(np.argmax(abs(r)))
    far = abs(np.arange(len(r)) - i) > SR // 4
    return dict(start_s=round(i / SR, 6), r=round(float(r[i]), 6),
                alternative_abs_r=round(float(np.max(abs(r[far]), initial=0)), 6))


def peak(y, low=0, high=24000):
    amp = abs(np.fft.rfft(y * np.hanning(len(y))))
    freq = np.fft.rfftfreq(len(y), 1 / SR)
    return round(float(freq[np.argmax(np.where((freq >= low) & (freq <= high), amp, 0))]), 2)


def pulses(y):
    # Неперекрывающиеся окна по 2 мс. Первая и последняя посылки могут быть обрезаны.
    rms = np.sqrt(np.mean(y.reshape(-1, SR // 500)**2, axis=1))
    edges = np.flatnonzero(np.diff(np.r_[False, rms > .08, False])).reshape(-1, 2)
    return [int((b - a) * 2) for a, b in edges if b - a >= 6]


def measure(args):
    x, z = (read(p, args.ffmpeg) for p in (args.original, args.screen))
    d = dict(sample_rate=SR, sha256={k: hashlib.sha256(path.read_bytes()).hexdigest()
             for k, path in (("youtube_251", args.original), ("telegram_7459", args.screen))},
             seconds=[len(x)/SR, len(z)/SR], windows=[])
    for a, b in sorted(HUM + BEEPS):
        y = clip(z, a, b)
        row = dict(screen_s=[a, b], **compare(x, y))
        if (a, b) in BEEPS:
            row.update(peak_hz=peak(y), pulses_ms=pulses(y))
        d["windows"].append(row)
    if args.first:
        first = read(args.first, args.ffmpeg)
        d["start_video"] = dict(sha256=hashlib.sha256(args.first.read_bytes()).hexdigest(),
                                band_hz=[400, 10000], seconds=[3, 9],
                                one_second_peaks_hz=[peak(clip(first, i, i+1), 400, 10000)
                                                     for i in range(3, 9)])
    return d


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("original", type=Path, help="Оригинальная дорожка JpeMDfj9VTc, Opus 251")
    parser.add_argument("screen", type=Path, help="Запись экрана t.me/kripershifer/7459, MP4")
    parser.add_argument("--first", type=Path, help="Русская дорожка LXYMa45krME для сравнения")
    parser.add_argument("--ffmpeg", default="ffmpeg")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = json.dumps(measure(args), ensure_ascii=False, indent=2)
    if args.output:
        args.output.write_text(result + "\n", encoding="utf-8")
    print(result)
