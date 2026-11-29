"""Explainer 03 (kit system module): forces on a crate in an elevator.

An open lift cabin rides up a shaft. A crate stands on blue (the normal force N, squeezed between the floor and the crate)
and green hangs under the floor (the weight mg). The cabin speeds up, runs at constant speed, then slows down (still going
up): blue is squeezed harder while the acceleration points up (N > mg) and relaxes while it points down (N < mg).
The motion and blue's squeeze come from the same numbers as the arrows (PHASES below = physics.phases in the config).

    blender -b -P tools/blender/explainers/elevator.py -- --out work/stills --keys f000,f060,f150,f240,f330 --samples 64
"""
import math
import os
import sys

from mathutils import Vector

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import explainer_kit as K_                       # noqa: E402

FPS, NPOSE = 30, 360
Z, XA = K_.Z, K_.XA
CAMERA = dict(z=1.857, d=12.85, lens=60, push=0.04, push_z=1.95)
PLINTH = dict(w=1.6, d=0.5, h=0.30, y=0.75, logo=0.13)

# physics (same numbers as the config): g = 1, a = +-g/4 -> N = 1.25 mg, mg, 0.75 mg
A_REL = 0.25
PHASES = [(0.0, 3.5, +A_REL), (3.5, 6.5, 0.0), (6.5, 10.0, -A_REL), (10.0, 12.0, 0.0)]
# the cabin's motion (slowed down; the same shape of acceleration)
V0 = 0.010                                       # m/s at frame 0: it moves from the first image
ACC = 0.0189                                     # m/s^2 on screen (travel ~0.55 m in 12 s)
ZF0 = 1.21                                       # cabin floor top at frame 0
RAIL_X, ZT = 0.80, 3.30                          # shaft rails, top beam
CAB_W, CAB_D, CAB_H = 1.24, 0.72, 1.18
CRATE = 0.46


def a_rel(t):
    for t0, t1, a in PHASES:
        if t0 <= t < t1:
            return a
    return PHASES[-1][2]


def n_rel(t):
    """N / mg, eased over 0.35 s at each change (as the engine eases the arrow)"""
    now = 1 + a_rel(t)
    for t0, _, _ in PHASES:
        if t0 > 0 and t0 <= t < t0 + 0.35:
            before = 1 + a_rel(t0 - 1e-3)
            f = (t - t0) / 0.35
            return before + (now - before) * f * f * (3 - 2 * f)
    return now


def floor_z(k):
    """integrate the motion with the phases' accelerations (sign of a_rel, size ACC)"""
    t_end, dt, z, v, t = k / FPS, 1 / 600, ZF0, V0, 0.0
    while t < t_end - 1e-9:
        h = min(dt, t_end - t)
        a = ACC * (a_rel(t) / A_REL if A_REL else 0)
        z += v * h + 0.5 * a * h * h
        v += a * h
        t += h
    return z


def blue_thick(t):
    return 0.30 - 0.40 * (n_rel(t) - 1)           # 1.25 mg: 0.20 m, mg: 0.30 m, 0.75 mg: 0.40 m (the squeeze reads)


def crate_c(k):
    t = k / FPS
    return Vector((0, 0, floor_z(k) + blue_thick(t) + CRATE / 2))


def anchors(k):
    return {"c": crate_c(k)}


def build(K):
    m = K.mats
    # the shaft: two rails from the plinth to the top beam, the beam, the winch drum
    for s in (-1, 1):
        K.box((s * RAIL_X, 0.12, (PLINTH["h"] + ZT) / 2), (0.07, 0.07, ZT - PLINTH["h"]), m["frame"], bevel=0.008)
    K.box((0, 0.12, ZT + 0.05), (2 * RAIL_X + 0.30, 0.14, 0.12), m["frame"], bevel=0.01)
    K.cyl_y((0, 0.0, ZT - 0.13), 0.13, 0.30, m["alu"])
    K.cyl_y((0, 0.0, ZT - 0.13), 0.05, 0.36, m["frame"], verts=48)


def pose(K, k):
    m = K.mats
    t = k / FPS
    zf = floor_z(k)
    X = K.X
    # cabin: floor, roof, four corner posts, guide shoes on the rails, the cable to the drum
    K.box((0, 0, zf - 0.035), (CAB_W, CAB_D, 0.07), m["frame"], bevel=0.008)
    K.box((0, 0, zf + CAB_H), (CAB_W, CAB_D, 0.05), m["frame"], bevel=0.008)
    for sx in (-1, 1):
        for sy in (-1, 1):
            K.seg(Vector((sx * (CAB_W / 2 - 0.03), sy * (CAB_D / 2 - 0.03), zf)),
                  Vector((sx * (CAB_W / 2 - 0.03), sy * (CAB_D / 2 - 0.03), zf + CAB_H)), 0.022, m["alu"])
        for zz in (zf + 0.15, zf + CAB_H - 0.15):
            K.box((sx * (RAIL_X - 0.07), 0.12, zz), (0.10, 0.12, 0.10), m["alu"], bevel=0.008)
            K.seg(Vector((sx * (CAB_W / 2 - 0.03), 0.10, zz)), Vector((sx * (RAIL_X - 0.10), 0.12, zz)), 0.018, m["frame"])
    K.seg(Vector((0, 0, zf + CAB_H + 0.03)), Vector((0, 0, ZT - 0.26)), 0.016, m["rope"], caps=False)
    K.ring(Vector((0, 0, zf + CAB_H + 0.05)), 0.04, 0.01, m["alu"])
    # blue under the crate: squeezed harder when N > mg (thinner, wider), relaxed when N < mg
    bt = blue_thick(t)
    n = n_rel(t)
    mood = "strain" if n > 1.05 else ("happy" if n < 0.95 else "tired")
    K.squeezed_blue(Vector((0, -0.02, zf + bt / 2)), 0.40 + 0.25 * (n - 1), bt, mood)
    # the crate (wood, braces on its front face)
    c = crate_c(k)
    K.box(c, (CRATE, CRATE, CRATE), m["wood"], bevel=0.015)
    fy = -CRATE / 2 - 0.02
    U, N = XA, Z
    for a, b in (((-1, -1), (1, -1)), ((-1, 1), (1, 1)), ((-1, -1), (-1, 1)), ((1, -1), (1, 1)), ((-1, -1), (1, 1)), ((-1, 1), (1, -1))):
        pa = c + U * a[0] * CRATE * 0.44 + N * a[1] * CRATE * 0.44 + Vector((0, fy, 0))
        pb = c + U * b[0] * CRATE * 0.44 + N * b[1] * CRATE * 0.44 + Vector((0, fy, 0))
        v = pb - pa
        o = K.box((pa + pb) / 2, (0.075, 0.03, v.length), m["wood"])
        o.rotation_euler = v.to_track_quat('Z', 'Y').to_euler()
    # green hangs under the floor, on the crate's vertical: the weight (always the same size)
    hook = Vector((0, -0.05, zf - 0.09))
    K.ring(hook + Z * 0.02, 0.03, 0.008, m["alu"])
    K.hanging_green(hook - Z * 0.01, 0.16, 0.19, "worried", sway_deg=4 * math.sin(2 * math.pi * t / 1.6))


def extra(K):
    return {"logo": K.px(Vector((0, PLINTH["y"] - PLINTH["d"] / 2, PLINTH["h"] / 2)))}


if __name__ == "__main__" and "--" in sys.argv:
    K_.main(sys.modules[__name__])
