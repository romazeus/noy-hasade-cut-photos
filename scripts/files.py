"""The three files of every cut that passed, and the list the app reads (`src/utils/cutPhotosFile.ts` is its other half). LOCAL: publishes nothing.

  CUTS_DIR=... python3 files.py <feed.json> <base url> [how many now]

Reads CUTS_DIR: photos.json [{url, ids}], photos/<first id>.*, masks/vision, masks/b768, passed.json, refused.json [ids refused by eye].
Writes CUTS_DIR/served: <name>-row.webp, -page.webp (the product alone with CUT_MARGIN around it and a soft shadow), -fly.webp (the whole photo, its
ground clear), and list-<name>.json, with the carton of carton.py when there is one. Every name is the content's own hash: a file never changes, so a phone never keeps an old one. Goes on where it stopped."""
import glob,hashlib,io,json,os,sys,urllib.parse
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from fuse import *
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
if __name__=='__main__':
    feed,base=sys.argv[1:3]; most=int(sys.argv[3]) if len(sys.argv)>3 else 10**9
    F={str(p['id']):p for p in json.load(open(feed))['products']}; ok=set(json.load(open(W+'/passed.json')))-set(json.load(open(W+'/refused.json')))
    D=W+'/served'; os.makedirs(D,exist_ok=True); made=D+'/made.json'; M=json.load(open(made)) if os.path.exists(made) else {}; n=0
    for r in json.load(open(W+'/photos.json')):
        i=str(r['ids'][0]); k=photo_key(r['url'])
        if i not in ok or k in M or i not in F: continue
        if n>=most: break
        I,a,_,_=cut(i); s=alone(I,a); fly=Image.fromarray(finish(I,a)); fly.thumbnail((FLY,FLY),Image.LANCZOS)
        files=dict(row=webp(with_shadow(s,ROW),82),page=webp(with_shadow(s,PAGE),84),fly=webp(fly,84)); name=hashlib.sha256(b''.join(files.values())).hexdigest()[:12]
        for f,b in files.items(): open(f'{D}/{name}-{f}.webp','wb').write(b)
        p=F[i]; fresh=FRUIT in p['categories'] or VEG in p['categories']; color,sat,fill=look(s)
        M[k]=[name,round(s.width/s.height,4),outline(s),color,round(sat,3),round(fill,3),round(size(p['name'],p.get('weight'),fresh,s.width/s.height,fill),3),2 if HOME in p['categories'] else int(fresh)]; n+=1
        if n%50==0: json.dump(M,open(made,'w'),ensure_ascii=False)
    json.dump(M,open(made,'w'),ensure_ascii=False); left=sum(str(r['ids'][0]) in ok and str(r['ids'][0]) in F and photo_key(r['url']) not in M for r in json.load(open(W+'/photos.json')))
    if left: print('made',n,'left',left); sys.exit(0)
    carton=W+'/carton.json'; b=json.dumps(dict(v=1,base=base,**(dict(carton=json.load(open(carton))) if os.path.exists(carton) else {}),items=M),ensure_ascii=False,separators=(',',':')).encode(); name=hashlib.sha256(b).hexdigest()[:12]; open(f'{D}/list-{name}.json','wb').write(b)
    print('all',len(M),'list',name,len(b)//1000,'KB',{f:round(sum(os.path.getsize(q) for q in glob.glob(f'{D}/*-{f}.webp'))/1e6,1) for f in('row','page','fly')},'MB')
