#!/usr/bin/env python3
"""Builds this add-on's models with Zenith's model tools (tools/models/noblender.py + kit.py).

    python tools/make_models.py --zenith <Zenith repo> [names...]

Needs numpy and Pillow. Blender is not used. Textures are procedural (tools/pbr.py). Shapes follow the footprints and fluid connections in the
Fluid Must Flow mod's Lua and were sized by eye against its sprites; no sprite is traced, sampled
or copied into a model.

Axes here are kit's: x east, y north, z up, 1 unit = 1 tile, origin at the footprint's centre.
Every model faces north (the mod's direction 0); the client turns it.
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
import numpy as np  # noqa: E402
import kit  # noqa: E402
from kit import Part, R, T  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

sys.path.insert(0, HERE)
import pbr  # noqa: E402

pbr.install()

RADIUS = 0.6      # barrel radius
COLLAR = 0.645    # the dark sleeve behind each flange
FLANGE = 0.775    # flange radius
H = 0.78          # height of the duct's axis: the flange rests on the ground
GOLD = (0.42, 0.29, 0.15)   # what shows in a scratch
PALE = (0.50, 0.46, 0.40)


def mat(*a, **k):
    pbr.material(kit, *a, **k)


PATTERNS_FACE = [(pbr.tone, dict(amount=0.2, freq=2)), (pbr.hammered, dict(height=0.002, freq=19)),
                 (pbr.rust, dict(amount=0.35, freq=5, colour=(0.12, 0.055, 0.025))),
                 (pbr.scratches, dict(colour=PALE, amount=0.5, freq=30))]


def polar(s):
    """Radius and angle on a duct's end face, about its axis."""
    across = np.where(np.abs(s.n[:, 0]) > 0.5, s.p[:, 2], s.p[:, 0])
    up = s.p[:, 1] - H
    return np.hypot(across, up), np.arctan2(up, across)


def end_bolts(s, radius=0.688, count=14, size=0.032):
    r, a = polar(s)
    k = np.round(a / (2 * np.pi) * count - 0.5) + 0.5
    off = np.hypot(r * np.cos(a - k * 2 * np.pi / count) - radius, r * np.sin(a - k * 2 * np.pi / count))
    m = 1 - pbr.smooth(off, size * 0.8, size)
    s.h += 0.02 * m
    pbr.paint_over(s, m, (0.035, 0.028, 0.022), 0.5, 0.6)
    s.col = s.col * (1 - 0.55 * pbr.smooth(off, size * 1.5, size) * (1 - m))[:, None]


def dial_relief(s):
    """A ring of bolts, eight lugs and a hub, raised from a dark plate."""
    r, a = polar(s)
    turn = np.abs(((a / (2 * np.pi) * 8) % 1) - 0.5) * 2 * np.pi / 8  # angle off a lug's middle
    lug = pbr.smooth(r, 0.235, 0.25) * (1 - pbr.smooth(r, 0.385, 0.40)) * (1 - pbr.smooth(turn * r, 0.085, 0.10))
    rim = pbr.smooth(r, 0.415, 0.425) * (1 - pbr.smooth(r, 0.48, 0.49))
    hub = 1 - pbr.smooth(np.abs(r - 0.14), 0.022, 0.032)
    core = 1 - pbr.smooth(r, 0.09, 0.10)
    up = np.maximum(np.maximum(lug, rim), np.maximum(hub, core * 0.6))
    s.h += 0.022 * up
    s.col = s.col * (0.28 + 0.72 * up)[:, None]
    s.cavity = s.cavity * (0.55 + 0.45 * up)
    end_bolts(s, radius=0.45, count=12, size=0.022)


mat("duct_steel", "6c6359", 0.45, 0.7, "steel",
    [(pbr.tone, dict(amount=0.16)), (pbr.hammered, dict(height=0.001, freq=13)),
     (pbr.rust, dict(amount=0.32, freq=3.2, colour=(0.21, 0.105, 0.045))),
     (pbr.scratches, dict(colour=GOLD, amount=0.55, freq=26)), (pbr.scratches, dict(colour=PALE, amount=0.3, freq=34))],
    rust=0.12, grime=0.55, streaks=0.1, edge_wear=0.2, edge_col=(0.40, 0.35, 0.28))
