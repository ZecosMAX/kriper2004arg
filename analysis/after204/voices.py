"""Отмеченные голосом три вставки. Те же аргументы, что у sync.py."""
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
import json,sys,subprocess
root=Path(sys.argv[1])
ff=sys.argv[2] if len(sys.argv)>2 else 'ffmpeg'
out=Path(__file__).resolve().parent
data=json.loads((out/'sync.json').read_bytes())
from io import BytesIO
def frame(path,n):
    raw=subprocess.check_output([ff,'-v','error','-i',str(path),'-vf',f'select=eq(n\\,{n})','-frames:v','1','-c:v','png','-f','image2pipe','-'])
    return Image.open(BytesIO(raw)).convert('RGB')

page=Image.new('RGB',(1416,856),'#0c182b')
d=ImageDraw.Draw(page)
teal,amber,white,grey='#76ead2','#ffcf7e','#f2f6fd','#b4c6de'
def label(x,y,t,size,color=white,bold=False,anchor='lm'):
    for name in (['segoeuib.ttf','DejaVuSans-Bold.ttf'] if bold else ['segoeui.ttf','DejaVuSans.ttf']):
        try:face=ImageFont.truetype(name,size);break
        except OSError:pass
    assert d.textbbox((x,y),t,font=face,anchor=anchor)[2]<1416,t
    d.text((x,y),t,font=face,fill=color,anchor=anchor)
label(40,38,'КРИПЕР 2004    /    «0 0»    /    РУССКАЯ ДОРОЖКА',20,teal,True)
label(40,94,'Три повтора «This serves a purpose»',41,white,True)
label(40,155,'Время начала каждого фрагмента длительностью 1,94 с. Порядок соответствует звуку.',24,grey)
for i,(t,k) in enumerate(data['voice_order']):
    x=40+122*i
    color=amber if k=='yes' else grey
    d.rounded_rectangle((x,207,x+107,277),radius=8,fill=amber if k=='yes' else '#223750')
    label(x+54,241,str(i+1),31,'#0c182b' if k=='yes' else white,True,'mm')
    label(x+54,309,('%.2f'%t).replace('.',',')+' с',18,color,False,'mm')
label(40,371,'Серым отмечено «This serves no purpose». Жёлтым — та же фраза без отрицания.',23,grey)
for i,(title,sec,n) in enumerate([('Часы',45,4),('Двоичный дом',74,7),('Автомат Polybius',124,11)]):
    x=40+452*i
    im=frame(root/'LXYMa45krME.tgcheck.mp4',sec*30)
    page.paste(im.resize((431,243),Image.Resampling.LANCZOS),(x,429))
    label(x,707,f'{sec//60}:{sec%60:02d}   {title}',23,amber,True)
    label(x,750,'Фрагмент №'+str(n),21,grey)
label(40,815,'Это номера реплик в звуке. На скриншоте с Двача числа 4, 6 и 10 обозначают места в первой ссылке.',23,white)
page.save(out/'voice.jpg',quality=95,subsampling=0)
