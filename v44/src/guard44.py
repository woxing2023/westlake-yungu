"""Mandatory saved-project validation. Status is keyed to physical IDs and audit samples from re-opened Blender geometry."""
from actual44 import *
from landings44 import inspect
import ctypes as ct, subprocess as sp,cv2
from PIL import ImageDraw,ImageFont
X=-828;Y=351;S0=4;w=4256;h=4448
class Projection:
 def __init__(self,db):
  self.db=db
  lib=K/'z44.dll'
  if not lib.exists() or lib.stat().st_mtime<Path('src/z44.c').stat().st_mtime:sp.run(['gcc','-shared','-O3','src/z44.c','-o',str(lib)],check=True)
  c=ct.CDLL(str(lib.resolve())).raster;c.restype=None;c.argtypes=[ct.c_void_p,ct.c_void_p,ct.c_int]+[ct.c_double]*3+[ct.c_int,ct.c_int,ct.c_void_p,ct.c_void_p,ct.c_int16]
  self.m={int(t['idx'])+1:t for t in db.mo};self.layers={}
  for layer in ['ground','bridge','arch']:
   depth=np.full((h,w),-999.,'f');hit=np.zeros((h,w),'int16')
   for i,t in self.m.items():
    if t['hidden']or 'vo'not in t or t['id']=='M43-FAR':continue
    k=t['id']
    if k.startswith('HY-BR-'):cat='bridge'
    elif k=='V44-E12-Q'and '扶手'not in t['role']:cat='ground'
    elif k.startswith(('GR-','V44-H34','V44-AP-'))or isground(t)or k in ['DOCBANK-D','DOCBANK-D2','NEW-C17-stairs']:cat='ground'
    else:cat='arch'
    if cat!=layer:continue
    v,f=db.vf(t);c(v.ctypes.data,f.ctypes.data,len(f),X,Y,S0,w,h,depth.ctypes.data,hit.ctypes.data,i)
   self.layers[layer]=hit
   if layer=='ground':self.ground_height=depth
  self.classes={};self.kind=np.zeros(len(self.m)+1,'uint16')
  for i,t in self.m.items():
   mats=' '.join(t['materials']) if all(t['materials'])else ''
   k=t['id'];p=mats.split(' · ')[-1].lower()
   cat={'plaza':'plaza','stone':'stone','limestone':'stone','concrete':'stone','path':'path','dark':'dark','asphalt':'road','road':'road','parking':'parking','court':'court','ochre':'ochre','red':'red','lawn':'lawn','planting':'planting','green_est':'green_est','undertree':'tree-ground','water':'water','water_guess':'water','foot':'foot','bankhint':'slope'}.get(p,'unknown')
   if k=='V44-E12-Q':cat='stone'
   if k=='GR-sport' or t['layer'].startswith('41 运动'):cat='sport'
   if k=='GR-pool':cat='pool'
   if k=='GR-water'and 'water'in p:cat='water'
   self.classes.setdefault(cat,len(self.classes)+1);self.kind[i]=self.classes[cat]
  self.cats=self.kind[self.layers['ground']]
 def inds(self,g):
  if g is None or g.is_empty:return None
  if g.geom_type in ('LineString','MultiLineString','Point','MultiPoint'):
   a=sh.get_coordinates(sh.segmentize(g,.75));u=((a[:,0]-X)*S0).astype(int);v=((Y-a[:,1])*S0).astype(int);ok=(u>=0)&(u<w)&(v>=0)&(v<h);return v[ok],u[ok]
  x,y,x1,y1=g.bounds;u=max(0,int((x-X)*S0)-2);v=max(0,int((Y-y1)*S0)-2)
  rw=min(w-u,int((x1-X)*S0)-u+3);rh=min(h-v,int((Y-y)*S0)-v+3)
  if rw<1 or rh<1:return None
  mask=np.zeros((rh,rw),'uint8')
  def pp(r):
   a=np.asarray(r.coords);return np.rint(np.c_[(a[:,0]-X)*S0-u-.5,(Y-a[:,1])*S0-v-.5]*16).astype('int32')
  for p in getparts(g):cv2.fillPoly(mask,[pp(p.exterior)]+[pp(l) for l in p.interiors],1,shift=4)
  if min(mask.shape)>5:
   t=cv2.erode(mask,np.ones((3,3),'uint8'))
   if t.any():mask=t
  a,b=np.where(mask);return a+v,b+u
 def cover(self,g,cats,layer='ground',uids=None):
  pos=self.inds(g)
  if pos is None or not len(pos[0]):return 0.,[]
  labels=self.layers[layer][pos];ids,count=np.unique(labels,return_counts=True);ok=[];hits=0
  for i in np.argsort(-count):
   key=int(ids[i])
   if key==0:continue
   t=self.m[key]
   if uids is not None and t['id'] not in uids:continue
   if cats and self.kind[key] not in [self.classes.get(c)for c in cats]:continue
   hits+=int(count[i]);ok.append(key)
  return hits/float(len(labels)),ok
 def plate(self,Z,file):
  lut=np.zeros((len(self.classes)+1,3),'uint8');lut[:]=[202,197,185]
  for key,t in self.classes.items():lut[t]={'lawn':[142,180,94],'green_est':[145,167,119],'planting':[86,137,91],'road':[65,76,85],'water':[56,135,163],'tree-ground':[120,145,95],'plaza':[225,219,201],'path':[228,218,193],'stone':[188,187,180],'red':[194,68,58],'ochre':[232,183,89],'court':[201,172,127],'dark':[114,120,110],'sport':[64,155,145]}.get(key,[199,195,182])
  lut[0]=[243,245,240]
  a=lut[self.cats];a[self.layers['arch']>0]=[119,125,135]
  cv2.imwrite(str(self.db.out/'lower.png'),a[:,:,::-1])
  a[self.layers['bridge']>0]=[249,180,68]
  for k,b in read(D/'crossings44.json')['records'].items():
   q=Z[k+'-D'];col=(46,45,44) if b['allow'] else (183,44,140)
   for poly in getparts(q):
    xy=np.array(poly.exterior.coords);xy=np.c_[(xy[:,0]-X)*S0,(Y-xy[:,1])*S0].astype('int32');cv2.polylines(a,[xy],True,col,2)
   x,y=q.centroid.coords[0];cv2.putText(a,k[-2:],(int((x-X)*S0+16),int((Y-y)*S0-20)),cv2.FONT_HERSHEY_DUPLEX,1.42,(24,43,56),3,cv2.LINE_AA)
  cv2.imwrite(str(file),a[:,:,::-1])
