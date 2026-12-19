"""Masonry as physically separated components at the registered water edge; no copies of historic terrain."""
from meshes import *
def fixtures(book,G,Z,B,params,coast):
 tree,width,end,types,shell,wet=coast
 spec=read(D/'repairs44.json')
 ac=read(D/'recovered.json')['components']['lantern'];assert sha(ac['file'])==ac['sha256']
 pack=np.load(ac['file'])
 for k,points in spec['lamps'].items():
  for a,b in points:
   h=groundZ(np.array([[a,b]]),params)[0]
   v=pack['v']+np.array([a,b,h-.038])
   for i,m in enumerate(ac['material_keys']):
    f=pack['f'][pack['ma']==i];sel,inv=np.unique(f.ravel(),return_inverse=True)
    book.emit('46 拆用历史构件 / 灯位估计',k,'V27 锥灯 · 灯带推定 '+m,m,v[sel],inv.reshape(-1,3))
 # A physical curb is a stone edge, not a rectangular replacement for the canal. The existing Q1–3 seating edges remain.
 for key,reach in [('HY-Q0',1.6),('HY-Q4',1.7),('HY-Q5',2.1),('HY-Q6',1.8)]:
  path=Z[key];clip=path.buffer(reach,cap_style='flat')
  if key=='HY-Q5':clip=clip.difference(Z['V44-E12-Q'].buffer(1.04))
  group='23 临水石脚 / 线位有据 · 截面估计'
  for g in getparts(sh.line_merge(wet.intersection(clip)),'LineString'):
   if g.length<.54:continue
   a=np.asarray(g.coords);idx=tree.query(a)[1]
   d=np.diff(a,axis=0);norm=np.linalg.norm(d,axis=1);nrm=np.c_[-d[:,1],d[:,0]]/np.maximum(norm[:,None],1e-9)
   n=np.vstack([nrm[0],(nrm[:-1]+nrm[1:])*.5,nrm[-1]])
   if G['water'].contains(Point(a[len(a)//2]+n[len(a)//2]*.14)):n=-n
   z=np.minimum(end[idx],-1.8);m=len(a);j=np.arange(m-1)
   # Segment heights keyed to the same wet-edge vertices as the adjacent terrain.
   def section(name,mat,u,v,lo,hi):
    xy=np.vstack([np.c_[a+n*s,np.broadcast_to(hh,m)] for s,hh in [(u,lo),(v,lo),(v,hi),(u,hi)]])
    face=[np.c_[j+c*m,j+((c+1)%4)*m,j+1+((c+1)%4)*m,j+1+c*m]for c in range(4)]
    face.append(np.array([[0,m,2*m,3*m],[m-1,4*m-1,3*m-1,2*m-1]]))
    book.emit(group,key,name,mat,xy,np.vstack(face))
   section('水际勒脚','concrete',-.06,.204,-3.21,z+.016)
   section('整石压顶','stone',-.096,.256,z-.025,z+.137)
   section('迎水倒角线','limestone',-.103,-.063,z+.061,z+.126)
   length=np.r_[0,np.cumsum(norm)]
   for s in np.arange(1.33,g.length-.14,1.33):
    i=min(np.searchsorted(length,s),m-1);u=np.array(g.interpolate(s).coords[0])
    hh=np.interp(s,length,z)+.139
    book.seg(group,key,'压顶分缝','seam',(*list(u-n[i]*.09),hh),(*list(u+n[i]*.24),hh),.011,.005)
 # Finish the road surface at mixed-grade crossings and pavement seams.
 for key in ['SF-T23','SF-S20']:
  g=Z[key]
  for l in getparts(g.boundary,'LineString'):
   pts=sh.get_coordinates(sh.segmentize(l,.9));j=np.arange(len(pts)-1)
   d=np.diff(pts,axis=0);norm=np.linalg.norm(d,axis=1)
   for i in j[(abs(d[:,0])>.85*norm)&(norm>.08)]:
    z=groundZ(pts[i:i+2],params)
    book.seg('14 石材嵌边与分格',key,'铺面嵌边','curb',(*pts[i],z[0]+.006),(*pts[i+1],z[1]+.006),.067,.012)
 # Only on the photographed red gate strip. Leave the asphalt junction discontinuity near W2.
 x,y,X,Y=Z['SF-S20'].bounds
 for a in np.arange(x+.61,X-.12,1.22):
  s=LineString([(a,y-.4),(a,Y+.4)]).intersection(Z['SF-S20'])
  for part in getparts(s,'LineString'):
   p=np.asarray(part.coords);z=groundZ(p,params)
   if part.length>.28:book.seg('14 石材嵌边与分格','SF-S20','红带收缩缝 · 间距估计','seam',(*p[0],z[0]+.003),(*p[-1],z[-1]+.003),.011,.006)
