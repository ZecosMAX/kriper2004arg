"""Подсчёт двух серий звуков и проверка движения в лесу из «0 0»."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

import numpy as np

SR = 48000
FPS = 30
BANDS = {'high': (9600, 11200), 'hits': (1700, 3600)}
REFERENCE = [130.42, 131.86, 133.30, 134.69, 136.11, 137.54, 138.96, 140.35]


def sound(ff, path):
    raw = subprocess.check_output([ff, '-v', 'error', '-i', str(path), '-vn', '-ac', '2',
                                   '-ar', str(SR), '-f', 'f32le', '-'])
    x = np.frombuffer(raw, '<f4').reshape(-1, 2)[SR*129:SR*142].astype(float)
    if len(x) != SR*13:
        raise ValueError('Ожидался полный звук, включая интервал 129–142 с')
    return {'high': x.mean(1), 'hits': (x[:, 0]-x[:, 1])/2}


def levels(x, band, width):
    n = round(SR*width/1000)
    seg = np.lib.stride_tricks.sliding_window_view(np.pad(x, n//2), n)[::240]
    freq = np.fft.rfftfreq(n, 1/SR)
    use = (freq >= band[0]) & (freq <= band[1])
    mag = abs(np.fft.rfft(seg*np.hanning(n), axis=1)[:, use])
    # С 130 с до 142 с, без двух последних центров у края файла.
    db = 10*np.log10(1e-12+np.sum(mag**2, axis=1))[200:-2]
    return db-db.max()


def peaks(y, drop=10, gap=300):
    indices = []
    for i in np.argsort(-y):
        if y[i] < -drop:
            break
        if all(abs(i-j)*5 >= gap for j in indices):
            indices.append(int(i))
    return np.array(sorted(indices))/200+130


def events(x):
    result = {}
    for key, band in BANDS.items():
        counts = []
        for width in (20, 30, 40):
            y = levels(x[key], band, width)
            for gap in (250, 300, 350, 400):
                for drop in (8, 9, 10, 11, 12):
                    counts.append(len(peaks(y, drop, gap)))
            if width == 30:
                times = peaks(y)
        slope = np.polyfit(np.arange(len(times)), times, 1)[0]
        result[key] = dict(band_hz=band, peaks_s=times.tolist(), count=len(times),
                           period_s=round(float(slope), 6),
                           sensitivity={str(k): counts.count(k) for k in sorted(set(counts))})
    return result


def frame_diff(ff, video):
    # Вход 1280 × 720, 30 кадров/с, без пересчёта частоты.
    cmd = [ff, '-v', 'error', '-ss', '130', '-i', str(video), '-an', '-vf', 'format=gray',
           '-fps_mode', 'passthrough', '-f', 'rawvideo', '-']
    with subprocess.Popen(cmd, stdout=subprocess.PIPE) as proc:
        rows, prev = [], None
        while True:
            buf = proc.stdout.read(1280*720)
            if not buf:
                break
            frame = np.frombuffer(buf, np.uint8)
            rows.append(0. if prev is None else float(abs(frame.astype(np.int16)-prev).mean()))
            prev = frame
        if proc.wait() or len(rows) != 360:
            raise ValueError("Нужны последние 360 кадров из 720p30")
    return np.array(rows)


def maxima(y):
    return np.where((y[1:-1] > y[:-2]) & (y[1:-1] > y[2:]))[0]+1


def smooth(y, sigma):
    g = np.exp(-.5*(np.arange(-24, 25)/sigma)**2)
    return np.convolve(y, g/g.sum(), 'same')


def movement(y, high):
    near = np.rint((np.array(REFERENCE)-130)*FPS).astype(int)
    matched = [j+1 for j, k in enumerate(near) if k in maxima(y)]
    counts = {str(n): len(maxima(smooth(y, n))) for n in (4, 5, 6, 7)}
    t = 130+maxima(smooth(y, 6))/FPS
    return dict(raw_peak_count=len(maxima(y)), raw_at_reference=matched,
                smoothed_counts_by_sigma_frames=counts, smoothed_peaks_s=t.round(5).tolist(),
                delta_vs_high_ms=np.rint((t-high)*1000).astype(int).tolist()
                if len(t) == len(high) else None)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('opus', 'h264', 'vp9'):
        parser.add_argument(key, type=Path)
    parser.add_argument('--ffmpeg', default='ffmpeg')
    args = parser.parse_args()
    res = dict(sha256={k: hashlib.sha256(getattr(args, k).read_bytes()).hexdigest()
                       for k in ('opus', 'h264', 'vp9')}, reference_s=REFERENCE)
    res.update(events(sound(args.ffmpeg, args.opus)))
    for k in ('h264', 'vp9'):
        res[k] = movement(frame_diff(args.ffmpeg, getattr(args, k)), res['high']['peaks_s'])
    print(json.dumps(res, indent=2))
