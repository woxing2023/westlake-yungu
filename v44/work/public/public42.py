from massing import *

import json
from pathlib import Path


__all__ = ["build"]

_HERE = Path(__file__).resolve().parent
SPEC = json.loads((_HERE / "public42.json").read_text("utf-8-sig"))


def _polys(geometry):
    if geometry is None or geometry.is_empty:
        return []
    return list(getparts(clean(geometry), "Polygon"))


def _oriented_quad(book, group, ident, part, material, points, wanted):
    vertices = np.asarray(points, float)
    faces = np.array([[0, 1, 2], [0, 2, 3]], int)
    normal = np.cross(vertices[1] - vertices[0], vertices[2] - vertices[0])
    if float(np.dot(normal, np.asarray(wanted, float))) < 0.0:
        faces = faces[:, ::-1].copy()
    book.emit(group, ident, part, material, vertices, faces)


def _vpost(book, group, ident, part, material, center, tangent, normal, half_u, half_n, z0, z1):
    cx, cy = center
    ux, uy = tangent
    nx, ny = normal
    ring = np.array([
        [cx - half_u * ux - half_n * nx, cy - half_u * uy - half_n * ny, z0],
        [cx + half_u * ux - half_n * nx, cy + half_u * uy - half_n * ny, z0],
        [cx + half_u * ux + half_n * nx, cy + half_u * uy + half_n * ny, z0],
        [cx - half_u * ux + half_n * nx, cy - half_u * uy + half_n * ny, z0],
    ])
    top = ring.copy()
    top[:, 2] = z1
    book.taper(group, ident, part, material, [ring, top])


def _lathe_surface(book, group, ident, part, material, cx, cy, profile, segments=64, flip=False):
    angles = np.linspace(0.0, math.tau, segments, endpoint=False)
    cosines, sines = np.cos(angles), np.sin(angles)
    rings = [np.c_[cx + radius * cosines, cy + radius * sines, np.full(segments, z)] for radius, z in profile]
    vertices = np.vstack(rings)
    j = np.arange(segments)
    k = (j + 1) % segments
    faces = []
    for level in range(len(profile) - 1):
        a0 = level * segments
        a1 = a0 + segments
        quad = np.c_[a0 + j, a0 + k, a1 + k, a1 + j]
        faces.append(quad[:, ::-1] if flip else quad)
    if faces:
        book.emit(group, ident, part, material, vertices, np.vstack(faces))


def _lathe_cap(book, group, ident, part, material, cx, cy, radius, z, segments=64, up=True):
    angles = np.linspace(0.0, math.tau, segments, endpoint=False)
    ring = np.c_[cx + radius * np.cos(angles), cy + radius * np.sin(angles), np.full(segments, z)]
    vertices = np.vstack([ring, [[cx, cy, z]]])
    j = np.arange(segments)
    k = (j + 1) % segments
    faces = np.c_[np.full(segments, segments), j, k]
    book.emit(group, ident, part, material, vertices, faces if up else faces[:, ::-1])


def _arch_band(book, group, ident, part, material, x_center, outward, cy, half_width, spring, rise,
               edge_thickness, crown_thickness, depth, samples):
    x_front = x_center + outward * depth * 0.5
    x_back = x_center - outward * depth * 0.5
    ts = np.linspace(-1.0, 1.0, samples + 1)
    ys = cy + half_width * ts
    inner = spring + rise * (1.0 - ts * ts)
    outer = inner + edge_thickness + crown_thickness * (1.0 - ts * ts)
    for i in range(samples):
        y0, y1 = ys[i], ys[i + 1]
        lo0, lo1 = inner[i], inner[i + 1]
        hi0, hi1 = outer[i], outer[i + 1]
        _oriented_quad(
            book, group, ident, part, material,
            [(x_front, y0, lo0), (x_front, y1, lo1), (x_front, y1, hi1), (x_front, y0, hi0)],
            [outward, 0.0, 0.0],
        )
        _oriented_quad(
            book, group, ident, part, material,
            [(x_back, y0, lo0), (x_back, y1, lo1), (x_back, y1, hi1), (x_back, y0, hi0)],
            [-outward, 0.0, 0.0],
        )
        _oriented_quad(
            book, group, ident, part, material,
            [(x_front, y0, hi0), (x_front, y1, hi1), (x_back, y1, hi1), (x_back, y0, hi0)],
            [0.0, -(hi1 - hi0), y1 - y0],
        )
        _oriented_quad(
            book, group, ident, part, material,
            [(x_front, y0, lo0), (x_front, y1, lo1), (x_back, y1, lo1), (x_back, y0, lo0)],
            [0.0, (lo1 - lo0), -(y1 - y0)],
        )
    for index, sy in ((0, -1.0), (-1, 1.0)):
        y = ys[index]
        lo, hi = inner[index], outer[index]
        _oriented_quad(
            book, group, ident, part, material,
            [(x_front, y, lo), (x_back, y, lo), (x_back, y, hi), (x_front, y, hi)],
            [0.0, sy, 0.0],
        )


def _screen_backing(book, group, ident, part, material, x, outward, cy, half_width, spring, rise,
                    edge_thickness, crown_thickness, top, samples):
    ts = np.linspace(-1.0, 1.0, samples + 1)
    ys = cy + half_width * ts
    outer = spring + rise * (1.0 - ts * ts) + edge_thickness + crown_thickness * (1.0 - ts * ts)
    for i in range(samples):
        _oriented_quad(
            book, group, ident, part, material,
            [(x, ys[i], outer[i] - 0.10), (x, ys[i + 1], outer[i + 1] - 0.10),
             (x, ys[i + 1], top), (x, ys[i], top)],
            [outward, 0.0, 0.0],
        )


def _vertical_panel_x(book, group, ident, part, material, x, outward, y0, y1, z0, z1):
    _oriented_quad(
        book, group, ident, part, material,
        [(x, y0, z0), (x, y1, z0), (x, y1, z1), (x, y0, z1)],
        [outward, 0.0, 0.0],
    )


def _horizontal_box(book, group, ident, part, material, x0, x1, y0, y1, z0, z1):
    if x1 <= x0 or y1 <= y0 or z1 <= z0:
        return
    book.plate(group, ident, part, material, box(x0, y0, x1, y1), z1, z0)


