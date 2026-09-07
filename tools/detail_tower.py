"""UAD library and 108 m titanium landmark, rebuilt against published photographs.

Entry point: build_library(build_campus_module). Plan coordinates are the HENN
masterplan displayed at 1888 x 1334; all heights below are metres. The tower
profile is traced proportionally from UAD elevation 47, with its two staggered
shells checked against photographs 005, 007, 038 and 039. See the reconstruction
record for the measured/inferred distinction; this is not a survey model.
"""
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont


TOWER_PLAN = (645.5, 435.5)
TOWER_HEIGHT = 108.0
OBSERVATION_LEVELS = (30.0, 54.0, 84.0)
# Heights and outer semi-axes read from the published north/south elevation.
# The plan's outer shaft is oval, its long axis running NW--SE.
PROFILE = np.array([
    [0, 6.15, 4.85], [8, 6.4, 5.05], [18, 6.7, 5.3],
    [30, 7.05, 5.6], [42, 7.2, 5.7], [54, 7.2, 5.65],
    [66, 7.0, 5.5], [78, 6.65, 5.22], [84, 6.3, 4.95],
    [90, 5.85, 4.65], [96, 4.82, 3.85], [101, 3.55, 2.85],
    [104, 2.5, 2.0], [106, 1.42, 1.18], [107, .86, .72],
    [107.7, .35, .32], [108, .03, .035],
], dtype=float)


def _textures(c):
    """Original material microstructure. Reference photographs are never mapped."""
    dest = c.OUT / 'textures'
    dest.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(20260615)
    # A brushed-metal normal tile at a physical 0.8 x 6 m scale. Very low
    # amplitude gives a satin highlight, without making the titanium corrugated.
    n = 1024
    strip = rng.normal(0, .026, (1, n))
    relief = np.repeat(strip, n, axis=0) + rng.normal(0, .005, (n, n))
    dx = (np.roll(relief, -1, 1) - np.roll(relief, 1, 1)) * .32
    dy = (np.roll(relief, -1, 0) - np.roll(relief, 1, 0)) * .1
    normals = np.dstack((-dx, -dy, np.ones_like(dx)))
    normals /= np.linalg.norm(normals, axis=2, keepdims=True)
    Image.fromarray(np.uint8(np.clip((normals * .5 + .5) * 255, 0, 255))).save(dest / 'library_titanium_normal.png')
    # White Chinese granite has a restrained granular albedo and shallow pores.
    grain = rng.normal(0, 2.4, (1024, 1024, 1))
    granite = np.clip(np.array([207, 207, 199])[None, None, :] + grain, 0, 255).astype('uint8')
    Image.fromarray(granite).save(dest / 'library_granite.png')
    # Typography is authored locally, not copied from a photograph.
    sign = Image.new('RGBA', (2048, 192), (0, 0, 0, 0))
    draw = ImageDraw.Draw(sign)
    font_path = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
    font = ImageFont.truetype(font_path, 100) if Path(font_path).exists() else ImageFont.load_default()
    draw.text((12, 36), 'WESTLAKE UNIVERSITY LIBRARY', font=font, fill=(242, 242, 230, 255), stroke_width=0)
    sign.save(dest / 'library_letters.png')


