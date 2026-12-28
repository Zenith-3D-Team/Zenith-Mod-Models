"""Salvaged ship systems. Generator axes are east, north, up, in tiles."""
from math import cos, sin, pi, tau, radians, sqrt

import numpy as np

import common as c
import shapes as s
from shapes import near, groove, dots, unit, sweep, bent
from common import ramp, noise

Z = (0, 0, 1)
SOUTH = (0, -1, 0)
X = (1, 0, 0)
PALETTE = {
    "wreck_flex": "843f36", "wreck_earth": ("7a5534", .96, 0), "wreck_wire": "a74b50", "wreck_orange": "be682c",
    "wreck_arc": ("345354", .74, .05, "32a8a6", 3.2),
    "wreck_coil": ("6b3f29", .81, .1, "ff842c", 2.1),
    "wreck_ochre": "bf961d", "wreck_char": "654632", "wreck_band": "282522",
    "wreck_bell": "bf961d", "wreck_glass": ("254c47", .48, .1),
    "wreck_ceramic": "c9bf9d", "wreck_screen": ("214343", .74, .04, "43c7be", 1.4),
}
FOOT = np.array([.2, -.1, 0.])
TILT = unit((.217, .159, 1))
U, V, _ = s.frame(TILT)


def soil(x,y,z,nx,ny,nz):
    """Dry ochre on exposed crowns over a moist, granular dark layer."""
    a = noise(x,y,z,8.5)
    b = noise(x,y,z,37)
    split = groove(a+.28*(b-.5)-.396,.055)*ramp(noise(x*4,y*15,z*7),.42,.64)
    crown = ramp(.58*a+.27*b+.28*ramp(z,.008,.157),.30,.72)
    colour = (np.array([85,58,36])+crown[:,None]*[37,27,16])/255
    return {"colour":colour,"tone":1+.43*(b-.5),"dark":.33*split,
            "ao":1-.25*split,"lift":.028*(b-.5)+.022*(a-.5)-.012*split}


def scorched(m,x,y,z,level):
    """Heat-stained primer and grit. Keep the paint above the impact line intact."""
    fleck = noise(x,y,z,14)
    base = noise(x*5,y*5,z*1.6)
    burn = ramp(level+.66*(base-.5)+.29*(fleck-.5),-.058,.034)
    ground = np.array([.373,.232,.137])*(.70+.61*fleck[:,None])
    m["colour"] = m["colour"]*(1-burn[:,None])+ground*burn[:,None]
    m["dark"] += burn*(.16+.57*ramp(base+.21*fleck,.59,.811))
    m["lift"] -= burn*.006
    return m


def pressure_skin(x, y, z, nx, ny, nz):
    m = c.worn("yellow",.55)(x, y, z, nx, ny, nz)
    q = np.column_stack((x, y, z))-FOOT
    a = np.arctan2(q@V, q@U)
    h = q@TILT
    scorched(m,x,y,z,.703-h+.104*np.sin(9*a)+.061*np.cos(17*a))
    u = near(a, pi/4, pi/8)*.85
    v = near(h, .74, .23)
    seam = np.maximum(groove(u, .036), groove(v, .03))
    bolt = np.maximum(dots(abs(u)-.068, near(h, .16), .034),
                      dots(near(a, pi/16)*.85, abs(v)-.064, .031))
    m["dark"] += .81*seam + .23*groove(abs(u), .095)
    m["lift"] += .021*bolt - .018*seam
    m["bare"] = .82*bolt
    m["ao"] = 1-.51*seam
    m["tone"] *= 1+.078*np.sin(np.floor((a+pi/8)*4/pi)*11)
    return m


def band_skin(x, y, z, nx, ny, nz):
    q = np.column_stack((x, y, z))-FOOT
    a = np.arctan2(q@V, q@U)
    h = q@TILT
    m = c.bare("rim", .28)(x,y,z,nx,ny,nz)
    m["bare"] = .69*dots(near(a, pi/12)*.87, h-.963, .034)
    m["lift"] += .015*m["bare"]
    return m


SKINS = {"wreck_earth": soil, "wreck_ochre": pressure_skin, "wreck_band": band_skin,
         "yellow": c.worn("yellow",.55), "yellow_deep": c.worn("yellow_deep",.55),
         "wreck_flex": c.bare("red",.13), "wreck_char": c.bare("iron", .85), "wreck_wire": c.bare("red", .10)}


def turned(p, base, axis, profile, mats, n, end=False, start=False, angle=0):
    """Profile may double back down the inside of an aperture."""
    u, v, d = s.frame(axis)
    radial = [u*cos(a)+v*sin(a) for a in np.arange(n)*tau/n+angle]
    rings = [[np.asarray(base) + d*h + r*t for t in radial] for r,h in profile]
    s._rings(p, rings, mats, start, end)


def earth(centre, half, seed, bounds, square=0., yaw=0):
    """The outer apron, high break and lower westward wash share smooth normals."""
    bank = s.kit.Part("furrow")
    bank.sharp_angle = 128
    rand = np.random.default_rng(seed).uniform
    limit = np.asarray(bounds)-.015

    def mound(at, radii, n, yaw, square, lower):
        at = np.asarray(at)
        a = (np.arange(n)+rand(-.155,.155,n))*tau/n
        v = np.stack((np.cos(a),np.sin(a)),axis=1)
        v *= (1+square*(1/np.max(abs(v),axis=1)-1))[:,None]*radii
        v = v @ np.array([[cos(yaw),sin(yaw)],[-sin(yaw),cos(yaw)]])
        length = np.linalg.norm(v,axis=1)
        direction = v/length[:,None]
        # Ease long tongues inwards near a footprint limit. No cut-off edges.
        room = np.min((limit-at*np.sign(direction))/np.maximum(abs(direction),1e-8),axis=1)
        wave = .046*np.sin(5*a+seed)+.057*np.sin(13*a+.51)+.052*np.sin(21*a-.73)
        reach = length+wave+rand(-.05,.061,n)+.036*np.sin(8*a)
        against = room-.16
        reach = np.where(reach>against,against+.15*np.tanh((reach-against)/.165),reach)
        crest = np.minimum(reach-.265,length-(.245 if lower else .35)+rand(-.07,.055,n))
        crest = np.maximum(.066,crest)
        height = (.52 if lower else 1)*(.171+.041*np.sin(7*a)+rand(-.04,.04,n))
        def row(r,h):
            return np.column_stack((at+direction*r[:,None],np.broadcast_to(h,(n,))))
        apron = np.maximum(reach-.158,crest+.024)
        rows = [row(reach,0),row(apron,rand(.002,.008,n))]
        if not lower and seed in (54,197):
            rows.append(row(.54*apron+.46*crest,height*rand(.19,.68,n)))
        rows.append(row(crest,height))
        if lower:
            rows.append([(*at,.044)])
        else:
            rows.append(row(crest*.61,0))
        # Split each outer edge into a shallow round lobe. The outer
        # 0.158 tiles never rise above 0.008, even on the larger tongues.
        rim=rows[0]
        material=bank._mat_index("wreck_earth")
        edges=[bank.bm.verts.new(tuple(q)) for q in rim]
        inner=[bank.bm.verts.new(tuple(q)) for q in rows[1]]
        for i in range(n):
            j=(i+1)%n
            out=unit(direction[i]+direction[j])
            q=(rim[i]+rim[j])/2
            q[:2] += out*rand(.014,.052)
            q[:2] = np.clip(q[:2],-limit,limit)
            tip=bank.bm.verts.new(tuple(q))
            for points in ([edges[i],tip,inner[i]], [tip,edges[j],inner[j]], [inner[i],tip,inner[j]]):
                bank.bm.faces.new(points).material_index=material
        for ring in rows[2:]:
            nxt=[bank.bm.verts.new(tuple(q)) for q in ring]
            for i in range(n):
                j=(i+1)%n
                face=[inner[i],inner[j],nxt[j%len(nxt)]]
                if len(nxt)>1:
                    face.append(nxt[i])
                bank.bm.faces.new(face).material_index=material
            inner=nxt
        return rim,direction

    rim,out = mound(centre,half,62,yaw,square,False)
    trail = np.array(centre)-np.array([cos(yaw),sin(yaw)])*(half[0]-.06)
    trail[0] = max(trail[0],-limit[0]+.33)
    mound(trail,(.574,.407),19,yaw+.12,.07,True)
    # Loose clods in three grades, including fines beyond the skirt.
    for j in range(26):
        k = int((j+rand(.03,.95))*len(rim)/26)
        radius = (.025,.041,.067)[j%3]*rand(.76,1.13)
        pos = rim[k,:2]+out[k]*rand(.012,.25-radius)
        if np.any(abs(pos)+radius>limit):
            pos = rim[k,:2]-out[k]*rand(.06,.13)
        if np.any(abs(pos)+radius>limit):
            continue
        angles = np.arange(5)*tau/5+rand(0,pi)
        foot = [(*(pos+radius*rand(.62,1)*np.array([cos(a),sin(a)])),0) for a in angles]
        point = (*(pos+radius*rand(-.22,.22,2)),radius*rand(.63,1.23))
        s._rings(bank,[foot,[point]],"wreck_earth",False,False)
    return bank


