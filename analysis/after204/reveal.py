"""Сверка с кадром 649. Первый аргумент — каталог роликов, второй — FFmpeg."""
from pathlib import Path
import numpy as np
from PIL import Image
import json,sys,subprocess,hashlib,itertools
out=Path(__file__).resolve().parent
root=Path(sys.argv[1])
ff=sys.argv[2] if len(sys.argv)>2 else 'ffmpeg'
d=json.loads((out.parent/'number204'/'check.json').read_bytes())
rows=d['counts']['intro']['text']
centers=np.rint(np.arange(66,1210,d['grids']['intro']['step_px'])).astype(int)
bands=d['grids']['intro']['bands']
def load_frames(f):
    cmd=[ff,'-v','error','-i',str(root/f),'-frames:v','650','-pix_fmt','yuv420p','-f','rawvideo','-']
    y0=np.full((720,1280),650,dtype=np.int16)
    last=None
    with subprocess.Popen(cmd,stdout=subprocess.PIPE) as p:
        for i in range(650):
            buf=p.stdout.read(1280*720*3//2)
            y=np.frombuffer(buf,np.uint8)[:1280*720].reshape(720,1280)
            np.minimum(y0,i,out=y0,where=y>=105)
        assert p.wait()==0
    return y0,y
def showmarks(y0,y):
    mask=y>160
    locs=[]
    for row,text in enumerate(rows):
        top,bottom=bands[row]
        for j,c in enumerate(text):
            if c==' ':continue
            x=centers[j]
            sl=np.s_[top:bottom,x-8:x+9]
            yy,xx=np.nonzero(mask[sl])
            times=y0[sl][yy,xx]
            locs.append([row+1,j+1,c,times.min(),np.median(times),times.max(),yy.mean()+top,xx.mean()+x-8])
    return locs

def measure(path):
    t,y=load_frames(path)
    locs=showmarks(t,y)
    assert len(locs)==204
    iy,ix=np.nonzero(y>160)
    frame=t[iy,ix]
    m,b=np.polyfit(iy,frame,1)
    error=frame-iy*m-b
    starts=[sorted(set(int(e[3]) for e in locs if e[0]==r)) for r in range(1,len(rows)+1)]
    return dict(first_in_each_row=starts,ink_pixels=len(ix),slope=float(m),intercept=float(b),
                max_residual_frames=float(np.max(np.abs(error))),
                first_frame_of_each_character=[int(e[3]) for e in locs])
def triples(text):
    return {row for row in itertools.combinations(range(1,12),3)
            if sum(len(text[i-1].replace(' ','')) for i in row)%11==0}
def compare():
    six=d['counts']['six']['text']
    seven=d['counts']['seven']['text']
    x=triples(six)
    y=triples(seven)
    pos=(4,6,10)
    return dict(indices=pos,six_lengths=[len(six[i-1].replace(' ','')) for i in pos],
                seven_lengths=[len(seven[i-1].replace(' ','')) for i in pos],
                six_divisible_by_11=sorted(x),seven_divisible_by_11=sorted(y),
                shared=sorted(x&y),expected_under_random_permutation=len(x)*len(y)/165)
def rgb_hash(path):
    im=Image.open(path).convert('RGB')
    return dict(size=im.size,RGB_sha256=hashlib.sha256(im.tobytes()).hexdigest())

def run():
    data={name:measure(name) for name in ['mPEs-TdmdQk.mp4','mPEs-TdmdQk.247.webm']}
    for name,value in data.items():print(name,value['first_in_each_row'],value['max_residual_frames'])
    data['comparison']=compare()
    data['post_895041']=rgb_hash(root/'dv17974797685210612438.png')
    if len(sys.argv)>3:
        data['supplied_png']=rgb_hash(sys.argv[3])
        data['same_rgb']=data['supplied_png']==data['post_895041']
    print(data['comparison'],data.get('same_rgb'))
    (out/'reveal.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
if __name__=='__main__':run()
