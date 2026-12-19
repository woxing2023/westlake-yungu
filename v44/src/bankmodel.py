"""Reversible grading on V40 survey edges; separate the unknown cuts from the profile model."""
from core import *
from scipy.spatial import cKDTree
def controls():
 # Regional XY extents only choose a documented cross-section family. They are not survey edges.
 return [
 ('D-waterfront',(2058,3680,2528,3815),'D',.23,'p194 D、07b与03f，按两岸可数平台，边角的转折待测'),
 ('B-west',(363,2948,1084,3051),'B',1.1,'west.png B1/B2，上沿+1.2m相对常水；直岸顶陆侧坡度待测'),
 ('C-bend',(1759,3453,1948,3630),'C',3.5,'south.png C 木桩岸，弯汊内沿受树影影响'),
 ('A-south',(1056,2920,3217,3819),'A',5,'水保附图7 直岸或水下挡脚及植被，03f / 07b / 19r / 27l，坡顶据可见硬边限幅；未将图例A1歧义压顶露出水面。'),
 ('A-west',(1084,2210,1450,2940),'A',5.3,'水保西段 p194、住宅草坡与弯路 / SAT25'),
 ('F-river',(1120,1465,1812,2260),'soft',4.8,'66 +40、66正面，窄红径至水线的坡带，宽度受实际硬界约束'),
 ('G-river',(378,806,1736,1450),'soft',5.1,'65b 北岸白桥、66r / SAT25；开阔一侧，树影下坡度未测'),
 ('N-park',(1590,615,3015,1638),'soft',5.8,'66f 斜视实地的连续坡岸，岸上红径与草坡 / 06f 曲桥两岸'),
 ('H-east',(2980,1305,4320,2457),'soft',5.0,'27、37、43b，岸顶受东岸红径与草坡约束'),
 ('I-inner',(3213,2430,3567,3398),'soft',4.6,'37f 科研岸坡 / SAT25 施工期，推断仅近岸面'),
 ('I-south',(3110,3520,4384,3905),'soft',3.9,'27l 球场外渠与植被带，末端构筑物待核')]
def setup(G,Z):
 # Relative datum chosen for this diagnostic; no inference of actual bank z from map grid.
 water=G['water'];edge=sh.segmentize(water.boundary,.28);P=sh.get_coordinates(edge)
 hard=[(G[k].difference(Z['V44-E12-Q'].buffer(.005)) if k=='stone' else G[k]).boundary for k in ['road','path','plaza','red','parking','stone','sport','foot','court','dark']]
 Q=np.vstack([sh.get_coordinates(sh.segmentize(g,.35))for g in hard])
 d=cKDTree(Q).query(P)[0]
 names=np.full(len(P),'unknown',dtype=object);width=np.zeros(len(P));end=np.full(len(P),0.)
 for rule in read(D/'shore_zones.json')['rules']:
    bb,kind,lim=rule['selection_px'],rule['section'],rule['display_width_upper_m']
    x,y,X,Y=poly(bb).bounds
    m=(P[:,0]>x)&(P[:,0]<X)&(P[:,1]>y)&(P[:,1]<Y)&(names=='unknown')
    names[m]=kind
    width[m]=np.minimum(lim,np.maximum(.45,.82*d[m]))
    end[m]={'D':-2.9,'C':-3.02,'A':-3.02,'B':-1.80,'soft':-3.02}[kind]
 # Never put an invented ramp into a road/walk already coincident with the water. Preserve the disputed seam.
 m=(d<.25)&(names!='B')&(names!='D')
 names[m]='conflict';end[m]=0;width[m]=0
 # Physical stone reaches measured from the original waterline, including the island and north basin.
 for tag,R,top in [('HY-Q0',1.6,-1.80),('HY-Q4',1.7,-2.39),('HY-Q5',2.1,-2.47),('HY-Q6',1.8,-2.46)]:
    gap=cKDTree(sh.get_coordinates(sh.segmentize(Z[tag],.19))).query(P)[0]
    m=(gap<R+.31)&(d>.26)
    end[m]=top;width[m]=np.minimum(3.87,.81*d[m]);names[m]='stone'
 alltags=sorted(set(names));out=[]
 for label in alltags:
    m=names==label
    out.append([label,len(P[m]),*np.round(np.quantile(width[m],[.1,.5,.9]),2),round(float(np.median(end[m])),2)])
 table(K/'岸带推断范围.csv',['类别','采样点供复现','宽度P10','P50','P90','水边显示高程中位m'],out)
 sx=water.simplify(.14).buffer(6.6,quad_segs=4)
 return cKDTree(P),width,end,names,sx,edge
def drape(uv,tree,W,bottom,names,base):
 ds,ix=tree.query(uv);t=np.minimum(ds/np.maximum(W[ix],.001),1)
 t=np.where(ds<.16,0,np.clip((t-.015)/.985,0,1))
 hit=(W[ix]>.001)&(ds<W[ix]+.10)
 # Smooth slope termination, while preserving the water-line controls and the same break at the roadway.
 soft=np.isin(names[ix],['soft','A','C'])
 t=np.where(soft, .47*t+.53*t*t*(3-2*t),t)
 return np.where(hit,bottom[ix]*(1-t)+base*t,base)
def cut_faces(book,tree,width,end,names,edge):
 # only design-typed retaining walls rise above water. Red vertical ticks delimit unmodelled reaches.
 for k in getparts(edge,'LineString'):
    a=np.asarray(k.coords);ids=tree.query(a)[1];t=names[ids]
    for kind in ('B','D','unknown','conflict'):
        ix=np.nonzero((t[:-1]==kind)&(t[1:]==kind))[0]
        if not len(ix):continue
        aa=a[ix];bb=a[ix+1];n=len(ix)
        if kind in ['B','D']:
            z=-1.80 if kind=='B' else -2.9
            vv=np.vstack([np.c_[x,np.full(n,h)]for x,h in [(aa,z),(bb,z),(bb,-3.08),(aa,-3.08)]])
            book.emit('23 亲水台地','DOCBANK-B' if kind=='B'else 'DOCBANK-D','硬质护岸顶相对设计液面','stone',vv,np.arange(4*n).reshape(4,n).T)
        else:
            for p in aa[::14]:book.seg('84 坡段待测','HY-LINE','岸型待核 · 断面标记','warning',(*p,-3.0),(*p,.22),.085)
def save():
 dump(D/'shore_zones.json',dict(source='V40 两端类型见 banks.json，分区宽度为诊断约束。未给出实测高程。',meaning='仅按已辨识坡面及设计类型生成局部包络，土地至水线宽度上限用分区估计并由第二硬边收窄。未核段不封口。',rules=[dict(id=i,selection_px=b,section=k,display_width_upper_m=w,source=s,status='design_reference' if k in ['B','C','D','A']else 'inferred',measurement_m=None)for i,b,k,w,s in controls()],local_datum='5.5m图纸桥头参照0，常水显示面-3；无地面测量控制。'),True)
if __name__=='__main__':save()

