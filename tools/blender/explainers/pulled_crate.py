"""Explainer 04 (kit system module): a crate pulled by a rope at 36 degrees along a horizontal table, with friction.

The Physics Classroom, Forces in 2D, Legacy Problem #9: 112 kg, 692 N at 36.0 deg, mu = 0.548 -> N = 690.9 N (< mg =
1097.6 N), a = 1.62 m/s^2. The point of the episode: pulling at an angle LIFTS the crate a little, so N < mg.

  0 - 2 s      pulled FLAT (the crate is already sliding at frame 0): N = mg, blue squashed flat, red (friction) pulls
               back hard, a = (F - mu mg)/m = 0.81 m/s^2
  2 - 2.5 s    yellow raises the rope to 36 deg (same 692 N)
  2.5 s -      pulled AT AN ANGLE: N = mg - F sin 36 drops, blue is less squashed (the crate rises with it), friction
               drops, a = 1.62 m/s^2: twice as fast (slowed-down motion, the real ratio of the two)
  green        = mg, hangs on a cord from the crate, in front of the table, hands at the mg arrow's tip
The camera follows the crate (half its move): start and end stay in frame.

    blender -b -P tools/blender/explainers/pulled_crate.py -- --out work/stills --keys f000,f030,f090,f300 --samples 64
"""
import math
import os
import sys

from mathutils import Matrix, Vector

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import explainer_kit as K_                       # noqa: E402

FPS, NPOSE = 30, 378
Z, XA = K_.Z, K_.XA
U = Vector((1, 0, 0))                            # along the table (motion)
NN = Vector((0, 0, 1))                           # out of the table
TH = math.radians(36.0)                          # rope angle above the horizontal
DR = Vector((math.cos(TH), 0, math.sin(TH)))     # rope direction
F_MG, MU = 692.0 / (112 * 9.8), 0.548            # F / mg = 0.630, kinetic friction
N_MG = 1 - F_MG * math.sin(TH)                   # N / mg while pulling = 0.629
ZC = 2.20                                        # table top centre height
PT, PL = 0.28, 7.0                               # table thickness, length
CRATE = 0.78
BLUE_REST, BLUE_PULL = 0.22, 0.34                # blue's thickness: squashed by mg, less by 0.63 mg (shows N < mg)
S0 = -1.40                                       # crate centre at rest
S_MID = S0 + 0.9
LOGO_S = S0 + 1.38                               # logo centre: left of the app buttons at the start, right of green at the end
T_TILT0, T_SW, T_TILT1, T_END = 2.0, 2.25, 2.5, 12.6   # flat pull, then the rope is raised to 36 deg
A_FLAT = F_MG - MU                               # a / g pulling flat: 0.0825
A_ANG = F_MG * math.cos(TH) - MU * N_MG          # a / g pulling at 36 deg: 0.1651 (2x, same 692 N)
V0 = 0.025                                       # already sliding at frame 0 (screen m/s)
TRAVEL = 0.70                                    # metres travelled by the end (slowed down, real ratio of the two a);
                                                 # short enough that green never passes in front of the logo
_q = (0.5 * T_SW ** 2 + T_SW * (T_END - T_SW)) + 0.5 * (A_ANG / A_FLAT) * (T_END - T_SW) ** 2
KA = (TRAVEL - V0 * T_END) / _q                  # slowed-down a while pulling flat (screen m/s^2)
A1, A2 = KA, KA * A_ANG / A_FLAT
ROPE = 0.75                                      # yellow's rope: attach point -> hands, at 36 deg
RROPE = 0.28                                     # red's rope: back of the crate -> red's hands, horizontal
ATT_H = 0.17                                     # ropes attach this high above the crate's bottom face
HANG = 0.72                                      # green's cord: crate centre -> green's hands (at the mg arrow's tip)
GY = -0.78                                       # green hangs in front of the table
V_SCALE = 5.6                                    # velocity arrow: metres of arrow per m/s (slowed motion)
CAM_K = 280                                      # close-up, as episode 01 (a little wider: the logo stays clear)
CAMERA = dict(z=1.8, d=3200 / CAM_K, lens=60)
PLINTH = False                                   # the logo is on the table's front face
S = {}


