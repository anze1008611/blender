# 项目 4：木桌 + 椅子
# 方法：按真实尺寸用长方体搭建；桌腿/椅腿只做一条，用「镜像」修改器复制；「倒角」修改器让边缘圆润；
#       木纹用程序化纹理（波浪纹理 + 颜色渐变），不需要下载贴图。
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

def wood_mat(name, light, dark, scale=18):
    """程序化木纹：纹理坐标 → 映射（沿 X 拉长）→ 波浪纹理 → 颜色渐变 → BSDF"""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.diffuse_color = (*light, 1)
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.45
    coord = nt.nodes.new("ShaderNodeTexCoord")
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (0.08, 1.0, 1.0)  # 沿 X 方向拉长成木纹
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = 'RINGS'
    wave.inputs["Scale"].default_value = scale
    wave.inputs["Distortion"].default_value = 6
    wave.inputs["Detail"].default_value = 3
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (*dark, 1)
    ramp.color_ramp.elements[1].color = (*light, 1)
    ramp.color_ramp.elements[0].position = 0.2
    nt.links.new(coord.outputs["Object"], mapping.inputs["Vector"])
    nt.links.new(mapping.outputs["Vector"], wave.inputs["Vector"])
    nt.links.new(wave.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    return m

def look_at(obj, target):
    direction = Vector(target) - obj.location
    obj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()

def box(name, size, loc, mat, parent, bevel=0.006, mirror=()):
    """按尺寸 (长, 宽, 高) 和中心位置建一个长方体。
    位置写进顶点里，所以物体原点在父物体中心，镜像修改器就会以家具中心为对称轴。"""
    bpy.ops.mesh.primitive_cube_add(size=1)
    obj = bpy.context.object
    obj.name = name
    for v in obj.data.vertices:
        v.co = Vector((v.co.x * size[0] + loc[0], v.co.y * size[1] + loc[1], v.co.z * size[2] + loc[2]))
    obj.data.materials.append(mat)
    obj.parent = parent
    if mirror:
        mod = obj.modifiers.new("镜像", 'MIRROR')
        mod.use_axis = ('X' in mirror, 'Y' in mirror, False)
    if bevel:
        bev = obj.modifiers.new("倒角", 'BEVEL')
        bev.width = bevel
        bev.segments = 3
        bev.harden_normals = True
    return obj

def empty(name, loc, rot_z=0.0):
    e = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(e)
    e.location = loc
    e.rotation_euler.z = math.radians(rot_z)
    return e

# ---------- 建模 ----------
clear_scene()
oak = wood_mat("橡木", (0.62, 0.40, 0.20), (0.36, 0.20, 0.08))
walnut = wood_mat("胡桃木", (0.30, 0.16, 0.08), (0.12, 0.06, 0.03), scale=24)

def floor_mat():
    """地板：用「砖块纹理」模拟一条条木地板，灰缝当作地板缝"""
    m = bpy.data.materials.new("地板")
    m.use_nodes = True
    m.diffuse_color = (0.55, 0.42, 0.30, 1)
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.35
    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.offset = 0.4
    brick.inputs["Color1"].default_value = (0.55, 0.40, 0.26, 1)
    brick.inputs["Color2"].default_value = (0.42, 0.29, 0.17, 1)
    brick.inputs["Mortar"].default_value = (0.15, 0.10, 0.06, 1)
    brick.inputs["Scale"].default_value = 1.0
    brick.inputs["Mortar Size"].default_value = 0.004
    brick.inputs["Brick Width"].default_value = 1.2
    brick.inputs["Row Height"].default_value = 0.15
    brick.inputs["Bias"].default_value = 0.0
    coord = nt.nodes.new("ShaderNodeTexCoord")
    nt.links.new(coord.outputs["Object"], brick.inputs["Vector"])
    nt.links.new(brick.outputs["Color"], bsdf.inputs["Base Color"])
    return m

mat_floor = floor_mat()
mat_wall = make_mat("墙", (0.62, 0.68, 0.62), rough=0.9)

def build_table(loc, rot=0):
    """桌子：1.2m × 0.7m，高 0.75m"""
    t = empty("桌子", loc, rot)
    box("桌面", (1.2, 0.7, 0.04), (0, 0, 0.73), oak, t, bevel=0.01)
    box("桌腿", (0.05, 0.05, 0.71), (0.54, 0.29, 0.355), oak, t, mirror="XY")
    box("横档_长", (0.98, 0.02, 0.08), (0, 0.29, 0.66), oak, t, mirror="Y")
    box("横档_短", (0.02, 0.53, 0.08), (0.54, 0, 0.66), oak, t, mirror="X")
    return t

def build_chair(loc, rot=0):
    """椅子：座面 0.42m 见方，高 0.45m，靠背高 0.9m。正面朝 -Y。"""
    c = empty("椅子", loc, rot)
    box("座面", (0.42, 0.42, 0.035), (0, 0, 0.45), walnut, c, bevel=0.008)
    box("前腿", (0.035, 0.035, 0.435), (0.185, -0.185, 0.2175), walnut, c, mirror="X")
    box("后腿", (0.035, 0.035, 0.90), (0.185, 0.185, 0.45), walnut, c, mirror="X")
    box("靠背横板", (0.37, 0.025, 0.08), (0, 0.185, 0.84), walnut, c)
    for x in (-0.09, 0.0, 0.09):
        box("靠背竖条", (0.03, 0.02, 0.30), (x, 0.185, 0.645), walnut, c)
    box("横档", (0.335, 0.02, 0.03), (0, 0.185, 0.15), walnut, c)
    box("侧横档", (0.02, 0.335, 0.03), (0.185, 0, 0.15), walnut, c, mirror="X")
    return c

build_table((0, 0, 0))
build_chair((-0.25, -0.55, 0), rot=180 + 8)   # 转 180° 让椅子面朝桌子
build_chair((0.75, 0.05, 0), rot=95)

# 地板和墙
bpy.ops.mesh.primitive_plane_add(size=6, location=(0, 0, 0))
bpy.context.object.data.materials.append(mat_floor)
bpy.ops.mesh.primitive_plane_add(size=6, location=(0, 1.4, 3), rotation=(math.radians(90), 0, 0))
bpy.context.object.data.materials.append(mat_wall)
bpy.ops.mesh.primitive_plane_add(size=6, location=(-2.0, 0, 3), rotation=(0, math.radians(90), 0))
bpy.context.object.data.materials.append(mat_wall)

# ---------- 相机和灯光 ----------
bpy.ops.object.camera_add(location=(2.6, -3.0, 1.75))
cam = bpy.context.object
look_at(cam, (0, 0, 0.45))
cam.data.lens = 35
bpy.context.scene.camera = cam

bpy.ops.object.light_add(type='AREA', location=(1.8, -1.0, 2.6))
key = bpy.context.object
key.data.energy = 500
key.data.size = 2.5
key.data.color = (1.0, 0.92, 0.82)
look_at(key, (0, 0, 0.4))

world = bpy.context.scene.world or bpy.data.worlds.new("World")
bpy.context.scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.75, 0.8, 0.9, 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.25

# ---------- 色彩管理：AgX + 更鲜艳的「Punchy」观感 ----------
scene = bpy.context.scene
scene.view_settings.view_transform = 'AgX'
for look in ('AgX - Punchy', 'Punchy'):
    try:
        scene.view_settings.look = look
        break
    except TypeError:
        pass
