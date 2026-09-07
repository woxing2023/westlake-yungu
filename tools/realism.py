"""PBR surface scans, botanical geometry and architectural microdetails.

The source scans are CC0 Poly Haven assets, not surveyed campus surfaces. Tree
positions are supplied by the plan trace; morphology is deterministic botanical
approximation. No random tree position is generated in this module.
"""
import hashlib, json, math, random, shutil
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ASSETS=Path(__file__).resolve().parents[1]/'assets/cc0'

def install_materials(c):
    dest=c.OUT/'textures/pbr';dest.mkdir(parents=True,exist_ok=True)
    def scanned(index,asset,roughness=1,tint=(1,1,1),size=2048):
        m=c.MATERIALS[index];m.update(color=[*tint,1],roughness=roughness)
        for suffix,key in [('color','texture'),('normal','normal_texture'),('orm','orm_texture')]:
            src=next(ASSETS.glob(asset+'_'+suffix+'.*'))
            name=asset+'_'+suffix+('.jpg' if suffix!='normal' else '.png')
            target=dest/name
            if not target.exists():
                im=Image.open(src).convert('RGB');im.thumbnail((size,size))
                im.save(target,quality=94) if suffix!='normal' else im.save(target,optimize=True)
            m[key]='textures/pbr/'+name
    scanned(c.ASPHALT,'asphalt_02',1,(.88,.88,.88))
    scanned(c.GRASS,'leafy_grass',1,(.32,.88,.34))
    scanned(c.STONE,'concrete_pavement',.9,(.94,.94,.92))
    scanned(c.CONCRETE,'concrete_layers_02',.82,(.94,.95,.93))
    scanned(c.WOOD,'japanese_camphor_bark',.98,(.84,.85,.80),1024)
    c.MATERIALS[c.WHITE].update(color=[.81,.83,.80,1],roughness=.48)
    c.MATERIALS[c.GLASS].update(color=[.28,.34,.34,1],roughness=.105,metallic=.54)
    c.MATERIALS[c.ROOF].update(color=[.29,.31,.30,1],roughness=.94)
    c.MATERIALS[c.WATER].update(name='campus_water',color=[.055,.125,.106,1],roughness=.055,metallic=0,normal_texture='textures/pbr/water_normal.png',normal_scale=.075)
    c.MATERIALS[c.WATER].pop('texture',None)
    # A tileable capillary/gravity wave normal; the viewer adds time-varying flow.
    n=1024; y,x=np.mgrid[0:n,0:n]/n;z=np.zeros((n,n),float)
    rng=random.Random(28)
    for _ in range(20):
        kx,ky=rng.randint(3,35),rng.randint(-22,24);z+=rng.uniform(.06,.23)/math.hypot(kx,ky)*np.sin(math.tau*(kx*x+ky*y)+rng.random()*math.tau)
    dz,dx=np.gradient(z*n*.035);normal=np.stack([-dx,-dz,np.ones_like(dx)],axis=-1);normal/=np.linalg.norm(normal,axis=-1)[...,None]
    Image.fromarray(np.uint8(np.clip((normal+1)*127.5,0,255))).save(dest/'water_normal.png')
    # Real alpha-cut leaf scans; crop selects the twig cluster, not the atlas's
    # branch UV islands. UVs of each card map the same physically scaled twig.
    src=ASSETS/'tree_small_02_leaves_diff_1k.png';im=Image.open(src).convert('RGBA')
    alpha=Image.open(ASSETS/'tree_small_02_leaves_alpha_1k.png').convert('L');im.putalpha(alpha)
    im=im.crop((0,0,round(im.width*.65),im.height));im.save(dest/'broadleaf_cluster.png')
    im=Image.open(ASSETS/'tree_small_02_leaves_nor_gl_1k.png').convert('RGB');im.crop((0,0,round(im.width*.65),im.height)).save(dest/'broadleaf_cluster_normal.png')
    c.LEAF_DETAIL=[]
    for i,col in enumerate([(.78,.87,.57),(.86,.94,.68),(.68,.82,.50),(.91,.93,.63)]):
        m=c.material('foliage_broadleaf_scanned_'+str(i),col,.83,texture='textures/pbr/broadleaf_cluster.png')
        c.MATERIALS[m].update(normal_texture='textures/pbr/broadleaf_cluster_normal.png',normal_scale=.55,alpha_mode='MASK',alpha_cutoff=.42,double_sided=False)
        c.LEAF_DETAIL.append(m)
    # Fine curtain wall atlas: physically modelled mullions carry the prominent
    # shading. This original atlas supplies restrained interior/blind variation.
    for k,idx in c.FACADE.items():
        rng=random.Random(610+idx);n=2048;im=Image.new('RGB',(n,n),(86,101,102));d=ImageDraw.Draw(im)
        for row in range(4):
            for col in range(8):
                xx,yy=col*256,row*512;v=rng.randint(-8,8)
                shade=(68+v,84+v,85+v);d.rectangle((xx,yy,xx+255,yy+511),fill=shade)
                if rng.random()<.44:
                    depth=rng.choice([180,270,430]);d.rectangle((xx+6,yy+5,xx+249,yy+depth),fill=(131+v,136+v,127+v))
                    for h in range(yy+12,yy+depth,7):d.line((xx+7,h,xx+248,h),fill=(112+v,119+v,114+v),width=2)
                else:
                    d.rectangle((xx+13,yy+415,xx+70,yy+490),fill=(56+v,68+v,64+v))
                    d.rectangle((xx+161,yy+402,xx+213,yy+488),fill=(71+v,77+v,72+v))
                d.line((xx+2,yy,xx+2,yy+511),fill=(151,158,154),width=4)
                d.line((xx,yy+511,xx+255,yy+511),fill=(115,125,123),width=5)
        name='curtain_wall_'+k+'.jpg';im.save(dest/name,quality=95)
        c.MATERIALS[idx].update(texture='textures/pbr/'+name,color=[.88,.93,.93,1],roughness=.14,metallic=.43)
    c.DETAIL_STATS={'tree_count':0,'leaf_cards':0,'branch_segments':0,'materials_source':'assets/cc0/manifest.json'}


