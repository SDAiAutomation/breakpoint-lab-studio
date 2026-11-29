"""Explainer 02 v2 (Instagram, Breakpoint Lab · Explainers), same format as Explainer 01: "Forces on a spinning ball".
A ball rolls round a circle on a string held by the yellow character (yellow = the pull of the string, the tension T,
towards the centre). He leans back and strains for the whole video: the mimic shows the only horizontal force.
The engine (engine/explainer_circle.html) draws the free-body arrows from the centre of the ball (T in, v along the
tangent, N up, mg down), their names, then the equations and the "Remember this" card.

Poses: c00..c119, the ball at phi = PHI0 + 3 k degrees (counter-clockwise seen from above). The video loops on whole laps.
The set (studio, plinth with the logo, lights, toy materials, faces) comes from explainer_spin.py; the camera is closer.

    blender -b -P tools/blender/explainer_circle.py -- --out work/stills --keys c00,c09,c18,c27 --samples 64
    blender -b -P tools/blender/explainer_circle.py -- --poses work/timeline.json --out work/bscene --range 0-17
"""
import json
import math
import os
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import explainer_spin as SP                      # noqa: E402  (set, materials, faces, ball)

RES, R, RB, PH, Z = SP.RES, SP.R, SP.RB, SP.PH, SP.Z
SPIN = 120
PHI0 = 130
CAM_POS, CAM_LOOK, CAM_LENS = (0.3, -5.0, 7.5), (0.3, 0.0, 0.7), 40     # 54 deg down: the ball clears yellow's head
S = {}


def char(col, feet, lean, hands, mood, mats, **kw):
    """X.character pairs feet/hands with its -x / +x sides: sort them by x so the legs and arms never cross"""
    return SP.X.character(col, tuple(sorted(feet, key=lambda v: v.x)), lean, tuple(sorted(hands, key=lambda v: v.x)),
                          mood, mats, **kw)


def pose_list():
    return [{"key": f"c{k:02d}", "kind": "c", "k": k} for k in range(SPIN)]


def geo(k):
    phi = math.radians(PHI0 + 360.0 / SPIN * k)
    o, t = SP.frame(phi)
    return o, t, o * R + Z * RB, R * phi / RB


def build():
    sc = SP.build()
    co = sc.camera
    pos, look = Vector(CAM_POS), Vector(CAM_LOOK)
    co.location = pos
    co.rotation_euler = (look - pos).to_track_quat('-Z', 'Y').to_euler()
    co.data.lens = CAM_LENS
    # a dark ball with a light band: it stands out from the light floor by value (ivory on grey was lost)
    m = dict(SP.S["mats"])
    m["ivory"], m["band"] = SP.X.toy("ballDark", (0.07, 0.08, 0.10, 1)), SP.X.toy("ballBand", (0.80, 0.76, 0.66, 1))
    S["mats"] = m
    S["dyn"] = []
    return sc


def set_pose(p):
    for ob in S["dyn"]:
        bpy.data.objects.remove(ob, do_unlink=True)
    before = set(bpy.data.objects)
    mats, k = S["mats"], int(p["k"])
    o, t, B, roll = geo(k)
    top = Vector((0, 0, PH))
    SP.ball_at(B, t, roll, mats)
    # yellow: on the plinth, leans back away from the ball and strains on the string (a little breathing sway)
    w = 0.04 * math.sin(2 * math.pi * 3 * k / SPIN)   # 3 sways per lap
    lean = (-o * (0.40 + w) + Z).normalized()
    fc = top - o * 0.10
    hands = (top + o * 0.24 + Z * 0.42 - t * 0.08, top + o * 0.24 + Z * 0.44 + t * 0.08)
    char("yellow", (fc - t * 0.16, fc + t * 0.16), lean, hands, "strain", mats, height=0.50, r=0.22, gaze=0.0)
    X = SP.X
    X.seg((hands[0] + hands[1]) / 2, B - o * RB * 0.9, 0.02, mats["rope"], caps=False)
    S["dyn"] = list(set(bpy.data.objects) - before)


def proj_all(sc):
    def px(q):
        v = world_to_camera_view(sc, sc.camera, Vector(q))
        return [round(v.x * RES[0], 1), round((1 - v.y) * RES[1], 1)]
    poses = {}
    for p in pose_list():
        o, t, B, _ = geo(p["k"])
        poses[p["key"]] = {"B": px(B), "In": px(B - o), "V": px(B + t), "Up": px(B + Z), "Dn": px(B - Z),
                           "C": px(Z * RB)}
    circle = [px(Vector((R * math.cos(2 * math.pi * i / 72), R * math.sin(2 * math.pi * i / 72), RB))) for i in range(72)]
    return {"poses": poses, "circle": circle, "plinth": px(Vector((0, -SP.PLD / 2, PH / 2)))}


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="work/stills")
    ap.add_argument("--keys", default="c00,c09,c18,c27")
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
