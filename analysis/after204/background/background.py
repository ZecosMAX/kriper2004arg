"""Проверка фона «конца». Требуются Python 3, NumPy, Pillow и FFmpeg.
Аргументы — папка с исходными видео и путь к FFmpeg.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
SOURCES = {'h264': 'mPEs-TdmdQk.mp4', 'vp9': 'mPEs-TdmdQk.247.webm'}
SCENES = (('intro',0,650),('middle',650,1500),('end',1500,1799))
TITLES = ('Вступление','Экран RSA','Прощание')
H,W = 720,1280
LUMA = H*W
N = LUMA*3//2
RADIUS = 10
CUTOFF = 95


def planes(frame):
    return [frame[:LUMA].reshape(H,W),*frame[LUMA:].reshape(2,H//2,W//2)]


def collect(path,ff):
    """Сумма всех отсчётов по каждому экрану и максимум яркости для маски."""
    cmd = [ff,'-v','error','-i',str(path),'-pix_fmt','yuv420p','-fps_mode','passthrough',
           '-f','rawvideo','-']
    out = {}
    with subprocess.Popen(cmd,stdout=subprocess.PIPE) as p:
        for name,start,end in SCENES:
            total = np.zeros(N,np.int32)
            mx = np.zeros(LUMA,np.uint8)
            for i in range(start,end):
                raw = p.stdout.read(N)
                if len(raw)!=N:
                    raise RuntimeError(f'{path} — неполный кадр {i}')
                data = np.frombuffer(raw,np.uint8)
                total += data
                np.maximum(mx,data[:LUMA],out=mx)
                if i==12:
                    out['blank']=(mx.copy().reshape(H,W),planes(total/13.))
            out[name] = (mx.reshape(H,W),planes(total/np.float32(end-start)))
        if p.stdout.read(1) or p.wait()!=0:
            raise RuntimeError(f'{path} — неожиданный размер потока или ошибка FFmpeg')
    return out


def dilate(mask,k):
    """Расширение квадратным окном с ребром 2k + 1."""
    padded = np.pad(mask, k)
    sums = np.pad(padded.cumsum(0,dtype=np.int32).cumsum(1,dtype=np.int32),((1,0),(1,0)))
    s = 2*k+1
    return (sums[s:,s:] - sums[:-s,s:] - sums[s:,:-s] + sums[:-s,:-s])>0


def mask_set(a,b,r):
    large = dilate(np.maximum(a,b)>CUTOFF,r)
    small = large.reshape(H//2,2,W//2,2).any(axis=(1,3))
    return large,small,small


def subtract_rows(mean,excluded):
    # Строку вычитаем после усреднения по времени. Сохраняем карту до вычитания.
    bias = np.nanmedian(np.where(excluded,np.nan,mean),axis=1)
    if np.isnan(bias).any():
        raise ValueError('Не осталось участка фона для оценки строки')
    return mean-bias[:,None],bias

def stripes(row):
    # Интерполяция спектра, 160 отсчётов на бин. Вертикальная частота в
    # периодах на кадр одинакова для сопоставления Y (720) и Cb/Cr (360).
    centered = row-row.mean()
    spec = np.abs(np.fft.rfft(centered,n=160*len(row)))
    peak = spec[1:].argmax()+1
    return dict(cycles_per_screen=float(peak)/160,rows_per_cycle=round(len(row)*160/float(peak),5))


def channel(a,b,mask):
    (u,p),(v,q) = [subtract_rows(z,mask) for z in (a,b)]
    shared = np.sign(u)*np.minimum(abs(u),abs(v))*(np.sign(u)==np.sign(v))
    shared[mask] = 0
    values = np.abs(shared[~mask])
    y,x = np.nonzero(np.abs(shared)>=2)
    result = dict(valid_samples=int((~mask).sum()),available_percent=round(float(100*(~mask).mean()),3),
                  samples_ge_2=len(y),in_first_2_columns=int((x<2).sum()),
                  ge_2_elsewhere_xy=[[int(i),int(j)] for i,j in zip(x,y) if i>=2],
                  abs_p999=round(float(np.quantile(values,.999)),5),
                  abs_max=round(float(values.max()),5),
                  row_spectrum=dict(h264=stripes(p),vp9=stripes(q)))
    return result,shared


def draw_maps(maps,measures):
    dark='#0c182b'
    white,soft,teal,amber='#eef5fd','#b4c6de','#78e8d2','#ffcd80'
    page=Image.new('RGB',(1416,1196),dark)
    d=ImageDraw.Draw(page)

    def label(x,y,s,n,color=white,bold=False):
        for f in (('segoeuib.ttf','DejaVuSans-Bold.ttf') if bold else ('segoeui.ttf','DejaVuSans.ttf')):
            try:
                face=ImageFont.truetype(f,n)
                break
            except OSError:
                continue
        else:
            raise OSError('Для иллюстрации нужны Segoe UI или DejaVu Sans')
        d.text((x,y),s,font=face,fill=color,anchor='lm')
    label(32,42,'Слабые детали фона, совпавшие в H.264 и VP9',36,white,True)
    label(32,88,'Каждый экран усреднён по времени. Из каждой строки вычтена медиана фона.',24,soft)
    for k,title in enumerate(('Яркость Y','Цветность Cb','Цветность Cr')):
        label(32+460*k,139,title,23,teal,True)
    for j,(name,start,end) in enumerate(SCENES):
        y=207+303*j
        pitch=measures[name]['Y']['row_spectrum']['h264']['rows_per_cycle']
        s=f'{TITLES[j]}    /    {end-start} кадров    /    шаг горизонтальных полос по яркости ≈ {pitch:.2f} пикс.'.replace('.',',',1)
        label(32,y-26,s,21,white,True)
        for k,(masked,residual) in enumerate(maps[name]):
            # 1 уровень Y/Cb/Cr ≈ 100 уровней на иллюстрации, до насыщения.
            gray=np.uint8(np.clip(128+100*residual,0,255))
            rgb=np.repeat(gray[:,:,None],3,axis=2)
            rgb[masked]=[17,35,57]
            vis=Image.fromarray(rgb).resize((432,243),Image.Resampling.LANCZOS)
            page.paste(vis,(32+k*460,y))
    label(32,1095,'Тёмно-синим закрыты буквы и поле в 10 пикселей вокруг них. Контраст усилен в 100 раз.',23,soft)
    label(32,1134,'Заметнее всего край слева в Cb на последнем экране. Там проходит узкая вертикальная полоса.',23,amber)
    label(32,1170,'В открытых областях читаемых надписей и фигур не видно.',22,white)
    page.save(HERE/'background.png')


def analyze(sources,paths):
    data = dict(source_sha256={i:hashlib.sha256(p.read_bytes()).hexdigest() for i,p in paths.items()},
                format='8-bit YUV 4:2:0, Y 1280x720, Cb + Cr 640x360',
                mask='Y > 95 in any frame in either stream, dilated by square radius in Y pixels',
                coordinate_system='0-based in each native plane',
                shared='Smaller magnitude of the two per-row median residuals if signs agree, else 0',
                results={})
    # В кадрах 0–12 букв ещё нет. Проверяем всю площадь в том числе под
    # местами, где появится текст. Спектр плоских областей здесь ненадёжен.
    (ma,a),(mb,b) = [sources[tag]['blank'] for tag in SOURCES]
    blank=data['blank_control']=dict(start_frame=0,frames=13,
        max_y_h264=int(ma.max()),max_y_vp9=int(mb.max()))
    for k,key in enumerate(('Y','Cb','Cr')):
        record,_=channel(a[k],b[k],np.zeros(a[k].shape,bool))
        record.pop('row_spectrum')
        blank[key]=record
    for r in (5,10,16):
        measurements = data['results'][str(r)] = {}
        maps={}
        for name,start,end in SCENES:
            (ma,a),(mb,b) = [sources[tag][name] for tag in SOURCES]
            masks=mask_set(ma,mb,r)
            record=measurements[name] = dict(start_frame=start,frames=end-start)
            maps[name]=[]
            for k,component in enumerate(('Y','Cb','Cr')):
                result,z=channel(a[k],b[k],masks[k])
                record[component]=result
                maps[name].append((masks[k],z))
            for tag in SOURCES:
                f,g=(record[key]['row_spectrum'][tag]['cycles_per_screen'] for key in ('Y','Cb'))
                record[f'{tag}_abs_cb_alias_error']=round(abs(g-(H/2-f)),5)
            if r==RADIUS:
                print(name,[record[key]['samples_ge_2'] for key in ('Y','Cb','Cr')])
        if r==RADIUS:
            draw_maps(maps,measurements)
    (HERE/'background.json').write_text(json.dumps(data,indent=2)+'\n',encoding='utf-8')


if __name__=='__main__':
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument('folder',type=Path)
    args.add_argument('ffmpeg',nargs='?',default='ffmpeg')
    args=args.parse_args()
    paths={tag:args.folder/src for tag,src in SOURCES.items()}
    video={tag:collect(path,args.ffmpeg) for tag,path in paths.items()}
    analyze(video,paths)
