"""Armoured depots and loaders for the Krastorio pack."""
from math import cos, sin, pi, tau

import numpy as np

import common as c
import shapes as s

CAST = "333230"  # becomes cast steel after the neutral role tint
ROLE = c.PAINT
SIGNS = (-1, 1)
ROLES = {"": CAST, "passive-provider-": "b02a22", "storage-": "c8961e",
         "active-provider-": "7d2aa8", "requester-": "2f66b0", "buffer-": "36a53a"}


PALETTE, SKINS, MODELS, FAMILIES, COPIES = {}, {}, {}, {}, {}


def register(family, build, size, items=False):
    prefix = "items/" if items else ""
    colours = {prefix+"kr-"+key+family: value for key, value in ROLES.items()}
    # The plain ones take no robots: their lid stays shut.
    FAMILIES[prefix+family] = build, size, colours, {prefix+"kr-"+family}


def sliding_steel(x, y, z, nx, ny, nz):
    # A restrained brushing on the plate. The dark reveal follows the actual
    # keys on both full-sized lids. Item lids have a simpler joint in relief.
    skin = c.bare("steel", .075)(x, y, z, nx, ny, nz)
    big = z > 1.
    ty = ((y-np.where(big, 1., .037))/np.where(big, .567, .337)+1.)*3
    seam = np.where(np.floor(ty).astype(int)%2, 1, -1)*np.where(big, .054, .034)
    edge = s.groove(x-seam, np.where(big, .04, .023))*(z > .4)
    skin["tone"] = .52+.48*skin["tone"]+.14*(c.noise(x*2., y*34, z*10)-.5)
    skin["dark"] += .72*edge
    skin["lift"] -= .005*edge
    return skin


PALETTE.update(store_cast="2a2927", store_panel="2a2927", store_lid="77767a",
               store_bar="a5a4a0", store_edge="6e6d69", store_post="333334",
               loader_lining="141313", belt_surface=("141313", .8, .1))
SKINS.update(store_cast=c.bare("casting", .15), store_panel=c.bare("iron", .1),
             store_lid=sliding_steel, store_bar=c.bare("bright", .08),
             store_edge=c.bare("steel", .18), store_post=c.bare("iron", .22))


def role_finish(x, y, z, nx, ny, nz):
    """Keep a chip small relative to the casting, including at item scale."""
    span = np.max(np.abs(x))
    small = span < .15
    scale = 6 if small else 1
    finish = c.role(x*scale, y*scale, z*scale, nx, ny, nz)
    if small:
        finish["colour"] = .66*finish["colour"]+.28
        finish["lift"] /= scale
    # The arrow is stencilled over the chipped plate. Only the top of the
    # loader's triangle reaches this height within the narrow central strip.
    if span < .5:
        marking = (np.abs(x) < (.071 if small else .23)) & (z > (.186 if small else .616))
        finish["colour"][marking] = .85
        finish["lift"][marking] = 0.
        finish["dark"][marking] = 0.
    return finish


SKINS[ROLE] = role_finish


def octagon(w, d, cut, z, y=0):
    """Half spans, clipped corners. South edge first."""
    return [(-w+cut, y-d, z), (w-cut, y-d, z), (w, y-d+cut, z), (w, y+d-cut, z),
            (w-cut, y+d, z), (-w+cut, y+d, z), (-w, y+d-cut, z), (-w, y-d+cut, z)]


def row(p, loops, mats, cap=False):
    s._rings(p, loops, mats, False, cap)


def peg(p, x, y, z, r, h, mat="bolt", n=6):
    row(p, [[(x+u*cos(a), y+u*sin(a), v) for a in np.arange(n)*tau/n]
            for u, v in ((r, z), (r*.858, z+h))], mat, True)


def post(big):
    p = s.kit.Part("wire_post")
    y, top, bottom = (-1.83, 2.3, 1.193) if big else (-.73, .75, .387)
    p.box((.374, y-.102, (top+bottom-.144)/2), (.067, .062, top-bottom-.144), "store_post")
    p.box((.373, y-.11, top-.156), (.136, .303, .042), "store_cast")
    for x, v, colour in ((.34, y, "red"), (.41, y-.22, "green")):
        peg(p, x, v, top-.138, .039, .084, colour)
        peg(p, x, v, top-.055, .024, .055, "store_edge")
    return p


