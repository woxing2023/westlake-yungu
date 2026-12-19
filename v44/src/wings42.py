"""Nine phase-one wings. Geometry comes from current walls, surveyed rooftop bands and selected isolated modules."""
from massing import *
def spec():
 # World XY extents of observed inset grilles re-anchored inside the corresponding facade. height_stage 0 means top.
 def record(tone,span,side,sources,roof,tier=None,trim=None,phase=0):
  return dict(palette=tone,bay_est=span,oriented_sides=side,evidence=sources,roof_panels=roof,upper_keep=tier,recess_est=trim or .61,phase=phase)
 W='06l 右侧远端绿横片、近端暖色横片。08f/10f 端墙浅米竖肋与内收窗线。现校方导览与 UAD43 左翼图例院系顺序相反，采现导览组团，分翼楼牌不绑定。'
 S='07f 正面，03f 远处，27l 上部，UAD 43–46。端墙两重白色竖向分缝，廊后 W 双肢。'
 E='09f/09_outer 白色双端墙、蓝色遮阳、车棚。06r 下部、27l 中上。东翼开间与颜色按可见片段分组估计。'
 cfg={'E-W01':record('elm',3.42,'NS',W+' 北端低翼。',[[-542,-169,-463,-161,0],[-542,-188.6,-465,-173,0]],phase=1),
 'E-W02':record('fern',3.56,'SN',W+' 南壁和屋面高架，北侧窄条离散。',[[-566,-239,-471,-219,0],[-566,-214,-511,-211,0],[-525,-249,-471,-245,0]],trim=.76),
 'E-W03':record('clay',3.32,'NS',W+' 东端四层，西端低翼。',[[-493,-306,-448,-287,0],[-522,-301,-502,-291,17.5],[-523,-318,-502,-305,17.5]],[[242,425,464,559]],phase=2),
 'E-W04':record('copper',3.29,'NS',W+' 西横翼三级及东向进深翼。',[[-499,-354,-445,-340,17.5],[-499,-368,-446,-359,17.5],[-435,-372,-416,-324,0]],[[425,494,536,749]],trim=.72),
 'E-W05':record('rose',3.21,'WE',S+' 西翼外侧暖色遮阳，内侧朝院按推定减密。',[[-373,-442,-364,-371,0],[-360,-442,-344,-374,0]],phase=1),
 'E-W06':record('rose',3.21,'EW',S+' 东翼南头较低折面可见，精确落差不明。',[[-301,-442,-285,-376,0],[-281,-442,-273,-373,0]],phase=4),
 'E-W07':record('lagoon',3.24,'SN',E+' 三层低翼，向南暗蓝。',[[-161,-265,-119,-257,0],[-166,-285,-116,-271,0]],trim=.75),
 'E-W08':record('ocean',3.25,'NS',E+' 北向蓝色密肋，主屋面内可数成列双圆风机。',[[-193,-322,-118,-310,0],[-204,-338,-117,-330,0]],phase=3),
 'E-W09':record('lagoon',3.54,'EWNS',E+' 带转角合院；上层东端局部露台。',[[-239,-408,-232,-354,0],[-228,-412,-214,-353,0],[-207,-388,-156,-372,0],[-205,-401,-157,-396,0],[-149,-395,-135,-375,17.5]],[[1015,520,1133,855],[1090,689,1306,814]],phase=5)}
 dump(D/'wings42.json',dict(wings=cfg,section='UAD 43–46 原图 1700×1221。upper_keep 位于同像素裁窗原点 (80,178)，矩阵见 registration.json。43 与 46 局部图框印刷偏移以边界内收约束。SAT25 读片窗 [1223,2277,3237,3589]。',scale='近端退入、片距、开间数为照片拟合；舱内设备为估计。楼脚不移；3/4层按原屋顶界高约17.5/23.1。',links={'AC-C01': [5.65,16.72],'AC-C02':[5.65,16.8],'AC-C03':[5.65,16.73],'AC-C04':[5.65,16.61]},limits='06左右、27l及地面照见两层或三层连接。高位连体按UAD44–45位置，首层保留通透，仅表达外观，柱位和净空不作通行依据。',service=[[-180.1+i*5.16,-316.15+y] for i in range(8)for y in [-1.63,1.63]],lamps={'E-W08':[[-102.9,-326.2],[-103,-305.6]],'E-W02':[[-578,-213.8],[-573,-242]],'E-W03':[[-534,-297.2],[-535,-320.8]],'E-W05':[[-370,-454.7]],'E-W06':[[-274,-454.8]]}),True)