def set_stance(parts, matrix):
    """Apply the impact angle to the vertices and axles, keeping glTF nodes straight."""
    for part in parts:
        part.transform(matrix)
        if part.name.startswith(("anim_bob","anim_spin","anim_roll")):
            part.pivot = matrix @ part.pivot


def seat(p):
    """Clip buried faces on the actual ground plane, sharing new vertices at the cut."""
    shell = s.kit.Part(p.name)
    shell.sharp_angle = p.sharp_angle
    kept = {}
    def vertex(key, xyz):
        if key not in kept:
            kept[key] = shell.bm.verts.new(tuple(xyz))
        return kept[key]
    for face in p.bm.faces:
        ring = []
        for a,b in zip(face.verts,face.verts[1:]+face.verts[:1]):
            if a.co.z >= 0:
                ring.append(vertex(a,a.co))
            if a.co.z*b.co.z < 0:
                q = a.co.lerp(b.co,a.co.z/(a.co.z-b.co.z))
                ring.append(vertex(frozenset((a,b)),(q.x,q.y,0)))
        if len(ring)>2:
            shell.bm.faces.new(ring).material_index = shell._mat_index(p.mats[face.material_index])
    return shell


def soil_level(bank,at):
    """Vertical intersection with the highest soil facet under a lead."""
    z=0.
    for face in bank.bm.faces:
        xyz=np.array([v.co.v for v in face.verts])
        if np.any(at<xyz[:,:2].min(0)) or np.any(at>xyz[:,:2].max(0)):
            continue
        for j in range(1,len(xyz)-1):
            a,b,c0=xyz[[0,j,j+1]]
            basis=np.column_stack((b-a,c0-a))
            if abs(np.linalg.det(basis[:2]))<1e-9:
                continue
            w=np.linalg.solve(basis[:2],at-a[:2])
            if min(w)>=0 and w.sum()<=1:
                z=max(z,a[2]+basis[2]@w)
    return z


