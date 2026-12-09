"""Clay dioramas for the Kaiping film. Usage: python scenes.py <scene> <out.png> [draft]
Each scene is framed for 9:16 with open sky in the upper third, where the film's big stamps land."""
import sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import claykit as K
from claykit import C, clay

HERE = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(HERE, 'fonts', 'MaShanZheng.ttf')


def sky(top='#E5C49B', bottom='#F8E8CA', y=30, w=80, h=50, z=-2):
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, y, z + h / 2), rotation=(math.radians(90), 0, 0))
    o = bpy.context.object
    o.scale = (w, h, 1)
    m = bpy.data.materials.new('sky')
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        if n.type != 'OUTPUT_MATERIAL':
            nt.nodes.remove(n)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = 0.06
    ramp.color_ramp.elements[0].color = (*K.hex2lin(bottom), 1)
    ramp.color_ramp.elements[1].position = 0.34
    ramp.color_ramp.elements[1].color = (*K.hex2lin(top), 1)
    em = nt.nodes.new('ShaderNodeEmission')
    em.inputs['Strength'].default_value = 0.85
    nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    nt.links.new(sep.outputs['Y'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], em.inputs['Color'])
    nt.links.new(em.outputs[0], nt.nodes['Material Output'].inputs['Surface'])
    o.data.materials.append(m)
    o.visible_shadow = False
    return o


def clouds(y=26, seed=1, n=5, zr=(7, 13), xr=(-9, 9)):
    rr = random.Random(seed)
    m = clay('#FBF3E6', rough=0.8)
    for k in range(n):
        x, z = rr.uniform(*xr), rr.uniform(*zr)
        for j in range(rr.randint(4, 6)):
            K.sphere((x + j * 0.9 - 2 + rr.uniform(-0.3, 0.3), y, z + rr.uniform(-0.2, 0.5) - abs(j - 2.5) * 0.25), rr.uniform(0.8, 1.3), m, scale=(1.3, 0.5, 0.8), sub=1)


def far_hills(y=16, z=0, colors=('#8FA47A', '#7D9670', '#A2B286'), seed=3, n=7, spread=30):
    rr = random.Random(seed)
    for i in range(n):
        x = -spread / 2 + i * spread / (n - 1) + rr.uniform(-2, 2)
        s = rr.uniform(3, 6)
        K.hill((x, y + rr.uniform(-2, 3), z - s * 0.35), (s * 1.3, s * 0.8, s * rr.uniform(0.6, 0.9)), colors[i % len(colors)])


def light(sun_rot=(48, 0, -35), energy=3.0, warm='#FFDDB0'):
    K.world('#EAD5B0', 0.65)
    K.sun(sun_rot, energy, warm, angle=10)


def scatter_trees(xs, y0, y1, seed=1, color=None):
    rr = random.Random(seed)
    for x in xs:
        K.tree((x + rr.uniform(-0.3, 0.3), rr.uniform(y0, y1), 0), s=rr.uniform(0.7, 1.1), color=color, seed=rr.randint(0, 999))


