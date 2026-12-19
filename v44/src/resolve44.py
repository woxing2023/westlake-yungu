"""Register positive evidence in the master. Run on the original V43 -> V44 source copy, never on a derived product."""
from core import *
from shapely.ops import substring
v43=Path('../云谷校区-V43/master')
C=read(v43/'campus.json');O={r['id']:r for r in C['objects']};G=grd(v43);B=read(v43/'building_profiles.json');Z=geos(O)
M0=read(v43/'ground.m.json');profiles=read(D/'crossings44.json');site={}
def change(id,name,kind,g,evidence,props,parent=None,status='inferred'):
 rec=O.get(id,{})
 v=dict(id=id,name=name,kind=kind,geometry=geo(g),source=evidence,bounds_m=list(g.bounds),bounds_px=list(px(g).bounds),parent=parent or rec.get('parent','site'),status=status,notes=props.get('limits',''),properties=props,evidence_status={'existence':props.get('existence','observed'),'geometry':status,'grade':'estimated'})
 if id not in O:C['objects'].append(rec);O[id]=rec
 rec.update(v);Z[id]=g;site[id]=dict(classification=kind,source=evidence,area=g.area)
def E(points):return Polygon([xy(u+2816,v+768)for u,v in points])
def rect(a,b,c,d):return box(*xy(a+2816,b+768),*xy(c+2816,d+768))
def allocation(k,q):
 if not q.area:return
 for old,f in list(G.items()):
  if old!=k and f.intersects(q):G[old]=clean(f.difference(q))
 G[k]=clean(G[k].union(q))
def register_lawn():
 ev='用户指出两广场间有小草坪。E.png x1021–1102 y1144–1167，SAT25 u3837–3918 v1912–1935，V38/src/production.py 107–110，V39 SF-ET03。'
 # The narrow planted rectangle inside the drop-off, NOT the eastern shade strip or the H4 grass roof.
 outer=rect(1020.6,1146.2,1101.3,1166.9)
 green=rect(1022,1147.5,1099.9,1165.8)
 change('V44-H34-GRASS','书院两前坪间长方草坪','lawn',green,ev,dict(surface='lawn',height_m_est=.19,limits='原图和旧件均确认独立种植面。齐边高度约0.1至0.4米，座缘为暂定。'),parent='SF-ET03')
 change('V44-H34-RIM','前坪种植框','planter',outer.difference(green),ev,dict(surface='stone',height_m_est=.23),parent='SF-ET03')
 for k in ['SF-ET03','SF-EE.garageEdge']:
  g=clean(Z[k].difference(outer));O[k].update(geometry=geo(g),bounds_m=g.bounds,bounds_px=px(g).bounds);Z[k]=g
 allocation('stone',outer.difference(green));allocation('lawn',green)
 # A separate strip at the southeast exit is partly hidden. Retain a pedestrian opening and keep roofs separate.
 band=clean(E([(1226,1121),(1289,1120),(1292,1127),(1280,1130),(1231,1129),(1223,1126)]).difference(sh.union_all([G['foot'],G['road'],G['path']])))
 change('V44-H34-EAST','H3/H4 东端低绿带','planting',band,'独立稿 E-V09、37f 橙墙与白楼夹道，SAT25 E x1224–1290 y1112–1131受屋顶投影影响',dict(surface='planting',limits='存在可辨，窄带边缘推测，西口保持铺装。'))
 allocation('planting',band)
 # The actual H3 courtyard differs from both the yellow surface and the external approach.
 inner=clean(Z['V40-H3-I'].intersection(G['planting']).intersection(Z['SF-ET04']))
 change('V44-H3-INNER','橙院内庭绿色面','planting',inner,'37f，独立 E-I02、V40-H3-I。影下材质局部未知。',dict(surface='planting',limits='延续内院植被。保留铺带与架空处。'),parent='V40-H3-I')
 # yellow court boundary reading, retain shadow as unresolved wherever it cannot be assigned.
 h4=Z['HS-H4-COURTYARD-OPEN']
 g=clean(E([(1184,1152),(1303,1153),(1304,1167),(1204,1169),(1197,1181),(1180,1181)]).intersection(h4.buffer(2.4)).difference(sh.union_all([G['foot'],G['road'],G['path']])))
 if g.area>1:
  allocation('planting',g)
  change('V44-H4-EDGE','黄坪北缘植带','planting',g,'E-V10、37f，SAT25 E x1180–1303 y1153–1181 北侧树影及浅色内缘。',dict(surface='planting',limits='北边坡顶与墙下边界暂估。'))
 yellow=clean(G['ochre'].intersection(h4))
 change('V44-H4-OCHRE','黄框院活动地面','ochre',yellow,'E-T05、37f 及 V40 内庭。',dict(surface='ochre',limits='阴影内材质分界未知，淡黄活动面延续到露天院坪的推定范围。'))
 for r in M0:
  if r['kind']=='lawn':r['members'].append('V44-H34-GRASS')
