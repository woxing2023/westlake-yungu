#!/usr/bin/env python3
"""Audit every low scene object against the traced core, without reference images."""
from pathlib import Path
from scene_data import load_scene
import json,sys,hashlib
import numpy as np
from shapely.geometry import Polygon,Point,box
from shapely.ops import unary_union
import core_landscape as core
ROOT=Path(__file__).resolve().parents[1];scene_path=ROOT/'model/scene.json';scene,scene_hash=load_scene(scene_path);d=core.trace_data()
def world(poly):return [[(x*.944-700)*.9142,(y*.944-670)*.9142] for x,y in poly]
lawns=[Polygon(world(core._rounded(l['source_pixels']))) for l in d['lawns']];union=unary_union(lawns);bounds=union.bounds;domain=Polygon(world(d['paved_domain']['source_pixels']));trees=[Point(world([t['source_pixel']])[0]) for t in d['trees']]
records=[];below=[];considered=[]
for m in scene['meshes']:
 name=m['name']
 if name.startswith(('TREE_','LAND_core_','1GRASS_terrain')):continue
 v=np.asarray(m['vertices'],float)
 if v[:,1].min()>1.6:continue
 if v[:,0].max()<bounds[0] or v[:,0].min()>bounds[2] or v[:,2].max()<bounds[1] or v[:,2].min()>bounds[3]:continue
 ix=np.asarray(m['indices']).reshape(-1,3);tri=v[ix];mask=(tri[:,:,1].min(axis=1)<=1.6)&(tri[:,:,0].max(axis=1)>=bounds[0])&(tri[:,:,0].min(axis=1)<=bounds[2])&(tri[:,:,2].max(axis=1)>=bounds[1])&(tri[:,:,2].min(axis=1)<=bounds[3]);tri=tri[mask]
 polys=[]
 for t in tri:
  p=Polygon(t[:,[0,2]])
  if p.area>1e-8 and p.intersects(union):polys.append(p)
 if not polys:continue
 footprint=unary_union(polys);overlap=footprint.intersection(union);a=overlap.area
 if a<1e-5:continue
 hits=[{'lawn':l['id'],'area_m2':round(p.intersection(footprint).area,5)} for l,p in zip(d['lawns'],lawns) if p.intersection(footprint).area>1e-5]
 thits=[d['trees'][i]['id'] for i,p in enumerate(trees) if footprint.buffer(.25).contains(p)]
 rec={'name':name,'min_y_m':float(v[:,1].min()),'max_y_m':float(v[:,1].max()),'overlap_lawn_m2':round(a,5),'affected_lawns':hits,'affected_tree_discs_0_25m':thits}
 if v[:,1].max()<=.076 and not name.startswith(('1ROAD','1WALL','1PIT')):below.append(rec)
 else:records.append(rec)
report={'scene_sha256':scene_hash,'method':'All scene meshes except explicit core layers, tree parts and global base terrain; triangle footprints with any vertex <=1.6m, projected and intersected against 26 exact grass polygons; physical road/wall meshes always considered; visual-only layers entirely <=0.076m classified as below grass.','problems':records,'below_grass_visual_layers':below,'problem_count':len(records),'pass':len(records)==0}
(ROOT/'references/v2/core/low_geometry_core_audit.json').write_text(json.dumps(report,ensure_ascii=False,indent=2));print(json.dumps(report,ensure_ascii=False,indent=2))
