"""Breakpoint Lab - episode 019 in Blender (Cycles): head-on at 50 + 50 mph, same as a wall at 100?

Same pipeline as elevator_scene.py: engine/crash3d.html simulates the runs (constant speed, then a constant crush
force: crush depth ~ 1/2 m v^2, x4 at twice the speed), lays out the video and says which pose each frame shows;
this script renders one image per different pose.

  blender -b -P tools/blender/crash_scene.py -- --poses work/timeline.json --out work/bscene --range 0-17

Scene: an indoor crash-test hall (sealed concrete floor, lane markings, a concrete barrier with a steel face plate,
banks of overhead lights), one or two mid-size sedans built from code (lofted body sections + subdivision: metallic
paint with clear coat, glass, tyres, alloy rims, lights, crash-test targets), the BREAKPOINT LAB base beside the track.
The crush pushes the front back and folds the sheet metal (hood buckles up, wings bulge, the windscreen cracks), glass
and plastic debris fly out and settle. Moving frames get real motion blur (camera shutter), slow motion a short one.

pose = {kind 'wall'|'headon', ax/bx car A/B front x (m, the impact plane is x = 0), ac/bc crush (m), aw/bw wheel
        angle (rad), hit time since the impact (s, <0 before), mb car travel during the shutter (m),
        cam camera id, k camera move 0-1}
"""
import math
import os
import random
import sys

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lab_set import add_logo_base   # noqa: E402  (the BREAKPOINT LAB base, same in every scene)

SCENE = "BL_crash"
L, HW = 4.60, 0.90            # car length, half width (m) - a mid-size sedan
AXF, AXR = 1.42, -1.33        # front / rear axle x (car frame, origin at mid length)
WR = 0.335                    # wheel radius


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


def _noise(nt, scale, detail=8.0, coord="Object"):
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = scale
    nz.inputs["Detail"].default_value = detail
    nt.links.new(tc.outputs[coord], nz.inputs["Vector"])
    return nz


def rough_var(m, lo, hi, scale=8.0, bump=0.0, col=None):
    """roughness never constant (house rule), optional bump and colour variation"""
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    nz = _noise(nt, scale)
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


def car_paint(name, col):
    """metallic flake base + clear coat (roughness varies a little, as on a real panel)"""
    m = mat(name, **{"Base Color": col, "Metallic": 0.55, "Coat Weight": 1.0, "Coat Roughness": 0.03,
                     "Specular IOR Level": 0.5})
    rough_var(m, 0.28, 0.36, 60.0)
    return m


def glass_mat(cracked=False):
    name = "BL_CarGlassCracked" if cracked else "BL_CarGlass"
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = mat(name, **{"Base Color": (0.05, 0.06, 0.07, 1), "Roughness": 0.02, "Metallic": 0.0,
                     "Coat Weight": 0.0, "Specular IOR Level": 0.9})
    if cracked:                                     # a web of cracks: voronoi edges whiten the glass
        nt = m.node_tree
        b = nt.nodes["Principled BSDF"]
        tc = nt.nodes.new("ShaderNodeTexCoord")
        vo = nt.nodes.new("ShaderNodeTexVoronoi")
        vo.feature = 'DISTANCE_TO_EDGE'
        vo.inputs["Scale"].default_value = 14.0
        nt.links.new(tc.outputs["Object"], vo.inputs["Vector"])
        rp = nt.nodes.new("ShaderNodeValToRGB")
        rp.color_ramp.elements[0].position = 0.0
        rp.color_ramp.elements[0].color = (0.75, 0.78, 0.80, 1)
        rp.color_ramp.elements[1].position = 0.015
        rp.color_ramp.elements[1].color = (0.05, 0.06, 0.07, 1)
        nt.links.new(vo.outputs["Distance"], rp.inputs["Fac"])
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(tc.outputs["Object"], sep.inputs[0])
        msk = nt.nodes.new("ShaderNodeMapRange")       # only the windscreen (front of the glasshouse) cracks
        msk.inputs["From Min"].default_value = 0.15
        msk.inputs["From Max"].default_value = 0.45
        nt.links.new(sep.outputs[0], msk.inputs["Value"])
        mx = nt.nodes.new("ShaderNodeMix")
        mx.data_type = 'RGBA'
        mx.inputs[6].default_value = (0.05, 0.06, 0.07, 1)
        nt.links.new(msk.outputs["Result"], mx.inputs[0])
        nt.links.new(rp.outputs["Color"], mx.inputs[7])
        nt.links.new(mx.outputs[2], b.inputs["Base Color"])
    return m


