from core import *
def load(ver,s):
 d=np.load(K/(ver+'_'+s+'.npz'));return d['v'][d['f']].astype(float)
def height(T,p):
 d=T[:,:2]-T[0,:2];v=p-T[0,:2]
 return v@np.linalg.solve(d[1:],T[1:,2]-T[0,2])+T[0,2]
def horizontal(T,side=None):
 n=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0])[:,2]
 if side is None:return T[abs(n)>1.e-7]
 return T[n*side>1.e-7]
def wallcut(T,z):
 T=T[(T[:,:,2].min(axis=1)<z)&(T[:,:,2].max(axis=1)>z)]
 pts=[]
 for i,t in enumerate(T):
    pp=[]
    for a,b in zip(t,t[[1,2,0]]):
        if (a[2]-z)*(b[2]-z)<0:pp.append(a[:2]+(b[:2]-a[:2])*(z-a[2])/(b[2]-a[2]))
    if len(pp)==2:pts.append(pp)
 return sh.multilinestrings(pts)
def run(ver):
 z=geos(obj(D));b=bld(D);ramp=load(ver,'deck');lane=load(ver,'red')
 # Query all lowest slab triangles by the mesh bounds, then pair to every underlying red triangle.
 lower=horizontal(ramp,-1);road=horizontal(lane,1)
 lo=sh.polygons(lower[:,:,:2]);pa=sh.polygons(road[:,:,:2]);pairs=sh.STRtree(pa).query(lo,predicate='intersects')
 vals=[];areas=[]
 for i,j in pairs.T:
    poly=lo[i].intersection(pa[j])
    if poly.area<1e-6:continue
    p=sh.get_coordinates(poly);vals.extend(height(lower[i],p)-height(road[j],p));areas.append(poly)
 assert len(vals)>0
 portal=wallcut(load(ver,'H3'),1.618);survey=z['BL-H3-portal'];x,y=survey.centroid.coords[0];clip=box(x-.35,y-3.0,x+16.05,y+3.0)
 cut=portal.intersection(clip)
 cross=load(ver,'cross')
 check={'K01':{'min_model_gap_m':min(vals),'max_model_gap_m':max(vals),'overlap_ground_m2':sh.union_all(areas).area,'all_projected_vertices':len(vals),'status':'all lower faces vs lane triangles; not field clearance'},'H3':{'portal_band_geometry_present':not cut.is_empty,'projection_contact_m':round(cut.length,3),'note':'栅门时相与门洞开口分别核对。'},'science_gallery':{'soffit_m_min':float(cross[:,:,2].min())}}
 footprints=[]
 for id in ['H3','H4','F8']:
    t=load(ver,id);g=z[b[id]['foot_id']]
    for h in [1.615,7.85,17.2]:
        p=wallcut(t,h);bb=np.array(p.bounds)
        reach=1-p.difference(g.buffer(2)).length/max(p.union(p).length,.0001)
        footprints.append([id,h,np.round(bb,2).tolist(),round(reach,4),round(p.difference(g.buffer(2)).length,1)])
 table(K/(ver+'_外壳截面.csv'),['主体','截面高','截面外包','2m内截线占比仅检视','2m外截线m重复构件未合并'],footprints)
 dump(K/(ver+'_clearance.json'),check,True);print(check);print(footprints[:3])
if __name__=='__main__':run(sys.argv[1])

