"""10 · Leo Kross, the Comet-Hopper. Geometry for an existing Voyager Sculpt.

Helper: use PALETTE for row 10 and apply TILE_OVERRIDES to its expanded list.
Register 10: "leo" in portraits; stage leo_dye.png in the helper working directory.
Include 10 in the matte plate / cloth ORM sets. Call build(actor) *instead of*
torso/limbs/head, then use the normal save. No special materials or new joints.

Runtime: include 10 in the Orbital and arborist (unmasked speech) lists in
voyager_registry.gd, not cartographer. In cantina_walker.gd mount both Digits
for 10, without Index1/Probe1. The ordinary walker drives both wrists.
"""
from math import cos, exp, pi, sin, sqrt, tau


PALETTE = "d6d5cc efede4 aeb0aa e0ae90 53c6e5"
TILE_OVERRIDES = {
    5: "585d63", 6: "242830", 7: "43464b", 8: "332118",
    9: "1d3f4d", 10: "9a9c97", 11: "e0ae90",
}
HEAD = (0, 0, 1.483)
BRIDGE = 1.658
UV_SPAN = .307


# Shared with the dye painter. Portrait measurements are mm, positive down.
def lids(x):
    t = (abs(x) - 46) / 26
    opening = max(0, 1 - t*t)
    mid = -6.7 - 1.3*t
    return mid - 7.1*opening*(1 - .14*t), mid + 5.9*opening


def brow(x):
    a = abs(x)
    return -24.5 - .22*(a - 16) + .58*max(a - 56, 0)


def mouth(x):
    return 85.8 + 1.8*(x/38)**2 - 1.3*exp(-((abs(x)-13)/8.5)**2)


# Height from bridge, half width, half depth, sagittal centre, in mm.
_SKULL = (
    (-156, 30, 38, -74), (-148, 46, 54, -68), (-136, 65, 76, -56),
    (-117, 86, 95, -38), (-101, 95, 108, -25), (-66, 101, 122, -15),
    (-36, 108, 130, -9), (-17, 111, 134, -6), (7, 109, 136, -5),
    (35, 111, 137, -4), (65, 111, 135, -1), (94, 105, 128, 3),
    (119, 92, 111, 7), (141, 70, 90, 9), (152, 52, 69, 10),
    (163, 31, 41, 12), (171, 2, 3, 12),
)


def _section(profile, z):
    for a, b in zip(profile, profile[1:]):
        if z <= b[0]:
            t = (z - a[0]) / (b[0] - a[0])
            return tuple(p + (q-p)*t for p, q in zip(a[1:], b[1:]))
    return profile[-1][1:]


def _relief(x, y):
    a = abs(x)

    def pad(u, v, w, h):
        return exp(-((a-u)/w)**2 - ((y-v)/h)**2)

    upper, lower = lids(x)
    corner = exp(-((a-46)/25)**6)
    eye = (-12.5*pad(45, -5, 34, 21) + 7.2*pad(46, -7, 22, 14)
           + 9.2*pad(44, brow(x), 40, 12) + 3.4*pad(10, -23, 18, 20))
    # The palpebral folds are part of the moving surface. Nothing opaque
    # remains in front of a shut eye or sits across the speaking mouth.
    eye += corner*(2.4*pad(46, upper-2, 34, 2.6) - 1.8*pad(46, upper-6, 35, 2)
                   + 1.8*pad(46, lower+1, 30, 2.8) - 1.2*pad(43, lower+7, 24, 3))
    nose = (8.5*pad(0, -5, 16, 29) + 25.5*pad(0, 23, 12.5, 30)
            + 23.5*pad(0, 39, 15.5, 12) + 12.5*pad(16.5, 44, 8.8, 9)
            - 4.2*pad(12.8, 49, 4.8, 3) + 6.2*pad(0, 49, 5.8, 7))
    fold = 24 + .45*(y-48) + 4.5*sin((y-48)*.067)
    cheeks = (12.5*pad(64, 20, 33, 25) - 7.8*pad(79, 64, 19, 30)
              - 2.2*pad(fold, 68, 4, 22) + 3.4*pad(fold+9, 63, 14, 22))
    lip = mouth(x)
    jaw = (11.5*pad(0, 80, 50, 32) + 2.4*pad(5.5, 64, 4, 11)
           + 4.5*pad(11, lip-5, 20, 4.8) + 6.2*pad(0, lip+6, 26, 5.8)
           - 1.6*pad(0, lip, 32, 2) - 2.4*pad(0, 105, 24, 5)
           + 11.2*pad(0, 130, 36, 17) - 1.6*pad(0, 130, 4, 7)
           + 5.5*pad(64, 108, 22, 24))
    return eye + nose + cheeks + jaw


