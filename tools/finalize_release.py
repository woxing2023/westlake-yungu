"""Merge validated model renders and package a consistent v6 release snapshot."""
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path
from PIL import Image, ImageOps

ROOT=Path(__file__).resolve().parents[1]


def digest(p):
    h=hashlib.sha256()
    with Path(p).open('rb') as f:
        for block in iter(lambda:f.read(8*1024*1024),b''):h.update(block)
    return h.hexdigest()


def main():
    glb=digest(ROOT/'model/westlake_yungu.glb');scene=digest(ROOT/'model/scene.json')
    report=json.loads((ROOT/'references/v3/replica_geometry_audit.json').read_text())
    assert report['pass'] and report['scene_sha256']==scene
    ground=json.loads((ROOT/'references/v5/groundscape_geometry_audit.json').read_text())
    assert ground['pass'] and ground['scene_sha256']==scene
    refinement=json.loads((ROOT/'references/v6/refinement_audit.json').read_text())
    assert refinement['pass'] and refinement['scene_sha256']==scene
    detail=json.loads((ROOT/'references/v4/detail_geometry_audit.json').read_text())
    assert detail['pass'] and detail['scene_sha256']==scene
    for name in ['integrated_core_mesh_audit.json', 'low_geometry_core_audit.json']:
        core=json.loads((ROOT/'references/v2/core'/name).read_text())
        assert core['pass'] and core['scene_sha256']==scene,name
    exported=json.loads((ROOT/'model/export_validation.json').read_text())
    assert exported['pass'] and exported['input_glb_sha256']==glb and exported['input_scene_sha256']==scene
    for e in exported['exports']:assert digest(ROOT/e['file'])==e['sha256'],e['file']
    browser=json.loads((ROOT/'preview/qa-results.json').read_text())
    assert browser['modelSha256']==glb and not browser['browserErrors']
    assert browser['initial']['visibleDriveObjects']==0
    merged=None
    for letter in 'abc':
        folder=ROOT/f'references/v6/qa/final_{letter}'
        current=json.loads((folder/'render_manifest.json').read_text())
        assert current['input_model_sha256']==glb,folder
        assert current['input_combined_glb_sha256']==digest(ROOT/'model/westlake_yungu_scene.glb')
        assert current['lighting_spec_sha256']==digest(ROOT/'references/v6/lighting.json')
        assert current['renderer_script_sha256']==digest(ROOT/'tools/blender_export.py')
        assert current['environment_sha256']==digest(ROOT/current['environment'])
        if merged is None:merged={**current,'views':{}}
        for name,view in current['views'].items():
            assert name not in merged['views'],name
            p=folder/(name+'.png')
            with Image.open(p) as im:im.verify()
            with Image.open(p) as im:assert list(im.size)==view['resolution'] and im.width==1920
            shutil.copyfile(p,ROOT/'renders'/p.name)
            merged['views'][name]={**view,'sha256':digest(p)}
    assert len(merged['views'])==17
    (ROOT/'renders/render_manifest.json').write_text(json.dumps(merged,indent=2))
    for layout,source in [('freeroam','campus_aerial'),('circuit','circuit_driver_view')]:
        with Image.open(ROOT/f'renders/{source}.png') as im:
            ImageOps.fit(im.convert('RGB'),(1200,675),method=Image.Resampling.LANCZOS).save(ROOT/f'game/content/tracks/westlake_yungu/ui/{layout}/preview.png')
    from ac_build import package
    from ac_archive_validate import validate
    archive=package()
    validate(archive,ROOT/'references/v2/route/package_archive_qa.json')
    shutil.copyfile(ROOT/'references/v2/route/package_archive_qa.json',ROOT/'dist/ac_archive_validation.json')
    subprocess.run([sys.executable,str(ROOT/'tools/package_source.py')],check=True,cwd=ROOT)
    print('Release complete: actual exports, seventeen renders, browser checks and AC reports share the final scene.')


if __name__=='__main__':main()
