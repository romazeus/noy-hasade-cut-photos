"""The three files of every photo the shop shows, and the list the app reads (`src/utils/cutPhotosFile.ts` is its other half). LOCAL: publishes nothing.

  CUTS_DIR=... python3 files.py <feed.json> <base url> [how many now]

Reads CUTS_DIR: photos.json [{url, ids}], photos/<first id>.*, masks/vision, masks/b768, passed.json, refused.json [ids whose own cut was refused by eye], and eye.json beside this file.
gone.json, when it is there: [products the shop no longer sells]. They stand in the orders of their days, so they have cuts too; 238 had left it in the two months before 2027-01-02.
For the same reason a row is never taken out of the list.
🔴 EVERY PRODUCT GETS A CUT (Rom, 2027-01-02). The judge passes four of five as the engines cut them; the rest are as a person settled them (`hand.py`), and one that nobody has
looked at yet gets the safe cut and a line in to-look.json. It ends with the count, and a product with no cut at all ends it with an error.
Writes CUTS_DIR/served: <name>-row.webp, -page.webp (the product alone with CUT_MARGIN around it and a soft shadow), -fly.webp (the whole photo, its
ground clear), and list-<name>.json, with the carton of carton.py, and of carton_front.py, when there is one. Every name is the content's own hash: a file never changes, so a phone never keeps an old one. Goes on where it stopped."""
import glob,hashlib,io,json,os,sys,urllib.parse
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from hand import *
from sizes import size
from PIL import ImageFilter
ROW,PAGE,FLY=240,420,480; MARGIN=.06; COLS=24                              # MARGIN is CUT_MARGIN, COLS is OUTLINE_COLUMNS
SHADE=dict(k=.25,blur=.022,dx=.004,dy=.014,color=(30,22,12)); FRUIT,VEG,HOME=16,17,276                                              # HOME is "לבית": knives, candles, a high chair
def alone(I,a):
    im=Image.fromarray(finish(I,a)); im=im.crop(im.getchannel('A').point(lambda v:255 if v>20 else 0).getbbox())
    if max(im.size)>600: im.thumbnail((600,600),Image.LANCZOS)
    return im
def with_shadow(s,side):
    m=max(s.size); s=s.resize((max(1,round(s.width*side/m)),max(1,round(s.height*side/m))),Image.LANCZOS); g=round(side*MARGIN); size=(s.width+2*g,s.height+2*g)
    a=Image.new('L',size,0); a.paste(s.getchannel('A'),(round(g+side*SHADE['dx']),round(g+side*SHADE['dy']))); a=a.filter(ImageFilter.GaussianBlur(side*SHADE['blur']))
    cv=Image.new('RGBA',size,SHADE['color']+(0,)); cv.putalpha(a.point(lambda v:int(v*SHADE['k']))); t=Image.new('RGBA',size,(0,0,0,0)); t.paste(s,(g,g)); cv.alpha_composite(t); return cv
def webp(im,q): b=io.BytesIO(); im.save(b,'WEBP',quality=q,alpha_quality=90,method=6); return b.getvalue()
def outline(s):
    a=np.asarray(s.getchannel('A').resize((COLS*4,96),Image.BILINEAR))>110; o=''
    for c in range(COLS):
        y=np.flatnonzero(a[:,c*4:c*4+4].any(1)); t,b=(y[0]/96,(y[-1]+1)/96) if len(y) else (1.,0.); o+='%02x%02x'%(int(t*255),int(b*255))
    return o
def look(s):
    q=np.asarray(s.resize((40,40),Image.BILINEAR)).astype(np.float32)/255; a=q[...,3]; w=a.sum()+1e-6; c=(q[...,:3]*a[...,None]).sum((0,1))/w
    return ''.join('%02x'%int(round(float(v)*255)) for v in c),float(((q[...,:3].max(2)-q[...,:3].min(2))*a).sum()/w),float(a.mean())
def photo_key(u):
    """`photoKey` in cutPhotosFile.ts: the path under the uploads folder, its Hebrew unescaped"""
    p=u.split('/uploads/',1)[1].split('?',1)[0]; return urllib.parse.unquote(p,errors='strict')
