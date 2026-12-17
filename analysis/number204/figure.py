"""Сопоставление чисел и всех вхождений буквы Ч на трёх экранах."""
from pathlib import Path
import json
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
screens = HERE.parents[1] / 'evidence' / 'end'
measurements = json.loads((HERE/'check.json').read_text(encoding='utf-8'))
stats = measurements['counts']
pics = {'six':Image.open(HERE/'six-29.png').convert('RGB'),
        'intro':Image.open(screens/'intro.png').convert('RGB'),
        'last':Image.open(screens/'last.png').convert('RGB')}
out = Image.new('RGB',(1320,855),'#0c182b')
d = ImageDraw.Draw(out)
white, teal, grey, amber, line = '#f2f6fd', '#76ead2', '#b5c7dc', '#ffcf7f', '#334863'


def label(x,y,t,size,color=white,bold=False,anchor='lm'):
    for face in (('segoeuib.ttf', 'DejaVuSans-Bold.ttf') if bold else ('segoeui.ttf','DejaVuSans.ttf')):
        try:
            font = ImageFont.truetype(face,size)
            break
        except OSError:
            pass
    else:
        raise RuntimeError('Для иллюстрации нужны Segoe UI или DejaVu Sans')
    box = d.textbbox((x,y),t,font=font,anchor=anchor)
    assert 0 < box[0] and box[2] < out.width, (box,t)
    d.text((x,y),t,font=font,fill=color,anchor=anchor)


def divider(y):
    d.line((38,y,1282,y),fill=line,width=2)


def strip(box,key,x,y,width):
    im = pics[key].crop(box)
    h = round(width*im.height/im.width)
    out.paste(im.resize((width,h),Image.Resampling.LANCZOS),(x,y))


label(40,38,'КРИПЕР 2004     /     РОЛИКИ 6 И 7',20,teal,True)
label(40,95,'Откуда в прощании могло взяться 100 000',41,white,True)
label(40,166,'№6   /   0:29',24,grey,True)
strip((183,246,1044,282),'six',236,143,1044)
label(40,235,'№7   /   0:51',24,grey,True)
strip((32,327,1237,394),'last',236,206,1044)
label(236,312,'0,001 %  =  1 из 100 000',34,amber,True)
label(686,312,'В ролике №7 это число лет.',26,grey)
divider(360)
label(40,404,'Сколько букв в русском тексте',32,white,True)
for y,part,title in [(478,'six','№6'),(550,'seven','№7')]:
    size = stats[part]['letters']
    label(40,y,title,24,grey,True)
    d.rectangle((137,y-21,137+size*2.5,y+21),fill=teal if part=='six' else amber)
    label(157,y,str(size),28,'#0c182b',True)
label(608,549,'159 во вступлении и 17 на последнем экране',25,grey)
divider(606)
label(40,650,'Можно ли собрать второй текст из букв первого?',32,white,True)
label(40,716,'№6',24,grey,True)
label(138,716,'1 буква Ч',25,teal,True)
label(356,716,'уточняющее',26,white)
label(40,770,'№7',24,grey,True)
label(138,770,'6 букв Ч',25,amber,True)
label(356,770,'короче, через, кончились, чувак, встречи, через',26,white)
label(40,820,'При выборе без повторного использования позиций не хватает пяти Ч и по одной У, К и Ф.',23,grey)
assert stats['six']['frequency']['Ч']==1 and stats['seven']['frequency']['Ч']==6
out.save(HERE/'compare.png')
