"""Check emitted public-building silhouettes and the soil-level root flare."""
import hashlib
import json
from pathlib import Path
from scene_data import load_scene
import numpy as np

ROOT=Path(__file__).resolve().parents[1]


def audit():
    source=ROOT/'model/scene.json'
    scene,scene_hash=load_scene(source);meshes=scene['meshes']
    spec_path=ROOT/'references/v4/detail_spec.json';spec=json.loads(spec_path.read_text());d=spec['public_pair']
    checks={};measurements={}
    def verts(prefix):
        selected=[np.asarray(m['vertices']) for m in meshes if m['name'].startswith(prefix)]
        if not selected:raise ValueError('Missing geometry '+prefix)
        return np.concatenate(selected)
    checks['v4_details_retained']=scene['metadata']['version'] in ('0.4.0','0.5.0','0.6.0')
    names=[m['name'] for m in meshes]
    checks['old_public_boxes_removed']=not any(n.startswith(('1WALL_administration_574__','1WALL_administration_789__','CAMPUS_administration_dome__','1WALL_service_0__','1WALL_service_1__')) for n in names)
    railing=next(m for m in scene['materials'] if m['name']=='public_balustrade_glass')
    checks['transparent_balustrades']=railing.get('alpha_mode')=='BLEND' and 0<railing['color'][3]<.35
    for building in d['buildings']:
        name=building['id'];x0,z0,x1,z1=building['source_rect_px'];s=.944*.9142
        cx=((x0+x1)*.944/2-700)*.9142;cz=((z0+z1)*.944/2-670)*.9142
        w=(x1-x0)*s;depth=(z1-z0)*s
        # Recover each box centre from its actual24 vertices; counts are not
        # read from metadata, so omitted or duplicated facade bays are caught.
        fins=verts('1WALL_'+name+'_screen_fins__')
        centers=fins.reshape(-1,24,3).mean(axis=1)
        east=centers[abs(centers[:,0]-(cx+w/2-d['cladding_depth_m']/2))<.01]
        west=centers[abs(centers[:,0]-(cx-w/2+d['cladding_depth_m']/2))<.01]
        checks[name+'_37_long_face_slots']=len(east)==38 and len(west)==38
        checks[name+'_all_screen_fins']=len(centers)==140
        rim=verts('1WALL_'+name+'_curved_stone_rim__')
        front=rim[abs(rim[:,0]-(cx+w/2+.016))<.003]
        mid=front[abs(front[:,2]-cz)<.01]
        end=front[abs(abs(front[:,2]-cz)-depth/2)<.01]
        checks[name+'_actual_upward_arch']=len(mid)>0 and abs(mid[:,1].min()-d['arch_inner_peak_m'])<.001 and abs(mid[:,1].max()-d['arch_outer_peak_m'])<.001 and np.max(abs(end[:,1]-d['platform_m']))<.001
        shades=[m for m in meshes if m['name'].startswith('CAMPUS_'+name+'_dome_shade_')]
        checks[name+'_nine_separate_roof_shades']=len(shades)==9
        levels=[np.asarray(m['vertices'])[:,1].mean() for m in shades]
        checks[name+'_ascending_roof_shades']=bool(np.all(np.diff(levels)>.1))
        glass=verts('1WALL_'+name+'_curtain__') if name=='administration' else verts('1WALL_'+name+'_north_curtain__')
        checks[name+'_glass_set_back']=abs(glass[:,0].max()-(cx+w/2-d['glass_setback_m']))<.001 and abs(glass[:,0].min()-(cx-w/2+d['glass_setback_m']))<.001
        measurements[name]={'fins':len(centers),'long_face_openings':len(east)-1,'source_traced_footprint_m':[w,depth],'arch_inner_midpoint_m':float(mid[:,1].min()),'roof_shade_count':len(shades),'glass_outer_setback_m':float(cx+w/2-glass[:,0].max())}
    for i in range(2):
        roof=verts(f'CAMPUS_canteen_{i}_roof_fascia__')
        checks[f'canteen_{i}_two_storey_roof']=abs(roof[:,1].max()-spec['canteens']['roof_m'])<.001
        checks[f'canteen_{i}_round_columns']=len(verts(f'1WALL_canteen_{i}_round_columns__'))>100
        checks[f'canteen_{i}_timber_and_glass_balcony']=any(n.startswith(f'CAMPUS_canteen_{i}_timber_screens') for n in names) and any(n.startswith(f'CAMPUS_canteen_{i}_balcony_guard_glass') for n in names)
    branches=verts('TREE_camphor_branches');stride=216*4
    assert len(branches)%stride==0
    trees=branches.reshape(-1,stride,3)
    # Rooftop trees are translated upward as complete meshes. Compare each
    # root flare to its own soil datum, not the campus world origin.
    soil=trees[:,:36:4,1].mean(axis=1)
    trunk_height=trees[:,:36,1].max(axis=1)-soil
    roots=trees[:,36:136,1].max(axis=1)-soil
    ratios=roots/trunk_height
    checks['no_elevated_root_spokes']=float(ratios.max())<.10
    measurements['maximum_root_to_primary_trunk_height_ratio']=float(ratios.max())
    checks['garden_trace_preserved']=hashlib.sha256((ROOT/'references/v2/core/core_landscape_trace.json').read_bytes()).hexdigest()==spec['preserved']['garden_trace_sha256']
    checks['final_spec_hash']=scene['metadata']['input_fingerprints']['references/v4/detail_spec.json']==hashlib.sha256(spec_path.read_bytes()).hexdigest()
    checks={k:bool(v) for k,v in checks.items()}
    report={'version':scene['metadata']['version'],'scene_sha256':scene_hash,'pass':all(checks.values()),'checks':checks,'measurements':measurements,'scope':'Actual emitted counts and profiles versus the photo-fit specification. This does not certify real-world survey accuracy or game performance.'}
    (ROOT/'references/v4/detail_geometry_audit.json').write_text(json.dumps(report,indent=2))
    print(json.dumps(report,indent=2))
    if not report['pass']:raise ValueError('v4 geometry check failed')


if __name__=='__main__':audit()
