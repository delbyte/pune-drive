"""The player's scooter: a 110 cc Indian family scooter at real size (1.83 m long, 1.26 m wheelbase, 12"/10" wheels).
usage: scooter.py <out.glb> <hi|lo> [preview.png]     front faces -Y (glTF +Z)"""
from kit import *
import kit
OUT,LOD=sys.argv[1],sys.argv[2];HI=LOD=='hi'
RF,RR,YF,YR=.233,.217,-.66,.60
# --- wheels: rounded tyre, rim lip, five-spoke alloy
def wheel(g,y,r,rim):
  w=.046;T=[(-w*.82,rim),(-w,rim+(r-rim)*.45),(-w*.86,rim+(r-rim)*.78),(-w*.5,r-.006),(0,r),(w*.5,r-.006),(w*.86,rim+(r-rim)*.78),(w,rim+(r-rim)*.45),(w*.82,rim)];lathe('tyre',T,(0,y,r),TY,g)
  lathe('rim',[(-w*.84,rim+.004),(-w*.86,rim-.008),(-w*.45,rim-.022),(w*.45,rim-.022),(w*.86,rim-.008),(w*.84,rim+.004)],(0,y,r),AL,g);lathe('hub',[(-.05,0),(-.05,.03),(-.036,.05),(.036,.05),(.05,.03),(.05,0)],(0,y,r),AL,g,n=24 if HI else 8);lathe('drum',[(-.03,.05),(-.03,.075),(.02,.075),(.02,.05)],(0,y,r),GR,g,n=28 if HI else 10)
  for k in range(5):
    a=k*2*math.pi/5+.3
    for s in(-.16,.16) if HI else(0,):
      b=a+s;o=box('spoke',(0,0,0),(.022,rim-.045,.02),AL,g,bev=.004);o.rotation_euler=(b,0,0);o.location=(0,y+math.cos(b)*(rim+.03)/2,r+math.sin(b)*(rim+.03)/2)
wheel('wheelF',YF,RF,.152);wheel('wheelR',YR,RR,.127)
# --- front apron: shield that bulges forward and wraps back at its edges
zs=[.30,.40,.52,.66,.80,.92,.995];wd=[.135,.165,.19,.205,.205,.175,.12];yc=[-.40,-.475,-.535,-.555,-.52,-.445,-.385];sw=[.05,.09,.13,.155,.15,.11,.06];q=np.linspace(0,1,7);fw,fy,fs,fz=[PC(q,a) for a in(wd,yc,sw,zs)]
def apron(u,v,off=0,k=1):u=u*2-1;return (u*float(fw(v))*k,float(fy(v))+float(fs(v))*abs(u)**2.3+off,float(fz(v)))
sheet('apron',lambda u,v:apron(u,v),24 if HI else 8,24 if HI else 7,P,'body',.014)
sheet('inner',lambda u,v:(apron(u,v)[0]*.965,-.352+.02*math.cos((u-.5)*3)-.05*(1-v)*(1-v)-.03*v,apron(u,v)[2]-.012*v),12 if HI else 4,14 if HI else 4,GR,'body',.012)
for s in(-1,1):                                               # close the shell's sides
  sheet('side',lambda u,v:(lambda a:(a[0]*(1-.03*u),a[1]*(1-u)+u*(-.352+.02*math.cos(1.5)-.05*(1-v)**2-.03*v),a[2]-.012*v*u))(apron(1 if s>0 else 0,v)),3,16 if HI else 6,P,'body',.01)
  loft('indi',[(-.012,.004,-.012,.012),(.0,.05,-.026,.026),(.022,.046,-.022,.022)],IN,'body',16 if HI else 8,6 if HI else 3,2.4).matrix_world=mu.Matrix.Translation((s*.118,-.462,.845))@mu.Euler((-.35,0,s*.52)).to_matrix().to_4x4()
box('grille',(0,-.553,.61),(.15,.012,.05),BL,'body',(.12,0,0));tube('trim',[(-.13,-.525,.545),(0,-.556,.525),(.13,-.525,.545)],.005,CH,'body')
box('emblem',(0,-.55,.74),(.05,.01,.022),CH,'body',(-.2,0,0),.003)
# glove pocket + hook
box('pocket',(0,-.345,.70),(.25,.05,.17),BL,'body',(.0,0,0),.02);tube('hook',[(0,-.33,.86),(0,-.30,.845),(0,-.295,.87)],.006,CH,'body')
# --- floorboard
loft('floor',[(-.44,.12,.262,.31,4),(-.36,.158,.25,.315,6),(-.1,.17,.245,.312,7),(.1,.165,.25,.318,6),(.2,.12,.28,.34,5)],P,'body',rows=16 if HI else 6)
box('mat',(0,-.13,.317),(.285,.46,.012),BL,'body')
if HI:
  for k in range(9):box('rib',(0,-.31+k*.045,.325),(.26,.012,.006),GR,'body',bev=0)