class Kit:
 def __init__(self,book,layer,id):self.b=book;self.layer=layer;self.id=id;self.all=defaultdict(list)
 def block(self,tag,key,c,d,v=(1,0)):
  u=np.array(v,dtype=float);u/=max(.00001,np.linalg.norm(u));w=np.array([-u[1],u[0]])
  a=np.array([*u,0])*d[0]/2;b=np.array([*w,0])*d[1]/2;k=np.array([0,0,d[2]/2])
  self.all[tag,key].append(c+np.array([-a-b-k,a-b-k,a+b-k,-a+b-k,-a-b+k,a-b+k,a+b+k,-a+b+k]))
 def flush(self):
  for (tag,k),v in self.all.items():
   f=np.asarray([[3,2,1,0],[4,5,6,7],[0,1,5,4],[1,2,6,5],[2,3,7,6],[3,0,4,7]])
   self.b.emit(self.layer,self.id,tag,k,np.vstack(v),(f+np.arange(len(v))[:,None,None]*8).reshape(-1,4))
  self.all.clear()
def upper(p,g):
 boxes=p['upper_keep']
 if not boxes:return g
 M0=np.array(read(D/'registration.json')['plan_uad_phase1']['transform'])
 def to(a,b):
  return xy(*(M0@np.array([a+80,b+178,1.])))
 mask=sh.union_all([box(*to(a,b),*to(c,d)) for a,b,c,d in boxes])
 # accommodate plate edge line width where design and as-built enclosures differ
 return clean(g.intersection(mask.buffer(.86,join_style='mitre')))
