"""Convert Rocketbox avatars (MIT) to small GLBs and model an auto-rickshaw + scooter in Blender."""
import bpy,sys,math,glob,mathutils as mu,bmesh
R,OUT,WHAT=sys.argv[1],sys.argv[2],sys.argv[3].split(',');AN=R+'/Animations/';AV=R+'/Avatars/Adults/'
def reset():bpy.ops.wm.read_factory_settings(use_empty=True);bpy.context.scene.render.fps=30
def imp(f):
  b=set(bpy.data.objects);ba=set(bpy.data.actions);bpy.ops.import_scene.fbx(filepath=f);n=[o for o in bpy.data.objects if o not in b]
  return next(o for o in n if o.type=='ARMATURE'),[o for o in n if o.type=='MESH'],[a for a in bpy.data.actions if a not in ba],n
def img(p,s):
  i=bpy.data.images.load(p,check_existing=True)
  if i.size[0]>s:i.scale(s,s)
  i.pack();return i
def skin(name,me,res):
  d=f'{AV}{name}/Textures/'
  for m in me.data.materials:
    k=m.name.split('.')[0];m.use_nodes=True;t=m.node_tree;t.nodes.clear();o=t.nodes.new('ShaderNodeOutputMaterial');b=t.nodes.new('ShaderNodeBsdfPrincipled');t.links.new(b.outputs[0],o.inputs[0]);b.inputs['Roughness'].default_value=.75;b.inputs['Metallic'].default_value=0
    c=t.nodes.new('ShaderNodeTexImage');c.image=img(d+k+'_color.tga',res if 'opacity' not in k else 256);t.links.new(c.outputs[0],b.inputs['Base Color'])
    if 'opacity' in k:t.links.new(c.outputs[1],b.inputs['Alpha'])
    elif res>600:
      n=t.nodes.new('ShaderNodeTexImage');n.image=img(d+k+'_normal.tga',res);n.image.colorspace_settings.name='Non-Color';nm=t.nodes.new('ShaderNodeNormalMap');t.links.new(n.outputs[0],nm.inputs[1]);t.links.new(nm.outputs[0],b.inputs['Normal'])
def purge(objs):
  for o in objs:bpy.data.objects.remove(o,do_unlink=True)
def retarget(arm,f,name,step):
  a2,_,acts,new=imp(AN+f);act=max((a for a in acts if a.name.startswith('Bip01') and 'Footsteps' not in a.name),key=lambda a:a.frame_range[1]);f0,f1=map(int,act.frame_range);sc=bpy.context.scene
  act_=bpy.data.actions.new(name);arm.animation_data_create();arm.animation_data.action=act_;pb=[b for b in arm.pose.bones if b.name in a2.pose.bones and 'Nub' not in b.name];order=sorted(pb,key=lambda b:len(b.parent_recursive))
  fr=list(range(f0,f1+1,step));fr=fr if fr[-1]==f1 else fr+[f1]
  for k in fr:
    sc.frame_set(k);dg=bpy.context.evaluated_depsgraph_get();src=a2.evaluated_get(dg);P={}
    for b in order:
      s=src.pose.bones[b.name].matrix;rot=s.to_quaternion().to_matrix().to_4x4();par=b.parent;rest=b.bone.matrix_local
      if par:
        pm=P.get(par.name,par.bone.matrix_local);loc=(pm@par.bone.matrix_local.inverted()@rest).to_translation() if par.name in P else rest.to_translation()
        if 'Pelvis' in b.name:loc=s.to_translation()
      else:pm=None;loc=s.to_translation()
      M=mu.Matrix.Translation(loc)@rot;P[b.name]=M
      loc_m=(rest.inverted()@M) if not par else ((pm@par.bone.matrix_local.inverted()@rest).inverted()@M)
      b.rotation_mode='QUATERNION';b.matrix_basis=loc_m
      b.keyframe_insert('rotation_quaternion',frame=(k-f0))
      if not par or 'Pelvis' in b.name:b.keyframe_insert('location',frame=(k-f0))
  purge(new);act_.use_fake_user=True;return act_
