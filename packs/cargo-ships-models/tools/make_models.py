#!/usr/bin/env python3
"""Builds this add-on's models with Zenith's model tools (tools/models/noblender.py + kit.py).

    python tools/make_models.py --zenith <Zenith repo> [names...]

Needs numpy and Pillow. Blender is not used. Textures are procedural (tools/pbr.py). Shapes follow the footprints in the Cargo Ships mod's Lua and
were sized by eye against its sprites; no sprite is traced, sampled or copied into a model.

Axes here are kit's: x east, y north, z up, 1 unit = 1 tile, origin at the entity's position.
"""

import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), "models")

args = sys.argv[1:]
zenith = os.environ.get("ZENITH_REPO", "")
if "--zenith" in args:
    at = args.index("--zenith")
    zenith = args[at + 1]
    del args[at:at + 2]
if not zenith:
    sys.exit("make_models: pass --zenith <Zenith repo> (or set ZENITH_REPO)")
sys.path.insert(0, os.path.join(zenith, "tools", "models"))

import noblender  # noqa: E402

noblender.install()

import bmesh  # noqa: E402
import circuits  # noqa: E402  (Zenith's own pump, which the ship pumps are)
import kit  # noqa: E402
import placeholders  # noqa: E402,F401  (adds the legacy rail pieces to rails.PIECES)
import rails  # noqa: E402
from kit import Part, R, T  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

sys.path.insert(0, HERE)
import offshore  # noqa: E402
import pbr  # noqa: E402

pbr.install()



def mat(*a, **k):
    pbr.material(kit, *a, **k)


RUSTY = (0.17, 0.06, 0.025)
DRY = dict(ground_h=0.01, dust=0.08)  # afloat: no mud creeping up from the ground

# Hulls.
mat("ship_hull", "6d6e6c", 0.55, 0.25, "paint",
    [(pbr.tone, dict(amount=0.12)), (pbr.plates, dict(w=1.7, h=0.34, seam=0.02, depth=0.006, varied=0.06, rust=0.35)),
     (pbr.rust, dict(amount=0.18, streak=0.55))], rust=0.1, streaks=0.35, edge_wear=0.2, grime=0.3, **DRY)
mat("ship_below", "16303d", 0.6, 0.15, "paint",
    [(pbr.tone, dict(amount=0.2)), (pbr.plates, dict(w=1.7, h=0.4, seam=0.02, depth=0.005, varied=0.08)),
     (pbr.rust, dict(amount=0.12, streak=0.25))], rust=0.04, streaks=0.15, edge_wear=0.0, grime=0.2, **DRY)
mat("ship_rim", "bfbbb0", 0.5, 0.1, "paint",
    [(pbr.tone, dict(amount=0.1)), (pbr.rust, dict(amount=0.2, freq=3, streak=0.4))],
    rust=0.12, edge_wear=0.25, grime=0.4, **DRY)
mat("tanker_hull", "1f1f20", 0.5, 0.3, "steel_black",
    [(pbr.tone, dict(amount=0.25)), (pbr.plates, dict(w=1.7, h=0.34, seam=0.02, depth=0.006, varied=0.12, rust=0.2)),
     (pbr.rust, dict(amount=0.12, streak=0.4))], rust=0.1, edge_wear=0.25, grime=0.2, **DRY)
mat("tanker_below", "3f1512", 0.6, 0.15, "paint",
    [(pbr.tone, dict(amount=0.2)), (pbr.plates, dict(w=1.7, h=0.4, seam=0.02, depth=0.005, varied=0.08))],
    rust=0.04, streaks=0.15, edge_wear=0.0, grime=0.2, **DRY)
# Decks.
mat("ship_deck", "5f5e5a", 0.7, 0.3, "steel_dark",
    [(pbr.tone, dict(amount=0.2)), (pbr.plates, dict(w=0.62, h=0.62, seam=0.016, depth=0.005, varied=0.12, rust=0.4,
                                                    stagger=False)),
     (pbr.tread, dict(cell=0.075, height=0.006, light=0.2)), (pbr.rust, dict(amount=0.3, freq=2))],
    rust=0.2, edge_wear=0.2, grime=0.5, **DRY)
mat("ship_grating", "5d4c3c", 0.75, 0.35, "rusty",
    [(pbr.tone, dict(amount=0.25)), (pbr.grating, dict(cell=(0.232, 0.232), bar=0.095)),
     (pbr.rust, dict(amount=0.35, freq=3))], rust=0.3, edge_wear=0.2, grime=0.3, **DRY)
mat("ship_walk", "4a4038", 0.7, 0.4, "steel_dark",
    [(pbr.plates, dict(w=0.5, h=0.5, seam=0.014, depth=0.005, varied=0.15, rust=0.5, stagger=False)),
     (pbr.tread, dict(cell=0.07, height=0.006, light=0.3)), (pbr.rust, dict(amount=0.35))], rust=0.25, **DRY)
mat("tanker_deck", "8a1f1a", 0.6, 0.1, "paint",
    [(pbr.tone, dict(amount=0.2, freq=1.6)),
     (pbr.plates, dict(w=0.93, h=0.62, seam=0.014, depth=0.004, varied=0.1, stagger=False)),
     (pbr.chips, dict(colour=(0.13, 0.05, 0.035), amount=0.25, freq=4)), (pbr.darken, dict(amount=0.25))],
    rust=0.1, edge_wear=0.2, edge_col=(0.45, 0.16, 0.13), grime=0.35, **dict(DRY, dust=0.0))
# Cargo gear.
mat("ship_hatch", "3f3a2e", 0.8, 0.3, "rusty",
    [(pbr.tone, dict(amount=0.3, freq=1.8)), (pbr.hammered, dict(height=0.003, freq=9)),
     (pbr.rust, dict(amount=0.3, freq=3, colour=(0.11, 0.06, 0.03))),
     (pbr.scratches, dict(colour=(0.24, 0.2, 0.13), amount=0.5, freq=24))], rust=0.15, grime=0.5, edge_wear=0.3, **DRY)
mat("ship_brace", "54432f", 0.75, 0.35, "rusty", [(pbr.tone, dict(amount=0.3, freq=3)),
    (pbr.rust, dict(amount=0.4, freq=5))], rust=0.2, edge_wear=0.4, **DRY)
mat("ship_rail", "85582b", 0.6, 0.2, "paint",
    [(pbr.tone, dict(amount=0.2, freq=2)), (pbr.chips, dict(colour=RUSTY, amount=0.5, freq=6))],
    rust=0.2, edge_wear=0.35, **DRY)
mat("ship_red", "93272a", 0.55, 0.1, "paint",
    [(pbr.chips, dict(colour=(0.3, 0.16, 0.14), amount=0.45, freq=9))], rust=0.1, edge_wear=0.3, **DRY)
mat("ship_black", "131313", 0.55, 0.3, "steel_black", [(pbr.tone, dict(amount=0.3, freq=4)),
    (pbr.rust, dict(amount=0.1, freq=6))], rust=0.05, edge_wear=0.15, grime=0.2, **dict(DRY, dust=0.0))
# Superstructure.
mat("house_white", "bfbbb1", 0.5, 0.05, "paint",
    [(pbr.tone, dict(amount=0.08)), (pbr.plates, dict(w=0.8, h=0.7, seam=0.01, depth=0.003, varied=0.04, rust=0.3)),
     (pbr.rust, dict(amount=0.1, freq=3, streak=0.5)), (pbr.darken, dict(amount=0.18, freq=3))],
    rust=0.08, streaks=0.25, edge_wear=0.25, grime=0.5, **DRY)
mat("house_grey", "85857f", 0.55, 0.15, "paint",
    [(pbr.tone, dict(amount=0.12)), (pbr.ribs, dict(axis=2, step=0.11, height=0.008, dark=0.25)),
     (pbr.rust, dict(amount=0.12, streak=0.5))], rust=0.1, streaks=0.3, edge_wear=0.2, **DRY)
mat("house_dark", "1b1c1d", 0.3, 0.3, "steel_black", [(pbr.tone, dict(amount=0.4, freq=2))], edge_wear=0.1, **DRY)
mat("house_glass", "31506e", 0.12, 0.1, "glass", [(pbr.tone, dict(amount=0.3, freq=3))])
mat("lifeboat", "b5371b", 0.45, 0.0, "paint", [(pbr.tone, dict(amount=0.15, freq=3))], rust=0.0, edge_wear=0.1, **DRY)
# Tanks and pipes.
mat("tank_shell", "33363a", 0.42, 0.55, "steel_dark",
    [(pbr.tone, dict(amount=0.22, freq=1.6)), (pbr.rust, dict(amount=0.12, freq=3)),
     (pbr.scratches, dict(colour=(0.2, 0.2, 0.2), amount=0.3, freq=22))],
    rust=0.08, edge_wear=0.12, grime=0.5, **DRY)
