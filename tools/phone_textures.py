# Lighter copies of the facade atlas at exactly the size the phone tiers use. Run after pack_facades.py.
from PIL import Image
import sys
D=sys.argv[1] if len(sys.argv)>1 else 'public/t'
for n,w,q in(('fac_col',2048,80),('fac_msk',1024,86),('fac_nrm',1024,90)):
  i=Image.open(f'{D}/{n}.webp').convert('RGB');i.resize((w,w*i.height//i.width),Image.LANCZOS).save(f'{D}/{n}_s.webp',quality=q,method=6)
