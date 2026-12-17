"""Географическая проверка без сетевых обращений. Python 3."""
import json,math
from pathlib import Path
out=Path(__file__).resolve().parent
letters="0123456789bcdefghjkmnpqrstuvwxyz"
code="5464TGDCKK"
def bounds(text):
    bits=''.join(format(letters.index(q),'05b') for q in text.lower())
    west,east=-180,180
    south,north=-90,90
    for i,c in enumerate(bits):
        if i%2==0:
            center=(west+east)/2
            if c=='1':west=center
            else:east=center
        else:
            center=(north+south)/2
            if c=='1':south=center
            else:north=center
    y=(south+north)/2
    x=(west+east)/2
    scale=math.pi*6371008.8/180
    return dict(code=text,bits=bits,center_lat=y,center_lon=x,south=south,north=north,west=west,east=east,
                width_m=(east-west)*scale*math.cos(math.radians(y)),height_m=(north-south)*scale)
def encode(y,x,n):
    # Independent check using integer bin indices and interleaving.
    nx,ny=(5*n+1)//2,5*n//2
    xb=f'{int(((x+180)/360)*(1<<nx)):0{nx}b}'
    yb=f'{int(((y+90)/180)*(1<<ny)):0{ny}b}'
    b=''.join(xb[i//2] if not i%2 else yb[i//2] for i in range(5*n))
    return ''.join(letters[int(b[i:i+5],2)] for i in range(0,len(b),5))
def main():
    rows=[bounds(code[:n]) for n in range(1,len(code)+1)]
    for v in rows:
        assert encode(v['center_lat'],v['center_lon'],len(v['code']))==v['code'].lower()
    assert encode(-76.884832,-41.930850,10)==code.lower()
    assert encode(42.6,-5.6,5)=='ezs42'
    assert encode(57.64911,10.40744,11)=='u4pruydqqvj'
    print(rows[0],rows[1],rows[3],rows[-1])
    samples=[bounds(code[:4]+p) for p in ['000000','zzzzzz','KKCDGT']]
    box=rows[3]
    assert all(box['south']<=v['center_lat']<=box['north'] and box['west']<=v['center_lon']<=box['east'] for v in samples)
    # The observed fully numeric prefixes constrain latitude. No prior on how the author chose the code.
    examples=[''.join([str(d),str(k)]) for d in range(10) for k in range(10)]
    south=[x for x in examples if bounds(x)['north']<=-60]
    data=dict(prefixes=rows,controls=samples,possible_endings=32**6,
              two_decimal_digits_south_of_60=south,all_decimal_prefixes=len(examples),
              pole_distance_km=(90+rows[-1]['center_lat'])*math.pi*6371.0088/180)
    print(south,data['pole_distance_km'])
    (out/'bounds.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
if __name__=='__main__':main()
