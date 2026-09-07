"""Plan-registered campus interior driving route and reversible race furniture.

Coordinates below refer to HENN's plan at 1888 x 1334 display pixels. They
follow external circulation corridors, with no route inside the academic garden.
Bridge relief is explicitly a virtual event option; no surveyed elevations exist.
"""
from __future__ import annotations
import json
import math
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
WIDTH = 8.0
BASE_Y = .16
# Run anti-clockwise around the academic/athletics precinct, wholly inside campus.
CONTROL_PIXELS = [
    # v4 reconstructed administration steps project into the former corridor.
    # Move the temporary road east within the forecourt, clear of the stair toe.
    (681,1129),(637,1129),(619,1127),(613,1117),(612,1070),(612,1027),
    (610,979),(609,944),(609,905),(607,883),(599,875),(566,881),
    (550,879),(490,874),(467,870),(445,849),(443,827),(443,768),
    (436,749),(423,740),(407,739),(397,730),(394,687),(394,669),
    (398,655),(410,648),(416,635),(416,607),(416,563),(416,537),(425,519),
    (443,511),(483,511),(520,511),(538,513),(553,520),(574,520),(595,514.2),(615,514.2),(637,514.2),(658,514.2),
    (694,513),(705,516),(714,518.2),(725,519.02),(737,522.8),(747,526.3),(760,527),(800,522),(834,522),(850,504),(858,484),
    (875,475),(925,474),(978,475),(1030,476),(1074,477),(1090,487),
    (1095,524),(1097,562),(1098,603),(1097,638),(1089,654),(1078,671),
    (1078,708),(1082,754),(1085,800),(1087,847),(1090,894),(1090,951),
    (1083,977),(1065,988),(1037,991),(1000,978),(960,964),(925,958),
    (859,959),(840,966),(831,984),(823,1017),(830,1052),(833,1080),
    (834,1106),(829,1120),(812,1128),(770,1129),(729,1129),
]
RELIEF = [
    {"name":"South canal approach", "pixel":[610,980], "height_m":1.7, "half_length_m":78},
    {"name":"North-east water crossing", "pixel":[972,475], "height_m":1.8, "half_length_m":83},
    {"name":"South-east garden bridge", "pixel":[830,990], "height_m":1.5, "half_length_m":72},
]
SECTORS = [
    {"name":"South gate and administration forecourt","pixel":[681,1129]},
    {"name":"Academic west service courts","pixel":[416,607]},
    {"name":"Library terrace / landmark tower vista","pixel":[655,515]},
    {"name":"North-east bridge and residential colleges","pixel":[1030,476]},
    {"name":"Gymnasium / athletics waterside","pixel":[1085,800]},
    {"name":"South-east bridge / entrance return","pixel":[831,984]},
]

def _sides(points, closed=True):
    p = np.asarray(points, dtype=float)
    if closed:
        d=np.roll(p,-1,axis=0)-np.roll(p,1,axis=0)
    else:
        d=np.vstack((p[1]-p[0],p[2:]-p[:-2],p[-1]-p[-2]))
    h=np.linalg.norm(d[:,[0,2]],axis=1)
    return np.column_stack((d[:,2]/h,np.zeros(len(p)),-d[:,0]/h))

def road_ribbon(c,name,material,points,width,closed=False,layout='shared',offset=0,tile=6,cross=4):
    """XYZ ribbon with shared edge vertices and consistent upward winding."""
    p=np.asarray(points,float);sides=_sides(p,closed);p=p+sides*offset
    cumulative=0
    for i in range(len(p) if closed else len(p)-1):
        j=(i+1)%len(p);length=float(np.linalg.norm(p[j]-p[i]))
        for strip in range(cross):
            a=-width/2+width*strip/cross;b=-width/2+width*(strip+1)/cross
            verts=[p[i]+sides[i]*a,p[j]+sides[j]*a,p[j]+sides[j]*b,p[i]+sides[i]*b]
            c.quad(name,material,[v.tolist() for v in verts],
                   [[a/tile,cumulative/tile],[a/tile,(cumulative+length)/tile],
                    [b/tile,(cumulative+length)/tile],[b/tile,cumulative/tile]],layout=layout)
        cumulative+=length

def make_route(c, relief=True):
    xz=np.asarray(c.path_pixels(CONTROL_PIXELS,True))
    distances=np.r_[0,np.cumsum(np.linalg.norm(np.roll(xz,-1,axis=0)-xz,axis=1))]
    length=float(distances[-1]);heights=np.full(len(xz),BASE_Y)
    features=[]
    for feature in RELIEF:
        index=int(np.argmin(np.linalg.norm(xz-c.xy(*feature['pixel']),axis=1)))
        center=distances[index]
        delta=np.abs(distances[:-1]-center);delta=np.minimum(delta,length-delta)
        if relief:
            heights+=np.where(delta<feature['half_length_m'],feature['height_m']*.5*
                             (1+np.cos(np.pi*np.minimum(delta,feature['half_length_m'])/feature['half_length_m'])),0)
        features.append({**feature,'distance_m':round(float(center),3),'source':'virtual removable race bridge profile; not measured campus elevation'})
    route=np.column_stack((xz[:,0],heights,xz[:,1]))
    return route,features

