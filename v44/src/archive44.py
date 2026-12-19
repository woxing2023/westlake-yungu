import bpy,os,sys,hashlib,json
from pathlib import Path
P=Path(__file__).resolve().parents[1];os.chdir(P)
D=bpy.data;src=P.parent/'云谷校区-V37.1/Yungu_Studio.blend'
refs=json.loads(Path('work/audit/donors.json').read_text('utf8'))
names=sorted(set(k for i,t in refs.items()if i.isdigit() for k in t['mats'] if k))
bpy.ops.wm.read_factory_settings(use_empty=True)
with D.libraries.load(str(src),link=False)as(a,b):b.materials=list(names)
index={}
for i,(obj,n) in enumerate(zip(b.materials,names)):
 if obj is None:continue
 obj.name='Y44.%03d · '%i+n[:28];obj.use_fake_user=True;obj['archive_material']=n
 index[n]=obj.name
for im in D.images:
 if im.source=='FILE':
  assert im.packed_file,im.name
  im['source_sha']=hashlib.sha256(bytes(im.packed_file.data)).hexdigest()
  im['rights']='源工程内置表面，仅用于项目内复原'
D.orphans_purge(do_local_ids=True,do_linked_ids=True,do_recursive=True)
for lib in list(D.libraries):
 assert not [v for v in [*D.objects,*D.meshes,*D.materials,*D.images,*D.collections,*D.node_groups] if v.library==lib];D.libraries.remove(lib)
out=P/'assets/structure44';out.mkdir(exist_ok=True);fp=out/'field_materials.blend'
assert not fp.exists()
bpy.ops.wm.save_as_mainfile(filepath=str(fp),compress=True)
Path('master/surfaces44.json').write_text(json.dumps(dict(index=index,sha256=hashlib.sha256(fp.read_bytes()).hexdigest()),ensure_ascii=False),'utf8')
print('ARCHIVE',len(index),len(D.images))