def _depth(x, down):
    width, depth, offset = _section(_SKULL, -down)
    front = sqrt(max(0, 1-(x/width)**2))
    return offset - depth*front**.73 - front*_relief(x, down)


def _face(s):
    s.group("Orbital", HEAD)
    # Concentrate samples over the lids and lip rolls, not the occiput.
    heights = (list(range(-156, -112, 4)) + list(range(-112, -66, 2))
               + list(range(-66, -24, 3)) + list(range(-24, 27, 2))
               + list(range(28, 153, 4)))
    angles = [pi*i/42 for i in range(-42, -21)]
    angles += [pi*i/192 for i in range(-96, 96, 2)]
    angles += [pi*i/42 for i in range(21, 42)]
    rows = []
    for h in heights:
        w, depth, offset = _section(_SKULL, h)
        row = []
        for a in angles:
            x = w*sin(a)
            y = _depth(x, -h) if cos(a) >= 0 else offset - depth*cos(a)
            row.append((x*.001, y*.001, BRIDGE+h*.001))
        rows.append(row)
    s.rings(rows, 3)
    verts, faces, uv, _, _ = s.groups["Orbital"][-1]
    # Sculpt.save applies .035 + .93*uv. After glTF's V flip the eyes land
    # at p=(±.13935,-.02121), lips at (0,.26). Park the nape on plain skin.
    uv.clear()
    for face in faces:
        side = 1 if sum(verts[i][0] for i in face) > 0 else -1
        for i in face:
            x, _, h = verts[i]
            rear = max(0, -cos(angles[i % len(angles)]))
            x += (side*.144-x)*min(1, 4*rear)
            uv.append((.5+x/UV_SPAN, .5+(h-.175)/UV_SPAN))
    s.group("Head", HEAD)
    # Contoured dark upper neck gaiter cuff sealing cleanly under the jaw.
    s.form([(1.482, .078, .074), (1.515, .071, .068), (1.548, .066, .065)], 6, 32)


def _hair_point(a, t, lift=0):
    # Neat cropped masculine pilot hairline matching concept #10: clean slightly
    # squared forehead edge, natural temple taper, tucked cleanly inside helmet.
    edge = (79 - 7*exp(-((abs(a)-.54)/.24)**2) - 44*sin(a)**4
            - 72*(1-cos(a)) + 1.0*sin(11*a+.3) + .4*cos(19*a))
    h = edge + (165-edge)*sin(t*pi/2)
    w, d, offset = _section(_SKULL, h)
    # Keep front hair nicely textured while tapering volume smoothly under the helmet crown.
    front_zone = exp(-(a / 1.15)**4)
    bulk = min(1, 14*t)*(1-t)**.58 * (0.45 + 0.55*front_zone)
    ridge = bulk*(4.4 + .8*sin(25*a-5*t) + .5*sin(17*a+4*t)) + lift*front_zone
    front = cos(a)**.73 if cos(a)>0 else cos(a)
    return ((w+ridge)*sin(a)*.001,
            (offset-(d+ridge)*front)*.001,
            BRIDGE + (h + .45*ridge*sin(t*pi/2) + 2.0*t)*.001)