def _mats(c):
    _textures(c)
    titanium = []
    for i, v in enumerate([.69, .71, .72, .735, .75]):
        mat = c.material('library_titanium_' + str(i), (v, v * 1.005, v * .985), .33 + i * .009, .88)
        c.MATERIALS[mat]['normal_texture'] = 'textures/library_titanium_normal.png'
        titanium.append(mat)
    stone = c.material('library_honed_granite', (1, 1, 1), .7, texture='textures/library_granite.png')
    fins = c.material('library_silver_white_fins', (.83, .84, .82), .39, .43)
    seams = c.material('library_recessed_shadow_joint', (.16, .19, .20), .53, .55)
    glass = [c.material('library_glass_' + str(i), color, .12 + i * .013, .48)
             for i, color in enumerate([(.22, .33, .39), (.26, .37, .43), (.30, .41, .47), (.24, .36, .43), (.32, .41, .45)])]
    interior = c.material('library_interior_shadow', (.10, .135, .15), .9)
    timber = c.material('library_interior_oak', (.36, .25, .15), .76)
    pane = c.material('library_balustrade_glass', (.48, .65, .70), .09, .3)
    # Explicit alpha blend preserves sight lines through terrace balustrades.
    c.MATERIALS[pane]['color'][3] = .22
    c.MATERIALS[pane]['alpha_mode'] = 'BLEND'
    c.MATERIALS[pane]['double_sided'] = True
    sign = c.material('library_raised_lettering', (1, 1, 1), .58, texture='textures/library_letters.png')
    c.MATERIALS[sign]['alpha_mode'] = 'MASK'
    c.MATERIALS[sign]['alpha_cutoff'] = .25
    c.MATERIALS[sign]['double_sided'] = True
    return dict(titanium=titanium, stone=stone, fins=fins, seams=seams,
                glass=glass, interior=interior, timber=timber, pane=pane, sign=sign)


def _q(c, name, mat, points, expected=None, uv=None):
    """Keep the first triangle outward even for ruled, non-planar shell patches."""
    p = np.asarray(points, float)
    if expected is not None and np.dot(np.cross(p[1]-p[0], p[2]-p[0]), expected) < 0:
        order = [0, 2, 1, 3] if np.linalg.norm(p[0]-p[3]) < 1e-9 else [0, 3, 2, 1]
        p = p[order]
        if uv is not None:
            uv = [uv[i] for i in order]
    c.quad(name, mat, p.tolist(), uv=uv)


