from massing import *
def import_parts(book,G,Z,B,cfg):
 records=read(D/'recovered.json')['components'];used=[];accepted={}
 def emit(id,key,center,why,group='46 拆用历史构件',matrix=None):
  rec=records[key];path=Path(rec['file']);assert sha(path)==rec['sha256']
  if key not in accepted:accepted[key]=np.load(path)
  z=accepted[key];v=z['v'].astype(float)
  if matrix is not None:v=v@np.array(matrix).T
  v+=np.asarray(center)
  for n in sorted(set(z['ma'].tolist())):
   f=z['f'][z['ma']==n];u,rev=np.unique(f.ravel(),return_inverse=True)
   book.emit(group,id,'回收 '+key+' · '+str(n),rec['material_keys'][n],v[u],rev.reshape(-1,3))
  used.append(dict(id=id,asset=key,origin=center,rotation=matrix,condition=why,bounds=[v.min(0),v.max(0)]))
 a,b=Z['AC-C00'].centroid.coords[0]
 for tag in ('truss','gallery','sunrails'):
  emit('AC-C00',tag,[a,b,6.102],'07f W形双肢及三层玻璃。保持37.72m原构件跨度，两端入座约0.6m，标高推断，清除诊断桥廊。','43 理学 · 上层连廊')
 # Mechanical screen wells. Estimate only the components that can be made out on 06r and the full-resolution vertical.
 for x,y in cfg['service']:
  assert Z[B['E-W08']['foot_id']].covers(Point(x,y))
  for name in ['case','fan']:emit('E-W08',name,[x,y,B['E-W08']['diagnostic_height_m']+.029],'06r 与SAT25 明确双圆风机组，数量、型号、高度为外观估计。','48 设备位置推断')
 # V25 doors centred on the public western arc. No displacement of wall or ground.
 r=B['E0'];x,y=r['center']
 emit('E0','hall_doors',[x-r['glass_radius_est']-.067,y,.14],'12_core、UAD43 双门与长直拉手，具体角位置按西侧廊估算。','46 会堂门扇 · 角位估计')
 # The current gate's face is a separate V42 object. Convert only the historic alpha into shallow inlaid metallic strokes.
 gate=read('work/commons/commons42.json')['south_inscription']
 xs,ys,zs=gate['center_x_m'],gate['facade_front_y_m'],gate['center_z_m'];w=gate['plane_width_m']
 shape0=shape(read(records['gate']['file']))
 kit=MeshBook()
 kit.plate('46 南门原题名','S-GATE','回收 gate · V32字廓','letterGold',affinity.scale(shape0,xfact=w,yfact=w,origin=(0,0)),.036,-.004)
 for key,ch in kit.buf.items():
  for v,f in ch:book.emit(*key,np.c_[xs+v[:,0],ys-v[:,2]*.73,zs+v[:,1]],f)
 used.append(dict(id='S-GATE',asset='gate',origin=[xs,ys,zs],width=w,condition='02 站字形及 V32 已有遮罩，沿 V42 题名石定位，不用旧南门。'))
 # Bicycle shelter is a possible specific bay based on 09, not proof that parking positions are fixed.
 for name in ('rack','cycles'):
  emit(cfg['fittings']['binding'],name,[*cfg['fittings']['shed_center_xy'],.012],'09f 工学楼门前左侧车棚；按伸缩端墙间距拟定。车位和朝向为估计。','76 工学楼 · 暂定位')
 kit0='76 工学楼 · 暂定位'
 cx,cy=cfg['fittings']['sign_center_xy']
 book.plate(kit0,cfg['fittings']['binding'],'09f 临时定位石牌 · 载体','ceramic',box(cx-.49,cy-1.87,cx,cy+1.87),1.61,.18)
 book.plate(kit0,cfg['fittings']['binding'],'09f 名牌暗座','metal',box(cx-.45,cy-1.68,cx-.055,cy+1.68),.19,-.025)
 for name,y,z in [('engr_cn',cy,.91),('engr_en',cy,.643),('engr_cap',cy-1.25,1.365)]:
  emit(cfg['fittings']['binding'],name,[cx+.004,y,z],'09f 只锁定工学楼标识形态。具体翼号与落点保留推断。',kit0,[[0,0,1],[1,0,0],[0,1,0]])
 for id,pts in cfg['lamps'].items():
  for x,y in pts:
   hit=next((k for k,g in G.items()if g.covers(Point(x,y))),None)
   if hit in ('foot','road','red','water','reserve',None):continue
   emit(id,'lantern',[x,y,-.007],'08f，09f，10f 倒锥灯样式有据，基座落点估计。','46 学院外部灯具')
 return used