def _panel_grid_x(book, group, ident, part, material, frame, x, outward, y0, y1, z0, z1,
                  spacing_y, spacing_z, transom_step=0.0):
    _vertical_panel_x(book, group, ident, part, material, x, outward, y0, y1, z0, z1)
    count = max(1, int(round(abs(y1 - y0) / spacing_y)))
    for j in range(count + 1):
        y = y0 + (y1 - y0) * j / count
        _vpost(
            book, group, ident, "玻璃分格立梃", frame, (x + outward * 0.065, y),
            (0.0, 1.0), (outward, 0.0), 0.050, 0.060, z0, z1,
        )
    for z, thickness in ((z0 + 0.07, 0.10), (z1 - 0.07, 0.10)):
        book.seg(group, ident, "玻璃分格横框", frame, (x + outward * 0.065, y0, z), (x + outward * 0.065, y1, z), 0.13, thickness)
    if transom_step > 0.0:
        levels = max(1, int(round((z1 - z0) / transom_step)))
        for j in range(1, levels):
            z = z0 + (z1 - z0) * j / levels
            book.seg(group, ident, "玻璃分格横框", frame, (x + outward * 0.050, y0, z), (x + outward * 0.050, y1, z), 0.105, 0.085)


def _twin_stairs(book, group, ident, front, outward, cy, cfg):
    steps = int(cfg["steps"])
    top_z = float(cfg["top_z_m"])
    rise = float(cfg["rise_m"])
    run = float(cfg["run_m"])
    first_half = float(cfg["first_half_width_m"])
    widen = float(cfg["widen_per_step_m"])
    material = cfg["material"]
    for j in range(steps):
        x0 = front + outward * j * run
        x1 = front + outward * (j + 1) * run
        half = first_half + j * widen
        z_top = top_z - j * rise
        _horizontal_box(
            book, group, ident, "入口十级错缝石阶 · 宽度推定", material,
            min(x0, x1), max(x0, x1), cy - half, cy + half, 0.01, z_top,
        )
    landing_x0 = front
    landing_x1 = front - outward * float(cfg["recess_depth_m"])
    _horizontal_box(
        book, group, ident, "拱下入口平台", material,
        min(landing_x0, landing_x1), max(landing_x0, landing_x1),
        cy - first_half, cy + first_half, 0.01, top_z,
    )
    for side in (-1.0, 1.0):
        rail_y = cy + side * (first_half - 0.16)
        rail_z = top_z + 0.92
        for j in range(steps):
            y0 = rail_y + side * j * widen * 0.65
            y1 = rail_y + side * (j + 1) * widen * 0.65
            x0 = front + outward * (j * run + run * 0.12)
            x1 = front + outward * ((j + 1) * run + run * 0.12)
            z0 = rail_z - j * rise
            z1 = z0 - rise
            book.seg(group, ident, "侧扶栏 · 节距示意", "steel", (x0, y0, z0), (x1, y1, z1), 0.055)
        for j in (0, 3, 6, steps - 1):
            x = front + outward * (j * run + run * 0.12)
            y = rail_y + side * j * widen * 0.65
            z_base = top_z - j * rise
            _vpost(
                book, group, ident, "侧扶栏立柱", "steel", (x, y),
                (1.0, 0.0), (0.0, 1.0), 0.040, 0.040, z_base - 0.04, z_base + 0.94,
            )


def _twin_dome(book, layer, ident, p, rpoly, wall_plan, Z, cfg):
    eaves = float(p["eaves_est_m"])
    crown = float(cfg["crown_m"])
    roof_z = eaves + 0.10
    # The satellite roof rectangle and the passed wall foot differ by 1-4 m at
    # some edges.  Keep the observed roof projection and also cover every wall
    # with a small eaves overhang; this is one explicit, closed roof outline.
    slab = clean(rpoly.union(wall_plan.buffer(0.22, join_style="mitre")))
    book.plate(layer, ident, "退台屋面与挑檐", "limestone", slab, eaves + 0.08, eaves - 0.42)
    sky = Z["BL-" + ident + "-sky"]
    dx, dy = sky.centroid.coords[0]
    dome_radius = float(cfg["dome_radius_m"])
    green = clean(rpoly.buffer(-1.15, join_style="mitre").difference(Point(dx, dy).buffer(dome_radius + 0.62)))
    if not green.is_empty:
        book.plate(layer, ident, "屋面草毯 · 环状范围估计", "planting", green, roof_z + 0.04, roof_z - 0.01, step=1.6)
    _lathe_surface(
        book, layer, ident, "穹顶基座压环", "limestone", dx, dy,
        [(dome_radius + 0.08, roof_z - 0.03), (dome_radius + 0.08, roof_z + 0.22),
         (dome_radius - 0.10, roof_z + 0.30), (dome_radius - 0.10, roof_z + 0.10)],
        72,
    )
    z_base = roof_z + 0.12
    t_max = float(cfg["dome_t_max"])
    rise = crown - z_base - 0.02
    profile = []
    for t in np.linspace(0.0, t_max, 15):
        profile.append((dome_radius * math.cos(t), z_base + rise * math.sin(t)))
    _lathe_surface(book, layer, ident, "穹顶蓝灰玻璃", "skylight", dx, dy, profile, 72)
    top_radius, top_z = profile[-1]
    _lathe_surface(
        book, layer, ident, "银色浅冠",
        "silver", dx, dy,
        [(top_radius, top_z), (top_radius * 0.78, crown - 0.12), (top_radius * 0.38, crown - 0.025)],
        72,
    )
    _lathe_cap(book, layer, ident, "穹顶顶盖", "silver", dx, dy, top_radius * 0.38, crown - 0.025, 72, True)
    rings = int(cfg["shade_rings"])
    t0_min = 0.035
    t_span = t_max - 0.105 - t0_min
    shade_material = cfg.get("shade_material", "silver")
    for j in range(rings):
        start = t0_min + t_span * j / rings
        stop = start + t_span / rings * float(cfg["shade_fill"])
        r0, r1 = dome_radius * math.cos(start), dome_radius * math.cos(stop)
        z0 = z_base + rise * math.sin(start) + 0.085
        z1 = z_base + rise * math.sin(stop) + 0.085
        _lathe_surface(book, layer, ident, "九道环形遮阳板 · 节距估计", shade_material, dx, dy, [(r0, z0), (r1, z1)], 72)
    rib_count = int(cfg["radial_ribs"])
    ts = np.linspace(0.02, t_max - 0.02, 12)
    for j in range(rib_count):
        a = math.tau * j / rib_count
        ca, sa = math.cos(a), math.sin(a)
        for s0, s1 in zip(ts[:-1], ts[1:]):
            r0, r1 = dome_radius * math.cos(s0), dome_radius * math.cos(s1)
            z0 = z_base + rise * math.sin(s0) + 0.045
            z1 = z_base + rise * math.sin(s1) + 0.045
            book.seg(layer, ident, "穹顶径向分格", "metal", (dx + r0 * ca, dy + r0 * sa, z0), (dx + r1 * ca, dy + r1 * sa, z1), 0.060, 0.060)
    guard = slab.boundary
    for line in getparts(guard, "LineString"):
        coords = np.asarray(line.coords)[:, :2]
        for a, b in zip(coords[:-1], coords[1:]):
            book.seg(layer, ident, "屋面玻璃护栏扶手", "silver", (a[0], a[1], eaves + 1.05), (b[0], b[1], eaves + 1.05), 0.045)
            length = float(np.linalg.norm(b - a))
            post_count = max(1, int(round(length / 4.2)))
            tangent = (b - a) / max(length, 1e-9)
            normal = (tangent[1], -tangent[0])
            for j in range(post_count + 1):
                q = a + (b - a) * j / post_count
                _vpost(
                    book, layer, ident, "屋面玻璃护栏立柱", "silver", (q[0], q[1]),
                    tangent, normal, 0.032, 0.032, eaves + 0.12, eaves + 1.07,
                )


