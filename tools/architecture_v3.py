"""Source-driven exterior corrections: HENN sections and UAD built photographs.

All dimensions and their confidence are recorded in references/v3/replica_spec.json.
This module changes actual exported geometry, rather than rendering substitutes.
"""
import json
import math
from pathlib import Path
import numpy as np
import refinement_v6

ROOT = Path(__file__).resolve().parents[1]


def spec():
    return json.loads((ROOT / 'references/v3/replica_spec.json').read_text())


def _sweep(c, name, mat, cx, cz, profile, angles, close_profile=False):
    """Revolve a radial/height profile; profile orientation controls its normals."""
    pairs=list(zip(profile,profile[1:]+profile[:1] if close_profile else profile[1:]))
    for a,b in zip(angles[:-1],angles[1:]):
        for (r0,y0),(r1,y1) in pairs:
            p=lambda r,y,t:[cx+r*math.cos(t),y,cz+r*math.sin(t)]
            c.quad(name,mat,[p(r0,y0,a),p(r1,y1,a),p(r1,y1,b),p(r0,y0,b)],
                   [[a*r0/3,y0/3],[a*r1/3,y1/3],[b*r1/3,y1/3],[b*r0/3,y0/3]])


def _beam(c,name,mat,a,b,width=.10,depth=None):
    """Small sloping mullion, with an actual 3D section."""
    a=np.asarray(a,float);b=np.asarray(b,float);v=b-a;v/=np.linalg.norm(v)
    u=np.cross(v,[0,1,0])
    if np.linalg.norm(u)<1e-5:u=np.array([1.,0,0])
    u/=np.linalg.norm(u);w=np.cross(v,u);u*=width/2;w*=(depth or width)/2
    q=[(a-u-w).tolist(),(a+u-w).tolist(),(a+u+w).tolist(),(a-u+w).tolist(),
       (b-u-w).tolist(),(b+u-w).tolist(),(b+u+w).tolist(),(b-u+w).tolist()]
    for ids in [[0,1,5,4],[1,2,6,5],[2,3,7,6],[3,0,4,7],[3,2,1,0],[4,5,6,7]]:
        c.quad(name,mat,[q[i] for i in ids])


def build_ring(c):
    d=spec()['academic_ring'];cx,cz=c.xy(*d['center_display_pixels'])
    ri,ro=np.array(d['radii_display_pixels'])*c.S
    angles=np.linspace(*np.radians(d['angle_degrees']),457)
    white=c.material('UHPC_ring_folded_cladding',(.82,.835,.81),.46)
    soffit=c.material('ring_soffit_aluminium',(.56,.60,.59),.48,.22)
    floor=c.material('ring_interior_limestone',(.65,.64,.59),.58)
    glass=c.material('ring_coated_glass',(.24,.31,.31),.12,.48)
    # The inner elevation steps away from the garden, as shown by HENN's
    # section; v0.2 incorrectly represented this as a vertical glass cylinder.
    levels=d['floor_levels_m'];retreat=d['inner_glass_retreat_m']
    for i in range(len(levels)-1):
        y0,y1=levels[i],levels[i+1];r0,r1=ri+retreat[i],ri+retreat[i+1]
        _sweep(c,'1WALL_academic_ring',glass,cx,cz,[(r1,y1),(r0,y0)],angles)
        _sweep(c,'1WALL_academic_ring_outer',glass,cx,cz,[(ro,y0),(ro,y1)],angles)
        for a in angles[::3]:
            p=lambda r,y:[cx+r*math.cos(a),y,cz+r*math.sin(a)]
            _beam(c,'CAMPUS_academic_ring_mullions',c.METAL,p(r0,y0),p(r1,y1),.065,.14)
            _beam(c,'CAMPUS_academic_ring_mullions',c.METAL,p(ro,y0),p(ro,y1),.065,.14)
        # Tapered UHPC sunshades, with real top/bottom surfaces and drip edges.
        if i:
            _sweep(c,'CAMPUS_academic_ring_folded_shades',white,cx,cz,
                   [(r0,y0+.35),(r0-3.8,y0-.72),(r0,y0-.55)],angles,True)
            _sweep(c,'CAMPUS_academic_ring_outer_shades',white,cx,cz,
                   [(ro,y0+.32),(ro+2.65,y0-.76),(ro,y0-.56)],angles,True)
    roof_y=d['roof_crown_m'];rroof=ri+retreat[-1]
    _sweep(c,'CAMPUS_academic_ring_crown',white,cx,cz,
           [(rroof,roof_y),(rroof-4.8,22.12),(rroof-4.2,22.12),(rroof+.15,roof_y-.32)],angles,True)
    _sweep(c,'CAMPUS_academic_ring_crown_outer',white,cx,cz,
           [(ro,roof_y),(ro+2.7,roof_y-1.55),(ro,roof_y-1.55)],angles,True)
    _sweep(c,'CAMPUS_academic_ring_roof',c.ROOF,cx,cz,[(ro,roof_y-.08),(rroof,roof_y-.08)],angles)
    _sweep(c,'CAMPUS_academic_ring_ground_floor',floor,cx,cz,[(ro,.24),(ri+.72,.24)],angles)
    for y,r in zip(levels[1:-1],retreat[1:-1]):
        # Open atrium: only the narrow gallery floor is built above ground.
        _sweep(c,'CAMPUS_academic_ring_gallery_floors',floor,cx,cz,[(ri+r+6.7,y),(ri+r+.45,y)],angles)
        _sweep(c,'CAMPUS_academic_ring_gallery_soffits',soffit,cx,cz,[(ri+r+.45,y-.32),(ri+r+6.7,y-.32)],angles)
        _sweep(c,'CAMPUS_academic_ring_gallery_fascia',white,cx,cz,[(ri+r+6.7,y-.32),(ri+r+6.7,y+.8)],angles)
    # Section-shaped glass ends preserve the open atrium volume behind them.
    for a in [angles[0],angles[-1]]:
        p=lambda r,y:[cx+r*math.cos(a),y,cz+r*math.sin(a)]
        for i in range(len(levels)-1):
            vs=[p(ri+retreat[i],levels[i]),p(ro,levels[i]),p(ro,levels[i+1]),p(ri+retreat[i+1],levels[i+1])]
            if a==angles[0]:vs.reverse()
            c.quad('1WALL_academic_ring_end_glass',glass,vs)
    c.label('学术环',681,812,27,'academic')


