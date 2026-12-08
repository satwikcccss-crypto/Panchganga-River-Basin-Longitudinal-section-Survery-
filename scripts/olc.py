"""Minimal Open Location Code (plus code) encode/decode + short-code recovery."""
A='23456789CFGHJMPQRVWX'
def encode(lat,lon,n=10):
    lat=min(max(lat,-90),90-1e-10)+90; lon=(lon+180)%360
    code=''; res=20.0
    for i in range(5):
        dl=int(lat//res); dn=int(lon//res); lat-=dl*res; lon-=dn*res
        code+=A[dl]+A[dn]; res/=20
        if i==3: code+='+'
    return code[:9]+code[9:11] if n==10 else code
def decode(code):
    c=code.replace('+','').upper(); lat=lon=-0.0; res=20.0; lat=-90; lon=-180
    for i in range(0,min(len(c),10),2):
        lat+=A.index(c[i])*res; lon+=A.index(c[i+1])*res; last=res; res/=20
    extra=c[10:]
    if extra:
        rl=last/5; rn=last/4
        for ch in extra:
            k=A.index(ch); lat+=(k//4)*rl; lon+=(k%4)*rn; rl/=5; rn/=4
        return lat+rl*2.5, lon+rn*2.0  # approx centre
    return lat+last/2, lon+last/2
def recover(short,reflat,reflon):
    full=encode(reflat,reflon)
    pre=full[:9-short.index('+')] if False else None
    n=short.index('+')  # 4 chars before + -> need 4 prefix chars
    pad=8-n
    best=None
    import itertools
    base=encode(reflat,reflon)[:pad]
    # try neighbouring prefixes to handle cell boundaries
    cands=set()
    for dlat in (-1,0,1):
        for dlon in (-1,0,1):
            res=20.0/(20**(pad//2-1))
            cands.add(encode(reflat+dlat*res,reflon+dlon*res)[:pad])
    for p in cands:
        la,lo=decode(p+short)
        d=(la-reflat)**2+(lo-reflon)**2
        if best is None or d<best[0]: best=(d,la,lo,p+short)
    return best[1],best[2],best[3]
