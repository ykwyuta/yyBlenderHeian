"""植生の作り分け：鴨川・桂川の河原の草むら（部品v79、モデルv93）

使い方：
    blender --background heian_daidairi_detail_v92.blend \\
        --python build_refine_v93.py

モデルv92を開き、鴨川・桂川の河原に草むらを足して
heian_daidairi_detail_v93.blend として保存する。

内容（2026-12-07）：
- 利用者の提案 `docs/proposal/01_non-building-enrichment.md`
  の E5「植生の作り分け」の残件「下草・路傍：空地・塀の
  足元・河原に草むら」。路傍（朱雀大路の路肩と御溝水の
  土手）は部品v65で実施済みだが、河原は当時この系譜に
  まだ無く（鴨川・桂川は部品v72で追加）、砂礫の帯が
  無地のままだった。E8・E10は未着手、E9は利用者の
  判断待ちのため対象外
- 草むらは14枚の葉の束（高さ0.7〜1.25m、半径約0.9mに
  広がる）で、流れの
  蛇行（部品v72の中心線）に沿って両岸に置く。水際から
  離れるほど疎らにし、河原（x=±2210〜2350）の内側に
  収める。流れの中と、小舟・筏（部品v73）の近くには
  置かない。乱数種818、確度はD（河原の植生の模式）
- 初版は葉8枚・高さ0.55〜1.0mで、河原の広さに対して
  小さく疎らで画に出なかったため、葉を増やして株を
  大きくし作り直した（初版のv93ファイルは削除済み）
- 素材は新規 MAT_RiverGrass（緑）と MAT_RiverGrassDry
  （枯れ色）の2色を株ごとに割り当てる
- 草むらは川あたり1メッシュにまとめるため新規
  オブジェクトは2件だけ。新規コレクション
  COL_70_ExteriorRefine66、evidence=procedural_veg。
  建物ではないため、朝庭・内裏南庭・宴の松原には
  触れない。常設の景観のため日常の画にも出る
"""

import math
import random

import bpy

DST = "/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v93.blend"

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


# 部品v72の流れの中心（蛇行）。Y0=-4050、波長1600m
def kamo_center(y):
    return 2290.0 + 20.0 * math.sin(2.0 * math.pi * (y + 4050.0) / 1600.0 + 0.3)


def katsura_center(y):
    return -2290.0 + 20.0 * math.sin(2.0 * math.pi * (y + 4050.0) / 1600.0 + 1.9)


assert bpy.data.objects.get("KAMO_RiverBed") is not None
assert bpy.data.objects.get("KATSURA_RiverBed") is not None

# 小舟・筏の近くには置かない
boats = [(o.location.x, o.location.y) for o in bpy.data.objects
         if o.name.startswith(("BOAT_", "RAFT_"))]
assert len(boats) == 26, "boats: %d" % len(boats)

mat_green = grass_material("MAT_RiverGrass", (0.26, 0.38, 0.14))
mat_dry = grass_material("MAT_RiverGrassDry", (0.52, 0.44, 0.22))

col = bpy.data.collections.new("COL_70_ExteriorRefine66")
bpy.context.scene.collection.children.link(col)

# 水際からの距離と、その距離での採用率（離れるほど疎ら）
OFFSETS = ((3.0, 0.92), (7.0, 0.80), (13.0, 0.58),
           (24.0, 0.34), (40.0, 0.18))

total = 0
for river, center_fn, half_width in (("Kamo", kamo_center, 12.0),
                                     ("Katsura", katsura_center, 15.0)):
    verts, faces, mat_idx = [], [], []
    tufts = 0
    y = -4020.0
    while y < 1820.0:
        y += 14.0
        cy = y + random.uniform(-6.0, 6.0)
        cx = center_fn(cy)
        for side in (-1.0, 1.0):
            for dist, prob in OFFSETS:
                if random.random() > prob:
                    continue
                x = cx + side * (half_width + dist) \
                    + random.uniform(-2.5, 2.5)
                if not 2213.0 < abs(x) < 2347.0:
                    continue
                if any((x - bx) ** 2 + (cy - by) ** 2 < 81.0
                       for bx, by in boats):
                    continue
                dry = 1 if random.random() < 0.30 else 0
                for i in range(14):
                    a = random.uniform(0.0, 2.0 * math.pi)
                    ca, sa = math.cos(a), math.sin(a)
                    ta, tb = -sa, ca
                    r0 = random.uniform(0.0, 0.9)
                    bx, by = x + r0 * ca, cy + r0 * sa
                    h = random.uniform(0.7, 1.25)
                    lean = random.uniform(0.18, 0.38) * h
                    w_bot, w_top = 0.085, 0.014
                    base = len(verts)
                    verts.append((bx - w_bot * ta, by - w_bot * tb, 0.02))
                    verts.append((bx + w_bot * ta, by + w_bot * tb, 0.02))
                    verts.append((bx + lean * ca + w_top * ta,
                                  by + lean * sa + w_top * tb, 0.02 + h))
                    verts.append((bx + lean * ca - w_top * ta,
                                  by + lean * sa - w_top * tb, 0.02 + h))
                    faces.append((base, base + 1, base + 2))
                    faces.append((base, base + 2, base + 3))
                    mat_idx.extend((dry, dry))
                tufts += 1
    mesh = bpy.data.meshes.new("RiverGrass" + river)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    mesh.materials.append(mat_green)
    mesh.materials.append(mat_dry)
    for poly, mi in zip(mesh.polygons, mat_idx):
        poly.material_index = mi
    ob = bpy.data.objects.new("GRASS_%sBank" % river, mesh)
    ob["evidence"] = "procedural_veg"
    col.objects.link(ob)
    total += tufts
    print("BANK_%s tufts=%d verts=%d" % (river, tufts, len(verts)),
          flush=True)

print("TUFTS=%d OBJECTS=%d" % (total, len(col.objects)), flush=True)
assert len(col.objects) == 2 and total > 2000, "river grass missing"

bpy.ops.wm.save_as_mainfile(filepath=DST)
print("SAVED_V93", flush=True)
