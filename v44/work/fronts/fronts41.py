from massing import *
from pathlib import Path


_HERE = Path(__file__).resolve().parent
_RULES = read(_HERE / "fronts41_rules.json")
_BASE_GYM = gym


def _edges(geom, min_len=0.28, simplify=0.0):
    geom = clean(geom)
    if simplify > 0:
        geom = clean(geom.simplify(simplify, preserve_topology=True))
    for polygon in getparts(geom, "Polygon"):
        pts = np.asarray(polygon.exterior.coords, dtype=float)[:, :2]
        if len(pts) < 4:
            continue
        signed = np.sum(pts[:-1, 0] * pts[1:, 1] - pts[1:, 0] * pts[:-1, 1])
        if signed < 0:
            pts = pts[::-1]
        for start, end in zip(pts[:-1], pts[1:]):
            delta = end - start
            length = float(np.linalg.norm(delta))
            if length < min_len:
                continue
            normal = np.array([delta[1], -delta[0]], dtype=float) / length
            yield start, end, normal, length


def _emit_quads(book, group, uid, part, material, items):
    verts = []
    faces = []
    for start, end, normal, z0, z1, offset in items:
        if z1 - z0 <= 1e-4:
            continue
        p0 = start + normal * offset
        p1 = end + normal * offset
        base = len(verts)
        verts.extend(
            [
                [p0[0], p0[1], z0],
                [p1[0], p1[1], z0],
                [p1[0], p1[1], z1],
                [p0[0], p0[1], z1],
            ]
        )
        faces.append([base, base + 1, base + 2, base + 3])
    if faces:
        book.emit(group, uid, part, material, np.asarray(verts, float), np.asarray(faces, int))


def _emit_boxes(book, group, uid, part, material, items):
    verts = []
    faces = []
    local_faces = np.array(
        [
            [0, 1, 5, 4],
            [2, 3, 7, 6],
            [0, 3, 7, 4],
            [1, 5, 6, 2],
            [0, 1, 2, 3],
            [4, 7, 6, 5],
        ],
        dtype=int,
    )
    for start, delta, normal, length, t0, t1, o0, o1, z0, z1 in items:
        if t1 - t0 <= 1e-4 or o1 - o0 <= 1e-4 or z1 - z0 <= 1e-4:
            continue
        base = len(verts)
        for z in (z0, z1):
            for t, o in ((t0, o0), (t1, o0), (t1, o1), (t0, o1)):
                p = start + delta * (t / length) + normal * o
                verts.append([p[0], p[1], z])
        faces.extend((local_faces + base).tolist())
    if faces:
        book.emit(group, uid, part, material, np.asarray(verts, float), np.asarray(faces, int))


def _box_item(edge, t0, t1, o0, o1, z0, z1):
    start, end, normal, length = edge
    return start, end - start, normal, length, t0, t1, o0, o1, z0, z1


def _glass_band(
    book,
    group,
    uid,
    part,
    edges,
    z0,
    z1,
    margin,
    module_m,
    glass_frac,
    off_frame=0.035,
    off_glass=0.06,
    frame_material="metal",
    glass_material="glazing",
    mullion_material="metal",
    mullion_w=0.062,
    mullion_depth=0.10,
    border=0.055,
    transom_fractions=(),
    inner_mullions=0,
):
    frame_quads = []
    glass_quads = []
    mullion_boxes = []
    transom_boxes = []
    for start, end, normal, length in edges:
        lo = float(margin)
        hi = length - float(margin)
        if hi - lo < 0.72:
            continue
        span = hi - lo
        count = max(1, int(round(span / module_m)))
        step = span / count
        opening = step * glass_frac
        gap = (step - opening) * 0.5
        delta = end - start
        for index in range(count):
            ua = lo + index * step + gap
            ub = ua + opening
            if ub - ua < 0.12:
                continue
            pa = start + delta * (ua / length)
            pb = start + delta * (ub / length)
            frame_quads.append((pa, pb, normal, z0, z1, off_frame))
            if opening > 2.0 * border and z1 - z0 > 2.0 * border:
                ga = start + delta * ((ua + border) / length)
                gb = start + delta * ((ub - border) / length)
                glass_quads.append((ga, gb, normal, z0 + border, z1 - border, off_glass))
            for sub in range(inner_mullions):
                u = ua + opening * (sub + 1) / (inner_mullions + 1)
                mullion_boxes.append(
                    _box_item(
                        (start, end, normal, length),
                        u - mullion_w * 0.5,
                        u + mullion_w * 0.5,
                        off_glass,
                        off_glass + mullion_depth,
                        z0 + border * 0.3,
                        z1 - border * 0.3,
                    )
                )
        for index in range(count + 1):
            u = lo + index * step
            if u - mullion_w * 0.5 <= 0.01 or u + mullion_w * 0.5 >= length - 0.01:
                continue
            mullion_boxes.append(
                _box_item(
                    (start, end, normal, length),
                    u - mullion_w * 0.5,
                    u + mullion_w * 0.5,
                    off_frame,
                    off_frame + mullion_depth,
                    z0,
                    z1,
                )
            )
        for fraction in transom_fractions:
            zc = z0 + (z1 - z0) * float(fraction)
            transom_boxes.append(
                _box_item(
                    (start, end, normal, length),
                    lo,
                    hi,
                    off_frame,
                    off_frame + mullion_depth,
                    zc - 0.032,
                    zc + 0.032,
                )
            )
    _emit_quads(book, group, uid, part + " · 深框底", frame_material, frame_quads)
    _emit_quads(book, group, uid, part + " · 玻璃", glass_material, glass_quads)
    _emit_boxes(book, group, uid, part + " · 竖梃组", mullion_material, mullion_boxes)
    _emit_boxes(book, group, uid, part + " · 横梃组", mullion_material, transom_boxes)
def _repeat_boxes(
    book,
    group,
    uid,
    part,
    material,
    edges,
    pitch,
    width,
    depth,
    z0,
    z1,
    off0=0.04,
    min_len=0.45,
):
    items = []
    for start, end, normal, length in edges:
        if length < min_len:
            continue
        count = max(1, int(round(length / pitch)))
        while count > 1 and length / count < width * 1.35:
            count -= 1
        for index in range(count):
            u = (index + 0.5) * length / count
            if u - width * 0.5 <= 0.01 or u + width * 0.5 >= length - 0.01:
                continue
            items.append(
                _box_item(
                    (start, end, normal, length),
                    u - width * 0.5,
                    u + width * 0.5,
                    off0,
                    off0 + depth,
                    z0,
                    z1,
                )
            )
    _emit_boxes(book, group, uid, part, material, items)