def _drop_outline(length,width,n=32):
    # Rounded nose and tapered trailing edge. The plan is a water-drop section,
    # not an ellipse or a rectangular slab.
    points=[]
    for a in np.linspace(0,math.tau,n,endpoint=False):
        points.append([length*.5*math.cos(a),width*.5*math.sin(a)*(1-.48*math.cos(a))])
    return np.asarray(points)


def build_auditorium(c):
    d=spec()['auditorium'];x,z=c.xy(*d['center_display_pixels']);n=240
    angles=np.linspace(0,math.tau,n+1)
    white=c.material('auditorium_enamel_steel',(.86,.85,.81),.24,.12)
    timber=c.material('auditorium_warm_timber_soffit',(.43,.27,.125),.60)
    seam=c.material('auditorium_panel_joint',(.34,.35,.33),.52)
    glass=c.material('auditorium_lobby_glass',(.24,.29,.27),.105,.35)
    r=d['column_center_radius_m'];h=d['colonnade_height_m'];base=.20
    # Recessed glazing leaves a walkable, visible colonnade around the hall.
    gr=r-d['glazing_setback_m']
    c.cylinder('1WALL_auditorium',glass,x,base,z,gr,h,n=n)
    c.cylinder('CAMPUS_auditorium_plinth',c.STONE,x,.05,z,d['plinth_radius_m'],.13,n=n)
    _sweep(c,'CAMPUS_auditorium_fascia',white,x,z,[(r+1.05,base+h),(r+1.05,base+h+.75)],angles)
    _sweep(c,'CAMPUS_auditorium_soffit',timber,x,z,[(gr,base+h-.06),(r+.94,base+h-.06)],angles)
    _sweep(c,'CAMPUS_auditorium_low_roof',white,x,z,[(r+1.05,base+h+.75),(0,base+h+1.0)],angles)
    dx,dz=d['upper_drum_offset_m'];ur=d['upper_drum_radius_m'];top=d['total_height_m']
    c.cylinder('CAMPUS_auditorium_upper_drum',white,x+dx,base+h+.78,z+dz,ur,top-base-h-.78,n=192)
    for a in np.linspace(0,math.tau,240,endpoint=False):
        xx,zz=x+dx+(ur+.02)*math.cos(a),z+dz+(ur+.02)*math.sin(a)
        c.box('CAMPUS_auditorium_drum_seams',seam,xx,(top+base+h+.78)/2,zz,.018,top-base-h-.78,.026,a)
    for j in range(d['column_count']):
        a=math.tau*j/d['column_count'];theta=a+math.radians(d['column_rotation_degrees'])
        u=np.array([math.cos(theta),math.sin(theta)]);v=np.array([-u[1],u[0]])
        center=np.array([x+r*math.cos(a),z+r*math.sin(a)])
        outline=_drop_outline(d['column_length_m'],d['column_width_m'])
        loop=[center+u*p[0]+v*p[1] for p in outline]
        for k,(p,q) in enumerate(zip(loop,loop[1:]+loop[:1])):
            c.quad('1WALL_auditorium_drop_columns',white,[[p[0],base,p[1]],[p[0],base+h,p[1]],[q[0],base+h,q[1]],[q[0],base,q[1]]])
            for lev in [3.3,6.4,9.5]:
                c.quad('CAMPUS_auditorium_column_panel_joints',seam,
                       [[p[0],lev,p[1]],[p[0],lev+.014,p[1]],[q[0],lev+.014,q[1]],[q[0],lev,q[1]]])
        # Frames at both edges of each two-part curtain wall bay.
        for shift in [0,.5]:
            b=a+shift*math.tau/d['column_count'];xx=x+(gr+.025)*math.cos(b);zz=z+(gr+.025)*math.sin(b)
            c.box('CAMPUS_auditorium_curtain_frames',c.METAL,xx,base+h/2,zz,.065,h,.11,b)
    for y in [base+3.4,base+7.6]:
        _sweep(c,'CAMPUS_auditorium_curtain_transoms',c.METAL,x,z,[(gr+.04,y),(gr+.04,y+.065)],angles)
    c.label('中央会堂',*d['center_display_pixels'],top+3,'landmark')