def _route_distance(points, pixel, c):
    xz=np.asarray(points)[:,[0,2]];i=int(np.argmin(np.linalg.norm(xz-c.xy(*pixel),axis=1)))
    return float(np.linalg.norm(np.diff(np.asarray(points)[:i+1],axis=0),axis=1).sum())

def _furniture(c,route,width,pit_routes):
    sides=_sides(route);count=len(route)
    # Small removable barriers reveal views of the water and buildings. Gaps at
    # existing intersections and pit entries are deliberately retained.
    for i in range(0,count-3,3):
        segment=route[i:i+4]
        mid=segment[len(segment)//2]
        pixel=np.array([mid[0]/c.S+700,mid[2]/c.S+670])
        if 625<pixel[0]<739 and pixel[1]>1105:continue
        if 510<pixel[0]<860 and 500<pixel[1]<545:continue  # protect traced garden edges
        direction=route[(i+2)%count]-route[(i-2)%count]
        direction/=np.linalg.norm(direction)
        ahead=route[(i+6)%count]-route[(i+2)%count]
        ahead/=np.linalg.norm(ahead)
        curved=np.linalg.norm(direction[[0,2]]-ahead[[0,2]])>.11
        elevated=mid[1]>.75
        if not curved and not elevated and i%18:continue
        for sign in (-1,1):
            edge=segment+_sides(segment,False)*(width/2+.75)*sign
            # Continuous sampled panels sit on the actual sloped road elevation.
            for a,b in zip(edge[:-1],edge[1:]):
                delta=b-a;theta=math.atan2(delta[2],delta[0]);length=np.linalg.norm(delta[[0,2]])
                y=min(a[1],b[1]);h=.75+abs(b[1]-a[1])
                c.box('1WALL_RACE_low_barrier',c.CONCRETE,float((a[0]+b[0])/2),float(y+h/2),
                      float((a[2]+b[2])/2),float(length+.025),float(h),.35,theta,layout='circuit')
                c.box('RACE_barrier_reflector',c.RED if sign<0 else c.WHITE,
                      float((a[0]+b[0])/2),float(y+h+.03),float((a[2]+b[2])/2),.6,.045,.42,theta,layout='circuit')
        if curved and not elevated:
            edge=segment.copy();edge[:,1]+=.025
            sign=1 if np.cross(direction,ahead)[1]>0 else -1
            road_ribbon(c,'1KERB_RACE_apex',c.RED if i%2 else c.WHITE,edge,.45,layout='circuit',offset=sign*(width/2+.15),cross=1)
    # Compact start/finish portal, without a fictitious permanent grandstand.
    p=route[0];side=sides[0];forward=route[1]-route[0];yaw=math.atan2(forward[2],forward[0])
    for sign in (-1,1):
        q=p+side*(width/2+1.5)*sign
        c.box('RACE_start_portal',c.METAL,float(q[0]),float(p[1]+3.3),float(q[2]),.24,6.6,.24,layout='circuit')
    c.box('RACE_start_portal',c.RACE_GREEN,float(p[0]),float(p[1]+6.25),float(p[2]),.7,.9,width+3.4,yaw,layout='circuit')
    for row in (-.4,.4):
        for j in range(10):
            q=p+side*(j-4.5)*.8+(forward/np.linalg.norm(forward))*row
            c.box('RACE_finish_checks',c.WHITE if (j+int(row>.1))%2 else c.DARK,
                  float(q[0]),float(p[1]+.013),float(q[2]),.8,.015,.8,yaw,layout='circuit')

def build_interior_route(c):
    """Build shared circulation and circuit-only overlay; return scene metadata."""
    route,features=make_route(c,relief=bool(getattr(c,'RACE_RELIEF',True)))
    flat=route.copy();flat[:,1]=BASE_Y-.018
    # The continuous 8m drive links are virtual too: keep them out of the
    # shared reference campus. Each game layout owns its own road overlay.
    road_ribbon(c,'1ROAD_campus_interior',c.ASPHALT,flat,WIDTH,True,layout='freeroam',cross=4)
    # The library terrace and south entrance are stone-paved civic surfaces.
    for i in range(len(flat)-1):
        a,b=flat[i:i+2];px=a[0]/c.S+700;py=a[2]/c.S+670
        if (510<px<850 and 499<py<525) or (600<px<833 and py>1120):
            overlay=np.array([a,b]);overlay[:,1]+=.003
            road_ribbon(c,'1ROAD_campus_paved_courts',c.STONE,overlay,WIDTH,layout='freeroam',cross=4)
    road_ribbon(c,'1ROAD_RACE_interior',c.ASPHALT,route,WIDTH,True,layout='circuit',cross=4)
    c.EXCLUSIONS.append((flat[:,[0,2]].copy(),WIDTH/2+1.25))
    # Thin stone retaining edges under raised circuit sections. These are fully
    # removed in Campus Drive; no claim is made about real campus slope values.
    sides=_sides(route)
    for i in range(len(route)):
        j=(i+1)%len(route)
        if max(route[i,1],route[j,1])-BASE_Y<.03:continue
        for sign in (-1,1):
            a=route[i]+sides[i]*WIDTH/2*sign;b=route[j]+sides[j]*WIDTH/2*sign
            lowa=a.copy();lowb=b.copy();lowa[1]=lowb[1]=BASE_Y-.02
            verts=[lowa,a,b,lowb]
            if sign>0:verts=verts[::-1]
            c.quad('RACE_bridge_skirt',c.CONCRETE,[v.tolist() for v in verts],layout='circuit')
    # Twelve compact event bays on the existing administration hardscape.
    pit_center=(*c.xy(681,1090),)
    px,pz=pit_center;pit_y=BASE_Y
    c.plane('1PIT_RACE_forecourt',c.STONE,px,pz,62,24,pit_y,layout='circuit',tile=6)
    c.EXCLUSIONS.append((np.array([[px-31,pz],[px+31,pz]]),14))
    pit_nodes=[]
    for row in range(2):
        for col in range(6):
            x=px+(col-2.5)*9.2;z=pz+(row-.5)*12
            pit_nodes.append({'position':[x,pit_y+.22,z],'yaw':math.pi/2})
            c.plane('RACE_pit_bay_marking',c.WHITE,x,z+3.1,6.0,.10,pit_y+.012,layout='circuit')
    # One entry and one exit run along the central hardscape, then fan out
    # across the apron. All junctions use matching heights and physical strips.
    pit_connections=[]
    for coords in [[(654,1129),(646,1119),(642,1104),(648,1090)],
                   [(712,1090),(720,1100),(721,1116),(715,1129)]]:
        xz=np.array(c.path_pixels(coords));p=np.column_stack((xz[:,0],np.full(len(xz),pit_y),xz[:,1]))
        road_ribbon(c,'1PIT_RACE_forecourt_access',c.STONE,p,7.2,layout='circuit',cross=3)
        c.EXCLUSIONS.append((xz.copy(),5.2));pit_connections.append(p.tolist())
    _furniture(c,route,WIDTH,pit_connections)
    # Audit records remain explicit about evidence and event modifications.
    d=ROOT/'references/v2/route';d.mkdir(parents=True,exist_ok=True)
    description={'coordinate_frame':'HENN masterplan displayed at 1888x1334; same registration as model',
        'width_m':WIDTH,'control_pixels':[list(p) for p in CONTROL_PIXELS],
        'route_points_xyz':route.tolist(),'relief':features,'relief_enabled':bool(getattr(c,'RACE_RELIEF',True)),
        'sequences':SECTORS,'evidence':['HENN masterplan / architectural ground-floor plan','OSM campus service-road overlay, registered to HENN plan'],
        'fidelity':'Plan-aligned event route using circulation and existing hardscape. Widening, race surfaces, barriers and shallow bridge relief are virtual proposals; not as-built measurements.',
        'academic_garden':'No driving route within the inner academic-ring garden; its paths and tree planting remain independent from race layout.',
        'pit':'12 compact positions in 2 rows on the central administration forecourt; temporary race layout only.'}
    (d/'interior_route_design.json').write_text(json.dumps(description,ensure_ascii=False,indent=2))
    result={'route':route.tolist(),'freeroam_route':flat.tolist(),'width':WIDTH,'track_width':WIDTH,
            'track_length_m':round(float(np.linalg.norm(np.roll(route,-1,axis=0)-route,axis=1).sum()),2),
            'pit_position':[px,pit_y,pz],'pit_heading':[1,0,0],'pit_nodes':pit_nodes,'pit_count':len(pit_nodes),
            'pit_connections':pit_connections,'relief_features':features,
            'race_relief_enabled':bool(getattr(c,'RACE_RELIEF',True)),
            'timing_distances_m':[0,_route_distance(route,(615,511),c),_route_distance(route,(1085,800),c)],
            'clockwise':True,'route_design':'campus_interior_v2'}
    return result
