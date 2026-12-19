import bpy,json,hashlib
from pathlib import Path
root=Path(__file__).resolve().parents[1]
registry=json.loads((root/'master/recovered.json').read_text('utf8'))
maps=registry['textures']
tints=dict(elm=(.214,.331,.041),fern=(.261,.373,.047),copper=(.421,.171,.071),rose=(.406,.067,.049),lagoon=(.014,.151,.225),ocean=(.018,.189,.287),clay=(.45,.138,.04))
colors={'labGlass':(.048,.104,.14),'labGlass2':(.06,.13,.14),'labGlass3':(.029,.073,.094),'vision':(.111,.182,.217),'doorBlue':(.095,.173,.212),'alloyLight':(.723,.754,.764),'ceramic':(.742,.74,.704),'ribShell':(.726,.673,.548),'seam':(.296,.287,.26),'zinc':(.447,.486,.496),'subframe':(.136,.16,.168),'roofStone':(.54,.524,.463),'roofWell':(.132,.134,.123),'ink':(.027,.044,.057),'letterGold':(.743,.355,.061),'shelterGlass':(.096,.132,.13),'opal':(.73,.793,.782)}
for k,v in tints.items():
 if k!='clay':colors[k]=v
 colors[k+'Light']=tuple(a*.89+.085 for a in v)
# lengths are repeats in metre space. The joint module remains a separate layer.
colors.update(terracottaDoor=(.54,.189,.068),bloomWhite=(.694,.52,.669),bloomRuby=(.388,.008,.021),bloomRed=(.707,.024,.012),petal=(.94,.814,.781),rosePanel=(.439,.033,.026),slatePaver=(.165,.203,.24))
surface={}
for family,scope,period,strength in [
 ('wall_panel',['concrete','ceramic','ribShell','limestone','wall'],4.6,.165),
 ('asphalt',['road','parking','asphalt'],3.9,.57),
 ('grass_lawn',['planting','lawn','green_est','roof','underTree'],5.3,.53),
 ('roof_gravel',['roofStone','top','roofWell'],3.85,.46),
 ('metal_brushed',['zinc','silver','frame','steel','alloyLight','subframe','letterGold'],1.05,.17),
 ('paving_granite',['stone','path','plaza','dark','curb','court','nosings'],2.68,.31)]:
 for key in scope:surface[key]=(family,period,strength)
def image(key):
 rec=maps[key];p=root/rec['file'];im=bpy.data.images.get('42 '+key)
 if im is None:
  assert hashlib.sha256(p.read_bytes()).hexdigest()==rec['sha256']
  im=bpy.data.images.load(str(p),check_existing=False);im.name='42 '+key
  im.colorspace_settings.name='sRGB'if key.endswith('albedo')else'Non-Color'
  im['source']=rec['source']+' / '+rec['id'];im['rights']=rec['licence'];im['source_sha']=rec['sha256'];im.pack()
 return im
def style(m,key):
 nt=m.node_tree;bs=nt.nodes.get('Principled BSDF');link=nt.links.new
 if key in colors:
  color=colors[key];bs.inputs['Base Color'].default_value=(*color,1);m.diffuse_color=(*color,1)
  if key.startswith('labGlass') or key in ('doorBlue','vision','shelterGlass'):
   bs.inputs['Roughness'].default_value=.188;bs.inputs['Metallic'].default_value=.42
  if key in ('letterGold','zinc','alloyLight') or key in tints:
   bs.inputs['Roughness'].default_value=.343;bs.inputs['Metallic'].default_value=.53 if key=='letterGold'else .27
 def node(k,x,y):
  s=nt.nodes.new('ShaderNode'+k);s.location=(x,y);return s
 if key=='vision':
  tr=node('BsdfTransparent',490,-170);tr.inputs[0].default_value=(.72,.88,.904,1)
  mx=node('MixShader',735,180);mx.inputs[0].default_value=.74
  link(bs.outputs[0],mx.inputs[1]);link(tr.outputs[0],mx.inputs[2]);link(mx.outputs[0],nt.nodes.get('Material Output').inputs[0])
  m.diffuse_color=(.183,.308,.367,.38)
 if key not in surface:return
 name,period,weight=surface[key]
 m['V42_source']='V37.1 via V33 '+name;m['size_est_m']=period;m['licence']=maps[name+'/albedo']['licence']
 geo=node('NewGeometry',-1730,-1930)
 c=node('VectorMath',-1480,-1820);c.operation='SCALE';c.inputs[3].default_value=1/period;link(geo.outputs['Position'],c.inputs[0])
 def tex(role,yy):
  t=node('TexImage',-1160,yy);t.image=image(name+'/'+role);t.extension='REPEAT'
  if name in ('wall_panel','metal_brushed'):t.projection='BOX';t.projection_blend=.19
  link(c.outputs[0],t.inputs[0]);return t.outputs[0]
 col=tex('albedo',-1580);rough=tex('roughness',-2020)
 value=node('RGBToBW',-885,-1660);link(col,value.inputs[0])
 norm=node('MapRange',-662,-1630);link(value.outputs[0],norm.inputs[0])
 vals={'paving_granite':(.11,.53),'grass_lawn':(.019,.224),'asphalt':(.004,.149),'wall_panel':(.11,.63),'metal_brushed':(.025,.28),'roof_gravel':(.035,.51)}
 for j,v in enumerate([*vals[name],.46,1.44],1):norm.inputs[j].default_value=v
 mx=node('MixRGB',43,-1490);mx.blend_type='MULTIPLY';mx.inputs[0].default_value=weight;link(norm.outputs[0],mx.inputs[2])
 src=bs.inputs['Base Color']
 if src.links:link(src.links[0].from_socket,mx.inputs[1])
 else:mx.inputs[1].default_value=src.default_value
 link(mx.outputs[0],src)
 r=node('MapRange',-540,-2070);link(rough,r.inputs[0])
 r.inputs[3].default_value=.23 if name=='metal_brushed'else .42;r.inputs[4].default_value=.58 if name=='metal_brushed'else .96
 link(r.outputs[0],bs.inputs['Roughness'])
 bp=node('Bump',55,-1910);link(value.outputs[0],bp.inputs['Height']);bp.inputs['Strength'].default_value=.34;bp.inputs['Distance'].default_value=.028 if name=='grass_lawn'else .004
 if bs.inputs['Normal'].links:link(bs.inputs['Normal'].links[0].from_socket,bp.inputs['Normal'])
 link(bp.outputs[0],bs.inputs['Normal'])
 if key=='ribShell':
  sep=node('SeparateXYZ',-1200,-2620);link(geo.outputs['Position'],sep.inputs[0]);k=node('Math',-909,-2600);k.operation='ADD';link(sep.outputs[0],k.inputs[0]);link(sep.outputs[1],k.inputs[1])
  f=node('Math',-641,-2480);f.operation='MULTIPLY';link(k.outputs[0],f.inputs[0]);f.inputs[1].default_value=43.6
  v=node('Math',-449,-2620);v.operation='SINE';link(f.outputs[0],v.inputs[0])
  b=node('Bump',-141,-2588);b.inputs['Strength'].default_value=.21;b.inputs['Distance'].default_value=.009;link(v.outputs[0],b.inputs['Height']);link(bp.outputs[0],b.inputs['Normal']);link(b.outputs[0],bs.inputs['Normal'])