# ------------------------------------------------------------------ scenes
def hook():
    light((52, 0, -40))
    sky()
    K.ground(60, C['grass'], lump=0.12)
    # a packed earth path to the gate
    K.box((0, -3, 0.0), (1.6, 7, 0.06), clay(C['soil'], rough=1, bump=1.2), bevel=0.03)
    K.stockade((0, 0, 0), n=26, spacing=0.17, h=1.35, banner_font=FONT)
    far_hills(14, seed=4)
    for x in (-4.2, 4.3):
        K.bamboo((x, 1.2, 0), n=6, seed=int(x * 10) + 50, h=3.2)
    scatter_trees([-6, -3.2, 3.4, 6.2], 3, 6, seed=2)
    red = dict(shirt=C['red'], sleeve=C['navy'], pants=C['navy'], hat='band')
    K.person((-0.95, -0.6, 0), 0.15, pose='spear', holding='spear', outfit=red, seed=11, expr='calm')
    K.person((0.95, -0.6, 0), -0.15, pose='spear', holding='spear', outfit=red, seed=12, expr='calm')
    K.person((-0.25, -2.3, 0), math.pi - 0.2, pose='carry', outfit=dict(hat='bamboo'), seed=13)
    K.person((0.45, -3.0, 0), math.pi + 0.3, pose='stand', outfit=dict(hat='band', shirt=C['burlap2']), seed=14)
    for x, y in ((-2.2, -1.2), (2.4, -1.5), (-1.6, -3.4), (2.0, -3.6)):
        K.sphere((x, y, 0.05), 0.18, clay(C['stone2']), scale=(1.3, 1, 0.6), lump=0.02)
    clouds(seed=1)
    K.grass(-4, -6.5, 4, -1.0, n=900, seed=1, avoid=(0, 0.85))
    K.flowers(-3, -6, 3, -1.5, n=30, seed=1)
    K.pebbles(-1, -6, 1, -1, n=25)
    K.area((-4, -6, 5), (0, 0, 1), 500, 6)
    K.camera((0.0, -7.4, 1.05), (0, 0, 2.0), lens=36, fstop=3.2, focus=6.9)


def tunfield():
    light((40, 0, -60), 3.2)
    sky()
    K.ground(80, C['grass2'], lump=0.2)
    # paddies: a grid of flooded plots
    for i, x0 in enumerate((-3.2, -1.0, 1.2)):
        for j, y0 in enumerate((-3.0, -1.0, 1.0)):
            K.paddy(x0, y0, x0 + 2.0, y0 + 1.8, seed=i * 3 + j, rice=(i + j) % 3 != 1)
    # a raised earth road behind the paddies
    K.box((0, 3.3, 0.08), (14, 0.7, 0.16), clay(C['soil'], rough=1, bump=1.2), bevel=0.06)
    hat = dict(hat='bamboo', shirt=C['burlap'], pants=C['burlap2'])
    K.person((-2.1, -2.2, 0), 0.4, pose='bend', lean=0.75, outfit=hat, seed=21, look=(0, -0.5))
    K.person((0.2, -1.6, 0), -0.3, pose='bend', lean=0.8, outfit=dict(hat='bamboo', shirt=C['grey']), seed=22, look=(0, -0.5))
    K.person((2.3, -0.4, 0), 0.9, pose='dig', holding='hoe', lean=0.3, outfit=hat, seed=23)
    K.person((-0.9, 0.6, 0), 2.6, pose='bend', lean=0.75, outfit=hat, seed=24, look=(0, -0.5))
    red = dict(shirt=C['red'], sleeve=C['navy'], pants=C['navy'], hat='band')
    for k, x in enumerate((-1.6, -0.9)):
        K.person((x, 3.3, 0.16), -math.pi / 2, pose='spear', holding='spear', outfit=red, seed=25 + k, expr='calm')
    # the stockade on a hill far off
    K.hill((3.5, 12, -1.6), (4.5, 3.2, 2.6), '#8BA170')
    K.stockade((3.5, 11.4, 0.95), n=18, spacing=0.17, h=1.2, banner_font=FONT).scale = (0.7, 0.7, 0.7)
    far_hills(20, seed=8, n=8, spread=40)
    scatter_trees([-6, -4.5, 5.5, 7], 4, 7, seed=5)
    K.bamboo((-5, 2.6, 0), n=7, seed=9)
    clouds(y=30, seed=2, zr=(9, 15))
    K.grass(-5, -7, 5, -3.2, n=900, seed=2)
    K.flowers(-4, -6.5, 4, -3.4, n=25, seed=2)
    K.area((-5, -7, 6), (0, 0, 0), 400, 8)
    K.camera((0.2, -7.2, 2.6), (0.2, 1.0, 1.5), lens=36, fstop=4, focus=6.0)


