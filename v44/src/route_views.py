from pathlib import Path
import sys,os,json,math,bpy
from mathutils import Vector
sys.dont_write_bytecode=True
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'src'))
os.chdir(root)
from finish import render_device
mode,ver=sys.argv[sys.argv.index('--')+1:][:2]
bpy.ops.wm.open_mainfile(filepath=str(root/'model'/('Yungu_'+ver+'.blend')),load_ui=False,use_scripts=False)
s=bpy.context.scene;render_device(s);s.cycles.samples=8;s.render.use_persistent_data=True
s.render.resolution_x=1008;s.render.resolution_y=630;s.render.resolution_percentage=100
cam=bpy.data.objects['Walk-00'];s.camera=cam
tracks=json.loads(Path('master/inspection.json').read_text('utf8'))
records=[]
for k,stream in tracks.items():
 if k in ('ER02','NP08','Front'):continue
 frames=stream['frames']
 for i,n in enumerate([0,len(frames)//3,2*len(frames)//3,len(frames)-1]):
  p,t=frames[n];cam.location=p;cam.rotation_euler=(Vector(t)-Vector(p)).to_track_quat('-Z','Y').to_euler()
  fname=f'{ver}_route_{k}_{i}.png';s.render.filepath=str(root/'images'/fname)
  bpy.ops.render.render(write_still=True);records.append(dict(name=fname,track=k,frame=n,eye=p,look=t,base='Walk-00'))
  print(fname,flush=True)
Path('checks/'+ver+'_path_views.json').write_text(json.dumps(records,ensure_ascii=False,indent=1),'utf8')

