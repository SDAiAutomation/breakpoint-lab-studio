"""Breakpoint Lab - episode 020 in Blender (Cycles): how many dominoes to topple a skyscraper?

Same pipeline as crash_scene.py: engine/dominoes.html simulates the chain (one angle per domino), lays out the video
and says which pose each frame shows; this script renders one image per different pose.

  blender -b -P tools/blender/domino_scene.py -- --poses work/timeline.json --out work/bscene --range 0-17

Scene: an open, flat plain of light concrete under a clear sky and a low sun (sun and sky light the scene the same way
at every scale, so a 5 mm domino and a 426 m domino look alike: only the things around them tell the size).
29 classic dominoes (glossy black, white pips), each 1.5x the previous one (Whitehead 1983), from 5 mm to 426 m.
Scale references beside the chain: a coin (domino 2), a mug (domino 9), a car (domino 16), a house (domino 21) and a
skyscraper with a few lower towers (domino 29). The BREAKPOINT LAB base stands beside the chain at five scales, so it
is in every wide shot whatever the zoom. The camera follows the wave from behind and to the side, its distance
proportional to the size of the falling domino.

pose = {w wave time, cw camera wave time, z camera distance factor, a [29 angles, rad]}
"""
import math
import os
import random
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lab_set import add_logo_base   # noqa: E402  (the BREAKPOINT LAB base, same in every scene)

SCENE = "BL_domino"
R, H0, N = 1.5, 0.005, 29            # same numbers as engine/dominoes.html
TH, GAP, WID = 0.20, 0.55, 0.50      # thickness, gap, width (domino heights)


def h_n(n):
    return H0 * R ** n


def xb(n):
    return (TH + GAP) * H0 * (R ** n - 1) / (R - 1)


# ---------------------------------------------------------------- materials
def _set(b, k, v):
    if k in b.inputs:
        b.inputs[k].default_value = v


def mat(name, **kw):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    for k, v in kw.items():
        _set(b, k, v)
    return m


def rough_var(m, lo, hi, scale=8.0, bump=0.0, col=None, detail=8.0, coord="Object"):
    """roughness never constant (house rule), optional bump and colour variation"""
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = scale
    nz.inputs["Detail"].default_value = detail
    nt.links.new(tc.outputs[coord], nz.inputs["Vector"])
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["To Min"].default_value = lo
    mr.inputs["To Max"].default_value = hi
    nt.links.new(nz.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], b.inputs["Roughness"])
    if bump:
        bp = nt.nodes.new("ShaderNodeBump")
        bp.inputs["Strength"].default_value = bump
        nt.links.new(nz.outputs["Fac"], bp.inputs["Height"])
        nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    if col:
        rp = nt.nodes.new("ShaderNodeValToRGB")
        rp.color_ramp.elements[0].color = col[0]
        rp.color_ramp.elements[1].color = col[1]
        nt.links.new(nz.outputs["Fac"], rp.inputs["Fac"])
        nt.links.new(rp.outputs["Color"], b.inputs["Base Color"])
    return m