def _zone_boxes(
    book,
    group,
    uid,
    part,
    material,
    edges,
    zones,
    pitch,
    width,
    depth,
    z0,
    z1,
    off0=0.08,
):
    items = []
    for start, end, normal, length in edges:
        if length < 0.55:
            continue
        for zone_start, zone_end in zones:
            u0 = length * float(zone_start)
            u1 = length * float(zone_end)
            span = u1 - u0
            if span < pitch * 0.72:
                continue
            count = max(1, int(span / pitch))
            for index in range(count):
                u = u0 + (index + 0.5) * span / count
                if u - width * 0.5 <= 0.01 or u + width * 0.5 >= length - 0.01:
                    continue
                items.append(
                    _box_item(
                        (start, end, normal, length),
                        u - width * 0.5,
                        u + width * 0.5,
                        off0,
                        off0 + depth,
                        z0,
                        z1,
                    )
                )
    _emit_boxes(book, group, uid, part, material, items)


def _horizontal_boxes(book, group, uid, part, material, edges, zs, height, depth, off0=0.03, inset=0.02):
    items = []
    for start, end, normal, length in edges:
        lo = length * inset
        hi = length * (1.0 - inset)
        if hi - lo < 0.15:
            continue
        for zc in zs:
            items.append(
                _box_item(
                    (start, end, normal, length),
                    lo,
                    hi,
                    off0,
                    off0 + depth,
                    zc - height * 0.5,
                    zc + height * 0.5,
                )
            )
    _emit_boxes(book, group, uid, part, material, items)


def _round_columns(book, group, uid, part, material, edges, pitch, radius, z0, z1, offset=0.0, n=12):
    for start, end, normal, length in edges:
        if length < pitch * 0.58:
            continue
        count = max(1, int(round(length / pitch)))
        delta = end - start
        for index in range(count):
            u = (index + 0.5) * length / count
            p = start + delta * (u / length) + normal * offset
            tube(book, group, uid, part, material, p[0], p[1], radius, z0, z1, n=n)


def _ring_band(book, group, uid, part, material, geom, depth, z0, z1):
    outer = clean(geom.buffer(depth, join_style="mitre"))
    ring = clean(outer.difference(geom))
    if ring.is_empty:
        return outer
    book.plate(group, uid, part, material, ring, z1, z0)
    return outer


def _parallel_roof_seams(book, group, uid, part, material, roof, pitch, z, width=0.055, thickness=0.026):
    x0, y0, x1, y1 = roof.bounds
    mid = (x0 + x1) * 0.5
    half = int((x1 - x0) * 0.45 / pitch)
    for index in range(-half, half + 1):
        x = mid + index * pitch
        probe = LineString([(x, y0 - 2.0), (x, y1 + 2.0)])
        cut = roof.intersection(probe)
        for part_line in getparts(cut, "LineString"):
            coords = np.asarray(part_line.coords)
            if len(coords) < 2 or part_line.length < 0.35:
                continue
            a = coords[0]
            b = coords[-1]
            book.seg(group, uid, part, material, (a[0], a[1], z), (b[0], b[1], z), width, thickness)


def _double_door(
    book,
    group,
    uid,
    edge,
    center_u,
    width,
    height,
    frame_off=0.045,
    depth=0.13,
    frame_material="metal",
    glass_material="glazing",
    panels=4,
):
    start, end, normal, length = edge
    u0 = max(0.06, center_u - width * 0.5)
    u1 = min(length - 0.06, center_u + width * 0.5)
    if u1 - u0 < 0.8:
        return
    frame_items = [
        _box_item(
            edge,
            u0,
            u1,
            frame_off,
            frame_off + depth * 0.62,
            0.04,
            height + 0.11,
        )
    ]
    _emit_boxes(book, group, uid, "入口门框 · 位置示意", frame_material, frame_items)
    gap = 0.072
    pane_w = (u1 - u0 - gap * (panels + 1)) / panels
    pane_items = []
    for index in range(panels):
        a = u0 + gap * (index + 1) + pane_w * index
        b = a + pane_w
        pane_items.append(
            _box_item(
                edge,
                a,
                b,
                frame_off + depth * 0.54,
                frame_off + depth,
                0.13,
                height,
            )
        )
    _emit_boxes(book, group, uid, "对开玻璃门扇 · 位置示意", glass_material, pane_items)
    rail_items = []
    for zc in (0.25, min(1.18, height * 0.45)):
        rail_items.append(
            _box_item(
                edge,
                u0 + 0.03,
                u1 - 0.03,
                frame_off + depth,
                frame_off + depth + 0.035,
                zc - 0.035,
                zc + 0.035,
            )
        )
    _emit_boxes(book, group, uid, "门扇横档", frame_material, rail_items)


def _shutter(book, group, uid, edge, center_u, width, height, off0=0.04):
    start, end, normal, length = edge
    u0 = max(0.07, center_u - width * 0.5)
    u1 = min(length - 0.07, center_u + width * 0.5)
    if u1 - u0 < 1.2:
        return
    _emit_boxes(
        book,
        group,
        uid,
        "基座卷帘框",
        "metal",
        [_box_item(edge, u0, u1, off0, off0 + 0.095, 0.07, height)],
    )
    _emit_boxes(
        book,
        group,
        uid,
        "基座卷帘面",
        "silver",
        [_box_item(edge, u0 + 0.07, u1 - 0.07, off0 + 0.085, off0 + 0.13, 0.14, height - 0.09)],
    )
    slats = []
    for z in np.arange(0.34, height - 0.12, 0.27):
        slats.append(
            _box_item(edge, u0 + 0.10, u1 - 0.10, off0 + 0.13, off0 + 0.155, z - 0.023, z + 0.023)
        )
    _emit_boxes(book, group, uid, "卷帘横肋", "steel", slats)


