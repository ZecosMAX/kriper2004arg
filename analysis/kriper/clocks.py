"""Измерить два циферблата в H.264 640×360, 30 fps. Аргументы: видео, ffmpeg."""
import json
from pathlib import Path
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

out = Path(__file__).resolve().parent
video = sys.argv[1]
ff = sys.argv[2] if len(sys.argv) > 2 else 'ffmpeg'


def crop(t, duration, w, h, x, y):
    raw = subprocess.check_output([
        ff, '-v', 'error', '-ss', str(t), '-i', video, '-t', str(duration),
        '-an', '-vf', f'crop={w}:{h}:{x}:{y}', '-pix_fmt', 'gray',
        '-fps_mode', 'passthrough', '-f', 'rawvideo', '-'])
    return np.frombuffer(raw, np.uint8).reshape(-1, h, w)


clock = crop(0, 10, 180, 22, 0, 0)
visible = np.flatnonzero(clock[:, 3:13, :120].mean((1, 2)) > 2)
assert np.array_equal(visible, np.arange(91, 271))
delta = np.abs(np.diff(clock[visible, 3:13, 88:126].astype(int), axis=0)).sum((1, 2))
repeats = visible[1:][delta < 100]
assert np.array_equal(repeats, np.arange(92, 271, 6))
unique = np.setdiff1d(visible, repeats)

# Проверка цифровой записи глазами по столбцам. Все 150 состояний сохранены.
atlas = Image.new('L', (6 * 164, 25 * 34))
for i, n in enumerate(unique):
    digits = Image.fromarray(clock[n, 3:13, 83:130]).resize((157, 33))
    atlas.paste(digits, (i // 25 * 164, i % 25 * 34))
atlas.point(lambda i: min(255, 2*i)).save(out / 'seconds.png')

faces = crop(41, 7, 300, 300, 170, 30)
hands = faces[:, 30:270, 30:270]


def rays(low, high):
    angle = np.arange(12)[:, None] * np.pi / 6
    radius = np.arange(low, high)
    yy = np.rint(119.5 - np.cos(angle) * radius).astype(int)
    xx = np.rint(119.5 + np.sin(angle) * radius).astype(int)
    return hands[:, yy, xx].mean(2)


long = rays(64, 94)
short = rays(8, 56)
outer = long.argmax(1)
short[np.arange(len(hands)), outer] = 0
inner = np.where(short.max(1) > 105, short.argmax(1), outer)
use = np.flatnonzero(long.max(1) > 125)
assert np.array_equal(use + 1230, np.arange(1262, 1412))
states = {(0, 0): '0', (0, 1): '1', (6, 0): '6'}
s = ''.join(states[inner[i], outer[i]] for i in use)
first, second, digits = [part.split('6') for part in s.strip('6').split('666')]


def read(groups, direction):
    result = ''
    for g in groups:
        pos = next(i for i in range(5)[::direction] if g[i] == g[i+1])
        result += chr(ord('а') + int(g[:pos] + g[pos+1:], 2))
    return result


result = dict(timer_frames=[int(visible[0]), int(visible[-1])],
              repeats=repeats.tolist(), max_repeat_delta=int(delta[delta < 100].max()),
              min_change_delta=int(delta[delta >= 100].min()),
              hands_frames=[int(use[0])+1230, int(use[-1])+1230], symbols=s,
              groups=[first, second, digits],
              left=[read(g, 1) for g in [first, second]],
              right=[read(g, -1) for g in [first, second]],
              number=''.join(str(int(g, 2)) for g in digits),
              unequal_pairs_by_phase=[sum(s[n] != s[n+1] for n in range(i, len(s)-1, 6))
                                      for i in range(6)])
data = json.dumps(result, indent=2, ensure_ascii=False)
(out / 'clocks.json').write_text(data + '\n', encoding='utf-8')
print(data)

page = Image.new('RGB', (1100, 642), '#0c1625')
draw = ImageDraw.Draw(page)


def label(x, y, text, size, color='#f2f6ff'):
    for font in ['segoeuib.ttf', 'DejaVuSans-Bold.ttf']:
        try:
            face = ImageFont.truetype(font, size)
            break
        except OSError:
            continue
    else:
        raise OSError('Нужен Segoe UI или DejaVu Sans')
    draw.text((x, y), text, font=face, fill=color)


teal = '#74e7d0'
label(30, 18, '«0 0»   /   Два способа отсчитывать время', 31)
label(30, 80, '00:03–00:09    На цветных полосах меняются последние цифры', 21, teal)
for i, n in enumerate((91, 181, 270)):
    x = 30 + 355*i
    picture = Image.fromarray(clock[n, :19, :134]).resize((326, 46))
    page.paste(picture.point(lambda v: min(255, v*2)), (x, 134))
    label(x, 187, f'Кадр {n}   ·   {n/30:.3f} с'.replace('.', ','), 18)
label(30, 258, '00:42–00:47    Положения стрелок дают три знака', 21, teal)
for i, (n, symbol) in enumerate([(1266, '0'), (1267, '1'), (1272, '6')]):
    x = 30 + 355*i
    page.paste(Image.fromarray(faces[n-1230]).resize((212, 212)), (x, 308))
    label(x+231, 371, symbol, 47, '#ffce78')
    label(x+50, 528, f'Кадр {n}', 18)
label(30, 590, read(first, 1).upper() + '   ' + read(second, -1).upper() +
      '   ' + result['number'], 27, teal)
page.save(out / 'clocks.png')
