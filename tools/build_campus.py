#!/usr/bin/env python3
"""Reference-informed Yungu exterior reconstruction, reproducible mesh source.

Plan coordinates use the HENN masterplan displayed at 1888 x 1334 pixels.
These are manually interpreted architectural envelopes, NOT surveyed as-built data.
Output uses metres, X east, Y up, Z south. Campus reference photographs are not mapped as textures.
"""
import argparse, hashlib, json, math, random, struct, sys
import realism
import core_landscape
import detail_tower
import interior_route
import architecture_v3
import architecture_v4
import hydrology_v3
import groundscape_v5
import refinement_v6
from collections import defaultdict
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'model'
S = .9142
RNG = random.Random(20250906)
MATERIALS, BATCHES, LANDMARKS, ENVELOPES = [], {}, [], []
EXCLUSIONS = []
ACTIVE_LAYOUT = 'shared'

def xy(px, py): return ((px - 700) * S, (py - 670) * S)
def material(name, color, roughness=.75, metallic=0, texture=None):
    MATERIALS.append(dict(name=name, color=[*color, 1], roughness=roughness, metallic=metallic, **({'texture':texture} if texture else {})))
    return len(MATERIALS)-1

def texture_assets():
    dest=OUT/'textures'; dest.mkdir(parents=True,exist_ok=True)
    rng=np.random.default_rng(612)
    for name,base,amp in [('asphalt',(74,79,80),13),('grass',(94,119,64),20),('stone',(191,187,168),8),('water',(57,111,114),9),('concrete',(223,222,210),6)]:
        noise=rng.normal(0,amp,(512,512,1)); a=np.clip(np.array(base)[None,None,:]+noise,0,255).astype('uint8')
        im=Image.fromarray(a); d=ImageDraw.Draw(im)
        if name=='stone':
            for y in range(0,512,64):
                d.line((0,y,512,y),fill=(154,153,143),width=1)
                for x in range(0,512,128):d.line((x+(64 if y%128 else 0),y,x+(64 if y%128 else 0),y+64),fill=(163,160,148))
        if name=='water':
            for _ in range(260):
                x,y=rng.integers(0,512,2);d.line((int(x),int(y),int(x+18),int(y-2)),fill=(70,126,129),width=1)
        im.save(dest/f'{name}.png')
    for accent,col in [('blue',(112,156,169)),('red',(176,116,91)),('green',(159,172,111)),('neutral',(180,185,175))]:
        im=Image.new('RGB',(512,512),(212,212,203));d=ImageDraw.Draw(im)
        for row in range(4):
            for c in range(8):
                x,y=c*64,row*128
                shade=RNG.randint(-12,14)
                d.rectangle((x+4,y+9,x+59,y+112),fill=(max(0,47+shade),max(0,70+shade),max(0,78+shade)))
                d.rectangle((x+7,y+11,x+32,y+71),fill=(83+shade,112+shade,123+shade))
                d.line((x+33,y+9,x+33,y+111),fill=(184,188,180),width=2)
                d.rectangle((x+4,y+84,x+59,y+90),fill=col)
                d.line((x,y+118,x+64,y+118),fill=(230,229,217),width=5)
        im.save(dest/f'facade_{accent}.png')
    im=Image.new('RGB',(1024,256),(22,48,45));d=ImageDraw.Draw(im)
    fonts=['/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf','/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf']
    font=next((ImageFont.truetype(p,65) for p in fonts if Path(p).exists()),ImageFont.load_default())
    d.text((36,48),'WESTLAKE  |  YUNGU',font=font,fill=(242,236,212))
    d.text((40,153),'CAMPUS CIRCUIT',font=ImageFont.truetype(font.path,36) if hasattr(font,'path') else font,fill=(184,202,179))
    im.save(dest/'sign.png')

def batch(name,mat,layout='shared'):
    if layout=='shared':layout=ACTIVE_LAYOUT
    key=(name,mat,layout)
    if key not in BATCHES:BATCHES[key]=dict(name=name+'__'+MATERIALS[mat]['name']+('_campus' if layout=='campus' else ''),material=mat,vertices=[],normals=[],uvs=[],indices=[],layout=layout)
    return BATCHES[key]

def quad(name,mat,verts,uv=None,layout='shared'):
    b=batch(name,mat,layout); k=len(b['vertices'])
    a=np.array(verts[1])-verts[0];c=np.array(verts[2])-verts[0];n=np.cross(a,c);norm=np.linalg.norm(n)
    if norm<1e-10:return
    n=(n/norm).tolist()
    b['vertices'].extend(verts);b['normals'].extend([n]*4);b['uvs'].extend(uv or [[0,0],[0,1],[1,1],[1,0]])
    b['indices'].extend([k,k+1,k+2,k,k+2,k+3])

def box(name,mat,x,y,z,w,h,d,angle=0,layout='shared',tile=1):
    cs,sn=math.cos(angle),math.sin(angle)
    ps=[]
    for a,b,c in [(-1,-1,-1),(-1,-1,1),(1,-1,1),(1,-1,-1),(-1,1,-1),(-1,1,1),(1,1,1),(1,1,-1)]:
        u,v=a*w/2,c*d/2;ps.append([x+u*cs-v*sn,y+b*h/2,z+u*sn+v*cs])
    for ids,uu,vv in [([4,5,6,7],w,d),([0,3,2,1],w,d),([0,1,5,4],d,h),([3,7,6,2],d,h),([1,2,6,5],w,h),([0,4,7,3],h,w)]:
        quad(name,mat,[ps[i] for i in ids],[[0,0],[uu/tile,0],[uu/tile,vv/tile],[0,vv/tile]],layout)

