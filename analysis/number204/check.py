"""Сверка трёх кадров и проверка гипотез об открытом тексте. Python 3, Pillow, NumPy.
Локальный запуск без сети: python analysis/number204/check.py
С ключом --online обновляет только статусы YouTube oEmbed по полученным строкам.
"""
from pathlib import Path
from collections import Counter
from fractions import Fraction
from datetime import datetime, timezone, timedelta
from urllib.request import urlopen
from urllib.error import HTTPError,URLError
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import quote
import argparse
import json
import re
import runpy

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1]
INTRO = runpy.run_path(str(HERE.parent / 'chat' / 'count204.py'))
SIX = """Поздравляем!
Вы успешно прошли все испытания
и принимаетесь в нашу организацию
цикада 204 уборщиком!!!!!!
Это был нелегкий путь, и вы достойно
себя проявили, вы вошли в 0.001% людей,
способных решить все загадки и
расшифровать каждое уточняющее сообщение.
В ближайшее время мы свяжемся с вами
и предоставим дальнейшие указания.
До тех пор сохраняйте терпение
и проявляйте бдительность.
Гордитесь собой.
Немногие способны зайти так далеко.
204""".splitlines()
LAST = 'ДО ВСТРЕЧИ ЧЕРЕЗ 100000 ЛЕТ!!!!!!!'
THRESHOLDS = (95, 115, 130, 145)


def measure_grid(path, lines, centers, half_width, required):
    """Проверяем расположение знаков и пробелов независимо от чтения букв."""
    frame = Image.open(path).convert('RGB')
    assert frame.size == (1280,720)
    g = np.asarray(frame)[:,:,1]
    bands = INTRO['runs']((g>120).any(axis=1))
    seen = []
    for threshold in THRESHOLDS:
        mask = g > threshold
        layout = []
        for top,bottom in bands:
            line = ''.join('X' if mask[top:bottom,x-half_width:x+half_width+1].sum()>=required
                           else ' ' for x in centers)
            layout.append(line.rstrip())
        seen.append(layout)
    assert all(layout == seen[0] for layout in seen)
    assert seen[0] == [re.sub(r'[^ ]','X',line) for line in lines]
    return dict(image=path.name,layout=seen[0],bands=bands,
                rows=[row.count('X') for row in seen[0]],total=sum(row.count('X') for row in seen[0]))


def letters(text):
    return ''.join(re.findall('[А-ЯЁа-яё]', text)).upper()


def stats(lines):
    t = ''.join(lines)
    compact = t.replace(' ','')
    abc = letters(t)
    return dict(text=lines, lines=len(lines), tokens=len(' '.join(lines).split()),
                words=len(re.findall('[А-ЯЁа-яё]+', ' '.join(lines))),
                letters=len(abc), digits=sum(c.isdigit() for c in t), bangs=t.count('!'),
                punctuation=sum(not c.isalnum() for c in compact),
                by_line=[len(letters(x)) for x in lines], frequency=dict(sorted(Counter(abc).items())),
                spaces=t.count(' '), with_spaces=len(t), nonspace=len(compact),
                bytes_utf8_nonspace=len(compact.encode('utf-8')))


def blocks(abc):
    step, rem = divmod(len(abc),11)
    assert not rem
    parts = [abc[i:i+step] for i in range(0,len(abc),step)]
    return dict(size=step, first=''.join(row[0] for row in parts),
                last=''.join(row[-1] for row in parts),
                diagonal=''.join(row[i] for i,row in enumerate(parts)))


def extract(rows, seven):
    # Строки с данными, без заголовков. Работаем только с видимыми знаками.
    def indexes(n):
        return {
            'nonspace': len(n.replace(' ', '')),
            'letters': sum(c.isalpha() for c in n),
            'units': len(n.split()),
            'words': len(re.findall('[А-ЯЁ]+', n)),
            'spaces_included': len(n),
            'no_bangs': len(n.rstrip('!'))
        }
    vectors = {key: [indexes(line)[key] for line in seven] for key in indexes(seven[0])}
    sizes = [len(w) for w in re.findall('[А-ЯЁ]+', ' '.join(seven))]
    # Две простые раскладки 33 слов, по три слова на строку или на столбец.
    vectors['triples'] = [sum(sizes[i:i+3]) for i in range(0,len(sizes),3)]
    vectors['thirds'] = [sum(sizes[i::11]) for i in range(11)]
    vectors['diagonal'] = list(range(1,12))
    results = {}
    for key, ns in vectors.items():
        assert len(ns) == len(rows) == 11
        over = [j+1 for j,(n,s) in enumerate(zip(ns,rows)) if n>len(s)]
        record = dict(positions=ns, outside=over)
        if not over:
            for side, sign in [('left',1),('right',-1)]:
                record[side] = ''.join(s[n-1 if sign==1 else -n] for n,s in zip(ns,rows))
        results[key] = record
    return results

def data_rows(path):
    lines = path.read_text(encoding='utf-8').splitlines()
    rows = []
    for head, count in [('n (hex):',4),('Ciphertext:',3),('-----BEGIN PUBLIC KEY-----',4)]:
        start = lines.index(head)+1
        rows.extend(lines[start:start+count])
    assert list(map(len,rows)) == [64]*6+[44]+[64]*3+[24]
    return rows