def lids(big):
    """Complementary keys, with a positive reveal along the entire zigzag."""
    half, depth, cy, bottom, top = ((.692, .567, 1., 1.977, 2.024) if big else
                                   (.365, .337, .037, .484, .522))
    tooth, gap = (.054, .007) if big else (.034, .005)
    hatches = []
    for side, name in zip(SIGNS, ("anim_hatch_w", "anim_hatch_e")):
        q = s.kit.Part(name, (side*half/2, cy, bottom))
        keys = [(side*gap-tooth, cy-depth)]
        for k in range(1, 6):
            y = cy+depth*(k/3-1)
            keys += [((-1)**k*tooth+side*gap, y-.039*depth),
                     ((-1)**(k+1)*tooth+side*gap, y+.039*depth)]
        keys += [(tooth+side*gap, cy+depth), (side*half, cy+depth), (side*half, cy-depth)]
        q.prism(keys if side<0 else keys[::-1], bottom, top, "store_lid")
        # Raised runners stop well short of the moving keyway.
        for j in SIGNS:
            y = cy+j*.593*depth
            q.box((side*.575*half, y, top+.007), (.716*half, depth*.212, .021),
                  "store_edge")
            q.box((side*.575*half, y, top+.02), (.714*half, depth*.079, .015), "store_lid")
        hatches.append(q)
    return hatches


def north_wall(loop, north):
    """Move the back wall along the two stair planes, leaving the flights in place."""
    for i in (4, 5):
        x, y, z = loop[i]
        loop[i] = (np.sign(x)*(abs(x)+y-north), north, z)
    return loop


def warehouse_shell(p):
    # One unbroken section from the tread plate, up the armour and down into
    # the well. The last outward step is the ceiling over the sliding leaves.
    loops = []
    mats = []

    def add(loop, mat):
        if loops:
            mats.append(mat)
        loops.append(loop)

    for w, h, colour in ((2.866, 0, None), (2.925, .052, "iron"), (2.925, .151, ROLE),
                         (2.891, .18, "store_edge")):
        add(north_wall(octagon(w, w, .954, h), min(w+.02, 2.925)), colour)
    for i in range(4):
        w, h = 2.865-i*.051, .18+i*.18
        rear = 2.9-i*.041
        add(north_wall(octagon(w, w, .962, h), rear), "rim")
        add(north_wall(octagon(w, w, .962, h+.128), rear), "store_cast")
        add(north_wall(octagon(w-.023, w-.023, .95, h+.163), rear-.018), "store_edge")
        add(north_wall(octagon(w-.026, w-.026, .95, h+.18), rear-.021),
            "store_cast" if i<3 else "store_edge")
    add(north_wall(octagon(2.616, 2.616, .871, .9), 2.735), "iron")
    add(north_wall(octagon(1.798, 1.492, .593, 2.056, .82), 2.462), "store_cast")
    roof = octagon(1.728, 1.409, .53, 2.123, .82)
    roof[4:6] = [(1.05, 2.45, 2.123), (-1.05, 2.45, 2.123)]
    add(roof, "store_edge")
    add(octagon(1.175, .996, .273, 2.123, 1), "store_panel")
    for i in range(5):
        w, d, cut, h = 1.175-i*.1, .996-i*.0892, .273-.035*i, 2.285-.036*i
        add(octagon(w, d, cut, h-.023, 1), ROLE if not i else "rim")
        add(octagon(w-.021, d-.021, cut-.011, h, 1), "store_bar" if i == 4 else "store_edge")
        add(octagon(w-.1, d-.0892, cut-.035, h, 1),
            (ROLE, "store_cast", "store_edge", "store_cast", "store_bar")[i])
    add(octagon(.675, .55, .098, 2.073, 1), "rim")
    add(octagon(1.489, .603, .025, 2.073, 1), "pit")
    add(octagon(1.489, .603, .025, 1.949, 1), "pit")
    add(octagon(.681, .566, .091, 1.949, 1), "rim")
    add(octagon(.681, .566, .091, 1.497, 1), "pit")
    row(p, loops, mats, True)


