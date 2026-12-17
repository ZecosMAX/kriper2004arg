"""Временная шкала событий, измеренных forest.py. Требуется Pillow."""
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

folder = Path(__file__).resolve().parent
data = json.loads((folder/'forest.json').read_text(encoding='utf-8'))
img = Image.new("RGB", (1480, 615), '#101d30')
d = ImageDraw.Draw(img)


def label(x, y, text, size, color='#edf6ff', bold=False, anchor='lm'):
    f = ImageFont.truetype('arialbd.ttf' if bold else 'arial.ttf', size)
    d.text((x, y), text, fill=color, font=f, anchor=anchor)


def x_at(t):
    return round(269 + (t-130)*96)


ice, green, yellow = '#a8bdd5', '#58e0cb', '#ffcc65'
label(48, 57, 'Что считать в лесу', 40, bold=True)
label(49, 114, '«0 0»   /   последние 12 секунд   /   каждая метка обозначает один максимум', 24, ice)
for t in range(130, 143):
    x = x_at(t)
    label(x, 188, f'2:{t-120}', 19, ice, anchor='mm')
    d.line((x, 215, x, 485), fill='#324460', width=1)
for t in data['high']['peaks_s']:
    x = x_at(t)
    d.rectangle((x-10, 308, x+10, 485), fill='#1d3d4d')
for row, (title, key, color) in enumerate([('Удары', 'hits', yellow), ('Высокие звуки', 'high', green),
                                            ('Кадры H.264', 'h264', '#c4e7ff'), ('Кадры VP9', 'vp9', '#c4e7ff')]):
    y = 247+72*row
    points = data[key]['peaks_s' if row < 2 else 'smoothed_peaks_s']
    label(48, y, title, 21, color)
    label(232, y, str(len(points)), 24, color, True, 'rm')
    d.line((269, y, 1421, y), fill='#405672', width=2)
    for t in points:
        x = x_at(t)
        if row < 2:
            d.rounded_rectangle((x-5, y-18, x+5, y+18), radius=4, fill=color)
        else:
            d.ellipse((x-6, y-6, x+6, y+6), fill=color)
label(48, 535, 'По количеству ударов вдвое больше. По темпу разница меньше — периоды 0,763 и 1,416 с.', 23)
label(48, 576, 'Две нижние строки показывают изменения яркости соседних кадров после сглаживания (σ = 0,2 с).', 21, ice)
img.save(folder/'forest.png')
