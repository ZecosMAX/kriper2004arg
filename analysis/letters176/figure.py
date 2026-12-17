"""Иллюстрация на основе извлечённых кадров. Запускается после split.py."""
from pathlib import Path
import json
from PIL import Image,ImageDraw,ImageFont
out=Path(__file__).resolve().parent
base=out.parents[1]
src=base/'evidence'/'end'
data=json.loads((out/'split.json').read_bytes())
front=Image.open(src/'intro.png').convert('RGB')
last=Image.open(src/'last.png').convert('RGB')
page=Image.new('RGB',(1260,991),'#0c182b')
d=ImageDraw.Draw(page)
teal,amber,white,grey='#76ead2','#ffcf7e','#f2f6fd','#b4c6de'
def label(x,y,t,size,color=white,bold=False,anchor='lm',maxx=1232):
    for name in (['segoeuib.ttf','DejaVuSans-Bold.ttf'] if bold else ['segoeui.ttf','DejaVuSans.ttf']):
        try:face=ImageFont.truetype(name,size);break
        except OSError:pass
    else: raise OSError('Нужны шрифты Segoe UI или DejaVu Sans')
    rect=d.textbbox((x,y),t,font=face,anchor=anchor)
    assert rect[0]>0 and rect[2]<maxx,(t,rect)
    d.text((x,y),t,font=face,fill=color,anchor=anchor)
label(40,40,'КРИПЕР 2004    /    «КОНЕЦ»    /    ТОЛЬКО РУССКИЕ БУКВЫ',20,teal,True)
label(40,95,'Граница перед строкой «ДАЛЬШЕ ШИФР»',42,white,True)
img=front.crop((25,28,926,541))
page.paste(img,(40,152))
for j,(y,n) in enumerate(zip([63,130,164,197,265,332,366,398,466,499],data['lengths'])):
    label(987,y+124,str(n),24,teal if j<5 else amber,True,'mm')
d.line((33,423,1226,423),fill='#fdf7e5',width=2)
d.line((1026,157,1026,403),fill=teal,width=4)
d.line((1026,439,1026,753),fill=amber,width=4)
for y,i,n,c in [(258,0,81,teal),(541,1,95,amber)]:
    label(1125,y,str(n),66,c,True,'mm')
    label(1125,y+61,'буква' if not i else 'букв',24,white,False,'mm')
label(1125,656,'78 + 17',22,grey,True,'mm')
small=last.crop((24,298,1247,415)).resize((901,86),Image.Resampling.LANCZOS)
page.paste(small,(40,678))
label(987,721,'17',24,amber,True,'mm')
label(40,815,'В сообщении на доме из первого видео',28,white,True)
label(40,876,'81 буква',34,teal,True)
label(220,876,'+ 11 пробелов + 3 знака препинания  =',28,white,False)
label(772,876,'95 знаков',34,amber,True)
label(40,943,'В UTF-8 это 81 × 2 + 14 = 176 байт. В «конце» получилось 81 + 95 = 176 букв.',24,grey)
page.save(out/'split.png')
