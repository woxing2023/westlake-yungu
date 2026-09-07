"""Built-photo facade reconstruction for the south public precinct.

Geometry is shared by GLB, Blender, FBX and AC. Photo interpretation and
documented dimensions are kept separate in references/v4/detail_spec.json.
"""
import json
import math
from pathlib import Path

import numpy as np

from architecture_v3 import _beam, _sweep

ROOT = Path(__file__).resolve().parents[1]


def spec():
    return json.loads((ROOT / 'references/v4/detail_spec.json').read_text())


def _material(c, name, color, roughness=.5, metallic=0):
    old = next((i for i, m in enumerate(c.MATERIALS) if m['name'] == name), None)
    if old is not None:return old
    index=c.material(name, color, roughness, metallic)
    if 'granite' in name:
        c.MATERIALS[index].update(normal_texture='textures/pbr/concrete_layers_02_normal.png',normal_scale=.10)
    return index


def _face_frame(cx, cz, side, w, d):
    # u runs left-to-right as seen from outside; v is outward from the facade.
    normal = {'east': (1, 0), 'west': (-1, 0), 'south': (0, 1), 'north': (0, -1)}[side]
    nx, nz = normal; ux, uz = nz, -nx
    half = w / 2 if nx else d / 2
    def p(u, y, v=0):
        return [cx + nx*(half+v) + ux*u, y, cz + nz*(half+v) + uz*u]
    return p, (d if nx else w), math.atan2(uz, ux)


def _rail(c, prefix, a, b, base, glass=True):
    mat = _material(c, 'public_balustrade_glass', (.48, .58, .57), .13, .08)
    c.MATERIALS[mat].update(color=[.48,.58,.57,.22],alpha_mode='BLEND',double_sided=True)
    a=np.array(a);b=np.array(b);length=np.linalg.norm(b-a)
    if glass:
        c.panel_between(prefix+'_glass',mat,a,b,.88,.018,y=base+.14)
    for t in np.linspace(0,1,max(2,int(length/1.6)+1)):
        x,z=a+(b-a)*t
        c.box(prefix+'_posts',c.METAL,x,base+.55,z,.045,1.1,.045)
    c.panel_between(prefix+'_handrail',c.METAL,a,b,.045,.065,y=base+1.08)


def _glass_box(c, prefix, cx, cz, w, d, bottom, top, orange=False):
    glass=_material(c,'public_recessed_curtain_glass',(.19,.25,.255),.115,.28)
    orange_mat=_material(c,'public_ochre_enamel',(.68,.205,.043),.46,.12)
    for side in ['north','east','south','west']:
        p,span,angle=_face_frame(cx,cz,side,w,d)
        c.quad('1WALL_'+prefix+'_curtain',glass,[p(-span/2,bottom),p(span/2,bottom),p(span/2,top),p(-span/2,top)])
        for u in np.arange(-span/2+.75,span/2,.95):
            _beam(c,'CAMPUS_'+prefix+'_mullions',c.DARK,p(u,bottom,.025),p(u,top,.025),.055,.10)
        for y in np.arange(bottom+2.15,top-.05,2.15):
            _beam(c,'CAMPUS_'+prefix+'_transoms',c.DARK,p(-span/2,y,.02),p(span/2,y,.02),.052,.07)
        if orange:
            for y in [bottom+3.6,bottom+7.7,bottom+11.8]:
                c.box('CAMPUS_'+prefix+'_orange_floor_bands',orange_mat,*p(0,y,.07),span,1.15,.18,angle)


