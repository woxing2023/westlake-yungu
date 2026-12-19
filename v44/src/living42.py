from massing import *
from wings42 import Kit
def register():
 from scipy.optimize import least_squares
 B=read(D/'building_profiles.json');c=read(D/'campus.json');O={p['id']:p for p in c['objects']};Z=geos(O)
 cam_z=1.62
 corners=np.array([[-582.895,-590.11,32.4],[-574.133,-646.03,32.4],[-582.895,-581.61,32.4],[-574.13,-659.17,32.4]])
 points0=np.array([[163,82],[901,187],[13,75],[1010,189]])
 def proj(w):
  x,y,a=w;X,Y,Z0=corners.T;D0=(X-x)*math.cos(a)+(Y-y)*math.sin(a);R=(X-x)*math.sin(a)-(Y-y)*math.cos(a)
  return np.c_[545+R/D0*545,545-(Z0-cam_z)*545/D0]
 opt=least_squares(lambda w:(proj(w)[:2]-points0[:2]).ravel(),[-620,-615,0])
 x,y,a=opt.x;points1=proj(opt.x)
 def inv(u,v):
  d=cam_z*545/(v-545);r=(u-545)*d/545
  return [x+d*math.cos(a)+r*math.sin(a),y+d*math.sin(a)-r*math.cos(a)]
 feet=np.array([inv(365,628),inv(550,638)])
 # Nine frames are a V27 rule. 23b confirms a row but not the hidden end.
 start=feet[:,0].mean();center=feet[:,1].mean()
 rect=box(start-.45,center-1.92,start+16.55,center+1.92)
 source='23b C1西端牌、左侧暖白板/铜橙竖框与中间白色折廊，23l/r 同站。SAT25 C1/C2 相邻错台。23f 反看低厅。'
 r=dict(source=source,station_count=1,camera_basis='近似无俯仰90°方幅，图像归一到1090，身高先验1.62m，楼高取两楼报告32.4m。',fit_top_corners_m=corners,picks1090=points0,projected1090=points1,checks='前两点拟合，另两点仅留验。楼号未在右侧直接读出。',error1090=np.linalg.norm(points1-points0,axis=1),eye=[x,y,cam_z],turn_rad=a,feet=feet,approx_center_y=center,approx_start=start,source_asset='V37.1 继承 V27 · 住宅 · 橙框门与九榀折廊 / _work/v27/fronts.py:146–166',asset_class='B',notes='保留杆件构造，不沿用旧坐标或旧北侧推断。门架数、视高、廊深、朝向和路径止点为暂定，无外推通道。C2只按西端及朝C1的可见侧建模。')
 dump(D/'residence23.json',r,True)
 core=read(D/'production.json');queue=core['buildings'];delta=read(D/'delta42.json')
 B['C2']['facades'].append(dict(uid='C2',status='inferred',source=source,side='N/W conditional',notes='对角高度与门前相对位置支持C1相对楼，非楼牌确认。后侧与入口留未知。',features=dict(estimate='窗数和阳台进深未测')))
 B['C1']['exterior42']['position_review']='23b 端墙双角约束，西端入口和长边位置仍估。'
 queue['C2'].update(active_parts='朝向C1的长面、近端分层及转角橙框',binding='23b 中右，楼牌未直接读出。北面为推定，背面仍是体量。',needs='C2牌号及另一面实景',rule_source='master/residence23.json',model_stage='部分正式生产')
 queue['C2']['evidence'].append(dict(status='inferred',source=source,side='N/W'))
 delta['C2']=dict(key='C2',prior='仅诊断体量',stage='部分正式生产',source='master/residence23.json',position='BL-C2-F',limits='角点条件约束。保留右楼身份推定，不做背面开窗或门。',source_evidence=source,photo_date='未知')
 B['C2']['exterior42']=delta['C2']
 core['keys_with_components']=sorted(set(core['keys_with_components'])|{'C2'})
 core['systems']['23站廊架']=dict(stage='部分正式生产',bound='重复折架只表达外形，具体位置及数量为推定，76集合。')
 old=O['FAC-23'];old.update(notes='未按旧服务亭位置迁入。V42 仅将可见白色框架另设推定位置，两座低楼身份继续待核。')
 rec=dict(id='V42-C-ARCADE',kind='shelter',name='公寓间尖顶廊架候选投影',geometry=geo(rect),bounds_px=px(rect).bounds,bounds_m=rect.bounds,parent='FAC-23',source=source,status='inferred',notes='估计 ±3–5 m。柱列不是导航边。',properties={'level':'G','entry':'unknown'},use='provisional',evidence_status={'existence':'observed','plan':'inferred'})
 if rec['id']not in O:c['objects'].append(rec)
 else:O[rec['id']].update(rec)
 # Only the observed narrow apron is reconsidered. No other inferred connections.
 g=grd(D);surfaces=read(D/'ground.m.json');strip=clean(rect.difference(sh.union_all([g[k]for k in ['foot','water','road','reserve','red','plaza','path','stone']])))
 for k,h in g.items():
  if k=='plaza':g[k]=clean(h.union(strip))
  elif h.intersects(strip):g[k]=clean(h.difference(strip))
 for t in surfaces:
  k=t['kind'];t['geometry']=geo(g[k]);t['area_m2']=g[k].area
  if k=='plaza'and 'V42-C-ARCADE' not in t['members']:t['members'].append('V42-C-ARCADE')
  if k=='plaza':O['LIP-plaza']['geometry']=geo(g[k].boundary)
 dump(D/'ground.m.json',surfaces)
 v=read(D/'vegetation.json');v['sites']=[t for t in v['sites']if rect.distance(Point(t[1:3]))>1.15]
 dump(D/'vegetation.json',v)
 c['living']='residence23.json'
 dump(D/'campus.json',c);dump(D/'building_profiles.json',B);dump(D/'production.json',core,True);dump(D/'delta42.json',delta,True)
 table(K/'生产队列.csv',['位置键','建筑','分级','已生成','定位约束','待补','来源'],[[i,v['name'],v['model_stage'],v['active_parts'],v['binding'],v['needs'],v.get('rule_source',v['source_path'])]for i,v in queue.items()])
 q=read(D/'cameras.json');q['Court23']=dict(eye=[x,y,cam_z],target=[x+65*math.cos(a),y+65*math.sin(a),cam_z],role='23b 双楼角点条件拟合，保持90°原方幅',fov=90,size=[1152,1152])
 q['Court23-reverse']=dict(eye=[x,y,cam_z],target=[x-65*math.cos(a),y-65*math.sin(a),cam_z],role='23f 反向留验，未用于平移',fov=90,size=[1152,1152])
 q['C-pair']=dict(eye=[-632,-620,42],target=[-541,-614,6],role='C1与相邻楼候选',fov=76,size=[1320,792])
 dump(D/'cameras.json',q,True)
 print('station',opt.x,points1,'moved',strip.area,rect.bounds)