mat("duct_dark", "362c24", 0.55, 0.55, "steel_dark",
    [(pbr.tone, dict(amount=0.2)), (pbr.hammered, dict(height=0.002, freq=17)),
     (pbr.rust, dict(amount=0.4, freq=4, colour=(0.13, 0.06, 0.03))),
     (pbr.scratches, dict(colour=(0.30, 0.22, 0.14), amount=0.45, freq=30))], rust=0.25, edge_wear=0.4, edge_col=(0.34, 0.27, 0.20))
mat("duct_flange", "4c3d2e", 0.48, 0.65, "steel_dark",
    [(pbr.tone, dict(amount=0.2, freq=2)), (pbr.hammered, dict(height=0.002, freq=19)),
     (pbr.rust, dict(amount=0.35, freq=5, colour=(0.12, 0.055, 0.025))),
     (pbr.scratches, dict(colour=PALE, amount=0.5, freq=30))],
    rust=0.2, edge_wear=0.5, edge_col=(0.46, 0.36, 0.25))
mat("duct_disc", "675a4a", 0.42, 0.7, "steel",
    [(pbr.tone, dict(amount=0.2, freq=3)), (pbr.rust, dict(amount=0.35, freq=6)),
     (pbr.scratches, dict(colour=PALE, amount=0.6, freq=52))], rust=0.2, grime=0.8, edge_wear=0.4, edge_col=(0.46, 0.38, 0.28))
mat("duct_face", "4c3d2e", 0.48, 0.65, "steel_dark", PATTERNS_FACE + [(end_bolts, dict())],
    rust=0.2, edge_wear=0.3, edge_col=(0.46, 0.36, 0.25))
mat("duct_dial", "7a6c59", 0.45, 0.7, "steel",
    [(pbr.tone, dict(amount=0.2, freq=3)), (pbr.rust, dict(amount=0.3, freq=6)),
     (pbr.scratches, dict(colour=PALE, amount=0.4, freq=34)), (dial_relief, dict())],
    rust=0.15, grime=0.5, edge_wear=0.0)
mat("duct_yellow", "9c731d", 0.55, 0.15, "paint",
    [(pbr.tone, dict(amount=0.18, freq=3)), (pbr.chips, dict(colour=(0.16, 0.12, 0.08), amount=0.3, freq=9)),
     (pbr.darken, dict(amount=0.45, freq=5))], rust=0.1, streaks=0.0, edge_wear=0.0, dust=0.05, edge_col=(0.40, 0.30, 0.12))
mat("duct_body", "60574c", 0.45, 0.6, "steel",
    [(pbr.tone, dict(amount=0.16, freq=2)), (pbr.hammered, dict(height=0.001, freq=15)),
     (pbr.rust, dict(amount=0.45, freq=2.8, colour=(0.20, 0.10, 0.045), streak=0.35)),
     (pbr.scratches, dict(colour=GOLD, amount=0.5, freq=28)), (pbr.scratches, dict(colour=PALE, amount=0.35, freq=36))],
    rust=0.15, grime=0.6, edge_wear=0.35, edge_col=(0.45, 0.40, 0.33))
mat("duct_pipe", "7d766b", 0.32, 0.85, "steel",
    [(pbr.tone, dict(amount=0.12, freq=3)), (pbr.rust, dict(amount=0.25, freq=5)),
     (pbr.scratches, dict(colour=PALE, amount=0.3, freq=34))], rust=0.1, edge_wear=0.15, edge_col=(0.42, 0.38, 0.32))
mat("duct_hole", "15120f", 0.85, 0.1, "steel_black", [], grime=0.2, dust=0.0, edge_col=(0.02, 0.018, 0.015), edge_wear=0.0, rust=0.0)
mat("duct_bolt", "241d17", 0.5, 0.6, "steel_black", [], edge_wear=0.0, dust=0.05, edge_col=(0.08, 0.06, 0.05))
mat("duct_sign", "d9cfb8", 0.6, 0.05, "paint",
    [(pbr.chips, dict(colour=(0.2, 0.15, 0.1), amount=0.35, freq=12)), (pbr.darken, dict(amount=0.3, freq=6))],
    rust=0.1, dust=0.05)

