from meshes import *
from vertical import radial
def ring_points(cx,cy,rx,ry,z,angle=0,N=72):
 t=np.arange(N)*2*np.pi/N;a=math.radians(angle)
 x=rx*np.cos(t);y=ry*np.sin(t)
 return np.c_[cx+x*np.cos(a)-y*np.sin(a),cy+x*np.sin(a)+y*np.cos(a),np.full(N,z)]
def tube(book,layer,id,part,mat,x,y,r,z,Z,n=10):
 book.taper(layer,id,part,mat,[ring_points(x,y,r,r,h,N=n) for h in [z,Z]])
def arcade(book,id,p):
 c=np.array(p['center']);layer='32 学术环 · 分层'
 for j,t in enumerate(p['level_geometry']):
    lo=t['z'];hi=p['section']['z_profile_m'][j+1];ri,ro=t['radii_m'];st,en=t['angle_deg'];r=t['visor_radius_m']
    shell=shape(t['geometry']);key=t['id']
    # full outward edge wall and a light-weight stepped band, avoiding duplicate planar floors between levels
    book.plate(layer,key,'环体层带','glazing' if j!=4 else 'top',shell,hi-.30,lo+.20)
    if j<4:book.plate(layer,key,'上部遮阳白带','limestone',radial(c,ri-.3,ri+.10,st,en),hi-.20,hi-1.07)
    book.plate(layer,key,'外缘叠板','limestone',radial(c,ri-.18,ro+.18,st,en),lo+.20,lo)
    book.plate(layer,key,'上沿','silver',radial(c,ri-.06,ro+.1,st,en),hi,hi-.30)
    if j>0:
        slope=radial(c,r,ri+.02,st,en)
        book.plate(layer,key,'梯形悬挑檐板','limestone',slope,lambda v:lo+np.clip((np.linalg.norm(v-c,axis=1)-r)/(ri-r),0,1)*(1.12 if j<4 else 1.65),lo-.20)
    else:
        for a in np.linspace(st+.8,en-.8,81):
            m=math.radians(a);x,y=c+(ri-.45)*np.array([math.cos(m),-math.sin(m)])
            tube(book,layer,key,'底层柱廊 · 柱距推断','steel',x,y,.20,0,hi)
    if j<4:
        for a in np.arange(st+1,en,2.1):
            m=np.radians(a);x,y=c+(ri-.05)*np.array([np.cos(m),-np.sin(m)])
            book.seg(layer,key,'竖向分缝组 · 估算','metal',(x,y,lo+.18),(x,y,hi-.18),.135)
        # close only the annulus between adjacent floor outlines; the rest is a genuine terrace
        if j<3:
            nxt=shape(p['level_geometry'][j+1]['geometry']);terr=shell.difference(nxt)
            book.plate(layer,key,'外露平台 · 端部缩短','top',terr,hi+.025,hi-.01)
def hall(book,id,p):
 group='31 会堂与柱廊';cx,cy=p['center'];r=p['outer_column_radius_est'];rr=p['glass_radius_est'];h=p['eaves_m']
 tube(book,group,id,'内圈玻璃界面','glazing',cx,cy,rr,0,h-.6,128)
 count=p['section']['column_reading']['periods']
 for j in range(count):
    a=j*math.tau/count
    x=cx+r*math.cos(a);y=cy+r*math.sin(a)
    # directional fin piers based on UAD first-floor radial rhythm
    b=a+.60
    book.seg(group,id,'外围柱圈 · 图纸周期','limestone',(x-.61*math.cos(b),y-.61*math.sin(b),h*.485),(x+.61*math.cos(b),y+.61*math.sin(b),h*.485),.68,h*.97)
 book.taper(group,id,'浅盘檐','concrete',[ring_points(cx,cy,t,t,z,N=140) for t,z in [(r+1.32,h-.75),(r+1.32,h),(r-.35,h+.22),(30,h+.62)]])
 x,y=p['drum_center_est'];rd=p['drum_r_est'];hh=p['diagnostic_height_m']
 tube(book,group,'AC-E0-UP','偏心鼓筒','silver',x,y,rd,h-.1,hh,112)
 tube(book,group,'AC-E0-UP','顶缘','limestone',x,y,rd+.18,hh-.4,hh,112)
 for a in np.arange(0,360,3.0):
    t=np.deg2rad(a);X=x+rd*np.cos(t);Y=y+rd*np.sin(t)
    book.seg(group,'AC-E0-UP','竖肋组 · 仅节奏','stone',(X,Y,h+.8),(X,Y,hh-.38),.16)
