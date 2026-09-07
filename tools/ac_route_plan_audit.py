"""Compare the proposed interior corridor with registered plan and mesh footprints."""
import sys,json,math,hashlib,xml.etree.ElementTree as ET
from pathlib import Path
from scene_data import load_scene
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from shapely.geometry import LineString,Polygon,Point
from shapely.ops import unary_union
import build_campus as c
from interior_route import make_route,CONTROL_PIXELS,WIDTH,SECTORS
ROOT=Path(__file__).resolve().parents[1]
dest=ROOT/'references/v2/route';dest.mkdir(parents=True,exist_ok=True)
p,features=make_route(c);line=LineString(p[:,[0,2]])
line=LineString([*line.coords,line.coords[0]])
reg=json.loads((ROOT/'references/raw/registration_landmarks.json').read_text());mat=np.array(reg['affine_pixel_xy1_to_east_north_m']);inv=np.linalg.inv(mat[:2]);lon0,lat0=reg['origin_wgs84']
def en(ll):return np.array([(ll[0]-lon0)*111320*math.cos(math.radians(lat0)),(ll[1]-lat0)*111320])
def display_px(en):return ((np.array(en)-mat[2])@inv)*[1888/2000,1334/1414]
def original_px(world):return [(world[0]/c.S+700)*2000/1888,(world[1]/c.S+670)*1414/1334]
osm=ET.parse(ROOT/'references/raw/osm_campus_bbox.osm').getroot();nodes={e.attrib['id']:en((float(e.attrib['lon']),float(e.attrib['lat']))) for e in osm.findall('node')}
polygons=[];roads=[]
for w in osm.findall('way'):
 tags={n.attrib['k']:n.attrib['v'] for n in w.findall('tag')};refs=[n.attrib['ref'] for n in w.findall('nd') if n.attrib['ref'] in nodes]
 if len(refs)<2:continue
 pts=[c.xy(*display_px(nodes[n])) for n in refs]
 if 'building' in tags and len(pts)>3 and refs[0]==refs[-1]:
  poly=Polygon(pts)
  if poly.is_valid:polygons.append((tags.get('name',tags.get('ref',w.attrib['id'])),poly))
 if tags.get('highway') in ['service','unclassified','residential']:roads.append(LineString(pts))
conflicts=[{'name':name,'distance_m':round(line.distance(poly),3),'overlap_m2':round(line.buffer(WIDTH/2).intersection(poly).area,3),'bbox_pixels':[poly.bounds[0]/c.S+700,poly.bounds[1]/c.S+670,poly.bounds[2]/c.S+700,poly.bounds[3]/c.S+670],'conflict_pixel':[line.buffer(WIDTH/2).intersection(poly).centroid.x/c.S+700,line.buffer(WIDTH/2).intersection(poly).centroid.y/c.S+670]} for name,poly in polygons if line.distance(poly)<WIDTH/2]
mesh_conflicts=[];actual_route_shapes=[];scene_route_matches=None;scene_hash=None
scene_path=ROOT/'model/scene.json'
if scene_path.exists() and "--skip-mesh" not in sys.argv:
 scene,scene_hash=load_scene(scene_path)
 actual=np.array(scene['metadata']['route'])
 scene_route_matches=actual.shape==p.shape and bool(np.allclose(actual,p,atol=1e-6))
 for mesh in scene['meshes']:
  if mesh['name'].startswith('1ROAD_RACE_interior'):
   vs=np.asarray(mesh['vertices']);tri=vs[np.asarray(mesh['indices']).reshape(-1,3)]
   actual_route_shapes.append(unary_union([Polygon(t[:,[0,2]]) for t in tri]))
  if not mesh['name'].startswith('1WALL') or 'RACE' in mesh['name'] or mesh['layout']=='campus':continue
  vs=np.asarray(mesh['vertices']);tri=vs[np.asarray(mesh['indices']).reshape(-1,3)]
  projected=[Polygon(t[:,[0,2]]) for t in tri if abs(np.cross(t[1]-t[0],t[2]-t[0])[1])>.001]
  if not projected:continue
  shape=unary_union(projected)
  if line.distance(shape)<WIDTH/2:mesh_conflicts.append({'name':mesh['name'],'distance_m':round(line.distance(shape),3),'overlap_m2':round(line.buffer(WIDTH/2).intersection(shape).area,3)})
