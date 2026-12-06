"""Catalogue d'objets. Chaque fonction : make_<type>(ctx, name, **params) -> objet racine.

Convention : la racine est un empty placé à `pos` ; les pièces sont enfants
(coordonnées locales). Les ancres servent au cadrage caméra et aux étiquettes.
"""
import math
import random
from mathutils import Vector

from core import (material as M, band_material as BM, cyl, box, sphere, cone, torus, rod, empty)


def _root(ctx, name, pos=(0, 0, 0), rot_z=0.0):
    r = empty(name, pos)
    r.rotation_euler = (0, 0, math.radians(rot_z))
    return ctx.reg(name, r)


# ------------------------------------------------------------ établi / clou
def make_plank(ctx, name, pos=(0, 0, 0), size=(0.6, 0.3, 0.08), **_):
    r = _root(ctx, name, pos)
    box(name + "_body", size, (0, 0, -size[2] / 2), M("bench", "bench", rough=0.8), r, bevel=0.004)
    ctx.anchor(name, r, (0, 0, 0), size=0.3)
    return r


def make_nail(ctx, name, pos=(0, 0, 0), length=0.10, sink=0.0, **_):
    """Clou dont la pointe est à `pos` - sink."""
    r = _root(ctx, name, pos)
    steel = M("nail_steel", "steel", metal=0.9, rough=0.3)
    z0 = -sink
    cyl(name + "_shank", 0.0035, length, (0, 0, z0 + length / 2), steel, r, verts=16)
    cone(name + "_tip", 0.0035, 0.0, 0.01, (0, 0, z0 - 0.005), steel, r, rot=(math.pi, 0, 0))
    cyl(name + "_head", 0.009, 0.003, (0, 0, z0 + length), steel, r, verts=24)
    ctx.anchor(name + "_head", r, (0, 0, z0 + length), size=0.06)
    ctx.anchor(name, r, (0, 0, z0 + length / 2), size=length)
    return r


def make_hammer(ctx, name, pos=(0, 0, 0), scale=1.0, rot=(0, 0, 0), **_):
    """Marteau à panne fendue. Origine = bas du manche (pivot pour `swing`).
    rot en degrés : (0, 90, 0) = manche horizontal vers +x, face de frappe vers le bas."""
    r = _root(ctx, name, pos)
    r.rotation_euler = tuple(math.radians(v) for v in rot)
    s = scale
    wood = M("hammer_wood", "wood", rough=0.7)
    steel = M("hammer_steel", "steel", metal=0.9, rough=0.3)
    cyl(name + "_handle", 0.014 * s, 0.32 * s, (0, 0, 0.16 * s), wood, r, verts=24)
    box(name + "_head", (0.11 * s, 0.03 * s, 0.035 * s), (0.01 * s, 0, 0.33 * s), steel, r, bevel=0.004 * s)
    cyl(name + "_face", 0.02 * s, 0.03 * s, (0.075 * s, 0, 0.33 * s), steel, r, rot=(0, math.pi / 2, 0))
    for side in (-1, 1):
        box(name + f"_claw{side}", (0.07 * s, 0.009 * s, 0.02 * s), (-0.075 * s, side * 0.008 * s, 0.315 * s),
            steel, r, rot=(0, math.radians(25), 0))
    ctx.anchor(name + "_head", r, (0.07 * s, 0, 0.33 * s), size=0.15 * s)
    ctx.anchor(name, r, (0, 0, 0.2 * s), size=0.35 * s)
    return r


# ------------------------------------------------------------ chantier
def make_pile(ctx, name, pos=(0, 0, 0), height=14.0, radius=0.45, embed=0.0, **_):
    """Pieu acier : bagues blanches, extrémité rouge. Haut à z = height - embed."""
    r = _root(ctx, name, pos)
    body = M("pile_steel", "pile", metal=0.5, rough=0.5)
    white = M("pile_ring", "white", rough=0.4)
    red = M("pile_red", "red", rough=0.4)
    zb = -embed
    cyl(name + "_body", radius, height, (0, 0, zb + height / 2), body, r)
    k = 1
    while k * 2.4 < height - 0.5:
        cyl(name + f"_ring{k}", radius * 1.01, 0.06, (0, 0, zb + k * 2.4), white, r)
        k += 1
    cyl(name + "_tip", radius * 1.01, 0.25, (0, 0, zb + 0.12), red, r)
    top = zb + height
    ctx.anchor(name + "_top", r, (0, 0, top), size=2.5)
    ctx.anchor(name + "_tip", r, (0, 0, zb), size=2.5)
    ctx.anchor(name, r, (0, 0, zb + height / 2), size=height)
    ctx.meta[name] = {"top": top, "radius": radius}
    return r


