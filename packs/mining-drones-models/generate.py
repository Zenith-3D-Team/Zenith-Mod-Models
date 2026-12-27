#!/usr/bin/env python3
"""Builds this pack's models with Zenith's plain-Python model tools (no Blender).

    python generate.py --zenith <path to the Zenith repository>

Needs numpy and Pillow. Every shape and texture here is our own: shapes are modelled by hand to
the mod's proportions, surfaces are calculated (shapes.py). No mod picture is read or imported.
Blender coordinates: x east, y north, z up, 1 unit = 1 tile, origin at the footprint centre.

The mod makes its drone prototypes per resource ("iron-oremining-drone1" ... "20") and an unseen
"mining-drone-attack-proxy-new<resource>" unit on each ore being mined. A model pack needs one
file per name, so the files are copies. Only the base game's and Space Age's solid ores are
listed: another mod's resource draws as Zenith's usual box.
"""
import argparse
import math
import os
import shutil

import numpy as np

import shapes as s

parser = argparse.ArgumentParser()
parser.add_argument("--zenith", required=True, help="the Zenith repository (holds tools/models)")
parser.add_argument("--quick", action="store_true", help="one drone, no copies")
args = parser.parse_args()
s.install(args.zenith)

from kit import Part  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "models")
VARIANTS = 20  # shared.variation_count
# resource -> the colour of its drones' suit and helmet
RESOURCES = {
    "iron-ore": "3f6c80",
    "copper-ore": "8c4227",
    "coal": "2b2b2d",
    "stone": "8d7547",
    "uranium-ore": "5b8a1f",
    "tungsten-ore": "5a4a6e",
    "calcite": "b3aa9c",
    "scrap": "7a5230",
}
s.paints({
    "depot_yellow": ("b98a2e", 0.55, 0.2), "depot_inside_yellow": ("8a6420", 0.65, 0.2), "deck_steel_black": ("2c2d2f", 0.6, 0.5),
    "rim_steel_black": ("3a3b3d", 0.6, 0.55), "tunnel_rubber": ("323234", 0.7, 0.2), "floor_soot": ("0f0e0d", 0.85, 0.1),
    "rivet_black": ("1b1b1d", 0.5, 0.5), "spoil_stone": ("4d3f31", 0.95, 0.0),
    "suit_grey": ("6c6a69", 0.75, 0.0), "collar_grey": ("7d7b78", 0.7, 0.05), "boot_black": ("211f1e", 0.6, 0.0),
    "glove_grey": ("a5a5a4", 0.6, 0.1), "skin": ("b07f5c", 0.6, 0.0), "pack_canvas": ("6f5a45", 0.85, 0.0),
    "handle_wood": ("8a5836", 0.7, 0.0), "can_red": ("93331f", 0.5, 0.2), "tool_steel": ("c2bfb6", 0.35, 0.85),
    "lamp": ("f4efdc", 0.2, 0.0, "fff0c8", 1.6),
})


def noise(x, y, z, scale):
    return s.bake_pbr.fbm3(np.stack([x, z, y], axis=1).astype(np.float32) * scale)


def bump(v, lo, hi):
    t = np.clip((v - lo) / (hi - lo), 0, 1)
    return t * t * (3 - 2 * t)


# ---------------------------------------------------------------------------------------------
# The depot.

CY = -1.53      # the tank's middle
TANK_R = 2.0
TANK_H = 2.72


def brass_skin(x, y, z, nx, ny, nz):
    """Beaten brass plates, each a little different, riveted at the corners, scratched and grimy."""
    a = np.arctan2(y - CY, x)
    rad = np.hypot(x, y - CY)
    wall = (rad < 2.2) & (np.abs(nz) < 0.6) & (y < 0.62) & (z > 0.1)
    u = np.where(wall, a * TANK_R, x + 0.6 * y)
    seam, tone = s.plates(u, z + 0.12, 0.95, 0.66, 0.018, 0.37)
    corner = s.dots(np.abs(s.near(u + np.floor((z + 0.12) / 0.66) * 0.95 * 0.37, 0.95, 0.475)) - 0.38,
                    np.abs(s.near(z + 0.12, 0.66, 0.33)) - 0.24, 0.035) * wall
    n, fine = noise(x, y, z, 2.4), noise(x, y, z, 9.0)
    scratch = bump(noise(x * 9 + z * 6, y * 9, z * 1.2, 2.0), 0.68, 0.78)
    return {"tone": (0.62 + 0.55 * n) * np.where(wall, 0.88 + 0.22 * tone, 1.0) * (0.85 + 0.3 * fine),
            "lift": wall * (0.012 * tone - 0.008 * seam) + 0.02 * corner, "ao": 1 - 0.3 * seam * wall,
            "dark": 0.25 * seam * wall + 0.45 * bump(1 - n, 0.45, 0.75) + 0.7 * corner, "bare": 0.18 * scratch,
            "rust": 0.35 * bump(fine, 0.55, 0.75)}