def concrete_floor():
    m = mat("BL_HallFloor", **{"Roughness": 0.55})
    return rough_var(m, 0.35, 0.65, 0.35, 0.02, ((0.16, 0.16, 0.155, 1), (0.24, 0.235, 0.225, 1)))


def concrete_block():
    m = mat("BL_Barrier", **{"Roughness": 0.85})
    return rough_var(m, 0.75, 0.95, 3.0, 0.15, ((0.36, 0.35, 0.33, 1), (0.52, 0.51, 0.48, 1)))


def target_mat():
    """crash-test target: yellow / black quadrants (object-space disc of radius 1)"""
    m = bpy.data.materials.get("BL_Target")
    if m:
        return m
    m = mat("BL_Target", **{"Roughness": 0.35})
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs[0])
    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = 'MULTIPLY'
    nt.links.new(sep.outputs[0], mul.inputs[0])
    nt.links.new(sep.outputs[1], mul.inputs[1])
    gt = nt.nodes.new("ShaderNodeMath")
    gt.operation = 'GREATER_THAN'
    gt.inputs[1].default_value = 0.0
    nt.links.new(mul.outputs[0], gt.inputs[0])
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = 'RGBA'
    mix.inputs[6].default_value = (0.95, 0.72, 0.05, 1)
    mix.inputs[7].default_value = (0.03, 0.03, 0.03, 1)
    nt.links.new(gt.outputs[0], mix.inputs[0])
    nt.links.new(mix.outputs[2], b.inputs["Base Color"])
    return m


def stripes_mat():
    """yellow / black hazard stripes (object-space diagonal)"""
    m = bpy.data.materials.get("BL_Hazard")
    if m:
        return m
    m = mat("BL_Hazard", **{"Roughness": 0.45})
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    wv = nt.nodes.new("ShaderNodeTexWave")
    wv.wave_type = 'BANDS'
    wv.bands_direction = 'DIAGONAL'
    wv.inputs["Scale"].default_value = 3.0
    wv.inputs["Distortion"].default_value = 0.0
    nt.links.new(tc.outputs["Object"], wv.inputs["Vector"])
    rp = nt.nodes.new("ShaderNodeValToRGB")
    rp.color_ramp.interpolation = 'CONSTANT'
    rp.color_ramp.elements[0].color = (0.03, 0.03, 0.03, 1)
    rp.color_ramp.elements[1].position = 0.5
    rp.color_ramp.elements[1].color = (0.95, 0.70, 0.04, 1)
    nt.links.new(wv.outputs["Fac"], rp.inputs["Fac"])
    nt.links.new(rp.outputs["Color"], b.inputs["Base Color"])
    return m


def emit_mat(name, col, strength):
    m = mat(name, **{"Base Color": col, "Emission Color": col, "Emission Strength": strength, "Roughness": 0.2})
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


def area(sc, name, size, e, loc, rot=(0, 0, 0), sy=None, col=(1, 1, 1)):
    lt = bpy.data.lights.new(name, 'AREA')
    lt.energy = e
    lt.color = col
    lt.shape = 'RECTANGLE'
    lt.size = size
    lt.size_y = sy or size
    o = bpy.data.objects.new(name, lt)
    o.location = loc
    o.rotation_euler = rot
    sc.collection.objects.link(o)
    o["bb"] = name
    return o