def on_top(s, h=0.0):
    return Vector((0, 0, ZC)) + U * s + NN * (PT / 2 + h)


def tilt(k):
    """0 while pulling flat, eased to 1 while the rope is raised to 36 deg"""
    x = min(1.0, max(0.0, (k / FPS - T_TILT0) / (T_TILT1 - T_TILT0)))
    return x * x * (3 - 2 * x)


def rope_dir(k):
    a = TH * tilt(k)
    return Vector((math.cos(a), 0, math.sin(a)))


def blue_t(k):
    """blue's squash follows N = mg - F sin(angle): thicker (less squashed) when the rope lifts"""
    return BLUE_REST + (BLUE_PULL - BLUE_REST) * math.sin(TH * tilt(k)) / math.sin(TH)


def crate_s(k):
    t = k / FPS
    if t < T_SW:
        return S0 + V0 * t + 0.5 * A1 * t * t
    s1, v1, tt = S0 + V0 * T_SW + 0.5 * A1 * T_SW ** 2, V0 + A1 * T_SW, t - T_SW
    return s1 + v1 * tt + 0.5 * A2 * tt * tt


def crate_c(k):
    return on_top(crate_s(k), blue_t(k) + CRATE / 2)


def att(k):
    c = crate_c(k)
    return c + U * (CRATE / 2) - NN * (CRATE / 2 - ATT_H)


def anchors(k):
    c = crate_c(k)
    return {"c": c, "b": c - NN * (CRATE / 2),
            "_v": c + U * (V_SCALE * (crate_s(k + 0.5) - crate_s(k - 0.5)) * FPS)}


def camera_at(k):
    """follows 85 % of the crate's move (the table slides by: motion stays visible); crate centre near x 445, y ~860"""
    c = crate_c(k)
    c0 = crate_c(0)
    return {"x": c0.x + (c.x - c0.x) * 0.85 + (540 - 455) / CAM_K, "z": c0.z - (960 - 860) / CAM_K}


def build(K):
    m = K.mats
    grey = K.X.mat("Plank", **{"Base Color": (0.55, 0.56, 0.58, 1), "Roughness": 0.55})
    K.box(Vector((0, 0, ZC)) + U * S_MID, (PL, 1.1, PT), grey, bevel=0.02)
    for s in (S_MID - 3.1, S_MID + 3.1):                         # two legs to the floor
        top = on_top(s, -PT)
        K.box((top.x, 0.38, top.z / 2), (0.10, 0.10, top.z), m["frame"], bevel=0.01)
    lg = K.logo(-0.553, 0, 0.14)                                 # the logo on the table's front face, right of the crate's whole travel
    lg.location = on_top(LOGO_S, -PT / 2 - 0.03) + Vector((0, -0.553, 0))   # green (and its sway) never reaches it
    lg.rotation_euler = Matrix.Rotation(math.pi / 2, 4, 'X').to_euler()