def ground_mat():
    """light concrete with detail at every scale (fBm from ~50 m features down to ~2 mm): looks the same whatever the zoom"""
    m = mat("BL_Ground", **{"Roughness": 0.7, "Specular IOR Level": 0.4})
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 0.02
    nz.inputs["Detail"].default_value = 15.0
    nz.inputs["Roughness"].default_value = 0.62
    if "Lacunarity" in nz.inputs:
        nz.inputs["Lacunarity"].default_value = 2.0
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    rp = nt.nodes.new("ShaderNodeValToRGB")
    rp.color_ramp.elements[0].position = 0.3
    rp.color_ramp.elements[0].color = (0.30, 0.295, 0.28, 1)
    rp.color_ramp.elements[1].position = 0.7
    rp.color_ramp.elements[1].color = (0.48, 0.47, 0.45, 1)
    nt.links.new(nz.outputs["Fac"], rp.inputs["Fac"])
    nt.links.new(rp.outputs["Color"], b.inputs["Base Color"])
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["To Min"].default_value = 0.55
    mr.inputs["To Max"].default_value = 0.85
    nt.links.new(nz.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], b.inputs["Roughness"])
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = 0.08
    nt.links.new(nz.outputs["Fac"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def tower_mat(name, glass, frame, scale):
    """curtain wall: a grid of dark glass panes (varied) in light mullions (object space, floors ~4 m)"""
    m = mat(name, **{"Roughness": 0.15, "Metallic": 0.0, "Specular IOR Level": 0.8})
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    br = nt.nodes.new("ShaderNodeTexBrick")
    br.offset = 0.0
    br.inputs["Scale"].default_value = scale
    br.inputs["Mortar Size"].default_value = 0.035
    br.inputs["Brick Width"].default_value = 0.5
    br.inputs["Row Height"].default_value = 1.0
    br.inputs["Color1"].default_value = glass[0]
    br.inputs["Color2"].default_value = glass[1]
    br.inputs["Mortar"].default_value = frame
    nt.links.new(tc.outputs["Object"], br.inputs["Vector"])
    nt.links.new(br.outputs["Color"], b.inputs["Base Color"])
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["To Min"].default_value = 0.08
    mr.inputs["To Max"].default_value = 0.55
    nt.links.new(br.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], b.inputs["Roughness"])
    return m


# ---------------------------------------------------------------- helpers
def _link(sc, o, name):
    o.name = name
    o["bb"] = name
    for c in list(o.users_collection):
        c.objects.unlink(o)
    sc.collection.objects.link(o)
    return o


def box(sc, name, size, loc, m, bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object
    o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    if bevel:
        md = o.modifiers.new("Bevel", 'BEVEL')
        md.width = bevel
        md.segments = 3
        md.limit_method = 'NONE'
    o.data.materials.append(m)
    return _link(sc, o, name)


# ---------------------------------------------------------------- dominoes
PIPS = {0: [], 1: [(0, 0)], 2: [(-1, 1), (1, -1)], 3: [(-1, 1), (0, 0), (1, -1)], 4: [(-1, 1), (1, 1), (-1, -1), (1, -1)],
        5: [(-1, 1), (1, 1), (0, 0), (-1, -1), (1, -1)], 6: [(-1, 1), (1, 1), (-1, 0), (1, 0), (-1, -1), (1, -1)]}
PAIRS = [(6, 6), (5, 3), (4, 2), (6, 1), (3, 3), (5, 5), (2, 6), (4, 4), (1, 5)]


def domino_mesh(top, bot, body, pip):
    """unit domino (height 1): x in [-TH, 0] (front face at x = 0, the pivot edge), y in [-WID/2, WID/2], z in [0, 1];
    the pips and the divider sit on the back face (x = -TH, towards the camera)"""
    bpy.ops.mesh.primitive_cube_add(size=1, location=(-TH / 2, 0, 0.5))
    o = bpy.context.object
    o.scale = (TH, WID, 1.0)
    bpy.ops.object.transform_apply(scale=True)
    md = o.modifiers.new("Bevel", 'BEVEL')
    md.width = 0.022
    md.segments = 4
    md.limit_method = 'NONE'
    bpy.ops.object.modifier_apply(modifier="Bevel")
    o.data.materials.append(body)
    for p in o.data.polygons:
        p.use_smooth = True
    parts = [o]
    sp = 0.115
    for half, n in ((0.75, top), (0.25, bot)):
        for (u, v) in PIPS[n]:
            bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.042, depth=0.012,
                                                location=(-TH - 0.002, u * sp, half + v * sp), rotation=(0, math.pi / 2, 0))
            d = bpy.context.object
            d.data.materials.append(pip)
            parts.append(d)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(-TH - 0.002, 0, 0.5))
    dv = bpy.context.object
    dv.scale = (0.008, WID * 0.78, 0.014)
    bpy.ops.object.transform_apply(scale=True)
    dv.data.materials.append(pip)
    parts.append(dv)
    bpy.ops.object.select_all(action='DESELECT')
    for p in parts:
        p.select_set(True)
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.join()
    me = bpy.context.object.data
    bpy.data.objects.remove(bpy.context.object, do_unlink=True)
    return me


def build_dominoes(sc):
    body = mat("BL_DominoBody", **{"Base Color": (0.012, 0.012, 0.014, 1), "Coat Weight": 0.6, "Coat Roughness": 0.08,
                                   "Specular IOR Level": 0.5})
    rough_var(body, 0.18, 0.30, 6.0)
    pip = rough_var(mat("BL_DominoPip", **{"Base Color": (0.82, 0.80, 0.74, 1)}), 0.3, 0.45, 20.0)
    meshes = [domino_mesh(t, b, body, pip) for (t, b) in PAIRS]
    for n in range(N):
        o = bpy.data.objects.new(f"Domino{n:02d}", meshes[n % len(meshes)])
        sc.collection.objects.link(o)
        h = h_n(n)
        o.scale = (h, h, h)
        o.location = (xb(n) + TH * h, 0.0, 0.0)
        o["bb"] = o.name


