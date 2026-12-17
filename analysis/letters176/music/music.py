"""Сопоставление звуков роликов №6 и №7. Аргументы — каталог Opus и FFmpeg."""
from pathlib import Path
import numpy as np
import json,sys,subprocess
root=Path(sys.argv[1])
ff=sys.argv[2] if len(sys.argv)>2 else 'ffmpeg'
out=Path(__file__).resolve().parent
SR=12000
def read_audio(path):
 return np.frombuffer(subprocess.check_output([ff,'-v','error','-i',str(path),'-ac','2','-ar','12000','-f','f32le','-']),'<f4').reshape(-1,2).astype(float)
sources=[root/f for f in ['EpVLMRupVRE.checksong.webm','mPEs-TdmdQk.webm']]
a,b=map(read_audio,sources)

a=a[:30*SR]
b=b[:60*SR]


def channels(x):
 return {'mid':x.mean(1),'side':(x[:,0]-x[:,1])/2}


def unit(x):
 return x/np.maximum(np.linalg.norm(x,axis=1,keepdims=True),1e-8)


def fingerprint(sig):
 # Признаки спектра раз в 50 мс. Логарифмические полосы с полутоновым шагом.
 frames=np.lib.stride_tricks.sliding_window_view(sig,2048)[::600]
 spec=abs(np.fft.rfft(frames*np.hanning(2048),axis=1))
 hz=100*2**(np.arange(67)/12)
 y=np.array([np.max(spec[:,round(f*2048/SR):max(round(f*2048/SR)+1,round(g*2048/SR))],axis=1) for f,g in zip(hz,hz[1:])]).T
 x=np.log(y+1e-5)
 return (x-x.mean(0))/np.maximum(.05,x.std(0))


def speed_test(x,y):
 # Положительный сдвиг означает более быструю и высокую версию №6 в №7.
 res=[]
 for step in range(-12,13):
  speed=2**(step/12)
  i=max(0,-step)
  j=max(0,step)
  lx=unit(x[:,i:i+66-abs(step)])
  ly=unit(y[:,j:j+66-abs(step)])
  sim=np.einsum('ij,kj->ik',lx,ly)
  for ratio in ({1.,speed}):
   # Окна 3 с из №6 через 0,25 с. Все допустимые начала в №7.
   shift=np.rint(np.arange(60)/ratio).astype(int)
   starts=np.arange(0,len(x)-59,5)
   targets=np.arange(0,len(y)-shift[-1])
   z=np.zeros((len(starts),len(targets)))
   for t,d in enumerate(shift):
    z+=sim[starts[:,None]+t,targets[None,:]+d]
   h,k=np.unravel_index(z.argmax(),z.shape)
   res.append(dict(pitch_semitones=step,speed=round(ratio,5),start6=float(starts[h]/20),start7=float(k/20),score=round(float(z[h,k]/60),5)))
 return sorted(res,key=lambda r:-r['score'])


def corr(x,y):
 # Первая разность уменьшает влияние сильного общего баса.
 x=np.diff(x,prepend=x[0]);y=np.diff(y,prepend=y[0])
 n=2*SR
 power=np.r_[0,np.cumsum(y*y)]
 den=np.sqrt(np.maximum(0,power[n:]-power[:-n]))
 size=2**int(np.ceil(np.log2(n+len(y))))
 yf=np.fft.rfft(y,size)
 rows=[]
 for t in range(0,len(x)-n+1,SR):
  clip=x[t:t+n]
  score=np.fft.irfft(yf*np.fft.rfft(clip,size).conj(),size)[:len(den)]/(np.linalg.norm(clip)*den+1e-12)
  i=int(abs(score).argmax())
  rows.append(dict(start6=t/SR,start7=round(i/SR,6),correlation=round(float(score[i]),5)))
 return sorted(rows,key=lambda r:-abs(r['correlation']))


if __name__=='__main__':
 data={}
 for name,x in channels(a).items():
  y=channels(b)[name]
  fx,fy=fingerprint(x),fingerprint(y)
  r=corr(x,y)
  s=speed_test(fx,fy)
  print(name,r[:2],s[:3],flush=True)
  data[name]=dict(correlation=r,similarity=s)
  if name=='mid':
   # Подменяем фрагмент заведомо известной копией, ускоренной на три полутона.
   test=y.copy()
   sel=np.arange(5*SR)*2**(3/12)
   test[10*SR:15*SR]=np.interp(sel,np.arange(len(x)),x)
   ctrl=speed_test(fx,fingerprint(test))
   print('control',ctrl[:2],flush=True)
   data['control_injected_6_into_7_at_10s_plus_3_semitones']=ctrl[:3]
 (out/'music.json').write_text(json.dumps(data,indent=2)+'\n',encoding='utf-8')
