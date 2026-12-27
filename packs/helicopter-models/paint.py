"""The textures: Zenith's PBR baker (tools/models/bake_pbr.py: grain, rust, grime, worn edges, occlusion, as base
colour, occlusion-roughness-metal and normal pictures) with our own paint laid over it: camouflage, panel
lines and rivets for the helicopters, paving and the worn markings for the pad. All from noise and rules.
"""
import io

import bake_pbr as bp
import numpy as np
from PIL import Image

SIZE = 1024


def _lin(code):
    c = np.array([int(code[i:i + 2], 16) for i in (0, 2, 4)], dtype=np.float32) / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def _step(v, lo, hi):
    t = np.clip((v - lo) / (hi - lo), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _mix(a, b, t):
    return a + (b - a) * t[:, None]


def _camo_gunship(p):
    """Big soft-edged blotches: charcoal and brown over tan."""
    q = p * np.array([3.1, 3.1, 2.3], np.float32)
    big = 0.72 * bp.vnoise3(q + 4.3) + 0.28 * bp.vnoise3(q * 2.7 + 9.1)
    col = _mix(np.tile(_lin("a8906a"), (len(p), 1)), _lin("c2ab82"), _step(bp.vnoise3(q * 1.3 + 31.0), 0.45, 0.75))
    col = _mix(col, _lin("54493e"), _step(big, 0.43, 0.47))
    return _mix(col, _lin("322d2a"), _step(big + 0.10 * (bp.vnoise3(q * 1.7 + 17.0) - 0.5), 0.50, 0.55))


def _camo_scout(p):
    """Small hard-edged patches: sand, light sand, brown, dark brown."""
    bend = np.stack([bp.vnoise3(p * 6.0 + k * 7.7) for k in range(3)], axis=1) - 0.5
    q = p * np.array([6.4, 6.4, 5.0], np.float32) + bend * 1.1
    a, b = bp.vnoise3(q + 2.2), bp.vnoise3(q * 1.15 + 51.0)
    col = np.tile(_lin("a5834f"), (len(p), 1))
    col = _mix(col, _lin("c4a673"), _step(b, 0.62, 0.635))
    col = _mix(col, _lin("5f452c"), _step(a, 0.52, 0.535))
    return _mix(col, _lin("33261b"), _step(a * 0.7 + b * 0.3, 0.6, 0.615))


# Where the skin is joined: along the hull, and up it.
SEAMS = {"gunship": ((-3.4, -2.9, -2.35, -1.62, -1.2, -0.72, -0.18, 0.28, 0.72, 1.12, 1.62), (0.82, 1.12, 1.5)),
         "scout": ((-0.62, -0.18, 0.26, 0.7, 1.12, 1.36), (1.12, 1.6, 2.05))}


def _skin(p, n, style):
    """Panel lines (0 to 1) and rivet heads (0 to 1) of a hull; p and n in glTF axes (north is -z)."""
    along, up = -p[:, 2], p[:, 1]
    line, rivet = np.zeros(len(p), np.float32), np.zeros(len(p), np.float32)
    stations, levels = SEAMS[style]
    side = np.abs(n[:, 0])
    around = side * up + (1.0 - side) * p[:, 0]  # a length round the hull, near enough
    for where, seams, run, gate in ((along, stations, around, 1.0 - np.abs(n[:, 2])), (up, levels, along, side)):
        for s in seams:
            d = np.abs(where - s)
            line = np.maximum(line, (1.0 - _step(d, 0.004, 0.011)) * _step(gate, 0.45, 0.7))
            spot = np.hypot(d - 0.03, (run / 0.075 - np.round(run / 0.075)) * 0.075)
            rivet = np.maximum(rivet, (1.0 - _step(spot, 0.006, 0.012)) * _step(gate, 0.45, 0.7))
    return line, rivet


def _paving(p):
    """The pad's top: (joint 0 to 1, a block's own shade 0 to 1). Rows of blocks whose long edges step."""
    x, y = p[:, 0] + 0.03 * (bp.vnoise3(p * 3.1) - 0.5), p[:, 2] + 0.03 * (bp.vnoise3(p * 3.7 + 9.0) - 0.5)
    deep, wide = 0.45, 0.76
    # The long joints step, twice a block, so the rows lock.
    turn = (np.abs(((x / wide * 2.0) % 1.0) - 0.5) - 0.26) * wide * 0.5
    step = np.where(turn < 0.0, 0.03, -0.03)
    row = np.floor((y + step) / deep)
    u = x / wide + 0.5 * (row % 2) + 0.12 * np.sin(row * 12.7)
    col = np.floor(u)
    to_side = np.minimum(u - col, 1.0 - (u - col)) * wide
    v = (y + step) / deep - row
    to_long = np.minimum(v, 1.0 - v) * deep
    level = (y / deep) - np.round(y / deep)
    riser = np.where(np.abs(level * deep) < 0.034, np.abs(turn), 1.0)
    joint = 1.0 - _step(np.minimum(np.minimum(to_side, to_long), riser), 0.007, 0.022)
    shade = np.modf(np.abs(np.sin(row * 127.1 + col * 311.7) * 437.58))[0].astype(np.float32)
    return joint, shade


def _markings(p):
    """Worn white paint: a ring and an H."""
    x, y = p[:, 0], p[:, 2]
    ring = 1.0 - _step(np.abs(np.hypot(x, y) - 2.32), 0.06, 0.11)
    bars = (1.0 - _step(np.abs(np.abs(x) - 0.8), 0.26, 0.33)) * (1.0 - _step(np.abs(y), 1.2, 1.28))
    cross = (1.0 - _step(np.abs(y), 0.15, 0.22)) * (1.0 - _step(np.abs(x), 0.7, 0.75)) * 0.8
    worn = _step(bp.fbm3(p * 5.0 + 3.0) + 0.35 * bp.vnoise3(p * 23.0), 0.42, 0.85)
    return np.maximum(np.maximum(ring, bars), cross) * (0.3 + 0.6 * worn)


def _overlay(style, synthesize):
    """The baker's texture step, followed by our paint."""
    def paint(size, tris, specs, seed_offset=0, high_detail=False):
        albedo, orm, normal = synthesize(size, tris, specs, seed_offset=seed_offset, high_detail=high_detail)
        chart, mat, pos, nrm, _col, _edge, _part = bp.rasterize_charts(size, tris)
        names = np.array([s["orig_mat"].get("name", "") for s in specs])
        height = np.zeros((size, size), np.float32)
        col = albedo[..., :3].astype(np.float32) / 255.0
        col = np.where(col <= 0.04045, col / 12.92, ((col + 0.055) / 1.055) ** 2.4)
        orm = orm.astype(np.float32) / 255.0
        name = names[mat]
        for want in ("camo_" + style, "stone_pad"):
            ys, xs = np.nonzero((chart >= 0) & (name == want))
            if len(ys) == 0:
                continue
            p, n = pos[ys, xs], nrm[ys, xs]
            n = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-6)
            base = np.array(specs[int(np.nonzero(names == want)[0][0])]["base_rgb"], np.float32)
            c = col[ys, xs]
            rough, metal = orm[ys, xs, 1], orm[ys, xs, 2]
            if want == "stone_pad":
                joint, shade = _paving(p)
                top = _step(n[:, 1], 0.6, 0.9)
                c = c * (0.72 + 0.5 * shade)[:, None] * (0.86 + 0.3 * bp.fbm3(p * 9.0))[:, None]
                c = _mix(c, c.mean(axis=1, keepdims=True) * np.array([0.98, 1.0, 0.95], np.float32), np.full(len(p), 0.7, np.float32))
                c = _mix(c, _lin("a3a298"), _markings(p) * top)
                c = _mix(c, _lin("1b1a17"), joint * top * 0.85)
                h = (1.0 - joint) * 1.5 + 0.35 * shade + 0.5 * bp.fbm3(p * 14.0)
            else:
                colour = _camo_gunship(p) if style == "gunship" else _camo_scout(p)
                # Bare metal and scratches (the baker's) stay bare; the paint takes their grime.
                bare = _step(metal, 0.35, 0.7) * 0.5
                painted = np.minimum(c * np.clip(colour / base, 0.0, 4.0), colour * 1.25)
                c = _mix(painted, c, bare)
                orm[ys, xs, 2] = metal * (0.25 + 0.75 * bare)
                line, rivet = _skin(p, n, style)
                c = c * (1.0 - 0.6 * line)[:, None] * (1.0 + 0.25 * rivet)[:, None]
                rough = np.clip(np.maximum(rough, 0.5) + 0.12 * line, 0.0, 1.0)
                orm[ys, xs, 0] *= 1.0 - 0.35 * line
                h = 0.9 * rivet - 1.1 * line
            col[ys, xs] = c
            orm[ys, xs, 1] = rough
            height[ys, xs] = h
        # Thin painted parts are nearly all edge, so the baker wears them bare: most of their paint back.
        for thin, share in (("blade", 0.85), ("fuel_orange", 0.75), ("tip_orange", 0.6)):
            for k in np.nonzero(names == thin)[0]:
                here = (chart >= 0) & (mat == k)
                shade = 0.8 + 0.4 * bp.fbm3(pos[here] * 7.0)
                own = np.array(specs[k]["base_rgb"], np.float32) * shade[:, None]
                col[here] += (own - col[here]) * share
                orm[here, 2] *= 1.0 - share
                orm[here, 1] += (0.6 - orm[here, 1]) * share
        # Machined metal: finer grain and more shine than the baker's cast look.
        steel = (chart >= 0) & np.isin(name, ["steel", "steel_light", "blade"])
        shiny = (chart >= 0) & (name == "steel_light")
        col[shiny] = np.clip(col[shiny] * 1.35, 0.0, 0.8)
        orm[shiny, 1] = np.clip(orm[shiny, 1] * 0.75, 0.2, 1.0)
        # The height's slope added to the baker's normals, inside each chart only.
        slope = []
        for axis in (1, 0):
            ahead, back = np.roll(height, -1, axis), np.roll(height, 1, axis)
            same = (np.roll(chart, -1, axis) == chart) & (np.roll(chart, 1, axis) == chart) & (chart >= 0)
            slope.append(np.where(same, (ahead - back) * 0.5, 0.0))
        nm = normal.astype(np.float32) / 127.5 - 1.0
        nm[steel, :2] *= 0.35
        nm[(chart >= 0) & (name == "camo_" + style), :2] *= 0.6
        nm[..., 0] -= slope[0] * 1.3
        nm[..., 1] += slope[1] * 1.3
        nm /= np.maximum(np.linalg.norm(nm, axis=-1, keepdims=True), 1e-6)
        covered = chart >= 0
        col = bp.dilate_atlas(col, covered, passes=5)
        orm = bp.dilate_atlas(orm, covered, passes=5)
        nm = bp.dilate_atlas(nm, covered, passes=4)
        albedo[..., :3] = np.clip(np.round(bp.linear_to_srgb(np.clip(col, 0.0, 1.0)) * 255.0), 0, 255).astype(np.uint8)
        return (albedo, np.clip(np.round(orm * 255.0), 0, 255).astype(np.uint8),
                np.clip(np.round(nm * 127.5 + 127.5), 0, 255).astype(np.uint8))
    return paint


