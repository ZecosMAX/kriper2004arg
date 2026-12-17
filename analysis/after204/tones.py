"""Сопоставление звука №3 и №7. Python 3, NumPy, Pillow, FFmpeg.
python tones.py папка_клипов [ffmpeg]
"""
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
import json,sys,subprocess,hashlib
out=Path(__file__).resolve().parent
root=Path(sys.argv[1])
ff=sys.argv[2] if len(sys.argv)>2 else 'ffmpeg'
def decode(path,sr=48000):
    b=subprocess.check_output([ff,'-v','error','-i',str(path),'-vn','-ar',str(sr),'-ac','2','-f','f32le','-'])
    return np.frombuffer(b,dtype='<f4').reshape(-1,2).astype('float64')
def db(x):return 20*np.log10(abs(x)+1e-10)
sr=4000
def pulse_score(x,unit,tones):
    window=round(sr*unit)
    step=round(sr*unit/20)
    weights=np.hanning(window)
    frames=np.lib.stride_tricks.sliding_window_view(np.pad(x,window//2),window)[::step]
    freq=np.array(tones)[:,None]+np.array([-2,-1,-.5,0,.5,1,2])[None,:]/unit
    carrier=np.exp(2j*np.pi*freq.ravel()[:,None]*np.arange(window)/sr)*weights*(2/weights.sum())
    z=frames@carrier.T
    z=db(z.reshape(len(frames),len(tones),-1))
    level=z[:,:,3]
    balance=abs(z[:,:,2]-z[:,:,4])
    contrast=level-np.maximum(z[:,:,0],z[:,:,6])
    return np.arange(len(frames))*step/sr,level,balance,contrast

def runs(flag):
    return np.flatnonzero(np.diff(np.r_[0,flag,0])).reshape(-1,2)

def marks(q,unit,threshold=-52,bal=2,advantage=6):
    t,p,b,c=q
    out=[]
    for j in (0,1):
        active=(p[:,j]>threshold)&(b[:,j]<bal)&(c[:,j]>=advantage)
        for i,k in runs(~active):
            if i>0 and k<len(t) and k-i<=4:
                active[i:k]=True
        for i,k in runs(active):
            if k-i>=6:
                out.append((round(float(t[i]),4),j,round(float(k-i)/20,2),round(float(max(p[i:k,j])),2)))
    return sorted(out)

morse = dict(zip((".- -... -.-. -.. . ..-. --. .... .. .--- -.- .-.. -- -. --- .--. --.- .-. ... - ..- ...- .-- -..- -.-- --.. "
                 "----- .---- ..--- ...-- ....- ..... -.... --... ---.. ----. -....- ..--.-").split(),
                 "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_"))

def decode_marks(events,unit):
    groups=[]
    for i,(t,j,length,amp) in enumerate(events):
        if not i or (t-events[i-1][0])/unit-events[i-1][2]>2:
            groups.append([])
        groups[-1].append((t,j,length,amp))
    chars=[]
    for g in groups:
        pattern=''.join('.' if e[2]<1.8 else '-' for e in g)
        ch=morse.get(pattern,'?')
        if not g[0][1]:ch=ch.lower()
        if len(set(e[1] for e in g))>1:ch='?'
        chars.append(ch)
    return ''.join(chars)

def record(x,u,tones):
    score=pulse_score(x,u,tones)
    events=marks(score,u)
    more={str(level):len(marks(score,u,level)) for level in (-44,-52,-60)}
    return dict(unit=u,frequencies=tones,events=events,count=len(events),
                short=sum(e[2]<1.8 for e in events),long=sum(e[2]>=1.8 for e in events),
                counts_by_level=more,reading=decode_marks(events,u))

def analyze():
    src={'three':'fE8t0TVPiq0.checksong.webm','opus':'mPEs-TdmdQk.webm','aac':'mPEs-TdmdQk.140.m4a'}
    paths={k:root/f for k,f in src.items()}
    third=decode(paths['three'],sr).mean(1)
    # Отсчёты при 800 Гц интерпретируем как 4000 Гц. Время сжато в 5 раз, частоты выросли в 5 раз.
    fast=decode(paths['three'],sr//5).mean(1)
    results=dict(sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in paths.values()},
                 sample_rate=sr,fields=['seconds','pitch_0_low_1_high','duration_in_dots','peak_dBFS'])
    tests=results['tests']={}
    tests['control']=record(third,2.25,[127,197])
    tests['sped_up']=record(fast,.45,[635,985])
    for key in ['opus','aac']:
        x=decode(paths[key],sr)
        for mode,s in [('mid',x.mean(1)),('side',(x[:,0]-x[:,1])/2)]:
            for tag,u,f in [('original',2.25,[127,197]),('short',.45,[127,197]),('fast',.45,[635,985])]:
                tests[key+'_'+mode+'_'+tag]=record(s,u,f)
        m=min(len(fast),len(x))
        for name,gain in [('added',1),('quieter',.5)]:
            tests[key+'_'+name]=record(x[:m].mean(1)+gain*fast[:m],.45,[635,985])
    for key,v in tests.items():
        print(key,v['count'],v['short'],v['long'],v['reading'],v['counts_by_level'])
    return results

def figure(results):
    page=Image.new('RGB',(1416,866),'#0c182b')
    d=ImageDraw.Draw(page)
    white,grey,teal,yellow='#f1f5ff','#b3c5db','#7ce7d6','#ffce7e'
    def label(x,y,t,size,color=white,bold=False,anchor='lm'):
        for name in (['segoeuib.ttf','DejaVuSans-Bold.ttf'] if bold else ['segoeui.ttf','DejaVuSans.ttf']):
            try:face=ImageFont.truetype(name,size);break
            except OSError:pass
        d.text((x,y),t,font=face,fill=color,anchor=anchor)
    label(40,42,'КРИПЕР 2004    /    ПРОВЕРКА ЗВУКА',20,teal,True)
    label(40,100,'Слышен ли код из «серии 666» под музыкой «конца»?',39,white,True)
    label(40,155,'Верхняя дорожка — высокий тон. Нижняя — низкий. Каждый прямоугольник обозначает один сигнал.',23,grey)
    tests=results['tests']
    labels=[('control','№3. Исходная «серия 666»',300),
            ('opus_added','Контроль. К музыке №7 добавлен звук №3 с ускорением в пять раз',60),
            ('opus_mid_fast','№7. Музыка «конца» без добавок, поиск на тех же частотах',60)]
    for j,(key,title,total) in enumerate(labels):
        y=221+199*j
        rec=tests[key]
        label(40,y,title,26,white,True)
        label(1372,y,str(rec['count'])+' из 35' if j<2 else str(rec['count'])+' сигналов',26,teal if j<2 else yellow,True,'rm')
        def xx(time):return round(168+1200*time/total)
        for tone in [1,0]:
            yy=y+40+(1-tone)*40
            label(40,yy+15,str(rec['frequencies'][tone])+' Гц',20,teal if tone else yellow)
            d.rectangle((168,yy,1368,yy+30),fill='#1d3049')
            for n in range(1,6):d.line((168+200*n,yy,168+200*n,yy+30),fill='#39516d')
            for t,which,length,amp in rec['events']:
                if which==tone:
                    d.rounded_rectangle((xx(t),yy+2,xx(t+length*rec['unit']),yy+28),radius=3,fill=teal if tone else yellow)
        for i in range(7):
            label(168+200*i,y+135,str(round(i*total/6))+' с',18,grey,False,'mm')
    label(40,820,'При добавлении сигнала результат читается как '+tests['opus_added']['reading']+'. В исходной музыке такой последовательности нет.',22,grey)
    page.save(out/'tones.png')

if __name__=='__main__':
    data=analyze()
    (out/'tones.json').write_text(json.dumps(data,indent=2)+'\n',encoding='utf-8')
    figure(data)