delta=np.roll(p,-1,axis=0)-p;horizontal=np.linalg.norm(delta[:,[0,2]],axis=1);directions=delta[:,[0,2]]/horizontal[:,None]
turn=np.arccos(np.clip(np.sum(directions*np.roll(directions,1,axis=0),axis=1),-1,1))
radius=(horizontal+np.roll(horizontal,1))/2/np.maximum(turn,1e-8)
core_path=ROOT/'references/v2/core/core_landscape_trace.json'
core_conflicts=[];trees=[];actual_lawn_conflicts=[]
actual_route_shape=unary_union(actual_route_shapes)
if core_path.exists():
 core=json.loads(core_path.read_text())
 for lawn in core['lawns']:
  shape=Polygon([c.xy(*(np.asarray(q)*.944)) for q in lawn['source_pixels']])
  area=line.buffer(WIDTH/2).intersection(shape).area
  actual_area=actual_route_shape.intersection(shape).area
  if actual_area>.01:actual_lawn_conflicts.append({'id':lawn['id'],'overlap_m2':round(actual_area,3)})
  if area>.01:core_conflicts.append({'id':lawn['id'],'overlap_m2':round(area,3),'intersection_pixel':[line.buffer(WIDTH/2).intersection(shape).centroid.x/c.S+700,line.buffer(WIDTH/2).intersection(shape).centroid.y/c.S+670]})
 for tree in core['trees']:
  distance=line.distance(Point(c.xy(*(np.asarray(tree['source_pixel'])*.944))))
  trees.append({'id':tree['id'],'centerline_distance_m':round(distance,3),'trunk_road_edge_clearance_m':round(distance-WIDTH/2-.35,3)})
 trees.sort(key=lambda t:t['centerline_distance_m'])
report={'scene_sha256':scene_hash,'scene_route_matches_design':scene_route_matches,'actual_road_mesh_lawn_overlaps':actual_lawn_conflicts,'core_trace_sha256':hashlib.sha256(core_path.read_bytes()).hexdigest() if core_path.exists() else None,'protected_tree_count':len(trees),'core_lawn_overlaps':core_conflicts,'nearest_core_trees':trees[:8],'mesh_audit_skipped': '--skip-mesh' in sys.argv,'length_m':float(np.linalg.norm(delta,axis=1).sum()),'width_m':WIDTH,'min_radius_m':float(np.min(radius)),
 'max_gradient_pct':float(np.max(abs(delta[:,1])/horizontal)*100),'relief_range_m':float(np.ptp(p[:,1])),
 'osm_footprint_overlaps':conflicts,'current_mesh_footprint_overlaps':mesh_conflicts,
 'reference_discrepancies':[{'osm_way':'1087909093','issue':'Registered OSM library south edge lies at display y514.17; HENN traced podium is y506 and stairs y505-507. Route follows the requested architectural drawing and reconstructed physical library; the OSM overlap is retained as an unresolved source-alignment difference.'}],
 'scope':'Manual plan corridor review, not proof of surveyed road widths; OSM registration is approximate.'}
(dest/'plan_route_audit.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
im=Image.open(ROOT/'references/henn_westlakeuniversity_plan_masterplan.jpg').convert('RGBA');ov=Image.new('RGBA',im.size);d=ImageDraw.Draw(ov)
for name,poly in polygons:d.line([tuple(original_px(q)) for q in poly.exterior.coords],fill=(138,62,176,100),width=2)
for r in roads:d.line([tuple(original_px(q)) for q in r.coords],fill=(15,132,66,100),width=2)
for feature in features:
 pt=c.xy(*feature['pixel']);x,y=original_px(pt);d.ellipse((x-18,y-18,x+18,y+18),fill=(249,191,66,225))
d.line([tuple(original_px(q)) for q in line.coords],fill=(241,86,38,245),width=8,joint='curve')
font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',20)
for n,sec in enumerate(SECTORS,1):
 x,y=original_px(c.xy(*sec['pixel']));d.ellipse((x-15,y-15,x+15,y+15),fill=(18,51,65,255));d.text((x-6,y-11),str(n),font=font,fill='white')
d.rectangle((1435,110,1995,660),fill=(255,255,255,240))
for i,t in enumerate(['INTERIOR CAMPUS ROUTE / v0.2',f'{report["length_m"]/1000:.2f} km / {WIDTH:g} m event corridor','Orange: campus interior route','Green: mapped service roads','Purple: mapped building footprints','Amber discs: removable bridge relief','Inner academic garden excluded','Existing hardscape / service courts','Bridge heights are virtual design','Footprints and clearances still reviewed']):d.text((1450,130+i*45),t,font=font,fill=(22,44,54,255))
Image.alpha_composite(im,ov).convert('RGB').save(dest/'interior_route_plan_overlay.png')
print(json.dumps(report,ensure_ascii=False,indent=2))
if '--skip-mesh' not in sys.argv and (scene_route_matches is not True or mesh_conflicts or core_conflicts or actual_lawn_conflicts):
 raise SystemExit('Final route overlaps campus geometry or differs from the design; see plan_route_audit.json')
