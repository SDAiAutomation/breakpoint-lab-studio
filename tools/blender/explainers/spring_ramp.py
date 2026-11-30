"""Explainer 03 (kit system module): a compressed spring launches a crate up the ramp of Explainer 01.

The ramp of episode 01 (30 degrees, grey plank, logo on its front face), raised on two legs. At the bottom a stop plate and a
coil spring; the crate sits against it, the spring compressed. From frame 0 the spring extends and launches the crate
(yellow, the launcher, cheers behind the stop); the crate then climbs, slowing down at a constant rate (slowed-down motion)
and reaches its highest point at the end of the clip. On the way up:
  blue   = N, squeezed between the plank and the crate, rides with it
  red    = friction f, stands in front of the crate (up the slope) and pushes it back down: against the motion
  green  = mg, hangs under the plank from a little trolley on the crate's vertical
The camera follows the crate slowly (60 % of its move), so the characters stay as big as in episode 01.

    blender -b -P tools/blender/explainers/spring_ramp.py -- --out work/stills --keys f000,f030,f090,f200,f330 --samples 64
"""
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import explainer_kit as K_                       # noqa: E402

FPS, NPOSE = 30, 360
Z, XA = K_.Z, K_.XA
TH = math.radians(30)
U = Vector((math.cos(TH), 0, math.sin(TH)))      # up the slope
NN = Vector((-math.sin(TH), 0, math.cos(TH)))    # out of the slope
ZC = 2.40                                        # plank centre height (raised: green has room below)
PT, PL = 0.28, 6.0                               # plank thickness, length (s from -3.4 to 2.6)
S_MID = -0.4                                     # plank centre along s
CRATE, BLUE_T = 0.78, 0.32
STOP_S = -2.75                                   # stop plate (the spring's fixed end)
L0, LC = 1.00, 0.55                              # spring length free / compressed
S0 = STOP_S + LC + CRATE / 2                     # crate centre at frame 0 (spring compressed)
S1 = STOP_S + L0 + CRATE / 2                     # crate centre when it leaves the spring
T_LAUNCH, T_END = 1.6, 12.0
V1 = (S1 - S0) * math.pi / (2 * T_LAUNCH)        # speed when it leaves the spring (screen m/s, slowed)
DEC = V1 / (T_END - T_LAUNCH)                    # constant deceleration up to the top at the last frame
CAM_K = 300                                      # screen px per metre
CAMERA = dict(z=1.8, d=3200 / CAM_K, lens=60)
PLINTH = False                                   # the logo is on the plank's front face, as in episode 01
S = {}


def on_plank(s, h=0.0):
    return Vector((0, 0, ZC)) + U * s + NN * (PT / 2 + h)


def crate_s(k):
    t = k / FPS
    if t < T_LAUNCH:
        return S0 + (S1 - S0) * math.sin(math.pi / 2 * t / T_LAUNCH)
    tt = t - T_LAUNCH
    return S1 + V1 * tt - 0.5 * DEC * tt * tt


def crate_c(k):
    return on_plank(crate_s(k), BLUE_T + CRATE / 2)


def anchors(k):
    c = crate_c(k)
    return {"c": c, "b": c - NN * (CRATE / 2)}       # b: middle of the crate's bottom face (where friction acts)


def camera_at(k):
    """follows the crate (75 % of its move), crate centre near x 560 and y 840 (green's feet above the app caption)"""
    c = crate_c(k)
    c0 = crate_c(0)
    x = c0.x + (c.x - c0.x) * 0.75 - 0.07
    z = c0.z + (c.z - c0.z) * 0.92 - (960 - 860) / CAM_K      # vertical: follows closely (N's tip stays below the text band)
    return {"x": x, "z": z}


def build(K):
    m = K.mats
    mid = Vector((0, 0, ZC)) + U * S_MID
    grey = K.X.mat("Plank", **{"Base Color": (0.55, 0.56, 0.58, 1), "Roughness": 0.55})
    o = K.box(mid, (PL, 1.1, PT), grey, bevel=0.02)
    o.rotation_euler = (0, -TH, 0)
    # two legs to the floor, behind the green's path
    for s in (-2.9, 2.1):
        top = on_plank(s, -PT)
        K.box((top.x, 0.38, top.z / 2), (0.10, 0.10, top.z), m["frame"], bevel=0.01)
    # the logo on the plank's front face, upper half, mid-travel (always in frame)
    lg = K.logo(-0.553, 0, 0.17)
    lg.location = on_plank(-0.45, -PT / 2 + 0.03) + Vector((0, -0.553, 0))
    lg.rotation_euler = (Matrix.Rotation(-TH, 4, 'Y') @ Matrix.Rotation(math.pi / 2, 4, 'X')).to_euler()
    # stop plate at the bottom
    sp = on_plank(STOP_S - 0.04, 0.45)
    p = K.box(sp, (0.08, 0.70, 0.90), m["frame"], bevel=0.01)
    p.rotation_euler = (0, -TH, 0)
    S["wood"] = m["wood"]