SEGS = 24
MODELS = {}


def model(name):
    def wrap(fn):
        MODELS[name] = fn
        return fn
    return wrap


def lathe(p, profile, matrix=Matrix.Identity(4), segs=SEGS, a0=0.0, a1=360.0, flip=False):
    """A surface of revolution about +Z: `profile` is [(z, radius, material of the strip that starts
    here), ...], outside on the right when walking up it (`flip`: on the left). `a1 - a0` under 360
    leaves the sides open."""
    full = abs(a1 - a0 - 360) < 1e-6
    count = segs if full else segs + 1
    for (z0, r0, name), (z1, r1, _n) in zip(profile, profile[1:]):
        if name is None:
            continue
        bm = bmesh.new()
        rows = []
        for z, r in ((z0, r0), (z1, r1)):
            if r < 1e-6:
                rows.append([bm.verts.new((0, 0, z))] * count)
            else:
                rows.append([bm.verts.new((r * math.cos(math.radians(a0 + (a1 - a0) * k / segs)),
                                           r * math.sin(math.radians(a0 + (a1 - a0) * k / segs)), z))
                             for k in range(count)])
        for k in range(segs):
            j = (k + 1) % count
            ring = [rows[0][k], rows[0][j], rows[1][j], rows[1][k]]
            ring = [v for i, v in enumerate(ring) if v is not ring[i - 1]]
            if len(ring) > 2:
                bm.faces.new(ring[::-1] if flip else ring)
        p.merge(bm, name, matrix)
        bm.free()


def facing(x, y, z, direction):
    """Local +Z turned to the horizontal unit vector `direction`, at (x, y, z)."""
    turn = math.degrees(math.atan2(-direction[0], direction[1]))
    return T(x, y, z) @ R("Z", turn) @ R("X", -90)


def bolts(p, matrix, z, radius, count, size=0.042, tall=0.035, name="duct_bolt"):
    """Five-sided bolt heads on a ring, without the end that is out of sight."""
    for k in range(count):
        a = 2 * math.pi * (k + 0.5) / count
        c, s = radius * math.cos(a), radius * math.sin(a)
        bm = bmesh.new()
        rows = [[bm.verts.new((c + size * math.cos(1.2566 * i + a), s + size * math.sin(1.2566 * i + a), z + dz))
                 for i in range(5)] for dz in (-tall / 2, tall / 2)]
        for i in range(5):
            j = (i + 1) % 5
            bm.faces.new([rows[0][i], rows[0][j], rows[1][j], rows[1][i]])
        bm.faces.new(rows[1])
        p.merge(bm, name, matrix)
        bm.free()


def dial(p, matrix):
    """The face inside an open duct end: a dark groove round a disc. Lugs and bolts are relief."""
    lathe(p, [(-0.05, 0.60, "duct_hole"), (-0.05, 0.50, "duct_hole"), (-0.015, 0.49, "duct_dial"),
              (-0.015, 0.0, None)], matrix)


def duct_end(p, x, y, collar=0.36, neck=RADIUS):
    """A flanged duct end whose face is at (x, y), away from the footprint's centre: the flange, its
    bolts, the dial inside it and the dark sleeve behind it."""
    d = Vector((x, y, 0)).normalized()
    m = facing(x, y, H, (d.x, d.y))
    lathe(p, [(-0.05, 0.60, "duct_dark"), (0.0, 0.625, "duct_face"),
              (0.0, 0.75, "duct_flange"), (-0.02, FLANGE, "duct_flange"), (-0.08, FLANGE, "duct_flange"),
              (-0.10, 0.74, "duct_flange"), (-0.115, 0.69, "duct_dark"), (-0.115, COLLAR, "duct_dark"),
              (-collar, COLLAR - 0.004, "duct_hole"), (-collar, neck - 0.01, None)], m, flip=True)
    dial(p, m)
    bolts(p, m @ R("X", 180), 0.13, 0.70, 12, size=0.036, tall=0.05)


def barrel(p, y0, y1, radius=RADIUS, name="duct_steel", axis=(0, 1)):
    m = facing(0, 0, H, axis)
    lathe(p, [(y0, radius, name), (y1, radius, None)], m)


