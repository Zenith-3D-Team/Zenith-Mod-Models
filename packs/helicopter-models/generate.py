#!/usr/bin/env python3
"""Builds this pack's models with Zenith's plain-Python model tools (no Blender).

    python generate.py --zenith <path to the Zenith repository> [--out DIR]

Needs numpy and Pillow. Every shape and texture here is our own: shapes by hand, textures from noise
and rules (paint.py). No mod picture is read or imported.
Blender coordinates: x east, y north, z up, 1 unit = 1 tile, origin at the footprint centre.

The mod builds a helicopter out of several car entities. Only "heli-entity-_-" (the one ridden)
carries the model; Zenith (client/scripts/world/helicopters.gd) draws it at the helicopter's altitude and
turns its "anim_heli_rotor" and "anim_heli_tail" parts. Every other part is an unseen speck.
"""
import argparse
import math
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
parser = argparse.ArgumentParser()
parser.add_argument("--zenith", required=True, help="the Zenith repository (holds tools/models)")
parser.add_argument("--out", default=os.path.join(HERE, "models"))
args = parser.parse_args()
sys.path[:0] = [os.path.join(args.zenith, "tools", "models"), HERE]

import noblender  # noqa: E402

noblender.install()
import kit  # noqa: E402
import paint  # noqa: E402
from kit import Part  # noqa: E402

OUT = args.out
UNSEEN = ["heli-body-entity-_-", "heli-shadow-entity-_-", "rotor-entity-_-", "rotor-shadow-entity-_-",
          "heli-burner-entity-_-", "heli-floodlight-entity-_-", "heli-flying-collision-entity-_-",
          "heli-landed-collision-end-entity-_-", "heli-landed-collision-side-entity-_-"]
# name: (sRGB hex, roughness, metallic, emission, strength); camo_ and stone_pad are painted by paint.py.
kit.MATERIALS.update({
    "camo_gunship": ("80705a", 0.72, 0.15, None, 0),
    "camo_scout": ("80705a", 0.72, 0.15, None, 0),
    "pod_grey": ("4a443f", 0.7, 0.3, None, 0),
    "band_cream": ("b5a78c", 0.7, 0.1, None, 0),
    "fuel_orange": ("b04a18", 0.55, 0.2, None, 0),
    "blade": ("232120", 0.62, 0.1, None, 0),
    "tip_orange": ("c24a18", 0.6, 0.1, None, 0),
    "glass_black": ("15181a", 0.14, 0.1, None, 0),
    "stone_pad": ("5c5d58", 0.95, 0.0, None, 0),
    "stone_kerb": ("6c6d67", 0.95, 0.0, None, 0),
    "lamp_lens": ("e8dcb8", 0.25, 0.0, "ffdca0", 1.6),
})


def skin(p, rings, mat, caps=(True, True), inside=False):
    """A closed tube through rings of points (each the same number, going round the same way), seen from
    outside, or with `inside` from within."""
    middle = [sum(q[i] for q in rings[0]) / len(rings[0]) for i in range(3)]
    ahead = [sum(q[i] for q in rings[1]) / len(rings[1]) - middle[i] for i in range(3)]
    a, b = rings[0][0], rings[0][1]
    u, v = [a[i] - middle[i] for i in range(3)], [b[i] - middle[i] for i in range(3)]
    turn = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
    if (sum(turn[i] * ahead[i] for i in range(3)) > 0) != inside:
        rings = [r[::-1] for r in rings]
    index = p._mat_index(mat)
    verts = [[p.bm.verts.new(q) for q in r] for r in rings]
    n = len(rings[0])
    faces = []
    for r, s in zip(verts, verts[1:]):
        faces += [(r[k], s[k], s[(k + 1) % n], r[(k + 1) % n]) for k in range(n)]
    if caps[0]:
        faces.append(verts[0])
    if caps[1]:
        faces.append(verts[-1][::-1])
    for f in faces:
        p.bm.faces.new(f).material_index = index


def oval(x, y, z, w, up, down, n=2.0, segs=20):
    """A ring across the nose-tail line: half width w, `up` above z and `down` below, squarer as n grows."""
    out = []
    for k in range(segs):
        c, s = math.cos(2 * math.pi * k / segs), math.sin(2 * math.pi * k / segs)
        out.append((x + w * math.copysign(abs(c) ** (2 / n), c), y,
                    z + (up if s > 0 else down) * math.copysign(abs(s) ** (2 / n), s)))
    return out