# ---------------------------------------------------------------- the car body: lofted sections, then subdivided
def _profile(x):
    """car side profile at station x (car frame, front +x): bottom, beltline, roof (= belt where no glasshouse),
    half width, glasshouse half width at the roof"""
    h = L / 2
    u = x / h                                       # -1 rear .. +1 front
    zb = 0.21 + 0.07 * max(0.0, abs(u) - 0.72) / 0.28
    if u > 0:                                       # bonnet falls to the nose
        belt = 0.90 - 0.20 * max(0.0, (u - 0.25) / 0.75) ** 1.4
    else:                                           # boot deck stays high, a short drop at the tail
        belt = 0.93 - 0.09 * max(0.0, (-u - 0.80) / 0.20) ** 2
    # glasshouse: A-pillar base x=+0.62, roof x in [-0.55, 0.05], C-pillar base x=-1.30
    if -1.30 < x < 0.62:
        if x > 0.05:
            k = (0.62 - x) / 0.57
            roof = belt + (1.45 - belt) * math.sin(k * math.pi / 2) ** 0.9
        elif x < -0.55:
            k = (x + 1.30) / 0.75
            roof = belt + (1.45 - belt) * math.sin(k * math.pi / 2) ** 0.8
        else:
            roof = 1.45
    else:
        roof = belt + 0.015
    end = max(0.0, (abs(u) - 0.86) / 0.14)          # plan view: rounded nose and tail
    w = HW * (1.0 - 0.10 * end ** 2.2) * (0.985 + 0.015 * (1 - abs(u)))
    gw = 0.70 * (0.93 + 0.07 * (1 - abs(x + 0.25) / 1.0))
    return zb, belt, roof, w, gw


def _section(x, n_half=11):
    """half section from the bottom centre to the top centre (y >= 0), always n_half points"""
    zb, belt, roof, w, gw = _profile(x)
    hasg = roof > belt + 0.05
    pts = [(0.0, zb), (w * 0.80, zb), (w * 0.97, zb + 0.08), (w, zb + 0.22), (w, belt - 0.16), (w * 0.985, belt - 0.03),
           (w * 0.95, belt + 0.01)]
    if hasg:
        pts += [(gw + (w * 0.92 - gw) * 0.85, belt + 0.06), (gw * 1.0, roof - 0.07), (gw * 0.82, roof - 0.005), (0.0, roof)]
    else:
        pts += [(w * 0.80, belt + 0.02), (w * 0.55, belt + 0.03), (w * 0.28, belt + 0.035), (0.0, belt + 0.035)]
    return pts


