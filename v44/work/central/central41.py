from massing import *

import json
from pathlib import Path

__all__ = ["build"]

_HERE = Path(__file__).resolve().parent
SPEC = json.loads((_HERE / "central41_spec.json").read_text("utf-8-sig"))


def _polys(g):
    return list(getparts(clean(g), "Polygon")) if g is not None else []


def _add_plate(book, group, ident, part, mat, g, z, base=None, step=None):
    if g is None or g.is_empty:
        return
    for q in _polys(g):
        if q.area > 1e-4:
            book.plate(group, ident, part, mat, q, z, base=base, step=step)


def _polar(center, radius, angle_deg):
    a = math.radians(angle_deg)
    return np.array([center[0] + radius * math.cos(a), center[1] - radius * math.sin(a)])


def _arc_line(center, radius, a0, a1, step=0.6):
    n = max(2, int(math.ceil(abs(a1 - a0) / step)) + 1)
    pts = [_polar(center, radius, a) for a in np.linspace(a0, a1, n)]
    return LineString(pts)


def _ring_plan(center, r0, r1, n=96):
    t = np.linspace(0, math.tau, n, endpoint=False)
    outer = np.c_[center[0] + r1 * np.cos(t), center[1] + r1 * np.sin(t)]
    inner = np.c_[center[0] + r0 * np.cos(t), center[1] + r0 * np.sin(t)]
    return Polygon(np.vstack([outer, inner[::-1]]))


def _emit_surface(book, group, ident, part, mat, g, zfun, reverse=False):
    if g is None or g.is_empty:
        return
    u, f = tri(g)
    if not len(f):
        return
    z = zfun(u) if callable(zfun) else np.full(len(u), zfun)
    v = np.c_[u, z]
    book.emit(group, ident, part, mat, v, f[:, ::-1] if reverse else f)


def _lathe_surface(book, group, ident, part, mat, cx, cy, profile, n=96, flip=False):
    rings = []
    a = np.linspace(0, math.tau, n, endpoint=False)
    ca, sa = np.cos(a), np.sin(a)
    for r, z in profile:
        rings.append(np.c_[cx + r * ca, cy + r * sa, np.full(n, z)])
    v = np.vstack(rings)
    j = np.arange(n)
    k = (j + 1) % n
    f = []
    for level in range(len(profile) - 1):
        a0 = level * n
        a1 = a0 + n
        q = np.c_[a0 + j, a0 + k, a1 + k, a1 + j]
        f.append(q[:, ::-1] if flip else q)
    book.emit(group, ident, part, mat, v, np.vstack(f))


def _lathe_cap(book, group, ident, part, mat, cx, cy, radius, z, n=96, up=True):
    a = np.linspace(0, math.tau, n, endpoint=False)
    ring = np.c_[cx + radius * np.cos(a), cy + radius * np.sin(a), np.full(n, z)]
    v = np.vstack([ring, [[cx, cy, z]]])
    j = np.arange(n)
    k = (j + 1) % n
    f = np.c_[np.full(n, n), j, k]
    book.emit(group, ident, part, mat, v, f if up else f[:, ::-1])


def _cylinder(book, group, ident, part, mat, cx, cy, radius, z0, z1, n=16):
    _lathe_surface(book, group, ident, part, mat, cx, cy, [(radius, z0), (radius, z1)], n)
    _lathe_cap(book, group, ident, part, mat, cx, cy, radius, z1, n, True)
    if z0 > 0.001:
        _lathe_cap(book, group, ident, part, mat, cx, cy, radius, z0, n, False)


def _oriented_post(book, group, ident, part, mat, x, y, z0, z1, width, depth, tangent=(1.0, 0.0)):
    tx, ty = tangent
    ln = math.hypot(tx, ty)
    if ln < 1e-9:
        tx, ty, ln = 1.0, 0.0, 1.0
    tx, ty = tx / ln, ty / ln
    nx, ny = ty, -tx
    hw, hd = width * 0.5, depth * 0.5
    offs = [
        (hw * tx + hd * nx, hw * ty + hd * ny),
        (-hw * tx + hd * nx, -hw * ty + hd * ny),
        (-hw * tx - hd * nx, -hw * ty - hd * ny),
        (hw * tx - hd * nx, hw * ty - hd * ny),
    ]
    base = np.array([[x + ox, y + oy, z0] for ox, oy in offs])
    top = base.copy()
    top[:, 2] = z1
    book.taper(group, ident, part, mat, [base, top])