def hull(p, sections, mat, n=2.6, segs=20, x=0.0):
    """Through (y, z, half width, up, down) sections."""
    skin(p, [oval(x, y, z, w, u, d, n, segs) for y, z, w, u, d in sections], mat)


def turned(p, x, z, profile, mat, segs=20, caps=(True, True), inside=False):
    """Round about an axis along y: (y, radius) pairs."""
    skin(p, [oval(x, y, z, r, r, r, 2.0, segs) for y, r in profile], mat, caps, inside)


def fin(p, rings, mat, up=True, segs=10):
    """A thin streamlined surface: (x, y, z, half chord, half thickness); rising, or going out along x."""
    out = []
    for x, y, z, c, t in rings:
        ring = []
        for k in range(segs):
            a = 2 * math.pi * k / segs
            if up:
                ring.append((x + t * math.sin(a), y + c * math.cos(a), z))
            else:
                ring.append((x, y + c * math.cos(a), z + t * math.sin(a)))
        out.append(ring)
    skin(p, out, mat)


def canopy(p, stations, frame, bar=0.035):
    """Glass with a frame: (y, z low, half width low, z high, half width high), nose to tail."""
    rings = [[(-wl, y, zl), (wl, y, zl), (wh, y, zh), (-wh, y, zh)] for y, zl, wl, zh, wh in stations]
    skin(p, rings, "glass_black")
    for r, s in zip(rings, rings[1:]):
        for k in range(4):
            p.beam(r[k], s[k], bar, bar, frame)
    for r in rings:
        for a, b in ((1, 2), (2, 3), (3, 0)):
            p.beam(r[a], r[b], bar, bar, frame)


def rotor(name, hub, radius, count, turn, chord, droop=0.0, tip=None, root=0.35):
    """The main rotor, its pivot on the mast: twisted, drooping blades on a hub with pitch rods."""
    x, y, z = hub
    p = Part(name, pivot=hub)
    p.cyl((x, y, z - 0.03), 0.17, 0.07, "steel_dark", segs=18, bevel=0.015)
    p.cyl((x, y, z - 0.16), 0.13, 0.04, "steel", segs=16, bevel=0.01)
    p.sphere((x, y, z + 0.02), 0.12, "steel_light", segs=16, rings=8, scale=(1, 1, 0.8))
    p.bolts_ring((x, y, z + 0.008), 0.145, 10, "steel_light", 0.012)
    for k in range(count):
        a = math.radians(turn + 360 * k / count)
        c, s = math.cos(a), math.sin(a)

        def at(r, across, up):
            return (x + r * c - across * s, y + r * s + across * c, z + up - droop * (r / radius) ** 2)
        p.beam(at(0.1, 0, 0), at(root + 0.08, 0, 0), 0.075, 0.05, "steel")
        p.cyl(at(root, 0, 0.03), 0.03, 0.035, "steel_light", segs=8)
        p.tube(at(0.12, 0.075, -0.16), at(0.24, 0.075, 0.0), 0.013, "steel_light", segs=6)
        spans = [root, root + 0.14, radius * 0.45, radius * 0.7, radius * 0.86, radius * 0.93, radius * 0.985, radius]
        widths = [0.35, 1, 1, 1, 1, 1, 0.9, 0.55]
        rings = []
        for r, w in zip(spans, widths):
            twist = 0.16 * (1 - r / radius)
            sweep = -0.05 if r == radius else 0.0
            rings.append([at(r, u * chord * w + sweep, t + u * chord * w * twist) for u, t in
                          ((0.5, 0.0), (0.28, 0.011), (-0.1, 0.013), (-0.5, 0.0), (-0.1, -0.009), (0.28, -0.009))])
        if tip:
            skin(p, rings[:5], "blade", (True, False))
            skin(p, rings[4:6], tip, (False, False))
            skin(p, rings[5:], "blade", (False, True))
        else:
            skin(p, rings, "blade")
    return p