def library(book,p,Z):
 layer='33 图书中心 · 分层';lst=p['level_geometry'];core=Z['BL-E12-T-F'];stair=Z['BL-E12-S1'];stair2=Z['BL-E12-S2']
 for j,x in enumerate(lst):
    h=x['z'];H=lst[j+1]['z'] if j<7 else p['diagnostic_height_m'];id=x['id']
    s=shape(x['geometry'])
    if j<=1:
        s=s.difference(core.buffer(.5))
        s=s.difference(stair.union(stair2))
        if j==1:s=s.intersection(poly((1758,1635,2061,1890)))
    if j==7:
        s=Polygon(shape(lst[6]['geometry']).exterior).difference(Polygon(shape(lst[7]['geometry']).interiors[0]))
    if j==0:
        # south staircase and entry reveal first floor below the lower platform
        s=s.difference(poly((1820,1931,2099,1970))).difference(poly((2161,1870,2209,1970)))
    book.plate(layer,id,'中庭分层 · 玻璃边界','glazing',s.buffer(-.18,join_style='mitre'),H-.76,h+.04)
    book.plate(layer,id,'楼层上缘','limestone',s.buffer(.09,join_style='mitre'),H,H-.77)
    book.plate(layer,id,'水平构架','silver',s,h+.12,h-.02)
    if j>=2:
        for r in getparts(s):
            l=r.exterior;pts=np.array(l.coords)
            for v1,v2 in zip(pts,pts[1:]):
                vec=v2-v1;length=np.linalg.norm(vec)
                if length<8:continue
                for k in range(1,round(length/2.16)):
                    x1,y1=v1+vec*k/round(length/2.16);book.seg(layer,id,'外肋节奏估计','silver',(x1,y1,h+.03),(x1,y1,H-.68),.22)
    if j in (1,4,6):
        nxt=shape(lst[j+1]['geometry'])
        plate=s.difference(nxt)
        if not plate.is_empty:book.plate(layer,id,'退台','top',plate,H+.036,H-.02)
 for key in ['BL-E12-S1','BL-E12-S2']:
    x,y,X,Y=Z[key].bounds;n=32 if key.endswith('1') else 29
    for j in range(n):
        book.plate(layer,key,'南侧外阶 · 级数估计','stone',box(x,y+(Y-y)*j/n,X,y+(Y-y)*(j+1)/n),5.9*(j+1)/n,0)
    for xx in [x,X]:book.seg(layer,key,'侧帮示意','limestone',(xx,y,.37),(xx,Y,6.27),.26,.71)
 deck=Z['BL-E12-deck'].difference(stair.union(stair2)).difference(core)
 deck=deck.difference(shape(lst[1]['geometry']).intersection(poly((1758,1635,2061,1890))))
 book.plate(layer,'BL-E12-deck','低平台 · 暂配二层','concrete',deck,5.96,5.66)
 for q in getparts(deck):
    for a,b in zip(q.exterior.coords,list(q.exterior.coords)[1:]):
        if math.dist(a,b)>11 and a[1]<-14 and not LineString([a,b]).intersects(stair.buffer(.4)):
            book.wall(layer,'BL-E12-deck','可见护栏候选','skylight',LineString([a,b]),5.96,7.01)
 for j in range(1,8):
    id='BL-E12-P'+str(j);g=Z[id].intersection(deck)
    if not g.is_empty:book.plate(layer,id,'露台种植带','planting',g,6.39,5.95)
 # preserve top-light over the actual chamber, not an open vertical cut through the ground
 cap=Polygon(shape(lst[7]['geometry']).interiors[0]);book.plate(layer,'BL-E12-sky','中庭顶采光','skylight',cap.buffer(.42),39.44,39.25)
 for x in np.arange(cap.bounds[0]+.8,cap.bounds[2],1.94):book.seg(layer,'BL-E12-sky','顶格节奏估计','silver',(x,cap.bounds[1],39.42),(x,cap.bounds[3],39.42),.12)