def blocks(book,id,p,g):
 kit=Kit(book,'45 生活区 / '+id,id);h=p['diagnostic_height_m'];n=int(p['storeys_reported']);pitch=h/n;x,y,X,Y=g.bounds
 # White end without dummy windows. All unseen sides use a quieter recessed envelope.
 book.plate(kit.layer,id,'内退楼芯及未核侧面','ceramic',g.buffer(-.45,join_style='mitre'),h,0)
 faces=sh.orient_polygons(g).exterior.coords
 for a,b in zip(list(faces),list(faces)[1:]):
  a=np.array(a);b=np.array(b);length=np.linalg.norm(b-a);u=(b-a)/length;out=np.array([u[1],-u[0]])
  if out[0]<-.9:
   kit.block('端部整片浅色板墙','ceramic',(*((a+b)*.5-out*.16),h/2),(length,.38,h),u)
   for j in range(n):
    v=(a+b)*.5+out*.037;kit.block('端面组装缝','seam',(*v,j*pitch+.087),(length,.014,.016),u)
   if id=='C1'and abs(a[0]-x)<.2:
    yy=y+6.19
    for d in (-1.56,1.56):kit.block('门前铜色框 · 定位待核','terracottaDoor',(x-.36,yy+d,1.78),(.93,.265,3.5))
    kit.block('入口暗面 · 暂定','labGlass',(x-.08,yy,1.5),(.17,3.12,3.01))
    kit.block('雨篷 · 推定','silver',(x-1.02,yy,3.41),(2.56,5.76,.193))
   continue
  if abs(u[0])<.98 or length<15:continue
  front=(id=='C1'and out[1]<0)or(id=='C2'and out[1]>0)
  visible=front or id=='C1'
  count=max(4,round((length-2.0)/3.47));span=(length-1.42)/count
  def bay(tag,mat,start,width,offset,depth,z,r):
   pt=a+u*start+out*offset
   kit.block(tag,mat,(*pt,z),(width,depth,r),u)
  for j in range(n):
   z=j*pitch
   bay('悬板与阴影线','limestone',length/2,length-.04,-.035,.96,z+.16,.307)
   if not visible:continue
   for k in range(count):
    off=.71+(k+.5)*span;bal=(k%3==1 or k%4==0)and j>0;dep=.229 if bal else .125
    bay('深窗及凹格','labGlass3'if (k+2*j)%6 else 'labGlass2',off,span-.12,-.344,.213,z+pitch*.52,pitch-.59)
    bay('细分隔','frame',off,.057,-.162,.204,z+pitch*.5,pitch-.61)
    bay('窗边白框','limestone',off-span*.5,.18,-.08,.883,z+pitch*.5,pitch)
    bay('上窗档','zinc',off,span-.08,-.174,.147,z+pitch-.83,.059)
    if bal:
     bay('阳台栏板 · 分格推定','rail',off,span-.25,.335,.057,z+.739,.97)
     bay('阳台扶手','metal',off,span-.27,.335,.079,z+1.245,.065)
    else:bay('浅色窗台','concrete',off,span,-.055,.48,z+.59,.48)
  if visible:
   for k in range(2,count,4):
    at=.71+(k+.5)*span
    for t in (at-span/2,at+span/2):bay('铜橙纵框','terracottaDoor',t,.264,.328,.39,h*.548,h*.907)
    bay('铜橙收头','terracottaDoor',at,span+.26,.324,.39,h-.043,.43)
 for j,frac in enumerate((.255,.756)):
  p0=x+(X-x)*frac;u=g.intersection(box(p0-4.2,y+2,p0+4.2,Y-1.59)).buffer(-.64,join_style='mitre')
  book.plate(kit.layer,id,'双组出屋面 · SAT25估计','limestone',u,h+1.68,h)
  book.plate(kit.layer,id,'屋面低构筑物收边','zinc',u.buffer(-.22,join_style='mitre'),h+1.76,h+1.65)
 book.plate(kit.layer,id,'压顶和检修面','roofStone',g,h+.021,h-.29)
 kit.flush()
def trellis(book,Z):
 r=read(D/'residence23.json');x=r['approx_start'];y=r['approx_center_y'];ly='76 位置待核 / 23站折廊';ident='V42-C-ARCADE'
 for i in range(9):
  a=x+2*i
  for s in [-1,1]:
   yy=y+s*1.671
   book.seg(ly,ident,'V27 构造 · 方柱','alloyLight',(a,yy,0),(a,yy,2.72),.211,.174)
   book.seg(ly,ident,'V27 构造 · 人字梁','alloyLight',(a,yy,2.651),(a,y,4.238),.23,.21)
   book.plate(ly,ident,'脚板','zinc',box(a-.146,yy-.123,a+.146,yy+.123),.069,0)
 for s in [-1,1]:
  yy=y+s*1.671;book.seg(ly,ident,'纵向上拉杆','zinc',(x,yy,2.611),(x+16,yy,2.611),.073)
if __name__=='__main__':register()