def plane(name,mat,x,z,w,d,y=.01,tile=8,layout='shared'):
    quad(name,mat,[[x-w/2,y,z-d/2],[x-w/2,y,z+d/2],[x+w/2,y,z+d/2],[x+w/2,y,z-d/2]],[[0,0],[0,d/tile],[w/tile,d/tile],[w/tile,0]],layout)

def ribbon(name,mat,points,width,y=.08,closed=False,tile=8,layout='shared',cross=1):
    p=np.array(points,float)
    if name.startswith(('1ROAD','1PIT','WATER')):
        EXCLUSIONS.append((p.copy(),width/2+4))
    if closed and np.linalg.norm(p[0]-p[-1])<.01:p=p[:-1]
    n=len(p);s=0
    for i in range(n if closed else n-1):
        j=(i+1)%n
        def side(k):
            delta=p[(k+1)%n]-p[(k-1)%n] if closed or 0<k<n-1 else p[min(k+1,n-1)]-p[max(k-1,0)]
            delta/=np.linalg.norm(delta);return np.array([-delta[1],delta[0]])
        a,b=side(i)*width/2,side(j)*width/2;l=np.linalg.norm(p[j]-p[i])
        for strip in range(cross):
            f0=-1+2*strip/cross; f1=-1+2*(strip+1)/cross
            v=[p[i]+a*f1,p[j]+b*f1,p[j]+b*f0,p[i]+a*f0]
            quad(name,mat,[[v0[0],y,v0[1]] for v0 in v],[[s/tile,strip/cross],[ (s+l)/tile,strip/cross],[(s+l)/tile,(strip+1)/cross],[s/tile,(strip+1)/cross]],layout)
        s+=l

def spline(coords,closed=False,step=2):
    # Centripetal parameterisation prevents loops when adjacent control spans differ.
    p=np.array(coords,float);res=[];n=len(p)
    for i in range(n if closed else n-1):
        p1=p[i];p2=p[(i+1)%n]
        p0=p[(i-1)%n] if closed or i>0 else 2*p1-p2
        p3=p[(i+2)%n] if closed or i+2<n else 2*p2-p1
        t0=0.;t1=t0+max(.001,np.linalg.norm(p1-p0)**.5);t2=t1+max(.001,np.linalg.norm(p2-p1)**.5);t3=t2+max(.001,np.linalg.norm(p3-p2)**.5)
        count=max(3,int(np.linalg.norm(p2-p1)/step))
        for t in np.linspace(t1,t2,count,endpoint=False):
            a1=(t1-t)/(t1-t0)*p0+(t-t0)/(t1-t0)*p1
            a2=(t2-t)/(t2-t1)*p1+(t-t1)/(t2-t1)*p2
            a3=(t3-t)/(t3-t2)*p2+(t-t2)/(t3-t2)*p3
            b1=(t2-t)/(t2-t0)*a1+(t-t0)/(t2-t0)*a2
            b2=(t3-t)/(t3-t1)*a2+(t-t1)/(t3-t1)*a3
            res.append(((t2-t)/(t2-t1)*b1+(t-t1)/(t2-t1)*b2).tolist())
    if not closed:res.append(p[-1].tolist())
    return res

def path_pixels(coords,closed=False):return spline([xy(*p) for p in coords],closed)

def cylinder(name,mat,x,y,z,r,h,r2=None,n=48,layout='shared'):
    r2=r if r2 is None else r2
    for i in range(n):
        a=i*2*math.pi/n;b=(i+1)*2*math.pi/n
        v=[[x+r*math.cos(a),y,z+r*math.sin(a)],[x+r2*math.cos(a),y+h,z+r2*math.sin(a)],[x+r2*math.cos(b),y+h,z+r2*math.sin(b)],[x+r*math.cos(b),y,z+r*math.sin(b)]]
        quad(name,mat,v,layout=layout)
        quad(name,mat,[[x,y+h,z],v[2],v[1],[x,y+h,z]],layout=layout)

def sphere(name,mat,x,y,z,r,stretch=1,n=9,rings=5):
    for i in range(rings):
        a=-math.pi/2+i*math.pi/rings;b=-math.pi/2+(i+1)*math.pi/rings
        for j in range(n):
            u=j*math.tau/n;v=(j+1)*math.tau/n
            vs=[[x+r*math.cos(p)*math.cos(t),y+r*math.sin(p)*stretch,z+r*math.cos(p)*math.sin(t)] for p,t in [(a,u),(b,u),(b,v),(a,v)]]
            before=len(batch(name,mat)['vertices'])
            quad(name,mat,vs)
            if len(batch(name,mat)['vertices'])>before:
                ns=np.array(vs)-[x,y,z];ns[:,1]/=stretch*stretch;ns/=np.linalg.norm(ns,axis=1)[:,None]
                batch(name,mat)['normals'][-4:]=ns.tolist()

def panel_between(name,mat,a,b,height,thick=.2,y=0,layout='shared'):
    x,z=(np.array(a)+b)/2;delta=np.array(b)-a
    box(name,mat,x,y+height/2,z,float(np.linalg.norm(delta)),height,thick,math.atan2(delta[1],delta[0]),layout)

def tree(px,py,size=1):
    c=sys.modules[__name__]
    with groundscape_v5.layout(c,groundscape_v5.tree_layout(c,px,py)):
        realism.detailed_tree(c,px,py,size)

