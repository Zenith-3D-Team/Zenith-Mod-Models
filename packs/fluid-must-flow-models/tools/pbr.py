"""Bakes this add-on's models with PBR textures: base colour, normals, and occlusion/roughness/metal.

Zenith's own baker (tools/models/bake_pbr.py) unwraps a model into one atlas and lays down the
base weathering (rust, grime, dust, worn edges). This module adds, on the same atlas:

* occlusion worked out for every texel, against the whole model, instead of one value a corner;
* patterns for each material (plates and rivets, gratings, tread plate, planks, chipped paint,
  scratches, hammered metal) with a real height in tiles, so the normal map fits them.

Everything here is procedural: no image is read. `PATTERNS` maps a material's name to a list of
(function, arguments); `CLASSES` says which of the baker's weathering classes it gets and what to
change in it. Positions are glTF's: x east, y up, z south, 1 unit = 1 tile.
"""

import io
import os

import numpy as np
from PIL import Image

PATTERNS = {}
CLASSES = {}
AO_VIEWS = 56
bp = None  # Zenith's bake_pbr, set by install()


def install():
    global bp
    import bake_pbr
    bp = bake_pbr
    bp._zenith_raster = bp.rasterize_charts
    bp._zenith_synth = bp.synthesize_entity_textures
    bp.rasterize_charts = _raster
    bp.synthesize_entity_textures = _synth
    bp.encode_image = _encode
    bp.extract_charts_adaptive = _charts


def material(kit, name, colour, rough, metal, cls, patterns=(), emit=None, strength=0, **params):
    """Adds a material to kit.MATERIALS together with its weathering class and patterns."""
    kit.MATERIALS[name] = (colour, rough, metal, emit, strength)
    CLASSES[name] = (cls, dict(params, rough=rough, metal=metal))
    PATTERNS[name] = list(patterns)


def bake(path, size):
    out = bp.bake_entity_glb(path, adaptive_charts=True, atlas_size=size, high_detail=True, filter_mode="linear")
    doc, blob = bp.read_glb(path)
    for image in doc["images"]:
        image["mimeType"] = "image/jpeg"
    for m in doc["materials"]:
        m["doubleSided"] = False
    bp.write_glb(path, doc, blob)
    return out


def plain(path):
    """For a model without a picture: leaves out the vertex colours and extra UVs only Zenith's own
    shading reads."""
    doc, blob = bp.read_glb(path)
    out = bp.BinBuilder()
    kinds = {"POSITION": "VEC3", "NORMAL": "VEC3"}
    for mesh in doc["meshes"]:
        for prim in mesh["primitives"]:
            prim["attributes"] = {
                key: out.add_accessor(bp.read_accessor(doc, blob, prim["attributes"][key]).astype(np.float32), kind,
                                      with_minmax=key == "POSITION") for key, kind in kinds.items()}
            index = bp.read_accessor(doc, blob, prim["indices"]).ravel().astype(np.uint16)
            prim["indices"] = out.add_accessor(index, "SCALAR", target=34963)
    doc["accessors"], doc["bufferViews"] = out.accessors, out.views
    doc["buffers"] = [{"byteLength": len(out.buf)}]
    for m in doc["materials"]:
        m["doubleSided"] = False
    bp.write_glb(path, doc, out.buf)


def _encode(arr, _mime, jpeg_quality=90):
    buf = io.BytesIO()
    Image.fromarray(arr[..., :3], mode="RGB").save(buf, format="JPEG", quality=min(jpeg_quality, 90), subsampling=0,
                                                   optimize=True)
    return buf.getvalue()


# ---------------------------------------------------------------------------------------------
# A depth buffer in numpy: enough for occlusion here and for the previews.

