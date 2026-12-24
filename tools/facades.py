"""Render tileable facade modules (4 bays x 4 floors, 12.8 m) in Cycles -> albedo+tint, normal+height+gloss atlases."""
import bpy,sys,random,math,numpy as np,os
TX,OUT,ONLY=sys.argv[1],sys.argv[2],[int(a) for a in sys.argv[3].split(',')];RES=int(sys.argv[4]) if len(sys.argv)>4 else 1024
os.makedirs(OUT,exist_ok=True);B=3.2;N=4;SZ=B*N
def reset():
  bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.samples=32;sc.render.threads_mode='FIXED';sc.render.threads=2;sc.cycles.use_denoising=False;sc.cycles.max_bounces=3
  sc.render.resolution_x=sc.render.resolution_y=RES;sc.view_settings.view_transform='Raw';sc.render.film_transparent=False
  w=bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(1,1,1,1)
  c=bpy.data.cameras.new('c');c.type='ORTHO';c.ortho_scale=SZ;o=bpy.data.objects.new('c',c);o.location=(SZ/2,-30,SZ/2);o.rotation_euler=(math.pi/2,0,0);sc.collection.objects.link(o);sc.camera=o
  return sc
M={}
def mat(name,col,tex=None,scale=.4,tint=0,gloss=0,dirt=.35,streak=1.,mix=1.):
  if name in M:return M[name]
  m=bpy.data.materials.new(name);m.use_nodes=True;t=m.node_tree;n=t.nodes;n.clear();L=t.links.new
  out=n.new('ShaderNodeOutputMaterial');d=n.new('ShaderNodeBsdfDiffuse');L(d.outputs[0],out.inputs[0]);geo=n.new('ShaderNodeNewGeometry')
  rgb=n.new('ShaderNodeRGB');rgb.outputs[0].default_value=(*col,1);cur=rgb.outputs[0]
  def mul(a,b,f=1.):
    x=n.new('ShaderNodeMix');x.data_type='RGBA';x.blend_type='MULTIPLY';x.inputs[0].default_value=f;L(a,x.inputs[6]);L(b,x.inputs[7]);return x.outputs[2]
  if tex:
    mp=n.new('ShaderNodeVectorMath');mp.operation='SCALE';mp.inputs[3].default_value=scale;L(geo.outputs['Position'],mp.inputs[0])
    im=n.new('ShaderNodeTexImage');im.image=bpy.data.images.load(f'{TX}/{tex}/{tex}_Color.jpg',check_existing=True);im.projection='BOX';im.projection_blend=.1;L(mp.outputs[0],im.inputs[0])
    g=n.new('ShaderNodeGamma');g.inputs[1].default_value=1;L(im.outputs[0],g.inputs[0])
    px=np.empty(len(im.image.pixels),'f4');im.image.pixels.foreach_get(px);av=float((px.reshape(-1,4)[::97,:3].mean()))**2.2+1e-3
    sc=n.new('ShaderNodeVectorMath');sc.operation='SCALE';sc.inputs[3].default_value=1/av;L(g.outputs[0],sc.inputs[0]);cur=mul(cur,sc.outputs[0],mix)
  if dirt:
    # vertical rain streaks + soot under ledges; tiles because noise uses wrapped coordinates
    sp=n.new('ShaderNodeSeparateXYZ');L(geo.outputs['Position'],sp.inputs[0]);cb=n.new('ShaderNodeCombineXYZ')
    def trig(op,axis,amp):
      a=n.new('ShaderNodeMath');a.operation='MULTIPLY';a.inputs[1].default_value=2*math.pi/SZ;L(sp.outputs[axis],a.inputs[0]);b=n.new('ShaderNodeMath');b.operation=op;L(a.outputs[0],b.inputs[0]);c=n.new('ShaderNodeMath');c.operation='MULTIPLY';c.inputs[1].default_value=amp;L(b.outputs[0],c.inputs[0]);return c.outputs[0]
    L(trig('SINE',0,2.04),cb.inputs[0]);L(trig('COSINE',0,2.04),cb.inputs[1]);L(trig('SINE',2,.35),cb.inputs[2])
    ns=n.new('ShaderNodeTexNoise');ns.inputs['Scale'].default_value=5*streak;ns.inputs['Detail'].default_value=7;ns.inputs['Roughness'].default_value=.65;L(cb.outputs[0],ns.inputs['Vector'])
    r=n.new('ShaderNodeValToRGB');r.color_ramp.elements[0].position=.36;r.color_ramp.elements[0].color=(.36,.33,.29,1);r.color_ramp.elements[1].position=.62;r.color_ramp.elements[1].color=(1,1,1,1);L(ns.outputs[0],r.inputs[0]);cur=mul(cur,r.outputs[0],dirt)
    ao=n.new('ShaderNodeAmbientOcclusion');ao.inputs['Distance'].default_value=1.1;ao.samples=8;r2=n.new('ShaderNodeValToRGB');r2.color_ramp.elements[0].position=.3;r2.color_ramp.elements[0].color=(.5,.46,.41,1);r2.color_ramp.elements[1].position=.85;r2.color_ramp.elements[1].color=(1,1,1,1);L(ao.outputs['AO'],r2.inputs[0]);cur=mul(cur,r2.outputs[0],min(1,dirt*1.6))
  L(cur,d.inputs[0])
  for nm,v in (('tint',tint),('gloss',gloss)):
    a=n.new('ShaderNodeOutputAOV');a.aov_name=nm;a.inputs[1].default_value=v
  M[name]=m;return m
