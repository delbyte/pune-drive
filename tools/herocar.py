"""Flatten Khronos CarConcept (CC-BY 4.0, Eric Chadwick / Darmstadt Graphics Group) to body + 4 wheels, ~45k tris."""
import bpy,sys,mathutils as mu
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=sys.argv[1]);SC=.92
def mat(n,c,r,m,a=1,cc=0,em=0):
  x=bpy.data.materials.new(n);x.use_nodes=True;b=x.node_tree.nodes['Principled BSDF'];b.inputs['Base Color'].default_value=(*c,1);b.inputs['Roughness'].default_value=r;b.inputs['Metallic'].default_value=m;b.inputs['Alpha'].default_value=a;b.inputs['Coat Weight'].default_value=cc;b.inputs['Coat Roughness'].default_value=.03
  if em:b.inputs['Emission Color'].default_value=(*c,1);b.inputs['Emission Strength'].default_value=em
  return x
D=dict(paint=mat('paint',(.5,.008,.012),.32,.55,1,1),dark=mat('trim',(.012,.012,.013),.35,.4,1),blk=mat('blk',(.008,.008,.008),.75,0),glass=mat('glass',(.01,.013,.015),.02,0,.62),rim=mat('rim',(.55,.56,.58),.18,1),inn=mat('inn',(.03,.028,.027),.7,0),red=mat('brake',(.45,.01,.01),.4,.2),tl=mat('taillight',(.7,.01,.01),.2,0,1,0,1.2),hl=mat('headlight',(.9,.93,1.),.1,0,1,0,1.5),seat=mat('seat',(.25,.02,.02),.6,0))
G={}
for o in [o for o in bpy.data.objects if o.type=='MESH']:
  n=o.name;q=o
  while q.parent and not q.name.startswith('Wheel') :q=q.parent
  p=o;wh=None
  while p:
    if p.name in('WheelFrontL','WheelFrontR','WheelRearL','WheelRearR'):wh=p
    p=p.parent
  if any(k in n for k in('Pedal','Gasket','Engine','Emblem','Floormats','HoodInterior','Handle0','WipersBase')) and not wh:continue
  me=o.data.copy();me.transform(o.matrix_world);mm=[]
  for m in o.data.materials:
    s=m.name.lower()
    k='glass' if 'glass' in s or 'window' in n.lower() or 'windshield' in n.lower() and 'wiper' not in n.lower() else 'paint' if 'paint 1' in s else 'dark' if 'paint 2' in s else 'rim' if 'rim2' in s else 'red' if 'brake' in s else 'blk'
    if 'aillight' in n and 'anel' not in n:k='tl'
    if 'eadlight' in n:k='hl'
    if 'Interior' in n:k='seat' if 'SeatsColor' in n else 'inn'
    mm.append(D[k])
  me.materials.clear();[me.materials.append(m) for m in mm]
  while me.uv_layers:me.uv_layers.remove(me.uv_layers[0])
  while me.color_attributes:me.color_attributes.remove(me.color_attributes[0])
  x=bpy.data.objects.new(n,me);bpy.context.scene.collection.objects.link(x);t=len(me.polygons)
  r=.12 if wh and t>3000 else .12 if 'Wiper' in n else .3 if wh else .55 if t>1500 else 1
  if r<1:d=x.modifiers.new('d','DECIMATE');d.ratio=r
  G.setdefault(wh.name if wh else 'Body',([],wh.matrix_world.translation.copy() if wh else mu.Vector()))[0].append(x)
old=[o for o in bpy.data.objects if not any(o in g[0] for g in G.values())]
for o in old:bpy.data.objects.remove(o,do_unlink=True)
for k,(l,c) in G.items():
  bpy.ops.object.select_all(action='DESELECT');[o.select_set(True) for o in l];bpy.context.view_layer.objects.active=l[0];bpy.ops.object.convert(target='MESH');bpy.ops.object.join();o=bpy.context.object;o.name=k;o.data.transform(mu.Matrix.Scale(SC,4)@mu.Matrix.Translation(-c));o.location=c*SC;print(k,len(o.data.polygons),[round(v,3) for v in o.location],[round(v,2) for v in o.dimensions])
bpy.ops.export_scene.gltf(filepath=sys.argv[2],export_format='GLB',export_yup=True,export_animations=False,export_texcoords=False)
