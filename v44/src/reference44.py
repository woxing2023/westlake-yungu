"""Read-only historical comparison in a dedicated Blender process. No library data flows into production."""
from pathlib import Path
import os,sys,bpy,json,time
from mathutils import Vector
from math import radians,tan
base=Path(__file__).resolve().parents[1];os.chdir(base);sys.dont_write_bytecode=True
sys.path.insert(0,str(base/'src'))
from finish import render_device
def load(path):return json.loads(Path(path).read_text('utf-8-sig'))
_,ver,*flags=sys.argv[sys.argv.index('--')+1:]
fp={'V38':Path('../云谷校区-V38/model/Yungu_East.blend'),'V43':Path('../云谷校区-V43/model/Yungu_V43_Final.blend'),'Studio':Path('../云谷校区-V37.1/Yungu_Studio.blend')}[ver]
bpy.ops.wm.open_mainfile(filepath=str(fp.resolve()),load_ui=False,use_scripts=False)
D=bpy.data;sc=bpy.context.scene;render_device(sc)
sc.render.engine='CYCLES';sc.cycles.samples=6;sc.cycles.use_denoising=True;sc.cycles.max_bounces=5;sc.cycles.diffuse_bounces=2
sc.render.resolution_percentage=100;sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGB';sc.render.use_persistent_data=True;sc.render.film_transparent=False;sc.render.use_compositing=False;sc.render.use_sequencer=False
sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast'
if ver=='Studio':
 import ast
 code=ast.parse((base/'assets/v38/src/build.py').read_text('utf-8-sig'));code.body=[u for u in code.body if isinstance(u,ast.FunctionDef)and u.name=='sun']
 for o in sc.objects:
  if o.type=='LIGHT':o.hide_render=True
 def group(label):return sc.collection
 exec(compile(code,'sun','exec'));sun()
sc.view_settings.exposure=0;sc.view_settings.gamma=1
cam=D.objects.new('42 comparison',D.cameras.new('check'));sc.collection.objects.link(cam);sc.camera=cam
q=load('master/cameras.json');loc=load('master/match44.json');proof=[]
for k in flags:
 a=q[k];ofs=loc['groups'][loc['use'].get(k,'ring')]['old_minus_current_m'] if ver=='Studio' else [0,0,0]
 cam.location=Vector(a['eye'])+Vector(ofs);cam.rotation_euler=(Vector(a['target'])-Vector(a['eye'])).to_track_quat('-Z','Y').to_euler()
 cam.data.lens=18/tan(radians(a['fov']/2));cam.data.clip_start=.08;cam.data.clip_end=5500
 if a.get('ortho'):cam.data.type='ORTHO';cam.data.ortho_scale=a['ortho']
 else:cam.data.type='PERSP'
 sc.render.resolution_x,sc.render.resolution_y=a['size'];sc.render.filepath=str(base/'images'/f'{ver}_{k}.png')
 bpy.ops.render.render(write_still=True);print(k,'reference drawn',flush=True)
 proof.append(dict(name=k,offset=ofs,eye=list(cam.location),angle=list(cam.rotation_euler),fov=a['fov'],size=a['size'],file=str(fp)))
 Path(f'checks/{ver}_camera_log.json').write_text(json.dumps(proof,ensure_ascii=False,indent=1),'utf8')

