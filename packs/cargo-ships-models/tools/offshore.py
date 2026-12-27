"""The models for Cargo Ships' two companion mods: the oil rig and its hidden parts, the offshore
oil patch, and the floating electric pole. make_models.py imports this and builds them.

Sizes, positions and connections follow the mods' Lua; shapes were matched by eye to the sprites.
Axes are kit's: x east, y north, z up, 1 unit = 1 tile, origin at the entity's position.
"""

import math

import pbr
from kit import Part, R, T

DRY = dict(ground_h=0.01, dust=0.08)
RUSTY = (0.17, 0.06, 0.025)
DECK = 0.55         # the rig's deck
BEAM = (0.84, 0.25, 2.95)  # what the pumpjack's beam rocks on
CRANK = (2.45, 0.25, 1.4)
STROKE = 0.33       # the crank's throw; the beam's east end goes up and down as far
ROCK = 0.2          # radians either way
PERIOD = 2.0        # seconds a stroke


def materials(mat):
    mat("rig_deck", "565144", 0.75, 0.3, "steel_dark",
        [(pbr.tone, dict(amount=0.25, freq=1.4)), (pbr.plates, dict(w=1.55, h=1.55, seam=0.016, depth=0.005, varied=0.08,
                                                                  rust=0.35, stagger=False)),
         (pbr.tread, dict(cell=0.07, height=0.005, light=0.2)), (pbr.rust, dict(amount=0.25, freq=1.8)),
         (pbr.darken, dict(amount=0.45, freq=1.1))], rust=0.15, edge_wear=0.3, grime=0.6, **DRY)
    mat("rig_black", "1d1c1b", 0.6, 0.45, "steel_black",
        [(pbr.tone, dict(amount=0.3, freq=4)), (pbr.rust, dict(amount=0.25, freq=5))], rust=0.12, edge_wear=0.35, **DRY)
    mat("rig_cream", "a08f62", 0.55, 0.2, "paint",
        [(pbr.tone, dict(amount=0.18, freq=2)), (pbr.chips, dict(colour=(0.10, 0.035, 0.03), amount=0.5, freq=5)),
         (pbr.rust, dict(amount=0.2, freq=4, streak=0.3)), (pbr.darken, dict(amount=0.35, freq=3))],
        rust=0.15, edge_wear=0.5, edge_col=(0.12, 0.035, 0.03), grime=0.5, **DRY)
    mat("rig_maroon", "3d2224", 0.6, 0.3, "paint",
        [(pbr.tone, dict(amount=0.3, freq=4)), (pbr.chips, dict(colour=(0.2, 0.14, 0.12), amount=0.4, freq=8))],
        rust=0.15, edge_wear=0.4, **DRY)
    mat("rig_orange", "b56a20", 0.5, 0.25, "paint",
        [(pbr.tone, dict(amount=0.25, freq=2)), (pbr.chips, dict(colour=(0.10, 0.045, 0.02), amount=0.5, freq=5)),
         (pbr.rust, dict(amount=0.35, freq=3, streak=0.5)), (pbr.darken, dict(amount=0.45, freq=2.4))],
        rust=0.25, edge_wear=0.4, grime=0.6, **DRY)
    mat("rig_tank", "85704f", 0.55, 0.35, "paint",
        [(pbr.tone, dict(amount=0.2, freq=1.2)), (pbr.rust, dict(amount=0.6, freq=1.3, streak=0.7)),
         (pbr.scratches, dict(colour=(0.5, 0.44, 0.34), amount=0.4, freq=20)), (pbr.darken, dict(amount=0.35, freq=1.7))],
        rust=0.25, edge_wear=0.4, grime=0.6, **DRY)
    mat("rig_bottle", "8a713a", 0.5, 0.25, "paint",
        [(pbr.tone, dict(amount=0.2, freq=3)), (pbr.rust, dict(amount=0.35, freq=4, streak=0.7))],
        rust=0.25, edge_wear=0.4, grime=0.5, **DRY)
    mat("rig_pipe", "77736b", 0.42, 0.65, "steel",
        [(pbr.tone, dict(amount=0.25, freq=3)), (pbr.rust, dict(amount=0.4, freq=4)), (pbr.darken, dict(amount=0.3, freq=3))],
        rust=0.2, edge_wear=0.2, grime=0.4, **DRY)
    mat("rig_flange", "6e4430", 0.6, 0.45, "rusty",
        [(pbr.tone, dict(amount=0.3, freq=6)), (pbr.rust, dict(amount=0.4, freq=8))], rust=0.3, edge_wear=0.6, **DRY)
    mat("rig_copper", "9c5a3c", 0.45, 0.6, "copper", [(pbr.tone, dict(amount=0.25, freq=6))], edge_wear=0.3, **DRY)
    mat("rig_brass", "7a683c", 0.4, 0.7, "copper", [(pbr.tone, dict(amount=0.3, freq=6)), (pbr.rust, dict(amount=0.2, freq=9))], **DRY)
    mat("rig_roof", "5b5650", 0.7, 0.35, "steel_dark",
        [(pbr.tone, dict(amount=0.25, freq=2)), (pbr.rust, dict(amount=0.3, freq=3, streak=0.3))],
        rust=0.2, edge_wear=0.5, grime=0.5, **DRY)
    mat("rig_red", "9c1c14", 0.5, 0.1, "paint",
        [(pbr.tone, dict(amount=0.2, freq=5)), (pbr.chips, dict(colour=(0.10, 0.03, 0.02), amount=0.4, freq=9))],
        rust=0.1, edge_wear=0.4, **DRY)
    mat("rig_green", "3c5526", 0.55, 0.15, "paint",
        [(pbr.tone, dict(amount=0.25, freq=5)), (pbr.chips, dict(colour=RUSTY, amount=0.4, freq=8))], rust=0.15, **DRY)
    mat("rig_hose_white", "c4c0b6", 0.5, 0.0, "paint", [(pbr.darken, dict(amount=0.3, freq=5))], rust=0.0, **DRY)
    mat("rig_glass", "2c5672", 0.12, 0.1, "glass", [(pbr.tone, dict(amount=0.3, freq=5))])
    mat("lamp_rig", "6a6250", 0.35, 0.0, "emissive", [], emit="ffe2a8", strength=2)
    mat("pole_steel", "75828a", 0.5, 0.55, "steel",
        [(pbr.tone, dict(amount=0.25, freq=3)), (pbr.rust, dict(amount=0.25, freq=2.5, colour=(0.2, 0.12, 0.03))),
         (pbr.scratches, dict(colour=(0.45, 0.46, 0.46), amount=0.4, freq=30))],
        rust=0.08, edge_wear=0.3, edge_col=(0.33, 0.37, 0.39), **DRY)
    mat("pole_float", "3a3c3e", 0.35, 0.55, "steel_dark",
        [(pbr.tone, dict(amount=0.25, freq=6)), (pbr.scratches, dict(colour=(0.5, 0.5, 0.5), amount=0.5, freq=26)),
         (pbr.rust, dict(amount=0.15, freq=7))], rust=0.08, edge_wear=0.3, **DRY)
    mat("pole_chrome", "a9adb0", 0.2, 0.9, "steel", [(pbr.tone, dict(amount=0.15, freq=9))], rust=0.03, **DRY)
    mat("pole_ceramic", "b7a48e", 0.3, 0.0, "paint", [(pbr.tone, dict(amount=0.15, freq=9)), (pbr.darken, dict(amount=0.35, freq=8))],
        rust=0.05, edge_wear=0.1, **DRY)
    mat("oil_slick", "121110", 0.16, 0.0, "glass", [(pbr.tone, dict(amount=0.5, freq=1.6))], rust=0.0, edge_wear=0.0,
        grime=0.0, dust=0.0, ground_h=0.01)
    mat("oil_rim", "3a474c", 0.12, 0.0, "glass", [(pbr.tone, dict(amount=0.5, freq=3))], rust=0.0, edge_wear=0.0,
        grime=0.0, dust=0.0, ground_h=0.01)


