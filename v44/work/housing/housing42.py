from massing import *
from pathlib import Path
import json


_HERE = Path(__file__).resolve().parent
_CONFIG = json.loads((_HERE / "housing42.json").read_text(encoding="utf-8"))
_BUILDINGS = _CONFIG["buildings"]
_GROUP = _CONFIG["group"]


class _Batches:
    def __init__(self):
        self.data = {}

    def get(self, part, material):
        key = (part, material)
        if key not in self.data:
            self.data[key] = ([], [])
        return self.data[key]

    def flush(self, book, ident):
        for (part, material), (vertices, faces) in self.data.items():
            if vertices and faces:
                book.emit(
                    _GROUP,
                    ident,
                    part,
                    material,
                    np.asarray(vertices, dtype=float),
                    np.asarray(faces, dtype=int),
                )


def _point(edge, along, offset, height):
    start, delta, normal, length = edge
    horizontal = start + delta * (float(along) / length) + normal * float(offset)
    return [float(horizontal[0]), float(horizontal[1]), float(height)]


def _quad(vertices, faces, points):
    base = len(vertices)
    vertices.extend([[float(v[0]), float(v[1]), float(v[2])] for v in points])
    faces.append([base, base + 1, base + 2, base + 3])


def _front(batch, edge, along0, along1, offset, height0, height1):
    if along1 - along0 <= 1e-4 or height1 - height0 <= 1e-4:
        return
    vertices, faces = batch
    _quad(
        vertices,
        faces,
        [
            _point(edge, along0, offset, height0),
            _point(edge, along1, offset, height0),
            _point(edge, along1, offset, height1),
            _point(edge, along0, offset, height1),
        ],
    )


def _box(batch, edge, along0, along1, offset0, offset1, height0, height1):
    if (
        along1 - along0 <= 1e-4
        or abs(offset1 - offset0) <= 1e-4
        or height1 - height0 <= 1e-4
    ):
        return
    vertices, faces = batch
    a = _point(edge, along0, offset0, height0)
    b = _point(edge, along1, offset0, height0)
    c = _point(edge, along1, offset1, height0)
    d = _point(edge, along0, offset1, height0)
    e = _point(edge, along0, offset0, height1)
    f = _point(edge, along1, offset0, height1)
    g = _point(edge, along1, offset1, height1)
    h = _point(edge, along0, offset1, height1)
    base = len(vertices)
    vertices.extend([a, b, c, d, e, f, g, h])
    for local_face in (
        [3, 2, 6, 7],
        [1, 0, 4, 5],
        [2, 1, 5, 6],
        [0, 3, 7, 4],
        [7, 6, 5, 4],
        [0, 1, 2, 3],
    ):
        faces.append([base + index for index in local_face])


def _aabb(batch, x0, y0, x1, y1, height0, height1):
    if x1 - x0 <= 1e-4 or y1 - y0 <= 1e-4 or height1 - height0 <= 1e-4:
        return
    vertices, faces = batch
    base = len(vertices)
    vertices.extend(
        [
            [x0, y0, height0],
            [x1, y0, height0],
            [x1, y1, height0],
            [x0, y1, height0],
            [x0, y0, height1],
            [x1, y0, height1],
            [x1, y1, height1],
            [x0, y1, height1],
        ]
    )
    for local_face in (
        [3, 2, 6, 7],
        [1, 0, 4, 5],
        [2, 1, 5, 6],
        [0, 3, 7, 4],
        [7, 6, 5, 4],
        [0, 1, 2, 3],
    ):
        faces.append([base + index for index in local_face])


def _edges(geom, minimum_length=0.8):
    geom = clean(geom)
    for polygon in getparts(geom, "Polygon"):
        rings = [(polygon.exterior, False)]
        rings.extend((ring, True) for ring in polygon.interiors)
        for ring, is_hole in rings:
            coords = np.asarray(ring.coords, dtype=float)[:, :2]
            if len(coords) < 4:
                continue
            signed = np.sum(
                coords[:-1, 0] * coords[1:, 1] - coords[1:, 0] * coords[:-1, 1]
            )
            want_positive = not is_hole
            if (signed > 0) != want_positive:
                coords = coords[::-1]
            for start, end in zip(coords[:-1], coords[1:]):
                delta = end - start
                length = float(np.linalg.norm(delta))
                if length < minimum_length:
                    continue
                normal = np.array([delta[1], -delta[0]], dtype=float) / length
                yield start, delta, normal, length


def _bay_layout(length, margin, pitch):
    margin = min(float(margin), max(0.12, length * 0.20))
    span = max(0.3, float(length) - 2.0 * margin)
    count = max(1, int(round(span / float(pitch))))
    step = span / count
    return [
        margin + (index + 0.5) * step
        for index in range(count)
    ], step, margin


def _flat_roof(book, ident, footprint, height, cfg):
    parapet_height = float(cfg.get("parapet_height_m", 0.58))
    parapet_width = float(cfg.get("parapet_width_m", 0.28))
    inner = clean(footprint.buffer(-parapet_width, join_style="mitre"))
    if inner.is_empty:
        inner = clean(footprint)
    ring = clean(footprint.difference(inner))
    book.plate(_GROUP, ident, "女儿墙与屋面收边", "limestone", ring, height + parapet_height, height - 0.02)
    book.plate(_GROUP, ident, "屋面完成面", "top", inner, height + 0.055, height + 0.015)
    return inner


