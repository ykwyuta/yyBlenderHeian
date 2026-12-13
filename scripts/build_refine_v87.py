"""水辺の小物：河原の小舟と筏（部品v73、モデルv87）

使い方：
    blender --background heian_daidairi_detail_v86.blend \\
        --python build_refine_v87.py

モデルv86を開き、鴨川・桂川の流れと河原に小舟と筏を置いて
heian_daidairi_detail_v87.blend として保存する。

内容（2026-12-06）：
- 利用者の提案 `docs/proposal/01_non-building-enrichment.md`
  の E6「生活の気配（人以外）」の残件「水辺の小物：堀川の
  筏、河原の小舟」。炊煙（v82）・干し物（v83）・轍と
  水たまり（v84）・灯火（v85）・鳥（v77）は済み。これで
  E6 の項目はすべてこの系譜でも実施済みになる。E8・E10
  には手をつけていない。E9 は利用者の判断待ちの選択制の
  ため対象外とした
- 堀川・西堀川運河は v81 で東市・西市の屋台列と干渉する
  ため見送り済みで、この系譜に運河の水面は無い。代わりに
  v86 でできた鴨川・桂川の流れ（上面 z=0.055）と河原
  （上面 z=0.03）に置く。筏は木材運搬の丸太筏として流れに
  浮かべ、小舟は流れに浮かぶものと河原に揚げたものの
  両方を置く（確度D、一般的な生活像からの模式）
- 小舟は長さ6m・幅1.7mの木造の小舟（両端が細く反り上がる
  船体、内側の床、腰掛け板2枚）で、1つの共有メッシュ
  （素材は既存の MAT_WoodDark と MAT_WoodLight）を全艇で
  共有する。流れに浮かぶ8艇（鴨川4・桂川4）には棹
  （長さ4mの細い竿、共有メッシュ）を添え、河原に揚げた
  6艇（鴨川3・桂川3）は少し傾けて置く
- 筏は丸太7本（長さ8m）を並べて横木2本で束ねた形で、
  1つの共有メッシュ（既存の MAT_TrunkBrown）。流れに
  4基（鴨川2・桂川2）浮かべる
- 位置は v86 の流れの蛇行（中心 x=±2290±20m、波長
  1600m）に合わせて計算し、浮かぶものは流れの幅
  （鴨川24m・桂川30m）の中、揚げたものは河原
  （x=2210〜2350／-2350〜-2210）の中に収める。向きと
  位置のばらつきは乱数（乱数種818）
- 新規分は新規コレクション COL_64_ExteriorRefine60、
  evidence=procedural_life（E6 の扱いどおり）。計26
  オブジェクト（小舟14・棹8・筏4）。建物ではないため、
  朝庭・内裏南庭・宴の松原には触れない
"""

import bpy
import math
import random

DST = "/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v87.blend"

rng = random.Random(818)

mat_dark = bpy.data.materials.get("MAT_WoodDark")
mat_light = bpy.data.materials.get("MAT_WoodLight")
mat_trunk = bpy.data.materials.get("MAT_TrunkBrown")
assert mat_dark and mat_light and mat_trunk, "materials missing"


