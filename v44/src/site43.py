from core import *
def place(book,ver,Z,B,G,pars):
 P=read(D/'placement43.json')
 removed=defaultdict(list)
 for row in list(book.buf):
  group,k,part,m=row
  if k=='BL-I1-court' and 'I1' in P:removed['I1'].append([k,part,m]);del book.buf[row];continue
  for id,t in P.items():
   if t.get('owner',id)!=k:continue
   if (t.get('whole') and part not in t.get('interfaces',[]))or any(s0 in part or s0 in k+' · '+part for s0 in t.get('drop',[])):
    removed[id].append([k,part,m]);del book.buf[row];break
 for k in P:
  if P[k].get('whole'):assert k in removed or k in ('H4','H3'),k
 dump(K/(ver+'_retired.json'),removed,True)
 # Replace the exposed foundation inside the previously over-wide hall proxy with the stone apron. Same ground triangle split.
 for tag,ch in list(book.buf.items()):
  if tag[1]!='GR-foot':continue
  for i,(v,f) in enumerate(list(ch)):
   x,y=v[f,:2].mean(1).T;mask=(x>-566)&(x<-464)&(y>-543)&(y<-463)
   if np.any(mask):
    def subset(ff):
     idx,rev=np.unique(ff.ravel(),return_inverse=True);return (v[idx],rev.reshape(-1,3))
    v2,f2=subset(f[mask]);book.emit(tag[0],tag[1],'双食堂柱下石铺','stone',v2,f2)
    if np.any(~mask):ch[i]=subset(f[~mask])
    else:ch[i]=None
  book.buf[tag]=[u for u in ch if u is not None]
  if not book.buf[tag]:del book.buf[tag]

