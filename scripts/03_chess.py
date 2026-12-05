# 项目 3：国际象棋（兵 + 车 + 棋盘）
# 方法：画半边轮廓 → 「螺旋」修改器旋转成形；车顶的缺口用「布尔」修改器挖出来。
# 用法：Scripting 工作区粘贴运行。注意：会清空当前场景！
import bpy
import bmesh
import math
from mathutils import Vector, Matrix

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
    verts = [(r, 0, z) for r, z in points]
    edges = [(i, i + 1) for i in range(len(verts) - 1)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, edges, [])
    obj = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(obj)
    return obj

def revolve(obj, steps=48, subsurf=1):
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

# ---------- 材质 ----------
clear_scene()
mat_white = make_mat("棋子_白", (0.90, 0.86, 0.78), rough=0.25)
mat_black = make_mat("棋子_黑", (0.04, 0.035, 0.03), rough=0.25)
mat_frame = make_mat("棋盘边框", (0.18, 0.09, 0.04), rough=0.4)

# 棋盘材质：棋盘格纹理节点
mat_board = bpy.data.materials.new("棋盘")
mat_board.use_nodes = True
nt = mat_board.node_tree
checker = nt.nodes.new("ShaderNodeTexChecker")
checker.inputs["Scale"].default_value = 8
checker.inputs["Color1"].default_value = (0.75, 0.62, 0.42, 1)
checker.inputs["Color2"].default_value = (0.25, 0.14, 0.07, 1)
bsdf = nt.nodes["Principled BSDF"]
bsdf.inputs["Roughness"].default_value = 0.35
nt.links.new(checker.outputs["Color"], bsdf.inputs["Base Color"])

# ---------- 棋子轮廓（半径, 高度），单位米 ----------
def pawn_profile():
    pts = [(0.0, 0.0), (0.19, 0.0), (0.19, 0.03), (0.17, 0.05), (0.15, 0.07),
           (0.11, 0.09), (0.09, 0.12), (0.065, 0.25), (0.11, 0.27), (0.11, 0.29), (0.05, 0.30)]
    cz, r = 0.38, 0.09  # 头部小球
    for a in range(-55, 91, 15):
        t = math.radians(a)
        pts.append((r * math.cos(t), cz + r * math.sin(t)))
    pts[-1] = (0.0, cz + r)
    return pts

ROOK_PROFILE = [(0.0, 0.0), (0.21, 0.0), (0.21, 0.035), (0.19, 0.06), (0.17, 0.08),
                (0.13, 0.10), (0.11, 0.36), (0.15, 0.38), (0.155, 0.50), (0.12, 0.50),
                (0.12, 0.46), (0.0, 0.46)]

def rook_cutter():
    """两根十字交叉的长方体，用来在车顶挖出 4 个缺口"""
    bm = bmesh.new()
    for rot in (0, 90):
        m = Matrix.Rotation(math.radians(rot), 4, 'Z') @ Matrix.Translation((0, 0, 0.5)) \
            @ Matrix.Diagonal((0.4, 0.06, 0.12, 1))
        bmesh.ops.create_cube(bm, size=1.0, matrix=m)
    me = bpy.data.meshes.new("车_缺口")
    bm.to_mesh(me)
    bm.free()
    return me

pawn_src = profile_mesh("兵", pawn_profile())
revolve(pawn_src)
rook_src = profile_mesh("车", ROOK_PROFILE)
revolve(rook_src)
cutter_mesh = rook_cutter()
pawn_src.hide_render = pawn_src.hide_viewport = True
rook_src.hide_render = rook_src.hide_viewport = True

def place(src, x, y, mat):
    obj = src.copy()  # 共用网格数据的副本
    obj.hide_render = obj.hide_viewport = False
    obj.location = (x, y, 0)
    obj.data = src.data.copy()
    obj.data.materials.append(mat)
    bpy.context.collection.objects.link(obj)
    if src is rook_src:
        cutter = bpy.data.objects.new("缺口", cutter_mesh)
        bpy.context.collection.objects.link(cutter)
        cutter.parent = obj
        cutter.display_type = 'WIRE'
        cutter.hide_render = True
        boo = obj.modifiers.new("布尔", 'BOOLEAN')
        boo.operation = 'DIFFERENCE'
        boo.object = cutter
        boo.use_self = True  # 两个切割体互相交叉，必须打开「自交」，否则结果为空
        # 布尔放在螺旋之后、细分之前
        bpy.context.view_layer.objects.active = obj
        with bpy.context.temp_override(object=obj):
            bpy.ops.object.modifier_move_to_index(modifier="布尔", index=1)
    return obj

# ---------- 棋盘 ----------
SQ = 0.5
def sq(i):
    return -1.75 + SQ * i

bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, -0.06))
frame = bpy.context.object
frame.scale = (4.4, 4.4, 0.12)
frame.data.materials.append(mat_frame)
bev = frame.modifiers.new("倒角", 'BEVEL')
bev.width = 0.03
bev.segments = 3

bpy.ops.mesh.primitive_plane_add(size=4, location=(0, 0, 0.001))
bpy.context.object.data.materials.append(mat_board)

# 摆一个残局：几个兵和车
for i in (0, 1, 2, 5, 6):
    place(pawn_src, sq(i), sq(1), mat_white)
for i in (1, 3, 4, 6, 7):
    place(pawn_src, sq(i), sq(6), mat_black)
place(pawn_src, sq(3), sq(3), mat_white)
place(rook_src, sq(0), sq(0), mat_white)
place(rook_src, sq(5), sq(2), mat_white)
place(rook_src, sq(7), sq(7), mat_black)
place(rook_src, sq(2), sq(5), mat_black)

# ---------- 相机和灯光 ----------
bpy.ops.object.camera_add(location=(3.6, -4.6, 3.0))
cam = bpy.context.object
look_at(cam, (0, 0, 0))
cam.data.lens = 40
bpy.context.scene.camera = cam

bpy.ops.object.light_add(type='AREA', location=(-3, -2, 4))
key = bpy.context.object
key.data.energy = 900
key.data.size = 3
look_at(key, (0, 0, 0))

bpy.ops.object.light_add(type='AREA', location=(3, 3, 3))
rim = bpy.context.object
rim.data.energy = 300
rim.data.size = 2
look_at(rim, (0, 0, 0))

world = bpy.context.scene.world or bpy.data.worlds.new("World")
bpy.context.scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.25, 0.27, 0.3, 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.5

# ---------- 色彩管理：AgX + 更鲜艳的「Punchy」观感 ----------
scene = bpy.context.scene
scene.view_settings.view_transform = 'AgX'
for look in ('AgX - Punchy', 'Punchy'):
    try:
        scene.view_settings.look = look
        break
    except TypeError:
        pass