class Builder:
    """頂点・面・面ごとの素材番号を貯めてメッシュを作る。"""

    def __init__(self):
        self.verts = []
        self.faces = []
        self.mats = []

    def add(self, verts, faces, mat_index):
        base = len(self.verts)
        self.verts.extend(verts)
        for f in faces:
            self.faces.append(tuple(base + i for i in f))
            self.mats.append(mat_index)

    def box(self, cx, cy, cz, sx, sy, sz, mat_index):
        x0, x1 = cx - sx / 2, cx + sx / 2
        y0, y1 = cy - sy / 2, cy + sy / 2
        z0, z1 = cz - sz / 2, cz + sz / 2
        v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
             (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
        f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4),
             (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        self.add(v, f, mat_index)

    def cylinder_y(self, cx, cy, cz, radius, length, mat_index, sides=8):
        v = []
        for yy in (cy - length / 2, cy + length / 2):
            for i in range(sides):
                a = 2 * math.pi * i / sides
                v.append((cx + radius * math.cos(a), yy,
                          cz + radius * math.sin(a)))
        f = []
        for i in range(sides):
            j = (i + 1) % sides
            f.append((i, j, sides + j, sides + i))
        f.append(tuple(range(sides - 1, -1, -1)))
        f.append(tuple(range(sides, 2 * sides)))
        self.add(v, f, mat_index)

    def build(self, name, materials):
        m = bpy.data.meshes.new(name)
        m.from_pydata(self.verts, [], self.faces)
        m.update()
        for mat in materials:
            m.materials.append(mat)
        for poly, mi in zip(m.polygons, self.mats):
            poly.material_index = mi
        return m


def boat_mesh():
    """長さ6mの小舟。船首は +Y。素材0=船体、素材1=床と腰掛け。"""
    b = Builder()
    # 船体の断面（y, 半幅, 舷側の高さ, 船底の半幅, 船底の高さ）
    stations = [
        (-3.0, 0.12, 0.78, 0.05, 0.50),
        (-2.2, 0.62, 0.58, 0.34, 0.14),
        (-1.2, 0.80, 0.52, 0.46, 0.06),
        (0.0, 0.85, 0.50, 0.48, 0.05),
        (1.2, 0.80, 0.52, 0.46, 0.06),
        (2.2, 0.62, 0.58, 0.34, 0.14),
        (3.0, 0.12, 0.78, 0.05, 0.50),
    ]
    # 外側：舷側の左右列と船底の左右列
    verts = []
    for (y, hw, gz, bw, bz) in stations:
        verts.append((-hw, y, gz))   # 左舷
        verts.append((hw, y, gz))    # 右舷
        verts.append((-bw, y, bz))   # 船底左
        verts.append((bw, y, bz))    # 船底右
    faces = []
    n = len(stations)
    for i in range(n - 1):
        a, c = 4 * i, 4 * (i + 1)
        faces.append((a + 0, a + 2, c + 2, c + 0))      # 左舷外側
        faces.append((a + 1, c + 1, c + 3, a + 3))      # 右舷外側
        faces.append((a + 2, a + 3, c + 3, c + 2))      # 船底
    faces.append((0, 1, 3, 2))                          # 船尾
    faces.append((4 * (n - 1) + 0, 4 * (n - 1) + 2,
                  4 * (n - 1) + 3, 4 * (n - 1) + 1))    # 船首
    b.add(verts, faces, 0)
    # 内側の床（舷側より一段低い板）
    b.box(0.0, 0.0, 0.22, 1.05, 4.4, 0.06, 1)
    # 腰掛け板2枚
    b.box(0.0, -1.1, 0.42, 1.35, 0.34, 0.06, 1)
    b.box(0.0, 1.1, 0.42, 1.35, 0.34, 0.06, 1)
    # 舷側の縁木（左右）
    b.box(-0.82, 0.0, 0.52, 0.09, 3.6, 0.07, 0)
    b.box(0.82, 0.0, 0.52, 0.09, 3.6, 0.07, 0)
    return b.build("BoatHull", [mat_dark, mat_light])


def raft_mesh():
    """丸太7本の筏。長さ8m、幅約2.6m。"""
    b = Builder()
    for i in range(7):
        x = (i - 3) * 0.38
        length = 8.0 - 0.35 * abs(i - 3)
        b.cylinder_y(x, 0.0, 0.19, 0.18, length, 0)
    # 横木2本
    for y in (-2.6, 2.6):
        b.box(0.0, y, 0.42, 2.7, 0.22, 0.12, 0)
    return b.build("LogRaft", [mat_trunk])


def pole_mesh():
    """棹。長さ4mの細い竿（原点が下端）。"""
    b = Builder()
    b.cylinder_y(0.0, 2.0, 0.0, 0.035, 4.0, 0, sides=6)
    return b.build("BoatPole", [mat_trunk])


mesh_boat = boat_mesh()
mesh_raft = raft_mesh()
mesh_pole = pole_mesh()
print("MESHES boat_v=%d raft_v=%d pole_v=%d" % (
    len(mesh_boat.vertices), len(mesh_raft.vertices),
    len(mesh_pole.vertices)), flush=True)

col = bpy.data.collections.new("COL_64_ExteriorRefine60")
bpy.context.scene.collection.children.link(col)


def new_obj(name, mesh, loc, rot_z=0.0, rot_y=0.0, scale=1.0):
    ob = bpy.data.objects.new(name, mesh)
    ob["evidence"] = "procedural_life"
    ob.location = loc
    ob.rotation_euler = (0.0, rot_y, rot_z)
    ob.scale = (scale, scale, scale)
    col.objects.link(ob)
    return ob


# v86 の流れの中心（蛇行）。Y0=-4050、波長1600m
def kamo_center(y):
    return 2290.0 + 20.0 * math.sin(2.0 * math.pi * (y + 4050.0) / 1600.0 + 0.3)


def katsura_center(y):
    return -2290.0 + 20.0 * math.sin(2.0 * math.pi * (y + 4050.0) / 1600.0 + 1.9)


# 流れに浮かぶ小舟（鴨川4艇・桂川4艇）と棹
floating = [
    ("Kamo", kamo_center, -3200.0), ("Kamo", kamo_center, -1800.0),
    ("Kamo", kamo_center, -400.0), ("Kamo", kamo_center, 900.0),
    ("Katsura", katsura_center, -2600.0), ("Katsura", katsura_center, -1100.0),
    ("Katsura", katsura_center, 300.0), ("Katsura", katsura_center, 1400.0),
]
counters = {}
for river, center_fn, y in floating:
    counters[river] = counters.get(river, 0) + 1
    idx = counters[river]
    x = center_fn(y) + rng.uniform(-4.0, 4.0)
    heading = rng.uniform(-0.18, 0.18) + (math.pi if idx % 2 == 0 else 0.0)
    scale = rng.uniform(0.9, 1.1)
    new_obj("BOAT_%s%02d" % (river, idx), mesh_boat,
            (x, y, 0.0), rot_z=heading, scale=scale)
    # 棹は船尾の脇から斜めに立てる
    px = x + 0.7 * math.cos(heading)
    py = y - 1.6 * math.cos(heading)
    pole = new_obj("BOAT_Pole_%s%02d" % (river, idx), mesh_pole,
                   (px, py, 0.05), rot_z=heading + 0.5)
    pole.rotation_euler = (math.radians(55.0), 0.0, heading + 0.5)

# 河原に揚げた小舟（鴨川3艇・桂川3艇）。京側の河原に少し傾けて
beached = [
    ("Kamo", kamo_center, -40.0, -2400.0), ("Kamo", kamo_center, -38.0, -900.0),
    ("Kamo", kamo_center, -42.0, 500.0),
    ("Katsura", katsura_center, 40.0, -1900.0),
    ("Katsura", katsura_center, 38.0, -200.0),
    ("Katsura", katsura_center, 42.0, 1100.0),
]
for river, center_fn, offset, y in beached:
    counters[river] = counters.get(river, 0) + 1
    idx = counters[river]
    x = center_fn(y) + offset + rng.uniform(-3.0, 3.0)
    assert 2210.0 < abs(x) < 2350.0, "beached boat off gravel: %s" % x
    heading = rng.uniform(-0.7, 0.7)
    tilt = rng.choice([-1, 1]) * rng.uniform(0.10, 0.20)
    new_obj("BOAT_%s%02d" % (river, idx), mesh_boat,
            (x, y, 0.10), rot_z=heading, rot_y=tilt,
            scale=rng.uniform(0.9, 1.05))

# 流れに浮かぶ筏（鴨川2基・桂川2基）
rafts = [
    ("Kamo", kamo_center, -2600.0), ("Kamo", kamo_center, 200.0),
    ("Katsura", katsura_center, -1700.0), ("Katsura", katsura_center, 800.0),
]
raft_counters = {}
for river, center_fn, y in rafts:
    raft_counters[river] = raft_counters.get(river, 0) + 1
    idx = raft_counters[river]
    x = center_fn(y) + rng.uniform(-3.0, 3.0)
    new_obj("RAFT_%s%02d" % (river, idx), mesh_raft,
            (x, y, 0.0), rot_z=rng.uniform(-0.12, 0.12))

print("OBJECTS=%d" % len(col.objects), flush=True)
assert len(col.objects) == 26, "boat/raft objects missing"

bpy.ops.wm.save_as_mainfile(filepath=DST)
print("SAVED_V87", flush=True)