def _hair(s):
    angles = [i*tau/112-pi for i in range(112)]
    cap = [[_hair_point(a, t/30) for a in angles] for t in range(31)]
    s.rings(cap, 8, True, False)
    s.rings([cap[-1], [(x*.2, .012+(y-.012)*.2, z+.0003)
                       for x, y, z in cap[-1]]], 8)
    # Neat short textured front pilot hair locks (strictly in front aperture, zero helmet clipping).
    for j in range(36):
        root = -1.12 + 2.24*(j + .14*sin(3*j))/35.0
        wave = .16*cos(root) - .08*sin(2*root)
        rows = []
        for k in range(10):
            t = k/9
            a = root + wave*sin(t*1.65)
            height = (.38+.09*sin(13*j))*t
            fan = (.064+.012*cos(j*7))*(.15+sin(pi*t)**.65)
            lift = (1.6+.6*cos(17*j))*sin(pi*t)
            rows.append([_hair_point(a+u*fan, height, lift*(1-u*u)-.4)
                         for u in (-1, -.47, .1, .52, 1)])
        s.rings(rows, 8, True, False)
    # Groomed dark sideburns blending cleanly into the jaw under the ear pods.
    for sign in (-1, 1):
        for j in range(6):
            s.line([_hair_point(sign*(1.04+.038*j), .14),
                    (sign*(.098+j*.0015), -.062+.005*j, BRIDGE+.022),
                    (sign*(.095+j*.0014), -.063+.005*j, BRIDGE-.032-j*.004)],
                   .0038, 8, .0009)


def _comms(s):
    z = BRIDGE
    # Open-face off-white aerospace flight helmet built directly around _SKULL so it
    # wraps smoothly over the back/crown/sides with ZERO hair clipping anywhere!
    # Parameterization: azimuth a in [-pi, pi] (0 = front center, ±pi = back center),
    # t in [0, 1] from helmet open/bottom border up to crown apex (h = 171 mm).
    def _helm_pt(a, t, pad_mm):
        # Open front U-arch at |a| < 1.18 (stays at h = 122 mm across forehead above the hair,
        # sweeps cleanly down to ear pods at |a| ~ 1.25 and down to nape h = -48 mm at back!).
        front_arch = exp(-(a / 1.16)**6)
        edge_h = -48.0 + 174.0 * front_arch - 14.0 * exp(-((abs(a) - 1.32) / 0.28)**2)
        h = edge_h + (171.0 - edge_h) * sin(t * pi / 2.0)
        w, d, offset = _section(_SKULL, h)
        # Smooth outward clearance above hair cap (hair peak ridge is ~6 mm, helmet clears by +11..+19 mm)
        r_out = pad_mm + 2.5 * sin(t * pi)
        # Gentle dome roundness on crown
        front = cos(a)**.78 if cos(a) > 0 else cos(a)
        px = (w + r_out) * sin(a) * .001
        py = (offset - (d + r_out) * front) * .001
        pz = BRIDGE + (h + 0.85 * r_out * sin(t * pi / 2.0) + 4.5 * t) * .001
        return (px, py, pz)

    angles = [-pi + tau * k / 72.0 for k in range(73)]
    # Dark padded inner liner (tile 6, +9.5 mm) + pearl-white composite outer shell (tile 1, +17.5 mm).
    for tile, pad_mm in ((6, 9.5), (1, 17.5)):
        rows = [[_helm_pt(a, j / 24.0, pad_mm) for a in angles] for j in range(25)]
        s.rings(rows, tile, True, False)
        # Close crown pole cleanly
        pole = rows[-1]
        cx = sum(p[0] for p in pole) / len(pole)
        cy = sum(p[1] for p in pole) / len(pole)
        cz = max(p[2] for p in pole) + .0006
        s.rings([pole, [(cx + (p[0]-cx)*.12, cy + (p[1]-cy)*.12, cz) for p in pole]], tile)
        # Crisp rim beading around the open front face arch & nape border
        if tile == 6:
            s.line(rows[0], .0068, 6, n=10)
        else:
            # Subtle stone-grey visor bezel strictly along the upper forehead arch
            arch_pts = [rows[0][k] for k, a in enumerate(angles) if abs(a) <= 1.24]
            s.line(arch_pts, .0042, 10, n=10)

    # Flush subtle crown seam & low-profile top telemetry pad (never protrudes over forehead!).
    seam_pts = [_helm_pt(pi, j / 10.0, 18.6) for j in range(4, 11)] + [_helm_pt(0.0, 1.0 - j / 10.0, 18.6) for j in range(1, 7)]
    s.line(seam_pts, .0045, 10, .0045, n=8)
    s.block((0, .008, z + .194), (.034, .030, .006), 1, .28)
    s.block((0, .008, z + .199), (.020, .016, .0025), 5)

    for side in (-1, 1):
        # Sculpted low-profile aerospace ear pods snug on helmet sides.
        for a, b, r, tile in ((.110, .127, .051, 6), (.125, .137, .048, 5),
                              (.136, .145, .043, 1), (.144, .148, .026, 10)):
            s.bar((a*side, .002, z-.006), (b*side, .002, z-.006), r, tile, n=28)
        s.block((side*.139, .002, z+.038), (.011, .019, .024), 5, .25)
        for h in (-.010, 0, .010):
            s.block((side*.148, .002, z-.006+h), (.002, .013, .002), 5)
        # Iconic twin vertical short comm-antenna prongs rising cleanly at upper helmet temples.
        s.bar((side*.132, -.016, z+.048), (side*.126, -.022, z+.144), .0042, 5, .0020, n=12)
        s.orb((side*.126, -.022, z+.145), (.0032, .0032, .0048), 2)
        # Clean continuous contoured dark chin-strap hugging OUTSIDE the lower jawline.
        s.line([(side*.131, -.020, z-.012), (side*.126, -.040, z-.068),
                (side*.104, -.080, z-.110), (side*.066, -.114, z-.132),
                (side*.020, -.128, z-.142)], .0080, 6, .0058, n=10)
        s.line([(side*.133, -.026, z-.016), (side*.127, -.045, z-.066),
                (side*.106, -.084, z-.106)], .0026, 5, n=8)
    s.block((0, -.129, z-.143), (.024, .006, .007), 5, .25)
    s.block((.068, -.118, z-.122), (.008, .005, .006), 5)


