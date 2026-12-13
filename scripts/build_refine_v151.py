"""E9 人と動物：神泉苑と鴨川・桂川の河原の遠景シルエット人物
（部品v137、モデルv151）

使い方：
    blender --background heian_daidairi_detail_v150.blend \\
        --python build_refine_v151.py

モデルv150を開き、神泉苑（禁苑）の苑内と鴨川・桂川の河原に
遠景専用の簡略な人物を置いて heian_daidairi_detail_v151.blend
として保存する。人物メッシュは部品v134の共有メッシュ（Figure_*）を
そのまま流用し、新規メッシュは作らない。

方針（2026-12-13、利用者がE9の遠景シルエットを選択）：
- 顔や装束の細部が見える近景人物は作らない。概ね50m以上離れて
  見ることを前提の低ポリゴン・シルエット（確度D、乱数種818）
- 神泉苑は禁苑のため官人・官吏・女性・従者を中心に、堂の南面、
  法成橋の上、中島、池の東西の岸辺、南岸の庭、堂と池の間に置く
- 鴨川・桂川は河原（鴨川x2210〜2350、桂川x-2350〜-2210）で
  水際（流れの中心から16〜24m）に立つ人と、河原を南北へ歩く
  荷運び・庶民などを置く。桂川側は右京のため疎にする
- 既存の人物（FIG*）とは2.5m以上離す。専用コレクション
  COL_130_Figures_E9_Waterside に分け、evidence=figures。
  朝庭・内裏南庭・宴の松原には置かない
"""

import math
import random

import bpy

DST = "/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v151.blend"
COLLECTION = "COL_130_Figures_E9_Waterside"

# 部品v134で作られた共有メッシュ（kind, pose）→ 利用可能な色違い数
MESH_VARIANTS = {
    ("courtier", "walk"): [2],
    ("official", "walk"): [0, 1, 2, 3],
    ("official", "stand"): [0, 1, 2, 3],
    ("commoner", "walk"): [0, 1, 2, 3],
    ("commoner", "stand"): [0, 1, 2, 3],
    ("woman", "walk"): [0, 1, 2, 3],
    ("woman", "stand"): [0, 1, 2, 3],
    ("monk", "staff"): [0, 1, 2],
    ("carrier", "carry"): [0, 1, 2],
    ("attendant", "staff"): [0, 1, 2],
}

COURT = ["courtier", "official", "woman", "attendant",
         "official", "woman", "courtier", "official"]
RIVER = ["commoner", "woman", "carrier", "commoner",
         "woman", "monk", "commoner", "carrier"]


def pose_for(kind, standing=False):
    if kind == "carrier":
        return "carry"
    if kind in ("monk", "attendant"):
        return "staff"
    if kind == "courtier":  # 官人は歩く姿勢のみ（部品v134）
        return "walk"
    return "stand" if standing else "walk"