def label(name,px,py,height,kind):
    x,z=xy(px,py);LANDMARKS.append(dict(name=name,label=name,position=[x,height,z],kind=kind))

def building(name,px,py,pw,pd,height=24,accent='blue',floors=None,collide=True,detail=True):
    x,z=xy(px,py);w,d=pw*S,pd*S;prefix='CAMPUS_'+name
    ENVELOPES.append((x,z,w+4,d+4))
    if collide:box('1WALL_'+name,CONCRETE,x,height/2,z,w,height,d,tile=8)
    else:box(prefix,CONCRETE,x,height/2,z,w,height,d,tile=8)
    f=FACADE[accent]
    # Separate correctly oriented facade planes; texture module is 8 bays x 4 floors.
    ww,dd=w-.8,d-.8;hh=height-2
    is_lab=name.startswith(('academic_','north_research_'))
    floor_marks=[v for v in [7.2,12.4,17.6,22.8] if v<height] if is_lab else np.arange(4,height,3.8)
    facade_period=22.8 if is_lab else 14.8
    if name.startswith('administration_'):
        floor_marks=[6.4,10.6,14.8,19.0]
        facade_period=height
    for verts,width in [([[x-ww/2,1,z+d/2+.04],[x+ww/2,1,z+d/2+.04],[x+ww/2,height-1,z+d/2+.04],[x-ww/2,height-1,z+d/2+.04]],ww),
                        ([[x+ww/2,1,z-d/2-.04],[x-ww/2,1,z-d/2-.04],[x-ww/2,height-1,z-d/2-.04],[x+ww/2,height-1,z-d/2-.04]],ww),
                        ([[x+w/2+.04,1,z+dd/2],[x+w/2+.04,1,z-dd/2],[x+w/2+.04,height-1,z-dd/2],[x+w/2+.04,height-1,z+dd/2]],dd),
                        ([[x-w/2-.04,1,z-dd/2],[x-w/2-.04,1,z+dd/2],[x-w/2-.04,height-1,z+dd/2],[x-w/2-.04,height-1,z-dd/2]],dd)]:
        quad(prefix,f,verts,[[0,hh/facade_period],[width/23.2,hh/facade_period],[width/23.2,0],[0,0]])
    plane(prefix,ROOF,x,z,w-2,d-2,height+.03,tile=1.8)
    for zz in [-d/2,d/2]:
        box(prefix,WHITE,x,height+.6,z+zz,w+1,1.2,1)
        for yy in floor_marks:box(prefix,WHITE,x,float(yy),z+zz+.1,w+.4,.28,.42)
        for xx in np.arange(-w/2,w/2+1,6):box(prefix,WHITE,x+float(xx),height/2,z+zz,.38,height,1)
    for xx in [-w/2,w/2]:
        box(prefix,WHITE,x+xx,height+.6,z,1,1.2,d+1)
        for yy in floor_marks:box(prefix,WHITE,x+xx,float(yy),z,.42,.28,d)
    realism.facade_details(sys.modules[__name__],name,x,z,w,d,height,floor_marks)
    if detail:
        # Real geometric rooftop plant and louvres; repeated modules are inferred.
        for xx in np.arange(-w/2+5,w/2-2,9):
            for zz in np.arange(-d/2+4,d/2-2,8):
                box(prefix,HVAC,x+float(xx),height+.8,z+float(zz),3.8,1.5,2.9)
                cylinder(prefix,DARK,x+float(xx),height+1.57,z+float(zz),.92,.12,n=12)
        for zz in np.arange(-d/2+2,d/2-1,3):box(prefix,METAL,x,height+2,z+float(zz),max(1,w-3),.11,.12)
        for xx in np.arange(-w/2+2,w/2-1,5):box(prefix,METAL,x+float(xx),height+2,z,.12,.12,max(1,d-3))

