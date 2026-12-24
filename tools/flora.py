"""Pune's plants -> 8-view cut-outs (albedo + canopy-bent normals). Photoscans are Poly Haven (CC0); false ashoka and palms are built here.
usage: flora.py <gltf|ashoka|coconut|royal> <outprefix> <res> [xy-stretch] [max height px frac]"""
import bpy,sys,math,random,bmesh,mathutils as mu
src,out,R=sys.argv[1],sys.argv[2],int(sys.argv[3]);SX=float(sys.argv[4]) if len(sys.argv)>4 else 1;PICK=sys.argv[5] if len(sys.argv)>5 else '';ROOTS='roots' in sys.argv
bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;random.seed(7);U=random.uniform
def mat(n,c,var=.25,r=.6):
  x=bpy.data.materials.new(n);x.use_nodes=True;t=x.node_tree;b=t.nodes['Principled BSDF'];b.inputs['Roughness'].default_value=r;a=t.nodes.new('ShaderNodeVertexColor');a.layer_name='C';m=t.nodes.new('ShaderNodeMix');m.data_type='RGBA';m.blend_type='MULTIPLY';m.inputs[0].default_value=1;m.inputs[6].default_value=(*c,1);t.links.new(a.outputs[0],m.inputs[7]);t.links.new(m.outputs[2],b.inputs['Base Color']);return x
class Mesh:
  def __init__(s):s.v=[];s.f=[];s.c=[]
  def strip(s,pts,col): # pts: list of (left,right)
    n=len(s.v)
    for l,r in pts:s.v+=[tuple(l),tuple(r)];s.c+=[col,col]
    for i in range(len(pts)-1):s.f.append((n+2*i,n+2*i+1,n+2*i+3,n+2*i+2))
  def tube(s,P,rad,col,k=9):
    n=len(s.v)
    for i,p in enumerate(P):
      d=(mu.Vector(P[min(i+1,len(P)-1)])-mu.Vector(P[max(i-1,0)])).normalized();a=d.orthogonal().normalized();b=d.cross(a);q=.82+.3*random.random()
      for j in range(k):v=mu.Vector(p)+(a*math.cos(j*6.283/k)+b*math.sin(j*6.283/k))*rad[i];s.v.append(tuple(v));s.c.append((col[0]*q,col[1]*q,col[2]*q,1))
    for i in range(len(P)-1):
      for j in range(k):s.f.append((n+i*k+j,n+i*k+(j+1)%k,n+(i+1)*k+(j+1)%k,n+(i+1)*k+j))
  def make(s,name,m):
    me=bpy.data.meshes.new(name);me.from_pydata(s.v,[],s.f);a=me.color_attributes.new('C','FLOAT_COLOR','POINT');a.data.foreach_set('color',[x for c in s.c for x in c]);me.materials.append(m);me.polygons.foreach_set('use_smooth',[True]*len(me.polygons));o=bpy.data.objects.new(name,me);sc.collection.objects.link(o);return o
def leaf(M,p,d,L,w,droop,col,n=4): # blade starting at p along d, bending down
  p=mu.Vector(p);d=mu.Vector(d).normalized();side=d.cross(mu.Vector((U(-.3,.3),U(-.3,.3),1))).normalized();P=[]
  for i in range(n+1):
    t=i/n;ww=w*math.sin(math.pi*min(1,.12+t*.88))**.7*(1 if t<1 else .1);P.append((p-side*ww/2,p+side*ww/2));d=(d+mu.Vector((0,0,-droop/n))).normalized();p=p+d*L/n
  M.strip(P,col)
