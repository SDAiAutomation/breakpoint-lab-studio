"""Explainer 02 (Instagram, Breakpoint Lab · Explainers): "centrifugal force" is a myth. A ball on a string, seen from above.

Characters (same colour code as every explainer): yellow = the pull of the string (applied force, towards the centre),
purple = "Centrifugal", the impostor: the force people believe in, pulling the ball outward. He is busted when the
string is cut: the ball does not fly outward, it goes straight on along the tangent (inertia), as seen from the ground.

Poses (the engine engine/explainer_spin.html lists them and says which one each video frame shows):
  s00..s35  the ball spins, phi = 130 + 10 k degrees (counter-clockwise seen from above); yellow strains at the centre,
            the impostor runs along outside the ball, pretending to pull it out
  r00..r25  the string is cut at phi = 130 deg (back left): the ball rolls straight on along the tangent by D[j] metres;
            yellow falls back (the pull is gone), the impostor falls on his back (nothing to pull) and vanishes after r13
  q0..q7    afterwards: yellow alone on the plinth, relieved, breathing (the lesson is written over this)
Arrows, names, the question and the equations are drawn by the engine from the screen positions written to proj.json.

    blender -b -P tools/blender/explainer_spin.py -- --out work/stills --keys s00,s09,r08,r14,q0 --samples 64
    blender -b -P tools/blender/explainer_spin.py -- --poses work/timeline.json --out work/bscene --range 0-17
    blender -b -P tools/blender/explainer_spin.py -- --out work/stills --proj-only
"""
import json
import math
import os
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import explainer_incline as X                    # noqa: E402  (toy materials, characters, helpers)

RES = (1080, 1920)
R = 1.45                                         # radius of the circle (m)
RB = 0.27                                        # ball radius
PH = 0.30                                        # plinth height (yellow stands on it, logo on its front)
PLW, PLD = 1.9, 0.95                             # plinth width / depth
SPIN = 36
PHI0 = 130                                       # where the string is cut (deg): back left, the exit reads clearly
REL_D = [round(0.1 * j, 2) for j in range(21)] + [2.4, 2.9, 3.4, 3.9, 4.4]    # 26 release poses (metres rolled)
BUST_J = 13                                      # the impostor is gone from r14 on (the engine covers it with a puff)
POST = 8
S = {}
Z = Vector((0, 0, 1))


def pose_list():
    P = [{"key": f"s{k:02d}", "kind": "s", "k": k} for k in range(SPIN)]
    P += [{"key": f"r{j:02d}", "kind": "r", "k": j, "d": d} for j, d in enumerate(REL_D)]
    P += [{"key": f"q{k}", "kind": "q", "k": k} for k in range(POST)]
    return P


# ---------------------------------------------------------------- faces: the incline moods + smug / shock / happy
_face0 = X.face


