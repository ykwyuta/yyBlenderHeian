"""夜の灯り：篝火と常夜灯（部品v71、モデルv85）

使い方：
    blender --background heian_daidairi_detail_v84.blend \\
        --python build_refine_v85.py

モデルv84を開き、夜の灯り（篝火6基・常夜灯4基）を置いて
heian_daidairi_detail_v85.blend として保存する。

内容（2026-12-06）：
- 利用者の提案 `docs/proposal/01_non-building-enrichment.md`
  の E6「生活の気配（人以外）」の残件「灯火」。炊煙（v82）・
  干し物（v83）・轍と水たまり（v84）・鳥（v77）は済み。
  筏と小舟は置く水面がまだ無いため後の回に残す
- 提案は「貴族邸の灯台・寺の常夜灯・門の篝火を光源つきで
  置く。v5の石灯籠に火を入れる」。ただし市街の石灯籠187基は
  v84で確認済みのとおり火袋が石の無垢の箱で、中に火を入れて
  も隠れて見えない。そのため既存の灯籠には手を入れず、火が
  見える形の灯りを新規に作る別案とした
- 篝火6基：朱雀門の南の両脇2基、応天門の南の両脇2基、
  建礼門の南の両脇2基。石の台＋木の柱（高さ2.6m）＋鉄の
  火籠（8本の縦桟と上下の輪で組んだ籠、火が見える）＋
  炎（発光素材）＋点光源。籠の頂点は約3.3m、炎の先端は
  約3.55m
- 常夜灯4基：東寺・西寺の堂の南面の両脇に各2基。石の台座＋
  軸＋四隅の柱だけの開いた火袋（火が見える）＋炎＋石の
  笠＋金の宝珠＋点光源。高さは約2.4m
- 点光源は1基あたり1つ（篝火60W・常夜灯40W、暖色、
  影なし）。昼の画では炎の発光だけが小さく見え、夜の画で
  灯りとして効く。常設の景観のため日常の画にも出る
- 建物ではないため、朝庭・内裏南庭・宴の松原には触れない。
  E8・E9・E10には手をつけていない。E9は利用者の判断待ちの
  選択制のため対象外とした
- 新規分は新規コレクション COL_62_ExteriorRefine58、
  evidence=procedural_life（E6 の扱いどおり）
"""

import bpy
import math
import mathutils
import random

SRC = "/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v84.blend"
DST = "/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v85.blend"

random.seed(818)

# ---- 素材 ----
def get_mat(name):
    return bpy.data.materials.get(name)

mat_stone = get_mat("MAT_Stone")
mat_wood = get_mat("MAT_WoodDark")
mat_iron = get_mat("MAT_IronDark")
mat_gold = get_mat("MAT_Gold")
assert mat_stone and mat_wood and mat_iron and mat_gold, "base mats missing"

mat_flame = bpy.data.materials.get("MAT_Flame")
if mat_flame is None:
    mat_flame = bpy.data.materials.new("MAT_Flame")
    mat_flame.use_nodes = True
    bsdf = mat_flame.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.35, 0.08, 0.01, 1.0)
    bsdf.inputs["Emission Color"].default_value = (1.0, 0.38, 0.05, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 4.0
    bsdf.inputs["Roughness"].default_value = 0.6

# ---- 共有メッシュ（from_pydata のみ。bpy.ops は使わない） ----
def box_mesh(name, sx, sy, sz):
    """中心原点の直方体メッシュ（辺 sx, sy, sz）"""
    hx, hy, hz = sx / 2.0, sy / 2.0, sz / 2.0
    verts = []
    for dx in (-hx, hx):
        for dy in (-hy, hy):
            for dz in (-hz, hz):
                verts.append((dx, dy, dz))
    quads = ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1),
             (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))
    m = bpy.data.meshes.new(name)
    m.from_pydata(verts, [], list(quads))
    return m

def cone_mesh(name, radius, height, segments=8):
    """底面中心が原点、頂点が +Z の円錐メッシュ"""
    verts = [(0.0, 0.0, height)]
    for j in range(segments):
        a = 2.0 * math.pi * j / segments
        verts.append((radius * math.cos(a), radius * math.sin(a), 0.0))
    tris = []
    for j in range(segments):
        tris.append((0, 1 + j, 1 + (j + 1) % segments))
    tris.append(tuple(range(1, segments + 1))[::-1])
    m = bpy.data.meshes.new(name)
    m.from_pydata(verts, [], tris)
    return m