def sweep_tube(p, points, radius, name, segs=SEGS, caps=False):
    """A round tube along `points` (all in one vertical plane or the ground plane), mitred."""
    pts = [Vector(q) for q in points]
    bm = bmesh.new()
    rows = []
    for i, q in enumerate(pts):
        t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        side = t.cross(Vector((0, 0, 1)))
        if side.length < 1e-6:
            side = Vector((1, 0, 0))
        side = side.normalized()
        up = side.cross(t).normalized()
        rows.append([bm.verts.new(tuple(q + side * (radius * math.cos(2 * math.pi * k / segs))
                                        + up * (radius * math.sin(2 * math.pi * k / segs))))
                     for k in range(segs)])
    for a, b in zip(rows, rows[1:]):
        for k in range(segs):
            j = (k + 1) % segs
            bm.faces.new([a[k], b[k], b[j], a[j]])
    if caps:
        bm.faces.new(list(reversed(rows[0])))
        bm.faces.new(rows[-1])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    p.merge(bm, name)
    bm.free()


def ring(p, y, half, radius, name, inner=RADIUS):
    """A band round a north-south barrel."""
    lathe(p, [(y - half, inner - 0.01, name), (y - half + 0.006, radius, name),
              (y + half - 0.006, radius, name), (y + half, inner - 0.01, None)],
          facing(0, 0, H, (0, 1)))


STRIPS = (0, 45, 90, 135, 180, 225, 315)


def straight(length, bands, collar=0.42):
    """A straight duct: steel barrel, yellow strips along it held down by dark bands."""
    p = Part()
    half = length / 2
    barrel(p, -half + collar - 0.03, half - collar + 0.03)
    for y in (-half, half):
        duct_end(p, 0, y, collar)
    for deg in STRIPS:
        m = T(0, 0, H) @ R("Y", 90 - deg)
        p.box((0, 0, RADIUS + 0.003), (0.15, length - 2 * collar + 0.02, 0.04), "duct_yellow", matrix=m)
    for y in bands:
        ring(p, y, 0.05, RADIUS + 0.045, "duct_dark")
    return p


@model("duct")
def duct():
    return straight(2.0, (-0.2, 0.2))


@model("duct-long")
def duct_long():
    return straight(4.0, (-1.2, -0.72, -0.24, 0.24, 0.72, 1.2))


@model("duct-small")
def duct_small():
    p = Part()
    barrel(p, -0.2, 0.2)
    for y in (-0.5, 0.5):
        duct_end(p, 0, y, 0.36)
    return p


def bend_points(start, centre, radius, a0, a1, stop, steps=12):
    pts = [start]
    for i in range(steps + 1):
        a = math.radians(a0 + (a1 - a0) * i / steps)
        pts.append((centre[0] + radius * math.cos(a), centre[1] + radius * math.sin(a)))
    pts.append(stop)
    return pts


@model("duct-curve")
def duct_curve():
    """North to west: sleeves at both ends and a tight elbow between them."""
    p = Part()
    r = 0.64
    pts = bend_points((0, 1 - 0.33), (-r, r), r, 0, -90, (-1 + 0.33, 0))
    sweep_tube(p, [(x, y, H) for x, y in pts], RADIUS, "duct_steel")
    duct_end(p, 0, 1)
    duct_end(p, -1, 0)
    return p


def saddle(p, a, b):
    """The weld bead where a branch along +a meets the run along b (unit axes on the ground)."""
    pts = []
    for k in range(SEGS + 1):
        t = 2 * math.pi * k / SEGS
        across, up = RADIUS * math.cos(t), RADIUS * math.sin(t)
        out = abs(across)  # two equal cylinders meet along two flat ellipses
        pts.append((a[0] * out + b[0] * across, a[1] * out + b[1] * across, H + up))
    for q0, q1 in zip(pts, pts[1:]):
        if (Vector(q1) - Vector(q0)).length > 1e-6:
            p.tube(q0, q1, 0.014, "duct_disc", segs=5, caps=False)


