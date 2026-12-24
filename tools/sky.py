"""Poly Haven photo sky (CC0) -> small dome image + lighting map, turned so its sun sits where Pune's is on a December afternoon."""
import bpy,sys,math,gzip,numpy as np
from PIL import Image
D,OUT=sys.argv[1:3];n='kloofendal_43d_clear_puresky';im=bpy.data.images.load(f'{D}/{n}.hdr');w,h=im.size;a=np.array(im.pixels[:],'f4').reshape(h,w,4)[::-1,:,:3]
y,x=np.unravel_index((a@[.21,.72,.07]).argmax(),(h,w));az=math.radians(215);u1=math.atan2(-math.cos(az),math.sin(az))/(2*math.pi)+.5;sh=u1-(x+.5)/w;print('sun elevation',90-(y+.5)/h*180)
a=np.roll(a,round(sh*w),1);a=np.minimum(a,12).reshape(64,h//64,128,w//128,3).mean((1,3));a[33:]=np.array([.30,.26,.21])*a[20:31].mean()*.9   # warm dusty ground bounce
e=np.concatenate([a,np.ones((64,128,1),'f4')],2).astype('<f2');open(OUT+'/env.bin','wb').write(gzip.compress(e.tobytes(),9,mtime=0))
j=Image.open(f'{D}/{n}.jpg').convert('RGB');W,H=j.size;j=np.roll(np.asarray(j),round(sh*W),1)[:H//2+H//64];Image.fromarray(j).resize((2048,528),Image.LANCZOS).save(OUT+'/sky.webp',quality=84);print(W,H,j.shape)