def bevelled_panel(p, w, narrow, low, high, base, thick, mat, bevel=.033, shear=0.):
    """Tapered slab in an armour plate's own plane, rising along local y."""
    def outline(inset, z):
        a, b = w-inset, narrow-inset
        y, v = low+inset, high-inset
        cut = max(.01, min(.09, (v-y)*.204))
        return [(-a+cut, y, z), (a-cut, y, z), (a, y+cut, z),
                (b+shear, v-cut, z), (b+shear-cut, v, z), (-b+shear+cut, v, z),
                (-b+shear, v-cut, z), (-a, y+cut, z)]
    row(p, [outline(0, base), outline(0, base+thick-bevel), outline(bevel, base+thick)], mat, True)


def vent(p, x, y, h, w, d):
    p.box((x, y, h), (w, d, .074), "store_edge", .033)
    p.box((x, y, h+.037), (w-.078, d-.065, .04), "pit")
    for j in range(4):
        p.box((x, y+(j-1.5)*d*.19, h+.062), (w-.119, .039, .037), "iron")


def big_plates(p):
    # South. The upper collar overlaps the deck, with a notch round the well.
    plate = s.kit.Part()
    bevelled_panel(plate, 1.73, 1.177, -.038, 2.268, -.077, .193, "store_panel", .05)
    bevelled_panel(plate, 1.211, 1.055, .68, 1.73, .112, .065, "rim", .022)
    bevelled_panel(plate, 1.13, .98, .75, 1.662, .166, .054, ROLE, .02)
    bevelled_panel(plate, .994, .875, .846, 1.564, .219, .017, ROLE, .008)
    for x in (-.991, 0, .991):
        vent(plate, x, .348, .137, .898, .47)
    for i in range(10):
        x = (i-4.5)*.231
        plate.box((x, 1.978, .119), (.122, .371, .021), "pit")
        plate.tube((x, 1.823, .135), (x, 2.133, .135), .035, "store_bar", 12)
        for v in (1.766, 2.191):
            peg(plate, x, v, .115, .029, .043)
    for sign in SIGNS:
        for k in range(4):
            v = .746+k*.258
            peg(plate, sign*(1.49-.219*v), v, .109, .046, .052, "bolt")
    p.add_part(plate, s.kit.T(0, -2.626, .891) @ s.kit.R("X", 30.73))
    for sign in SIGNS:
        p.prism([(x*sign, y) for x, y in
                 ([(.153, -.682), (1.17, -.682), (1.17, .252), (.903, -.01), (.153, -.01)]
                  [::sign])], 2.064, 2.166, "iron")
        p.box((sign*.805, -.338, 2.164), (.469, .132, .058), "store_edge")
    # Each side is built flat, including its recessed slant plate and fasteners.
    for sign in SIGNS:
        plate = s.kit.Part()
        bevelled_panel(plate, 1.726, .845, -.036, 1.406, -.048, .187, "store_panel", .047, sign*.806)
        bevelled_panel(plate, 1.43, .831, .102, 1.298, .138, .071, "rim", .026, sign*.737)
        bevelled_panel(plate, 1.313, .758, .173, 1.224, .207, .056, ROLE, .022, sign*.696)
        bevelled_panel(plate, 1.159, .664, .265, 1.124, .26, .025, ROLE, .012, sign*.653)
        for t in (-.63, -.21, .21, .63):
            plate.beam((t*1.39, .308, .292), (t*.74+sign*.623, 1.054, .292),
                       .045, .046, "iron")
        for k in range(7):
            peg(plate, (k-3)*.408, .098, .124, .047, .063)
        p.add_part(plate, s.kit.T(sign*2.616, 0, .9) @ s.kit.R("Z", sign*90)
                   @ s.kit.R("X", 54.73))


