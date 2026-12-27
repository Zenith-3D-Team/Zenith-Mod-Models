#!/usr/bin/env python3
"""Builds this pack's models with Zenith's plain-Python model tools (no Blender).

    python generate.py --zenith <path to the Zenith repository> [names...]

Needs numpy and Pillow. Every shape and texture here is our own: shapes are modelled by hand to
the mod's proportions, surfaces are calculated (shapes.py). No mod picture is read or imported.
Blender coordinates: x east, y north, z up, 1 unit = 1 tile, origin at the footprint centre.
"""
import argparse
import math
import os

import numpy as np

import shapes as s

parser = argparse.ArgumentParser()
parser.add_argument("--zenith", required=True, help="the Zenith repository (holds tools/models)")
parser.add_argument("names", nargs="*", help="only these models")
args = parser.parse_args()
s.install(args.zenith)

from kit import Part  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
s.paints({
    "globe_cream": ("a39d84", 0.55, 0.1), "globe_trim": ("8f8a75", 0.5, 0.2),
    "hose_rust": ("6b452c", 0.5, 0.4), "hose_red": ("86281c", 0.45, 0.1), "hose_black": ("1c1a19", 0.8, 0.1),
    "duct_copper": ("7c4632", 0.45, 0.5), "pipe_steel_dark": ("55575a", 0.42, 0.85),
    "tank_steel_dark": ("5a5b5a", 0.45, 0.8), "glass_green": ("123d16", 0.15, 0.1), "glass_grey": ("4a5552", 0.15, 0.1),
    "wire_red": ("a33018", 0.5, 0.1),
    "drum_grey": ("8c8b80", 0.5, 0.3), "firebox_rust": ("5b4029", 0.7, 0.4), "firebox_pale": ("6b5a4a", 0.65, 0.4),
    "cat_yellow": ("d19400", 0.55, 0.1), "cat_dark": ("6d4c12", 0.6, 0.3), "fan_green": ("86a390", 0.5, 0.2),
    "stack_rust": ("6e4238", 0.75, 0.4), "tank_grey": ("8b8d8f", 0.5, 0.4), "dial_white": ("cfcabb", 0.4, 0.0),
    "drum_steel_dark": ("5c6268", 0.55, 0.6), "base_steel_dark": ("5b5650", 0.7, 0.5), "bottle_copper": ("9a5630", 0.4, 0.9),
    "tube_steel": ("8d8b86", 0.4, 0.85), "blade_grey": ("a3a5a3", 0.5, 0.2), "mast_steel": ("8b8e8e", 0.45, 0.7),
    "vent_black": ("121212", 0.8, 0.1),
})


def noise(x, y, z, scale):
    return s.bake_pbr.fbm3(np.stack([x, z, y], axis=1).astype(np.float32) * scale)


def bump(v, lo, hi):
    t = np.clip((v - lo) / (hi - lo), 0, 1)
    return t * t * (3 - 2 * t)


# ---------------------------------------------------------------------------------------------
# The big burner.

GLOBE = np.array([0.2, 0.0, 3.0])
GLOBE_R = 2.8
POT = np.array([-2.15, -3.15, 1.2])


def on(centre, radius, lon, lat, lift=0.0):
    """A point on a ball and the way out of it; lon counts from east towards north."""
    a, b = math.radians(lon), math.radians(lat)
    d = np.array([math.cos(a) * math.cos(b), math.sin(a) * math.cos(b), math.sin(b)])
    return np.asarray(centre) + d * (radius + lift), d


def globe_skin(x, y, z, nx, ny, nz):
    """Riveted plates on the globe and the small pot, water stains and rust under the rivets."""
    pot = (x + 2.15) ** 2 + (y + 3.15) ** 2 + (z - 1.2) ** 2 < 1.6
    c = np.where(pot[:, None], POT, GLOBE)
    r = np.where(pot, 1.15, GLOBE_R)
    d = np.stack([x, y, z], axis=1) - c
    lon = np.arctan2(d[:, 1], d[:, 0])
    lat = np.arcsin(np.clip(d[:, 2] / np.maximum(np.linalg.norm(d, axis=1), 1e-6), -1, 1))
    ball = np.abs(np.linalg.norm(d, axis=1) - r) < 0.06
    count = np.where(pot, 6, np.where(lat > 0.62, 4, 8))
    step = 2 * np.pi / count
    east = s.near(lon, step, 0.35) * r * np.cos(lat)
    rows = np.where(pot, 0.45, 0.62), np.where(pot, -0.55, -0.1)
    north = np.where(np.abs(lat - rows[0]) < np.abs(lat - rows[1]), lat - rows[0], lat - rows[1]) * r
    east = np.where(lat > np.where(pot, 1.0, 1.2), 9.0, east)
    seam = np.maximum(s.groove(east, 0.035), s.groove(north, 0.035)) * ball
    along = np.where(np.abs(east) < np.abs(north), lat * r, lon * r * np.cos(lat))
    away = np.minimum(np.abs(east), np.abs(north))
    rivet = s.dots(away - 0.11, s.near(along, 0.25), 0.05) * ball
    grime = noise(x, y, z * 0.35, 1.7)
    streak = bump(noise(x * 5, y * 5, z * 0.35, 1.0), 0.5, 0.75) * np.clip(0.9 - np.abs(nz), 0, 1)
    low = bump(-d[:, 2] / r, -0.35, 0.95)
    rust = bump(noise(x, y, z, 4.0), 0.5, 0.72) * s.groove(away, 0.24) * ball
    return {"lift": rivet * 0.03 - seam * 0.03, "ao": 1 - 0.6 * seam,
            "tone": (0.78 + 0.45 * grime) * (1 - 0.35 * low), "dark": 0.55 * seam + 0.3 * streak + 0.3 * low * grime,
            "rust": 0.6 * rust + 0.2 * rivet, "bare": 0.3 * rivet}


def dull_skin(x, y, z, nx, ny, nz):
    """Old bare metal: blotches and darkening."""
    n = noise(x, y, z, 2.6)
    return {"tone": 0.7 + 0.6 * n, "rust": 0.5 * bump(noise(x + 7, y, z, 3.4), 0.58, 0.75)}


