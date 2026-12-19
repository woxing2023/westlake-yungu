import bpy,numpy as np,json,os,sys
from pathlib import Path
from mathutils import Vector
root=Path(__file__).resolve().parents[1];os.chdir(root)
_,ver=sys.argv[sys.argv.index('--')+1:][:2]
bpy.ops.wm.open_mainfile(filepath=str(root/f'model/Yungu_{ver}.blend'),load_ui=False,use_scripts=False)
c=bpy.context;sc=c.scene;dg=c.evaluated_depsgraph_get();dg.update()
def ray(o,d):
 hit,pt,n,j,t,m=sc.ray_cast(dg,o,d,distance=3800)
 if not hit:return None
 return [str(t.name),np.round(pt,3).tolist(),[round(pt.x/.25769+3536,2),round(1738-pt.y/.25769,2)],j]
out={}
for name,positions in [('E43',[(34,284),(52,316),(52,344),(53,326),(63,278),(246,393),(662,458),(1148,385)]),('S07-south',[(585,411),(590,402),(590,400),(555,427),(608,450),(610,443),(615,465),(685,444)]),('K01-apron',[(1070,560),(1098,542),(1110,496)]),('E27',[(436,340),(449,321),(410,354)])]:
 cam=bpy.data.objects[name];w,h=cam['resolution'];f=cam.data.lens*w/36
 for x,y in positions:
    direction=cam.matrix_world.to_quaternion()@Vector(((x-w*.5)/f,(h*.5-y)/f,-1)).normalized()
    out[name+str([x,y])]=ray(cam.location,direction)
for i in [2260,2276]:
 for j in [3578,3590,3610,3635,3665,3690,3711,3713,3723,3749,3764,3773,3774,3776,3784,3802,3822,3842,3866,3885,3898]:
    out[str([i,j])]=ray(Vector(((i-3536)*.25769,(1738-j)*.25769,3)),Vector((0,0,-1)))
Path('checks/'+ver+'_rays.json').write_text(json.dumps(out,ensure_ascii=False,indent=1),'utf8')

