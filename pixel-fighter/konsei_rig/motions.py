# -*- coding: utf-8 -*-
"""最初の 3 モーション（仕様書 9：待機・前進・通常斬り）。

角度の決め方（向き face に関係なく同じ数字で書ける）：
  腕・脚：+ で前へ振る（下に垂れた状態が 0）　胴・頭：+ で前へ傾く
戻り値：(姿勢 {骨: 画面の角度}, 腰の移動 (x, y), 表情 {"eyes": .., "mouth": ..}, 演出 {名前: 値})
"""
import math

LIMBS = ("upper_arm_L", "forearm_L", "hand_L", "upper_arm_R", "forearm_R", "hand_R",
         "thigh_L", "lower_leg_L", "foot_L", "thigh_R", "lower_leg_R", "foot_R")


def to_screen(face, ang, lean):
    """前へ＝+ の角度 → 画面の時計回りの角度。face=-1（左向き）では、垂れた腕を時計回りに回すと前（-x）へ出る"""
    F = -face
    out = {b: F * v for b, v in ang.items()}
    for b, v in lean.items():
        out[b] = out.get(b, 0.0) - F * v
    return out


def ease(kind, u):
    u = max(0.0, min(1.0, u))
    if kind == "in":
        return u * u
    if kind == "out":
        return 1 - (1 - u) ** 2
    if kind == "lin":
        return u
    return u * u * (3 - 2 * u)


def keys(times, table, eases, t):
    """table：名前 → times と同じ数の値。eases：区間ごとのゆるめ方"""
    if t <= times[0]:
        i, u = 0, 0.0
    elif t >= times[-1]:
        i, u = len(times) - 2, 1.0
    else:
        i = max(j for j in range(len(times) - 1) if times[j] <= t)
        u = ease(eases[i], (t - times[i]) / (times[i + 1] - times[i]))
    return {k: v[i] + (v[i + 1] - v[i]) * u for k, v in table.items()}


# ------------------------------------------------------------------ 待機（2 秒でひと回り）
def idle(t, face):
    w = 2 * math.pi * t / 2.0
    ang = {"upper_arm_L": 5 + 2 * math.sin(w), "forearm_L": 8, "upper_arm_R": 9 + 2 * math.sin(w + 0.5), "forearm_R": 10,
           "hand_R": 4}
    lean = {"torso": 1.5 * math.sin(w), "head": -1.0 * math.sin(w)}
    root = (0.0, 6 * math.sin(w))
    blink = 1.40 <= (t % 2.0) < 1.48
    return to_screen(face, ang, lean), root, {"eyes": "blink" if blink else "open"}, {}


# ------------------------------------------------------------------ 前進（0.6 秒で 2 歩）
def advance(t, face):
    ph = 2 * math.pi * t / 0.6
    s, c = math.sin(ph), math.cos(ph)
    ang = {"thigh_L": 24 * s, "thigh_R": -24 * s,
           "lower_leg_L": -(18 + 18 * math.cos(ph - 0.9)), "lower_leg_R": -(18 + 18 * math.cos(ph + math.pi - 0.9)),
           "foot_L": 8 * s, "foot_R": -8 * s,
           "upper_arm_L": -16 * s, "forearm_L": 14, "upper_arm_R": 10 + 8 * s, "forearm_R": 12, "hand_R": 6}
    lean = {"torso": 7 + 1.5 * math.cos(2 * ph), "head": -3}
    root = (face * 430 * t, -9 * abs(math.cos(ph)) + 4)
    return to_screen(face, ang, lean), root, {"eyes": "open"}, {}


# ------------------------------------------------------------------ 通常斬り（1 秒）：溜め → 振り下ろし → 振り抜き → 戻り
SLASH_T = [0.00, 0.22, 0.30, 0.36, 0.42, 0.60, 1.00]
SLASH_E = ["io", "io", "in", "lin", "out", "io"]
SLASH = {
    "upper_arm_R": [9, 168, 174, 118, 32, 20, 9],      # 頭上へ振りかぶって、前下へ振り抜く
    "forearm_R":   [10, 28, 30, 4, -12, -4, 10],
    "hand_R":      [4, 22, 24, 0, -24, -12, 4],        # 手首の返し
    "upper_arm_L": [5, 38, 40, -18, -30, -10, 5],      # 反対の腕で釣り合いを取る
    "forearm_L":   [8, 30, 30, 10, 6, 8, 8],
    "thigh_L":     [0, -8, -10, 26, 40, 34, 0],        # 前の脚で大きく踏み込む
    "lower_leg_L": [0, -18, -20, -30, -38, -30, 0],
    "thigh_R":     [0, 10, 12, -18, -30, -24, 0],
    "lower_leg_R": [0, -10, -12, -26, -36, -30, 0],
    "torso":       [0, -10, -12, 6, 18, 12, 0],        # 重心：後ろへ溜めて、前へ大きく
    "head":        [0, 5, 5, -4, -7, -3, 0],
    "x":           [0, -40, -46, 90, 180, 200, 200],   # 前へ（+＝前）
    "y":           [0, 20, 24, 10, 22, 10, 0],
}


def slash(t, face):
    k = keys(SLASH_T, SLASH, SLASH_E, t)
    lean = {"torso": k.pop("torso"), "head": k.pop("head")}
    root = (face * k.pop("x"), k.pop("y"))
    mouth = "attack" if 0.26 <= t < 0.62 else "neutral"
    fx = {}
    if 0.30 <= t < 0.46:                               # 振り下ろし：残像を出してよい区間（溜め・戻りでは出さない）
        fx["fast"] = True
    if 0.33 <= t < 0.62:                               # 青い斬撃の弧：振りの最中に出て、振り抜いたあと薄れる
        fx["slash"] = 1.0 if t < 0.45 else 1.0 - (t - 0.45) / 0.17
    return to_screen(face, k, lean), root, {"eyes": "open", "mouth": mouth}, fx


MOTIONS = {"idle": (idle, 2.0), "advance": (advance, 1.2), "slash": (slash, 1.0)}