def build_body(sc, paint, name):
    """the body as one mesh: stations along x, mirrored half sections, capped ends; subdivided and applied"""
    nx = 46
    xs = [(-L / 2) + L * (0.5 - 0.5 * math.cos(math.pi * i / (nx - 1))) for i in range(nx)]   # denser at the ends
    rings = []
    for x in xs:
        half = _section(x)
        ring = [(x, -y, z) for (y, z) in half[1:-1]][::-1] + [(x, 0.0, half[0][1])] + \
               [(x, y, z) for (y, z) in half[1:-1]] + [(x, 0.0, half[-1][1])]
        rings.append(ring)
    m = len(rings[0])
    verts = [v for r in rings for v in r]
    faces = []
    for i in range(nx - 1):
        for j in range(m):
            a, b = i * m + j, i * m + (j + 1) % m
            faces.append((a, b, b + m, a + m))
    # end caps: a fan to a centre point, pulled in a little (rounded once subdivided)
    for i, sgn in ((0, -1), (nx - 1, 1)):
        r = rings[i]
        cx = r[0][0] + sgn * 0.03
        cz = sum(p[2] for p in r) / m
        verts.append((cx, 0.0, cz))
        c = len(verts) - 1
        for j in range(m):
            a, b = i * m + j, i * m + (j + 1) % m
            faces.append((a, b, c) if sgn < 0 else (b, a, c))
    me = bpy.data.meshes.new(name + "_mesh")
    me.from_pydata(verts, [], faces)
    me.update()
    o = bpy.data.objects.new(name, me)
    sc.collection.objects.link(o)
    o.data.materials.append(paint)                                       # 0 paint
    o.data.materials.append(glass_mat())                                 # 1 glass
    o.data.materials.append(mat("BL_Trim", **{"Base Color": (0.025, 0.025, 0.027, 1), "Roughness": 0.55}))   # 2 trim
    for p in o.data.polygons:
        p.use_smooth = True
    bpy.context.view_layer.objects.active = o
    md = o.modifiers.new("Sub", 'SUBSURF')
    md.levels = 2
    md.render_levels = 2
    bpy.ops.object.select_all(action='DESELECT')
    o.select_set(True)
    bpy.ops.object.modifier_apply(modifier="Sub")
    # wheel arches: cut by cylinders
    for ax in (AXF, AXR):
        bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=WR + 0.055, depth=2.4, location=(ax, 0, WR), rotation=(math.pi / 2, 0, 0))
        cut = bpy.context.object
        bo = o.modifiers.new("Arch", 'BOOLEAN')
        bo.operation = 'DIFFERENCE'
        bo.solver = 'EXACT'
        bo.object = cut
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.modifier_apply(modifier="Arch")
        bpy.data.objects.remove(cut, do_unlink=True)
    # materials by position: glasshouse (above the belt, below the roof skin) = glass; lower sills, bumpers = trim
    me = o.data
    for p in me.polygons:
        c = p.center
        zb, belt, roof, w, gw = _profile(max(-L / 2, min(L / 2, c.x)))
        if roof > belt + 0.05 and belt + 0.045 < c.z < roof - 0.025 and abs(p.normal.z) < 0.93:
            bpill = abs(c.x + 0.42) < 0.06                               # B-pillar stays painted black
            p.material_index = 2 if bpill else 1
        elif c.z < zb + 0.11 or (abs(c.x) > L / 2 - 0.10 and c.z < 0.50):
            p.material_index = 2
    o["base_co"] = 1
    return _link(sc, o, name)


def build_car(sc, tag, colour):
    paint = car_paint("BL_Paint_" + tag, colour)
    body = build_body(sc, paint, "Body" + tag)
    parts = [body]
    tyre = rough_var(mat("BL_Tyre", **{"Base Color": (0.018, 0.018, 0.02, 1)}), 0.6, 0.8, 40, 0.3)
    rim = rough_var(mat("BL_Rim", **{"Base Color": (0.75, 0.76, 0.77, 1), "Metallic": 1.0}), 0.18, 0.28, 30)
    wheels = []
    for ax in (AXF, AXR):
        for side in (-1, 1):
            bpy.ops.mesh.primitive_torus_add(major_radius=WR - 0.085, minor_radius=0.095, major_segments=48,
                                             minor_segments=16, location=(0, 0, 0), rotation=(math.pi / 2, 0, 0))
            t = bpy.context.object
            t.scale = (1.0, 1.0, 1.25)
            t.data.materials.append(tyre)
            for p in t.data.polygons:
                p.use_smooth = True
            bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=WR - 0.11, depth=0.20, location=(0, 0, 0), rotation=(math.pi / 2, 0, 0))
            r = bpy.context.object
            r.data.materials.append(rim)
            spokes = []
            for k in range(5):                      # five dark gaps make the spokes read
                a = 2 * math.pi * k / 5
                bpy.ops.mesh.primitive_cube_add(size=1, location=(0.11 * math.cos(a), side * 0.105, 0.11 * math.sin(a)))
                s = bpy.context.object
                s.scale = (0.06, 0.02, 0.06)
                s.rotation_euler = (0, -a, 0)
                s.data.materials.append(mat("BL_RimGap", **{"Base Color": (0.02, 0.02, 0.02, 1), "Roughness": 0.6}))
                spokes.append(s)
            bpy.ops.object.select_all(action='DESELECT')
            for ob in [t, r] + spokes:                  # bake every transform first: the wheel spins about its own Y
                ob.select_set(True)
            bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
            bpy.context.view_layer.objects.active = t
            bpy.ops.object.join()
            w = _link(sc, bpy.context.object, f"Wheel{tag}{'F' if ax > 0 else 'R'}{'L' if side > 0 else 'R'}")
            w["ax"] = ax
            w["side"] = side
            wheels.append(w)
    # lights, grille, mirrors, plates, crash targets (parented to the body so they follow it)
    head = emit_mat("BL_HeadLamp", (1.0, 0.97, 0.90, 1), 1.5)
    tail = emit_mat("BL_TailLamp", (0.75, 0.02, 0.02, 1), 2.0)
    extra = []
    for side in (-1, 1):
        extra.append(box(sc, f"Head{tag}{side}", (0.10, 0.32, 0.09), (L / 2 - 0.13, side * 0.60, 0.74), head, 0.02))
        extra.append(box(sc, f"Tail{tag}{side}", (0.06, 0.34, 0.10), (-L / 2 + 0.08, side * 0.62, 0.86), tail, 0.02))
        extra.append(box(sc, f"Mirror{tag}{side}", (0.20, 0.10, 0.12), (0.55, side * (HW + 0.06), 1.00), paint, 0.03))
    extra.append(box(sc, f"Grille{tag}", (0.06, 0.70, 0.16), (L / 2 - 0.06, 0, 0.55), mat("BL_Grille", **{"Base Color": (0.03, 0.03, 0.03, 1), "Roughness": 0.4, "Metallic": 0.3}), 0.01))
    plate = mat("BL_Plate", **{"Base Color": (0.85, 0.85, 0.82, 1), "Roughness": 0.4})
    extra.append(box(sc, f"PlateF{tag}", (0.02, 0.50, 0.12), (L / 2 + 0.005, 0, 0.42), plate))
    tm = target_mat()
    for x in (0.20, -0.95):
        for side in (-1, 1):
            bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=1.0, depth=0.004, location=(0, 0, 0), rotation=(math.pi / 2, 0, 0))
            d = bpy.context.object
            d.scale = (0.09, 0.09, 1.0)
            d.location = (x, side * (HW + 0.002), 0.66)
            d.data.materials.append(tm)
            extra.append(_link(sc, d, f"Target{tag}{x}{side}"))
    for e in extra:
        e.parent = body
        e["rest"] = tuple(e.location)
    for w in wheels:
        w.parent = body
    return body, wheels, extra


