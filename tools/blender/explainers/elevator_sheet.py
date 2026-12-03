"""Explainer 05 ("exam sheet" format): forces in an elevator, in a real elevator shaft.

A cardboard box rides an open-frame elevator car up a concrete shaft. The camera rides with the car, so the shaft
(floor slabs, painted floor numbers, rail brackets) scrolls past: the motion is read from the building, the car and its
forces stay still and big on screen. Blue (the normal force N) is squeezed between the car floor and the box, green (the
weight mg) hangs under the floor on the box's vertical. The car speeds up, runs at constant speed, slows down and stops
at floor 7 (all on the way up): blue is squeezed harder while the acceleration points up (N > mg), as at rest when
a = 0 (N = mg), and relaxes while it points down (N < mg). PHASES = physics.phases in the config.
The logo is the car maker's plate on the car's front lintel (BREAKPOINT LAB).

    blender -b -P tools/blender/explainers/elevator_sheet.py -- --out work/stills --keys f000,f240,f420,f600 --samples 64
"""
import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import explainer_kit as K_                       # noqa: E402

FPS = 30
DUR = 24.0
NPOSE = int(DUR * FPS)
Z, XA = K_.Z, K_.XA
PLINTH = False                                   # no studio plinth: the logo is the car's maker plate
CZ = 0.40                                        # camera height above the car floor (green clears y 1440)
CAMERA = dict(z=0.0 + CZ, d=7.8, lens=60)

# physics (same numbers as the config): g = 1, a = +-g/4 -> N = 1.25 mg, mg, 0.75 mg
A_REL = 0.25
PHASES = [(0.0, 6.0, +A_REL), (6.0, 11.0, 0.0), (11.0, 17.0, -A_REL), (17.0, DUR, 0.0)]
# the car's real-looking motion (m/s on screen): speeds up from a slow start, cruises, slows to a stop at a floor
V0, VMAX = 0.10, 0.88
T1, T2, T3 = 6.0, 11.0, 17.0
LEVEL = 3.0                                      # storey height
FLOOR_END = 7                                    # stops at floor 7 (the studio floor stays far below the frame)


def _dist(t):
    """distance travelled since t = 0 (exact integral of the piecewise-linear speed)"""
    a1 = (VMAX - V0) / T1
    a3 = VMAX / (T3 - T2)
    if t <= T1:
        return V0 * t + 0.5 * a1 * t * t
    d1 = V0 * T1 + 0.5 * a1 * T1 * T1
    if t <= T2:
        return d1 + VMAX * (t - T1)
    d2 = d1 + VMAX * (T2 - T1)
    if t <= T3:
        u = t - T2
        return d2 + VMAX * u - 0.5 * a3 * u * u
    return d2 + VMAX * (T3 - T2) / 2


TRAVEL = _dist(T3)
ZF_END = (FLOOR_END - 1) * LEVEL                 # car floor top level with the last floor's landing
ZF0 = ZF_END - TRAVEL


def speed(t):
    a1 = (VMAX - V0) / T1
    if t <= T1:
        return V0 + a1 * t
    if t <= T2:
        return VMAX
    if t <= T3:
        return VMAX * (1 - (t - T2) / (T3 - T2))
    return 0.0


def floor_z(k):
    return ZF0 + _dist(k / FPS)


def a_rel(t):
    for t0, t1, a in PHASES:
        if t0 <= t < t1:
            return a
    return PHASES[-1][2]


def n_rel(t):
    """N / mg, eased over 0.35 s at each change (as the engine eases the arrow)"""
    now = 1 + a_rel(t)
    for t0, _, _ in PHASES:
        if t0 > 0 and t0 <= t < t0 + 0.35:
            before = 1 + a_rel(t0 - 1e-3)
            f = (t - t0) / 0.35
            return before + (now - before) * f * f * (3 - 2 * f)
    return now


CAB_W, CAB_D, CAB_H = 1.30, 0.80, 1.10
RAIL_X = 0.82
WALL_Y = 0.62
BOX = 0.44
CX = -0.10                                       # the box stands a little left of centre (the v / a arrows go right)
V_SCALE = 0.30                                   # velocity arrow tip: world metres per m/s (the engine clamps its length)


def blue_thick(t):
    return 0.28 - 0.40 * (n_rel(t) - 1)           # 1.25 mg: 0.18 m, mg: 0.28 m, 0.75 mg: 0.38 m (the squeeze reads)


def box_c(k):
    t = k / FPS
    return Vector((CX, 0, floor_z(k) + blue_thick(t) + BOX / 2))


def anchors(k):
    c = box_c(k)
    return {"c": c, "_v": c + Z * (V_SCALE * speed(k / FPS))}


def camera_at(k):
    return {"z": floor_z(k) + CZ}