def _roof_core(batch, ident, footprint, height, element, part="屋面机房 · 位置估计"):
    x0, y0, x1, y1 = footprint.bounds
    core = box(
        x0 + (x1 - x0) * float(element["u0"]),
        y0 + (y1 - y0) * float(element["v0"]),
        x0 + (x1 - x0) * float(element["u1"]),
        y0 + (y1 - y0) * float(element["v1"]),
    )
    if not clean(footprint.buffer(-0.15, join_style="mitre")).contains(core):
        return
    cx0, cy0, cx1, cy1 = core.bounds
    top = height + float(element.get("height_m", 1.8))
    _aabb(batch, cx0, cy0, cx1, cy1, height + 0.02, top)
    _aabb(batch, cx0 - 0.12, cy0 - 0.12, cx1 + 0.12, cy1 + 0.12, top, top + 0.12)


def _balcony(
    batches,
    edge,
    center,
    half_width,
    face,
    outer,
    floor_height,
    slab_material="limestone",
    rail_material="skylight",
    rail_height=1.08,
):
    _box(
        batches.get("阳台挑板与栏板", slab_material),
        edge,
        center - half_width - 0.06,
        center + half_width + 0.06,
        face - 0.04,
        outer,
        floor_height - 0.11,
        floor_height + 0.085,
    )
    glass_offset = outer + 0.025
    _front(
        batches.get("阳台挑板与栏板", rail_material),
        edge,
        center - half_width,
        center + half_width,
        glass_offset,
        floor_height + 0.09,
        floor_height + rail_height,
    )
    _box(
        batches.get("阳台挑板与栏板", "steel"),
        edge,
        center - half_width - 0.02,
        center + half_width + 0.02,
        outer - 0.005,
        outer + 0.055,
        floor_height + rail_height,
        floor_height + rail_height + 0.065,
    )
    for post in (center - half_width, center + half_width):
        _box(
            batches.get("阳台挑板与栏板", "steel"),
            edge,
            post - 0.028,
            post + 0.028,
            face,
            outer + 0.045,
            floor_height + 0.09,
            floor_height + rail_height + 0.065,
        )


def _ribbon_slab(book, ident, profile, footprint, cfg, geoms):
    height = float(profile["diagnostic_height_m"])
    storeys = int(profile["storeys_reported"])
    pilotis_height = float(profile["pilotis"]["diagnostic_m"])
    inset = float(cfg["core_inset_m"])
    face = -inset
    upper_floors = storeys - 1
    upper_height = (height - pilotis_height) / upper_floors
    edges = list(_edges(footprint))
    long_edges = [edge for edge in edges if edge[3] >= float(cfg["long_side_min_m"])]
    short_edges = [edge for edge in edges if edge[3] < float(cfg["long_side_min_m"])]
    batches = _Batches()

    lobby = clean(footprint.buffer(-float(cfg["pilotis_lobby_inset_m"]), join_style="mitre"))
    book.plate(_GROUP, ident, "首层内退门厅 · 位置未逐门核", "glazing", lobby, pilotis_height - 0.25, 0.0)
    cover = clean(footprint.difference(lobby.buffer(0.04)))
    book.plate(_GROUP, ident, "首层架空上覆板", "limestone", cover, pilotis_height, pilotis_height - 0.24)
    for edge in edges:
        length = edge[3]
        usable = max(0.6, length - 1.1)
        count = max(1, int(round(usable / float(cfg["pilotis_column_pitch_m"]))))
        for index in range(count + 1):
            along = 0.55 + usable * index / count
            point = _point(edge, along, -0.74, 0.0)
            tube(
                book,
                _GROUP,
                ident,
                "首层柱网 · 可逆占位",
                "limestone",
                point[0],
                point[1],
                float(cfg["pilotis_column_radius_m"]),
                0.0,
                pilotis_height,
                8,
            )

    core = clean(footprint.buffer(-inset, join_style="mitre"))
    book.plate(_GROUP, ident, "上部内退主体", "limestone", core, height - 0.05, pilotis_height)

    for level in range(upper_floors):
        height0 = pilotis_height + level * upper_height
        height1 = height0 + upper_height
        if level > 0:
            for edge in edges:
                _box(
                    batches.get("连续水平楼板带", "limestone"),
                    edge,
                    -0.05,
                    edge[3] + 0.05,
                    face - 0.04,
                    face + 0.27,
                    height0 - 0.135,
                    height0 + 0.135,
                )
        window0 = height0 + 0.38
        window1 = height1 - 0.27
        for edge in long_edges:
            centers, step, _ = _bay_layout(edge[3], cfg["long_margin_m"], cfg["bay_pitch_m"])
            period = int(cfg["balcony_period"])
            offsets = set(int(value) for value in cfg["balcony_offsets"])
            for bay_index, center in enumerate(centers):
                balcony = (
                    bay_index % period in offsets
                    and bay_index not in (0, len(centers) - 1)
                )
                half_pane = step * (0.34 if balcony else 0.39)
                _front(
                    batches.get("门窗玻璃与竖梃", "glazing"),
                    edge,
                    center - half_pane,
                    center + half_pane,
                    face + 0.026,
                    window0,
                    window1,
                )
                _box(
                    batches.get("门窗玻璃与竖梃", "metal"),
                    edge,
                    center - 0.042,
                    center + 0.042,
                    face + 0.02,
                    face + 0.115,
                    window0,
                    window1,
                )
                if balcony:
                    _balcony(
                        batches,
                        edge,
                        center,
                        step * float(cfg["balcony_width_fraction"]) * 0.5,
                        face,
                        float(cfg["balcony_outer_offset_m"]),
                        height0,
                        slab_material="limestone",
                        rail_material="skylight",
                        rail_height=float(cfg["balcony_rail_height_m"]),
                    )
        for edge in short_edges:
            centers, step, _ = _bay_layout(edge[3], cfg["end_margin_m"], cfg["end_window_pitch_m"])
            for center in centers:
                half_pane = step * float(cfg["end_window_width_fraction"]) * 0.5
                _front(
                    batches.get("门窗玻璃与竖梃", "glazing"),
                    edge,
                    center - half_pane,
                    center + half_pane,
                    face + 0.026,
                    window0 + 0.30,
                    window1 - 0.12,
                )
                _box(
                    batches.get("门窗玻璃与竖梃", "metal"),
                    edge,
                    center - 0.038,
                    center + 0.038,
                    face + 0.02,
                    face + 0.11,
                    window0 + 0.30,
                    window1 - 0.12,
                )

    roof_inner = _flat_roof(book, ident, footprint, height, cfg)
    for element in cfg.get("roof_cores", []):
        _roof_core(batches.get("屋面机房 · 位置估计", "limestone"), ident, roof_inner, height + 0.05, element)
        x0, y0, x1, y1 = roof_inner.bounds
        cx0 = x0 + (x1 - x0) * float(element["u0"]) - 0.1
        cx1 = x0 + (x1 - x0) * float(element["u1"]) + 0.1
        cy0 = y0 + (y1 - y0) * float(element["v0"]) - 0.1
        cy1 = y0 + (y1 - y0) * float(element["v1"]) + 0.1
        top = height + 0.05 + float(element.get("height_m", 1.8))
        _aabb(batches.get("屋面压顶 · 设备罩", "concrete"), cx0, cy0, cx1, cy1, top + 0.02, top + 0.14)
    batches.flush(book, ident)
    return True