def warehouse_back(p):
    # The castings straddle the upper edges of the side plates. The dark
    # window in each is recessed into a sloping, machined reveal.
    cheek = [(1.205, .658), (1.794, .28), (1.886, .326), (1.886, 1.618),
             (1.164, 2.34), (1.01, 2.34), (1.01, 1.95), (1.205, 1.755)]
    window = [(1.301, .756), (1.711, .473), (1.798, .53), (1.798, 1.552),
              (1.332, 2.018), (1.268, 1.986), (1.251, 1.938), (1.266, 1.382)]
    for side in SIGNS:
        def contour(t, z):
            return [(side*(x+t*(u-x)), y+t*(v-y), z)
                    for (x, y), (u, v) in zip(cheek[::side], window[::side])]

        foot = [(side*min(abs(x), 1.721, 3.421-y), y, z) for x, y, z in contour(0, 2.086)]
        row(p, [foot, contour(0, 2.245), contour(.24, 2.285),
                contour(.72, 2.285), contour(.82, 2.272), contour(1, 2.202)],
            ["store_cast", "store_edge", "iron", "store_edge", "pit"], True)
        for x, y in ((1.112, 2.18), (1.784, .435)):
            peg(p, side*x, y, 2.257, .032, .04)

    for k in range(-5, 6):
        p.beam((k*.292, 2.758, .894), (k*.19, 2.481, 2.089), .098, .091, "iron")
    # Four saddles wrap down the wall. The rail ends a tenth of a tile in
    # from either end of the 2.10-wide rear edge, beneath the terminal tips.
    for x in (-.78, -.26, .26, .78):
        p.poly([(x+.093, y, z) for y, z in
                ((2.067, 2.098), (2.47, 1.844), (2.553, 1.91), (2.5, 2.129),
                 (2.466, 2.171), (2.092, 2.171))], "store_edge", .186)
    p.box((0, 2.28, 2.189), (1.9, .292, .084), "store_cast", .023)
    p.box((0, 2.28, 2.227), (1.832, .224, .029), "iron")
    for i in range(9):
        x = (i-4)*.205
        peg(p, x, 2.28, 2.239, .081, .039, "pipe", 10)
        peg(p, x, 2.28, 2.276, .049, .021, "bolt")


def stairs(p):
    bottom = np.array(octagon(2.616, 2.616, .871, .9))
    top = np.array(octagon(1.798, 1.492, .593, 2.056, .82))
    for i in (1, 3, 5, 7):
        a, b = bottom[[i, (i+1)%8]]
        out = s.unit(np.cross(b-a, [0, 0, 1]))
        for t in (.23, .5, .77):
            pos = a*(1-t)+b*t
            start = pos+out*.296
            start[2] = .15
            p.beam(start, pos+out*.117, .135, .147, ROLE, up=out, bevel=.024)
        for k in range(8):
            t = (k+.5)/8
            band = (1-t)*bottom+t*top
            a, b = band[[i, (i+1)%8]]
            # Let the backs of the rungs bed into the diagonal casting.
            p.tube(.935*a+.065*b+out*.021, .065*a+.935*b+out*.021,
                   .035, "store_bar", 12)


def warehouse():
    p = s.kit.Part()
    warehouse_shell(p)
    big_plates(p)
    warehouse_back(p)
    stairs(p)
    return [p, post(True)]+lids(True)


register("warehouse", warehouse, 1024)


