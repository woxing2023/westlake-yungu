"""Campus-first forecourt geometry, original HENN pixels, reversible event conversion.

The plan fixes horizontal outlines. Tread heights, stone modules and drainage
details are photo estimates, not measured construction dimensions.
"""
import json, math
from contextlib import contextmanager
from pathlib import Path
import numpy as np
from shapely.geometry import Polygon, Point, LineString, box
from shapely.geometry.polygon import orient
from shapely.ops import unary_union
from shapely import constrained_delaunay_triangles
import hydrology_v3

ROOT=Path(__file__).resolve().parents[1]
TERRAIN_CUT=None
GROUND_DOMAIN=None
CONVERSION=None
TREE_RECORDS=[]

def spec():
    return json.loads((ROOT/'references/v5/groundscape_trace.json').read_text())

def world(c,p):return c.xy(p[0]*.944,p[1]*.944)

def polygon(c,p):return Polygon([world(c,q) for q in p])

def rect(c,b):
    x,z=world(c,b[:2]);xx,zz=world(c,b[2:]);return box(x,z,xx,zz)

@contextmanager
def layout(c,value):
    previous=getattr(c,'ACTIVE_LAYOUT','shared');c.ACTIVE_LAYOUT=value
    try:yield
    finally:c.ACTIVE_LAYOUT=previous

def surface(c,name,mat,geom,y,tile=2):
    if geom.is_empty:return
    for tri in constrained_delaunay_triangles(geom).geoms:
        pts=list(tri.exterior.coords)[:3]
        if Polygon(pts).exterior.is_ccw:pts.reverse()
        vs=[[x,y,z] for x,z in pts];uv=[[x/tile,z/tile] for x,z in pts]
        c.quad(name,mat,vs+[vs[-1]],uv+[uv[-1]])

def retaining_sides(c,name,geom,top,bottom=-3.65):
    """Close excavated terrace boundaries; no exposed backs of floating treads."""
    for poly in ([geom] if geom.geom_type=='Polygon' else geom.geoms):
        poly=orient(poly,sign=1)
        for ring in [poly.exterior,*poly.interiors]:
            pts=list(ring.coords)
            for a,b in zip(pts,pts[1:]):
                length=math.dist(a,b)
                c.quad(name,c.WHITE,[[a[0],top,a[1]],[b[0],top,b[1]],[b[0],bottom,b[1]],[a[0],bottom,a[1]]],[[0,(top-bottom)/2],[length/2,(top-bottom)/2],[length/2,0],[0,0]])

def init(c):
    """The corridor classifies replacement features; it never chooses tree sites."""
    global CONVERSION
    from interior_route import make_route, WIDTH
    route,_=make_route(c);p=route[:,[0,2]].tolist()
    areas=[LineString(p+[p[0]]).buffer(WIDTH/2+1.5)]
    x,z=c.xy(681,1090);areas.append(box(x-32,z-14,x+32,z+14))
    for coords in [[(654,1129),(646,1119),(642,1104),(648,1090)],[(712,1090),(720,1100),(721,1116),(715,1129)]]:
        areas.append(LineString(c.path_pixels(coords)).buffer(5.6))
    CONVERSION=unary_union(areas)

def tree_layout(c,px,py):
    x,z=c.xy(px,py)
    # Independent trunks are moved off-site in the virtual event configuration.
    # Full campus retains the same trees at the same generated positions.
    replace=CONVERSION is not None and CONVERSION.distance(Point(x,z))<1.4
    TREE_RECORDS.append({'display_pixel':[px,py],'world_xz':[x,z],'event_replacement':replace})
    return 'campus' if replace else 'shared'

def excludes_scatter(x,z):
    return GROUND_DOMAIN is not None and GROUND_DOMAIN.contains(Point(x,z))

def _stone_materials(c):
    # Scan-derived grain with restrained per-slab tint; joints are actual gaps.
    mats=[]
    for i,t in enumerate([.95,.965,.98,.99,1.0]):
        m=c.material('forecourt_granite_'+str(i),(t,t*.998,t*.98),.83)
        for k in ['texture','normal_texture','orm_texture']:
            if k in c.MATERIALS[c.STONE]:c.MATERIALS[m][k]=c.MATERIALS[c.STONE][k]
        c.MATERIALS[m]['normal_scale']=.24
        mats.append(m)
    return mats