def _h5_fin_wing(book, uid, p, geom, Z, cfg):
    c = cfg["params"]
    group = c["group"]
    height = p["diagnostic_height_m"]
    edges = list(_edges(geom, 0.32))
    book.plate(group, uid, "浅石实体基座", "stone", geom, c["podium_h"], 0.0)
    book.plate(group, uid, "上部退入幕墙芯体", "stone", geom, height - 0.48, c["podium_h"] - 0.02)
    zones = c["glass_zones"]
    ledges = [(c["podium_h"], zones[0][0])]
    ledges.extend((zones[i][1], zones[i + 1][0]) for i in range(len(zones) - 1))
    ledges.append((zones[-1][1], height - 0.46))
    for index, (z0, z1) in enumerate(ledges):
        _ring_band(book, group, uid, "水平遮阳带 " + str(index + 1), "limestone", geom, c["band_depth"], z0, z1)
    for index, (z0, z1) in enumerate(zones):
        _glass_band(
            book,
            group,
            uid,
            "鳍幕玻璃带 " + str(index + 1),
            edges,
            z0,
            z1,
            c["margin"],
            c["bay_m"],
            c["glass_frac"],
            off_frame=0.032,
            off_glass=0.06,
            frame_material="metal",
            glass_material="glazing",
            mullion_material="metal",
            mullion_w=0.062,
            mullion_depth=0.10,
            border=0.045,
            transom_fractions=(0.34, 0.67),
        )
    _repeat_boxes(
        book,
        group,
        uid,
        "银灰高直遮阳鳍 · 密度估计",
        "silver",
        edges,
        c["fin_pitch"],
        c["fin_width"],
        c["fin_depth"],
        c["fin_z"][0],
        c["fin_z"][1],
        off0=c["fin_off"],
        min_len=0.32,
    )
    book.plate(
        group,
        uid,
        "顶部浅灰挑檐",
        "limestone",
        geom.buffer(0.26, join_style="mitre"),
        height,
        height - 0.48,
    )
    book.plate(group, uid, "屋面完成面", "top", geom.buffer(-0.38, join_style="mitre"), height + 0.035, height - 0.20)


def _h5_stone_frame(book, uid, p, geom, Z, cfg):
    c = cfg["params"]
    group = c["group"]
    height = p["diagnostic_height_m"]
    edges = list(_edges(geom, 0.30))
    core = clean(geom.buffer(-c["ground_core_inset"], join_style="mitre"))
    book.plate(group, uid, "退入玻璃首层", "glazing", core, c["ground_h"], 0.04)
    book.plate(group, uid, "上部浅米石厚框体", "limestone", geom, height, c["ground_h"] - 0.03)
    _repeat_boxes(
        book,
        group,
        uid,
        "底层方柱与端框",
        "limestone",
        edges,
        c["column_pitch"],
        c["column_width"],
        c["column_depth"],
        0.02,
        c["ground_h"] + 0.03,
        off0=-(c["column_depth"] - 0.06),
        min_len=0.55,
    )
    for index, (z0, z1) in enumerate(c["frame_ledges"]):
        _ring_band(book, group, uid, "厚石横框 " + str(index + 1), "limestone", geom, c["ledge_depth"], z0, z1)
    for index, (z0, z1) in enumerate(c["glass_zones"]):
        _glass_band(
            book,
            group,
            uid,
            "宽幅蓝灰玻璃带 " + str(index + 1),
            edges,
            z0,
            z1,
            c["margin"],
            c["module_m"],
            c["glass_frac"],
            off_frame=0.035,
            off_glass=0.065,
            frame_material="metal",
            glass_material="glazing",
            mullion_material="metal",
            mullion_w=0.070,
            mullion_depth=0.12,
            border=0.055,
            transom_fractions=tuple(c["transom_fractions"]),
        )
    book.plate(group, uid, "屋面完成面", "top", geom.buffer(-0.46, join_style="mitre"), height + 0.035, height - 0.24)


def _h6_lab_bands(book, uid, p, geom, Z, cfg):
    c = cfg["params"]
    group = c["group"]
    height = p["diagnostic_height_m"]
    edges = list(_edges(geom, 0.30))
    core = clean(geom.buffer(-c["ground_core_inset"], join_style="mitre"))
    book.plate(group, uid, "底层退入玻璃与柱廊", "glazing", core, c["ground_h"], 0.05)
    book.plate(group, uid, "冷灰主体围合墙", "stone", geom, height, c["ground_h"] - 0.07)
    _repeat_boxes(
        book,
        group,
        uid,
        "底层方柱列 · 间距推断",
        "stone",
        edges,
        c["column_pitch"],
        c["column_width"],
        c["column_depth"],
        0.02,
        c["ground_h"] + 0.03,
        off0=-(c["column_depth"] - 0.06),
        min_len=0.60,
    )
    for index, (z0, z1) in enumerate(c["spandrels"]):
        _ring_band(book, group, uid, "灰褐水平遮阳实带 " + str(index + 1), "taupe", geom, c["band_depth"], z0, z1)
    for index, (z0, z1) in enumerate(c["glass_zones"]):
        _glass_band(
            book,
            group,
            uid,
            "蓝灰带窗 " + str(index + 1),
            edges,
            z0,
            z1,
            c["margin"],
            c["module_m"],
            c["glass_frac"],
            off_frame=0.03,
            off_glass=0.065,
            frame_material="metal",
            glass_material="glazing",
            mullion_material="metal",
            mullion_w=c["mullion_w"],
            mullion_depth=c["mullion_depth"],
            border=0.05,
            transom_fractions=tuple(c["transom_fractions"]),
        )
    book.plate(group, uid, "冷灰屋面完成面", "top", geom.buffer(-0.36, join_style="mitre"), height + 0.07, height + 0.015)