def inside_skin(x, y, z, nx, ny, nz):
    """The tank's inside: the same plates, blacker towards the floor."""
    got = brass_skin(x, y, z, nx, ny, nz)
    got["tone"] = got["tone"] * (0.35 + 0.6 * bump(z, 0.2, 2.6))
    return got


def deck_skin(x, y, z, nx, ny, nz):
    """The housing's black plate: dents, dust, faint seams."""
    n, fine = noise(x, y, z, 2.0), noise(x, y, z, 8.0)
    seam = s.groove(s.near(y, 0.9, 0.35), 0.014) * (np.abs(nz) < 0.85)
    return {"tone": 0.6 + 0.55 * n + 0.35 * fine, "lift": -0.012 * seam, "dark": 0.5 * seam, "bare": 0.12 * bump(fine, 0.62, 0.75)}


def rough_skin(x, y, z, nx, ny, nz):
    n = noise(x, y, z, 7.0)
    return {"tone": 0.6 + 0.8 * n, "lift": 0.02 * n}


def bar(p, a, b, w, thick, up, rivets=0):
    """A flat brass strip with a row of rivets."""
    p.beam(tuple(a), tuple(b), w, thick, "depot_yellow", up=up, bevel=0.012)
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = s.unit(b - a)
    n = s.unit(np.asarray(up, float) - d * np.dot(up, d))
    for k in range(rivets):
        s.lathe(p, a + (b - a) * (k + 0.5) / rivets + n * thick / 2, n, [(0.032, 0), (0.024, 0.02), (0, 0.028)], "rivet_black", 6)


