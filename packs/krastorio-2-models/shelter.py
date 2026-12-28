"""Eight-sided refuge with paired hydraulic feet and a recessed service deck."""
from math import pi, tau, cos, sin, sqrt
import numpy as np

import common as c
import shapes as s
from common import ramp, noise
from shapes import near, groove, dots, bent

Z = (0,0,1)
S = (0,-1,0)
K = sqrt(2)-1
PALETTE = {
    "home_wall":"bf961d", "home_rim":"bf961d", "home_deck":"524d48",
    "home_lid":"bf961d", "home_seat":"863e2c", "home_trim":"716158",
    "home_signal":("ab8547",.76,.08,"ffdc85",1.75), "home_type":"e0d7b5",
    "home_window":"213339", "home_blade":"777672", "home_red":"913a2e",
}


def plating(x,y,z,nx,ny,nz):
    """Across a panel, from its closest fold, and up the sloping side."""
    theta = np.round(np.arctan2(y,x)*4/pi)*(pi/4)
    r = x*np.cos(theta)+y*np.sin(theta)
    u = y*np.cos(theta)-x*np.sin(theta)
    return u, K*r-abs(u), r


def plated(kind):
    def skin(x,y,z,nx,ny,nz):
        m = c.worn("yellow",.41,.58)(x,y,z,nx,ny,nz)
        u,edge,r = plating(x,y,z,nx,ny,nz)
        if kind=="wall":
            margin = np.minimum(abs(edge-.163),abs(z-1.06))
            row = dots(edge-.225, near(z,.173),.036)
            row = np.maximum(row,dots(near(u,.169),z-1.14,.036))
        elif kind=="rim":
            top = (nz>.72)
            margin = np.where(top,edge,np.minimum(abs(z-2.525),abs(z-2.952)))
            # Follow the two free edges of the folded rim, leaving the crown clear.
            row = dots(near(u,.264),np.where(top,r-2.168,z-2.614),.028)
            row *= (edge>.098)
        else:
            margin = np.minimum(abs(abs(x)-.725),abs(abs(y-.14)-.502))
            # One circuit on the hatch face. The short runs stop before the corners.
            row = np.maximum(dots(near(x,.232,.116),abs(y-.14)-.441,.03)*(abs(x)<.63),
                             dots(near(y,.221,.14),abs(x)-.657,.03)*(abs(y-.14)<.33))
            row *= (nz>.72)
        seam = groove(margin,.028)
        m["rust"] += .21*groove(margin,.053)*ramp(noise(x,y,z,11),.41,.64)
        shade,metal,lift = (.38,.98,.029) if kind=="wall" else (.23,.79,.013)
        m["dark"] += .55*seam+(.34*groove(edge,.12) if kind!="lid" else 0) + shade*groove(row-.16,.16)
        m["bare"] = metal*row
        m["ao"] = 1-.32*seam
        m["lift"] += lift*row-.018*seam
        return m
    return skin


def decking(x,y,z,nx,ny,nz):
    m = c.bare("iron",.57)(x,y,z,nx,ny,nz)
    seam,tint = s.plates(x+.21,y+.27,.76,.47,.026)
    tread = groove(near(x+y,.139),.035)*groove(near(y-x,.234),.089)
    m["tone"] += .16*tint+.17*tread
    m["dark"] += .65*seam
    m["lift"] += .009*tread-.024*seam
    # Grit gathers against pairs of walls. The aft fan has a deeper recess.
    diagonal = (abs(x)+abs(y))/sqrt(2)
    side = 1.998-np.maximum(abs(x),abs(y))
    bevel = np.where((x<0)&(y>0),2.31,1.998)-diagonal
    corner = ramp(side,.47,.04)*ramp(bevel,.47,.04)
    grit = ramp(noise(x,y,z,9)+.35*noise(x,y,z,31),.46,.85)
    dirt = (.19*ramp(np.minimum(side,bevel),.17,0)+.75*corner)*(.43+.7*grit)
    m["rust"] += .67*dirt
    m["dark"] += .46*dirt
    m["ao"] = 1-.25*dirt
    return m


def locker(x,y,z,nx,ny,nz):
    m = c.worn("red",.23,.36)(x,y,z,nx,ny,nz)
    crease = groove(near(x,.128),.038)
    m["dark"] += .22*crease
    m["lift"] -= crease*.012
    return m


