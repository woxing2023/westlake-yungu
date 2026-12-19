from core import *
def update():
 c=read(D/'campus.json');o={i['id']:i for i in c['objects']};z=geos(o);g=grd(D)
 r=read(D/'residence23.json');x=r['approx_start'];y=r['approx_center_y']
 # Both planted strips are visible in 23b. Keep all road and path limits.
 mask=clean(box(-606.5,-619.44,-521,-607.1).difference(z['V42-C-ARCADE'].buffer(.12)))
 selected=clean(mask.intersection(sh.union_all([g[k] for k in ['C-crown','C-shadow','D-green','B-green','A-review','D-edge','B-edge']])))
 for k in g:
  if k=='green_est':g[k]=clean(g[k].union(selected))
  elif g[k].intersects(selected):g[k]=clean(g[k].difference(selected))
 h={'id':'V42-LAWN-23','kind':'planting','name':'公寓间廊架两旁树草带','parent':'FAC-23','source':'23b 中部两侧、SAT25 x约1126–1459 y4091–4143，冠下未证，范围估计','status':'inferred','use':'planting appearance only','evidence_status':{'plan':'inferred','vertical':'unknown'},'geometry':geo(selected),'bounds_m':selected.bounds,'bounds_px':px(selected).bounds,'properties':{'estimated_area_m2':selected.area}}
 c['objects'].append(h)
 data=read(D/'ground.m.json')
 for t in data:
  k=t['kind'];t.update(geometry=geo(g[k]),area_m2=g[k].area)
  if k=='green_est':t['members'].append(h['id'])
 old=grd(Path('../云谷校区-V41/master'));pr=read(D/'provisional_cover.json')
 pr.update(area_m2=g['green_est'].area,source_classes_m2={k:round(v.intersection(g['green_est']).area,3) for k,v in old.items() if k.startswith(('A-','B-','C-','D-'))},source='V41 估计植被带及V42 23站场地局部。旧待核仍需实证。')
 v=read(D/'vegetation.json');seed=np.random.default_rng(2309);near=z['V42-C-ARCADE'].buffer(.64)
 for rec in v['sites']:
  a,b=rec[1:3]
  if (-608<a<-532 and -656<b<-573) or (-574<a<-485 and -530<b<-454) or (-365<a<-280 and -703<b<-649) or (-143<a<-85 and -389<b<-317):
   if rec[8]=='group':rec[8]='leafy'
   if selected.covers(Point(a,b)):rec[0]=h['id']
 for X,Y in [(-602.8,-617.83),(-596.4,-617.83),(-592.1,-609.4),(-584.55,-610.2),(-573.7,-616.9),(-558.1,-613.6)]:
  if not selected.covers(Point(X,Y))or near.intersects(Point(X,Y))or any(math.dist([X,Y],a[1:3])<2.8 for a in v['sites']):continue
  v['sites'].append([h['id'],X,Y,float(seed.uniform(5.3,8.6)),float(seed.uniform(3.4,5.7)),int(seed.integers(0,6)),float(seed.uniform(.03,6)),1,'leafy','23b 公寓间草坪两边行树、树撑，树种和逐株均估计'])
 v['sites']=[a for a in v['sites']if not near.covers(Point(a[1:3]))]
 r['reverse_check']=dict(source='读片/23f.jpg 中间和23r右侧。23b朝向推定后，反面为朝广场带玻璃与铜橙竖条的低厅，不应生成整面暗墙。',binding='C19东头和C16南头为候选。侧向屋盖与进深仍未核，不以23f确认完整外形。',temporary_land_m2=selected.area)
 c['living']='residence23.json';dump(D/'campus.json',c);dump(D/'ground.m.json',data);dump(D/'provisional_cover.json',pr,True);dump(D/'vegetation.json',v);dump(D/'residence23.json',r,True)
 p=read(D/'production.json')
 for id in ['C16','C19']:
  p['buildings'][id]['active_parts']='按23站反向复核的临场玻璃门与橙色肋。仍是候选。'
 p['buildings']['C1']['active_parts']='23站端墙、分层阳台及近侧门廊'
 p['buildings']['C1']['rule_source']='master/residence23.json'
 dump(D/'production.json',p,True)
 table(K/'生产队列.csv',['位置键','建筑','分级','已生成','定位约束','待补','来源'],[[i,v['name'],v['model_stage'],v['active_parts'],v['binding'],v['needs'],v.get('rule_source',v['source_path'])]for i,v in p['buildings'].items()])
 print(len(v['sites']),selected.area)