def _twin_back_and_side_bands(book, layer, ident, plan, front, outward, proxy):
    def not_detailed_front(a, b, normal, idx, z0, z1):
        mid = (a + b) * 0.5
        return (front-mid[0])*outward>5.45 and normal[0]*outward<.6

    _facade_bands(
        book, layer, ident, plan, proxy["bands"], proxy,
        floor_check=not_detailed_front,
    )


def _build_a1(book, ident, p, g, Z):
    cfg = SPEC["twins"]["A1"]
    common = SPEC["twins"]["common"]
    layer = common["layer"]
    rpoly = clean(Z[p["roof_id"]])
    # The wall body follows the passed master foot outline.  BL-A1-R is only the
    # roof/eaves outline and is slightly wider than the wall footprint.
    x, y, X, Y = g.bounds
    cy = (y + Y) * 0.5
    width_y = Y - y
    front = X
    outward = 1.0
    recess = float(common["recess_depth_m"])
    throat = front - recess
    eaves = float(p["eaves_est_m"])
    spring = float(common["arch_spring_m"])
    rise = float(common["arch_rise_m"])
    edge = float(common["arch_edge_m"])
    crown_band = float(common["arch_crown_m"])
    half_width = width_y * .5 * float(common["arch_width_fraction"])
    samples = int(common["arch_samples"])

    book.plate(layer, ident, "楼脚基座", "stone", g, 0.16, 0.0)
    body = clean(g.intersection(box(x - 1.0, y - 1.0, throat, Y + 1.0)))
    book.plate(layer, ident, "拱后玻璃厅主体", "limestone", body, eaves, 0.0)
    for side_y0, side_y1 in ((y, y + 1.35), (Y - 1.35, Y)):
        _horizontal_box(book, layer, ident, "正立面侧向收口厚墙", "limestone", throat, front, side_y0, side_y1, 0.0, eaves)
    _twin_dome(book, layer, ident, p, rpoly, g, Z, cfg)

    x_arch = front + outward * 0.07
    _screen_backing(book, layer, ident, "正立面暖色槽背板", "clay", front + outward * 0.015, outward, cy, half_width, spring, rise, edge, crown_band, eaves + 0.04, samples)
    _arch_band(book, layer, ident, "外拱弧带 · 浅石干挂", "limestone", x_arch, outward, cy, half_width, spring, rise, edge, crown_band, float(common["arch_depth_m"]), samples)

    periods = int(cfg["rib_periods"])
    span = float(cfg["rib_span_fraction"]) * width_y
    for j in range(periods):
        yy = cy - span * 0.5 + span * (j + 0.5) / periods
        t = (yy - cy) / half_width
        bottom = spring + rise * max(0.0, 1.0 - t * t) + edge + crown_band * max(0.0, 1.0 - t * t) - 0.18
        book.seg(
            layer, ident, "正立面白肋与陶橙条槽", "limestone",
            (front + outward * 0.20, yy, bottom), (front + outward * 0.20, yy, eaves + 0.13),
            float(cfg["rib_width_m"]), float(cfg["rib_depth_m"]),
        )
    _horizontal_box(book, layer, ident, "檐口压顶", "limestone", front - 0.10, front + outward * 0.36, y - 0.12, Y + 0.12, eaves - 0.30, eaves + 0.17)

    curtain_x = throat + outward * 0.09
    _panel_grid_x(
        book, layer, ident, "内退大玻璃幕墙", "glazing", "metal", curtain_x, outward,
        y + 1.25, Y - 1.25, 1.68, eaves - 1.15, float(cfg["mullion_spacing_y_m"]),
        float(cfg["mullion_spacing_z_m"]), float(cfg["mullion_spacing_z_m"]),
    )
    inner_half = half_width * float(cfg["inner_arch_width_fraction"])
    _arch_band(
        book, layer, ident, "幕墙内浅色弧框", "stone", curtain_x + outward * 0.12, outward, cy,
        inner_half, float(cfg["inner_arch_spring_m"]), float(cfg["inner_arch_rise_m"]),
        float(cfg["inner_arch_edge_m"]), float(cfg["inner_arch_crown_m"]), 0.24, 30,
    )
    door_x = curtain_x + outward * 0.13
    door_half = float(cfg["door_half_width_m"])
    for side in (-1.0, 1.0):
        _vpost(book, layer, ident, "入口门框", "steel", (door_x, cy + side * door_half), (0.0, 1.0), (outward, 0.0), 0.075, 0.09, 1.62, 4.28)
    _vpost(book, layer, ident, "入口中梃", "steel", (door_x, cy), (0.0, 1.0), (outward, 0.0), 0.060, 0.09, 1.62, 4.28)
    for z in (1.68, 3.32, 4.22):
        book.seg(layer, ident, "入口门框横梁", "steel", (door_x, cy - door_half, z), (door_x, cy + door_half, z), 0.15, 0.10)
    for side in (-1.0, 1.0):
        hy = cy + side * 0.20
        book.seg(layer, ident, "入口拉手", "silver", (door_x + outward * 0.10, hy - 0.14, 2.28), (door_x + outward * 0.10, hy - 0.14, 3.08), 0.035)
        book.seg(layer, ident, "入口拉手", "silver", (door_x + outward * 0.10, hy + 0.14, 2.28), (door_x + outward * 0.10, hy + 0.14, 3.08), 0.035)
    _twin_stairs(book, layer, ident, front, outward, cy, cfg)
    _twin_back_and_side_bands(book, layer, ident, g, front, outward, common["proxy_facade"])


