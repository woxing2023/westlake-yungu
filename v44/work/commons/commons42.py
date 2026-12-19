"""V42 commons: evidence-bounded replacements for C16-C19 and S-GATE.

The module consumes the same MeshBook passed by massing.derive and reads only
commons42.json beside this file. It does not load scenes, historical blends,
derive.py, or any shared project state.
"""
from pathlib import Path
import json
import math
import numpy as np
from massing import *

SPEC = json.loads((Path(__file__).resolve().parent / "commons42.json").read_text("utf-8-sig"))
MAIN_GROUP = "40 普通楼与组团"


def _box(book, group, ident, part, mat, x0, y0, x1, y1, z0, z1):
    if x1 <= x0 or y1 <= y0 or z1 <= z0:
        return
    verts = [(x, y, z) for z in (z0, z1) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    faces = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    book.emit(group, ident, part, mat, np.asarray(verts, float), np.asarray(faces, int))


def _column(book, group, ident, part, x, y, radius, z0, z1, mat="silver", n=10):
    tube(book, group, ident, part, mat, x, y, radius, z0, z1, n)


def _slat(book, group, ident, part, mat, x, y, z0, z1, width=0.105, depth=0.15):
    book.seg(group, ident, part, mat, (x, y, z0), (x, y, z1), depth, width)


def _slat_row(book, group, ident, part, fixed, varying, bands, z0, z1, spacing=0.42, y_axis=True, mat="warm"):
    lo, hi = varying
    for a, b in bands:
        start = lo + a * (hi - lo)
        end = lo + b * (hi - lo)
        count = max(2, int(round((end - start) / spacing)) + 1)
        for u in np.linspace(start, end, count):
            x, y = (fixed, float(u)) if y_axis else (float(u), fixed)
            _slat(book, group, ident, part, mat, x, y, z0, z1)


def _hip_roof(book, ident, s):
    part_roof = "四坡钛灰金属屋面 · V32量测重锚"
    cx, cy = s["eave_center"]
    ax, ay = s["eave_size"][0] / 2.0, s["eave_size"][1] / 2.0
    z_e, z_r = s["eave_z"], s["ridge_z"]
    fh, sd = s["fascia_drop"], s["soffit_drop"]
    outer = [(cx - ax, cy - ay), (cx + ax, cy - ay), (cx + ax, cy + ay), (cx - ax, cy + ay)]
    eave = np.asarray([(x, y, z_e) for x, y in outer], float)
    rc_x, rc_y = s["ridge_center"]
    rax, ray = s["ridge_size"][0] / 2.0, s["ridge_size"][1] / 2.0
    inner = [(rc_x - rax, rc_y - ray), (rc_x + rax, rc_y - ray), (rc_x + rax, rc_y + ray), (rc_x - rax, rc_y + ray)]
    ridge = np.asarray([(x, y, z_r) for x, y in inner], float)
    footprint = box(cx - ax, cy - ay, cx + ax, cy + ay)
    book.plate(MAIN_GROUP, ident, "深出檐橙棕吊顶 · 厚度估计", "warm", footprint, z_e - fh, z_e - fh - sd)
    book.wall(MAIN_GROUP, ident, "钛灰折边檐口", "steel", footprint.boundary, z_e - fh, z_e)
    faces = np.asarray([(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], int)
    book.emit(MAIN_GROUP, ident, part_roof, "steel", np.vstack([eave, ridge]), faces)
    ridge_plan = box(rc_x - rax, rc_y - ray, rc_x + rax, rc_y + ray)
    book.plate(MAIN_GROUP, ident, "脊环平台及收边", "steel", ridge_plan, z_r, z_r - 0.18)
    for i in range(4):
        k = (i + 1) % 4
        length = math.dist(outer[i], outer[k])
        n = max(3, int(round(length / s.get("seam_pitch", 1.45))))
        for j in range(1, n):
            t = j / n
            a = eave[i] * (1.0 - t) + eave[k] * t + [0.0, 0.0, 0.035]
            b = ridge[i] * (1.0 - t) + ridge[k] * t + [0.0, 0.0, 0.035]
            book.seg(MAIN_GROUP, ident, "立缝 · 起拱间距估计", "silver", a, b, 0.050, 0.035)
        book.seg(MAIN_GROUP, ident, "斜脊折边", "silver", eave[i] + [0, 0, 0.04], ridge[i] + [0, 0, 0.04], 0.115, 0.075)
        book.seg(MAIN_GROUP, ident, "外檐滴水收口", "silver", eave[i] + [0, 0, 0.015], eave[k] + [0, 0, 0.015], 0.10, 0.055)
    x0, y0, x1, y1 = s["equipment_zone"]
    t, ph = 0.22, s["parapet_height"]
    for bx0, by0, bx1, by1 in ((x0, y0, x1, y0 + t), (x0, y1 - t, x1, y1), (x0, y0, x0 + t, y1), (x1 - t, y0, x1, y1)):
        _box(book, MAIN_GROUP, ident, "设备院女儿墙 · 位置随脊环估计", "silver", bx0, by0, bx1, by1, z_r, z_r + ph)
    for j, (ux0, uy0, ux1, uy1, height) in enumerate(s["rooftop_units"]):
        _box(book, MAIN_GROUP, ident, "屋顶机组聚合体 · 型号数量未辨", "silver" if j % 3 else "concrete", ux0, uy0, ux1, uy1, z_r + 0.015, z_r + height)
    return (cx - ax, cy - ay, cx + ax, cy + ay)


def _foodhall(book, ident, g, s):
    bounds = _hip_roof(book, ident, s)
    x, y, X, Y = g.bounds
    eave_z = s["eave_z"]
    soffit = eave_z - s["fascia_drop"] - 0.12
    import dining42
    notch=dining42.corner(g,ident)
    lower = g.buffer(-1.80, join_style="mitre").difference(notch)
    if not lower.is_empty:
        book.plate(MAIN_GROUP, ident, "首层退入玻璃厅 · 深檐下", "glazing", lower, 4.94, 0.03)
    upper = g.buffer(-0.42, join_style="mitre").difference(notch)
    if not upper.is_empty:
        book.plate(MAIN_GROUP, ident, "二层连续反射玻璃 · 明框另列", "glazing", upper, soffit, 5.08)
    belt = g.buffer(-0.18, join_style="mitre").difference(notch)
    if not belt.is_empty:
        book.plate(MAIN_GROUP, ident, "浅灰石质腰线与楼板带", "limestone", belt, 5.36, 4.88)
    pitch = s["column_pitch"]
    for yy in (y + 0.92, Y - 0.92):
        xs = list(np.arange(x + 1.00, X - 0.99, pitch))
        if xs and X - xs[-1] > pitch * 0.48:
            xs.append(X - 1.00)
        for xx in xs:
            if notch.buffer(.24).contains(Point(xx,yy)) or (ident=="C17" and yy>Y-1.1):continue
            _column(book, MAIN_GROUP, ident, "银灰圆柱列 · 间距估计", xx, yy, 0.19, 0.10, soffit, n=10)
            _column(book, MAIN_GROUP, ident, "圆柱暗色柱脚", xx, yy, 0.31, 0.025, 0.115, "stone", n=10)
    bands = s["screen_bands"]
    z0, z1 = 0.18, 4.86
    part = "橙棕竖格栅屏 · 分带位置候选"
    _slat_row(book, MAIN_GROUP, ident, part, y + 0.11, (x, X), bands, z0, z1, s["slat_pitch"], False)
    if ident!="C17":_slat_row(book, MAIN_GROUP, ident, part, Y - 0.11, (x, X), bands, z0, z1, s["slat_pitch"], False)
    _slat_row(book, MAIN_GROUP, ident, part, x + 0.11, (y, Y), bands, z0, z1, s["slat_pitch"], True)
    if ident!="C18":_slat_row(book, MAIN_GROUP, ident, part, X - 0.11, (y, Y), bands, z0, z1, s["slat_pitch"], True)
    dining42.detail(book,ident,g,s)
    return bounds


def _c16_candidate(book, ident, g, Z, s):
    roof = Z[s["roof_id"]]
    ztop = s["recorded_height"]
    soffit = s["soffit_bottom"]
    support = clean(roof.buffer(-s["column_inset"], join_style="round").intersection(g.buffer(-0.25, join_style="round")))
    upper = clean(roof.buffer(-s["glass_inset"], join_style="round").intersection(g.buffer(-0.65, join_style="round")))
    if not upper.is_empty:
        book.plate(MAIN_GROUP, ident, "候选玻璃厅 · 19f双段窗关系未定", "glazing", upper, soffit, 0.055)
    band = roof.buffer(-s["band_inset"], join_style="round")
    if not band.is_empty:
        book.plate(MAIN_GROUP, ident, "候选浅灰腰檐带", "limestone", band, soffit + 0.06, soffit - 0.32)
    book.plate(MAIN_GROUP, ident, "候选暖橙深挑檐底 · 材质非实测", "warm", roof, soffit, soffit - 0.18)
    book.plate(MAIN_GROUP, ident, "候选低屋面 · 轮廓取BL-C16-R", "top", roof, ztop, soffit)
    boundary = support.exterior
    count = max(6, int(round(boundary.length / s["column_pitch"])))
    for j in range(count):
        q = boundary.interpolate(((j + 0.36) % count) * boundary.length / count)
        _column(book, MAIN_GROUP, ident, "候选外围银圆柱 · 方位节奏推断", q.x, q.y, 0.26, 0.075, soffit + 0.02, n=12)
    bx0, by0, bx1, by1 = upper.bounds
    yy0, yy1 = by0 + s["slat_y_margin"], by1 - s["slat_y_margin"]
    yy0, yy1 = max(yy0, -581.6), min(yy1, -554.0)
    if yy1 > yy0:
        for xx in (bx0 - s["slat_offset"], bx1 + s["slat_offset"]):
            count = max(2, int(round((yy1 - yy0) / s["slat_pitch"])) + 1)
            for yy in np.linspace(yy0, yy1, count):
                _slat(book, MAIN_GROUP, ident, "候选橙棕竖格栅 · 仅长边示意外观", "warm", xx, float(yy), 0.18, soffit - 0.10, 0.105, 0.15)
    return roof.bounds


def _c19_candidate(book, ident, g, Z, s):
    roof = Z[s["roof_id"]]
    rx0, ry0, rx1, ry1 = roof.bounds
    cx, cy = (rx0 + rx1) / 2.0, (ry0 + ry1) / 2.0
    z_e, z_r = s["eave_z"], s["ridge_z"]
    fh, sd = s["fascia_drop"], s["soffit_drop"]
    footprint = box(rx0, ry0, rx1, ry1)
    book.plate(MAIN_GROUP, ident, "候选低坡亭吊顶 · 暖色底", "warm", footprint, z_e - fh, z_e - fh - sd)
    book.wall(MAIN_GROUP, ident, "候选折边薄檐口", "steel", footprint.boundary, z_e - fh, z_e)
    eave = np.asarray([(rx0, ry0, z_e), (rx1, ry0, z_e), (rx1, ry1, z_e), (rx0, ry1, z_e)], float)
    half = s["ridge_half_length"]
    ry = cy + s["ridge_y_offset"]
    r0, r1 = (cx - half, ry, z_r), (cx + half, ry, z_r)
    slopes = np.asarray([(rx0, ry0, z_e), (rx1, ry0, z_e), r1, r0, (rx1, ry1, z_e), (rx0, ry1, z_e), r0, r1], float)
    book.emit(MAIN_GROUP, ident, "候选低缓金属坡面 · 23f/23r轮廓估计", "steel", slopes, np.asarray([(0, 1, 2, 3), (4, 5, 6, 7)], int))
    hips = np.asarray([(rx0, ry1, z_e), (rx0, ry0, z_e), r0, (rx1, ry0, z_e), (rx1, ry1, z_e), r1], float)
    book.emit(MAIN_GROUP, ident, "候选两山折面 · 角度未测", "steel", hips, np.asarray([(0, 1, 2), (3, 4, 5)], int))
    book.seg(MAIN_GROUP, ident, "候选屋脊压条", "silver", r0, r1, 0.22, 0.075)
    ra, rb = np.asarray(r0, float), np.asarray(r1, float)
    for t in np.linspace(0.045, 0.955, s["roof_ribs"]):
        a = np.asarray((rx0 + (rx1 - rx0) * t, ry0, z_e), float)
        b = ra + (rb - ra) * t
        book.seg(MAIN_GROUP, ident, "候选屋面立缝", "silver", a + [0, 0, 0.025], b + [0, 0, 0.025], 0.050, 0.035)
    for i in (0, 1):
        book.seg(MAIN_GROUP, ident, "候选斜脊收边", "silver", eave[i] + ([0, 0, .03] if i == 0 else [0, 0, .03]), r0 if i == 0 else r1, 0.105, 0.065)
    for i in (2, 3):
        book.seg(MAIN_GROUP, ident, "候选斜脊收边", "silver", eave[i] + [0, 0, .03], r1 if i == 2 else r0, 0.105, 0.065)
    x, y, X, Y = g.bounds
    inset = s["glass_inset"]
    enclosed = g.buffer(-inset, join_style="mitre")
    glass_top = z_e - fh - 0.005
    if not enclosed.is_empty:
        book.plate(MAIN_GROUP, ident, "候选落地玻璃亭身 · 朝向未绑定", "glazing", enclosed, glass_top, 0.08)
    ix0, iy0, ix1, iy1 = x + inset + 0.05, y + inset + 0.05, X - inset - 0.05, Y - inset - 0.05
    count = max(4, int(round((ix1 - ix0) / s["column_pitch"])))
    xs = np.linspace(ix0, ix1, count + 1)
    for yy in (iy0, iy1):
        for xx in xs:
            _column(book, MAIN_GROUP, ident, "候选银灰圆柱列 · 檐下", float(xx), float(yy), 0.21, 0.065, z_e - fh - 0.01, n=10)
            _column(book, MAIN_GROUP, ident, "候选暗柱础", float(xx), float(yy), 0.33, 0.025, 0.105, "steel", n=10)
    sx0, sx1 = ix0 + 0.15, ix1 - 0.15
    z0, z1 = 0.16, glass_top - 0.04
    for yy in (iy0 - 0.30, iy1 + 0.30):
        _slat_row(book, MAIN_GROUP, ident, "候选橙棕竖格栅屏 · 23f分带原型，实际方位未定", float(yy), (float(sx0), float(sx1)), s["screen_bands"], z0, z1, s["slat_pitch"], False)
    return roof.bounds


def _quad(book, ident, part, mat, pts):
    book.emit(MAIN_GROUP, ident, part, mat, np.asarray(pts, float), np.asarray([(0, 1, 2, 3)], int))


def _ngon(book, ident, part, mat, pts):
    v = np.asarray(pts, float)
    f = np.asarray([(0, i, i + 1) for i in range(1, len(v) - 1)], int)
    book.emit(MAIN_GROUP, ident, part, mat, v, f)


def _prism(book, ident, part, mat, pts, offset):
    pts = np.asarray(pts, float)
    offset = np.asarray(offset, float)
    if np.dot(np.cross(pts[1] - pts[0], pts[2] - pts[0]), offset) < 0:
        pts = pts[::-1]
    n = len(pts)
    v = np.vstack([pts, pts + offset])
    f = [tuple(reversed(range(n))), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)]
    book.emit(MAIN_GROUP, ident, part, mat, v, np.asarray(f, int))


def _lerp(a, b, t):
    return np.asarray(a, float) * (1.0 - t) + np.asarray(b, float) * t


def _folded_gate(book, ident, s):
    axis, yf, yb = s["axis_x"], s["front_y"], s["back_y"]
    z0 = s["base_z"]
    rings = []
    for r in s["ring_profile"]:
        y, w, h = yf + r["y_from_front"], r["half_width"], r["top_z"]
        rings.append(np.asarray([(axis - w, y, z0), (axis + w, y, z0), (axis + w, y, h), (axis - w, y, h)], float))
    assert len(rings) == 5
    # V25 south25.py: right wall, roof soffits and left wall form one open-ended folded shell.
    transitions = [
        ("前缘斜切石套 · V25五环剖面重定", "limestone"),
        ("洞口折面灰缝基层 · 石分板下", "taupe"),
        ("后口进深内衬 · 33×8.6洞口族", "limestone"),
        ("后缘外折边", "limestone"),
        ("外背折面与屋面", "limestone"),
    ]
    for i, j in ((1, 2), (2, 3), (3, 0)):
        for k, (part, mat) in enumerate(transitions):
            a, b = rings[k], rings[(k + 1) % 5]
            _quad(book, ident, part, mat, [a[i], a[j], b[j], b[i]])
    for side in (0, 1):
        pts = [r[side] for r in rings]
        _ngon(book, ident, "门墩落地石脚 · 保留中央透空", "limestone", pts if side else pts[::-1])

    grid = s["panel_grid"]
    for i in (1, 2, 3):
        top = i == 2
        a, b = rings[1][i], rings[1][(i + 1) % 4]
        d, c = rings[2][i], rings[2][(i + 1) % 4]
        nu, nv = grid["top_runs"] if top else grid["side_runs"]
        du = grid["joint_half_gap_m"] / np.linalg.norm(b - a)
        dv = grid["joint_half_gap_m"] / np.linalg.norm(d - a)
        off = np.asarray((0.0, -0.012, -0.017) if top else (-0.016 if i == 1 else 0.016, -0.014, 0.0), float)
        part = "斜檐石板分板 · 顶面22×5/V25模数" if top else "折面石板分板 · 侧帮6×5/V25模数"

        def pt(u, v):
            return _lerp(_lerp(a, b, u), _lerp(d, c, u), v)

        for iu in range(nu):
            for iv in range(nv):
                u0, u1 = iu / nu + du, (iu + 1) / nu - du
                v0, v1 = iv / nv + dv, (iv + 1) / nv - dv
                _prism(book, ident, part, "limestone", [pt(u0, v0), pt(u1, v0), pt(u1, v1), pt(u0, v1)], off)
        if top:
            for k in range(1, 5):
                a0, b0 = _lerp(rings[1][2], rings[2][2], k / 5.0), _lerp(rings[1][3], rings[2][3], k / 5.0)
                half = abs(b0[0] - a0[0]) / 2.0 - 0.035
                _box(book, MAIN_GROUP, ident, "檐腹石板横向分缝", "taupe", axis - half, a0[1] - 0.0335, axis + half, a0[1] - 0.0125, a0[2] - 0.0385, a0[2] - 0.0175)
        else:
            for k in range(1, 5):
                a0, b0 = _lerp(rings[1][i], rings[2][i], k / 5.0), _lerp(rings[1][(i + 1) % 4], rings[2][(i + 1) % 4], k / 5.0)
                xc, yc = a0[0] + off[0], a0[1] + off[1]
                _box(book, MAIN_GROUP, ident, "侧帮石板竖向分缝", "taupe", xc - 0.0065, yc - 0.0065, xc + 0.0065, yc + 0.0065, 0.08, max(a0[2], b0[2]) - 0.104)

    mid_y = (yf + yb) / 2.0
    zc = s["top_cap"]
    _box(book, MAIN_GROUP, ident, "顶盖石板 · 44.04×7.56覆盖", "limestone", axis - zc["width"] / 2.0, mid_y - zc["depth"] / 2.0, axis + zc["width"] / 2.0, mid_y + zc["depth"] / 2.0, zc["base_z"], zc["base_z"] + zc["height"])
    dr = s["front_drip"]
    _box(book, MAIN_GROUP, ident, "前檐铝滴水收口", "silver", axis - dr["width"] / 2.0, mid_y + dr["y_offset"] - dr["depth"] / 2.0, axis + dr["width"] / 2.0, mid_y + dr["y_offset"] + dr["depth"] / 2.0, dr["base_z"], dr["base_z"] + dr["height"])
    ribs = s["standing_seams"]
    for x in np.linspace(axis - ribs["half_span"], axis + ribs["half_span"], ribs["count"]):
        _box(book, MAIN_GROUP, ident, "屋面直立缝 · 157道/V25生成记录", ribs["material"], float(x) - ribs["width"] / 2.0, mid_y - ribs["depth"] / 2.0, float(x) + ribs["width"] / 2.0, mid_y + ribs["depth"] / 2.0, ribs["base_z"], ribs["base_z"] + ribs["height"])
    tw = s["title_wall"]
    tcx, tcy0, tcy1 = tw["center_x"], tw["front_y"], tw["back_y"]
    thw, tz0, tz1 = tw["half_width"], tw["base_z"], tw["top_z"]
    book.plate(MAIN_GROUP, ident, "题名石实体 · 只留石面，不放字", "stone", box(tcx - thw, tcy0, tcx + thw, tcy1), tz1, tz0)


def build(book, id, p, g, Z):
    if id not in SPEC["objects"]:
        return False
    s = SPEC["objects"][id]["parameters"]
    if id in ("C17", "C18"):
        _foodhall(book, id, g, s)
    elif id == "C16":
        _c16_candidate(book, id, g, Z, s)
    elif id == "C19":
        _c19_candidate(book, id, g, Z, s)
    elif id == "S-GATE":
        _folded_gate(book, id, s)
    return True
