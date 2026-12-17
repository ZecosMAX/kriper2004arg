"""Подборка кадров для проверки трактовок 204. Аргументы: каталог клипов и путь к FFmpeg."""
from pathlib import Path
import math
import json
import sys
import subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont

out = Path(__file__).resolve().parent
root = Path(sys.argv[1])
ff = sys.argv[2] if len(sys.argv)>2 else 'ffmpeg'
files = [root/(i+'.tgcheck.mp4') for i in ['LXYMa45krME','nZTLI2PK0fE','fE8t0TVPiq0','aZF9-KtOEZM']]
files += [root/'EB-1yVMK5l8.size204.mp4',root/'EpVLMRupVRE.size204.mp4',root/'mPEs-TdmdQk.mp4']
all_checks = []
bg = '#0c182b'
thumb = Image.new('RGB',(1400,7*198+126),bg)
d = ImageDraw.Draw(thumb)
font = lambda n: ImageFont.truetype('segoeui.ttf',n)
d.text((24,16),'Четыре способа прочитать 204',font=font(32),fill='#f0f9ff')
for k,t in enumerate(('Кадр 204 с нуля','20,4 секунды','2:04','204 секунды  /  3:24')):
    d.text((82+327*k,73),t,fill='#78e8d2',font=font(22))
for j,f in enumerate(files):
    fps = 30 if j in [0,3] else 30000/1001
    dur = [142,600,300,3600,10,30,60][j]
    w,h = [(640,360),(1280,720)][int(j>=4)]
    y = 110+j*198
    d.text((17,y+75),'0'+str(j+1),font=font(25),fill='#b5c7dc')
    for k,target in enumerate((204/fps,20.4,124,204)):
        x = 82+327*k
        if target >= dur:
            d.rectangle((x,y,x+319,y+179),fill='#132139')
            d.text((x+160,y+90),'Ролик короче',anchor='mm',font=font(18),fill='#8ba3bb')
            continue
        pos = math.floor(target*fps+1e-6)
        start = pos-3
        # Вход CFR. Берём начало за четверть кадра до первого нужного PTS.
        b = subprocess.check_output([ff,'-v','error','-ss',str((start-.25)/fps),'-i',str(f),
                                     '-frames:v','7','-pix_fmt','rgb24','-f','rawvideo','-'])
        frames = np.frombuffer(b,dtype=np.uint8).reshape((7,h,w,3))
        thumb.paste(Image.fromarray(frames[3]).resize((320,180),Image.Resampling.LANCZOS),(x,y))
        # Смотрим и кадр 203, если начать нумерацию с единицы.
        delta = np.diff(frames.astype('int16'),axis=0)
        all_checks.append(dict(video=j+1,source=f.name,frame=pos,pts=round(pos/fps,4),
                               from_frame=start,to_frame=start+6,
                               mean_abs_step=np.abs(delta).mean(axis=(1,2,3)).round(4).tolist(),
                               changed_pixels_gt_60=(np.abs(delta).max(axis=3)>60).sum(axis=(1,2)).tolist()))
thumb.save(out/'times.jpg',quality=93,subsampling=0)
(out/'times.json').write_text(json.dumps(all_checks,indent=2),encoding='utf-8')
for s in all_checks:
    print(s['video'], s['frame'], s['mean_abs_step'],s['changed_pixels_gt_60'])

def time_digits(src,ff,file6):
    # Один и тот же кадр с обеими надписями для сравнения с остальными.
    base = np.asarray(Image.open(src/'six-29.png').convert('RGB'))[:,:,1]
    result = []
    for x0,x1,y0,y1 in [(344,411,155,181),(195,261,667,690)]:
        pix = subprocess.check_output([ff,'-v','error','-i',str(file6),'-vf',
             f'format=rgb24,crop={x1-x0}:{y1-y0}:{x0}:{y0}','-pix_fmt','rgb24','-f','rawvideo','-'])
        ch=np.frombuffer(pix,dtype=np.uint8).reshape((-1,y1-y0,x1-x0,3))[:,:,:,1]
        ref=base[y0:y1,x0:x1]>165
        for lim in [95,115,130,145]:
            rel=(ch[:,ref]>lim).mean(axis=1)
            first = {str(p): int(np.flatnonzero(rel>=p)[0]) for p in [.01,.5,.95]}
            result.append(dict(crop=[x0,y0,x1,y1],threshold=lim,first=first,
                               at_204=round(float(rel[204]),4),at_850=round(float(rel[850]),4)))
    return result

digits = time_digits(out,ff,files[5])
(out/'digits.json').write_text(json.dumps(digits,indent=2)+'\n',encoding='utf-8')