def _tower(c, m):
    tx, tz = c.xy(*TOWER_PLAN)
    rot = math.radians(45)
    co, si = math.cos(rot), math.sin(rot)
    slopes = np.gradient(PROFILE[:, 1:], PROFILE[:, 0], axis=0)
    def profile(h):
        h = float(np.clip(h,0,108))
        i = min(len(PROFILE)-2,max(0,int(np.searchsorted(PROFILE[:,0],h))-1))
        span = PROFILE[i+1,0]-PROFILE[i,0]
        t = (h-PROFILE[i,0])/span
        # Cubic interpolation removes the visible straight-segment kinks of a
        # coarse lathe profile while retaining the traced elevation dimensions.
        out = ((2*t**3-3*t*t+1)*PROFILE[i,1:] + (t**3-2*t*t+t)*span*slopes[i]
               +(-2*t**3+3*t*t)*PROFILE[i+1,1:] +(t**3-t*t)*span*slopes[i+1])
        return max(.03,out[0]),max(.035,out[1])
    def point(h, a, inset=0):
        ru, rv = profile(h)
        # Upper crown is eccentric: the broad front half stops at the 84 m
        # viewing terrace and the continuous rear shell forms the sail-like tip.
        shift = -1.55 * max(0, (h-84)/24)**1.4
        u = max(.02, ru-inset)*math.cos(a)+shift
        v = max(.02, rv-inset)*math.sin(a)
        return [tx+u*co-v*si, h, tz+u*si+v*co]
    def normal(h, a):
        dh = np.asarray(point(min(108,h+.025),a))-point(max(0,h-.025),a)
        da = np.asarray(point(h,a+.0002))-point(h,a-.0002)
        n = np.cross(dh,da)
        return n / np.linalg.norm(n)
    # A true solid collision shaft under the decorative panel skins. It follows
    # the same broad changing profile and never uses two unsupported flat fins.
    for h0, h1 in zip(PROFILE[:-1, 0], PROFILE[1:, 0]):
        if h0 >= 84:
            break
        h1 = min(84, h1)
        for j in range(96):
            a, b = j*math.tau/96, (j+1)*math.tau/96
            _q(c, '1WALL_library_tower_body', m['seams'],
               [point(h0,a,.09), point(h1,a,.09), point(h1,b,.09), point(h0,b,.09)], normal((h0+h1)/2,(a+b)/2))
    # A panel is ~0.42 m at the broadest section. Individual projecting edges and
    # recessed 18 mm joints remain legible from the campus driving road.
    panels = 100
    da = math.tau/panels
    heights = sorted(set([0, .18, 6, 12, 18, 24, 29.7, 30, 31.7, 36, 42, 48,
                          53.7, 54, 55.7, 60, 66, 72, 78, 83.7, 84, 85.6]))
    for j in range(panels):
        a, b = j*da+.0016, (j+1)*da-.0016
        mid = (a+b)/2
        front = math.cos(mid) >= 0
        obs = 30 if front else 54
        for h0, h1 in zip(heights[:-1], heights[1:]):
            if h0 >= 84:
                continue
            h1 = min(h1, 84)
            if obs-.3 <= (h0+h1)/2 < obs+1.7:
                # Window band occupies only its real half of the tower.
                _q(c, 'CAMPUS_library_tower_observation_glass', m['glass'][1],
                   [point(h0,a,.23),point(h1,a,.23),point(h1,b,.23),point(h0,b,.23)], normal(h0,mid))
                continue
            # Two continuous recessed vertical glazing slots divide the shells.
            # Their full-height dark gap is visible in YG_0071/0076.
            if abs(math.cos(mid)) < .063:
                _q(c,'CAMPUS_library_tower_vertical_glazed_joint',m['glass'][0],
                   [point(h0,a,.045),point(h1,a,.045),point(h1,b,.045),point(h0,b,.045)],normal(h0,mid))
                continue
            inset = 0
            mat = m['titanium'][(j*13+1)%len(m['titanium'])]
            uv = [[0,h0/6],[0,h1/6],[.53,h1/6],[.53,h0/6]]
            _q(c,'CAMPUS_library_tower_titanium_panels',mat,
               [point(h0+.012,a,inset),point(h1-.012,a,inset),point(h1-.012,b,inset),point(h0+.012,b,inset)],normal(h0,mid),uv)
            # Geometry bevels: 45 mm outward arrises create real glancing light.
            for edge, inward in [(a,.0012),(b,-.0012)]:
                _q(c,'CAMPUS_library_tower_panel_arrises',m['titanium'][3],
                   [point(h0+.014,edge,inset),point(h1-.014,edge,inset),
                    point(h1-.014,edge+inward,inset-.035),point(h0+.014,edge+inward,inset-.035)],normal(h0,edge))
    # 84 m observation gallery: a curved, recessed glazed half, with an actual
    # open terrace floor, thin titanium rim and closely spaced guard mullions.
    for j in range(panels):
        a, b = j*da, (j+1)*da
        mid = (a+b)/2
        if math.cos(mid) >= 0:
            _q(c,'CAMPUS_library_tower_84m_glass',m['glass'][0],
               [point(83.7,a,.21),point(85.55,a,.21),point(85.55,b,.21),point(83.7,b,.21)],normal(84,mid))
            p, q = point(84,a,.05), point(84,b,.05)
            center = [tx,84,tz]
            _q(c,'CAMPUS_library_tower_84m_deck',m['fins'],[center,p,q,center],[0,1,0])
            # The gallery railing is set back from the skin, as in image 005.
            p = point(84.06,a,.14)
            c.cylinder('CAMPUS_library_tower_84m_rail',m['fins'],p[0],p[1],p[2],.025,1.30,n=6)
        # Fine horizontal leading edge highlights on all three viewing seams.
        for h in (30,54,84):
            if h != 84 and (math.cos(mid) >= 0) != (h == 30):
                continue
            for level in (h-.28,h+1.70):
                _q(c,'CAMPUS_library_tower_observation_trim',m['fins'],
                   [point(level,a,-.035),point(level+.055,a,-.035),
                    point(level+.055,b,-.035),point(level,b,-.035)],normal(h,mid))
    # Continuous tall rear half and its closed, gently folded interior face.
    # The front half does not extend into an invented symmetrical cone.
    crown_h = sorted(set([84,85.6,87,90,93,96,99,101,103,104,105,106,107,107.7,108]
                         + np.arange(84,108,1.2).tolist()))
    for h0,h1 in zip(crown_h[:-1],crown_h[1:]):
        for j in range(50):
            a=math.pi/2+j*math.pi/50+.001
            b=math.pi/2+(j+1)*math.pi/50-.001
            _q(c,'CAMPUS_library_tower_rear_crown',m['titanium'][(j+2)%5],
               [point(h0+.008,a),point(h1-.008,a),point(h1-.008,b),point(h0+.008,b)],normal(h0,(a+b)/2))
        # The closing face has shallow curvature rather than a flat silhouette.
        for j in range(32):
            v0,v1=-1+2*j/32,-1+2*(j+1)/32
            def inner(h,v):
                ru,rv=profile(h)
                shift=-1.55*max(0,(h-84)/24)**1.4
                u=shift+.55*ru*(1-v*v)
                vv=rv*v
                return [tx+u*co-vv*si,h,tz+u*si+vv*co]
            _q(c,'CAMPUS_library_tower_crown_inner_face',m['titanium'][2],
               [inner(h0,v0),inner(h1,v0),inner(h1,v1),inner(h0,v1)], [co,0,si])
        for a in (math.pi/2,3*math.pi/2):
            _q(c,'CAMPUS_library_tower_crown_edge',m['fins'],
               [point(h0,a-.007,-.025),point(h1,a-.007,-.025),
                point(h1,a+.007,-.025),point(h0,a+.007,-.025)],normal(h0,a))
    # Small circular base threshold; photographs show no broad cylindrical drum.
    c.cylinder('1WALL_library_tower_plinth',m['stone'],tx,0,tz,6.6,.14,n=96)
    # Vertex normals follow the ruled titanium skins continuously in height;
    # the much smaller physical arris meshes retain their hard bevel normals.
    smooth_names={'CAMPUS_library_tower_titanium_panels','CAMPUS_library_tower_rear_crown',
                  'CAMPUS_library_tower_observation_glass','CAMPUS_library_tower_84m_glass'}
    for key,batch in c.BATCHES.items():
        if key[0] not in smooth_names:
            continue
        ns=[]
        for x,h,z in batch['vertices']:
            ru,rv=profile(h);dx,dz=x-tx,z-tz
            shift=-1.55*max(0,(h-84)/24)**1.4
            u,v=dx*co+dz*si-shift,-dx*si+dz*co
            a=math.atan2(v/rv,u/ru)
            ns.append(normal(h,a).tolist())
        batch['normals']=ns
    c.ENVELOPES.append((tx,tz,19,19))
    c.label('图书中心 · 108米钛板标志塔',*TOWER_PLAN,110,'landmark')


