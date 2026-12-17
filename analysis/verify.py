"""Локальная проверка. Нужны Python 3, numpy, Pillow и cryptography.
Сетевых запросов нет. Параметр --pictures обновляет рисунки и таблицу битов.
"""
import base64
import csv
import hashlib
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from cryptography.hazmat.primitives import serialization

HERE = Path(__file__).resolve().parent
EVIDENCE = HERE.parent / 'evidence'
PICTURES = '--pictures' in sys.argv


def frame(sec):
    return Image.open(HERE / 'frames' / f'{sec}.jpg').convert('RGB')


def house():
    # У нуля видна левая стенка, у единицы её нет. Нормируем контраст
    # отдельно для каждой цифры, цвет и яркость зависят от части рисунка.
    a = np.asarray(frame(73), dtype=float).max(axis=2)
    starts = [round(y * 720 / 22) for y in range(22)]
    cells = np.stack([a[y:y + 32].reshape(32, 64, 20).transpose(1, 0, 2)
                      for y in starts])
    norm = cells / cells.max(axis=(2, 3), keepdims=True)
    wall = norm[:, :, 10:18, 4:7].mean(axis=(2, 3))
    bits = (wall < .25).astype(np.uint8)
    raw = np.packbits(bits).tobytes()
    print('1:13', bits.shape, 'bytes', len(raw), 'gap',
          wall[bits == 1].max().round(3), wall[bits == 0].min().round(3))
    print(raw.decode('utf-8'))
    assert len(raw) == 176
    if PICTURES:
        rows = [''.join(map(str, row)) for row in bits]
        (HERE / 'house-bits.txt').write_text('\n'.join(rows) + '\n', encoding='ascii')


def riddles():
    # Ручная транскрипция пяти пунктов с 38.jpg и разметки часов из report.md.
    groups = ['Сомневайся', 'Архив молчит о случившемся', 'Остались воспоминания единиц',
              'Рукописи шифровали Еще неизвестным способом',
              'Теперь все очевидно: В архиве нет искомого единства']
    letters = [''.join(w[0] for w in s.split()).upper() for s in groups]
    answer = ''.join(s[i] for i, s in enumerate(letters))
    print('0:38', ''.join(letters), answer, answer[3].lower())
    assert answer == 'СМЕНА'
    ru = 'абвгдежзийклмнопрстуфхцчшщъыьэюя'

    def decode(group, side):
        indexes = range(5) if side == 'left' else reversed(range(5))
        p = next(i for i in indexes if group[i] == group[i+1])
        return ru[int(group[:p] + group[p+1:], 2)]

    a = '010000 011101 000010 000101 100000 100010 001000 110000 110011 001001'
    b = '100000 001011 000111 010000 100001 100010 100000'
    words = [''.join(decode(g, side) for g in s.split())
             for s, side in [(a, 'left'), (b, 'right')]]
    digits = ''.join(str(int(g, 2)) for g in ['00001', '00000'])
    print('0:42', *words, digits)
    assert words == ['инвертируй', 'регистр'] and digits == '10'
    poly = '31245256351636131163511141425623111411152624'
    abc = ru.replace('е', 'её')
    phrase = ''.join(abc[6*(int(x)-1)+int(y)-1] for x, y in zip(poly[::2], poly[1::2]))
    print('2:01', phrase)
    assert phrase == 'лишьперваячастьзагадки'


def components(im, threshold):
    # 8-связность. Пропускаем верхнюю плашку и не ограничиваем поиск по X.
    mask = np.asarray(im)[:, :, 1] > threshold
    mask[:45] = False
    height, width = mask.shape
    groups = []
    for y, x in zip(*np.where(mask)):
        if not mask[y, x]:
            continue
        mask[y, x] = False
        cells = [(x, y)]
        for u, v in cells:
            for j in range(max(v-1, 0), min(v+2, height)):
                for i in range(max(u-1, 0), min(u+2, width)):
                    if mask[j, i]:
                        cells.append((i, j))
                        mask[j, i] = False
        groups.append((len(cells), *map(float, np.mean(cells, axis=0))))
    return sorted(groups, reverse=True)


def stars():
    im = frame(89)
    data = components(im, 150)
    selected = [(x, y) for size, x, y in data if size >= 10]
    print('1:29 areas', [s for s, _, _ in data[:14]])
    print('centers', sorted((round(x, 1), round(y, 1)) for x, y in selected))
    assert len(selected) == 13
    for threshold in range(130, 156, 5):
        check = [(x, y) for size, x, y in components(im, threshold) if size >= 10]
        assert len(check) == 13 and all(min((u-x)**2 + (v-y)**2 for u, v in check) < 2
                                       for x, y in selected)
    print('objects with at least 10 pixels at G > 160:',
          sum(s >= 10 for s, _, _ in components(im, 160)))
    if PICTURES:
        illustrations(im, selected)