def _webbing(s, points, width, tile=7):
    rows = []
    for i, (x,y,z) in enumerate(points):
        a, b = points[max(i-1,0)], points[min(i+1,len(points)-1)]
        dx, dz = b[0]-a[0], b[2]-a[2]
        scale = width/sqrt(dx*dx+dz*dz)
        rows.append([(x+dz*u*scale, y+v, z-dx*u*scale)
                     for u,v in ((-.92,-.005),(.92,-.005),(1,0),(.92,.005),
                                 (-.92,.005),(-1,0))])
    s.rings(rows, tile, False)
    for j in (0,1):
        s.line([r[j] for r in rows], .0019, 6, n=5)


def _pack(s):
    s.block((0,.148,1.253), (.157,.065,.211), 7, .26)
    s.block((0,.205,1.26), (.123,.038,.195), 0, .32)
    s.block((0,.243,1.293), (.093,.009,.113), 10)
    for j in range(5):
        s.block((0,.253,1.229+j*.022), (.07,.006,.005), 5)
    # Insulated twin condensers feed a single return, like the dry-station run.
    for side in (-1,1):
        x = side*.139
        s.bar((x,.179,1.096), (x,.179,1.45), .045, 1, n=20)
        for h in (1.109,1.267,1.419):
            s.bar((x,.179,h), (x,.179,h+.018), .049, 5, n=20)
        s.line([(x,.18,1.098), (x,.193,1.05), (x*.77,.209,1.024),
                (0,.204,1.024)], .009, 6)
        s.line([(side*.134,.173,1.421), (side*.148,.1,1.454),
                (side*.147,.018,1.463), (side*.129,-.064,1.435),
                (side*.117,-.112,1.38)], .021, 7, n=10)
    s.block((.168,.161,1.433), (.024,.026,.049), 5)
    s.bar((.175,.158,1.473), (.191,.149,1.637), .005, 6, .003)
    s.orb((.191,.149,1.637), (.006,.006,.009), 2)


def _belt(s):
    s.form([(.937,.179,.139), (.946,.187,.143), (1.003,.18,.143),
            (1.011,.171,.135)], 6, 36)
    s.form([(.948,.191,.147), (.998,.184,.147)], 7, 36)
    s.block((0,-.151,.974), (.059,.014,.034), 5)
    s.block((0,-.166,.974), (.045,.005,.025), 2)
    s.block((0,-.172,.971), (.027,.003,.004), 5)
    for side in (-1,1):
        x = side*.168
        for offset,depth in ((.067,-.14), (.113,-.115)):
            s.block((side*offset,depth,.974), (.01,.009,.035), 5 if offset<.1 else 2)
        s.block((x,-.06,.972), (.047,.056,.066), 6, .31)
        s.block((x,-.107,.972), (.042,.014,.061), 7)
        s.block((x,-.12,.996), (.044,.009,.031), 6)
        s.block((x,-.128,.976), (.011,.005,.019), 5)
        _webbing(s, [(side*.014,-.096,.784), (side*.049,-.12,.82),
                     (side*.112,-.128,.901), (side*.147,-.093,.95)], .019, 6)
        s.line([(side*.08,-.131,.848), (side*.108,-.135,.872)], .0036, 2)


