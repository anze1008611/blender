"""Clay toolkit: claymation-style materials, figures, buildings and props for Blender (bpy).

Everything is built from primitives with subdivision + a thumb-pressed clay surface (noise bump,
slight colour mottling, subsurface). Units: a standing figure is about 1.0 tall. Front = -Y.
"""
import bpy
import bmesh
import math
import random
from mathutils import Vector, Matrix

R = random.Random(7)


def hex2lin(h):
    h = h.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


# ---------------------------------------------------------------- scene
def reset():
    bpy.ops.wm.read_homefile(use_empty=True)
    MATS.clear()


def render_setup(w=1080, h=1920, samples=48):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 6
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.resolution_percentage = 100
    sc.view_settings.view_transform = 'AgX'
    for look in ('AgX - Base Contrast', 'Base Contrast'):
        try:
            sc.view_settings.look = look
            break
        except TypeError:
            pass
    sc.render.film_transparent = False


def world(top='#E9D2A8', strength=0.9):
    w = bpy.data.worlds.new('World')
    bpy.context.scene.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes['Background']
    bg.inputs['Color'].default_value = (*hex2lin(top), 1)
    bg.inputs['Strength'].default_value = strength


def sun(rot=(50, 0, 35), energy=3.2, color='#FFE2B8', angle=12):
    bpy.ops.object.light_add(type='SUN', rotation=[math.radians(a) for a in rot])
    s = bpy.context.object
    s.data.energy = energy
    s.data.angle = math.radians(angle)
    s.data.color = hex2lin(color)
    return s


def area(loc, target, energy=200, size=4, color='#FFF1DD'):
    bpy.ops.object.light_add(type='AREA', location=loc)
    a = bpy.context.object
    a.data.energy = energy
    a.data.size = size
    a.data.color = hex2lin(color)
    look_at(a, target)
    return a


def look_at(obj, target):
    d = Vector(target) - obj.location
    obj.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()


def camera(loc, target, lens=40, fstop=2.0, focus=None):
    bpy.ops.object.camera_add(location=loc)
    c = bpy.context.object
    look_at(c, target)
    c.data.lens = lens
    c.data.sensor_fit = 'VERTICAL'
    c.data.sensor_height = 36
    c.data.dof.use_dof = True
    c.data.dof.aperture_fstop = fstop
    c.data.dof.focus_distance = focus if focus else (Vector(target) - Vector(loc)).length
    bpy.context.scene.camera = c
    return c


# ---------------------------------------------------------------- materials
MATS = {}


def clay(color, rough=0.62, sss=0.06, bump=0.35, mottle=0.12, gloss=False):
    key = (color, rough, gloss)
    if key in MATS:
        return MATS[key]
    m = bpy.data.materials.new('clay_' + color)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    base = hex2lin(color)
    b.inputs['Roughness'].default_value = rough
    try:
        b.inputs['Subsurface Weight'].default_value = sss
        b.inputs['Subsurface Radius'].default_value = (0.08, 0.04, 0.025)
        b.inputs['Subsurface Scale'].default_value = 0.05
    except KeyError:
        pass
    if gloss:
        b.inputs['Coat Weight'].default_value = 0.5
    tc = nt.nodes.new('ShaderNodeTexCoord')
    # colour mottling
    n1 = nt.nodes.new('ShaderNodeTexNoise')
    n1.inputs['Scale'].default_value = 6
    n1.inputs['Detail'].default_value = 3
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color = (*[c * (1 - mottle) for c in base], 1)
    ramp.color_ramp.elements[1].color = (*[min(1, c * (1 + mottle)) for c in base], 1)
    nt.links.new(tc.outputs['Object'], n1.inputs['Vector'])
    nt.links.new(n1.outputs['Fac'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], b.inputs['Base Color'])
    # thumb-pressed surface: fine noise + soft voronoi dents
    n2 = nt.nodes.new('ShaderNodeTexNoise')
    n2.inputs['Scale'].default_value = 55
    n2.inputs['Detail'].default_value = 8
    vo = nt.nodes.new('ShaderNodeTexVoronoi')
    vo.feature = 'SMOOTH_F1'
    vo.inputs['Scale'].default_value = 9
    wv = nt.nodes.new('ShaderNodeTexWave')
    wv.inputs['Scale'].default_value = 40
    wv.inputs['Distortion'].default_value = 12
    mix = nt.nodes.new('ShaderNodeMath')
    mix.operation = 'MULTIPLY_ADD'
    mix.inputs[1].default_value = 0.5
    mix2 = nt.nodes.new('ShaderNodeMath')
    mix2.operation = 'MULTIPLY_ADD'
    mix2.inputs[1].default_value = 0.06
    nt.links.new(tc.outputs['Object'], n2.inputs['Vector'])
    nt.links.new(tc.outputs['Object'], vo.inputs['Vector'])
    nt.links.new(tc.outputs['Object'], wv.inputs['Vector'])
    nt.links.new(vo.outputs['Distance'], mix.inputs[0])
    nt.links.new(n2.outputs['Fac'], mix.inputs[2])
    nt.links.new(wv.outputs['Fac'], mix2.inputs[0])
    nt.links.new(mix.outputs['Value'], mix2.inputs[2])
    bp = nt.nodes.new('ShaderNodeBump')
    bp.inputs['Strength'].default_value = bump
    bp.inputs['Distance'].default_value = 0.006
    nt.links.new(mix2.outputs['Value'], bp.inputs['Height'])
    nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    m.diffuse_color = (*base, 1)
    MATS[key] = m
    return m


