"""Audit AC layout wiring, surface keys, spawn counts and generated file hashes."""
import argparse
import configparser
import hashlib
import json
from pathlib import Path
import numpy as np


def validate(game_dir):
    game_dir = Path(game_dir)
    track = game_dir / "content/tracks/westlake_yungu"
    report = json.loads((game_dir / "validation.json").read_text())
    by_name = {Path(r["file"]).name: r for r in report["kn5"]}
    checked = {}
    for layout, expected_pits in (("freeroam", 1), ("circuit", int(report.get("pit_count", 12)))):
        models = configparser.ConfigParser()
        models.read(track / f"models_{layout}.ini")
        files = [models[s]["FILE"] for s in models.sections()]
        if files != ["campus.kn5", f"layout_{layout}.kn5"]:
            raise ValueError(f"Incorrect shared/layout model wiring: {layout}")
        if any(not (track / f).is_file() for f in files):
            raise ValueError(f"Missing KN5 for {layout}")
        meshes = [m for f in files for m in by_name[f]["meshes"]]
        nodes = [d for f in files for d in by_name[f]["dummies"] if d["name"].startswith("AC_")]
        names = {d["name"] for d in nodes}
        if len(names) != len(nodes):
            raise ValueError(f"Duplicate AC node name in loaded layout: {layout}")
        for prefix in ("AC_START_", "AC_PIT_"):
            actual = {n for n in names if n.startswith(prefix)}
            expected = {prefix + str(i) for i in range(expected_pits)}
            if actual != expected:
                raise ValueError(f"Unexpected {prefix} objects in {layout}")
        for index in range(3):
            if not {f"AC_TIME_{index}_L", f"AC_TIME_{index}_R"} <= names:
                raise ValueError(f"Missing timing gate {index}: {layout}")
            left = next(d for d in nodes if d["name"] == f"AC_TIME_{index}_L")
            right = next(d for d in nodes if d["name"] == f"AC_TIME_{index}_R")
            forward = np.asarray(left["matrix"][8:11])
            towards_left = np.asarray(left["position"]) - np.asarray(right["position"])
            if np.cross(forward, towards_left)[1] <= 0:
                raise ValueError(f"Timing gate L/R reversed relative to route direction: {layout}:{index}")
        surfaces = configparser.ConfigParser()
        surfaces.read(track / layout / "data/surfaces.ini")
        keys = {surfaces[section]["KEY"] for section in surfaces.sections()}
        physical = {m["surface"] for m in meshes if m["surface"]}
        if physical - keys:
            raise ValueError(f"Unconfigured physical surfaces: {physical - keys}")
        ui = json.loads((track / "ui" / layout / "ui_track.json").read_text())
        if int(ui["pitboxes"]) != expected_pits:
            raise ValueError(f"UI pitbox count mismatch: {layout}")
        if layout == "freeroam" and any("RACE_" in m["name"] for m in meshes):
            raise ValueError("Race furniture leaked into freeroam layout")
        if list((track / layout).glob("ai/*.ai")):
            raise ValueError("Unexpected AI files: this package has no validated AI recordings")
        for image in (track / layout / "map.png", track / "ui" / layout / "preview.png",
                      track / "ui" / layout / "outline.png"):
            if not image.is_file():
                raise ValueError(f"Missing UI/map image: {image}")
        checked[layout] = {"models": files, "meshes": len(meshes), "pits": expected_pits,
                           "ac_dummies": len(names), "physical_surfaces": sorted(physical)}
    manifest = json.loads((game_dir / "manifest-sha256.json").read_text())
    for name, expected in manifest.items():
        if hashlib.sha256((game_dir / name).read_bytes()).hexdigest() != expected:
            raise ValueError(f"Stale/mismatched manifest: {name}")
    result = {"status": "package_wiring_validated", "game_tested": False,
              "manifest_files": len(manifest), "layouts": checked}
    (game_dir / "package-validation.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--game-dir", type=Path, default=Path(__file__).resolve().parents[1] / "game")
    args = parser.parse_args()
    validate(args.game_dir)
