from massing import *
from shapely import constrained_delaunay_triangles
def fixtures(book,Z,F,limited):
 # keep only geometrically tied items; unlocated inscription and gate deliberately absent
 q=Z['HS-H5-SUNKEN-RIM'];book.wall('86 关键缺口 · 不封底','HS-H5-SUNKEN-RIM','待确认上口 · 无底板','warning',q.boundary,0,.14)
 book.wall('42 室外结构','HS-H5-SUNKEN-GUARD','玻璃栏板 · 位置推断','rail',Z['HS-H5-SUNKEN-GUARD'],.087,1.084)

 key='V40-H5-UP';x,y,X,Y=Z[key].bounds;H=F[key]['properties']['z_top_est_m']
 # rise to entrance, not down to sunken court
 for i in range(30):
    a,b=y+(Y-y)*i/30,y+(Y-y)*(i+1)/30
    z=H*(i+1)/30
    book.plate('42 室外结构',key,'上行梯级 · 级数未测','stone',box(x,a,X,b),z,z-H/30-.023)
    book.plate('42 室外结构',key,'踏步前缘','nosings',box(x,a-.024,X,a+.034),z+.006,z-.034)
    book.plate('42 室外结构',key,'梯下遮挡 · 非下沉层','concrete',box(x+.05,a+.02,X-.05,b),z-.166,-.04)
 for side in [x+.10,X-.10]:
    book.seg('42 室外结构',key,'侧墙压顶 · 43f','limestone',(side,y,.44),(side,Y,H+.44),.34,.84)
    book.seg('42 室外结构',key,'上行扶栏','steel',(side,y,.98),(side,Y,H+.98),.055)
    for t in np.linspace(0,1,14):book.seg('42 室外结构',key,'上行扶栏','steel',(side,y+t*(Y-y),t*H+.38),(side,y+t*(Y-y),t*H+1.01),.041)
 for side in [x+2.94,X-2.94]:
    for t in np.linspace(0,1,12):
        a=side;b=y+(Y-y)*t;book.seg('42 室外结构',key,'梯中栏杆 · 43f 位置推测','steel',(a,b,t*H+.03),(a,b,t*H+.99),.039)
    book.seg('42 室外结构',key,'梯中栏杆 · 43f 位置推测','steel',(side,y,.99),(side,Y,H+.99),.055)
 book.plate('42 室外结构',key,'梯顶至门廊','limestone',box(x,Y,X,Y+3.4),H,H-.4)
 for id in ['HS-H4-COLLEGE-GATE-PORTAL','FAC-H4-north']:
    h=Z[id];book.wall('86 关键缺口 · 不封底',id,'入口待定位 · 无题字','warning',h.boundary if h.geom_type=='Polygon'else h,.05,.30)
 for id in ['MK-E0','MK-E1']:
    if id in Z:
        k=Z[id].buffer(.075,cap_style='flat');book.plate('42 室外结构',id,'实景黄边','yellow',k,.016)
 if 'NEW-H3-gallery'in Z:
    id='NEW-H3-gallery';gate='NEW-H3-gate'
    g=Z[id];x,y,X,Y=g.bounds
    book.plate('42 室外结构',id,'低廊橙色界面 · 无题字','clay',g,4.27,0)
    book.plate('42 室外结构',id,'低廊上盖','limestone',g.buffer(.14,join_style='mitre'),4.46,4.25)
    a,b=Z[gate].coords
    book.seg('42 室外结构',gate,'过门横梁','clay',(*a,3.62),(*b,3.62),1.2,.79)
    for q in [a,b]:book.seg('42 室外结构',gate,'门柱','clay',(*q,0),(*q,3.62),.64)
    for j in range(34):
        q=np.array(a)+(np.array(b)-a)*j/33;book.seg('42 室外结构',gate,'铁栅 · 门扇位置估计', 'metal',(*q,.02),(*q,2.1),.065)
 if limited:return
 if 'NEW-C17-stairs'in Z:
    g=Z['NEW-C17-stairs'];x,y,X,Y=g.bounds
    for y0 in np.linspace(y,Y,7):
        seg=g.intersection(LineString([(x-1,y0),(X+1,y0)]));book.wall('86 关键缺口 · 不封底','NEW-C17-stairs','宽阶投影 · 标高待核','warning',seg,.022,.068)
 for id in ['BL-C16-low','BL-C19-low','BL-E12-S3','FAC-South','FAC-H5-E']:
    book.wall('86 关键缺口 · 不封底',id,'待核轮廓','warning',Z[id].boundary,.025,.31)
 for id in ['BL-AUX-g','BL-H1-E','BL-H5-N']:
    if not id in Z:continue
    k=Z[id];book.plate('82 架空柱网占位',id,'可辨棚顶 · 高度估计','silver',k,2.85,2.66)
    for x0 in (k.bounds[0]+.35,k.bounds[2]-.35):
        for yy in np.arange(k.bounds[1]+.4,k.bounds[3]-.3,max(3,(k.bounds[3]-k.bounds[1])*.24)):tube(book,'82 架空柱网占位',id,'柱距未核','steel',x0,yy,.092,.01,2.72,6)
 for id in ['V40-cross-0','V40-cross-1']:
    h=Z[id];axis=h.minimum_rotated_rectangle.exterior;pts=np.array(axis.coords)[:4];u=pts[1]-pts[0];v=pts[3]-pts[0]
    if np.linalg.norm(u)<np.linalg.norm(v):u,v=v,u
    for t in np.linspace(.04,.94,11):
        p=pts[0]+u*t;book.plate('42 室外结构',id,'过街样线 · 数量示意','white',Polygon([p,p+v,p+v+u*.034,p+u*.034]),.014)
 for id,f in F.items():
    if id not in Z or not id.startswith('SP-') or f['status']=='unknown':continue
    if f['kind']=='sport':
        mat='track' if 'TRACK' in id or 'REDCOURT' in id else ('pitch'if 'PITCH' in id else 'sport')
        book.plate('41 运动面及场线',id,'分场','playGreen' if any(x in id for x in ('BBANK','TENNISBANK'))else mat,Z[id],.014)
    if f['kind']=='marking' and Z[id].length<18000:
        lines=Z[id] if 'Line'in Z[id].geom_type else Z[id].boundary
        for j in getparts(lines,'LineString'):
            if j.length>.1:book.plate('41 运动面及场线',id,'线位候选','white',j.buffer(.064,quad_segs=1,cap_style='flat'),.031)
