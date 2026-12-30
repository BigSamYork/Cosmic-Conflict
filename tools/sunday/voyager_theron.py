"""09 · Captain Theron Vance, Drift-Fleet Warden. Sculpt space, front at -Y."""

from math import cos, exp, hypot, pi, sin, sqrt, tau
import voyager_theron_face


PALETTE = "42475a d9d4bf bda071 a76a50 67dcec"
FINISH = ["575b5c","322631","4f362d","e4b9a6","142433","8e3438","d69779"]
COAT, SHELL, TRIM, WEB, SIGNAL = 0, 1, 2, 3, 4
IRON, INK, HIDE, CANVAS, GLASS = 5, 6, 7, 8, 9
HELMET_Z = 1.633


def _between(a, b, t):
    return tuple(u + (v - u) * t for u, v in zip(a, b))


def _loop(sc, row, r, tile):
    sc.line(row + row[:1], r, tile, n=6)


def _panel(sc, rows, tile, side):
    sc.rings(rows if side > 0 else [row[::-1] for row in rows], tile, close=False)


def _padded(sc, x, profile, tile, phase):
    """Bias-cut folds travel across the profile rather than forming stacked cuffs."""
    rows = []
    for z, w, d, y in profile:
        row = []
        for j in range(28):
            a = tau * j / 28
            pull = sin(2*a + phase + z*8) + .6*cos(3*a - z*13)
            fold = sin(z*74 + 1.7*pull + phase)
            r = 1 + .027*fold**3 + .021*cos(5*a + z*16 + phase)
            row.append((x + w*r*cos(a), y + d*r*sin(a), z + .006*pull))
        rows.append(row)
    sc.rings(rows, tile)
    return rows


def _coat_tail(sc, k, side):
    sc.group("Flap" + str(k), (side*.095, 0, .913))

    def point(u, v, loft=0.):
        q = 1 - v
        front = -1.257 + .143*q
        a = front + u*(1.55 - .069*q - front)
        # Pinched below the hand, released over the knee, with a box pleat aft.
        pleat = .014*exp(-((a - .67 - .13*v)/.13)**2) - .011*exp(-((a - .86)/.12)**2)
        fold = .006*sin(7*a + side*.48 + q*2) + .004*cos(13*a - 3*v + side)
        ease = loft + (fold + pleat)*(.22 + .78*q)
        width = .195 + .106*q**2.4 - .016*exp(-((q - .55)/.2)**2)
        hem = .437 + .066*cos(a)**3 + .044*u**8 + .008*sin(5*a + side) - .009*k
        return (side*(width + ease)*cos(a), .038*q*q + (.156 + .053*q + ease)*sin(a),
                hem + (.987 - hem)*v)

    # Separate faces for the turned lining and broad hem tape; the back vent
    # stays open all the way to the waistband, even with opposed thighs.
    us = [0., .021] + [.021 + .979*j/32 for j in range(1, 33)]
    vs = [0., .061] + [.061 + .939*j/18 for j in range(1, 19)]
    face = [[point(u, v) for u in us] for v in vs]
    _panel(sc, [[point(u, v, -.004) for u in us] for v in vs], INK, -side)
    _panel(sc, face[:2], WEB, side)
    _panel(sc, [row[:2] for row in face[1:]], WEB, side)
    _panel(sc, [row[1:] for row in face[1:]], COAT, side)
    sc.line(face[0], .0045, HIDE)
    sc.line(face[1], .0022, TRIM)
    for col, r, tile in ((0, .0045, TRIM), (1, .002, HIDE), (11, .002, INK),
                         (24, .0025, INK), (-1, .004, HIDE)):
        sc.line([row[col] for row in face], r, tile, n=6)

    # Hip retention loop, with both snaps on this leaf rather than on the belt.
    sling = [point(.019 + .334*t, .91 - .113*sin(t*pi) - .048*t, .009 + .012*sin(pi*t))
             for t in (j/16 for j in range(17))]
    sc.line(sling, .011, HIDE, n=9)
    for p in (sling[0], sling[-1]):
        sc.orb(p, (.014, .013, .014), TRIM)
    if k == 0:
        # A snag closed with a short run of uneven sailmaker's herringbone.
        mend = [(.122, .238), (.139, .257), (.151, .246), (.16, .269), (.177, .26)]
        sc.line([point(u, v, .002) for u, v in mend], .003, INK)
        for u, v in mend:
            sc.bar(point(u - .003, v + .01, .004), point(u + .005, v - .007, .004),
                   .0015, WEB, n=5)
    else:
        for u, v, length in ((.08, .16, .027), (.088, .176, .012), (.277, .315, .032)):
            sc.line([point(u, v, .002), point(u + .011, v + length, .002)], .002, WEB, .0006)


