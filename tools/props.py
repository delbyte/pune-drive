"""Street furniture and parked two-wheelers. usage: props.py <out.glb>   every object keeps its own name; Y is forward (towards the road = -Y)"""
import sys;OUT_=sys.argv[1];sys.argv=[sys.argv[0],OUT_,'lo'];from kit import *
import kit
ST=mat('steel',(.30,.31,.32),.45,.6);GRN=mat('feeder',(.33,.38,.33),.6);CON=mat('conc',(.42,.40,.37),.9);LED=mat('led',(.85,.87,.9),.2);PNK=mat('tankw',(.62,.62,.6),.5);RED=mat('moto',(.012,.012,.014),.25,.2)
def done(name):
  bpy.ops.object.select_all(action='DESELECT');l=grp.pop(name)
  for o in l:o.select_set(True)
  bpy.context.view_layer.objects.active=l[0];bpy.ops.object.convert(target='MESH');bpy.ops.object.transform_apply();bpy.ops.object.join();o=bpy.context.object;o.name=name;print(name,sum(len(p.vertices)-2 for p in o.data.polygons));return o
g='lamp'   # 9 m street light, arm over the road
lathe('p',[(0,.0),(0,.11),(.9,.105),(.95,.085),(5,.07),(8.7,.05),(8.72,0)],(0,0,0),ST,g,8,'Y').rotation_euler=(math.pi/2,0,0);box('b',(0,0,.06),(.45,.45,.14),CON,g);tube('arm',[(0,0,8.4),(0,-.5,8.95),(0,-1.9,9.1)],.03,ST,g);box('h',(0,-2.15,9.1),(.24,.62,.07),ST,g,(-.06,0,0));box('l',(0,-2.18,9.058),(.18,.48,.012),LED,g,(-.06,0,0));box('jb',(0,-.12,1.3),(.18,.1,.32),GRN,g);done(g)
g='pole'   # low-tension distribution pole with cross-arm, insulators, junction box
lathe('p',[(0,.0),(0,.095),(4,.08),(4.02,.066),(7.9,.055),(7.92,0)],(0,0,0),ST,g,8,'Y').rotation_euler=(math.pi/2,0,0);box('ca',(0,-.05,7.5),(1.3,.06,.06),ST,g);box('cb',(0,-.05,6.9),(.7,.05,.05),ST,g)
for x in(-.58,-.2,.2,.58):box('i',(x,-.05,7.59),(.055,.055,.12),mat('ins',(.25,.12,.07),.3),g)
box('jb',(0,-.13,3.2),(.3,.14,.42),GRN,g);box('fb',(0,.11,5.2),(.25,.12,.3),BL,g);done(g)
g='feeder';box('a',(0,0,.75),(1.1,.45,1.1),GRN,g,bev=0);box('b',(0,0,1.33),(1.2,.56,.05),GRN,g,(.05,0,0));box('c',(0,0,.1),(1.15,.5,.2),CON,g);box('d',(0,-.23,.75),(.012,.01,1.0),BL,g);done(g)
g='tank'   # the ribbed rooftop water tank
P_=[(0,0),(0,.5)]
for k in range(4):z=.12+k*.24;P_+=[(z,.5),(z+.03,.53),(z+.09,.53),(z+.12,.5)]
P_+=[(1.12,.5),(1.28,.36),(1.33,.19),(1.42,.19),(1.42,0)];lathe('t',P_,(0,0,0),mat('tank',(.012,.012,.013),.5),g,14,'Y').rotation_euler=(math.pi/2,0,0);done(g)
g='ac';box('a',(0,0,.0),(.84,.3,.56),PNK,g,bev=0);lathe('f',[(0,0),(0,.21),(-.012,.225)],(-.13,-.152,0),BL,g,14,'Y');[box('br',(x,.05,-.31),(.03,.36,.04),ST,g) for x in(-.3,.3)];tube('pp',[(.4,.05,-.05),(.5,.14,-.2),(.5,.16,-1.3)],.018,PNK,g);done(g)
g='dish';lathe('d',[(0,0),(.012,.12),(.05,.24),(.1,.33)],(0,0,0),PNK,g,12,'Y').matrix_world=mu.Matrix.Translation((0,-.1,.75))@mu.Euler((-.75,0,0)).to_matrix().to_4x4();tube('s',[(0,0,0),(0,0,.72)],.02,ST,g);done(g)
# --- commuter motorcycle, about 100 cc
g='moto';RF=.30;YF,YR=-.66,.60
for y in(YF,YR):
  lathe('ty',[(-.035,RF-.055),(-.042,RF-.03),(0,RF),(.042,RF-.03),(.035,RF-.055)],(0,y,RF),TY,g,18);lathe('ri',[(-.03,RF-.05),(-.02,RF-.075),(.02,RF-.075),(.03,RF-.05)],(0,y,RF),CH,g,18);lathe('hb',[(-.06,0),(-.05,.06),(.05,.06),(.06,0)],(0,y,RF),AL,g,8)
  for k in range(5):box('sp',(0,y+math.cos(k*1.2566)*.13,RF+math.sin(k*1.2566)*.13),(.02,.24,.035),BL,g,(k*1.2566,0,0))
