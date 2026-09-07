"""Engineering-datum water, planted banks and actual terrain excavation.

2021 phase-I report: campus ground typically 5.7m, normal water 2.5m,
bed 0m. Plan shoreline stationing is still approximate, and is recorded as such.
"""
import math
import numpy as np
from shapely import constrained_delaunay_triangles
from shapely.geometry import Polygon, Point, box
from shapely.ops import unary_union
from shapely.prepared import prep
import architecture_v3
import core_landscape

BANK_REGION = None
TREE_EXCLUSION = None


def excludes_tree(x,z):
    return TREE_EXCLUSION is not None and TREE_EXCLUSION.contains(Point(x,z))


def _polygons(mesh):
    out=[]
    for i in range(0,len(mesh['vertices']),4):
        p=Polygon([(v[0],v[2]) for v in mesh['vertices'][i:i+4]])
        if p.area>1e-7:
            if not p.is_valid:p=p.buffer(0)
            out.append(p)
    return out


def _surface(c,name,mat,geom,height,tile=4):
    if geom.is_empty:return
    for tri in constrained_delaunay_triangles(geom).geoms:
        p=list(tri.exterior.coords)[:3]
        if Polygon(p).exterior.is_ccw:p.reverse()
        vs=[[x,float(height(x,z) if callable(height) else height),z] for x,z in p]
        uv=[[x/tile,z/tile] for x,z in p]
        c.quad(name,mat,vs+[vs[-1]],uv+[uv[-1]])


def build(c):
    import groundscape_v5
    global BANK_REGION, TREE_EXCLUSION
    d=architecture_v3.spec()['hydrology'];level=d['water_local_y_m'];bed=d['bed_local_y_m']
    # Remove the former uniform above-water coping and short vertical canal wall.
    for key in list(c.BATCHES):
        if key[0].startswith(('LAND_water_banks','LAND_canal_stone_coping','LAND_canal_retaining_stone','1GRASS_terrain','LAND_submerged_canal_bed')):
            del c.BATCHES[key]
    water_parts=[];external_parts=[]
    for key,m in c.BATCHES.items():
        if not key[0].startswith('WATER_'):continue
        if key[0]=='WATER_entrance_reflecting_pool':continue
        external=key[0]=='WATER_north_west'
        y=d['external_water_design_elevation_m']-d['local_zero_design_elevation_m'] if external else level
        for i,v in enumerate(m['vertices']):m['vertices'][i]=[v[0],y,v[2]]
        (external_parts if external else water_parts).extend(_polygons(m))
    water=unary_union(water_parts).buffer(0)
    outside=unary_union(external_parts).buffer(0)
    all_water=water.union(outside)
    # Roads and existing hard landscape are retained as supports. At their edge
    # the bank rises to grade, avoiding unsupported strips or new road steps.
    protect=[]
    for key,m in c.BATCHES.items():
        if key[2]!='shared':continue
        if key[0].startswith(('1ROAD','1PIT','LAND_plaza','LAND_service_paving')):
            protect.extend(_polygons(m))
    protect += [box(x-w/2,z-h/2,x+w/2,z+h/2) for x,z,w,h in c.ENVELOPES]
    protect.append(Polygon([c.xy(x*.944,y*.944) for x,y in core_landscape.trace_data()['paved_domain']['source_pixels']]))
    protected=unary_union(protect).difference(all_water).buffer(.04)
    width=(d['bank_top_local_y_m']-(level-.30))*d['soft_bank_slope_horizontal_per_vertical']
    cut=groundscape_v5.TERRAIN_CUT
    bank=all_water.buffer(width,quad_segs=3).difference(all_water).difference(protected).difference(cut)
    BANK_REGION=all_water.union(bank).union(cut)
    TREE_EXCLUSION=prep(BANK_REGION.buffer(.7))
    terrain=box(-1100,-1050,1100,1050).difference(BANK_REGION)
    _surface(c,'1GRASS_terrain',c.GRASS,terrain,-.015,4.5)
    _surface(c,'LAND_submerged_canal_bed',c.DARK,all_water,bed,3)
    wet=c.material('shore_wet_masonry',(.19,.23,.19),.92)
    def bank_height(x,z):
        p=Point(x,z);distance=all_water.distance(p)
        this_level=(d['external_water_design_elevation_m']-d['local_zero_design_elevation_m']) if outside.distance(p)<water.distance(p) else level
        remaining=max(.0001,min(width-distance,protected.distance(p)))
        f=distance/(distance+remaining) if distance else 0
        return this_level-.3+(d['bank_top_local_y_m']-this_level+.3)*f
    previous=all_water
    for i,dist in enumerate([.38,2.5,5.5,width]):
        outer=all_water.buffer(dist,quad_segs=3)
        region=outer.difference(previous).intersection(bank)
        _surface(c,'LAND_shore_submerged_stone' if i==0 else '1GRASS_sloping_canal_banks',wet if i==0 else c.GRASS,region,bank_height,2.2 if i==0 else 4.5)
        previous=outer
    # Submerged masonry drops to the 0m design bed. It is visible through the
    # shallow fringe, not a repeating decorative wall above the whole river.
    for poly in ([all_water] if all_water.geom_type=='Polygon' else all_water.geoms):
        for ring in [poly.exterior,*poly.interiors]:
            pts=list(ring.coords)
            for a,b in zip(pts,pts[1:]):
                if math.dist(a,b)<.005:continue
                y=bank_height(*a)
                c.quad('LAND_submerged_bank_masonry',wet,[[a[0],bed,a[1]],[a[0],y,a[1]],[b[0],y,b[1]],[b[0],bed,b[1]]],
                       [[0,0],[0,(y-bed)/2],[math.dist(a,b)/2,(y-bed)/2],[math.dist(a,b)/2,0]])
    c.HYDROLOGY_STATS={'campus_water_local_y_m':level,'bed_local_y_m':bed,
                       'design_datum_m':d['local_zero_design_elevation_m'],
                       'normal_water_depth_m':level-bed,'excavated_plan_area_m2':round(BANK_REGION.area,2),
                       'protected_core_trace_unchanged':True,
                       'scope':'Documented relative water/bed levels, approximate shoreline and bank slope stationing; full variable site grades remain unresolved'}