def make_ram(ctx, name, pos=(0, 0, 0), radius=0.9, height=1.5, **_):
    """Masse (piston / mouton). Origine = dessous."""
    r = _root(ctx, name, pos)
    steel = M("ram_steel", "steel", metal=0.85, rough=0.35)
    cyl(name + "_body", radius, height, (0, 0, height / 2), steel, r, bevel=0.03)
    torus(name + "_eye", 0.12, 0.035, (0, 0, height + 0.12), steel, r, rot=(math.pi / 2, 0, 0))
    ctx.anchor(name, r, (0, 0, height / 2), size=height * 1.6)
    ctx.anchor(name + "_top", r, (0, 0, height), size=height)
    ctx.anchor(name + "_bottom", r, (0, 0, 0), size=height)
    ctx.meta[name] = {"radius": radius, "height": height}
    return r


def make_anvil(ctx, name, pos=(0, 0, 0), radius=0.9, **_):
    """Enclume posée sur le pieu : collerette + plot. Origine = dessous."""
    r = _root(ctx, name, pos)
    steel = M("anvil_steel", "steel_dark", metal=0.7, rough=0.4)
    yellow = M("safety_yellow", "yellow", rough=0.5)
    cyl(name + "_flange", radius * 1.9, 0.22, (0, 0, 0.11), steel, r, bevel=0.03)
    cyl(name + "_block", radius * 0.85, 0.45, (0, 0, 0.22 + 0.225), steel, r, bevel=0.02)
    for a in range(4):
        ang = a * math.pi / 2 + math.pi / 4
        cyl(name + f"_bolt{a}", 0.11, 0.12, (math.cos(ang) * radius * 1.6, math.sin(ang) * radius * 1.6, 0.28),
            yellow, r, verts=16)
    ctx.anchor(name, r, (0, 0, 0.4), size=2.5)
    ctx.anchor(name + "_top", r, (0, 0, 0.67), size=2.0)
    ctx.meta[name] = {"top": 0.67}
    return r


def make_charge(ctx, name, pos=(0, 0, 0), radius=0.35, height=0.4, **_):
    """Charge explosive rayée jaune/noir. Origine = dessous."""
    r = _root(ctx, name, pos)
    cyl(name + "_body", radius, height, (0, 0, height / 2), BM("hazard", "yellow", "black", scale=6), r)
    ctx.anchor(name, r, (0, 0, height / 2), size=1.5)
    return r


def make_housing(ctx, name, pos=(0, 0, 0), radius=1.0, height=2.0, cut=True, color="orange", **_):
    """Cylindre/carter autour du mouton. cut=True : moitié avant retirée (vue en coupe hachurée)."""
    r = _root(ctx, name, pos)
    mat = BM("cutaway_" + color, color, "orange_line", scale=14, direction="DIAGONAL") if cut \
        else M("housing_" + color, color if color != "orange" else "yellow", rough=0.45)
    outer = cyl(name + "_shell", radius + 0.12, height, (0, 0, height / 2), mat, r)
    inner = cyl(name + "_hole", radius + 0.01, height + 0.6, (0, 0, height / 2), None, r)
    inner.hide_render = True
    m = outer.modifiers.new("hole", "BOOLEAN")
    m.operation = "DIFFERENCE"
    m.object = inner
    if cut:
        cutter = box(name + "_cutter", (3 * radius, 2 * radius, height + 1), (0, -radius - 0.02, height / 2), None, r)
        cutter.hide_render = True
        m2 = outer.modifiers.new("cut", "BOOLEAN")
        m2.operation = "DIFFERENCE"
        m2.object = cutter
    cyl(name + "_base", radius + 0.35, 0.18, (0, 0, -0.09), mat, r)
    ctx.anchor(name, r, (0, 0, height / 2), size=height * 1.5)
    ctx.anchor(name + "_side", r, (radius + 0.12, 0, height * 0.6), size=height)
    return r


