"""Clay characters v2: bodies are metaballs (shapes melt into each other like real modelled clay),
converted to meshes and given a thumb-pressed, fabric or skin surface. Front = -Y, height about 1.0."""
import bpy
import math
import random
from mathutils import Vector, Quaternion, Matrix
import claykit as K
from claykit import C, hex2lin

K_VIS = 0.575  # a stiffness-2 metaball's visible radius, as a fraction of its radius
_n = [0]


# ---------------------------------------------------------------- materials
def _mat(name, base, rough, bump_nodes, sss=0.0, sheen=0.0, mottle=0.1, spec=0.5):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = rough
    b.inputs['Specular IOR Level'].default_value = spec
    if sss:
        b.inputs['Subsurface Weight'].default_value = sss
        b.inputs['Subsurface Radius'].default_value = (1.0, 0.45, 0.3)
        b.inputs['Subsurface Scale'].default_value = 0.03
    if sheen:
        b.inputs['Sheen Weight'].default_value = sheen
    tc = nt.nodes.new('ShaderNodeTexCoord')
    n1 = nt.nodes.new('ShaderNodeTexNoise')
    n1.inputs['Scale'].default_value = 9
    n1.inputs['Detail'].default_value = 2
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    c = hex2lin(base)
    ramp.color_ramp.elements[0].color = (*[x * (1 - mottle) for x in c], 1)
    ramp.color_ramp.elements[1].color = (*[min(1, x * (1 + mottle)) for x in c], 1)
    nt.links.new(tc.outputs['Object'], n1.inputs['Vector'])
    nt.links.new(n1.outputs['Fac'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], b.inputs['Base Color'])
    h = bump_nodes(nt, tc)
    bp = nt.nodes.new('ShaderNodeBump')
    bp.inputs['Strength'].default_value = 1.0
    bp.inputs['Distance'].default_value = 0.002
    nt.links.new(h, bp.inputs['Height'])
    nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    m.diffuse_color = (*c, 1)
    return m


def _thumb(nt, tc, scale=22, amt=0.6):
    """soft thumbprint dents + fine grain"""
    vo = nt.nodes.new('ShaderNodeTexVoronoi')
    vo.feature = 'SMOOTH_F1'
    vo.inputs['Scale'].default_value = scale
    n = nt.nodes.new('ShaderNodeTexNoise')
    n.inputs['Scale'].default_value = 140
    n.inputs['Detail'].default_value = 6
    w = nt.nodes.new('ShaderNodeTexWave')  # faint fingerprint ridges
    w.inputs['Scale'].default_value = 90
    w.inputs['Distortion'].default_value = 14
    w.inputs['Detail Scale'].default_value = 2
    for t in (vo, n, w):
        nt.links.new(tc.outputs['Object'], t.inputs['Vector'])
    a = nt.nodes.new('ShaderNodeMath'); a.operation = 'MULTIPLY_ADD'; a.inputs[1].default_value = amt
    nt.links.new(vo.outputs['Distance'], a.inputs[0]); nt.links.new(n.outputs['Fac'], a.inputs[2])
    b = nt.nodes.new('ShaderNodeMath'); b.operation = 'MULTIPLY_ADD'; b.inputs[1].default_value = 0.08
    nt.links.new(w.outputs['Fac'], b.inputs[0]); nt.links.new(a.outputs['Value'], b.inputs[2])
    return b.outputs['Value']


def _weave(nt, tc, scale=260):
    """coarse cloth: a woven grid + slubs"""
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Object'], sep.inputs[0])
    w1 = nt.nodes.new('ShaderNodeTexWave'); w1.wave_type = 'BANDS'; w1.bands_direction = 'X'
    w2 = nt.nodes.new('ShaderNodeTexWave'); w2.wave_type = 'BANDS'; w2.bands_direction = 'Z'
    for w in (w1, w2):
        w.inputs['Scale'].default_value = scale
        w.inputs['Distortion'].default_value = 1.5
        nt.links.new(tc.outputs['Object'], w.inputs['Vector'])
    mx = nt.nodes.new('ShaderNodeMath'); mx.operation = 'MAXIMUM'
    nt.links.new(w1.outputs['Fac'], mx.inputs[0]); nt.links.new(w2.outputs['Fac'], mx.inputs[1])
    n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 30; n.inputs['Detail'].default_value = 4
    nt.links.new(tc.outputs['Object'], n.inputs['Vector'])
    a = nt.nodes.new('ShaderNodeMath'); a.operation = 'MULTIPLY_ADD'; a.inputs[1].default_value = 0.5
    nt.links.new(mx.outputs['Value'], a.inputs[0]); nt.links.new(n.outputs['Fac'], a.inputs[2])
    return a.outputs['Value']