def _bumpmat(name, lin, rough, height_fn):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = rough
    tc = nt.nodes.new('ShaderNodeTexCoord')
    n1 = nt.nodes.new('ShaderNodeTexNoise')
    n1.inputs['Scale'].default_value = 5
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color = (*[c * 0.82 for c in lin], 1)
    ramp.color_ramp.elements[1].color = (*[min(1, c * 1.15) for c in lin], 1)
    nt.links.new(tc.outputs['Object'], n1.inputs['Vector'])
    nt.links.new(n1.outputs['Fac'], ramp.inputs['Fac'])
    h, col = height_fn(nt, tc)
    if col is not None:
        mul = nt.nodes.new('ShaderNodeMix')
        mul.data_type = 'RGBA'
        mul.blend_type = 'MULTIPLY'
        mul.inputs['Factor'].default_value = 0.6
        nt.links.new(ramp.outputs['Color'], mul.inputs[6])
        nt.links.new(col, mul.inputs[7])
        nt.links.new(mul.outputs[2], b.inputs['Base Color'])
    else:
        nt.links.new(ramp.outputs['Color'], b.inputs['Base Color'])
    bp = nt.nodes.new('ShaderNodeBump')
    bp.inputs['Strength'].default_value = 1.0
    bp.inputs['Distance'].default_value = 0.02
    nt.links.new(h, bp.inputs['Height'])
    nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    m.diffuse_color = (*lin, 1)
    return m


def roofmat(lin):
    """rows of half-round clay tiles"""
    key = ('roof', tuple(round(c, 3) for c in lin))
    if key in MATS:
        return MATS[key]

    def h(nt, tc):
        w = nt.nodes.new('ShaderNodeTexWave')
        w.wave_type = 'BANDS'
        w.bands_direction = 'X'
        w.wave_profile = 'SIN'
        w.inputs['Scale'].default_value = 9
        w2 = nt.nodes.new('ShaderNodeTexWave')
        w2.wave_type = 'BANDS'
        w2.bands_direction = 'Z'
        w2.wave_profile = 'SAW'
        w2.inputs['Scale'].default_value = 5
        n = nt.nodes.new('ShaderNodeTexNoise')
        n.inputs['Scale'].default_value = 40
        for t in (w, w2, n):
            nt.links.new(tc.outputs['Object'], t.inputs['Vector'])
        a = nt.nodes.new('ShaderNodeMath'); a.operation = 'MULTIPLY_ADD'; a.inputs[1].default_value = 0.35
        nt.links.new(w2.outputs['Fac'], a.inputs[0]); nt.links.new(w.outputs['Fac'], a.inputs[2])
        b = nt.nodes.new('ShaderNodeMath'); b.operation = 'MULTIPLY_ADD'; b.inputs[1].default_value = 0.2
        nt.links.new(n.outputs['Fac'], b.inputs[0]); nt.links.new(a.outputs['Value'], b.inputs[2])
        return b.outputs['Value'], None
    MATS[key] = _bumpmat('roof', lin, 0.55, h)
    return MATS[key]


def brickmat(color, scale=6.0):
    key = ('brick', color, scale)
    if key in MATS:
        return MATS[key]

    def h(nt, tc):
        br = nt.nodes.new('ShaderNodeTexBrick')
        br.inputs['Scale'].default_value = scale
        br.inputs['Mortar Size'].default_value = 0.03
        br.inputs['Mortar Smooth'].default_value = 0.6
        br.inputs['Color1'].default_value = (1, 1, 1, 1)
        br.inputs['Color2'].default_value = (0.8, 0.8, 0.8, 1)
        br.inputs['Mortar'].default_value = (0.45, 0.45, 0.45, 1)
        mp = nt.nodes.new('ShaderNodeMapping')
        mp.inputs['Rotation'].default_value = (1.5708, 0, 0)
        nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
        nt.links.new(mp.outputs['Vector'], br.inputs['Vector'])
        return br.outputs['Fac'], br.outputs['Color']
    MATS[key] = _bumpmat('brick', hex2lin(color), 0.9, h)
    return MATS[key]


def water_mat(color='#6F9A93'):
    key = ('water', color)
    if key in MATS:
        return MATS[key]
    m = bpy.data.materials.new('water')
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*hex2lin(color), 1)
    b.inputs['Roughness'].default_value = 0.12
    b.inputs['Coat Weight'].default_value = 0.6
    tc = nt.nodes.new('ShaderNodeTexCoord')
    n = nt.nodes.new('ShaderNodeTexNoise')
    n.inputs['Scale'].default_value = 3
    n.inputs['Detail'].default_value = 4
    bp = nt.nodes.new('ShaderNodeBump')
    bp.inputs['Strength'].default_value = 0.25
    nt.links.new(tc.outputs['Object'], n.inputs['Vector'])
    nt.links.new(n.outputs['Fac'], bp.inputs['Height'])
    nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    MATS[key] = m
    return m


# ---------------------------------------------------------------- object helpers
def _finish(o, mat, sub=2, smooth=True, parent=None, lump=0.0, lump_scale=0.25):
    if mat:
        o.data.materials.append(mat)
    if sub:
        m = o.modifiers.new('sub', 'SUBSURF')
        m.levels = sub
        m.render_levels = sub
    if lump:
        tex = bpy.data.textures.new('lump', 'CLOUDS')
        tex.noise_scale = lump_scale
        d = o.modifiers.new('lump', 'DISPLACE')
        d.texture = tex
        d.strength = lump
        d.mid_level = 0.5
        d.texture_coords = 'GLOBAL'
    if smooth:
        for p in o.data.polygons:
            p.use_smooth = True
    if parent:
        o.parent = parent
    return o


def sphere(loc, r, mat, scale=(1, 1, 1), parent=None, sub=1, lump=0.0, rot=(0, 0, 0), seg=24, lump_scale=0.25):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=seg // 2, radius=r, location=loc, rotation=rot)
    o = bpy.context.object
    o.scale = scale
    return _finish(o, mat, sub, parent=parent, lump=lump, lump_scale=lump_scale)


