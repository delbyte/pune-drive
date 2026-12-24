"""Poly Haven surfaces (CC0) -> neutral 512 px detail maps: every channel averages 0.4 linear, so the shader decides the real colour."""
import sys,numpy as np
from PIL import Image
D,OUT=sys.argv[1:3]
for o,n,keep in(('paver','concrete_pavers',.8),('dirt','gravelly_sand',.5),('conc','dirty_concrete',.7),('asphalt','asphalt_04',.3),('plaster','painted_plaster_wall',.3)):
  a=(np.asarray(Image.open(f'{D}/{n}_diff.jpg').convert('RGB').resize((512,512),Image.LANCZOS),'f4')/255)**2.2;m=a.mean((0,1));a=a/m*.4;L=a.mean(-1,keepdims=True);a=L+(a-L)*keep
  Image.fromarray((np.clip(a,0,1)**(1/2.2)*255).astype('u1')).save(f'{OUT}/{o}.webp',quality=78)
Image.open(f'{D}/asphalt_04_nor_gl.jpg').convert('RGB').resize((512,512)).save(f'{OUT}/asphalt_n.webp',quality=80)
g=(np.asarray(Image.open(f'{OUT}/grass.webp').convert('RGB'),'f4')/255)**2.2;g=g/g.mean((0,1))*.4;Image.fromarray((np.clip(g,0,1)**(1/2.2)*255).astype('u1')).save(f'{OUT}/grass.webp',quality=78)