def depth_buffer(xy, z, width, height, want_ids=False):
    """Nearest (largest) depth per pixel of triangles xy (T, 3, 2) in pixels, z (T, 3)."""
    depth = np.full(width * height, -np.inf, dtype=np.float32)
    ids = np.full(width * height, -1, dtype=np.int64) if want_ids else None
    lo = np.clip(np.floor(xy.min(axis=1) - 0.5).astype(np.int64), 0, [width - 1, height - 1])
    hi = np.clip(np.ceil(xy.max(axis=1) + 0.5).astype(np.int64), 0, [width - 1, height - 1])
    e1, e2 = xy[:, 1] - xy[:, 0], xy[:, 2] - xy[:, 0]
    det = e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]
    w, h = hi[:, 0] - lo[:, 0] + 1, hi[:, 1] - lo[:, 1] + 1
    good = np.flatnonzero(np.abs(det) > 1e-9)
    area = (w * h)[good]
    at = 0
    while at < len(good):
        end = max(at + 1, at + int(np.searchsorted(np.cumsum(area[at:at + 200000]), 4_000_000)))
        t = good[at:end]
        at = end
        count = w[t] * h[t]
        tri = np.repeat(t, count)
        k = np.arange(len(tri)) - np.repeat(np.cumsum(count) - count, count)
        px, py = lo[tri, 0] + k % w[tri], lo[tri, 1] + k // w[tri]
        dx, dy = px + 0.5 - xy[tri, 0, 0], py + 0.5 - xy[tri, 0, 1]
        b = (dx * e2[tri, 1] - dy * e2[tri, 0]) / det[tri]
        c = (dy * e1[tri, 0] - dx * e1[tri, 1]) / det[tri]
        inside = (b >= -1e-5) & (c >= -1e-5) & (b + c <= 1 + 1e-5)
        tri, b, c = tri[inside], b[inside], c[inside]
        flat = py[inside] * width + px[inside]
        d = (z[tri, 0] * (1 - b - c) + z[tri, 1] * b + z[tri, 2] * c).astype(np.float32)
        np.maximum.at(depth, flat, d)
        if want_ids:
            front = d >= depth[flat]
            ids[flat[front]] = tri[front]
    return (depth.reshape(height, width), ids.reshape(height, width)) if want_ids else depth.reshape(height, width)


def basis(d):
    d = np.asarray(d, float) / np.linalg.norm(d)
    side = np.cross([0, 1, 0] if abs(d[1]) < 0.95 else [1, 0, 0], d)
    side /= np.linalg.norm(side)
    return side, np.cross(d, side), d


def visible(tris, points, d, res=900, bias=0.02):
    """Which `points` see out of the model along direction `d`."""
    s, u, d = basis(d)
    frame = np.stack([s, u], axis=1)
    flat = tris.reshape(-1, 3) @ frame
    lo = flat.min(axis=0)
    scale = (res - 2) / max((flat.max(axis=0) - lo).max(), 1e-6)
    size = np.ceil((flat.max(axis=0) - lo) * scale).astype(int) + 2
    buf = depth_buffer(((flat - lo) * scale + 1).reshape(-1, 3, 2), tris @ d, size[0], size[1])
    q = ((points @ frame - lo) * scale + 1).astype(int)
    q = np.clip(q, 0, size - 1)
    return buf[q[:, 1], q[:, 0]] <= points @ d + bias + 0.6 / scale


def occlusion(tris, p, n):
    total, seen = np.full(len(p), 1e-6, np.float32), np.zeros(len(p), np.float32)
    for i in range(AO_VIEWS):
        up = 1.0 - 1.35 * (i + 0.5) / AO_VIEWS  # from straight up to a little under the horizon
        a = i * 2.399963
        r = np.sqrt(1 - up * up)
        d = np.array([r * np.cos(a), up, r * np.sin(a)])
        w = np.maximum(n @ d, 0).astype(np.float32)
        near = w > 0.02
        if near.any():
            total[near] += w[near]
            seen[near] += w[near] * visible(tris, p[near] + n[near] * 0.02, d)
    return np.where(total > 0.05, seen / total, 1.0)


# ---------------------------------------------------------------------------------------------
# Unwrapping: charts of touching faces that lean less than about 50 degrees from the chart's own
# direction, so nothing is stretched much (the baker's own charts stretch over corners).

