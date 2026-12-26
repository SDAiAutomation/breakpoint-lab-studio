"""Breakpoint Lab - episode 021 in Blender (Cycles): how much can one hair hold?

Same pipeline as domino_scene.py: engine/hair.html lays out the video and says which pose each frame shows; this
script renders one image per different pose.

  blender -b -P tools/blender/hair_scene.py -- --poses work/timeline.json --out work/bscene --range 0-17

Scene: the Breakpoint Lab hall of episodes 019-020 (sealed concrete floor, dark walls with steel panels, ceiling light
panels, overhead softboxes), same materials and lights (domino_scene helpers).
- Round 1, test bench (station B): a lab bench; the BREAKPOINT LAB base with a foam pad on top catches the masses; a
  stainless test stand holds a clamp; one hair (6 cm, 0.12 mm) hangs from it with a 10 g mass hanger; 10 g brass slotted
  masses slide down the hanger rod one by one; the hair stretches, then snaps at 100 g (source: up to 100 g), the upper
  piece recoils and curls, the hanger falls onto the foam. Dark backdrop behind so the hair catches the rim light.
- Round 2, lab gantry crane (station A, simulated): a ponytail of 100,000 hairs (a thick braid) hangs from the chain
  hoist of a 6 m gantry and lifts a 10 t steel block 35 cm off the BREAKPOINT LAB plinth.

pose = {sc 'bench'|'hall', cam, ...} (bench: k discs landed, fly/flyH disc in flight, ext stretch, snap s since snap,
fall; hall: ten 0..1, lift m, sway rad)
"""
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lab_set import add_logo_base                                       # noqa: E402
from domino_scene import (mat, rough_var, box, area, emit_mat, ground_mat,  # noqa: E402
                          _link, HALL_H)

SCENE = "BL_hair"
ND = 9                         # slotted masses (hanger 10 g + 9 x 10 g = 100 g)
L0 = 0.06                      # hair length (m), "at least 5 cm" in the source experiment
HR = 0.00006                   # hair radius (0.12 mm)
BX, BY = -22.0, 8.0            # bench station
TOP_T = 1.027                  # bench top
SOCLE_H = 0.12                 # BREAKPOINT LAB base on the bench (it is the catcher)
FOAM_T = 0.02
Z_CLAMP = 1.383                # bottom of the clamp: the hair starts here
HOOK_H, ROD_L, BASE_T = 0.008, 0.075, 0.003
DISC_R, DISC_T = 0.0125, 0.0024
ROPE_L = 3.0                   # ponytail length on the crane
PZ = 0.30                      # the block stands on the BREAKPOINT LAB plinth (0.30 m)
GANTRY_Z = 6.2                 # gantry beam (centre)
CHAIN_TOP = GANTRY_Z - 1.0     # bottom of the chain hoist


def hall(sc):
    world = bpy.data.worlds.get("BL_HairHall") or bpy.data.worlds.new("BL_HairHall")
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
    box(sc, "HallWallBack", (130, 0.4, HALL_H), (-10, 26, HALL_H / 2), wall)
    box(sc, "HallWallEnd", (0.4, 70, HALL_H), (33.2, -4, HALL_H / 2), wall)
    for k in range(-9, 4):
        box(sc, f"WallPanel{k}", (7.6, 0.08, 2.4), (k * 8.0 + 4.0, 25.75, 4.2), panel, 0.02)
    ceil = mat("BL_Ceiling", **{"Base Color": (0.06, 0.06, 0.065, 1), "Roughness": 0.9})
    box(sc, "Ceiling", (130, 70, 0.3), (-10, -4, HALL_H + 0.15), ceil)
    lightm = emit_mat("BL_CeilLight", (1.0, 0.97, 0.92), 6.0)
    for i in range(-8, 4):
        for j in (-12, 0, 12):
            box(sc, f"CeilLight{i}_{j}", (5.0, 1.2, 0.06), (i * 8.0, j, HALL_H - 0.03), lightm)
    stripe = rough_var(mat("BL_SafetyLine", **{"Base Color": (0.85, 0.62, 0.05, 1)}), 0.4, 0.6, 5)
    box(sc, "SafetyLine", (60, 0.12, 0.004), (0, -7.0, 0.002), stripe)
    for k in range(-5, 4):
        area(sc, f"Over{k}", 6.0, 1100, (k * 7.0, 0, HALL_H - 0.6), sy=2.0)
    area(sc, "Key", 10.0, 2600, (-8, -18, 9), rot=(math.radians(62), 0, math.radians(-20)))
    area(sc, "Rim", 8.0, 2000, (8, 20, 7), rot=(math.radians(-70), 0, math.radians(180)))