def export(p,anim=True):bpy.ops.export_scene.gltf(filepath=p,export_format='GLB',export_animations=anim,export_animation_mode='ACTIONS',export_image_format='WEBP',export_image_quality=82,export_yup=True,export_force_sampling=False,export_optimize_animation_size=True,export_apply=not anim,export_extras=False,**({} if anim else dict(export_vertex_color='ACTIVE',export_all_vertex_colors=False)))
WX='all_animations_max_motextr_xy/';ST='all_animations_max_motextr_static/'
def avatar(name,out,res,anims):
  reset();arm,ms,acts,new=imp(f'{AV}{name}/Export/{name}.fbx')
  for a in list(bpy.data.actions):bpy.data.actions.remove(a)
  for m in ms:skin(name,m,res)
  for f,n,s in anims:retarget(arm,f,n,s)
  for o in list(bpy.data.objects):
    if o.type=='EMPTY':bpy.data.objects.remove(o,do_unlink=True)
  for a in list(bpy.data.actions):
    if a.name not in [n for _,n,_ in anims]:bpy.data.actions.remove(a)
  export(OUT+'/'+out)
def mat(n,c,r=.5,m=0,cc=0,a=1,em=0):
  x=bpy.data.materials.get(n)
  if x:return x
  x=bpy.data.materials.new(n);x.use_nodes=True;b=x.node_tree.nodes['Principled BSDF'];b.inputs['Base Color'].default_value=(*c,1);b.inputs['Roughness'].default_value=r;b.inputs['Metallic'].default_value=m;b.inputs['Alpha'].default_value=a
  if em:b.inputs['Emission Color'].default_value=(*c,1);b.inputs['Emission Strength'].default_value=em
  return x
def loft(name,st,m,n=20,p=3.2,cap=True):  # st: (y,halfwidth,zbottom,ztop[,xoffset]) superellipse sections
  bm=bmesh.new();rings=[]
  for y,w,z0,z1 in st:
    r=[];c=(z0+z1)/2;h=(z1-z0)/2
    for k in range(n):a=2*math.pi*k/n;ca,sa=math.cos(a),math.sin(a);r.append(bm.verts.new((math.copysign(abs(ca)**(2/p),ca)*w,y,c+math.copysign(abs(sa)**(2/p),sa)*h)))
    rings.append(r)
  for a,b in zip(rings,rings[1:]):
    for k in range(n):bm.faces.new((a[k],a[(k+1)%n],b[(k+1)%n],b[k]))
  if cap:bm.faces.new(rings[0]);bm.faces.new(rings[-1])
  bmesh.ops.recalc_face_normals(bm,faces=bm.faces);me=bpy.data.meshes.new(name);bm.to_mesh(me);me.polygons.foreach_set('use_smooth',[True]*len(me.polygons));me.materials.append(m);o=bpy.data.objects.new(name,me);bpy.context.collection.objects.link(o);return o
def cyl(r,l,loc,m,ax='X',n=20,r2=None):
  bpy.ops.mesh.primitive_cone_add(vertices=n,radius1=r,radius2=r if r2 is None else r2,depth=l,location=loc,rotation={'X':(0,math.pi/2,0),'Y':(math.pi/2,0,0),'Z':(0,0,0)}[ax] if isinstance(ax,str) else ax);o=bpy.context.object;o.data.materials.append(m);o.data.polygons.foreach_set('use_smooth',[len(p.vertices)<5 for p in o.data.polygons]);return o
def box(c,s,m,rot=(0,0,0),bev=.015):
  bpy.ops.mesh.primitive_cube_add(size=1,location=c,rotation=rot);o=bpy.context.object;o.scale=s;bpy.ops.object.transform_apply(location=False,rotation=False);o.data.materials.append(m)
  if bev:q=o.modifiers.new('b','BEVEL');q.width=bev;q.segments=2
  return o
def rod(a,b,r,m):
  a,b=mu.Vector(a),mu.Vector(b);d=b-a;return cyl(r,d.length,(a+b)/2,m,d.to_track_quat('Z','Y').to_euler(),8)
def wheel(x,y,r,w,n):
  T=mat('tyre',(.012,.012,.012),.9);H=mat('chrome',(.55,.55,.56),.3,.9)
  return [cyl(r,w,(x,y,r),T,n=24),cyl(r*.6,w*1.05,(x,y,r),H,n=16),cyl(r*.2,w*1.3,(x,y,r),mat('blackp',(.02,.02,.02),.5),n=10)]