mat("tank_band", "8d8d8a", 0.35, 0.8, "steel", [(pbr.tone, dict(amount=0.15, freq=4))], rust=0.1, **DRY)
mat("tank_red", "5a100d", 0.5, 0.2, "paint", [(pbr.tone, dict(amount=0.25, freq=3))], rust=0.15, **DRY)
mat("hose_copper", "8a4a31", 0.45, 0.6, "copper", [(pbr.tone, dict(amount=0.25, freq=6))], edge_wear=0.3, **DRY)
mat("hose_blue", "1d2a66", 0.4, 0.2, "paint", [(pbr.tone, dict(amount=0.3, freq=6))], rust=0.0, edge_wear=0.05, **DRY)
mat("deck_pipe", "5c5651", 0.42, 0.6, "steel_dark", [(pbr.tone, dict(amount=0.2, freq=4))], rust=0.15, **DRY)
# The small boat.
mat("boat_hull", "433b38", 0.6, 0.3, "steel_dark",
    [(pbr.tone, dict(amount=0.2, freq=1.8)), (pbr.rust, dict(amount=0.12, freq=2.2, colour=(0.13, 0.045, 0.025), streak=0.12)),
     (pbr.scratches, dict(colour=(0.28, 0.12, 0.07), amount=0.35, freq=20))], rust=0.03, streaks=0.05, edge_wear=0.4,
    edge_col=(0.24, 0.10, 0.065), edge_metal=0.2, edge_rough=0.7, grime=0.3, **DRY)
mat("boat_line", "c9c8c2", 0.5, 0.1, "paint", [], rust=0.1, **DRY)
mat("boat_deck", "24211f", 0.75, 0.3, "steel_black",
    [(pbr.plates, dict(w=0.4, h=0.4, seam=0.014, depth=0.004, varied=0.2, rust=0.4, stagger=False)),
     (pbr.tread, dict(cell=0.06, height=0.005, light=0.2))], **DRY)
mat("boat_foredeck", "9a9994", 0.65, 0.3, "steel",
    [(pbr.tone, dict(amount=0.1, freq=4)), (pbr.hammered, dict(height=0.002, freq=30, shade=0.18)),
     (pbr.plates, dict(w=0.32, h=0.32, seam=0.012, depth=0.004, varied=0.06, rust=1.0, stagger=False, rivets=0.012,
                       step=0.1))], rust=0.1, edge_wear=0.2, **DRY)
mat("boat_frame", "643a2c", 0.65, 0.35, "rusty",
    [(pbr.tone, dict(amount=0.25, freq=4)), (pbr.rust, dict(amount=0.35, freq=6, colour=(0.24, 0.08, 0.04)))],
    rust=0.2, edge_wear=0.5, edge_col=(0.42, 0.2, 0.12), **DRY)
mat("boat_mesh", "4b4240", 0.7, 0.4, "steel_dark",
    [(pbr.tread, dict(cell=0.065, height=0.012, light=0.5)), (pbr.rust, dict(amount=0.5, freq=5, colour=(0.15, 0.05, 0.03)))],
    rust=0.3, **DRY)
mat("boat_grey", "5f6161", 0.5, 0.35, "paint",
    [(pbr.tone, dict(amount=0.14, freq=2)), (pbr.hammered, dict(height=0.0015, freq=9)),
     (pbr.chips, dict(colour=(0.40, 0.41, 0.41), amount=0.5, freq=6, metal=0.3)), (pbr.darken, dict(amount=0.3, freq=3))],
    rust=0.05, edge_wear=0.35, edge_col=(0.42, 0.42, 0.41), **DRY)
mat("boat_window", "0f5558", 0.12, 0.1, "glass", [(pbr.tone, dict(amount=0.35, freq=4))])
mat("boat_ring", "b5581f", 0.55, 0.0, "paint", [(pbr.tone, dict(amount=0.15, freq=8))], rust=0.0, edge_wear=0.0, **DRY)
mat("boat_canister", "cfcfca", 0.4, 0.05, "paint", [(pbr.darken, dict(amount=0.2, freq=6))], rust=0.03, **DRY)
mat("boat_silver", "a3a29c", 0.35, 0.75, "steel", [(pbr.tone, dict(amount=0.2, freq=6)),
    (pbr.rust, dict(amount=0.25, freq=7))], rust=0.1, **DRY)
# Buoys, port, bridge.
mat("buoy_orange", "a06a2c", 0.4, 0.35, "paint",
    [(pbr.tone, dict(amount=0.25, freq=5)), (pbr.chips, dict(colour=(0.55, 0.40, 0.20), amount=0.45, freq=7)),
     (pbr.rust, dict(amount=0.25, freq=6))], rust=0.1, edge_wear=0.5, edge_col=(0.55, 0.36, 0.16), **DRY)
mat("buoy_green", "2f8a5a", 0.4, 0.35, "paint",
    [(pbr.tone, dict(amount=0.25, freq=5)), (pbr.chips, dict(colour=(0.3, 0.5, 0.36), amount=0.45, freq=7)),
     (pbr.rust, dict(amount=0.12, freq=6))], rust=0.05, edge_wear=0.8, edge_col=(0.4, 0.68, 0.5), **DRY)
mat("buoy_orange_rib", "6e3510", 0.45, 0.3, "paint", [(pbr.tone, dict(amount=0.3, freq=8))], rust=0.1, edge_wear=0.3, **DRY)
mat("buoy_green_rib", "1c6a40", 0.45, 0.3, "paint", [(pbr.tone, dict(amount=0.3, freq=8))], rust=0.05, edge_wear=0.3, **DRY)
mat("port_wood", "33302d", 0.85, 0.05, "wood",
    [(pbr.wood, dict(grain=0.5)), (pbr.tone, dict(amount=0.25, freq=3)),
     (pbr.rust, dict(amount=0.25, freq=4, colour=(0.05, 0.065, 0.03), low=0.7))], grime=0.7, ground_h=0.5)
mat("port_iron", "3f3833", 0.65, 0.45, "rusty",
    [(pbr.hammered, dict(height=0.003, freq=12)), (pbr.rust, dict(amount=0.45, freq=5))], rust=0.3, edge_wear=0.6)
mat("port_crate", "46433f", 0.5, 0.55, "steel_dark",
    [(pbr.tone, dict(amount=0.25, freq=3)), (pbr.plates, dict(w=0.3, h=0.3, seam=0.012, depth=0.005, varied=0.2, rust=0.6,
                                                             rivets=0.012, step=0.07)),
     (pbr.scratches, dict(colour=(0.45, 0.42, 0.38), amount=0.5, freq=30))], rust=0.25, edge_wear=0.7)
mat("bridge_green", "35502c", 0.6, 0.15, "paint",
    [(pbr.tone, dict(amount=0.2, freq=1.5)), (pbr.plates, dict(w=1.5, h=0.9, seam=0.012, depth=0.004, varied=0.05,
                                                              rivets=0.018, step=0.12)),
     (pbr.chips, dict(colour=(0.10, 0.14, 0.08), amount=0.4, freq=6)), (pbr.rust, dict(amount=0.14, streak=0.3))],
    rust=0.12, edge_wear=0.35, edge_col=(0.22, 0.30, 0.17), grime=0.4)
mat("bridge_deck", "6a6761", 0.88, 0.0, "stone",
    [(pbr.tone, dict(amount=0.1)), (pbr.plates, dict(w=1.32, h=0.34, seam=0.012, depth=0.006, varied=0.09, shift=(0, 0.17),
                                                    only_up=True, stagger=False)),
     (pbr.darken, dict(amount=0.25, freq=2))], grime=0.5, dust=0.1)
mat("bridge_end", "4f3b20", 0.8, 0.1, "rusty", [(pbr.tone, dict(amount=0.3, freq=5))], rust=0.3)
mat("bridge_steel", "8f8d85", 0.45, 0.7, "steel",
    [(pbr.tone, dict(amount=0.2, freq=5)), (pbr.rust, dict(amount=0.25, freq=8))], rust=0.15, edge_wear=0.5)