def grounds():
    # Drainage centreline from HENN plan; bank geometry and CC0 microstructure.
    water=path_pixels([(558,86),(534,168),(505,237),(563,286),(705,318),(844,342),(928,398),(978,478),(1040,565),(1128,616),(1251,625)],False)
    ribbon('WATER_north_canal',WATER,water,22,-.14)
    loop=path_pixels([(476,355),(454,410),(408,454),(388,529),(351,595),(359,704),(360,784),(414,883),(463,928),(563,950),(603,1008),(732,1028),(798,960),(839,927),(925,895),(991,856),(1019,757),(1012,664),(1018,590),(980,538),(947,492),(918,428),(855,398),(789,379),(693,364),(596,351),(529,349)],True)
    for side in [-1,1]:
        ribbon('LAND_water_banks',STONE,offset_path(loop,12.9*side,True),3.8,.015,True)
    ribbon('WATER_campus_loop',WATER,loop,22,-.14,True,tile=8)
    realism.bank_details(sys.modules[__name__],loop)
    ribbon('WATER_south_east',WATER,path_pixels([(824,961),(921,992),(1064,1027),(1139,1035),(1256,1005)]),22,-.14)
    ribbon('WATER_north_west',WATER,path_pixels([(70,225),(169,234),(297,224),(412,245),(508,276)]),24,-.14)
    # Main roads, campus service roads and approach; ordinary boundary roads are independent of the new interior route.
    route_px=[[695, 1240], [460, 1240], [204, 1240], [170, 1233], [151, 1208], [149, 977], [149, 735], [147, 515], [147, 294], [150, 153], [150, 120], [158, 106], [171, 101], [190, 101], [220, 101], [280, 95], [350, 95], [411, 96], [530, 108], [648, 119], [766, 134], [881, 152], [1081, 190], [1221, 216], [1255, 230], [1272, 257], [1272, 491], [1270, 718], [1270, 960], [1270, 1189], [1260, 1220], [1237, 1240], [1038, 1240], [818, 1240]]
    route=path_pixels(route_px,True)
    ribbon('LAND_outer_sidewalk',STONE,route,20,.015,True)
    ribbon('1ROAD_boundary_access',ASPHALT,route,12,.09,True,cross=4)
    # Road markings are flush visual only and do not form collision steps.
    for offset in [-5.35,5.35]:
        edges=offset_path(route,offset,True);ribbon('ROAD_edge_lines',LINE,edges,.14,.102,True)
    for i in range(0,len(route)-3,7):ribbon('ROAD_center_dash',LINE,route[i:i+3],.12,.104)
    roads=[[(168,606),(350,609),(398,613),(472,610)],[(164,806),(374,806),(403,792)],[(165,1091),(388,1091),(505,1090)],[(401,115),(403,301),(400,490)],[(462,507),(602,507),(680,495),(882,488),(1079,478),(1250,478)],[(684,129),(681,310),(681,509)],[(875,174),(883,328),(884,519)],[(1094,227),(1094,441),(1100,572)],[(842,653),(996,652),(1100,658),(1250,672)],[(1100,677),(1095,805),(1097,956)],[(813,957),(927,979),(955,1023),(958,1216)],[(511,1217),(508,1120),(511,979)],[(602,1204),(606,1082),(606,965)],[(751,1210),(750,1075),(752,950)]]
    for i,coords in enumerate(roads):
        ps=path_pixels(coords);ribbon('LAND_service_paving',STONE,ps,13,.022);ribbon('1ROAD_access',ASPHALT,ps,7,.095,cross=2)
    # South entrance, ceremonial axis and two administration buildings.
    for px,py,pw,pd in [(681,1090,151,73),(681,1180,127,63),(681,1023,130,84),(681,469,78,105)]:
        x,z=xy(px,py);plane('LAND_north_forecourt_underlay' if py==469 else 'LAND_plaza',STONE,x,z,pw*S,pd*S,.04 if py==469 else .12)
    for py in [1063,1075,1087,1099,1111]:
        x,z=xy(681,py);plane('LAND_plaza_inlay',WHITE,x,z,115*S,1,.128)
    for px in [626,737]:
        for py in [1069,1103]:
            x,z=xy(px,py);plane('LAND_sunken_garden',GRASS,x,z,19,16,.15)
    # Narrow footbridges are deliberately excluded from the racing route.
    bridges=[((381,496),(451,496)),((322,611),(406,611)),((340,804),(410,804)),((438,918),(471,965)),((582,968),(623,968)),((737,970),(777,970)),((852,910),(899,955)),((962,836),(1012,864)),((995,704),(1047,704)),((963,562),(1020,540)),((875,365),(875,420)),((575,324),(575,386))]
    for a,b in bridges:
        if a==(852,910):
            realism.southeast_footbridge(sys.modules[__name__]);continue
        # Restore the actual narrow crossings in the campus. Temporary wider
        # drive decks replace them only when an event layout is selected.
        if a in [(582,968),(963,562),(737,970)]:
            with groundscape_v5.layout(sys.modules[__name__],'campus'):
                aa,bb=xy(*a),xy(*b)
                panel_between('1ROAD_CAMPUS_restored_bridge_'+str(a[0]),STONE,aa,bb,.38,6,y=-.26)
                delta=np.array(bb)-aa;length=np.linalg.norm(delta);delta/=length
                side=np.array([-delta[1],delta[0]])*2.85
                for ss in [-1,1]:
                    panel_between('LAND_CAMPUS_restored_bridge_rail',METAL,np.array(aa)+side*ss,np.array(bb)+side*ss,.06,.055,y=1.15)
                    for t in np.arange(0,length,1.8):
                        x,z=np.array(aa)+delta*t+side*ss
                        cylinder('LAND_CAMPUS_restored_bridge_posts',METAL,float(x),.12,float(z),.025,1.1,n=8)
                for t in [.23,.77]:
                    x,z=np.array(aa)+delta*(length*t)
                    box('LAND_CAMPUS_restored_bridge_pier',CONCRETE,float(x),-2.6,float(z),1.0,4.68,4.8,math.atan2(delta[1],delta[0]))
            continue
        aa,bb=xy(*a),xy(*b);panel_between('LAND_bridge_decks',STONE,aa,bb,.5,6,y=.13)
        delta=np.array(bb)-aa;delta/=np.linalg.norm(delta);side=np.array([-delta[1],delta[0]])*2.8
        for ss in [-1,1]:panel_between('LAND_bridge_railings',METAL,np.array(aa)+side*ss,np.array(bb)+side*ss,.15,.1,y=1.3)
    return route

def offset_path(points,offset,closed=False):
    p=np.array(points);out=[]
    for i in range(len(p)):
        a=p[(i+1)%len(p)]-p[(i-1)%len(p)] if closed else p[min(i+1,len(p)-1)]-p[max(0,i-1)]
        a/=np.linalg.norm(a);out.append((p[i]+offset*np.array([-a[1],a[0]])).tolist())
    return out

