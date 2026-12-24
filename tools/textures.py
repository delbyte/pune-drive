"""Poly Haven surfaces (CC0) -> neutral detail maps: every channel averages 0.4 linear, so the shader decides the real colour. 1024 px, plus 512 px copies (_s) for phones."""
import sys,numpy as np
from PIL import Image
D,OUT=sys.argv[1:3]
for z,sf in((1024,''),(512,'_s')):
  for o,n,keep in(('paver','concrete_pavers',.8),('dirt','gravelly_sand',.6),('conc','dirty_concrete',.7),('asphalt','asphalt_04',.3),('plaster','painted_plaster_wall',.3)):
    a=(np.asarray(Image.open(f'{D}/{n}_diff.jpg').convert('RGB').resize((z,z),Image.LANCZOS),'f4')/255)**2.2;m=a.mean((0,1));a=a/m*.4;L=a.mean(-1,keepdims=True);a=L+(a-L)*keep
    if o=='conc':a=.4+(a-.4)*.42 # calm the stains
    Image.fromarray((np.clip(a,0,1)**(1/2.2)*255).astype('u1')).save(f'{OUT}/{o}{sf}.webp',quality=80)
    if o!='conc':Image.open(f'{D}/{n}_nor_gl.jpg').convert('RGB').resize((z,z),Image.LANCZOS).save(f'{OUT}/{o}_n{sf}.webp',quality=82)
