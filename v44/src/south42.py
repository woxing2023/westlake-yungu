from core import *
from shapely.ops import substring
T=Path('../云谷校区-V41/master')
def setup():
 c=read(D/'campus.json');q={r['id']:r for r in c['objects']};Z=geos(q)
 from copy import deepcopy
 before=read(T/'campus.json');old={r['id']:r for r in before['objects']};g=grd(T);cells=read(T/'ground.m.json');n=read(T/'network.json')
 src='SAT25 campus.png x2254–2330 y4502–4542，石面亮条 x2275–2310 y4521–4524。站02_core 原幅 2752×1960 水平120°，正面照片日期未知。07b 反看南轴。'
 # Native white strip vs. actual foreground/background magnification. Same four letters, distinct support and independent new scale.
 cx,cy=xy(2292,4522.3);xc,yc=xy(2289.5,4441)
 island=LineString([xy(2274,4522.3),xy(2310,4522.3)]).buffer(5.14,quad_segs=25)
 width=35.3*S;thick=.79;yfront=cy-thick/2
 stone=box(cx-width/2,yfront,cx+width/2,cy+thick/2)
 # Orthophoto reference points did not represent the real wall nor a walkable crossing.
 def change(k,kind,title,h,m):
  e=q.get(k)
  if e is None:e=dict(id=k,parent='S-GATE',properties={});c['objects'].append(e);q[k]=e
  e.update(name=title,kind=kind,status='inferred',geometry=geo(h),bounds_m=h.bounds,bounds_px=px(h).bounds,source=src,use='V42',notes=m,evidence_status=dict(existence='observed',plan='inferred SAT25',vertical='estimated',access='unknown'))
 change('FAC-PT06','landmark','南门题名石中心',Point(cx,cy),'取代此前约在车道边的地标锚点。')
 change('V42-OVAL','planting','门外长圆形花岛',island,'外缘与题名石分离；外边宽约20米，花色按02。')
 change('V42-TITLE','foot_detail','独立题名石',stone,'石体长度取卫片亮条，原题字作为轮廓重制，禁止套旧石体位置。')
 for k in ('path','road','plaza'):
  g[k]=clean(g[k].difference(island))
 g['planting']=clean(g['planting'].union(island.difference(stone)));g['foot']=clean(g['foot'].union(stone))
 # A change in material does not remove the vehicle contact from the network.
 apron=clean(poly((2176,4444,2408,4502)).intersection(g['road']))
 change('V42-APRON','surface_detail','中轴过车面转浅石铺',apron,'SAT25及02f、07b。无额外过街授权。')
 oldg=shape(old['SF-S13']['geometry']);ret=clean(oldg.difference(island))
 change('SF-S13','path','门前中轴铺地，扣除花岛',ret,'图形物理扣除，不能从题名墙中间直走。')
 q['SF-S13']['properties']['projection_area_m2']=ret.area
 orig=shape(old['RN-S13']['geometry']);rest=list(getparts(orig.difference(island.buffer(.024)),'LineString'));assert len(rest)==2
 south,north=sorted(rest,key=lambda a:a.centroid.y)
 ref='RN-S13';extra='V42-S13-S'
 for k,line0,note in [(ref,north,'北段止于岛北缘，过车面仍待核。'),(extra,south,'南段止于岛南缘。铺装两侧可见，不猜测指定绕行轴。')]:
  change(k,'axis','中轴物理可见段',line0,note)
  props=deepcopy(old[ref]['properties']);props.update(control_px=sh.get_coordinates(px(line0)),profile_m=[[0,9],[line0.length,9]],length_m=line0.length,surface='SF-S13',junctions=props['junctions']if k==ref else [],method='mask by V42-OVAL');q[k]['properties']=props
 n['segments']=[r for r in n['segments']if r['axis']!=ref]
 n['terminals']=[r for r in n['terminals']if r['axis']!=ref]
 for r in n['junctions']:
  if ref not in [r['a'],r['b']]:continue
  idx=int(r['b']==ref);r['station_m'][idx]=north.project(shape(r['point_b'if idx else'point_a']))
  assert abs(r['separation_m']-shape(r['point_b']).distance(shape(r['point_a'])))<.01
 for key,h in [(ref,north),(extra,south)]:
  end_j=['NJ-fdaef965fba4'] if key==ref else []
  for side,coord in [('start',h.coords[0]),('end',h.coords[-1])]:
   closed=bool(island.distance(Point(coord))<.1)
   n['terminals'].append(dict(axis=key,end=side,geometry=geo(Point(coord)),joints=end_j if side=='end'else [],anchor='V42-OVAL' if closed else None,status='island_stop'if closed else 'join' if key==ref else 'plaza_contact',material_touch=['plaza','path'],access='unknown'))
  n['segments'].append(dict(id=key+'-S00',axis=key,start_m=0,end_m=h.length,from_nodes=['start'],to_nodes=end_j+['end'],geometry=geo(h)))
 for rec in cells:
  k=rec['kind']
  if k in ('foot','plaza','planting','road','path'):
   rec.update(geometry=geo(g[k]),area_m2=g[k].area)
   if k in ['foot','planting']:rec['members'].append('V42-TITLE' if k=='foot'else 'V42-OVAL')
   if 'LIP-'+k in q:q['LIP-'+k].update(geometry=geo(g[k].boundary),source='V42 ground.m.json / GR-'+k)
 # Gate is raised from the wall foot, not from the imagery of the eaves.
 path=Path('work/commons/commons42.json');r=read(path)
 base=r['objects']['S-GATE']['parameters'];tw=base['title_wall'];scope=r['south_inscription']
 original=read(D/'gate42.json')['v41_candidate']if (D/'gate42.json').exists()else dict(frame_front_y=base['front_y'],wall=deepcopy(tw),sign=deepcopy(scope),island_anchor_px=old['FAC-PT06']['bounds_px'])
 base.update(axis_x=xc,front_y=yc,back_y=yc+7.5,base_z=0.0)
 tw.update(center_x=cx,half_width=width*.5,front_y=yfront,back_y=cy+thick*.5,base_z=.003,top_z=1.135)
 scope.update(center_x_m=cx,center_z_m=.613,facade_front_y_m=yfront,decal_front_y_m=yfront-.026,clearance_from_solid_m=.026,plane_width_m=width*.475,plane_height_m=width*.475*202/1203,plane_z_bottom_m=.613-width*.475*101/1203,plane_z_top_m=.613+width*.475*101/1203,opaque_glyph_width_m=width*.475*1167/1203,opaque_glyph_height_m=width*.475*185/1203,source_rule=src,collision_check='按V42新石面重定。用轮廓浅浮雕，最外面距石面26mm估计。',status='2025底图与站02推定，直接替代撤销的旧参数。')
 r['objects']['S-GATE']['reanchor']=dict(body='BL-S-GATE-F 双脚，顶盖不决定落地。',title='V42-TITLE，新平面与花岛从影像重定。',status='旧版门框的折面结构仍可用，题名石尺度与退距不继承。')
 r['objects']['S-GATE']['estimate_bounds_m']['title']='卫片亮条约35像素即9米，估计范围8–10.5m。花境及门槛绝对高程未知。'
 dump(path,r,True)
 # Source image evidence for traffic-facing inset in plaza and north/south lawns.
 c['gate42']='gate42.json'
 dump(D/'campus.json',c);dump(D/'network.json',n);dump(D/'ground.m.json',cells)
 f=2752/(2*math.tan(math.pi/3));estimate_frame=f*44/1120;estimate_stone=f*width/618
 dump(D/'gate42.json',dict(source=src,v41_candidate=original,base=[xc,yc],title=tw,skyline_width_px=1120,title_width_px=618,nameplate_length_m=width,face_to_frame_m=yc-yfront,photo_scale_check_m=[estimate_frame,estimate_stone,estimate_frame-estimate_stone],residual_depth_m=yc-yfront-(estimate_frame-estimate_stone),note='02_core 约 x800–1920 门顶，x1059–1677 石体，两物不共面。HFOV及44m参照为条件，单张透视不作尺度测量。前后约两米差异保留。花境颜色为照片当时状态。',island_footprint=geo(island),removed_line_m=orig.length-north.length-south.length,previous_centerline=geo(orig),old_model_input=None),True)
 print('gate',width,estimate_frame,estimate_stone,yc-yfront,stone.bounds,island.bounds)
