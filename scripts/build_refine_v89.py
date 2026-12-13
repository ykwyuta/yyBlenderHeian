"""遠景の地形：三方の山並みと船岡山（部品v75、モデルv89）

使い方：
    blender --background heian_daidairi_detail_v88.blend \\
        --python build_refine_v89.py

モデルv88を開き、京の外側に盆地の縁の山並みを足して
heian_daidairi_detail_v89.blend として保存する。

内容（2026-12-06）：
- 利用者の提案 `docs/proposal/01_non-building-enrichment.md`
  の E1「遠景の地形」。E3（河川と水路）・E5（植生）・
  E6（生活の気配）はこの系譜でも項目がほぼ実施済みに
  なり、E8・E10 は未着手、E9 は利用者の判断待ちのため
  対象外。残る大きな欠けは、京が三方を山に囲まれた
  盆地であることが画に出ないことだった。この系譜には
  山並みがまだ無く、京の地面（CITY_Ground、x=±2350、
  y=-4100〜1900）の外は空だけだった
- 利用者自身の v21 環境レイヤーは国土地理院の標高タイル
  から山並みを取っているが、この大内裏モデルの系譜には
  入っていない。ここでは標高データを使わず、稜線の形は
  模式で作る（確度C。提案の確度Bは標高データ前提のため
  名乗らない）。evidence は procedural_env
- 作るもの：
  - 東山・西山・北山の稜線帯。各方向に前山（低く濃い色）
    と主稜線（高く淡い青緑、空気遠近を色に焼き込む）の
    2帯。断面は内側の裾→斜面→稜線→外側の斜面→裾で、
    稜線の高さと位置は乱数（乱数種818）と正弦波でうねらせる
  - 船岡山：大内裏の北約1km、朱雀大路の延長上（x=0、
    y=2450）に高さ約65mの小丘。提案どおりの位置
  - 盆地の床：京の地面の外側に広がる大きな円盤（半径
    7500m、z=-0.6）。山の裾と京の地面の間の空白を埋める。
    南は盆地が開くため山を置かない
- 寸法の目安：東山の主稜線は x≈3400〜3900、高さ220〜380m。
  西山は x≈-3900〜-3400、高さ200〜340m。北山は
  y≈3700〜4300、高さ300〜500m。前山はその内側で
  高さ60〜130m。いずれも模式値
- 新規分は新規コレクション COL_66_ExteriorRefine62、
  evidence=procedural_env。計8オブジェクト（盆地の床1・
  稜線帯6・船岡山1）。建物ではないため、朝庭・内裏南庭・
  宴の松原には触れない。常設の景観のため日常の画にも出る
"""

import bpy
import math
import random

DST = "/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v89.blend"

rng = random.Random(818)


