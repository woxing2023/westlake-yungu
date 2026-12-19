"""V41 exterior assembly, including individual V38 source components."""
import bpy,os,sys,ast,time,math,json,ctypes,hashlib
from pathlib import Path
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
from math import sin,cos,pi,radians
from collections import defaultdict,Counter
import numpy as np
sys.dont_write_bytecode=True
root=Path(__file__).resolve().parents[1];os.chdir(root);V=root/'assets/v38'
mode,ver,*flags=sys.argv[sys.argv.index('--')+1:];fp=root/f'model/Yungu_{ver}.blend'
def read(p):return json.loads(Path(p).read_text('utf-8-sig'))
def dump(p,d):Path(p).write_text(json.dumps(d,indent=1,ensure_ascii=False,default=str),'utf8')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def defs(name,sel):
 p=V/'src'/name;mod=ast.parse(p.read_text('utf-8-sig'));mod.body=[a for a in mod.body if (isinstance(a,ast.FunctionDef)and a.name in sel)or (isinstance(a,ast.Assign)and any(getattr(t,'id',None)=='FACES'for t in a.targets))]
 exec(compile(mod,str(p),'exec'),globals())
defs('build.py',['xy','v','group','mesh','put','box','prism','beam','rect','camera'])
defs('contact.py',['memory'])
C=bpy.context;D=bpy.data;S=.25769;dx,dy=-720,-970
groups={};mats={};buf=defaultdict(lambda:[[],[]])
sys.path.insert(0,str(root/'src'))
import finish,pbr42,install43
def mat(key):
 key={'杏黄陶板':'tile','玻璃':'glass','stake':'stake'}.get(key,key)
 if key.startswith('@'):
    if key not in mats:raise KeyError('missing historical surface '+key)
    return mats[key]
 if key not in mats:
    mats[key]=finish.make(key);pbr42.style(mats[key],key)
 return mats[key]
def tag(o,id,part,groupkey):
 o['source_id']=id;o['role']=part;o['certainty']='待核位置或占位' if groupkey[0] in '78' else '分属性解读，非实测'
 o['V42_layer']=groupkey
 if part.startswith('回收 '):o['origin42']='master/recovered.json#'+part.split(' ')[1]
 if groupkey.startswith(('75','76')):o['production']='仅作位置候选，不计栋数'
 elif id in queue:
    o['production']=queue[id]['model_stage']
    o['evidence_key']='master/building_profiles.json#'+id
 elif groupkey.startswith('80'):o['production']='未判地面，显示参照'
 elif groupkey[:2] in ('81','86'):o['production']='仅供定位，撤离显示'
 else:o['production']='有据部件，按属性阅读估计项'
 return o
def axes(sp):
 sp.clip_start=.07;sp.clip_end=4500
 sp.shading.type='SOLID';sp.shading.color_type='MATERIAL';sp.overlay.show_overlays=False
 sp.shading.light='STUDIO';sp.shading.studio_light='outdoor.sl';sp.shading.show_cavity=True;sp.shading.cavity_type='WORLD';sp.shading.curvature_ridge_factor=1
 sp.shading.background_type='WORLD';sp.shading.show_object_outline=False
def flushbuf(uid,label):
 for (key,kind),(verts,faces)in list(buf.items()):
    if len(faces):tag(mesh(label,uid+' · '+key.split('/')[-1]+' · '+kind,kind,verts,faces),uid,'V38 / '+kind,label)
 buf.clear()