MATS = {}


def skin(color):
    k = ('skin', color)
    if k not in MATS:
        MATS[k] = _mat('skin', color, 0.48, lambda nt, tc: _thumb(nt, tc, 26, 0.35), sss=0.25, mottle=0.08, spec=0.4)
    return MATS[k]


def cloth(color):
    k = ('cloth', color)
    if k not in MATS:
        MATS[k] = _mat('cloth', color, 0.85, lambda nt, tc: _weave(nt, tc), sheen=0.4, mottle=0.14, spec=0.3)
    return MATS[k]


def putty(color, rough=0.55):
    """plain modelling clay for props, hair, shoes"""
    k = ('putty', color, rough)
    if k not in MATS:
        MATS[k] = _mat('putty', color, rough, lambda nt, tc: _thumb(nt, tc, 18, 0.6), sss=0.05, mottle=0.12)
    return MATS[k]


def glossy(color):
    k = ('gloss', color)
    if k not in MATS:
        m = bpy.data.materials.new('gloss')
        m.use_nodes = True
        b = m.node_tree.nodes['Principled BSDF']
        b.inputs['Base Color'].default_value = (*hex2lin(color), 1)
        b.inputs['Roughness'].default_value = 0.12
        b.inputs['Coat Weight'].default_value = 1.0
        MATS[k] = m
    return MATS[k]


# ---------------------------------------------------------------- metaball builder
class Blob:
    """collect metaball elements in a local frame, then bake them to one smooth mesh"""

    def __init__(self, mat, res=0.008, disp=0.004, disp_scale=0.35, xf=None):
        _n[0] += 1
        self.name = 'blob%d' % _n[0]
        self.mb = bpy.data.metaballs.new(self.name)
        self.mb.resolution = res
        self.mb.render_resolution = res
        self.mat, self.disp, self.disp_scale = mat, disp, disp_scale
        self.xf = xf or Matrix.Identity(4)

    def _el(self, kind, co, r, stiff=2.0):
        e = self.mb.elements.new(type=kind)
        e.co = self.xf @ Vector(co)
        e.radius = r / K_VIS
        e.stiffness = stiff
        return e

    def ball(self, co, r, stiff=2.0):
        return self._el('BALL', co, r, stiff)

    def ellipsoid(self, co, r, size, rot=None, stiff=2.0):
        e = self._el('ELLIPSOID', co, r, stiff)
        e.size_x, e.size_y, e.size_z = size
        q = self.xf.to_quaternion()
        if rot is not None:
            q = q @ rot
        e.rotation = q
        return e

    def capsule(self, a, b, r, stiff=2.0):
        a, b = self.xf @ Vector(a), self.xf @ Vector(b)
        e = self.mb.elements.new(type='CAPSULE')
        e.co = (a + b) / 2
        e.radius = r / K_VIS
        e.stiffness = stiff
        e.size_x = (b - a).length / 2
        e.rotation = Vector((1, 0, 0)).rotation_difference((b - a).normalized())
        return e

    def bake(self, parent=None):
        o = bpy.data.objects.new(self.name, self.mb)
        bpy.context.collection.objects.link(o)
        dg = bpy.context.evaluated_depsgraph_get()
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
        bpy.data.objects.remove(o)
        m = bpy.data.objects.new(self.name + 'm', me)
        bpy.context.collection.objects.link(m)
        for p in me.polygons:
            p.use_smooth = True
        me.materials.append(self.mat)
        if self.disp:
            tex = bpy.data.textures.new('lumpy', 'CLOUDS')
            tex.noise_scale = self.disp_scale
            d = m.modifiers.new('lumpy', 'DISPLACE')
            d.texture, d.strength, d.texture_coords = tex, self.disp, 'OBJECT'
        sm = m.modifiers.new('smooth', 'SMOOTH')
        sm.factor, sm.iterations = 0.5, 3
        if parent:
            m.parent = parent
        return m


