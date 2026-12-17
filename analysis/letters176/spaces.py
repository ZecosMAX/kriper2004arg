"""Проверка позиций 11 пробелов по кадрам и открытым надписям.
Запуск без параметров работает локально. --online проверяет строки в YouTube oEmbed.
"""
from pathlib import Path
import sys,re,runpy,json,datetime
from collections import Counter
import numpy as np
from PIL import Image
out=Path(__file__).resolve().parent
analysis=out.parent
lib=runpy.run_path(str(analysis/'number204'/'check.py'))
letters=lib['letters']
A=letters(''.join(lib['SIX']))
B=letters(''.join(lib['INTRO']['TEXT']+[lib['LAST']]))
D=lib['data_rows'](analysis.parent/'evidence'/'rsa-end.txt')
meta=json.loads((out/'youtube.json').read_bytes())['metadata']
first=meta['LXYMa45krME']['title']
last=re.search('[0-9]+',lib['LAST'])[0]
marker=first.replace('\n','')+last
assert first=='0\n0' and marker=='00100000'
# Read binary digits from the wall of the house independently of the text file.
a=np.asarray(Image.open(analysis/'frames'/'73.jpg').convert('RGB')).astype(float).max(axis=-1)
cells=np.stack([a[y:y+32].reshape(32,64,20).transpose(1,0,2) for y in [round(i*720/22) for i in range(22)]])
ink=(cells/cells.max(axis=(2,3),keepdims=True))[:,:,10:18,4:7].mean((2,3))
bits=''.join('1' if v<.25 else '0' for v in ink.ravel())
assert bits==''.join((analysis/'house-bits.txt').read_text(encoding='ascii').split())
h=int(bits,2).to_bytes(176,'big')
t=h.decode('utf-8')
p=[i for i,x in enumerate(h) if x==int(marker,2)]
p14=[i for i,x in enumerate(h) if x<128]
def skip4(seq):
    return [v for i,v in enumerate(seq) if (len(seq)-i)%4]
p5=skip4(p14)
def pick(text,sel):return ''.join(text[i] for i in sel)
def hits(sub):return [m.start() for m in re.finditer('(?='+sub+')',bits)]
assert len(h)==len(B)==176 and len(A)==352 and len(p)==len(D)==len(p5)==11
assert ''.join(skip4('EpqVLMZRup2VRE'))=='EpVLMRupVRE'
assert hits(marker)==[8*i for i in p]
assert t.endswith('далеко') and A.endswith('ДАЛЕКО')
assert (len(t.split()),len(letters(t)),len(p14))==(12,81,14)
def byposition(i):
    return dict(pos=i+1,row=i//8+1,byte_in_row=i%8+1,bit_col=(i%8)*8+1,
                house=chr(h[i]),letter7=B[i],pair6=A[2*i:2*i+2],
                flat=''.join(D[4:7])[i],lf='\n'.join(D[4:7])[i],crlf='\r\n'.join(D[4:7])[i])
sheets={}
def add(key,result,overflow=None):
    sheets[key]=dict(result=result,valid=bool(re.fullmatch(r'[A-Za-z0-9_-]{11}',result)),outside=overflow or [])
def orientations(group,src,sel):
    for side,source in [('left',src),('right',src[::-1])]:
        z=pick(source,sel)
        add(group+'_'+side,z)
        add(group+'_'+side+'_reverse',z[::-1])
for tag,joiner in [('flat',''),('lf','\n'),('crlf','\r\n')]:
    text=joiner.join(D[4:7])
    for sel,name in [(p,'spaces'),(p5,'rule5')]:
        orientations(tag+'_'+name,text,sel)
    for off in (-1,1):
        for side,source in [('left',text),('right',text[::-1])]:
            add(tag+'_offset'+str(off)+'_'+side,pick(source,[i+off for i in p]))
# Other printed blocks on the screen. No decoding of RSA.
for tag,src in [('hex',''.join(D[:4])),('public',''.join(D[7:]))]:
    orientations(tag,src,p)
    for side,part in [('first176',src[:176]),('last176',src[-176:])]:
        orientations(tag+'_'+side,part,p)
for key,sel in [('row',[i//8 for i in p]),('byte',[i%8 for i in p]),('one_bit',[(i%8)*8+2 for i in p]),
                ('word_before',[len(s.encode())-1 for s in t.split()[:-1]]),
                ('word_after',[len(s.encode())-1 for s in t.split()[1:]]),
                ('gap_before',[len(s.encode()) for s in t.split()[:-1]]),
                ('gap_after',[len(s.encode()) for s in t.split()[1:]])]:
    for k,rows in [('left',D),('right',[r[::-1] for r in D])]:
        order=list(zip(rows,sel))
        overflow=[j+1 for j,(s,i) in enumerate(order) if i>=len(s)]
        add('by_'+key+'_'+k,''.join(s[i] if i<len(s) else '·' for s,i in order),overflow)
# Case adjustment from the clock clue and the rule used in the sixth video.
for name in ['flat','lf','crlf']:
    seq=sheets[name+'_spaces_left']['result']
    for case,idx in [('clock',{10}),('smiles',{2,3,6,10})]:
        changed=''.join((v.swapcase() if j in idx else v) if case=='clock'
                        else (v.upper() if j in idx else v.lower()) for j,v in enumerate(seq,1))
        add(name+'_'+case,changed)
def translit(s):
    abc='абвгдеёжзийклмнопрстуфхцчшщъыьэюя'
    latin="a b v g d e yo zh z i y k l m n o p r s t u f kh ts ch sh shch ' y ' e yu ya".split()
    return ''.join(dict(zip(abc,latin))[c.lower()] for c in s)
def keyboard(s):
    return s.lower().translate(str.maketrans('йцукенгшщзхъфывапролджэячсмитьбюё',"qwertyuiop[]asdfghjkl;'zxcvbnm,."+chr(96)))
open_text={}
for name,src in [('seven',B),('six_odd',A[::2]),('six_even',A[1::2])]:
    for side,text in [('left',src),('right',src[::-1])]:
        z=pick(text,p)
        open_text[name+'_'+side]=z
        for mode,convert in [('keyboard',keyboard),('latin',translit)]:
            add(name+'_'+side+'_'+mode,convert(z))
data=dict(first_title=first,last_number=last,marker=marker,house=t,raw_six_bit_hits=len(hits(last)),byte_hits=len(hits(marker)),
          spaces=[byposition(i) for i in p],letters_6=len(A),letters_7=len(B),nonletters=[byposition(i) for i in p14],
          rule_five_indices=[i+1 for i in p5],direct=open_text,tests=sheets)
def save(file,content):
    (out/file).write_text(json.dumps(content,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
ids=list(dict.fromkeys(r['result'] for r in sheets.values() if r['valid']))
if __name__=='__main__':
    save('test.json',data)
    print('readings',len(sheets),'fit',sum(r['valid'] for r in sheets.values()),'unique',len(ids))
    print('open',open_text)
if __name__=='__main__' and '--online' in sys.argv:
    responses=lib['verify'](['mPEs-TdmdQk','EpVLMRupVRE']+ids)
    print(Counter(r.get('status') for r in responses),[r['id'] for r in responses if r.get('status')==200])
    if not all(r.get('status')==200 for r in responses[:2]) or any(r.get('status') not in [200,400,404,401,403] for r in responses):
        print([r for r in responses if r.get('status') not in (200,400,404)])
        raise RuntimeError('Сетевая проверка не завершена')
    save('lookups.json',dict(checked=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=7))).date().isoformat(),
                            controls=responses[:2],results=responses[2:]))