def _build_a2(book, ident, p, g, Z):
    cfg = SPEC["twins"]["A2"]
    common = SPEC["twins"]["common"]
    layer = common["layer"]
    rpoly = clean(Z[p["roof_id"]])
    # BL-A2-R projects beyond the west and north wall lines.  Facade, stairs and
    # wall body therefore use BL-A2-F; only roof slab/dome continue from BL-A2-R.
    x, y, X, Y = g.bounds
    cy = (y + Y) * 0.5
    width_y = Y - y
    front = x
    outward = -1.0
    recess = float(common["recess_depth_m"])
    throat = front + recess
    eaves = float(p["eaves_est_m"])
    spring = float(common["arch_spring_m"])
    rise = float(common["arch_rise_m"])
    edge = float(common["arch_edge_m"])
    crown_band = float(common["arch_crown_m"])
    half_width = width_y * .5 * float(common["arch_width_fraction"])
    samples = int(common["arch_samples"])

    book.plate(layer, ident, "楼脚基座", "stone", g, 0.16, 0.0)
    body = clean(g.intersection(box(throat, y - 1.0, X + 1.0, Y + 1.0)))
    book.plate(layer, ident, "拱后主体", "limestone", body, eaves, 0.0)
    for side_y0, side_y1 in ((y, y + 1.35), (Y - 1.35, Y)):
        _horizontal_box(book, layer, ident, "正立面侧向收口厚墙", "limestone", front, throat, side_y0, side_y1, 0.0, eaves)
    _twin_dome(book, layer, ident, p, rpoly, g, Z, cfg)

    x_arch = front + outward * 0.07
    _screen_backing(book, layer, ident, "正立面暖色槽背板", "clay", front + outward * 0.015, outward, cy, half_width, spring, rise, edge, crown_band, eaves + 0.04, samples)
    _arch_band(book, layer, ident, "外拱弧带 · 浅石干挂", "limestone", x_arch, outward, cy, half_width, spring, rise, edge, crown_band, float(common["arch_depth_m"]), samples)
    periods = int(cfg["rib_periods"])
    span = float(cfg["rib_span_fraction"]) * width_y
    for j in range(periods):
        yy = cy - span * 0.5 + span * (j + 0.5) / periods
        t = (yy - cy) / half_width
        bottom = spring + rise * max(0.0, 1.0 - t * t) + edge + crown_band * max(0.0, 1.0 - t * t) - 0.18
        book.seg(
            layer, ident, "正立面白肋与陶橙条槽", "limestone",
            (front + outward * 0.20, yy, bottom), (front + outward * 0.20, yy, eaves + 0.13),
            float(cfg["rib_width_m"]), float(cfg["rib_depth_m"]),
        )
    _horizontal_box(book, layer, ident, "檐口压顶", "limestone", front + outward * 0.36, front + 0.10, y - 0.12, Y + 0.12, eaves - 0.30, eaves + 0.17)

    wall_x = throat + outward * 0.08
    _vertical_panel_x(book, layer, ident, "拱内陶橙层叠墙面", "clay", wall_x, outward, y + 1.05, Y - 1.05, 1.58, eaves - 0.52)
    for relative, z0, z1, transoms in cfg["glazing_panels"]:
        y0 = cy + relative[0] * half_width
        y1 = cy + relative[1] * half_width
        _panel_grid_x(
            book, layer, ident, "拱内退台带窗", "glazing", "metal", wall_x + outward * 0.055, outward,
            min(y0, y1), max(y0, y1), z0, z1, float(cfg["mullion_spacing_y_m"]), transoms, transoms,
        )
    for item in cfg["orange_bands"]:
        y0 = cy + item["relative_y"][0] * half_width
        y1 = cy + item["relative_y"][1] * half_width
        xa = wall_x + outward * float(item["projection_m"])
        xb = wall_x + outward * 0.03
        _horizontal_box(book, layer, ident, item["part"], "clay", min(xa, xb), max(xa, xb), min(y0, y1), max(y0, y1), item["z"][0], item["z"][1])
    door_w = float(cfg["door_half_width_m"])
    dark_x = wall_x + outward * 0.045
    _vertical_panel_x(book, layer, ident, "入口深凹阴影", "dark", dark_x, outward, cy - door_w - 0.55, cy + door_w + 0.55, 1.58, 6.40)
    _panel_grid_x(book, layer, ident, "主入口玻璃门组", "glazing", "steel", wall_x + outward * 0.095, outward, cy - door_w, cy + door_w, 1.60, 4.18, float(cfg["door_mullion_m"]), 2.25, 2.25)
    for side in (-1.0, 1.0):
        yp = cy + side * (door_w + 0.42)
        _vpost(book, layer, ident, "入口陶橙门框", "clay", (wall_x + outward * 0.16, yp), (0.0, 1.0), (outward, 0.0), 0.34, 0.22, 1.58, 6.42)
    _horizontal_box(book, layer, ident, "入口陶橙门楣", "clay", wall_x + outward * 0.38, wall_x + outward * 0.02, cy - door_w - 0.82, cy + door_w + 0.82, 6.10, 6.48)
    for side in (-1.0, 1.0):
        hy = cy + side * 0.17
        book.seg(layer, ident, "入口拉手", "silver", (wall_x + outward * 0.14, hy, 2.20), (wall_x + outward * 0.14, hy, 3.06), 0.034)
    _twin_stairs(book, layer, ident, front, outward, cy, cfg)
    _twin_back_and_side_bands(book, layer, ident, g, front, outward, common["proxy_facade"])


def _ccw_exterior_edges(geometry):
    output = []
    for poly in _polys(geometry):
        ring = np.asarray(poly.exterior.coords, float)
        area = 0.5 * np.sum(ring[:-1, 0] * ring[1:, 1] - ring[1:, 0] * ring[:-1, 1])
        if area < 0.0:
            ring = ring[::-1]
        for a, b in zip(ring[:-1], ring[1:]):
            delta = b - a
            length = float(np.linalg.norm(delta))
            if length < 1e-5:
                continue
            tangent = delta / length
            normal = np.array([tangent[1], -tangent[0]])
            output.append((a, b, tangent, normal, length))
    return output


