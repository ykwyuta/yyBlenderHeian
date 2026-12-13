"""複廊の中央壁の連子窓スクリプト（部品v50、モデルv64）

使い方：
    blender --background heian_daidairi_detail_v63.blend \
        --python build_refine_v64.py

モデルv63を開き、複廊の中央壁に連子窓を付け
heian_daidairi_detail_v64.blend として保存する。

内容（2026-12-02）：
- 複廊（朝堂院5区間・豊楽院4区間）の中央壁（_MidWall、計9面）は
  高さ1.9m・厚さ0.28mの平らな壁のままだった。柱間ごとに
  連子窓（縦格子＋横桟3段）を壁の両面に付けた。
  殿舎の窓の格子（部品v17、v31）・門の上層の格子窓（v10）と
  同じ木の格子の表現で、回廊だけ格子がなかった。
- 窓の位置と幅は各壁の柱（_Col）の実測位置から求めた。
  柱間4.55mの区間に幅 約3.75m・高さ1.0mの窓を入れ、
  両端の短い区間（約2.2m）も幅を詰めて入れた。
- 窓は壁ごとに両面それぞれ1つのメッシュにまとめた
- 新規分は専用コレクション COL_44_ExteriorRefine40、
  evidence=schematic_prop

利用者の提案 docs/proposal/01_non-building-enrichment.md の
E1〜E10 には手をつけていない。
"""
import bpy
from mathutils import Vector

def base_name(o):
    n = o.name
    return n.rsplit(".", 1)[0] if "." in n and n.rsplit(".", 1)[1].isdigit() else n

def wbbox(o):
    pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
    xs = [p.x for p in pts]; ys = [p.y for p in pts]; zs = [p.z for p in pts]
    return (min(xs), max(xs), min(ys), max(ys), min(zs), max(zs))

WOOD = bpy.data.materials["MAT_WoodDark"]

col = bpy.data.collections.new("COL_44_ExteriorRefine40")
bpy.context.scene.collection.children.link(col)

def add_box(verts, faces, cx, cy, cz, sx, sy, sz):
    x0, x1 = cx - sx / 2, cx + sx / 2
    y0, y1 = cy - sy / 2, cy + sy / 2
    z0, z1 = cz - sz / 2, cz + sz / 2
    base = len(verts)
    verts.extend([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
                  (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)])
    faces.extend([(base + 0, base + 1, base + 2, base + 3),
                  (base + 4, base + 7, base + 6, base + 5),
                  (base + 0, base + 4, base + 5, base + 1),
                  (base + 1, base + 5, base + 6, base + 2),
                  (base + 2, base + 6, base + 7, base + 3),
                  (base + 3, base + 7, base + 4, base + 0)])

# 回廊の柱（_Col）の位置を集める
cols = []
for o in bpy.data.objects:
    b = base_name(o)
    if b.endswith("_Col") and "KAIRO" in b:
        bb = wbbox(o)
        cols.append(((bb[0] + bb[1]) / 2, (bb[2] + bb[3]) / 2))

n_wall = 0
n_win = 0
n_parts = 0
total_v = 0
for w in list(bpy.data.objects):
    b = base_name(w)
    if not b.endswith("_MidWall"):
        continue
    x0, x1, y0, y1, z0, z1 = wbbox(w)
    cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
    axis = "x" if (x1 - x0) >= (y1 - y0) else "y"
    fid = w.get("facility_id", "")
    # この壁の柱の沿い位置（重複を除く）
    pos = []
    for (px, py) in cols:
        if axis == "x":
            if abs(py - cy) < 3.0 and x0 - 1.0 < px < x1 + 1.0:
                pos.append(px)
        else:
            if abs(px - cx) < 3.0 and y0 - 1.0 < py < y1 + 1.0:
                pos.append(py)
    pos.sort()
    uniq = []
    for p in pos:
        if not uniq or p - uniq[-1] > 0.15:
            uniq.append(p)
    # 窓の上下（壁の下端から0.45m上げ、上端から0.45m下げる）
    zlo, zhi = z0 + 0.45, z1 - 0.45
    zc, zh = (zlo + zhi) / 2.0, zhi - zlo
    thick = ((y1 - y0) if axis == "x" else (x1 - x0)) / 2.0
    for sgn, tag in ((1, "P"), (-1, "M")):
        off = sgn * (thick + 0.025)
        verts = []
        faces = []
        for i in range(len(uniq) - 1):
            gap = uniq[i + 1] - uniq[i]
            if gap < 1.5:
                continue
            ww = gap - 0.8
            ac = (uniq[i] + uniq[i + 1]) / 2.0
            # 縦格子（約0.75m間隔、最低3本）
            nb = max(3, round(ww / 0.75) + 1)
            for k in range(nb):
                a = ac - ww / 2.0 + 0.1 + (ww - 0.2) * k / (nb - 1) if nb > 1 else ac
                if axis == "x":
                    add_box(verts, faces, a, cy + off, zc, 0.08, 0.05, zh)
                else:
                    add_box(verts, faces, cx + off, a, zc, 0.05, 0.08, zh)
                n_parts += 1
            # 横桟3段（下・中・上）
            for zr in (zlo + 0.06, zc, zhi - 0.06):
                if axis == "x":
                    add_box(verts, faces, ac, cy + off, zr, ww, 0.05, 0.12)
                else:
                    add_box(verts, faces, cx + off, ac, zr, 0.05, ww, 0.12)
                n_parts += 1
            n_win += 1
        if not verts:
            continue
        mesh = bpy.data.meshes.new(b + "_Lattice" + tag + "_mesh")
        mesh.from_pydata(verts, [], faces)
        mesh.update()
        mesh.materials.append(WOOD)
        obj = bpy.data.objects.new(b + "_Lattice" + tag, mesh)
        obj["facility_id"] = fid
        obj["evidence"] = "schematic_prop"
        col.objects.link(obj)
        total_v += len(verts)
    n_wall += 1
print("WALLS %d WINDOWS %d PARTS %d VERTS %d" % (n_wall, n_win, n_parts, total_v), flush=True)

bpy.ops.wm.save_as_mainfile(
    filepath="/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v64.blend")
print("SAVED_V64", flush=True)
