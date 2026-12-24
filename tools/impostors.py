"""Photoscanned Poly Haven trees (CC0, millions of tris) -> albedo + normal cut-outs rendered in Cycles."""
import bpy,sys,math,mathutils as mu
src,out,view=sys.argv[1],sys.argv[2],float(sys.argv[3]);R=1024
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=src);sc=bpy.context.scene;ms=[o for o in bpy.data.objects if o.type=='MESH']
P=[o.matrix_world@mu.Vector(c) for o in ms for c in o.bound_box];z1=max(p.z for p in P);z0=min(p.z for p in P);cx=(max(p.x for p in P)+min(p.x for p in P))/2;cy=(max(p.y for p in P)+min(p.y for p in P))/2;w=max(math.hypot(p.x-cx,p.y-cy) for p in P)*.86;e=max((z1-z0)/2,w)
sc.render.engine='CYCLES';sc.cycles.samples=40;sc.cycles.use_denoising=False;sc.cycles.transparent_max_bounces=24;sc.cycles.max_bounces=6;sc.render.threads_mode='FIXED';sc.render.threads=2;sc.render.film_transparent=True;sc.render.resolution_x=sc.render.resolution_y=R
wd=bpy.data.worlds.new('w');sc.world=wd;wd.use_nodes=True;wd.node_tree.nodes['Background'].inputs[0].default_value=(1,1,1,1)
c=bpy.data.cameras.new('c');c.type='ORTHO';c.ortho_scale=2*e;c.clip_end=500;co=bpy.data.objects.new('c',c);co.location=(cx+math.sin(view)*100,cy-math.cos(view)*100,z0+e);co.rotation_euler=(math.pi/2,0,view);sc.collection.objects.link(co);sc.camera=co
sc.view_settings.view_transform='Standard';sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGBA';sc.render.filepath=out+'_col.png';bpy.ops.render.render(write_still=True)
# normals: bend toward a canopy sphere so the billboard shades like a volume
for m in bpy.data.materials:
  if not m.use_nodes:continue
  t=m.node_tree;n=t.nodes;o=next((x for x in n if x.type=='OUTPUT_MATERIAL'),None);b=next((x for x in n if x.type=='BSDF_PRINCIPLED'),None)
  if not o or not b:continue
  a=b.inputs['Alpha'].links[0].from_socket if b.inputs['Alpha'].links else None;g=n.new('ShaderNodeNewGeometry');s=n.new('ShaderNodeVectorMath');s.operation='SUBTRACT';s.inputs[1].default_value=(cx,cy,z0+(z1-z0)*.55);t.links.new(g.outputs['Position'],s.inputs[0]);k=n.new('ShaderNodeVectorMath');k.operation='MULTIPLY';k.inputs[1].default_value=(1/w,1/w,2/(z1-z0));t.links.new(s.outputs[0],k.inputs[0])
  ad=n.new('ShaderNodeVectorMath');ad.operation='MULTIPLY_ADD';ad.inputs[1].default_value=(.55,)*3;t.links.new(g.outputs['Normal'],ad.inputs[0]);t.links.new(k.outputs[0],ad.inputs[2]);nn=n.new('ShaderNodeVectorMath');nn.operation='NORMALIZE';t.links.new(ad.outputs[0],nn.inputs[0]);tr=n.new('ShaderNodeVectorTransform');tr.vector_type='NORMAL';tr.convert_from='WORLD';tr.convert_to='CAMERA';t.links.new(nn.outputs[0],tr.inputs[0])
  mm=n.new('ShaderNodeVectorMath');mm.operation='MULTIPLY_ADD';mm.inputs[1].default_value=(.5,.5,-.5);mm.inputs[2].default_value=(.5,.5,.5);t.links.new(tr.outputs[0],mm.inputs[0]);em=n.new('ShaderNodeEmission');t.links.new(mm.outputs[0],em.inputs[0]);L=em.outputs[0]
  if a:tp=n.new('ShaderNodeBsdfTransparent');mx=n.new('ShaderNodeMixShader');t.links.new(a,mx.inputs[0]);t.links.new(tp.outputs[0],mx.inputs[1]);t.links.new(L,mx.inputs[2]);L=mx.outputs[0]
  t.links.new(L,o.inputs[0])
sc.view_settings.view_transform='Raw';sc.cycles.samples=12;sc.render.filepath=out+'_nrm.png';bpy.ops.render.render(write_still=True);print('OK',src.split('/')[-1],'h',round(z1-z0,2),'e2/h',round(2*e/(z1-z0),3))
