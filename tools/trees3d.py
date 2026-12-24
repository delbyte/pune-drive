"""Scanned trees -> light 3D trees for street level: scanned trunk and limbs, plus leaf-sprig cards rendered from the scan's own leaves.
usage: trees3d.py <gltf|ashoka|coconut|royal> <outprefix> <cards> <sprig size in scan metres> <card size / tree height> [mesh index]"""
import bpy,sys,math,os,json,numpy as np,mathutils as mu
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
SRC,OUT=sys.argv[1:3];NC,SP,CS=int(sys.argv[3]),float(sys.argv[4]),float(sys.argv[5]);PICK=sys.argv[6] if len(sys.argv)>6 else '';rg=np.random.default_rng(5);PROC=SRC in('ashoka','coconut','royal')
here=os.path.dirname(os.path.abspath(__file__))
if PROC:
  code=open(here+'/flora.py').read().split("if src in('ashoka'")[0]
  if SRC!='ashoka':code=code.replace("LL,.052,1.1,(col[0]*g,col[1]*g,col[2]*g,1),4)","LL,.085,1.1,(col[0]*g,col[1]*g,col[2]*g,1),2)").replace(',54,.92,',',34,.95,').replace(',64,.78,',',38,.82,')
  av=sys.argv;sys.argv=['f',SRC,'x','512'];exec(code);sys.argv=av;globals()[SRC]()
else:
  bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=SRC)
  if PICK:
    k=sorted([o for o in bpy.data.objects if o.type=='MESH'],key=lambda o:o.name)
    for o in k:
      if o is not k[int(PICK)]:bpy.data.objects.remove(o,do_unlink=True)
sc=bpy.context.scene;bpy.context.view_layer.update();ms=[o for o in bpy.data.objects if o.type=='MESH']
pts=[o.matrix_world@mu.Vector(c) for o in ms for c in o.bound_box];mn=np.array(pts).min(0);mx=np.array(pts).max(0);C0=np.array([(mn[0]+mx[0])/2,(mn[1]+mx[1])/2,mn[2]]);H=mx[2]-mn[2]
if SRC=='coconut':C0[:2]=0
G={} # material name -> P (verts), I (tris), UV (per corner), col
for o in ms:
  me=o.data;me.calc_loop_triangles();n=len(me.loop_triangles);I=np.empty(n*3,'i4');me.loop_triangles.foreach_get('vertices',I);L=np.empty(n*3,'i4');me.loop_triangles.foreach_get('loops',L);M=np.empty(n,'i4');me.loop_triangles.foreach_get('material_index',M)
  P=np.empty(len(me.vertices)*3,'f4');me.vertices.foreach_get('co',P);W=np.array(o.matrix_world);P=P.reshape(-1,3)@W[:3,:3].T+W[:3,3]
  uv=np.zeros((len(me.loops),2),'f4')
  if me.uv_layers:a=np.empty(len(me.loops)*2,'f4');me.uv_layers[0].data.foreach_get('uv',a);uv=a.reshape(-1,2)
  cl=np.ones((len(P),4),'f4')
  if me.color_attributes and me.color_attributes[0].domain=='POINT' and PROC:a=np.empty(len(P)*4,'f4');me.color_attributes[0].data.foreach_get('color',a);cl=a.reshape(-1,4)
  I=I.reshape(-1,3);L=L.reshape(-1,3)
  for k in np.unique(M):s=M==k;G.setdefault(me.materials[k].name,[]).append((P,I[s],uv[L[s]],cl,me.materials[k]))
def parts(P,I):
  _,w=np.unique(np.round(P,5),axis=0,return_inverse=True);w=w.ravel();J=w[I];N=w.max()+1;k,l=connected_components(coo_matrix((np.ones(len(J)*2,'u1'),(np.r_[J[:,0],J[:,1]],np.r_[J[:,1],J[:,2]])),(N,N)),False);f=l[J[:,0]];u,f=np.unique(f,return_inverse=True);return f.ravel()
