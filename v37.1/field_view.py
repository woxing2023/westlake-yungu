"""Optional field-reference cameras. Main Walk stays clean and unsaved."""
import bpy,sys,json,math
from pathlib import Path
from mathutils import Vector, Quaternion
P=Path(__file__).resolve().parent
def install():
    doc=json.loads((P/'现场补拍.json').read_text('utf8'))
    root=bpy.data.collections.new('V37 现场补拍 · 临时机位')
    bpy.context.scene.collection.children.link(root)
    views=[]
    for k,d in enumerate(doc,1):
        cam=bpy.data.cameras.new('补拍建议 %02d'%k)
        cam.lens=18/math.tan(math.radians(d['horizontal_fov']/2))
        cam.sensor_fit='HORIZONTAL';cam.clip_start=.06;cam.clip_end=520
        cam.display_size=1.2
        obj=bpy.data.objects.new('P%02d  '%k+d['station'],cam)
        obj.location=d['xyz'];root.objects.link(obj)
        obj.rotation_euler=Vector(d['direction']).to_track_quat('-Z','Y').to_euler()
        obj['拍摄要点']=d['subject'];obj['水平视角']=d['horizontal_fov']
        obj.show_name=True;obj.show_in_front=True;obj.color=(1,.35,.04,1)
        views.append(obj)
    bpy.context.view_layer.update()
    return views
def aim(area,views,i):
    sp=area.spaces.active;rd=sp.region_3d
    sp.clip_start=.055;sp.clip_end=2200
    sp.shading.type='SOLID';sp.shading.color_type='MATERIAL'
    sp.overlay.show_overlays=False
    if i:
        ob=views[i-1]
        sc=bpy.context.scene
        sc.render.resolution_x=1440;sc.render.resolution_y=1080
        sc.camera=ob;sp.camera=ob
        rd.view_perspective='CAMERA';rd.view_camera_zoom=8
    else:
        rd.view_perspective='ORTHO';rd.view_distance=495
        rd.view_location=(36,-12,0);rd.view_rotation=Quaternion((1,0,0,0))
        sp.overlay.show_overlays=True;sp.overlay.show_extras=True
        sp.overlay.show_floor=False;sp.overlay.show_axis_x=False;sp.overlay.show_axis_y=False
        for ob in views:
            ob.data.display_size=5.
            ob.select_set(True)
    area.tag_redraw()
if __name__=='__main__':
    idx=int(sys.argv[sys.argv.index('--')+1])
    a=max((a for a in bpy.context.window_manager.windows[0].screen.areas if a.type=='VIEW_3D'),key=lambda a:a.width*a.height)
    aim(a,install(),idx)
