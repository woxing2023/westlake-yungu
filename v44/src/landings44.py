"""Read walkable surfaces and the envelope above them from the saved library. No synthetic heights enter the actual side."""
from actual44 import *
def routes():
 # Stated site route and V37 photomodel. Heights by re-registered library landing levels.
 h=[.018,5.996,11.668,16.368,21.068,25.668]
 y=-52.83;x=-391.732;N=-40.8046
 specs={
  'west':[(-445.5,y,.015),(-444.49,y,h[0]),(-423.49,y,h[1]),(-419.6,y,h[1]),(-419.6,N,h[1]),(-414.25,N,h[1])],
  'east':[(-355.72,-58.36,0),(-355.72,-57.57,.02),(-355.72,-35.60,5.99),(-355.72,-35.32,6.01),(-355.72,-18.93455,6.01),(-363.3,-18.93455,6.01)],
  'north':[(-361.12,21.9,0),(-361.12,19.99,.02),(-361.12,-2.01,6.01),(-361.12,-5.45,6.01),(-355.72,-5.45,6.01)],
  'threshold':[(-363.3,-18.93455,6.01),(-367.41,-18.93455,6.01),(-375.3,-18.93455,6.01),(-377.59,-19.68,6.0),(-378.69,-21.83,6.0)],
  'narrow':[],
  'turn':[(x,N,h[2]),(x,-34.9,h[2]),(x,-30.35,h[2]),(x,-27.21,h[2])],
  'inside':[]}
 for j in range(3):
  s=-414.252+j*7.65;specs['narrow'] += [(s,N,h[1]+j*(h[2]-h[1])/3),(s+5.98,N,h[1]+(j+1)*(h[2]-h[1])/3)]
  a=-27.21455+14.55*j;lo,hi=h[j+2:j+4]
  specs['inside'] += [(x,a,lo),(x,a+5.43,(lo+hi)/2),(x,a+6.88,(lo+hi)/2),(x,a+12.31,hi)]
 specs['narrow'].append((x,N,h[2]));specs['inside']+=[(x,16.0,25.668),(-398.,16.,25.668)]
 return specs
def inspect(db):
 p=db.area((-454,-66,-340,31),lambda t:t['id'].startswith(('BL-E12','V44-LIB','E12'))or isground(t))
 out={}
 for key,pts in routes().items():
  grid=[];lateral=[-.47,0,.47]if key!='inside'else [-.39,0,.39]
  for a,b in zip(pts,pts[1:]):
   a,b=np.array(a),np.array(b);d=b-a;L=np.linalg.norm(d[:2]);t=np.arange(0,L,.091)/L
   normal=np.array([-d[1],d[0],0])/L
   grid.append(a+t[None,:,None]*d+np.array(lateral)[:,None,None]*normal)
  v=np.concatenate(grid,1);n,q,_=v.shape;v=v.reshape(-1,3);a,z,m,i=p.sample(v[:,:2]);delta=abs(z-v[a,2])
  best=np.full(len(v),np.inf);np.minimum.at(best,a,delta)
  choice=delta<=.265;est=np.full(len(v),-np.inf);np.maximum.at(est,a[choice],z[choice]);est[~np.isfinite(est)]=np.nan
  bad=np.where((~np.isfinite(est))|(best>.265))[0]
  overhead=(z-est[a]>.26)&(z-est[a]<1.92)
  overlap=a[overhead];skips=np.where(abs(np.diff(est.reshape(n,q),axis=1))>.23)
  def pos(j):return np.round(v[j,:],2).tolist()
  def groups(ids):
   if not len(ids):return []
   pos0=np.unique(ids%q);runs=np.split(pos0,np.where(np.diff(pos0)>1)[0]+1)
   return [[pos(r[0]+q),pos(r[-1]+q)]for r in runs[:8]]
  # transverse obstruction query for vertical surfaces (glass panels, closing caps, dividers)
  r=LineString(v[q:2*q,:2]);tt=p.T;w=abs(p.norm[:,2])<1.e-9
  lo=tt[:,:,2].min(1);hi=tt[:,:,2].max(1)
  ids=np.nonzero(w&(hi-lo>.31))[0];poly=sh.linestrings(np.concatenate([tt[ids,:,:2],tt[ids,0:1,:2]],axis=1))
  hit=sh.intersects(poly,r)
  pp=sh.get_coordinates(sh.intersection(poly[hit],r),return_index=True)
  blocks=[]
  if len(pp[0]):
   from scipy.spatial import cKDTree
   ix=cKDTree(v[q:2*q,:2]).query(pp[0])[1]+q;faces=ids[hit][pp[1]]
   for ind,fa in zip(ix,faces):
    tri0=tt[fa];posxy=v[ind,:2]
    if hi[fa]-est[ind]>.39 and lo[fa]-est[ind]<1.76:
     seg=tri0[:,:2];d=seg[:,None,:]-seg[None,:,:];ii,jj=np.unravel_index((d*d).sum(2).argmax(),(3,3));u=d[ii,jj]
     if np.linalg.norm(u)<.001:continue
     tt0=(seg-posxy)@u;zz=[]
     for k,l in [(0,1),(1,2),(2,0)]:
      if tt0[k]*tt0[l]<=0 and abs(tt0[k]-tt0[l])>1e-7:zz.append(float(tri0[k,2]+(tri0[l,2]-tri0[k,2])*(tt0[k]/(tt0[k]-tt0[l]))))
     if not zz or min(zz)>est[ind]+1.76 or max(zz)<est[ind]+.39:continue
     obj=db.mo[p.ids[fa]];pair=[pos(ind),obj['name']]
     if pair not in blocks:blocks.append(pair)
  ob=Counter(db.mo[j]['name']for j in m[overhead])
  rec=out[key]=dict(lines=n,missing=len(bad),above=len(set(overlap)),jumps=len(skips[0]),gaps=groups(bad),conflicts=groups(overlap),jumps_at=groups(skips[1]),geometry=ob.most_common(5),barriers=blocks[:10],steps_observed=int((np.diff(est.reshape(n,q)[1])>.075).sum()))
  print(key,len(bad),len(set(overlap)),len(skips[0]),len(blocks),'first',rec['gaps'][:1],ob.most_common(2),blocks[:1],flush=True)
 dump(db.out/'library.json',out,True)
 return out
if __name__=='__main__':inspect(Saved(sys.argv[1]))

