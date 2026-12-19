"""Re-register the split library waterfront. Keep the current waterline and do not import the Studio landscape."""
from meshes import *
@lru_cache(None)
def record():return read(D/'shore44.json')
def terrain(uv,base):
 # Lower adjoining soil around the seating steps. Everywhere else use the same ENU field and measured water mask.
 x,y=uv.T;hit=(x>-462)&(x<-339)&(y>48)&(y<74)
 if not hit.any():return base
 g=record()['quay'];rows=g['rows']
 margin=np.interp(y,[r[2]for r in rows]+[59.31],[r[0]for r in rows]+[-390.61])
 end=np.interp(y,[r[2]for r in rows]+[59.31],[r[1]for r in rows]+[-386.07])
 mix=np.clip(1-np.maximum(np.maximum(margin-x,x-end),0)/8.,0.,1.)
 h=np.clip((y-48.16)/11.15,0,1)
 lip=(x>-405)&(x<-383)&(y>59.3);mix=np.where(lip,np.maximum(mix,np.clip((np.minimum(x+405,-383-x))/3,0,1)),mix)
 target=-1.86*h
 return np.where(hit,np.minimum(base,target*mix),base)
def add(book,Z,G,params):
 info=record();spec=info['quay'];key='V44-E12-Q';ap='V44-E12-TILES'
 layer='23 馆北岸台 / V37.1 坐阶与下行'
 ref=read(D/'surfaces44.json')['index']
 def native(i,key,label):
  t=info['archive'][str(i)];assert sha(t['file'])==t['sha']
  a=np.load(t['file']);v=a['v'].astype(float);f=a['f'];ma=a['ma'];mats=a['mats']
  if i in (1654,1667):
   # V37.1 packed several plazas into these meshes. Recover the northern paving and matching frames only.
   test=(v[f,1].min(1)>232.6);f=f[test];ma=ma[test]
  if i==1639:
   # V37 used pitch*(r+.5) for the two central nosings; for the second one this put it a half-pitch too far north.
   # Keep the moulded profiles, re-station the second nose and its two anti-slip strips to the physical tread edge.
   blocks=v.reshape(-1,8,3)
   center=(blocks[:,:,0].min(1)>-85.12)&(blocks[:,:,0].max(1)<-80.36)&(np.ptp(blocks[:,:,0],axis=1)>4)
   assert center.sum()==36
   for bx in np.where(center)[0].reshape(6,6)[:,3:6].ravel():blocks[bx,:,1]-=spec['nose_return_m']
  x=v[:,0].copy();y=v[:,1].copy()
  v[:,0]=np.interp(x,spec['oldX'],spec['newX'])
  v[:,1]=np.interp(y,spec['oldY'],spec['newY'])
  if 1640<=i<=1652:
   # Preserve crown proportions even when the surveyed facade axis has moved.
   cx=float(x.mean());cy=float(y.mean())
   v[:,0]=x+(np.interp(cx,spec['oldX'],spec['newX'])-cx);v[:,1]=y+(np.interp(cy,spec['oldY'],spec['newY'])-cy)
  v[:,2]-=spec['oldZ']
  if i==1639:v[:,2]=np.maximum(v[:,2],-3.49)
  if i==1654:v[:,2]+=.004
  for j,m in enumerate(mats):
   f0=f[ma==j]
   if not len(f0):continue
   idx,inv=np.unique(f0.ravel(),return_inverse=True)
   name=str(m);token='@'+ref[name] if name in ref else ('silver' if i==1597 else 'dark'if i==1527 else 'steel')
   if 1640<=i<=1652 and name not in ref:
    base='24 · 林木 leaf'+str(6+j%3)+'.001'
    token='@'+ref[base]
   book.emit(layer,key,label+' · '+str(i)+' / '+str(j),token,v[idx],inv.reshape(-1,3))
 for n in (1639,1597):native(n,key,'馆北踏面、石鼻、折台桩' if n==1639 else'原下行扶手与折台端栏')
 for n in (1638,1654,1667,1526,1527,*range(1640,1653)):
  native(n,ap,'北廊植栽' if 1640<=n<=1652 or n==1638 else '沿街拼带与花池')
 for j,(l,r,y,Y) in enumerate(spec['rows']):
  top=-.31*(j+1)
  for lo,hi in [(l,-390.61),(-386.07,r)]:book.plate(layer,key,'坐阶翼台承托 · '+str(j+1),'limestone',box(lo,y,hi,Y),top,-3.085)
  for t in [0,1]:
   h=-(2*j+t+1)*.155;sy=y+t*(Y-y)*.5;ey=y+(t+1)*(Y-y)*.5
   book.plate(layer,key,'中央下行踏面 · '+str(2*j+t+1),'stone',box(-390.61,sy,-386.07,ey),h,-3.086)
 platform=shape(spec['platform'])
 book.plate(layer,key,'临水转台托板','concrete',platform,-1.86,-2.14)
 # Prevent a narrow levitating gap along cut ground. A recessed side wall follows the stepped outline.
 book.wall(layer,key,'台侧石质收口','limestone',sh.segmentize(Z[key].boundary,1.2),-3.14,lambda v:-.33-np.clip((v[:,1]-48.16)/11.15,0,1)*1.56)
 # Estimate bridge-side apron band according to the photo. Paving relief is real; pitch and tone remain replaceable.
 for i in range(2):
  xy=box(-463.15,35.27+5.11*i,-341.92,35.36+5.11*i)
  for l,r in [(-418,-414.6),(-390,-385.4),(-363.9,-357.8)]:xy=xy.difference(box(l,32,r,45))
  book.plate(layer,ap,'沿街黄窄边','yellow',xy,.027,.019)
 for k,mat,s,z in [('V44-I1-X','white','V37.1 滨水过街 · 降缘对位',.016),('V44-I1-DASH','yellow','V37.1 T 口前断开虚线',.013),('V44-I1-KERB','curb','顺转角石缘 · 降缘让口',.126)]:
  book.plate('15 体育馆北路 / 过街与降缘',k,s,mat,Z[k],lambda a:groundZ(a,params)+z,lambda a:groundZ(a,params)+(-.022 if mat=='curb'else .004),step=.78)