def make_guide_rods(ctx, name, pos=(0, 0, 0), height=7.0, spread=1.4, **_):
    """Deux tiges guides + traverse jaune en haut."""
    r = _root(ctx, name, pos)
    chrome = M("chrome", "white", metal=1.0, rough=0.15)
    yellow = M("safety_yellow", "yellow", rough=0.5)
    for s in (-1, 1):
        cyl(name + f"_rod{s}", 0.06, height, (s * spread, 0, height / 2), chrome, r, verts=16)
    box(name + "_beam", (2 * spread + 0.5, 0.35, 0.25), (0, 0, height), yellow, r, bevel=0.03)
    ctx.anchor(name, r, (spread, 0, height * 0.6), size=height)
    ctx.anchor(name + "_top", r, (0, 0, height), size=3)
    return r


def make_collar(ctx, name, pos=(0, 0, 0), radius=1.0, spread=1.4, **_):
    """Collier jaune qui relie le mouton aux tiges guides (enfant du mouton conseillé)."""
    r = _root(ctx, name, pos)
    yellow = M("safety_yellow", "yellow", rough=0.5)
    torus(name + "_ring", radius + 0.08, 0.1, (0, 0, 0), yellow, r)
    for s in (-1, 1):
        box(name + f"_arm{s}", (spread - radius + 0.1, 0.2, 0.16), (s * (radius + spread) / 2 + s * 0.05, 0, 0), yellow, r)
        torus(name + f"_eye{s}", 0.1, 0.04, (s * spread, 0, 0), yellow, r)
    return r


def make_hook_block(ctx, name, pos=(0, 0, 0), cable=80.0, **_):
    """Moufle jaune/noire + crochet + câble qui monte hors champ. Origine = bas du crochet."""
    r = _root(ctx, name, pos)
    hz = BM("hazard", "yellow", "black", scale=6)
    steel = M("hook_steel", "steel_dark", metal=0.8, rough=0.35)
    box(name + "_block", (0.6, 0.45, 0.7), (0, 0, 0.75), hz, r, bevel=0.03)
    torus(name + "_hook", 0.17, 0.05, (0, 0, 0.2), BM("hazard", "yellow", "black"), r, rot=(math.pi / 2, 0, 0))
    cyl(name + "_cable", 0.025, cable, (0, 0, 1.1 + cable / 2), M("cable", "black", rough=0.6), r, verts=8)
    ctx.anchor(name, r, (0, 0, 0.6), size=2.0)
    return r


def make_crane(ctx, name, pos=(0, 0, 0), rot_z=0.0, boom=30.0, angle=72.0, hoist=None, **_):
    """Grue à flèche treillis. Ancre <name>_tip = bout de flèche."""
    r = _root(ctx, name, pos, rot_z)
    white = M("crane_white", "white", rough=0.5)
    dark = M("crane_dark", "black", rough=0.7)
    lattice = M("lattice", "white", metal=0.3, rough=0.5)
    for s in (-1, 1):
        box(name + f"_track{s}", (4.6, 0.9, 0.9), (0, s * 1.6, 0.45), dark, r, bevel=0.1)
    box(name + "_body", (3.4, 2.6, 1.6), (-0.4, 0, 1.7), white, r, bevel=0.08)
    box(name + "_cab", (1.2, 1.1, 1.3), (1.0, -0.9, 3.0), white, r, bevel=0.06)
    a = math.radians(angle)
    foot = Vector((1.2, 0, 2.4))
    tip = foot + Vector((math.cos(a), 0, math.sin(a))) * boom
    w = 0.55
    chords = [Vector((0, dy, dz)) for dy in (-w, w) for dz in (-w * 0.6, w * 0.6)]
    for i, c in enumerate(chords):
        rod(name + f"_chord{i}", foot + c * 1.3, tip + c * 0.4, 0.05, lattice, r, verts=8)
    n = int(boom / 1.2)
    for k in range(n):
        p = k / n
        q = (k + 1) / n
        s1 = 1.3 - 0.9 * p
        s2 = 1.3 - 0.9 * q
        pa = foot.lerp(tip, p)
        pb = foot.lerp(tip, q)
        for dy in (-w, w):
            rod(name + f"_lace{k}_{dy}", pa + Vector((0, dy, -w * 0.6)) * s1, pb + Vector((0, dy, w * 0.6)) * s2,
                0.025, lattice, r, verts=6)
    rod(name + "_pendant", Vector((-1.8, 0, 2.5)), tip, 0.03, dark, r, verts=6)
    hoist = boom * 0.6 if hoist is None else hoist
    if hoist > 0:
        rod(name + "_hoist", tip, tip - Vector((0, 0, hoist)), 0.025, dark, r, verts=6)
    ctx.anchor(name + "_tip", r, tuple(tip), size=6)
    ctx.anchor(name, r, (0, 0, 2.5), size=8)
    return r