def facade(kit,g,p,id,z0,z1,level):
 rise=z1-z0;ends='WE'if id not in ['E-W05','E-W06']else 'NS'
 for pol in getparts(sh.orient_polygons(g)):
  ring=np.asarray(pol.exterior.coords)
  for a,b in zip(ring,ring[1:]):
   l=np.linalg.norm(b-a)
   if l<.25:continue
   u=(b-a)/l;out=np.array([u[1],-u[0]])
   face=('E'if out[0]>0 else 'W')if abs(out[0])>abs(out[1])else('N' if out[1]>0 else 'S')
   def part(tag,mat,start,stop,off,dep,bot,top):
    if stop-start<.008 or top-bot<.003:return
    q=a+u*((start+stop)/2)+out*off
    kit.block(tag,mat,(*q,bot+(top-bot)*.5),(stop-start,dep,top-bot),u)
   if abs(u).max()<.985:continue
   h=is_horizontal=abs(u[0])>.985
   on_axis=face in p['oriented_sides'] and (l>22.3 if id!='E-W09' else l>26)
   if not on_axis:
    if l>6:
     side='ribShell'if id in ('E-W01','E-W02','E-W03','E-W04')else 'ceramic'
     part('实体山墙及收口',side,.003,l-.003,.026,.066,z0+.014,z1-.011)
     part('楼层暗缝','zinc',.013,l-.013,.036,.036,z0,z0+.014)
     if l>10 and face in ends:
      for t in np.arange(1.29,l-.06,1.29):part('端部竖缝 · 节距估计','seam',t,t+.011,.063,.012,z0+.02,z1-.018)
    continue
   depth=p['recess_est'];ip=p['phase'];first=level==0
   d=min(3.8,max(1.4,l*.056))
   start=d;stop=l-d;span=stop-start
   count=max(2,round(span/p['bay_est']));step=span/count
   # visible structural plate at head and a slim metal weather edge.
   part('水平檐板','alloyLight',0,l,.136,.33,z1-.286,z1-.041)
   part('泛水压边','zinc',0,l,.31,.063,z1-.104,z1-.029)
   for t in (start-.18,stop+.18):
    part('窗间墙转折','alloyLight',t-.20,t+.2,.26,.62,z0,z1-.03)
    for j in range(5):part('端部深色风口','metal',t+.18+j*.045,t+.195+j*.045,.526,.09,z0+.49,z1-.51)
   low=z0+(.19 if first else .49);high=z1-.33
   for j in range(count):
    x=start+j*step;X=x+step
    # Opaque recessed backing prevents views into undocumented interiors. Vision panels are separate real planes.
    mat=('labGlass','labGlass','labGlass2','labGlass','labGlass3')[(j*2+ip+level)%5]
    part('低反射分格窗',mat,x+.021,X-.021,.064,.079,low,high)
    part('下窗槛','subframe',x,X,.098,.18,z0+.034,low+.033)
    for y in (x,x+.5*step):
     part('幕墙龙骨','zinc',y-.027,y+.027,.147,.115,low,high)
    if j%3==0:part('竖向分跨','zinc',x-.063,x+.063,.21,.224,z0+.19,z1-.22)
   for z in ([low+.12,z1-1.31]if first else [low+.38,high-.77]):
    part('玻璃横档','frame',start,stop,.15,.113,z-.039,z+.039)
   faceMajor=face==p['oriented_sides'][0] or id in ('E-W01','E-W02','E-W03','E-W04','E-W08')
   if first:
    part('首层连续顶托','subframe',start,stop,.328,.54,z1-.76,z1-.29)
   # Upper bays have deep fins in groups, including short variations at the edges.
   if id in ['E-W05','E-W06'] and face==p['oriented_sides'][0] and not first:
    for j in range(0,count,3):
     x=start+j*step;X=min(stop,x+step*3)
     part('南翼灰红分段板 · 27l','rosePanel'if (j//3+level+ip)%3 else 'zinc',x+.03,X-.03,.247,.17,z0+.52,z0+1.71)
    continue
   rows=2 if first else (6 if faceMajor else 4)
   for j in range(rows):
    z=z0+(.63+j*.41 if first else .52+j*(2.56/(rows-1)))
    m=p['palette'] if (j+ip+level)%4!=0 else p['palette']+'Light'
    if not faceMajor and j%2:m='zinc'
    for slot in range(0,count,4):
     x=start+step*slot;X=min(stop,x+4*step)
     part('分组外遮阳 · 方向照现场',m,x+.035,X-.035,.19+depth*.41,depth*.84,z,z+.082)
     part('片端折边',m,x+.035,X-.035,.19+depth*.82,.059,z-.045,z+.087)
   for k in range(count+1):
    t=start+step*k
    part('立撑','subframe',t-.027,t+.027,.19+depth*.73,.053,z0+.42,z0+(1.2 if first else 3.25))
def roof(kit,p,g,z,h,upper,settings):
 id=kit.id;book=kit.b;layer=kit.layer;safe=g.buffer(-.84,join_style='mitre')
 windows=[]
 for a,b,c,d,stage in p['roof_panels']:
  if abs((stage or h)-z)>.03:continue
  panel=clean(box(a,b,c,d).intersection(safe))
  if not panel.area:continue
  windows.append(panel)
  book.plate(layer,id,'檐内设备槽','roofWell',panel,z+.029,z+.011)
  book.plate(layer,id,'设备槽白色边框','alloyLight',panel.buffer(.22,join_style='mitre').difference(panel),z+.39,z+.018)
  horizontal=(c-a)>d-b
  s,t,v,w=(a,c,b,d)if horizontal else (b,d,a,c)
  def trans(u,q):return (u,q)if horizontal else(q,u)
  def runner(ax,s0,s1,q,ww,hh,lev,key,part):
   a0,b0=(trans(s0,q),trans(s1,q)) if ax else (trans(q,s0),trans(q,s1))
   for ln in getparts(LineString([a0,b0]).intersection(panel),'LineString'):
    if ln.length<.09:continue
    u=np.array(ln.coords[0]);c=np.array(ln.coords[-1])
    kit.block(part,key,(*((u+c)*.5),lev),(ln.length,ww,hh),c-u)
  for q in np.linspace(v+.21,w-.21,max(2,round((w-v)/3.73)+1)):
   runner(True,s,t,q,.183,.263,z+.49,'alloyLight','屋顶纵向檩条')
  for slot,x in enumerate(np.linspace(s+.23,t-.23,max(2,round((t-s)/10.38)+1))):
   runner(False,v,w,x,.22,.334,z+.52,'alloyLight','屋架主横梁')
   runner(False,v,w,x+.126,.061,.109,z+.33,'steel','屋架暗面')
  for x in np.arange(s+1.62,t,2.58):
   runner(False,v,w,x,.034,.063,z+.231,'zinc','檐下格架')
  # shadowed inner horizontal service runs. No claim of individual pipe type.
  for q in [v+.82,w-.81]:
   runner(True,s,t,q,.217,.195,z+.178,'steel','槽内可见条带 · 推定')
  if w-v>6 and not (id=='E-W08' and b>-325):
   for k,x in enumerate(np.arange(s+4.1,t-1.5,7.56)):
    xx,yy=trans(x,(v+w)*.5+(-1 if k%2 else 1)*.91)
    if panel.buffer(-.9).covers(Point(xx,yy)):
     kit.block('低矮罩体 · 按航拍群估','zinc',(xx,yy,z+.148),(1.5,1.1,.22))
 edge=clean(g.difference(g.buffer(-.30,join_style='mitre')))
 book.plate(layer,id,'屋面白框与压顶','ceramic',edge,z+.56,z-.02)
 if not windows:return
 book.plate(layer,id,'检修层浅色屋面','roofStone',clean(safe.difference(sh.union_all(windows))),z+.013)
def build(book,id,p,g,Z,settings):
 q=settings['wings'][id];height=p['diagnostic_height_m'];layer='43 实验楼 / '+id
 kit=Kit(book,layer,id);t=upper(q,g);upperlevels=3 if height<20 else 4;breaks=[0,5.65,11.39,17.5,23.1]
 for level in range(upperlevels):
  cur=g if level<3 else t;lo=breaks[level];hi=height if level==upperlevels-1 else breaks[level+1]
  book.plate(layer,id,'分层主体 · 盲向保留封闭背壳','ceramic',cur,hi,lo)
  facade(kit,cur,q,id,lo,hi,level)
 if q['upper_keep']:
  lower=clean(g.difference(t))
  roof(kit,q,lower,17.5,height,False,settings)
 roof(kit,q,t,height,height,True,settings)
 kit.flush()
def connectors(book,Z,settings):
 for id,(z,H)in settings['links'].items():
  g=Z[id];x,y,X,Y=g.bounds;layer='44 翼间联系 · 上下界估计';kit=Kit(book,layer,id)
  book.plate(layer,id,'上部双层连体 · 首层不赋路权','labGlass2',g,H,z)
  for h in [z,z+(H-z)*.5,H]:
   book.plate(layer,id,'低廊素色檐板','limestone',g.buffer(.11,join_style='mitre'),h+.012,h-.43)
  for px0 in [x-.04,X+.04]:
   for q in np.linspace(y+.05,Y-.05,round((Y-y)/1.65)+1):
    kit.block('竖框','frame',(px0,q,(H+z)/2),(.128,.077,H-z))
   for h in [z+1.5,z+3.75,z+7.11,z+9.55]:
    kit.block('横向遮阳','zinc',(px0,(y+Y)/2,h),(.32,Y-y,.101))
  # First floor columns only where UAD-43 pairs are visible. No invented grade connection.
  for x0 in (x+1.47,X-1.47):
   for y0 in (y+3.31,Y-3.31):
    kit.block('设计柱列 · 实测柱网未知','concrete',(x0,y0,z/2),(.56,.56,z))
  kit.flush()
if __name__=='__main__':spec()
