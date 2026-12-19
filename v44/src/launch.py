"""Serialize Blender calls and preserve logs. No UI remains open."""
from pathlib import Path
import subprocess as sp,os,time,sys,json,shutil
base=Path(__file__).resolve().parents[1];os.chdir(base)
B=os.environ.get('BLENDER_EXE',r'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe')
def empty():
    s=sp.run(['tasklist.exe','/FI','IMAGENAME eq blender.exe','/FO','CSV','/NH'],stdout=sp.PIPE,stderr=sp.STDOUT)
    if s.returncode or b'blender.exe' in s.stdout.lower():
        alt=sp.run(['powershell.exe','-NoProfile','-Command','@(Get-Process -Name blender -ErrorAction SilentlyContinue).Count'],capture_output=True)
        if alt.returncode!=0 or alt.stdout.strip()!=b'0':raise RuntimeError('Blender is busy or process check unavailable: serial run only')
def gpu():
    try:return sp.check_output(['nvidia-smi.exe','--query-gpu=memory.used,memory.total,utilization.gpu','--format=csv,noheader,nounits'],text=True,timeout=6).strip()
    except Exception:return None
def call(mode,version,flags=[]):
    (base/'work/optix').mkdir(exist_ok=True,parents=True)
    assert mode not in ('light','batch','batchcheck')
    empty();ui=mode=='viewport';fp=Path('model')/('Yungu_'+version+'.blend')
    run=[B,'--factory-startup','--disable-autoexec','-noaudio']
    if not ui:run+=['--background']
    if ui:run+=['--window-geometry','10','10','1240','810',str(fp.resolve())]
    run+=['--python-exit-code','7','--python',str((base/'src'/('read44.py' if mode=='read44' else 'saved43.py' if mode=='audit' else 'rebind43.py' if mode=='rebind' else 'reference44.py' if mode=='reference' else 'viewport.py' if ui else 'route_views.py' if mode=='route' else 'rays.py'if mode=='rays' else 'blender.py')).resolve()),'--',mode,version,*flags]
    out=Path(f'logs/{version}_{mode}.log')
    t0=time.perf_counter();before=gpu();samples=[]
    env=dict(os.environ,OPTIX_CACHE_PATH=os.environ.get('OPTIX_CACHE_PATH',str((base/'work/optix').resolve())),PYTHONUTF8='1',PYTHONDONTWRITEBYTECODE='1')
    si=sp.STARTUPINFO();si.dwFlags|=sp.STARTF_USESHOWWINDOW;si.wShowWindow=sp.SW_HIDE
    with out.open('wb')as f:
        p=sp.Popen(run,stdout=f,stderr=sp.STDOUT,env=env,startupinfo=si)
        while p.poll()==None:
            samples.append([round(time.perf_counter()-t0,1),gpu()])
            if time.perf_counter()-t0>(190 if ui else 720):
                p.terminate();p.wait(timeout=15);raise TimeoutError(str(out))
            try:p.wait(timeout=.9)
            except sp.TimeoutExpired:pass
    meta=dict(before=before,samples=samples,seconds=round(time.perf_counter()-t0,2),exit=p.returncode,stage=mode,version=version,columns=['GPU used MiB (system total)','GPU total MiB','utilization GPU %'])
    Path('logs/'+version+'_'+mode+'.json').write_text(json.dumps(meta),'utf8')
    print(out.read_text('utf8',errors='replace')[-1000:],flush=True)
    if p.returncode:raise RuntimeError(out)
    return meta
if __name__=='__main__':call(sys.argv[1],sys.argv[2],sys.argv[3:])