# ---------------------------------------------------------------- scale references
def ref_coin(sc, n):
    brass = rough_var(mat("BL_Coin", **{"Base Color": (0.80, 0.62, 0.30, 1), "Metallic": 1.0}), 0.22, 0.38, 900.0, 0.1)
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=0.0116, depth=0.0023,
                                        location=(xb(n) + 0.002, -0.017, 0.00115))     # near side, flat on the ground
    o = bpy.context.object
    o.data.materials.append(brass)
    md = o.modifiers.new("Bevel", 'BEVEL')
    md.width = 0.0004
    md.segments = 2
    return _link(sc, o, "RefCoin")


def ref_mug(sc, n):
    cer = rough_var(mat("BL_Mug", **{"Base Color": (0.80, 0.33, 0.12, 1), "Coat Weight": 0.5}), 0.12, 0.22, 60.0)
    x, y = xb(n) + 0.06, 0.15
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=0.041, depth=0.095, location=(x, y, 0.0475))
    o = bpy.context.object
    o.data.materials.append(cer)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.026, minor_radius=0.006, location=(x, y - 0.045, 0.05),
                                     rotation=(0, math.pi / 2, 0))
    hd = bpy.context.object
    hd.data.materials.append(cer)
    bpy.ops.object.select_all(action='DESELECT')
    o.select_set(True)
    hd.select_set(True)
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.join()
    for p in o.data.polygons:
        p.use_smooth = abs(p.normal.z) < 0.9
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.0365, depth=0.0006, location=(x, y, 0.0951))
    cf = bpy.context.object                      # coffee surface, just inside the rim
    cf.data.materials.append(mat("BL_Coffee", **{"Base Color": (0.05, 0.025, 0.012, 1), "Roughness": 0.05}))
    _link(sc, cf, "RefCoffee")
    return _link(sc, o, "RefMug")


def ref_car(sc, n):
    try:
        from crash_scene import build_car, HW, WR
    except Exception as e:                           # never block the render for a reference object
        print("car reference skipped:", e)
        return None
    body, wheels, extra = build_car(sc, "A", (0.42, 0.03, 0.02, 1))
    for ch in body.children:
        if "ax" in ch:
            ch.location = (ch["ax"], ch["side"] * (HW - 0.12), WR)
    body.location = (xb(n) + 0.6, 3.0, 0.0)
    body.rotation_euler = (0, 0, math.radians(-8))
    return body


def ref_house(sc, n):
    wall = rough_var(mat("BL_HouseWall", **{"Base Color": (0.72, 0.68, 0.60, 1)}), 0.75, 0.9, 1.5, 0.05)
    roof = rough_var(mat("BL_HouseRoof", **{"Base Color": (0.30, 0.10, 0.07, 1)}), 0.6, 0.8, 3.0, 0.1)
    x, y = xb(n) + 4.0, 21.0
    box(sc, "HouseBody", (10.0, 8.0, 6.0), (x, y, 3.0), wall, 0.03)
    rf = box(sc, "HouseRoof", (10.8, 6.0, 6.0), (x, y, 6.0), roof, 0.03)   # a prism roof: a square turned 45 deg
    rf.rotation_euler = (math.pi / 4, 0, 0)
    win = mat("BL_HouseWin", **{"Base Color": (0.05, 0.07, 0.09, 1), "Roughness": 0.05})
    for k in range(4):
        box(sc, f"HouseWin{k}", (1.4, 0.1, 1.4), (x - 3.5 + k * 2.3, y - 4.02, 3.4), win)
    box(sc, "HouseDoor", (1.1, 0.1, 2.2), (x + 3.6, y - 4.02, 1.1), mat("BL_HouseDoor", **{"Base Color": (0.15, 0.08, 0.04, 1), "Roughness": 0.5}))