def cyl(sc, name, r, p0, p1, m, verts=24):
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=d.length, location=(p0 + p1) / 2)
    o = bpy.context.object
    o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    o.data.materials.append(m)
    for p in o.data.polygons:
        p.use_smooth = True
    return _link(sc, o, name)


def curve_obj(sc, name, npts, radius, m):
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions = '3D'
    cu.bevel_depth = radius
    cu.bevel_resolution = 3
    cu.use_fill_caps = True
    sp = cu.splines.new('POLY')
    sp.points.add(npts - 1)
    o = bpy.data.objects.new(name, cu)
    o.data.materials.append(m)
    sc.collection.objects.link(o)
    o["bb"] = name
    return o


def recentre(o, c):
    """box() bakes its position into the mesh (origin at 0): put the origin back at c, so that
    setting .location later moves the object to c instead of adding c twice (the 10 t block floated 0.84 m)"""
    c = Vector(c)
    o.data.transform(Matrix.Translation(-c))
    o.location = c
    return o


def set_curve(o, pts):
    sp = o.data.splines[0]
    for i, p in enumerate(pts):
        sp.points[i].co = (p[0], p[1], p[2], 1.0)


# ---------------------------------------------------------------- round 1: the bench
def bench(sc):
    steel = rough_var(mat("BL_Steel", **{"Base Color": (0.62, 0.63, 0.64, 1), "Metallic": 1.0}), 0.18, 0.3, 300.0)
    black = rough_var(mat("BL_Anod", **{"Base Color": (0.025, 0.025, 0.03, 1), "Metallic": 0.0}), 0.35, 0.5, 200.0)
    topm = rough_var(mat("BL_BenchTop", **{"Base Color": (0.16, 0.17, 0.18, 1)}), 0.45, 0.6, 40.0)
    brass = rough_var(mat("BL_Brass", **{"Base Color": (0.80, 0.60, 0.28, 1), "Metallic": 1.0}), 0.22, 0.35, 900.0, 0.05)
    foam = rough_var(mat("BL_Foam", **{"Base Color": (0.05, 0.05, 0.055, 1)}), 0.85, 0.95, 900.0, 0.3)
    back = mat("BL_Backdrop", **{"Base Color": (0.006, 0.006, 0.007, 1), "Roughness": 1.0})   # black velvet
    hairm = mat("BL_Hair", **{"Base Color": (0.42, 0.27, 0.15, 1), "Roughness": 0.28, "Coat Weight": 0.4,
                              "Coat Roughness": 0.15})
    # bench, backdrop
    box(sc, "BenchTop", (1.2, 0.6, 0.04), (BX, BY + 0.1, TOP_T - 0.02), topm, 0.004)
    for sx in (-0.56, 0.56):
        for sy in (-0.16, 0.36):
            box(sc, f"BenchLeg{sx}{sy}", (0.04, 0.04, TOP_T - 0.04), (BX + sx, BY + sy, (TOP_T - 0.04) / 2), steel, 0.002)
    box(sc, "Backdrop", (2.4, 0.02, 1.8), (BX, BY + 0.38, TOP_T + 0.8), back)
    # the BREAKPOINT LAB base (catcher) with its foam pad
    before = set(sc.objects)
    add_logo_base(sc, width=0.27, height=SOCLE_H, depth=0.20, top_z=TOP_T + SOCLE_H)   # fits the width of the tight shot
    for o in [o for o in sc.objects if o not in before]:
        o.location.x += BX
        o.location.y += BY
    box(sc, "Foam", (0.16, 0.12, FOAM_T), (BX, BY, TOP_T + SOCLE_H + FOAM_T / 2), foam, 0.004)
    # test stand: rod, arm, clamp
    cyl(sc, "StandFoot", 0.03, (BX - 0.15, BY + 0.06, TOP_T), (BX - 0.15, BY + 0.06, TOP_T + 0.012), steel, 32)
    cyl(sc, "StandRod", 0.006, (BX - 0.15, BY + 0.06, TOP_T), (BX - 0.15, BY + 0.06, Z_CLAMP + 0.03), steel)
    cyl(sc, "StandArm", 0.005, (BX - 0.15, BY + 0.06, Z_CLAMP + 0.022), (BX + 0.012, BY + 0.0, Z_CLAMP + 0.022), steel)
    box(sc, "Clamp", (0.022, 0.016, 0.016), (BX, BY, Z_CLAMP + 0.008), black, 0.0015)
    box(sc, "ClampScrew", (0.004, 0.012, 0.004), (BX + 0.013, BY, Z_CLAMP + 0.008), steel, 0.0005)
    # hair (two curves: whole / upper piece, and the lower piece after the snap)
    curve_obj(sc, "HairA", 40, HR, hairm)
    curve_obj(sc, "HairB", 40, HR, hairm)
    # mass hanger (rig) and the slotted masses
    rig = bpy.data.objects.new("HangerRig", None)
    sc.collection.objects.link(rig)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.004, minor_radius=0.0008, location=(0, 0, -0.004), rotation=(math.pi / 2, 0, 0))
    hk = bpy.context.object
    hk.data.materials.append(steel)
    _link(sc, hk, "HangerHook").parent = rig
    r = cyl(sc, "HangerRod", 0.002, (0, 0, -HOOK_H), (0, 0, -HOOK_H - ROD_L), steel)
    r.parent = rig
    b = cyl(sc, "HangerBase", 0.014, (0, 0, -HOOK_H - ROD_L), (0, 0, -HOOK_H - ROD_L - BASE_T), steel, 48)
    b.parent = rig
    for i in range(ND):
        d = cyl(sc, f"Disc{i}", DISC_R, (0, 0, 0), (0, 0, DISC_T), brass, 48)
        bv = d.modifiers.new("Bevel", 'BEVEL')
        bv.width = 0.0004
        bv.segments = 2
    # lights of the station: soft key from the front left, two rims behind (the hair glints), a top light
    area(sc, "BenchKey", 0.8, 60, (BX - 0.9, BY - 1.2, 1.6), rot=(math.radians(60), 0, math.radians(-35)))
    area(sc, "BenchRimL", 0.25, 18, (BX - 0.35, BY + 0.30, 1.45), rot=(math.radians(-80), 0, math.radians(230)))
    area(sc, "BenchRimR", 0.25, 18, (BX + 0.35, BY + 0.30, 1.45), rot=(math.radians(-80), 0, math.radians(130)))
    area(sc, "BenchTopL", 0.6, 25, (BX, BY - 0.1, 2.0))


