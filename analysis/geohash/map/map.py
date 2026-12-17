"""Карта точки 5464tgdckk. Python 3, NumPy, Pillow.
Запуск: python map.py PATH_TO_SOURCE_DIR [--download]
--download загружает открытые ZIP Natural Earth и GeoNames во входную папку.
"""
from pathlib import Path
import numpy as np,sys,json,zipfile,hashlib,urllib.request
from PIL import Image,ImageDraw,ImageFont
out=Path(__file__).resolve().parent
temp=Path(sys.argv[1])
temp.mkdir(exist_ok=True,parents=True)
base='https://naturalearth.s3.amazonaws.com/10m_'
sources={'ices':base+'physical/ne_10m_antarctic_ice_shelves_polys.zip',
         'land':base+'physical/ne_10m_land.zip',
         'water':base+'physical/ne_10m_geography_marine_polys.zip',
         'georeg':base+'physical/ne_10m_geography_regions_polys.zip',
         'places':base+'cultural/ne_10m_populated_places.zip',
         'aq':'https://download.geonames.org/export/dump/AQ.zip'}
if '--download' in sys.argv:
 for tag,url in sources.items():
  f=temp/(tag+'.zip')
  if not f.exists():
   b=urllib.request.urlopen(url,timeout=60).read()
   f.write_bytes(b)
import struct,math
P=np.array([-41.930850,-76.884832])
def geonames():
 with zipfile.ZipFile(temp/'aq.zip') as ar:
  lines=ar.read('AQ.txt').decode('utf-8').splitlines()
  res=[]
  for s in lines:
   id,n,_,more,lat,lon,t,c,*tail=s.split('\t')
   res.append((int(id),n,float(lon),float(lat),t+'.'+c))
  return res
def dist(v):
 lon0,lat0=np.radians(P)
 lon,lat=np.radians(np.asarray(v)).T
 return 12742.018*np.arcsin(np.sqrt(np.sin((lat-lat0)*.5)**2+np.cos(lat0)*np.cos(lat)*np.sin((lon-lon0)*.5)**2))
def unpack(fn):
 with zipfile.ZipFile(temp/(fn+'.zip')) as ar:
  field=lambda s: ar.read(next(n for n in ar.namelist() if n.endswith(s)))
  db=field('.dbf')
  shp=field('.shp')
  length,header,width=struct.unpack_from('<IHH',db,4)
  keys=[]
  for p0 in range(32,header-1,32):
   if db[p0]==13:break
   key=db[p0:p0+11].split(b'\x00')[0].decode('ascii')
   w=db[p0+16]
   keys.append((key,w))
  pos=100
  for i in range(length):
   rec,n=struct.unpack_from('>2i',shp,pos)
   k=pos+8
   pos+=8+n*2
   kind=struct.unpack_from('<i',shp,k)[0]
   if kind==0:continue
   if kind==1:
    chunks=[np.frombuffer(shp,dtype='<d',count=2,offset=k+4).reshape(1,2)]
   else:
    x1,y1,x2,y2,parts,count=struct.unpack_from('<4dii',shp,k+4)
    if y1>-50:continue
    index=np.frombuffer(shp,dtype='<i4',count=parts,offset=k+44)
    coords=np.frombuffer(shp,dtype='<d',count=count*2,offset=k+44+4*parts).reshape(-1,2)
    chunks=np.split(coords,index[1:])
   at=header+i*width+1;data={}
   for key,w in keys:
    data[key]=db[at:at+w].strip().decode('utf-8','replace')
    at+=w
   yield data,chunks
def contains(arr,p=P):
 xx,yy=arr.T
 cross=(yy[:-1]>p[1])!=(yy[1:]>p[1])
 a,b=arr[:-1][cross].T
 c,d=arr[1:][cross].T
 return bool(int(((a+(p[1]-b)*(c-a)/(d-b))>p[0]).sum())%2)

