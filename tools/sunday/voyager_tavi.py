"""Tavi Korr: a sealed crossing suit and a spare line for the next pilot."""
from math import cos, sin, pi, tau

from mathutils import Vector
import numpy as np

PALETTE = "594638 c6b9a1 b18850 f26b48 70dceb"
FINISH = ["777c80", "292c31", "78503b", "ede0c2", "091923"]
HOOK = (.145, -.232, .982)


def build(s):
    s.form([(.78,.09,.081),(.834,.158,.12),(.923,.186,.135),(.99,.17,.134)],0,36)
    s.form([(.957,.168,.134),(1.034,.16,.138),(1.057,.17,.14),(1.072,.159,.135),
            (1.141,.176,.151),(1.246,.203,.16),(1.32,.21,.148),(1.389,.2,.123),
            (1.44,.142,.095)],1,48)
    s.block((0,.153,1.247),(.157,.076,.22),0,.34)
    s.block((0,.226,1.246),(.128,.014,.175),7,.28)
    for h in (1.13,1.33):
        s.block((0,.241,h),(.139,.009,.019),6)
        s.block((.085,.25,h),(.025,.005,.017),5)
    s.bar((.164,.178,1.25),(.164,.178,1.493),.019,6,n=16)
    s.bar((.164,.178,1.493),(.177,.182,1.712),.004,5,n=10)
    s.orb((.177,.182,1.712),(.006,.006,.012),6)
    for side in (-1,1):
        path=[(-side*.156,-.084,1.033),(-side*.093,-.143,1.123),(0,-.171-.011*side,1.205),
              (side*.108,-.138,1.322),(side*.163,-.084,1.404),(side*.164,.052,1.431),
              (side*.133,.184,1.397)]
        strap=[]
        for x,y,h in path:
            strap.append([(x+u*.023,y-.009*v,h-u*.019*side) for u,v in
                          ((-1,-.6),(-.87,-1),(.87,-1),(1,-.6),(1,.6),(.87,1),(-.87,1),(-1,.6))])
        s.rings(strap,7)
        for j in (5,6):
            s.line([r[j] for r in strap],.0018,0,n=6)
        s.block((side*.11,-.143,1.323),(.043,.016,.041),6,.35)
        s.block((side*.11,-.159,1.323),(.034,.007,.03),5)
        s.gem(side*.11,-.168,1.323,.013,6)
        s.line([(side*.151,-.075,1.038),(side*.184,-.083,1.235),
                (side*.199,-.046,1.361)],.004,0)
    # Padded outer gaiter around the rigid inner locking rings.
    s.form([(1.351,.197,.137),(1.407,.148,.131),(1.465,.123,.117),
            (1.509,.125,.119),(1.548,.127,.118)],0,40,flare=.012)
    for j in range(3):
        rows=[]
        for t in (0.,.12,.45,.81,1.):
            ring=[]
            for a in np.linspace(0,tau,65):
                r=.177-.012*j+.009*sin(pi*t)+.005*sin(5*a+.7*j)
                h=1.379+.032*j+.043*t+.017*sin(a)+.007*cos(2*a+.5*j)
                ring.append((r*cos(a),r*sin(a),h))
            rows.append(ring)
        s.rings(rows,7 if j==1 else 0,True,False)
        s.line(rows[0],.0025,6,n=6)
    for h,r,tile in ((1.478,.155,6),(1.499,.158,5),(1.519,.15,6)):
        s.form([(h,r,.97*r),(h+.016,r,.97*r),(h+.026,r-.008,r-.01)],tile,48)
    s.form([(.936,.195,.151),(1.012,.184,.154)],7,36)
    s.block((0,-.153,.972),(.054,.016,.031),5)
    s.block((0,-.17,.972),(.039,.007,.02),6)
    s.block((-.111,-.131,.973),(.052,.041,.067),7)
    s.block((-.111,-.17,1.),(.054,.007,.025),0)
    s.block((-.111,-.18,.976),(.011,.005,.018),5)
    climbing_kit(s)
    s.pressure_limbs()
    for k,side in enumerate((-1,1)):
        x=side*.232
        s.group("Upper"+str(k),(x,0,1.358))
        rows=[]
        for t in np.linspace(0,1,19):
            row=[]
            for a in np.linspace(0,tau,36,endpoint=False):
                r=.115*(1.-.91*t**4)
                row.append((x+r*cos(a),1.085*r*sin(a),1.327+.137*t-.079*max(0.,side*cos(a))*(1-t)))
            rows.append(row)
        s.rings(rows,5)
        s.line(rows[0]+rows[0][:1],.006,6,n=8)
        for h in (1.27,1.246):
            s.line([(x+side*.062,-.052,h),(x+side*.083,0,h-.024),
                    (x+side*.064,.055,h)],.006,7,n=8)
        for h in (1.082,1.104,1.126):
            s.form([(h,.076,.083),(h+.01,.079,.084),(h+.019,.073,.08)],0,28,x=x)
        s.group("Fore"+str(k),(x,0,1.06))
        s.orb((x,0,1.059),(.069,.078,.073),1,22,14)
        for h,r in ((.79,.056),(.818,.061),(.969,.08),(.997,.078)):
            s.form([(h,r,r+.005),(h+.024,r+.003,r+.006)],7 if h>.8 else 6,26,x=x)
        if k:
            s.block((x,-.078,.902),(.038,.022,.071),6)
            s.block((x,-.10,.902),(.03,.004,.061),5)
            s.block((x,-.105,.902),(.024,.003,.052),9)
            for j in range(6):
                s.block((x,-.109,.869+.013*j),(.017,.001,.004),4 if j<4 else 5)
        s.group("Palm"+str(k),(x,0,.798))
        s.field_glove(k,x,side)
    helmet(s)