def _torso(s):
    s.group("Chest", (0,0,.913))
    s.form([(.771,.047,.072), (.791,.096,.098), (.841,.154,.112),
            (.905,.171,.124), (.968,.163,.121)], 0, 36)
    # The front of the suit is a single continuous shallow yoke, not two
    # rounded cups. Its outer edges follow the rib cage and clear the sockets.
    body = ((.93,.163,.126), (1.03,.15,.117), (1.11,.158,.124),
            (1.19,.177,.141), (1.268,.198,.154), (1.344,.204,.141),
            (1.39,.191,.114), (1.425,.144,.093), (1.45,.092,.079))
    s.form(body, 0, 44)

    def front(x,z,pad=.004):
        w, d = _section(body, z)
        return x, -d*sqrt(max(.01,1-(x/w)**2))-pad, z

    for side in (-1,1):
        rows = []
        for j in range(13):
            t = j/12
            row = []
            for k in range(11):
                a = .64 + .91*k/10 + .15*sin(t*pi)
                z = .951 + .325*t
                w,d = _section(body,z)
                fold = .003 + .002*sin(t*21+4*a)
                row.append((side*(w+fold)*sin(a), -(d+fold)*cos(a), z))
            rows.append(row if side>0 else row[::-1])
        s.rings(rows, 10, True, False)
        s.line([row[0 if side>0 else -1] for row in rows], .003, 7)
        s.line([front(side*x,z) for x,z in ((.07,1.),(.072,1.094),
                (.089,1.13),(.15,1.18),(.176,1.224))], .0034, 10)
        _webbing(s, [front(side*x,z,.011) for x,z in ((.029,1.234),(.064,1.186),
                      (.097,1.149),(.133,1.114),(.154,1.102))], .016)
        s.line([front(side*.068,1.157,.018), front(side*.047,1.181,.018)], .005, 2)
    for side in (-1,1):
        s.line([front(side*.007,z) for z,_,_ in body[:5]], .004, 10)
    s.line([(0,-.122,.849), (0,-.127,.938), (0,-.129,.963)], .006, 10)
    for tile, padding in ((7,.014), (1,.021)):
        rows = []
        for j in range(12):
            t = j/11
            row = []
            for k in range(-20,21):
                a = abs(k/20)
                hem = 1.231 - .034*sin(pi*a) + .033*a**4 + (.014 if tile==1 else 0)
                top = 1.389 + .026*sin(pi*a) - .019*a**4
                z = hem + (top-hem)*t
                x = (k/20)*(.173-.027*t)
                row.append(front(x,z,padding+.006*sin(pi*t)))
            rows.append(row)
        s.rings(rows,tile,True,False)
        s.line(rows[0], .004, tile)
        for j in (0,-1):
            s.line([r[j] for r in rows], .005, 7)
    s.line([(0,-.173,1.217), (0,-.186,1.265), (0,-.168,1.342),
            (0,-.127,1.395)], .009, 10)
    s.block((0,-.181,1.244), (.022,.009,.026), 5)
    s.block((0,-.189,1.244), (.017,.005,.018), 10)
    for side in (-1,1):
        for j in range(3):
            s.block((side*(.114+.005*j),-.139+.013*j,1.354+.021*j),
                    (.022,.008,.011), 7 if j!=1 else 2)
    # Flush recessed ice-blue mission roundel and opposite air port (no protruding dome).
    s.bar((.088,-.144,1.322), (.088,-.163,1.322), .035, 5, n=28)
    s.bar((.088,-.160,1.322), (.088,-.166,1.322), .027, 9, n=28)
    s.bar((.088,-.164,1.322), (.088,-.168,1.322), .016, 4, n=24)
    s.block((-.095,-.152,1.326), (.018,.008,.016), 5)
    for k in (-1,0,1):
        s.block((-.095+.008*k,-.161,1.326), (.0018,.0025,.011), 2)
    s.form([(1.392,.123,.117), (1.445,.110,.097), (1.487,.086,.078),
            (1.553,.072,.069)], 6, 36)
    for z,r,tile in ((1.38,.14,10), (1.405,.137,1), (1.43,.133,5), (1.445,.12,6)):
        s.form([(z,r*.96,r), (z+.009,r,r+.004), (z+.022,r*.96,r)],
               tile, 40, flare=.016)
    s.block((0,-.136,1.43), (.036,.009,.014), 5)
    s.block((0,-.145,1.43), (.023,.003,.006), 2)
    _pack(s)
    _belt(s)