def depot():
    """5 x 8: the open brass tank at the south end; north of it a black housing whose sides slope out
    to its feet, framed in riveted brass, with a ribbed tunnel for the drones and a pipe into the tank."""
    p = Part("body")
    # Foot flange with its bolts.
    p.ring_band((0, CY), 1.9, 2.4, 0.0, 0.12, 0, 360, "depot_yellow", segs=48, bevel=0.02)
    for k in range(32):
        a = 2 * math.pi * k / 32
        s.lathe(p, (2.27 * math.cos(a), CY + 2.27 * math.sin(a), 0.12), (0, 0, 1), [(0.045, 0), (0.035, 0.03), (0, 0.04)], "rivet_black", 7)
    # The tank: outer wall, inner wall, floor.
    def ring(r, z):
        return [np.array([r * math.cos(a), CY + r * math.sin(a), z]) for a in (2 * math.pi * i / 48 for i in range(48))]
    s._rings(p, [ring(2.14, 0.1), ring(2.06, 0.17), ring(TANK_R, 0.28)], "depot_yellow", False, False)
    s._rings(p, [ring(TANK_R, 0.05), ring(TANK_R, 1.0), ring(TANK_R, 1.9), ring(TANK_R, TANK_H)], "depot_yellow", False, False)
    s._rings(p, [ring(1.86, TANK_H), ring(1.86, 1.6), ring(1.86, 0.5), ring(1.86, 0.16)], "depot_inside_yellow", False, False)
    s._rings(p, [ring(1.88, 0.16), ring(1.55, 0.16), ring(1.52, 0.1), ring(0.7, 0.1)], "floor_soot", False, True)
    for k in range(24):
        a = 2 * math.pi * k / 24
        s.lathe(p, (1.68 * math.cos(a), CY + 1.68 * math.sin(a), 0.16), (0, 0, 1), [(0.04, 0), (0.03, 0.02), (0, 0.03)], "depot_yellow", 6)
    # The heavy black rim.
    s._rings(p, [ring(2.0, TANK_H - 0.04), ring(2.09, TANK_H - 0.02), ring(2.11, TANK_H + 0.03), ring(2.11, TANK_H + 0.2), ring(2.07, TANK_H + 0.24),
                 ring(1.87, TANK_H + 0.24), ring(1.83, TANK_H + 0.2), ring(1.83, TANK_H + 0.02), ring(1.86, TANK_H - 0.03)], "rim_steel_black", False, False)
    # Patches welded on the outside: real plates, no two alike.
    for a0, a1, z0, z1, t in ((-172, -157, 1.0, 2.35, 0.05), (-152, -139, 0.75, 1.95, 0.035), (-133, -124, 1.25, 2.1, 0.03), (-122, -97, 0.4, 1.05, 0.045),
                              (-116, -106, 1.25, 1.75, 0.03), (-94, -76, 1.1, 2.25, 0.03), (-70, -54, 0.55, 1.3, 0.04), (-49, -33, 1.0, 2.3, 0.05),
                              (-27, -14, 0.5, 1.6, 0.035), (-8, 6, 1.1, 2.2, 0.045), (172, 186, 0.4, 1.5, 0.04)):
        p.ring_band((0, CY), TANK_R - 0.02, TANK_R + t, z0, z1, a0, a1, "depot_yellow", segs=5, bevel=0.01)
        for a, z in ((a0 + 2, z0 + 0.1), (a1 - 2, z0 + 0.1), (a0 + 2, z1 - 0.1), (a1 - 2, z1 - 0.1)):
            b = math.radians(a)
            d = np.array([math.cos(b), math.sin(b), 0])
            s.lathe(p, np.array([0, CY, z]) + d * (TANK_R + t), d, [(0.03, 0), (0.02, 0.018), (0, 0.022)], "rivet_black", 6)
    # The housing: deck, sloping flanks and front.
    def plan(half, north, z):  # its south edge follows the tank's round wall
        return [(x, CY + math.sqrt(1.95 ** 2 - x * x), z) for x in np.linspace(-half, half, 13)] + [(half, north, z), (-half, north, z)]
    s._rings(p, [plan(1.86 - 0.84 * k, 3.3 - 0.94 * k, 1.72 * k) for k in np.linspace(0, 1, 7)], "deck_steel_black", False, True)
    # Brass frame: round the deck, down the four corners, feet.
    bar(p, (-1.0, 2.34, 1.74), (1.0, 2.34, 1.74), 0.17, 0.06, (0, 0, 1), 9)
    bar(p, (-1.0, 0.62, 1.74), (1.0, 0.62, 1.74), 0.17, 0.06, (0, 0, 1), 9)
    bar(p, (0, 2.45, 1.61), (0.001, 2.45, 1.4), 2.1, 0.05, (0, 1, 0.5))
    for x in (-1, 1):
        bar(p, (x * 0.96, 0.3, 1.74), (x * 0.96, 2.42, 1.74), 0.17, 0.06, (0, 0, 1), 9)
        bar(p, (x * 1.05, 0.55, 1.61), (x * 1.05, 2.42, 1.61), 0.2, 0.05, (x, 0, 0.45))
        for y0, y1 in ((2.4, 3.42),):
            p.beam((x * 1.03, y0, 1.72), (x * 1.94, y1, 0.02), 0.24, 0.16, "depot_yellow", up=(x, 1.0, 0.9), bevel=0.02)
        p.box((x * 2.08, 3.46, 0.05), (0.62, 0.42, 0.1), "depot_yellow", bevel=0.015)
        s.lathe(p, (x * 2.16, 3.48, 0.1), (0, 0, 1), [(0.075, 0), (0.06, 0.05), (0, 0.07)], "rivet_black", 10)
        # Ladder rungs up one flank, vents on the other.
        for k in range(10):
            t = 0.1 + 0.082 * k
            c = np.array([x * (1.86 - 0.84 * t), 1.55, 1.72 * t])
            n = s.unit((x * 1.72, 0, 0.84))
            if x > 0:
                s.bent(p, [c + (0, -0.16, 0), c + n * 0.07 + (0, -0.16, 0), c + n * 0.07 + (0, 0.16, 0), c + (0, 0.16, 0)], 0.018, "rivet_black", 5, 0.09)
            elif k % 2:
                p.beam(tuple(c + n * 0.01 + (0, -0.2, 0)), tuple(c + n * 0.01 + (0, 0.2, 0)), 0.05, 0.05, "rivet_black", up=tuple(n))
    # The tunnel: an arched tube with ribs, its mouth looking north.
    def arch(r, y, foot_z=0.0):
        pts = [(r, y, foot_z)] + [(r * math.cos(a), y, 0.55 + r * math.sin(a)) for a in np.linspace(0, math.pi, 17)] + [(-r, y, foot_z)]
        return [np.array(q) for q in pts]
    rows, y = [], 2.3
    for k in range(6):
        for dy, r in ((0.0, 0.7), (0.035, 0.8), (0.17, 0.8), (0.205, 0.7)):
            rows.append(arch(r, y + dy))
        y += 0.225
    s._rings(p, rows, "tunnel_rubber", False, False)
    end = rows[-1][0][1]
    s._rings(p, [arch(0.7, end), arch(0.76, end + 0.03), arch(0.74, end + 0.07), arch(0.52, end + 0.07), arch(0.48, end + 0.02), arch(0.48, end - 0.95)],
             ["tunnel_rubber"] * 4 + ["floor_soot"], False, True)
    # The brass pipe from the deck over the rim into the tank.
    s.bent(p, [(-0.1, 1.5, 1.72), (-0.1, 1.5, 2.3), (-0.1, 1.42, 2.75), (-0.1, 1.1, 3.05), (-0.1, 0.7, 3.24), (-0.1, 0.35, 3.26), (-0.1, 0.0, 3.2)], 0.15,
           "depot_yellow", 14, 0.12, (0.42,), "depot_yellow")
    s.lathe(p, (-0.1, 1.5, 1.72), (0, 0, 1), [(0.24, 0), (0.24, 0.04), (0.18, 0.08), (0.15, 0.1)], "depot_yellow", 18)
    s.lathe(p, (-0.1, 0.06, 3.21), (0, -1, -0.18), [(0.19, 0), (0.19, 0.14), (0.14, 0.14), (0.13, 0.04), (0, 0.04)], ["depot_yellow"] * 3 + ["floor_soot"], 18)
    # Fluid connections on the east and west sides, half a tile north.
    for x, side in ((-2.46, "W"), (2.46, "E")):
        s.port(p, side, x, 0.5, length=0.9)
    # Spoil, a pick and a shovel beside the housing.
    for x, y, r in ((1.98, 2.6, 0.26), (2.12, 1.55, 0.32), (2.2, 1.95, 0.2), (-2.05, 2.75, 0.26), (-2.1, 2.45, 0.17), (-2.0, 1.4, 0.14)):
        p.sphere((x, y, r * 0.55), r, "spoil_stone", segs=9, rings=6, scale=(1, 0.85, 0.8))
        p.sphere((x + 0.1, y - 0.16, r * 0.3), r * 0.55, "spoil_stone", segs=7, rings=4, scale=(1, 1.1, 0.8))
    p.tube((1.98, 1.3, 0.05), (1.62, 1.2, 0.72), 0.022, "handle_wood", segs=6)
    s.bent(p, [(1.6, 1.02, 0.66), (1.62, 1.2, 0.74), (1.6, 1.38, 0.66)], 0.022, "tool_steel", 5, 0.07)
    p.tube((2.2, 2.2, 0.2), (1.8, 2.1, 0.85), 0.02, "handle_wood", segs=6)
    p.box((2.24, 2.21, 0.13), (0.05, 0.14, 0.2), "tool_steel", bevel=0.015)
    return [p]