def reactor():
    p = s.kit.Part()
    lights = s.kit.Part("anim_glow_spark")
    bank = earth((.09,-.063),(1.392,1.208),761,(2,1.5))
    # The base was dragged through soil. Clip the skirt to the ground before
    # adding the cooling jacket, which has its own recessed inner wall.
    tank = s.kit.Part()
    turned(tank, FOOT, TILT,
           [(.78,-.26),(.87,.21),(.87,.28),(.828,.32),(.834,.81),
            (.87,.85),(.87,1.06),(.84,1.10),(.83,1.33),(.76,1.41),
            (.80,1.43),(.80,1.53),(.744,1.585),(.60,1.585),(.565,1.53),
            (.565,1.30),(.28,1.30)],
           ["wreck_char","casting","iron","wreck_ochre","iron","wreck_band",
            "iron","wreck_ochre","yellow_deep","casting","pipe","steel","pipe","bright",
            "rim","pit"], 20, True)
    p.add_part(tank.warp(lambda v:(v.x,v.y,max(0,v.z))))
    turned(lights,FOOT,TILT,[(.56,1.41),(.56,1.465),(.53,1.465)],"wreck_arc",20)
    for i in range(16):
        a = i*tau/16
        d = U*cos(a)+V*sin(a)
        t = V*cos(a)-U*sin(a)
        def fin(r, h, w):
            return FOOT+d*r+TILT*h+t*w
        p.poly([fin(.332,1.30,-.03),fin(.545,1.30,.016),fin(.545,1.532,.016),
                fin(.332,1.487,-.03)],"iron" if i%4 else "pipe",.028)
    for a in np.arange(10)*tau/10:
        base=FOOT+TILT*1.581+.676*(U*cos(a)+V*sin(a))
        turned(p,base,TILT,[(.043,0),(.034,.027)],"bolt",5,True)
    # Paired returns with ferrules, folded under the skid.
    for a in (-.93,-.65):
        d = U*cos(a)+V*sin(a)
        def loc(r,h):
            return FOOT+d*r+TILT*h
        pts=[loc(.81,.95),loc(1.016,.95),loc(1.10,.86),loc(1.10,.59),
             loc(1.13,.37),loc(1.045,.23),loc(.77,.21)]
        bent(p,pts,.081,"steel",7,.17,(.7,),"iron",1.28)
        turned(p,loc(.83,.95),d,[(.143,0),(.143,.08),(.108,.107)],["casting","pipe"],8,True)
    # The band closes over a three-piece catch on the impact side.
    catch = s.kit.Part()
    catch.box((0,-.863,.962),(.236,.063,.245),"casting")
    catch.box((0,-.905,.962),(.124,.048,.184),"pipe")
    for h in (.91,1.018):
        catch.cyl((0,-.938,h),.038,.031,"bolt",6,"Y")
    p.add_part(catch.warp(lambda v:FOOT+TILT*v.z+U*v.x+V*v.y))
    # A sharp change of axis at the broken neck.
    neck = FOOT+TILT*1.295
    axis = unit((.37,.205,1))
    turned(p,neck,axis,[(.24,0),(.24,.26),(.183,.33),(.183,.55),
                        (.268,.59),(.288,.64),(.277,.98),(.226,1.05),
                        (.226,1.105),(.19,1.124),(.19,1.31),(.25,1.365),(.25,1.42)],
           ["rim","pipe","yellow","iron","yellow","yellow","yellow_deep",
            "steel","pipe","rim","pipe","iron"],12)
    for h in (1.13,1.205,1.28):
        turned(p,neck,axis,[(.182,h),(.237,h+.012),(.237,h+.043),(.182,h+.056)],
               ["iron","steel","pipe"],9)
    # A dark ceramic insulator under a split, dented cap.
    head = neck+axis*1.405
    u,v,d = s.frame(axis)
    turned(p,head,d,[(.241,-.015),(.236,.085),(.186,.152),(.105,.177)],"casting",10,True)
    for i in range(3):
        arc = np.linspace(i*tau/3+.05,(i+1)*tau/3-.044,6)
        rows=[]
        for r,h in ((.26,0),(.26,.099),(.207,.17),(.095,.205),(.083,.154)):
            rows.append([head+d*(h+.023*sin(3.2*a+i))+r*(cos(a)*u+sin(a)*v) for a in arc])
        for k in range(4):
            for j in range(5):
                p.poly([rows[k][j],rows[k][j+1],rows[k+1][j+1],rows[k+1][j]],("pipe","steel","bright","iron")[k])
        for j in (0,-1):
            edge=[row[j] for row in rows]
            for a,b in zip(edge,edge[1:]):
                p.poly([a,b,head+.86*(b-head)-.021*d,head+.86*(a-head)-.021*d][::-1 if j else 1],"iron")
    # Snapped leads spring clear of the insulators.
    for i,(mat,control,tip) in enumerate([
        ("green",(-.58,.06,.075),(-.442,.02,.307)),
        ("wreck_wire",(-.275,-.414,.14),(-.075,-.40,.347)),
        ("wreck_orange",(.54,-.14,-.095),(.495,-.115,.193))]):
        m = np.array(control)
        end = head+tip
        bent(p,[head+.14*unit(m)-d*.09,head+.82*m-d*.1,head+m,end],.026,mat,5,.135)
        p.sphere(end,.058,"wreck_ceramic",6,3)
        a = head+.115*d+.135*unit(m)
        bolt = [a,a+.36*(end-a)+[.036,.036,.052],a+.61*(end-a)+[-.032,-.036,-.027],end]
        sweep(lights,bolt,[.015,.019,.012,.008],"wreck_arc",4,False)
    # A torn conduit with an open, uneven mouth.
    q = np.array([.87,-.56,.44])
    f,g,d = s.frame((.78,-.5,-.27))
    rows=[]
    for r,h in ((.18,-.16),(.19,.095),(.157,.153),(.157,.428),(.11,.428),(.11,.16)):
        rows.append([q+d*(h+(.045*sin(4.3*a) if h>.4 else 0))+r*(f*cos(a)+g*sin(a))
                     for a in np.arange(10)*tau/10])
    s._rings(p,rows,["rim","iron","rim","pipe","pit"],False,True)
    # Three unequal lengths of cable sag out of the cut conduit and settle
    # onto the granular bank. Follow the triangulated soil beneath each bend.
    trails=[
        [(1.314,-.974,.178),(1.318,-1.087,.064),(1.476,-1.219,.018),
         (1.692,-1.164,.018),(1.827,-1.197,.018)],
        [(1.447,-.849,.174),(1.54,-.859,.057),(1.536,-1.011,.018),
         (1.678,-1.054,.018),(1.884,-.947,.018)],
        [(1.419,-.716,.203),(1.533,-.646,.081),(1.608,-.751,.018),
         (1.788,-.818,.018),(1.865,-.735,.018)]]
    for i,trail in enumerate(trails):
        path=s.smooth([q+d*.304+f*(i-1)*.047,q+d*.486+f*(i-1)*.069,*trail],.082)
        for point in path:
            point[2]=max(point[2],soil_level(bank,point[:2])+.019)
        sweep(p,path,[.019]*(len(path)-1)+[.012],["wreck_flex"]*(len(path)-2)+["copper"],4)
    # Torn outer jacket, a folded edge and two broken off oil lines.
    for x,y,w,h,ang,mat in [(-1.62,-.35,.64,.49,-13,"yellow"),(-.975,.39,.60,.38,22,"wreck_char"),
                              (-1.48,.27,.41,.29,-26,"steel"),(-1.11,-.765,.38,.35,-32,"yellow_deep")]:
        shard=s.kit.Part()
        shard.poly([(-.5*w,-.45*h,.038),(.32*w,-.5*h,.056),(.47*w,-.13*h,.15),
                    (.23*w,.12*h,.186),(.5*w,.32*h,.233),(-.37*w,.5*h,.198)],mat,.042)
        shard.poly([(-.5*w,-.45*h,.038),(-.37*w,.5*h,.198),(-.32*w,.33*h,.02),
                    (-.4*w,-.41*h,0)],"iron",.023)
        if w>.6:
            shard.beam((-.27,-.17,.078),(.235,-.193,.088),.074,.061,"casting")
            for xx in (-.21,.127):
                shard.bolt((xx,-.18,.121),"bolt",.034,.025)
        shard.warp(lambda a:(a.x,a.y,max(a.z,0)))
        p.add_part(shard,s.kit.T(x,y) @ s.kit.R("Z",ang))
    for i in range(2):
        bent(p,[(-.61,.025+i*.21,.17),(-.89,-.10+i*.18,.22),(-1.34,-.074+i*.13,.079),
                (-1.56+i*.16,.002+i*.145,.098)],.055,"pipe",6,.2,(.65,),"iron")
    return [p,lights,bank]


MODELS = {"kr-spaceship-reactor": (reactor,1024)}


# --- Flight computer -------------------------------------------------------

BELL_ANGLE = radians(12)


def bell_skin(x,y,z,nx,ny,nz):
    """Count fasteners in the tipped hull's frame, so the runs stay vertical."""
    dx,dy,dz = x-1.2,y+.10,z-.6
    u = dx*cos(BELL_ANGLE)+dz*sin(BELL_ANGLE)
    h = dz*cos(BELL_ANGLE)-dx*sin(BELL_ANGLE)+.8
    a = np.arctan2(dy,u)
    apart = abs(near(a,pi/4,pi/8))*np.hypot(u,dy)
    seam = np.minimum(abs(h-.55),abs(h-1.407))
    line = np.maximum(groove(seam,.027),groove(apart,.038))
    bolts = np.maximum(dots(apart-.115,near(h,.149),.038),
                       dots(near(a,pi/28)*1.54,abs(seam)-.077,.037))
    m = c.worn("yellow",.55)(x,y,z,nx,ny,nz)
    panel = np.floor((a+pi/8)/(pi/4))
    # Replacement armour, in primer and bare steel, interrupts the yellow skin.
    steel = ((panel==0)&(h<1.407)) | ((panel==-3)&(h>1.407))
    primer = ((panel==3)|(panel==-1)) & (h<.55)
    m["colour"][steel] = m["colour"][steel].mean(axis=1)[:,None]*[1.12,1.08,1.01]
    m["colour"][primer] *= [.58,.49,1.24]
    west = ramp(x,2.25,.11)
    tongues = noise(x*6.3,y*6.3,z*1.4)
    tide = .658+.567*west+1.16*(tongues-.477)+.135*np.sin(13*a)+.059*np.cos(23*a)
    scorched(m,x,y,z,tide-z)
    grime=ramp(tide-z,.32,-.02)*ramp(tide-z,-.205,-.017)
    m["rust"]+=.36*grime
    m["lift"]+=.009*grime
    m["lift"] += .028*bolts-.016*line
    m["bare"] = .83*bolts
    m["dark"] += .81*line+.32*groove(apart,.146)+.22*groove(seam,.114)
    m["ao"] = 1-.34*line
    return m


