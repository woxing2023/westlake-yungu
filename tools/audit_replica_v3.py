"""Inspect exported scene geometry against the v3 architectural evidence ledger."""
import hashlib
import json
from pathlib import Path
from scene_data import load_scene
import numpy as np
from shapely.geometry import Polygon

ROOT=Path(__file__).resolve().parents[1]


def audit():
    scene_path=ROOT/'model/scene.json';scene,scene_hash=load_scene(scene_path)
    spec=json.loads((ROOT/'references/v3/replica_spec.json').read_text())
    meshes=scene['meshes'];checks={};details={}
    fingerprints=scene['metadata'].get('input_fingerprints',{})
    required_count=16 if scene['metadata'].get('refinement') else 14 if scene['metadata'].get('groundscape') else (12 if scene['metadata'].get('detail_spec') else 10)
    checks['scene_matches_current_builder_and_spec']=len(fingerprints)==required_count and all(hashlib.sha256((ROOT/n).read_bytes()).hexdigest()==h for n,h in fingerprints.items())
    def vertices(prefix):
        arrays=[np.asarray(m['vertices'],float) for m in meshes if m['name'].startswith(prefix)]
        if not arrays:raise ValueError('Missing actual geometry: '+prefix)
        return np.concatenate(arrays)
    columns=vertices('1WALL_auditorium_drop_columns__')
    # Each independently closed perimeter is 32 side quads. Recover the actual
    # pillar centres and spacing from the emitted vertices, not a metadata count.
    pillar_vertices=32*4
    centres=np.array([columns[i:i+pillar_vertices].mean(axis=0) for i in range(0,len(columns),pillar_vertices)])
    centre=np.array([(745.76-700)*.9142,(655.136-670)*.9142])
    radial=centres[:,[0,2]]-centre
    angles=np.sort(np.arctan2(radial[:,1],radial[:,0]));gaps=np.diff(np.r_[angles,angles[0]+2*np.pi])
    checks['60_actual_drop_columns']=len(centres)==60 and len(columns)%pillar_vertices==0
    checks['columns_evenly_spaced']=float(np.max(abs(gaps-2*np.pi/60)))<.004
    details['column_count']=len(centres)
    details['colonnade_height_m']=float(np.ptp(columns[:,1]))
    ring=vertices('1WALL_academic_ring__');cx=(688.176-700)*.9142;cz=(676.848-670)*.9142
    radii=np.hypot(ring[:,0]-cx,ring[:,2]-cz)
    y0,y1=ring[:,1].min(),ring[:,1].max()
    retreat=float(radii[abs(ring[:,1]-y1)<1e-5].mean()-radii[abs(ring[:,1]-y0)<1e-5].mean())
    checks['inner_glass_is_receding']=6.5<retreat<7.0
    details['inner_glass_base_to_top_retreat_m']=retreat
    roof=vertices('CAMPUS_academic_ring_crown__')
    checks['crown_matches_section_height']=abs(roof[:,1].max()-spec['academic_ring']['roof_crown_m'])<1e-4
    hall=vertices('CAMPUS_auditorium_upper_drum__')
    checks['hall_design_roof_height']=abs(hall[:,1].max()-20.9)<1e-4
    water={m['name']:sorted(set(round(v[1],3) for v in m['vertices'])) for m in meshes if m['name'].startswith('WATER_')}
    checks['documented_water_datum']=all(v==([-.1] if 'entrance_reflecting_pool' in k else ([-4.2] if 'north_west' in k else [-3.2])) for k,v in water.items())
    bed=vertices('LAND_submerged_canal_bed__')
    checks['documented_bed_datum']=np.allclose(bed[:,1],-5.7,atol=1e-5)
    details['water_levels_m']=water
    virtual=[m for m in meshes if m['name'].startswith(('1ROAD_campus_interior__','1ROAD_campus_paved_courts__'))]
    checks['virtual_drive_removed_from_reference_campus']=bool(virtual) and all(m['layout']=='freeroam' for m in virtual)
    checks['virtual_race_removed_from_reference_campus']=all(m['layout']=='circuit' for m in meshes if 'RACE_' in m['name'])
    leaf_meshes=[m for m in meshes if m['name'].startswith('TREE_broadleaf_clusters__')]
    uv=np.concatenate([np.asarray(m['uvs']) for m in leaf_meshes])
    checks['leaf_uvs_exclude_atlas_debris']=bool(len(uv)) and uv[:,0].min()>.09 and uv[:,0].max()<.28 and uv[:,1].min()>.05 and uv[:,1].max()<.15
    checks['original_garden_trace_preserved']=hashlib.sha256((ROOT/'references/v2/core/core_landscape_trace.json').read_bytes()).hexdigest()==spec['preserved']['garden_trace_sha256']
    # Confirm the actual exchange tower's principal axes are non-circular and
    # oblique, rather than the former generic 30m-diameter cylinder.
    tower=vertices('1WALL_conference_elliptical_tower__');plan=tower[:,[0,2]]
    eigenvalues,eigenvectors=np.linalg.eigh(np.cov(plan.T));ratio=float(np.sqrt(eigenvalues[-1]/eigenvalues[0]))
    checks['exchange_oblique_ellipse']=ratio>1.25 and abs(eigenvectors[0,-1])>.25 and abs(eigenvectors[1,-1])>.25
    details['exchange_principal_axis_ratio']=ratio
    details['exchange_principal_axis']=eigenvectors[:,-1].tolist()
    details['reference_only_shared_meshes']=sum(m['layout']=='shared' for m in meshes)
    details['virtual_drive_meshes']=sum(m['layout']=='freeroam' for m in meshes)
    details['virtual_race_meshes']=sum(m['layout']=='circuit' for m in meshes)
    checks={k:bool(v) for k,v in checks.items()}
    report={'version':scene['metadata']['version'],'scene_sha256':scene_hash,
            'spec_sha256':hashlib.sha256((ROOT/'references/v3/replica_spec.json').read_bytes()).hexdigest(),
            'pass':all(checks.values()),'checks':checks,'actual_mesh_measurements':details,
            'scope':'Counts, material UV domain, hydraulic heights, sloped facade geometry and layout isolation checked on final emitted mesh. This is not surveyed 1:1 accuracy or an AC game test.'}
    (ROOT/'references/v3/replica_geometry_audit.json').write_text(json.dumps(report,indent=2))
    print(json.dumps(report,indent=2))
    if not report['pass']:raise ValueError('Replica geometry checks failed')
    return report


if __name__=='__main__':audit()
