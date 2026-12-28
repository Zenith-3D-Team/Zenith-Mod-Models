"""Round and swept shapes and painted PBR detail on top of Zenith's model tools.

`install(zenith)` first: it puts tools/models on the path and the plain-Python stand-ins for
Blender in place. Shapes take a kit.Part and Blender coordinates (x east, y north, z up, tiles).

`write(parts, path, atlas, skins)` exports a model and gives it textures with Zenith's own baker
(tools/models/bake_pbr.py: base colour, normal, occlusion/roughness/metallic made from noise,
baked occlusion and worn edges). `skins` adds this pack's detail to it: a function per material,
called with every texel's place on the model, that returns seams, rivets, rust and the like. All
of it is calculated here; no picture is read.
"""
import math
import os
import sys

import numpy as np

GRAIN = 0.09  # how much of the baker's fine surface noise the normal map keeps
kit = bmesh = noblender = bake_pbr = compress_pack = None


def install(zenith):
    global kit, bmesh, noblender, bake_pbr, compress_pack
    sys.path.insert(0, os.path.join(zenith, "tools", "models"))
    import noblender as nb
    nb.install()
    import bake_pbr as bp
    import bmesh as bm
    import compress_pack as cp
    import kit as k
    kit, bmesh, noblender, bake_pbr, compress_pack = k, bm, nb, bp, cp


def paints(table):
    """Adds materials: name -> (sRGB hex, roughness, metallic) or with (emission hex, strength).
    The baker picks a surface class from the name (steel, copper, rust, rubber..., else paint)."""
    for name, row in table.items():
        kit.MATERIALS[name] = tuple(row) + ((None, 0) if len(row) == 3 else ())


# ---------------------------------------------------------------------------------------------
# Shapes.

def unit(v):
    v = np.asarray(v, float)
    return v / max(np.linalg.norm(v), 1e-12)


def frame(d):
    """Two directions square to `d` (a right-handed set with it)."""
    d = unit(d)
    a = np.array([0.0, 0.0, 1.0]) if abs(d[2]) < 0.9 else np.array([1.0, 0.0, 0.0])
    u = unit(np.cross(a, d))
    return u, np.cross(d, u), d


def _rings(part, rings, mats, cap0, cap1):
    """Skins a tube through rings of points; `mats` is one material or one per band."""
    names = [mats] if isinstance(mats, str) else sorted(set(mats))
    bm = bmesh.new()
    rows = []
    for ring in rings:
        rows.append([bm.verts.new(tuple(c)) for c in ring])
    for k, (a, b) in enumerate(zip(rows, rows[1:])):
        n = max(len(a), len(b))
        band = 0 if isinstance(mats, str) else names.index(mats[k])
        for i in range(n):
            j = (i + 1) % n
            quad = [a[i % len(a)], a[j % len(a)], b[j % len(b)], b[i % len(b)]]
            keep = []
            for v in quad:
                if v not in keep:
                    keep.append(v)
            if len(keep) > 2:
                bm.faces.new(keep).material_index = band
    for row, on, k in ((rows[0], cap0, 0), (rows[-1], cap1, len(rows) - 2)):
        if on and len(row) > 2:
            f = bm.faces.new(list(reversed(row)) if row is rows[0] else row)
            f.material_index = 0 if isinstance(mats, str) else names.index(mats[k])
    part.merge(bm, None, mats=names)
    bm.free()


def lathe(part, base, axis, profile, mat, segs=20, start=0.0, top=True):
    """A turned shape: `profile` is (radius, distance along `axis` from `base`), foot to top."""
    u, v, d = frame(axis)
    base = np.asarray(base, float)
    rings = []
    for r, h in profile:
        c = base + d * h
        if r < 1e-6:
            rings.append([c])
        else:
            rings.append([c + r * (u * math.cos(a) + v * math.sin(a))
                          for a in (start + 2 * math.pi * i / segs for i in range(segs))])
    _rings(part, rings, mat, True, top)