def feature(d0):
 global dx,dy,d
 sp=d0['special']
 d={'buildings':[sp['H3']['source_component'],sp['H4']['source_component']]}
 dx,dy=-720,-970
 sys.path.insert(0,str(V/'src'))
 import academy
 layer='38 H3 · 西立面及估算侧翼';r=d['buildings'][0];o=academy.make(group(layer),mat,r);tag(o,'H3','V38 academy / west eave',layer);o.name='H3 · 西向通廊与退台';o.location=(*sp['H3']['component_anchor_m'],.021)
 o.scale=(r['dims'][0]/84.5,r['dims'][1]/67.5,sp['H3']['diagnostic_height_m']/23.4)
 # Select only the approved portal member sequence. No old landscaping, east-end guessed gallery, lettering or furniture.
 txt=(V/'src/production.py').read_text('utf-8-sig');block=txt[txt.index('def gate():'):txt.index(' for sign_y in')].rstrip()+'\n'+txt[txt.index('def wedge():'):txt.index(" rect(g,'court',1094")].rstrip()
 exec(compile(block,'V38_portal_and_slope','exec'),globals())
 gate();flushbuf('H3',layer)
 with D.libraries.load(str(V/'assets/components.blend'),link=False)as (s,t):
    assert 'H4.shell'in s.objects;t.objects=['H4.shell']
 o=t.objects[0];layer='39 H4 · 独立壳体';group(layer).objects.link(o)
 r=d['buildings'][1];o.location=(*sp['H4']['component_anchor_m'],.02);o.scale=(r['dims'][0]/84.0,r['dims'][1]/69.0,sp['H4']['diagnostic_height_m']/22.77)
 tag(o,'H4','components.blend#H4.shell',layer);o.name='H4 · 围合分翼'
 for j,m in enumerate(o.data.materials):
    t=m.name if m else '';o.data.materials[j]=mat(next((key for sub,key in [('赭黄','apricot'),('草坪','roof'),('树池','planting'),('玻璃','glass'),('蓝灰','蓝灰'),('遮阳','frame'),('石','stone'),('檐板','pearl')]if sub in t),'white'))
 wedge();flushbuf('H4',layer)
 defs('towers.py',['tower']);dx,dy=-3536,-1226
 for id in ('F8','F7','F6'):
    if id not in sp:continue
    tower(sp[id]['source_component']);flushbuf(id,'40 临河点楼 · 单体规则')
 dx,dy=-720,-970
def drawsetup(s):
 s.render.engine='BLENDER_WORKBENCH';s.display.render_aa='8'
 sh=s.display.shading;sh.light='STUDIO';sh.studio_light='outdoor.sl';sh.color_type='MATERIAL';sh.show_object_outline=False
 sh.show_cavity=True;sh.cavity_type='BOTH';sh.curvature_ridge_factor=1.1;sh.curvature_valley_factor=.95;sh.cavity_ridge_factor=1.0;sh.cavity_valley_factor=1.1
 sh.show_specular_highlight=False;sh.show_shadows=True;sh.shadow_intensity=.19;sh.studiolight_rotate_z=.42
 if not s.world:s.world=D.worlds.new('中性环境')
 s.world.color=(.736,.797,.824)
 s.view_settings.view_transform='Standard';s.render.resolution_percentage=100;s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.film_transparent=False
 s.render.use_compositing=False;s.render.use_sequencer=False