def spire(book,p,g):
 x,y=g.centroid.coords[0];q=p['section']['samples_z_halfwidth_m']
 def section(h,r):
    t=max(.12,r);return ring_points(x-1.7*(h/108)**4,y+.65*(h/108)**4,t,t*p['ratio_minor_est'],h,-49,56)
 rings=[section(h,r)for h,r in q]
 book.taper('34 塔体 · 单剖面',p['uid'],'非轴对称偏冠 · 另一向估计','silver',rings)
 for i in range(0,56,2):
    for a,b in zip(rings,rings[1:]):book.seg('34 塔体 · 单剖面',p['uid'],'竖肋轮廓','metal',a[i],b[i],.105)
 for h in [31.8,85.5]:
    r=np.interp(h,*np.array(q).T)+.13
    book.taper('34 塔体 · 单剖面',p['uid'],'暗色分带','glazing',[section(h,r),section(h+1.5,r)])
def wing(book,id,p,g,Z):
 group='35 学院外翼';h=p['diagnostic_height_m'];n=p.get('part_levels')or p['storeys_reported']
 j=int(id[-2:])
 if j in [3,4,9]:
    cut={3:poly((1270,2800,1605,3080)),4:poly((1400,2950,1825,3280)),9:poly((2729,3090,3150,3400))}[j]
    top=g.difference(cut);low=17.5
 else:top=g;low=h
 book.plate(group,id,'主体','limestone',g,low,0)
 if low<h:book.plate(group,id,'局部四层','limestone',top,h,low)
 # dark bands only on long outside faces of lab wings; no invented rows on solid end gables
 for j1 in range(n):
    z0=j1*h/n;z1=(j1+1)*h/n
    for pol in getparts(g if z1<=low+.3 else top):
        points0=np.array(pol.exterior.coords)
        for a,b in zip(points0,points0[1:]):
            l=np.linalg.norm(b-a)
            if l<20:continue
            if j not in [5,6]and abs((b-a)[0])<.85*l:continue
            if j in [5,6]and abs((b-a)[1])<.85*l:continue
            u=(b-a)/l
            x,y=a+u*min(l*.16,5.4);X,Y=b-u*min(l*.16,5.4)
            book.wall(group,id,'实验室窗带 · 按照片类型估计','glazing',LineString([(x,y),(X,Y)]).buffer(.10,cap_style='flat').boundary,z0+1.2,z1-.88)
 book.plate(group,id,'顶面设备带 · 连续遮挡','top',top.buffer(-2,join_style='mitre'),h+.04,h-.05)
def arch(book,id,p,g,Z):
 layer='36 南门与双馆';x,y,X,Y=g.bounds;cy=(y+Y)*.5;front=X if id=='A1' else x;sgn=-1 if id=='A1'else 1
 e=p['eaves_est_m'];h=p['diagnostic_height_m'];throat=front+sgn*5.2
 b=g.intersection(box(x-1,y-1,throat,Y+1)if sgn==-1 else box(throat,y-1,X+1,Y+1))
 book.plate(layer,id,'拱内主体','glazing' if id=='A1' else 'clay',b,e,0)
 width=(Y-y)*.96;t=np.linspace(-1,1,81)
 # thick arch springing over the recessed wall, vertical fins above
 archz=1.3+(p['arch_ratio']*e)*(1-t*t)
 for i in range(len(t)-1):
    y0=cy+width*t[i]/2;y1=cy+width*t[i+1]/2
    book.seg(layer,id,'主拱','limestone',(front,y0,archz[i]),(front,y1,archz[i+1]),1.28,1.2)
 for t0 in np.linspace(-1,1,38):
    yy=cy+width*t0/2;bottom=1.3+p['arch_ratio']*e*(1-t0*t0)
    book.seg(layer,id,'门面肋墙节奏','limestone',(front,yy,bottom),(front,yy,e),.67,.72)
    book.seg(layer,id,'拱后陶色肋','clay',(front+.66*sgn,yy,bottom),(front+.66*sgn,yy,e),1.45,.88)
 book.plate(layer,id,'挑出顶板','limestone',g,e+.19,e-.63)
 cap=Z['BL-'+id+'-sky'];cx=g.centroid.x
 for i in range(8):
    r=18*(1-i*.095);tube(book,layer,id,'环层顶冠','top'if i%2 else 'limestone',cx,cy,r,e+(h-e)*i/8,e+(h-e)*(i+1)/8,80)