# ---------------------------------------------------------------------------------------------
# The drones: the engineer, nine tenths of the player's size.

def cloth_skin(x, y, z, nx, ny, nz):
    """Folds and stains."""
    n = noise(x, y, z * 2.2, 9.0)
    return {"tone": 0.65 + 0.7 * n, "lift": 0.012 * n}


def drone():
    """A miner in mid-stride facing north: helmet with its lamp, coloured jacket, grey collar and
    trousers, knee pads, black boots, a canvas pack with a tank and a red can, a pick in hand."""
    p = Part("body")
    limb = lambda pts, radii, mat, segs=7: s.sweep(p, pts, radii, mat, segs)  # noqa: E731
    # Legs: left forward, right back.
    for x, foot, knee, lift in ((-0.1, 0.17, 0.13, 0.0), (0.1, -0.16, 0.03, 0.02)):
        hip = np.array([x, -0.02, 0.75])
        k, a = np.array([x * 1.15, knee, 0.42 + lift]), np.array([x * 1.2, foot, 0.12 + lift])
        limb([hip, hip * 0.5 + k * 0.5, k], [0.105, 0.1, 0.08], "suit_grey")
        limb([k, k * 0.5 + a * 0.5, a], [0.08, 0.088, 0.062], "suit_grey")
        s.lathe(p, k + (0, 0.045, 0.0), (0, 1, 0.15), [(0.068, 0), (0.06, 0.03), (0, 0.05)], "suit_tint", 8)
        limb([a + (0, 0, 0.13), a + (0, 0, -0.02), a + (0, 0.01, -0.09)], [0.082, 0.072, 0.07], "boot_black")
        p.box((a[0], a[1] + 0.045, 0.05 + lift), (0.12, 0.26, 0.1), "boot_black", bevel=0.03)
    # Hips, belt, jacket, collar.
    limb([(0, -0.02, 0.68), (0, -0.02, 0.76), (0, -0.01, 0.84)], [0.135, 0.17, 0.155], "suit_grey", 10)
    limb([(0, -0.01, 0.82), (0, -0.01, 0.86)], [0.172, 0.168], "boot_black", 10)
    limb([(0, -0.01, 0.85), (0, 0.0, 0.97), (0, 0.01, 1.1), (0, 0.01, 1.2)], [0.158, 0.18, 0.198, 0.15], "suit_tint", 10)
    limb([(0, 0.015, 1.02), (0, 0.02, 1.1), (0, 0.02, 1.2), (0, 0.02, 1.27)], [0.196, 0.207, 0.165, 0.1], "collar_grey", 10)
    # Head: face, helmet, brim, lamp.
    p.sphere((0, 0.03, 1.36), 0.105, "skin", segs=8, rings=5)
    p.box((0, 0.125, 1.375), (0.13, 0.03, 0.035), "boot_black", bevel=0.01)
    s.lathe(p, (0, 0.02, 1.375), (0, -0.12, 1), [(0.13, 0), (0.132, 0.04), (0.118, 0.1), (0.075, 0.15), (0, 0.17)], "suit_tint", 10)
    for x in (-0.05, 0, 0.05):  # the helmet's ribs
        limb([(x, 0.135, 1.42), (x, 0.1, 1.5), (x, 0.01, 1.552 - abs(x) * 0.25), (x, -0.08, 1.5), (x, -0.12, 1.42)], [0.012] * 5, "suit_tint", 4)
    s.lathe(p, (0, 0.03, 1.365), (0, -0.12, 1), [(0.12, 0), (0.15, 0.005), (0.15, 0.02), (0.13, 0.03)], "suit_tint", 10)
    s.lathe(p, (0, 0.145, 1.45), (0, 1, 0.1), [(0.036, 0), (0.036, 0.03), (0, 0.032)], ["tool_steel", "lamp"], 8)
    # Arms: right hand holds the pick up, left swings back.
    for x, elbow, hand in ((1, (0.31, 0.06, 0.97), (0.26, 0.27, 1.0)), (-1, (-0.31, -0.08, 0.95), (-0.31, 0.1, 0.78))):
        sh, e, h = np.array([x * 0.2, 0.0, 1.16]), np.array(elbow), np.array(hand)
        p.sphere(tuple(sh), 0.088, "suit_tint", segs=7, rings=4)
        limb([sh, e], [0.078, 0.062], "suit_tint")
        limb([e, e * 0.3 + h * 0.7], [0.066, 0.055], "suit_tint")
        c = e * 0.45 + h * 0.55
        limb([c, e * 0.32 + h * 0.68], [0.068, 0.066], "collar_grey")
        limb([e * 0.3 + h * 0.7, h], [0.058, 0.05], "glove_grey")
        p.sphere(tuple(h), 0.06, "glove_grey", segs=6, rings=4)
    # The pick.
    a, b = np.array([0.27, 0.36, 0.86]), np.array([0.25, 0.02, 1.42])
    limb([a, b], [0.02, 0.024], "handle_wood", 6)
    d = s.unit(b - a)
    side = s.unit(np.cross(d, (1, 0, 0)))
    limb([b - side * 0.2 - d * 0.05, b - side * 0.09, b, b + side * 0.09, b + side * 0.2 - d * 0.05], [0.004, 0.022, 0.03, 0.022, 0.004], "tool_steel", 6)
    # The pack: canvas bag, straps, tank, rolled tool, red can, hose.
    p.box((0, -0.255, 1.02), (0.3, 0.2, 0.36), "pack_canvas", bevel=0.05)
    p.box((0, -0.36, 0.95), (0.2, 0.07, 0.18), "pack_canvas", bevel=0.025)
    for z in (0.93, 1.1):
        p.box((0, -0.26, z), (0.315, 0.215, 0.022), "boot_black", bevel=0.006)
    s.lathe(p, (-0.05, -0.27, 1.16), (0, 0, 1), [(0.07, 0), (0.07, 0.1), (0.045, 0.15), (0, 0.16)], "tool_steel", 10)
    limb([(0.13, -0.33, 0.84), (0.11, -0.32, 1.28)], [0.022, 0.026], "handle_wood", 6)
    s.lathe(p, (0.11, -0.32, 1.28), (0, 0, 1), [(0.036, 0), (0.036, 0.07), (0, 0.08)], "tool_steel", 7)
    p.box((-0.2, -0.27, 1.02), (0.1, 0.11, 0.2), "can_red", bevel=0.02)
    s.bent(p, [(-0.05, -0.27, 1.3), (0.05, -0.22, 1.36), (0.16, -0.24, 1.26), (0.19, -0.27, 1.05), (0.17, -0.27, 0.84)], 0.018, "can_red", 5, 0.09)
    return [p]