def build_research_bar(c,row):
    px,py,pw,pd=row['builder_coords'];x,z=c.xy(px,py);w,d=pw*c.S,pd*c.S
    name=row['name'];prefix='CAMPUS_'+name
    # 7.2m + three 5.2m floors; roof slab datum includes the 0.3m entrance rise.
    old=row['height_m'];h=23.1 if old>=22 else (17.9 if old>=17 else old)
    c.ENVELOPES.append((x,z,w+4,d+4))
    c.box('1WALL_'+name,c.CONCRETE,x,h/2,z,w,h,d,tile=8)
    long=max(w,d);short=min(w,d);rot=0 if w>=d else math.pi/2
    cs,sn=math.cos(rot),math.sin(rot)
    def world(u,y,v):return [x+u*cs-v*sn,y,z+u*sn+v*cs]
    def block(tag,mat,u,y,v,ww,hh,dd):
        q=world(u,y,v);c.box(prefix+'_'+tag,mat,*q,ww,hh,dd,rot,tile=3)
    marks=[.3]+[y for y in [7.5,12.7,17.9,23.1] if y<=h+.01]
    if marks[-1]<h:marks.append(h)
    accent={'green':(.47,.58,.18),'blue':(.34,.56,.63),'red':(.58,.25,.17),'neutral':(.53,.55,.51)}[row['accent']]
    colored=c.material(name+'_aluminium_accent',accent,.43,.22)
    for side in [-1,1]:
        v=side*(short/2+.04)
        p=[world(-long/2+.6,.45,v),world(long/2-.6,.45,v),world(long/2-.6,h-.25,v),world(-long/2+.6,h-.25,v)]
        if side<0:p.reverse()
        c.quad(prefix+'_curtain_wall',c.FACADE[row['accent']],p,[[0,1],[long/21.6,1],[long/21.6,0],[0,0]])
        for u in np.arange(-long/2+1.35,long/2,1.35):
            block('fine_mullions',c.METAL,u,h/2,side*(short/2+.13),.065,h-.25,.12)
        for y in marks[1:]:
            block('floor_slab_edges',c.WHITE,0,y-.16,side*(short/2+.33),long,.36,.72)
            if y<h-.4:
                block('colored_spandrel',colored,0,y+.52,side*(short/2+.20),long-.4,.64,.17)
                block('sunshade',c.WHITE,0,y+1.0,side*(short/2+.54),long,.09,.98)
        # Major column-grid joints, not the former arbitrary 6m white grid.
        for u in np.arange(-long/2+10.8,long/2-.1,10.8):
            block('primary_grid',c.WHITE,u,h/2,side*(short/2+.30),.16,h,.52)
    # UAD built views show massive white end cheeks, not windows on every face.
    for u in [-long/2,long/2]:
        block('UHPC_end_cheeks',c.WHITE,u,h/2,0,.30,h,short+.55)
    refinement_v6.ribbed_end(c,name,world,long,short,h)
    c.plane(prefix+'_roof',c.ROOF,x,z,w-.55,d-.55,h+.01,tile=2)
    # Recessed plant screen follows the visible roof perimeter; no grid floats
    # over the whole roof. Equipment stays below the louvred enclosure.
    if h>17:
        for side in [-1,1]:
            for y in np.arange(h+.5,h+2.65,.25):block('roof_louvres',c.METAL,0,y,side*(short/2-1.4),max(1,long-4),.11,.10)
        for u in np.arange(-long/2+5,long/2-3,10.8):block('roof_plant',c.HVAC,u,h+.85,0,3.2,1.6,3.0)