loft('tk',[(-.34,.05,.74,.86),(-.25,.13,.70,.93),(-.02,.14,.68,.93),(.12,.07,.70,.82)],RED,g,12,8,2.8);loft('seat',[(.08,.09,.75,.80),(.2,.13,.74,.83),(.5,.13,.77,.86),(.72,.09,.80,.87)],SE,g,10,7,3.2);loft('side',[(.08,.10,.5,.74),(.3,.115,.55,.76),(.6,.10,.66,.79),(.86,.05,.74,.82)],RED,g,10,7,3)
loft('eng',[(-.22,.09,.26,.62),(-.05,.13,.24,.66),(.16,.12,.26,.52)],GR,g,10,5,4);loft('hl',[(-.52,.06,.86,1.0),(-.48,.09,.83,1.03),(-.36,.08,.85,1.02)],RED,g,12,4,2.6);loft('lg',[(-.53,.05,.875,.985),(-.515,.075,.85,1.01)],LG,g,12,3,2.6);box('tl',(0,.88,.79),(.12,.04,.07),TL,g)
tube('ex',[(-.1,-.2,.35),(-.13,-.1,.24),(-.15,.3,.27)],.018,CH,g);loft('mf',[(.25,.03,.24,.31),(.4,.045,.23,.33),(.95,.045,.32,.42)],CH,g,10,4,2.2,x=-.16);tube('gb',[(-.12,.62,.86),(-.11,.88,.92),(.11,.88,.92),(.12,.62,.86)],.012,CH,g)
sheet('fm',lambda u,v:((u*2-1)*.055,YF+math.sin(-1.1+v*2.3)*(RF+.03),RF+math.cos(-1.1+v*2.3)*(RF+.03)),2,7,RED,g,.006);sheet('rm',lambda u,v:((u*2-1)*.06,YR+math.sin(-.2+v*1.7)*(RF+.05),RF+math.cos(-.2+v*1.7)*(RF+.05)),2,6,BL,g,.006);box('np',(0,.945,.60),(.2,.01,.11),PL,g,(-.2,0,0))
for s in(-1,1):tube('fk',[(s*.075,YF,RF),(s*.07,-.42,.88)],.018,CH,g);tube('bar',[(0,-.36,.98),(s*.2,-.33,1.06),(s*.34,-.22,1.04)],.012,CH,g);tube('gr',[(s*.25,-.28,1.055),(s*.35,-.215,1.04)],.018,BL,g);tube('ms',[(s*.22,-.32,1.06),(s*.29,-.33,1.18)],.006,BL,g);box('mr',(s*.31,-.33,1.21),(.12,.02,.07),BL,g);tube('sh',[(s*.11,.58,.32),(s*.11,.45,.72)],.022,CH,g)
o=done(g);o.location.x=8
# --- the scooter, simplified, for parked rows and traffic
bpy.ops.import_scene.gltf(filepath=OUT_.replace('props','sc_lo'));l=[o for o in bpy.context.selected_objects if o.type=='MESH']
bpy.ops.object.select_all(action='DESELECT');[o.select_set(True) for o in l];bpy.context.view_layer.objects.active=l[0];bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM');bpy.ops.object.transform_apply();bpy.ops.object.join();sc=bpy.context.object;sc.name='scoot'
for a in list(sc.data.color_attributes):sc.data.color_attributes.remove(a)
o.location.x=0;bpy.context.view_layer.objects.active=o;o.select_set(True);bpy.ops.object.transform_apply()
S=bpy.context.scene;S.render.engine='CYCLES';S.cycles.samples=16;S.world=bpy.data.worlds.new('w');S.world.light_settings.distance=.4;L=[x for x in bpy.data.objects if x.type=='MESH']
for x in L:x.location.x=0
for i,x in enumerate(L):x.location.x=i*12.
bpy.context.view_layer.update()
for x in L:
  a=x.data.color_attributes.new('AO','BYTE_COLOR','POINT');x.data.color_attributes.active_color=a;x.data.color_attributes.render_color_index=0
bpy.ops.object.select_all(action='SELECT');bpy.context.view_layer.objects.active=L[0];bpy.ops.object.bake(type='AO',target='VERTEX_COLORS')
for x in L:x.location.x=0
for nm,rt in(('scoot',.16),('moto',.16),('tank',.3)):   # light versions for anything more than a few steps away
  src=bpy.data.objects[nm];q=src.copy();q.data=src.data.copy();q.name=nm+'L';S.collection.objects.link(q);md=q.modifiers.new('d','DECIMATE');md.ratio=rt;bpy.ops.object.select_all(action='DESELECT');q.select_set(True);bpy.context.view_layer.objects.active=q;bpy.ops.object.modifier_apply(modifier='d');print(nm,len(src.data.polygons),len(q.data.polygons))
bpy.ops.export_scene.gltf(filepath=OUT_,export_format='GLB',export_animations=False,export_yup=True,export_vertex_color='ACTIVE',export_all_vertex_colors=False,export_texcoords=False)
