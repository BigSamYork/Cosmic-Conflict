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


PALETTE = "c8c7bd e4e1d5 a6a69f c78e6e 53c6e5"
TILE_OVERRIDES = {
    5: "5c6062", 6: "252930", 7: "484745", 8: "38251e",
    9: "20404a", 10: "999990", 11: "c78e6e",
}
HEAD = (0, 0, 1.483)
BRIDGE = 1.658
UV_SPAN = .307


# Shared with the dye painter. Portrait measurements are mm, positive down.
def lids(x):
    t = (abs(x) - 46) / 26
    opening = max(0, 1 - t*t)
    mid = -6.4 - 1.6*t + .38*x/46
    return mid - 7.1*opening*(1 - .16*t), mid + 5.9*opening


def brow(x):
    a = abs(x)
    return -27 - .26*(a - 16) + .64*max(a - 55, 0) + 1.45*sin(.034*x)


def mouth(x):
    return 85.6 + 2.2*(x/39)**2 - 1.55*exp(-((abs(x)-14)/9)**2) - .032*x


# Height from bridge, half width, half depth, sagittal centre, in mm.
_SKULL = (
    (-152, 21, 31, -87), (-148, 39, 49, -79), (-137, 58, 72, -65),
    (-117, 83, 94, -42), (-101, 92, 108, -27), (-66, 99, 122, -16),
    (-36, 110, 131, -9), (-17, 113, 135, -6), (7, 111, 137, -5),
    (35, 114, 139, -4), (65, 114, 137, -1), (94, 108, 130, 3),
    (119, 95, 113, 7), (141, 72, 91, 9), (152, 54, 70, 10),
    (163, 32, 42, 12), (171, 2, 3, 12),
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
    eye = (-12*pad(45, -5, 34, 21) + 7*pad(46, -7, 22, 14)
           + 8*pad(44, brow(x), 39, 12) + 3*pad(10, -23, 18, 21))
    # The palpebral folds are part of the moving surface. Nothing opaque
    # remains in front of a shut eye or sits across the speaking mouth.
    eye += corner*(2.4*pad(46, upper-2, 34, 2.6) - 1.8*pad(46, upper-6, 35, 2)
                   + 1.8*pad(46, lower+1, 30, 2.8) - 1.2*pad(43, lower+7, 24, 3))
    nose = (8*pad(0, -5, 17, 29) + 25*pad(0, 23, 13, 30)
            + 23*pad(0, 39, 16, 12) + 13*pad(17, 44, 9, 9)
            - 4*pad(13, 49, 5, 3) + 6*pad(0, 49, 6, 7))
    fold = 24 + .45*(y-48) + 5*sin((y-48)*.067) + .02*x
    cheeks = (11*pad(64, 21, 34, 27) - 7*pad(79, 64, 19, 31)
              - 2.6*pad(fold, 68, 4, 24) + 3.6*pad(fold+9, 63, 14, 23))
    lip = mouth(x)
    jaw = (10*pad(0, 79, 49, 32) + 2.3*pad(6, 64, 4, 11)
           + 4.6*pad(11, lip-5, 20, 5) + 6*pad(0, lip+6, 27, 6)
           - 1.5*pad(0, lip, 33, 2) - 2*pad(0, 105, 25, 5)
           + 9*pad(0, 130, 34, 17) - 2*pad(0, 130, 4, 8))
    return eye + nose + cheeks + jaw


def _depth(x, down):
    width, depth, offset = _section(_SKULL, -down)
    front = sqrt(max(0, 1-(x/width)**2))
    return offset - depth*front**.73 - front*_relief(x, down)


def _face(s):
    s.group("Orbital", HEAD)
    # Concentrate samples over the lids and lip rolls, not the occiput.
    heights = (list(range(-152, -112, 4)) + list(range(-112, -66, 2))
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
    for sign in (-1, 1):
        for j in range(13):
            strand = []
            for k in range(5):
                x = sign*(14 + 4.55*j + k*2.3)
                y = brow(x) + (3.7-1.55*k)*(.96-.04*j) + 1.6*sin(j*4)
                strand.append((x*.001, (_depth(x, y)-.7)*.001, BRIDGE-y*.001))
            s.line(strand, .00105, 8, .00025, 5)


def _hair_point(a, t, lift=0):
    # Receded temples, a broken central peak and a left-to-right brush.
    edge = (94 - 16*exp(-((a-.066)/.23)**2) - 44*sin(a)**4
            - 74*(1-cos(a)) + 3*sin(11*a+.5) + 1.1*cos(23*a))
    h = edge + (171-edge)*sin(t*pi/2)
    w, d, offset = _section(_SKULL, h)
    bulk = min(1, 14*t)*(1-t)**.48
    ridge = bulk*(8 + 1.6*sin(31*a-7*t) + 1.2*sin(19*a+5*t)) + lift
    front = cos(a)**.73 if cos(a)>0 else cos(a)
    return ((w+ridge)*sin(a)*.001 + .009*sin(t*pi),
            (offset-(d+ridge)*front)*.001,
            BRIDGE + (h + .74*ridge*sin(t*pi/2) + 6*t)*.001)


def _hair(s):
    angles = [i*tau/112-pi for i in range(112)]
    cap = [[_hair_point(a, t/30) for a in angles] for t in range(31)]
    s.rings(cap, 8, True, False)
    # Close only the crown; a bottom cap across a non-planar hairline
    # would cut through the face. Embed the roots in the forehead.
    s.rings([cap[-1], [(x*.2, .012+(y-.012)*.2, z+.0003)
                       for x, y, z in cap[-1]]], 8)
    for j in range(46):
        root = -pi + tau*(j+.17*sin(3*j))/46
        wave = .35*cos(root) - .19*sin(2*root)
        rows = []
        for k in range(13):
            t = k/12
            a = root + wave*sin(t*1.92)
            height = (.57+.16*sin(13*j))*t
            fan = (.085+.017*cos(j*7))*(.14+sin(pi*t)**.65)
            lift = (3.8+1.7*cos(17*j))*sin(pi*t)
            rows.append([_hair_point(a+u*fan, height, lift*(1-u*u)-.4)
                         for u in (-1, -.47, .1, .52, 1)])
        s.rings(rows, 8, True, False)
        s.line([row[2] for row in rows], .00065, 8, .00027, 5)
    for sign in (-1, 1):
        for j in range(5):
            s.line([_hair_point(sign*(1.09+.042*j), .14),
                    (sign*(.099+j*.002), -.069+.004*j, BRIDGE+.022),
                    (sign*(.096+j*.002), -.069+.004*j, BRIDGE-.027-j*.004)],
                   .0046, 8, .0008)


def _comms(s):
    z = BRIDGE
    for side in (-1, 1):
        for a, b, r, tile in ((.104,.128,.057,6), (.126,.14,.053,5),
                              (.139,.148,.048,1), (.147,.15,.03,10)):
            s.bar((a*side,.002,z), (b*side,.002,z), r, tile, n=28)
        s.block((side*.143, .003, z+.045), (.012,.023,.028), 5)
        for h in (-.012, 0, .012):
            s.block((side*.151, .002, z+h), (.002,.015,.002), 5)
        s.line([(side*.134,-.031,z+.03), (side*.133,-.04,z-.046),
                (side*.114,-.076,z-.081), (side*.066,-.118,z-.104)], .008, 6, .005)
        s.line([(side*.136,-.038,z+.025), (side*.136,-.047,z-.043),
                (side*.112,-.087,z-.08)], .003, 2)
        s.block((side*.066,-.118,z-.104), (.009,.006,.008), 5)
    # A narrow padded bridge leaves the swept forelock visible.
    for tile, width, inner, outer in ((6,.036,0,.01), (1,.03,.009,.018)):
        rows = []
        for j in range(39):
            a = .21 + (pi-.42)*j/38
            rows.append([((.132+r)*cos(a), y+.016, z+(.185+r)*sin(a))
                         for r,y in ((inner,-width), (outer,-.85*width),
                                     (outer,.85*width), (inner,width))])
        s.rings(rows, tile)
    s.block((0,.016,z+.2), (.042,.037,.008), 1)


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
    # The reference's recessed ice-blue mission roundel and opposite air port.
    s.bar((.088,-.145,1.322), (.088,-.166,1.322), .036, 5, n=28)
    s.gem(.088,-.171,1.322,.026,9)
    s.orb((.088,-.19,1.328), (.009,.003,.006), 4)
    s.block((-.095,-.152,1.326), (.018,.009,.016), 5)
    for k in (-1,0,1):
        s.block((-.095+.008*k,-.162,1.326), (.0018,.003,.011), 2)
    s.form([(1.392,.123,.117), (1.445,.112,.099), (1.487,.091,.08),
            (1.553,.077,.072)], 6, 36)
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
        s.orb((x+side*w*.59,y+.003,z+.39*h), (.004,.003,.004), 5)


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
        s.block((x-.102,-.007,.701), (.026,.063,.093), 6)
        s.block((x-.127,-.007,.706), (.006,.051,.078), 7)
        s.block((x-.132,-.005,.76), (.005,.024,.008), 2)
    else:
        s.block((x+.091,-.044,.708), (.041,.055,.082), 10, .35)
        s.block((x+.091,-.093,.701), (.039,.011,.072), 0)
        s.block((x+.091,-.106,.751), (.04,.009,.028), 0)
        s.block((x+.091,-.117,.734), (.011,.004,.01), 5)
        s.line([(x+.065,-.105,.643), (x+.065,-.105,.728)], .003, 10)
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
    for z,w,d,slope in ((1.277,.084,.093,.043), (1.289,.093,.104,.043),
                        (1.365,.095,.103,.024), (1.416,.076,.083,.012),
                        (1.444,.049,.063,.005), (1.453,.024,.032,0)):
        rows.append([(x+w*cos(a), d*sin(a), z-side*slope*cos(a))
                     for a in [j*tau/32 for j in range(32)]])
    s.rings(rows, 1)
    s.line(rows[0]+rows[0][:1], .006, 7)
    s.line(rows[1]+rows[1][:1], .0025, 10)
    s.bar((x+side*.073,-.033,1.341), (x+side*.089,-.05,1.341), .024, 5, n=20)
    s.bar((x+side*.088,-.05,1.341), (x+side*.093,-.055,1.341), .019, 9, n=20)
    s.block((x+side*.056,-.042,1.203), (.022,.023,.037), 10)
    s.block((x+side*.057,-.067,1.203), (.018,.004,.03), 0)
    for j in (-1,0,1):
        s.block((x+side*.058,-.073,1.203+.013*j), (.01,.002,.002), 5)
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
        s.form([(.864,.062,.071), (.893,.067,.075)], 7, 28, x=x)
        s.block((x+.021,-.063,.901), (.034,.02,.066), 5)
        s.block((x+.021,-.084,.901), (.026,.008,.058), 6)
        s.block((x+.021,-.093,.906), (.018,.003,.044), 9)
        s.block((x+.021,-.097,.909), (.012,.002,.033), 4)
        for j in (-1,0,1):
            s.block((x+.021+j*.011,-.095,.855), (.003,.002,.003), 2)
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