def _jacket(sc):
    sc.group("Chest", (0, 0, .913))
    sc.form([(.789, .091, .092), (.848, .161, .122), (.923, .18, .135),
             (1.013, .166, .134), (1.102, .166, .141), (1.209, .188, .154, -.006),
             (1.312, .207, .153, -.005), (1.377, .206, .134), (1.433, .118, .099)], CANVAS, 36)
    sc.form([(.784, .059, .029, -.101), (.802, .082, .04, -.102),
             (.91, .074, .042, -.111), (.981, .063, .038, -.112)], SHELL, 20)
    sc.line([(-.068, -.126, .816), (0, -.142, .807), (.068, -.126, .816)], .003, WEB)
    sc.line([(0, -.137, 1.019), (0, -.144, 1.103), (0, -.162, 1.212)], .003, WEB)

    for side in (-1, 1):
        rows = []
        for z, w, d, edge in ((.904, .2, .158, -1.18), (.973, .19, .155, -1.25),
                              (1.049, .182, .152, -1.19), (1.073, .187, .156, -1.18),
                              (1.115, .181, .154, -1.22), (1.194, .202, .175, -1.27),
                              (1.302, .219, .173, -1.22), (1.38, .219, .153, -1.06),
                              (1.437, .155, .111, -.94)):
            row = []
            for j in range(29):
                a = edge + (pi/2 - edge)*j/28
                dart = .004*cos(8*a + z*14 + side)
                row.append((side*(w + dart)*cos(a), (d + dart)*sin(a),
                            z + .012*sin(2*a + z*8)*sin(pi*j/28)))
            rows.append(row)
        _panel(sc, rows, COAT, side)
        sc.line([row[0] for row in rows], .008, WEB)
        sc.line([row[1] for row in rows], .003, INK)
        sc.line([row[19] for row in rows], .003, INK)
        sc.line(rows[0], .004, HIDE)

    # Keep the front of the floating lock low for the chin regulator on a nod.
    sc.form([(1.355, .109, .104), (1.413, .133, .119), (1.516, .106, .108),
             (1.554, .088, .095)], INK, 32)
    lock = []
    for z, w, d in ((1.356, .166, .156), (1.377, .18, .16), (1.398, .175, .161),
                    (1.408, .171, .158), (1.437, .157, .147), (1.443, .142, .133)):
        lock.append([(w*cos(a), d*sin(a), z + .025*(1 + sin(a)))
                     for a in (tau*j/40 for j in range(40))])
    sc.rings(lock, SHELL)
    for j, r, tile in ((1, .006, WEB), (2, .004, IRON), (-1, .008, INK)):
        _loop(sc, lock[j], r, tile)
    sc.block((0, -.158, 1.4), (.028, .009, .023), IRON)
    sc.block((0, -.168, 1.405), (.017, .004, .008), TRIM)