# ---------------------------------------------------------------- build the hall
N_DEBRIS = 28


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
    world = bpy.data.worlds.get("BL_CrashWorld") or bpy.data.worlds.new("BL_CrashWorld")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.20, 0.21, 0.23, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = 0.18
    sc.world = world

    # floor (large), lane lines, impact grid
    bpy.ops.mesh.primitive_plane_add(size=1, location=(-20, 0, 0))
    fl = bpy.context.object
    fl.scale = (200, 80, 1)
    bpy.ops.object.transform_apply(scale=True)
    fl.data.materials.append(concrete_floor())
    _link(sc, fl, "Floor")
    paint_w = rough_var(mat("BL_Line", **{"Base Color": (0.80, 0.80, 0.76, 1)}), 0.4, 0.6, 5)
    paint_y = rough_var(mat("BL_LineY", **{"Base Color": (0.85, 0.62, 0.05, 1)}), 0.4, 0.6, 5)
    for y in (-1.45, 1.45):
        box(sc, f"Lane{y}", (140, 0.10, 0.004), (-30, y, 0.002), paint_w)
    for k in range(-14, 15):                         # dashes on the centre line
        box(sc, f"Dash{k}", (1.2, 0.08, 0.004), (k * 3.0 - 1.5, 0, 0.002), paint_y)
    # back wall of the hall, dark, with a band of panels
    wall = rough_var(mat("BL_HallWall", **{"Base Color": (0.11, 0.115, 0.12, 1)}), 0.6, 0.8, 0.5)
    box(sc, "HallWall", (220, 0.4, 14), (-20, 22, 7), wall)
    box(sc, "HallWallL", (0.4, 80, 14), (30, 0, 7), wall)
    # barrier: massive concrete block, steel face plate, hazard band (only shown in wall rounds)
    bar = box(sc, "Barrier", (3.0, 5.0, 2.0), (1.55, 0, 1.0), concrete_block(), 0.03)
    plate = rough_var(mat("BL_FacePlate", **{"Base Color": (0.35, 0.36, 0.37, 1), "Metallic": 1.0}), 0.35, 0.55, 12, 0.05)
    fp = box(sc, "FacePlate", (0.06, 4.6, 1.5), (0.03, 0, 0.85), plate, 0.005)
    hz = box(sc, "Hazard", (0.02, 5.0, 0.30), (0.04, 0, 1.82), stripes_mat())
    for o in (bar, fp, hz):
        o["barrier"] = 1
    # the lab base with the logo, beside the track (camera side), facing the camera rigs
    # the lab base stands on the far side of the track, its logo band above the car roofs, facing the cameras
    base = add_logo_base(sc, width=4.2, height=0.55, depth=1.0, top_z=2.15)
    for o in (base, sc.objects.get("Logo")):
        if o:
            o.location.x += -1.4
            o.location.y += 3.7
    box(sc, "LabPost", (3.9, 0.9, 1.60), (-1.4, 3.7, 0.80), mat("BL_LabPost", **{"Base Color": (0.42, 0.43, 0.44, 1), "Roughness": 0.8}), 0.01)
    # lights: banks of overhead softboxes along the track, a big key from the camera side, rim from behind
    for k in range(-6, 3):
        area(sc, f"Over{k}", 6.0, 900, (k * 7.0, 0, 11), sy=2.0)
    area(sc, "Key", 10.0, 2600, (-4, -16, 8), rot=(math.radians(62), 0, math.radians(-8)))
    area(sc, "Rim", 8.0, 2200, (-6, 18, 6), rot=(math.radians(-70), 0, math.radians(180)))
    # cars
    A = build_car(sc, "A", (0.32, 0.012, 0.010, 1))    # deep red
    B = build_car(sc, "B", (0.012, 0.045, 0.22, 1))    # dark blue
    # debris: glass and plastic bits
    gl = glass_mat()
    pl = mat("BL_Plastic", **{"Base Color": (0.04, 0.04, 0.045, 1), "Roughness": 0.5})
    deb = []
    for i in range(N_DEBRIS):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=1.0)
        d = bpy.context.object
        s = 0.015 + 0.03 * random.Random(i).random()
        d.scale = (s, s * 0.35, s * 0.8)
        d.data.materials.append(gl if i % 3 else pl)
        deb.append(_link(sc, d, f"Debris{i}"))
    # camera
    cd = bpy.data.cameras.new("Cam")
    cam = bpy.data.objects.new("Cam", cd)
    sc.collection.objects.link(cam)
    sc.camera = cam
    cd.sensor_fit = 'VERTICAL'
    cd.sensor_height = 24.0
    sc["built"] = 1
    _cache_base(sc)
    return sc