def tail_rotor(hub, radius, angles, chord, shaft):
    """The tail rotor, its pivot on the shaft (along x, `shaft` long towards the boom)."""
    x, y, z = hub
    p = Part("anim_heli_tail", pivot=hub)
    side = math.copysign(1.0, x)
    p.cyl((x - side * shaft / 2, y, z), 0.028, shaft, "steel_light", segs=10, axis="X")
    p.cyl((x, y, z), 0.075, 0.1, "steel_dark", segs=14, axis="X", bevel=0.02)
    p.cyl((x + side * 0.07, y, z), 0.04, 0.06, "steel_light", segs=10, axis="X", bevel=0.01)
    for k, degrees in enumerate(angles):
        a = math.radians(degrees)
        c, s = math.cos(a), math.sin(a)
        off = 0.02 if k % 2 else -0.02
        rings = []
        for r, w in ((0.05, 0.4), (0.2, 0.5), (0.3, 1.0), (radius * 0.95, 1.0), (radius, 0.6)):
            rings.append([(x + off + t, y + r * c - u * chord * w * s, z + r * s + u * chord * w * c)
                          for u, t in ((0.5, 0.0), (0.1, 0.012), (-0.5, 0.0), (0.1, -0.012))])
        skin(p, rings, "blade")
    return p


def wheel(p, x, y, r, width):
    p.cyl((x, y, r), r, width, "rubber", segs=22, axis="X", bevel=width * 0.28)
    p.cyl((x, y, r), r * 0.55, width + 0.015, "steel_dark", segs=16, axis="X", bevel=0.01)
    p.cyl((x, y, r), r * 0.2, width + 0.05, "steel_light", segs=10, axis="X")


