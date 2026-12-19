"""Small group-level planting accents backed by 43S / 37f / 27l and the 66 river view."""
import bpy,math,random
from mathutils import Vector
from math import sin,cos,pi
def clumps(ns,group,tag,mat,land):
 rng=random.Random(2305);protos=[]
 for j in range(6):
  vs=[];fs=[];index=[]
  for branch in range(76):
   th=branch*2.399;r=.63*rng.random()**.49
   h=(.56-.45*r*r)*rng.uniform(.46,1.14)
   for m in range(7):
    a=th+m*2.31;u=.44+.087*m
    base=Vector((cos(th)*r*u,sin(th)*r*u,h*u-.105))
    tip=Vector((.096*cos(a),.092*sin(a),rng.uniform(.015,.082)))
    perp=Vector((-.028*sin(a),.029*cos(a),.012))
    ix=len(vs);vs.extend([base,base+tip*.43-perp,base+tip,base+tip*.49+perp])
    fs.append((ix,ix+1,ix+2,ix+3));index.append(int(rng.random()<.38))
  me=bpy.data.meshes.new('灌木簇 / %02d'%j);me.from_pydata(vs,[],fs)
  for tone in [('plant','leaf2'),('leaf2','leaf'),('leaf','reed'),('plant','leaf'),('plant','leaf2'),('reed','leaf2')][j]:me.materials.append(mat(tone))
  me.polygons.foreach_set('material_index',index);me.update();protos.append(me)
 def add(uid,x,y,scale,zone,src):
  z,base=land(x,y)
  if z is None or z< -2.08:return
  for dx,dy in [(-.37,0),(.37,0),(0,-.37),(0,.37)]:
   h,_=land(x+dx*scale,y+dy*scale)
   if h is None or abs(h-z)>.4:return
  layer='62 林下及花境推定 / '+zone
  o=bpy.data.objects.new(uid+' · 植丛',rng.choice(protos));group(layer).objects.link(o);tag(o,uid,'近地植丛 · '+src,layer)
  o.rotation_euler.z=rng.random()*2*pi;o.location=(x,y,z);o.scale=(scale,scale*rng.uniform(.80,1.2),scale*rng.uniform(.74,1.13));o['root_surface']=base;o['certainty']='按照片群落及边界内估计'
 for id,x,y,X,Y,n,zone,src in [
  ('V41-H3-shore',5.8,-9.4,16.45,-3.22,176,'东','43S 右分支低灌'),
  ('V41-H3-shore',13,-17.6,25,-9.4,131,'东','43S 右分支复层'),
  ('V41-GREEN-38-a',81,33.1,184,38.8,248,'东','38f 书院外侧低灌'),
  ('V41-GREEN-38-b',106,56.3,188,58.8,215,'东','38f H2底层'),
  ('V41-SPORT-BED',57.1,-498.4,68.8,-397.7,705,'体育','27l 球场入口边种植带'),
  ('V41-BANK-F',-568,6,-533,38,161,'西','66f 红径岸侧'),
  ('V41-BANK-F',-590,-64,-560,-12,174,'西','66f 红径岸侧')]:
  for j in range(n):
   a=rng.uniform(x,X);b=rng.uniform(y,Y)
   if zone=='西' and land(a,b)[1]!='GR-green_est':continue
   add(id,a,b,rng.uniform(.69,1.49),zone,src)
def signs(ns,group,tag,mat):
 d=bpy.data
 for entry in ns['read']('master/campus.json')['objects']:
  if not entry['id'].startswith('V41-PLATE-'):continue
  id=entry['id'];p=entry['properties'];z=p['z'];x,y=entry['geometry']['coordinates']
  word=p['word'];west=p['direction']=='W';side=-pi/2 if west else 0
  n=Vector((-1,0,0) if west else(0,-1,0))
  layer='18 楼号 · 实拍外观位置估计'
  a,b=(.19,.62)if west else(.66,.29)
  ns['box'](layer,'V41sign',x-a,y-b,z-.56,x+a,y+b,z+.56)
  ns['flushbuf'](id,layer)
  cu=d.curves.new(word+' · 编号','FONT');cu.body=word;cu.extrude=.008;cu.size=.83;cu.align_x='CENTER';cu.align_y='CENTER';cu.resolution_u=5
  o=d.objects.new(word+' · 楼号',cu);group(layer).objects.link(o)
  o.location=Vector((x,y,z))+n*((a if west else b)+.008)
  o.rotation_euler=(pi/2,0,side);cu.materials.append(mat('navy'))
  bpy.context.view_layer.update()
  me=d.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
  ob=d.objects.new('楼号 · '+word,me);group(layer).objects.link(ob);ob.matrix_world=o.matrix_world.copy();tag(ob,id,'仅楼号，无臆造题字',layer)
  d.objects.remove(o,do_unlink=True)

