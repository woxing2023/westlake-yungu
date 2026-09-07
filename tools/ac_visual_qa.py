"""Audit low opaque visual geometry for road occlusion independently of colliders.

Only opaque triangles are tested. Alpha-cut foliage cannot be judged by its
bounding quad. Hits are review findings, not evidence of game-engine collision.
"""
import argparse,hashlib,json
from pathlib import Path
from scene_data import load_scene
import numpy as np
from ac_build import Route
from ac_geometry_qa import ProjectedTriangles

def audit(scene_path,output):
    scene,digest=load_scene(scene_path)
    meta=scene['metadata'];width=float(meta['track_width']);materials=scene['materials']
    results={}
    for layout in ('freeroam','circuit'):
        route=Route(meta.get('freeroam_route',meta['route']) if layout=='freeroam' else meta['route'])
        max_y=float(route.points[:,1].max())+1.85;candidates=[]
        for m in scene['meshes']:
            if m.get('layout','shared') not in ('shared',layout):continue
            if m['name'].startswith(('1ROAD','1PIT','1WALL','1GRASS','1KERB','1SAND')):continue
            mat=materials[m['material']]
            if mat.get('alpha_mode') in ('MASK','BLEND') or mat.get('alpha_tested') or mat.get('alpha_blend'):continue
            vs=np.array(m['vertices']);ii=np.array(m['indices']).reshape(-1,3);tri=vs[ii]
            keep=(tri[:,:,1].min(axis=1)<max_y)&(tri[:,:,1].max(axis=1)>.22)
            if keep.any():candidates.append({**m,'indices':ii[keep].ravel().tolist()})
        visual=ProjectedTriangles(candidates)
        thin=ProjectedTriangles([m for m in candidates if 'bridge_railings' in m['name'] or 'court_net' in m['name']])
        groups={};thin_groups={};samples=0
        for distance in np.arange(0,route.length,1.0):
            for offset in (-width/2+.5,0,width/2-.5):
                point,_=route.at(distance,offset,lift=0);samples+=1
                after,_=route.at(distance+1,offset,lift=0)
                for name in thin.crossing_walls(point,after):
                    if name not in thin_groups:thin_groups[name]={'crossings':0,'first_examples':[]}
                    thin_groups[name]['crossings']+=1
                    if len(thin_groups[name]['first_examples'])<8:
                        thin_groups[name]['first_examples'].append({'distance_m':float(distance),'offset_m':float(offset),'road_position_xyz':point})
                blockers=[(name,y) for name,y in visual.hits(point) if point[1]+.075<y<point[1]+1.85]
                for name,y in blockers:
                    if name not in groups:groups[name]={'samples':0,'first_examples':[]}
                    groups[name]['samples']+=1
                    if len(groups[name]['first_examples'])<8:
                        groups[name]['first_examples'].append({'distance_m':float(distance),'offset_m':float(offset),
                            'road_position_xyz':point,'surface_y':y,
                            'display_pixel':[point[0]/meta['plan_scale_m_per_display_pixel']+700,point[2]/meta['plan_scale_m_per_display_pixel']+670]})
        results[layout]={'samples':samples,'candidate_triangles':len(visual.xyz),'opaque_visual_obstructions':groups,'thin_rail_net_crossings':thin_groups}
    result={'scene_sha256':digest,'sample_spacing_m':1.0,'scope':'Opaque low visual surfaces only. A blocker may be a decorative step, deck, fence or branch; findings require geometry review. Alpha-cut foliage is excluded.', 'layouts':results}
    Path(output).write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))
    return result
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('scene',type=Path);p.add_argument('--output',type=Path,default=Path('references/v2/route/visual_obstructions.json'));a=p.parse_args();audit(a.scene,a.output)