def face(c, up, fwd, side, r, mood, mats, gaze=0.0, lid=None):
    if mood not in ("smug", "shock", "happy"):
        return _face0(c, up, fwd, side, r, mood, mats, gaze, lid)
    up, fwd, side = Vector(up).normalized(), Vector(fwd).normalized(), Vector(side).normalized()
    for s in (-1, 1):
        e = c + up * r * 0.25 + fwd * r * 0.90 + side * s * r * 0.38
        if mood == "shock":                                  # wide-open eyes, tiny pupils, brows high
            X.ball(e, r * 0.34, mats["eye"], scale=(1, 0.6, 1.3))
            X.ball(e + fwd * r * 0.16, r * 0.09, mats["pupil"])
            bc = e + up * r * 0.62 + fwd * r * 0.02
            X.seg(bc - side * r * 0.18, bc + side * r * 0.18 + up * r * 0.04 * s, r * 0.07, mats["pupil"])
        elif mood == "smug":                                 # half-closed lids, eyes to the side, one brow up
            X.ball(e, r * 0.30, mats["eye"], scale=(1, 0.6, 1.0))
            X.ball(e + fwd * r * 0.14 + side * r * 0.10 - up * r * 0.03, r * 0.12, mats["pupil"])
            X.ball(e + up * r * 0.13 + fwd * r * 0.03, r * 0.33, lid, scale=(1.08, 0.66, 0.50))
            bc = e + up * r * (0.46 + (0.10 if s > 0 else 0.0)) + fwd * r * 0.06
            X.seg(bc - side * r * 0.19, bc + side * r * 0.19 + up * r * 0.05 * s, r * 0.07, mats["pupil"])
        else:                                                # happy: relaxed eyes, soft brows
            X.ball(e, r * 0.30, mats["eye"], scale=(1, 0.6, 1.1))
            X.ball(e + fwd * r * 0.14 + up * r * 0.03, r * 0.13, mats["pupil"])
            bc = e + up * r * 0.48 + fwd * r * 0.05
            X.seg(bc - side * r * 0.18 - up * r * 0.03, bc + side * r * 0.18 - up * r * 0.03, r * 0.065, mats["pupil"])
    mc = c - up * r * 0.30 + fwd * r * 0.97
    if mood == "shock":                                      # round "O"
        X.ball(mc - up * r * 0.04, r * 0.17, mats["mouth"], scale=(1.0, 0.45, 1.3))
    else:                                                    # a smile (lopsided grin when smug)
        pts = []
        for i in range(7):
            x = (i / 6 - 0.5) * 2
            lift = 0.11 * x * x + (0.06 * x if mood == "smug" else 0.0)
            pts.append(mc + side * r * 0.24 * x + up * r * (lift - 0.06))
        for a, b in zip(pts, pts[1:]):
            X.seg(a, b, r * 0.055, mats["mouth"])


X.face = face


