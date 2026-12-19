"""Clean build from master + selected source components. Only an empty export folder is accepted."""
from pathlib import Path
import json,shutil,os,sys,subprocess as sp,time
here=Path(__file__).resolve().parents[1]
modules=['core','bankmodel','meshes','vertical','massing','derive','grounds','part41','courts','eastworks','blender','finish','garden','viewport','launch','verify','sectioncheck','rays','route_views','rebuild43','pbr42','wings42','import42','south42','street42','dining42','living42','court42','walk43','site43','install43','fill43','saved43','contacts43','rebind43','compare43']
partfiles=['work/central/central41.py','work/central/central41_spec.json','work/fronts/fronts41.py','work/fronts/fronts41_rules.json','work/waters/waters41.py','work/waters/waters41_spec.json']
partfiles.extend(f'work/{name}/{name}42.{ext}'for name in ('public','housing','land','commons')for ext in ('py','json'))
def bundle():
 yield from ('src/'+f+'.py'for f in modules)
 yield from partfiles
 yield 'work/meadow/meadow43.py'
 lib=json.loads((here/'master/library43.json').read_text('utf8'))
 yield from sorted(set(v['file']for v in lib.values()))
 yield 'assets/library/Trees28.blend'
 for d in ['master','assets/v38/src','assets/v38/assets','assets/recovered']:
  for p in sorted((here/d).glob('*')):
   if p.is_file():yield p.relative_to(here).as_posix()
 for k in ['input/原片到母数据_独立101项.csv','input/readonly.json']:
  if (here/k).exists():yield k
def call(dst,stage,*args):
 cmd=[sys.executable,'-B','-X','utf8','src/'+stage+'.py',*args]
 print(' / '.join(cmd),flush=True)
 sp.run(cmd,cwd=dst,check=True)
def produce(out,walk):
 call(out,'launch','audit','libraries')
 call(out,'derive','pilot')
 call(out,'launch','pilot','pilot')
 v='V43_Final'
 call(out,'derive',v)
 call(out,'launch','build',v)
 os.environ['SPP']='10';os.environ['SIZE']='100'
 call(out,'launch','render',v,'Lab-W','C18-19','Garden','I27')
 call(out,'launch','audit',v)
 call(out,'contacts43',v)
 call(out,'verify',v)
 if walk:
  a='V43_Roam'
  call(out,'launch','light',a)
  call(out,'launch','verify',a)
  call(out,'launch','audit',a)
  call(out,'contacts43',a)
  call(out,'verify',a)
  call(out,'compare43')
def main():
 out=Path(sys.argv[1]if len(sys.argv)>1 else '../Yungu43_rebuilt').resolve()
 if out.exists()and any(out.iterdir()):raise SystemExit('请指定新的空目录')
 out.mkdir(parents=True,exist_ok=True)
 for t in ('logs','input','checks','images','model','src','work/optix'): (out/t).mkdir(parents=True,exist_ok=True)
 for key in bundle():
  q=out/key;q.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(here/key,q)
 if '--prepare'in sys.argv:return
 produce(out,'--walk'in sys.argv)
 print('rebuilt',out/'model/Yungu_V43_Final.blend')
if __name__=='__main__':main()
