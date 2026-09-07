"""Read a KN5 from bytes and audit boundaries, textures, geometry and AC objects.

This reader deliberately does not import the writer. Parsing checks are not a
substitute for driving the track in Assetto Corsa on Windows.
"""
from __future__ import annotations

import argparse
import io
import json
import math
import re
import struct
from pathlib import Path

import numpy as np
from PIL import Image


class Reader:
    def __init__(self, data):
        self.data = memoryview(data)
        self.offset = 0

    def take(self, size):
        end = self.offset + size
        if size < 0 or end > len(self.data):
            raise ValueError(f"Truncated KN5 at byte {self.offset}: requested {size}")
        result = self.data[self.offset:end]
        self.offset = end
        return result

    def unpack(self, fmt):
        return struct.unpack("<" + fmt, self.take(struct.calcsize("<" + fmt)))

    def uint(self):
        return self.unpack("I")[0]

    def string(self):
        length = self.uint()
        if length > 1024 * 1024:
            raise ValueError("Implausible KN5 string length")
        return bytes(self.take(length)).decode("utf-8")


def inspect_kn5(path: Path | str):
    path = Path(path)
    reader = Reader(path.read_bytes())
    if bytes(reader.take(6)) != b"sc6969":
        raise ValueError("Missing KN5 magic")
    version = reader.uint()
    if version not in (5, 6):
        raise ValueError(f"Unsupported KN5 version: {version}")
    if version > 5:
        reader.uint()
    textures = {}
    for _ in range(reader.uint()):
        active = reader.uint()
        name = reader.string()
        raw = bytes(reader.take(reader.uint()))
        if active not in (0, 1) or name in textures:
            raise ValueError(f"Invalid / duplicate texture: {name}")
        with Image.open(io.BytesIO(raw)) as image:
            image.load()
            textures[name] = {"width": image.width, "height": image.height,
                              "format": image.format, "bytes": len(raw),
                              "alpha_range": list(image.convert("RGBA").getchannel("A").getextrema())}
        if raw[:4] == b"DDS ":
            header = struct.unpack("<31I", raw[4:128])
            h, w, count = header[2], header[3], max(header[6], 1)
            expected = 128
            for _ in range(count):
                expected += w * h * 4
                w, h = max(1, w // 2), max(1, h // 2)
            if len(raw) != expected:
                raise ValueError(f"Incomplete DDS mipmaps: {name}")
    materials = []
    for _ in range(reader.uint()):
        material = {"name": reader.string(), "shader": reader.string()}
        blend, alpha, depth = reader.unpack("BBI")
        if blend > 2 or alpha > 1 or depth > 2:
            raise ValueError(f"Bad material flags: {material['name']}")
        props = {}
        for _ in range(reader.uint()):
            prop_name = reader.string()
            values = reader.unpack("10f")
            if not all(math.isfinite(v) for v in values):
                raise ValueError("Non-finite material property")
            props[prop_name] = values[0]
        mappings = []
        for _ in range(reader.uint()):
            channel, slot, texture = reader.string(), reader.uint(), reader.string()
            if texture not in textures:
                raise ValueError(f"Unresolved texture: {texture}")
            mappings.append({"channel": channel, "slot": slot, "texture": texture})
        material.update(properties=props, textures=mappings, blend_mode=blend, alpha_tested=bool(alpha))
        materials.append(material)
    meshes, dummies, names = [], [], set()

    def node(depth=0):
        if depth > 100:
            raise ValueError("Excessive KN5 hierarchy depth")
        kind, name = reader.uint(), reader.string()
        children, active = reader.unpack("IB")
        if name in names or active > 1:
            raise ValueError(f"Duplicate / invalid node: {name}")
        names.add(name)
        if kind == 1:
            matrix = reader.unpack("16f")
            if not all(math.isfinite(v) for v in matrix):
                raise ValueError(f"Non-finite transform: {name}")
            dummies.append({"name": name, "position": list(matrix[12:15]), "matrix": list(matrix)})
        elif kind == 2:
            flags = reader.unpack("BBB")
            if max(flags) > 1:
                raise ValueError(f"Invalid visibility flags: {name}")
            count = reader.uint()
            if not 0 < count <= 65535:
                raise ValueError(f"Bad vertex count: {name}")
            vertices = np.frombuffer(reader.take(count * 44), dtype="<f4").reshape(count, 11)
            if not np.isfinite(vertices).all():
                raise ValueError(f"Non-finite vertex data: {name}")
            norms = np.linalg.norm(vertices[:, 3:6], axis=1)
            if np.any(np.abs(norms - 1) > 0.01):
                raise ValueError(f"Non-unit normals: {name}")
            tangents = vertices[:, 8:11]
            if np.any(np.abs(np.linalg.norm(tangents,axis=1)-1)>.01):
                raise ValueError(f"Non-unit tangent: {name}")
            if np.any(np.abs(np.sum(tangents*vertices[:,3:6],axis=1))>.01):
                raise ValueError(f"Non-orthogonal tangent: {name}")
            index_count = reader.uint()
            indices = np.frombuffer(reader.take(index_count * 2), dtype="<u2")
            if index_count == 0 or index_count % 3 or indices.max() >= count:
                raise ValueError(f"Invalid mesh indices: {name}")
            material, layer, lod_in, lod_out, cx, cy, cz, radius, renderable = reader.unpack("IIff4fB")
            if material >= len(materials) or lod_out <= lod_in or radius < 0 or renderable > 1:
                raise ValueError(f"Invalid mesh footer: {name}")
            pos = vertices[:, :3]
            if np.max(np.linalg.norm(pos - [cx, cy, cz], axis=1)) > radius + 0.005:
                raise ValueError(f"Bounding sphere excludes vertices: {name}")
            tris = indices.reshape(-1, 3)
            face_norms = np.cross(pos[tris[:, 1]] - pos[tris[:, 0]], pos[tris[:, 2]] - pos[tris[:, 0]])
            area2 = np.linalg.norm(face_norms, axis=1)
            degenerate = int(np.count_nonzero(area2 < 1e-8))
            agreement = np.sum(face_norms * vertices[tris[:, 0], 3:6], axis=1)
            backwards = int(np.count_nonzero(agreement < -1e-5))
            surface = re.match(r"^\d+([A-Z]+)", name)
            meshes.append({"name": name, "vertices": count, "triangles": index_count // 3,
                           "material": material, "surface": surface[1] if surface else None,
                           "degenerate_triangles": degenerate, "opposed_winding_triangles": backwards,
                           "bounds": [pos.min(axis=0).tolist(), pos.max(axis=0).tolist()]})
            if children:
                raise ValueError(f"Mesh has unexpected children: {name}")
        else:
            raise ValueError(f"Unsupported node class {kind}: {name}")
        for _ in range(children):
            node(depth + 1)

    node()
    if reader.offset != len(reader.data):
        raise ValueError(f"Unparsed trailing bytes: {len(reader.data) - reader.offset}")
    return {"file": str(path), "version": version, "bytes": len(reader.data),
            "mesh_count": len(meshes), "vertices": sum(m["vertices"] for m in meshes),
            "triangles": sum(m["triangles"] for m in meshes),
            "degenerate_triangles": sum(m["degenerate_triangles"] for m in meshes),
            "opposed_winding_triangles": sum(m["opposed_winding_triangles"] for m in meshes),
            "textures": textures, "materials": materials, "meshes": meshes, "dummies": dummies,
            "game_tested": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kn5", nargs="+", type=Path)
    parser.add_argument("--json", type=Path)
    args = parser.parse_args()
    reports = [inspect_kn5(path) for path in args.kn5]
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(reports, indent=2), encoding="utf-8")
    for report in reports:
        print(f"{report['file']}: {report['mesh_count']} meshes, {report['vertices']:,} vertices, "
              f"{report['triangles']:,} triangles; {report['degenerate_triangles']} degenerate, "
              f"{report['opposed_winding_triangles']} opposed winding. Binary valid; game untested.")


if __name__ == "__main__":
    main()