def _harness(sc, side):
    path = [(side*x, y, z) for x, y, z in (
        (.131, -.112, 1.013), (.136, -.125, 1.136), (.143, -.143, 1.238),
        (.143, -.142, 1.326), (.15, -.119, 1.38), (.161, -.067, 1.431),
        (.16, -.006, 1.453), (.151, .065, 1.445), (.141, .127, 1.418), (.132, .18, 1.376))]
    rows = []
    for j, (x, y, z) in enumerate(path):
        _, y0, z0 = path[max(j - 1, 0)]
        _, y1, z1 = path[min(j + 1, len(path) - 1)]
        length = hypot(y1 - y0, z1 - z0)
        rows.append([(x + u, y + v*(z1 - z0)/length, z - v*(y1 - y0)/length)
                     for u, v in ((-.025, -.011), (.025, -.011), (.029, 0),
                                  (.025, .011), (-.025, .011), (-.029, 0))])
    sc.rings(rows, HIDE, False)
    for col in (0, 1):
        sc.line([row[col] for row in rows], .0024, WEB)
    x = side*.143
    sc.block((x, -.154, 1.334), (.034, .012, .036), IRON)
    sc.block((x, -.166, 1.334), (.026, .004, .028), HIDE)
    sc.bar((x - .031, -.172, 1.341), (x + .031, -.172, 1.341), .006, TRIM)
    hose = [(side*u, y, z) for u, y, z in (
        (.083, -.185, 1.245), (.102, -.187, 1.21), (.139, -.171, 1.16),
        (.169, -.143, 1.134), (.186, -.115, 1.14), (.185, -.09, 1.159), (.158, -.074, 1.19))]
    sc.line(hose, .014, INK, n=12)
    for j in (0, 5):
        sc.bar(hose[j], hose[j + 1], .019, IRON, n=12)
    for j, t in ((1, .11), (1, .31), (2, .72), (3, .15), (4, .69)):
        a, b = hose[j:j + 2]
        sc.bar(_between(a, b, t), _between(a, b, t + .1), .016, WEB, n=10)


def _belt(sc):
    sc.form([(.947, .2, .17), (.957, .207, .173), (1.015, .205, .171),
             (1.027, .196, .165)], HIDE, 36)
    sc.block((0, -.174, .987), (.061, .015, .032), IRON)
    sc.block((0, -.189, .987), (.044, .004, .021), INK)
    sc.block((-.007, -.194, .987), (.033, .004, .014), WEB)
    sc.bar((.024, -.201, .987), (.047, -.201, .987), .006, TRIM)
    for side in (-1, 1):
        x = side*.135
        sc.block((side*.074, -.16, .987), (.009, .014, .043), WEB)
        sc.block((x, -.13, .979), (.051, .041, .068), HIDE, .3)
        sc.block((x, -.169, 1.001), (.051, .009, .037), WEB if side < 0 else HIDE)
        sc.block((x, -.18, .983), (.013, .005, .043), HIDE if side < 0 else WEB)
        sc.bar((x, -.183, .959), (x, -.191, .959), .009, TRIM)
        sc.line([(x - .042, -.169, .966), (x - .039, -.169, .931),
                 (x + .038, -.169, .929), (x + .042, -.169, .957)], .002, WEB)


def _dispatch(sc):
    # A glove-sized channel wheel opposite a single uncatalogued contact.
    sc.block((0, -.172, 1.282), (.117, .033, .083), INK, .32)
    sc.block((0, -.202, 1.284), (.106, .013, .072), IRON)
    sc.block((0, -.214, 1.286), (.1, .008, .065), SHELL)
    sc.block((-.031, -.223, 1.309), (.048, .004, .028), WEB)
    for j in range(5):
        sc.block((-.065 + j*.012, -.228, 1.31), (.002, .002, .019), INK)
    sc.block((.052, -.222, 1.307), (.029, .007, .033), INK)
    sc.block((.052, -.23, 1.308), (.019, .003, .024), SIGNAL)
    sc.bar((-.053, -.219, 1.256), (-.053, -.241, 1.256), .025, IRON, n=14, hard=True)
    sc.hoop((-.053, -.24, 1.256), .021, .003, TRIM, n=18)
    sc.line([(-.053, -.242, 1.256), (-.043, -.242, 1.271)], .003, CANVAS)
    for j, tile in enumerate((INK, IRON, SIGNAL)):
        x = .018 + j*.021
        sc.bar((x, -.221, 1.252), (x, -.229, 1.252), .007, tile)
    for x in (-.087, .087):
        for z in (1.237, 1.335):
            sc.bar((x, -.22, z), (x, -.226, z), .004, IRON, n=6)
    sc.line([(-.081, -.222, 1.242), (-.073, -.222, 1.233), (-.058, -.222, 1.23)],
            .002, WEB, .0006)


