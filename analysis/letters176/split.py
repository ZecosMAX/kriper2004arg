"""Проверка разбиения по словам «ДАЛЬШЕ ШИФР». Сначала запустить pairs.py."""
from spaces import out,lib,A,B,t,D,letters,save,skip4,pick,translit,keyboard,sys,json,re,datetime
from collections import Counter
segments=lib['INTRO']['TEXT']+[lib['LAST']]
six=' '.join(lib['SIX']).split()
pairs=json.loads((out/'pairs.json').read_bytes())
phrases=[(i+1,' '.join(six[i:i+12])) for i in range(len(six)-11) if len(' '.join(six[i:i+12]).encode())==176]
assert len(phrases)==1
start,quote=phrases[0]
assert quote==pairs['windows']['six']['example']
def calc(src):
    return [len(letters(src)),len(src),len(src.encode()),src.count(' '),len(src.split()),sum(not s.isalpha() and s!=' ' for s in src)]
assert calc(t)==calc(quote)==[81,95,176,11,12,3]
cut=[i for i in range(1,len(segments)) if len(letters(''.join(segments[:i])))==81]
assert cut==[5]
left=letters(''.join(segments[:5]))
right=letters(''.join(segments[5:]))
assert left+right==B and (len(left),len(right))==(81,95)
samples={}
new={}
for tag,text in [('house',t),('six',quote)]:
    sel=[i for i,v in enumerate(text) if v==' ']
    all14=[i for i,v in enumerate(text) if not v.isalpha()]
    raw=[i for i,v in enumerate(text.encode()) if v==32]
    d=samples[tag]={'text':text,'words':[len(letters(x)) for x in text.split()],
                    'spaces':[i+1 for i in sel],'space_bytes':[i+1 for i in raw]}
    for mode,c in [('right95',right),('right95_back',right[::-1])]:
        z=pick(c,sel)
        rest=''.join(v for i,v in enumerate(c) if text[i].isalpha())
        assert len(rest)==len(left)
        d[mode]=dict(spaces=z,nonletters=pick(c,all14),every_fourth_removed=pick(c,skip4(all14)),
                     left_matches=sum(a==b for a,b in zip(left,rest)),other81=rest)
        for key,x in [('spaces',z),('rule5',pick(c,skip4(all14)))]:
            new[tag+'_'+mode+'_'+key+'_layout']=keyboard(x)
            new[tag+'_'+mode+'_'+key+'_latin']=translit(x)
    for key,idx in [('letters',sel),('bytes',raw)]:
        if key=='bytes' and tag=='house': continue
        for linebreak,join in [('flat',''),('lf','\n'),('crlf','\r\n')]:
            s=join.join(D[4:7])
            for side,c in [('left',s),('right',s[::-1])]:
                new[tag+'_'+key+'_'+linebreak+'_'+side]=pick(c,idx)
previous={r['id'] for r in json.loads((out/'lookups.json').read_bytes())['results']}
ids=list(dict.fromkeys(z for z in new.values() if re.fullmatch('[A-Za-z0-9_-]{11}',z) and z not in previous))
res=dict(section1=left,section2=right,lengths=[len(letters(x)) for x in segments],
         fragments=samples,word_start_six=start,tests=new,unique_new=ids)
save('split.json',res)
print('possible',len(ids),ids)
if '--online' in sys.argv:
    data=lib['verify'](['mPEs-TdmdQk']+ids)
    print(Counter(r.get('status') for r in data))
    if data[0].get('status')!=200 or any(v.get('status') not in [200,400,404] for v in data):
        raise RuntimeError('Сетевая проверка не завершена')
    save('lookups2.json',dict(checked=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=7))).date().isoformat(),
                              controls=data[:1],results=data[1:]))