loft('hump',[(-.38,.05,.3,.36),(-.1,.055,.3,.35),(.12,.075,.3,.40),(.2,.09,.3,.5)],GR,'body',rows=10 if HI else 4)
# --- rear body
loft('rear',[(.085,.105,.315,.66,4),(.13,.135,.31,.71,3.4),(.24,.168,.325,.735,3),(.42,.186,.37,.748,2.7),(.60,.178,.435,.758,2.5),(.76,.142,.53,.768,2.4),(.88,.094,.62,.775,2.4),(.935,.055,.68,.765,2.4)],P,'body',34 if HI else 14,34 if HI else 9)
for s in(-1,1):
  tube('crease',[(s*.150,.16,.60),(s*.190,.40,.62),(s*.172,.64,.655),(s*.105,.86,.70)],.006,CH if HI else P,'body')
  loft('ri',[(-.02,.014,-.016,.016),(0,.034,-.024,.024),(.02,.03,-.02,.02)],IN,'body',14 if HI else 6,5 if HI else 3).matrix_world=mu.Matrix.Translation((s*.098,.862,.675))@mu.Euler((0,0,s*-.55)).to_matrix().to_4x4()
  box('peg',(s*.19,.30,.315),(.09,.035,.02),BL,'body')
loft('tail',[(.885,.062,.655,.735),(.93,.066,.65,.74),(.957,.05,.665,.725)],TL,'body',20 if HI else 8,8 if HI else 3,3)
loft('seat',[(.02,.075,.70,.752,2.6),(.07,.118,.70,.775,3),(.22,.138,.715,.785,3.2),(.38,.145,.73,.79,3.2),(.46,.147,.735,.812,3.2),(.62,.14,.745,.838,3),(.78,.118,.755,.845,2.8),(.86,.075,.765,.83,2.6)],SE,'body',32 if HI else 12,34 if HI else 8)
tube('piping',[(-.136,.1,.735),(-.150,.38,.752),(-.140,.64,.768),(-.07,.85,.785),(.07,.85,.785),(.140,.64,.768),(.150,.38,.752),(.136,.1,.735)],.004,GR,'body') if HI else None
tube('grab',[(-.15,.60,.755),(-.158,.76,.80),(-.12,.93,.835),(0,.965,.84),(.12,.93,.835),(.158,.76,.80),(.15,.60,.755)],.0125,AL,'body')
sheet('mud',lambda u,v:((u*2-1)*.062,.60+math.sin(v*1.75-.35)*.262,RR+math.cos(v*1.75-.35)*.262-.02*abs(u*2-1)**2),6 if HI else 2,14 if HI else 5,BL,'body',.008)
box('platebk',(0,.905,.545),(.215,.012,.13),BL,'body',(-.16,0,0));box('plate',(0,.914,.545),(.2,.006,.115),PL,'body',(-.16,0,0),0);box('platear',(0,.83,.60),(.07,.17,.022),BL,'body',(-.35,0,0))
def text(s,loc,rot,size,g):
  c=bpy.data.curves.new('t','FONT');c.body=s;c.size=size;c.align_x='CENTER';c.align_y='CENTER';c.resolution_u=1;c.offset=.0012;o=bpy.data.objects.new('t',c);bpy.context.collection.objects.link(o);c.materials.append(TX);o.location=loc;o.rotation_euler=rot;grp.setdefault(g,[]).append(o)
if HI:text('MH 12',(0,.9215,.572),(math.pi/2+.16,0,math.pi),.055,'body');text('PUNE',(0,.9132,.520),(math.pi/2+.16,0,math.pi),.055,'body')
# --- engine, CVT cover, exhaust, stand, shock
loft('cvt',[(.13,.018,.19,.31),(.2,.03,.165,.335),(.36,.032,.17,.315),(.55,.034,.145,.30),(.66,.03,.15,.285),(.71,.016,.18,.26)],AL,'body',18 if HI else 8,16 if HI else 6,3,x=.105);loft('cvtb',[(.22,.012,.2,.3),(.4,.014,.2,.285),(.6,.012,.18,.265)],GR,'body',14 if HI else 6,8 if HI else 3,3,x=.136)
loft('block',[(.12,.07,.2,.36),(.3,.08,.18,.40),(.46,.07,.2,.36)],GR,'body',12,6 if HI else 3,5)
tube('pipe',[(-.05,.16,.21),(-.11,.24,.18),(-.125,.40,.2),(-.135,.50,.25)],.014,CH,'body');loft('muffler',[(.44,.02,.225,.275),(.48,.042,.205,.297),(.75,.046,.235,.335),(.88,.042,.26,.345),(.90,.02,.285,.325)],BL,'body',18 if HI else 8,12 if HI else 5,2.2,x=-.142);loft('shieldx',[(.52,.012,.235,.29),(.7,.014,.25,.31),(.8,.01,.265,.32)],CH,'body',12 if HI else 6,6 if HI else 3,3,x=-.186)
tube('shock',[(.11,.70,.27),(.1,.61,.55)],.024,GR,'body');tube('stand',[(-.11,.22,.2),(-.13,.30,.13),(-.16,.36,.11)],.009,BL,'body');tube('stand2',[(.1,.16,.2),(.17,.02,.15),(.2,.0,.15)],.007,BL,'body');tube('kick',[(.145,.3,.24),(.16,.48,.27),(.175,.54,.30)],.008,AL,'body')
if HI:
  tube('spring',[(.11+.026*math.cos(a),.69-.075*a/30,.31+.2*a/30+.026*math.sin(a)*.4) for a in np.arange(0,30,.8)],.0045,CH,'body')