def _sleeve(s, x, profile, tension, tile=0):
    """Gather woven cloth at pressure joints; put the welt on the outside."""
    rows = []
    for j in range(29):
        t = j/28
        z = profile[0][0] + t*(profile[-1][0]-profile[0][0])
        w,d = _section(profile,z)
        row = []
        for k in range(28):
            a = k*tau/28
            pull = exp(-((t-tension)/.34)**2)
            wave = sin(9*pi*t + 2.3*sin(a+3*t) + 1.4*cos(2*a+x*8))
            fold = 1+.085*wave**3*pull + .032*sin(5*a-6*t+x*12)*sin(t*pi)
            row.append((x+w*fold*cos(a), d*fold*sin(a),
                        z+.008*cos(a*2+t*5)*sin(pi*t)))
        rows.append(row)
    s.rings(rows, tile)
    s.line([row[26 if x>0 else 16] for row in rows], .0022, 10, n=5)


def _guard(s, x, y, z, w, h, tile):
    # Curved kneecap / elbow cover with a rolled perimeter and sunken fixings.
    for mat, lift, scale in ((6, 0, 1), (tile, .012, .85)):
        rows = []
        for t, width in ((-1,.61),(-.83,.91),(-.25,1),(.59,1),(.89,.86),(1,.54)):
            rows.append([(x+w*scale*width*u,
                          y-lift+.024*u*u*width**2+.013*t*t,
                          z+h*scale*t+.004*u*u)
                         for u in (-1,-.8,-.44,0,.44,.8,1)])
        s.rings(rows, mat, True, False)
        rim = rows[0] + [r[-1] for r in rows[1:]] + rows[-1][-2::-1]
        s.line(rim + [r[0] for r in rows[-2::-1]], .005 if mat==6 else .003, 5)
    for side in (-1,1):
        s.orb((x+side*w*.58,y+.003,z+.40*h), (.004,.003,.004), 5)
        s.orb((x+side*w*.56,y+.004,z-.42*h), (.004,.003,.004), 5)


def _boot(s, k, x, side):
    s.form([(.059,.064,.07), (.122,.069,.075), (.158,.065,.075),
            (.236,.075,.084), (.271,.073,.086)], 10, 28, x=x)
    s.form([(.242,.077,.087), (.258,.081,.09), (.27,.078,.086)], 6, 28, x=x)
    s.form([(.247,.078,.09), (.259,.081,.091)], 2, 28, x=x)
    s.line([(x+side*.043,-.057,.106), (x+side*.054,-.051,.197),
            (x+side*.056,-.064,.241)], .004, 5)
    s.block((x+side*.068,-.004,.203), (.01,.031,.022), 5)
    s.group("Foot"+str(k), (x,0,.078))
    # Rounded-square toe box, higher heel counter, rubber sole with an ice bite.
    for tile, profile in (
        (6, ((.008,.076,.143,-.06), (.019,.083,.151,-.06), (.04,.082,.148,-.06))),
        (10, ((.036,.083,.148,-.06), (.048,.082,.148,-.06), (.055,.08,.145,-.06))),
        (0, ((.049,.079,.145,-.06), (.071,.078,.14,-.058), (.093,.074,.118,-.039),
             (.119,.069,.09,-.017), (.144,.064,.075,-.004))),
    ):
        rows = []
        for h,w,d,offset in profile:
            row = []
            for j in range(32):
                a = tau*j/32
                row.append((x+w*cos(a)*max(.01,abs(cos(a)))**-.31,
                            offset+d*sin(a)*max(.01,abs(sin(a)))**-.31, h))
            rows.append(row)
        s.rings(rows, tile)
    for j in range(7):
        s.block((x,-.178+.041*j,.008), (.07 if j in (0,6) else .077,.013,.008), 6)
    s.block((x,-.197,.042), (.053,.014,.02), 7,.44)
    for y,z in ((-.131,.11),(-.068,.139)):
        s.line([(x-.073,y,.065), (x-.061,y-.002,z-.013), (x-.034,y,z-.004),
                (x+.034,y,z-.004), (x+.061,y+.003,z-.013), (x+.073,y,.065)], .011, 7)
        s.block((x+side*.059,y,z-.012), (.009,.014,.009), 5)


