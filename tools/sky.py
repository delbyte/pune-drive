"""Poly Haven photo sky (CC0) -> dome image + lighting map, turned and lifted so its glow sits under the game's late-afternoon sun.
usage: sky.py <kloppenheim_06_puresky_4k.hdr> <out dir>"""
import sys,math,gzip,numpy as np
from PIL import Image
P,OUT=sys.argv[1:3];SAZ,SEL=240,24
def hdr(p):                                                   # Radiance RGBE, run-length coded
  b=open(p,'rb').read();i=b.index(b'\n\n')+2;j=b.index(b'\n',i);h,w=int(b[i:j].split()[1]),int(b[i:j].split()[3]);d=b[j+1:];o=np.zeros((h,4,w),'u1');k=0
  for y in range(h):
    k+=4
    for c in range(4):
      x=0;r=o[y,c]
      while x<w:
        n=d[k];k+=1
        if n>128:r[x:x+n-128]=d[k];k+=1;x+=n-128
        else:r[x:x+n]=np.frombuffer(d,'u1',n,k);k+=n;x+=n
  o=o.transpose(0,2,1);return o[...,:3].astype('f4')*np.exp2(o[...,3:].astype('f4')-136)
a=hdr(P);h,w=a.shape[:2];y,x=np.unravel_index((a@np.array([.21,.72,.07],'f4')).argmax(),(h,w));se=90-(y+.5)/h*180
az=math.radians(SAZ);a=np.roll(a,round((math.atan2(-math.cos(az),math.sin(az))/(2*math.pi)+.5-(x+.5)/w)*w),1)
a*=.46/(a[:h//2]@np.array([.21,.72,.07],'f4')).mean();print('sun in photo at',round(se,1),'deg')
def lift(e):return np.interp(e,[-90,-3,0,SEL,55,90],[-90,.2,.6,max(se,3)+8,46,90])   # stretch the low band a little so the clouds stand clear of the rooftops
def row(e):v=np.clip((90-lift(e))/180*h-.5,0,h-1.001);i=v.astype(int);return i,(v-i)[:,None,None]
e=90-(np.arange(1056)+.5)/1024*90;i,t=row(e);s=a[i]*(1-t)+a[i+1]*t
if w>4096:s=s[:,::w//4096]
s=1-np.exp(-np.minimum(s,8)*.9);im=Image.fromarray((np.clip(s,0,1)**(1/2.2)*255+.5).astype('u1'))
im.resize((4096,1056),Image.LANCZOS).save(OUT+'/sky.webp',quality=82,method=6);im.resize((2048,528),Image.LANCZOS).save(OUT+'/sky_s.webp',quality=82,method=6)
e=90-(np.arange(64*8)+.5)/512*180;i,t=row(e);n=np.minimum(a[i]*(1-t)+a[i+1]*t,6).reshape(64,8,128,w//128,3).mean((1,3))
n[32:]=np.array([.17,.155,.14])*(n[16:32].mean()/.45);print('light by height',[np.round(n[k].mean(0),2).tolist() for k in(2,12,24,30,50)])
n=np.concatenate([n,np.ones((64,128,1),'f4')],2).astype('<f2');open(OUT+'/env.bin','wb').write(gzip.compress(n.tobytes(),9,mtime=0))