SKINS["wreck_bell"] = bell_skin


def porthole(p,angle,lid=False):
    """Forged flange, six bolt heads and one cover thrown off its seat."""
    d = np.array([cos(angle),sin(angle),0])
    t = np.array([-sin(angle),cos(angle),0])
    centre = d*1.459+[0,0,1.014]
    turned(p,centre,d,[(.333,0),(.349,.171),(.314,.212),(.227,.212),(.207,.159)],
           ["casting","pipe","steel","iron"],14,False)
    p.poly([centre+.159*d+.207*(cos(a)*t+sin(a)*np.asarray(Z))
            for a in np.arange(14)*tau/14],"pit")
    for j in range(6):
        a = j*tau/6
        bolt = centre+.211*d+.274*(cos(a)*t+sin(a)*np.asarray(Z))
        head=[bolt+.04*(cos(v)*t+sin(v)*np.asarray(Z)) for v in np.arange(6)*tau/6]
        s._rings(p,[head,[bolt+.043*d]],"bolt",False,False)
    if lid:
        hinge=centre+.291*t+.151*d
        p.tube(hinge-[0,0,.131],hinge+[0,0,.131],.058,"iron",6)
        across=unit(.59*t+.78*d-[0,0,.28])
        pivot = hinge+.24*across
        normal=unit(np.cross(across,[0,0,1]))
        turned(p,pivot,normal,[(.211,-.064),(.237,-.038),(.237,.025),(.209,.048),(.173,.048),
                               (.151,.026)],["iron","yellow_deep","yellow","pipe","iron"],12,True,True)


def impact_bell(bell):
    """Two buckled bays and an exposed recessed bulkhead on the southwest."""
    profile=[(1.425,-.36),(1.594,.409),(1.58,.526),(1.604,.905),(1.539,1.324),
             (1.405,1.597),(1.169,1.821),(1.158,1.882),(1.158,1.978),(1.102,2.027),
             (.963,2.027),(.949,1.846)]
    skins=["wreck_char","iron"]+["wreck_bell"]*4+["casting","pipe","steel","iron","rim"]
    # Each panel spans three strips. Fold back the edges onto the black recess.
    panel=s.bmesh.new()
    mats=sorted(set(skins+["pit"]))
    rows=[]
    for k,(r,h) in enumerate(profile):
        row=[]
        for j in range(24):
            a=pi/8+j*tau/24
            dent=0
            if j in (1,2,10,11) and 2<k<6:
                dent={1:(.032,.184,.113),2:(.151,.091,.014),
                      10:(.148,.206,.093),11:(.054,.148,.018)}[j][k-3]
            if j in (13,14) and k in (3,4,5):
                dent=.324
            row.append(panel.verts.new(((r-dent)*cos(a),(r-dent)*sin(a),h-.23*dent)))
        rows.append(row)
    for k,mat in enumerate(skins):
        for j in range(24):
            i=(j+1)%24
            paint=mat
            if 12<=j<15 and 2<=k<6:
                paint="pit" if j==13 else "rim"
            face=panel.faces.new([rows[k][j],rows[k][i],rows[k+1][i],rows[k+1][j]])
            face.material_index=mats.index(paint)
    panel.faces.new(rows[-1]).material_index=mats.index("rim")
    bell.merge(panel,None,mats=mats)
    panel.free()
    for j in range(8):
        a=pi/8+j*pi/4
        d=np.array([cos(a),sin(a),0])
        pts=[d*(r+.001)+[0,0,z] for r,z in profile[2:7]]
        side = np.array([-sin(a),cos(a),0])
        rows = [[q-.063*side-.018*d, q+.052*d, q+.063*side-.018*d] for q in pts]
        s._rings(bell,rows,"wreck_char" if j%3 else "pipe",False,False)
    for j in (-1,0,1):
        a=-3*pi/4+j*.119
        d=np.array([cos(a),sin(a),0])
        sweep(bell,[r*d+[0,0,h] for r,h in ((1.553,.509),(1.354,.896),(1.284,1.311),
                                            (1.171,1.555),(1.138,1.815))],
              .057,"iron" if j else "wreck_char",5,False)
    for a in (-pi/2,-pi/4,pi/2):
        porthole(bell,a,a==-pi/4)


def observatory(bell,glow):
    s.kit.ALPHA["wreck_glass"]=.50
    # One continuous skin of smoked glass, held between eight box ribs.
    profile=[(1.047,1.963),(1.018,2.229),(.893,2.504),(.649,2.711),(.361,2.797)]
    turned(bell,(0,0,0),Z,profile,"wreck_glass",16,angle=pi/8)
    turned(bell,(0,0,0),Z,[(.408,2.74),(.408,2.842),(.353,2.879),(.263,2.879),(.247,2.817)],
           ["yellow_deep","yellow","yellow","iron"],12)
    bell.poly([(.253*cos(a),.253*sin(a),2.817) for a in np.arange(16)*tau/16],"wreck_glass")
    for j in range(8):
        a = j*pi/4+pi/8
        d = np.array([cos(a),sin(a),0])
        t = np.array([-sin(a),cos(a),0])
        rings=[]
        for k,(r,h) in enumerate(profile):
            n = unit(d*cos(k*.363)+np.array(Z)*sin(k*.363))
            q = d*r+np.array(Z)*h
            rings.append([q+t*u+n*v for u,v in ((-.059,.057),(.059,.057),(.059,-.038),(-.059,-.038))])
        s._rings(bell,rings,"yellow",False,False)
    # Paired banks of instruments with a beam from each reader to the centre.
    turned(bell,(0,0,1.839),Z,[(.194,0),(.194,.306),(.138,.372),(.086,.436)],
           ["casting","copper","pipe"],10,True)
    glow.cyl((0,0,2.306),.065,.135,"wreck_screen",8)
    for i in (-1,1):
        x=i*.514
        bell.box((x,.086,2.02),(.466,.587,.348),"iron")
        m=s.kit.T(x,.106,2.219) @ s.kit.R("X",29)
        bell.box((0,0,0),(.445,.442,.129),"rim",matrix=m)
        glow.box((0,0,.073),(.349,.345,.025),"wreck_screen",matrix=m)
        for u in (-.11,.06):
            bell.tube((x+u,-.192,2.075),(x+u,-.324,2.303),.029,"bright",5,caps=False)
            bell.cyl((x+u,-.327,2.312),.058,.124,"wreck_orange",5,"X")
        glow.tube((0,0,2.338),(x,.172,2.318),.016,"wreck_arc",4,caps=False)
        glow.tube((0,0,2.351),(x,-.017,2.25),.011,"wreck_arc",4,caps=False)