SKINS = {"home_wall":plated("wall"), "home_rim":plated("rim"), "home_lid":plated("lid"),
         "home_deck":decking, "home_red":locker, "home_seat":c.worn("red",.28),
         "home_trim":c.bare("iron",.52), "home_blade":c.bare("steel",.21)}


def octagon(r,z):
    return [(x*r,y*r,z) for x,y in ((-K,-1),(K,-1),(1,-K),(1,K),(K,1),(-K,1),(-1,K),(-1,-K))]


def round_row(x,y,r,z,n):
    return [(x+r*cos(i*tau/n),y+r*sin(i*tau/n),z) for i in range(n)]


def round_part(p,x,y,profile,mats,n=12,cap=True):
    s._rings(p,[round_row(x,y,r,h,n) for r,h in profile],mats,False,cap)


def rect(w,h,b):
    x,y=w/2,h/2
    return [(-x+b,-y),(x-b,-y),(x,-y+b),(x,y-b),(x-b,y),(-x+b,y),(-x,y-b),(-x,-y+b)]


def plate(p,x,y,z,w,h,depth,b,mat,rim=None,taper=.04):
    """A folded rectangular stamping facing the camera."""
    def cut(d, inset):
        return [(u+x,y-d,v+z) for u,v in rect(w-2*inset,h-2*inset,b-inset*.5)]
    s._rings(p,[cut(0,0),cut(depth-taper,0),cut(depth,taper)],[rim or mat,mat],False,True)


def landing_gear(p):
    # Two independent shock absorbers come out of a common belly hardpoint.
    p.box((0,-2.015,.795),(1.55,.55,.39),"casting")
    for sign in (-1,1):
        x = sign*.533
        a,b,d = (x,-2.12,1.02),(x,-2.79,.704),(x,-3.20,.182)
        p.beam(a,b,.322,.286,"yellow_deep")
        p.beam((x,-2.167,1.126),(x,-2.813,.823),.364,.127,"yellow")
        p.tube(b,d,.109,"bright",7,caps=False)
        p.tube(b,(x,-3.016,.416),.159,"rim",8,caps=False)
        p.tube((x,-2.843,.638),(x,-2.986,.465),.181,"yellow",8,caps=False)
        joint = [[(x+u,-2.79+r*cos(a),.704+r*sin(a)) for a in np.arange(8)*tau/8]
                 for u,r in [(-.26,.069),(-.24,.115),(-.21,.195),
                             (.21,.195),(.24,.115),(.26,.069)]]
        s._rings(p,joint,["bolt","yellow","casting","yellow","bolt"],True,True)
        p.cyl(d,.138,.322,"iron",6,"X")
        s._rings(p,[[(x+u,-3.20+v,h) for u,v in rect(.48,.48,.066)] for h in (0,.118)],"rim",False,True)
        p.box((x,-3.20,.133),(.403,.364,.062),"casting")


def pod(p):
    # Rolled thermal blanket slung beneath two panels with pressed cross ribs.
    for x in (-.415,.415):
        plate(p,x,-2.23,1.835,.793,.927,.186,.109,"yellow","casting",.05)
        for k in (-1,1):
            p.beam((x-.276,-2.423,1.835-k*.322),(x+.276,-2.423,1.835+k*.322),
                   .094,.061,"yellow_deep",up=S)
        p.cyl((x,-2.47,1.835),.073,.064,"pipe",8,"Y")
    p.cyl((0,-2.39,1.139),.181,1.51,"home_seat",12,"X")
    for k in (-1,1):
        p.cyl((k*.51,-2.39,1.139),.2,.099,"yellow",12,"X",caps=False)
        p.box((k*.51,-2.303,1.264),(.101,.242,.299),"yellow_deep")
        p.cyl((k*.76,-2.39,1.139),.122,.025,"casting",9,"X")


def louvres(p,x,y,z,w,h,n):
    p.box((x,y,z),(w,.052,h),"rim")
    for j in range(n):
        m = s.kit.T(x,y-.036,z+(j-(n-1)/2)*h/n) @ s.kit.R("X",26)
        p.box((0,0,0),(w*.90,.069,h/n*.56),"yellow_deep",matrix=m)