def hair_points(n, top, bottom):
    return [tuple(top.lerp(bottom, i / (n - 1))) for i in range(n)]


def curl_points(n, start, length, down, curl, side):
    # a piece of hair from start, going down (down=True) or up, its free end curling (curl 0..1)
    pts = []
    p = Vector(start)
    ds = length / (n - 1)
    for i in range(n):
        pts.append(tuple(p))
        s = (i + 1) / (n - 1)
        phi = curl * 5.0 * s ** 1.6 * side
        dz = -math.cos(phi) if down else math.cos(phi)
        p = p + Vector((math.sin(phi) * ds, 0.0, dz * ds))
    return pts


def set_bench(sc, p):
    k, ext, snap, fall = int(p["k"]), float(p["ext"]), float(p["snap"]), float(p["fall"])
    L = L0 + ext
    hook = Vector((BX, BY, Z_CLAMP - L - (fall if snap >= 0 else 0.0)))
    rig = sc.objects["HangerRig"]
    rig.location = hook
    base_top = hook.z - HOOK_H - ROD_L
    for i in range(ND):
        d = sc.objects[f"Disc{i}"]
        if i < k:
            d.hide_render = False
            d.location = (BX, BY, base_top + i * DISC_T)
        elif i == k and int(p["fly"]) == k + 1:
            d.hide_render = False
            d.location = (BX, BY, base_top + k * DISC_T + float(p["flyH"]))
        else:
            d.hide_render = True
    A, B = sc.objects["HairA"], sc.objects["HairB"]
    top = Vector((BX, BY, Z_CLAMP))
    if snap < 0:
        pts = hair_points(40, top, Vector((BX, BY, hook.z)))
        pts = [(x + 0.00025 * math.sin(i * 0.9), y, z) for i, (x, y, z) in enumerate(pts)]   # a real hair is never ruler-straight
        set_curve(A, pts)
        B.hide_render = True
    else:
        c = 1.0 - math.exp(-snap / 0.04)
        l1 = 0.35 * L * (1 - 0.12 * c)                  # the upper piece springs back and curls
        set_curve(A, curl_points(40, top, l1, True, c, 1.0))
        l2 = 0.65 * L * (1 - 0.12 * c)
        c2 = min(1.0, c + fall / 0.03)                  # the lower piece goes slack as the hanger falls
        set_curve(B, curl_points(40, hook, l2, False, c2 * 0.9, -1.0))
        B.hide_render = False


