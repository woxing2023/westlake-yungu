"""Verify the final AC archive, embedded manifest and frozen-scene QA hashes."""
import argparse
import hashlib
import json
import zipfile
from pathlib import Path

from ac_build import ROOT, VERSION


def validate(archive, output):
    archive = Path(archive)
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    sidecar = archive.with_suffix(".zip.sha256")
    if sidecar.read_text().split()[0] != digest:
        raise ValueError("Archive SHA-256 sidecar does not match")
    scene_hash = hashlib.sha256((ROOT / "model/scene.json").read_bytes()).hexdigest()
    with zipfile.ZipFile(archive) as zipped:
        bad = zipped.testzip()
        if bad is not None:
            raise ValueError(f"ZIP CRC failure: {bad}")
        names = zipped.namelist()
        if len(names) != len(set(names)):
            raise ValueError("Duplicate paths in archive")
        manifest = json.loads(zipped.read("manifest-sha256.json"))
        content_names = {n for n in names if n.startswith("content/tracks/westlake_yungu/") and not n.endswith("/")}
        if content_names != set(manifest):
            raise ValueError("Manifest does not cover exactly the packaged track content")
        for name, expected in manifest.items():
            if hashlib.sha256(zipped.read(name)).hexdigest() != expected:
                raise ValueError(f"Packaged content hash mismatch: {name}")
        for name in ("package-validation.json", "external-parser-validation.json",
                     "geometry-qa.json", "validation.json"):
            if zipped.read(name) != (ROOT / "game" / name).read_bytes():
                raise ValueError(f"Stale packaged report: {name}")
        for name in ("validation.json", "geometry-qa.json"):
            if json.loads(zipped.read(name))["scene_sha256"] != scene_hash:
                raise ValueError(f"Packaged {name} does not refer to current scene")
        external = json.loads(zipped.read("external-parser-validation.json"))
        for result in external["results"]:
            name = "content/tracks/westlake_yungu/" + result["file"]
            if manifest[name] != result["sha256"] or not result["counts_match"]:
                raise ValueError(f"Stale independent reader report: {name}")
    replica_path = ROOT / "references/v3/replica_geometry_audit.json"
    if replica_path.exists() and VERSION.startswith(("0.3.","0.4.","0.5.","0.6.")):
        replica = json.loads(replica_path.read_text())
        if not replica['pass'] or replica['scene_sha256'] != scene_hash:
            raise ValueError('Stale or failed v3 replica geometry audit')
    if VERSION.startswith(('0.4.','0.5.','0.6.')):
        detail=json.loads((ROOT/'references/v4/detail_geometry_audit.json').read_text())
        if not detail['pass'] or detail['scene_sha256']!=scene_hash:
            raise ValueError('Stale or failed v4 detail geometry audit')
    for name in ("plan_route_audit.json", "visual_obstructions.json"):
        report = json.loads((ROOT / "references/v2/route" / name).read_text())
        if report["scene_sha256"] != scene_hash:
            raise ValueError(f"Stale final route QA: {name}")
        if name == "plan_route_audit.json":
            if (report["scene_route_matches_design"] is not True or
                    any(report[key] for key in ("actual_road_mesh_lawn_overlaps", "core_lawn_overlaps", "current_mesh_footprint_overlaps"))):
                raise ValueError("Unresolved geometry failure in final route/plan QA")
        elif any(layout[key] for layout in report["layouts"].values()
                 for key in ("opaque_visual_obstructions", "thin_rail_net_crossings")):
            raise ValueError("Unresolved visual road obstruction")
    report = {"archive": str(archive.relative_to(ROOT)), "bytes": archive.stat().st_size,
              "files": len(names), "checked_content_hashes": len(manifest),
              "crc_ok": True, "manifest_ok": True, "scene_qa_hashes_match": True,
              "scene_sha256": scene_hash, "game_tested": False, "sha256": digest}
    Path(output).write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path, nargs="?",
                        default=ROOT / "dist" / f"westlake_yungu_AC_{VERSION}.zip")
    parser.add_argument("--output", type=Path,
                        default=ROOT / "references/v2/route/package_archive_qa.json")
    args = parser.parse_args()
    validate(args.archive.resolve(), args.output)
