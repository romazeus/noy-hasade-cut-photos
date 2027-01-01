"""One row of numbers per photo -> evidence.json. Numbers only; the limits are fitted later on photos judged by eye first."""
import sys,os,json; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from fuse import *
def evid(n):
    if not os.path.exists(f'{W}/masks/vision/{n}.png'): return dict(none=1)
    I,a,core,f=cut(n); V,B=msk('vision',n),msk('b768',n); h,w=a.shape; S=max(h,w)/600.; d=dist(I); ch=chroma(I); A=max(1.,core.sum()); bg=ground(d,5)
    v,b=V>.5,B>.5; f['none']=0; f['area']=A/(h*w); f['iou']=float((v&b).sum()/max(1,(v|b).sum()))
    fill=nd.binary_fill_holes(core); hole=fill&~core; f['hole']=float(hole.sum()/A); f['hole_eaten']=float((hole&(d>25)).sum()/A)
    out=~nd.binary_dilation(core,iterations=max(2,int(3*S))); col=nd.binary_opening(out&(d>18)&((ch>24)|(d>120)),iterations=1); lab,c=comps(col)
    f['lost']=sum(x[1] for x in c)/A; f['lost_t']=max([x[2] for x in c] or [0])/S
    # the same, but touching the product: a part that was cut off, not a badge standing apart
    near=nd.binary_dilation(core,iterations=int(6*S)); f['lost_near_t']=max([t for i,s,t in c if (near&(lab==i)).any()] or [0])/S
    wl=core&bg; lab,c=comps(wl); f['white']=sum(x[1] for x in c)/A; f['white_t']=max([x[2] for x in c] or [0])/S
    en=nd.binary_opening(core&(d<=4),iterations=max(1,int(2*S))); lab,c=comps(en); f['wh_in']=sum(x[1] for x in c)/A; f['wh_in_t']=max([x[2] for x in c] or [0])/S
    g=nd.gaussian_gradient_magnitude(I.mean(2),1.); rim=core&~nd.binary_erosion(core); P=max(1,rim.sum()); gm=nd.maximum_filter(g,size=int(7*S)|1); f['blind']=float((rim&(gm<2.5)).sum()/P)
    sm=nd.gaussian_filter(core.astype(np.float32),4*S)>.5; f['ragged']=float((core^sm).sum()/P/S)
    gr=core&(d>4)&(d<80)&(ch<12)&(nd.uniform_filter(g,5)<4)&nd.binary_dilation(~fill,iterations=int(9*S)); lab,c=comps(nd.binary_opening(gr,iterations=1)); f['shadow']=sum(x[1] for x in c)/A; f['shadow_t']=max([x[2] for x in c] or [0])/S
    e=[core[:2].any(0).mean(),core[-2:].any(0).mean(),core[:,:2].any(1).mean(),core[:,-2:].any(1).mean()]; f['frame']=float(max(e))
    lab,c=comps(nd.binary_dilation(core,iterations=1)); s=sorted([x[1] for x in c],reverse=True); f['parts']=len(s); f['second']=float(s[1]/s[0]) if len(s)>1 else 0.
    band=nd.binary_erosion(core,iterations=int(6*S)); f['unsure']=float((band&(np.minimum(V,B)<.8)).sum()/A)
    return {k:round(float(x),4) for k,x in f.items()}
if __name__=='__main__':
    from memguard import check
    out={}
    for i,p in enumerate(sorted(glob.glob(W+'/photos/*.*'))):
        n=os.path.basename(p).rsplit('.',1)[0]
        if not os.path.exists(f'{W}/masks/b768/{n}.png'): continue
        try: out[n]=evid(n)
        except Exception as e: out[n]=dict(none=1,err=repr(e)[:80])
        if i%50==0: check()
    json.dump(out,open(W+'/evidence.json','w')); print(len(out),'errors',[(k,v['err']) for k,v in out.items() if 'err' in v][:5])