# --- steering assembly (turns about a raked axis)
g='steer'
for s in(-1,1):tube('fork',[(s*.062,YF,RF),(s*.062,YF+.07,RF+.15),(s*.052,YF+.165,.55)],.015,AL,g);tube('axl',[(s*.03,YF,RF),(s*.075,YF,RF)],.012,CH,g)
RM=RF+.034
def fender(u,v):a=-1.28+v*2.42;u=u*2-1;r=RM-.026*abs(u)**2.4;w=.064*(1-.35*max(0,abs(v-.5)*2-.55)**1.2);return (u*w,YF+math.sin(a)*r*1.03,RF+math.cos(a)*r+.004)
sheet('fender',fender,12 if HI else 4,30 if HI else 9,P,g,.008);box('fend2',(0,YF+.16,.47),(.09,.06,.1),BL,g,(.45,0,0),.01)
loft('cowl',[(-.475,.05,.955,1.03,2.6),(-.455,.092,.935,1.055,2.8),(-.40,.128,.925,1.075,3),(-.33,.142,.94,1.088,3),(-.27,.125,.965,1.082,3),(-.235,.09,.985,1.06,2.6)],P,g,30 if HI else 12,20 if HI else 7)
loft('lampg',[(-.487,.052,.965,1.02,2.6),(-.474,.086,.945,1.038,2.8),(-.452,.094,.94,1.045,2.8)],LG,g,24 if HI else 10,8 if HI else 3)
box('dash',(0,-.292,1.073),(.15,.09,.022),DIAL,g,(-.22,0,0),.009)
for s in(-1,1):
  loft('arm',[(-.052,.026,-.022,.022),(-.02,.03,-.026,.026),(.09,.022,-.018,.018),(.12,.017,-.015,.015)],P,g,16 if HI else 8,8 if HI else 4).matrix_world=mu.Matrix.Translation((s*.15,-.30,1.03))@mu.Euler((0,0,s*math.pi/2+s*.2)).to_matrix().to_4x4()
  tube('bar',[(s*.12,-.30,1.03),(s*.24,-.275,1.035),(s*.335,-.245,1.035)],.011,CH,g);tube('grip',[(s*.232,-.277,1.035),(s*.29,-.26,1.036),(s*.343,-.243,1.036)],.0175,BL,g);tube('lever',[(s*.20,-.315,1.035),(s*.27,-.318,1.03),(s*.335,-.295,1.022)],.0055,AL,g);box('sw',(s*.215,-.283,1.035),(.045,.05,.045),BL,g,(0,0,s*.25),.008)
  tube('stem',[(s*.205,-.29,1.05),(s*.235,-.31,1.13),(s*.285,-.315,1.19)],.0065,BL,g)
  M=mu.Matrix.Translation((s*.315,-.312,1.235))@mu.Euler((.06,0,s*.16)).to_matrix().to_4x4()
  loft('mir',[(-.026,.02,-.018,.018,2.6),(-.012,.058,-.038,.038,3),(.012,.068,-.045,.045,3.2)],BL,g,22 if HI else 8,8 if HI else 3).matrix_world=M;loft('mirg',[(.0125,.062,-.040,.040,3.2),(.0135,.062,-.040,.040,3.2)],MI,g,22 if HI else 8,2).matrix_world=M