def unseen():
    """A speck under the soil: the mod's attack proxies are drawn empty in the game."""
    p = Part("body")
    p.box((0, 0, 0.001), (0.002, 0.002, 0.002), "floor_soot")
    return [p]


SKINS = {"depot_yellow": brass_skin, "depot_inside_yellow": inside_skin, "deck_steel_black": deck_skin, "rim_steel_black": rough_skin,
         "tunnel_rubber": rough_skin, "spoil_stone": rough_skin, "suit_grey": cloth_skin, "suit_tint": cloth_skin, "collar_grey": cloth_skin,
         "pack_canvas": cloth_skin}
CLEAN = {"rivet_black", "deck_steel_black", "tunnel_rubber", "suit_grey", "suit_tint", "collar_grey", "boot_black", "glove_grey", "skin",
         "pack_canvas", "handle_wood", "can_red", "depot_inside_yellow", "floor_soot", "lamp"}


def write_drone(name, colour):
    """Every drone is baked under one name, so all share their normal and roughness pictures."""
    s.paints({"suit_tint": (colour, 0.7, 0.0)})
    path = os.path.join(OUT, name + ".glb")
    work = os.path.join(OUT, "drone.glb")
    s.write(drone(), work, 128, SKINS, CLEAN)
    os.replace(work, path)
    return path


s.write(depot(), os.path.join(OUT, "mining-depot.glb"), 1024, SKINS, CLEAN)
write_drone("mining-drone", "a3761c")
if not args.quick:
    speck = None
    for resource, colour in RESOURCES.items():
        first = write_drone(resource + "mining-drone1", colour)
        for k in range(2, VARIANTS + 1):
            shutil.copyfile(first, os.path.join(OUT, "%smining-drone%d.glb" % (resource, k)))
        proxy = os.path.join(OUT, "mining-drone-attack-proxy-new" + resource + ".glb")
        if speck is None:
            speck = s.write(unseen(), proxy, 32, {}, CLEAN)
        else:
            shutil.copyfile(speck, proxy)
print("%d files" % len(os.listdir(OUT)))