def smooth(points, step=0.12):
    """Points `step` apart along a smooth curve through `points`."""
    p = np.asarray(points, float)
    p = np.concatenate([[2 * p[0] - p[1]], p, [2 * p[-1] - p[-2]]])
    out = []
    for i in range(1, len(p) - 2):
        a, b, c, d = p[i - 1:i + 3]
        for t in np.linspace(0, 1, 24, endpoint=False):
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t
                              + (3 * b - a - 3 * c + d) * t ** 3))
    out.append(p[-2])
    out = np.array(out)
    along = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(out, axis=0), axis=1))])
    n = max(int(round(along[-1] / step)), 2)
    at = np.linspace(0, along[-1], n + 1)
    return np.stack([np.interp(at, along, out[:, k]) for k in range(3)], axis=1)


def sweep(part, points, radius, mats, segs=10, caps=True):
    """A round tube along `points` (radius: one number or one per point)."""
    p = np.asarray(points, float)
    r = np.broadcast_to(np.asarray(radius, float), (len(p),))
    t = np.gradient(p, axis=0)
    u, _, _ = frame(t[0])
    rings = []
    for c, rad, d in zip(p, r, t):
        d = unit(d)
        u = unit(u - d * np.dot(u, d))
        v = np.cross(d, u)
        rings.append([c + rad * (u * math.cos(a) + v * math.sin(a))
                      for a in (2 * math.pi * i / segs for i in range(segs))])
    _rings(part, rings, mats, caps, caps)


def bent(part, points, radius, mat, segs=10, step=0.2, collars=(), collar_mat=None, collar=1.22):
    """A pipe with smooth bends and a raised collar at each fraction in `collars`."""
    p = smooth(points, step)
    sweep(part, p, radius, mat, segs)
    for f in collars:
        i = min(max(f * (len(p) - 1), 0.01), len(p) - 1.01)
        k = int(i)
        c, d = p[k] + (p[k + 1] - p[k]) * (i - k), unit(p[k + 1] - p[k])
        w = radius * 0.32
        lathe(part, c - d * w, d, [(radius * collar, 0), (radius * collar, 2 * w)], collar_mat or mat, segs)


def hose(part, points, radius, crest, groove, pitch=0.16, segs=12, depth=0.84):
    """A corrugated hose: real ribs, the grooves in their own material."""
    p = smooth(points, pitch / 3)
    n = (len(p) - 1) // 3 * 3 + 1
    p = smooth(points, pitch / 3)[:n]
    r = np.where(np.arange(n) % 3 == 0, radius * depth, radius)
    mats = [(crest, crest, groove)[i % 3] for i in range(n - 1)]
    sweep(part, p, r, mats, segs)


def studs(part, centre, axis, ring, count, mat, radius=0.03, depth=0.03, start=0.0, segs=6):
    """Bolt heads in a ring round `axis`."""
    u, v, d = frame(axis)
    for i in range(count):
        a = math.radians(start) + 2 * math.pi * i / count
        c = np.asarray(centre, float) + ring * (u * math.cos(a) + v * math.sin(a))
        lathe(part, c, d, [(radius, 0), (radius * 0.75, depth)], mat, segs)


def flange(part, centre, axis, radius, mat, bolt_mat, thick=0.08, bolts=10, segs=20, bolt=None):
    """A bolted collar standing `thick` out along `axis`."""
    t = thick
    lathe(part, centre, axis, [(radius, 0), (radius, t * 0.7), (radius * 0.93, t), (0, t)], mat, segs)
    b = bolt or radius * 0.08
    studs(part, np.asarray(centre, float) + unit(axis) * t, axis, radius * 0.82, bolts, bolt_mat, b, b * 0.9)