def project(v):
 λ0,φ0=np.radians(P)
 λ,φ=np.radians(np.asarray(v)).T
 X=np.cos(φ)*np.sin(λ-λ0)
 Y=np.cos(φ0)*np.sin(φ)-np.sin(φ0)*np.cos(φ)*np.cos(λ-λ0)
 k=dist(v)/np.maximum(1e-14,np.hypot(X,Y))
 return np.column_stack((k*X,k*Y))
def nearest(cs):
 result=(np.inf,None)
 for arr in cs:
  if len(arr)<2 or np.min(arr[:,1])>-60:continue
  # Each source edge is a straight line in lon, lat. Subdivide candidates near the test point.
  x0,y0=arr[:-1].T
  x1,y1=arr[1:].T
  ok=(np.maximum(x0,x1)>-68)&(np.minimum(x0,x1)<-20)&(np.minimum(y0,y1)<-70)&(np.maximum(y0,y1)>-86)
  a=arr[:-1][ok];b=arr[1:][ok]
  if len(a)==0: continue
  steps=np.linspace(0,1,16)[:-1]
  v=((a[:,None,:]+(b-a)[:,None,:]*steps[None,:,None])).reshape(-1,2)
  u=v+np.repeat((b-a)/15,15,axis=0)
  first=project(v)
  span=project(u)-first
  t=np.clip(-np.sum(first*span,axis=1)/np.maximum(1e-17,np.sum(span*span,axis=1)),0,1)
  q=v+t[:,None]*(u-v)
  dd=dist(q)
  ix=dd.argmin()
  if dd[ix]<result[0]: result=(dd[ix],q[ix])
 return result
def info(tag):
 f=temp/(tag+'.zip')
 with zipfile.ZipFile(f) as z:
  version=next((z.read(i).decode().strip() for i in z.namelist() if i.endswith('VERSION.txt')),None)
  return dict(url=sources[tag],sha256=hashlib.sha256(f.read_bytes()).hexdigest(),version=version)
details=dict(lon_lat=P.tolist(),radius_km=6371.009,source={t:info(t) for t in sources},
             attribution='Made with Natural Earth. GeoNames.org CC BY 4.0, AQ.txt. Calculations and map from public data.',
             license='https://creativecommons.org/licenses/by/4.0/',inside={},nearby={})
layers={f:list(unpack(f)) for f in sources if f!='aq'}
for tag,layer in layers.items():
 if tag=='places': continue
 begin=[];around=[]
 for d,cs in layer:
  name=d.get('name',d.get("NAME",tag))
  if sum(contains(v) for v in cs)%2:begin.append(name)
  km,q=nearest(cs)
  if km<350:around.append(dict(name=name,distance_km=float(km),lon_lat=q.tolist()))
 details['inside'][tag]=begin
 details['nearby'][tag]=sorted(around,key=lambda x:x['distance_km'])
