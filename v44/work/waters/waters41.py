from massing import *
from pathlib import Path
import json


_SPEC_PATH = Path(__file__).resolve().parent / 'waters41_spec.json'


def _specs():
    return json.loads(_SPEC_PATH.read_text(encoding='utf-8'))['bridges']


def _emit_oriented(book, group, id, part, mat, vertices, faces, wanted=None):
    vertices = np.asarray(vertices, float)
    faces = np.asarray(faces, int)
    if len(vertices) == 0 or len(faces) == 0:
        return
    if wanted is not None:
        p0, p1, p2 = vertices[faces[0, 0]], vertices[faces[0, 1]], vertices[faces[0, 2]]
        normal = np.cross(p1 - p0, p2 - p0)
        wanted = np.asarray(wanted, float)
        if len(wanted) == 2:
            wanted = np.r_[wanted, 0.0]
        if float(np.dot(normal, wanted)) < 0:
            faces = faces[:, ::-1].copy()
    book.emit(group, id, part, mat, vertices, faces)


def _sample_axis(axis, step):
    length = float(axis.length)
    if length <= 0:
        raise ValueError('bridge axis has zero length')
    count = max(8, int(math.ceil(length / float(step))) + 1)
    t = np.linspace(0.0, 1.0, count)
    points = sh.get_coordinates(sh.line_interpolate_point(axis, t * length))[:, :2]
    tangents = np.gradient(points, axis=0)
    tangents /= np.maximum(np.linalg.norm(tangents, axis=1), 1e-9)[:, None]
    normals = np.c_[-tangents[:, 1], tangents[:, 0]]
    return points, tangents, normals, t, length


def _deck_profile(points, t, bridge, params):
    z0, z1 = groundZ(points[[0, -1]], params)
    rise = float(bridge.get('rise_m') or 0.0)
    return z0 + (z1 - z0) * t + 0.008 + rise * np.sin(np.pi * t) ** 2


def _horizontal_ribbon(book, group, id, part, mat, q, n, lateral_a, lateral_b, z, wanted_z=1.0):
    count = len(q)
    a = q + float(lateral_a) * n
    b = q + float(lateral_b) * n
    vertices = np.vstack([np.c_[a, z], np.c_[b, z]])
    j = np.arange(count - 1)
    faces = np.c_[j, j + 1, count + j + 1, count + j]
    _emit_oriented(book, group, id, part, mat, vertices, faces, [0.0, 0.0, wanted_z])


def _vertical_ribbon(book, group, id, part, mat, q, n, lateral, z_low, z_high, wanted_normal):
    count = len(q)
    path = q + np.asarray(lateral)[:, None] * n if np.ndim(lateral) else q + float(lateral) * n
    vertices = np.vstack([np.c_[path, z_low], np.c_[path, z_high]])
    j = np.arange(count - 1)
    faces = np.c_[j, j + 1, count + j + 1, count + j]
    _emit_oriented(book, group, id, part, mat, vertices, faces, wanted_normal)


def _end_section(book, group, id, part, mat, q, n, tangent, index, lateral_a, lateral_b, z_low, z_high, outward):
    center = q[index]
    normal = n[index]
    vertices = np.array([
        np.r_[center + lateral_a * normal, z_low],
        np.r_[center + lateral_b * normal, z_low],
        np.r_[center + lateral_b * normal, z_high],
        np.r_[center + lateral_a * normal, z_high],
    ])
    faces = np.array([[0, 1, 2, 3]])
    _emit_oriented(book, group, id, part, mat, vertices, faces, outward * tangent[index])


def _cross_quad(book, group, id, part, mat, q, tangent, normal, index, lateral_a, lateral_b, z, half_length, wanted_z=1.0):
    along_a = q[index] - half_length * tangent[index]
    along_b = q[index] + half_length * tangent[index]
    vertices = np.array([
        np.r_[along_a + lateral_a * normal[index], z],
        np.r_[along_b + lateral_a * normal[index], z],
        np.r_[along_b + lateral_b * normal[index], z],
        np.r_[along_a + lateral_b * normal[index], z],
    ])
    _emit_oriented(book, group, id, part, mat, vertices, np.array([[0, 1, 2, 3]]), [0.0, 0.0, wanted_z])


def _joint_fractions(length, spacing, width):
    count = max(2, int(round(length / max(float(spacing), 1.0))))
    margin = max(0.018, (width * 2.0) / max(length, 1.0))
    return [float(v) for v in np.linspace(margin, 1.0 - margin, count + 1)]


