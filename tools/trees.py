"""Every tree crown in the city, from Meta / WRI's 1 m canopy height map (CHMv2, CC BY 4.0).
usage: trees.py <data dir>   needs chm.npy (quarter metres, 512 px per z16 tile); writes crowns.npy: x, z, height, crown width"""
import sys,numpy as np
from multiprocessing import Pool
from scipy import ndimage as nd
from common import *
D=sys.argv[1];CH=np.load(D+'/chm.npy',mmap_mode='r');P=512;PX=S/P;M=24
def cell(a):
  cx,cz=a;y0,x0=cz*P-M,cx*P-M;w=np.zeros((P+2*M,)*2,'f4');Y0,X0=max(0,y0),max(0,x0);v=CH[Y0:y0+P+2*M,X0:x0+P+2*M];w[Y0-y0:Y0-y0+v.shape[0],X0-x0:X0-x0+v.shape[1]]=v/4
  g=nd.gaussian_filter(w,1.3);out=[];pk=np.zeros(w.shape,bool)
  for lo,hi,r in((2.2,6,2),(6,10,3),(10,99,4)):                 # taller trees carry wider crowns, so look for the top in a wider window
    yy,xx=np.mgrid[-r:r+1,-r:r+1];pk|=(nd.maximum_filter(g,footprint=xx*xx+yy*yy<=r*r+1)==g)&(g>=lo)&(g<hi)
  lab,n=nd.label(pk,np.ones((3,3)))
  if not n:return np.zeros((0,4),'f4')
  c=np.array(nd.center_of_mass(pk,lab,range(1,n+1)));top=nd.maximum(w,lab,range(1,n+1));ds,ix=nd.distance_transform_edt(lab==0,return_indices=True)
  own=np.where((w>np.maximum(2,.35*g[tuple(ix)]))&(ds<9),lab[tuple(ix)],0);ar=np.bincount(own.ravel(),minlength=n+1)[1:]*PX*PX
  k=(c[:,0]>=M)&(c[:,0]<M+P)&(c[:,1]>=M)&(c[:,1]<M+P)&(ar>3)
  return np.c_[LX0+cx*S+(c[k,1]-M+.5)*PX,LZ0+cz*S+(c[k,0]-M+.5)*PX,np.maximum(top,g[tuple(c.astype(int).T)]*1.05)[k],2*np.sqrt(ar[k]/np.pi)].astype('f4')
if __name__=='__main__':
  with Pool(4) as p:r=p.map(cell,[(i,j) for i in range(NX) for j in range(NY)],chunksize=16)
  a=np.concatenate(r);np.save(D+'/crowns.npy',a);n=[len(x) for x in r];print('crowns',len(a),'per tile',np.percentile(n,[50,90,99,100]),'height',np.percentile(a[:,2],[5,25,50,75,95]),'width',np.percentile(a[:,3],[5,25,50,75,95]))