def _southern_boundary_y(geometry, x):
    """Return the southern outer footprint ordinate at x for flush south-facade details."""
    hits = []
    for poly in _polys(geometry):
        ring = np.asarray(poly.exterior.coords, float)
        for a, b in zip(ring[:-1], ring[1:]):
            dx = b[0] - a[0]
            if abs(dx) < 1e-9:
                continue
            lo, hi = min(a[0], b[0]), max(a[0], b[0])
            if lo - 1e-7 <= x <= hi + 1e-7:
                t = min(1.0, max(0.0, (x - a[0]) / dx))
                hits.append(float(a[1] + t * (b[1] - a[1])))
    if not hits:
        raise ValueError("No exterior footprint crossing at x=%.3f" % x)
    return min(hits)


def _facade_bands(book, group, ident, plan, bands, rules, floor_check=None):
    material = rules["glass_material"]
    frame = rules["frame_material"]
    for a, b, tangent, normal, length in _ccw_exterior_edges(plan):
        if length < float(rules["minimum_edge_m"]):
            continue
        trim = min(float(rules["end_trim_m"]), length * float(rules["end_trim_fraction"]))
        inner_length = length - 2.0 * trim
        if inner_length < float(rules["minimum_window_length_m"]):
            continue
        p0 = a + tangent * trim
        p1 = b - tangent * trim
        for idx, band in enumerate(bands):
            z0, z1 = float(band[0]), float(band[1])
            if floor_check is not None and not floor_check(a, b, normal, idx, z0, z1):
                continue
            zc = (z0 + z1) * 0.5
            height = z1 - z0
            center0 = p0 + normal * 0.045
            center1 = p1 + normal * 0.045
            book.seg(group, ident, "连续横带窗", material, (center0[0], center0[1], zc), (center1[0], center1[1], zc), 0.13, height)
            spacing = float(rules["mullion_spacing_m"])
            mullions = max(1, int(round(inner_length / spacing)))
            for j in range(mullions + 1):
                q = p0 + (p1 - p0) * j / mullions
                q = q + normal * 0.115
                _vpost(
                    book, group, ident, "横带窗细竖梃", frame, (q[0], q[1]),
                    tangent, normal, float(rules["mullion_half_width_m"]),
                    float(rules["mullion_half_depth_m"]), z0, z1,
                )
            for zz in (z0 - 0.075, z1 + 0.075):
                q0 = p0 + normal * 0.10
                q1 = p1 + normal * 0.10
                book.seg(group, ident, "窗上下浅色压条", "limestone", (q0[0], q0[1], zz), (q1[0], q1[1], zz), 0.25, 0.15)
            if idx in rules.get("louver_band_indices", []):
                lou_trim = inner_length * float(rules.get("louver_trim_fraction", 0.18))
                l0 = p0 + tangent * lou_trim
                l1 = p1 - tangent * lou_trim
                louver_count = int(rules.get("louver_count", 5))
                for k in range(louver_count):
                    zz = z0 + (z1 - z0) * (k + 0.5) / louver_count
                    q0 = l0 + normal * float(rules.get("louver_offset_m", 0.145))
                    q1 = l1 + normal * float(rules.get("louver_offset_m", 0.145))
                    book.seg(group, ident, "上层水平格栅", rules.get("louver_material", "silver"), (q0[0], q0[1], zz), (q1[0], q1[1], zz), 0.115, float(rules.get("louver_thickness_m", 0.060)))