def box(loc, size, mat, parent=None, sub=0, bevel=0.02, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = bpy.context.object
    o.scale = size
    if bevel:
        bm = o.modifiers.new('bev', 'BEVEL')
        bm.width = bevel
        bm.segments = 3
        bm.affect = 'EDGES'
    o = _finish(o, mat, sub, smooth=bool(bevel), parent=parent)
    return o


def cyl(loc, r, depth, mat, parent=None, rot=(0, 0, 0), verts=20, sub=0, bevel=0.0, scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=depth, location=loc, rotation=rot)
    o = bpy.context.object
    o.scale = scale
    if bevel:
        bm = o.modifiers.new('bev', 'BEVEL')
        bm.width = bevel
        bm.segments = 3
    return _finish(o, mat, sub, parent=parent)


def cone(loc, r1, r2, depth, mat, parent=None, rot=(0, 0, 0), verts=24, sub=1, scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r1, radius2=r2, depth=depth, location=loc, rotation=rot)
    o = bpy.context.object
    o.scale = scale
    return _finish(o, mat, sub, parent=parent)


def torus(loc, R_, r, mat, parent=None, rot=(0, 0, 0), scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_torus_add(major_radius=R_, minor_radius=r, location=loc, rotation=rot, major_segments=32, minor_segments=10)
    o = bpy.context.object
    o.scale = scale
    return _finish(o, mat, 1, parent=parent)


def tube(points, r, mat, parent=None, taper_end=1.0):
    cu = bpy.data.curves.new('tube', 'CURVE')
    cu.dimensions = '3D'
    cu.bevel_depth = r
    cu.bevel_resolution = 5
    cu.use_fill_caps = True
    sp = cu.splines.new('NURBS')
    sp.points.add(len(points) - 1)
    for p, q in zip(sp.points, points):
        p.co = (*q, 1)
    sp.order_u = min(3, len(points))
    sp.use_endpoint_u = True
    sp.resolution_u = 10
    o = bpy.data.objects.new('tube', cu)
    bpy.context.collection.objects.link(o)
    o.data.materials.append(mat)
    if parent:
        o.parent = parent
    return o


def empty(loc=(0, 0, 0), rot=(0, 0, 0), parent=None):
    e = bpy.data.objects.new('e', None)
    bpy.context.collection.objects.link(e)
    e.location = loc
    e.rotation_euler = rot
    if parent:
        e.parent = parent
    return e


def hemisphere(loc, r, mat, scale=(1, 1, 1), parent=None, zcut=0.0, rot=(0, 0, 0)):
    """the part of a sphere above z = zcut*r (hair caps, domes, boat hulls when flipped)"""
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=16, radius=r)
    kill = [v for v in bm.verts if v.co.z < zcut * r - 1e-6]
    bmesh.ops.delete(bm, geom=kill, context='VERTS')
    me = bpy.data.meshes.new('hemi')
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new('hemi', me)
    bpy.context.collection.objects.link(o)
    o.location = loc
    o.scale = scale
    o.rotation_euler = rot
    sol = o.modifiers.new('sol', 'SOLIDIFY')
    sol.thickness = 0.01
    return _finish(o, mat, 1, parent=parent)


def text3d(body, loc, size, mat, font_path, parent=None, rot=(math.radians(90), 0, 0), extrude=0.01):
    cu = bpy.data.curves.new('txt', 'FONT')
    cu.body = body
    cu.font = bpy.data.fonts.load(font_path, check_existing=True)
    cu.size = size
    cu.extrude = extrude
    cu.align_x = 'CENTER'
    cu.align_y = 'CENTER'
    o = bpy.data.objects.new('txt', cu)
    bpy.context.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = rot
    o.data.materials.append(mat)
    if parent:
        o.parent = parent
    return o


# ---------------------------------------------------------------- palette
C = dict(
    skin='#C98F62', skin2='#B97F55', hair='#2B2420', white='#F1ECE2', black='#1C1816',
    burlap='#B49870', burlap2='#9E8562', grey='#8C8478', pants='#5E5850', sandal='#7A5634',
    straw='#C8A35E', band='#CDBB98', blue='#3F5A7A', navy='#2E3A52', red='#A8382C', gold='#C9A04A',
    wood='#7A5A3C', wood2='#5E4430', grass='#7E9A4E', grass2='#93AA5C', soil='#8A6440', redearth='#A5543A',
    stone='#A39C8E', stone2='#8C857A', tile='#4F4B47', plaster='#E3D7BC', ochre='#D3B47E', jade='#6E8F6A',
    suit='#4B4642',
)


# ---------------------------------------------------------------- figures
def person_v1(loc, rot_z=0.0, outfit=None, pose='stand', lean=0.0, look=(0, 0), seed=1, scale=1.0, holding=None, expr='surprise'):
    """A clay villager. outfit: dict(shirt, pants, hat in {'bamboo','band','qing','trilby',None}, robe, beard, skin).
    pose: stand | dig | bend | spear | point | hold_scroll | carry | wave. Faces -Y before rot_z."""
    o = dict(shirt=C['burlap'], pants=C['pants'], hat='band', robe=False, beard=True, skin=C['skin'], sleeve=None)
    o.update(outfit or {})
    rr = random.Random(seed)
    root = empty(loc, (0, 0, rot_z))
    root.scale = (scale, scale, scale)
    skin = clay(o['skin'], rough=0.6, sss=0.15)
    shirt = clay(o['shirt'], rough=0.9, bump=0.6)
    pants = clay(o['pants'], rough=0.85)
    dark = clay(C['black'], rough=0.4)
    white = clay(C['white'], rough=0.35)

    # legs and feet
    if not o['robe']:
        for sx in (-1, 1):
            cyl((sx * 0.07, 0, 0.2), 0.056, 0.32, pants, parent=root, sub=1)
            sphere((sx * 0.07, -0.03, 0.045), 0.052, skin, scale=(0.95, 1.5, 0.6), parent=root)
            box((sx * 0.07, -0.03, 0.01), (0.12, 0.21, 0.02), clay(C['sandal']), parent=root, bevel=0.008)
    else:
        for sx in (-1, 1):
            sphere((sx * 0.07, -0.08, 0.035), 0.05, clay(C['black']), scale=(0.95, 1.5, 0.6), parent=root)

    hip = empty((0, 0, 0.36), (lean, 0, 0), parent=root)
    # torso (tunic) - a slightly flared, rounded cone
    if o['robe']:
        cone((0, 0, -0.06), 0.26, 0.15, 0.78, shirt, parent=hip, scale=(1, 0.85, 1))
    else:
        cone((0, 0, 0.14), 0.21, 0.145, 0.52, shirt, parent=hip, scale=(1, 0.82, 1))
    torus((0, 0, 0.06), 0.165, 0.022, clay(C['burlap2'] if not o['robe'] else C['gold']), parent=hip, scale=(1, 0.84, 1))
    # crossed collar (a short V on the chest)
    tube([(-0.08, -0.118, 0.37), (0.0, -0.14, 0.27)], 0.012, clay(C['burlap2'] if not o['robe'] else C['gold']), parent=hip)
    tube([(0.08, -0.118, 0.37), (0.0, -0.14, 0.27)], 0.012, clay(C['burlap2'] if not o['robe'] else C['gold']), parent=hip)
    cyl((0, 0, 0.44), 0.05, 0.08, skin, parent=hip, sub=1)

    # arms: shoulder -> elbow -> hand, depending on pose
    sh = {1: Vector((0.16, 0, 0.36)), -1: Vector((-0.16, 0, 0.36))}
    hands = {
        'stand': {1: (0.21, -0.02, 0.05), -1: (-0.21, -0.02, 0.05)},
        'dig': {1: (0.05, -0.22, 0.12), -1: (-0.08, -0.2, 0.22)},
        'bend': {1: (0.12, -0.3, -0.02), -1: (-0.14, -0.28, 0.02)},
        'spear': {1: (0.2, -0.12, 0.2), -1: (-0.2, -0.02, 0.06)},
        'point': {1: (0.18, -0.45, 0.28), -1: (-0.2, -0.04, 0.06)},
        'hold_scroll': {1: (0.17, -0.25, 0.22), -1: (-0.17, -0.25, 0.22)},
        'carry': {1: (0.22, -0.04, 0.02), -1: (-0.24, -0.02, 0.12)},
        'wave': {1: (0.3, -0.08, 0.6), -1: (-0.21, -0.02, 0.05)},
    }[pose]
    sleeve = clay(o['sleeve'] or o['shirt'], rough=0.9, bump=0.6)
    hand_world = {}
    for sx in (1, -1):
        s, h = sh[sx], Vector(hands[sx])
        mid = (s + h) / 2 + Vector((sx * 0.06, 0.04, -0.02))
        tube([tuple(s), tuple(mid), tuple(h + (s - h).normalized() * 0.05)], 0.045, sleeve, parent=hip)
        sphere(tuple(h), 0.042, skin, scale=(1, 0.9, 1.1), parent=hip)
        hand_world[sx] = h

    # head
    head = empty((0, 0, 0.58), (look[1], 0, look[0]), parent=hip)
    sphere((0, 0, 0), 0.14, skin, scale=(1, 0.93, 1.08), parent=head, sub=2)
    sphere((0, -0.135, -0.01), 0.032, skin, scale=(0.9, 1.1, 1.25), parent=head)  # nose
    for sx in (-1, 1):
        sphere((sx * 0.142, 0, 0), 0.03, skin, scale=(0.5, 1, 1.2), parent=head)  # ears
        ew = 1.15 if expr == 'surprise' else 0.9
        sphere((sx * 0.052, -0.112, 0.035), 0.03, white, scale=(1, 0.5, ew), parent=head)
        sphere((sx * 0.05 + rr.uniform(-0.004, 0.004), -0.128, 0.032), 0.012, dark, scale=(1, 0.6, 1.1), parent=head)
        tube([(sx * 0.03, -0.122, 0.085), (sx * 0.055, -0.128, 0.098 if expr == 'surprise' else 0.088), (sx * 0.085, -0.115, 0.082)], 0.008, clay(C['hair']), parent=head)
    if expr == 'surprise':
        sphere((0, -0.128, -0.07), 0.02, clay('#5A2A22'), scale=(1, 0.4, 1.2), parent=head)
    else:
        tube([(-0.03, -0.125, -0.065), (0, -0.132, -0.075), (0.03, -0.125, -0.065)], 0.006, clay('#5A2A22'), parent=head)
    if o['beard']:
        for sx in (-1, 1):
            tube([(sx * 0.008, -0.135, -0.04), (sx * 0.035, -0.13, -0.05), (sx * 0.05, -0.12, -0.065)], 0.009, clay(C['hair']), parent=head)
        sphere((0, -0.115, -0.12), 0.018, clay(C['hair']), scale=(0.8, 0.6, 1.5), parent=head)
    hair = clay(C['hair'], rough=0.8, bump=0.8)
    hemisphere((0, 0.008, 0.012), 0.146, hair, scale=(1, 0.95, 1.08), parent=head, zcut=0.05, rot=(math.radians(-12), 0, 0))
    hat = o['hat']
    if hat in ('band', None):
        sphere((0, 0.03, 0.165), 0.05, hair, parent=head)  # top knot
        if hat == 'band':
            torus((0, 0, 0.06), 0.146, 0.026, clay(C['band'], bump=0.7), parent=head, rot=(math.radians(-10), 0, 0), scale=(1, 0.95, 1))
            sphere((0, 0.03, 0.2), 0.045, clay(C['band'], bump=0.7), scale=(1.2, 1.2, 0.6), parent=head)
    elif hat == 'bamboo':
        cone((0, 0, 0.15), 0.33, 0.02, 0.15, clay(C['straw'], bump=0.9), parent=head, verts=32)
    elif hat == 'qing':
        cone((0, 0, 0.13), 0.18, 0.05, 0.12, clay(C['black']), parent=head)
        cone((0, 0, 0.16), 0.15, 0.02, 0.1, clay(C['red']), parent=head)
        sphere((0, 0, 0.23), 0.03, clay(C['gold'], gloss=True), parent=head)
    elif hat == 'trilby':
        cyl((0, 0, 0.12), 0.25, 0.02, clay(C['suit']), parent=head, verts=32, sub=1)
        cyl((0, 0, 0.19), 0.14, 0.13, clay(C['suit']), parent=head, verts=32, sub=1)
        torus((0, 0, 0.15), 0.142, 0.014, clay(C['black']), parent=head)

    # props, in the hip's frame
    wood = clay(C['wood'])
    metal = clay('#5E6466', rough=0.45)
    if holding == 'spear':
        h = hand_world[1]
        cyl((h.x, h.y, h.z + 0.25), 0.018, 1.25, wood, parent=hip, sub=0)
        cone((h.x, h.y, h.z + 0.93), 0.04, 0.0, 0.14, metal, parent=hip, sub=0)
        sphere((h.x, h.y, h.z + 0.83), 0.035, clay(C['red']), scale=(1, 1, 1.4), parent=hip)
    elif holding == 'hoe':
        a, b = hand_world[-1], hand_world[1]
        d = (b - a).normalized()
        tip = b + d * 0.35
        tube([tuple(a - d * 0.15), tuple(tip)], 0.017, wood, parent=hip)
        box(tuple(tip + Vector((0, -0.02, -0.06))), (0.16, 0.03, 0.12), metal, parent=hip, bevel=0.01)
    elif holding == 'scroll':
        a, b = hand_world[-1], hand_world[1]
        cyl(tuple((a + b) / 2 + Vector((0, -0.02, -0.08))), 0.01, 0.01, None, parent=hip)
        box(tuple((a + b) / 2 + Vector((0, -0.03, -0.1))), ((b - a).length * 0.9, 0.01, 0.26), clay('#EADCB8'), parent=hip, bevel=0.005)
        for p in (a, b):
            cyl(tuple(p + Vector((0, -0.03, -0.1))), 0.018, 0.32, clay(C['wood2']), parent=hip)
    elif holding == 'suitcase':
        h = hand_world[1]
        box((h.x + 0.02, h.y, h.z - 0.13), (0.08, 0.26, 0.2), clay('#7A4B2E'), parent=hip, bevel=0.02)
    return root


# ---------------------------------------------------------------- terrain & nature
def ground(size=40, color=None, z=0.0, lump=0.25, loc=(0, 0, 0), mat=None):
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=120, y_subdivisions=120, size=size, location=(loc[0], loc[1], z))
    o = bpy.context.object
    tex = bpy.data.textures.new('g', 'CLOUDS')
    tex.noise_scale = 1.6
    d = o.modifiers.new('d', 'DISPLACE')
    d.texture = tex
    d.strength = lump
    d.mid_level = 0.5
    o.data.materials.append(mat or clay(color or C['grass'], rough=0.95, bump=0.9, mottle=0.2))
    for p in o.data.polygons:
        p.use_smooth = True
    return o


