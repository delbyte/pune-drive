"""What colour is each building? Street photos (Mapillary, CC BY-SA 4.0) are laid over the footprints: every pixel is traced to the wall it shows, and each wall keeps the median of its plain, lit surface.
usage: wallcolours.py <data dir> <photo dir>   needs bld.pkl (bake.py with DUMP=1); writes walls.npy: building index, r, g, b, pixels, photos, blueness"""
import sys,json,math,pickle,os,numpy as np,shapely
from multiprocessing import Pool
from PIL import Image
from common import *
def loc(g): return shapely.transform(g,lambda p:np.c_[(p[:,0]/360*C-OX)*K,(OY-np.log(np.tan(np.pi/4+np.radians(p[:,1])/2))*C/(2*np.pi))*K])
W,PH=sys.argv[1:3];wkb,BH,CT,_=pickle.load(open(W+'/bld.pkl','rb'));BG=shapely.from_wkb(wkb);T=shapely.STRtree(BG);NW,NH=96,72
def cam(v):
  r=np.array(v['computed_rotation']);t=np.linalg.norm(r)+1e-9;k=r/t;K=np.array([[0,-k[2],k[1]],[k[2],0,-k[0]],[-k[1],k[0],0]]);R=np.eye(3)+math.sin(t)*K+(1-math.cos(t))*K@K
  u,q=-R[1][2],R[0][2]
  if abs(u)>=abs(q):R=R if u>0 else np.array([-R[0],-R[1],R[2]])
  else:R=np.array([R[1],-R[0],R[2]]) if q>0 else np.array([-R[1],R[0],R[2]])
  return R
def one(v):
  try:im=Image.open(f"{PH}/t/{v['id']}.jpg").convert('RGB')
  except Exception:return []
  lo,la=v['computed_geometry']['coordinates'];c=shapely.get_coordinates(loc(np.array([shapely.Point(lo,la)])))[0];R=cam(v);f,k1,k2=(list(v['camera_parameters'])+[0,0])[:3]
  I=T.query(shapely.Point(c).buffer(65));I=[i for i in I if BH[i]>4]
  if not I:return []
  w,h=im.size;m=max(w,h);X,Y=np.meshgrid((np.arange(NW)+.5)/NW*w-w/2,(np.arange(NH)+.5)/NH*h-h/2);x=X/m/f;y=Y/m/f;xd,yd=x.copy(),y.copy()
  for _ in range(4):r2=x*x+y*y;d=np.maximum(.3,1+k1*r2+k2*r2*r2);x,y=xd/d,yd/d
  D=np.stack([x.ravel(),y.ravel(),np.ones(x.size)],1)@R;hd=np.hypot(D[:,0],D[:,1])+1e-9;dx,dz,up=D[:,0]/hd,-D[:,1]/hd,D[:,2]/hd
  A=[];B=[];J=[]
  for i in I:
    p=shapely.get_coordinates(BG[i].exterior)
    if BG[i].contains(shapely.Point(c)):return []
    A.append(p[:-1]);B.append(p[1:]);J.append(np.full(len(p)-1,i))
  A=np.concatenate(A)-c;B=np.concatenate(B)-c;J=np.concatenate(J);E=B-A;dn=dx[:,None]*E[None,:,1]-dz[:,None]*E[None,:,0];dn=np.where(np.abs(dn)<1e-6,1e-6,dn)
  t=(A[None,:,0]*E[None,:,1]-A[None,:,1]*E[None,:,0])/dn;s=(A[None,:,0]*dz[:,None]-A[None,:,1]*dx[:,None])/dn;z=1.7+t*up[:,None];ok=(t>1.5)&(t<65)&(s>=0)&(s<=1)&(z<BH[J][None]+.3)&(z>-.5);t=np.where(ok,t,1e9);j=t.argmin(1);d=t[np.arange(len(j)),j];z=1.7+d*up
  cs=np.abs(dn[np.arange(len(j)),j])/np.hypot(*E[j].T)            # how squarely the wall is seen
  g=np.asarray(im.resize((NW,NH),Image.BOX)).reshape(-1,3).astype('f4');hit=(d<1e8);L=g.mean(1)
  if L[~hit|(z<2)].size<50:return []
  G2=g.reshape(NH,NW,3);l2=G2.mean(2);run=np.cumprod((l2>135)&(G2[...,2]>G2[...,0]-10)&(np.abs(np.diff(l2,axis=0,prepend=l2[:1]))<14),axis=0).astype(bool).ravel();sky=run|(g[:,2]>g[:,0]+14)&(L>125)|(L>238);gr=(g[:,1]>g[:,0]*1.02)&(g[:,1]>g[:,2]*1.06);base=L[~sky];gain=float(np.clip(105/max(30,np.mean(base)),.6,1.7)) if len(base)>100 else 1.
  if L.mean()<62 or gain>1.55:return []
  gm=g[~sky].mean(0) if len(base)>100 else np.ones(3);wb=np.array([1.03,1.,.94])*gm[1]/np.maximum(gm,1);wb=np.clip(wb,.8,1.25)**.75 if len(base)>100 else np.ones(3)   # shade is blue and dusk is orange; paint is neither
  o=[];use=hit&~sky&(z>3.4)&(z<BH[J[j]]-.6)&~gr&(L>34)&(L<248)&(cs>.25)
  for i in np.unique(J[j[use]]):
    q=use&(J[j]==i);n=int(q.sum())
    if n<14:continue
    c_=g[q];l=c_.mean(1);hi=c_[l>=np.percentile(l,50)];md=np.median(hi,0)*gain*wb
    if (sky&hit&(z>3.4)&(J[j]==i)).sum()>n*1.5:continue           # mostly sky: the photo or the footprint is off
    b=np.median(c_,0);o.append((i,*np.clip(md,0,255),n,float(b[2]-b[0])))
  return o
