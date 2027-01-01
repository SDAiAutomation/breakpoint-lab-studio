"""Noyau commun : contexte de beat, primitives, matériaux, pistes d'animation.

Toutes les animations sont "cuites" image par image (interpolation LINEAR),
ce qui évite de manipuler les F-curves (API qui change entre Blender 4.x et 5.x)
et permet d'additionner plusieurs animations sur un même objet.
"""
import math
import bpy
from mathutils import Vector, Euler


# ---------------------------------------------------------------- easing
def clamp01(p):
    return max(0.0, min(1.0, p))


def ease_inout(p):
    p = clamp01(p)
    return p * p * (3 - 2 * p)


def ease_out(p):
    p = clamp01(p)
    return 1 - (1 - p) ** 3


def ease_in(p):
    p = clamp01(p)
    return p ** 3


def ease_back(p):
    p = clamp01(p)
    c1, c3 = 1.70158, 2.70158
    return 1 + c3 * (p - 1) ** 3 + c1 * (p - 1) ** 2


def gravity(p):
    """Chute libre : position parcourue ∝ t²."""
    p = clamp01(p)
    return p * p


EASES = {"linear": clamp01, "inout": ease_inout, "out": ease_out, "in": ease_in,
         "back": ease_back, "gravity": gravity}


# ---------------------------------------------------------------- couleurs
def srgb(c):
    """Couleur sRGB (0-1) -> linéaire, alpha 1."""
    lin = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c[:3]]
    return (*lin, 1.0)


PALETTE = {
    "sand": (0.80, 0.47, 0.28),
    "sand_dark": (0.62, 0.33, 0.18),
    "soil": (0.45, 0.26, 0.14),
    "soil_light": (0.78, 0.66, 0.48),
    "pile": (0.20, 0.27, 0.36),
    "steel": (0.58, 0.61, 0.66),
    "steel_dark": (0.32, 0.35, 0.40),
    "yellow": (0.96, 0.74, 0.10),
    "black": (0.03, 0.03, 0.03),
    "white": (0.92, 0.93, 0.95),
    "red": (0.82, 0.10, 0.06),
    "orange": (0.97, 0.45, 0.24),
    "orange_line": (0.62, 0.20, 0.08),
    "wood": (0.80, 0.62, 0.42),
    "bench": (0.50, 0.33, 0.20),
    "cone": (0.98, 0.42, 0.05),
    "fuel": (1.00, 0.92, 0.65),
    "fire": (1.00, 0.50, 0.12),
    "barrel": (0.16, 0.16, 0.17),
    "valve_red": (0.86, 0.10, 0.12),
    "spring": (0.92, 0.66, 0.18),
    "gas_fresh": (0.25, 0.85, 0.65),
    "gas_fresh2": (0.10, 0.55, 0.45),
    "gas_burnt": (0.55, 0.30, 0.12),
    "gas_burnt2": (0.30, 0.15, 0.06),
    "paving": (0.74, 0.74, 0.73),
    "mortar": (0.58, 0.58, 0.58),
    "cracker": (0.88, 0.08, 0.10),
}


def noise_material(name, c1, c2, scale=3.0, emit=0.0, alpha=1.0, rough=0.6):
    """Couleur marbrée (nuage de gaz, fumée) : bruit procédural entre deux teintes."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = material(name, c1, 0.0, rough, alpha=alpha)
    nt = m.node_tree
    b = _bsdf(m)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = scale
    noise.inputs["Detail"].default_value = 6.0
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = srgb(PALETTE.get(c1, c1) if isinstance(c1, str) else c1)
    ramp.color_ramp.elements[1].color = srgb(PALETTE.get(c2, c2) if isinstance(c2, str) else c2)
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    if emit:
        for n in ("Emission Color", "Emission"):
            if n in b.inputs:
                nt.links.new(ramp.outputs["Color"], b.inputs[n])
                break
        _set_input(b, ["Emission Strength"], emit)
    return m


def brick_material(name, c1="paving", c2="mortar", scale=0.6):
    """Pavés gris (sol du décor « sky »)."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = material(name, c1, 0.0, 0.8)
    nt = m.node_tree
    b = _bsdf(m)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (scale, scale * 2.0, scale)
    br = nt.nodes.new("ShaderNodeTexBrick")
    br.inputs["Color1"].default_value = srgb(PALETTE[c1])
    br.inputs["Color2"].default_value = srgb((0.70, 0.70, 0.69))
    br.inputs["Mortar"].default_value = srgb(PALETTE[c2])
    br.inputs["Mortar Size"].default_value = 0.015
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], br.inputs["Vector"])
    nt.links.new(br.outputs["Color"], b.inputs["Base Color"])
    return m


