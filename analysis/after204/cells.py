"""Проверка разбиения строк 4, 6 и 10 на группы по 8 и 7 знаков."""
from pathlib import Path
import json,sys,runpy
from datetime import datetime,timezone,timedelta
out=Path(__file__).resolve().parent
d=json.loads((out.parent/'number204'/'check.json').read_bytes())['counts']
def texts(k):
 return ''.join(d[k]['text'][i-1].upper().replace(' ','') for i in [4,6,10])
def linegrid(s,width):
 return '\n'.join(s[i:i+width]for i in range(0,len(s),width))

from string import ascii_letters,digits
alphabet=ascii_letters+digits+'-_'
def grids(s):
    n=len(s)//11
    for how in ['blocks','columns']:
        data=([s[i:i+n] for i in range(0,len(s),n)] if how=='blocks' else [s[i::11] for i in range(11)])
        for rev in [False,True]:
            for inv in [False,True]:
                yield how,rev,inv,[(row if not rev else row[::-1]) for row in (data if not inv else data[::-1])]
def ctest(s):
    seen=set()
    out=[]
    for field in ['vowels','letters','bangs','digits']:
        for mask in [0,1]:
            for how,rev,inv,groups in grids(s):
                a=[]
                for g in groups:
                    val=0
                    for c in g:
                        v={'vowels':c in 'АЕЁИОУЫЭЮЯ','letters':c.isalpha(),'bangs':c=='!','digits':c.isdigit()}[field]
                        val=val*2+(int(v)^mask)
                    a.append(chr(val))
                word=''.join(a)
                seen.add(word)
                out.append(dict(valid_chars=sum(x in alphabet for x in word),codes=list(map(ord,word)),field=field,complement=mask,grouping=how,reverse_bits=rev,reverse_groups=inv))
    return dict(groups=linegrid(s,len(s)//11).splitlines(),rows=linegrid(s,11).splitlines(),checked=len(out),unique=len(seen),max_valid=max(x['valid_chars'] for x in out),valid=sorted(w for w in seen if all(c in alphabet for c in w)),tests=out)

def save(filename,data):
    (out/filename).write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
if __name__=='__main__':
    data={k:ctest(texts(k)) for k in ('six','seven')}
    save('ascii.json',data)
    for k,item in data.items():print(k,item['unique'],item['max_valid'],item['valid'])
    if '--online' in sys.argv:
        verify=runpy.run_path(str(out.parent/'number204'/'check.py'))['verify']
        r=verify(['mPEs-TdmdQk']+data['six']['valid']+data['seven']['valid'])
        print(r)
        if r[0].get('status')==200 and all('status'in item for item in r):
            save('addresses.json',dict(checked=datetime.now(timezone(timedelta(hours=7))).date().isoformat(),results=r))