def branch(p, d):
    """Half a barrel from the centre out to a duct end, cut on the mitre with its neighbours."""
    bm = bmesh.new()
    rows = []
    b = (-d[1], d[0])
    for at in (None, 0.7):
        row = []
        for k in range(SEGS):
            t = 2 * math.pi * k / SEGS
            across, up = RADIUS * math.cos(t), RADIUS * math.sin(t)
            out = abs(across) if at is None else at
            row.append(bm.verts.new((d[0] * out + b[0] * across, d[1] * out + b[1] * across, H + up)))
        rows.append(row)
    for k in range(SEGS):
        j = (k + 1) % SEGS
        bm.faces.new([rows[0][k], rows[0][j], rows[1][j], rows[1][k]])
    p.merge(bm, "duct_steel")
    bm.free()


@model("duct-t-junction")
def duct_t():
    """North, east and west."""
    p = Part()
    # The run is whole; the branch starts where it leaves the run.
    m = facing(0, 0, H, (1, 0))
    lathe(p, [(-0.7, RADIUS, "duct_steel"), (0.7, RADIUS, None)], m)
    branch(p, (0, 1))
    saddle(p, (0, 1), (1, 0))
    for x, y in ((-1, 0), (1, 0), (0, 1)):
        duct_end(p, x, y)
    return p


@model("duct-cross")
def duct_cross():
    p = Part()
    for d in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        branch(p, d)
        duct_end(p, *d)
    for d in ((0, 1), (0, -1)):
        saddle(p, d, (1, 0))
    return p


@model("duct-underground")
def duct_underground():
    """Connects to the north and dives into the ground towards the south."""
    p = Part()
    y0, bend = 0.42, 0.66
    pts = [(0, 0.7, H)]
    for i in range(13):
        a = math.radians(90 * i / 12)
        pts.append((0, y0 - bend * math.sin(a), H - bend + bend * math.cos(a)))
    pts.append((0, y0 - bend, -0.05))
    sweep_tube(p, pts, RADIUS, "duct_steel")
    duct_end(p, 0, 1, 0.34)
    m = T(0, y0 - bend, 0)
    lathe(p, [(0.0, FLANGE + 0.02, "duct_flange"), (0.08, FLANGE + 0.02, "duct_flange"),
              (0.1, FLANGE, "duct_flange"), (0.1, 0.64, "duct_hole"), (0.07, 0.6, None)], m)
    bolts(p, m, 0.115, 0.705, 16, size=0.042, tall=0.035)
    return p


# Local z runs along -y: `ring_band`'s flat arcs become arcs over a north-south body.
ARCH = T(0, 0, H) @ R("X", 90)


def arc(p, y0, y1, r0, r1, a0, a1, name, segs=6):
    q = Part()
    q.ring_band((0, 0), r0, r1, -y1, -y0, a0, a1, name, segs=segs)
    p.add_part(q, ARCH)


def housing(p, y0, y1, r, foot, name, segs=20):
    """An arch over the duct with straight sides down to the ground."""
    pts = [(-foot, -H + 0.02), (foot, -H + 0.02), (r, -0.12)]
    pts += [(r * math.cos(math.radians(180 * k / segs)), r * math.sin(math.radians(180 * k / segs)))
            for k in range(segs + 1)]
    pts += [(-r, -0.12)]
    p.prism(pts, -y1, -y0, name, matrix=ARCH)


