"""Inspect archived objects and actual re-opened geometry, even when the derived records happen to agree."""
from pathlib import Path
import bpy,os,numpy as np,json,sys,hashlib,time
from collections import Counter,defaultdict
from mathutils import Vector
root=Path(__file__).resolve().parents[1];os.chdir(root)
def read(f):return json.loads(Path(f).read_text("utf-8-sig"))
def save(f,obj):Path(f).write_text(json.dumps(obj,ensure_ascii=False,indent=1),'utf8')
def arr(me):
 a=np.empty(len(me.vertices)*3,'f');me.vertices.foreach_get('co',a);return a.reshape(-1,3)
def tri(me):
 me.calc_loop_triangles();a=np.empty(len(me.loop_triangles)*3,'i');me.loop_triangles.foreach_get('vertices',a);return a.reshape(-1,3)
def signature(me):
 v=arr(me);h=hashlib.sha256(v.tobytes())
 for seq,prop,dtype in [(me.loops,'vertex_index','i'),(me.polygons,'loop_start','i'),(me.polygons,'material_index','i')]:
  a=np.empty(len(seq),dtype);seq.foreach_get(prop,a);h.update(a.tobytes())
 for layer in me.uv_layers:
  a=np.empty(2*len(me.loops),'f');layer.data.foreach_get('uv',a);h.update(a.tobytes())
 return h.hexdigest()
def wall(t,z):
 t=t[(t[:,:,2].min(1)<z)&(t[:,:,2].max(1)>z)]
 a=t;b=np.roll(t,-1,axis=1);use=(a[:,:,2]-z)*(b[:,:,2]-z)<0
 use[use.sum(1)!=2]=False;a=a[use];b=b[use]
 return (a[:,:2]+(b-a)[:,:2]*((z-a[:,2])/(b[:,2]-a[:,2]))[:,None]).reshape(-1,2,2)
D=bpy.data;L=read('master/library43.json');P=read('master/placement43.json')
ver=sys.argv[-1]
def op(f):
 bpy.ops.wm.open_mainfile(filepath=str(Path(f).resolve()),load_ui=False,use_scripts=False)
 assert not D.libraries and all(im.packed_file for im in D.images if im.source=='FILE')
if ver=='libraries':
 result={};libsig={}
 for f in sorted(set(v['file']for v in L.values())):
  op(f)
  for k,t in L.items():
   if t['file']!=f:continue
   col=D.collections[t['collection']];scene=next(s for s in D.scenes if col.name in s.collection.children)
   assert scene and scene.unit_settings.system=='METRIC'
   bpy.context.window.scene=scene; bpy.context.view_layer.update()
   result[k]=[scene.name,len(col.all_objects)]
   for o in col.all_objects:
    assert o.type=='MESH' and o['building_id']==k
    libsig[o.name]=[k,signature(o.data),np.round(np.array(o.matrix_world),6).tolist(),len(o.material_slots)]
  print('verified source',f,len(D.scenes),flush=True)
 op('assets/library/Trees28.blend')
 for o in bpy.context.scene.objects:assert hashlib.sha256(arr(o.data).tobytes()).hexdigest()==read('master/nursery43.json')['objects'][o.name]['sha']
 save('checks/libraries43.json',dict(scenes=result,signatures=libsig,trees=len(bpy.context.scene.objects)))
else:
 op('model/Yungu_'+ver+'.blend')
 refs=read('checks/libraries43.json')['signatures'];objs=bpy.context.scene.objects
 eq={};cross=defaultdict(list);near=defaultdict(list);bbox={};bad=[];matches=0;flora=defaultdict(list)
 for o in objs:
  if o.type!='MESH':continue
  k=o.get('building_id');u=o.get('source_id')
  if 'tree_idx'in o:flora[u].append([o['tree_idx'],*o.location[:]])
  if not k:continue
  me=o.data;m=np.array(o.matrix_world);v=arr(me)@m[:3,:3].T+m[:3,3]
  key=o.name
  assert key in refs and refs[key][0]==k,key
  h=signature(me);matches+=int(h==refs[key][1]);assert h==refs[key][1]and len(o.material_slots)==refs[key][3],key
  loc=np.array(o.matrix_local);err=abs(loc-np.array(refs[key][2])).max()
  assert err<.0002,(o.name,err)
  eq[key]=h
  if not np.isfinite(v).all():bad.append(key)
  if k=='M43-FAR':continue
  bbox[key]=[k,v.min(0).tolist(),v.max(0).tolist()]
  if v[:,2].min()<3.5:
   t=v[tri(me)]
   for z in (1.613,3.333):
    a=wall(t,z)
    if len(a):cross[k+'_'+str(z)].append(a)
   near[k].append(v[v[:,2]<.52])
 assert not bad and set(refs)==set(eq)
 for k in list(cross):cross[k]=np.vstack(cross[k]).astype('f')
 for k,v in near.items():cross[k+'_grade']=np.vstack(v).astype('f')
 np.savez_compressed('checks/'+ver+'_sections.npz',**cross)
 sav=dict(mesh_uv_material_slots_matched=matches,local_matrices_checked=len(eq),signature=hashlib.sha256(json.dumps(eq,sort_keys=True).encode()).hexdigest(),boxes=bbox,roots=flora)
 save('checks/'+ver+'_actual.json',sav)
 print('verified mesh topology, UVs, material slots, parent matrices',matches,flush=True)