def _radial_taper_post(book, group, ident, part, mat, center, radius, angle_deg, profile):
    p = _polar(center, radius, angle_deg)
    a = math.radians(angle_deg)
    ur = np.array([math.cos(a), -math.sin(a)])
    ut = np.array([-math.sin(a), -math.cos(a)])
    rings = []
    for z, hr, ht in profile:
        ring = []
        for sr, st in [(1, 1), (-1, 1), (-1, -1), (1, -1)]:
            xy = p + sr * hr * ur + st * ht * ut
            ring.append([xy[0], xy[1], z])
        rings.append(np.array(ring))
    book.taper(group, ident, part, mat, rings)


def _ribbon_wall(book, group, ident, part, mat, pts_low, pts_high):
    lo = np.asarray(pts_low, float)
    hi = np.asarray(pts_high, float)
    if len(lo) != len(hi) or len(lo) < 2:
        return
    v = np.vstack([lo, hi])
    n = len(lo)
    j = np.arange(n - 1)
    f = np.c_[j, j + 1, n + j + 1, n + j]
    book.emit(group, ident, part, mat, v, f)


def _auditorium(book, ident, p):
    cfg = SPEC["E0"]
    group = "31 会堂与柱廊"
    cx, cy = p["center"]
    r_col = p["outer_column_radius_est"]
    r_glass = p["glass_radius_est"]
    h = p["eaves_m"]
    top = p["diagnostic_height_m"]
    n = cfg["segments"]
    dseg = cfg["drum_segments"]

    # Two shallow circular steps establish the rotunda base without inventing an open entrance.
    book.plate(
        group, ident, "外圈浅石阶", "stone",
        _ring_plan((cx, cy), cfg["plinth_outer_m"], cfg["apron_outer_m"], n),
        0.07, base=0.0,
    )
    book.plate(
        group, ident, "柱廊环形基座", "stone",
        _ring_plan((cx, cy), cfg["plinth_inner_m"], cfg["plinth_outer_m"], n),
        0.14, base=0.0,
    )

    # Recessed glazed drum: blue-grey lower curtain and warm upper band, matching 11f/12r.
    upper_z = cfg["upper_glass_start_m"]
    glass_top = h - 0.30
    _lathe_surface(
        book, group, ident, "内收玻璃鼓墙 · 下部", "glazing",
        cx, cy, [(r_glass, 0.16), (r_glass, upper_z)], n,
    )
    _lathe_surface(
        book, group, ident, "内收玻璃鼓墙 · 暖色上带", "warm",
        cx, cy, [(r_glass, upper_z), (r_glass, glass_top)], n,
    )
    _lathe_surface(
        book, group, ident, "鼓墙顶亮边", "limestone",
        cx, cy, [(r_glass - 0.02, glass_top), (r_glass + 0.08, glass_top),
                 (r_glass + 0.08, glass_top + 0.18), (r_glass - 0.02, glass_top + 0.18)],
        n,
    )
    _add_plate(
        book, group, ident, "鼓墙下槛", "silver",
        _ring_plan((cx, cy), r_glass - 0.06, r_glass + 0.10, n),
        0.28, base=0.14,
    )

    mullions = int(round(360.0 / cfg["mullion_step_deg"]))
    for j in range(mullions):
        a = j * 360.0 / mullions + cfg["mullion_step_deg"] * 0.5
        pt = _polar((cx, cy), r_glass + 0.05, a)
        ar = math.radians(a)
        _oriented_post(
            book, group, ident, "玻璃鼓墙细竖框", "silver",
            pt[0], pt[1], 0.28, glass_top, 0.10, 0.18,
            tangent=(-math.sin(ar), -math.cos(ar)),
        )
    for zz, nm in [(upper_z, "中部横框"), (glass_top - 0.06, "顶部横框")]:
        book.wall(
            group, ident, nm, "silver",
            _arc_line((cx, cy), r_glass + 0.025, 0.0, 360.0, 3.0),
            zz - 0.065, zz + 0.065,
        )

    # Sixty flared outer piers from the design rhythm and 11f/06f.
    count = cfg["columns"]
    for j in range(count):
        a = j * 360.0 / count
        _radial_taper_post(
            book, group, ident, "外围白柱廊 · 60周期", "limestone",
            (cx, cy), r_col, a,
            [
                (0.14, 0.63, 0.66),
                (0.44, 0.63, 0.66),
                (0.72, 0.47, 0.50),
                (h - 1.70, 0.38, 0.47),
                (h - 0.92, 0.45, 0.55),
                (h - 0.32, 0.62, 0.66),
            ],
        )

    # Warm slatted soffit under a thin pale roof disk.
    soffit = [(r, z) for r, z in cfg["soffit_profile_inner_to_outer_m"]]
    _lathe_surface(book, group, ident, "檐底暖木吊顶", "warm", cx, cy, soffit, n)
    roof = [(r, z) for r, z in cfg["fascia_roof_profile_outer_to_inner_m"]]
    _lathe_surface(book, group, ident, "浅盘屋面与檐口", "limestone", cx, cy, roof, n)
    for j in range(0, n, 2):
        a = math.radians(j * 360.0 / n)
        p0 = np.array([cx + (r_glass + 0.35) * math.cos(a), cy + (r_glass + 0.35) * math.sin(a)])
        p1 = np.array([cx + (cfg["plinth_outer_m"] - 0.25) * math.cos(a), cy + (cfg["plinth_outer_m"] - 0.25) * math.sin(a)])
        z0 = np.interp(r_glass + 0.35, [r for r, _ in soffit], [z for _, z in soffit]) - 0.08
        z1 = np.interp(cfg["plinth_outer_m"] - 0.25, [r for r, _ in soffit], [z for _, z in soffit]) - 0.08
        book.seg(group, ident, "檐底放射木肋", "clay", (*p0, z0), (*p1, z1), 0.085, 0.16)
    # Subtle raised radial seams on the pale upper roof.
    for j in range(count):
        a = j * 360.0 / count + 0.5 * 360.0 / count
        ar = math.radians(a)
        p0 = np.array([cx + 23.0 * math.cos(ar), cy + 23.0 * math.sin(ar)])
        p1 = np.array([cx + 43.25 * math.cos(ar), cy + 43.25 * math.sin(ar)])
        z0 = 12.25
        z1 = 11.52
        book.seg(group, ident, "屋面放射分缝肋", "limestone", (*p0, z0), (*p1, z1), 0.13, 0.12)

    _lathe_cap(book,group,ident,"浅盘连续中心盖面","limestone",cx,cy,roof[-1][0],roof[-1][1],n,True)
    # Eccentric high drum, cornice and shallow crown.
    dx, dy = p["drum_center_est"]
    rd = p["drum_r_est"]
    base_z = cfg["drum_base_z_m"]
    _lathe_surface(
        book, group, ident, "偏心高鼓筒外壁", "limestone",
        dx, dy, [(rd + 0.62, 11.58), (rd + 0.62, 12.42), (rd, 12.42), (rd, cfg["drum_wall_top_z_m"])],
        dseg,
    )
    for j in range(36):
        a = j * 10.0 + 5.0
        pt = _polar((dx, dy), rd + 0.015, a)
        ar = math.radians(a)
        _oriented_post(
            book, group, ident, "鼓筒竖向暗缝", "silver",
            pt[0], pt[1], 12.48, cfg["drum_wall_top_z_m"] - 0.08, 0.055, 0.10,
            tangent=(-math.sin(ar), -math.cos(ar)),
        )
    crown = [
        (rd, cfg["drum_wall_top_z_m"]),
        (cfg["drum_cornice_r_m"] - 0.08, cfg["drum_wall_top_z_m"] + 0.02),
        (cfg["drum_cornice_r_m"], cfg["drum_wall_top_z_m"] + 0.28),
        (cfg["drum_cornice_r_m"] - 0.12, cfg["drum_wall_top_z_m"] + 0.55),
        (rd - 1.22, cfg["drum_wall_top_z_m"] + 0.72),
        (rd - 1.24, top - 0.48),
        (rd - 1.58, top - 0.29),
        (rd - 4.9, top - 0.10),
        (rd - 10.8, top),
    ]
    _lathe_surface(book, group, ident, "鼓筒挑檐与浅冠", "limestone", dx, dy, crown, dseg)
    _lathe_cap(book, group, ident, "鼓筒顶面", "limestone", dx, dy, rd - 10.8, top, dseg, True)
    return True


