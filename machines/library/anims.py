"""Animations. Chaque fonction : anim_<type>(ctx, **params).

Le temps est exprimé en fractions du beat : t0=0 début, t1=1 fin.
Les effets s'additionnent (déplacements) ou se multiplient (échelle).
"""
import math
import random
from mathutils import Vector

from core import EASES, clamp01


def _apply_loc(ctx, obj, f0, f1, fn, hold=True):
    """fn(p) -> Vector décalage ; avant f0 : fn(0), après f1 : fn(1) si hold."""
    tr = ctx.loc_track(obj)
    for f in range(ctx.n):
        if f < f0:
            p = 0.0
        elif f > f1:
            if not hold:
                continue
            p = 1.0
        else:
            p = (f - f0) / max(1, f1 - f0)
        tr[f] += fn(p)


def _targets(ctx, target):
    names = target if isinstance(target, list) else [target]
    return [ctx.get(n) for n in names]


def anim_move(ctx, target, dx=0.0, dy=0.0, dz=0.0, t0=0.0, t1=1.0, ease="inout", **_):
    """Translation. target peut être une liste (les objets bougent ensemble)."""
    f0, f1 = ctx.frames(t0, t1)
    e = EASES[ease]
    d = Vector((dx, dy, dz))
    for o in _targets(ctx, target):
        _apply_loc(ctx, o, f0, f1, lambda p: d * e(p))


def anim_push_down(ctx, target, dz=-0.5, t0=0.0, t1=1.0, **_):
    anim_move(ctx, target, dz=-abs(dz), t0=t0, t1=t1, ease="inout")


def anim_rise(ctx, target, dz=2.0, t0=0.0, t1=1.0, **_):
    anim_move(ctx, target, dz=abs(dz), t0=t0, t1=t1, ease="out")


def anim_drop(ctx, target, h=4.0, t0=0.0, t1=0.5, **_):
    """Chute libre depuis +h jusqu'à la position de base."""
    f0, f1 = ctx.frames(t0, t1)
    for o in _targets(ctx, target):
        _apply_loc(ctx, o, f0, f1, lambda p: Vector((0, 0, h * (1 - p * p))))


def anim_appear(ctx, target, t0=0.0, t1=0.15, ease="back", **_):
    f0, f1 = ctx.frames(t0, t1)
    e = EASES[ease]
    for o in _targets(ctx, target):
        tr = ctx.scale_track(o)
        for f in range(ctx.n):
            p = 0 if f < f0 else (1 if f > f1 else (f - f0) / max(1, f1 - f0))
            tr[f] *= max(0.0, e(p))


def anim_vanish(ctx, target, t0=0.85, t1=1.0, **_):
    f0, f1 = ctx.frames(t0, t1)
    for o in _targets(ctx, target):
        tr = ctx.scale_track(o)
        for f in range(ctx.n):
            p = 0 if f < f0 else (1 if f > f1 else (f - f0) / max(1, f1 - f0))
            tr[f] *= 1 - EASES["inout"](p)


def anim_hide(ctx, target, **_):
    """Caché pendant tout le beat."""
    for o in _targets(ctx, target):
        tr = ctx.scale_track(o)
        for f in range(ctx.n):
            tr[f] = 0.0


def anim_spin(ctx, target, turns=0.25, axis="z", t0=0.0, t1=1.0, ease="inout", **_):
    f0, f1 = ctx.frames(t0, t1)
    i = "xyz".index(axis)
    e = EASES[ease]
    for o in _targets(ctx, target):
        tr = ctx.rot_track(o)
        for f in range(ctx.n):
            p = 0 if f < f0 else (1 if f > f1 else (f - f0) / max(1, f1 - f0))
            tr[f][i] += turns * 2 * math.pi * e(p)


def anim_swing(ctx, target, angle=75.0, axis="y", t0=0.0, t1=0.6, rebound=8.0, **_):
    """Coup de marteau : part de -angle, frappe à t1 (accélération), petit rebond."""
    f0, f1 = ctx.frames(t0, t1)
    i = "xyz".index(axis)
    a = math.radians(angle)
    rb = math.radians(rebound)
    for o in _targets(ctx, target):
        tr = ctx.rot_track(o)
        for f in range(ctx.n):
            if f <= f0:
                v = -a
            elif f <= f1:
                v = -a * (1 - EASES["in"]((f - f0) / max(1, f1 - f0)))
            else:
                k = (f - f1) / max(1, ctx.n * 0.15)
                v = -rb * math.sin(min(1, k) * math.pi) if k < 1 else 0
            tr[f][i] += v


