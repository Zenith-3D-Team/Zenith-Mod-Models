#!/usr/bin/env python3
"""Builds this pack's models with Zenith's plain-Python model tools (no Blender).

    python generate.py --zenith <path to the Zenith repository>

Needs numpy and Pillow. Every shape and every pixel here is our own: the shapes are modelled by hand and
the textures painted by formulas (skin.py). No mod picture is read or imported.
"""
import argparse
import math
import os
import random
import sys

import numpy as np

parser = argparse.ArgumentParser()
parser.add_argument("--zenith", required=True, help="the Zenith repository (holds tools/models)")
args = parser.parse_args()
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(args.zenith, "tools", "models")]

import noblender  # noqa: E402

noblender.install()
import bmesh  # noqa: E402
import kit  # noqa: E402
import skin  # noqa: E402
from kit import Part  # noqa: E402
from skin import step  # noqa: E402

# What the solids are made of: names the painter below asks for (skin.Surface.mat).
for _name in ("drum", "dome", "shaft", "neck", "soot", "ring", "crown", "strut", "pipe", "valve", "frame", "hole",
              "glass", "machine", "wire", "bolt"):
    kit.MATERIALS[_name] = ("808080", 0.6, 0.4, None, 0)
kit.MATERIALS["fire_bed"] = ("ff8a2a", 0.8, 0.0, "ff6a10", 2.0)
SEGS = 32