def _g2_stepped_frames(book, uid, p, geom, Z, cfg):
    c = cfg["params"]
    group = c["group"]
    height = p["diagnostic_height_m"]
    floors = int(c["storeys_visual"])
    floor_h = height / floors
    edges = list(_edges(geom, 0.28))
    book.plate(group, uid, "阶梯退台主体结构", "limestone", geom, height, 0.0)
    band_h = c["band_height"]
    bands = [(0.02, 0.62)]
    for index in range(1, floors):
        zc = index * floor_h
        bands.append((zc - band_h * 0.29, zc + band_h * 0.71))
    bands.append((height - band_h, height))
    for index, (z0, z1) in enumerate(bands):
        _ring_band(book, group, uid, "逐层凸出浅色板框 " + str(index + 1), "limestone", geom, c["band_depth"], z0, z1)
    zones = [(bands[0][1] + 0.005, bands[1][0] - 0.005)]
    zones.extend((bands[i][1] + 0.005, bands[i + 1][0] - 0.005) for i in range(1, len(bands) - 1))
    for floor_index, (z0, z1) in enumerate(zones):
        _glass_band(
            book,
            group,
            uid,
            "楼层框内带窗 " + str(floor_index + 1),
            edges,
            z0,
            z1,
            c["margin"],
            c["module_m"],
            c["glass_frac"],
            off_frame=0.035,
            off_glass=0.062,
            frame_material="metal",
            glass_material="glazing",
            mullion_material="metal",
            mullion_w=c["mullion_w"],
            mullion_depth=c["mullion_depth"],
            border=0.052,
            inner_mullions=c["inner_mullions"],
        )
        louver_items = []
        orange_items = []
        for start, end, normal, length in edges:
            lo = c["margin"]
            hi = length - c["margin"]
            if hi - lo < 0.8:
                continue
            count = max(1, int(round((hi - lo) / c["module_m"])))
            step = (hi - lo) / count
            opening = step * c["glass_frac"]
            for bay in range(count):
                ua = lo + bay * step + (step - opening) * 0.5
                edge = (start, end, normal, length)
                if bay % c["louver_every"] == 1:
                    lw = opening * 0.17
                    louver_items.append(
                        _box_item(edge, ua + opening * 0.11, ua + opening * 0.11 + lw, 0.055, 0.13, z0 + 0.07, z1 - 0.07)
                    )
                if bay % c["orange_every"] == 1:
                    uc = ua + opening * 0.45
                    orange_items.append(
                        _box_item(
                            edge,
                            uc - c["orange_w"] * 0.5,
                            uc + c["orange_w"] * 0.5,
                            0.065,
                            0.065 + c["orange_depth"],
                            z0 + 0.015,
                            z1 - 0.015,
                        )
                    )
                if floor_index == 0 and bay % c["ground_slot_every"] == 0 and length > 18.0:
                    slot = 0.28
                    louver_items.append(
                        _box_item(edge, ua + opening * 0.78, ua + opening * 0.78 + slot, 0.052, 0.135, z0 + 0.12, z1 - 0.10)
                    )
        _emit_boxes(book, group, uid, "炭灰百叶与竖槽", "metal", louver_items)
        _emit_boxes(book, group, uid, "赭橙竖向点缀片", "clay", orange_items)
    roof = clean(geom.buffer(-0.58, join_style="mitre"))
    book.plate(group, uid, "平屋面完成面", "top", roof, height + 0.055, height + 0.01)


def _g3_screen_cube(book, uid, p, geom, Z, cfg):
    c = cfg["params"]
    group = c["group"]
    height = p["diagnostic_height_m"]
    edges = list(_edges(geom, 0.30))
    core = clean(geom.buffer(-c["base_core_inset"], join_style="mitre"))
    book.plate(group, uid, "深灰退入玻璃基座", "glazing", core, c["base_h"], 0.04)
    book.plate(group, uid, "屏罩上部实体芯体", "stone", geom, height - 0.18, c["base_h"] - 0.05)
    _repeat_boxes(
        book,
        group,
        uid,
        "基座方柱列",
        "stone",
        edges,
        c["base_pitch"],
        c["base_column_w"],
        c["base_column_d"],
        0.02,
        c["base_h"] + 0.03,
        off0=-(c["base_column_d"] - 0.06),
        min_len=0.55,
    )
    z0, z1 = c["screen_z"]
    pattern_items = {}
    pattern = c["pattern"]
    for start, end, normal, length in edges:
        if length < 0.85:
            continue
        cursor = 0.02
        cursor_end = length - 0.02
        index = 0
        while cursor < cursor_end - 0.06:
            width = float(pattern[index % len(pattern)][0])
            material = pattern[index % len(pattern)][1]
            stop = min(cursor_end, cursor + width)
            if stop - cursor > 0.06:
                a = start + (end - start) * (cursor / length)
                b = start + (end - start) * (stop / length)
                pattern_items.setdefault(material, []).append((a, b, normal, z0, z1, c["panel_off"]))
            cursor = stop
            index += 1
    for material, items in pattern_items.items():
        _emit_quads(book, group, uid, "银灰/深灰交替穿孔屏皮", material, items)
    _repeat_boxes(
        book,
        group,
        uid,
        "基座上部金属屏缝",
        "steel",
        edges,
        c["seam_pitch"],
        c["seam_w"],
        c["seam_depth"],
        z0 + 0.05,
        z1 - 0.04,
        off0=0.065,
        min_len=0.70,
    )
    seam_zs = list(np.linspace(z0, z1, 4)[1:-1])
    _horizontal_boxes(
        book,
        group,
        uid,
        "屏皮水平拼缝",
        "steel",
        edges,
        seam_zs,
        0.048,
        c["seam_depth"],
        off0=0.065,
        inset=0.018,
    )
    _ring_band(book, group, uid, "平直银灰顶缘", "silver", geom, 0.14, z1 - 0.02, height)
    book.plate(group, uid, "屋面完成面", "top", geom.buffer(-0.38, join_style="mitre"), height + 0.05, height + 0.015)


