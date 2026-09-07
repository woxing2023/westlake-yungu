#!/usr/bin/env python3
"""Re-fetch the exact registered CC0 assets and verify their published snapshot.

The checked-in manifest is the authority for source URLs and SHA256. This never
silently changes assets to whatever a remote API happens to return later.
"""
import concurrent.futures, hashlib, json
from pathlib import Path
import requests
ROOT=Path(__file__).resolve().parents[1]
DEST=ROOT/'assets/cc0'

def main():
    manifest=json.loads((DEST/'manifest.json').read_text())
    def fetch(record):
        target=ROOT/record['path']
        if not target.is_relative_to(DEST):raise ValueError('Unexpected asset path')
        target.parent.mkdir(parents=True,exist_ok=True)
        if not target.exists():
            r=requests.get(record['source'],timeout=120);r.raise_for_status()
            if hashlib.sha256(r.content).hexdigest()!=record['sha256']:raise ValueError('Remote content changed: '+record['source'])
            target.write_bytes(r.content)
        if hashlib.sha256(target.read_bytes()).hexdigest()!=record['sha256']:raise ValueError('Local asset mismatch: '+str(target))
        return target.stat().st_size
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:sizes=list(pool.map(fetch,manifest['files']))
    print('Verified',len(sizes),'CC0 assets;',round(sum(sizes)/1024**2,1),'MiB')
if __name__=='__main__':main()
