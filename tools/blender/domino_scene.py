"""Breakpoint Lab - episode 020 in Blender (Cycles): how many dominoes to topple a skyscraper?

Same pipeline as crash_scene.py: engine/dominoes.html simulates the chain (one angle per domino), lays out the video
and says which pose each frame shows; this script renders one image per different pose.

  blender -b -P tools/blender/domino_scene.py -- --poses work/timeline.json --out work/bscene --range 0-17

Scene: the Breakpoint Lab hall (same studio as episode 019: sealed concrete floor, dark walls with steel panels, a
ceiling with light panels, overhead softbox banks). Classic dominoes (glossy black, white pips), each 1.5x the previous
one (Whitehead 1983): dominoes 1-20 (5 mm to 11 m) stand in the hall; 21-29 (up to 426 m) do not fit under the roof
and are simulated on the lab's big screen (drawn by the engine on the screen of the "screen" shot), which stands on the
BREAKPOINT LAB base against the end wall. Scale references: grains of rice beside the 5 mm start (round 1), a
crash-test dummy (adult size) beside domino 16 (round 2 answer shot). In the small shots the BREAKPOINT LAB base is shown at the scale
of the shot (pose["logo"]). The camera follows the wave from behind and to the side, its distance proportional to the
size of the falling domino, always under the ceiling.

pose = {cam 'follow'|'screen', w wave time, cw camera wave time, z camera distance factor, a [angles, rad]}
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
    rp.color_ramp.elements[0].color = (0.20, 0.20, 0.195, 1)
    rp.color_ramp.elements[1].position = 0.7
    rp.color_ramp.elements[1].color = (0.32, 0.32, 0.31, 1)
    nt.links.new(nz.outputs["Fac"], rp.inputs["Fac"])
    nt.links.new(rp.outputs["Color"], b.inputs["Base Color"])
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["To Min"].default_value = 0.35
    mr.inputs["To Max"].default_value = 0.65
    nt.links.new(nz.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], b.inputs["Roughness"])
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = 0.08
    nt.links.new(nz.outputs["Fac"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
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


def emit_mat(name, col, strength):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    _set(b, "Base Color", (*col, 1))
    _set(b, "Emission Color", (*col, 1))
    _set(b, "Emission Strength", strength)
    return m


def area(sc, name, size, e, loc, rot=(0, 0, 0), sy=None):
    ld = bpy.data.lights.new(name, 'AREA')
    ld.energy = e
    ld.size = size
    if sy:
        ld.shape = 'RECTANGLE'
        ld.size_y = sy
    o = bpy.data.objects.new(name, ld)
    o.location = loc
    o.rotation_euler = rot
    sc.collection.objects.link(o)
    return o


HALL_H = 14.0                     # ceiling height: dominoes 1-20 (up to 11 m) fit under the light rigs
WALL_X = 33.0                     # end wall: the last real domino lands before it
SCR_C, SCR_S = (-8.0, 7.0), 8.0   # big screen on the end wall: centre (y, z), size 8 x 8 m, on the logo base


def build_screen(sc):
    # the lab's big screen (dominoes 21-29 are drawn on it by engine/dominoes.html), standing on the BREAKPOINT LAB
    # base and its grey post, against the end wall, facing the hall (-x)
    yc, zc = SCR_C
    bez = mat("BL_ScreenBezel", **{"Base Color": (0.03, 0.03, 0.035, 1), "Roughness": 0.35})
    box(sc, "ScreenBezel", (0.25, SCR_S + 0.5, SCR_S + 0.5), (WALL_X - 0.2, yc, zc), bez, 0.03)
    box(sc, "ScreenPanel", (0.02, SCR_S, SCR_S), (WALL_X - 0.34, yc, zc), emit_mat("BL_ScreenGlow", (0.05, 0.10, 0.16), 1.0))
    top = zc - SCR_S / 2 - 0.25
    emp = bpy.data.objects.new("ScreenBaseRig", None)
    sc.collection.objects.link(emp)
    before = set(sc.objects)
    add_logo_base(sc, width=SCR_S + 0.5, height=1.1, depth=1.4, top_z=top)
    for o in [o for o in sc.objects if o not in before]:
        o.name = f"{o.name.split('.')[0]}_screen"
        o.parent = emp
    emp.location = (WALL_X - 0.9, yc, 0.0)
    emp.rotation_euler = (0, 0, math.radians(-90))     # the logo faces the hall (-x)
    ph = top - 1.1
    box(sc, "ScreenPost", (1.3, SCR_S + 0.2, ph), (WALL_X - 0.9, yc, ph / 2),
        mat("BL_LabPost", **{"Base Color": (0.42, 0.43, 0.44, 1), "Roughness": 0.8}), 0.01)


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


def build_dominoes(sc, nd=20):
    body = mat("BL_DominoBody", **{"Base Color": (0.012, 0.012, 0.014, 1), "Coat Weight": 0.6, "Coat Roughness": 0.08,
                                   "Specular IOR Level": 0.5})
    rough_var(body, 0.18, 0.30, 6.0)
    pip = rough_var(mat("BL_DominoPip", **{"Base Color": (0.82, 0.80, 0.74, 1)}), 0.3, 0.45, 20.0)
    meshes = [domino_mesh(t, b, body, pip) for (t, b) in PAIRS]
    for n in range(nd):
        o = bpy.data.objects.new(f"Domino{n:02d}", meshes[n % len(meshes)])
        sc.collection.objects.link(o)
        h = h_n(n)
        o.scale = (h, h, h)
        o.location = (xb(n) + TH * h, 0.0, 0.0)
        o["bb"] = o.name


# ---------------------------------------------------------------- scale references
def ref_rice(sc, n):
    """three grains of rice (about 7 mm) beside domino 2: the scale of the 5 mm start"""
    rice = mat("BL_Rice", **{"Base Color": (0.86, 0.84, 0.76, 1), "Roughness": 0.35, "Subsurface Weight": 0.3})
    hh = h_n(n)
    cx, cy = xb(n) + 0.5 * hh, 1.25 * hh
    for k, (dx, dy, a) in enumerate(((0, 0, 20), (0.004, 0.0035, -35), (-0.0035, 0.004, 75))):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=1.0, location=(cx + dx, cy + dy, 0.0012))
        o = bpy.context.object
        o.scale = (0.0035, 0.0013, 0.0012)
        o.rotation_euler = (0, 0, math.radians(a))
        o.data.materials.append(rice)
        for p in o.data.polygons:
            p.use_smooth = True
        _link(sc, o, f"RefRice{k}")["ref"] = "rice"


def ref_dummy(sc, n):
    # a crash-test dummy (adult size, about 1.78 m), standing beside domino 16 at the same depth (checked by
    # projection in the round 2 answer shot): yellow body, black joints, the black/yellow target on the head
    yel = rough_var(mat("BL_DummyYellow", **{"Base Color": (0.80, 0.56, 0.04, 1), "Coat Weight": 0.3}), 0.35, 0.5, 6.0)
    blk = rough_var(mat("BL_DummyBlack", **{"Base Color": (0.03, 0.03, 0.035, 1)}), 0.4, 0.6, 6.0)
    hh = h_n(n)
    x0, y0 = xb(n) + 0.5 * hh, 1.3 * hh
    parts = []

    def cyl(r, z0, z1, dx=0.0, dy=0.0, m=yel):
        bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=r, depth=z1 - z0, location=(dx, dy, (z0 + z1) / 2))
        o = bpy.context.object
        o.data.materials.append(m)
        parts.append(o)

    def sph(r, z, dx=0.0, dy=0.0, m=yel, sz=1.0):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=r, location=(dx, dy, z))
        o = bpy.context.object
        o.scale = (1.0, 1.0, sz)
        o.data.materials.append(m)
        parts.append(o)

    for s in (-1, 1):
        cyl(0.065, 0.06, 0.48, dy=s * 0.11)                 # shins
        sph(0.07, 0.50, dy=s * 0.11, m=blk)                 # knees
        cyl(0.08, 0.52, 0.92, dy=s * 0.11)                  # thighs
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0.05, s * 0.11, 0.035))
        f = bpy.context.object
        f.scale = (0.26, 0.10, 0.07)
        f.data.materials.append(blk)
        parts.append(f)                                     # feet
        sph(0.055, 1.43, dy=s * 0.23, m=blk)                # shoulders
        cyl(0.045, 1.13, 1.40, dy=s * 0.25)                 # upper arms
        sph(0.045, 1.11, dy=s * 0.25, m=blk)                # elbows
        cyl(0.04, 0.85, 1.09, dy=s * 0.25)                  # forearms
        sph(0.05, 0.81, dy=s * 0.25, m=blk)                 # hands
    sph(0.17, 0.98, sz=0.7)                                 # pelvis
    sph(0.20, 1.28, sz=1.15)                                # torso
    cyl(0.045, 1.48, 1.58, m=blk)                           # neck
    sph(0.115, 1.66, sz=1.12)                               # head
    for s in (-1, 1):                                       # crash-test targets on the sides of the head
        bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.045, depth=0.004, location=(0, s * 0.112, 1.67),
                                            rotation=(math.pi / 2, 0, 0))
        t = bpy.context.object
        t.data.materials.append(blk)
        parts.append(t)
    bpy.ops.object.select_all(action='DESELECT')
    for p in parts:
        p.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    d = bpy.context.object
    for p in d.data.polygons:
        p.use_smooth = True
    d.location = (x0, y0, 0.0)
    d.rotation_euler = (0, 0, math.radians(-145))           # faces the camera of the shot
    _link(sc, d, "RefDummy")["ref"] = "dummy"
    return d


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
    body.location = (xb(n) + 0.5 * h_n(n), 2.0 * h_n(n), 0.0)     # beside domino 16, same depth (checked by projection)
    body.rotation_euler = (0, 0, math.radians(60))
    for o in [body] + list(body.children_recursive):
        o["ref"] = "car"
    return body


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
def build(res=(1080, 1920), logos=(), nd=20):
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
        sc.view_settings.exposure = -0.6
    except Exception:
        pass
    # the Breakpoint Lab hall (same studio as episode 019): dark world, sealed concrete floor, dark walls with a
    # band of steel panels, a ceiling with light panels, overhead softbox banks, a key from the camera side, a rim
    world = bpy.data.worlds.get("BL_DominoHall") or bpy.data.worlds.new("BL_DominoHall")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.20, 0.21, 0.23, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = 0.18
    sc.world = world
    bpy.ops.mesh.primitive_plane_add(size=1, location=(-10, -4, 0))
    fl = bpy.context.object
    fl.scale = (130, 70, 1)
    bpy.ops.object.transform_apply(scale=True)
    fl.data.materials.append(ground_mat())
    _link(sc, fl, "Floor")
    wall = rough_var(mat("BL_HallWall", **{"Base Color": (0.11, 0.115, 0.12, 1)}), 0.6, 0.8, 0.5)
    panel = rough_var(mat("BL_HallPanel", **{"Base Color": (0.30, 0.31, 0.32, 1), "Metallic": 1.0}), 0.35, 0.5, 2.0)
    box(sc, "HallWallBack", (130, 0.4, HALL_H), (-10, 26, HALL_H / 2), wall)          # far side (+y)
    box(sc, "HallWallEnd", (0.4, 70, HALL_H), (WALL_X + 0.2, -4, HALL_H / 2), wall)   # end wall (+x): the big screen
    for k in range(-9, 4):                                                          # band of steel panels
        box(sc, f"WallPanel{k}", (7.6, 0.08, 2.4), (k * 8.0 + 4.0, 25.75, 4.2), panel, 0.02)
    ceil = mat("BL_Ceiling", **{"Base Color": (0.06, 0.06, 0.065, 1), "Roughness": 0.9})
    box(sc, "Ceiling", (130, 70, 0.3), (-10, -4, HALL_H + 0.15), ceil)
    lightm = emit_mat("BL_CeilLight", (1.0, 0.97, 0.92), 6.0)
    for i in range(-8, 4):                                                          # light panels in the ceiling
        for j in (-12, 0, 12):
            box(sc, f"CeilLight{i}_{j}", (5.0, 1.2, 0.06), (i * 8.0, j, HALL_H - 0.03), lightm)
    stripe = rough_var(mat("BL_SafetyLine", **{"Base Color": (0.85, 0.62, 0.05, 1)}), 0.4, 0.6, 5)
    box(sc, "SafetyLine", (60, 0.12, 0.004), (0, -7.0, 0.002), stripe)               # yellow line, camera side
    for k in range(-5, 4):
        area(sc, f"Over{k}", 6.0, 1100, (k * 7.0, 0, HALL_H - 0.6), sy=2.0)
    area(sc, "Key", 10.0, 2600, (-8, -18, 9), rot=(math.radians(62), 0, math.radians(-20)))
    area(sc, "Rim", 8.0, 2000, (8, 20, 7), rot=(math.radians(-70), 0, math.radians(180)))
    build_dominoes(sc, nd)
    ref_rice(sc, 1)
    ref_car(sc, 15)
    ref_dummy(sc, 15)
    build_screen(sc)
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


SCREEN_CAM = (Vector((WALL_X - 0.34 - 30.1, SCR_C[0] - 0.12, SCR_C[1] - 0.12)), 32.0)   # frontal: the screen lands
                                                                                     # on cfg.screen_rect


def set_camera(sc, cw, z, kind="follow"):
    cam = sc.objects["Cam"]
    if kind == "screen":
        loc, lens = SCREEN_CAM
        cam.location = loc
        cam.rotation_euler = (math.pi / 2, 0, -math.pi / 2)      # looking along +x, level
        cam.data.lens = lens
        cam.data.clip_start, cam.data.clip_end = 0.05, 400.0
        return
    S = H0 * R ** cw
    tgt = Vector((xb(cw) + 0.6 * S, 0.0, 0.9 * S))
    loc = tgt + CAM_OFF * (S * z)
    if loc.z > HALL_H - 2.0:                                     # always under the ceiling
        loc.z = HALL_H - 2.0

    cam.location = loc
    cam.rotation_euler = (tgt - loc).to_track_quat('-Z', 'Y').to_euler()
    cam.data.lens = LENS
    cam.data.clip_start = max(1e-5, 0.02 * S)
    cam.data.clip_end = max(50.0, 6000.0 * S * z)


def set_pose(p, sc=None):
    sc = sc or bpy.data.scenes[SCENE]
    a = p.get("a") or []
    for n, an in enumerate(a):
        sc.objects[f"Domino{n:02d}"].rotation_euler = (0.0, float(an), 0.0)
    refs = set((p.get("refs") or "").split("+")) - {""}
    for o in sc.objects:
        if "ref" in o:
            o.hide_render = o["ref"] not in refs
    lg = int(p.get("logo", -1))
    for o in sc.objects:
        if "logo_of" in o:
            o.hide_render = int(o["logo_of"]) != lg
    set_camera(sc, float(p.get("cw", 0.5)), float(p.get("z", 1.0)), p.get("cam", "follow"))


def render_poses(poses, out, rng=None, samples=None, pct=100):
    os.makedirs(out, exist_ok=True)
    sc = build(logos=[p.get("logo", -1) for p in poses], nd=len(poses[0].get("a") or [0] * 20))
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