def academic_core():
    architecture_v3.build_ring(sys.modules[__name__])
    bars=json.loads((ROOT/'references/v2/core/academic_bar_envelopes.json').read_text())
    for row in bars['entries']:
        architecture_v3.build_research_bar(sys.modules[__name__],row)
    label('教学科研组团',506,694,31,'academic')
    architecture_v3.build_auditorium(sys.modules[__name__])
    detail_tower.build_library(sys.modules[__name__])
    # Buildings north of the opening and stepped courtyards.
    for i,(px,py,pw,pd,h) in enumerate([(730,453,22,89,28),(803,443,98,25,28),(791,493,46,34,20),(907,544,79,22,26),(872,574,22,41,22),(930,601,87,36,24),(467,562,60,29,20),(449,353,39,70,22),(472,333,23,27,22)]):building(f'north_research_{i}',px,py,pw,pd,h,'blue')
    architecture_v4.build_public_pair(sys.modules[__name__])
    label('南门广场',681,1120,12,'entrance')
    architecture_v3.build_exchange(sys.modules[__name__])
    architecture_v3.build_south_gate(sys.modules[__name__])

def residential():
    # Western postgraduate / faculty housing: manually placed rows match the plan's rhythm.
    rows=[(284,[201,309]),(322,[255,368]),(358,[201]),(399,[277,354]),(429,[202]),(494,[203,295]),(562,[211,294]),(831,[211,310]),(886,[371]),(909,[212]),(949,[376]),(960,[297]),(988,[216]),(1046,[295]),(1066,[214]),(1075,[440]),(1149,[219,408]),(1181,[282]),(1198,[375]),(1207,[210])]
    for j,(py,pxs) in enumerate(rows):
        for i,px in enumerate(pxs):
            w=52 if px<260 else 55;h=35 if py<590 else RNG.choice([29,32,36])
            building(f'housing_{j:02}_{i}',px,py,w,16,h,'neutral',detail=False)
            for xx in [-w*.3,w*.3]:building(f'housing_core_{j:02}_{i}_{xx}',px+xx,py+3,8,22,h+1,'neutral',detail=False)
    # Low apartment courtyards, west of the central academic island.
    for j,py in enumerate([658,696,731,766]):
        for i,px in enumerate([198,236,276,316]):
            if (i+j)%5==0:continue
            building(f'garden_residence_{j}_{i}',px,py,25,14,18,'neutral',detail=False)
            building(f'garden_residence_wing_{j}_{i}',px-7,py+6,9,18,18,'neutral',detail=False)
    label('生活区与研究生公寓',281,923,42,'residential')
    # Four residential colleges in the NE: open courtyards, individual accents.
    for j,(cx,cy,col) in enumerate([(1161,279,'neutral'),(1189,351,'blue'),(1160,448,'green'),(1190,523,'red')]):
        for i,(ox,oz,w,d) in enumerate([(0,-33,88,16),(-36,0,16,66),(0,33,88,16),(36,-15,16,37)]):building(f'college_{j}_{i}',cx+ox,cy+oz,w,d,22 if i!=1 else 25,col,detail=False)
        x,z=xy(cx,cy);plane('LAND_college_courtyards',STONE,x,z,50,38,.02)
    label('本科生书院',1173,450,32,'residential')
    for i,(px,py,pw,pd,h) in enumerate([(197,127,43,14,26),(197,183,43,13,26),(292,149,33,39,33),(380,133,52,27,25),(380,178,52,22,25),(459,158,36,45,22),(617,162,45,27,23),(611,244,43,42,24),(756,161,55,26,26),(752,244,42,42,25),(836,177,54,24,21),(949,214,80,33,26),(982,249,20,50,26),(952,286,86,22,26),(1030,353,53,60,25),(1066,378,32,51,24)]):building(f'north_campus_{i}',px,py,pw,pd,h,'neutral',detail=False)
    for i,rect in enumerate(architecture_v4.spec()['canteens']['builder_rects']):architecture_v4.build_canteen(sys.modules[__name__],i,rect)
    for i,(px,py,w,d) in enumerate([(364,1062,23,52),(304,1110,64,27),(385,477,23,17),(286,445,31,26)],2):building(f'service_{i}',px,py,w,d,14,'neutral',detail=False)