def add_box_to_mesh(verts, quads, center, size, rot_z=0.0, tilt=0.0):
    """verts/quads へ直方体を1つ追加する（Z軸回転＋X軸傾き付き）。
    傾きは回転中心（ボックス中心）まわり。"""
    hx, hy, hz = size[0] / 2.0, size[1] / 2.0, size[2] / 2.0
    base = len(verts)
    cz, sz = math.cos(rot_z), math.sin(rot_z)
    cx, sx = math.cos(tilt), math.sin(tilt)
    for dx in (-hx, hx):
        for dy in (-hy, hy):
            for dz in (-hz, hz):
                # X軸まわりの傾き
                y1 = dy * cx - dz * sx
                z1 = dy * sx + dz * cx
                # Z軸まわりの回転
                x2 = dx * cz - y1 * sz
                y2 = dx * sz + y1 * cz
                verts.append((center[0] + x2, center[1] + y2, center[2] + z1))
    quads.extend([
        (base + 0, base + 1, base + 3, base + 2),
        (base + 4, base + 6, base + 7, base + 5),
        (base + 0, base + 4, base + 5, base + 1),
        (base + 2, base + 3, base + 7, base + 6),
        (base + 0, base + 2, base + 6, base + 4),
        (base + 1, base + 5, base + 7, base + 3),
    ])

def basket_mesh():
    """篝火の火籠：8本の縦桟（下すぼまり・上広がり）＋上下の輪＋底板。
    原点は籠の底面中心、Zは 0〜0.38。"""
    verts, quads = [], []
    # 底板（8角形の平らな板、厚さ0.03）
    n = 8
    r0 = 0.17
    base = len(verts)
    for j in range(n):
        a = 2.0 * math.pi * j / n
        verts.append((r0 * math.cos(a), r0 * math.sin(a), 0.0))
    for j in range(n):
        a = 2.0 * math.pi * j / n
        verts.append((r0 * math.cos(a), r0 * math.sin(a), 0.03))
    quads.append(tuple(range(base, base + n))[::-1])
    quads.append(tuple(range(base + n, base + 2 * n)))
    for j in range(n):
        k = (j + 1) % n
        quads.append((base + j, base + k, base + n + k, base + n + j))
    # 縦桟8本：下は半径0.15、上が半径0.33へ外へ傾く
    for j in range(n):
        a = 2.0 * math.pi * j / n + math.pi / n
        mid_r = 0.24
        # 傾きは半径方向へ外向き：add_box_to_mesh は局所X軸まわりに
        # 傾けてからZ回転させるため、回転角は a - 90度、傾きは負
        tilt = -math.atan2(0.33 - 0.15, 0.38)
        cx = mid_r * math.cos(a)
        cy = mid_r * math.sin(a)
        add_box_to_mesh(verts, quads, (cx, cy, 0.19), (0.045, 0.045, 0.42),
                        rot_z=a - math.pi / 2.0, tilt=tilt)
    # 上の輪：半径0.33の8角形の輪（8本の短い桟で近似）
    for j in range(n):
        a = 2.0 * math.pi * j / n
        a2 = 2.0 * math.pi * (j + 0.5) / n
        mx = 0.33 * math.cos(a2)
        my = 0.33 * math.sin(a2)
        seg_len = 2.0 * 0.33 * math.sin(math.pi / n) + 0.05
        add_box_to_mesh(verts, quads, (mx, my, 0.375), (seg_len, 0.05, 0.05),
                        rot_z=a2 + math.pi / 2.0)
    m = bpy.data.meshes.new("BasketCage")
    m.from_pydata(verts, [], quads)
    m.materials.append(mat_iron)
    m.update()
    return m

def lantern_frame_mesh():
    """常夜灯の火袋の枠：下板・上板・四隅の柱。原点は下板の底面中心。
    Zは 0〜0.62（下板0.06＋柱0.5＋上板0.06）。"""
    verts, quads = [], []
    add_box_to_mesh(verts, quads, (0.0, 0.0, 0.03), (0.55, 0.55, 0.06))
    add_box_to_mesh(verts, quads, (0.0, 0.0, 0.59), (0.55, 0.55, 0.06))
    for sx in (-0.22, 0.22):
        for sy in (-0.22, 0.22):
            add_box_to_mesh(verts, quads, (sx, sy, 0.36), (0.07, 0.07, 0.5))
    m = bpy.data.meshes.new("LanternFrame")
    m.from_pydata(verts, [], quads)
    m.materials.append(mat_stone)
    m.update()
    return m

