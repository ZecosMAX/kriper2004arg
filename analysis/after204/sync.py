"""Синхронизация видео 2021 года, «0 0» и «конца». Требуются FFmpeg, NumPy и Pillow."""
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

sr=8000
sound={'2021':root/'ta4fz07gVEs.sync.webm','first':root/'LXYMa45krME.sync.webm','end':root/'mPEs-TdmdQk.webm'}
aud={k:decode(v,sr).mean(1) for k,v in sound.items()}
def corr(u,v):
    return float(np.corrcoef(u,v)[0,1])
def minmax(a,b):
    # Positive lag: a starts later in b
    n=2**int(np.ceil(np.log2(len(a)+len(b))))
    z=np.fft.irfft(np.fft.rfft(a[::-1],n)*np.fft.rfft(b,n),n)[:len(a)+len(b)-1]
    t=np.arange(len(z))+1-len(a)
    start=np.maximum(t,0)
    end=np.minimum(t+len(a),len(b))
    e1=np.r_[0,np.cumsum(a*a)]
    e2=np.r_[0,np.cumsum(b*b)]
    v=z/np.sqrt((e1[end-t]-e1[start-t])*(e2[end]-e2[start])+1e-14)
    v[end-start<sr*10]=0
    i=int(np.argmax(np.abs(v)))
    return round(float(v[i]),6),float(t[i]/sr)
def energy(a):
    end=len(a)//800*800
    return 10*np.log10(1e-9+(a[:end].reshape(-1,800)**2).mean(1))
def pairs(a,b):
    length=min(len(a),len(b))
    x,y=energy(a),energy(b)
    r=min(len(x),len(y))
    return dict(corr0=corr(a[:length],b[:length]),peak=minmax(a,b),
                peak_reverse=minmax(a,b[::-1]),env_corr0=corr(x[:r],y[:r]))

def matches(a,b):
    # Moving centered, normalized correlation of a contained in b.
    m=len(a)
    a=a-a.mean()
    n=2**int(np.ceil(np.log2(m+len(b))))
    p=np.fft.irfft(np.fft.rfft(a[::-1],n)*np.fft.rfft(b,n),n)[m-1:len(b)]
    S=np.r_[0,np.cumsum(b)];Q=np.r_[0,np.cumsum(b*b)]
    q=(Q[m:]-Q[:-m])-(S[m:]-S[:-m])**2/m
    return p/np.sqrt((a@a)*np.maximum(q,m*1e-8))

def clipn(f):
    rb=subprocess.check_output([ff,'-v','error','-i',str(f),'-map','0:v:0','-c','copy','-f','framecrc','-']).decode()
    base=next(q for q in rb.splitlines() if q.startswith('#tb')).split()[-1]
    nu,de=map(int,base.split('/'))
    pts=[list(map(int,q.split(',')[2:4])) for q in rb.splitlines() if q and not q.startswith('#')]
    duration=(max(t+n for t,n in pts)-min(t for t,n in pts))*nu/de
    return dict(packets=len(pts),time_base=base,seconds=duration,fps=len(pts)/duration)

def print_match(a,t):
    y=a[round(t*sr):round((t+1.94)*sr)]
    record={}
    for name in ['first','2021','end']:
        z=matches(y,aud[name])
        best=int(abs(z).argmax())
        high=np.flatnonzero(z>.9)
        groups=[g for g in np.split(high,np.flatnonzero(np.diff(high)>1)+1) if len(g)]
        peaks=[int(g[z[g].argmax()]) for g in groups]
        record[name]=dict(maximum_abs_corr=float(abs(z[best])),peak_seconds=float(best/sr),
                          hits=[dict(second=float(k/sr),correlation=float(z[k])) for k in peaks])
    return record
def shrink(path):
    raw=subprocess.check_output([ff,'-v','error','-i',str(path),'-vf','scale=80:45:flags=area','-fps_mode','passthrough',
                                 '-pix_fmt','gray','-f','rawvideo','-'])
    return np.frombuffer(raw,'uint8').reshape(-1,45,80)
