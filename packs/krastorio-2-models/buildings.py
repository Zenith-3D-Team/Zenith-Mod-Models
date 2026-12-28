"""Original machinery. All dimensions are tiles, z up and south toward -y."""
from math import cos, sin, pi, tau

import numpy as np

import common as c
import shapes as s
from shapes import groove, near, dots

UP = (0, 0, 1)
EAST = (1, 0, 0)
SOUTH = (0, -1, 0)
SIGNS = (-1, 1)


def rounded(x, y, w, d, r, z, n=4):
    return [(x + i*(w/2-r) + r*cos(a), y + j*(d/2-r) + r*sin(a), z)
            for k, (i, j) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1)))
            for a in np.linspace(k*pi/2, (k+1)*pi/2, n+1)]


def disk(x, y, r, z, n, offset=0):
    return [(x + r*cos(a), y + r*sin(a), z) for a in (offset + k*tau/n for k in range(n))]


def turn(p, x, y, profile, materials, n=20, top=True):
    """Turned profile, leaving the buried foot open."""
    s._rings(p, [disk(x, y, r, z, n) for r, z in profile], materials, False, top)


def fastener(p, x, y, z, r=.04, mat="bolt", h=.025):
    turn(p, x, y, [(r, z), (.87*r, z+h)], mat, 6)


def deck_skin(x, y, z, nx, ny, nz):
    # A flush painted stripe follows the rounded edge, including the corners.
    a, b = abs(x), abs(y)
    inset = .36 - np.hypot(np.maximum(a-.89, 0), np.maximum(b-.89, 0))
    band = c.ramp(inset, .045, .055) * c.ramp(inset, .125, .115)
    colour = c.rgb("rim") + c.ramp(inset, .108, .12)[:, None] * (c.rgb("steel")-c.rgb("rim"))
    colour += band[:, None] * (c.rgb("yellow")-colour)
    # Two rows of three countersunk sockets at each corner.
    dx = np.minimum(abs(a-.875), abs(abs(a-.875)-.14))
    holes = np.hypot(dx, abs(b-.924)-.071)
    lip = groove(holes-.053, .017)
    grain = c.noise(x*27, y*13, z)
    return {"colour": colour, "tone": 1+.21*(grain-.5),
            "dark": .95*c.ramp(holes, .05, .029),
            "lift": .004*lip-.024*c.ramp(holes, .053, .016)+.002*(grain-.5)}


def wind_band(x, y, z, nx, ny, nz):
    # Large worn patches break up into chips at the boundary with bare steel.
    grain = c.noise(x, y, z, 26)
    wear = .46*c.noise(x, y, z, 4) + .32*c.noise(x+3, y, z, 12) + .22*grain
    chip = c.ramp(wear, .489, .511)
    colour = c.rgb("yellow") + chip[:, None]*(c.rgb("iron")-c.rgb("yellow"))
    return {"colour": colour, "tone": 1+.29*(grain-.5), "lift": -.004*chip,
            "rust": .42*chip*c.ramp(grain, .49, .66)}


def wind_width(t):
    return .013 + .4745*np.maximum(np.sin(pi*t), 0)**.79


SAIL, SAIL_RUST = np.array([114, 112, 108])/255, np.array([163, 103, 47])/255


def sail_skin(x, y, z, nx, ny, nz):
    # Unroll the helix to brush along the length of the sheet. Old steel: grey
    # with soft clouds, orange rust that runs along the sheet, most of it near
    # the margins, and a rubbed bright line along the edge. Pale and even, a
    # sail in the shade looks like a flat sheet of paper.
    t = np.clip((z-.55)/3.05, 0, 1)
    phase = near(np.arctan2(y, x)-tau*t/3, tau/3, -.38)
    u = np.hypot(x, y)*np.sin(phase)
    margin = wind_width(t)-abs(u)
    brush = c.noise(u*39, z*2, x+y)
    grain = c.noise(x, y, z, 21)
    blot = c.noise(x, y, z, 2.6)
    cloud = c.noise(x+5, y, z, 7)
    streak = c.noise(u*11, z*.9, phase)
    bloom = .52*c.noise(u*6.5, z*1.7, phase+4)+.32*c.noise(x, y, z, 9)+.16*grain
    rust = c.ramp(bloom+.1*c.ramp(margin, .22, .02), .605, .655)
    rub = c.ramp(margin, .03, .008)*c.ramp(cloud, .38, .54)
    colour = SAIL+(.88*rust*(1-rub))[:, None]*(SAIL_RUST-SAIL)
    return {"colour": colour,
            "tone": (1+.62*(blot-.5)+.4*(cloud-.5)+.3*(streak-.5)+.24*(brush-.5)+.3*(grain-.5))*(1+.6*rub),
            "dark": .2*c.ramp(streak, .56, .74), "rust": .2*rust*c.ramp(grain, .5, .66),
            "lift": .0015*(brush-.5)-.002*rust}


def wind_item_skin(skin):
    def scaled(x, y, z, nx, ny, nz):
        k = 2.5/.29
        result = skin(x*k, y*k, z*k, nx, ny, nz)
        result["lift"] /= k
        return result
    return scaled


PALETTE = {"wind_plate": "74716c", "wind_sheet": "72706c", "wind_hem": "a09b94",
           "wind_band": "bf961d", "wind_mini": "74716c", "wind_mini_sheet": "72706c"}
SKINS = {"wind_plate": deck_skin, "wind_sheet": sail_skin, "wind_band": wind_band,
         "wind_mini": wind_item_skin(deck_skin), "wind_mini_sheet": wind_item_skin(sail_skin)}
MODELS, FAMILIES, COPIES = {}, {}, {}


def wind_sections(index, spans, steps):
    """Roll a cupped sheet around the mast, offsetting both faces perpendicular
    to the local curve so the curled edges keep their thickness."""
    sections = []
    for t in np.linspace(0, 1, spans+1):
        a = (index+t)*tau/3-.38
        r = 1+.093*sin(pi*t)
        tilt = .38-.76*t
        half = wind_width(t)
        section = []
        for sign in (1, -1):
            for u in np.linspace(-sign*half, sign*half, steps+1):
                slope = tilt-1.8*u
                dr = sign*.022/np.sqrt(1+slope*slope)
                radial = r + tilt*u - .9*u*u + dr
                d = u - dr*slope
                section.append((radial*cos(a)-d*sin(a), radial*sin(a)+d*cos(a), .55+t*3.05))
        sections.append(section)
    return sections


