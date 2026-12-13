"""庶民町の洗濯物・干し物（部品v69、モデルv83）

使い方：
    blender --background heian_daidairi_detail_v82.blend \\
        --python build_refine_v83.py

モデルv82を開き、庶民町の家の庭に洗濯物の竿と布を置いて
heian_daidairi_detail_v83.blend として保存する。

内容（2026-12-05）：
- 利用者の提案 `docs/proposal/01_non-building-enrichment.md`
  の E6「生活の気配（人以外）」の残件。炊煙（v82）・鳥
  （v77）は済み。干し物・筏と小舟・轍と水たまり・夜の灯り
  は利用者の環境・植生レイヤー（v22）にはあるが、この
  大内裏モデルの系譜にはまだ無かった（v82に LAUNDRY の
  オブジェクトは無いことを確認済み）。この回は干し物だけ
  を扱う。筏と小舟・轍と水たまり・夜の灯りは後の回に残す
- 提案のとおり「庶民町の一部に竿と布」。2本の木の柱
  （高さ2.2m）に横の竿（長さ3.4m）を渡し、布を2〜3枚掛ける。
  布は白・藍・茜の3色。庶民町の家（CTY_*_S<数字>_Roof、
  2,962件）の庭に置く。貴族邸・官人宅の家や市場の屋台には
  置かない。市街の東西・南北に広がるよう、屋根を (y, x)
  で並べて等間隔に24軒を選ぶ（乱数種818）
- 置く場所は家の壁から約3m離れた庭。南（玄関側）・北・
  東・西の順に試し、周囲の建物・塀・樹木・道路の2D
  バウンディングボックスと重ならない最初の向きに置く。
  4方向ともだめな家は飛ばして次の候補へ進む
- 柱・竿は既存の MAT_TrunkBrown（木の幹と同じ茶色）を
  共有。布は新規素材 MAT_ClothWhite／MAT_ClothIndigo／
  MAT_ClothMadder。柱・竿・布は色ごとに1つのメッシュを
  共有するため新規メッシュは5つだけ（柱・竿・布×3色）
- 建物ではないため、朝庭・内裏南庭・宴の松原には触れない。
  E8・E9・E10には手をつけていない。E9は利用者の判断待ちの
  選択制のため対象外とした
- 新規分は新規コレクション COL_60_ExteriorRefine56、
  evidence=procedural_life（E6 の扱いどおり）
"""

import bpy
import math
import random
import re

SRC = "/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v82.blend"
DST = "/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v83.blend"

random.seed(818)

# ---- メッシュ組み立て用ヘルパー（from_pydata のみ。bpy.ops は使わない） ----
def add_box(verts, faces, c, s, mat):
    """中心 c、辺 s の直方体。"""
    cx, cy, cz = c
    sx, sy, sz = s[0] / 2.0, s[1] / 2.0, s[2] / 2.0
    base = len(verts)
    for dx in (-sx, sx):
        for dy in (-sy, sy):
            for dz in (-sz, sz):
                verts.append((cx + dx, cy + dy, cz + dz))
    # 8頂点の順序: (-,-,-) (-,-,+) (-,+,-) (-,+,+) (+,-,-) (+,-,+) (+,+,-) (+,+,+)
    quads = ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1),
             (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))
    for q in quads:
        faces.append((tuple(base + i for i in q), mat))


def add_cylinder_z(verts, faces, c, r, h, n, mat):
    """中心 c、半径 r、高さ h の8角柱（z方向、底面が z=0）。"""
    cx, cy, cz = c
    ring0 = len(verts)
    for j in range(n):
        th = 2.0 * math.pi * j / n
        verts.append((cx + r * math.cos(th), cy + r * math.sin(th), cz))
    ring1 = len(verts)
    for j in range(n):
        th = 2.0 * math.pi * j / n
        verts.append((cx + r * math.cos(th), cy + r * math.sin(th), cz + h))
    bot = len(verts)
    verts.append((cx, cy, cz))
    top = len(verts)
    verts.append((cx, cy, cz + h))
    for j in range(n):
        j2 = (j + 1) % n
        faces.append(((ring0 + j, ring0 + j2, ring1 + j2, ring1 + j), mat))
        faces.append(((bot, ring0 + j2, ring0 + j), mat))
        faces.append(((top, ring1 + j, ring1 + j2), mat))


def get_mat(name, color):
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        bsdf = mat.node_tree.nodes["Principled BSDF"]
        bsdf.inputs["Base Color"].default_value = (color[0], color[1], color[2], 1.0)
        bsdf.inputs["Roughness"].default_value = 1.0
    return mat