def broken_hull(p):
    # Charred depth between the sprung skins. Each tongue curls a different way.
    edge = [(-1.31,-.353,.804),(-1.12,-.674,.842),(-.72,-.665,.774),(-.21,-.60,1.12),
            (-.072,.276,1.303),(-.48,.728,1.11),(-.92,.64,1.22),(-1.203,.408,.93),(-1.18,.03,.815)]
    def lip(f,drop):
        return [(-.69+(x+.69)*f,y*f,h-drop) for x,y,h in edge]
    rows = [[(x,y,.064) for x,y,h in edge],edge,lip(.81,-.043),lip(.74,.058),lip(.72,.48)]
    s._rings(p,rows,["casting","wreck_char","pipe","rim"],False,True)
    for j in range(5):
        x=-1.01+.117*j
        p.box((x,-.057,.736+.039*j),(.053,.738,.286),"iron",rz=7)
    bent(p,[(-1.243,-.17,.864),(-1.126,-.352,1.049),(-.917,-.486,.899),
            (-.696,-.511,.863),(-.46,-.488,.967),(-.228,-.402,1.175)],.035,"wreck_flex",5,.123)
    sweep(p,[(-1.28,.23,.773),(-1.083,.283,1.11),(-.795,.217,1.052),
             (-.527,.001,1.194),(-.29,-.033,1.135)],.043,"pipe",5)
    for j in range(7):
        a=pi*.54+j*.408
        d=np.array([cos(a),sin(a),0])
        t=np.array([-sin(a),cos(a),0])
        q=np.array([-.196,.022,.81])
        h = [1.42,1.75,1.546,.98,1.121,.723,.841][j]
        def tear(r,w,z):
            return q+r*d+w*t+[0,0,z-.81]
        root=[tear(.45,-.201,.321),tear(.55,.217,.341)]
        bend=[tear(.87,-.191,.807),tear(.86,.203,.782)]
        end=[tear(1.10,-.21,h-.12),tear(1.33,-.052,h),tear(1.18,.038,h-.21),tear(1.27,.151,h-.054)]
        mat="bright" if j in (2,4,6) else "yellow"
        p.poly(root+bend[::-1],mat,.067)
        p.poly(bend+end[::-1],mat,.065)
    for j in range(3):
        a = j*.214
        # Snapped corrugated hoses, still gripped at the bulkhead.
        p.cyl((-1.242,.153-a,.796),.143,.12,"iron",6,"X",caps=False)
        s.hose(p,[(-.954,.185-a,.707),(-1.29,.129-a,.823),(-1.57,.043-a,.636),
                  (-1.746,-.18-a,.255),(-1.85,-.346-a,.091)],.094,"pipe","casting",.29,5)
    for j in range(2):
        off=.282*j
        bent(p,[(-1.336,-.235+off,.535),(-1.289,-.639+off,.242),
                (-.954,-1.086+off,.136),(-.479,-1.073+off,.241),
                (-.208,-.919+off,.723),(.022,-.746+off,1.037)],.061,
             ("pipe","steel")[j],6,.27,(.69,),"casting")
    for j in range(2):
        sweep(p,[(-1.06,.2,.76),(-1.337,.359+j*.087,.479),(-1.61,.38+j*.152,.135),
                 (-1.713,.169+j*.089,.043),(-2.019,.126+j*.124,.025)],.024,"wreck_flex",4)
    # Thick crashed duct, coupling, and the sheared-off square gland.
    bent(p,[(.38,-1.144,.864),(-.164,-1.429,.937),(-.43,-1.501,.878),
            (-.68,-1.487,.681),(-.777,-1.469,.394),(-.928,-1.452,.256),
            (-1.192,-1.431,.217)],.165,"pipe",8,.235,(.14,.78),"bright",1.19)
    m=s.kit.T(-1.197,-1.431,.253) @ s.kit.R("Y",-81) @ s.kit.R("Z",7)
    p.prism([(-.208,-.251),(.161,-.251),(.22,-.113),(.199,.17),(.113,.278),
             (-.071,.241),(-.116,.149),(-.222,.21)],-.061,.063,"yellow",matrix=m)
    p.cyl((0,0,.069),.155,.026,"rim",12,matrix=m)
    for x in (-.15,.15):
        p.cyl((x,-.181,.073),.036,.044,"bolt",6,matrix=m)
    tray=s.kit.Part()
    tray.box((0,0,.036),(.755,.492,.071),"bright")
    for side in (-1,1):
        tray.box((0,side*.224,.093),(.756,.044,.115),"steel")
    tray.box((.353,0,.079),(.044,.411,.104),"pipe")
    p.add_part(tray,s.kit.T(-2.28,.8,0) @ s.kit.R("Z",-22))


def computer():
    p=s.kit.Part()
    glow=s.kit.Part("anim_glow_beams")
    bank = earth((.662,-.064),(2.504,1.846),205,(3,2))
    bell=s.kit.Part()
    impact_bell(bell)
    observatory(bell,glow)
    m=s.kit.T(1.2,-.1,.6) @ s.kit.R("Y",-12) @ s.kit.T(0,0,-.8)
    p.add_part(seat(bell.transform(m)))
    glow.transform(m)
    broken_hull(p)
    # The aerial's threaded socket is bedded in the eastern shoulder.
    p.cyl((2.469,-.329,1.399),.145,.579,"casting",9)
    p.cyl((2.469,-.329,1.679),.167,.075,"yellow",9)
    sweep(p,[(2.469+.074*cos(a),-.329+.074*sin(a),1.69+.512*a/(tau*2.6))
             for a in np.linspace(0,2.6*tau,19)],.023,"bright",4)
    p.sphere((2.409,-.373,2.227),.058,"copper",6,3)
    return [seat(p),glow,bank]


MODELS["kr-spaceship-research-computer"] = (computer,1024)


# --- Salvaged machine tools ------------------------------------------------

def gear(p,x,y,z,r,h,count,open_web=False):
    """A coarse spur gear, with a spoked web on the large driven wheels."""
    outline=[]
    for j in range(count):
        for f,k in ((-.37,.777),(-.21,1),(.21,1),(.37,.777)):
            a=tau*(j+f)/count
            outline.append((x+r*k*cos(a),y+r*k*sin(a)))
    if open_web:
        inner=[(x+(u-x)*.56/radius,y+(v-y)*.56/radius)
               for (u,v),radius in zip(outline,[.777,1,1,.777]*count)]
        rows=[[(u,v,l) for u,v in ring] for ring,l in
              ((inner,z),(outline,z),(outline,z+h),(inner,z+h),(inner,z))]
        s._rings(p,rows,["iron","pipe","steel","casting"],False,False)
        for j in range(5):
            a=j*tau/5
            p.beam((x,y,z+h*.51),(x+.655*r*cos(a),y+.655*r*sin(a),z+h*.51),.20*r,.84*h,"pipe")
    else:
        p.prism(outline,z,z+h,"pipe")
        turned(p,(x,y,z+h),Z,[(r*.52,0),(r*.47,.018),(r*.226,.018),(r*.226,.039)],
               ["casting","iron","bright"],7,True)
        return
    turned(p,(x,y,z),Z,[(.305*r,0),(.305*r,h+.035),(.181*r,h+.035),(.181*r,h+.052)],
           ["iron","bright","copper"],9,True)


