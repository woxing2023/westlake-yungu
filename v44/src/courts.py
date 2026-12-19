from core import *
from shapely.ops import substring
SRC='读片/27l.jpg 5760方幅下部，导览创建与拍摄日不同，拍摄日未知。V39/raw/campus.png 2025-02-24 原片 x3559–3808,y3303–3677'
def register(c,O,G,Z,network,put,paint):
 import cv2
 # survey inputs, indices referenced to lower 1600 x 520 preview, raw pixels stored below
 yard=Z['SP-E-AREA-BBANK-01'];x,y,X,Y=yard.bounds
 pixels=np.array([[386,107],[944,139],[968,401],[129,319]],float)
 corners=np.array([[x,y],[x,Y],[X,Y],[X,y]])
 H=cv2.getPerspectiveTransform(pixels.astype('f'),corners.astype('f'))
 def unproj(q):return cv2.perspectiveTransform(np.array(q,np.float32)[None],H)[0]
 K=np.array([[800.,0,800],[0,800,800],[0,0,1.]])
 _,r,t=cv2.solvePnP(np.c_[corners,np.zeros(4)],pixels+[0,1080],K,None,flags=cv2.SOLVEPNP_IPPE)
 R=cv2.Rodrigues(r)[0];p=(-R.T@t).ravel()
 # Use the same focal length and true square frame for review, with no camera changes between builds.
 pose=dict(eye=p.tolist(),target=(p+100*R[2]).tolist(),fov=90,size=[1440,1440],role='27l 球场局部四角条件拟合，独立于V38前视的站心假设，不可当新站。滚转近似0。',source='读片/27l.jpg')
 check=np.array([[452,137],[634,149],[836,159],[394,199],[610,215],[817,236],[291,286],[573,311],[840,342]])
 expected=np.array([Z[f'SP-E-MARK-BB-MAIN-{j:02}'].envelope.centroid.coords[0] for j in (7,4,1,8,5,2,9,6,3)])
 vals=unproj(check)
 routes=[('13S',[[369,339],[296,438]],-466.7,3.94),('13N',[[655,369],[619,480]],-432.5,4.12)]
 evidence=dict(source=SRC,camera=pose,pixel_definition='preview origin (0,1080) in 1600 face. Multiply the complete image coordinates by 3.6 for source.',corner_px_raw=(pixels+[0,1080])*3.6,corner_m=corners,H=H,centre_checks_px=check,independent_of_fit_m=expected,centre_from_photo_m=vals,offset_m=np.linalg.norm(expected-vals,axis=1),limits='核验为同一平面其他球场线位与目视中心差。相对位置估计1–3m，绝对位置未知。场外不外推。单站条件高度与V38站心有冲突。',interpretation='原建议三条中红带在球场北侧，对应 RN-I06，拒绝重复生成。两条入口直径由正射中 x约3760–3805 两条灰色短带及27l同证。并非确认2025拍摄后才施工。I10/11 穿场旧轴持续撤下。',paths=[])
 green=Polygon([(X,y+1),(69.8,y+1),(69.7,Y+1.3),(X,Y+1.3)])
 paint('V41-SPORT-BED','planting','篮球场外景观带',green,'27l 直接可见环形座台、植床与灰路，细小树池和边界未量。',[k for k in G if '-'in k],SRC)
 curb=G['road'].intersection(box(65,y-1,85,Y+1))
 ref=Z['RN-I02'];new=[]
 for name,uv,cy,w in routes:
  left,right=unproj(uv)
  tx=curb.intersection(LineString([(65,cy),(85,cy)])).bounds[0]
  axis=LineString([(X,cy),(tx,cy)]);code='V41-R-I'+name;face='V41-P-I'+name
  mask=box(X,cy-w/2,73,cy+w/2).difference(curb)
  paint(face,'path','篮球场东侧浅灰短道 '+name,mask,'两侧边见27l，宽3–5米估计，止于路缘。',source=SRC)
  put(code,'axis','东场门至路缘 '+name,axis,'仅为物理接面，不延伸到车行面。',SRC,'network',dict(length_m=axis.length,width_prior_m=w,width_range_est_m=[3,5],surface=face,mode='walk',material='path',level='G',curve='line',control_px=sh.get_coordinates(px(axis)).tolist()))
  O[code]['evidence_status'].update(existence='observed',connection='visible to court edge and road margin',access='unknown')
  sta=ref.project(Point(tx,cy));n='NJ-V41-'+name
  j=dict(id=n,a=code,b='RN-I02',station_m=[axis.length,sta],point_a=geo(Point(tx,cy)),point_b=geo(ref.interpolate(sta)),separation_m=abs(tx-ref.interpolate(sta).x),relation='terminal_on_apron',blocked=True,evidence='触及道路边缘，无跨路、无授权推断。'+SRC,traffic_permission='unknown')
  network['junctions'].append(j);new.append((sta,n))
  for side,pt,nodes in [('start',Point(X,cy),[]),('end',Point(tx,cy),[n])]:
   network['terminals'].append(dict(axis=code,end=side,geometry=geo(pt),joints=nodes,anchor='SP-E-AREA-BBANK-01' if side=='start'else 'RN-I02',status='court_gate'if side=='start'else 'curb_stop',material_touch=['path','sport' if side=='start'else 'road'],access='unknown'))
  network['segments'].append(dict(id=code+'-S00',axis=code,start_m=0,end_m=axis.length,from_nodes=['start'],to_nodes=[n,'end'],geometry=geo(axis)))
  evidence['paths'].append(dict(id=code,face=face,y=cy,width=w,center=geo(axis),raw_px=(np.array(uv)+[0,1080])*3.6,est_before_edge_snap_m=[left,right]))
 old=next(v for v in network['segments'] if v['id']=='RN-I02-S00')
 network['segments'].remove(old)
 marks=[(0,old['from_nodes'])]+[(sta,[n])for sta,n in sorted(new)]+[(old['end_m'],old['to_nodes'])]
 for j,((a,u),(b,v))in enumerate(zip(marks,marks[1:])):
  network['segments'].append(dict(id='RN-I02-S00-'+str(j),axis='RN-I02',start_m=a,end_m=b,from_nodes=u,to_nodes=v,geometry=geo(substring(ref,a,b))))
 O['RN-I02']['properties']['junctions']=list(dict.fromkeys(O['RN-I02']['properties']['junctions']+[n for _,n in new]))
 # continuous landscape path at the east edge seen on 27l. Stop at the last visible seating area.
 from scipy.interpolate import CubicSpline
 ctrl=np.array([[54,411],[131,375],[212,364],[290,395],[367,402],[401,410],[464,446],[526,439],[611,412],[670,407],[751,437],[812,465],[887,457],[978,447],[1028,446]])
 q=unproj(ctrl);q[:,0]=np.clip(q[:,0],59.1,67.8);curve=LineString(CubicSpline(np.arange(len(q)),q)(np.linspace(0,len(q)-1,190)))
 paint('V41-I2-GARDEN','path','球场东侧花园浅色弯径',curve.buffer(.64,cap_style='flat').intersection(box(X,-499.4,69.2,-392.5)),'可见段按27l园路中心估计，宽约1.3米，不生成遮挡部分。独立景观步面，未承诺导航。',source=SRC)
 evidence['garden']=dict(centers=q,source_preview=ctrl,surface_only=True,stop='画面止点，弯曲半径、树池及座台进深未测。')
 dump(D/'sports27.json',evidence,True)
