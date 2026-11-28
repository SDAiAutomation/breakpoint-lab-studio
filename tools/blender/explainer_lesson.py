"""Explainer series v2 (Instagram, Breakpoint Lab · Explainers): a short lesson on a crate on a fixed incline.

The 3D scene only shows the characters at work: yellow pulls the rope up the slope (applied force F), red pulls a rope down
the slope (friction f), blue is squeezed under the crate and pushes back (normal force N), green hangs under the plank
(weight mg). They move in a loop of PHASES poses. Every arrow, name and equation is drawn by the engine
(engine/explainer_lesson.html) on top of the image, from the screen positions this script writes to proj.json:
crisp vectors that grow, split into components and carry the formulas, like a teacher's diagram.

    blender -b -P tools/blender/explainer_lesson.py -- --out work/stills --phases 0,4,8,12 --samples 64
    blender -b -P tools/blender/explainer_lesson.py -- --poses work/timeline.json --out work/bscene --range 0-15
"""
import json
import math
import os
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import explainer_incline as X                    # noqa: E402  (same toy materials, characters, logo, helpers)

TH, U, N = X.TH, X.U, X.N
PHASES = 16                                      # one pull cycle; the engine loops it and blends neighbours
RES = (1080, 1920)
ARROW_Y = -0.62                                  # the plane the engine draws the arrows in (in front of the crate)
S = {}


