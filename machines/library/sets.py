"""Décors : monde (ciel/fond), sol, lumière, éléments d'ambiance."""
import math
import random
import bpy

from core import material as M, box, cyl, srgb, PALETTE
from props import make_cone


def _world_gradient(top, horizon, strength=1.0):
    w = bpy.data.worlds.get("explainer_world") or bpy.data.worlds.new("explainer_world")
    bpy.context.scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.5
    ramp.color_ramp.elements[0].color = srgb(horizon)
    ramp.color_ramp.elements[1].position = 0.85
    ramp.color_ramp.elements[1].color = srgb(top)
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = -1
    mr.inputs["From Max"].default_value = 1
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = strength
    out = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    nt.links.new(sep.outputs["Z"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def _sun(energy=3.5, elev=50, azim=35, angle=3.0):
    d = bpy.data.lights.new("sun", "SUN")
    d.energy = energy
    d.angle = math.radians(angle)
    o = bpy.data.objects.new("sun", d)
    bpy.context.scene.collection.objects.link(o)
    o.rotation_euler = (math.radians(90 - elev), 0, math.radians(azim))
    return o


def _area(name, loc, energy, size, rot):
    d = bpy.data.lights.new(name, "AREA")
    d.energy = energy
    d.size = size
    o = bpy.data.objects.new(name, d)
    bpy.context.scene.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = rot
    return o


def set_site(ctx, stubs=14, cones=4, fence=True, seed=3, **_):
    """Chantier : sol sable, ciel bleu pâle, barrière/pont à l'horizon, plots et cônes."""
    _world_gradient(top=(0.42, 0.62, 0.86), horizon=(0.86, 0.90, 0.95))
    _sun()
    ground = box("ground", (600, 600, 1), (0, 0, -0.5), M("ground_sand", "sand", rough=0.95))
    ground.name = "ground"
    rnd = random.Random(seed)
    dark = M("stub", "pile", metal=0.4, rough=0.6)
    for i in range(stubs):
        a = rnd.uniform(0, 2 * math.pi)
        d = rnd.uniform(6, 40)
        cyl(f"stub{i}", 0.35, 0.8, (math.cos(a) * d, math.sin(a) * d + 8, 0.4), dark, verts=24)
    for i in range(cones):
        a = rnd.uniform(0, 2 * math.pi)
        d = rnd.uniform(5, 18)
        make_cone(ctx, f"cone{i}", pos=(math.cos(a) * d, math.sin(a) * d + 4, 0))
    if fence:
        rail = M("fence", "white", rough=0.6)
        for y in (140,):
            box("fence_rail", (900, 0.6, 0.6), (0, y, 4.0), rail)
            box("fence_deck", (900, 3.0, 0.8), (0, y + 2, 5.0), rail)
            for x in range(-450, 451, 12):
                box(f"fence_post{x}", (0.4, 0.4, 4.0), (x, y, 2.0), rail)


def set_site_section(ctx, **kw):
    """Chantier + tranche de sol (pour montrer le pieu qui s'enfonce)."""
    set_site(ctx, stubs=0, cones=0, **kw)
    from props import make_soil_section
    make_soil_section(ctx, "soil", pos=(0, 0.2, 0.001))
    # remplace le sol devant la tranche par du vide visuel : la caméra est devant (y<0)
    bpy.data.objects["ground"].location.y = 300 + 0.2 + 0.4


def set_workbench(ctx, **_):
    """Gros plan atelier : fond sombre, lumière chaude latérale."""
    _world_gradient(top=(0.02, 0.02, 0.025), horizon=(0.06, 0.05, 0.045), strength=1.0)
    _area("key", (0.5, -0.4, 0.6), 60, 0.6, (math.radians(55), 0, math.radians(50)))
    _area("rim", (-0.6, 0.5, 0.4), 25, 0.5, (math.radians(-60), 0, math.radians(-130)))
    box("table", (3, 3, 0.05), (0, 0, -0.105), M("table_dark", (0.12, 0.09, 0.07), rough=0.9))


def set_studio_dark(ctx, **_):
    """Fond noir dégradé pour les vues en coupe (moteur, mécanismes)."""
    _world_gradient(top=(0.01, 0.01, 0.012), horizon=(0.05, 0.045, 0.05))
    _area("key", (3, -4, 5), 900, 4, (math.radians(45), 0, math.radians(35)))
    _area("warm", (-4, -1, 1), 300, 3, (math.radians(80), 0, math.radians(-75)))


SETS = {k[4:]: v for k, v in globals().items() if k.startswith("set_")}
