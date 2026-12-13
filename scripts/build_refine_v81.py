"""紫宸殿南庭の左近の梅・右近の橘（部品v67、モデルv81）

使い方：
    blender --background heian_daidairi_detail_v80.blend \\
        --python build_refine_v81.py

モデルv80を開き、紫宸殿の南庭（白砂）に左近の梅と右近の橘
を植えて heian_daidairi_detail_v81.blend として保存する。

内容（2026-12-05）：
- 利用者の提案 `docs/proposal/01_non-building-enrichment.md`
  の E5「植生の作り分け」の残件。基準年（9世紀前半）の紫宸殿
  南庭は左近の梅・右近の橘（左近が桜に替わるのは承和年間
  834〜848頃とされるため、桜にしない。確度B）。利用者の
  環境・植生レイヤー（v22）にはあるが、この大内裏モデルの
  系譜にはまだ無かった（v80に梅・橘のオブジェクトは無い
  ことを確認済み。§71の「E5はすべて実施済み」は利用者側の
  実装を含めた記述で、この系譜では未実施だった）
- 紫宸殿は x 259〜301・y 723〜747（南面 y=723、中心 x=280）。
  南庭の白砂は CONJ_SAND_DAIRI_Sand（x 205〜355・y 705〜723、
  上面 z=0.1）。白砂の上に、殿の正面階段を挟むように2本を
  対で植える。左近＝東（天皇が南を向いたときの左手）＝梅を
  x=287、右近＝西＝橘を x=273、いずれも y=717（南面から
  6m南。南の承明門の基壇は y 692.7〜711.3・x 268.1〜291.9
  まで張り出すため、白砂のうち基壇の北縁から北の帯に置く）。
  間隔14m。安福殿（推定、x 約232）や南の回廊（y 約677）
  にはかからない
- 梅：高さ約5.5m。幹（高さ2.6m）＋3本の枝＋淡い桃色の花の
  樹冠3塊（新規素材 MAT_PlumBlossom）。橘：高さ約4.8m。
  幹（高さ2.2m）＋枝＋濃い緑の常緑の樹冠3塊（新規素材
  MAT_TachibanaGreen）に、実の小球12個（新規素材
  MAT_TachibanaFruit、橙色）を付けた形。幹は既存の
  MAT_TrunkBrown。樹種ごとに1つのメッシュ（梅は2素材、
  橘は3素材）で作る。大きさ・向きは固定（対の樹のため
  乱数は使わない）
- 置く前に各位置の周囲2.5mに固い物が無いことを照合する
  （白砂・地面・犬走りは除く）。建物ではないため、朝庭・
  内裏南庭・宴の松原には触れない。常設の景観のため日常の
  画にも出る
- 新規分は新規コレクション COL_58_ExteriorRefine54、
  evidence=procedural_veg（E5 の扱いどおり）
"""

import bpy
import math
import random
from mathutils import Vector

SRC = "/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v80.blend"
DST = "/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v81.blend"

random.seed(818)

# ---- メッシュ組み立て用ヘルパー（from_pydata のみ。bpy.ops は使わない） ----
def add_cyl(verts, faces, p0, p1, r0, r1, n, mat):
    """2点間をつなぐ先細りの円柱（両端に蓋付き）。"""
    d = Vector(p1) - Vector(p0)
    length = d.length
    d.normalize()
    # d に直交する基底
    up = Vector((0.0, 0.0, 1.0)) if abs(d.z) < 0.9 else Vector((1.0, 0.0, 0.0))
    u = d.cross(up).normalized()
    v = d.cross(u).normalized()
    b0 = len(verts)
    for i in range(n):
        a = 2.0 * math.pi * i / n
        off = u * math.cos(a) + v * math.sin(a)
        verts.append(tuple(Vector(p0) + off * r0))
    b1 = len(verts)
    for i in range(n):
        a = 2.0 * math.pi * i / n
        off = u * math.cos(a) + v * math.sin(a)
        verts.append(tuple(Vector(p1) + off * r1))
    for i in range(n):
        j = (i + 1) % n
        faces.append(((b0 + i, b0 + j, b1 + j, b1 + i), mat))
    c0 = len(verts)
    verts.append(tuple(p0))
    for i in range(n):
        j = (i + 1) % n
        faces.append(((c0, b0 + j, b0 + i), mat))
    c1 = len(verts)
    verts.append(tuple(p1))
    for i in range(n):
        j = (i + 1) % n
        faces.append(((c1, b1 + i, b1 + j), mat))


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


def make_mat(name, color, roughness=1.0):
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        bsdf = mat.node_tree.nodes["Principled BSDF"]
        bsdf.inputs["Base Color"].default_value = (color[0], color[1], color[2], 1.0)
        bsdf.inputs["Roughness"].default_value = roughness
    return mat


def build_mesh(name, mats, builder):
    verts, faces = [], []
    builder(verts, faces)
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], [f for f, _ in faces])
    for poly, (_, mi) in zip(mesh.polygons, faces):
        poly.material_index = mi
    mesh.update()
    for m in mats:
        mesh.materials.append(m)
    print("%s verts=%d faces=%d" % (name, len(mesh.vertices), len(mesh.polygons)), flush=True)
    return mesh


