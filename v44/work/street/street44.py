"""Pavement markings. Full polygons and ownership are in master/ground.m.json."""
from pathlib import Path
import json
import numpy as np
import shapely as sh
from shapely.geometry import LineString, Point, box
from shapely.ops import substring

CFG = json.loads((Path(__file__).with_name("street44.json")).read_text("utf-8"))
STATS = {}
def prepare():
    """No global master mutation is required; apply() changes only book faces."""
    return {"objects": [], "ground": {}, "cameras": {}}


def _markings(book, Z, G):
    road = G.get("road")
    if road is None or road.is_empty:
        return
    layer = "15 标线 · 位置有据尺寸推定"
    scope = sh.union_all([box(*b) for b in CFG["zones"].values()]).buffer(3.0)
    for spec in CFG["road_markings"]:
        oid = spec["id"]
        if oid not in Z:
            continue
        axis = Z[oid]
        if not isinstance(axis, LineString):
            continue
        width = float(spec["width"])
        clip = road.intersection(axis.buffer(width * .71, cap_style="flat")).intersection(scope)
        if oid=='RN-ER05b':
            clip=clip.difference(box(17,-208,96.70,-178))
        if clip.is_empty:
            continue
        # Yellow lane edge lines follow the surveyed axis, inset from the kerb.
        off = max(.55, width * .5 - .62)
        trim = min(2.8, axis.length * .22)
        core_axis = substring(axis, trim, axis.length - trim)
        edges = []
        for side in (-1, 1):
            try:
                q = core_axis.offset_curve(side * off)
            except Exception:
                q = None
            if q is not None and not q.is_empty:
                edges.append(q.buffer(.072, cap_style="flat", quad_segs=2))
        if edges:
            edge = sh.union_all(edges).intersection(clip)
            book.plate(layer, oid, "V44-实线黄边 · 原片延伸", "yellow", edge, .012, step=1.0)
        if spec.get("center"):
            dashes = []
            for s in np.arange(trim + 1.2, axis.length - trim - 3.4, 8.0):
                dashes.append(substring(axis, s, min(s + 3.1, axis.length))
                              .buffer(.075, cap_style="flat", quad_segs=2))
            if dashes:
                paint = sh.union_all(dashes).intersection(clip)
                book.plate(layer, oid, "V44-中心虚线黄线 · 线段尺寸推定", "yellow", paint, .013, step=1.1)
        STATS.setdefault("road_markings", []).append(oid)


def apply(book, G, Z, B, pars):
    """Entry point called by derive.py immediately before book.save()."""
    if getattr(book, "_street44_applied", False):
        return STATS
    STATS.clear()
    STATS["config"] = "work/street/street44.json"
    STATS["scope"] = list(CFG["zones"])
    STATS["surface_source"]="master/cover44.json — committed upstream, no triangle recolouring"
    # edge mesh now computed from exact saved road polygons by banks44
    # joints follow material metres and the built curb
    _markings(book, Z, G)
    book._street44_applied = True
    return STATS