def door(p):
    plate(p,0,-2.14,1.542,1.16,1.626,.279,.229,"rim","iron",.06)
    plate(p,0,-2.40,1.547,1.06,1.538,.108,.21,"home_trim","casting",.05)
    plate(p,0,-2.49,1.416,.816,.973,.069,.11,"yellow","rim",.025)
    plate(p,0,-2.503,2.048,.644,.287,.067,.104,"casting","iron",.028)
    plate(p,0,-2.561,2.048,.515,.176,.035,.067,"home_window","rim",.014)
    louvres(p,-.054,-2.558,1.224,.456,.314,4)
    for h in (1.39,1.72):
        p.cyl((.289,-2.597,h),.047,.142,"pipe",7,"Y")
    p.cyl((.289,-2.672,1.555),.037,.371,"bright",8)
    bent(p,[(-.45,-2.29,.786),(-.45,-2.619,.749),(-.36,-2.684,.735),
            (.36,-2.684,.735),(.45,-2.619,.749),(.45,-2.29,.786)],.049,"bright",7,.165)
    for i in (-1,1):
        x = i*.734
        plate(p,x,-2.207,1.903,.30,.699,.211,.072,"casting","yellow_deep",.042)
        for h in (1.747,1.91,2.073):
            p.poly([(x+u,-2.455,h+v) for u,v in
                    ((-.105,.002),(0,-.081),(.105,.002),(.105,.084),(0,.006),(-.105,.084))],"home_signal",.043)
        p.box((x,-2.279,1.301),(.28,.215,.361),"yellow")
        louvres(p,x,-2.393,1.301,.223,.292,4)


def structure(p):
    layers=[(1.89,.7),(2.096,.753),(2.14,.907),(2.18,.946),(2.305,2.268),
            (2.398,2.326),(2.419,2.43),(2.398,2.487),(2.35,2.503),
            (2.392,2.551),(2.392,2.933),(2.324,3.0),(2.114,3.0),(2.052,2.94),
            (2.052,2.703),(1.998,2.65)]
    # A local scallop in the inner coaming makes room for the aft fan.
    def wall(r,z,inside):
        row = octagon(r,z)
        if inside:
            cut = (2.312 if z>=2.94 else 2.31)*sqrt(2)-r
            row[5],row[6] = (-cut,r,z),(-r,cut,z)
        return row
    s._rings(p,[wall(*q,j>=12) for j,q in enumerate(layers)],
             ["rim","casting","iron","home_wall","yellow_deep","casting","pipe","rim",
              "yellow_deep","home_rim","yellow","home_rim","yellow_deep","casting","rim"],True,False)
    p.poly(wall(1.998,2.65,True),"home_deck")
    for j in range(8):
        side=s.kit.Part()
        if j%2:
            landing_gear(side)
        if j in (1,7):
            pod(side)
        elif not j:
            door(side)
        else:
            plate(side,0,-2.155,1.73,1.54,1.04,.21,.139,"yellow_deep","iron",.044)
            plate(side,0,-2.35,1.73,1.30,.81,.076,.084,"home_wall","casting",.031)
            if j in (2,4,6):
                louvres(side,0,-2.435,1.746,.98,.48,5)
            else:
                for x in (-.42,0,.42):
                    side.box((x,-2.456,1.73),(.095,.104,.798),"pipe")
        if j not in (0,4):
            for i in range(-4,5):
                # Open back, let the shoulder itself close it.
                profile=[(-2.34,2.275),(-2.493,2.286),(-2.493,2.446),(-2.436,2.515),(-2.34,2.511)]
                tooth = [[(.184*i+dx,y,z) for y,z in profile] for dx in (-.058,.058)]
                for k in range(4):
                    side.poly([tooth[0][k],tooth[1][k],tooth[1][k+1],tooth[0][k+1]],"pipe")
                side.poly(tooth[0],"iron")
                side.poly(tooth[1][::-1],"iron")
        p.add_part(side,s.kit.R("Z",45*j))
        # Structural posts tuck between the sloping facets. Joints continue over the lip.
        m = s.kit.R("Z",45*j+22.5)
        p.box((0,0,0),(.122,.102,1.505),"casting",matrix=m @ s.kit.T(0,-2.405,1.652) @ s.kit.R("X",5.3))
        p.box((0,-2.559,2.736),(.133,.098,.515),"rim",matrix=m)
        p.box((0,-2.407,2.993),(.131,.34 if j!=5 else .19,.042),"casting",matrix=m)
        p.cyl((0,-2.413,3.031),.048,.051,"bolt",6,matrix=m)


