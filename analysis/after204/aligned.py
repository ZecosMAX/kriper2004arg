"""Проверка всех реплик из sync.json на совпадение с монтажом ролика 2021 года."""
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
import json,sys,subprocess
root=Path(sys.argv[1])
ff=sys.argv[2] if len(sys.argv)>2 else 'ffmpeg'
out=Path(__file__).resolve().parent
data=json.loads((out/'sync.json').read_bytes())
old=data['videos']['2021']
fps=old['fps']
peaks=np.array(old['changes_seconds'])
window=data['template_seconds']
rows=[]
for i,(t,k) in enumerate(data['voice_order'],1):
    center=t+window/2
    cuts=peaks[(peaks>=t)&(peaks<t+window)]
    rows.append(dict(index=i,label=k,start=t,end=round(t+window,6),center=round(center,6),
                     frame=int(np.floor(center*fps)),peaks=cuts.tolist()))
(out/'aligned.json').write_text(json.dumps(rows,indent=2)+'\n',encoding='utf-8')
for r in rows: print(r)
def read_frames(video,indices):
    expr='+'.join(f'eq(n\\,{j})' for j in indices)
    raw=subprocess.check_output([ff,'-v','error','-i',str(root/video['file']),'-vf',f'select={expr},scale=384:216:flags=lanczos','-fps_mode','passthrough',
                                 '-pix_fmt','rgb24','-f','rawvideo','-'])
    return np.frombuffer(raw,'uint8').reshape(len(indices),216,384,3)
group=[r for r in rows if r['label']=='yes']
samples=[[int(np.floor(t*fps)) for t in (r['start'],r['center'],r['end'])] for r in group]
imgs=read_frames(old,sum(samples,[]))
page=Image.new('RGB',(1260,1080),'#0c182b')
d=ImageDraw.Draw(page)
teal,amber,white,grey='#76ead2','#ffcf7e','#f2f6fd','#b4c6de'
def label(x,y,t,size,color=white,bold=False):
    for name in (['segoeuib.ttf','DejaVuSans-Bold.ttf'] if bold else ['segoeui.ttf','DejaVuSans.ttf']):
        try:face=ImageFont.truetype(name,size);break
        except OSError:pass
    assert d.textbbox((x,y),t,font=face,anchor='lm')[2]<1260,t
    d.text((x,y),t,font=face,fill=color,anchor='lm')
label(36,38,'КРИПЕР 2004    /    РОЛИК 2021 ГОДА ВО ВРЕМЯ ТРЁХ РЕПЛИК ИЗ «0 0»',20,teal,True)
label(36,88,'Начало, середина и конец каждого фрагмента',38,white,True)
for j,(r,title) in enumerate(zip(group,['Часы','Двоичный дом','Автомат Polybius'])):
    y=160+307*j
    label(36,y,f"№ {r['index']}    {title}",24,amber,True)
    label(438,y,'Резкие изменения в старом ролике за 1,94 с'+ '    /    '+str(len(r['peaks'])),21,grey)
    for i,fr in enumerate(samples[j]):
        x=36+i*402
        page.paste(Image.fromarray(imgs[j*3+i]),(x,y+27))
        t=fr/fps
        label(x,y+265,(f'{int(t//60)}:{t%60:06.3f}     /     Кадр {fr}').replace('.',','),20,grey)
page.save(out/'aligned.jpg',quality=93,subsampling=0)
