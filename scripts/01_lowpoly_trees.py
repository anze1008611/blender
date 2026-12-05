# 项目 1：低多边形小树林
# 用法：在 Blender 里切到 Scripting（脚本）工作区，新建文本，粘贴本文件全部内容，点「运行脚本」。
# 注意：会清空当前场景！
import bpy
import math
import random
from mathutils import Vector

random.seed(7)

# ---------- 通用工具 ----------
def clear_scene():
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete()
    for coll in (bpy.data.meshes, bpy.data.materials, bpy.data.curves, bpy.data.lights, bpy.data.cameras):
        for block in list(coll):
            coll.remove(block)

def make_mat(name, color, rough=0.8):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Roughness"].default_value = rough
    m.diffuse_color = (*color, 1)  # 实体模式下的显示颜色
    return m

def look_at(obj, target):
    direction = Vector(target) - obj.location
    obj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()

def setup_camera_light(cam_loc, target, sun_rot=(50, 0, 30), sky=(0.55, 0.7, 0.9), strength=0.8):
    bpy.ops.object.camera_add(location=cam_loc)
    cam = bpy.context.object
    look_at(cam, target)
    bpy.context.scene.camera = cam
    bpy.ops.object.light_add(type='SUN', rotation=[math.radians(a) for a in sun_rot])
    sun = bpy.context.object
    sun.data.energy = 3.0
    sun.data.angle = math.radians(5)
    world = bpy.context.scene.world or bpy.data.worlds.new("World")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (*sky, 1)
    bg.inputs["Strength"].default_value = strength

# ---------- 建模 ----------
clear_scene()

mat_trunk = make_mat("树干", (0.30, 0.17, 0.08))
mat_leaf = make_mat("树叶", (0.20, 0.55, 0.18))
mat_leaf2 = make_mat("树叶_深", (0.10, 0.38, 0.15))
mat_ground = make_mat("草地", (0.35, 0.60, 0.25))
mat_rock = make_mat("石头", (0.45, 0.45, 0.48))

def jitter(obj, amount):
    """随机移动每个顶点，让形状不那么规则"""
    for v in obj.data.vertices:
        v.co += Vector((random.uniform(-amount, amount) for _ in range(3)))

def round_tree(x, y, s):
    """圆冠树：六棱柱树干 + 棱角球树冠"""
    bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.12 * s, depth=1.0 * s,
                                        location=(x, y, 0.5 * s))
    trunk = bpy.context.object
    trunk.data.materials.append(mat_trunk)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.65 * s,
                                          location=(x, y, 1.35 * s))
    crown = bpy.context.object
    jitter(crown, 0.12 * s)
    crown.rotation_euler.z = random.uniform(0, math.pi)
    crown.data.materials.append(mat_leaf)

def pine_tree(x, y, s):
    """松树：树干 + 三层圆锥"""
    bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.1 * s, depth=0.6 * s,
                                        location=(x, y, 0.3 * s))
    bpy.context.object.data.materials.append(mat_trunk)
    for i, (r, z) in enumerate([(0.7, 0.75), (0.55, 1.25), (0.38, 1.7)]):
        bpy.ops.mesh.primitive_cone_add(vertices=7, radius1=r * s, depth=0.8 * s,
                                        location=(x, y, z * s))
        cone = bpy.context.object
        cone.rotation_euler.z = random.uniform(0, math.pi)
        cone.data.materials.append(mat_leaf2)

def rock(x, y, s):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.25 * s, location=(x, y, 0.08 * s))
    r = bpy.context.object
    r.scale = (1.0, 0.8, 0.55)
    jitter(r, 0.06 * s)
    r.data.materials.append(mat_rock)

# 地面：一个低多边形圆盘
bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=4.5, depth=0.3, location=(0, 0, -0.15))
ground = bpy.context.object
ground.data.materials.append(mat_ground)

# 随机摆放树，避免互相重叠
placed = []
while len(placed) < 11:
    a = random.uniform(0, 2 * math.pi)
    d = random.uniform(0.3, 3.6)
    x, y = d * math.cos(a), d * math.sin(a)
    if all((x - px) ** 2 + (y - py) ** 2 > 1.3 ** 2 for px, py in placed):
        placed.append((x, y))
        s = random.uniform(0.7, 1.25)
        (round_tree if random.random() < 0.55 else pine_tree)(x, y, s)

for _ in range(6):
    a, d = random.uniform(0, 2 * math.pi), random.uniform(1, 4)
    rock(d * math.cos(a), d * math.sin(a), random.uniform(0.6, 1.3))

setup_camera_light(cam_loc=(9, -9, 6.5), target=(0, 0, 0.6))

# ---------- 色彩管理：AgX + 更鲜艳的「Punchy」观感 ----------
scene = bpy.context.scene
scene.view_settings.view_transform = 'AgX'
for look in ('AgX - Punchy', 'Punchy'):
    try:
        scene.view_settings.look = look
        break
    except TypeError:
        pass