mat("bridge_clamp", "2f2c28", 0.6, 0.5, "steel_black", [], edge_wear=0.5)
mat("waterway_line", "8faccb", 0.9, 0.0, "paint", [])
for _name, _hex in (("green", "35e04a"), ("yellow", "ffb01f"), ("red", "ff2a1c"), ("blue", "4a6cff")):
    mat("lamp_" + _name, _hex, 0.4, 0.0, "emissive", [], emit=_hex, strength=3)
mat("lamp_port", "e8dcc0", 0.35, 0.0, "emissive", [], emit="ffe2a8", strength=1)

# The pump is Zenith's own; its materials get the same treatment here.
for _name, _cls in (("steel", "steel"), ("steel_dark", "steel_dark"), ("steel_black", "steel_black"),
                    ("steel_light", "steel")):
    pbr.CLASSES[_name] = (_cls, dict(edge_wear=0.3, edge_col=(0.42, 0.39, 0.34)))
    pbr.PATTERNS[_name] = [(pbr.tone, dict(amount=0.2, freq=3)), (pbr.hammered, dict(height=0.002, freq=14)),
                           (pbr.rust, dict(amount=0.3, freq=5)),
                           (pbr.scratches, dict(colour=(0.4, 0.36, 0.3), amount=0.4, freq=30))]

offshore.materials(mat)

WATER = -0.2  # Zenith's water surface
MODELS = {}
SIZES = {"cargo_ship": 2048, "oil_tanker": 2048, "boat": 1024, "indep-boat": 1024, "bridge_base": 1024,
         "bridge_gate": 1024, "buoy": 256, "chain_buoy": 256}


def model(name):
    def wrap(fn):
        MODELS[name] = fn
        return fn
    return wrap


# ---------------------------------------------------------------------------------------------
# Shapes kit has no word for.

def lathe(p, profile, matrix=Matrix.Identity(4), segs=16):
    """A surface of revolution about +Z: `profile` is [(z, radius, material of the strip that starts
    here), ...], outside on the right when walking up it."""
    i = 0
    while i < len(profile) - 1:
        name, j = profile[i][2], i + 1
        while j < len(profile) - 1 and profile[j][2] == name:
            j += 1
        if name is not None:
            bm = bmesh.new()
            rows = []
            for z, r, _n in profile[i:j + 1]:  # one welded surface, so it shades round
                if r < 1e-6:
                    rows.append([bm.verts.new((0, 0, z))] * segs)
                else:
                    rows.append([bm.verts.new((r * math.cos(2 * math.pi * k / segs), r * math.sin(2 * math.pi * k / segs), z))
                                 for k in range(segs)])
            for low, up in zip(rows, rows[1:]):
                for k in range(segs):
                    n = (k + 1) % segs
                    ring = [low[k], low[n], up[n], up[k]]
                    ring = [v for q, v in enumerate(ring) if v is not ring[q - 1]]
                    if len(ring) > 2:
                        bm.faces.new(ring)
            p.merge(bm, name, matrix)
            bm.free()
        i = j


def curve(points, steps=4):
    """A smooth line (Catmull-Rom) through `points`."""
    pts = [Vector(q) for q in points]
    pts = [pts[0] * 2 - pts[1]] + pts + [pts[-1] * 2 - pts[-2]]
    out = []
    for a, b, c, d in zip(pts, pts[1:], pts[2:], pts[3:]):
        for i in range(steps):
            t = i / steps
            out.append(b + (c - a) * (0.5 * t) + (a * 2 - b * 5 + c * 4 - d) * (0.5 * t * t)
                       + (b * 3 - a - c * 3 + d) * (0.5 * t * t * t))
    return out + [pts[-2]]


def line(p, points, radius, name, segs=6, ribbed=0.0):
    """A tube along any line, open at its ends; `ribbed` swells every second ring (a hose)."""
    pts = [Vector(q) for q in points]
    bm = bmesh.new()
    rows, side = [], None
    for i, q in enumerate(pts):
        t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        if side is None:
            side = t.cross(Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0)))
        side = (side - t * side.dot(t)).normalized()
        up = side.cross(t)
        r = radius * (1 + ribbed * (i % 2))
        rows.append([bm.verts.new(tuple(q + side * (r * math.cos(2 * math.pi * k / segs))
                                        + up * (r * math.sin(2 * math.pi * k / segs)))) for k in range(segs)])
    for a, b in zip(rows, rows[1:]):
        for k in range(segs):
            j = (k + 1) % segs
            bm.faces.new([a[k], b[k], b[j], a[j]])
    p.merge(bm, name)
    bm.free()


def strip(p, rows, name, flip=False):
    """Quads between neighbouring rows of points."""
    bm = bmesh.new()
    grid = [[bm.verts.new(tuple(q)) for q in row] for row in rows]
    for a, b in zip(grid, grid[1:]):
        for i in range(len(a) - 1):
            quad = [a[i], a[i + 1], b[i + 1], b[i]]
            if len({tuple(round(c, 5) for c in v.co) for v in quad}) < 3:
                continue
            bm.faces.new(quad[::-1] if flip else quad)
    p.merge(bm, name)
    bm.free()


class Hull:
    """A lofted hull. `plan`: [(y, half width), ...] from stern to bow at the deck's edge. `levels`:
    [(z, stern, bow, width scale), ...] from the deck's edge down: the hull draws in below."""

    def __init__(self, plan, levels, stern_at, bow_at):
        self.plan, self.levels, self.stern_at, self.bow_at = plan, levels, stern_at, bow_at
        self.y0, self.y1 = plan[0][0], plan[-1][0]

    def half(self, y):
        for (a, ha), (b, hb) in zip(self.plan, self.plan[1:]):
            if a <= y <= b:
                return ha + (hb - ha) * (y - a) / (b - a)
        return 0.0

    def at(self, level, y, h, side):
        z, stern, bow, scale = level
        if y > self.bow_at:
            y = self.bow_at + (y - self.bow_at) * (bow - self.bow_at) / (self.y1 - self.bow_at)
        elif y < self.stern_at:
            y = self.stern_at - (self.stern_at - y) * (self.stern_at - stern) / (self.stern_at - self.y0)
        return (side * h * scale, y, z)

    def shell(self, p, names):
        for s in (-1, 1):
            for (a, b), name in zip(zip(self.levels, self.levels[1:]), names):
                strip(p, [[self.at(a, y, h, s) for y, h in self.plan], [self.at(b, y, h, s) for y, h in self.plan]],
                      name, flip=s > 0)

    def wall(self, p, height, thick, outer, rim, inner, floor, y0=-99, y1=99):
        """The bulwark: `height(y)` above the deck's edge, from y0 to y1."""
        z = self.levels[0][0]
        plan = [(y, h) for y, h in self.plan if y0 <= y <= y1]
        for s in (-1, 1):
            out = [Vector((s * h, y, z)) for y, h in plan]
            top = [Vector((s * h, y, z + height(y))) for y, h in plan]
            ins = []
            for i, (y, h) in enumerate(plan):
                a, b = plan[max(i - 1, 0)], plan[min(i + 1, len(plan) - 1)]
                n = Vector((b[0] - a[0], -(b[1] - a[1]), 0)).normalized()  # outwards, for the +x side
                hx = max(h - n.x * thick, 0.0)
                ins.append(Vector((s * hx, y - n.y * thick, z + height(y))))
            low = [Vector((q.x, q.y, floor)) for q in ins]
            strip(p, [top, out], outer, flip=s > 0)
            strip(p, [ins, top], rim, flip=s > 0)
            strip(p, [low, ins], inner, flip=s > 0)

    def deck(self, p, z, name, y0, y1, inset=0.05):
        ys = sorted({y0, y1} | {y for y, _h in self.plan if y0 < y < y1})
        strip(p, [[(-max(self.half(y) - inset, 0), y, z) for y in ys], [(max(self.half(y) - inset, 0), y, z) for y in ys]],
              name, flip=True)


# ---------------------------------------------------------------------------------------------
# Ships. Factorio draws them far bigger than their collision boxes: about 22 long and 4.2 wide.

SHIP = Hull([(-11.05, 0.0), (-11.0, 0.55), (-10.85, 1.05), (-10.6, 1.42), (-10.2, 1.74), (-9.6, 1.98), (-8.8, 2.1),
             (-7.7, 2.12), (-7.0, 2.12), (0.0, 2.12), (7.3, 2.12), (7.9, 2.04), (8.6, 1.78), (9.3, 1.42), (9.9, 1.05),
             (10.4, 0.7), (10.75, 0.42), (10.95, 0.2), (11.05, 0.0)],
            [(0.9, -11.05, 11.05, 1.0), (0.32, -10.75, 10.55, 0.99), (WATER, -10.0, 10.0, 0.95), (-0.7, -8.9, 9.3, 0.8)],
            -7.7, 7.3)
