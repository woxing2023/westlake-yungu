"""Structural head/shore interfaces. All coordinates in the current master datum."""
from meshes import *
from shapely.ops import substring
def apply(book,G,Z,B,p):
 a=Z['V44-H34-GRASS'];rim=Z['V44-H34-RIM']
 book.plate('15 标线 · 位置有据尺寸推定','V44-ER01-C','书院临街实景虚线 · 线宽估计','yellow',Z['V44-ER01-C'],lambda v:groundZ(v,p)+.009,lambda v:groundZ(v,p)+.003,step=.49)
 layer='14 书院门前种植框 · 高度及坐凳估计'
 book.plate(layer,'V44-H34-RIM','石框 · 西门两坪','limestone',rim,.236,-.06)
 book.plate(layer,'V44-H34-GRASS','独立草皮与土层','lawn',a,.193,-.047)
 x,y,X,Y=a.bounds
 for u in [x+.47,x+10.17]:
  for k in range(4):book.plate(layer,'V44-H34-RIM','V38 木座缘 / 110','bark',box(u,y-.24-k*.122,u+6.64,y-.136-k*.122),.444,.382)
  for z in [u+.6,u+5.87]:book.plate(layer,'V44-H34-RIM','V38 座缘托板 / 109','steel',box(z,y-.64,z+.096,y-.11),.392,.014)
 # Separate dark and light forecourt paving, with stone side framing and an unobstructed opening.
 for j,(u,U)in enumerate([(-52.65,-50.91),(-45.07,-44.27)]):
  q=clean(box(70,u,98.4,U).intersection(G['plaza']).difference(a.union(rim).buffer(.08)))
  book.plate(layer,'SF-ET03','交界灰带 · 局部估计','dark',q,.012,.001)
 # Use the exact channel intersections, not projected road colour, for splayed abutment wings.
 c=read(D/'crossings44.json')['records'];zones=[];exclusions=[]
 for k,t in c.items():
  if not t['allow']:continue
  a=Z[k];w=t['assembled_width_m'];code=int(k[-2:]);exclusions.append(a.buffer(w*.5+1.15,cap_style='square'))
  for j0 in [0,1]:
   s0=0 if j0==0 else a.length;q=np.array(a.interpolate(s0).coords[0])
   u=q-np.array(a.interpolate(s0+(1 if j0==0 else -1)).coords[0]);u/=np.linalg.norm(u);m=np.array([-u[1],u[0]])
   h=float(groundZ(q[None,:],p)[0])
   dist={(5,1):2.85,(19,1):3.18,(20,0):3.73}.get((code,j0),0)
   if not dist and code in [5,7,20]:dist=1.9
   if dist:
    start=q-u*.135;end=q+u*dist
    pa=Polygon([start-m*w*.49,start+m*w*.49,end+m*w*.453,end-m*w*.453])
    typ='asphalt'if code==5 else 'red'if code==7 else 'plaza'
    book.plate('24 桥头翼板与封边',k,'接岸翼板 · 止于岸上',typ,pa,h+.01,h-.36,step=.32)
    if code==20:
     # Stone cheeks meet the soil along both flanks up to the actual bank. Do not extend either across the channel.
     for sign in [-1,1]:
      ln=LineString([start+m*sign*w*.477,end+m*sign*w*.43])
      book.plate('24 桥头翼板与封边',k,'翼墙压边','limestone',ln.buffer(.104,cap_style='flat'),h+.108,h-.39)
    # Close the end with a transverse structural shoulder to below the water.
    beam=LineString([end-m*w*.454,end+m*w*.454])
    book.plate('24 桥头翼板与封边',k,'接岸台基','concrete',beam.buffer(.14,cap_style='flat'),h-.35,-3.28)
    for sign in (-1,1):
     b=LineString([start+m*sign*w*.47,end+m*sign*w*.443]);book.plate('24 桥头翼板与封边',k,'斜翼台','concrete',b.buffer(.1,cap_style='flat'),h-.34,-3.17)
 # Verified southern arena, research frontage and academic streets. Preserve paths and junction openings.
 focus=sh.union_all([box(-167,-348,215,-142),box(-516,-94,-273,136),box(-320,-188,39,118),box(39,-120,201,-27)])
 barrier=G['road'].intersection(focus)
 hard=sh.union_all([G[k]for k in ('path','plaza','stone','dark','court','red','parking')]).buffer(.31)
 omit=sh.union_all(exclusions+[Z['V44-I1-KERB'].buffer(.20),hard,G['water'].buffer(.31),Z['V42-OVAL'],G['foot'].buffer(.3)])
 edge=clean(G['road'].buffer(.168,join_style='round',quad_segs=4).difference(G['road']).intersection(focus).difference(omit))
 edge=clean(sh.union_all([v for v in getparts(edge)if v.area>.245]))
 if edge.area:
  for g in pieces(edge,60):
   book.plate('14 实景界面 · 路缘估高','LIP-road','石材立缘 · 道口断开','curb',g,lambda xy:groundZ(xy,p)+.127,-.035,step=.8)
 # The old model left open vertical holes at hard bank constraints. Keep soil faces tied to the actual wet edge.
 from bankmodel import setup
 coast=setup(G,Z)
 from shorework44 import fixtures
 fixtures(book,G,Z,B,p,coast)
 tree,width,end,types,shell,edges=coast
 for curve in getparts(edges,'LineString'):
  a=np.array(curve.coords);ids=tree.query(a)[1];labels=types[ids]
  estimated=np.isin(labels,['unknown','conflict'])
  use=np.where(estimated[:-1]|estimated[1:])[0]
  if not len(use):continue
  heights=np.where(estimated,groundZ(a,p),end[ids])
  hq=(a[:,1]>66)&(a[:,1]<71)&(a[:,0]>-403)&(a[:,0]<-384.5)
  heights[hq]=np.minimum(heights[hq],-2.21)
  # top edge is the exact boundary, including the red-trail depressions; no vertical extension above grade.
  x=a[use];y=a[use+1];z0=heights[use];z1=heights[use+1]
  vv=np.vstack([np.c_[x,z0],np.c_[y,z1],np.c_[y,np.full(len(x),-3.075)],np.c_[x,np.full(len(x),-3.075)]])
  book.emit('84 岸型待核 · 临时露土断面','HY-LINE','硬边露土断面 · 非实测护岸','mulch',vv,np.arange(len(vv)).reshape(4,-1).T)

