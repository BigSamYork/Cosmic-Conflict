"""Graphite void sentry and the eight independent arms inside his helmet."""
from math import cos, sin, tau

import numpy as np
import voyager_mouth

PALETTE = "28333e 43515e 829199 ad5444 69c3cd"
FINISH = ["697984","21202b","586573","dfbc88","101421","713046","ed9c74"]
Z = 1.636


def wave_keys(obj, vertices, index):
    # Quadrature bends carry the suckers with the skin. Leave roots rigid
    # until the arm is clear of the socket.
    obj.shape_key_add(name="Basis")
    rest = np.asarray(vertices, dtype="f4")
    t = np.clip((-rest[:,1]-.09)/.165,0,1)
    angle = tau*(index+.5)/8
    for phase, label in ((0,"Wave"),(tau/4,"Curl")):
        key = obj.shape_key_add(name=label,from_mix=False)
        key.slider_min = -1.
        along = .032*t**1.4*np.sin(5.*t+phase)
        across = .027*t**1.6*np.cos(4.*t+phase)
        bend = np.column_stack((along*cos(angle)-across*sin(angle),
                                .018*t*t*np.cos(3.*t+phase),
                                along*sin(angle)+across*cos(angle)))
        key.data.foreach_set("co",(rest+bend).astype("f4").ravel())


def helmet(s):
    s.group("Head",(0,0,1.483))
    shell=[]
    for y,w,h in ((.155,.022,.03),(.12,.108,.123),(.044,.15,.161),(-.045,.149,.166),
                  (-.099,.137,.137),(-.131,.128,.12),(-.136,.112,.104),(-.069,.11,.102)):
        shell.append([(w*cos(a),y,Z+h*sin(a)) for a in np.linspace(0,tau,41)])
    s.rings(shell,1,True,False)
    s.bar((0,.13,Z),(0,-.071,Z),.115,6,n=36)
    s.line(shell[5],.007,2,n=9)
    s.line(shell[6],.006,6,n=8)
    for side in (-1,1):
        x=side*.146
        s.bar((x*.86,0,Z),(x,0,Z),.067,6,n=20)
        s.bar((x,0,Z),(x*1.1,0,Z),.051,5,n=16)
        s.line([(x,.015,Z+.027),(x*.91,-.052,Z+.074),
                (x*.61,-.068,Z+.13),(x*.43,.001,Z+.149),
                (x*.52,.106,Z+.101)],.011,0,n=9)
        s.line([(x*.94,-.036,Z-.032),(x*.79,-.074,Z-.095),
                (x*.37,-.114,Z-.126),(0,-.132,Z-.125)],.017,5,n=12)
    s.group("Visor",(0,0,Z))
    def pane(x,h):
        return (x,-(.207**2-x*x-h*h)**.5,Z+h)
    glass=[]
    for r in np.linspace(1,.001,26):
        glass.append([pane(.135*r*cos(a),.127*r*sin(a)) for a in np.linspace(0,tau,65)])
    s.rings(glass,9,True,False)
    s.line(glass[0],.009,5,n=10)
    for side in (-1,1):
        s.line([(side*.134,-.158,Z),(side*.164,-.121,Z),(side*.169,0,Z)],.013,1,n=10)
        s.bar((side*.157,0,Z),(side*.186,0,Z),.034,2,n=12)
        s.bar((side*.186,0,Z),(side*.19,0,Z),.024,0,n=10)
    for bottom,top,tile in ((-.111,-.015,1),(.01,.116,1),(-.013,.007,6)):
        rows=[]
        for t in np.linspace(0,1,12):
            row=[]
            for u in np.linspace(-1,1,41):
                x=.129*u
                h=(bottom+(top-bottom)*t)*(1.-u*u*.98)**.5+.018*abs(u)-.009
                _,y,z=pane(x,h)
                row.append((x,y-.003,z))
            rows.append(row)
        s.rings(rows,tile,True,False)
    s.line([(x,pane(x,.017*abs(x/.122)-.01)[1]-.009,Z+.017*abs(x/.122)-.01)
            for x in np.linspace(-.122,.122,41)],.004,4,n=8)
    voyager_mouth.build(s)


def build(s):
    s.form([(.792,.133,.107),(.88,.185,.139),(.973,.174,.14),
            (1.092,.156,.13),(1.22,.203,.149),(1.355,.224,.142),
            (1.457,.135,.101),(1.533,.106,.094)],6,36)
    s.block((0,.149,1.249),(.15,.071,.192),0)
    for h in (1.16,1.232,1.304):
        s.block((0,.219,h),(.127,.014,.024),1)
    for i in range(4):
        h=1.024+.062*i
        s.form([(h,.162+.009*i,.134),(h+.025,.178+.008*i,.148),
                (h+.084,.164+.01*i,.136)],1 if i%2 else 0,14,False,flare=.035)
    for h in (1.424,1.453,1.482):
        s.form([(h,.145,.136),(h+.028,.139,.128)],1 if h!=1.453 else 6,28)
    for side in (-1,1):
        rows=[]
        for h,w,d in ((1.199,.147,.151),(1.222,.196,.186),(1.331,.213,.17),(1.406,.15,.111)):
            rows.append([(side*(.006+w*t),-d+.065*t*t,h+.061*t)
                        for t in np.linspace(0,1,17)])
        if side<0:
            rows=[r[::-1] for r in rows]
        s.rings(rows,1,False,False)
        s.line(rows[1],.006,5)
        s.line([(side*.041,-.17,1.292),(side*.134,-.143,1.332)],.004,4)
        s.block((side*.132,-.102,.955),(.058,.051,.071),0)
        s.block((side*.132,-.152,.972),(.043,.009,.031),5)
    s.form([(.92,.186,.155),(.99,.19,.156)],0,20)
    s.block((0,-.161,.957),(.059,.018,.038),5)
    s.block((0,-.179,.957),(.042,.004,.026),6)
    s.pressure_limbs()
    for k,side in enumerate((-1,1)):
        x=side*.232
        s.group("Upper"+str(k),(x,0,1.358))
        s.form([(1.275,.101,.11),(1.304,.118,.12),(1.398,.108,.115),
                (1.457,.055,.06)],1,12,False,x=x,flare=.018)
        s.bar((x+side*.09,0,1.357),(x+side*.12,0,1.357),.051,0,n=12)
        s.line([(x,-.11,1.335),(x+side*.068,-.089,1.36)],.003,4)
        s.group("Fore"+str(k),(x,0,1.06))
        s.form([(.786,.054,.06),(.844,.063,.07),(.955,.083,.09),(1.002,.082,.091)],0,14,False,x=x)
        s.block((x,-.078,.924),(.048,.017,.087),5,.42)
        s.block((x,-.096,.924),(.005,.002,.057),4)
        s.group("Palm"+str(k),(x,0,.798))
        s.field_glove(k,x,side)
    helmet(s)