def big_burner():
    """9 x 9: the riveted globe, the cream pot with its neck and side tank at the south-west, two
    big brown hoses down the east side, two red hoses, and a steel tank at the south-east."""
    p = Part("body")
    g, r = GLOBE, GLOBE_R
    p.sphere(tuple(g), r, "globe_cream", segs=44, rings=26)
    # What it stands in: a black ring of machinery.
    s.lathe(p, (0.2, 0, 0), (0, 0, 1), [(3.1, 0), (3.1, 0.5), (2.7, 0.75), (2.35, 0.8), (2.3, 1.2), (0, 1.2)],
            "steel_black", 36)
    p.box((0.35, -2.75, 0.75), (2.1, 1.2, 1.3), "steel_black", bevel=0.08)
    p.box((0.3, -3.4, 0.55), (1.3, 0.3, 0.8), "steel_dark", bevel=0.05)
    for k in range(10):
        a = math.radians(-20 + 24 * k)
        p.box((0.2 + 2.95 * math.cos(a), 2.95 * math.sin(a), 0.55), (0.55, 0.35, 0.9), "steel_dark", bevel=0.06,
              rz=math.degrees(a))
    # Hooked struts from the plinth to the globe's underside.
    for x in (-0.15, 0.4, 0.95, 1.5):
        s.bent(p, [(x, -2.15, 1.75), (x, -2.62, 1.65), (x, -2.72, 1.3), (x, -2.5, 1.05)], 0.055, "tube_steel", 7, 0.12)
    # Inspection plate on top, bolted.
    c, d = on(g, r, 135, 66, -0.03)
    s.flange(p, c, d, 0.42, "globe_trim", "steel_black", 0.08, 12, 24, 0.04)
    # The two big corrugated hoses.
    for lon, lat, path in ((41, 66, [(1.4, 1.1, 6.1), (2.1, 1.5, 6.3), (2.9, 1.8, 5.75), (3.3, 1.75, 4.6), (3.45, 1.5, 3.0),
                                     (3.5, 1.3, 1.5)]),
                           (-54, 61, [(1.45, -1.6, 6.05), (2.0, -2.0, 5.75), (2.5, -2.25, 4.7), (2.85, -2.2, 3.4),
                                      (3.4, -1.9, 2.5), (3.85, -1.65, 1.6), (3.8, -1.7, 0.7)])):
        c, d = on(g, r, lon, lat, -0.08)
        s.flange(p, c, d, 0.68, "globe_trim", "globe_trim", 0.13, 16, 28, 0.055)
        s.lathe(p, c + d * 0.12, d, [(0.56, 0), (0.56, 0.1), (0.5, 0.14)], "steel_dark", 24)
        s.hose(p, [c + d * 0.1, c + d * 0.3] + path, 0.46, "hose_rust", "hose_black", 0.17, 14)
    # The red hoses, from the pot's neck.
    c, d = on(g, r, -81, 28, -0.04)
    s.flange(p, c, d, 0.24, "steel_dark", "steel_black", 0.07, 8, 16)
    s.hose(p, [(-1.75, -3.35, 3.85), (-1.45, -3.6, 3.62), (-0.8, -3.5, 3.45), (0.0, -3.25, 3.5), (0.55, -3.05, 4.0),
               c + d * 0.2, c], 0.17, "hose_red", "hose_black", 0.12, 9)
    s.hose(p, [(-1.75, -2.75, 4.35), (-1.45, -2.9, 4.85), (-0.9, -3.0, 4.6), (-0.1, -3.2, 3.35), (0.6, -3.25, 2.95),
               (1.35, -3.2, 2.95), (1.8, -3.15, 2.3)], 0.17, "hose_red", "hose_black", 0.12, 9)
    s.hose(p, [(-1.75, -3.85, 0.45), (-1.55, -4.25, 0.35), (-1.25, -4.3, 0.2), (-1.0, -3.8, 0.25), (-0.8, -3.4, 0.4)],
           0.2, "hose_red", "hose_black", 0.14, 9)
    # Double copper duct with clamps down the front, and one across the north-west.
    a, da = on(g, r, -117, 56, -0.05)
    b, db = on(g, r, -65, 24, -0.05)
    duct = [a, a + da * 0.24] + [on(g, r, lon, lat, 0.2)[0] for lon, lat in ((-104, 49), (-90, 41), (-77, 32))] + \
           [b + db * 0.24, on(g, r, -48, 18, 0.12)[0], on(g, r, -38, 16, 0.0)[0]]
    for off in (-0.1, 0.1):
        s.bent(p, [np.asarray(q) + (0.55 * off, 0.35 * off, off) for q in duct], 0.115, "duct_copper", 9, 0.2)
    for lon, lat in ((-109, 52), (-92, 42), (-71, 28)):
        c, d = on(g, r, lon, lat, 0.18)
        p.box((0, 0, 0), (0.2, 0.5, 0.34), "steel_dark", bevel=0.03, matrix=_facing(c, d, 32))
    s.bent(p, [on(g, r, 143, 33)[0], (-2.0, 1.7, 4.65), (-2.5, 1.65, 4.65), (-2.85, 1.6, 4.1), (-3.0, 1.5, 2.6),
               (-3.0, 1.4, 0.6)], 0.26, "duct_copper", 12, 0.25, (0.28, 0.6), "steel_dark")
    c, d = on(g, r, 143, 33, -0.05)
    s.flange(p, c, d, 0.45, "steel_dark", "steel_black", 0.09, 10, 20)
    # The thick steel pipe round the west side.
    c, d = on(g, r, 158, 26, -0.05)
    s.flange(p, c, d, 0.44, "globe_trim", "steel_black", 0.09, 14, 24, 0.035)
    s.bent(p, [c, c + d * 0.35, (-3.0, 0.75, 4.45), (-3.5, 0.35, 4.0), (-3.85, 0.0, 3.1), (-3.85, -0.2, 1.8), (-3.75, -0.2, 0.3)],
           0.26, "pipe_steel_dark", 12, 0.25, (0.22, 0.42, 0.7), "pipe_steel_dark")
    # Side tank, with its thin pipe to the globe.
    s.lathe(p, (-3.2, -1.2, 0.2), (0, 0, 1), [(0.52, 0), (0.52, 0.3), (0.5, 0.32), (0.5, 3.75), (0.44, 3.98), (0.28, 4.1), (0, 4.12)],
            "globe_cream", 22)
    c, d = on(g, r, -146, 46, -0.04)
    s.flange(p, c, d, 0.25, "globe_trim", "steel_black", 0.07, 8, 16)
    s.bent(p, [c, c + d * 0.4, (-2.2, -1.5, 5.6), (-2.85, -1.35, 5.15), (-3.15, -1.2, 4.6), (-3.2, -1.2, 4.2)], 0.11,
           "pipe_steel_dark", 9, 0.16, (0.3, 0.65), "pipe_steel_dark")
    s.flange(p, (-3.2, -1.2, 4.24), (0, 0, 1), 0.27, "globe_trim", "steel_black", 0.07, 8, 16)
    _porthole(p, (-3.4, -1.64, 3.45), (-0.45, -0.9, 0.1), 0.2, "glass_grey")
    s.bent(p, [(-2.95, -1.68, 2.1), (-2.9, -1.85, 2.0), (-2.9, -1.85, 1.6), (-2.95, -1.68, 1.45)], 0.05, "steel_black", 6, 0.1)
    # The pot, its collar and neck.
    p.sphere(tuple(POT), 1.15, "globe_cream", segs=28, rings=16)
    s.lathe(p, (-2.15, -3.15, 0.0), (0, 0, 1), [(0.95, 0), (0.95, 0.2), (0.7, 0.35)], "steel_dark", 24)
    s.lathe(p, (-1.85, -2.75, 1.7), (0, 0, 1), [(0.85, 0), (0.85, 0.35), (0.76, 0.4), (0.76, 0.72), (0.68, 0.78)], "steel_dark", 28)
    s.studs(p, (-1.85, -2.75, 2.05), (0, 0, 1), 0.8, 18, "globe_trim", 0.03, 0.05)
    s.lathe(p, (-1.85, -2.75, 2.4), (0, 0, 1), [(0.66, 0), (0.66, 1.2), (0.6, 1.55), (0.42, 1.85), (0.2, 1.97), (0, 1.98)],
            "globe_cream", 26)
    for c, d, r2 in (((-1.75, -2.75, 4.28), (0.1, -0.1, 1), 0.26), ((-1.75, -3.28, 3.8), (0.1, -1, 0.25), 0.25)):
        s.flange(p, c, d, r2, "steel_dark", "steel_black", 0.09, 6, 14)
    c, d = on(POT, 1.15, -112, 5, -0.05)
    _porthole(p, c, d, 0.42, "glass_grey")
    c, d = on(POT, 1.15, -165, 48, -0.04)
    s.flange(p, c, d, 0.36, "globe_trim", "steel_black", 0.08, 12, 20)
    s.bent(p, [c, c + d * 0.4, (-3.65, -2.75, 2.35), (-3.95, -2.35, 3.0), (-3.95, -2.0, 3.8), (-3.75, -1.7, 4.0), (-3.5, -1.5, 3.9)],
           0.22, "pipe_steel_dark", 12, 0.2, (0.3, 0.72), "pipe_steel_dark")
    c, d = on(POT, 1.15, -50, 30, -0.04)
    s.flange(p, c, d, 0.3, "steel_dark", "steel_black", 0.09, 10, 18)
    s.bent(p, [c, c + d * 0.35, (-0.9, -4.05, 1.55), (-0.62, -4.05, 0.9), (-0.55, -3.95, 0.25)], 0.15, "duct_copper", 10, 0.16)
    # The green porthole in its housing.
    c, d = on(g, r, -152, 15, -0.5)
    d = s.unit((-0.62, -0.75, 0.3))
    s.lathe(p, c - d * 0.1, d, [(0.75, 0), (0.62, 0.75), (0.6, 0.8)], "globe_cream", 24)
    _porthole(p, c + d * 0.68, d, 0.44, "glass_green")
    # The steel tank at the south-east.
    s.lathe(p, (1.95, -3.1, 0), (0, 0, 1), [(1.02, 0), (1.12, 0.12), (1.12, 0.75), (1.16, 0.78), (1.16, 0.88), (1.12, 0.92),
                                           (1.12, 1.55), (1.02, 1.72), (0.78, 1.8), (0.74, 1.76), (0.45, 1.76)], "tank_steel_dark", 32)
    s.studs(p, (1.95, -3.1, 1.74), (0, 0, 1), 0.9, 18, "steel_black", 0.035, 0.05)
    s.lathe(p, (1.95, -3.1, 1.7), (0, 0, 1), [(0.36, 0), (0.36, 0.22), (0.27, 0.28), (0.27, 0.52), (0.22, 0.56)], "tube_steel", 18)
    s.bent(p, [(2.1, -4.27, 0.12), (2.1, -4.28, 1.35), (2.2, -4.12, 1.68), (2.5, -3.72, 1.78)], 0.035, "wire_red", 6, 0.12)
    p.box((2.62, -3.97, 0.95), (0.42, 0.24, 0.3), "steel_black", bevel=0.04, rz=38)
    p.box((2.62, -3.92, 1.35), (0.5, 0.24, 0.12), "steel_dark", bevel=0.04, rz=38)
    s.bent(p, [(0.95, -3.35, 1.25), (0.68, -3.6, 1.2), (0.62, -3.7, 0.8), (0.7, -3.75, 0.2)], 0.16, "duct_copper", 10, 0.16)
    s.bent(p, [(-0.45, -2.75, 2.1), (-0.5, -3.25, 2.1), (-0.5, -3.6, 1.7), (-0.5, -3.75, 0.7), (-0.35, -3.95, 0.35),
               (0.3, -4.05, 0.3), (0.95, -3.7, 0.3)], 0.11, "pipe_steel_dark", 9, 0.18, (0.35, 0.62, 0.9), "pipe_steel_dark")
    # Black drums and boxes at the east where the hoses end.
    for x, y, z, r2, ln in ((2.9, -2.15, 1.0, 0.3, 1.1), (3.3, -1.75, 0.95, 0.32, 1.2), (3.15, -2.7, 0.55, 0.4, 1.0)):
        d = s.unit((0.75, -0.65, -0.1))
        s.lathe(p, np.array([x, y, z]) - d * ln / 2, d, [(r2 * 0.7, 0), (r2, 0.1), (r2, ln - 0.1), (r2 * 0.7, ln)], "tank_steel_dark", 16)
    p.box((3.75, -1.7, 0.4), (0.9, 1.3, 0.8), "steel_black", bevel=0.08)
    p.box((3.5, 1.35, 0.75), (1.1, 1.1, 1.5), "steel_black", bevel=0.08)
    for x, y, top in ((3.35, 0.35, 4.1), (3.75, -0.1, 3.75), (3.8, 0.45, 3.4)):
        s.bent(p, [(x - 0.45, y, top + 0.05), (x - 0.12, y, top + 0.1), (x, y, top - 0.25), (x, y, 1.6), (x, y, 0.2)], 0.17,
               "pipe_steel_dark", 10, 0.3, (0.35, 0.6), "pipe_steel_dark")
    fire = Part("anim_glow_door")
    p.box((0.3, -3.58, 0.42), (0.8, 0.1, 0.36), "steel_black", bevel=0.03)
    fire.box((0.3, -3.64, 0.42), (0.56, 0.02, 0.16), "fire")
    return [p, fire]