DECK = 0.92


def bollard(p, x, y, z=DECK, r=0.17):
    lathe(p, [(z, r * 0.8, "ship_black"), (z + 0.2, r * 0.75, "ship_black"), (z + 0.27, r * 1.15, "ship_black"),
              (z + 0.34, r * 1.1, "ship_black"), (z + 0.38, r * 0.8, "ship_black"), (z + 0.38, 0, None)], T(x, y, 0), segs=10)


def fence(p, points, z, name, height=0.3, step=0.6):
    """A thin hand rail along a line on the deck."""
    for a, b in zip(points, points[1:]):
        a, b = Vector((*a, z)), Vector((*b, z))
        n = max(1, int(round((b - a).length / step)))
        for h in (height, height * 0.5):
            p.beam(tuple(a + Vector((0, 0, h))), tuple(b + Vector((0, 0, h))), 0.025, 0.025, name)
        for i in range(n + 1):
            q = a + (b - a) * (i / n)
            p.box((q.x, q.y, z + height / 2), (0.03, 0.03, height), name)


def big_hull(p, tanker):
    outer, below, rim = (("tanker_hull", "tanker_below", "tanker_hull") if tanker
                         else ("ship_hull", "ship_below", "ship_rim"))
    fore, aft = ("tanker_deck", "tanker_deck") if tanker else ("ship_deck", "ship_walk")
    SHIP.shell(p, [outer, below, below])
    bow = lambda y: 0.36 * min(1, max(0, (y - 7.25) / 0.5)) + 0.03  # noqa: E731
    stern = lambda y: 0.42 * min(1, max(0, (-7.0 - y) / 0.7)) + 0.03  # noqa: E731
    SHIP.wall(p, bow, 0.1, outer, rim, rim if not tanker else outer, DECK, y0=7.3)
    SHIP.wall(p, stern, 0.1, outer, rim, "ship_black", DECK, y1=-7.0)
    SHIP.wall(p, lambda y: 0.03, 0.09, outer, rim, rim, DECK - 0.04, y0=-7.0, y1=7.3)
    SHIP.deck(p, DECK, fore, 7.3, 10.95)
    SHIP.deck(p, DECK, "tanker_deck" if tanker else "ship_grating", -7.0, 7.3)
    SHIP.deck(p, DECK, aft, -11.0, -7.0)
    inner = [(s * (SHIP.half(y) - 0.05), y) for s in (1,) for y in (7.9, 8.6, 9.3, 9.9, 10.4, 10.85)]
    for s in (-1, 1):
        for i, ((x0, y0), (x1, y1)) in enumerate(zip(inner, inner[1:])):
            p.beam((s * x0, y0, 1.4), (s * x1, y1, 1.4), 0.03, 0.03, rim)
            p.box((s * x0, y0, 1.33), (0.03, 0.03, 0.16), rim)
        # Anchor and its pipe.
        p.box((s * 1.1, 9.75, 0.74), (0.16, 0.24, 0.2), "ship_black", bevel=0.03)
        p.beam((s * 1.17, 9.77, 0.74), (s * 0.88, 9.77, 0.14), 0.09, 0.09, "ship_black")
        p.box((s * 0.9, 9.77, 0.14), (0.12, 0.46, 0.1), "ship_black", bevel=0.03)
    for x in (-1.18, 0.0, 1.18):  # vents behind the bow
        p.cyl((x, 8.65, DECK + 0.28), 0.1, 0.56, "ship_black" if tanker else "ship_red", segs=10)
        p.box((x, 8.7, DECK + 0.6), (0.24, 0.34, 0.12), "ship_black" if tanker else "ship_red", bevel=0.03)
    p.box((0.0, 10.05, DECK + 0.18), (0.32, 0.34, 0.36), "ship_black", bevel=0.05)
    p.cyl((0.62, 9.25, DECK + 0.16), 0.13, 0.3, "ship_brace", segs=12, axis="X")
    for s in (-1, 1):
        p.cyl((0.62 + s * 0.16, 9.25, DECK + 0.16), 0.17, 0.04, "ship_black", segs=12, axis="X")
    line(p, [(0.62, 9.35, DECK + 0.1), (0.5, 9.8, DECK + 0.04), (0.35, 10.35, DECK + 0.05)], 0.02, "ship_brace", segs=4)
    p.slab(-0.05, -10.75, -0.7, 0.05, -10.0, 0.2, "ship_red" if not tanker else "ship_black", bevel=0.02)  # rudder


def bridge_house(p, tanker):
    """The white superstructure: a tall block to starboard, a lower wing to port, its walls dark
    glass on the cargo ship and grey plate on the tanker."""
    wall = "house_grey" if tanker else "house_dark"
    y0, y1, top = -10.0, -7.85, 2.5
    x0, x1 = -0.6, 1.62
    p.slab(x0 + 0.06, y0 + 0.05, DECK, x1 - 0.06, y1 - 0.05, top, wall)
    p.slab(x0 - 0.02, y0, top, x1 + 0.05, y1, top + 0.1, "house_white", bevel=0.02)
    for x in (x0 + 0.03, x1 - 0.03):  # white frames on the walls
        for y in (y0 + 0.02, y0 + 0.72, y0 + 1.43, y1 - 0.04):
            p.box((x, y, (DECK + top) / 2), (0.07, 0.07, top - DECK), "house_white")
        for z in (DECK + 0.06, DECK + 0.8):
            p.box((x, (y0 + y1) / 2, z), (0.06, y1 - y0, 0.06), "house_white")
    for y in (y0 + 0.02, y1 - 0.02):
        for x in (x0 + 0.75, x0 + 1.5):
            p.box((x, y, (DECK + top) / 2), (0.07, 0.07, top - DECK), "house_white")
        p.box(((x0 + x1) / 2, y, DECK + 0.8), (x1 - x0, 0.06, 0.06), "house_white")
        p.box(((x0 + x1) / 2, y, top - 0.12), (x1 - x0, 0.05, 0.24), "house_white")
    # The wheelhouse out over the deck, with its windows.
    p.slab(0.72, y1 - 0.1, 1.72, 1.6, y1 + 0.42, top, "house_white", bevel=0.03)
    p.slab(0.68, y1 - 0.1, top, 1.66, y1 + 0.5, top + 0.1, "house_white", bevel=0.02)
    p.slab(0.79, y1 + 0.41, 2.05, 1.53, y1 + 0.435, 2.4, "house_glass")
    p.slab(1.595, y1 - 0.02, 2.05, 1.62, y1 + 0.36, 2.4, "house_glass")
    p.box((1.61, -8.25, 2.18), (0.03, 0.5, 0.3), "house_glass")
    # The port wing, lower, with its own rail.
    wing = 1.82
    p.slab(-1.95, y0 + 0.15, DECK, x0, y1 - 0.25, wing, wall)
    p.slab(-2.08, y0 + 0.05, wing, x0 + 0.02, y1 - 0.12, wing + 0.08, "house_white", bevel=0.02)
    for x in (-1.98, -1.35):
        for y in (y0 + 0.12, y1 - 0.2):
            p.box((x, y, (DECK + wing) / 2), (0.07, 0.07, wing - DECK), "house_white")
    fence(p, [(-0.7, y1 - 0.18), (-2.02, y1 - 0.18), (-2.02, y0 + 0.12), (-0.7, y0 + 0.12)], wing + 0.08,
          "ship_black" if tanker else "house_white", 0.24, 0.55)
    roof = top + 0.1
    # Low coaming, funnel, hatches, vents, mast and dish on the roof.
    for a, b in (((x0, y0 + 0.02), (x1, y0 + 0.02)), ((x0, y0 + 0.02), (x0, y1)), ((x1 + 0.02, y0), (x1 + 0.02, y1 + 0.4))):
        p.beam((*a, roof + 0.04), (*b, roof + 0.04), 0.05, 0.09, "house_white")
    stripe = "tank_red" if tanker else "ship_black"
    lathe(p, [(roof, 0.27, stripe), (roof + 0.08, 0.25, stripe), (roof + 0.5, 0.23, "ship_black"),
              (roof + 0.55, 0.26, "ship_black"), (roof + 0.63, 0.26, "ship_black"), (roof + 0.63, 0.2, "ship_black"),
              (roof + 0.82, 0.16, "ship_black"), (roof + 0.82, 0.0, None)], T(0.12, -9.62, 0), segs=16)
    p.box((1.05, -9.5, roof + 0.12), (0.34, 0.42, 0.24), "house_grey", bevel=0.05)
    p.cyl((0.3, -8.75, roof + 0.03), 0.16, 0.05, "house_grey", segs=14)
    for i in range(3):
        p.cyl((1.4, -9.0 + 0.16 * i, roof + 0.1), 0.045, 0.2, "ship_black", segs=8)
    p.box((0.0, -8.15, roof + 0.05), (0.5, 0.36, 0.08), "house_grey", bevel=0.02)
    p.tube((0.95, -8.2, roof), (0.95, -8.2, roof + 0.85), 0.03, "house_white", segs=6)
    for z, w in ((0.5, 0.5), (0.7, 0.3)):
        p.beam((0.95 - w / 2, -8.2, roof + z), (0.95 + w / 2, -8.2, roof + z), 0.03, 0.03, "house_white")
    lathe(p, [(0.0, 0.03, "house_white"), (0.05, 0.14, "house_white"), (0.07, 0.13, "house_grey"), (0.02, 0.0, None)],
          T(0.55, -8.9, roof + 0.22) @ R("X", 50), segs=12)
    p.tube((0.55, -8.9, roof), (0.55, -8.9, roof + 0.24), 0.025, "ship_black", segs=5)
    # The lifeboat on its davits, and lockers beside it.
    boat = Part()
    boat.sphere((0, 0, 0), 0.5, "lifeboat", segs=14, rings=8, scale=(1.3, 0.5, 0.42))
    boat.box((0, 0, 0.13), (0.62, 0.34, 0.16), "lifeboat", bevel=0.05)
    p.add_part(boat, T(0.75, y0 - 0.34, 1.62))
    for x in (0.3, 1.2):
        line(p, [(x, y0, 1.35), (x, y0 - 0.2, 1.75), (x, y0 - 0.38, 1.98)], 0.03, "house_white", segs=5)
        p.box((x, y0 - 0.3, 1.36), (0.06, 0.6, 0.06), "house_white")
    p.box((1.25, y0 - 0.22, DECK + 0.18), (0.42, 0.36, 0.36), "house_grey", bevel=0.03)
    for i in range(5):  # the steps down to the stern
        p.box((-0.15, y0 - 0.08 - 0.09 * i, 1.72 - 0.16 * i), (0.42, 0.1, 0.03), "house_white")