def strongbox_shell(p):
    def notched(w, z):
        edge = [(-w+.226, -w), (-.203, -w), (-.141, -w+.042),
                (.141, -w+.042), (.203, -w), (w-.226, -w)]
        points = []
        for _ in range(4):
            points.extend((x, y, z) for x, y in edge)
            edge = [(-y, x) for x, y in edge]
        return points

    row(p, [notched(.948, 0), notched(.97, .031), notched(.97, .092),
            notched(.951, .113)], ["iron", ROLE, "store_edge"], True)
    loops, mats = [], []

    def add(w, d, cut, h, mat, y=0):
        if loops:
            mats.append(mat)
        loops.append(octagon(w, d, cut, h, y))

    for k in range(3):
        w, z = .905-k*.015, .112+k*.069
        add(w, w, .214, z, "rim")
        add(w, w, .214, z+.046, "store_cast")
        add(w-.009, w-.009, .21, z+.069, "store_edge")
    add(.82, .65, .179, .641, "store_cast")
    add(.791, .619, .163, .666, "store_edge")
    # Three 0.06 steps with a machined arris along each inner edge.
    # Lowering the entire slide pocket with the plates retains the clearances.
    add(.748, .569, .17, .666, "store_cast", .037)
    for w, d, cut, z, mat in ((.617, .486, .145, .747, "store_cast"),
                              (.48, .403, .11, .686, ROLE),
                              (.345, .32, .083, .625, "store_cast")):
        add(w+.125, d+.078, cut+.025, z, "store_cast", .037)
        add(w+.026, d+.024, cut+.014, z, mat, .037)
        add(w, d, cut, z-.010, "store_bar", .037)
    add(.345, .32, .083, .562, "rim", .037)
    add(.779, .358, .02, .562, "pit", .037)
    add(.779, .358, .02, .468, "pit", .037)
    add(.354, .327, .067, .468, "rim", .037)
    add(.354, .327, .067, .188, "pit", .037)
    row(p, loops, mats, True)


def inset_panel(p, w, narrow, low, high, top, mat):
    """Rounded trapezoid rim and its sunken centre in one continuous section."""
    def outline(inset, z):
        r = .105-inset
        a, b = low+inset, high-inset
        corner = [(a, r), (a+.293*r, .293*r), (a+r, 0),
                  (b-r, 0), (b-.293*r, .293*r), (b, r)]
        right = [(w+(narrow-w)*(y-low)/(high-low)-inset-dx, y, z) for y, dx in corner]
        return right+[(-x, y, z) for x, y, z in reversed(right)]

    row(p, [outline(0, -.019), outline(.011, top), outline(.041, top),
            outline(.051, top-.02)], [ROLE, ROLE, mat], True)


def strongbox():
    p = s.kit.Part()
    strongbox_shell(p)
    front = s.kit.Part()
    inset_panel(front, .351, .279, .031, .357, .061, "pit")
    for k in range(4):
        front.box((0, .104+.057*k, .052), (.524-.027*k, .025, .03), "pipe")
    for sign in SIGNS:
        for k in range(4):
            x = .372+.074*k
            front.tube((sign*(x+.027), .089, .004), (sign*(x-.027), .281, .004),
                       .035, "store_bar", 9)
    p.add_part(front, s.kit.T(0, -.866, .319) @ s.kit.R("X", 56.14))
    for sign in SIGNS:
        side = s.kit.Part()
        inset_panel(side, .566, .45, .019, .305, .066, "store_cast")
        for k in (-1, 0, 1):
            side.box((.247*k, .161, .055), (.049, .212, .022), "iron")
        p.add_part(side, s.kit.T(sign*.866, 0, .319) @ s.kit.R("Z", sign*90)
                   @ s.kit.R("X", 81.87))
    return [p, post(False)]+lids(False)


register("strongbox", strongbox, 512)


# Loaders --------------------------------------------------------------------

TIERS = {"kr-loader": "f9cf46", "kr-fast-loader": "e41826", "kr-express-loader": "5abedc",
         "kr-advanced-loader": "4ce830", "kr-superior-loader": "9722bf"}


def tunnel(p, cross_section, a, b, mat):
    # x cross z points south. This is an open arch with a real inner lining.
    if mat == ROLE:
        p.poly([(x, a, z) for x, z in cross_section], mat, thick=b-a)
        return
    loops = [[(x, y, z) for x, z in cross_section] for y in (b, a)]
    for i in range(len(cross_section)):
        j = (i+1) % len(cross_section)
        surface = "loader_lining" if i in (1, 2, 3) else mat
        p.poly([loops[0][i], loops[0][j], loops[1][j], loops[1][i]], surface)
    # Give the two jambs and the lintel separate end faces. A fan through the
    # whole concave arch could otherwise put a diagonal across the passage.
    for side, outline in zip(SIGNS, loops):
        for face in (outline[:3]+outline[-1:], outline[3:7], outline[2:4]+outline[6:]):
            p.poly(face[::side], mat)


