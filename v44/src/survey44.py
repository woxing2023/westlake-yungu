"""One-time measured boundary amendment, recorded in master. Never called in a production rebuild."""
from core import *
def change():
 dst=D/'repairs44.json'
 if dst.exists():raise FileExistsError(dst)
 O=read(D/'campus.json');T={t['id']:t for t in O['objects']};Z=geos(T)
 raw=read(D/'ground.m.json');G=grd(D);old={};edits={}
 def consume(crop,keys,final):
  buf=[]
  for key in keys:
   g=G[key]
   if g.intersects(crop):
    s=clean(g.intersection(crop));buf.append(s)
    G[key]=clean(g.difference(crop))
  q=clean(sh.union_all(buf));G[final]=clean(G[final].union(q))
  return q
 def setface(key,geom,reason,axis,width):
  previous=Z[key];t=T[key];old[key]=dict(geometry=t['geometry'],prior=t['properties'])
  t.update(source='V39/raw/campus.png · Vantor 2025-02-24 / '+reason,geometry=geo(geom),bounds_px=px(geom).bounds,bounds_m=geom.bounds,notes=reason)
  t['properties'].update(projection_area_m2=round(geom.area,3),method='2025底片正交取边；过路口处遵循原片可见材质，通行权未知',width_prior_m=width)
  r=T[t['parent']];r['properties'].update(observation44=t['id'],display_axis_px=axis,reference_only=True)
  r['notes']='V39 线路用于交会索引，宽、边缘与本色面按 '+key+'。地面与通行权分开，不把平交处全涂为路径色。'
  edits[key]=dict(old_area=previous.area,area=geom.area,bounds=px(geom).bounds,axis_px=axis,source=t['source'])
 # The construction-crane site in the 2025 capture does not resolve the last few metres on either side.
 q=poly('2249.4 1791.1 2282 1791.15 2335 1791.3 2335 1799.3 2250 1799.5')
 g=consume(q,['planting','path'],'path')
 setface('SF-T23',g,'u2270–2310 原片明度剖面，v1791–1799 石径约2.1米；西端临施工区，两端止于路缘。',[[2250,1795.2],[2335,1795.2]],2.1)
 # Red transverse strip visible across the paved gate only. Do not extend it beneath either dark building shadow.
 a=Z['SF-S20'];consume(a,['red'],'road')
 q=poly('1974 3903 2000 3902 2150 3901 2350 3901 2432 3901 2546 3903 2546 3912 2360 3911 2170 3913 1974 3913')
 g=consume(q,['road','red'],'red')
 setface('SF-S20',g,'u1974–2546，v3901–3913，广场可见红褐色过车带。两侧深阴影内延长段未确认，保留底层通行关系。',[[1974,3908],[2170,3907],[2370,3906],[2546,3907.5]],2.7)
 # Separate the asphalt road from the triangular red flaring at the west end of W2.
 q=poly('1088 3053 1123 3052.2 1144 3052.4 1162 3054.3 1163 3066 1154 3074 1126 3077 1117 3069 1106 3061')
 geom=consume(q,['A-review','C-interface','C-seams','C-crown','D-green','red','road'],'red')
 back=Z['SF-T07W'].intersection(G['red']).intersection(poly((1023,3022,1165,3059)))
 g=clean(geom.union(back))
 setface('SF-T07W',g,'u1088–1163，v3052–3077。曲线状红铺口，交会中间保留黑路面。桥头位置按新桥轴。',[[1033,3029],[1088,3054],[1159,3063]],3.2)
 for k,m in [('SF-NP09b','red'),('SF-NP10b','red'),('SF-T10a','road')]:
  r=T[k];old[k]=dict(kind=r['kind'],properties=r['properties'].copy())
  r['kind']=m;r['properties'].update(material=m,surface_assignment='ground.m.json · GR-'+m)
  r['notes']='路权与路面分开。V38 边线 / SAT25 交会处核对，路面共用。';T[r['parent']]['properties']['material']=m
 for row in raw:
  k=row['kind'];g=G[k];assert g.is_valid
  row['area_m2']=round(g.area,5);row['geometry']=geo(g)
  if k=='red':row['reason']+=' / V44 南门横向红带与西弯桥扇形接头，保持平交'
  if k=='path':row['reason']+=' / V44 图书中心东侧短径，以实景边缘为准'
  if k in ('road','red','path')and 'LIP-'+k in T:
   r=T['LIP-'+k];r['geometry']=geo(g.boundary);r['properties']['length_m']=round(g.boundary.length,3);r['source']='V44 ground.m.json#GR-'+k
 v=read(D/'vegetation.json');moves=[]
 for r in v['sites']:
  if not g.is_empty and -330<r[1]<-307 and -18<r[2]<-13 and r[0]=='SF-Ngrass2':
   prior=r[1:3];new=[r[1],-18.8 if r[2]<-15 else -11.41]
   if G['planting'].contains(Point(new)):
    r[1:3]=new;moves.append([r[0],prior,new]);r[-1]+='；V44 避让实景横穿短径，树位仍为估计'
 lamps={'FAC-L0':[[-291.6,-70.4],[-276.4,-71.02],[-260.4,-75.7]],'FAC-L3':[[-513.87,246.19]],'FAC-L4':[[-535.7,-503.69],[-528.4,-503.57]]}
 for key,loc in lamps.items():
  for pt in loc:
   for k in ['road','water','foot','red']:assert G[k].distance(Point(pt))>.25,(key,pt,k)
  T[key]['properties'].update(placement_estimate=loc,source_object='recovered.json / lantern',condition='灯带有据，型号、数量、灯位待测，暂借 V27 4.26 米庭院灯')
 for k in range(7):
  r=T['HY-Q'+str(k)]
  r['properties'].update(binding='DOCBANK-D / D2'if k in (1,2,3) else 'nearest water line within 2.1m',precision='线位约束，石脚及压顶尺寸估计')
 O['revision']+=1
 dump(D/'campus.json',O);dump(D/'ground.m.json',raw);dump(D/'vegetation.json',v)
 z=read(D/'crossings44.json')
 for k,n,b in [('08',51,4),('09',59,3)]:
  r=z['records']['HY-BR-'+k];r['reference']=f'03_axis、06_fire，水保{b}号设计参考{n}米，可能含引段。按现状影像可辨轴长{Z[r["id"]].length:.1f}米重配，支座与分跨暂定。'
 dump(D/'crossings44.json',z,True)
 dump(dst,dict(replaced=old,active=edits,tree_relocation=moves,lamps=lamps,levels='layout estimated; ground follows datum'),True)
 print(edits,moves)
if __name__=='__main__':change()