def ref_city(sc, n):
    """a generic skyscraper (about 400 m with its spire) beside domino 29, and a few lower towers around it"""
    h = h_n(n)
    x0, y0 = xb(n) - 0.5 * h, -1.3 * h                  # near side, just behind the giant: beside it on screen
    tm = tower_mat("BL_Tower", ((0.05, 0.08, 0.12, 1), (0.09, 0.12, 0.16, 1)), (0.55, 0.56, 0.57, 1), 0.12)
    tm2 = tower_mat("BL_Tower2", ((0.10, 0.10, 0.11, 1), (0.16, 0.15, 0.14, 1)), (0.62, 0.58, 0.52, 1), 0.10)
    stone = rough_var(mat("BL_TowerStone", **{"Base Color": (0.55, 0.52, 0.47, 1)}), 0.7, 0.9, 0.05)
    tiers = [(80, 80, 60), (64, 64, 170), (50, 50, 100), (34, 34, 40), (18, 18, 18)]
    z = 0.0
    for i, (sx, sy, sz) in enumerate(tiers):
        box(sc, f"Tower{i}", (sx, sy, sz), (x0, y0, z + sz / 2), tm if i < 4 else stone, 0.4)
        z += sz
    bpy.ops.mesh.primitive_cone_add(vertices=16, radius1=4.0, radius2=0.4, depth=12.0, location=(x0, y0, z + 6.0))
    sp = bpy.context.object
    sp.data.materials.append(stone)
    _link(sc, sp, "TowerSpire")
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.8, depth=40.0, location=(x0, y0, z + 12.0 + 20.0))
    an = bpy.context.object
    an.data.materials.append(stone)
    _link(sc, an, "TowerAntenna")
    rnd = random.Random(20)
    for k in range(14):
        a = rnd.uniform(0, 2 * math.pi)
        d = rnd.uniform(130, 420)
        bx, by = x0 + 120 + abs(d * math.cos(a)), y0 - 40 - abs(d * math.sin(a)) * 0.8   # further out, never in front of the chain
        if by > -0.75 * h:
            continue
        hh = rnd.uniform(40, 170)
        ww = rnd.uniform(30, 55)
        box(sc, f"Block{k}", (ww, ww * rnd.uniform(0.8, 1.3), hh), (bx, by, hh / 2), tm2 if k % 2 else tm, 0.3)


LOGO_K = (5.0, 4.0, -60.0, 1.5)     # base n: x = xb(n) + 5 h, y = 4 h (far side), turned to the camera, 1.5x size


def logo_bases(sc, idx):
    """the BREAKPOINT LAB base, at the scale of each wide shot (pose["logo"] = the domino it stands by): a base far
    bigger than the shot would loom on the horizon, so each one only shows in its own shots"""
    xk, yk, rot, s = LOGO_K
    for n in idx:
        h = h_n(n)
        emp = bpy.data.objects.new(f"LabRig{n}", None)
        sc.collection.objects.link(emp)
        before = set(sc.objects)
        add_logo_base(sc, width=1.25, height=0.20, depth=0.45, top_z=0.20)
        new = [o for o in sc.objects if o not in before]
        for o in new:
            o.name = f"{o.name.split('.')[0]}_{n}"
            o.parent = emp
            o["logo_of"] = n
        emp.scale = (s * h, s * h, s * h)
        emp.location = (xb(n) + xk * h, yk * h, 0.0)
        emp.rotation_euler = (0, 0, math.radians(rot))


