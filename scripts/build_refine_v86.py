"""鴨川と桂川（部品v72、モデルv86）

使い方：
    blender --background heian_daidairi_detail_v85.blend \\
        --python build_refine_v86.py

モデルv85を開き、京の東西の外側に鴨川・桂川を置いて
heian_daidairi_detail_v86.blend として保存する。

内容（2026-12-06）：
- 利用者の提案 `docs/proposal/01_non-building-enrichment.md`
  の E3「河川と水路」の残件。御溝水（v73）は済み。堀川・
  西堀川運河は v81 で東市・西市の屋台列と干渉するため見送り
  済み。右京の湿地は後の回に残す。この回は鴨川・桂川だけを
  扱う。E6 の残件「筏と小舟」は、置く水面がこれまで無かった
  ため後の回に残してきたが、この回で河原と流れができたので
  次の回以降に河原の小舟を置けるようになる。E8・E9・E10
  には手をつけていない。E9 は利用者の判断待ちの選択制の
  ため対象外とした
- 提案は「鴨川：広い河原（砂礫）＋細い流れとして模式で置く
  （確度C）。桂川：同様の表現（確度C）」。当時の流路は現在
  と異なる可能性があり、河原が広かったとされるため、流れは
  河原の中で蛇行させる
- 位置：市街の建物は x=±2162.8 まで（v85 で確認）。その外側
  x>2200・x<-2200 にはオブジェクトが無いことを確認済み。
  地面の板は x=±2350・y=-4100〜1900 まで。河原はその内側に
  収める。鴨川の河原は x=2210〜2350（幅140m）、桂川の河原は
  x=-2350〜-2210（幅140m）。南北は y=-4050〜1850（長さ
  5900m）で、地面の板の端まで通す（川は模型の外へ続く）
- 河原は新規素材 MAT_RiverGravel（淡い灰褐色の砂礫）の薄い板
  （上面 z=0.03）。流れは既存の MAT_Water.002 の薄い板
  （上面 z=0.055、御溝水と同じ高さ）で、河原の中で蛇行する。
  鴨川の流れは中心 x=2290±20m・半幅12m、桂川の流れは中心
  x=-2290±20m・半幅15m（桂川をやや広く）。蛇行の波長は
  1600m、東西で位相をずらす
- 河原・流れとも 50m ごとの区切りで頂点列を作るリボン
  メッシュ（from_pydata のみ。bpy.ops は使わない）で、川
  あたり2メッシュ・計4オブジェクト。建物ではないため、
  朝庭・内裏南庭・宴の松原には触れない
- 新規分は新規コレクション COL_63_ExteriorRefine59、
  evidence=procedural_env（E3 の御溝水と同じ扱い）
"""

import bpy
import math

SRC = "/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v85.blend"
DST = "/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v86.blend"

Y0, Y1, STEP = -4050.0, 1850.0, 50.0

mat_water = bpy.data.materials.get("MAT_Water.002")
assert mat_water is not None, "MAT_Water.002 missing"

mat_gravel = bpy.data.materials.get("MAT_RiverGravel")
if mat_gravel is None:
    mat_gravel = bpy.data.materials.new("MAT_RiverGravel")
    mat_gravel.use_nodes = True
    bsdf = mat_gravel.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.45, 0.40, 0.32, 1.0)
    bsdf.inputs["Roughness"].default_value = 1.0

def ribbon_mesh(name, center_fn, half_width, z_bottom, z_top):
    """南北に伸びる帯状メッシュ。上面・下面・側面を持つ薄い板。
    center_fn(y) が帯の中心 x を返す。原点は (0,0,0)。"""
    ys = []
    y = Y0
    while y <= Y1 + 1e-6:
        ys.append(y)
        y += STEP
    n = len(ys)
    verts = []
    # 上面の左右列（z_top）、下面の左右列（z_bottom）
    for y in ys:
        cx = center_fn(y)
        verts.append((cx - half_width, y, z_top))
        verts.append((cx + half_width, y, z_top))
    for y in ys:
        cx = center_fn(y)
        verts.append((cx - half_width, y, z_bottom))
        verts.append((cx + half_width, y, z_bottom))
    quads = []
    for i in range(n - 1):
        # 上面
        quads.append((2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1))
        # 下面（裏向き）
        quads.append((2 * n + 2 * i, 2 * n + 2 * i + 1,
                      2 * n + 2 * i + 3, 2 * n + 2 * i + 2))
        # 側面（西・東）
        quads.append((2 * i, 2 * n + 2 * i, 2 * n + 2 * i + 2, 2 * i + 2))
        quads.append((2 * i + 1, 2 * i + 3, 2 * n + 2 * i + 3, 2 * n + 2 * i + 1))
    # 南北の端面
    quads.append((0, 1, 2 * n + 1, 2 * n))
    quads.append((2 * n - 2, 2 * n, 4 * n - 1, 2 * n - 1))
    m = bpy.data.meshes.new(name)
    m.from_pydata(verts, [], quads)
    m.update()
    return m

# 鴨川（東）：河原は直線の帯、流れは蛇行
def kamo_center(y):
    return 2290.0 + 20.0 * math.sin(2.0 * math.pi * (y - Y0) / 1600.0 + 0.3)

# 桂川（西）：河原は直線の帯、流れは蛇行（位相をずらす）
def katsura_center(y):
    return -2290.0 + 20.0 * math.sin(2.0 * math.pi * (y - Y0) / 1600.0 + 1.9)

mesh_kamo_bed = ribbon_mesh("KamoRiverBed", lambda y: 2280.0, 70.0, 0.01, 0.03)
mesh_kamo_bed.materials.append(mat_gravel)
mesh_kamo_water = ribbon_mesh("KamoRiverWater", kamo_center, 12.0, 0.035, 0.055)
mesh_kamo_water.materials.append(mat_water)
mesh_katsura_bed = ribbon_mesh("KatsuraRiverBed", lambda y: -2280.0, 70.0, 0.01, 0.03)
mesh_katsura_bed.materials.append(mat_gravel)
mesh_katsura_water = ribbon_mesh("KatsuraRiverWater", katsura_center, 15.0, 0.035, 0.055)
mesh_katsura_water.materials.append(mat_water)
print("MESHES ok kamo_bed=%d kamo_water=%d katsura_bed=%d katsura_water=%d" % (
    len(mesh_kamo_bed.vertices), len(mesh_kamo_water.vertices),
    len(mesh_katsura_bed.vertices), len(mesh_katsura_water.vertices)),
    flush=True)

col = bpy.data.collections.new("COL_63_ExteriorRefine59")
bpy.context.scene.collection.children.link(col)

def new_obj(name, mesh):
    ob = bpy.data.objects.new(name, mesh)
    ob["evidence"] = "procedural_env"
    col.objects.link(ob)
    return ob

new_obj("KAMO_RiverBed", mesh_kamo_bed)
new_obj("KAMO_RiverWater", mesh_kamo_water)
new_obj("KATSURA_RiverBed", mesh_katsura_bed)
new_obj("KATSURA_RiverWater", mesh_katsura_water)

print("OBJECTS=%d" % len(col.objects), flush=True)
assert len(col.objects) == 4, "river objects missing"

bpy.ops.wm.save_as_mainfile(filepath=DST)
print("SAVED_V86", flush=True)
