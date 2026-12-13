"""神泉苑の庭と法成橋のスクリプト（部品v53、モデルv67）

使い方：
    blender --background heian_daidairi_detail_v66.blend \
        --python build_refine_v67.py

モデルv66を開き、神泉苑の庭を整えて法成橋を架け、
heian_daidairi_detail_v67.blend として保存する。

内容（2026-12-03）：
- 神泉苑は区画全体（300m×400m）が池の面になっていて、
  堂が水面に浮いた状態だった。池は区画の南寄りの一角
  （210m×210m）に限られているものとして、残りに庭の
  地面を敷いた（元の池の面は残し、その上に地面を重ねて
  池の範囲だけを見せる。池は地面より少し低くした）
- 池の北岸から中島を置き、岸と中島のあいだに法成橋
  （太鼓橋、長さ約14.5m）を架けた。中島には松を1本
  植えた（既存の苑の松と同じ素材）
- 新規分は専用コレクション COL_47_ExteriorRefine43、
  evidence=procedural_city

利用者の提案 docs/proposal/01_non-building-enrichment.md の
E1〜E10 には手をつけていない。
"""
import bpy
import math
from mathutils import Vector

col = bpy.data.collections.new("COL_47_ExteriorRefine43")
bpy.context.scene.collection.children.link(col)

pond = bpy.data.objects["LM_SHINSENEN_Pond"]
FID = pond.get("facility_id", "")

ground_mat = bpy.data.materials.get("MAT_GardenGround")
if ground_mat is None:
    ground_mat = bpy.data.materials.new("MAT_GardenGround")
    ground_mat.use_nodes = True
    bsdf = ground_mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.42, 0.47, 0.34, 1.0)
    bsdf.inputs["Roughness"].default_value = 1.0
STONE = bpy.data.materials["MAT_Stone"]
WOOD = bpy.data.materials["MAT_WoodDark"]
VERM = bpy.data.materials["MAT_Vermilion"]
TRUNK = bpy.data.materials["MAT_TrunkBrown"]
PINE = bpy.data.materials["MAT_PineGreen"]

def mk(name, mesh, mat):
    mesh.materials.append(mat)
    o = bpy.data.objects.new(name, mesh)
    o["facility_id"] = FID
    o["evidence"] = "procedural_city"
    col.objects.link(o)
    return o

def box(name, cx, cy, cz, sx, sy, sz, mat):
    verts = [(cx - sx / 2, cy - sy / 2, cz - sz / 2),
             (cx + sx / 2, cy - sy / 2, cz - sz / 2),
             (cx + sx / 2, cy + sy / 2, cz - sz / 2),
             (cx - sx / 2, cy + sy / 2, cz - sz / 2),
             (cx - sx / 2, cy - sy / 2, cz + sz / 2),
             (cx + sx / 2, cy - sy / 2, cz + sz / 2),
             (cx + sx / 2, cy + sy / 2, cz + sz / 2),
             (cx - sx / 2, cy + sy / 2, cz + sz / 2)]
    faces = [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1),
             (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
    mesh = bpy.data.meshes.new(name + "_mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    return mk(name, mesh, mat)

def beam(name, p1, p2, half_h, half_t, mat):
    """YZ平面内の線分に沿う角材（X方向に half_t）。"""
    d = p2 - p1
    if d.length < 1e-6:
        return None
    d.normalize()
    n = Vector((0.0, -d.z, d.y))
    if n.length < 1e-6:
        n = Vector((0.0, 1.0, 0.0))
    n.normalize()
    verts = []
    for s in (p1, p2):
        for sn in (-1, 1):
            for sa in (-1, 1):
                v = s + n * (half_h * sn) + Vector((half_t * sa, 0, 0))
                verts.append(tuple(v))
    faces = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 2, 6, 4),
             (1, 5, 7, 3), (2, 3, 7, 6), (0, 4, 5, 1)]
    mesh = bpy.data.meshes.new(name + "_mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    return mk(name, mesh, mat)

# ---------------------------------------------------------------- 庭の地面
# 区画 x650..950, y-470..-70。池は x695..905, y-415..-205 に限る
box("LM_SHINSENEN_Garden_N", 800, -137.5, 0.0, 300, 135, 0.12, ground_mat)
box("LM_SHINSENEN_Garden_S", 800, -442.5, 0.0, 300, 55, 0.12, ground_mat)
box("LM_SHINSENEN_Garden_W", 672.5, -310, 0.0, 45, 210, 0.12, ground_mat)
box("LM_SHINSENEN_Garden_E", 927.5, -310, 0.0, 45, 210, 0.12, ground_mat)

# ---------------------------------------------------------------- 中島
box("LM_SHINSENEN_Island_Lo", 800, -228, 0.05, 27, 20, 0.34, ground_mat)
box("LM_SHINSENEN_Island_Hi", 800, -228, 0.32, 23.5, 16.5, 0.20, ground_mat)
box("LM_SHINSENEN_Island_EdgeN", 800, -219.6, 0.44, 23.5, 0.35, 0.14, STONE)
box("LM_SHINSENEN_Island_EdgeS", 800, -236.4, 0.44, 23.5, 0.35, 0.14, STONE)
box("LM_SHINSENEN_Island_EdgeW", 788.1, -228, 0.44, 0.35, 16.5, 0.14, STONE)
box("LM_SHINSENEN_Island_EdgeE", 811.9, -228, 0.44, 0.35, 16.5, 0.14, STONE)

# 中島の松
trunk_mesh = bpy.data.meshes.new("IslandPine_Trunk_mesh")
tv = []
for i in range(8):
    a = 2 * math.pi * i / 8
    tv.append((796 + 0.15 * math.cos(a), -230 + 0.15 * math.sin(a), 0.42))
for i in range(8):
    a = 2 * math.pi * i / 8
    tv.append((796 + 0.10 * math.cos(a), -230 + 0.10 * math.sin(a), 1.55))
tf = []
for i in range(8):
    j = (i + 1) % 8
    tf.append((i, j, 8 + j, 8 + i))
trunk_mesh.from_pydata(tv, [], tf)
trunk_mesh.update()
mk("LM_SHINSENEN_IslandPine_Trunk", trunk_mesh, TRUNK)
for k, (r, hh, ox) in enumerate(((1.7, 1.75, 0.0), (1.3, 2.2, 0.35), (0.9, 2.6, -0.2))):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=6,
                                         location=(796 + ox, -230, hh))
    o = bpy.context.active_object
    o.name = "LM_SHINSENEN_IslandPine_Canopy%d" % k
    o.scale = (r, r, r * 0.35)
    bpy.ops.object.transform_apply(scale=True)
    o.data.materials.append(PINE)
    o["facility_id"] = FID
    o["evidence"] = "procedural_city"
    for c in list(o.users_collection):
        c.objects.unlink(o)
    col.objects.link(o)