def arrow(p, scale=1., z=.615, h=.005):
    shape = [(0, .278), (-.211, -.08), (.211, -.08)]
    p.prism([(x*scale, y*scale) for x, y in shape], z, z+h, ROLE)


def loader():
    p = s.kit.Part()
    p.uv_fn = lambda q: (q.x/.86+.5, q.y+.5)
    p.poly([(-.43, -.5, .21), (.43, -.5, .21), (.43, .5, .21), (-.43, .5, .21)],
           "belt_surface")
    p.slab(-.43, -.499, .022, .43, .499, .209, "loader_lining")
    for sign in SIGNS:
        p.box((sign*.459, 0, .109), (.058, .98, .218), "iron", .009)
        p.box((sign*.461, 0, .054), (.055, .979, .077), "rim")
    # The bevel starts above the clearance gauge at each mouth.
    outer = [(-.469, .174), (-.435, .174), (-.435, .557), (.435, .557),
             (.435, .174), (.469, .174), (.469, .551), (.361, .583),
             (-.361, .583), (-.469, .551)]
    tunnel(p, outer, -.454, .454, "store_cast")
    lip = [(-.489, .114), (-.43, .114), (-.43, .551), (.43, .551), (.43, .114),
           (.489, .114), (.489, .502), (.478, .55), (.454, .569), (.376, .593),
           (-.376, .593), (-.454, .569), (-.478, .55), (-.489, .502)]
    rib = [(.46, .072), (.487, .099), (.487, .506), (.478, .547), (.449, .573),
           (.343, .606), (.276, .606), (.276, .579), (.369, .574), (.46, .553)]
    for sign in SIGNS:
        tunnel(p, lip, sign*.451-.039, sign*.451+.039, "iron")
        for i in range(4):
            y = (i-1.5)*.205
            tunnel(p, [(sign*x, z) for x, z in rib[::sign]], y-.077, y+.077, ROLE)
            p.cyl((sign*.487, y, .421), .044, .006, "pit", 8, "X")
            p.cyl((sign*.344, y, .604), .036, .012, "iron", 8)
            p.cyl((sign*.344, y, .611), .019, .004, "pit", 6)
    def cover(w, length, z):
        return [(x*w, y*length, z) for x, y in
                ((0, -1), (1, -.817), (1, .721), (0, 1), (-1, .721), (-1, -.817))]
    row(p, [cover(.315, .432, .578), cover(.315, .432, .595), cover(.295, .413, .61),
            cover(.247, .366, .61), cover(.241, .357, .599)],
        ["iron", ROLE, ROLE, "store_edge"], True)
    p.prism([(x, y) for x, y, _ in cover(.234, .35, 0)], .598, .603, "rim")
    arrow(p, 1.015, .602, .018)
    p.box((0, -.188, .604), (.23, .061, .015), "pipe")
    p.box((0, -.188, .612), (.188, .037, .008), "pit")
    return [p]


FAMILIES["loader"] = loader, 256, TIERS


# Item silhouettes use a single mesh with broad areas of the same role paint.

def scaled_item(p, width):
    a = .29/width
    p.transform(s.kit.S(a, a, a))
    return [p]