def hill(loc, size, color, seed=1):
    o = sphere(loc, 1, clay(color, rough=0.95, bump=0.8, mottle=0.18), scale=size, sub=2, lump=0.1, seg=32, lump_scale=0.6)
    return o


def tree(loc, s=1.0, color=None, seed=1):
    rr = random.Random(seed)
    root = empty(loc)
    root.scale = (s, s, s)
    cyl((0, 0, 0.6), 0.09, 1.2, clay(C['wood2']), parent=root, sub=1)
    leaf = clay(color or C['jade'], rough=0.9, bump=0.9, mottle=0.2)
    for k in range(7):
        sphere((rr.uniform(-0.35, 0.35), rr.uniform(-0.35, 0.35), 1.3 + rr.uniform(-0.2, 0.35)), rr.uniform(0.32, 0.48), leaf, parent=root, sub=1, lump=0.06)
    return root


def bamboo(loc, n=5, seed=1, h=2.6):
    rr = random.Random(seed)
    g = clay('#7FA05A', rough=0.6)
    lf = clay('#6E9448', rough=0.8)
    for k in range(n):
        x, y = loc[0] + rr.uniform(-0.35, 0.35), loc[1] + rr.uniform(-0.35, 0.35)
        hh = h * rr.uniform(0.7, 1.1)
        cyl((x, y, hh / 2), 0.035, hh, g, rot=(rr.uniform(-0.06, 0.06), rr.uniform(-0.06, 0.06), 0), sub=0)
        for j in range(4):
            z = hh * (0.55 + j * 0.12)
            sphere((x + rr.uniform(-0.25, 0.25), y + rr.uniform(-0.25, 0.25), z), 0.14, lf, scale=(1.8, 0.4, 0.25), rot=(0, 0, rr.uniform(0, 3)), sub=1)


