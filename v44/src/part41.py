from massing import *
def h2(book,p,g):
 layer='36 H2 · 实景退台';id='H2';pitch=p['diagnostic_height_m']/7
 def frame(a,b,z,w,d,tag,m='limestone'):
  book.seg(layer,id,tag,m,(*a,z),(*b,z),w,d)
 for left,right,n in p['step_run_anchors_px']:
  x=(left-3536)*S;X=(right-3536)*S
  x=max(g.bounds[0],x);X=min(X,g.bounds[2])
  y=g.bounds[1];Y=(1738-1430)*S
  z=n*pitch
  if n<7:
   # Inclined inner and outer parapets follow the step. The stair goes up toward the high west side.
   for b in [y+.13,Y-.09]:
    t=min(10,(X-x)*.79)
    book.taper(layer,id,'连层斜收白墙','limestone',[np.array([(x,b-.11,h),(x+t,b-.11,k),(x+t,b+.11,k),(x,b+.11,h)])for h,k in [(z-.2,z-.2),(z+pitch+.81,z+.81)]])
    frame((x+t,b),(X,b),z+.355,.22,.91,'矮女儿墙')
   for j in range(20):
    st=x+6.1*j/20;ed=x+6.1*(j+1)/20
    book.plate(layer,id,'露台西向梯 · 级数估算','stone',box(st,Y-2.0,ed,Y-.30),z+pitch*(20-j)/20,z-.02)
   for b in [Y-.34,Y-1.99]:book.seg(layer,id,'露台梯边白栏','limestone',(x,b,z+pitch+.4),(x+6.1,b,z+.4),.135,.77)
   plan=box(x+2.0,y+3.1,X-1.65,Y-3.45)
   book.plate(layer,id,'露台矩形覆土池','white',plan,z+.34,z+.05)
   book.plate(layer,id,'露台池心','roof',plan.buffer(-.20,join_style='mitre'),z+.42,z+.335)
   # Termination rooms seen on 37f, dimensions remain indicative.
   if n==4:
    ext=box(X-15,y+5,X-8,y+10.3)
    book.plate(layer,id,'低翼屋面设备间推定','white',ext,z+2.78,z+.4)
    book.plate(layer,id,'构筑物小绿顶','planting',ext.buffer(-.32,join_style='mitre'),z+2.82)
  for j in range(1,n):
   ht=j*pitch
   frame((x,y-.11),(X,y-.11),ht+.31,.27,.63,'实体窗台')
   frame((x,y-.12),(X,y-.12),ht+pitch-.73,.30,.18,'外挑水平遮阳')
   # 38f individual recessed openings and vertical blinds in between longer runs.
   for u in np.arange(x+1.8,X-1.4,10.6):
    frame((u,y-.027),(u+.78,y-.027),ht+1.54,.17,1.94,'短窗间墙')
    for t in range(9):
     frame((u+.82+.085*t,y-.086),(u+.866+.085*t,y-.086),ht+1.54,.152,1.89,'深灰百叶','steel')
def front(book,p,g):
 id=p['uid'];layer='37 H5 · 临前场';x,y,X,Y=g.bounds
 if id=='H5-E':
  # inner curtain plane at the 0.72 m setback
  for x0 in np.linspace(x+1,X-1,31):
   book.seg(layer,id,'内退玻璃竖梃','silver',(x0,y+.651,.03),(x0,y+.651,4.34),.073,.125)
  for h in [.19,2.6,3.52,4.32]:
   book.seg(layer,id,'底层幕墙横梁','frame',(x+.80,y+.637,h),(X-.8,y+.637,h),.115,.091)
  for x0 in [x+.28,X-.53]:
   book.plate(layer,id,'厚石框返回','limestone',box(x0-.35,y-.25,x0+.46,y+.46),p['diagnostic_height_m'],4.29)
  for h in [4.46,8.98,14.89]:
   book.seg(layer,id,'石板起缝 · 尺寸估计','taupe',(x,y-.249,h),(X,y-.249,h),.012,.018)
 if id=='H5-W':
  for xx in [-15.3,-14.05,-12.8,-11.55,-10.3]:
   book.plate(layer,id,'外梯左侧阴影玻璃','glazing',box(xx-.58,y-.12,xx+.58,y+.04),3.74,.12)
  for j in range(4):
   a=-10.45+2.89*j
   book.plate(layer,id,'上口玻璃 · 非门位确认','glass',box(a,y-.29,a+2.85,y-.14),6.73,4.83)
