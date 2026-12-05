# 项目 2：马克杯（含咖啡）
# 方法：画出杯子的半边截面轮廓，用「螺旋」修改器转一圈生成杯身；把手是一条带粗细的曲线。
# 用法：Scripting 工作区粘贴运行。注意：会清空当前场景！
import bpy
import math
from mathutils import Vector

# ---------- 通用工具 ----------
def clear_scene():
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete()
    for coll in (bpy.data.meshes, bpy.data.materials, bpy.data.curves, bpy.data.lights, bpy.data.cameras):
        for block in list(coll):
            coll.remove(block)

def make_mat(name, color, rough=0.5):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Roughness"].default_value = rough
    m.diffuse_color = (*color, 1)
    return m

def look_at(obj, target):
    direction = Vector(target) - obj.location
    obj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()

def profile_mesh(name, points):
    """用 (半径, 高度) 点列生成一条 XZ 平面上的折线"""
    verts = [(r, 0, z) for r, z in points]
    edges = [(i, i + 1) for i in range(len(verts) - 1)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, edges, [])
    obj = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(obj)
    return obj

def revolve(obj, steps=64, subsurf=2):
    """螺旋修改器绕 Z 轴转 360°，再加表面细分，平滑着色"""
    scr = obj.modifiers.new("螺旋", 'SCREW')
    scr.angle = math.radians(360)
    scr.steps = steps
    scr.render_steps = steps
    scr.use_merge_vertices = True
    scr.use_smooth_shade = True
    if subsurf:
        sub = obj.modifiers.new("表面细分", 'SUBSURF')
        sub.levels = subsurf
        sub.render_levels = subsurf

# ---------- 建模 ----------
clear_scene()

mat_mug = make_mat("陶瓷_红", (0.70, 0.12, 0.10), rough=0.25)
mat_coffee = make_mat("咖啡", (0.08, 0.03, 0.01), rough=0.1)
mat_table = make_mat("桌面", (0.85, 0.80, 0.72), rough=0.6)

# 杯身截面：从底部中心 → 外壁 → 杯口 → 内壁 → 内底中心（单位：米）
mug_profile = [
    (0.00, 0.00), (0.30, 0.00), (0.38, 0.02), (0.40, 0.08),   # 底
    (0.40, 0.70), (0.40, 0.88), (0.39, 0.90), (0.37, 0.90),   # 外壁、杯口
    (0.355, 0.88), (0.355, 0.15), (0.33, 0.10), (0.00, 0.10), # 内壁、内底
]
mug = profile_mesh("马克杯", mug_profile)
revolve(mug)
mug.data.materials.append(mat_mug)

# 把手：NURBS 曲线 + 倒角深度 = 圆管
curve = bpy.data.curves.new("把手", 'CURVE')
curve.dimensions = '3D'
curve.bevel_depth = 0.045
curve.bevel_resolution = 6
spline = curve.splines.new('NURBS')
pts = [(0.41, 0.70), (0.62, 0.72), (0.70, 0.48), (0.62, 0.24), (0.41, 0.24)]
spline.points.add(len(pts) - 1)
for p, (x, z) in zip(spline.points, pts):
    p.co = (x, 0, z, 1)
spline.order_u = 4
spline.use_endpoint_u = True
spline.resolution_u = 16
handle = bpy.data.objects.new("把手", curve)
bpy.context.collection.objects.link(handle)
handle.data.materials.append(mat_mug)

# 咖啡液面
bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=0.356, depth=0.02, location=(0, 0, 0.78))
coffee = bpy.context.object
coffee.name = "咖啡"
coffee.data.materials.append(mat_coffee)
bpy.ops.object.shade_smooth()

# 桌面
bpy.ops.mesh.primitive_plane_add(size=8, location=(0, 0, 0))
bpy.context.object.data.materials.append(mat_table)

# ---------- 相机和灯光 ----------
bpy.ops.object.camera_add(location=(2.2, -2.6, 1.9))
cam = bpy.context.object
look_at(cam, (0.1, 0, 0.42))
cam.data.lens = 60
bpy.context.scene.camera = cam

bpy.ops.object.light_add(type='AREA', location=(-1.5, -1.5, 2.5))
key = bpy.context.object
key.data.energy = 250
key.data.size = 2
look_at(key, (0, 0, 0.4))

bpy.ops.object.light_add(type='AREA', location=(2, 1.5, 1.5))
fill = bpy.context.object
fill.data.energy = 60
fill.data.size = 2
look_at(fill, (0, 0, 0.4))

world = bpy.context.scene.world or bpy.data.worlds.new("World")
bpy.context.scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.8, 0.8, 0.85, 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.4

# ---------- 色彩管理：AgX + 更鲜艳的「Punchy」观感 ----------
scene = bpy.context.scene
scene.view_settings.view_transform = 'AgX'
for look in ('AgX - Punchy', 'Punchy'):
    try:
        scene.view_settings.look = look
        break
    except TypeError:
        pass
