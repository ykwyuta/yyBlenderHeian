"""右京の湿地（部品v74、モデルv88）

使い方：
    blender --background heian_daidairi_detail_v87.blend \\
        --python build_refine_v88.py

モデルv87を開き、右京南西部の畑6区画に湿地を重ねて
heian_daidairi_detail_v88.blend として保存する。

内容（2026-12-06）：
- 利用者の提案 `docs/proposal/01_non-building-enrichment.md`
  の E3「河川と水路」の残件「右京の湿地」。御溝水（v73）・
  鴨川と桂川（v86）・小舟と筏（v87）は済み。堀川・西堀川
  運河は東市・西市の屋台列と干渉するため見送り済みで、
  これで E3 の項目は運河を除いてすべて実施済みになる。
  E8・E10 には手をつけていない。E9 は利用者の判断待ちの
  選択制のため対象外とした
- 提案は「右京南西部を畑・空地で埋めている部分の一部を、
  葦の湿地と水たまりに置き換える（確度D）」。既存の畑
  そのものには手を入れず（足し算方式）、京の南西の隅の
  畑6区画（W14・W15 × B6_1〜B6_3、中心 x=-2103.5/-1970.5、
  y=-3783.5/-3650.5/-3517.5、各121m四方）の上に、泥地の
  楕円と浅い水面の楕円を重ね、葦の株を水辺に植える。
  畝（上面 z=0.14）と作物の株は水面から顔を出す形になる
- 区画ごとに泥地3枚（長径60〜90m）と水面2枚（長径35〜55m）。
  泥地は新規素材 MAT_WetMud（暗い灰褐色）、水面は新規素材
  MAT_WetWater（濃い青灰色）。盤は輪郭に乱れのある28分割
  メッシュを1枚ごとに作る（初版の完全な楕円は幾何学的に
  見えたため作り直した）
- 葦は v80 の神泉苑の葦と同じ共有メッシュ ReedClump
  （MAT_ReedGreen / MAT_ReedHead）を区画ごとに40株、
  水面の縁と泥地の上に置く。大きさ1.5〜2.4倍、向きは
  乱数（乱数種818）
- 農家小屋（_Farm）と木（_Tree）のまわりには葦を置かない。
  泥地・水面の中心も小屋から離す
- 新規分は新規コレクション COL_65_ExteriorRefine61、
  evidence=procedural_env（v86 の川と同じ扱い）。
  計270オブジェクト（泥地18・水面12・葦240）。
  建物ではないため、朝庭・内裏南庭・宴の松原には触れない
"""

import bpy
import math
import random

DST = "/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v88.blend"

rng = random.Random(818)

mat_water = None
for m in bpy.data.materials:
    if m.name.startswith("MAT_Water"):
        mat_water = m
        break
assert mat_water, "water material missing"
reed_mesh = bpy.data.meshes.get("ReedClump")
assert reed_mesh, "ReedClump mesh missing"

# 湿地にする畑6区画（右京南西の隅）。名前で存在を確認する
PLOTS = [
    "CTY_W15_B6_3", "CTY_W14_B6_3",
    "CTY_W15_B6_2", "CTY_W14_B6_2",
    "CTY_W15_B6_1", "CTY_W14_B6_1",
]
centers = []
for name in PLOTS:
    ob = bpy.data.objects.get(name + "_Field")
    assert ob, "field plot missing: %s" % name
    centers.append((name, ob.location.x, ob.location.y))
print("PLOTS", centers, flush=True)

# 農家小屋と木の位置（葦・水面を避ける）
avoid = []
for o in bpy.data.objects:
    if any(o.name.startswith(p + "_Farm") or o.name.startswith(p + "_Tree")
           for p in PLOTS):
        avoid.append((o.location.x, o.location.y))
print("AVOID_POINTS=%d" % len(avoid), flush=True)


def clear_of_avoid(x, y, dist):
    return all((x - ax) ** 2 + (y - ay) ** 2 > dist * dist
               for ax, ay in avoid)


# 泥地の素材（新規）
mat_mud = bpy.data.materials.new("MAT_WetMud")
mat_mud.use_nodes = True
bsdf = mat_mud.node_tree.nodes["Principled BSDF"]
bsdf.inputs["Base Color"].default_value = (0.10, 0.085, 0.06, 1.0)
bsdf.inputs["Roughness"].default_value = 0.55


def disc_mesh(name, material):
    """半径1の不規則な盤（28分割、輪郭に乱れ、厚さ0.06の縁つき）。"""
    seg = 28
    radii = [rng.uniform(0.72, 1.08) for _ in range(seg)]
    # 輪郭をなめらかにする（隣同士の平均）
    radii = [(radii[i - 1] + 2 * radii[i] + radii[(i + 1) % seg]) / 4
             for i in range(seg)]
    verts = [(0.0, 0.0, 0.0)]
    for i in range(seg):
        a = 2 * math.pi * i / seg
        verts.append((radii[i] * math.cos(a), radii[i] * math.sin(a), 0.0))
    for i in range(seg):
        a = 2 * math.pi * i / seg
        verts.append((radii[i] * math.cos(a), radii[i] * math.sin(a), -0.06))
    faces = []
    for i in range(seg):
        j = (i + 1) % seg
        faces.append((0, 1 + i, 1 + j))
        faces.append((1 + i, 1 + seg + i, 1 + seg + j, 1 + j))
    m = bpy.data.meshes.new(name)
    m.from_pydata(verts, [], faces)
    m.update()
    m.materials.append(material)
    return m