@model("cargo_ship")
def cargo_ship():
    p = Part()
    big_hull(p, False)
    ends = []
    for i in range(4):
        y, z = -4.35 + i * 3.4, 1.36
        ends += [y - 1.22, y + 1.22]
        p.slab(-1.34, y - 1.24, DECK, 1.34, y + 1.24, z - 0.1, "ship_black")
        for s in (-1, 1):
            x0, x1 = sorted((s * 0.02, s * 1.32))
            p.slab(x0, y - 1.2, z - 0.12, x1, y + 1.2, z, "ship_hatch", bevel=0.03)
            for a, b in (((x0 + 0.08, y - 1.1), (x1 - 0.08, y + 1.1)), ((x0 + 0.08, y + 1.1), (x1 - 0.08, y - 1.1))):
                p.beam((*a, z + 0.008), (*b, z + 0.008), 0.08, 0.035, "ship_brace")
            for x in (x0 + 0.05, x1 - 0.05):
                p.beam((x, y - 1.16, z + 0.01), (x, y + 1.16, z + 0.01), 0.07, 0.04, "ship_brace")
            for t in (-1.15, 1.15):
                p.beam((x0 + 0.02, y + t, z + 0.01), (x1 - 0.02, y + t, z + 0.01), 0.07, 0.04, "ship_brace")
    for y in ends:  # red bars out to the rail at each hatch end
        for s in (-1, 1):
            p.box((s * 1.74, y, DECK + 0.21), (0.76, 0.11, 0.09), "ship_red")
            p.box((s * 2.03, y, DECK + 0.12), (0.12, 0.13, 0.24), "ship_red", bevel=0.02)
    for s in (-1, 1):  # crane rails
        p.box((s * 1.6, 0.45, DECK + 0.07), (0.1, 13.2, 0.14), "ship_rail")
        p.box((s * 1.6, 0.45, DECK + 0.15), (0.24, 13.2, 0.04), "ship_rail")
        for y in (-6.4, -2.65, 0.75, 4.15, 7.05):
            bollard(p, s * 1.93, y)
    for y in (-2.65, 0.75, 4.15):  # walkways between the hatches
        p.slab(-1.3, y - 0.2, DECK, 1.3, y + 0.2, DECK + 0.09, "ship_walk")
        for t in (-0.36, 0.36):
            p.slab(-1.45, y + t - 0.035, DECK, 1.45, y + t + 0.035, DECK + 0.07, "ship_brace")
        p.box((1.0, y + 0.02, DECK + 0.16), (0.24, 0.2, 0.16), "ship_black", bevel=0.03)
    for y in (-6.75, -6.45, -6.1, 6.9, 7.12):
        p.slab(-1.45, y - 0.05, DECK, 1.45, y + 0.05, DECK + 0.09, "ship_brace")
    bridge_house(p, False)
    return p


@model("oil_tanker")
def oil_tanker():
    p = Part()
    big_hull(p, True)
    d = DECK
    step, first = 2.33, -5.45
    for i in range(6):
        y = first + i * step
        lathe(p, [(d, 1.03, "tank_red"), (d + 0.1, 1.03, "tank_red"), (d + 0.12, 0.9, "tank_shell"),
                  (d + 0.42, 0.9, "tank_band"), (d + 0.47, 0.92, "tank_band"), (d + 0.52, 0.9, "tank_shell"),
                  (d + 0.78, 0.9, "tank_shell"), (d + 1.0, 0.86, "tank_shell"), (d + 1.2, 0.73, "tank_shell"),
                  (d + 1.35, 0.53, "tank_shell"), (d + 1.42, 0.36, "tank_shell"), (d + 1.47, 0.35, "tank_shell"),
                  (d + 1.48, 0.12, "tank_shell"), (d + 1.48, 0.0, None)], T(0, y, 0), segs=20)
        for k in range(10):
            a = math.pi * k / 5
            p.box((0.28 * math.cos(a), y + 0.28 * math.sin(a), d + 1.48), (0.035, 0.035, 0.03), "tank_band")
        p.cyl((0, y, d + 1.53), 0.1, 0.1, "hose_copper", segs=10)
        p.box((0, y, d + 1.6), (0.2, 0.05, 0.04), "ship_red")
        if i < 5:  # the fat pipes on to the next tank
            for x in (-0.42, 0.42):
                p.tube((x, y + 0.7, d + 0.62), (x, y + step - 0.7, d + 0.62), 0.13, "tank_red", segs=10, caps=False)
                for t in (0.86, step - 0.86):
                    p.tube((x, y + t - 0.06, d + 0.62), (x, y + t + 0.06, d + 0.62), 0.19, "tank_shell", segs=12)
            x = 0.12 if i % 2 else -0.12  # a copper hose from dome to dome
            line(p, curve([(x, y + 0.55, d + 1.2), (x * 3, y + 0.95, d + 1.32), (x * 4, y + 1.35, d + 1.12),
                           (x * 5, y + step - 0.86, d + 0.86)], 4), 0.095, "hose_copper", segs=7, ribbed=0.16)
        for s in (-1, 1):
            c = (s * 1.6, y + 0.02)
            lathe(p, [(d, 0.36, "ship_black"), (d + 0.16, 0.40, "tank_shell"), (d + 0.62, 0.42, "tank_shell"),
                      (d + 0.72, 0.36, "tank_shell"), (d + 0.74, 0.27, "tank_shell"), (d + 0.80, 0.26, "tank_shell"),
                      (d + 0.81, 0.09, "tank_band"), (d + 0.85, 0.08, "tank_band"), (d + 0.85, 0.0, None)], T(*c, 0), segs=12)
            p.tube((s * 0.8, y, d + 0.45), (s * 1.25, y, d + 0.45), 0.16, "tank_shell", segs=12, caps=False)
            p.tube((s * 1.0, y, d + 0.45), (s * 1.08, y, d + 0.45), 0.21, "tank_band", segs=12)
            # Copper frames round the small tanks.
            for x in (1.14, 2.0):
                p.tube((s * x, y - 0.45, d + 0.7), (s * x, y + 0.45, d + 0.7), 0.028, "hose_copper", segs=5, caps=False)
            for t in (-0.45, 0.45):
                line(p, [(s * 1.14, y + t, d + 0.05), (s * 1.14, y + t, d + 0.7), (s * 2.0, y + t, d + 0.7),
                         (s * 2.0, y + t, d + 0.05)], 0.028, "hose_copper", segs=5)
            # Hoses from the dome down to the small tank: copper forward, blue aft.
            for t, name, r in ((0.24, "hose_copper", 0.055), (0.38, "hose_copper", 0.055), (-0.3, "hose_blue", 0.05)):
                line(p, curve([(s * 0.5, y + t * 0.9, d + 1.24), (s * 0.95, y + t, d + 1.2), (s * 1.16, y + t * 1.1, d + 0.85),
                               (s * 1.12, y + t * 1.6, d + 0.2)], 3), r, name, segs=4, ribbed=0.25)
        for s in (-1, 1):  # a red valve between tanks
            if i < 5:
                v = (s * 1.18, y + step / 2)
                p.cyl((*v, d + 0.16), 0.1, 0.32, "tank_red", segs=10)
                lathe(p, [(d + 0.36, 0.07, "ship_red"), (d + 0.36, 0.13, "ship_red"), (d + 0.4, 0.13, "ship_red"),
                          (d + 0.4, 0.0, None)], T(*v, 0), segs=12)
    for s in (-1, 1):
        for k, x in enumerate((0.98, 1.1, 1.34, 1.46)):  # deck pipes, gathered into the manifold forward
            line(p, [(s * x, -6.9, d + 0.07), (s * x, 6.45 + 0.1 * k, d + 0.07), (s * (0.2 + 0.14 * k), 6.8 + 0.1 * k, d + 0.09),
                     (s * (0.2 + 0.14 * k), 7.4, d + 0.12)], 0.04, "deck_pipe", segs=6)
        for y in (-6.6, *(first + step * (i + 0.5) for i in range(5)), 7.0):
            bollard(p, s * 1.92, y)
    p.box((0, 7.45, d + 0.14), (1.4, 0.2, 0.28), "tank_band", bevel=0.02)
    line(p, [(-1.1, -6.85, d + 0.05), (-1.1, -6.85, d + 0.26), (1.1, -6.85, d + 0.26), (1.1, -6.85, d + 0.05)], 0.06,
         "deck_pipe", segs=8)
    bridge_house(p, True)
    return p