# 共有メッシュを作る
mesh_base = box_mesh("FireBase", 0.6, 0.6, 0.3)      # 篝火の台
mesh_base.materials.append(mat_stone)
mesh_pole = box_mesh("FirePole", 0.18, 0.18, 2.6)    # 篝火の柱
mesh_pole.materials.append(mat_wood)
mesh_basket = basket_mesh()
mesh_flame = cone_mesh("FlameCone", 0.20, 0.60, 8)   # 篝火の炎
mesh_flame.materials.append(mat_flame)
mesh_flame_s = cone_mesh("FlameConeSmall", 0.15, 0.45, 8)  # 常夜灯の炎
mesh_flame_s.materials.append(mat_flame)
mesh_lbase = box_mesh("LanternBase", 0.8, 0.8, 0.35)  # 常夜灯の台座
mesh_lbase.materials.append(mat_stone)
mesh_shaft = box_mesh("LanternShaft", 0.28, 0.28, 1.0)  # 常夜灯の軸
mesh_shaft.materials.append(mat_stone)
mesh_frame = lantern_frame_mesh()
mesh_roof = cone_mesh("LanternRoof", 0.55, 0.30, 4)  # 常夜灯の笠（四角錐）
mesh_roof.materials.append(mat_stone)
# 宝珠（8面体）
oct_verts = [(0.09, 0, 0), (-0.09, 0, 0), (0, 0.09, 0),
             (0, -0.09, 0), (0, 0, 0.09), (0, 0, -0.09)]
oct_faces = [(0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4),
             (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)]
mesh_jewel = bpy.data.meshes.new("LanternJewel")
mesh_jewel.from_pydata(oct_verts, [], oct_faces)
mesh_jewel.materials.append(mat_gold)
mesh_jewel.update()
for m in (mesh_base, mesh_pole, mesh_flame, mesh_flame_s,
          mesh_lbase, mesh_shaft, mesh_roof):
    m.update()
print("MESHES ok verts basket=%d frame=%d" % (
    len(mesh_basket.vertices), len(mesh_frame.vertices)), flush=True)

# ---- 既存オブジェクトとの衝突判定（ワールド座標のバウンディングボックス） ----
def world_bbox2d(ob):
    mw = ob.matrix_world
    xs, ys = [], []
    for c in ob.bound_box:
        v = mw @ mathutils.Vector(c)
        xs.append(v.x)
        ys.append(v.y)
    return min(xs), max(xs), min(ys), max(ys)

def world_zrange(ob):
    mw = ob.matrix_world
    zs = [(mw @ mathutils.Vector(c)).z for c in ob.bound_box]
    return min(zs), max(zs)

blockers = []
for ob in bpy.data.objects:
    if ob.type != 'MESH':
        continue
    z0, z1 = world_zrange(ob)
    if z1 <= 0.15 or z0 > 3.8:
        continue  # 地面の薄板と、灯りの高さより上にある物は無視
    if ob.name.startswith(("ROAD_", "CITY_SuzakuRoad", "CITY_SuzakuDitch")):
        continue  # 道路・側溝の面は台座の下になるので無視
    x0, x1, y0, y1 = world_bbox2d(ob)
    if x1 - x0 < 0.05 and y1 - y0 < 0.05:
        continue
    blockers.append((ob.name, x0, x1, y0, y1))
print("BLOCKERS=%d" % len(blockers), flush=True)

def overlaps(x0, x1, y0, y1, margin=0.4):
    for (nm, bx0, bx1, by0, by1) in blockers:
        if (x0 - margin < bx1 and x1 + margin > bx0 and
                y0 - margin < by1 and y1 + margin > by0):
            return nm
    return None

def find_spot(cx, cy, half=0.45):
    """候補位置とその周辺の予備位置から空いた場所を探す"""
    for dx, dy in [(0, 0), (0, -4), (0, 4), (-4, 0), (4, 0),
                   (0, -8), (-4, -4), (4, -4)]:
        x, y = cx + dx, cy + dy
        hit = overlaps(x - half, x + half, y - half, y + half)
        if hit is None:
            return x, y, None
    return cx, cy, overlaps(cx - half, cx + half, cy - half, cy + half)

col = bpy.data.collections.new("COL_62_ExteriorRefine58")
bpy.context.scene.collection.children.link(col)