def generate(test=False):
 global sc,queue
 queue=read("master/production.json")["buildings"]
 t0=time.perf_counter();bpy.ops.wm.read_factory_settings(use_empty=True);sc=C.scene
 C.preferences.filepaths.save_version=0;sc.unit_settings.system='METRIC';sc.name='云谷 V44 · 校园外景'
 cfg=read(f'input/{ver}.json');sc['source_hash']=cfg['sha'];sc['intent']='V44 · 全质量外景和分区占位 · 米制 ENU · 不作测量及通行依据';sc['version_id']=ver
 sc['relative_z']='道路局部0；水保南轴桥头5.50映至0，常水位映至-3；北汊水面属显示参考。'
 for k,h in cfg['input_hashes'].items():assert sha('master/'+k)==h,k
 required=sorted(set(a[3][1:] for a in cfg['objects'] if a[3].startswith('@')))
 file=root/'assets/structure44/field_materials.blend'
 assert sha(file)==read('master/surfaces44.json')['sha256']
 with D.libraries.load(str(file),link=False) as (old,loaded):
    assert not set(required)-set(old.materials),set(required)-set(old.materials)
    loaded.materials=list(required)
 for name,x in zip(required,loaded.materials):
    assert x is not None,name
    x.use_fake_user=False;mats['@'+name]=x
 group('81 跨越位置待核')
 with open(f'input/{ver}.mesh','rb')as f:
    for layer,i,part,m,off,nv,nf,bbox in cfg['objects']:
        f.seek(off);v=np.frombuffer(f.read(nv*12),dtype='<f4').reshape(-1,3);faces=np.frombuffer(f.read(nf*12),dtype='<i4').reshape(-1,3)
        if layer.startswith(('76 ','46 ','48 ','75 ')):pass
        elif i in ['C16','C19','EX-podium','F10','F12','F13','F14']:layer='78 原型待对号 / '+i
        elif i in queue and queue[i]['model_stage']=='仅诊断体量' and not layer.startswith('8'):layer='77 体量占位 / '+i.split('-')[0][0]
        elif i in queue and queue[i]['model_stage']=='部分正式生产':layer='32 外景 / '+i
        if i in ['V41-I2-GARDEN','V41-P-I13S','V41-P-I13N','V41-SPORT-BED']:layer='16 体育园 · 暂定入口'
        if i in ['GR-B-green','GR-C-crown','GR-D-green'] and m.startswith('uncertain'):m='underTree'
        ob=mesh(layer,i+' · '+part,m,v.tolist(),faces.tolist());tag(ob,i,part,layer);ob['source_offset']=off
        if part.startswith('岸缘约束') or i=='GR-lawn':
            ob.data.polygons.foreach_set('use_smooth',np.ones(nf,dtype='bool'))
 feature(cfg)
 if not test:
    install43.install(sc,tag,ver)
    finish.plant(globals(),tag,group,mat,ver,read('master/vegetation.json'))
 for layer,col in groups.items():
    if layer.startswith(('81 ','86 ')):
        col.hide_render=True;col.hide_viewport=True
    if layer=='84 坡段待测':
        for o in list(col.objects):
            if o.get('source_id')=='HY-LINE':
                markers=group('86 关键缺口 · 不封底')
                col.objects.unlink(o);markers.objects.link(o)
 defs('build.py',['sun']);sun();finish.light(sc)
 for name,q in read('master/cameras.json').items():
    o=camera(name,q['eye'],q['target'],q['fov'],q.get('ortho'),q['size']);o['evidence_role']=q['role'];o.data.clip_end=5500
 sc.camera=D.objects['B18N'];sc.render.resolution_x=1280;sc.render.resolution_y=768;sc['evidence']='production.json + survey_delta.json + phases.json';sc['review']='79 estimated cover / 80 unresolved / 77 mass / 78 unconfirmed typologies. 81 and 86 are nonphysical guides.'
 for s in D.screens:
    for a in s.areas:
        if a.type=='VIEW_3D':
            sp=a.spaces.active;axes(sp);r=sp.region_3d
            r.view_location=(-321,94,0);r.view_distance=154;r.view_rotation=sc.camera.rotation_euler.to_quaternion();r.view_perspective='PERSP'
 C.view_layer.update()
 # remove only unused dependants loaded with the independently appended H4 object
 D.orphans_purge(do_local_ids=True,do_linked_ids=True,do_recursive=True)
 C.view_layer.update();meshobs=[o for o in sc.objects if o.type=='MESH']
 stats=Counter(o['source_id']for o in meshobs)
 for lib in list(D.libraries):
    deps=[o.name for o in [*D.objects,*D.meshes,*D.materials,*D.images,*D.collections,*D.node_groups] if o.library==lib]
    print('append reference',lib.name,lib.users,deps[:4])
    assert not deps
    D.libraries.remove(lib)
 assert len(D.libraries)==0
 assert not any(o.hide_render or o.hide_viewport for o in meshobs)
 if not test:
    assert all(i in stats for i in ['H3','H4','F8','BL-E12-L6','GR-C-interface','GR-road','GR-red','HY-BR-10','HS-H5-SUNKEN-RIM','HY-BR-18','HY-BR-17'])
    assert 'GR-reserve' not in stats
 if test:
    assert all(i in stats for i in ['H3','H4','F8','BL-E12-L6','GR-C-interface','GR-road','GR-red','HY-BR-10','HS-H5-SUNKEN-RIM'])
    assert 'GR-reserve' not in stats
    info=read('checks/interface.json');info.update(success=True,ids=dict(stats),meshes=len(meshobs),memory=memory(),seconds=time.perf_counter()-t0)
    dump('checks/pilot_blender.json',info);print('SMOKE OK',len(meshobs));return
 bpy.ops.file.pack_all()
 if fp.exists():raise FileExistsError(str(fp))
 bpy.ops.wm.save_as_mainfile(filepath=str(fp),compress=True)
 dump(f'checks/{ver}_build.json',dict(sha=sha(fp),objects=len(meshobs),elapsed=time.perf_counter()-t0,peak_now=memory(),by_id=dict(stats)))
 print('Saved',fp,len(meshobs),len(stats))