def hood_skin(x,y,z,nx,ny,nz):
    m=c.worn("yellow",.55)(x,y,z,nx,ny,nz)
    seam=np.minimum(abs(near(y,.572,.093)),abs(near(x,.72,.117)))
    bolts=dots(near(x,.14),abs(near(y,.572,.093))-.05,.028)
    m["dark"]+=.66*groove(seam,.023)
    m["bare"]=.77*bolts
    m["lift"]+=.021*bolts-.015*groove(seam,.026)
    return m


def casting_skin(x,y,z,nx,ny,nz):
    m=c.bare("steel",.61)(x,y,z,nx,ny,nz)
    edge=groove(z-.245,.041)
    low=ramp(z,.69,.09)
    m["dark"]+=.49*edge+.34*low
    m["rust"]+=.29*low
    m["lift"]-=.016*edge
    return m


PALETTE.update({"wreck_hood":"bf961d","wreck_cast":"85817b"})
SKINS.update({"wreck_hood":hood_skin,"wreck_cast":casting_skin})


def louver_panel(p,m,w,d,rows):
    """Punched slots. Thin pressed lips turned up over the openings."""
    p.box((0,0,-.051),(w,d,.102),"wreck_hood",.033,matrix=m)
    for j in range(rows):
        y=(j-(rows-1)/2)*d/(rows+1)
        p.poly([m @ s.kit.Vector((u,y+v,.004)) for u,v in ((-.36*w,-.037),(.36*w,-.037),(.36*w,.036),(-.36*w,.036))],"rim")
        profile=[(y-.025,.009),(y+.044,.039),(y+.067,.014),(y+.067,-.008)]
        p.poly([m @ s.kit.Vector((u,profile[k][0],profile[k][1])) for u,k in
                ((-.365*w,0),(.365*w,0),(.365*w,1),(-.365*w,1))],"yellow_deep",.012)


def bent_press(p):
    """Single thick folded bonnet, with the near free edge ripped back."""
    p.box((-1.018,.013,.416),(1.10,1.062,.666),"casting",.086)
    section=[(-1.706,.48),(-1.625,.733),(-1.405,.953),(-1.274,1.015),
             (-1.143,1.008),(-.639,.842),(-.53,.794)]
    jag=[-.469,-.61,-.541,-.675,-.623,-.51,-.56]
    sag=[-.11,-.182,-.105,-.225,-.076,-.173,-.085]
    # The last fold wraps down in front of the broken fasteners.
    strips=[]
    for k,(x,z) in enumerate(section):
        strips.append([(x,jag[k],z+sag[k]),(x,-.446,z),(x,.573,z-.044),
                       (x,.573,z-.134),(x,-.397,z-.092),(x,jag[k]+.062,z+sag[k]-.062)])
    # Cross sections go round +X in the Y/Z plane.
    s._rings(p,[row[::-1] for row in strips],"wreck_hood",True,True)
    for j in range(2):
        for k in range(5):
            x=-1.392+.163*k
            y=j*.459-.383
            def hood(u,v,h):
                k0=np.searchsorted([a[0] for a in section],u)-1
                a,b=section[k0:k0+2]
                return (u,v,a[1]+(b[1]-a[1])*(u-a[0])/(b[0]-a[0])-.0432*(v+.446)+h)
            p.poly([hood(x+u,y+v,.008) for u,v in
                    ((0,0),(.084,0),(.084,.353),(0,.353))],"rim")
            p.poly([hood(x+u,y+v,h) for u,v,h in
                    ((.051,-.003,.041),(.102,-.003,.001),(.102,.353,.001),(.051,.353,.041))],
                   "yellow_deep",.014)
    base=(-1.186,-.301,.568)
    prof=[(.306,0),(.332,.108)]
    mats=["iron"]
    for j in range(4):
        h=.139+.103*j
        prof.extend([(.345,h),(.345,h+.042),(.285,h+.059),(.285,h+.082)])
        mats.extend(["pipe","steel","iron","casting"])
    prof.extend([(.298,.59),(.232,.643),(.135,.643),(.132,.688),(.089,.706)])
    mats.extend(["iron","pipe","casting","pipe","bright"])
    turned(p,base,SOUTH,prof,mats,10,True)
    for j in range(2):
        y=.149*j
        bent(p,[(-1.433,-.304+y,.653),(-1.676,-.511+y,.682),
                (-1.733,-.721+y,.542),(-1.596,-.796+y,.413),
                (-1.473,-.853+y,.31)],.059,"rim",6,.146,(.31,),"pipe")


def shoes(p):
    """A pair of rocker castings, lofted through elliptical sections along the keel."""
    for side in (-1,1):
        y = side*.37
        stations=[(.362,.35,.093,.125),(.443,.349,.202,.228),(.646,.353,.266,.271),
                  (.938,.36,.279,.273),(1.167,.391,.313,.308),(1.373,.429,.344,.331),
                  (1.534,.456,.313,.32),(1.647,.481,.228,.241),(1.713,.49,.116,.134),
                  (1.735,.496,.038,.041)]
        rings=[]
        for x,h,w,b in stations:
            row=[]
            for a in np.arange(11)*tau/11:
                q=cos(a)
                row.append((x+.042*sin(a),y+w*q,h+b*sin(a)+.033*side*q))
            rings.append(row)
        s._rings(p,rings,"wreck_cast",True,True)
        turned(p,(1.328,side*.621,.444),(0,side,0),
               [(.228,0),(.22,.109),(.19,.152),(.119,.17),(.096,.151),(.072,.162),(.072,.191)],
               ["wreck_cast","steel","pipe","casting","iron","bolt"],10,True)
        p.beam((.388,y,.373),(.744,y,.697),.115,.164,"pipe")
    for x in (.716,1.074,1.437):
        p.cyl((x,0,.42),.148,.46,"iron",7,"Y",caps=False)
    p.box((1.071,.101,.631),(1.027,.289,.128),"casting")