# ---------------------------------------------------------------- build
def build(res=(1080, 1920), logos=()):
    sc = bpy.data.scenes.get(SCENE) or bpy.data.scenes.new(SCENE)
    if bpy.context.window:
        bpy.context.window.scene = sc
    for o in list(sc.collection.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = 96
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.use_denoising = True
    try:
        sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    except Exception:
        pass
    sc.cycles.max_bounces = 6
    sc.render.resolution_x, sc.render.resolution_y = res
    try:
        sc.view_settings.view_transform = 'AgX'
        sc.view_settings.look = 'AgX - Medium High Contrast'
        sc.view_settings.exposure = -0.3
    except Exception:
        pass
    # sky: a gradient on the view direction (horizon pale, zenith blue)
    world = bpy.data.worlds.get("BL_DominoWorld") or bpy.data.worlds.new("BL_DominoWorld")
    world.use_nodes = True
    nt = world.node_tree
    bg = nt.nodes["Background"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    rp = nt.nodes.new("ShaderNodeValToRGB")
    rp.color_ramp.elements[0].position = 0.0
    rp.color_ramp.elements[0].color = (0.62, 0.70, 0.80, 1)
    rp.color_ramp.elements[1].position = 0.45
    rp.color_ramp.elements[1].color = (0.18, 0.36, 0.72, 1)
    nt.links.new(sep.outputs[2], rp.inputs["Fac"])
    nt.links.new(rp.outputs["Color"], bg.inputs[0])
    bg.inputs[1].default_value = 1.0
    sc.world = world
    # sun: low, from behind-left of the camera (lights the faces towards the camera, long shadows forward-right)
    sd = bpy.data.lights.new("Sun", 'SUN')
    sd.energy = 4.2
    sd.angle = math.radians(0.8)
    sd.color = (1.0, 0.96, 0.90)
    so = bpy.data.objects.new("Sun", sd)
    so.rotation_euler = (math.radians(52), 0, math.radians(-62))
    sc.collection.objects.link(so)
    # ground: a big plain
    bpy.ops.mesh.primitive_plane_add(size=1, location=(800, 0, 0))
    fl = bpy.context.object
    fl.scale = (40000, 40000, 1)
    bpy.ops.object.transform_apply(scale=True)
    fl.data.materials.append(ground_mat())
    _link(sc, fl, "Ground")
    build_dominoes(sc)
    ref_coin(sc, 2)
    ref_mug(sc, 8)
    ref_car(sc, 15)
    ref_house(sc, 20)
    ref_city(sc, 28)
    logo_bases(sc, sorted(set(int(n) for n in logos if int(n) >= 0)))
    cd = bpy.data.cameras.new("Cam")
    cam = bpy.data.objects.new("Cam", cd)
    sc.collection.objects.link(cam)
    sc.camera = cam
    cd.sensor_fit = 'VERTICAL'
    cd.sensor_height = 24.0
    return sc


# ---------------------------------------------------------------- pose
CAM_OFF = Vector((-7.0, -3.5, 1.3))      # camera position relative to the aim point, in domino heights (checked with a
                                         # projection of every pose: the chain stays between y 820 and 1400, left of the app buttons)
LENS = 32.0


def set_camera(sc, cw, z):
    S = H0 * R ** cw
    tgt = Vector((xb(cw) + 0.6 * S, 0.0, 0.9 * S))
    loc = tgt + CAM_OFF * (S * z)
    cam = sc.objects["Cam"]
    cam.location = loc
    cam.rotation_euler = (tgt - loc).to_track_quat('-Z', 'Y').to_euler()
    cam.data.lens = LENS
    cam.data.clip_start = max(1e-5, 0.02 * S)
    cam.data.clip_end = max(50.0, 6000.0 * S * z)


def set_pose(p, sc=None):
    sc = sc or bpy.data.scenes[SCENE]
    a = p.get("a") or [0.0] * N
    for n in range(N):
        sc.objects[f"Domino{n:02d}"].rotation_euler = (0.0, float(a[n]), 0.0)
    lg = int(p.get("logo", -1))
    for o in sc.objects:
        if "logo_of" in o:
            o.hide_render = int(o["logo_of"]) != lg
    set_camera(sc, float(p.get("cw", 0.5)), float(p.get("z", 1.0)))


def render_poses(poses, out, rng=None, samples=None, pct=100):
    os.makedirs(out, exist_ok=True)
    sc = build(logos=[p.get("logo", -1) for p in poses])
    if samples:
        sc.cycles.samples = int(samples)
    sc.render.resolution_percentage = int(pct)
    sc.render.image_settings.file_format = 'JPEG'
    sc.render.image_settings.quality = 92
    lo, hi = rng or (0, len(poses) - 1)
    for p in poses[lo:hi + 1]:
        set_pose(p, sc)
        sc.render.filepath = os.path.join(out, p["key"] + ".jpg")
        bpy.ops.render.render(write_still=True, scene=sc.name)
        print("rendered", p["key"], flush=True)


if __name__ == "__main__" and "--" in sys.argv:
    import argparse
    import json
    ap = argparse.ArgumentParser()
    ap.add_argument("--poses", required=True)
    ap.add_argument("--out", default="bscene")
    ap.add_argument("--range", default="")
    ap.add_argument("--samples", default=None)
    ap.add_argument("--pct", default=100)
    args = ap.parse_args(sys.argv[sys.argv.index("--") + 1:])
    P = json.load(open(args.poses))
    P = P["poses"] if isinstance(P, dict) else P
    rng = tuple(int(x) for x in args.range.split("-")) if args.range else None
    render_poses(P, args.out, rng, args.samples, args.pct)
