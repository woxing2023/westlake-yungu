"""Cross-check package counts with an inspected, hash-pinned external KN5 parser.

Download/inspect convert.py from MarvinSt/kn5-obj-converter separately and pass
its path. The source is not vendored and this tool never downloads/executes code
implicitly. Output texture extraction is confined to a temporary directory.
"""
import argparse
import hashlib
import importlib.util
import json
import tempfile
from pathlib import Path


SOURCE_URL = "https://github.com/MarvinSt/kn5-obj-converter/blob/5de5ccdb0a7ade3a8dac8583d4558397b3045b14/convert.py"
SOURCE_SHA256 = "e66ceabed48732ed8c71b1792cbf5e69655d308adb5436c70d28e48c8bd2f36b"


def cross_check(parser_file, game_dir):
    parser_file, game_dir = Path(parser_file), Path(game_dir)
    if hashlib.sha256(parser_file.read_bytes()).hexdigest() != SOURCE_SHA256:
        raise ValueError("Parser checksum does not match the reviewed version")
    spec = importlib.util.spec_from_file_location("external_kn5_reader", parser_file)
    parser = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(parser)
    native = json.loads((game_dir / "validation.json").read_text())
    results = []
    with tempfile.TemporaryDirectory(prefix="westlake-kn5-crosscheck-") as directory:
        for expected in native["kn5"]:
            path = game_dir / "content/tracks/westlake_yungu" / Path(expected["file"]).name
            # Upstream overwrites its local 'textures' list with a count; ignore
            # that returned field. Materials and nodes parse without modification.
            _, materials, nodes = parser.read_kn5(str(path), str(Path(directory) / path.stem))
            counts = {"materials": len(materials), "nodes": len(nodes),
                      "vertices": sum(n.vertexCount for n in nodes),
                      "triangles": sum(len(n.indices) // 3 for n in nodes)}
            if (counts["materials"] != len(expected["materials"]) or
                counts["nodes"] != len(expected["dummies"]) + expected["mesh_count"] or
                counts["vertices"] != expected["vertices"] or counts["triangles"] != expected["triangles"]):
                raise ValueError(f"External reader count mismatch for {path.name}")
            results.append({"file": path.name, "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                            "counts_match": True, **counts})
    report = {"parser_source": SOURCE_URL, "parser_sha256": SOURCE_SHA256,
              "parser_modified": False, "game_tested": False, "results": results}
    (game_dir / "external-parser-validation.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--parser", required=True, type=Path)
    args.add_argument("--game-dir", type=Path, default=Path(__file__).resolve().parents[1] / "game")
    options = args.parse_args()
    cross_check(options.parser, options.game_dir)