def _leg(s, k, side):
    x = side*.095
    s.group("Thigh"+str(k), (x,0,.913))
    _sleeve(s,x, ((.461,.062,.071), (.513,.076,.087), (.593,.08,.089),
                   (.708,.09,.104), (.819,.096,.115), (.915,.09,.105)), .31)
    s.line([(x+side*.059,-.058,.528), (x+side*.061,-.067,.644),
            (x+side*.056,-.085,.763), (x+side*.04,-.112,.864)], .003, 10)
    if side<0:
        rows = []
        for h in (.683,.719):
            rows.append([(x+.095*cos(a), .111*sin(a), h-.017*cos(a))
                         for a in [j*tau/32 for j in range(32)]])
        s.rings(rows, 7)
        s.block((x-.058,-.089,.713), (.012,.008,.022), 5)
        s.block((x-.098,-.007,.701), (.022,.056,.088), 6, .35)
        s.block((x-.119,-.007,.706), (.006,.046,.074), 7, .3)
        s.block((x-.124,-.005,.756), (.004,.022,.007), 2)
    else:
        # Tailored pleated flight-suit thigh cargo pocket hugging the outer thigh.
        s.block((x+.086,-.032,.708), (.024,.048,.076), 10, .42)
        s.block((x+.088,-.072,.702), (.022,.009,.068), 0, .35)
        s.block((x+.089,-.080,.748), (.023,.008,.024), 0, .35)
        s.block((x+.089,-.089,.735), (.009,.003,.008), 5)
        s.line([(x+.074,-.081,.648), (x+.074,-.081,.726)], .0025, 10)
    s.group("Shin"+str(k), (x,0,.485))
    _sleeve(s,x, ((.25,.071,.079), (.286,.087,.099), (.342,.081,.09),
                   (.41,.075,.08), (.48,.072,.076), (.512,.065,.073)), .25)
    s.form([(.447,.078,.085), (.489,.08,.089)], 7, 24, x=x)
    s.orb((x,-.056,.475), (.074,.052,.084), 6, 22, 14)
    _guard(s,x,-.109,.475,.07,.085,10)
    s.block((x+side*.075,-.004,.47), (.01,.028,.023), 5)
    _boot(s,k,x,side)


def _glove(s, k, x, side):
    s.group("Palm"+str(k), (x,0,.798))
    s.form([(.705,.041,.019), (.72,.053,.025), (.748,.05,.029,-.002),
            (.78,.043,.031), (.807,.035,.028)], 7, 26, x=x)
    thumb = [(x-side*.026,-.006,.768), (x-side*.054,-.017,.745),
             (x-side*.064,-.033,.721), (x-side*.059,-.046,.706)]
    s.orb(thumb[0], (.022,.025,.031), 7, 16, 10, -.36*side)
    s.line(thumb, .019, 7, .0115, 12)
    s.line(thumb[-2:], .013, 6, .011, 10)
    s.orb(thumb[-1], (.011,)*3, 6)
    s.block((x,.025,.752), (.033,.006,.023), 10,.34)
    for j in range(4):
        d = side*(j-1.5)*.025
        s.line([(x+.72*d,-.025,.775), (x+d,-.024,.743),
                (x+1.03*d,-.018,.72)], .003, 6, n=6)
        s.orb((x+d,.018,.723), (.011,.011,.014), 10)
    s.group("Digits"+str(k), (x,0,.722))
    for j,short in enumerate((.007,0,.005,.016)):
        d = side*(j-1.5)*.025
        bend = .004*j
        finger = [(x+d,0,.728), (x+1.07*d,-.004,.69+.42*short),
                  (x+1.13*d,-.018-bend,.66+short), (x+1.08*d,-.036-bend,.649+short)]
        s.line(finger, .0134, 7, .0102, 10)
        s.orb(finger[1], (.013,.014,.015), 7)
        s.line(finger[-2:], .0116, 6, .01, 10)
        s.orb(finger[-1], (.01,)*3, 6)
        s.orb((finger[1][0],.007,finger[1][2]), (.009,.005,.009), 10)


