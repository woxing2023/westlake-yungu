"""Build the two-layout Assetto Corsa track package from model/scene.json."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import zipfile
from pathlib import Path
from urllib.parse import urlencode

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from ac_kn5 import write_kn5
from ac_validate import inspect_kn5


ROOT = Path(__file__).resolve().parents[1]
TRACK_ID = "westlake_yungu"
VERSION = "0.6.0-dev"


class Route:
    def __init__(self, points):
        self.points = np.asarray(points, dtype=float)
        if self.points.ndim != 2 or self.points.shape[1] != 3 or len(points) < 3:
            raise ValueError("metadata.route must be a closed sequence of at least 3 XYZ points")
        if not np.isfinite(self.points).all():
            raise ValueError("Non-finite route coordinates")
        if np.linalg.norm(self.points[0] - self.points[-1]) < 0.001:
            self.points = self.points[:-1]
        self.ends = np.roll(self.points, -1, axis=0)
        self.lengths = np.linalg.norm(self.ends - self.points, axis=1)
        if np.any(self.lengths < 0.001):
            raise ValueError("Route has repeated adjacent points")
        self.distances = np.r_[0, np.cumsum(self.lengths)]
        self.length = float(self.distances[-1])

    def at(self, distance, offset=0.0, lift=0.22):
        distance %= self.length
        index = min(np.searchsorted(self.distances, distance, side="right") - 1, len(self.points) - 1)
        t = (distance - self.distances[index]) / self.lengths[index]
        p = self.points[index] * (1 - t) + self.ends[index] * t
        direction = self.ends[index] - self.points[index]
        horizontal = math.hypot(direction[0], direction[2])
        if horizontal < 1e-8:
            raise ValueError("Vertical route segment")
        dx, dz = direction[0] / horizontal, direction[2] / horizontal
        # In this right-handed world (+X east, +Z south), positive offset is
        # driver's left: up cross forward = (dz, 0, -dx).
        p += np.asarray([dz * offset, lift, -dx * offset])
        return p.tolist(), math.atan2(dx, dz)


def make_dummies(route, width, count, pit_position=None, pit_heading=None, pit_nodes=None, timing_distances=None):
    nodes = []
    for i in range(count):
        p, yaw = route.at(-12 - (i // 2) * 9 - (i % 2) * 4.5,
                          (-1 if i % 2 == 0 else 1) * min(2.4, width * 0.2))
        nodes.append({"name": f"AC_START_{i}", "position": p, "yaw": yaw})
        if pit_nodes is not None:
            if len(pit_nodes) != count:
                raise ValueError("Explicit pit_nodes must match pit_count")
            p, yaw = pit_nodes[i]["position"], float(pit_nodes[i]["yaw"])
        elif pit_position is not None:
            heading = np.asarray(pit_heading or [-1, 0, 0], dtype=float)
            heading /= np.linalg.norm(heading[[0, 2]])
            p = (np.asarray(pit_position) + heading * (i-(count-1)/2)*10 + [0,.22,0]).tolist()
            yaw = math.atan2(heading[0], heading[2])
        else:
            # Freeroam has no pit apron: spawn within the shared road surface.
            p, yaw = route.at(-95 - i * 8, min(width / 2 - 2.1, 3.9))
        nodes.append({"name": f"AC_PIT_{i}", "position": p, "yaw": yaw})
    for sector in range(3):
        for side, offset in (("L", width / 2 + 0.7), ("R", -width / 2 - 0.7)):
            distance = timing_distances[sector] if timing_distances is not None else route.length * sector / 3
            p, yaw = route.at(distance, offset, 0.0)
            nodes.append({"name": f"AC_TIME_{sector}_{side}", "position": p, "yaw": yaw})
    p, yaw = route.at(-95, 0, 0.5)
    nodes.append({"name": "AC_HOTLAP_START_0", "position": p, "yaw": yaw})
    return nodes


def surfaces_ini(freeroam=False):
    surfaces = [("ROAD", 0.98, 0, 0, 1), ("KERB", 0.95, 0, 0.0, 1),
                ("GRASS", 0.64, 0.04, 0.2, int(freeroam)),
                ("SAND", 0.65, 0.08, 0.3, int(freeroam)),
                ("WALL", 0.65, 0, 0, 0), ("PIT", 0.98, 0, 0, 1)]
    text = "; Simulation tuning values, not measured pavement coefficients.\n"
    for i, (key, friction, damping, dirt, valid) in enumerate(surfaces):
        text += (f"\n[SURFACE_{i}]\nKEY={key}\nFRICTION={friction}\nDAMPING={damping}\n"
                 f"WAV=\nWAV_PITCH=0\nFF_EFFECT=NULL\nDIRT_ADDITIVE={dirt}\n"
                 f"IS_VALID_TRACK={valid}\nBLACK_FLAG_TIME=0\nIS_PITLANE={int(key == 'PIT')}\n"
                 "SIN_HEIGHT=0\nSIN_LENGTH=0\nVIBRATION_GAIN=0\nVIBRATION_LENGTH=0\n")
    return text


def write_text(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(value, encoding="utf-8", newline="\n")


def draw_maps(route, width, layout_dir, ui_dir, layout):
    size, margin = 1024, 48
    points = route.points[:, [0, 2]]
    lo, hi = points.min(axis=0), points.max(axis=0)
    extent = max(hi - lo)
    scale = (size - 2 * margin) / extent
    offset = -lo + margin / scale
    coordinates = [tuple((p + offset) * scale) for p in points]
    coordinates.append(coordinates[0])
    outline = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(outline)
    draw.line(coordinates, fill="white", width=max(5, round(width * scale)), joint="curve")
    outline.save(layout_dir / "map.png")
    outline.resize((512, 512), Image.Resampling.LANCZOS).save(ui_dir / "outline.png")
    write_text(layout_dir / "data/map.ini", (
        f"[PARAMETERS]\nWIDTH={size}\nHEIGHT={size}\nX_OFFSET={offset[0]:.6f}\n"
        f"Z_OFFSET={offset[1]:.6f}\nMARGIN=0\nSCALE_FACTOR={1 / scale:.8f}\nDRAWING_SIZE=10\n"))
    preview = Image.new("RGB", (1024, 576), "#17252b")
    preview.paste(outline.resize((490, 490), Image.Resampling.LANCZOS), (32, 43),
                  outline.resize((490, 490), Image.Resampling.LANCZOS))
    d = ImageDraw.Draw(preview)
    font_path = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    try:
        title_font = ImageFont.truetype(font_path, 36)
        small = ImageFont.truetype(font_path, 19)
    except OSError:
        title_font = small = ImageFont.load_default()
    d.text((555, 130), "WESTLAKE", font=title_font, fill="#f3eee5")
    d.text((555, 179), "YUNGU CAMPUS", font=small, fill="#ddd8cd")
    d.text((555, 259), layout.upper(), font=title_font, fill="#b3daa2")
    d.text((555, 320), f"{route.length / 1000:.2f} km | Hangzhou", font=small, fill="#ddd8cd")
    d.text((555, 405), "REFERENCE RECONSTRUCTION", font=small, fill="#d1b681")
    d.text((555, 437), "Early build / game untested", font=small, fill="#ddd8cd")
    preview.save(ui_dir / "preview.png")


def content_manager_uri(layout, launch=False):
    # Protocol and preset keys are sourced from gro-ove/actools, not guessed.
    preset = {"Mode": "/Pages/Drive/QuickDrive_Practice.xaml",
              "ModeData": json.dumps({"StartType": "PIT", "Penalties": False}),
              "TrackId": f"{TRACK_ID}/{layout}", "WeatherId": "3_clear",
              "Time": 43200, "TimeMultipler": 1, "Temperature": 24,
              "RealConditions": False, "WindSpeedMin": 0, "WindSpeedMax": 0}
    params = {"preset": json.dumps(preset, separators=(",", ":"))}
    if not launch:
        params["loadPreset"] = "1"
    return "acmanager://race/quick?" + urlencode(params)


def package(game_dir=ROOT / "game"):
    """Refresh hashes and zip already-built content, preserving rendered previews."""
    game_dir = Path(game_dir)
    track = game_dir / "content/tracks" / TRACK_ID
    if not (track / "campus.kn5").is_file():
        raise ValueError("No built campus.kn5 to package")
    validation = json.loads((game_dir / "validation.json").read_text())
    for model in validation["kn5"]:
        if model["degenerate_triangles"] or model["opposed_winding_triangles"]:
            raise ValueError("Fix degenerate or reversed triangles before packaging")
    geometry_path = game_dir / "geometry-qa.json"
    if geometry_path.exists():
        geometry = json.loads(geometry_path.read_text())
        if geometry.get("scene_sha256") != validation.get("scene_sha256"):
            raise ValueError("Stale geometry QA: rerun tools/ac_geometry_qa.py")
        if any(v["failed_samples"] for v in geometry["layouts"].values()):
            raise ValueError("Geometry QA has failures: fix the scene before packaging")
    external_path = game_dir / "external-parser-validation.json"
    if external_path.exists():
        external = json.loads(external_path.read_text())
        for result in external["results"]:
            if hashlib.sha256((track / result["file"]).read_bytes()).hexdigest() != result["sha256"]:
                raise ValueError("Stale external reader QA: rerun tools/ac_external_validate.py")
    hashes = {str(p.relative_to(game_dir)).replace("\\", "/"): hashlib.sha256(p.read_bytes()).hexdigest()
              for p in sorted(track.rglob("*")) if p.is_file()}
    write_text(game_dir / "manifest-sha256.json", json.dumps(hashes, indent=2))
    # Refresh the wiring report before archiving, so the ZIP cannot retain a
    # report from an earlier geometry build.
    from ac_package_validate import validate as validate_package
    validate_package(game_dir)
    out = ROOT / "dist"
    out.mkdir(parents=True, exist_ok=True)
    archive = out / f"westlake_yungu_AC_{VERSION}.zip"
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for path in sorted(game_dir.rglob("*")):
            if path.is_file():
                z.write(path, path.relative_to(game_dir))
    write_text(archive.with_suffix(".zip.sha256"), hashlib.sha256(archive.read_bytes()).hexdigest() + "  " + archive.name + "\n")
    return archive


def build(scene_path=ROOT / "model/scene.json", game_dir=ROOT / "game", make_zip=True):
    scene_path, game_dir = Path(scene_path), Path(game_dir)
    scene_bytes = scene_path.read_bytes()
    scene_hash = hashlib.sha256(scene_bytes).hexdigest()
    scene = json.loads(scene_bytes)
    del scene_bytes
    meta = scene.get("metadata", {})
    route_points = meta.get("route")
    if isinstance(route_points, dict):
        route_points = route_points["points"]
    if route_points is None:
        raise ValueError("scene.json requires metadata.route (XYZ route centreline)")
    route = Route(route_points)
    width = float(meta.get("track_width", 12))
    if width < 8:
        raise ValueError("Route narrower than 8m: grid and staging bays need manual placement")
    track = game_dir / "content/tracks" / TRACK_ID
    track.mkdir(parents=True, exist_ok=True)
    for mesh in scene["meshes"]:
        if mesh.get("layout", "shared") not in ("shared", "campus", "freeroam", "circuit"):
            raise ValueError(f"Unknown mesh layout: {mesh.get('layout')}")
    shared = [m for m in scene["meshes"] if m.get("layout", "shared") == "shared"]
    if not any(m["name"].startswith("1ROAD") for m in shared):
        raise ValueError("Shared campus must contain named physical 1ROAD meshes")
    write_kn5(track / "campus.kn5", scene["materials"], shared, base_dir=scene_path.parent)
    reports = [inspect_kn5(track / "campus.kn5")]
    links = {}
    for layout, count in (("freeroam", 1), ("circuit", int(meta.get("pit_count", 12)))):
        layout_route = Route(meta.get("freeroam_route", route_points)) if layout == "freeroam" else route
        layout_dir, ui_dir = track / layout, track / "ui" / layout
        (layout_dir / "data").mkdir(parents=True, exist_ok=True)
        ui_dir.mkdir(parents=True, exist_ok=True)
        meshes = [m for m in scene["meshes"] if m.get("layout") == layout]
        nodes = [n for n in scene.get("dummies", scene.get("nodes", []))
                 if n.get("layout", "shared") in ("shared", layout)]
        existing_names = {n["name"] for n in nodes}
        pit_position = meta.get("pit_position") if layout == "circuit" else None
        pit_heading = meta.get("pit_heading", [-1, 0, 0])
        nodes += [n for n in make_dummies(layout_route, width, count, pit_position, pit_heading,
                  meta.get("pit_nodes") if layout == "circuit" else None, meta.get("timing_distances_m"))
                  if n["name"] not in existing_names]
        write_kn5(track / f"layout_{layout}.kn5", scene["materials"], meshes, nodes,
                  base_dir=scene_path.parent)
        report = inspect_kn5(track / f"layout_{layout}.kn5")
        reports.append(report)
        write_text(track / f"models_{layout}.ini", (
            "[MODEL_0]\nFILE=campus.kn5\nPOSITION=0,0,0\nROTATION=0,0,0\n\n"
            f"[MODEL_1]\nFILE=layout_{layout}.kn5\nPOSITION=0,0,0\nROTATION=0,0,0\n"))
        write_text(layout_dir / "data/surfaces.ini", surfaces_ini(layout == "freeroam"))
        write_text(layout_dir / "data/lighting.ini", "[LIGHTING]\nSUN_PITCH_ANGLE=45\nSUN_HEADING_ANGLE=0\n")
        # Hotlap/race/AI apps are intentionally not advertised before driving validation.
        ui = {"name": f"Westlake Yungu — {'Campus Drive' if layout == 'freeroam' else 'Campus Circuit'}",
              "description": "Reference-based campus reconstruction. Unofficial early build, game untested. "
              "Use Practice with no opponents. AI lines are not supplied. "
              "The circuit is a virtual proposal, not an actual campus racing venue.",
              "tags": ["China", "campus", "circuit" if layout == "circuit" else "freeroam", "work in progress"],
              "geotags": meta.get("geotags", []), "country": "China", "city": "Hangzhou",
              "length": f"{route.length:.0f} m", "width": f"{width:g} m", "pitboxes": str(count),
              "run": "clockwise" if meta.get("clockwise", True) else "anti-clockwise",
              "author": "Westlake Yungu Reconstruction", "version": VERSION,
              "url": "", "year": 2026}
        write_text(ui_dir / "ui_track.json", json.dumps(ui, ensure_ascii=False, indent=2))
        draw_maps(layout_route, width, layout_dir, ui_dir, layout)
        links[layout] = {"select": content_manager_uri(layout), "drive": content_manager_uri(layout, True)}
        for label, uri in links[layout].items():
            write_text(game_dir / f"{label.title()}-{layout.title()}.url", f"[InternetShortcut]\nURL={uri}\n")
    # Optional CSP water upgrade uses the public developer-maintained template.
    # Without CSP, the embedded ksPerPixelNM material remains self-contained.
    water_materials = [m["name"] for m in scene["materials"]
                       if "water" in m["name"].lower() and m.get("normal_texture")]
    if water_materials:
        write_text(track / "extension/ext_config.ini", (
            "; Optional Custom Shaders Patch dynamic water / v0.6.0\n"
            "; Source: ac-custom-shaders-patch/acc-extension-config config/tracks/common/materials_track.ini\n"
            "[INCLUDE]\nINCLUDE=common/materials_track.ini\n\n"
            "[Material_Water]\nMaterials=" + ", ".join(water_materials) + "\n"
            "Type=POND\nUseNormalMapTwice=1\nUseRecommendedTextures=0\n"
            "UseAlphaFromDiffuse=0\nDepthAware=0\nUnevenWaterFix=0.1\n"))
    for report in reports:
        report["file"] = Path(report["file"]).name
    report_data = {"status": "binary_validated_game_untested", "scene_sha256": scene_hash,
                   "route_length_m": route.length,
                   "track_width_m": width, "route_points": route.points.tolist(),
                   "ai_lines_supplied": False, "version": VERSION,
                   "pit_count": int(meta.get("pit_count", 12)),
                   "elevation_range_m": float(np.ptp(route.points[:,1])),
                   "race_relief_enabled": bool(meta.get("race_relief_enabled", False)),
                   "kn5": reports, "content_manager_links": links}
    write_text(game_dir / "validation.json", json.dumps(report_data, indent=2))
    write_text(game_dir / "content-manager-links.json", json.dumps(links, indent=2))
    # Only files in the mod's own folder are installed. No user game configuration is changed.
    hashes = {str(p.relative_to(game_dir)).replace("\\", "/"): hashlib.sha256(p.read_bytes()).hexdigest()
              for p in sorted(track.rglob("*")) if p.is_file()}
    write_text(game_dir / "manifest-sha256.json", json.dumps(hashes, indent=2))
    invalid = [r for r in reports if r["degenerate_triangles"] or r["opposed_winding_triangles"]]
    if invalid:
        names = ", ".join(f"{r['file']}: {r['degenerate_triangles']} degenerate / {r['opposed_winding_triangles']} opposed" for r in invalid)
        raise ValueError("Binary parsed but geometry validation failed: " + names)
    if make_zip:
        package(game_dir)
    print(json.dumps({"track": str(track), "length_m": round(route.length, 2),
                      "triangles": sum(r["triangles"] for r in reports),
                      "game_tested": False}, indent=2))
    return report_data


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scene", nargs="?", type=Path, default=ROOT / "model/scene.json")
    parser.add_argument("--game-dir", type=Path, default=ROOT / "game")
    parser.add_argument("--no-zip", action="store_true")
    parser.add_argument("--package-only", action="store_true", help="Refresh hashes and zip existing files without rebuilding")
    args = parser.parse_args()
    if args.package_only:
        print(package(args.game_dir))
    else:
        build(args.scene, args.game_dir, not args.no_zip)