def port(part, side, x, y, z=0.42, body="iron_rust", rim="bronze", bolt="steel_dark", length=0.5, r=0.3):
    """A pipe connection whose mouth is at (x, y), looking `side` ("N", "S", "E" or "W")."""
    d = {"N": (0, 1, 0), "S": (0, -1, 0), "E": (1, 0, 0), "W": (-1, 0, 0)}[side]
    d = np.array(d, float)
    c = np.array([x, y, z], float)
    lathe(part, c - d * length, d, [(r * 0.74, 0), (r * 0.74, length - 0.16), (r * 0.82, length - 0.1), (r * 0.82, length - 0.09)], body, 18, top=False)
    lathe(part, c - d * 0.1, d, [(r, 0), (r, 0.075), (r * 0.94, 0.1), (r * 0.68, 0.1), (r * 0.62, -0.3), (0, -0.3)],
          [rim, rim, rim, rim, "soot"], 20)
    studs(part, c - d * 0.105, -d, r * 0.87, 10, bolt, 0.022, 0.02)


def valve(part, centre, axis, radius=0.13, mat="paint_red", spokes=3):
    """A hand wheel: a ring, spokes and a hub."""
    u, v, d = frame(axis)
    c = np.asarray(centre, float)
    ring = np.array([c + radius * (u * math.cos(a) + v * math.sin(a))
                     for a in np.linspace(0, 2 * math.pi, 15)])
    sweep(part, ring, radius * 0.13, mat, 6, caps=False)
    for k in range(spokes):
        a = 2 * math.pi * k / spokes + 0.5
        part.tube(tuple(c), tuple(c + radius * (u * math.cos(a) + v * math.sin(a))), radius * 0.09, mat, segs=5)
    lathe(part, c - d * radius * 0.5, d, [(radius * 0.22, 0), (radius * 0.22, radius * 0.65)], "steel_dark", 8)


# ---------------------------------------------------------------------------------------------
# Painted detail: called with arrays, one entry a texel.

def groove(distance, width):
    """1 in the middle of a line, 0 past `width`, from the distance to it."""
    return np.clip(1.0 - np.abs(distance) / width, 0.0, 1.0)


def near(value, step, offset=0.0):
    """Signed distance to the nearest multiple of `step`."""
    return (value - offset + step / 2) % step - step / 2


def dots(a, b, radius):
    """Round heads: height 0..1 from two distances to a head's middle."""
    return np.sqrt(np.clip(1.0 - (a * a + b * b) / (radius * radius), 0.0, 1.0))


def plates(u, v, width, height, line=0.02, stagger=0.5):
    """Seams of plates laid like bricks (0..1), and a number in [0, 1) per plate."""
    row = np.floor(v / height)
    shift = u + row * width * stagger
    seam = np.maximum(groove(near(shift, width, width / 2 + width / 2), line), groove(near(v, height), line))
    tone = np.sin(np.floor(shift / width) * 127.1 + row * 311.7) * 43758.5453
    return seam, tone - np.floor(tone)