def _branch(c,a,b,r0,r1,n=6):
    a=np.array(a);b=np.array(b);axis=b-a;length=np.linalg.norm(axis)
    if length<.001:return
    axis/=length;side=np.cross(axis,[0,1,0])
    if np.linalg.norm(side)<.01:side=np.cross(axis,[1,0,0])
    side/=np.linalg.norm(side);up=np.cross(axis,side)
    for i in range(n):
        u0=math.tau*i/n;u1=math.tau*(i+1)/n
        n0=side*math.cos(u0)+up*math.sin(u0);n1=side*math.cos(u1)+up*math.sin(u1)
        vs=[(a+n0*r0).tolist(),(a+n1*r0).tolist(),(b+n1*r1).tolist(),(b+n0*r1).tolist()]
        c.quad('TREE_camphor_branches',c.WOOD,vs,[[i/n,0],[(i+1)/n,0],[(i+1)/n,length/1.8],[i/n,length/1.8]])
        c.batch('TREE_camphor_branches',c.WOOD)['normals'][-4:]=[n0.tolist(),n1.tolist(),n1.tolist(),n0.tolist()]
    c.DETAIL_STATS['branch_segments']+=1


def _leaf(c,mat,center,width,height,azimuth,tilt):
    # The source is a UV atlas, not a photograph of a whole twig. The former
    # full-atlas cards exposed detached branch UV islands as green triangles.
    # Sample only a single photographed leaf, on leaf-shaped geometry.
    u=np.array([math.cos(azimuth),0,math.sin(azimuth)])
    v=np.array([-math.sin(azimuth)*math.sin(tilt),math.cos(tilt),math.cos(azimuth)*math.sin(tilt)])
    p=np.array(center)
    pixels=np.array([[60,61],[104,57],[157,87],[181,128],[125,135],[68,99]],float)
    uv=(pixels/[666,1024]).tolist()
    direction=np.array([.875,.484]);side_axis=np.array([-.484,.875])
    local=np.column_stack(((pixels-[120,96])@direction,(pixels-[120,96])@side_axis))
    local[:,0]=(local[:,0]-local[:,0].mean())/np.ptp(local[:,0]);local[:,1]=(local[:,1]-local[:,1].mean())/np.ptp(local[:,1])
    seed=int(abs(center[0]*7369+center[1]*1931+center[2]*937)*10000)
    rng=random.Random(seed)
    for k in range(8):
        local_angle=rng.random()*math.tau
        along=u*math.cos(local_angle)+v*math.sin(local_angle)
        across=-u*math.sin(local_angle)+v*math.cos(local_angle)
        normal=np.cross(u,v)
        # Irregular branch-tip sprays replace the former repeated fern rows.
        midpoint=p+u*rng.uniform(-.45,.45)*width+v*rng.uniform(-.42,.42)*height+normal*rng.uniform(-.16,.16)*width
        length=width*rng.uniform(.20,.32);breadth=length*rng.uniform(.52,.74)
        vs=[(midpoint+along*q[0]*length+across*q[1]*breadth+normal*.025*(1-abs(q[1])*2)).tolist() for q in local]
        # Two quads retain a rounded six-point leaf contour; eight smaller
        # leaves replace four oversized ones without changing any tree site.
        for ids in [[0,1,2,3],[0,3,4,5]]:
            leaf_vertices=[vs[i] for i in ids];t=[uv[i] for i in ids]
            c.quad('TREE_broadleaf_clusters',mat,leaf_vertices,t)
            c.quad('TREE_broadleaf_clusters',mat,leaf_vertices[::-1],t[::-1])
            c.DETAIL_STATS['leaf_cards']+=1


