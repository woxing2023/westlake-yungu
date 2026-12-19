"""Load the exact native asset collections selected by the spatial registry."""
from pathlib import Path
import bpy,math,hashlib,json,numpy as np
from mathutils import Matrix,Vector
from collections import defaultdict,Counter
D=bpy.data
def read(f):return json.loads(Path(f).read_text('utf-8-sig'))
def digest(me):
 a=np.empty(len(me.vertices)*3,'f');me.vertices.foreach_get('co',a);return hashlib.sha256(a.tobytes()).hexdigest()
def fingerprint():
 return hashlib.sha256(b''.join(Path('master/'+k+'.json').read_bytes()for k in ['library43','placement43'])).hexdigest()
def install(sc,tag,ver):
 files=defaultdict(dict);P=read('master/placement43.json');L=read('master/library43.json')
 assert set(P)==set(L)
 for k,t in L.items():files[t['file']][t['collection']]=k
 sc['buildings_hash']=fingerprint()
 for f,items in files.items():
  sha=hashlib.sha256(Path(f).read_bytes()).hexdigest()
  assert all(sha==L[k]['sha256'] for k in items.values()),f
  keys=list(items)
  with D.libraries.load(str(Path(f).resolve()),link=False)as(a,b):
   assert not set(keys)-set(a.collections);b.collections=list(keys)
  for name,col in zip(keys,b.collections):
   k=items[name];t=P[k];u=t.get('owner',k)
   assert col and col['building_id']==k
   sc.collection.children.link(col);col.name='30 整栋 / '+k if t.get('whole') else '31 历史构件 / '+k
   if k=='M43-FAR':col.name='72 城市剪影 · 仅供远眺'
   col.hide_viewport=col.hide_render=False
   root=D.objects.new('落位 · '+k,None);col.objects.link(root);root.empty_display_size=.55
   root.location=t['dst'];root.rotation_euler.z=math.radians(t['deg']);root['source_id']=u
   root['geometry_master']=f;root['unresolved']=t['open'];root['basis']=t['evidence'];root['mode']=t['mode']
   for o in list(col.all_objects):
    if o==root:continue
    assert not o.parent
    o.parent=root
    tag(o,u,'原件 / '+o['archive_object'],col.name)
    o['production']=t['mode'];o['certainty']='历史网格，分项校核。未决见落位对象和迁入表'
    o['asset_file']=f
   print('APPEND',k,len(col.objects)-1,flush=True)
 # Keep identical packed textures across appended libraries as a single resource.
 imgs={}
 for i in list(D.images):
  if i.packed_file:
   h=hashlib.sha256(bytes(i.packed_file.data)).hexdigest()
   assert i.get('source_sha')==h,i.name
   key=(h,i.colorspace_settings.name)
   if key in imgs:i.user_remap(imgs[key])
   else:imgs[key]=i
 bpy.context.view_layer.update()
def check(sc,ver):
 P=read('master/placement43.json');L=read('master/library43.json')
 assert sc['buildings_hash']==fingerprint()
 rows=defaultdict(list);roots={};results={}
 for o in sc.objects:
  k=o.get('building_id')
  if not k:continue
  assert k in L and o.visible_get() and o.parent and o.parent['geometry_master']==L[k]['file'],o.name
  t=P[k];tr=Matrix.Translation(Vector(t['dst']))@Matrix.Rotation(math.radians(t['deg']),4,'Z')
  assert np.max(abs(np.array(o.parent.matrix_world)-np.array(tr)))<.0004
  me=o.data;geo=o.type=='MESH';h=digest(me)if geo else ''
  assert h==o['local_vertex_hash'],o.name
  rows[k].append([o['archive_object'],o['original_vertex_hash'],h,len(me.vertices)if geo else 0,len(me.polygons)if geo else 0,len(me.uv_layers)if geo else 0,len(o.modifiers)])
 for k,t in L.items():
  assert sorted(rows[k])==sorted([[a[0],*a[2:]]for a in t['objects']]),k
  results[k]=dict(actual=len(rows[k]),source_vertices_unchanged=sum(a[1]==a[2] for a in rows[k]),sha=t['sha256'],anchor=P[k]['dst'])
  if P[k].get('whole'):assert not any(o.type=='MESH'and o.get('source_id')==k and 'source_offset' in o and o.get('role') not in P[k].get('interfaces',[]) for o in sc.objects),k
 Path('checks/'+ver+'_native.json').write_text(json.dumps(results,ensure_ascii=False,indent=1),'utf-8')