def _rail(c,m,a,b,height):
    aa,bb=np.array(c.xy(*a)),np.array(c.xy(*b))
    d=bb-aa;length=float(np.linalg.norm(d))
    if length < .01:
        return
    steps=max(1,math.ceil(length/1.65));normal=np.array([d[1],0,-d[0]])
    for i in range(steps):
        p,q=aa+d*i/steps,aa+d*(i+1)/steps
        _q(c,'CAMPUS_library_terrace_glass',m['pane'],
           [[p[0],height+.16,p[1]],[p[0],height+1.24,p[1]],
            [q[0],height+1.24,q[1]],[q[0],height+.16,q[1]]],normal)
        c.box('CAMPUS_library_terrace_posts',m['fins'],p[0],height+.68,p[1],.045,1.3,.045)
    angle=math.atan2(d[1],d[0]);x,z=(aa+bb)/2
    c.box('CAMPUS_library_terrace_handrail',m['fins'],x,height+1.27,z,length,.04,.045,angle)


def _stone_band(c,m,name,x,z,w,d,h0,h1):
    """Solid coping, with shallow 1.2 m stone modules around the outside."""
    c.box('CAMPUS_library_'+name,m['stone'],x,(h0+h1)/2,z,w,h1-h0,d,tile=1.4)
    # Thin surface joints split the white book covers into real construction bays.
    for offset,extent,vertical in [(d/2,w,False),(-d/2,w,False),(w/2,d,True),(-w/2,d,True)]:
        for value in np.arange(-extent/2,extent/2+.01,1.24):
            xx,zz=(x+offset,z+value) if vertical else (x+value,z+offset)
            c.box('CAMPUS_library_stone_joints',m['seams'],xx,(h0+h1)/2,zz,.012,h1-h0,.016)


