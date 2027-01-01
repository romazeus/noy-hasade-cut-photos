"""BiRefNet (MIT, the authors' own release) over the photos: CUTS_DIR/photos/* -> CUTS_DIR/masks/b768/*.png. 768 px, one photo at a time.

It stops itself past 4 GB: at 2048 px this family held 18 GB on 2026-12-31, on a Mac that nine other jobs were using.
The model is read from CUTS_DIR/models/BiRefNet and never from the network. DEVICE=cpu runs it without a graphics chip (GitHub's machines), at full precision;
that holds more than 4 GB, so MEM_GB raises the stop there."""
import glob,os,sys
os.environ.setdefault('PYTORCH_ENABLE_MPS_FALLBACK','1'); os.environ['HF_HUB_OFFLINE']='1'; os.environ['TRANSFORMERS_OFFLINE']='1'
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np, torch
from PIL import Image
from transformers import AutoModelForImageSegmentation
from memguard import check
W=os.environ['CUTS_DIR']; DEV=os.environ.get('DEVICE','mps'); T=torch.float16 if DEV=='mps' else torch.float32; MEM=float(os.environ.get('MEM_GB','4')); SIDE=768; OUT=W+'/masks/b768'; os.makedirs(OUT,exist_ok=True)
if DEV=='mps': torch.mps.set_per_process_memory_fraction(.21)
m=AutoModelForImageSegmentation.from_pretrained(W+'/models/BiRefNet',trust_remote_code=True,torch_dtype=T).to(T).to(DEV).eval()
mean=np.array([.485,.456,.406],np.float32); std=np.array([.229,.224,.225],np.float32); n=0
for f in sorted(glob.glob(W+'/photos/*.*')):
    o=f'{OUT}/{os.path.basename(f).rsplit(".",1)[0]}.png'
    if os.path.exists(o) or f.endswith('.part'): continue
    im=Image.open(f); im=(Image.alpha_composite(Image.new('RGBA',im.size,'white'),im.convert('RGBA')) if im.mode in('RGBA','LA','P') else im).convert('RGB')
    x=(np.asarray(im.resize((SIDE,SIDE),Image.BICUBIC),np.float32)/255-mean)/std
    with torch.no_grad():
        y=m(torch.from_numpy(x.transpose(2,0,1)[None]).to(DEV).to(T))[-1].sigmoid()
        y=torch.nn.functional.interpolate(y.float(),size=im.size[::-1],mode='bilinear',align_corners=False)[0,0].cpu().numpy()
    Image.fromarray((np.clip(y,0,1)*255+.5).astype('uint8')).save(o); check(MEM); DEV=='mps' and torch.mps.empty_cache(); n+=1
print('masks',n,'| memory at the end GB',round(check(MEM),2))
