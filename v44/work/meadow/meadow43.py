"""V43 meadow height field and layered vegetation inputs.

This module only reads work/meadow data and optionally wraps the shared
meshes.groundZ function in place. It does not modify master files.
"""
from pathlib import Path
import json
import numpy as np

try:
    import shapely as sh
except ImportError:
    sh = None

HERE = Path(__file__).resolve().parent
FIELD_PATH = HERE / "meadow43.json"
VEGETATION_PATH = HERE / "vegetation43.json"
EVIDENCE_PATH = HERE / "evidence43.json"


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def field_config():
    return read_json(FIELD_PATH)


def vegetation_config():
    return read_json(VEGETATION_PATH)


def evidence():
    return read_json(EVIDENCE_PATH)


def _smoothstep(value):
    t = np.clip(value, 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _polygon_parts(geometry):
    """Yield only areal parts from any Shapely result."""
    if geometry is None or geometry.is_empty:
        return
    if geometry.geom_type == "Polygon":
        if geometry.area > 1e-7:
            yield geometry
    elif geometry.geom_type in ("MultiPolygon", "GeometryCollection"):
        for item in geometry.geoms:
            yield from _polygon_parts(item)


class MeadowField:
    """Smooth, boundary-zero relief on named V43 lawn polygons."""

    def __init__(self, G, config=None):
        if sh is None:
            raise RuntimeError("Shapely is required to bind meadow zones")
        self.config = config or field_config()
        lawn = G["lawn"]
        parts = list(lawn.geoms) if lawn.geom_type == "MultiPolygon" else [lawn]
        self.zones = []
        for zone in self.config["zones"]:
            index = int(zone["lawn_part"])
            polygon = parts[index]
            bounds = np.asarray(polygon.bounds, dtype=float)
            expected = np.asarray(zone["bounds_m"], dtype=float)
            if np.max(np.abs(bounds - expected)) > 0.02:
                raise ValueError("lawn geometry changed for " + zone["id"])
            if abs(polygon.area - float(zone["area_m2"])) > 0.5:
                raise ValueError("lawn area changed for " + zone["id"])
            self.zones.append((zone, polygon))
        self._bounds = np.asarray(
            [[p.bounds[0], p.bounds[1], p.bounds[2], p.bounds[3]] for _, p in self.zones],
            dtype=float,
        )

    def delta(self, xy):
        points = np.asarray(xy, dtype=float).reshape(-1, 2)
        if not len(points) or not self.zones:
            return np.zeros(len(points), dtype=float)
        xs, ys = points[:, 0], points[:, 1]
        result = np.zeros(len(points), dtype=float)
        for index, (zone, polygon) in enumerate(self.zones):
            x0, y0, x1, y1 = self._bounds[index]
            candidate = (
                (xs >= x0)
                & (xs <= x1)
                & (ys >= y0)
                & (ys <= y1)
            )
            if not np.any(candidate):
                continue
            sel = np.flatnonzero(candidate)
            px, py = xs[sel], ys[sel]
            inside = sh.contains_xy(polygon, px, py)
            if not np.any(inside):
                continue
            idx = sel[inside]
            qx, qy = xs[idx], ys[idx]
            distances = np.asarray(
                polygon.boundary.distance(sh.points(qx, qy)), dtype=float
            )
            edge = _smoothstep(distances / float(zone["feather_m"]))
            cx, cy = zone["peak_xy_m"]
            radius = float(zone["dome_radius_m"])
            radial = np.hypot(qx - cx, qy - cy) / radius
            dome = 0.5 * (1.0 + np.cos(np.pi * np.clip(radial, 0.0, 1.0)))
            result[idx] += float(zone["rise_m"]) * edge * dome
        return result

    def height(self, xy, base):
        points = np.asarray(xy, dtype=float).reshape(-1, 2)
        return np.asarray(base(points), dtype=float) + self.delta(points)

    def sampled_triangles(self, polygon, tri_func, spacing):
        """Triangulate a clipped lawn with interior grid samples."""
        x0, y0, x1, y1 = polygon.bounds
        xs = np.arange(x0, x1, spacing)
        ys = np.arange(y0, y1, spacing)
        if not len(xs) or not len(ys):
            return tri_func(polygon)
        tiles = []
        for x in xs:
            xa, xb = float(x), float(min(x + spacing, x1))
            for y in ys:
                ya, yb = float(y), float(min(y + spacing, y1))
                cell = sh.box(xa, ya, xb, yb)
                if not polygon.intersects(cell):
                    continue
                piece = polygon.intersection(cell)
                if (
                    not piece.is_empty
                    and piece.geom_type in ("Polygon", "MultiPolygon")
                    and piece.area > 1e-7
                ):
                    tiles.append(piece)
        if not tiles:
            return tri_func(polygon)
        parts_v = []
        parts_f = []
        offset = 0
        for piece in tiles:
            vertices, faces = tri_func(piece)
            if len(vertices) and len(faces):
                parts_v.append(np.asarray(vertices, dtype=float))
                parts_f.append(np.asarray(faces, dtype=int) + offset)
                offset += len(vertices)
        if not parts_v:
            return tri_func(polygon)
        return np.vstack(parts_v), np.vstack(parts_f)

    def summary(self):
        return {
            "data": "work/meadow/meadow43.json",
            "zone_count": len(self.zones),
            "lawn_part_ids": [int(z["lawn_part"]) for z, _ in self.zones],
            "max_abs_rise_m": max(abs(float(z["rise_m"])) for z, _ in self.zones),
            "mesh_spacing_m": float(self.config["mesh_spacing_m"]),
            "status": self.config["status"],
        }


def install(meshes, G, Z=None, params=None, config=None):
    """Wrap meshes.groundZ once and record a compact summary in datum params."""
    base = getattr(meshes, "_meadow43_base_groundZ", meshes.groundZ)
    meshes._meadow43_base_groundZ = base
    field = MeadowField(G, config)

    def elevated_groundZ(v, field_params):
        return field.height(v, lambda xy: base(xy, field_params))

    meshes.groundZ = elevated_groundZ
    meshes.meadow43_field = field
    plate_original = getattr(meshes.MeshBook, "_meadow43_base_plate", meshes.MeshBook.plate)
    meshes.MeshBook._meadow43_base_plate = plate_original
    target = sh.union_all([polygon for _, polygon in field.zones])
    spacing = float(field.config["mesh_spacing_m"])

    def sampled_plate(
        book, group, ident, part, material, geom, height, base_height=None, step=None
    ):
        if (
            ident == "GR-lawn"
            and material == "lawn"
            and geom is not None
            and not geom.is_empty
            and geom.intersects(target)
        ):
            def at(value, points):
                return value(points) if callable(value) else np.full(len(points), value)

            inside = geom.intersection(target)
            outside = geom.difference(target)
            for piece in _polygon_parts(inside):
                vertices, faces = field.sampled_triangles(piece, meshes.tri, spacing)
                if not len(vertices) or not len(faces):
                    continue
                top = np.c_[vertices, at(height, vertices)]
                book.emit(group, ident, part, material, top, faces)
                if base_height is not None:
                    low = np.c_[vertices, at(base_height, vertices)]
                    book.emit(group, ident, part, material, low, faces[:, ::-1])
                    book.wall(
                        group,
                        ident,
                        part,
                        material,
                        sh.orient_polygons(piece).boundary,
                        base_height,
                        height,
                    )
            if outside.area > 1e-6:
                plate_original(
                    book,
                    group,
                    ident,
                    part,
                    material,
                    outside,
                    height,
                    base_height,
                    step,
                )
            return None
        return plate_original(
            book, group, ident, part, material, geom, height, base_height, step
        )

    meshes.MeshBook.plate = sampled_plate
    if params is not None:
        params["meadow43"] = field.summary()
    return field


def sample_roots(sites, field, base, params):
    xy = np.asarray([[site[1], site[2]] for site in sites], dtype=float)
    if not len(xy):
        return []
    z = field.height(xy, lambda value: base(value, params))
    return np.round(z, 4).tolist()


def site_groups():
    doc = vegetation_config()
    return doc["groups"], doc["site_groups"]


__all__ = [
    "FIELD_PATH",
    "VEGETATION_PATH",
    "EVIDENCE_PATH",
    "MeadowField",
    "evidence",
    "field_config",
    "install",
    "read_json",
    "sample_roots",
    "site_groups",
    "vegetation_config",
]