def plungers(p):
    # The static guide is a hollow sleeve, open for the full 0.10 stroke.
    parts=[]
    p.box((1.067,.462,.707),(1.125,.407,.139),"casting")
    for j,x in enumerate((.74,1.067,1.394)):
        y=.462
        turned(p,(x,y,0),Z,[(.137,.749),(.137,.889),(.104,.919),(.079,.919),(.079,.785)],
               ["iron","yellow","pipe","rim"],8)
        v=s.kit.Part("anim_bob_"+"abc"[j],(x,y,1.015))
        turned(v,(x,y,0),Z,[(.057,.79),(.057,.955),(.117,.955),(.13,.99),
                              (.13,1.093),(.109,1.121),(.062,1.121),(.062,1.146)],
               ["bright","casting","pipe","steel","bright","iron","copper"],8,True)
        parts.append(v)
        bent(p,[(x,.353,.809),(x-.03,.197,.967),(x-.113,.122,.986),
                (x-.146,.029,.668)],.028,"copper",5,.115)
    for x,k in ((.487,-1),(1.632,1)):
        p.beam((x,.373,.671),(x+.034*k,.618,1.205),.104,.101,"pipe")
    p.beam((.456,.662,1.181),(1.193,.66,1.179),.101,.089,"steel")
    p.beam((1.193,.66,1.179),(1.69,.678,1.245),.102,.089,"pipe")
    return parts


def bay(p,glow):
    # The belly continues underneath the broken access port.
    p.box((-.084,.045,.258),(1.422,.935,.336),"rim")
    p.box((-.049,.504,.452),(1.205,.249,.565),"iron")
    # Raised torn lip, buckled down toward the exposed drive on the south side.
    n=21
    ztear = [.022,-.065,.03,.116,.026,.065,.015,.109,.028,.023,-.035,.086,.018,
             -.044,.039,-.051,.023,-.116,-.087,-.149,-.064,-.122,.048,-.012,.083]
    rows=[]
    for r,h in ((1.10,-.244),(1.101,-.055),(1.076,.015),(.925,.02),(.886,-.038),(.885,-.176)):
        row=[]
        for j in range(n):
            a=tau*j/n
            d=r+.037*sin(5*a)+.021*sin(11*a)
            row.append((-.048+.656*d*cos(a),.028+.523*d*sin(a),
                        .835+.054*sin(a)+ztear[j]*(1 if h>-.17 else .38)+h))
        rows.append(row)
    s._rings(p,rows,["wreck_char","yellow_deep","yellow","yellow_deep","rim"],False,False)
    x,y=-.105,.041
    p.cyl((x,y,.491),.101,.182,"iron",8,caps=False)
    g=s.kit.Part("anim_spin_gear",(x,y,.627))
    gear(g,x,y,.582,.292,.09,9,True)
    p.cyl((.325,.119,.535),.059,.29,"steel",7,caps=False)
    gear(p,.325,.119,.645,.129,.064,7)
    for j in range(3):
        u=.035*j
        sweep(p,[(-.581,-.134+u,.742),(-.437,-.269+u,.653),(-.222,-.418+u,.594),
                 (.062,-.416+u,.609),(.265,-.322+u,.682),(.448,-.162+u,.806)],
              .024,("wreck_wire","copper","wreck_flex")[j],5)
    for j in range(2):
        sweep(p,[(-.506,.123+j*.085,.677),(-.312,.329+j*.07,.762),
                 (-.091,.392+j*.051,.718),(.179,.33+j*.078,.718),(.356,.219+j*.059,.702)],
              .028,("wreck_wire","iron")[j],5)
    # The missing side cover exposes a chain tensioner between the slide rods.
    for x,r,z in ((-.408,.14,.381),(.212,.179,.427)):
        turned(p,(x,-.366,z),SOUTH,[(r,0),(r,.213),(r*.78,.235),(r*.48,.235),
                                      (r*.48,.262),(r*.26,.277)],
               ["casting","pipe","iron","steel","bolt"],8,True)
    for j in range(4):
        x=-.286+.117*j
        pts=[(x+.084*cos(a),-.596-.026*sin(a)*(j%2),.412+.046*sin(a))
             for a in np.linspace(0,tau,8)]
        sweep(p,pts,.019,"pipe" if j%2 else "iron",3,False)
    for j,(a,b) in enumerate(((.216,.179),(.567,.708))):
        lo=np.array([-.968,-.622,a])
        hi=np.array([.871,-.649,b])
        p.tube(lo,hi,.049,"steel",7,caps=False)
        for t in (.128,.883):
            q=lo+(hi-lo)*t
            p.tube(q-.046*np.asarray(X),q+.046*np.asarray(X),.077,"iron",6)
            p.tube(q,q+[0,.268,0],.056,"pipe",5,caps=False)
    glow.cyl((-.102,.037,.431),.191,.047,"wreck_coil",8)
    return g


def spill(p):
    turned(p,(.87,-1.048,0),Z,[(.246,.0),(.246,.087),(.205,.124),(.132,.124),
                               (.132,.081),(.076,.081),(.076,.153)],
           ["iron","steel","pipe","iron","casting","bright"],10,True)
    gear(p,1.378,-.987,0,.203,.062,7)
    for j in range(2):
        pts=[]
        for a in np.arange(8)*tau/8:
            pts.append((.36+j*.181+.135*cos(a),-1.031-.099*j+.071*sin(a),
                        .026+.021*j-.021*cos(a)*j))
        sweep(p,pts+pts[:1],.026,"iron" if j else "pipe",4,False)
    p.cyl((1.644,-.741,.082),.039,.291,"steel",6,"Y")
    p.cyl((1.644,-.875,.082),.082,.087,"casting",6,"Y")


def fabricator_one():
    p=s.kit.Part()
    glow=s.kit.Part("anim_glow")
    bank=earth((-.139,-.05),(1.667,.975),54,(2,1.5),.28,radians(20))
    bent_press(p)
    shoes(p)
    parts=plungers(p)
    wheel=bay(p,glow)
    # Orient the machine as a unit. The broken wire ends and loose pieces
    # stay in the horizontal ground frame.
    m=s.kit.T(.13,.068,-.018) @ s.kit.R("Z",20) @ s.kit.R("Y",-14)
    set_stance([p,wheel,*parts,glow],m)
    p=seat(p)
    for j in range(3):
        a = tuple(m @ s.kit.Vector((-1.507,-.526+j*.112,.572)))
        bent(p,[a,(-1.412,-1.028+.104*j,.106),(-1.604,-1.141+.152*j,.049),
                (-1.809,-1.11+.114*j,.022),(-1.896+.047*j,-.969+.136*j,.022)],
             .019,"wreck_flex",4,.123)
    spill(p)
    return [p,wheel,*parts,glow,bank]


MODELS["kr-spaceship-material-fabricator-1"]=(fabricator_one,1024)


def roll_frame(p,glow):
    """Counterbored end supports in front of a recessed furnace throat."""
    p.box((0,-.535,.584),(1.693,.341,.895),"casting",.073)
    p.box((0,-.736,.584),(1.351,.091,.773),"pit")
    p.box((0,-.865,.111),(1.847,.525,.157),"wreck_cast",.048)
    p.box((0,-.862,1.045),(1.871,.447,.136),"wreck_cast",.045)
    for sign in (-1,1):
        x=.799*sign
        p.box((x,-.868,.581),(.29,.518,.94),"wreck_cast",.044)
        p.box((x,-1.122,.581),(.142,.045,.75),"casting")
        for h in (.214,.577,.943):
            p.cyl((x,-1.163,h),.061,.062,"bolt",6,"Y")
        p.box((sign*.583,-.803,.587),(.05,.042,.69),"copper")
    # Only one pilot lamp, recessed in the back of the slot.
    p.cyl((.176,-.783,.47),.109,.037,"iron",10,"Y")
    glow.cyl((.176,-.806,.47),.079,.024,"wreck_coil",10,"Y")
    for x in (-.35,-.175,0,.35):
        p.box((x,-.78,.571),(.04,.066,.693),"iron")
    bent(p,[(-.866,-1.052,.749),(-.647,-1.189,.721),(-.531,-1.258,.423),
            (-.402,-1.27,.29),(.154,-1.257,.252),(.54,-1.214,.375),
            (.782,-1.087,.443)],.038,"wreck_wire",6,.121,(.12,.874),"iron")


