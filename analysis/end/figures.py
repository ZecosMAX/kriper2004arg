from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import numpy as np
from PIL import ImageFilter
import json,sys
D=Path(__file__).resolve().parent
root=Path(sys.argv[1])
bg='#0C1628';fg='#F3F7FF';dim='#B4C7DD';aqua='#70E9CC';gold='#FFCB61'
def f(n,b=False):
 return ImageFont.truetype('C:/Windows/Fonts/segoeui'+('b' if b else '')+'.ttf',n)
def paint(size,header,sub):
 global canvas,d
 canvas=Image.new('RGB',size,bg)
 d=ImageDraw.Draw(canvas)
 d.text((40,24),header,fg,f(37,True));d.text((40,81),sub,dim,f(23))
def note(x,y,label,bold=False): d.text((x,y),label,aqua if bold else dim,f(23,bold))
paint((1200,883),'Что меняется на экране с шифром','00:21,69–00:50,05    /    850 кадров в каждой версии    /    1280 × 720')
maps={}
for j,(code,formatname) in enumerate([('h264','H.264'),('vp9','VP9')]):
 for k,stage in enumerate(('rsa','end')):
  name=f'{code}-{stage}'
  hi=np.array(Image.open(root/f'{name}-max.png'))
  lo=np.array(Image.open(root/f'{name}-min.png'))
  diff=hi-lo
  mask=np.array(Image.fromarray(((hi>90)*255).astype('uint8')).filter(ImageFilter.MaxFilter(11)))==0
  maps[name]=dict(background_pixels=int(mask.sum()),max_background_change=int(diff[mask].max()),dark_and_bright=int(((lo<=80)&(hi>=140)).sum()))
  if stage=='rsa':
   col=40+570*j
   note(col,148,formatname+'    /    Изменения яркости',True)
   im=Image.fromarray(diff).resize((550,309))
   canvas.paste(im.point(lambda n:min(n*9,255)),(col,198))
   note(col,529,'На фоне максимум '+str(diff[mask].max())+' из 255')
   note(col,571,'На всём экране максимум '+str(diff.max())+' из 255')
d.rounded_rectangle((40,642,1160,841),14,fill='#172841')
d.text((69,663),'Переходов от тёмного фона к яркости текста не найдено',fg,f(29,True))
for i,line in enumerate(['Для каждого пикселя из максимума вычтен минимум. Контраст карты усилен в 9 раз.',
                        'Проверка ищет изменение от 80 и ниже до 140 и выше в обе стороны.',
                        'Измерение фона исключает буквы и область в 5 пикселей вокруг них.']):
 note(69,715+i*36,line)
canvas.save(D/'video.png')
print(maps)
paint((1220,861),'Повторы в звуковой дорожке','Стерео Opus, 48 кГц    /    окно 80 мс, шаг 20 мс    /    частота растёт снизу вверх')
for i,(mode,label) in enumerate([('mid','Сумма каналов'),('side','Разность каналов')]):
 y=140+i*336
 note(40,y,label+'    /    0–19,5 кГц',True)
 canvas.paste(Image.open(root/f'{mode}-19500.png'),(40,y+41))
 for sec in range(0,61,10):
  x=40+19*sec
  d.text((x,y+300),str(sec)+' с',dim,f(18),anchor='mt')
canvas.save(D/'audio.png')
(D/'contrast.json').write_text(json.dumps(maps,indent=2))