isleaf=lambda n:'leaf' in n or 'leaves' in n
def mesh(P,I,uv,cl,mat,name):
  u,q=np.unique(I,return_inverse=True);q=q.reshape(-1,3);me=bpy.data.meshes.new(name);me.vertices.add(len(u));me.vertices.foreach_set('co',P[u].astype('f4').ravel());me.loops.add(len(q)*3);me.loops.foreach_set('vertex_index',q.ravel().astype('i4'));me.polygons.add(len(q));me.polygons.foreach_set('loop_start',np.arange(len(q),dtype='i4')*3)
  me.uv_layers.new(name='UVMap').data.foreach_set('uv',uv.reshape(-1).astype('f4'));a=me.color_attributes.new('C','FLOAT_COLOR','POINT');a.data.foreach_set('color',cl[u].ravel().astype('f4'));me.materials.append(mat);me.polygons.foreach_set('use_smooth',np.ones(len(q),bool));me.update(calc_edges=True);me.validate();o=bpy.data.objects.new(name,me);sc.collection.objects.link(o);return o
for o in ms:o.hide_render=True
# --- wood: the thickest pieces, decimated
hdr={'h':float(H),'bark':[]};blob=b''
def put(a):
  global blob
  while len(blob)%4:blob+=b'\0'
  o=len(blob);blob+=a.tobytes();return [o,int(a.size)]
def wood(name,target,cap,tint=None):
  global blob
  for P,I,uv,cl,mat in G[name]:
    f=parts(P,I);n=f.max()+1;c=(P[I].mean(1));lo=np.full((n,3),1e9);hi=-lo;np.minimum.at(lo,f,c);np.maximum.at(hi,f,c);ext=np.linalg.norm(hi-lo,axis=1);od=np.argsort(-ext)[:cap];s=np.isin(f,od);o=mesh(P,I[s],uv[s],cl,mat,'w')
    bpy.ops.object.select_all(action='DESELECT');bpy.context.view_layer.objects.active=o;o.select_set(True)
    if s.sum()>target:
      for k,e in enumerate((1e-5,H*2e-4,H*4e-4)): # weld a little harder each time the seams stop the decimator
        md=o.modifiers.new('w','WELD');md.merge_threshold=e;bpy.ops.object.modifier_apply(modifier='w');nt=sum(len(p.vertices)-2 for p in o.data.polygons)
        if nt<=target*1.3:break
        d=o.modifiers.new('d','DECIMATE');d.ratio=target/nt;bpy.ops.object.modifier_apply(modifier='d')
    me=o.data;me.calc_loop_triangles();T=len(me.loop_triangles);L=np.empty(T*3,'i4');me.loop_triangles.foreach_get('loops',L);V=np.empty(T*3,'i4');me.loop_triangles.foreach_get('vertices',V)
    p=np.empty(len(me.vertices)*3,'f4');me.vertices.foreach_get('co',p);p=p.reshape(-1,3);nr=np.empty(len(p)*3,'f4');me.vertex_normals.foreach_get('vector',nr);nr=nr.reshape(-1,3);u=np.empty(len(me.loops)*2,'f4');me.uv_layers[0].data.foreach_get('uv',u);u=u.reshape(-1,2);cc=np.empty(len(p)*4,'f4');me.color_attributes[0].data.foreach_get('color',cc);cc=cc.reshape(-1,4)
    A=np.c_[p[V],nr[V],u[L],cc[V][:,:3]];A,ix=np.unique(np.round(A,4),axis=0,return_inverse=True);ix=ix.ravel();q=(A[:,:3]-C0)/H;q=np.c_[q[:,0],q[:,2],-q[:,1]];m=np.c_[A[:,3],A[:,5],-A[:,4]];m/=np.linalg.norm(m,axis=1,keepdims=True)+1e-9
    ul=A[:,6:8].min(0);us=np.ptp(A[:,6:8],axis=0)+1e-6
    b=dict(name=name,tris=T,nv=len(A),leaf=isleaf(name),uv=[*map(float,ul),*map(float,us)],p=put(np.round(np.clip(q,-1.6,1.6)*20000).astype('<i2')),n=put(np.round(m*127).astype('i1')),t=put(np.round((A[:,6:8]-ul)/us*65535).astype('<u2')),i=put(ix.astype('<u4' if len(A)>65535 else '<u2')))
    if tint is not None:b['c']=put(np.clip(np.sqrt(np.clip(A[:,8:]*tint,0,1))*255,0,255).astype('u1'))
    hdr['bark'].append(b);print(name,'tris',T,'verts',len(A));bpy.data.objects.remove(o)
if PROC:
  base={'ashoka':{'bark':(.22,.18,.14)},'coconut':{'leaf':(.075,.125,.022),'bark':(.26,.23,.19)},'royal':{'leaf':(.06,.115,.022),'bark':(.42,.40,.36),'shaft':(.13,.2,.05)}}[SRC]
  for n in G:
    k=next((b for b in base if n.startswith(b)),None)
    if k:wood(n,14000,99999 if SRC!='ashoka' else 1,np.array(base[k]))