def _facing(c, d, roll=0.0):
    """A matrix that stands a shape's z along `d` at `c`."""
    from mathutils import Matrix
    u, v, d = s.frame(d)
    a = math.radians(roll)
    u, v = u * math.cos(a) + v * math.sin(a), v * math.cos(a) - u * math.sin(a)
    return Matrix([[*map(float, row)] for row in zip(u, v, d, c)] + [[0.0, 0.0, 0.0, 1.0]])


def _porthole(p, c, d, r, glass):
    c, d = np.asarray(c, float), s.unit(d)
    s.lathe(p, c, d, [(r * 1.15, 0), (r * 1.15, r * 0.25), (r, r * 0.42), (r * 0.74, r * 0.42), (r * 0.68, r * 0.2)], "globe_trim", 24)
    s.lathe(p, c, d, [(r * 0.7, r * 0.2), (r * 0.4, r * 0.29), (0, r * 0.31)], glass, 18)
    s.studs(p, c + d * r * 0.36, d, r * 0.95, 10, "steel_dark", r * 0.07, r * 0.08)


# ---------------------------------------------------------------------------------------------
# The small burner.

def drum_skin(x, y, z, nx, ny, nz):
    """Painted drums: a rust ring round the neck, runs down the sides."""
    top = bump(nz, 0.35, 0.75) * bump(z, 0.98, 1.06)
    n = noise(x, y, z, 5.0)
    run = bump(noise(x * 6, y * 6, z * 0.5, 1.5), 0.52, 0.7) * (1 - top)
    return {"tone": 0.7 + 0.55 * n, "rust": 0.75 * bump(n + 0.3 * top, 0.55, 0.8) + 0.4 * run, "dark": 0.3 * run}


def box_skin(x, y, z, nx, ny, nz):
    """Cast plates with bolts along their rims."""
    n = noise(x, y, z, 6.0)
    side = np.where(np.abs(nx) > np.abs(ny), y, x)
    b = s.dots(s.near(side, 0.17), s.near(z, 0.26, 0.17), 0.022) * (np.abs(nz) < 0.5)
    seam = s.groove(s.near(z, 0.26, 0.04), 0.012) * (np.abs(nz) < 0.5)
    return {"tone": 0.6 + 0.8 * n, "lift": 0.013 * b - 0.012 * seam, "bare": 0.4 * b, "dark": 0.5 * seam,
            "rust": 0.55 * bump(n, 0.5, 0.75)}


def drum(p, x, y, r=0.33):
    s.lathe(p, (x, y, 0.12), (0, 0, 1), [(r, 0), (r, 0.12), (r * 1.05, 0.14), (r * 1.05, 0.18), (r, 0.2), (r, 0.72), (r * 0.93, 0.82),
                                        (r * 0.6, 0.93), (r * 0.42, 0.95), (0, 0.95)], "drum_grey", 22)
    z = 1.07
    s.lathe(p, (x, y, z - 0.02), (0, 0, 1), [(r * 0.45, 0), (r * 0.45, 0.04), (r * 0.3, 0.06), (r * 0.24, 0.14), (0, 0.14)], "steel_dark", 12)
    s.studs(p, (x, y, z + 0.02), (0, 0, 1), r * 0.38, 6, "steel_black", 0.014, 0.016)
    s.bent(p, [(x - 0.07, y, z + 0.05), (x - 0.07, y, z + 0.22), (x + 0.07, y, z + 0.22), (x + 0.07, y, z + 0.05)], 0.018, "steel", 5, 0.07)
    p.tube((x, y, z), (x, y, z + 0.26), 0.022, "steel_dark", segs=6)