def gym(book,id,p,g,Z):
 group='37 体育馆';x,y,X,Y=g.bounds;cx=(x+X)/2;cy=(y+Y)/2
 book.plate(group,id,'白色基座','limestone',g,6.2,0)
 book.plate(group,id,'上部玻璃带','glazing',g.buffer(-1.9,join_style='mitre'),19.4,6.2)
 book.plate(group,id,'暖色檐下带','warm',g.buffer(.82,join_style='mitre'),8.18,7.52)
 ring=g.buffer(2,join_style='mitre');hole=Z['BL-I1-court']
 ex,ey=Z['BL-I1-F'].centroid.coords[0];gx,gy=Z['BL-I1-R'].centroid.coords[0]
 opening=affinity.translate(hole,ex-gx,ey-gy)
 # twin shallow curved roof planes. Highest fascia uses the design limit, open well has a lower solid floor
 for i,(a,b)in enumerate([(y-4,cy+8),(cy+8,Y+4)]):
    plan=ring.intersection(box(x-5,a,X+5,b)).difference(opening)
    def fn(v):
        return 20.2+2.65*((v[:,0]-cx)/((X-x)/2))**2+(v[:,1]-a)/(b-a)*1.4+1.0*i
    book.plate(group,id,'曲面分片'+str(i+1),'limestone',plan,fn,lambda q:fn(q)-.77,step=2)
    book.wall(group,id,'檐下回边','glazing',plan.buffer(-2.9,join_style='mitre').boundary,19.38,lambda q:fn(q)-.75)
 book.plate(group,'BL-I1-court','设备浅槽','metal',opening,19.5,19.3)