def _i1_sports_enhance(book, uid, p, geom, Z, cfg):
    c = cfg["params"]
    group = c["group"]
    _BASE_GYM(book, uid, p, geom, Z)
    core = clean(geom.buffer(-c["glass_inset"], join_style="mitre"))
    core_edges = list(_edges(core, 0.28))
    for index, (z0, z1) in enumerate(c["glass_zones"]):
        _repeat_boxes(
            book,
            group,
            uid,
            "蓝绿幕墙竖梃组 " + str(index + 1),
            "metal",
            core_edges,
            c["mullion_pitch"],
            c["mullion_w"],
            c["mullion_depth"],
            z0,
            z1,
            off0=0.025,
            min_len=0.32,
        )
    _horizontal_boxes(
        book,
        group,
        uid,
        "幕墙水平横梃",
        "metal",
        core_edges,
        c["transom_z"],
        0.070,
        c["mullion_depth"],
        off0=0.032,
        inset=0.018,
    )
    outer_ring = clean(geom.buffer(c["balcony_out"], join_style="mitre"))
    inner_ring = clean(geom.buffer(-c["balcony_in"], join_style="mitre"))
    balcony = clean(outer_ring.difference(inner_ring))
    book.plate(group, uid, "层间外廊白色挑板与墙带", "limestone", balcony, c["balcony_z"][1], c["balcony_z"][0])
    rail_line = clean(geom.buffer(c["balcony_out"] - 0.13, join_style="mitre")).boundary
    zr0 = c["balcony_z"][1]
    zr1 = zr0 + c["rail_h"]
    book.wall(group, uid, "外廊透明玻璃栏板", "skylight", rail_line, zr0, zr1)
    book.wall(group, uid, "外廊金属扶手", "silver", rail_line, zr1, zr1 + 0.085)
    x0, y0, x1, y1 = geom.bounds
    south = (np.array([x0, y0]), np.array([x1, y0]), np.array([0.0, -1.0]), x1 - x0)
    portal = (x0 + (x1 - x0) * c["portal_x_frac"][0], x0 + (x1 - x0) * c["portal_x_frac"][1])
    _emit_boxes(
        book,
        group,
        uid,
        "南侧主入口暗玻璃凹口意象",
        "glazing",
        [
            _box_item(
                south,
                portal[0] - x0,
                portal[1] - x0,
                0.035,
                0.105,
                0.10,
                c["portal_h"],
            )
        ],
    )
    portal_frames = []
    for xx in portal:
        portal_frames.append(_box_item(south, xx - x0 - 0.16, xx - x0 + 0.16, 0.035, 0.155, 0.04, c["portal_h"] + 0.18))
    portal_frames.append(_box_item(south, portal[0] - x0 - 0.16, portal[1] - x0 + 0.16, 0.035, 0.16, c["portal_h"], c["portal_h"] + 0.22))
    _emit_boxes(book, group, uid, "南侧主入口石框", "limestone", portal_frames)
    door_frames = []
    door_glass = []
    start_x = x0 + c["south_door_pitch"] * 1.35
    for xx in np.arange(start_x, x1 - 2.0, c["south_door_pitch"]):
        if portal[0] - 1.2 <= xx <= portal[1] + 1.2:
            continue
        u = xx - x0
        door_frames.append(
            _box_item(south, u - c["south_door_w"] * 0.58, u + c["south_door_w"] * 0.58, 0.032, 0.11, 0.06, c["south_door_h"] + 0.10)
        )
        door_glass.append(
            _box_item(south, u - c["south_door_w"] * 0.5, u + c["south_door_w"] * 0.5, 0.105, 0.145, 0.15, c["south_door_h"])
        )
    _emit_boxes(book, group, uid, "南侧基座门套组", "steel", door_frames)
    _emit_boxes(book, group, uid, "南侧基座小门组", "glazing", door_glass)
    cx = (x0 + x1) * 0.5
    cy = (y0 + y1) * 0.5
    rx = (x1 - x0) * 0.5
    ring = clean(geom.buffer(2.0, join_style="mitre"))
    opening = Polygon()
    if "BL-I1-court" in Z and "BL-I1-F" in Z and "BL-I1-R" in Z:
        hole = Z["BL-I1-court"]
        ex, ey = Z["BL-I1-F"].centroid.coords[0]
        gx, gy = Z["BL-I1-R"].centroid.coords[0]
        opening = affinity.translate(hole, ex - gx, ey - gy)
    split = cy + 8.0
    planes = [(y0 - 4.0, split, 0.0), (split, y1 + 4.0, 1.0)]
    seam_count = max(2, int((x1 - x0) * 0.78 / c["roof_seam_x_pitch"]))
    for plane_index, (ya, yb, lift) in enumerate(planes):
        plan = ring.intersection(box(x0 - 5.0, ya, x1 + 5.0, yb))
        if not opening.is_empty:
            plan = plan.difference(opening)
        plan = clean(plan)
        for index in range(seam_count + 1):
            xx = cx + (index / seam_count - 0.5) * (x1 - x0) * 0.78
            cut = plan.intersection(LineString([(xx, ya - 2.0), (xx, yb + 2.0)]))
            for part_line in getparts(cut, "LineString"):
                coords = np.asarray(part_line.coords)
                if len(coords) < 2 or part_line.length < 0.8:
                    continue
                p0 = coords[0]
                p1 = coords[-1]

                def roof_z(xv, yv):
                    return 20.2 + 2.65 * ((xv - cx) / rx) ** 2 + (yv - ya) / (yb - ya) * 1.4 + lift

                book.seg(
                    group,
                    uid,
                    "白色金属曲面屋盖分缝 " + str(plane_index + 1),
                    "steel",
                    (p0[0], p0[1], roof_z(p0[0], p0[1]) + 0.035),
                    (p1[0], p1[1], roof_z(p1[0], p1[1]) + 0.035),
                    0.055,
                    0.030,
                )


