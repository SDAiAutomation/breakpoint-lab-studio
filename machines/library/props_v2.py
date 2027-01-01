"""Props « style v2 » (look explainer détaillé) : baril, couvercle/piston à segments, pétard,
gerbe de feu, flèche 3D et moteur monocylindre complet (engine_v2).

Le moteur engine_v2 garde les mêmes clés de meta que engine_cylinder, donc les anims
`crank` et `four_stroke` marchent dessus ; en plus il a des arbres à cames, des ressorts,
des conduits en coupe, un volant denté et des gaz en nuage (vert = mélange frais, brun = gaz brûlés).
"""
import math
import random

import bpy
from mathutils import Vector

from core import (material as M, band_material as BM, noise_material as NM, cyl, box, sphere, cone, torus, rod,
                  empty)
from props import _root, make_flash

ALL_PARTS = ("barrel", "piston", "rod", "crank", "flywheel", "valves", "springs", "cams", "plug", "ports", "gas")


def _metal(name="v2_steel", color="steel", rough=0.32):
    return M(name, color, metal=1.0, rough=rough)


def _dark():
    return M("v2_barrel", "barrel", metal=1.0, rough=0.45)


def _cutter(name, parent, size, loc):
    c = box(name, size, loc, None, parent)
    c.hide_render = True
    c.display_type = "WIRE"
    return c


def _cut(obj, cutter):
    m = obj.modifiers.new("cut", "BOOLEAN")
    m.operation = "DIFFERENCE"
    m.object = cutter


# ------------------------------------------------------------------ pièces simples
def _barrel_parts(name, r, radius, z0, z1, cut, top=False):
    """Tube noir (paroi 0.06) de z0 à z1, fond optionnel ; cut = moitié avant retirée."""
    h = z1 - z0
    shell = cyl(name + "_shell", radius + 0.06, h, (0, 0, (z0 + z1) / 2), _dark(), r, verts=64)
    hole = cyl(name + "_hole", radius, h + (0.0 if top else 0.4), (0, 0, (z0 + z1) / 2 - (0.06 if top else -0.2)),
               None, r, verts=64)
    hole.hide_render = True
    hole.display_type = "WIRE"
    _cut(shell, hole)
    if cut:
        c = _cutter(name + "_cutter", r, (radius * 3, radius * 2, h + 1), (0, -radius - 0.001, (z0 + z1) / 2))
        _cut(shell, c)
        return shell, c
    return shell, None


def make_barrel(ctx, name, pos=(0, 0, 0), radius=0.55, height=1.4, cut=False, bottom=True, **_):
    """Baril en fer noir (ouvert en haut). cut=True : vue en coupe."""
    r = _root(ctx, name, pos)
    shell, cutter = _barrel_parts(name, r, radius, 0.0, height, cut)
    if bottom:
        b = cyl(name + "_bottom", radius + 0.06, 0.06, (0, 0, 0.03), _dark(), r, verts=64)
        if cutter is not None:
            _cut(b, cutter)
    ctx.anchor(name, r, (0, 0, height / 2), size=height * 1.6)
    ctx.anchor(name + "_top", r, (0, 0, height), size=height)
    ctx.anchor(name + "_inside", r, (0, 0, 0.25), size=height)
    return r


def _piston_parts(name, parent, radius, height):
    steel = _metal("v2_piston", "steel", 0.3)
    groove = M("v2_groove", "steel_dark", metal=1.0, rough=0.5)
    cyl(name + "_body", radius, height, (0, 0, 0), steel, parent, verts=64, bevel=0.01)
    for k in range(3):
        cyl(name + f"_ring{k}", radius * 1.004, 0.035, (0, 0, height / 2 - 0.07 - k * 0.075), groove, parent, verts=64)
    cyl(name + "_pin", 0.085, radius * 2.02, (0, 0, -height * 0.18), groove, parent, verts=24, rot=(math.pi / 2, 0, 0))
    cyl(name + "_pin_end", 0.06, radius * 2.03, (0, 0, -height * 0.18), steel, parent, verts=24,
        rot=(math.pi / 2, 0, 0))


def make_lid(ctx, name, pos=(0, 0, 0), radius=0.5, height=0.55, **_):
    """Couvercle épais à rainures (deviendra le piston). Origine = centre."""
    r = _root(ctx, name, pos)
    _piston_parts(name, r, radius, height)
    ctx.anchor(name, r, (0, 0, 0), size=1.6)
    return r