def reopen():
 global sc
 t0=time.perf_counter();bpy.ops.wm.open_mainfile(filepath=str(fp),load_ui=False,use_scripts=False);sc=C.scene;C.view_layer.update()
 opened=time.perf_counter()-t0
 install43.check(sc,ver)
 mo=[o for o in sc.objects if o.type=='MESH'];tri_cache={}
 inf=read(f'input/{ver}.json');assert sc['source_hash']==inf['sha']
 pack=Counter();external=[];rows=[];err=[];parts=defaultdict(list)
 for im in D.images:
    if im.source=='FILE' and not im.packed_file:external.append(im.filepath)
    pack['packed']+=int(im.packed_file!=None)
 assert not external and not D.libraries
 pics=[(i.name,i.get('rights'),i.get('source_sha'),hashlib.sha256(bytes(i.packed_file.data)).hexdigest())for i in D.images if i.packed_file];assert sum(n.startswith("42 ") for n,_,_,_ in pics)==12 and all(h==j for _,_,h,j in pics),pics
 dump(f'checks/{ver}_maps.json',pics)
 by={q[4]:q for q in inf['objects']};seen=set()
 for o in mo:
    uid=o.get('source_id');assert uid,o.name;parts[uid].append(o)
    assert not o.hide_render and not o.hide_viewport
    bb=np.array([(o.matrix_world@Vector(v))[:] for v in o.bound_box]);v=bb.min(0);V0=bb.max(0)
    if 'source_offset'in o:
        off=o['source_offset'];rec=by[off];seen.add(off);assert rec[5]==len(o.data.vertices)and rec[6]==len(o.data.polygons)
        err.append(float(np.max(abs(np.array([v,V0])-np.array(rec[7])))))
    if o.data.name not in tri_cache:tri_cache[o.data.name]=len(o.data.loop_triangles)
    rows.append([uid,o.name,len(o.data.vertices),tri_cache[o.data.name],list(v),list(V0),o['V42_layer']])
 assert set(by)==seen and max(err)<.002,(len(by),len(seen),max(err))
 def vtx(id):
    vv=[];ff=[]
    for ob in parts[id]:
        shift=len(vv);me=ob.data;vv.extend([list(ob.matrix_world@v.co)for v in me.vertices]);ff.extend([tuple(int(k)+shift for k in f.vertices)for f in me.loop_triangles])
    return vv,ff
 for id,t in [('HY-BR-10','deck'),('GR-red','red'),('H3','H3'),('H4','H4'),('F8','F8'),('AC-C00','cross')]:
    vv,ff=vtx(id)
    np.savez_compressed('checks/'+ver+'_'+t+'.npz',v=np.array(vv,dtype='f'),f=np.array(ff,dtype='i'))
 dims={}
 for id in ['H3','H4','F8','F7','F6','E0','E12-T','I1','A1','EX-tower']:
    sub=[r for r in rows if r[0]==id];dims[id]=[np.min([r[4]for r in sub],axis=0).tolist(),np.max([r[5]for r in sub],axis=0).tolist()]
 rec=dict(sha=sha(fp),bytes=fp.stat().st_size,reopen_s=opened,meshes=len(mo),triangles=sum(r[3]for r in rows),objects=len(sc.objects),materials=len(D.materials),procedural_nodes=sum(1 for m in D.materials if m.use_nodes),cameras=len([o for o in sc.objects if o.type=='CAMERA']),packed=pack['packed'],external=external,libraries=len(D.libraries),memory_mib=memory(),max_input_bbox_delta_m=max(err),dimensions=dims,unique_triangles=sum(tri_cache.values()),mesh_data=len(tri_cache),disabled_locators=[c.name for c in D.collections if c.hide_render],source=inf['sha'],groups=[c.name for c in D.collections],mesh_records=rows)
 dump(f'checks/{ver}_reopen.json',rec)
 print('READ BACK',len(mo),rec['triangles'],rec['memory_mib'],max(err),flush=True)
 if mode=='verify':return
 q=read('master/cameras.json')
 if mode=='solid':drawsetup(sc)
 else:
    finish.render_device(sc);sc.cycles.samples=int(os.getenv('SPP','6'));sc.render.resolution_percentage=int(os.getenv('SIZE','100'))
    sc.render.use_persistent_data=True

 for k in flags:
    a=q[k];sc.camera=D.objects[k];w,h=a['size']
    sc.render.resolution_x=w;sc.render.resolution_y=h;sc.render.filepath=str(root/'images'/f'{ver}_{k}.png')
    bpy.ops.render.render(write_still=True);print(k,'finished',memory(),flush=True)
if mode in ['pilot','build']:generate(mode=='pilot')
else:reopen()