def turbine():
    p, rotor = s.kit.Part(), s.kit.Part("anim_spin_rotor", (0, 0, .43))
    rows = [rounded(0, 0, w, w, r, h, 5) for w, r, h in
            [(2.42, .32, 0), (2.5, .36, .038), (2.5, .36, .133), (2.46, .34, .16)]]
    hole = [(*(.99*s.unit([x, y])), .16) for x, y, _ in rows[-1]]
    s._rings(p, rows+[hole], ["rim", "casting", "rim", "wind_plate"], False, False)
    turn(p, 0, 0, [(1.025, .158), (1.025, .222), (.955, .32), (.875, .32),
                   (.875, .376), (.55, .376), (.55, .226)],
         ["casting", "iron", "pipe", "casting", "wind_band", "pit"], 32)
    # Planet wheels, with a bearing pin and a dark recess around each pin.
    for i in range(6):
        a = (i+.5)*tau/6
        x, y = .378*cos(a), .378*sin(a)
        gear = [(x + r*cos(t), y + r*sin(t))
                for j in range(6) for f, r in ((0, .109), (.12, .146), (.49, .146), (.61, .109))
                for t in [(j+f)*tau/6+a]]
        s._rings(p, [[(u, v, z) for u, v in gear] for z in (.225, .312)],
                 "iron", False, True)
        turn(p, x, y, [(.071, .311), (.047, .323), (.039, .348)], ["rim", "bolt"], 6)
    turn(p, 0, 0, [(.224, .225), (.224, .341), (.215, .384), (.21, .425)],
         ["casting", "pipe", "rim"], 14)
    turn(rotor, 0, 0, [(.205, .43), (.205, .49), (.145, .55), (.115, 3.16),
                       (.155, 3.2), (.155, 3.27), (.125, 3.30)],
         ["iron", "steel", "pipe", "iron", "yellow", "yellow"], 14)
    fastener(rotor, 0, 0, 3.299, .083, "yellow", .053)
    for z in (1.3, 3.0):
        turn(rotor, 0, 0, [(.172, z-.19), (.185, z-.16), (.185, z-.03), (.16, z)],
             ["steel", "casting", "steel"], 12)
    for i in range(3):
        angle = i*tau/3-.38
        sections = wind_sections(i, 15, 4)
        vs = [[rotor.bm.verts.new(pt) for pt in row] for row in sections]
        for first, second in zip(vs, vs[1:]):
            for k in range(10):
                j = (k+1) % 10
                face = rotor.bm.faces.new([first[k], first[j], second[j], second[k]])
                face.material_index = rotor._mat_index("wind_hem" if k in (4, 9) else "wind_sheet")
        for end in (vs[0][::-1], vs[-1]):
            rotor.bm.faces.new(end).material_index = rotor._mat_index("wind_hem")
        for z in (1.3, 3.0):
            t = (z-.55)/3.05
            a = angle+t*tau/3
            direction = np.array([cos(a), sin(a), 0.])
            end = direction*(1+.093*sin(pi*t)) + [0, 0, z]
            start = direction*.14 + [0, 0, z-.11]
            rotor.beam(start, end, .104, .083, "steel")
            rotor.tube(end-.125*direction, end+.056*direction, .082, "iron", 7)
            rotor.tube(end+.05*direction, end+.08*direction, .056, "bolt", 6)
    return [p, rotor]


MODELS["kr-wind-turbine"] = turbine, 512

# Shredder -------------------------------------------------------------------

def crusher_frame(x, y, z, nx, ny, nz):
    out = c.worn("yellow", .66)(x, y, z, nx, ny, nz)
    a, b = abs(x+1.45), abs(y-.30)
    side = a > 1.01
    u = np.where(side, b, a)
    v = np.where(side, a-1.25, b-2.275)
    cut = near(u, 1.28, .64)
    joint = groove(cut, .027)*(u < np.where(side, 2.05, .97))
    bolts = dots(abs(cut)-.097, abs(v)-.086, .053)*(nz > .8)
    out.update(lift=out["lift"]-.023*joint+.022*bolts, bare=.9*bolts,
               dark=out["dark"]+.84*joint+.25*groove(v, .24)*groove(cut, .095))
    return out


def comb_skin(x, y, z, nx, ny, nz):
    root = np.abs(x+1.45)
    patina = c.bare("bright", .35)(x, y, z, nx, ny, nz)
    patina["rust"] += .7*c.ramp(root, .78, .96)*c.ramp(c.noise(x, y, z, 14), .33, .62)
    patina["white"] = .31*c.ramp(root, .64, .55)
    return patina


def hazard(x, y, z, nx, ny, nz):
    out = c.worn("yellow", .47)(x, y, z, nx, ny, nz)
    out["dark"] += .96*(near(x-.72*z, .37) > 0)
    return out


def rusty_edge(x, y, z, nx, ny, nz):
    out = c.bare("rim", .55)(x, y, z, nx, ny, nz)
    edge = groove(z-.785, .064) + groove(z-.15, .09)
    wear = c.noise(x, y, z, 4)
    out["rust"] += edge*c.ramp(wear, .27, .57)
    out["bare"] = .57*edge*c.ramp(wear, .53, .67)
    return out


PALETTE.update(crush_frame="c69c26", crush_jacket="878582", crush_stripe="d6ab36",
               crush_tray="302e2b", crush_rust="704634", crush_tooth="83817c",
               crush_disc="1d1c1b", crush_comb="a5a29a",
               crush_hose="44714b")
SKINS.update(crush_frame=crusher_frame, crush_jacket=c.bare("steel", .13), crush_stripe=hazard,
             crush_tray=rusty_edge, crush_rust=c.bare("iron", .84),
             crush_tooth=c.bare("bright", .21), crush_comb=comb_skin, crush_disc=c.bare("rim", .064))


def jacket(p, y):
    # Roll a pair of stiffening bands into the jacket. Each row of louvres
    # sits on one flat of the sleeve, with an actual turned-up leading edge.
    s.lathe(p, (.45, y, .81), EAST,
            [(.256, 0), (.344, .07), (.375, .178), (.375, .32),
             (.348, .35), (.385/cos(pi/16), .388), (.385/cos(pi/16), .456), (.348, .476),
             (.348, 1.824), (.385/cos(pi/16), 1.844), (.385/cos(pi/16), 1.912), (.348, 1.95),
             (.375, 1.98), (.375, 2.12), (.344, 2.23), (.256, 2.3)],
            ["yellow_deep", "yellow", "yellow", "rim", "steel", "pipe", "iron",
             "crush_jacket", "iron", "pipe", "steel", "rim", "yellow", "yellow", "yellow_deep"],
            16, start=pi/16)
    for angle in (pi/2, 3*pi/4):
        normal = np.array([0, cos(angle), sin(angle)])
        tangent = np.array([0, sin(angle), -cos(angle)])
        for j in range(4):
            centre = np.array([1.06+.36*j, y, .81]) + normal*(.348*cos(pi/16))
            # Folded lip, dark throat and a narrow exposed rim.
            def slot(w, d, h):
                return [centre+[u, 0, 0]+v*tangent+normal*(h+.127*v)
                        for u, v in ((-w, -d), (w, -d), (w, d), (-w, d))]
            s._rings(p, [slot(.139, .055, -.008), slot(.122, .04, .019), slot(.117, .033, .007)],
                     ["steel", "pit"], False, True)
    for x in (.67, 2.53):
        p.box((x, y, .445), (.29, .59, .4), "casting", .055)
    for x in (.4, 2.8):
        p.cyl((x, y, .81), .18, .154, "iron", 8, "X")


