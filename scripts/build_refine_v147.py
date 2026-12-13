"""生活の気配：宴の松原の松の樹冠に止まる鳥（部品v133、モデルv147）

使い方：
    blender --background heian_daidairi_detail_v146.blend \\
        --python build_refine_v147.py

モデルv146を開き、宴の松原の松の樹冠に止まる鳥を置いて
heian_daidairi_detail_v147.blend として保存する。

内容（2026-12-13）：
- 利用者の提案 `docs/proposal/01_non-building-enrichment.md`
  のE6「生活の気配（人以外）」の「鳥」に触れる要素。鳥は
  部品v63で遠景の群れ、部品v106で水面の水鳥、部品v107〜
  v128で寺・門・朝堂院・内裏・官衙・市・市街の住まい・
  回廊・築地塀・塔・井戸など各所の棟／屋根、部品v129で
  大路の並木の樹冠、部品v130で朱雀大路の柳の樹冠、部品
  v131で小路沿いの庭木の樹冠、部品v132で鴨川・桂川の
  河原の樹木の樹冠までで、宴の松原の松（既存14本＋
  部品v61で足した16本、計30本）の樹冠に止まる鳥は
  一羽もなかった。E8・E10は未着手、E9は利用者の
  判断待ちのため対象外
- 鳥は部品v107の共有メッシュ PerchBird（体長約0.45m、
  既存MAT_Bird）をそのまま流用し、新規メッシュは作らない
- 置き場所は各松の上段樹冠（既存分は EN_Pine_Crown の
  同位置2段のうち上段、部品v61分は MATSUBARA_Pine_CrownB）
  の上部。樹冠は楕円体（メッシュの局所範囲×倍率から
  半径を読む）として扱い、30本すべてに各2羽を120度以上
  離して計60羽止まらせた（確度D）。樹冠中心から水平半径の
  0.25〜0.55倍外れた位置で、楕円体近似の表面高さから
  0.08m沈めて枝に止まったように見せ、向きは外向きを
  中心に乱数でばらつかせる（乱数種818）。大きさ0.85〜1.15倍
- 新規コレクション COL_126_ExteriorRefine120、
  evidence=procedural_life（E6の扱いどおり）。鳥は建物では
  ないため、朝庭・内裏南庭・宴の松原に建物を足さない方針に
  反しない（松原の地面や松そのものには触れない）。
  常設の景観のため日常の画にも出る
"""

import math
import random

import bpy

DST = "/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v147.blend"
rng = random.Random(818)

assert not any(o.name.startswith("MPBIRD_") for o in bpy.data.objects), \
    "matsubara pine birds already exist"
assert "COL_126_ExteriorRefine120" not in bpy.data.collections

mesh = bpy.data.meshes.get("PerchBird")
assert mesh is not None, "PerchBird mesh missing"

# 上段樹冠を集める：既存分は同位置2段のうち高いほう、
# 部品v61分は CrownB が上段
crowns = []
groups = {}
for o in bpy.data.objects:
    if o.name.startswith("EN_Pine_Crown"):
        groups.setdefault((round(o.location.x, 1), round(o.location.y, 1)),
                          []).append(o)
for key, grp in groups.items():
    assert len(grp) == 2, "unexpected EN pine crown group %s" % (key,)
    crowns.append(max(grp, key=lambda o: o.location.z))
crowns += [o for o in bpy.data.objects
           if o.name.startswith("MATSUBARA_Pine_CrownB_")]
crowns.sort(key=lambda o: (o.location.y, o.location.x))
print("PINES=%d" % len(crowns), flush=True)
assert len(crowns) == 30, "expected 30 pines, got %d" % len(crowns)

col = bpy.data.collections.new("COL_126_ExteriorRefine120")
bpy.context.scene.collection.children.link(col)

n = 0
for idx, crown in enumerate(crowns):
    cx, cy, cz = crown.location
    vs = [v.co for v in crown.data.vertices]
    rx = max(abs(v.x) for v in vs) * crown.scale.x
    ry = max(abs(v.y) for v in vs) * crown.scale.y
    rz = max(abs(v.z) for v in vs) * crown.scale.z
    base_ang = rng.uniform(0.0, 2.0 * math.pi)
    for k in range(2):
        ang = base_ang + k * rng.uniform(2.1, 3.6)
        # その方向の水平半径（楕円）の0.25〜0.55倍の位置
        r_max = 1.0 / math.sqrt((math.cos(ang) / rx) ** 2
                                + (math.sin(ang) / ry) ** 2)
        frac = rng.uniform(0.25, 0.55)
        r = frac * r_max
        x = cx + r * math.cos(ang)
        y = cy + r * math.sin(ang)
        z = cz + rz * math.sqrt(1.0 - frac ** 2) - 0.08
        ob = bpy.data.objects.new("MPBIRD_%02d_%d" % (idx + 1, k + 1), mesh)
        ob.location = (x, y, z)
        # 外向き（樹冠中心から離れる方向）を中心にばらつかせる。
        # PerchBirdは南向き（rotation z=pi）が正面のため補正する。
        ob.rotation_euler = (0.0, 0.0, ang + math.pi / 2.0 + rng.uniform(-0.9, 0.9))
        s = rng.uniform(0.85, 1.15)
        ob.scale = (s, s, s)
        ob["evidence"] = "procedural_life"
        col.objects.link(ob)
        n += 1
        print("PLACED MPBIRD pine%02d at (%.1f, %.1f) z=%.2f"
              % (idx + 1, x, y, z), flush=True)

print("MPBIRDS=%d OBJECTS=%d" % (n, len(col.objects)), flush=True)
assert n == 60 and len(col.objects) == n

bpy.ops.wm.save_as_mainfile(filepath=DST)
print("SAVED_V147", flush=True)