# ---------------------------------------------------------------- round 2: the crane (simulated)
def crane(sc):
    yellow = rough_var(mat("BL_CraneYellow", **{"Base Color": (0.80, 0.56, 0.04, 1)}), 0.35, 0.5, 2.0)
    steel = rough_var(mat("BL_Steel", **{"Base Color": (0.62, 0.63, 0.64, 1), "Metallic": 1.0}), 0.18, 0.3, 300.0)
    paint = rough_var(mat("BL_BlockPaint", **{"Base Color": (0.10, 0.11, 0.12, 1)}), 0.4, 0.6, 3.0, 0.05)
    hairm = rough_var(mat("BL_Ponytail", **{"Base Color": (0.30, 0.18, 0.09, 1), "Coat Weight": 0.5,
                                           "Coat Roughness": 0.2}), 0.25, 0.45, 400.0, 0.4, coord="Object")
    tie = mat("BL_HairTie", **{"Base Color": (0.02, 0.02, 0.02, 1), "Roughness": 0.6})
    white = mat("BL_Stencil", **{"Base Color": (0.85, 0.85, 0.82, 1), "Roughness": 0.6})
    # a lab gantry crane (6.2 m): A-frame legs, a beam, a trolley and a chain hoist, all in the shot
    box(sc, "GantryBeam", (5.0, 0.28, 0.42), (0, 0, GANTRY_Z), yellow, 0.02)
    for sx in (-1, 1):
        for sy in (-1, 1):
            cyl(sc, f"GantryLeg{sx}{sy}", 0.09, (sx * 2.6, sy * 0.9, 0.0), (sx * 2.0, sy * 0.12, GANTRY_Z - 0.2), yellow, 16)
        box(sc, f"GantryFoot{sx}", (0.35, 2.1, 0.16), (sx * 2.6, 0, 0.08), yellow, 0.02)
        box(sc, f"GantryPlate{sx}", (0.5, 0.5, 0.12), (sx * 2.0, 0, GANTRY_Z - 0.25), yellow, 0.02)
    box(sc, "Trolley", (0.55, 0.5, 0.28), (0, 0, GANTRY_Z - 0.35), steel, 0.02)
    box(sc, "Hoist", (0.4, 0.34, 0.5), (0, 0, GANTRY_Z - 0.75), yellow, 0.03)
    for sx in (-0.05, 0.05):
        cyl(sc, f"HoistWire{sx}", 0.012, (sx, 0, CHAIN_TOP), (sx, 0, CHAIN_TOP - 0.5), steel, 12)["wire"] = sx
    recentre(box(sc, "HookBlock", (0.3, 0.2, 0.35), (0, 0, 5.0), yellow, 0.02), (0, 0, 5.0))
    bpy.ops.mesh.primitive_torus_add(major_radius=0.09, minor_radius=0.025, location=(0, 0, 4.6), rotation=(math.pi / 2, 0, 0))
    hk = bpy.context.object
    hk.data.materials.append(steel)
    _link(sc, hk, "CraneHook")
    # the 10 t block (steel, 1.08 m cube = 10 t), its lifting eye, shackle and stencil
    blk = recentre(box(sc, "Block", (1.08, 1.08, 1.08), (0, 0, PZ + 0.54), paint, 0.01), (0, 0, PZ + 0.54))
    bpy.ops.mesh.primitive_torus_add(major_radius=0.10, minor_radius=0.025, location=(0, 0, PZ + 1.15), rotation=(math.pi / 2, 0, 0))
    eye = bpy.context.object
    eye.data.materials.append(steel)
    _link(sc, eye, "BlockEye")
    bpy.ops.object.text_add(location=(0, -0.545, PZ + 0.48), rotation=(math.pi / 2, 0, 0))
    tx = bpy.context.object
    tx.data.body = "10 t"
    tx.data.align_x = 'CENTER'
    tx.data.size = 0.32
    tx.data.extrude = 0.002
    tx.data.materials.append(white)
    _link(sc, tx, "BlockText")
    for o in (eye, tx):
        o.parent = blk
        o.location = (o.location.x - blk.location.x, o.location.y - blk.location.y, o.location.z - blk.location.z)
    # the ponytail: three braided strands, a hair tie at each end
    for s in range(3):
        curve_obj(sc, f"Strand{s}", 90, 0.011, hairm)
    for nme in ("TieTop", "TieBot"):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.03, minor_radius=0.012)
        t = bpy.context.object
        t.data.materials.append(tie)
        _link(sc, t, nme)
    # the block rests on the BREAKPOINT LAB base (a low plinth) and lifts off it
    add_logo_base(sc, width=2.6, height=PZ, depth=1.6, top_z=PZ)
    area(sc, "CraneKey", 4.0, 900, (-4, -7, 6), rot=(math.radians(55), 0, math.radians(-30)))


