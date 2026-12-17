"""Быстрое Морзе из ролика «0 0». Запуск аналогичен tones.py."""
from pathlib import Path
import numpy as np
import runpy,sys,json
out=Path(__file__).resolve().parent
root=Path(sys.argv[1])
lib=runpy.run_path(str(out/'tones.py'))
morse=lib['morse'].copy()
morse.update({'.-.-.-':'.','-..-.':'/','..--..':'?','-...-':'='})
sr=8000
def read(name):return lib['decode'](root/name,sr)
def fastpulses(s,sr=8000):
    # Extract the analytic amplitude of 1000 Hz by coherent demodulation.
    h=sr//1000
    n=h*10
    x=s*np.exp(-2j*np.pi*1000/sr*np.arange(len(s)))
    cs=np.r_[0,np.cumsum(x)]
    power=np.abs(cs[n::h]-cs[:-n:h])*2/n
    return 20*np.log10(1.e-10+power)
def active(z,level):
    flag=z>level
    ixs=np.flatnonzero(np.diff(np.r_[0,flag,0])).reshape(-1,2)
    return [(int(a)+5,int(b)+5) for a,b in ixs if b-a>10]

def demod(ev):
    groups=[]
    for j,(a,b) in enumerate(ev):
        if not groups or a-ev[j-1][1]>45:groups.append('')
        groups[-1]+='.' if b-a<46 else '-'
    return ''.join(morse.get(g,'?') for g in groups)
def look(x,ref):
    # Ненормированная по громкости музыки оценка коэффициента примеси эталона.
    n=2**int(np.ceil(np.log2(len(x)+len(ref))))
    z=np.fft.irfft(np.fft.rfft(ref[::-1],n)*np.fft.rfft(x,n),n)[len(ref)-1:len(x)]
    i=int(abs(z).argmax())
    return dict(shift=i/sr,level_relative_dB=float(20*np.log10(abs(z[i])/(ref@ref)+1e-12)))
def main():
    first=read('LXYMa45krME.sync.webm').mean(1)
    ref=first[round(3.2*sr):round(8.99*sr)]
    data={}
    for file in ('mPEs-TdmdQk.webm','mPEs-TdmdQk.140.m4a'):
        a=read(file)
        for tag,x in [('original',first[:10*sr]),('mid',a.mean(1)),('side',(a[:,0]-a[:,1])/2)]:
            z=fastpulses(x)
            ev=active(z,-24)
            r=dict(count=len(ev),decoded=demod(ev),peak_dB=float(z.max()),events_ms=ev,
                   reference_test=look(x,ref))
            if tag!='original':
                mixed=x.copy()
                mixed[20*sr:20*sr+len(ref)]+=.01*ref
                r['added_minus40dB']=look(mixed,ref)
            data[file+'_'+tag]=r
            print(file,tag,len(ev),r['decoded'],r['reference_test'],r.get('added_minus40dB'))
    (out/'prefix.json').write_text(json.dumps(data,indent=2)+'\n',encoding='utf-8')
if __name__=='__main__':main()