def audit(db,p,Z,br):
 O=obj(D);B=read(D/'building_profiles.json');actual=db.by;plants=db.read['plants'];tr=sh.points(np.array([t[2][:2] for t in plants if not t[4]]));tree=sh.STRtree(tr)
 a={};records=[];unknown='已实现但暂定';proxy='仅代理待升级';fail='存在错误';absent='缺失';na='有依据撤销或不适用';confirmed='已实现且符合确认属性'
 classes=dict(road=['road'],red=['red'],court=['court'],plaza=['stone','plaza','path','dark'],path=['stone','plaza','path','dark'],lawn=['lawn','green_est','planting'],green_est=['green_est','planting','lawn'],planting=['planting','lawn','green_est','tree-ground'],dark=['dark'],stone=['stone','plaza','path'],ochre=['ochre'],parking=['parking','road'],sport=['sport'],sports_field=['sport'],pool=['pool'],water=['water'])
 for k,t in O.items():
  kind=t['kind'];g=Z.get(k);parent=t.get('parent');obs=actual.get(k,[]);idx=[u['idx']+1 for u in obs];ratio=None;state=unknown;reason='重开可见，属性仍按来源分级。'
  if kind in ['bridge','deck']and (k in br or parent in br):
   tag=k if k in br else parent;r=br[tag];state=r['status'];idx=[u['idx']+1 for u in actual[tag]]
   reason='；'.join(r['errors']) if r['errors'] else ('西界暗带未证实，禁立实体' if tag.endswith('23')else '实际桥面、两端、侧缘及分层见 bridges.json')
  elif kind in ('inactive_reference','prior_level','pre_revision_reference','outside_axis','review_zone','edge_reference','enclosure_search','phase_change','vertical_relation','shore_relation')or (g is None and k.startswith('DOC-')):
   state=na;reason='来源约束或退役记录，未绑定独立实物'
  elif kind=='boundary'and k=='AOI':
   state=na;reason='工作区边界，不代表实体围墙'
  elif kind=='island'and g is not None:
   ratio,idx=p.cover(g,['lawn','planting','green_est','tree-ground','slope','red','path','stone','dark']);reason='独立核对岛面和下层红径，桥上另测。岸型暂定。'
   if ratio<.7:state=fail
  elif kind=='axis'and (t.get('properties',{}).get('reference_only')or k.startswith('RN-L')and '实绘面'in t.get('notes','')):
   mat=t['properties'].get('material');ratio,idx=p.cover(g,classes.get(mat,[]));state=na;reason='线路为交会参照，按实绘面和对应路口分别检查。原线位置投影保留。'
  elif k=='GN-E10':
   ratio,idx=p.cover(g,['lawn','green_est','planting']);reason='区域含会堂与廊下，草坪分瓣逐一另见 field.json。'
   if not idx:state=absent
  elif kind in ('stair_edge','quay') and (k.startswith('STEP-')or k in ('HY-Q1','HY-Q2','HY-Q3')):
   ratio,idx=p.cover(g.buffer(.66),[],uids={'DOCBANK-D','DOCBANK-D2'})
   state=(unknown if ratio>=.44 else proxy)if idx else absent;reason='临池台阶投影与水岸线比对，级高估计。' if idx else '未检出对应台阶面'
  elif k=='AC-E0-STAIR':
   idx=[v['idx']+1 for v in actual['E0']if '浅石阶'in v['role']]
   state=proxy if idx else absent;reason='会堂外圈浅阶已随 E0 迁入。弧形座阶全范围尚未核定。'
  elif k=='V44-E12-Q-bed':
   ratio,idx=p.cover(g,['stone'],uids={'V44-E12-Q'});state=unknown if idx else absent;reason='由坐阶、中央踏步和台板替代平铺，分级另见 field.json'
  elif k in ('HS-K01-BRIDGE-WALL-B','HS-K01-BRIDGE-WALL-L','NEW-K01-rail'):
   idx=[t0['idx']+1 for t0 in actual['HY-BR-10'] if '护墙'in t0['role']];state=unknown if idx else absent;reason='K01 双侧护墙随 HY-BR-10 分带；立缝节距估计。'
  elif k=='GATE-S':
   idx=[r['idx']+1 for r in actual['S-GATE']];state=unknown if idx else absent;reason='对应南入口整组 S-GATE。门控与路权未判断。'
  elif kind=='pavement_edge' and k.startswith('LIP-') and not idx:
   idx=[v['idx']+1 for v in actual['GR-'+k[4:]] if '路缘'in v['role']]
   state=proxy if idx else absent;reason='部分绿化界面有实体缘石，未逐段证实。' if idx else '保留二维共边，缺完整立面'
  elif kind in ['roof','foot','level','roof_step']and g is not None:
   uids={parent,k};uids.update(v['id'] for v in B.get(parent,{}).get('level_geometry',[]))
   ratio,idx=p.cover(g,[],'arch',uids)
   if not idx and actual.get(parent):
    idx=[t0['idx']+1 for t0 in actual[parent]if t0['lo'][0]<g.bounds[2]and t0['hi'][0]>g.bounds[0]and t0['lo'][1]<g.bounds[3]and t0['hi'][1]>g.bounds[1]]
    if idx:state=proxy;reason='存在同号可见外壳包围盒，顶投影被遮或缺少目标层，未确认为对应楼层。'
   if not idx:state=absent;reason='未见对应主体投影或缺立面'
   elif all(p.m[i]['layer'].startswith(('77','78','82','80')) for i in idx):state=proxy;reason='仅诊断体量、候选外形或支撑'
   else:reason='按同一户号与上部实物投影核对，跨层遮挡仍需截面'
  elif kind in ['canopy_cluster','tree_hint','vegetated']and g is not None:
   n=tree.query(g.buffer(1.25 if kind=='tree_hint'else .05),predicate='intersects')
   if len(n):
    idx=[u['idx']+1 for u in db.mo if u['id']==k and not u['hidden']][:4]if obs else []
    reason='实存树根 '+str(len(n))+'，示例 '+str([int(plants[j][0])for j in n[:4]])+'。落位和种类暂定。'
   else:
    ratio,idx=p.cover(g,classes['planting']);state=proxy if idx else absent;reason='仅检出种植地表或无逐株证据。没有独立树冠。'
  elif g is not None and (kind in classes or kind=='axis'):
   if kind=='axis':
    mode=t.get('properties',{}).get('mode');material=t.get('properties',{}).get('material')
    cats=classes.get(material,['road','parking']if mode in ['drive','motor','vehicle'] else ['plaza','stone','path','dark','red','court','road'])
   else:cats=classes[kind]
   ratio,idx=p.cover(g,cats)
   if k in ['V44-H34-GRASS','V44-H34-EAST','V44-H4-OCHRE','V44-H3-INNER']:
    state=confirmed if ratio>.945 else fail;reason='独立材质面，存在与类别确认。准确轮廓和标高仍属估计。'
    if k=='V44-H34-EAST':state=unknown
   elif not idx:state=absent;reason='真实表面未覆盖，可能是旧圈、遮挡或尚未施工'
   elif ratio<.65:state=fail;reason='同类表面覆盖不足，需复核受高层遮挡、退役和原判读边界的影响'
   else:reason='保存网格地表材质投影，未核通行权。'
  elif kind in ['obscured','hard_candidate','slope','bank_top','bank_section','water_trace']:
   state=proxy;reason='观测边界或未知地下表面，分类和断面待核'
   if g is not None:ratio,idx=p.cover(g,[])
  elif kind in ['underground_space','buried_utility','prior_level']:
   state=na;reason='本次只恢复外部可见构造'
  elif k=='BL-C18-stair':
   idx=[v['idx']+1 for v in actual['C18'] if '侧梯'in v['name']];reason='随整栋 C18 迁入，保留梯侧玻璃和外梯'
   if not idx:state=absent
  elif not idx and parent and parent in actual and g is not None:
   ratio,idx=p.cover(g,[],'arch',{parent})
   state=proxy if idx else absent;reason='关联主体有投影，但独立部件未逐一确证' if idx else '主体内未见独立对应部件'
  elif not idx:state=absent;reason='没有可见实物对应，待定位或尚未生成'
  elif all(p.m[i]['layer'].startswith(('77','78','82','80'))for i in idx):state=proxy;reason='仅见暂定代理层'
  if kind=='stair'and k.startswith(('BL-E12','V44-LIB')):reason='楼梯实际三线、转折、净空与门口复核另见 library.json'
  a[k]=dict(status=state,ratio=round(ratio,4)if ratio is not None else None,rows=idx[:12],reason=reason)
  records.append([k,t.get('name'),kind,state,a[k]['ratio'],reason,'|'.join(p.m[i]['name']for i in idx[:3]),t.get('source'),t.get('notes'),t.get('parent')])
 table(db.out/'objects.csv',['ID','地物','类别','实际状态','对应地表或建筑投影比例','原因与限制','保存件示例','来源','原始限制','关联'],records)
 dump(db.out/'coverage.json',a)
 return a