def install(book,G,Z):
 from massing import ring_points,tube
 info=read(D/'sports27.json');gid='SP-E-AREA-BBANK-01';g=Z[gid];x,y,X,Y=g.bounds
 group='16 体育园 · 场门及街景'
 for k in Z:
  if k.startswith(('SP-E-MARK-BB-MAIN-','SP-E-MARK-TENNIS-')):
   game='BB-'in k
   u,v,U,V=Z[k].bounds;core=box(u,v,U,V)
   # white lines at 31 mm retained from master
   book.plate(group,k,'实景蓝色场芯','ballBlue' if game else 'tennisBlue',core,.021)
   if game:
    def ti(x,y,r,z,Z):book.taper(group,k,'球架 · 位置推定','teal',[ring_points(x,y,r,r,h,N=10)for h in [z,Z]])
    for yy,s in [(v,1),(V,-1)]:
     cx=(u+U)/2;cy=yy+s*1.13
     bed=box(cx-2.4,min(yy,yy+5.51*s),cx+2.4,max(yy,yy+5.51*s))
     book.plate(group,k,'篮下区域 · 尺寸估计','playGreen',bed,.024)
     book.seg(group,k,'球架 · 位置推定','teal',(cx,yy-.68*s,.028),(cx,yy-.68*s,2.65),.16)
     book.seg(group,k,'球架 · 悬挑','teal',(cx,yy-.68*s,2.45),(cx,cy,3.31),.112)
     book.seg(group,k,'篮板 · 尺度估计','white',(cx-.86,cy,3.49),(cx+.86,cy,3.49),.075,1.03)
     ring=ring_points(cx,cy+.265*s,.23,.23,3.052,N=14)
     for a,b in zip(ring,np.roll(ring,-1,axis=0)):book.seg(group,k,'篮圈','clay',a,b,.037)
 # Green posts and wire screens are cut around each of the two entrances, never across the walk.
 edge=g.boundary
 for rec in info['paths']:edge=edge.difference(Z[rec['face']].buffer(.14))
 for ln in getparts(edge,'LineString'):
  for a,b in zip(list(ln.coords),list(ln.coords)[1:]):
   n=max(1,round(math.dist(a,b)/3.25));a=np.array(a);b=np.array(b)
   for i in range(n+1):
    pt=a+(b-a)*i/n
    book.seg(group,gid,'围网立杆 · 高估计','teal',(*pt,.02),(*pt,3.92),.067)
   for z in [.14,1.92,3.86]:book.seg(group,gid,'围网横梁','teal',(*a,z),(*b,z),.054)
   book.wall(group,gid,'透空围网 · 网目推断','meshwire',LineString([a,b]),.14,3.86)
 for rec in info['paths']:
  uid=rec['face'];geom=Z[uid]
  # Two ends at different physical boundaries. Do not connect the road axis to a crossing.
  assert geom.distance(G['road'])<.002 and geom.distance(g)<.002 and geom.intersection(g).area<.001
 for yy in [y+3,y+35,y+67,Y-3]:
  for xx in [x+1.15,X-1.15]:
   if any(abs(yy-h['y'])<2.45 for h in info['paths']):continue
   tube(book,group,gid,'场灯列 · 数量高度估计','steel',xx,yy,.086,.02,9.05,9)
   for off in [-.48,.48]:book.seg(group,gid,'场灯头','silver',(xx,yy+off-.35,8.84),(xx,yy+off+.35,8.84),.36,.31)