def shredder(p):
    rows = [rounded(-1.45, .3, w, d, r, z, 4) for w, d, r, z in (
        (2.85, 4.9, .48, .246), (3., 5., .52, .41), (3., 5., .52, 1.17),
        (2.88, 4.88, .46, 1.25), (2.25, 4.35, .27, 1.25),
        (2.15, 4.25, .21, 1.19), (2.15, 4.25, .21, 1.105),
        (1.93, 4.08, .13, 1.105), (1.85, 4., .027, 1.04), (1.85, 4., .027, .254))]
    s._rings(p, rows, ["casting", "crush_frame", "yellow", "crush_frame", "yellow_deep",
                        "rim", "crush_rust", "pipe", "crush_rust"], False, False)
    for sign in SIGNS:
        for v in (-1.92, -.64, .64, 1.92):
            for offset in (-.093, .093):
                fastener(p, -1.45+sign*1.247, .30+v+offset, 1.249, .047, "iron", .034)
        for u in (-.64, .64):
            for offset in (-.093, .093):
                fastener(p, -1.45+u+offset, .3+sign*2.29, 1.249, .047, "iron", .034)
    p.slab(-2.48, -1.77, .249, -.43, 2.38, .255, "pit")
    for y in (-2.604, 3.023):
        # The northern roller sits above the frame's rounded end, against its return.
        for x in (-2.34, -.56):
            p.box((x, y, .64), (.23, .54, .79), "crush_rust", .05)
            fastener(p, x, y, 1.033, .074)
        p.cyl((-1.45, y, .82), .248, 1.72, "rim", 12, "X")
        for k in range(10):
            p.box((-1.45, 0, .261), (1.53, .082, .055), "iron",
                  matrix=s.kit.T(0, y, .82) @ s.kit.R("X", 360*k/10))
    for y in (-2.61, 2.94):
        for x in (-2.82, .055):
            for sign in SIGNS:
                u = x+sign*.136
                v = y if x<0 else (-2.56 if y<0 else 2.48)
                if x > 0 and y > 0:
                    # The intake occupies this corner. Put its caps on the return.
                    u, v = .238, 2.38 + sign*.14
                turn(p, u, v, [(.122, .247), (.133, .876), (.132, .944), (.098, .944), (.087, .99)],
                     ["casting", "yellow", "yellow", "bright"], 10)
    cutters = []
    for i, x in enumerate((-1.92, -1.02)):
        q = s.kit.Part("anim_spin_shaft_" + "we"[i], (x, .3, .837))
        q.cyl((x, .3, .837), .153, 3.984, "crush_disc", 12, "Y")
        # The pair of mirrored profiles form a three-hook shear. Only the
        # short ground face at the end of each hook exposes grey steel.
        for k in range(10):
            y = -1.6+.4*k+.2*i
            points, mats = [], []
            for t in range(3):
                for f, r in ((0, .306), (.19, .309), (.33, .334), (.479, .394),
                             (.614, .439), (.697, .43), (.61, .342), (.681, .31)):
                    a = (t+f)*tau/3 + k*.173 + .46
                    points.append((x+(1-2*i)*r*cos(a), .837-r*sin(a)))
                    mats.append("crush_tooth" if f == .614 else "crush_disc")
            if i:
                points.reverse()
                mats = mats[-2::-1]+mats[-1:]
            rings = [[(u, v, z) for u, z in points] for v in (y-.058, y+.058)]
            vs = [[q.bm.verts.new(pt) for pt in row] for row in rings]
            for j, mat in enumerate(mats):
                b = (j+1) % len(points)
                face = q.bm.faces.new([vs[0][j], vs[0][b], vs[1][b], vs[1][j]])
                face.material_index = q._mat_index(mat)
            for row in (vs[0][::-1], vs[1]):
                q.bm.faces.new(row).material_index = q._mat_index("crush_disc")
        # A finger in each inter-disc gap, sweeping down from the outboard
        # collar. The nose overhangs the spindle, entirely above its envelope.
        outside = 2*i-1
        for k in range(9):
            y = -1.4+.4*k+.2*i
            def finger(d, half, z, rise):
                return [(x+outside*d, y+outside*u, z+h) for u, h in
                        ((-half, 0), (half, 0), (half, rise), (-half, rise))]
            s._rings(p, [finger(.103, .074, 1.007, .052), finger(.175, .092, 1.017, .084),
                         finger(.405, .107, 1.079, .095), finger(.641, .112, 1.056, .122)],
                     "crush_comb", True, False)
        cutters.append(q)
    return cutters


def cooler(p, i):
    x, y = 2.6, (-1.3, -2.15)[i]
    # A clipped flat on each shroud makes a single paired fan housing.
    rings = [[(u, max(-1.722, v) if not i else min(-1.728, v), z)
              for u, v, z in disk(x, y, r, z, 20)]
             for r, z in ((.469, .247), (.48, .797), (.5, .835), (.5, .949),
                          (.47, .989), (.413, .989), (.398, .947), (.398, .696))]
    s._rings(p, rings, ["rim", "casting", "yellow_deep", "yellow", "yellow", "steel", "rim"],
             False, True)
    q = s.kit.Part("anim_spin_fan"+(".001" if i else ""), (x, y, .842))
    for k in range(7):
        a = k*tau/7
        blade = [(x+r*cos(a+t), y+r*sin(a+t)) for r, t in
                 ((.068, .02), (.366, .25), (.382, .63), (.28, .67), (.074, .40))]
        q.prism(blade, .798, .884, "iron")
    turn(q, x, y, [(.105, .705), (.14, .856), (.127, .93), (.079, .93), (.066, .977)],
         ["casting", "yellow", "yellow", "bright"], 12)
    return q