def _postdoc_slab(book, ident, profile, footprint, cfg, geoms):
    height = float(profile["diagnostic_height_m"])
    storeys = int(profile["storeys_reported"])
    floor_height = height / storeys
    inset = float(cfg["core_inset_m"])
    face = -inset
    edges = list(_edges(footprint))
    long_edges = [edge for edge in edges if edge[3] >= float(cfg["long_side_min_m"])]
    short_edges = [edge for edge in edges if edge[3] < float(cfg["long_side_min_m"])]
    batches = _Batches()
    core = clean(footprint.buffer(-inset, join_style="mitre"))
    book.plate(_GROUP, ident, "主体与深窗内退面", "limestone", core, height - 0.05, 0.0)

    for edge in edges:
        _box(
            batches.get("首层玻璃界面", "glazing"),
            edge,
            float(cfg["ground_margin_m"]),
            edge[3] - float(cfg["ground_margin_m"]),
            face + 0.025,
            face + 0.07,
            float(cfg["ground_sill_m"]),
            floor_height - 0.38,
        )
        _box(
            batches.get("连续水平楼板带", "limestone"),
            edge,
            -0.04,
            edge[3] + 0.04,
            face - 0.04,
            face + 0.30,
            0.10,
            0.36,
        )

    for level in range(1, storeys + 1):
        band_height = level * floor_height
        for edge in edges:
            _box(
                batches.get("连续水平楼板带", "limestone"),
                edge,
                -0.04,
                edge[3] + 0.04,
                face - 0.04,
                face + 0.30,
                band_height - 0.135,
                band_height + 0.135,
            )

    center_span = cfg["center_glass_span"]
    pier_spans = cfg["pier_spans"]
    outer_wings = cfg["outer_wings"]
    for edge in long_edges:
        length = edge[3]
        for span0, span1 in pier_spans:
            _box(
                batches.get("竖向实墙带", "limestone"),
                edge,
                length * float(span0),
                length * float(span1),
                face - 0.05,
                face + 0.22,
                float(cfg["ground_sill_m"]),
                height - 0.10,
            )
        c0, c1 = length * float(center_span[0]), length * float(center_span[1])
        for level in range(1, storeys):
            height0 = level * floor_height + 0.39
            height1 = (level + 1) * floor_height - 0.34
            _front(
                batches.get("门窗玻璃与竖梃", "glazing"),
                edge,
                c0,
                c1,
                face + 0.025,
                height0,
                height1,
            )
        for fraction in cfg["center_mullions"]:
            along = c0 + (c1 - c0) * float(fraction)
            _box(
                batches.get("门窗玻璃与竖梃", "metal"),
                edge,
                along - 0.045,
                along + 0.045,
                face + 0.02,
                face + 0.125,
                float(cfg["ground_sill_m"]),
                height - 0.22,
            )
        for wing_index, (wing0, wing1) in enumerate(outer_wings):
            start, end = length * float(wing0), length * float(wing1)
            bays = int(cfg["wing_bay_count"])
            step = (end - start) / bays
            for bay in range(bays):
                center = start + (bay + 0.5) * step
                is_balcony = bay == (0 if wing_index == 0 else bays - 1)
                for level in range(1, storeys):
                    height0 = level * floor_height
                    height1 = (level + 1) * floor_height
                    half_pane = step * (0.30 if is_balcony else 0.34)
                    _front(
                        batches.get("门窗玻璃与竖梃", "glazing"),
                        edge,
                        center - half_pane,
                        center + half_pane,
                        face + 0.026,
                        height0 + 0.52,
                        height1 - 0.38,
                    )
                    _box(
                        batches.get("门窗玻璃与竖梃", "metal"),
                        edge,
                        center - 0.04,
                        center + 0.04,
                        face + 0.02,
                        face + 0.115,
                        height0 + 0.52,
                        height1 - 0.38,
                    )
                    if is_balcony:
                        _balcony(
                            batches,
                            edge,
                            center,
                            step * float(cfg["wing_balcony_width_fraction"]) * 0.5,
                            face,
                            float(cfg["balcony_outer_offset_m"]),
                            height0,
                            slab_material="limestone",
                            rail_material="skylight",
                            rail_height=float(cfg["balcony_rail_height_m"]),
                        )
    for edge in short_edges:
        centers, step, _ = _bay_layout(edge[3], cfg["end_margin_m"], cfg["end_window_pitch_m"])
        for center in centers:
            half_pane = step * float(cfg["end_window_width_fraction"]) * 0.5
            for level in range(1, storeys):
                height0 = level * floor_height
                height1 = (level + 1) * floor_height
                _front(
                    batches.get("门窗玻璃与竖梃", "glazing"),
                    edge,
                    center - half_pane,
                    center + half_pane,
                    face + 0.026,
                    height0 + 0.70,
                    height1 - 0.55,
                )
                _box(
                    batches.get("门窗玻璃与竖梃", "metal"),
                    edge,
                    center - 0.038,
                    center + 0.038,
                    face + 0.02,
                    face + 0.11,
                    height0 + 0.70,
                    height1 - 0.55,
                )

    roof_inner = _flat_roof(book, ident, footprint, height, cfg)
    for element in cfg.get("roof_cores", []):
        _roof_core(batches.get("屋面机房 · 位置估计", "limestone"), ident, roof_inner, height + 0.05, element)
        x0, y0, x1, y1 = roof_inner.bounds
        cx0 = x0 + (x1 - x0) * float(element["u0"]) - 0.1
        cx1 = x0 + (x1 - x0) * float(element["u1"]) + 0.1
        cy0 = y0 + (y1 - y0) * float(element["v0"]) - 0.1
        cy1 = y0 + (y1 - y0) * float(element["v1"]) + 0.1
        top = height + 0.05 + float(element.get("height_m", 1.8))
        _aabb(batches.get("屋面压顶 · 设备罩", "concrete"), cx0, cy0, cx1, cy1, top + 0.02, top + 0.14)
        if element.get("mechanical", False):
            mid = (cx0 + cx1) * 0.5
            _aabb(
                batches.get("屋面机组 · 外观估计", "metal"),
                cx0 + 0.45,
                cy0 + 0.40,
                mid - 0.20,
                cy1 - 0.40,
                top + 0.14,
                top + 0.82,
            )
            _aabb(
                batches.get("屋面机组 · 外观估计", "silver"),
                mid + 0.20,
                cy0 + 0.40,
                cx1 - 0.45,
                cy1 - 0.40,
                top + 0.14,
                top + 0.68,
            )
    batches.flush(book, ident)
    return True