def _relay_pack(sc):
    sc.block((0, .164, 1.258), (.164, .077, .221), HIDE, .29)
    sc.block((0, .222, 1.26), (.149, .041, .197), IRON, .31)
    sc.block((0, .258, 1.26), (.132, .011, .177), COAT)
    for side in (-1, 1):
        x = side*.148
        sc.line([(x, .151, 1.054), (x, .235, 1.079), (x, .239, 1.422),
                 (x, .206, 1.469), (x, .129, 1.451)], .015, WEB, n=10)
        sc.block((x, .244, 1.131), (.018, .015, .042), IRON)
    # Manual rescue-line reel, loose end captured in a fairlead.
    sc.bar((-.028, .26, 1.273), (-.028, .28, 1.273), .11, INK, n=32)
    sc.hoop((-.028, .28, 1.273), .105, .008, WEB, n=32)
    line = []
    for j in range(113):
        a = -tau*(112 - j)/28
        r = .035 + .059*j/112
        line.append((-.028 + r*cos(a), .285, 1.273 + r*sin(a)))
    sc.line(line + [(.066, .285, 1.203), (.081, .277, 1.148)], .007, CANVAS)
    sc.bar((-.028, .277, 1.273), (-.028, .301, 1.273), .034, IRON, n=16)
    sc.bar((-.028, .305, 1.273), (-.081, .305, 1.226), .01, TRIM)
    sc.bar((-.081, .298, 1.226), (-.081, .322, 1.226), .014, HIDE)
    sc.block((.077, .28, 1.16), (.023, .015, .017), TRIM)
    sc.block((.107, .268, 1.348), (.026, .02, .069), WEB)
    sc.block((.107, .288, 1.364), (.018, .004, .027), INK)
    sc.block((.107, .293, 1.373), (.011, .002, .004), SIGNAL)

    pivot = (.181, .173, 1.472)
    sc.bar((.115, .173, 1.408), pivot, .027, IRON, n=14)
    sc.orb(pivot, (.03,)*3, INK, 16, 10)
    sc.group("Lamp", pivot)
    sc.line([pivot, (.228, .173, 1.51), (.24, .167, 1.565), (.24, .156, 1.633)],
            .013, IRON, n=10)
    sc.bar((.24, .162, 1.588), (.24, .156, 1.624), .018, TRIM, n=12)
    sc.block((.24, .152, 1.645), (.052, .039, .034), IRON, .32)
    sc.block((.24, .115, 1.645), (.046, .012, .031), INK)
    sc.block((.24, .102, 1.645), (.035, .004, .021), SIGNAL)
    for x in (.214, .265):
        sc.bar((x, .096, 1.62), (x, .096, 1.67), .003, WEB)
    sc.block((.24, .134, 1.678), (.049, .04, .005), SHELL)


def _annulus(sc, rows, tile):
    # Close the circumference only. Sculpt's normal end caps would seal the face.
    sc.rings([row + row[:1] for row in rows], tile, close=False)


def _section(y, w, h, z=HELMET_Z, wrap=0., radius=None):
    # A broad brow and a tucked jaw. The forward sections sit on concentric
    # spheres about the hinge so the return lip can sweep over the crown.
    row = []
    for j in range(48):
        a = tau*j/48
        u, v = cos(a), sin(a)
        x = w*u*(1 + .084*v + .18*v*v)
        dz = h*v*(1 + .13*u*u)
        depth = -sqrt(radius*radius - x*x - dz*dz) if radius else y + wrap*u*u
        row.append((x, depth, z + dz))
    return row