def crusher_tray(p):
    s._rings(p, [rounded(0, 0, w, w, r, z, 5) for w, r, z in (
        (6.76, .38, 0), (6.9, .45, .065), (6.9, .45, .701), (6.88, .44, .754),
        (6.823, .412, .789), (6.753, .377, .8), (6.629, .33, .8),
        (6.555, .293, .789), (6.495, .263, .754), (6.47, .25, .701), (6.47, .25, .25))],
        ["iron"] + ["crush_tray"]*8 + ["rim"], False, True)
    p.box((0, -3.457, .143), (5.97, .025, .167), "crush_stripe")
    for a in (0, 90, 180, 270):
        m = s.kit.R("Z", a)
        for k in (-2.36, -1.035, 1.035, 2.36):
            p.box((k, -3.451, .488), (1.245, .032, .393), "iron", matrix=m)
            p.box((k, -3.466, .488), (1.15, .021, .284), "rim", matrix=m)
            p.box((k, -3.477, .488), (1.04, .012, .19), "casting", matrix=m)
        if a in (90, 270):
            p.box((0, -3.45, .46), (.422, .093, .542), "crush_rust", .035, matrix=m)
            p.box((0, -3.482, .55), (.29, .074, .355), "pipe", matrix=m)
            p.box((0, -3.514, .55), (.163, .03, .178), "rim", matrix=m)
    for x in (-.283, .283):
        p.box((x, -3.47, .503), (.06, .055, .519), "pipe")
    for k in range(5):
        p.box((0, -3.471, .289+.097*k), (.55, .048, .046), "iron")
    p.slab(3.105, -3.385, .17, 3.427, -3., 1.075, "pipe", .043)
    p.slab(3.15, -3.413, .61, 3.384, -3.35, 1.041, "rim")
    for x, z, mat in ((3.25, .97, "red"), (3.31, .71, "green")):
        s.lathe(p, (x, -3.41, z), SOUTH, [(.072, 0), (.071, .057), (.042, .057), (.038, .09)],
                [mat, mat, "bolt"], 8)


def crusher():
    p = s.kit.Part()
    crusher_tray(p)
    cutters = shredder(p)
    fans = [cooler(p, i) for i in (0, 1)]
    # Supply rail, four pressure vessels with a bypass and shutoff between each.
    xs = (-.15, .8, 1.75, 2.65)
    for x in xs:
        turn(p, x, 3.047, [(.316, .242), (.316, 1.02), (.354, 1.068), (.354, 1.155),
                           (.30, 1.198), (.249, 1.198), (.219, 1.22)],
             ["casting", "iron", "pipe", "iron", "rim", "casting"], 12)
        for a in np.arange(6)*tau/6:
            fastener(p, x+.277*cos(a), 3.047+.277*sin(a), 1.188, .034, "bolt", .043)
    for a, b in zip(xs, xs[1:]):
        x = (a+b)*.5
        for y in (2.94, 3.15):
            p.tube((a+.276, y, .889), (b-.276, y, .889), .083, "steel", 8, caps=False)
        p.tube((x, 2.94, .883), (x, 2.94, 1.239), .048, "pipe", 7)
        s.valve(p, (x, 2.94, 1.261), UP, .137, "red")
    for y in (1.57, .68):
        jacket(p, y)
    p.box((1.3, -.55, .635), (1.61, 1.35, .78), "yellow_deep", .09)
    p.box((1.3, -.55, 1.014), (1.53, 1.272, .098), "yellow", .04)
    for sign in SIGNS:
        p.beam((.715, -.55+sign*.471, 1.068), (1.885, -.55-sign*.471, 1.068),
               .162, .09 if sign<0 else .096, "steel", bevel=.031)
    for x in (.686, 1.914):
        for y in (-1.04, -.06):
            fastener(p, x, y, 1.083, .054, "bolt", .047)
    turn(p, 2.55, -.314, [(.308, .242), (.318, .843), (.362, .896), (.362, 1.02),
                          (.315, 1.07), (.216, 1.07), (.188, 1.11)],
         ["iron", "rim", "yellow_deep", "yellow", "yellow", "yellow_deep"], 16)
    fastener(p, 2.55, -.314, 1.109, .084)
    # Clipped pipe bundles following the perimeter and the drive casing.
    for k in range(2):
        x = -3.134+k*.117
        p.tube((x, -2.11, .577), (x, 2.666, .577), .053, "pipe", 8)
        p.tube((x, -2.11, .244), (x, -2.11, .588), .071, "iron", 8)
        p.tube((x, 2.666, .244), (x, 2.666, .588), .071, "iron", 8)
    for y in (-1.69, -.37, .97, 2.17):
        p.box((-3.075, y, .468), (.243, .094, .398), "casting")
    for k in range(3):
        x, y = .137+.122*k, -2.927+.135*k
        s.sweep(p, [(x, 2.23, .29), (x, 2.23, .623), (x, 2.14, .721),
                    (x, y+.151, .721), (x+.05, y+.045, .721), (x+.16, y, .721),
                    (2.89, y, .721), (3.015, y, .649), (3.015, y, .253)], .055, "pipe", 8)
        p.tube((.345, 2.031+.134*k, .676), (2.976, 2.031+.134*k, .676), .059, "steel", 8)
        p.tube((2.917+.121*k, -.911, .648), (2.917+.121*k, 2.904, .648), .052, "pipe", 8)
    for y in (-1.81, -.41, .43, 1.537):
        p.box((.25, y, .515), (.403, .107, .548), "iron")
    for x in (.76, 1.682, 2.43):
        p.box((x, -2.791, .53), (.109, .406, .554), "iron")
        p.box((x, 2.167, .5), (.108, .42, .52), "casting")
    for y in (-.6, .35, 1.92, 2.74):
        p.box((3.038, y, .494), (.39, .098, .483), "casting")
    p.box((1.194, -1.595, .613), (1.328, .555, .73), "rim", .04)
    for k in range(4):
        x = .747+.303*k
        p.box((x, -1.59, .983), (.21, .294, .056), "iron")
        p.tube((x, -1.59, 1), (x, -1.709, 1.243), .036, "bolt", 6)
        p.cyl((x, -1.709, 1.243), .06, .158, "red" if k == 0 else "casting", 7, "X")
        fastener(p, x, -1.382, .975)
        fastener(p, x, -1.815, .975)
    p.box((1.102, -2.232, .562), (1.019, .542, .631), "iron", .058)
    p.box((1.102, -2.232, .886), (.933, .439, .092), "pipe", .03)
    for k in range(7):
        p.box((.75+k*.074, -2.232, .937), (.036, .302, .015), "rim")
    p.box((1.392, -2.232, .943), (.151, .222, .033), "yellow")
    s.bent(p, [(1.51, -2.311, .87), (1.891, -2.351, .965), (2., -2.084, .813),
               (1.92, -1.623, .737), (1.771, -1.454, .971)], .032, "crush_hose", 6, .104)
    return [p]+cutters+fans


MODELS["kr-crusher"] = crusher, 1024

# Greenhouse -----------------------------------------------------------------

def leaf_plane(x, y, z):
    """Unroll the drooping outer leaves into the same picture as the crown."""
    spread = 1 + np.maximum(.77-z, 0)/np.maximum(np.hypot(x, y), .1)
    return x*spread, y*spread