def _orange_tower(book, ident, profile, footprint, cfg, geoms):
    height = float(profile["diagnostic_height_m"])
    storeys = int(profile["storeys_reported"])
    floor_height = height / storeys
    inset = float(cfg["core_inset_m"])
    face = -inset
    edges = list(_edges(footprint))
    long_edges = [edge for edge in edges if edge[3] >= float(cfg["long_side_min_m"])]
    short_edges = [edge for edge in edges if edge[3] < float(cfg["long_side_min_m"])]
    batches = _Batches()
    core = clean(footprint.buffer(-inset, join_style="mitre"))
    book.plate(_GROUP, ident, "白色主体与山墙基底", "limestone", core, height - 0.05, 0.0)

    for level in range(1, storeys + 1):
        band_height = level * floor_height
        for edge in edges:
            _box(
                batches.get("白色水平楼板带", "limestone"),
                edge,
                -0.035,
                edge[3] + 0.035,
                face - 0.04,
                face + 0.31,
                band_height - 0.14,
                band_height + 0.14,
            )

    balcony_indices = set(int(value) for value in cfg["balcony_bays"])
    for edge in long_edges:
        length = edge[3]
        span0, span1 = cfg["long_bay_span"]
        start, end = length * float(span0), length * float(span1)
        bays = int(cfg["long_bays"])
        step = (end - start) / bays
        for bay in range(bays):
            center = start + (bay + 0.5) * step
            half_pane = step * float(cfg["pane_width_fraction"]) * 0.5
            for level in range(storeys):
                height0 = level * floor_height
                height1 = (level + 1) * floor_height
                _front(
                    batches.get("门窗玻璃与竖梃", "glazing"),
                    edge,
                    center - half_pane,
                    center + half_pane,
                    face + 0.026,
                    height0 + (0.42 if level == 0 else 0.52),
                    height1 - 0.37,
                )
                if bay in balcony_indices and level > 0:
                    _balcony(
                        batches,
                        edge,
                        center,
                        step * float(cfg["balcony_width_fraction"]) * 0.5,
                        face,
                        float(cfg["balcony_outer_offset_m"]),
                        height0,
                        slab_material="limestone",
                        rail_material="skylight",
                        rail_height=float(cfg["balcony_rail_height_m"]),
                    )
                elif bay not in balcony_indices:
                    _box(
                        batches.get("门窗玻璃与竖梃", "metal"),
                        edge,
                        center - 0.040,
                        center + 0.040,
                        face + 0.02,
                        face + 0.12,
                        height0 + 0.52,
                        height1 - 0.37,
                    )
        for fin0, fin1 in cfg["fin_pairs"]:
            for fraction in (fin0, fin1):
                _box(
                    batches.get("黄橙成对竖片与窗间框", "ochre"),
                    edge,
                    length * float(fraction) - float(cfg["fin_width_m"]) * 0.5,
                    length * float(fraction) + float(cfg["fin_width_m"]) * 0.5,
                    face - 0.02,
                    face + float(cfg["fin_depth_m"]),
                    floor_height + 0.12,
                    height - 0.12,
                )
            if cfg.get("orange_transoms", True):
                along0, along1 = length * float(fin0), length * float(fin1)
                for level in range(1, storeys):
                    base_height = level * floor_height
                    _box(
                        batches.get("黄橙成对竖片与窗间框", "ochre"),
                        edge,
                        along0 + float(cfg["fin_width_m"]) * 0.35,
                        along1 - float(cfg["fin_width_m"]) * 0.35,
                        face + 0.02,
                        face + 0.20,
                        base_height + 0.16,
                        base_height + 0.46,
                    )
        core_start = length * float(cfg["central_core_span"][0])
        core_end = length * float(cfg["central_core_span"][1])
        _box(
            batches.get("中央白色凸核", "limestone"),
            edge,
            core_start,
            core_end,
            face - 0.05,
            face + float(cfg["central_core_protrusion_m"]),
            0.0,
            height + float(cfg["central_core_overrun_m"]),
        )
        slot_center = (core_start + core_end) * 0.5
        slot_half = float(cfg["core_slot_width_m"]) * 0.5
        _front(
            batches.get("中央白色凸核", "glazing"),
            edge,
            slot_center - slot_half,
            slot_center + slot_half,
            face + float(cfg["central_core_protrusion_m"]) + 0.02,
            floor_height * 2.0 + 0.4,
            height - 1.4,
        )
        for side in (-1.0, 1.0):
            along = slot_center + side * (slot_half + 0.045)
            _box(
                batches.get("中央白色凸核", "metal"),
                edge,
                along - 0.035,
                along + 0.035,
                face + float(cfg["central_core_protrusion_m"]),
                face + float(cfg["central_core_protrusion_m"]) + 0.10,
                floor_height * 2.0 + 0.4,
                height - 1.4,
            )
        for height_line in (floor_height * 2.0 + 0.4, height - 1.4):
            _box(
                batches.get("中央白色凸核", "metal"),
                edge,
                slot_center - slot_half,
                slot_center + slot_half,
                face + float(cfg["central_core_protrusion_m"]),
                face + float(cfg["central_core_protrusion_m"]) + 0.10,
                height_line - 0.045,
                height_line + 0.045,
            )

    for edge in short_edges:
        centers, step, _ = _bay_layout(edge[3], cfg["end_margin_m"], cfg["end_window_pitch_m"])
        for bay_index, center in enumerate(centers):
            half_pane = step * float(cfg["end_window_width_fraction"]) * 0.5
            for level in range(storeys):
                height0 = level * floor_height
                height1 = (level + 1) * floor_height
                _front(
                    batches.get("山墙竖窗", "glazing"),
                    edge,
                    center - half_pane,
                    center + half_pane,
                    face + 0.026,
                    height0 + 0.72,
                    height1 - 0.58,
                )
                _box(
                    batches.get("山墙竖窗", "metal"),
                    edge,
                    center - 0.038,
                    center + 0.038,
                    face + 0.02,
                    face + 0.11,
                    height0 + 0.72,
                    height1 - 0.58,
                )
            if bay_index in (0, len(centers) - 1):
                _box(
                    batches.get("山墙黄橙收边 · 推断", "ochre"),
                    edge,
                    center - 0.16,
                    center + 0.16,
                    face - 0.02,
                    face + float(cfg["end_accent_depth_m"]),
                    floor_height + 0.15,
                    height - 0.15,
                )

    roof_inner = _flat_roof(book, ident, footprint, height, cfg)
    for element in cfg.get("roof_cores", []):
        _roof_core(batches.get("屋面机房 · 位置估计", "limestone"), ident, roof_inner, height + 0.05, element)
        x0, y0, x1, y1 = roof_inner.bounds
        cx0 = x0 + (x1 - x0) * float(element["u0"]) - 0.11
        cx1 = x0 + (x1 - x0) * float(element["u1"]) + 0.11
        cy0 = y0 + (y1 - y0) * float(element["v0"]) - 0.11
        cy1 = y0 + (y1 - y0) * float(element["v1"]) + 0.11
        top = height + 0.05 + float(element.get("height_m", 1.8))
        _aabb(batches.get("屋面压顶 · 设备罩", "concrete"), cx0, cy0, cx1, cy1, top + 0.02, top + 0.14)
    batches.flush(book, ident)
    return True