def rice_patch(x0, y0, x1, y1, step=0.22, h=0.28, seed=1, color='#7FA34E'):
    """rows of rice clumps as one mesh"""
    rr = random.Random(seed)
    bm = bmesh.new()
    y = y0
    while y < y1:
        x = x0
        while x < x1:
            for k in range(3):
                m = Matrix.Translation((x + rr.uniform(-0.03, 0.03), y + rr.uniform(-0.03, 0.03), h * 0.5)) @ \
                    Matrix.Rotation(rr.uniform(-0.25, 0.25), 4, 'X') @ Matrix.Rotation(rr.uniform(-0.25, 0.25), 4, 'Y')
                bmesh.ops.create_cone(bm, cap_ends=False, segments=5, radius1=0.025, radius2=0.002, depth=h * rr.uniform(0.8, 1.2), matrix=m)
            x += step
        y += step
    me = bpy.data.meshes.new('rice')
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new('rice', me)
    bpy.context.collection.objects.link(o)
    o.data.materials.append(clay(color, rough=0.8))
    return o


def paddy(x0, y0, x1, y1, z=0.0, seed=1, rice=True):
    water_plane = box(((x0 + x1) / 2, (y0 + y1) / 2, z - 0.02), (x1 - x0, y1 - y0, 0.04), water_mat('#6E8E78'), bevel=0)
    # earth ridges around
    soil = clay('#7E8A4C', rough=0.9, mottle=0.2)
    for (a, b, c, d) in ((x0, y0, x1, y0), (x0, y1, x1, y1), (x0, y0, x0, y1), (x1, y0, x1, y1)):
        t = tube([(a, b, z), (c, d, z)], 0.09, soil)
        t.data.splines[0].order_u = 2
        t.scale = (1, 1, 0.7)
    if rice:
        rice_patch(x0 + 0.15, y0 + 0.15, x1 - 0.1, y1 - 0.1, seed=seed)
    return water_plane


