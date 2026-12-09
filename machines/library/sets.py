"""Décors : monde (ciel/fond), sol, lumière, éléments d'ambiance."""
import math
import random
import bpy

from core import material as M, box, cyl, srgb, PALETTE, brick_material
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
            for x in range(-450, 451, 30):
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


def _world_clouds():
    """Ciel bleu vif + nuages blancs procéduraux (comme une photo de ciel d'été)."""
    w = bpy.data.worlds.get("sky_world") or bpy.data.worlds.new("sky_world")
    bpy.context.scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    grad = nt.nodes.new("ShaderNodeValToRGB")
    grad.color_ramp.elements[0].position = 0.5
    grad.color_ramp.elements[0].color = srgb((0.50, 0.70, 0.95))
    grad.color_ramp.elements[1].position = 0.65
    grad.color_ramp.elements[1].color = srgb((0.10, 0.40, 0.88))
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = -1
    mr.inputs["From Max"].default_value = 1
    # nuages : bruit étiré sur la direction de vue, seuil doux
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.0, 1.0, 3.0)
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 2.2
    noise.inputs["Detail"].default_value = 8.0
    noise.inputs["Roughness"].default_value = 0.6
    cr = nt.nodes.new("ShaderNodeValToRGB")
    cr.color_ramp.elements[0].position = 0.52
    cr.color_ramp.elements[0].color = (0, 0, 0, 1)
    cr.color_ramp.elements[1].position = 0.68
    cr.color_ramp.elements[1].color = (1, 1, 1, 1)
    horizon = nt.nodes.new("ShaderNodeMapRange")       # pas de nuages sous l'horizon
    horizon.inputs["From Min"].default_value = 0.02
    horizon.inputs["From Max"].default_value = 0.15
    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix_a, mix_b = [i for i in mix.inputs if i.type == "RGBA"][:2]
    mix_out = [o for o in mix.outputs if o.type == "RGBA"][0]
    mix_b.default_value = srgb((0.98, 0.98, 1.0))
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 1.0
    out = nt.nodes.new("ShaderNodeOutputWorld")
    L = nt.links.new
    L(tc.outputs["Generated"], sep.inputs[0])
    L(sep.outputs["Z"], mr.inputs["Value"])
    L(mr.outputs["Result"], grad.inputs["Fac"])
    L(tc.outputs["Generated"], mp.inputs["Vector"])
    L(mp.outputs["Vector"], noise.inputs["Vector"])
    L(noise.outputs["Fac"], cr.inputs["Fac"])
    L(sep.outputs["Z"], horizon.inputs["Value"])
    L(cr.outputs["Color"], mul.inputs[0])
    L(horizon.outputs["Result"], mul.inputs[1])
    L(mul.outputs["Value"], mix.inputs["Factor"])
    L(grad.outputs["Color"], mix_a)
    L(mix_out, bg.inputs["Color"])
    L(bg.outputs["Background"], out.inputs["Surface"])


def set_sky(ctx, **_):
    """Ciel d'été + sol de pavés gris clair (style « explainer 3D » lumineux)."""
    _world_clouds()
    _sun(energy=4.0, elev=55, azim=40, angle=2.0)
    box("ground", (400, 400, 1), (0, 0, -0.5), brick_material("paving"))


def set_studio(ctx, floor=False, **_):
    """Studio premium industriel : fond quasi noir dégradé, éclairage studio fort (clé douce + deux
    contre-jours chaud/froid + dessus), et des « softbox » émissives hors champ pour que les métaux
    aient quelque chose à refléter (sinon ils paraissent noirs). Pas de sol visible par défaut."""
    _world_gradient(top=(0.010, 0.011, 0.014), horizon=(0.05, 0.053, 0.06), strength=1.0)
    _area("key", (-6, -12, 10), 16000, 8, (math.radians(55), 0, math.radians(-25)))
    _area("fill", (10, -10, 4), 5000, 8, (math.radians(75), 0, math.radians(45)))
    _area("rim_warm", (-8, 7, 8), 9000, 5, (math.radians(-55), 0, math.radians(-140)))
    _area("rim_cool", (9, 7, 3), 8000, 5, (math.radians(-75), 0, math.radians(135)))
    _area("top", (1.5, 0, 12), 6000, 10, (0, 0, 0))
    for nm, col in (("rim_cool", (0.75, 0.85, 1.0)), ("rim_warm", (1.0, 0.86, 0.68))):
        lt = bpy.data.lights.get(nm)
        if lt:
            lt.color = col
    soft = M("softbox", (1.0, 1.0, 1.0), emit=6.0)
    for i, (loc, rot, size) in enumerate((((1.5, -9, 11), (math.radians(40), 0, 0), (12, 4, 0.05)),
                                          ((-11, -6, 3), (0, math.radians(70), math.radians(-30)), (8, 3, 0.05)),
                                          ((13, -4, 2), (0, math.radians(-70), math.radians(30)), (8, 3, 0.05)))):
        b = box(f"softbox{i}", size, loc, soft, rot=rot)
        b.visible_camera = False
    try:
        bpy.context.scene.view_settings.exposure = 0.4
    except Exception:
        pass
    if floor:
        box("ground", (400, 400, 1), (0, 0, -0.5), M("studio_floor", (0.03, 0.03, 0.035), rough=0.25))


SETS = {k[4:]: v for k, v in globals().items() if k.startswith("set_")}
