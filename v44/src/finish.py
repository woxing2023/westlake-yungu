import bpy,math,sys,random,json
import numpy as np
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'assets/v38/src'))
import palette
ref={'glazing':'glass','skylight':'glass','asphalt':'road','concrete':'cement','limestone':'white','clay':'tile','warm':'bark','silver':'pearl','top':'stone','steel':'frame','bankHint':'bank0','foot':'base','parking':'road','mulch':'bank0','planting':'plant','water_guess':'water','floor':'cement','track':'red','pitch':'lawn'}
tint={'glazing':(.052,.124,.151),'skylight':(.074,.173,.202),'taupe':(.41,.389,.35),'white':(.79,.789,.739),'limestone':(.712,.688,.593),'concrete':(.506,.517,.492),'warm':(.449,.232,.092),'silver':(.567,.605,.604),'tile':(.565,.189,.071),'clay':(.537,.164,.049),'top':(.391,.408,.405),'lawn':(.121,.255,.032),'dark':(.181,.212,.232),'plaza':(.497,.526,.508),'path':(.489,.506,.489),'stone':(.374,.388,.389),'court':(.356,.303,.256),'red':(.449,.066,.06),'planting':(.107,.208,.048),'track':(.395,.074,.042),'pitch':(.051,.203,.054),'sport':(.026,.159,.256),'foot':(.323,.325,.304),'uncertainA':(.278,.269,.232),'uncertainB':(.266,.267,.228),'uncertainC':(.254,.245,.227),'uncertainD':(.243,.249,.221),'underTree':(.098,.153,.053),'mulch':(.139,.087,.051),'post':(.422,.42,.401),'warning':(.69,.174,.044),'water_guess':(.028,.102,.083),'water':(.025,.094,.072),'road':(.048,.055,.062),'parking':(.07,.08,.081),'asphalt':(.069,.072,.077),'shadow':(.065,.075,.065),'steel':(.205,.264,.268)}
tint.update(ballBlue=(.047,.258,.48),tennisBlue=(.017,.205,.444),playGreen=(.076,.367,.237),teal=(.032,.147,.123),meshwire=(.032,.113,.078),stake=(.109,.207,.154),V41sign=(.88,.899,.887),green_est=(.107,.202,.044),nosings=(.44,.397,.318))
ref['green_est']='plant'
def make(key):
 m=bpy.data.materials.new('41 · '+key)
 m.use_nodes=True;tag=ref.get(key,key)
 color=tint.get(key,palette.pal.get(tag,(.35,.364,.379)))
 save=palette.pal.get(tag);palette.pal[tag]=color;palette.shader(m,tag)
 if save is not None:palette.pal[tag]=save
 m['source']='master/materials.json + V38 palette. Scale, reflectance and details inferred.'
 nt=m.node_tree;bs=nt.nodes.get('Principled BSDF');link=nt.links.new
 def node(s,x,y):
  n=nt.nodes.new('ShaderNode'+s);n.location=(x,y);return n
 def setp(k,v):bs.inputs[k].default_value=v
 if tag=='glass':
  setp('Metallic',.43);setp('Roughness',.185)
 if tag=='rail':
  setp('Roughness',.105);setp('Transmission Weight',.93);setp('Base Color',(.66,.862,.819,1));setp('IOR',1.38)
 if tag in ['plaza','dark','path','stone','court','curb']:
  brick=next(n for n in nt.nodes if n.type=='TEX_BRICK')
  w,h,gap={'plaza':(1.18,.59,.0045),'dark':(2.8,1.7,.0025),'path':(.92,.46,.0039),'stone':(1.18,.58,.0045),'court':(.9,.45,.004),'curb':(1.02,.30,.004)}[tag]
  brick.inputs['Brick Width'].default_value=w;brick.inputs['Row Height'].default_value=h;brick.inputs['Mortar Size'].default_value=gap
  brick.offset=.5 if tag in ('stone','court','plaza') else 0.0
  if tag in ('dark','plaza','path'):
   brick.inputs['Color1'].default_value=(.96,.966,.96,1);brick.inputs['Mortar'].default_value=(.49,.50,.51,1)
   grain=next(n for n in nt.nodes if n.type=='TEX_NOISE'and n.inputs['Scale'].default_value>10);grain.inputs['Scale'].default_value=152
   co=next(n for n in nt.nodes if n.type=='TEX_NOISE'and n!=grain);co.inputs['Scale'].default_value=5.3
  m['module_est_m']=[w,h,gap]
 if tag in ['tile','white','cement']:
  # projected module in the tangent plane, with separate horizontal and vertical controls
  geom=node('NewGeometry',-1690,-970);sp=node('SeparateXYZ',-1450,-1000);link(geom.outputs['Position'],sp.inputs[0])
  add=node('Math',-1240,-941);add.operation='ADD';link(sp.outputs[0],add.inputs[0]);link(sp.outputs[1],add.inputs[1])
  uv=node('CombineXYZ',-1060,-976);link(add.outputs[0],uv.inputs[0]);link(sp.outputs[2],uv.inputs[1])
  br=node('TexBrick',-832,-922);br.offset=0;link(uv.outputs[0],br.inputs[0])
  for k,v in {'Color1':(.921,.922,.931,1),'Color2':(1,.99,.981,1),'Mortar':(.44,.438,.433,1),'Scale':1.0,'Mortar Size':.0035,'Mortar Smooth':.32,'Brick Width':1.18 if tag=='tile' else 1.56,'Row Height':.305 if tag=='tile' else .79}.items():br.inputs[k].default_value=v
  mx=node('MixRGB',128,-624);mx.blend_type='MULTIPLY';mx.inputs[0].default_value=.71 if tag=='tile' else .48
  orig=bs.inputs['Base Color'].links[0].from_socket;link(orig,mx.inputs[1]);link(br.outputs[0],mx.inputs[2]);link(mx.outputs[0],bs.inputs['Base Color'])
 if key=='meshwire':
  # Physical grid projected on vertical screens. No photo textures, density is approximate.
  geo=node('NewGeometry',-1200,-300);xyz=node('SeparateXYZ',-1010,-300);link(geo.outputs['Position'],xyz.inputs[0])
  def op(kind,a,b,y):
   r=node('Math',-736+int(y/4),y);r.operation=kind;link(a,r.inputs[0])
   if isinstance(b,(int,float)):r.inputs[1].default_value=b
   elif b is not None:link(b,r.inputs[1])
   return r.outputs[0]
  def series(x,k):return op('LESS_THAN',op('FRACT',op('MULTIPLY',x,k,-365),None,-230),.052,-50)
  val=op('MAXIMUM',series(op('ADD',xyz.outputs[0],xyz.outputs[1],-530),10.67),series(xyz.outputs[2],9.3),160)
  tr=node('BsdfTransparent',350,370);mix=node('MixShader',590,330);link(val,mix.inputs[0]);link(tr.outputs[0],mix.inputs[1]);link(bs.outputs[0],mix.inputs[2]);link(mix.outputs[0],nt.nodes.get('Material Output').inputs[0])
  m.diffuse_color=(.05,.25,.19,.08)
 if key in ['plaza','dark','path','road','red','parking','court','stone','asphalt']:
  # aggregate is multiscale to remain legible at normal walking distance
  g=node('NewGeometry',-1072,-1340);n=node('TexNoise',-820,-1320);link(g.outputs['Position'],n.inputs[0]);n.inputs['Scale'].default_value=37;n.inputs['Detail'].default_value=2.45
  r=node('ValToRGB',-480,-1230);link(n.outputs[0],r.inputs[0])
  for e,val,pos in zip(r.color_ramp.elements,(.51,1.32),(.34,.66)):e.position=pos;e.color=(val,val,val,1)
  mix=node('MixRGB',127,-1000);mix.blend_type='MULTIPLY';mix.inputs[0].default_value=.59
  link(bs.inputs['Base Color'].links[0].from_socket,mix.inputs[1]);link(r.outputs[0],mix.inputs[2]);link(mix.outputs[0],bs.inputs['Base Color'])
 m.roughness=bs.inputs['Roughness'].default_value
 return m
