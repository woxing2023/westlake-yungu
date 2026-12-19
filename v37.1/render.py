from pathlib import Path
import bpy,json,sys,math,os,time
from mathutils import Matrix,Vector
R=Path(__file__).resolve().parent
D=bpy.data
S=bpy.context.scene
dest=R
def read(p):return json.loads((R/p).read_text('utf8'))
def choose(k,m):
    S.camera=D.objects[m[k]['name']]
    S.render.resolution_x,S.render.resolution_y=m[k]['wh']
def engine():
    cp=bpy.context.preferences.addons['cycles'].preferences
    cp.compute_device_type='OPTIX';cp.get_devices()
    for d in cp.devices:d.use=d.type=='OPTIX'
    if not any(d.use for d in cp.devices):S.cycles.device='CPU'
    print('DEVICE',S.cycles.device,[(d.name,d.type) for d in cp.devices if d.use],flush=True)
def render(m,folder,keys):
    engine()
    folder.mkdir(exist_ok=True,parents=True)
    for k in keys:
        choose(k,m)
        f=folder/(k+'.png')
        S.render.filepath=str(f)
        bpy.context.view_layer.update()
        cam=S.camera
        rec=dict(source=Path(D.filepath).name,camera=k,wh=[S.render.resolution_x,S.render.resolution_y],lens=cam.data.lens,matrix=[list(v) for v in cam.matrix_world],sensor=cam.data.sensor_width,spp=S.cycles.samples,engine=S.render.engine,seed=S.cycles.seed,view=S.view_settings.view_transform,exposure=S.view_settings.exposure,look=S.view_settings.look,world=S.world.name,sun=[(o.name,o.data.energy,list(o.rotation_euler)) for o in S.objects if o.type=='LIGHT' and o.data.type=='SUN' and not o.hide_render],objects=len(S.objects),composite=S.render.use_compositing)
        t=time.perf_counter()
        print('START',k,flush=True)
        bpy.ops.render.render(write_still=True)
        rec['sec']=time.perf_counter()-t
        f.with_suffix('.json').write_text(json.dumps(rec,ensure_ascii=False,indent=1),'utf8')
        print('OK',k,round(rec['sec'],2),flush=True)
if __name__=='__main__':
    keys=(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []) or ['K37']
    S.cycles.samples=12
    S.render.use_persistent_data=True
    render(read('shots.json'),dest/'复跑',keys)