def _facade(c,m,name,rect,h0,h1,levels,balcony=None):
    """Glazed curtain wall with deep reveals and individually built vertical fins."""
    px0,py0,px1,py1=rect
    x0,z0=c.xy(px0,py0);x1,z1=c.xy(px1,py1)
    # The closed interior is inset: each curtain-wall fin throws an actual shadow.
    c.box('1WALL_library_'+name,m['interior'],(x0+x1)/2,(h0+h1)/2,(z0+z1)/2,
          x1-x0-.5,h1-h0,z1-z0-.5)
    faces=[((x0,z1),(x1,z1),(0,1)),((x1,z0),(x0,z0),(0,-1)),
           ((x0,z0),(x0,z1),(-1,0)),((x1,z1),(x1,z0),(1,0))]
    for face,((ax,az),(bx,bz),(nx,nz)) in enumerate(faces):
        start,end=np.array([ax,az]),np.array([bx,bz]);v=end-start
        length=np.linalg.norm(v);direction=v/length;angle=math.atan2(v[1],v[0]);normal=[nx,0,nz]
        count=max(1,round(length/1.2));step=length/count
        for j in range(count):
            p=start+direction*(j*step+.08);q=start+direction*((j+1)*step-.08)
            mat=m['glass'][(j*7+face*3)%len(m['glass'])]
            for k,(bot,top) in enumerate(zip(levels[:-1],levels[1:])):
                hole=balcony and face==balcony[0] and balcony[1]<=j/count<=balcony[2] and k==balcony[3]
                if hole:
                    # Recessed open reading terraces visible in photographs 020/022.
                    p2,q2=p-np.array([nx,nz])*2.4,q-np.array([nx,nz])*2.4
                    _q(c,'CAMPUS_library_balcony_rear',mat,
                       [[p2[0],bot+.2,p2[1]],[q2[0],bot+.2,q2[1]],
                        [q2[0],top-.2,q2[1]],[p2[0],top-.2,p2[1]]],normal)
                    _q(c,'CAMPUS_library_balcony_floor',m['stone'],
                       [[p[0],bot+.1,p[1]],[q[0],bot+.1,q[1]],
                        [q2[0],bot+.1,q2[1]],[p2[0],bot+.1,p2[1]]],[0,1,0])
                    _q(c,'CAMPUS_library_balcony_guard',m['pane'],
                       [[p[0],bot+.2,p[1]],[q[0],bot+.2,q[1]],
                        [q[0],bot+1.28,q[1]],[p[0],bot+1.28,p[1]]],normal)
                else:
                    _q(c,'CAMPUS_library_'+name+'_glass',mat,
                       [[p[0],bot+.17,p[1]],[q[0],bot+.17,q[1]],
                        [q[0],top-.17,q[1]],[p[0],top-.17,p[1]]],normal)
                    # Window transom and selected interior blinds can be read at
                    # road distance instead of baked fake windows repeated in a tile.
                    cen=(p+q)/2
                    c.box('CAMPUS_library_window_transoms',m['fins'],cen[0],top-1.5,cen[1],step-.1,.055,.07,angle)
                    if (j+2*k+face)%8==0:
                        for yy in np.arange(top-1.44,top-.2,.2):
                            c.box('CAMPUS_library_window_blinds',m['fins'],cen[0]-nx*.04,yy,cen[1]-nz*.04,step-.13,.08,.035,angle)
        for j in range(count+1):
            p=start+direction*(j*step)
            c.box('CAMPUS_library_vertical_fins',m['fins'],p[0]+nx*.16,(h0+h1)/2,p[1]+nz*.16,
                  .095,h1-h0,.39,angle)
        for yy in levels[1:-1]:
            p=(start+end)/2
            c.box('CAMPUS_library_floor_edges',m['fins'],p[0]+nx*.05,yy,p[1]+nz*.05,length,.19,.3,angle)
    # Pale book-cover perimeter, split into stone panels. Narrow ends frame glass.
    x,z=(x0+x1)/2,(z0+z1)/2;w,d=x1-x0,z1-z0
    for yy,height in [(h0+.35,.7),(h1-.58,1.16)]:
        for zz in (z0,z1):
            _stone_band(c,m,name+'_cover',x,zz,w+.7,.64,yy-height/2,yy+height/2)
        for xx in (x0,x1):
            _stone_band(c,m,name+'_cover',xx,z,.64,d+.7,yy-height/2,yy+height/2)
    for xx in (x0,x1):
        for zz in (z0,z1):
            c.box('CAMPUS_library_corner_stone',m['stone'],xx,(h0+h1)/2,zz,.72,h1-h0,.72,tile=1.4)
    c.plane('CAMPUS_library_'+name+'_roof',m['stone'],x,z,w,d,h1+.02,tile=1.4)
    c.ENVELOPES.append((x,z,w+2,d+2))