def sports():
    building('gymnasium',1162,732,126,77,22,'neutral')
    x,z=xy(1162,732);box('CAMPUS_gym_roof',WHITE,x,23,z,130*S,2,81*S)
    label('体育馆与田径场',1165,849,30,'sports')
    for cx,cy,scale in [(1180,889,1),(1018,1141,.52)]:
        x,z=xy(cx,cy)
        def oval(r):
            arr=[]
            for a in np.linspace(0,math.pi,60):arr.append([x+r*math.cos(a),z+44*S*scale+r*math.sin(a)])
            for a in np.linspace(math.pi,math.tau,60):arr.append([x+r*math.cos(a),z-44*S*scale+r*math.sin(a)])
            return arr
        r=47*S*scale
        ribbon('LAND_athletics_track',TERRACOTTA,oval(r),13*scale,.13,True)
        for rr in np.linspace(r-6*scale,r+6*scale,7):ribbon('LAND_running_lane_lines',LINE,oval(rr),.09,.14,True)
        plane('LAND_football_pitch',PITCH,x,z,68*S*scale,134*S*scale,.145)
        for k in range(10):plane('LAND_pitch_mowing',PITCH2 if k%2 else PITCH,x,z+(k-4.5)*11*S*scale,65*S*scale,11*S*scale,.151)
        for ww,dd in [(63,105),(36,16)]:
            for zz in ([0] if dd==105 else [-44,44]):
                ps=[[x-ww*S*scale/2,z+(zz-dd/2)*S*scale],[x+ww*S*scale/2,z+(zz-dd/2)*S*scale],[x+ww*S*scale/2,z+(zz+dd/2)*S*scale],[x-ww*S*scale/2,z+(zz+dd/2)*S*scale]]
                ribbon('LAND_pitch_white_lines',LINE,ps,.12,.16,True)
        circle=[[x+9.15*scale*math.cos(a),z+9.15*scale*math.sin(a)] for a in np.linspace(0,math.tau,80,endpoint=False)]
        ribbon('LAND_pitch_white_lines',LINE,circle,.12,.16,True)
        ribbon('LAND_pitch_white_lines',LINE,[[x-28*scale,z],[x+28*scale,z]],.12,.16)
        for zz in [-52.5,52.5]:
            for xx in [-3.66,3.66]:box('LAND_goalposts',WHITE,x+xx*scale,1.22*scale,z+zz*S*scale,.1,2.44*scale,.1)
            box('LAND_goalposts',WHITE,x,2.44*scale,z+zz*S*scale,7.32*scale,.1,.1)
    for cx,cy in [(1023,910),(1060,912),(1023,956),(1060,956),(298,885),(357,1005),(848,1081)]:
        x,z=xy(cx,cy);plane('LAND_courts',TERRACOTTA,x,z,22,32,.15)
        for w,d in [(18,28),(8,16)]:ribbon('LAND_court_lines',LINE,[[x-w/2,z-d/2],[x+w/2,z-d/2],[x+w/2,z+d/2],[x-w/2,z+d/2]],.09,.16,True)
        panel_between('LAND_court_net',METAL,[x-10,z],[x+10,z],.9,.05,y=.17)
    for i,(px,py,w,d) in enumerate([(1095,1122,29,40),(1144,1113,43,21),(1204,1098,54,14),(1207,1135,57,14),(1207,1172,57,14),(1095,1169,36,15)]):building(f'sports_service_{i}',px,py,w,d,14,'neutral',detail=False)

def landscape(route):
    # Rows of mature street trees, deliberately kept clear of the driven corridor.
    for offset in [-15,15]:
        row=offset_path(route,offset,True)
        for i in range(0,len(row),7):
            x,z=row[i];tree(x/S+700,z/S+670,.8)
    count=0
    ex_points=np.concatenate([p[::3] for p,w in EXCLUSIONS]);ex_width=np.concatenate([np.full(len(p[::3]),w+1) for p,w in EXCLUSIONS])
    for _ in range(5800):
        px,py=RNG.uniform(179,1230),RNG.uniform(122,1201);x,z=xy(px,py)
        if any(abs(x-bx)<w/2+4 and abs(z-bz)<d/2+4 for bx,bz,w,d in ENVELOPES):continue
        if core_landscape.inside_traced_domain(px,py):continue
        if 535<px<845 and 536<py<833:continue
        if 982<px<1233 and 782<py<997:continue
        if 954<px<1240 and 1080<py<1204:continue
        if 528<px<807 and 971<py<1205:continue
        if abs(px-681)<20 and py<534:continue
        if abs(py-507)<15 or abs(py-654)<14 or abs(py-609)<13 or abs(px-402)<12:continue
        # Thin scattering; rendered trees represent landscape character, not exact tree inventories.
        if RNG.random()<.59:continue
        if np.any(np.linalg.norm(ex_points-[x,z],axis=1)<ex_width):continue
        if hydrology_v3.excludes_tree(x,z):continue
        if groundscape_v5.excludes_scatter(x,z):continue
        tree(px,py,RNG.uniform(.65,1.1));count+=1
    # Peripheral green belt, without invented building masses obscuring the campus.
    for _ in range(350):
        px,py=RNG.uniform(50,1345),RNG.uniform(55,1290)
        if 127<px<1280 and 83<py<1250:continue
        if hydrology_v3.excludes_tree(*xy(px,py)):continue
        tree(px,py,1.2)
    lamp_row=offset_path(route,8.1,True)
    for i in range(0,len(route),18):
        x,z=lamp_row[i]
        cylinder('LAND_street_lights',METAL,x,0,z,.13,7.5,n=6)
        box('LAND_street_lights',METAL,x+1,7.5,z,2.2,.15,.18)
        box('LAND_street_lamp_lenses',WHITE,x+1.7,7.4,z,.7,.08,.4)