def person(name,y,z,arm_fwd,x=0,legs=0):
  arm,ms,acts,new=imp(f'{AV}{name}/Export/{name}.fbx');me=ms[0];skin(name,me,256);a=retarget(arm,ST+SIT,'sit'+name,400);bpy.context.scene.frame_set(0)
  for s,sg in(('L',1),('R',-1)):
    for bn,ang in((f'Bip01 {s} UpperArm',arm_fwd),(f'Bip01 {s} Forearm',.35)):
      b=arm.pose.bones[bn];bpy.context.view_layer.update();M=b.matrix.copy();d=(M.to_3x3()@mu.Vector((1,0,0)));hd=M.to_translation()
      wm=arm.matrix_world;tgt=mu.Vector((sg*.0+(-.05*sg if 'Fore' in bn else .05*sg),-1,-.55 if 'Upper' in bn else -.05));tl=(wm.inverted().to_3x3()@tgt).normalized();cur=(b.children[0].matrix.to_translation()-hd).normalized() if b.children else d
      q=cur.rotation_difference(tl).to_matrix().to_4x4();b.matrix=mu.Matrix.Translation(hd)@q@mu.Matrix.Translation(-hd)@M
  arm.animation_data_clear();bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();m2=bpy.data.meshes.new_from_object(me.evaluated_get(dg));m2.transform(me.matrix_world);m2.uv_layers[0].name='UVMap';o=bpy.data.objects.new('rider',m2);bpy.context.collection.objects.link(o)
  zs=[v.co.z for v in m2.vertices];pel=(arm.matrix_world@arm.pose.bones['Bip01 Pelvis'].matrix).to_translation();purge(new)
  o.location=(x-pel.x,y-pel.y,z-pel.z);d=o.modifiers.new('d','DECIMATE');d.ratio=.45;return o
def finish(p):
  bpy.ops.object.select_all(action='SELECT');obs=[o for o in bpy.context.scene.objects if o.type=='MESH'];bpy.context.view_layer.objects.active=obs[0];bpy.ops.object.convert(target='MESH');bpy.ops.object.join();o=bpy.context.object;bpy.ops.object.transform_apply();o.name=p[:-4];export(OUT+'/'+p,False);print(p,len(o.data.vertices),'verts',tuple(round(v,2) for v in o.dimensions))
SIT=[f for f in glob.glob(AN+ST+'m_sit_chair*')][0].split('/')[-1]
def rickshaw():   # front faces -Y (glTF +Z)
  reset();K=mat('paintblk',(.012,.014,.013),.28);Y=mat('canvas',(.78,.5,.03),.62);BL=mat('blackp',(.02,.02,.02),.5);S=mat('seat',(.05,.035,.03),.6);GL=mat('glassv',(.05,.07,.08),.05,.0);CH=mat('chrome',(.55,.55,.56),.3,.9);YP=mat('paintyel',(.75,.47,.02),.3)
  loft('nose',[(-1.27,.12,.5,.72),(-1.2,.24,.42,.86),(-1.02,.37,.36,1.0),(-.82,.52,.32,1.08),(-.72,.6,.3,1.08)],K)
  loft('floor',[(-.8,.58,.27,.36),(.35,.64,.27,.38)],K,p=8)
  loft('tail',[(.12,.63,.27,.66),(.2,.655,.27,.9),(.9,.655,.3,.96),(1.22,.63,.36,.95),(1.33,.56,.45,.85)],K,p=5)
  loft('band',[(.2,.66,.86,.93),(1.0,.66,.86,.93),(1.24,.635,.86,.93)],YP,p=8)
  loft('roof',[(-.72,.5,1.56,1.62),(-.6,.6,1.55,1.68),(0,.655,1.55,1.74),(.8,.655,1.55,1.74),(1.15,.62,1.5,1.7),(1.27,.55,1.45,1.6)],Y,p=4)
  loft('hood',[(.62,.65,.93,1.6),(1.12,.64,.93,1.6),(1.26,.57,.93,1.52)],Y,p=7)
  box((0,1.262,1.28),(.6,.02,.24),GL,(-.1,0,0),0)
  box((0,-.79,1.32),(1.02,.02,.5),GL,(-.17,0,0),0)
  for s in(-1,1):
    rod((s*.56,-.84,1.05),(s*.53,-.7,1.6),.022,K);rod((s*.63,.2,.9),(s*.63,.2,1.58),.02,K);rod((s*.62,-.72,1.58),(s*.65,.7,1.58),.018,BL);rod((s*.55,-.8,1.2),(s*.74,-.86,1.24),.01,BL);box((s*.76,-.86,1.27),(.1,.03,.13),BL)
    box((s*.5,1.32,.68),(.12,.03,.1),mat('tail',(.5,.01,.01),.3,em=.15),bev=0)
    for o in wheel(s*.56,.88,.205,.11,0):pass
  for o in wheel(0,-.98,.205,.1,0):pass
  loft('mud',[(-1.24,.08,.3,.42),(-1.1,.1,.36,.47),(-.86,.1,.36,.47),(-.74,.08,.26,.4)],K);rod((0,-.98,.2),(0,-.86,.7),.03,BL)
  cyl(.085,.05,(0,-1.27,.72),CH,'Y');cyl(.075,.02,(0,-1.3,.72),mat('lamp',(.9,.88,.8),.1,em=.6),'Y')
  box((0,-.1,.62),(.62,.42,.1),S);box((0,-.1,.46),(.55,.36,.24),K);box((0,.45,.68),(1.16,.5,.12),S);box((0,.72,1.0),(1.16,.12,.55),S,(-.12,0,0))
  rod((-.33,-.62,1.12),(.33,-.62,1.12),.018,BL);box((0,-.72,1.05),(1.0,.12,.12),BL);box((0,-1.285,.5),(.3,.015,.08),mat('plate',(.8,.62,.05),.4),bev=0);box((0,1.35,.55),(.34,.015,.1),mat('plate',(.8,.62,.05),.4),bev=0)
  person('Male_Adult_15',-.08,.78,0);finish('rickshaw.glb')
