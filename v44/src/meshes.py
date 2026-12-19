"""V40 adapter. Reuse V38 polygon parser, triangulation, winding and serialized mesh contract."""
from core import *
import importlib.util
spec=importlib.util.spec_from_file_location('p38',V/'src/prepare.py')
api=importlib.util.module_from_spec(spec);spec.loader.exec_module(api)
def tri(g):
 try:ts=sh.get_coordinates(api.cdt(g))
 except sh.errors.GEOSException:
    # A near-coincident cut vertex may defeat GEOS even for a valid ring. Snap the derived piece only.
    local=sh.set_precision(clean(g),.0001);change=local.symmetric_difference(g).area
    print('CDT precision retry',g.bounds,change,flush=True)
    assert change<.06
    ts=sh.get_coordinates(api.cdt(local))
 if not len(ts):return np.empty((0,2)),np.empty((0,3),'i')
 t=ts.reshape((-1,4,2))[:,:3,:]
 u,inv=np.unique(t.reshape((-1,2)),axis=0,return_inverse=True)
 f=inv.reshape(-1,3);a,b=t[:,1]-t[:,0],t[:,2]-t[:,0]
 s=a[:,0]*b[:,1]-a[:,1]*b[:,0];f[s<0]=f[s<0,::-1]
 return u,f[abs(s)>1e-8]
def as38(p):
 def points(r):return (np.asarray(px(r).coords)-[2816,768]).tolist()
 return api.pg('E',dict(ring=points(p.exterior),holes=[points(h) for h in p.interiors]))
def groundZ(v,params):
 x,y=v[:,0],v[:,1];z=np.zeros(len(x))
 for a,b,h,w in params['head_controls']:
    r=(x-a)**2+(y-b)**2;sel=r<(w+13)**2
    t=np.clip((np.sqrt(r[sel])-w)/13,0,1)
    z[sel]=np.maximum(z[sel],h*(1-t*t*(3-2*t)))
 # K01 undercrossing uses the prior local depression from V38. It is not an absolute elevation.
 x0,y0=params['underpass']['center'];r=np.hypot(x-x0,y-y0);s=np.clip((r-7)/20,0,1)
 z-=params['underpass']['depth_est_m']*(1-s*s*(3-2*s))
 for xx,yy,delta,h0,h1 in params.get('lower44',[]):
    # Smooth underpass troughs only. Clear the trail at full width, without removing the terrain below the deck.
    if xx < -200:
        r=np.maximum(np.abs(x-xx),np.abs(y-yy)*1.25)
    else:r=np.hypot(x-xx,y-yy)
    w=np.clip((r-h0)/(h1-h0),0,1)
    z-=delta*(1-w*w*(3-2*w))
 # Estimated fall outside the seven observed seating bands, limited to the adjacent bank strip.
 if 'terrace42' in params:
    xx,yy,XX,YY=params['terrace42']
    f=np.clip((y-yy)/(YY-yy),0,1)*np.clip((YY+5-y)/4,0,1)
    L=np.clip((x-xx+.42)/.42,0,1)*np.clip((XX+2.65-x)/5.7,0,1)
    z-=f*L*1.4
 from quay44 import terrain
 return terrain(v,z)