def _charts(pos, indices, groups, lean=0.64):
    tris = indices.reshape(-1, 3)
    a, b, c = pos[tris[:, 0]], pos[tris[:, 1]], pos[tris[:, 2]]
    face = np.cross(b - a, c - a).astype(np.float64)
    size = np.linalg.norm(face, axis=1)
    unit = face / np.maximum(size[:, None], 1e-14)
    _, corner = np.unique(np.round(pos * 10000).astype(np.int64), axis=0, return_inverse=True)
    corner = corner.reshape(-1)[tris]
    at_edge = {}
    for t, (i, j, k) in enumerate(corner.tolist()):
        for e in ((i, j), (j, k), (k, i)):
            at_edge.setdefault((min(e), max(e)), []).append(t)
    near = [[] for _ in range(len(tris))]
    for shared in at_edge.values():
        for t in shared:
            near[t].extend(shared)
    taken, out = np.zeros(len(tris), bool), []
    for seed in np.argsort(-size, kind="stable"):
        if taken[seed]:
            continue
        fits = (unit @ unit[seed] >= lean) & (groups == groups[seed]) & ~taken
        chart, todo = [], [int(seed)]
        taken[seed] = True
        while todo:
            t = todo.pop()
            chart.append(t)
            for other in near[t]:
                if fits[other] and not taken[other]:
                    taken[other] = True
                    todo.append(other)
        n = face[chart].sum(axis=0)
        n = n / max(np.linalg.norm(n), 1e-14)
        if np.min(unit[chart] @ n) < 0.3:
            n = unit[seed]
        side, up, _ = bp._ortho_basis(n)
        out.append((np.array(chart, np.int32), len(out), pos @ side, -(pos @ up)))
    return out


# ---------------------------------------------------------------------------------------------
# The two hooks.

_last = {}


def _raster(size, tris_data):
    buffers = bp._zenith_raster(size, tris_data)
    chart, _mat, pos, nrm, col = buffers[:5]
    ys, xs = np.nonzero(chart >= 0)
    n = nrm[ys, xs]
    n = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-8)
    ao = occlusion(tris_data["pos_m"].astype(np.float64), pos[ys, xs], n)
    col[ys, xs, 3] = np.clip(0.12 + 0.95 * ao, 0, 1)
    _last.update(chart=chart, mat=buffers[1], pos=pos, nrm=nrm, ao=col[..., 3], edge=buffers[5][..., 0])
    return buffers


class Surface:
    """The texels of one material: what the patterns read and change."""


def _synth(size, tris_data, specs, seed_offset=0, high_detail=True):
    for spec in specs:
        cls, params = CLASSES.get(spec["real_name"], (None, {}))
        if cls:
            spec["cls"] = cls
            spec["params"] = dict(bp.CLASS_PARAMS[cls], **params)
    albedo, orm, normal = bp._zenith_synth(size, tris_data, specs, seed_offset, high_detail)
    linear = _to_linear(albedo[..., :3])
    orm = orm.astype(np.float32) / 255
    height = np.zeros((size, size), np.float32)
    valid = _last["chart"] >= 0
    for i, spec in enumerate(specs):
        patterns = PATTERNS.get(spec["real_name"], ())
        ys, xs = np.nonzero(valid & (_last["mat"] == i))
        if not patterns or not len(ys):
            continue
        s = Surface()
        s.p = _last["pos"][ys, xs]
        n = _last["nrm"][ys, xs]
        s.n = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-8)
        s.ao, s.edge = _last["ao"][ys, xs], _last["edge"][ys, xs]
        s.col = linear[ys, xs]
        s.rough, s.metal, s.cavity = orm[ys, xs, 1], orm[ys, xs, 2], orm[ys, xs, 0]
        s.h = np.zeros(len(ys), np.float32)
        s.seed = seed_offset * 0.37
        axis = np.argmax(np.abs(s.n), axis=1)
        x, y, z = s.p.T
        s.a = np.where(axis == 2, x, z)                 # along
        s.b = np.where(axis == 1, x, y)                 # across
        s.up = axis == 1
        for fn, args in patterns:
            fn(s, **args)
        linear[ys, xs] = np.clip(s.col, 0, 1)
        orm[ys, xs, 0], orm[ys, xs, 1] = np.clip(s.cavity, 0, 1), np.clip(s.rough, 0.06, 1)
        orm[ys, xs, 2] = np.clip(s.metal, 0, 1)
        height[ys, xs] = s.h
    slope_x, slope_y = _slopes(height, valid)
    base = normal.astype(np.float32) / 127.5 - 1
    nz = np.maximum(base[..., 2], 0.2)
    nx, ny = base[..., 0] / nz * 0.4 - slope_x, base[..., 1] / nz * 0.4 + slope_y
    length = np.sqrt(nx * nx + ny * ny + 1)
    normal = np.stack([nx / length, ny / length, 1 / length], axis=-1)
    normal[~valid] = (0, 0, 1)
    out = []
    for image in (linear, orm, normal * 0.5 + 0.5):
        out.append(bp.dilate_atlas(np.where(valid[..., None], image, 0).astype(np.float32), valid, passes=6))
        out[-1][~_grown(valid, 6)] = image[valid].mean(axis=0)  # empty atlas: flat, compresses to nothing
    srgb = bp.linear_to_srgb(np.clip(out[0], 0, 1))
    return tuple(np.clip(np.round(a * 255), 0, 255).astype(np.uint8) for a in (srgb, out[1], out[2]))