def anim_flash(ctx, target, at=(0.5,), dur=0.08, size=1.0, **_):
    """Explosion : la boule apparaît puis s'éteint à chaque instant de `at`."""
    o = ctx.get(target)
    tr = ctx.scale_track(o)
    d = max(2, round(dur * (ctx.n - 1)))
    for t in at:
        fc = round(clamp01(t) * (ctx.n - 1))
        for f in range(fc, min(ctx.n, fc + d)):
            k = (f - fc) / d
            tr[f] = max(tr[f], size * math.sin(math.pi * min(1, k * 1.6 + 0.05)) * (1 - k * 0.3))


def anim_spray(ctx, target, t0=0.3, t1=0.7, **_):
    """Nuage de gouttelettes visible entre t0 et t1."""
    o = ctx.get(target)
    tr = ctx.scale_track(o)
    f0, f1 = ctx.frames(t0, t1)
    ramp = max(1, round((f1 - f0) * 0.2))
    for f in range(ctx.n):
        if f < f0 or f > f1:
            tr[f] = 0.0
        else:
            tr[f] *= min(1.0, (f - f0) / ramp, (f1 - f) / ramp + 0.2)


def anim_strike_cycle(ctx, ram, pile=None, follow=(), n=3, h=2.5, step=0.25, t0=0.0, t1=1.0,
                      flash=None, shake=0.0, **_):
    """Cycle du marteau : le mouton monte, retombe (gravité), le pieu + `follow`
    s'enfoncent de `step` à chaque impact. Optionnel : flash et secousse caméra."""
    f0, f1 = ctx.frames(t0, t1)
    ram_o = ctx.get(ram)
    sinkers = ([ctx.get(pile)] if pile else []) + [ctx.get(x) for x in follow]
    seg = (f1 - f0) / n
    impacts = [round(f0 + seg * (k + 1)) for k in range(n)]
    rtr = ctx.loc_track(ram_o)
    for f in range(ctx.n):
        sunk = step * sum(1 for fi in impacts if f >= fi)
        if f0 <= f < f1:
            local = ((f - f0) % seg) / seg
            if local < 0.5:
                up = h * EASES["out"](local / 0.5)
            else:
                up = h * (1 - ((local - 0.5) / 0.5) ** 2)
        else:
            up = 0.0
        rtr[f] += Vector((0, 0, up - sunk))
        for o in sinkers:
            ctx.loc_track(o)[f] += Vector((0, 0, -sunk))
    if flash:
        anim_flash(ctx, flash, at=[(fi - 0.5) / (ctx.n - 1) for fi in impacts], dur=0.06)
        ftr = ctx.loc_track(ctx.get(flash))
        for f in range(ctx.n):
            ftr[f] += Vector((0, 0, -step * sum(1 for fi in impacts if f >= fi)))
    if shake:
        cam = ctx.get("camera")
        ctr = ctx.loc_track(cam)
        rnd = random.Random(11)
        for fi in impacts:
            for k in range(6):
                if fi + k < ctx.n:
                    amp = shake * (1 - k / 6)
                    ctr[fi + k] += Vector((rnd.uniform(-amp, amp), 0, rnd.uniform(-amp, amp)))


def _crank_pose(ctx, m, f, th):
    """Place vilebrequin, bielle et piston pour l'angle th (rad, 0 = point mort haut)."""
    r, l = m["r"], m["l"]
    px, pz = r * math.sin(th), r * math.cos(th)
    zp = pz + math.sqrt(max(0.0, l * l - px * px))
    ctx.rot_track(m["crank"])[f][1] += th
    ctx.loc_track(m["piston"])[f] += Vector((0, 0, zp - (r + l)))
    mid = Vector((px / 2, 0, (pz + zp) / 2))
    ctx.loc_track(m["rod"])[f] += mid - Vector((0, 0, r + l / 2))
    ctx.rot_track(m["rod"])[f][1] += math.atan2(-px, zp - pz)


def anim_crank(ctx, target, turns=2.0, t0=0.0, t1=1.0, phase=0.0, **_):
    """Vilebrequin + bielle + piston cohérents (prop piston_cylinder / engine_cylinder).
    phase en degrés de vilebrequin."""
    m = ctx.meta[target]
    f0, f1 = ctx.frames(t0, t1)
    for f in range(ctx.n):
        p = 0 if f < f0 else (1 if f > f1 else (f - f0) / max(1, f1 - f0))
        _crank_pose(ctx, m, f, math.radians(phase) + turns * 2 * math.pi * p)


