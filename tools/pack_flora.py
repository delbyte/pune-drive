"""12 plants x 8 views -> tree_col.webp / tree_nrm.webp (rows = species, columns = view angle)."""
import sys,numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt as edt
D,OUT=sys.argv[1:3]
# per-plant colour correction to a dry-season Pune look: (r,g,b) gain
TINT={0:(1.0,1.12,.8),1:(1.05,1.12,.8),2:(.95,1.05,.8),3:(.8,1.0,.75),4:(1.0,1.15,.85),5:(1.12,1.06,.8),6:(1.35,1.5,1.2),7:(1.35,1.4,1.1),8:(1.3,1.4,1.1),9:(1,1.0,.8),10:(1.,1.,.9),11:(1.75,1.2,.75)}
def pack(R,name,q,kind):
  W=np.zeros((12*R,8*R,4),'f4')
  for s in range(12):
    for v in range(8):
      c=np.asarray(Image.open(f'{D}/s{s}_{kind}{v}.png').convert('RGBA'),'f4')/255
      al=c[...,3];i=edt(al<.55,return_distances=False,return_indices=True);rgb=c[...,:3][tuple(i)]      # bleed colour outwards so mips have no dark halo
      if kind=='col':rgb=np.clip(rgb**2.2*np.array(TINT[s]),0,1);L=rgb.mean(-1,keepdims=True);rgb=np.clip(L+(rgb-L)*.92,0,1)**(1/2.2)
      im=np.concatenate([rgb,al[...,None]],-1);im=np.stack([np.asarray(Image.fromarray((im[...,k]*255).astype('u1')).resize((R,R),Image.LANCZOS)) for k in range(4)],-1);im[-1:,:,3]=0;im[:1,:,3]=0;im[:,:1,3]=0;im[:,-1:,3]=0;W[s*R:(s+1)*R,v*R:(v+1)*R]=im
  I=Image.fromarray(W.astype('u1'));I=I if kind=='col' else I.convert('RGB');I.save(f'{OUT}/{name}.webp',quality=q,alpha_quality=70,method=5,exact=True);return I
a=pack(256,'tree_col',80,'col');pack(256,'tree_nrm',70,'nrm');pack(512,'tree_col_hi',74,'col')
if len(sys.argv)>3:
  bg=Image.new('RGB',(12*256,256*2),(168,186,206))
  for s in range(12):
    for k,v in enumerate((0,3)):t=a.crop((v*256,s*256,v*256+256,s*256+256));bg.paste(t,(s*256,k*256),t)
  bg.resize((1800,300)).save(sys.argv[3])