def landscape(book,ver,Z,B,G,pars):
 import sys
 sys.path.insert(0,str(ROOT/'work/meadow'))
 from meadow43 import MeadowField
 from wings42 import Kit,upper
 cfg=read(D/'meadow43.json'); field=MeadowField(G,cfg)
 # Refine shared edges before evaluating the elevation field, including the long diagonals inside convex lawn patches.
 def refine(a):
  batches=[]
  for i in range(32):
   z=np.sum((a-np.roll(a,-1,axis=1))**2,axis=2);idx=z.argmax(1);mask=z.max(1)>1.18**2
   if not mask.any():batches.append(a);break
   batches.append(a[~mask]);f=a[mask];v=f[np.arange(len(f))[:,None],(idx[mask,None]+np.arange(3)[None,:])%3]
   A,B,C=v.transpose(1,0,2);mid=(A+B)*.5;a=np.concatenate([np.stack((A,mid,C),1),np.stack((mid,B,C),1)])
  else:raise ValueError('lawn refinement')
  pts,f=np.unique(np.round(np.vstack(batches).reshape(-1,3),7),axis=0,return_inverse=True)
  pts[:,2]+=field.delta(pts[:,:2]);return pts,f.reshape(-1,3)
 for tag,ch in list(book.buf.items()):
  if tag[1]!='GR-lawn' or '中'not in tag[0]:continue
  for i,(v,f)in enumerate(ch):
   if not len(v)or v[:,1].min()>-65:continue
   ch[i]=refine(v[f])
 zall=[a[:,2] for tag,ch in book.buf.items() if tag[1]=='GR-lawn'and '中'in tag[0]for a,t in ch]
 elev=np.concatenate(zall);assert elev.max()>.18 and elev.min()<-.035
 pars['meadow43']=dict(zones=len(field.zones),vertices=len(elev),generated_range_m=[float(elev.min()),float(elev.max())],data='master/meadow43.json',units='local m | estimated')
 for k in cfg['wells']:
  g=Z[k];book.plate('17 西翼树池',k,'石材平缘 · 开口随底图','limestone',g.difference(g.buffer(-.135,join_style='mitre')),.067,-.022)
  book.plate('17 西翼树池',k,'树池土面','roofStone',g.buffer(-.134,join_style='mitre'),.018,.002)
 r=read(D/'aprons43.json');w=read(D/'wings42.json')['wings']
 for k,panels in r['frames'].items():
  g=Z[B[k]['foot_id']];t=upper(w[k],g);h=B[k]['diagnostic_height_m']
  for level in sorted({q[4]for q in panels}):
   a=t if level==h else clean(g.difference(t));regs=[p for p in panels if p[4]==level]
   b=sh.union_all([box(*p[:4]) for p in regs])
   # Actual uppermost face, with openings under each inherited bay. No slab across the bays.
   layer='34 机庭与檐口 / '+k
   border=clean(a.difference(a.buffer(-.27,join_style='mitre')))
   z=level+r['edge_height']
   book.plate(layer,k,'立面向上封檐','ceramic',border,z,level+.54)
   book.plate(layer,k,'金属滴水边','alloyLight',border.buffer(.041,join_style='mitre'),z+.084,z-.04)
   # Narrow return shelf around each well and an outer walk, inspired by 06l/06r.
   inner=clean(a.buffer(-.259,join_style='mitre'))
   frame=clean(inner.difference(b.buffer(-.05,join_style='mitre')))
   book.plate(layer,k,'检修道与白框收口','limestone',frame,z+.04,z-.145)
   for l,q in enumerate(regs):
    x,y,X,Y,s=q;panel=box(x,y,X,Y)
    book.plate(layer,k,'设备庭背衬','roofWell',panel,level+.024,level+.005)
    edge=panel.buffer(.142,join_style='mitre').difference(panel)
    book.plate(layer,k,'机庭内壁','subframe',edge,z-.095,level+.01)
    # Service supply and return lines and intermediate cross supports follow bay orientation.
    kit=Kit(book,layer,k);long=X-x>Y-y
    s0,s1,t0,t1=(x,X,y,Y) if long else (y,Y,x,X)
    def pos(s,t):return [s,t] if long else [t,s]
    for side in (.15,.85):
     offset=t0+(t1-t0)*side
     for q0,diam,lift in [(-.23,.26,.63),(.18,.16,.51)]:
      kit.block('并列设备干管 · 外观估计','zinc',(*pos((s0+s1)*.5,offset+q0),level+lift),(*pos(s1-s0-.82,diam),diam))
     for slot in np.arange(s0+1.2,s1-.5,5.4):
      kit.block('双管支架','steel',(*pos(slot,offset),level+.20),(*pos(.136,.98),.41))
    for offset in np.arange(t0+4.1,t1-1.,4.1):
     kit.block('纵向次梁 · 06l间距估计','alloyLight',(*pos((s0+s1)*.5,offset),z-.024),(*pos(s1-s0,.148),.195))
    kit.flush()

def interfaces(book,Z,G):
 # N16 leaves the western elbow unaccounted for. Keep this infill separate from real recovered panels.
 k='E11';layer='74 科研中心 · 接翼估计'
 a=Z['BL-E11-F']
 west=clean(a.intersection(box(-167.7,-163,-126.17,-140.79)))
 link=box(-129.06,-140.87,-126.16,-127.71)
 for g,h in [(west,22.78),(link,9.25)]:
  book.plate(layer,k,'西侧折段 · 外形按楼脚','concrete',g,h,.002)
  book.plate(layer,k,'折段顶托','ceramic',g.buffer(.041),h+.167,h-.16)
  for z in np.arange(1.15,h-2,5.22):
   book.wall(layer,k,'折段后退窗带 · 推定','labGlass',g.buffer(.009,join_style='mitre').boundary,z,min(h-.26,z+3.25))
 book.plate(layer,k,'两翼接缝','ceramic',box(-151.08,-104.43,-129.1,-103.77),9.35,8.91)
 # An independent outside-only plane under the far skyline. Never extend old landscape into the campus.
 outer=box(-6500,-6500,6500,6500).difference(Z['AOI'].buffer(.02))
 book.plate('72 校外 · 远景示意','M43-FAR','校界以外衬底 · 不赋路权','underTree',outer,-.14)

