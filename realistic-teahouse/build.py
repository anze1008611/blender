"""岭南老茶楼靠窗一角：从头搭建场景（Blender 5.3）。

用法一，无界面一次搭完：
    blender -b -P build.py -- --out teahouse.blend
用法二，在 mcp-for-blender 里分步执行（每个 stage_* 都可以单独重跑）：
    exec(compile(open('build.py').read(), 'build.py', 'exec')); stage_room()

素材来自 Poly Haven（CC0），首次运行会自动下载到缓存目录。
单位是米。窗在左墙（x = X0），后墙是 y = Y1，镜头从右前方看向左后角。
"""
import json
import math
import os
import random
import sys
import tempfile
import urllib.request

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

HERE = os.environ.get('TEAHOUSE_DIR') or (
    os.path.dirname(os.path.abspath(__file__)) if '__file__' in globals() else os.getcwd())
CACHE = os.environ.get('TEAHOUSE_CACHE', os.path.join(tempfile.gettempdir(), 'teahouse_assets'))

# 房间
X0, X1, Y0, Y1, H, T = -1.9, 2.7, -3.4, 2.3, 3.3, 0.24
# 窗洞（在左墙上）：y 范围、z 范围
WY0, WY1, WZ0, WZ1 = -0.05, 1.75, 0.90, 2.545
# 同一面墙上的第二扇窗，相对第一扇沿 y 的偏移（在主图画面外，光斑落在前景地面）
W2 = -2.35
# 桌子中心与桌面高度
TX, TY, TZ = -1.02, 0.85, 0.748
# 太阳：仰角、水平方向（0 = 正对着从窗外射向屋里 +x，正值偏向后墙）
SUN_EL, SUN_AZ = 29.0, 2.0

MODELS = {'chinese_armchair': '2k', 'chinese_tea_table': '2k', 'chinese_console_table': '1k',
          'chinese_screen_panels': '2k', 'chinese_chandelier': '2k', 'food_lychee_01': '2k',
          'calathea_orbifolia_01': '1k'}
HDRI, HDRI_RES = 'chinese_garden', '2k'