def canopy_atlas():
    # The shared baker gives every chart the same texel density. Reserve a
    # single larger chart for this continuous bed, including the curved lip.
    # Restore the packer before it runs, even if it cannot fit the charts.
    pack = s.bake_pbr.pack_charts

    def layout(charts, atlas_size, margin_px=2.5):
        s.bake_pbr.pack_charts = pack
        crop = [ch for ch in charts if ch["rec"]["real_name"] == "dome_crop"]
        if crop:
            first = crop[0]
            x, z, south = first["rec"]["pos_m"].T
            u, v = leaf_plane(x, south, z)
            first.update(u_raw=u*3.7, v_raw=v*3.7,
                         tris=np.concatenate([ch["tris"] for ch in crop]))
            for k in ("u", "v"):
                values = first[k+"_raw"][first["tris"]]
                first[k+"0"], first[k+"1"] = float(values.min()), float(values.max())
            charts[:] = [ch for ch in charts if ch is first or ch["rec"]["real_name"] != "dome_crop"]
        return pack(charts, atlas_size, margin_px)

    s.bake_pbr.pack_charts = layout


LEAVES = np.random.default_rng(3082).random((96, 96, 7))


def canopy(x, y, z, nx, ny, nz):
    """Overlapping pointed ovals. Each blade casts a narrow shadow on the one below."""
    u, v = leaf_plane(x, y, z)
    pitch = .094
    ix, iy = np.floor(u/pitch).astype(int), np.floor(v/pitch).astype(int)
    gap, mid, sun, lime = np.array([[35, 53, 15], [75, 106, 26], [107, 138, 34], [138, 154, 52]])/255.
    level = np.full_like(x, -1.)
    light = np.zeros_like(x)
    lift = np.zeros_like(x)
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            rx, ry, angle, size, width, hue, height = LEAVES[(ix+i)%96, (iy+j)%96].T
            dx = u-pitch*(ix+i+.17+.66*rx)
            dy = v-pitch*(iy+j+.17+.66*ry)
            cs, sn = np.cos(angle*tau), np.sin(angle*tau)
            a = (cs*dx+sn*dy)/(.070+.030*size)
            b = (-sn*dx+cs*dy)/(.043+.017*width) + .14*a*a
            edge = (1.-a*a)*(1.+.13*a)-abs(b)
            above = (edge > -.15) & (height > level)
            blade = c.ramp(edge, -.025, .21)
            rib = (1.-np.minimum(abs(b), 1.))**2
            value = blade*(.42+.47*hue+.23*rib+.105*b+.24*(hue>.91))
            light = np.where(above, value, light)
            lift = np.where(above, blade*(.0035+.0025*rib+.002*height), lift)
            level = np.where(above, height, level)
    light *= (.83+.17*c.ramp(z, .32, .97))*(.82+.36*c.noise(x, y, z, 1.45))
    col = gap+(mid-gap)*c.ramp(light, .02, .65)[:, None]
    col += (sun-mid)*c.ramp(light, .65, 1.07)[:, None]
    col += (lime-sun)*c.ramp(light, 1.07, 1.33)[:, None]
    return {"colour": col, "lift": lift, "ao": .83+.17*c.ramp(light, 0, .4)}


def oxidised_strut(x, y, z, nx, ny, nz):
    paint = c.bare("steel", .12)(x, y, z, nx, ny, nz)
    oxide = c.ramp(.68*c.noise(x, y, z, 3.1)+.32*c.noise(x, y, z, 13), .527, .588)
    paint["colour"] = (np.array([125, 119, 109])+oxide[:, None]*[13, -40, -69])/255
    paint["lift"] -= .003*oxide
    return paint


def soil_skin(x, y, z, nx, ny, nz):
    crumb = .42*c.noise(x, y, z, 8)+.58*c.noise(x, y, z, 23)
    grain = c.ramp(crumb, .31, .69)
    return {"colour": (np.array([47, 34, 24])+grain[:, None]*[27, 19, 12])/255,
            "lift": .022*grain, "ao": .83+.17*grain}


def weathered_cast(x, y, z, nx, ny, nz):
    # Rust gathers below horizontal pipes, by their clamps, and at lid seams.
    grain = c.noise(x, y, z, 34)
    north = y > 0
    band = np.where(north, np.minimum(abs(x+.61), abs(x+2.437)),
                    np.minimum(abs(x-.58), abs(x-1.765)))
    joint = np.minimum(band, abs(np.maximum(abs(x), abs(y))-3.403))
    pipe = np.maximum(c.ramp(nz, -.16, -.86), c.ramp(joint, .11, .042))
    tank = np.hypot(x-2.776, y-2.59)
    drum = np.minimum(np.hypot(x+3.11, y+1.82), np.hypot(x+2.075, y+2.768))
    seam = np.where(z>1, np.minimum(abs(tank-.742), abs(tank-.245)), abs(drum-.383))
    wet = np.where(z>.78, c.ramp(seam, .064, .012), np.maximum(pipe, c.ramp(z, .22, .06)))
    oxide = wet*c.ramp(.55*grain+.45*c.noise(x, y, z, 7), .47, .62)
    col = np.array([125, 117, 109])*(1+.22*(grain-.5))[:, None]
    return {"colour": (col+oxide[:, None]*[9, -42, -70])/255, "lift": .003*grain-.002*oxide}


PALETTE.update(dome_glass=("454c47", .78, .03), dome_strut="7d776d", dome_soil="4a3524",
               dome_flange="914831", dome_enamel="7d756d", dome_lid="7d756d",
               dome_lamp=("bcae8e", .8, .08, "ffcf81", 1.3),
               dome_crop=("4b6a1a", .96, 0), dome_leaf=("6b8a22", .93, 0),
               dome_shade=("4b6a1a", .95, 0), dome_tip=("8a9a34", .93, 0))
SKINS.update(dome_soil=soil_skin, dome_strut=oxidised_strut,
             dome_lid=weathered_cast, dome_enamel=weathered_cast,
             dome_flange=c.bare("iron", .75), dome_crop=canopy)


def earth(p, edge):
    # Subdivide the exact twelve-sided lip, then break up both inner contours.
    # The central hole lies completely under the plants.
    rng = np.random.default_rng(619)
    outer = [tuple(np.add(a, (np.subtract(b, a)*i/6))) for a, b in zip(edge, edge[1:]+edge[:1])
             for i in range(6)]
    rings = [outer]
    for radius in (2.52, 2.32, 1.93):
        row = []
        for x, y, _ in outer:
            a = np.arctan2(y, x)+rng.uniform(-.025, .025)
            r = radius+rng.uniform(-.067, .067)
            row.append((r*cos(a), r*sin(a), rng.uniform(.249, .299)))
        rings.append(row)
    s._rings(p, rings, "dome_soil", False, False)