def fan(p,y,name):
    x=-1.55
    round_part(p,x,y,[(.365,2.63),(.398,2.68),(.398,2.919),(.377,2.948),(.341,2.948),
                      (.331,2.927),(.331,2.713)],["iron","rim","pipe","steel","casting","iron"],18,False)
    p.poly(round_row(x,y,.331,2.713,18),"pit")
    p.cyl((x,y,2.746),.081,.066,"casting",10)
    f=s.kit.Part(name,(x,y,2.844))
    for j in range(7):
        m=s.kit.T(x,y,2.843) @ s.kit.R("Z",j*360/7)
        # Swept blades with a pitched leading edge.
        points=[(.065,-.038),(.229,-.116),(.294,-.099),(.303,.007),(.174,.037),(.077,.032)]
        f.poly([m @ s.kit.Vector((u,v,-v*.37)) for u,v in points],"home_blade",.027)
    round_part(f,x,y,[(.092,2.779),(.116,2.82),(.116,2.891),(.085,2.921),(.045,2.921),
                       (.045,2.942)],["casting","yellow_deep","yellow","yellow","iron"],12)
    return f

def shelter():
    p=s.kit.Part()
    structure(p)
    deck(p)
    return [p,fan(p,1.15,"anim_spin_fan"),fan(p,.35,"anim_spin_fan.001")]

# Stroke outlines on a 5 by 7 grid. R has a separate counter.
LETTERS = {
    "S":[(5,7),(0,7),(0,3),(3.6,3),(3.6,1.4),(0,1.4),(0,0),(5,0),
         (5,4.3),(1.4,4.3),(1.4,5.6),(5,5.6)],
    "H":[(0,0),(1.45,0),(1.45,2.9),(3.55,2.9),(3.55,0),(5,0),(5,7),
         (3.55,7),(3.55,4.25),(1.45,4.25),(1.45,7),(0,7)],
    "E":[(0,0),(5,0),(5,1.37),(1.42,1.37),(1.42,2.9),(4.4,2.9),
         (4.4,4.26),(1.42,4.26),(1.42,5.61),(5,5.61),(5,7),(0,7)],
    "L":[(0,0),(5,0),(5,1.42),(1.45,1.42),(1.45,7),(0,7)],
    "T":[(1.78,0),(3.22,0),(3.22,5.55),(5,5.55),(5,7),(0,7),(0,5.55),(1.78,5.55)],
    "R":[(0,0),(1.46,0),(1.46,2.62),(2.36,2.62),(3.65,0),(5.2,0),(3.82,2.69),
         (5,3.4),(5,6.2),(4.25,7),(0,7),(0,5.66),(3.56,5.66),(3.56,3.96),(0,3.96)]
}


def nameboard(p):
    panel=s.kit.Part()
    panel.prism(rect(2.04,.55,.085),-.113,0,"yellow_deep")
    panel.prism(rect(1.944,.475,.06),-.01,.033,"yellow")
    for j,ch in enumerate("SHELTER"):
        def pt(x,y):
            return ((x-2.5)*.041+.261*(j-3),(y-3.5)*.047,.068)
        panel.poly([pt(*q) for q in LETTERS[ch]],"home_type",.036)
        if ch=="R":
            panel.poly([pt(0,3.96),pt(1.46,3.96),pt(1.46,5.66),pt(0,5.66)],"home_type",.036)
    for x in (-.80,.80):
        p.box((x,1.66,2.775),(.113,.256,.28),"casting")
    p.add_part(panel,s.kit.T(0,1.658,2.988) @ s.kit.R("X",24))


