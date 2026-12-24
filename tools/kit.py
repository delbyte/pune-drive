"""Small modelling kit shared by the vehicle and street-furniture scripts."""
import bpy,sys,math,bmesh,numpy as np,mathutils as mu
OUT,LOD=sys.argv[1],sys.argv[2];HI=LOD=='hi';PV=sys.argv[3] if len(sys.argv)>3 else None
bpy.ops.wm.read_factory_settings(use_empty=True)
from scipy.interpolate import PchipInterpolator as PC
def mat(n,c,r=.5,m=0,em=0,coat=0):
  x=bpy.data.materials.get(n)
  if x:return x
  x=bpy.data.materials.new(n);x.use_nodes=True;b=x.node_tree.nodes['Principled BSDF'];b.inputs['Base Color'].default_value=(*c,1);b.inputs['Roughness'].default_value=r;b.inputs['Metallic'].default_value=m;b.inputs['Coat Weight'].default_value=coat
  if em:b.inputs['Emission Color'].default_value=(*c,1);b.inputs['Emission Strength'].default_value=em
  return x
P=mat('paint',(.36,.012,.016),.24,.25,coat=1 if PV else 0);BL=mat('blackp',(.018,.018,.019),.55);GR=mat('greyp',(.09,.09,.095),.6);SE=mat('seat',(.014,.013,.013),.7);CH=mat('chrome',(.62,.62,.63),.16,1);AL=mat('alloy',(.36,.37,.38),.38,.9);TY=mat('tyre',(.016,.016,.016),.92)
LG=mat('lamp',(.8,.83,.86),.06,em=.35);TL=mat('tail',(.42,.006,.008),.14,em=.25);IN=mat('ind',(.75,.2,.01),.15);MI=mat('mirror',(.75,.78,.8),.03,1);PL=mat('platew',(.82,.82,.8),.45);TX=mat('ink',(.01,.01,.01),.5);DIAL=mat('dial',(.03,.035,.04),.12)
grp={}
def add(bm,name,m,g,smooth=True,mirror=False):
  bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-5);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);me=bpy.data.meshes.new(name);bm.to_mesh(me);bm.free();me.materials.append(m)
  me.polygons.foreach_set('use_smooth',[smooth]*len(me.polygons));o=bpy.data.objects.new(name,me);bpy.context.collection.objects.link(o);grp.setdefault(g,[]).append(o);return o
def loft(name,st,m,g,n=None,rows=None,p=2.6,x=0,caps=True):
  """st rows: (y, half-width, z-bottom, z-top[, exponent]); stations are spline-interpolated, so few numbers give clean surfaces"""
  n=n or(28 if HI else 12);rows=rows or(26 if HI else 8);a=np.array([list(s)+[p]*(5-len(s)) for s in st],float);t=np.linspace(0,1,len(a));tt=np.linspace(0,1,rows);d=PC(t,a)(tt);bm=bmesh.new();R=[]
  for y,w,z0,z1,e in d:
    c=(z0+z1)/2;h=(z1-z0)/2;R.append([bm.verts.new((x+math.copysign(abs(math.cos(q))**(2/e),math.cos(q))*w,y,c+math.copysign(abs(math.sin(q))**(2/e),math.sin(q))*h)) for q in np.linspace(0,2*math.pi,n,endpoint=False)])
  for u,v in zip(R,R[1:]):
    for k in range(n):bm.faces.new((u[k],u[(k+1)%n],v[(k+1)%n],v[k]))
  if caps:bm.faces.new(R[0]);bm.faces.new(R[-1])
  return add(bm,name,m,g)
def sheet(name,f,nu,nv,m,g,th=.012):
  bm=bmesh.new();V=[[bm.verts.new(f(i/nu,j/nv)) for i in range(nu+1)] for j in range(nv+1)]
  for j in range(nv):
    for i in range(nu):bm.faces.new((V[j][i],V[j][i+1],V[j+1][i+1],V[j+1][i]))
  o=add(bm,name,m,g);s=o.modifiers.new('s','SOLIDIFY');s.thickness=th;s.offset=0;return o
def tube(name,pts,r,m,g,seg=None,k=None):
  c=bpy.data.curves.new(name,'CURVE');c.dimensions='3D';c.bevel_depth=r;c.bevel_resolution=(3 if HI else 0);c.resolution_u=(6 if HI else 2);c.use_fill_caps=True;s=c.splines.new('BEZIER');s.bezier_points.add(len(pts)-1)
  for b,q in zip(s.bezier_points,pts):b.co=q;b.handle_left_type=b.handle_right_type='AUTO'
  o=bpy.data.objects.new(name,c);bpy.context.collection.objects.link(o);c.materials.append(m);grp.setdefault(g,[]).append(o);return o
def lathe(name,prof,cen,m,g,n=None,axis='X'):
  n=n or(48 if HI else 16);bm=bmesh.new();R=[[bm.verts.new((cen[0]+x,cen[1]+math.cos(q)*r,cen[2]+math.sin(q)*r) if axis=='X' else (cen[0]+math.cos(q)*r,cen[1]+x,cen[2]+math.sin(q)*r)) for x,r in prof] for q in np.linspace(0,2*math.pi,n,endpoint=False)]
  for i in range(n):
    for k in range(len(prof)-1):bm.faces.new((R[i][k],R[i][k+1],R[(i+1)%n][k+1],R[(i+1)%n][k]))
  return add(bm,name,m,g)
def box(name,c,s,m,g,rot=(0,0,0),bev=.006):
  bm=bmesh.new();bmesh.ops.create_cube(bm,size=1);bmesh.ops.scale(bm,vec=s,verts=bm.verts)
  if bev and HI:bmesh.ops.bevel(bm,geom=bm.edges[:]+bm.verts[:],offset=bev,segments=2,profile=.6,affect='EDGES')
  bmesh.ops.rotate(bm,matrix=mu.Euler(rot).to_matrix(),verts=bm.verts);bmesh.ops.translate(bm,vec=c,verts=bm.verts);return add(bm,name,m,g)