# ---------------------------------------------------------------- matériaux
def _bsdf(mat):
    return next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")


def _set_input(node, names, value):
    for n in names:
        if n in node.inputs:
            node.inputs[n].default_value = value
            return


def material(name, color, metal=0.0, rough=0.55, emit=0.0, alpha=1.0):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = _bsdf(m)
    col = srgb(PALETTE.get(color, color) if isinstance(color, str) else color)
    b.inputs["Base Color"].default_value = col
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    if emit:
        _set_input(b, ["Emission Color", "Emission"], col)
        _set_input(b, ["Emission Strength"], emit)
    if alpha < 1:
        b.inputs["Alpha"].default_value = alpha
        for attr, val in (("surface_render_method", "BLENDED"), ("blend_method", "BLEND")):
            try:
                setattr(m, attr, val)
            except (AttributeError, TypeError):
                pass
    return m


def band_material(name, c1, c2, scale=4.0, metal=0.0, rough=0.6, direction="DIAGONAL"):
    """Rayures (danger jaune/noir) ou hachures de vue en coupe."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = material(name, c1, metal, rough)
    nt = m.node_tree
    b = _bsdf(m)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"
    wave.bands_direction = direction
    wave.inputs["Scale"].default_value = scale
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "CONSTANT"
    ramp.color_ramp.elements[0].color = srgb(PALETTE.get(c1, c1) if isinstance(c1, str) else c1)
    ramp.color_ramp.elements[1].position = 0.55
    ramp.color_ramp.elements[1].color = srgb(PALETTE.get(c2, c2) if isinstance(c2, str) else c2)
    nt.links.new(tc.outputs["Object"], wave.inputs["Vector"])
    nt.links.new(wave.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    return m


# ---------------------------------------------------------------- primitives
def _finish(o, name, mat, parent, smooth, bevel):
    o.name = name
    if mat is not None:
        o.data.materials.append(mat)
    if parent is not None:
        o.parent = parent
    if smooth:
        try:
            bpy.ops.object.shade_smooth_by_angle(angle=math.radians(40))
        except Exception:
            try:
                bpy.ops.object.shade_smooth()
                o.data.use_auto_smooth = True
            except Exception:
                pass
    if bevel:
        mod = o.modifiers.new("bevel", "BEVEL")
        mod.width = bevel
        mod.segments = 2
        mod.limit_method = "ANGLE"
    return o


def cyl(name, r, h, loc=(0, 0, 0), mat=None, parent=None, verts=48, bevel=0.0, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=h, location=loc, rotation=rot)
    return _finish(bpy.context.active_object, name, mat, parent, True, bevel)


def box(name, size, loc=(0, 0, 0), mat=None, parent=None, bevel=0.0, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return _finish(o, name, mat, parent, False, bevel)


def sphere(name, r, loc=(0, 0, 0), mat=None, parent=None, sub=3):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, radius=r, location=loc)
    return _finish(bpy.context.active_object, name, mat, parent, True, 0)


def cone(name, r1, r2, h, loc=(0, 0, 0), mat=None, parent=None, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=r1, radius2=r2, depth=h, location=loc, rotation=rot)
    return _finish(bpy.context.active_object, name, mat, parent, True, 0)


def torus(name, R, r, loc=(0, 0, 0), mat=None, parent=None, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, location=loc, rotation=rot,
                                     major_segments=32, minor_segments=12)
    return _finish(bpy.context.active_object, name, mat, parent, True, 0)


def rod(name, p1, p2, r, mat=None, parent=None, verts=12):
    """Cylindre entre deux points (coordonnées locales au parent)."""
    p1, p2 = Vector(p1), Vector(p2)
    d = p2 - p1
    o = cyl(name, r, d.length, loc=(p1 + p2) / 2, mat=mat, parent=parent, verts=verts)
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = d.to_track_quat("Z", "Y")
    return o


def empty(name, loc=(0, 0, 0), parent=None):
    e = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(e)
    e.location = loc
    if parent is not None:
        e.parent = parent
    return e


# ---------------------------------------------------------------- contexte
class Ctx:
    """État d'un beat : objets nommés, ancres, pistes d'animation."""

    def __init__(self, fps, nframes):
        self.fps = fps
        self.n = max(2, nframes)
        self.objs = {}
        self.anchors = {}      # nom -> (empty, taille caractéristique)
        self.meta = {}         # infos propres à un prop (pièces, dimensions)
        self._loc, self._rot, self._scl, self._scl3 = {}, {}, {}, {}

    # --- registre
    def reg(self, name, obj):
        self.objs[name] = obj
        return obj

    def get(self, name):
        if name == "camera":
            return bpy.context.scene.camera
        if name not in self.objs:
            raise KeyError(f"objet '{name}' inconnu dans ce beat (props: {list(self.objs)})")
        return self.objs[name]

    def anchor(self, name, parent, offset=(0, 0, 0), size=1.0):
        e = empty("anchor_" + name, offset, parent)
        self.anchors[name] = (e, size)
        return e

    def anchor_world(self, name):
        bpy.context.view_layer.update()
        e, size = self.anchors[name]
        return e.matrix_world.translation.copy(), size

    # --- temps
    def frames(self, t0, t1):
        """Fractions du beat (0..1) -> indices d'image (0-based)."""
        f0 = round(clamp01(t0) * (self.n - 1))
        f1 = max(f0 + 1, round(clamp01(t1) * (self.n - 1)))
        return f0, f1

    # --- pistes (additives)
    def loc_track(self, obj):
        return self._loc.setdefault(obj.name, (obj, [Vector() for _ in range(self.n)]))[1]

    def rot_track(self, obj):
        return self._rot.setdefault(obj.name, (obj, [Vector() for _ in range(self.n)]))[1]

    def scale_track(self, obj):
        return self._scl.setdefault(obj.name, (obj, [1.0] * self.n))[1]

    def scale3_track(self, obj):
        """Multiplicateur d'échelle par axe (ex. gaz qui suit le piston)."""
        return self._scl3.setdefault(obj.name, (obj, [Vector((1, 1, 1)) for _ in range(self.n)]))[1]

    def bake(self):
        objs = {}
        for name, (o, _) in (list(self._loc.items()) + list(self._rot.items()) + list(self._scl.items())
                             + list(self._scl3.items())):
            objs[name] = o
        for name, o in objs.items():
            base_loc = o.location.copy()
            base_rot = Vector(o.rotation_euler) if o.rotation_mode != "QUATERNION" else None
            base_scl = o.scale.copy()
            loc = self._loc.get(name, (None, None))[1]
            rot = self._rot.get(name, (None, None))[1]
            scl = self._scl.get(name, (None, None))[1]
            scl3 = self._scl3.get(name, (None, None))[1]
            for f in range(self.n):
                frame = f + 1
                if loc:
                    o.location = base_loc + loc[f]
                    o.keyframe_insert("location", frame=frame)
                if rot and base_rot is not None:
                    o.rotation_euler = Euler(base_rot + rot[f])
                    o.keyframe_insert("rotation_euler", frame=frame)
                if scl or scl3:
                    s = max(1e-4, scl[f]) if scl else 1.0
                    v = scl3[f] if scl3 else Vector((1, 1, 1))
                    o.scale = Vector((max(1e-4, base_scl.x * s * v.x), max(1e-4, base_scl.y * s * v.y),
                                      max(1e-4, base_scl.z * s * v.z)))
                    o.keyframe_insert("scale", frame=frame)