def add(g):
    """Registers the models. `g` is make_models: its shapes (lathe, line, curve), `model` and sizes."""
    lathe, line, curve, model, water = g["lathe"], g["line"], g["curve"], g["model"], g["WATER"]
    g["SIZES"].update({"oil_rig": 2048, "or_pole": 512, "or_tank": 256, "floating-electric-pole": 1024})

    def ring(p, at, big, small, name, segs=20):
        """A hoop about the matrix's Z axis."""
        s = small
        lathe(p, [(0, big - s, name), (-s, big, name), (0, big + s, name), (s, big, name), (0, big - s, None)], at, segs=segs)

    def wheel(p, at, r, name):
        ring(p, at, r, r * 0.14, name, segs=12)
        for k in range(3):
            c, s = math.cos(math.pi * k / 3) * r, math.sin(math.pi * k / 3) * r
            a, b = at @ g["Vector"]((c, s, 0)), at @ g["Vector"]((-c, -s, 0))
            p.beam(tuple(a), tuple(b), r * 0.16, r * 0.16, name)

    def pipe(p, points, r, name="rig_pipe", segs=10, flanges=()):
        """A bent pipe with rounded elbows; `flanges`: which of its points get a collar."""
        pts = [g["Vector"](q) for q in points]
        out = [pts[0]]
        for a, b, c in zip(pts, pts[1:], pts[2:]):
            u, v = (a - b), (c - b)
            d = min(r * 1.7, u.length * 0.48, v.length * 0.48)
            u, v = b + u.normalized() * d, b + v.normalized() * d
            for t in (0.0, 0.33, 0.67, 1.0):
                out.append(u * ((1 - t) * (1 - t)) + b * (2 * t * (1 - t)) + v * (t * t))
        line(p, out + [pts[-1]], r, name, segs=segs)
        for i in flanges:
            j = i + 1 if i + 1 < len(pts) else i - 1
            d = (pts[j] - pts[i]).normalized()
            at = pts[i] + d * (r * 1.8 if 0 < i < len(pts) - 1 else 0.02)
            p.tube(tuple(at - d * 0.035), tuple(at + d * 0.035), r * 1.42, "rig_flange", segs=segs + 2)

    # -----------------------------------------------------------------------------------------
    # The oil rig, 7x7. The mod builds it facing north only.

    def rig_platform(p):
        w, d = 3.1, 3.05
        p.slab(-w, -d, DECK - 0.1, w, d, DECK, "rig_deck", bevel=0.015)
        p.slab(-w + 0.12, -d + 0.12, 0.12, w - 0.12, d - 0.12, DECK - 0.1, "rig_black")
        for s in (-1, 1):  # the girder round the edge: two flanges and stiffeners between
            for z in (0.12, DECK - 0.13):
                p.box((0, s * (d - 0.05), z), (2 * w, 0.12, 0.06), "rig_black")
                p.box((s * (w - 0.05), 0, z), (0.12, 2 * d, 0.06), "rig_black")
            for i in range(27):
                t = -1 + 2 * (i + 0.5) / 27
                p.box((t * w, s * (d - 0.06), 0.28), (0.05, 0.1, 0.28), "rig_black")
                p.box((s * (w - 0.06), t * d, 0.28), (0.1, 0.05, 0.28), "rig_black")
        for x in (-1, 1):  # four ribbed caissons standing in the sea
            for y in (-1, 1):
                c = (x * 2.62, y * 2.6)
                p.cyl((*c, (0.1 - 0.75) / 2), 0.56, 0.85, "rig_black", segs=20, caps=False)
                for z in (0.02, -0.14):
                    ring(p, T(*c, z), 0.68, 0.045, "rig_black", segs=24)
                for k in range(20):
                    a = 2 * math.pi * k / 20
                    q = (c[0] + 0.66 * math.cos(a), c[1] + 0.66 * math.sin(a))
                    p.beam((*q, 0.06), (*q, -0.75), 0.06, 0.09, "rig_black", up=(math.cos(a), math.sin(a), 0))
        for dx, dy in ((0, 1), (1, 0), (0, -1), (-1, 0)):  # the four pipe connections
            a, b = (dx * 2.7, dy * 2.7, 0.3), (dx * 3.45, dy * 3.45, 0.3)
            p.tube(a, b, 0.27, "rig_pipe", segs=16)
            for t in (0.9, 0.99):
                p.tube((dx * 3.48 * t - dx * 0.05, dy * 3.48 * t - dy * 0.05, 0.3), (dx * 3.48 * t, dy * 3.48 * t, 0.3), 0.35,
                       "rig_flange", segs=18)

    def rig_generator(p):
        """North-west: the orange engine that burns the oil, its flue, and the fat exhaust pipe."""
        z = DECK
        p.slab(-2.15, 1.4, z, -0.6, 2.85, z + 0.22, "rig_black", bevel=0.03)
        p.slab(-2.05, 1.5, z + 0.2, -0.7, 2.75, z + 0.95, "rig_orange", bevel=0.09)
        p.slab(-1.95, 1.62, z + 0.93, -0.8, 2.65, z + 1.45, "rig_orange", bevel=0.12)
        p.slab(-2.09, 1.46, z + 0.9, -0.66, 2.79, z + 0.98, "rig_flange", bevel=0.01)
        for x in (-1.9, -1.65, -1.12, -0.86):  # straps over it
            line(p, [(x, 1.46, z + 0.2), (x, 1.47, z + 0.95), (x, 1.58, z + 1.4), (x, 1.75, z + 1.49), (x, 2.55, z + 1.49),
                     (x, 2.72, z + 1.35)], 0.045, "rig_brass", segs=6)
        for i in range(7):
            p.bolt((-1.98 + 0.21 * i, 1.45, z + 0.94), "rig_brass", radius=0.028, depth=0.03, axis="Y")
        p.cyl((-1.9, 1.48, z + 0.5), 0.13, 0.08, "rig_brass", segs=12, axis="Y")
        # Grey pipes over the top and down the back.
        pipe(p, [(-1.75, 2.0, z + 1.4), (-1.75, 2.0, z + 1.72), (-1.75, 2.75, z + 1.72), (-1.0, 2.75, z + 1.72),
                 (-1.0, 2.75, z + 0.3)], 0.12, flanges=(0,))
        pipe(p, [(-1.25, 2.1, z + 1.4), (-1.25, 2.1, z + 1.75), (-0.5, 2.1, z + 1.75), (-0.5, 2.1, z + 0.02)], 0.14, flanges=(0, 3))
        # The flue, with pipes wrapped round it.
        x, y = -2.62, 2.35
        lathe(p, [(z, 0.42, "rig_orange"), (z + 0.75, 0.42, "rig_orange"), (z + 0.85, 0.36, "rig_brass"), (z + 1.55, 0.34, "rig_brass"),
                  (z + 1.6, 0.41, "rig_flange"), (z + 1.75, 0.41, "rig_flange"), (z + 1.75, 0.27, "rig_black"), (z + 1.3, 0.25, "rig_black"),
                  (z + 1.3, 0, None)], T(x, y, 0), segs=20)
        for k in range(12):
            a = 2 * math.pi * k / 12
            p.bolt((x + 0.34 * math.cos(a), y + 0.34 * math.sin(a), z + 1.76), "rig_brass", radius=0.028, depth=0.03)
        for t, r in ((-0.42, 0.075), (0.05, 0.06)):
            pipe(p, [(x + t * 0.6, y - 0.2, z + 1.35), (x + t, y - 0.52, z + 1.35), (x + t, y - 0.52, z + 0.1), (x + 0.6, y - 0.75, z + 0.1)],
                 r, "rig_flange", segs=8)
        # The exhaust: out of the front, down to the deck and west into the hoses.
        pipe(p, [(-1.35, 1.6, z + 0.95), (-1.35, 1.1, z + 0.95), (-1.35, 1.1, z + 0.32), (-2.55, 1.1, z + 0.32), (-2.85, 0.85, z + 0.32)],
             0.25, segs=14, flanges=(0, 3))
        p.tube((-1.9, 1.1, z + 0.32), (-1.8, 1.1, z + 0.32), 0.31, "rig_flange", segs=16)
        for i, (name, x) in enumerate((("rig_hose_white", -3.0), ("rig_red", -2.92), ("rig_hose_white", -2.84))):
            line(p, curve([(x, 1.0, z + 0.5 - 0.1 * i), (x - 0.1, 0.72, z + 0.66), (x - 0.1 - 0.02 * i, 0.4, z + 0.35), (x - 0.06, 0.25, z + 0.04)], 4),
                 0.05, name, segs=7)

    def rig_shed(p):
        """West: the hut under its corrugated roof."""
        z = DECK
        x0, x1, y0, y1, eave, top = -3.0, -1.3, -1.1, 0.1, 1.2, 1.72
        mid = (x0 + x1) / 2
        p.slab(x0 + 0.06, y0 + 0.06, z, x1 - 0.06, y1 - 0.04, eave, "rig_roof")
        for y in (y0 + 0.07, y1 - 0.05):  # gables
            p.prism([(x0 + 0.06, eave), (x1 - 0.06, eave), (mid, top - 0.03)], -0.02, 0.02, "rig_roof", matrix=T(0, y, 0) @ R("X", 90))
        for x in (x0 + 0.05, x1 - 0.05):
            for y in (y0 + 0.05, y1 - 0.04):
                p.box((x, y, (z + eave) / 2), (0.1, 0.1, eave - z), "rig_brass")
        n = 9
        for s in (-1, 1):  # sheets lapped like boards, one row above the other
            for i in range(n):
                t0, t1 = i / n, (i + 1.15) / n
                a = (mid + s * (0.96 * (1 - t0)), top - 0.05 - (top - eave + 0.07) * (1 - t0))
                b = (mid + s * (0.96 * max(1 - t1, 0)), top - 0.05 - (top - eave + 0.07) * max(1 - t1, 0))
                p.beam((a[0], y0 - 0.08, (a[1] + b[1]) / 2 + 0.02), (a[0], y1 + 0.03, (a[1] + b[1]) / 2 + 0.02), 0.075, 0.075,
                       "rig_roof", up=(s * 0.5, 0, 0.86))
            p.prism([(mid, top - 0.05), (mid + s * 0.96, eave - 0.12), (mid + s * 0.96, eave - 0.06), (mid, top + 0.02)][::s],
                    -y1 - 0.01, 0.06 - y0, "rig_roof", matrix=R("X", 90))
            p.box((mid + s * 0.52, y1 - 0.35, 1.58), (0.34, 0.26, 0.16), "rig_black", bevel=0.03)  # vents
            for k in range(3):
                p.box((mid + s * 0.52 - 0.1 + 0.1 * k, y1 - 0.49, 1.58), (0.03, 0.03, 0.13), "rig_pipe")
        p.box((mid, (y0 + y1) / 2 - 0.025, top + 0.05), (0.15, y1 - y0 + 0.13, 0.05), "rig_flange", bevel=0.015)
        p.slab(mid - 0.3, y0 + 0.02, z, mid + 0.3, y0 + 0.07, eave - 0.1, "rig_black")  # the shutter
        for i in range(5):
            p.box((mid, y0 + 0.015, z + 0.08 + 0.1 * i), (0.56, 0.03, 0.03), "rig_pipe")
        for s in (-1, 1):
            p.box((mid + s * 0.52, y0 + 0.03, z + 0.32), (0.3, 0.05, 0.36), "rig_tank", bevel=0.02)

    def rig_motor(p):
        """South-west: the diesel, the red valve gear behind it and the tall gas bottle."""
        z = DECK
        p.side_prism([(-2.95, z), (-2.12, z), (-2.12, z + 0.62), (-2.45, z + 0.66), (-2.82, z + 0.4)], -3.0, -2.08, "rig_roof", bevel=0.03)
        p.box((-2.54, -2.3, z + 0.7), (0.8, 0.3, 0.12), "rig_flange", bevel=0.02)
        for i in range(4):
            p.cyl((-2.83 + 0.19 * i, -2.3, z + 0.79), 0.055, 0.1, "rig_black", segs=8)
        p.box((-2.64, -2.76, z + 0.5), (0.28, 0.02, 0.1), "rig_glass")
        wheel(p, T(-2.26, -2.93, z + 0.26) @ R("X", 90), 0.12, "rig_flange")
        p.cyl((-1.95, -2.55, z + 0.33), 0.2, 0.34, "rig_pipe", segs=14, axis="X")
        pipe(p, [(-2.8, -1.95, z + 0.02), (-2.8, -1.95, z + 0.6), (-2.6, -1.6, z + 0.6), (-2.6, -1.25, z + 0.6)], 0.1, "rig_maroon", flanges=(0,))
        pipe(p, [(-2.55, -1.95, z + 0.02), (-2.55, -1.95, z + 0.42), (-2.3, -1.95, z + 0.42)], 0.09, "rig_maroon")
        p.box((-2.12, -1.72, z + 0.26), (0.28, 0.34, 0.5), "rig_green", bevel=0.03)
        p.box((-2.14, -1.72, z + 0.62), (0.36, 0.36, 0.26), "rig_red", bevel=0.04)
        x, y = -1.42, -2.5
        lathe(p, [(z, 0.29, "rig_bottle"), (z + 0.45, 0.29, "rig_black"), (z + 0.49, 0.29, "rig_bottle"), (z + 0.9, 0.29, "rig_black"),
                  (z + 0.94, 0.29, "rig_bottle"), (z + 1.32, 0.29, "rig_bottle"), (z + 1.47, 0.2, "rig_bottle"), (z + 1.52, 0.1, "rig_orange"),
                  (z + 1.64, 0.09, "rig_orange"), (z + 1.64, 0, None)], T(x, y, 0), segs=20)
        pipe(p, [(x, y, z + 1.6), (x, y, z + 1.78), (x - 0.36, y - 0.02, z + 1.78), (x - 0.36, y - 0.02, z)], 0.055, "rig_brass", segs=8)
        lathe(p, [(-0.6, 0.27, "rig_bottle"), (-0.2, 0.27, "rig_black"), (-0.16, 0.27, "rig_bottle"), (0.4, 0.27, None)], T(x, -3.12, 0), segs=18)
        lamp = Part("anim_glow")
        lamp.box((-2.15, -1.16, 1.1), (0.24, 0.05, 0.07), "lamp_rig")
        return lamp

    def rig_tank(p):
        z, x, y, r, top = DECK, 1.76, -1.62, 1.33, 1.72
        lathe(p, [(z, r, "rig_tank"), (top - 0.1, r, "rig_tank"), (top - 0.1, r + 0.05, "rig_flange"), (top - 0.02, r + 0.05, "rig_flange"),
                  (top - 0.02, r - 0.02, "rig_tank"), (top + 0.1, r * 0.55, "rig_tank"), (top + 0.14, 0.32, "rig_flange"),
                  (top + 0.18, 0.31, "rig_flange"), (top + 0.18, 0.17, "rig_brass"), (top + 0.32, 0.16, "rig_brass"), (top + 0.32, 0, None)],
              T(x, y, 0), segs=40)
        for k in range(32):
            a = 2 * math.pi * k / 32
            p.bolt((x + r * math.cos(a), y + r * math.sin(a), top + 0.0), "rig_cream", radius=0.032, depth=0.05)
        for k in range(8):
            a = 2 * math.pi * k / 8
            p.bolt((x + 0.25 * math.cos(a), y + 0.25 * math.sin(a), top + 0.19), "rig_brass", radius=0.025, depth=0.03)
        for a in (20, 140, 260):
            a = math.radians(a)
            p.tube((x + 0.06 * math.cos(a), y + 0.06 * math.sin(a), top + 0.35), (x + 0.13 * math.cos(a), y + 0.13 * math.sin(a), top + 0.35), 0.06,
                   "rig_black", segs=8)
        f = y - r  # the sight glass
        p.slab(x - 0.25, f - 0.05, z + 0.12, x + 0.25, f + 0.12, z + 0.86, "rig_tank", bevel=0.02)
        p.slab(x - 0.16, f - 0.062, z + 0.22, x + 0.16, f - 0.04, z + 0.76, "rig_glass")
        for sx in (-1, 1):
            for i in range(4):
                p.bolt((x + sx * 0.205, f - 0.055, z + 0.18 + 0.2 * i), "rig_cream", radius=0.022, depth=0.03, axis="Y")
        # Its pipes, along the front and up the west side.
        pipe(p, [(-0.98, -2.0, z + 0.3), (-0.98, -2.62, z + 0.3), (-0.98, -2.62, z + 0.12), (-0.55, -2.62, z + 0.12), (-0.55, -2.62, z + 0.3),
                 (0.45, -2.62, z + 0.3), (0.45, -2.62, z + 0.12), (0.95, -2.62, z + 0.12)], 0.105, flanges=(0,))
        for t in (-0.38, 0.28):
            p.tube((t - 0.03, -2.62, z + 0.3), (t + 0.03, -2.62, z + 0.3), 0.15, "rig_flange", segs=12)
        pipe(p, [(0.22, -2.2, z), (0.22, -2.2, z + 0.75), (0.22, -1.5, z + 0.75), (0.5, -1.5, z + 0.75)], 0.115, flanges=(0,))
        p.tube((0.22, -2.2, z + 0.5), (0.22, -2.2, z + 0.56), 0.16, "rig_flange", segs=12)

    def rig_derrick(p):
        """North-east: the drill column with its crown, hand wheels and the red motor behind."""
        z, x, y = DECK, 1.78, 1.5
        lathe(p, [(z, 0.46, "rig_orange"), (z + 0.18, 0.4, "rig_orange"), (z + 0.45, 0.27, "rig_flange"), (z + 0.5, 0.27, None)], T(x, y, 0), segs=16)
        p.cyl((x, y, 2.6), 0.17, 4.0, "rig_black", segs=12)
        for k in range(6):
            a = 2 * math.pi * (k + 0.5) / 6
            c, s = 0.23 * math.cos(a), 0.23 * math.sin(a)
            p.tube((x + c, y + s, z + 0.3), (x + c, y + s, 4.55), 0.065, "rig_roof", segs=7)
        for h in (1.7, 2.9, 4.1):
            p.cyl((x, y, h), 0.31, 0.07, "rig_brass", segs=16)
        for h, r in ((1.55, 0.58), (4.0, 0.6)):  # the big copper hoops
            ring(p, T(x, y, h), r, 0.05, "rig_flange", segs=24)
            for k in range(5):
                a = 2 * math.pi * k / 5 + 0.3
                p.beam((x + 0.25 * math.cos(a), y + 0.25 * math.sin(a), h), (x + r * math.cos(a), y + r * math.sin(a), h), 0.06, 0.05, "rig_flange")
        for k in range(8):  # the crown
            a = 2 * math.pi * k / 8
            c, s = math.cos(a), math.sin(a)
            line(p, [(x + 0.27 * c, y + 0.27 * s, 4.3), (x + 0.22 * c, y + 0.22 * s, 4.6), (x + 0.36 * c, y + 0.36 * s, 4.92)], 0.035, "rig_cream", segs=5)
        lathe(p, [(4.55, 0.2, "rig_black"), (5.25, 0.24, "rig_black"), (5.25, 0.17, "rig_black"), (4.9, 0.16, "rig_black"), (4.9, 0, None)],
              T(x, y, 0), segs=16)
        for h in (4.92, 5.12):
            ring(p, T(x, y, h), 0.36, 0.035, "rig_cream", segs=20)
        for k in range(16):
            a = 2 * math.pi * k / 16
            q = (x + 0.37 * math.cos(a), y + 0.37 * math.sin(a))
            p.beam((*q, 4.84), (*q, 5.32), 0.055, 0.045, "rig_cream", up=(math.cos(a), math.sin(a), 0))
        pipe(p, [(x + 0.05, y - 0.3, 3.85), (x + 0.05, y - 0.3, 4.2), (x + 0.62, y - 0.3, 4.2), (x + 0.62, y - 0.3, z)], 0.06, "rig_brass", segs=8, flanges=(0, 3))
        # The motor: green, with a red lid, and its grey pipes.
        p.box((2.5, 2.45, z + 0.32), (0.7, 0.5, 0.62), "rig_green", bevel=0.05)
        p.box((2.5, 2.47, z + 0.75), (0.8, 0.56, 0.26), "rig_red", bevel=0.05)
        for dx in (-0.2, 0.2):
            p.box((2.5 + dx, 2.47, z + 0.895), (0.08, 0.5, 0.04), "rig_red", bevel=0.01)
            p.cyl((2.5 + dx, 2.14, z + 0.34), 0.11, 0.2, "rig_pipe", segs=10, axis="Y")
        pipe(p, [(2.8, 2.5, z + 0.55), (2.96, 2.5, z + 0.55), (2.96, 1.95, z + 0.55), (2.75, 1.95, z + 0.35), (2.75, 0.95, z + 0.14), (2.75, 0.95, z)], 0.08, flanges=(5,))
        pipe(p, [(2.55, 0.42, z + 0.2), (2.92, 0.42, z + 0.2), (2.92, -0.35, z + 0.2), (2.92, -0.35, z)], 0.095, flanges=(1, 3))
        # Copper and grey runs across the back.
        pipe(p, [(0.05, 2.1, z), (0.05, 2.1, z + 0.3), (0.05, 2.62, z + 0.3), (1.25, 2.62, z + 0.3), (1.25, 2.62, z + 0.5), (2.1, 2.62, z + 0.5)], 0.055, "rig_copper",
             segs=8, flanges=(0,))
        pipe(p, [(0.28, 1.4, z), (0.28, 1.4, z + 0.2), (0.28, 2.35, z + 0.2), (1.5, 2.35, z + 0.2), (1.5, 1.9, z + 0.2)], 0.1, flanges=(0, 4))

    def rig_wellhead(p):
        """Under the horse head: the valve tree, and the pipe from it down to the bottle."""
        z, x, y = DECK, BEAM[0] - 1.88, BEAM[1]
        lathe(p, [(z, 0.3, "rig_flange"), (z + 0.1, 0.3, "rig_flange"), (z + 0.1, 0.17, "rig_brass"), (z + 0.36, 0.15, "rig_flange"),
                  (z + 0.42, 0.22, "rig_flange"), (z + 0.48, 0.22, "rig_flange"), (z + 0.48, 0.12, "rig_brass"), (z + 0.75, 0.1, "rig_brass"),
                  (z + 0.8, 0.05, "rig_brass"), (z + 0.8, 0, None)], T(x, y, 0), segs=16)
        pipe(p, [(x + 0.1, y, z + 0.27), (-0.42, y, z + 0.27), (-0.42, -1.55, z + 0.27), (-1.1, -1.55, z + 0.27), (-1.42, -2.2, z + 0.27)], 0.095, "rig_maroon", flanges=(1, 2, 3))
        pipe(p, [(-0.62, -0.55, z), (-0.62, -0.55, z + 0.42), (-0.62, -1.35, z + 0.42), (-0.62, -1.35, z)], 0.06, "rig_flange", segs=8, flanges=(0, 3))
        for at, r in (((-0.72, y, z + 0.27), 0.13), ((-0.42, -0.3, z + 0.27), 0.15), ((-0.42, -1.05, z + 0.27), 0.12)):
            p.cyl((at[0], at[1], at[2] + 0.15), 0.04, 0.26, "rig_brass", segs=8)
            wheel(p, T(at[0], at[1], at[2] + 0.29), r, "rig_red")
        p.cyl((-0.42, y, z + 0.4), 0.08, 0.5, "rig_brass", segs=10)
        p.sphere((-0.42, y, z + 0.68), 0.11, "rig_brass", segs=10, rings=6)
        line(p, curve([(-0.42, y, z + 0.7), (-0.42, y + 0.02, z + 0.95), (-0.28, y + 0.04, z + 0.98), (-0.24, y + 0.05, z + 0.8)], 4), 0.03, "rig_brass", segs=6)

    def rig_pumpjack():
        """The post and gearbox (still), the walking beam, the cranks and the rods. The rods hang in
        slotted yokes on the crank pins, so sliding them straight up and down is their true motion."""
        z, (px, py, pz), (cx, cy, cz) = DECK, BEAM, CRANK
        p = Part()
        for s in (-1, 1):  # the post: an A-frame seen from the south, deep north to south
            for x0 in (0.4, 1.28):
                p.beam((x0, py + s * 0.62, z), (px + (x0 - px) * 0.18, py + s * 0.14, pz - 0.3), 0.13, 0.13, "rig_cream", up=(0, 1, 0), bevel=0.012)
            for t0, t1, f in ((0.12, 0.42, 1), (0.42, 0.68, -1), (0.68, 0.9, 1)):
                at = lambda t, e: (px + e * 0.44 * (1 - t * 0.82), py + s * (0.62 - 0.48 * t), z + (pz - 0.3 - z) * t)  # noqa: E731
                p.beam(at(t0, -f), at(t1, f), 0.06, 0.05, "rig_cream", up=(0, 1, 0))
                p.beam(at(t0, -1), at(t0, 1), 0.07, 0.05, "rig_maroon", up=(0, 1, 0))
        for x0, e in ((0.4, -1), (1.28, 1)):
            for t in (0.12, 0.42, 0.68):
                q = (px + e * 0.44 * (1 - t * 0.82), z + (pz - 0.3 - z) * t)
                p.beam((q[0], py - 0.62 + 0.48 * t, q[1]), (q[0], py + 0.62 - 0.48 * t, q[1]), 0.06, 0.06, "rig_cream")
            p.box((x0, py, z + 0.04), (0.2, 1.5, 0.08), "rig_maroon", bevel=0.01)
        p.box((px, py, pz - 0.26), (0.42, 0.46, 0.14), "rig_cream", bevel=0.03)
        for s in (-1, 1):
            p.box((px, py + s * 0.2, pz - 0.1), (0.24, 0.07, 0.3), "rig_cream", bevel=0.03)
        p.cyl((px, py, pz - 0.02), 0.075, 0.54, "rig_pipe", segs=12, axis="Y")
        # The gearbox on its plinth, belt guard to the west.
        p.slab(1.55, cy - 0.34, z, cx + 0.32, cy + 0.34, cz - 0.55, "rig_black", bevel=0.03)
        p.slab(1.62, cy - 0.26, cz - 0.56, cx + 0.24, cy + 0.26, cz + 0.12, "rig_maroon", bevel=0.05)
        p.slab(1.6, cy - 0.29, cz + 0.1, cx + 0.12, cy + 0.29, cz + 0.33, "rig_cream", bevel=0.07)
        p.cyl((1.5, cy, cz + 0.02), 0.3, 0.18, "rig_black", segs=18, axis="Y", bevel=0.02)
        p.cyl((cx, cy, cz), 0.09, 0.68, "rig_pipe", segs=12, axis="Y")

        beam = Part("anim_rock_beam", pivot=BEAM)
        b0, b1, h = px - 1.62, px + 1.68, pz + 0.2
        beam.box(((b0 + b1) / 2, py, h), (b1 - b0, 0.12, 0.26), "rig_maroon")  # an I-beam
        for dz in (-0.14, 0.14):
            beam.box(((b0 + b1) / 2, py, h + dz), (b1 - b0, 0.3, 0.05), "rig_cream", bevel=0.01)
        for x in (px - 1.1, px - 0.28, px + 0.28, px + 1.0, b1 - 0.03):
            beam.box((x, py, h), (0.06, 0.33, 0.34), "rig_cream", bevel=0.01)
        beam.box((px, py, pz + 0.03), (0.4, 0.26, 0.14), "rig_cream", bevel=0.03)
        head = [(-1.5, 0.42), (-1.68, 0.46), (-1.82, 0.36), (-1.87, 0.1), (-1.86, -0.2), (-1.78, -0.52), (-1.66, -0.56), (-1.44, -0.05)]
        beam.prism([(px + a, pz + 0.12 + b) for a, b in head], py - 0.17, py + 0.17, "rig_cream",
                   matrix=T(0, 2 * py, 0) @ R("X", 90))
        for a, b in ((-1.66, 0.2), (-1.66, -0.2)):
            beam.cyl((px + a, py, pz + 0.12 + b), 0.055, 0.36, "rig_maroon", segs=10, axis="Y")
        beam.cyl((px + 1.65, py, pz), 0.06, 1.0, "rig_pipe", segs=10, axis="Y")  # the pin the rods hang from
        for s in (-1, 1):
            beam.box((px + 1.65, py + s * 0.12, pz + 0.05), (0.14, 0.05, 0.24), "rig_cream", bevel=0.01)

        crank = Part("anim_spin_crank", pivot=CRANK)
        for s in (-1, 1):
            y = cy + s * 0.38
            crank.box((cx - STROKE * 0.42, y, cz), (STROKE + 0.36, 0.08, 0.2), "rig_maroon", bevel=0.02)
            crank.cyl((cx, y, cz), 0.13, 0.12, "rig_cream", segs=14, axis="Y")
            crank.cyl((cx - STROKE, y + s * 0.08, cz), 0.055, 0.14, "rig_pipe", segs=10, axis="Y")
            half = [(0.08, -0.46), (0.3, -0.4), (0.46, -0.2), (0.52, 0.0), (0.46, 0.2), (0.3, 0.4), (0.08, 0.46)]  # counterweight
            crank.prism([(cx + a, cz + b) for a, b in half], -0.055, 0.055, "rig_maroon", bevel=0.015, matrix=T(0, y, 0) @ R("X", 90))

        rods = Part("anim_rig_rods", pivot=(cx, cy, cz))
        for s in (-1, 1):
            y = cy + s * 0.47
            for dz in (-0.09, 0.09):
                rods.box((cx, y, cz + dz), (2 * STROKE + 0.3, 0.06, 0.06), "rig_cream", bevel=0.01)
            for dx in (-1, 1):
                rods.box((cx + dx * (STROKE + 0.12), y, cz), (0.06, 0.06, 0.2), "rig_cream")
            rods.beam((cx, y, cz + 0.1), (px + 1.65, y, pz - 0.05), 0.075, 0.06, "rig_cream", up=(0, 1, 0))
            rods.cyl((px + 1.65, y, pz), 0.1, 0.07, "rig_cream", segs=12, axis="Y")

        x = px - 1.88
        polish = Part("anim_rig_polish", pivot=(x, py, z + 1.3))
        polish.tube((x, py, z + 0.42), (x, py, pz + 0.42), 0.028, "pole_chrome", segs=7)
        polish.cyl((x, py, z + 1.42), 0.055, 0.2, "rig_brass", segs=10)
        return [p, beam, crank, rods, polish]

    @model("oil_rig")
    def oil_rig():
        p = Part()
        rig_platform(p)
        rig_generator(p)
        rig_shed(p)
        lamp = rig_motor(p)
        rig_tank(p)
        rig_derrick(p)
        rig_wellhead(p)
        parts = rig_pumpjack()
        p.add_part(parts[0])
        return [p, *parts[1:], lamp]

    # -----------------------------------------------------------------------------------------
    # The rig's own electric pole and the tank's circuit box. Both are entities on the rig's middle.
    # Zenith hangs wires for poles it doesn't know at 0.85 of the model's height, over the entity's
    # position (green and red 0.12 to either side): the insulators are there.

    def insulator(p, x, y, z0, z1, r, name="pole_ceramic"):
        n = 4
        prof = []
        for i in range(n):
            a = z0 + (z1 - z0) * i / n
            prof += [(a, r * 0.55, name), (a + (z1 - z0) / n * 0.45, r, name)]
        lathe(p, prof + [(z1, r * 0.5, name), (z1, 0, None)], T(x, y, 0), segs=10)

    @model("or_pole")
    def or_pole():
        p = Part()
        z, top = DECK, 5.9
        hang = 0.85 * top
        arm = hang - 0.32
        p.box((0, 0, z + 0.04), (0.34, 0.34, 0.08), "rig_black", bevel=0.02)
        for sx in (-1, 1):
            for sy in (-1, 1):
                p.beam((sx * 0.1, sy * 0.1, z + 0.05), (sx * 0.055, sy * 0.055, arm), 0.04, 0.04, "pole_steel")
        n = 13
        for i in range(n):
            z0, z1 = z + 0.1 + (arm - z - 0.1) * i / n, z + 0.1 + (arm - z - 0.1) * (i + 1) / n
            w0, w1 = (0.1 - 0.045 * (q - z) / (arm - z) for q in (z0, z1))
            s = 1 if i % 2 else -1
            for f in (-1, 1):
                p.beam((-s * w0, f * w0, z0), (s * w1, f * w1, z1), 0.022, 0.018, "pole_steel", up=(0, 1, 0))
                p.beam((f * w0, -s * w0, z0), (f * w1, s * w1, z1), 0.022, 0.018, "pole_steel", up=(1, 0, 0))
        p.box((0, 0, arm), (0.62, 0.13, 0.09), "pole_steel", bevel=0.015)
        for s in (-1, 1):
            p.beam((s * 0.05, 0, arm - 0.4), (s * 0.27, 0, arm - 0.02), 0.035, 0.035, "pole_steel", up=(0, 1, 0))
            insulator(p, s * 0.2, 0, arm + 0.04, hang + 0.06, 0.09)
            p.sphere((s * 0.2, 0, hang + 0.08), 0.05, "pole_chrome", segs=8, rings=5)
        insulator(p, 0, 0, arm + 0.04, hang + 0.03, 0.1)
        p.tube((0, 0, hang), (0, 0, top), 0.022, "pole_steel", segs=6, radius_top=0.012)
        return p

    @model("or_tank")
    def or_tank():
        p = Part()
        top = 1.5
        hang = 0.85 * top
        p.slab(-0.11, 0.24, DECK, 0.11, 0.38, top - 0.04, "rig_green", bevel=0.02)  # behind the pole's foot
        p.slab(-0.13, 0.21, top - 0.06, 0.13, 0.41, top, "rig_red", bevel=0.015)
        for s, name in ((-1, "rig_green"), (1, "rig_red")):  # the terminals, brought forward to the wires
            p.beam((s * 0.09, 0.3, hang), (s * 0.12, 0.02, hang), 0.03, 0.03, "rig_black")
            p.sphere((s * 0.12, 0, hang), 0.04, name, segs=8, rings=5)
        return p

    # -----------------------------------------------------------------------------------------
    # Offshore oil: a slick on the water, four shapes as in the mod's sprite and the plain one.

    def slick(waves):
        p = Part()
        n = 36

        def outline(scale):
            out = []
            for k in range(n):
                a = 2 * math.pi * k / n
                r = 1.0 + sum(h * math.cos(m * a + f) for m, h, f in waves)
                out.append((1.18 * scale * r * math.cos(a), 0.92 * scale * r * math.sin(a)))
            return out
        z = water + 0.02
        rows = [[(x, y, z) for x, y in outline(1.0)], [(x, y, z + 0.022) for x, y in outline(0.95)], [(x, y, z + 0.026) for x, y in outline(0.55)]]
        for low, up, name in ((rows[0], rows[1], "oil_rim"), (rows[1], rows[2], "oil_slick")):
            g["strip"](p, [low + low[:1], up + up[:1]], name)
        p.poly(rows[2], "oil_slick")
        return p

    shapes = [((2, 0.12, 0.6), (3, 0.16, 2.4), (5, 0.05, 1.0)), ((2, 0.05, 2.0), (3, 0.08, 0.3), (4, 0.05, 1.2)),
              ((2, 0.14, 0.2), (3, 0.13, 4.2), (4, 0.07, 2.6)), ((2, 0.09, 5.2), (3, 0.17, 5.6), (5, 0.05, 3.0))]
    for i, waves in enumerate([shapes[0]] + shapes):
        g["MODELS"]["offshore-oil" + ("-%d" % i if i else "")] = lambda w=waves: slick(w)
        g["SIZES"]["offshore-oil" + ("-%d" % i if i else "")] = 128

    # The generator, radar and heater inside the rig have no picture of their own.
    for name in ("or_power_electric", "or_radar", "or_reactor"):
        g["FLAT"].add(name)
        g["MODELS"][name] = g["hidden"]

    # -----------------------------------------------------------------------------------------
    # The floating electric pole: a lattice tower on four floats, opening into a goblet that holds
    # a truss with three insulators.

    @model("floating-electric-pole")
    def floating_pole():
        p = Part()
        m = "pole_steel"
        top = 6.05
        hang = 0.85 * top  # where Zenith hangs the wires: the foot of the middle insulator
        knee, waist, neck, truss = 1.45, 2.6, 3.95, 5.55
        foot = 0.72
        # Half widths of the tower, from the floats up.
        marks = [(water + 0.2, foot), (knee, 0.31), (waist, 0.2), (neck, 0.13)]

        def half(z):
            for (a, wa), (b, wb) in zip(marks, marks[1:]):
                if z <= b:
                    return wa + (wb - wa) * (z - a) / (b - a)
            return marks[-1][1]
        corners = [(1, -1), (-1, -1), (-1, 1), (1, 1)]
        at = lambda i, z: (corners[i % 4][0] * half(z), corners[i % 4][1] * half(z), z)  # noqa: E731
        for i in range(4):
            x, y, _z = at(i, marks[0][0])
            lathe(p, [(water - 0.2, 0.0, "pole_float"), (water - 0.17, 0.15, "pole_float"), (water - 0.05, 0.25, "pole_float"),
                      (water + 0.05, 0.26, "pole_float"), (water + 0.15, 0.17, "pole_float"), (water + 0.19, 0.11, "rig_black"),
                      (water + 0.27, 0.10, "rig_black"), (water + 0.27, 0, None)], T(x, y, 0), segs=16)
            for (a, _wa), (b, _wb), w in zip(marks, marks[1:], (0.085, 0.07, 0.06)):
                p.beam(at(i, a), at(i, b), w, w, m, up=(1, 1, 0))
            # The splayed legs' own bracing: a second leg up to the middle of each face.
            mid = tuple((q + r) / 2 for q, r in zip(at(i, 0.95), at(i + 1, 0.95)))
            for k in (i, i + 1):
                p.beam(at(k, 0.12), mid, 0.045, 0.045, m)
                p.beam(mid, at(k, knee), 0.04, 0.04, m)
            p.beam(at(i, knee), at(i + 1, knee), 0.055, 0.055, m)
        levels = [knee + (waist - knee) * t / 3 for t in range(4)] + [waist + (neck - waist) * t / 5 for t in range(1, 6)]
        for k, (a, b) in enumerate(zip(levels, levels[1:])):
            for i in range(4):
                p.beam(at(i, b), at(i + 1, b), 0.035, 0.035, m)
                if k < 3:
                    p.beam(at(i, a), at(i + 1, b), 0.035, 0.03, m)
                    p.beam(at(i + 1, a), at(i, b), 0.035, 0.03, m)
                else:  # chevrons, as drawn
                    mid = tuple((q + r) / 2 for q, r in zip(at(i, b), at(i + 1, b)))
                    p.beam(at(i, a), mid, 0.032, 0.03, m)
                    p.beam(at(i + 1, a), mid, 0.032, 0.03, m)
        for k in range(6):  # ladder hoops up the west side
            z = 1.0 + 0.42 * k
            x = -half(z)
            line(p, [(x + 0.02, -0.07, z), (x - 0.13, -0.07, z), (x - 0.13, 0.07, z), (x + 0.02, 0.07, z)], 0.014, m, segs=4)
        p.box((0, 0, neck + 0.02), (0.34, 0.32, 0.07), m, bevel=0.015)
        p.cyl((-0.3, -0.08, neck + 0.12), 0.07, 0.3, "pole_ceramic", segs=10, axis="X")
        # The goblet: two lattice arms out and up to the truss's ends.
        wide = 0.92
        for s in (-1, 1):
            for y in (-0.11, 0.11):
                outer = [(s * 0.13, y, neck), (s * 0.78, y, neck + 0.62), (s * wide, y, neck + 0.95), (s * (wide - 0.03), y * 0.8, truss)]
                inner = [(s * 0.05, y, neck + 0.18), (s * 0.62, y, neck + 0.78), (s * (wide - 0.16), y, neck + 1.05), (s * (wide - 0.14), y * 0.8, truss - 0.1)]
                for q in (outer, inner):
                    for a, b in zip(q, q[1:]):
                        p.beam(a, b, 0.05, 0.05, m, up=(0, 1, 0))
                for a, b in zip(outer[1:], inner[:-1]):
                    p.beam(a, b, 0.03, 0.03, m, up=(0, 1, 0))
                for a, b in zip(outer[1:3], inner[1:3]):
                    p.beam(a, b, 0.03, 0.03, m, up=(0, 1, 0))
            for q in ((0.45, neck + 0.31), (0.78, neck + 0.62), (wide, neck + 0.95), (wide - 0.02, neck + 1.3)):
                p.beam((s * q[0], -0.11, q[1]), (s * q[0], 0.11, q[1]), 0.035, 0.035, m)
        # The truss across.
        for y in (-0.09, 0.09):
            for z in (truss, truss + 0.17):
                p.beam((-wide - 0.03, y, z), (wide + 0.03, y, z), 0.045, 0.045, m)
            n = 12
            for i in range(n):
                a, b = -wide + 2 * wide * i / n, -wide + 2 * wide * (i + 1) / n
                za, zb = (truss, truss + 0.17) if i % 2 else (truss + 0.17, truss)
                p.beam((a, y, za), (b, y, zb), 0.026, 0.022, m, up=(0, 1, 0))
        p.box((0, 0, truss + 0.2), (2 * wide + 0.06, 0.23, 0.025), "rig_brass")
        for x in (-0.6, 0.0, 0.6):  # insulators under it, a chrome ball over each
            insulator(p, x, 0, hang - 0.02 if x == 0 else hang + 0.02, truss + 0.02, 0.085)
            p.sphere((x, 0, hang - 0.02), 0.05, "pole_chrome", segs=8, rings=5)
            p.cyl((x, 0, truss + 0.24), 0.085, 0.08, "rig_brass", segs=12)
            p.sphere((x, 0, top - 0.125), 0.125, "pole_chrome", segs=14, rings=8)
            line(p, curve([(x, 0, hang - 0.05), (x * 0.75, -0.02, hang - 0.42), (x * 0.3, -0.04, neck + 0.35), (0, -0.03, neck + 0.05)], 4),
                 0.018, "rig_black", segs=5)
        return p