def anim_four_stroke(ctx, target, cycles=1.0, phase=0.0, t0=0.0, t1=1.0, spark=True, show=("fuel", "smoke"),
                     **_):
    """Cycle 4 temps complet sur un engine_cylinder (720° de vilebrequin par cycle) :
    0-180° admission (soupape gauche ouverte, mélange qui entre), 180-360° compression,
    étincelle à 360°, 360-540° combustion-détente, 540-720° échappement (soupape droite, gaz brûlés).
    phase = angle de départ en degrés (ex. 180 pour le 2e cylindre)."""
    m = ctx.meta[target]
    f0, f1 = ctx.frames(t0, t1)
    span = 720.0 * cycles
    fuel_tr = ctx.scale_track(m["fuel"]) if m.get("fuel") is not None else None
    smoke_tr = ctx.scale_track(m["smoke"]) if m.get("smoke") is not None else None
    gas = None
    if m.get("gas_fresh") is not None:
        gas = (ctx.scale_track(m["gas_fresh"]), ctx.scale3_track(m["gas_fresh"]),
               ctx.scale_track(m["gas_burnt"]), ctx.scale3_track(m["gas_burnt"]))
    cams = [(ctx.rot_track(c), th0) for c, th0 in m.get("cams", [])]
    flash_tr = ctx.scale_track(m["flash"])
    in_tr = ctx.loc_track(m["intake"])
    ex_tr = ctx.loc_track(m["exhaust"])
    lift = m["lift"]
    prev = None
    for f in range(ctx.n):
        p = 0 if f < f0 else (1 if f > f1 else (f - f0) / max(1, f1 - f0))
        deg = phase + span * p
        _crank_pose(ctx, m, f, math.radians(deg))
        c = deg % 720.0
        if c < 180:
            in_tr[f] += Vector((0, 0, -lift * math.sin(math.pi * c / 180)))
        if c >= 540:
            ex_tr[f] += Vector((0, 0, -lift * math.sin(math.pi * (c - 540) / 180)))
        if "fuel" in show and fuel_tr is not None:
            fuel_tr[f] = (min(1.0, c / 90) if c < 360 else 0.0)
        if "smoke" in show and smoke_tr is not None:
            smoke_tr[f] = (1.0 if 360 <= c < 540 else (max(0.0, 1 - (c - 540) / 180) if c >= 540 else 0.0))
        for tr, th0 in cams:
            tr[f][1] += math.radians(th0 + deg / 2)
        if gas is not None:
            r_, l_ = m["r"], m["l"]
            th = math.radians(deg)
            px = r_ * math.sin(th)
            zp = r_ * math.cos(th) + math.sqrt(max(0.0, l_ * l_ - px * px))
            hgt = max(0.02, m["zh"] - (zp + m["ptop"]))
            f_s, f_3, b_s, b_3 = gas
            fresh = "fuel" in show and c < 360
            f_s[f] = 1.0 if fresh else 0.0
            b_s[f] = 1.0 if ("smoke" in show and c >= 360) else 0.0
            f_3[f] = Vector((1, 1, hgt))
            b_3[f] = Vector((1, 1, hgt))
        # étincelle : quand on franchit 360° (mod 720)
        if spark and prev is not None:
            a, b = (prev - 360) % 720, (deg - 360) % 720
            if deg > prev and (b < a or deg - prev >= 720):
                for k in range(4):
                    if f + k < ctx.n:
                        flash_tr[f + k] = max(flash_tr[f + k], math.sin(math.pi * (k + 1) / 5))
        prev = deg


def anim_shake(ctx, at=(0.5,), amp=0.05, **_):
    cam = ctx.get("camera")
    ctr = ctx.loc_track(cam)
    rnd = random.Random(5)
    for t in at:
        fc = round(clamp01(t) * (ctx.n - 1))
        for k in range(8):
            if fc + k < ctx.n:
                a = amp * (1 - k / 8)
                ctr[fc + k] += Vector((rnd.uniform(-a, a), 0, rnd.uniform(-a, a)))