# ---------------------------------------------------------------- scene
def logo_front(width_y):
    cu = bpy.data.curves.new("logo", type='FONT')
    cu.body = "BREAKPOINT LAB"
    cu.size = 0.17
    cu.extrude = 0.004
    cu.align_x = 'CENTER'
    cu.align_y = 'CENTER'
    try:
        cu.font = bpy.data.fonts.load(X.FONT, check_existing=True)
    except RuntimeError:
        pass
    dark = X.mat("LogoDark", **{"Base Color": (0.02, 0.02, 0.025, 1), "Roughness": 0.6})
    gold = X.mat("LogoGold", **{"Base Color": (0.55, 0.30, 0.0, 1), "Roughness": 0.5})
    o = bpy.data.objects.new("logo", cu)
    o.data.materials.append(dark)
    o.data.materials.append(gold)
    for k in range(len("BREAKPOINT "), len("BREAKPOINT LAB")):
        cu.body_format[k].material_index = 1
    o.location = (0, width_y, PH / 2)
    o.rotation_euler = (math.pi / 2, 0, 0)
    bpy.context.scene.collection.objects.link(o)


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    mats = {k: X.toy(k, v) for k, v in X.COLS.items()}
    mats["purple"] = X.toy("purple", (0.36, 0.09, 0.62, 1))
    mats["eye"] = X.mat("Eye", **{"Base Color": (0.92, 0.92, 0.90, 1), "Roughness": 0.15, "Coat Weight": 0.5})
    mats["pupil"] = X.mat("Pupil", **{"Base Color": (0.02, 0.02, 0.025, 1), "Roughness": 0.1})
    mats["mouth"] = X.mat("Mouth", **{"Base Color": (0.10, 0.02, 0.02, 1), "Roughness": 0.4})
    mats["rope"] = X.mat("Rope", **{"Base Color": (0.55, 0.42, 0.25, 1), "Roughness": 0.85})
    mats["ivory"] = X.toy("ivory", (0.80, 0.76, 0.66, 1))
    mats["band"] = X.toy("band", (0.05, 0.06, 0.08, 1))
    grey = X.mat("Plinth", **{"Base Color": (0.62, 0.63, 0.65, 1), "Roughness": 0.55})
    studio = X.mat("Studio", **{"Base Color": (0.80, 0.80, 0.79, 1), "Roughness": 0.75})

    X.box((0, 4, -0.05), (40, 40, 0.1), studio)                       # smooth floor
    X.box((0, 7.5, 6), (40, 0.1, 14), studio)                         # back wall
    X.box((0, 0, PH / 2), (PLW, PLD, PH), grey, bevel=0.02)           # plinth
    logo_front(-PLD / 2 - 0.004)

    for nm, loc, e, size in (("Key", (-4.0, -5.0, 7.0), 900, 2.5), ("Fill", (5.0, -5.0, 3.0), 220, 4.0),
                             ("Rim", (2.0, 5.0, 4.5), 700, 2.0)):
        ld = bpy.data.lights.new(nm, 'AREA')
        ld.energy, ld.size = e, size
        lo = bpy.data.objects.new(nm, ld)
        lo.location = loc
        lo.rotation_euler = (Vector((0, 0, 0.4)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        sc.collection.objects.link(lo)
    wd = bpy.data.worlds.new("W")
    wd.use_nodes = True
    wd.node_tree.nodes["Background"].inputs[0].default_value = (0.85, 0.86, 0.88, 1)
    wd.node_tree.nodes["Background"].inputs[1].default_value = 0.25
    sc.world = wd

    # high front view, ~33 deg down: the circle reads as an ellipse, the straight exit along the back is unmistakable
    cam = bpy.data.cameras.new("Cam")
    co = bpy.data.objects.new("Cam", cam)
    sc.collection.objects.link(co)
    sc.camera = co
    pos, look = Vector((0.35, -6.5, 5.4)), Vector((0.35, 0.0, 1.0))   # v2: tighter, the scene fills y 770-1425
    co.location = pos
    co.rotation_euler = (look - pos).to_track_quat('-Z', 'Y').to_euler()
    cam.sensor_fit = 'VERTICAL'
    cam.sensor_height = 36
    cam.lens = 30

    r = sc.render
    r.resolution_x, r.resolution_y = RES
    r.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = 96
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.use_denoising = True
    sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    sc.cycles.max_bounces = 4
    try:
        sc.view_settings.view_transform = 'AgX'
        sc.view_settings.look = 'AgX - Base Contrast'
    except TypeError:
        pass
    sc.view_settings.exposure = -0.3
    r.image_settings.file_format = 'JPEG'
    r.image_settings.quality = 92
    S.update(mats=mats, dyn=[])
    return sc


# ---------------------------------------------------------------- geometry shared by the poses and proj.json
def frame(phi):
    o = Vector((math.cos(phi), math.sin(phi), 0))
    t = Vector((-math.sin(phi), math.cos(phi), 0))
    return o, t


def geo(p):
    """where things are in pose p: ball centre, outward / tangent directions, roll angle, character heads"""
    kind, k = p["kind"], int(p["k"])
    top = Vector((0, 0, PH))
    if kind == "s":
        phi = math.radians(PHI0 + 10 * k)
        o, t = frame(phi)
        B = o * R + Z * RB
        return dict(B=B, o=o, t=t, roll=R * phi / RB, imp=True, yel=top + Z * 0.95 - o * 0.40,
                    imp_head=B + o * 0.95 + Z * 0.95)
    o, t = frame(math.radians(PHI0))
    if kind == "r":
        d = float(p.get("d", REL_D[k]))
        B = o * R + Z * RB + t * d
        s = min(1.0, d / 0.6)
        return dict(B=B, o=o, t=t, d=d, s=s, roll=R * math.radians(PHI0) / RB + d / RB, imp=k <= BUST_J,
                    yel=top + Z * 0.95 - o * (0.40 * (1 - s) + 0.16 * s), imp_head=o * (R + 0.95 + 0.35 * s) + Z * (0.95 - 0.25 * s))
    return dict(B=None, o=o, t=t, imp=False, yel=top + Z * 1.0, imp_head=None)


# ---------------------------------------------------------------- poses
def ball_at(B, t, roll, mats):
    """the ball with a dark band, rolled by `roll` radians about the axis across its motion"""
    X.ball(B, RB, mats["ivory"])
    axis = Z.cross(t).normalized()
    rot = Matrix.Rotation(roll, 4, axis) @ Matrix.Rotation(math.radians(35), 4, t)
    bpy.ops.mesh.primitive_torus_add(major_radius=RB * 0.985, minor_radius=0.032, major_segments=64, minor_segments=16)
    o = bpy.context.object
    o.matrix_world = Matrix.Translation(B) @ rot
    X._fin(o, mats["band"])


def char(col, feet, lean, hands, mood, mats, **kw):
    """X.character pairs feet/hands with its -x / +x sides: sort them by x so the legs and arms never cross"""
    feet = sorted(feet, key=lambda v: v.x)
    hands = sorted(hands, key=lambda v: v.x)
    return X.character(col, tuple(feet), lean, tuple(hands), mood, mats, **kw)


def set_pose(p):
    for o in S["dyn"]:
        bpy.data.objects.remove(o, do_unlink=True)
    before = set(bpy.data.objects)
    mats, g = S["mats"], geo(p)
    kind, k = p["kind"], int(p["k"])
    o, t = g["o"], g["t"]
    top = Vector((0, 0, PH))

    if kind == "s":
        B = g["B"]
        ball_at(B, t, g["roll"], mats)
        # yellow: on the plinth, leans back away from the ball and holds the string (the only real force: inward)
        lean = (-o * 0.40 + Z).normalized()
        fc = top - o * 0.10
        hands = (top + o * 0.24 + Z * 0.42 - t * 0.08, top + o * 0.24 + Z * 0.44 + t * 0.08)
        char("yellow", (fc - t * 0.16, fc + t * 0.16), lean, hands, "strain", mats, height=0.50, r=0.22, gaze=0.0)
        X.seg((hands[0] + hands[1]) / 2, B - o * RB * 0.9, 0.02, mats["rope"], caps=False)
        # purple impostor: runs along outside the ball, leans out and pretends to pull it outward, very pleased with himself
        fi = B - Z * RB + o * 0.55
        lean_i = (o * 0.45 + Z).normalized()
        hi = (B + o * RB * 0.80 - t * 0.10 + Z * 0.06, B + o * RB * 0.80 + t * 0.10 + Z * 0.08)
        char("purple", (fi - t * 0.15, fi + t * 0.15), lean_i, hi, "smug", mats, height=0.50, r=0.22)
    elif kind == "r":
        B, s = g["B"], g["s"]
        if g["d"] < 4.3:
            ball_at(B, t, g["roll"], mats)
        # yellow: the pull is gone, he straightens up (a small step back), surprised, hands up beside his head;
        # the cut string hangs from one hand. Always upright: no backward fall that reads as a broken pose.
        lean = (-o * (0.40 * (1 - s) + 0.10 * s) + Z).normalized()
        fc = top - o * (0.10 + 0.06 * s)
        hands = (top + o * (0.24 * (1 - s) + 0.06 * s) + Z * (0.42 + 0.20 * s) - t * (0.08 + 0.26 * s),
                 top + o * (0.24 * (1 - s) + 0.06 * s) + Z * (0.44 + 0.20 * s) + t * (0.08 + 0.26 * s))
        char("yellow", (fc - t * 0.16, fc + t * 0.16), lean, hands, "strain" if s < 0.2 else "shock", mats,
                    height=0.50, r=0.22)
        hm = hands[1]
        end = top + o * (0.75 - 0.35 * s) + t * 0.30 + Z * (0.30 * (1 - s) - 0.26 * s)
        mid = (hm + end) / 2 - Z * 0.08
        X.seg(hm, mid, 0.02, mats["rope"], caps=False)
        X.seg(mid, end, 0.02, mats["rope"], caps=False)
        if g["imp"]:
            # the impostor: nothing to pull, he topples backwards, shocked; the ball rolls past him
            fi = o * (R + 0.55)
            lean_i = (o * (0.45 + 1.0 * s) + Z).normalized()
            hi = (fi - o * 0.45 + Z * (0.30 + 0.25 * s) - t * 0.14, fi - o * 0.45 + Z * (0.32 + 0.25 * s) + t * 0.14)
            char("purple", (fi - t * 0.15, fi + t * 0.15), lean_i, hi, "shock" if s > 0.15 else "smug", mats,
                        height=0.50, r=0.22)
    else:
        # afterwards: yellow alone, upright and relieved, breathing; the string lies on the floor
        ph = 2 * math.pi * k / POST
        sw = math.radians(3) * math.sin(ph)
        lean = Vector((math.sin(sw), 0, math.cos(sw)))
        fc = top
        hands = (top + Vector((-0.36, -0.06, 0.40 + 0.02 * math.sin(ph))), top + Vector((0.36, -0.06, 0.40 + 0.02 * math.sin(ph))))
        char("yellow", (fc - Vector((0.16, 0, 0)), fc + Vector((0.16, 0, 0))), lean, hands, "happy", mats,
                    height=0.50 + 0.012 * math.sin(ph), r=0.22)
        a = top + Vector((0.40, -0.10, 0.40))
        X.seg(a, Vector((0.75, 0.30, 0.03)), 0.02, mats["rope"], caps=False)
        X.seg(Vector((0.75, 0.30, 0.03)), Vector((0.95, 0.85, 0.03)), 0.02, mats["rope"], caps=False)
    S["dyn"] = list(set(bpy.data.objects) - before)


# ---------------------------------------------------------------- screen positions for the engine
def proj_all(sc):
    def px(p):
        v = world_to_camera_view(sc, sc.camera, Vector(p))
        return [round(v.x * RES[0], 1), round((1 - v.y) * RES[1], 1)]
    poses = {}
    for p in pose_list():
        g = geo(p)
        e = {"yel": px(g["yel"])}
        if g["B"] is not None:
            B = g["B"]
            e.update(B=px(B), O=px(Z * RB), In=px(B - g["o"]), Out=px(B + g["o"]), V=px(B + g["t"]))
        if g["imp"]:
            e["imp"] = px(g["imp_head"])
        poses[p["key"]] = e
    circle = [px(Vector((R * math.cos(2 * math.pi * i / 72), R * math.sin(2 * math.pi * i / 72), RB))) for i in range(72)]
    o, t = frame(math.radians(PHI0))
    line = [px(o * R + Z * RB), px(o * R + Z * RB + t * 6.0)]
    return {"poses": poses, "circle": circle, "line": line, "plinth": px(Vector((0, -PLD / 2, PH / 2)))}


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="work/stills")
    ap.add_argument("--keys", default="s00,s09,s27,r00,r08,r14,r22,q0")
    ap.add_argument("--poses", default="")
    ap.add_argument("--range", default="")
    ap.add_argument("--samples", type=int, default=96)
    ap.add_argument("--pct", type=int, default=100)
    ap.add_argument("--proj-only", action="store_true")
    a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:])
    sc = build()
    sc.cycles.samples = a.samples
    sc.render.resolution_percentage = a.pct
    out = os.path.abspath(a.out)
    os.makedirs(out, exist_ok=True)
    allp = {p["key"]: p for p in pose_list()}
    if a.proj_only:
        todo = []
    elif a.poses:
        P = json.load(open(a.poses))
        P = P["poses"] if isinstance(P, dict) else P
        lo, hi = (int(x) for x in a.range.split("-")) if a.range else (0, len(P) - 1)
        todo = P[lo:hi + 1]
    else:
        todo = [allp[k] for k in a.keys.split(",")]
    for p in todo:
        set_pose(p)
        bpy.context.view_layer.update()
        sc.render.filepath = os.path.join(out, p["key"] + ".jpg")
        bpy.ops.render.render(write_still=True)
        print("rendered", p["key"], flush=True)
    pj = proj_all(sc)
    json.dump(pj, open(os.path.join(out, "proj.json"), "w"))
    print("proj written", len(pj["poses"]), flush=True)


if __name__ == "__main__" and "--" in sys.argv:
    main()
