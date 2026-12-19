"""V41 viewport test: read back moving front and reverse frames on the saved scene."""
from pathlib import Path
import sys,os,time,json,traceback,bpy,gpu,ast
from mathutils import Matrix,Vector
from statistics import median
root=Path(__file__).resolve().parents[1];os.chdir(root)
sys.dont_write_bytecode=True
src=(root/'assets/v38/src/contact.py');tree=ast.parse(src.read_text('utf8'));tree.body=[d for d in tree.body if isinstance(d,ast.FunctionDef)and d.name=='memory'];exec(compile(tree,str(src),'exec'))
_,ver=sys.argv[sys.argv.index('--')+1:][:2]
def test():
 c=bpy.context;s=c.scene;out=dict(blend=bpy.data.filepath,backend=gpu.platform.renderer_get(),mode='Blender SOLID / MATERIAL 1152x720, moving matrices, synchronous readback, three warm-ups per view',frames={},initial_ram_mib=memory())
 try:
    import numpy as np
    assert Path(out['blend']).resolve()==(root/f'model/Yungu_{ver}.blend').resolve()
    win=c.window_manager.windows[0];screen=win.screen;area=next(a for a in screen.areas if a.type=='VIEW_3D')
    region=next(r for r in area.regions if r.type=='WINDOW');sp=area.spaces.active
    sp.shading.type='SOLID';sp.shading.color_type='MATERIAL';sp.overlay.show_overlays=False;sp.clip_end=5200
    out['shading']=[sp.shading.light,sp.shading.studio_light,sp.shading.background_type,sp.shading.show_cavity,sp.shading.cavity_type]
    with c.temp_override(window=win,screen=screen,area=area,region=region,space_data=sp):
        off=gpu.types.GPUOffScreen(1152,720);dep=c.evaluated_depsgraph_get()
        for k in ['02-south','03-back','E43','arc-away']:
            a=bpy.data.objects[k];q=a.calc_matrix_camera(dep,x=1152,y=720)
            ss=[]
            for i in range(15):
                eye=a.matrix_world.copy()@Matrix.Translation(((i-7)*(.15 if a.data.type=='PERSP'else 3.0),0,-.05*i))@Matrix.Rotation((i-7)*.009,4,'Y')
                t=time.perf_counter()
                off.draw_view3d(s,c.view_layer,sp,region,eye.inverted(),q,do_color_management=True)
                with off.bind():
                    fb=gpu.state.active_framebuffer_get();buf=fb.read_color(0,0,1152,720,4,0,'UBYTE')
                ss.append(time.perf_counter()-t)
                if i==11:
                    arr=np.array(buf,dtype='uint8').reshape(-1).astype('f')/255
                    im=bpy.data.images.new('viewport',1152,720,alpha=False,float_buffer=False)
                    im.pixels.foreach_set(arr);im.filepath_raw=str(root/f'images/{ver}_vp_{k}.png');im.file_format='PNG';im.save();bpy.data.images.remove(im)
            out['frames'][k]=dict(ms=[round(1000*f,2)for f in ss],median_ms=round(median(ss[3:])*1000,2),fps_equiv=round(len(ss[3:])/sum(ss[3:]),1),resident_peak_mib=memory())
        # Continuous eye-level inspection from this file. Encoding time is excluded from the four measured segments.
        import subprocess,shutil,math
        out['inspection']={}
        dump=root/'images'/f'{ver}_direct.mp4'
        pipe=None
        if shutil.which('ffmpeg'):
            info=subprocess.STARTUPINFO();info.dwFlags|=subprocess.STARTF_USESHOWWINDOW;info.wShowWindow=subprocess.SW_HIDE
            pipe=subprocess.Popen(['ffmpeg.exe','-hide_banner','-loglevel','error','-y','-f','rawvideo','-vcodec','rawvideo','-pix_fmt','rgba','-s','1152x720','-r','15','-i','-','-an','-vf','vflip','-vcodec','libx264','-threads','3','-crf','18','-pix_fmt','yuv420p','-movflags','+faststart',str(dump)],stdin=subprocess.PIPE,startupinfo=info)
        ca=bpy.data.objects['Walk-00'];q=ca.calc_matrix_camera(dep,x=1152,y=720)
        track=json.loads((root/'master/inspection.json').read_text('utf-8-sig'))
        for name,w in track.items():
            pre=time.perf_counter();ms=[]
            for i,(p,t) in enumerate(w['frames']):
                eye=Matrix.Translation(Vector(p))@(Vector(t)-Vector(p)).to_track_quat('-Z','Y').to_matrix().to_4x4()
                tm=time.perf_counter()
                off.draw_view3d(s,c.view_layer,sp,region,eye.inverted(),q,do_color_management=True)
                with off.bind():buf=gpu.state.active_framebuffer_get().read_color(0,0,1152,720,4,0,'UBYTE')
                ms.append(1000*(time.perf_counter()-tm))
                arr=np.asarray(buf,dtype='uint8').reshape(-1)
                if pipe:pipe.stdin.write(arr.tobytes())
                if i in [0,len(w['frames'])//2,len(w['frames'])-1]:
                    assert np.std(arr)>4
            out['inspection'][name]=dict(frames=len(ms),elapsed_s=round(time.perf_counter()-pre,3),median_ms=median(ms),path=w['note'])
        if pipe:
            pipe.stdin.close();assert pipe.wait(timeout=25)==0;out['direct']=str(dump)

        off.free()
    out['final_ram_mib']=memory()
 except Exception:out['error']=traceback.format_exc()
 finally:
    Path(f'checks/{ver}_viewport.json').write_text(json.dumps(out,indent=1,ensure_ascii=False),'utf8')
    bpy.ops.wm.quit_blender()
bpy.app.timers.register(test,first_interval=1.0)

