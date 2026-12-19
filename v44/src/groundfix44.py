"""Resolve only the survey patches with positive site context; no reclassification by triangle centre, no bridge shadow as plaza."""
from core import *
Z=geos(obj(D));G=grd(D);M0=read(D/'ground.m.json');v=read(D/'vegetation.json')
raw={k:G[k]for k in ['A-review','B-edge','B-light','C-change','C-interface','C-shadow','C-seams','C-roof','D-edge']}
source=clean(sh.union_all(list(raw.values())))
areas={}
def add(k,name,g,basis):
 global source
 q=clean(source.intersection(g))
 if q.is_empty:return
 q=clean(sh.union_all([p for p in getparts(q)if p.area>.07]))
 source=clean(source.difference(q))
 areas[name]=dict(kind=k,geometry=geo(q),area=q.area,basis=basis,status='片区实景定性，树下与异期遮挡区域暂定')
add('green_est','体育中心南端弧形运动场绿带',box(54,-330,185,-312.28).union(box(14,-312.4,32,-197)), '27f 拱顶下方有连续树带和灌木，西侧沿河草坡；避开已知车行和运动场。')
add('plaza','体育中心外梯前及西北散水',sh.union_all([box(41,-312,171,-301),box(43,-299,50,-218),box(167,-303,173,-212),box(45,-229,170,-211)]),'27f / 37f 浅色门前铺地与建筑散水，北外沿暂定。')
add('green_est','体育中心东山墙与红径之间绿地',sh.union_all([box(30,-304,40,-210),box(169,-312,182,-221),box(10,-266,37,-205),box(-25,-324,12,-203)]),'27f、37f，山墙外与西侧滨河连续草地，临门细节未决。')
add('plaza','图书中心首层铺面及主桥头',sh.union_all([box(-456,-65,-350,-58),box(-470,-50,-455,38),box(-456,22,-340,35),box(-348,-50,-333,46)]),'47站、UAD004、06与66俯视，塔东侧与西南外梯前铺带。')
for k in ['BL-E11-F','BL-E13-F']:
 add('plaza',k+'入口外缘',Z[k].buffer(5.8).intersection(box(-310,-168,-39,36)),'06f、37f、11f，台阶外硬地。')
add('green_est','学术北侧道路与楼前绿带',sh.union_all([box(-460,-118,-332,-72),box(-267,-86,-157,-67),box(-195,-182,-44,-163),box(-65,-187,-20,-121)]),'06 左右和11f 近侧可辨草地，树下待校。')
# Treat covered ground on soft banks as a continuous slope instead of painting the shadow line as concrete.
add('green_est','滨水岸坡过渡',G['water'].buffer(5.35,quad_segs=4).difference(G['water']),'66f/37f/19、岸坡专项，按实际水线和先前硬边限幅，岸材待核。')
allp=sh.union_all([shape(t['geometry'])for t in areas.values()])
for k in raw:G[k]=clean(G[k].difference(allp))
for k in ['green_est','plaza']:
 G[k]=clean(sh.union_all([G[k]]+[shape(t['geometry'])for t in areas.values()if t['kind']==k]))
for t in M0:
 g=G[t['kind']];t.update(geometry=geo(g),area_m2=g.area)
q=sh.union_all(list(G.values()));assert sum(g.area for g in G.values())-q.area<.015 and q.symmetric_difference(Z['AOI']).area<2.5
C=read(D/'campus.json');O={r['id']:r for r in C['objects']}
O['LIP-plaza']['geometry']=geo(G['plaza'].boundary)
for i,(name,r) in enumerate(areas.items()):
 k='V44-SITE-%02d'%i;g=shape(r['geometry']);C['objects'].append(dict(id=k,name=name,kind=r['kind'],status='inferred',source=r['basis'],geometry=r['geometry'],parent='site',bounds_m=g.bounds,bounds_px=px(g).bounds,properties=dict(surface=r['kind'],limits=r['status'])))
 r['id']=k
dump(D/'campus.json',C);dump(D/'ground.m.json',M0)
dump(D/'cover44.json',areas)
print('resolved',[(k,round(t['area']))for k,t in areas.items()])
