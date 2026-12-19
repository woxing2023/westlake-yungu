from massing import *
def spec():
 q=dict(evidence='19f 望门厅与左侧上行梯，19l 望C1可见另侧上行梯，19r 北向临桥栏片，19b 向东见C17和北侧下降座面。均为同一站，日期不明。06l俯看屋面。SAT25 x1531–1658 y3567–3621 宽阶范围。',orientation='C18 东、C17 北按场地关系绑定。19站的两座厅开口、高度和细格栅节距为推测。',exterior={'C18':dict(bay='east',opening_side='south',stair_width=4.41,stair_run=9.82),'C17':dict(bay='north',opening_side='west',stair_width=4.85,stair_run=9.76)},vertical='上行梯只表达上层接入位置。下行宽阶按可见台面重建，级数不等于步梯级数，估降1.4米。未把地下、庭院或首层自由连通。',edge19=dict(bands=7,rise_est_m=.2,rail_y=[-485.45,-469.18],x=-516.58),shore='V41 真实水线，2.5m/5.5m 的水位为当地参考。旁侧植物坡只给过渡，非设计纵断。')
 dump(D/'dining42.json',q,True)
def corner(g,id):
 x,y,X,Y=g.bounds
 return box(X-11.6,y+.22,X+2,y+4.63) if id=='C18' else box(x+.22,Y-11.7,x+5.07,Y+1.3)
def detail(book,ident,g,cfg):
 # Coordinates follow the real entry-facing eave, local u along the facade, v into the stair.
 group='45 食堂 · 19站向内';x,y,X,Y=g.bounds;east=ident=='C18'
 s=read(D/'dining42.json')['exterior'][ident]
 width=s['stair_width'];run=s['stair_run'];L=(Y-y)if east else (X-x)
 def loc(u,v,z):return (X-v,y+u,z)if east else(x+u,Y-v,z)
 def block(part,m,a,b,d,e,z,Z):
  xs,ys,_=loc(a,d,z);xe,ye,_=loc(b,e,z)
  book.plate(group,ident,part,m,box(xs,ys,xe,ye),Z,z)
 n=30;height=5.30
 for j in range(n):
  a=j*run/n;b=(j+1)*run/n
  block('上行梯 · 级数推测','stone',.27,.22+width,a,b,.002,height*(j+1)/n)
  block('踏步铝条','silver',.27,.22+width,a-.004,a+.032,height*(j+1)/n-.022,height*(j+1)/n+.007)
 for u in (.46,width-.025):
  book.seg(group,ident,'上行梯细扶手','silver',loc(u,0,1.02),loc(u,run,height+1.02),.051)
  for z in np.linspace(.015,.985,13):book.seg(group,ident,'上行梯细护栏','steel',loc(u,z*run,height*z+.053),loc(u,z*run,height*z+1),.029)
 block('外梯休息台','stone',.22,width+.22,run,11.6,4.96,5.3)
 block('梯侧厚墙','warm',.025,.227,0,11.6,.008,cfg['eave_z']-.48)
 block('梯侧石墙','limestone',width+.24,width+.54,0,9.85,.005,5.32)
 # Glass panes follow the recessed curtain line and do not cover the open stair.
 for u in np.linspace(width+.58,L-1.76,round((L-width)/1.31)):
  block('首层透明区分格','frame',u-.032,u+.032,1.589,2.016,.03,4.98)
 for z in (.28,3.48,4.32):block('幕墙横框','silver',width+.51,L-1.8,1.565,1.84,z,z+.064)
 for u in np.arange(1,L-1,1.42):block('二层竖框','metal',u-.033,u+.033,.24,.62,5.31,cfg['eave_z']-.41)
 for a in [L*.394,L*.554]:
  for side in (0,1.17,2.34):
   u=a+side
   block('门组框','zinc',u-.043,u+.043,1.52,1.7,.08,3.39)
  block('门组上框','zinc',a,a+2.39,1.52,1.7,3.40,3.52)
  for u in [a+1.026,a+1.315]:book.seg(group,ident,'直拉手','silver',loc(u,1.417,.68),loc(u,1.417,2.37),.046)
 for a,b in [(width+.75,width+3.82),(.68*L,.76*L),(.87*L,.91*L)]:
  for u in np.arange(a,b,.275):block('木色竖肋','terracottaDoor',u,u+.125,.087,.48,.18,4.85)
 for a,b in [(.03*L,.22*L),(.38*L,.52*L),(.71*L,.85*L)]:
  for u in np.arange(a,b,.307):block('二层竖肋','terracottaDoor',u,u+.092,.145,.42,5.35,cfg['eave_z']-.49)
 for u in np.linspace(width+1.4,L-1.62,5):
  for r,b,h,m in [(.294,.021,.167,'stone'),(.185,.147,cfg['eave_z']-.445,'zinc')]:
   k,l,_=loc(u,-.098,0);tube(book,group,ident,'门侧圆柱 · 模数估计',m,k,l,r,b,h,18)
def plaza(book,G,Z,params):
 d=read(D/'dining42.json')['edge19'];edge=Z['NEW-C17-stairs'];x,y,X,Y=edge.bounds;layer='75 C17 宽阶 · 相对高差推定'
 for j in range(d['bands']):
  a=y+j*(Y-y)/d['bands'];b=y+(j+1)*(Y-y)/d['bands']
  q=edge.intersection(box(x-1,a,X+1,b));hi=-d['rise_est_m']*j
  book.plate(layer,'NEW-C17-stairs','分带石阶 · 下行','stone',q,hi,-1.62)
  book.plate(layer,'NEW-C17-stairs','阶级前沿','limestone',q.intersection(box(x-1,b-.15,X+1,b)),hi+.016,hi-.035)
 # Guard only along hard apron south of the bridge. It terminates at the bridge parapet.
 x=d['x'];a,b=d['rail_y'];q=np.linspace(a,b,int((b-a)/.137)+1)
 z=groundZ(np.c_[x+0*q,q],params)
 for y0,h in zip(q,z):
  book.seg(layer,'NEW-C17-stairs','北向竖片栏 · 19r','silver',(x,y0,h+.022),(x,y0,h+1.13),.044,.073)
 for i in range(len(q)-1):
  for dz in [.092,1.114]:book.seg(layer,'NEW-C17-stairs','北向栏边','zinc',(x,q[i],z[i]+dz),(x,q[i+1],z[i+1]+dz),.082,.058)
if __name__=='__main__':spec()

