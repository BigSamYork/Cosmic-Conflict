"""Blender 4: full-body station travellers. Each rigid group has an anatomical pivot."""
from pathlib import Path
from importlib import import_module
from math import sin, cos, pi, tau, exp
import sys
import json
from collections import defaultdict

sys.path.insert(0, str(Path.cwd() / "packages"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path.cwd()))
import bpy
import numpy as np
from mathutils import Vector


# Outer fabric, plate, edge binding, skin, signal. Index is the reference sheet number.
PALETTES = """
756451 9d886c 906844 514a43 3897a3
273038 59606a 9a4933 3d4850 67ddec
53393a 81745e b18a52 564535 9fcbd5
584f45 b4ae96 a46e39 525754 9ce9e8
7d5334 ca8537 e3b975 9c6244 27c5ff
a07342 a6997c d9ac6e b37753 9edcdd
373047 514c65 95795a 685675 28a6b8
635245 998975 b09b7d 82513b 76e6ff
343140 807662 d7aa6e 955942 5fd6fc
50545b dcd9ca b6c5c9 cc8963 52cce8
236f94 6adad0 c0a3ec 56b3d0 65fafa
353f6e 879bd9 d4c3ff 7585bf 9de5ff
236786 86ddcb e19de3 5da5ce 92fff1
413331 706637 b49b58 8a764a 4de9ea
3c326a 9a82cf e3bc89 7666a2 c2caff
653e5a d1a397 dff9e7 c18097 79e8f6
397392 6fbab0 eebebe 98bed4 f9dc93
261f43 565484 a474a8 345568 57f5d9
292652 7e4a92 cd8cce 634b97 81e6ff
374367 79cde6 f4decc 6990b5 89ecff
343442 d2d2cd d0a04a b4a99a 85e4eb
463b34 888077 c57a46 875742 80efff
57616c f0e6d1 d1b687 e7e2d1 67d6f5
49362d 795441 c2a06c c1815b 58cbff
222b37 394858 637987 625453 6bd6f5
343d4d 5a6c7c b4865d c08b70 54e3ff
2f3538 666c69 9b8765 575759 69d7ef
192635 375161 c7a369 b87959 52c4ff
534738 9c8c6d d0af79 755141 66e7ff
232734 535a6a 996341 4d5168 8de8ed
29223e 493858 d7b67d d1a185 f8d299
27263a 403449 a88357 b37a57 7dd8eb
28234c 534781 d3a468 1d1939 979aff
2e293d 514268 857797 756576 b494ce
2d253d 665576 ccaa68 79504b a594ff
23213d 574477 d9b46c 422b43 87b3fc
181423 302448 967dce 242333 9977ff
282142 544173 d2aa6d a97755 98bffc
261f39 514577 c9a279 9587b3 b099ff
393033 575568 bc9259 745744 ffce8d
4d3554 826344 f1c278 ac8051 72eff8
384468 a7c7e0 e2efef 7895b9 6bedff
596446 879075 d7bf77 559e8f 6ce9e4
412b40 74536b b8ad76 658374 77ccd7
55422d a89669 e2c47e b99a68 3bcbef
91704f cca77e bb914c c4939c 77bfee
494234 647341 b59b5b 68824b f1bc5e
51463f 997a61 c9b27d 9a747d d3695c
466d85 85b7c2 b8e4e4 5ec0c8 bc99ff
403128 856e4b b79b66 938052 5ae0ff
""".strip().splitlines()
IRON, INK, HIDE, PEARL = "59616a", "151e29", "68442d", "eedeb5"
N = 16
DESIGNS = {8:"voyager_tavi",9:"voyager_theron",10:"voyager_leo",25:"voyager_apex"}


def _resolve_design(index):
    """Resolve per-character module: prefers voyager_cXX.py (team plugins), then DESIGNS."""
    custom_name = f"voyager_c{index:02d}"
    for mod_name in (custom_name, DESIGNS.get(index)):
        if not mod_name:
            continue
        try:
            return import_module(mod_name)
        except ModuleNotFoundError as exc:
            if exc.name == mod_name:
                continue
            raise
    return None


def rgb(hexcode):
    return np.array([int(hexcode[i:i+2], 16)/255 for i in (0, 2, 4)])


def atlas(palette, index):
    rng = np.random.default_rng(index*457)
    y, x = np.mgrid[0:96, 0:96]
    fabric = np.sin(x*2.08)*np.cos(y*2.08)
    ripples = np.sin(y*.42+1.7*np.sin(.08*x))
    scratches = np.zeros_like(x, dtype=float)
    for _ in range(33):
        u, v = rng.uniform(0, 96, 2)
        scratches += np.exp(-((x-u)**2/46 + (y-v+(x-u)*rng.uniform(-1, 1))**2*1.6))
    colors, orm = [], []
    for tile, code in enumerate(palette):
        metallic = tile in (2, 5, 9) or (tile == 1 and index not in (1,3,5,6,7,26))
        cloth = tile in (0, 6, 7, 10)
        grain = rng.normal(0, .05, x.shape)
        clouds = sum(np.sin(x*rng.uniform(.03,.18) + y*rng.uniform(.03,.19) + rng.uniform(-pi,pi)) for _ in range(5))
        tone = .97 + grain + .034*clouds
        if metallic:
            tone += .034*np.cos(y*2.2) + .24*scratches
        elif cloth:
            tone += .092*fabric + .029*ripples
        elif tile == 3:
            tone += .026*np.sin(x*.63 + np.cos(y*.31)*2.) + .013*ripples
        rough = (.34 if metallic else .70 if cloth else .44) + grain*.5 + clouds*.023
        if index in (1,3,5,6,7,26) and tile in (0,1,6,7,10):
            rough = .83 + grain + .021*clouds
        if index==7 and tile in (0,1,6,7,10):
            tone *= np.clip(.89+.032*clouds+.10*fabric+.052*ripples+.14*scratches,.6,1.32)
        if index==1 and tile!=4:
            tone *= np.clip(.64+.34*np.sin(y*.022)+grain+.086*clouds,.32,1.18)
        if index in (2,4,8,9) and tile in (0,1,3,6):
            metallic = False
            stain = np.maximum(0.,clouds-1.2)*.093
            tone = tone - stain + .046*fabric + .07*ripples
            rough = .71 + .047*clouds
        if tile == 9:
            rough *= .38
        base = np.clip(rgb(code)*tone[..., None], 0., 1.)
        if index == 18 and tile in (0, 1, 2, 3):
            ridge = np.sin(.33*x + .064*y + .7*ripples)
            ribs = np.cos(.57*y + .016*(x-48)**2)
            gloss = np.clip(.5 + .29*ridge + .07*ribs + .11*clouds, 0., 1.)
            base = np.clip(base*(.91+.1*ribs[..., None]) + gloss[..., None]*[.014,.135,.104], 0., 1.)
            rough = .59 - .20*gloss + .12*grain
            metallic = tile != 0
        # Blender's byte-backed generated image already stores display RGB.
        colors.append(np.dstack((base, np.ones(x.shape))))
        orm.append(np.dstack((np.ones(x.shape), rough, np.full(x.shape,.66 if metallic else .045), np.ones(x.shape))))
    def image(label, tiles, linear):
        a = np.vstack([np.hstack(tiles[j:j+4]) for j in (0,4,8)])
        im = bpy.data.images.new(label, width=a.shape[1], height=a.shape[0], alpha=False)
        if linear:
            im.colorspace_settings.name = "Non-Color"
        im.pixels.foreach_set(a.astype("f4").ravel())
        im.update()
        im.pack()
        return im
    portraits={5:"zephyr",6:"mara",26:"mira"}
    if index in portraits:
        dye = bpy.data.images.load(str(Path(f"{portraits[index]}_dye.png").resolve()))
        dye.name = "Dye and wear"
        dye.pack()
    else:
        dye = image("Dye and wear", colors, False)
    return dye, image("Weave and alloy", orm, True)


def make_materials(colors, i):
    base, rough = atlas(colors, i)
    mats = []
    for k in range(3 if i==7 else 2):
        mat = bpy.data.materials.new(("Station enamel", "Pilot light", "Recessed optics")[k])
        mat.use_nodes = True
        nt = mat.node_tree
        bs = nt.nodes.get("Principled BSDF")
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = base
        tex.location = (-730, 280)
        nt.links.new(tex.outputs[0], bs.inputs["Base Color"])
        if k:
            bs.inputs["Emission Color"].default_value = (*rgb(colors[11 if k==2 else 4])**2.2, 1)
            bs.inputs["Emission Strength"].default_value = 1.05 if i==7 else 2.7
            bs.inputs["Roughness"].default_value = .2
        else:
            data = nt.nodes.new("ShaderNodeTexImage")
            data.image = rough
            data.location = (-750, -50)
            split = nt.nodes.new("ShaderNodeSeparateColor")
            split.location = (-430,-45)
            nt.links.new(data.outputs[0], split.inputs[0])
            nt.links.new(split.outputs[1], bs.inputs["Roughness"])
            nt.links.new(split.outputs[2], bs.inputs["Metallic"])
        mats.append(mat)
    return mats


