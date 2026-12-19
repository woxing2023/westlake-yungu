"""Assemble whole historic tree pairs at selected plant sites. Reuse canopy meshes without realization."""
from pathlib import Path
import bpy,numpy as np,hashlib,json
D=bpy.data
def prepare(cfg):
 ref=json.loads(Path('master/nursery43.json').read_text('utf8'))
 lib=Path(ref['file']).resolve()
 assert hashlib.sha256(lib.read_bytes()).hexdigest()==ref['sha256']
 ns=list(ref['objects'])
 with D.libraries.load(str(lib),link=False)as(a,b):b.objects=list(ns)
 assets={}
 for n,o in zip(ns,b.objects):
  a=ref['objects'][n];assert o and o['donor']==a['source']and len(o.data.vertices)==a['n']
  nkey=n.split()[1];z0=a['hi'][2];w=max(a['hi'][i]-a['lo'][i]for i in range(2))
  if n.endswith('冠'):assets[nkey]=dict(h=z0,w=w,leaf=o.data,source=o['donor'])
  else:assets[nkey].update(wood=o.data,stem=o['donor'])
  D.objects.remove(o,do_unlink=True)
 return assets
def mature(o,t,g,tag,layer,uid,h,d,x,y,z,yaw):
 # Retain a reference to the derived display mesh, the source tree pair stays in the editable edition.
 o['lod_mesh']=o.data.name;o.data.use_fake_user=True;o['lod_scale']=list(o.scale)
 o.data=t['leaf'];o['donor']=t['source'];o['nursery_role']='crown'
 o.scale=(d/t['w'],d/t['w']*.979,h/t['h']);o.location=(x,y,z-.012)
 stem=D.objects.new(o.name+' · 木',t['wood']);g(layer).objects.link(stem);tag(stem,uid,'苗圃 / 主干',layer)
 stem.location=o.location;stem.rotation_euler.z=yaw;stem.scale=o.scale
 stem['donor']=t['stem'];stem['nursery_role']='stem';stem['root_index']=o['tree_idx']
def unify_walls():
 # Preserve the original connected textures and bump while limiting panel-to-panel albedo jumps.
 for m in D.materials:
  if not m.node_tree or 'research_ribbed_UHPC_v7_panel_'not in m.name:continue
  shade=(.68,.655,.618,1);m.diffuse_color=shade
  nt=m.node_tree
  for bs in [q for q in nt.nodes if q.type=='BSDF_PRINCIPLED']:
   s=bs.inputs['Base Color'];n=nt.nodes.new('ShaderNodeMixRGB');n.label='实景 08f 端板明度';n.inputs[0].default_value=.83
   if s.is_linked:nt.links.new(s.links[0].from_socket,n.inputs[1])
   else:n.inputs[1].default_value=s.default_value
   n.inputs[2].default_value=shade;n.location=(bs.location.x-196,bs.location.y+236);nt.links.new(n.outputs[0],s)

