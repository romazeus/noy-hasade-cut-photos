"""Two engines and the photo itself -> one cutout and the evidence about it. No verdict here (judge.json holds the limits)."""
import sys,os,glob
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from matte import *
W=os.environ['CUTS_DIR']                                                # the working folder, never inside the repo
def msk(d,n): return np.asarray(Image.open(f'{W}/masks/{d}/{n}.png').convert('L')).astype(np.float32)/255
def comps(b):
    lab,k=nd.label(b)
    if not k: return lab,[]
    t=nd.maximum(nd.distance_transform_edt(np.pad(b,1))[1:-1,1:-1],lab,range(1,k+1)); s=nd.sum(b,lab,range(1,k+1))
    return lab,[(i+1,float(s[i]),float(t[i])) for i in range(k)]
def fuse(I,V,B):
    """returns alpha 0..1 and the evidence"""
    h,w=V.shape; S=max(h,w)/600.; d=dist(I); ch=chroma(I); gp=d<=5; g=nd.gaussian_gradient_magnitude(I.mean(2),1.0)
    v=V>.5; b=B>.5; both=v&b; A=max(1,both.sum()); f={}
    keep=both.copy(); f['b_add']=f['v_add']=f['v_cut']=f['b_cut']=f['amb']=0.; f['amb_t']=0.; f['apart_near']=0.; open_=ground(d,5)
    # Vision only: a clear tray (the photo shows something there) or white ground caught between leaves
    lab,c=comps(v&~b)
    for i,s,t in c:
        r=lab==i; white=gp[r].mean()
        if t<=2.5*S:
            continue                                          # a thin rim: the finer engine's edge wins
        if white>.60: f['v_cut']+=s/A                         # ground
        else:
            keep|=r; f['v_add']+=s/A                          # a tray, a lid, a pale part
            if white>.25: f['amb']+=s/A; f['amb_t']=max(f['amb_t'],t/S)
    # BiRefNet only: a printed panel or a badge beside the product, or a part Vision ate
    near=nd.binary_dilation(both,iterations=max(2,int(2*S)))
    lab,c=comps(b&~v)
    for i,s,t in c:
        r=lab==i; white=gp[r].mean()
        if t<=2.5*S: keep|=r; continue                        # fine leaves, stems, the edge itself
        touch=(r&near).sum()/max(1.,2*np.pi*t*S)
        if white>.60 and (r&open_).sum()>.5*(r&gp).sum(): f['b_cut']+=s/A       # white that is joined to the ground outside
        elif white>.60: keep|=r                                # white closed in by the product: a label. The finer engine kept it, so it stays
        elif touch<.25 and s>60*S*S:
            f['b_cut']+=s/A                                    # stands apart: a badge or a panel
            if s>.015*A and (nd.binary_dilation(both,iterations=int(16*S))&r).any(): f['apart_near']+=s/A   # so close it may be a part of the product: a person decides
        else: keep|=r; f['b_add']+=s/A; f['amb']+=s/A; f['amb_t']=max(f['amb_t'],t/S)
    # crumbs
    lab,c=comps(keep)
    if c:
        m=max(x[1] for x in c)
        for i,s,t in c:
            if s<.004*m: keep[lab==i]=False
    M=np.where(v&~b&keep,np.maximum(V,B),B); M=np.where(keep,np.maximum(M,.51),np.minimum(M,.49)*(nd.binary_dilation(keep,iterations=2)))
    a=edge(I,M,keep,d); return a,keep,f
def edge(I,M,core,d):
    """alpha at the rim, unmixed from white where the product is darker than white; the finer engine's own alpha where it is pale"""
    e,F=edge_alpha(I,core); band=nd.binary_dilation(core,iterations=1)&~nd.binary_erosion(core,iterations=2)
    deep=nd.binary_erosion(core,iterations=2); a=np.where(deep,np.maximum(M,.0),0.); a=np.where(deep&(M>.6),1.,a)
    a=np.where(band&(F>45),np.minimum(e,1.),a); a=np.where(band&(F<=45),np.where(core,np.clip((M-.15)/.7,0,1),0),a)
    return np.clip(a,0,1).astype(np.float32)
def cut(n):
    I,_=load(glob.glob(f'{W}/photos/{n}.*')[0]); return I,*fuse(I,msk('vision',n),msk('b768',n))