def ridden(src,name,out,av,y,z,helmet):   # vehicle from props.glb + a seated rider, for traffic
  reset();bpy.ops.import_scene.gltf(filepath=src);bpy.context.view_layer.update();keep=[]
  for o in list(bpy.data.objects):
    p=o
    while p and p.name!=name:p=p.parent
    if p and o.type=='MESH':keep.append(o)
  for o in keep:M=o.matrix_world.copy();o.parent=None;o.matrix_world=M
  for o in list(bpy.data.objects):
    if o not in keep:bpy.data.objects.remove(o,do_unlink=True)
  for o in keep:
    while o.data.uv_layers:o.data.uv_layers.remove(o.data.uv_layers[0])
    o.data.uv_layers.new(name='UVMap')
  r=person(av,y,z,0);r.modifiers[0].ratio=.3
  if helmet:
    bpy.context.view_layer.update();top=max((r.matrix_world@v.co for v in r.data.vertices),key=lambda c:c.z);bpy.ops.mesh.primitive_uv_sphere_add(segments=12,ring_count=8,radius=1,location=(top.x,top.y+.0,top.z-.10));h=bpy.context.object;h.scale=(.128,.152,.145);h.data.materials.append(mat('helmet',(.03,.03,.035),.2));h.data.polygons.foreach_set('use_smooth',[True]*len(h.data.polygons))
  for o in bpy.data.objects:
    if o.type=='MESH' and not o.data.color_attributes:
      a=o.data.color_attributes.new('Color','BYTE_COLOR','CORNER');a.data.foreach_set('color',[1.]*4*len(a.data))
  n=[o.data.color_attributes[0].name for o in keep][:1]
  for o in bpy.data.objects:
    if o.type=='MESH':o.data.color_attributes[0].name=n[0];o.data.color_attributes.active_color=o.data.color_attributes[0]
  finish(out)