def build_public_pair(c):
    data=spec()['public_pair'];scale=spec()['public_pair']['source_to_display_scale']
    stone=_material(c,'public_white_granite',(.82,.825,.795),.43)
    orange=_material(c,'public_ochre_enamel',(.68,.205,.043),.46,.12)
    joint=_material(c,'public_granite_recessed_joints',(.36,.37,.34),.8)
    dark=_material(c,'public_roof_dark_titanium',(.23,.26,.27),.35,.58)
    roof_glass=_material(c,'public_dome_glass',(.22,.32,.34),.14,.30)
    for item in data['buildings']:
        x0,z0,x1,z1=item['source_rect_px']
        cx,cz=c.xy((x0+x1)*scale/2,(z0+z1)*scale/2)
        w=(x1-x0)*scale*c.S;d=(z1-z0)*scale*c.S
        prefix=item['id'];base=data['platform_m'];top=data['facade_top_m']
        c.ENVELOPES.append((cx,cz,w+4,d+4))
        c.box('1WALL_'+prefix+'_plinth',c.CONCRETE,cx,base/2,cz,w,base,d)
        c.plane('CAMPUS_'+prefix+'_terrace_paving',c.STONE,cx,cz,w,d,base+.005,2.4)
        setback=data['glass_setback_m'];inner_w=w-2*setback;inner_d=d-2*setback
        if item['interior']=='recessed_glass':
            _glass_box(c,prefix,cx,cz,inner_w,inner_d,base,top-.25)
        else:
            # The student centre has an open central exterior stair and orange
            # terraces, rather than a duplicate of the administration curtain wall.
            gap=7.6;wing=(inner_d-gap)/2
            for sign in [-1,1]:
                _glass_box(c,prefix+('_north' if sign<0 else '_south'),cx,cz+sign*(gap/2+wing/2),inner_w,wing,base,top-.25,True)
            for level in [base+4.1,base+8.2,base+12.3]:
                c.box('CAMPUS_'+prefix+'_rear_links',orange,cx+inner_w*.30,level,cz,inner_w*.35,.55,gap)
            p,span,angle=_face_frame(cx,cz,item['entrance_side'],inner_w,inner_d)
            for i in range(25):
                q=p(0,base+(i+1)*4.1/25-.065,-i*.32)
                c.box('1WALL_'+prefix+'_exterior_stair',stone,*q,5.8,.13,.36,angle)
            for ss in [-1,1]:
                _beam(c,'CAMPUS_'+prefix+'_stair_handrail',c.METAL,p(ss*2.8,base+1,-.1),p(ss*2.8,base+5.1,-7.8),.045)
        for side in ['east','west','north','south']:
            p,span,angle=_face_frame(cx,cz,side,w,d)
            upward=side in ['east','west']
            openings=data['long_elevation_openings'] if upward else data['short_elevation_openings']
            pitch=span/(openings+1);fin=pitch*.56
            def curve(u, outer=False):
                f=max(0,math.cos(math.pi*u/span))
                if upward:return base+(data['arch_outer_peak_m' if outer else 'arch_inner_peak_m']-base)*f
                return base+(top-base-.18)*(1-f)+(data['side_trough_m']-base)*f+(1.4*f if outer else 0)
            # Each arch is a true perforated screen with orange deep reveals.
            for u in np.linspace(-span/2+fin/2,span/2-fin/2,openings+1):
                y0=curve(u,True) if upward else base
                y1=top-.95 if upward else curve(u)
                if y1-y0<.03:continue
                center=p(u,(y0+y1)/2,-data['cladding_depth_m']/2)
                c.box('1WALL_'+prefix+'_screen_fins',orange,*center,fin,y1-y0,data['cladding_depth_m'],angle)
                c.quad('CAMPUS_'+prefix+'_fin_stone',stone,[p(u-fin/2,y0,.014),p(u+fin/2,y0,.014),p(u+fin/2,y1,.014),p(u-fin/2,y1,.014)])
                # Thin mortar lines are actual strips; scan colours stay generic.
                for y in np.arange(base+.72,y1,.82):
                    if y>y0+.02:
                        c.quad('CAMPUS_'+prefix+'_fin_joints',joint,[p(u-fin/2,y,.017),p(u+fin/2,y,.017),p(u+fin/2,y+.009,.017),p(u-fin/2,y+.009,.017)])
            samples=np.linspace(-span/2,span/2,181)
            for a,b in zip(samples[:-1],samples[1:]):
                ia,ib=curve(a),curve(b);oa,ob=curve(a,True),curve(b,True)
                rim=[p(a,ia,.016),p(b,ib,.016),p(b,ob,.016),p(a,oa,.016)]
                # At the arch foot the right pair coincides. Rotate the quad
                # so its first triangle remains valid for the mesh writer.
                if abs(ob-ib)<1e-8:rim=rim[-1:]+rim[:-1]
                c.quad('1WALL_'+prefix+'_curved_stone_rim',stone,rim)
                c.quad('CAMPUS_'+prefix+'_curved_orange_soffit',orange,[p(a,ia,0),p(a,ia,-data['cladding_depth_m']),p(b,ib,-data['cladding_depth_m']),p(b,ib,0)])
                c.quad('CAMPUS_'+prefix+'_curved_rim_cap',stone,[p(a,oa,0),p(b,ob,0),p(b,ob,-data['cladding_depth_m']),p(a,oa,-data['cladding_depth_m'])])
            for u in np.linspace(-span/2+.2,span/2-.2,int(span/.52)):
                ia,oa=curve(u),curve(u,True)
                if oa-ia>.04:_beam(c,'CAMPUS_'+prefix+'_arch_panel_joints',joint,p(u,ia,.025),p(u,oa,.025),.012,.012)
            # Continuous upper frame and lower side sill.
            q=p(0,top-.45,-.45);c.box('CAMPUS_'+prefix+'_roof_frame',stone,*q,span,.9,.9,angle)
            if not upward:
                q=p(0,base+.15,-.45);c.box('CAMPUS_'+prefix+'_side_sill',stone,*q,span,.30,.9,angle)
            _rail(c,'CAMPUS_'+prefix+'_roof_guard',p(-span/2+.5,0,-.6)[::2],p(span/2-.5,0,-.6)[::2],top+.12)
        for sx in [-1,1]:
            for sz in [-1,1]:
                c.box('1WALL_'+prefix+'_corner_stone',stone,cx+sx*(w/2-.225),(top+base)/2,cz+sz*(d/2-.225),.45,top-base,.45)
        c.plane('CAMPUS_'+prefix+'_roof_garden',c.GRASS,cx,cz,w-1.5,d-1.5,top+.06,4.5)
        c.plane('CAMPUS_'+prefix+'_roof_deck',c.STONE,cx,cz,w-2.8,d-2.8,top+.075,3.2)
        angles=np.linspace(0,math.tau,193);radius=data['dome_radius_m'];dh=data['dome_height_m']
        # Ellipsoidal skylight under nine separate projecting metal shade rings.
        profile=[(radius*math.cos(t),top+.15+dh*math.sin(t)) for t in np.linspace(0,math.pi/2,33)]
        _sweep(c,'CAMPUS_'+prefix+'_dome_glazing',roof_glass,cx,cz,profile,angles)
        c.cylinder('CAMPUS_'+prefix+'_dome_crown',dark,cx,top+.15+dh-.012,cz,.86,.012,n=48)
        for j in range(data['dome_sunshade_rings']):
            t=.10+j*.151;r=radius*math.cos(t);y=top+.15+dh*math.sin(t)
            _sweep(c,f'CAMPUS_{prefix}_dome_shade_{j:02}',dark,cx,cz,[(r+.50,y+.10),(max(.05,r-.35),y+.16),(max(.05,r-.35),y),(r+.50,y-.06)],angles,True)
            for a in angles[::8]:
                _beam(c,'CAMPUS_'+prefix+'_dome_radial_joints',c.METAL,[cx+(r-.30)*math.cos(a),y+.166,cz+(r-.30)*math.sin(a)],[cx+(r+.46)*math.cos(a),y+.106,cz+(r+.46)*math.sin(a)],.018)
        p,span,angle=_face_frame(cx,cz,item['entrance_side'],w,d)
        for i in range(10):
            q=p(0,base*(10-i)/10-.065,.4+i*.40)
            c.box('1WALL_'+prefix+'_entrance_steps',stone,*q,span-5,.13,.43,angle)
        for u in [-span*.26,span*.26]:
            _beam(c,'CAMPUS_'+prefix+'_entrance_handrails',c.METAL,p(u,base+.92,.10),p(u,.92,4.1),.055)
        c.label(item['label'],(x0+x1)*scale/2,(z0+z1)*scale/2,top+dh+3,'public')