def test(G,z,B,br,p):
 out=[]
 for k,group in [('H3','BL-H3-F'),('H5','HS-H5-SUNKEN-RIM'),('E12','BL-E12-L6'),('E10','V40-RING-3'),('F8','BL-F8-F')]:
    g=z[group];restored=as38(g);u,f=tri(restored);dif=abs(restored.area-g.area)
    assert dif<.001 and len(f)>0 and len(g.interiors)==len(restored.interiors)
    out.append([k,group,len(f),len(restored.interiors),dif])
 for k in ['road','red','stone','plaza','B-edge','C-crown']:
    p0=next(getparts(G[k]));assert abs(p0.area-as38(p0).area)<.001
 assert G['reserve'].area>500 and G['reserve'].intersection(G['plaza']).area<.02
 assert B['F8']['pilotis']['clear_m']==3.18 and B['H3']['source_component']['portal_half']>5
 assert len(B['E12']['level_geometry'])==8 and len(B['E10']['level_geometry'])==5
 assert z['HY-BR-10-D'].intersection(G['red']).area>1
 assert br['HY-BR-17']['diagnostic_rule']=='outline_only'
 assert not any(q['id']=='RN-T25'and q['kind']=='axis'for q in obj(D).values())
 dump(K/'interface.json',dict(V38_input_test=out,states=['G','B1_UNEXCAVATED','UPPER_FLOORS','PILOTIS','DECK','UNDERPASS','UNCERTAIN'],no_prep=True,source_sha=sha(V/'src/prepare.py'),V38_functions=['xy','pg','cdt'],source='V40 master',reserved_area=G['reserve'].area),True)