def detailed_tree(c,px,py,size=1):
    x,z=c.xy(px,py);seed=int(hashlib.sha256(f'{px:.3f},{py:.3f}'.encode()).hexdigest()[:10],16)
    rng=random.Random(seed);height=rng.uniform(8.5,13.5)*size;radius=height*rng.uniform(.28,.39)
    crown0=height*.43;trunk=(x,0,z);fork=(x+.18*size,crown0,z-.14*size)
    _branch(c,trunk,fork,.22*size,.13*size,9)
    for k in range(5):
        # Built courtyard photographs show soil-level root flares; the former
        # 0.75m spokes rising0.55m looked like exposed support legs.
        a=k*math.tau/5+rng.uniform(-.25,.25);start=(x+math.cos(a)*.31*size,.015,z+math.sin(a)*.31*size)
        _branch(c,start,(x,.16*size,z),.065*size,.16*size,5)
    for j in range(7):
        a=j*2.39996+rng.uniform(-.3,.3);lev=crown0+(j/6)*height*.28
        joint=(x+math.cos(a)*radius*.5,lev,z+math.sin(a)*radius*.5)
        _branch(c,fork,joint,.10*size,.043*size,6)
        for k in range(4):
            theta=a+(k-1.5)*.65;r=radius*rng.uniform(.65,1.04)
            tip=(x+math.cos(theta)*r,lev+rng.uniform(.05,.23)*height,z+math.sin(theta)*r)
            _branch(c,joint,tip,.041*size,.009*size,5)
            for leaf in range(4):
                stem=np.array(joint)+(np.array(tip)-joint)*rng.uniform(.45,1.1)
                p=stem+np.array([rng.uniform(-.7,.7)*size,rng.uniform(-.2,.85)*size,rng.uniform(-.7,.7)*size])
                _leaf(c,rng.choice(c.LEAF_DETAIL),p,rng.uniform(1.05,1.55)*size,rng.uniform(1.75,2.35)*size,rng.random()*math.tau,rng.uniform(-.85,.85))
    for k in range(8):
        center=[x+rng.uniform(-.7,.7)*size,height*rng.uniform(.70,.98),z+rng.uniform(-.7,.7)*size]
        _leaf(c,rng.choice(c.LEAF_DETAIL),center,1.4*size,2.1*size,rng.random()*math.tau,rng.uniform(-.8,.8))
    c.DETAIL_STATS['tree_count']+=1


def facade_details(c,name,x,z,w,d,height,floor_marks):
    """Recessed glazing, fine extruded mullions and four real shadow-casting frames."""
    prefix='CAMPUS_'+name+'_curtain_wall'
    for zz in [-d/2-.14,d/2+.14]:
        for xx in np.arange(-w/2+1.45,w/2-.6,1.45):
            c.box(prefix,c.METAL,x+float(xx),height/2,z+zz,.075,height-1,.22)
    for xx in [-w/2-.14,w/2+.14]:
        for zz in np.arange(-d/2+1.45,d/2-.6,1.45):
            c.box(prefix,c.METAL,x+xx,height/2,z+float(zz),.22,height-1,.075)
    if name.startswith(('academic_','north_research_')):
        # Deep white end frames and recessed soffits are conspicuous in HENN's
        # completed campus photographs. The steel window modules stay secondary.
        for xx in [-w/2+.5,w/2-.5]:
            c.box(prefix,c.WHITE,x+xx,height/2,z,1,height,d+1.3,tile=2)
        for yy in [.85,height-.65]:
            c.box(prefix,c.WHITE,x,yy,z,w,1.3,d+1.3,tile=2)
        for zz in [-d/2-.13,d/2+.13]:
            for yy in floor_marks:
                c.box(prefix,c.METAL,x,float(yy)+1.15,z+zz,w-.8,.055,.10)