def pose(K, k):
    m, X = K.mats, K.X
    t = k / FPS
    p = tilt(k)
    s = crate_s(k)
    c = crate_c(k)
    bt = blue_t(k)
    # the crate (wood, braces on its front face)
    K.box(c, (CRATE, CRATE, CRATE), m["wood"], bevel=0.015)
    fy = -CRATE / 2 - 0.02
    for a, b in (((-1, -1), (1, -1)), ((-1, 1), (1, 1)), ((-1, -1), (-1, 1)), ((1, -1), (1, 1)), ((-1, -1), (1, 1)), ((-1, 1), (1, -1))):
        pa = c + U * a[0] * CRATE * 0.44 + NN * a[1] * CRATE * 0.44 + Vector((0, fy, 0))
        pb = c + U * b[0] * CRATE * 0.44 + NN * b[1] * CRATE * 0.44 + Vector((0, fy, 0))
        v = pb - pa
        bo = K.box((pa + pb) / 2, (0.075, 0.03, v.length), m["wood"])
        bo.rotation_euler = v.to_track_quat('Z', 'Y').to_euler()
    # blue (N): squeezed between the table and the crate; less squashed once the rope pulls (N = mg - F sin 36)
    bc = on_top(s, bt / 2)
    X.capsule(bc, U, 0.52, bt / 2, m["blue"])
    for sg in (-0.30, 0.30):
        hand = bc + U * sg * 1.05 + NN * (bt / 2 - 0.02) + Vector((0, -0.17, 0))
        X.seg(bc + U * sg * 0.8 + Vector((0, -0.08, 0)), hand, 0.04, m["blue"])
        X.ball(hand, 0.06, m["blue"], scale=(1.3, 1.3, 0.6))
    X.face(bc, NN, Vector((0, -1, 0)), U, bt / 2, "happy" if p > 0.5 else "tired", m, lid=m["blue"])   # relieved when N drops
    # the rope: from a ring low on the crate's front face, at 36 deg, to yellow's hands
    a0 = att(k)
    DRk = rope_dir(k)
    hands_mid = a0 + DRk * ROPE
    K.seg(a0 - U * 0.02, hands_mid, 0.03, m["rope"])
    K.ring(a0 + U * 0.01, 0.05, 0.012, m["alu"], axis='X')
    # yellow (F): stands ahead on the table, both hands on the rope, leaning back; winds up before the pull
    wob = 0.025 * math.sin(2 * math.pi * t / 0.8)
    lean_back = 0.55 - 0.15 * p                                   # pulling flat: leaning far back, hands low
    feet = (on_top(hands_mid.x + 0.10 + wob) + Vector((0, -0.12, 0)), on_top(hands_mid.x + 0.30 - wob) + Vector((0, 0.11, 0)))
    yl = (Z + U * lean_back).normalized()
    hands = (hands_mid + Vector((0, -0.07, 0)) - DRk * 0.06, hands_mid + Vector((0, 0.07, 0)) + DRk * 0.06)
    K.char("yellow", feet, yl, hands, "happy" if p > 0.5 else "strain", m, height=0.44, r=0.21)
    # red (friction): pulls the crate back with a rope, horizontal (as in episode 01: every force character pulls on
    # the crate through a rope); relaxed before the pull, leaning back hard once the crate slides
    ra = c - U * (CRATE / 2) - NN * (CRATE / 2 - ATT_H)
    rh_mid = ra - U * RROPE
    K.seg(ra + U * 0.02, rh_mid, 0.03, m["rope"])
    K.ring(ra - U * 0.01, 0.05, 0.012, m["alu"], axis='X')
    w2 = 0.025 * math.sin(2 * math.pi * t / 0.7)
    rf = (on_top(rh_mid.x - 0.30 + w2) + Vector((0, -0.12, 0)), on_top(rh_mid.x - 0.10 - w2) + Vector((0, 0.11, 0)))
    rl = (Z - U * (0.45 - 0.10 * p)).normalized()                 # friction is smaller at an angle: red leans less
    rh = (rh_mid + Vector((0, -0.07, 0)) + U * 0.05, rh_mid + Vector((0, 0.07, 0)) - U * 0.05)
    K.char("red", rf, rl, rh, "worried" if p > 0.5 else "strain", m, height=0.36, r=0.19, gaze=1.0)
    # green (mg): hangs on a cord from the crate's bottom, in front of the table, hands at the mg arrow's tip
    top = Vector((c.x, GY, c.z - CRATE / 2 - 0.02))
    hook = Vector((c.x, GY, c.z - HANG))
    K.seg(Vector((c.x, -CRATE / 2 - 0.01, top.z)), top, 0.012, m["rope"])        # under the crate, to the front
    K.seg(top, hook, 0.012, m["rope"])
    tr = K.hanging_green(hook, 0.15, 0.26, "worried", sway_deg=4 * math.sin(2 * math.pi * t / 1.5) + 3)
    S["last"] = tr


def extra(K):
    return {}


if __name__ == "__main__" and "--" in sys.argv:
    K_.main(sys.modules[__name__])