class MeshBook:
 def __init__(self):
    self.buf=defaultdict(list);self.gaps=[];self.count=0
 def emit(self,group,id,part,mat,V,F):
    if not len(V)or not len(F):return
    u=np.asarray(V,float);l=np.asarray(F,int)
    if l.shape[1]==4:l=np.vstack([l[:,[0,1,2]],l[:,[0,2,3]]])
    assert np.isfinite(u).all()and l.min()>=0 and l.max()<len(u),(id,part)
    if id.startswith('GR-') and len(l)>=20:
        xy=u[l,:2].mean(axis=1);x,y=xy.T
        zones=np.select([y>146,x<-535,x>-55,y< -470],[1,2,3,4],default=5)
        for k in np.unique(zones):
            idx,inv=np.unique(l[zones==k].ravel(),return_inverse=True)
            area=['','北','西','东','南','中'][k]
            self.buf[group+' / '+area,id,part,mat].append((u[idx],inv.reshape(-1,3)))
    else:self.buf[group,id,part,mat].append((u,l))
 def plate(self,group,id,part,mat,g,z,base=None,step=None):
    if g.is_empty:return
    g=clean(g)
    if step:g=sh.segmentize(g,step)
    if g.is_empty:return
    u,f=tri(g)
    if not len(f):return
    def at(fn,v):return fn(v) if callable(fn) else np.full(len(v),fn)
    up=np.c_[u,at(z,u)]
    self.emit(group,id,part,mat,up,f)
    if base is not None:
        self.emit(group,id,part,mat,np.c_[u,at(base,u)],f[:,::-1])
        self.wall(group,id,part,mat,sh.orient_polygons(g).boundary,base,z)
 def wall(self,group,id,part,mat,line0,base,z):
    for seg in getparts(line0,'LineString'):
        uv=np.asarray(seg.coords)[:,:2]
        lo=base(uv)if callable(base)else np.full(len(uv),base)
        hi=z(uv)if callable(z)else np.full(len(uv),z)
        j=np.arange(len(uv)-1);n=len(uv)
        self.emit(group,id,part,mat,np.vstack([np.c_[uv,lo],np.c_[uv,hi]]),np.c_[j,j+1,j+n+1,j+n])
 def taper(self,group,id,part,mat,rings,cap=True):
    n=len(rings[0]);v=np.vstack(rings);j=np.arange(n);k=(j+1)%n
    f=np.vstack([np.c_[j,k,k+n,j+n]+n*i for i in range(len(rings)-1)])
    self.emit(group,id,part,mat,v,f)
    if cap:
        for a,t in [(rings[0],True),(rings[-1],False)]:
            u=np.vstack([a,a.mean(axis=0)]);ff=np.c_[j,k,np.full(n,n)];self.emit(group,id,part,mat,u,ff[:,::-1] if t else ff)
 def seg(self,group,id,part,mat,p0,p1,width,thickness=None):
    p,q=np.array(p0),np.array(p1);d=q-p;h=np.linalg.norm(d)
    if h<1e-6:return
    a=d/h;x=np.cross(a,[0,0,1] if abs(a[2])<.92 else [1,0,0]);x/=np.linalg.norm(x);y=np.cross(a,x);x*=width*.5;y*=(thickness or width)*.5
    self.taper(group,id,part,mat,[np.array([v+x+y,v-x+y,v-x-y,v+x-y])for v in [p,q]])
 def save(self,version,context):
    manifest=[]
    with open(f'input/{version}.mesh','wb')as out:
        for (group,id,part,mat),items in self.buf.items():
            vs=[];fs=[];n=0
            for u,l in items:vs.append(u);fs.append(l+n);n+=len(u)
            v=np.vstack(vs).astype('<f4');f=np.vstack(fs).astype('<i4')
            valid=np.linalg.norm(np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]),axis=1)>1e-9
            f=f[valid]
            if not len(f):continue
            pos=out.tell();out.write(v.tobytes());out.write(f.tobytes())
            manifest.append([group,id,part,mat,pos,len(v),len(f),np.round([v.min(axis=0),v.max(axis=0)],4)])
    dump(I/(version+'.json'),dict(**context,objects=manifest,omitted=self.gaps))
    print('mesh pack',len(manifest),sum(x[6]for x in manifest),'triangles',flush=True)