def write_glb(meshes,path):
    data=bytearray();views=[];acc=[]
    def buffer(a,ctype,typ,target=None):
        while len(data)%4:data.append(0)
        a=np.asarray(a,dtype={5126:'<f4',5125:'<u4'}[ctype]);start=len(data);data.extend(a.tobytes())
        view={'buffer':0,'byteOffset':start,'byteLength':a.nbytes}
        if target:view['target']=target
        views.append(view)
        ob={'bufferView':len(views)-1,'componentType':ctype,'count':len(a),'type':typ}
        if typ=='VEC3':ob['min']=a.min(axis=0).tolist();ob['max']=a.max(axis=0).tolist()
        acc.append(ob);return len(acc)-1
    mats=[];images=[];textures=[];image_cache={}
    def texture_index(relative):
        if relative in image_cache:return image_cache[relative]
        source=OUT/relative;blob=source.read_bytes()
        while len(data)%4:data.append(0)
        views.append({'buffer':0,'byteOffset':len(data),'byteLength':len(blob)});data.extend(blob)
        images.append({'bufferView':len(views)-1,'mimeType':'image/jpeg' if source.suffix.lower() in ['.jpg','.jpeg'] else 'image/png'})
        textures.append({'source':len(images)-1,'sampler':0});index=len(textures)-1
        image_cache[relative]=index;return index
    material_map={old:new for new,old in enumerate(sorted({m['material'] for m in meshes}))}
    for old in material_map:
        m=MATERIALS[old]
        pbr={'baseColorFactor':m['color'],'metallicFactor':m['metallic'],'roughnessFactor':m['roughness']}
        if m.get('texture'):pbr['baseColorTexture']={'index':texture_index(m['texture'])}
        out={'name':m['name'],'pbrMetallicRoughness':pbr,'doubleSided':m.get('double_sided',False)}
        if m.get('normal_texture'):out['normalTexture']={'index':texture_index(m['normal_texture']),'scale':m.get('normal_scale',1)}
        if m.get('orm_texture'):
            index=texture_index(m['orm_texture']);pbr['metallicRoughnessTexture']={'index':index}
            out['occlusionTexture']={'index':index,'strength':m.get('occlusion_strength',.75)}
        if m.get('alpha_mode'):
            out['alphaMode']=m['alpha_mode']
            if m['alpha_mode']=='MASK':out['alphaCutoff']=m.get('alpha_cutoff',.5)
        mats.append(out)
    gm=[];nodes=[]
    for m in meshes:
        at={'POSITION':buffer(m['vertices'],5126,'VEC3',34962),'NORMAL':buffer(m['normals'],5126,'VEC3',34962),'TEXCOORD_0':buffer(m['uvs'],5126,'VEC2',34962)}
        idx=buffer(m['indices'],5125,'SCALAR',34963)
        gm.append({'name':m['name'],'primitives':[{'attributes':at,'indices':idx,'material':material_map[m['material']]}]})
        nodes.append({'name':m['name'],'mesh':len(gm)-1,'extras':{'layout':m['layout']}})
    gltf={'asset':{'version':'2.0','generator':'Yungu drawing-traced reconstruction v0.6'},'scene':0,'scenes':[{'nodes':list(range(len(nodes)))}],'nodes':nodes,'meshes':gm,'materials':mats,'textures':textures,'images':images,'samplers':[{'magFilter':9729,'minFilter':9987,'wrapS':10497,'wrapT':10497}],'buffers':[{'byteLength':len(data)}],'bufferViews':views,'accessors':acc}
    j=json.dumps(gltf,separators=(',',':'),ensure_ascii=False).encode();j+=b' '*((-len(j))%4);data+=b'\0'*((-len(data))%4)
    path.write_bytes(struct.pack('<4sII',b'glTF',2,12+8+len(j)+8+len(data))+struct.pack('<II',len(j),0x4e4f534a)+j+struct.pack('<II',len(data),0x004e4942)+data)