def _perimeter_tower_c1(book, ident, profile, footprint, cfg, geoms):
    height = float(profile["diagnostic_height_m"])
    storeys = int(profile["storeys_reported"])
    floor_height = height / storeys
    inset = float(cfg["core_inset_m"])
    face = -inset
    edges = list(_edges(footprint, float(cfg["minimum_edge_m"])))
    batches = _Batches()
    core = clean(footprint.buffer(-inset, join_style="mitre"))
    book.plate(_GROUP, ident, "主体与不规则层带基面", "limestone", core, height - 0.05, 0.0)

    for level in range(1, storeys):
        band_height = level * floor_height
        for edge in edges:
            _box(
                batches.get("深灰层带与白色挑板", "limestone"),
                edge,
                -0.035,
                edge[3] + 0.035,
                face - 0.04,
                face + 0.30,
                band_height - 0.13,
                band_height + 0.13,
            )
            _box(
                batches.get("深灰层带与白色挑板", "concrete"),
                edge,
                -0.03,
                edge[3] + 0.03,
                face + 0.24,
                face + 0.33,
                band_height - 0.045,
                band_height + 0.045,
            )

    for edge_index, edge in enumerate(edges):
        length = edge[3]
        centers, step, margin = _bay_layout(length, cfg["bay_margin_m"], cfg["bay_pitch_m"])
        long_edge = length >= float(cfg["balcony_min_edge_m"])
        for bay_index, center in enumerate(centers):
            half_pane = step * float(cfg["pane_width_fraction"]) * 0.5
            for level in range(storeys):
                height0 = level * floor_height
                height1 = (level + 1) * floor_height
                _front(
                    batches.get("蓝灰反射玻璃与竖梃", "glazing"),
                    edge,
                    center - half_pane,
                    center + half_pane,
                    face + 0.026,
                    height0 + (0.56 if level == 0 else 0.50),
                    height1 - 0.36,
                )
                if bay_index % 2 == 0:
                    _box(
                        batches.get("蓝灰反射玻璃与竖梃", "metal"),
                        edge,
                        center - 0.042,
                        center + 0.042,
                        face + 0.02,
                        face + 0.125,
                        height0 + (0.56 if level == 0 else 0.50),
                        height1 - 0.36,
                    )
                if long_edge and level > 0 and bay_index % int(cfg["balcony_period"]) == int(cfg["balcony_offset"]):
                    _balcony(
                        batches,
                        edge,
                        center,
                        step * float(cfg["balcony_width_fraction"]) * 0.5,
                        face,
                        float(cfg["balcony_outer_offset_m"]),
                        height0,
                        slab_material="concrete",
                        rail_material="skylight",
                        rail_height=float(cfg["balcony_rail_height_m"]),
                    )
            if long_edge and bay_index < len(centers) - 1 and bay_index % int(cfg["fin_period"]) == int(cfg["fin_offset"]):
                joint = center + step * 0.5
                _box(
                    batches.get("橙铜竖框 · 只随可见长边节奏", "ochre"),
                    edge,
                    joint - float(cfg["fin_width_m"]) * 0.5,
                    joint + float(cfg["fin_width_m"]) * 0.5,
                    face - 0.03,
                    face + float(cfg["fin_depth_m"]),
                    floor_height + 0.10,
                    height - 0.12,
                )
        if not long_edge and length >= 4.0 and len(centers) > 1:
            joint = margin + step * max(1, len(centers) // 2)
            _box(
                batches.get("橙铜竖框 · 只随可见长边节奏", "ochre"),
                edge,
                joint - float(cfg["fin_width_m"]) * 0.45,
                joint + float(cfg["fin_width_m"]) * 0.45,
                face - 0.03,
                face + float(cfg["fin_depth_m"]) * 0.72,
                floor_height + 0.10,
                height - 0.12,
            )

    _flat_roof(book, ident, footprint, height, cfg)
    roof_core = cfg.get("roof_core")
    if roof_core:
        x0, y0, x1, y1 = footprint.bounds
        candidate = box(
            x0 + (x1 - x0) * float(roof_core["u0"]),
            y0 + (y1 - y0) * float(roof_core["v0"]),
            x0 + (x1 - x0) * float(roof_core["u1"]),
            y0 + (y1 - y0) * float(roof_core["v1"]),
        )
        if clean(footprint.buffer(-0.25, join_style="mitre")).contains(candidate):
            cx0, cy0, cx1, cy1 = candidate.bounds
            top = height + float(roof_core.get("height_m", 2.0))
            _aabb(batches.get("屋面出梯间 · 位置估计", "limestone"), cx0, cy0, cx1, cy1, height + 0.03, top)
            _aabb(batches.get("屋面出梯间 · 位置估计", "concrete"), cx0 - 0.14, cy0 - 0.14, cx1 + 0.14, cy1 + 0.14, top, top + 0.14)
            _aabb(batches.get("屋面出梯间 · 位置估计", "top"), cx0 + 0.35, cy0 + 0.35, cx1 - 0.35, cy1 - 0.35, top + 0.14, top + 0.19)
    batches.flush(book, ident)
    return True


def _h1_college(book, ident, profile, footprint, cfg, geoms):
    height = float(profile["diagnostic_height_m"])
    storeys = int(profile["storeys_reported"])
    floor_height = height / storeys
    inset = float(cfg["core_inset_m"])
    face = -inset
    batches = _Batches()

    terrace_key = cfg["terrace_control_id"]
    terrace = geoms.get(terrace_key)
    if terrace is None or terrace.is_empty:
        x0, y0, x1, y1 = footprint.bounds
        terrace = box(
            x0 + (x1 - x0) * float(cfg["fallback_terrace"][0]),
            y0 + (y1 - y0) * float(cfg["fallback_terrace"][1]),
            x0 + (x1 - x0) * float(cfg["fallback_terrace"][2]),
            y0 + (y1 - y0) * float(cfg["fallback_terrace"][3]),
        )
    terrace = clean(terrace.intersection(footprint.buffer(-0.12, join_style="mitre")))
    lower_floors = storeys - int(cfg["upper_floors_over_terrace"])
    lower_height = lower_floors * floor_height
    lower_core = clean(footprint.buffer(-inset, join_style="mitre"))
    upper_footprint = clean(footprint.difference(terrace))
    if upper_footprint.is_empty:
        upper_footprint = clean(footprint)
    upper_core = clean(upper_footprint.buffer(-inset, join_style="mitre"))
    book.plate(_GROUP, ident, "下部围合式白墙主体", "limestone", lower_core, lower_height, 0.0)
    book.plate(_GROUP, ident, "上部退台两翼", "limestone", upper_core, height - 0.05, lower_height)

    def facade(edges_to_build, level_range, upper_band=False):
        for edge_index, edge in enumerate(edges_to_build):
            length = edge[3]
            centers, step, _ = _bay_layout(length, cfg["bay_margin_m"], cfg["bay_pitch_m"])
            for level in level_range:
                height0 = level * floor_height
                height1 = (level + 1) * floor_height
                for bay_index, center in enumerate(centers):
                    half_pane = step * float(cfg["pane_width_fraction"]) * 0.5
                    pane0 = height0 + (float(cfg["ground_sill_m"]) if level == 0 else 0.70)
                    pane1 = height1 - (float(cfg["ground_head_m"]) if level == 0 else 0.60)
                    _front(
                        batches.get("深色窗与连续玻璃", "glazing"),
                        edge,
                        center - half_pane,
                        center + half_pane,
                        face + 0.026,
                        pane0,
                        pane1,
                    )
                    _box(
                        batches.get("深色窗与连续玻璃", "metal"),
                        edge,
                        center - 0.036,
                        center + 0.036,
                        face + 0.02,
                        face + 0.115,
                        pane0,
                        pane1,
                    )
                    signature = (edge_index * 37 + bay_index * 17 + level * 11 + 5) % 100
                    threshold = float(cfg["yellow_frame_upper_percent"] if upper_band or level >= lower_floors else cfg["yellow_frame_lower_percent"])
                    if signature < threshold:
                        frame_thickness = float(cfg["yellow_frame_thickness_m"])
                        frame_depth = float(cfg["yellow_frame_depth_m"])
                        outer0, outer1 = center - half_pane - frame_thickness, center + half_pane + frame_thickness
                        lower0, lower1 = pane0 - frame_thickness, pane1 + frame_thickness
                        _box(batches.get("黄色窗套与白色挑板", "ochre"), edge, outer0, outer1, face + 0.03, face + frame_depth, lower0, pane0)
                        _box(batches.get("黄色窗套与白色挑板", "ochre"), edge, outer0, outer1, face + 0.03, face + frame_depth, pane1, lower1)
                        _box(batches.get("黄色窗套与白色挑板", "ochre"), edge, outer0, center - half_pane, face + 0.03, face + frame_depth, pane0, pane1)
                        _box(batches.get("黄色窗套与白色挑板", "ochre"), edge, center + half_pane, outer1, face + 0.03, face + frame_depth, pane0, pane1)

    lower_edges = list(_edges(footprint, cfg["minimum_edge_m"]))
    upper_edges = list(_edges(upper_footprint, cfg["minimum_edge_m"]))
    facade(lower_edges, range(lower_floors), False)
    facade(upper_edges, range(lower_floors, storeys), True)

    for level in range(1, lower_floors + 1):
        band_height = level * floor_height
        target_edges = lower_edges if level < lower_floors else upper_edges
        for edge in target_edges:
            _box(
                batches.get("黄色窗套与白色挑板", "limestone"),
                edge,
                -0.035,
                edge[3] + 0.035,
                face - 0.04,
                face + 0.30,
                band_height - 0.14,
                band_height + 0.14,
            )
    for level in range(lower_floors + 1, storeys):
        band_height = level * floor_height
        for edge in upper_edges:
            _box(
                batches.get("黄色窗套与白色挑板", "limestone"),
                edge,
                -0.035,
                edge[3] + 0.035,
                face - 0.04,
                face + 0.30,
                band_height - 0.14,
                band_height + 0.14,
            )

    low_exposed = clean(lower_core.difference(upper_core.buffer(0.02)))
    if not low_exposed.is_empty:
        book.plate(_GROUP, ident, "低区屋面与外露收边", "top", low_exposed, lower_height + 0.035, lower_height + 0.005)

    if not terrace.is_empty:
        book.plate(_GROUP, ident, "FAC-H1-T1 退台铺面", "stone", terrace, lower_height + 0.075, lower_height + 0.025)
        inner_terrace = clean(terrace.buffer(-0.55, join_style="mitre"))
        if not inner_terrace.is_empty:
            rim = clean(terrace.difference(inner_terrace))
            book.plate(_GROUP, ident, "退台白色女儿墙与花池边", "limestone", rim, lower_height + 1.04, lower_height + 0.03)
            tx0, ty0, tx1, ty1 = inner_terrace.bounds
            bed_specs = [
                (0.03, 0.16, 0.97, 0.41),
                (0.03, 0.53, 0.46, 0.86),
                (0.54, 0.53, 0.97, 0.86),
            ]
            for bx0, by0, bx1, by1 in bed_specs:
                bed = box(
                    tx0 + (tx1 - tx0) * bx0,
                    ty0 + (ty1 - ty0) * by0,
                    tx0 + (tx1 - tx0) * bx1,
                    ty0 + (ty1 - ty0) * by1,
                ).intersection(inner_terrace.buffer(-0.25, join_style="mitre"))
                if bed.is_empty or bed.area < 1.2:
                    continue
                inner_bed = clean(bed.buffer(-0.20, join_style="mitre"))
                if inner_bed.is_empty:
                    continue
                book.plate(_GROUP, ident, "退台种植池白边", "limestone", clean(bed.difference(inner_bed)), lower_height + 0.34, lower_height + 0.06)
                book.plate(_GROUP, ident, "退台种植 · 类型估计", "planting", inner_bed, lower_height + 0.38, lower_height + 0.12)

    roof_inner = _flat_roof(book, ident, upper_core, height, cfg)
    if not roof_inner.is_empty:
        rx0, ry0, rx1, ry1 = roof_inner.bounds
        green_specs = [
            (0.04, 0.66, 0.38, 0.95),
            (0.44, 0.08, 0.96, 0.31),
            (0.56, 0.58, 0.94, 0.90),
        ]
        for gx0, gy0, gx1, gy1 in green_specs:
            patch = roof_inner.intersection(
                box(
                    rx0 + (rx1 - rx0) * gx0,
                    ry0 + (ry1 - ry0) * gy0,
                    rx0 + (rx1 - rx0) * gx1,
                    ry0 + (ry1 - ry0) * gy1,
                ).buffer(-0.28, join_style="mitre")
            )
            if patch.is_empty or patch.area < 1.5:
                continue
            book.plate(_GROUP, ident, "屋面绿化带白边", "limestone", patch, height + 0.31, height + 0.06)
            planting = clean(patch.buffer(-0.28, join_style="mitre"))
            if not planting.is_empty:
                book.plate(_GROUP, ident, "屋面绿化 · 范围推断", "planting", planting, height + 0.35, height + 0.18)

    for element in cfg.get("roof_cores", []):
        _roof_core(batches.get("白色屋面机房 · 位置估计", "limestone"), ident, roof_inner, height + 0.05, element)
        x0, y0, x1, y1 = roof_inner.bounds
        cx0 = x0 + (x1 - x0) * float(element["u0"]) - 0.10
        cx1 = x0 + (x1 - x0) * float(element["u1"]) + 0.10
        cy0 = y0 + (y1 - y0) * float(element["v0"]) - 0.10
        cy1 = y0 + (y1 - y0) * float(element["v1"]) + 0.10
        top = height + 0.05 + float(element.get("height_m", 1.8))
        _aabb(batches.get("白色屋面机房 · 位置估计", "concrete"), cx0, cy0, cx1, cy1, top + 0.02, top + 0.14)
    batches.flush(book, ident)
    return True


_STYLES = {
    "ribbon_slab": _ribbon_slab,
    "postdoc_slab": _postdoc_slab,
    "orange_balcony_tower": _orange_tower,
    "c1_perimeter_tower": _perimeter_tower_c1,
    "h1_college_terrace": _h1_college,
}


def build(book, identifier, profile, footprint, geoms):
    config = _BUILDINGS.get(identifier)
    if config is None or profile is None or footprint is None:
        return False
    if geoms is None:
        geoms = {}
    geometry = clean(footprint)
    if geometry.is_empty or float(geometry.area) < 2.0:
        return False
    handler = _STYLES.get(config.get("style"))
    if handler is None:
        return False
    return bool(handler(book, identifier, profile, geometry, config, geoms))