def make_firecracker(ctx, name, pos=(0, 0, 0), length=1.0, radius=0.12, **_):
    """Pétard rouge + mèche + étincelle. Origine = bas."""
    r = _root(ctx, name, pos)
    cyl(name + "_body", radius, length, (0, 0, length / 2), M("cracker", "cracker", rough=0.45), r, verts=32)
    cyl(name + "_cap", radius * 1.01, 0.03, (0, 0, length), M("cracker_cap", "white", rough=0.5), r, verts=32)
    rod(name + "_fuse", (0, 0, length), (0.05, 0, length + 0.18), 0.012, M("fuse", "black", rough=0.8), r, verts=8)
    sphere(name + "_spark", 0.035, (0.05, 0, length + 0.19), M("spark", "fuel", emit=30.0), r, sub=2)
    ctx.anchor(name, r, (0, 0, length / 2), size=1.6)
    ctx.anchor(name + "_fuse", r, (0.05, 0, length + 0.19), size=0.6)
    return r


def make_fire_burst(ctx, name, pos=(0, 0, 0), radius=0.5, count=140, **_):
    """Gerbe de feu + éclats (cachée : la jouer avec l'anim `flash`)."""
    r = _root(ctx, name, pos)
    rnd = random.Random(3)
    mats = [M("burst_yellow", (1.0, 0.80, 0.20), emit=25.0), M("burst_orange", (1.0, 0.45, 0.05), emit=18.0),
            M("burst_orange", (1.0, 0.45, 0.05), emit=18.0), M("burst_red", (0.85, 0.12, 0.03), emit=8.0),
            M("burst_soot", (0.06, 0.05, 0.05), rough=0.9)]
    for i in range(count):
        a, e = rnd.uniform(0, 2 * math.pi), rnd.uniform(-0.2, 1.2)
        d = radius * rnd.uniform(0.15, 1.0)
        p = (math.cos(a) * math.cos(e) * d, math.sin(a) * math.cos(e) * d, abs(math.sin(e)) * d * 0.8)
        sphere(name + f"_p{i}", rnd.uniform(0.03, 0.11) * radius / 0.5, p, mats[i % 5], r, sub=1)
    tr = ctx.scale_track(r)
    for i in range(len(tr)):
        tr[i] = 0.0
    ctx.anchor(name, r, (0, 0, 0.1), size=2.0)
    return r


def make_arrow3d(ctx, name, pos=(0, 0, 0), length=0.9, rot=(0, 0, 0), color="red", **_):
    """Flèche rouge 3D (pointe vers +z, tourner avec rot en degrés)."""
    r = _root(ctx, name, pos)
    r.rotation_euler = tuple(math.radians(v) for v in rot)
    mat = M("arrow_" + color, color, rough=0.35, emit=0.3)
    cyl(name + "_shaft", 0.07, length * 0.65, (0, 0, length * 0.325), mat, r, verts=24)
    cone(name + "_head", 0.17, 0.0, length * 0.35, (0, 0, length * 0.65 + length * 0.175), mat, r)
    ctx.anchor(name, r, (0, 0, length / 2), size=1.5)
    return r