def _stairs(c,m,a,b,width,h0,h1,name):
    p,q=np.array(c.xy(*a)),np.array(c.xy(*b));v=q-p
    length=float(np.linalg.norm(v));direction=v/length;angle=math.atan2(v[1],v[0])
    risers=max(1,round((h1-h0)/.158));depth=length/risers
    for i in range(risers):
        cen=p+v*(i+.5)/risers;top=h0+(h1-h0)*(i+1)/risers
        bottom=h0 if h0<.1 else top-.32-(h1-h0)/risers
        c.box('1WALL_library_'+name,m['stone'],cen[0],(bottom+top)/2,cen[1],depth+.005,top-bottom,width,angle,tile=1.4)
        # A fine nosing, never a raised collision strip on a driveable surface.
        c.box('CAMPUS_library_step_nosings',m['fins'],cen[0]-direction[0]*depth*.46,
              top+.009,cen[1]-direction[1]*depth*.46,.025,.018,width-.1,angle)
    side=np.array([-direction[1],direction[0]])
    for s in (-1,1):
        for t in np.linspace(0,1,max(2,int(length/1.65))):
            pos=p+v*t+side*s*(width/2-.12);h=h0+(h1-h0)*t
            c.box('CAMPUS_library_stair_rail_posts',m['fins'],pos[0],h+.58,pos[1],.045,1.12,.045)
        pa,pb=p+side*s*(width/2-.12),q+side*s*(width/2-.12)
        delta=np.array([pb[0]-pa[0],h1-h0,pb[1]-pa[1]])
        up=np.array([0,.025,0]);wide=np.array([side[0]*.024,0,side[1]*.024])
        aa=np.array([pa[0],h0+1.15,pa[1]]);bb=aa+delta
        _q(c,'CAMPUS_library_stair_handrail',m['fins'],[aa+up+wide,bb+up+wide,bb+up-wide,aa+up-wide],[0,1,0])
        _q(c,'CAMPUS_library_stair_handrail',m['fins'],[aa-up+wide,bb-up+wide,bb+up+wide,aa+up+wide],[side[0],0,side[1]])
    c.ENVELOPES.append(((p[0]+q[0])/2,(p[1]+q[1])/2,abs(v[0])+width+1,abs(v[1])+width+1))


