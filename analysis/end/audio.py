from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
import json,sys,subprocess
from scan import FF, VID, ROOT, HERE
def decode_sound(path):
    pcm=subprocess.check_output([FF,'-v','error','-i',str(path),'-ac','2','-ar','48000','-f','f32le','-'])
    return np.frombuffer(pcm,'<f4').reshape(-1,2).astype('float64')
def spectral(sig):
    # 80 ms, 20 ms step
    frames=np.lib.stride_tricks.sliding_window_view(sig,3840)[::960]
    s=20*np.log10(1e-10+np.abs(np.fft.rfft(frames*np.hanning(3840),axis=1))/960)
    return s
def music(sig):
    # Fast autocorrelation — look for a repeated waveform.
    n=2**int(np.ceil(np.log2(2*len(sig))))
    f=np.fft.rfft(sig,n)
    cor=np.fft.irfft(f*f.conj(),n)[:len(sig)]
    energy=np.r_[0,np.cumsum(sig**2)]
    r=cor/(np.sqrt(energy[:0:-1]*(energy[-1]-energy[:-1]))+1.e-12)
    stride=4800
    bound=int(50*48000)
    peaks=np.abs(r[:bound]).reshape(-1,stride).argmax(axis=1)+np.arange(0,bound,stride)
    return [(round(i/48000,6),round(float(r[i]),4)) for i in sorted(peaks[10:],key=lambda idx:-abs(r[idx]))[:6]]

def examine():
    results={}
    for ext in ['webm','140.m4a']:
        a=decode_sound(ROOT/f'{VID}.{ext}')
        results[ext]={}
        for name,sig in [('mid',a.mean(axis=1)),('side',(a[:,0]-a[:,1])/2)]:
            s=spectral(sig)
            db=20*np.log10(np.std(sig))
            # Compare the spectrum in different parts of the clip.
            results[ext][name]=dict(rms_db=round(float(db),3),correlation_peaks=music(sig))
            if ext=='webm':
                for low,high in [(0,1500),(0,19500)]:
                    v=s[:,round(low/12.5):round(high/12.5)].T[::-1]
                    v=Image.fromarray(np.uint8(np.clip((v+100)*3,0,255)))
                    v.resize((1140,255)).save(ROOT/f'{name}-{high}.png')
            del s
    (HERE/'audio.json').write_text(json.dumps(results,indent=2))
    print(results)
if __name__=='__main__': examine()
