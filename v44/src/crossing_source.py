"""Recover named full-size bridge assemblies from the read-only V37.1 Studio & V38 extraction.
Store editable station/lateral/section coordinates, original faces and material slots."""
from core import *
from scipy.interpolate import CubicSpline
from scipy.ndimage import gaussian_filter1d
from scipy.spatial import cKDTree
A=Path('work/audit');J=read(A/'donors.json');hist=read(W/'v37/revision/final-bridge-screen.json')['axes']
out=Path('assets/structure44');out.mkdir(exist_ok=True,parents=True)
br={int(x['id'][-2:]):x for x in read(D/'bridges.json')}
O=obj(D);Z=geos(O)
def R(a,b):return list(range(a,b+1))
def src(k):return np.load(A/f'{k}.npz')
def lib(k):return J[str(k)]
def prep_axis(xs):
 l=LineString(xs);s=np.linspace(0,1,481);q=sh.get_coordinates(sh.line_interpolate_point(l,s,normalized=True))
 return np.c_[gaussian_filter1d(q[:,0],2),gaussian_filter1d(q[:,1],2)]
def local(V,p):
 # project using nearest point on either segment adjacent to the closest sampled centre.
 ds=np.linalg.norm(np.diff(p,axis=0),axis=1);s=np.r_[0,np.cumsum(ds)];u=np.diff(p,axis=0)/ds[:,None]
 t=cKDTree(p).query(V[:,:2])[1];inds=np.clip(np.c_[t-1,t],0,len(ds)-1)
 vec=V[:,None,:2]-p[inds];al=(vec*u[inds]).sum(2);r=np.clip(al,0,ds[inds]);d2=((vec-r[:,:,None]*u[inds])**2).sum(2)
 rr=np.arange(len(t));ix=d2.argmin(1);g=inds[rr,ix];a=al[rr,ix];d=vec[rr,ix];n=u[g]
 return (s[g]+a)/s[-1],-n[:,1]*d[:,0]+n[:,0]*d[:,1]
def export(id0,code,items,main,start,rise,width,recipe,evidence,axes=None):
 k='HY-BR-%02d'%id0;real=Z[k];target=np.array(real.coords)
 if axes is None:
  line=np.array(hist[code])
  if (line[-1]-line[0])@(target[-1]-target[0])<0:line=line[::-1]
  if code=='N0':raise ValueError()
  if code in ('E1','W2'):line=np.array(next(t['centre'] for t in read(W/'v27/routes.json') if t['id']==code)) if code=='E1'else line
 else:line=np.array(axes)
 a=prep_axis(line);v=src(main)['v'];s,b=local(v,a)
 lo,hi=np.quantile(s,[.003,.997])
 if code=='N0':lo,hi=local(np.array([[-17.37,355,0],[-17.37,243,0]]),a)[0]
 t=(s-lo)/(hi-lo)
 # scale lateral station with the actual bearing walls, not the hidden approach mask.
 width0=float(np.ptp(b))
 if code=='N0':width0=23.90
 if code in ['W1','N3','N2','S1','S2','N5','W2','S3']:
  width0=float(np.percentile(b,99.6)-np.percentile(b,.4))
 length=real.length;rec=dict(id=k,source_group=code,source_deck=main,former_rule=br[id0]['diagnostic_rule'],section=recipe,assembled_width_m=width,donor_width_m=round(width0,2),crest_est=rise,reference=evidence,source_line=line.tolist(),parts=[],length_m=length,confirmed='跨越存在、走向及桥面类别，构造见所列影像',estimate='各跨分配、坡度、构件放样和桥头过渡为可撤估计。设计文件不作实测。')
 print(id0,code,'length',round(LineString(line).length,1),round(length,1),'width',round(width0,2),width,'ends',round(lo,3),round(hi,3))
 for key in items:
  r=lib(key);raw=src(key);v=raw['v'].astype(float);f=raw['f'];m=raw['ma'];n=str(key)
  t,b=local(v,a);t=(t-lo)/(hi-lo);u=np.clip(t,0,1)
  z0=start[0]+start[1]*np.sin(np.pi*u)**(1.52 if code=='E1' else 2)
  if code=='W1':z0=start[0]+start[1]*4*u*(1-u)
  if code=='N0':
   # actual preserved overlay begins at z=.178, above the archived concrete beam.
   z0=.177+.633*np.sin(np.pi*u)**2
   if key==5484:
    yy=np.round(v[:,1],2);s0=v[:,2]
    # Re-space the entire sixth bearing bent away from the modern T22 running lane.
    vert=np.unique(f[m==1]);mask=np.zeros(len(v),bool);mask[vert]=True
    m0=mask&(abs(t-.667)<.023);t[m0]-=.066
  lat=b*width/width0;dz=v[:,2]-z0
  if code=='N0':lat=(v[:,0]+17.37)*width/23.90
  f0=out/(k+'_'+n+'.npz')
  np.savez_compressed(f0,s=t.astype('f'),b=lat.astype('f'),dz=dz.astype('f'),f=f.astype('i'),ma=m.astype('i'))
  role='surface' if key==main else 'structure'
  if '栏板'in r['name']or '望柱'in r['name']:role='rail'
  if '构架'in r['name']:role='frame'
  if '墩台'in r['name']:role='pier'
  if key in [4298,4358]or '花槽'in r['name']:role='planter'
  rec['parts'].append(dict(file=f0.as_posix(),i=n,archive=r['source'],name=r['name'],role=role,materials=r['mats'],sha=sha(f0),raw_sha=sha(A/f'{n}.npz')))
 return rec
