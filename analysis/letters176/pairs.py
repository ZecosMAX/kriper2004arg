"""Проверка 33 букв и 33 слов. Нужны NumPy, Pillow и spaces.py из этой папки."""
from spaces import out,analysis,letters,lib,save,t,h
from collections import Counter
import numpy as np,re
# Transcription of the sentence above EpqVLMZRup2VRE in episode 5.
sentence="вы слишком далеко зашли. это уже перебор"
z=letters(sentence)
seven=' '.join(lib['INTRO']['TEXT']+[lib['LAST']])
words=re.findall('[А-ЯЁ]+',seven)
bangs=lib['INTRO']['TEXT'][-1].count('!')
assert len(z)==len(words)==bangs==33
def analysis_for_pairs():
    matrix=np.array([[ch in w for w in words] for ch in z],dtype=np.int16)
    front=np.arange(33)
    def score(roworder):
        return matrix[roworder,front].sum(-1)
    results={}
    for name,ids in [('forward',front),('reverse',front[::-1])]:
        v=[int(score(np.roll(ids,k))) for k in range(33)]
        results[name]=dict(shifts=v,mean=float(np.mean(v)),at_least_as_high_as_zero=sum(a>=v[0] for a in v))
    observed=int(score(front))
    rng=np.random.default_rng(20261217)
    counts=np.zeros(34,dtype=int)
    maxcounts=counts.copy()
    # Null model preserves all of the letters and all of the words.
    for block in range(100):
        batch=rng.permuted(np.broadcast_to(front,(1000,len(front))),axis=1)
        same=score(batch)
        counts+=np.bincount(same,minlength=34)
        best=np.maximum.reduce([score(np.roll(batch,j,axis=1)) for j in range(len(front))])
        maxcounts+=np.bincount(best,minlength=34)
    best=max(results['forward']['shifts'])
    baseline=dict(trials=int(counts.sum()),seed=20261217,hist=counts.tolist(),
                  as_good_direct=int(counts[observed:].sum()),best_hist=maxcounts.tolist(),
                  as_good_best=int(maxcounts[best:].sum()))
    return dict(sentence=sentence,letters=z,words=words,exclamations=bangs,all_tokens=len(seven.split()),
                rows=[dict(i=i+1,c=c,w=w,match=c in w) for i,(c,w) in enumerate(zip(z,words))],
                direct=''.join(c for c,w in zip(z,words) if c in w),permutations=baseline,**results)
def windows(src):
    # Only complete UTF-8 characters at both boundaries. Spaces at either edge are retained.
    cut=[0]
    for c in src:cut.append(cut[-1]+len(c.encode()))
    pos={n:i for i,n in enumerate(cut)}
    slices=[src[i:pos[n+176]] for i,n in enumerate(cut) if n+176 in pos]
    hist=Counter(s.count(' ') for s in slices)
    return dict(n=len(slices),eleven=hist[11],distribution=dict(sorted(hist.items())),
                example=next((x for x in slices if x.count(' ')==11),None))
if __name__=='__main__':
    data=analysis_for_pairs()
    data['windows']={k:windows(src) for k,src in [('six',' '.join(lib['SIX'])),('seven',seven),('house',t)]}
    save('pairs.json',data)
    print(data['permutations'],data['forward'],data['reverse'],data['windows'])
