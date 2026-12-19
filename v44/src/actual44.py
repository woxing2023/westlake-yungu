"""No drawing or building imports. All triangles and visible material names come from read44 on the reopened project."""
from core import *
class Saved:
 def __init__(self,ver):
  self.ver=ver;self.out=K/ver;self.read=read(self.out/'read.json');self.mo=self.read['mesh']
  self.v=np.memmap(self.out/'v.bin',dtype='<f',mode='r').reshape(-1,3);self.f=np.memmap(self.out/'f.bin',dtype='<i',mode='r').reshape(-1,3)
  self.by=defaultdict(list)
  for i,t in enumerate(self.mo):
   t['idx']=i
   if not t['hidden']and 'vo'in t:self.by[t['id']].append(t)
 def vf(self,t):
  return self.v[t['vo']:t['vo']+t['n']],self.f[t['fo']:t['fo']+t['tri']]
 def tiles(self,rect,pred):
  x,y,X,Y=rect
  for t in self.mo:
   if t['hidden'] or 'vo'not in t or not pred(t):continue
   a,b,z=t['lo'];u,v,w=t['hi']
   if x>u or y>v or X<a or Y<b:continue
   a,f=self.vf(t);tri=a[f]
   if len(tri):
    if len(tri)>500:
     j=tri[:,:,0];k=tri[:,:,1]
     keep=(j.min(1)<=X)&(j.max(1)>=x)&(k.min(1)<=Y)&(k.max(1)>=y)
     tri=tri[keep]
    if len(tri):yield t,tri
 def area(self,rect,pred=lambda t:True):
  return Local(list(self.tiles(rect,pred)),self)
class Local:
 def __init__(self,things,scene):
  self.db=scene;tri=[];labs=[]
  for t,a in things:
   tri.append(a);labs.append(np.full(len(a),t['idx'],int))
  self.T=np.vstack(tri).astype(float)if tri else np.empty((0,3,3))
  self.ids=np.concatenate(labs)if labs else np.empty(0,int)
  b=self.T[:,1:]-self.T[:,0,None,:];n=np.cross(b[:,0],b[:,1]);ok=abs(n[:,2])>1e-10
  self.polys=sh.polygons(self.T[ok,:,:2]);self.ix=np.where(ok)[0];self.norm=n
  self.tree=sh.STRtree(self.polys)
 def sample(self,p):
  p=np.asarray(p).reshape(-1,2);a,b=self.tree.query(sh.points(p),predicate='intersects')
  i=self.ix[b];q=self.T[i,0,:];n=self.norm[i]
  z=q[:,2]-((p[a]-q[:,:2])*n[:,:2]).sum(1)/n[:,2]
  return a,z,self.ids[i],i
 def top(self,p,zmin=-np.inf,zmax=np.inf,allow=None,lowest=False):
  a,z,o,i=self.sample(p);keep=(z>=zmin)&(z<=zmax)
  if allow is not None:keep &=np.isin(o,allow)
  b=np.full(len(p),np.inf if lowest else -np.inf);f=np.minimum if lowest else np.maximum
  f.at(b,a[keep],z[keep]);where=keep&(abs(z-b[a])<.00001);labels=np.full(len(p),-1,int);labels[a[where]]=o[where];b[~np.isfinite(b)]=np.nan
  return b,labels
 def at(self,x,y):
  a,z,idx,i=self.sample([[x,y]])
  return sorted(set((round(float(h),3),self.db.mo[o]['id'],self.db.mo[o]['role'][:20])for h,o in zip(z,idx)))
def isground(t):
 return (t['id']in ('SF-S20','SF-T07W','SF-T23')and '平交与铺面'in t['role']) or ('接岸翼板' in t['role']) or (t['id'].startswith('GR-') and not any(a in t['role']for a in ['缝','路缘','栏','反光','侧石','压线'])) or t['id']in ['V41-P-I13N','V41-P-I13S','V41-I2-GARDEN','V41-SPORT-BED','V42-APRON','V42-OVAL','NEW-C17-stairs']
def limits(g,pad):return box(*g.bounds).buffer(pad).bounds
def station(a,u):
 u=np.array(u,float);d=a.length
 pts=lambda t:sh.get_coordinates(sh.line_interpolate_point(a,np.clip(t,0,d)))
 p=pts(u);cl=np.clip(u,0,d);v=pts(cl+.41)-pts(cl-.41);v/=np.linalg.norm(v,axis=1)[:,None]
 p+=v*(u-np.clip(u,0,d))[:,None]
 return p,np.c_[-v[:,1],v[:,0]]
