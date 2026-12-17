"""Анализ двух копий «конца». Требуются numpy, Pillow и ffmpeg.
Запуск: python scan.py папка_с_файлами путь_к_ffmpeg
Форматы YouTube: 136 (mp4), 247 (webm), 251 (webm), 140 (m4a).
"""
import sys, subprocess, re, json, hashlib
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
ROOT = Path(sys.argv[1])
FF = sys.argv[2] if len(sys.argv)>2 else 'ffmpeg'
VID = 'mPEs-TdmdQk'
SCENES = (('intro',0,650),('rsa',650,1500),('end',1500,1799))
SIZES = (1280*720,640*360,640*360)
SPANS = [(52,79),(119,146),(152,179),(186,210),(253,277),
         (320,347),(353,377),(387,411),(454,478),(487,511)]
def sample(f):
    args = [FF,'-v','error','-i',str(f),'-pix_fmt','yuv420p','-f','rawvideo','-']
    with subprocess.Popen(args,stdout=subprocess.PIPE) as p:
        while True:
            data=p.stdout.read(sum(SIZES))
            if not data:break
            assert len(data)==sum(SIZES)
            a=np.frombuffer(data,'uint8')
            yield a[:SIZES[0]].reshape(720,1280),a[SIZES[0]:].reshape(2,360,640)
        assert p.wait()==0

def video(path,tag):
    cmd=[FF,'-hide_banner','-i',str(path),'-vf',"select='eq(pict_type,I)',showinfo",'-f','null','-']
    lines=subprocess.run(cmd,capture_output=True,check=True).stderr.decode(errors='replace')
    kf=[round(30000/1001*float(x)) for x in re.findall(r'pts_time:([\d.]+)',lines)]
    print(tag,'I',kf)
    g=sample(path)
    stats=dict(sha256=hashlib.sha256(path.read_bytes()).hexdigest(),keyframes=kf)
    for name,start,end in SCENES:
        trace=[];times=[];diffs=[];text=[]
        for i in range(start,end):
            y,uv=next(g)
            if i==start:
                lo=y.copy();hi=y.copy();clo=uv.copy();chi=uv.copy()
            else:
                np.minimum(lo,y,out=lo);np.maximum(hi,y,out=hi)
                np.minimum(clo,uv,out=clo);np.maximum(chi,uv,out=chi)
                diffs.append((round(float(np.abs(y.astype('int16')-prev).mean()),6),i))
            if name=='intro':
                times.append([int(np.count_nonzero(y[a:b,:]>110)) for a,b in SPANS])
            if i in (0,649,900,1500,end-1):
                Image.fromarray(y).save(ROOT/f'{tag}-{i}.png')
            prev=y
        metrics={}
        if name=='intro':
            t=np.array(times)
            active=t>0
            metrics['first_ink']=active.argmax(axis=0).tolist()
            metrics['nearly_full']=(t>=.99*t.max(axis=0)).argmax(axis=0).tolist()
            metrics['backtracks']=[int(x) for x in np.min(np.diff(t,axis=0),axis=0)]
            bands=np.where(np.diff(np.r_[False,(prev>110).any(axis=1),False]))[0].reshape(-1,2)
            print('bands',bands.tolist())
            print('widths',[(int(np.argmax(w)),int(1279-np.argmax(w[::-1]))) for b,e in SPANS for w in [(prev[b:e,:]>110).any(axis=0)]])
        for k,r in zip(('Y','Cb','Cr'),[hi-lo,chi[0]-clo[0],chi[1]-clo[1]]):
            Image.fromarray(r).save(ROOT/f'{tag}-{name}-{k}.png')
            metrics[k]={'max':int(r.max()),'over_45':int((r>45).sum()),'over_70':int((r>70).sum())}
        metrics['variable_bright_pixels']=int(((hi>110)&(lo<=110)).sum())
        metrics['bright_ever']=int((hi>110).sum())
        metrics['bright_always']=int((lo>110).sum())
        metrics['largest_changes']=sorted(diffs,reverse=True)[:6]
        Image.fromarray(hi).save(ROOT/f'{tag}-{name}-max.png')
        Image.fromarray(lo).save(ROOT/f'{tag}-{name}-min.png')
        print(name,metrics,flush=True)
        stats[name]=metrics
    assert next(g,None) is None
    return stats

if __name__=='__main__':
    data={}
    for tag,ext in [('h264','mp4'),('vp9','247.webm')]:
        data[tag]=video(ROOT/f'{VID}.{ext}',tag)
    (HERE/'scan.json').write_text(json.dumps(data,indent=2),encoding='utf-8')
