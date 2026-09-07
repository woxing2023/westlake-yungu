"""Share one read-only parsed scene across sequential geometry audits."""
import hashlib
import json
from functools import lru_cache
from pathlib import Path


@lru_cache(maxsize=1)
def _read(path, size, modified_ns):
    raw=Path(path).read_bytes()
    return json.loads(raw),hashlib.sha256(raw).hexdigest()


def load_scene(path):
    path=Path(path).resolve();stat=path.stat()
    return _read(str(path),stat.st_size,stat.st_mtime_ns)
