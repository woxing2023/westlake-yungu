from massing import *
from pathlib import Path


CFG = read(Path(__file__).resolve().parent / "land42.json")


def _z(params, xy):
    return groundZ(np.asarray(xy, float).reshape(-1, 2), params)


def _planter(book, G, params, item):
    group, ident = item["group"], item["id"]
    depth, width, height = item["depth_m"], item["width_m"], item["height_m"]
    rim, wall = item["rim_m"], item["wall_m"]
    soil = item["soil_drop_m"]
    sink = item["embed_m"]
    hedge = item["hedge"]
    for index, (cx, cy) in enumerate(item["centers_m"], 1):
        outer = box(cx - depth / 2, cy - width / 2, cx + depth / 2, cy + width / 2)
        inner = outer.buffer(-rim, join_style="mitre")
        if inner.is_empty or inner.geom_type != "Polygon":
            raise ValueError(item["part"] + " inner planter rectangle collapsed")
        tag = "%02d · " % index
        top = lambda v: _z(params, v) + height
        foot = lambda v: _z(params, v) + sink
        book.plate(group, ident, tag + item["part"] + "石箱体", "stone", outer, top, foot)
        book.plate(
            group,
            ident,
            tag + item["part"] + "压顶石边",
            "limestone",
            clean(outer.difference(inner)),
            lambda v: _z(params, v) + height + item["rim_relief_m"],
            lambda v: _z(params, v) + height - item["rim_embed_m"],
        )
        book.plate(
            group,
            ident,
            tag + item["part"] + "种植土槽",
            "mulch",
            inner,
            lambda v: _z(params, v) + height - soil,
        )
        base_z = float(_z(params, [[cx, cy]])[0]) + height - soil
        for lump, (dx, dy, rx, ry, h, twist) in enumerate(hedge, 1):
            offs = np.asarray([dx, dy], float)
            if not inner.buffer(-0.015).covers(Point(cx + dx, cy + dy)):
                raise ValueError(item["part"] + " hedge clump leaves planter")
            rings = [
                ring_points(cx + dx, cy + dy, rx * 0.92, ry * 0.92 - wall, base_z, twist, 9),
                ring_points(cx + dx, cy + dy, rx, ry, base_z + h * 0.48, twist, 9),
                ring_points(cx + dx, cy + dy, rx * 0.63, ry * 0.63, base_z + h * 0.86, twist, 9),
                ring_points(cx + dx, cy + dy, rx * 0.20, ry * 0.20, base_z + h, twist, 9),
            ]
            book.taper(
                group,
                ident,
                tag + item["part"] + "低矮修剪灌丛%d · 外形估计" % lump,
                "planting",
                rings,
                cap=True,
            )


def _terrace_nosings(book, Z, item):
    group = item["group"]
    rows = defaultdict(list)
    for key, reach, z in terrace_bands(Z):
        if key in item["keys"]:
            rows[key].append((reach, z))
    for key in item["keys"]:
        bands = rows.get(key, [])
        if len(bands) < 2:
            raise ValueError("terrace bands missing for " + key)
        for level, (reach, z) in enumerate(bands[:-1]):
            lower = bands[level + 1][0]
            if abs(lower.centroid.y - reach.centroid.y) < 1e-6:
                raise ValueError("terrace bands do not descend in a single direction: " + key)
            x0, y0, x1, y1 = reach.bounds
            trim, nose_w, cap_w = item["end_trim_m"], item["nose_width_m"], item["cap_width_m"]
            # Put every finish strip on the lip shared with the next lower terrace.
            if lower.centroid.y > reach.centroid.y:
                cap = box(x0 + trim, y1 - nose_w - cap_w, x1 - trim, y1 - nose_w)
                nose = box(x0 + trim, y1 - nose_w - 0.004, x1 - trim, y1)
            else:
                cap = box(x0 + trim, y0 + nose_w, x1 - trim, y0 + nose_w + cap_w)
                nose = box(x0 + trim, y0, x1 - trim, y0 + nose_w + 0.004)
            if not reach.buffer(0.004).covers(cap) or not reach.buffer(0.004).covers(nose):
                raise ValueError("terrace nosing outside band: " + key + " level " + str(level))
            label = "%s · %02d级" % (key, level + 1)
            book.plate(
                group,
                key,
                label + "座面石板收边 · 下承现行台地",
                item["cap_material"],
                cap,
                z + item["cap_relief_m"],
                z - item["cap_embed_m"],
            )
            book.plate(
                group,
                key,
                label + "踏步前沿鼻口 · 旧规则重定位",
                item["nose_material"],
                nose,
                z + item["nose_relief_m"],
                z - item["nose_embed_m"],
            )


def add(book, G, Z, O, params):
    if getattr(book, "_land42_added", False):
        return
    for item in CFG["planters"]:
        ident = item["id"]
        if ident.startswith("GR-"):
            kind = ident[3:]
            if kind not in G or G[kind].is_empty:
                raise KeyError("land42 ground owner missing: " + ident)
        elif ident not in Z or ident not in O:
            raise KeyError("land42 planter owner id missing: " + ident)
        _planter(book, G, params, item)
    for item in CFG["terrace_nosings"]:
        for key in item["keys"]:
            if key not in Z or key not in O:
                raise KeyError("land42 terrace owner id missing: " + key)
        _terrace_nosings(book, Z, item)
    book._land42_added = True