def set_crane(sc, p):
    ten, lift, sway = float(p["ten"]), float(p["lift"]), float(p["sway"])
    hook_z = PZ + 1.08 + 0.17 + ROPE_L + lift - 0.25 * (1 - ten)  # slack until the rope takes the load
    hook = Vector((0, 0, hook_z))
    sc.objects["CraneHook"].location = hook + Vector((0, 0, 0.06))
    sc.objects["HookBlock"].location = hook + Vector((0, 0, 0.3))
    for o in sc.objects:
        if "wire" in o:
            top, bot = Vector((o["wire"], 0, CHAIN_TOP)), Vector((o["wire"], 0, hook_z + 0.47))
            o.location = (top + bot) / 2
            o.scale = (1, 1, max(0.01, (top - bot).length) / float(o.get("len0", 0.5)))
    # the block hangs below the hook, swinging by `sway` (rotation about the x axis through the hook)
    rot = lambda v: Vector((v.x, v.y * math.cos(sway) - (v.z - hook_z) * math.sin(sway),
                            hook_z + v.y * math.sin(sway) + (v.z - hook_z) * math.cos(sway)))
    blk = sc.objects["Block"]
    blk.location = rot(Vector((0, 0, PZ + 0.54 + lift)))
    blk.rotation_euler = (sway, 0, 0)
    sc.objects["BlockEye"].hide_render = False
    bot = rot(Vector((0, 0, PZ + 1.08 + 0.17 + lift)))
    n = 90
    for s in range(3):
        pts = []
        for i in range(n):
            u = i / (n - 1)
            cpt = bot.lerp(hook, u)
            bow = 0.28 * (1 - ten) * math.sin(math.pi * u)          # slack rope bows sideways
            a = 2 * math.pi * (u * ROPE_L / 0.09) + s * 2 * math.pi / 3   # braid: 3 strands, 9 cm pitch
            pts.append((cpt.x + bow + 0.012 * math.cos(a), cpt.y + 0.012 * math.sin(a), cpt.z))
        set_curve(sc.objects[f"Strand{s}"], pts)
    sc.objects["TieTop"].location = hook - Vector((0, 0, 0.06))
    sc.objects["TieBot"].location = bot + Vector((0, 0, 0.06))


