"""庶民町の炊煙（部品v68、モデルv82）

使い方：
    blender --background heian_daidairi_detail_v81.blend \\
        --python build_refine_v82.py

モデルv81を開き、庶民町の家の屋根の上に炊煙を立てて
heian_daidairi_detail_v82.blend として保存する。

内容（2026-12-05）：
- 利用者の提案 `docs/proposal/01_non-building-enrichment.md`
  の E6「生活の気配（人以外）」の残件。炊煙・干し物・筏と
  小舟・轍と水たまり・夜の灯りは利用者の環境・植生レイヤー
  （v22）にはあるが、この大内裏モデルの系譜にはまだ無かった
  （v81に SMOKE のオブジェクトは無いことを確認済み）。
  この回は炊煙だけを扱う。干し物・筏と小舟・轍と水たまり・
  夜の灯りは後の回に残す
- 提案のとおり「庶民町から細い煙を数十本」。パーティクル
  ではなく、1つの共有メッシュ（8個の扁平な楕円体の煙玉を
  重ねて積み、風で東へ流れる形）で全本を作る。煙玉は下から
  上へ大きく・薄く見えるよう重ね、1本の高さは約10m。
  夕方の画で効くが、常設の景観として日常の画にも出る
- 煙は竈の煙が屋根から立ち上る形で、庶民町の家（CTY_*
  _S<数字>_Roof）の屋根の頂上（z 約4.3〜4.4）に置く。
  貴族邸・官人宅の家や市場の屋台には置かない。市街の
  東西・南北に広がるよう、屋根を (y, x) で並べて等間隔に
  36本を選ぶ（乱数種818）。大きさは0.85〜1.25倍、向きは
  乱数でばらつかせる
- 素材は新規 MAT_Smoke（淡い灰色、Alpha 0.35 の半透明）。
  Cycles では Principled BSDF の Alpha が透過として扱わ
  れる
- 建物ではないため、朝庭・内裏南庭・宴の松原には触れない。
  E8・E9・E10には手をつけていない。E9は利用者の判断待ちの
  選択制のため対象外とした
- 新規分は新規コレクション COL_59_ExteriorRefine55、
  evidence=procedural_life（E6 の扱いどおり）
"""

import bpy
import math
import random
import re
from mathutils import Vector

SRC = "/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v81.blend"
DST = "/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v82.blend"

random.seed(818)

# ---- メッシュ組み立て用ヘルパー（from_pydata のみ。bpy.ops は使わない） ----
def add_ellipsoid(verts, faces, c, r, nlat, nlon, mat):
    """中心 c、半径 r の楕円体（極は三角、胴は四角）。"""
    cx, cy, cz = c
    rx, ry, rz = r
    top = len(verts)
    verts.append((cx, cy, cz + rz))
    rings = []
    for i in range(1, nlat):
        phi = math.pi * i / nlat
        sp, cp = math.sin(phi), math.cos(phi)
        ring = []
        for j in range(nlon):
            th = 2.0 * math.pi * j / nlon
            ring.append(len(verts))
            verts.append((cx + rx * sp * math.cos(th),
                          cy + ry * sp * math.sin(th),
                          cz + rz * cp))
        rings.append(ring)
    bot = len(verts)
    verts.append((cx, cy, cz - rz))
    for j in range(nlon):
        faces.append(((top, rings[0][(j + 1) % nlon], rings[0][j]), mat))
    for ri in range(len(rings) - 1):
        for j in range(nlon):
            j2 = (j + 1) % nlon
            faces.append(((rings[ri][j], rings[ri][j2],
                           rings[ri + 1][j2], rings[ri + 1][j]), mat))
    for j in range(nlon):
        faces.append(((bot, rings[-1][j], rings[-1][(j + 1) % nlon]), mat))


def make_mat_smoke():
    mat = bpy.data.materials.get("MAT_Smoke")
    if mat is None:
        mat = bpy.data.materials.new("MAT_Smoke")
        mat.use_nodes = True
        bsdf = mat.node_tree.nodes["Principled BSDF"]
        bsdf.inputs["Base Color"].default_value = (0.80, 0.80, 0.80, 1.0)
        bsdf.inputs["Alpha"].default_value = 0.30
        bsdf.inputs["Roughness"].default_value = 1.0
        mat.blend_method = 'BLEND'
    return mat


