"""Compact evidence index on top of the saved-project tests. It never changes test results or writes model inputs."""
from core import *
v='V44';result=K/v
def run():
 Q=read(result/'result.json');B=read(result/'bridges.json');S=read(result/'library.json');Z=geos(obj(D));O=obj(D)
 data=read(result/'read.json');meshes=data['mesh']
 H=read(D/'crossings44.json')['records'];base=[read(K/n/'bridges.json')for n in ['V43_Final','V43_Roam']];before=read(K/'V43_Final/read.json')
 cases='B01 B02low B03 B04 B05Bank B06Bank B07low B08 B09Bank B10Side B11A B12East B13R B17E B18N B19Steps B20 B21 B22 - B24 B25'.split()
 trace=[]
 for key,cam in zip(B,cases):
  r=B[key];t=H[key];v0,v1=[p[key]['visible']for p in base]
  old=[x for x in before['mesh']if x['id']==key]
  if not t['allow']:reason='西界暗带存在性冲突，保持未建。'
  elif not v0:reason='V40 outline_only 在 V43 仍走诊断分支，只输出隐藏标记。'
  elif v0==1:reason='按剖面只有桥板，未带入上部和支承分件。'
  elif key in ['HY-BR-03','HY-BR-04','HY-BR-10']:reason='已有实墙板及桥底，缺少 V38 支承。'
  else:reason='有桥体，历史专用构件未完整迁入。'
  parts='、'.join(x['i'] for x in t.get('parts',[]))
  if t.get('v38'):parts+=' / '+','.join(x['i']for x in t['v38'])
  oldroles=' | '.join(dict.fromkeys((u['role']+' / '+u['layer'])for u in old))[:320]
  name=O[key]['name'];target='未立实体'
  if r['visible']:target=' | '.join(sorted({x['layer']for x in meshes if x['id']==key and not x['hidden']}))
  tags=[]
  for d in r.get('ends',[]):tags.append('/'.join(dict.fromkeys(d.get('far_ids',[])))+'  ΔZ '+str(d['far_delta']))
  low=r.get('lower',{}).get('gap_min_m')
  trace.append([key,name,reason,v0,v1,oldroles,key+'-D',r['visible'],target,t['section'],t.get('assembled_width_m'),round(Z[key].length,1),*list((tags+['',''])[:2]),low,r.get('over_water'),t['reference'],t.get('estimate','断面与构件定位为估计'),parts,cam,r['status']])
 table(result/'过水轴.csv',['轴','名称','V43原因','Final可见件','Roam可见件','V43角色与原集合','V39桥面源ID','V44可见件','保存集合','构造','拼装宽m','轴长约m','首端岸面与最大模型高差m','末端岸面与最大模型高差m','桥下红径最小模型净空m','检出水面次数','原片与历史来源','限制','源件号','相机','状态'],trace)
 source=rows(result/'objects.csv');G=grd(D);Q0=read(result/'field.json')
 targets=[]
 for t in source:
  if t['实际状态']not in ('缺失','存在错误','存在性冲突，保留不成桥'):continue
  k=t['ID'];r=O[k];g=Z.get(k);kind=r['kind'];parents=[];why='';res=t['原因与限制']
  if kind in ('plaza','court','path','lawn','red','stone','planting','sport','parking')and g is not None and g.area>.01:
   parts=sorted([(f.intersection(g).area,tag)for tag,f in G.items()if f.intersects(g)],reverse=True)
   why='当前分区覆盖 '+', '.join('%s 约%d%%'%(tag,round(100*a/g.area))for a,tag in parts[:4] if a/g.area>.005)+'。需区分并入其他表面、分层遮挡与误判。'
  elif kind in ('canopy_cluster','vegetated','tree_hint'):why='原图冠簇与当下植栽根点未对应，检查冠缘外伸、异期种植、原地面类别和拒绝记录。'
  elif kind in ('roof','foot')and r.get('parent') in read(D/'building_profiles.json'):
   cfg=read(D/'building_profiles.json')[r['parent']];why='主体规则 '+cfg['rule']+'。'+' '.join(cfg['limitations'])[:146]
  elif kind in ['sign','gate','landmark','small_roof','canopy','pavilion','fence','context','fixture','arcade','link']:why='无可独立核验的实物映射。按原来源复核位置、可见结构及是否随主体迁入。'
  elif kind=='axis':why='实景路口或支路与母轴投影不一致，复核端部归属和共用铺装。'
  if k=='V44-AP-121':why='小面积窄条，25厘米概览采样失真。对真实 GR-stone 三角面独立求交，覆盖 %.3f%%。保留原标记。'%(100*Q0['AP121_triangle_area_fraction'])
  if k=='BL-E12-T-R':why='塔脚在位，塔顶原片轮廓带视差。E12-T 塔身与平台可见。独立塔顶投影未对齐，不据此移动塔脚。'
  if k=='SF-ET04':why='旧圈包含 V44-H3-INNER 植被及庭院铺带。按分区另核，旧面作为整张院坪的类别错误。'
  if k.startswith('HS-H4-'):why='原片可确认构造特征。字墙、门扇与该斜檐是否同址缺定位证据。'
  if k.startswith('HS-H5-SUNKEN')or k in ('BL-C16-low','BL-C19-low'):why='保留下沉范围，缺底标高、精确楼脚和出入口关系，未用实心平板覆盖。'
  targets.append([k,t['地物'],kind,t['实际状态'],res,why or t['原始限制'] or '没有对应可见对象，落实证据与实物绑定后才能转为已实现。',t['来源']])
 table(result/'未通过与待辨.csv',['地物ID','名称','类型','原始筛查','重开判据','定位或复核说明','来源'],targets)
 assert len(trace)==22
 print('reopened',len(source),'flagged',len(targets))
if __name__=='__main__':run()
