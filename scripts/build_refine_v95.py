"""植生の作り分け：空地（休耕区画）の草むら（部品v81、モデルv95）

使い方：
    blender --background heian_daidairi_detail_v94.blend \\
        --python build_refine_v95.py

モデルv94を開き、空地に草むらを足して
heian_daidairi_detail_v95.blend として保存する。

内容（2026-12-07）：
- 利用者の提案 `docs/proposal/01_non-building-enrichment.md`
  の E5「植生の作り分け」の残件「下草・路傍：空地・塀の
  足元・河原に草むら」。路傍は部品v65、河原は部品v79、
  塀の足元は部品v80で実施済みだが、「空地」分は未実施
  だった。E8・E10は未着手、E9は利用者の判断待ちのため
  対象外
- 市街レイヤーの「畑・空地」区画のうち、部品v74で休耕と
  した区画（区画名のハッシュで6区画に1区画、49区画）が
  空地に当たる。休耕区画は畝の上にまばらな小さな枯れ草の
  箱（高さ0.22m、8m間隔）があるだけで、区画の大半は
  平らな緑の板のままだった。区画全体に14枚の葉の束
  （高さ0.6〜1.0m）の草むらを約7m格子・採用率0.85で
  散らす（乱数種818、確度D）
- 畝（区画中心からx=-50+20iの6本、幅7m、上面z=0.14）の
  上では株の根元を畝の上面に、それ以外は畑の板の上面
  （z=0.05）に置く。農家小屋（_Farm_Wall）のまわり
  18m×14mと木（_Tree_Trunk）のまわり5mには置かない。
  右京の湿地
  （モデルv88）の6区画は、休耕に当たっても湿地の泥地・
  水面・葦と重なるため対象から外す
- 初版は葉12枚・高さ0.45〜0.8m・約8m格子で、区画の
  広さに対して小さく疎らで画に出なかったため、葉を
  増やして株を大きくし密度も上げて作り直した
  （初版のv95ファイルは削除済み）
- 素材は新規 MAT_FallowGrass（緑）と MAT_FallowGrassDry
  （枯れ色）の2色を株ごとに割り当てる
- 草むらは1メッシュにまとめるため新規オブジェクトは
  1件だけ。新規コレクション COL_72_ExteriorRefine68、
  evidence=procedural_veg。建物ではないため、朝庭・
  内裏南庭・宴の松原には触れない。常設の景観のため
  日常の画にも出る
"""

import math
import random

import bpy

DST = "/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v95.blend"

# 右京の湿地（モデルv88）の6区画は対象外
WETLAND = {"CTY_W15_B6_3", "CTY_W14_B6_3",
           "CTY_W15_B6_2", "CTY_W14_B6_2",
           "CTY_W15_B6_1", "CTY_W14_B6_1"}

random.seed(818)


def grass_material(name, color):
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        bsdf = mat.node_tree.nodes["Principled BSDF"]
        bsdf.inputs["Base Color"].default_value = (*color, 1.0)
        bsdf.inputs["Roughness"].default_value = 1.0
    return mat


city = bpy.data.collections.get("COL_70_City")
fields = [o for o in city.objects if o.name.endswith("_Field")]
fallow = []
for field in fields:
    p = field.name[:-len("_Field")]
    if sum(ord(c) for c in p) % 6 == 0 and p not in WETLAND:
        fallow.append((p, field))
print("FIELDS=%d FALLOW=%d" % (len(fields), len(fallow)), flush=True)
assert 30 <= len(fallow) <= 60, "fallow plots: %d" % len(fallow)
for p, field in sorted(fallow, key=lambda t: abs(t[1].location.x))[:6]:
    print("FALLOW_NEAR %s %.1f %.1f" % (p, field.location.x,
                                        field.location.y), flush=True)

mat_green = grass_material("MAT_FallowGrass", (0.16, 0.30, 0.09))
mat_dry = grass_material("MAT_FallowGrassDry", (0.42, 0.36, 0.17))

col = bpy.data.collections.new("COL_72_ExteriorRefine68")
bpy.context.scene.collection.children.link(col)

verts, faces, mat_idx = [], [], []
tufts = 0
skipped = 0
for p, field in fallow:
    cx, cy = field.location.x, field.location.y
    half = field.dimensions.x / 2.0 - 4.0
    farm = bpy.data.objects.get(p + "_Farm_Wall")
    tree = bpy.data.objects.get(p + "_Tree_Trunk")
    n = int(2 * half // 7.0)
    for i in range(n + 1):
        for j in range(n + 1):
            if random.random() > 0.85:
                continue
            x = cx - half + 7.0 * i + random.uniform(-3.0, 3.0)
            y = cy - half + 7.0 * j + random.uniform(-3.0, 3.0)
            if farm and abs(x - farm.location.x) < 9.0 \
                    and abs(y - farm.location.y) < 7.0:
                skipped += 1
                continue
            if tree and abs(x - tree.location.x) < 5.0 \
                    and abs(y - tree.location.y) < 5.0:
                skipped += 1
                continue
            # 畝の上かどうかで根元の高さを決める
            z0 = 0.05
            if abs(y - cy) < 53.5:
                for k in range(6):
                    if abs(x - (cx - 50.0 + 20.0 * k)) < 3.5:
                        z0 = 0.14
                        break
            dry = 1 if random.random() < 0.35 else 0
            for _ in range(14):
                a = random.uniform(0.0, 2.0 * math.pi)
                ca, sa = math.cos(a), math.sin(a)
                ta, tb = -sa, ca
                r0 = random.uniform(0.0, 0.85)
                bx, by = x + r0 * ca, y + r0 * sa
                h = random.uniform(0.6, 1.0)
                lean = random.uniform(0.15, 0.32) * h
                w_bot, w_top = 0.075, 0.012
                base = len(verts)
                verts.append((bx - w_bot * ta, by - w_bot * tb, z0))
                verts.append((bx + w_bot * ta, by + w_bot * tb, z0))
                verts.append((bx + lean * ca + w_top * ta,
                              by + lean * sa + w_top * tb, z0 + h))
                verts.append((bx + lean * ca - w_top * ta,
                              by + lean * sa - w_top * tb, z0 + h))
                faces.append((base, base + 1, base + 2))
                faces.append((base, base + 2, base + 3))
                mat_idx.extend((dry, dry))
            tufts += 1

mesh = bpy.data.meshes.new("FallowGrass")
mesh.from_pydata(verts, [], faces)
mesh.update()
mesh.materials.append(mat_green)
mesh.materials.append(mat_dry)
for poly, mi in zip(mesh.polygons, mat_idx):
    poly.material_index = mi
ob = bpy.data.objects.new("GRASS_Fallow", mesh)
ob["evidence"] = "procedural_veg"
col.objects.link(ob)

print("TUFTS=%d SKIPPED=%d VERTS=%d OBJECTS=%d"
      % (tufts, skipped, len(verts), len(col.objects)), flush=True)
assert len(col.objects) == 1 and tufts > 3000, "fallow grass missing"

bpy.ops.wm.save_as_mainfile(filepath=DST)
print("SAVED_V95", flush=True)
