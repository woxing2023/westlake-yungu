"""Repeatable comparison of two independently opened high-quality saves, independent of Blender IDs and storage order."""
from core import *
def compare(other):
 checks=Path(other)/'checks'
 a,b=[read(j/'verify.json')for j in [K,checks]]
 v='V44'
 for p in (a,b):
  assert p['project']=='Yungu_V44.blend'and p['actual_gate']['passed_key_gate']
  assert not p['linked_libraries']and not p['external_images']
 match={k:a[k]==b[k] for k in ('objects','mesh_objects','triangles','unique_triangles','packed_images','retained_signatures','cameras')}
 for rel in ('V44/library.json','V44/bridges.json','V44/coverage.json','V44/field.json','V44/ortho.png','V44/lower.png','V44/sections.png'):
  match[rel]=sha(K/rel)==sha(checks/rel)
 for rel in ['V44_actual.json','V44_contacts.json']:
  vals=[read(r/rel)for r in (K,checks)]
  if rel=='V44_actual.json':
   for key in ('signature','boxes','roots'):match[key]=vals[0][key]==vals[1][key]
  else:match[rel]=vals[0]==vals[1]
 def inventory(f):
  r=read(f/'V44/read.json')
  return {o['name']:[o['id'],o['role'],o['hidden'],o['layer'],o['tri'],o['materials'],o.get('lo'),o.get('hi')]for o in r['mesh']}
 y,z=inventory(K),inventory(checks)
 bad=[name for name in sorted(set(y)|set(z)) if y.get(name)!=z.get(name)]
 match['visible_materials_bounds']=not bad
 original,otherfile=Path('model/Yungu_V44.blend'),Path(other)/'model/Yungu_V44.blend'
 assert a['sha256']==sha(original) and b['sha256']==sha(otherfile)
 result=dict(original=a['sha256'],rebuilt=b['sha256'],independent=str(otherfile),same_binary=a['sha256']==b['sha256'],matches=match,unexpected=bad[:24],rebuild_verified=all(match.values()),note='分别重开后逐名比较可见性、网格尺寸、材质、地物、逐桥及各梯段。文件内部生成时间及排序不作为同一性判据。')
 dump(K/'fromzero.json',result,True);print(result)
 if not all(match.values()):raise RuntimeError('Independent saved geometry differs')
if __name__=='__main__':compare(sys.argv[1])
