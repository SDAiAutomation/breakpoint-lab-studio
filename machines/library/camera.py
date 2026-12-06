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


def setup_camera(ctx, spec):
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