def geodesic(p):
    s.kit.ALPHA["dome_glass"] = .05
    # Sizes here are apothems. The twelve-sided casting is 5.90 across flats.
    base = [disk(0, 0, r/cos(pi/12), h, 12, pi/12) for r, h in (
        (2.897, 0), (2.95, .058), (2.95, .205), (2.916, .306),
        (2.751, .306), (2.698, .25))]
    s._rings(p, base, ["iron", "rim", "casting", "iron", "rim"], False, False)
    earth(p, base[-1])
    # One shared graph for the continuous glazing, hexagonal struts and boss plates.
    points = (disk(0, 0, 2.981, .242, 12, pi/12)+disk(0, 0, 2.539, 1.464, 12)
              + disk(0, 0, 1.47, 2.282, 6, pi/12)+[(0, 0, 2.601)])
    faces = []
    for i in range(12):
        j = (i+1) % 12
        faces += [(i, j, j+12), (i, j+12, i+12)]
    for i in range(6):
        a, b, d = 12+2*i, 13+2*i, 12+(2*i+2)%12
        k, l = 24+i, 24+(i+1)%6
        faces += [(a, b, k), (b, d, k), (d, l, k), (k, l, 30)]
    edges = sorted({tuple(sorted((a, b))) for f in faces for a, b in zip(f, f[1:]+f[:1])})
    points = np.array(points)
    normal = [s.unit(q-[0, 0, .24]) for q in points]
    glass = [p.bm.verts.new(q-.016*n) for q, n in zip(points, normal)]
    for face in faces:
        p.bm.faces.new([glass[i] for i in face]).material_index = p._mat_index("dome_glass")
    p.bm.faces.new(glass[:12][::-1]).material_index = p._mat_index("dome_glass")
    for i, j in edges:
        a, b = points[i], points[j]
        p.tube(a, b, .071, "dome_strut", 6, caps=False)
        if 12 <= i < 24 and j < 24 and i%2 == 0:
            # Offset the tube inward and downward. Each end beds in a bracket.
            delta = (normal[i]+normal[j])*.058 + [0, 0, .043]
            u, v = a*.86+b*.14, a*.14+b*.86
            p.tube(u-delta, v-delta, .043, "dome_lamp", 6, caps=False)
            for q in (u, v):
                p.tube(q, q-delta*1.13, .049, "iron", 5, caps=False)
    for i, (q, n) in enumerate(zip(points, normal)):
        u, v, _ = s.frame(n)
        rim = [cos(a)*u+sin(a)*v for a in np.arange(6)*tau/6]
        s._rings(p, [[q+n*z+d*r for d in rim] for r, z in
                     ((.131, -.055), (.12, .079), (.067, .079), (.059, .119))],
                 ["iron", "iron", "bolt"], False, True)


def beds():
    # One continuous planting. Broad swells merge into a common crown, with a
    # steeper, rolled edge that disappears into the soil below the leaves.
    leaves = s.kit.Part("canopy")
    leaves.sharp_angle = 118
    rng = np.random.default_rng(272)
    n = 80
    rows = [[] for _ in range(13)]
    for i in range(n):
        a = i*tau/n
        radius = 2.17+.068*sin(5*a)+.037*cos(9*a)+.025*sin(13*a)
        frill = .038*sin(7*a)+.023*cos(13*a+.2)
        for row, (dr, h) in zip(rows, ((.078, .194), (.121, .51), (.082, .694))):
            row.append(((radius+dr)*cos(a), (radius+dr)*sin(a), h+frill*(h>.2)))
        for j, row in enumerate(rows[3:]):
            f = (10-j)/10
            t = a+.061*sin(j*1.2)
            r = f*(2.17+f*(radius-2.17))
            x, y = r*cos(t), r*sin(t)
            swell = (.073*sin(3.6*x+.4)*cos(3.35*y)+.031*sin(4*x+4.8*y)
                     +.022*cos(7*y-3*x)+.012*sin(8*x+5*y))
            h = 1.213-.371*f*f + swell*(1-f**5)+frill*f**5
            row.append((x, y, h))
    rows.append([(0., 0., 1.338)])
    s._rings(leaves, rows, "dome_crop", False, False)
    # A folded blade at each shoulder vertex. The base is buried, the midrib
    # almost horizontal, and the tip bends out over the neighbouring slope.
    for i, q in enumerate(rows[3]):
        a = i*tau/n+rng.uniform(-.44, .44)
        u = np.array([cos(a), sin(a), 0.])
        w = np.array([-sin(a), cos(a), 0.])
        root = q-.045*u-[0, 0, .036]
        tip = q+rng.uniform(.15, .20)*u+[0, 0, rng.uniform(-.072, .009)]
        ridge = q+.053*u+[0, 0, .017]
        flank = q+.064*u-[0, 0, .002]
        half = rng.uniform(.049, .074)*w
        edge = [root, flank-half, tip, flank+half]
        paint = rng.choice(["dome_shade", "dome_leaf", "dome_shade", "dome_leaf", "dome_tip"])
        s._rings(leaves, [edge, [ridge]], str(paint), True, False)
    return leaves


def irrigation(p):
    for side, x, y in (("N", 0, 3.5), ("S", 0, -3.5), ("W", -3.5, 0), ("E", 3.5, 0)):
        s.port(p, side, x, y, body="dome_enamel", rim="iron", bolt="bolt",
               length=.553 if x else .221)
        if x:
            # Cast sockets carry the dome out to the two side flanges.
            s.lathe(p, (np.sign(x)*2.76, 0, .42), (np.sign(x), 0, 0),
                    [(.37, 0), (.344, .207), (.269, .346), (.25, .615)],
                    ["casting", "iron", "dome_enamel"], 12)
    s.sweep(p, [(0, 3.368, .42), (-.052, 3.261, .42), (-.152, 3.206, .42),
                (-.27, 3.2, .42), (-2.72, 3.2, .42), (-2.885, 3.156, .42),
                (-3.006, 3.035, .42), (-3.05, 2.87, .42), (-3.05, 1.94, .42),
                (-3.05, 1.77, .374), (-3.05, 1.646, .25), (-3.05, 1.6, .08),
                (-3.05, 1.6, 0)], .214, "dome_enamel", 9, False)
    s.sweep(p, [(0, -3.368, .42), (.052, -3.261, .42), (.152, -3.206, .42), (.27, -3.2, .42),
                (1.96, -3.2, .42), (2.13, -3.2, .374), (2.254, -3.2, .25),
                (2.3, -3.2, .08), (2.3, -3.2, 0)], .214, "dome_enamel", 9, False)
    for x, y in ((-.61, 3.2), (-2.437, 3.2), (.58, -3.2), (1.765, -3.2)):
        p.cyl((x, y, .42), .246, .088, "pipe", 10, "X", caps=True)
        p.box((x, y, .118), (.188, .379, .236), "iron")
    for x, y in ((-3.05, 1.6), (2.3, -3.2)):
        turn(p, x, y, [(.317, 0), (.311, .086), (.241, .144)], ["iron", "pipe"], 10)
    s.lathe(p, (-1.6, 3.2, .42), EAST, [(.288, -.29), (.288, -.222), (.25, -.191), (.273, 0),
             (.25, .191), (.288, .222), (.288, .29)], "dome_flange", 10)
    turn(p, -1.6, 3.2, [(.128, .578), (.121, .777), (.087, .809), (.061, 1.026)],
         ["dome_flange", "iron", "bolt"], 9)
    s.valve(p, (-1.6, 3.2, 1.043), UP, .268, "red", 4)
    s.sweep(p, [(2.118, 2.59, .82), (1.53, 2.45, .82), (1.399, 2.413, .82),
                (1.301, 2.224, .82), (1.301, 1.884, .82)], .077, "crush_rust", 8)
    s.sweep(p, [(3.30, 2.275, .689), (3.30, -1.45, .689), (3.267, -1.575, .689),
                (3.175, -1.667, .689), (3.05, -1.7, .689), (1.8, -1.7, .689)], .082, "crush_rust", 8)
    for y in (-1.208, 1.411):
        p.box((3.30, y, .359), (.14, .122, .718), "iron")
        p.cyl((3.30, y, .689), .113, .114, "steel", 9, "Y")