def cuts(x):
    delta=np.abs(np.diff(x.astype('int16'),axis=0)).mean(axis=(1,2))
    loc=np.flatnonzero((delta>=12)&(delta>=np.r_[0,delta[:-1]])&(delta>=np.r_[delta[1:],0]))+1
    return loc

from io import BytesIO
def frame(path,n):
    raw=subprocess.check_output([ff,'-v','error','-i',str(path),'-vf',f'select=eq(n\\,{n})','-frames:v','1','-c:v','png','-f','image2pipe','-'])
    return Image.open(BytesIO(raw)).convert('RGB')

video={'2021':root/'ta4fz07gVEs.sync.mp4','first':root/'LXYMa45krME.tgcheck.mp4','end':root/'mPEs-TdmdQk.mp4'}

def figure(data):
    page=Image.new('RGB',(1416,1186),'#0c182b')
    d=ImageDraw.Draw(page)
    teal,amber,white,grey='#76ead2','#ffcf7e','#f2f6fd','#b4c6de'
    def label(x,y,t,size,color=white,bold=False,anchor='lm'):
        for name in (['segoeuib.ttf','DejaVuSans-Bold.ttf'] if bold else ['segoeui.ttf','DejaVuSans.ttf']):
            try:face=ImageFont.truetype(name,size);break
            except OSError:pass
        assert d.textbbox((x,y),t,font=face,anchor=anchor)[2]<1416,t
        d.text((x,y),t,font=face,fill=color,anchor=anchor)
    label(44,40,'КРИПЕР 2004    /    ЧТО ПРОИСХОДИТ НА 2:04',20,teal,True)
    label(44,98,'На одном канале, с разницей в пять лет',41,white,True)
    label(44,161,'26 марта 2021 года    /    12 кадров в секунду',23,teal,True)
    label(729,161,'16 декабря 2026 года    /    30 кадров в секунду',23,teal,True)
    for i,(tag,fps) in enumerate([('2021',12),('first',30)]):
        for j,k in enumerate([-1,0]):
            x=44+i*684
            y=197+j*430
            im=frame(video[tag],124*fps+k)
            page.paste(im,(x,y))
            stamp='2:04,000' if j else ('2:03,917' if not i else '2:03,967')
            label(x,y+385,stamp,22,amber,True)
            label(x+133,y+385,'Кадр '+str(124*fps+k),21,grey)
    label(44,1064,'В старом ролике прямо на 2:04 появляется лицо из камней. В «0 0» автомат уже на экране.',25,white,True)
    label(44,1113,'Слева и справа взяты две пары соседних кадров. Номера отсчитываются с нуля.',22,grey)
    label(44,1152,'Видеопотоки длятся 141,167 и 142,000 секунды. Разница — 0,833 секунды.',22,grey)
    page.save(out/'at124.jpg',quality=94,subsampling=0)

def main():
    data=dict(videos={},sound={},comparisons={},templates={})
    digest=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    for k,path in video.items():
        v=data['videos'][k]=clipn(path)
        v.update(file=path.name,sha256=digest(path))
        v['changes_seconds']=(cuts(shrink(path))/v['fps']).round(5).tolist()
        data['sound'][k]=dict(file=sound[k].name,sha256=digest(sound[k]),seconds=len(aud[k])/sr)
    for x,y in [('2021','first'),('2021','end'),('first','end')]:
        data['comparisons'][x+'_'+y]=pairs(aud[x],aud[y])
    for key,offset in [('no',15.2),('yes',44.82)]:
        data['templates'][key]=print_match(aud['first'],offset)
    events=sorted((r['second'],key) for key in data['templates'] for r in data['templates'][key]['first']['hits'])
    data['template_seconds']=1.94
    data['voice_order']=events
    data['yes_positions']=[i+1 for i,(_,k) in enumerate(events) if k=='yes']
    print(data['yes_positions'],data['comparisons'])
    (out/'sync.json').write_text(json.dumps(data,indent=2)+'\n',encoding='utf-8')
    figure(data)
if __name__=='__main__':main()
