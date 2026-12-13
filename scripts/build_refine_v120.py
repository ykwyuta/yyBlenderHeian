"""生活の気配：神泉苑の池と鴨川・桂川の水鳥（部品v106、モデルv120）

使い方：
    blender --background heian_daidairi_detail_v119.blend \\
        --python build_refine_v120.py

モデルv119を開き、神泉苑の苑池と鴨川・桂川の流れに
水鳥を浮かべて heian_daidairi_detail_v120.blend として保存する。

内容（2026-12-10）：
- 利用者の提案 `docs/proposal/01_non-building-enrichment.md`
  のE6「生活の気配（人以外）」の「鳥」に触れる要素。鳥は
  部品v63で遠景の群れ（高度85〜120mのV字シルエット）まで
  で、水面に浮かぶ水鳥は一羽もなかった。神泉苑の苑池
  （部品v53で南寄りの一角、x 695〜905・y -415〜-205）と
  鴨川・桂川の流れ（部品v72）は、葦・河原の樹木・小舟と
  筏までそろったが、水鳥だけがなかった。E8・E10は未着手、
  E9は利用者の判断待ちのため対象外
- 水鳥は種類を断定しない汎用の形（体長約0.9mの楕円体状の
  胴、首を立てた頭、平たい嘴、反り上がる尾）で、1つの
  共有メッシュを全羽で共有する。胴は新規素材
  MAT_WaterBird（淡い灰白色）、頭と嘴は既存のMAT_Bird
  （暗い灰色）
- 置き場所は神泉苑の池に14羽（中島と法成橋の範囲を避ける）、
  鴨川・桂川の流れの中心線（部品v73と同じ蛇行）に沿って
  各8羽、計30羽（確度D）。既存の小舟・筏の60m以内と
  選択済みの水鳥の12m以内（池は18m以内）は空ける。
  大きさ0.85〜1.2倍、向きは乱数（乱数種818）
- 新規コレクション COL_99_ExteriorRefine93、
  evidence=procedural_life（E6の扱いどおり）。建物では
  ないため、朝庭・内裏南庭・宴の松原には触れない。
  常設の景観のため日常の画にも出る
"""

import math
import random

import bpy

DST = "/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v120.blend"
rng = random.Random(818)

assert not any(o.name.startswith("WBIRD_") for o in bpy.data.objects), \
    "waterbirds already exist"

# ---- 水鳥の共有メッシュ ----
# 前方は +Y。胴は断面の輪を前後に並べた楕円体状、頭は小さい
# 楕円体、嘴は平たい三角錐、尾は反り上がる板
verts = []
faces = []  # (verts_tuple, mat_index)


def ellipsoid(cx, cy, cz, rx, ry, rz, mat, rings=5, segs=8):
    """楕円体を輪の積み重ねで作る（極は頂点1つ）"""
    base = len(verts)
    verts.append((cx, cy, cz - rz))          # 下極
    ring_start = []
    for i in range(1, rings):
        phi = math.pi * i / rings            # 下から上へ
        ring_start.append(len(verts))
        for j in range(segs):
            a = 2.0 * math.pi * j / segs
            verts.append((cx + rx * math.sin(phi) * math.cos(a),
                          cy + ry * math.sin(phi) * math.sin(a),
                          cz - rz * math.cos(phi)))
    top = len(verts)
    verts.append((cx, cy, cz + rz))          # 上極
    for j in range(segs):
        faces.append(((base, ring_start[0] + (j + 1) % segs,
                       ring_start[0] + j), mat))
    for i in range(rings - 2):
        for j in range(segs):
            a0 = ring_start[i] + j
            a1 = ring_start[i] + (j + 1) % segs
            b0 = ring_start[i + 1] + j
            b1 = ring_start[i + 1] + (j + 1) % segs
            faces.append(((a0, a1, b1, b0), mat))
    for j in range(segs):
        faces.append(((ring_start[-1] + j,
                       ring_start[-1] + (j + 1) % segs, top), mat))


# 胴：水面に半分沈む高さ（中心z=0.10、上下半径0.16）
ellipsoid(0.0, 0.0, 0.10, 0.20, 0.45, 0.16, 0)
# 首と頭：胴の前寄りに立てる
ellipsoid(0.0, 0.33, 0.24, 0.065, 0.08, 0.11, 1)   # 首
ellipsoid(0.0, 0.37, 0.36, 0.08, 0.105, 0.08, 1)  # 頭
# 嘴：前方へ平たく伸びる三角錐
b = len(verts)
verts += [(-0.045, 0.45, 0.34), (0.045, 0.45, 0.34),
          (0.0, 0.61, 0.32), (0.0, 0.45, 0.39)]