def edict():
    light((45, 0, -30), 2.8)
    sky()
    K.ground(60, '#A99068', lump=0.06)
    K.box((0, 0, 0.0), (8, 5, 0.05), clay('#B8A788', rough=1, bump=1.4), bevel=0.02)
    # a yamen hall: red pillars, white walls, big roof
    hall = K.empty((0, 2.6, 0))
    K.box((0, 0, 0.15), (4.6, 2.0, 0.3), clay(C['stone']), parent=hall, bevel=0.04)
    K.box((0, 0.3, 1.2), (4.0, 1.2, 1.8), clay(C['plaster']), parent=hall, bevel=0.04)
    for x in (-1.8, -0.9, 0.9, 1.8):
        K.cyl((x, -0.55, 1.2), 0.1, 1.8, clay('#9B3D2E'), parent=hall, sub=0, bevel=0.03)
    K.box((0, -0.3, 1.0), (1.2, 0.06, 1.4), clay('#6E271D'), parent=hall, bevel=0.02)
    K.hip_roof((0, 2.6, 2.1), 4.4, 2.0, 1.0, clay(C['tile']), overhang=0.45)
    K.box((0, 2.6 - 0.62, 2.35), (1.1, 0.05, 0.34), clay('#2F2A26'), bevel=0.01)
    K.text3d('开平县', (0, 2.6 - 0.66, 2.35), 0.26, clay(C['gold']), FONT)
    for sx in (-1, 1):
        K.sphere((sx * 1.4, 1.2, 0.45), 0.32, clay(C['stone']), scale=(0.8, 1, 1.3))
        K.sphere((sx * 1.4, 1.2, 0.9), 0.2, clay(C['stone']))
    # a dais, the official with the decree and two attendants
    K.box((0, 0.9, 0.12), (2.2, 1.0, 0.24), clay(C['stone2']), bevel=0.04)
    K.person((0, 0.9, 0.24), 0, pose='hold_scroll', holding='scroll', outfit=dict(shirt=C['blue'], sleeve=C['blue'], hat='qing', robe=True), seed=31, scale=1.1, expr='calm')
    for sx in (-1, 1):
        K.person((sx * 0.8, 1.1, 0.24), sx * -0.2, pose='spear', holding='spear', outfit=dict(shirt=C['navy'], sleeve=C['navy'], pants=C['navy'], hat='qing'), seed=32 + sx, expr='calm')
    # villagers listening, seen from behind
    rr = random.Random(3)
    for k, (x, y) in enumerate(((-1.5, -0.8), (-0.6, -1.1), (0.5, -1.0), (1.4, -0.7), (-1.0, -2.0), (0.9, -2.1), (2.1, -1.8))):
        K.person((x, y, 0), math.pi + rr.uniform(-0.3, 0.3), pose='stand', outfit=dict(hat=rr.choice(['band', 'bamboo', None]), shirt=rr.choice([C['burlap'], C['burlap2'], C['grey']])), seed=40 + k, look=(rr.uniform(-0.3, 0.3), 0))
    K.bamboo((-3.6, 2.5, 0), n=6, seed=31)
    K.bamboo((3.7, 2.2, 0), n=6, seed=32)
    far_hills(14, seed=11)
    clouds(seed=3)
    K.area((-3, -6, 5), (0, 1, 1), 450, 6)
    K.camera((0.9, -6.2, 2.5), (0.1, 1.0, 1.45), lens=40, fstop=3.5, focus=5.6)


