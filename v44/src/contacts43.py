from core import *
version=sys.argv[1]
rs=read(K/(version+'_actual.json'));label=np.load(K/(version+'_sections.npz'))
g=grd(D);q=read(D/'placement43.json');L=read(D/'library43.json');b=read(D/'building_profiles.json');z=geos(obj(D))
tr=read(K/(version+'_trees.json'))['planted'];xy=np.array([r[2:4]for r in tr]);trees=sh.points(xy)
checks=[];hits={};near={};fore={}
for key in ('road','path','red','water','foot'):
 bad=sh.contains_xy(g[key],*xy.T);fore[key]=[tr[i][0] for i in np.where(bad)[0]]
for k,t in q.items():
 if k=='M43-FAR':continue
 for zz in ('1.613','3.333'):
  key=k+'_'+zz
  if key not in label:continue
  p=label[key].astype(float);p=p[np.linalg.norm(p[:,0]-p[:,1],axis=1)>.001]
  if not len(p):continue
  geom=sh.multilinestrings(p);a=box(*geom.bounds).buffer(1)
  cells=[]
  for s in ('road','water','red','path'):
   clip=g[s].intersection(a);sh.prepare(clip)
   rm=sh.linestrings(p);mask=sh.intersects(clip,rm)
   if not np.any(mask):cells.append(0.);continue
   inter=sh.intersection(rm[mask],clip);samples=sh.get_coordinates(inter)
   if len(samples):hits[key+'/'+s]=np.round([samples.min(0),samples.max(0)],2).tolist()
   cells.append(round(float(sh.length(inter).sum()),3))
  v=np.where(sh.contains(a,trees))[0];d=sh.distance(trees[v],geom)
  repeat=[tr[h][0]for h in v[d<.42]]
  if repeat:near[key]=repeat
  world=z[b[k]['foot_id']];checks.append([k,zz,*cells,len(repeat),round(float(geom.hausdorff_distance(world)),1)])
table(K/(version+'_界面复核.csv'),['资产','高程','车道截线冗长m','水面','红径','步面','近树','至楼脚双向距离含内部线'],checks)
v=dict(purpose='高度切线重叠用于找冲突。相同窗框轮廓会重复计长，不是测绘误差。仅原生迁移源件，场地接口另查。',hits=hits,near=near,fore=fore,trees=len(tr))
dump(K/(version+'_contacts.json'),v,True)
print('overlaps',hits,'trunks',near,fore)