def _grown(mask, passes):
    m = mask.copy()
    for _ in range(passes):
        g = m.copy()
        g[1:] |= m[:-1]
        g[:-1] |= m[1:]
        g[:, 1:] |= m[:, :-1]
        g[:, :-1] |= m[:, 1:]
        m = g
    return m


def _to_linear(u8):
    c = np.asarray(u8, np.float32) / 255
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def _slopes(height, valid):
    """The height's slope along image x and y, in tiles per tile, inside each chart."""
    out = []
    chart, pos = _last["chart"], _last["pos"]
    for axis in (1, 0):
        same = np.zeros_like(valid)
        after = np.roll(chart, -1, axis=axis)
        before = np.roll(chart, 1, axis=axis)
        same = valid & (after == chart) & (before == chart)
        dh = np.roll(height, -1, axis=axis) - np.roll(height, 1, axis=axis)
        dp = np.linalg.norm(np.roll(pos, -1, axis=axis) - np.roll(pos, 1, axis=axis), axis=-1)
        out.append(np.where(same & (dp > 1e-6), np.clip(dh / np.maximum(dp, 1e-6), -1.6, 1.6), 0))
    return out


# ---------------------------------------------------------------------------------------------
# Patterns. Lengths are tiles.

def smooth(x, lo, hi):
    t = np.clip((x - lo) / (hi - lo), 0, 1)
    return t * t * (3 - 2 * t)


def cell_noise(*cells):
    h = np.zeros(cells[0].shape, np.float64)
    for i, c in enumerate(cells):
        h = h + np.floor(c) * (127.1, 311.7, 74.7)[i]
    return np.abs(np.sin(h) * 43758.5453) % 1.0


def noise(s, freq, offset=0.0, stretch=(1, 1, 1)):
    q = s.p * np.asarray(stretch, np.float32) * freq + offset + s.seed
    return bp.vnoise3(q.astype(np.float32))


def paint_over(s, mask, colour, rough=None, metal=None):
    m = np.clip(mask, 0, 1)
    s.col = s.col * (1 - m)[:, None] + np.asarray(colour, np.float32)[None] * m[:, None]
    if rough is not None:
        s.rough = s.rough * (1 - m) + rough * m
    if metal is not None:
        s.metal = s.metal * (1 - m) + metal * m


RUST = (0.15, 0.052, 0.02)


def tone(s, amount=0.15, freq=1.3):
    """Large soft patches of lighter and darker."""
    v = 0.6 * noise(s, freq, 41) + 0.4 * noise(s, freq * 3.1, 7)
    s.col = s.col * (1 + amount * (v - 0.5) * 2)[:, None]


def plates(s, w=1.2, h=0.6, seam=0.014, depth=0.012, rivets=0.0, step=0.14, varied=0.1, rust=0.0, stagger=True,
           shift=(0.0, 0.0), only_up=False):
    """Sheet plates: grooved seams, a slightly different tone each, rivets along the seams and
    rust where seams meet."""
    a, b = s.a + shift[0], s.b + shift[1]
    row = np.floor(b / h)
    if stagger:
        a = a + (row % 2) * w * 0.5
    ca, cb = a / w, b / h
    da = np.abs(ca - np.round(ca)) * w
    db = np.abs(cb - np.round(cb)) * h
    d = np.minimum(da, db)
    use = s.up if only_up else np.ones(len(d), bool)
    line = (1 - smooth(d, seam * 0.4, seam)) * use
    s.h -= depth * line
    s.col = s.col * (1 - 0.6 * line)[:, None] * (1 + varied * (cell_noise(ca, cb) - 0.5) * 2 * use)[:, None]
    s.rough = np.clip(s.rough + 0.1 * (cell_noise(cb, ca) - 0.5) * use + 0.2 * line, 0, 1)
    s.cavity = s.cavity * (1 - 0.5 * line)
    if rivets:
        off = seam + rivets * 1.8
        along = np.where(da < db, b, a)
        r = np.hypot((np.abs(along / step - np.round(along / step))) * step, d - off)
        dome = np.clip(1 - (r / rivets) ** 2, 0, 1) * use
        s.h += rivets * 0.55 * np.sqrt(dome)
        ring = smooth(r, rivets * 0.9, rivets * 1.1) * (1 - smooth(r, rivets * 1.2, rivets * 2.0)) * use
        s.col = s.col * (1 - 0.4 * ring)[:, None]
    if rust:
        near = np.exp(-np.hypot(da, db) / (0.16 * min(w, h) + 0.02)) + 0.45 * np.exp(-d / 0.03)
        m = smooth(near * (0.35 + noise(s, 9, 3)), 0.42, 0.75) * rust * use
        paint_over(s, m, np.array(RUST) * 1.2, 0.9, 0.1)