def light(sc):
 sc.render.engine='CYCLES';sc.cycles.device='GPU';sc.cycles.use_denoising=True;sc.cycles.samples=24;sc.cycles.max_bounces=5;sc.cycles.diffuse_bounces=2
 sc.render.resolution_percentage=100;sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGB';sc.render.film_transparent=False
 sc.render.use_compositing=False;sc.render.use_sequencer=False
 sc.render.use_persistent_data=True
 sc.world.color=(.64,.708,.783)
def render_device(sc):
 pref=bpy.context.preferences.addons['cycles'].preferences
 try:pref.compute_device_type='OPTIX';pref.get_devices()
 except Exception:pass
 for d in pref.devices:d.use=d.type=='OPTIX'
 devices=[v.name for v in pref.devices if v.use];sc.cycles.device='GPU'if devices else 'CPU'
 print('VIEW DEVICES',devices,flush=True)
def plant(ns,tag,group,mat,ver,cfg):
 D=bpy.data;scene=bpy.context.scene
 from collections import defaultdict
 rng=random.Random(4115);log=[];reject=[]
 # Place tree bases by ray casting into the generated surface, independent of the triangulation of the bank.
 mesh_terrain=defaultdict(list)
 for o in list(scene.objects):
  if o.type=='MESH' and (o.get('source_id','')in {'GR-'+k for k in ['planting','lawn','C-crown','B-green','D-green','green_est']} or o.get('source_id')=='V41-SPORT-BED'):
   if '路缘'in o.name:continue
   mesh_terrain[o['source_id']].append(BVHTree.FromPolygons([v.co for v in o.data.vertices],[p.vertices[:] for p in o.data.polygons],all_triangles=True))
 def land(x,y):
  for k,bs in mesh_terrain.items():
   for b in bs:
    p,_,_,_=b.ray_cast((x,y,4),(0,0,-1),9)
    if p:return p.z,k
  return None,None
 # Use the same editable V38 branch/foliage source for the far crown, road view and key approach.
 with D.libraries.load(str(root/'assets/v38/assets/components.blend'),link=False)as(s,t):
  t.objects=[n for n in s.objects if n.startswith('tree.')]
 family=sorted(set(o.name.split('.')[1]for o in t.objects));cache={}
 tones=[(.135,.224,.054),(.093,.217,.027),(.066,.145,.033),(.12,.25,.054),(.12,.193,.026),(.209,.27,.045)]
 variants={}
 for o in t.objects:
  fam=family.index(o.name.split('.')[1]);leaf=o.name.endswith('冠');me=o.data
  if not leaf:
   for j,m in enumerate(me.materials):me.materials[j]=mat('pearl'if '护干'in m.name else 'bark')
   cache[fam,'wood']=me;continue
  for j,m in enumerate(me.materials):
   mm=D.materials.new('41 Leaf %d.%d'%(fam,j));mm.use_nodes=True;c=tuple(k*(.71+.145*j)for k in tones[fam]);mm.diffuse_color=(*c,1)
   bs=mm.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=(*c,1);bs.inputs['Roughness'].default_value=.76
   me.materials[j]=mm
  vertices=np.empty(len(me.vertices)*3,np.float32);me.vertices.foreach_get('co',vertices);vertices=vertices.reshape(-1,3)
  # Original assets contain clusters with radial quads and triangular leaves. Build one shared thin or medium crown per family.
  # Each of 72 branch tips has a 47 vertex radial hull followed by individual folded leaves.
  # Decimate by intact leaf, and resample the hull only on far trees. Never split quads or detach leaf halves.
  assert len(me.vertices)==72*1517 and len(me.polygons)==72*1230
  for mode,skip in [('group',27),('near',4),('pit',8),('avenue',7),('leafy',11)]:
   vs={};faces=[];mt=[]
   def face(indices,slot):
    faces.append([vs.setdefault(j,len(vs))for j in indices]);mt.append(slot)
   for n in range(72):
    base=n*1230;off=n*1517
    if mode=='group' and n%3!=0:
     mid=[off+18+i for i in (0,2,3,5,6,8)]
     for a,b in zip(mid,mid[1:]+mid[:1]):
      for c in (off+45,off+46):face([c,a,b]if c==off+45 else[c,b,a],me.polygons[base].material_index)
    for j in range((13*n+fam)%skip,294,skip):
     for p in range(base+54+4*j,base+58+4*j):face(me.polygons[p].vertices,me.polygons[p].material_index)
   nm=D.meshes.new('41 '+family[fam]+' / '+mode);nm.from_pydata(vertices[list(vs)].tolist(),[],faces)
   for m in me.materials:nm.materials.append(m)
   nm.polygons.foreach_set('material_index',mt);nm.update()
   if mode=='group':nm.polygons.foreach_set('use_smooth',np.ones(len(faces),dtype=bool))
   cache[fam,mode]=nm
 # Merge wood and leaf draws per family/LOD without realizing the thousands of instances.
 for fam in range(len(family)):
  wood=cache[fam,'wood']
  for part in ('group','near','pit','avenue','leafy'):
   leaves=cache[fam,part]
   merged=D.meshes.new('42 '+family[fam]+' / '+part)
   nv=len(wood.vertices);nm=len(wood.materials)
   verts=[tuple(v.co) for me in (wood,leaves) for v in me.vertices]
   faces=[p.vertices[:] for p in wood.polygons]+[tuple(int(i)+nv for i in p.vertices) for p in leaves.polygons]
   merged.from_pydata(verts,[],faces)
   for mm in [*wood.materials,*leaves.materials]:merged.materials.append(mm)
   merged.polygons.foreach_set('material_index',[p.material_index for p in wood.polygons]+[p.material_index+nm for p in leaves.polygons])
   merged.polygons.foreach_set('use_smooth',[p.use_smooth for me in (wood,leaves)for p in me.polygons]);merged.update()
   cache[fam,part]=merged
 for o in t.objects:D.objects.remove(o,do_unlink=True)
 def region(x,y):return '北'if y>146 else '西'if x<-535 else '东'if x>-55 else '南'if y<-470 else '中'
 import fill43
 donors=fill43.prepare(cfg);fill43.unify_walls()
 for i,(uid,x,y,h,d,fam,yaw,stake,mode,src)in enumerate(cfg['sites']):
  if str(i)in cfg.get("withdrawn",{}):reject.append([uid,x,y,None]);continue
  z,key=land(x,y)
  if z is None or z< -1.82:reject.append([uid,x,y,z]);continue
  layer=('61 冠簇推定 / ' if mode=='group' else '60 实景种植 / ')+region(x,y)
  scale=(d/8.77,d/8.77*rng.uniform(.88,1.08),h/9.46)
  for kind in (mode,):
   o=D.objects.new(f'T{i:04d} · '+kind,cache[fam,kind]);group(layer).objects.link(o);tag(o,uid,'植被 / '+kind,layer)
   o.scale=scale;o.location=(x,y,z-.045);o.rotation_euler.z=yaw
   o['root_surface']=key;o['evidence']=src;o['certainty']='树组存在性依据影像，落点、种属、尺寸估计';o['tree_idx']=i
  if str(i)in cfg['full_crowns']:fill43.mature(o,donors[str(cfg['full_crowns'][str(i)])],group,tag,layer,uid,h,d,x,y,z,yaw)
  if stake:
   for j in range(3):
    th=j*math.pi*2/3+yaw;u=math.cos(th);v=math.sin(th);a=x+.87*u;b=y+.87*v;g,_=land(a,b)
    if g is not None:ns['beam'](layer,'stake',(a,b,g-.026),(x+.08*u,y+.08*v,z+1.59),.033,7)
  log.append((i,uid,x,y,z,key,mode))
 for (lyr,kind),(vs,fs)in ns['buf'].items():
  if vs:tag(ns['mesh'](lyr,'支撑 · 43r',kind,vs,fs),'V40-H5-B','支撑 · 近景估计',lyr)
 ns['buf'].clear()
 import garden
 garden.clumps(ns,group,tag,mat,land);garden.signs(ns,group,tag,mat)
 ns['dump'](root/f'checks/{ver}_trees.json',dict(planted=log,rejected=reject,donors=family,rule='指定实景段使用整株旧树，普通远景抽取完好叶簇。冠组按高纹理候选面积配植，根高使用交付面，非逐株测量。'))
 print('PLANTED',len(log),'omitted',len(reject),flush=True)
