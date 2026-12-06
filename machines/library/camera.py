"""Caméra : presets de cadrage autour d'une ancre, avec léger mouvement continu."""
import math
import bpy
from mathutils import Vector

from core import empty, EASES

# dist = multiple de la taille de l'ancre ; elev/yaw en degrés ; push = rapprochement sur le beat
PRESETS = {
    "closeup": dict(dist=2.0, elev=8, yaw0=-25, yaw1=-15, lens=50, push=0.10),
    "medium":  dict(dist=3.2, elev=12, yaw0=-20, yaw1=-8, lens=40, push=0.08),
    "wide":    dict(dist=6.0, elev=10, yaw0=-15, yaw1=-5, lens=32, push=0.05),
    "low_up":  dict(dist=2.6, elev=-22, yaw0=-15, yaw1=5, lens=28, push=0.05),
    "high":    dict(dist=3.5, elev=40, yaw0=-30, yaw1=-15, lens=40, push=0.08),
    "orbit":   dict(dist=3.2, elev=14, yaw0=-60, yaw1=40, lens=40, push=0.0),
    "front":   dict(dist=3.0, elev=4, yaw0=0, yaw1=0, lens=45, push=0.08),
}


def _pos(target, dist, elev, yaw):
    e, y = math.radians(elev), math.radians(yaw)
    return target + Vector((math.sin(y) * math.cos(e), -math.cos(y) * math.cos(e), math.sin(e))) * dist


def _resolve(ctx, p, target):
    if isinstance(target, str):
        tpos, size = ctx.anchor_world(target)
    elif target is not None:
        tpos, size = Vector(target), p.get("size", 4.0)
    else:
        tpos, size = Vector((0, 0, 1)), 4.0
    return tpos + Vector(p.get("offset", (0, 0, 0))), size


def _word_time(words, key):
    key = key.lower()
    for w in words or []:
        if w["w"].lower().strip(".,!?;:'\"").startswith(key):
            return w["s"]
    return None


def setup_shots(ctx, spec, words, fps):
    """Plusieurs plans dans un même beat : zoom / focus sur une pièce au moment où la voix en parle.
    spec = {"preset": ..., "target": ..., "shots": [{"at": "valve" | 0.4, "target": "engine_intake",
            "zoom": 1.0, "move": 0.7, ...}, ...]}. Le 1er plan = les réglages de base."""
    base = dict(spec)
    shots = base.pop("shots")
    plans = [dict(base, at=0.0)] + [dict(base, **{k: v for k, v in s.items()}) for s in shots]
    keys = []
    for sh in plans:
        p = dict(PRESETS[sh.get("preset", "medium")])
        p.update({k: v for k, v in sh.items() if k not in ("preset", "target", "at", "move", "follow")})
        tpos, size = _resolve(ctx, p, sh.get("target"))
        dist = p["dist"] * size * p.get("zoom", 1.0)
        at = sh.get("at", 0.0)
        if isinstance(at, str):
            t = _word_time(words, at)
            f = round(t * fps) if t is not None else 0
            if t is None:
                print(f"  ! mot '{at}' introuvable pour un plan caméra")
        else:
            f = round(float(at) * (ctx.n - 1))
        keys.append(dict(f=max(0, min(ctx.n - 1, f)), tpos=tpos, dist=dist, elev=p["elev"], yaw0=p["yaw0"],
                         yaw1=p["yaw1"], lens=p["lens"], move=max(1, round(sh.get("move", 0.7) * fps))))
    keys.sort(key=lambda k: k["f"])

    cam_data = bpy.data.cameras.new("cam")
    cam_data.lens = keys[0]["lens"]
    cam_data.clip_start = 0.01
    cam_data.clip_end = 2000
    cam = bpy.data.objects.new("cam", cam_data)
    bpy.context.scene.collection.objects.link(cam)
    bpy.context.scene.camera = cam
    aim = empty("cam_aim", keys[0]["tpos"])
    c = cam.constraints.new("TRACK_TO")
    c.target = aim
    c.track_axis = "TRACK_NEGATIVE_Z"
    c.up_axis = "UP_Y"

    def pose(k, f):
        # léger glissement pendant que le plan est tenu
        nxt = [x["f"] for x in keys if x["f"] > k["f"]]
        end = nxt[0] if nxt else ctx.n - 1
        u = EASES["inout"]((f - k["f"]) / max(1, end - k["f"]))
        yaw = k["yaw0"] + (k["yaw1"] - k["yaw0"]) * u
        return k["tpos"], _pos(k["tpos"], k["dist"], k["elev"], yaw)

    start_aim, start_pos = pose(keys[0], 0)
    cam.location = start_pos
    ctr, atr = ctx.loc_track(cam), ctx.loc_track(aim)
    e = EASES["inout"]
    for f in range(ctx.n):
        cur = max((k for k in keys if k["f"] <= f), key=lambda k: k["f"])
        i = keys.index(cur)
        a_t, a_p = pose(cur, f)
        if i > 0 and f - cur["f"] < cur["move"]:
            prev = keys[i - 1]
            b_t, b_p = pose(prev, f)
            u = e((f - cur["f"]) / cur["move"])
            a_t, a_p = b_t.lerp(a_t, u), b_p.lerp(a_p, u)
        if a_p.z < 0.15:
            a_p = Vector((a_p.x, a_p.y, 0.15))
        ctr[f] += a_p - start_pos
        atr[f] += a_t - start_aim
    return cam


def setup_camera(ctx, spec, words=None, fps=30):
    if spec and spec.get("shots"):
        return setup_shots(ctx, spec, words, fps)
    """spec = {"preset": "medium", "target": "pile_top" | [x,y,z], "follow": false, + surcharges}"""
    spec = dict(spec or {})
    p = dict(PRESETS[spec.pop("preset", "medium")])
    target = spec.pop("target", None)
    follow = spec.pop("follow", False)
    p.update(spec)

    if isinstance(target, str):
        tpos, size = ctx.anchor_world(target)
    elif target is not None:
        tpos, size = Vector(target), p.get("size", 4.0)
    else:
        tpos, size = Vector((0, 0, 1)), 4.0
    tpos = tpos + Vector(p.get("offset", (0, 0, 0)))
    dist = p["dist"] * size * p.get("zoom", 1.0)

    cam_data = bpy.data.cameras.new("cam")
    cam_data.lens = p["lens"]
    cam_data.clip_start = max(0.001, dist * 0.01)
    cam_data.clip_end = 2000
    cam = bpy.data.objects.new("cam", cam_data)
    bpy.context.scene.collection.objects.link(cam)
    bpy.context.scene.camera = cam

    if follow and isinstance(target, str):
        aim = ctx.anchors[target][0]
    else:
        aim = empty("cam_aim", tpos)
    c = cam.constraints.new("TRACK_TO")
    c.target = aim
    c.track_axis = "TRACK_NEGATIVE_Z"
    c.up_axis = "UP_Y"

    start = _pos(tpos, dist, p["elev"], p["yaw0"])
    cam.location = start
    tr = ctx.loc_track(cam)
    e = EASES["inout"]
    for f in range(ctx.n):
        k = e(f / (ctx.n - 1))
        yaw = p["yaw0"] + (p["yaw1"] - p["yaw0"]) * k
        d = dist * (1 - p["push"] * k)
        pos = _pos(tpos, d, p["elev"], yaw)
        if pos.z < 0.05 and size > 1:
            pos.z = 0.3
        tr[f] += pos - start
    return cam
