"""The photo as numbers: how far from white, where the white ground is, and the alpha of an edge unmixed from white. 0..1 at the photo's own size."""
import numpy as np
from PIL import Image
from scipy import ndimage as nd
def load(f):
    im=Image.open(f)
    had=im.mode in('RGBA','LA','P') and np.asarray(im.convert('RGBA'))[...,3].min()<250
    if im.mode!='RGB': im=Image.alpha_composite(Image.new('RGBA',im.size,'white'),im.convert('RGBA')).convert('RGB')
    return np.asarray(im).astype(np.float32),had
def dist(I): return 255-I.min(axis=2)                       # 0 = pure white
def chroma(I): return I.max(axis=2)-I.min(axis=2)
def ground(d,t):
    """near-white pixels joined to the frame of the photo"""
    lab,n=nd.label(d<=t)
    if not n: return np.zeros(d.shape,bool)
    e=np.unique(np.concatenate([lab[0],lab[-1],lab[:,0],lab[:,-1]])); e=e[e>0]
    return np.isin(lab,e)
def edge_alpha(I,solid,r=4):
    """alpha near the edge, unmixed from white: a=(255-I)/(255-F), F = the product's own colour just inside"""
    D=255-I; er=nd.binary_erosion(solid,iterations=2)
    if er.sum()<50: er=solid
    idx=nd.distance_transform_edt(~er,return_distances=False,return_indices=True)
    F=np.stack([nd.uniform_filter(np.where(er,D[...,c],0),3)/np.maximum(nd.uniform_filter(er.astype(np.float32),3),1e-3) for c in range(3)],-1)
    F=F[idx[0],idx[1]]                                       # darkness of the nearest inside pixel
    k=F.argmax(-1); f=np.take_along_axis(F,k[...,None],-1)[...,0]; v=np.take_along_axis(D,k[...,None],-1)[...,0]
    return np.clip(v/np.maximum(f,1),0,1),f
def finish(I,a):
    """take the white out of the half-transparent edge, so nothing glows on a dark ground"""
    A=np.clip(a,.04,1)[...,None]; C=np.where(a[...,None]>.985,I,np.clip((I-255*(1-A))/A,0,255))
    return np.dstack([C,a*255]).astype(np.uint8)
def over(rgba,col):
    a=rgba[...,3:4].astype(np.float32)/255; return (rgba[...,:3]*a+np.array(col,np.float32)*(1-a)).astype(np.uint8)
