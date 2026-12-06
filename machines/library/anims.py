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


def anim_crank(ctx, target, turns=2.0, t0=0.0, t1=1.0, **_):
    """Vilebrequin + bielle + piston cohérents (prop piston_cylinder)."""
    m = ctx.meta[target]
    r, l = m["r"], m["l"]
    f0, f1 = ctx.frames(t0, t1)
    crank_tr = ctx.rot_track(m["crank"])
    pis_tr = ctx.loc_track(m["piston"])
    rod_loc = ctx.loc_track(m["rod"])
    rod_rot = ctx.rot_track(m["rod"])
    top = r + l
    for f in range(ctx.n):
        p = 0 if f < f0 else (1 if f > f1 else (f - f0) / max(1, f1 - f0))
        th = turns * 2 * math.pi * p
        px, pz = r * math.sin(th), r * math.cos(th)
        zp = pz + math.sqrt(max(0.0, l * l - px * px))
        crank_tr[f][1] += th
        pis_tr[f] += Vector((0, 0, zp - top))
        mid = Vector((px / 2, 0, (pz + zp) / 2))
        rod_loc[f] += mid - Vector((0, 0, r + l / 2))
        rod_rot[f][1] += math.atan2(-px, zp - pz)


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


ANIMS = {k[5:]: v for k, v in globals().items() if k.startswith("anim_")}