def sky(db,Z,o,refs,k,t):
 a=Z[k];w=t.get('assembled_width_m')or 0;L=a.length
 ids=db.by[k];declared=t['allow'];vis=[m for m in ids if m['tri']>0]
 if not declared:return dict(key=k,visible=len(vis),status='存在性冲突，保留不成桥'if not vis else'存在错误',errors=[] if not vis else['未证跨越被实体化'])
 rec=dict(key=k,visible=len(vis),errors=[],warnings=[])
 if not vis:rec.update(status='缺失',errors=['没有可见三角面，隐藏标记不算桥面']);return rec
 pack=db.area(limits(a,w+3),lambda m:m['id']==k or isground(m))
 # All structural deck faces, plus the bearing-to-landing transition. Exclude rails, planter tops, and supports.
 deck=[m['idx']for m in ids if any(s in m['role'] for s in ['行走面','分带铺装','铺装','分带面','桥面与梁底','桥面示意','桥面板','桥面主','桥面分','踏步','路面','面层','桥面 ·','桥面 /','顶部','板面','箱梁顶','结构板','箱梁顶面','桥面'])and not any(s in m['role']for s in ['伸缩','立缝','接头'])]
 structure=[m['idx']for m in ids if any(s in m['role']for s in ['梁','承','桥腹','支座','桥台','结构板','支墩','底板','V38 箱梁'])]
 guard=[m['idx']for m in ids if any(s in m['role']for s in ['立柱','原栏','原构架','护墙','栏','扶手','边墙'])]
 ground=[m['idx']for m in db.mo if isground(m)and m['id']not in ('GR-water','GR-pool')];water=[m['idx']for m in db.by['GR-water']]
 if not deck:rec['errors'].append('未找到可用面层')
 if not structure:rec['errors'].append('没有可辨承托或梁体')
 if not guard:rec['errors'].append('缺少侧缘或围护')
 d=np.linspace(.20,L-.20,round(L/.34)+2);p,n=station(a,d)
 widths=[-.34,0,.34];q=np.vstack([p+i*w*n for i in widths])
 height,labels=pack.top(q,-.25,4.99,deck);g,ground_ids=pack.top(q,-2.98,4.6,ground);wet,_=pack.top(q,-5.,-.3,water)
 top=height.reshape(3,-1)
 rec.update(surface_parts=len(deck),beam_parts=len(structure),guard_parts=len(guard),missing_by_lane=np.isnan(top).sum(1).tolist(),covered_by_ground=int((g>height+.045).sum()),over_water=int(np.isfinite(wet).sum()))
 if np.isnan(top).any():rec['errors'].append('桥面纵向断点或宽度不足')
 if (g>height+.045).any():rec['errors'].append('被地表反压')
 if not np.isfinite(wet).any():rec['warnings'].append('实际水面未检出')
 # Head transects: both the first centre section and the last on-land section must be physical. Also report the actual end materials.
 ends=[]
 for u,sign in [(0,1),(L,-1)]:
  out,v0=station(a,[u-sign*.18,u+sign*.18])
  q=np.stack([out+i*w*v0 for i in [-.28,0,.28]])
  g1,l1=pack.top(q[:,0],-2.95,3.5,ground);d1,l2=pack.top(q[:,1],-.2,4.5,deck)
  dz=abs(d1-g1);ends.append(dict(levels=np.round(np.c_[g1,d1],3).tolist(),surfaces=[db.mo[i]['id']if i>=0 else None for i in l1],peak_delta=round(float(np.nanmax(dz)),3)if np.isfinite(dz).any()else None))
  if not np.isfinite(dz).all()or (dz>.19).any():rec['errors'].append('桥头缺岸面或竖向错接')
 # Read the outer end of each approach independently of the wing plate. The flanks can return to a planted verge.
 lengths={5:[1.9,2.85],7:[1.9,1.9],19:[0,3.18],20:[3.73,1.9]}.get(int(k[-2:]),[0,0])
 for j,ext in enumerate(lengths):
  u,sign=(0,1)if not j else(L,-1)
  pt,nr=station(a,[u-sign*(ext+.14),u-sign*(ext+.42)])
  xy=np.vstack([pt+nr*w*r for r in [-.095,0,.095]])
  z,gnd=pack.top(xy,-2.95,3.5,[i for i in ground if db.mo[i]['id']!=k]);tags=[db.mo[o]['id']if o>=0 else ''for o in gnd]
  target=ends[j]['levels'][1][1]
  dz=np.abs(z-target)
  ends[j].update(extension=ext,far_ids=tags,far_delta=round(float(np.nanmax(dz)),3)if np.isfinite(dz).any()else None)
  if not np.isfinite(z).all()or(dz>.205).any()or not all(tags[i]in ['GR-road','GR-red','GR-plaza','GR-path','GR-dark','GR-stone','GR-court','SF-T07W','V42-APRON']for i in (2,3)):rec['errors'].append('引段之外未落到岸上既有通行面')
 # Ignore mortar beds when checking for the sculpted steps of W1. Check the actual elevation at each station against the flanks.
 if k=='HY-BR-19':
  pos,lat=station(a,np.arange(.22,L-.21,.072));levels=[]
  for side in [-.312,0,.312]:
   h0,_=pack.top(pos+lat*side*w,-.8,5.8,[m['idx']for m in ids]);levels.append(h0)
  u=np.diff(levels[1]);rec['central_steps']=dict(up=int((u>.07).sum()),down=int((u<-.07).sum()),separation=round(float(np.nanmax(levels[1]-levels[0])),3),peak_step=round(float(np.nanmax(np.abs(u))),3))
  if not np.isfinite(levels).all() or np.sum(abs(u)>.07)<30 or np.max(abs(u))>.215 or np.max(levels[1]-levels[0])<1.5:rec['errors'].append('中部踏步或两侧通道退化')
 # Structural support and ornament must remain as distinct material-bearing objects.
 protected={'18':['桥墩及横隔梁','原栏杆 4299','行走面 4300','花箱 4298','花箱 4358'],'11':['白肋拱脚与斜腹杆','连续扶手和五道栏杆','V38 支承','V38 行走面'],'12':['V34 横向承重','V34 银色栏板','V38 行走面','侧向石铺板'],'19':['原构架 4475','行走面 4477','花箱'],'13':['原栏杆 4419','行走面 4421','支承 4418'],'17':['原栏杆 4410','支承 4408','行走面 4412'],'03':['V38 支承','白色护墙','桥面板'],'04':['V38 支承','白色护墙','桥面板'],'10':['V38 支承','弧形护墙','桥面板']}
 rec['retained']={z:sum(m['tri']for m in ids if z in m['role']and m['materials'])for z in protected.get(k[-2:],[])}
 for z,num in rec['retained'].items():
  if not num:rec['errors'].append('关键结构或原构件缺少 '+z)
 rec['ends']=ends
 if k in refs:
  xx=refs[k];r=Z[xx['a']if xx['a']!=k else xx['b']];s0=r.project(shape(xx['point_a']))
  t0=np.arange(s0-w*.85,s0+w*.85,.22);p,m0=station(r,t0)
  q=np.vstack([p+d*m0 for d in [-1.13,-.53,0,.53,1.13]])
  lane=[m['idx']for m in db.by['GR-red']];z,_=pack.top(q,-2.98,1.5,lane)
  lo,_=pack.top(q,-3.51,5.,[m['idx']for m in ids],True)
  hit=np.isfinite(lo);clearance=lo[hit]-z[hit];good=np.isfinite(clearance)
  rec['lower']=dict(samples=int(hit.sum()),missing_red=int((~good).sum()),gap_min_m=round(float(clearance[good].min()),3)if good.any()else None,coord=shape(xx['point_a']).coords[0],blocked=xx['blocked'])
  if not good.any()or not good.all()or np.nanmin(clearance)<1.92 or not xx['blocked']:rec['errors'].append('桥下跑道净空或分层异常')
 rec['status']='存在错误' if rec['errors']else'已实现但暂定'
 return rec
def checkbridges(db):
 Z=geos(obj(D));q=read(D/'crossings44.json')['records'];net=read(D/'network.json')
 refs={next(i for i in [v['a'],v['b']]if i.startswith('HY-BR-')):v for v in net['junctions']if v['relation']=='grade_separated'}
 result={}
 for k in sorted(q):
  r=sky(db,Z,None,refs,k,q[k]);result[k]=r
  if r.get('errors')or r.get('lower'):print(k,r['errors'],r.get('missing_by_lane'),[p['peak_delta']for p in r.get('ends',[])],r.get('covered_by_ground'),r.get('lower'),flush=True)
 def fix(a):
  if type(a)==dict:return {k:fix(v)for k,v in a.items()}
  if type(a)==list:return [fix(v)for v in a]
  return None if type(a)==float and not np.isfinite(a)else a
 dump(db.out/'bridges.json',fix(result),True);return result
if __name__=='__main__':
 for ver in sys.argv[1:]:checkbridges(Saved(ver))
