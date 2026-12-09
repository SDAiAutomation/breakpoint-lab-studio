"""Serrure à goupilles (pin tumbler) en coupe + clé dentelée + pêne.

Repère local : axe du barillet = x (la clé entre par x<0), z vers le haut, coupe = moitié avant (y<0) retirée.
Ligne de cisaillement (shear line) = haut du rotor, z = R.
Anim associée : `lock_play` (anims.py) — insertion de la clé, goupilles qui suivent les dents,
rotation du rotor si (et seulement si) toutes les coupures sont sur la ligne, recul du pêne.
"""
import math

import bmesh
import bpy

from core import material as M, cyl, box, torus, empty
from props import _root
from props_v2 import _cutter, _cut

R = 0.6                      # rayon du rotor = ligne de cisaillement
Z_REST = -0.22               # bas d'une goupille de clé sans clé
TOWER_TOP = 2.05
PIN_R = 0.1
DRIVER_L = 0.5
PIN_X = [0.7 + 0.5 * i for i in range(5)]
KEY_TIP = 3.1
KEY_BOTTOM = -0.42
KEY_TOP = 0.25
DEFAULT_PINS = [0.55, 0.75, 0.45, 0.65, 0.5]          # longueurs des goupilles de clé


def key_profile(cuts):
    """Arête supérieure de la clé (x, z), clé entièrement insérée. cuts = hauteur de chaque creux."""
    pts = [(-0.15, KEY_TOP)]
    for x, c in zip(PIN_X, cuts):
        pts += [(x - 0.2, min(KEY_TOP, c + 0.17)), (x - 0.05, c), (x + 0.05, c), (x + 0.2, min(KEY_TOP, c + 0.17))]
    pts += [(KEY_TIP - 0.12, 0.02), (KEY_TIP, -0.25)]
    return pts


def profile_height(pts, u):
    if u < pts[0][0] or u > pts[-1][0]:
        return None
    for (x0, z0), (x1, z1) in zip(pts, pts[1:]):
        if x0 <= u <= x1:
            return z0 + (z1 - z0) * (u - x0) / max(1e-6, x1 - x0)
    return None