def furnace(p, glow, x, y, pale):
    """The firebox: a bolted block with a round mouth, facing south."""
    body = "firebox_pale" if pale else "firebox_rust"
    p.box((x, y, 0.4), (0.84, 0.56, 0.7), body, bevel=0.09)
    p.box((x, y - 0.24, 0.42), (0.6, 0.12, 0.56), body, bevel=0.03)
    d = (0, -1, 0)
    s.lathe(p, (x, y - 0.28, 0.44), d, [(0.2, 0), (0.2, 0.08), (0.18, 0.1), (0.15, 0.1), (0.145, 0.035), (0.1, 0.03), (0, 0.03)],
            ["bronze", "bronze", "bronze", "vent_black", "vent_black", "vent_black"], 20)
    s.studs(p, (x, y - 0.3, 0.44), d, 0.24, 8, "steel_dark", 0.016, 0.016, 22)
    s.lathe(glow, (x, y - 0.314, 0.39), d, [(0.075, 0), (0, 0.004)], "fire", 14)
    p.box((x, y - 0.32, 0.11), (0.62, 0.06, 0.05), "steel", bevel=0.01)
    for dx in (-0.34, 0.34):
        p.box((x + dx, y - 0.08, 0.08), (0.1, 0.5, 0.16), "steel_black", bevel=0.02)


def burner_generator(east):
    p, glow = Part("body"), Part("anim_glow_door")
    pipe = lambda pts, r=0.028, mat="tube_steel": s.bent(p, pts, r, mat, 6, 0.09)  # noqa: E731
    if not east:
        p.box((0.02, 0.38, 0.07), (2.45, 0.78, 0.1), "steel_black", bevel=0.02)
        for x in (-0.79, 0.03, 0.83):
            drum(p, x, 0.45)
        furnace(p, glow, 0.02, -0.58, False)
        # The round steam chest on the firebox and its two upright pipes.
        s.lathe(p, (0.02, -0.3, 0.55), (0, 0, 1), [(0.4, 0), (0.4, 0.2), (0.33, 0.33), (0.18, 0.41), (0, 0.43)], "drum_grey", 20)
        s.lathe(p, (0.02, -0.3, 0.68), (0, 0, 1), [(0.415, 0), (0.415, 0.05)], "firebox_rust", 20)
        for x, top in ((-0.09, 1.62), (0.12, 1.66)):
            pipe([(x, -0.42, 0.88), (x, -0.42, 1.1), (x, -0.4, top)], 0.045, "drum_grey")
            s.lathe(p, (x, -0.42, 0.86), (0, 0, 1), [(0.06, 0), (0.06, 0.05)], "steel_dark", 10)
        # The little engine at the west.
        p.box((-0.8, -0.2, 0.3), (0.6, 0.44, 0.4), "steel_black", bevel=0.05)
        for k in range(5):
            p.box((-1.0 + 0.1 * k, -0.2, 0.32), (0.035, 0.5, 0.46), "steel_dark")
        s.lathe(p, (-0.98, -0.34, 0.2), (1, 0, 0), [(0.13, 0), (0.15, 0.04), (0.15, 0.36), (0.13, 0.4)], "firebox_rust", 14)
        for z in (0.3, 0.62):
            pipe([(-1.12, 0.1, z), (-1.15, -0.4, z), (-0.95, -0.52, z), (-0.6, -0.5, z), (-0.42, -0.42, z - 0.05)])
        pipe([(-1.15, 0.45, 0.4), (-1.22, 0.42, 0.95), (-1.22, 0.45, 1.3)], 0.035, "firebox_rust")
        pipe([(-0.95, 0.05, 0.5), (-0.95, -0.02, 0.82), (-0.6, -0.05, 0.88), (-0.35, -0.1, 0.8)])
        # Tangle of pipes at the east, and the raking struts.
        for k, (a, b) in enumerate(((0.5, 0.86), (0.6, 0.74), (0.72, 0.62), (0.85, 0.5))):
            pipe([(0.35, -0.3 - 0.04 * k, 0.8 - 0.1 * k), (a, -0.28, b), (a + 0.12, -0.02, b - 0.05), (0.95, 0.08, 0.35 + 0.1 * k)],
                 0.026, ("tube_steel", "steel_dark", "firebox_rust", "steel_dark")[k])
        p.box((0.55, -0.16, 0.28), (0.45, 0.4, 0.36), "steel_black", bevel=0.05)
        pipe([(0.35, 0.1, 0.92), (0.8, 0.02, 0.95), (1.15, 0.1, 0.85), (1.2, 0.2, 0.35)], 0.032)
        p.beam((0.85, -0.05, 0.4), (1.18, -0.62, 0.03), 0.07, 0.05, "firebox_rust")
        p.beam((-1.05, -0.05, 0.4), (-1.12, -0.62, 0.03), 0.07, 0.05, "firebox_rust")
        for x in (-0.38, 0.43):
            p.tube((x, 0.35, 0.95), (x, 0.35, 0.3), 0.03, "steel_dark", segs=6)
            pipe([(x - 0.18, 0.3, 0.8), (x, 0.2, 0.86), (x + 0.18, 0.3, 0.8)], 0.024)
    else:
        p.box((0.0, 0.25, 0.07), (1.2, 2.1, 0.1), "steel_black", bevel=0.02)
        drum(p, 0.04, 0.95, 0.38)
        drum(p, 0.04, 0.2, 0.37)
        furnace(p, glow, -0.02, -0.98, True)
        p.box((-0.02, -0.75, 0.72), (0.66, 0.5, 0.12), "firebox_pale", bevel=0.04)
        # Fuel pipes from the drum down onto the firebox.
        pipe([(0.04, 0.1, 1.15), (0.06, -0.15, 1.2), (0.05, -0.38, 0.95), (0.0, -0.6, 0.76)], 0.04)
        pipe([(-0.65, -0.35, 0.62), (-0.55, -0.4, 0.86), (-0.1, -0.44, 0.9), (0.12, -0.5, 0.8)], 0.045)
        pipe([(-0.6, -0.55, 0.55), (-0.5, -0.6, 0.76), (-0.1, -0.62, 0.8)], 0.035)
        for k in range(3):
            pipe([(0.1 + 0.07 * k, -0.35, 0.8), (0.3 + 0.07 * k, -0.6, 0.86), (0.36 + 0.04 * k, -0.85, 0.6)], 0.022, "steel_dark")
        # Finned engine with its coil at the north-west.
        p.box((-0.74, 0.55, 0.42), (0.5, 0.55, 0.62), "steel_black", bevel=0.05)
        for k in range(5):
            p.box((-0.95 + 0.105 * k, 0.55, 0.52), (0.04, 0.6, 0.62), "steel_dark")
        s.bent(p, [(-0.98, 0.2, 0.4), (-0.85, 0.08, 0.62), (-0.55, 0.1, 0.7), (-0.38, 0.3, 0.5)], 0.075, "tube_steel", 10, 0.09)
        p.box((-0.72, -0.3, 0.32), (0.36, 0.8, 0.42), "steel_dark", bevel=0.05)
        for y in (-0.6, -0.3, 0.0):
            pipe([(-0.93, y, 0.1), (-0.95, y, 0.45), (-0.78, y, 0.6)], 0.03, "firebox_rust")
        pipe([(-0.62, 0.95, 0.4), (-0.62, 1.0, 0.95), (-0.42, 1.05, 1.0), (-0.28, 1.05, 0.85)], 0.035, "firebox_rust")
        s.lathe(p, (-0.52, 0.98, 0.9), (0, 0, 1), [(0.07, 0), (0.09, 0.05), (0.07, 0.14), (0, 0.16)], "tube_steel", 10)
        # Pump box and pipes at the east.
        p.box((0.54, 0.18, 0.5), (0.24, 0.4, 0.34), "pipe_steel_dark", bevel=0.05)
        pipe([(0.42, 1.1, 0.85), (0.56, 1.05, 0.9), (0.58, 0.8, 0.8), (0.58, 0.5, 0.45)], 0.032)
        for y in (-0.05, -0.35, -0.6):
            pipe([(0.5, y + 0.1, 0.15), (0.62, y, 0.3), (0.55, y - 0.05, 0.62)], 0.03, "steel_dark")
        for x in (-1, 1):
            p.beam((x * 0.5, -0.75, 0.5), (x * 0.74, -1.3, 0.03), 0.07, 0.05, "firebox_rust")
    return [p, glow]