def deck(p):
    nameboard(p)
    # Rounded reserve bladder and two cradle straps.
    p.box((0,1.044,2.822),(1.549,.511,.382),"home_red",.125)
    for x in (-.553,.553):
        p.box((x,1.044,2.817),(.068,.531,.427),"home_trim")
    p.prism(rect(1.647,1.146,.1),2.622,2.712,"rim",matrix=s.kit.T(0,.14))
    p.prism(rect(1.51,1.065,.127),2.707,2.825,"home_lid",matrix=s.kit.T(0,.14))
    for j in range(-5,6):
        p.box((j*.119,-.41,2.771),(.066,.144,.134),"steel")
    bent(p,[(-.456,-.586,2.63),(-.456,-.586,2.831),(-.32,-.586,2.858),
            (.32,-.586,2.858),(.456,-.586,2.831),(.456,-.586,2.63)],.037,"bright",7,.145)
    hood=[(-1.449,2.63),(-1.449,2.867),(-1.378,2.985),(-1.281,3.011),
          (-1.089,3.011),(-.978,2.959),(-.927,2.848),(-.927,2.63)]
    p.side_prism(hood[::-1],-.566,.566,"yellow")
    for x in (-.321,0,.321):
        s.sweep(p,[(x,-1.385,2.841),(x,-1.649,2.841),(x,-1.736,2.811),
                 (x,-1.78,2.751),(x,-1.78,2.635)],.071,"steel",8,False)
        p.cyl((x,-1.486,2.841),.093,.095,"iron",8,"Y",caps=False)
    # Cylinder axis runs north-south. Its valve turns down into the deck.
    x=1.444
    bottle=[(-.961,.098),(-.9,.207),(-.804,.301),(-.717,.33),(.471,.33),(.546,.292),(.61,.193),(.637,.08)]
    s._rings(p,[[(x+r*cos(a),y,3.0-r*sin(a)) for a in np.arange(16)*tau/16] for y,r in bottle],
             ["pipe","blue","blue","blue","blue","blue","blue"],True,True)
    for y in (-.553,.286):
        p.box((x,y,2.722),(.724,.176,.169),"casting")
        s._rings(p,[[(x+r*cos(a),y+t,3-r*sin(a)) for a in np.arange(16)*tau/16]
                    for t,r in ((-.061,.324),(-.061,.356),(.061,.356),(.061,.324))],
                 ["yellow_deep","yellow","yellow_deep"],False,False)
    p.cyl((x,-.981,3),.127,.159,"casting",10,"Y")
    bent(p,[(x,-1.02,3),(x,-1.25,3),(1.335,-1.377,2.911),(1.227,-1.434,2.63)],.063,"steel",8,.114)
    for x,y in [(-1.58,-.547),(-1.227,-1.167)]:
        round_part(p,x,y,[(.244,2.632),(.244,2.738),(.207,2.793),(.124,2.793),(.124,2.75)],
                   ["casting","yellow_deep","yellow","rim"],12)
    p.box((1.17,1.103,2.787),(.532,.574,.293),"iron",.052)
    p.box((1.17,1.103,2.948),(.445,.49,.072),"yellow_deep")
    for j in (-1,0,1):
        p.box((1.17+j*.105,1.103,2.991),(.064,.261,.044),"rim")
    round_part(p,.803,-1.127,[(.136,2.628),(.14,2.769),(.106,2.802)],["iron","steel"],10)
    bent(p,[(-1.097,-.155,2.631),(-1.059,-.11,2.847),(-1.059,.274,2.923),
            (-1.059,1.175,2.923),(-1.13,1.37,2.9),(-1.32,1.478,2.817)],.037,"steel",6,.207)
    bent(p,[(-1.991,.81,2.653),(-1.992,.793,2.92),(-1.992,-.05,2.92),
            (-1.904,-.184,2.872),(-1.68,-.213,2.636)],.036,"steel",6,.20)


MODELS = {"kr-shelter-container": (shelter,1024)}
COPIES = {"kr-inactive-shelter": "kr-shelter-container"}


# The item has one mesh. Model it in the same drawing units, then reduce the
# whole assembly. At belt size the bolt rows, grilles and fans live in the skin.
TINY = .145*sqrt(2)/(3.205+.216+.534+.213)
PALETTE.update({"home_tinywall":"bf961d","home_tinydeck":"59534b","home_tinyrim":"bf961d",
                "home_tinydoor":"bf961d","home_tinyblue":"2c4a96","home_tinyleg":"bf961d"})