def cangcheng():
    light((50, 0, -45), 3.0)
    sky()
    K.ground(70, C['grass'], lump=0.15)
    K.box((0, -3.5, 0.0), (1.6, 7, 0.06), clay(C['soil'], rough=1, bump=1.2), bevel=0.03)
    K.city_wall((0, 0, 0), length=11, h=1.8, gate_font=FONT, gate_text='苍城')
    # roofs peeking over the wall
    rr = random.Random(4)
    for k in range(9):
        x = -5 + k * 1.25 + rr.uniform(-0.2, 0.2)
        if abs(x) < 1.3:
            continue
        K.house((x, 2.2 + rr.uniform(0, 1.5), 0), w=1.0, d=0.9, h=1.6 + rr.uniform(0, 0.5), door=False)
    far_hills(16, seed=21)
    scatter_trees([-5.5, -4.0, 4.2, 5.6], -1.8, -0.8, seed=6)
    # townsfolk
    K.person((-0.4, -1.6, 0), math.pi - 0.3, pose='carry', outfit=dict(hat='bamboo'), seed=51)
    K.person((0.6, -2.4, 0), 0.4, pose='point', outfit=dict(shirt=C['jade'], hat='band'), seed=52)
    K.person((0.1, -2.7, 0), -0.6, pose='stand', outfit=dict(shirt=C['burlap2'], hat=None), seed=53)
    K.person((-1.6, -3.3, 0), 0.6, pose='wave', outfit=dict(shirt=C['blue'], hat='band'), seed=54)
    # a little cart
    cart = K.empty((1.7, -1.4, 0), (0, 0, 0.5))
    K.box((0, 0, 0.45), (0.9, 0.6, 0.2), clay(C['wood']), parent=cart, bevel=0.03)
    for sx in (-1, 1):
        K.torus((0, sx * 0.34, 0.3), 0.26, 0.04, clay(C['wood2']), parent=cart, rot=(math.radians(90), 0, 0))
    for k in range(4):
        K.sphere((-0.25 + k * 0.17, 0, 0.62), 0.12, clay(C['straw']), parent=cart, lump=0.02)
    clouds(seed=4)
    K.grass(-5, -7.5, 5, -1.2, n=1000, seed=4, avoid=(0, 0.85))
    K.flowers(-4, -7, 4, -1.5, n=30, seed=4)
    K.pebbles(-0.8, -7, 0.8, -1, n=25, seed=4)
    K.area((-4, -7, 5), (0, 0, 1), 500, 7)
    K.camera((0.0, -8.4, 1.0), (0, 0, 2.1), lens=36, fstop=3.5, focus=6.2)


def chikan():
    light((30, 0, 55), 3.4, '#FFC995')
    sky()
    # the river in front, the red-earth bank and the arcade street on it
    K.water((0, -4, -0.25), (40, 10, 0.1), '#6E978E')
    bank = clay(C['redearth'], rough=1, bump=1.4, mottle=0.22)
    SL = 1.0
    K.box((0, 2.5, SL / 2 - 0.3), (40, 6, SL + 0.6), bank, bevel=0.2)
    for k, (z, col) in enumerate(((0.05, '#9A4A33'), (0.38, '#B25E40'), (0.72, '#A5543A'))):
        t = K.tube([(-20, -0.45 + k * 0.02, z), (20, -0.45 + k * 0.02, z)], 0.2, clay(col, rough=0.9, bump=1.2, mottle=0.25))
        t.data.splines[0].order_u = 2
    K.box((0, 0.6, SL), (40, 2.4, 0.08), clay('#B9A58A', rough=1, bump=1.0), bevel=0.02)
    cols = [C['ochre'], '#E2C9A0', '#CFA27A', '#D9BE8E', '#C9B49A', '#E3B98F', '#D7B48A']
    for k in range(9):
        x = -6 + k * 1.3
        K.qilou((x, 1.4, SL + 0.04), w=1.3, floors=2 + (k % 3 == 1), color=cols[k % len(cols)], seed=k)
    # steps down to the water
    for k in range(6):
        K.box((-1.6, -0.55 - k * 0.2, SL - 0.1 - k * 0.2), (0.8, 0.28, 0.12), clay(C['stone']), bevel=0.02)
    K.boat((-2.3, -1.9, -0.18), 1.1, 0.1)
    K.boat((2.4, -3.4, -0.18), 0.95, -0.2, canopy=True)
    K.person((-2.3, -1.9, 0.0), 0.4, pose='carry', outfit=dict(hat='bamboo'), seed=61, scale=0.9)
    K.person((-0.9, -0.3, 1.04), math.pi + 0.4, pose='stand', outfit=dict(shirt=C['blue'], hat=None), seed=62)
    K.person((0.4, -0.2, 1.04), -0.2, pose='point', outfit=dict(shirt=C['white'], hat='band'), seed=63)
    K.person((1.3, 0.5, 1.04), 0.5, pose='carry', outfit=dict(shirt=C['burlap'], hat='bamboo'), seed=64)
    K.person((-3.4, 0.4, 1.04), 0.2, pose='wave', outfit=dict(shirt=C['jade'], hat=None), seed=65)
    far_hills(18, seed=31)
    clouds(seed=5)
    K.area((4, -7, 4), (0, 0, 1), 500, 7, '#FFE1C0')
    K.camera((0.3, -7.6, 2.6), (0.0, 0.8, 2.3), lens=36, fstop=4, focus=7.4)