def control(bridges,Z):
 anchors=[]
 for b in bridges:
    if b['status']=='design':
        h=b['design_values_m']['bridgehead_surface_elevation']-5.50
        if h>.01:
            for pt in [Z[b['id']].coords[0],Z[b['id']].coords[-1]]:anchors.append([*pt,h,b['apparent_width_m']/2+.5])
 return dict(road_datum=0,water_for_display=-3,water_basis='水保常水位2.50与3、4号桥头5.50的设计差。未配准北岸以独立示意层显示。无绝对测量。',head_controls=anchors,transition='桥头按设计差，13m渐变为诊断假设，不能代替实测地形。',underpass=dict(center=[-50.02441,-23.84915],depth_est_m=1.23,source='V38 East bridge/red prior，过桥局部剖面估计，绝对净空未复测。',falloff_m=[7,27]))
def pieces(g,step=75):
 x,y,X,Y=g.bounds
 for tx in np.arange(np.floor(x/step)*step,X,step):
    for ty in np.arange(np.floor(y/step)*step,Y,step):
        r=box(tx,ty,tx+step,ty+step)
        if not g.intersects(r):continue
        h=clean(sh.intersection(g,r))
        if h.area>1e-5:yield h
def nearbank_tiles(g):
 # Refine cross-slope sampling where view corridors are narrow. Keep the exact water and pavement boundaries.
 for p in pieces(g,64):
    x,y,X,Y=p.bounds
    # Crossfall needs interior samples, segmentizing the perimeter alone leaves long diagonal facets.
    if p.area>1.8:
        detail=(X>-675 and x<225 and Y>-552 and y<243)
        pitch=2.4 if detail else 4.2
        xx,yy=np.meshgrid(np.arange(np.floor(x/pitch)*pitch,X,pitch),np.arange(np.floor(y/pitch)*pitch,Y,pitch))
        sq=sh.box(xx.ravel(),yy.ravel(),xx.ravel()+pitch,yy.ravel()+pitch)
        sh.prepare(p);covers=sh.covers(p,sq);hits=sh.intersects(p,sq)
        yield from sq[covers]
        for g0 in sh.intersection(sq[hits&~covers],p):
            if g0.area>1e-6:yield clean(g0)
    else:yield p