def _build_e11(book, ident, p, g, Z):
    cfg = SPEC["E11"]
    group = cfg["layer"]
    h = float(p["diagnostic_height_m"])
    book.plate(group, ident, "浅石主体与首层基座", "limestone", g, h, 0.0)
    book.plate(group, ident, "屋面找平与排水", "top", g.buffer(-0.55, join_style="mitre"), h + 0.045, h - 0.055)
    book.plate(group, ident, "外周压顶与深挑檐", "limestone", g.buffer(0.16, join_style="mitre"), h + 0.34, h + 0.015)
    _facade_bands(book, group, ident, g, cfg["bands"], cfg["facade"])

    dome = clean(Z[p["dome"]])
    dcx, dcy = dome.centroid.coords[0]
    radius = float(cfg["dome_radius_m"])
    rack = clean(Z["BL-E11-rack"])
    roof_green = clean(
        g.buffer(-1.8, join_style="mitre")
        .difference(Point(dcx, dcy).buffer(radius + 1.05))
        .difference(rack.buffer(0.65, join_style="mitre"))
    )
    if not roof_green.is_empty:
        book.plate(group, ident, "屋顶绿化 · 范围估计", "planting", roof_green, h + 0.085, h + 0.035, step=1.8)
    for part in _polys(rack.buffer(-0.45, join_style="mitre")):
        book.plate(group, ident, "南翼屋面设备槽", "dark", part, h + 0.12, h + 0.035)
    rx0, ry0, rx1, ry1 = rack.bounds
    modules = int(cfg["rack_modules"])
    inset_x = 1.3
    usable = (rx1 - rx0) - 2.0 * inset_x
    pitch = usable / modules
    for j in range(modules):
        x0 = rx0 + inset_x + j * pitch + 0.35
        x1 = rx0 + inset_x + (j + 1) * pitch - 0.35
        _horizontal_box(book, group, ident, "屋面设备机柜组 · 节奏估计", "metal", x0, x1, ry0 + 2.4, ry1 - 2.4, h + 0.22, h + float(cfg["rack_height_m"]))
        _horizontal_box(book, group, ident, "机柜顶盖", "silver", x0 - 0.10, x1 + 0.10, ry0 + 2.25, ry1 - 2.25, h + float(cfg["rack_height_m"]), h + float(cfg["rack_height_m"]) + 0.10)

    book.plate(group, ident, "天文台基座", "concrete", Point(dcx, dcy).buffer(radius + 0.42, quad_segs=18), h + 1.20, h + 0.08)
    _lathe_surface(book, group, ident, "天文台浅色半球", "limestone", dcx, dcy, [(radius * math.cos(t), h + 1.12 + radius * math.sin(t)) for t in np.linspace(0.0, 1.46, 12)], 48)
    _lathe_cap(book, group, ident, "天文台顶盖", "silver", dcx, dcy, radius * math.cos(1.46) + 0.06, h + 1.12 + radius * math.sin(1.46) + 0.05, 48, True)
    for a in np.arange(0.0, 360.0, 24.0):
        ar = math.radians(a)
        pts = [(dcx + (radius + 0.035) * math.cos(t) * math.cos(ar), dcy + (radius + 0.035) * math.cos(t) * math.sin(ar), h + 1.15 + radius * math.sin(t)) for t in np.linspace(0.05, 1.40, 7)]
        for p0, p1 in zip(pts[:-1], pts[1:]):
            book.seg(group, ident, "天文台分瓣肋", "silver", p0, p1, 0.055)
    slit_angle = math.radians(float(cfg["dome_slit_angle_deg"]))
    slit_u = np.array([math.cos(slit_angle), math.sin(slit_angle)])
    for side in (-1.0, 1.0):
        pts = []
        for t in np.linspace(0.10, 1.38, 8):
            rr = radius + 0.07
            px = dcx + rr * math.cos(t) * slit_u[0] + side * 0.33 * (-slit_u[1])
            py = dcy + rr * math.cos(t) * slit_u[1] + side * 0.33 * slit_u[0]
            pts.append((px, py, h + 1.18 + rr * math.sin(t)))
        for p0, p1 in zip(pts[:-1], pts[1:]):
            book.seg(group, ident, "天文台观测缝边框", "metal", p0, p1, 0.09)

    west_edge = cfg["entrance_south_edge"]
    x0, x1, y_edge = west_edge["x_range"][0], west_edge["x_range"][1], west_edge["y"]
    door_center = float(west_edge["door_center_x"])
    door_half = float(west_edge["door_half_width_m"])
    book.plate(group, ident, "南入口深挑雨篷", "silver", box(door_center - west_edge["canopy_half_width_m"], y_edge - west_edge["canopy_depth_m"], door_center + west_edge["canopy_half_width_m"], y_edge + 0.15), 4.38, 4.20)
    for side in (-1.0, 1.0):
        xq = door_center + side * door_half
        _vpost(book, group, ident, "入口玻璃门框", "steel", (xq, y_edge - 0.12), (1.0, 0.0), (0.0, -1.0), 0.065, 0.075, 1.16, 4.18)
        xq2 = door_center + side * (door_half + 2.25)
        _vpost(book, group, ident, "入口两侧落地竖梃", "silver", (xq2, y_edge - 0.12), (1.0, 0.0), (0.0, -1.0), 0.085, 0.085, 1.16, 4.18)
    _vpost(book, group, ident, "入口中梃", "steel", (door_center, y_edge - 0.13), (1.0, 0.0), (0.0, -1.0), 0.055, 0.075, 1.16, 4.18)
    for z in (1.20, 3.25, 4.14):
        book.seg(group, ident, "入口横框", "steel", (door_center - door_half, y_edge - 0.14, z), (door_center + door_half, y_edge - 0.14, z), 0.14, 0.095)
    slot = cfg["vertical_slot"]
    sx0, sx1 = slot["x"][0], slot["x"][1]
    slot_x = (sx0, (sx0 + sx1) * 0.5, sx1)
    slot_y = [_southern_boundary_y(g, xq) for xq in slot_x]
    slot_z0, slot_z1 = float(slot["z"][0]), float(slot["z"][1])
    # The photographed slot follows the slightly angled south stone wall; keep every
    # part on the outward side instead of forcing it to one constant world Y.
    _oriented_quad(
        book, group, ident, "科研楼端部竖向玻璃槽", "skylight",
        [(sx0, slot_y[0] - 0.060, slot_z0), (sx1, slot_y[2] - 0.060, slot_z0),
         (sx1, slot_y[2] - 0.060, slot_z1), (sx0, slot_y[0] - 0.060, slot_z1)],
        [0.0, -1.0, 0.0],
    )
    for xq, yq in zip(slot_x, slot_y):
        _vpost(book, group, ident, "端部竖槽浅框", "silver", (xq, yq - 0.105), (1.0, 0.0), (0.0, -1.0), 0.07, 0.08, slot_z0, slot_z1)
    for zz in np.linspace(float(slot["z"][0]), float(slot["z"][1]), int(slot["transoms"]) + 1):
        book.seg(group, ident, "端部竖槽横档", "silver", (sx0, slot_y[0] - 0.110, float(zz)), (sx1, slot_y[2] - 0.110, float(zz)), 0.14, 0.075)


def _vertical_panel_y(book, group, ident, part, material, y, out, x0,x1,z0,z1):
    _oriented_quad(book,group,ident,part,material,[(x0,y,z0),(x1,y,z0),(x1,y,z1),(x0,y,z1)],[0,out,0])
def _panel_grid_y(book, group, ident, part, material, frame, y, out, x0,x1,z0,z1,spacing,step,transom):
    _vertical_panel_y(book,group,ident,part,material,y,out,x0,x1,z0,z1)
    for x in np.linspace(x0,x1,max(2,round((x1-x0)/spacing)+1)):
        _vpost(book, group, ident, "南面玻璃立梃",frame,(x,y+out*.06),(1,0),(0,out),.043,.071,z0,z1)
    for z in [z0+.05,z1-.058]+[h for h in np.arange(z0+transom,z1-.24,transom)]:
        book.seg(group,ident,"南面玻璃横框",frame,(x0,y+out*.06,z),(x1,y+out*.06,z),.12,.08)