@model("non-return-duct")
def non_return_duct():
    """A one-way valve: flow to the north, shown by the triangle on its north rim."""
    p = Part()
    for y in (-1, 1):
        duct_end(p, 0, y, 0.40)
    barrel(p, -0.65, 0.65, name="duct_dark")
    housing(p, -0.46, 0.46, 0.735, 0.66, "duct_body")
    for y in (-0.47, 0.47):  # the riveted end frames
        housing(p, y - 0.055, y + 0.055, 0.80, 0.72, "duct_flange")
        for k in range(9):
            a = math.radians(10 + 20 * k)
            p.cyl((0.765 * math.cos(a), y + math.copysign(0.06, y), H + 0.765 * math.sin(a)), 0.024, 0.03,
                  "duct_bolt", segs=6, axis="Y")
        for s in (-1, 1):
            for z in (0.18, 0.4, 0.6):
                p.cyl((s * 0.7, y + math.copysign(0.06, y), z), 0.024, 0.03, "duct_bolt", segs=6, axis="Y")
    # The grille on top between its yellow strips, and long ridges down the shoulders.
    arc(p, -0.40, 0.40, 0.70, 0.745, 76, 104, "duct_hole", 6)
    for k in range(11):
        y = -0.36 + 0.072 * k
        arc(p, y - 0.014, y + 0.014, 0.73, 0.765, 77, 103, "duct_pipe", 5)
    for a in (69, 111):
        arc(p, -0.41, 0.41, 0.72, 0.772, a - 6.5, a + 6.5, "duct_yellow", 3)
    for a in (52, 40, 26, 128, 140, 154):
        arc(p, -0.41, 0.41, 0.72, 0.765, a - 4, a + 4, "duct_body", 2)
    # Each side: an oval port, two hand rails.
    for s in (-1, 1):
        m = T(s * 0.725, 0, 0.56) @ R("Z", 90 * -s) @ R("X", 90)
        oval = lambda w, h: [(w * math.cos(2 * math.pi * k / 20), h * math.sin(2 * math.pi * k / 20))  # noqa: E731
                             for k in range(20)]
        p.prism(oval(0.24, 0.15), -0.05, 0.045, "duct_pipe", matrix=m)
        p.prism(oval(0.19, 0.105), 0.0, 0.05, "duct_hole", matrix=m)
        p.box((0, 0, 0.05), (0.40, 0.035, 0.03), "duct_pipe", matrix=m)
        for z in (0.2, 0.32):
            sweep_tube(p, [(s * 0.70, -0.32, z), (s * 0.80, -0.30, z), (s * 0.825, -0.26, z), (s * 0.825, 0.26, z),
                           (s * 0.80, 0.30, z), (s * 0.70, 0.32, z)], 0.032, "duct_pipe", segs=8)
    # The arrow: a pale triangle in a dark frame, on the north rim.
    tilt = T(0, 0.42, H + 0.815) @ R("X", -14)
    p.prism([(-0.23, -0.12), (0.23, -0.12), (0.0, 0.27)], -0.03, 0.03, "duct_dark", bevel=0.01, matrix=tilt)
    p.prism([(-0.145, -0.07), (0.145, -0.07), (0.0, 0.175)], 0.0, 0.04, "duct_sign", matrix=tilt)
    return p


# The pumps between ducts and ordinary pipes (2x2). `side` is where the duct joins: north for the
# intake (fluid leaves to the north), south for the exhaust (fluid enters from the south).

TOP = 1.12