def small_store(big):
    p = s.kit.Part()
    if big:
        loops = [octagon(w, d, cut, z, y) for w, d, cut, z, y in (
            (2.925, 2.925, .99, 0, 0), (2.925, 2.925, .99, .312, 0),
            (2.699, 2.699, .88, .483, 0), (2.699, 2.699, .88, .908, 0),
            (1.83, 1.531, .635, 2.085, .765), (1.216, 1.012, .275, 2.085, .974),
            (1.216, 1.012, .275, 2.315, .974), (.91, .744, .198, 2.315, .974),
            (.829, .665, .17, 2.19, .974))]
        bottom, top = np.array(loops[3]), np.array(loops[4])
        for loop, back in zip(loops[2:5], (2.826, 2.735, 2.45)):
            north_wall(loop, back)
        row(p, loops, [ROLE, "store_edge", "store_cast", "store_panel", "store_cast",
                       ROLE, ROLE, "store_lid"], True)
        for i in (1, 3, 5, 7):
            for j in range(4):
                z = (j+.5)/4
                band = bottom*(1-z)+top*z
                a, b = band[[i, (i+1)%8]]
                p.tube(a, b, .056, "store_bar", 4)
        p.poly([(-1.44, -2.528, 1.051), (1.44, -2.528, 1.051),
                (1.08, -.981, 2.021), (-1.08, -.981, 2.021)], ROLE, .14)
        for side in SIGNS:
            shoulder = [(1.228, .776), (1.81, .372), (1.81, 1.655),
                        (1.141, 2.324), (1.015, 2.324), (1.228, 1.768)]
            pane = [(1.304, .895), (1.704, .612), (1.704, 1.565),
                    (1.325, 1.944), (1.245, 1.944), (1.276, 1.38)]
            row(p, [[(side*x, y, z) for x, y in outline[::side]] for outline, z in
                    ((shoulder, 2.077), (shoulder, 2.308), (pane, 2.308))],
                ["store_cast", "store_edge"])
            p.poly([(side*x, y, 2.308) for x, y in pane[::side]], "pit")
        p.box((0, 2.255, 2.185), (1.882, .296, .218), "store_edge")
        p.box((0, .974, 2.192), (.096, 1.297, .039), "rim")
        p.box((.424, -1.84, 1.847), (.078, .081, .919), "store_post")
        return scaled_item(p, 5.85)
    loops = [octagon(w, d, cut, z) for w, d, cut, z in (
        (.97, .97, .216, 0), (.97, .97, .216, .114), (.92, .92, .207, .142),
        (.92, .92, .207, .287), (.881, .881, .2, .322), (.793, .644, .172, .654),
        (.741, .602, .152, .741), (.479, .394, .122, .741), (.415, .352, .102, .661))]
    row(p, loops, [ROLE, "store_edge", "store_cast", "store_edge", "store_panel",
                   "store_cast", ROLE, "store_lid"], True)
    p.box((0, 0, .664), (.045, .701, .021), "rim")
    for sign in SIGNS:
        p.box((0, sign*.208, .669), (.742, .046, .029), "pipe")
        p.box((sign*.862, 0, .462), (.09, 1.09, .243), ROLE)
        for i in range(3):
            p.tube((sign*(.424+.084*i), -.862, .374),
                   (sign*(.383+.084*i), -.709, .592), .035, "store_bar", 7)
    p.beam((0, -.884, .357), (0, -.701, .601), .646, .082, ROLE)
    p.beam((0, -.886, .419), (0, -.76, .588), .527, .071, "rim")
    return scaled_item(p, 1.94)


def small_loader():
    p = s.kit.Part()
    tunnel(p, [(-.466, 0), (-.392, 0), (-.392, .468), (.392, .468), (.392, 0),
               (.466, 0), (.466, .487), (.361, .578), (-.361, .578), (-.466, .487)],
           -.49, .49, "rim")
    rib = [(.446, .055), (.49, .073), (.49, .511), (.364, .61),
           (.252, .61), (.252, .561), (.446, .492)]
    for sign in SIGNS:
        for k in range(4):
            y = (k-1.5)*.212
            tunnel(p, [(sign*x, z) for x, z in rib[::sign]], y-.076, y+.076, ROLE)
    p.prism([(0, -.44), (.301, -.337), (.301, .302), (0, .45),
             (-.301, .302), (-.301, -.337)], .575, .614, ROLE)
    p.box((0, 0, .614), (.51, .617, .023), "rim")
    arrow(p, 1.041, .625, .019)
    return scaled_item(p, .98)


register("warehouse", lambda: small_store(True), 256, items=True)
register("strongbox", lambda: small_store(False), 256, items=True)
FAMILIES["items/loader"] = small_loader, 256, {"items/"+k: v for k, v in TIERS.items()}