# ---------------------------------------------------------------- 法成橋
BX = 800.0
Y0, Y1 = -205.0, -219.5
def deck_z(s):
    return 0.62 + 0.10 * s + 1.05 * 4 * s * (1 - s)
NSEG = 9
pts = []
for i in range(NSEG + 1):
    s = i / NSEG
    pts.append(Vector((BX, Y0 + (Y1 - Y0) * s, deck_z(s))))
for i in range(NSEG):
    beam("LM_SHINSENEN_Bridge_Deck%d" % i, pts[i], pts[i + 1], 0.06, 1.30, WOOD)
# 高欄
for side in (-1, 1):
    for i in range(NSEG + 1):
        p = pts[i] + Vector((side * 1.22, 0, 0))
        box("LM_SHINSENEN_Bridge_Post%s_%d" % ("W" if side < 0 else "E", i),
            p.x, p.y, p.z + 0.36, 0.09, 0.09, 0.78, WOOD)
    for i in range(NSEG):
        a = pts[i] + Vector((side * 1.22, 0, 0.80))
        b = pts[i + 1] + Vector((side * 1.22, 0, 0.80))
        beam("LM_SHINSENEN_Bridge_Rail%s_%d" % ("W" if side < 0 else "E", i),
             a, b, 0.05, 0.05, VERM)
        a2 = pts[i] + Vector((side * 1.22, 0, 0.42))
        b2 = pts[i + 1] + Vector((side * 1.22, 0, 0.42))
        beam("LM_SHINSENEN_Bridge_Mid%s_%d" % ("W" if side < 0 else "E", i),
             a2, b2, 0.035, 0.035, VERM)
# 橋脚
for s in (0.08, 0.5, 0.92):
    y = Y0 + (Y1 - Y0) * s
    z = deck_z(s)
    for side in (-1, 1):
        box("LM_SHINSENEN_Bridge_Pier", BX + side * 0.95, y, (z - 0.2) / 2,
            0.16, 0.16, z + 0.2, WOOD)
# 橋の両端の石段
box("LM_SHINSENEN_Bridge_StepN1", BX, -204.2, 0.30, 2.6, 0.7, 0.20, STONE)
box("LM_SHINSENEN_Bridge_StepN2", BX, -203.6, 0.13, 2.6, 0.6, 0.14, STONE)
box("LM_SHINSENEN_Bridge_StepS1", BX, -220.2, 0.52, 2.6, 0.7, 0.16, STONE)

print("SHINSENEN_DONE", flush=True)
bpy.ops.wm.save_as_mainfile(
    filepath="/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v67.blend")
print("SAVED_V67", flush=True)
