"""Callout routes for the big hand on "LLM as controller" (figures/train_swap/swap.js, CALLS).

Run from figures/bc_lineage/ with scipy, numpy, pillow:  python ../../scripts/train_swap_routes.py OUTDIR
For each removed motor it searches a pin on the blue link, an elbow and a label height (labels left of the hand,
right edge LX = 450, hand centred at x = 800; swap.js shifts both) such that the line crosses only its own link,
then picks the cheapest set with labels >= 88 px apart and no two lines crossing. Prints pin, elbow x, label y.
"""
import numpy as np, sys
from PIL import Image
from scipy import ndimage as nd
S=sys.argv[1]
s=np.asarray(Image.open('still.webp').convert('RGB')).astype(float)
R=lambda c,r:s[r*896:(r+1)*896,c*896:(c+1)*896]
b93=R(0,0); fixed=R(2,0); ring0=R(0,1); little0=R(1,1); pair0=R(3,1)
def bluemask(img,t=45,minarea=400,close=7):
  m=(img[...,2]-img[...,0])>t; m=nd.binary_closing(m,np.ones((close,close)))
  lab,n=nd.label(m); sizes=nd.sum(m,lab,range(1,n+1))
  return nd.binary_fill_holes(np.isin(lab,[i+1 for i,z in enumerate(sizes) if z>=minarea]))
fg=b93.max(-1)>25
links={'ring':bluemask(ring0),'little':bluemask(little0),'side':bluemask(fixed)&fg}
links['middle']=bluemask(pair0)&fg&~links['side']
links['middle'][:, :int(99+(700-(800-735*(560/827)/2))/(560/827))]=False
HK=560/827; HX=800-735*HK/2; HY=30; W,H=1600,690
def tostage(m):
  c=m[39:866,99:834]; c=np.asarray(Image.fromarray(c.astype(np.uint8)*255).resize((round(735*HK),560)))>127
  st=np.zeros((H,W),bool); x0=round(HX); st[HY:HY+560,x0:x0+c.shape[1]]=c; return st
hand=tostage(fg); pad=nd.binary_dilation(hand,iterations=5)
L={k:nd.binary_erosion(tostage(v),iterations=4) for k,v in links.items()}
def seg(p,q):
  n=int(max(abs(q[0]-p[0]),abs(q[1]-p[1])))+1; t=np.linspace(0,1,n)
  x=np.round(p[0]+(q[0]-p[0])*t).astype(int); y=np.round(p[1]+(q[1]-p[1])*t).astype(int)
  ok=(x>=0)&(x<W)&(y>=0)&(y<H); v=np.zeros(n,bool); v[ok]=pad[y[ok],x[ok]]; return v
LX,RX=450,1150
out={}
for name,m in L.items():
  own=nd.binary_dilation(m,iterations=10)
  bad=pad&~own
  ys,xs=np.nonzero(m); idx=np.arange(0,len(xs),max(1,len(xs)//150)); cands=list(zip(xs[idx],ys[idx]))
  res=[]
  for side in (-1,):
    edge_x=LX+22 if side<0 else RX-22
    for ly in range(40,620,10):
      E_y=ly-12
      for ex in range(int(edge_x), 800 if side<0 else 800, 15*(-side)):
        if seg((ex,E_y),(edge_x,E_y)).any(): continue
        for A in cands:
          if (side<0 and ex>A[0]-10) or (side>0 and ex<A[0]+10): continue
          d=seg(A,(ex,E_y))
          if d.all(): continue
          f=np.argmin(d)
          if d[f:].any(): continue
          n=len(d); t=np.linspace(0,1,n); xx=np.round(A[0]+(ex-A[0])*t).astype(int); yy=np.round(A[1]+(E_y-A[1])*t).astype(int)
          if bad[yy,xx].any(): continue
          Ln=np.hypot(ex-A[0],E_y-A[1])+abs(edge_x-ex)
          res.append((f+0.03*Ln,side,ly,ex,int(A[0]),int(A[1]),f))
  res.sort(); out[name]=res
  for side in (-1,):
    r=[x for x in res if x[1]==side][:4]
    print(name,side,[(round(x[0],1),)+x[2:] for x in r])
import pickle; pickle.dump(out,open(f'{S}/routes.pkl','wb'))

# best combination: labels >= 100 px apart, segments not crossing
import itertools
def best_per_ly(res):
  d={}
  for r in res:
    if r[2] not in d: d[r[2]]=r
  return sorted(d.values())[:40]
C={k:best_per_ly(v) for k,v in out.items()}
for k,v in C.items(): print(k, sorted(r[2] for r in v))
def segs(r):
  _,side,ly,ex,ax,ay,_f=r; e=(LX+22,ly-12); return [((ax,ay),(ex,ly-12)),((ex,ly-12),e)]
def cross(a,b):
  (p1,p2),(p3,p4)=a,b
  def o(p,q,r): return np.sign((q[0]-p[0])*(r[1]-p[1])-(q[1]-p[1])*(r[0]-p[0]))
  return o(p1,p2,p3)*o(p1,p2,p4)<0 and o(p3,p4,p1)*o(p3,p4,p2)<0
names=list(C); best=None
for combo in itertools.product(*[C[n] for n in names]):
  ys=sorted(r[2] for r in combo)
  if any(b-a<88 for a,b in zip(ys,ys[1:])): continue
  cost=sum(r[0] for r in combo)
  if best and cost>=best[0]: continue
  ss=[s_ for r in combo for s_ in segs(r)]
  if any(cross(a,b) for a,b in itertools.combinations(ss,2)): continue
  best=(cost,combo)
print(best and best[0]); best and [print(n,(r[2],r[3],r[4],r[5],r[6])) for n,r in zip(names,best[1])]
