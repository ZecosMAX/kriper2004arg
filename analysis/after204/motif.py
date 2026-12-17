"""Сходство музыкальных фрагментов «конца». Те же параметры запуска, что у tones.py."""
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
import json,sys,subprocess
root=Path(sys.argv[1])
ff=sys.argv[2] if len(sys.argv)>2 else 'ffmpeg'
out=Path(__file__).resolve().parent
def decode(path,sr=48000):
    b=subprocess.check_output([ff,'-v','error','-i',str(path),'-vn','-ar',str(sr),'-ac','2','-f','f32le','-'])
    return np.frombuffer(b,dtype='<f4').reshape(-1,2).astype('float64')

def motifs(x,rate=8000):
    # Один спектр каждые 0.1 с. Подавляем тихие фрагменты фоном -75 дБ.
    n=rate//5
    z=np.lib.stride_tricks.sliding_window_view(x,n)[::rate//10]
    v=np.abs(np.fft.rfft(z*np.hanning(n),axis=1))[:,14:401]*(4/n)
    y=np.maximum(20*np.log10(v+1e-10),-75)
    y-=np.mean(y,axis=0)
    y/=np.maximum(1e-8,np.linalg.norm(y,axis=1,keepdims=True))
    m=y@y.T
    result=[]
    for i in range(10,401):
        a=np.diag(m,k=i)
        result.append((i/10,round(float(a.mean()),5)))
    return sorted(result,key=lambda p:-p[1]),m

def visualize(matrix,similarities,raw):
    image=Image.new('RGB',(1416,880),'#0c182b')
    d=ImageDraw.Draw(image)
    teal,amber,white,grey='#76ead2','#ffcf7e','#f2f6fd','#b4c6de'
    def label(x,y,t,size,color=white,bold=False,anchor='lm'):
        for name in (['segoeuib.ttf','DejaVuSans-Bold.ttf'] if bold else ['segoeui.ttf','DejaVuSans.ttf']):
            try:face=ImageFont.truetype(name,size);break
            except OSError:pass
        assert d.textbbox((x,y),t,font=face,anchor=anchor)[2]<1416,t
        d.text((x,y),t,font=face,fill=color,anchor=anchor)
    label(44,55,'Второе вступление хора повторяет мелодию начала',38,white,True)
    label(44,110,'Два отрывка по 26,4 секунды. По горизонтали идёт время, по вертикали — частоты от 70 до 1 200 Гц.',23,grey)
    n=1600
    z=np.lib.stride_tricks.sliding_window_view(raw,n)[::80]
    v=np.abs(np.fft.rfft(z*np.hanning(n),axis=1))[:,14:241]*(4/n)
    v=20*np.log10(v+1e-10)
    norm=np.clip((v+75)/46,0,1)
    rgb=np.uint8(np.stack([16+226*norm**2.5,35+210*norm**1.4,60+151*norm],axis=2))
    for j,start in enumerate((0,3360)):
        y=189+j*254
        label(44,y-37,'0:00,0 – 0:26,4' if not j else '0:33,6 – 1:00,0',23,teal,True)
        view=rgb[start:start+2621].transpose(1,0,2)[::-1]
        image.paste(Image.fromarray(view).resize((1320,174),Image.Resampling.LANCZOS),(44,y))
        for i in [0,4,8,12,16,20,24]:
            label(47+50*i,y+194,('%g'%(i+start/100)).replace('.',',')+' с',18,grey)
    label(44,701,'Сходство спектров при сдвиге на 33,6 с',24,white,True)
    for i,sim in enumerate(similarities):
        x=44+i*50
        d.rectangle((x,810-int(106*sim),x+46,810),fill=amber if sim<.3 else teal)
    label(44,843,'На 4–6-й секундах первой фразы и 37,6–39,6-й секундах второй сильнее всего различаются ноты.',22,grey)
    image.save(out/'motif.png')

data={}
for file in ('mPEs-TdmdQk.webm','mPEs-TdmdQk.140.m4a'):
    x=decode(root/file,8000)
    data[file]={}
    for mode,s in [('mid',x.mean(1)),('side',(x[:,0]-x[:,1])/2)]:
        scores,m=motifs(s)
        lag=scores[0][0]
        scores26=np.diag(m,k=336)[:260].reshape(-1,10).mean(1)
        p=round(lag*8000)
        data[file][mode]=dict(spectrum_top=scores[:12],exact_waveform_corr=float(np.corrcoef(s[p:],s[:-p])[0,1]),
                            spectral_by_second=scores26.round(5).tolist())
        print(file,mode,scores[0],np.argmin(scores26),data[file][mode]['exact_waveform_corr'])
        if mode=='mid' and file.endswith('webm'):visualize(m,scores26,s)
(out/'similarity.json').write_text(json.dumps(data,indent=2)+'\n',encoding='utf-8')