def tiled(c,name,geom,mats,y=.118,module=(1.2,.6)):
    surface(c,name+'_joint_bed',c.DARK,geom,y-.006)
    minx,minz,maxx,maxz=geom.bounds;w,d=module
    count=0
    for j,z in enumerate(np.arange(math.floor(minz/d)*d,maxz,d)):
        for i,x in enumerate(np.arange(math.floor(minx/w)*w,maxx,w)):
            cell=box(x+.003,z+.003,x+w-.003,z+d-.003)
            if not geom.intersects(cell):continue
            part=cell if geom.covers(cell) else geom.intersection(cell)
            surface(c,name,mats[((int(round(x/w))*73856093) ^ (int(round(z/d))*19349663) ^ ((int(round(x/w))>>2)*83492791))%len(mats)],part,y,3.6)
            count+=1
    return count

def build(c):
    global TERRAIN_CUT,GROUND_DOMAIN
    d=spec();mats=_stone_materials(c);stats={'stone_slabs':0,'seating_tiers':0,'walking_treads':0}
    lawns=[rect(c,b) for b in d['forecourt_lawns_original_px']]
    court=rect(c,d['forecourt_bounds_original_px'])
    entry=rect(c,d['entrance_axis_original_px'])
    pool=rect(c,d['reflecting_pool_original_px'])
    north=rect(c,[650,997,794,1023])
    GROUND_DOMAIN=unary_union([rect(c,[645,995,800,1250]),*lawns])
    # Remove obsolete flat planes, striped graphics and floating grass blocks.
    for key in list(c.BATCHES):
        if key[0] in ['LAND_plaza','LAND_plaza_inlay','LAND_sunken_garden']:
            del c.BATCHES[key]
    hard=court.difference(unary_union(lawns)).union(entry.difference(pool.buffer(.52)))
    stats['stone_slabs']+=tiled(c,'1ROAD_CAMPUS_forecourt_paving',hard,mats)
    stats['stone_slabs']+=tiled(c,'1ROAD_CAMPUS_north_water_landing',north,mats)
    for i,lawn in enumerate(lawns):
        # The entire lawn and curb can be restored after the virtual event.
        ly='campus' if CONVERSION.intersects(lawn) else 'shared'
        with layout(c,ly):
            surface(c,f'1GRASS_CAMPUS_forecourt_lawn_{i}',c.GRASS,lawn,.085,4.5)
            surface(c,f'LAND_CAMPUS_lawn_curb_{i}',c.WHITE,lawn.buffer(.13).difference(lawn),.12,2)
    cx,cz=world(c,d['circle_center_original_px']);radius=d['circle_radius_original_px']*.944*c.S
    disk=Point(cx,cz).buffer(radius,quad_segs=96)
    for i,(r,w) in enumerate([(radius,.18),(radius-.55,.09)]):
        ring=Point(cx,cz).buffer(r,quad_segs=96).difference(Point(cx,cz).buffer(r-w,quad_segs=96))
        surface(c,'LAND_CAMPUS_circular_stone_inlay',c.WHITE,ring.intersection(hard),.121,2)
    # Long slots at the forecourt edges, including visible metal webs.
    for edge in [650,794]:
        x,z=world(c,[edge,1111]);_,zz=world(c,[edge,1188])
        c.plane('LAND_CAMPUS_slot_drain',c.DARK,x,(z+zz)/2,.12,zz-z,.124)
        for t in np.arange(z,zz,.22):c.box('LAND_CAMPUS_drain_web',c.METAL,x,.126,float(t),.12,.012,.018)
    # Trace the river opening explicitly: the old axis plane covered this water.
    opening=polygon(c,d['water_opening_original_px'])
    cut=rect(c,[650,1019,795,1111])
    for key in list(c.BATCHES):
        if key[0]=='WATER_campus_loop':
            m=c.BATCHES.pop(key);water=unary_union(hydrology_v3._polygons(m))
            surface(c,'WATER_campus_loop',c.WATER,water.difference(cut).union(opening),-3.2,8)
    terrace_regions=[]
    # Broad seats are interrupted by a finer walkable stair, as in built photos.
    for bank in d['water_steps']:
        edges=bank['row_end_x_original_px'];ys=bank['row_edges_y_original_px']
        for i,right in enumerate(edges):
            region=rect(c,[662,min(ys[i],ys[i+1]),right,max(ys[i],ys[i+1])])
            terrace_regions.append(region)
            h=.12-(i+1)*d['seating_riser_m']
            walk=rect(c,[bank['stair_x_original_px'][0],min(ys[i],ys[i+1]),bank['stair_x_original_px'][1],max(ys[i],ys[i+1])])
            seat=region.difference(walk)
            surface(c,'1ROAD_CAMPUS_water_seating_tread',mats[(i+2)%5],seat,h,2.4)
            retaining_sides(c,'LAND_CAMPUS_water_seating_side',seat,h)
            # Built photographs show planted terraces beside shortened seat
            # rows. Their level follows the row instead of exposing a void.
            garden=rect(c,[right,min(ys[i],ys[i+1]),788,max(ys[i],ys[i+1])])
            terrace_regions.append(garden)
            surface(c,'1GRASS_CAMPUS_water_step_garden',c.GRASS,garden,h+.012,4.5)
            retaining_sides(c,'LAND_CAMPUS_water_step_garden_wall',garden,h)
            x0,z0=world(c,[662,ys[i]]);x1,_=world(c,[right,ys[i]])
            walk_x0=world(c,[bank['stair_x_original_px'][0],ys[i]])[0]
            walk_x1=world(c,[bank['stair_x_original_px'][1],ys[i]])[0]
            for a,b in [(x0,walk_x0),(walk_x1,x1)]:
                c.panel_between('LAND_CAMPUS_water_seating_riser',c.WHITE,(a,z0),(b,z0),d['seating_riser_m'],.045,y=h)
            # Water-facing lip and control joints distinguish dressed edges.
            for x in np.arange(x0,x1,1.2):
                c.panel_between('LAND_CAMPUS_seat_stone_joint',c.DARK,(float(x),region.bounds[1]),(float(x),region.bounds[3]),.004,.005,y=h+.002)
            for j in range(3):
                ya=ys[i]+(ys[i+1]-ys[i])*j/3;yb=ys[i]+(ys[i+1]-ys[i])*(j+1)/3
                area=rect(c,[bank['stair_x_original_px'][0],min(ya,yb),bank['stair_x_original_px'][1],max(ya,yb)])
                yy=.12-i*d['seating_riser_m']-(j+1)*d['seating_riser_m']/3
                surface(c,'1ROAD_CAMPUS_water_walking_stair',mats[3],area,yy,2)
                retaining_sides(c,'LAND_CAMPUS_water_walk_side',area,yy)
                xa,za=world(c,[bank['stair_x_original_px'][0],ya]);xb,_=world(c,[bank['stair_x_original_px'][1],ya])
                c.panel_between('LAND_CAMPUS_walk_stair_riser',c.WHITE,(xa,za),(xb,za),d['seating_riser_m']/3,.04,y=yy)
                stats['walking_treads']+=1
            stats['seating_tiers']+=1
        for sx in bank['stair_x_original_px']:
            for i in range(len(ys)-1):
                x,z=world(c,[sx,ys[i]]);xx,zz=world(c,[sx,ys[i+1]])
                y=.12-i*d['seating_riser_m']
                c.cylinder('LAND_CAMPUS_water_stair_handrail_posts',c.METAL,x,y,z,.026,.96,n=8)
                a=[x,y+.96,z];b=[xx,y-d['seating_riser_m']+.96,zz]
                # Narrow inclined rectangular handrail, no false horizontal slab.
                for sign in [-1,1]:
                    c.quad('LAND_CAMPUS_water_stair_handrail',c.METAL,[[a[0]+sign*.025,a[1]-.025,a[2]],[b[0]+sign*.025,b[1]-.025,b[2]],[b[0]+sign*.025,b[1]+.025,b[2]],[a[0]+sign*.025,a[1]+.025,a[2]]])
    terrace=unary_union(terrace_regions)
    TERRAIN_CUT=terrace.union(pool.buffer(.50))
    # Shallow entrance reflecting basin has its own level, separate from river.
    basin=c.material('water_entrance_reflecting_pool',(.035,.057,.048),.09,.1)
    c.MATERIALS[basin].update(normal_texture='textures/pbr/water_normal.png',normal_scale=.10)
    surface(c,'WATER_entrance_reflecting_pool',basin,pool,-.10,4)
    surface(c,'LAND_CAMPUS_pool_dark_bed',c.DARK,pool,-.48,2)
    surface(c,'LAND_CAMPUS_pool_stone_coping',mats[1],pool.buffer(.5).difference(pool),.12,2)
    for ring in [pool.exterior]:
        pts=list(ring.coords)
        for a,b in zip(pts,pts[1:]):c.panel_between('LAND_CAMPUS_pool_lining',c.DARK,a,b,.60,.06,y=-.48)
    # Side garden paths follow the curved plan; no invented random paths.
    paths=unary_union([LineString(c.spline([world(c,q) for q in coords],step=.7)).buffer(1.6,cap_style='flat') for coords in d['flank_paths_original_px']])
    # Paths meet each other and the axial plaza. Tile their union only once
    # and cut out the existing plaza, avoiding same-height corner overlaps.
    stats['stone_slabs']+=tiled(c,'1ROAD_CAMPUS_entrance_garden_path',paths.difference(hard),mats,module=(.8,.4))
    surface(c,'LAND_CAMPUS_path_border',c.WHITE,paths.buffer(.1).difference(paths).difference(hard),.12,2)
    # Plan trees have explicit coordinates and small flush tree surrounds.
    for p in d['entrance_trees_original_px']:
        x,z=world(c,p);ly='campus' if CONVERSION.distance(Point(x,z))<1.4 else 'shared'
        with layout(c,ly):
            c.tree(p[0]*.944,p[1]*.944,.68)
            outer=Point(x,z).buffer(.85,quad_segs=24);inner=Point(x,z).buffer(.52,quad_segs=24)
            surface(c,'LAND_CAMPUS_tree_grate',c.METAL,outer.difference(inner),.115,.4)
    c.GROUNDSCAPE_STATS={**stats,'source':'references/v5/groundscape_trace.json','campus_before_event':True}