# 三埠 from above: the film's 2D labels sit on these exact coordinates (px of a 1080x1920 frame)
RIVER_MAIN = [[-60, 900], [200, 940], [420, 900], [560, 930], [760, 960], [1140, 920]]
RIVER_TRIB = [[560, 930], [600, 1080], [540, 1240], [600, 1400], [580, 1600]]


def px(p):
    return ((p[0] - 540) / 100, (960 - p[1]) / 100)


def _seg_dist(p, a, b):
    ax, ay = a; bx, by = b; x, y = p
    dx, dy = bx - ax, by - ay
    t = max(0, min(1, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy)))
    return math.hypot(x - ax - t * dx, y - ay - t * dy)


def river_dist(p):
    d = min(_seg_dist(p, px(a), px(b)) - 0.6 for a, b in zip(RIVER_MAIN, RIVER_MAIN[1:]))
    return min(d, min(_seg_dist(p, px(a), px(b)) - 0.35 for a, b in zip(RIVER_TRIB, RIVER_TRIB[1:])))


def river_curve(points, width):
    """a river as a flattened clay tube along the film's coordinates"""
    o = K.tube([(*px(p), 0.0) for p in points], width / 2, K.water_mat('#6E978E'))
    o.scale = (1, 1, 0.04)
    return o


def sanbu():
    light((55, 0, -30), 3.0)
    K.box((0, 0, -0.1), (12, 21, 0.2), clay('#8FA46E', rough=1, bump=1.2, mottle=0.25), bevel=0)
    for pts, w in ((RIVER_MAIN, 1.3), (RIVER_TRIB, 0.8)):
        r = river_curve(pts, w + 0.25)
        r.location.z = 0.01
        r.data.materials[0] = clay('#B49A6C', rough=1, bump=1.0)  # sandy banks
        r2 = river_curve(pts, w)
        r2.location.z = 0.03
    rr = random.Random(12)
    roofs = ['#9C6B52', '#8A8F92', '#B07A5A', '#7E8286', '#A8836A']
    walls = [C['plaster'], C['ochre'], '#D9C4A2']
    placed = []
    tries = 0
    while len(placed) < 150 and tries < 5000:
        tries += 1
        x, y = rr.uniform(-5.6, 5.6), rr.uniform(-9.4, 6.4)
        if river_dist((x, y)) < 0.25 or any(math.hypot(x - a, y - b) < 0.62 for a, b in placed):
            continue
        placed.append((x, y))
        if rr.random() < 0.2:
            K.tree((x, y, 0), s=0.45, seed=rr.randint(0, 999))
        else:
            K.house((x, y, 0), w=rr.uniform(0.45, 0.6), d=rr.uniform(0.35, 0.45), h=rr.uniform(0.25, 0.45), wall=rr.choice(walls), roof=rr.choice(roofs), rot=rr.uniform(-0.2, 0.2) + rr.choice([0, math.pi / 2]), door=False)
    for p, rot in (((300, 930), 0.1), ((760, 955), -0.1), ((585, 1120), 1.4), ((150, 930), 0.0)):
        x, y = px(p)
        K.boat((x, y, 0.05), 0.28, rot)
    bpy.ops.object.camera_add(location=(0, 0, 30))
    cam = bpy.context.object
    cam.data.type = 'ORTHO'
    cam.data.sensor_fit = 'VERTICAL'
    cam.data.ortho_scale = 19.2
    bpy.context.scene.camera = cam
    K.world('#EAD5B0', 0.7)