def _cache_base(sc):
    """remember the rest shape of each body (vertex coordinates) to deform it per pose"""
    for tag in ("A", "B"):
        o = sc.objects["Body" + tag]
        co = np.empty(len(o.data.vertices) * 3, dtype=np.float32)
        o.data.vertices.foreach_get("co", co)
        _BASE[tag] = co.reshape(-1, 3).copy()


_BASE = {}


# ---------------------------------------------------------------- crush
def _hash(v):
    return np.modf(np.sin(v[:, 0] * 12.9898 + v[:, 1] * 78.233 + v[:, 2] * 37.719) * 43758.5453)[0]


def crush_body(sc, tag, c):
    """push the front back by c (m): the zone ahead of s0 is compressed into what is left, the sheet metal folds
    (hood buckles up, wings bulge, small random dents); wheels and parts in the zone move back with it"""
    o = sc.objects["Body" + tag]
    B0 = _BASE[tag]
    V = B0.copy()
    h = L / 2
    if c > 0.002:
        zone = min(L - 0.4, 0.45 + 1.4 * c)
        s0 = h - zone
        fx = h - c
        x = V[:, 0]
        sel = x > s0
        d = np.clip((x - s0) / (h - s0), 0, 1)
        k = (fx - s0) / (h - s0)
        V[sel, 0] = s0 + (x[sel] - s0) * k
        amp = min(1.0, c / 0.6) ** 0.7
        dd = d * sel
        X = V[:, 0]                                   # after the compression: patterns keep a real-world size
        nz = 0.5 + 0.5 * np.sin(X * 9.0 + B0[:, 2] * 7.0) * np.sin(B0[:, 1] * 6.0 + X * 4.0)
        folds = np.sin((X - s0) * 7.0) * (0.03 + 0.02 * amp) * dd
        top = np.clip((B0[:, 2] - 0.70) / 0.25, 0, 1)
        V[:, 2] += top * (folds + 0.14 * min(amp, 1.0) * np.sin(dd * math.pi) * (1 - 0.6 * dd))     # hood buckles up
        V[:, 1] *= 1.0 + dd * (0.05 * amp) * np.sin(dd * math.pi)                         # wings bulge
        V[:, 2] -= (1 - top) * 0.04 * amp * dd * (nz - 0.5)
        V[:, 1] += np.sign(V[:, 1]) * 0.03 * amp * dd * np.sin(X * 11.0 + B0[:, 2] * 8.0)
        if c > 1.4:                                   # 100 mph: the cabin itself is pushed in, the roof folds
            cab = np.clip((B0[:, 0] - (s0 - 0.8)) / 0.8, 0, 1) * (B0[:, 2] > 1.0)
            V[:, 2] -= cab * 0.22 * min(1.0, (c - 1.4) / 0.8) * np.sin(np.clip((B0[:, 0] + 1.3) / 2.0, 0, 1) * math.pi)
    o.data.vertices.foreach_set("co", V.ravel())
    o.data.update()
    # windscreen cracks past a small crush
    gl = glass_mat(cracked=c > 0.25)
    if len(o.data.materials) > 1:
        o.data.materials[1] = gl
    return h - c