if __name__=='__main__':
  V=[json.loads(l) for l in open(PH+'/tm.jsonl')];V=[v for v in V if 'x' not in v and 'computed_geometry' in v]
  if len(sys.argv)>3:V=V[:int(sys.argv[3])]
  with Pool(4) as p:r=[q for a in p.imap_unordered(one,V,chunksize=64) for q in a]
  r=np.array(r);o=np.argsort(r[:,0],kind='stable');r=r[o];u,i0=np.unique(r[:,0],return_index=True);out=[]
  for a,b in zip(i0,np.r_[i0[1:],len(r)]):
    q=r[a:b];q=q[~((q[:,3]>q[:,1]+12)&(q[:,1:4].mean(1)>135))&(q[:,1:4].mean(1)<232)];n=q[:,4]
    if not len(q) or n.sum()<30 or len(q)<2 and n.sum()<70:continue
    o=np.argsort(q[:,1:4].sum(1));cw=np.cumsum(n[o]);m=o[np.searchsorted(cw,cw[-1]/2)];nb=q[np.abs(q[:,1:4]-q[m,1:4]).max(1)<30];out.append((q[0,0],*np.average(nb[:,1:4],axis=0,weights=nb[:,4]),n.sum(),len(q),np.average(q[:,5],weights=n)))
  out=np.array(out);L=out[:,1:4].mean(1,keepdims=True);one_=out[:,5:6]<2;ch=(out[:,1:4]-L)*np.where(one_,1.,1.3)+[3,0,-4];L2=np.clip(np.where(one_,.65*L+.35*np.median(L),L),78,214);out[:,1:4]=np.clip(L2+np.clip(ch,-60,60),0,255)   # one photo alone is trusted less
  np.save(W+'/walls.npy',out);print('photos',len(V),'buildings coloured',len(out),'median',np.median(out[:,1:4],0).round(),'per area',np.percentile(out[:,5],[50,90]))