def surface(book,G,Z,br,params,limited=False):
 from bankmodel import setup,drape,cut_faces
 coast=setup(G,Z);shell=coast[4]
 # Floor regions remain independent from above-grade assets. Underpass path is never clipped by a deck.
 decks=sh.union_all([Z[b['id']+'-D']for b in br if b['diagnostic_rule']=='profile'])
 pool_cut=sh.union_all([p for code,p,h in terrace_bands(Z)])
 deckheads=sh.union_all([Point(p).buffer(1.5)for b in br if b['diagnostic_rule']=='profile' for p in [Z[b['id']].coords[0],Z[b['id']].coords[-1]]])
 mask=poly((2970,1460,4140,2040)).union(poly((1220,1506,1620,2000)))if limited else None
 for k,g in G.items():
    if k=='reserve':book.gaps.append(['GR-reserve','H5 no floor / no excavation']);continue
    if limited:g=clean(g.intersection(mask))
    if g.is_empty:continue
    if k in ['water','pool']:
        if k=='pool':book.plate('21 水体参考','GR-pool','池面 · 水位未知','water',g,-.05);continue
        area=poly((370,2230,3600,3900))
        for title,q in [('21 水体参考',g.intersection(area)),('83 水位未核',g.difference(area))]:
            if not q.is_empty:book.plate(title,'GR-water','常水位相对参照','water' if title.startswith('21') else 'water_guess',q,-3)
        continue
    uncertain=k.startswith(('A-','B-','C-','D-'))
    # A deck does not consume the bank, red trail or paving underneath. The water mask already keeps the channel open.
    g=clean(g.difference(pool_cut))
    if not limited and g.intersects(Z['NEW-C17-stairs']):g=clean(g.difference(Z['NEW-C17-stairs']))
    if g.is_empty:continue
    if g.intersects(Z['V44-E12-Q']):g=clean(g.difference(Z['V44-E12-Q']))
    if k in ['red','path']:
        for code in (['SF-S20','SF-T07W']if k=='red'else ['SF-T23']):
            face=clean(g.intersection(Z[code]));g=clean(g.difference(Z[code]))
            book.plate('11 道路与铺装 / 核定位置',code,'平交与铺面 · 材质界面',k,face,lambda v:groundZ(v,params),step=.67)
    if k=='lawn':g=clean(g.difference(Z['V44-H34-GRASS']))
    if k=='stone':g=clean(g.difference(Z['V44-H34-RIM']))
    if k=='road'and not limited:
        book.plate('11 道路与铺装 / 南','V42-APRON','浅灰石过车面 · 路权待确认','stone',Z['V42-APRON'],lambda v:groundZ(v,params),step=1.2)
        g=clean(g.difference(Z['V42-APRON']))
    if k=='planting':g=clean(g.difference(Z['V42-OVAL']))
    if k in ('path','green_est') and not limited:
        role=('V41-P-I13S','V41-P-I13N','V41-I2-GARDEN')if k=='path'else('V41-SPORT-BED',)
        for source in role:
            h=clean(g.intersection(Z[source]))
            book.plate('16 体育园 · 暂定入口',source,'街边步面'if k=='path'else'入口花园 · 估计',k,h,lambda v:groundZ(v,params),step=.65)
            g=clean(g.difference(h))
    group='80 待核地表 · '+k[0] if uncertain else '12 基底与院坪'if k in ('foot','court','ochre')else '11 道路与铺装'if k not in ['planting','lawn','slope']else '13 种植与岸界'
    mat='uncertain'+k[0] if uncertain else k
    if k in ['C-crown','D-green','B-green']:mat='underTree'
    if k=='slope':mat='bankHint';group='84 坡段待测'
    if k=='green_est':group='79 照片估植被带 · 范围待核'
    terrain=k in ['planting','lawn','slope','green_est'] or uncertain
    lower=clean(g.intersection(shell)) if terrain else Polygon()
    upper=clean(g.difference(shell)) if terrain else g
    if not lower.is_empty:
        sh.prepare(lower)
        for t in nearbank_tiles(lower):
            book.plate(group,'GR-'+k,'岸缘约束 · 宽与坡度推断',mat,t,lambda v:drape(v,*coast[:4],groundZ(v,params)),step=.74)
    if not upper.is_empty:
        sh.prepare(upper)
        for t in pieces(upper,95):
            book.plate(group,'GR-'+k,'共边地面 · 高程估计',mat,t,lambda v:groundZ(v,params),step=3.6)
    print('ground',k,round(g.area),flush=True)
 if not limited:cut_faces(book,coast[0],coast[1],coast[2],coast[3],coast[5])
