"""E9 人と動物：東寺・西寺の境内と羅城門前の遠景シルエット人物
（部品v136、モデルv150）

使い方：
    blender --background heian_daidairi_detail_v149.blend \\
        --python build_refine_v150.py

モデルv149を開き、東寺・西寺（官寺）の境内と羅城門の前後に
遠景専用の簡略な人物を置いて heian_daidairi_detail_v150.blend
として保存する。人物メッシュは部品v134の共有メッシュ（Figure_*）を
そのまま流用し、新規メッシュは作らない。

方針（2026-12-13、利用者がE9の遠景シルエットを選択）：
- 顔や装束の細部が見える近景人物は作らない。概ね50m以上離れて
  見ることを前提の低ポリゴン・シルエット（確度D、乱数種818）
- 東寺・西寺は南門（築地塀の開口 x=中心±4m）から本堂前、塔の
  周囲へ参拝者・僧を置く。西寺は右京側のため東寺より疎にする
- 羅城門は通り抜け（基壇上の舗装 z=1.08）と南北の取り付きに
  京へ出入りする荷運び・庶民などを置く
- 既存の人物（FIG*）とは2.5m以上離す。専用コレクション
  COL_129_Figures_E9_Temples に分け、evidence=figures。
  朝庭・内裏南庭・宴の松原には置かない
"""

import math
import random

import bpy

DST = "/home/hatch/workspace/heiankyo-blender/heian_daidairi_detail_v150.blend"
COLLECTION = "COL_129_Figures_E9_Temples"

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

WORSHIPPERS = ["woman", "commoner", "woman", "official",
               "commoner", "woman", "monk", "commoner"]
WALKERS = ["commoner", "woman", "monk", "commoner",
           "official", "woman", "carrier", "commoner"]


def pose_for(kind, standing=False):
    if kind == "carrier":
        return "carry"
    if kind in ("monk", "attendant"):
        return "staff"
    return "stand" if standing else "walk"