def _key_mesh(name, pts, mat, parent):
    """Lame de clé : profil extrudé en épaisseur (y)."""
    outline = [(pts[-1][0], KEY_BOTTOM + 0.05), (pts[-1][0] - 0.05, KEY_BOTTOM), (-0.15, KEY_BOTTOM)] + pts
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    verts = [bm.verts.new((x, -0.05, z)) for x, z in outline]
    face = bm.faces.new(verts)
    res = bmesh.ops.extrude_face_region(bm, geom=[face])
    moved = [g for g in res["geom"] if isinstance(g, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, verts=moved, vec=(0, 0.1, 0))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    o.data.materials.append(mat)
    o.parent = parent
    return o


def make_pin_lock(ctx, name, pos=(0, 0, 0), pins=DEFAULT_PINS, key="right", wrong_cuts=None,
                  parts=("housing", "plug", "pins", "drivers", "springs", "bolt", "key"), rot=(0, 0, 0), **_):
    """Serrure complète. key = "right" (bonne clé), "wrong" (mauvaise clé : `wrong_cuts`) ou "none"."""
    parts = set(parts)
    r = _root(ctx, name, pos)
    r.rotation_euler = tuple(math.radians(v) for v in rot)   # (0, -90, 0) : serrure debout, clé par le bas
    steel = M("lock_steel", (0.55, 0.58, 0.63), metal=1.0, rough=0.35)
    housing_m = M("lock_housing", (0.50, 0.52, 0.56), metal=1.0, rough=0.38)
    brass = M("lock_brass", (0.86, 0.66, 0.26), metal=1.0, rough=0.3)
    red = M("lock_keypin", (0.78, 0.07, 0.05), metal=0.0, rough=0.45)
    blue = M("lock_driver", (0.10, 0.30, 0.85), metal=0.0, rough=0.45)
    spring_m = M("v2_spring", "spring", metal=1.0, rough=0.35)
    key_m = M("lock_key", (0.78, 0.80, 0.84), metal=1.0, rough=0.25)

    # carter (fixe) : manchon autour du rotor + tour des goupilles, coupé à l'avant
    hs = ctx.reg(name + "_housing", empty(name + "_housing", (0, 0, 0), r))
    if "housing" in parts:
        hcut = _cutter(name + "_hcut", hs, (8, 2, 6), (1.6, -1.0, 0.5))
        sleeve = cyl(name + "_sleeve", R + 0.18, 3.35, (1.6, 0, 0), housing_m, hs, verts=64, rot=(0, math.pi / 2, 0))
        hole = cyl(name + "_sleeve_hole", R + 0.005, 3.6, (1.6, 0, 0), None, hs, verts=64, rot=(0, math.pi / 2, 0))
        hole.hide_render = True
        hole.display_type = "WIRE"
        _cut(sleeve, hole)
        _cut(sleeve, hcut)
        tower = box(name + "_tower", (2.6, 0.62, TOWER_TOP - R + 0.12), (1.7, 0, (R + TOWER_TOP) / 2 + 0.06), housing_m,
                    hs, bevel=0.02)
        _cut(tower, hcut)
        face = cyl(name + "_face", R + 0.3, 0.12, (-0.06, 0, 0), housing_m, hs, verts=64, rot=(0, math.pi / 2, 0))
        _cut(face, hcut)

    # rotor (tourne autour de x)
    plug = ctx.reg(name + "_plug", empty(name + "_plug", (0, 0, 0), r))
    if "plug" in parts:
        pcut = _cutter(name + "_pcut", plug, (8, 2, 4), (1.6, -1.0, 0))
        body = cyl(name + "_plugbody", R, 3.3, (1.65, 0, 0), brass, plug, verts=64, rot=(0, math.pi / 2, 0))
        _cut(body, pcut)
        cam = box(name + "_cam", (0.18, 0.3, 0.55), (3.42, 0, -0.5), brass, plug, bevel=0.02)
        cyl(name + "_tail", 0.25, 0.18, (3.38, 0, 0), brass, plug, verts=32, rot=(0, math.pi / 2, 0))
        _ = cam

    kps, dps, sps = [], [], []
    for i, (x, L) in enumerate(zip(PIN_X, pins)):
        kp = ctx.reg(f"{name}_kp{i}", empty(f"{name}_kp{i}", (x, 0, Z_REST), plug))
        if "pins" in parts:
            cyl(f"{name}_kp{i}_m", PIN_R, L, (0, 0, L / 2), red, kp, verts=24)
            cyl(f"{name}_kp{i}_tip", PIN_R * 0.6, 0.04, (0, 0, 0.0), red, kp, verts=24)
        dp = ctx.reg(f"{name}_dp{i}", empty(f"{name}_dp{i}", (x, 0, Z_REST + L), hs))
        if "drivers" in parts:
            cyl(f"{name}_dp{i}_m", PIN_R, DRIVER_L, (0, 0, DRIVER_L / 2), blue, dp, verts=24)
        sp = ctx.reg(f"{name}_sp{i}", empty(f"{name}_sp{i}", (x, 0, TOWER_TOP), hs))
        sp.scale = (1.0, 1.0, TOWER_TOP - (Z_REST + L + DRIVER_L))      # ressort au repos
        if "springs" in parts:
            for k in range(9):
                torus(f"{name}_sp{i}_c{k}", PIN_R * 0.85, 0.018, (0, 0, -(k + 0.5) / 9), spring_m, sp)
        kps.append(kp)
        dps.append(dp)
        sps.append(sp)

    bolt = ctx.reg(name + "_bolt", empty(name + "_bolt", (0, 0, 0), r))
    if "bolt" in parts:
        box(name + "_boltbody", (1.8, 0.4, 0.45), (4.55, 0, -0.95), steel, bolt, bevel=0.04)
        box(name + "_bolttab", (0.25, 0.4, 0.35), (3.75, 0, -0.65), steel, bolt, bevel=0.02)

    right_cuts = [R - L for L in pins]
    cuts = right_cuts if key != "wrong" else (wrong_cuts or [c + d for c, d in zip(right_cuts, (0.12, -0.1, 0.0, 0.14, -0.08))])
    profile = key_profile(cuts)
    keyo = ctx.reg(name + "_key", empty(name + "_key", (0, 0, 0), plug))
    if "key" in parts and key != "none":
        _key_mesh(name + "_blade", profile, key_m, keyo)
        cyl(name + "_shoulder", 0.12, 0.3, (-0.3, 0, -0.08), key_m, keyo, verts=24, rot=(0, math.pi / 2, 0))
        bow = cyl(name + "_bow", 0.75, 0.12, (-1.15, 0, -0.08), key_m, keyo, verts=64, rot=(math.pi / 2, 0, 0))
        hole = cyl(name + "_bowhole", 0.2, 0.4, (-1.45, 0, -0.08), None, keyo, verts=32, rot=(math.pi / 2, 0, 0))
        hole.hide_render = True
        hole.display_type = "WIRE"
        _cut(bow, hole)

    ctx.meta[name] = {"plug": plug, "key": keyo, "bolt": bolt, "kps": kps, "dps": dps, "sps": sps, "pins": list(pins),
                      "profile": profile if key != "none" else None, "has_key": key != "none"}
    ctx.anchor(name, r, (1.8, 0, 0.45), size=4.3)
    ctx.anchor(name + "_pins", r, (1.7, 0, 0.75), size=2.4)
    ctx.anchor(name + "_shear", r, (1.7, 0, R), size=1.4)
    ctx.anchor(name + "_shear_r", r, (3.0, 0, R), size=1.0)
    ctx.anchor(name + "_keypin", kps[2], (0, 0, 0.2), size=1.0)
    ctx.anchor(name + "_driver", dps[2], (0, 0, 0.25), size=1.0)
    ctx.anchor(name + "_spring", sps[2], (0, 0, -0.3), size=1.0)
    ctx.anchor(name + "_plug", plug, (1.6, 0, -0.3), size=2.0)
    ctx.anchor(name + "_bolt", bolt, (4.6, 0, -0.95), size=1.8)
    ctx.anchor(name + "_keybow", keyo, (-1.15, 0, -0.08), size=1.8)
    ctx.anchor(name + "_cam", plug, (3.42, 0, -0.6), size=1.2)
    return r


PROPS = {k[5:]: v for k, v in globals().items() if k.startswith("make_")}