def _arm(s, k, side):
    x = side*.232
    s.group("Upper"+str(k), (x,0,1.358))
    _sleeve(s,x, ((1.032,.063,.066), (1.112,.069,.074), (1.225,.073,.08),
                   (1.352,.085,.093), (1.412,.068,.071)), .19)
    rows = []
    # Sleeker contoured aerospace shoulder pauldron hugging the deltoid.
    for z,w,d,slope in ((1.280,.076,.084,.040), (1.292,.083,.092,.039),
                        (1.362,.085,.092,.022), (1.410,.070,.077,.011),
                        (1.436,.046,.058,.005), (1.445,.022,.029,0)):
        rows.append([(x+w*cos(a), d*sin(a), z-side*slope*cos(a))
                     for a in [j*tau/32 for j in range(32)]])
    s.rings(rows, 1)
    s.line(rows[0]+rows[0][:1], .0055, 7)
    s.line(rows[1]+rows[1][:1], .0024, 10)
    s.bar((x+side*.066,-.029,1.341), (x+side*.080,-.045,1.341), .022, 5, n=20)
    s.bar((x+side*.079,-.044,1.341), (x+side*.083,-.049,1.341), .017, 9, n=20)
    s.block((x+side*.054,-.040,1.203), (.020,.021,.035), 10, .3)
    s.block((x+side*.055,-.062,1.203), (.016,.004,.028), 0)
    for j in (-1,0,1):
        s.block((x+side*.056,-.067,1.203+.012*j), (.009,.002,.002), 5)
    s.group("Fore"+str(k), (x,0,1.06))
    _sleeve(s,x, ((.792,.045,.048), (.861,.057,.064), (.978,.072,.079),
                   (1.04,.064,.069), (1.088,.057,.06)), .66)
    s.orb((x,-.04,1.055), (.058,.046,.059), 6, 20, 12)
    _guard(s,x,-.086,1.055,.054,.05,7)
    for j in (-1,0,1):
        s.line([(x-.036,-.088,1.054+j*.017), (x,-.099,1.054+j*.017),
                (x+.036,-.088,1.054+j*.017)], .003, 6)
    s.form([(.777,.041,.044), (.798,.055,.055), (.816,.057,.06)], 6, 28, x=x)
    s.form([(.796,.056,.06), (.806,.06,.063), (.837,.057,.064)], 10, 28, x=x)
    s.form([(.804,.061,.064), (.817,.06,.066)], 1, 28, x=x)
    if side>0:
        s.form([(.864,.061,.069), (.893,.065,.073)], 7, 28, x=x)
        s.block((x+.018,-.059,.901), (.030,.017,.062), 5, .28)
        s.block((x+.018,-.077,.901), (.023,.006,.054), 6)
        s.block((x+.018,-.084,.906), (.016,.003,.042), 9)
        s.block((x+.018,-.087,.909), (.011,.002,.032), 4)
        for j in (-1,0,1):
            s.block((x+.018+j*.010,-.085,.858), (.0028,.002,.0028), 2)
    else:
        s.line([(x-.038,-.05,.826), (x-.049,-.054,.91),
                (x-.059,-.041,.983)], .005, 10)
    _glove(s,k,x,side)


def build(sculpt):
    """Populate ID 10's rigid groups. The caller owns materials and export."""
    _torso(sculpt)
    for k, side in enumerate((-1,1)):
        _leg(sculpt,k,side)
        _arm(sculpt,k,side)
    _face(sculpt)
    _hair(sculpt)
    _comms(sculpt)
