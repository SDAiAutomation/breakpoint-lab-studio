"""Probe of Blender Studio's Human Base Meshes bundle (CC0) for a realistic hand to pose holding a pen.
Downloads the bundle, lists every object (type, vertices, modifiers, armature, shape keys) into work/stills/list.txt
and renders each hand-like object from above (work/stills/hand_<name>.jpg).
    blender -b -P tools/blender/hand_probe.py -- --out work/stills --samples 32
"""
import bpy, os, sys, zipfile, urllib.request, math, glob
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
out = argv[argv.index("--out") + 1] if "--out" in argv else "work/stills"
samples = int(argv[argv.index("--samples") + 1]) if "--samples" in argv else 32
os.makedirs(out, exist_ok=True)
URL = "https://www.blender.org/download/demo/asset-bundles/human-base-meshes/human-base-meshes-bundle-v1.2.0.zip"
Z = "/tmp/hbm.zip"
import subprocess
URLS = [URL, "https://download.blender.org/demo/asset-bundles/human-base-meshes/human-base-meshes-bundle-v1.2.0.zip",
        "https://mirrors.ocf.berkeley.edu/blender/demo/asset-bundles/human-base-meshes/human-base-meshes-bundle-v1.2.0.zip",
        "https://ftp.halifax.rwth-aachen.de/blender/demo/asset-bundles/human-base-meshes/human-base-meshes-bundle-v1.2.0.zip"]
for u in URLS:
    if os.path.exists(Z) and os.path.getsize(Z) > 1e6:
        break
    r = subprocess.run(["curl", "-sSfL", "--retry", "3", "-A", "Mozilla/5.0 (X11; Linux x86_64)", "-o", Z, u])
    print("download", u, r.returncode, os.path.getsize(Z) if os.path.exists(Z) else 0)
zipfile.ZipFile(Z).extractall("/tmp/hbm")
blends = glob.glob("/tmp/hbm/**/*.blend", recursive=True)
log = ["files: " + ", ".join(os.path.relpath(b, "/tmp/hbm") for b in blends)]
cands = []
for bf in blends:
    with bpy.data.libraries.load(bf) as (src, dst):
        names = list(src.objects)
    log.append("%s: %d objects: %s" % (os.path.basename(bf), len(names), ", ".join(names)))
    for n in names:
        if "hand" in n.lower():
            cands.append((bf, n))
log.append("hand candidates: %s" % cands)
for i, (bf, n) in enumerate(cands[:8]):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with bpy.data.libraries.load(bf, link=False) as (src, dst):
        dst.objects = [n]
    for o in dst.objects:
        if o is None:
            continue
        bpy.context.scene.collection.objects.link(o)
        info = "%s | type %s" % (o.name, o.type)
        if o.type == "MESH":
            info += " | verts %d | mods %s | shape keys %s | parent %s" % (len(o.data.vertices), [m.type for m in o.modifiers],
                    [k.name for k in o.data.shape_keys.key_blocks] if o.data.shape_keys else None, o.parent.name if o.parent else None)
        log.append(info)
    sc = bpy.context.scene
    objs = [o for o in sc.objects if o.type == "MESH"]
    if not objs:
        continue
    import mathutils
    pts = [o.matrix_world @ mathutils.Vector(c) for o in objs for c in o.bound_box]
    lo = mathutils.Vector([min(p[k] for p in pts) for k in range(3)]); hi = mathutils.Vector([max(p[k] for p in pts) for k in range(3)])
    ctr = (lo + hi) / 2; size = max(hi - lo)
    log.append("  bbox %s .. %s (size %.3f)" % (tuple(round(x, 3) for x in lo), tuple(round(x, 3) for x in hi), size))
    for vi, (nm, dirv) in enumerate([("top", (0, 0, 1)), ("front", (0, -1, 0)), ("side", (1, 0, 0))]):
        cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam)
        cam.data.type = "ORTHO"; cam.data.ortho_scale = size * 1.3
        cam.location = ctr + mathutils.Vector(dirv) * size * 3
        cam.rotation_euler = (mathutils.Vector(ctr) - cam.location).to_track_quat("-Z", "Y").to_euler()
        sc.camera = cam
        if vi == 0:
            l = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN")); l.data.energy = 3; l.rotation_euler = (0.5, 0.3, 0); sc.collection.objects.link(l)
            sc.world = bpy.data.worlds.new("w"); sc.world.color = (0.8, 0.8, 0.8)
        sc.render.engine = "CYCLES"; sc.cycles.samples = samples; sc.cycles.device = "CPU"
        sc.render.resolution_x = sc.render.resolution_y = 600
        sc.render.filepath = os.path.join(out, "hand_%d_%s_%s.jpg" % (i, n.replace(" ", "_").replace(".", "_"), nm)); sc.render.image_settings.file_format = "JPEG"
        bpy.ops.render.render(write_still=True); print("rendered", sc.render.filepath)
open(os.path.join(out, "list.txt"), "w").write("\n".join(log))
print("\n".join(log))