def miniature_skin(kind):
    def skin(x,y,z,nx,ny,nz):
        x,y,z = x/TINY,y/TINY,z/TINY
        u,edge,r = plating(x,y,z,nx,ny,nz)
        m=c.worn("yellow",.31,.42)(x,y,z,nx,ny,nz)
        if kind=="wall":
            panel=np.maximum(abs(u)-.69,abs(z-1.68)-.554)
            m["dark"]+=.71*groove(panel,.111)+.83*groove(edge,.155)
            m["dark"]+=.60*groove(near(z,.18),.083)*(panel<0)
            lamp=(abs(abs(x)-.743)<.13)&(y<-2)&(abs(z-1.786)<.316)
            m["white"]=.91*lamp
        elif kind=="rim":
            m["dark"]+=np.where(r>1.2,
                .82*groove(edge,.145)+.43*groove(near(u,.249),.094)*groove(z-2.738,.214),
                .65*groove(np.maximum(abs(x),abs(y))-.565,.064))
            m["bare"]=dots(near(u,.264),r-2.22,.068)+.81*dots(near(x,.21),y+.46,.069)
        elif kind=="door":
            m["dark"]+=.84*((abs(x)<.255)&(abs(z-1.98)<.153))
            m["dark"]+=.82*(abs(x)<.249)*(abs(z-1.278)<.231)*groove(near(z,.135),.053)
            m["white"]=(abs(x-.309)<.049)*(abs(z-1.531)<.212)
        elif kind=="leg":
            m["dark"]+=.73*ramp(z,.56,.34)+.44*groove(z-.743,.084)
        elif kind=="blue":
            belt=abs(abs(y+.074)-.427)<.086
            m["colour"][~belt]=c.rgb("blue")
        else:
            rad=np.hypot(x+1.347,abs(y-.569)-.473)
            m=c.bare("iron",.26)(x,y,z,nx,ny,nz)
            m["dark"]+=.81*(rad<.291)
            m["bare"]=.98*groove(rad-.356,.112)+.9*(rad<.143)
            m["dark"]+=.3*groove(near(x,.575),.061)
        if "lift" in m:
            m["lift"]*=TINY
        return m
    return skin


for _kind in ("wall","rim","door","leg","blue","deck"):
    SKINS["home_tiny"+_kind]=miniature_skin(_kind)


def miniature():
    p=s.kit.Part()
    s._rings(p,[octagon(r,h) for r,h in ((2.077,.672),(2.176,.947),(2.331,2.241),(2.407,2.343),
                                         (2.399,2.48),(2.382,2.997),(1.989,2.997),(1.989,2.621))],
             ["casting","home_tinywall","yellow_deep","iron","home_tinyrim","home_tinyrim","casting"],True,False)
    p.poly(octagon(1.989,2.621),"home_tinydeck")
    for a in (45,135,225,315):
        legs=s.kit.Part()
        for sign in (-1,1):
            x=sign*.534
            legs.beam((x,-2.068,1.124),(x,-3.205,.152),.34,.333,"home_tinyleg")
            s._rings(legs,[[(x+u,-3.205+v,h) for u,v in ((-.213,-.216),(.213,-.216),(.213,.216),(-.213,.216))]
                           for h in (0,.174)],"rim",False,True)
        p.add_part(legs,s.kit.R("Z",a))
    plate(p,0,-2.118,1.53,1.186,1.64,.349,.209,"home_trim","rim",.095)
    p.box((0,-2.479,1.541),(.83,.069,1.25),"home_tinydoor")
    p.box((0,1.194,2.856),(1.668,.594,.515),"red")
    p.box((0,-.008,2.71),(1.393,1.355,.22),"home_tinyrim")
    p.cyl((1.353,-.074,2.93),.366,1.751,"home_tinyblue",8,"Y")
    p.box((0,-1.29,2.783),(1.188,.563,.359),"yellow")
    for x in (-.35,0,.35):
        p.poly([(u,y,h) for u,y,h in ((x-.07,-1.882,2.618),(x+.07,-1.882,2.618),
                                     (x+.07,-1.535,2.856),(x-.07,-1.535,2.856))],"bright")
    for y in (.096,1.042):
        round_part(p,-1.347,y,[(.145,2.619),(.128,2.697)],"yellow",5)
    return [p.warp(lambda v:tuple(t*TINY for t in v))]


MODELS["items/kr-shelter"]=(miniature,256)

