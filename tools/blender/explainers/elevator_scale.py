"""Explainer 22 (Muse brief, 28/12/2026): you (a pink character, 60 kg) stand on a bathroom scale in an elevator.

The camera rides with the car, the shaft scrolls past. Blue (the normal force N) is squeezed between the scale and your
feet, green (your weight mg) hangs under the car floor on your vertical: green never changes, only blue does.
Phases (= physics.phases in the config, g = 1): accelerating up (a = +0.2 g: N = 1.2 mg, the scale reads 72 kg),
accelerating down (a = -0.2 g: N = 0.8 mg, 48 kg), then the cable is cut: free fall (a = -g: N = 0, you float just off
blue, the scale reads 0). The scale's reading is drawn by the engine (readouts, anchor "s").

    blender -b -P tools/blender/explainers/elevator_scale.py -- --out work/stills --keys f015,f075,f150,f240 --samples 64
"""
import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import explainer_kit as K_                       # noqa: E402

FPS = 30
DUR = 13.0
NPOSE = int(DUR * FPS)
Z, XA = K_.Z, K_.XA
PLINTH = False                                   # no studio plinth: the logo is the car's maker plate
CZ = 0.62                                        # camera height above the car floor (green clears y 1440)
CAMERA = dict(z=0.0 + CZ, d=7.8, lens=60)

# physics (same numbers as the config): g = 1, a = +0.2, -0.2, -1 (free fall) -> N = 1.2 mg, 0.8 mg, 0
A_REL = 0.2
T_UP, T_DN = 3.2, 6.4
PHASES = [(0.0, T_UP, +A_REL), (T_UP, T_DN, -A_REL), (T_DN, DUR, -1.0)]
# the car's motion on screen: the phases' accelerations, scaled (1 g on screen = A_SCR m/s^2), moving up at frame 0
V0, A_SCR = 0.45, 0.9
LEVEL = 3.0


def _va(t):
    """speed and distance at t (exact, piecewise-constant acceleration)"""
    v, d, t0 = V0, 0.0, 0.0
    for p0, p1, a in PHASES:
        if t <= p0:
            break
        h = min(t, p1) - p0
        acc = A_SCR * a
        d += v * h + 0.5 * acc * h * h
        v += acc * h
    return v, d


def speed(t):
    return _va(t)[0]


ZF0 = 4 * LEVEL + 0.0                             # starts level with floor 5
def floor_z(k):
    return ZF0 + _va(k / FPS)[1]


ZMIN = ZF0 + min(_va(i / 10)[1] for i in range(int(DUR * 10) + 1))
ZMAX = ZF0 + max(_va(i / 10)[1] for i in range(int(DUR * 10) + 1))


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


CAB_W, CAB_D, CAB_H = 1.30, 0.80, 1.40
RAIL_X = 0.82
WALL_Y = 0.62
BOX = 0.44
CX = -0.10                                       # the box stands a little left of centre (the v / a arrows go right)
V_SCALE = 0.30                                   # velocity arrow tip: world metres per m/s (the engine clamps its length)


SC_W, SC_D, SC_H = 0.52, 0.36, 0.06                # the bathroom scale
YOU_H, YOU_R = 0.26, 0.16                        # you: capsule body (pink), the same build as the force characters
LIFT = 0.10                                      # free fall: your feet float this far above blue


def blue_thick(t):
    n = n_rel(t)
    return 0.30 - 0.50 * (n - 1) if n > 0.4 else 0.30   # 1.2 mg: 0.20 m, 0.8 mg: 0.40 m; free fall: relaxed, untouched


def float_up(t):
    return LIFT * (1 - min(1.0, n_rel(t) / 0.8)) if n_rel(t) < 0.8 else 0.0


def feet_z(k):
    t = k / FPS
    return floor_z(k) + SC_H + blue_thick(t) + float_up(t)


def you_c(k):
    return Vector((CX, -0.02, feet_z(k) + 0.20 + YOU_H / 2 + YOU_R * 0.6))