def placement_records(rng):
    """(kind, pose, x, y, z, yaw, group) の配置表を作る。"""
    records = []

    def add(kind, x, y, z, yaw, group, standing=False):
        records.append((kind, pose_for(kind, standing), x, y, z, yaw, group))

    # ---- 神泉苑（中心800,-270、池x695〜905・y-415〜-205） ----
    # 堂（基壇x787〜813・y-102〜-88）の南面：池を眺めて立つ・歩く
    for i in range(8):
        add(COURT[i % len(COURT)],
            800.0 + rng.uniform(-30.0, 30.0),
            rng.uniform(-120.0, -109.0), 0.08,
            -math.pi / 2 + rng.uniform(-0.5, 0.5), "Shinsen",
            standing=(i % 2 == 0))
    # 法成橋（x798.7〜801.3・y-219.5〜-205）の上。甲板上面は
    # 実測から放物線 z=1.82-0.012*(y+212.25)^2 で近似する
    for i, by in enumerate((-208.0, -212.3, -216.5)):
        add(COURT[(i + 2) % len(COURT)],
            800.0 + rng.uniform(-0.4, 0.4), by,
            1.82 - 0.012 * (by + 212.25) ** 2 + 0.02,
            math.pi / 2 if i % 2 == 0 else -math.pi / 2, "Shinsen")
    # 中島（x786〜814・y-238〜-218、上面z0.42）：池を向いて立つ
    for i in range(5):
        x = 800.0 + rng.choice((-1, 1)) * rng.uniform(5.0, 11.0)
        y = rng.uniform(-235.0, -222.0)
        add(COURT[(i + 4) % len(COURT)], x, y, 0.44,
            math.atan2(-310.0 - y, 800.0 - x), "Shinsen",
            standing=(i % 2 == 1))
    # 池の東西の岸辺を南北へ歩く
    for side_x in (682.0, 918.0):
        for i in range(6):
            north = i % 2 == 0
            add(COURT[(i + (0 if side_x < 800 else 3)) % len(COURT)],
                side_x + rng.uniform(-4.0, 4.0),
                rng.uniform(-400.0, -225.0), 0.08,
                math.pi / 2 if north else -math.pi / 2, "Shinsen")
    # 池の南岸の庭（y-470〜-415）を散策する
    for i in range(10):
        add(COURT[(i + 1) % len(COURT)],
            rng.uniform(705.0, 895.0), rng.uniform(-462.0, -426.0), 0.08,
            rng.uniform(0, 2 * math.pi), "Shinsen",
            standing=(i % 3 == 2))
    # 堂と池の間（橋の取り付きx795〜805は空ける）
    placed_n = 0
    while placed_n < 6:
        x = rng.uniform(725.0, 875.0)
        y = rng.uniform(-195.0, -132.0)
        if abs(x - 800.0) < 9.0 and y < -175.0:
            continue
        add(COURT[(placed_n + 5) % len(COURT)], x, y, 0.08,
            rng.uniform(0, 2 * math.pi), "Shinsen",
            standing=(placed_n % 2 == 1))
        placed_n += 1

    # ---- 鴨川・桂川の河原 ----
    # 流れの中心線は部品v106（モデルv120）と同じ。半幅12m、
    # 河原の上面z=0.055（部品v72／モデルv86）
    def kamo_center(y):
        return 2290.0 + 20.0 * math.sin(
            2.0 * math.pi * (y + 4050.0) / 1600.0 + 0.3)

    def katsura_center(y):
        return -2290.0 + 20.0 * math.sin(
            2.0 * math.pi * (y + 4050.0) / 1600.0 + 1.9)

    def river(center, group, stations, x_lo, x_hi, seed_off):
        for si, y0 in enumerate(stations):
            # 水際（中心から16〜24m）に立って流れを向く2人
            for j in range(2):
                y = y0 + rng.uniform(-60.0, 60.0)
                side = rng.choice((-1, 1))
                x = center(y) + side * rng.uniform(16.0, 24.0)
                x = min(max(x, x_lo), x_hi)
                add(RIVER[(si + j + seed_off) % len(RIVER)], x, y, 0.08,
                    0.0 if side < 0 else math.pi, group,
                    standing=True)
            # 河原（中心から28〜50m）を南北へ歩く2人
            for j in range(2):
                y = y0 + rng.uniform(-90.0, 90.0)
                side = rng.choice((-1, 1))
                x = center(y) + side * rng.uniform(28.0, 50.0)
                x = min(max(x, x_lo), x_hi)
                north = (si + j) % 2 == 0
                add(RIVER[(si + j + 3 + seed_off) % len(RIVER)], x, y, 0.08,
                    math.pi / 2 if north else -math.pi / 2, group)

    river(kamo_center, "Kamo",
          (-3500.0, -2900.0, -2300.0, -1700.0,
           -1100.0, -500.0, 100.0, 700.0),
          2215.0, 2345.0, 0)
    river(katsura_center, "Katsura",
          (-3300.0, -2500.0, -1700.0, -900.0, -100.0, 700.0),
          -2345.0, -2215.0, 2)

    return records


def main():
    rng = random.Random(818)
    assert COLLECTION not in bpy.data.collections
    assert not any(o.name.startswith("FIG4_") for o in bpy.data.objects)

    meshes = {}
    for (kind, pose), variants in MESH_VARIANTS.items():
        for v in variants:
            name = "Figure_%s_%d_%s" % (kind, v, pose)
            mesh = bpy.data.meshes.get(name)
            assert mesh is not None, "missing shared mesh " + name
            meshes[(kind, pose, v)] = mesh

    # 既存人物と重ならないよう、近すぎる配置は少しずらす
    # （橋の上・中島は地面の高さが決まっているのでずらさない）
    existing = [(o.location.x, o.location.y) for o in bpy.data.objects
                if o.name.startswith("FIG")]

    collection = bpy.data.collections.new(COLLECTION)
    bpy.context.scene.collection.children.link(collection)

    records = placement_records(rng)
    placed = []
    by_group = {}
    for index, (kind, pose, x, y, z, yaw, group) in enumerate(records, 1):
        if z < 0.2:
            for _ in range(20):
                if all((x - ex) ** 2 + (y - ey) ** 2 > 2.5 ** 2
                       for ex, ey in existing + placed):
                    break
                x += rng.uniform(-2.0, 2.0)
                y += rng.uniform(-2.0, 2.0)
        placed.append((x, y))
        variant = rng.choice(MESH_VARIANTS[(kind, pose)])
        ob = bpy.data.objects.new(
            "FIG4_%s_%03d" % (group, index), meshes[(kind, pose, variant)])
        ob.location = (x, y, z)
        # 原型は局所+Xを正面とし、yawは世界座標での向き。
        ob.rotation_euler = (0.0, 0.0, yaw)
        scale = rng.uniform(0.94, 1.04)
        ob.scale = (scale, scale, scale)
        ob["evidence"] = "figures"
        ob["certainty"] = "D"
        ob["figure_kind"] = kind
        ob["figure_pose"] = pose
        ob["source_note"] = (
            "E9 distant silhouette only; no facial or costume detail")
        collection.objects.link(ob)
        by_group[group] = by_group.get(group, 0) + 1

    print("FIGURES=%d OBJECTS=%d" % (len(records), len(collection.objects)),
          flush=True)
    for group in sorted(by_group):
        print("GROUP %s %d" % (group, by_group[group]), flush=True)
    assert len(collection.objects) == len(records)
    bpy.ops.wm.save_as_mainfile(filepath=DST)
    print("SAVED_V151", flush=True)


if __name__ == "__main__":
    main()