def ashoka(H=11):
  L=Mesh();T=Mesh();T.tube([(U(-.03,.03),U(-.03,.03),z*H/12) for z in range(13)],[.15*(1-z/13.5)+.012 for z in range(13)],(.5,.42,.34))
  for i in range(1500):
    h=1.0+(H-1.1)*(i/1500);a=i*2.39996+U(-.3,.3);k=(h-1)/(H-1);rad=(1.05*(1-k)**.55*min(1,.55+k*3)+.08)*U(.8,1.12);p=mu.Vector((0,0,h));d=mu.Vector((math.cos(a),math.sin(a),-.1));Q=[p]
    for s in range(6):d=(d+mu.Vector((0,0,-.33))).normalized();Q.append(Q[-1]+d*rad/3.6)
    T.tube(Q,[.012]*7,(.35,.33,.2),3)
    for s in range(2,7):
      for sg in(-1,1):
        q=Q[s];dd=(d+mu.Vector((math.cos(a+sg*1.2),math.sin(a+sg*1.2),-.9))*.9);g=U(.55,1.15);y=random.random()<.10;leaf(L,q,dd,U(.17,.25),.038,.8,(g*1.25,g*1.2,g*.6,1) if y else (g*.85,g,g*.85,1))
  L.make('l',mat('leaf',(.052,.105,.022)));T.make('t',mat('bark',(.22,.18,.14)))
def frond(L,T,base,az,el,Ln,nl,ll,col,droop):
  d=mu.Vector((math.cos(az)*math.cos(el),math.sin(az)*math.cos(el),math.sin(el)));p=mu.Vector(base);P=[p.copy()];D=[d.copy()]
  for i in range(16):d=(d+mu.Vector((0,0,-droop/16*(.5+i/11)))).normalized();p=p+d*Ln/16;P.append(p.copy());D.append(d.copy())
  T.tube(P,[.032*(1-i/18)+.006 for i in range(17)],(.8,.9,.45),4)
  for i in range(nl):
    t=.16+.83*i/nl;x=t*16;k=min(15,int(x));q=P[k].lerp(P[k+1],x-k);dd=D[k];s=dd.cross(mu.Vector((0,0,1)));s=s.normalized() if s.length>.05 else mu.Vector((1,0,0));LL=ll*math.sin(math.pi*min(1,t*.8+.16))**.8
    for sg in(-1,1):g=U(.75,1.15);leaf(L,q,s*sg+dd*.55+mu.Vector((0,0,U(-.05,.22))),LL,.052,1.1,(col[0]*g,col[1]*g,col[2]*g,1),4)
def coconut(H=11):
  L=Mesh();T=Mesh();B=[(.9*(z/14)**1.7,.15*math.sin(z/5),z*H/14) for z in range(15)];T.tube(B,[.24]+[.15-.0035*z for z in range(14)],(1,1,1),12);top=mu.Vector(B[-1])
  for i in range(28):
    k=i/28;el=1.35-k*1.95;c=(1,1,1) if k<.8 else (2.4,1.55,.8) if k>.93 else (1.5,1.25,.8);frond(L,T,top+mu.Vector((0,0,.1)),i*2.39996,el,U(4.2,5),54,.92,c,1.15+.35*k)
  for i in range(11):
    a=i*2.4;q=top+mu.Vector((math.cos(a)*.28,math.sin(a)*.28,-.22-.12*(i%3)));n=len(T.v);[T.v.append(tuple(q+mu.Vector((math.sin(u)*math.cos(w)*.12,math.sin(u)*math.sin(w)*.12,math.cos(u)*.15)))) or T.c.append((1.1,1.4,.5,1)) for u in [j*math.pi/5 for j in range(6)] for w in [j*math.pi/4 for j in range(8)]];[T.f.append((n+u*8+w,n+u*8+(w+1)%8,n+u*8+8+(w+1)%8,n+u*8+8+w)) for u in range(5) for w in range(8)]
  L.make('l',mat('leaf',(.075,.125,.022)));T.make('t',mat('bark',(.26,.23,.19)))