def _helmet(sc):
    sc.group("Head", (0, 0, 1.483))
    sc.form([(1.445, .086, .085), (1.48, .108, .1), (1.51, .093, .081, .017)], INK, 28)
    shell = [_section(*p) for p in (
        (.165, .015, .017, 1.644, 0), (.158, .052, .062, 1.644, 0),
        (.137, .089, .106, 1.644, 0), (.098, .124, .139, 1.642, 0),
        (.046, .146, .159, 1.641, 0), (-.008, .152, .169, 1.64, .005),
        (-.064, .149, .163, 1.639, .025), (-.103, .141, .143, 1.635, .043),
        (-.129, .132, .125, 1.632, .052))]
    lining = [[(.94*x, .94*y, HELMET_Z + .94*(z - HELMET_Z)) for x, y, z in row]
              for row in shell]
    # The only solid ends are behind the occiput, at positive Y.
    sc.rings(shell[:2], SHELL)
    sc.rings(lining[:2], INK)
    _annulus(sc, shell[1:], SHELL)
    socket = [_section(0, .132, .121, radius=.187), _section(0, .126, .115, radius=.19),
              _section(0, .118, .107, radius=.19), _section(0, .118, .107, radius=.173)]
    _annulus(sc, [shell[-1], socket[0]], SHELL)
    _annulus(sc, socket + lining[:0:-1], INK)
    _loop(sc, shell[3], .0035, WEB)
    _loop(sc, shell[-2], .003, IRON)
    for j in (9, 15):
        sc.line([row[j] for row in shell[3:-1]], .003, WEB, n=6)
        sc.line([row[j] for row in shell[6:]], .005, TRIM, n=7)
    for side in (-1, 1):
        for start, end, r, tile in ((.136, .157, .058, INK), (.155, .166, .049, IRON),
                                    (.165, .171, .037, SHELL), (.17, .175, .021, WEB)):
            sc.bar((side*start, 0, HELMET_Z), (side*end, 0, HELMET_Z), r, tile, n=22)
        sc.line([(side*.161, -.043, 1.648), (side*.157, -.028, 1.68),
                 (side*.151, .008, 1.695), (side*.144, .049, 1.67)], .006, HIDE)
        sc.line([(side*.15, -.015, 1.594), (side*.135, -.056, 1.552),
                 (side*.086, -.114, 1.522), (side*.024, -.139, 1.501)], .009, IRON)
    # An abraded port-side brow, not a second painted highlight in the glass.
    sc.line(shell[7][17:21], .0042, WEB, .001)
    sc.line([shell[6][17], _between(shell[6][18], shell[7][18], .68)], .002, IRON, .0007)
    sc.bar((0, -.102, 1.496), (0, -.149, 1.494), .032, IRON, n=22)
    sc.hoop((0, -.149, 1.494), .026, .004, TRIM, n=24)
    sc.bar((0, -.148, 1.494), (0, -.153, 1.494), .022, INK, n=20)
    for j in range(-2, 3):
        sc.block((0, -.154, 1.494 + .007*j), (.017 - .002*j*j, .002, .0018),
                 SIGNAL if j == 0 else IRON)


def _visor(sc):
    sc.group("Visor", (0, 0, HELMET_Z))
    lip = [_section(0, .131, .12, radius=.194), _section(0, .134, .122, radius=.2),
           _section(0, .119, .108, radius=.201), _section(0, .119, .108, radius=.194)]
    _annulus(sc, lip + lip[:1], IRON)
    _loop(sc, lip[1], .003, INK)
    _loop(sc, lip[2], .003, TRIM)

    def pane(r, offset=0.):
        return _section(0, .119*r, .108*r, radius=.21 - .009*r*r + offset)

    # Return the glass on itself so lifting it reveals a concave underside,
    # not a flat polygon spanning the rim.
    radii = [1 - .999*j/20 for j in range(21)]
    outer = [pane(r) for r in radii]
    inner = [pane(r, -.002) for r in radii]
    _annulus(sc, outer, GLASS)
    _annulus(sc, inner[::-1], GLASS)
    sc.rings([inner[-1], outer[-1]], GLASS)
    glint = pane(.81, .0006)
    sc.line(glint[14:19], .0018, 11, .0004, n=6)
    sc.line(pane(.75, .0005)[17:19], .001, 11, .0004, n=5)
    for side in (-1, 1):
        sc.line([(side*x, y, HELMET_Z) for x, y in (
            (.132, -.148), (.151, -.136), (.173, -.105), (.181, -.054), (.181, 0))],
            .01, IRON, .012, n=10)
        sc.bar((side*.174, 0, HELMET_Z), (side*.187, 0, HELMET_Z), .024, TRIM, n=16)
        sc.bar((side*.186, 0, HELMET_Z), (side*.19, 0, HELMET_Z), .014, INK, n=8)


