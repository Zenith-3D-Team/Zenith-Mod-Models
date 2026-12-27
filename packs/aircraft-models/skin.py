"""PBR surfaces for this pack's models: unwraps a model, paints its base colour, roughness, metal,
occlusion and normal pictures by formulas over the model's own shape, and writes the textured .glb.

Every pixel is worked out in numpy from its place on the model: noise, distances to panel lines and
rivets, height, facing and occlusion. No picture is read. The unwrapping, packing and rasterising are
Zenith's own (tools/models/bake_pbr.py); a model comes out as one textured material, plus one a glow.
"""
import math
import os

import numpy as np

import bake_pbr as bp
import noblender


def lin(hex_colour):
    """An sRGB hex colour as linear values."""
    c = np.array([int(hex_colour[i:i + 2], 16) / 255.0 for i in (0, 2, 4)])
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4).astype(np.float32)


def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


class Surface:
    """The painted pixels of a model, one row each: `x`, `y` (north), `z` (up) in tiles, the normal
    `nx, ny, nz`, `ao`, `edge` (1 on narrow bevels) and `piece` (a random value per solid), and what is
    painted on them: `col` (linear), `rough`, `metal` and `h` (the height of the relief, tiles)."""

    def __init__(self, pos, nrm, ao, edge, piece, mats, names):
        self.x, self.y, self.z = pos[:, 0], -pos[:, 2], pos[:, 1]
        self.nx, self.ny, self.nz = nrm[:, 0], -nrm[:, 2], nrm[:, 1]
        self.p = np.stack([self.x, self.y, self.z], axis=1).astype(np.float32)
        self.ao, self.edge, self.piece = ao, edge, piece
        self.mats, self.names = mats, names
        n = len(self.x)
        self.col = np.full((n, 3), 0.3, np.float32)
        self.rough = np.full(n, 0.6, np.float32)
        self.metal = np.zeros(n, np.float32)
        self.h = np.zeros(n, np.float32)
        self.seed = (piece * 37.0).astype(np.float32)

    def mat(self, *names):
        """1 where the solid was built with one of these materials."""
        ids = [i for i, n in enumerate(self.names) if n in names]
        return np.isin(self.mats, ids).astype(np.float32)

    def noise(self, scale, seed=0.0, fine=False):
        """Smooth noise 0-1. `scale`: cells a tile, a number or (x, y, z)."""
        q = self.p * np.asarray(scale, np.float32) + np.float32(seed * 7.31) + self.seed[:, None]
        return bp.fbm3(q.astype(np.float32)) if not fine else bp.vnoise3(q.astype(np.float32))

    def paint(self, mask, colour=None, rough=None, metal=None):
        """Lays a coat over the surface, `mask` 0-1 thick."""
        m = np.clip(mask, 0.0, 1.0).astype(np.float32)
        if colour is not None:
            c = lin(colour) if isinstance(colour, str) else colour
            self.col = self.col * (1.0 - m)[:, None] + c * m[:, None]
        if rough is not None:
            self.rough = self.rough * (1.0 - m) + rough * m
        if metal is not None:
            self.metal = self.metal * (1.0 - m) + metal * m

    def shade(self, factor):
        self.col = self.col * np.asarray(factor, np.float32)[:, None]

    def groove(self, dist, width=0.012, depth=0.006, mask=1.0, dark=0.72):
        """A panel line where `dist` (tiles) is 0: cut in, dirty inside, its lip rubbed bright."""
        cut = (1.0 - step(width * 0.45, width, np.abs(dist))) * mask
        lip = np.exp(-((np.abs(dist) - width * 1.5) / (width * 0.6)) ** 2) * mask
        self.h -= cut * depth
        self.shade(1.0 - dark * cut)
        self.shade(1.0 + 0.16 * lip * step(0.45, 0.7, self.noise(9.0, 3)))
        self.rough = np.clip(self.rough + 0.15 * cut, 0.0, 1.0)
        self.metal = self.metal * (1.0 - 0.8 * cut)

    def rivets(self, dist, along, offset=0.03, pitch=0.075, radius=0.0085, mask=1.0, depth=0.004):
        """A row of rivets `offset` beside a line, `along` measured down it."""
        a = (along / pitch - np.floor(along / pitch) - 0.5) * pitch
        r = np.sqrt(a * a + (np.abs(dist) - offset) ** 2)
        head = (1.0 - step(radius * 0.55, radius, r)) * mask
        rim = np.exp(-((r - radius * 1.35) / (radius * 0.45)) ** 2) * mask
        self.h += head * depth
        self.shade((1.0 + 0.22 * head) * (1.0 - 0.32 * rim))

    def wear(self, mask, colour="8b8a86", rough=0.38, metal=0.85, amount=1.0, scale=16.0):
        """Paint chipped off to bare metal where `mask` is high, broken up by noise."""
        n = self.noise(scale, 11) * 0.65 + self.noise(scale * 2.7, 12, True) * 0.35
        chip = step(0.62, 0.70, n * 0.72 + np.clip(mask, 0, 1) * 0.36) * amount * step(0.02, 0.25, mask)
        self.paint(chip, colour, rough, metal)
        self.h -= chip * 0.0015
        return chip

    def rust(self, mask, dark="3d1f12", light="7d3d18"):
        """Rust: dark and matt, orange at its thin edges."""
        n = self.noise(13.0, 21)
        m = np.clip(mask, 0.0, 1.0) * (0.55 + 0.75 * n)
        c = lin(dark) * (1.0 - n)[:, None] + lin(light) * n[:, None] * 1.1
        self.paint(m, c, 0.92, 0.08)
        self.h += np.clip(m, 0, 1) * (self.noise(40.0, 22, True) - 0.5) * 0.004

    def grime(self, amount=0.7, colour="14110d"):
        """Dirt where the light does not reach, and soaked into the whole surface unevenly."""
        occ = step(0.25, 0.95, 1.0 - self.ao)
        n = self.noise(4.0, 31)
        self.paint(amount * np.clip(occ * (0.55 + 0.6 * n), 0.0, 0.85), colour, 0.93, 0.0)

    def finish(self, grain=0.10, bump=0.0009):
        """The surface's fine grain, everywhere."""
        f = self.noise(38.0, 41, True) - 0.5
        m = self.noise(7.0, 42) - 0.5
        self.shade(1.0 + grain * (f * 1.2 + m * 1.4))
        self.rough = np.clip(self.rough + 0.10 * f + 0.14 * m, 0.08, 1.0)
        self.h += f * bump