def _planter(c,m,px,py,pw,pd,height):
    x,z=c.xy(px,py);w,d=pw*c.S,pd*c.S
    c.box('CAMPUS_library_terrace_planters',m['stone'],x,height+.21,z,w,.42,d,tile=1.4)
    c.plane('CAMPUS_library_planter_soil',m['interior'],x,z,w-.4,d-.4,height+.43,tile=1)
    mat=c.LEAVES[1] if hasattr(c,'LEAVES') else c.GRASS
    # Low shrubs stay below terrace glass; their positions follow the UAD plans.
    for xx in np.arange(-w/2+.6,w/2,.95):
        for zz in np.arange(-d/2+.6,d/2,.95):
            c.sphere('CAMPUS_library_terrace_shrubs',mat,x+xx,height+.75,z+zz,.57,.8,n=7,rings=4)


def _terrace_tree(c,px,py,base_height,size):
    """Reuse the campus' scanned twig trees, lifted onto their actual planter."""
    if not hasattr(c,'LEAF_DETAIL'):
        return
    starts={key:len(b['vertices']) for key,b in c.BATCHES.items()}
    c.tree(px,py,size)
    for key,b in c.BATCHES.items():
        start=starts.get(key,0)
        # Front/back leaf cards share input vertex lists. Replace each stored
        # entry instead of mutating the aliased list twice and lifting the crown
        # above its trunk. Every vertex receives exactly one terrace offset.
        b['vertices'][start:]=[[v[0],v[1]+base_height+.43,v[2]] for v in b['vertices'][start:]]