def turned(p, profile, mat, segs=SEGS, inside=False):
    """A shape turned on a lathe: (radius, height) up its outside. `inside`: a closed ring profile."""
    bm = bmesh.new()
    rows = [[bm.verts.new((r * math.cos(2 * math.pi * k / segs), r * math.sin(2 * math.pi * k / segs), z)) for k in range(segs)]
            for r, z in profile]
    pairs = list(zip(rows, rows[1:])) + ([(rows[-1], rows[0])] if inside else [])
    for a, b in pairs:
        for k in range(segs):
            j = (k + 1) % segs
            bm.faces.new([a[k], a[j], b[j], b[k]])
    if not inside:
        bm.faces.new(list(reversed(rows[0])))
        bm.faces.new(rows[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    p.merge(bm, mat)
    bm.free()


def at(r, degrees, z):
    a = math.radians(degrees)
    return r * math.cos(a), r * math.sin(a), z


def walkway(p, z, shaft):
    """The brass hoop on its four struts, and the collar they stand on."""
    turned(p, [(0.462, z), (0.56, z - 0.006), (0.572, z + 0.004), (0.572, z + 0.034), (0.56, z + 0.044), (0.462, z + 0.05),
               (0.45, z + 0.04), (0.45, z + 0.01)], "ring", 40, inside=True)
    turned(p, [(shaft - 0.01, z - 0.19), (shaft + 0.045, z - 0.19), (shaft + 0.05, z - 0.17), (shaft + 0.03, z - 0.14), (shaft - 0.01, z - 0.13)],
           "neck", inside=True)
    for k in range(4):
        p.tube(at(shaft + 0.01, 45 + 90 * k, z - 0.15), at(0.475, 45 + 90 * k, z + 0.015), 0.02, "strut", segs=12)
        p.box(at(0.505, 45 + 90 * k, z + 0.05), (0.05, 0.035, 0.012), "bolt", rz=45 + 90 * k)


def tower():
    """What all three share, from the neck up: the shaft, two walkways, the burner's cage and crown."""
    p = Part("body")
    turned(p, [(0.25, 1.22), (0.235, 1.26), (0.225, 1.36), (0.24, 1.50), (0.27, 1.60)], "neck")
    turned(p, [(0.285, 1.58), (0.285, 2.195), (0.279, 2.205), (0.279, 2.225), (0.285, 2.235), (0.283, 3.60)], "shaft")
    for k in range(4):  # the shaft's lapped seams
        p.box(at(0.285, 20 + 90 * k, 2.92), (0.014, 0.045, 1.33), "shaft", rz=20 + 90 * k, bevel=0.004)
        p.box(at(0.285, 62 + 90 * k, 1.90), (0.014, 0.045, 0.58), "shaft", rz=62 + 90 * k, bevel=0.004)
    walkway(p, 1.83, 0.285)
    walkway(p, 3.76, 0.285)
    # The burner: a black throat, wider at the cage, its lip standing in the crown.
    turned(p, [(0.27, 3.58), (0.29, 3.66), (0.30, 3.98), (0.265, 4.10), (0.25, 4.45), (0.235, 4.62), (0.205, 4.70), (0.205, 4.93), (0.19, 4.955),
               (0.165, 4.955), (0.15, 4.93), (0.14, 4.66)], "soot")
    # The cage: a scalloped hoop, eight cranked bars, the band with its teeth.
    n = 40
    hoop = bmesh.new()
    rows = []
    for k in range(n):
        a = 2 * math.pi * k / n
        dip = 0.045 * abs(math.cos(4 * a + math.pi / 2)) ** 1.5
        rows.append([hoop.verts.new((r * math.cos(a), r * math.sin(a), z + dip)) for r, z in
                     ((0.285, 4.02), (0.325, 4.015), (0.33, 4.06), (0.30, 4.075))])
    for a, b in zip(rows, rows[1:] + rows[:1]):
        for i in range(4):
            hoop.faces.new([a[i], a[(i + 1) % 4], b[(i + 1) % 4], b[i]])
    bmesh.ops.recalc_face_normals(hoop, faces=hoop.faces)
    p.merge(hoop, "crown")
    for k in range(8):
        a = 22.5 + 45 * k + 22.5
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        points = [at(0.305, a, 4.05), at(0.372, a, 4.24), at(0.372, a, 4.38), at(0.325, a, 4.60)]
        for q, r in zip(points, points[1:]):
            p.beam(q, r, 0.055, 0.032, "crown", up=(c, s, 0), bevel=0.007)
        p.cyl(at(0.39, a, 4.31), 0.018, 0.02, "bolt", segs=6)
    turned(p, [(0.31, 4.58), (0.35, 4.57), (0.372, 4.61), (0.372, 4.69), (0.345, 4.70), (0.31, 4.69)], "crown", 40, inside=True)
    for k in range(16):
        a = 360 * k / 16 + 5
        q, r = at(0.352, a, 4.66), at(0.362 + 0.012 * (k % 3 == 0), a, 4.86 - 0.02 * (k % 4 == 1))
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        p.beam(q, r, 0.058, 0.032, "crown", up=(c, s, 0), bevel=0.01)
    # The pilot pipe behind, open at the top.
    p.tube((0.235, 0.21, 4.30), (0.235, 0.21, 4.95), 0.045, "ring", segs=14)
    for z in (4.62, 4.93):
        p.tube((0.235, 0.21, z - 0.03), (0.235, 0.21, z + 0.03), 0.058, "ring", segs=14)
    p.tube((0.235, 0.21, 4.958), (0.235, 0.21, 4.964), 0.034, "soot", segs=12)
    p.tube((0.13, 0.12, 4.22), (0.235, 0.21, 4.32), 0.045, "ring", segs=12)
    mouth = Part("anim_glow_mouth")
    turned(mouth, [(0.139, 4.72), (0.139, 4.735)], "fire_bed", 20)
    # (The throat is solid up to 4.66; its mouth is the ring above, so the fire shows inside.)
    return p, mouth


def drum(p):
    turned(p, [(0.455, 0.0), (0.47, 0.02), (0.47, 0.055), (0.462, 0.07), (0.468, 0.09), (0.468, 0.87), (0.478, 0.885), (0.478, 0.925), (0.465, 0.94)],
           "drum")
    turned(p, [(0.462, 0.93), (0.452, 0.975), (0.42, 1.03), (0.36, 1.10), (0.29, 1.17), (0.245, 1.235), (0.23, 1.25)], "dome")
    for k in range(20):
        p.box(at(0.476, 9 + 18 * k, 0.905), (0.016, 0.022, 0.022), "bolt", rz=9 + 18 * k)
    for k in range(4):  # welded seams down the drum
        p.box(at(0.468, 48 + 90 * k, 0.48), (0.012, 0.03, 0.78), "drum", rz=48 + 90 * k, bevel=0.003)


def flare_stack():
    p, mouth = tower()
    drum(p)
    # The gas main: up from the dome, bending in to the shaft, to the copper valve.
    p.pipe([(-0.005, -0.375, 1.05), (-0.005, -0.375, 1.62), (0.035, -0.345, 1.82), (0.035, -0.345, 3.86), (0.035, -0.465, 3.95), (0.035, -0.465, 4.02)], 0.048, "pipe", segs=14)
    p.tube((-0.005, -0.375, 1.03), (-0.005, -0.375, 1.09), 0.075, "pipe", segs=14)
    for z in (2.30, 3.05):
        p.tube((0.035, -0.345, z), (0.035, -0.345, z + 0.05), 0.058, "strut", segs=14)
        p.box((0.0, -0.30, z + 0.025), (0.30, 0.05, 0.035), "strut")
    valve = Part("valve")
    turned(valve, [(0.06, 3.93), (0.075, 3.935), (0.094, 3.985), (0.098, 4.00), (0.098, 4.19), (0.094, 4.205), (0.068, 4.26), (0.066, 4.27),
                   (0.066, 4.305), (0.06, 4.31)], "valve", 24)
    p.add_part(valve, kit.T(0.035, -0.465, 0.03))
    p.tube((0.035, -0.465, 4.335), (0.035, -0.465, 4.346), 0.045, "soot", segs=14)
    # The pilot line beside it, and its stub down into the dome.
    p.pipe([(-0.17, -0.27, 1.72), (-0.13, -0.335, 1.80), (-0.13, -0.335, 4.06), (-0.10, -0.40, 4.12), (0.0, -0.46, 4.12)], 0.028, "pipe", segs=14)
    p.pipe([(-0.31, -0.20, 1.02), (-0.31, -0.20, 1.52), (-0.24, -0.17, 1.62)], 0.026, "pipe", segs=14)
    p.tube((-0.31, -0.20, 1.02), (-0.31, -0.20, 1.09), 0.045, "pipe", segs=12)
    # The fluid coupling at the foot of the south face, flush with the drum.
    p.cyl((0, -0.462, 0.36), 0.15, 0.04, "drum", segs=24, axis="Y", bevel=0.008)
    p.cyl((0, -0.484, 0.36), 0.085, 0.006, "hole", segs=18, axis="Y")
    p.bolts_ring((0, -0.485, 0.36), 0.118, 8, "bolt", 0.013, "Y", 0.014)
    return [p, mouth]


def incinerator_body(electric):
    p, mouth = tower()
    drum(p)
    # The fire door, bent to the drum: a heavy frame round a black hole.
    south, half = -90, 31
    p.ring_band((0, 0), 0.45, 0.505, 0.69, 0.75, south - half, south + half, "frame", segs=8)
    p.ring_band((0, 0), 0.45, 0.515, 0.36, 0.425, south - half, south + half, "frame", segs=8)
    for s in (-1, 1):
        a = south + s * (half - 3)
        p.ring_band((0, 0), 0.45, 0.507, 0.40, 0.72, a - 3.6, a + 3.6, "frame", segs=2)
        for z in (0.39, 0.72):
            p.box(at(0.512, a, z), (0.016, 0.026, 0.026), "bolt", rz=a)
    p.ring_band((0, 0), 0.45, 0.474, 0.42, 0.70, south - half + 5, south + half - 5, "hole", segs=8)
    for k in range(-3, 4):  # the grate
        p.box(at(0.480, south + 7 * k, 0.50), (0.02, 0.012, 0.15), "strut", rz=south + 7 * k)
    glow = Part("anim_glow_door")
    glow.ring_band((0, 0), 0.46, 0.4775, 0.43, 0.56, south - half + 7, south + half - 7, "fire_bed", segs=8)
    if electric:
        # A junk-built motor clamped to the dome: its casing, coil, brackets and cables.
        whole, motor = p, Part("motor")
        p = motor
        p.box((-0.33, -0.17, 1.14), (0.20, 0.17, 0.19), "machine", bevel=0.02, rz=28)
        p.box((-0.40, -0.23, 1.20), (0.10, 0.09, 0.22), "machine", bevel=0.015, rz=28)
        p.tube((-0.34, -0.10, 1.27), (-0.22, -0.23, 1.29), 0.05, "machine", segs=14)
        for k in range(5):
            t = 0.12 + 0.19 * k
            q = (-0.34 + 0.12 * t, -0.10 - 0.13 * t, 1.27 + 0.02 * t)
            p.tube(q, (q[0] + 0.011, q[1] - 0.012, q[2] + 0.002), 0.064, "valve", segs=14)
        p.pipe([(-0.44, -0.26, 1.28), (-0.47, -0.27, 1.10), (-0.46, -0.27, 0.86), (-0.42, -0.25, 0.78)], 0.021, "machine", segs=12)
        p.pipe([(-0.40, -0.30, 1.24), (-0.42, -0.33, 1.02), (-0.38, -0.34, 0.88)], 0.018, "machine", segs=12)
        p.pipe([(-0.27, -0.26, 1.22), (-0.24, -0.33, 1.13), (-0.12, -0.38, 1.09), (-0.04, -0.34, 1.13)], 0.024, "neck", segs=12)
        p.box((-0.29, -0.28, 1.13), (0.06, 0.04, 0.10), "bolt", rz=28, bevel=0.006)
        p.box((-0.40, -0.29, 1.13), (0.035, 0.02, 0.05), "hole", rz=28)
        for q in ((-0.25, -0.16, 1.24), (-0.38, -0.12, 1.24), (-0.36, -0.28, 1.05)):
            p.sphere(q, 0.024, "bolt", segs=8, rings=5)
        p = whole
        p.add_part(motor, kit.T(-0.27, -0.16, 1.10) @ kit.S(1.25, 1.25, 1.25) @ kit.T(0.27, 0.16, -1.10))
        for d in (0.0, 0.055):
            p.pipe([(-0.24, -0.20, 1.31 - d * 0.5), (-0.12, -0.29 + d, 1.29), (0.02, -0.31 + d * 0.8, 1.24), (0.10, -0.33 + d, 1.16 + d * 0.3),
                    (0.17, -0.35 + d, 1.06 + d * 0.6), (0.27, -0.34 + d, 0.985 + d * 0.4), (0.34, -0.29 + d, 0.975)], 0.0165, "wire", segs=12)
    else:
        # The sight glass on the dome's shoulder.
        a, d = (-0.30, -0.24, 0.98), (-0.62, -0.60, 0.42)

        def out(t):
            return tuple(u + v * t for u, v in zip(a, d))

        p.tube(out(-0.05), out(0.09), 0.112, "frame", segs=24)
        p.tube(out(0.09), out(0.115), 0.128, "frame", segs=24)
        p.tube(out(0.115), out(0.13), 0.128, "frame", segs=24, radius_top=0.105)
        p.tube(out(0.128), out(0.137), 0.082, "glass", segs=24)
    return [p, mouth, glow]


# ---------------------------------------------------------------------------------------------
# Paint.

def drips(s, mask, seed, count, z0, z1, radius, longest, widest):
    """Rust running down a round wall: tears that start wide and end in a point."""
    rnd = random.Random(seed)
    around = np.arctan2(s.y, s.x)
    total = np.zeros(len(s.x), np.float32)
    wobble = 0.012 * (s.noise((9, 9, 5), seed) - 0.5)
    for _ in range(count):
        a, top = rnd.uniform(-math.pi, math.pi), rnd.uniform(z0, z1)
        length, width = longest * rnd.uniform(0.35, 1.0), widest * rnd.uniform(0.4, 1.0)
        across = np.abs((around - a + math.pi) % (2 * math.pi) - math.pi) * radius + wobble
        down = (top - s.z) / length
        tear = width * np.sqrt(np.clip(1.0 - down, 0, 1))
        total = np.maximum(total, (1 - step(tear * 0.45, tear + 1e-4, across)) * (down > 0) * (down < 1) * rnd.uniform(0.55, 1.0)
                           * (1 - 0.45 * np.clip(down, 0, 1)))
    s.rust(mask * total, "4a1f0c", "b4581c")


def painter(gold):
    """`gold`: the dome is brass, as the flare stack's is; the incinerators' is bare iron."""
    def paint(s):
        lengthwise = s.noise((14, 14, 1.1), 1)
        cloud = s.noise(3.2, 2)
        # Old steel, stained by heat, oil and rain.
        steel = s.mat("drum", "shaft")
        s.paint(steel, "85755a", 0.52, 0.6)
        s.paint(steel * step(0.42, 0.66, lengthwise), "b3a98f", 0.44, 0.7)
        s.paint(steel * step(0.45, 0.68, cloud) * 0.8, "6a4a26", 0.68, 0.45)
        shaft, wall = s.mat("shaft"), s.mat("drum") * step(0.7, 0.5, np.abs(s.nz))
        s.paint(shaft * step(2.5, 3.5, s.z) * (0.5 + 0.7 * cloud), "b98f48", 0.6, 0.5)
        s.paint(wall * step(0.45, 0.0, s.z) * (0.35 + 0.5 * cloud), "3d352b", 0.8, 0.3)
        dome = s.mat("dome")
        s.paint(dome, "c0944a" if gold else "5f5d50", 0.46, 0.72)
        s.paint(dome * step(0.45, 0.72, s.noise(5, 3)) * 0.7, "8a642c" if gold else "7d7a69", 0.58, 0.6)
        s.paint(dome * step(0.40, 0.60, s.noise(2.4, 4)) * 0.55, "3f3120", 0.75, 0.4)
        s.paint(s.mat("neck"), "6a4433", 0.66, 0.5)
        s.paint(s.mat("neck") * step(0.45, 0.7, lengthwise) * 0.8, "7e2f1a", 0.7, 0.35)
        s.paint(s.mat("strut"), "4a3826", 0.7, 0.5)
        ring = s.mat("ring")
        s.paint(ring, "bfa465", 0.44, 0.75)
        s.paint(ring * step(0.46, 0.7, s.noise(6, 5)) * 0.8, "80602f", 0.62, 0.55)
        # Brushed round the hoop: fine lines across it.
        s.shade(1.0 + ring * 0.35 * (s.noise((60, 60, 8), 6, True) - 0.5))
        crown = s.mat("crown", "frame")
        s.paint(crown, "bdb494", 0.5, 0.6)
        s.paint(crown * step(0.5, 0.7, s.noise(8, 7)) * 0.8, "8f7340", 0.65, 0.5)
        s.paint(s.mat("bolt"), "8f8a7c", 0.42, 0.8)
        pipe = s.mat("pipe")
        s.paint(pipe, "827b69", 0.36, 0.8)
        s.paint(pipe * step(0.5, 0.75, lengthwise) * 0.7, "8f8b7e", 0.3, 0.85)
        s.paint(pipe * step(0.55, 0.75, s.noise(5, 8)) * 0.6, "4b3a28", 0.7, 0.4)
        valve = s.mat("valve")
        s.paint(valve, "b8623c", 0.38, 0.85)
        s.paint(valve * step(0.5, 0.75, s.noise(9, 9)) * 0.7, "5c2a1c", 0.6, 0.6)
        s.paint(s.mat("machine"), "a0928c", 0.45, 0.75)
        s.paint(s.mat("machine") * step(0.45, 0.65, s.noise(9, 10)) * 0.8, "43302a", 0.72, 0.4)
        s.paint(s.mat("wire"), "211f1d", 0.55, 0.0)
        s.paint(s.mat("hole"), "0b0908", 0.95, 0.0)
        glass = s.mat("glass")
        s.paint(glass, "173018", 0.08, 0.0)
        s.paint(glass * step(0.35, 0.75, s.noise(7, 11)) * 0.6, "3c6a3a", 0.12, 0.0)
        soot = s.mat("soot")
        s.paint(soot, "191613", 0.8, 0.35)
        s.paint(soot * step(0.55, 0.8, s.noise((9, 9, 2), 12)) * 0.55, "3a322a", 0.6, 0.55)
        # The bed of embers, cold: black clinker with grey ash.
        bed = s.mat("fire_bed")
        s.paint(bed, "1a1310", 0.95, 0.0)
        s.paint(bed * step(0.5, 0.7, s.noise(30, 13)), "3a2c24", 0.95, 0.0)

        # Joints and rivets round the shaft and the drum.
        around = np.arctan2(s.y, s.x)
        for z in (1.98, 2.60, 3.18):
            s.groove(s.z - z, 0.010, 0.006, shaft)
            s.rivets(s.z - z, around * 0.285, 0.030, 0.0746, 0.009, shaft)
        s.groove(s.z - 0.30, 0.009, 0.005, wall)
        s.rivets(s.z - 0.30, around * 0.468, 0.030, 0.098, 0.0095, wall)
        s.rivets(s.z - 0.82, around * 0.468, 0.0, 0.098, 0.0095, wall)
        for k in range(8):  # the dome's gores
            a = math.radians(22.5 + 45 * k)
            d = -s.x * math.sin(a) + s.y * math.cos(a)
            s.groove(d, 0.009, 0.005, dome * ((s.x * math.cos(a) + s.y * math.sin(a)) > 0))

        # Rust: from the hoops and joints downwards, and in patches.
        band = step(3.38, 3.58, s.z) * (0.45 + 0.9 * s.noise((16, 16, 6), 14))
        s.rust(shaft * band * 0.85)
        s.rust(shaft * step(0.10, 0.0, np.abs(s.z - 2.215)) * 0.8 * s.noise(11, 15))
        drips(s, shaft, 3, 20, 3.30, 3.62, 0.285, 0.85, 0.050)
        drips(s, shaft, 4, 22, 2.40, 3.20, 0.285, 0.50, 0.050)
        drips(s, shaft, 5, 18, 2.05, 2.21, 0.285, 0.40, 0.045)
        s.rust(wall * step(0.74, 0.88, s.z) * (0.3 + 0.9 * s.noise((9, 9, 5), 16)) * 0.8)
        drips(s, wall, 6, 30, 0.66, 0.88, 0.468, 0.70, 0.075)
        s.rust(dome * step(0.985, 0.94, s.z) * 0.8)
        s.rust(dome * step(0.60, 0.72, s.noise(7, 17)) * 0.55)
        s.rust(s.mat("ring", "crown", "frame", "bolt", "strut", "machine") * step(0.58, 0.72, s.noise(8, 18)) * 0.75)
        s.wear(s.mat("shaft", "drum", "dome", "ring", "crown", "frame", "machine") * np.clip(s.edge * 0.9, 0, 1), "a39c88", 0.36, 0.85, 0.85)
        # Soot falls from the burner over the crown and the top of the shaft.
        s.paint(s.mat("crown", "ring", "shaft") * step(3.45, 4.9, s.z) * step(0.42, 0.72, s.noise(5, 19)) * 0.6, "1c1713", 0.85, 0.2)
        door = np.clip(1 - np.hypot(s.x / 0.36, (s.z - 0.78) / 0.16), 0, 1) * (s.y < -0.3)
        if not gold:
            s.paint(wall * door * 0.9, "15110e", 0.9, 0.1)
        s.grime(0.85)
        s.finish(0.15, 0.0012)
    return paint


MODELS = {
    "flare-stack": (flare_stack, True),
    "incinerator": (lambda: incinerator_body(False), False),
    "electric-incinerator": (lambda: incinerator_body(True), False),
}

for name, (build, gold) in MODELS.items():
    parts = build()
    stats = skin.write(parts, os.path.join(HERE, "models", name + ".glb"), painter(gold), size=1024,
                       glows={"fire_bed": ("ff6a10", 2.4, True)}, under=0.35)
    at_ = np.array([v.co.v for q in parts for v in q.bm.verts])
    print(name, stats, "from", at_.min(axis=0).round(2).tolist(), "to", at_.max(axis=0).round(2).tolist())