# ---------------------------------------------------------------------------------------------
# The small boat. The railed one (a wagon, its engine ahead of it) is drawn 2 tiles forward of its
# own position, as the mod's sprite shift does; the free one (a car) is centred.

BOAT = Hull([(-3.05, 0.93), (-2.4, 1.0), (-1.4, 1.1), (-0.6, 1.15), (-0.15, 1.18), (0.7, 1.21), (1.3, 1.2), (1.8, 1.14),
             (2.2, 1.03), (2.55, 0.87), (2.85, 0.65), (3.08, 0.38), (3.2, 0.16), (3.25, 0.0)],
            [(0.52, -3.05, 3.25, 1.0), (0.12, -3.05, 3.05, 0.97), (-0.1, -3.05, 2.8, 0.92), (-0.16, -3.05, 2.72, 0.9),
             (-0.5, -2.9, 2.3, 0.6)], -3.0, 1.3)


def boat_rim(y):
    """The bulwark's height: low aft, a step up at the house, a dip, then up round the bow."""
    marks = [(-3.05, 0.08), (-0.6, 0.12), (-0.15, 0.5), (0.7, 0.46), (1.3, 0.34), (1.8, 0.56), (2.2, 0.66), (3.25, 0.74)]
    for (a, ha), (b, hb) in zip(marks, marks[1:]):
        if a <= y <= b:
            return ha + (hb - ha) * (y - a) / (b - a)
    return marks[-1][1]


def boat_bin(p, y0, y1):
    """An open-topped bin: rusty frame, tread-plate lid sunk in it."""
    w, z = 0.86, 1.16
    p.slab(-w + 0.04, y0 + 0.04, 0.4, w - 0.04, y1 - 0.04, z - 0.09, "boat_mesh")
    for s in (-1, 1):
        p.box((s * (w - 0.055), (y0 + y1) / 2, z - 0.06), (0.11, y1 - y0, 0.12), "boat_frame", bevel=0.015)
        for y in (y0 + 0.06, y1 - 0.06):
            p.box((s * (w - 0.04), y, 0.75), (0.1, 0.1, 0.72), "boat_frame")
            t = 1 if y > (y0 + y1) / 2 else -1  # the lid's chamfered corners
            tri = [(0, 0), (-s * 0.2, 0), (0, -t * 0.13)]
            p.prism(tri if s * t > 0 else tri[::-1], z - 0.1, z - 0.02, "boat_frame",
                    matrix=T(s * (w - 0.1), y - t * 0.03, 0))
    for y in (y0 + 0.045, y1 - 0.045):
        p.box((0, y, z - 0.06), (2 * w, 0.09, 0.12), "boat_frame", bevel=0.015)
        p.box((0, y, 0.46), (2 * w, 0.08, 0.1), "boat_frame")