def anchors(k):
    return {"c": you_c(k), "s": Vector((CX, -SC_D / 2, floor_z(k) + SC_H / 2))}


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
    m["you"] = X.toy("you", (0.86, 0.30, 0.52, 1))
    m["scale"] = X.mat("Scale", **{"Base Color": (0.93, 0.93, 0.92, 1), "Roughness": 0.3})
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
    z_lo, z_hi = ZMIN - 4.0, ZMAX + 5.0
    zc, h = (z_lo + z_hi) / 2, z_hi - z_lo
    K.box((0, WALL_Y + 0.10, zc), (6.0, 0.20, h), m["concrete"])                 # back wall of the shaft
    for s in (-1, 1):                                                         # guide rails (steel T) on the back wall
        K.box((s * RAIL_X, WALL_Y - 0.05, zc), (0.06, 0.10, h), m["railsteel"], bevel=0.006)
        K.box((s * RAIL_X, WALL_Y - 0.10, zc), (0.12, 0.02, h), m["railsteel"], bevel=0.004)
        z = z_lo
        while z < z_hi:                                                       # rail brackets every 1.5 m: they scroll by
            K.box((s * (RAIL_X + 0.10), WALL_Y - 0.02, z), (0.30, 0.06, 0.08), m["railsteel"], bevel=0.006)
            z += 1.5
    for n in range(0, int(ZMAX / LEVEL) + 3):                                         # floor slabs and painted floor numbers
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
    for dx in (-0.06, 0.0, 0.06):                                             # hoist ropes up out of frame; cut in free fall
        top = zf + CAB_H + (6.0 if t < T_DN else 0.16 + 0.04 * dx / 0.06)
        K.seg(Vector((dx, 0.05, zf + CAB_H + 0.03)), Vector((dx + (0 if t < T_DN else 0.05 * dx / 0.06), 0.05, top)), 0.009,
              m["railsteel"], caps=False)
    # the maker's plate on the floor's front fascia: the channel logo (clear of the text band and of the arrows' names)
    K.box((0, -CAB_D / 2 - 0.005, zf - 0.06), (0.92, 0.012, 0.10), m["plate"], bevel=0.004)
    lg = K.logo(-CAB_D / 2 - 0.016, zf - 0.06, 0.085)
    lg.location.x = 0
    # floor display on the right front post: the floor number and the direction arrow (lit while moving)
    fl = int(math.floor((zf + 0.4) / LEVEL)) + 1
    dx_, dz_ = CAB_W / 2 - 0.13, zf + 0.86
    K.box((dx_, -CAB_D / 2 + 0.005, dz_), (0.16, 0.02, 0.20), m["display"], bevel=0.005)
    _text(str(fl), 0.085, m["led"], (dx_ + 0.025, -CAB_D / 2 - 0.007, dz_ - 0.005), extrude=0.001)
    if abs(speed(t)) > 0.02:
        y_ = -CAB_D / 2 - 0.008
        s_ = 1 if speed(t) > 0 else -1
        me = bpy.data.meshes.new("arrow_up")
        me.from_pydata([(dx_ - 0.075, y_, dz_ - 0.025 * s_), (dx_ - 0.025, y_, dz_ - 0.025 * s_), (dx_ - 0.05, y_, dz_ + 0.03 * s_)], [],
                       [(0, 1, 2)])
        ob = bpy.data.objects.new("arrow_up", me)
        ob.data.materials.append(m["led"])
        bpy.context.scene.collection.objects.link(ob)
    # the bathroom scale on the car floor (its reading is drawn by the engine)
    K.box((CX, 0, zf + SC_H / 2), (SC_W, SC_D, SC_H), m["scale"], bevel=0.015)
    K.box((CX, -SC_D / 2 - 0.002, zf + SC_H / 2), (0.16, 0.004, 0.035), m["display"], bevel=0.003)
    # blue on the scale: squeezed under your feet when N > mg, relaxed when N < mg; in free fall untouched (you float off)
    bt = blue_thick(t)
    n = n_rel(t)
    mood = "strain" if n > 1.05 else ("tired" if n > 0.4 else "worried")
    K.squeezed_blue(Vector((CX, -0.02, zf + SC_H + bt / 2)), 0.40 + 0.25 * max(n - 1, -0.2), bt, mood)
    # you: pink, standing on blue, arms down (raised a little in free fall)
    fz = feet_z(k)
    fl = float_up(t) / LIFT
    feet = (Vector((CX - 0.09, -0.04, fz)), Vector((CX + 0.09, -0.04, fz)))
    c = you_c(k)
    hands = (c + Vector((-YOU_R * 1.25, -0.06, -0.10 + 0.32 * fl)), c + Vector((YOU_R * 1.25, -0.06, -0.10 + 0.32 * fl)))
    ymood = "strain" if n > 1.05 else ("tired" if n > 0.4 else "worried")
    K.char("you", feet, Z, hands, ymood, m, height=YOU_H, r=YOU_R)
    # green hangs under the car floor, on your vertical: your weight (always the same size)
    hook = Vector((CX, -0.05, zf - 0.12))
    K.ring(hook + Z * 0.02, 0.03, 0.008, m["alu"])
    K.hanging_green(hook - Z * 0.01, 0.15, 0.18, "worried", sway_deg=4 * math.sin(2 * math.pi * t / 1.6))


def extra(K):
    return {"logo": K.px(Vector((0, -CAB_D / 2 - 0.02, ZF0 - 0.06)))}


if __name__ == "__main__" and "--" in sys.argv:
    K_.main(sys.modules[__name__])
