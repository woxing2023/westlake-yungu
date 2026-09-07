#!/usr/bin/env python3
"""Package reproducible authored source and CC0 assets; exclude reference photos."""
import hashlib, json, zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'dist';OUT.mkdir(exist_ok=True)
archive=OUT/'westlake_yungu_model_source_0.6.0.zip'
files=[OUT/'westlake_yungu_AC_0.6.0-dev.zip',OUT/'westlake_yungu_AC_0.6.0-dev.zip.sha256']
files += [ROOT/p for p in ['README.md','requirements.txt']]
for folder in ['tools','docs','preview','assets/cc0','model/textures']:
    files += [p for p in (ROOT/folder).rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.suffix not in ['.log','.pyc']]
files += [p for p in (ROOT/'renders').glob('*') if p.is_file() and p.suffix in ['.png','.json']]
for ext in ['blend','fbx','glb']:files.append(ROOT/'model'/('westlake_yungu.'+ext))
files += [ROOT/'model/westlake_yungu_scene.glb',ROOT/'model/westlake_yungu_race.glb']
files += [ROOT/'model'/n for n in ['landmarks.json','routes.json','build_report.json','export_validation.json','conversion_manifest.json']]
files += list((ROOT/'references').glob('*.json'))+list((ROOT/'references').glob('*.geojson'))
files += [p for p in (ROOT/'references/v2').rglob('*.json') if 'qa' not in p.parts]
files += [p for folder in ['v3','v4','v5','v6'] for p in (ROOT/'references'/folder).rglob('*.json') if 'qa' not in p.parts]
files += [ROOT/'references/v2/core'/n for n in ['core_landscape_clean_plan.png','integrated_core_mesh_plan.png']]
files += [ROOT/'game'/n for n in ['README.md','NOTICE.md','content-manager-links.json','geometry-qa.json','external-parser-validation.json','validation.json','manifest-sha256.json','package-validation.json'] if (ROOT/'game'/n).exists()]
# Registration coordinates let source users repeat the plan/route audit without
# redistributing the source image. Full photo-backed overlay QA needs the original.
files += [ROOT/'references/raw/registration_landmarks.json']
files=sorted(set(files))
manifest={}
for p in files:
    if not p.is_file():raise FileNotFoundError(p)
    manifest[str(p.relative_to(ROOT))]=hashlib.sha256(p.read_bytes()).hexdigest()
manifest_path=OUT/'model-source-manifest.json'
manifest_path.write_text(json.dumps(manifest,indent=2))
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
    for p in files:z.write(p,Path('Westlake-Yungu-AC')/p.relative_to(ROOT))
    z.write(manifest_path,'Westlake-Yungu-AC/dist/model-source-manifest.json')
archive.with_suffix('.zip.sha256').write_text(hashlib.sha256(archive.read_bytes()).hexdigest()+'  '+archive.name+'\n')
with zipfile.ZipFile(archive) as z:
    if (bad:=z.testzip()):raise ValueError('CRC failed: '+bad)
    for name,digest in manifest.items():
        if hashlib.sha256(z.read('Westlake-Yungu-AC/'+name)).hexdigest()!=digest:raise ValueError('Archive content mismatch: '+name)
print(f'{archive}: {archive.stat().st_size/1024**2:.1f} MiB, {len(files)+1} entries; all CRC and SHA256 passed')
