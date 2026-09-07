"""Reopen exported files and check mesh counts, packed images and leaf heights."""
import bpy,json,hashlib
from pathlib import Path
from mathutils import Vector
import numpy as np
r=Path(__file__).resolve().parents[1];expected=json.loads((r/'model/build_report.json').read_text());results=[]
for suffix in ['blend','fbx']:
 p=r/'model'/('westlake_yungu.'+suffix)
 bpy.ops.wm.read_factory_settings(use_empty=True)
 if suffix=='blend':bpy.ops.wm.open_mainfile(filepath=str(p))
 else:bpy.ops.import_scene.fbx(filepath=str(p),use_anim=False)
 meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
 triangles=sum(sum(len(f.vertices)-2 for f in o.data.polygons) for o in meshes)
 count=expected['campus_mesh_count'] if suffix=='fbx' else expected['mesh_count']
 tris=expected['campus_triangles'] if suffix=='fbx' else expected['triangles']
 assert len(meshes)==count,(suffix,len(meshes),count)
 assert triangles==tris,(suffix,triangles,tris)
 if suffix=='fbx':assert all(o.get('layout','shared') in ('shared','campus') for o in meshes),'Event geometry leaked into default FBX'
 leaf_objects=[o for o in meshes if o.name.startswith('TREE_broadleaf_clusters')]
 max_leaf_height=max((o.matrix_world @ Vector(v)).z for o in leaf_objects for v in o.bound_box)
 assert max_leaf_height<40,(suffix,max_leaf_height,'Detached terrace leaf geometry')
 info={'foliage_max_world_height_m':max_leaf_height,'file':str(p.relative_to(r)),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'meshes':len(meshes),'triangles':triangles,'mesh_counts_match_source':True}
 if expected['version'].startswith(('0.4.','0.5.','0.6.')):
  glass=next(m for m in bpy.data.materials if m.name.startswith('public_balustrade_glass'))
  shader=next(n for n in glass.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
  info['balustrade_alpha']=shader.inputs['Alpha'].default_value
  assert abs(info['balustrade_alpha']-.22)<.01,(suffix,'opaque balcony glass')
 if suffix=='blend':
  info['campus_collection']=any(c.name.startswith('01 CAMPUS') for c in bpy.data.collections)
  info['race_collection']=any(c.name.startswith('02 CIRCUIT') for c in bpy.data.collections)
  info['drive_collection']=any(c.name.startswith('03 DRIVE') for c in bpy.data.collections)
  assert info['drive_collection']
  info['lighting_preset']=bpy.context.scene['lighting_preset']
  assert info['lighting_preset']=='daylight'
  sky=next(n for n in bpy.context.scene.world.node_tree.nodes if n.type=='TEX_ENVIRONMENT')
  assert sky.image.size[0]==4096 and sky.image.packed_file,'4K sky must be packed into BLEND'
  info['packed_sky_width']=sky.image.size[0]
  info['packed_images']=sum(bool(im.packed_file) for im in bpy.data.images)
  assert info['campus_collection'] and info['race_collection'] and info['packed_images']>20
  event=next(c for c in bpy.data.collections if c.name.startswith('02 CIRCUIT'))
  original=next(c for c in bpy.data.collections if c.name.startswith('04 CAMPUS ORIGINAL'))
  scene=bpy.context.scene
  assert scene['race_mode'] is False and all(o.hide_render for o in event.objects) and all(not o.hide_render for o in original.objects)
  scene['race_mode']=True;scene.update_tag();bpy.context.view_layer.update()
  assert all(not o.hide_render for o in event.objects) and all(o.hide_render for o in original.objects),'One-switch race replacement failed'
  scene['race_mode']=False;scene.update_tag();bpy.context.view_layer.update()
  assert all(o.hide_render for o in event.objects) and all(not o.hide_render for o in original.objects),'Campus restoration failed'
  info['race_switch_and_restoration_verified']=True
 results.append(info)
report={'input_glb_sha256':hashlib.sha256((r/'model/westlake_yungu.glb').read_bytes()).hexdigest(),'input_scene_sha256':hashlib.sha256((r/'model/scene.json').read_bytes()).hexdigest(),'pass':True,'scope':'Reopened actual BLEND and imported actual FBX; checked geometry counts, collection separation and packed images. Does not prove simulator behavior.','exports':results}
(r/'model/export_validation.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