def main():
    global WHITE,CONCRETE,GLASS,ROOF,METAL,HVAC,DARK,WOOD,GRASS,STONE,WATER,ASPHALT,LINE,TERRACOTTA,PITCH,PITCH2,RED,RACE_GREEN,FACADE,LEAVES
    OUT.mkdir(parents=True,exist_ok=True);texture_assets()
    WHITE=material('warm_white',(.88,.88,.83));CONCRETE=material('precast_concrete',(1,1,1),texture='textures/concrete.png')
    GLASS=material('blue_grey_glass',(.20,.32,.37),.23,.4);ROOF=material('roof_gravel',(.40,.44,.42))
    METAL=material('anodised_metal',(.55,.59,.58),.35,.6);HVAC=material('plant_equipment',(.60,.63,.61),.6,.3)
    DARK=material('charcoal',(.12,.16,.17));WOOD=material('timber',(.27,.21,.13));GRASS=material('lawn',(1,1,1),texture='textures/grass.png')
    STONE=material('paving',(1,1,1),texture='textures/stone.png');WATER=material('canal',(1,1,1),.19,.36,texture='textures/water.png')
    ASPHALT=material('asphalt',(1,1,1),texture='textures/asphalt.png');LINE=material('road_paint',(.91,.89,.79))
    TERRACOTTA=material('sports_surface',(.50,.23,.17));PITCH=material('pitch_green',(.21,.38,.20));PITCH2=material('pitch_light',(.29,.46,.23))
    RED=material('kerb_red',(.68,.20,.12));RACE_GREEN=material('race_westlake_green',(.07,.20,.17))
    FACADE={k:material('facade_'+k,(1,1,1),.52,.12,texture=f'textures/facade_{k}.png') for k in ['blue','red','green','neutral']}
    LEAVES=[material('foliage_'+str(i),v) for i,v in enumerate([(.18,.31,.13),(.26,.38,.16),(.32,.43,.20),(.20,.35,.21),(.39,.45,.21)])]
    realism.install_materials(sys.modules[__name__])
    refinement_v6.install(sys.modules[__name__])
    groundscape_v5.init(sys.modules[__name__])
    print('Building roads and landscape foundation',flush=True);boundary_route=grounds()
    print('Building academic core and architecture',flush=True);academic_core();residential();sports()
    print('Tracing core gardens and fixed tree positions',flush=True);core_report=core_landscape.build_core_landscape(sys.modules[__name__])
    print('Reconstructing campus forecourt, water stairs and ground detail',flush=True);groundscape_v5.build(sys.modules[__name__])
    print('Excavating water and engineering-datum banks',flush=True);hydrology_v3.build(sys.modules[__name__])
    print('Building botanical landscape detail',flush=True);landscape(boundary_route)
    print('Building optional interior circuit after the complete campus',flush=True);route_metadata=interior_route.build_interior_route(sys.modules[__name__])
    groundscape_v5.finalize_event_surfaces(sys.modules[__name__])
    refinement_v6.finish(sys.modules[__name__])
    meshes=[]
    for m in BATCHES.values():
        # Quad-wise splitting preserves <65k vertices for AC index buffers.
        for start in range(0,len(m['vertices']),60000):
            end=min(start+60000,len(m['vertices']));ind=[j-start for j in m['indices'][(start//4)*6:(end//4)*6]]
            meshes.append({**m,'name':m['name']+(f'_{start//60000}' if start else ''),'vertices':m['vertices'][start:end],'normals':m['normals'][start:end],'uvs':m['uvs'][start:end],'indices':ind})
    quantized_winding_repairs=0
    for mesh in meshes:
        # Both GLB and KN5 store float32. Validate the actual serialized vertices:
        # very thin GIS shore triangles may reverse when metre coordinates round.
        v=np.asarray(mesh['vertices'],dtype=np.float32).astype(np.float64)
        mesh['vertices']=v.tolist()
        ind=np.asarray(mesh['indices'],dtype=np.int64).reshape(-1,3)
        fn=np.cross(v[ind[:,1]]-v[ind[:,0]],v[ind[:,2]]-v[ind[:,0]])
        valid=np.linalg.norm(fn,axis=1)>1e-8
        ind=ind[valid];fn=fn[valid]
        vn=np.asarray(mesh['normals'],dtype=np.float32).astype(np.float64)
        avg=vn[ind].mean(axis=1);flipped=np.sum(fn*avg,axis=1)<-1e-9
        quantized_winding_repairs+=int(flipped.sum())
        ind[flipped]=ind[flipped][:,[0,2,1]]
        if not (np.isfinite(v).all() and np.isfinite(vn).all()):raise ValueError('Non-finite geometry '+mesh['name'])
        mesh['indices']=ind.flatten().tolist()
    input_files=['tools/'+name+'.py' for name in ['build_campus','realism','detail_tower','core_landscape','interior_route','architecture_v3','hydrology_v3','architecture_v4']]
    input_files += ['references/v3/replica_spec.json','references/v2/core/core_landscape_trace.json','references/v2/core/academic_bar_envelopes.json']
    input_files += ['references/v4/detail_spec.json','tools/groundscape_v5.py','references/v5/groundscape_trace.json']
    input_files += ['tools/refinement_v6.py','references/v6/refinement_spec.json']
    input_fingerprints={name:hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in input_files}
    metadata={'title':'Westlake University Yungu Campus — detailed reference reconstruction','version':'0.4.0','units':'metres','axes':'X east, Y up, Z south','fidelity':'Drawing-traced core landscape and photograph-reconstructed library/tower; not surveyed as-built geometry.','plan_scale_m_per_display_pixel':S,'scale_status':'OSM multi-building registration; see docs/ACCURACY.md','building_envelopes':len(ENVELOPES),'mesh_count':len(meshes),'triangles':sum(len(m['indices'])//3 for m in meshes),'core_landscape':core_report,'academic_bar_trace':'references/v2/core/academic_bar_envelopes.json','surface_and_botany':DETAIL_STATS,'input_fingerprints':input_fingerprints,'replica_spec':'references/v3/replica_spec.json','detail_spec':'references/v4/detail_spec.json','hydrology':HYDROLOGY_STATS,'float32_winding_repairs':quantized_winding_repairs,**route_metadata}
    metadata.update(version='0.6.0',groundscape=GROUNDSCAPE_STATS,refinement=REFINEMENT_STATS)
    campus_meshes=[m for m in meshes if m['layout'] in ('shared','campus')]
    metadata['campus_mesh_count']=len(campus_meshes)
    metadata['campus_triangles']=sum(len(m['indices'])//3 for m in campus_meshes)
    metadata['default_export']='authentic campus only; event overlay is a separate GLB'
    groundscape_v5.finish(sys.modules[__name__],meshes)
    scene={'materials':MATERIALS,'meshes':meshes,'metadata':metadata}
    print('Writing mesh source and GLB',flush=True)
    (OUT/'scene.json').write_text(json.dumps(scene,separators=(',',':')),encoding='utf-8')
    write_glb(campus_meshes,OUT/'westlake_yungu.glb')
    write_glb(meshes,OUT/'westlake_yungu_scene.glb')
    write_glb([m for m in meshes if m['layout']=='circuit'],OUT/'westlake_yungu_race.glb')
    (OUT/'landmarks.json').write_text(json.dumps(LANDMARKS,ensure_ascii=False,indent=2),encoding='utf-8')
    (OUT/'routes.json').write_text(json.dumps({'circuit':metadata['route'],'width':metadata['track_width'],'length_m':metadata['track_length_m'],'pit_position':metadata['pit_position']}),encoding='utf-8')
    (OUT/'build_report.json').write_text(json.dumps({k:v for k,v in metadata.items() if k not in ['route','freeroam_route','pit_connections','pit_nodes']},indent=2),encoding='utf-8')
    print(json.dumps({k:v for k,v in metadata.items() if k not in ['route','freeroam_route','pit_connections','pit_nodes']},indent=2),flush=True)

if __name__=='__main__':main()