def finish(c,meshes):
    rows=[{'name':m['name'],'triangles':len(m['indices'])//3} for m in meshes if m['layout']=='campus']
    out={'default':'campus','restore_on_return':True,'replacement_meshes':rows,'trees':TREE_RECORDS,
         'scope':'Virtual event conversion only. Campus generation precedes event geometry; removal records do not claim real tree relocation or measured tree inventory.'}
    (c.OUT/'conversion_manifest.json').write_text(json.dumps(out,ensure_ascii=False,indent=2))

def finalize_event_surfaces(c):
    """Boolean-union the temporary apron and trim its same-height road overlap.

    Coplanar entry strips previously fought with the pit rectangle in both
    rasterization and path tracing. Lawns taken out of the event get a real
    temporary paved cover, rather than leaving holes in the original paving.
    """
    pits=[];roads=[]
    for key in list(c.BATCHES):
        m=c.BATCHES[key]
        if key[2]=='circuit' and key[0].startswith('1PIT_RACE_'):
            pits.extend(hydrology_v3._polygons(m));del c.BATCHES[key]
        elif key[2]=='campus' and key[0].startswith('1GRASS_CAMPUS_forecourt_lawn_'):
            pits.extend(p.buffer(.14) for p in hydrology_v3._polygons(m))
        elif key[2]=='circuit' and key[0].startswith('1ROAD_RACE_'):
            for i in range(0,len(m['vertices']),4):
                v=m['vertices'][i:i+4]
                if all(abs(q[1]-.16)<1e-6 for q in v):
                    shape=Polygon([(q[0],q[2]) for q in v])
                    if shape.area>1e-7:roads.append(shape)
    apron=unary_union(pits).difference(unary_union(roads))
    with layout(c,'circuit'):
        surface(c,'1PIT_RACE_forecourt_unified',c.STONE,apron,.16,6)
