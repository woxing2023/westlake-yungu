from pathlib import Path
import numpy as np,os,sys,time,json,csv,hashlib,math,re,shutil,collections
from collections import Counter,defaultdict
import shapely as sh
from shapely.geometry import Polygon,LineString,Point,box,shape,mapping,MultiLineString
from shapely import affinity
from PIL import Image,ImageDraw,ImageFont
from functools import lru_cache
Image.MAX_IMAGE_PIXELS=None
ROOT=Path(__file__).resolve().parents[1];os.chdir(ROOT)
U=Path('../云谷校区-V39');M=U/'master';C=U/'checks';V=ROOT/'assets/v38';A=Path('../云谷双片读图_20261216');W=Path('../_work')
D=Path('master');K=Path('checks');I=Path('input');S=.25769
def read(p):return json.loads(Path(p).read_text('utf-8-sig'))
def rows(p):return list(csv.DictReader(Path(p).open(encoding='utf-8-sig')))
def table(p,heads,rr):
 with Path(p).open('w',encoding='utf-8-sig',newline='')as w:csv.writer(w).writerows([heads]+list(rr))
def dump(p,a,pretty=False):Path(p).write_text(json.dumps(a,ensure_ascii=False,allow_nan=False,indent=2 if pretty else None,separators=(',',':'),default=lambda t:t.tolist() if hasattr(t,'tolist')else str(t)),'utf-8')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def xy(u,v):return ((u-3536)*S,(1738-v)*S)
def px(g):return affinity.affine_transform(g,[1/S,0,0,-1/S,3536,1738])
def met(g):return affinity.affine_transform(g,[S,0,0,-S,-3536*S,1738*S])
def points(s):return np.array([float(v) for v in s.split()]).reshape(-1,2)
def poly(s):return met(Polygon(points(s))) if type(s)==str else met(box(*s))
def line(s):return met(LineString(points(s)))
def getparts(g,k='Polygon'):
 if g is None or g.is_empty:return
 if g.geom_type==k:yield g
 elif hasattr(g,'geoms'):
    for a in g.geoms:yield from getparts(a,k)
def clean(g):
 if g.is_empty:return Polygon()
 if g.geom_type in ['Polygon','MultiPolygon'] and g.is_valid:return g
 return sh.union_all(list(getparts(sh.make_valid(g)))).buffer(0)
def geo(g):return json.loads(sh.to_geojson(g))if g is not None else None
def obj(p=M):return {f['id']:f for f in read(p/'campus.json')['objects']}
def geos(d):return {i:shape(f['geometry'])for i,f in d.items()if f['geometry']}
def bld(p=M):return {f['uid']:f for f in read(p/'buildings.json')}
def grd(p=M):return {q['kind']:shape(q['geometry']) for q in read(p/'ground.m.json')}
def font(n,b=False):return ImageFont.truetype('C:/Windows/Fonts/msyh'+('bd' if b else '')+'.ttc',n)
if __name__=='__main__':
 fs=obj();gg=geos(fs);B=bld();G=grd();nt=read(M/'network.json');qc=rows(C/'原片到母数据_独立101项.csv');cat=rows(M/'资料索引.csv');asst=read(M/'assets.json')
 checks=read(C/'verify.json');print('objects',len(fs),len(gg),len(B),'surfaces',[(k,round(g.area))for k,g in G.items()])
 print('inputs',len(nt['terminals']),len(nt['segments']),len(qc),len(cat),len(asst['standalone']),Counter(f['screening_status'] for f in cat))
 print('bld',[(k,x['height_m'],x['storeys'])for k,x in B.items()])
 print('network',Counter(z['status']for z in nt['terminals']),Counter(z['relation']for z in nt['junctions']))
 print('QC',Counter(z['结论']for z in qc))
 print('supports',[(i,f['parent'],f['kind'])for i,f in fs.items()if f['kind']in ['level','undercroft','arcade','link','terrace'] and i in gg])
 print('v38',[(n,len(read(V/f'data/{n}.json')['buildings']))for n in ['East','Northwest']])
 print('areas',gg['AOI'].area,G['unknown'].intersection(G['vegetated']).area, G['vegetated'].intersection(sh.union_all([gg[i]for i in gg if i.startswith('CV-T-')])).area)
 watched=[p for p in M.glob('*')if p.is_file()]+list(C.glob('*.csv'))+[U/'raw/campus.png',V/'assets/components.blend',V/'src/build.py',V/'src/prepare.py',V/'data/East.json',V/'data/Northwest.json']
 dump(I/'readonly.json',{str(f):sha(f)for f in watched},True)
 for fn in ['原片到母数据_独立101项.csv','道路端口待查.csv','交叉不联通.csv','图纸控制与留验.csv','水保十桥控制与留验.csv']:shutil.copyfile(C/fn,I/fn)