def build_canteen(c,index,rect):
    cfg=spec()['canteens'];px,pz,pw,pd=rect;cx,cz=c.xy(px,pz);w,d=pw*c.S,pd*c.S
    prefix=f'canteen_{index}';h=cfg['roof_m'];setback=cfg['glazing_setback_m']
    c.ENVELOPES.append((cx,cz,w+4,d+4))
    timber=_material(c,'canteen_warm_timber_screens',(.40,.205,.085),.62)
    column=_material(c,'canteen_round_gray_columns',(.42,.44,.42),.48)
    stone=_material(c,'canteen_white_granite_fascia',(.78,.79,.76),.48)
    _glass_box(c,prefix,cx,cz,w-2*setback,d-2*setback,.20,cfg['roof_soffit_m'])
    c.plane('CAMPUS_'+prefix+'_paving',c.STONE,cx,cz,w,d,.12,2.4)
    c.box('CAMPUS_'+prefix+'_balcony_slab',stone,cx,cfg['upper_floor_m']-.25,cz,w,.5,d)
    c.box('CAMPUS_'+prefix+'_roof_soffit',timber,cx,cfg['roof_soffit_m']+.12,cz,w,.24,d)
    c.box('CAMPUS_'+prefix+'_roof_fascia',stone,cx,h-.24,cz,w,.48,d)
    c.plane('CAMPUS_'+prefix+'_roof_membrane',c.ROOF,cx,cz,w-1,d-1,h+.01,3)
    for side in ['east','west','north','south']:
        p,span,angle=_face_frame(cx,cz,side,w,d)
        for u in np.linspace(-span/2+1,span/2-1,max(3,int(span/cfg['outer_column_spacing_m'])+1)):
            q=p(u,.12,-.5);c.cylinder('1WALL_'+prefix+'_round_columns',column,q[0],q[1],q[2],cfg['column_radius_m'],cfg['roof_soffit_m']-.12,n=20)
        _rail(c,'CAMPUS_'+prefix+'_balcony_guard',p(-span/2+.8,0,-.7)[::2],p(span/2-.8,0,-.7)[::2],cfg['upper_floor_m'])
        for block in [-span*.27,span*.27]:
            for u in np.arange(block-2.2,block+2.2,.28):
                for bottom,top in [(.20,cfg['upper_floor_m']-.15),(cfg['upper_floor_m']+.15,cfg['roof_soffit_m'])]:
                    q=p(u,(bottom+top)/2,-setback+.18)
                    c.box('CAMPUS_'+prefix+'_timber_screens',timber,*q,.105,top-bottom,.18,angle)
        for y in [h+.35,h+.65,h+.95]:
            q=p(0,y,-4);c.box('CAMPUS_'+prefix+'_roof_plant_screen',c.METAL,*q,max(2,span-9),.10,.12,angle)
    c.label('学生食堂',px,pz,h+3,'living')