def _ex_ellipse_tower(book, uid, p, geom, Z, cfg):
    c = cfg["params"]
    group = c["group"]
    height = p["diagnostic_height_m"]
    edges = list(_edges(geom, 0.25))
    book.plate(group, uid, "椭圆蓝绿玻璃塔身", "glazing", geom, height - 0.44, 0.05)
    _ring_band(book, group, uid, "塔脚深色勒脚", "stone", geom, 0.16, 0.02, 0.62)
    _repeat_boxes(
        book,
        group,
        uid,
        "银灰竖向遮阳鳍笼 · 环绕椭圆",
        "silver",
        edges,
        c["fin_pitch"],
        c["fin_w"],
        c["fin_depth"],
        c["fin_z"][0],
        c["fin_z"][1],
        off0=c["fin_off"],
        min_len=0.25,
    )
    for index, zc in enumerate(c["ring_z"]):
        _ring_band(
            book,
            group,
            uid,
            "浅银结构环箍 " + str(index + 1),
            "silver",
            geom,
            c["ring_depth"],
            zc - c["ring_h"] * 0.5,
            zc + c["ring_h"] * 0.5,
        )
    cap = clean(geom.buffer(c["cap_buffer"], join_style="round"))
    book.plate(group, uid, "椭圆金属冠盘", "silver", cap, height + 0.06, height - 0.40)
    grille_plan = clean(geom.buffer(0.30, join_style="round"))
    book.plate(group, uid, "冠盘中央格栅底", "metal", grille_plan, height + 0.16, height + 0.07)
    x0, y0, x1, y1 = grille_plan.bounds
    for x in np.arange(x0 + c["grille_spacing"] * 0.5, x1, c["grille_spacing"]):
        cut = grille_plan.intersection(LineString([(x, y0 - 1.0), (x, y1 + 1.0)]))
        for part_line in getparts(cut, "LineString"):
            if part_line.length < 1.0:
                continue
            coords = np.asarray(part_line.coords)
            book.seg(
                group,
                uid,
                "椭圆顶格栅纵梁",
                "silver",
                (coords[0][0], coords[0][1], height + 0.20),
                (coords[-1][0], coords[-1][1], height + 0.20),
                0.11,
                0.095,
            )
    for y in np.arange(y0 + c["grille_spacing"] * 0.5, y1, c["grille_spacing"]):
        cut = grille_plan.intersection(LineString([(x0 - 1.0, y), (x1 + 1.0, y)]))
        for part_line in getparts(cut, "LineString"):
            if part_line.length < 1.0:
                continue
            coords = np.asarray(part_line.coords)
            book.seg(
                group,
                uid,
                "椭圆顶格栅横梁",
                "silver",
                (coords[0][0], coords[0][1], height + 0.205),
                (coords[-1][0], coords[-1][1], height + 0.205),
                0.11,
                0.090,
            )


def _ex_green_podium(book, uid, p, geom, Z, cfg):
    c = cfg["params"]
    group = c["group"]
    height = p["diagnostic_height_m"]
    edges = list(_edges(geom, 0.30))
    core = clean(geom.buffer(-c["ground_core_inset"], join_style="mitre"))
    core_edges = list(_edges(core, 0.28))
    book.plate(group, uid, "退入深灰玻璃基座", "glazing", core, c["ground_h"], 0.04)
    book.plate(group, uid, "低翼浅灰主体墙", "limestone", geom, c["eave_z"][0] + 0.12, c["ground_h"] - 0.03)
    _repeat_boxes(
        book,
        group,
        uid,
        "底层浅灰柱列",
        "limestone",
        edges,
        c["column_pitch"],
        c["column_w"],
        c["column_d"],
        0.02,
        c["ground_h"] + 0.03,
        off0=-(c["column_d"] - 0.06),
        min_len=0.55,
    )
    z0, z1 = c["glass_zones"][0]
    _glass_band(
        book,
        group,
        uid,
        "首层深框横带窗",
        core_edges,
        z0,
        z1,
        0.12,
        c["module_m"],
        c["glass_frac"],
        off_frame=0.025,
        off_glass=0.052,
        frame_material="metal",
        glass_material="glazing",
        mullion_material="metal",
        mullion_w=0.060,
        mullion_depth=0.09,
        border=0.045,
    )
    z0, z1 = c["glass_zones"][1]
    _glass_band(
        book,
        group,
        uid,
        "上部深灰框横带窗",
        edges,
        z0,
        z1,
        c["margin"],
        c["module_m"],
        c["glass_frac"],
        off_frame=0.032,
        off_glass=0.06,
        frame_material="metal",
        glass_material="glazing",
        mullion_material="metal",
        mullion_w=0.060,
        mullion_depth=0.10,
        border=0.05,
    )
    _ring_band(book, group, uid, "红棕/暖橙挑出檐边", "clay", geom, c["eave_depth"], c["eave_z"][0], c["eave_z"][1])
    green_roof = clean(geom.buffer(-c["green_buffer"], join_style="mitre"))
    book.plate(group, uid, "退台绿化屋面", "planting", green_roof, height + 0.035, height - 0.045)
    rim = clean(geom.buffer(-0.08, join_style="mitre").difference(geom.buffer(-c["green_buffer"] - 0.02, join_style="mitre")))
    book.plate(group, uid, "挑檐浅色压顶", "limestone", rim, height + 0.04, height - 0.05)


def _c18_orange_eaves(book, uid, p, geom, Z, cfg):
    c = cfg["params"]
    group = c["group"]
    height = p["diagnostic_height_m"]
    edges = list(_edges(geom, 0.30))
    core = clean(geom.buffer(-c["core_inset"], join_style="mitre"))
    core_edges = list(_edges(core, 0.28))
    book.plate(group, uid, "浅石基座实体墙", "stone", geom, c["base_h"], 0.0)
    book.plate(group, uid, "上部内退玻璃主体", "glazing", core, height - c["eave_thick"] - 0.02, c["base_h"])
    outer = clean(geom.buffer(c["eave_buffer"], join_style="mitre"))
    book.plate(group, uid, "橙棕大挑檐屋盖", "top", outer, height, height - c["eave_thick"])
    book.plate(
        group,
        uid,
        "暖橙檐底",
        "warm",
        clean(outer.buffer(-0.07, join_style="mitre")),
        height - c["eave_thick"] + 0.005,
        height - c["eave_thick"] - 0.035,
    )
    fascia = clean(outer.difference(outer.buffer(-0.15, join_style="mitre")))
    book.plate(group, uid, "金属檐口收边", "silver", fascia, height + 0.035, height - c["eave_thick"] - 0.005)
    _ring_band(book, group, uid, "基座浅石压顶带", "limestone", geom, 0.17, c["base_h"] - 0.08, c["base_h"] + 0.30)
    z0, z1 = c["glass_z"]
    _repeat_boxes(
        book,
        group,
        uid,
        "上层玻璃细竖梃",
        "metal",
        core_edges,
        c["mullion_pitch"],
        0.065,
        0.105,
        z0,
        z1,
        off0=0.025,
        min_len=0.45,
    )
    _horizontal_boxes(
        book,
        group,
        uid,
        "上层玻璃横梃",
        "metal",
        core_edges,
        [7.45, 9.25],
        0.065,
        0.105,
        off0=0.032,
        inset=0.018,
    )
    _repeat_boxes(
        book,
        group,
        uid,
        "橙棕高直格栅屏 · 密度估计",
        "clay",
        edges,
        c["slat_pitch"],
        c["slat_w"],
        c["slat_depth"],
        c["slat_z"][0],
        c["slat_z"][1],
        off0=c["slat_off"],
        min_len=0.32,
    )
    _round_columns(
        book,
        group,
        uid,
        "檐下银灰圆柱 · 柱距推断",
        "silver",
        edges,
        c["column_pitch"],
        c["column_r"],
        0.02,
        height - c["eave_thick"] + 0.035,
        offset=c["column_off"],
        n=12,
    )
    for start, end, normal, length in edges:
        if length > 25.0:
            _shutter(book, group, uid, (start, end, normal, length), length * 0.72, c["shutter_w"], c["shutter_h"], off0=0.035)