def run(ver,strict=True):
 db=Saved(ver);Z=geos(obj(D));br=checkbridges(db);stairs=inspect(db);p=Projection(db)
 pc=audit(db,p,Z,br);p.plate(Z,db.out/'ortho.png')
 errors=[k for k,r in br.items()if r.get('errors')];errors += [key for key,r in stairs.items()if r['missing']or r['jumps']or r['above']or r['barriers']]
 a=Z['V44-H34-GRASS'];ids=db.by['V44-H34-GRASS'];crop=db.area(limits(a,2),lambda u:u['lo'][2]<.80 and u['layer'][:2]not in ['60','61','62'])
 x,y,X0,Y0=a.bounds;q=np.array([(i,j)for i in np.arange(x+.12,X0,.19)for j in np.arange(y+.12,Y0,.19)if a.contains(Point(i,j))])
 h,labels=crop.top(q,-.095,.56)
 good=sum(int(m>=0 and db.mo[m]['id']=='V44-H34-GRASS'and any('lawn'in t for t in db.mo[m]['materials']))for m in labels)
 if not ids or good!=len(q)or pc['V44-H34-GRASS']['ratio']<.98:errors.append('V44-H34-GRASS')
 # Every retained historic component must have the actual saved vertex digest, material slot and visible placement.
 wanted=Counter((k,t[1],t[3])for k,r in read(D/'library43.json').items()for t in r['objects'])
 got=Counter((o['asset_id'],o['name'],o['signature'])for o in db.mo if o.get('asset_id')and not o['hidden'])
 if wanted!=got:errors.append('native43')
 for k,b in read(D/'building_profiles.json').items():
  keys=[k,b['foot_id'],b['roof_id']]+[g['id']for g in b.get('level_geometry',[])]
  if b['rule']!='marker'and not any(db.by[t]for t in keys):errors.append(k)
 for i in range(1,8):
  if not db.by['BL-E12-P'+str(i)]:errors.append('BL-E12-P'+str(i))
 from field44 import field
 errors+=field(db,p,Z,pc)
 for k,n in [('west',40),('east',41),('north',40),('narrow',42),('inside',90)]:
  if abs(stairs[k]['steps_observed']-n)>2:errors.append(k+' 踏面被遮挡或严重退化')
 if strict:
  assert sha(Path(db.read['file']))==db.read['sha']
  assert read(K/(ver+'_build.json'))['sha']==db.read['sha']
 out=dict(file=db.read['file'],sha=db.read['sha'],visible=len(got),bridges=sum(1 for k,r in br.items()if r['visible']),crossing_conflicts=errors,grass=dict(total=len(q),actual=good,area=a.area),scope='实际可见非隐藏三角面，平面步长0.25米。桥面沿三条纵线并向外查两端，楼梯以三条纵线核对。植被按根点。覆盖不足为复核项，不等于地物不存在。',scan=Counter(t['status']for t in pc.values()),passed_key_gate=not errors)
 dump(db.out/'result.json',out,True);print(out)
 if strict and errors:raise RuntimeError('V44 known-fact regression '+str(errors))
if __name__=='__main__':run(sys.argv[1], '--inspect'not in sys.argv)
