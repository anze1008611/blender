"""检查场景：贴图是否齐全、东西有没有悬空或陷进去、家具之间有没有穿插、尺寸是否像实物。
用法：blender -b teahouse.blend -P check.py"""
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

dg = bpy.context.evaluated_depsgraph_get()
bad = []
O = bpy.data.objects


def tree(names):
    vs, fs = [], []
    for n in names:
        o = O[n].evaluated_get(dg)
        me, k = o.to_mesh(), len(vs)
        vs += [o.matrix_world @ v.co for v in me.vertices]
        fs += [[k + i for i in p.vertices] for p in me.polygons]
        o.to_mesh_clear()
    return BVHTree.FromPolygons(vs, fs), vs


def say(ok, msg):
    print(('  ok ' if ok else 'BAD  ') + msg)
    if not ok:
        bad.append(msg)


for i in bpy.data.images:
    if i.source == 'FILE' and i.users:
        say(bool(i.packed_file) and i.size[0] > 0, f'贴图 {i.name} {i.size[0]}x{i.size[1]}')

# 每样东西离支撑面的距离（毫米）；负数表示陷进去
sit = {'floor': ['table', 'chair_far', 'chair_side', 'console', 'screen_a', 'screen_b'],
       'table': ['gaiwan_a_saucer', 'gaiwan_b_saucer', 'plate_body', 'steamer_body', 'cup', 'peeled_shell',
                 'lychee_loose_a', 'shell_a', 'shell_b'],
       'console': ['vase', 'pot']}
for base, names in sit.items():
    t, _ = tree([base])
    for n in names:
        _, vs = tree([n])
        gap = 1e9
        for v in sorted(vs, key=lambda v: v.z)[:max(60, len(vs) // 12)]:
            hit = t.ray_cast(v + Vector((0, 0, .03)), Vector((0, 0, -1)), .2)
            if hit[0]:
                gap = min(gap, v.z - hit[0].z)
        lim = 1.6 if base == 'table' else 6
        say(-lim < gap * 1000 < lim, f'{n} 离 {base} {gap * 1000:+.1f} mm')

pairs = [('table', 'chair_far'), ('table', 'chair_side'), ('chair_far', 'chair_side'), ('console', 'screen_a'),
         ('console', 'screen_b'), ('console', 'dado'), ('chair_far', 'dado'), ('chair_far', 'scroll'), ('screen_a', 'wall_right'),
         ('screen_b', 'wall_right'), ('steamer_body', 'plate_body'), ('gaiwan_a_saucer', 'plate_body'), ('steamer_body', 'gaiwan_b_saucer'),
         ('gaiwan_a_lid', 'steamer_body'), ('gaiwan_a_saucer', 'peeled_shell'), ('peeled_shell', 'shell_a'),
         ('peeled_shell', 'lychee_loose_a')]
for a, b in pairs:
    n = len(tree([a])[0].overlap(tree([b])[0]))
    say(n == 0, f'{a} 和 {b} 穿插 {n}')
# 每颗荔枝都要碰到碟子或别的荔枝（最近距离，毫米）
ly = [o.name for o in O if o.name.startswith('lychee_') and o.name[7:].isdigit()]
for n in ly:
    t, _ = tree(['plate_body'] + [m for m in ly if m != n])
    d = min(t.find_nearest(v)[3] for v in tree([n])[1])
    say(d * 1000 < 1.0, f'{n} 离最近的支撑 {d * 1000:.2f} mm')

# 果肉不能穿到壳外面
me, inv = O['food_lychee_01'].data, O['peeled_shell'].matrix_world.inverted()
src = BVHTree.FromPolygons([v.co for v in me.vertices], [p.vertices[:] for p in me.polygons])
top = max(v.co.z for v in O['peeled_shell'].data.vertices)
out = 0
for v in O['peeled_flesh'].data.vertices:
    c = inv @ O['peeled_flesh'].matrix_world @ v.co
    p, nrm, *_ = src.find_nearest(c)
    out += c.z < top and (c - p).dot(nrm) > -0.0004
say(out == 0, f'果肉穿出壳的点 {out}')

for n, h in (('table', (.72, .80)), ('chair_far', (1.05, 1.2)), ('console', (.8, .9)), ('gaiwan_a_bowl', (.05, .06)), ('steamer_body', (.12, .15))):
    z = O[n].dimensions.z
    say(h[0] <= z <= h[1], f'{n} 高 {z:.3f} m')
print('CHECK', 'PASS' if not bad else f'FAIL {len(bad)}')
sys.exit(bool(bad))