# ---------------------------------------------------------------- 下载素材
def _get(url, path):
    if not os.path.exists(path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        req = urllib.request.Request(url, headers={'User-Agent': 'teahouse-scene/1.0'})
        with urllib.request.urlopen(req, timeout=120) as r, open(path + '.part', 'wb') as f:
            f.write(r.read())
        os.replace(path + '.part', path)
    return path


def _files(aid):
    return json.load(open(_get(f'https://api.polyhaven.com/files/{aid}', f'{CACHE}/{aid}/files.json')))


def fetch_model(aid, res):
    b = _files(aid)['blend'][res]['blend']
    for rel, inc in b.get('include', {}).items():
        _get(inc['url'], f'{CACHE}/{aid}/{res}/{rel}')
    return _get(b['url'], f'{CACHE}/{aid}/{res}/{aid}.blend')


def fetch_tex(tid, res):
    d, out = _files(tid), {}
    for key, k in (('diff', 'Diffuse'), ('rough', 'Rough'), ('nor', 'nor_gl')):
        out[key] = _get(d[k][res]['jpg']['url'], f'{CACHE}/{tid}/{res}/{key}.jpg')
    return out


def fetch_hdri():
    return _get(_files(HDRI)['hdri'][HDRI_RES]['hdr']['url'], f'{CACHE}/{HDRI}/{HDRI_RES}.hdr')


# ---------------------------------------------------------------- 通用工具
def fresh(name):
    """清空并返回一个集合，让每个阶段都可以重跑。"""
    c = bpy.data.collections.get(name)
    if c:
        for o in list(c.objects):
            bpy.data.objects.remove(o, do_unlink=True)
    else:
        c = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(c)
    return c


def new_obj(col, name, mesh, loc=(0, 0, 0), rot=(0, 0, 0), mats=()):
    o = bpy.data.objects.new(name, mesh)
    o.location, o.rotation_euler = loc, rot
    for m in mats:
        mesh.materials.append(m)
    col.objects.link(o)
    return o


def smooth(o, weighted=True):
    o.data.shade_smooth()
    if weighted:
        o.modifiers.new('wn', 'WEIGHTED_NORMAL').keep_sharp = True
    return o


def add_box(bm, size, loc, bevel=0.003, rot=(0, 0, 0), grain=None, world_uv=False, mat=0, rnd=random):
    """往 bm 里加一个倒了角的长方体；UV 以米为单位，木纹沿最长的方向。"""
    t = bmesh.new()
    bmesh.ops.create_cube(t, size=1)
    for v in t.verts:
        v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    if bevel:
        bmesh.ops.bevel(t, geom=list(t.edges), offset=min(bevel, min(size) * 0.45), segments=2,
                        profile=0.5, affect='EDGES')
    uv = t.loops.layers.uv.new('UVMap')
    g = max(range(3), key=lambda i: size[i]) if grain is None else grain
    off = Vector((0, 0)) if world_uv else Vector((rnd.uniform(0, 5), rnd.uniform(0, 5)))
    for f in t.faces:
        n = max(range(3), key=lambda i: abs(f.normal[i]))
        ax = [a for a in range(3) if a != n]
        if g in ax and ax[0] != g:
            ax.reverse()
        if world_uv:
            ax = [a for a in range(3) if a != n]
        for lp in f.loops:
            c = lp.vert.co + (Vector(loc) if world_uv else Vector())
            lp[uv].uv = Vector((c[ax[0]], c[ax[1]])) + off
        f.material_index = mat
    t.transform(Matrix.Translation(loc) @ Euler(rot).to_matrix().to_4x4())
    me = bpy.data.meshes.new('_t')
    t.to_mesh(me)
    t.free()
    bm.from_mesh(me)
    bpy.data.meshes.remove(me)


def mesh_from(bm, name):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return me


def resample(pts, sharp=(), n=6):
    """Catmull-Rom 平滑轮廓线，sharp 里的点保持尖角。"""
    out = []
    for i in range(len(pts) - 1):
        p1, p2 = Vector(pts[i]), Vector(pts[i + 1])
        p0 = Vector(pts[i - 1]) if i > 0 and i not in sharp else p1 * 2 - p2
        p3 = Vector(pts[i + 2]) if i + 2 < len(pts) and (i + 1) not in sharp else p2 * 2 - p1
        for k in range(n):
            t = k / n
            out.append(0.5 * ((2 * p1) + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                              + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
    out.append(Vector(pts[-1]))
    return out


def lathe(name, pts, sharp=(), seg=128, n=6, wobble=0.0, seed=0, split=(), flip=()):
    """车削：pts 是 (半径, 高度)。split 里的控制点处换下一个材质槽。
    UV：u 绕一圈为 0..1，v 是这一段里的弧长比例；flip 里的段 v 反向。"""
    prof = resample(pts, set(sharp) | set(split), n)
    cuts = [0] + [i * n for i in split] + [len(prof) - 1]
    sec, v_of = [], {}
    for k, (a, b) in enumerate(zip(cuts, cuts[1:])):
        d = [0.0]
        for i in range(a, b):
            d.append(d[-1] + (prof[i + 1] - prof[i]).length)
            sec.append(k)
        for i, x in zip(range(a, b + 1), d):
            t = x / max(d[-1], 1e-9)
            v_of[k, i] = 1 - t if k in flip else t
    r_ = random.Random(seed)
    ph = [r_.uniform(0, 6.28) for _ in range(3)]
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new('UVMap')
    rings = []
    for p in prof:
        if p.x < 1e-5:
            rings.append([bm.verts.new((0, 0, p.y))])
            continue
        ring = []
        for s in range(seg):
            a = 2 * math.pi * s / seg
            r = p.x * (1 + wobble * (math.sin(2 * a + ph[0]) + 0.5 * math.sin(3 * a + ph[1])))
            ring.append(bm.verts.new((r * math.cos(a), r * math.sin(a), p.y)))
        rings.append(ring)
    for i in range(len(rings) - 1):
        a, b = rings[i], rings[i + 1]
        if len(a) == 1 and len(b) == 1:
            continue
        for s in range(seg):
            s2 = (s + 1) % seg
            if len(a) == 1:
                vs, us = (a[0], b[s2], b[s]), ((s + .5, i), (s + 1, i + 1), (s, i + 1))
            elif len(b) == 1:
                vs, us = (a[s], a[s2], b[0]), ((s, i), (s + 1, i), (s + .5, i + 1))
            else:
                vs, us = (a[s], a[s2], b[s2], b[s]), ((s, i), (s + 1, i), (s + 1, i + 1), (s, i + 1))
            f = bm.faces.new(vs)
            f.smooth, f.material_index = True, sec[i]
            for lp, (u, k) in zip(f.loops, us):
                lp[uv].uv = (u / seg, v_of[sec[i], k])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_from(bm, name)


# ---------------------------------------------------------------- 材质
class N:
    """写节点的小帮手。"""

    def __init__(self, mat):
        self.t = mat.node_tree
        self.n, self.l = self.t.nodes, self.t.links

    def add(self, kind, **kw):
        nd = self.n.new('ShaderNode' + kind)
        for k, v in kw.items():
            if k.startswith('i_'):
                self.set(nd, k[2:].replace('_', ' '), v)
            else:
                setattr(nd, k, v)
        return nd

    def set(self, nd, key, v):
        s = nd.inputs[int(key)] if str(key).isdigit() else nd.inputs[key]
        if isinstance(v, bpy.types.NodeSocket):
            self.l.new(v, s)
        else:
            s.default_value = v

    def math(self, op, a, b=0.0, clamp=False):
        nd = self.add('Math', operation=op, use_clamp=clamp)
        self.set(nd, 0, a)
        self.set(nd, 1, b)
        return nd.outputs[0]

    def ramp(self, fac, stops):
        nd = self.add('ValToRGB')
        self.set(nd, 'Fac', fac)
        cr = nd.color_ramp
        while len(cr.elements) < len(stops):
            cr.elements.new(0.5)
        for e, (p, c) in zip(cr.elements, stops):
            e.position = p
            e.color = (*c, 1) if len(c) == 3 else c
        return nd.outputs['Color']

    def mix(self, fac, a, b, mode='MIX'):
        nd = self.add('Mix', data_type='RGBA', blend_type=mode)
        self.set(nd, 0, fac)
        for i, v in ((6, a), (7, b)):
            if not isinstance(v, bpy.types.NodeSocket) and len(v) == 3:
                v = (*v, 1)
            self.set(nd, i, v)
        return nd.outputs[2]


def new_mat(name):
    m = bpy.data.materials.get(name)
    if m:
        m.node_tree.nodes.clear()
    else:
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        m.node_tree.nodes.clear()
    m.use_fake_user = False
    return m, N(m)


def img(path, data=False):
    im = bpy.data.images.load(path, check_existing=True)
    if data:
        im.colorspace_settings.name = 'Non-Color'
    return im


def pbr(name, tid, res='2k', size=2.0, sat=1.0, val=1.0, tint=None, rough=(0.0, 1.0), nor=1.0,
        stain=0.0, stain_scale=1.3, stain_col=(0.35, 0.27, 0.18), grime_z=None, rot=0.0):
    """实物贴图材质。size 是一张贴图对应的真实边长（米）。rough=(加, 乘)。
    stain 叠加大面积的不均匀旧痕；grime_z=(z0, z1) 让靠下的地方更脏。"""
    p = fetch_tex(tid, res)
    m, k = new_mat(name)
    out = k.add('OutputMaterial')
    b = k.add('BsdfPrincipled')
    k.l.new(b.outputs[0], out.inputs[0])
    co = k.add('TexCoord')
    mp = k.add('Mapping', i_Vector=co.outputs['UV'], i_Scale=(1 / size,) * 3, i_Rotation=(0, 0, rot))
    d = k.add('TexImage', image=img(p['diff']), i_Vector=mp.outputs[0])
    r = k.add('TexImage', image=img(p['rough'], True), i_Vector=mp.outputs[0])
    n = k.add('TexImage', image=img(p['nor'], True), i_Vector=mp.outputs[0])
    hs = k.add('HueSaturation', i_Saturation=sat, i_Value=val, i_Color=d.outputs[0])
    c = hs.outputs[0]
    if tint:
        c = k.mix(1.0, c, tint, 'MULTIPLY')
    rr = k.math('ADD', k.math('MULTIPLY', r.outputs[0], rough[1]), rough[0], clamp=True)
    if stain or grime_z:
        geo = k.add('NewGeometry')
        ns = k.add('TexNoise', i_Vector=geo.outputs['Position'], i_Scale=stain_scale, i_Detail=8.0,
                   i_Roughness=0.62, i_Distortion=0.6)
        f = k.ramp(ns.outputs[0], [(0.44, (0, 0, 0)), (0.72, (1, 1, 1))])
        f = k.math('MULTIPLY', f, stain)
        if grime_z:
            z = k.add('SeparateXYZ', i_Vector=geo.outputs['Position']).outputs[2]
            mr = k.add('MapRange', i_Value=z)
            k.set(mr, 1, grime_z[1])
            k.set(mr, 2, grime_z[0])
            g = k.math('MULTIPLY', mr.outputs[0], k.math('ADD', ns.outputs[0], 0.15))
            f = k.math('ADD', f, k.math('MULTIPLY', g, 0.6), clamp=True)
        c = k.mix(f, c, k.mix(1.0, c, stain_col, 'MULTIPLY'))
        rr = k.math('ADD', rr, k.math('MULTIPLY', f, 0.12), clamp=True)
    k.set(b, 'Base Color', c)
    k.set(b, 'Roughness', rr)
    k.set(b, 'Normal', k.add('NormalMap', i_Strength=nor, i_Color=n.outputs[0]).outputs[0])
    return m


def glass_mat(name, col, frosted=0.0):
    """旧彩色玻璃：阳光直接穿过（光斑清楚、没有焦散噪点），镜头看到的带一点漫透和波纹反光。"""
    m, k = new_mat(name)
    out = k.add('OutputMaterial')
    co = k.add('TexCoord')
    ns = k.add('TexNoise', i_Vector=co.outputs['UV'], i_Scale=22.0, i_Detail=2.0)
    bump = k.add('Bump', i_Strength=0.25, i_Distance=0.004, i_Height=ns.outputs[0])
    c = (*col, 1)
    n2 = k.add('TexNoise', i_Vector=co.outputs['UV'], i_Scale=3.5, i_Detail=5.0)
    c = k.mix(n2.outputs[0], tuple(x ** 1.25 * 0.85 for x in col), tuple(min(1, x * 1.15) for x in col))
    tr = k.add('BsdfTransparent', i_Color=c)
    tl = k.add('BsdfTranslucent', i_Color=tuple(x * (0.45 if frosted else 0.6) for x in col) + (1,))
    body = k.add('MixShader', i_0=0.28 + 0.5 * frosted)
    k.l.new(tr.outputs[0], body.inputs[1])
    k.l.new(tl.outputs[0], body.inputs[2])
    gl = k.add('BsdfGlossy', i_Roughness=0.06 + 0.25 * frosted, i_Normal=bump.outputs[0])
    fr = k.add('Fresnel', i_IOR=1.5, i_Normal=bump.outputs[0])
    lp = k.add('LightPath')
    fac = k.math('MULTIPLY', fr.outputs[0], k.math('SUBTRACT', 1.0, lp.outputs['Is Shadow Ray']))
    mx = k.add('MixShader', i_0=fac)
    k.l.new(body.outputs[0], mx.inputs[1])
    k.l.new(gl.outputs[0], mx.inputs[2])
    k.l.new(mx.outputs[0], out.inputs[0])
    return m


def simple(name, col, rough=0.5, metal=0.0, **kw):
    m, k = new_mat(name)
    out = k.add('OutputMaterial')
    b = k.add('BsdfPrincipled')
    k.set(b, 'Base Color', (*col, 1))
    k.set(b, 'Roughness', rough)
    k.set(b, 'Metallic', metal)
    for key, v in kw.items():
        k.set(b, key.replace('_', ' '), v)
    k.l.new(b.outputs[0], out.inputs[0])
    return m


def wood(name='TH_wood', val=0.42, sat=0.72, rough=(0.12, 0.8)):
    return pbr(name, 'dark_wood', '2k', size=1.1, sat=sat, val=val, rough=rough, nor=0.7,
               stain=0.35, stain_scale=5.0, stain_col=(0.45, 0.38, 0.32))


def porcelain(name, tex=None, white=(0.80, 0.81, 0.78), rough=0.07):
    """白瓷；tex 是青料浓度图。"""
    m, k = new_mat(name)
    out = k.add('OutputMaterial')
    b = k.add('BsdfPrincipled', i_Roughness=rough, i_IOR=1.52)
    k.l.new(b.outputs[0], out.inputs[0])
    co = k.add('TexCoord')
    ns = k.add('TexNoise', i_Vector=co.outputs['Object'], i_Scale=38.0, i_Detail=3.0)
    c = k.mix(ns.outputs[0], white, tuple(x * y for x, y in zip(white, (0.95, 0.965, 0.95))))
    if tex:
        t = k.add('TexImage', image=img(os.path.join(HERE, 'textures', tex), True), i_Vector=co.outputs['UV'])
        ink = k.ramp(t.outputs[0], [(0.0, (0.30, 0.40, 0.66)), (0.45, (0.06, 0.11, 0.36)), (1.0, (0.010, 0.022, 0.12))])
        c = k.mix(k.math('MULTIPLY', t.outputs[0], 1.9, clamp=True), c, ink)
    k.set(b, 'Base Color', c)
    k.set(b, 'Normal', k.add('Bump', i_Strength=0.12, i_Distance=0.0006, i_Height=ns.outputs[0]).outputs[0])
    return m


def fibre(name, dark, light, scale=(2.5, 220, 220), rough=0.5, bump=0.3):
    """竹篾、竹片：沿 UV 的 u 方向拉长的纤维。"""
    m, k = new_mat(name)
    out = k.add('OutputMaterial')
    b = k.add('BsdfPrincipled')
    k.l.new(b.outputs[0], out.inputs[0])
    co = k.add('TexCoord')
    mp = k.add('Mapping', i_Vector=co.outputs['UV'], i_Scale=scale)
    n1 = k.add('TexNoise', i_Vector=mp.outputs[0], i_Scale=4.0, i_Detail=6.0, i_Roughness=0.6)
    n2 = k.add('TexNoise', i_Vector=co.outputs['Object'], i_Scale=26.0, i_Detail=4.0)
    f = k.math('ADD', k.math('MULTIPLY', n1.outputs[0], 0.65), k.math('MULTIPLY', n2.outputs[0], 0.45))
    k.set(b, 'Base Color', k.ramp(f, [(0.36, dark), (0.70, light)]))
    k.set(b, 'Roughness', k.math('ADD', k.math('MULTIPLY', n2.outputs[0], 0.25), rough - 0.12))
    k.set(b, 'Normal', k.add('Bump', i_Strength=bump, i_Distance=0.0008, i_Height=n1.outputs[0]).outputs[0])
    return m


# ---------------------------------------------------------------- 阶段 1：素材
def stage_assets():
    """把模型放进隐藏的 TH_assets 集合。用 import_asset 导入过的会直接拿来用。"""
    col = bpy.data.collections.get('TH_assets') or fresh('TH_assets')
    for aid, res in MODELS.items():
        have = [o for o in bpy.data.objects if o.name.split('.')[0].startswith(aid)]
        if not have:
            with bpy.data.libraries.load(fetch_model(aid, res), link=False) as (src, dst):
                dst.objects = list(src.objects)
            have = [o for o in dst.objects if o and o.type == 'MESH']
        for o in have:
            for c in list(o.users_collection):
                c.objects.unlink(o)
            col.objects.link(o)
    slim_textures()
    lc = bpy.context.view_layer.layer_collection.children.get('TH_assets')
    if lc:
        lc.exclude = True
    print('assets:', [o.name for o in col.objects])


def slim_textures():
    """把模型自带的 EXR 法线和粗糙度换成 JPG，.blend 小一半，肉眼看不出差别。"""
    for aid, res in MODELS.items():
        d = _files(aid)
        for i in [i for i in bpy.data.images if i.name.startswith(aid) and i.filepath.lower().endswith('.exr')]:
            key = {'nor_gl': 'nor_gl', 'rough': 'Rough', 'metal': 'Metal'}.get(
                next((k for k in ('nor_gl', 'rough', 'metal') if k in i.name), ''))
            if not key:
                continue
            j = img(_get(d[key][res]['jpg']['url'], f'{CACHE}/{aid}/{res}/{key}.jpg'), True)
            name = i.name
            i.user_remap(j)
            bpy.data.images.remove(i)
            j.name = name


def place(col, src, name, loc, rot_z=0.0, scale=(1, 1, 1)):
    s = bpy.data.collections['TH_assets'].objects[src]
    o = s.copy()
    o.name = name
    o.location, o.rotation_euler = loc, (0, 0, math.radians(rot_z))
    o.scale = scale if hasattr(scale, '__len__') else (scale,) * 3
    col.objects.link(o)
    return o


# ---------------------------------------------------------------- 阶段 2：房间
def stage_room():
    random.seed(3)
    col = fresh('TH_room')
    plaster = pbr('TH_plaster', 'painted_plaster_wall', '2k', size=2.0, sat=0.9, val=1.02,
                  tint=(0.98, 0.93, 0.82), nor=1.0, stain=0.55, stain_scale=1.1,
                  stain_col=(0.80, 0.70, 0.54), grime_z=(0.8, 1.5))
    tile = pbr('TH_floor', 'dirty_tiles', '2k', size=2.26, sat=0.80, val=2.35, rough=(-0.16, 0.90),
               stain=0.35, stain_scale=1.7, stain_col=(0.55, 0.50, 0.46))
    planks = pbr('TH_ceiling', 'old_planks_02', '1k', size=2.0, sat=0.9, val=0.55)
    wd = wood()

    def slab(name, size, loc, mat):
        bm = bmesh.new()
        add_box(bm, size, loc, bevel=0, world_uv=True)
        return new_obj(col, name, mesh_from(bm, name), mats=[mat])

    lx, ly, cx, cy = X1 - X0, Y1 - Y0, (X0 + X1) / 2, (Y0 + Y1) / 2
    slab('floor', (lx + 2 * T, ly + 2 * T, 0.1), (cx, cy, -0.05), tile)
    slab('ceiling', (lx + 2 * T, ly + 2 * T, 0.05), (cx, cy, H + 0.025), planks)
    slab('wall_back', (lx + 2 * T, T, H), (cx, Y1 + T / 2, H / 2), plaster)
    slab('wall_right', (T, ly, H), (X1 + T / 2, cy, H / 2), plaster)
    slab('wall_front', (lx + 2 * T, T, H), (cx, Y0 - T / 2, H / 2), plaster)
    xw = X0 - T / 2
    slab('wall_win_low', (T, ly, WZ0), (xw, cy, WZ0 / 2), plaster)
    slab('wall_win_top', (T, ly, H - WZ1), (xw, cy, (H + WZ1) / 2), plaster)
    for i, (a, b) in enumerate(((Y0, WY0 + W2), (WY1 + W2, WY0), (WY1, Y1))):
        slab(f'wall_win_{i}', (T, b - a, WZ1 - WZ0), (xw, (a + b) / 2, (WZ0 + WZ1) / 2), plaster)

    # 木墙裙：地脚、上下横档、竖档、嵌板
    bm = bmesh.new()
    top = 0.84

    def dado(a0, a1, axis, face, sgn):
        L = a1 - a0
        n = max(1, round(L / 0.46))

        def bar(al, w, z, h, depth, lift=0.0, bevel=0.004):
            size = (depth, w, h) if axis == 'y' else (w, depth, h)
            off = face + sgn * (depth / 2 + lift)
            loc = (off, al, z) if axis == 'y' else (al, off, z)
            add_box(bm, size, loc, bevel=bevel)
        mid = (a0 + a1) / 2
        bar(mid, L, 0.07, 0.14, 0.034)
        bar(mid, L, 0.175, 0.09, 0.024)
        bar(mid, L, top - 0.055, 0.07, 0.024)
        bar(mid, L, top - 0.008, 0.028, 0.046, bevel=0.008)
        for i in range(n + 1):
            bar(a0 + L * i / n, 0.062, (0.2 + top - 0.06) / 2, top - 0.26, 0.022)
        for i in range(n):
            bar(a0 + L * (i + .5) / n, L / n - 0.02, (0.2 + top - 0.06) / 2, top - 0.22, 0.010)
    dado(Y0, Y1, 'y', X0, 1)
    dado(X0, X1, 'x', Y1, -1)
    smooth(new_obj(col, 'dado', mesh_from(bm, 'dado'), mats=[wd]))

    bm = bmesh.new()
    y = Y0 + 0.35
    while y < Y1:
        add_box(bm, (lx + 0.1, 0.11, 0.17), (cx, y, H - 0.085), bevel=0.008)
        y += 0.78
    smooth(new_obj(col, 'beams', mesh_from(bm, 'beams'), mats=[wood('TH_beam', val=0.34, sat=0.6, rough=(0.25, 0.8))]))


# ---------------------------------------------------------------- 阶段 3：满洲窗
GLASS = {'red': (0.62, 0.030, 0.022), 'amber': (0.93, 0.50, 0.055), 'green': (0.09, 0.42, 0.16),
         'blue': (0.035, 0.15, 0.55), 'clear': (0.86, 0.90, 0.84), 'violet': (0.30, 0.08, 0.36)}


def stage_window():
    col = fresh('TH_window')
    make_window(col, 0.0, (1, 0), 11)
    make_window(col, W2, (2, 0), 12)


def make_window(col, dy, opened, seed):
    """一扇 3x3 的满洲窗。opened 是推开的那一扇（列, 行）。"""
    random.seed(seed)
    wd = wood('TH_window_wood', val=0.36, sat=0.75, rough=(0.08, 0.75))
    names = list(GLASS)
    gm = [glass_mat('TH_glass_' + n, GLASS[n], 1.0 if n == 'clear' else 0.0) for n in names]
    fr, mu, xf = 0.052, 0.046, X0 - 0.10
    s = (WY1 - WY0 - 2 * fr - 2 * mu) / 3
    bw, bg = bmesh.new(), bmesh.new()
    uvl = bg.loops.layers.uv.new('UVMap')

    def bar(size, loc, rot=(0, 0, 0), bevel=0.003):
        add_box(bw, size, loc, bevel=bevel, rot=rot)
    ym, zm, wy, wz = (WY0 + WY1) / 2, (WZ0 + WZ1) / 2, WY1 - WY0, WZ1 - WZ0
    # 外框、中竖档、窗台板、贴脸
    for y in (WY0 + fr / 2, WY1 - fr / 2):
        bar((0.12, fr, wz), (xf, y, zm), bevel=0.005)
    for z in (WZ0 + fr / 2, WZ1 - fr / 2):
        bar((0.12, wy, fr), (xf, ym, z), bevel=0.005)
    for i in (1, 2):
        bar((0.10, mu, wz - 2 * fr), (xf, WY0 + fr + i * s + (i - .5) * mu, zm), bevel=0.004)
    bar((0.20, wy + 0.18, 0.034), (X0 - 0.03, ym, WZ0 - 0.010), bevel=0.008)
    for y in (WY0 - 0.035, WY1 + 0.035):
        bar((0.022, 0.085, wz + 0.17), (X0 + 0.010, y, zm + 0.02), bevel=0.006)
    bar((0.026, wy + 0.24, 0.095), (X0 + 0.012, ym, WZ1 + 0.045), bevel=0.007)

    def pane(pts, x, c):
        f = bg.faces.new([bg.verts.new((x, p[0], p[1])) for p in pts])
        f.material_index = names.index(c)
        for lp in f.loops:
            lp[uvl].uv = (lp.vert.co.y + x * 7, lp.vert.co.z)

    def sash(cy, cz, x, scheme):
        c_corner, c_side, c_tri = scheme
        e, b, a = 0.034, 0.015, 0.098
        h = s / 2 - 0.002
        for sg in (-1, 1):
            bar((0.034, e, 2 * h), (x, cy + sg * (h - e / 2), cz))
            bar((0.034, 2 * h - 2 * e, e), (x, cy, cz + sg * (h - e / 2)))
        i1 = h - e            # 框内边
        r = i1 - a - b / 2    # 井字格中线
        for sg in (-1, 1):
            bar((0.020, b, 2 * i1), (x, cy + sg * r, cz), bevel=0.002)
            bar((0.021, 2 * i1, b), (x, cy, cz + sg * r), bevel=0.002)
        q = r - b / 2         # 中心方格半边长
        L = q * math.sqrt(2)
        for sy, sz in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
            bar((0.017, L, b * 0.8), (x, cy + sy * q / 2, cz + sz * q / 2),
                rot=(math.radians(-45 * sy * sz), 0, 0), bevel=0.0018)
        ro = r + b / 2
        for sy in (-1, 1):
            for sz in (-1, 1):
                pane([(cy + sy * ro, cz + sz * ro), (cy + sy * i1, cz + sz * ro),
                      (cy + sy * i1, cz + sz * i1), (cy + sy * ro, cz + sz * i1)], x, c_corner)
                pane([(cy + sy * q, cz), (cy + sy * q, cz + sz * q), (cy, cz + sz * q)], x, c_tri)
            pane([(cy + sy * ro, cz - q), (cy + sy * i1, cz - q), (cy + sy * i1, cz + q), (cy + sy * ro, cz + q)],
                 x, c_side)
            pane([(cy - q, cz + sy * ro), (cy + q, cz + sy * ro), (cy + q, cz + sy * i1), (cy - q, cz + sy * i1)],
                 x, c_side)
        pane([(cy + q, cz), (cy, cz + q), (cy - q, cz), (cy, cz - q)], x, 'clear')
    A, B = ('red', 'amber', 'green'), ('blue', 'green', 'amber')
    for i in range(3):
        cy = WY0 + fr + s / 2 + i * (s + mu)
        for j in range(3):
            cz = WZ0 + fr + s / 2 + j * (wz - 2 * fr - s) / 2
            x = xf + (0.026 if j % 2 else -0.012)
            if (i, j) == opened:      # 这扇往上推开了，叠在上一扇后面
                cz = cz + s * 0.90
            sash(cy, cz, x, A if (i + j) % 2 == 0 else B)
    smooth(new_obj(col, 'window_wood', mesh_from(bw, 'window_wood'), (0, dy, 0), mats=[wd]))
    new_obj(col, 'window_glass', mesh_from(bg, 'window_glass'), (0, dy, 0), mats=gm)


# ---------------------------------------------------------------- 阶段 4：家具
def stage_furniture():
    col = fresh('TH_furniture')
    place(col, 'chinese_tea_table', 'table', (TX, TY, 0), 1.5, (1.19, 1.19, 1.5))
    place(col, 'chinese_armchair', 'chair_far', (TX - 0.02, TY + 0.86, 0), -5, 0.72)
    place(col, 'chinese_armchair', 'chair_side', (TX + 0.97, TY - 0.05, 0), -90 + 21, 0.72)
    place(col, 'chinese_console_table', 'console', (0.72, Y1 - 0.24, 0), 0, (0.95, 1.05, 1.27))
    for n in 'ab':
        place(col, 'chinese_screen_panels_' + n, 'screen_' + n, (2.04, 1.20, 0), -30, 1.12)
    lz = H - 0.62
    place(col, 'chinese_chandelier', 'lantern', (TX + 0.12, TY + 0.05, lz), 12, 0.56)
    rod = lathe('rod', [(0.004, 0), (0.004, H - lz)], sharp=(0, 1), seg=16, n=1)
    new_obj(col, 'lantern_rod', rod, (TX + 0.12, TY + 0.05, lz), mats=[simple('TH_iron', (0.02, 0.018, 0.016), 0.45, 0.8)])


# ---------------------------------------------------------------- 阶段 5：桌上的东西
def on_table(x, y, name='table'):
    """桌面（或条案面）在 (x, y) 处的真实高度。条案两端是翘起的，不能直接用最高点。"""
    bpy.context.view_layer.update()
    t = bpy.data.objects[name]
    inv = t.matrix_world.inverted()
    ok, hit, *_ = t.ray_cast(inv @ Vector((x, y, 1.5)), (inv.to_3x3() @ Vector((0, 0, -1))).normalized())
    return (t.matrix_world @ hit).z if ok else TZ


BOWL = [(0, .0040), (.0160, .0040), (.0168, .0002), (.0196, .0), (.0207, .0012), (.0206, .0058), (.0250, .0088),
        (.0350, .0172), (.0424, .0290), (.0474, .0420), (.0522, .0535), (.0517, .0542), (.0508, .0535),
        (.0460, .0425), (.0408, .0300), (.0336, .0190), (.0236, .0115), (.0120, .0092), (0, .0088)]
LID = [(0, .0150), (.0200, .0140), (.0330, .0103), (.0420, .0048), (.0452, .0008), (.0462, .0), (.0474, .0010),
       (.0440, .0068), (.0340, .0130), (.0220, .0170), (.0125, .0187), (.0112, .0200), (.0122, .0268), (.0116, .0282),
       (.0104, .0284), (.0094, .0262), (.0080, .0212), (0, .0206)]
SAUCER = [(0, .0022), (.0225, .0022), (.0235, .0), (.0262, .0), (.0275, .0028), (.0400, .0060), (.0520, .0118),
          (.0588, .0172), (.0590, .0180), (.0580, .0180), (.0510, .0138), (.0395, .0084), (.0262, .0056),
          (.0244, .0070), (.0228, .0056), (0, .0050)]
CUP = [(0, .0030), (.0118, .0030), (.0124, .0), (.0146, .0), (.0152, .0030), (.0215, .0105), (.0268, .0220),
       (.0304, .0338), (.0301, .0344), (.0295, .0338), (.0256, .0222), (.0202, .0122), (.0120, .0064), (0, .0056)]
PLATE = [(0, .0040), (.0560, .0040), (.0570, .0), (.0615, .0), (.0630, .0050), (.0850, .0110), (.1060, .0235),
         (.1190, .0355), (.1192, .0365), (.1178, .0366), (.1040, .0265), (.0830, .0148), (.0560, .0098), (0, .0088)]


def tea_mat():
    """茶汤：中间深、贴近碗壁浅，表面光滑。"""
    m, k = new_mat('TH_tea')
    out = k.add('OutputMaterial')
    b = k.add('BsdfPrincipled', i_Roughness=0.015, i_IOR=1.33)
    k.l.new(b.outputs[0], out.inputs[0])
    co = k.add('TexCoord')
    r = k.add('VectorMath', operation='LENGTH')
    k.set(r, 0, co.outputs['Generated'])
    ce = k.add('VectorMath', operation='SUBTRACT')
    k.set(ce, 0, co.outputs['Generated'])
    k.set(ce, 1, (0.5, 0.5, 0.0))
    xy = k.add('VectorMath', operation='MULTIPLY')
    k.set(xy, 0, ce.outputs[0])
    k.set(xy, 1, (2.0, 2.0, 0.0))
    k.set(r, 0, xy.outputs[0])
    k.set(b, 'Base Color', k.ramp(r.outputs['Value'], [(0.0, (0.20, 0.045, 0.004)), (0.72, (0.33, 0.090, 0.008)),
                                                       (0.95, (0.62, 0.27, 0.045)), (1.0, (0.72, 0.45, 0.16))]))
    ns = k.add('TexNoise', i_Vector=co.outputs['Object'], i_Scale=30.0)
    k.set(b, 'Normal', k.add('Bump', i_Strength=0.02, i_Distance=0.001, i_Height=ns.outputs[0]).outputs[0])
    return m


def group(col, name, loc, rot_z=0.0):
    e = bpy.data.objects.new(name, None)
    e.empty_display_size = 0.05
    e.location, e.rotation_euler = loc, (0, 0, math.radians(rot_z))
    col.objects.link(e)
    return e


def gaiwan(col, name, x, y, rot, lid='ajar', tea=True):
    """盖碗：托、碗、盖三件。lid：ajar 斜搭在碗上 / shut 盖好。"""
    white, pb, pl, ps = porcelain('TH_white'), porcelain('TH_qh_bowl', 'qinghua_bowl.png'), \
        porcelain('TH_qh_lid', 'qinghua_lid.png'), porcelain('TH_qh_plate', 'qinghua_plate.png')
    g = group(col, name, (x, y, on_table(x, y)), rot)
    parts = [new_obj(col, name + '_saucer', lathe('saucer', SAUCER, seg=160, split=(8,), flip=(1,)), mats=[white, ps]),
             new_obj(col, name + '_bowl', lathe('bowl', BOWL, seg=192, split=(4, 11)), (0, 0, .0052), mats=[white, pb, white])]
    if tea:
        parts.append(new_obj(col, name + '_tea', lathe('tea', [(0, .0), (.030, .0), (.0432, .00005), (.0452, .0007)], seg=128),
                             (0, 0, .0052 + .0400), mats=[tea_mat()]))
    lo = new_obj(col, name + '_lid', lathe('lid', LID, seg=192, split=(5,)), mats=[white, pl])
    if lid == 'shut':
        lo.location = (0, 0, .0052 + .0482)
    else:
        lo.location, lo.rotation_euler = (.0150, .0, .0600), (0, math.radians(-13), 0)
    for o in parts + [lo]:
        o.parent = g
    return g


def ribbon(bm, pts, width, thick, side, mat=0):
    """一条有厚度的篾片。side 是宽度方向（单位向量或函数）。"""
    uv = bm.loops.layers.uv.verify()
    off, L, prev = random.uniform(0, 9), 0.0, None
    for i, p in enumerate(pts):
        p = Vector(p)
        d = Vector(pts[min(i + 1, len(pts) - 1)]) - Vector(pts[max(i - 1, 0)])
        s = Vector(side(p) if callable(side) else side)
        n = d.cross(s).normalized()
        w, h = s * width / 2, n * thick / 2
        ring = [bm.verts.new(p + q) for q in (w + h, w * .86 + h * 1.5, -w * .86 + h * 1.5, -w + h, -w - h, w - h)]
        if prev:
            L0, L = L, L + (p - prev[1]).length
            for a in range(6):
                b = (a + 1) % 6
                f = bm.faces.new((prev[0][a], ring[a], ring[b], prev[0][b]))
                f.smooth, f.material_index = True, mat
                for lp, c in zip(f.loops, ((L0, a), (L, a), (L, b if b else 6), (L0, b if b else 6))):
                    lp[uv].uv = (c[0] + off, c[1] * width / 5 + off)
        else:
            bm.faces.new(ring).material_index = mat
        prev = (ring, p)
    bm.faces.new(prev[0][::-1]).material_index = mat


def steamer(col, name, x, y, rot, tiers=2, R=.088):
    """小蒸笼：每层是一圈竹片加上下箍，最上面是编织的盖。"""
    random.seed(21)
    side = fibre('TH_bamboo', (0.30, 0.165, 0.060), (0.64, 0.42, 0.19), rough=0.52)
    weave = fibre('TH_bamboo_weave', (0.36, 0.21, 0.080), (0.72, 0.50, 0.25), rough=0.48)
    g = group(col, name, (x, y, on_table(x, y)), rot)
    bm = bmesh.new()

    def hoop(r, z, h, t, a0=0.0, over=0.35, mat=0):
        """竹片围成的圈，两头搭接一段。"""
        n, tot = 150, 2 * math.pi + over
        pts = [((r + t * 1.02 * min(1, i / n * tot / over) * (0 if i / n * tot < 2 * math.pi - .2 else
                min(1, (i / n * tot - 2 * math.pi + .2) / .2))) * math.cos(a0 + tot * i / n),
                (r + t * 1.02 * (0 if i / n * tot < 2 * math.pi - .2 else
                 min(1, (i / n * tot - 2 * math.pi + .2) / .2))) * math.sin(a0 + tot * i / n), z) for i in range(n + 1)]
        ribbon(bm, pts, h, t, (0, 0, 1), mat)
    z = 0.0
    for k in range(tiers):
        a = random.uniform(0, 6)
        hoop(R, z + .0255, .051, .0030, a)
        hoop(R + .0036, z + .0085, .0165, .0022, a + 1.3)
        hoop(R + .0036, z + .0425, .0120, .0022, a + 2.9)
        hoop(R - .0042, z + .0360, .0420, .0022, a + 4.0)
        z += .0515
    # 盖：一圈边 + 上下交错的篾片
    hoop(R + .0008, z + .0105, .0205, .0030, 2.0)
    hoop(R + .0044, z + .0155, .0095, .0022, 0.4)
    hoop(R - .0040, z + .0130, .0190, .0022, 5.0)
    rr, pitch = R - .0030, .0066
    m = int(rr / pitch)
    dome = lambda u, v: z + .0185 + .0115 * (1 - (u * u + v * v) / (rr * rr))
    for axis in (0, 1):
        for i in range(-m, m + 1):
            c = i * pitch
            half = math.sqrt(max(rr * rr - c * c, 0))
            if half < .008:
                continue
            pts, N_ = [], max(8, int(2 * half / pitch * 4))
            for j in range(N_ + 1):
                t = -half + 2 * half * j / N_
                wav = math.cos(math.pi * t / pitch) * (1 if (i + axis) % 2 == 0 else -1)
                u, v = (t, c) if axis == 0 else (c, t)
                pts.append((u, v, dome(u, v) + .00058 * wav))
            ribbon(bm, pts, pitch * .90, .00075, (0, 1, 0) if axis == 0 else (1, 0, 0), 1)
    # 盖顶两道压条
    for a in (0.5, 0.5 + math.pi / 2):
        pts = []
        for j in range(25):
            t = -rr + 2 * rr * j / 24
            pts.append((t * math.cos(a), t * math.sin(a), dome(t * math.cos(a), t * math.sin(a)) + .0022))
        ribbon(bm, pts, .0095, .0018, (-math.sin(a), math.cos(a), 0), 0)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = new_obj(col, name + '_body', mesh_from(bm, name), mats=[side, weave])
    o.parent = g
    return g


def lychee_src():
    return bpy.data.collections['TH_assets'].objects['food_lychee_01']


def drop_lychees(col, plate, n=11, k=10.0):
    """放大 k 倍做刚体模拟（小东西直接模拟不稳），再缩回来摆到碟子里。
    结果存在 lychee_poses.json，删掉它就会重新模拟。"""
    f = os.path.join(HERE, 'lychee_poses.json')
    if not os.path.exists(f):
        json.dump(simulate_lychees(n, k), open(f, 'w'))
    for i, (loc, q, s) in enumerate(json.load(open(f))):
        o = bpy.data.objects.new(f'lychee_{i}', lychee_src().data)
        col.objects.link(o)
        o.rotation_mode = 'QUATERNION'
        o.location, o.rotation_quaternion, o.scale = loc, q, s
        o.parent = plate


def simulate_lychees(n, k):
    sc, rnd = bpy.context.scene, random.Random(8)
    if sc.rigidbody_world:
        bpy.ops.rigidbody.world_remove()
    bpy.ops.rigidbody.world_add()
    tmp = bpy.data.collections.new('TH_sim')
    sc.collection.children.link(tmp)
    rw = sc.rigidbody_world
    rw.collection = bpy.data.collections.new('TH_rb')
    rw.substeps_per_frame, rw.solver_iterations = 20, 30
    rw.point_cache.frame_end = 160
    me = lathe('sim_plate', PLATE, seg=64, n=3)
    p = new_obj(tmp, 'sim_plate', me)
    p.scale = (k,) * 3
    rw.collection.objects.link(p)
    p.rigid_body.type, p.rigid_body.collision_shape, p.rigid_body.friction = 'PASSIVE', 'MESH', 0.7
    p.rigid_body.use_margin, p.rigid_body.collision_margin = True, 0.004
    items = []
    for i in range(n):
        o = bpy.data.objects.new(f'sim_{i}', lychee_src().data)
        a, r = i * 2.4, (0.0 if i == 0 else 0.030 + 0.012 * (i % 3)) * (0.55 if i > 7 else 1)
        o.location = Vector((r * math.cos(a), r * math.sin(a), 0.03 + 0.030 * i)) * k
        o.rotation_euler = [rnd.uniform(0, 6.28) for _ in range(3)]
        o.scale = (k * rnd.uniform(.78, .90),) * 3
        tmp.objects.link(o)
        rw.collection.objects.link(o)
        b = o.rigid_body
        b.type, b.collision_shape, b.mass, b.friction, b.restitution = 'ACTIVE', 'CONVEX_HULL', 0.4, 0.8, 0.02
        b.linear_damping, b.angular_damping = 0.15, 0.6
        b.use_margin, b.collision_margin = True, 0.002
        items.append(o)
    for f in range(1, 161):
        sc.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    poses = [o.evaluated_get(dg).matrix_world.copy() for o in items]
    bpy.ops.rigidbody.world_remove()
    for o in items + [p]:
        bpy.data.objects.remove(o)
    bpy.data.collections.remove(tmp)
    sc.frame_set(1)
    out = []
    for M in poses:
        loc, q, s = M.decompose()
        if math.hypot(loc.x, loc.y) / k < .125 and loc.z > 0:      # 掉到碟子外面的不要
            out.append([[round(v, 5) for v in t] for t in (loc / k, q, s / k)])
    return out


def shell(col, name, x, y, z, rot, cut, seed, scale=0.85):
    """从荔枝模型上撕下来的一块壳：按带噪声的高度截断，再加厚度和浅色内壁。"""
    from mathutils import noise as mn
    bm = bmesh.new()
    bm.from_mesh(lychee_src().data)
    bad = [v for v in bm.verts
           if v.co.z > cut + .0035 * mn.noise(Vector((math.atan2(v.co.y, v.co.x) * 1.6, seed, 0)))
           + .0012 * mn.noise(Vector((math.atan2(v.co.y, v.co.x) * 7, seed, 3)))]
    bmesh.ops.delete(bm, geom=bad, context='VERTS')
    me = mesh_from(bm, name)
    o = new_obj(col, name, me, (x, y, z), rot)
    o.scale = (scale,) * 3
    src = lychee_src().data.materials[0]
    me.materials.clear()
    me.materials.append(src)
    me.materials.append(simple('TH_shell_in', (0.62, 0.40, 0.30), 0.42))
    s = o.modifiers.new('thick', 'SOLIDIFY')
    s.thickness, s.offset, s.material_offset, s.material_offset_rim = .0011, -1, 1, 1
    return o


def peeled(col, x, y, z, rot):
    """剥开一半的荔枝：下半截壳里坐着果肉。"""
    g = group(col, 'peeled', (x, y, z))
    g.rotation_euler = rot
    sh = shell(col, 'peeled_shell', 0, 0, 0, (0, 0, 0), .022, 4.0, 0.90)
    m, k = new_mat('TH_flesh')
    out = k.add('OutputMaterial')
    b = k.add('BsdfPrincipled', i_Roughness=0.13, i_IOR=1.40)
    k.l.new(b.outputs[0], out.inputs[0])
    # 正对镜头的地方透出里面的核，偏灰褐；边缘更白更亮
    lw = k.add('LayerWeight', i_Blend=0.42)
    k.set(b, 'Base Color', k.ramp(lw.outputs['Facing'], [(0.0, (0.40, 0.33, 0.27)), (0.30, (0.60, 0.56, 0.49)),
                                                         (0.75, (0.80, 0.78, 0.72))]))
    k.set(b, 'Coat Weight', 0.6)
    k.set(b, 'Coat Roughness', 0.04)
    k.set(b, 'Subsurface Weight', 1.0)
    k.set(b, 'Subsurface Radius', (0.9, 0.8, 0.65))
    k.set(b, 'Subsurface Scale', 0.011)
    co = k.add('TexCoord')
    mp = k.add('Mapping', i_Vector=co.outputs['Object'], i_Scale=(130, 130, 34))
    ns = k.add('TexNoise', i_Vector=mp.outputs[0], i_Scale=1.5, i_Detail=3.0)
    k.set(b, 'Normal', k.add('Bump', i_Strength=0.45, i_Distance=0.0016, i_Height=ns.outputs[0]).outputs[0])
    flesh = lathe('flesh', [(0, 0), (.0085, .0022), (.0142, .0085), (.0160, .0165), (.0152, .0240), (.0112, .0300),
                            (.0058, .0322), (.0026, .0316), (0, .0300)], seg=64, wobble=.022, seed=5)
    fo = new_obj(col, 'peeled_flesh', flesh, (-.0013, -.0018, .0042), mats=[m])
    fo.scale = (.84, .84, .93)
    for o in (sh, fo):
        o.parent = g
    return g


def redden_lychee():
    """原贴图偏粉灰，调成刚摘下来的暗红。"""
    t = lychee_src().data.materials[0].node_tree
    b = next(n for n in t.nodes if n.type == 'BSDF_PRINCIPLED')
    h = t.nodes.get('TH_hsv')
    old = h.inputs['Color'].links[0].from_socket if h else b.inputs['Base Color'].links[0].from_socket
    if not h:
        h = t.nodes.new('ShaderNodeHueSaturation')
        h.name = 'TH_hsv'
    h.inputs['Hue'].default_value, h.inputs['Saturation'].default_value, h.inputs['Value'].default_value = .503, 1.16, .66
    t.links.new(old, h.inputs['Color'])
    t.links.new(h.outputs[0], b.inputs['Base Color'])


def wet(col, name, x, y, rings, seed):
    """桌上的水迹：杯底印出的半圈水渍（rings 是内外半径），或者几滴水（rings 为 None）。"""
    m, k = new_mat('TH_wet_ring' if rings else 'TH_wet_drop')
    out = k.add('OutputMaterial')
    co = k.add('TexCoord')
    tr = k.add('BsdfTransparent', i_Color=(.62, .56, .50, 1) if rings else (.93, .91, .88, 1))   # 打湿的木头颜色变深
    gl = k.add('BsdfGlossy', i_Roughness=0.03)
    fr = k.add('Fresnel', i_IOR=1.33)
    body = k.add('MixShader', i_0=fr.outputs[0])
    k.l.new(tr.outputs[0], body.inputs[1])
    k.l.new(gl.outputs[0], body.inputs[2])
    last = body
    if rings:
        ns = k.add('TexNoise', i_Vector=co.outputs['Object'], i_Scale=95.0, i_Detail=3.0)
        last = k.add('MixShader', i_0=k.ramp(ns.outputs[0], [(0.47, (0, 0, 0)), (0.53, (1, 1, 1))]))
        k.l.new(k.add('BsdfTransparent').outputs[0], last.inputs[1])
        k.l.new(body.outputs[0], last.inputs[2])
    k.l.new(last.outputs[0], out.inputs[0])
    if rings:
        a, b = rings
        me = lathe(name, [(a, 0), ((a * 2 + b) / 3, .00035), ((a + 2 * b) / 3, .00035), (b, 0)], seg=96, wobble=.012, seed=seed)
        new_obj(col, name, me, (x, y, on_table(x, y) + .0001), mats=[m])
        return
    rnd = random.Random(seed)
    for i in range(6):
        R = rnd.uniform(.0014, .0042)
        px, py = x + rnd.uniform(-.045, .045), y + rnd.uniform(-.030, .030)
        me = lathe(name, [(R, 0), (R * .93, R * .16), (R * .6, R * .30), (0, R * .36)], seg=40, wobble=.09, seed=seed + i)
        new_obj(col, name, me, (px, py, on_table(px, py) + .0001), mats=[m]).visible_shadow = False


def stage_table():
    col = fresh('TH_table')
    redden_lychee()
    ps, white = porcelain('TH_qh_plate', 'qinghua_plate.png'), porcelain('TH_white')
    gaiwan(col, 'gaiwan_a', TX + .15, TY - .17, 65)
    gaiwan(col, 'gaiwan_b', TX + .25, TY + .27, 200, lid='shut', tea=False)
    x, y = TX - .09, TY - .05
    g = group(col, 'plate', (x, y, on_table(x, y)))
    p = new_obj(col, 'plate_body', lathe('plate', PLATE, seg=192, split=(8,), flip=(1,)), mats=[white, ps])
    p.parent = g
    drop_lychees(col, g)
    steamer(col, 'steamer', TX - .03, TY + .21, 25)
    x, y = TX + .30, TY + .00
    c = new_obj(col, 'cup', lathe('cup', CUP, seg=128, split=(4, 9)), (x, y, on_table(x, y)),
                mats=[white, porcelain('TH_qh_bowl', 'qinghua_bowl.png'), white])
    t = new_obj(col, 'cup_tea', lathe('cup_tea', [(0, 0), (.018, 0), (.0262, .00005), (.0274, .0006)], seg=96),
                (x, y, c.location.z + .0262), mats=[tea_mat()])
    wet(col, 'wet_ring', TX + .255, TY - .125, (.0118, .0152), 4)
    wet(col, 'wet_drop', TX + .225, TY - .215, None, 7)
    x, y = TX + .035, TY - .245
    o = place(col, 'food_lychee_01', 'lychee_loose_a', (x, y, on_table(x, y) + .0150), 40, .86)
    o.rotation_euler = (math.radians(82), math.radians(10), math.radians(40))
    x, y = TX + .085, TY - .285
    peeled(col, x, y, on_table(x, y) + .0010, (math.radians(-20), math.radians(12), 0.6))
    x, y = TX + .145, TY - .300
    shell(col, 'shell_a', x, y, on_table(x, y) + .0067, (math.radians(-62), math.radians(20), 1.9), .017, 9.0)
    x, y = TX - .015, TY - .275
    shell(col, 'shell_b', x, y, on_table(x, y) + .0012, (math.radians(8), math.radians(-6), 0.2), .012, 2.0)


# ---------------------------------------------------------------- 阶段 6：墙上和条案上的陈设
def stage_dressing():
    col = fresh('TH_dressing')
    # 挂轴：微微起伏的绢纸，上下有轴
    w, h, cx, cz = .56, 1.344, TX + .10, 1.80
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new('UVMap')
    nx, nz = 12, 40
    vs = [[bm.verts.new((w * (i / nx - .5), .004 * math.sin(j / nz * 9 + i / nx * 2) * (1 - j / nz) + .003 * math.cos(i / nx * 6.28) * (1 - j / nz),
                         h * (j / nz - .5))) for i in range(nx + 1)] for j in range(nz + 1)]
    for j in range(nz):
        for i in range(nx):
            f = bm.faces.new((vs[j][i], vs[j][i + 1], vs[j + 1][i + 1], vs[j + 1][i]))
            f.smooth = True
            for lp, (a, b) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))):
                lp[uv].uv = (a / nx, b / nz)
    m, k = new_mat('TH_scroll')
    out = k.add('OutputMaterial')
    b = k.add('BsdfPrincipled', i_Roughness=0.85)
    k.l.new(b.outputs[0], out.inputs[0])
    t = k.add('TexImage', image=img(os.path.join(HERE, 'textures', 'scroll_tea.jpg')))
    k.set(b, 'Base Color', t.outputs[0])
    k.set(b, 'Normal', k.add('Bump', i_Strength=0.15, i_Distance=0.0008, i_Height=t.outputs[0]).outputs[0])
    y = Y1 - .022
    new_obj(col, 'scroll', mesh_from(bm, 'scroll'), (cx, y, cz), mats=[m]).modifiers.new('t', 'SOLIDIFY').thickness = .0012
    wd = wood('TH_window_wood', val=0.36, sat=0.75, rough=(0.08, 0.75))
    for z, r, ex in ((cz - h / 2, .0125, .035), (cz + h / 2, .008, .004)):
        L = w / 2 + ex
        rod = lathe('rod', [(0, -L), (r * 1.15, -L), (r * 1.15, -L + ex), (r, -L + ex + .001), (r, L - ex - .001),
                            (r * 1.15, L - ex), (r * 1.15, L), (0, L)], sharp=range(8), seg=32, n=1)
        new_obj(col, 'scroll_rod', rod, (cx, y, z), (0, math.radians(90), 0), mats=[wd])
    # 条案上：花瓶、盆栽
    vase = [(0, .004), (.034, .004), (.036, 0), (.041, 0), (.043, .004), (.052, .040), (.072, .100), (.081, .150),
            (.074, .195), (.050, .232), (.030, .255), (.0265, .285), (.032, .312), (.044, .326), (.0435, .329), (.040, .327),
            (.029, .311), (.023, .285), (.026, .256), (0, .200)]
    new_obj(col, 'vase', lathe('vase', vase, seg=160, split=(4, 13)), (0.22, Y1 - .25, on_table(0.22, Y1 - .25, 'console')),
            mats=[porcelain('TH_white'), porcelain('TH_qh_bowl', 'qinghua_bowl.png'), porcelain('TH_white')])
    pot = [(0, .006), (.070, .006), (.074, 0), (.084, 0), (.088, .008), (.104, .070), (.120, .150), (.131, .158), (.133, .172),
           (.128, .178), (.118, .176), (.114, .168), (.110, .150), (0, .146)]
    px, py = 1.12, Y1 - .25
    ct = on_table(px, py, 'console')
    new_obj(col, 'pot', lathe('pot', pot, seg=128, split=(4, 11)), (px, py, ct),
            mats=[porcelain('TH_celadon', None, (0.125, 0.175, 0.130), 0.14)] * 2 + [simple('TH_soil', (0.030, 0.020, 0.013), 0.95)])
    place(col, 'calathea_orbifolia_01_a', 'plant', (px, py, ct + .145), 60, 1.0)


