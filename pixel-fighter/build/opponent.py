# -*- coding: utf-8 -*-
"""第1戦の相手：灯籠鬼（とうろうき）。石灯籠の付喪神。左向き。原点 = 足元中央。"""
import math
import numpy as np
from engine import Canvas

W, H = 96, 96
OX, OY = 48, 90


def draw(pose):
    """pose: t / bob / tilt(笠の傾き) / mouth(火袋の開き 0-1) / crack(0-2) / ko(0-1 崩れ具合) / eye(normal|angry|hurt)"""
    t = pose.get("t", 0.0)
    bob = pose.get("bob", 0)
    tilt = pose.get("tilt", 0.0)
    mouth = pose.get("mouth", 0.0)
    crack = pose.get("crack", 0)
    ko = pose.get("ko", 0.0)
    eye = pose.get("eye", "normal")
    lean = pose.get("lean", 0)
    cv = Canvas(W, H, OX, OY)

    up = -bob
    # 崩れるときは上のパーツほど大きくずれる
    def K(x, y, lvl):
        dx = lean * lvl * 0.6
        dy = 0
        return (x + dx, y + dy + (up if lvl > 0 else 0))

    # ---- 基礎石と足
    for fx in (-11, 5):
        cv.add(cv.mask_poly([K(fx, -5, 0), K(fx + 6, -5, 0), K(fx + 7, 0, 0), K(fx - 1, 0, 0)]), "stone", shade=2)
    base = cv.mask_poly([K(-15, -12, 0), K(15, -12, 0), K(13, -5, 0), K(-13, -5, 0)])
    cv.add(base, "stone", shade=2)
    cv.paint(cv.mask_line([K(-12, -10, 0), K(-6, -10, 0)], 1) & base, "moss0")
    cv.paint(cv.mask_line([K(-13, -8, 0), K(-8, -8, 0)], 1) & base, "moss1")

    # ---- 竿（柱）
    pil = cv.mask_poly([K(-5, -28, 1), K(5, -28, 1), K(6, -12, 0), K(-6, -12, 0)])
    cv.add(pil, "stone", shade=2)
    for yy in (-24, -18):
        cv.paint(cv.mask_line([K(-5, yy, 1), K(5, yy, 1)], 1) & pil, "stone2")

    # ---- 中台
    mid = cv.mask_poly([K(-13, -33, 2), K(13, -33, 2), K(11, -28, 1), K(-11, -28, 1)])
    cv.add(mid, "stone", shade=2)

    # ---- 浮かぶ石の腕（付喪神の手）
    for side, ph in ((-1, 0.0), (1, 1.7)):
        ax = side * 19 + (-4 if (side < 0 and mouth > 0.3) else 0)
        ay = -36 + math.sin(t * 4 + ph) * 1.5 - (mouth * 4 if side < 0 else 0)
        arm = cv.mask_poly([K(ax - 4, ay - 3, 2), K(ax + 4, ay - 3, 2), K(ax + 3, ay + 4, 2), K(ax - 3, ay + 4, 2)])
        cv.add(arm, "stone", shade=2)
        for fi in (-2, 0, 2):
            cv.paint(cv.mask_line([K(ax + fi, ay + 2, 2), K(ax + fi, ay + 4, 2)], 1) & arm, "stone2")

    # ---- 火袋（顔）
    fb = cv.mask_poly([K(-11, -52, 3), K(11, -52, 3), K(11, -33, 2), K(-11, -33, 2)])
    cv.add(fb, "stone", shade=2)
    # 火窓（口）— 開くと大きくなる
    wy0 = -49 - mouth * 2
    wy1 = -36 + mouth * 1
    win = cv.mask_poly([K(-8, wy0, 3), K(6, wy0, 3), K(6, wy1, 2), K(-8, wy1, 2)])
    cv.paint(win & fb, "blue4")
    # 中の青い炎
    fl = 1 + math.sin(t * 11) * 0.6 + mouth * 2
    flame = cv.mask_ellipse(*K(-1, -41, 3), 4 + fl * 0.6, 5 + fl)
    cv.paint(flame & win, "blue3")
    flame2 = cv.mask_ellipse(*K(-1, -40, 3), 2.5 + fl * 0.4, 3.5 + fl * 0.6)
    cv.paint(flame2 & win, "blue2")
    flame3 = cv.mask_ellipse(*K(-1, -39, 3), 1.2 + fl * 0.3, 2 + fl * 0.4)
    cv.paint(flame3 & win, "blue1")
    # 目（炎の中で光る）
    ex, ey = K(-6, -45, 3)
    ex, ey = int(round(ex)), int(round(ey))
    E = {"w": "blue0", "o": "outline", "b": "blue1"}
    E["k"] = "blue4"
    if ko > 0.5:
        # 火が消える：窓の中を暗く
        cv.paint(win & fb, "blue4")
        cv.stamp(ex, ey + 1, ["kk..kk"], {"k": "stone3"})
    elif eye == "normal":
        cv.stamp(ex, ey, ["ww..ww", "wk..wk", "ww..ww"], E)
    elif eye == "angry":
        cv.stamp(ex, ey - 1, ["w....w", "ww..ww", "wk..kw", "ww..ww"], E)
    else:  # hurt
        cv.stamp(ex, ey, ["w.w..w.w", ".w....w.", "w.w..w.w"], E)
    # ひび
    if crack >= 1:
        cv.paint(cv.mask_line([K(8, -52, 3), K(5, -47, 3), K(9, -43, 3)], 1) & fb, "stone3")
        cv.paint(cv.mask_line([K(-2, -28, 1), K(1, -22, 1), K(-1, -17, 1)], 1) & pil, "stone3")
    if crack >= 2:
        cv.paint(cv.mask_line([K(-10, -50, 3), K(-7, -46, 3), K(-10, -40, 3)], 1) & fb, "stone3")
        cv.paint(cv.mask_line([K(-12, -32, 2), K(-6, -30, 2)], 1) & mid, "stone3")

    # ---- 笠（屋根）と宝珠
    cx, cy = K(0, -53, 4)
    # KO：笠がずり落ちて右の地面に転がる
    u = min(1.0, ko)
    cx += u * 24
    cy += (u * u) * 53 - 3
    ang = tilt + u * 0.9
    def R(x, y):
        c, s = math.cos(ang), math.sin(ang)
        return (cx + x * c - y * s, cy + x * s + y * c)
    roof = cv.mask_poly([R(-19, -1), R(-16, -4), R(-6, -10), R(0, -12), R(6, -10), R(16, -4), R(19, -1),
                         R(19, 1), R(14, 0), R(-14, 0), R(-19, 1)])
    cv.add(roof, "stone", shade=2)
    cv.paint(cv.mask_line([R(-14, -1), R(14, -1)], 1) & roof, "stone2")
    cv.paint(cv.mask_line([R(-4, -10), R(4, -10)], 1) & roof, "moss0")
    cv.paint(cv.mask_line([R(-10, -7), R(-5, -9)], 1) & roof, "moss1")
    hx, hy = R(0, -14)
    cv.add(cv.mask_ellipse(hx, hy, 2.6, 3), "stone", shade=1)
    cv.paint(cv.mask_ellipse(hx, hy - 3, 1, 1.5) & cv.mask_ellipse(hx, hy, 2.6, 3.5), "stone0")

    img = cv.finish()
    return img, {"mouth": (K(-9, -42, 3)[0] + OX, K(-9, -42, 3)[1] + OY)}
