"""Explainer kit (Instagram, Breakpoint Lab · Explainers): everything the explainer scenes share, built once.

A new explainer is a small "system module" (tools/blender/explainers/<name>.py), not a new scene from scratch. The module
says what is specific to its system and the kit does the rest:

    NPOSE = 360                       # poses, one per video frame (12 s at 30 fps): the engine never blends two images
    CAMERA = dict(z=1.9, d=12.5, lens=60)   # looks horizontally at height z from distance d (long lens, product look)
    def build(K): ...                 # the static parts (K.box, K.ring, K.cyl_y, K.mats...)
    def pose(K, k): ...               # the moving parts and the characters of pose k (removed before the next pose)
    def anchors(k): {name: point}     # world points the engine draws from (a body's centre, a direction tip...)
    def extra(K): {...}               # optional static screen data for the engine (projected by K.px)
    if __name__ == "__main__": K.main(sys.modules[__name__])

Shared, identical in every episode (the look of Explainer 01 and 02):
  studio (light grey floor and back wall), the plinth with the BREAKPOINT LAB logo on its front, the four-light rig, AgX,
  Cycles CPU + OIDN, the toy materials and the force characters (yellow F / T, red f, blue N, green mg) with their faces.
The physics of the motion lives in the module (computed from the same law the video shows); the arrows and the equations
are drawn by engine/explainer_kit.html from the config, and tools/explainer_check.py checks them before any render.

    blender -b -P tools/blender/explainers/elevator.py -- --out work/stills --keys f000,f120,f300 --samples 64
    blender -b -P tools/blender/explainers/elevator.py -- --poses work/timeline.json --out work/bscene --range 0-17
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
import explainer_spin as _SP                     # noqa: E402,F401  (adds the happy / smug / shock faces to X.face)

RES = (1080, 1920)
FPS = 30
Z = Vector((0, 0, 1))
XA = Vector((1, 0, 0))
ARROW_Y = -0.45                                  # the plane the engine's arrows are anchored in (in front of everything)


class Kit:
    """the shared set, materials and helpers; one per Blender run"""
    X = X
    Z, XA = Z, XA

    def __init__(self):
        self.mats = {}
        self.dyn = []
        self.sc = None
        self.mod = None

    # ------------------------------------------------------------ materials
    @staticmethod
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

    def _materials(self):
        m = {k: X.toy(k, v) for k, v in X.COLS.items()}
        m["eye"] = X.mat("Eye", **{"Base Color": (0.92, 0.92, 0.90, 1), "Roughness": 0.15, "Coat Weight": 0.5})
        m["pupil"] = X.mat("Pupil", **{"Base Color": (0.02, 0.02, 0.025, 1), "Roughness": 0.1})
        m["mouth"] = X.mat("Mouth", **{"Base Color": (0.10, 0.02, 0.02, 1), "Roughness": 0.4})
        m["rope"] = X.mat("Rope", **{"Base Color": (0.30, 0.20, 0.10, 1), "Roughness": 0.8})
        m["mass"] = self.steel("MassSteel", (0.10, 0.105, 0.115, 1), 0.38)   # dark: reads on the light studio
        m["alu"] = self.steel("Alu", (0.80, 0.81, 0.83, 1), 0.30)
        m["frame"] = self.steel("Frame", (0.20, 0.21, 0.23, 1), 0.45)
        m["wood"] = X.wood_mat()
        m["plinth"] = X.mat("Plinth", **{"Base Color": (0.62, 0.63, 0.65, 1), "Roughness": 0.55})
        m["studio"] = X.mat("Studio", **{"Base Color": (0.80, 0.80, 0.79, 1), "Roughness": 0.75})
        self.mats = m

    # ------------------------------------------------------------ geometry helpers
    box = staticmethod(X.box)
    seg = staticmethod(X.seg)
    ball = staticmethod(X.ball)
    capsule = staticmethod(X.capsule)

    @staticmethod
    def cyl_y(loc, r, depth, m, verts=96):
        """a disc / cylinder whose axis is the camera axis (y)"""
        bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=depth, location=loc, rotation=(math.pi / 2, 0, 0))
        o = bpy.context.object
        md = o.modifiers.new("Bevel", 'BEVEL')
        md.width = min(0.006, depth / 4)
        md.segments = 2
        return X._fin(o, m)

    @staticmethod
    def ring(loc, r, minor, m, axis='Y'):
        rot = (math.pi / 2, 0, 0) if axis == 'Y' else ((0, math.pi / 2, 0) if axis == 'X' else (0, 0, 0))
        bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=minor, major_segments=48, minor_segments=12,
                                         location=loc, rotation=rot)
        return X._fin(bpy.context.object, m)

    @staticmethod
    def char(col, feet, lean, hands, mood, mats, **kw):
        """X.character pairs feet / hands with its -x / +x sides: sorted by x, the limbs never cross"""
        return X.character(col, tuple(sorted(feet, key=lambda v: v.x)), lean,
                           tuple(sorted(hands, key=lambda v: v.x)), mood, mats, **kw)

    def hanging_green(self, hook, r, h, mood, sway_deg=0.0):
        """green (the weight) hangs from a hook point by both hands, straight down (a slow sway if sway_deg)"""
        sw = math.radians(sway_deg)
        down = Vector((math.sin(sw), 0, -math.cos(sw)))
        fc = hook + down * (0.20 + h + 2 * r + 0.04)
        return self.char("green", (fc - XA * r * 0.7, fc + XA * r * 0.7), -down,
                         (hook + Vector((-0.04, -0.03, 0.02)), hook + Vector((0.04, -0.03, -0.01))), mood, self.mats,
                         height=h, r=r)

    def squeezed_blue(self, centre, width, thick, mood="tired"):
        """blue (the normal force) lies flat, squeezed between a support and the object above, palms pushing up"""
        m = self.mats
        X.capsule(centre, XA, width, thick / 2, m["blue"])
        for s in (-0.3, 0.3):
            hand = centre + XA * s * width * 1.6 + Z * (thick / 2 - 0.02) + Vector((0, -0.17, 0))
            X.seg(centre + XA * s * width * 1.2 + Vector((0, -0.08, 0)), hand, 0.04, m["blue"])
            X.ball(hand, 0.06, m["blue"], scale=(1.3, 1.3, 0.6))
        X.face(centre, Z, Vector((0, -1, 0)), XA, thick / 2, mood, m, lid=m["blue"])

    @staticmethod
    def logo(y, z, size):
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
        return o

    # ------------------------------------------------------------ the shared set
    def build_set(self, camera, plinth=None):
        """studio, plinth with the logo, lights, camera, render settings (the look of Explainer 01 / 02)"""
        bpy.ops.wm.read_factory_settings(use_empty=True)
        sc = bpy.context.scene
        self.sc = sc
        self._materials()
        m = self.mats
        X.box((0, 4, -0.05), (40, 40, 0.1), m["studio"])                       # floor
        X.box((0, 6.0, 6), (40, 0.1, 14), m["studio"])                         # back wall
        p = dict(w=1.5, d=0.5, h=0.30, y=0.75, logo=0.13)
        if plinth is not False:                                              # a module may carry the logo itself (PLINTH = False)
            p.update(plinth or {})
            X.box((0, p["y"], p["h"] / 2), (p["w"], p["d"], p["h"]), m["plinth"], bevel=0.02)
            self.logo(p["y"] - p["d"] / 2 - 0.004, p["h"] / 2, p["logo"])
        self.plinth = p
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
        cam.sensor_fit = 'VERTICAL'
        cam.sensor_height = 36
        self.cam0 = dict(camera)
        self.set_camera(0)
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
        return sc

    def set_camera(self, k):
        """camera of pose k: horizontal view; an optional slow push-in (push = fraction of the distance by the last pose)"""
        c = dict(self.cam0)
        if self.mod is not None and hasattr(self.mod, "camera_at"):       # a module may move the camera (slow, smooth)
            c.update(self.mod.camera_at(k))
        n = max(1, c.get("npose", 360) - 1)
        f = (k / n) if c.get("push") else 0.0
        f = f * f * (3 - 2 * f)                                               # smooth start and end
        d = c["d"] * (1 - c.get("push", 0.0) * f)
        z = c["z"] + (c.get("push_z", c["z"]) - c["z"]) * f
        x = c.get("x", 0.0)
        co = self.sc.camera
        pos, look = Vector((x, -d, z)), Vector((x, 0, z))
        co.location = pos
        co.rotation_euler = (look - pos).to_track_quat('-Z', 'Y').to_euler()
        co.data.lens = c["lens"]
        bpy.context.view_layer.update()

    def px(self, q):
        v = world_to_camera_view(self.sc, self.sc.camera, Vector(q))
        return [round(v.x * RES[0], 1), round((1 - v.y) * RES[1], 1)]

    # ------------------------------------------------------------ poses
    def clear_dyn(self):
        for o in self.dyn:
            bpy.data.objects.remove(o, do_unlink=True)
        self.dyn = []

    def run_pose(self, mod, k):
        self.clear_dyn()
        before = set(bpy.data.objects)
        mod.pose(self, k)
        self.dyn = list(set(bpy.data.objects) - before)
        self.set_camera(k)

    def proj(self, mod):
        """screen positions for every pose: each anchor, moved into the arrow plane (in front of everything)"""
        poses = {}
        n = getattr(mod, "NPOSE", 360)
        for k in range(n):
            self.set_camera(k)
            A = mod.anchors(k)
            poses[f"f{k:03d}"] = {name: self.px(Vector(p) + Vector((0, ARROW_Y, 0))) for name, p in A.items()}
        self.set_camera(0)
        c = Vector((0, ARROW_Y, self.cam0["z"]))
        out = {"poses": poses, "ppm": round(self.px(c)[1] - self.px(c + Z)[1], 2)}
        if hasattr(mod, "extra"):
            out.update(mod.extra(self))
        return out


def main(mod):
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="work/stills")
    ap.add_argument("--keys", default="f000,f120,f300")
    ap.add_argument("--poses", default="")
    ap.add_argument("--range", default="")
    ap.add_argument("--samples", type=int, default=96)
    ap.add_argument("--pct", type=int, default=100)
    ap.add_argument("--proj-only", action="store_true")
    a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:])
    K = Kit()
    K.mod = mod
    cam = dict(mod.CAMERA)
    cam["npose"] = getattr(mod, "NPOSE", 360)
    sc = K.build_set(cam, getattr(mod, "PLINTH", None))
    mod.build(K)
    sc.cycles.samples = a.samples
    sc.render.resolution_percentage = a.pct
    out = os.path.abspath(a.out)
    os.makedirs(out, exist_ok=True)
    n = getattr(mod, "NPOSE", 360)
    allp = {f"f{k:03d}": {"key": f"f{k:03d}", "k": k} for k in range(n)}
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
        K.run_pose(mod, int(p["k"]))
        sc.render.filepath = os.path.join(out, p["key"] + ".jpg")
        bpy.ops.render.render(write_still=True)
        print("rendered", p["key"], flush=True)
    pj = K.proj(mod)
    json.dump(pj, open(os.path.join(out, "proj.json"), "w"))
    print("proj written", len(pj["poses"]), flush=True)