records={}
def rec(i,*a,**kw):records['HY-BR-%02d'%i]=export(i,*a,**kw)
rec(1,'N3',R(4432,4437),4437,[.127,.563],.565,6.2,'gallery','68_cover、66_nw、SAT25；弧顶白肋、通透栏和花槽。北桥归属依现轴及入口关系推断。')
rec(2,'N2',R(4427,4431),4431,[.127,1.03],1.03,3.6,'carved','65_rail、66_stone，V27 石拱、粉白浮雕栏和望柱。')
rec(7,'W2',R(4478,4482),4482,[.127,.548],.544,5.72,'red','SAT25 与06西南侧曲汊，水保6号桥。保留红色曲面、边梁与栏杆。')
rec(8,'S1',R(4454,4459),4459,[.184,.586],1.6,11.98,'fire','03_axis、06_fire，水保4号桥。使用西侧实物组，长度按设计51米并以石铺范围定引段。')
rec(9,'S2',R(4460,4465),4465,[.184,.586],1.6,11.98,'fire','03_axis、06_fire，水保3号桥。东侧实物组，设计59米，影像可辨桥面短于设计引段。')
rec(13,'E6',R(4418,4421),4421,[.184,.314],.39,10.66,'motor','27_east、37f 与 V38 K04。原 E6 两侧石铺、护栏、承台、箱梁和漆线，体育中心北路跨渠。')
rec(17,'E1',R(4408,4412),4412,[.127,2.964],2.9,9.1,'ribbon','mid66、mid6 与 66_bend，曲桥跨两汊，中央红径下穿。高程及净空估计。')
rec(18,'N0',[5484,4299,4300,4298,4358],4300,[.177,.633],2.05,24.05,'north','under66、66_stepped、V39 HY-BR-18-D、V26中轴桥、V37.1中洲。原裙边和混凝土排架适应新岸位，非南侧木栈桥。',axes=[[-17.37,355],[-17.37,243]])
rec(19,'W1',[4475,4476,4477,291,290],4477,[.128,.30],.452,10.54,'truss','19_deck、19_steps、06_truss。沿用旧中央台阶和双侧通道、V28花槽。水保5号桥留验差8.26m，走向优先现状。')
rec(25,'S3',R(4466,4469),4469,[.127,.222],.18,4.0,'wood','V37.1 S3、s3plane6、SAT25 小岛窄口，水保10号桥设计高程存在口径差。')
for i,letter,ids in [(3,'N',range(2,8)),(4,'N',range(8,14)),(10,'E',range(6,13)),(11,'E',range(13,20)),(12,'E',range(20,27)),(13,'E',range(27,34))]:
 k='HY-BR-%02d'%i
 data=[]
 for num in ids:
  n=letter+str(num);r=lib(n);f=out/(k+'_'+n+'.npz');shutil.copyfile(A/(n+'.npz'),f)
  data.append(dict(i=n,file=f.as_posix(),archive=r['source'],name=r['name'],materials=r['mats'],sha=sha(f),role=r['mats'][0],native_world=True))
 if k not in records:
  b=br[i];records[k]=dict(id=k,source_group='V38 '+data[0]['name'].split('/')[1],section='v38',assembled_width_m=b['apparent_width_m'],crest_est=b['rise_m'],reference=b['source']+'；'+b['notes'],estimate='V38 实景拟合但支座、纵断及横向分带为估计',parts=[])
 records[k]['v38']=data
for i,b in br.items():
 if b['id'] not in records:
  records[b['id']]=dict(id=b['id'],section='unresolved' if i==23 else 'bankbeam',reference=b['source']+'；'+b['notes'],assembled_width_m=b['deck_width_m'],crest_est=b.get('head_delta_m')or .24,parts=[],estimate='护栏与支承按类型适配。桥位优先当前北向底图；尺寸待核。')
for k,t in records.items():
 i=int(k[-2:]);t['allow']=i!=23;t['former_rule']=br[i]['diagnostic_rule'];t['axis_id']=k;t['deck_id']=k+'-D'
 if i==20:t.update(assembled_width_m=9.2,crest_est=.27,reference='66_white、SAT25 x1624–1913 y1288–15xx，F17外西接红径平桥；与01廊桥不同，保留独立短跨。'.replace('15xx','1590'))
 if i==23:t.update(allow=False,estimate='西界暗带属性未确认。暂不立桥，不作开通或涵洞判断。')
dump(D/'crossings44.json',dict(records=records,levels={'HY-BR-18':[-321.33943,79.36852,1.54,16,34],'HY-BR-17':[-125.49503,63.90712,.86,8,22]},basis='V39桥轴与桥面 + V40工程断面设计优先 + V37.1/V38真实部件。局部道路0、水面−3。下穿红径相对下调值为显示估计。'),True)