def new_obj(name, mesh, loc, scale=(1.0, 1.0, 1.0), rot_z=0.0):
    ob = bpy.data.objects.new(name, mesh)
    ob.location = loc
    ob.scale = scale
    if rot_z:
        ob.rotation_euler = (0.0, 0.0, rot_z)
    ob["evidence"] = "procedural_life"
    col.objects.link(ob)
    return ob

def new_light(name, loc, energy):
    ld = bpy.data.lights.new(name, 'POINT')
    ld.energy = energy
    ld.color = (1.0, 0.5, 0.18)
    ld.use_shadow = False
    ob = bpy.data.objects.new(name, ld)
    ob.location = loc
    ob["evidence"] = "procedural_life"
    col.objects.link(ob)
    return ob

# ---- 篝火6基 ----
# 朱雀門の南の両脇、応天門の南の両脇、建礼門の南の両脇
KAGARIBI_SPOTS = [
    ("SUZAKU_E", 22.0, -10.0),
    ("SUZAKU_W", -22.0, -10.0),
    ("OTENMON_E", 24.0, 168.0),
    ("OTENMON_W", -24.0, 168.0),
    ("KENREIMON_E", 292.0, 660.0),
    ("KENREIMON_W", 268.0, 660.0),
]
placed_k = []
skipped_k = []
for tag, cx, cy in KAGARIBI_SPOTS:
    x, y, hit = find_spot(cx, cy)
    if hit is not None:
        skipped_k.append((tag, hit))
        print("SKIP kagaribi %s blocked by %s" % (tag, hit), flush=True)
        continue
    s = random.uniform(0.95, 1.05)
    new_obj("KAGARIBI_%s_Base" % tag, mesh_base, (x, y, 0.15), (s, s, s))
    new_obj("KAGARIBI_%s_Pole" % tag, mesh_pole, (x, y, 1.6), (s, s, s))
    new_obj("KAGARIBI_%s_Basket" % tag, mesh_basket, (x, y, 2.9), (s, s, s))
    new_obj("KAGARIBI_%s_Flame" % tag, mesh_flame,
            (x, y, 2.95), (s, s, s))
    new_light("KAGARIBI_%s_Light" % tag, (x, y, 3.15), 60.0)
    placed_k.append((tag, x, y))
    print("PLACED KAGARIBI %s at (%.1f, %.1f)" % (tag, x, y), flush=True)

# ---- 常夜灯4基 ----
# 東寺・西寺の堂の南面の両脇に各2基
JOYATO_SPOTS = [
    ("TOJI_E", 492.0, -3818.0),
    ("TOJI_W", 468.0, -3818.0),
    ("SAIJI_E", -468.0, -3818.0),
    ("SAIJI_W", -492.0, -3818.0),
]
placed_j = []
skipped_j = []
for tag, cx, cy in JOYATO_SPOTS:
    x, y, hit = find_spot(cx, cy)
    if hit is not None:
        skipped_j.append((tag, hit))
        print("SKIP joyato %s blocked by %s" % (tag, hit), flush=True)
        continue
    new_obj("JOYATO_%s_Base" % tag, mesh_lbase, (x, y, 0.175))
    new_obj("JOYATO_%s_Shaft" % tag, mesh_shaft, (x, y, 0.85))
    new_obj("JOYATO_%s_Frame" % tag, mesh_frame, (x, y, 1.35))
    new_obj("JOYATO_%s_Flame" % tag, mesh_flame_s, (x, y, 1.42))
    new_obj("JOYATO_%s_Roof" % tag, mesh_roof, (x, y, 1.97),
            rot_z=math.pi / 4.0)
    new_obj("JOYATO_%s_Jewel" % tag, mesh_jewel, (x, y, 2.32))
    new_light("JOYATO_%s_Light" % tag, (x, y, 1.65), 40.0)
    placed_j.append((tag, x, y))
    print("PLACED JOYATO %s at (%.1f, %.1f)" % (tag, x, y), flush=True)

n_obj = len(col.objects)
print("KAGARIBI=%d SKIPPED_K=%d JOYATO=%d SKIPPED_J=%d OBJECTS=%d" % (
    len(placed_k), len(skipped_k), len(placed_j), len(skipped_j), n_obj),
    flush=True)
assert len(placed_k) >= 4, "too few kagaribi placed"
assert len(placed_j) >= 2, "too few joyato placed"

bpy.ops.wm.save_as_mainfile(filepath=DST)
print("SAVED_V85", flush=True)