register_lawn()
def steps():
 # Existing ids are stable. Move previous plan data to superseded source records without letting it drive the new mesh.
 defs={'BL-E12-S2':('西南宽阶向东',box(-444.5,-60.27,-423.49,-53.19),'G','T2'),
 'BL-E12-S1':('东南宽阶向北',box(-361.68,-59.7,-349.78,-37.72),'G','T2'),
 'BL-E12-S3':('南立面贴墙窄梯及向北内折',sh.union_all([box(-414.3,-42.49,-388.3,-39.05),box(-394,-42.45,-389.66,14.16)]),'T2','T3+'),
 'V44-LIB-N':('北到达廊内向南上行',box(-364.16,-2.02,-358.14,19.99),'G','T2'),
 'V44-LIB-D':('东面二层滑门',LineString([(-367.22,-22.38),(-367.22,-15.49)]),'T2','T2'),
 'V44-LIB-PL':('二层南外台及入厅回转平台',sh.union_all([box(-423.51,-60.38,-361.76,-39.1),box(-381,-37.78,-350.22,-3.71)]),'T2','T2')}
 old={};ev='V37.1 现场修订，_work/v37/stair_design.py、entry_review，UAD004/006/016/047、47站、53l，V39外梯专项与HENN剖面层高。'
 for k,(n,g,a,b)in defs.items():
  if k in O:old[k]=O[k].copy()
  change(k,n,'stair'if k!='V44-LIB-D'and k!='V44-LIB-PL'else ('entry'if k.endswith('-D')else 'terrace'),g,ev,dict(from_level=a,to_level=b,limits='西侧大阶及贴墙上行、三层内折有现场描述。踏数、各段高与内廊范围为估计。'),'E12')
 p=read(v43/'steps.json')
 p['library44']=dict(superseded=old,active=list(defs),datum_old=[-.1,.153,6.43,13.225,18.0583,22.8917,27.725,30.3],datum_new=[-.16,.019,5.996,11.668,16.368,21.068,25.668,28.25],source=ev,decision='沿用V43逐层收分与HENN剖面约束。V37踏步、平台和门厅按层段对位，未采用历史绝对高度。',uncertainty='三层以后只保留内折梯边跨和承托，不推断完整室内、净空法定值或开放时段。')
 dump(D/'steps.json',p,True)
 B['E12']['circulation44']=p['library44']['active'];B['E12']['entry_status']='东面二层入口，主入口外侧回转平台、窄梯内转。库内流线未完整实测。'
steps()
# Note actual overpass entities separately from unresolved verticals.
br=read(v43/'bridges.json')
for b in br:
 k=b['id'];r=profiles['records'][k];b['production44']=dict(emit=r['allow'],assembly=r['section'],evidence=r['reference'],unknown=r['estimate'],asset_key=k)
 O[k]['properties']['production44']=b['production44'];O[k+'-D']['properties']['presentation']='volumetric' if r['allow'] else 'conflicting_existence'
dump(D/'bridges.json',br,True)
# Restore hard landing fans where the v39 clipped overwater polygon left no landing on one side of the cross section.
hard=sh.union_all([G[j0]for j0 in ('water','pool','foot','road','red','plaza','sport','lawn','path','stone','dark','court','reserve','planting','parking','ochre')])
patches=[]
for k,r in profiles['records'].items():
 if not r['allow']:continue
 g=Z[k];w=r['assembled_width_m'];b=int(k[-2:]);h=next(t for t in br if t['id']==k)
 for end in [0,1]:
  v=0 if end==0 else g.length
  a=np.array(g.interpolate(v).coords[0]);u=a-np.array(g.interpolate(1.5 if end==0 else v-1.5).coords[0]);u/=np.linalg.norm(u);n=np.array([-u[1],u[0]])
  length=1.9 if b not in [18,20,19]else 2.55
  w0=w*.50;w1=w0*.78;patch=Polygon([a-n*w0-u*.32,a+n*w0-u*.32,a+n*w1+u*length,a-n*w1+u*length])
  patch=clean(patch.difference(hard.intersection(box(*patch.bounds).buffer(.05))))
  if patch.area>.02:
   patches.append(patch);cid='V44-AP-'+k[-2:]+str(end)
   change(cid,'桥头出接铺面','stone',patch,'SAT25 桥台接现有硬地，跨宽约束，接面细节估计。',dict(surface='stone',limits='仅接岸，未给定路权'),k)
allocation('stone',sh.union_all(patches))
C['revision44']=dict(stable=dict(site),brief='V43现场反馈四项，跨越存在性与纵断分立，图书中心现场段替代旧直梯，前坪种植面，真实地表输出核验。')
for k,r in G.items():
 if 'LIP-'+k in O:O['LIP-'+k]['geometry']=geo(r.boundary)
for t in M0:
 q=G[t['kind']];t['geometry']=geo(q);t['area_m2']=q.area
m=read(v43/'meadow43.json')
for slot in m['zones']:
 old=box(*slot['bounds_m']);j=next(i for i,g in enumerate(G['lawn'].geoms)if np.max(abs(np.subtract(old.bounds,g.bounds)))<.02);slot['lawn_part']=j
dump(D/'meadow43.json',m,True);dump(D/'ground.m.json',M0);dump(D/'campus.json',C);dump(D/'building_profiles.json',B)
allg=sh.union_all(list(G.values()));print('coverage',sum(a.area for a in G.values())-allg.area,allg.symmetric_difference(Z['AOI']).area)
print('court',[(k,round(z['area'],1))for k,z in site.items()if 'H3'in k or 'H4'in k])