def facing(book,id,g,Z,cfg):
 from wings42 import Kit
 layer='78 原型待对号 / '+id;U=Kit(book,layer,id)
 roof=Z[cfg['roof_id']]
 if id=='C19':
  side=g.buffer(-cfg['glass_inset'],join_style='mitre');X=side.bounds[2];y0=side.bounds[1];y1=side.bounds[3];top=cfg['eave_z']-cfg['fascia_drop']-.05
  def xy(u,n):return [X+n,u]
  turn=(0,1)
 else:
  side=clean(roof.buffer(-cfg['glass_inset'],join_style='round').intersection(g.buffer(-.65,join_style='round')))
  Y=side.bounds[1];y0=side.bounds[0];y1=side.bounds[2];top=cfg['soffit_bottom']-.19
  def xy(u,n):return [u,Y-n]
  turn=(1,0)
 def beam(t,m,u,n,w,d,z,h):
  U.block(t,m,(*xy(u,n),z+h*.5),(w,d,h),turn)
 width=y1-y0;center=(y0+y1)*.5
 for sgn in (-1,1):
  u0=center+sgn*width*.362
  beam('实色边框','alloyLight',y0+.16 if sgn==-1 else y1-.16,.08,.31,.32,.03,top-.04)
  beam('格栅内墙','warm',u0,.085,width*.164,.16,.04,top-.04)
  for u in np.linspace(u0-.091*width,u0+.091*width,round(.182*width/.218)):
   beam('端头暖色竖格栅 · 照片原型','terracottaDoor',u,.305,.096,.42,.11,top-.15)
  beam('沿街门扇竖框','silver',center+sgn*1.57,.165,.086,.16,.02,3.61)
  beam('分缝','zinc',center+sgn*.053,.165,.064,.158,.02,3.61)
  beam('门把手','silver',center+sgn*.23,.271,.035,.045,.87,1.22)
 for h in [.095,3.58,top-.14]:
  beam('低厅横梁','silver',center,.14,width*.54,.129,h,.097)
 for u in np.linspace(center-width*.269,center+width*.269,9):
  beam('玻璃竖梃','frame',u,.12,.068,.116,.11,top-.11)
 U.flush()
def enrich(book,Z,G):
 from massing import tube
 layer='76 位置待核 / 23站折廊';uid='V42-C-ARCADE'
 # The field photo shows a rectangular module throughout the light stone forecourt.
 region=box(-633,-628,-583,-591).intersection(G['plaza'].union(G['path']))
 rows=[box(-633,y,-583,y+.012)for y in np.arange(-628,-591,.805)]+[box(x,-628,x+.011,-591)for x in np.arange(-633,-583,1.22)]
 book.plate(layer,uid,'23b可见石缝 · 尺寸估计','slatePaver',clean(sh.union_all(rows).intersection(region)),.006)
 for x,y in [(-605.8,-609.24),(-600.2,-620.4),(-591.2,-595.35),(-571.2,-599.84)]:
  for radius,z,Z1,m in [(.073,0,3.71,'frame'),(.102,3.71,3.78,'zinc'),(.181,3.78,3.97,'opal'),(.216,3.97,4.024,'silver')]:tube(book,layer,uid,'两侧灯杆 · 型式见23b',m,x,y,radius,z,Z1,12)
 # open 23b pergola never gets a roof or a through-access claim
 return
if __name__=='__main__':update()