class Sculpt:
    def __init__(self, index):
        self.i = index
        self.groups = defaultdict(list)
        self.pivots = {}
        self.group("Chest",(0,0,.913))
        self.organic = 11 <= index <= 20 or index in (41,42,43,44,45,46,47,48,49,50)
        self.heavy = index in (2,4,9,12,16,20,22,25,27,29,30,35,42,47,50)
        self.slim = index in (5,6,7,11,13,15,17,19,23,26,31,33,36,37,39,46,49)
        self.robot = index in (2,4,8,9,21,22,23,25,27,28,29,30,35)
        self.robed = index in (1,3,5,6,7,9,20,21,23,26,41,44,46,48,50) or 31 <= index <= 40
        self.width = 1.18 if self.heavy else .88 if self.slim else 1.

    def group(self, name, pivot):
        self.part = name
        self.pivots[name] = Vector(pivot)

    def rings(self, rings, tile, smooth=True, close=True):
        n = len(rings[0])
        verts = [tuple(Vector(p)-self.pivots[self.part]) for row in rings for p in row]
        faces, uv = [], []
        m = len(rings)-1
        for r in range(m):
            for j in range(n if close else n-1):
                a, b = r*n+j, r*n+(j+1)%n
                faces.append((a,b,b+n,a+n))
                uv.extend([(j/n,r/m),((j+1)/n,r/m),((j+1)/n,(r+1)/m),(j/n,(r+1)/m)])
        if close:
            for row in (list(reversed(range(n))), list(range(n*m,n*(m+1)))):
                faces.append(row)
                uv.extend([(.5+.44*cos(tau*j/n), .5+.44*sin(tau*j/n)) for j in row])
        self.groups[self.part].append((verts,faces,uv,tile,smooth))

    def form(self, profile, tile, n=N, smooth=True, x=0, y=0, flare=0):
        rings=[]
        for z,w,d,*rest in profile:
            row=[]
            for j in range(n):
                t=tau*j/n
                row.append((x+w*cos(t), y+d*sin(t)+(rest[0] if rest else 0), z+flare*abs(cos(t))))
            rings.append(row)
        self.rings(rings,tile,smooth)

    def orb(self, center, size, tile, n=12, steps=8, tilt=0., faceted=False):
        x,y,z=center
        w,d,h=size
        rings=[]
        for j in range(steps+1):
            lat=pi*((j+.025)/(steps+.05)-.5)
            row=[]
            for k in range(n):
                a=tau*k/n
                u,v=w*cos(a)*cos(lat),h*sin(lat)
                row.append((x+u*cos(tilt)+v*sin(tilt), y+d*sin(a)*cos(lat), z+v*cos(tilt)-u*sin(tilt)))
            rings.append(row)
        self.rings(rings,tile,not faceted)

    def bar(self, a, b, radius, tile, end=None, n=10, hard=False):
        a,b=Vector(a),Vector(b)
        axis=(b-a).normalized()
        u=axis.orthogonal().normalized()
        v=axis.cross(u)
        end=radius if end is None else end
        profile=[(0,radius*.86),(.07,radius),(.93,end),(1,end*.85)]
        if end < .002:
            profile=[(0,radius*.84),(.13,radius),(1,.0007)]
        self.rings([[a.lerp(b,t)+(u*cos(tau*k/n)+v*sin(tau*k/n))*r for k in range(n)] for t,r in profile],tile,not hard)

    def line(self, pts, radius, tile, end=None, n=7):
        points=[Vector(p) for p in pts]
        rows=[]
        u=(points[1]-points[0]).orthogonal().normalized()
        for j,p in enumerate(points):
            axis=(points[min(j+1,len(points)-1)]-points[max(0,j-1)]).normalized()
            u=(u-axis*u.dot(axis)).normalized()
            v=axis.cross(u)
            r=radius if end is None else radius+(end-radius)*j/(len(points)-1)
            rows.append([p+r*(u*cos(tau*k/n)+v*sin(tau*k/n)) for k in range(n)])
        self.rings(rows,tile)

    def hoop(self, p, radius, thickness, tile, vertical=True, n=20):
        x,y,z=p
        self.line([(x+radius*cos(tau*j/n),y+(0 if vertical else radius*sin(tau*j/n)),
                    z+(radius*sin(tau*j/n) if vertical else 0)) for j in range(n+1)],thickness,tile,n=6)

    def block(self, p, size, tile, cut=.22):
        x,y,z=p
        w,d,h=size
        outline=[(-1+cut,-1),(1-cut,-1),(1,-1+cut),(1,1-cut),(1-cut,1),(-1+cut,1),(-1,1-cut),(-1,-1+cut)]
        self.rings([[(x+w*u*r,y+d*v*r,z+h*t) for u,v in outline] for t,r in [(-1,.79),(-.8,1),(.8,1),(1,.79)]],tile,False)

    def crest(self, start, end, width, tile, back=0., hard=True):
        a,b=Vector(start),Vector(end)
        axis=(b-a).normalized()
        u=axis.cross(Vector((0,1,0))).normalized()
        v=axis.cross(u)
        self.rings([[a.lerp(b,t)+u*(width*r*cos(tau*k/6))+v*(width*r*.45*sin(tau*k/6))+Vector((0,back*sin(pi*t),0))
                     for k in range(6)] for t,r in [(0,.60),(.29,1.),(.77,.48),(1,.02)]],tile,not hard)

    def gem(self,x,y,z,r,tile=4):
        self.bar((x,y+.009,z),(x,y-.007,z),r*1.24,5,n=12,hard=True)
        self.hoop((x,y-.009,z),r,.004,2,n=14)
        self.orb((x,y-.009,z),(r*.78,r*.32,r*.78),tile,10,5)

    def robe(self):
        i=self.i
        if i in (1,3,6,7,26):
            # A split coat rather than a continuous skirt.
            for side in (-1,1):
                if i in (1,3,7):
                    self.group("Flap"+str(int(side>0)),(side*.095,0,.913))
                panels=[]
                for v in np.linspace(0,1,28):
                    row=[]
                    for u in np.linspace(0,1,31):
                        a=-1.13+u*2.74
                        drape=.021*sin(3*a+.8*v)+.009*cos(11*a+v*3)
                        w=.165+(.108+drape)*(1.-v)
                        h=.39+.626*v+(.275*(1.-u)**2+.026*sin(7*a))*(1-v)
                        if i==1:
                            h+=(.018*sin(37*a)+.028*cos(21*a)+.045*sin(2*a))*(1-v)**5
                            h+=.086*max(0,sin(a))*(1-v)
                        if i==3:
                            h+=(.17*abs(cos(a))**3-.096*(1-u))*(1-v)
                            w+=.046*v
                            a-=.20*(1.-u)*v
                            drape+=.056*v+.022*(1.-v)
                        if i==7:
                            a=-1.27+u*2.87
                            w+=.05*v
                            h=.49+.498*v+(.098*cos(4*a)-.073*sin(a))*(1-v)
                            drape+=.044+.023*v
                        row.append((side*w*cos(a),(.135+.076*(1-v)+drape)*sin(a)+.065*(1-v),h))
                    panels.append(row if side>0 else row[::-1])
                self.rings(panels,0 if i==1 else 1,True,False)
                self.line(panels[0],.004,7)
                self.line([r[0 if side>0 else -1] for r in panels],.004,7)
                if i in (1,3):
                    apron=[]
                    for v in np.linspace(0,1,19):
                        row=[]
                        for u in np.linspace(0,1,18):
                            hem=.548+.054*u+.019*cos(13*u+side)+.012*sin(28*u)
                            if i==3:
                                hem=.478+.086*u+.014*cos(16*u)
                            row.append((side*(.006+(.099+.058*v if i==3 else .145)*u),
                                        -.152-.032*(1-v)+.031*u*u+.007*cos(12*u+v)-(.031*v if i==3 else 0.),
                                        hem+(.965-hem)*v))
                        apron.append(row if side>0 else row[::-1])
                    self.rings(apron,1,True,False)
                    self.line(apron[0],.002,7)
                    if i==3:
                        self.line([r[-1 if side>0 else 0] for r in apron],.003,2)
                        for j in range(2,15,4):
                            self.line([apron[j][8],apron[j+2][14],apron[j+4][8],apron[j+2][2],apron[j][8]],.0025,2,n=5)
            self.group("Chest",(0,0,.913))
            return
        count=10 if i in (3,9,21,31,32,33,34,35,36,37,38,39,40,41,46) else 8
        for j in range(count):
            t=tau*j/count+pi/2
            front=-sin(t)
            low=(.19 if count==10 else .46)+.13*(.5+.5*cos(3*t+i))
            if 31 <= i <= 40:
                low = (.39 if i in (34,38,40) else .041) + (.12 if i in (34,38,40) else .023)*cos(3*t+i)
            if i in (1,5,7,23,26,44,48,50):
                low+=.35*max(0,front)
            rows=[]
            for z,w,d in [(low,.407 if i in (31,33,39) else .305,.25),(.58+.33*low,.235,.203),(.97,.195,.162),(1.06,.159,.137)]:
                row=[]
                for k in range(7):
                    a=t+(k/6-.5)*tau/count*.97
                    fold=.009*cos(2*pi*k/6+i)+.005*cos(4*pi*k/6)
                    row.append(((w+fold)*cos(a), (d+fold)*sin(a)+.045*(1-z),z+.02*cos(k*.83+t)))
                rows.append(row)
            self.rings(rows,0 if j%3 else 10,True,False)
            self.line([p[0] for p in rows],.005,2,n=5)
            self.line(rows[0],.006,2,n=5)
        if i in (1,3,5,7,9,31,33,34,37,40,41,46,50):
            for k in range(3):
                self.form([(1.334+.036*k,.253-.018*k,.174,0),(1.39+.037*k,.247-.018*k,.178,0),
                           (1.461+.025*k,.114,.11,0)],10 if k==2 else 0,24,True,flare=.045)
                self.line([(.233*cos(a), .176*sin(a),1.343+.036*k+.042*abs(cos(a))) for a in [j*tau/24 for j in range(25)]],.005,2)
            self.gem(-.148,-.137,1.386,.03)

    def torso(self):
        i,w=self.i,self.width
        if i==2:
            self.salvage_rig()
            return
        if i==4:
            self.pressure_suit()
            return
        if i==18:
            self.xylar_thorax()
            return
        base=3 if self.organic else 6
        if i not in (5,26):
            self.form([(.82,.118*w,.102),(.90,.168*w,.126),(.991,.161*w,.128),(1.09,.134*w,.10),
                       (1.21,.161*w,.126),(1.31,.202*w,.151),(1.383,.209*w,.118),(1.43,.115,.097)],base,24)
        self.bar((0,0,1.37),(0,-.01,1.59),.08,3 if self.organic else 6,.064,16)
        if self.robed and i!=5:
            self.robe()
        if i in (1,3,5,6,7):
            if i==5:
                self.form([(.773,.067,.067),(.813,.118,.086),(.878,.166,.114),
                           (.922,.175,.122),(.984,.159,.127)],1,36)
            else:
                self.form([(.751,.162,.125),(.83,.17,.14),(.98,.164,.127)],6,24)
            self.outrider_coat()
        if i==3:
            self.navigator_mantle()
        if i==7:
            self.listening_rig()
        if i==1:
            self.block((0,.146,1.237),(.171,.096,.223),7,.35)
            self.bar((-.236,.168,1.423),(.236,.168,1.423),.078,1,n=32)
            for x in (-.198,-.128,.128,.198):
                self.bar((x,.168,1.423),(x+.017,.168,1.423),.084,7,n=24)
            self.line([(.175,.156,1.369),(.214,.129,1.506),(.232,.141,1.707)],.005,5,n=8)
            self.orb((.232,.141,1.707),(.009,)*3,2)
            self.block((.163,-.138,.803),(.063,.036,.109),3,.29)
            self.block((.163,-.172,.853),(.064,.011,.043),0)
            self.block((.163,-.184,.839),(.017,.004,.012),5)
            for side in (-1,1):
                self.line([(side*.139,-.136,1.27),(side*.174,-.119,1.396),
                           (side*.182,.045,1.449),(side*.133,.165,1.391)],.022,7,n=12)
            self.gem(-.123,-.143,1.325,.028,5)
        if i==26:
            self.form([(.814,.125,.113),(.943,.163,.141),(1.029,.146,.128),(1.128,.14,.114),(1.251,.164,.158),
                       (1.335,.191,.144),(1.392,.195,.107),(1.441,.107,.079)],1,36)
            self.form([(1.341,.16,.144),(1.399,.175,.122),(1.456,.103,.089),(1.478,.098,.091)],0,36,flare=.008)
            for s in (-1,1):
                self.line([(s*.017,-.146,1.341),(s*.091,-.107,1.395),(s*.096,-.037,1.456),(s*.092,-.032,1.48)],.004,2)
                self.line([(s*.048,-.129,.987),(s*.071,-.103,1.118),(s*.099,-.119,1.28),(s*.116,-.081,1.364)],.003,0)
            for h in np.linspace(1.036,1.304,6):
                self.gem(0,-.137-.022*sin((h-1.036)*5),h,.007,2)
        if self.organic or self.robot or self.heavy:
            for k in range(4):
                z=1.035+.057*k
                self.form([(z,.136*w,.13),(z+.04,.151*w,.139),(z+.062,.155*w,.126)],1 if k%2==0 else 10,12,False,flare=.023)
        if i in (8,24,26,29,32,34,36,38,40,45,48,50):
            for side in ([-1,1] if i in (8,50) else [1]):
                straps=[(-side*.15,-.099,1.01),(-side*.072,-.151,1.127),(side*.055,-.157,1.278),(side*.163,-.12,1.396)]
                self.line(straps,.027,7,n=6)
                self.line([(x,y-.024,z) for x,y,z in straps],.004,2,n=5)
                self.block((side*.093,-.161,1.316),(.027,.012,.032),5)
        for s in [-1,1]:
            if self.robot or self.organic or i in (10,35,41,50):
                self.orb((s*.098*w,-.105,1.315),(.111*w,.067,.099),1,10,6,s*.28,self.heavy)
                self.line([(s*.012,-.166,1.282),(s*.103*w,-.172,1.252),(s*.186*w,-.12,1.308)],.009,2)
            if self.organic:
                for k in range(3):
                    self.crest((s*.034,-.14,1.05+k*.074),(s*.20*w,-.082,1.19+k*.072),.041,1 if k!=1 else 2,-.023)
                self.line([(s*.035,-.165,1.343),(s*.118,-.171,1.352),(s*.185,-.107,1.39)],.005,4)
            if not self.organic and i not in (15,23,37):
                self.block((s*.132,-.125,.97),(.052,.036,.065),7)
                self.block((s*.132,-.162,1.),(.054,.009,.027),10)
                self.block((s*.132,-.173,.98),(.012,.005,.015),2)
            if i in (2,4,8,9,10,22,24,25,27,28,29,30,43,45,47,48,49):
                self.bar((s*.096,.122,1.012),(s*.096,.126,1.474),.074,5,.076,12)
                for z in (1.105,1.354,1.446):
                    self.hoop((s*.096,.124,z),.076,.009,2,False,12)
                self.line([(s*.097,.145,1.44),(s*.161,.13,1.527),(s*.21,-.041,1.454),(s*.163,-.128,1.307)],.021,6)
        if not self.organic or self.robed or i in (43,45,47,48,50):
            self.form([(.938,.195*w,.158),(1.01,.188*w,.154)],7,20)
            self.block((0,-.16,.975),(.058,.018,.037),2)
            self.block((0,-.18,.975),(.039,.009,.022),5)
            for s in [-1,1]:
                for k in range(3):
                    self.block((s*(.081+.046*k),-.167+.024*k,.978),(.014,.012,.041),2 if k==0 else 5)
        if i in (2,4,8,9,10,22,24,25,27,28,29,30,43,45,47,48,49):
            self.block((0,.158,1.248),(.16,.081,.20),0)
            for z in (1.17,1.22,1.27,1.32):
                self.block((0,.241,z),(.124,.008,.013),5)
            if i in (4,9,22,29,43,48):
                self.block((0,-.17,1.286),(.122,.03,.087),1)
                for k in range(4):
                    self.block((-.033,-.204,1.251+.019*k),(.064,.004,.004),6)
                self.gem(.061,-.207,1.308,.02)
        if i==5:
            self.cartographer_rifle()
            self.block((.115,-.179,.977),(.054,.024,.029),5)
            self.block((.115,-.205,.977),(.043,.004,.006),4)
            self.group("Chart",(.115,-.232,.968))
            self.rings([[(-.005,-.232,h),(.235,-.232,h)] for h in (.875,1.061)],9,False,False)
            self.group("Chest",(0,0,.913))
        if i not in (1,3,5,6,7,8,24,26,34,40,45):
            self.gem(0,-.18,1.326,.039 if i in (3,12,14,17,19,20,22,31,39,42) else .021)

    def listening_rig(self):
        self.block((.062,.155,1.221),(.12,.072,.182),7,.35)
        for h in (1.104,1.32):
            self.block((.062,.224,h),(.119,.012,.021),6)
            self.block((.01,.236,h),(.018,.004,.015),2)
        self.line([(.142,.179,1.077),(.174,.21,1.32),(.236,.195,1.529)],.031,6,n=16)
        self.line([(.154,.179,1.08),(.21,.142,1.252),(.195,.007,1.42),
                   (.145,-.123,1.378),(.118,-.144,1.298)],.021,7,n=10)
        for z in (1.26,1.35):
            self.block((.168,.199,z),(.052,.048,.021),7)
            self.block((.175,.248,z),(.017,.006,.016),5)
        self.block((-.138,-.143,1.341),(.045,.026,.049),7,.36)
        self.block((-.138,-.171,1.341),(.034,.01,.038),5)
        self.block((-.138,-.182,1.341),(.026,.003,.027),9)
        for j,h in enumerate((.006,.013,.02,.011,.005)):
            self.block((-.158+.01*j,-.186,1.341),(.0026,.002,h),4)
        self.group("Receiver",(.236,.195,1.529))
        self.orb((.236,.195,1.529),(.034,)*3,5,22,12)
        self.bar((.236,.195,1.53),(.31,.195,1.734),.022,5,.019,20)
        self.bar((.25,.195,1.569),(.278,.195,1.646),.026,7,n=20)
        for j in range(6):
            x=.252+.004*j
            self.bar((x,.195,1.573+.011*j),(x+.001,.195,1.576+.011*j),.028,6,n=16)
        self.bar((.215,.195,1.769),(.408,.195,1.699),.024,5,n=18)
        for s in (-1,1):
            x,h=.31+.09*s,1.734-.033*s
            self.bar((x,.235,h),(x,.156,h),.038,6,n=24)
            self.hoop((x,.154,h),.034,.005,2,n=26)
            self.orb((x,.153,h),(.028,.006,.028),9,18,10)
            for j in range(-2,3):
                self.block((x,.147,h+j*.009),(.019-.002*j*j,.002,.002),5)
        self.block((.31,.168,1.734),(.021,.009,.014),6)
        self.block((.31,.158,1.734),(.011,.002,.003),4)
        self.group("Chest",(0,0,.913))

    def cartographer_rifle(self):
        # Two saddles on the rear harness carry the rifle, not the moving hood.
        for s in (-1,1):
            strap=[(s*.144,.088,.988),(s*.068,.145,1.124),(-s*.034,.158,1.232),
                   (-s*.146,.123,1.349),(-s*.171,.041,1.405)]
            self.line(strap,.027,7,n=12)
            self.line([(x,y+.025,h) for x,y,h in strap],.002,8)
        origin=Vector((.016,.248,1.219))
        axis=Vector((sin(.49),0,cos(.49)))
        for t in (-.166,.161):
            x,_,h=origin+axis*t
            self.block((x,.147,h),(.057,.04,.048),7,.38)
            self.block((x,.193,h),(.033,.036,.031),5)
            self.bar((x,.194,h), (x,.22,h),.036,2,n=18)

        self.group("Rifle",(0,0,0))
        # Model in the rifle's local frame before canting it across the back.
        self.block((.019,0,-.351),(.069,.032,.016),6)
        self.block((.019,0,-.33),(.065,.03,.009),2)
        self.line([(-.028,0,-.333),(-.028,0,-.218),(-.013,0,-.118)],.025,5,n=12)
        self.line([(.063,0,-.333),(.056,0,-.293),(.006,0,-.175)],.021,7,.014,n=10)
        self.block((-.024,0,-.263),(.035,.033,.051),7,.38)
        self.bar((.029,0,-.091),(.095,0,-.163),.022,6,.027,n=12)
        self.line([(.044,0,-.016),(.084,0,-.041),(.083,0,-.129)],.007,5,n=8)
        self.block((0,0,.015),(.059,.037,.142),6,.31)
        self.block((-.026,0,.009),(.036,.042,.114),5)
        self.block((.03,0,.064),(.033,.044,.065),7)
        self.block((.071,0,.064),(.023,.026,.043),5)
        for s in (-1,1):
            self.block((-.023,s*.043,.008),(.023,.005,.085),9)
            for j in range(6):
                self.block((-.023,s*.049,-.051+j*.024),(.014,.002,.004),4 if j<4 else 5)
            for h in (-.091,.108):
                self.bar((-.024,s*.04,h),(-.024,s*.046,h),.006,2,n=10)
        for h in (-.04,.054):
            self.block((-.078,0,h),(.023,.017,.012),5)
        self.bar((-.101,0,-.086),(-.101,0,.112),.02,6,n=20)
        for h in (-.089,.092):
            self.bar((-.101,0,h),(-.101,0,h+.032),.029,5,n=20)
            self.hoop((-.101,0,h+.015),.029,.003,2,False,24)
        self.bar((0,0,.124),(0,0,.568),.032,9,n=24)
        self.form([(.133,.055,.043),(.175,.05,.041),(.34,.044,.038),(.389,.035,.033)],5,24)
        for k in range(6):
            h=.19+.029*k
            self.form([(h,.054-.001*k,.044),(h+.017,.054-.001*k,.044)],6,24)
        for h,r,tile in ((.157,.058,2),(.376,.043,2),(.411,.037,5),(.493,.035,5),
                         (.531,.04,2),(.567,.041,6),(.601,.026,5),(.639,.039,5)):
            self.bar((0,0,h),(0,0,h+.025),r,tile,n=24)
        self.bar((0,0,.553),(0,0,.673),.025,9,n=24)
        self.hoop((0,0,.632),.026,.004,4,False,26)
        for s in (-1,1):
            self.block((s*.033,0,.603),(.008,.018,.051),5)
            self.line([(s*.039,0,.386),(s*.037,0,.528)],.004,2)
        for h in (-.166,.161):
            self.block((0,0,h),(.063,.049,.019),7)
            self.block((0,.049,h),(.024,.005,.016),2)
            self.block((0,.055,h),(.017,.002,.01),6)
        for points, *_ in self.groups["Rifle"]:
            points[:]=[(axis.z*x+axis.x*z,y,axis.z*z-axis.x*x) for x,y,z in points]
        self.pivots["Rifle"]=origin
        self.group("Chest",(0,0,.913))

    def limbs(self):
        i,w=self.i,self.width
        if i==2:
            self.pressure_limbs()
            self.salvage_tools()
            return
        if i==4:
            self.pressure_limbs()
            return
        if i==18:
            self.xylar_limbs()
            return
        beast=self.organic and i not in (12,20,42,49)
        for k,s in enumerate([-1,1]):
            x=s*.095
            self.group("Thigh"+str(k),(x,0,.913))
            if i in (1,3,5,6,7,26):
                self.outrider_boot(k,x,s)
                self.outrider_sleeve(k,.232*s,s)
                if i==7:
                    self.group("Shin"+str(k),(x,0,.485))
                    self.form([(.402,.038,.019),(.443,.065,.029),(.498,.062,.032),(.521,.025,.019)],
                              5,20,x=x,y=-.096)
                    self.group("Upper"+str(k),(.232*s,0,1.358))
                    self.form([(1.174,.079,.091),(1.203,.084,.095)],7,28,x=.232*s)
                    for layer in range(3):
                        guard=[]
                        for t in np.linspace(0,1,12):
                            row=[]
                            for a in np.linspace(0,tau,40,endpoint=False):
                                outward=max(0.,s*cos(a))
                                r=.094+.009*layer-.011*t
                                if layer==2:
                                    r*=1.-.85*max(0.,(t-.4)/.6)**1.8
                                h=1.239+.047*layer+(.122 if layer==2 else .063)*t
                                h-=(.047-.01*layer)*outward*(1.-t)
                                row.append((.232*s+r*cos(a),1.1*r*sin(a),h))
                            guard.append(row)
                        self.rings(guard,1 if layer==1 else 0)
                        self.line(guard[0]+guard[0][:1],.003,5 if layer==1 else 2,n=8)
                    self.line([(.232*s,-.089,1.177),(.248*s,-.105,1.284),
                               (.251*s,-.121,1.342),(.247*s,-.103,1.406)],.012,7,n=9)
                    for h,y in ((1.265,-.104),(1.315,-.116),(1.365,-.128)):
                        self.gem(.249*s,y,h,.008,5)
                    self.bar((s*.31,0,1.353),(s*.348,0,1.353),.032,5,n=18)
                    self.bar((s*.348,0,1.353),(s*.353,0,1.353),.021,2,n=12)
                    self.group("Fore"+str(k),(.232*s,0,1.06))
                    self.wraps(.232*s,.85,1.015,.055,.079)
                    self.block((.232*s,-.079,.933),(.046,.026,.093),1,.39)
                    self.block((.232*s,-.103,.933),(.036,.008,.073),5)
                    for j in range(4):
                        self.block((.232*s,-.112,.902+j*.019),(.019,.002,.004),4 if j==2 and k else 6)
                if i==5:
                    self.group("Thigh"+str(k),(x,0,.913))
                    self.form([(.455,.064,.078),(.497,.077,.089),(.537,.09,.101),(.571,.084,.094),
                               (.598,.092,.104),(.612,.087,.1),(.68,.095,.114),(.775,.098,.115),
                               (.858,.096,.119),(.909,.092,.116),(.95,.082,.092),(.966,.055,.06)],1,36,x=x)
                    for h in (.638,.797):
                        self.form([(h,.103,.122),(h+.023,.104,.121)],7,24,x=x)
                    self.block((x+s*.093,0,.724),(.032,.073,.079),7,.32)
                    self.block((x+s*.124,0,.756),(.009,.074,.033),6)
                    self.group("Fore"+str(k),(.232*s,0,1.06))
                    self.wraps(.232*s,.836,1.013,.055,.078)
                    if k==1:
                        self.block((.232,-.079,.937),(.04,.018,.065),5)
                        self.block((.232,-.098,.937),(.032,.003,.051),9)
                        for j in range(4):
                            self.block((.232,-.102,.909+.017*j),(.023-.004*j,.002,.003),4)
                if i==3:
                    self.group("Fore"+str(k),(.232*s,0,1.06))
                    self.wraps(.232*s,.842,1.042,.056,.072)
                    if k==1:
                        for h,r in ((.87,.023),(.936,.034),(1.018,.041)):
                            self.gem(.232,-.083,h,r)
                    self.group("Upper"+str(k),(.232*s,0,1.358))
                    self.form([(1.291,.111,.115),(1.307,.113,.118),(1.413,.097,.11),
                               (1.456,.049,.059)],2 if k else 0,24,x=.232*s,flare=.017)
                    self.hoop((.232*s,0,1.308),.117,.004,5,False,24)
                if i==1:
                    self.group("Upper"+str(k),(.232*s,0,1.358))
                    self.form([(1.209,.082,.089),(1.269,.102,.114),(1.326,.111,.117),
                               (1.394,.105,.102),(1.449,.044,.056)],0,26,x=.232*s,flare=.017)
                    self.group("Fore"+str(k),(.232*s,0,1.06))
                    self.wraps(.232*s,.834,.999,.053,.076)
                if i==26:
                    self.group("Fore"+str(k),(.232*s,0,1.06))
                    self.block((.232*s,-.064,.925),(.04,.012,.061),5)
                    self.block((.232*s,-.079,.925),(.033,.005,.052),9)
                    for j in range(3):
                        self.block((.232*s,-.087,.911+.012*j),(.021-.005*j,.002,.002),4)
                    self.gem(.232*s,-.082,.953,.01,4)
                    self.group("Upper"+str(k),(.232*s,0,1.358))
                    self.gem(.232*s,-.105,1.371,.020,5)
                continue
            self.form([(.466,.072,.079),(.561,.084*w,.088),(.68,.091*w,.102),(.793,.102*w,.122),(.923,.094*w,.112)],3 if self.organic else 0,14,x=x)
            if self.heavy or self.robot or self.organic:
                self.orb((x,-.073,.697),(.079*w,.05,.173),1,10,7,s*.06,self.heavy)
                self.crest((x+s*.07,-.073,.76),(x+s*.11,-.081,.561),.031,2)
            if not beast:
                for z in (.558,.749):
                    self.bar((x,0,z),(x,0,z+.036),.097*w,7,n=12)
                self.block((x+s*.085,0,.699),(.035,.084,.083),0)
                self.block((x+s*.113,0,.739),(.018,.089,.028),7)
            self.group("Shin"+str(k),(x,0,.485))
            self.form([(.06,.056,.065),(.18,.067,.076),(.349,.083*w,.095,.021),(.448,.070,.074),(.507,.073,.079)],3 if beast else 6,14,x=x)
            self.orb((x,-.069,.47),(.079*w,.051,.083),1,10,6,0,True)
            self.crest((x,-.112,.421),(x,-.091,.138),.073*w,1 if self.organic or self.robot else 7,-.009)
            for z in ([.176,.352] if beast else [.146,.182,.32,.372]):
                self.hoop((x,0,z),(.071 if z<.25 else .086)*w,.01,2 if z>.35 else 10,False,14)
            if self.organic:
                self.crest((x+s*.046,0,.315),(x+s*.112,.097,.469),.037,2)
            self.group("Foot"+str(k),(x,0,.078))
            if beast or i==42:
                self.orb((x,-.047,.064),(.079,.108,.058),3)
                for j in (-1,0,1):
                    a=(x+j*.038,-.099,.052)
                    self.bar(a,(x+j*.07,-.201+.025*abs(j),.018),.032,2,.002,n=7)
            else:
                self.block((x,-.049,.065),(.082,.132,.056),7 if not self.robot else 0)
                self.block((x,-.051,.015),(.085,.138,.016),6)
                self.block((x,-.13,.064),(.083,.069,.036),1)
                for z in (.032,.051):
                    self.block((x,-.201,z),(.056,.003,.003),5)
            x=.232*s
            self.group("Upper"+str(k),(x,0,1.358))
            self.bar((x,0,1.35),(x,0,1.055),.087*w,3 if beast else 0,.06*w,14)
            self.orb((x,0,1.35),(.096*w,.103*w,.099*w),1 if self.robot or self.organic else 0,14,8)
            if self.heavy or self.robot or i in (3,5,6,7,14,18,23,26,41,43,44,45):
                self.form([(1.265,.10*w,.11*w),(1.32,.119*w,.13*w),(1.398,.108*w,.12*w),(1.456,.054,.077)],1,10,False,x=x,flare=.024)
                self.hoop((x,0,1.306),.12*w,.009,2,False,12)
                self.gem(x,-.127*w,1.36,.016,2 if not self.robot else 4)
            if self.organic and i not in (43,45,46,48,49):
                for j in range(3):
                    self.crest((x+s*.038,.022*j,1.34+j*.03),(x+s*(.174-j*.039),.025*j,1.425+j*.068),.051,1 if j!=1 else 2)
            self.bar((x,0,1.166),(x,0,1.203),.079*w,2 if self.robot else 10,n=12)
            self.group("Fore"+str(k),(x,0,1.06))
            self.orb((x,0,1.06),(.068*w,.073,.068),6 if not beast else 3)
            self.bar((x,0,1.052),(x,0,.79),.076*w,0 if not beast else 3,.048,12)
            self.bar((x,0,1.015),(x,0,.855),.084*w,1 if self.robot or self.organic else 7,.064,10,True)
            for z,r in ((.821,.06),(.865,.068),(.99,.079*w)):
                self.hoop((x,0,z),r,.009,2,False,12)
            if (i in (5,24,26,28,32,36,38,45) and s==1) or i==26:
                self.block((x,-.086,.937),(.073,.018,.063),5)
                self.block((x,-.107,.937),(.06,.006,.047),4)
                for j in range(4):
                    self.bar((x-.043,-.115,.904+.02*j),(x+.03,-.115,.904+.02*j),.003,9)
            if beast:
                self.crest((x+s*.039,0,.882),(x+s*.128,.03,1.149),.045,1)
            self.group("Palm"+str(k),(x,0,.798))
            self.hand(x,0,.798,s,3 if beast else 6)

    def hand(self,x,y,z,s,tile):
        self.orb((x,y,z-.042),(.049,.036,.062),tile,10,6)
        for j in range(4):
            dx=(j-1.5)*.022
            tip=z-.172+abs(j-1)*.009
            self.line([(x+dx,y,z-.07),(x+dx*1.13,y-.014,z-.112),(x+dx*.97,y-.033,tip)],.013,tile,.008,6)
            if self.organic:
                self.bar((x+dx,y-.025,tip+.01),(x+dx,y-.052,tip-.024),.009,2,.001,6)
        self.bar((x-.033*s,y,z-.022),(x-.067*s,y-.021,z-.087),.017,tile,.011,8)

    def navigator_mantle(self):
        rows=[]
        for v in np.linspace(0,1,36):
            row=[]
            for a in np.linspace(0,tau,80,endpoint=False):
                left=.5-.5*cos(a)
                w=.285-.139*v+.017*sin(3*a+v*8)
                depth=.189-.068*v+.014*sin(4*a+v*11)*sin(v*pi)
                h=1.39+.142*v-(.19*left**2+.028*sin(a*4))*(1-v)
                row.append((w*cos(a),depth*sin(a),h))
            rows.append(row)
        self.rings(rows,0,True,False)
        for j in (0,2,4):
            self.line(rows[j]+rows[j][:1],.0032,7 if j!=2 else 2,n=6)
        for x,y,h,r in ((.136,-.172,1.414,.04),(0,-.175,1.27,.059)):
            self.gem(x,y,h,r,5)
            for k in range(12):
                a=tau*k/12
                self.orb((x+r*.67*cos(a),y-.026,h+r*.67*sin(a)),(.0035,)*3,2,8,5)
            self.gem(x,y-.026,h,.014,4)
        self.group("Veil",(0,.14,1.267))
        rows=[]
        for v in np.linspace(0,1,28):
            row=[]
            for u in np.linspace(0,1,24):
                h=.286+.157*u+.019*cos(21*u)
                row.append((-.164+.382*u+.113*(1-v),.183+.16*(1-v)+.025*cos(19*u+2*v),
                            h+(1.418-h)*v))
            rows.append(row[::-1])
        self.rings(rows,0,True,False)
        self.line(rows[0],.004,7,n=6)
        self.group("Chest",(0,0,.913))

    def navigator_mask(self,z):
        self.orb((0,.012,z),(.136,.148,.167),0,36,24)
        for j in range(6):
            a=-.38+j*.155
            self.line([(.137*cos(t),.017+.151*sin(t),z+a*.243+.023*sin(t*2+j*.48))
                       for t in np.linspace(-.69,pi+.69,39)],.026,0 if j%2 else 3,n=12)
        self.line([(.141*cos(t),.014+.157*sin(t),z+.083+.011*cos(4*t))
                   for t in np.linspace(-.77,pi+.77,40)],.012,2,n=10)
        for s in (-1,1):
            self.line([(s*.075,-.131,z-.091),(s*.116,-.103,z-.041),
                       (s*.135,-.082,z+.057),(s*.099,-.062,z+.127)],.014,2,n=10)
            self.bar((s*.11,-.045,z+.012),(s*.155,-.045,z+.012),.043,3,n=28)
            self.bar((s*.154,-.045,z+.012),(s*.16,-.045,z+.012),.031,2,n=18)
            self.bar((s*.16,-.045,z+.012),(s*.166,-.045,z+.012),.012,5,n=12)
        self.form([(z-.162,.046,.058,-.064),(z-.141,.081,.075,-.06),
                   (z-.096,.089,.09,-.051),(z-.052,.116,.119,-.033),
                   (z-.014,.129,.129,-.023),(z+.06,.137,.134,-.022),
                   (z+.134,.106,.113,-.012),(z+.167,.05,.061,-.008)],2,36)
        for side in (-1,1):
            x=side*.055
            self.orb((x,-.147,z+.004),(.051,.016,.031),6,24,12,-side*.22)
            self.orb((x,-.16,z+.005),(.036,.009,.014),4,24,12,-side*.22)
            self.line([(0,-.162,z+.016),(x,-.151,z+.046),(side*.109,-.124,z+.048),
                       (side*.143,-.027,z+.068)],.011,2,.006,10)
            self.line([(side*.019,-.16,z-.019),(x,-.155,z-.042),(side*.115,-.086,z-.021)],.007,5,.003,9)
            self.line([(side*.115,-.087,z-.024),(side*.075,-.114,z-.071),
                       (side*.052,-.114,z-.124),(side*.024,-.134,z-.151)],.011,3,.004,8)
            for j in range(7):
                u=(j+.8)/8
                self.line([(side*.121*u,-.16+.055*u*u,z+.043),
                           (side*.13*u,-.144+.059*u*u,z+.112-.044*u*u)],.003,7,.001,6)
        self.crest((0,-.136,z+.097),(0,-.168,z-.069),.024,2,-.014)
        self.gem(0,-.144,z+.091,.019,3)
        self.line([(-.043,-.141,z-.093),(0,-.15,z-.086),(.043,-.141,z-.093)],.004,6,n=8)
        for k in range(5):
            self.bar(((k-2)*.011,-.141,z-.12),((k-2)*.01,-.128,z-.148),.002,7,n=6)
        self.group("Compass",(0,.173,z))
        for r in (.209,.244):
            self.hoop((0,.173,z),r,.007,2,True,48)
        for k in range(16):
            a=k*tau/16
            r=.318 if k%4==0 else .261
            self.bar((.207*cos(a),.173,z+.207*sin(a)),(r*cos(a),.173,z+r*sin(a)),.015,2,.001,8,True)
            self.gem(.231*cos(a),.173,z+.231*sin(a),.009,3)

    def salvage_rig(self):
        self.form([(.795,.119,.121),(.871,.179,.129),(.967,.156,.123),(1.175,.158,.136),
                   (1.294,.218,.151),(1.386,.209,.133),(1.433,.12,.116)],0,32)
        for k in range(4):
            h=1.008+.062*k
            w=.136+.009*k
            self.form([(h,w-.024,.131),(h+.023,w,.151),(h+.067,w+.003,.157)],
                      3 if k%2 else 1,14,False,flare=.032)
            self.line([(-w,-.056,h+.06),(-.061,-.146,h+.027),(0,-.16,h+.014),
                       (.061,-.146,h+.027),(w,-.056,h+.06)],.006,6)
        self.form([(1.228,.158,.146),(1.265,.211,.179),(1.34,.237,.174),
                   (1.393,.193,.143),(1.442,.135,.115)],1,16,False,flare=.03)
        self.line([(0,-.185,1.245),(0,-.18,1.343),(0,-.147,1.411)],.009,5)
        self.form([(1.391,.166,.154),(1.447,.155,.139),(1.486,.123,.112),(1.522,.117,.106)],6,28)
        for h in (1.452,1.473,1.495):
            self.hoop((0,0,h),.129,.011,3,False,28)
        self.block((0,.158,1.251),(.163,.089,.217),0)
        for h in (1.096,1.208,1.32):
            self.block((0,.249,h),(.124,.018,.044),3)
            for k in range(4):
                self.block((0,.267,h-.024+.016*k),(.093,.004,.004),6)
        for s in (-1,1):
            self.line([(s*.172,-.093,1.277),(s*.174,-.122,1.392),(s*.172,.002,1.467),
                       (s*.137,.177,1.422),(s*.139,.225,1.132)],.022,7,n=12)
            for h in (1.276,1.38):
                self.bar((s*.131,-.143,h),(s*.131,-.161,h),.007,5,n=8)
            self.block((s*.124,-.122,.962),(.058,.051,.078),7)
            self.block((s*.124,-.174,.989),(.06,.008,.033),0)
            self.block((s*.124,-.184,.975),(.017,.008,.017),5)
        self.form([(.918,.19,.154),(.994,.187,.152)],7,24)
        self.block((0,-.163,.958),(.051,.016,.034),5)
        self.block((0,-.181,.958),(.036,.003,.022),0)
        self.gem(-.093,-.155,1.338,.026,3)
        self.block((.092,-.16,1.334),(.026,.008,.006),2)
        self.block((.092,-.16,1.334),(.006,.008,.026),2)
        self.group("Lamp",(.134,.123,1.416))
        self.line([(.134,.123,1.406),(.207,.104,1.473),(.246,.088,1.591)],.013,5,n=12)
        self.orb((.207,.104,1.473),(.026,)*3,6)
        self.block((.246,.044,1.607),(.066,.069,.046),3)
        self.block((.246,-.024,1.607),(.06,.009,.042),0)
        self.gem(.225,-.038,1.607,.024)
        for j in range(4):
            self.block((.278,-.034,1.592+.011*j),(.018,.003,.003),5)

    def salvage_tools(self):
        for k,s in enumerate((-1,1)):
            x=.095*s
            self.group("Thigh"+str(k),(x,0,.913))
            for h in (.62,.775):
                self.form([(h,.103,.121),(h+.032,.106,.124)],7,22,x=x)
                self.block((x,-.124,h+.016),(.029,.006,.018),5)
            self.group("Upper"+str(k),(.232*s,0,1.358))
            self.bar((s*.303,-.009,1.356),(s*.349,-.009,1.356),.052,3,n=14)
            self.bar((s*.35,-.009,1.356),(s*.354,-.009,1.356),.036,2 if k else 5,n=12)
            self.group("Fore"+str(k),(.232*s,0,1.06))
            self.block((s*.291,.009,.922),(.028,.046,.093),3)
            for j in range(5):
                self.block((s*.32,.009,.87+.026*j),(.005,.027,.005),2 if j==3 else 6)
            self.group("Palm"+str(k),(.232*s,0,.798))
            self.block((s*.232,.032,.754),(.042,.019,.03),3)
            for j in range(4):
                dx=(j-1.5)*.024
                self.block((s*.232+dx,.034,.725),(.011,.012,.014),1,.42)
                self.line([(s*.232+dx,.029,.734),(s*.232+dx*.9,.039,.758),
                           (s*.232+dx*.65,.029,.785)],.004,5,.002,6)

    def salvage_mask(self,z):
        self.orb((0,.009,z),(.152,.153,.176),0,34,22)
        self.orb((0,-.067,z+.059),(.148,.097,.118),1,32,18)
        self.form([(z-.151,.057,.087,-.061),(z-.112,.112,.106,-.041),
                   (z-.071,.138,.13,-.037),(z+.03,.136,.108,-.047)],6,20)
        for s in (-1,1):
            self.line([(s*.092,-.118,z+.058),(s*.067,-.114,z+.132),
                       (s*.047,.01,z+.175),(s*.063,.142,z+.081)],.009,3,n=12)
            self.bar((s*.121,0,z),(s*.161,0,z),.063,3,n=24)
            self.bar((s*.16,0,z),(s*.172,0,z),.044,5,n=24)
            x=s*.063
            self.bar((x,-.101,z+.019),(x,-.176,z+.019),.061,6,n=30)
            self.hoop((x,-.172,z+.019),.056,.008,5,n=30)
            self.orb((x,-.166,z+.019),(.05,.017,.048),9,24,14)
            self.line([(x+.036*cos(a),-.183,z+.016+.032*sin(a)) for a in np.linspace(.6,2.3,8)],.0015,5)
        self.form([(z-.164,.043,.038,-.094),(z-.127,.093,.061,-.108),
                   (z-.073,.114,.067,-.104),(z-.039,.079,.051,-.109),
                   (z-.015,.024,.031,-.124)],3,24)
        self.form([(z-.154,.031,.024,-.149),(z-.119,.053,.041,-.156),
                   (z-.077,.052,.036,-.151),(z-.037,.02,.024,-.151)],5,16)
        for j in range(6):
            self.block((0,-.198+.001*(j-2)**2,z-.132+j*.01),(.031-.001*(j-2)**2,.003,.0026),6)
        for s in (-1,1):
            a=Vector((s*.071,-.102,z-.102))
            axis=Vector((s*.53,-.84,.11)).normalized()
            self.bar(a,a+axis*.051,.046,6,n=24)
            for t,r,tile in ((.041,.048,5),(.052,.044,7),(.065,.042,5),(.073,.037,0)):
                self.bar(a+axis*t,a+axis*(t+.011),r,tile,n=28)
            for j in range(-3,4):
                v=Vector((.84,s*.53,0))*(.032-.0015*j*j)
                centre=a+axis*.085+Vector((0,0,.009*j))
                self.bar(centre-v,centre+v,.0025,6,n=8)
            self.line([(s*.019,-.174,z-.046),(s*.056,-.151,z-.066),(s*.119,-.083,z-.057),
                       (s*.137,-.036,z-.014)],.009,3,n=10)

    def pressure_suit(self):
        self.form([(.793,.112,.11),(.878,.184,.138),(.966,.173,.139),(1.042,.167,.145),
                   (1.185,.193,.165),(1.301,.212,.157),(1.385,.215,.143),(1.466,.114,.096)],1,40)
        self.block((0,.162,1.205),(.174,.105,.25),3)
        for h in (1.025,1.112,1.199,1.286,1.373):
            self.block((0,.264,h),(.148,.011,.032),5)
        self.form([(1.36,.208,.144),(1.409,.178,.15),(1.468,.135,.13),(1.528,.105,.1)],0,36)
        for j in range(3):
            h=1.444+.023*j
            self.form([(h,.143,.142),(h+.009,.146,.144),(h+.022,.138,.136)],5 if j!=1 else 6,36)
        for side in (-1,1):
            self.bar((side*.155,.161,1.),(side*.155,.161,1.426),.062,1,n=24)
            for h in (1.026,1.35,1.398):
                self.hoop((side*.155,.161,h),.064,.009,5,False,22)
            self.line([(side*.169,.18,1.42),(side*.201,.068,1.461),(side*.179,-.084,1.417),
                       (side*.148,-.145,1.321),(side*.132,-.153,1.135),(side*.151,-.11,1.)],.027,7,n=10)
            self.line([(side*.147,-.151,1.39),(side*.143,-.178,1.323),(side*.13,-.18,1.13)],.005,2)
            self.block((side*.147,-.149,1.355),(.035,.023,.041),6)
            self.block((side*.147,-.172,1.355),(.028,.008,.027),5)
            self.block((side*.147,-.183,1.355),(.009,.003,.018),2)
            hose=[(side*(.099+.099*sin(t*pi*.85)),-.157-.039*sin(pi*t)+.111*t,
                   1.277+.137*t-.069*sin(pi*t)) for t in np.linspace(0,1,32)]
            self.line(hose,.016,6,n=12)
            for a,b in zip(hose,hose[1:]):
                self.bar(a,Vector(a).lerp(Vector(b),.43),.018,5,n=8)
            for j in range(2):
                x=side*(.083+.095*j)
                self.block((x,-.143+j*.053,.963),(.046,.044,.078),0)
                self.block((x,-.184+j*.053,.988),(.048,.012,.031),7)
                self.block((x,-.199+j*.053,.974),(.016,.005,.014),2)
        self.form([(.94,.197,.165),(1.003,.196,.164)],7,26)
        self.block((0,-.168,.977),(.041,.013,.029),5)
        self.block((0,-.183,.977),(.032,.003,.02),6)
        self.block((0,-.17,1.248),(.124,.034,.101),6)
        self.block((0,-.203,1.248),(.113,.01,.089),1)
        self.block((-.026,-.215,1.263),(.068,.007,.045),5)
        self.block((-.026,-.222,1.263),(.06,.003,.037),9)
        for k in range(7):
            self.block((-.073+k*.016,-.227,1.25),(.005,.002,.011+.003*(k%3)),4 if k<4 else 3)
        for k in range(5):
            self.block((-.032,-.216,1.18+.005*k),(.052,.005,.0016),6)
        for k in range(2):
            self.gem(.072,-.217,1.22+.062*k,.021,2 if k else 5)
        for x in (-.098,.098):
            for h in (1.175,1.321):
                self.bar((x,-.215,h),(x,-.222,h),.006,5,n=6)

    def pressure_limbs(self):
        for k,s in enumerate((-1,1)):
            x=.095*s
            self.group("Thigh"+str(k),(x,0,.913))
            self.form([(.457,.07,.082),(.556,.08,.087),(.596,.076,.09),(.651,.09,.102),
                       (.792,.104,.12),(.914,.096,.113)],0,28,x=x)
            self.form([(.616,.019,.05),(.642,.046,.083),(.74,.042,.089),(.794,.033,.069)],7,16,x=x+s*.085,y=-.018)
            self.block((x+s*.124,-.018,.767),(.013,.087,.048),0)
            self.block((x+s*.141,-.018,.735),(.007,.018,.021),2)
            self.group("Shin"+str(k),(x,0,.485))
            self.form([(.05,.067,.076),(.177,.071,.079),(.29,.078,.094,.012),
                       (.366,.089,.101,.022),(.425,.075,.079),(.501,.075,.079)],0,28,x=x)
            self.orb((x,-.071,.466),(.071,.049,.073),6,24,14)
            self.block((x,-.109,.467),(.062,.022,.054),0,.36)
            for j in range(3):
                self.block((x,-.131,.445+.023*j),(.042,.006,.006),5)
            for h in (.165,.328):
                self.form([(h,.088,.101),(h+.026,.086,.101)],7,24,x=x)
                self.block((x+s*.088,0,h+.012),(.01,.025,.018),5)
            self.group("Foot"+str(k),(x,0,.078))
            self.form([(.001,.087,.148,-.06),(.021,.088,.146,-.06),(.067,.088,.141,-.06),
                       (.107,.083,.119,-.038),(.149,.07,.083)],6,28,x=x)
            self.orb((x,-.137,.059),(.087,.079,.049),0,24,14)
            self.form([(.003,.082,.154,-.063),(.023,.089,.154,-.063),(.031,.088,.151,-.06)],5,28,x=x)
            for h in range(5):
                self.bar((x-.055,-.151+h*.017,.105+h*.012),(x+.055,-.151+h*.017,.105+h*.012),.006,7)
            for j in range(8):
                self.block((x,-.178+j*.032,.009),(.083,.01,.009),6)
            x=.232*s
            for upper in (True,False):
                self.group(("Upper" if upper else "Fore")+str(k),(x,0,1.358 if upper else 1.06))
                rows=[]
                for t in np.linspace(0,1,35):
                    h=1.032+.42*t if upper else .78+.327*t
                    r=(.064+.028*t if upper else .05+.019*t+.016*sin(t*pi)**2)*min(1.,.03+2.7*(1-t)**.5)
                    if self.i==8 and upper:
                        r*=1.-.42*max(0.,(t-.8)/.2)
                    row=[]
                    for a in np.linspace(0,tau,32,endpoint=False):
                        crease=.052*sin(t*9*pi+2.4*sin(a+t*5))*sin(pi*t)**2+.032*cos(5*a+t*6)
                        row.append((x+r*cos(a)*(1+crease),r*1.12*sin(a)*(1+crease),h+.008*sin(a*2)*sin(t*pi)))
                    rows.append(row)
                self.rings(rows,1)
                self.line([r[24] for r in rows],.003,0)
            self.group("Upper"+str(k),(x,0,1.358))
            if self.i in (8,25):
                continue
            self.orb((x,0,1.355),(.094,.097,.082),3,24,14)
            self.form([(1.287,.104,.123),(1.32,.117,.123),(1.386,.114,.115),(1.446,.075,.089),
                       (1.456,.049,.064)],1,32,x=x)
            for j in range(3):
                self.block((x,-.118,1.322+j*.016),(.042,.006,.004),7 if j!=1 else 2)
            self.hoop((x,0,1.305),.12,.009,0,False,24)
            self.group("Fore"+str(k),(x,0,1.06))
            for h,r,tile in ((.797,.062,6),(.829,.064,5),(.988,.083,7)):
                self.form([(h,r,.003+r),(h+.026,r,.003+r)],tile,28,x=x)
            self.block((x,-.078,.935),(.042,.016,.053),5)
            self.block((x,-.094,.935),(.034,.004,.044),6)
            for j in range(4):
                self.block((x,-.1,.912+.015*j),(.022,.003,.003),2 if j<3 else 4)
            self.group("Palm"+str(k),(x,0,.798))
            if self.i==2:
                self.form([(.684,.043,.024,-.009),(.712,.059,.036,-.007),(.765,.052,.037),
                           (.797,.047,.029),(.823,.041,.028)],6,26,x=x)
                self.line([(x-.024*s,-.006,.77),(x-.053*s,-.022,.744),(x-.072*s,-.056,.716),
                           (x-.063*s,-.074,.7)],.022,6,.012,12)
                self.group("Digits"+str(k),(x,0,.722))
                for j in range(4):
                    dx=(j-1.5)*.026
                    lift=.013*abs(j-1)
                    self.line([(x+dx,-.005,.735),(x+dx*1.14,-.008,.696),
                               (x+dx*1.16,-.017,.673+lift),(x+dx*1.09,-.037,.635+lift),
                               (x+dx,-.059,.637+lift)],.016,6,.011,10)
                    self.orb((x+dx*1.16,-.01,.675+lift),(.016,.015,.019),0,12,8)
                    self.line([(x+dx*1.09,-.024,.655+lift),(x+dx,-.04,.64+lift)],.011,3,n=8)
                continue
            self.orb((x,-.007,.758),(.056,.046,.067),6,16,10)
            for j in range(4):
                dx=(j-1.5)*.024
                self.line([(x+dx,0,.742),(x+dx,-.024,.682),(x+dx,-.052,.659+.009*abs(j-1)),
                           (x+dx,-.071,.667+.009*abs(j-1))],.015,6,.009,10)
            self.line([(x-.032*s,-.014,.763),(x-.061*s,-.052,.724),(x-.04*s,-.081,.707)],.019,6,.01,12)

    def pressure_helmet(self,z):
        z-=.026
        self.orb((0,.006,z),(.159,.157,.178),1,40,24)
        self.orb((0,-.084,z+.013),(.15,.101,.143),6,40,24)
        self.orb((0,-.105,z+.017),(.139,.093,.12),9,48,32)
        for r,tile in ((1.,5),(.961,6),(.927,2)):
            self.line([(.152*r*cos(a),-.138+.017*sin(a)**2,z+.015+.133*r*sin(a))
                       for a in np.linspace(0,tau,65)],.009 if tile==5 else .004,tile,n=10)
        for s in (-1,1):
            self.line([(s*.131,-.078,z+.09),(s*.088,-.085,z+.14),
                       (s*.067,.006,z+.17),(s*.077,.12,z+.089)],.014,5,n=10)
            self.bar((s*.143,0,z),(s*.181,0,z),.073,6,n=26)
            self.bar((s*.182,0,z),(s*.192,0,z),.055,5,n=26)
            x=s*.079
            self.bar((x,-.093,z-.102),(x,-.174,z-.108),.05,6,n=28)
            for j in range(4):
                self.hoop((x,-.129-.014*j,z-.107),.049,.004,5 if j!=2 else 2,True,26)
            self.bar((x,-.172,z-.108),(x,-.181,z-.108),.041,5,n=26)
            for j in range(-4,5):
                self.block((x,-.182,z-.108+.008*j),(.036-.001*j*j,.002,.002),6)
            self.gem(s*.127,-.086,z+.074,.015,1)
        self.block((0,-.144,z-.116),(.041,.032,.048),5)
        for j in range(6):
            self.block((0,-.176,z-.144+.011*j),(.029,.003,.003),6)
        self.line([(.162,.03,z+.041),(.172,.029,z+.173),(.193,.022,z+.282)],.005,5,n=8)
        self.orb((.193,.022,z+.282),(.008,)*3,2)

    def shell(self,spine,width,depth,tile=1,vein=False):
        """Arched carapace following a quadratic spine with an inset growth line."""
        a,b,c=map(Vector,spine)
        rows=[]
        for t in np.linspace(0,1,17):
            centre=a.lerp(b,t).lerp(b.lerp(c,t),t)
            tangent=(b-a).lerp(c-b,t).normalized()
            side=tangent.cross(Vector((0,-1,0))).normalized()
            front=side.cross(tangent).normalized()
            r=(.04+.96*sin(pi*t)**.61)*(1.18-.48*t)
            rows.append([centre-side*(width*r*cos(u))+front*(depth*r*sin(u)*(.66+.23*cos(4*u)+.09*cos(8*u)))
                         for u in np.linspace(0,tau,20,endpoint=False)])
        self.rings(rows,tile)
        if vein:
            self.line([row[5] for row in rows[2:8]],.0004,4,.0024,n=6)
            self.line([row[5] for row in rows[7:16]],.0024,4,.0002,n=6)
            for edge in (3,7):
                self.line([row[edge] for row in rows[2:16]],.0027,2,.0008,n=6)
                for k in (5,8,11):
                    self.line([rows[k-1][5],rows[k][4 if edge==3 else 6],rows[k+2][edge]],.0015,3,.0003,n=5)

    def xylar_thorax(self):
        self.form([(.796,.077,.074),(.882,.142,.104),(.967,.122,.091),(1.06,.106,.095),
                   (1.178,.141,.106),(1.287,.186,.131),(1.364,.18,.123),(1.43,.083,.084),
                   (1.546,.064,.071,-.013)],0,32)
        for k in range(7):
            h=.855+.058*k
            w=.137+.012*cos(1.04*k)
            self.form([(h,w*.73,.086),(h+.047,w,.114),(h+.079,w*.93,.103)],3,24,flare=.045)
        for k in range(6):
            h=1.394+k*.025
            w=.117-.007*k
            self.form([(h,w*.76,w*.81),(h+.023,w,w),(h+.039,w*.85,w*.87)],3 if k%2 else 0,28,flare=.021)
        for s in (-1,1):
            self.shell([(s*.015,-.098,1.385),(s*.089,-.079,1.45),(s*.103,.015,1.555)],.036,.025,1,True)
        for s in (-1,1):
            for k in range(6):
                h=.945+.067*k
                w=.116+.014*k
                self.shell([(s*.003,-.122,h-.019),(s*w*.59,-.167,h+.038),(s*w,-.048,h+.154)],
                           .039+.004*k,.022+.003*k,1 if k%2 else 3,k in (2,4))
                self.shell([(s*.015,.095,h),(s*w*.7,.15,h+.075),(s*w,.045,h+.127)],.046,.033,1)
            self.shell([(s*.009,-.114,1.23),(s*.111,-.176,1.34),(s*.201,.011,1.458)],.067,.051,1,True)
            self.shell([(s*.01,-.087,1.32),(s*.093,-.126,1.397),(s*.17,.127,1.52)],.038,.022,2)
            self.shell([(s*.063,.062,.91),(s*.159,.133,1.24),(s*.121,.196,1.44)],.074,.048,1)
            self.orb((s*.156,0,1.206),(.055,.076,.081),3,18,12)
        self.shell([(0,-.13,1.19),(0,-.178,1.324),(0,-.108,1.439)],.034,.027,3,True)

    def pincer(self,x,y,z,s,scale):
        self.form([(z-.062*scale,.047*scale,.024*scale),(z-.028*scale,.06*scale,.032*scale),
                   (z+.011*scale,.049*scale,.036*scale),(z+.053*scale,.031*scale,.027*scale)],1,20,x,y)
        for j in range(3):
            dx=(j-1)*s*scale
            a=(x+.033*dx,y,z-.024*scale)
            b=(x+.047*dx,y-.041*scale,z-(.119-.009*j)*scale)
            c=(x+.027*dx,y-.094*scale,z-(.167-.016*j)*scale)
            self.line([a,(x+.045*dx,y,z-.074*scale),b],.019*scale,1,.011*scale,12)
            self.shell([(x+.012*dx,y-.016*scale,z+.022*scale),(x+.035*dx,y-.037*scale,z-.043*scale),
                        (x+.047*dx,y-.012*scale,z-.089*scale)],.018*scale,.013*scale,3)
            self.line([b,(b[0],b[1]-.026*scale,b[2]-.028*scale),c],.014*scale,2,.0005,10)
        self.line([(x-.026*s*scale,y,z),(x-.069*s*scale,y-.042*scale,z-.026*scale),
                   (x-.052*s*scale,y-.076*scale,z-.076*scale)],.019*scale,1,.002,10)

    def xylar_limbs(self):
        for k,s in enumerate((-1,1)):
            x=s*.095
            self.group("Thigh"+str(k),(x,0,.913))
            self.form([(.445,.047,.069),(.545,.062,.073),(.713,.086,.094),(.857,.096,.094),(.922,.065,.064)],0,22,x=x)
            self.shell([(x,-.05,.48),(x+s*.066,-.091,.727),(x+s*.021,.012,.978)],.086,.076,1,True)
            self.shell([(x,.01,.475),(x+s*.083,.098,.705),(x+s*.022,.028,.891)],.057,.049,3)
            self.group("Shin"+str(k),(x,0,.485))
            self.form([(.041,.043,.056),(.133,.048,.061,.028),(.267,.049,.066,.045),(.39,.065,.074,.019),(.494,.054,.064)],0,20,x=x)
            self.shell([(x,-.036,.074),(x+s*.018,-.048,.357),(x,-.055,.537)],.061,.061,3,True)
            self.shell([(x,.037,.19),(x+s*.052,.101,.357),(x+s*.083,.152,.485)],.052,.043,1)
            self.shell([(x,-.052,.405),(x,-.141,.494),(x,-.061,.563)],.063,.041,1)
            self.group("Foot"+str(k),(x,0,.078))
            self.orb((x,-.026,.067),(.062,.102,.064),0,18,12)
            for j in (-1,0,1):
                self.shell([(x,-.031,.096),(x+j*.055,-.135,.023),(x+j*.074,-.214+.036*abs(j),.002)],.025,.029,1)
            x=.232*s
            self.group("Upper"+str(k),(x,0,1.358))
            self.form([(1.04,.044,.046),(1.12,.048,.052),(1.22,.07,.072),(1.348,.085,.086),(1.395,.049,.048)],0,20,x=x)
            self.shell([(x,-.034,1.068),(x,-.083,1.208),(x,.007,1.372)],.069,.047,3,True)
            for j in range(3):
                self.shell([(x-s*.084,-.016,1.286+j*.034),(x,-.117,1.307+j*.065),
                            (x+s*(.124-.032*j),.063+j*.035,1.305+j*.107)],.076-.013*j,.059,1 if j!=1 else 2,j==2)
            self.group("Fore"+str(k),(x,0,1.06))
            self.form([(.777,.039,.046),(.84,.04,.051),(.999,.059,.063),(1.07,.049,.055)],0,22,x=x)
            self.shell([(x,-.035,.79),(x+s*.047,-.087,.983),(x+s*.071,.048,1.138)],.061,.049,1,True)
            self.shell([(x,.023,.827),(x+s*.035,.081,.978),(x+s*.092,.097,1.115)],.055,.04,3)
            self.group("Palm"+str(k),(x,0,.798))
            self.pincer(x,0,.765,s,1.)
            self.group("Aux"+str(k),(s*.161,.018,1.217))
            self.line([(s*.135,.009,1.23),(s*.266,.068,1.128),(s*.371,.065,1.098),
                       (s*.432,-.046,1.206),(s*.407,-.111,1.292)],.052,0,.028,14)
            self.shell([(s*.129,.02,1.241),(s*.255,-.014,1.159),(s*.396,.069,1.077)],.046,.045,3,True)
            self.orb((s*.371,.065,1.098),(.041,.047,.045),2,16,10)
            self.shell([(s*.37,.069,1.074),(s*.491,-.061,1.178),(s*.404,-.128,1.309)],.043,.046,1,True)
            self.pincer(s*.404,-.139,1.313,s,.71)

    def xylar_head(self,z):
        # Off-centre dorsal sweep, recessed compound eyes, paired mouth plates.
        self.form([(z-.16,.018,.025,-.086),(z-.117,.059,.073,-.061),
                   (z-.058,.094,.118,-.028),(z+.006,.114,.149,.002),
                   (z+.088,.136,.186,.048),(z+.149,.116,.179,.094),
                   (z+.187,.087,.124,.117),(z+.208,.022,.041,.156)],0,40)
        for s in (-1,1):
            self.shell([(s*.012,-.137,z-.008),(s*.128,-.12,z+.163),(s*.064,.243,z+.204)],.07,.061,1,True)
            self.shell([(s*.017,-.153,z-.05),(s*.144,-.095,z-.014),(s*.128,.204,z+.133)],.052,.044,3,True)
            for j in range(3):
                self.shell([(s*.035,-.11,z-.119+.02*j),(s*(.11+.015*j),.016,z-.047+.025*j),
                            (s*.098,.157+.045*j,z+.035+.023*j)],.024,.018,1 if j!=1 else 2)
            self.orb((s*.053,-.146,z+.011),(.059,.023,.027),9,24,13,-s*.49)
            self.orb((s*.052,-.165,z+.01),(.046,.011,.012),4,22,10,-s*.49)
            self.orb((s*.049,-.176,z+.009),(.007,.003,.012),3,12,7)
            for j in range(6):
                self.orb((s*(.091+.006*j),-.139+.006*j,z+.048+j*.008),(.0036,)*3,4,8,5)
            self.group("Mandible"+str(int(s>0)),(s*.066,-.103,z-.046))
            self.shell([(s*.069,-.095,z-.034),(s*.074,-.185,z-.084),(s*.012,-.166,z-.157)],.024,.022,2)
            self.shell([(s*.044,-.124,z-.066),(s*.04,-.171,z-.103),(s*.009,-.184,z-.125)],.014,.011,3)
            self.group("Head",(0,0,1.483))
        self.shell([(0,-.157,z-.105),(0,-.214,z+.144),(0,.185,z+.231)],.038,.029,3,True)
        for j in range(6):
            self.orb((0,-.142+.002*j,z-.053-j*.012),(.044-.004*j,.012,.009),1,16,8)

    def wraps(self,x,low,high,bottom,top):
        for j in range(7):
            rows=[]
            for v in (0.,.14,.86,1.):
                row=[]
                for a in np.linspace(0,tau,28,endpoint=False):
                    t=(j+v*1.36)/7.
                    r=bottom+(top-bottom)*t+.003*sin(a*3+j)+.004*sin(pi*v)
                    row.append((x+r*cos(a),r*1.14*sin(a),low+(high-low)*t+.009*cos(a+.91*j)+.004*sin(3*a)))
                rows.append(row)
            self.rings(rows,0 if j%3 else 1,True,False)
            self.line(rows[0]+rows[0][:1],.0018,7,n=5)

    def outrider_boot(self,k,x,s):
        if self.i!=5:
            self.form([(.455,.069,.071),(.526,.085,.084),(.57,.076,.078),(.599,.086,.096),
                       (.644,.079,.087),(.773,.093,.105),(.92,.101,.12)],6,24,x=x)
        self.group("Shin"+str(k),(x,0,.485))
        if self.i==1:
            self.form([(.055,.057,.062),(.132,.063,.071),(.335,.065,.068),(.411,.061,.069)],0,24,x=x)
            self.form([(.354,.068,.079),(.405,.082,.084),(.433,.072,.078),
                       (.46,.095,.099),(.508,.086,.099),(.547,.085,.091)],0,24,x=x)
            self.wraps(x,.115,.398,.072,.087)
        else:
            self.form([(.055,.057,.062),(.129,.063,.071),(.15,.067,.078),(.166,.069,.076),
                       (.176,.06,.071),(.185,.067,.078),(.2,.058,.069),(.213,.065,.074),
                       (.255,.07,.083,.005),(.31,.085,.101,.019),(.33,.083,.094,.012),
                       (.39,.075,.081),(.411,.061,.069),(.509,.071,.082)],7,32,x=x)
            self.orb((x,-.059,.466),(.076,.048,.079),1,22,13)
        for h,r in ((.143,.075),(.356,.087)):
            self.form([(h,r,.097,.006),(h+.021,r,.097,.006)],6,22,x=x)
            self.block((x+s*r,0,h+.01),(.009,.021,.014),2)
            self.block((x+s*(r+.006),0,h+.01),(.005,.015,.008),7)
        for edge in (() if self.i==1 else (-1,1)):
            for j in range(6):
                h=.175+j*.027
                self.bar((x+.034*edge,-.078,h),(x-.034*edge,-.081,h+.027),.0032,6,n=6)
                self.gem(x+edge*.036,-.074,h,.005,2)
        self.group("Foot"+str(k),(x,0,.078))
        self.form([(.019,.082,.133,-.053),(.061,.083,.132,-.054),(.089,.075,.11,-.036),
                   (.137,.067,.079),(.159,.064,.073)],7,22,x=x)
        self.form([(.002,.078,.136,-.054),(.014,.086,.142,-.054),(.032,.083,.139,-.054)],6,24,x=x)
        for j in range(4):
            self.bar((x-.039,-.12+j*.013,.087+j*.011),(x+.039,-.12+j*.013,.087+j*.011),.005,6)
        for j in range(8):
            self.block((x,-.161+j*.029,.009),(.064,.009,.009),6)

    def outrider_coat(self):
        self.form([(.976,.166,.131),(1.03,.151,.129),(1.13,.154,.134),
                   (1.224,.179,.151),(1.302,.196,.154),(1.38,.202,.113),(1.447,.103,.097)],1,36)
        # Loosen the cloth across the shoulder, then pull the hem back against
        # the jacket. Keep every row above its neighbour at the folded edge.
        rows=[]
        for v in np.linspace(0,1,49):
            row=[]
            for a in np.linspace(0,tau,96,endpoint=False):
                point=exp(-((cos(a)+.30)/.57)**2)*max(0,-sin(a))
                sag=.084*point*(1-v)+(.018*cos(a-.51)+.009*cos(3*a))*(1-v)
                pleat=sin(3*pi*v+1.25*sin(2*a+v)+.72*cos(5*a))*sin(pi*v)
                # Taper the hidden collar return inside the hood's swept
                # envelope. Its outer face stays full across the shoulders.
                taper=max(0.,(v-.58)/.42)**1.15
                depth=.174-.054*v-.039*taper+.004*pleat+.003*sin(a*7+v*6)
                width=.191-.083*v-.026*taper+.004*pleat
                h=1.383+.138*v-sag+.005*sin(3*a-.72)*v
                if self.i==5:
                    # A broad, folded bias cut over the tool-side shoulder.
                    side=max(0.,-cos(a))
                    over=(1.-v**2)**3
                    ridge=sin(6*pi*v+2.6*side+sin(a*3))*sin(pi*v)
                    width+=.16*side*over+.009*ridge
                    depth+=.075*side*over+.013*ridge
                    h+=(.136*sin(pi*v)-.065*(1.-v))*side**2+.009*ridge
                if self.i==7:
                    width+=.05*(1.-v)**2
                    depth+=.037*(1.-v)**2
                    h+=.015*cos(2*a+3*v)+.018*v
                row.append((width*cos(a),depth*sin(a),h))
            rows.append(row)
        self.rings(rows,0,True,False)
        for seam,tile in [(0,7),(1,8)]:
            self.line(rows[seam]+rows[seam][:1],.0022 if seam==1 else .004,tile,n=6)
        for j in range(0,96,2):
            self.bar(rows[2][j],rows[2][j+1],.0015,8,n=5)
        for side in (-1,1):
            strap=[(-side*.144,-.101,.99),(-side*.072,-.145,1.104),
                   (side*.023,-.169,1.217),(side*.093,-.131,1.29),(side*.132,-.055,1.353)]
            self.line(strap,.025,7,n=10)
            self.line([(x,y-.022,h) for x,y,h in strap],.002,8)
            for a,b in zip(strap,strap[1:]):
                start,end=Vector(a),Vector(b)
                for j in range(7):
                    offset=Vector((side*.012,-.022,.005))
                    self.bar(start.lerp(end,j/7)+offset,start.lerp(end,(j+.4)/7)+offset,.0012,8,n=5)
            self.block((side*.049,-.168,1.244),(.026,.009,.024),2)
            self.block((side*.049,-.176,1.244),(.018,.005,.017),7)

    def outrider_sleeve(self,k,x,s):
        for upper in (True,False):
            self.group(("Upper" if upper else "Fore")+str(k),(x,0,1.358 if upper else 1.06))
            rows=[]
            for u in np.linspace(0,1,34):
                h=1.037+.405*u if upper else .797+.295*u
                radius=(.058+.032*u if upper else .035+.021*u+.019*sin(pi*u**1.48)**2)
                radius*=min(1.,(1-u)**.5*(2.6 if upper else 3.6))+.007
                row=[]
                for a in np.linspace(0,tau,32,endpoint=False):
                    fold=sin(13*pi*u+.61*cos(3*a)+1.7*sin(a+u*5))**3
                    if self.i==26:
                        fold=.38*sin(9*pi*u+1.87*cos(2*a+u)+.93*sin(a+u*6))
                    r=radius*(1+.107*fold*(1-u*.7)+.047*sin(4*a+5*u))
                    width=1. if upper else .84+.21*u
                    row.append((x+width*r*cos(a),1.09*r*sin(a),h+.013*cos(a+.7)*sin(pi*u)))
                rows.append(row)
            self.rings(rows,1 if upper else 0 if self.i==26 else 7)
            self.line([row[8] for row in rows],.002,7,n=5)
            if upper and (self.i==7 or (self.i==5 and k==0)):
                continue
            if upper:
                self.form([(1.303,.092,.1),(1.327,.098,.103),(1.404,.086,.094),(1.448,.036,.038)],
                          1,24,x=x,flare=.014 if self.i==6 else .002)
                self.hoop((x,0,1.322),.099,.004,7,False,32)
            else:
                self.form([(.77,.036,.038),(.793,.045,.046),(.812,.052,.05),(.841,.05,.053)],7,24,x=x)
                self.form([(.801,.052,.054),(.813,.055,.057),(.829,.054,.056)],6,24,x=x)
                self.hoop((x,0,.808),.055,.002,2,False,24)
                self.block((x,-.056,.816),(.019,.006,.014),5)
                self.block((x,-.062,.816),(.013,.004,.008),7)
                self.line([(x+s*.046,0,.84),(x+s*.072,0,.953),(x+s*.064,0,1.036)],.004,6)
        self.group("Palm"+str(k),(x,0,.798))
        if self.i in (5,7):
            self.field_glove(k,x,s)
        elif self.i in (1,3):
            self.form([(.697,.036,.028),(.738,.055,.038),(.765,.052,.04),(.804,.038,.032)],7,22,x=x)
            self.line([(x-.036*s,0,.777),(x-.073*s,-.024,.74),(x-.071*s,-.049,.704)],.02,7,.011,10)
            self.group("Digits"+str(k),(x,0,.722))
            for j in range(4):
                dx=(j-1.5)*.025
                self.orb((x+dx,0,.721),(.015,.028,.019),0)
                self.line([(x+dx,0,.725),(x+dx*1.18,-.012,.688),
                           (x+dx*1.15,-.035,.638+.013*abs(j-1)),
                           (x+dx,-.054,.642+.013*abs(j-1))],.013,7,.009,10)
        else:
            self.hand(x,0,.798,s,7)

    def field_glove(self,k,x,s):
        self.form([(.706,.041,.018),(.72,.052,.023),(.746,.049,.026,-.003),
                   (.77,.042,.029,-.004),(.792,.032,.027),(.81,.03,.022)],7,32,x=x)
        self.orb((x-s*.026,-.012,.757),(.022,.021,.035),7,18,12,-.31*s)
        self.line([(x-s*.028,-.009,.77),(x-s*.052,-.02,.751),
                   (x-s*.065,-.031,.725),(x-s*.061,-.041,.706)],.018,7,.011,12)
        self.orb((x-s*.061,-.041,.706),(.01,.011,.011),6,16,8)
        for j in range(4):
            dx=s*(j-1.5)*.025
            self.line([(x+dx*.62,.019,.782),(x+dx*.93,.024,.75),
                       (x+dx,.02,.725)],.0032,6,.005,8)
            self.orb((x+dx,.015,.724),(.012,.012,.014),6,14,8)
        for j in range(4):
            dx=s*(j-1.5)*.025
            group="Digits"+str(k)
            if self.i==5 and k==1 and j==0:
                group="Index1"
            if self.i==7 and k==1 and j<2:
                group="Probe1"
            self.group(group,(x,0,.722))
            if j==0 or group=="Probe1":
                path=[(x+dx,0,.726),(x+dx*1.08,0,.682),
                      (x+dx*1.14,-.002,.651),(x+dx*1.18,-.006,.627)]
            else:
                short=(j-1)**2*.004
                path=[(x+dx,0,.727),(x+dx*1.1,-.005,.686+short),
                      (x+dx*1.12,-.026,.66+short),(x+dx*1.07,-.051,.656+short)]
            self.line(path,.013,7,.01,12)
            for joint in path[1:3]:
                self.orb(joint,(.012,.013,.013),7,14,8)
            self.line(path[-2:],.011,6,.01,12)
            self.orb(path[-1],(.01,)*3,6,18,12)

    def outrider_head(self,z):
        if self.i in (5,6):
            self.face(z,.107 if self.i==5 else .112,self.i==6)
        elif self.i==7:
            self.orb((0,.003,z),(.104,.13,.153),6,32,18)
            self.form([(z-.137,.046,.06,-.052),(z-.083,.091,.076,-.051),
                       (z+.024,.101,.098,-.043),(z+.092,.077,.074,-.031)],6,32)
        else:
            self.orb((0,-.017,z),(.109,.137,.158),6,32,18)
            self.form([(z-.14,.067,.07,-.047),(z-.063,.096,.092,-.067),
                       (z+.036,.103,.106,-.06),(z+.131,.079,.077,-.031)],3,32)
        # Keep cloth, binding and stitches on one skin. The shoulder return
        # flares over the cowl instead of sharing the respirator's rigid pivot.
        self.group("Hood" if self.i==6 else "Head",(0,0,1.483))
        rows=[]
        levels=[(-.153,.188,.197,-.78),(-.126,.172,.192,-.82),(-.097,.153,.182,-.87),(.012,.133,.199,-.86),
                (.052,.129,.203,-1.08),(.078,.12,.206,-1.45),(.085,.118,.197,-pi/2),
                (.13,.11,.167,-pi/2),(.164,.092,.128,-pi/2),(.19,.064,.076,-pi/2),(.204,.007,.012,-pi/2)]
        for h in np.linspace(-.153,.204,49):
            r,d,start=[np.interp(h,*zip(*[(p[0],p[k]) for p in levels])) for k in (1,2,3)]
            if self.i==5:
                start+=.114*exp(-((h-.033)/.036)**2)
            row=[]
            for a in np.linspace(start,pi-start,64):
                fold=(.007*sin(a*9+h*13)+.005*cos(a*15-h*16)+.004*sin(a*4+h*39))*min(1.,(.204-h)*25)
                inset=.014*min(1.,(h+.153)/.09)
                fall=max(0.,(-.064-h)/.089) if self.i in (1,5,7) else 0.
                if self.i==7:
                    fall*=1.42
                    fold+=fall*(.029+.011*cos(a*3))
                row.append(((r+fold)*cos(a),inset+(d+fold)*sin(a),
                            z+h+.006*sin(3*a+h*15)-fall*(.037+.023*sin(a*4+.58))))
            rows.append(row)
        self.rings(rows,0,True,False)
        for edge in (0,-1):
            path=[r[edge] for r in rows[0 if self.i==7 else 4:33]]
            self.line(path,.007,7,n=7)
            self.line([(x,y-.005,h+.003) for x,y,h in path],.003,8,n=5)
            for p,q in zip(path[::2],path[1::2]):
                self.bar((p[0],p[1]-.008,p[2]),(q[0],q[1]-.008,q[2]),.0015,8,n=5)
        self.orb((0,.009,z+.142),(.069,.077,.059),0,24,10)
        crown=[r[0] for r in rows[32:]]+[(0,.014,z+.209)]+[r[32] for r in rows[-1:25:-1]]
        if self.i in (5,7):
            crown.extend(row[32] for row in rows[25::-1])
            self.line(rows[0],.004,7,n=8)
            for j in range(1,47,2):
                a,b=rows[j][32],rows[j+1][32]
                self.bar((a[0]-.006,a[1]+.003,a[2]),(b[0]-.006,b[1]+.003,b[2]),.0012,8,n=5)
        self.line([(x,y,h+.003) for x,y,h in crown],.006,7,n=10)
        self.group("Head",(0,0,1.483))
        if self.i==5:
            self.cartographer_mask(z)
            return
        if self.i==7:
            self.nebula_mask(z)
            return
        if self.i==1:
            for side in (-1,1):
                x=side*.056
                self.bar((x,-.117,z+.012),(x,-.176,z+.012),.051,6,n=24)
                for level,r,tile in [(-.171,.046,5),(-.178,.038,7),(-.18,.031,5)]:
                    self.hoop((x,level,z+.012),r,.004,tile,n=28)
                self.orb((x,-.176,z+.012),(.031,.008,.03),9,20,10)
                self.orb((x,-.184,z+.012),(.019,.004,.018),4,20,10)
                self.orb((x-.006,-.188,z+.018),(.004,.002,.004),8)
                self.line([(x,-.146,z+.061),(side*.109,-.103,z+.039),(side*.13,-.033,z+.03)],.012,7)
        self.form([(z-.155,.039,.039,-.101),(z-.129,.085,.06,-.111),
                   (z-.087,.102,.062,-.119),(z-.055,.089,.058,-.125),(z-.022,.024,.032,-.151)],6,24)
        self.form([(z-.14,.029,.023,-.16),(z-.125,.045,.029,-.166),(z-.102,.051,.031,-.17),
                   (z-.066,.047,.029,-.168),(z-.032,.027,.023,-.17),(z-.012,.016,.021,-.175)],5,36)
        self.orb((0,-.197,z-.094),(.037,.008,.045),6,24,14)
        for k in range(7):
            length=.032-.002*abs(k-3)
            self.line([(length*u,-.206+.006*u*u,z-.119+k*.008-.004*u*u)
                       for u in np.linspace(-1,1,9)],.002,5)
        for s in (-1,1):
            self.line([(s*.021,-.197,z-.126),(s*.038,-.192,z-.103),
                       (s*.033,-.19,z-.061),(s*.013,-.192,z-.02)],.002,2)
            for h in (-.113,-.066):
                self.orb((s*.032,-.196,z+h),(.003,.004,.003),2,8,5)
        for s in (-1,1):
            x=s*.072
            self.bar((x,-.137,z-.088),(x,-.19,z-.088),.034,5,n=20)
            self.hoop((x,-.19,z-.088),.031,.003,2,n=22)
            self.bar((x,-.189,z-.088),(x,-.194,z-.088),.027,6,n=22)
            for j in range(-2,3):
                self.block((x,-.195,z-.088+j*.007),(.023-.002*abs(j),.002,.0014),5)
            # Corrugated return hose runs all the way back into the ear seal.
            path=[(s*(.087+.078*sin(t*pi*.65)),-.163+.179*t,
                   z-.091-.033*sin(t*pi)+.051*t) for t in np.linspace(0,1,25)]
            self.line(path,.016,6,n=12)
            for a,b in zip(path[:-1],path[1:]):
                self.bar(a,Vector(a).lerp(Vector(b),.44),.018,5,n=10)
            self.orb(path[-1],(.033,.042,.042),7,16,10)
            self.bar(path[-1],(s*.192,.016,z-.04),.03,5,n=20)
            self.line([(s*.193,.016+.022*cos(a),z-.04+.022*sin(a)) for a in np.linspace(0,tau,25)],.003,2)
            self.line([(s*.073,-.159,z-.074),(s*.09,-.11,z-.044),(s*.12,-.016,z-.023)],.006,7)

    def nebula_mask(self,z):
        def shield(x,h,offset=0.):
            return (x,-.162+.054*(x/.096)**2+.01*(h/.08)**2-offset,z+h)

        shell=[]
        for t in np.linspace(0,1,24):
            row=[]
            for u in np.linspace(-1,1,48):
                h=-.03+.132*t+.015*abs(u)*(1.-t)-.016*u*u*t
                row.append(shield(u*(.095-.031*t**3),h))
            shell.append(row)
        self.rings(shell,6,True,False)
        self.line([shield(u,.048+.009*cos(u*58),.002) for u in np.linspace(-.07,.07,42)],.0025,5,n=8)
        self.form([(z-.139,.043,.054,-.095),(z-.107,.083,.061,-.102),
                   (z-.066,.1,.061,-.092),(z-.021,.087,.052,-.115),(z+.016,.046,.03,-.125)],6,32)
        self.form([(z-.122,.026,.021,-.159),(z-.09,.041,.032,-.16),
                   (z-.033,.034,.038,-.149),(z+.019,.015,.02,-.135)],5,14)
        for j in range(5):
            self.block((0,-.193+.001*(j-2)**2,z-.098+j*.011),(.021,.004,.003),6)
        for s in (-1,1):
            x=s*.043
            for tile,r,d in ((9,1.,.002),(11,.65,.0035)):
                rows=[]
                for v in np.linspace(-1,1,11):
                    rows.append([shield(x+u*.033*r,.019+r*(.014*v*(1.-.97*u*u)**.65+.007*s*u),d)
                                 for u in np.linspace(-1,1,24)])
                self.rings(rows,tile,True,False)
                if tile==9:
                    self.line(rows[0]+rows[-1][::-1]+[rows[0][0]],.0024,5,n=8)
            base=Vector((s*.046,-.122,z-.074))
            axis=Vector((s*.41,-.91,-.07)).normalized()
            self.bar(base,base+axis*.072,.042,6,.036,n=28)
            for t,tile in ((.042,5),(.052,7),(.062,5),(.071,2)):
                self.bar(base+axis*t,base+axis*(t+.007),.039 if t<.065 else .034,tile,n=26)
            self.bar(base+axis*.078,base+axis*.081,.026,9,n=24)
            for j in range(-2,3):
                centre=base+axis*.083+Vector((0,0,j*.008))
                edge=Vector((.91,s*.41,0))*(.021-.002*j*j)
                self.bar(centre-edge,centre+edge,.0023,4 if j in (-1,1) else 5,n=8)
            self.line([(s*.024,-.177,z-.027),(s*.069,-.147,z-.018),(s*.096,-.092,z+.005)],.007,5,.004)

    def cartographer_mask(self,z):
        def lens(x,h,offset=0.):
            u=x/.091
            return (x,-.166+.083*u*u-.013*exp(-(u/.23)**2)-offset,z+h)

        rows=[]
        for v in np.linspace(-1,1,13):
            row=[]
            for u in np.linspace(-1,1,65):
                cheek=exp(-((abs(u)-.48)/.24)**2)
                h=.014+.03*v+.005*u*u+(.005*exp(-(u/.23)**2)-.003*cheek)*(1-v)
                row.append(lens(.091*u,h))
            rows.append(row)
        self.rings(rows,9,True,False)
        for edge in (0,-1):
            self.line(rows[edge],.005,6,n=10)
            self.line([(x,y-.004,h) for x,y,h in rows[edge]],.002,2,n=8)
        for s in (-1,1):
            self.line([(s*.09,-.083,z+.017),(s*.105,-.047,z+.017),(s*.108,.004,z+.009)],.005,7)
            for x in (.013,.072):
                self.gem(*lens(s*x,.036,.002),.0036,5)
            brow=[lens(s*x,.033+.003*sin((x-.017)*54),.002) for x in np.linspace(.018,.066,19)]
            self.line(brow,.003,5,n=8)
            # Two tapered, down-pointing light guides set into the curved lens.
            for start,height in ((.015,.025),(.071,.03)):
                path=[lens(s*(start+(.044-start)*t),height-(height+.01)*t,.003)
                      for t in np.linspace(0,1,17)]
                self.line(path,.006,6,.003,n=10)
                self.line([(x,y-.004,h) for x,y,h in path],.0036,4,.0019,n=10)
            for j in range(3):
                x=.059+j*.005
                self.line([lens(s*x,-.009+j*.003,.002),lens(s*(x+.004),-.003+j*.003,.002)],.0011,8,n=6)
            self.line([lens(s*x,.007+.017*t,.002) for t,x in
                       zip(np.linspace(0,1,9),np.linspace(0,.011,9))],.0025,5,n=8)

    def face(self,z,w,covered):
        i=self.i
        if i in (5,6,26):
            self.group("Orbital",(0,0,1.483))
        profile=[(-.161,.23,.047,-.066),(-.144,.48,.081,-.049),(-.11,.68,.106,-.03),
                 (-.065,.80,.123,-.019),(-.03,.944,.134,-.009),(.017,.96,.135,-.005),
                 (.055,1.,.135,-.006),(.097,.94,.131,.002),(.14,.72,.104,.006),(.17,.28,.055,.006)]
        rows=[]
        heights,*curves=zip(*profile)
        for h in np.linspace(-.161,.17,85 if i==5 else 43):
            size,d,dy=[np.interp(h,heights,curve) for curve in curves]
            row=[]
            for a in np.linspace(0,tau,128 if i==5 else 64,endpoint=False):
                x=w*size*cos(a)
                def bump(cx,cy,rx,ry):
                    return exp(-((abs(x)-cx)/rx)**2-((h-cy)/ry)**2)
                nose=.025*bump(0,-.022,.014,.058)+.019*bump(0,-.041,.021,.013)
                cheeks=.014*bump(.061,-.025,.035,.033)+.009*bump(.048,.041,.043,.016)
                if i in (5,6,26):
                    cheeks+=.007*bump(.046,.007,.025,.012)+.004*bump(.046,.022,.031,.005)
                hollow=.011*bump(.046,.007,.032,.018)+.006*bump(.078,-.069,.02,.029)
                if i==5:
                    t=max(0.,min(1.,(-h-.042)/.056))
                    fold=.022+.026*t+.006*sin(3.1*t)+.035*x
                    hollow+=.0036*bump(fold,-.069,.0045,.024)+.002*bump(.04,-.095,.005,.012)
                    cheeks+=.003*bump(fold+.009,-.063,.012,.022)+.003*bump(0,-.13,.024,.014)
                y=dy+d*sin(a)-(nose+cheeks-hollow+.009*bump(0,-.083,.047,.044))*max(0,-sin(a))
                row.append((x,y,z+(.87*h if i==6 and h>0 else h)))
            rows.append(row)
        self.rings(rows,3)
        if i in (5,6,26):
            verts,faces,uv,_,_=self.groups["Orbital"][-1]
            uv[:]=[(.5+verts[v][0]/.307, .5+(verts[v][2]-.175)/.307) for face in faces for v in face]
            self.group("Head",(0,0,1.483))
            return
        for s in (-1,1):
            x=s*.046
            self.orb((x,-.13,z+.007),(.032,.008,.0115),8,18,8,-s*.075)
            for sign in (-1,1):
                rim=[]
                for k in range(13):
                    t=k/6-1
                    rim.append((x+s*.033*t,-.14+.011*t*t,z+.007+.003*t+sign*.01*(1-t*t)))
                self.line(rim,.003 if sign==1 else .002,6 if sign==1 else 3,.0015,5)
            self.line([(s*.012,-.152,z+.031),(s*.055,-.143,z+.047),(s*.084,-.114,z+.04)],.006,6,.002,7)
            self.orb((s*.011,-.166,z-.046),(.006,.004,.003),7)
        self.group("Gaze",(0,-.14,z+.007))
        for s in (-1,1):
            x=s*.046
            self.orb((x,-.14,z+.007),(.011,.004,.011),9)
            self.orb((x-.002,-.144,z+.008),(.006,.002,.008),6)
            self.orb((x-.004,-.146,z+.012),(.002,.001,.002),11,7,5)
        if not covered:
            self.group("Lips",(0,-.154,z-.084))
            self.orb((0,-.153,z-.087),(.035,.005,.004),6,20,6)
            for s in (-1,1):
                self.line([(0,-.157,z-.082),(s*.011,-.157,z-.08),(s*.036,-.147,z-.085)],.004,7,.001)
            self.orb((0,-.153,z-.092),(.026,.005,.0045),3)
        self.group("Head",(0,0,1.483))
        if i in (10,24,26,32,38,39):
            hair=7 if i in (10,24,32) else 6
            self.orb((0,.016,z+.069),(w*1.06,.142,.126),hair,24,16)
            for j in range(-13,14):
                a=j/13
                self.line([(a*w,-.111+.062*a*a,z+.098-.046*a*a),
                           (a*w*.94,-.074+.034*a*a,z+.158-.055*a*a),
                           (a*w*.87,.021,z+.195-.062*a*a),
                           (a*w*.71,.118,z+.151-.067*a*a),(.027+a*w*.52,.143,z-.021)],.012,hair,.006,6)
    def arborist_head(self,z):
        self.face(z,.113,False)
        rows=[]
        for t in np.linspace(0,1,34):
            row=[]
            for a in np.linspace(0,tau,80,endpoint=False):
                hairline=.093-.084*abs(cos(a))**2.5-.067*max(0,sin(a))+.009*cos(a*6+.6)+.003*sin(a*11)
                h=hairline+(.196-hairline)*sin(t*pi/2)
                w=(.13+.001*cos(a*18+t*3))*cos(t*pi/2)
                row.append((w*cos(a),.004+.038*t+1.22*w*sin(a),z+h))
            rows.append(row)
        self.rings(rows,6,True,True)
        self.orb((0,.084,z+.019),(.114,.085,.131),6,32,21)
        self.orb((0,.159,z+.078),(.078,.087,.084),6,28,18)
        for j in range(80):
            hair=[]
            for k,row in enumerate(rows[:-4]):
                drift=3.5*sin(k*.09)+k*.17
                sample=j+drift
                a=tau*sample/80
                v=Vector(row[int(sample)%80]).lerp(Vector(row[(int(sample)+1)%80]),sample%1)
                hair.append((v.x+.0008*cos(a),v.y+.0008*sin(a),v.z+.0007*sin(a*11)))
            self.line(hair,.00045,7 if j%23==1 else 6,.0014,5)
        for s in (-1,1):
            for j in range(5):
                self.line([(s*(.108+.003*j),-.036,z+.085-j*.011),
                           (s*.117,.038,z+.123-j*.012),(s*.088,.104,z+.101-j*.014),
                           (s*.033,.175,z+.07-j*.01)],.006,6,.003)
        for s in (-1,1):
            self.bar((s*.107,0,z),(s*.135,0,z),.042,5,n=24)
            self.bar((s*.135,0,z),(s*.138,0,z),.032,2,n=20)
            self.bar((s*.138,0,z),(s*.142,0,z),.023,6,n=20)
            self.line([(s*.138,.013,z-.013),(s*.13,.073,z-.063),(s*.071,.133,z-.122),
                       (s*.046,.095,z-.166)],.007,5,n=9)
        self.line([(-.135,-.009,z),(-.117,-.086,z+.03),(-.092,-.117,z+.059),
                   (-.079,-.105,z+.113)],.009,5,n=8)
        self.gem(-.103,-.102,z+.045,.013)
        self.line([(-.135,0,z),(-.128,-.099,z-.057),(-.071,-.153,z-.084)],.004,5)
        self.block((-.069,-.151,z-.084),(.012,.008,.008),6)

    def head(self):
        i=self.i
        self.group("Head",(0,0,1.483))
        long=i in (41,46)
        z=1.658+(.095 if long else 0)
        if i==2:
            self.salvage_mask(z-.023)
            return
        if i==3:
            self.navigator_mask(z)
            return
        if i in (1,5,6,7):
            self.outrider_head(z)
            return
        if i==18:
            self.xylar_head(z)
            return
        if i==4:
            self.pressure_helmet(z)
            return
        if i==26:
            self.arborist_head(z)
            return
        w=.155 if i in (43,47,49) else .119 if self.slim else .135
        eye=4 if self.organic or self.robot or i in (3,33,37,40) else 9
        hood=i in (1,5,6,7,31,32,33,34,37,38,40)
        human=i in (6,10,24,26,31,32,34,38,39)
        mask=i in (1,2,4,6,7,8,9,21,22,25,27,28,29,30,34,35,37,40)
        visor=i in (4,5,8,9,21,25,28,40)
        if long:
            self.bar((0,0,1.43),(0,-.01,z),.068,3,.052)
        if hood:
            rows=[]
            for h,r,edge in [(-.208,.167,-.68),(-.13,.167,-.77),(0,.16,-.85),(.105,.154,-.96),
                              (.153,.126,-1.06),(.191,.072,-1.32),(.213,.01,-1.57)]:
                rows.append([(r*cos(a),.011+.205*sin(a),z+h) for a in np.linspace(edge,pi-edge,29)])
            self.rings(rows,10,True,False)
            for side in (0,-1):
                rim=[row[side] for row in rows]
                self.line(rim,.016,0,n=9)
                self.line([(x,y-.015,h) for x,y,h in rim],.003,2,n=6)
            for s in (-1,1):
                self.crest((s*.128,-.098,z+.03),(s*.127,-.124,1.352),.057,10,.045,False)
        if human:
            self.face(z,w,mask)
        elif i in (4,8,9):
            self.orb((0,0,z),(.167,.165,.173),1,20,14)
        else:
            self.form([(z-.163,w*.43,.055,-.055),(z-.137,w*.68,.093,-.043),(z-.068,w*.86,.124,-.023),
                       (z-.011,w,.141,-.009),(z+.067,w,.127),(z+.131,w*.75,.111),(z+.163,.038,.057)],
                      1 if self.robot or i in (3,35,42) else 6 if i==37 else 3,16,not self.robot)
        for s in [-1,1]:
            self.orb((s*w*.987,0,z-.006),(.025,.028,.044),5 if mask else 3,9,6)
            if i in [2,4,8,9,10,21,22,23,24,25,26,27,28,29,30,43,45,48,49]:
                x=s*(w+.016)
                self.bar((x-s*.018,0,z),(x+s*.028,0,z),.055,5,n=14)
                self.bar((x+s*.028,0,z),(x+s*.038,0,z),.038,2,n=12)
                self.block((x,-.029,z+.034),(.027,.019,.021),1)
                if i in (22,29,43,48):
                    self.line([(x,0,z-.012),(x*1.22,-.061,z-.083),(s*.072,-.177,z-.117),(s*.037,-.186,z-.077)],.021,6)
            if self.organic or i in (3,35):
                self.crest((s*w*.69,-.058,z+.017),(s*w*1.57,.078,z+.095),.046,1)
        if i in (4,8,9):
            self.orb((0,-.087,z+.018),(.147,.119,.147),9,24,16)
            self.hoop((0,-.137,z+.018),.139,.014,5,True,28)
            self.hoop((0,-.144,z+.018),.138,.004,2,True,28)
            self.line([(.103*cos(a),-.19,z+.048+.06*sin(a)) for a in np.linspace(.6,2.53,9)],.003,11)
            if i==4:
                for s in (-1,1):
                    self.gem(s*.072,-.165,z-.104,.036,6)
                    self.line([(s*.117,-.059,z+.117),(s*.07,-.104,z+.165),(0,-.113,z+.17)],.027,1)
                    self.gem(s*.157,-.077,z+.086,.011)
                self.block((0,-.19,z-.09),(.032,.018,.044),5)
                for j in range(5):
                    self.block((0,-.207,z-.064-j*.012),(.024,.003,.003),6)
                self.line([(.112*cos(a),-.205,z+.019+.052*sin(a)) for a in np.linspace(.61,2.54,15)],.004,5)
        elif visor:
            self.block((0,-.124,z+.008),(.132,.041,.041),9)
            self.line([(-.112,-.159,z+.014),(0,-.174,z-.009),(.112,-.159,z+.014)],.008,4)
            self.crest((0,-.156,z+.06),(0,-.091,z+.16),.039,2)
        elif not human:
            for s in (-1,1):
                x=s*w*.43
                if i==44:
                    self.orb((s*.078,-.119,z+.012),(.057,.045,.072),9,16,10,s*.52,True)
                    for j in range(4):
                        self.orb((s*(.065+.01*j),-.162,z+.028-.012*j),(.007,.004,.008),4,7,4)
                elif i in (1,2,7,29,45):
                    self.gem(x,-.15,z+.006,.044,4 if i!=2 else 9)
                elif i==37:
                    self.orb((x,-.152,z+.015),(.015,.009,.009),4)
                else:
                    self.orb((x,-.128,z+.011),(.042,.018,.022),6,12,7,s*.16)
                    self.orb((x,-.145,z+.01),(.031,.011,.012),eye if eye==4 else 8,12,7,s*.17)
                    if eye!=4:
                        self.orb((x,-.155,z+.011),(.012,.005,.012),9)
                    self.orb((x-.006,-.16,z+.016),(.004,.002,.003),11,7,4)
                    self.line([(x-s*.038,-.147,z+.035),(x+s*.006,-.137,z+.051),(x+s*.038,-.104,z+.048)],.009,6 if not self.organic else 2,.004)
            if i not in (18,37,44,45,49):
                self.bar((0,-.138,z+.02),(0,-.167,z-.041),.011,3,.018,8)
        if i not in (4,8,9):
            if mask or i in (3,18,44,48):
                self.form([(z-.143,.043,.061,-.081),(z-.09,.082,.061,-.103),(z-.043,.097,.049,-.104)],5 if i!=3 else 2,10,False)
                if i in (1,2,6,7,22,29,48):
                    for s in (-1,1):
                        self.gem(.064*s,-.162,z-.083,.029,4 if i==7 else 6)
                for j in range(5):
                    self.block(((j-2)*.012,-.165,z-.088),(.003,.004,.017-.003*abs(j-2)),6)
            elif not human:
                if i==45:
                    self.crest((0,-.13,z),(0,-.248,z-.089),.05,2)
                if i in (43,47,50):
                    self.orb((0,-.119,z-.061),(.121,.094,.068),3)
                depth=-.211 if i in (43,47,50) else -.153
                self.line([(-.046,depth+.014,z-.085),(0,depth,z-.078),(.046,depth+.014,z-.085)],.005,6)
        self.signature(z)

    def signature(self,z):
        i=self.i
        if i in (3,31):
            for j in range(2):
                self.hoop((0,.151+.012*j,z),.20+.039*j,.007 if j else .011,2 if i!=37 else 1,True,32)
            for j in range(8 if i!=31 else 16):
                a=j*tau/(8 if i!=31 else 16)
                self.bar((.19*cos(a),.15,z+.19*sin(a)),(.296*cos(a),.15,z+.296*sin(a)),.019,2,.001,6,True)
                self.orb((.236*cos(a),.145,z+.236*sin(a)),(.013,)*3,4,7,5)
        if i in (11,12,13,14,15,16,17,18,19,20,41,42,43,44,45,46,47,48,50):
            for s in (-1,1):
                if i in (11,13,15,17,19,46):
                    for j in range(5):
                        self.line([(s*.087,.018,z+.055-j*.021),(s*.161,.02,z+.145-j*.046),
                                   (s*(.211+.016*j),.12,z+.19-.061*j),(s*(.184+.031*j),.27,z+.261-.105*j)],
                                  .017 if i!=19 else .007,1 if j%2 else 3,.003)
                        if i==19:
                            self.orb((s*(.184+.031*j),.27,z+.261-.105*j),(.015,)*3,4)
                if i in (12,16,20,42,45,47):
                    for j in range(6):
                        self.crest((s*(.026+j*.018),-.05,z+.13-j*.022),
                                   (s*(.05+j*.031),.15+.027*j,z+.31-.037*j),.047,1 if j%2 else 2)
                if i in (14,16,41,44,50):
                    self.line([(s*.077,-.012,z+.085),(s*.129,.008,z+.172),(s*.204,.02,z+.208),
                               (s*.212,.035,z+.286),(s*.118,.018,z+.366)],.048 if i==50 else .011 if i in (41,44) else .033,2,.002)
                if i in (13,43,46):
                    for j in range(4):
                        self.crest((s*.102,-.022,z+.07-j*.035),(s*.234,.075,z+.14-j*.07),.028,1,.04)
                if i in (18,41,44,48,50):
                    self.crest((s*.07,-.109,z-.035),(s*.033,-.187,z-.164),.029,2)
        if i in (2,9,22,27,28,29,45):
            self.bar((.112,.11,z-.25),(.191,.102,z+.127),.007,5)
            self.block((.192,.101,z+.127),(.052,.035,.029),5)
            self.gem(.192,.064,z+.125,.02)
        if i in (21,35,42,50):
            self.gem(0,-.133,z+.076,.019)
            for s in [-1,1]:
                self.crest((s*.12,-.041,z+.05),(s*.216,.042,z+.216),.032,2)
        if i==43:
            self.crest((0,-.007,z+.109),(0,.22,z+.253),.079,2)
        if i in (11,13,15,17,19,23,31,39):
            self.group("Veil",(0,.14,1.267))
            for s in (-1,1):
                for j in range(3):
                    self.crest((s*(.088+j*.029),.131,1.363),(s*(.245+j*.095),.192+.041*j,.397+j*.128),.063,1 if j==1 else 10,.132,False)
                    self.line([(s*.13,.159,1.35),(s*(.186+j*.032),.335,1.03),(s*(.25+j*.079),.30,.46+j*.12)],.006,4,.001)
        if i==47:
            self.group("Tail",(0,.09,.91))
            self.line([(0,.103,.926),(0,.303,.774),(.055,.519,.471),(.168,.738,.272),(.271,.99,.218),(.342,1.135,.33)],.142,3,.013,12)
            for j in range(7):
                self.crest((j*.028,.19+j*.095,.956-j*.10),(j*.028,.27+j*.095,1.046-j*.106),.04,1)
        self.group("Chest",(0,0,.913))
        if i in (18,29,41,44,48):
            for k,s in enumerate([-1,1]):
                self.group("Aux"+str(k),(s*.171,.015,1.215))
                self.bar((s*.141,.038,1.214),(s*.367,.065,1.066),.064,3 if i!=29 else 5,.043)
                self.orb((s*.367,.065,1.066),(.052,)*3,2)
                self.bar((s*.367,.065,1.066),(s*.48,-.082,.937),.046,1,.03)
                self.hand(s*.48,-.082,.937,s,3 if i!=29 else 5)
        if i in (14,16):
            for s in (-1,1):
                for j in range(4):
                    tip=(s*(.175+.07*j),.075,1.686-.068*j+.048*sin(j*3.4))
                    self.line([(s*.045,-.15,1.12),(s*.14,-.109,1.30),(s*.23,.02,1.413),tip],.019,1,.005)
                    self.orb(tip,(.035,)*3,4,10,7)
                    self.hoop(tip,.038,.005,2)
        if i in (33,38,46):
            self.group("Palm1",(.232,0,.798))
            self.bar((.246,-.026,.747),(.332,-.10,.747),.014,7)
            self.bar((.332,-.10,.132),(.332,-.10,1.39),.014,2)
            for r in (.088,.059):
                self.hoop((.332,-.1,1.464),r,.007,2)
            self.orb((.332,-.1,1.464),(.034,)*3,4)
        if 31 <= i <= 40:
            self.scholar(z)
        if i in (32,34,36,38):
            self.group("Chest",(0,0,.913))
            for j in range(15):
                a=j*pi/14
                self.orb((.156*cos(a),-.182,1.365-.156*sin(a)),(.014,)*3,4 if j%5==0 else 2,8,5)
        if i in (27,42,47):
            self.group("Chest",(0,0,.913))
            for k in range(4):
                for j in range(7-k):
                    x=(j-(6-k)/2)*.053
                    self.crest((x,-.145,1.35-.066*k),(x,-.182,1.244-.063*k),.035,1 if j%3 else 2,-.018)

    def scholar(self,z):
        i=self.i
        self.group("Chest",(0,0,.913))
        hem=.25 if i in (34,38,40) else .109
        rows=[]
        for height,width,depth in [(hem,.004,-.27),(hem+.15,.115,-.25),(.661,.088,-.20),(.934,.065,-.176)]:
            rows.append([(x*width,depth+.012*x*x,height) for x in (-1,-.5,0,.5,1)])
        self.rings(rows,1,False,False)
        for edge in (0,-1):
            self.line([r[edge] for r in rows],.006,2)
        for j in range(4):
            h=.38+j*.128
            d=-.25+(h-.25)*.108
            self.line([(0,d,h+.056),(.039,d,h),(0,d,h-.056),(-.039,d,h),(0,d,h+.056)],.003,2,n=5)
        for s in (-1,1):
            self.crest((s*.203,.024,1.41),(s*.355,.34,.30 if i in (31,33,39) else .552),.146,0,.085,False)
            self.crest((s*.042,-.19,1.34),(s*.288,.007,1.475 if i!=39 else 1.571),.087,1,-.025)
            self.line([(0,-.195,1.327),(s*.124,-.15,1.372),(s*.266,-.062,1.47)],.008,2)
            if i in (31,33,36):
                self.group("Fore"+str(int(s>0)),(.232*s,0,1.06))
                self.crest((s*.243,.026,1.066),(s*.329,.155,.497),.087,1,.04,False)
                self.group("Chest",(0,0,.913))
            if i in (32,38):
                self.bar((s*.14,-.18,.752),(s*.14,-.176,.959),.029,8,n=12)
                for h in (.78,.923):
                    self.hoop((s*.14,-.18,h),.03,.005,7,False,12)
            if i==36:
                for j in range(3):
                    x=s*(.103+j*.041)
                    self.orb((x,-.15,.845+.045*j),(.029,.025,.036),2 if j%2 else 4)
                    self.bar((x,-.15,.845+.045*j),(x,-.15,.925+.026*j),.009,5)
        if i in (31,38,40):
            self.gem(0,-.193,1.332,.028)
            for j in range(8):
                a=j*pi/4
                r=.086 if j%2==0 else .053
                self.crest((0,-.194,1.332),(r*cos(a),-.197,1.332+r*sin(a)),.012,2)
        if i==35:
            self.form([(1.31,.23,.175),(1.415,.321,.204),(1.474,.143,.115)],2,24,False,flare=.053)
            for j in range(13):
                a=pi+pi*j/12
                self.line([(.128*cos(a),.12*sin(a),1.48),(.316*cos(a),.211*sin(a),1.415+.052*abs(cos(a)))],.006,0)
        if i in (33,38):
            self.group("Palm1",(.232,0,.798))
            self.orb((.332,-.10,1.464),(.064,)*3,9 if i==33 else 1,20,12)
            for sign in (-1,1):
                self.line([(.332+.145*cos(a),-.10+.079*sin(a),1.464+sign*.082*cos(a)) for a in np.linspace(0,tau,25)],.005,2)
        self.group("Head",(0,0,1.483))
        if i in (32,38):
            for s in (-1,1):
                self.gem(s*.053,-.162,z+.01,.038,9)
                self.orb((s*.053,-.18,z+.019),(.02,.003,.006),11)
        if i in (33,39):
            for s in (-1,1):
                height=z if i==33 else 1.32
                span=.265 if i==33 else .454
                self.line([(span*cos(a),.198*sin(a),height+s*.102*cos(a)) for a in np.linspace(0,tau,37)],.005,4,n=6)
        if i in (33,36,37,40):
            self.orb((0,-.092,z),(.125,.079,.155),6 if i in (33,37) else 1,12,8,0,True)
            self.gem(0,-.174,z+.037,.025,4)
        if i in (31,35,36,37,39):
            for s in (-1,1):
                self.crest((0,-.163,z+.02),(s*.126,-.056,z+.162),.019,2)
            self.gem(0,-.145,z+.081,.016)

    def save(self, title):
        i=self.i
        colors=PALETTES[i-1].split()+[IRON,INK,HIDE,PEARL,"152736",PALETTES[i-1].split()[0],"e8ffff"]
        if i==7:
            colors[5:8]=["484454","242433","554438"]
            colors[11]="ba78cc"
        design=_resolve_design(i)
        if design is not None:
            if hasattr(design,"PALETTE"):
                colors[:5]=design.PALETTE.split()
            if hasattr(design,"FINISH"):
                colors[5:5+len(design.FINISH)]=design.FINISH
            if hasattr(design,"TILE_OVERRIDES"):
                for k,v in design.TILE_OVERRIDES.items():
                    colors[int(k)]=v
        try:
            import voyager_pbr
            mats=voyager_pbr.make_pbr_materials(colors,i,design=design)
        except ModuleNotFoundError:
            voyager_pbr=None
            mats=make_materials(colors,i)
        root=bpy.data.objects.new("Voyager%02d"%i,None)
        root["traveller"]=title
        bpy.context.collection.objects.link(root)
        extension=self.groups.pop("PaidOut",None)
        for group, parts in self.groups.items():
            vertices, faces, uv, indices, smooth = [], [], [], [], []
            for points, polys, coords, tile, soft in parts:
                start=len(vertices)
                vertices.extend(points)
                faces.extend(tuple(start+k for k in f) for f in polys)
                uv.extend([((tile%4 + .035+.93*u)/4,(tile//4 + .035+.93*v)/3) for u,v in coords])
                indices.extend([2 if i==7 and tile==11 else int(tile==4)]*len(polys))
                smooth.extend([soft]*len(polys))
            mesh=bpy.data.meshes.new(group)
            mesh.from_pydata(vertices, [], faces)
            mesh.uv_layers.new(name="Handpaint")
            mesh.uv_layers.active.data.foreach_set("uv",np.asarray(uv,dtype="f4").ravel())
            for mat in mats:mesh.materials.append(mat)
            mesh.polygons.foreach_set("material_index",np.asarray(indices,dtype="i4"))
            mesh.polygons.foreach_set("use_smooth",np.asarray(smooth,dtype=bool))
            mesh.update()
            obj=bpy.data.objects.new(group,mesh)
            bpy.context.collection.objects.link(obj)
            obj.parent=root
            obj.location=self.pivots[group]
            if group=="Lifeline" and extension is not None:
                obj.shape_key_add(name="Basis")
                paid=obj.shape_key_add(name="PaidOut",from_mix=False)
                points=np.asarray([p for part in extension for p in part[0]],dtype="f4")
                assert points.shape==(len(vertices),3)
                paid.data.foreach_set("co",points.ravel())
            elif group.startswith("Tendril") and design is not None and hasattr(design,"wave_keys"):
                design.wave_keys(obj,vertices,int(group[-1]))
            elif design is not None and hasattr(design,"cloth_keys") and group in ("Cape","Cloak","Veil","Sash","Flap0","Flap1","Hood"):
                design.cloth_keys(obj,vertices,group)
            elif voyager_pbr is not None and group in ("Cape","Cloak","Veil","Sash","Flap0","Flap1"):
                voyager_pbr.add_cloth_shape_keys(obj,vertices,group)
        if design is not None and hasattr(design,"post_build"):
            design.post_build(root,self)
        dst=Path("exports")/f"v{i:02d}"
        bpy.ops.wm.save_as_mainfile(filepath=str(dst.with_suffix(".blend").resolve()),compress=True)
        if bpy.ops.export_scene.gltf(filepath=str(dst.with_suffix(".glb").resolve()),export_format="GLB",export_extras=True,export_animations=False) != {"FINISHED"}:
            raise RuntimeError(title)
        print("VOYAGER",i,title,len(self.groups),"groups",flush=True)


if __name__ == "__main__":
    names=json.loads(Path("names.json").read_text(encoding="utf-8-sig"))
    assert len(names)==len(PALETTES)==50
    Path("exports").mkdir(exist_ok=True)
    args=sys.argv[sys.argv.index("--")+1:]
    for number in (map(int,args) if args else range(1,51)):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.context.preferences.filepaths.save_version=0
        actor=Sculpt(number)
        design=_resolve_design(number)
        if design is not None:
            design.build(actor)
        else:
            actor.torso()
            actor.limbs()
            actor.head()
        actor.save(names[number-1])
