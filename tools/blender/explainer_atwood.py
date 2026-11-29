"""Explainer 02 (Instagram, Breakpoint Lab · Explainers), same format as Explainer 01: "Atwood machine".

Two masses hang from one rope over a pulley. The forces are played by the characters (same colour code as every explainer):
  yellow = the tension T: one yellow rides each mass and hauls on its strand (same rope, same T on both sides)
  green  = the weight: one green hangs under each mass; the green under the heavy mass m2 is bigger (m2 = 2 m1)
The heavy side goes down for the whole video (slowed down), m1 goes up: the answer to "which mass wins?" is visible.
Every arrow, name and equation is drawn by the engine (engine/explainer_atwood.html) from the screen positions this
script writes to proj.json (mass centres in every pose).

Poses: f000..f359, one per video frame (12 s at 30 fps), so the engine never blends two images (no ghosts).

    blender -b -P tools/blender/explainer_atwood.py -- --out work/stills --keys f000,f090,f180,f300 --samples 64
    blender -b -P tools/blender/explainer_atwood.py -- --poses work/timeline.json --out work/bscene --range 0-17
"""
import json
import math
import os
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import explainer_incline as X                    # noqa: E402  (toy materials, characters, faces, helpers)
import explainer_spin as SP                      # noqa: E402,F401  (adds the happy / smug / shock faces to X.face)

RES = (1080, 1920)
FPS, DUR = 30, 12.0
NPOSE = int(FPS * DUR)                           # 360
Z = Vector((0, 0, 1))
XA = Vector((1, 0, 0))

# ---------------------------------------------------------------- geometry (metres)
PL_W, PL_D, PL_H, PL_Y = 1.5, 0.5, 0.30, 0.75     # plinth behind the masses (logo on its front, between the greens)
RP = 0.53                                        # pulley radius = half the gap between the two strands
ZP = 2.58                                        # pulley axle height
S1, S2 = 0.36, 0.45                              # cube sides: m2 = 2 m1 (volume ratio 1.95)
L_MIN, TRAVEL = 0.80, 0.50                       # rope length from the axle height down to a mass top, and the travel
V0 = 0.012                                       # m/s at frame 0: it moves from the first image (slowed-down motion)
ACC = 2 * (TRAVEL - V0 * DUR) / DUR ** 2         # constant acceleration (slowed down: the shape of the motion, not g/3)
ARROW_Y = -0.45                                  # the plane the engine draws the arrows in (in front of everything)
CAM_LENS = 60                                    # long lens: straight lines, product look
CAM_Z = 1.74                                     # looks horizontally at this height (pulley top ~y 590, logo ~y 1385)
CAM_D = 11.85
S = {}


def pose_list():
    return [{"key": f"f{k:03d}", "k": k} for k in range(NPOSE)]


def travel(k):
    t = k / FPS
    return min(TRAVEL, V0 * t + 0.5 * ACC * t * t)


def geo(k):
    """mass centres and tops in pose k: m2 (right, heavy) goes down, m1 (left) goes up by the same length"""
    s = travel(k)
    top2 = Vector((RP, 0, ZP - (L_MIN + s)))
    top1 = Vector((-RP, 0, ZP - (L_MIN + TRAVEL - s)))
    return {"top1": top1, "top2": top2, "c1": top1 - Z * S1 / 2, "c2": top2 - Z * S2 / 2}


def steel(name, col, rough):
    m = X.mat(name, **{"Base Color": col, "Metallic": 1.0, "Roughness": rough})
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 40.0
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["To Min"].default_value = rough - 0.03
    mr.inputs["To Max"].default_value = rough + 0.03
    nt.links.new(nz.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], b.inputs["Roughness"])
    return m


def logo_front(y, z, size):
    cu = bpy.data.curves.new("logo", type='FONT')
    cu.body = "BREAKPOINT LAB"
    cu.size = size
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
    for i in range(len("BREAKPOINT "), len("BREAKPOINT LAB")):
        cu.body_format[i].material_index = 1
    o.location = (0, y, z)
    o.rotation_euler = (math.pi / 2, 0, 0)
    bpy.context.scene.collection.objects.link(o)


def cyl_y(loc, r, depth, m, verts=96):
    """a disc / cylinder whose axis is the camera axis (y)"""
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=depth, location=loc, rotation=(math.pi / 2, 0, 0))
    o = bpy.context.object
    md = o.modifiers.new("Bevel", 'BEVEL')
    md.width = min(0.006, depth / 4)
    md.segments = 2
    return X._fin(o, m)


