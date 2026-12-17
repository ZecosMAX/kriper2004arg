"""Подсчёт занятых знакомест на первом экране «конца». Python 3, Pillow и NumPy.
Без аргументов нужен только файл evidence/end/intro.png.
Дополнительные аргументы — PNG с тем же кадром 1280×720, включая отдельный канал Y.
"""
from pathlib import Path
import sys
import json
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
FRAME = HERE.parents[1] / 'evidence' / 'end' / 'intro.png'
TEXT = [
    "БЛЯТЬ ДА ТЫ ЗАЕБАЛ!",
    "ТЕБЯ УЖЕ ПРИНЯЛИ В ЦИКАДУ",
    "ХВАТИТ ДАЛЬШЕ ЗЛАМЫВАТЬ",
    "УГОМОНИСЬ!!!!!!!",
    "КОРОЧЕ ВСЕ Я УСТАЛ",
    "ДАЛЬШЕ ШИФР КОТОРЫЙ ТОЛЬКО",
    "КВАНТОВЫЙ КОМПЬЮТЕР РАСШИФРУЕТ",
    "ЧЕРЕЗ 9999 ЛЕТ",
    "ШУТКИ КОНЧИЛИСЬ",
    "ЧУВАК!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!"
]


def runs(signal):
    edges = np.flatnonzero(np.diff(np.r_[0, signal, 0]))
    return [(int(a), int(b)) for a, b in edges.reshape(-1, 2)]


def measure(path):
    frame = Image.open(path)
    assert frame.size == (1280, 720)
    channel = np.array(frame if frame.mode == 'L' else frame.convert('RGB').getchannel('G'))
    # Шаг по центрам повторяющихся ! после слова ЧУВАК. Разделяем их
    # по пустым столбцам, не задавая число повторов вручную.
    base = channel > 135
    y0, y1 = runs(base.any(axis=1))[-1]
    bangs = [(l+r-1)/2 for l, r in runs(base[y0:y1].any(axis=0)) if l > 166]
    pitch = float(np.median(np.diff(bangs, n=1)))
    fit_step = float(np.polyfit(np.arange(len(bangs)), bangs, 1)[0])
    # Верхние строки начинаются около x=57. Поля +/-7 пикселей
    # исключают соседние буквы, даже если засечки соприкасаются.
    observations = []
    for threshold in (95, 115, 130, 145):
        mask = channel > threshold
        bands = runs(mask.any(axis=1))
        for step in (pitch, fit_step):
            centers = np.rint(np.arange(66, 1272, step)).astype(int)
            layout = []
            for top, bottom in bands:
                line = ''.join('X' if mask[top:bottom, x-7:x+8].sum() > 20 else ' '
                               for x in centers)
                layout.append(line.rstrip())
            observations.append(layout)
    assert all(layout == observations[0] for layout in observations)
    layout = observations[0]
    # Сравнение с ручной транскрипцией происходит только после измерения.
    assert layout == [''.join(' ' if c == ' ' else 'X' for c in line) for line in TEXT]
    counts = [row.count('X') for row in layout]
    return dict(image=path.name, step_px=round(fit_step, 4), last_line_bangs=len(bangs),
                layout=layout, rows=counts, total=sum(counts), with_spaces=sum(map(len,layout)),
                spaces=sum(row.count(' ') for row in layout), bands=bands)


def figure(data):
    src = Image.open(FRAME).convert('RGB')
    out = Image.new('RGB', (1256, 780), '#0c182b')
    draw = ImageDraw.Draw(out)
    def font(n, bold=False):
        for face in (('segoeuib.ttf', 'DejaVuSans-Bold.ttf') if bold else ('segoeui.ttf', 'DejaVuSans.ttf')):
            try:
                return ImageFont.truetype(face, n)
            except OSError:
                continue
        raise RuntimeError('Для иллюстрации нужны Segoe UI или DejaVu Sans')
    white, teal, grey, amber = '#f2f6fd', '#76ead2', '#b5c7dc', '#ffcf7f'
    def label(x,y,s,n,color=white,b=False,anchor='lm'):
        draw.text((x,y),s,font=font(n,b),fill=color,anchor=anchor)
    label(32,38,'КРИПЕР 2004    /    «КОНЕЦ»    /    КАДР 649',18,teal,True)
    label(32,90,'Сколько знаков на экране перед RSA',37,white,True)
    label(1018,131,'В строке',18,grey,False,'rm')
    label(1197,131,'Всего',18,grey,False,'rm')
    total=0
    for j,((top,bottom),s,k) in enumerate(zip(data['bands'],data['layout'],data['rows'])):
        y=150+51*j
        out.paste(src.crop((39,top-3,914,top+29)), (30,y))
        for i,m in enumerate(s):
            if m=='X':
                x=round(30+66-39+i*data['step_px'])
                draw.rounded_rectangle((x-8,y+35,x+8,y+39),radius=2,
                                       fill=amber if j==9 and i>=5 else teal)
        total+=k
        label(1018,y+17,str(k),25,white,True,'rm')
        label(1197,y+17,str(total),28,teal if j!=9 else amber,True,'rm')
    draw.line((30,673,1220,673),fill='#334763',width=2)
    label(32,705,'171 знак до последней серии   +   33 восклицательных знака   =   204',28,amber,True)
    label(32,749,'Без пробелов и переносов строк. С пробелами получается 224 знака.',21,grey)
    out.save(HERE/'204.png')


if __name__ == '__main__':
    data = [measure(path) for path in [FRAME, *map(Path,sys.argv[1:])]]
    for obj in data:
        print(obj['image'], obj['rows'], obj['total'], 'last !', obj['last_line_bangs'])
    assert all(d['layout']==data[0]['layout'] for d in data)
    if len(data)>1:
        (HERE/'counts.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    figure(data[0])
