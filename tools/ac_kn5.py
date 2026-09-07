"""Small, standalone KN5 v6 writer for the project's world-space mesh interchange.

Binary layout checked against gro-ove/actools AcTools/Kn5File/Kn5Writer.cs
and ExtendedBinaryWriter.cs. This implementation is independently written.
Coordinates are metres, Y up; matrices are DirectX row-major (translation 12:15).
"""
from __future__ import annotations

import math
import struct
from pathlib import Path

import numpy as np
from PIL import Image


IDENTITY = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]


def dds_rgba(image: Image.Image) -> bytes:
    """Legacy A8R8G8B8 DDS with complete mip chain; supported by DX11/AC."""
    image = image.convert("RGBA")
    levels = [image]
    while max(levels[-1].size) > 1:
        w, h = levels[-1].size
        levels.append(levels[-1].resize((max(1, w // 2), max(1, h // 2)), Image.Resampling.LANCZOS))
    w, h = image.size
    header = [124, 0x2100F, h, w, w * 4, 0, len(levels)] + [0] * 11
    header += [32, 0x41, 0, 32, 0x00FF0000, 0x0000FF00, 0x000000FF, 0xFF000000]
    header += [0x401008 if len(levels) > 1 else 0x1000, 0, 0, 0, 0]
    assert len(header) == 31
    return b"DDS " + struct.pack("<31I", *header) + b"".join(i.tobytes("raw", "BGRA") for i in levels)


def material_texture(material: dict, base_dir: Path) -> bytes:
    color = list(material.get("color", [1, 1, 1, 1]))
    if len(color) == 3:
        color.append(1)
    if len(color) != 4 or not all(math.isfinite(v) and 0 <= v <= 1 for v in color):
        raise ValueError(f"Invalid RGBA color for {material.get('name')}: {color}")
    source = material.get("texture")
    if source:
        with Image.open(base_dir / source) as loaded:
            image = loaded.convert("RGBA")
        # glTF baseColorFactor is applied to the image, including alpha.
        if color != [1, 1, 1, 1]:
            pixels = np.asarray(image).astype(np.float32)
            pixels *= np.asarray(color, dtype=np.float32)
            image = Image.fromarray(np.rint(pixels).astype(np.uint8), "RGBA")
    else:
        image = Image.new("RGBA", (4, 4), tuple(round(v * 255) for v in color))
    # glTF ORM stores occlusion in R. AC's standard NM shader has no ORM
    # slot, so only AO is baked into diffuse; roughness is mapped separately.
    orm = material.get("orm_texture")
    if orm:
        with Image.open(base_dir / orm) as loaded:
            ao = np.asarray(loaded.convert("RGB").resize(image.size, Image.Resampling.LANCZOS), dtype=np.float32)[:, :, 0] / 255
        pixels = np.asarray(image, dtype=np.float32).copy()
        strength = float(material.get("occlusion_strength", .65))
        pixels[:, :, :3] *= (1-strength+strength*ao)[:, :, None]
        image = Image.fromarray(np.rint(pixels).astype(np.uint8), "RGBA")
    return dds_rgba(image)


def normal_texture(material: dict, base_dir: Path) -> bytes:
    """Untinted tangent normals; convert glTF/OpenGL Y to DirectX convention."""
    with Image.open(base_dir / material["normal_texture"]) as loaded:
        image = loaded.convert("RGBA")
    pixels = np.asarray(image).copy()
    strength = float(material.get("normal_scale", 1.0))
    if strength != 1.0:
        vector = pixels[:, :, :3].astype(np.float32)/127.5-1
        vector[:, :, :2] *= strength
        vector /= np.maximum(np.linalg.norm(vector,axis=2,keepdims=True),1e-8)
        pixels[:, :, :3] = np.uint8(np.clip(np.rint((vector+1)*127.5),0,255))
    if material.get("normal_convention", "opengl") == "opengl":
        pixels[:, :, 1] = 255 - pixels[:, :, 1]
    image = Image.fromarray(pixels, "RGBA")
    return dds_rgba(image)


def uv_tangents(pos, norm, uv, indices):
    """Area-weighted tangent of increasing U; orthogonal to the mesh normal."""
    tri = indices.reshape(-1, 3)
    e1, e2 = pos[tri[:, 1]]-pos[tri[:, 0]], pos[tri[:, 2]]-pos[tri[:, 0]]
    d1, d2 = uv[tri[:, 1]]-uv[tri[:, 0]], uv[tri[:, 2]]-uv[tri[:, 0]]
    det = d1[:,0]*d2[:,1]-d1[:,1]*d2[:,0]
    valid = np.abs(det)>1e-10
    safe = np.where(valid,det,1)
    face = (e1*d2[:,1,None]-e2*d1[:,1,None])/safe[:,None]
    area = np.linalg.norm(np.cross(e1,e2),axis=1)
    face *= (area*valid)[:,None]
    tangent = np.zeros_like(pos)
    for corner in range(3): np.add.at(tangent,tri[:,corner],face)
    tangent -= norm*np.sum(tangent*norm,axis=1)[:,None]
    fallback = np.linalg.norm(tangent,axis=1)<1e-7
    tangent[fallback] = np.cross([0,1,0],norm[fallback])
    fallback = np.linalg.norm(tangent,axis=1)<1e-7
    tangent[fallback] = np.cross([0,0,1],norm[fallback])
    tangent /= np.linalg.norm(tangent,axis=1)[:,None]
    return tangent


class Writer:
    def __init__(self, handle):
        self.f = handle

    def pack(self, fmt, *values):
        self.f.write(struct.pack("<" + fmt, *values))

    def string(self, value):
        encoded = value.encode("utf-8")
        self.pack("I", len(encoded))
        self.f.write(encoded)

    def node_header(self, kind, name, children=0):
        self.pack("I", kind)
        self.string(name)
        self.pack("IB", children, 1)

    def dummy(self, node, children=0):
        self.node_header(1, node["name"], children)
        matrix = node.get("matrix")
        if matrix is None:
            x, y, z = node.get("position", [0, 0, 0])
            angle = node.get("yaw", 0)
            c, s = math.cos(angle), math.sin(angle)
            matrix = [c, 0, -s, 0, 0, 1, 0, 0, s, 0, c, 0, x, y, z, 1]
        if len(matrix) != 16 or not all(math.isfinite(v) for v in matrix):
            raise ValueError(f"Invalid transform: {node['name']}")
        self.pack("16f", *matrix)

    def material(self, mat, textures):
        self.string(mat["name"])
        alpha = mat.get("alpha_blend", False) or mat.get("alpha_mode")=="BLEND"
        cutout = mat.get("alpha_tested", False) or mat.get("alpha_mode")=="MASK"
        has_normal = "txNormal" in textures
        shader = ("ksPerPixelAT_NM" if has_normal else "ksPerPixelAT") if cutout else (
            "ksPerPixelNM" if has_normal else ("ksPerPixelAlpha" if alpha else "ksPerPixel"))
        self.string(mat.get("shader", shader))
        self.pack("BBI", 2 if cutout else int(alpha), int(cutout), 0)
        roughness = float(mat.get("roughness", .75))
        metallic = float(mat.get("metallic", 0))
        props = {"ksAmbient": 0.32, "ksDiffuse": 0.68,
                 "ksSpecular": .035+.45*(1-roughness)+metallic*.2,
                 "ksSpecularEXP": max(8., min(250., 2/max(.05,roughness)**4-2)),
                 "ksEmissive": 0.0, "ksAlphaRef": float(mat.get("alpha_cutoff", .42)),
                 "fresnelC": .04+metallic*.5, "fresnelEXP": 5., "fresnelMaxLevel": .6,
                 "nmObjectSpace": 0.}
        props.update(mat.get("shader_properties", {}))
        self.pack("I", len(props))
        for name, value in props.items():
            self.string(name)
            self.pack("10f", float(value), *([0.0] * 9))
        self.pack("I", len(textures))
        for slot, (resource, texture_name) in enumerate(textures.items()):
            self.string(resource)
            self.pack("I", slot)
            self.string(texture_name)

    def mesh(self, mesh, material_id):
        pos = np.asarray(mesh["vertices"], dtype=np.float32)
        idx = np.asarray(mesh["indices"], dtype=np.int64).reshape(-1)
        if pos.ndim != 2 or pos.shape[1] != 3 or not len(pos) or len(pos) > 65535:
            raise ValueError(f"Invalid vertex array / KN5 limit for {mesh['name']}: {pos.shape}")
        if not len(idx) or len(idx) % 3 or idx.min() < 0 or idx.max() >= len(pos):
            raise ValueError(f"Invalid triangles for {mesh['name']}")
        norm = mesh.get("normals")
        if norm is None:
            norm = np.zeros_like(pos)
            tri = idx.reshape(-1, 3)
            face = np.cross(pos[tri[:, 1]] - pos[tri[:, 0]], pos[tri[:, 2]] - pos[tri[:, 0]])
            for corner in range(3):
                np.add.at(norm, tri[:, corner], face)
        norm = np.asarray(norm, dtype=np.float32)
        if norm.shape != pos.shape:
            raise ValueError(f"Invalid normals for {mesh['name']}")
        lengths = np.linalg.norm(norm, axis=1)
        if np.any(lengths < 1e-8):
            raise ValueError(f"Zero vertex normal for {mesh['name']}")
        norm = norm / lengths[:, None]
        uv = np.asarray(mesh.get("uvs", mesh.get("uv", np.zeros((len(pos), 2)))), dtype=np.float32)
        if uv.shape != (len(pos), 2):
            raise ValueError(f"Invalid UV array for {mesh['name']}")
        # Input uses glTF's top-left image convention, also used by KN5/DirectX.
        tangent = uv_tangents(pos, norm, uv, idx)
        vertices = np.column_stack((pos, norm, uv, tangent)).astype("<f4")
        if not np.isfinite(vertices).all():
            raise ValueError(f"Non-finite vertex data for {mesh['name']}")
        self.node_header(2, mesh["name"])
        self.pack("BBB", int(mesh.get("cast_shadows", True)), int(mesh.get("visible", True)),
                  int(mesh.get("transparent", False)))
        self.pack("I", len(pos))
        self.f.write(vertices.tobytes())
        self.pack("I", len(idx))
        self.f.write(idx.astype("<u2").tobytes())
        center = (pos.min(axis=0) + pos.max(axis=0)) * 0.5
        radius = float(np.linalg.norm(pos - center, axis=1).max())
        self.pack("IIff4fB", material_id, 0, float(mesh.get("lod_in", 0)),
                  float(mesh.get("lod_out", 12000)), *center, radius,
                  int(mesh.get("renderable", True)))


def write_kn5(path, materials, meshes, dummies=(), base_dir=None):
    """Write a complete KN5 atomically. No Blender, Windows, ksEditor or network needed."""
    path = Path(path)
    base_dir = Path(base_dir or ".")
    # Export only used materials. IDs in scene.json are preserved through a remap.
    used = sorted({int(m["material"]) for m in meshes})
    if any(i < 0 or i >= len(materials) for i in used):
        raise ValueError("Mesh material index is out of range")
    names = [m["name"] for m in meshes] + [d["name"] for d in dummies]
    if len(names) != len(set(names)):
        raise ValueError("Duplicate KN5 node names")
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    try:
        with temp.open("wb") as handle:
            writer = Writer(handle)
            handle.write(b"sc6969")
            writer.pack("II", 6, 0)
            texture_count = sum(1+bool(materials[i].get("normal_texture")) for i in used)
            writer.pack("I", texture_count)
            textures = {}
            for i in used:
                textures[i] = {"txDiffuse": f"m{i:04d}.dds"}
                if materials[i].get("normal_texture"):
                    textures[i]["txNormal"] = f"m{i:04d}_normal.dds"
                for resource, name in textures[i].items():
                    data = (normal_texture if resource=="txNormal" else material_texture)(materials[i], base_dir)
                    writer.pack("I", 1)
                    writer.string(name)
                    writer.pack("I", len(data))
                    handle.write(data)
            writer.pack("I", len(used))
            for i in used:
                writer.material(materials[i], textures[i])
            writer.dummy({"name": "WESTLAKE_ROOT"}, len(meshes) + len(dummies))
            remap = {old: new for new, old in enumerate(used)}
            for mesh in meshes:
                writer.mesh(mesh, remap[int(mesh["material"])])
            for node in dummies:
                writer.dummy(node)
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)
    return path