def check():
    intro = INTRO['TEXT']
    seven = intro + [LAST]
    evidence = BASE / 'evidence'
    grids = {
        'six': measure_grid(HERE/'six-29.png', SIX, np.rint(206+np.arange(49)*21.6).astype(int),6,8),
        'intro': INTRO['measure'](evidence/'end'/'intro.png'),
        'last': measure_grid(evidence/'end'/'last.png', [LAST], np.arange(62,1280,35),8,20)
    }
    texts = dict(six=stats(SIX), intro=stats(intro), last=stats([LAST]), seven=stats(seven))
    for k,g in grids.items():
        assert g['total'] == texts[k]['nonspace']
    a,b = letters(''.join(SIX)), letters(''.join(seven))
    s = ''.join(intro).replace(' ','')
    p = s.index('ЗЛАМЫВАТЬ')
    before_bangs = s.rstrip('!')
    raw = s.encode('utf-8')
    splits = [i for i in range(33,len(raw),33) if (raw[i]&192)==128]
    six = ''.join(SIX)
    mark = {k:v[203] for k,v in dict(nonspace=six.replace(' ',''),with_spaces=six,
                                     letters=a,lines_joined_by_one_space=' '.join(SIX)).items()}
    fraction = Fraction(re.search(r'(\d+\.\d+)%',six)[1])/100
    years = int(re.search('[0-9]+', LAST)[0])
    rows = (HERE.parent/'house-bits.txt').read_text(encoding='ascii').splitlines()
    assert len(rows)==22 and all(re.fullmatch('[01]{64}',row) for row in rows)
    house = b''.join(int(row,2).to_bytes(8,'big') for row in rows)
    assert fraction == Fraction(1,years)
    assert len(a)==2*len(b) and len(b)==len(house)
    assert len(s)==204 and len(s)-len(before_bangs)==texts['seven']['words']==33
    assert 2*len(letters(s))+sum(not c.isalpha() for c in s)==len(raw)
    compare = {
        'one_in':fraction.denominator,'years':years,'intro_before_bangs':len(before_bangs),
        'last_run':len(s)-len(before_bangs), 'missing_V_position_1_based':p+1,
        'with_V':stats([line.replace('ЗЛАМЫВАТЬ','ВЗЛАМЫВАТЬ') for line in intro]),
        'split_utf8_at_byte_offsets':splits,'six_position_204':mark,
        'house_bytes':len(house),'house_text':house.decode('utf-8'),
        'missing_for_selection':dict(Counter(b)-Counter(a)),
        'matches_out_of_176':{key:sum(u==v for u,v in zip(part,b))
                               for key,part in [('odd',a[::2]),('even',a[1::2]),
                                                ('first_half',a[:len(b)]),('second_half',a[len(b):])]},
        'blocks_six':blocks(a), 'blocks_seven':blocks(b)
    }
    printed = data_rows(evidence/'rsa-end.txt')
    payload = ''.join(printed[4:7])
    assert payload.endswith('=') and len(payload.rstrip('='))==len(before_bangs)
    compare['base64_screen'] = dict(length=len(payload), unpadded=len(payload.rstrip('=')),
                                    unpadded_lines=[len(x.rstrip('=')) for x in printed[4:7]])
    return dict(thresholds=THRESHOLDS,grids=grids,counts=texts,comparison=compare,
                data_row_lengths=list(map(len,printed)),readings=extract(printed,seven))


def lookup(key):
    url='https://www.youtube.com/oembed?format=json&url='+quote('https://www.youtube.com/watch?v='+key,safe='')
    try:
        with urlopen(url,timeout=12) as res:
            data=json.load(res)
            return dict(id=key,endpoint=url,status=res.status,title=data.get('title'),author=data.get('author_name'))
    except HTTPError as exc:
        return dict(id=key,endpoint=url,status=exc.code)
    except URLError as exc:
        return dict(id=key,error=str(exc))
def verify(ids):
    with ThreadPoolExecutor(max_workers=4) as pool:
        return list(pool.map(lookup,dict.fromkeys(ids)))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--online',action='store_true',help='Проверить строки через YouTube oEmbed')
    opts=parser.parse_args()
    result=check()
    for k,t in result['counts'].items():
        print(k, 'знаки', t['nonspace'], 'буквы', t['letters'], 'слова', t['words'])
    def save(name,data):
        (HERE/name).write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    save('check.json',result)
    ids=['mPEs-TdmdQk']+[r[side] for r in result['readings'].values() if not r['outside']
                         for side in ['left','right']]
    if opts.online:
        x = verify(ids)
        if x[0].get('status')!=200 or any('error' in item for item in x):
            raise RuntimeError('Сетевая проверка не завершена. Старые данные сохранены.')
        date = datetime.now(timezone(timedelta(hours=7))).date().isoformat()
        save('youtube.json',dict(checked=date,results=x))
    if (HERE/'youtube.json').exists():
        data=json.loads((HERE/'youtube.json').read_text(encoding='utf-8'))
        assert [x['id'] for x in data['results']]==list(dict.fromkeys(ids))
        print(data['checked'], Counter(x['status'] for x in data['results']))