def royal(H=11):
  L=Mesh();T=Mesh();S=Mesh();zz=[z*H/16 for z in range(17)];T.tube([(0,0,z) for z in zz],[.29,.25]+[.2+.05*math.sin(i/14*math.pi) for i in range(15)],(1,1,1),14);S.tube([(0,0,H+z*.34) for z in range(6)],[.17,.18,.17,.14,.1,.06],(1,1,1),12)
  for i in range(17):k=i/17;frond(L,S,(0,0,H+1.5),i*2.39996,1.3-k*1.45,U(3.4,4),64,.78,(1,1,1),1.35)
  L.make('l',mat('leaf',(.06,.115,.022)));T.make('t',mat('bark',(.42,.40,.36)));S.make('s',mat('shaft',(.13,.2,.05)))
if src in('ashoka','coconut','royal'):globals()[src]()
else:
  bpy.ops.import_scene.gltf(filepath=src)
  if PICK and PICK not in('-','roots'): # one plant out of a scatter set
    k=[o for o in bpy.data.objects if o.type=='MESH'];k.sort(key=lambda o:o.name);keep=k[int(PICK)]
    for o in k:
      if o is not keep:bpy.data.objects.remove(o,do_unlink=True)
bpy.context.view_layer.update();ms=[o for o in bpy.data.objects if o.type=='MESH'];pts=[o.matrix_world@mu.Vector(c) for o in ms for c in o.bound_box];cx=(max(p.x for p in pts)+min(p.x for p in pts))/2;cy=(max(p.y for p in pts)+min(p.y for p in pts))/2
if src=='coconut':cx=cy=0
z0=min(p.z for p in pts);z1=max(p.z for p in pts);h=z1-z0
if ROOTS: # banyan: hanging aerial roots under the canopy
  T=Mesh();w0=max(p.x for p in pts)-cx
  for i in range(150):
    a=U(0,6.283);r=w0*U(.12,.62);x,y=cx+math.cos(a)*r,cy+math.sin(a)*r;top=z0+h*U(.42,.6);bot=z0 if random.random()<.12 else top-h*U(.08,.32);n=8;rr=.012*h/5*(2.6 if bot==z0 else U(.35,.9));T.tube([(x+U(-.02,.02)*h/5,y+U(-.02,.02)*h/5,top+(bot-top)*j/n) for j in range(n+1)],[rr]*(n+1),(1,1,1),5)
  T.make('roots',mat('rootm',(.17,.13,.10)))
if SX!=1:
  e=bpy.data.objects.new('e',None);sc.collection.objects.link(e);e.location=(cx,cy,0)
  for o in list(bpy.data.objects):
    if o.parent is None and o is not e:o.parent=e;o.matrix_parent_inverse=e.matrix_world.inverted() if False else mu.Matrix.Translation((-cx,-cy,0))
  e.scale=(SX,SX,1);bpy.context.view_layer.update()
import numpy as np
w=0;dg=bpy.context.evaluated_depsgraph_get()
for o in ms+[x for x in bpy.data.objects if x.name=='roots']:
  a=np.empty(len(o.data.vertices)*3,'f4');o.data.vertices.foreach_get('co',a);a=a.reshape(-1,3)[::7];M=np.array(o.matrix_world);a=a@M[:3,:3].T+M[:3,3];w=max(w,float(np.hypot(a[:,0]-cx,a[:,1]-cy).max()))
