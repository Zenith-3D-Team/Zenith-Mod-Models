#!/usr/bin/env python3
"""Builds this pack's models with Zenith's plain-Python model tools (no Blender).

    python generate.py --zenith <path to the Zenith repository> [names...]

Needs numpy and Pillow. Every shape and every pixel here is our own: the shapes are modelled by hand and
the textures painted by formulas (skin.py). No mod picture is read or imported.
The four aircraft face north (+y), 1 unit = 1 tile, standing on their landing gear; the airborne ones
(`-flying`) have it up.
"""
import argparse
import math
import os
import shutil
import sys

import numpy as np

parser = argparse.ArgumentParser()
parser.add_argument("--zenith", required=True, help="the Zenith repository (holds tools/models)")
parser.add_argument("names", nargs="*", help="only these aircraft")
args = parser.parse_args()
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(args.zenith, "tools", "models")]

import noblender  # noqa: E402

noblender.install()
import bmesh  # noqa: E402
import kit  # noqa: E402
import skin  # noqa: E402
from kit import Part  # noqa: E402
from skin import polyline, step  # noqa: E402

# What the solids are made of: names the painters below ask for (skin.Surface.mat).
for _name in ("hull", "wing", "trim", "bare", "gun", "dark", "canopy", "tyre", "pod", "hot", "brass", "rim", "prong"):
    kit.MATERIALS[_name] = ("808080", 0.6, 0.4, None, 0)
kit.MATERIALS["lamp"] = ("ff9a30", 0.4, 0.0, "ff8a20", 1.0)


# ---------------------------------------------------------------------------------------------
# Shapes.