def _arcade(book, ident, p):
    cfg = SPEC["E10"]
    layer = "32 学术环 · 分层"
    c = np.array(p["center"], float)
    zprof = p["section"]["z_profile_m"]
    levels = p["level_geometry"]
    inset = cfg["glass_inset_m"]
    slab = cfg["slab_depth_m"]
    sill = cfg["sill_height_m"]

    for j, t in enumerate(levels):
        lo = float(t["z"])
        hi = float(zprof[j + 1])
        ri, ro = map(float, t["radii_m"])
        st, en = map(float, t["angle_deg"])
        key = t["id"]
        shell = shape(t["geometry"])
        body = clean(shell.buffer(-inset, join_style="mitre"))
        z_inner_bottom = lo + (0.24 if j == 0 else 0.60)
        z_inner_top = hi - slab + 0.01

        if j == 0:
            _add_plate(book, layer, key, "首层暗色基座", "stone", shell.buffer(-0.05, join_style="mitre"), 0.23, base=0.0)
            _add_plate(book, layer, key, "首层内退玻璃幕墙", "glazing", body, z_inner_top, 0.22)
        elif j < 4:
            _add_plate(book, layer, key, "窗下白色折板带", "limestone", body, lo + sill, lo + 0.10)
            _add_plate(book, layer, key, "退台层蓝灰玻璃", "glazing", body, z_inner_top, lo + sill - 0.02)
        else:
            _add_plate(book, layer, key, "顶层内退玻璃", "glazing", body, hi - 0.28, lo + 0.18)
            _add_plate(book, layer, key, "顶层下槛", "limestone", body, lo + 0.56, lo + 0.10)

        if j < 4:
            _add_plate(book, layer, key, "白色悬挑楼板带", "limestone", shell, hi, hi - slab)

        # Closely spaced curtain-wall fins on the courtyard face and outer rim.
        angles_in = np.arange(st + 0.9, en - 0.55, cfg["inner_rib_step_deg"])
        for a in angles_in:
            pt = _polar(c, ri + 0.10, a)
            ar = math.radians(a)
            _oriented_post(
                book, layer, key, "内弧竖向密肋", "silver",
                pt[0], pt[1], z_inner_bottom + 0.02, z_inner_top - 0.02,
                0.12, 0.27, tangent=(-math.sin(ar), -math.cos(ar)),
            )
        angles_out = np.arange(st + 1.1, en - 0.7, cfg["outer_rib_step_deg"])
        for a in angles_out:
            pt = _polar(c, ro - 0.11, a)
            ar = math.radians(a)
            _oriented_post(
                book, layer, key, "外弧竖向格肋", "silver",
                pt[0], pt[1], z_inner_bottom + 0.02, z_inner_top - 0.02,
                0.14, 0.22, tangent=(-math.sin(ar), -math.cos(ar)),
            )

        # Horizontal transom on the glazed courtyard face.
        zm = z_inner_bottom + (z_inner_top - z_inner_bottom) * 0.58
        book.wall(
            layer, key, "内弧水平窗枋", "metal",
            _arc_line(c, ri + 0.015, st + 0.35, en - 0.35, 1.0),
            zm - 0.055, zm + 0.055,
        )
        book.wall(
            layer, key, "外弧水平窗枋", "metal",
            _arc_line(c, ro - 0.025, st + 0.35, en - 0.35, 1.0),
            zm - 0.055, zm + 0.055,
        )

        # Solid white end fins close the curved segments without pretending to connect them.
        for a in (st, en):
            p0 = _polar(c, ri + 1.75, a)
            p1 = _polar(c, ro - 0.16, a)
            z0 = lo + (0.42 if j == 0 else 0.54)
            z1 = hi - 0.52
            book.seg(
                layer, key, "弧段端部白框", "limestone",
                (p0[0], p0[1], (z0 + z1) * 0.5),
                (p1[0], p1[1], (z0 + z1) * 0.5),
                0.48, z1 - z0,
            )

        # Sloping inward wedge eaves above the stepped terraces.
        if 1 <= j < 4:
            vt = float(t["visor_radius_m"])
            visor = radial(c, vt, ri + 0.02, st, en, step=0.65)
            rise = cfg["visor_rise_m"]
            thick = cfg["visor_thickness_m"]

            def ztop(v):
                rr = np.linalg.norm(v - c, axis=1)
                s = np.clip((rr - vt) / max(ri + 0.02 - vt, 1e-6), 0.0, 1.0)
                return lo + 0.07 + s * rise

            _emit_surface(book, layer, key, "斜收悬挑折板 · 上面", "limestone", visor, ztop, False)
            _emit_surface(book, layer, key, "斜收悬挑折板 · 底面", "concrete", visor, lambda v: ztop(v) - thick, True)
            book.wall(layer, key, "斜收折板封边", "limestone", visor.boundary, lambda v: ztop(v) - thick, ztop)

        # Ground-level pale cylindrical colonnade under the first terrace.
        if j == 0:
            count = cfg["column_count"]
            for a in np.linspace(st + 1.0, en - 1.0, count):
                pt = _polar(c, ri - cfg["column_edge_offset_m"], a)
                ar = math.radians(a)
                _cylinder(book, layer, key, "底层浅灰圆柱", "silver", pt[0], pt[1], cfg["column_radius_m"], 0.08, hi - slab - 0.16, 10)
                _oriented_post(book, layer, key, "圆柱柱脚", "limestone", pt[0], pt[1], 0.0, 0.26, 0.42, 0.42, (-math.sin(ar), -math.cos(ar)))
                _oriented_post(book, layer, key, "圆柱柱帽", "limestone", pt[0], pt[1], hi - slab - 0.20, hi - slab, 0.42, 0.42, (-math.sin(ar), -math.cos(ar)))

        # Exposed terraces above each setback, including a transparent guard rail.
        if j < 4:
            nxt = shape(levels[j + 1]["geometry"])
            terrace = clean(shell.difference(nxt))
            _add_plate(book, layer, key, "外露退台铺装", "plaza", terrace, hi + 0.045, hi - 0.015)
            edge = terrace.boundary.difference(nxt.buffer(0.14))
            for line in getparts(edge, "LineString"):
                if line.length < 1.05:
                    continue
                book.wall(layer, key, "退台透明栏板", "skylight", line, hi + 0.045, hi + 1.10)
                book.wall(layer, key, "退台银色扶手", "silver", line, hi + 1.085, hi + 1.17)

        # Top roof: recessed sky belt within a dense white lattice/rib band.
        if j == 4:
            rs = ro - cfg["roof_outer_band_m"]
            inner_roof = radial(c, ri, rs, st, en, step=0.6)
            outer_roof = radial(c, rs, ro, st, en, step=0.6)
            roof_z = cfg["roof_mid_light_z_m"]
            _add_plate(book, layer, key, "内环灰蓝屋面", "top", inner_roof, roof_z, roof_z - 0.34)
            _add_plate(book, layer, key, "外环凹入采光带", "skylight", outer_roof, roof_z - cfg["roof_outer_base_drop_m"], roof_z - 0.42)
            _add_plate(book, layer, key, "屋盖内缘白框", "limestone", radial(c, ri - 0.06, ri + 0.28, st, en, step=0.6), roof_z + 0.25, roof_z - 0.32)
            _add_plate(book, layer, key, "屋盖外缘白框", "limestone", radial(c, ro - 0.24, ro + 0.10, st, en, step=0.6), roof_z + 0.46, roof_z - 0.34)
            purlins = [rs, rs + 2.0, rs + 4.0, rs + 6.0, ro - 0.28]
            for rr in purlins:
                _add_plate(book, layer, key, "屋面环向格栅", "limestone", radial(c, rr - 0.13, rr + 0.13, st, en, step=1.2), roof_z + 0.32, roof_z + 0.02)
            for a in np.arange(st + 0.8, en - 0.35, cfg["roof_rib_step_deg"]):
                p0 = _polar(c, rs - 0.04, a)
                p1 = _polar(c, ro + 0.03, a)
                book.seg(layer, key, "屋面密排径向格栅", "limestone", (*p0, roof_z + 0.22), (*p1, roof_z + 0.22), 0.20, cfg["roof_beam_height_m"])
            for a in np.arange(st + 1.1, en - 0.35, cfg["roof_inner_rib_step_deg"]):
                p0 = _polar(c, ri + 0.18, a)
                p1 = _polar(c, rs + 0.06, a)
                book.seg(layer, key, "内环屋面肋", "limestone", (*p0, roof_z + 0.14), (*p1, roof_z + 0.14), 0.15, 0.24)
    return True