# ---------------------------------------------------------------------------------------------
# The petroleum generator.

def cat_skin(x, y, z, nx, ny, nz):
    """Worn yellow paint: cabinet doors, panel joints, chips to primer."""
    n = noise(x, y, z, 5.0)
    fine = noise(x, y, z, 17.0)
    cabinet = (x > 0.42) & (y < -1.7) & (nx > 0.6) & (z < 1.0)
    door = (s.groove(y + 2.17, 0.014) + s.groove(z - 0.97, 0.012) + s.groove(z - 0.33, 0.012)) * cabinet
    slot = ((np.abs(s.near(z, 0.05)) < 0.012) & (np.abs(s.near(y, 0.46, -0.05)) < 0.1) & (z > 0.8)) * cabinet
    return {"tone": 0.72 + 0.55 * n, "lift": -0.014 * np.clip(door + slot, 0, 1), "ao": 1 - 0.5 * np.clip(door + slot, 0, 1),
            "dark": np.clip(0.75 * (door + slot), 0, 0.9) + 0.2 * bump(n, 0.6, 0.85), "rust": 0.45 * bump(fine, 0.66, 0.8)}


def plate_skin(x, y, z, nx, ny, nz):
    """The radiator's shell and the skid: flat black plate, dusty, with a few seams."""
    n = noise(x, y, z, 3.5)
    seam = np.maximum(s.groove(s.near(z, 0.62, 0.35), 0.014), 0) * (np.abs(nz) < 0.4)
    b = s.dots(s.near(z, 0.31, 0.2), np.where(np.abs(nx) > 0.6, s.near(y, 0.42, 0.2), s.near(x, 1.86, 0.93)), 0.022) * (np.abs(nz) < 0.4)
    return {"tone": 0.7 + 0.7 * n, "lift": 0.012 * b - 0.01 * seam, "dark": 0.4 * seam, "bare": 0.35 * b}