def _paint(skins):
    """bake_pbr's texture maker with `skins` laid over it."""
    base = bake_pbr.synthesize_entity_textures

    def make(size, tris, specs, **kw):
        albedo, orm, normal = base(size, tris, specs, **kw)
        chart, mat, pos, nrm = bake_pbr.rasterize_charts(size, tris)[:4]
        valid = chart >= 0
        a = albedo[..., :3].astype(np.float32) / 255.0
        o = orm.astype(np.float32) / 255.0
        lift = np.zeros((size, size), np.float32)
        for k, spec in enumerate(specs):
            skin = skins.get(spec["real_name"])
            ys, xs = np.nonzero(valid & (mat == k))
            if not len(ys):
                continue
            q, n = pos[ys, xs], nrm[ys, xs]
            got = {} if skin is None else skin(q[:, 0], -q[:, 2], q[:, 1], n[:, 0], -n[:, 2], n[:, 1])
            # Start from the actual paint. The generic scratch pass leaves bright points.
            rgb = bake_pbr.linear_to_srgb(np.array(spec["base_rgb"], np.float32))
            col = np.broadcast_to(rgb, (len(ys), 3))
            met = .18 + .14 * o[ys, xs, 2]
            rgh = .78 + .09 * o[ys, xs, 1]
            if "colour" in got:
                col = got["colour"]
            if "tone" in got:       # base colour times this
                col = col * np.asarray(got["tone"])[:, None]
            for key, rgb, m, r in (("rust", (0.258, 0.141, 0.079), 0.15, 0.88), ("bare", (0.452, 0.446, 0.422), 0.46, 0.74),
                                   ("dark", (0.07, 0.065, 0.06), 0.1, 0.9), ("white", (0.8, 0.78, 0.7), 0.0, 0.5),
                                   ("red", (0.55, 0.08, 0.05), 0.1, 0.5)):
                if key in got:
                    w = np.clip(got[key], 0, 1)
                    col = col * (1 - w)[:, None] + np.array(rgb, np.float32) * w[:, None]
                    met, rgh = met * (1 - w) + m * w, rgh * (1 - w) + r * w
            a[ys, xs], o[ys, xs, 2], o[ys, xs, 1] = col, met, rgh
            if "ao" in got:
                o[ys, xs, 0] *= got["ao"]
            if "lift" in got:       # height in tiles
                lift[ys, xs] = got["lift"]
        # Even exposed metal has a layer of oxide and dust.
        o[..., 1] = np.maximum(o[..., 1], 0.72)
        o[..., 2] = np.minimum(o[..., 2], 0.46)
        n = normal.astype(np.float32) / 127.5 - 1.0
        flat = GRAIN * n[..., :2] / np.maximum(n[..., 2:], 0.2)
        for axis, comp, sign in ((1, 0, -1.0), (0, 1, 1.0)):
            ahead, back = np.roll(lift, -1, axis), np.roll(lift, 1, axis)
            same = valid & (np.roll(chart, -1, axis) == chart) & (np.roll(chart, 1, axis) == chart)
            span = np.linalg.norm(np.roll(pos, -1, axis) - np.roll(pos, 1, axis), axis=-1)
            slope = np.where(same & (span > 1e-6), (ahead - back) / np.maximum(span, 1e-6), 0.0)
            flat[..., comp] += sign * np.clip(slope, -1.6, 1.6)
        n = np.concatenate([flat, np.ones((size, size, 1), np.float32)], axis=-1)
        n = n / np.linalg.norm(n, axis=-1, keepdims=True) * 0.5 + 0.5
        n[~valid] = (0.5, 0.5, 1.0)
        out = []
        for img in (np.clip(a, 0, 1), np.clip(o, 0.02, 1), n):
            out.append(np.round(bake_pbr.dilate_atlas(img.astype(np.float32), valid, passes=5) * 255).astype(np.uint8))
        albedo = albedo.copy()
        albedo[..., :3] = out[0]
        return albedo, out[1], out[2]
    return make


def write(parts, path, atlas=512, skins=None, clean=(), separate=()):
    """Exports, textures and reports one model. Materials in `clean` keep their paint: the baker
    wears every narrow face bright, which would strip thin pipes, ribs and wheels bare."""
    noblender.export(parts, path)
    base, classify = bake_pbr.synthesize_entity_textures, bake_pbr.classify_material

    def calmer(name, **kw):
        cls, params = classify(name, **kw)
        for key, all_, few in (("edge_wear", 0.4, 0.06), ("rust", 0.5, 0.15), ("streaks", 0.6, 0.2), ("dust", 0.7, 0.2)):
            params[key] *= few if name in clean else all_
        return cls, params
    group = bake_pbr._material_group_key

    def split(mat, in_glow):
        if mat["name"] in separate:
            return ("keep", mat["name"], "regular")
        return group(mat, in_glow)

    bake_pbr._material_group_key = split
    bake_pbr.classify_material = calmer
    bake_pbr.synthesize_entity_textures = _paint(skins or {})
    try:
        bake_pbr.bake_entity_glb(path, atlas_size=atlas, high_detail=True, filter_mode="linear")
    finally:
        bake_pbr._material_group_key = group
        bake_pbr.synthesize_entity_textures, bake_pbr.classify_material = base, classify
    with open(path, "rb") as f:
        small = compress_pack.compress_glb(f.read())
    with open(path, "wb") as f:
        f.write(small if isinstance(small, bytes) else small[0])
    print("%-24s %6d triangles, %4d px, %5.0f kB" % (os.path.basename(path), sum(q.triangles() for q in parts),
                                                  atlas, os.path.getsize(path) / 1024))
    return path
