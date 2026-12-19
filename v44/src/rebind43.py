"""In a new source copy only. Reload edits to existing building meshes and stamp a new library revision; never overwrite the donor."""
from pathlib import Path
import os,bpy,sys,hashlib,json,numpy as np
root=Path(__file__).resolve().parents[1];os.chdir(root)
def hashfile(f):return hashlib.sha256(Path(f).read_bytes()).hexdigest()
D=bpy.data
action,rev,k,filename=sys.argv[sys.argv.index('--')+1:]
assert action=='rebind'and rev.isascii() and rev.isalnum()
src=Path(filename).resolve();P=Path('master/library43.json');L=json.loads(P.read_text('utf8'))
previous=L[k]['file'];dst=Path('assets/library')/(Path(previous).stem+'_'+rev+'.blend')
assert src.is_file() and src!=Path(previous).resolve() and not dst.exists()
assert not any(Path('model').glob('Yungu_*.blend')),'edit in a clean source copy'
bpy.ops.wm.open_mainfile(filepath=str(src),load_ui=False,use_scripts=False)
assert not D.libraries
for uid,c in L.items():
 if c['file']!=previous:continue
 col=D.collections[c['collection']];assert col['building_id']==uid;entries=[]
 assert sorted(o['archive_object']for o in col.all_objects)==sorted(x[0]for x in c['objects'])
 for o in col.all_objects:
  assert o['building_id']==uid and not o.parent and o.type=='MESH'
  me=o.data;v=np.empty(len(me.vertices)*3,'f');me.vertices.foreach_get('co',v)
  assert len(v)and np.isfinite(v).all()and len(me.polygons)
  o['local_vertex_hash']=hashlib.sha256(v.tobytes()).hexdigest();o['revision']=rev
  entries.append([o['archive_object'],o.name,o['original_vertex_hash'],o['local_vertex_hash'],len(me.vertices),len(me.polygons),len(me.uv_layers),len(o.modifiers)])
 c.update(objects=entries,revision=rev,file=dst.as_posix())
bpy.ops.file.pack_all()
for im in D.images:
 if im.source=='FILE':
  assert im.packed_file;im['source_sha']=hashlib.sha256(bytes(im.packed_file.data)).hexdigest()
bpy.ops.wm.save_as_mainfile(filepath=str(dst.resolve()),compress=True)
for c in L.values():
 if c['file']==dst.as_posix():c['sha256']=hashfile(dst)
P.write_text(json.dumps(L,ensure_ascii=False,indent=1),'utf8')
print('revision',dst)