def petroleum_generator():
    """2 x 6: the radiator and its fan at the north end, the yellow V engine with two black air
    filters and two upright exhausts, the generator drum and junction box at the south, the
    control cabinet and the grey fuel tank on the east side."""
    p = Part("body")
    fan = Part("anim_spin_flywheel_ns", pivot=(0, 1.72, 1.2))
    for x in (-0.84, 0.84):
        p.box((x, -0.1, 0.16), (0.22, 5.7, 0.26), "base_steel_dark", bevel=0.02)
        for y in (-2.9, 2.72):
            p.box((x, y, 0.09), (0.26, 0.2, 0.18), "steel_black", bevel=0.02)
    for y in (-2.0, -0.55, 0.9):
        p.box((0, y, 0.14), (1.5, 0.2, 0.18), "steel_black", bevel=0.02)
    # Radiator: a tall open-topped shell and the shroud that narrows to the fan.
    p.box((0, 2.62, 1.2), (1.94, 0.56, 2.3), "plate_steel_black", bevel=0.03)
    p.box((0, 2.68, 2.38), (1.86, 0.34, 0.06), "base_steel_dark", bevel=0.015)
    p.box((0, 2.42, 2.33), (1.86, 0.1, 0.1), "plate_steel_black", bevel=0.02)
    for x in (-0.95, 0.95):
        p.box((x, 2.62, 1.25), (0.06, 0.66, 2.5), "plate_steel_black", bevel=0.012)
    s.lathe(p, (0, 2.62, 2.4), (0, 0, 1), [(0.09, 0), (0.09, 0.05), (0.06, 0.06), (0.055, 0.1), (0, 0.1)], "brass", 12)
    # Shroud: square at the radiator, round at the fan.
    square, circle = [], []
    for i in range(32):
        a = 2 * math.pi * i / 32
        c, d = math.cos(a), math.sin(a)
        k = 1 / max(abs(c), abs(d))
        square.append((c * k * 0.88, 2.36, 1.2 + d * k * 0.98))
        circle.append((c * 0.78, 1.72, 1.2 + d * 0.78))
    lip = [(x * 1.0, 1.6, z) for x, _, z in circle]
    inner = [(x * 0.95, 1.6, 1.2 + (z - 1.2) * 0.95) for x, _, z in circle]
    deep = [(x * 0.93, 1.95, 1.2 + (z - 1.2) * 0.93) for x, _, z in circle]
    s._rings(p, [square, circle, lip, inner, deep], ["plate_steel_black"] * 3 + ["vent_black"], False, True)
    # The fan: nine twisted blades and a hub.
    for k in range(9):
        a = 2 * math.pi * k / 9
        rows = []
        for r, w, tw in ((0.12, 0.13, 0.7), (0.4, 0.2, 0.5), (0.72, 0.24, 0.35)):
            t, rad = np.array([-math.sin(a), 0, math.cos(a)]), np.array([math.cos(a), 0, math.sin(a)])
            q = t * math.cos(tw) + np.array([0, -1.0, 0]) * math.sin(tw)
            c = np.array([0, 1.74, 1.2]) + rad * r
            f = np.cross(q, rad) * 0.008
            rows.append([c - q * w + f, c + q * w + f, c + q * w - f, c - q * w - f])
        s._rings(fan, rows, "fan_green", True, True)
    s.lathe(fan, (0, 1.85, 1.2), (0, -1, 0), [(0.2, 0), (0.2, 0.2), (0.15, 0.24), (0.15, 0.32), (0.19, 0.34), (0.19, 0.4), (0, 0.4)], "tube_steel", 20)
    for y in (1.36, 1.28, 1.2):
        s.lathe(p, (0, y, 1.2), (0, -1, 0), [(0.14, 0), (0.17, 0.02), (0.14, 0.05)], "tube_steel", 16)
    # Coolant pipes from the radiator to the engine.
    for x in (-1, 1):
        s.bent(p, [(x * 0.78, 2.4, 2.05), (x * 0.78, 2.1, 2.05), (x * 0.78, 1.55, 1.9), (x * 0.74, 1.2, 1.55), (x * 0.5, 1.05, 1.45), (x * 0.3, 1.0, 1.4)],
               0.075, "cat_yellow", 10, 0.13, (0.12,), "cat_yellow", 1.45)
    # Engine: crankcase, sump, V heads with six covers a side, manifolds.
    p.box((0, 0.25, 0.78), (0.72, 1.95, 0.72), "cat_yellow", bevel=0.1)
    p.box((0, 0.25, 0.4), (0.5, 1.7, 0.24), "cat_dark", bevel=0.06)
    p.box((0, 1.2, 0.9), (0.6, 0.14, 0.75), "cat_dark", bevel=0.05)
    for x in (-1, 1):
        p.beam((x * 0.36, -0.68, 1.12), (x * 0.36, 1.12, 1.12), 0.3, 0.22, "cat_yellow", up=(x * 0.5, 0, 1), bevel=0.04)
        for k in range(6):
            y = -0.52 + 0.3 * k
            s.lathe(p, (x * 0.4, y, 1.18), (x * 0.5, 0, 1), [(0.115, 0), (0.115, 0.06), (0.08, 0.1), (0.075, 0.17), (0.04, 0.19), (0, 0.19)],
                    "cat_yellow", 10)
            p.tube((x * 0.5, y, 1.0), (x * 0.55, y, 0.75), 0.05, "cat_dark", segs=6)
        s.bent(p, [(x * 0.14, 1.0, 1.32), (x * 0.14, 0.2, 1.36), (x * 0.16, -0.6, 1.36), (x * 0.3, -0.85, 1.3)], 0.055, "cat_yellow", 8, 0.2)
        # Turbo on its flange, elbow, black air filter lying along the engine with its cap.
        s.lathe(p, (x * 0.42, -0.72, 1.45), (0, -1, 0), [(0.13, -0.22), (0.13, -0.05), (0.22, -0.04), (0.22, 0.03), (0.17, 0.05), (0.17, 0.12),
                                                       (0.22, 0.13), (0.22, 0.2), (0.12, 0.22), (0.1, 0.34)], "cat_yellow", 18)
        s.bent(p, [(x * 0.42, -0.45, 1.5), (x * 0.42, -0.25, 1.52), (x * 0.4, -0.12, 1.68), (x * 0.38, 0.05, 1.82), (x * 0.38, 0.3, 1.82)],
               0.125, "pipe_steel_dark", 12, 0.08, (0.9,), "steel_black")
        s.lathe(p, (x * 0.38, 0.22, 1.82), (0, 1, 0), [(0.14, 0), (0.24, 0.05), (0.26, 0.08), (0.26, 0.3), (0.27, 0.31), (0.27, 0.34), (0.26, 0.35),
                                                     (0.26, 0.76), (0.22, 0.82), (0, 0.83)], "steel_black", 22)
        s.lathe(p, (x * 0.38, 0.5, 2.03), (0, 0, 1), [(0.12, 0), (0.12, 0.1), (0.2, 0.12), (0.21, 0.17), (0.17, 0.21), (0, 0.23)],
                ["steel_black", "steel_black", "steel_dark", "tube_steel", "tube_steel"], 20)
        # Exhaust: elbow, clamp and the rusty stack.
        s.bent(p, [(x * 0.42, -0.98, 1.42), (x * 0.42, -1.2, 1.36), (x * 0.42, -1.3, 1.5), (x * 0.42, -1.3, 1.62)], 0.1, "cat_yellow", 10, 0.08)
        s.flange(p, (x * 0.42, -1.3, 1.6), (0, 0, 1), 0.17, "bronze", "steel_dark", 0.05, 6, 14)
        s.lathe(p, (x * 0.42, -1.3, 1.64), (0, 0, 1), [(0.1, 0), (0.1, 0.14), (0.125, 0.15), (0.125, 0.95), (0.1, 0.95), (0.095, 0.5), (0, 0.5)],
                ["tube_steel", "tube_steel", "stack_rust", "stack_rust", "soot", "soot"], 16)
        # Engine feet.
        p.box((x * 0.55, 0.75, 0.42), (0.3, 0.24, 0.3), "steel_black", bevel=0.03)
    # Fuel filters on the east side.
    for y in (0.0, 0.26):
        s.lathe(p, (0.62, y, 0.42), (0, 0, 1), [(0.06, 0), (0.1, 0.04), (0.1, 0.32), (0.07, 0.36), (0.05, 0.42), (0, 0.42)], "cat_yellow", 12)
    s.bent(p, [(0.62, 0.0, 0.84), (0.62, 0.05, 0.9), (0.62, 0.22, 0.9), (0.62, 0.26, 0.84)], 0.025, "cat_yellow", 6, 0.06)
    # Generator drum with vent grilles, junction box, round end cover.
    s.lathe(p, (-0.06, -0.92, 0.85), (0, -1, 0), [(0.36, 0), (0.5, 0.12), (0.5, 0.36), (0.52, 0.38), (0.52, 0.42), (0.5, 0.44), (0.5, 1.35),
                                                 (0.45, 1.42), (0, 1.42)], "cat_yellow", 30)
    for a in (-38, 38):       # vent grilles on the drum's shoulders
        for j in range(4):
            for i in range(5):
                b = math.radians(90 + a + (i - 2) * 6.5)
                d = np.array([math.cos(b), 0, math.sin(b)])
                p.box((0, 0, 0), (0.05, 0.045, 0.012), "vent_black", matrix=_facing(np.array([-0.06, -1.33 - 0.062 * j, 0.85]) + d * 0.5, d, 90))
    p.box((-0.12, -1.98, 1.36), (0.98, 0.62, 0.5), "cat_yellow", bevel=0.03)
    p.box((-0.12, -1.98, 1.62), (1.02, 0.66, 0.03), "cat_yellow", bevel=0.01)
    p.box((-0.12, -2.22, 0.75), (1.0, 0.5, 1.0), "cat_yellow", bevel=0.05)
    s.lathe(p, (-0.12, -2.46, 0.8), (0, -1, 0), [(0.46, 0), (0.46, 0.12), (0.42, 0.17), (0, 0.18)], "cat_yellow", 28)
    s.bent(p, [(-0.18, -2.62, 1.2), (-0.18, -2.68, 1.24), (-0.06, -2.68, 1.24), (-0.06, -2.62, 1.2)], 0.016, "cat_dark", 5, 0.05)
    # Control cabinet: gauges on the sloped face, lamp, vent.
    p.box((0.74, -2.25, 0.72), (0.4, 1.2, 0.92), "cat_yellow", bevel=0.025)
    p.box((0.68, -2.25, 1.32), (0.28, 1.2, 0.32), "cat_yellow", bevel=0.03)
    p.beam((0.87, -2.82, 1.3), (0.87, -1.68, 1.3), 0.34, 0.03, "cat_dark", up=(1, 0, 0.45), bevel=0.01)
    face = s.unit((1, 0, 0.45))
    for y, dz, r in ((-2.28, 0.0, 0.12), (-1.8, 0.07, 0.075), (-1.8, -0.08, 0.075)):
        c = np.array([0.885 - dz * 0.4, y, 1.3 + dz])
        s.lathe(p, c, face, [(r * 1.15, 0), (r * 1.15, 0.02), (r, 0.025), (r, 0.018), (0, 0.018)], ["steel_black"] * 3 + ["dial_white"], 18)
        p.box((0, 0, 0), (r * 1.1, 0.012, 0.006), "paint_red", matrix=_facing(c + face * 0.024, face, 35 + 90 * r))
    for y, z, mat in ((-2.62, 1.36, "steel_dark"), (-2.62, 1.24, "paint_red"), (-2.02, 1.36, "lamp_green"), (-2.02, 1.24, "steel_dark")):
        s.lathe(p, (0.885 - (z - 1.3) * 0.4, y, z), face, [(0.035, 0), (0.035, 0.03), (0, 0.035)], mat, 10)
    s.lathe(p, (0.68, -1.78, 1.47), (0, 0, 1), [(0.1, 0), (0.1, 0.03)], "steel_black", 14)
    s.lathe(p, (0.68, -1.78, 1.5), (0, 0, 1), [(0.075, 0), (0.075, 0.12), (0.055, 0.16), (0, 0.17)], "lamp_green", 14)
    p.box((0.74, -2.86, 0.86), (0.28, 0.04, 0.4), "cat_dark", bevel=0.01)
    p.box((0.74, -2.885, 0.86), (0.2, 0.02, 0.32), "vent_black")
    for k in range(5):
        p.box((0.74, -2.89, 0.74 + 0.06 * k), (0.2, 0.03, 0.018), "steel_dark")
    # Cables down the west side.
    for k in range(3):
        s.bent(p, [(-0.55, -1.75 - 0.08 * k, 1.05), (-0.72 - 0.02 * k, -1.9 - 0.06 * k, 1.0), (-0.78 - 0.02 * k, -2.1 - 0.05 * k, 0.6),
                   (-0.72 + 0.05 * k, -2.4, 0.34), (-0.7 + 0.05 * k, -2.8, 0.3)], 0.032, "pipe_steel_dark", 6, 0.12)
    # Fuel tank: grey drum along the skid, warning diamond, red filler ring.
    s.lathe(p, (0.72, -0.35, 0.66), (0, -1, 0), [(0.16, 0), (0.25, 0.05), (0.27, 0.1), (0.27, 1.0), (0.25, 1.05), (0.16, 1.1), (0, 1.1)], "tank_grey", 22)
    c, d = np.array([0.72 + 0.268 * math.cos(0.75), -0.72, 0.66 + 0.268 * math.sin(0.75)]), (math.cos(0.75), 0, math.sin(0.75))
    p.box((0, 0, 0), (0.19, 0.19, 0.012), "paint_red", matrix=_facing(c, d, 45))
    p.box((0, 0, 0.008), (0.07, 0.07, 0.006), "steel_black", matrix=_facing(c, d, 45))
    s.lathe(p, (0.82, -1.2, 0.66), (1, 0, 0), [(0.17, 0), (0.17, 0.1), (0.18, 0.11), (0.18, 0.15), (0.13, 0.18), (0.13, 0.1), (0, 0.1)],
            ["tank_grey", "wire_red", "wire_red", "wire_red", "vent_black", "vent_black"], 20)
    # The fluid connections, half a tile south.
    s.port(p, "W", -0.99, -0.5)
    s.port(p, "E", 0.99, -0.5)
    return [p, fan]


