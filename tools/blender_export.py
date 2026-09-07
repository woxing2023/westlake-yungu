#!/usr/bin/env python3
"""Export the actual campus mesh and render repeatable, physically lit views.

--preview-only leaves the deliverable BLEND/FBX untouched. --preview-scale 40
supports fast visual review. --view all includes the aerial, academic core,
interior circuit driver, library, water and central garden. No meshes are added
or moved to make a rendering: only materials, lighting and cameras are prepared.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
from PIL import Image

import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument('--render', action='store_true')
parser.add_argument('--lighting', choices=['daylight','overcast'],default='daylight')
parser.add_argument('--preview-only', action='store_true')
parser.add_argument('--preview-scale', type=int, default=100)
VIEW_NAMES={'aerial','core','driver','library','water','courtyard','hall','exchange','administration','service','canteen','precinct','water_steps','forecourt','forecourt_race','cladding','tower_base'}
parser.add_argument('--view', choices=['all', *sorted(VIEW_NAMES)], default='all')
parser.add_argument('--samples', type=int, default=0)
parser.add_argument('--views', help='Optional comma-separated view names, rendered after one import')
parser.add_argument('--output-dir', type=Path, default=ROOT / 'renders')
opt = parser.parse_args()
selected_views=set(opt.views.split(',')) if opt.views else (VIEW_NAMES if opt.view=='all' else {opt.view})
if not selected_views <= VIEW_NAMES:parser.error('Invalid --views selection')
if not 10 <= opt.preview_scale <= 100:
    parser.error('--preview-scale must be between 10 and 100')
MODEL = ROOT / 'model/westlake_yungu.glb'
MODEL_SHA256 = hashlib.sha256(MODEL.read_bytes()).hexdigest()
COMBINED_SHA256 = hashlib.sha256((ROOT/'model/westlake_yungu_scene.glb').read_bytes()).hexdigest()
LIGHT_SPEC=json.loads((ROOT/'references/v6/lighting.json').read_text())
LIGHT=LIGHT_SPEC['presets'][opt.lighting]
DETAIL=json.loads((ROOT/'references/v6/refinement_spec.json').read_text())
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(ROOT/'model/westlake_yungu_scene.glb'))
scene = bpy.context.scene
scene.unit_settings.system = 'METRIC'
scene.unit_settings.scale_length = 1
scene['source_campus_glb_sha256']=MODEL_SHA256
scene['source_combined_glb_sha256']=COMBINED_SHA256
campus = bpy.data.collections.new('01 CAMPUS — reference reconstruction')
race = bpy.data.collections.new('02 CIRCUIT — toggle this collection')
scene.collection.children.link(campus)
scene.collection.children.link(race)
drive = bpy.data.collections.new('03 DRIVE — virtual flat circulation')
scene.collection.children.link(drive)
replacement = bpy.data.collections.new('04 CAMPUS ORIGINAL — restored outside events')
scene.collection.children.link(replacement)
for obj in list(scene.objects):
    target = race if obj.get('layout') == 'circuit' or 'RACE_' in obj.name else (drive if obj.get('layout') == 'freeroam' else (replacement if obj.get('layout')=='campus' else campus))
    for collection in list(obj.users_collection):
        collection.objects.unlink(obj)
    target.objects.link(obj)
    if obj.type == 'MESH':
        obj['source_status'] = 'Reference interpretation; see docs/ACCURACY.md'
        obj['render_mesh_unmodified'] = True

# FBX understands portable Principled materials, but not the thin-leaf shader
# mix prepared below for Cycles. Export it before those rendering adjustments so
# the original alpha textures, colours and normal maps survive in the FBX.
if not opt.preview_only:
    bpy.ops.object.select_all(action='DESELECT')
    for obj in scene.objects:
        if obj.type == 'MESH' and obj.get('layout','shared') in ('shared','campus'):
            obj.select_set(True)
    bpy.ops.export_scene.fbx(filepath=str(ROOT / 'model/westlake_yungu.fbx'),
        use_selection=True, object_types={'MESH'}, axis_forward='-Z', axis_up='Y',
        apply_unit_scale=True, global_scale=1, bake_anim=False, use_custom_props=True,
        path_mode='COPY', embed_textures=True)


def set_input(bsdf, name, value):
    socket = bsdf.inputs.get(name)
    if socket is not None:
        socket.default_value = value


material_adjustments = {'water': [], 'glass': [], 'foliage': []}
for mat in bpy.data.materials:
    if not mat.use_nodes:
        continue
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if bsdf is None:
        continue
    name = mat.name.lower()
    set_input(bsdf, 'Specular IOR Level', .45)
    if 'glass' in name and 'grass' not in name:
        set_input(bsdf, 'IOR', 1.50)
        set_input(bsdf, 'Roughness', .115)
        # The published exterior has coated glazing. Preserve that reflective
        # character while using proper Fresnel and the real HDR environment.
        set_input(bsdf, 'Metallic', .23 if 'balustrade' not in name else 0)
        set_input(bsdf, 'Transmission Weight', .08 if 'balustrade' not in name else .38)
        set_input(bsdf, 'Coat Weight', .20)
        set_input(bsdf, 'Coat Roughness', .08)
        material_adjustments['glass'].append(mat.name)
    if name.startswith('canal') or name.startswith('water') or name == 'campus_water':
        set_input(bsdf, 'IOR', 1.333)
        set_input(bsdf, 'Metallic', 0)
        set_input(bsdf, 'Roughness', DETAIL['water']['roughness'])
        set_input(bsdf, 'Transmission Weight', .22)
        set_input(bsdf, 'Specular IOR Level', .5)
        set_input(bsdf, 'Coat Weight', 0)
        for normal_node in nt.nodes:
            if normal_node.type == 'NORMAL_MAP':
                normal_node.inputs['Strength'].default_value = DETAIL['water']['normal_scale']
        # A turbid shallow canal retains colour, with Fresnel reflections carrying
        # most of the oblique view. The model contains a separate -5.7 m bed.
        for link in list(bsdf.inputs['Base Color'].links):
            nt.links.remove(link)
        bsdf.inputs['Base Color'].default_value = (.050, .085, .043, 1)
        old_normal = bsdf.inputs['Normal'].links[0].from_socket if bsdf.inputs['Normal'].links else None
        geometry = nt.nodes.new('ShaderNodeNewGeometry')
        scale = nt.nodes.new('ShaderNodeVectorMath')
        scale.operation = 'MULTIPLY'
        scale.inputs[1].default_value = (2.7, .72, 1)
        nt.links.new(geometry.outputs['Position'], scale.inputs[0])
        noise = nt.nodes.new('ShaderNodeTexNoise')
        noise.inputs['Scale'].default_value = 1.8
        noise.inputs['Detail'].default_value = 2.3
        noise.inputs['Roughness'].default_value = .60
        nt.links.new(scale.outputs[0], noise.inputs['Vector'])
        bump = nt.nodes.new('ShaderNodeBump')
        bump.inputs['Strength'].default_value = DETAIL['water']['bump_strength']
        bump.inputs['Distance'].default_value = DETAIL['water']['bump_distance_m']
        nt.links.new(noise.outputs['Fac'], bump.inputs['Height'])
        if old_normal:
            nt.links.new(old_normal, bump.inputs['Normal'])
        nt.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
        material_adjustments['water'].append(mat.name)
    if 'foliage' in name or 'leaves' in name:
        set_input(bsdf, 'Roughness', .68)
        set_input(bsdf, 'Specular IOR Level', .24)
        # Thin leaves transmit daylight. The outer alpha mix preserves the
        # scanned twig silhouette, including its holes, on both leaf-card sides.
        out = next((n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'), None)
        if out:
            alpha = bsdf.inputs['Alpha'].links[0].from_socket if bsdf.inputs['Alpha'].links else None
            alpha_value = bsdf.inputs['Alpha'].default_value
            color = bsdf.inputs['Base Color'].links[0].from_socket if bsdf.inputs['Base Color'].links else None
            translucent = nt.nodes.new('ShaderNodeBsdfTranslucent')
            if color:
                nt.links.new(color, translucent.inputs['Color'])
            else:
                translucent.inputs['Color'].default_value = bsdf.inputs['Base Color'].default_value
            if bsdf.inputs['Normal'].links:
                nt.links.new(bsdf.inputs['Normal'].links[0].from_socket, translucent.inputs['Normal'])
            diffuse_mix = nt.nodes.new('ShaderNodeMixShader')
            diffuse_mix.inputs[0].default_value = .27
            nt.links.new(bsdf.outputs[0], diffuse_mix.inputs[1])
            nt.links.new(translucent.outputs[0], diffuse_mix.inputs[2])
            transparent = nt.nodes.new('ShaderNodeBsdfTransparent')
            alpha_mix = nt.nodes.new('ShaderNodeMixShader')
            if alpha:
                nt.links.new(alpha, alpha_mix.inputs[0])
            else:
                alpha_mix.inputs[0].default_value = alpha_value
            nt.links.new(transparent.outputs[0], alpha_mix.inputs[1])
            nt.links.new(diffuse_mix.outputs[0], alpha_mix.inputs[2])
            for link in list(bsdf.inputs['Alpha'].links):
                nt.links.remove(link)
            bsdf.inputs['Alpha'].default_value = 1
            nt.links.new(alpha_mix.outputs[0], out.inputs['Surface'])
        mat.use_backface_culling = False
        material_adjustments['foliage'].append(mat.name)

# A pure-sky panorama supplies ONE coherent sky, reflections and shadows.
# Its captured sun is the only directional source: no second sun or fake gradient.
HDR = ROOT / LIGHT_SPEC['environment']
world = bpy.data.worlds.new('Pure sky daylight — editable radiance and rotation')
scene.world=world;world.use_nodes=True
nt=world.node_tree;nt.nodes.clear()
out=nt.nodes.new('ShaderNodeOutputWorld')
texcoord=nt.nodes.new('ShaderNodeTexCoord')
mapping=nt.nodes.new('ShaderNodeMapping');mapping.name='Sky rotation'
mapping.inputs['Rotation'].default_value[2]=math.radians(LIGHT_SPEC['rotation_deg'])
nt.links.new(texcoord.outputs['Generated'],mapping.inputs['Vector'])
environment=nt.nodes.new('ShaderNodeTexEnvironment');environment.name='CC0 4K pure sky'
environment.image=bpy.data.images.load(str(HDR),check_existing=True);environment.image.pack()
nt.links.new(mapping.outputs['Vector'],environment.inputs['Vector'])
color=environment.outputs['Color']
if LIGHT['radiance_cap'] is not None:
    cap=nt.nodes.new('ShaderNodeVectorMath');cap.operation='MINIMUM'
    cap.inputs[1].default_value=(LIGHT['radiance_cap'],)*3
    nt.links.new(color,cap.inputs[0]);color=cap.outputs[0]
bg=nt.nodes.new('ShaderNodeBackground');bg.name='Measured HDR radiance — artistic exposure'
bg.inputs['Strength'].default_value=LIGHT['environment_strength']
nt.links.new(color,bg.inputs['Color']);nt.links.new(bg.outputs[0],out.inputs['Surface'])
scene['lighting_preset']=opt.lighting
scene['lighting_note']='Generic CC0 sky; appearance calibration, not a surveyed sun/time match'

camera_data = bpy.data.cameras.new('Campus viewpoints')
camera = bpy.data.objects.new('Campus viewpoints', camera_data)
scene.collection.objects.link(camera)
scene.camera = camera
camera_data.clip_start = .08
camera_data.clip_end = 10000
camera_data.sensor_width = 36


def set_camera(pos, target, lens):
    camera.location = pos
    camera.rotation_euler = (Vector(target) - camera.location).to_track_quat('-Z', 'Y').to_euler()
    camera_data.lens = lens
    camera_data.shift_y = 0
    bpy.context.view_layer.update()


scene.render.engine = 'CYCLES'
scene.cycles.samples = opt.samples or (96 if opt.preview_scale == 100 else 24)
scene.cycles.use_denoising = True
scene.cycles.max_bounces = 10
scene.cycles.transparent_max_bounces = 16
scene.cycles.transmission_bounces = 6
scene.cycles.sample_clamp_indirect = 4
scene.render.threads_mode = 'FIXED'
scene.render.threads = 24
scene.render.resolution_x = 1920
scene.render.resolution_y = 1440
scene.render.resolution_percentage = opt.preview_scale
scene.render.image_settings.file_format = 'PNG'
scene.view_settings.view_transform = 'AgX'
scene.view_settings.look = 'AgX - Medium High Contrast'
scene.view_settings.exposure = LIGHT['exposure_ev']
scene.render.film_transparent = False

# glTF Y-up becomes Blender Z-up: (x, y, z) -> (x, -z, y).
routes = json.loads((ROOT / 'model/routes.json').read_text())
route = routes['circuit']
if len(route) < 2:
    raise ValueError('Circuit requires at least two route points for a driver camera')
S = .9142

def plan(px, py, h=0):
    return Vector(((px-700)*S, -(py-670)*S, h))

# Fit the whole mapped campus, independently of the smaller internal race route.
# The framing rectangle includes both gates, residential edges and sports fields.
center = plan(710, 670, 10)
frame_points = [plan(x, y, 0) for x in (115, 1290) for y in (80, 1260)]
frame_points += [plan(645.5,435.5,108),plan(897,1156,82),plan(211,284,54)]


def aerial_camera():
    scene.render.resolution_x, scene.render.resolution_y = 1920, 1440
    offset = Vector((680, -1350, 1220))
    lo, hi = .3, 3.0
    for _ in range(24):
        scale = (lo+hi)/2
        set_camera(center + offset*scale, center, 45)
        projected = [world_to_camera_view(scene, camera, p) for p in frame_points]
        if all(.035 <= p.x <= .965 and .035 <= p.y <= .965 and p.z > 0 for p in projected):
            hi = scale
        else:
            lo = scale
    set_camera(center+offset*hi*1.005,center,45)


def driver_camera():
    scene.render.resolution_x, scene.render.resolution_y = 1920, 1080
    # Actual road surface point at the southwest library approach, looking along
    # the lap's direction. Unlike the former max-Z outer-road assumption this
    # also works on a fully internal route and carries its elevation into the eye.
    anchor = plan(548, 518)
    index, point = min(enumerate(route), key=lambda ip: (ip[1][0]-anchor.x)**2+(-ip[1][2]-anchor.y)**2)
    eye = Vector((point[0], -point[2], point[1]+1.6))
    length = 0
    j = index
    while length < 24 and (j-index) < len(route)-1:
        p, q = route[j % len(route)], route[(j+1) % len(route)]
        length += math.dist((p[0],p[2]),(q[0],q[2]))
        j += 1
    ahead = route[j % len(route)]
    target = Vector((ahead[0], -ahead[2], ahead[1]+1.52))
    direction = (target-eye).normalized()
    set_camera(eye, target, 26)
    return {'source_route_index': index, 'eye_blender_xyz': list(eye),
            'eye_height_above_road_m': 1.6, 'direction_blender_xyz': list(direction),
            'camera_anchor_plan_px': [548,518]}


def library_camera():
    scene.render.resolution_x, scene.render.resolution_y = 1920, 1440
    set_camera((75,62,36),(-89,209,47),41)


def water_camera():
    scene.render.resolution_x, scene.render.resolution_y = 1920, 1080
    set_camera(plan(1041,730,3.1),plan(960,675,5),29)


def courtyard_camera():
    scene.render.resolution_x, scene.render.resolution_y = 1920, 1080
    # Confirmed stone paving in the source drawing, 22.3 m from the nearest
    # fixed tree trunk; tangent framing keeps the loop left and hall right.
    set_camera(plan(596,757,1.72),plan(650,611,5.2),23)


race.hide_render = False
race.hide_viewport = False
drive.hide_render = True
drive.hide_viewport = True
# One Scene custom-property switch controls both sides of the replacement.
scene['race_mode']=False
scene.id_properties_ui('race_mode').update(description='False: full reference campus. True: replace local bridge/landscape parts with temporary circuit.')
for collection,invert in [(race,True),(replacement,False)]:
    # Collection exclusion is not animatable in Blender. Drive supported
    # object visibility properties, leaving the editing collections enabled.
    for obj in collection.objects:
        for prop in ['hide_render','hide_viewport']:
            driver=obj.driver_add(prop).driver
            var=driver.variables.new();var.name='event';var.targets[0].id_type='SCENE';var.targets[0].id=scene;var.targets[0].data_path='["race_mode"]'
            driver.expression='not event' if invert else 'event'
bpy.context.view_layer.update()
aerial_camera()
for area in bpy.context.screen.areas if bpy.context.screen else []:
    if area.type == 'VIEW_3D':
        area.spaces.active.region_3d.view_distance = 1450
        area.spaces.active.region_3d.view_location = center

if not opt.preview_only:
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT / 'model/westlake_yungu.blend'))

if opt.render:
    dest = opt.output_dir
    dest.mkdir(parents=True, exist_ok=True)
    manifest = {'renderer': 'Blender Cycles', 'input_model': 'model/westlake_yungu.glb',
                'input_model_sha256': MODEL_SHA256,
                'real_model_render': True, 'geometry_modified': False,
                'environment': str(HDR.relative_to(ROOT)) if HDR.exists() else 'Nishita fallback',
                'input_combined_glb_sha256': COMBINED_SHA256,
                'lighting_preset':opt.lighting,'lighting_settings':LIGHT,
                'lighting_spec_sha256':hashlib.sha256((ROOT/'references/v6/lighting.json').read_bytes()).hexdigest(),
                'renderer_script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                'environment_sha256':hashlib.sha256(HDR.read_bytes()).hexdigest(),
                'environment_strength': LIGHT['environment_strength'], 'sun_energy': 0,
                'exposure_ev': LIGHT['exposure_ev'], 'samples': scene.cycles.samples,
                'material_adjustments': material_adjustments, 'views': {}}
    previous_manifest = dest / 'render_manifest.json'
    if opt.view != 'all' and previous_manifest.exists():
        previous = json.loads(previous_manifest.read_text())
        if previous.get('input_model_sha256') == manifest['input_model_sha256']:
            manifest['views'].update(previous.get('views', {}))
    def render(name):
        scene.render.filepath = str(dest / (name + '.png'))
        manifest['views'][name] = {'camera_blender_xyz': list(camera.location),
            'camera_rotation_radians': list(camera.rotation_euler), 'lens_mm': camera_data.lens,
            'lens_shift_y': camera_data.shift_y,
            'resolution': [round(scene.render.resolution_x*opt.preview_scale/100), round(scene.render.resolution_y*opt.preview_scale/100)],
            'race_collection_visible': any(not obj.hide_render for obj in race.objects)}
        bpy.ops.render.render(write_still=True)
        # Detect a camera accidentally enclosed by geometry. This caught the old
        # west laboratory extending into the plan-traced courtyard path.
        with Image.open(scene.render.filepath) as result:
            result = result.convert('RGB').resize((64,64))
            pixels = result.tobytes()
            luma = sorted(.2126*r+.7152*g+.0722*b for r,g,b in zip(pixels[0::3],pixels[1::3],pixels[2::3]))
        manifest['views'][name]['luminance_95th_percentile_8bit'] = round(luma[int(len(luma)*.95)],2)
        if luma[int(len(luma)*.95)] < 5:
            raise RuntimeError(f'{name}: nearly black render; inspect camera placement before delivery')
        (dest / 'render_manifest.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
    if 'aerial' in selected_views:
        aerial_camera()
        render('campus_aerial')
    if 'core' in selected_views:
        scene.render.resolution_x, scene.render.resolution_y = 1920, 1440
        set_camera((335,-455,325),(-20,85,18),48)
        render('academic_core')
    if 'library' in selected_views:
        library_camera()
        render('library_tower_detail')
    if 'water' in selected_views:
        water_camera()
        render('waterfront_detail')
    if 'courtyard' in selected_views:
        courtyard_camera()
        render('academic_courtyard_detail')
    if 'hall' in selected_views:
        scene.render.resolution_x, scene.render.resolution_y = 1920, 1080
        set_camera(plan(721,762,2.1),plan(746,655,8.4),31)
        render('auditorium_colonnade_detail')
    if 'exchange' in selected_views:
        scene.render.resolution_x, scene.render.resolution_y = 1920, 1440
        set_camera(plan(1053,1274,13),plan(882,1159,34),40)
        render('exchange_center_detail')
    if 'driver' in selected_views:
        scene['race_mode']=True
        scene.update_tag();bpy.context.view_layer.update()
        info = driver_camera()
        render('circuit_driver_view')
        manifest['views']['circuit_driver_view'].update(info)
        (dest / 'render_manifest.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
        scene['race_mode']=False
        scene.update_tag();bpy.context.view_layer.update()
    for view,filename,eye,target,lens in [
        ('administration','administration_arch_detail',(658,1120,3.0),(575,1087,10.5),34),
        ('service','student_service_detail',(700,1115,3.1),(790,1087,10.8),38),
        ('canteen','canteen_colonnade_detail',(517,960,2.5),(440,969,6.0),37),
        ('precinct','south_precinct_detail',(681,1390,130),(681,1040,9),30),
        ('cladding','research_cladding_detail',(666,961,2.1),(644,940.2,11.5),27),
        ('tower_base','library_tower_base_detail',(700,472,2.0),(645.5,435.5,29),27),
        ('water_steps','water_steps_detail',(692,1030,4.3),(664,973,-.7),27),
        ('forecourt','forecourt_ground_detail',(737,1140,39),(678,1072,0),32),
        ('forecourt_race','forecourt_event_conversion',(737,1140,39),(678,1072,0),32),
    ]:
        if view in selected_views:
            scene['race_mode']=view=='forecourt_race'
            scene.update_tag();bpy.context.view_layer.update()
            scene.render.resolution_x,scene.render.resolution_y=1920,1440
            set_camera(plan(*eye),plan(*target),lens)
            render(filename)
print('Blender preview complete' if opt.preview_only else 'Blender + FBX export complete', flush=True)