# ---- 煙のメッシュ：8個の煙玉を重ねて積み、東へ流れる ----
# 隣り合う煙玉が半分ほど重なる間隔にし、数珠つなぎに見えない
# ようにする。(中心z, 中心xのずれ, 中心yのずれ, 半径x, 半径y, 半径z)
PUFFS = (
    (0.5, 0.00, 0.00, 0.50, 0.45, 0.65),
    (1.7, 0.25, 0.08, 0.65, 0.60, 0.75),
    (2.9, 0.55, 0.05, 0.80, 0.75, 0.85),
    (4.1, 0.85, -0.05, 0.95, 0.90, 0.95),
    (5.3, 1.15, 0.05, 1.10, 1.00, 1.00),
    (6.5, 1.45, -0.05, 1.20, 1.10, 1.05),
    (7.7, 1.75, 0.05, 1.30, 1.20, 1.10),
    (8.9, 2.05, -0.05, 1.40, 1.30, 1.15),
)

mat_smoke = make_mat_smoke()
verts, faces = [], []
for (cz, dx, dy, rx, ry, rz) in PUFFS:
    add_ellipsoid(verts, faces, (dx, dy, cz), (rx, ry, rz), 6, 10, 0)
mesh_smoke = bpy.data.meshes.new("SmokeColumn")
mesh_smoke.from_pydata(verts, [], [f for f, _ in faces])
for poly, (_, mi) in zip(mesh_smoke.polygons, faces):
    poly.material_index = mi
mesh_smoke.update()
mesh_smoke.materials.append(mat_smoke)
print("SMOKE_MESH verts=%d faces=%d" % (len(mesh_smoke.vertices), len(mesh_smoke.polygons)), flush=True)

# ---- 庶民町の家の屋根を集める（CTY_<tag>_S<数字>_Roof） ----
pat = re.compile(r"^CTY_.+_S\d+_Roof$")
roofs = []
for ob in bpy.data.objects:
    if ob.type != 'MESH' or not pat.match(ob.name):
        continue
    mw = ob.matrix_world
    cs = [mw @ Vector(c) for c in ob.bound_box]
    cx = sum(c.x for c in cs) / 8.0
    cy = sum(c.y for c in cs) / 8.0
    ztop = max(c.z for c in cs)
    roofs.append((ob.name, cx, cy, ztop))
print("COMMONER_ROOFS=%d" % len(roofs), flush=True)
assert len(roofs) > 100, "too few commoner roofs"

# 市街に広がるよう (y, x) で並べて等間隔に36本選ぶ
roofs.sort(key=lambda r: (r[2], r[1]))
N_SMOKE = 36
stride = len(roofs) / N_SMOKE
chosen = [roofs[int(i * stride)] for i in range(N_SMOKE)]
xs = [c[1] for c in chosen]
ys = [c[2] for c in chosen]
print("CHOSEN X %.1f..%.1f Y %.1f..%.1f" % (min(xs), max(xs), min(ys), max(ys)), flush=True)

col = bpy.data.collections.new("COL_59_ExteriorRefine55")
bpy.context.scene.collection.children.link(col)

n_obj = 0
for (name, cx, cy, ztop) in chosen:
    ob = bpy.data.objects.new("SMOKE_" + name[:-5], mesh_smoke)
    ob.location = (cx, cy, ztop - 0.2)
    ob.rotation_euler = (0.0, 0.0, random.uniform(0.0, 2.0 * math.pi))
    s = random.uniform(0.85, 1.25)
    ob.scale = (s, s, s)
    ob["evidence"] = "procedural_life"
    col.objects.link(ob)
    n_obj += 1
    print("PLACED SMOKE at (%.1f, %.1f) z=%.2f from %s" % (cx, cy, ztop, name), flush=True)

print("SMOKES=%d" % n_obj, flush=True)
assert n_obj == N_SMOKE, "expected %d smokes, placed %d" % (N_SMOKE, n_obj)

bpy.ops.wm.save_as_mainfile(filepath=DST)
print("SAVED_V82", flush=True)