# ---- 素材 ----
mat_trunk = bpy.data.materials.get("MAT_TrunkBrown")
assert mat_trunk is not None, "MAT_TrunkBrown not found"
mat_plum = make_mat("MAT_PlumBlossom", (0.88, 0.68, 0.70))
mat_tachi = make_mat("MAT_TachibanaGreen", (0.09, 0.26, 0.10))
mat_fruit = make_mat("MAT_TachibanaFruit", (0.80, 0.38, 0.08), roughness=0.6)

# ---- 梅（左近）のメッシュ：幹＋枝3本＋花の樹冠3塊 ----
def build_plum(verts, faces):
    add_cyl(verts, faces, (0, 0, 0), (0, 0, 2.6), 0.24, 0.15, 8, 0)
    for p1 in ((0.9, 0.5, 4.0), (-0.8, 0.6, 3.9), (0.2, -0.9, 4.1)):
        add_cyl(verts, faces, (0, 0, 2.4), p1, 0.09, 0.04, 6, 0)
    add_ellipsoid(verts, faces, (0, 0, 4.3), (2.3, 2.1, 1.3), 6, 10, 1)
    add_ellipsoid(verts, faces, (-1.1, 0.5, 3.9), (1.5, 1.4, 0.9), 5, 8, 1)
    add_ellipsoid(verts, faces, (1.2, -0.4, 4.0), (1.4, 1.3, 0.9), 5, 8, 1)

mesh_plum = build_mesh("PlumSakon", (mat_trunk, mat_plum), build_plum)

# ---- 橘（右近）のメッシュ：幹＋枝＋常緑の樹冠3塊＋実12個 ----
def build_tachi(verts, faces):
    add_cyl(verts, faces, (0, 0, 0), (0, 0, 2.2), 0.20, 0.13, 8, 0)
    for p1 in ((0.7, 0.4, 3.3), (-0.7, 0.3, 3.2), (0.1, -0.7, 3.4)):
        add_cyl(verts, faces, (0, 0, 2.0), p1, 0.08, 0.04, 6, 0)
    add_ellipsoid(verts, faces, (0, 0, 3.6), (1.9, 1.8, 1.2), 6, 10, 1)
    add_ellipsoid(verts, faces, (-0.9, 0.4, 3.3), (1.2, 1.1, 0.8), 5, 8, 1)
    add_ellipsoid(verts, faces, (1.0, -0.3, 3.4), (1.1, 1.1, 0.8), 5, 8, 1)
    # 実：主樹冠の表面に12個
    for i in range(12):
        az = i * (2.0 * math.pi / 12.0) + 0.26
        pol = 0.9 + (i % 3) * 0.35
        px = 1.85 * math.sin(pol) * math.cos(az)
        py = 1.75 * math.sin(pol) * math.sin(az)
        pz = 3.6 + 1.15 * math.cos(pol)
        add_ellipsoid(verts, faces, (px, py, pz), (0.09, 0.09, 0.09), 3, 6, 2)

mesh_tachi = build_mesh("TachibanaUkon", (mat_trunk, mat_tachi, mat_fruit), build_tachi)

# ---- 配置前の照合：各位置の周囲2.5mに固い物が無いこと ----
SKIP_PREFIX = ("CONJ_SAND_", "CITY_Ground", "CITY_SuzakuRoad", "APRON_")

def world_bbox(ob):
    mw = ob.matrix_world
    corners = [mw @ Vector(c) for c in ob.bound_box]
    xs = [c.x for c in corners]
    ys = [c.y for c in corners]
    zs = [c.z for c in corners]
    return min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)

obstacles = []
for ob in bpy.data.objects:
    if ob.type != 'MESH':
        continue
    if any(ob.name.startswith(s) for s in SKIP_PREFIX):
        continue
    x0, x1, y0, y1, z0, z1 = world_bbox(ob)
    if z1 < 0.5:  # 地面・低い物は無視
        continue
    obstacles.append((ob.name, x0, x1, y0, y1, z1))
print("OBSTACLES=%d" % len(obstacles), flush=True)

PLACES = (("TREE_PlumSakon", mesh_plum, 287.0, 717.0, math.radians(20.0)),
          ("TREE_TachibanaUkon", mesh_tachi, 273.0, 717.0, math.radians(140.0)))

col = bpy.data.collections.new("COL_58_ExteriorRefine54")
bpy.context.scene.collection.children.link(col)

n_obj = 0
for (name, mesh, x, y, rot) in PLACES:
    hit = None
    for (oname, x0, x1, y0, y1, z1) in obstacles:
        if x0 - 2.5 < x < x1 + 2.5 and y0 - 2.5 < y < y1 + 2.5:
            hit = oname
            break
    if hit:
        print("SKIP %s at (%.1f, %.1f): blocked by %s" % (name, x, y, hit), flush=True)
        continue
    ob = bpy.data.objects.new(name, mesh)
    ob.location = (x, y, 0.1)  # 白砂の上面
    ob.rotation_euler = (0.0, 0.0, rot)
    ob["evidence"] = "procedural_veg"
    col.objects.link(ob)
    n_obj += 1
    print("PLACED %s at (%.1f, %.1f)" % (name, x, y), flush=True)

print("TREES=%d" % n_obj, flush=True)
assert n_obj == 2, "expected 2 trees, placed %d" % n_obj

bpy.ops.wm.save_as_mainfile(filepath=DST)
print("SAVED_V81", flush=True)
