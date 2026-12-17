"""Кадры и проверка повторения готовых цифровых меток. Аргументы как у sync.py."""
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
import json,sys,subprocess
root=Path(sys.argv[1])
ff=sys.argv[2] if len(sys.argv)>2 else 'ffmpeg'
out=Path(__file__).resolve().parent
data=json.loads((out/'sync.json').read_bytes())
from sync import matches,decode,frame,video
# Manual transcription of the numbers on the spectrogram in temporal order.
scene=[17,27,37,47,57,66,76,86,96,115,125,130]
ids=[9,2,1,10,3,4,5,8,7,11,10,6]
raw={k:decode(root/v,24000) for k,v in [('first','LXYMa45krME.sync.webm'),('opus','mPEs-TdmdQk.webm'),('aac','mPEs-TdmdQk.140.m4a')]}
def band(x,rate,lo,hi):
    w=np.fft.rfftfreq(len(x),1/rate)
    # Gradual transition over the outer 5 percent of the passband.
    ramp=(hi-lo)*.05
    weight=np.clip(np.minimum((w-lo)/ramp,(hi-w)/ramp),0,1)
    return np.fft.irfft(np.fft.rfft(x)*weight,n=len(x))
def hit(a,b,rate):
    z=np.abs(matches(a,b))
    pos=int(z.argmax())
    return dict(corr=float(z[pos]),second=pos/rate)
def test():
    results=[]
    for lo,hi,rate,ii in [(260,730,3000,range(11)),(3150,7450,24000,[11])]:
        signals={}
        for tag,x in raw.items():
            for channel,vals in [('mid',x.mean(axis=1)),('side',(x[:,0]-x[:,1])/2)]:
                if tag=='first' and channel=='side': continue
                signals[tag+'_'+channel]=band(vals,24000,lo,hi)[::24000//rate]
        s=signals.pop('first_mid')
        for i in ii:
            t=scene[i]
            offset,length=(3.42,1.22) if i<11 else (9.4,2.1)
            start=t+offset
            a=s[round(start*rate):round((start+length)*rate)]
            found={k:hit(a,b,rate) for k,b in signals.items()}
            if i<11:
                for j in range(11):
                    if i==j: continue
                    u=scene[j]+3
                    item=hit(a,s[u*rate:(u+2)*rate],rate)
                    item['second']+=u
                    found['reference_'+str(j+1)]=item
            level=a.std()
            b=signals['opus_mid'].copy()
            seg=b[20*rate:20*rate+len(a)]
            seg+=a*seg.std()/level*.5
            found['mixed_opus_at_20']=hit(a,b,rate)
            results.append(dict(scene=t,number=ids[i],start=start,length=length,rate=rate,band=[lo,hi],matches=found))
    (out/'digits.json').write_text(json.dumps(results,indent=2)+'\n',encoding='utf-8')
    for row in results:
        f=row['matches']
        print(row['scene'],row['number'],max(v['corr'] for k,v in f.items() if k.startswith(('opus','aac'))),
              max((v['corr'],k) for k,v in f.items() if k.startswith('reference')) if row['number']!=6 else '',f['mixed_opus_at_20'])
def figure():
    page=Image.new('RGB',(1416,790),'#0c182b')
    d=ImageDraw.Draw(page)
    teal,amber,white,grey='#76ead2','#ffcf7e','#f2f6fd','#b4c6de'
    def label(x,y,t,size,color=white,bold=False):
        for name in (['segoeuib.ttf','DejaVuSans-Bold.ttf'] if bold else ['segoeui.ttf','DejaVuSans.ttf']):
            try:face=ImageFont.truetype(name,size);break
            except OSError:pass
        assert d.textbbox((x,y),t,font=face,anchor='lm')[2]<1416,t
        d.text((x,y),t,font=face,fill=color,anchor='lm')
    label(40,38,'КРИПЕР 2004    /    «0 0»    /    ЗАГАДКИ ПОСЛЕ УТВЕРДИТЕЛЬНЫХ РЕПЛИК',20,teal,True)
    label(40,97,'В звуке дважды появляется число 10',40,white,True)
    s=decode(root/'LXYMa45krME.sync.webm',8000).mean(axis=1)
    for i,(p,title,truth) in enumerate(zip(data['yes_positions'],['Часы','Двоичный дом','Автомат Polybius'],['третья маленькая ложь','сплошная большая правда','первая большая ложь'])):
        x=40+i*452
        sec=scene[p-1]
        label(x,170,f'№ {p}    {title}',25,teal,True)
        label(x,212,f'{sec//60}:{sec%60:02d}   {truth}',21,white)
        im=frame(video['first'],(sec+1)*30)
        page.paste(im.resize((431,243),Image.Resampling.LANCZOS),(x,246))
        a=s[sec*8000:(sec+5)*8000]
        M=20*np.log10(1e-8+np.abs(np.fft.rfft(np.lib.stride_tricks.sliding_window_view(a,512)[::80]*np.hanning(512),n=1024,axis=1)[:,20:112]))
        spec=Image.fromarray(np.clip((M[:,::-1].T+48)*3.1,0,255).astype('uint8'))
        page.paste(spec.resize((431,162),Image.Resampling.LANCZOS),(x,501))
        label(x,699,f'Позиция {ids[p-1]}',23,amber,True)
    label(40,751,'Спектрограммы охватывают по пять секунд от указанных отметок. Время идёт слева направо.',22,grey)
    page.save(out/'digits.jpg',quality=95,subsampling=0)
if __name__=='__main__':
    figure()
    test()