# ---------------------------------------------------------------- build, cameras, render
def build(res=(1080, 1920)):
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
    hall(sc)
    bench(sc)
    crane(sc)
    for o in sc.objects:                                # lights light the scene but are never seen
        if o.type == 'LIGHT':
            o.visible_camera = False
    cd = bpy.data.cameras.new("Cam")
    cam = bpy.data.objects.new("Cam", cd)
    sc.collection.objects.link(cam)
    sc.camera = cam
    cd.sensor_fit = 'VERTICAL'
    cd.sensor_height = 24.0
    return sc


CAMS = {   # location, aim, lens, focus distance (None: no depth of field)
    # wide bench shot (question, answer): the BREAKPOINT LAB base, the stand, the hanger
    "bench_wide": ((BX, BY - 3.17, 1.251), (BX, BY, 1.251), 85.0, None),
    # loading: from the clamp (y 650) to the foam (y 1430): the masses 90 px wide, the hair a glint on the black backdrop
    "bench": ((BX, BY - 1.88, Z_CLAMP - 0.086), (BX, BY, Z_CLAMP - 0.086), 85.0, None),
    # the snap: clamp at y 700, break point at y 1410, the hair 3-4 px wide
    "close": ((BX, BY - 0.29, Z_CLAMP - 0.0095), (BX, BY, Z_CLAMP - 0.0095), 100.0, 0.29),
    # whole setup, gantry beam (y ~350) to the plinth (logo y ~1370): what pulls is in the shot (checked by projection)
    "gantry": ((0.0, -17.0, 4.6), (0.0, 0.0, 2.5), 35.0, None),
    "low": ((0.4, -8.4, 1.1), (0.0, 0.0, 1.0), 35.0, None),         # front, closer: block, gap and logo plinth in frame
}


def set_camera(sc, name):
    loc, aim, lens, focus = CAMS[name]
    cam = sc.objects["Cam"]
    cam.location = loc
    cam.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    cam.data.lens = lens
    near = (Vector(aim) - Vector(loc)).length
    cam.data.clip_start = max(0.001, near * 0.02)
    cam.data.clip_end = 300.0
    cam.data.dof.use_dof = focus is not None
    if focus:
        cam.data.dof.focus_distance = focus
        cam.data.dof.aperture_fstop = 11.0


def set_pose(p, sc=None):
    sc = sc or bpy.data.scenes[SCENE]
    if p.get("sc") == "bench":
        set_bench(sc, p)
    else:
        set_crane(sc, p)
    set_camera(sc, p.get("cam") or ("bench" if p.get("sc") == "bench" else "gantry"))


def render_poses(poses, out, rng=None, samples=None, pct=100):
    os.makedirs(out, exist_ok=True)
    sc = build()
    if samples:
        sc.cycles.samples = int(samples)
    sc.render.resolution_percentage = int(pct)
    sc.render.image_settings.file_format = 'JPEG'
    sc.render.image_settings.quality = 92
    # the crane wires are scaled from their built length: remember it
    for o in sc.objects:
        if "wire" in o:
            o["len0"] = o.dimensions.z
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