def anim_fly_in(ctx, target, dx=0.0, dy=0.0, dz=3.0, rx=0.0, ry=0.0, rz=0.0, t0=0.0, t1=0.4, hide_before=True,
                ease="out", **_):
    """La pièce arrive en volant depuis un décalage (dx,dy,dz) en tournant (rx,ry,rz en degrés)
    et se pose à sa place à t1. Cachée avant t0 si hide_before."""
    f0, f1 = ctx.frames(t0, t1)
    e = EASES[ease]
    d = Vector((dx, dy, dz))
    rot = Vector((math.radians(rx), math.radians(ry), math.radians(rz)))
    for o in _targets(ctx, target):
        lt, rt = ctx.loc_track(o), ctx.rot_track(o)
        st = ctx.scale_track(o) if hide_before else None
        for f in range(ctx.n):
            p = 0 if f < f0 else (1 if f > f1 else (f - f0) / max(1, f1 - f0))
            k = 1 - e(p)
            lt[f] += d * k
            rt[f] += rot * k
            if st is not None and f < f0:
                st[f] = 0.0


def anim_fly_out(ctx, target, dx=0.0, dy=0.0, dz=12.0, rx=0.0, ry=0.0, rz=0.0, t0=0.0, t1=0.6, ease="in", **_):
    """La pièce s'envole (ex. couvercle projeté dans le ciel) : départ lent puis accélération."""
    f0, f1 = ctx.frames(t0, t1)
    e = EASES[ease] if ease != "blast" else EASES["out"]
    d = Vector((dx, dy, dz))
    rot = Vector((math.radians(rx), math.radians(ry), math.radians(rz)))
    for o in _targets(ctx, target):
        lt, rt = ctx.loc_track(o), ctx.rot_track(o)
        for f in range(ctx.n):
            p = 0 if f < f0 else (f - f0) / max(1, f1 - f0)
            k = e(min(p, 1.0)) + max(0.0, p - 1.0)       # continue au-delà de t1
            lt[f] += d * k
            rt[f] += rot * k


def anim_lock_play(ctx, target, start="out", insert=None, withdraw=None, turn=None, turn_deg=90.0, free=False, **_):
    """Serrure à goupilles (prop pin_lock).
    start : "out" (clé dehors) ou "in" (clé déjà entrée) ; insert / withdraw : [t0, t1] ;
    turn : [t0, t1] — le rotor tourne de turn_deg si toutes les coupures sont sur la ligne,
    sinon il bute (petit jeu) : c'est la mauvaise clé."""
    import props_lock as PL
    m = ctx.meta[target]
    S = 4.8
    kps, dps, sps, pins = m["kps"], m["dps"], m["sps"], m["pins"]
    key_tr = ctx.loc_track(m["key"])
    plug_tr = ctx.rot_track(m["plug"])
    bolt_tr = ctx.loc_track(m["bolt"])

    def prog(span, f):
        if not span:
            return None
        f0, f1 = ctx.frames(span[0], span[1])
        return 0.0 if f < f0 else (1.0 if f > f1 else (f - f0) / max(1, f1 - f0))

    def s_at(f):
        s = S if start == "out" else 0.0
        p = prog(insert, f)
        if p is not None and p > 0:
            s = S * (1 - EASES["inout"](p))
        p = prog(withdraw, f)
        if p is not None and p > 0:
            s = S * EASES["inout"](p)
        return s

    def bottoms(s):
        out = []
        for x in PL.PIN_X:
            h = PL.profile_height(m["profile"], x + s) if m["has_key"] and m["profile"] else None
            out.append(max(PL.Z_REST, h) if h is not None else PL.Z_REST)
        return out

    for f in range(ctx.n):
        s = s_at(f)
        key_tr[f] += Vector((-s, 0, 0))
        bot = bottoms(s)
        aligned = free or all(abs(b + L - PL.R) < 0.012 for b, L in zip(bot, pins))
        a = 0.0
        p = prog(turn, f)
        if p is not None and p > 0:
            a = turn_deg * EASES["inout"](p) if aligned else 5.0 * math.sin(p * math.pi * 5) * (1 - p)
        plug_tr[f][0] += math.radians(a)
        if aligned and a > 0:
            bolt_tr[f] += Vector((-0.9 * min(1.0, a / turn_deg), 0, 0))
        for i, (b, L) in enumerate(zip(bot, pins)):
            ctx.loc_track(kps[i])[f] += Vector((0, 0, b - PL.Z_REST))
            dbot = PL.R if (aligned and a > 0.5) else b + L
            ctx.loc_track(dps[i])[f] += Vector((0, 0, dbot - (PL.Z_REST + L)))
            rest = PL.TOWER_TOP - (PL.Z_REST + L + PL.DRIVER_L)
            ctx.scale3_track(sps[i])[f] = Vector((1, 1, max(0.05, PL.TOWER_TOP - (dbot + PL.DRIVER_L)) / rest))


ANIMS = {k[5:]: v for k, v in globals().items() if k.startswith("anim_")}