def climbing_kit(s):
    s.line([(-.11,-.167,.934),(-.112,-.197,.881),(-.144,-.195,.841),
            (-.181,-.184,.861),(-.157,-.171,.93),(-.11,-.167,.934)],.008,5,n=12)
    s.bar((-.154,-.173,.921),(-.176,-.183,.875),.011,2,n=14)
    s.bar((.171,-.102,.965),(.171,-.167,.965),.071,6,n=36)
    for r in (.024,.035,.046,.057):
        s.hoop((.171,-.17,.965),r,.006,3,n=36)
    s.gem(.171,-.174,.965,.018,5)
    s.block((.145,-.194,.984),(.033,.025,.02),7)
    s.block((.145,-.217,.987),(.022,.01,.014),5)
    s.group("Snap",HOOK)
    x,y,h=HOOK
    s.line([(x-.035,y,h+.084),(x-.034,y,h+.114),(x-.022,y,h+.13),
            (x+.009,y,h+.134),(x+.028,y,h+.119),(x+.036,y,h+.092),
            (x+.024,y,h+.025),(x+.016,y,h+.009),(x,y,h),
            (x-.02,y,h+.005),(x-.031,y,h+.032)],.009,2,n=14)
    s.bar((x-.031,y,h+.032),(x-.035,y,h+.094),.008,5,n=14)
    s.bar((x-.032,y,h+.041),(x-.033,y,h+.066),.011,6,n=14)
    s.block((x,y,h-.006),(.023,.013,.024),3)
    s.block((x,y-.014,h-.01),(.021,.002,.005),8)
    # The stowed and paid-out centre lines use identical ring topology.
    s.group("Lifeline",(0,0,.913))
    for paid in (False,True):
        start=Vector((.204,-.166,.923))
        end=Vector(HOOK)+Vector((0,0,-.022))
        a=Vector((.255,-.268,.566))
        b=Vector((.119,-.281,.56))
        if paid:
            end+=Vector((-.109,-.251,.251))
            a=Vector((.244,-.244,.65))
            b=Vector((.078,-.429,.872))
        path=[(1-t)**3*start+3*t*(1-t)**2*a+3*t*t*(1-t)*b+t**3*end
              for t in np.linspace(0,1,97)]
        s.line(path,.009,8,n=12)
        for j in range(3):
            braid=[p+Vector((.008*cos(k*.82+j*tau/3),.008*sin(k*.82+j*tau/3),0))
                   for k,p in enumerate(path)]
            s.line(braid,.0026,1 if j else 7,n=5)
        if not paid:
            s.group("PaidOut",(0,0,.913))
    s.group("Chest",(0,0,.913))


def helmet(s):
    s.group("Head",(0,0,1.483))
    z=1.628
    s.form([(1.469,.103,.108),(1.495,.132,.143),(1.54,.148,.151),
            (1.626,.154,.16),(1.706,.144,.153),(1.762,.11,.116),
            (1.792,.067,.074),(1.806,.006,.006)],1,48)
    s.form([(1.478,.124,.121),(1.507,.144,.147),(1.528,.145,.145)],6,44)
    for x in (-.066,-.037,.037,.066):
        s.line([(x,-.132,1.722),(x,-.097,1.771-abs(x)*.18),(x,0,1.804-abs(x)*.125),
                (x,.078,1.788-abs(x)*.15),(x,.148,1.674)],.004,5,n=8)
    for side in (-1,1):
        s.bar((side*.121,0,z),(side*.161,0,z),.073,6,n=28)
        s.bar((side*.159,0,z),(side*.166,0,z),.057,5,n=24)
        s.bar((side*.166,0,z),(side*.17,0,z),.044,1,n=24)
        s.line([(side*.135,-.052,1.632),(side*.127,-.086,1.563),
                (side*.067,-.145,1.521),(0,-.164,1.507)],.015,5,n=12)
    rows=[]
    for t in np.linspace(0,1,28):
        r=.003+.997*sin(t*pi*.5)
        rows.append([(.125*r*cos(a)*(1+.13*r*sin(a)),-.133-.067*cos(t*pi*.5)+.039*r*r*cos(a)**2,
                      z+.009+.115*r*sin(a)) for a in np.linspace(0,tau,65)])
    s.rings(rows[::-1],9,True,False)
    for r,tile in ((1.,6),(.959,5)):
        path=[(.125*r*cos(a)*(1+.13*r*sin(a)),-.133-.067*(1-r*r)**.5+.039*r*r*cos(a)**2,
               z+.009+.115*r*sin(a)) for a in np.linspace(0,tau,65)]
        s.line(path,.013 if tile==6 else .004,tile,n=10)
    s.line([rows[13][i] for i in range(13,26)],.0024,5,.0006,n=6)
    s.block((0,-.156,1.527),(.046,.023,.026),6,.41)
    for j in range(3):
        s.block((0,-.181,1.517+.01*j),(.029,.002,.002),5)