def place_car(sc, tag, front, dirn, c, wheel_ang, show):
    """front = x of the front bumper (world); dirn +1 drives towards +x, -1 towards -x"""
    body = sc.objects["Body" + tag]
    fx = crush_body(sc, tag, c) if show else L / 2
    body.hide_render = not show
    for ch in body.children:
        ch.hide_render = not show
    if not show:
        return
    body.location = (front - dirn * fx, 0.0, 0.0)
    body.rotation_euler = (0, 0, 0 if dirn > 0 else math.pi)
    for ch in body.children:
        if "ax" in ch:
            ax = ch["ax"]
            if ax > 0:
                ax = min(ax, fx - 0.50)               # the front axle is shoved back when the crush reaches it
            ch.location = (ax, ch["side"] * (HW - 0.12), WR)
            ch.rotation_euler = (0, wheel_ang if dirn > 0 else wheel_ang, 0)
            ch.hide_render = False
        elif "rest" in ch:
            r = ch["rest"]
            if r[0] > fx - 0.05:                      # front parts: pushed back into the crush, lamps break off
                ch.location = (fx - 0.06, r[1] * (1.0 + 0.05 * min(c, 1.0)), r[2] + 0.03 * min(c, 1.0))
                ch.hide_render = c > 0.35                 # lamps, plate, mirrors in the crushed zone: torn off
            else:
                ch.location = r
                ch.hide_render = False


def place_debris(sc, hit, sides, mph):
    rnd = random.Random(7)
    for i in range(N_DEBRIS):
        d = sc.objects[f"Debris{i}"]
        side = (-1 if i % 2 else 1) if sides == 2 else -1
        if hit <= 0 or (sides == 1 and i >= 20):
            d.hide_render = True
            continue
        d.hide_render = False
        r1, r2, r3 = rnd.random(), rnd.random(), rnd.random()
        k = mph / 50.0
        vx, vy, vz = side * (1.0 + 4.0 * r1) * k, (r2 - 0.5) * 7.0 * k, 1.5 + 4.0 * r3
        t = hit
        x, y, z = vx * t, vy * t, 0.75 + vz * t - 0.5 * 9.81 * t * t
        if z < 0.01:                                  # lands, slides to a stop
            tl = (vz + math.sqrt(vz * vz + 2 * 9.81 * 0.74)) / 9.81
            sl = max(0.0, t - tl)
            f = 1 - math.exp(-sl * 4)
            x = vx * tl + vx * 0.25 * f
            y = vy * tl + vy * 0.25 * f
            z = 0.01
        d.location = (x, y, z)
        d.rotation_euler = (r1 * 6 + t * 18 * r2, r2 * 6 + t * 14, r3 * 6)