gn=geonames()
details['geonames_count']=len(gn)
details['geonames_nearest']=[dict(id=q[0],name=q[1],lon_lat=q[2:4],kind=q[4],distance_km=float(km)) for km,q in sorted(zip(dist([q[2:4] for q in gn]),gn))[:10]]
details['ne_station_nearest']=sorted([dict(name=d['NAME'],lon_lat=c[0][0].tolist(),distance_km=float(dist(c[0])[0])) for d,c in layers['places'] if d['FEATURECLA']=='Scientific station'],key=lambda x:x['distance_km'])[:3]
assert details['inside']['water']==['Weddell Sea'] and not details['inside']['ices'] and not details['inside']['land']
(out/'map.json').write_text(json.dumps(details,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
D=2
W,H=1320,912
page=Image.new('RGB',(W*D,H*D),'#101e31')
canvas=Image.new('RGB',(1248*D,610*D),'#163b54')
d=ImageDraw.Draw(canvas)
def put(draw,x,y,text,sz,color,bold=False,anchor='lm',halo=None):
 for face in (['segoeuib.ttf','DejaVuSans-Bold.ttf'] if bold else ['segoeui.ttf','DejaVuSans.ttf']):
  try:font=ImageFont.truetype(face,sz*D);break
  except OSError:pass
 draw.text((int(x*D),int(y*D)),text,fill=color,font=font,anchor=anchor,stroke_width=0 if halo is None else 2*D,stroke_fill=halo)
def label(*args,**kw):put(d,*args,**kw)
factor=1.65
def pix(coords):
 xy=project(coords)*[factor,-factor]+[624,165]
 return [tuple(x) for x in np.rint(xy*D).astype(int)]
for tag,fill,edge in [('ices','#9ed8e5','#d0f9fc'),('land','#e6eee8','#e6eee8')]:
 for props,segments in layers[tag]:
  for pts in segments:
   if pts[:,1].min()>-66:continue
   if len(pts)<3:continue
   xy=pix(pts)
   d.polygon(xy,fill,outline=edge,width=1*D)
for lat in range(-80,-73):
 d.line(pix(np.column_stack([np.linspace(-78,-10,401),np.full(401,lat)])),fill='#7c9daa',width=1)
for lon in range(-65,-14,5):
 d.line(pix(np.column_stack([np.full(201,lon),np.linspace(-85,-64,201)])),fill='#7c9daa',width=1)
def dot(coord,r,color,outline):
 x,y=pix([coord])[0]
 d.ellipse((x-r*D,y-r*D,x+r*D,y+r*D),fill=color,outline=outline,width=2*D)
 return x/D,y/D
def line(points,fill,width):
 d.line([(round(x*D),round(y*D)) for x,y in points],fill=fill,width=D*width)
cream='#eaf7fd';gold='#ffd176';sea='#163b54'
near=details['nearby']['ices'][0]
xy=project([near['lon_lat']])[0]*[factor,-factor]+[624,165]
for i in range(0,20,2):
 line([[624+(xy[0]-624)*k/20,165+(xy[1]-165)*k/20] for k in (i,i+1)],gold,2)
dot(near['lon_lat'],4,gold,sea)
dot(P,11,gold,'#071625')
label(648,157,'5464TGDCKK',27,gold,True,halo=sea)
label(610,264,'≈ 126 км',20,gold,True,'rm',sea)
label(300,106,'МОРЕ УЭДДЕЛЛА',29,'#80cddd',True,'mm',sea)
station=details['ne_station_nearest'][0]
xx,yy=dot(station['lon_lat'],6,'#163b54',cream)
label(xx+12,yy-17,'Бельграно II',19,cream,True,'lm',sea)
label(224,527,'Ронне',25,'#153e56',True,'mm')
label(716,535,'Фильхнер',25,'#153e56',True,'mm')
label(471,468,'о. Беркнер',19,'#153e56',True,'mm')
line([(50,58),(50,125)],cream,2)
line([(41,74),(50,58),(59,74)],cream,2)
label(50,34,'С',19,cream,True,'mm')
line([(1050,49),(1050,60),(1050+100*factor,60),(1050+100*factor,49)],cream,2)
label(1050+50*factor,31,'100 км',18,cream,True,'mm')
page.paste(canvas,(36*D,140*D))
d=ImageDraw.Draw(page)
label(36,43,'АНТАРКТИКА    /    76,884832° Ю. Ш.    41,930850° З. Д.',21,'#7aded3',True)
label(36,96,'Точка в море Уэдделла, к северу от ледника Фильхнера',38,cream,True)
for x,val,txt in [(36,sea,'Море'),(206,'#9ed8e5','Шельфовые ледники'),(537,'#e6eee8','Суша и покровный лёд')]:
 d.rectangle((x*D,778*D,(x+29)*D,800*D),fill=val,outline='#8ca1b1',width=1*D)
 label(x+41,789,txt,21,cream)
label(36,842,'Расстояние измерено до границы на карте. Положение ледового фронта меняется.',22,'#bbcbda')
label(36,881,'Natural Earth, 1:10 млн   ·   Азимутальная равнопромежуточная проекция с центром в точке',19,'#a4bacc')
page.resize((W,H),Image.Resampling.LANCZOS).save(out/'map.png')