def polyline(px, py, points):
    """(distance to an open line, distance along it) for points in a plane."""
    best = np.full(len(px), 1e9, np.float32)
    along = np.zeros(len(px), np.float32)
    done = 0.0
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        dx, dy = x1 - x0, y1 - y0
        length = math.hypot(dx, dy)
        t = np.clip(((px - x0) * dx + (py - y0) * dy) / (length * length), 0.0, 1.0)
        d = np.hypot(px - x0 - t * dx, py - y0 - t * dy)
        near = d < best
        best = np.where(near, d, best)
        along = np.where(near, done + t * length, along)
        done += length
    return best, along


def _unwrap(pos, tris):
    """Charts of a mesh as (triangles, u, v). Faces a chart sees at a grazing angle get charts of their own:
    squeezed into a pixel's width, their rivets would come out as dashes."""
    out = []
    for last in (False, False, False, True):
        rest = []
        for comp, _, u, v in bp.extract_charts_adaptive(pos, tris.ravel(), np.zeros(len(tris), np.int32)):
            t = tris[comp]
            n = np.cross(pos[t[:, 1]] - pos[t[:, 0]], pos[t[:, 2]] - pos[t[:, 0]])
            # The direction the chart looks along, from how its (u, v) lie on the model.
            facing = n.sum(axis=0) / max(float(np.linalg.norm(n.sum(axis=0))), 1e-12)
            seen = (n @ facing) / np.maximum(np.linalg.norm(n, axis=1), 1e-12) >= 0.5
            if last or not seen.any():
                seen[:] = True
            out.append((t[seen], u, v))
            rest.append(t[~seen])
        tris = np.concatenate(rest) if rest else tris[:0]
        if not len(tris):
            break
    return out


def _normals(h, charts, density):
    """The relief `h` (tiles) as a tangent-space normal picture (OpenGL, green up)."""
    valid = charts >= 0

    def slope(axis):
        fwd, back = np.roll(h, -1, axis), np.roll(h, 1, axis)
        ok_f = valid & (np.roll(charts, -1, axis) == charts)
        ok_b = valid & (np.roll(charts, 1, axis) == charts)
        total = np.where(ok_f, fwd - h, 0.0) + np.where(ok_b, h - back, 0.0)
        return total / np.maximum(ok_f.astype(np.float32) + ok_b, 1.0) * density

    nx, ny = -slope(1), slope(0)
    limit = np.maximum(np.hypot(nx, ny) / 1.4, 1.0)  # no steeper than about 55 degrees
    nx, ny = nx / limit, ny / limit
    n = 1.0 / np.sqrt(nx * nx + ny * ny + 1.0)
    return np.stack([nx * n * 0.5 + 0.5, ny * n * 0.5 + 0.5, n * 0.5 + 0.5], axis=-1)