def illustrations(im, selected):
    fonts = Path('C:/Windows/Fonts')
    def font(n, bold=False):
        f = fonts / ('segoeuib.ttf' if bold else 'segoeui.ttf')
        return ImageFont.truetype(str(f) if f.exists() else 'DejaVuSans.ttf', n)
    bg, white, muted, teal = '#0C1628', '#F3F7FF', '#B4C7DD', '#70E9CC'
    out = Image.new('RGB', (1200, 720), bg)
    d = ImageDraw.Draw(out)
    d.text((40, 20), 'Как проявляется буква K', white, font(38, True))
    d.text((40, 81), '01:29    /    13 звёзд выделяются по площади светлого пятна', muted, font(24))
    crop = (790, 320, 1150, 620)
    region = im.crop(crop).resize((540, 450), Image.Resampling.NEAREST)
    out.paste(region, (40, 142))
    d.rectangle((620, 142, 1159, 591), fill='#142540')
    for x, y in selected:
        u, v = (x-crop[0]+.5)*1.5, (y-crop[1]+.5)*1.5
        d.ellipse((620+u-6, 142+v-6, 620+u+6, 142+v+6), fill=teal)
    d.text((40, 605), 'Фрагмент исходного кадра', white, font(23, True))
    d.text((620, 605), 'Центры пятен без соединительных линий', white, font(23, True))
    d.text((40, 663), 'По вертикали шаг 36 пикселей. На диагоналях сдвиг вправо на 42 и вверх или вниз на 32.', muted, font(22))
    out.save(HERE / 'stars.png')
    plate = frame(38).crop((185, 190, 1095, 530))
    out = Image.new('RGB', (1040, 645), bg)
    d = ImageDraw.Draw(out)
    d.text((52, 23), 'Пять пунктов дают слово «СМЕНА»', white, font(36, True))
    d.text((52, 85), '00:38    /    Берём слово с тем же номером, что и пункт.', muted, font(24))
    out.paste(plate, (65, 155))
    for x, y in [(289, 224), (451, 264), (886, 304), (345, 384), (289, 464)]:
        x, y = x-120, y-35
        d.rounded_rectangle((x-3, y-4, x+25, y+32), 4, outline='#FFCB61', width=3)
    d.text((52, 520), 'Сомневайся   ·   молчит   ·   единиц   ·   неизвестным   ·   архиве', white, font(26, True))
    d.text((52, 574), '«Четвертая маленькая правда»     →     С М Е Н А     →     н     →     n', teal, font(26, True))
    out.save(HERE / 'smena.png')
    out = Image.new('RGB', (1100, 815), bg)
    d = ImageDraw.Draw(out)
    d.text((54, 25), 'Почему десятым знаком может быть f', white, font(37, True))
    d.text((54, 88), '02:06    /    «первая большая ложь», кириллица', muted, font(24))
    out.paste(frame(126).crop((144, 150, 1136, 565)), (54, 142))
    d.text((54, 590), 'Квазимодо   →   «квази»   →   квазичастица   →   фонон', teal, font(30, True))
    d.text((54, 656), '«Фонон» даёт Ф. Часы просят сменить регистр на позиции 10.', white, font(25))
    d.text((54, 699), 'Получаем ф и записываем латиницей как f.', white, font(25))
    d.text((54, 756), 'Версия согласуется с ранним комментарием «ФОНОНЫ». Подтверждения автора нет.', muted, font(22))
    out.save(HERE / 'cuts-detail.png')


def rsa_frame():
    src = (EVIDENCE / 'rsa-end.txt').read_text(encoding='utf-8')
    n = int(''.join(src.split('n (hex):')[1].split('Ciphertext:')[0].split()), 16)
    pem = src[src.index('-----BEGIN PUBLIC KEY-----'):].encode()
    key = serialization.load_pem_public_key(pem)
    assert (key.public_numbers().n, key.public_numbers().e) == (n, 65537)
    der = key.public_bytes(serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo)
    s = ''.join(src.split('Ciphertext:')[1].split('-----BEGIN')[0].split())
    ct = base64.b64decode(s, validate=True)
    assert n.bit_length() == 1024 and len(ct) == 128 and int.from_bytes(ct, 'big') < n
    print('SHA256 (key DER)', hashlib.sha256(der).hexdigest())
    print('SHA256 (ciphertext bytes)', hashlib.sha256(ct).hexdigest())
    with (EVIDENCE / 'frames-end.csv').open(encoding='utf-8') as f:
        rows = list(csv.DictReader(f))
    assert [int(r['# frame']) for r in rows] == list(range(1799))
    top = sorted(rows, key=lambda x: float(x['meanDelta']), reverse=True)[:3]
    print('meanDelta', [(r['# frame'], r['meanDelta']) for r in top])
    middle = rows[651:1500]
    peaks = sorted(int(r['# frame']) for r in
                   sorted(middle, key=lambda x: float(x['meanDelta']), reverse=True)[:5])
    print('top 5 inside RSA screen', peaks, 'pixels over 45:',
          sum(int(r['over45']) for r in middle))
    assert peaks == [696, 870, 1044, 1218, 1392]


if __name__ == '__main__':
    riddles()
    house()
    stars()
    rsa_frame()