# ------------------------------------------------------------------ moteur complet
def make_engine_v2(ctx, name, pos=(0, 0, 0), stroke=0.8, bore=0.5, parts=ALL_PARTS, rot_z=0.0, **_):
    """Monocylindre 4 temps détaillé, en coupe. `parts` choisit les pièces visibles
    (pour construire la machine étape par étape). Ancres : <name>, _piston, _crank, _flywheel,
    _intake, _exhaust, _plug, _cam_in, _cam_ex, _spring, _chamber."""
    parts = set(parts)
    r = _root(ctx, name, pos, rot_z)
    cr = stroke / 2
    rl = stroke * 1.9
    ph = 0.55
    top_dead = cr + rl
    zh = top_dead + ph / 2 + 0.08                 # dessous de culasse
    steel = _metal()
    red = M("v2_valve_red", "valve_red", rough=0.4)
    spring_m = M("v2_spring", "spring", metal=1.0, rough=0.35)

    # vilebrequin : axe y (rotation x 90°) ; local y = monde +z, local z = monde -y
    crank = empty(name + "_crank", (0, 0, 0), r)
    crank.rotation_euler = (math.pi / 2, 0, 0)
    if "crank" in parts:
        cyl(name + "_shaft", 0.1, 0.9, (0, 0, 0.05), steel, crank, verts=32)
        box(name + "_web", (0.22, cr + 0.2, 0.1), (0, cr / 2, -0.12), steel, crank, bevel=0.02)
        cw = cyl(name + "_counter", 0.42, 0.1, (0, -0.12, -0.12), steel, crank, verts=48)
        cw.scale = (1.0, 0.55, 1.0)
        cyl(name + "_pin", 0.08, 0.32, (0, cr, -0.02), steel, crank, verts=24)
    fly = ctx.reg(name + "_fly", empty(name + "_fly", (0, 0, -0.32), crank))
    if "flywheel" in parts:
        dark_steel = _metal("v2_fly", "steel_dark", 0.4)
        R = 0.95
        cyl(name + "_flydisc", R, 0.12, (0, 0, 0), dark_steel, fly, verts=96, bevel=0.01)
        cyl(name + "_hub", 0.22, 0.2, (0, 0, 0), steel, fly, verts=32)
        for k in range(64):
            a = 2 * math.pi * k / 64
            box(name + f"_tooth{k}", (0.05, 0.07, 0.12), (math.cos(a) * (R + 0.03), math.sin(a) * (R + 0.03), 0),
                dark_steel, fly, rot=(0, 0, a))
    # bielle : origine au milieu (posée par _crank_pose)
    conrod = empty(name + "_rod", (0, 0, cr + rl / 2), r)
    if "rod" in parts:
        box(name + "_beam", (0.13, 0.07, rl - 0.3), (0, 0, 0), steel, conrod, bevel=0.015)
        torus(name + "_bigend", 0.13, 0.05, (0, 0, -rl / 2), steel, conrod, rot=(math.pi / 2, 0, 0))
        torus(name + "_smallend", 0.09, 0.04, (0, 0, rl / 2), steel, conrod, rot=(math.pi / 2, 0, 0))
    piston = empty(name + "_piston", (0, 0, top_dead), r)
    if "piston" in parts:
        _piston_parts(name + "_pst", piston, bore, ph)
    if "barrel" in parts:
        _barrel_parts(name + "_bar", r, bore + 0.015, top_dead - stroke - ph / 2 - 0.15, zh, cut=True)
        plate = cyl(name + "_plate", bore + 0.075, 0.12, (0, 0, zh + 0.06), _dark(), r, verts=64)
        _cut(plate, _cutter(name + "_pcut", r, (2.5 * bore, 2 * bore, 1), (0, -bore - 0.001, zh)))

    vx = bore * 0.48
    valves, cams = {}, []
    for side, key, th0 in ((-1, "intake", 45.0), (1, "exhaust", -225.0)):
        v = empty(name + "_" + key, (side * vx, 0, zh), r)
        valves[key] = v
        if "valves" in parts:
            cyl(name + f"_{key}_disc", 0.15, 0.04, (0, 0, 0.02), red, v, verts=48)
            cone(name + f"_{key}_neck", 0.15, 0.03, 0.08, (0, 0, 0.08), red, v)
            cyl(name + f"_{key}_stem", 0.025, 0.75, (0, 0, 0.45), steel, v, verts=12)
            cyl(name + f"_{key}_cap", 0.085, 0.05, (0, 0, 0.82), red, v, verts=32)
        sp = ctx.reg(name + f"_spring_{key[:2]}", empty(name + f"_spring_{key[:2]}", (0, 0, 0.5), v))
        if "springs" in parts:
            for k in range(6):
                torus(name + f"_{key}_coil{k}", 0.065, 0.014, (0, 0, k * 0.055), spring_m, sp)
        cam = empty(name + f"_cam_{key[:2]}", (side * vx, 0, zh + 0.85 + 0.12), r)
        cams.append((cam, th0))
        if "cams" in parts:
            cyl(name + f"_{key}_camshaft", 0.05, 1.3, (0, 0, 0), steel, cam, verts=24, rot=(math.pi / 2, 0, 0))
            cyl(name + f"_{key}_lobe_base", 0.12, 0.14, (0, 0, 0), _metal("v2_cam", "steel", 0.25), cam, verts=40,
                rot=(math.pi / 2, 0, 0))
            cyl(name + f"_{key}_lobe", 0.07, 0.14, (0.12, 0, 0), _metal("v2_cam", "steel", 0.25), cam, verts=32,
                rot=(math.pi / 2, 0, 0))
            box(name + f"_{key}_lobe_mid", (0.12, 0.14, 0.14), (0.06, 0, 0), _metal("v2_cam", "steel", 0.25), cam)
        pg = ctx.reg(name + f"_port_{key[:2]}", empty(name + f"_port_{key[:2]}", (0, 0, 0), r))
        if "ports" in parts:
            # coude lisse : quart de tore (rayon 0.55) coupé en deux (vue en coupe)
            pipe = _metal("v2_pipe", (0.72, 0.73, 0.75), 0.3)
            Rb, rp = 0.55, 0.16
            cx, cz = side * (vx + Rb), zh + 0.12
            elbow = torus(name + f"_{key}_elbow", Rb, rp, (cx, 0, cz), pipe, pg, rot=(math.pi / 2, 0, 0))
            elbow.data.update()
            # garde seulement le quart côté soupape et au-dessus du centre, puis retire la moitié avant
            _cut(elbow, _cutter(name + f"_{key}_c1", pg, (3, 3, 2), (cx, 0, cz - 1.0)))
            _cut(elbow, _cutter(name + f"_{key}_c2", pg, (2, 3, 3), (cx + side * 1.0, 0, cz)))
            _cut(elbow, _cutter(name + f"_{key}_c3", pg, (4, 2, 4), (cx, -1.0, cz)))
            stub = cyl(name + f"_{key}_stub", rp, 0.14, (side * vx, 0, zh + 0.06), pipe, pg, verts=32)
            _cut(stub, _cutter(name + f"_{key}_c4", pg, (1, 1, 1), (side * vx, -0.5, zh + 0.06)))
            flange = cyl(name + f"_{key}_flange", 0.22, 0.05, (cx + side * 0.01, 0, cz + Rb), pipe, pg, verts=32,
                         rot=(0, math.pi / 2, 0))
            _cut(flange, _cutter(name + f"_{key}_c5", pg, (1, 1, 1), (cx, -0.5, cz + Rb)))
    plug = ctx.reg(name + "_plug_g", empty(name + "_plug_g", (0, 0, zh), r))
    if "plug" in parts:
        ceramic = M("v2_ceramic", (0.95, 0.94, 0.9), rough=0.25)
        cyl(name + "_plug_thread", 0.05, 0.16, (0, 0, 0.04), steel, plug, verts=16)
        cyl(name + "_plug_hex", 0.085, 0.09, (0, 0, 0.18), _metal("v2_hex", "steel", 0.2), plug, verts=6)
        cyl(name + "_plug_body", 0.055, 0.32, (0, 0, 0.39), ceramic, plug, verts=24)
        cyl(name + "_plug_term", 0.03, 0.1, (0, 0, 0.6), steel, plug, verts=12)
        cyl(name + "_plug_tip", 0.012, 0.05, (0, 0, -0.02), steel, plug, verts=8)

    # gaz : cylindre accroché sous la culasse, hauteur = distance culasse-piston (anim four_stroke)
    gas = {}
    for key, c1, c2 in (("fresh", "gas_fresh", "gas_fresh2"), ("burnt", "gas_burnt", "gas_burnt2")):
        g = empty(name + f"_gas_{key}", (0, 0, zh), r)
        if "gas" in parts:
            body = cyl(name + f"_gas_{key}_v", bore * 0.985, 1.0, (0, 0, -0.5),
                       NM(f"v2_gas_{key}", c1, c2, scale=4.0, emit=0.4, alpha=0.92), g, verts=48)
            _cut(body, _cutter(name + f"_gas_{key}_cut", g, (3, 1.0, 3), (0, -0.5 - 0.02, -0.5)))
        gas[key] = g
        tr = ctx.scale_track(g)
        for i in range(len(tr)):
            tr[i] = 0.0
    flash = make_flash(ctx, name + "_flash", (0, 0, zh - 0.08), radius=bore * 0.9)
    flash.parent = r

    for key, o in (("crank", crank), ("rod", conrod), ("piston", piston), ("intake", valves["intake"]),
                   ("exhaust", valves["exhaust"]), ("cam_in", cams[0][0]), ("cam_ex", cams[1][0])):
        ctx.reg(f"{name}_{key}", o)
    ctx.meta[name] = {"piston": piston, "crank": crank, "rod": conrod, "r": cr, "l": rl,
                      "intake": valves["intake"], "exhaust": valves["exhaust"], "lift": 0.07, "flash": flash,
                      "fuel": None, "smoke": None, "cams": cams, "gas_fresh": gas["fresh"], "gas_burnt": gas["burnt"],
                      "zh": zh, "ptop": ph / 2}
    ctx.anchor(name, r, (0, 0, (zh + 1.1) / 2), size=zh + 1.3)
    ctx.anchor(name + "_piston", piston, (0, 0, 0), size=1.6)
    ctx.anchor(name + "_chamber", r, (0, 0, zh - 0.25), size=1.6)
    ctx.anchor(name + "_crank", crank, (0, 0, 0), size=2.0)
    ctx.anchor(name + "_flywheel", crank, (0.95, 0, -0.32), size=2.4)
    ctx.anchor(name + "_intake", valves["intake"], (0, 0, 0.3), size=1.4)
    ctx.anchor(name + "_exhaust", valves["exhaust"], (0, 0, 0.3), size=1.4)
    ctx.anchor(name + "_spring", valves["intake"], (0, 0, 0.62), size=1.0)
    ctx.anchor(name + "_cam_in", cams[0][0], (0, 0, 0), size=1.0)
    ctx.anchor(name + "_cam_ex", cams[1][0], (0, 0, 0), size=1.0)
    ctx.anchor(name + "_plug", r, (0, 0, zh + 0.4), size=1.0)
    ctx.anchor(name + "_top", r, (0, 0, zh + 0.9), size=2.2)
    return r


PROPS = {k[5:]: v for k, v in globals().items() if k.startswith("make_")}
