#!/usr/bin/env python3
"""Check the integrated scene meshes against the committed core drawing trace."""
import hashlib
import argparse
import json
import math
import re
from pathlib import Path
from scene_data import load_scene
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import core_landscape as core

ROOT=Path(__file__).resolve().parents[1]


def main(geometry_only=False):
    scene_path=ROOT/'model/scene.json'
    scene,scene_hash=load_scene(scene_path)
    d=core.trace_data()
    meshes=scene['meshes'];names=[m['name'] for m in meshes]
    # The botanical builder emits exactly 216 branch-side quads per tree:
    # 9 trunk + 5*5 roots + 7*6 primary + 7*4*5 secondary. The first nine
    # bottom ring samples recover the root centre even though the trunk leans.
    branches=np.concatenate([np.asarray(m['vertices'],float) for m in meshes
                             if m['name'].startswith('TREE_camphor_branches')])
    stride=(9+5*5+7*6+7*4*5)*4
    if len(branches)%stride:
        raise ValueError('Botanical branch topology changed; revise root extraction')
    trunk_centres=np.array([branches[i:i+36:4].mean(axis=0)
                            for i in range(0,len(branches),stride)])
    fixed=np.array([[((t['source_pixel'][0]*.944)-700)*.9142,0,
                     ((t['source_pixel'][1]*.944)-670)*.9142] for t in d['trees']])
    distances=np.linalg.norm(fixed[:,None,:]-trunk_centres[None,:,:],axis=2)
    nearest=np.argmin(distances,axis=1)
    error=distances[np.arange(len(fixed)),nearest]
    inside=[]
    for i,(x,y,z) in enumerate(trunk_centres):
        if core.inside_traced_domain(x/.9142+700,z/.9142+670):
            inside.append(i)
    centre=np.array([(688.176-700)*.9142,(676.848-670)*.9142])
    expected=np.array([128.856,164.728])*.9142
    if scene['metadata'].get('replica_spec'):
        spec=json.loads((ROOT/scene['metadata']['replica_spec']).read_text())['academic_ring']
        ring=np.concatenate([np.asarray(m['vertices'],float) for m in meshes
                             if m['name'].startswith(('1WALL_academic_ring__','1WALL_academic_ring_outer__'))])
        roof=ring[abs(ring[:,1]-spec['floor_levels_m'][0])<.00001]
        expected[0]+=spec['inner_glass_retreat_m'][0]
        reference_section='Ground glazing datum; upper facade and roof retreat follow HENN section, audited separately in v3'
    else:
        roof=np.concatenate([np.asarray(m['vertices'],float) for m in meshes
                             if m['name'].startswith('CAMPUS_academic_ring_roof__')])
        reference_section='Legacy vertical ring roof edges'
    radii=np.linalg.norm(roof[:,[0,2]]-centre,axis=1)
    radius_error=np.min(abs(radii[:,None]-expected[None,:]),axis=1)
    legacy=['LAND_central_garden_paths','LAND_garden_ring','LAND_garden_centre',
            'LAND_park_benches','TREE_canopies','TREE_trunks']
    legacy_found=[n for n in names if any(n.startswith(k) for k in legacy)]
    lawn_names=[n for n in names if n.startswith('LAND_core_L') and '_lawn__' in n]
    source=ROOT/d['sources'][0]['local_file']
    if not geometry_only and not source.exists():
        raise FileNotFoundError(f'{source} is absent; run with --geometry-only to validate the distributable source without reference photography')
    source_hash=None if geometry_only else hashlib.sha256(source.read_bytes()).hexdigest()
    reference_verified=bool(source_hash and source_hash==d['sources'][0]['sha256'])
    report={
        'scene_sha256':scene_hash,
        'trace_sha256':hashlib.sha256(core.TRACE.read_bytes()).hexdigest(),
        'source_masterplan_sha256':source_hash,
        'source_masterplan_sha256_matches':None if geometry_only else reference_verified,
        'reference_verified':reference_verified,
        'validation_mode':'geometry_only' if geometry_only else 'geometry_and_reference',
        'scene_version':scene['metadata']['version'],
        'metadata_core_landscape':scene['metadata']['core_landscape'],
        'all_scene_trees':len(trunk_centres),
        'fixed_tree_count':len(fixed),
        'actual_trunks_inside_protected_core':len(inside),
        'unique_tree_matches':len(set(nearest.tolist())),
        'max_fixed_tree_centre_error_m':float(error.max()),
        'float_storage_tolerance_m':0.00002,
        'unexpected_tree_indices_inside_core':sorted(set(inside)-set(nearest.tolist())),
        'legacy_meshes_found':legacy_found,
        'actual_lawn_mesh_count':len(lawn_names),
        'ring_reference_section':reference_section,
        'ring_expected_inner_outer_radius_m':expected.tolist(),
        'ring_actual_min_max_radius_m':[float(radii.min()),float(radii.max())],
        'ring_max_radius_error_m':float(radius_error.max()),
        'tree_matches':[{'id':t['id'],'mesh_tree_index':int(i),'centre_error_m':float(e)}
                        for t,i,e in zip(d['trees'],nearest,error)],
        'scope':'Integrated-mesh position/topology audit. No surveyed accuracy or in-game driving test is implied.'
    }
    report['pass']=bool((geometry_only or reference_verified) and error.max()<.00002
                    and len(inside)==len(fixed) and len(set(nearest.tolist()))==len(fixed)
                    and not report['unexpected_tree_indices_inside_core']
                    and not legacy_found and len(lawn_names)==len(d['lawns'])
                    and radius_error.max()<.00002)
    # The previous source had three research bars extending through the ring
    # into the protected courtyard. Check the integrated collision boxes too.
    envelopes_path=ROOT/'references/v2/core/academic_bar_envelopes.json'
    if envelopes_path.exists():
        from shapely.geometry import Polygon, box
        envelopes=json.loads(envelopes_path.read_text())
        owned={e['name']:e for e in envelopes['entries']}
        actual={}
        for m in meshes:
            match=re.match(r'^1WALL_(academic_(?:west|southwest|south|southeast|east)_\d+)__',m['name'])
            if match:
                actual.setdefault(match.group(1),[]).extend(m['vertices'])
        domain=Polygon(d['paved_domain']['source_pixels'])
        missing=sorted(set(owned)-set(actual));checks=[]
        for name,e in owned.items():
            if name not in actual:
                continue
            vs=np.asarray(actual[name],float)
            x0=(vs[:,0].min()/.9142+700)/.944;x1=(vs[:,0].max()/.9142+700)/.944
            y0=(vs[:,2].min()/.9142+670)/.944;y1=(vs[:,2].max()/.9142+670)/.944
            bounds=np.array([x0,y0,x1,y1])
            checks.append({'name':name,'bbox_max_error_m':float(max(abs(bounds-e['source_bbox_pixels']))*.8630048),
                           'protected_core_overlap_m2':box(*bounds).intersection(domain).area*.8630048**2})
        report['academic_bars']={'source_sha256':hashlib.sha256(envelopes_path.read_bytes()).hexdigest(),
                                 'expected_count':len(owned),'actual_count':len(actual),'missing':missing,
                                 'maximum_bbox_error_m':max((v['bbox_max_error_m'] for v in checks),default=0),
                                 'total_protected_core_overlap_m2':sum(v['protected_core_overlap_m2'] for v in checks),
                                 'checks':checks}
        report['pass']=bool(report['pass'] and not missing and len(actual)==len(owned)
                            and report['academic_bars']['maximum_bbox_error_m']<.00005
                            and report['academic_bars']['total_protected_core_overlap_m2']<.001)
    target=ROOT/('references/v2/core/integrated_core_mesh_audit_geometry_only.json' if geometry_only else 'references/v2/core/integrated_core_mesh_audit.json')
    target.write_text(json.dumps(report,ensure_ascii=False,indent=2))
    # Project actual scene triangles, not the source JSON polygons, to the plan.
    crop=(548,531,915,900);factor=5
    size=((crop[2]-crop[0])*factor,(crop[3]-crop[1])*factor)
    background=None if geometry_only else Image.open(source).convert('RGBA').crop(crop).resize(size)
    overlay=Image.new('RGBA',size);dr=ImageDraw.Draw(overlay)
    clean=Image.new('RGB',size,(146,170,119));dc=ImageDraw.Draw(clean)
    def pix(v):
        px=(v[0]/.9142+700)/.944;py=(v[2]/.9142+670)/.944
        return ((px-crop[0])*factor,(py-crop[1])*factor)
    selected=[]
    for m in meshes:
        n=m['name']
        if n.startswith('LAND_core_plan_paving'):selected.append((0,m,(190,190,181),(220,149,20,18)))
        elif n.startswith('LAND_core_L') and '_lawn__' in n:selected.append((1,m,(91,129,61),(30,155,70,42)))
        elif n.startswith('LAND_core_L') and '_flush_edge__' in n:selected.append((2,m,(126,130,113),(0,130,65,185)))
        elif n.startswith('CAMPUS_academic_ring_roof__'):selected.append((3,m,(229,229,214),(35,95,195,58)))
        elif n.startswith('CAMPUS_academic_ring_roof_lattice__'):selected.append((4,m,(171,178,167),(38,72,140,120)))
    for _,m,color,alpha in sorted(selected,key=lambda x:x[0]):
        vs=m['vertices'];ind=m['indices']
        for i in range(0,len(ind),3):
            triangle=[pix(vs[k]) for k in ind[i:i+3]]
            dr.polygon(triangle,fill=alpha);dc.polygon(triangle,fill=color)
    fontpath='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
    font=ImageFont.truetype(fontpath,13) if Path(fontpath).exists() else None
    for t,i in zip(d['trees'],nearest):
        x,y=pix(trunk_centres[i]);r=4
        dr.ellipse((x-r,y-r,x+r,y+r),fill=(216,37,26,255));dc.ellipse((x-r,y-r,x+r,y+r),fill=(74,42,22))
        dr.text((x+6,y-12),t['id'],fill=(147,30,20,255),font=font)
    if background is not None:
        Image.alpha_composite(background,overlay).convert('RGB').save(ROOT/'references/v2/core/integrated_core_mesh_overlay.png')
    clean.save(ROOT/'references/v2/core/integrated_core_mesh_plan.png')
    print(json.dumps({k:v for k,v in report.items() if k!='tree_matches'},ensure_ascii=False,indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--geometry-only',action='store_true',help='Validate coordinates/meshes and render a clean top-down plan without the copyrighted source drawing')
    main(parser.parse_args().geometry_only)