def make_material(name, color, roughness=1.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = color + (1.0,)
    bsdf.inputs["Roughness"].default_value = roughness
    return mat


# 空気遠近を色に焼き込む：主稜線は淡い青緑、前山は濃い緑、
# 船岡山は近いので最も濃く、盆地の床は灰緑
mat_ridge = make_material("MAT_MountainRidge", (0.10, 0.16, 0.17))
mat_foothill = make_material("MAT_MountainFoothill", (0.05, 0.10, 0.06))
mat_funaoka = make_material("MAT_Funaokayama", (0.04, 0.09, 0.045))
mat_floor = make_material("MAT_BasinFloor", (0.16, 0.18, 0.12))

col = bpy.data.collections.new("COL_66_ExteriorRefine62")
bpy.context.scene.collection.children.link(col)


def new_obj(name, mesh):
    ob = bpy.data.objects.new(name, mesh)
    ob["evidence"] = "procedural_env"
    col.objects.link(ob)
    return ob


def ridge_mesh(name, material, axis, fixed_inner, width, start, end,
               h_min, h_max, phase):
    """稜線帯のメッシュ。

    axis='y' なら帯は y 方向に伸び、x が内側→外側。
    axis='x' なら帯は x 方向に伸び、y が内側→外側。
    fixed_inner は内側の裾の座標（符号つき）、width は
    外側へ向かう幅（符号つき）。
    """
    step = 200.0
    n = int((end - start) / step) + 1
    # 断面：(幅の割合, 高さの割合)
    profile = [(0.0, -0.01), (0.18, 0.22), (0.35, 0.55), (0.52, 1.0),
               (0.68, 0.68), (0.85, 0.32), (1.0, -0.01)]
    heights = []
    for i in range(n):
        t = i / (n - 1)
        wave = (0.5 + 0.26 * math.sin(2 * math.pi * (1.7 * t) + phase)
                + 0.18 * math.sin(2 * math.pi * (4.3 * t) + phase * 2.1)
                + 0.10 * math.sin(2 * math.pi * (11.0 * t) + phase * 3.7))
        heights.append(h_min + (h_max - h_min) * max(0.05, min(1.0, wave)))
    # 端は低く落として帯の切れ目を見せない
    for i in range(n):
        edge = min(i, n - 1 - i)
        if edge < 3:
            heights[i] *= 0.35 + 0.22 * edge
    verts = []
    for i in range(n):
        along = start + i * step
        crest_jitter = rng.uniform(-0.06, 0.06)
        for j, (frac, hfrac) in enumerate(profile):
            f = frac + (crest_jitter if j == 3 else 0.0)
            across = fixed_inner + width * f
            z = heights[i] * hfrac if hfrac > 0 else -2.0
            if j not in (0, 3, 6):
                z *= rng.uniform(0.78, 1.18)
            if axis == 'y':
                verts.append((across, along, z))
            else:
                verts.append((along, across, z))
    faces = []
    cols = len(profile)
    for i in range(n - 1):
        for j in range(cols - 1):
            a = i * cols + j
            b = a + cols
            if (axis == 'y') == (width > 0):
                faces.append((a, b, b + 1, a + 1))
            else:
                faces.append((a, a + 1, b + 1, b))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    for poly in mesh.polygons:
        poly.use_smooth = True
    mesh.materials.append(material)
    return mesh


# 東山：前山と主稜線（y=-4500〜2600、南は開く）
new_obj("ENV2_Higashiyama_Foothill",
        ridge_mesh("HigashiyamaFoothill", mat_foothill, 'y',
                   2550.0, 900.0, -4500.0, 2600.0, 60.0, 130.0, 0.7))
new_obj("ENV2_Higashiyama_Ridge",
        ridge_mesh("HigashiyamaRidge", mat_ridge, 'y',
                   3200.0, 1400.0, -4500.0, 2600.0, 220.0, 380.0, 2.3))
# 西山
new_obj("ENV2_Nishiyama_Foothill",
        ridge_mesh("NishiyamaFoothill", mat_foothill, 'y',
                   -2550.0, -900.0, -4500.0, 2600.0, 55.0, 120.0, 4.1))
new_obj("ENV2_Nishiyama_Ridge",
        ridge_mesh("NishiyamaRidge", mat_ridge, 'y',
                   -3200.0, -1400.0, -4500.0, 2600.0, 200.0, 340.0, 5.6))
# 北山
new_obj("ENV2_Kitayama_Foothill",
        ridge_mesh("KitayamaFoothill", mat_foothill, 'x',
                   2900.0, 900.0, -4600.0, 4600.0, 70.0, 140.0, 1.9))
new_obj("ENV2_Kitayama_Ridge",
        ridge_mesh("KitayamaRidge", mat_ridge, 'x',
                   3600.0, 1500.0, -4600.0, 4600.0, 300.0, 500.0, 3.4))


def hill_mesh(name, material, cx, cy, rx, ry, height):
    """輪郭に乱れのある小丘（同心の輪を重ねる）。"""
    seg = 40
    rings = [(1.0, -2.0), (0.72, 0.38), (0.45, 0.72),
             (0.20, 0.93), (0.0, 1.0)]
    radii = [rng.uniform(0.85, 1.12) for _ in range(seg)]
    radii = [(radii[i - 1] + 2 * radii[i] + radii[(i + 1) % seg]) / 4
             for i in range(seg)]
    verts = []
    for rfrac, hfrac in rings[:-1]:
        for i in range(seg):
            a = 2 * math.pi * i / seg
            r = radii[i] * rfrac
            verts.append((cx + rx * r * math.cos(a),
                          cy + ry * r * math.sin(a),
                          height * hfrac if hfrac > 0 else -2.0))
    verts.append((cx, cy, height))
    faces = []
    for ring in range(len(rings) - 2):
        base = ring * seg
        for i in range(seg):
            j = (i + 1) % seg
            faces.append((base + i, base + seg + i,
                          base + seg + j, base + j))
    top = len(verts) - 1
    base = (len(rings) - 2) * seg
    for i in range(seg):
        j = (i + 1) % seg
        faces.append((base + i, top, base + j))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    for poly in mesh.polygons:
        poly.use_smooth = True
    mesh.materials.append(material)
    return mesh


# 船岡山：大内裏の北約1km、朱雀大路の延長上
new_obj("ENV2_Funaokayama",
        hill_mesh("Funaokayama", mat_funaoka,
                  0.0, 2450.0, 460.0, 360.0, 65.0))


def disc_mesh(name, material, cx, cy, radius, z):
    seg = 64
    verts = [(cx, cy, z)]
    for i in range(seg):
        a = 2 * math.pi * i / seg
        verts.append((cx + radius * math.cos(a),
                      cy + radius * math.sin(a), z))
    faces = [(0, 1 + i, 1 + (i + 1) % seg) for i in range(seg)]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    mesh.materials.append(material)
    return mesh


# 盆地の床：京の地面の外側の空白を埋める
new_obj("ENV2_BasinFloor",
        disc_mesh("BasinFloor", mat_floor, 0.0, -1100.0, 7500.0, -0.6))

print("OBJECTS=%d" % len(col.objects), flush=True)
assert len(col.objects) == 8, "terrain objects missing"

bpy.ops.wm.save_as_mainfile(filepath=DST)
print("SAVED_V89", flush=True)
