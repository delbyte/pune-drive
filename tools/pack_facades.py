"""Pack facade passes into two 4x3 atlases: albedo(AO baked)+tint mask, normal.xy+height+gloss."""
import sys,numpy as np;from PIL import Image
D,OUT=sys.argv[1],sys.argv[2];R=int(sys.argv[3])
A=np.zeros((3*R,4*R,4),'u1');N=A.copy()
for i in range(12):
  z=np.load(f'{D}/f{i}.npz');col,ao,nx,ny,h,t,g=[z[k].astype('f4') for k in('col','ao','nx','ny','h','tint','gl')]
  c=np.clip(col*(.35+.65*np.clip(ao,0,1))[...,None],0,1);c=np.where(c<.0031308,c*12.92,1.055*c**(1/2.4)-.055)
  a=np.dstack([c,np.clip(t,0,1)]);n=np.dstack([nx*.5+.5,ny*.5+.5,np.clip((h+1.3)/2.6,0,1),np.clip(g,0,1)])
  f=lambda x:np.asarray(Image.merge('RGBA',[Image.fromarray((np.clip(x[...,k],0,1)*255).astype('u1')).resize((R,R),Image.LANCZOS) for k in range(4)]))
  y,x=(i//4)*R,(i%4)*R;A[y:y+R,x:x+R]=f(a);N[y:y+R,x:x+R]=f(n)
# rgb and mask stored as separate opaque images: browsers premultiply alpha and would corrupt data channels
q=lambda a,n,**k:Image.fromarray(a).save(f'{OUT}/{n}.webp',**k)
q(A[...,:3],'fac_col',quality=84);h_=lambda a:np.asarray(Image.fromarray(a).resize((4096,3072),Image.LANCZOS));q(h_(np.dstack([A[...,3],N[...,3],N[...,2]])),'fac_msk',quality=85);q(h_(np.dstack([N[...,0],N[...,1],N[...,2]])),'fac_nrm',quality=90)