def build(version):
 limited=version=='pilot'
 O=obj(D);Z=geos(O);G=grd(D);B=read(D/'building_profiles.json')
 br={x['id']:x for x in read(D/'bridges.json')}
 pars=control(br.values(),Z)
 pars['terrace42']=list(Z['NEW-C17-stairs'].bounds)
 import spans44
 spans44.load_controls(pars)
 test(G,Z,B,br,pars)
 if limited:raise RuntimeError('Use the full-quality build; no diagnostic surrogate.')
 mods=[]
 for pkg in ['waters','fronts','central']:
    sys.path.insert(0,str(ROOT/'work'/pkg))
    if (ROOT/'work'/pkg/(pkg+'41.py')).exists() and (version!='P1' or pkg=='waters'):
        mods.append(__import__(pkg+'41'))
 assert len(mods)==3
 import wings42,import42,living42
 q=read(D/'wings42.json')
 added=[]
 for pkg in ('housing','public','commons','land'):
    sys.path.insert(0,str(ROOT/'work'/pkg));added.append(__import__(pkg+'42'))
 upgraded=[];book=MeshBook();special={};surface(book,G,Z,br.values(),pars,limited)
 for id,b in br.items():
    if not limited or id in ['HY-BR-03','HY-BR-10','HY-BR-17']:
        if any(m.build(book,b,Z,pars)for m in mods if m.__name__=='waters41'):upgraded.append(id)
        spans44.build(book,b,Z,pars)
 if not limited:shores(book,pars,Z)
 for id,p in B.items():
    if limited and id not in ['H3','H4','H5-W','H5-E','F8','F10','E12']:continue
    r=p['rule'];g=Z.get(p['foot_id'])
    if r=='marker' or g is None:
        book.gaps.append([id,'not tied to height or position'])
        if g is not None:book.wall('86 关键缺口 · 不封底',id,'楼脚未赋高','warning',g.boundary,.025,.44)
        continue
    if r in ['academy','isolated_H4','tower38']:special[id]=p;continue
    if id in ['C1','C2']:
        living42.blocks(book,id,p,g);upgraded.append(id);continue
    if id in q['wings']:
        wings42.build(book,id,p,g,Z,q);upgraded.append(id);continue
    if any(m.build(book,id,p,g,Z)for m in added[:3]):
        upgraded.append(id);continue
    if any(m.build(book,id,p,g,Z)for m in mods if m.__name__!='waters41'):
        upgraded.append(id);continue
    if r=='ring':arcade(book,id,p)
    elif r=='auditorium':hall(book,id,p)
    elif r=='library':library(book,p,Z)
    elif r=='spire':spire(book,p,g)
    elif r=='wing':wing(book,id,p,g,Z)
    elif r=='arch':arch(book,id,p,g,Z)
    elif r=='gym':gym(book,id,p,g,Z)
    elif p.get('north_mass'):residential(book,id,p,g)
    else:ordinary(book,id,p,g,Z)
 fixtures(book,Z,O,limited)
 wings42.connectors(book,Z,q)
 living42.trellis(book,Z)
 import court42
 court42.enrich(book,Z,G)
 for k in ('C16','C19'):court42.facing(book,k,Z[B[k]['foot_id']],Z,read('work/commons/commons42.json')['objects'][k]['parameters'])
 ledger=import42.import_parts(book,G,Z,B,q)
 dump(K/(version+'_assets.json'),ledger,True)
 added[3].add(book,G,Z,O,pars)
 from grounds import assets
 assets(book,G,O,Z,pars)
 from courts import install
 install(book,G,Z)
 from part41 import apply
 apply(book,Z,B)
 import south42
 south42.make(book,Z)
 if not limited:
    import dining42
    dining42.plaza(book,G,Z,pars)
 import street42
 street42.add(book,G,Z,pars)
 import eastworks
 eastworks.build(book,Z,G)
 for name in ['F11','F15','F17']:upgraded.append(name)
 if not limited:
    import site43
    site43.place(book,version,Z,B,G,pars)
    site43.landscape(book,version,Z,B,G,pars)
    site43.interfaces(book,Z,G)
    import integrate44
    integrate44.apply(book,G,Z,B,pars,version)
 print('upgraded',upgraded,flush=True)
 dump(D/'datum.json',pars,True)
 book.save(version,dict(special=special,upgraded=upgraded,version=version,sha=sha(D/'campus.json'),input_hashes={k:sha(D/k) for k in ['campus.json','ground.m.json','building_profiles.json','bridges.json','network.json','datum.json','shore_zones.json','steps.json','streets.json','cameras.json','vegetation.json','production.json','sports27.json','lawn43.json','survey_delta.json','provisional_cover.json','civic.json','ground_observations.json','materials.json','street_parts.json','inspection.json','phases.json','recovered.json','wings42.json','delta42.json','gate42.json','street42.json','dining42.json','planting42.json','residence23.json','library43.json','placement43.json','meadow43.json','nursery43.json','aprons43.json','crossings44.json','cover44.json','repairs44.json','shore44.json','surfaces44.json','facts44.json']},pilot=limited))
if __name__=='__main__':build(sys.argv[1])

