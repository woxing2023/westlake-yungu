"""Survey corrections following full-scene inspection. Input pre-revision data are kept separately; production consumes the corrected master."""
from core import *
def run():
 prev=ROOT/'work/previous44/master'
 raw=read(prev/'ground.m.json');G=grd(prev);c=read(prev/'campus.json');O={a['id']:a for a in c['objects']};Z=geos(O);v=read(prev/'vegetation.json')
 spec={};J=read('work/audit/donors.json');extras={}
 for i in [1597,1638,1639,1654,1667,1526,1527,1528,1529,*range(1640,1653),1553,1554,1555,1556,1557,1558,1559]:
  q='assets/structure44/shore_%d.npz'%i;shutil.copyfile('work/audit/%d.npz'%i,q);extras[str(i)]=dict(file=q,sha=sha(q),name=J[str(i)]['name'])
 spec.update(archive=extras,frame='ENU/m · water -3 · V39 image SAT25 Feb 24 2025 · 720 capture date unknown',quay={'oldX':[-162.2,-146.4,-103.22,-84.97,-80.43,-63.55,-57.52,-39.05,-28.91],'newX':[-466.45,-451.74,-408.05,-390.61,-386.07,-364.35,-358.16,-341.81,-334.18],'oldY':[232,234.83,237.32,245.9,252.57,268.11,273.23,277.31],'newY':[26.68,29.16,31.65,40.83,48.16,59.31,66.04,69.84],'oldZ':.16,'source':'66_stepped + under66，影像 u1720–2180 v1445–1635。V37.1/plan.py 129–158、build.py 435–469。实景确认两翼、中间下行、临水向西折台。级高按旧坐阶估计；岸台外沿拟合，护栏样式待测。'})
 cfg=spec['quay'];defx=lambda a:float(np.interp(a,cfg['oldX'],cfg['newX']))
 defy=lambda a:float(np.interp(a,cfg['oldY'],cfg['newY']))
 def patch(key,title,k,geom,note,parent='site',extra=None):
  assert geom.is_valid and geom.area>.005,key
  r=dict(id=key,name=title,parent=parent,kind=k,geometry=geo(geom),status='inferred',source=note,bounds_m=geom.bounds,bounds_px=px(geom).bounds,properties=dict(surface=k,limits='位置与交接按可辨边，影下范围和截面估计',**(extra or {})))
  Z[key]=geom;O[key]=r;c['objects'].append(r)
 def classify(name,k,target,crop,source,select):
  parts=[]
  for old in select:
   p=G[old]
   if not p.intersects(crop):continue
   t=clean(p.intersection(crop))
   if t.area<.001:continue
   parts.append(t);G[old]=clean(p.difference(crop))
  if parts:
   p=clean(sh.union_all(parts));G[target]=clean(G[target].union(p))
   print(name,round(p.area),flush=True)
   patch(name,k,target,p,source)
 grey=['A-review','C-change','C-shadow','C-interface','C-roof','B-edge','B-light','D-edge','C-seams']
 # Avoid hard-edged 'islands' of former construction colour along the planted banks.
 water=G['water'];island=Z['HY-ISL-M']
 for i,title,crop,evidence in [
  (1,'中洲与主桥两端坡草',sh.union_all([island,box(-475,110,-279,167),box(-299,111,-123,141),box(-337,48,-165,73),box(-304,39,-199,48)]),'under66、66_stepped、66_bend。保留园路及南端广场，两端绿坡估计'),
  (2,'东科研桥—体育馆北路沿岸种植',sh.union_all([box(-50,-203,185,-116),box(174,-219,205,-134),box(20,-72,111,-38)]),'27_east、27f、37f 和 SAT25 石岸与桥头树林，路口单独建模'),
  (3,'图书中心街道与绿岛',sh.union_all([box(-463,-112,-293,-69.3),box(-330,-54,-311,25),box(-463,48,-347,70)]),'06、66_stepped、图书馆外景南侧，露天草带和北边阶端，廊下不外推'),
  (4,'西侧曲汊花园及西桥岸端',sh.union_all([box(-679,-344,-523,-305),box(-665,-188,-585,-124),box(-566,-485,-461,-418)]).intersection(water.buffer(14)), '06_truss、19_deck、66、SAT25 ，临桥坡地受制于可辨硬边，影下暂定'),
  (5,'书院门前两侧种植',sh.union_all([box(40,-62,71,-24),box(45,-18,73,23)]),'43f02、06、37f。红径、围墙和门前硬地优先'),
  (6,'南池桥缘和西北桥岸',sh.union_all([box(-343,-554,-145,-489),box(-590,-91,-438,55),box(-571,173,-420,263),box(-794,-360,-744,-292),box(-170,-548,-81,-385)]).intersection(water.buffer(11.5)),'03_axis、66_park、65_rail、19_deck、SAT25；不覆盖铺装。')]:
  classify('V44-GARDEN-%s'%i,title,'green_est',crop,evidence,grey)
 # Original V37.1 stair geometry is positioned via the surveyed main axis and both ends of the L-shaped platform.
 sx=[(-146.4,-50.2),(-141,-54.6),(-134.6,-60.1),(-127.3,-65.7),(-109.1,-70.35),(-97.8,-76.25)]
 cfg['rows']=[[defx(l),defx(r),defy(252.57+j*2.59),defy(252.57+(j+1)*2.59)]for j,(l,r)in enumerate(sx)]
 platform=Polygon([(-390.61,59.31),(-386.07,59.31),(-386.07,69.84),(defx(-94.9),69.84),(defx(-94.9),66.04),(-390.61,66.04)])
 cfg['platform']=geo(platform)
 seat=clean(sh.union_all([box(l,y,r,Y)for l,r,y,Y in cfg['rows']]+[platform]))
 patch('V44-E12-Q','图书中心北观水坐阶、中央梯与折向水台','stair',seat,cfg['source'],'SF-Apl11',dict(rows=6,down=12,estimated_drop=1.86))
 # A single ground partition survives beneath the new structure, cut out by the terrain generator. Keep all water under the projecting edge.
 classify('V44-E12-Q-bed','滨水坐阶用地','stone',seat,cfg['source'],grey+['plaza','green_est','planting','D-green','C-crown','B-green'])
 classify('V44-E12-APR','入口石坪补全','plaza',box(-464,26.49,-335.7,48.16),'66_stepped、V37.1 北廊坪砖带，形制有据，局部标高暂定。',grey+['D-green','C-crown','green_est'])
 # Preserve the visible forecourt up to the ramp, leaving a transparent ledger of additional lower-level changes.
 patch('V44-E12-TILES','北门石砖带、分格、灯缘及断续花境','landscape_band',box(-463.4,28,-340.1,48.16),'V37 1526–1529、1638、1640–52、1654 北段、1667 北段，66_stepped。','SF-Apl11')
 # Paved roadway ramp geometry and markings follow the current road. Map surviving historical detail to actual corners.
 source='V37.1 1553–1559 临水三臂路口，27_east、37f、SAT25 u3590–3840，v2420–2560。旧转角按现状主路方向、南北红径端点及斜桥落点重配，宽度推定。'
 X=[312.02,331.61,335.12,361.73,368.77,390];xx=[20.02,29.01,32.65,62.21,69.70,96.75]
 def warp(w):
  x=w[:,0];y=w[:,1];e=np.interp(x,X,xx);z=-186.825-.157*(e-19.84)
  yy=z+(y-(15.166-(x-312.02)*.07907))*1.215
  return np.c_[e,yy]
 spec['junction']={'old':X,'new':xx,'slope':-.157,'origin':[19.84,-186.825],'scale':1.215,'source':source}
 def top(i):
  a=np.load(extras[str(i)]['file']);v=a['v'];tri=v[a['f']];sel=(np.ptp(tri[:,:,2],axis=1)<.003)&(np.mean(tri[:,:,2],axis=1)>.099)
  p=sh.union_all(sh.polygons(tri[sel,:,:2]))
  def u(v):
   g=sh.segmentize(v,1.0)
   return clean(sh.transform(g,warp))
  return u(p)
 road=top(1553);paving=top(1556);bands=top(1555)
 # Only reshape the flared corners and retain the approach axes, do not paste a second road.
 def shift(target,crop,sel):
  for old in sel:
   p=G[old]
   if old==target or not p.intersects(crop):continue
   t=clean(p.intersection(crop))
   if t.area<1e-6:continue
   G[old]=clean(p.difference(crop));G[target]=clean(G[target].union(t))
 soft=grey+['C-crown','D-green','B-green','green_est']
 flare=road.intersection(box(48,-198,80,-180.4))
 shift('road',flare,soft+['stone','path'])
 bounds=box(20.12,-212,95.8,-164)
 sidewalk=paving.intersection(bounds).difference(G['road'])
 shift('stone',sidewalk,soft)
 # Two opposing lowered pads with the zebra on asphalt. Do not create a longitudinal red trail south of the crossing.
 pad=clean(sh.union_all([bands,Polygon([(28.74,-183.5),(32.58,-183.5),(32.1,-179.25),(28.55,-179.25)]),Polygon([(28.66,-192.27),(32.46,-192.86),(35.63,-195.15),(35.74,-198.1),(31.72,-198.27),(28.89,-195.55)])]).difference(G['road']))
 shift('red',pad,soft+['stone','path','plaza'])
 south=top(1559).intersection(box(36.1,-220,65.3,-193.4))
 shift('plaza',south,soft)
 lining=G['red'].intersection(pad);patch('V44-I1-PADS','体育馆北路两侧红径收口','red',clean(lining),source,'RN-ER05b')
 patch('V44-I1-X','滨水道与体育馆前实景过街线','marking',clean(top(1558).intersection(G['road']).intersection(box(25,-198,36,-180))),source,'RN-ER05b')
 patch('V44-I1-DASH','旧路口断续中心线','marking',clean(top(1557).intersection(G['road'])),source,'RN-ER05b')
 patch('V44-I1-KERB','体育馆北路转角和降缘','pavement_edge',clean(G['road'].buffer(.156).difference(G['road']).intersection(sidewalk).difference(pad.buffer(.21)).difference(Z['V44-I1-X'].buffer(.88))),source,'RN-ER05b')
 # Support only those wet-bank sites consistent with photos and actual empty planting ground.
 green=sh.union_all([G[k]for k in ('planting','lawn','green_est','B-green','D-green','C-crown')])
 avoid=sh.union_all([Z[k].buffer(max(.5,t['assembled_width_m']*.5)+.48,cap_style='square')for k,t in read(prev/'crossings44.json')['records'].items() if t['allow']])
 hard=sh.union_all([G[k]for k in ('red','water','road','path','foot','plaza','stone')]);land=green.difference(avoid).difference(hard)
 roads=sh.union_all([G[k]for k in ['path','road','red']]);sh.prepare(land)
 rng=np.random.default_rng(4426)
 moved={};orig=np.array([q[1:3]for q in v['sites']]);mask=sh.contains_xy(avoid,orig[:,0],orig[:,1])|sh.contains_xy(hard,orig[:,0],orig[:,1])
 for i in np.where(mask)[0]:
  t=v['sites'][i]
  if str(i)in v.get('withdrawn',{}) or t[8]=='pit':continue
  x,y=t[1:3]
  if not (avoid.distance(Point(x,y))<5 or seat.distance(Point(x,y))<6 or 20<x<98 and -231<y<-164):continue
  for radius in np.arange(1,9,.735):
   done=False
   for theta in np.linspace(.1,6.3,19):
    X0,Y0=x+radius*np.cos(theta),y+radius*np.sin(theta);a=Point(X0,Y0)
    if land.contains(a) and hard.distance(a)>.66 and avoid.distance(a)>1.16 and np.min(np.linalg.norm(orig-[X0,Y0],axis=1))>1.3:
     t[1:3]=[round(X0,3),round(Y0,3)];moved[str(i)]=[[x,y],t[1:3]];orig[i]=t[1:3];done=True;break
   if done:break
 # Upgrade nearby existing generic trees to original V28 nursery pairs, without realizing the instances.
 anchor=avoid.buffer(22)
 front=sh.union_all([anchor,box(-466,-108,-284,90),box(27,-123,171,60),box(-70,-225,216,-150)])
 sh.prepare(front)
 plus=0
 for i,t in enumerate(v['sites']):
  if str(i)in v['full_crowns'] or str(i)in v.get('withdrawn',{}):continue
  if not front.contains(Point(t[1:3])) or t[3]<3.38:continue
  v['full_crowns'][str(i)]=int(rng.choice([312,322,318,364,346]));plus+=1
 tree_pts=[]
 for x in np.arange(-437,-156,6.84):
  q=island.intersection(LineString([(x,15),(x,115)]))
  if q.is_empty:continue
  for y in [q.bounds[1]+3.35,q.bounds[3]-3.73]:
   x1=float(x+rng.uniform(-1.35,1.35));pt=Point(x1,y)
   if not land.contains(pt) or hard.distance(pt)<1.74 or avoid.distance(pt)<2 or np.min(np.linalg.norm(orig-[x1,y],axis=1))<4.4:continue
   tree_pts.append([x1,y])
 for j in range(110):
  x,y=rng.uniform([-429,136],[-241,185]);pt=Point(x,y)
  if not land.contains(pt)or hard.distance(pt)<2.05 or avoid.distance(pt)<2.7 or np.min(np.linalg.norm(orig-[x,y],axis=1))<4.7:continue
  if any(np.hypot(x-i,y-o)<5.88 for i,o in tree_pts):continue
  tree_pts.append([x,y])
 for x,y in tree_pts:
  i=len(v['sites']);h=rng.uniform(3.8,6.7);d=h*rng.uniform(.49,.83);place='HY-ISL-M' if y<119 else 'V44-GARDEN-1'
  v['sites'].append([place,round(x,3),round(y,3),round(h,2),round(d,2),int(rng.integers(0,5)),float(rng.random()*6.28),1,'group','under66、66_stepped，岸上成排小乔木与北园疏林，落位种类估计'])
  v['site_groups'].append('V44-shores');v['site_ground_z'].append(None);v['full_crowns'][str(i)]=int(rng.choice([312,318,322,364]))
 spec['planting']=dict(moved=moved,old_nursery_instanced=plus,inferred_riverside=len(tree_pts),sources='under66 / 66_stepped / 27_east / 37f，冠簇仅作群落约束，单木位置为估计')
 print(spec['planting']['old_nursery_instanced'],len(tree_pts),len(moved))
 # Some overlays of multipart polygons can lose remote non-intersecting islands. Restore only their ORIGINAL category,
 # intersected with the measured void. Do not fill any gaps that were already present in the source.
 was=grd(prev);new_union=sh.union_all(list(G.values()));missing=clean(sh.union_all(list(was.values())).difference(new_union))
 if missing.area>.005:
  for k,shape0 in was.items():
   if not shape0.intersects(missing):continue
   q=clean(shape0.intersection(missing))
   if q.area>.0001:
    print('restore disconnected originals',k,q.area,flush=True)
    G[k]=clean(G[k].union(q))
 for t in raw:
  k=t['kind'];g=G[k];assert g.is_valid
  t.update(geometry=geo(g),area_m2=g.area)
  if 'LIP-'+k in O:O['LIP-'+k].update(geometry=geo(g.boundary),source='V44 ground.m.json#GR-'+k)
 for t in raw:
  if isinstance(t['members'],list):
   for k,r in O.items():
    if k.startswith('V44-')and r['kind']==t['kind']and k not in t['members']:t['members'].append(k)
 gg=sh.union_all(list(G.values()))
 print('overlap, missing',sum(g.area for g in G.values())-gg.area,gg.symmetric_difference(Z['AOI']).area,flush=True)
 print([(z.area,z.bounds)for z in getparts(gg.symmetric_difference(Z['AOI'])) if z.area>1],flush=True)
 print('change', [(r['kind'],round(G[r['kind']].area-shape(r['geometry']).area,3)) for r in read(prev/'ground.m.json')])
 assert sum(g.area for g in G.values())-gg.area<.015 and gg.symmetric_difference(Z['AOI']).area<2.5
 c['revision']+=1
 dump(D/'campus.json',c);dump(D/'ground.m.json',raw);dump(D/'vegetation.json',v);dump(D/'shore44.json',spec,True)
if __name__=='__main__':run()