def _stair_blocks(y0, y1, rise, risers, flights, landing):
    usable = (y1 - y0) - landing * (flights - 1)
    tread = usable / risers
    steps_per = [risers // flights + (1 if f < risers % flights else 0) for f in range(flights)]
    y = y0
    done = 0
    z = 0.0
    blocks = []
    for fi, count in enumerate(steps_per):
        for _ in range(count):
            done += 1
            z = rise * done / risers
            blocks.append((y, y + tread, z))
            y += tread
        if fi < flights - 1:
            blocks.append((y, y + landing, z))
            y += landing
    return blocks


def _stair(book, layer, ident, foot, rise, risers, flights, landing):
    x0, y0, x1, y1 = foot.bounds
    blocks = _stair_blocks(y0, y1, rise, risers, flights, landing)
    for ya, yb, zt in blocks:
        book.plate(layer, ident, "大外梯石踏步", "limestone", box(x0, ya, x1, yb), zt, base=0.0)

    samples = [(y0, 0.0)]
    for _, yb, zt in blocks:
        if samples and abs(samples[-1][0] - yb) < 1e-7:
            samples[-1] = (yb, zt)
        else:
            samples.append((yb, zt))

    for xx in (x0 + 0.20, x1 - 0.20):
        low_pts, hi_pts, rail_pts = [], [], []
        for (ya, za), (yb, zb) in zip(samples, samples[1:]):
            if yb - ya < 1e-6:
                continue
            zc = (za + zb) * 0.5
            book.seg(layer, ident, "外阶梯侧石帮", "limestone", (xx, ya, zc + 0.31), (xx, yb, zb * 0.5 + za * 0.5 + 0.31), 0.36, 0.67)
            low_pts.append((xx, ya, za + 0.60))
            hi_pts.append((xx, ya, za + 1.46))
            rail_pts.append((xx, ya, za + 1.50))
        if len(samples) > 1:
            ylast, zlast = samples[-1]
            low_pts.append((xx, ylast, zlast + 0.60))
            hi_pts.append((xx, ylast, zlast + 1.46))
            rail_pts.append((xx, ylast, zlast + 1.50))
        _ribbon_wall(book, layer, ident, "外阶梯玻璃栏板", "skylight", low_pts, hi_pts)
        for a, b in zip(rail_pts, rail_pts[1:]):
            book.seg(layer, ident, "外阶梯银色扶手", "silver", a, b, 0.105, 0.105)


def _library(book, ident, p, Z):
    cfg = SPEC["E12"]
    layer = "33 图书中心 · 分层"
    levels = p["level_geometry"]
    core = Z["BL-E12-T-F"]
    stair1 = Z["BL-E12-S1"]
    stair2 = Z["BL-E12-S2"]
    stair_union = stair1.union(stair2)
    top_body_box = poly((1758, 1635, 2061, 1890))

    def level_plan(j):
        s = clean(shape(levels[j]["geometry"]))
        if j <= 1:
            s = clean(s.difference(core.buffer(0.5)))
            s = clean(s.difference(stair_union))
            if j == 1:
                s = clean(s.intersection(top_body_box))
        if j == 0:
            s = clean(s.difference(poly((1820, 1931, 2099, 1970))))
            s = clean(s.difference(poly((2161, 1870, 2209, 1970))))
        return s

    plans = [level_plan(j) for j in range(8)]

    # Low glass podium and restricted second-level body under the planted roof deck.
    for j in (0, 1):
        s = plans[j]
        lo = float(levels[j]["z"])
        hi = float(levels[j + 1]["z"])
        lid = levels[j]["id"]
        body = clean(s.buffer(-cfg["glass_inset_m"], join_style="mitre"))
        if j == 0:
            _add_plate(book, layer, lid, "首层石基座", "stone", s.buffer(-0.04, join_style="mitre"), 0.25, base=0.0)
            _add_plate(book, layer, lid, "首层通透玻璃厅", "glazing", body, hi - 1.02, 0.22)
        else:
            _add_plate(book, layer, lid, "低区二层玻璃", "glazing", body, hi - 1.02, lo + 0.10)
        _add_plate(book, layer, lid, "低区白色顶带", "limestone", s.buffer(0.18, join_style="mitre"), hi + 0.02, hi - 1.02)
        for q in _polys(body):
            for line in [q.exterior, *q.interiors]:
                pts = np.asarray(line.coords)
                for a, b in zip(pts[:-1], pts[1:]):
                    vec = b - a
                    ln = float(np.linalg.norm(vec))
                    if ln < 2.0:
                        continue
                    pitch = cfg["ground_mullion_pitch_m"] if j == 0 else cfg["rib_pitch_m"]
                    cnt = max(1, int(round(ln / pitch)))
                    tangent = (vec[0] / ln, vec[1] / ln)
                    for k in range(cnt):
                        u = (k + 0.5) / cnt
                        qx, qy = a + vec * u
                        post_z0 = 0.26 if j == 0 else lo + 0.12
                        _oriented_post(book, layer, lid, "低区竖向窗框", "silver", qx, qy, post_z0, hi - 1.04, 0.14, 0.24, tangent)
                zm = 3.62 if j == 0 else (lo + hi) * 0.5 + 0.55
                book.wall(layer, lid, "低区水平窗枋", "metal", line, zm - 0.055, zm + 0.055)

    # Stepped main library volume, levels L3-L8.
    for j in range(2, 8):
        s = plans[j]
        lo = float(levels[j]["z"])
        hi = float(levels[j + 1]["z"]) if j < 7 else float(p["diagnostic_height_m"])
        lid = levels[j]["id"]
        body = clean(s.buffer(-cfg["glass_inset_m"], join_style="mitre"))
        glass_bottom = lo + 0.60
        glass_top = hi - 0.96
        _add_plate(book, layer, lid, "窗下浅石带", "limestone", s.buffer(-0.13, join_style="mitre"), lo + 0.62, lo)
        _add_plate(book, layer, lid, "蓝灰玻璃幕墙", "glazing", body, glass_top + 0.005, glass_bottom - 0.01)
        _add_plate(book, layer, lid, "悬挑白石楼板带", "limestone", s.buffer(cfg["slab_overhang_m"], join_style="mitre"), hi + 0.01, hi - 0.96)

        # Dense vertical fins and horizontal transoms follow the real outer perimeter.
        for q in _polys(body):
            pts = np.asarray(q.exterior.coords)
            for a, b in zip(pts[:-1], pts[1:]):
                vec = b - a
                ln = float(np.linalg.norm(vec))
                if ln < 2.4:
                    continue
                cnt = max(1, int(round(ln / cfg["rib_pitch_m"])))
                tangent = (vec[0] / ln, vec[1] / ln)
                for k in range(cnt):
                    u = (k + 0.5) / cnt
                    qx, qy = a + vec * u
                    _oriented_post(book, layer, lid, "立面密竖肋 · 2.16m节奏", "silver", qx, qy, glass_bottom + 0.02, glass_top - 0.02, 0.15, 0.34, tangent)
                zm = (glass_bottom + glass_top) * 0.5 + 0.45
                book.wall(layer, lid, "幕墙水平窗枋", "metal", LineString([a, b]), zm - 0.055, zm + 0.055)

    # Low planted deck and its parapet/railing.
    body1 = plans[1]
    deck = Z["BL-E12-deck"].difference(stair_union).difference(core).difference(body1)
    deck = clean(deck)
    _add_plate(book, layer, "BL-E12-deck", "低层屋顶露台", "concrete", deck, 5.96, 5.58)
    deck_edge = deck.boundary.difference(body1.buffer(0.18)).difference(core.buffer(0.28))
    deck_edge = deck_edge.difference(stair_union.buffer(0.28))
    for line in getparts(deck_edge, "LineString"):
        if line.length < 1.15:
            continue
        top = 5.96 + cfg["deck_rail_height_m"]
        book.wall(layer, "BL-E12-deck", "露台玻璃栏板", "skylight", line, 5.96, top)
        book.wall(layer, "BL-E12-deck", "露台扶手", "silver", line, top - 0.035, top + 0.065)

    # Planting beds P1-P7 from the roof plan, with stone curbs.
    for j in range(1, 8):
        pid = "BL-E12-P" + str(j)
        g = clean(Z[pid].intersection(deck))
        if g.is_empty:
            continue
        inner = clean(g.buffer(-0.16, join_style="mitre"))
        _add_plate(book, layer, pid, "露台花池土面", "planting", inner, 6.35, 5.98)
        book.wall(layer, pid, "露台花池石边", "limestone", g.boundary, 5.96, 6.43)

    # Exposed upper setbacks: paving, pale planter strips and glass guards.
    for j in (4, 6):
        s = plans[j]
        hi = float(levels[j + 1]["z"])
        lid = levels[j]["id"]
        nxt = plans[j + 1]
        terrace = clean(s.difference(nxt))
        if terrace.is_empty:
            continue
        _add_plate(book, layer, lid, "高层退台铺装", "plaza", terrace, hi + 0.05, hi)
        rim = clean(terrace.difference(terrace.buffer(-cfg["planter_width_m"], join_style="mitre")))
        plant = clean(rim.difference(nxt.buffer(0.95, join_style="mitre")))
        if not plant.is_empty:
            book.wall(layer, lid, "梯台种植池边", "limestone", plant.boundary, hi + 0.05, hi + 0.34)
            _add_plate(book, layer, lid, "梯台种植带", "planting", clean(plant.buffer(-0.10, join_style="mitre")), hi + 0.33, hi + 0.08)
        edge = terrace.buffer(-0.10, join_style="mitre").boundary.difference(nxt.buffer(0.20))
        for line in getparts(edge, "LineString"):
            if line.length < 1.05:
                continue
            top = hi + 0.05 + 1.08
            book.wall(layer, lid, "梯台玻璃栏板", "skylight", line, hi + 0.05, top)
            book.wall(layer, lid, "梯台银色扶手", "silver", line, top - 0.035, top + 0.065)

    # Roof of the highest volume: pale coffers around a raised central skylight, plus roof guard.
    roof_plan = clean(shape(levels[7]["geometry"]).buffer(cfg["slab_overhang_m"], join_style="mitre"))
    roof_z = float(p["diagnostic_height_m"])
    sky = Polygon(shape(levels[7]["geometry"]).interiors[0])
    sky_outer = sky.buffer(0.22, join_style="mitre")
    _add_plate(book, layer, "BL-E12-sky", "中庭天窗 | raised curb", "limestone", clean(sky_outer.difference(sky)), roof_z + 0.32, roof_z - 0.05)
    _add_plate(book, layer, "BL-E12-sky", "中庭天窗玻璃", "skylight", sky, roof_z + 0.20, roof_z + 0.08)
    # Skylight glazing bars clipped to the actual atrium hole.
    x0, y0, x1, y1 = sky.bounds
    for xx in np.arange(x0 + 2.0, x1 - 0.6, 2.05):
        seg = LineString([(xx, y0), (xx, y1)]).intersection(sky)
        for line in getparts(seg, "LineString"):
            if line.length > 0.4:
                a, b = line.coords[0], line.coords[-1]
                book.seg(layer, "BL-E12-sky", "天窗银色格条", "silver", (a[0], a[1], roof_z + 0.26), (b[0], b[1], roof_z + 0.26), 0.11, 0.13)
    for yy in np.arange(y0 + 2.0, y1 - 0.6, 2.05):
        seg = LineString([(x0, yy), (x1, yy)]).intersection(sky)
        for line in getparts(seg, "LineString"):
            if line.length > 0.4:
                a, b = line.coords[0], line.coords[-1]
                book.seg(layer, "BL-E12-sky", "天窗银色格条", "silver", (a[0], a[1], roof_z + 0.27), (b[0], b[1], roof_z + 0.27), 0.11, 0.13)
    # Pale roof coffer grid, clipped outside the skylight curb.
    rx0, ry0, rx1, ry1 = roof_plan.bounds
    for xx in np.arange(rx0 + 2.0, rx1 - 0.8, cfg["roof_grid_pitch_m"]):
        seg = LineString([(xx, ry0), (xx, ry1)]).intersection(roof_plan).difference(sky_outer)
        for line in getparts(seg, "LineString"):
            if line.length > 0.6:
                a, b = line.coords[0], line.coords[-1]
                book.seg(layer, "BL-E12-L8", "屋面浅色格构肋", "limestone", (a[0], a[1], roof_z + 0.16), (b[0], b[1], roof_z + 0.16), 0.17, 0.16)
    for yy in np.arange(ry0 + 2.0, ry1 - 0.8, cfg["roof_grid_pitch_m"]):
        seg = LineString([(rx0, yy), (rx1, yy)]).intersection(roof_plan).difference(sky_outer)
        for line in getparts(seg, "LineString"):
            if line.length > 0.6:
                a, b = line.coords[0], line.coords[-1]
                book.seg(layer, "BL-E12-L8", "屋面浅色格构肋", "limestone", (a[0], a[1], roof_z + 0.16), (b[0], b[1], roof_z + 0.16), 0.17, 0.16)
    # Roof edge glass guard follows the top volume.
    roof_edge = roof_plan.boundary
    rail_top = roof_z + cfg["top_rail_height_m"]
    book.wall(layer, "BL-E12-L8", "屋顶玻璃栏板", "skylight", roof_edge, roof_z + 0.02, rail_top)
    book.wall(layer, "BL-E12-L8", "屋顶银色扶手", "silver", roof_edge, rail_top - 0.035, rail_top + 0.065)
    for line in getparts(roof_edge, "LineString"):
        step = 2.8
        n = max(1, int(round(line.length / step)))
        for k in range(n):
            p0 = line.interpolate(k * line.length / n)
            p1 = line.interpolate(min((k + 1) * line.length / n, line.length))
            _oriented_post(book, layer, "BL-E12-L8", "屋顶栏板立杆", "silver", p0.x, p0.y, roof_z + 0.02, rail_top, 0.075, 0.075, (p1.x - p0.x, p1.y - p0.y))

    # Monumental exterior stairs; S3 remains withheld in derive.py.
    return True


def build(book, ident, p, g, Z):
    if ident == "E0":
        return _auditorium(book, ident, p)
    if ident == "E10":
        return _arcade(book, ident, p)
    if ident == "E12":
        return _library(book, ident, p, Z)
    return False