"""Run all geometry gates on the same frozen file with one JSON decode."""
import gc
import hashlib
import json
import runpy
import sys
from pathlib import Path
from scene_data import load_scene

ROOT=Path(__file__).resolve().parents[1]
source=ROOT/'model/scene.json'
_,initial=load_scene(source)
tasks=[('ac_route_plan_audit.py',[]),('audit_groundscape_v5.py',[]),('audit_replica_v3.py',[]),
       ('audit_details_v4.py',[]),('audit_refinement_v6.py',[]),('audit_core_landscape.py',[]),
       ('audit_core_landscape.py',['--geometry-only']),('audit_core_low_objects.py',[]),
       ('ac_geometry_qa.py',[str(source),'--output',str(ROOT/'game/geometry-qa.json')]),
       ('ac_visual_qa.py',[str(source)])]
for name,args in tasks:
    print('Running',name,*args,flush=True)
    sys.argv=[name,*args]
    try:
        result=runpy.run_path(str(ROOT/'tools'/name),run_name='__main__')
    except SystemExit as error:
        if error.code not in (None,0):raise
        result={}
    if 'report' in result and result['report'].get('pass') is False:
        raise ValueError(name+' failed')
    del result
    gc.collect()
assert hashlib.sha256(source.read_bytes()).hexdigest()==initial,'Scene changed during validation'
for file in ['references/v3/replica_geometry_audit.json','references/v4/detail_geometry_audit.json',
             'references/v2/core/integrated_core_mesh_audit.json','references/v2/core/low_geometry_core_audit.json']:
    report=json.loads((ROOT/file).read_text())
    assert report['pass'] and report['scene_sha256']==initial,file
visual=json.loads((ROOT/'references/v2/route/visual_obstructions.json').read_text())
assert not any(layout[k] for layout in visual['layouts'].values()
               for k in ['opaque_visual_obstructions','thin_rail_net_crossings'])
print('All geometry gates passed on scene',initial,flush=True)