def water(loc, size, color='#6F9A93'):
    return box(loc, size, water_mat(color), bevel=0)


# ---------------------------------------------------------------- architecture
def hip_roof(loc, w, d, h, mat, parent=None, overhang=0.18):
    """a four-sided roof (pyramid frustum) with a ridge, with slightly upturned corners"""
    x, y, z = loc
    bm = bmesh.new()
    ow, od = w / 2 + overhang, d / 2 + overhang
    rw = max(0.02, w / 2 - d / 2 + 0.05)
    lift = h * 0.18
    vs = [bm.verts.new(v) for v in [(-ow, -od, lift), (ow, -od, lift), (ow, od, lift), (-ow, od, lift),
                                     (-rw, 0, h), (rw, 0, h)]]
    # sag the eaves: add mid points
    bm.faces.new([vs[0], vs[1], vs[5], vs[4]])
    bm.faces.new([vs[1], vs[2], vs[5]])
    bm.faces.new([vs[2], vs[3], vs[4], vs[5]])
    bm.faces.new([vs[3], vs[0], vs[4]])
    bm.faces.new([vs[3], vs[2], vs[1], vs[0]])
    for v in vs[:4]:
        pass
    me = bpy.data.meshes.new('roof')
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new('roof', me)
    bpy.context.collection.objects.link(o)
    o.location = (x, y, z)
    bev = o.modifiers.new('b', 'BEVEL')
    bev.width = 0.03
    bev.segments = 2
    mat = roofmat(tuple(mat.diffuse_color[:3]))
    _finish(o, mat, 1, parent=parent)
    # corner lumps (upturned eaves feel) and ridge ends
    for sx in (-1, 1):
        sphere((x + sx * (rw + 0.02), y, z + h + 0.02), 0.06, mat, scale=(1, 0.7, 1.4), parent=parent)
        for sy in (-1, 1):
            sphere((x + sx * ow, y + sy * od, z + lift + 0.04), 0.05, mat, scale=(1.3, 1.3, 0.8), parent=parent)
    return o


def house(loc, w=1.4, d=1.0, h=0.8, wall=None, roof=None, rot=0.0, door=True):
    root = empty(loc, (0, 0, rot))
    box((0, 0, h / 2), (w, d, h), clay(wall or C['plaster'], rough=0.95, bump=0.8), parent=root, bevel=0.04)
    hip_roof((0, 0, h), w, d, 0.32 * max(w, d), clay(roof or C['tile'], rough=0.8, bump=0.6), parent=root, overhang=min(0.18, 0.14 * w))
    if door:
        box((0, -d / 2 - 0.005, 0.25), (0.28, 0.04, 0.5), clay(C['wood2']), parent=root, bevel=0.01)
    return root


def stockade(loc, n=16, spacing=0.17, h=1.3, gate=True, rot=0.0, banner_font=None):
    root = empty(loc, (0, 0, rot))
    wood = [clay(C['wood']), clay('#6E5034'), clay('#866548')]
    rr = random.Random(5)
    half = n * spacing / 2
    for i in range(n):
        x = -half + i * spacing
        if gate and abs(x) < 0.45:
            continue
        hh = h * rr.uniform(0.92, 1.06)
        m = wood[i % 3]
        cyl((x, 0, hh / 2), 0.075, hh, m, parent=root, verts=12, sub=0, bevel=0.02, rot=(rr.uniform(-0.04, 0.04), rr.uniform(-0.04, 0.04), 0))
        cone((x, 0, hh + 0.08), 0.075, 0.0, 0.18, m, parent=root, verts=10, sub=0)
    for z in (0.35, 0.95):
        for sx in (-1, 1):
            box((sx * (half + 0.45) / 2, -0.07, z), (half - 0.45, 0.05, 0.07), clay(C['wood2']), parent=root, bevel=0.015)
    if gate:
        for sx in (-1, 1):
            x = sx * 0.55
            for dx in (-0.16, 0.0, 0.16):
                for dy in (-0.16, 0.16):
                    cyl((x + dx, dy, 1.05), 0.085, 2.1, clay(C['wood2']) if dx else clay(C['wood']), parent=root, verts=12, sub=0, bevel=0.02)
            box((x, 0, 2.05), (0.56, 0.56, 0.1), clay(C['wood']), parent=root, bevel=0.02)
            box((x, 0, 2.25), (0.46, 0.46, 0.32), clay('#80603F'), parent=root, bevel=0.03)
            hip_roof((x, 0, 2.41), 0.5, 0.5, 0.38, clay(C['tile']), parent=root, overhang=0.14)
        box((0, 0, 1.55), (1.2, 0.18, 0.12), clay(C['wood2']), parent=root, bevel=0.03)
        # banner on the right tower
        cyl((0.55, 0, 3.0), 0.02, 1.0, clay(C['wood2']), parent=root, sub=0)
        flag = box((0.78, 0, 3.22), (0.44, 0.02, 0.5), clay(C['red'], rough=0.8), parent=root, bevel=0.01)
        if banner_font:
            text3d('屯', (0.78, -0.03, 3.2), 0.36, clay('#F3E6C8'), banner_font, parent=root)
    return root


