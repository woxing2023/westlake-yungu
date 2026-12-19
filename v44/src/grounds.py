"""Generate hardscape from shared V41 boundaries, without overwriting levels or extending ways."""
from massing import *
from shapely.ops import substring
def assets(book,G,O,Z,params):
 height=lambda x:groundZ(x,params)
 cut=sh.union_all([Z[k].buffer(.5)for k in Z if k.startswith('HY-BR-')and k.endswith('-D')])
 def at(dz):return lambda v:height(v)+dz
 # Solid curb with a narrow chamfer. Only green interfaces above the bank break qualify.
 green=sh.union_all([G['planting'],G['lawn'],G['green_est']])
 for kind,width,hh in [('road',.156,.115),('parking',.145,.095),('path',.09,.033),('plaza',.087,.028),('red',.079,.024)]:
  touch=sh.line_merge(G[kind].boundary.intersection(green.boundary).difference(cut))
  if touch.is_empty:continue
  # Skip sliver remnants; do not extrude milling artefacts as curbs.
  sh.prepare(green)
  for seq in getparts(touch,'LineString'):
   if seq.length<1.25:continue
   cp=seq.interpolate(.5,normalized=True)
   if green.intersection(cp.buffer(.14,quad_segs=4)).area<.009:continue
   pts=sh.get_coordinates(sh.segmentize(seq.simplify(.04),1.35));d=np.diff(pts,axis=0)
   if len(d)==0:continue
   nrm=np.c_[-d[:,1],d[:,0]];nrm/=np.maximum(1e-6,np.linalg.norm(nrm,axis=1))[:,None]
   vec=np.vstack([nrm[0],(nrm[1:]+nrm[:-1])*.5,nrm[-1]])
   vec/=np.maximum(.75,np.linalg.norm(vec,axis=1))[:,None]
   if np.linalg.norm(pts[0]-pts[-1])<.001:vec[0]=vec[-1]=(nrm[0]+nrm[-1])*.5
   runs=np.r_[0,np.cumsum(np.linalg.norm(d,axis=1))]
   rise=np.minimum(np.minimum(runs,runs[-1]-runs)/.42,1)*hh if np.linalg.norm(pts[0]-pts[-1])>.01 else np.full(len(pts),hh)
   n=len(pts);j=np.arange(n-1)
   section=[(-width*.5,-.027),(-width*.5,rise-.011),(-width*.5+.014,rise),(width*.5-.014,rise),(width*.5,rise-.011),(width*.5,-.027)]
   v=np.vstack([np.c_[pts+off*vec,height(pts)+dz] for off,dz in section])
   faces=np.vstack([np.c_[j,j+1,j+1+n,j+n]+i*n for i in range(5)])
   book.emit('14 实景界面 · 路缘估高','GR-'+kind,'双斜边路缘 · 端部降坡','curb',v,faces)
 def paint(id,geom,tint='yellow',desc='实景样式 · 间距估计'):
  if geom.is_empty:return
  book.plate('15 标线 · 位置有据尺寸推定',id,desc,tint,clean(geom),at(.011),step=1.1)
 def hatch(id,poly,step=1.43):
  x,y,X,Y=poly.bounds;W=X-x;H=Y-y
  segs=[poly.boundary.buffer(.065)]
  for s in (-1,1):
   for start in np.arange(y-W-1,Y+W,step):
    q=LineString([(x,start),(X,start+s*W)]).buffer(.048)
    if q.intersects(poly):segs.append(q.intersection(poly))
  paint(id,sh.union_all(segs),'yellow','网格 · 37f / 38f 图案估计')
 road=G['road'];sh.prepare(road)
 for i in range(6):
  id='FAC-Y'+str(i);p=Z[id]
  if p.intersection(road).area>p.area*.92:hatch(id,p.intersection(road))
 for i in ['FAC-M0','FAC-M2']:
  p=Z[i];u,v=np.asarray(p.coords)[[0,-1]];n=(v-u)/p.length;d=np.array([-n[1],n[0]])
  ps=[]
  for x in np.arange(.2,p.length,.63):
   c=u+n*x;ps.append(LineString([c-1.58*d,c+1.58*d]).buffer(.17,cap_style='flat'))
  paint(i,sh.union_all(ps).intersection(road),'stripe','白色斑马样段 · 端位待核')
 p=Z['FAC-M1']
 for j in range(2):
  q=[substring(p,x,min(x+.47,p.length))for x in np.arange(.47*j,p.length,.94)]
  if q:book.plate('15 标线 · 位置有据尺寸推定','FAC-M1','黑黄减速带推定','black'if j else 'yellow',sh.union_all(q).buffer(.175,cap_style='flat').intersection(road),.052,0)
 # Where photographs show continuous yellow edges, stay inside the actual asphalt. Never draw across green or over junction mouths.
 spec=read(D/'streets.json')
 for id,settings in spec['linework'].items():
  axis=Z[id];lane=O[id]['properties']['width_prior_m'];scope=axis.buffer(lane*.78,quad_segs=3,cap_style='flat')
  parts=road.intersection(scope).difference(cut)
  edge=clean(road.intersection(scope.buffer(2))).buffer(-.18,quad_segs=4).boundary.intersection(scope)
  near=axis.buffer(lane*.33,cap_style='square')
  linework=clean(edge.difference(near).buffer(.06,cap_style='flat',quad_segs=3))
  paint(id,linework.intersection(parts),'yellow','黄边 · '+settings['source'])
  if settings.get('center'):
   strokes=[substring(axis,s,min(s+2.9,axis.length)).buffer(.069,cap_style='flat',quad_segs=2)for s in np.arange(2,axis.length,6.25)]
   holes=sh.union_all([Z[k].buffer(.25)for k in Z if k.startswith('FAC-Y')])
   paint(id,sh.union_all(strokes).intersection(parts).difference(holes.union(Z['V41-X38'].buffer(1.9))),'yellow','间断中线 · 37f 38l')
 axis=Z['V41-X38'];xx=axis.coords[0][0]
 slots=[box(xx-1.38,y,xx+1.38,y+.285) for y in np.arange(43.2,49.1,.535)]
 paint('V41-X38',sh.union_all(slots).intersection(road),'stripe','37f 西向街口过街标线')
 # Forecourt guard anchored to the independent rim line, retaining the H5 void.
 lyr='17 H5 · 栏板与树池';key='HS-H5-SUNKEN-GUARD'
 for u,v in zip(list(Z[key].coords),list(Z[key].coords)[1:]):
  p,q=np.array(u),np.array(v);n=math.ceil(np.linalg.norm(p-q)/1.52)
  for j in range(n+1):
   xy=p+(q-p)*j/n
   book.seg(lyr,key,'玻璃分缝与立柱 · 43f','frame',(*xy,.042),(*xy,1.105),.043)
  for z,w,ma in [(1.1,.074,'silver'),(.067,.139,'stone')]:book.seg(lyr,key,'压顶和挡脚',ma,(*p,z),(*q,z),w)
 for i in range(1,6):
  id=f'FAC-H5-P{i}';p=Z[id];book.plate(lyr,id,'方池边石','stone',p.difference(p.buffer(-.085,join_style='mitre')),.048,-.01)
  book.plate(lyr,id,'可见植床 · 树干位置推定','mulch',p.buffer(-.085,join_style='mitre'),.02)
 border=Z['V41-Y43'].boundary.buffer(.05)
 paint('V41-Y43',border,'yellow','仅刻画可见外边 · 不造文字')
 # Luminaires. Projection of bases is independent of height and head diameter.
 for id,ref in spec['lamps'].items():
  for x,y,h,r in ref['value']:
   z=height(np.array([[x,y]]))[0]
   for a,b,s,m in [(.0,.22,.098,'steel'),(.20,h-.29,.051,'metal'),(h-.29,h-.2,.103,'metal'),(h-.20,h-.055,r*.74,'lamp'),(h-.055,h,r,'steel')]:
    tube(book,'18 庭院照明 · 数量及杆高估计',id,'浅盘灯 · '+ref['source'],m,x,y,s,z+a,z+b,12)
def configure():
 cfg=dict(linework={k:dict(center=k.startswith('RN-ER'),source='37f / 38l' if k.startswith('RN-ER')else'66f / 北岸66') for k in ['RN-ER02','RN-ER03','RN-NR04','RN-NR06']},
  lamps={'FAC-L2':dict(source='43r',value=[[14,-.79,3.34,.246],[26.83,-1.35,3.38,.246],[57.89,8.37,3.36,.24],[30.68,-16.50,3.32,.25],[7.6,10.63,3.38,.24]])},
  references='SAT25 / FAC-Y0…5 斜交样区及 FAC-M0/1/2 样线；37f 东路、38f/l/r、66 两临河弯路可见黄边。推测沿同一街段延伸，非实测交通标识。43 站立面黄线与庭院灯。',curb='车行与种植相接处 0.156×0.115 米，停车和步道分级降低。几何共边，规格、倒角和收口均估计。')
 dump(D/'streets.json',cfg,True)
if __name__=='__main__':configure()