def gunship():
    """The attack helicopter: a slim camouflaged hull, two stepped canopies, engines and exhaust pods
    beside the mast, stub wings with end pods, a kinked tail fin and five blades."""
    p = Part("body")
    camo = "camo_gunship"
    hull(p, [(-1.86, 0.86, 0.27, 0.24, 0.2), (-1.6, 0.94, 0.34, 0.4, 0.3), (-1.0, 1.0, 0.39, 0.58, 0.38),
             (-0.3, 1.02, 0.4, 0.62, 0.4), (0.25, 1.0, 0.38, 0.5, 0.4), (0.7, 0.98, 0.35, 0.33, 0.37),
             (1.1, 0.98, 0.31, 0.24, 0.33), (1.45, 1.0, 0.25, 0.18, 0.26), (1.8, 1.04, 0.16, 0.13, 0.17),
             (2.04, 1.07, 0.1, 0.09, 0.1)], camo, n=3.0)
    turned(p, 0, 1.07, [(2.02, 0.085), (2.06, 0.098), (2.15, 0.09), (2.21, 0.05)], "steel_black")
    hull(p, [(-3.95, 0.73, 0.13, 0.15, 0.13), (-3.0, 0.75, 0.2, 0.2, 0.18), (-1.8, 0.8, 0.3, 0.27, 0.22)], camo, n=2.8)
    hull(p, [(-3.96, 0.735, 0.142, 0.162, 0.142), (-3.72, 0.735, 0.156, 0.176, 0.156)], "band_cream", n=2.8)
    p.pipe([(0, -3.7, 0.93), (0, -2.7, 0.985), (0, -1.75, 1.12)], 0.045, camo, segs=8)  # tail shaft cover
    hull(p, [(-1.35, 1.5, 0.16, 0.1, 0.1), (-0.9, 1.58, 0.21, 0.15, 0.1), (0.05, 1.6, 0.22, 0.17, 0.1),
             (0.38, 1.56, 0.17, 0.1, 0.1)], camo, n=3.2)
    p.tube((0, -0.07, 1.7), (0, -0.07, 2.2), 0.075, "steel", segs=14)
    p.cyl((0, -0.07, 1.79), 0.16, 0.06, "steel_dark", segs=16, bevel=0.015)
    for y in (-0.42, -0.62, -0.82):
        p.box((0, y, 1.735), (0.22, 0.1, 0.03), "soot")
    for x in (-0.12, 0.12):
        p.box((x, -1.12, 1.62), (0.1, 0.26, 0.05), "steel_black", bevel=0.01)
    canopy(p, [(1.42, 1.12, 0.17, 1.18, 0.12), (1.2, 1.12, 0.23, 1.36, 0.13), (0.94, 1.14, 0.26, 1.4, 0.15)], camo, 0.045)
    canopy(p, [(0.82, 1.3, 0.24, 1.44, 0.16), (0.62, 1.32, 0.28, 1.68, 0.17), (0.3, 1.34, 0.31, 1.73, 0.19)], camo, 0.045)
    hull(p, [(0.1, 1.45, 0.3, 0.29, 0.25), (0.3, 1.45, 0.29, 0.28, 0.25)], camo, n=3.4)
    hull(p, [(0.8, 1.2, 0.29, 0.22, 0.2), (0.95, 1.2, 0.28, 0.2, 0.2)], camo, n=3.4)
    for s in (-1, 1):
        # Engine, its intake with a dust ball, and the exhaust pod behind.
        hull(p, [(-1.5, 1.2, 0.13, 0.13, 0.14), (-1.15, 1.25, 0.2, 0.22, 0.22), (-0.5, 1.28, 0.23, 0.25, 0.25),
                 (-0.05, 1.28, 0.21, 0.22, 0.23), (0.06, 1.28, 0.16, 0.17, 0.17)], camo, n=2.3, x=s * 0.5)
        turned(p, s * 0.5, 1.28, [(0.05, 0.14), (0.1, 0.15), (0.12, 0.13)], "steel_dark")
        p.sphere((s * 0.5, 0.13, 1.28), 0.095, "band_cream", segs=14, rings=8)
        pod = [(-2.13, 0.05), (-2.08, 0.11), (-1.95, 0.145), (-1.5, 0.165), (-1.4, 0.168), (-1.31, 0.168),
               (-1.15, 0.16), (-1.0, 0.12), (-0.94, 0.05)]
        turned(p, s * 0.71, 1.05, pod[:4], "pod_grey", caps=(True, False))
        turned(p, s * 0.71, 1.05, pod[3:5], camo, caps=(False, False))
        turned(p, s * 0.71, 1.05, pod[4:6], "band_cream", caps=(False, False))
        turned(p, s * 0.71, 1.05, pod[5:], camo, caps=(False, True))
        p.beam((s * 0.5, -1.2, 1.18), (s * 0.71, -1.2, 1.08), 0.32, 0.16, "steel_dark")
        # Wing, end pod, rocket pod on a pylon.
        fin(p, [(s * 0.3, -0.47, 0.96, 0.32, 0.055), (s * 1.24, -0.42, 0.89, 0.26, 0.04)], camo, up=False, segs=14)
        hull(p, [(-0.74, 0.88, 0.07, 0.07, 0.07), (-0.68, 0.88, 0.12, 0.12, 0.12), (-0.55, 0.88, 0.14, 0.14, 0.14),
                 (-0.28, 0.88, 0.14, 0.14, 0.14), (-0.15, 0.88, 0.12, 0.12, 0.12), (-0.09, 0.88, 0.07, 0.07, 0.07)],
             camo, n=2.4, x=s * 1.31, segs=16)
        p.slab(s * 0.735, -0.55, 0.7, s * 0.785, -0.2, 0.9, "steel_dark")
        turned(p, s * 0.76, 0.6, [(-0.62, 0.09), (-0.55, 0.115), (0.12, 0.115), (0.2, 0.1)], "steel_black")
        for k in range(6):
            a = math.radians(60 * k)
            p.cyl((s * 0.76 + 0.058 * math.cos(a), 0.204, 0.6 + 0.058 * math.sin(a)), 0.021, 0.012, "steel", segs=8,
                  axis="Y")
        # Main gear.
        p.tube((s * 0.3, 0.42, 0.8), (s * 0.44, 0.14, 0.19), 0.035, "steel_dark", segs=10)
        p.tube((s * 0.33, 0.1, 0.72), (s * 0.44, 0.13, 0.22), 0.022, "steel_light", segs=8)
        wheel(p, s * 0.52, 0.13, 0.18, 0.12)
        # Side armour, steps and probes at the nose.
        p.box((s * 0.335, 0.82, 0.84), (0.09, 0.62, 0.2), camo, bevel=0.03)
        p.box((s * 0.3, 1.32, 0.86), (0.08, 0.26, 0.16), camo, bevel=0.025)
        p.pipe([(s * 0.32, 0.95, 0.62), (s * 0.4, 0.9, 0.52), (s * 0.4, 0.62, 0.52), (s * 0.32, 0.57, 0.62)], 0.014,
               "steel_black", segs=6)
        p.pipe([(s * 0.12, 1.86, 1.1), (s * 0.2, 1.88, 1.14), (s * 0.2, 2.06, 1.14)], 0.013, "steel_dark", segs=6)
    # Missile rails: a pair to the right, one to the left.
    for x in (0.98, 1.1, -1.03):
        p.cyl((x, -0.62, 0.74), 0.028, 0.62, "steel_black", segs=8, axis="Y")
        p.slab(x - 0.015, -0.6, 0.74, x + 0.015, -0.35, 0.89, "steel_dark")
    # Sights and the chin gun.
    p.sphere((0.0, 1.62, 0.8), 0.11, "steel_dark", segs=14, rings=8)
    p.box((0, 1.71, 0.8), (0.1, 0.05, 0.07), "glass_black")
    p.cyl((0, 1.3, 0.66), 0.14, 0.1, "steel_black", segs=16, bevel=0.02)
    p.box((0, 1.36, 0.55), (0.17, 0.42, 0.15), "steel_black", bevel=0.03)
    p.cyl((0, 1.78, 0.55), 0.03, 0.5, "steel_dark", segs=10, axis="Y")
    p.cyl((0, 2.12, 0.55), 0.02, 0.32, "steel_black", segs=8, axis="Y")
    p.cyl((0, 2.27, 0.55), 0.03, 0.06, "band_cream", segs=8, axis="Y")
    # Tail: the kinked fin, one stabiliser to the left, the wheel.
    fin(p, [(0, -3.88, 0.72, 0.24, 0.13), (0, -4.08, 0.9, 0.27, 0.1), (0, -4.45, 1.2, 0.25, 0.075),
            (0, -4.78, 1.47, 0.22, 0.06), (0, -4.93, 1.6, 0.13, 0.035)], camo, segs=14)
    fin(p, [(-0.02, -4.78, 1.45, 0.13, 0.03), (-0.62, -4.88, 1.47, 0.09, 0.02)], camo, up=False, segs=12)
    p.cyl((0.09, -4.62, 1.32), 0.07, 0.14, "steel_dark", segs=14, axis="X", bevel=0.02)
    for s in (-1, 1):
        p.beam((s * 0.03, -4.02, 0.68), (s * 0.06, -4.33, 0.12), 0.05, 0.02, "steel_dark")
    wheel(p, 0, -4.33, 0.12, 0.08)
    main = rotor("anim_heli_rotor", (0, -0.07, 2.3), 3.8, 5, 90.0, 0.2, droop=0.16)
    tail = tail_rotor((0.33, -4.62, 1.32), 0.76, (62, 118, 242, 298), 0.1, 0.2)
    return [p, main, tail]