def rollers():
    parts=[]
    for j,h in enumerate((.332,.583,.834)):
        at=(0,-.969,h)
        v=s.kit.Part("anim_roll_"+"abc"[j],at)
        # The turned barrel stops short of the bearings. Radiused shoulders
        # join its bright end caps to the smaller journals.
        half=[(.053,-.654),(.053,-.512),(.086,-.492),(.111,-.462),
              (.119,-.427),(.119,-.372),(.112,-.354)]
        profile=half+[(r,-u) for r,u in reversed(half)]
        cap=["iron","pipe","steel","steel","steel","iron"]
        turned(v,at,X,profile,cap+["pipe"]+cap[::-1],10)
        a=.62+j*1.72
        v.tube((-.339,at[1]+.103*cos(a),h+.103*sin(a)),
               (.339,at[1]+.103*cos(a),h+.103*sin(a)),.013,"casting",5)
        parts.append(v)
    return parts


def coil_bay(p):
    p.box((.106,.133,.301),(1.603,1.511,.52),"casting",.075)
    p.box((.14,.028,.56),(1.312,1.079,.097),"rim")
    p.box((.203,.763,.597),(1.373,.569,.831),"wreck_cast",.091)
    # Inspection cover clamped against the back of the casting.
    p.box((.124,1.045,.604),(.933,.077,.47),"iron")
    p.box((.124,1.096,.604),(.84,.058,.378),"yellow_deep")
    for x in (-.193,.436):
        p.cyl((x,1.133,.606),.052,.048,"bolt",6,"Y")
    for z in (.519,.605,.691):
        p.box((.124,1.13,z),(.428,.026,.045),"rim")
    p.box((.774,.134,.584),(.267,1.255,.718),"iron",.044)
    # Curled armour returning over the top of the right-hand cheek.
    sheet=[(.59,1.076),(.813,1.069),(.924,1.015),(.998,.893),
           (1.009,.704),(.963,.384),(.886,.405),(.925,.718),(.90,.866),(.786,.967),(.591,.977)]
    p.poly([(x,-.212,z) for x,z in sheet[::-1]],"wreck_hood",1.156)
    for y in (-.084,.719):
        for x,h in ((.994,.559),(1.004,.856)):
            p.cyl((x,y,h),.045,.062,"bolt",6,"X")
    p.beam((-.438,.523,1.031),(-.477,-.51,.959),.116,.113,"yellow")
    p.beam((-.533,-.529,.951),(.018,-.56,1.072),.127,.124,"yellow_deep")
    p.beam((.127,-.556,1.101),(.724,-.522,1.002),.127,.139,"yellow")
    p.beam((.612,-.545,1.02),(.646,.532,1.011),.116,.129,"yellow")
    # Two sheets buckled along different folds instead of a flat intact lid.
    louver_panel(p,s.kit.T(-.334,.775,1.078) @ s.kit.R("Y",-13) @ s.kit.R("X",7),.789,.635,4)
    louver_panel(p,s.kit.T(.365,.773,1.106) @ s.kit.R("Y",9) @ s.kit.R("X",-7),.648,.627,4)
    p.poly([(-.698,.498,.984),(-.503,.487,1.03),(-.599,.35,1.209),(-.63,.271,1.081),
            (-.784,.175,1.141)],"yellow",.037)
    # Core and its flattened copper winding.
    turned(p,(.058,.044,.576),Z,[(.316,0),(.316,.123),(.228,.178),(.228,.425),
                                   (.282,.449),(.282,.511),(.218,.541),(.133,.541),(.123,.515)],
           ["iron","steel","casting","iron","pipe","steel","iron","rim"],14,True)
    sweep(p,[(.058+.251*cos(a),.044+.251*sin(a),.716+.278*a/(tau*3.25))
             for a in np.linspace(0,tau*3.25,39)],.035,"copper",6)
    for j in range(3):
        y=.201-j*.119
        bent(p,[(.603,y+.227,1.023),(.438,y+.116,.85),(.398,y-.109,.699),
                (.337,y-.328,.799),(.16,y-.412,1.045)],.031,"wreck_wire" if j!=1 else "pipe",6,.123)
    for j in range(2):
        sweep(p,[(-.311,-.439+j*.086,.967),(-.213,-.367+j*.071,.777),
                 (-.295,.152+j*.075,.691),(-.28,.49+j*.084,.963)],.046,"pipe",7)


def gear_train(p):
    # Raised service shelf is broken away at the outboard side.
    p.box((-.739,.115,.369),(.467,1.577,.526),"wreck_cast",.078)
    p.box((-.706,.094,.643),(.416,1.41,.06),"iron")
    x,y=-.811,.084
    p.cyl((x,y,.705),.104,.064,"casting",9)
    g=s.kit.Part("anim_spin_gear",(x,y,.786))
    gear(g,x,y,.737,.291,.098,10,True)
    for i in (-1,1):
        q=y+.538*i
        p.cyl((-.76,q,.721),.085,.157,"iron",8)
        gear(p,-.76,q,.748,.199,.086,8)
    for i in (-1,1):
        p.cyl((-.91,.091+.337*i,.705),.047,.144,"bolt",6)
    return g


def fabricator_two():
    p=s.kit.Part()
    glow=s.kit.Part("anim_glow")
    roll_frame(p,glow)
    wheels=rollers()
    coil_bay(p)
    g=gear_train(p)
    # A single eight-degree lean about the NW/SE line, after yaw.
    lean=s.kit.Matrix.Rotation(radians(8),4,(1,-1,0))
    set_stance([p,glow,g,*wheels],s.kit.T(0,0,.006) @ lean @ s.kit.R("Z",15))
    p=seat(p)
    turned(p,(-1.19,-.724,0),Z,[(.244,0),(.244,.072),(.216,.111),(.129,.111),
                                (.112,.065),(.073,.065),(.073,.155)],
           ["iron","pipe","steel","rim","casting","bright"],14,True)
    bank=earth((-.015,.041),(1.251,1.356),197,(1.5,2),.51,pi/12)
    # The intake ploughed a low channel across the south lip of the furrow.
    def channel(v):
        along=v.x*cos(pi/12)+v.y*sin(pi/12)
        across=v.y*cos(pi/12)-v.x*sin(pi/12)
        cut=ramp(abs(along),1.01,.712)*ramp(across,-.35,-.762)
        return (v.x,v.y,v.z*(1-.79*cut))
    bank.warp(channel)
    return [p,g,*wheels,glow,bank]


MODELS["kr-spaceship-material-fabricator-2"]=(fabricator_two,1024)