def write(parts, path, painter, size=1024, glows=None, under=0.6, also=None, quality=88):
    """Exports `parts` to `path`, unwrapped and painted by `painter(Surface)`.

    glows: {material: (emissive hex, strength, lit_only)}: these keep a material of their own.
    lit_only: dark while off; else its paint shows when it does not glow.
    under: how much of the detail faces pointing down get.
    also: {other path: names of the parts it leaves out}."""
    glows = glows or {}
    noblender.export(parts, path)
    doc, blob = bp.read_glb(path)
    xforms = bp.collect_node_transforms(doc)
    names = [m["name"] for m in doc["materials"]]
    charts, records = [], []
    for ni, node in enumerate(doc["nodes"]):
        move = xforms[ni][0][:3, 3]
        for prim in doc["meshes"][node["mesh"]]["primitives"]:
            a = prim["attributes"]
            pos = bp.read_accessor(doc, blob, a["POSITION"]).astype(np.float32)
            records.append({"node": ni, "mat": prim["material"], "local": pos, "pos": (pos + move).astype(np.float32),
                            "nrm": bp.read_accessor(doc, blob, a["NORMAL"]), "ao": bp.read_accessor(doc, blob, a["COLOR_0"]),
                            "edge": bp.read_accessor(doc, blob, a["TEXCOORD_1"]),
                            "idx": bp.read_accessor(doc, blob, prim["indices"]).astype(np.int32).ravel()})
    for r in records:
        tris = r["idx"].reshape(-1, 3)
        for t, u, v in _unwrap(r["pos"], tris):
            q = r["pos"][t]
            n = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]).sum(axis=0)
            k = under if n[1] < -0.6 * np.linalg.norm(n) else 1.0
            u, v = u * k, v * k
            charts.append({"rec": r, "tris": t, "u": u, "v": v, "k": k, "u0": float(u[t].min()), "u1": float(u[t].max()),
                           "v0": float(v[t].min()), "v1": float(v[t].max())})
    bp.pack_charts(charts, size, margin_px=2.5)

    cols = {k: [] for k in ("uv_px", "pos_m", "norm_m", "color", "edge", "part_rgba", "chart_id", "mat_id")}
    groups = {}
    for ci, c in enumerate(charts):
        r, t = c["rec"], c["tris"]
        uv = np.stack([(c["u"] - c["u0"]) * c["scale"] + c["px_x"], (c["v"] - c["v0"]) * c["scale"] + c["px_y"]], axis=1)
        uv = uv.astype(np.float32)
        cols["uv_px"].append(uv[t])
        cols["pos_m"].append(r["pos"][t])
        cols["norm_m"].append(r["nrm"][t])
        cols["color"].append(r["ao"][t])
        cols["edge"].append(r["edge"][t])
        cols["part_rgba"].append(np.zeros((len(t), 3, 4), np.float32))
        cols["chart_id"].append(np.full(len(t), ci, np.int32))
        cols["mat_id"].append(np.full(len(t), r["mat"], np.int32))
        name = names[r["mat"]]
        g = groups.setdefault((r["node"], name if name in glows else ""), {"pos": [], "nrm": [], "uv": [], "idx": [], "n": 0})
        used, inv = np.unique(t.ravel(), return_inverse=True)
        g["pos"].append(r["local"][used])
        g["nrm"].append(r["nrm"][used])
        g["uv"].append(uv[used] / size)
        g["idx"].append(inv.ravel() + g["n"])
        g["n"] += len(used)
    tris = {k: np.concatenate(v) for k, v in cols.items()}
    chart, mats, pos, nrm, col, edge, _ = bp.rasterize_charts(size, tris)
    ys, xs = np.nonzero(chart >= 0)
    n = nrm[ys, xs]
    n = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-6)
    s = Surface(pos[ys, xs], n, np.clip(col[ys, xs, 3], 0, 1), np.clip(edge[ys, xs, 0], 0, 1), edge[ys, xs, 1],
                mats[ys, xs], names)
    painter(s)

    valid = chart >= 0
    density = np.array([c["scale"] * c["k"] for c in charts], np.float32)
    albedo, orm, height, dens = (np.zeros((size, size, 3), np.float32), np.zeros((size, size, 3), np.float32),
                                 np.zeros((size, size), np.float32), np.ones((size, size), np.float32))
    albedo[ys, xs] = bp.linear_to_srgb(np.clip(s.col, 0.004, 0.95))
    # Occlusion again lightly in the colour: the game's sun would otherwise flatten the crevices.
    albedo[ys, xs] *= (0.72 + 0.28 * s.ao)[:, None]
    orm[ys, xs] = np.stack([np.clip(s.ao, 0.12, 1), np.clip(s.rough, 0.06, 1), np.clip(s.metal, 0, 1)], axis=1)
    height[ys, xs] = s.h
    dens[ys, xs] = density[chart[ys, xs]]
    normal = _normals(height, chart, dens)
    pictures = []
    for picture, rest in ((albedo, albedo[valid].mean(axis=0)), (orm, orm[valid].mean(axis=0)),
                          (normal, np.array([0.5, 0.5, 1.0], np.float32))):
        picture = np.where(valid[..., None], picture, rest)
        out = bp.dilate_atlas(picture, valid, passes=6)
        pictures.append(np.clip(np.round(out * 255.0), 0, 255).astype(np.uint8))
    encoded = [bp.encode_image(pictures[0], "image/jpeg", quality), bp.encode_image(pictures[1], "image/jpeg", quality - 4),
               bp.encode_image(pictures[2], "image/jpeg", quality + 2)]

    for target, left_out in [(path, ())] + list((also or {}).items()):
        _save(target, doc, groups, glows, encoded, set(left_out))
    return {"triangles": sum(len(r["idx"]) // 3 for r in records), "charts": len(charts),
            "pixels_a_tile": round(float(charts[0]["scale"])), "bytes": os.path.getsize(path)}


def _save(path, doc, groups, glows, encoded, left_out):
    bb = bp.BinBuilder()
    images = [{"bufferView": bb.add_view(e), "mimeType": "image/jpeg"} for e in encoded]
    materials, index, nodes, meshes = [], {}, [], []
    emits = False
    for ni, node in enumerate(doc["nodes"]):
        if node["name"].split(".")[0] in left_out:
            continue
        prims = []
        for (owner, glow), g in groups.items():
            if owner != ni:
                continue
            if glow not in index:
                m = {"name": glow or "painted_metal", "doubleSided": False,
                     "pbrMetallicRoughness": {"baseColorTexture": {"index": 0}, "metallicRoughnessTexture": {"index": 1},
                                              "metallicFactor": 1.0, "roughnessFactor": 1.0},
                     "occlusionTexture": {"index": 1}, "normalTexture": {"index": 2}}
                if glow:
                    colour, strength, lit_only = glows[glow]
                    m["emissiveFactor"] = [float(v) for v in lin(colour)]
                    m["extensions"] = {"KHR_materials_emissive_strength": {"emissiveStrength": strength}}
                    emits = True
                    if not lit_only:
                        m["emissiveTexture"] = {"index": 0}
                index[glow] = len(materials)
                materials.append(m)
            idx = np.concatenate(g["idx"])
            idx = idx.astype(np.uint16 if g["n"] <= 65535 else np.uint32)
            prims.append({"attributes": {
                "POSITION": bb.add_accessor(np.concatenate(g["pos"]).astype(np.float32), "VEC3", with_minmax=True),
                "NORMAL": bb.add_accessor(np.concatenate(g["nrm"]).astype(np.float32), "VEC3"),
                "TEXCOORD_0": bb.add_accessor(np.concatenate(g["uv"]).astype(np.float32), "VEC2")},
                "indices": bb.add_accessor(idx, "SCALAR", target=34963), "material": index[glow]})
        meshes.append({"name": node["name"], "primitives": prims})
        nodes.append({**node, "mesh": len(meshes) - 1})
    out = {"asset": {"version": "2.0", "generator": "generate.py (Zenith model tools)"}, "scene": 0,
           "scenes": [{"nodes": list(range(len(nodes)))}], "nodes": nodes, "meshes": meshes, "materials": materials,
           "samplers": [dict(bp.SAMPLER_PRESETS["linear"])], "images": images,
           "textures": [{"source": i, "sampler": 0} for i in range(len(images))],
           "buffers": [{"byteLength": len(bb.buf)}], "bufferViews": bb.views, "accessors": bb.accessors}
    if emits:
        out["extensionsUsed"] = ["KHR_materials_emissive_strength"]
    bp.write_glb(path, out, bb.buf)
