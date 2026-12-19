"""Ship one full-quality edit file only. Verify every archived byte before writing the release receipt."""
from core import *
import rebuild44,zipfile
def filehash(f):
 h=hashlib.sha256()
 with open(f,'rb')as u:
  for t in iter(lambda:u.read(1<<22),b''):h.update(t)
 return h.hexdigest()
def run():
 members=set(rebuild44.bundle())
 def include(mask):
  for p in Path('.').glob(mask):
   if p.is_file():members.add(p.as_posix())
 q=read(K/'verify.json');gate=read(K/'V44/result.json');assert q['project']=='Yungu_V44.blend' and q['sha256']==gate['sha'] and gate['passed_key_gate']
 assert read(K/'fromzero.json')['rebuild_verified']
 assert not q['external_images']and not q['linked_libraries']
 for name in ('打开与验收.md','继续开发.md','model/Yungu_V44.blend','对照/*','evidence/*','checks/V44/*.json','checks/V44/*.csv','checks/V44/*.png','checks/V44_*.json','checks/V44_界面复核.csv','checks/verify.json','checks/实际工程对象.csv','checks/未生成桥面.csv','checks/逐栋迁入.csv','checks/最终地面分区.csv','checks/建筑与实存网格.csv','checks/物理接面分组.json','checks/comparisons44.json','checks/fromzero.json','checks/libraries43.json','checks/*camera_log.json','checks/known44.json','logs/official44.txt','logs/V44_render.log','logs/V44_build.log','logs/V44_read44.log','logs/V44_audit.log','logs/V44_derive.log','logs/release-fromzero.log','src/trace44.py','src/reference44.py','src/compare44.py','src/checkcopy44.py','src/package44.py'):
  if name=='checks/V44_*.json':continue
  include(name)
 for x in ['reopen','assets','actual','build','clearance','integrate','native','maps','contacts','trees','retired']:
  include('checks/V44_'+x+'.json')
 for t in ['V43_Final','V43_Roam','V44_Master']:
  for n in ['result','bridges','library','field']:include('checks/'+t+'/'+n+'.json')
 for t in ['V43_Final','V43_Roam']:include('checks/'+t+'/read.json')
 for t in ['V43_Final']:include('checks/'+t+'/ortho.png')
 for img,_,_ in q['images']:members.add(Path(img).as_posix())
 for sheet in read(K/'comparisons44.json').values():
  for keys in sheet.values():members.update(keys)
 for img in ['V43_Real47','V43_EntryE','V43_Heye','V38_Htop','V43_B18Top','V43_B19Side','V43_B20','V43_B25','V43_SouthBand','V43_B02low','V43_B07low','Studio_B02low','Studio_B07low','Studio_B25','Studio_LibN','Studio_LibFront','V44_Master_Quay']:
  include('images/'+img+'.png')
 assert {p for p in members if p.startswith('model/')}=={'model/Yungu_V44.blend'}
 assert all((Path(p).is_file() and 'walk43.py'not in p)for p in members)
 files=sorted(members)
 m={p:filehash(p)for p in files}
 manifest='V44_release.sha256';Path(manifest).write_text(''.join(h+'  '+p+'\n'for p,h in m.items()),'utf8')
 dest=Path('V44_完整工程与源库.zip')
 with zipfile.ZipFile(dest,mode='x',allowZip64=True)as z:
  for p in files+[manifest]:
   fast=Path(p).suffix.lower()in {'.blend','.jpg','.png','.jpeg','.npz'}
   z.write(p,p,compress_type=zipfile.ZIP_STORED if fast else zipfile.ZIP_DEFLATED,compresslevel=None if fast else 5)
 with zipfile.ZipFile(dest)as z:
  assert len(z.namelist())==len(files)+1
  for f,h in m.items():
   x=hashlib.sha256()
   with z.open(f)as u:
    for data in iter(lambda:u.read(1<<22),b''):x.update(data)
   assert x.hexdigest()==h,f
  assert z.read(manifest)==Path(manifest).read_bytes()
 pkg=dict(file=str(dest),sha256=filehash(dest),size=dest.stat().st_size,verified=True,members=len(files)+1)
 dump(K/'package44.json',pkg,True);Path(str(dest)+'.sha256').write_text(pkg['sha256']+'  '+str(dest)+'\n','utf8')
 print(pkg)
if __name__=='__main__':run()