def make(i,k,p,passed):
    """one product's three files, their name, its row in the list, and who answers for the cut ('judge', 'eye', or 'safe': nobody yet)"""
    I,a,who=settle(i,k,passed); s=alone(I,a); fly=Image.fromarray(finish(I,a)); fly.thumbnail((FLY,FLY),Image.LANCZOS)
    f=dict(row=webp(with_shadow(s,ROW),82),page=webp(with_shadow(s,PAGE),84),fly=webp(fly,84)); name=hashlib.sha256(b''.join(f.values())).hexdigest()[:12]
    fresh=FRUIT in p['categories'] or VEG in p['categories']; color,sat,fill=look(s); flat=s.width/s.height
    return f,[name,round(flat,4),outline(s),color,round(sat,3),round(fill,3),round(size(p['name'],p.get('weight'),fresh,flat,fill),3),2 if HOME in p['categories'] else int(fresh)],who,(I,a)
if __name__=='__main__':
    feed,base=sys.argv[1:3]; most=int(sys.argv[3]) if len(sys.argv)>3 else 10**9
    key=lambda p:photo_key(u) if '/uploads/' in (u:=(p.get('images') or [''])[0]) else None                                        # a photo may outlive the product it came with
    P=json.load(open(feed))['products']; gone=W+'/gone.json'; F={}; [F.setdefault(key(p),p) for p in P+(json.load(open(gone)) if os.path.exists(gone) else [])]; ok=set(json.load(open(W+'/passed.json')))-set(json.load(open(W+'/refused.json')))
    D=W+'/served'; os.makedirs(D,exist_ok=True); made=D+'/made.json'; M=json.load(open(made)) if os.path.exists(made) else {}; n=0; look_at,by=D+'/to-look.json',D+'/eyed.json'; T,K=(json.load(open(f)) if os.path.exists(f) else {} for f in(look_at,by))
    def keep(): [json.dump(v,open(f,'w'),ensure_ascii=False,**x) for v,f,x in((M,made,{}),(T,look_at,dict(indent=0)),(K,by,dict(indent=0)))]
    for r in json.load(open(W+'/photos.json')):
        i=str(r['ids'][0]); k=photo_key(r['url'])
        if k not in F or (k in M and K.get(k)==decided(k)): continue
        if n>=most: break
        f,M[k],who,_=make(i,k,F[k],i in ok); n+=1; T.pop(k,None); K.pop(k,None); decided(k) and K.update({k:decided(k)})
        for what,b in f.items(): open(f'{D}/{M[k][0]}-{what}.webp','wb').write(b)
        if who=='safe': T[k]=dict(id=F[k]['id'],name=F[k]['name'],of=hashlib.sha256(open(photo(i),'rb').read()).hexdigest()[:12])
        if n%50==0: keep()
    keep(); left=sum(photo_key(r['url']) in F and photo_key(r['url']) not in M for r in json.load(open(W+'/photos.json')))
    if left: print('made',n,'left',left); sys.exit(0)
    boxes={k:json.load(open(f'{W}/{k}.json')) for k in ('carton','cartonFront') if os.path.exists(f'{W}/{k}.json')}; b=json.dumps(dict(v=1,base=base,**boxes,items=M),ensure_ascii=False,separators=(',',':')).encode(); name=hashlib.sha256(b).hexdigest()[:12]; open(f'{D}/list-{name}.json','wb').write(b)
    print('all',len(M),'list',name,len(b)//1000,'KB',{f:round(sum(os.path.getsize(q) for q in glob.glob(f'{D}/*-{f}.webp'))/1e6,1) for f in('row','page','fly')},'MB')
    without=[p for p in P if key(p) not in M]
    print(f'every product in the feed has a cut: {len(P)-len(without)} of {len(P)}; waiting for an eye: {len(T)}')
    if without: print('🔴 no cut:',[(p['id'],p['name']) for p in without][:20]); sys.exit(1)