mat_wood = bpy.data.materials.get("MAT_TrunkBrown")
assert mat_wood is not None, "MAT_TrunkBrown not found"
mat_white = get_mat("MAT_ClothWhite", (0.93, 0.91, 0.86))
mat_indigo = get_mat("MAT_ClothIndigo", (0.16, 0.24, 0.42))
mat_madder = get_mat("MAT_ClothMadder", (0.62, 0.32, 0.22))

# ---- 共有メッシュ ----
# 柱：8角柱 r=0.055、高さ2.2m、原点は底面
verts, faces = [], []
add_cylinder_z(verts, faces, (0.0, 0.0, 0.0), 0.055, 2.2, 8, 0)
mesh_pole = bpy.data.meshes.new("LaundryPole")
mesh_pole.from_pydata(verts, [], [f for f, _ in faces])
mesh_pole.materials.append(mat_wood)
mesh_pole.update()
print("POLE_MESH verts=%d faces=%d" % (len(mesh_pole.vertices), len(mesh_pole.polygons)), flush=True)

# 竿：3.4 x 0.05 x 0.05 の角材、原点は中心
verts, faces = [], []
add_box(verts, faces, (0.0, 0.0, 0.0), (3.4, 0.05, 0.05), 0)
mesh_rod = bpy.data.meshes.new("LaundryRod")
mesh_rod.from_pydata(verts, [], [f for f, _ in faces])
mesh_rod.materials.append(mat_wood)
mesh_rod.update()
print("ROD_MESH verts=%d faces=%d" % (len(mesh_rod.vertices), len(mesh_rod.polygons)), flush=True)

# 布：0.9 x 0.03 x 1.15 の薄板、原点は上端の中心（竿から垂れる）
cloth_meshes = []
for name, mat in (("LaundryClothWhite", mat_white),
                  ("LaundryClothIndigo", mat_indigo),
                  ("LaundryClothMadder", mat_madder)):
    verts, faces = [], []
    add_box(verts, faces, (0.0, 0.0, -0.575), (0.9, 0.03, 1.15), 0)
    m = bpy.data.meshes.new(name)
    m.from_pydata(verts, [], [f for f, _ in faces])
    m.materials.append(mat)
    m.update()
    cloth_meshes.append(m)
print("CLOTH_MESHES=%d verts=%d faces=%d" % (
    len(cloth_meshes), len(cloth_meshes[0].vertices),
    len(cloth_meshes[0].polygons)), flush=True)

# ---- 衝突判定用の2Dバウンディングボックスを集める ----
# 地面・環境・煙・鳥は除く。z が 3m より上にある物も除く
# （屋根は z 2.5・下端 1.55 のため残す）。
blockers = []
for ob in bpy.data.objects:
    if ob.type != 'MESH':
        continue
    nm = ob.name
    if "Ground" in nm or nm.startswith("ENV_"):
        continue
    if nm.startswith("SMOKE_") or nm.startswith("BIRD_"):
        continue
    if ob.location.z > 3.0 or ob.location.z < -0.5:
        continue
    dx, dy = ob.dimensions.x, ob.dimensions.y
    if dx > 60.0 and dy > 60.0:
        continue
    blockers.append((nm, ob.location.x - dx / 2.0, ob.location.x + dx / 2.0,
                     ob.location.y - dy / 2.0, ob.location.y + dy / 2.0))
print("BLOCKERS=%d" % len(blockers), flush=True)
print("ROAD_BLOCKERS=%d" % sum(1 for b in blockers if b[0].startswith("ROAD_")), flush=True)


def overlaps(x0, x1, y0, y1, own_prefix, margin=0.4):
    """指定の矩形と重なるブロッカーがあるか。自分の家の部品は除く。"""
    for (nm, bx0, bx1, by0, by1) in blockers:
        if nm.startswith(own_prefix):
            continue
        if (x0 - margin < bx1 and x1 + margin > bx0 and
                y0 - margin < by1 and y1 + margin > by0):
            return nm
    return None


# ---- 庶民町の家の屋根を集める（CTY_<tag>_S<数字>_Roof） ----
pat = re.compile(r"^CTY_.+_S\d+_Roof$")
roofs = []
for ob in bpy.data.objects:
    if ob.type != 'MESH' or not pat.match(ob.name):
        continue
    roofs.append((ob.name, ob.location.x, ob.location.y,
                  ob.dimensions.x, ob.dimensions.y))
print("COMMONER_ROOFS=%d" % len(roofs), flush=True)
assert len(roofs) > 100, "too few commoner roofs"

