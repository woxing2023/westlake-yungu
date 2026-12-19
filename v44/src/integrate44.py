from core import *
import importlib
def component(name):
 sys.path.insert(0,str(ROOT/'work'/name));return importlib.import_module(name+'44')
def apply(book,G,Z,B,p,ver):
 facts=read(D/'facts44.json')
 for rel,digest in facts['required_modules'].items():assert sha(rel)==digest,rel
 info={}
 for name in facts['components']:
  dep=component(name);print('apply',name,flush=True);info[name]=dep.apply(book,G,Z,B,p)
 if (ROOT/'src/banks44.py').exists():
  import banks44
  banks44.apply(book,G,Z,B,p)
 import quay44
 quay44.add(book,Z,G,p)
 dump(K/(ver+'_integrate.json'),info,True)
def register():
 C=read(D/'cameras.json')
 names=['street','stairs']
 if Path('work/college/college44.py').exists() and Path('work/college/ready44').exists():names.append('college')
 for name in names:
  m=component(name)
  if name!='college':C.update(m.prepare()['cameras'])
 for k,a,b,f in [('B19Side',[-545,-433,6],[-517,-445,1.7],76),('B19Steps',[-521,-467,1.66],[-521,-438,2.1],70),('B17Run',[-152,64,1.65],[-124,64,.2],79),('B18Walk',[-324,159,1.7],[-324,87,1.5],70),('B10Side',[-70,-65,8],[-55,-20,1],87),('B13Walk',[-45,-185,1.65],[8,-187,1],71),('B03',[-493,8,6],[-493,40,0],73),('B04',[-558,-77,3],[-563,-60,0],78),('B05',[-647,-132,11],[-609,-154,.3],58),('B06',[-629,-306,6],[-645,-323,0],67),('B09',[-230,-542,12],[-257,-517,1.3],74),('B22',[-111,-502,10],[-115,-472,0],83),('B24',[-765,-312,9],[-795,-330,.5],58),('LibraryStep',[-341,-98,18],[-380,-39,6],72),('Library47',[-337,-31,8.02],[-395,-16,8],74),('StairSouth',[-402,-104,18],[-400,-41,7.5],73)]:
  C[k]=dict(eye=a,target=b,fov=f,size=[1140,684],role='V44 现场结构与层次复核')
 for k,a,b,f in [('HWest',[65,-68,13],[89,-48,.6],72),('Heye',[72,-55,1.64],[105,-46,1.21],79),('Htop',[90,-50,102],[90,-50,0],61),('B02low',[-499,199,5],[-476,219,1],68),('B07low',[-553,-366,19],[-582,-338,0],69),('LibSW',[-462,-68,6],[-428,-54,4.6],68),('LibSide',[-409,-126,14],[-406,-30,8],76),('LibFront',[-357,-19,7.6],[-382,-19,8],83),('LibN',[-362,28,1.68],[-361,-2,5.1],64),('LibTurn',[-391.75,-45,13.5],[-391.75,-24,13.6],69)]:
  C[k]=dict(eye=a,target=b,fov=f,size=[1260,756],role='V44 确认实际外景及接面')
 for k,a,b,f in [('SouthBand',[-370,-576,7],[-335,-558,0],79),('ShortPath',[-308,-33,5.5],[-321,-14,.7],70),('NorthBank',[-474,102,3],[-448,82,.4],77),('W2head',[-646,-367,10],[-621,-335,0],74),('ShoreE',[79,-561,6],[93,-536,-.4],74),('Bridge13Eye',[-50,-189,1.65],[9,-187,1.65],72),('MainRoad',[-447,-63,1.68],[-376,-63,1.7],77),('WestGlass',[-416,-50,7.62],[-393,-38,11.55],77),('Under18',[-347,99,.6],[-315,101,.25],82)]:
  C[k]=dict(eye=a,target=b,fov=f,size=[1220,732],role='V44 地面与接岸实物检查')
 C['Htop'].update(ortho=60)
 dump(D/'cameras.json',C,True)
 dep=['src/spans44.py','src/integrate44.py','src/meshes.py','src/bankmodel.py','src/derive.py','src/shorework44.py','src/quay44.py','src/grounds.py','src/finish.py','src/blender.py']+(['src/banks44.py']if Path('src/banks44.py').exists() else [])
 for name in names:
  for f in (Path('work')/name).glob(name+'44.*'):
   if f.suffix in ['.py','.json']:dep.append(f.as_posix())
 dep+=[f.as_posix()for f in Path('work/stairs/donors').glob('*.npz')]
 facts=dict(version='V44',components=names,required_modules={p:sha(p)for p in dep},feedback=['北中轴双汊桥及北曲桥须实体承托，保留中洲下穿红径，勿与南岛混同。','体育馆周围、科研楼近桥须保留桥梁实体和原精细护栏。','图书中心首层宽阶、二层贴墙窄梯、三层内折与实际入口必须相接。','H3/H4 两广场之间独立小草坪不得被黄院坪或大面硬地覆盖。','道路与岸线分层，低信心地物保留暂定。'],sources=['V39/master/campus.json#HY-BR-xx-D、bridge_registration.json、V39/checks/水保十桥控制与留验.csv','V40/master/bridges.json、V37.1 Yungu_Studio、V38 East/Northwest','V43 Final 与 Roam 实际重开，缺少同五座允许跨越实体'],separation=['HY-BR-10','HY-BR-17','HY-BR-18'],denied=['HY-BR-23'])
 dump(D/'facts44.json',facts,True)
if __name__=='__main__':register()
