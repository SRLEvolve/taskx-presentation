"""Hands for click 5 of "What else we tried": figures/train_swap/hand16..12.webp, one more blue link per motor removed.

Run from figures/bc_lineage/:  python ../../scripts/train_swap_hands.py PREVIEW_DIR ../train_swap
PREVIEW_DIR gets a contact row (hjrow.png) and a zoom (hjzoom.png); pass - as the second argument to skip writing.
See scripts/README.md.
"""
import sys
from PIL import Image, ImageFilter
import numpy as np
from scipy import ndimage as nd
S=sys.argv[1]; OUT=sys.argv[2]
s=np.asarray(Image.open('still.webp').convert('RGB')).astype(float)
R=lambda c,r:s[r*896:(r+1)*896,c*896:(c+1)*896]
b93=R(0,0); fixed=R(2,0); ring0=R(0,1); little0=R(1,1); pair0=R(3,1)
def bluemask(img,t=45,minarea=400,close=7):
  m=(img[...,2]-img[...,0])>t
  m=nd.binary_closing(m,np.ones((close,close)))
  lab,n=nd.label(m); sizes=nd.sum(m,lab,range(1,n+1))
  m=np.isin(lab,[i+1 for i,z in enumerate(sizes) if z>=minarea])
  return nd.binary_fill_holes(m)
def soft(m,b=1.2): return nd.gaussian_filter(m.astype(float),b)[...,None]
m1=bluemask(ring0); m2=bluemask(little0)
fg=b93.max(-1)>25
X=np.concatenate([b93[m1|m2],np.ones(((m1|m2).sum(),1))],1)
Y=np.where(m1[m1|m2][:,None],ring0[m1|m2],little0[m1|m2])
A,*_=np.linalg.lstsq(X,Y,rcond=None)
tint=np.clip(np.concatenate([b93,np.ones(b93.shape[:2]+(1,))],-1)@A,0,255)
tint=nd.gaussian_filter(tint,(2,2,0))
m3=bluemask(fixed)&fg; m4=bluemask(pair0)&fg&~m3
frames=[b93.copy()]; cur=b93.copy()
for m,src in [(m1,ring0),(m2,little0),(m3,tint),(m4,tint)]:
  w=soft(m); cur=cur*(1-w)+src*w; frames.append(cur.copy())
bb=(99,39,834,866)
row=Image.new('RGB',(462*5,520))
for k,f in enumerate(frames):
  im=Image.fromarray(np.uint8(np.clip(f,0,255))).crop(bb); im2=im.copy(); im.thumbnail((520,520))
  # renders are on black: alpha from brightness, colour un-premultiplied, so the hand sits on the blurred video
  c=np.asarray(im2).astype(float); a=np.clip((c.max(-1)-6)/24,0,1)
  rgba=np.dstack([np.clip(c/np.maximum(a,1e-3)[...,None],0,255)*(a[...,None]>0),a*255]).astype(np.uint8)
  if OUT!="-": Image.fromarray(rgba,'RGBA').save(f"{OUT}/hand{16-k}.webp",quality=90)
  row.paste(im,(462*k,0))
row.save(f'{S}/hjrow.png')
Image.fromarray(np.uint8(np.clip(frames[4],0,255))).crop((350,39,700,500)).save(f'{S}/hjzoom.png')