def _leg(sc, k, side):
    x = side*.095
    sc.group("Thigh" + str(k), (x, 0, .913))
    thigh = _padded(sc, x, [
        (.452, .066, .067, 0), (.489, .077, .084, 0), (.526, .084, .095, -.004),
        (.549, .088, .091, -.003), (.571, .08, .088, .002), (.602, .089, .099, .004),
        (.668, .087, .105, .004), (.75, .095, .114, 0), (.822, .098, .117, .006),
        (.918, .095, .111, .003), (.963, .077, .082, 0)], INK, 1.04*side)
    sc.line([row[21 + side*2] for row in thigh], .0028, HIDE)
    sc.group("Shin" + str(k), (x, 0, .485))
    sc.orb((x, 0, .485), (.077, .084, .081), INK, 20, 12)
    _padded(sc, x, [
        (.316, .07, .075, .008), (.352, .084, .089, .008), (.371, .091, .099, .008),
        (.396, .083, .092, .007), (.416, .089, .102, .012), (.449, .079, .087, .004),
        (.486, .074, .079, 0), (.515, .067, .072, 0)], INK, -.71*side)
    sc.orb((x, -.064, .472), (.072, .04, .069), HIDE, 20, 12)
    sc.form([(.421, .034, .018), (.446, .065, .032), (.488, .063, .037),
             (.521, .046, .026)], INK, 16, x=x, y=-.076)
    sc.line([(x - .05, -.098, .458), (x, -.111, .443), (x + .05, -.098, .458)], .003, WEB)

    sc.form([(.061, .056, .062), (.124, .063, .068), (.154, .07, .077),
             (.171, .061, .068), (.19, .069, .075), (.212, .064, .07),
             (.285, .077, .088, .011), (.333, .082, .095, .013), (.365, .078, .083, .007)],
            HIDE, 28, x=x)
    sc.form([(.325, .085, .098, .012), (.343, .088, .102, .011),
             (.363, .083, .096, .009)], WEB, 24, x=x)
    sc.form([(.139, .073, .08), (.163, .074, .082)], INK, 24, x=x)
    sc.block((x + side*.072, -.014, .151), (.009, .021, .016), TRIM)
    sc.block((x, -.085, .317), (.032, .01, .026), IRON)
    sc.block((x, -.095, .317), (.021, .004, .015), WEB)
    for edge in (-1, 1):
        sc.line([(x + edge*.048, -.044, .149), (x + edge*.031, -.069, .216),
                 (x + edge*.038, -.067, .292), (x + edge*.062, -.059, .341)], .005, WEB)
        for j in range(3):
            z = .195 + j*.032
            sc.line([(x + edge*.034, -.062, z), (x, -.083, z + .015),
                     (x - edge*.034, -.063, z + .032)], .0035, INK)
    sc.line([(x, .07, .136), (x, .078, .205), (x, .104, .308), (x, .109, .349)], .005, WEB)


def _boot(sc, k, side):
    x = side*.095
    sc.group("Foot" + str(k), (x, 0, .078))
    sc.orb((x, 0, .104), (.069, .075, .073), HIDE, 20, 12)

    def last(z, w, d, y):
        row = []
        for j in range(32):
            a = tau*j/32
            u, v = cos(a), sin(a)
            row.append((x + w*u*(1 - .085*v + .24*v*v) - .007*side*max(0, -v),
                        y + d*v*(1 + .2*u*u), z + .006*max(0, -v)**4))
        return row

    sole = [last(.012, .082, .144, -.059), last(.022, .087, .149, -.059),
            last(.038, .086, .147, -.059), last(.046, .082, .143, -.059)]
    sc.rings(sole, INK)
    _loop(sc, sole[2], .003, WEB)
    for y, w in ((-.18, .055), (-.15, .074), (-.119, .079), (-.088, .079),
                 (-.056, .073), (.004, .068), (.033, .059), (.061, .044)):
        sc.block((x, y, .011), (w, .011, .011), INK, .28)
    upper = [sole[-1], last(.066, .081, .141, -.06), last(.082, .079, .135, -.056),
             last(.099, .073, .107, -.036), last(.122, .067, .088, -.015),
             last(.148, .063, .073, 0)]
    sc.rings(upper[2:], HIDE)
    sc.rings([row[30:] + row[:19] for row in upper[:3]], HIDE, close=False)
    sc.rings([row[18:31] for row in upper[:3]], WEB, close=False, smooth=False)
    sc.line(upper[2][18:31], .004, HIDE)
    for j, (y, z) in enumerate(((-.148, .103), (-.124, .115), (-.102, .129))):
        w = .053 - .003*j
        sc.line([(x - w, y + .015, z - .015), (x, y, z),
                 (x + w, y + .015, z - .015)], .006, INK, n=8)
    if k == 1:
        sc.line(upper[1][24:28], .0028, HIDE, .0008)