def _build_e13(book, ident, p, g, Z):
    cfg = SPEC["E13"]
    group = cfg["layer"]
    h = float(p["diagnostic_height_m"])
    low_limit = poly(tuple(cfg["low_wing_px"]))
    low_part = clean(g.intersection(low_limit))
    top_plan = clean(g.difference(low_limit))
    low_h = float(cfg["low_height_m"])
    book.plate(group, ident, "首层与南短翼基座", "limestone", g, low_h, 0.0)
    book.plate(group, ident, "五层主体与西翼", "limestone", top_plan, h, low_h)
    book.plate(group, ident, "南短翼屋面", "top", low_part.buffer(-0.38, join_style="mitre"), low_h + 0.055, low_h - 0.02)
    book.plate(group, ident, "南短翼浅石压顶", "limestone", low_part.buffer(0.11, join_style="mitre").difference(low_part.buffer(-0.34, join_style="mitre")), low_h + 0.18, low_h + 0.02)
    terrace_inside = clean(low_part.buffer(-1.55, join_style="mitre"))
    if not terrace_inside.is_empty:
        terrace_green = clean(terrace_inside.intersection(box(-232.5, -60.5, -210.5, -42.0)))
        if not terrace_green.is_empty:
            book.plate(group, ident, "南短翼屋面绿化 · 范围估计", "planting", terrace_green, low_h + 0.09, low_h + 0.055, step=1.4)
    book.plate(group, ident, "主屋面找平", "top", top_plan.buffer(-0.50, join_style="mitre"), h + 0.05, h - 0.055)
    book.plate(group, ident, "主屋面女儿墙压顶", "limestone", top_plan.buffer(0.14, join_style="mitre").difference(top_plan.buffer(-0.38, join_style="mitre")), h + 0.28, h + 0.02)
    lawn = clean(Z["BL-E13-lawn"].intersection(top_plan.buffer(-1.0, join_style="mitre")))
    if not lawn.is_empty:
        book.plate(group, ident, "西翼连片屋顶绿化 · 母数据边界", "planting", lawn, h + 0.105, h + 0.05, step=1.5)

    bands = cfg["bands"]
    rules = dict(cfg["facade"])
    source_boundary = g.boundary

    def high_floor_check(a, b, normal, idx, z0, z1):
        mid = (a + b) * 0.5
        is_original_exterior = source_boundary.distance(Point(mid[0], mid[1])) <= 0.40
        # Bands 1-2 on the cut between high and low wings fall below/inside the low roof.
        # Higher bands remain on the real reentrant wall above that roof.
        return is_original_exterior or z0 >= low_h - 0.45

    def low_floor_check(a, b, normal, idx, z0, z1):
        mid = (a + b) * 0.5
        # Low-wing bands only on its outer footprint, never at its junction with tall wings.
        return source_boundary.distance(Point(mid[0], mid[1])) <= 0.40

    _facade_bands(book, group, ident, top_plan, bands, rules, floor_check=high_floor_check)
    _facade_bands(book, group, ident, low_part, bands[: int(cfg["low_visible_bands"])], rules, floor_check=low_floor_check)

    portal = cfg["portal"]
    px0, px1 = portal["x"]
    py = portal["y"]
    pz0, pz1 = portal["z"]
    depth = float(portal["depth_m"])
    frame_w = float(portal["frame_width_m"])
    _vertical_panel_y(book, group, ident, "入口退入暗框", "dark", py - 0.10, -1.0, px0, px1, pz0, pz1)
    _panel_grid_y(book, group, ident, "入口落地玻璃", "glazing", "metal", py - 0.15, -1.0, px0 + 0.25, px1 - 0.25, pz0 + 0.04, pz1 - 0.10, 1.45, 2.9, 2.9)
    for xq in (px0 - frame_w * 0.5, px1 + frame_w * 0.5):
        _vpost(book, group, ident, "白色门廊立柱", "limestone", (xq, py - depth * 0.5), (1.0, 0.0), (0.0, -1.0), frame_w * 0.5, depth * 0.5, pz0 - 0.10, pz1 + frame_w * 0.8)
    _horizontal_box(book, group, ident, "白色门廊横梁", "limestone", px0 - frame_w, px1 + frame_w, py - depth, py + 0.16, pz1, pz1 + frame_w * 0.8)
    _horizontal_box(book, group, ident, "入口平台与浅阶", "stone", px0 - 1.2, px1 + 1.2, py - depth - 1.9, py + 0.08, 0.0, .105)
    door_center = (px0 + px1) * 0.5
    door_half = float(portal["door_half_width_m"])
    for xq in (door_center - door_half, door_center, door_center + door_half):
        _vpost(book, group, ident, "入口门组铝框", "steel", (xq, py - depth - 0.07), (1.0, 0.0), (0.0, -1.0), 0.065, 0.075, pz0 + 0.02, pz0 + 2.85)
    for z in (pz0 + 0.04, pz0 + 2.27, pz0 + 2.84):
        book.seg(group, ident, "入口门组横框", "steel", (door_center - door_half, py - depth - 0.08, z), (door_center + door_half, py - depth - 0.08, z), 0.145, 0.09)