def build_exchange(c):
    d=spec()['exchange_center'];points=np.array([c.xy(px*.944,py*.944) for px,py in d['tower_outline_source_pixels']])
    center=points.mean(axis=0);outline=c.spline(points.tolist(),True,step=.8)
    c.ENVELOPES.append((center[0],center[1],np.ptp(points[:,0])+4,np.ptp(points[:,1])+4))
    # The two-storey podium follows the notched HENN outline, with the tower
    # rising from ground level in its recess instead of sitting on a 22m box.
    poly=[c.xy(px*.944,py*.944) for px,py in d['podium_outline_source_pixels']]
    from core_landscape import _triangles
    for tri in _triangles(poly):
        vs=[[p[0],d['podium_height_m'],p[1]] for p in tri][::-1]
        c.quad('CAMPUS_conference_podium_roof',c.WHITE,vs+[vs[-1]])
    for a,b in zip(poly,poly[1:]+poly[:1]):
        c.panel_between('1WALL_conference_podium',c.GLASS,a,b,d['podium_height_m'],.25)
        for y in [0.25,4.4,8.8]:c.panel_between('CAMPUS_conference_podium_bands',c.WHITE,a,b,.55,.8,y=y)
    h=d['roof_height_m'];n=len(outline);base=.15
    glass=c.material('exchange_tower_coated_glass',(.30,.36,.35),.13,.46)
    for i,(a,b) in enumerate(zip(outline,outline[1:]+outline[:1])):
        c.quad('1WALL_conference_elliptical_tower',glass,[[a[0],base,a[1]],[a[0],h-.7,a[1]],[b[0],h-.7,b[1]],[b[0],base,b[1]]])
        if i%2==0:_beam(c,'CAMPUS_conference_fine_mullions',c.METAL,[a[0],base,a[1]],[a[0],h-.7,a[1]],.055,.10)
    for j in range(1,18):
        y=base+j*(h-.9)/17
        for i,(a,b) in enumerate(zip(outline,outline[1:]+outline[:1])):
            # Continuous white slab fascias; plan orientation comes from trace.
            aa=np.array(a);bb=np.array(b);aa=center+(aa-center)*1.013;bb=center+(bb-center)*1.013
            c.panel_between('CAMPUS_conference_floor_fascias',c.WHITE,aa,bb,.32,.18,y=y)
    for tri in _triangles(outline):
        vs=[[p[0],h,p[1]] for p in tri][::-1];c.quad('CAMPUS_conference_roof',c.WHITE,vs+[vs[-1]])
    c.label('学术交流中心',*d['label_display_pixels'],h+3,'landmark')


def build_south_gate(c):
    d=spec()['south_gate'];x,z=c.xy(*d['center_display_pixels']);w,h,depth=d['outer_dimensions_m'];inner_w,inner_h=d['opening_m']
    # Built photograph 32 shows mitred/folded soffits, a low stone name wall and
    # an elliptical lawn opening. These are distinct from the race start portal.
    outer=[[-w/2,0],[w/2,0],[w/2,h],[-w/2,h]]
    inner=[[-inner_w/2,0],[inner_w/2,0],[inner_w/2,inner_h],[-inner_w/2,inner_h]]
    for sign in [-1,1]:
        for i,j in [(1,2),(2,3),(3,0)]:
            vs=[[x+outer[i][0],outer[i][1],z+sign*depth/2],
                [x+outer[j][0],outer[j][1],z+sign*depth/2],
                [x+inner[j][0],inner[j][1],z+sign*(depth/2-.9)],
                [x+inner[i][0],inner[i][1],z+sign*(depth/2-.9)]]
            if sign<0:vs.reverse()
            c.quad('1WALL_south_gate_mitred_stone',c.WHITE,vs)
    for i,j in [(1,2),(2,3),(3,0)]:
        for contour in [inner,outer]:
            vs=[[x+contour[i][0],contour[i][1],z-depth/2],[x+contour[j][0],contour[j][1],z-depth/2],[x+contour[j][0],contour[j][1],z+depth/2],[x+contour[i][0],contour[i][1],z+depth/2]]
            if contour is inner:vs.reverse()
            c.quad('1WALL_south_gate_returns',c.WHITE,vs)
    c.box('CAMPUS_south_gate_name_stone',c.CONCRETE,x,.95,z+depth+2.0,21,1.9,.7,tile=4)