def hatch():
  reset();P=mat('paint',(.8,.8,.8),.22,.15);BL=mat('blackp',(.02,.02,.02),.5);GL=mat('glassv',(.018,.024,.028),.04);CH=mat('chrome',(.55,.55,.56),.3,.9);TL=mat('tail',(.42,.01,.01),.2,em=.15);LP=mat('lamp',(.85,.87,.9),.08,em=.3)
  loft('body',[(-1.93,.5,.34,.6),(-1.88,.7,.25,.72),(-1.7,.81,.2,.82),(-1.25,.86,.19,.93),(-.8,.87,.19,.985),(0,.875,.19,1.0),(.9,.875,.19,1.015),(1.5,.86,.21,1.02),(1.78,.81,.26,.99),(1.9,.7,.36,.86)],P,28,4.2)
  loft('glass',[(-.86,.7,.9,.98),(-.5,.7,.9,1.2),(-.12,.675,.9,1.43),(.3,.665,.9,1.485),(1.05,.65,.9,1.475),(1.5,.63,.9,1.33),(1.8,.62,.9,1.03)],GL,28,4.5)
  loft('roof',[(-.2,.53,1.39,1.43),(-.08,.585,1.42,1.478),(.35,.6,1.45,1.53),(1.05,.585,1.44,1.52),(1.45,.55,1.33,1.42),(1.6,.5,1.3,1.33)],P,24,4)
  for s in(-1,1):
    rod((s*.725,-.84,.96),(s*.585,-.13,1.45),.03,P);rod((s*.725,.32,.97),(s*.62,.36,1.47),.035,BL);rod((s*.725,1.12,.98),(s*.6,1.12,1.47),.05,P);rod((s*.7,1.72,1.0),(s*.56,1.4,1.4),.055,P)
    box((s*.6,-1.8,.7),(.3,.16,.13),LP,(0,0,s*-.45),.04);box((s*.73,1.8,.84),(.17,.14,.26),TL,(0,0,s*.35),.04);loft('mir',[(-.66,.09,.98,1.1),(-.6,.1,.96,1.12),(-.55,.07,.98,1.1)],P).location.x=s*.92
    box((s*.88,.1,.8),(.012,.16,.025),BL,bev=0);box((s*.875,-.35,.6),(.006,.008,.72),BL,bev=0);box((s*.88,.33,.6),(.006,.008,.72),BL,bev=0);box((s*.872,-.05,.23),(.03,2.1,.09),BL)
    for y in(-1.2,1.2):
      cyl(.345,.06,(s*.845,y,.33),BL,n=28)
      for o in wheel(s*.79,y,.29,.18,0):pass
      for k in range(5):a=k*1.2566;box((s*.885,y+math.cos(a)*.1,.29+math.sin(a)*.1),(.012,.17,.035),BL,(a,0,0),0)
  box((0,-1.905,.44),(1.05,.06,.2),BL);box((0,-1.92,.62),(.8,.04,.05),BL);box((0,-1.945,.45),(.42,.012,.1),mat('platew',(.8,.8,.78),.4),bev=0);box((0,1.9,.6),(.42,.02,.1),mat('platew',(.8,.8,.78),.4),bev=0);box((0,1.86,.36),(1.3,.1,.16),BL);finish('hatch.glb')
def bus():
  reset();R_=mat('busred',(.42,.02,.018),.35);W=mat('busw',(.75,.74,.7),.4);GL=mat('glassv',(.018,.024,.028),.04);BL=mat('blackp',(.02,.02,.02),.5);L=5.4
  loft('low',[(-L-.02,1.1,.4,1.25),(-L+.1,1.24,.34,1.3),(L-.1,1.24,.34,1.3),(L,1.15,.4,1.25)],R_,28,9);loft('up',[(-L,1.1,1.1,2.95),(-L+.12,1.23,1.1,3.05),(L-.12,1.23,1.1,3.05),(L,1.14,1.1,2.95)],W,28,9);box((0,-L-.01,1.85),(2.15,.05,1.25),GL,(-.03,0,0),.03);box((0,-L-.02,2.68),(1.7,.05,.26),mat('led',(.9,.35,.02),.5,em=.7),bev=0);box((0,L,2.1),(1.8,.05,.8),GL)
  for s in(-1,1):
    for k in range(7):box((s*1.232,-4.05+k*1.33,2.0),(.02,1.2,.85),GL,bev=0)
    box((s*1.238,0,1.42),(.012,10.3,.09),R_,bev=0);box((s*.85,-L-.03,.75),(.35,.05,.2),mat('lamp',(.9,.88,.8),.1,em=.5));box((s*.95,L+.01,1.0),(.2,.04,.4),mat('tail',(.5,.01,.01),.3,em=.15));rod((s*1.15,-L,2.5),(s*1.4,-L-.25,2.2),.02,BL);box((s*1.42,-L-.27,2.05),(.16,.07,.34),BL)
    for y in(-3.4,2.7):
      for o in wheel(s*1.08,y,.48,.3,0):pass
      cyl(.56,.04,(s*1.225,y,.5),BL,n=24)
  finish('bus.glb')
for w in WHAT:
  if w=='hatch':hatch()
  if w=='bus':bus()
  if w=='hero':avatar('Male_Adult_08','hero.glb',1024,[(ST+'m_idle_neutral_01.max.fbx','idle',6),(WX+'m_walk_neutral.max.fbx','walk',2),(WX+'m_run_neutral.max.fbx','run',1)])
  if w.startswith('p'):
    n,s=[('Male_Adult_10','m'),('Male_Adult_15','m'),('Female_Adult_07','f'),('Female_Adult_15','f')][int(w[1])];avatar(n,f'ped{w[1]}.glb',512,[(WX+f'{s}_walk_neutral.max.fbx','walk',2)])
  if w=='rick':rickshaw()
  if w=='scoot':ridden(OUT+'/../props.glb','scoot','scooter.glb','Male_Adult_10',.27,.885,False)
  if w=='moto':ridden(OUT+'/../props.glb','moto','moto.glb','Male_Adult_15',.30,.90,True)