def _frame_at(axis, fraction, params, bridge, length):
    q = sh.get_coordinates(sh.line_interpolate_point(axis, fraction * length))[0, :2]
    eps = min(0.004, 0.25 / max(length, 1.0))
    a = sh.get_coordinates(sh.line_interpolate_point(axis, max(0.0, fraction - eps) * length))[0, :2]
    b = sh.get_coordinates(sh.line_interpolate_point(axis, min(1.0, fraction + eps) * length))[0, :2]
    tangent = b - a
    tangent /= max(float(np.linalg.norm(tangent)), 1e-9)
    normal = np.array([-tangent[1], tangent[0]])
    z0, z1 = groundZ(np.array([q]), params)[0], groundZ(np.array([sh.get_coordinates(sh.line_interpolate_point(axis, length))[0, :2]]), params)[0]
    rise = float(bridge.get('rise_m') or 0.0)
    z = z0 + (z1 - z0) * fraction + 0.008 + rise * math.sin(math.pi * fraction) ** 2
    return q, tangent, normal, z


def _build_wall(book, group, id, part_wall, part_cap, part_base, part_seams, q, n, tangent, zd, width, parapet, seam_specs):
    count = len(q)
    thickness = float(parapet['thickness_m'])
    height = float(parapet['height_m'])
    wall_mat = parapet['material']
    cap_thickness = float(parapet['cap_thickness_m'])
    overhang = float(parapet['cap_overhang_m'])
    cap_mat = parapet['cap_material']
    base_height = float(parapet['base_height_m'])
    base_mat = parapet['base_material']
    base_shelf = float(parapet.get('base_shelf_m', 0.0))
    mid_normal = n[count // 2]
    ztop = zd + height
    for side in (-1.0, 1.0):
        outer = side * width * 0.5
        inner = side * (width * 0.5 - thickness)
        _vertical_ribbon(book, group, id, part_wall, wall_mat, q, n, outer, zd, ztop, side * mid_normal)
        _vertical_ribbon(book, group, id, part_wall, wall_mat, q, n, inner, zd, ztop, -side * mid_normal)
        low, high = sorted((outer, inner))
        _end_section(book, group, id, part_wall, wall_mat, q, n, tangent, 0, low, high, zd[0], ztop[0], -1.0)
        _end_section(book, group, id, part_wall, wall_mat, q, n, tangent, -1, low, high, zd[-1], ztop[-1], 1.0)

        if base_height > 0:
            base_u = inner - side * 0.011
            _vertical_ribbon(book, group, id, part_base, base_mat, q, n, base_u, zd, zd + base_height, -side * mid_normal)
            if base_shelf > 0:
                shelf_low, shelf_high = sorted((base_u, base_u - side * base_shelf))
                _horizontal_ribbon(book, group, id, part_base, base_mat, q, n, shelf_low, shelf_high, zd + base_height, 1.0)

        wall_center = side * (width * 0.5 - thickness * 0.5)
        cap_low = wall_center - thickness * 0.5 - overhang
        cap_high = wall_center + thickness * 0.5 + overhang
        _horizontal_ribbon(book, group, id, part_cap, cap_mat, q, n, cap_low, cap_high, ztop + cap_thickness, 1.0)
        _horizontal_ribbon(book, group, id, part_cap, cap_mat, q, n, cap_low, cap_high, ztop, -1.0)
        _vertical_ribbon(book, group, id, part_cap, cap_mat, q, n, cap_low, ztop, ztop + cap_thickness, -mid_normal)
        _vertical_ribbon(book, group, id, part_cap, cap_mat, q, n, cap_high, ztop, ztop + cap_thickness, mid_normal)
        _end_section(book, group, id, part_cap, cap_mat, q, n, tangent, 0, cap_low, cap_high, ztop[0], ztop[0] + cap_thickness, -1.0)
        _end_section(book, group, id, part_cap, cap_mat, q, n, tangent, -1, cap_low, cap_high, ztop[-1], ztop[-1] + cap_thickness, 1.0)

    seam_mat = parapet['seam_material']
    for q0, t0, n0, z0 in seam_specs:
        z_low = z0 + base_height + 0.018
        z_high = z0 + height - 0.016
        if z_high <= z_low:
            continue
        for side in (-1.0, 1.0):
            for face_u, wanted in [
                (side * (width * 0.5 + 0.007), side * n0),
                (side * (width * 0.5 - thickness - 0.007), -side * n0),
            ]:
                half = float(parapet['seam_width_m']) * 0.5
                path_a = q0 - half * t0 + face_u * n0
                path_b = q0 + half * t0 + face_u * n0
                vertices = np.array([
                    np.r_[path_a, z_low],
                    np.r_[path_b, z_low],
                    np.r_[path_b, z_high],
                    np.r_[path_a, z_high],
                ])
                _emit_oriented(book, group, id, part_seams, seam_mat, vertices, np.array([[0, 1, 2, 3]]), wanted)


def _construct_bridge(book, bridge, Z, params, spec):
    id = bridge['id']
    group = spec.get('layer', '22 桥梁估计')
    axis = Z.get(id)
    if axis is None or axis.is_empty or axis.geom_type != 'LineString':
        raise ValueError(f'{id}: LineString geometry missing from Z')
    q, tangent, normal, t, length = _sample_axis(axis, spec.get('sample_step_m', 0.55))
    zd = _deck_profile(q, t, bridge, params)
    width = float(spec.get('width_m') or bridge.get('deck_width_m') or bridge['apparent_width_m'])
    thickness = float(spec['slab_thickness_m'])
    zbot = zd - thickness
    slab_mat = spec.get('slab_material', 'concrete')
    part_slab = '桥底与边梁 · 厚度估计'
    part_deck = '桥面板 · 实景分带' if len(spec['deck_bands_minus_lateral_to_plus_lateral']) > 1 else '桥面 · 浅色铺装'

    _horizontal_ribbon(book, group, id, part_slab, slab_mat, q, normal, -width * 0.5, width * 0.5, zbot, -1.0)
    mid_normal = normal[len(q) // 2]
    for side in (-1.0, 1.0):
        outer = side * width * 0.5
        _vertical_ribbon(book, group, id, part_slab, slab_mat, q, normal, outer, zbot, zd, side * mid_normal)
        reveal_h = float(spec.get('fascia_reveal_height_m', 0.0))
        if reveal_h > 0:
            reveal_u = side * (width * 0.5 + 0.007)
            _vertical_ribbon(book, group, id, '边梁饰缝 · 高度推断', spec.get('fascia_reveal_material', 'steel'), q, normal, reveal_u, zd - reveal_h, zd, side * mid_normal)
    _end_section(book, group, id, part_slab, slab_mat, q, normal, tangent, 0, -width * 0.5, width * 0.5, zbot[0], zd[0], -1.0)
    _end_section(book, group, id, part_slab, slab_mat, q, normal, tangent, -1, -width * 0.5, width * 0.5, zbot[-1], zd[-1], 1.0)

    cursor = -width * 0.5
    bands = spec['deck_bands_minus_lateral_to_plus_lateral']
    total_fraction = sum(float(band['fraction']) for band in bands)
    for band in bands:
        next_cursor = cursor + width * float(band['fraction']) / total_fraction
        _horizontal_ribbon(book, group, id, part_deck, band['material'], q, normal, cursor, next_cursor, zd, 1.0)
        cursor = next_cursor

    parapet = spec['parapet']
    wall_spacing = float(parapet['seam_spacing_m'])
    seam_count = max(1, int(round(length / wall_spacing)))
    seam_specs = [_frame_at(axis, j / seam_count, params, bridge, length) for j in range(1, seam_count)]
    _build_wall(
        book, group, id,
        '弧形护墙 · 高度与分板推断' if spec['style'] == 'curved_pedestrian_viaduct' else '白色护墙 · 高度估计',
        '护墙压顶', '墙脚暗缝与收边', '护墙立缝 · 节距推断',
        q, normal, tangent, zd, width, parapet, seam_specs,
    )

    joints = spec.get('expansion_joints', {})
    if joints:
        inner_half = width * 0.5 - float(parapet['thickness_m']) - 0.025
        for fraction in _joint_fractions(length, joints['spacing_m'], joints['width_m']):
            index = int(np.clip(round(fraction * (len(q) - 1)), 1, len(q) - 2))
            _cross_quad(
                book, group, id, '桥面伸缩缝 · 节距推断', joints.get('material', 'steel'),
                q, tangent, normal, index, -inner_half, inner_half,
                zd[index] + 0.008, float(joints['width_m']) * 0.5, 1.0,
            )


def build(book, bridge, Z, params):
    bridge_id = bridge['id']
    spec = _specs().get(bridge_id)
    if spec is None:
        return False
    _construct_bridge(book, bridge, Z, params, spec)
    return True
