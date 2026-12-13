"""生活の気配：寺の本堂の棟に止まる鳥（部品v107、モデルv121）

使い方：
    blender --background heian_daidairi_detail_v120.blend \\
        --python build_refine_v121.py

モデルv120を開き、市街の寺と東寺・西寺の本堂の棟に
止まる鳥を置いて heian_daidairi_detail_v121.blend として
保存する。

内容（2026-12-10）：
- 利用者の提案 `docs/proposal/01_non-building-enrichment.md`
  のE6「生活の気配（人以外）」の「鳥」に触れる要素。鳥は
  部品v63で遠景の群れ、部品v106で水面の水鳥までで、
  屋根に止まる鳥は一羽もなかった。寺の本堂は常夜灯
  （部品v96）までそろったが、棟の上は無地のままだった。
  E8・E10は未着手、E9は利用者の判断待ちのため対象外
- 鳥は種類を断定しない汎用の形（体長約0.45mの楕円体状の
  胴、頭、嘴、後ろへ下がる尾、細い脚）で、1つの共有
  メッシュ PerchBird を全羽で共有する。素材は既存の
  MAT_Bird（暗い灰色）
- 置き場所は市街の寺10か所（CTY_*_Belfry_Bell で特定）の
  本堂と東寺・西寺の堂の棟の上に各3羽、計36羽（確度D）。
  棟の平面位置は *_Roof_Ridge の実測範囲から求めるが、
  その上面（z=9.3）は上層屋根 *_RoofTop（上面z=9.8）の
  中に埋まっているため、高さは上層屋根の上面に合わせる
  （初版は棟の上面に置いて埋まったため作り直した）。
  棟の端の鬼瓦を避けて
  中心から東西±3.5m以内に散らし、向きは南寄りを中心に
  乱数でばらつかせる（乱数種818）。大きさ0.85〜1.15倍
- 新規コレクション COL_100_ExteriorRefine94、
  evidence=procedural_life（E6の扱いどおり）。建物では
  ないため、朝庭・内裏南庭・宴の松原には触れない。
  常設の景観のため日常の画にも出る
"""

import math
import random

import bpy
from mathutils import Vector

DST = "/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v121.blend"
rng = random.Random(818)

assert not any(o.name.startswith("PBIRD_") for o in bpy.data.objects), \
    "perching birds already exist"

# ---- 止まる鳥の共有メッシュ ----
# 前方は +Y。胴は楕円体、頭は小さい楕円体、嘴は三角錐、
# 尾は後ろへ下がる板、脚は細い四角柱2本
verts = []
faces = []


def ellipsoid(cx, cy, cz, rx, ry, rz, rings=5, segs=8):
    base = len(verts)
    verts.append((cx, cy, cz - rz))
    ring_start = []
    for i in range(1, rings):
        phi = math.pi * i / rings
        ring_start.append(len(verts))
        for j in range(segs):
            a = 2.0 * math.pi * j / segs
            verts.append((cx + rx * math.sin(phi) * math.cos(a),
                          cy + ry * math.sin(phi) * math.sin(a),
                          cz - rz * math.cos(phi)))
    top = len(verts)
    verts.append((cx, cy, cz + rz))
    for j in range(segs):
        faces.append((base, ring_start[0] + (j + 1) % segs,
                      ring_start[0] + j))
    for i in range(rings - 2):
        for j in range(segs):
            a0 = ring_start[i] + j
            a1 = ring_start[i] + (j + 1) % segs
            b0 = ring_start[i + 1] + j
            b1 = ring_start[i + 1] + (j + 1) % segs
            faces.append((a0, a1, b1, b0))
    for j in range(segs):
        faces.append((ring_start[-1] + j,
                      ring_start[-1] + (j + 1) % segs, top))