def small_boat(off):
    p = Part()
    BOAT.shell(p, ["boat_hull", "boat_hull", "boat_line", "boat_hull"])
    BOAT.wall(p, boat_rim, 0.09, "boat_hull", "boat_hull", "boat_hull", 0.3)
    BOAT.deck(p, 0.4, "boat_deck", -3.05, 1.95)
    # A rubbing strake along each side, the transom and the fins it stands between.
    for s in (-1, 1):
        pts = [(s * (BOAT.half(y) + 0.015), y, 0.5) for y in (-3.05, -2.4, -1.4, -0.6, 0.7, 1.3, 1.8, 2.2, 2.55, 2.85, 3.08, 3.2)]
        line(p, pts, 0.045, "boat_hull", segs=5)
        p.box((s * 0.95, -3.16, 0.22), (0.07, 0.34, 0.72), "boat_hull", bevel=0.03)
    p.slab(-0.93, -3.1, -0.45, 0.93, -2.98, 0.5, "boat_hull", bevel=0.02)
    for i in range(4):  # rusty planks at the stern
        p.box((0, -2.9 + 0.085 * i, 0.43), (1.7, 0.06, 0.05), "boat_frame")
    for s in (-1, 1):
        lathe(p, [(0.4, 0.09, "boat_grey"), (0.62, 0.09, "boat_grey"), (0.66, 0.12, "boat_grey"), (0.7, 0.1, "boat_grey"),
                  (0.7, 0, None)], T(s * 0.72, -2.84, 0), segs=10)
    boat_bin(p, -2.6, -1.62)
    boat_bin(p, -1.6, -0.62)
    # Foredeck: pale plates, rusty at the seams, with a step down behind them.
    BOAT.deck(p, 0.86, "boat_foredeck", 2.0, 3.2, inset=0.06)
    p.slab(-1.02, 1.95, 0.4, 1.02, 2.01, 0.86, "boat_deck")
    # The house: a broad casing with a sloped front, the wheelhouse on it.
    p.side_prism([(-0.35, 0.4), (1.72, 0.4), (1.66, 0.72), (1.45, 1.05), (-0.2, 1.16), (-0.35, 0.9)], -0.82, 0.82, "boat_grey")
    p.slab(-0.74, 1.7, 0.4, 0.74, 1.9, 0.68, "boat_grey", bevel=0.03)
    plan = lambda w, a, b, c: [(-w, a), (w, a), (w, b), (w * 0.55, c), (-w * 0.55, c), (-w, b)]  # noqa: E731
    p.prism(plan(0.50, 0.72, 1.22, 1.48), 1.0, 1.3, "boat_grey")
    lean = [(plan(0.50, 0.72, 1.22, 1.48), 1.3), (plan(0.57, 0.70, 1.28, 1.56), 1.66), (plan(0.60, 0.68, 1.30, 1.60), 1.7),
            (plan(0.54, 0.72, 1.24, 1.50), 1.9), (plan(0.47, 0.76, 1.16, 1.40), 1.99)]
    for (a, za), (b, zb), name in zip(lean, lean[1:], ("boat_window", "boat_grey", "boat_deck", "boat_grey")):
        ring = lambda q, z: [(x, y, z) for x, y in q + q[:1]]  # noqa: E731
        strip(p, [ring(a, za), ring(b, zb)], name)
    p.poly([(x, y, lean[-1][1]) for x, y in lean[-1][0]], "boat_grey")
    for (xa, ya), (xb, yb) in zip(lean[0][0], lean[1][0]):  # window posts
        p.beam((xa, ya, 1.29), (xb, yb, 1.68), 0.05, 0.05, "boat_grey")
    p.slab(-0.5, 0.70, 1.28, 0.5, 0.74, 1.68, "boat_grey")
    lathe(p, [(0, 0.04, "boat_silver"), (0.02, 0.075, "boat_silver"), (0.14, 0.08, "boat_silver"), (0.12, 0.06, "boat_window"),
              (0.12, 0, None)], T(0.0, 1.2, 2.14) @ R("X", -80), segs=10)
    p.tube((0.0, 1.16, 1.98), (0.0, 1.16, 2.12), 0.025, "boat_deck", segs=6)
    # The gantry: two raked legs and a beam, exhaust and dish on it.
    for s in (-1, 1):
        x0, x1 = sorted((s * 0.66, s * 0.82))
        p.side_prism([(-0.32, 0.8), (0.55, 0.8), (0.42, 1.15), (0.27, 2.2), (-0.03, 2.2), (-0.12, 1.3)], x0, x1, "boat_grey",
                     bevel=0.02)
    p.slab(-0.86, -0.06, 2.2, 0.86, 0.32, 2.28, "boat_grey", bevel=0.015)
    p.box((0, -0.28, 1.02), (1.3, 0.12, 0.5), "boat_grey", bevel=0.02)
    line(p, curve([(0.42, 0.14, 1.1), (0.42, 0.14, 2.2), (0.42, 0.1, 2.46), (0.44, -0.12, 2.56), (0.46, -0.26, 2.5)], 4), 0.105,
         "boat_silver", segs=10)
    p.cyl((0.46, -0.24, 2.51), 0.085, 0.02, "boat_deck", segs=10, axis="Y")
    lathe(p, [(0, 0.03, "boat_frame"), (0.05, 0.17, "boat_silver"), (0.1, 0.24, "boat_silver"), (0.1, 0.225, "boat_frame"),
              (0.03, 0.0, None)], T(-0.5, 0.1, 2.44) @ R("Y", -55), segs=14)
    p.tube((-0.5, 0.13, 2.26), (-0.5, 0.12, 2.46), 0.03, "boat_deck", segs=6)
    # Mast.
    lathe(p, [(1.05, 0.16, "boat_deck"), (1.6, 0.11, "boat_deck"), (3.5, 0.05, "boat_deck"), (3.95, 0.02, "boat_deck"),
              (3.95, 0, None)], T(0.0, 0.5, 0), segs=10)
    for z, w in ((2.62, 0.5), (3.1, 0.58)):
        p.box((0, 0.5, z), (w, 0.06, 0.06), "boat_deck")
    p.tube((0.27, 0.5, 3.1), (0.27, 0.5, 4.2), 0.012, "boat_deck", segs=4)
    # Rafts, life ring, bow fenders.
    for s in (-1, 1):
        p.cyl((s * 0.93, 0.98, 1.12), 0.14, 0.56, "boat_canister", segs=14, axis="Y", bevel=0.045)
        for y in (0.88, 1.08):
            p.cyl((s * 0.93, y, 1.12), 0.147, 0.03, "boat_deck", segs=14, axis="Y")
        p.box((s * 0.86, 0.98, 0.98), (0.16, 0.4, 0.06), "boat_deck")
        lathe(p, [(0.42, 0.07, "boat_deck"), (0.48, 0.1, "boat_deck"), (0.62, 0.1, "boat_deck"), (0.68, 0.05, "boat_deck"),
                  (0.7, 0, None)], T(s * 0.93, 1.62, 0.02), segs=10)
    ring = [(0.03, 0.10, "boat_ring"), (0.0, 0.13, "boat_ring"), (0.03, 0.165, "boat_ring"), (0.06, 0.13, "boat_ring"),
            (0.03, 0.10, None)]
    lathe(p, [(z, r, n) for z, r, n in ring[1:3]] + [(0.06, 0.13, "boat_ring"), (0.03, 0.10, None)],
          T(0.82, 0.14, 1.35) @ R("Y", 90), segs=16)
    p.transform(T(0, off, 0))
    return p


@model("boat")
def boat():
    return small_boat(2.0)


@model("indep-boat")
def indep_boat():
    return small_boat(0.0)


# The engines are locomotives Factorio never draws (the ship's sprite covers them): a speck under
# the water, so the client has a model and shows no placeholder box.

def hidden():
    p = Part()
    p.box((0.0, 0.0, -0.9), (0.02, 0.02, 0.02), "waterway_line")
    return p


FLAT = {"cargo_ship_engine", "boat_engine", "invisible-chain-signal", "invisible-rail", "legacy-invisible-rail"}
for _name in FLAT:
    MODELS[_name] = hidden


# ---------------------------------------------------------------------------------------------
# Buoys (rail signals). The mod draws them one tile west of the signal's position when it faces
# north. A faceted ring with a lattice mast in it; the signal's lamp is at the top of the mast.

def buoy_shape(name, mast, lamps):
    at = T(-1.0, 0, 0)
    base = Part("ring")
    base.sharp_angle = 12.0
    w = WATER
    lathe(base, [(w - 0.12, 0.26, name), (w - 0.04, 0.34, name), (w + 0.09, 0.355, name), (w + 0.21, 0.27, name + "_rib"),
                 (w + 0.25, 0.205, name), (w + 0.21, 0.165, "ship_black"), (w + 0.04, 0.16, "ship_black"),
                 (w + 0.04, 0, None)], at, segs=12)
    for k in range(12):  # raised ribs between the facets
        a = 2 * math.pi * k / 12
        c, s = math.cos(a), math.sin(a)
        base.beam((-1 + 0.352 * c, 0.352 * s, w - 0.02), (-1 + 0.352 * c, 0.352 * s, w + 0.09), 0.035, 0.03, name + "_rib", up=(c, s, 0))
        base.beam((-1 + 0.35 * c, 0.35 * s, w + 0.09), (-1 + 0.265 * c, 0.265 * s, w + 0.215), 0.035, 0.025, name + "_rib", up=(c, s, 0.8))
    p = Part()
    top = w + 0.1 + mast
    lathe(p, [(w + 0.04, 0.15, "ship_black"), (w + 0.17, 0.125, "ship_black"), (w + 0.17, 0, None)], at, segs=10)
    for dx in (-1, 1):
        for dy in (-1, 1):
            p.beam((-1 + dx * 0.075, dy * 0.075, w + 0.12), (-1 + dx * 0.058, dy * 0.058, top), 0.035, 0.035, "ship_black")
    n = max(2, int(mast / 0.17))
    for i in range(1, n + 1):
        z = w + 0.12 + (top - w - 0.12) * i / n
        p.box((-1, 0, z), (0.165, 0.165, 0.03), "ship_black")
    p.box((-1, 0, top + 0.05), (0.13, 0.13, 0.1), "ship_black", bevel=0.02)
    lathe(p, [(top + 0.1, 0.045, "ship_black"), (top + 0.12, 0.055, "ship_black"), (top + 0.12, 0, None)], at, segs=8)
    parts = [base, p]
    for lamp in lamps:
        lit = Part("anim_lit_" + lamp)
        lit.sphere((-1, 0, top + 0.155), 0.06, "lamp_" + lamp, segs=8, rings=5)
        parts.append(lit)
    return parts


@model("buoy")
def buoy():
    return buoy_shape("buoy_orange", 0.95, ("green", "yellow", "red"))


@model("chain_buoy")
def chain_buoy():
    return buoy_shape("buoy_green", 0.6, ("green", "yellow", "red", "blue"))


# ---------------------------------------------------------------------------------------------
# Port (train stop): a slim timber tower one tile east of its position, a sheet-iron box on top.