def placement_records(rng):
    """(kind, pose, x, y, z, yaw, group) の配置表を作る。"""
    records = []

    def add(kind, x, y, z, yaw, group, standing=False):
        records.append((kind, pose_for(kind, standing), x, y, z, yaw, group))

    def temple(cx, group, n_gate, n_front, n_path, n_pagoda, n_scatter):
        # 南門の取り付きと門の通り抜け（開口は cx±4、塀は y=-3834）
        for i in range(n_gate):
            north = i % 2 == 0
            add(WALKERS[i % len(WALKERS)],
                cx + rng.uniform(-2.4, 2.4),
                rng.uniform(-3858.0, -3838.0), 0.08,
                math.pi / 2 if north else -math.pi / 2, group)
        # 本堂前（南庭）：本堂（y=-3814〜-3796）の南に立ち、北を向く
        for i in range(n_front):
            row = i // 6
            add(WORSHIPPERS[i % len(WORSHIPPERS)],
                cx + rng.uniform(-21.0, 21.0),
                -3829.0 + row * 3.4 + rng.uniform(-1.1, 1.1), 0.08,
                math.pi / 2 + rng.uniform(-0.14, 0.14), group,
                standing=True)
        # 本堂と塔（y=-3739〜-3731）を結ぶ中軸の参道
        for i in range(n_path):
            north = i % 2 == 0
            add(WALKERS[(i + 3) % len(WALKERS)],
                cx + rng.uniform(-5.5, 5.5),
                rng.uniform(-3790.0, -3746.0), 0.08,
                math.pi / 2 if north else -math.pi / 2, group)
        # 塔の周囲を巡る・見上げる人々（塔心 (cx,-3735)、半径10〜15m）
        for i in range(n_pagoda):
            ang = rng.uniform(0, 2 * math.pi)
            rad = rng.uniform(10.0, 15.0)
            x, y = cx + rad * math.cos(ang), -3735.0 + rad * math.sin(ang)
            if i % 3 == 2:  # 塔を向いて立つ
                yaw = math.atan2(-3735.0 - y, cx - x)
                add(WORSHIPPERS[(i + 2) % len(WORSHIPPERS)], x, y, 0.08,
                    yaw, group, standing=True)
            else:  # 塔の周りを歩く
                yaw = ang + math.pi / 2 * rng.choice((-1, 1))
                add(WALKERS[(i + 1) % len(WALKERS)], x, y, 0.08, yaw, group)
        # 鐘楼（cx-40,-3745）・常夜灯まわりと境内の散らばり
        add("monk", cx - 40.0 + rng.uniform(-1.5, 1.5),
            -3740.5 + rng.uniform(-1.0, 1.0), 0.08,
            rng.uniform(0, 2 * math.pi), group, standing=True)
        for i in range(n_scatter):
            x = cx + rng.choice((-1, 1)) * rng.uniform(24.0, 58.0)
            y = rng.uniform(-3825.0, -3705.0)
            # 本堂・塔の footprint は避ける
            if abs(x - cx) < 17.0 and -3816.0 < y < -3794.0:
                continue
            add(WALKERS[(i + 5) % len(WALKERS)], x, y, 0.08,
                rng.uniform(0, 2 * math.pi), group)

    # 東寺（左京・官寺）：密に。西寺（右京）：疎に
    temple(480.0, "Toji", n_gate=8, n_front=18, n_path=10,
           n_pagoda=12, n_scatter=7)
    temple(-480.0, "Saiji", n_gate=6, n_front=12, n_path=7,
           n_pagoda=8, n_scatter=5)

    # 羅城門：通り抜け（x=±3、舗装上面 z=1.08）と南北の取り付き
    for i in range(8):
        north = i % 2 == 0
        add(WALKERS[(i + 2) % len(WALKERS)],
            rng.uniform(-1.6, 1.6), rng.uniform(-3861.0, -3839.0), 1.10,
            math.pi / 2 if north else -math.pi / 2, "Rajomon")
    for i in range(12):  # 南側：京へ入る・出る人々（荷運び多め）
        north = i % 3 != 2
        kind = ("carrier" if i % 3 == 0 else
                WALKERS[(i + 4) % len(WALKERS)])
        add(kind, rng.uniform(-15.0, 15.0),
            rng.uniform(-3900.0, -3868.0), 0.08,
            math.pi / 2 if north else -math.pi / 2, "Rajomon")
    for i in range(10):  # 北側：朱雀大路の南端
        north = i % 2 == 0
        add(WALKERS[(i + 6) % len(WALKERS)],
            rng.uniform(-16.0, 16.0), rng.uniform(-3830.0, -3798.0), 0.08,
            math.pi / 2 if north else -math.pi / 2, "Rajomon")

    return records


def main():
    rng = random.Random(818)
    assert COLLECTION not in bpy.data.collections
    assert not any(o.name.startswith("FIG3_") for o in bpy.data.objects)

    meshes = {}
    for (kind, pose), variants in MESH_VARIANTS.items():
        for v in variants:
            name = "Figure_%s_%d_%s" % (kind, v, pose)
            mesh = bpy.data.meshes.get(name)
            assert mesh is not None, "missing shared mesh " + name
            meshes[(kind, pose, v)] = mesh

    # 既存人物と重ならないよう、近すぎる配置は少しずらす
    existing = [(o.location.x, o.location.y) for o in bpy.data.objects
                if o.name.startswith("FIG")]

    collection = bpy.data.collections.new(COLLECTION)
    bpy.context.scene.collection.children.link(collection)

    records = placement_records(rng)
    placed = []
    by_group = {}
    for index, (kind, pose, x, y, z, yaw, group) in enumerate(records, 1):
        for _ in range(20):
            if all((x - ex) ** 2 + (y - ey) ** 2 > 2.5 ** 2
                   for ex, ey in existing + placed):
                break
            x += rng.uniform(-2.0, 2.0)
            y += rng.uniform(-2.0, 2.0)
        placed.append((x, y))
        variant = rng.choice(MESH_VARIANTS[(kind, pose)])
        ob = bpy.data.objects.new(
            "FIG3_%s_%03d" % (group, index), meshes[(kind, pose, variant)])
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
    print("SAVED_V150", flush=True)


if __name__ == "__main__":
    main()
