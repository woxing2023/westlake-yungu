"""Spot checks for ground and independent structural parts on the saved project, never the serialized input geometry."""
from actual44 import *
def field(db,p,Z,pc):
 errors=[];observations={}
 def issue(k,why):errors.append(k+' '+why)
 # Re-read the point of contact beyond the concrete nosings. Include water, non-walkable shoulder, edge and guard geometry.
 k='V44-E12-Q';q=db.area((-456,39,-340,73),lambda t:isground(t)or t['id'].startswith(('V44-E12','HY-Q','HY-LINE')))
 y=np.linspace(46.3,67.9,1081);u=np.array([np.c_[np.full(len(y),x),y]for x in [-389.14,-388.34,-387.54]])
 z,idx=q.top(u.reshape(-1,2),-3.42,.62);z=z.reshape(3,-1);dif=np.diff(z,axis=1)
 xx=np.linspace(-388.34,-399.48,650);xy=np.c_[xx,np.full(len(xx),68.05)];low,ls=q.top(xy,-3.37,.39)
 g=Z[k];bank=Z['V44-E12-Q'].intersection(box(-404,66.43,-386.4,69.34));x0,x1=bank.bounds[::2]
 tmp=np.array([[x,y0]for x in np.arange(x0+.25,x1-.24,.16)for y0 in [66.6,67.4,68,69.27]])
 ledge,ix=q.top(tmp,-3.36,.68)
 y1=np.linspace(47.6,59.12,555);w,tag=q.top(np.c_[np.full(len(y1),-392.4),y1],-3.2,.3)
 def val(a):return float(np.round(np.nanmax(a),4))if np.isfinite(a).any()else None
 def count(d):return int(np.sum(d<-.094))
 facts=dict(down=[count(d)for d in dif],missing=int(np.isnan(z).sum()),peak_step=val(abs(dif)),wing_drops=int(np.sum(np.diff(w)<-.2)),return_height=val(low),side_return_delta=val(abs(np.diff(low))),edge_damage=int((~np.isfinite(ledge)|(abs(ledge+1.85)>.12)).sum()),handrails=sum(t['tri']for t in db.by[k] if '1597'in t['role']),treads=sum(t['tri']for t in db.by[k] if '1639'in t['role']))
 if facts['down']!=[12]*3 or facts['wing_drops']!=6 or not facts['handrails']or not facts['treads']or facts['missing']or (facts['peak_step']or 9)>.207 or not np.allclose(low,-1.85,atol=.09)or facts['edge_damage']:issue(k,'北岸中央十二级、两翼坐阶或折台端部异常')
 # Include actual protruding masonry even on the outer side of the projection where rails are intentionally present.
 walls=[t['idx']for t in db.by['HY-Q5']]
 zz,_=q.top(np.array([[x,yy]for x in np.arange(-400.59,-386.12,.1)for yy in np.arange(66.09,69.88,.095)]),-3.52,1.5,walls)
 facts['piercing']=int((zz>-1.83).sum())
 if facts['piercing']:issue('HY-Q5','石脚穿出折台')
 observations['quay']=facts
 for k0,group in [('V44-I1-X','white'),('V44-I1-DASH','yellow'),('V44-I1-KERB','curb'),('LIP-road','curb'),('V44-ER01-C','yellow')]:
  r=db.by[k0];good=[u for u in r if any(s.endswith(' · '+group)for s in u['materials']) and u['tri']>0]
  observations[k0]=dict(objects=[m['name']for m in good])
  if not good:issue(k0,'缺对应材质实物')
 # Check thin stone edge pieces by intersecting their true horizontal surface triangles, independent of the 25cm overview raster.
 edge='V44-AP-121';g0=Z[edge];faces=[]
 for t,a in db.tiles(limits(g0,.3),lambda t:t['id']=='GR-stone'and any(m.endswith(' · stone')for m in t['materials'])):
  t0=a[np.all((a[:,:,2]>-.10)&(a[:,:,2]<.16),axis=1)]
  if len(t0):
   for z0 in sh.polygons(t0[:,:,:2]):
    if z0.is_valid and z0.intersects(g0):faces.append(z0)
 ratio=g0.intersection(sh.union_all(faces)).area/g0.area if faces else 0
 observations['AP121_triangle_area_fraction']=ratio
 if ratio<.92:issue(edge,'薄石边实际三角面损失')
 for k0 in ['V44-H3-INNER','V44-H4-OCHRE','V44-H34-EAST','V44-H4-EDGE','SF-T23','SF-T07W','SF-S20','V44-I1-PADS']:
  r=pc.get(k0,{})
  if (r.get('ratio')or 0)<.90:issue(k0,'关键地面类别覆盖不足')
  observations[k0]=r.get('ratio')
 for k0 in ['V44-H34-RIM','V44-E12-TILES','FAC-L0','FAC-L3','FAC-L4','HY-Q0','HY-Q4','HY-Q5','HY-Q6','BL-E12-sky','E12-T','V44-LIB-N','V44-LIB-D','DOCBANK-D','DOCBANK-D2']:
  if not db.by[k0]:issue(k0,'缺构件或不可见')
 # Upper storeys can cover lower ones in plan. Compute height extents for each separate assembly.
 levels={}
 for j in range(1,9):
  key='BL-E12-L'+str(j);records=db.by[key]
  if not records:issue(key,'分层实体丢失');continue
  lo=np.min([t['lo']for t in records],0);hi=np.max([t['hi']for t in records],0)
  levels[key]=dict(lo=np.round(lo,3),hi=np.round(hi,3),shell_count=len(records))
  if hi[2]-lo[2]<2.35:issue(key,'仅见薄片')
 observations['library_levels']=levels
 # Validate the actual, visible foliage and every distinct registered meadow, not the convex hull across the hall, walks and lawn.
 G=grd(D);parts=list(getparts(G['lawn']));meadow={}
 for item in read(D/'meadow43.json')['zones']:
  g=next((q0 for q0 in parts if q0.contains(Point(item['peak_xy_m']))),None)
  if g is None:issue(item['id'],'无独立草坪分瓣');continue
  r,ids=p.cover(g,['lawn','green_est','planting'])
  meadow[item['id']]=dict(area=round(g.area,2),actual=round(r,4),objects=[p.m[i]['name'] for i in ids[:3]])
  if r<.915:issue(item['id'],'草地压盖')
 observations['meadow']=meadow
 sites=read(D/'vegetation.json');visible={t[0]:t for t in db.read['plants'] if not t[4]};spec=read(K/(db.ver+'_trees.json'))if (K/(db.ver+'_trees.json')).exists()else {}
 expected={r[0]for r in spec.get('planted',[])}
 if expected and set(visible)!=expected:issue('树木','重开后植栽位置索引改变')
 roots=[]
 for i,site in enumerate(sites['sites']):
  act=visible.get(i);ref=site[1:3];val0='已实现但暂定'if act else'缺失'
  if str(i)in sites.get('withdrawn',{}):val0='有依据撤销或不适用'
  if act and np.linalg.norm(np.array(ref)-act[2][:2])>.025:val0='存在错误'
  roots.append([i,site[0],*ref,val0,act[3]if act else '',act[5]if act else '',act[6]if act else '',site[-1]if act else '见植栽源拒绝项，核查土面、悬置和已撤销位置'])
 table(db.out/'plants.csv',['源序','地物','东','北','实际状态','重开实例','承接表面','共享树冠','证据或待查'],roots)
 observations['root_status']=Counter(t[4]for t in roots)
 if any(r[4]=='存在错误' for r in roots):issue('树木','实例平面错位')
 known=read(D/'facts44.json')['feedback'];observations['feedback']=known
 observations['fail']=errors;dump(db.out/'field.json',observations,True)
 print('saved quay',facts,'fail',errors,flush=True)
 return errors