def loft(p, rings, mat):
    """A solid through rings of the same number of points."""
    bm = bmesh.new()
    rows = [[bm.verts.new(q) for q in ring] for ring in rings]
    n = len(rows[0])
    for a, b in zip(rows, rows[1:]):
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new([a[i], a[j], b[j], b[i]])
    bm.faces.new(list(reversed(rows[0])))
    bm.faces.new(rows[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    p.merge(bm, mat)
    bm.free()


def body(p, sections, mat="hull", cx=0.0, segs=20):
    """A fuselage along y: sections (y, half width, bottom, top, squareness 2 round - 5 boxy)."""
    rings = []
    for y, w, z0, z1, e in sections:
        ring = []
        for i in range(segs):
            a = 2 * math.pi * (i + 0.5) / segs
            c, s = math.cos(a), math.sin(a)
            ring.append((cx + w * math.copysign(abs(c) ** (2 / e), c), y,
                         (z0 + z1) / 2 + (z1 - z0) / 2 * math.copysign(abs(s) ** (2 / e), s)))
        rings.append(ring)
    loft(p, rings, mat)


# Over the top from the leading edge back, and under it again: (share of the chord, share of the thickness).
AIRFOIL = [(0.0, 0.0), (0.035, 0.34), (0.14, 0.5), (0.4, 0.5), (0.72, 0.3), (1.0, 0.07),
           (1.0, -0.07), (0.6, -0.3), (0.2, -0.42), (0.04, -0.26)]


def wing(p, stations, mat="wing"):
    """A pair of wings: stations outwards (x, leading y, trailing y, height, thickness)."""
    for s in (1, -1):
        loft(p, [[(s * x, y0 + (y1 - y0) * c, z + t * h) for c, h in AIRFOIL] for x, y0, y1, z, t in stations], mat)


def rod(p, x, y0, y1, z, r, mat, segs=8, tip=None):
    """A round bar along y; `tip`: its radius at y1."""
    p.tube((x, y0, z), (x, y1, z), r, mat, segs=segs, radius_top=tip)


def gear(p, x, y, top):
    """A landing leg: strut, scissor link, twin wheels."""
    p.tube((x, y, 0.16), (x, y, top), 0.034, "bare", segs=10)
    p.tube((x, y, top - 0.16), (x, y, top), 0.05, "dark", segs=10)
    p.beam((x, y - 0.05, 0.17), (x, y - 0.03, top - 0.1), 0.03, 0.02, "dark")
    p.cyl((x, y, 0.1), 0.03, 0.2, "bare", segs=8, axis="X")
    for dx in (-0.065, 0.065):
        p.cyl((x + dx, y, 0.1), 0.1, 0.055, "tyre", segs=18, axis="X", bevel=0.014)
        p.cyl((x + dx, y, 0.1), 0.05, 0.062, "bare", segs=12, axis="X")


def nozzle(p, x, y, z, r, length=0.22, petals="rim"):
    """A jet outlet facing south, white hot inside."""
    seg = 18
    rings = []
    for dy, q in ((0.0, 1.0), (-length * 0.5, 1.0), (-length, 0.84), (-length, 0.72), (-length * 0.45, 0.66)):
        rings.append([(x + r * q * math.cos(2 * math.pi * k / seg), y + dy, z + r * q * math.sin(2 * math.pi * k / seg))
                      for k in range(seg)])
    loft(p, rings[:3], "bare")
    p.cyl((x, y - length - 0.004, z), r * 0.74, 0.012, "hot", segs=seg, axis="Y")
    for k in range(9):
        a = 2 * math.pi * k / 9
        c, s = math.cos(a), math.sin(a)
        p.beam((x + r * 1.0 * c, y - length * 0.1, z + r * 1.0 * s), (x + r * 0.9 * c, y - length, z + r * 0.9 * s),
               r * 0.3, 0.02, petals, up=(c, 0, s))


def gunship():
    p, legs, lamps = Part("body"), Part("gear"), Part("anim_headlight")
    # The fuselage: a blunt nose, then armour plates stepping over each other back to the tail.
    body(p, [(1.80, 0.17, 0.56, 0.74, 3), (1.76, 0.22, 0.52, 0.80, 3), (1.50, 0.29, 0.47, 0.88, 3),
             (1.20, 0.34, 0.44, 0.94, 3), (0.90, 0.37, 0.41, 1.02, 3), (0.74, 0.40, 0.40, 1.10, 3.2),
             (0.60, 0.44, 0.39, 1.12, 3.2), (0.28, 0.45, 0.38, 1.14, 3.2), (0.27, 0.42, 0.38, 1.10, 3.2),
             (-0.08, 0.41, 0.38, 1.09, 3.2), (-0.09, 0.38, 0.38, 1.04, 3.2), (-0.42, 0.35, 0.39, 1.02, 3.2),
             (-0.43, 0.31, 0.40, 0.97, 3.2), (-0.80, 0.24, 0.44, 0.90, 3)])
    body(p, [(-0.75, 0.17, 0.48, 0.92, 4), (-1.12, 0.17, 0.50, 0.90, 4), (-1.13, 0.13, 0.52, 0.85, 4),
             (-1.42, 0.13, 0.54, 0.82, 4), (-1.58, 0.05, 0.60, 0.72, 3)])
    # The cockpit's faceted greenhouse, its panes sloping to the nose.
    cab = [((1.24, 0.90), (1.24, 0.25)), ((1.08, 1.06), (1.10, 0.23)), ((0.80, 1.20), (0.80, 0.21)),
           ((0.62, 1.20), (0.60, 0.22))]
    loft(p, [[(-w - 0.04, y, 0.86), (w + 0.04, y, 0.86), (w, y, z - 0.02), (w - 0.05, y, z), (-w + 0.05, y, z),
              (-w, y, z - 0.02)] for (y, z), (_, w) in cab], "canopy")
    for y, z, w in ((1.09, 1.065, 0.235), (0.80, 1.205, 0.215), (0.63, 1.205, 0.215)):
        p.box((0, y, z), (2 * w, 0.035, 0.03), "trim", bevel=0.008)
    for s in (1, -1):
        p.beam((s * 0.1, 1.23, 0.93), (s * 0.075, 0.80, 1.215), 0.026, 0.022, "trim")
        # The shoulders over the wing roots.
        body(p, [(1.00, 0.10, 0.56, 0.72, 2.4), (0.94, 0.22, 0.50, 0.82, 2.6), (0.74, 0.33, 0.46, 0.87, 3),
                 (0.30, 0.37, 0.45, 0.87, 3.4), (-0.10, 0.33, 0.46, 0.83, 3.4), (-0.45, 0.22, 0.50, 0.75, 3)],
             cx=s * 0.56, segs=16)
    wing(p, [(0.35, 0.82, -0.52, 0.65, 0.24), (0.72, 0.80, -0.58, 0.64, 0.21), (1.00, 0.64, -0.69, 0.62, 0.17),
             (1.25, 0.53, -0.82, 0.605, 0.15), (1.52, 0.42, -0.51, 0.585, 0.13), (1.97, 0.24, -0.38, 0.56, 0.105),
             (2.40, 0.07, -0.41, 0.53, 0.08), (2.76, -0.08, -0.46, 0.50, 0.055), (3.0, -0.29, -0.50, 0.48, 0.032),
             (3.10, -0.45, -0.50, 0.47, 0.012)])
    for s in (1, -1):
        # Two sets of slats over the hot vents behind the shoulders.
        for (x0, y0), (x1, y1), z0, z1 in (((0.34, -0.02), (1.28, -0.38), 0.83, 0.65), ((0.34, -0.17), (1.22, -0.45), 0.81, 0.64),
                                           ((0.32, -0.34), (0.78, -0.53), 0.77, 0.65)):
            p.beam((s * x0, y0, z0), (s * x1, y1, z1), 0.035, 0.05, "trim", bevel=0.008)
        # Engine pods on short booms, the red intake looking forward.
        body(p, [(-0.45, 0.13, 0.52, 0.80, 4), (-0.80, 0.145, 0.50, 0.82, 4), (-0.81, 0.12, 0.54, 0.78, 4),
                 (-1.42, 0.11, 0.55, 0.78, 4)], cx=s * 0.54, segs=12)
        body(p, [(-1.26, 0.15, 0.52, 0.82, 2), (-1.30, 0.185, 0.485, 0.855, 2), (-1.54, 0.185, 0.485, 0.855, 2),
                 (-1.56, 0.165, 0.505, 0.835, 2), (-1.86, 0.165, 0.505, 0.835, 2), (-1.88, 0.145, 0.525, 0.815, 2),
                 (-2.02, 0.13, 0.54, 0.80, 2)], cx=s * 0.55, segs=20)
        p.cyl((s * 0.55, -1.252, 0.67), 0.125, 0.02, "pod", segs=18, axis="Y")
        nozzle(p, s * 0.55, -1.99, 0.67, 0.115, 0.2, "hull")
        # Swept braces to the tail and the two tail fins.
        p.beam((s * 0.08, -1.25, 0.66), (s * 0.45, -1.50, 0.68), 0.20, 0.05, "hull", bevel=0.012)
        loft(p, [[(s * (0.07 + dx), y, z) for dx, y, z in ((0.0, -1.12, 0.80), (0.0, -1.66, 0.76), (0.022, -1.66, 0.76), (0.022, -1.12, 0.80))],
                 [(s * (0.27 + dx), y, z) for dx, y, z in ((0.0, -1.62, 1.18), (0.0, -1.88, 1.16), (0.014, -1.88, 1.16), (0.014, -1.62, 1.18))]],
             "hull")
        rod(p, s * 0.09, 1.70, 2.28, 0.64, 0.018, "gun")
        rod(p, s * 0.09, 1.70, 1.92, 0.64, 0.032, "dark")
        for x in (2.36, 2.51):  # the tail guns under the wing tips
            rod(p, s * x, -0.30, -0.86, 0.48, 0.016, "gun")
            rod(p, s * x, -0.05, -0.42, 0.48, 0.03, "dark")
        for x in (1.22, 1.42):  # rockets on their rails
            rod(p, s * x, -0.52, 0.46, 0.45, 0.048, "bare", segs=12)
            rod(p, s * x, 0.46, 0.51, 0.45, 0.048, "brass", segs=12, tip=0.044)
            rod(lamps, s * x, 0.51, 0.66, 0.45, 0.044, "lamp", segs=12, tip=0.012)
            rod(p, s * x, -0.52, -0.68, 0.45, 0.04, "hot", segs=12, tip=0.05)
            p.box((s * x, 0.0, 0.52), (0.03, 0.6, 0.08), "dark")
            for a in (45, 135, 225, 315):
                c, d = math.cos(math.radians(a)), math.sin(math.radians(a))
                p.beam((s * x + 0.07 * c, -0.50, 0.45 + 0.07 * d), (s * x + 0.05 * c, -0.32, 0.45 + 0.05 * d), 0.06, 0.008,
                       "dark", up=(-d, 0, c))
    for x, y in ((0.0, 1.15), (0.5, -0.45), (-0.5, -0.45)):
        gear(legs, x, y, 0.55)
    return [p, legs, lamps]


def cargo_plane():
    p, legs, lamps = Part("body"), Part("gear"), Part("anim_headlight")
    # One smooth hull: a glazed nose, a slim neck, the round belly.
    body(p, [(1.60, 0.05, 0.60, 0.68, 2), (1.55, 0.10, 0.55, 0.73, 2), (1.42, 0.17, 0.50, 0.80, 2),
             (1.24, 0.225, 0.46, 0.87, 2.1), (1.02, 0.25, 0.43, 0.93, 2.2), (0.80, 0.255, 0.42, 0.97, 2.2),
             (0.55, 0.28, 0.40, 1.02, 2.3), (0.30, 0.32, 0.38, 1.07, 2.4), (0.05, 0.36, 0.37, 1.10, 2.5),
             (-0.30, 0.37, 0.37, 1.10, 2.6), (-0.70, 0.35, 0.39, 1.06, 2.6), (-1.00, 0.30, 0.42, 1.00, 2.5),
             (-1.16, 0.22, 0.48, 0.92, 2.3)], segs=24)
    for k in range(6):  # the nose's frame
        a = math.radians(30 + 24 * k)
        c, s = math.cos(a), math.sin(a)
        p.beam((0.045 * c, 1.60, 0.64 + 0.04 * s), (0.232 * c, 1.23, 0.665 + 0.215 * s), 0.022, 0.018, "trim", up=(c, 0, s))
    # The collar behind the neck with its two scoops, and the spine.
    body(p, [(0.10, 0.12, 1.00, 1.10, 2.4), (-0.04, 0.20, 0.98, 1.17, 2.6), (-0.45, 0.17, 0.98, 1.17, 2.6),
             (-0.95, 0.06, 0.94, 1.09, 2.4)], segs=16)
    p.box((0, -0.62, 1.12), (0.035, 0.75, 0.09), "trim", bevel=0.01)
    for s in (1, -1):
        body(p, [(0.26, 0.09, 0.80, 0.98, 2.2), (0.24, 0.125, 0.77, 1.01, 2.2), (0.02, 0.13, 0.74, 1.05, 2.3),
                 (-0.40, 0.09, 0.74, 1.02, 2.4)], cx=s * 0.27, segs=14)
        p.cyl((s * 0.27, 0.262, 0.89), 0.075, 0.012, "dark", segs=14, axis="Y")
        # The wing plate: one flat shield leaning forward and out, its rim white.
        edge = [(1.04, 1.15), (1.23, 0.95), (1.27, 0.21), (1.52, -0.84), (0.82, -1.52), (0.45, -1.08), (0.66, -0.62),
                (0.66, -0.06), (0.42, 0.22)]

        def tilt(points, lift):
            return [(s * x, y, 0.63 - 0.19 * y - 0.3 * (x - 0.8) + lift) for x, y in points]

        # The painted face a rim's width inside the outline.
        inner = [(x + 0.035 * _side(edge, i)[0], y + 0.035 * _side(edge, i)[1]) for i, (x, y) in enumerate(edge)]
        loft(p, [tilt(edge, -0.02), tilt(edge, 0.012)], "rim")
        loft(p, [tilt(inner, 0.0), tilt(inner, 0.03)], "wing")
        loft(p, [tilt(inner, -0.035), tilt(inner, 0.0)], "wing")
        # The arm that carries it, its actuator and the white coil spring.
        body(p, [(-0.26, 0.05, 0.86, 0.98, 4), (-0.30, 0.07, 0.84, 1.0, 4), (-0.52, 0.07, 0.84, 1.0, 4), (-0.56, 0.05, 0.86, 0.98, 4)],
             "trim", cx=s * 0.42, segs=12)
        p.beam((s * 0.32, -0.40, 0.88), (s * 0.80, -0.46, 0.77), 0.12, 0.07, "hull", bevel=0.015)
        p.beam((s * 0.36, -0.28, 0.86), (s * 0.78, -0.38, 0.76), 0.05, 0.05, "trim", bevel=0.01)
        p.box((s * 0.86, -0.60, 0.79), (0.13, 0.46, 0.10), "trim", bevel=0.02)
        p.box((s * 0.95, -0.62, 0.79), (0.05, 0.32, 0.07), "brass", bevel=0.01)
        a, b = (s * 0.86, -0.36, 0.765), (s * 0.86, 0.22, 0.655)
        p.tube(a, b, 0.024, "bare", segs=8)
        p.tube((s * 0.86, 0.20, 0.66), (s * 0.86, 0.27, 0.645), 0.05, "trim", segs=10)
        coil, turns = [], 8
        for k in range(turns * 6 + 1):
            t, w = k / (turns * 6), 2 * math.pi * k / 6
            coil.append((a[0] + 0.055 * math.cos(w), a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t + 0.055 * math.sin(w)))
        for q, r in zip(coil, coil[1:]):
            p.tube(q, r, 0.0135, "rim", segs=4, caps=False)
        # Tail booms and the twin engines.
        body(p, [(-0.45, 0.03, 0.62, 0.80, 4), (-0.70, 0.045, 0.55, 0.90, 4), (-1.30, 0.045, 0.52, 0.92, 4), (-1.50, 0.03, 0.56, 0.86, 3)],
             cx=s * 0.40, segs=12)
        body(p, [(-0.90, 0.13, 0.54, 0.80, 2), (-1.16, 0.145, 0.525, 0.815, 2), (-1.24, 0.135, 0.535, 0.805, 2)], "bare", cx=s * 0.17, segs=18)
        nozzle(p, s * 0.17, -1.20, 0.69, 0.125, 0.22)
        rod(p, s * 0.045, 1.52, 1.66, 0.58, 0.012, "gun")
    p.cyl((0, 1.602, 0.64), 0.05, 0.02, "trim", segs=12, axis="Y")
    lamps.cyl((0, 1.616, 0.64), 0.034, 0.012, "lamp", segs=12, axis="Y")
    for x, y in ((0.0, 0.95), (0.30, -0.62), (-0.30, -0.62)):
        gear(legs, x, y, 0.5)
    return [p, legs, lamps]


def _side(points, i):
    """The inward direction at corner i of an outline."""
    n = len(points)
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(points, points[1:] + points[:1]))
    turn = 1.0 if area > 0 else -1.0
    out = [0.0, 0.0]
    for a, b in ((points[i - 1], points[i]), (points[i], points[(i + 1) % n])):
        dx, dy = b[0] - a[0], b[1] - a[1]
        k = math.hypot(dx, dy)
        out[0] += -dy / k * turn
        out[1] += dx / k * turn
    k = max(math.hypot(*out), 1e-6)
    return out[0] / k, out[1] / k


RAPTOR_WING = [(0.25, 0.10, -1.42, 0.74, 0.20), (0.50, 0.16, -1.60, 0.75, 0.17), (0.80, 0.20, -1.66, 0.735, 0.14),
               (1.10, 0.23, -1.61, 0.70, 0.12), (1.41, 0.25, -1.50, 0.65, 0.105), (1.80, 0.27, -1.24, 0.57, 0.085),
               (1.98, 0.13, -1.09, 0.525, 0.075), (2.12, 0.02, -0.96, 0.485, 0.065), (2.45, -0.24, -0.64, 0.38, 0.045),
               (2.70, -0.43, -0.46, 0.30, 0.014)]


def raptor():
    """The jet's and the flying fortress's shape: they share it in the mod."""
    p, legs, lamps = Part("body"), Part("gear"), Part("anim_headlight")
    # The long neck and nose.
    body(p, [(2.12, 0.10, 0.60, 0.76, 2.2), (2.06, 0.14, 0.56, 0.81, 2.2), (1.86, 0.175, 0.52, 0.86, 2.3),
             (1.62, 0.20, 0.49, 0.90, 2.4), (1.60, 0.21, 0.48, 0.91, 2.4), (1.20, 0.245, 0.45, 0.95, 2.5),
             (0.85, 0.26, 0.43, 0.98, 2.5), (0.45, 0.26, 0.42, 1.00, 2.5), (0.15, 0.29, 0.41, 1.00, 2.5),
             (-0.05, 0.36, 0.40, 1.00, 2.6), (-0.3, 0.40, 0.40, 1.00, 2.6)], segs=20)
    # The armoured back: broad square shoulders narrowing to the tail, a painted rail down each side.
    back = [(0.04, 0.44, 0.50, 1.04, 4.5), (0.01, 0.50, 0.44, 1.10, 4.5), (-0.30, 0.48, 0.42, 1.16, 4.2),
             (-0.80, 0.41, 0.42, 1.16, 3.8), (-1.25, 0.32, 0.45, 1.09, 3.2), (-1.27, 0.30, 0.46, 1.07, 3),
             (-1.60, 0.245, 0.50, 0.99, 2.6), (-1.93, 0.20, 0.54, 0.92, 2.2)]
    body(p, back, segs=24)
    for s in (1, -1):
        rail = []
        for y, share in ((0.0, 0.86), (-0.30, 0.86), (-0.55, 0.85), (-0.80, 0.84), (-1.25, 0.80)):
            a, b = next((q, r) for q, r in zip(back, back[1:]) if q[0] >= y >= r[0])
            t = (a[0] - y) / max(a[0] - b[0], 1e-6)
            w, z0, z1, e = (a[k] + (b[k] - a[k]) * t for k in range(1, 5))
            rail.append((s * share * w, y, (z0 + z1) / 2 + (z1 - z0) / 2 * (1 - share ** e) ** (1 / e) + 0.004))
        p.pipe(rail, 0.026, "trim", segs=8)
    # The canopy, a teardrop with a raised sill.
    body(p, [(0.78, 0.035, 0.90, 0.985, 2), (0.66, 0.12, 0.90, 1.05, 2), (0.42, 0.175, 0.90, 1.14, 2), (0.20, 0.17, 0.90, 1.18, 2),
             (0.04, 0.11, 0.90, 1.15, 2)], "canopy", segs=18)
    sill = [(0.0, 0.83, 0.985), (0.13, 0.68, 1.0), (0.195, 0.43, 1.02), (0.195, 0.18, 1.045), (0.13, 0.03, 1.06)]
    for s in (1, -1):
        for a, b in zip(sill, sill[1:]):
            p.tube((s * a[0], a[1], a[2]), (s * b[0], b[1], b[2]), 0.022, "hull", segs=6)
    # Three bright exhaust bars on the back.
    p.box((0, -1.09, 1.12), (0.25, 0.54, 0.05), "dark", bevel=0.012)
    for k in (-1, 0, 1):
        p.box((k * 0.066, -1.09, 1.155), (0.042, 0.50, 0.05), "rim", bevel=0.014)
    wing(p, RAPTOR_WING)
    for s in (1, -1):
        for x, y, z in ((0.92, 0.10, 0.775), (1.12, 0.13, 0.75), (1.36, 0.15, 0.715), (1.62, 0.16, 0.665), (1.80, 0.16, 0.625)):
            p.cyl((s * x, y, z), 0.032, 0.03, "rim", segs=10, bevel=0.008)
        for x, y, z in ((2.24, 0.0, 0.46), (2.40, -0.12, 0.41)):  # wing tip guns in their sockets
            rod(p, s * x, y - 0.42, y - 0.05, z + 0.02, 0.028, "hull", segs=10, tip=0.045)
            rod(p, s * x, y - 0.05, y + 0.02, z + 0.02, 0.045, "dark", segs=10)
            rod(p, s * x, y, y + 0.36, z + 0.02, 0.02, "rim", segs=8, tip=0.012)
        # Nacelles under the wing: the lit front, the white outlet behind.
        body(p, [(0.10, 0.095, 0.50, 0.70, 2.2), (0.04, 0.115, 0.48, 0.72, 2.2), (-0.80, 0.125, 0.46, 0.70, 2.2),
                 (-1.62, 0.095, 0.49, 0.67, 2)], cx=s * 0.62, segs=16)
        body(lamps, [(0.30, 0.03, 0.57, 0.63, 2), (0.27, 0.065, 0.535, 0.665, 2), (0.19, 0.088, 0.51, 0.69, 2),
                     (0.09, 0.092, 0.505, 0.695, 2)], "lamp", cx=s * 0.62, segs=16)
        nozzle(p, s * 0.62, -1.60, 0.58, 0.085, 0.2)
        # The five-fingered aerial on the leading edge.
        p.tube((s * 0.97, 0.16, 0.71), (s * 0.97, 0.36, 0.71), 0.022, "prong", segs=8)
        p.sphere((s * 0.97, 0.37, 0.71), 0.032, "prong", segs=8, rings=5)
        for a, n in ((-58, 0.26), (-30, 0.32), (0, 0.34), (30, 0.32), (58, 0.26)):
            dx, dy = math.sin(math.radians(a)), math.cos(math.radians(a))
            p.tube((s * 0.97, 0.37, 0.71), (s * 0.97 + dx * n, 0.37 + dy * n, 0.71 + 0.05 * (1 - abs(dx))), 0.018, "prong", segs=6,
                   radius_top=0.009)
        rod(p, s * 0.07, 2.05, 2.29, 0.68, 0.034, "rim", segs=10, tip=0.026)
        rod(p, s * 0.07, 1.9, 2.12, 0.68, 0.045, "dark", segs=10)
    # The caged main outlet.
    body(p, [(-1.90, 0.17, 0.56, 0.90, 2), (-2.12, 0.14, 0.59, 0.87, 2)], "dark", segs=18)
    p.cyl((0, -2.19, 0.73), 0.125, 0.12, "hot", segs=18, axis="Y")
    for k in range(12):
        a = 2 * math.pi * k / 12
        c, s = math.cos(a), math.sin(a)
        p.beam((0.198 * c, -1.90, 0.73 + 0.188 * s), (0.135 * c, -2.27, 0.73 + 0.13 * s), 0.038, 0.03, "rim", up=(c, 0, s), bevel=0.006)
    for y, r in ((-1.93, 0.205), (-2.26, 0.142)):
        ring = [(r * math.cos(2 * math.pi * k / 18), y, 0.73 + 0.96 * r * math.sin(2 * math.pi * k / 18)) for k in range(18)]
        for a, b in zip(ring, ring[1:] + ring[:1]):
            p.tube(a, b, 0.02, "rim", segs=5, caps=False)
    for x, y in ((0.0, 1.25), (0.42, -0.75), (-0.42, -0.75)):
        gear(legs, x, y, 0.52)
    return [p, legs, lamps]


# ---------------------------------------------------------------------------------------------
# Paint. Lines and patches are given on the right-hand side; the left mirrors them.

def common(s, bare="777672"):
    """The solids every craft shares: bare metal, guns, tyres, hot outlets, lamps."""
    s.paint(s.mat("bare"), bare, 0.42, 0.85)
    s.paint(s.mat("dark"), "24231f", 0.62, 0.55)
    s.paint(s.mat("gun"), "8d8b84", 0.34, 0.9)
    s.paint(s.mat("tyre"), "1b1a18", 0.93, 0.0)
    s.paint(s.mat("brass"), "a8742a", 0.42, 0.85)
    s.paint(s.mat("rim"), "c9c6bb", 0.42, 0.25)
    metal = s.mat("bare", "gun")
    s.paint(metal * step(0.45, 0.75, s.noise((6, 1.5, 6), 5)) * 0.65, "3b3630", 0.7, 0.5)
    s.shade(1.0 + metal * 0.25 * (s.noise((90, 3, 90), 6, True) - 0.5))


def outlets(s):
    """White hot in the middle, burnt towards the rim (drawn on the outlets' discs)."""
    hot = s.mat("hot")
    s.paint(hot, "f4efe2", 0.7, 0.0)
    s.paint(hot * step(0.35, 0.75, s.noise(14, 8)) * 0.35, "e8b98a", 0.8, 0.0)


def lamps(s, colour, deep):
    m = s.mat("lamp")
    s.paint(m, colour, 0.22, 0.0)
    s.paint(m * step(0.4, 0.8, s.noise(12, 9)) * 0.6, deep, 0.25, 0.0)


def lines(s, mask, routes, width=0.012, rivets=True, px=None, py=None):
    """Panel lines (each a list of points) with a row of rivets beside them."""
    px = np.abs(s.x) if px is None else px
    py = s.y if py is None else py
    for route in routes:
        d, a = polyline(px, py, route)
        s.groove(d, width, 0.007, mask)
        if rivets:
            s.rivets(d, a, width + 0.022, mask=mask)


def rings(s, mask, ys, width=0.011):
    """Panel joints round a fuselage at each y, riveted."""
    around = np.arctan2(s.z - 0.7, s.x) * 0.35
    for y in ys:
        s.groove(s.y - y, width, 0.006, mask)
        s.rivets(s.y - y, around, width + 0.02, mask=mask)


def streaks(s, mask, colour, amount=0.6, seed=0):
    """Dirt drawn backwards by the wind."""
    n = s.noise((16, 0.9, 16), 50 + seed) * step(0.35, 0.65, s.noise(2.2, 51 + seed))
    s.paint(mask * amount * step(0.30, 0.52, n), colour, 0.85, 0.05)


def soot_at(s, mask, y, reach, amount=0.85):
    """Soot from y backwards, fading over `reach`."""
    t = step(y + reach, y, s.y) * (0.55 + 0.6 * s.noise(7, 61))
    s.paint(mask * np.clip(t, 0, 1) * amount, "171310", 0.9, 0.1)


def gunship_paint(s):
    common(s)
    skin_ = s.mat("hull", "wing", "trim")
    s.paint(skin_, "7f8073", 0.62, 0.25)
    # Faded camouflage: stone, moss and rust-brown patches with ragged edges.
    big = s.noise((2.6, 3.4, 2.6), 1)
    ragged = 0.10 * (s.noise(17, 2) - 0.5)
    s.paint(skin_ * step(0.53, 0.57, big + ragged) * 0.8, "646857", 0.68, 0.18)
    s.paint(skin_ * step(0.60, 0.64, s.noise((3.6, 2.6, 3.6), 3) + ragged) * 0.75, "74685a", 0.7, 0.2)
    s.paint(skin_ * step(0.62, 0.65, s.noise((4.0, 5.0, 4.0), 4) - ragged) * 0.8, "959584", 0.6, 0.25)
    s.paint(s.mat("trim"), "3a3a33", 0.6, 0.45)
    flat = s.mat("wing") * step(0.35, 0.6, np.abs(s.nz))
    lines(s, flat, [[(1.05, 0.62), (1.12, -0.10), (1.27, -0.80)], [(1.98, 0.24), (1.95, -0.36)], [(2.55, 0.02), (2.52, -0.40)],
                    [(1.10, 0.18), (1.96, -0.06), (2.54, -0.20), (3.0, -0.38)], [(0.45, 0.30), (1.10, 0.18)],
                    [(1.52, 0.10), (1.50, -0.48)], [(0.80, 0.24), (0.86, 0.75)]])
    hull = s.mat("hull")
    rings(s, hull * (np.abs(s.x) < 0.46), [1.62, 1.36, 0.95, 0.45, 0.10, -0.25, -0.60, -0.95, -1.35], 0.012)
    rings(s, hull * (np.abs(s.x) >= 0.36), [0.62, 0.05, -0.62, -1.47, -1.78], 0.012)
    lines(s, hull * step(0.45, 0.7, s.nz), [[(0.17, 1.75), (0.19, 1.25)], [(0.15, 0.58), (0.17, -0.40)], [(0.52, 0.85), (0.50, -0.30)]])
    lines(s, hull * step(0.45, 0.7, np.abs(s.nx)), [[(-1.3, 0.62), (1.7, 0.64)]], px=s.y, py=s.z)
    # Dark vents under the slats.
    vent = flat * np.clip(np.maximum(1 - step(0.05, 0.09, polyline(np.abs(s.x), s.y, [(0.34, -0.09), (1.25, -0.42)])[0]),
                                     1 - step(0.03, 0.06, polyline(np.abs(s.x), s.y, [(0.34, -0.34), (0.78, -0.53)])[0])), 0, 1)
    s.paint(vent, "100e0c", 0.9, 0.2)
    s.h -= vent * 0.01
    # The cockpit's panes: dark steel frame, dusty blue glass.
    cab = s.mat("canopy")
    s.paint(cab, "4b4c42", 0.6, 0.35)
    pane = cab * step(0.90, 0.93, s.z) * step(0.80, 0.84, s.y) * step(0.02, 0.035, np.abs(np.abs(s.x) - 0.085)) * step(0.015, 0.03, np.abs(s.y - 1.09))
    s.paint(pane, "1f4a63", 0.12, 0.15)
    s.paint(pane * step(0.4, 0.75, s.noise((5, 9, 5), 6)) * 0.55, "4f86a3", 0.16, 0.1)
    s.paint(s.mat("pod"), "7a1c10", 0.5, 0.2)
    s.shade(1.0 - s.mat("pod") * 0.8 * (np.abs((s.x * 34) % 2 - 1) > 0.62))
    outlets(s)
    streaks(s, skin_, "2f2a22", 0.55)
    s.rust(skin_ * step(0.60, 0.72, s.noise(5.5, 7)) * 0.42)
    s.wear(skin_ * np.clip(s.edge + 0.35 * step(0.55, 0.7, s.noise(3.1, 8)), 0, 1))
    leading = flat * (1 - step(0.0, 0.05, polyline(np.abs(s.x), s.y, [(0.72, 0.76), (1.0, 0.59), (1.97, 0.225), (2.76, -0.09), (3.1, -0.45)])[0]))
    s.wear(leading, amount=0.9)
    soot_at(s, skin_ * (np.abs(s.x) > 0.36), -2.04, 0.42)
    lamps(s, "c4661c", "7e2d10")
    s.grime(0.8)
    s.finish(0.13)


def cargo_paint(s):
    common(s)
    skin_ = s.mat("hull", "wing", "trim")
    s.paint(skin_, "2d4c82", 0.50, 0.30)
    s.paint(skin_ * step(0.45, 0.68, s.noise(2.4, 1)) * 0.6, "20386a", 0.58, 0.28)
    s.paint(skin_ * step(0.52, 0.75, s.noise((5, 2.2, 5), 2)) * 0.5, "4466a0", 0.5, 0.3)
    s.paint(s.mat("trim"), "161c28", 0.55, 0.5)
    hull = s.mat("hull")
    middle = hull * (np.abs(s.x) < 0.385)
    # The glazed nose, black glass between the frame's bars.
    glass = middle * step(1.235, 1.25, s.y) * step(0.56, 0.60, s.z)
    s.paint(glass, "0b121a", 0.10, 0.2)
    s.paint(glass * step(0.5, 0.8, s.noise((8, 4, 8), 3)) * 0.5, "7e97a8", 0.14, 0.1)
    rings(s, middle * (1 - glass), [1.23, 0.92, 0.62, 0.32, -0.12, -0.58, -0.92], 0.010)
    lines(s, middle * step(0.5, 0.75, s.nz), [[(0.13, 0.60), (0.15, 0.10)], [(0.24, -0.10), (0.22, -0.95)]], 0.010)
    lines(s, middle * step(0.5, 0.75, np.abs(s.nx)), [[(-1.0, 0.62), (0.4, 0.62), (1.2, 0.64)]], 0.010, px=s.y, py=s.z)
    lines(s, hull * (np.abs(s.x) >= 0.385) * step(0.5, 0.7, np.abs(s.nx)), [[(-1.5, 0.72), (-0.6, 0.74)]], 0.010, px=s.y, py=s.z)
    flat = s.mat("wing") * step(0.5, 0.8, np.abs(s.nz))
    lines(s, flat, [[(1.05, 1.10), (1.02, 0.30), (1.10, -0.45), (1.46, -0.80)], [(1.02, 0.30), (1.25, 0.24)], [(0.50, 0.22), (1.02, 0.30)],
                    [(1.10, -0.45), (0.70, -0.72)], [(1.10, -0.45), (0.98, -1.34)]], 0.011)
    # Air-brake louvres and a hatch on each plate.
    louvre = flat * (np.abs(np.abs(s.x) - 1.13) < 0.10) * (np.abs(s.y + 0.12) < 0.17)
    s.groove((s.y * 1.0 + 0.12) % 0.068 - 0.034, 0.016, 0.009, louvre)
    hx, hy = np.abs(s.x) - 0.90, s.y + 1.12
    box = np.maximum(np.abs(hx) - 0.09, np.abs(hy) - 0.12)
    s.groove(box, 0.010, 0.006, flat)
    # The white rim: enamel, chipped.
    rim = s.mat("rim")
    s.paint(rim, "c6c5bd", 0.45, 0.1)
    s.wear(rim * 0.45, "4a4844", 0.6, 0.6)
    s.paint(s.mat("brass"), "6f7a2c", 0.5, 0.35)
    outlets(s)
    streaks(s, skin_, "0e1422", 0.55)
    s.wear(skin_ * np.clip(s.edge * 0.9 + 0.30 * step(0.58, 0.72, s.noise(3.4, 5)), 0, 1), "7d8694", amount=0.55)
    s.rust(skin_ * step(0.64, 0.74, s.noise(6.5, 7)) * 0.2)
    soot_at(s, s.mat("hull", "bare"), -1.50, 0.45)
    lamps(s, "e8dcb8", "b9a87c")
    s.grime(0.8)
    s.finish(0.11)


def raptor_paint(main, deep, light, stripe, nose, back_line, prong, canopy, lamp):
    """The jet's and the fortress's paint: one pattern, two liveries."""
    def paint(s):
        common(s)
        skin_ = s.mat("hull", "wing", "trim")
        s.paint(skin_, main, 0.55, 0.28)
        s.paint(skin_ * step(0.42, 0.68, s.noise((2.0, 3.0, 2.0), 1)) * 0.65, deep, 0.62, 0.25)
        s.paint(skin_ * step(0.55, 0.78, s.noise((6, 2.0, 6), 2)) * 0.5, light, 0.55, 0.28)
        ax = np.abs(s.x)
        flat = s.mat("wing") * step(0.3, 0.55, np.abs(s.nz))
        w = s.mat("wing")
        # The dark band along the leading edge and two bent stripes across each wing.
        ragged = 0.03 * (s.noise(10, 3) - 0.5)
        front, _ = polyline(ax, s.y, [(0.3, 0.12), (0.80, 0.20), (1.80, 0.27), (2.12, 0.02)])
        dark = (1 - step(0.335, 0.35, front + ragged)) * (ax < 2.10)
        for route in ([(1.02, -0.12), (0.93, -0.72), (0.64, -1.12), (0.42, -1.70)], [(1.72, -0.10), (1.66, -0.52), (1.42, -0.95), (1.20, -1.62)]):
            d, _ = polyline(ax, s.y, route)
            dark = np.maximum(dark, 1 - step(0.125, 0.138, d + ragged * 0.5))
        s.paint(w * dark, stripe, 0.68, 0.30)
        s.paint(w * dark * step(0.5, 0.75, s.noise((4, 7, 4), 4)) * 0.45, "6d6a64", 0.6, 0.35)
        # Panel lines: along the span, along the stripes, and the hinge of the outer wing.
        lines(s, flat, [[(0.30, -0.62), (0.90, -0.74), (1.45, -0.50), (2.10, -0.10)], [(1.17, 0.18), (1.06, -0.72), (0.78, -1.18), (0.58, -1.62)],
                        [(1.86, 0.20), (1.80, -0.56), (1.56, -1.0), (1.36, -1.52)], [(2.12, 0.02), (2.04, -1.0)],
                        [(0.30, -0.24), (1.10, -0.12), (1.82, -0.08)], [(0.42, -1.34), (1.45, -1.28), (1.95, -0.98)]], 0.013)
        hull = s.mat("hull")
        mid = hull * (ax < 0.52)
        shoulder = step(0.985, 1.03, s.z) * (s.y < 0.06)
        rings(s, mid * (1 - shoulder), [1.84, 1.34, 1.02, 0.80], 0.010)
        rings(s, mid * (s.y < 0.06), [-0.32, -0.80, -1.26, -1.62], 0.011)
        lines(s, mid * step(0.4, 0.7, s.nz) * (s.y < 0.0), [[(0.21, 0.0), (0.13, -0.70), (0.10, -1.8)]], 0.010)
        lines(s, mid * step(0.4, 0.7, np.abs(s.nx)), [[(-1.8, 0.74), (0.0, 0.76)], [(0.1, 0.68), (1.6, 0.70)]], 0.010, px=s.y, py=s.z)
        lines(s, mid * step(0.4, 0.7, s.nz) * (s.y > 0.8), [[(0.10, 1.60), (0.12, 0.85)]], 0.010, rivets=False)
        # The nose cone in its own metal, with a row of little ports round its back edge.
        cone = hull * step(1.605, 1.612, s.y) * (ax < 0.3)
        s.paint(cone, nose, 0.42, 0.55)
        s.shade(1.0 + cone * 0.35 * (s.noise((30, 3, 30), 5, True) - 0.5))
        around = np.arctan2(s.z - 0.69, s.x) * 0.2
        s.rivets(s.y - 1.70, around, 0.0, 0.09, 0.017, cone, -0.006)
        s.paint(s.mat("trim"), back_line, 0.42, 0.15)
        s.paint(s.mat("prong"), prong, 0.6, 0.4)
        glass = s.mat("canopy")
        s.paint(glass, canopy, 0.07, 0.1)
        s.paint(glass * step(0.62, 0.8, s.noise((3, 6, 3), 6)) * 0.35, "8a8f8f", 0.12, 0.05)
        bow = glass * (1 - step(0.012, 0.022, np.abs(s.y - 0.24)))
        s.paint(bow, deep, 0.5, 0.4)
        outlets(s)
        streaks(s, skin_, "231a15", 0.55)
        rows = s.mat("rim")
        s.paint(rows * step(0.5, 0.75, s.noise((9, 3, 9), 7)) * 0.55, "77716a", 0.55, 0.45)
        s.wear((skin_ - 0.65 * s.mat("trim")) * np.clip(s.edge * 0.9 + 0.32 * step(0.56, 0.72, s.noise(3.2, 8)), 0, 1), "8d8882")
        leading = flat * (1 - step(0.0, 0.045, polyline(ax, s.y, [(0.8, 0.20), (1.80, 0.27), (2.12, 0.02), (2.7, -0.43)])[0]))
        s.wear(leading, "96928b", amount=0.9)
        s.rust(skin_ * step(0.63, 0.74, s.noise(6.0, 9)) * 0.45)
        soot_at(s, hull * (ax < 0.4), -1.93, 0.40, 0.75)
        soot_at(s, hull * (ax >= 0.4), -1.62, 0.35, 0.75)
        soot_at(s, rows * (s.y < -1.8), -2.28, 0.25, 0.8)
        soot_at(s, rows * (s.y > -1.5) * (s.y < -0.7) * (ax < 0.2), -1.34, 0.30, 0.55)
        lamps(s, *lamp)
        s.grime(0.8)
        s.finish(0.12)
    return paint


MODELS = {
    "gunship": (gunship, gunship_paint, ("ffb060", 2.2)),
    "cargo-plane": (cargo_plane, cargo_paint, ("ffe8b0", 2.0)),
    "jet": (raptor, raptor_paint("74211a", "4a1512", "8d3022", "35322f", "71839f", "c4802a", "6b2a1c", "1c0f0e", ("d58a1e", "a8480f")),
            ("ffb050", 2.4)),
    "flying-fortress": (raptor, raptor_paint("ab8670", "8a6853", "bd9c85", "77706a", "948b82", "6d5b4c", "705540", "0b1f29",
                                             ("bf4a14", "8a2409")), ("ff8a40", 2.4)),
}

for name, (build, painter, glow) in MODELS.items():
    if args.names and name not in args.names:
        continue
    parts = build()
    out = os.path.join(HERE, "models")
    grounded, airborne = os.path.join(out, name + ".glb"), os.path.join(out, name + "-flying.glb")
    stats = skin.write(parts, grounded, painter, size=1024, glows={"lamp": (glow[0], glow[1], False)},
                       also={airborne: ("gear",)})
    # Aircraft-space-age's carbon fibre ones are drawn with the same pictures as the others.
    shutil.copyfile(grounded, os.path.join(out, name + "-carbon-fiber.glb"))
    shutil.copyfile(airborne, os.path.join(out, name + "-carbon-fiber-flying.glb"))
    at = np.array([v.co.v for q in parts for v in q.bm.verts])
    print(name, stats, "from", at.min(axis=0).round(2).tolist(), "to", at.max(axis=0).round(2).tolist())