def endpoint(side):
    p = Part()
    # The casing, its skirt and the yellow pads over its edges.
    p.slab(-0.86, -0.86, 0.0, 0.86, 0.86, 0.14, "duct_dark", bevel=0.04)
    p.slab(-0.84, -0.84 if side > 0 else -0.62, 0.1, 0.84, 0.84 if side < 0 else 0.62, TOP, "duct_body", bevel=0.09)
    for s in (-1, 1):
        p.box((s * 0.76, side * -0.02, TOP - 0.10), (0.22, 0.42, 0.26), "duct_yellow", bevel=0.05)
        for k in range(4):
            p.box((s * 0.84, side * 0.52, 0.3 + 0.07 * k), (0.02, 0.12, 0.025), "duct_hole")
    for k in range(2):  # two slots over the pipes
        p.box((0, -side * 0.84, 0.86 + 0.1 * k), (0.36, 0.02, 0.05), "duct_hole")
    # The duct out of the casing.
    m = facing(0, 0, H, (0, side))
    lathe(p, [(0.3, 0.585, "duct_body"), (0.66, 0.585, None)], m)
    duct_end(p, 0, side, 0.38, neck=0.58)
    # Both pictures' arrows point the way the fluid goes: north.
    p.prism([(-0.12, -0.08), (0.12, -0.08), (0.0, 0.13)], 0, 0.012, "duct_hole",
            matrix=T(0, side * 0.76, H + COLLAR - 0.002))
    # The fan: a toothed ring, stacked rings round a dark well, four stub pipes back to the casing.
    lathe(p, [(TOP - 0.02, 0.70, "duct_dark"), (TOP + 0.05, 0.70, "duct_dark"), (TOP + 0.06, 0.68, "duct_dark"),
              (TOP + 0.06, 0.6, None)])
    for k in range(36):
        a = 360.0 * k / 36
        p.box((0.655, 0, TOP + 0.07), (0.05, 0.045, 0.03), "duct_disc", matrix=R("Z", a))
    lathe(p, [(TOP + 0.05, 0.585, "duct_body"), (TOP + 0.13, 0.585, "duct_dark"), (TOP + 0.14, 0.565, "duct_dark"),
              (TOP + 0.16, 0.565, "duct_body"), (TOP + 0.17, 0.60, "duct_body"), (TOP + 0.25, 0.60, "duct_dark"),
              (TOP + 0.26, 0.58, "duct_dark"), (TOP + 0.28, 0.58, "duct_body"), (TOP + 0.29, 0.61, "duct_body"),
              (TOP + 0.38, 0.605, "duct_body"), (TOP + 0.42, 0.57, "duct_body"), (TOP + 0.42, 0.50, "duct_body"),
              (TOP + 0.39, 0.465, "duct_dark"), (TOP + 0.2, 0.455, "duct_hole"), (TOP + 0.2, 0.0, None)])
    for sx in (-1, 1):
        for sy in (-1, 1):
            c = math.sqrt(0.5)
            pts = [(sx * c * r, sy * c * r, z) for r, z in
                   ((0.55, TOP + 0.30), (0.80, TOP + 0.30), (0.90, TOP + 0.26), (0.95, TOP + 0.17), (0.95, TOP - 0.02))]
            sweep_tube(p, pts, 0.085, "duct_pipe", segs=12)
            p.cyl((sx * c * 0.95, sy * c * 0.95, TOP + 0.02), 0.125, 0.06, "duct_dark", segs=14)
    fan = Part("anim_spin_fan", pivot=(0, 0, TOP + 0.3))
    fan.cyl((0, 0, TOP + 0.33), 0.19, 0.12, "duct_yellow", segs=20, bevel=0.02)
    lathe(fan, [(TOP + 0.28, 0.225, "duct_dark"), (TOP + 0.37, 0.225, "duct_dark"), (TOP + 0.37, 0.185, None)], segs=20)
    for k in range(14):
        prev = None
        for i in range(5):  # a blade swept back as it goes out
            r = 0.2 + 0.25 * i / 4
            a = math.radians(360.0 * k / 14 + 26 * (i / 4) ** 1.5)
            here = (r * math.cos(a), r * math.sin(a), TOP + 0.31)
            if prev:
                fan.beam(prev, here, 0.045, 0.02, "duct_yellow", up=(math.sin(a) * 0.5, -math.cos(a) * 0.5, 1))
            prev = here
    # Two pipe mouths on each other side, where the mod's fluid boxes are.
    for n in ((0, -side), (1, 0), (-1, 0)):
        for off in (-0.5, 0.5):
            x, y = n[0] * 1.0 + abs(n[1]) * off, n[1] * 1.0 + abs(n[0]) * off
            q = facing(x, y, 0.40, n)
            lathe(p, [(-0.34, 0.37, "duct_dark"), (-0.24, 0.37, "duct_flange"), (-0.23, 0.39, "duct_flange"),
                      (-0.17, 0.385, "duct_dark"), (-0.16, 0.30, "duct_pipe"), (-0.01, 0.295, "duct_pipe"),
                      (0.0, 0.28, "duct_pipe"), (0.0, 0.23, "duct_hole"), (-0.08, 0.22, "duct_hole"),
                      (-0.08, 0.0, None)], q, segs=20)
    return [p, fan]


@model("duct-intake")
def duct_intake():
    return endpoint(1)


@model("duct-exhaust")
def duct_exhaust():
    return endpoint(-1)


SIZES = {"duct-long": 1024, "duct-intake": 1024, "duct-exhaust": 1024, "non-return-duct": 1024}


def main():
    os.makedirs(OUT, exist_ok=True)
    for name in args or sorted(MODELS):
        parts = kit.as_parts(MODELS[name]())
        path = os.path.join(OUT, name + ".glb")
        noblender.export(parts, path)
        info = pbr.bake(path, SIZES.get(name, 512))
        print("%-20s %6d tris  atlas %d  %5d KB" % (name, sum(p.triangles() for p in parts), info["atlas"],
                                                    pbr.size_kb(path)), flush=True)


if __name__ == "__main__":
    main()
