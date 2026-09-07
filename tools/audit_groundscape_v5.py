"""Check final geometry, pure campus exports and reversible conversion boundaries."""
import hashlib,json,struct
from pathlib import Path
import numpy as np
from shapely.geometry import Polygon,box
from shapely.ops import unary_union
from scene_data import load_scene
import build_campus as c
import groundscape_v5 as g

ROOT=Path(__file__).resolve().parents[1]
def glb_json(path):
    with path.open('rb') as f:
        magic,version,size=struct.unpack('<4sII',f.read(12));length,kind=struct.unpack('<II',f.read(8))
        assert magic==b'glTF' and version==2 and size==path.stat().st_size and kind==0x4e4f534a
        return json.loads(f.read(length))

def audit():
    scene,digest=load_scene(ROOT/'model/scene.json');meshes=scene['meshes'];d=g.spec();checks={};measure={}
    def selected(prefix):return [m for m in meshes if m['name'].startswith(prefix)]
    def verts(prefix):return np.concatenate([np.asarray(m['vertices']) for m in selected(prefix)])
    def footprint(prefix,level=None):
        polys=[]
        for m in selected(prefix):
            v=np.asarray(m['vertices']);tris=v[np.asarray(m['indices']).reshape(-1,3)]
            for t in tris:
                if level is not None and not np.allclose(t[:,1],level,atol=1e-6):continue
                p=Polygon(t[:,[0,2]])
                if p.area>1e-9:polys.append(p)
        return unary_union(polys)
    base=glb_json(ROOT/'model/westlake_yungu.glb');event=glb_json(ROOT/'model/westlake_yungu_race.glb')
    full=glb_json(ROOT/'model/westlake_yungu_scene.glb')
    checks['default_glb_has_no_virtual_geometry']=all(n['extras']['layout'] in ('shared','campus') and 'RACE_' not in n['name'] for n in base['nodes'])
    checks['separate_overlay_contains_only_circuit']=bool(event['nodes']) and all(n['extras']['layout']=='circuit' for n in event['nodes'])
    checks['all_glb_nodes_unique']=all(len({n['name'] for n in obj['nodes']})==len(obj['nodes']) for obj in [base,event,full])
    checks['base_counts_match_final_source']=len(base['meshes'])==scene['metadata']['campus_mesh_count']
    checks['combined_counts_match_final_source']=len(full['meshes'])==len(meshes)
    checks['obsolete_river_cover_removed']=not selected('LAND_plaza__') and not selected('LAND_sunken_garden__')
    errors=[]
    for i,b in enumerate(d['forecourt_lawns_original_px']):
        actual=footprint(f'1GRASS_CAMPUS_forecourt_lawn_{i}__');expected=g.rect(c,b)
        errors.append(actual.symmetric_difference(expected).area)
    checks['four_plan_lawns_match']=max(errors)<.01
    measure['lawn_symdiff_m2']=errors
    stairs=verts('1ROAD_CAMPUS_water_walking_stair__')
    levels=np.unique(np.round(stairs[:,1],3));measure['walking_levels_m']=levels.tolist()
    checks['21_walking_levels_both_banks']=len(levels)==21 and np.allclose(np.diff(levels),.14,atol=.001)
    seats=verts('1ROAD_CAMPUS_water_seating_tread__')
    checks['7_seating_levels_both_banks']=len(np.unique(np.round(seats[:,1],3)))==7
    restored=selected('1ROAD_CAMPUS_restored_bridge_')
    checks['three_authentic_bridges_restored']=len(restored)==3 and all(m['layout']=='campus' for m in restored)
    checks['restored_decks_at_ground_level']=all(abs(np.asarray(m['vertices'])[:,1].max()-.12)<1e-5 for m in restored)
    pool=verts('WATER_entrance_reflecting_pool__')
    checks['separate_shallow_basin_level']=np.allclose(pool[:,1],-.1,atol=1e-5)
    terrace=footprint('1ROAD_CAMPUS_water_seating_tread__').union(footprint('1ROAD_CAMPUS_water_walking_stair__'))
    terrace=terrace.union(footprint('1GRASS_CAMPUS_water_step_garden__'))
    terrain=footprint('1GRASS_terrain__')
    intrusion=terrain.intersection(terrace).area
    checks['terrain_does_not_cover_sunken_stairs']=intrusion<.03
    measure['terrain_terrace_overlap_m2']=intrusion
    path=footprint('1ROAD_CAMPUS_entrance_garden_path__')
    plaza=footprint('1ROAD_CAMPUS_forecourt_paving__')
    checks['entrance_paths_do_not_overlap_axial_paving']=path.intersection(plaza).area<.01
    measure['entrance_path_plaza_overlap_m2']=path.intersection(plaza).area
    area_sum=0.
    for m in selected('1ROAD_CAMPUS_entrance_garden_path__'):
        v=np.asarray(m['vertices']);t=v[np.asarray(m['indices']).reshape(-1,3)]
        area_sum+=float(np.abs(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])[:,1]).sum()/2)
    measure['entrance_path_self_overlap_m2']=max(0.,area_sum-path.area)
    checks['entrance_path_junctions_are_single_surfaces']=area_sum-path.area<.01
    pit=footprint('1PIT_RACE_');road=footprint('1ROAD_RACE_',level=.16)
    overlap=pit.intersection(road).area
    checks['temporary_apron_has_no_coplanar_road_overlap']=overlap<.03
    measure['pit_road_overlap_m2']=overlap
    # A raised ramp can overlap its ground support in plan. Only the same
    # elevation constitutes the coplanar surface defect being checked here.
    measure['pit_under_raised_ramp_plan_overlap_m2']=pit.intersection(footprint('1ROAD_RACE_')).area-overlap
    conversion=json.loads((ROOT/'model/conversion_manifest.json').read_text())
    recorded={r['name'] for r in conversion['replacement_meshes']};actual={m['name'] for m in meshes if m['layout']=='campus'}
    checks['every_replacement_is_recorded']=bool(actual) and actual==recorded
    checks['every_original_is_in_default_glb']=actual<={n['name'] for n in base['nodes']}
    core=json.loads((ROOT/'references/v2/core/core_landscape_trace.json').read_text())
    protected=[]
    for t in core['trees']:
        q=np.asarray(t['source_pixel'])*.944
        rows=[r for r in conversion['trees'] if np.linalg.norm(np.asarray(r['display_pixel'])-q)<1e-5]
        protected.append(len(rows)==1 and not rows[0]['event_replacement'])
    checks['all_60_core_trees_remain_in_both_modes']=len(protected)==60 and all(protected)
    measure.update(campus_meshes=len(base['nodes']),event_meshes=len(event['nodes']),replacement_meshes=len(actual),temporary_tree_relocations=sum(t['event_replacement'] for t in conversion['trees']))
    report={'pass':all(checks.values()),'scene_sha256':digest,'checks':checks,'actual_measurements':measure,'scope':'Actual final meshes and exported GLB isolation/ground profile checks. Plan-derived outlines and photo-estimated details are not surveyed 1:1 accuracy.'}
    (ROOT/'references/v5/groundscape_geometry_audit.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2),flush=True)
    if not report['pass']:raise ValueError('Campus groundscape validation failed')
    return report

if __name__=='__main__':audit()