def build_library(c):
    """Append detailed library meshes/materials/landmarks to the campus builder."""
    m=_mats(c)
    # Ground-level archive/museum plinth, with its separately accessible eastern
    # platform and the north-east tower court kept open around the oval shaft.
    _facade(c,m,'ground_podium',(537,415,633,486),0,6.4,[0,6.4])
    _facade(c,m,'south_podium',(566,484,632,506),0,6.4,[0,6.4])
    _facade(c,m,'museum_north_wing',(617,416,657,427),0,13.2,[0,6.4,13.2])
    _facade(c,m,'museum_court_wing',(625,426,637,457),0,6.4,[0,6.4])
    # The three progressively receding books. Heights come from the 35 m atrium
    # and the elevation; horizontal outlines are registered to HENN's roof plan.
    _facade(c,m,'book_lower',(537,418,630,486),6.4,13.2,[6.4,13.2])
    _facade(c,m,'book_middle',(537,414,605,471),13.2,27.7,[13.2,18.1,23.0,27.7],(0,.66,.87,2))
    _facade(c,m,'book_upper',(532,410,583,460),27.7,41.0,[27.7,33.8,41.0],(3,.56,.76,0))
    # Walkable terraces project to the traced building outline, including the
    # lower south return. Their balustrades are thin glass, not opaque walls.
    for rect,h in [((566,486,632,505),6.4),((605,418,632,486),13.2),((539,471,630,484),13.2),
                   ((583,415,605,470),27.7),((537,460,605,471),27.7)]:
        x0,z0=c.xy(rect[0],rect[1]);x1,z1=c.xy(rect[2],rect[3])
        c.plane('CAMPUS_library_roaming_terraces',m['stone'],(x0+x1)/2,(z0+z1)/2,x1-x0,z1-z0,h+.025,tile=1.4)
    for a,b,h in [((566,506),(632,506),6.4),((632,488),(632,506),6.4),
                  ((537,485),(550,485),13.2),((570,485),(630,485),13.2),
                  ((631,456),(631,484),13.2),((605,415),(605,445),27.7),
                  ((605,460),(605,471),27.7),((537,472),(605,472),27.7),
                  ((532,410),(583,410),41.0),((532,410),(532,460),41.0),
                  ((532,460),(583,460),41.0),((583,410),(583,460),41.0)]:
        _rail(c,m,a,b,h)
    # Three ground arrival directions, then stair flights up the southeast edges.
    _stairs(c,m,(640,505),(640,481),11.8,0,6.4,'main_entrance_stair')
    _stairs(c,m,(558,507),(558,486),12.7,0,6.4,'south_arrival_stair')
    _stairs(c,m,(621,438),(621,457),8.0,6.4,13.2,'north_arrival_stair')
    _stairs(c,m,(550,478),(600,478),5.6,13.2,20.3,'terrace_stair_lower')
    _stairs(c,m,(609,475),(609,445),5.6,20.3,27.7,'terrace_stair_upper')
    lx,lz=c.xy(604.5,478)
    c.box('CAMPUS_library_stair_corner_landing',m['stone'],lx,20.12,lz,15*c.S,.36,8*c.S,tile=1.4)
    # Roof skylight: the slender white grille screens the glazed atrium and
    # equipment; it is not a generic rooftop air-conditioning array.
    x0,z0=c.xy(536,414);x1,z1=c.xy(579,456)
    c.plane('CAMPUS_library_atrium_skylight',m['glass'][2],(x0+x1)/2,(z0+z1)/2,x1-x0,z1-z0,41.10)
    for x in np.arange(x0,x1+.01,.64):
        c.box('CAMPUS_library_roof_grille',m['fins'],float(x),41.55,(z0+z1)/2,.10,.46,z1-z0)
    for z in np.arange(z0,z1+.01,5.2):
        c.box('CAMPUS_library_roof_grille_support',m['fins'],(x0+x1)/2,41.3,float(z),x1-x0,.24,.16)
    # Planting beds are copied as spatial relationships from floors 2/3/6, not
    # random ground trees scattered into the building.
    for px,py,pw,pd,h in [(579,499,8,5,6.4),(591,499,8,5,6.4),(603,499,8,5,6.4),
                         (615,499,8,5,6.4),(622,468,7,11,13.2),(622,446,7,11,13.2),
                         (545,478,7,5,13.2),(585,480,7,4,13.2),(592,421,8,6,27.7),
                         (544,466,9,4,27.7),(560,466,9,4,27.7)]:
        _planter(c,m,px,py,pw,pd,h)
    # Actual exterior views show small garden trees rising above these terrace
    # beds. They are separate from the fixed ground-tree inventory in the core.
    for px,py,h,size in [(579,499,6.4,.46),(603,499,6.4,.42),(615,499,6.4,.43),
                          (622,468,13.2,.50),(622,446,13.2,.48),
                          (592,421,27.7,.44),(544,466,27.7,.40),(560,466,27.7,.46)]:
        _terrace_tree(c,px,py,h,size)
    # Door sets and visible entrance lobby framing at the south/east corners.
    for px,py,angle in [(627,480,math.pi/2),(585,506,0),(635,446,math.pi/2)]:
        x,z=c.xy(px,py)
        for offset in (-2.5,-1.25,0,1.25,2.5):
            xx=x+offset*math.cos(angle);zz=z+offset*math.sin(angle)
            c.box('CAMPUS_library_entry_door_frames',m['fins'],xx,2.35,zz,.075,4.5,.10,angle)
        c.box('CAMPUS_library_entry_lintel',m['fins'],x,4.63,z,5.15,.12,.12,angle)
    # Raised-letter panel at the main arrival stairs, positioned like image 005.
    x0,z0=c.xy(615,505.9);x1,z1=c.xy(633,505.9)
    _q(c,'CAMPUS_library_identity_letters',m['sign'],
       [[x0,1.45,z0],[x1,1.45,z1],[x1,2.94,z1],[x0,2.94,z0]],[0,0,1],
       [[0,1],[1,1],[1,0],[0,0]])
    _tower(c,m)
    c.label('图书中心 · 三重退台与外部漫游阶梯',586,456,44,'landmark')
    return {'tower_height_m':TOWER_HEIGHT,'tower_plan':list(TOWER_PLAN),
            'observation_levels_m':list(OBSERVATION_LEVELS),'library_roof_height_m':41,
            'profile_source':'UAD elevation 47 + photographs 005/007/038',
            'status':'Photograph and plan interpretation; unmeasured offsets remain provisional'}