def _q(axis, ang):
    return Quaternion(Vector(axis), ang)


# ---------------------------------------------------------------- the character
POSES = {
    #          right hand (x>0)        left hand
    'stand': ((0.2, -0.03, 0.33), (-0.2, -0.03, 0.33)),
    'hands_front': ((0.06, -0.16, 0.4), (-0.06, -0.16, 0.4)),
    'spear': ((0.19, -0.1, 0.46), (-0.2, -0.03, 0.33)),
    'point': ((0.2, -0.42, 0.66), (-0.2, -0.03, 0.33)),
    'wave': ((0.3, -0.06, 0.86), (-0.2, -0.03, 0.33)),
    'scroll': ((0.2, -0.24, 0.5), (-0.2, -0.24, 0.5)),
    'dig': ((0.05, -0.2, 0.42), (-0.07, -0.18, 0.52)),
    'bend': ((0.1, -0.3, 0.26), (-0.12, -0.28, 0.3)),
    'carry': ((0.21, -0.03, 0.3), (-0.16, -0.12, 0.5)),
    'cheer': ((0.26, -0.05, 0.9), (-0.26, -0.05, 0.9)),
}


def person(loc, rot_z=0.0, outfit=None, pose='stand', lean=0.0, look=(0.0, 0.0), seed=1, scale=1.0,
           holding=None, expr='smile', build=1.0):
    """outfit keys: shirt, pants, sleeve, belt, skin, hat (band|bamboo|qing|trilby|bun|None),
    robe (bool), beard ('moustache'|'full'|None), hair color, collar"""
    o = dict(shirt=C['burlap'], pants=C['pants'], sleeve=None, belt=C['burlap2'], skin=C['skin'], hat='band',
             robe=False, beard='moustache', hair=C['hair'], collar=None)
    o.update(outfit or {})
    rr = random.Random(seed)
    root = K.empty(loc, (0, 0, rot_z))
    root.scale = (scale, scale, scale)
    SK = skin(o['skin'])
    hip = Vector((0, 0, 0.34))
    up = Matrix.Translation(hip) @ Matrix.Rotation(lean, 4, 'X') @ Matrix.Translation(-hip)  # bends the upper body

    # --- legs & feet
    legs = Blob(cloth(o['pants']), disp=0.003)
    feet = Blob(SK, disp=0.002)
    if not o['robe']:
        for sx in (-1, 1):
            legs.capsule((sx * 0.07, 0.0, 0.32), (sx * 0.075, 0.0, 0.1), 0.06 * build)
            legs.ellipsoid((sx * 0.075, 0.0, 0.09), 0.065, (1, 1, 0.7))  # rolled cuff
            feet.ellipsoid((sx * 0.078, -0.03, 0.035), 0.05, (0.85, 1.45, 0.65))
            feet.capsule((sx * 0.075, 0.0, 0.1), (sx * 0.076, -0.01, 0.05), 0.035)
            K.box((sx * 0.078, -0.03, 0.008), (0.12, 0.2, 0.018), putty('#6B4A2E', 0.7), parent=root, bevel=0.008)
        legs.bake(root)
    else:
        for sx in (-1, 1):
            feet.ellipsoid((sx * 0.07, -0.09, 0.035), 0.05, (0.9, 1.5, 0.7))
        feet.mat = putty(C['black'], 0.4)
    feet.bake(root)

    # --- body: tunic or robe, sleeves melt into it
    body = Blob(cloth(o['shirt']), disp=0.006, xf=up)
    body.ellipsoid((0, 0, 0.5), 0.135 * build, (1.0, 0.78, 1.25))
    body.ellipsoid((0, -0.005, 0.41), 0.135 * build, (1.0, 0.8, 0.8))
    body.ellipsoid((0, 0, 0.31), 0.155 * build, (1.0, 0.82, 0.5))  # tunic skirt
    if o['robe']:
        body.ellipsoid((0, 0, 0.17), 0.2, (1.0, 0.85, 1.0))
        body.ellipsoid((0, -0.01, 0.06), 0.22, (1.0, 0.85, 0.5))
    for sx in (-1, 1):
        body.ball((sx * 0.14, 0, 0.6), 0.065)  # shoulders
    body.bake(root)
    sleeves = Blob(cloth(o['sleeve'] or o['shirt']), disp=0.004)
    hands = Blob(SK, disp=0.0015, res=0.005)
    ph = POSES[pose]
    handpos = {}
    for sx, h in ((1, ph[0]), (-1, ph[1])):
        s = up @ Vector((sx * 0.15, 0, 0.6))
        h = up @ Vector(h)
        mid = (s + h) / 2
        out = Vector((sx, 0.25, 0)).normalized()
        L = (h - s).length
        el = mid + out * max(0.0, 0.2 - L / 2) * 0.9 + Vector((0, 0.02, 0))
        wrist = h + (el - h).normalized() * 0.045
        sleeves.capsule(s, el, 0.05)
        sleeves.capsule(el, wrist, 0.048)
        sleeves.ball(wrist + (el - wrist).normalized() * 0.01, 0.056)  # wide cuff
        d = (h - el).normalized()
        hands.ellipsoid(h, 0.04, (1, 0.75, 1.15), rot=Vector((0, 0, 1)).rotation_difference(d))
        side = d.cross(Vector((0, 0, 1)))
        side = side.normalized() if side.length > 1e-4 else Vector((1, 0, 0))
        hands.capsule(h - d * 0.01 - side * sx * 0.035, h + d * 0.02 - side * sx * 0.05, 0.014)  # thumb
        handpos[sx] = (h, d)
    sleeves.bake(root)
    hands.bake(root)
    # belt and a crossed collar
    bt = K.torus(tuple(up @ Vector((0, 0, 0.37))), 0.152 * build, 0.022, putty(o['belt'], 0.7), parent=root, scale=(1, 0.8, 1))
    bt.rotation_euler = up.to_euler()
    collar = putty(o['collar'] or K.C['burlap2'] if not o['robe'] else C['gold'], 0.8)
    for sx in (-1, 1):
        K.tube([tuple(up @ Vector((sx * 0.07, -0.1, 0.63))), tuple(up @ Vector((0.0, -0.13, 0.5)))], 0.013, collar, parent=root)

    # --- head: one lump of clay with the nose, ears, cheeks and chin pulled out of it
    hc = up @ Vector((0, 0, 0.82))
    hx = Matrix.Translation(hc) @ up.to_3x3().to_4x4() @ Matrix.Rotation(look[0], 4, 'Z') @ Matrix.Rotation(look[1], 4, 'X')
    head = Blob(SK, disp=0.002, res=0.006, xf=hx)
    head.ellipsoid((0, 0, 0), 0.155, (1.0, 0.95, 1.06))
    head.ellipsoid((0, -0.03, -0.09), 0.12, (1.05, 0.9, 0.8))   # jaw
    head.ellipsoid((0, -0.18, -0.03), 0.055, (0.9, 1.0, 1.15), stiff=3)                 # nose
    head.ball((0, -0.185, -0.05), 0.04, stiff=3)
    for sx in (-1, 1):
        head.ball((sx * 0.028, -0.175, -0.055), 0.025, stiff=3)  # nostrils
    for sx in (-1, 1):
        head.ellipsoid((sx * 0.165, 0.0, -0.005), 0.042, (0.45, 0.8, 1.1), stiff=3)  # ears
        head.ball((sx * 0.08, -0.11, -0.065), 0.045)                                  # cheeks
    head.capsule((0, 0.0, -0.2), (0, 0.0, -0.1), 0.06)  # neck
    head.bake(root)

    def P(v):
        return tuple(hx @ Vector(v))

    # eyes: white, a glossy pupil with a catch-light, a heavy upper lid
    W = putty(C['white'], 0.25)
    pup = glossy('#15110F')
    lidc = SK
    for sx in (-1, 1):
        K.sphere(P((sx * 0.06, -0.133, 0.035)), 0.036, W, scale=(1, 0.75, 1.15), parent=root, sub=2)
        K.sphere(P((sx * 0.057 + rr.uniform(-0.003, 0.003), -0.158, 0.03)), 0.016, pup, scale=(1, 0.6, 1.15), parent=root, sub=2)
        K.sphere(P((sx * 0.052, -0.166, 0.04)), 0.004, glossy('#FFFFFF'), parent=root, sub=1)
        lid = K.hemisphere(P((sx * 0.06, -0.131, 0.036)), 0.039, lidc, scale=(1.05, 0.8, 1.05), parent=root, zcut=0.25 if expr != 'surprise' else 0.55)
        lid.rotation_euler = (hx.to_euler().x - 0.3, hx.to_euler().y, hx.to_euler().z + sx * 0.12)
        bh = 0.1 if expr != 'surprise' else 0.115
        K.tube([P((sx * 0.025, -0.15, bh - 0.008)), P((sx * 0.06, -0.152, bh + 0.006)), P((sx * 0.095, -0.13, bh - 0.004))], 0.011, putty(o['hair'], 0.7), parent=root)
    # mouth
    if expr == 'surprise':
        K.sphere(P((0, -0.15, -0.125)), 0.02, putty('#4A1E18', 0.4), scale=(1.1, 0.5, 1.0), parent=root, sub=2)
    else:
        K.tube([P((-0.045, -0.145, -0.105)), P((0, -0.152, -0.125)), P((0.045, -0.145, -0.105))], 0.009, putty('#5A2A22', 0.5), parent=root)
    # cheek blush
    for sx in (-1, 1):
        K.sphere(P((sx * 0.1, -0.14, -0.055)), 0.022, putty('#D9826A', 0.6), scale=(1, 0.3, 0.8), parent=root, sub=1)
    # facial hair
    hairm = putty(o['hair'], 0.75)
    if o['beard'] in ('moustache', 'full'):
        for sx in (-1, 1):
            K.tube([P((sx * 0.008, -0.19, -0.078)), P((sx * 0.045, -0.175, -0.085)), P((sx * 0.07, -0.15, -0.11))], 0.012, hairm, parent=root)
    if o['beard'] == 'full':
        K.sphere(P((0, -0.13, -0.175)), 0.028, hairm, scale=(0.9, 0.6, 1.4), parent=root, lump=0.004)
    # hair cap, clumpy, with a few strands
    hb = Blob(hairm, disp=0.004, res=0.006, xf=hx)
    hb.ellipsoid((0, 0.02, 0.035), 0.168, (1.0, 0.96, 0.98))
    for k in range(7):
        a = -0.9 + k * 0.3
        hb.capsule((math.sin(a) * 0.1, -0.1, 0.12), (math.sin(a) * 0.15, -0.13, 0.065 + rr.uniform(-0.01, 0.01)), 0.02)
    for sx in (-1, 1):
        hb.ellipsoid((sx * 0.14, 0.03, -0.03), 0.05, (0.6, 1.0, 1.2))  # sideburns
    hb_obj = hb.bake(root)
    # a face cut-out so the hair cap doesn't cover it
    cut = K.sphere(P((0, -0.17, -0.06)), 0.16, None, scale=(1.0, 0.9, 1.05), sub=0)
    bo = hb_obj.modifiers.new('face', 'BOOLEAN')
    bo.object, bo.operation, bo.solver = cut, 'DIFFERENCE', 'EXACT'
    hb_obj.modifiers.move(len(hb_obj.modifiers) - 1, 0)
    cut.hide_render = True
    cut.hide_viewport = True

    hat = o['hat']
    if hat in ('band', 'bun', None):
        K.sphere(P((0, 0.04, 0.19)), 0.055, hairm, parent=root, lump=0.003)  # top-knot
    if hat == 'band':
        t = K.torus(P((0, 0.0, 0.075)), 0.164, 0.026, cloth(C['band']), parent=root, scale=(1, 0.95, 1))
        t.rotation_euler = (hx.to_euler().x - 0.12, hx.to_euler().y, hx.to_euler().z)
        K.sphere(P((0, 0.04, 0.235)), 0.05, cloth(C['band']), scale=(1.2, 1.2, 0.55), parent=root)
    elif hat == 'bamboo':
        h = K.cone(P((0, 0, 0.17)), 0.36, 0.015, 0.17, _straw(), parent=root, verts=48)
        h.rotation_euler = hx.to_euler()
        r = K.torus(P((0, 0, 0.088)), 0.355, 0.012, _straw(), parent=root)
        r.rotation_euler = hx.to_euler()
        K.sphere(P((0, 0, 0.255)), 0.03, putty(C['wood2']), parent=root)
    elif hat == 'qing':
        h = K.cone(P((0, 0, 0.145)), 0.2, 0.06, 0.12, putty('#2A2522', 0.6), parent=root, verts=40)
        h.rotation_euler = hx.to_euler()
        h = K.cone(P((0, 0, 0.18)), 0.16, 0.02, 0.11, cloth('#B0382A'), parent=root, verts=40)
        h.rotation_euler = hx.to_euler()
        K.sphere(P((0, 0, 0.255)), 0.032, glossy('#C9A04A'), parent=root, sub=2)
    elif hat == 'trilby':
        for (z, r, d) in ((0.13, 0.27, 0.02), (0.2, 0.16, 0.14)):
            c = K.cyl(P((0, 0, z)), r, d, putty('#3B3734', 0.6), parent=root, verts=40, sub=1)
            c.rotation_euler = hx.to_euler()
        t = K.torus(P((0, 0, 0.16)), 0.162, 0.016, putty('#1C1816', 0.5), parent=root)
        t.rotation_euler = hx.to_euler()

    # --- props, held in the right hand (sx=1) unless both
    wood = putty(C['wood'], 0.7)
    metal = putty('#5E6466', 0.4)
    if holding == 'spear':
        h, d = handpos[1]
        c = K.cyl((h.x, h.y, h.z + 0.28), 0.016, 1.3, wood, parent=root, sub=0)
        K.cone((h.x, h.y, h.z + 0.98), 0.038, 0.0, 0.15, metal, parent=root, sub=0)
        K.sphere((h.x, h.y, h.z + 0.88), 0.034, cloth('#B0382A'), scale=(1, 1, 1.5), parent=root, lump=0.004)
    elif holding == 'hoe':
        (a, _), (b, _) = handpos[-1], handpos[1]
        d = (b - a).normalized()
        tip = b + d * 0.32
        K.tube([tuple(a - d * 0.15), tuple(tip)], 0.016, wood, parent=root)
        K.box(tuple(tip + Vector((0, -0.02, -0.06))), (0.15, 0.03, 0.12), metal, parent=root, bevel=0.01)
    elif holding == 'scroll':
        (a, _), (b, _) = handpos[-1], handpos[1]
        mid = (a + b) / 2 + Vector((0, -0.03, -0.12))
        K.box(tuple(mid), ((b - a).length * 0.85, 0.008, 0.28), putty('#EADCB8', 0.8), parent=root, bevel=0.004)
        for p in (a, b):
            K.cyl(tuple(p + Vector((0, -0.03, -0.12))), 0.016, 0.34, putty(C['wood2']), parent=root)
    elif holding == 'suitcase':
        h, _ = handpos[1]
        K.box((h.x + 0.03, h.y, h.z - 0.14), (0.08, 0.28, 0.2), putty('#7A4B2E', 0.5), parent=root, bevel=0.02)
        K.box((h.x + 0.03, h.y, h.z - 0.03), (0.02, 0.08, 0.03), putty('#3A2A20'), parent=root, bevel=0.006)
    elif holding == 'basket':
        h, _ = handpos[-1]
        K.cyl((h.x - 0.04, h.y, h.z - 0.08), 0.1, 0.12, _straw(), parent=root, verts=24, sub=1)
        for k in range(4):
            K.sphere((h.x - 0.04 + rr.uniform(-0.05, 0.05), h.y + rr.uniform(-0.05, 0.05), h.z - 0.01), 0.035, putty('#C77A3A'), parent=root)
    return root


def _straw():
    k = ('straw',)
    if k not in MATS:
        def bump(nt, tc):
            w = nt.nodes.new('ShaderNodeTexWave')
            w.wave_type = 'RINGS'
            w.inputs['Scale'].default_value = 60
            w.inputs['Distortion'].default_value = 2
            nt.links.new(tc.outputs['Object'], w.inputs['Vector'])
            return w.outputs['Fac']
        MATS[k] = _mat('straw', C['straw'], 0.75, bump, mottle=0.15)
    return MATS[k]


# ---------------------------------------------------------------- studio light
def studio(key=(-3.5, -2.2, 4), target=(0, 0, 0.6), warm='#FFE3C0', cool='#BFD3FF', k=600, f=150, rim=500):
    K.area(key, target, k, 3.5, warm)
    K.area((4, -3, 2), target, f, 4, cool)
    K.area((1.5, 4, 3), target, rim, 2, '#FFF0DA')