def grating(s, cell=(0.2, 0.2), bar=0.07, dark=0.1, depth=0.05):
    """Open deck lattice: bars both ways with dark holes between."""
    a, b = s.a / cell[0], s.b / cell[1]
    da, db = np.abs(a - np.round(a)) * cell[0], np.abs(b - np.round(b)) * cell[1]
    d = np.minimum(da, db)
    hole = smooth(d, bar * 0.5, bar * 0.5 + 0.018) * s.up
    s.h -= depth * hole
    s.col = s.col * (1 - (1 - dark) * hole)[:, None] * (0.85 + 0.3 * cell_noise(a + 0.5, b * 0 + 1))[:, None]
    s.rough = s.rough * (1 - hole) + hole
    s.metal = s.metal * (1 - hole)
    s.cavity = s.cavity * (1 - 0.7 * hole)


def tread(s, cell=0.09, height=0.01, light=0.35):
    """Tread plate: raised lozenges turned a quarter each time."""
    u, v = (s.a + s.b) / cell, (s.a - s.b) / cell
    fu, fv = u - np.floor(u) - 0.5, v - np.floor(v) - 0.5
    odd = (np.floor(u) + np.floor(v)) % 2 > 0.5
    x, y = np.where(odd, fu, fv), np.where(odd, fv, fu)
    m = 1 - smooth(np.hypot(x / 0.42, y / 0.15), 0.6, 1.0)
    s.h += height * m
    s.col = s.col * (1 - 0.18 * (1 - m) + light * m * noise(s, 5, 9))[:, None]
    s.rough = np.clip(s.rough - 0.12 * m, 0, 1)


def planks(s, w=0.16, length=1.4, depth=0.012, grain=0.25, along="a"):
    a, b = (s.a, s.b) if along == "a" else (s.b, s.a)
    row = np.floor(b / w)
    a = a + cell_noise(row, row * 0 + 2) * length
    db = np.abs(b / w - np.round(b / w)) * w
    da = np.abs(a / length - np.round(a / length)) * length
    line = 1 - smooth(np.minimum(da, db), 0.006, 0.02)
    s.h -= depth * line
    s.col = s.col * (1 - 0.7 * line)[:, None] * (0.8 + 0.4 * cell_noise(row, a / length))[:, None]
    fibre = bp.vnoise3(np.stack([a * 2.0, b * 38.0, row * 3.3 + s.seed], axis=1).astype(np.float32))
    s.h += 0.004 * fibre
    s.col = s.col * (1 + grain * (fibre - 0.5) * 2)[:, None]


def wood(s, grain=0.5, stretch=(1, 0.12, 1)):
    """Weathered timber: fibres along the up axis unless told otherwise, with splits."""
    f = noise(s, 26, 5, stretch)
    split = smooth(noise(s, 34, 15, stretch), 0.72, 0.85)
    s.h += 0.012 * f - 0.02 * split
    s.col = s.col * (1 + grain * (f - 0.5) * 2)[:, None] * (1 - 0.6 * split)[:, None]


