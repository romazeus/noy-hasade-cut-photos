"""The cut a photo really gets, when the judge will not vouch for the engines' own: first what a person decided about this very photo (eye.json), and until
somebody has looked, the safe one. Every photo leaves here with a cut; none leaves with a white square.

eye.json: {photo's path: {"of": the first 12 of the photo's sha256, "do": [...]}}. No "do" = looked at, and the engines' own cut is right. "of" ties it to the
photo that was looked at: a new photo under an old name is looked at again. Shapes are in hundredths of the photo's own width and height."""
import hashlib,json,os,sys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from fuse import *
from PIL import ImageDraw
HERE=os.path.dirname(os.path.abspath(__file__)); EYE=json.load(open(HERE+'/eye.json',encoding='utf8'))
def photo(n): return glob.glob(f'{W}/photos/{n}.*')[0]
def seen(n,key):
    """what a person decided about this photo: None when nobody has looked at it"""
    e=EYE.get(key); return e if e and hashlib.sha256(open(photo(n),'rb').read()).hexdigest().startswith(e['of']) else None
def decided(key):
    """what was decided about this photo, as a short name: a list that was made by an older decision is made again"""
    e=EYE.get(key); return hashlib.sha256(json.dumps(e,sort_keys=True).encode()).hexdigest()[:8] if e else None
def _draw(s,put,z=3):
    m=Image.new('L',(s[0]*z,s[1]*z),0); put(ImageDraw.Draw(m),s[0]*z/100,s[1]*z/100); return np.asarray(m.resize(s,Image.LANCZOS)).astype(np.float32)/255
def poly(s,p): return _draw(s,lambda d,x,y:d.polygon([(a*x,b*y) for a,b in p],fill=255))
def oval(s,c): cx,cy,rx=c[:3]; ry=c[3] if len(c)>3 else rx*s[0]/s[1]; return _draw(s,lambda d,x,y:d.ellipse([(cx-rx)*x,(cy-ry)*y,(cx+rx)*x,(cy+ry)*y],fill=255))
def rounded(s,c): a,b,e,f,r=c; return _draw(s,lambda d,x,y:d.rounded_rectangle([a*x,b*y,e*x,f*y],r*x,fill=255))
def whole(I,t):
    """everything the white ground does not reach"""
    k=nd.binary_opening(nd.binary_fill_holes(~ground(dist(I),t)),iterations=2); l,n=nd.label(k)
    if not n: return k
    s=nd.sum(k,l,range(1,n+1)); return np.isin(l,[i+1 for i in range(n) if s[i]>.01*max(s)])
def soft(k): return np.clip(nd.gaussian_filter(nd.binary_erosion(k,iterations=1).astype(np.float32),.8),0,1)
def box(s,x0,x1,y0,y1): return slice(round(y0*s[1]/100),round(y1*s[1]/100)),slice(round(x0*s[0]/100),round(x1*s[0]/100)+1)
# Each takes the photo I, its cut a, the photo's size s, and answers both. I is a copy: a badge that stands on the pack is painted over, never the photo itself.
def erase(I,a,s,p): return I,a*(1-poly(s,p))                                     # a panel beside the product
def erase_oval(I,a,s,c): return I,a*(1-oval(s,c))
def only(I,a,s,p): return I,a*poly(s,p)                                           # the product ends here
def is_poly(I,a,s,p): return I,poly(s,p)                                          # the product IS this shape
def is_smooth(I,a,s,p): b=s[0]*.011; return I,np.clip((nd.gaussian_filter(poly(s,p),b)-.5)*b*1.6+.5,0,1)
def is_oval(I,a,s,*c): return I,np.maximum.reduce([oval(s,q) for q in c])
def is_rounded(I,a,s,c): return I,rounded(s,c)
def is_whole(I,a,s,t): return I,soft(whole(I,t))
def add_poly(I,a,s,p): return I,np.maximum(a,poly(s,p))                           # a part the engines tore off
def add_whole(I,a,s,p,t): return I,np.maximum(a,soft(whole(I,t))*poly(s,p))
def is_coloured(I,a,s,p): k=nd.binary_opening(nd.binary_fill_holes(nd.binary_closing((chroma(I)>34)&(poly(s,p)>.5),iterations=3)),iterations=5); return I,soft(k)
def between(I,a,s,t,pale=None):
    """the white that is seen between leaves"""
    if pale: k=(chroma(I)<pale[0])&(I.min(2)>pale[1])&(a>.05); a=a*(1-np.clip(nd.gaussian_filter(nd.binary_dilation(k).astype(np.float32),.6)*1.2,0,1))
    d=dist(I); l,n=nd.label((d<=t)&(chroma(I)<=26)&(a>.3)); z=nd.sum(l>0,l,range(1,n+1)) if n else []; k=np.isin(l,[j+1 for j in range(n) if z[j]>6])
    return I,np.where(k,0,np.where(nd.binary_dilation(k,iterations=3),np.minimum(a,np.clip(d/70.,0,1)),a))
def rim(I,a,s,t):
    """white left along the very edge: the photo's ground, not the product"""
    out=a<.5; k=nd.binary_dilation(nd.binary_dilation(out,iterations=4,mask=out|((dist(I)<=t)&(chroma(I)<26)))); a=np.minimum(a,1-np.clip(nd.gaussian_filter(k.astype(np.float32),.7),0,1)); return I,np.where(a<.06,0,a)
