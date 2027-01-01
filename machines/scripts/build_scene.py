"""Rendu 3D de chaque beat dans Blender.

    blender -b -P scripts/build_scene.py -- projets/<slug> [--beats b01,b02] [--draft] [--engine eevee|cycles]

Sorties : build/frames/<beat>/f_####.png et build/anchors/<beat>.json
"""
import argparse
import json
import os
import sys
import time

import bpy
from bpy_extras.object_utils import world_to_camera_view

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "library"))
sys.path.insert(0, HERE)

from core import Ctx  # noqa: E402
from sets import SETS  # noqa: E402
from props import PROPS  # noqa: E402
from props_v2 import PROPS as PROPS_V2  # noqa: E402
from props_lock import PROPS as PROPS_LOCK  # noqa: E402
from anims import ANIMS  # noqa: E402
from camera import setup_camera  # noqa: E402
from common import load_project, beat_durations  # noqa: E402


PROPS.update(PROPS_V2)
PROPS.update(PROPS_LOCK)


def parse():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("project")
    ap.add_argument("--beats", default="")
    ap.add_argument("--draft", action="store_true")
    ap.add_argument("--engine", default="cycles", choices=["eevee", "cycles"])
    ap.add_argument("--samples", type=int, default=0, help="0 = défaut (32, ou 8 en --draft)")
    return ap.parse_args(argv)


def setup_render(scene, res, fps, n, draft, engine, samples=0):
    w, h = res
    if draft:
        w, h = w // 2, h // 2
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.resolution_percentage = 100
    scene.render.fps = fps
    scene.frame_start, scene.frame_end = 1, n
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    if engine == "cycles":
        scene.render.engine = "CYCLES"
        scene.cycles.samples = samples or (8 if draft else 32)
        scene.cycles.use_denoising = True
        scene.cycles.device = "CPU"
        # style simple : peu de rebonds suffisent ; données persistantes = pas de reconstruction BVH à chaque image
        c = scene.cycles
        c.max_bounces, c.diffuse_bounces, c.glossy_bounces = 4, 2, 2
        c.transmission_bounces, c.transparent_max_bounces = 4, 8
        c.caustics_reflective = c.caustics_refractive = False
        scene.render.use_persistent_data = True
        try:
            scene.cycles.denoiser = "OPENIMAGEDENOISE"
        except TypeError:
            pass
    else:
        items = {e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items}
        scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in items else "BLENDER_EEVEE"
        try:
            scene.eevee.taa_render_samples = 8 if draft else 48
        except AttributeError:
            pass
        for attr in ("use_gtao", "use_shadows", "use_raytracing"):
            if hasattr(scene.eevee, attr):
                try:
                    setattr(scene.eevee, attr, True)
                except Exception:
                    pass
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except TypeError:
        pass


def build_beat(beat, proj, n, args, out_dir):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.edit.keyframe_new_interpolation_type = "LINEAR"
    scene = bpy.context.scene
    setup_render(scene, proj["resolution"], proj["fps"], n, args.draft, args.engine, args.samples)

    ctx = Ctx(proj["fps"], n)
    set_name = beat.get("set", "site")
    SETS[set_name](ctx, **beat.get("set_params", {}))

    for spec in beat.get("props", []):
        spec = dict(spec)
        kind = spec.pop("type")
        name = spec.pop("name", kind)
        parent = spec.pop("parent", None)
        if kind not in PROPS:
            raise KeyError(f"[{beat['id']}] prop inconnu '{kind}'. Disponibles : {sorted(PROPS)}")
        root = PROPS[kind](ctx, name, **spec)
        if parent:
            root.parent = ctx.get(parent)

    words = []
    tpath = os.path.join(out_dir, "timings.json")
    if os.path.exists(tpath):
        with open(tpath) as fh:
            words = json.load(fh)["beats"].get(beat["id"], {}).get("words", [])
    setup_camera(ctx, beat.get("camera"), words, proj["fps"])

    for a in beat.get("anim", []):
        a = dict(a)
        kind = a.pop("type")
        if kind not in ANIMS:
            raise KeyError(f"[{beat['id']}] anim inconnue '{kind}'. Disponibles : {sorted(ANIMS)}")
        ANIMS[kind](ctx, **a)
    ctx.bake()

    frames_dir = os.path.join(out_dir, "frames", beat["id"])
    os.makedirs(frames_dir, exist_ok=True)
    for f in os.listdir(frames_dir):
        os.remove(os.path.join(frames_dir, f))
    scene.render.filepath = os.path.join(frames_dir, "f_")
    bpy.ops.render.render(animation=True)

    # position écran des ancres utilisées par les étiquettes (x,y en 0..1, y vers le bas)
    wanted = {lab["anchor"] for lab in beat.get("labels", []) + beat.get("arrows", []) if lab.get("anchor")}
    anchors = {}
    cam = scene.camera
    for name in wanted:
        if name not in ctx.anchors:
            print(f"  ! ancre '{name}' absente du beat {beat['id']} (disponibles : {sorted(ctx.anchors)})")
            continue
        pts = []
        for f in range(1, n + 1):
            scene.frame_set(f)
            co = world_to_camera_view(scene, cam, ctx.anchors[name][0].matrix_world.translation)
            pts.append([round(co.x, 4), round(1 - co.y, 4), 1 if co.z > 0 else 0])
        anchors[name] = pts
    os.makedirs(os.path.join(out_dir, "anchors"), exist_ok=True)
    with open(os.path.join(out_dir, "anchors", beat["id"] + ".json"), "w") as fh:
        json.dump(anchors, fh)


def main():
    args = parse()
    proj = load_project(args.project)
    out_dir = os.path.join(args.project, "build")
    durs = beat_durations(args.project, proj)
    only = set(filter(None, args.beats.split(",")))
    for beat in proj["beats"]:
        if only and beat["id"] not in only:
            continue
        n = max(2, round(durs[beat["id"]] * proj["fps"]))
        t = time.time()
        print(f"== {beat['id']} : {n} images ({beat.get('set', 'site')})")
        build_beat(beat, proj, n, args, out_dir)
        print(f"   ok en {time.time() - t:.0f} s")


if __name__ == "__main__":
    main()
