"""Clean build from master + selected source components. Only an empty export folder is accepted."""
from pathlib import Path
import json,shutil,os,sys,subprocess as sp,time
here=Path(__file__).resolve().parents[1]
modules=['core','bankmodel','meshes','vertical','massing','derive','grounds','part41','courts','eastworks','blender','finish','garden','launch','verify','sectioncheck','rays','route_views','rebuild44','pbr42','wings42','import42','south42','street42','dining42','living42','court42','site43','install43','fill43','saved43','contacts43','rebind43','spans44','integrate44','banks44','quay44','shorework44','actual44','landings44','guard44','read44','field44','sections44']
partfiles=['work/central/central41.py','work/central/central41_spec.json','work/fronts/fronts41.py','work/fronts/fronts41_rules.json','work/waters/waters41.py','work/waters/waters41_spec.json']
partfiles.extend(f'work/{name}/{name}42.{ext}'for name in ('public','housing','land','commons')for ext in ('py','json'))
def bundle():
 yield from ('src/'+f+'.py'for f in modules)
 yield from partfiles
 yield 'work/meadow/meadow43.py'
 yield 'src/z44.c'
 for folder in ['street','stairs']:
  for ext in ['py','json']:yield 'work/'+folder+'/'+folder+'44.'+ext
 for sub in ['work/stairs/donors','assets/structure44']:
  for p in sorted((here/sub).glob('*')):
   if p.is_file() and p.name!='historical_surfaces.blend' and p.suffix in {'.npz','.blend'}:yield p.relative_to(here).as_posix()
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

def produce(out):
 v='V44'
 os.environ['SPP']='8';os.environ['SIZE']='100'
 call(out,'launch','audit','libraries')
 call(out,'derive',v)
 call(out,'launch','build',v)
 check(out,v)
def check(out,v):
 call(out,'launch','read44',v)
 call(out,'guard44',v)
 call(out,'launch','render',v,'B18N','B18Run','HWest','LibSide','Quay','SportEdge')
 call(out,'launch','audit',v)
 call(out,'contacts43',v)
 call(out,'sections44',v)
 call(out,'verify',v)
def main():
 if '--check-existing'in sys.argv:
  call(here,'launch','audit','libraries')
  check(here,'V44')
  return
 dst=Path(sys.argv[1] if len(sys.argv)>1 else '../Yungu_V44_Rebuilt').resolve()
 if dst.exists() and any(dst.iterdir()):raise SystemExit('目标需为空，防止覆盖已保存的工程。')
 dst.mkdir(parents=True,exist_ok=True)
 for name in ('logs','input','checks','images','model','src','work/optix'):(dst/name).mkdir(parents=True,exist_ok=True)
 for key in bundle():
  q=dst/key;q.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(here/key,q)
 if '--prepare' in sys.argv:return
 produce(dst)
 print('已重开并完成针对性核验，全校未决事项请读 checks/V44/objects.csv',dst/'model/Yungu_V44.blend')
if __name__=='__main__':main()