# ---------------------------------------------------------------- 阶段 7：灯光
def stage_light(sun=6.0, sky=3.4, fill=150.0, rot=None):
    col = fresh('TH_light')
    d = bpy.data.lights.new('sun', 'SUN')
    d.energy, d.angle, d.color = sun, math.radians(0.6), (1.0, 0.80, 0.56)
    o = bpy.data.objects.new('sun', d)
    el, az = math.radians(SUN_EL), math.radians(SUN_AZ)
    v = Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), -math.sin(el)))
    o.rotation_euler = v.to_track_quat('-Z', 'Y').to_euler()
    o.location = Vector((X0, TY, 1.7)) - v * 4
    col.objects.link(o)

    def area(name, loc, target, sx, sy, e, c):
        a = bpy.data.lights.new(name, 'AREA')
        a.shape, a.size, a.size_y, a.energy, a.color = 'RECTANGLE', sx, sy, e, c
        ob = bpy.data.objects.new(name, a)
        ob.location = loc
        ob.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        ob.visible_camera = ob.visible_glossy = False
        col.objects.link(ob)
        return a
    # 镜头背后「另一排窗」的弱光，避免暗部死黑
    area('fill_back', (1.6, Y0 + 0.1, 1.9), (-0.6, 1.2, 1.0), 2.6, 1.6, fill, (0.80, 0.89, 1.0))
    # 窗口的光线入口，只帮助采样，不发光
    for dy in (0, W2):
        ym, zm = (WY0 + WY1) / 2 + dy, (WZ0 + WZ1) / 2
        area('portal', (X0 - T - 0.02, ym, zm), (0, ym, zm), WY1 - WY0, WZ1 - WZ0, 1.0, (1, 1, 1)).cycles.is_portal = True

    w = bpy.data.worlds.get('TH_world') or bpy.data.worlds.new('TH_world')
    w.use_nodes = True
    w.node_tree.nodes.clear()
    bpy.context.scene.world = w
    k = N(w)
    im = img(fetch_hdri())
    co = k.add('TexCoord')
    mp = k.add('Mapping', i_Vector=co.outputs['Generated'],
               i_Rotation=(0, 0, math.radians(HDRI_ROT if rot is None else rot)))
    e = k.add('TexEnvironment', image=im, i_Vector=mp.outputs[0])
    # 环境图自带的太阳会和我们的太阳打架，把它压掉
    mn = k.add('VectorMath', operation='MINIMUM')
    k.set(mn, 0, e.outputs[0])
    k.set(mn, 1, (6.0, 6.0, 6.0))
    bg = k.add('Background', i_Strength=sky)
    k.l.new(mn.outputs[0], bg.inputs[0])
    out = k.add('OutputWorld')
    k.l.new(bg.outputs[0], out.inputs[0])


