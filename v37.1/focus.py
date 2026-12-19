"""Open a temporary pedestrian viewport in the saved Walk file. No writes to the blend."""
from pathlib import Path
from mathutils import Vector
import bpy,json,sys
P=Path(__file__).resolve().parent
keys=['F35','L35','H02','H01','W01','G01','E02']+['P'+str(i) for i in range(1,9)]+['L37','W37','E37','B37','T37','J37','U37','S37','N37','M37','P37','Y37','Z37','RE','RK','RA','RL','RW','RJ','RH','SE']
def focus(area,index):
    station=keys[index]
    spec=json.loads((P/'shots.json').read_text('utf8'))[station]
    cam=bpy.data.objects[spec['name']]
    sp=area.spaces.active
    rd=sp.region_3d
    sp.clip_start=.10;sp.clip_end=245
    sp.lens=cam.data.lens*2
    sp.overlay.show_overlays=False
    sp.shading.type='SOLID';sp.shading.color_type='MATERIAL'
    sp.shading.show_shadows=False;sp.shading.show_cavity=False
    rd.view_perspective='PERSP'
    rd.view_rotation=cam.matrix_world.to_quaternion()
    rd.view_distance=7.
    rd.view_location=cam.matrix_world@Vector((0,0,-7))
    area.tag_redraw()
    return cam
if __name__=='__main__':
    index=int(sys.argv[sys.argv.index('--')+1])-1 if '--' in sys.argv else 0
    window=bpy.context.window_manager.windows[0]
    area=max((a for a in window.screen.areas if a.type=='VIEW_3D'),key=lambda a:a.width*a.height)
    focus(area,index)