def scout():
    """The scout: a camouflaged cabin with a barred windscreen, a bare turbine, a lattice tail boom, planks
    for skids, a gun under the chin and three orange-tipped blades."""
    p = Part("body")
    camo = "camo_scout"
    hull(p, [(-0.88, 1.35, 0.42, 0.42, 0.42), (-0.72, 1.33, 0.58, 0.52, 0.52), (0.3, 1.33, 0.62, 0.52, 0.56),
             (0.85, 1.25, 0.59, 0.3, 0.5), (1.25, 1.2, 0.47, 0.26, 0.42), (1.48, 1.18, 0.33, 0.2, 0.3),
             (1.57, 1.17, 0.2, 0.1, 0.17)], camo, n=3.2, segs=24)
    hull(p, [(-0.88, 1.95, 0.34, 0.24, 0.35), (-0.7, 1.97, 0.45, 0.34, 0.4), (0.0, 2.02, 0.48, 0.42, 0.4),
             (0.3, 2.03, 0.46, 0.4, 0.4), (0.4, 2.02, 0.4, 0.32, 0.36)], camo, n=2.8, segs=24)
    canopy(p, [(1.4, 1.3, 0.38, 1.47, 0.3), (0.95, 1.36, 0.53, 1.86, 0.34), (0.45, 1.38, 0.59, 2.16, 0.36),
               (0.3, 1.38, 0.6, 2.16, 0.36)], "steel", 0.045)
    # Bars over the windscreen and the side windows.
    for y0, z0, w0, y1, z1, w1 in ((1.4, 1.47, 0.3, 0.95, 1.86, 0.34), (0.95, 1.86, 0.34, 0.45, 2.16, 0.36)):
        for k in range(5):
            t = (k + 0.5) / 5
            y, z, w = y0 + (y1 - y0) * t + 0.02, z0 + (z1 - z0) * t + 0.045, w0 + (w1 - w0) * t
            p.tube((-w, y, z), (w, y, z), 0.017, "steel_light", segs=8)
    for s in (-1, 1):
        for t in (0.2, 0.4, 0.6, 0.8):
            p.tube((s * (0.62 - 0.24 * t), 0.36, 1.38 + 0.78 * t), (s * (0.56 - 0.19 * t), 0.97, 1.36 + 0.5 * t), 0.016,
                   "steel_light", segs=8)
        # Nozzles at the front of the cowl, its side openings.
        turned(p, s * 0.37, 2.07, [(0.25, 0.1), (0.5, 0.1), (0.52, 0.085)], "steel", segs=16)
        turned(p, s * 0.37, 2.07, [(0.515, 0.065), (0.525, 0.065)], "soot", segs=16)
        p.box((s * 0.42, -0.1, 2.24), (0.16, 0.38, 0.2), "soot", bevel=0.05)
        # Door window, its frame, the handrail.
        p.box((s * 0.6, -0.3, 1.32), (0.06, 0.24, 0.32), "glass_black", bevel=0.02)
        for y in (-0.55, 0.02):
            p.pipe([(s * 0.58, y, 0.88), (s * 0.645, y, 1.1), (s * 0.645, y, 1.55), (s * 0.55, y, 1.8)], 0.022, "steel",
                   segs=8)
        p.pipe([(s * 0.62, -0.68, 1.58), (s * 0.8, -0.62, 1.52), (s * 0.8, -0.02, 1.52), (s * 0.62, 0.04, 1.58)], 0.022,
               "steel_light", segs=8)
        # Skids: planks with turned-up ends on bowed legs.
        for a, b in (((-1.25, 0.12), (-1.12, 0.035)), ((-1.12, 0.035), (0.62, 0.035)), ((0.62, 0.035), (0.84, 0.13))):
            p.beam((s * 0.67, a[0], a[1]), (s * 0.67, b[0], b[1]), 0.15, 0.045, "steel_dark", bevel=0.01)
        for y in (-0.78, 0.36):
            p.pipe([(s * 0.42, y, 0.9), (s * 0.57, y, 0.72), (s * 0.65, y, 0.42), (s * 0.67, y, 0.06)], 0.035,
                   "steel_dark", segs=8)
        # Boom rails and orange fuel lines.
        p.beam((s * 0.44, -0.75, 1.55), (s * 0.05, -4.05, 1.74), 0.06, 0.06, "steel_dark")
        for up in (0.24, -0.24):
            p.pipe([(s * 0.2, -0.86, 1.95 + up * 0.9), (s * 0.44, -1.1, 1.95 + up * 1.25), (s * 0.3, -1.38, 1.95 + up),
                    (s * 0.34, -1.52, 1.95 + up * 0.6)], 0.022, "fuel_orange", segs=8)
        # Nose lamps.
        p.sphere((s * 0.38, 1.36, 0.98), 0.1, camo, segs=14, rings=8)
        p.cyl((s * 0.38, 1.45, 0.98), 0.075, 0.05, "steel", segs=14, axis="Y", bevel=0.01)
    # The cowl's scoop and the mast.
    hull(p, [(-0.62, 2.36, 0.1, 0.06, 0.15), (-0.2, 2.42, 0.17, 0.14, 0.15), (0.22, 2.42, 0.18, 0.15, 0.15)], camo, n=4.0)
    p.box((0, 0.215, 2.45), (0.27, 0.03, 0.17), "soot")
    p.tube((0, 0, 2.5), (0, 0, 2.66), 0.07, "steel", segs=14)
    # The turbine, bare metal, open at the back.
    turned(p, 0, 1.95, [(-2.19, 0.27), (-2.0, 0.265), (-1.76, 0.235), (-1.64, 0.25), (-1.63, 0.36), (-1.54, 0.36),
                        (-1.53, 0.32), (-1.2, 0.33), (-1.19, 0.37), (-1.08, 0.37), (-1.07, 0.3), (-0.94, 0.28),
                        (-0.93, 0.33), (-0.84, 0.33)], "steel_light", segs=24, caps=(False, True))
    turned(p, 0, 1.95, [(-2.19, 0.27), (-2.18, 0.235), (-1.8, 0.2)], "soot", segs=24, caps=(False, True), inside=True)
    p.bolts_ring((0, -1.645, 1.95), 0.32, 14, "steel", 0.016, axis="Y")
    p.cyl((0, -1.88, 1.95), 0.07, 0.2, "steel_dark", segs=12, axis="Y")
    p.box((0.36, -0.98, 1.86), (0.2, 0.2, 0.22), "steel_light", bevel=0.02)
    p.pipe([(-0.25, -0.72, 2.3), (-0.16, -1.0, 2.38), (0.05, -1.12, 2.35), (0.1, -1.15, 2.2)], 0.055, "rubber", segs=10)
    # The tank across, under the turbine, with its hose.
    skin(p, [[(x, -1.24 + r * math.cos(2 * math.pi * k / 22), 0.92 + r * math.sin(2 * math.pi * k / 22))
              for k in range(22)] for x, r in ((-0.64, 0.1), (-0.6, 0.2), (-0.52, 0.27), (-0.44, 0.29), (0.44, 0.29),
                                               (0.52, 0.27), (0.6, 0.2), (0.64, 0.1))], "steel")
    for x in (-0.43, 0.43):
        p.cyl((x, -1.24, 0.92), 0.315, 0.07, "steel_black", segs=22, axis="X", bevel=0.01)
        p.beam((x, -1.24, 1.1), (x * 0.8, -0.95, 1.62), 0.1, 0.04, "steel_black")
    p.pipe([(-0.55, -0.7, 1.72), (-0.72, -0.86, 1.6), (-0.64, -0.98, 1.3), (-0.72, -1.12, 1.1), (-0.6, -1.2, 0.98)], 0.04,
           "rubber", segs=10)
    # Lattice boom.
    p.beam((0, -0.8, 1.02), (0, -4.05, 1.64), 0.05, 0.05, "steel_light")
    before = None
    for k in range(1, 10):
        t = k / 10
        y = -0.78 - 3.27 * t
        half, top, bottom = 0.44 - 0.39 * t, 1.55 + 0.19 * t, 1.04 + 0.6 * t
        p.beam((-half, y, top), (half, y, top), 0.06, 0.02, "steel")
        for s in (-1, 1):
            p.beam((s * half, y, top), (0, y, bottom), 0.03, 0.02, "steel")
            if before:
                p.beam((s * before[0], before[1], before[2]), (0, y, bottom), 0.022, 0.018, "steel_dark")
        before = (half, y, top)
    # Tail: a fin up and one down, a stabiliser to the right, the curved tail skid.
    p.box((0, -4.1, 1.7), (0.14, 0.26, 0.17), "steel_light", bevel=0.025)
    fin(p, [(0, -4.22, 1.74, 0.17, 0.035), (0, -4.92, 2.44, 0.15, 0.018)], camo, segs=12)
    fin(p, [(0, -4.22, 1.72, 0.17, 0.035), (0, -4.5, 1.12, 0.12, 0.018)], camo, segs=12)
    fin(p, [(0.05, -4.3, 1.72, 0.15, 0.03), (0.52, -4.42, 1.72, 0.11, 0.016)], camo, up=False, segs=12)
    p.pipe([(0, -3.62, 1.5), (0, -3.8, 0.95), (0, -4.05, 0.5), (0, -4.32, 0.27), (0, -4.6, 0.24), (0, -4.8, 0.36),
            (0, -4.88, 0.52)], 0.032, "steel_dark", segs=8)
    # Searchlight on the right cheek.
    p.tube((0.5, 0.8, 1.32), (0.95, 0.8, 1.32), 0.035, "steel_dark", segs=10)
    p.box((0.95, 0.8, 1.35), (0.34, 0.32, 0.16), camo, bevel=0.03)
    p.box((0.95, 0.8, 1.44), (0.38, 0.36, 0.025), "steel")
    p.tube((0.95, 0.78, 1.28), (0.95, 0.78, 1.05), 0.04, "steel_dark", segs=10)
    turned(p, 0.95, 0.97, [(0.64, 0.06), (0.68, 0.1), (0.86, 0.11), (0.97, 0.135), (1.0, 0.135)], "steel", segs=18)
    # The gun under the chin.
    p.cyl((0, 0.2, 0.64), 0.14, 0.3, "steel_dark", segs=16, bevel=0.02)
    p.box((0, 0.17, 0.42), (0.2, 0.6, 0.2), "steel_dark", bevel=0.03)
    p.box((-0.15, 0.17, 0.42), (0.14, 0.26, 0.17), "steel_black", bevel=0.02)
    p.cyl((0, 0.74, 0.42), 0.07, 0.55, "steel", segs=14, axis="Y", bevel=0.01)
    for y in (0.6, 0.74, 0.88):
        p.cyl((0, y, 0.42), 0.08, 0.05, "steel_black", segs=14, axis="Y")
    p.cyl((0, 1.24, 0.42), 0.045, 0.5, "steel_dark", segs=12, axis="Y")
    p.box((0, 1.6, 0.42), (0.17, 0.32, 0.13), "steel_black", bevel=0.025)
    lamp = Part("anim_headlight", pivot=(0.95, 1.0, 0.97))
    lamp.cyl((0.95, 1.0, 0.97), 0.115, 0.02, "lamp_lens", segs=18, axis="Y")
    for x in (-0.38, 0.38):
        lamp.cyl((x, 1.475, 0.98), 0.06, 0.012, "lamp_lens", segs=14, axis="Y")
    main = rotor("anim_heli_rotor", (0, 0, 2.72), 3.45, 3, -90.0, 0.2, droop=0.06, tip="tip_orange")
    tail = tail_rotor((-0.25, -4.38, 1.74), 0.86, (45, 135, 225, 315), 0.11, 0.22)
    return [p, lamp, main, tail]