HDRI_ROT = -40.0


# ---------------------------------------------------------------- 热气与空气
def steam(col, name, x, y, z, w=.075, h=.26, dens=.5, seed=0.0, layers=3):
    """一缕热气：几片面向镜头的半透明薄片（真实体积在没有显卡时太慢）。三个机位方位角相近，一个朝向就够。"""
    m, k = new_mat('TH_' + name)
    out = k.add('OutputMaterial')
    co = k.add('TexCoord')
    info = k.add('ObjectInfo')
    sx = k.add('SeparateXYZ', i_Vector=co.outputs['Object'])
    u = k.math('DIVIDE', sx.outputs[2], h)                      # 0 底 .. 1 顶
    sd = k.math('ADD', k.math('MULTIPLY', info.outputs['Random'], 50.0), seed)
    wob = k.add('TexNoise', i_Vector=k.add('CombineXYZ', i_X=sd, i_Z=k.math('MULTIPLY', sx.outputs[2], 10.0)).outputs[0],
                i_Scale=1.0, i_Detail=2.0)
    drift = k.math('MULTIPLY', k.math('SUBTRACT', wob.outputs[0], .5), k.math('MULTIPLY', u, w * 4.5))
    X = k.math('SUBTRACT', sx.outputs[0], drift)
    rad = k.math('ADD', w * .22, k.math('MULTIPLY', u, w * .42))
    d = k.math('DIVIDE', X, rad)
    core = k.math('POWER', k.math('SUBTRACT', 1.0, k.math('MULTIPLY', d, d), clamp=True), 1.6)
    ns = k.add('TexNoise', i_Vector=k.add('CombineXYZ', i_X=k.math('MULTIPLY', X, 46.0), i_Y=sd,
                                         i_Z=k.math('MULTIPLY', sx.outputs[2], 13.0)).outputs[0],
               i_Scale=1.0, i_Detail=4.0, i_Roughness=.55, i_Distortion=1.1)
    wisp = k.ramp(ns.outputs[0], [(0.38, (0, 0, 0)), (0.68, (1, 1, 1))])
    fade = k.math('MULTIPLY', k.math('POWER', k.math('SUBTRACT', 1.0, u, clamp=True), 1.3), k.math('MULTIPLY', u, 7.0, clamp=True))
    a = k.math('MULTIPLY', k.math('MULTIPLY', core, wisp), k.math('MULTIPLY', fade, dens), clamp=True)
    em = k.add('Emission', i_Color=(1.0, .93, .84, 1), i_Strength=.42)
    mx = k.add('MixShader', i_0=a)
    k.l.new(k.add('BsdfTransparent').outputs[0], mx.inputs[1])
    k.l.new(em.outputs[0], mx.inputs[2])
    k.l.new(mx.outputs[0], out.inputs[0])
    bm = bmesh.new()
    W = w * 2.4
    bm.faces.new([bm.verts.new(c) for c in ((-W, 0, 0), (W, 0, 0), (W, 0, h), (-W, 0, h))])
    me = mesh_from(bm, name)
    me.materials.append(m)
    face = math.radians(43)                                     # 法线朝向镜头
    for i in range(layers):
        off = (i - (layers - 1) / 2) * w * .22
        o = new_obj(col, f'{name}_{i}', me, (x - math.sin(face) * off, y + math.cos(face) * off, z), (0, 0, face))
        o.visible_shadow = o.visible_diffuse = o.visible_glossy = False