def spring(K, a, b, r=0.15, turns=9, wire=0.025):
    """a coil from a to b (along the slope), drawn as short wire segments"""
    m = K.mats
    ax = (b - a)
    L = ax.length
    ax.normalize()
    side = Vector((0, 1, 0))
    up = ax.cross(side).normalized()
    n = turns * 16
    pts = [a + ax * (L * i / n) + (up * math.cos(2 * math.pi * turns * i / n) + side * math.sin(2 * math.pi * turns * i / n)) * r
           for i in range(n + 1)]
    for p0, p1 in zip(pts, pts[1:]):
        K.seg(p0, p1, wire, m["yellow"], caps=False)


def pose(K, k):
    m, X = K.mats, K.X
    t = k / FPS
    s = crate_s(k)
    c = crate_c(k)
    # the crate (wood, braces on its front face)
    o = K.box(c, (CRATE, CRATE, CRATE), m["wood"], bevel=0.015)
    o.rotation_euler = (0, -TH, 0)
    fy = -CRATE / 2 - 0.02
    for a, b in (((-1, -1), (1, -1)), ((-1, 1), (1, 1)), ((-1, -1), (-1, 1)), ((1, -1), (1, 1)), ((-1, -1), (1, 1)), ((-1, 1), (1, -1))):
        pa = c + U * a[0] * CRATE * 0.44 + NN * a[1] * CRATE * 0.44 + Vector((0, fy, 0))
        pb = c + U * b[0] * CRATE * 0.44 + NN * b[1] * CRATE * 0.44 + Vector((0, fy, 0))
        v = pb - pa
        bo = K.box((pa + pb) / 2, (0.075, 0.03, v.length), m["wood"])
        bo.rotation_euler = v.to_track_quat('Z', 'Y').to_euler()
    # the spring: from the stop to the crate's back face while in contact, then free (length L0)
    back = s - CRATE / 2
    end = min(back, STOP_S + L0)
    h = BLUE_T + CRATE / 2
    spring(K, on_plank(STOP_S, h) + Vector((0, 0, 0)), on_plank(end, h))
    pl = K.box(on_plank(end, h), (0.05, 0.36, 0.36), m["alu"], bevel=0.008)
    pl.rotation_euler = (0, -TH, 0)
    # blue: squeezed between the plank and the crate, rides with it
    bc = on_plank(s, BLUE_T / 2)
    X.capsule(bc, U, 0.50, BLUE_T / 2, m["blue"])
    for sg in (-0.30, 0.30):
        hand = bc + U * sg * 1.05 + NN * (BLUE_T / 2 - 0.02) + Vector((0, -0.17, 0))
        X.seg(bc + U * sg * 0.8 + Vector((0, -0.08, 0)), hand, 0.04, m["blue"])
        X.ball(hand, 0.06, m["blue"], scale=(1.3, 1.3, 0.6))
    X.face(bc, NN, Vector((0, -1, 0)), U, BLUE_T / 2, "tired", m, lid=m["blue"])
    # red (friction): stands IN FRONT of the crate, up the slope, and pushes it back down with both hands while its feet
    # slide backwards: its force points down the slope, against the motion (no way to read it as helping)
    wob = 0.03 * math.sin(2 * math.pi * t / 0.7)
    grip = c + U * (CRATE / 2 + 0.03) - NN * 0.06
    feet = (on_plank(s + CRATE / 2 + 0.70 + wob) + Vector((0, -0.13, 0)), on_plank(s + CRATE / 2 + 0.56 - wob) + Vector((0, 0.11, 0)))
    lean = (NN - U * 0.65).normalized()
    K.char("red", feet, lean, (grip + Vector((0, -0.15, 0)) + NN * 0.04, grip + Vector((0, 0.13, 0)) - NN * 0.06), "strain", m,
           height=0.36, r=0.19, gaze=1.0)
    # green: hangs under the plank from a trolley on the crate's vertical
    under = Vector((c.x, -0.20, ZC + math.tan(TH) * c.x - PT / 2 / math.cos(TH)))
    tr = K.box(under - Vector((0, 0, 0.04)), (0.20, 0.10, 0.08), m["frame"], bevel=0.01)
    tr.rotation_euler = (0, -TH, 0)
    hook = under - Vector((0, 0, 0.10))
    K.seg(under - Vector((0, 0, 0.06)), hook, 0.02, m["alu"])
    K.hanging_green(hook, 0.15, 0.26, "worried", sway_deg=5 * math.sin(2 * math.pi * t / 1.5))
    # yellow: the launcher behind the stop, cheering (arms up) once the crate is gone
    cheer = min(1.0, t / 0.8)
    base = on_plank(STOP_S - 0.55)
    hand_z = 0.62 + 0.55 * cheer
    K.char("yellow", (base + Vector((-0.10, -0.12, 0)), base + Vector((0.12, 0.12, 0))), (Z + U * 0.15).normalized(),
           (base + Vector((-0.30, -0.10, hand_z)), base + Vector((0.32, -0.10, hand_z + 0.05))),
           "happy" if cheer > 0.5 else "angry", m, height=0.44, r=0.21)


def extra(K):
    return {}


if __name__ == "__main__" and "--" in sys.argv:
    K_.main(sys.modules[__name__])