# --- join per moving part, bake ambient occlusion into vertex colours
piv={'body':(0,0,0),'steer':(0,-.42,.70),'wheelF':(0,YF,RF),'wheelR':(0,YR,RR)};obs={}
bpy.context.view_layer.update()
for k,l in grp.items():
  bpy.ops.object.select_all(action='DESELECT')
  for o in l:
    if o:o.select_set(True)
  bpy.context.view_layer.objects.active=[o for o in l if o][0];bpy.ops.object.convert(target='MESH');bpy.ops.object.transform_apply();bpy.ops.object.join();o=bpy.context.object;o.name=k;obs[k]=o
  o.data.transform(mu.Matrix.Translation(-mu.Vector(piv[k])));o.location=piv[k]
sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.samples=32 if HI else 16;sc.world=bpy.data.worlds.new('w');sc.world.light_settings.distance=.35
bpy.ops.mesh.primitive_plane_add(size=6);gp=bpy.context.object
for k,o in obs.items():
  a=o.data.color_attributes.new('AO','BYTE_COLOR','POINT');o.data.color_attributes.active_color=a;o.data.color_attributes.render_color_index=0;bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.context.view_layer.objects.active=o;bpy.ops.object.bake(type='AO',target='VERTEX_COLORS')
bpy.data.objects.remove(gp)
f=obs['wheelF'];f.parent=obs['steer'];f.matrix_parent_inverse=mu.Matrix();f.location=mu.Vector(piv['wheelF'])-mu.Vector(piv['steer'])
print(LOD,'tris',{k:sum(len(p.vertices)-2 for p in o.data.polygons) for k,o in obs.items()})
bpy.ops.export_scene.gltf(filepath=OUT,export_format='GLB',export_animations=False,export_yup=True,export_apply=True,export_vertex_color='ACTIVE',export_all_vertex_colors=False,export_texcoords=False)
if PV:
  sc.cycles.samples=40;sc.cycles.use_denoising=True;sc.world.use_nodes=True;t=sc.world.node_tree;e=t.nodes.new('ShaderNodeTexEnvironment');e.image=bpy.data.images.load(sys.argv[4]);t.links.new(e.outputs[0],t.nodes['Background'].inputs[0]);bpy.ops.mesh.primitive_plane_add(size=30);bpy.context.object.data.materials.append(mat('road',(.12,.115,.11),.9))
  c=bpy.data.cameras.new('c');co=bpy.data.objects.new('c',c);bpy.context.collection.objects.link(co);sc.camera=co;c.lens=60;sc.render.resolution_x=760;sc.render.resolution_y=560;sc.view_settings.view_transform='AgX'
  for i,p in enumerate([(1.0,2.6,1.9)]):
    co.location=p;co.rotation_euler=(mu.Vector((0,0,.58))-mu.Vector(p)).to_track_quat('-Z','Y').to_euler();sc.render.filepath=f'{PV}_{i}.png';bpy.ops.render.render(write_still=True)
if HI:   # open-face helmet, separate file, origin at the middle of the head
  bpy.ops.wm.read_factory_settings(use_empty=True);grp.clear();HB=mat('helmet',(.02,.021,.024),.22);VI=mat('visor',(.03,.035,.04),.05);LI=mat('liner',(.03,.03,.03),.9)
  def shell(r,cut):
    bm=bmesh.new();n,m_=40,26;V=[[None]*(n) for _ in range(m_+1)]
    for j in range(m_+1):
      t=j/m_*math.pi*.74
      for i in range(n):
        a=2*math.pi*i/n;V[j][i]=bm.verts.new((math.sin(t)*math.sin(a)*.128*r,-math.sin(t)*math.cos(a)*(.152 if abs(math.cos(a))>0 else .15)*r,math.cos(t)*.142*r+.01))
    for j in range(m_):
      for i in range(n):
        a=(i+.5)/n*2*math.pi;a=a if a<math.pi else a-2*math.pi;t=(j+.5)/m_*math.pi*.74
        if cut and abs(a)<1.12 and t>1.12:continue
        bm.faces.new((V[j][i],V[j][(i+1)%n],V[j+1][(i+1)%n],V[j+1][i]))
    return bm
  o=add(shell(1,True),'helmet',HB,'h');s=o.modifiers.new('s','SOLIDIFY');s.thickness=.014;s.offset=-1
  sheet('visor',lambda u,v:(math.sin((u-.5)*2.4)*.136,-math.cos((u-.5)*2.4)*.163+.004,.075-.125*v),20,6,VI,'h',.003)
  tube('band',[(math.sin(a)*.1385,-math.cos(a)*.1645+.004,.076) for a in np.linspace(-1.25,1.25,9)],.005,LI,'h')
  bpy.ops.object.select_all(action='SELECT');bpy.context.view_layer.objects.active=o;bpy.ops.object.convert(target='MESH');bpy.ops.object.join();bpy.ops.export_scene.gltf(filepath=OUT.replace('.glb','_helmet.glb'),export_format='GLB',export_animations=False,export_yup=True,export_texcoords=False)
