"""Verify emitted relief, portable materials and texture coordinates."""
import hashlib
import json
from pathlib import Path
import numpy as np
from PIL import Image
from scene_data import load_scene

ROOT=Path(__file__).resolve().parents[1]


def audit():
    scene,digest=load_scene(ROOT/'model/scene.json');checks={};detail={}
    mats=scene['materials'];meshes=scene['meshes']
    relief=[m for m in meshes if '_UHPC_ribbed_skin__' in m['name']]
    joints=[m for m in meshes if '_UHPC_course_joints__' in m['name']]
    checks['ribbed_endwalls_are_exported']=len(relief)>10 and all(m['layout']=='shared' for m in relief)
    checks['real_horizontal_panel_courses']=len(joints)>10
    # Actual normals must vary across each ridge, unlike a single painted wall.
    angles=[len(np.unique(np.round(np.asarray(m['normals']),3),axis=0)) for m in relief]
    checks['physical_relief_has_distinct_shading_normals']=all(n>=3 for n in angles)
    detail['ribbed_meshes']=len(relief)
    detail['ribbed_skin_triangles']=sum(len(m['indices'])//3 for m in relief)
    slots=[m for m in meshes if m['name'].startswith('CAMPUS_library_tower_vertical_glazed_joint__')]
    slot_v=np.concatenate([np.asarray(m['vertices']) for m in slots])
    checks['tower_slots_run_from_base_to_gallery']=slot_v[:,1].min()<.01 and abs(slot_v[:,1].max()-84)<1e-4
    checks['tower_slots_have_glazing_material']=all('glass' in mats[m['material']]['name'] for m in slots)
    detail['tower_slot_height_m']=[float(slot_v[:,1].min()),float(slot_v[:,1].max())]
    physical=[i for i,m in enumerate(mats) if m.get('texture','').endswith(('honed_granite_v6_color.png','white_granite_v6_color.png','fine_uhpc_v6_color.png'))]
    checks['separate_surface_families']=len(physical)>=8
    max_error=0
    for m in meshes:
        if m['material'] not in physical:continue
        # Recover expected planar metre UVs from the actual exported normals.
        p=np.asarray(m['vertices']);n=np.asarray(m['normals']);uv=np.asarray(m['uvs'])
        axis=np.abs(n).argmax(axis=1)
        expected=np.column_stack([np.where(axis==0,p[:,2],p[:,0]),np.where(axis==1,p[:,2],p[:,1])])
        max_error=max(max_error,float(np.max(np.abs(expected-uv))))
    checks['surface_grain_uses_metre_uvs']=max_error<.001
    detail['max_physical_uv_error_m']=max_error
    for i in physical:
        for key in ['texture','normal_texture','orm_texture']:
            with Image.open(ROOT/'model'/mats[i][key]) as im:
                im.verify()
    water=next(m for m in mats if m['name']=='campus_water')
    checks['portable_water_is_calm_nonmetallic']=water['metallic']==0 and water['normal_scale']<=.08 and water['roughness']<=.06
    checks['revision_fingerprints_present']=all(x in scene['metadata']['input_fingerprints'] for x in ['tools/refinement_v6.py','references/v6/refinement_spec.json'])
    checks={k:bool(v) for k,v in checks.items()}
    report={'pass':all(checks.values()),'scene_sha256':digest,'checks':checks,'measurements':detail,
            'scope':'Final geometry and portable PBR QA; photo-estimated relief does not establish surveyed dimensions or photographic similarity.'}
    (ROOT/'references/v6/refinement_audit.json').write_text(json.dumps(report,indent=2))
    print(json.dumps(report,indent=2),flush=True)
    if not report['pass']:raise ValueError('Refinement geometry verification failed')
    return report


if __name__=='__main__':audit()