def make_cone(ctx, name, pos=(0, 0, 0), **_):
    r = _root(ctx, name, pos)
    cone(name + "_c", 0.22, 0.03, 0.7, (0, 0, 0.35), M("traffic_cone", "cone", rough=0.5), r)
    box(name + "_base", (0.5, 0.5, 0.05), (0, 0, 0.025), M("traffic_cone", "cone"), r)
    return r


def make_fuel_spray(ctx, name, pos=(0, 0, 0), radius=0.7, count=60, height=0.35, size=1.0, color="fuel",
                    emit=2.0, **_):
    """Gouttelettes / fumée (à animer avec appear/vanish/spray)."""
    r = _root(ctx, name, pos)
    mat = M("drop_" + color, color, rough=0.2, emit=emit)
    rnd = random.Random(7)
    for i in range(count):
        a = rnd.uniform(0, 2 * math.pi)
        d = rnd.uniform(0, radius) * rnd.uniform(0.3, 1)
        z = rnd.uniform(0, height)
        sphere(name + f"_d{i}", rnd.uniform(0.025, 0.05) * size, (math.cos(a) * d, math.sin(a) * d, z), mat, r, sub=1)
    ctx.anchor(name, r, (0, 0, 0.15), size=1.5)
    return r


def make_flash(ctx, name, pos=(0, 0, 0), radius=1.0, **_):
    """Boule de feu (cachée par défaut : utiliser l'anim `flash`)."""
    r = _root(ctx, name, pos)
    sphere(name + "_core", radius * 0.6, (0, 0, 0), M("fire_core", "fuel", emit=25.0), r)
    sphere(name + "_glow", radius, (0, 0, 0), M("fire_glow", "fire", emit=12.0, alpha=0.5), r)
    track = ctx.scale_track(r)  # caché tant qu'aucun flash n'est joué
    for i in range(len(track)):
        track[i] = 0.0
    ctx.anchor(name, r, (0, 0, 0), size=2.0)
    return r


def make_piston_cylinder(ctx, name, pos=(0, 0, 0), bore=0.5, stroke=0.8, rot_z=0.0, **_):
    """Cylindre transparent + piston + bielle + vilebrequin (anim `crank`).
    rot_z=90 : axe du vilebrequin le long de x (moteur en ligne vu de côté)."""
    r = _root(ctx, name, pos, rot_z)
    crank_r = stroke / 2
    rod_len = stroke * 1.8
    glass = M("glass", (0.55, 0.62, 0.70), rough=0.0, alpha=0.09)
    steel = M("piston_steel", "steel", metal=0.9, rough=0.25)
    dark = M("crank_dark", "steel_dark", metal=0.8, rough=0.4)
    top_dead = crank_r + rod_len
    liner_h = stroke + 0.9
    cyl(name + "_liner", bore + 0.04, liner_h, (0, 0, top_dead - stroke + liner_h / 2 - 0.1), glass, r)
    piston = cyl(name + "_piston", bore, 0.4, (0, 0, top_dead), steel, r)
    crank = cyl(name + "_crank", crank_r * 1.4, 0.15, (0, 0, 0), dark, r, rot=(math.pi / 2, 0, 0))
    # axe du maneton : local y du vilebrequin = monde +z (rotation x de 90°)
    cyl(name + "_pin", 0.06, 0.25, (0, crank_r, 0), steel, crank)
    conrod = cyl(name + "_rod", 0.06, rod_len, (0, 0, crank_r + rod_len / 2), steel, r, verts=12)
    ctx.meta[name] = {"piston": piston, "crank": crank, "rod": conrod, "r": crank_r, "l": rod_len}
    ctx.anchor(name, r, (0, 0, top_dead), size=stroke * 4)
    ctx.anchor(name + "_piston", piston, (0, 0, 0.2), size=1.5)
    return r