# ---------------------------------------------------------------- materials
def _mats(K):
    m = K.mats
    if "cardboard" in m:
        return m
    X = K.X
    m["cardboard"] = X.mat("Cardboard", **{"Base Color": (0.50, 0.33, 0.17, 1), "Roughness": 0.85})
    nt = m["cardboard"].node_tree
    b = nt.nodes["Principled BSDF"]
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 60.0
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["To Min"].default_value = 0.78
    mr.inputs["To Max"].default_value = 0.92
    nt.links.new(nz.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], b.inputs["Roughness"])
    m["tape"] = X.mat("Tape", **{"Base Color": (0.62, 0.47, 0.26, 1), "Roughness": 0.35})
    m["concrete"] = X.mat("ShaftPaint", **{"Base Color": (0.60, 0.60, 0.58, 1), "Roughness": 0.8})   # light painted concrete:
    nt = m["concrete"].node_tree                                              # the coloured arrows and names read on it
    b = nt.nodes["Principled BSDF"]
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 3.0
    nz.inputs["Detail"].default_value = 8.0
    cr = nt.nodes.new("ShaderNodeValToRGB")
    cr.color_ramp.elements[0].color = (0.52, 0.52, 0.50, 1)
    cr.color_ramp.elements[1].color = (0.66, 0.66, 0.64, 1)
    nt.links.new(nz.outputs["Fac"], cr.inputs["Fac"])
    nt.links.new(cr.outputs["Color"], b.inputs["Base Color"])
    m["slab"] = X.mat("Slab", **{"Base Color": (0.40, 0.41, 0.42, 1), "Roughness": 0.85})
    m["paint"] = X.mat("FloorPaint", **{"Base Color": (0.07, 0.07, 0.08, 1), "Roughness": 0.6})
    m["cabsteel"] = K.steel("CarSteel", (0.62, 0.63, 0.66, 1), 0.28)
    m["railsteel"] = K.steel("RailSteel", (0.30, 0.31, 0.33, 1), 0.40)
    m["plate"] = X.mat("Plate", **{"Base Color": (0.80, 0.80, 0.78, 1), "Roughness": 0.35, "Metallic": 1.0})
    m["display"] = X.mat("Display", **{"Base Color": (0.02, 0.02, 0.025, 1), "Roughness": 0.3})
    led = X.mat("Led", **{"Base Color": (1.0, 0.45, 0.05, 1), "Emission Color": (1.0, 0.45, 0.05, 1), "Emission Strength": 6.0})
    m["led"] = led
    m["ceiling"] = X.mat("CeilingLight", **{"Base Color": (1, 1, 1, 1), "Emission Color": (1.0, 0.96, 0.90, 1),
                                            "Emission Strength": 4.0})
    return m


def _text(body, size, mat, loc, rot=(math.pi / 2, 0, 0), extrude=0.003):
    cu = bpy.data.curves.new("txt", type='FONT')
    cu.body = body
    cu.size = size
    cu.extrude = extrude
    cu.align_x = 'CENTER'
    cu.align_y = 'CENTER'
    try:
        cu.font = bpy.data.fonts.load(K_.X.FONT, check_existing=True)
    except RuntimeError:
        pass
    o = bpy.data.objects.new("txt", cu)
    o.data.materials.append(mat)
    o.location = loc
    o.rotation_euler = rot
    bpy.context.scene.collection.objects.link(o)
    return o


# ---------------------------------------------------------------- the shaft (static: it scrolls past the camera)
def build(K):
    m = _mats(K)
    z_lo, z_hi = ZF0 - 3.0, ZF_END + 4.0
    zc, h = (z_lo + z_hi) / 2, z_hi - z_lo
    K.box((0, WALL_Y + 0.10, zc), (6.0, 0.20, h), m["concrete"])                 # back wall of the shaft
    for s in (-1, 1):                                                         # guide rails (steel T) on the back wall
        K.box((s * RAIL_X, WALL_Y - 0.05, zc), (0.06, 0.10, h), m["railsteel"], bevel=0.006)
        K.box((s * RAIL_X, WALL_Y - 0.10, zc), (0.12, 0.02, h), m["railsteel"], bevel=0.004)
        z = z_lo
        while z < z_hi:                                                       # rail brackets every 1.5 m: they scroll by
            K.box((s * (RAIL_X + 0.10), WALL_Y - 0.02, z), (0.30, 0.06, 0.08), m["railsteel"], bevel=0.006)
            z += 1.5
    for n in range(0, FLOOR_END + 2):                                         # floor slabs and painted floor numbers
        zl = n * LEVEL
        if zl < z_lo - 1 or zl > z_hi + 1:
            continue
        K.box((0, WALL_Y - 0.02, zl - 0.12), (6.0, 0.10, 0.30), m["slab"], bevel=0.01)
        if n >= 0:
            _text(str(n + 1), 0.55, m["paint"], (-1.25, WALL_Y - 0.075, zl + 0.75))
    # hoist ropes from the car to the machine room, out of frame (static part: drawn per pose with the car)


# ---------------------------------------------------------------- the car, the box and the characters (per pose)
def _lights_follow(dz):
    for nm in ("Key", "Fill", "Rim", "Rim2"):
        o = bpy.data.objects.get(nm)
        if o is None:
            continue
        if "z0" not in o:
            o["z0"] = o.location.z
        o.location.z = o["z0"] + dz