def _shoulder(sc, x, side):
    rows = []
    for z, w, d, drop in ((1.245, .104, .111, .041), (1.253, .107, .114, .04),
                          (1.281, .104, .112, .036), (1.295, .1, .11, .034),
                          (1.36, .096, .105, .024), (1.404, .086, .091, .017),
                          (1.435, .063, .066, .009), (1.452, .025, .029, 0)):
        rows.append([(x + w*cos(a), d*sin(a), z - side*drop*cos(a))
                     for a in (tau*j/32 for j in range(32))])
    sc.rings(rows[:3], WEB)
    sc.rings(rows[2:], COAT)
    _loop(sc, rows[0], .004, INK)
    _loop(sc, rows[2], .0035, TRIM)
    # Angled duty flashes face three-quarter views as well as the front plate.
    def badge(u, height, depth):
        return (x + side*(.64*depth + .768*u), -.768*depth + .64*u, 1.335 + height)

    sc.bar(badge(0, 0, .087), badge(0, 0, .113), .048, WEB, n=8, hard=True)
    sc.bar(badge(0, 0, .112), badge(0, 0, .116), .039, COAT, n=8, hard=True)
    if side > 0:
        arc = [badge(.023*cos(a), .023*sin(a), .118) for a in (.7 + 4.9*j/20 for j in range(21))]
        sc.line(arc, .004, TRIM)
        sc.orb(badge(.008, 0, .118), (.007,)*3, CANVAS)
    else:
        for h in (-.012, .005):
            sc.line([badge(-.023, h, .118), badge(0, h + .011, .118),
                     badge(.023, h, .118)], .004, TRIM)


def _arm(sc, k, side):
    x = side*.232
    sc.group("Upper" + str(k), (x, 0, 1.358))
    sleeve = _padded(sc, x, [
        (1.024, .057, .064, .002), (1.068, .068, .074, 0), (1.094, .074, .081, 0),
        (1.112, .066, .072, .004), (1.145, .077, .086, .002), (1.186, .078, .09, 0),
        (1.257, .086, .095, -.004), (1.338, .091, .101, 0), (1.386, .079, .088, 0),
        (1.416, .046, .059, 0)], COAT, side*.88)
    sc.line([row[21 + side*2] for row in sleeve[:8]], .003, INK)
    _shoulder(sc, x, side)
    sc.group("Fore" + str(k), (x, 0, 1.06))
    sc.orb((x, 0, 1.06), (.069, .076, .072), COAT, 22, 14)
    _padded(sc, x, [
        (.78, .041, .046, 0), (.821, .053, .056, 0), (.865, .058, .065, 0),
        (.934, .067, .075, .003), (.996, .074, .078, .005), (1.022, .07, .074, .006),
        (1.048, .066, .071, 0), (1.076, .059, .063, 0)], COAT, -side*1.27)
    sc.form([(.797, .053, .057), (.817, .059, .065), (.839, .059, .065)], INK, 24, x=x)
    sc.form([(.821, .061, .067), (.832, .061, .067)], TRIM, 24, x=x)
    sc.form([(.834, .059, .064), (.856, .066, .073), (.971, .079, .085),
             (.995, .078, .084), (1.006, .073, .078)], SHELL, 28, x=x)
    sc.form([(.976, .08, .086), (.996, .081, .087)], WEB, 28, x=x)
    sc.line([(x + side*.065, 0, .851), (x + side*.078, 0, .965),
             (x + side*.08, 0, .995)], .004, IRON)
    if k == 1:
        sc.block((x + .018, -.08, .918), (.046, .021, .078), IRON, .32)
        sc.block((x + .018, -.101, .918), (.037, .008, .068), INK)
        sc.block((x + .018, -.109, .926), (.025, .003, .047), GLASS)
        sc.block((x + .018, -.113, .934), (.019, .002, .031), SIGNAL)
        for j, w in enumerate((.014, .009, .005)):
            sc.block((x + .013, -.113, .895 - .006*j), (w, .002, .0015), SIGNAL)
        sc.bar((x + .058, -.084, .946), (x + .071, -.084, .946), .012, TRIM, n=10)
    else:
        sc.block((x, -.075, .914), (.039, .014, .059), WEB)
        sc.block((x, -.088, .921), (.033, .006, .045), SHELL)
        sc.line([(x - .025, -.095, .934), (x, -.096, .945),
                 (x + .024, -.095, .935)], .003, IRON)
        sc.block((x, -.096, .889), (.017, .005, .011), HIDE)
        sc.bar((x - .055, -.05, .856), (x - .066, -.051, .967), .012, IRON, n=12)