# ---------------------------------------------------------------------------------------------
# The oil boiler.

BOILER_Z = 1.08


def boiler_skin(x, y, z, nx, ny, nz):
    """The drum: brick-laid boiler plates round it, rivet rows at the bands, rust in the seams."""
    rad = np.sqrt((x - 0.02) ** 2 + (z - BOILER_Z) ** 2)
    around = np.arctan2(x - 0.02, z - BOILER_Z) * 0.96
    end = rad < 0.9
    seam, tone = s.plates(around, y, 0.42, 0.2, 0.012)
    e_seam, e_tone = s.plates(np.arctan2(x - 0.02, z - BOILER_Z), rad, 0.45, 0.2, 0.014)
    seam, tone = np.where(end, e_seam, seam), np.where(end, e_tone, tone)
    n = noise(x, y, z, 3.2)
    return {"tone": (0.85 + 0.25 * tone) * (0.8 + 0.4 * n), "lift": -0.006 * seam, "dark": 0.35 * seam,
            "rust": np.clip(0.38 * bump(n, 0.42, 0.8) + 0.3 * seam * n, 0, 0.8)}


def oil_boiler():
    """3 x 3: the riveted drum lying north-south on a dark plinth, copper pipes over it to a grey
    drum at the west, the copper bottle at the south-west, red hand wheels, fuel in at the north
    corners and steam out to the south."""
    p = Part("body")
    for x in (-1, 1):
        p.box((x * 0.98, -0.12, 0.2), (0.78, 2.4, 0.4), "base_steel_dark", bevel=0.05)
        p.box((x * 1.0, 0.15, 0.5), (0.5, 1.2, 0.3), "base_steel_dark", bevel=0.05)
    p.box((0, 0.1, 0.22), (1.3, 1.9, 0.36), "steel_black", bevel=0.04)
    c = (0.02, 0.0, BOILER_Z)
    s.lathe(p, (0.02, -1.13, BOILER_Z), (0, 1, 0), [(0, 0), (0.3, 0.02), (0.55, 0.09), (0.75, 0.2), (0.88, 0.34), (0.94, 0.5), (0.95, 0.6), (0.95, 1.9),
                                              (0.92, 2.05), (0.8, 2.25), (0.6, 2.4), (0.3, 2.5), (0, 2.52)], "drum_steel_dark", 40)
    for y in (-0.52, 0.82):
        s.lathe(p, (0.02, y - 0.09, BOILER_Z), (0, 1, 0), [(0.945, 0), (0.965, 0.01), (0.965, 0.17), (0.945, 0.18)], "drum_steel_dark", 40)
        for k in range(20):
            a = 2 * math.pi * k / 20
            d = (math.sin(a), 0, math.cos(a))
            s.lathe(p, np.array(c) + np.array(d) * 0.96 + (0, y, 0), d, [(0.032, 0), (0.026, 0.025), (0, 0.035)], "steel_black", 7)
    s.lathe(p, (0.0, -1.06, 1.32), (0, -1, 0.35), [(0.28, 0), (0.27, 0.05), (0.2, 0.12), (0.1, 0.15), (0, 0.16)], "drum_steel_dark", 22)
    # Two steam fittings on the crown, copper pipes over to the grey drum.
    for y in (0.08, 0.46):
        s.lathe(p, (0.42, y, 1.86), (0.2, 0, 1), [(0.2, 0), (0.13, 0.08), (0.095, 0.12), (0.095, 0.34), (0.12, 0.36), (0.12, 0.42), (0.075, 0.43), (0.07, 0.36), (0, 0.36)],
                "tube_steel", 16)
        s.bent(p, [(0.42, y, 2.1), (0.15, y, 2.15), (-0.25, y, 2.09), (-0.6, y, 1.88), (-0.88, y, 1.7)], 0.052, "bottle_copper", 9, 0.12)
    s.lathe(p, (-0.98, -0.42, 1.6), (0, 1, 0), [(0, 0), (0.12, 0.03), (0.17, 0.1), (0.17, 0.34), (0.185, 0.35), (0.185, 0.38), (0.17, 0.39), (0.17, 0.58),
                                               (0.185, 0.59), (0.185, 0.62), (0.17, 0.63), (0.17, 0.82), (0.185, 0.83), (0.185, 0.86), (0.17, 0.87),
                                               (0.17, 1.1), (0.12, 1.18), (0, 1.2)], "tube_steel", 18)
    for y in (-0.2, 0.55):
        p.box((-0.98, y, 1.15), (0.1, 0.08, 0.7), "steel_dark", bevel=0.015)
    # The copper bottle and its long riser.
    s.lathe(p, (-1.1, -1.05, 0.12), (0, 0, 1), [(0.22, 0), (0.235, 0.04), (0.235, 0.5), (0.245, 0.51), (0.245, 0.54), (0.235, 0.55), (0.225, 0.66), (0.17, 0.78),
                                              (0.08, 0.85), (0.05, 0.9)], "bottle_copper", 20)
    for a in (-100, -60, 200):
        b = math.radians(a)
        p.beam((-1.1 + 0.25 * math.cos(b), -1.05 + 0.25 * math.sin(b), 0.1), (-1.1 + 0.25 * math.cos(b), -1.05 + 0.25 * math.sin(b), 0.45), 0.05, 0.03, "steel_black")
    s.bent(p, [(-1.1, -1.05, 0.95), (-1.12, -1.0, 1.3), (-1.18, -0.6, 1.55), (-1.2, 0.0, 1.62), (-1.2, 0.3, 1.62)], 0.04, "bottle_copper", 8, 0.14)
    s.bent(p, [(-1.2, 0.1, 1.62), (-1.2, 0.8, 1.62), (-1.05, 0.86, 1.62)], 0.065, "bottle_copper", 9, 0.12)
    s.bent(p, [(-0.88, -1.05, 0.55), (-0.55, -1.15, 0.56), (-0.2, -1.22, 0.68), (0.25, -1.2, 0.85), (0.55, -1.02, 0.95), (0.62, -0.85, 1.1)],
           0.062, "tube_steel", 9, 0.1)
    # Gauge, hand wheels.
    s.lathe(p, (0.55, -0.85, 1.5), (0.18, -1, 0.75), [(0.07, 0), (0.07, 0.14), (0.16, 0.15), (0.16, 0.2), (0.14, 0.21), (0.14, 0.2), (0, 0.2)],
            ["tube_steel", "steel_dark", "tube_steel", "tube_steel", "steel_dark", "dial_white"], 20)
    d = s.unit((0.18, -1, 0.75))
    p.box((0, 0, 0), (0.17, 0.025, 0.008), "paint_red", matrix=_facing(np.array([0.55, -0.85, 1.5]) + d * 0.207, d, 20))
    for a, d in (((-0.42, -1.1, 1.02), (0, -1, 0.35)), ((0.52, -1.22, 0.62), (0, -1, 0.35)), ((1.13, -0.42, 1.12), (0.2, -0.3, 1))):
        d = s.unit(d)
        p.tube(tuple(np.array(a) - d * 0.2), tuple(np.array(a)), 0.03, "steel_dark", segs=7)
        s.valve(p, a, d, 0.15, "paint_red", 3)
    # Pipes at the south-east corner and up the east side.
    for x in (0.8, 1.06):
        s.bent(p, [(x, -1.0, 0.38), (x, -1.0, 0.62), (x - 0.04, -0.8, 0.8), (x - 0.1, -0.45, 0.82), (x - 0.2, -0.2, 0.8)], 0.062, "tube_steel", 9, 0.09)
        s.lathe(p, (x, -1.0, 0.38), (0, 0, 1), [(0.12, 0), (0.12, 0.05), (0.09, 0.07)], "steel_dark", 14)
    s.lathe(p, (1.13, -0.42, 0.62), (0, 0, 1), [(0.09, 0), (0.11, 0.05), (0.11, 0.2), (0.06, 0.26)], "tube_steel", 14)
    s.bent(p, [(1.13, -0.42, 0.75), (1.13, 0.0, 0.78), (1.12, 0.5, 0.82), (1.0, 0.75, 0.9)], 0.07, "tube_steel", 9, 0.12)
    # Black hoses looping over both sides, in pairs.
    for x in (-1, 1):
        for y in (-0.2, -0.08, 0.3, 0.42):
            s.bent(p, [(x * 0.86, y, 1.18), (x * 1.1, y, 1.2), (x * 1.32, y, 1.02), (x * 1.34, y, 0.7), (x * 1.24, y, 0.45), (x * 1.1, y, 0.3)], 0.036,
                   "steel_black", 7, 0.11)
    # Fuel in at the north corners, steam out to the south.
    for x in (-1.0, 1.0):
        s.port(p, "N", x, 1.42, length=0.9)
    s.port(p, "S", 0.0, -1.42, length=0.9)
    return [p]