def ring(loc, r, minor, m, axis='Y'):
    rot = (math.pi / 2, 0, 0) if axis == 'Y' else (0, math.pi / 2, 0)
    bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=minor, major_segments=48, minor_segments=12,
                                     location=loc, rotation=rot)
    return X._fin(bpy.context.object, m)


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    mats = {k: X.toy(k, v) for k, v in X.COLS.items()}
    mats["eye"] = X.mat("Eye", **{"Base Color": (0.92, 0.92, 0.90, 1), "Roughness": 0.15, "Coat Weight": 0.5})
    mats["pupil"] = X.mat("Pupil", **{"Base Color": (0.02, 0.02, 0.025, 1), "Roughness": 0.1})
    mats["mouth"] = X.mat("Mouth", **{"Base Color": (0.10, 0.02, 0.02, 1), "Roughness": 0.4})
    mats["rope"] = X.mat("Rope", **{"Base Color": (0.55, 0.42, 0.25, 1), "Roughness": 0.85})
    mats["mass"] = steel("MassSteel", (0.10, 0.105, 0.115, 1), 0.38)          # dark: stands out from the light studio
    mats["alu"] = steel("Alu", (0.80, 0.81, 0.83, 1), 0.30)
    mats["frame"] = steel("Frame", (0.20, 0.21, 0.23, 1), 0.45)
    grey = X.mat("Plinth", **{"Base Color": (0.62, 0.63, 0.65, 1), "Roughness": 0.55})
    studio = X.mat("Studio", **{"Base Color": (0.80, 0.80, 0.79, 1), "Roughness": 0.75})

    X.box((0, 4, -0.05), (40, 40, 0.1), studio)                        # floor
    X.box((0, 6.0, 6), (40, 0.1, 14), studio)                          # back wall
    X.box((0, PL_Y, PL_H / 2), (PL_W, PL_D, PL_H), grey, bevel=0.02)   # plinth
    logo_front(PL_Y - PL_D / 2 - 0.004, PL_H / 2, 0.085)

    # the stand: a post behind the pulley, an arm to the axle, the pulley (two flanges round a grooved wheel)
    post_y = PL_Y
    X.box((0, post_y, (PL_H + ZP + 0.22) / 2), (0.08, 0.08, ZP + 0.22 - PL_H), mats["frame"], bevel=0.008)
    X.box((0, post_y / 2, ZP), (0.06, post_y, 0.06), mats["frame"], bevel=0.006)
    # a spoked wheel, not a disc: grooved rim (two flanges round the rope), hub; the spokes turn with the rope (set_pose)
    ring((0, 0, ZP), RP - 0.03, 0.03, mats["alu"])
    for dy in (-0.035, 0.035):
        ring((0, dy, ZP), RP, 0.014, mats["alu"])
    for r, d, m in ((0.085, 0.10, mats["frame"]), (0.035, 0.13, mats["alu"])):
        cyl_y((0, 0, ZP), r, d, m, verts=48)
    # the rope over the top of the wheel (it does not move with the poses: it slides in the groove)
    pts = [Vector((RP * math.cos(math.pi * i / 40), 0, ZP + RP * math.sin(math.pi * i / 40))) for i in range(41)]
    for a, b in zip(pts, pts[1:]):
        X.seg(a, b, 0.012, mats["rope"])

    for nm, loc, e, size in (("Key", (-4.0, -6.0, 5.5), 1100, 2.5), ("Fill", (5.0, -6.0, 2.5), 300, 4.0),
                             ("Rim", (2.5, 4.5, 4.5), 900, 2.0), ("Rim2", (-3.0, 4.5, 3.0), 500, 2.0)):
        ld = bpy.data.lights.new(nm, 'AREA')
        ld.energy, ld.size = e, size
        lo = bpy.data.objects.new(nm, ld)
        lo.location = loc
        lo.rotation_euler = (Vector((0, 0, 1.6)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        sc.collection.objects.link(lo)
    wd = bpy.data.worlds.new("W")
    wd.use_nodes = True
    wd.node_tree.nodes["Background"].inputs[0].default_value = (0.85, 0.86, 0.88, 1)
    wd.node_tree.nodes["Background"].inputs[1].default_value = 0.25
    sc.world = wd

    cam = bpy.data.cameras.new("Cam")
    co = bpy.data.objects.new("Cam", cam)
    sc.collection.objects.link(co)
    sc.camera = co
    pos, look = Vector((0, -CAM_D, CAM_Z)), Vector((0, 0, CAM_Z))
    co.location = pos
    co.rotation_euler = (look - pos).to_track_quat('-Z', 'Y').to_euler()
    cam.sensor_fit = 'VERTICAL'
    cam.sensor_height = 36
    cam.lens = CAM_LENS

    r = sc.render
    r.resolution_x, r.resolution_y = RES
    r.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = 96
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.use_denoising = True
    sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    sc.cycles.max_bounces = 6
    try:
        sc.view_settings.view_transform = 'AgX'
        sc.view_settings.look = 'AgX - Base Contrast'
    except TypeError:
        pass
    sc.view_settings.exposure = -0.3
    r.image_settings.file_format = 'JPEG'
    r.image_settings.quality = 94
    S.update(mats=mats, dyn=[])
    return sc


def char(col, feet, lean, hands, mood, mats, **kw):
    """X.character pairs feet / hands with its -x / +x sides: sort them by x so limbs never cross"""
    return X.character(col, tuple(sorted(feet, key=lambda v: v.x)), lean, tuple(sorted(hands, key=lambda v: v.x)),
                       mood, mats, **kw)


def mass(top, side, mats):
    c = top - Z * side / 2
    X.box(c, (side, side, side), mats["mass"], bevel=0.012)
    ring(top + Z * 0.03, 0.03, 0.008, mats["alu"])                     # top eye (the rope)
    ring(c - Z * (side / 2 + 0.03), 0.03, 0.008, mats["alu"])         # bottom eye (green holds it)


def set_pose(p):
    for o in S["dyn"]:
        bpy.data.objects.remove(o, do_unlink=True)
    before = set(bpy.data.objects)
    mats, k = S["mats"], int(p["k"])
    G = geo(k)
    ph = 2 * math.pi * k / FPS / 1.3                                   # a 1.3 s heave / sway cycle
    turn = -travel(k) / RP                                             # the wheel rolls with the rope (clockwise: m2 goes down)
    for i in range(6):
        a = math.pi * i / 3 + turn
        d = Vector((math.cos(a), 0, math.sin(a)))
        X.seg(Vector((0, 0, ZP)) + 0.08 * d, Vector((0, 0, ZP)) + (RP - 0.05) * d, 0.02, mats["alu"])
    for side, top, sz, i in ((-1, G["top1"], S1, 1), (1, G["top2"], S2, 2)):
        mass(top, sz, mats)
        # the strand: from the wheel's side down to the mass's top eye
        X.seg(Vector((side * RP, 0, ZP)), top + Z * 0.05, 0.012, mats["rope"], caps=False)
        # yellow rides the mass and hauls on the strand: the rope pulls the mass up (tension T, same on both sides)
        w = 0.05 * math.sin(ph + (0 if i == 1 else math.pi))
        fy = -0.06
        feet = (top + Vector((-0.08, fy, 0.0)), top + Vector((0.08, fy, 0.0)))
        grip = top + Z * (0.74 + 0.03 * math.sin(ph + (0 if i == 1 else math.pi)))
        hands = (grip + Vector((-0.035, -0.035, 0.03)), grip + Vector((0.035, -0.035, -0.03)))
        lean = (Z + XA * (-side) * (0.10 + w)).normalized()             # leans away from the pulley's centre line
        char("yellow", feet, lean, hands, "strain", mats, height=0.22, r=0.15, gaze=0.0)
        # green hangs under the mass, straight down, a slow sway: the weight (bigger under the heavy mass)
        r_g, h_g = (0.115, 0.15) if i == 1 else (0.145, 0.19)
        sw = math.radians(5) * math.sin(ph * 0.8 + i)
        gh = top - Z * (sz + 0.06)
        down = Vector((math.sin(sw), 0, -math.cos(sw)))
        drop = 0.20 + h_g + 2 * r_g + 0.04
        fc = gh + down * drop
        char("green", (fc - XA * r_g * 0.7, fc + XA * r_g * 0.7), -down,
             (gh + Vector((-0.04, -0.03, 0.02)), gh + Vector((0.04, -0.03, -0.01))),
             "worried" if i == 1 else "angry", mats, height=h_g, r=r_g)
    S["dyn"] = list(set(bpy.data.objects) - before)


def proj_all(sc):
    def px(q):
        v = world_to_camera_view(sc, sc.camera, Vector(q))
        return [round(v.x * RES[0], 1), round((1 - v.y) * RES[1], 1)]
    poses = {}
    for p in pose_list():
        G = geo(p["k"])
        c1, c2 = G["c1"] + Vector((0, ARROW_Y, 0)), G["c2"] + Vector((0, ARROW_Y, 0))
        poses[p["key"]] = {"c1": px(c1), "c2": px(c2)}
    c = Vector((0, ARROW_Y, CAM_Z))
    ppm = round(px(c + Z)[1] - px(c)[1], 2) * -1                       # screen px per metre (up)
    return {"poses": poses, "ppm": ppm, "pulley": px(Vector((0, 0, ZP))), "rp": round(RP * ppm, 1),
            "s1": round(S1 * ppm, 1), "s2": round(S2 * ppm, 1), "logo": px(Vector((0, PL_Y - PL_D / 2, PL_H / 2)))}


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="work/stills")
    ap.add_argument("--keys", default="f000,f090,f180,f300")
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
