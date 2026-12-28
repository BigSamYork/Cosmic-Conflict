"""Sol's continuous tapered trunk. Metres in the Blender head frame (Z up)."""
from math import pi

import numpy as np

FPS = 24
COUNTS = {"C1": 96, "C2": 72}
BASE = np.array([0., -.228, 1.104])
LENGTH = .747


def ease(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t*t*(3 - 2*t)


def pose(shot, t, rings=97):
    """Integrate the tangent rather than translating independent rings or a screen patch."""
    if shot not in COUNTS:
        raise ValueError(shot)
    u = np.linspace(0., 1., rings)
    s = (u[1:] + u[:-1]) * .5
    free = ease(.12, .76, s)
    distal = ease(.47, 1.06, s)
    if shot == "C1":
        # Sol draws back on the memory of his mother, then lets the curl go.
        clock = t - .69*(1-s)
        lift = ease(.18, 1.16, clock) - ease(1.61, 2.76, clock)
        reach = ease(1.8, 2.98, t) - ease(3., 4.7, t)
        sweep = -.65 - .30*lift + .78*reach
        turn = .50 + 1.86*lift
    else:
        # Tip leads the question. Open across the receipt, pause, then hook back.
        clock = t - .51*(1-s)
        lift = ease(.63, 1.51, clock) - ease(1.91, 2.92, clock)
        reach = ease(-.22, .68, t) - ease(.79, 1.98, t)
        sweep = -.35 + 1.28*ease(-.14, 1.33, clock) - .62*ease(1.79, 3.25, clock)
        turn = .65 + 1.74*lift
    swing = free*(sweep + .073*np.sin(3.25*t-3.5*s))
    pitch = .43 + .27*free + distal*turn - .16*free*reach
    pitch += .047*free*np.sin(4.2*t-4.6*s)
    length = LENGTH/(rings-1)*(1 + .038*reach*free)
    tangents = np.stack((np.sin(pitch)*np.sin(swing), -np.sin(pitch)*np.cos(swing),
                         -np.cos(pitch)), axis=1)
    path = np.vstack((BASE, BASE+np.cumsum(tangents*length[:,None],axis=0)))
    axis = np.gradient(path,axis=0)
    axis /= np.linalg.norm(axis,axis=1)[:,None]
    # Parallel transport prevents flips as the tip curls back through vertical.
    right = np.empty_like(path)
    prev = np.array([1.,0.,0.])
    for i,normal in enumerate(axis):
        v = prev - normal*np.dot(normal,prev)
        prev = right[i] = v/np.linalg.norm(v)
    front = np.cross(axis,right)
    twist = .31*ease(.35,1.,u)*np.sin(t*2.5-2*u)
    cs, sn = np.cos(twist)[:,None],np.sin(twist)[:,None]
    right,front = cs*right+sn*front,cs*front-sn*right
    radius=(.111-.065*ease(.02,1.,u)) / np.sqrt(1+.038*reach*ease(.12,.76,u))
    return path,axis,right,front,radius


def surface(shot, t, rings=97, sides=32):
    path,axis,right,front,radius=pose(shot,t,rings)
    a=np.arange(sides)*2*pi/sides
    u=np.linspace(0,1,rings)
    rim=right[:,None,:]*np.cos(a)[None,:,None]+front[:,None,:]*np.sin(a)[None,:,None]
    # Skin folds are integral to the tube, opening on the outside of a bend.
    folds=.031*np.cos(2*pi*20*u[:,None]+.40*np.sin(a))*(.82+.18*np.sin(a))
    r=radius[:,None]*(1+folds)
    body=path[:,None,:]+rim*r[:,:,None]
    tip=path[-1];n=axis[-1];w=radius[-1]
    # A continuous rolled lip, recessed nose and two small opposing fingers.
    pad=(.5+.5*np.cos(a*2))**3
    cap=[tip+rim[-1]*w*scale+n*w*(offset+pad*extra)[:,None]
         for scale,offset,extra in [(1.02,.23,.08),(.93,.44,.36),(.70,.52,.34),
                                    (.50,.28,.14),(.36,.05,.02),(.012,-.23,0)]]
    return np.vstack([body,cap])


def quads(rings=97,sides=32):
    return [(i*sides+j,i*sides+(j+1)%sides,(i+1)*sides+(j+1)%sides,(i+1)*sides+j)
            for i in range(rings+5) for j in range(sides)]