def stage_air():
    col = fresh('TH_air')
    steam(col, 'steam_a', TX + .140, TY - .180, TZ + .050, w=.050, h=.24, dens=.42)
    steam(col, 'steam_b', TX - .03, TY + .21, TZ + .132, w=.075, h=.30, dens=.30, seed=5.3)


# ---------------------------------------------------------------- 阶段 8：镜头与渲染设置
CAMS = {
    'main': dict(loc=(1.42, -1.72, 1.36), at=(-0.93, 0.95, 1.06), lens=31.5, fstop=3.2, focus=(TX, TY, 0.8), res=(1080, 1920)),
    'close': dict(loc=(-0.41, 0.00, 1.010), at=(TX + 0.080, TY - 0.05, 0.822), lens=64, fstop=5.0,
                  focus=(TX + .17, TY - .20, 0.79), res=(1080, 1350)),
    'wide': dict(loc=(2.36, -3.18, 1.50), at=(-0.24, 1.15, 0.93), lens=24, fstop=4.0, focus=(TX, TY, 0.8), res=(1920, 1080)),
}


def stage_cameras():
    col = fresh('TH_cameras')
    for n, c in CAMS.items():
        d = bpy.data.cameras.new(n)
        d.lens, d.clip_start = c['lens'], 0.02
        d.dof.use_dof = True
        d.dof.aperture_fstop = c['fstop']
        d.dof.aperture_blades = 7
        d.dof.focus_distance = (Vector(c['focus']) - Vector(c['loc'])).length
        o = bpy.data.objects.new('cam_' + n, d)
        o.location = c['loc']
        o.rotation_euler = (Vector(c['at']) - Vector(c['loc'])).to_track_quat('-Z', 'Y').to_euler()
        col.objects.link(o)
    use_camera('main')