def ordinary(book,id,p,g,Z):
 group='40 普通楼与组团';h=p['diagnostic_height_m'];kind=p['rule'];top=g
 if kind=='openbase':
    low=p['pilotis']['diagnostic_m']
    if id.startswith('C'):
        a=g.intersection(box(g.bounds[0]-1,g.bounds[1]+2.9,g.bounds[2]+1,g.bounds[3]+1))
        book.plate(group,id,'北侧候选实墙','stone',a,low,0)
    book.plate(group,id,'主体 · 架空首层另核','concrete',g,h,low)
    grid=g.buffer(-1.25,join_style='mitre')
    for s in getparts(grid):
        for k in np.arange(0,s.length,6.3):
            pos=s.exterior.interpolate(k);tube(book,'82 架空柱网占位',id,'仅支撑示意','post',pos.x,pos.y,.36,0,low,6)
 elif kind=='villa':
    top=shape(p['upper_plan']);m=p['upper_start_m'];book.plate(group,id,'折翼下部','stone',g,m,0);book.plate(group,id,'上部退台','concrete',top,h,m)
 elif kind=='college' and id=='H2' and p.get('step_run_anchors_px'):
    # Bands on the street side are supported by 37f/38f, not extrapolated around H1.
    deck=g
    for j in range(7):
        zz=h*j/7;Z1=h*(j+1)/7
        cuts=[poly((a-8 if a==3936 else a,1408,b,1510))for a,b,l in p['step_run_anchors_px'] if j>=l]
        top=clean(g.difference(sh.union_all(cuts)).buffer(-.5,join_style='mitre').buffer(.5,join_style='mitre'))
        if j:
            deck=deck.difference(top)
            if not deck.is_empty:book.plate(group,id,'分段退台','planting',deck,zz+.06,zz-.06)
        book.plate(group,id,'退入带窗','glazing',top.buffer(-.42,join_style='mitre'),Z1-.76,zz)
        book.plate(group,id,'白色连续挑板','limestone',top,Z1,Z1-.8)
        deck=top
 elif kind=='college':
    a=sh.union_all([Z[x]for x in p['setback_controls']])
    top=g.difference(a)
    book.plate(group,id,'围合低翼','concrete',g,h*.72,0);book.plate(group,id,'局部收进 · 层位推断','limestone',top,h,h*.72)
 elif kind=='F17':
    m=Z['BL-F17-NE'].intersection(g);top=g.difference(m)
    book.plate(group,id,'首层退界','glazing',g.buffer(-1.75,join_style='mitre'),4.6,0)
    book.plate(group,id,'下部双翼','glazing',g.buffer(-.48,join_style='mitre'),10.2,4.6);book.plate(group,id,'食堂高部','glazing',top.buffer(-.6,join_style='mitre'),h,10.2)
    for zg,plan in [(4.6,g),(10.2,g),(h,top)]:book.plate(group,id,'连续深挑檐','limestone',plan.buffer(.38,join_style='mitre'),zg+.03,zg-.68)
    book.plate(group,id,'退台种植','planting',m.buffer(-1.7),10.44,10.21)
    for p0 in np.arange(0,g.exterior.length,7):
        q=g.exterior.interpolate(p0);tube(book,group,id,'边柱节奏估计','limestone',q.x,q.y,.27,0,4.69,6)
 elif kind=='H5':
    x,y,X,Y=g.bounds
    book.plate(group,id,'退入基座','glazing',g.buffer(-1.55,join_style='mitre'),4.8,0)
    book.plate(group,id,'上翼','glazing',g,h,4.8)
    for hz in [4.8,10.15,h-.64]:book.plate(group,id,'水平上框','limestone',g.buffer(.31,join_style='mitre'),hz+.72,hz-.08)
    for u in np.arange(x,X,.95 if id.endswith('W')else 4.3):
        if not g.buffer(.2).covers(Point(u,y)):continue
        book.seg(group,id,'外格组 · 节奏为估计','silver'if id.endswith('W')else 'stone',(u,y-.18,4.8),(u,y-.18,h),.13,.39)
    if id.endswith('E'):
        for xx in [x+.26,X-.26]:book.seg(group,id,'石材进深框','limestone',(xx,y-.22,4.8),(xx,y-.22,h),1.03,1.25)
        for hz in [4.9,h-.46]:book.seg(group,id,'挑出矩形框','limestone',(x,y-.55,hz),(X,y-.55,hz),.91,.96)
    for j in np.arange(x+1,X-1,6.1):
        if g.buffer(.3).covers(Point(j,y)):tube(book,group,id,'挑空边柱','limestone',j,y+.43,.26,0,4.98,6)
 elif id in ('C17','C18'):
    x,y,X,Y=g.bounds
    book.plate(group,id,'檐下通透基座','glazing',g.buffer(-1.9,join_style='mitre'),5.2,0)
    book.plate(group,id,'二层餐厅','warm',g.buffer(-.35,join_style='mitre'),h-.27,5.1)
    book.plate(group,id,'挑檐','clay',g.buffer(1.5,join_style='mitre'),h,h-.42)
    book.plate(group,id,'餐厅带窗','glazing',g,9.95,6.46)
    for u in np.arange(x+.8,X,7.2):
        for v in [y+.7,Y-.7]:tube(book,group,id,'细柱 · 组距待核','silver',u,v,.19,0,5.24)
    book.plate(group,id,'柱顶挑出板','stone',g,5.32,4.96)
 elif kind=='hotel':
    book.plate(group,id,'塔体','glazing',g,h,9.1)
    for v in np.linspace(13,h-1,15):book.plate(group,id,'塔层环带 · 节奏推断','silver',g.buffer(.34),v+.24,v)
    book.plate(group,id,'椭圆冠盖 · 斜度未核','silver',g.buffer(.9),h,h-.68)
 elif kind=='hotelbase':book.plate(group,id,'交流中心裙房','stone',g,h,0)
 elif kind=='gate':
    book.plate(group,id,'两实脚','limestone',g,h,0);book.plate(group,id,'门梁','limestone',g.convex_hull,h,h-p['member_depth_est_m']);return
 elif kind=='teaching':
    low=poly((2560,1839,2752,2003));top=g.difference(low)
    book.plate(group,id,'首层与低平台','glazing',g,11.2,0);book.plate(group,id,'高翼','glazing',top,h,11.2)
    for t in [5.9,11.2,15.4,19.4]:
        book.plate(group,id,'浅色楼板横带','limestone',(g if t<=11.2 else top).buffer(.28),t,t-.65)
 elif kind=='labs':
    book.plate(group,id,'科研中心主体','stone',g,h,0)
    for t in [4.9,9.2,13.4,17.5]:
        book.plate(group,id,'水平窗带简化','glazing',g.buffer(.085),t+1.92,t)
    cx,cy=Z[p['dome']].centroid.coords[0]
    book.taper('35 学院外翼',p['dome'],'天文台示意','limestone',[ring_points(cx,cy,5.1*math.cos(t),5.1*math.cos(t),h+5.1*math.sin(t),N=32)for t in np.linspace(0,1.54,10)])
 else:book.plate(group,id,'楼脚包络','concrete',g,h,0)
 if kind not in ['hotel','H5']:
    book.plate(group,id,'结构顶界面','top',top,h+.04,h-.04)
 if id in ('C17','C18','H2'):return
 if kind in ['openbase','extrude','college','villa']and p.get('storeys_reported'):
    count=p['storeys_reported'];parts=[g,top]
    for l in range(1,count):
        z=l*h/count;part=top if z>h*.72 else g
        edges=part.buffer(.12,join_style='mitre').difference(part.buffer(-.15,join_style='mitre'))
        book.plate('45 报告层带示意',id,'层数示意 · 逐层高未量','floor',edges,z+.18,z-.06)