# 市街に広がるよう (y, x) で並べ、等間隔に候補を取る
roofs.sort(key=lambda r: (r[2], r[1]))
N_SETS = 24
stride = len(roofs) / N_SETS
candidates = [roofs[int(i * stride)] for i in range(N_SETS)]
# 候補が足りない場合に備え、候補の後ろの屋根も予備として並べる
extra = [r for r in roofs if r not in candidates]
candidates = candidates + extra

col = bpy.data.collections.new("COL_60_ExteriorRefine56")
bpy.context.scene.collection.children.link(col)

placed = []
skipped = []
for (name, cx, cy, rdx, rdy) in candidates:
    if len(placed) >= N_SETS:
        break
    own_prefix = name[:-5]  # "_Roof" を除いた家の接頭辞
    # 南・北・東・西の順に試す。壁から約3m離れた庭に竿を置く
    # 竿の半長 1.7m＋余裕で、矩形は竿方向に 3.6m、直交方向に 0.8m
    hx, hy = rdx / 2.0, rdy / 2.0
    trials = (
        (cx, cy - (hy + 3.2), 1.0, 0.0),   # 南（玄関側）
        (cx, cy + (hy + 3.2), 1.0, 0.0),   # 北
        (cx + (hx + 3.2), cy, 0.0, 1.0),   # 東
        (cx - (hx + 3.2), cy, 0.0, 1.0),   # 西
    )
    chosen_trial = None
    for (sx, sy, ddx, ddy) in trials:
        if ddx > 0:
            x0, x1, y0, y1 = sx - 1.8, sx + 1.8, sy - 0.4, sy + 0.4
        else:
            x0, x1, y0, y1 = sx - 0.4, sx + 0.4, sy - 1.8, sy + 1.8
        hit = overlaps(x0, x1, y0, y1, own_prefix)
        if hit is None:
            chosen_trial = (sx, sy, ddx, ddy)
            break
    if chosen_trial is None:
        skipped.append(name)
        continue
    sx, sy, ddx, ddy = chosen_trial
    # すでに置いた洗濯物と12m以上離れていること
    if any((sx - px) ** 2 + (sy - py) ** 2 < 12.0 ** 2 for (px, py) in placed):
        skipped.append(name)
        continue
    placed.append((sx, sy))
    base = "LAUNDRY_" + own_prefix[4:]  # "CTY_" を除く
    # 柱2本
    for tag, off in (("PoleA", -1.6), ("PoleB", 1.6)):
        ob = bpy.data.objects.new(base + "_" + tag, mesh_pole)
        ob.location = (sx + off * ddx, sy + off * ddy, 0.0)
        ob["evidence"] = "procedural_life"
        col.objects.link(ob)
    # 竿
    ob = bpy.data.objects.new(base + "_Rod", mesh_rod)
    ob.location = (sx, sy, 2.0)
    ob.rotation_euler = (0.0, 0.0, 0.0 if ddx > 0 else math.pi / 2.0)
    ob["evidence"] = "procedural_life"
    col.objects.link(ob)
    # 布2〜3枚
    n_cloth = random.choice((2, 3))
    offs = random.sample((-1.05, 0.0, 1.05), n_cloth)
    for i, off in enumerate(offs):
        mesh = random.choice(cloth_meshes)
        ob = bpy.data.objects.new(base + "_Cloth%d" % (i + 1), mesh)
        ob.location = (sx + off * ddx, sy + off * ddy, 2.0)
        tilt = random.uniform(-0.08, 0.08)
        yaw = random.uniform(-0.05, 0.05)
        if ddx > 0:
            ob.rotation_euler = (tilt, 0.0, yaw)
        else:
            ob.rotation_euler = (0.0, tilt, math.pi / 2.0 + yaw)
        ob["evidence"] = "procedural_life"
        col.objects.link(ob)
    print("PLACED LAUNDRY at (%.1f, %.1f) dir=(%.0f,%.0f) cloths=%d from %s" % (
        sx, sy, ddx, ddy, n_cloth, name), flush=True)

n_obj = len(col.objects)
print("LAUNDRY_SETS=%d OBJECTS=%d SKIPPED=%d" % (len(placed), n_obj, len(skipped)), flush=True)
assert len(placed) == N_SETS, "placed %d of %d" % (len(placed), N_SETS)
xs = [p[0] for p in placed]
ys = [p[1] for p in placed]
print("PLACED X %.1f..%.1f Y %.1f..%.1f" % (min(xs), max(xs), min(ys), max(ys)), flush=True)

bpy.ops.wm.save_as_mainfile(filepath=DST)
print("SAVED_V83", flush=True)