def _c19_glass_pavilion(book, uid, p, geom, Z, cfg):
    c = cfg["params"]
    group = c["group"]
    height = p["diagnostic_height_m"]
    edges_g = list(_edges(geom, 0.30))
    core = clean(geom.buffer(-c["core_inset"], join_style="mitre"))
    core_edges = list(_edges(core, 0.28))
    roof_base = height - c["roof_thick"]
    book.plate(group, uid, "落地玻璃围护芯体", "glazing", core, roof_base + 0.04, c["glass_z"][0] - 0.03)
    outer = clean(geom.buffer(c["roof_buffer"], join_style="mitre"))
    book.plate(group, uid, "蓝灰金属大挑檐屋盖", "top", outer, height, roof_base)
    book.plate(
        group,
        uid,
        "暖色檐底",
        "warm",
        clean(outer.buffer(-0.09, join_style="mitre")),
        roof_base + 0.006,
        roof_base - 0.035,
    )
    fascia = clean(outer.difference(outer.buffer(-0.11, join_style="mitre")))
    book.plate(group, uid, "屋檐深灰金属收边", "steel", fascia, height + 0.035, roof_base - 0.005)
    _parallel_roof_seams(book, group, uid, "屋面放射/分段板缝", "metal", outer, c["roof_seam_pitch"], height + 0.045)
    _repeat_boxes(
        book,
        group,
        uid,
        "整面玻璃竖梃组",
        "metal",
        core_edges,
        c["mullion_pitch"],
        c["mullion_w"],
        c["mullion_depth"],
        c["glass_z"][0],
        roof_base + 0.02,
        off0=0.025,
        min_len=0.40,
    )
    _horizontal_boxes(
        book,
        group,
        uid,
        "落地玻璃横梃组",
        "metal",
        core_edges,
        c["transom_z"],
        0.065,
        c["mullion_depth"],
        off0=0.032,
        inset=0.016,
    )
    corner_quads = []
    for start, end, normal, length in core_edges:
        if length < 1.9:
            continue
        delta = end - start
        a = start
        b = start + delta * (c["corner_pier"] / length)
        c2 = end - delta * (c["corner_pier"] / length)
        corner_quads.append((a, b, normal, 0.06, roof_base + 0.02, 0.075))
        corner_quads.append((c2, end, normal, 0.06, roof_base + 0.02, 0.075))
    _emit_quads(book, group, uid, "浅石转角包墙", "limestone", corner_quads)
    _zone_boxes(
        book,
        group,
        uid,
        "橙棕竖格栅屏",
        "clay",
        core_edges,
        c["slat_zones"],
        c["slat_pitch"],
        c["slat_w"],
        c["slat_depth"],
        c["slat_z"][0],
        c["slat_z"][1],
        off0=0.095,
    )
    _round_columns(
        book,
        group,
        uid,
        "檐下银灰圆柱",
        "silver",
        edges_g,
        c["column_pitch"],
        c["column_r"],
        0.02,
        roof_base + 0.055,
        offset=c["column_off"],
        n=12,
    )
    for edge in core_edges:
        if edge[3] > 45.0:
            _double_door(
                book,
                group,
                uid,
                edge,
                edge[3] * 0.5,
                c["door_w"],
                c["door_h"],
                frame_off=0.052,
                depth=0.13,
                frame_material="metal",
                glass_material="glazing",
                panels=4,
            )


def _c16_low_activity(book, uid, p, geom, Z, cfg):
    c = cfg["params"]
    group = c["group"]
    height = p["diagnostic_height_m"]
    gf = clean(geom.simplify(c["simplify"], preserve_topology=True))
    edges_g = list(_edges(gf, 0.30))
    core = clean(gf.buffer(-c["core_inset"], join_style="mitre"))
    core_edges = list(_edges(core, 0.28))
    roof_base = height - c["roof_thick"]
    book.plate(group, uid, "上下玻璃界面芯体", "glazing", core, roof_base + 0.03, c["glass_lower_z"][0] - 0.03)
    outer = clean(geom.buffer(c["roof_buffer"], join_style="mitre"))
    book.plate(group, uid, "暖橙挑檐屋盖", "top", outer, height, roof_base)
    book.plate(
        group,
        uid,
        "暖橙木色檐底",
        "warm",
        clean(outer.buffer(-0.08, join_style="mitre")),
        roof_base + 0.006,
        roof_base - 0.035,
    )
    _parallel_roof_seams(book, group, uid, "檐面/屋面分缝", "steel", outer, c["roof_seam_pitch"], height + 0.045, 0.050, 0.026)
    fascia = clean(geom.buffer(c["fascia_out"], join_style="mitre")).difference(
        clean(geom.buffer(-c["fascia_in"], join_style="mitre"))
    )
    zf0, zf1 = c["fascia_z"]
    book.plate(group, uid, "中层浅石横带", "limestone", fascia, zf1, zf0)
    _repeat_boxes(
        book,
        group,
        uid,
        "中层石板竖拼缝",
        "taupe",
        edges_g,
        c["panel_seam_pitch"],
        0.030,
        0.026,
        zf0 + 0.06,
        zf1 - 0.06,
        off0=c["fascia_out"],
        min_len=0.55,
    )
    for part, zone, pitch in (
        ("下层玻璃竖梃", c["glass_lower_z"], c["lower_mullion_pitch"]),
        ("上层玻璃竖梃", c["glass_upper_z"], c["upper_mullion_pitch"]),
    ):
        _repeat_boxes(
            book,
            group,
            uid,
            part,
            "metal",
            core_edges,
            pitch,
            c["mullion_w"],
            c["mullion_depth"],
            zone[0],
            zone[1],
            off0=0.025,
            min_len=0.45,
        )
    _horizontal_boxes(
        book,
        group,
        uid,
        "玻璃横梃组",
        "metal",
        core_edges,
        [c["glass_lower_z"][0] + 1.72, c["glass_upper_z"][0] + 0.92],
        0.064,
        c["mullion_depth"],
        off0=0.032,
        inset=0.018,
    )
    _zone_boxes(
        book,
        group,
        uid,
        "下层橙棕格栅屏",
        "clay",
        core_edges,
        c["lower_screen_zones"],
        c["slat_pitch"],
        c["slat_w"],
        c["slat_depth"],
        c["glass_lower_z"][0] + 0.14,
        c["glass_lower_z"][1] - 0.04,
        off0=0.095,
    )
    _zone_boxes(
        book,
        group,
        uid,
        "上层橙棕格栅屏",
        "clay",
        core_edges,
        c["upper_screen_zones"],
        c["slat_pitch"],
        c["slat_w"],
        c["slat_depth"],
        c["glass_upper_z"][0] + 0.06,
        c["glass_upper_z"][1] - 0.08,
        off0=0.095,
    )
    _round_columns(
        book,
        group,
        uid,
        "檐下银灰圆柱",
        "silver",
        edges_g,
        c["column_pitch"],
        c["column_r"],
        0.02,
        roof_base + 0.06,
        offset=c["column_off"],
        n=12,
    )
    main_edge = max(core_edges, key=lambda item: item[3])
    _double_door(
        book,
        group,
        uid,
        main_edge,
        main_edge[3] * 0.5,
        c["door_w"],
        c["door_h"],
        frame_off=0.05,
        depth=0.12,
        frame_material="metal",
        glass_material="glazing",
        panels=4,
    )


