from core import *
v,w='V43_Final','V43_Roam'
def rec(mode,suffix):return read(K/(mode+'_'+suffix+'.json'))
profiles={}
for mode in [v,w]:
 t=rec(mode,'reopen');ledger=rec(mode,'actual');lib=rec(mode,'native')
 assert rec(mode,'build')['sha']==t['sha']==sha(Path('model')/('Yungu_'+mode+'.blend'))
 assert not t['libraries'] and not t['external']
 assert set(lib)==set(read(D/'library43.json'))
 assert ledger['mesh_uv_material_slots_matched']==sum(i['actual']for i in lib.values())
 profiles[mode]={k:t[k]for k in ('bytes','sha','reopen_s','memory_mib','meshes','materials','cameras','triangles','unique_triangles','packed','libraries','external')}
 perf=K/(mode+'_viewport.json')
 if perf.exists():
  p=read(perf)
  gpu=read('logs/'+mode+'_viewport.json')
  profiles[mode].update(fps={k:t['fps_equiv']for k,t in p['frames'].items()},memory_gpu_mib=max(int(x[1].split(',')[0])for x in gpu['samples'] if x[1]),peak_process_mib=p.get('final_ram_mib'))
def walls(mode):return sorted([q for q in rec(mode,'reopen')['mesh_records'] if q[-1][:2]not in ['60','61','62']])
assert walls(v)==walls(w)
assert rec(v,'actual')['signature']==rec(w,'actual')['signature']
assert rec(v,'trees')['planted']==rec(w,'trees')['planted']
assert sha(I/(v+'.mesh'))==sha(I/(w+'.mesh'))
dump(K/'paired43.json',dict(performance=profiles,static_nonplant=len(walls(v)),native_source=rec(v,'actual')['mesh_uv_material_slots_matched'],same_uv_topology=True,same_terrain=True,trees=len(rec(v,'trees')['planted']),notes='实体材质色1152×720。三帧预热，取12帧同步读回。GPU为整卡离散采样，并非游戏帧率。'),True)
print(profiles)