def pose(K, k):
    m = _mats(K)
    t = k / FPS
    zf = floor_z(k)
    _lights_follow(zf - 1.1)             # the studio lights aim at z 1.6: keep them on the box
    # car: floor plate, roof with a light, four corner posts, a handrail at the back, guide shoes on the rails
    K.box((0, 0, zf - 0.06), (CAB_W, CAB_D, 0.12), m["cabsteel"], bevel=0.008)   # floor; its front fascia carries the maker plate
    K.box((0, 0, zf + CAB_H), (CAB_W, CAB_D, 0.06), m["cabsteel"], bevel=0.008)
    K.box((0, 0, zf + CAB_H - 0.035), (CAB_W * 0.6, CAB_D * 0.5, 0.01), m["ceiling"])
    for sx in (-1, 1):
        for sy in (-1, 1):
            K.box((sx * (CAB_W / 2 - 0.03), sy * (CAB_D / 2 - 0.03), zf + CAB_H / 2), (0.05, 0.05, CAB_H), m["cabsteel"],
                  bevel=0.006)
        for zz in (zf + 0.12, zf + CAB_H - 0.12):
            K.box((sx * (RAIL_X - 0.08), WALL_Y - 0.16, zz), (0.12, 0.12, 0.12), m["railsteel"], bevel=0.008)
            K.box((sx * (CAB_W / 2 + (RAIL_X - 0.08 - CAB_W / 2) / 2), (CAB_D / 2 + WALL_Y - 0.16) / 2 - 0.12, zz),
                  (RAIL_X - 0.08 - CAB_W / 2 + 0.04, 0.05, 0.05), m["railsteel"])
    K.seg(Vector((-CAB_W / 2 + 0.03, CAB_D / 2 - 0.08, zf + 0.78)), Vector((CAB_W / 2 - 0.03, CAB_D / 2 - 0.08, zf + 0.78)),
          0.018, m["cabsteel"])
    for dx in (-0.06, 0.0, 0.06):                                             # hoist ropes up out of frame
        K.seg(Vector((dx, 0.05, zf + CAB_H + 0.03)), Vector((dx, 0.05, zf + CAB_H + 6.0)), 0.009, m["railsteel"], caps=False)
    # the maker's plate on the floor's front fascia: the channel logo (clear of the text band and of the arrows' names)
    K.box((0, -CAB_D / 2 - 0.005, zf - 0.06), (0.92, 0.012, 0.10), m["plate"], bevel=0.004)
    lg = K.logo(-CAB_D / 2 - 0.016, zf - 0.06, 0.085)
    lg.location.x = 0
    # floor display on the right front post: the floor number and the direction arrow (lit while moving)
    fl = int(math.floor((zf + 0.4) / LEVEL)) + 1
    dx_, dz_ = CAB_W / 2 - 0.13, zf + 0.86
    K.box((dx_, -CAB_D / 2 + 0.005, dz_), (0.16, 0.02, 0.20), m["display"], bevel=0.005)
    _text(str(fl), 0.085, m["led"], (dx_ + 0.025, -CAB_D / 2 - 0.007, dz_ - 0.005), extrude=0.001)
    if speed(t) > 0.02:
        y_ = -CAB_D / 2 - 0.008
        me = bpy.data.meshes.new("arrow_up")
        me.from_pydata([(dx_ - 0.075, y_, dz_ - 0.025), (dx_ - 0.025, y_, dz_ - 0.025), (dx_ - 0.05, y_, dz_ + 0.03)], [],
                       [(0, 1, 2)])
        ob = bpy.data.objects.new("arrow_up", me)
        ob.data.materials.append(m["led"])
        bpy.context.scene.collection.objects.link(ob)
    # blue under the box: squeezed harder when N > mg (thinner, wider), relaxed when N < mg
    bt = blue_thick(t)
    n = n_rel(t)
    mood = "strain" if n > 1.05 else ("worried" if n < 0.95 else "tired")
    K.squeezed_blue(Vector((CX, -0.02, zf + bt / 2)), 0.40 + 0.25 * (n - 1), bt, mood)
    # the cardboard box: tape across the top and down the front
    c = box_c(k)
    K.box(c, (BOX, BOX, BOX), m["cardboard"], bevel=0.008)
    K.box(c + Vector((0, -BOX / 2 - 0.002, 0)), (0.09, 0.004, BOX * 0.999), m["tape"])
    K.box(c + Vector((0, 0, BOX / 2 + 0.002)), (0.09, BOX * 0.999, 0.004), m["tape"])
    # green hangs under the car floor, on the box's vertical: the weight (always the same size)
    hook = Vector((CX, -0.05, zf - 0.12))
    K.ring(hook + Z * 0.02, 0.03, 0.008, m["alu"])
    K.hanging_green(hook - Z * 0.01, 0.15, 0.18, "worried", sway_deg=4 * math.sin(2 * math.pi * t / 1.6))


def extra(K):
    return {"logo": K.px(Vector((0, -CAB_D / 2 - 0.02, ZF0 - 0.06)))}


if __name__ == "__main__" and "--" in sys.argv:
    K_.main(sys.modules[__name__])