else:
  for n in G:
    if not isleaf(n) and 'twig' not in n:wood(n,5200 if 'branch' not in n else 5200,1 if('trunk' in n or n.startswith('island') and 'branch' not in n) else 22 if n.startswith('jac') else 420)
# --- leaves: sprigs cut from the scan, and where they sit
lf=[g for n in G if isleaf(n) for g in G[n]] if NC else []
if lf:
  P,I,uv,cl,mat=max(lf,key=lambda g:len(g[1]));f=parts(P,I);n=f.max()+1;cn=np.bincount(f,minlength=n);ce=np.stack([np.bincount(f,P[I].mean(1)[:,k],n)/cn for k in range(3)],1);kt=cKDTree(ce);mid=np.array([C0[0],C0[1],C0[2]+H*.55])
  wd=[g for nn in G if not isleaf(nn) and('branch' in nn or 'twig' in nn or nn.startswith('searsia')) for g in G[nn]];wdp=[(g,parts(g[0],g[1])) for g in wd];wdc=[np.stack([np.bincount(q,g[0][g[1]].mean(1)[:,k])/np.bincount(q) for k in range(3)],1) for g,q in wdp]
  od=np.argsort(f,kind='stable');st=np.r_[0,np.cumsum(cn)]
  sc.render.engine='CYCLES';sc.cycles.samples=24;sc.cycles.use_denoising=False;sc.cycles.max_bounces=0;sc.cycles.transparent_max_bounces=24;sc.render.film_transparent=True;sc.render.resolution_x=sc.render.resolution_y=512;sc.view_settings.view_transform='Standard';sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGBA';sc.render.threads_mode='FIXED';sc.render.threads=2
  w=bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(1,1,1,1)
  def upstream(k): # the image behind a socket, past any vertex-colour mixing
    q=[l.from_node for l in k.links]
    while q:
      n=q.pop(0)
      if n.type=='TEX_IMAGE':return n
      q+=[l.from_node for i in n.inputs for l in i.links]
  for m in bpy.data.materials:
    if m.use_nodes:
      b=next((x for x in m.node_tree.nodes if x.type=='BSDF_PRINCIPLED'),None);t=b and not PROC and upstream(b.inputs['Base Color'])
      if t:m.node_tree.links.new(t.outputs['Color'],b.inputs['Base Color'])
      b=next((x for x in m.node_tree.nodes if x.type=='BSDF_PRINCIPLED'),None)
      if b:
        for k,v in(('Specular IOR Level',0),('Roughness',1),('Metallic',0)):
          for l in list(b.inputs[k].links):m.node_tree.links.remove(l)
          b.inputs[k].default_value=v
  c=bpy.data.cameras.new('c');c.type='ORTHO';c.ortho_scale=SP*1.13;co=bpy.data.objects.new('c',c);sc.collection.objects.link(co);sc.camera=co
  out=ce-mid;rad=np.linalg.norm(out*[1,1,1.2],axis=1);shell=np.nonzero(rad>np.quantile(rad,.7))[0]
  def clump(k,seed):
    best=None
    for tr in range(5):
      s0=ce[rg.choice(shell)];d=(s0-mid);d/=np.linalg.norm(d)+1e-9;near=np.array(kt.query_ball_point(s0,SP*.46));rel=ce[near]-s0;side=rel-np.outer(rel@d,d);an=np.arctan2(side@np.cross(d,[0,0,1.]),side[:,2]);lim=SP*.44*(.74+.26*np.sin(an*3+k+seed)*np.sin(an*2+1.3*k))
      near=near[(np.linalg.norm(side,axis=1)<lim)&(np.abs(rel@d)<SP*.36)]
      if best is None or len(near)>len(best[0]):best=(near,s0,d)
    near,s0,d=best;near=near[:9000];fs=np.concatenate([od[st[a]:st[a+1]] for a in near]);ob=[mesh(P,I[fs],uv[fs],cl,mat,'l')]
    for (g,q),wc in zip(wdp,wdc):
      s=np.isin(q,np.nonzero(np.linalg.norm(wc-s0,axis=1)<SP*.36)[0])
      if s.any() and s.sum()<400000:ob.append(mesh(g[0],g[1][s],g[2][s],g[3],g[4],'t'))
    return ob,s0,d
  for k in range(4): # several clumps on top of each other until the card is a full spray of leaves
    ob,s0,d=clump(k,0);v=mu.Vector(d*.8+rg.normal(0,.3,3)).normalized();co.location=mu.Vector(s0)+v*20;co.rotation_euler=v.to_track_quat('Z','Y').to_euler();c.clip_end=60;sc.render.filepath=f'{OUT}_{k}.png'
    for t in range(9):
      bpy.ops.render.render(write_still=True);im=bpy.data.images.load(f'{OUT}_{k}.png');a=np.array(im.pixels[:]).reshape(512,512,4);bpy.data.images.remove(im);cov=float((a[...,3]>.5).mean())
      if cov>.33:break
      o2,s2,d2=clump(k,t+1);R=mu.Vector(d2).rotation_difference(mu.Vector(d)).to_matrix().to_4x4();X=mu.Matrix.Translation(mu.Vector(s0)-mu.Vector(d)*SP*.12*(t+1)+mu.Vector(rg.normal(0,SP*.05,3)))@R@mu.Matrix.Translation(-mu.Vector(s2))
      for o in o2:o.matrix_world=X
      ob+=o2
    for o in ob:bpy.data.objects.remove(o)
    print('sprig',k,'clumps',t+1,'cover',round(cov,2),'rgb',a[a[...,3]>.9][:,:3].mean(0).round(3))
  # centres: k-means over the leaves, so cards follow the real canopy
  K=ce[rg.choice(n,min(n,40000),replace=False)];Z=K[rg.choice(len(K),NC,replace=False)].copy()
  for _ in range(6):
    l=cKDTree(Z).query(K)[1];ct=np.bincount(l,minlength=NC);nz=ct>0
    for a in range(3):Z[nz,a]=(np.bincount(l,K[:,a],NC)/np.maximum(ct,1))[nz]
  Zk=cKDTree(Z);q=(Z-C0)/H;o_=Z-mid;o_/=np.linalg.norm(o_,axis=1,keepdims=True)
  dens=np.array([sum(1 for j in Zk.query_ball_point(Z[i]+np.array([0,0,H*.09])+o_[i]*H*.05,H*.11) if (Z[j]-Z[i])@(o_[i]+[0,0,.8])>0) for i in range(NC)]);ao=np.exp(-dens/np.quantile(dens,.85)*1.15);ao=(ao-ao.min())/np.ptp(ao);nb=Zk.query(Z,14)[1];ao=ao[nb].mean(1);ao=ao[nb].mean(1);ao=(ao-ao.min())/np.ptp(ao) # smooth: neighbours share their light, or every card reads as its own blob
  nrm=o_+rg.normal(0,.55,(NC,3))+[0,0,.35];nrm/=np.linalg.norm(nrm,axis=1,keepdims=True);t1=np.cross(nrm,rg.normal(0,1,(NC,3)));t1/=np.linalg.norm(t1,axis=1,keepdims=True)
  if SRC=='ashoka':t1=np.cross(nrm,[0,0,1.]);t1/=np.linalg.norm(t1,axis=1,keepdims=True)
  t2=np.cross(nrm,t1);t2*=np.sign(t2[:,2:]+1e-9) if SRC=='ashoka' else 1;s=CS/2*rg.uniform(.8,1.2,(NC,1));O=np.stack([(-t1-t2)*s,(t1-t2)*s,(t1+t2)*s,(-t1+t2)*s],1)-nrm[:,None]*s[:,None]*.22 # corners fold back a little
  sn=O/np.linalg.norm(O,axis=2,keepdims=True)*.22+o_[:,None]*.8+np.array([0,0,.3]);sn/=np.linalg.norm(sn,axis=2,keepdims=True);sw=lambda a:np.stack([a[...,0],a[...,2],-a[...,1]],-1)
  hdr['card']=dict(n=NC,p=put(np.round(np.clip(sw(q),-1.6,1.6)*20000).astype('<i2')),o=put(np.round(np.clip(sw(O),-1.6,1.6)*20000).astype('<i2')),nr=put(np.round(sw(sn)*127).astype('i1')),k=put(np.c_[rg.integers(0,4,NC),np.round(ao*255)].astype('u1')))
json.dump(hdr,open(OUT+'.json','w'));open(OUT+'.bin','wb').write(blob);print('OK',SRC.split('/')[-1],'H',round(float(H),2),len(blob))
