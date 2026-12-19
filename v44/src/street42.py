from massing import *
from shapely.ops import substring
def specification():
 dump(D/'street42.json',dict(sources=['V40/evidence/07b、03f 和 SAT25 x2080–2520 y3840–4200，刻度估计。','V40/evidence/09f 原片同站左、右与背面，09b地面中心井盖和边线。','05_detail，04_detail 硬坪与深色侧嵌条。','V25 south25.py 花带内外色序和 V27 streets.py 灯具规则；坐标不继承。'],rings=[[16.24,.164],[15.81,.095],[14.53,.152]],accent=[[[-396,-591.91],[-352,-591.91]],[[-396,-596.43],[-352,-596.43]],[[-292,-591.91],[-248,-591.91]],[[-292,-596.43],[-248,-596.43]]],eastline=dict(key='RN-A10',from_y=-402,to_y=-274,offset=-3.66,estimated=True),crossbeam='Fitted to entrance photo 09b, not measured. Surface details must be clipped to terrain.',sidewalk='ground.m.json classes only, no new street graph'),True)
def add(book,G,Z,params):
 r=read(D/'street42.json');center=Z['V42-RING'].centroid
 hard=sh.union_all([G[k]for k in ('path','plaza','stone')]);ly='19 实景公共空间 · 尺寸估计'
 for radius,w in r['rings']:
  a=center.buffer(radius,quad_segs=70);mask=a.difference(center.buffer(radius-w,quad_segs=70))
  book.plate(ly,'V42-RING','同心石材嵌带','slatePaver',clean(mask.intersection(hard)),.007)
 for q in r['accent']:
  h=LineString(q).buffer(.092,cap_style='flat').intersection(hard)
  book.plate(ly,'GR-path','双馆中轴两侧石条','slatePaver',clean(h),.007)
 road=G['road'];ln=Z['RN-A10'].intersection(box(-112,-402,-80,-274));keep=clean(road.difference(Z['V42-APRON']))
 for t in getparts(ln,'LineString'):
  for sign in [-1,1]:
   h=t.offset_curve(sign*3.48).buffer(.069,cap_style='flat').intersection(keep)
   book.plate(ly,'RN-A10','工学楼街侧实线 · 09l及09b','yellow',clean(h),.011,step=1.4)
  h=sh.union_all([substring(t,q,min(q+2.22,t.length)).buffer(.061,cap_style='flat') for q in np.arange(2.6,t.length,6.8)])
  book.plate(ly,'RN-A10','间断黄中线 · 节奏推测','yellow',clean(h.intersection(keep)),.012,step=1.5)
 # 02 apron shows a rectangular slab pattern, with an offset from the separate planting bed.
 apron=Z['SF-Sentry'].intersection(box(-352,-733,-291,-689)).difference(Z['V42-OVAL'].buffer(.095)).difference(G['foot']).intersection(hard.union(Z['V42-APRON']))
 joints=[]
 for x in np.arange(-350.2,-290.0,1.38):joints.append(box(x,-733,x+.011,-689))
 for y in np.arange(-732,-689,.92):joints.append(box(-352,y,-291,y+.009))
 cut=clean(sh.union_all(joints).intersection(apron))
 book.plate(ly,'SF-Sentry','前坪花岗石细缝 · 02f','slatePaver',cut,.004)
 # mark existing transition corners only, do not turn this into inferred pedestrian crossings
 for id in ['V42-ENG-TREES','V42-LIFE-VERGE','V42-MED-VERGE','V42-ENG-BED','V42-SCI-VERGE']:
  if id not in Z:continue
  mat=Z[id];w=.235 if id=='V42-ENG-TREES'else .13
  book.plate(ly,id,'花池实心窄压边','stone',clean(mat.difference(mat.buffer(-w,join_style='mitre'))),.37 if id=='V42-ENG-TREES'else .073,-.015)
if __name__=='__main__':specification()