e2=max(h,2*w)*1.01
sc.render.engine='CYCLES';sc.cycles.use_denoising=False;sc.cycles.transparent_max_bounces=20;sc.cycles.max_bounces=0;sc.render.threads_mode='FIXED';sc.render.threads=1;sc.render.film_transparent=True;sc.render.resolution_x=sc.render.resolution_y=R;sc.render.use_persistent_data=True;sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGBA'
c=bpy.data.cameras.new('c');c.type='ORTHO';c.ortho_scale=e2;c.clip_end=900;co=bpy.data.objects.new('c',c);sc.collection.objects.link(co);sc.camera=co
def rewire(kind):
  for m in bpy.data.materials:
    if not m.use_nodes:continue
    t=m.node_tree;n=t.nodes;o=next((x for x in n if x.type=='OUTPUT_MATERIAL'),None);b=next((x for x in n if x.type=='BSDF_PRINCIPLED'),None)
    if not o or not b:continue
    a=b.inputs['Alpha'].links[0].from_socket if b.inputs['Alpha'].links else None;em=n.new('ShaderNodeEmission')
    if 'key' in sys.argv and b.inputs['Base Color'].links: # scans whose leaf cards sit on black without an alpha map
      r=n.new('ShaderNodeVectorMath');r.operation='LENGTH';t.links.new(b.inputs['Base Color'].links[0].from_socket,r.inputs[0]);k=n.new('ShaderNodeMath');k.operation='GREATER_THAN';k.inputs[1].default_value=.02;t.links.new(r.outputs['Value'],k.inputs[0]);a=k.outputs[0]
    if kind=='col':
      i=b.inputs['Base Color'];g=n.new('ShaderNodeNewGeometry')
      if i.links:col=i.links[0].from_socket
      else:v=n.new('ShaderNodeRGB');v.outputs[0].default_value=i.default_value;col=v.outputs[0]
      ao=n.new('ShaderNodeAmbientOcclusion');ao.inputs['Distance'].default_value=h*.09;ao.samples=6;mx=n.new('ShaderNodeMix');mx.data_type='RGBA';mx.blend_type='MULTIPLY';mx.inputs[0].default_value=.85;t.links.new(col,mx.inputs[6]);t.links.new(ao.outputs[0],mx.inputs[7]);t.links.new(mx.outputs[2],em.inputs[0])
    else:
      g=n.new('ShaderNodeNewGeometry');s=n.new('ShaderNodeVectorMath');s.operation='SUBTRACT';s.inputs[1].default_value=(cx,cy,z0+h*.5);t.links.new(g.outputs['Position'],s.inputs[0]);k=n.new('ShaderNodeVectorMath');k.operation='MULTIPLY';k.inputs[1].default_value=(1/w,1/w,2/h);t.links.new(s.outputs[0],k.inputs[0]);ad=n.new('ShaderNodeVectorMath');ad.operation='MULTIPLY_ADD';ad.inputs[1].default_value=(.6,)*3;t.links.new(g.outputs['Normal'],ad.inputs[0]);t.links.new(k.outputs[0],ad.inputs[2]);nn=n.new('ShaderNodeVectorMath');nn.operation='NORMALIZE';t.links.new(ad.outputs[0],nn.inputs[0]);tr=n.new('ShaderNodeVectorTransform');tr.vector_type='NORMAL';tr.convert_from='WORLD';tr.convert_to='CAMERA';t.links.new(nn.outputs[0],tr.inputs[0]);mm=n.new('ShaderNodeVectorMath');mm.operation='MULTIPLY_ADD';mm.inputs[1].default_value=(.5,.5,-.5);mm.inputs[2].default_value=(.5,.5,.5);t.links.new(tr.outputs[0],mm.inputs[0]);t.links.new(mm.outputs[0],em.inputs[0])
    L=em.outputs[0]
    if a:tp=n.new('ShaderNodeBsdfTransparent');q=n.new('ShaderNodeMixShader');t.links.new(a,q.inputs[0]);t.links.new(tp.outputs[0],q.inputs[1]);t.links.new(L,q.inputs[2]);L=q.outputs[0]
    t.links.new(L,o.inputs[0])
VS=range(8) if 'one' not in sys.argv else [0]
for kind,sp,vt in(('col',24,'Standard'),('nrm',8,'Raw')):
  rewire(kind);sc.view_settings.view_transform=vt;sc.cycles.samples=sp
  for v in VS:a=v*math.pi/4;co.location=(cx+math.sin(a)*300,cy-math.cos(a)*300,z0+e2/2);co.rotation_euler=(math.pi/2,0,a);sc.render.filepath=f'{out}_{kind}{v}.png';bpy.ops.render.render(write_still=True)
print('OK',out.split('/')[-1],'h',round(h,2),'frame/h',round(e2/h,3))
