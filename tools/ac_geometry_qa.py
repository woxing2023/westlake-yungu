"""Sample driving lanes and spawn points against actual physical mesh triangles.

Checks are geometric preflight tests, not suspension, collision-engine, or AI tests.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from scene_data import load_scene

import numpy as np

from ac_build import Route, make_dummies


class ProjectedTriangles:
    def __init__(self, meshes):
        arrays, labels = [], []
        for mesh in meshes:
            p = np.asarray(mesh["vertices"], dtype=float)
            triangles = p[np.asarray(mesh["indices"], dtype=np.int64).reshape(-1, 3)]
            arrays.append(triangles)
            labels.extend([mesh["name"]] * len(triangles))
        self.xyz = np.concatenate(arrays) if arrays else np.zeros((0, 3, 3))
        self.names = np.asarray(labels, dtype=object)
        self.xz = self.xyz[:, :, [0, 2]]
        self.lo, self.hi = self.xz.min(axis=1), self.xz.max(axis=1)

    def hits(self, point):
        p = np.asarray(point)[[0, 2]]
        mask = np.all(p >= self.lo - 1e-6, axis=1) & np.all(p <= self.hi + 1e-6, axis=1)
        ids = np.where(mask)[0]
        triangles = self.xz[ids]
        a, b, c = triangles[:, 0], triangles[:, 1], triangles[:, 2]
        v0, v1, v2 = b - a, c - a, p - a
        det = v0[:, 0] * v1[:, 1] - v1[:, 0] * v0[:, 1]
        valid = np.abs(det) > 1e-8
        det = np.where(valid, det, 1.0)
        u = (v2[:, 0] * v1[:, 1] - v1[:, 0] * v2[:, 1]) / det
        v = (v0[:, 0] * v2[:, 1] - v2[:, 0] * v0[:, 1]) / det
        inside = valid & (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6)
        ids, u, v = ids[inside], u[inside], v[inside]
        heights = self.xyz[ids, 0, 1] * (1 - u - v) + self.xyz[ids, 1, 1] * u + self.xyz[ids, 2, 1] * v
        return [(str(self.names[index]), float(y)) for index, y in zip(ids, heights)]

    def crossing_walls(self, start, end):
        """Intersect a car-height horizontal segment with projected collider edges."""
        a, b = np.asarray(start)[[0, 2]], np.asarray(end)[[0, 2]]
        low, high = min(start[1], end[1]) + .1, max(start[1], end[1]) + 1.7
        eligible = ((self.xyz[:, :, 1].min(axis=1) <= high) &
                    (self.xyz[:, :, 1].max(axis=1) >= low) &
                    np.all(self.hi >= np.minimum(a, b), axis=1) &
                    np.all(self.lo <= np.maximum(a, b), axis=1))
        ids = np.where(eligible)[0]
        hits = set()
        cross = lambda p, q: p[..., 0] * q[..., 1] - p[..., 1] * q[..., 0]
        direction = b - a
        for i, j in ((0, 1), (1, 2), (2, 0)):
            p, q = self.xz[ids, i], self.xz[ids, j]
            edge = q - p
            denom = cross(direction, edge)
            valid = np.abs(denom) > 1e-9
            denom = np.where(valid, denom, 1)
            t, u = cross(p - a, edge) / denom, cross(p - a, direction) / denom
            inside = valid & (t >= 0) & (t <= 1) & (u >= 0) & (u <= 1)
            hits.update(str(n) for n in self.names[ids[inside]])
        return sorted(hits)


def audit(scene_path, output):
    scene,scene_hash=load_scene(scene_path)
    meta = scene["metadata"]
    route = Route(meta["route"])
    width = float(meta["track_width"])
    route_delta = route.ends-route.points
    horizontal = np.linalg.norm(route_delta[:,[0,2]],axis=1)
    grades = route_delta[:,1]/horizontal
    heading = route_delta[:,[0,2]]/horizontal[:,None]
    heading_changes = np.arccos(np.clip(np.sum(heading*np.roll(heading,1,axis=0),axis=1),-1,1))
    mean_span = (horizontal+np.roll(horizontal,1))/2
    min_radius = float(np.min(mean_span/np.maximum(heading_changes,1e-8)))
    vertical_curvature = np.abs(grades-np.roll(grades,1))/mean_span
    profile_failures = []
    if np.max(abs(grades)) > .041: profile_failures.append("grade exceeds 4.1% shallow-relief design limit")
    if min_radius < width/2+.5: profile_failures.append("inner road edge folds at tight curvature")
    if np.max(vertical_curvature) > .004: profile_failures.append("abrupt vertical grade change")
    if np.max(horizontal) > 3: profile_failures.append("physics road longitudinal span exceeds 3m")
    report = {"scene_sha256": scene_hash, "sample_spacing_m": 2.5,
              "profile": {"max_gradient_pct":float(np.max(abs(grades))*100),
                          "height_range_m":float(np.ptp(route.points[:,1])),
                          "min_centerline_radius_m":min_radius,
                          "max_vertical_curvature_per_m":float(np.max(vertical_curvature)),
                          "max_segment_length_m":float(np.max(horizontal)),
                          "closed_seam_height_delta_m":float(abs(route_delta[-1,1])),
                          "failures":profile_failures},
              "wheel_lane_offsets_m": [-width / 2 + .6, 0, width / 2 - .6],
              "game_tested": False, "limitations": "Point samples do not prove swept-volume collision clearance.",
              "layouts": {}}
    for layout, count in (("freeroam", 1), ("circuit", int(meta.get("pit_count",12)))):
        layout_route = Route(meta.get("freeroam_route",meta["route"])) if layout=="freeroam" else route
        meshes = [m for m in scene["meshes"] if m.get("layout", "shared") in ("shared", layout)]
        roads = ProjectedTriangles([m for m in meshes if m["name"].startswith(("1ROAD", "1PIT"))])
        walls = ProjectedTriangles([m for m in meshes if m["name"].startswith("1WALL")])
        failed, samples = ([{"sample":"route_profile","reason":reason} for reason in profile_failures]
                           if layout=="circuit" else []), 0

        def check(label, point, expected_height):
            nonlocal samples
            samples += 1
            hits = roads.hits(point)
            road_hits = [h for h in hits if abs(h[1] - expected_height) < .15]
            # Roof/cap projection above the lane identifies points inside building footprints.
            wall_hits = [h for h in walls.hits(point) if h[1] > expected_height + .45]
            if not road_hits or wall_hits:
                failed.append({"sample": label, "position": point, "on_road": bool(road_hits),
                               "wall_footprints": sorted({h[0] for h in wall_hits})})

        for d in np.arange(0, layout_route.length, report["sample_spacing_m"]):
            for offset in report["wheel_lane_offsets_m"]:
                point, _ = layout_route.at(d, offset, lift=0)
                check(f"route:{d:.0f}:offset:{offset:.2f}", point, point[1])
        if layout == "circuit":
            for path_index, connection in enumerate(meta.get("pit_connections", [])):
                points = np.asarray(connection, dtype=float)
                for index in range(len(points) - 1):
                    delta = points[index + 1] - points[index]
                    length = np.linalg.norm(delta[[0, 2]])
                    side = np.asarray([delta[2], 0, -delta[0]]) / max(length, 1e-9)
                    for lateral in (-2, 0, 2):
                        p, q = points[index] + side * lateral, points[index + 1] + side * lateral
                        for t in np.linspace(0, 1, max(2, int(length / 2) + 1)):
                            point = (p * (1 - t) + q * t).tolist()
                            check(f"pit_connection:{path_index}:{index}:{lateral}:{t:.2f}", point, point[1])
                        crossed = walls.crossing_walls(p, q)
                        if crossed:
                            failed.append({"sample": f"pit_wall_crossing:{path_index}:{index}:{lateral}",
                                           "position": p.tolist(), "wall_intersections": crossed})
        pit = meta.get("pit_position") if layout == "circuit" else None
        nodes = make_dummies(layout_route, width, count, pit, meta.get("pit_heading", [-1, 0, 0]),
                             meta.get("pit_nodes") if layout=="circuit" else None,
                             meta.get("timing_distances_m"))
        for node in nodes:
            if node["name"].startswith(("AC_PIT_", "AC_START_")):
                p = node["position"]
                # Test each car centre and a 2m x 4.6m footprint at its yaw.
                c, s = np.cos(node["yaw"]), np.sin(node["yaw"])
                for dx, dz in ((0, 0), (-1, -2.3), (-1, 2.3), (1, -2.3), (1, 2.3)):
                    point = [p[0] + c * dx + s * dz, p[1], p[2] - s * dx + c * dz]
                    check(f"{node['name']}:{dx},{dz}", point, p[1] - .22)
        report["layouts"][layout] = {"samples": samples, "failed_samples": len(failed), "failures": failed}
    Path(output).write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({k: {"samples": v["samples"], "failures": v["failed_samples"]}
                      for k, v in report["layouts"].items()}, indent=2))
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scene", type=Path)
    parser.add_argument("--output", type=Path, default=Path("game/geometry-qa.json"))
    args = parser.parse_args()
    report = audit(args.scene, args.output)
    raise SystemExit(int(any(x["failed_samples"] for x in report["layouts"].values())))