def y1993():
    light((40, 0, 40), 3.0, '#FFE0B5')
    sky()
    K.water((0, 0, -0.15), (60, 7, 0.1), '#6E978E')
    K.box((0, -5.5, -0.1), (60, 4, 0.4), clay('#B8A788', rough=1, bump=1.2), bevel=0.06)
    K.box((0, 7, -0.1), (60, 7, 0.4), clay('#9AA77E', rough=1, bump=1.2), bevel=0.06)
    # the far bank: arcade street in front of new blocks
    cols = [C['ochre'], '#E2C9A0', '#CFA27A', '#D9BE8E']
    for k in range(9):
        K.qilou((-5.2 + k * 1.3, 4.0, 0.1), w=1.3, floors=2, color=cols[k % 4], seed=k + 20)
    rr = random.Random(5)
    for k in range(10):
        x = -6.5 + k * 1.45 + rr.uniform(-0.2, 0.2)
        K.modern_block((x, 6.2 + rr.uniform(0, 1.6), 0.1), rr.uniform(1.0, 1.4), 1.0, rr.uniform(3.0, 6.5), rr.choice(['#D8D2C4', '#C9C2B2', '#E4DCCB', '#BFC7C4', '#D6C7AE']))
    # a bridge with a big arch
    deck = clay('#C9C1B1', rough=0.9)
    BX = 2.8
    K.box((BX, 0.0, 1.0), (0.9, 8.0, 0.16), deck, bevel=0.04)
    pts = [(0, -3.4 + 6.8 * i / 16, 1.0 + 1.5 * math.sin(math.pi * i / 16)) for i in range(17)]
    for sx in (-1, 1):
        K.tube([(BX + sx * 0.42, y, z) for (_, y, z) in pts], 0.07, clay('#B8483A', rough=0.6))
        for i in range(2, 16, 2):
            _, y, z = pts[i]
            K.cyl((BX + sx * 0.42, y, (1.0 + z) / 2), 0.02, z - 1.0, clay('#EDE6D8'))
    for y in (-3.4, 3.4):
        K.box((BX, y, 0.45), (1.0, 0.5, 1.0), clay(C['stone']), bevel=0.04)
    # celebrating people on the near bank
    K.person((-1.4, -4.2, 0.1), 0.3, pose='wave', outfit=dict(shirt='#C24B3A', pants=C['navy'], hat=None, beard=False), seed=71)
    K.person((-0.6, -4.6, 0.1), -0.1, pose='wave', outfit=dict(shirt='#E8E1D2', pants=C['navy'], hat=None), seed=72)
    K.person((0.5, -4.3, 0.1), -0.4, pose='point', outfit=dict(shirt=C['blue'], pants=C['grey'], hat=None, beard=False), seed=73)
    K.person((1.4, -4.8, 0.1), -0.5, pose='stand', outfit=dict(shirt='#D9A441', pants=C['navy'], hat=None), seed=74)
    for x in (-2.6, 2.6):
        K.cyl((x, -3.9, 0.7), 0.025, 1.4, clay(C['wood2']))
        K.sphere((x, -3.9, 1.3), 0.16, clay('#C8372B', gloss=True), scale=(1, 1, 0.85))
    clouds(seed=6)
    K.grass(-6, -7.5, 6, -3.8, n=700, seed=6)
    K.area((-5, -7, 5), (0, 0, 1), 400, 8)
    K.camera((-1.6, -9.2, 1.9), (0.6, 1.0, 2.6), lens=33, fstop=4, focus=5.0)