# ---------------------------------------------------------------- cameras (fixed rigs; the engine picks one per shot)
CAMS = {
    # name: (location, target, lens mm)
    "wall_wide": ((1.5, -11.0, 2.4), (-1.6, 0.0, 0.7), 32),       # pans with the car, ends framing car + barrier
    "wall_slow": ((0.9, -6.6, 1.30), (-0.9, 0.0, 0.70), 28),      # high-speed camera beside the impact, barrier on the right
    "car_hero": ((-1.0, -8.2, 1.35), (-5.0, 0.0, 0.70), 35),      # the car idling at its start line (offset by x0)
    "head_wide": ((0.0, -15.0, 2.6), (0.0, 0.0, 0.7), 28),        # pans with the red car, ends framing both cars
    "head_slow": ((1.2, -8.0, 1.35), (0.0, 0.0, 0.70), 30),       # side-on at the contact plane
}


def set_camera(sc, name, x0=0.0, k=0.0):
    cam = sc.objects["Cam"]
    loc, tgt, lens = CAMS[name]
    loc, tgt = Vector(loc), Vector(tgt)
    if name == "car_hero":                          # the hero shot follows the car's start line
        loc.x += x0
        tgt.x += x0
    elif name in ("wall_wide", "head_wide"):        # tracking: the camera stays, it turns to follow the car (x0 = aim x)
        tgt.x = x0
    loc = loc + (tgt - loc).normalized() * (0.6 * k)    # a slow push-in
    cam.location = loc
    cam.rotation_euler = (tgt - loc).to_track_quat('-Z', 'Y').to_euler()
    cam.data.lens = lens


def motion_blur(sc, mb, movers):
    sc.render.use_motion_blur = mb > 0.01
    if mb <= 0.01:
        return
    sc.render.motion_blur_shutter = 0.5
    for o, dirn in movers:
        o.animation_data_clear()
        for f, dx in ((0, -mb), (1, 0.0), (2, mb)):
            o.location.x += dirn * dx
            o.keyframe_insert("location", frame=f)
            o.location.x -= dirn * dx
    sc.frame_set(1)


def set_pose(p, sc=None):
    sc = sc or bpy.data.scenes[SCENE]
    head = p.get("kind") == "headon"
    for o in sc.objects:
        if o.get("barrier"):
            o.hide_render = head
    for o in (sc.objects["BodyA"], sc.objects["BodyB"]):
        o.animation_data_clear()
    place_car(sc, "A", float(p["ax"]), 1, float(p["ac"]), float(p.get("aw", 0)), True)
    place_car(sc, "B", float(p.get("bx", 0)), -1, float(p.get("bc", 0)), float(p.get("bw", 0)), head)
    place_debris(sc, float(p.get("hit", -1)), 2 if head else 1, float(p.get("mph", 50)))
    set_camera(sc, p.get("cam", "wall_wide"), float(p.get("x0", 0)), float(p.get("k", 0)))
    mv = [(sc.objects["BodyA"], 1)] + ([(sc.objects["BodyB"], -1)] if head else [])
    motion_blur(sc, float(p.get("mb", 0)), mv)


def render_poses(poses, out, rng=None, samples=None, pct=100):
    os.makedirs(out, exist_ok=True)
    sc = build()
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
    a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:])
    P = json.load(open(a.poses))
    P = P["poses"] if isinstance(P, dict) else P
    rng = tuple(int(x) for x in a.range.split("-")) if a.range else None
    render_poses(P, a.out, rng, a.samples, a.pct)