def bridge(book,b,Z,params):
 id=b['id'];g=Z[id];w=b['apparent_width_m'];L=g.length
 if b['diagnostic_rule']=='outline_only':
    book.gaps.append([id,'no longitudinal profile, no deck or invented connection'])
    if not b['allow_deck']:return
    for side in [-1,1]:
        guide=g.offset_curve(side*w/2)
        for seg in getparts(guide,'LineString'):
            samples=np.arange(0,seg.length,3.4)
            for s in samples:
                p=seg.interpolate(s);q=seg.interpolate(min(s+2.5,seg.length))
                book.seg('81 跨越位置待核',id,'桥缘断线 · 不表示高程或通行','warning',(p.x,p.y,.3),(q.x,q.y,.3),.21,.39)
    return
 t=np.unique(np.r_[np.linspace(0,1,round(L/.75)+3),.5])
 q=sh.get_coordinates(sh.line_interpolate_point(g,t*L));tan=np.gradient(q,axis=0);tan/=np.maximum(np.linalg.norm(tan,axis=1),.00001)[:,None]
 n=np.c_[-tan[:,1],tan[:,0]];est=b['status']!='design';thick=b.get('design_values_m',{}).get('girder_depth_at_crown')
 h=b['rise_m'];crown=b.get('deck_to_water_m')
 h0,h1=groundZ(q[[0,-1]],params);deckz=h0+(h1-h0)*t+.008
 if not est:
    h=crown-3-(h0+h1)/2
    if h<0:h=b['rise_m']
 deckz=deckz+h*np.sin(np.pi*t)**2
 if id=='HY-BR-10':thick=.835
 if thick==None:thick=.15
 if id=='HY-BR-05':thick=1.0+.5*(np.abs(t-.5)*2)**3
 def strip(off,w0,za,zb,m,part):
    v=np.vstack([np.c_[q+(off+sg*w0/2)*n,zz]for sg,zz in [(-1,za),(1,za),(1,zb),(-1,zb)]])
    j=np.arange(len(q)-1);N=len(q);f=[]
    for i in range(4):
        a=i*N+j;c=(i+1)%4*N+j
        f.append(np.c_[a,c,c+1,a+1])
    f.append(np.array([[0,3*N,2*N,N],[N-1,2*N-1,3*N-1,4*N-1]]))
    book.emit('22 桥梁估计'if est else '20 桥梁设计',id,part,m,v,np.vstack(f))
 strip(0,w,deckz-thick,deckz,'asphalt' if b['mode'] in ['motor','drive','mixed']else 'concrete','桥面与梁底' if np.max(thick)>.16 else '桥面示意 · 梁底未核')
 if id in ['HY-BR-10','HY-BR-11','HY-BR-19','HY-BR-08','HY-BR-09','HY-BR-03','HY-BR-04','HY-BR-07']:
    for side in [-1,1]:
        o=(w*.5-.13)*side
        if id=='HY-BR-10':strip(o,.25,deckz,deckz+1.09,'limestone','实心弧护墙 · 高估计')
        else:
            strip(o,.105,deckz+1.02,deckz+1.13,'limestone','栏顶估计')
            for j in range(0,len(t),4):
                pt=q[j]+o*n[j];book.seg('22 桥梁估计',id,'护栏节奏示意','steel',(*pt,deckz[j]),(*pt,deckz[j]+1.09),.085)
            if id in ['HY-BR-11','HY-BR-19']:
                arch=deckz+(3.85 if id.endswith('11')else 3.14)*4*t*(1-t)
                strip(o,.27,arch,arch+.32,'limestone','上弦轮廓估计')
                for j in range(2,len(t)-1,5):
                    pt=q[j]+o*n[j];book.seg('22 桥梁估计',id,'竖向杆组示意','limestone',(*pt,deckz[j]),(*pt,arch[j]),.125)
def terrace_bands(Z):
 cfg=read(D/'steps.json')
 for key,seq,top,low in [('DOCBANK-D','lkjih',3591,3722),('DOCBANK-D2','fedcba',3897,3755)]:
    bounds=[top]+[px(Z['STEP-'+k]).bounds[1] for k in seq]+[low]
    width=[px(Z['STEP-'+k]).bounds[2]for k in seq];width.append(width[-1])
    for j,(a,b)in enumerate(zip(bounds,bounds[1:])):
        p=poly((2106,min(a,b),width[j],max(a,b)))
        if j==len(width)-1:p=clean(p.difference(Z['HY-SURF-00']))
        yield key,p,cfg['diagnostic_levels_m'][1]*j/(len(width)-1)
def shores(book,params,Z):
 # south stairs with two independently traced reaches. The lower edge follows design crest 2.6 vs water 2.5.
 for j,(key,reach,z) in enumerate(terrace_bands(Z)):
    book.plate('23 亲水台地',key,'池侧台地 · 各级高估计','concrete' if j%2==0 else 'plaza',reach,z,-3.1)
 for k in ['DOCBANK-A','DOCBANK-C']:
    book.wall('23 亲水台地',k,'水下压顶位置 · 不外推到全岸','stone',Z[k],-3.8,-3.30)