def _rewrite(path, change):
    """The file with every buffer view's bytes passed through change(doc, view index, bytes); None drops it."""
    doc, blob = bp.read_glb(path)
    out, views, moved = bytearray(), [], {}
    for i, view in enumerate(doc["bufferViews"]):
        start = view.get("byteOffset", 0)
        data = change(doc, i, bytes(blob[start:start + view["byteLength"]]))
        if data is None:
            continue
        out.extend(b"\0" * (-len(out) % 4))
        moved[i] = len(views)
        views.append(dict(view, byteOffset=len(out), byteLength=len(data)))
        out.extend(data)
    doc["bufferViews"] = views
    for entry in doc["accessors"] + doc.get("images", []):
        entry["bufferView"] = moved[entry["bufferView"]]
    doc["buffers"] = [{"byteLength": len(out)}]
    doc["asset"]["generator"] = "Zenith Helicopter Models generate.py"
    bp.write_glb(path, doc, out)


def bake(path, style):
    """Textures for a model, the two data pictures as JPEG at full colour resolution (a fifth of the bytes)."""
    plain = bp.synthesize_entity_textures
    bp.synthesize_entity_textures = _overlay(style, plain)
    try:
        bp.bake_entity_glb(path, atlas_size=SIZE, high_detail=True, filter_mode="linear")
    finally:
        bp.synthesize_entity_textures = plain

    def smaller(doc, i, data):
        for im in doc["images"]:
            if im["bufferView"] == i and im["mimeType"] == "image/png":
                buf = io.BytesIO()
                Image.open(io.BytesIO(data)).convert("RGB").save(buf, "JPEG", quality=90, subsampling=0, optimize=True)
                im["mimeType"] = "image/jpeg"
                return buf.getvalue()
        return data
    _rewrite(path, smaller)


def bare(path):
    """An untextured speck without the vertex colours and shading sets nothing needs (standard, R7.5)."""
    doc, _blob = bp.read_glb(path)
    keep, accessors = {}, []

    def kept(index):
        if index not in keep:
            keep[index] = len(accessors)
            accessors.append(doc["accessors"][index])
        return keep[index]
    for mesh in doc["meshes"]:
        for prim in mesh["primitives"]:
            prim["attributes"] = {k: kept(a) for k, a in prim["attributes"].items() if k in ("POSITION", "NORMAL")}
            prim["indices"] = kept(prim["indices"])
    doc["accessors"] = accessors
    bp.write_glb(path, doc, _blob)
    used = {a["bufferView"] for a in accessors}
    _rewrite(path, lambda _doc, i, data: data if i in used else None)