def towers():
    light((22, 0, 60), 3.6, '#FFC48E')
    sky()
    K.ground(80, C['grass2'], lump=0.18)
    for i, x0 in enumerate((-3.6, -1.3, 1.0, 3.3)):
        for j, y0 in enumerate((-3.6, -1.8)):
            K.paddy(x0, y0, x0 + 2.1, y0 + 1.6, seed=40 + i * 2 + j, rice=True)
    K.box((0.2, -0.1, 0.05), (14, 0.6, 0.1), clay(C['soil'], rough=1, bump=1.2), bevel=0.04)
    # the village: low houses with diaolou rising among them
    for k, (x, y, h, crown, col) in enumerate(((-2.8, 3.0, 4.2, 'dome', '#D9D2C2'), (-0.6, 4.4, 5.2, 'roof', '#CFC6B4'), (1.6, 3.2, 4.6, 'dome', '#E0D6C2'), (3.6, 4.8, 3.8, 'roof', '#C9C0AE'))):
        K.diaolou((x, y, 0), h=h, crown=crown, color=col, seed=k)
    rr = random.Random(8)
    for k in range(12):
        x, y = -5 + k * 0.95 + rr.uniform(-0.2, 0.2), 1.8 + rr.uniform(0, 1.4)
        K.house((x, y, 0), w=0.9, d=0.8, h=0.7, rot=rr.uniform(-0.1, 0.1), door=True)
    for x in (-5.2, 5.0):
        K.bamboo((x, 2.2, 0), n=7, seed=int(x * 3) + 90, h=3.0)
    scatter_trees([-4.2, 0.6, 4.4], 6, 7.5, seed=14)
    far_hills(20, seed=41, n=8, spread=40)
    # a returning overseas Chinese with a suitcase, and a farmer who looks up
    K.person((1.1, -3.9, 0.0), 0.35, pose='carry', holding='suitcase', outfit=dict(shirt=C['suit'], sleeve=C['suit'], pants=C['suit'], hat='trilby', beard=False), seed=81)
    K.person((-2.4, -2.6, 0), 0.6, pose='wave', outfit=dict(hat='bamboo'), seed=82)
    K.person((2.2, -2.9, 0), -0.4, pose='bend', lean=0.7, outfit=dict(hat='bamboo', shirt=C['grey']), seed=83, look=(0, -0.4))
    clouds(y=30, seed=7, zr=(10, 16))
    K.grass(-6, -8, 6, -3.8, n=1000, seed=7)
    K.flowers(-5, -7.5, 5, -4, n=30, seed=7)
    K.area((3, -8, 3), (1, -3.9, 0.7), 300, 4, '#FFD7B0')
    K.camera((0.0, -9.0, 1.9), (0.0, 2.0, 3.3), lens=34, fstop=4, focus=4.5)


SCENES = dict(hook=hook, tunfield=tunfield, edict=edict, cangcheng=cangcheng, chikan=chikan, sanbu=sanbu, y1993=y1993, towers=towers)

if __name__ == '__main__':
    name, out = sys.argv[1], sys.argv[2]
    draft = len(sys.argv) > 3 and sys.argv[3] == 'draft'
    K.reset()
    K.render_setup(360 if draft else 1080, 640 if draft else 1920, 12 if draft else 40)
    SCENES[name]()
    bpy.context.scene.render.filepath = out
    bpy.ops.render.render(write_still=True)