# 水面は既存素材より濃い色の新規素材（浅い湿地の水）
mat_wet_water = bpy.data.materials.new("MAT_WetWater")
mat_wet_water.use_nodes = True
wbsdf = mat_wet_water.node_tree.nodes["Principled BSDF"]
wbsdf.inputs["Base Color"].default_value = (0.07, 0.13, 0.17, 1.0)
wbsdf.inputs["Roughness"].default_value = 0.15

col = bpy.data.collections.new("COL_65_ExteriorRefine61")
bpy.context.scene.collection.children.link(col)


def new_obj(name, mesh, loc, rot_z=0.0, scale=(1.0, 1.0, 1.0)):
    ob = bpy.data.objects.new(name, mesh)
    ob["evidence"] = "procedural_env"
    ob.location = loc
    ob.rotation_euler = (0.0, 0.0, rot_z)
    ob.scale = scale
    col.objects.link(ob)
    return ob


mud_count = water_count = reed_count = 0
for plot, cx, cy in centers:
    short = plot.replace("CTY_", "")
    # 泥地3枚：区画の中心寄りに大きく重ねる
    muds = []
    for i, (ox, oy) in enumerate([(-18, -14), (20, 10), (-4, 30)]):
        x = cx + ox + rng.uniform(-6, 6)
        y = cy + oy + rng.uniform(-6, 6)
        rx = rng.uniform(30, 45)
        ry = rng.uniform(22, 34)
        rot = rng.uniform(0, math.pi)
        muds.append((x, y, rx, ry, rot))
        new_obj("WET_Mud_%s_%d" % (short, i),
                disc_mesh("WetMudDisc_%s_%d" % (short, i), mat_mud),
                (x, y, 0.14 + 0.015 * i), rot_z=rot, scale=(rx, ry, 1.0))
        mud_count += 1
    # 水面2枚：泥地の上に浅く張る
    waters = []
    for i, (ox, oy) in enumerate([(-14, -8), (16, 20)]):
        x = cx + ox + rng.uniform(-5, 5)
        y = cy + oy + rng.uniform(-5, 5)
        if not clear_of_avoid(x, y, 20.0):
            y += 30.0
        rx = rng.uniform(18, 28)
        ry = rng.uniform(12, 20)
        rot = rng.uniform(0, math.pi)
        waters.append((x, y, rx, ry, rot))
        new_obj("WET_Water_%s_%d" % (short, i),
                disc_mesh("WetWaterDisc_%s_%d" % (short, i), mat_wet_water),
                (x, y, 0.20), rot_z=rot, scale=(rx, ry, 1.0))
        water_count += 1
    # 葦28株：水面の縁を中心に、泥地の上にも散らす
    placed = 0
    tries = 0
    while placed < 40 and tries < 400:
        tries += 1
        if placed < 28:
            x0, y0, rx, ry, rot = waters[placed % 2]
            a = rng.uniform(0, 2 * math.pi)
            r = rng.uniform(0.75, 1.05)
            lx, ly = rx * r * math.cos(a), ry * r * math.sin(a)
            x = x0 + lx * math.cos(rot) - ly * math.sin(rot)
            y = y0 + lx * math.sin(rot) + ly * math.cos(rot)
        else:
            x0, y0, rx, ry, rot = muds[placed % 3]
            a = rng.uniform(0, 2 * math.pi)
            r = rng.uniform(0.2, 0.85)
            lx, ly = rx * r * math.cos(a), ry * r * math.sin(a)
            x = x0 + lx * math.cos(rot) - ly * math.sin(rot)
            y = y0 + lx * math.sin(rot) + ly * math.cos(rot)
        if abs(x - cx) > 56 or abs(y - cy) > 56:
            continue
        if not clear_of_avoid(x, y, 8.0):
            continue
        s = rng.uniform(1.5, 2.4)
        new_obj("WET_Reed_%s_%02d" % (short, placed), reed_mesh,
                (x, y, 0.12), rot_z=rng.uniform(0, 2 * math.pi),
                scale=(s, s, s))
        placed += 1
        reed_count += 1
    assert placed == 40, "reeds short in %s: %d" % (plot, placed)

print("OBJECTS=%d mud=%d water=%d reed=%d" % (
    len(col.objects), mud_count, water_count, reed_count), flush=True)
assert len(col.objects) == 270, "wetland objects missing"

bpy.ops.wm.save_as_mainfile(filepath=DST)
print("SAVED_V88", flush=True)