def make_engine_cylinder(ctx, name, pos=(0, 0, 0), bore=0.5, stroke=0.8, head=True, rot_z=0.0, **_):
    """Cylindre de moteur 4 temps en coupe : piston, bielle, vilebrequin, culasse hachurée,
    soupape d'admission (gauche, conduit bleu), d'échappement (droite, conduit rouge), bougie.
    Crée aussi <name>_flash, <name>_fuel, <name>_smoke (cachés) pour l'anim `four_stroke`."""
    r = make_piston_cylinder(ctx, name, pos, bore, stroke, rot_z)
    m = ctx.meta[name]
    top_dead = m["r"] + m["l"]
    zh = top_dead + 0.2 + 0.07                      # dessous de culasse
    steel = M("valve_steel", "steel", metal=1.0, rough=0.3)
    ceramic = M("plug_ceramic", "white", rough=0.3)
    vx = bore * 0.45
    valves = {}
    for side, key, col in ((-1, "intake", (0.25, 0.55, 0.95)), (1, "exhaust", (0.85, 0.30, 0.15))):
        v = empty(name + "_" + key, (side * vx, 0, zh), r)
        cyl(name + f"_{key}_disc", bore * 0.32, 0.035, (0, 0, 0.018), steel, v, verts=32)
        cyl(name + f"_{key}_stem", 0.025, 0.6, (0, 0, 0.32), steel, v, verts=12)
        valves[key] = v
        if head:
            port = M("port_" + key, col, rough=0.5, alpha=0.55)
            rod(name + f"_{key}_port", (side * vx, -0.02, zh + 0.12), (side * (vx + 0.55), -0.02, zh + 0.55), bore * 0.3,
                port, r, verts=24)
    if head:
        cut = BM("cutaway_orange", "orange", "orange_line", scale=14)
        box(name + "_head", (bore * 2.4, bore * 1.2, 0.55), (0, bore * 0.6 + 0.04, zh + 0.275), cut, r, bevel=0.01)
    cyl(name + "_plug", 0.06, 0.45, (0, 0, zh + 0.22), ceramic, r, verts=16)
    cyl(name + "_plug_hex", 0.09, 0.08, (0, 0, zh + 0.5), M("plug_hex", "steel_dark", metal=1.0, rough=0.35), r,
        verts=6)
    piston = m["piston"]
    fuel = make_fuel_spray(ctx, name + "_fuel", (0, 0, 0.22), radius=bore * 0.8, count=45, height=0.04, size=0.8)
    fuel.parent = piston
    smoke = make_fuel_spray(ctx, name + "_smoke", (0, 0, 0.22), radius=bore * 0.8, count=45, height=0.04, size=1.1,
                            color="steel_dark", emit=0.0)
    smoke.parent = piston
    flash = make_flash(ctx, name + "_flash", (0, 0, zh - 0.04), radius=bore * 0.75)
    flash.parent = r
    for o in (fuel, smoke):
        tr = ctx.scale_track(o)
        for i in range(len(tr)):
            tr[i] = 0.0
    m.update({"intake": valves["intake"], "exhaust": valves["exhaust"], "flash": flash, "fuel": fuel, "smoke": smoke,
              "lift": 0.09})
    ctx.anchor(name + "_plug", r, (0, 0, zh + 0.3), size=1.2)
    ctx.anchor(name + "_intake", r, (-vx - 0.35, 0, zh + 0.4), size=1.2)
    ctx.anchor(name + "_exhaust", r, (vx + 0.35, 0, zh + 0.4), size=1.2)
    ctx.anchor(name + "_crank", m["crank"], (0, 0, 0), size=1.5)
    return r


def make_bar(ctx, name, p1=(0, 0, 0), p2=(1, 0, 0), radius=0.08, color="steel_dark", metal=1.0, **_):
    """Barre/arbre entre deux points (ex. arbre du vilebrequin d'un 4 cylindres)."""
    r = _root(ctx, name, (0, 0, 0))
    rod(name + "_bar", p1, p2, radius, M("bar_" + str(color), color, metal=metal, rough=0.35), r, verts=24)
    ctx.anchor(name, r, tuple((a + b) / 2 for a, b in zip(p1, p2)), size=max(1.0, abs(p2[0] - p1[0])))
    return r


def make_soil_section(ctx, name, pos=(0, 0, 0), width=30.0, depth=10.0, **_):
    """Tranche de sol en couches (vue en coupe derrière le pieu)."""
    r = _root(ctx, name, pos)
    layers = [("sand", 0.8), ("soil", 3.2), ("soil_light", 2.0), ("sand_dark", depth)]
    z = 0.0
    for i, (col, th) in enumerate(layers):
        box(name + f"_layer{i}", (width, 0.4, th), (0, 0.6, z - th / 2), M("layer_" + col, col, rough=0.9), r)
        z -= th
    ctx.anchor(name, r, (0, 0, -2), size=6)
    return r


PROPS = {k[5:]: v for k, v in globals().items() if k.startswith("make_")}