def city_wall(loc, length=8, h=1.6, rot=0.0, gate_font=None, gate_text=None):
    root = empty(loc, (0, 0, rot))
    st = brickmat(C['stone'], 5.0)
    st2 = clay(C['stone2'], rough=0.95, bump=1.0)
    for sx in (-1, 1):
        box((sx * (length / 4 + 0.35), 0, h / 2), (length / 2 - 0.7, 0.8, h), st, parent=root, bevel=0.05)
    box((0, 0, h * 0.8), (1.4, 0.8, h * 0.4), st, parent=root, bevel=0.05)
    for sx in (-1, 1):
        box((sx * 0.55, 0, h * 0.3), (0.3, 0.8, h * 0.6), st, parent=root, bevel=0.04)
    # arch shadow
    cyl((0, -0.1, h * 0.6), 0.4, 0.62, clay('#2A2420'), parent=root, rot=(math.radians(90), 0, 0), verts=32, sub=0)
    box((0, -0.1, h * 0.3), (0.8, 0.62, h * 0.6), clay('#2A2420'), parent=root, bevel=0)
    # merlons
    x = -length / 2 + 0.2
    while x < length / 2:
        box((x, -0.3, h + 0.12), (0.22, 0.18, 0.24), st2, parent=root, bevel=0.03)
        x += 0.42
    # gatehouse
    box((0, 0, h + 0.4), (2.0, 1.0, 0.8), clay('#9B3D2E', rough=0.85), parent=root, bevel=0.04)
    for k in (-0.8, -0.27, 0.27, 0.8):
        cyl((k, -0.52, h + 0.4), 0.05, 0.8, clay('#6E271D'), parent=root, sub=0)
    hip_roof((0, 0, h + 0.8), 2.0, 1.0, 0.45, clay(C['tile']), parent=root, overhang=0.3)
    box((0, 0, h + 1.4), (1.3, 0.7, 0.45), clay('#9B3D2E', rough=0.85), parent=root, bevel=0.04)
    hip_roof((0, 0, h + 1.62), 1.3, 0.7, 0.42, clay(C['tile']), parent=root, overhang=0.26)
    if gate_text and gate_font:
        box((0, -0.43, h * 0.95), (0.62, 0.04, 0.26), clay('#2F2A26'), parent=root, bevel=0.01)
        text3d(gate_text, (0, -0.46, h * 0.95), 0.2, clay(C['gold']), gate_font, parent=root)
    return root


def qilou(loc, w=1.2, floors=3, color=None, rot=0.0, seed=1):
    """an arcade shophouse: deep ground-floor arches, arched windows, a curved parapet"""
    rr = random.Random(seed)
    root = empty(loc, (0, 0, rot))
    fh = 0.62
    H = fh * (floors + 1)
    wall = clay(color or C['ochre'], rough=0.9, bump=0.7)
    dark = clay('#3A2E25')
    box((0, 0.3, H / 2), (w, 1.0, H), wall, parent=root, bevel=0.03)
    # arcade: two piers + arch openings
    for k in (-1, 1):
        cyl((k * w * 0.25, -0.2, fh * 0.6), w * 0.17, 0.1, dark, parent=root, rot=(math.radians(90), 0, 0), verts=24, sub=0)
        box((k * w * 0.25, -0.2, fh * 0.3), (w * 0.34, 0.1, fh * 0.6), dark, parent=root, bevel=0)
    # windows
    glass = clay('#4E6A6B', rough=0.3)
    for f in range(1, floors + 1):
        for k in (-1, 0, 1):
            x, z = k * w * 0.3, fh * f + fh * 0.45
            box((x, -0.21, z), (w * 0.16, 0.04, fh * 0.45), glass, parent=root, bevel=0.01)
            cyl((x, -0.21, z + fh * 0.22), w * 0.08, 0.04, glass, parent=root, rot=(math.radians(90), 0, 0), sub=0)
            box((x, -0.25, z - fh * 0.28), (w * 0.22, 0.08, 0.04), wall, parent=root, bevel=0.01)
        box((0, -0.23, fh * f + 0.02), (w, 0.08, 0.05), clay(C['plaster']), parent=root, bevel=0.01)
    # parapet gable
    cyl((0, 0.3, H), w * 0.32, 1.0, wall, parent=root, rot=(math.radians(90), 0, 0), verts=32, sub=0, scale=(1, 0.6, 1))
    box((0, -0.24, H - 0.05), (w + 0.04, 0.06, 0.1), clay(C['plaster']), parent=root, bevel=0.02)
    return root