def _finger(sc, path, radius):
    # The dark liner is continuous beneath three individually bevelled pads.
    sc.line(path, radius*.87, INK, radius*.69, n=9)
    for j, (a, b) in enumerate(zip(path, path[1:])):
        r = radius*(1 - .075*j)
        sc.bar(_between(a, b, .055), _between(a, b, .925), r, HIDE if j != 1 else WEB,
               r*.96, n=10)
    sc.orb(path[-1], (radius*.79,)*3, INK, 12, 7)


def _glove(sc, k, side):
    x = side*.232
    sc.group("Palm" + str(k), (x, 0, .798))
    sc.orb((x, 0, .798), (.045, .043, .045), INK, 18, 10)
    sc.form([(.705, .04, .02), (.721, .053, .027), (.744, .052, .033, -.003),
             (.77, .046, .034, -.004), (.795, .04, .033), (.814, .035, .03)], HIDE, 24, x=x)
    sc.orb((x - side*.028, -.021, .756), (.024, .019, .036), WEB, 16, 10, side*.29)
    sc.orb((x + side*.023, -.024, .748), (.021, .012, .023), HIDE)
    _finger(sc, [(x - side*.027, -.012, .766), (x - side*.053, -.024, .747),
                 (x - side*.065, -.045, .723), (x - side*.061, -.061, .709)], .018)
    for j in range(4):
        dx = side*(j - 1.5)*.026
        sc.line([(x + .62*dx, .026, .779), (x + .86*dx, .029, .751),
                 (x + dx, .021, .727)], .0035, WEB, .005)
        sc.orb((x + dx, .017, .724), (.012, .014, .016), INK)
    sc.group("Digits" + str(k), (x, 0, .722))
    for j, (length, curl) in enumerate(((.087, .025), (.096, .036), (.09, .042), (.073, .039))):
        dx = side*(j - 1.5)*.026
        path = [(x + dx, 0, .731), (x + dx*1.1, -.005, .724 - .43*length),
                (x + dx*1.14, -.49*curl, .724 - .78*length),
                (x + dx*1.1, -curl, .724 - .93*length)]
        _finger(sc, path, .0137 if j < 3 else .0124)


def build(sculpt):
    _jacket(sculpt)
    _belt(sculpt)
    _dispatch(sculpt)
    for side in (-1, 1):
        _harness(sculpt, side)
    _relay_pack(sculpt)
    _helmet(sculpt)
    voyager_theron_face.build(sculpt, HELMET_Z)
    _visor(sculpt)
    for k, side in enumerate((-1, 1)):
        _coat_tail(sculpt, k, side)
        _leg(sculpt, k, side)
        _boot(sculpt, k, side)
        _arm(sculpt, k, side)
        _glove(sculpt, k, side)