def use_camera(n, pct=100, samples=300):
    sc = bpy.context.scene
    sc.camera = bpy.data.objects['cam_' + n]
    sc.render.resolution_x, sc.render.resolution_y = CAMS[n]['res']
    sc.render.resolution_percentage = pct
    sc.render.engine = 'CYCLES'
    cy = sc.cycles
    cy.device, cy.samples = 'CPU', samples
    cy.use_adaptive_sampling, cy.adaptive_threshold = True, 0.012
    cy.use_denoising, cy.denoiser = True, 'OPENIMAGEDENOISE'
    cy.max_bounces, cy.diffuse_bounces, cy.glossy_bounces = 10, 5, 4
    cy.transmission_bounces, cy.transparent_max_bounces = 8, 16
    cy.caustics_reflective = cy.caustics_refractive = False
    cy.sample_clamp_indirect = 6.0
    cy.blur_glossy = 0.8
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.view_settings.exposure = EXPOSURE


EXPOSURE = 1.7

STAGES = ['stage_assets', 'stage_room', 'stage_window', 'stage_furniture', 'stage_table', 'stage_dressing',
          'stage_light', 'stage_air', 'stage_cameras']


def build_all():
    for s in STAGES:
        print('==', s, flush=True)
        globals()[s]()


def editor_hint():
    """在 Blender 的文本编辑器里点「运行脚本」时只弹出说明，不动当前场景。"""
    lines = ('想看或修改老茶楼：文件 → 打开 → teahouse.blend',
             '想从头重建：用命令行运行，命令见仓库 README「打开老茶楼」',
             '当前场景没有被改动。')

    def draw(self, _context):
        for s in lines:
            self.layout.label(text=s)

    bpy.context.window_manager.popup_menu(draw, title='这个脚本不能在这里直接运行', icon='INFO')
    print('\n'.join(('build.py：这个脚本不能在文本编辑器里直接运行。',) + lines))


if __name__ == '__main__' and '--' in sys.argv:
    args = sys.argv[sys.argv.index('--') + 1:]
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    build_all()
    if '--out' in args:
        bpy.data.orphans_purge(do_recursive=True)
        bpy.ops.file.pack_all()
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(args[args.index('--out') + 1]), compress=True)
elif __name__ == '__main__' and '__file__' in globals() and not bpy.app.background:
    editor_hint()
