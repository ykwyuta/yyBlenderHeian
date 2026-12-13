"""ランドマークの瓦のスクリプト（部品v52、モデルv66）

使い方：
    blender --background heian_daidairi_detail_v65.blend \
        --python build_refine_v66.py

モデルv65を開き、ランドマークの屋根に軽量版の瓦を敷いて
heian_daidairi_detail_v66.blend として保存する。

内容（2026-12-03）：
- 軽量版の瓦の全棟展開（部品v37）では市街コレクションが
  対象外だったため、ランドマーク（東寺・西寺・神泉苑）の
  屋根は瓦素材の平らな面のままだった。東寺と西寺の堂・
  鐘楼・五重塔の各層、神泉苑の堂の屋根に、軽量版と同じ
  見た目の瓦（段ごとの帯＋丸瓦の列）を敷いた
- ランドマークの屋根は生成方式が大内裏側と違うため、帯
  の配置は屋根メッシュの等高線から決め、高さはその線
  上の実測を使った
- 新規分は専用コレクション COL_46_ExteriorRefine42、
  evidence=procedural_city（市街レイヤーの属性に合わせる）

利用者の提案 docs/proposal/01_non-building-enrichment.md の
E1〜E10 には手をつけていない。
"""
import bpy
import math
from mathutils import Vector

def base_name(o):
    n = o.name
    return n.rsplit(".", 1)[0] if "." in n and n.rsplit(".", 1)[1].isdigit() else n

def wbbox(o):
    pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
    return (min(p.x for p in pts), max(p.x for p in pts),
            min(p.y for p in pts), max(p.y for p in pts),
            min(p.z for p in pts), max(p.z for p in pts))

col = bpy.data.collections.new("COL_46_ExteriorRefine42")
bpy.context.scene.collection.children.link(col)

TILE = bpy.data.materials["MAT_RoofTile"]

def loop_at(verts, edges, z, cx, cy):
    pts = []
    for a, b in edges:
        za, zb = verts[a].z, verts[b].z
        if (za - z) * (zb - z) < 0:
            t = (z - za) / (zb - za)
            p = verts[a] + (verts[b] - verts[a]) * t
            pts.append(p)
    if len(pts) < 3:
        return None
    # 近い点を間引く
    pts.sort(key=lambda p: math.atan2(p.y - cy, p.x - cx))
    out = []
    for p in pts:
        if not out or (p - out[-1]).length > 0.05:
            out.append(p)
    if len(out) > 1 and (out[0] - out[-1]).length <= 0.05:
        out.pop()
    return out if len(out) >= 3 else None

def perimeter(loop):
    cum = [0.0]
    for i in range(len(loop)):
        cum.append(cum[-1] + (loop[(i + 1) % len(loop)] - loop[i]).length)
    return cum

def point_at(loop, cum, frac):
    total = cum[-1]
    s = frac * total
    for i in range(len(loop)):
        if cum[i + 1] >= s:
            seg = cum[i + 1] - cum[i]
            t = 0.0 if seg < 1e-9 else (s - cum[i]) / seg
            return loop[i] + (loop[(i + 1) % len(loop)] - loop[i]) * t
    return loop[0]

def offset_out(p, cx, cy, d=0.014):
    v = Vector((p.x - cx, p.y - cy, 0.0))
    if v.length < 1e-6:
        return p
    v.normalize()
    return p + v * d + Vector((0, 0, 0.004))

n_roof = 0
total_v = 0
skipped = []
for o in list(bpy.data.objects):
    b = base_name(o)
    if not b.startswith("LM_"):
        continue
    if "Lantern" in b or "Pond" in b or "Tree" in b:
        continue
    if not (b.endswith("_Roof") or "_Tier" in b or b.endswith("_RoofTop")):
        continue
    if not o.data.materials or o.data.materials[0] != TILE:
        continue
    if bpy.data.objects.get(b + "_Tiles") is not None:
        skipped.append(b + "(already)")
        continue
    x0, x1, y0, y1, z0, z1 = wbbox(o)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    if z1 - z0 < 0.5 or (x1 - x0) < 1.2:
        skipped.append(b + "(small)")
        continue
    mw = o.matrix_world
    verts = [mw @ v.co for v in o.data.vertices]
    edges = set()
    for poly in o.data.polygons:
        vs = list(poly.vertices)
        for i in range(len(vs)):
            a, bb = vs[i], vs[(i + 1) % len(vs)]
            edges.add((min(a, bb), max(a, bb)))
    edges = list(edges)
    # 等高線の列
    levels = []
    z = z0 + 0.06
    while z < z1 - 0.04:
        lp = loop_at(verts, edges, z, cx, cy)
        if lp is not None:
            cum = perimeter(lp)
            if cum[-1] > 0.6:
                levels.append((lp, cum))
        z += 0.16
    if len(levels) < 2:
        skipped.append(b + "(levels)")
        continue
    verts_out = []
    faces_out = []
    # 段ごとの帯
    for li in range(len(levels) - 1):
        lo, cum_lo = levels[li]
        hi, cum_hi = levels[li + 1]
        # 下の輪郭の各点に対応する周長比で上の点を取り、帯を作る
        idx_lo = []
        idx_hi = []
        for i, p in enumerate(lo):
            frac = cum_lo[i] / cum_lo[-1]
            q = point_at(hi, cum_hi, frac)
            idx_lo.append(len(verts_out))
            verts_out.append(tuple(offset_out(p, cx, cy)))
            idx_hi.append(len(verts_out))
            verts_out.append(tuple(offset_out(q, cx, cy)))
        m = len(lo)
        for i in range(m):
            j = (i + 1) % m
            faces_out.append((idx_lo[i], idx_lo[j], idx_hi[j], idx_hi[i]))
    # 丸瓦の列（軒の輪郭の約0.55mごと）
    lo, cum_lo = levels[0]
    total = cum_lo[-1]
    n_rib = max(4, int(total / 0.55))
    for r in range(n_rib):
        frac = r / n_rib
        cols = []
        for lp, cum in levels:
            c = point_at(lp, cum, frac)
            # 接線方向に±0.03ずらした2点
            ahead = point_at(lp, cum, frac + 0.03 / cum[-1])
            tang = ahead - c
            tang.z = 0.0
            if tang.length < 1e-6:
                tang = Vector((1, 0, 0))
            tang.normalize()
            pair = []
            for sgn in (-1, 1):
                p = c + tang * (0.032 * sgn)
                pair.append(len(verts_out))
                verts_out.append(tuple(offset_out(p, cx, cy, 0.02)))
            cols.append(pair)
        for i in range(len(cols) - 1):
            faces_out.append((cols[i][0], cols[i][1],
                              cols[i + 1][1], cols[i + 1][0]))
    mesh = bpy.data.meshes.new(b + "_Tiles_mesh")
    mesh.from_pydata(verts_out, [], faces_out)
    mesh.update()
    mesh.materials.append(TILE)
    obj = bpy.data.objects.new(b + "_Tiles", mesh)
    obj["facility_id"] = o.get("facility_id", "")
    obj["evidence"] = "procedural_city"
    col.objects.link(obj)
    n_roof += 1
    total_v += len(verts_out)
    print("LM_TILES %s levels %d verts %d" % (b, len(levels), len(verts_out)), flush=True)
print("ROOFS %d VERTS %d SKIPPED %s" % (n_roof, total_v, skipped), flush=True)

bpy.ops.wm.save_as_mainfile(
    filepath="/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v66.blend")
print("SAVED_V66", flush=True)