def cistern(p):
    x, y = 2.776, 2.59
    turn(p, x, y, [(.74, 0), (.808, .07), (.808, .153), (.773, .205),
                   (.773, 1.037), (.8, 1.095), (.8, 1.188), (.753, 1.246), (.58, 1.303)],
         ["iron", "casting", "yellow_deep", "yellow", "yellow_deep", "iron",
          "pipe", "dome_lid"], 16)
    for i in range(10):
        fastener(p, x+.722*cos(i*tau/10), y+.722*sin(i*tau/10), 1.24, .042, "iron", .054)
    turn(p, x, y, [(.255, 1.3), (.25, 1.351), (.199, 1.376)], ["iron", "dome_lid"], 12)
    for i in range(5):
        z = .241+i*.213
        s.sweep(p, [(x-.215, 1.892, z), (x-.215, 1.706, z), (x-.159, 1.652, z),
                    (x+.159, 1.652, z), (x+.215, 1.706, z), (x+.215, 1.892, z)], .033, "pipe", 5, False)
    for x, y in ((-3.11, -1.82), (-2.075, -2.768)):
        turn(p, x, y, [(.42, 0), (.399, .089), (.399, .356),
                       (.42, .385), (.42, .493), (.399, .518), (.399, .792),
                       (.42, .86), (.365, .891)],
             ["iron", "yellow", "pipe", "steel", "pipe",
              "yellow", "yellow_deep", "dome_lid"], 11)
        s.sweep(p, [(x-.139, y, .882), (x-.139, y, .973), (x+.139, y, .973),
                    (x+.139, y, .882)], .032, "casting", 5, False)
        fastener(p, x+.151, y+.188, .889, .067, "iron", .045)


def greenhouse():
    p = s.kit.Part()
    geodesic(p)
    foliage = beds()
    irrigation(p)
    cistern(p)
    turn(p, 3.489, .682, [(.169, 0), (.149, .119), (.085, .193), (.061, 2.463)],
         ["casting", "pipe", "steel"], 9)
    p.box((3.517, .686, 2.468), (.217, .41, .092), "iron", .017)
    for x, y, paint in ((3.5, .78, "red"), (3.56, .59, "green")):
        turn(p, x, y, [(.052, 2.5), (.08, 2.552), (.08, 2.592), (.052, 2.607),
                       (.071, 2.639), (.071, 2.677), (.041, 2.699), (.036, 2.75)],
             ["steel", paint, paint, "iron", paint, paint, "bolt"], 6)
    canopy_atlas()
    return [p, foliage]


MODELS["kr-greenhouse"] = greenhouse, 1024

# Sentinel -------------------------------------------------------------------

def watch_skin(x, y, z, nx, ny, nz):
    k = c.worn("yellow", .49, .3)(x*2, y*2, z*2, nx, ny, nz)
    lid = groove(z-.857-.177*y, .009)*(abs(nz)<.4)
    seam = groove(y-.196, .008)*(abs(nx)>.8)
    k["dark"] += .65*lid+.66*seam
    k["lift"] -= .007*lid
    return k


PALETTE.update(watch_hood="cba127", watch_lens="243237", watch_glint="97a79f")
SKINS.update(watch_hood=watch_skin)


def sentinel():
    p = s.kit.Part()
    q = s.kit.Part("anim_spin_head", (0, 0, .263))
    s._rings(p, [rounded(0, 0, w, w, r, z, 2) for w, r, z in
                 ((.815, .098, 0), (.84, .114, .021), (.84, .114, .077),
                  (.819, .104, .094), (.79, .089, .107))],
             ["iron", "rim", "casting", "yellow"], False, True)
    for x in SIGNS:
        for y in SIGNS:
            fastener(p, .322*x, .322*y, .106, .032, "iron", .014)
    gear = [(r*cos(a), r*sin(a)) for k in range(14)
            for t, r in ((0, .317), (.109, .36), (.58, .36), (.675, .317))
            for a in [(k+t)*tau/14]]
    s._rings(p, [[(x, y, z) for x, y in gear] for z in (.106, .185)], "iron", False, True)
    turn(p, 0, 0, [(.311, .183), (.309, .222), (.278, .244), (.221, .244), (.213, .257)],
         ["pipe", "steel", "casting", "iron"], 16)
    turn(q, 0, 0, [(.21, .263), (.21, .303), (.185, .353)], ["rim", "pipe"], 16)
    outline = [(-.31, .405), (-.251, .342), (.185, .342), (.31, .489),
               (.31, .872), (.249, .929), (-.271, .834), (-.31, .79)]
    q.side_prism(outline, -.21, .21, "watch_hood", .021)
    # Three clipped vents follow the roof plane without relying on the atlas
    # to resolve the spaces between them on a one-tile camera.
    for x in (-.092, 0, .092):
        q.poly([(x+dx, y, .836+.095*(y+.271)/.52) for dx, y in
                ((0, .068), (.023, .077), (.023, .20), (0, .209),
                 (-.023, .20), (-.023, .077))], "rim", thick=.009)
    for sign in SIGNS:
        s.lathe(q, (sign*.204, -.006, .592), (sign, 0, 0),
                [(.186, 0), (.186, .039), (.154, .061), (.094, .061), (.078, .079)],
                ["casting", "iron", "rim", "bright"], 12)
        q.cyl((sign*.285, -.006, .592), .043, .014, "pipe", 6, "X")
    q.box((0, -.313, .606), (.342, .046, .42), "rim", .019)
    for z, r in ((.505, .09), (.701, .101)):
        s.lathe(q, (0, -.332, z), SOUTH, [(r, 0), (r, .033), (.84*r, .046),
                (.69*r, .046), (.61*r, .032), (.43*r, .043)],
                ["pipe", "steel", "bright", "rim", "watch_lens"], 12)
        q.cyl((-.021, -.376, z+.023), .012, .004, "watch_glint", 6, "Y")
    q.box((.103, .308, .7), (.102, .09, .169), "casting", .012)
    q.tube((.103, .332, .766), (.103, .358, .935), .023, "rim", 7, radius_top=.015)
    q.cyl((.103, .358, .935), .022, .03, "rim", 7)
    return [p, q]