def bank_details(c,loop):
    """Thin stone coping and retaining faces at the water edge."""
    for sign in [-1,1]:
        line=c.offset_path(loop,11.05*sign,True)
        c.ribbon('LAND_canal_stone_coping',c.STONE,line,.42,.075,True,tile=1.2)
        outer=c.offset_path(loop,11.2*sign,True)
        for i in range(len(line)):
            a,b=line[i],line[(i+1)%len(line)]
            c.quad('LAND_canal_retaining_stone',c.STONE,[[a[0],-.55,a[1]],[a[0],.06,a[1]],[b[0],.06,b[1]],[b[0],-.55,b[1]]],[[0,0],[0,.5],[np.linalg.norm(np.array(b)-a)/1.2,.5],[np.linalg.norm(np.array(b)-a)/1.2,0]])


def terrain_with_water_cutouts(c):
    """Remove terrain beneath every canal, so reflection/refraction sees a bed."""
    from shapely.geometry import Polygon, box
    from shapely.ops import unary_union
    from shapely import constrained_delaunay_triangles
    waters=[]
    for (name,_,_),mesh in list(c.BATCHES.items()):
        if not name.startswith('WATER_'):continue
        vs=mesh['vertices']
        for start in range(0,len(vs),4):
            poly=Polygon([(v[0],v[2]) for v in vs[start:start+4]])
            if not poly.is_valid:poly=poly.buffer(0)
            if not poly.is_empty:waters.append(poly)
    water=unary_union(waters).buffer(.12)
    terrain=box(-1100,-1050,1100,1050).difference(water)
    for name,geom,mat,y,tile in [('1GRASS_terrain',terrain,c.GRASS,-.015,4.5),('LAND_submerged_canal_bed',water,c.DARK,-1.85,3)]:
        for tri in constrained_delaunay_triangles(geom).geoms:
            pts=list(tri.exterior.coords)[:3]
            if not Polygon(pts).exterior.is_ccw:pts.reverse()
            pts=pts[::-1];verts=[[x,y,z] for x,z in pts]
            uv=[[x/tile,z/tile] for x,z in pts]
            c.quad(name,mat,verts+[verts[-1]],uv+[uv[-1]])


def southeast_footbridge(c):
    """Keep the drawn footbridge; lower its landward apron before the race road."""
    from interior_route import road_ribbon
    source=[(852,910,.14),(858,916,.63),(881,937,.63),(893,949,.130),(899,955,.130)]
    points=[]
    for (ax,az,ay),(bx,bz,by) in zip(source,source[1:]):
        a=np.array(c.xy(ax,az));b=np.array(c.xy(bx,bz));n=max(2,int(np.linalg.norm(b-a)))
        for t in np.linspace(0,1,n,endpoint=False):
            p=a+(b-a)*t;ease=t*t*(3-2*t)
            points.append([p[0],ay+(by-ay)*ease,p[1]])
    x,z=c.xy(source[-1][0],source[-1][1]);points.append([x,source[-1][2],z])
    road_ribbon(c,'1ROAD_southeast_footbridge',c.STONE,np.array(points),6,False,tile=2,cross=2)
    for i,(a,b) in enumerate(zip(points,points[1:])):
        delta=np.array(b)[[0,2]]-np.array(a)[[0,2]];delta/=np.linalg.norm(delta);side=np.array([-delta[1],delta[0]])*3
        for sign in [-1,1]:
            aa=np.array(a);bb=np.array(b);aa[[0,2]]+=sign*side;bb[[0,2]]+=sign*side
            lowa=aa.copy();lowb=bb.copy();lowa[1]-=.24;lowb[1]-=.24
            c.quad('LAND_southeast_bridge_fascia',c.CONCRETE,[lowa.tolist(),aa.tolist(),bb.tolist(),lowb.tolist()])
        # Railings end at the upper ramp, leaving an unobstructed road junction.
        display_y=a[2]/c.S+670
        if display_y>937:continue
        if i%3==0:
            for sign in [-1,1]:
                p=np.array(a);p[[0,2]]+=sign*side*.94
                c.box('LAND_southeast_bridge_posts',c.METAL,p[0],p[1]+.56,p[2],.06,1.12,.06)
        for sign in [-1,1]:
            aa=np.array(a);bb=np.array(b);aa[[0,2]]+=sign*side*.94;bb[[0,2]]+=sign*side*.94
            aa[1]+=.99;bb[1]+=.99
            _branch_name='LAND_southeast_bridge_handrail'
            length=np.linalg.norm(bb[[0,2]]-aa[[0,2]]);mid=(aa+bb)/2
            c.box(_branch_name,c.METAL,mid[0],mid[1],mid[2],length,.07,.065,math.atan2(bb[2]-aa[2],bb[0]-aa[0]))
