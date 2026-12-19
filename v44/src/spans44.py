"""Full-quality bridge assembly. The top surface, underside, supports, approaches and grade-separated trail remain different geometry."""
from meshes import *
from scipy.interpolate import CubicSpline
from scipy.ndimage import gaussian_filter1d
from functools import lru_cache
@lru_cache(None)
def spec():return read(D/'crossings44.json')
@lru_cache(None)
def native():return read(D/'surfaces44.json')['index']
def load_controls(p):
 p['lower44']=list(spec()['levels'].values())
 return p
class Span:
 def __init__(self,book,b,Z,params):
  self.id=b['id'];self.n=int(self.id[-2:]);self.book=book;self.b=b
  self.t=spec()['records'][self.id];self.width=self.t['assembled_width_m']
  self.Z=Z;self.axis=g=Z[self.id];self.L=g.length;self.pars=params
  self.a,self.e=groundZ(np.array([g.coords[0],g.coords[-1]]),params)
  self.t0=np.linspace(0,1,max(16,round(self.L/.45))+1);p=sh.get_coordinates(sh.line_interpolate_point(g,self.t0,normalized=True))
  if self.n in (7,10,17):
   pp=gaussian_filter1d(p,2,axis=0,mode='nearest')
   pp[0]=p[0];pp[-1]=p[-1];p=pp
  self.fn=CubicSpline(self.t0,p)
  self.layer='20 桥梁 / '+self.id
 def xyz(self,s,d=0,z=0):
  s=np.asarray(s);p=self.fn(s);q=self.fn(s,1);q=q/np.maximum(1e-6,np.linalg.norm(q,axis=-1,keepdims=True));n=np.stack([-q[...,1],q[...,0]],axis=-1)
  return np.concatenate([p+n*np.asarray(d)[...,None],(self.top(s)+z)[...,None]],axis=-1)
 def top(self,t):
  u=np.clip(np.asarray(t),0,1);n=self.n
  base=(1-u)*self.a+u*self.e
  h=self.t.get('crest_est')or 0.
  if n==18:
   # shallow asymmetric two-channel viaduct crest. Slopes are inferred, not measured.
   crown=np.interp(u,[0,.29,.65,.83,1],[0,.24,.50,.75,1]);return base+.012+h*np.sin(np.pi*crown)**1.4
  if n==17:return base+.012+h*np.sin(np.pi*u)**1.52
  if n in [8,9,6,5,7,19,21,22,24,25]:
   h=self.b['deck_to_water_m']-3.-(self.a+self.e)/2
   if n==25:h=.16
  if n==19:return base+.012+h*4*u*(1-u)
  return base+.012+h*np.sin(np.pi*u)**2
 def strip(self,name,mat,left,right,bottom,top,t=None):
  if t is None:t=self.t0
  p=np.vstack([self.xyz(t,d,h)for d,h in [(left,bottom),(right,bottom),(right,top),(left,top)]])
  m=len(t);f=[];i=np.arange(m-1)
  for l in range(4):
   a=l*m+i;b=(l+1)%4*m+i;f.append(np.c_[a,b,b+1,a+1])
  f.append(np.array([[0,3*m,2*m,m],[m-1,2*m-1,3*m-1,4*m-1]]))
  self.book.emit(self.layer,self.id,name,mat,p,np.vstack(f))
 def beam(self,name,key,s,d,z,S0,D0,Z0,w,h=None):
  p=self.xyz(s,d,z);q=self.xyz(S0,D0,Z0)
  if np.linalg.norm(p-q)<.001:return
  self.book.seg(self.layer,self.id,name,key,p,q,w,h)
 def cross(self,name,key,t,l,r,h,w,depth):self.beam(name,key,t,l,h,t,r,h,w,depth)
 def send(self,part,mat,v,f):
  if not len(f):return
  select,rev=np.unique(f.ravel(),return_inverse=True)
  self.book.emit(self.layer,self.id,part,mat,v[select],rev.reshape(-1,3))
 def load_old(self):
  n=self.n
  for p in self.t['parts']:
   assert sha(p['file'])==p['sha']
   a=np.load(p['file']);s=a['s'].astype(float);off=a['b'].astype(float);dz=a['dz'].astype(float)
   # Substructure offsets below foundation level terminate in the river bed; never drag old shore mesh with them.
   if n==18 and p['i']=='5484':
    far=dz< -4.5;dz[far]=-3.56-self.top(s[far])
   if n in (7,17,19,2,8,9,13):
    under=dz< -4.;dz[under]=-3.58-self.top(s[under])
   if n==17 and p['role']=='pier':
    # The island has its own running surface. Keep bearing centres away from it.
    for centre,to in [(.42,.342),(.58,.686)]:
     mask=abs(s-centre)<.047;s[mask]+=to-centre
   if n==19 and p['role']=='planter':dz+=.012
   if n==18 and p['i']=='4300':
    # The two paving bands have a recess, so lift the whole worn surface together clear of the mortar bed.
    dz+=.046
   v=self.xyz(s,off,dz);f=a['f'];ma=a['ma']
   for j,m in enumerate(p['materials']):
    group={'surface':'行走面','rail':'原栏杆','frame':'原构架','structure':'梁体与侧缘','pier':'支承','planter':'花箱'}[p['role']]
    if n==18 and p['i']=='5484' and j==1:group='桥墩及横隔梁'
    tag=group+' '+p['i']+'·'+m.split(' · ')[-1][-13:]
    self.send(tag,'@'+native()[m],v,f[ma==j])
 def v38(self):
  for p in self.t['v38']:
   if self.n in [3,4,10]and p['role']!='cement':continue
   if self.n==13 or (self.n==11 and p['role']in ('metal','white','pearl')):continue
   a=np.load(p['file']);v=a['v'].astype(float);f=a['f'];key=p['role']
   if self.n in [11,12]:v[:,2]+=.012
   tag={'cement':'支承','metal':'立柱和栏片','white':'拱肋与边梁'if self.n==11 else'边梁','pearl':'扶手','road':'行走面','yellow':'中心虚线','soffit':'箱梁底面'}[key]
   self.send('V38 '+tag+' '+p['i'],dict(cement='concrete',metal='silver',pearl='alloyLight',white='limestone',road='asphalt',soffit='subframe',yellow='yellow')[key],v,f)
 def rails(self,l,r,lo=.018,hi=.982):
  t=self.t0;w=r-l;post=np.linspace(lo,hi,1+max(2,round((hi-lo)*self.L/1.8)))
  for d in [l+.115,r-.115]:
   self.strip('外缘实心防撞槛','limestone',d-.13,d+.13,-.24,.176)
   self.strip('银灰抓扶','alloyLight',d-.049,d+.049,1.137,1.224)
   for z in (.41,.88):self.strip('中横档','zinc',d-.026,d+.026,z,z+.048)
   for u in post:self.beam('主立柱','zinc',u,d,.142,u,d,1.19,.081)
   for u in np.arange(lo,hi,.146/self.L):self.beam('栏片分隔','silver',u,d,.18,u,d,1.151,.022,.035)
 def bases(self,span0,span1,depth,spanw=None):
  w=(spanw or self.width)*.5
  for t in (span0,span1):
   self.cross('承台帽梁','concrete',t,-w+.14,w-.14,-depth-.23,1.07,.51)
   for d in [-.56*w,.56*w]:
    self.beam('承台墩柱','concrete',t,d,-3.47-self.top(t),t,d,-depth-.24,.72,.88)
    self.cross('板式支座','subframe',t,d-.52,d+.52,-depth+.02,.66,.13)
 def typical(self):
  n=self.n;w=self.width*.5;motor=n in [5,21,22,24];web={5:1.,6:.5,20:.52,21:1.2,22:1.,24:1.17}[n];z=web
  if n in [5,21]:z=web+(np.abs(self.t0-.5)*2)**3*(.5 if n==5 else .21)
  self.strip('连续主梁及腹板','concrete',-w+.223,w-.223,-z,-.112)
  self.strip('行走面 · 实铺板面','asphalt'if motor else 'stone',-w,w,-.132,0.)
  for side in [-1,1]:
   d=side*(w-.235)
   self.strip('边梁封口','limestone',d-.222,d+.222,-.577,.03)
   self.strip('檐下滴水线','subframe',d-.19,d+.19,-.645,-.538)
   if motor:
    d=side*(w-.84);self.strip('抬高检修边道','stone',d-.61,d+.61,.001,.13)
    d=side*(w-1.48);self.strip('收边石','limestone',d-.095,d+.095,-.018,.159)
    d=side*(w-1.77);self.strip('车道边缘线','white',d-.062,d+.062,.002,.006)
  if motor:
   for sa in np.arange(1.5,self.L-1.9,5.65):
    self.strip('中心短线 · 依现状分段','yellow',-.065,.065,.002,.006,np.array([sa,sa+2.64])/self.L)
  else:
   for sa in np.arange(.6,self.L-.1,.62):
    self.cross('铺板横缝','seam',sa/self.L,-w+.26,w-.26,.002,.013,.006)
  self.rails(-w,w)
  for t in (.035,.965):
   self.cross('桥端接缝','steel',t,-w+.26,w-.26,.004,.112,.011)
   for dt in [-.055,.055]:self.cross('伸缩条','silver',t+dt/self.L,-w+.26,w-.26,.01,.019,.008)
  self.bases(.048,.952,web)
 def detail(self):
  n=self.n;w=self.width*.5
  if n in [3,4,10,11,12]:self.v38()
  if self.t['parts']:
   self.load_old()
   # A waterproof mortar bed spans the open joints beneath individual salvaged pavers. Exposed ends seat in a return.
   if n in (1,2,7,8,9,13,17,18,19,25):
    self.strip('行走面下连续找平与支承层','stone' if n!=7 else 'red',-w+.14,w-.14,-.128,-.003 if n==18 else -.023)
   if n in (1,2,7,13,25):
    for e in (0,1):
     a=min(.049,1.28/self.L);ts=np.linspace(0,a,7) if not e else np.linspace(1-a,1,7)
     self.strip('行走面 · 端部压板','zinc' if n==13 else 'stone',-w+.15,w-.15,-.163,-.009,ts)
   if n==19:
    # Two side lanes carry the level walk past the central stairs, the truss itself contains risers.
    for sign in [-1,1]:
     for h in [.45,.84,1.13]:self.strip('桁架侧向护栏','silver',sign*(w-.16)-.032,sign*(w-.16)+.032,h,h+.059)
     for u in np.linspace(.01,.99,42):self.beam('桁架外侧立柱','silver',u,sign*(w-.16),0,u,sign*(w-.16),1.18,.056)
  if self.t['section']=='bankbeam':self.typical()
  if n in [11,12]:
   for s in [-1,1]:
    d=s*(w-.416)
    self.strip('实景白色边线','white',d-.066,d+.066,.004,.009)
    self.strip('白色收口下檐','alloyLight',s*(w-.14)-.085,s*(w-.14)+.085,-.69,-.49)
    for t in (.055,.945):self.cross('桥台分界','zinc',t,-w+.27,w-.27,.008,.092,.012)
   if n==11:
    # The two arch toes sit outside the carriageway. Separate transverse bearing seats anchor the arch tips.
    for t in [0.,1.]:
     for d in [w+.16,-w-.16]:
      self.beam('白肋拱脚','concrete',t,d,-3.23,t,d,-1.7,1.02,.98)
   if n==12:
    for d in [-1,1]:
     a,b0=sorted([d*(w+.02),d*(w+1.32)])
     self.strip('侧向石铺板 · SAT25浅边','stone',a,b0,-.45,.125)
     self.strip('外侧挑板暗梁','concrete',a+.15,b0-.15,-.73,-.435)
     q=d*(w+1.23)


  if n in [18,17,1,2,7,13,19,25,8,9]:
   for t in (.012,.988):self.cross('接岸防水缝','zinc',t,-w+.22,w-.22,.016,.064,.011)
  if n==19:self.bases(.075,.944,.618)
  if n==25:self.bases(.09,.92,.567)