def make(book,Z):
 from massing import ring_points
 import random
 p=read(D/'gate42.json');rng=random.Random(32);g=Z['V42-OVAL'];s=Z['V42-TITLE'];id='V42-OVAL';layer='19 南门花境 · 带宽推定'
 # Refit the V25 concentric color-band rule to the photographed stadium-shaped footprint.
 for i,(a,b,z,shade)in enumerate([(0,.136,.082,'curb'),(.136,1.24,.055,'lawn'),(1.24,1.82,.132,'bloomWhite'),(1.82,2.57,.21,'bloomRuby'),(2.57,2.94,.19,'bloomWhite'),(2.94,4.2,.20,'bloomRuby'),(4.2,5.35,.20,'bloomRed')]):
  ring=clean(g.buffer(-a).difference(g.buffer(-b)).difference(s))
  book.plate(layer,id,'花岛分带',shade,ring,z,.005)
  if i<2:continue
  # low folded flower clusters aggregated by tint
  a0,b0,u,v=ring.bounds;sh.prepare(ring)
  for j in range(round(ring.area*94)):
   x=rng.uniform(a0,u);y=rng.uniform(b0,v)
   if not ring.contains(Point(x,y)):continue
   r=rng.uniform(.041,.086);h=rng.uniform(.026,.083)
   phi=rng.random()*6.28+np.arange(8)*(.25*np.pi)
   xyz=np.column_stack([x+r*np.cos(phi),y+r*np.sin(phi),z+h*np.where(np.arange(8)%2,.51,1.)])
   book.emit(layer,id,'低矮花簇 · 季节估计',shade if rng.random()>.33 else 'bloomRed' if i%2 else 'petal',np.vstack([xyz,[x,y,z+.01]]),np.array([[k,(k+1)%8,8]for k in range(8)]))
if __name__=='__main__':setup()