def label_left(I,a,s,xs,ys,at,deg,over=None):
    """a flat label that looks out from behind the pack's left side: its own colour says where it ends, row by row, and a smooth line through the rows is the pack's edge"""
    w,h=s; c=I[round(at[1]*h/100),round(at[0]*w/100)]; x0,x1=round(xs[0]*w/100),round(xs[1]*w/100); y=np.arange(round(ys[0]*h/100),round(ys[1]*h/100)); k=np.abs(I[y,x0:x1]-c).max(2)<38
    ok=k.any(1); x=(x1-x0-1-k[:,::-1].argmax(1))[ok]+x0; yo=y[ok]
    for _ in range(5): f=np.polyfit(yo,x,deg); r=np.abs(np.polyval(f,yo)-x); g=r<=max(1.,2*np.median(r)); yo,x=yo[g],x[g]
    lo,hi=over or (ys[0]-5,ys[1]+3); line=[((np.polyval(f,np.clip(v*h/100,y[0],y[-1]) if deg>1 else v*h/100)+2.6)*100/w,v) for v in np.linspace(lo,hi,40)]; return I,a*(1-poly(s,line+[(0,hi),(0,lo)]))
def paint_from(I,a,s,c,by): m=oval(s,c)[...,None]; return I*(1-m)+np.roll(I,(-round(by[1]*s[1]/100),-round(by[0]*s[0]/100)),(0,1))*m,a
def paint_mirror(I,a,s,c,x): m=oval(s,c)[...,None]; i=np.clip(np.round(2*x*s[0]/100-np.arange(s[0])).astype(int),0,s[0]-1); return I*(1-m)+I[:,i]*m,a
def paint_across(I,a,s,x0,x1,y0,y1): q=box(s,x0,x1,y0,y1); I[q]=I[q[0],q[1].start-1:q[1].start]; return I,a
def paint_down(I,a,s,x0,x1,y0,y1,y): q=box(s,x0,x1,y0,y1); I[q]=I[round(y*s[1]/100),q[1]]; return I,a
def paint_dark(I,a,s,p,c): m=poly(s,p); return np.where(((m>.5)&(I.max(2)>110))[...,None],np.array(c,I.dtype),I),np.maximum(a,m)
DO=dict(erase=erase,only=only,erase_oval=erase_oval,is_poly=is_poly,is_smooth=is_smooth,is_oval=is_oval,is_rounded=is_rounded,is_whole=is_whole,add_poly=add_poly,add_whole=add_whole,is_coloured=is_coloured,between=between,rim=rim,label_left=label_left,
        paint_from=paint_from,paint_mirror=paint_mirror,paint_across=paint_across,paint_down=paint_down,paint_dark=paint_dark)
def engines(n):
    """their own cut, whatever the judge thinks of it. Vision sometimes sees no product at all: then the other one alone"""
    I,_=load(photo(n)); two=[os.path.exists(f'{W}/masks/{d}/{n}.png') for d in('vision','b768')]
    if all(two): return I,fuse(I,msk('vision',n),msk('b768',n))[0]
    return I,(msk('b768' if two[1] else 'vision',n) if any(two) else np.zeros(I.shape[:2],np.float32))
def by_eye(n,e):
    I,a=engines(n); I=I.copy(); s=(a.shape[1],a.shape[0])
    for name,*q in e.get('do',[]): I,a=DO[name](I,a,s,*q)
    return I,np.clip(a,0,1).astype(np.float32)
def hull(m):
    y=np.flatnonzero(m.any(1)); P=sorted({(int(x),int(r)) for r in y[::2] for x in (m[r].argmax(),m.shape[1]-m[r,::-1].argmax())})
    def half(P):
        H=[]
        for p in P:
            while len(H)>1 and (H[-1][0]-H[-2][0])*(p[1]-H[-2][1])-(H[-1][1]-H[-2][1])*(p[0]-H[-2][0])<=0: H.pop()
            H.append(p)
        return H
    H=half(P)[:-1]+half(P[::-1])[:-1]; return max(1.,abs(sum(H[i][0]*H[(i+1)%len(H)][1]-H[(i+1)%len(H)][0]*H[i][1] for i in range(len(H))))/2)
def safe(n):
    """Nobody has looked yet. The engines' cut, unless a fuller one of the same product is a plainly simpler shape: a torn pack is ragged and the whole one is not.
    Against the 366 photos the judge had held by 2027-01-02, as the eye settled them: 277 within 3%, 11 that lose more than 8% of the product (the engines' own: 293 and 17). None is empty."""
    I,a=engines(n); f=a>.5; d=dist(I); s=nd.binary_opening(nd.binary_fill_holes(nd.binary_closing((d>40)|(chroma(I)>24),iterations=3)),iterations=3); either=f.copy()
    for q in('vision','b768'):
        if os.path.exists(f'{W}/masks/{q}/{n}.png'): either|=msk(q,n)>.5
    if not f.any(): f=s if s.any() else whole(I,5); return I,(soft(f) if f.any() else np.ones(f.shape,np.float32)*rounded((f.shape[1],f.shape[0]),(2,2,98,98,12)))
    best,plain=None,f.sum()/hull(f)
    for m in(nd.binary_fill_holes(f),nd.binary_fill_holes(f|nd.binary_propagation(f&s,mask=s)),nd.binary_fill_holes(either)):
        if m.sum()>1.01*f.sum() and m.sum()/hull(m)>plain+.01: best,plain=m,m.sum()/hull(m)
    return I,(a if best is None else np.maximum(a,soft(best)))
def settle(n,key,passed):
    """the photo, its cut, and who answers for it: the judge, the eye, or nobody yet"""
    e=seen(n,key)
    if e: return *by_eye(n,e),'eye'
    if passed: return *cut(n)[:2],'judge'
    return *safe(n),'safe'