def north(book,p,g,Z):
 id=p['uid'];layer='40 北面构件 · 66站';x,y,X,Y=g.bounds;L=X-x;H=p['diagnostic_height_m']
 if id=='F17':
  m=Z['BL-F17-NE'].intersection(g);top=clean(g.difference(m))
  for zone,z,topz in [(g.buffer(-.46,join_style='mitre'),4.78,9.6),(top.buffer(-.57,join_style='mitre'),10.3,H-.46)]:
   for seg in getparts(zone.boundary,'LineString'):
    for a,b in zip(list(seg.coords),list(seg.coords)[1:]):
     d=math.dist(a,b);n=round(d/1.57)
     if n<1:continue
     for i in range(n+1):
      xx,yy=np.array(a)+(np.array(b)-a)*i/n;book.seg(layer,id,'连续幕墙分格 · 66','frame',(xx,yy,z),(xx,yy,topz),.088)
     for h in (z+.38,topz-.38):book.seg(layer,id,'幕墙腰线 · 66','silver',(*a,h),(*b,h),.09)
  rim=clean(top.buffer(-.34,join_style='mitre').difference(top.buffer(-.65,join_style='mitre')))
  book.plate(layer,id,'上层白檐收口','limestone',rim,H+.44,H)
  for xx,yy,w,d in [(x+6,y+22,6,3.4),(x+20,y+29,9.7,3.0),(x+4,y+34,12,3)]:
   plan=top.intersection(box(xx,yy,xx+w,yy+d));book.plate(layer,id,'屋面灰白设备组 · 卫片及66估位','silver',plan,H+1.43,H+.05)
  for j in range(2):
   plan=box(X-17+j*6,Y-23,X-12+j*6,Y-3).intersection(m)
   book.plate(layer,id,'两个绿顶槽外框','limestone',plan,10.75,10.24)
   book.plate(layer,id,'槽内种植','roof',plan.buffer(-.34,join_style='mitre'),10.82,10.71)
  return
 info=p['north_mass'];reveal=info['reveal_display_m'];levels=p['storeys_reported'];lo=p['pilotis']['diagnostic_m']
 if info['family']=='central':
  a,b=info['core_fractions'];runs=[(.015,a-.008),(b+.008,.984)]
  for j in range(2,levels):
   for t in np.linspace(a+.04,b-.052,4):
    book.seg(layer,id,'中核纵窗分格','metal',(x+t*L,Y+.99,H*j/levels),(x+t*L,Y+.99,H*(j+1)/levels),.07)
 elif info['family']=='twins':
  a,b,c,f=info['core_fractions'];runs=[(.04,a),(b,c),(f,.96)]
 else:runs=[(.04,.93)]
 for j in range(1,levels):
  z=max(lo,H*j/levels);top=H*(j+1)/levels
  for aa,bb in runs:
   a=x+L*aa;b=x+L*bb;cols=max(1,round((b-a)/1.72))
   for k in range(cols+1):
    xx=a+(b-a)*k/cols
    book.seg(layer,id,'内窗模数 · 估计','frame',(xx,Y-reveal+.161,z),(xx,Y-reveal+.161,top-.21),.088)
    if id=='F15' and k%4==2:
     book.seg(layer,id,'分段杏黄窗边','apricot',(xx,Y-.34,z),(xx,Y-.34,top-.22),.59,.56)
    book.seg(layer,id,'阳台栏杆分格','metal',(xx,Y-.063,z+.09),(xx,Y-.063,z+1.04),.046)
   book.seg(layer,id,'阳台栏杆扶手','silver',(a,Y-.06,z+1.04),(b,Y-.06,z+1.04),.07)
   book.seg(layer,id,'板边阴缝','frame',(a,Y+.138,z-.22),(b,Y+.138,z-.22),.024,.08)
def apply(book,Z,B):
 for k in ['F15','F11','F17','H2','H5-E','H5-W']:
  p=B[k];g=Z[p['foot_id']]
  if k=='H2':h2(book,p,g)
  elif k.startswith('H5'):front(book,p,g)
  else:north(book,p,g,Z)