def build(book,b,Z,pars):
 if not b['allow_deck']:
  book.gaps.append([b['id'],'西界暗带跨越属性有冲突，不作通行认定']);return
 st=Span(book,b,Z,pars)
 st.detail()
 transferred(st)

def transferred(st):
 base=Path('assets/structure44')
 if st.n==11:
  a=np.load(base/'arch37.npz')
  for i in (1670,1671,1669):
   raw=np.load(base/('donor_%s.npz'%i));v=raw['v'];u=v[:,1].astype(float);x=v[:,0]-np.interp(u,a['y'],a['x']);orig=np.interp(u,a['y'],a['z'])
   s=(121.-u)/70.;lat=(x-np.sign(x)*(.5*10.74-st.width*.5))
   dz=v[:,2]-orig
   if i==1671:
    # The outer leaves of the arch stay independent of the V38 bearing curb.
    s=(119.-u)/66.;dz=np.where(v[:,2]<-1,np.maximum(dz,-3.1-st.top(s)),dz)
   p=st.xyz(s,lat,dz);f=raw['f'];m=raw['ma']
   if i==1669:
    mask=(m==0)&(u[f].mean(1)>58)&(u[f].mean(1)<115)&(np.ptp(x[f],1)>2.8)
    if mask.any():st.send('原桥台分界漆带','white',p,f[mask])
    continue
   for ix,mat in enumerate(raw['mats']):
    mask=m==ix
    if i==1671:mask &= (ix==2)
    if np.any(mask):st.send(('V37.1 白肋拱脚与斜腹杆'if i==1671 else'V37.1 连续扶手和五道栏杆')+' / '+str(i),'@'+native()[str(mat)],p,f[mask])
  for side in (-1,1):
   d=side*(st.width*.5-.13)
   st.strip('栏下挡脚石','limestone',d-.145,d+.145,-.452,.136)
 if st.n==12:
  for i in range(990,1000):
   raw=np.load(base/('donor_%s.npz'%i));v=raw['v'];f=raw['f'];m=raw['ma']
   y=v[:,1].astype(float)
   if i>=994:
    # Match the two original handrail axes separately to the outer edges of the two raised sidewalks.
    X=np.round(y,1);centers=np.unique(X)
    x=v[:,0];k=1 if i<=996 else -1
    cx=np.polyval(np.polyfit(y,x,1),y)
    lat=k*(st.width/2+1.23)+(x-cx)
    s=.025+.95*(y.max()-y)/max(.1,np.ptp(y));dz=v[:,2]-.028
   else:
    s0=.72 if i in (990,991)else .12
    s=s0-(y-y.mean())/st.L;lat=v[:,0]-(v[:,0].min()+v[:,0].max())*.5;dz=np.maximum(-3.38-st.top(s),v[:,2]-.07)
   p=st.xyz(s,lat,dz)
   for j,mat in enumerate(raw['mats']):st.send(('V34 银色栏板与立杆'if i>=994 else'V34 横向承重梁与墩座')+' / '+str(i),'@'+native()[str(mat)],p,f[m==j])


