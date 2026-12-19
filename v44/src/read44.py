"""Read world-space geometry from the actual saved file. Never use inputs as a substitute for the evaluated mesh."""
from pathlib import Path
import bpy,json,numpy as np,sys,os,time,hashlib
from collections import Counter
P=Path(__file__).resolve().parents[1];os.chdir(P)
D=bpy.data;C=bpy.context
def put(p,v):Path(p).write_text(json.dumps(v,ensure_ascii=False,default=str),'utf8')
def sha(f):return hashlib.sha256(Path(f).read_bytes()).hexdigest()
for ver in [v for v in sys.argv[sys.argv.index('--')+1:] if v!='read44']:
 folder=P.parent/'云谷校区-V43' if ver.startswith('V43')else P
 file=folder/f'model/Yungu_{ver}.blend';t=time.perf_counter()
 bpy.ops.wm.open_mainfile(filepath=str(file),load_ui=False,use_scripts=False);C.view_layer.update()
 out=Path('checks')/ver;out.mkdir(exist_ok=True)
 meshes=[];plants=[];sizes={};bytes_v=bytes_f=0;visible=Counter();uv=0;sigs={}
 opened=time.perf_counter()-t
 with open(out/'v.bin','wb')as vf,open(out/'f.bin','wb')as ff:
  for o in sorted(C.scene.objects,key=lambda a:a.name):
   if o.type!='MESH':continue
   m=o.data;id=o.get('source_id','');role=o.get('role','');layer=o.get('V42_layer','');hidden=not o.visible_get()or o.hide_render or any(c.hide_render for c in o.users_collection)
   if m.name not in sizes:sizes[m.name]=len(m.loop_triangles)
   if not hidden:visible[id]+=1
   if 'tree_idx'in o:
    plants.append([o['tree_idx'],id,list(o.matrix_world.translation),o.name,hidden,o.get('root_surface'),m.name])
   c=dict(name=o.name,id=id,role=role,layer=layer,collections=[g.name for g in o.users_collection],hidden=hidden,data=m.name,n=len(m.vertices),tri=sizes[m.name],materials=[a.name if a else None for a in m.materials],asset=o.get('archive_object'),asset_id=o.get('building_id'),rev=o.get('revision'))
   meshes.append(c)
   if layer[:2]in ['60','61','62']:continue
   v=np.empty(3*len(m.vertices),'f');m.vertices.foreach_get('co',v)
   if 'building_id' in o:
    c['signature']=hashlib.sha256(v.tobytes()).hexdigest()
   mat=np.array(o.matrix_world);v=(v.reshape(-1,3)@mat[:3,:3].T+mat[:3,3]).astype('<f')
   a=np.empty(3*len(m.loop_triangles),'i');m.loop_triangles.foreach_get('vertices',a)
   f=a.reshape(-1,3);c.update(vo=vf.tell()//12,fo=ff.tell()//12,lo=v.min(0).tolist(),hi=v.max(0).tolist());v.tofile(vf);f.tofile(ff)
 for im in D.images:
  if im.source=='FILE':assert im.packed_file,im.name
 assert not D.libraries
 put(out/'read.json',dict(file=str(file),sha=sha(file),load_s=opened,mesh=meshes,plants=plants,visible=dict(visible),tris=sum(t['tri']for t in meshes),unique=sum(sizes.values()),libraries=len(D.libraries),packed=sum(1 for im in D.images if im.packed_file),scenes=len(D.scenes),cams=sum(o.type=='CAMERA'for o in C.scene.objects)))
 print('REOPEN',ver,len(meshes),'visible/hidden',sum(visible.values()),sum(int(k['hidden']) for k in meshes),'axis',[(k,visible[k])for k in sorted(set(t['id']for t in meshes))if k.startswith('HY-BR')],flush=True)