def box(cx, cy, cz, hx, hy, hz):
    b = len(verts)
    for dz in (-hz, hz):
        for dy in (-hy, hy):
            for dx in (-hx, hx):
                verts.append((cx + dx, cy + dy, cz + dz))
    for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1),
              (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
        faces.append(tuple(b + k for k in f))


# 胴：脚の上に斜めに構える形（中心z=0.20）
ellipsoid(0.0, 0.0, 0.20, 0.085, 0.16, 0.105)
# 頭
ellipsoid(0.0, 0.15, 0.32, 0.065, 0.075, 0.065)
# 嘴：前方へ伸びる三角錐
b = len(verts)
verts += [(-0.03, 0.21, 0.31), (0.03, 0.21, 0.31),
          (0.0, 0.31, 0.29), (0.0, 0.21, 0.35)]
for f in ((0, 1, 2), (0, 2, 3), (1, 3, 2), (0, 3, 1)):
    faces.append(tuple(b + k for k in f))
# 尾：後ろへ下がる板
b = len(verts)
verts += [(-0.055, -0.13, 0.22), (0.055, -0.13, 0.22),
          (0.04, -0.32, 0.08), (-0.04, -0.32, 0.08)]
faces.append((b, b + 1, b + 2, b + 3))
# 脚
box(-0.035, 0.02, 0.055, 0.012, 0.012, 0.055)
box(0.035, 0.02, 0.055, 0.012, 0.012, 0.055)

mesh = bpy.data.meshes.new("PerchBird")
mesh.from_pydata(verts, [], faces)
for poly in mesh.polygons:
    poly.use_smooth = True
mesh.update()
mat = bpy.data.materials.get("MAT_Bird")
assert mat is not None, "MAT_Bird missing"
mesh.materials.append(mat)
print("PERCHBIRD_MESH verts=%d faces=%d"
      % (len(mesh.vertices), len(mesh.polygons)), flush=True)

# ---- 置き場所：寺の本堂の棟 ----
def ridge_info(ob):
    cs = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    return ((min(c.x for c in cs) + max(c.x for c in cs)) / 2.0,
            (min(c.y for c in cs) + max(c.y for c in cs)) / 2.0,
            max(c.z for c in cs))


halls = []  # (tag, cx, cy, ztop)
for ob in bpy.data.objects:
    if ob.name.startswith("CTY_") and ob.name.endswith("_Belfry_Bell"):
        prefix = ob.name[:-len("Belfry_Bell")]
        ridge = bpy.data.objects.get(prefix + "Main_Roof_Ridge")
        top = bpy.data.objects.get(prefix + "Main_RoofTop")
        assert ridge is not None and top is not None, \
            "ridge/rooftop missing for %s" % prefix
        cx, cy, _z = ridge_info(ridge)
        halls.append((prefix.rstrip("_"), cx, cy, ridge_info(top)[2]))
for tag in ("TOJI", "SAIJI"):
    # 東寺・西寺の堂は上層屋根がなく、棟の上面がそのまま頂部
    ridge = bpy.data.objects.get("LM_%s_Hall_Roof_Ridge" % tag)
    assert ridge is not None, "ridge missing for %s" % tag
    halls.append(("LM_" + tag,) + ridge_info(ridge))
halls.sort(key=lambda h: (h[2], h[1]))
print("HALLS=%d" % len(halls), flush=True)
assert len(halls) == 12, "unexpected hall count"

col = bpy.data.collections.new("COL_100_ExteriorRefine94")
bpy.context.scene.collection.children.link(col)

n = 0
for tag, cx, cy, ztop in halls:
    offsets = [-3.2, -0.3, 2.9]
    rng.shuffle(offsets)
    for off in offsets:
        x = cx + off + rng.uniform(-0.5, 0.5)
        y = cy + rng.uniform(-0.08, 0.08)
        ob = bpy.data.objects.new("PBIRD_%s_%02d" % (tag, n + 1), mesh)
        ob.location = (x, y, ztop - 0.02)
        # 南向き（-Y）を中心にばらつかせる
        ob.rotation_euler = (0.0, 0.0,
                             math.pi + rng.uniform(-0.7, 0.7))
        s = rng.uniform(0.85, 1.15)
        ob.scale = (s, s, s)
        ob["evidence"] = "procedural_life"
        col.objects.link(ob)
        n += 1
        print("PLACED PBIRD %s at (%.1f, %.1f) z=%.2f"
              % (tag, x, y, ztop), flush=True)

print("PBIRDS=%d OBJECTS=%d" % (n, len(col.objects)), flush=True)
assert n == 36 and len(col.objects) == 36

bpy.ops.wm.save_as_mainfile(filepath=DST)
print("SAVED_V121", flush=True)