def _build_ean(book, ident, p, g, Z):
    cfg = SPEC["E-AN"]
    group = cfg["layer"]
    h = float(p["diagnostic_height_m"])
    plinth = float(cfg["plinth_height_m"])
    book.plate(group, ident, "深灰首层基座", "concrete", g, plinth, 0.0)
    upper = clean(g.buffer(-0.08, join_style="mitre"))
    book.plate(group, ident, "浅银金属上部主体", "silver", upper, h, plinth)
    book.plate(group, ident, "首层与上部深缝挑口", "dark", g.buffer(0.16, join_style="mitre"), plinth + 0.09, plinth - 0.16)
    book.plate(group, ident, "屋面找平", "top", g.buffer(-0.52, join_style="mitre"), h + 0.045, h - 0.055)
    book.plate(group, ident, "屋面金属压顶", "silver", g.buffer(0.10, join_style="mitre").difference(g.buffer(-0.32, join_style="mitre")), h + 0.22, h + 0.02)
    x, y, X, Y = g.bounds
    seam_z = cfg["upper_seam_levels"]
    for a, b, tangent, normal, length in _ccw_exterior_edges(upper):
        if length < 8.0:
            continue
        p0 = a + tangent * 0.9
        p1 = b - tangent * 0.9
        for zz in seam_z:
            q0, q1 = p0 + normal * 0.060, p1 + normal * 0.060
            book.seg(group, ident, "金属板水平分缝", "metal", (q0[0], q0[1], zz), (q1[0], q1[1], zz), 0.105, 0.055)
        spacing = float(cfg["joint_spacing_m"])
        count = max(1, int(round(length / spacing)))
        for j in range(1, count):
            q = a + tangent * (length * j / count) + normal * 0.060
            _vpost(book, group, ident, "金属板竖向分缝", "stone", (q[0], q[1]), tangent, normal, 0.038, 0.048, plinth + 0.20, h - 0.12)
    for zz in cfg["plinth_seam_levels"]:
        for a, b, tangent, normal, length in _ccw_exterior_edges(g):
            if length < 8.0:
                continue
            p0, p1 = a + tangent * 0.5 + normal * 0.060, b - tangent * 0.5 + normal * 0.060
            book.seg(group, ident, "基座水平阴缝", "dark", (p0[0], p0[1], zz), (p1[0], p1[1], zz), 0.095, 0.060)

    screen = cfg["south_screen"]
    sy = y - 0.11
    sx0, sx1 = screen["x"]
    sz0, sz1 = screen["z"]
    _vertical_panel_y(book, group, ident, "穿孔金属屏背板", "concrete", sy, -1.0, sx0, sx1, sz0, sz1)
    cell_x, cell_z = screen["cell_m"]
    nx = max(2, int(round((sx1 - sx0) / cell_x)))
    nz = max(2, int(round((sz1 - sz0) / cell_z)))
    for j in range(nx + 1):
        xq = sx0 + (sx1 - sx0) * j / nx
        _vpost(book, group, ident, "南立面细格栅竖条 · 节距估计", "silver", (xq, sy - 0.075), (1.0, 0.0), (0.0, -1.0), 0.032, 0.055, sz0, sz1)
    for j in range(nz + 1):
        zq = sz0 + (sz1 - sz0) * j / nz
        book.seg(group, ident, "南立面细格栅横条 · 节距估计", "silver", (sx0, sy - 0.075, zq), (sx1, sy - 0.075, zq), 0.11, 0.060)

    corner = cfg["corner_glazing"]
    cx0, cx1 = corner["south_x"]
    cz0, cz1 = corner["z"]
    _vertical_panel_y(book, group, ident, "东南转角深色玻璃", "glazing", y - 0.105, -1.0, cx0, cx1, cz0, cz1)
    for xq in (cx0, (cx0 + cx1) * 0.5, cx1):
        _vpost(book, group, ident, "转角玻璃竖框", "metal", (xq, y - 0.15), (1.0, 0.0), (0.0, -1.0), 0.060, 0.07, cz0, cz1)
    cy0, cy1 = corner["east_y"]
    ex = X + 0.105
    _oriented_quad(
        book, group, ident, "东南转角深色玻璃", "glazing",
        [(ex, cy0, cz0), (ex, cy1, cz0), (ex, cy1, cz1), (ex, cy0, cz1)],
        [1.0, 0.0, 0.0],
    )
    for yq in (cy0, (cy0 + cy1) * 0.5, cy1):
        _vpost(book, group, ident, "转角玻璃竖框", "metal", (ex + 0.04, yq), (0.0, 1.0), (1.0, 0.0), 0.065, 0.070, cz0, cz1)
    for zz in (cz0 + 4.7, cz0 + 9.4):
        book.seg(group, ident, "转角玻璃横框", "metal", (ex + 0.05, cy0, zz), (ex + 0.05, cy1, zz), 0.13, 0.085)

    entrance = cfg["entrance"]
    ecx = float(entrance["center_x"])
    ehw = float(entrance["half_width_m"])
    ey = y - 0.08
    ez0, ez1 = entrance["z"]
    _vertical_panel_y(book, group, ident, "南侧主入口门组", "glazing", ey - 0.045, -1.0, ecx - ehw, ecx + ehw, ez0, ez1)
    _panel_grid_y(book, group, ident, "南侧主入口门组", "glazing", "steel", ey - 0.075, -1.0, ecx - ehw, ecx + ehw, ez0, ez1, 1.42, 2.8, 2.8)
    _horizontal_box(book, group, ident, "南入口薄金属雨篷", "metal", ecx - ehw - 0.8, ecx + ehw + 0.8, y - 1.85, y + 0.05, ez1 + 0.22, ez1 + 0.40)
    for w in cfg["plinth_windows"]:
        wx0, wx1 = w["x"]
        wz0, wz1 = w["z"]
        _vertical_panel_y(book, group, ident, "首层灰色实墙横窗", "glazing", y - 0.105, -1.0, wx0, wx1, wz0, wz1)
        for xq in (wx0, (wx0 + wx1) * 0.5, wx1):
            _vpost(book, group, ident, "横窗铝框", "metal", (xq, y - 0.15), (1.0, 0.0), (0.0, -1.0), 0.060, 0.070, wz0, wz1)
        for zz in (wz0, wz1):
            book.seg(group, ident, "横窗铝框", "metal", (wx0, y - 0.16, zz), (wx1, y - 0.16, zz), 0.135, 0.080)
        _horizontal_box(book, group, ident, "横窗外凸金属窗套", "silver", wx0 - 0.28, wx0 - 0.06, y - 0.42, y + 0.02, wz0 - 0.25, wz1 + 0.25)
        _horizontal_box(book, group, ident, "横窗外凸金属窗套", "silver", wx1 + 0.06, wx1 + 0.28, y - 0.42, y + 0.02, wz0 - 0.25, wz1 + 0.25)
        _horizontal_box(book, group, ident, "横窗外凸金属窗套", "silver", wx0 - 0.06, wx1 + 0.06, y - 0.42, y + 0.02, wz1 + 0.06, wz1 + 0.25)
        _horizontal_box(book, group, ident, "横窗外凸金属窗套", "silver", wx0 - 0.06, wx1 + 0.06, y - 0.42, y + 0.02, wz0 - 0.25, wz0 - 0.06)
    service = cfg["service_door"]
    _vertical_panel_y(book, group, ident, "南立面西端后勤门扇", "metal", y - 0.11, -1.0, service["x"][0], service["x"][1], service["z"][0], service["z"][1])
    mx0, mx1 = service["x"]
    sz0, sz1 = service["z"]
    for xq in (mx0, mx1):
        _vpost(book, group, ident, "后勤门框", "steel", (xq, y - 0.15), (1.0, 0.0), (0.0, -1.0), 0.045, 0.065, sz0, sz1)
    for zz in (sz0, sz1):
        book.seg(group, ident, "后勤门框", "steel", (mx0, y - 0.15, zz), (mx1, y - 0.15, zz), 0.13, 0.07)
    for j in range(int(cfg["roof_units"])):
        u0 = x + 6.0 + j * ((X - x) - 12.0) / max(1, int(cfg["roof_units"]))
        u1 = u0 + 7.5
        _horizontal_box(book, group, ident, "屋面机电箱体 · 估计", "metal", u0, u1, (y + Y) * 0.5 - 3.4, (y + Y) * 0.5 + 3.4, h + 0.08, h + 1.05)
        _horizontal_box(book, group, ident, "屋面机电顶盖", "silver", u0 - 0.12, u1 + 0.12, (y + Y) * 0.5 - 3.52, (y + Y) * 0.5 + 3.52, h + 1.05, h + 1.15)


def build(book, ident, p, g, Z):
    if ident in ("A1", "A2") and p.get("rule") == "arch":
        if ident == "A1":
            _build_a1(book, ident, p, g, Z)
        else:
            _build_a2(book, ident, p, g, Z)
        return True
    if ident == "E11" and p.get("rule") == "labs":
        _build_e11(book, ident, p, g, Z)
        return True
    if ident == "E13" and p.get("rule") == "teaching":
        _build_e13(book, ident, p, g, Z)
        return True
    if ident == "E-AN" and p.get("rule") == "extrude":
        _build_ean(book, ident, p, g, Z)
        return True
    return False
