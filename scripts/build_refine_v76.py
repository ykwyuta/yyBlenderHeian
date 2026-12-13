"""棟端の鬼瓦（部品v62、モデルv76）

使い方：
    blender --background heian_daidairi_detail_v75.blend \\
        --python build_refine_v76.py

モデルv75を開き、瓦葺の屋根の棟の両端に鬼瓦を置いて
heian_daidairi_detail_v76.blend として保存する。

内容（2026-12-05）：
- v55で棟に丸いキャップを載せたが、棟の両端の飾り瓦
  （鬼瓦）はまだなかった。瓦葺の屋根の棟端に、屋根と
  同じ素材の円盤状の鬼瓦を置く。奈良時代以来の棟端の
  飾り瓦で、模式として簡略な円盤形にする（鬼面の彫り
  は入れない）
- 対象は _Tiles を持つ瓦葺の屋根の棟（_Ridge）で、長さ
  1m以上のもの。檜皮葺の屋根（_Bark）は棟端の作りが
  違うため対象外。瓦葺でない屋根（市街の家屋など）も
  対象外
- 鬼瓦は棟軸に直交する円盤（半径は棟の長さで 0.26〜
  0.45m、厚さ 0.14m）で、棟端の位置に中心を置き、半分
  だけ棟端から出す。zは棟キャップの中心高さ（棟の
  bbox上端 - 0.06m、v55と同じ）
- 素材ごとに1つのメッシュを共有する（MAT_RoofTile /
  MAT_RoofGreenGlaze）。新規メッシュは素材の数だけ
- 棟端にすでに鴟尾（_Shibi）がある棟端には置かない。
  鴟尾が棟端の飾りで、鬼瓦と並べると重なるため。鴟尾の
  中心から水平1.5m以内・上下1.0m以内の棟端は対象外
- 新規分は新規コレクション COL_53_ExteriorRefine49、
  evidence=schematic_prop（推定レイヤー COL_80 の棟は
  conjectural）
"""

import bpy
import math
from mathutils import Vector

SRC = "/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v75.blend"
DST = "/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v76.blend"

def base_name(o):
    n = o.name
    return n.rsplit(".", 1)[0] if "." in n and n.rsplit(".", 1)[1].isdigit() else n

def wbbox(o):
    pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
    xs = [p.x for p in pts]; ys = [p.y for p in pts]; zs = [p.z for p in pts]
    return (min(xs), max(xs), min(ys), max(ys), min(zs), max(zs))

col = bpy.data.collections.new("COL_53_ExteriorRefine49")
bpy.context.scene.collection.children.link(col)

# 瓦葺の屋根 -> 素材（v55と同じ対応表、ただし _Tiles のみ）
roofs = {}
for o in bpy.data.objects:
    b = base_name(o)
    for suf in ("_RoofGable", "_Roof1", "_Roof2", "_Roof"):
        if b.endswith(suf):
            roofs[b] = o
            break
tile_mat = {}
for o in bpy.data.objects:
    b = base_name(o)
    if b.endswith("_Tiles"):
        rb = b[:-len("_Tiles")]
        if rb in roofs and roofs[rb].data.materials:
            tile_mat[rb] = roofs[rb].data.materials[0]
print("TILE_ROOFS=%d" % len(tile_mat), flush=True)

# 素材ごとに1つの単位円盤メッシュ（半径1・高さ1、軸はZ）を作る
SEG = 24
verts = []
for i in range(SEG):
    a = 2.0 * math.pi * i / SEG
    verts.append((math.cos(a), math.sin(a), -0.5))
for i in range(SEG):
    a = 2.0 * math.pi * i / SEG
    verts.append((math.cos(a), math.sin(a), 0.5))
verts.append((0.0, 0.0, -0.5))
verts.append((0.0, 0.0, 0.5))
faces = []
for i in range(SEG):
    j = (i + 1) % SEG
    faces.append((i, j, SEG + j, SEG + i))
for i in range(SEG):
    j = (i + 1) % SEG
    faces.append((2 * SEG, j, i))
    faces.append((2 * SEG + 1, SEG + i, SEG + j))

mesh_by_mat = {}
def mesh_for(mat):
    m = mesh_by_mat.get(mat.name)
    if m is None:
        m = bpy.data.meshes.new("Onigawara_%s" % mat.name)
        m.from_pydata(verts, [], faces)
        m.update()
        m.materials.append(mat)
        mesh_by_mat[mat.name] = m
    return m

THICK = 0.14

# 鴟尾の中心（棟端の飾りがある場所。鬼瓦と重ねない）
shibi_centers = []
for o in bpy.data.objects:
    if "Shibi" in o.name:
        x0, x1, y0, y1, z0, z1 = wbbox(o)
        shibi_centers.append(((x0 + x1) / 2.0, (y0 + y1) / 2.0,
                              (z0 + z1) / 2.0))
print("SHIBI=%d" % len(shibi_centers), flush=True)

n_ridge = 0
n_obj = 0
n_conj = 0
n_shibi_skip = 0
for o in bpy.data.objects:
    b = base_name(o)
    if not b.endswith("_Ridge"):
        continue
    rb = b[:-len("_Ridge")]
    if rb not in tile_mat:
        continue
    x0, x1, y0, y1, z0, z1 = wbbox(o)
    if (x1 - x0) >= (y1 - y0):
        axis = "x"
        L = x1 - x0
        c_line = (y0 + y1) / 2.0
        start = x0
    else:
        axis = "y"
        L = y1 - y0
        c_line = (x0 + x1) / 2.0
        start = y0
    if L < 1.0:
        continue
    n_ridge += 1
    r = min(0.45, 0.26 + L * 0.001)
    cz = z1 - 0.06
    conj = any(c.name == "COL_80_Conjectural" for c in o.users_collection)
    mesh = mesh_for(tile_mat[rb])
    for k, (s, tag) in enumerate(((start, "A"), (start + L, "B"))):
        if axis == "x":
            loc = (s, c_line, cz)
            rot = (0.0, math.radians(90.0), 0.0)
            suffix = "_W" if k == 0 else "_E"
        else:
            loc = (c_line, s, cz)
            rot = (math.radians(90.0), 0.0, 0.0)
            suffix = "_S" if k == 0 else "_N"
        # 鴟尾のある棟端には置かない
        if any(abs(loc[0] - sx) < 1.5 and abs(loc[1] - sy) < 1.5
               and abs(loc[2] - sz) < 1.0
               for sx, sy, sz in shibi_centers):
            n_shibi_skip += 1
            continue
        ob = bpy.data.objects.new("%s_Onigawara%s" % (rb, suffix), mesh)
        ob.location = loc
        ob.rotation_euler = rot
        ob.scale = (r, r, THICK)
        ob["evidence"] = "conjectural" if conj else "schematic_prop"
        col.objects.link(ob)
        n_obj += 1
        if conj:
            n_conj += 1

print("RIDGES=%d ONIGAWARA=%d CONJECTURAL=%d MESHES=%d SHIBI_SKIP=%d"
      % (n_ridge, n_obj, n_conj, len(mesh_by_mat), n_shibi_skip), flush=True)

bpy.ops.wm.save_as_mainfile(filepath=DST)
print("SAVED_V76", flush=True)