def chips(s, colour=(0.45, 0.45, 0.43), amount=0.5, freq=5.0, rough=0.5, metal=0.4, edge=0.3, depth=0.0015):
    """Flaked paint: hard-edged islands down to `colour`, thicker near worn edges."""
    v = 0.62 * noise(s, freq, 21) + 0.38 * noise(s, freq * 3.7, 33) + edge * s.edge * 0.35
    m = smooth(v, 0.80 - amount * 0.24, 0.825 - amount * 0.24)
    paint_over(s, m * 0.9, colour, rough, metal)
    s.h -= depth * m


def rust(s, amount=0.5, freq=2.6, colour=RUST, low=0.0, streak=0.0):
    """Blotches of rust, pitted; `streak` runs them down the sides."""
    v = 0.55 * noise(s, freq, 61) + 0.3 * noise(s, freq * 3.3, 11) + 0.15 * noise(s, freq * 9, 2)
    v = v + 0.25 * (1 - s.ao)
    if low:
        v = v + low * np.clip(0.5 - s.p[:, 1], 0, 0.6)
    m = smooth(v, 0.78 - 0.3 * amount, 0.92 - 0.3 * amount)
    if streak:
        down = noise(s, 9, 71, (1, 0.07, 1)) * (0.4 + 0.6 * noise(s, 1.7, 83))
        m = np.maximum(m, streak * smooth(down, 0.42, 0.62) * (1 - np.abs(s.n[:, 1])))
    shade = 0.7 + 0.8 * noise(s, 14, 6)
    c = np.asarray(colour, np.float32)[None] * shade[:, None]
    m = m * 0.92
    s.col = s.col * (1 - m)[:, None] + c * m[:, None]
    s.rough = s.rough * (1 - m) + 0.93 * m
    s.metal = s.metal * (1 - m) + 0.12 * m
    s.h -= 0.0025 * m * noise(s, 30, 8)


def scratches(s, colour=(0.5, 0.36, 0.2), amount=0.5, freq=60.0, metal=0.85, rough=0.35):
    """Fine straight scratches in a few directions, brighter than the metal round them."""
    m = np.zeros(len(s.h), np.float32)
    for i, (dx, dy, dz) in enumerate(((1, 0.6, 0.2), (0.3, 1, -0.7), (-0.8, 0.4, 1), (0.1, -0.9, 1))):
        d = np.array([dx, dy, dz]) / np.linalg.norm([dx, dy, dz])
        s1, s2, _ = basis(d)
        q = np.stack([s.p @ s1 * freq, s.p @ s2 * freq, s.p @ d * freq * 0.035], axis=1) + 17.0 * i + s.seed
        m = np.maximum(m, smooth(bp.vnoise3(q.astype(np.float32)), 0.93 - 0.17 * amount, 0.97 - 0.12 * amount))
    m = m * smooth(noise(s, 2.2, 91), 0.25, 0.6)
    paint_over(s, m * 0.8, colour, rough, metal)
    s.h -= 0.0008 * m


def hammered(s, height=0.003, freq=14.0, shade=0.12):
    v = 0.65 * noise(s, freq, 51) + 0.35 * noise(s, freq * 2.7, 77)
    s.h += height * v
    s.col = s.col * (1 + shade * (v - 0.5) * 2)[:, None]
    s.rough = np.clip(s.rough + 0.22 * (v - 0.5), 0.05, 1)


def ribs(s, axis=2, step=0.08, height=0.012, dark=0.4):
    """Corrugation along one axis (a hose, a bellows)."""
    v = 0.5 + 0.5 * np.cos(s.p[:, axis] / step * 2 * np.pi)
    s.h += height * v
    s.col = s.col * (1 - dark * (1 - v))[:, None]


def band(s, axis, lo, hi, colour, rough=None, metal=None, ragged=0.03):
    """A painted band between two positions on an axis, with a worn edge."""
    v = s.p[:, axis] + ragged * (noise(s, 11, 13) - 0.5) * 2
    paint_over(s, smooth(v, lo, lo + 0.015) * (1 - smooth(v, hi - 0.015, hi)), colour, rough, metal)


def darken(s, amount=0.4, freq=2.0):
    """Soot and oil in soft patches."""
    m = smooth(0.7 * noise(s, freq, 23) + 0.3 * noise(s, freq * 4, 29), 0.4, 0.75) * amount
    s.col = s.col * (1 - m)[:, None]
    s.rough = np.clip(s.rough + 0.15 * m, 0, 1)


def size_kb(path):
    return os.path.getsize(path) // 1024
