"""Сопоставление повторяющихся знаков и цифр в «конце».
Аргументы — папка с потоками mPEs-TdmdQk.mp4 и mPEs-TdmdQk.247.webm, путь к FFmpeg.
Python 3 с Pillow и NumPy. Номера кадров с нуля. Границы справа не включаются.
"""
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
import json,sys,subprocess
out=Path(__file__).resolve().parent
# Первый и последний кадр интервала, полоса по y, ориентир центра x, шаг, радиус и количество.
groups={
    'intro_7': (210,650,184,213,264,22.11,9,7),
    'nines': (450,650,384,413,198,22.11,11,4),
    'intro_33':(550,650,485,514,175.5,22.11,9,33),
    'zeros':(1500,1799,336,382,690,35,17,5),
    'last_7':(1500,1799,336,382,1002.5,35,15,7)
}


def read(path,ff):
    # Декодируем только яркость видимых экранов. Исходные индексы сохраняются.
    ans={}
    for start,stop,top,bottom in ((210,650,184,514),(1500,1799,336,382)):
        cmd=[ff,'-v','error','-ss',str((start-.25)*1001/30000),'-i',str(path),
             '-frames:v',str(stop-start),'-vf',f'crop=1280:{bottom-top}:0:{top},extractplanes=y',
             '-f','rawvideo','-']
        frames=np.frombuffer(subprocess.check_output(cmd),np.uint8).reshape(stop-start,bottom-top,1280)
        for label,(a,b,ya,yb,x0,pitch,r,n) in groups.items():
            if a<start or b>stop: continue
            xs=np.rint(x0+pitch*np.arange(n)).astype(int)
            ans[label]=np.stack([frames[a-start:b-start,ya-top:yb-top,x-r:x+r+1] for x in xs],axis=1)
    return ans


def compare(cells,opts):
    a,b,_,_,x0,step,r,n=opts
    xs=np.rint(x0+step*np.arange(n)).astype(int)
    back=37
    shade=np.maximum(0,cells.astype(np.float32)-back)
    mass=shade.sum(axis=(2,3))
    mean=shade.mean(axis=0)
    profile=mean.sum(axis=1)
    centers=xs+np.sum(profile*np.arange(-r,r+1),axis=1)/np.sum(profile,axis=1)
    pitch,offset=np.polyfit(np.arange(n),centers,1)
    # Сравниваем все пары с данным сдвигом на целое число пикселей.
    # Убираем по два столбца у границ, чтобы учесть сдвиг на один пиксель.
    errors=[]
    for gap in range(1,n):
        diffs=[]
        for i in range(n-gap):
            j=i+gap
            k=round(gap*pitch)-(xs[j]-xs[i])
            u=mean[i,:,2:-2]
            v=mean[j,:,2+k:-2+k]
            diffs.append(np.mean(abs(u-v)))
        errors.append(round(float(np.mean(diffs)),4))
    # Сколько пикселей радикально сменили класс в одном и том же знакоместе.
    flips=(cells.min(0)<80)&(cells.max(0)>140)
    return dict(pitch_px=round(float(pitch),5),
                max_departure_from_grid_px=round(float(max(abs(centers-np.arange(n)*pitch-offset))),4),
                temporal_flips_below80_above140=int(flips.sum()),
                largest_relative_change_from_temporal_median=round(float(abs(mass/np.median(mass,axis=0)-1).max()),5),
                mean_shade_per_mark=mass.mean(0).round(1).astype(float).round(1).tolist(),
                widths_y120=((mean+back).max(axis=1)>120).sum(axis=1).tolist(),
                horizontal_shift_mae_by_gap=errors,
                best_gap=int(np.argmin(errors))+1,
                n_frames=b-a)

def figure(measures,source):
    outim=Image.new('RGB',(1260,768),'#0c182b')
    d=ImageDraw.Draw(outim)
    white,grey,teal,gold='#f0f7ff','#b3c5da','#78e8d2','#ffcf7e'
    def label(x,y,s,size=21,fill=white,bold=False,anchor='lm'):
        for face in (('segoeuib.ttf','DejaVuSans-Bold.ttf') if bold else ('segoeui.ttf','DejaVuSans.ttf')):
            try:
                font=ImageFont.truetype(face,size)
                break
            except OSError:
                continue
        else:
            raise OSError('Для иллюстрации нужны Segoe UI или DejaVu Sans')
        d.text((x,y),s,font=font,fill=fill,anchor=anchor)
    label(35,44,'Почему восклицательные знаки различаются',36,white,True)
    label(35,96,'33 знака после слова «ЧУВАК»   /   Усреднены кадры 550–649 в H.264',23,grey)
    for i,arr in enumerate(source['intro_33'].mean(axis=0)):
        x=56+i*35.8
        im=Image.fromarray(np.uint8(arr)).resize((32,49),Image.Resampling.NEAREST)
        outim.paste(im,(round(x-16),126))
        label(x,191,str(i+1),17,teal if i%9==0 else grey,True,'mm')
    label(35,254,'Средняя разница яркости для пар знаков',25,white,True)
    for a,col,tag in [(841,teal,'H.264'),(1012,gold,'VP9')]:
        d.line((a,254,a+42,254),fill=col,width=4)
        label(a+53,254,tag,20,col,True)
    x=lambda i:80+(i-1)*36.25
    y=lambda v:542-26*v
    for v in range(0,10,2):
        d.line((80,y(v),1204,y(v)),fill='#334763',width=2)
        label(58,y(v),str(v),19,grey,False,'rm')
    for i in range(1,33):
        if i%9==0:
            d.line((x(i),300,x(i),542),fill='#84a5bd',width=2)
        label(x(i),565,str(i),17,white if i%9==0 else grey,True,'mm')
    for tag,col in [('h264',teal),('vp9',gold)]:
        pts=[(x(i),y(v)) for i,v in enumerate(measures[tag]['intro_33']['horizontal_shift_mae_by_gap'],1)]
        d.line(pts,fill=col,width=3)
        for i,(px,py) in enumerate(pts,1):
            r=6 if i%9==0 else 3
            d.ellipse((px-r,py-r,px+r,py+r),fill=col)
    label(640,610,'Расстояние между знаками в позициях строки',21,grey,False,'mm')
    label(35,672,'При сдвиге на 9, 18 и 27 мест различия минимальны в обеих копиях.',25,teal,True)
    label(35,722,'Шаг шрифта равен 22,11 пикселя. Через 9 позиций контуры смещаются почти на целые 199 пикселей.',22,grey)
    outim.save(out/'marks.png')


if __name__=='__main__':
    root=Path(sys.argv[1])
    ff=sys.argv[2] if len(sys.argv)>2 else 'ffmpeg'
    raw={tag:read(root/f'mPEs-TdmdQk.{ext}',ff) for tag,ext in [('h264','mp4'),('vp9','247.webm')]}
    measures={tag:{key:compare(cells,groups[key]) for key,cells in src.items()} for tag,src in raw.items()}
    for tag,series in measures.items():
        stats=series['intro_33']
        loc=np.argsort(stats['horizontal_shift_mae_by_gap'])[:3]+1
        print(tag,stats['pitch_px'],loc)
        assert sorted(loc)==[9,18,27]
    (out/'marks.json').write_text(json.dumps(dict(groups=groups,measurements=measures),indent=2)+'\n',encoding='utf-8')
    figure(measures,raw['h264'])