MODELS["kr-sentinel"] = sentinel, 256


# Ground items. Work at the machine scale, then centre the single rigid mesh.

def item(p):
    xy = np.array([tuple(v.co) for v in p.bm.verts])
    lo, hi = xy.min(0), xy.max(0)
    shift = -(hi+lo)*.5
    shift[2] = -lo[2]
    k = .29/(hi[0]-lo[0])
    p.transform(s.kit.S(k, k, k) @ s.kit.T(*shift))
    return [p]


def small_paint(x, y, z, nx, ny, nz):
    return c.worn("yellow", .39, .38)(x*6, y*6, z*6, nx, ny, nz)


PALETTE.update(mini_yellow="d8a025", mini_pane="6b8a22", mini_leaf="4b6a1a")
SKINS.update(mini_yellow=small_paint)


def small_wind():
    p = s.kit.Part()
    s._rings(p, [rounded(0, 0, 2.5, 2.5, .36, h, 2) for h in (0, .16)],
             "wind_mini", False, True)
    turn(p, 0, 0, [(1.025, .158), (.875, .32), (.875, .376), (.55, .376), (.55, .226)],
         ["iron", "casting", "mini_yellow", "pit"], 12)
    turn(p, 0, 0, [(.18, .225), (.14, 3.16), (.206, 3.35)],
         ["pipe", "mini_yellow"], 6)
    for k in range(3):
        s._rings(p, wind_sections(k, 5, 2), "wind_mini_sheet", True, True)
        for t in (.2, .8):
            a = -.38+(t+k)*tau/3
            p.beam((0, 0, .44+3.05*t), (1.06*cos(a), 1.06*sin(a), .55+3.05*t),
                   .123, .105, "iron")
    return item(p)


def small_crusher():
    p = s.kit.Part()
    s._rings(p, [rounded(0, 0, w, w, .421, h, 1)
                 for w, h in ((6.92, 0), (6.92, .933), (6.364, .933), (6.364, .242))],
             ["casting", "iron", "rim"], False, True)
    s._rings(p, [rounded(-1.45, .17, w, d, r, h, 1) for w, d, r, h in
                 ((3.07, 5.46, .475, .236), (3.07, 5.46, .475, 1.368),
                  (1.94, 4.312, .254, 1.368), (1.94, 4.312, .254, .255))],
             ["yellow_deep", "mini_yellow", "pit"], False, True)
    for i in (0, 1):
        x = -1.92+.94*i
        p.box((x, .175, .878), (.91, 4.33, .622), "crush_disc")
        for k in range(4):
            p.beam((x+(.51 if i else -.51), -1.62+.942*k+i*.431, 1.253),
                   (x+(.104 if i else -.104), -1.62+.942*k+i*.431, 1.173),
                   .406, .176, "crush_comb")
        y = 1.824-i
        s.lathe(p, (.43, y, .9), EAST, [(.369, 0), (.427, .326), (.426, 2.07), (.369, 2.391)],
                ["mini_yellow", "steel", "mini_yellow"], 5)
        turn(p, 2.519, -1.047-1.14*i, [(.532, .236), (.532, 1.137), (.369, 1.137), (.349, 1.02)],
             ["casting", "mini_yellow", "rim"], 6)
    p.box((1.6, 1.32, .427), (2.154, 1.81, .413), "casting")
    p.box((1.208, -.617, .666), (1.43, 1.434, .89), "mini_yellow")
    for i in SIGNS:
        p.box((1.208, -.617, 1.122+i*.007), (1.58, .242, .063), "steel", rz=i*45)
    p.box((1.208, -2.055, .56), (1.43, .932, .634), "iron")
    return item(p)


def small_garden():
    p = s.kit.Part()
    bottom, hip, crown = disk(0, 0, 2.95, .282, 8), disk(0, 0, 2.32, 1.721, 8, pi/8), (0, 0, 2.758)
    s._rings(p, [disk(0, 0, 2.95, 0, 8), bottom, hip, [crown]],
             ["rim", "mini_leaf", "mini_pane"], False, False)
    for i in range(8):
        for a, b in ((bottom[i], hip[i]), (hip[i-1], hip[i]), (hip[i], crown)):
            p.tube(a, b, .092, "pipe", 4, caps=False)
        if i%2 == 0:
            p.tube(bottom[i], hip[i-1], .09, "pipe", 4, caps=False)
    turn(p, 2.722, 2.563, [(.845, 0), (.845, 1.173), (.694, 1.364)], ["mini_yellow", "dome_lid"], 8)
    for x, y in ((-3.02, -1.795), (-2.065, -2.736)):
        turn(p, x, y, [(.481, 0), (.481, .959), (.413, 1.029)], ["mini_yellow", "dome_lid"], 6)
    for x, y in ((0, 1), (0, -1), (-1, 0), (1, 0)):
        p.tube((2.53*x, 2.53*y, .36), (3.479*x, 3.479*y, .36), .309, "dome_enamel", 5)
    return item(p)


def small_sentinel():
    p = s.kit.Part()
    s._rings(p, [rounded(0, 0, w, w, .113, z, 1) for w, z in ((.84, 0), (.84, .06), (.81, .123))],
             ["rim", "mini_yellow"], False, True)
    turn(p, 0, 0, [(.356, .122), (.356, .231), (.247, .298)], ["casting", "pipe"], 12)
    p.side_prism([(-.31, .337), (-.255, .286), (.21, .286), (.31, .459),
                  (.31, .933), (-.31, .812)], -.223, .223, "mini_yellow")
    for x in (-.099, 0, .099):
        p.poly([(x+u, v, .815+.121*(v+.31)/.62) for u, v in
                ((-.023, .063), (.023, .063), (.023, .221), (-.023, .221))], "rim", thick=.011)
    p.box((0, -.311, .561), (.36, .054, .481), "rim")
    for z in (.45, .663):
        s.lathe(p, (0, -.333, z), SOUTH,
                [(.103, 0), (.096, .054), (.068, .054), (.063, .036)], ["steel", "bright", "pit"], 8)
    for k in SIGNS:
        s.lathe(p, (.218*k, 0, .555), (k, 0, 0),
                [(.189, 0), (.18, .056), (.084, .056), (.078, .083)], ["rim", "iron", "bright"], 9)
    p.tube((.106, .263, .615), (.106, .356, .996), .027, "rim", 5)
    return item(p)


MODELS.update({"items/kr-wind-turbine": (small_wind, 256), "items/kr-crusher": (small_crusher, 256),
               "items/kr-greenhouse": (small_garden, 256), "items/kr-sentinel": (small_sentinel, 256)})
