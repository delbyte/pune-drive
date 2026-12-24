"""Download the 1 m canopy heights of the area (Meta / WRI CHMv2, CC BY 4.0). usage, inside the data folder: python canopy.py  -> chm.npy, quarter metres"""
import sys,numpy as np,rasterio,concurrent.futures as cf
from rasterio.windows import from_bounds
from rasterio.enums import Resampling
from common import *
import os
os.environ.update(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',GDAL_HTTP_MULTIRANGE='YES',GDAL_HTTP_MERGE_CONSECUTIVE_RANGES='YES',VSI_CACHE='TRUE',GDAL_HTTP_MAX_RETRY='4',GDAL_HTTP_RETRY_DELAY='1')
U='/vsicurl/https://dataforgood-fb-data.s3.amazonaws.com/forests/v2/global/dinov3_global_chm_v2_ml3/chm/%s.tif'
print(NX,NY,TX0,TY0)
def qk(x,y,z):return ''.join(str(((x>>i)&1)+2*((y>>i)&1)) for i in range(z-1,-1,-1))
Q=sorted({(x>>6,y>>6) for x in range(TX0,TX0+NX) for y in range(TY0,TY0+NY)});print(Q)
R=512;out=np.lib.format.open_memmap('chm.npy','w+','u1',(NY*R,NX*R));out[:]=0
jobs=[]
for a,b in Q:
  with rasterio.open(U%qk(a,b,10)) as d:
    if (a,b)==Q[0]:print(d.profile,d.bounds,d.tags(),d.scales,d.nodata)
  xs=[x for x in range(TX0,TX0+NX) if x>>6==a];ys=[y for y in range(TY0,TY0+NY) if y>>6==b]
  for i in range(0,len(xs),8):
    for j in range(0,len(ys),8):jobs.append((a,b,xs[i:i+8],ys[j:j+8]))
def f(J):
  a,b,xs,ys=J
  with rasterio.open(U%qk(a,b,10)) as d:
    w=from_bounds(xs[0]*TM-C/2,C/2-(ys[-1]+1)*TM,(xs[-1]+1)*TM-C/2,C/2-ys[0]*TM,d.transform)
    v=d.read(1,window=w,out_shape=(len(ys)*R,len(xs)*R),resampling=Resampling.max if d.res[0]<1 else Resampling.nearest,boundless=True,fill_value=0).astype('f4')
  return xs,ys,v
with cf.ThreadPoolExecutor(10) as ex:
  for xs,ys,v in ex.map(f,jobs):
    v[~np.isfinite(v)|(v>60)|(v<0)]=0;x,y=xs[0]-TX0,ys[0]-TY0;out[y*R:(y+len(ys))*R,x*R:(x+len(xs))*R]=np.clip(v*4,0,255)
out.flush();s=np.asarray(out[::5,::5])/4;print('share >3 m',(s>3).mean(),'max',s.max(),np.percentile(s[s>3],[25,50,75,95]))