def pad():
    """The 7 x 7 landing pad: rough paving in rows with a worn painted ring and H (paint.py), and a kerb of
    chipped stones round it, low enough to stand on."""
    p = Part("body")
    half, cut = 3.38, 0.3
    p.prism([(half, -half + cut), (half, half - cut), (half - cut, half), (-half + cut, half),
             (-half, half - cut), (-half, -half + cut), (-half + cut, -half), (half - cut, -half)], 0.0, 0.05, "stone_pad")
    lengths = (0.62, 0.38, 0.5, 0.74, 0.44, 0.56, 0.7, 0.4, 0.66, 0.48)
    end = 3.1
    for side, (c, s) in enumerate(((1, 0), (0, 1), (-1, 0), (0, -1))):
        at, k = -end, side * 3
        while at < end - 0.01:
            length = lengths[k % 10]
            if end - at - length < 0.25:
                length = end - at
            m, off = at + length / 2, 3.41 + 0.01 * ((k * 7) % 3 - 1)
            size = (length - 0.018, 0.14) if side % 2 == 0 else (0.14, length - 0.018)
            high = 0.066 + 0.005 * ((k * 5) % 3)
            p.box((m * c + off * s, m * s - off * c, high / 2), (size[0], size[1], high), "stone_kerb", bevel=0.018)
            at += length
            k += 1
    for x, y in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
        p.beam((x * 3.41, y * 3.1, 0.036), (x * 3.1, y * 3.41, 0.036), 0.14, 0.072, "stone_kerb", bevel=0.018)
    return [p]


def unseen():
    p = Part("body")
    p.box((0, 0, 0.001), (0.002, 0.002, 0.002), "soot")
    return [p]


def write(name, parts, style=None):
    path = os.path.join(OUT, name + ".glb")
    noblender.export(parts, path)
    if style:
        paint.bake(path, style)
    else:
        paint.bare(path)
    print("%-22s %6d triangles %8d bytes" % (name, sum(q.triangles() for q in parts), os.path.getsize(path)))
    return path


def copy(path, *names):
    for name in names:
        shutil.copyfile(path, os.path.join(OUT, name + ".glb"))


os.makedirs(OUT, exist_ok=True)
# The default helicopter's names have no prefix, the scout's start "scout-".
for prefix, placed, build in (("", "helicopter", gunship), ("scout-", "scout-helicopter", scout)):
    copy(write(prefix + "heli-entity-_-", build(), build.__name__), placed)
    speck = write(prefix + UNSEEN[0], unseen())
    copy(speck, *[prefix + n for n in UNSEEN[1:]])
copy(write("helicopter-pad", pad(), "pad"), "heli-pad-entity")
