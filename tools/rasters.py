"""Step 1: warp open rasters (Sentinel-2, building heights, elevation) onto the city's Web-Mercator grid."""
import json,sys,math,glob,numpy as np,rasterio
from rasterio.warp import reproject,Resampling
from rasterio.transform import from_origin
from PIL import Image
from common import *
W=sys.argv[1]
def warp(srcs,band,res_div,dt,rs,scale=1,nodata=None):
  h,w=NY*res_div,NX*res_div; T=from_origin(MX0,MY1,TM/res_div,TM/res_div); out=np.zeros((h,w),'f4')
  for u in srcs:
    with rasterio.open(u) as r:
      from rasterio.vrt import WarpedVRT
      with WarpedVRT(r,crs='EPSG:3857',transform=T,width=w,height=h,resampling=rs,src_nodata=nodata,nodata=0) as v:
        a=v.read(band).astype('f4'); out=np.maximum(out,np.nan_to_num(a))
  return out*scale if dt=='f4' else np.clip(out*scale,0,np.iinfo(dt).max).astype(dt)
if __name__=='__main__':
  job=sys.argv[2]
  S='/vsicurl/https://sentinel-cogs.s3.us-west-2.amazonaws.com/sentinel-s2-l2a-cogs/43/Q/CA/2026/11/S2C_43QCA_20261109_0_L2A/'
  if job=='sat':
    rgb=np.stack([warp([S+'TCI.tif'],b,58,'u1',Resampling.cubic) for b in(1,2,3)],-1); np.save(W+'/sat.npy',rgb)
    r=warp([S+'B04.tif'],1,58,'u2',Resampling.cubic).astype('f4');n=warp([S+'B08.tif'],1,58,'u2',Resampling.cubic).astype('f4')
    np.save(W+'/ndvi.npy',((n-r)/(n+r+1)).astype('f4'))
  if job=='hgt':
    np.save(W+'/hgt.npy',warp(json.load(open(W+'/hits.json')),2,290,'u1',Resampling.bilinear,2,-99))   # half-metres, 2 m px
  if job=='dem':
    # Copernicus GLO-30 is a surface model: take out what buildings add, keep every hill at its true height.
    from scipy.ndimage import map_coordinates,gaussian_filter as G
    N=20; D=warp([W+'/../cop/n18e073.tif'],1,N,'f4',Resampling.bilinear); hh=np.load(W+'/hgt.npy',mmap_mode='r'); f=290/N
    ys=(np.arange(NY*N+1)*f).astype(int); xs=(np.arange(NX*N+1)*f).astype(int)
    A=np.add.reduceat(np.add.reduceat(np.asarray(hh,'f4')/2,ys[:-1],0),xs[:-1],1)/np.outer(np.diff(ys),np.diff(xs))
    M=D-.29*G(A,1); gy,gx=np.gradient(G(D,1.5)); k=np.clip((np.hypot(gx,gy)/29-.06)/.08,0,1); M=G(M,1.6)*(1-k)+G(M,.6)*k   # .29 fitted on flat ground
    gy,gx=np.mgrid[0:NY*HG+1,0:NX*HG+1]; H=map_coordinates(M,[gy/HG*N-.5,gx/HG*N-.5],order=3,mode='nearest'); np.save(W+'/dem.npy',H.astype('f4')); print(H.min(),H.max(),H.shape)