class G:
  def __init__(s):s.v=[];s.f=[];s.m=[];s.ms=[]
  def box(s,x0,x1,o0,o1,z0,z1,m):   # o = outward distance from the wall plane
    i=len(s.v);s.v+=[(x,-o,z) for x in(x0,x1) for o in(o0,o1) for z in(z0,z1)]
    s.f+=[tuple(i+k for k in q) for q in((0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(1,5,7,3),(0,2,6,4))]
    if m not in s.ms:s.ms.append(m)
    s.m+=[s.ms.index(m)]*6
  def emit(s,sc):
    me=bpy.data.meshes.new('f');me.from_pydata(s.v,[],s.f);me.polygons.foreach_set('material_index',s.m)
    for m in s.ms:me.materials.append(m)
    for i in(-1,0,1):
      for j in(-1,0,1):o=bpy.data.objects.new('f',me);o.location=(i*SZ,0,j*SZ);sc.collection.objects.link(o)
def mats():
  M.clear();return dict(
   wall=mat('wall',(.8,.8,.8),'Plaster002',.35,1,0,.42,mix=.7),wall2=mat('wall2',(.62,.6,.57),'Plaster002',.5,1,0,.5,mix=.7),trim=mat('trim',(.74,.72,.68),'Concrete034',.4,0,0,.45,mix=.6),conc=mat('conc',(.42,.4,.37),'Concrete034',.4,0,0,.6),
   glass=mat('glass',(.035,.045,.05),None,1,0,1,0),glassb=mat('glassb',(.05,.085,.11),None,1,0,1,.12),curt=mat('curt',(.42,.33,.24),None,1,0,.3,0),dark=mat('dark',(.018,.017,.016),None,1,0,.05,0),
   frame=mat('frame',(.55,.55,.54),None,1,0,.25,.2),wood=mat('wood',(.16,.075,.035),None,1,0,.12,.4),steel=mat('steel',(.32,.32,.33),None,1,0,.45,.25),black=mat('black',(.03,.03,.032),None,1,0,.2,.1),ac=mat('ac',(.68,.67,.63),None,1,0,.1,.4),
   brick=mat('brick',(.32,.14,.085),'Bricks008',.5,0,0,.45),tin=mat('tin',(.42,.45,.48),'CorrugatedSteel005',.45,.6,.3,.5),tinb=mat('tinb',(.07,.16,.3),'CorrugatedSteel005',.45,0,.3,.4),shut=mat('shut',(.33,.36,.38),None,1,0,.3,.4),acp=mat('acp',(.6,.61,.62),None,1,1,.35,.12),
   c1=mat('c1',(.24,.08,.07),None,1,0,0,.12),c2=mat('c2',(.07,.13,.26),None,1,0,0,.12),c3=mat('c3',(.42,.35,.2),None,1,0,0,.12),c4=mat('c4',(.65,.64,.6),None,1,0,0,.12),c5=mat('c5',(.09,.2,.13),None,1,0,0,.12),trimc=mat('trimc',(.72,.36,.08),None,1,0,0,.5),stone=mat('stone',(.4,.375,.335),'Concrete034',.6,0,0,.55),stonew=mat('stonew',(.36,.31,.26),'Bricks008',.8,0,0,.5),greenw=mat('greenw',(.05,.13,.09),None,1,0,.1,.4),glassg=mat('glassg',(.11,.14,.145),None,1,0,.95,.1),char=mat('char',(.12,.125,.135),'Plaster002',.5,0,.05,.3,mix=.5),wallw=mat('wallw',(.8,.79,.76),'Plaster002',.35,0,0,.32,mix=.6),plant=mat('plant',(.04,.11,.02),None,1,0,0,.5),pvc=mat('pvc',(.5,.49,.45),None,1,0,.2,.4),lit=mat('lit',(.62,.55,.42),None,1,0,.1,0),blue=mat('blue',(.06,.15,.27),None,1,0,.2,.3))
def wallwith(g,x,z,holes,m,d=.25):   # wall cell with rectangular holes [(x0,x1,z0,z1)]
  xs=sorted({0,B,*[h[0] for h in holes],*[h[1] for h in holes]});zs=sorted({0,B,*[h[2] for h in holes],*[h[3] for h in holes]})
  for a,b in zip(xs,xs[1:]):
    for c,e in zip(zs,zs[1:]):
      if not any(h[0]<=a and b<=h[1] and h[2]<=c and e<=h[3] for h in holes):g.box(x+a,x+b,-d,0,z+c,z+e,m)
def window(g,m,x0,x1,z0,z1,R,o=-.16,pan=2,grill=.0,fr='frame'):
  g.box(x0,x1,o-.05,o,z0,z1,m['glass']);F=m[fr];t=.05
  for a,b,c,e in((x0,x1,z0,z0+t),(x0,x1,z1-t,z1),(x0,x0+t,z0,z1),(x1-t,x1,z0,z1)):g.box(a,b,o,o+.05,c,e,F)
  for k in range(1,pan):x=x0+(x1-x0)*k/pan;g.box(x-.025,x+.025,o,o+.05,z0,z1,F)
  r=R.random()
  if r<.45:w=(x1-x0)*R.uniform(.2,.6);s=R.choice([0,1]);a=x0+t if s else x1-t-w;g.box(a,a+w,o-.01,o+.004,z0+t,z1-t,R.choice([m['curt'],m['c4'],m['lit']]))
  if grill:
    n=int((x1-x0)/.13)
    for k in range(n+1):x=x0+(x1-x0)*k/n;g.box(x-.009,x+.009,grill-.02,grill,z0,z1,m['black'])
    for k in range(4):z=z0+(z1-z0)*k/3;g.box(x0,x1,grill-.025,grill,z-.012,z+.012,m['black'])
    if grill>.1:g.box(x0,x1,0,grill,z0-.03,z0,m['black']);g.box(x0,x1,0,grill,z1,z1+.03,m['steel'])
def acunit(g,m,x,z):g.box(x,x+.8,.08,.4,z,z+.55,m['ac']);g.box(x+.12,x+.56,.4,.405,z+.06,z+.5,m['dark']);[g.box(x+.12,x+.56,.405,.41,z+.08+k*.07,z+.1+k*.07,m['ac']) for k in range(6)]
def clothes(g,m,x0,x1,z,o,R):
  x=x0+.1
  while x<x1-.35:
    w=R.uniform(.28,.6);h=R.uniform(.45,.95)
    if R.random()<.8:g.box(x,min(x+w,x1),o,o+.02,z-h,z,m[R.choice(['c1','c2','c3','c4','c5','c4'])])
    x+=w+R.uniform(.04,.2)
def balcony(g,m,x0,x1,z,R,out=.95,rail='wall',deep=1.1):
  # recess behind + projecting slab
  g.box(x0,x1,-deep-.1,-deep,z,z+B,m['wall2']);g.box(x0-.02,x0,-deep,0,z,z+B,m['wall2']);g.box(x1,x1+.02,-deep,0,z,z+B,m['wall2'])
  dx=x0+R.uniform(.25,(x1-x0)-1.6);g.box(dx,dx+1.3,-deep,-deep+.03,z,z+2.15,m['glass']);g.box(dx-.06,dx,-deep,-deep+.06,z,z+2.2,m['frame']);g.box(dx+1.3,dx+1.36,-deep,-deep+.06,z,z+2.2,m['frame']);g.box(dx+.62,dx+.68,-deep,-deep+.05,z,z+2.15,m['frame'])
  g.box(x0-.05,x1+.05,-deep,out,z-.14,z,m['trim'])
  if rail=='wall':g.box(x0-.05,x1+.05,out-.1,out,z,z+.95,m['wall']);g.box(x0-.08,x1+.08,out-.13,out+.03,z+.95,z+1.02,m['trim'])
  elif rail=='steel':
    n=int((x1-x0)/.11)
    for k in range(n+1):x=x0+(x1-x0)*k/n;g.box(x-.01,x+.01,out-.04,out-.02,z,z+1,m['black'])
    g.box(x0,x1,out-.06,out,z+1,z+1.05,m['steel'])
  else:g.box(x0,x1,out-.04,out-.02,z+.06,z+1,m['glassb']);g.box(x0,x1,out-.06,out,z+1,z+1.05,m['steel'])
  if R.random()<.5:clothes(g,m,x0+.1,x1-.1,z+R.uniform(1.9,2.3),out-.35,R)
  if R.random()<.35:
    for k in range(R.randint(1,4)):x=R.uniform(x0+.1,x1-.4);g.box(x,x+.25,out-.02,out+.16,z+1.02,z+1.2,m['c1']);g.box(x-.06,x+.32,out-.08,out+.22,z+1.2,z+1.2+R.uniform(.2,.5),m['plant'])
  if R.random()<.3: # enclosed with grill (very Pune)
    n=int((x1-x0)/.14)
    for k in range(n+1):x=x0+(x1-x0)*k/n;g.box(x-.009,x+.009,out-.05,out-.03,z+1,z+B-.14,m['black'])
    for k in range(5):zz=z+1+k*.48;g.box(x0,x1,out-.055,out-.03,zz-.012,zz+.012,m['black'])
def build(i,g,m,R):
  for f in range(N):
    z=f*B
    for b in range(N):
      x=b*B
      if i==0:  # low-rise plaster house
        if (b in(1,)):wallwith(g,x,z,[(.2,3.,0,B)],m['wall']);balcony(g,m,x+.2,x+3,z,R,.9,R.choice(['wall','steel']))
        else:
          w=R.choice([1.2,1.5,1.8]);a=(B-w)/2;wallwith(g,x,z,[(a,a+w,.95,2.25)],m['wall']);window(g,m,x+a,x+a+w,z+.95,z+2.25,R,pan=R.choice([2,3]),grill=.03 if R.random()<.6 else 0,fr=R.choice(['wood','frame']));g.box(x+a-.2,x+a+w+.2,0,.5,z+2.35,z+2.43,m['trim'])
          if R.random()<.25:acunit(g,m,x+a+.2,z+.25)
      if i==1:  # mid-rise society block
        if b in(0,3):wallwith(g,x,z,[(.15,3.05,0,B)],m['wall']);balcony(g,m,x+.15,x+3.05,z,R,1.0,'steel' if b else 'wall')
        elif b==1:
          wallwith(g,x,z,[(.6,2.6,.8,2.3)],m['wall']);window(g,m,x+.6,x+2.6,z+.8,z+2.3,R,pan=3,grill=.42 if R.random()<.55 else .03);g.box(x+.4,x+2.8,0,.55,z+2.4,z+2.48,m['trim'])
          if R.random()<.5:acunit(g,m,x+2.2,z+.12)
        else:
          wallwith(g,x,z,[(.4,1.2,1.3,2.2),(1.9,2.8,.95,2.25)],m['wall']);window(g,m,x+.4,x+1.2,z+1.3,z+2.2,R,pan=1);window(g,m,x+1.9,x+2.8,z+.95,z+2.25,R,pan=2,grill=.03);g.box(x+1.75,x+2.95,0,.45,z+2.35,z+2.42,m['trim']);g.box(x+1.45,x+1.56,.02,.13,z,z+B,m['pvc']);g.box(x+1.6,x+1.68,.02,.1,z,z+B,m['pvc'])
      if i==2:  # modern tower
        if b in(1,2):wallwith(g,x,z,[(0 if b==2 else .2,3. if b==2 else B,0,B)],m['wall']);balcony(g,m,x+(0 if b==2 else .2),x+(3. if b==2 else B),z,R,1.15,'glass')
        else:wallwith(g,x,z,[(.7,2.5,.6,2.5)],m['wall'] if b else m['wall2']);window(g,m,x+.7,x+2.5,z+.6,z+2.5,R,pan=2);g.box(x+.55,x+.7,0,.18,z,z+B,m['trim']);g.box(x+2.5,x+2.65,0,.18,z,z+B,m['trim'])
        if b==3 and R.random()<.7:acunit(g,m,x+1.2,z+.02)
      if i==3:  # glass / ACP office
        g.box(x,x+B,-.3,-.05,z,z+.9,m['acp']);g.box(x,x+B,-.3,-.1,z+.9,z+B,m['glassb'])
        for k in range(3):g.box(x+k*B/3-.03,x+k*B/3+.03,-.1,.02,z+.9,z+B,m['steel'])
        g.box(x,x+B,-.1,.0,z+.86,z+.93,m['steel']);g.box(x-.008,x+.008,-.06,-.045,z,z+.9,m['dark']);g.box(x,x+B,-.1,0,z+2.35,z+2.4,m['steel'])
        if R.random()<.4:g.box(x+.05,x+B-.05,-.101,-.095,z+R.uniform(1.8,2.6),z+B,m['c4'])
        if b==0:g.box(x-.25,x+.25,-.1,.35,z,z+B,m['acp'])
      if i==4:  # industrial shed
        g.box(x,x+B,-.2,0,z,z+B,m['tin'])
        if f==2 and b%2==0:g.box(x+.3,x+B-.3,0,.03,z+.8,z+1.9,m['glassb']);[g.box(x+.3+k*.52,x+.34+k*.52,.03,.06,z+.8,z+1.9,m['steel']) for k in range(6)]
      if i==5:  # small brick / tin dwelling
        k=(b*2+f)%4;mm=[m['brick'],m['wall'],m['blue'],m['wall']][k] if k!=2 else m['tinb'];wallwith(g,x,z,[(.35,1.25,0,2.05),(1.8,2.7,.95,1.95)],mm,.18);g.box(x+.35,x+1.25,-.16,-.1,z,z+2.05,R.choice([m['wood'],m['blue'],m['dark']]));window(g,m,x+1.8,x+2.7,z+.95,z+1.95,R,pan=2,grill=.02,fr='wood');g.box(x,x+B,0,.75,z+2.5,z+2.54,m['tin'])
      if i==6:  # ground-floor shops (one storey, repeated with variation)
        g.box(x,x+.18,-.3,.05,z,z+B,m['wall2']);g.box(x+B-.18,x+B,-.3,.05,z,z+B,m['wall2']);g.box(x,x+B,-.3,.1,z+2.75,z+B,m['wall2'])
        r=(b*3+f*5+1)%6
        if r in(0,3):
          for k in range(26):g.box(x+.18,x+B-.18,-.12,-.09+(k%2)*.03,z+k*.106,z+k*.106+.1,m['blue'] if r else m['shut'])
        else:
          g.box(x+.18,x+B-.18,-2.2,-2.1,z,z+2.75,m['lit']);g.box(x+.18,x+B-.18,-2.2,.3,z,z+.12,m['trim'])
          for s in range(5):
            zz=z+.45+s*.45;g.box(x+.2,x+B-.2,-2.1,-1.7,zz,zz+.04,m['wood']);xx=x+.25
            while xx<x+B-.4:w=R.uniform(.08,.3);g.box(xx,xx+w,-2.05,-1.72,zz+.04,zz+.04+R.uniform(.12,.36),m[R.choice(['c1','c2','c3','c4','c5','lit','c4'])]);xx+=w+.02
          if r in(1,5):g.box(x+.3,x+B-.9,-.6,-.1,z+.12,z+1.05,m['glassb']);g.box(x+.3,x+B-.9,-.65,-.05,z+1.05,z+1.1,m['steel'])
          if r==2:g.box(x+.18,x+B-.18,-.15,-.12,z+.12,z+2.75,m['glass']);[g.box(x+q,x+q+.05,-.12,-.06,z,z+2.75,m['steel']) for q in(.18,1.1,2.05,2.95)]
        if r in(1,2,4):g.box(x+.05,x+B-.05,.1,.95,z+2.62,z+2.66,m[['c2','c5','c1'][r%3]]);g.box(x+.05,x+B-.05,.93,.95,z+2.4,z+2.64,m[['c2','c5','c1'][r%3]])
      if i==7:  # old wada: timber + plaster
        wallwith(g,x,z,[(.75,2.45,.35,2.35)],m['wall']);g.box(x+.75,x+2.45,-.2,-.15,z+.35,z+2.35,m['wood']);op=R.random()<.45
        for k in range(4):
          a=x+.8+k*.41
          if op and k in(1,2):g.box(a,a+.38,-.15,-.14,z+.4,z+2.3,m['dark'])
          else:[g.box(a+.03,a+.35,-.15,-.11,z+.45+s*.12,z+.53+s*.12,m['wood']) for s in range(15)]
        for a in(.65,2.45):g.box(x+a,x+a+.1,-.1,.05,z+.25,z+2.45,m['wood'])
        g.box(x+.55,x+2.65,-.1,.08,z+2.4,z+2.55,m['wood']);n=14
        for k in range(n+1):a=x+.75+1.7*k/n;g.box(a-.012,a+.012,.2,.225,z+.3,z+1.15,m['black'])
        g.box(x+.7,x+2.5,.18,.25,z+1.12,z+1.18,m['wood']);g.box(x+.65,x+2.55,0,.27,z+.2,z+.3,m['wood']);g.box(x,x+B,0,.16,z+B-.22,z+B-.05,m['wood'])
        for k in range(8):g.box(x+k*.4+.1,x+k*.4+.2,.1,.34,z+B-.2,z+B-.08,m['wood'])
        if R.random()<.3:acunit(g,m,x+2.3,z+.1)
      if i==8:  # Peth / market blocks: shuttered windows in grill cages, stained sunshades, painted pilasters
        k=(b+f*3)%4
        if b==2:
          wallwith(g,x,z,[(.3,2.9,0,2.7)],m['wall']);balcony(g,m,x+.3,x+2.9,z,R,.8,'steel')
        else:
          w=1.5 if b else 1.9;a=(B-w)/2;wallwith(g,x,z,[(a,a+w,.75,2.3)],m['wall']);window(g,m,x+a,x+a+w,z+.75,z+2.3,R,pan=3,grill=.38 if k in(0,2) else .03,fr=R.choice(['wood','frame','wood']))
          if k==1:  # open casement leaves
            for q in(x+a,x+a+w):g.box(q-.02,q+.02,0,.42,z+.8,z+2.25,m['wood'])
          g.box(x+a-.25,x+a+w+.25,0,.6,z+2.42,z+2.5,m['conc'])
          if R.random()<.35:acunit(g,m,x+a+.3,z+.08)
        g.box(x-.16,x+.16,0,.14,z,z+B,m['trimc']);g.box(x+.24,x+.32,.0,.09,z,z+B,m['pvc'])
        g.box(x,x+B,0,.1,z+B-.3,z+B-.12,m['conc'])
      if i==9:  # Camp: colonial arcades, louvred doors, stone quoins, timber balustrades
        def arch(cx,w,z0,sp,dep,mm):
          n=36;h=w/2
          for q in range(n):
            a0=-1+2*q/n;a1=-1+2*(q+1)/n;top=min(math.sqrt(max(0,1-a0*a0)),math.sqrt(max(0,1-a1*a1)))*h;g.box(cx+a0*h,cx+a1*h,-dep,0,z0+sp+top,z+B,mm)
        w=2.0;a=(B-w)/2;g.box(x,x+a,-.3,0,z,z+B,m['wall']);g.box(x+a+w,x+B,-.3,0,z,z+B,m['wall']);arch(x+B/2,w,z,1.75,.3,m['wall'])
        for q in range(30): # raised arch ring
          t0=math.pi*q/30;t1=math.pi*(q+1)/30;r=w/2+.1;xa,xb=sorted((x+B/2+r*math.cos(t0),x+B/2+r*math.cos(t1)));zz=z+1.75+r*min(math.sin(t0),math.sin(t1));g.box(xa,xb,0,.06,zz,zz+.13,m['stone'])
        g.box(x+a,x+a+w,-.75,-.7,z,z+B,m['wall2']);g.box(x+a+.35,x+a+w-.35,-.7,-.64,z,z+2.3,m['greenw'] if f%2 else m['wood'])
        for q in range(16):g.box(x+a+.42,x+B/2-.03,-.64,-.61,z+.3+q*.12,z+.38+q*.12,m['greenw'] if f%2 else m['wood']);g.box(x+B/2+.03,x+a+w-.42,-.64,-.61,z+.3+q*.12,z+.38+q*.12,m['greenw'] if f%2 else m['wood'])
        for q in range(15):xx=x+a+w*q/14;g.box(xx-.022,xx+.022,-.12,-.07,z+.1,z+.9,m['wood'])
        g.box(x+a,x+a+w,-.14,-.03,z+.88,z+.97,m['wood']);g.box(x+a,x+a+w,-.14,-.03,z+.05,z+.12,m['wood'])
        for q in range(8):g.box(x-(.22 if q%2 else .14),x+(.22 if q%2 else .14),0,.05,z+q*.4+.02,z+q*.4+.38,m['stone'])
        g.box(x,x+B,0,.12,z+B-.32,z+B-.2,m['stone']);g.box(x,x+B,0,.22,z+B-.2,z+B-.1,m['stone'])
        for q in range(6):g.box(x+q*.53+.1,x+q*.53+.24,0,.18,z+B-.46,z+B-.32,m['stone'])
      if i==10:  # Deccan / Prabhat Road apartments: long balcony bands, stone-clad stair wall
        if b<3:
          lo,hi=(.25 if b==0 else 0),B;wallwith(g,x,z,[(lo,hi,0,2.75)],m['wall']);g.box(x+lo,x+hi,-1.45,-1.4,z,z+B,m['wall2'])
          if b==0:g.box(x+lo-.02,x+lo,-1.4,0,z,z+B,m['wall2'])
          dx=x+R.uniform(.4,1.2);g.box(dx,dx+1.7,-1.4,-1.36,z,z+2.2,m['glass']);[g.box(dx+q,dx+q+.06,-1.4,-1.33,z,z+2.2,m['wood']) for q in(0,.82,1.64)];g.box(dx,dx+1.7,-1.4,-1.33,z+2.2,z+2.26,m['wood'])
          if R.random()<.5:g.box(dx+.06,dx+.7,-1.36,-1.352,z+.05,z+2.15,m['curt'])
          g.box(x+lo,x+hi,-1.4,.95,z-.14,z,m['trim']);g.box(x+lo,x+hi,.85,.95,z-.14,z+.72,m['wall']);g.box(x+lo,x+hi,.88,.92,z+.98,z+1.03,m['steel']);[g.box(x+lo+q*.8,x+lo+q*.8+.04,.88,.92,z+.72,z+1.,m['steel']) for q in range(4)]
          if R.random()<.55:
            for q in range(R.randint(2,6)):xx=R.uniform(x+lo+.1,x+hi-.5);g.box(xx,xx+.45,.82,1.08,z+.72,z+.72+R.uniform(.2,.6),m['plant'])
          if R.random()<.16:clothes(g,m,x+lo+.2,x+hi-.2,z+2.2,.4,R)
        else:
          wallwith(g,x,z,[(.5,1.1,1.5,2.3),(1.7,2.7,.9,2.3)],m['stonew']);window(g,m,x+.5,x+1.1,z+1.5,z+2.3,R,pan=1);window(g,m,x+1.7,x+2.7,z+.9,z+2.3,R,pan=2,grill=.03,fr='wood');g.box(x+1.5,x+2.9,0,.5,z+2.4,z+2.48,m['trim']);g.box(x+.1,x+.2,.0,.1,z,z+B,m['pvc'])
      if i==11:  # Baner / Kharadi / Hinjewadi towers: white frame, charcoal recess, glass balconies, service louvres
        if b in(0,1):
          wallwith(g,x,z,[(.18 if b==0 else 0,B if b==0 else B-.18,0,B)],m['wallw']);lo,hi=(.18,B) if b==0 else (0,B-.18);g.box(x+lo,x+hi,-1.15,-1.1,z,z+B,m['char']);g.box(x+lo+.3,x+hi-.3,-1.1,-1.05,z,z+2.5,m['glass']);[g.box(x+lo+.3+q*(hi-lo-.6)/3-.03,x+lo+.3+q*(hi-lo-.6)/3+.03,-1.1,-1.02,z,z+2.5,m['black']) for q in range(4)]
          g.box(x+lo,x+hi,-1.1,1.15,z-.16,z,m['wallw']);g.box(x+lo,x+hi,1.1,1.12,z,z+1.02,m['glassg']);g.box(x+lo,x+hi,1.08,1.14,z+1.02,z+1.07,m['steel'])
        elif b==2:
          wallwith(g,x,z,[(.4,1.1,1.2,2.3),(1.6,2.9,.35,2.5)],m['char']);window(g,m,x+.4,x+1.1,z+1.2,z+2.3,R,pan=1);window(g,m,x+1.6,x+2.9,z+.35,z+2.5,R,pan=2);g.box(x,x+.14,0,.3,z,z+B,m['wallw']);g.box(x+1.45,x+3.05,0,.35,z+2.55,z+2.65,m['wallw'])
        else:
          wallwith(g,x,z,[(.3,1.4,.0,2.9),(1.9,2.8,.8,2.4)],m['wallw']);[g.box(x+.3,x+1.4,-.12,-.05,z+.1+q*.14,z+.17+q*.14,m['steel']) for q in range(20)];g.box(x+.3,x+1.4,-.4,-.35,z,z+2.9,m['dark']);window(g,m,x+1.9,x+2.8,z+.8,z+2.4,R,pan=2);g.box(x+1.75,x+2.95,0,.3,z+2.48,z+2.56,m['wallw'])
          if R.random()<.6:acunit(g,m,x+1.95,z+.12)
        g.box(x,x+B,0,.04,z-.05,z+.05,m['char'])
import OpenEXR
for i in ONLY:
  sc=reset();m=mats();vl=sc.view_layers[0];vl.use_pass_diffuse_color=vl.use_pass_normal=vl.use_pass_z=vl.use_pass_ambient_occlusion=True
  for nm in('tint','gloss'):a=vl.aovs.add();a.name=nm;a.type='VALUE'
  g=G();build(i,g,m,random.Random(7+i));g.emit(sc);s=sc.render.image_settings
  try:s.media_type='MULTI_LAYER_IMAGE'
  except Exception:pass
  s.file_format='OPEN_EXR_MULTILAYER';s.color_depth='32';sc.render.filepath=f'{OUT}/f{i}.exr';bpy.ops.render.render(write_still=True)
  C={}
  with OpenEXR.File(f'{OUT}/f{i}.exr',separate_channels=True) as f:
    for p_ in f.parts:
      nm=str(p_.header.get('name',''))
      for k,v in p_.channels.items():C[(nm+'.'+k) if nm and nm not in k else k]=v.pixels
  if not i or len(ONLY)==1:print(sorted(C),flush=True)
  P=lambda n,c:C[next(k for k in C if n.lower() in k.lower() and k.endswith('.'+c))]
  col=np.stack([P('Diffuse Color',c) for c in'RGB'],-1);ao=P('Ambient Occlusion','R');nr=np.stack([P('Normal',c) for c in'XYZ'],-1);z=30-P('Depth','Z' if any('Depth.Z' in k for k in C) else 'V')
  tint=next(v for k,v in C.items() if 'tint' in k);gl=next(v for k,v in C.items() if 'gloss' in k);dep=30-z
  o=-(dep-30);np.savez_compressed(f'{OUT}/f{i}.npz',col=col.astype('f2'),ao=ao.astype('f2'),nx=nr[...,0].astype('f2'),ny=nr[...,2].astype('f2'),h=z.astype('f2'),tint=tint.astype('f2'),gl=gl.astype('f2'))
  print(i,'ok h',z.min(),z.max(),'col',col.mean(),'ao',ao.mean(),flush=True)
