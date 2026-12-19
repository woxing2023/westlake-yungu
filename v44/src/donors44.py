import bpy,os,json,sys,numpy as np,hashlib
from pathlib import Path
p=Path(__file__).resolve().parents[1];os.chdir(p)
d=Path('work/audit');D=bpy.data
j=json.loads(Path('../云谷校区-V43/work/audit/37.1.json').read_text('utf8'));refs={q['i']:n for n,q in j.items()}
src=p.parent/'云谷校区-V37.1/Yungu_Studio.blend'
sel=[i for i,n in refs.items()if j[n]['type']=='MESH'and (i in range(4408,4496)or i in range(958,1000) or i in [145,148,1672,4358,290,291,5484,4298,4299,4300,1611,1625,1632,1633,1653,1654,1656,1659,1660,1663,1667,1668,1669,1670,1671,1677,1678,1679,4286] or 4122<=i<=4158 or 2697<=i<=2729 or 4284<=i<=4289 or 4302<=i<=4307 or 1600<i<1740 and any(t in n for t in ['梯','桥','廊','阶','石岸','扶手','转折','入厅','台地','入口','窄跨']))]
if '--'in sys.argv and sys.argv[-1]!='--':sel=[int(i) for i in sys.argv[sys.argv.index('--')+1:]]
bpy.ops.wm.read_factory_settings(use_empty=True)
def export(o,i,m,source,n):
 me=o.data;a=np.empty(3*len(me.vertices),'f');me.vertices.foreach_get('co',a)
 w=a.reshape(-1,3)@m[:3,:3].T+m[:3,3]
 me.calc_loop_triangles();f=np.empty(3*len(me.loop_triangles),'i');me.loop_triangles.foreach_get('vertices',f);mi=np.empty(len(me.loop_triangles),'i');me.loop_triangles.foreach_get('material_index',mi)
 ms=[m.name if m else '' for m in me.materials];r=dict(name=n,source=source,mesh=me.name,n=len(w),tri=len(mi),lo=w.min(0).tolist(),hi=w.max(0).tolist(),mats=ms,uv=len(me.uv_layers))
 np.savez_compressed(d/f'{i}.npz',v=w.astype('f'),f=f.reshape(-1,3),ma=mi,mi=mi,mats=ms)
 return r
with D.libraries.load(str(src),link=False)as(a,b):b.objects=[refs[i]for i in sel]
out=json.loads((d/'donors.json').read_text('utf8'));mats=set()
for o,i in zip(b.objects,sel):
 n=refs[i];m=np.array(j[n]['m']);out[i]=export(o,i,m,str(src.name),n);mats.update(v for v in o.data.materials if v)
(d/'donors.json').write_text(json.dumps(out,ensure_ascii=False),'utf8');print('V37',len(out),len(mats),flush=True)