def _h2_stepped_college(book, uid, p, geom, Z, cfg):
    c = cfg["params"]
    group = c["group"]
    geom = clean(geom)
    height = p["diagnostic_height_m"]
    storeys = int(c["storeys_visual"])
    floor_h = height / storeys
    plans = []
    terraces = []
    deck = geom
    for level in range(storeys):
        cuts = []
        for anchor in p.get("step_run_anchors_px", []):
            left, right, start_level = anchor
            if level >= start_level:
                cut_left = left - 8 if left == 3936 else left
                cuts.append(poly((cut_left, 1408, right, 1510)))
        top = geom if not cuts else clean(geom.difference(sh.union_all(cuts)))
        top = clean(top.buffer(-0.5, join_style="mitre").buffer(0.5, join_style="mitre"))
        terrace = clean(deck.difference(top)) if level > 0 else Polygon()
        plans.append(top)
        terraces.append(terrace)
        deck = top
    for level, plan in enumerate(plans):
        z0 = level * floor_h
        z1 = (level + 1) * floor_h
        slab_base = z1 - c["slab_h"]
        core = clean(plan.buffer(-c["inset"], join_style="mitre"))
        edges = list(_edges(core, 0.30))
        book.plate(group, uid, "退入带窗楼段", "glazing", core, slab_base - 0.015, z0 + 0.015)
        book.plate(group, uid, "温白连续挑板", "limestone", plan, z1, slab_base)
        _repeat_boxes(
            book,
            group,
            uid,
            "白色竖向墙墩与窗间柱",
            "limestone",
            edges,
            c["pier_pitch"],
            c["pier_w"],
            c["pier_depth"],
            z0 + 0.015,
            slab_base - 0.015,
            off0=-0.025,
            min_len=0.65,
        )
        _repeat_boxes(
            book,
            group,
            uid,
            "深灰细竖梃",
            "metal",
            edges,
            c["mullion_pitch"],
            c["mullion_w"],
            c["mullion_depth"],
            z0 + 0.03,
            slab_base - 0.03,
            off0=0.022,
            min_len=0.42,
        )
        _repeat_boxes(
            book,
            group,
            uid,
            "深灰竖向百叶段",
            "taupe",
            edges,
            c["pier_pitch"] * c["accent_pier_every"],
            0.76,
            0.105,
            z0 + 0.18,
            slab_base - 0.14,
            off0=0.05,
            min_len=1.4,
        )
        _horizontal_boxes(
            book,
            group,
            uid,
            "带窗横梃",
            "metal",
            edges,
            [(z0 + slab_base) * 0.5],
            0.058,
            0.11,
            off0=0.025,
            inset=0.014,
        )
        if level > 0:
            green = clean(terraces[level].buffer(-3.6, join_style="mitre"))
            if not green.is_empty and green.area > 4.0:
                book.plate(group, uid, "退台花园种植层", "planting", green, z0 + 0.115, z0 + 0.025)
    roof_plan = plans[-1]
    roof_green = clean(roof_plan.buffer(-c["roof_green_inset"], join_style="mitre"))
    if not roof_green.is_empty and roof_green.area > 8.0:
        book.plate(group, uid, "屋顶花园大面积绿化", "planting", roof_green, height + 0.115, height + 0.035)
    outer_roof = clean(roof_plan.buffer(-0.24, join_style="mitre"))
    if not outer_roof.is_empty:
        rim = clean(outer_roof.difference(roof_green)) if not roof_green.is_empty else outer_roof
        if not rim.is_empty:
            book.plate(group, uid, "屋面浅色完成面", "top", rim, height + 0.07, height + 0.012)


_STYLES = {
    "h5_fin_wing": _h5_fin_wing,
    "h5_stone_frame": _h5_stone_frame,
    "h6_lab_bands": _h6_lab_bands,
    "g2_stepped_frames": _g2_stepped_frames,
    "g3_screen_cube": _g3_screen_cube,
    "i1_sports_enhance": _i1_sports_enhance,
    "ex_ellipse_tower": _ex_ellipse_tower,
    "ex_green_podium": _ex_green_podium,
    "c18_orange_eaves": _c18_orange_eaves,
    "c19_glass_pavilion": _c19_glass_pavilion,
    "c16_low_activity": _c16_low_activity,
    "h2_stepped_college": _h2_stepped_college,
}


def build(book, id, p, g, Z):
    cfg = _RULES["buildings"].get(id)
    if cfg is None:
        return False
    if g is None or clean(g).is_empty:
        return False
    style = cfg.get("style")
    handler = _STYLES.get(style)
    if handler is None:
        return False
    handler(book, id, p, clean(g), Z, cfg)
    return True