for f in ((0, 1, 2), (0, 2, 3), (1, 3, 2), (0, 3, 1)):
    faces.append((tuple(b + k for k in f), 1))
# 尾：後方へ反り上がる板
b = len(verts)
verts += [(-0.10, -0.38, 0.14), (0.10, -0.38, 0.14),
          (0.05, -0.58, 0.30), (-0.05, -0.58, 0.30)]
faces.append(((b, b + 1, b + 2, b + 3), 0))

mesh = bpy.data.meshes.new("WaterBird")
mesh.from_pydata(verts, [], [f[0] for f in faces])
for poly, f in zip(mesh.polygons, faces):
    poly.material_index = f[1]
    poly.use_smooth = True
mesh.update()

mat_body = bpy.data.materials.get("MAT_WaterBird")
if mat_body is None:
    mat_body = bpy.data.materials.new("MAT_WaterBird")
    mat_body.use_nodes = True
    bsdf = mat_body.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.82, 0.81, 0.77, 1.0)
    bsdf.inputs["Roughness"].default_value = 1.0
mat_dark = bpy.data.materials.get("MAT_Bird")
assert mat_dark is not None, "MAT_Bird missing"
mesh.materials.append(mat_body)
mesh.materials.append(mat_dark)
print("WATERBIRD_MESH verts=%d faces=%d"
      % (len(mesh.vertices), len(mesh.polygons)), flush=True)

# ---- 置き場所 ----
boats = [(o.location.x, o.location.y) for o in bpy.data.objects
         if o.name.startswith(("BOAT", "RAFT"))]
print("BOATS=%d" % len(boats), flush=True)

placed = []


def far_enough(x, y, gap):
    if any((x - bx) ** 2 + (y - by) ** 2 < 60.0 ** 2
           for bx, by in boats):
        return False
    return all((x - px) ** 2 + (y - py) ** 2 >= gap ** 2
               for px, py in placed)


spots = []  # (tag, x, y, z)
# 神泉苑の池：x 695〜905・y -415〜-205。中島（x 786〜814・
# y -238〜-218）と法成橋（x 798〜802・y -220〜-205）を避ける
tries = 0
while sum(1 for s in spots if s[0] == "SHINSEN") < 14 and tries < 500:
    tries += 1
    x = rng.uniform(715.0, 885.0)
    y = rng.uniform(-400.0, -225.0)
    if 780.0 < x < 820.0 and y > -245.0:
        continue  # 中島と橋の周り
    if not far_enough(x, y, 18.0):
        continue
    spots.append(("SHINSEN", x, y, 0.0))
    placed.append((x, y))

# 鴨川・桂川：部品v73と同じ流れの中心線
def kamo_center(y):
    return 2290.0 + 20.0 * math.sin(
        2.0 * math.pi * (y + 4050.0) / 1600.0 + 0.3)


def katsura_center(y):
    return -2290.0 + 20.0 * math.sin(
        2.0 * math.pi * (y + 4050.0) / 1600.0 + 1.9)


for tag, center in (("KAMO", kamo_center), ("KATSURA", katsura_center)):
    ys = [-3400.0, -2750.0, -2100.0, -1450.0,
          -800.0, -150.0, 500.0, 1150.0]
    for y0 in ys:
        for _ in range(50):
            y = y0 + rng.uniform(-120.0, 120.0)
            x = center(y) + rng.uniform(-5.0, 5.0)
            if far_enough(x, y, 12.0):
                spots.append((tag, x, y, 0.055))
                placed.append((x, y))
                break

counts = {t: sum(1 for s in spots if s[0] == t)
          for t in ("SHINSEN", "KAMO", "KATSURA")}
print("SPOTS=%s" % counts, flush=True)
assert counts == {"SHINSEN": 14, "KAMO": 8, "KATSURA": 8}, counts

col = bpy.data.collections.new("COL_99_ExteriorRefine93")
bpy.context.scene.collection.children.link(col)

for i, (tag, x, y, z) in enumerate(spots):
    ob = bpy.data.objects.new("WBIRD_%s_%02d" % (tag, i + 1), mesh)
    ob.location = (x, y, z)
    ob.rotation_euler = (0.0, 0.0, rng.uniform(0.0, 6.283185307))
    s = rng.uniform(0.85, 1.2)
    ob.scale = (s, s, s)
    ob["evidence"] = "procedural_life"
    col.objects.link(ob)
    print("PLACED WBIRD %s at (%.1f, %.1f) z=%.3f" % (tag, x, y, z),
          flush=True)

print("WATERBIRDS=%d OBJECTS=%d" % (len(spots), len(col.objects)),
      flush=True)
assert len(col.objects) == 30

bpy.ops.wm.save_as_mainfile(filepath=DST)
print("SAVED_V120", flush=True)
