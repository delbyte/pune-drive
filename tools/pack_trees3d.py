"""trees3d.py output -> m/trees.bin (geometry, gzip) + t/leaf.webp (sprigs, 6 species x 4) + t/bark.webp (scanned bark, 3 x 3), with half-size copies for phones."""
import sys,json,gzip,numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt as edt
D,PH,OUT=sys.argv[1:4];N=['jac','isl1','isl2','small','lucida','ashoka','coconut','royal']
BK={'jacaranda_tree_branches':('jacaranda_tree','jacaranda_tree_branches'),'jacaranda_tree_trunk':('jacaranda_tree','jacaranda_tree_trunk'),'island_tree_01':('island_tree_01','island_tree_01'),'island_tree_01_branches':('island_tree_01','island_tree_01_branches'),'island_tree_02':('island_tree_02','island_tree_02'),'island_tree_02_branches':('island_tree_02','island_tree_02_branches'),'tree_small_02_trunk':('tree_small_02','tree_small_02'),'tree_small_02_branches':('tree_small_02','tree_small_02_branch'),'searsia_lucida':('searsia_lucida','searsia_lucida')}
K=list(BK);blob=b'';H=[]
for n in N:
  h=json.load(open(f'{D}/{n}.json'));b=open(f'{D}/{n}.bin','rb').read();h['o']=len(blob);h['name']=n
  for q in h['bark']:q['tex']=K.index(q['name']) if q['name'] in K else -1
  blob+=b+b'\0'*(-len(b)%4);H.append(h)
j=json.dumps(H,separators=(',',':')).encode();j+=b' '*(-len(j)%4);open(f'{OUT}/m/trees.bin','wb').write(gzip.compress(np.array([len(j)],'<u4').tobytes()+j+blob,9))
A=np.zeros((6*512,4*512,4),'u1')
for i,n in enumerate(N[:6]):
  for k in range(4):
    c=np.asarray(Image.open(f'{D}/{n}_{k}.png').convert('RGBA'),'f4');al=c[...,3];q=edt(al<200,return_distances=False,return_indices=True);rgb=c[...,:3][tuple(q)];al=al.copy();al[:2]=al[-2:]=0;al[:,:2]=al[:,-2:]=0
    A[i*512:i*512+512,k*512:k*512+512]=np.concatenate([rgb,al[...,None]],-1)
I=Image.fromarray(A);I.save(f'{OUT}/t/leaf.webp',quality=82,alpha_quality=80,method=6,exact=True);I.resize((1024,1536),Image.LANCZOS).save(f'{OUT}/t/leaf_s.webp',quality=80,alpha_quality=75,method=6,exact=True)
B=Image.new('RGB',(3*1024,3*1024))
for i,k in enumerate(K):d,t=BK[k];B.paste(Image.open(f'{PH}/{d}/textures/{t}_diff_1k.jpg').convert('RGB').resize((1024,1024)),(i%3*1024,i//3*1024))
B.save(f'{OUT}/t/bark.webp',quality=74,method=6);B.resize((1536,1536),Image.LANCZOS).save(f'{OUT}/t/bark_s.webp',quality=74,method=6)
