"""Проверка ролика M9PprSmUTlI. Принимает пути к потокам, см. report.md."""
import argparse
import hashlib
import json
import subprocess
from pathlib import Path

import numpy as np


def media(ff, path, *options):
    return subprocess.check_output([ff, '-v', 'error', '-i', str(path), *options, '-'])


def audio(ff, path):
    return np.frombuffer(media(ff, path, '-vn', '-ac', '1', '-ar', '8000', '-f', 'f32le'),
                         '<f4').astype(float)


def frames(ff, path, crop=None):
    vf = (f'crop={crop},' if crop else '') + 'scale=24:18:flags=area,format=gray'
    return np.frombuffer(media(ff, path, '-an', '-vf', vf, '-fps_mode', 'passthrough',
                               '-f', 'rawvideo'), 'uint8').reshape(-1, 24*18)


def normalized(x):
    y = x.astype(np.float32)
    y -= y.mean(axis=1, keepdims=True)
    s = np.linalg.norm(y, axis=1)
    # Почти однотонные кадры не дают надёжной опоры.
    keep = s >= 10 * np.sqrt(y.shape[1])
    return y[keep] / s[keep, None], np.flatnonzero(keep)


def best_frame(a, b):
    x, i = normalized(a)
    y, j = normalized(b)
    score, ix, iy = -2, 0, 0
    for start in range(0, len(x), 512):
        sim = x[start:start+512] @ y.T
        k, l = np.unravel_index(sim.argmax(), sim.shape)
        if sim[k, l] > score:
            score, ix, iy = float(sim[k, l]), int(i[start+k]), int(j[l])
    return dict(kept=[len(i), len(j)], r=round(score, 5),
                five_frame=ix, start_frame=iy, seconds=[round(ix/15, 3), round(iy/30, 3)])


def match(source, sample, exclude=None):
    """Ищет повтор по звуковой волне, вычитая среднее каждого окна."""
    m = len(sample)
    n = 1 << (len(source)+m-2).bit_length()
    y = sample - sample.mean()
    dots = np.fft.irfft(np.fft.rfft(source, n)*np.fft.rfft(y[::-1], n), n)[m-1:len(source)]
    sq = np.r_[0., np.cumsum(source**2)]
    cs = np.r_[0., np.cumsum(source)]
    energy = sq[m:] - sq[:-m] - (cs[m:] - cs[:-m])**2/m
    r = dots / np.sqrt(np.maximum(energy, m*1e-8)*np.sum(y*y))
    if exclude is not None:
        r[max(0, exclude-m):exclude+m] = 0
    k = int(abs(r).argmax())
    return dict(start=round(k/8000, 5), r=round(float(r[k]), 5))


def analyze(files, ff):
    data = dict(sha256={k: hashlib.sha256(f.read_bytes()).hexdigest() for k, f in files.items()})
    a = frames(ff, files['five_video'])
    b = frames(ff, files['start_video'])
    c = frames(ff, files['start_video'], '480:360:80:0')
    data['frame_counts'] = [len(a), len(b)]
    data['full'] = best_frame(a, b)
    data['center'] = best_frame(a, c)
    # Внутренний контроль — один кадр из исходного ролика.
    ctrl = best_frame(a, a[372:373])
    data['control'] = dict(input=372, found=ctrl['five_frame'], r=ctrl['r'])
    # Момент смены флага на чёрный кадр около 2:04.
    section = a[121*15:127*15].astype(float)
    dark = 121*15 + int(section.mean(axis=1).argmin())
    data['dark_frame'] = dict(frame=dark, time=round(dark/15, 5),
                              mean_gray=[float(v.mean()) for v in a[dark-1:dark+3]])
    track = audio(ff, files['five_audio'])
    data['checks'] = []
    for lo, hi in [(123.8, 126.6), (206.5, 210.5)]:
        k = round(lo*8000)
        sample = track[k:round(hi*8000)]
        row = dict(sample=[lo, hi], self_test=match(track, sample),
                   elsewhere=match(track, sample, exclude=k))
        for key in ('start_audio', 'end_audio'):
            row[key] = match(audio(ff, files[key]), sample)
        data['checks'].append(row)
    return data


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    keys = ('five_video', 'five_audio', 'start_video', 'start_audio', 'end_audio')
    for key in keys:
        parser.add_argument(key, type=Path)
    parser.add_argument('--ffmpeg', default='ffmpeg')
    args = parser.parse_args()
    files = {k: getattr(args, k) for k in keys}
    print(json.dumps(analyze(files, args.ffmpeg), indent=2))