def residential(book,id,p,g):
 """One plausible massing on the station-facing side only. Use documented structural rhythm, no windows on blind sides."""
 q=p['north_mass'];x,y,X,Y=g.bounds;L=X-x;h=p['diagnostic_height_m'];lo=p['pilotis']['diagnostic_m'];depth=q['reveal_display_m']
 group='40 普通楼与组团'
 n=p['storeys_reported'];w=.15
 def rect(a,b,v,t):return box(x+a*L,v,x+b*L,t)
 plan=g.intersection(box(x-1,y-1,X+1,Y-depth))
 book.plate(group,id,'内退主体','concrete',plan,h,lo)
 if q['family']=='central':
    a,b=q['core_fractions']
    book.plate(group,id,'北侧外凸竖核 · 位置按屋面比','limestone',rect(a,b,Y-depth-.1,Y+.94),h,0)
    book.plate(group,id,'北核暗缝','glazing',rect(a+.031,b-.05,Y+.92,Y+.986),h-2,lo)
    runs=[(.015,a-.008),(b+.008,.984)]
    for j in [.035,.266,.714,.934]:
        book.plate(group,id,'转角竖向分隔 · 示意','ochre',rect(j,j+.022,Y-depth,Y-.20),h-1.6,lo)
    book.plate(group,id,'顶部设备间候选','limestone',rect(a,b,Y-depth-4,Y+.94),h,h-2.1)
 elif q['family']=='twins':
    a,b,c,f=q['core_fractions']
    for l,r in [(a,b),(c,f)]:book.plate(group,id,'凸起竖核 · 节奏推断','limestone',rect(l,r,Y-depth-.24,Y+.18),h,0)
    runs=[(.04,a),(b,c),(f,.96)]
 else:runs=[(.04,.93)]
 for l,r in runs:
    book.plate(group,id,'北向深色开间 · 无逐窗假定','glazing',rect(l,r,Y-depth-.12,Y-depth+.14),h-1.,lo)
 for j in range(1,n+1):
    t=h*j/n
    book.plate(group,id,'楼板投影估计','limestone',g.buffer(.13,join_style='mitre'),t,t-.25)
    if j<n:
        for a,b in runs:
            book.plate(group,id,'阳台区间','steel',rect(a,b,Y-.19,Y-.095),t+.71,t)
 book.plate(group,id,'屋面','top',g.buffer(-.95,join_style='mitre'),h+.01,h-.16)
 for c in [x+1.7,X-1.7]:
    for e in [y+1,Y-2.3]:tube(book,'82 架空柱网占位',id,'边柱估计','post',c,e,.33,0,lo,6)
 for c in np.arange(x+5.2,X-4.,7.2):
    for e in [y+2,Y-2.3]:tube(book,'82 架空柱网占位',id,'中间支撑未测','post',c,e,.30,0,lo,6)