# ---------------------------------------------------------------------------------------------
# The wind turbine.

def blade_skin(x, y, z, nx, ny, nz):
    n = noise(x, y, z, 4.0)
    seam = s.groove(s.near(z, 0.5, 0.1), 0.012)
    return {"tone": 0.65 + 0.6 * n, "lift": -0.006 * seam, "dark": 0.4 * seam + 0.3 * bump(noise(x * 3, y * 3, z, 3.0), 0.55, 0.75),
            "rust": 0.35 * bump(n, 0.6, 0.8)}


def wind_turbine():
    """A vertical-axis turbine: a socketed mast and three tall upright blades, each on two arms
    spread like a V from the hub. The rotor is its own part, turning about the mast."""
    p = Part("body")
    s.lathe(p, (0, 0, 0), (0, 0, 1), [(0.2, 0), (0.2, 0.05), (0.13, 0.07), (0.125, 0.62), (0.115, 0.68), (0.09, 0.69), (0.085, 1.2), (0.06, 2.7), (0.058, 2.95)],
            "mast_steel", 18)
    s.studs(p, (0, 0, 0.05), (0, 0, 1), 0.165, 6, "steel_dark", 0.02, 0.025)
    for z in (1.35, 2.2):
        s.lathe(p, (0, 0, z), (0, 0, 1), [(0.075, 0), (0.09, 0.01), (0.09, 0.05), (0.075, 0.06)], "steel_dark", 16)
    s.lathe(p, (0, 0, 2.8), (0, 0, 1), [(0.06, 0), (0.082, 0.02), (0.082, 0.3), (0.06, 0.32)], "firebox_rust", 14)
    t = Part("anim_spin_rotor", pivot=(0, 0, 3.55))
    s.lathe(t, (0, 0, 3.1), (0, 0, 1), [(0.09, 0), (0.1, 0.02), (0.1, 0.2), (0.07, 0.24), (0.03, 0.27), (0.02, 0.55), (0, 0.55)], "steel_dark", 14)
    for k in range(3):
        a = math.radians(48 + 120 * k)
        out, side = np.array([math.cos(a), math.sin(a), 0]), np.array([-math.sin(a), math.cos(a), 0])
        rows = []
        for h, size in ((2.58, 0.45), (2.66, 0.92), (2.74, 1.0), (4.36, 1.0), (4.44, 0.92), (4.52, 0.45)):
            ring = []
            for i in range(14):
                b = 2 * math.pi * i / 14
                lead = math.cos(b)
                ring.append(out * (0.82 + 0.042 * size * math.sin(b) * (1.15 + 0.6 * lead)) + side * 0.105 * size * lead + np.array([0, 0, h]))
            rows.append(ring)
        s._rings(t, rows, "blade_grey", True, True)
        for foot, head in ((3.16, 2.98), (3.26, 4.02)):
            c0, c1 = out * 0.07 + (0, 0, foot), out * 0.8 + (0, 0, head)
            t.beam(tuple(c0), tuple(c1), 0.075, 0.035, "mast_steel", bevel=0.012)
            s.lathe(t, c1 - out * 0.05, out, [(0.05, 0), (0.05, 0.03)], "steel_dark", 8)
        t.tube((0, 0, 3.6), tuple(out * 0.22 + (0, 0, 3.6)), 0.012, "steel_dark", segs=5)
    return [p, t]


s.paints({"plate_steel_black": ("2b2c2f", 0.6, 0.5)})
SKINS = {"globe_cream": globe_skin, "globe_trim": dull_skin, "pipe_steel_dark": dull_skin, "tank_steel_dark": dull_skin, "duct_copper": dull_skin,
         "hose_rust": dull_skin, "drum_grey": drum_skin, "firebox_rust": box_skin, "firebox_pale": box_skin, "cat_yellow": cat_skin,
         "cat_dark": dull_skin, "plate_steel_black": plate_skin, "base_steel_dark": plate_skin, "drum_steel_dark": boiler_skin,
         "bottle_copper": dull_skin, "tube_steel": dull_skin, "blade_grey": blade_skin, "mast_steel": blade_skin, "tank_grey": dull_skin}

CLEAN = {"hose_rust", "hose_red", "hose_black", "duct_copper", "pipe_steel_dark", "tube_steel", "paint_red", "wire_red", "bottle_copper",
         "fan_green", "steel_black", "steel_dark", "dial_white", "vent_black", "soot", "globe_trim", "cat_yellow", "mast_steel", "blade_grey",
         "stack_rust", "plate_steel_black", "tank_grey"}

MODELS = {
    "big-burner-generator": (big_burner, 1024),
    "burner-generator": (lambda: burner_generator(False), 512),
    "burner-generator-east": (lambda: burner_generator(True), 512),
    "petroleum-generator": (petroleum_generator, 1024),
    "oil-steam-boiler": (oil_boiler, 512),
    "wind-turbine-2": (wind_turbine, 256),
}

for name, (build, atlas) in MODELS.items():
    if not args.names or name in args.names:
        s.write(build(), os.path.join(HERE, "models", name + ".glb"), atlas, SKINS, CLEAN)