def diaolou(loc, h=4.0, color='#D7D0C0', crown='dome', rot=0.0, seed=1):
    root = empty(loc, (0, 0, rot))
    w = 1.1
    body = clay(color, rough=0.95, bump=0.8, mottle=0.1)
    dark = clay('#2E2A26')
    box((0, 0, h / 2), (w, w, h), body, parent=root, bevel=0.04)
    for f in range(5):
        for k in (-1, 1):
            box((k * 0.22, -w / 2 - 0.01, h * (0.18 + f * 0.15)), (0.12, 0.04, 0.2), dark, parent=root, bevel=0.01)
    # overhanging top storey with corner turrets
    box((0, 0, h + 0.3), (w * 1.3, w * 1.3, 0.6), body, parent=root, bevel=0.04)
    box((0, 0, h + 0.02), (w * 1.36, w * 1.36, 0.08), clay('#BFB6A3'), parent=root, bevel=0.02)
    for sx in (-1, 1):
        for sy in (-1, 1):
            cyl((sx * w * 0.68, sy * w * 0.68, h + 0.35), 0.16, 0.72, body, parent=root, sub=1)
            hemisphere((sx * w * 0.68, sy * w * 0.68, h + 0.71), 0.17, body, parent=root)
    for k in (-1, 0, 1):
        cyl((k * 0.32, -w * 0.66, h + 0.32), 0.09, 0.04, dark, parent=root, rot=(math.radians(90), 0, 0), sub=0)
        box((k * 0.32, -w * 0.66, h + 0.24), (0.18, 0.04, 0.16), dark, parent=root, bevel=0)
    if crown == 'dome':
        cyl((0, 0, h + 0.75), 0.4, 0.3, body, parent=root, sub=1)
        hemisphere((0, 0, h + 0.9), 0.42, body, parent=root)
        cyl((0, 0, h + 1.4), 0.02, 0.2, dark, parent=root, sub=0)
    else:
        box((0, 0, h + 0.85), (0.8, 0.8, 0.5), body, parent=root, bevel=0.03)
        for k in (-1, 1):
            box((k * 0.18, -0.41, h + 0.85), (0.14, 0.03, 0.26), dark, parent=root, bevel=0)
        hip_roof((0, 0, h + 1.1), 0.8, 0.8, 0.45, clay('#55504A'), parent=root, overhang=0.2)
    return root


def boat(loc, s=1.0, rot=0.0, canopy=True):
    root = empty(loc, (0, 0, rot))
    root.scale = (s, s, s)
    hull = clay('#5A4030', rough=0.8)
    hemisphere((0, 0, 0.12), 1.0, hull, scale=(1.0, 0.32, 0.25), parent=root, zcut=0.0, rot=(math.pi, 0, 0))
    cyl((0, 0, 0.11), 1.0, 0.03, clay('#7A5A40'), parent=root, verts=32, scale=(0.97, 0.3, 1))
    if canopy:
        hemisphere((0.05, 0, 0.12), 0.32, clay(C['straw'], bump=0.9), scale=(1.2, 0.9, 0.8), parent=root, rot=(0, 0, 0))
    return root


def modern_block(loc, w, d, h, color, rot=0.0):
    root = empty(loc, (0, 0, rot))
    box((0, 0, h / 2), (w, d, h), clay(color, rough=0.9, bump=0.5), parent=root, bevel=0.05)
    glass = clay('#53707A', rough=0.3)
    f = 0.45
    z = 0.45
    while z < h - 0.3:
        for k in range(max(1, int(w / 0.4))):
            x = -w / 2 + 0.25 + k * (w - 0.5) / max(1, int(w / 0.4) - 1) if int(w / 0.4) > 1 else 0
            box((x, -d / 2 - 0.01, z), (0.2, 0.04, 0.24), glass, parent=root, bevel=0.01)
        z += f
    return root


def person(loc, rot_z=0.0, outfit=None, pose='stand', lean=0.0, look=(0, 0), seed=1, scale=1.0, holding=None, expr='smile'):
    import claychar
    o = dict(outfit or {})
    if 'beard' in o and o['beard'] in (True, False):
        o['beard'] = 'moustache' if o['beard'] else None
    pose = {'hold_scroll': 'scroll'}.get(pose, pose)
    expr = {'calm': 'smile'}.get(expr, expr)
    return claychar.person(loc, rot_z, o, pose, lean, look, seed, scale, holding, expr)


def grass(x0, y0, x1, y1, n=400, seed=1, h=0.12, colors=('#7FA04E', '#93B05A', '#6C8E44'), avoid=None):
    """tufts of clay grass blades, one mesh per colour"""
    rr = random.Random(seed)
    for ci, col in enumerate(colors):
        bm = bmesh.new()
        for k in range(n // len(colors)):
            x, y = rr.uniform(x0, x1), rr.uniform(y0, y1)
            if avoid and abs(x - avoid[0]) < avoid[1]:
                continue
            for j in range(rr.randint(3, 6)):
                hh = h * rr.uniform(0.6, 1.3)
                m = Matrix.Translation((x + rr.uniform(-0.03, 0.03), y + rr.uniform(-0.03, 0.03), hh * 0.45)) @ \
                    Matrix.Rotation(rr.uniform(-0.45, 0.45), 4, 'X') @ Matrix.Rotation(rr.uniform(-0.45, 0.45), 4, 'Y')
                bmesh.ops.create_cone(bm, cap_ends=False, segments=4, radius1=0.012, radius2=0.0, depth=hh, matrix=m)
        me = bpy.data.meshes.new('grass')
        bm.to_mesh(me)
        bm.free()
        o = bpy.data.objects.new('grass', me)
        bpy.context.collection.objects.link(o)
        o.data.materials.append(clay(col, rough=0.7))


def flowers(x0, y0, x1, y1, n=20, seed=2, colors=('#E9D46A', '#F1EEE4', '#D9755F')):
    rr = random.Random(seed)
    for k in range(n):
        x, y = rr.uniform(x0, x1), rr.uniform(y0, y1)
        sphere((x, y, 0.1), 0.022, clay(rr.choice(colors)), scale=(1, 1, 0.6), sub=1)
        cyl((x, y, 0.05), 0.004, 0.1, clay('#6C8E44'), sub=0)


def pebbles(x0, y0, x1, y1, n=30, seed=3):
    rr = random.Random(seed)
    for k in range(n):
        sphere((rr.uniform(x0, x1), rr.uniform(y0, y1), 0.01), rr.uniform(0.03, 0.08), clay(rr.choice([C['stone'], C['stone2'], '#B5AC9C'])), scale=(1.3, 1, 0.55), sub=1, rot=(0, 0, rr.uniform(0, 3)))