def cc():
    return X.on_plank(0.0, X.BLUE_T + X.CRATE / 2)


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    mats = {k: X.toy(k, v) for k, v in X.COLS.items()}
    mats["eye"] = X.mat("Eye", **{"Base Color": (0.92, 0.92, 0.90, 1), "Roughness": 0.15, "Coat Weight": 0.5})
    mats["pupil"] = X.mat("Pupil", **{"Base Color": (0.02, 0.02, 0.025, 1), "Roughness": 0.1})
    mats["mouth"] = X.mat("Mouth", **{"Base Color": (0.10, 0.02, 0.02, 1), "Roughness": 0.4})
    mats["rope"] = X.mat("Rope", **{"Base Color": (0.55, 0.42, 0.25, 1), "Roughness": 0.85})
    grey = X.mat("Plank", **{"Base Color": (0.55, 0.56, 0.58, 1), "Roughness": 0.55})
    studio = X.mat("Studio", **{"Base Color": (0.86, 0.86, 0.85, 1), "Roughness": 0.8})
    wood = X.wood_mat()
    c = cc()

    # the ramp rests on the floor: its low end touches it
    low = -3.0 * math.sin(TH) - X.PLANK_T / 2 * math.cos(TH)
    X.box((0, 3, low - 0.05), (40, 40, 0.1), studio)
    X.box((0, 4.5, 6), (40, 0.1, 16), studio)
    X.box((0, 0, 0), (6.0, 1.1, X.PLANK_T), grey, rot=(0, -TH, 0), bevel=0.02)
    X.logo_on_plank(1.20, 0.17, -0.553)

    # the crate and its braces
    X.box(c, (X.CRATE, X.CRATE, X.CRATE), wood, rot=(0, -TH, 0), bevel=0.015)
    fy = -X.CRATE / 2 - 0.02
    for a, b in (((-1, -1), (1, -1)), ((-1, 1), (1, 1)), ((-1, -1), (-1, 1)), ((1, -1), (1, 1)), ((-1, -1), (1, 1)), ((-1, 1), (1, -1))):
        pa = c + U * a[0] * X.CRATE * 0.44 + N * a[1] * X.CRATE * 0.44 + Vector((0, fy, 0))
        pb = c + U * b[0] * X.CRATE * 0.44 + N * b[1] * X.CRATE * 0.44 + Vector((0, fy, 0))
        v = pb - pa
        o = X.box((pa + pb) / 2, (0.075, 0.03, v.length), wood)
        o.rotation_euler = v.to_track_quat('Z', 'Y').to_euler()

    # green's hook under the plank, right below the crate's centre (the weight's line)
    S["hook"] = Vector((c.x, -0.30, c.z - (c.dot(N) + X.PLANK_T / 2) / math.cos(TH)))
    X.seg(S["hook"], S["hook"] - Vector((0, 0, 0.16)), 0.035, mats["green"])

    for nm, loc, e, size in (("Key", (-3.0, -5.0, 5.0), 700, 2.0), ("Fill", (5.0, -4.0, 2.0), 160, 4.0),
                             ("Rim", (2.0, 3.0, 4.0), 600, 1.5)):
        ld = bpy.data.lights.new(nm, 'AREA')
        ld.energy, ld.size = e, size
        lo = bpy.data.objects.new(nm, ld)
        lo.location = loc
        lo.rotation_euler = (Vector((0, 0, 0.5)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        sc.collection.objects.link(lo)
    wd = bpy.data.worlds.new("W")
    wd.use_nodes = True
    wd.node_tree.nodes["Background"].inputs[0].default_value = (0.85, 0.86, 0.88, 1)
    wd.node_tree.nodes["Background"].inputs[1].default_value = 0.25
    sc.world = wd

    # front view, straight on: the slope reads at its true angle. Crate centre near y 930, green's feet above y 1440
    cam = bpy.data.cameras.new("Cam")
    co = bpy.data.objects.new("Cam", cam)
    sc.collection.objects.link(co)
    sc.camera = co
    pos, look = Vector((c.x + 0.05, -7.1, c.z - 0.10)), Vector((c.x + 0.05, 0, c.z - 0.10))
    co.location = pos
    co.rotation_euler = (look - pos).to_track_quat('-Z', 'Y').to_euler()
    cam.lens = 35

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
    S.update(mats=mats, c=c, dyn=[])
    return sc


def set_pose(k):
    """phase k of the pull cycle: yellow and red heave in turn on their ropes, green sways, blue breathes under the load"""
    for o in S["dyn"]:
        bpy.data.objects.remove(o, do_unlink=True)
    before = set(bpy.data.objects)
    mats, c = S["mats"], S["c"]
    ph = 2 * math.pi * k / PHASES
    sy, sr = math.sin(ph), math.sin(ph + math.pi)

    # blue: squeezed between the plank and the crate, palms pushing up
    bc = X.on_plank(0.0, X.BLUE_T / 2)
    X.capsule(bc, U, 0.50, X.BLUE_T / 2 * (1 + 0.04 * math.sin(2 * ph)), mats["blue"])
    for s in (-0.30, 0.30):
        hand = bc + U * s * 1.05 + N * (X.BLUE_T / 2 - 0.02) + Vector((0, -0.17, 0))
        X.seg(bc + U * s * 0.8 + Vector((0, -0.08, 0)), hand, 0.04, mats["blue"])
        X.ball(hand, 0.06, mats["blue"], scale=(1.3, 1.3, 0.6))
    X.face(bc, N, Vector((0, -1, 0)), U, X.BLUE_T / 2, "tired", mats, lid=mats["blue"])

    # yellow: up the slope, leans back and heaves the rope
    d = 0.09 * sy
    lean_y = (U * (0.62 + 0.32 * sy) + Vector((0, 0, 1))).normalized()
    hy = (X.on_plank(1.24 + d, 0.66), X.on_plank(1.29 + d, 0.70))
    X.character("yellow", (X.on_plank(1.40) + Vector((0, -0.14, 0)), X.on_plank(1.66) + Vector((0, 0.14, 0))), lean_y,
                (hy[0] + Vector((0, -0.07, 0)), hy[1] + Vector((0, 0.07, 0))), "angry", mats, height=0.50, r=0.22, gaze=-1.0)
    X.seg(c + U * X.CRATE / 2, (hy[0] + hy[1]) / 2 + U * 0.28, 0.018, mats["rope"], caps=False)

    # red: down the slope, digs in and pulls the other way
    d = 0.09 * sr
    lean_r = (-U * (0.62 + 0.32 * sr) + Vector((0, 0, 1))).normalized()
    hr = (X.on_plank(-1.26 - d, 0.64), X.on_plank(-1.31 - d, 0.68))
    X.character("red", (X.on_plank(-1.44) + Vector((0, -0.14, 0)), X.on_plank(-1.70) + Vector((0, 0.14, 0))), lean_r,
                (hr[0] + Vector((0, -0.07, 0)), hr[1] + Vector((0, 0.07, 0))), "strain", mats, height=0.50, r=0.22, gaze=1.0)
    knot = c - U * X.CRATE / 2 - N * (X.CRATE / 2 - 0.22)
    X.seg(knot, (hr[0] + hr[1]) / 2 - U * 0.28, 0.018, mats["rope"], caps=False)

    # green: hangs from the hook, straight down, a slow sway
    sw = math.radians(6) * math.sin(ph)
    gh = S["hook"] - Vector((0, 0, 0.18))
    down = Vector((math.sin(sw), 0, -math.cos(sw)))
    gc = gh + down * 0.66
    X.character("green", (gc + down * 0.55 + Vector((-0.12, 0, 0)), gc + down * 0.53 + Vector((0.14, 0, 0))), -down,
                (gh + Vector((-0.05, -0.03, 0.04)), gh + Vector((0.05, -0.03, 0.00))), "worried", mats, height=0.46, r=0.21)
    S["dyn"] = list(set(bpy.data.objects) - before)
    S["green_c"] = gc


def proj(sc):
    """screen positions (px on 1080x1920) the engine needs to draw the diagram over the image"""
    c = S["c"]
    o = Vector((c.x, ARROW_Y, c.z))

    def px(p):
        v = world_to_camera_view(sc, sc.camera, Vector(p))
        return [round(v.x * RES[0], 1), round((1 - v.y) * RES[1], 1)]
    hook = S["hook"]
    return {"C": px(o), "U": px(o + U), "N": px(o + N), "D": px(o - Vector((0, 0, 1))),
            "hook": px(Vector((c.x, ARROW_Y, hook.z))), "green": px(S["green_c"]),
            "yellow": px(X.on_plank(1.45, 0.75)), "red": px(X.on_plank(-1.50, 0.75)), "blue": px(X.on_plank(0.0, 0.16)),
            "theta_deg": round(math.degrees(TH), 2)}


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="work/stills")
    ap.add_argument("--phases", default="0,4,8,12")
    ap.add_argument("--poses", default="")
    ap.add_argument("--range", default="")
    ap.add_argument("--samples", type=int, default=96)
    ap.add_argument("--pct", type=int, default=100)
    a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:])
    sc = build()
    sc.cycles.samples = a.samples
    sc.render.resolution_percentage = a.pct
    out = os.path.abspath(a.out)
    os.makedirs(out, exist_ok=True)
    if a.poses:
        P = json.load(open(a.poses))
        P = P["poses"] if isinstance(P, dict) else P
        lo, hi = (int(x) for x in a.range.split("-")) if a.range else (0, len(P) - 1)
        todo = [(p["key"], int(p["k"])) for p in P[lo:hi + 1]]
    else:
        todo = [(f"k{int(k)}", int(k)) for k in a.phases.split(",")]
    for key, k in todo:
        set_pose(k)
        bpy.context.view_layer.update()
        sc.render.filepath = os.path.join(out, key + ".jpg")
        bpy.ops.render.render(write_still=True)
        print("rendered", key, flush=True)
    json.dump(proj(sc), open(os.path.join(out, "proj.json"), "w"), indent=1)
    print("proj", json.dumps(proj(sc)), flush=True)


if __name__ == "__main__" and "--" in sys.argv:
    main()
