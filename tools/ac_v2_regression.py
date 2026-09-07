"""Focused v2 checks for sloped roads, explicit pits and normal/alpha KN5 data."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import numpy as np
from PIL import Image
import build_campus as c
from interior_route import build_interior_route
from ac_build import Route,make_dummies
from ac_geometry_qa import audit
from ac_kn5 import uv_tangents,write_kn5
from ac_validate import inspect_kn5

def run():
    with TemporaryDirectory(prefix='westlake-v2-check-') as temp:
        temp=Path(temp)
        # Texture winding check: deliberately rotate UVs relative to world X/Z.
        p=np.array([[0,0,0],[0,0,2],[2,0,2],[2,0,0]],dtype=float)
        n=np.tile([0,1,0],(4,1));uv=np.array([[0,0],[1,0],[1,1],[0,1]],dtype=float)
        t=uv_tangents(p,n,uv,np.array([0,1,2,0,2,3]))
        assert np.allclose(t,[0,0,1]),t
        Image.new('RGBA',(8,8),(100,150,50,0)).save(temp/'leaf.png')
        Image.new('RGB',(8,8),(128,170,248)).save(temp/'normal.png')
        mesh={'name':'FOLIAGE_test','material':0,'vertices':p.tolist(),'normals':n.tolist(),
              'uvs':uv.tolist(),'indices':[0,1,2,0,2,3]}
        mats=[{'name':'leaf_test','color':[1,1,1,1],'texture':'leaf.png',
               'normal_texture':'normal.png','alpha_tested':True}]
        write_kn5(temp/'material.kn5',mats,[mesh],base_dir=temp)
        result=inspect_kn5(temp/'material.kn5')
        assert len(result['textures'])==2
        assert result['textures']['m0000.dds']['alpha_range']==[0,0]
        assert result['materials'][0]['alpha_tested']
        assert result['materials'][0]['blend_mode']==2
        assert result['materials'][0]['shader']=='ksPerPixelAT_NM'
        assert {m['channel'] for m in result['materials'][0]['textures']}=={'txDiffuse','txNormal'}
        c.MATERIALS.clear();c.BATCHES.clear();c.EXCLUSIONS.clear()
        for name in ['ASPHALT','STONE','CONCRETE','METAL','RED','WHITE','DARK','RACE_GREEN']:
            setattr(c,name,c.material(name.lower(),(.5,.5,.5)))
        meta=build_interior_route(c)
        route=Route(meta['route'])
        dummy=make_dummies(route,meta['track_width'],meta['pit_count'],meta['pit_position'],
                           meta['pit_heading'],meta['pit_nodes'],meta['timing_distances_m'])
        pits=[d for d in dummy if d['name'].startswith('AC_PIT_')]
        assert len(pits)==12 and len({tuple(d['position']) for d in pits})==12
        scene={'materials':c.MATERIALS,'meshes':list(c.BATCHES.values()),'metadata':meta}
        (temp/'scene.json').write_text(json.dumps(scene))
        report=audit(temp/'scene.json',temp/'qa.json')
        assert not any(v['failed_samples'] for v in report['layouts'].values()),json.dumps(report['layouts'])
        summary={'uv_tangents':'passed','normal_and_alpha_kn5':'passed','explicit_pits':'passed',
                 'profile':report['profile'],'road_samples':{k:v['samples'] for k,v in report['layouts'].items()},
                 'scope':'Isolated route geometry and material regression; full campus collision audit is separate.'}
        (Path(__file__).resolve().parents[1]/'references/v2/route/component_regression.json').write_text(json.dumps(summary,indent=2))
        print(json.dumps(summary,indent=2))
if __name__=='__main__':run()