@model("port")
def port():
    p = Part()
    x, h = 1.0, 0.235
    for dx in (-1, 1):
        for dy in (-1, 1):
            p.beam((x + dx * h, dy * h, WATER - 0.35), (x + dx * h, dy * h, 2.85), 0.125, 0.125, "port_wood", bevel=0.015)
    levels = (0.0, 0.62, 1.24, 1.86, 2.48)
    out = h + 0.07
    for i, z in enumerate(levels):
        for s in (-1, 1):
            up = levels[i + 1] if i + 1 < len(levels) else 2.8
            f = s if i % 2 else -s
            p.beam((x - f * (h + 0.05), s * out, z), (x + f * (h + 0.05), s * out, up), 0.085, 0.05, "port_wood", up=(0, s, 0))
            p.beam((x + s * out, -f * (h + 0.05), z), (x + s * out, f * (h + 0.05), up), 0.085, 0.05, "port_wood", up=(s, 0, 0))
            for q in (-1, 1):
                p.cyl((x + q * h, s * (out + 0.035), z if q == -f else up), 0.045, 0.05, "port_iron", segs=7, axis="Y")
                p.cyl((x + s * (out + 0.035), q * h, z if q == -f else up), 0.045, 0.05, "port_iron", segs=7, axis="X")
    for z in (-0.12, 0.62, 1.86):
        for s in (-1, 1):
            p.box((x, s * (h - 0.01), z), (2 * h, 0.06, 0.09), "port_wood")
            p.box((x + s * (h - 0.01), 0, z), (0.06, 2 * h, 0.09), "port_wood")
    p.slab(x - 0.32, -0.32, 2.74, x + 0.32, 0.32, 3.34, "port_crate", bevel=0.03)
    for s in (-1, 1):  # straps, and a hook on each face
        p.box((x, s * 0.325, 2.80), (0.66, 0.03, 0.05), "port_iron")
        p.box((x + s * 0.325, 0, 2.80), (0.03, 0.66, 0.05), "port_iron")
        p.box((x, s * 0.325, 3.28), (0.66, 0.03, 0.05), "port_iron")
        p.box((x + s * 0.325, 0, 3.28), (0.03, 0.66, 0.05), "port_iron")
        p.beam((x - 0.18, s * 0.335, 2.98), (x + 0.12, s * 0.335, 3.12), 0.09, 0.03, "port_iron", up=(0, s, 0))
    p.slab(x - 0.24, -0.24, 3.34, x + 0.24, 0.24, 3.38, "port_iron", bevel=0.01)
    lathe(p, [(3.38, 0.15, "lamp_port"), (3.52, 0.14, "lamp_port"), (3.57, 0.08, "lamp_port"), (3.57, 0, None)], T(x, 0, 0), segs=12)
    for k in range(4):
        a = math.pi / 4 + math.pi / 2 * k
        c, s = math.cos(a), math.sin(a)
        p.beam((x + 0.17 * c, 0.17 * s, 3.36), (x + 0.15 * c, 0.15 * s, 3.6), 0.03, 0.03, "port_iron", up=(c, s, 0))
    p.box((x, 0, 3.61), (0.26, 0.26, 0.03), "port_iron", bevel=0.01)
    return p


# ---------------------------------------------------------------------------------------------
# Ship pumps (1x4). The mod draws Factorio's own pump on the land half and nothing over the water,
# so this is Zenith's own pump there, with the mark that tells the two apart on its frame.

def ship_pump(land, name):
    """`land`: -1 the pump stands on the south half, 1 on the north half."""
    parts = kit.as_parts(circuits.pump())
    for part in parts:
        part.transform(T(0, land, 0))
        part.pivot = part.pivot + Vector((0, land, 0))
    for s in (-1, 1):
        parts[0].box((s * 0.455, land, 0.62), (0.035, 0.34, 0.1), name, bevel=0.01)
    # A footing under the frame, down past the water's surface (0.2 below the ground): the pumps can be
    # placed on water, where they would hang over it. On land it is under the ground.
    parts[0].slab(-0.34, land - 0.46, -0.3, 0.34, land + 0.46, 0.01, "steel_dark", bevel=0.02)
    return parts


mat("pump_blue", "2f5f8f", 0.5, 0.05, "paint", [(pbr.chips, dict(amount=0.4, freq=9))])
mat("pump_green", "4f7a35", 0.5, 0.05, "paint", [(pbr.chips, dict(amount=0.4, freq=9))])


@model("ship-loading-pump")
def loading_pump():
    return ship_pump(-1, "pump_blue")


@model("ship-unloading-pump")
def unloading_pump():
    return ship_pump(1, "pump_green")


# ---------------------------------------------------------------------------------------------
# Rail bridge: two 6-tile leaves over the waterway, the track east-west when facing north.

def bridge_deck(cx, cy):
    """Deck centred on (cx, cy); the ships' channel is 3 tiles west of its centre."""
    p = Part()
    x0, x1, half = cx - 6.0, cx + 6.0, 1.5
    for a, b in ((x0, cx - 0.02), (cx + 0.02, x1)):
        p.slab(a + 0.26, cy - half + 0.2, -0.16, b - 0.26, cy + half - 0.2, 0.03, "bridge_deck")
        for e0, e1 in ((a, a + 0.26), (b - 0.26, b)):
            p.slab(e0, cy - half + 0.2, -0.16, e1, cy + half - 0.2, 0.025, "bridge_end")
        for s in (-1, 1):  # box girders with a lip
            p.slab(a, cy + s * (half - 0.1) - 0.13, -0.34, b, cy + s * (half - 0.1) + 0.13, 0.20, "bridge_green", bevel=0.02)
            p.slab(a, cy + s * (half + 0.03) - 0.05, -0.36, b, cy + s * (half + 0.03) + 0.05, -0.28, "bridge_green")
        n = 18
        for i in range(n):  # steel sleepers, clamped at both rails
            x = a + (b - a) * (i + 0.5) / n
            p.box((x, cy, 0.055), (0.12, 1.66, 0.05), "bridge_steel")
            for s in (-1, 1):
                p.box((x, cy + s * rails.GAUGE, 0.085), (0.15, 0.24, 0.045), "bridge_clamp")
    for s in (-1, 1):
        y = cy + s * rails.GAUGE
        p.slab(x0, y - 0.04, 0.05, x1, y + 0.04, 0.1, "bridge_steel")
        p.slab(x0, y - 0.026, 0.1, x1, y + 0.026, 0.17, "bridge_steel")
        # The lifting linkage along each side: brackets, pins and the long arm.
        y = cy + s * (half + 0.24)
        for x in (cx - 2.2, cx + 2.2):
            p.prism([(-0.34, -0.30), (0.34, -0.30), (0.17, 0.26), (-0.17, 0.26)], -0.06, 0.06, "bridge_green",
                    matrix=T(x, cy + s * (half + 0.10), 0) @ R("X", 90))
            p.cyl((x, y, 0.08), 0.15, 0.26, "bridge_clamp", segs=14, axis="Y")
            p.cyl((x, y + s * 0.03, 0.08), 0.09, 0.27, "bridge_steel", segs=12, axis="Y")
        for z in (-0.02, 0.18):
            p.beam((cx - 2.2, y, z), (cx + 2.2, y, z), 0.13, 0.06, "bridge_green")
        p.beam((cx - 2.2, y, 0.08), (cx + 2.2, y, 0.08), 0.06, 0.16, "bridge_clamp")
        for x in (cx - 2.2, cx + 2.2):
            p.box((x + math.copysign(0.18, x - cx), y, 0.08), (0.14, 0.2, 0.3), "bridge_green", bevel=0.03)
    for x in (x0 + 0.3, cx - 4.3, cx - 1.6, x1 - 0.3):
        for s in (-1, 1):
            p.cyl((x, cy + s * 0.95, -0.5), 0.2, 0.7, "concrete", segs=10)
    return p


@model("bridge_gate")
def bridge_gate():
    return bridge_deck(1.5, -0.5)


@model("bridge_base")
def bridge_base():
    return bridge_deck(1.0, 0.0)


# ---------------------------------------------------------------------------------------------
# Waterways: a pale line on the water along each rail piece's centre line.

def waterway(piece):
    p = Part()
    track = rails.Track(piece)
    rails.sweep(p, track, [(-0.05, 0.0), (0.05, 0.0), (0.05, 0.012), (-0.05, 0.012)], "waterway_line",
                z=WATER + 0.02)
    return p


for _piece, _proto in (("straight", "straight-waterway"), ("half-diagonal", "half-diagonal-waterway"),
                       ("curved-a", "curved-waterway-a"), ("curved-b", "curved-waterway-b"),
                       ("legacy-straight", "legacy-straight-waterway"), ("legacy-curved", "legacy-curved-waterway")):
    for _suffix in ("", "-ne"):
        FLAT.add(_proto + _suffix)
        MODELS[_proto + _suffix] = (lambda piece=_piece + _suffix: waterway(piece))


offshore.add(globals())  # the companion mods: oil rig, offshore oil, floating electric pole


def main():
    os.makedirs(OUT, exist_ok=True)
    for name in args or sorted(MODELS):
        parts = kit.as_parts(MODELS[name]())
        path = os.path.join(OUT, name + ".glb")
        noblender.export(parts, path)
        if name in FLAT:
            pbr.plain(path)
        else:
            pbr.bake(path, SIZES.get(name, 512))
        print("%-28s %6d tris  %5d KB" % (name, sum(p.triangles() for p in parts), pbr.size_kb(path)), flush=True)


if __name__ == "__main__":
    main()
