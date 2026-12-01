# -*- coding: utf-8 -*-
"""白緋 v3 の正面・背面（設定資料用）。比率は rig.py の横向きと同じ。"""
import math
import heads
from flat import Flat
from rig import PAL, W, H, OX, OY


def _leg(c, x, front=True, back_view=False):
    knee = (x, -13.5)
    ankle = (x + (0.3 if x > 0 else -0.3), -2.2)
    calf = (x + (0.5 if x > 0 else -0.5), -9.5)
    m = c.limb(knee, calf, 1.5, 1.9) | c.limb(calf, ankle, 1.9, 1.1)
    c.add(m, "L", "l", shade=(1, 0))
    c.add(c.ellipse(knee[0], knee[1], 1.5, 1.4), "S", "s", shade=None)
    foot = c.poly([(ankle[0] - 1.6, ankle[1] - 0.5), (ankle[0] + 1.6, ankle[1] - 0.5),
                   (ankle[0] + 1.8, ankle[1] + 1.2), (ankle[0] - 1.8, ankle[1] + 1.2)])
    c.add(foot, "L", "l", shade=(0, 1))
    c.add(c.line([(ankle[0] - 2, ankle[1] + 2), (ankle[0] + 2, ankle[1] + 2)], 1), "D", "D", shade=None)
    if not back_view:
        c.dot(ankle[0], ankle[1] - 0.2, "R")


def _sleeve(c, side):
    """side=-1 左, +1 右。肩から垂れる巫女の袖。"""
    sx = side * 4.6
    sl = c.poly([(sx - side * 0.5, -37.5), (sx + side * 2.2, -36), (sx + side * 3.6, -27.5),
                 (sx + side * 3.4, -23.5), (sx + side * 0.2, -23.5), (sx - side * 0.8, -30)])
    sid = c.add(sl, "W", "w", shade=(1 if side > 0 else 0, 1))
    c.paint(c.line([(sx + side * 0.4, -23.6), (sx + side * 3.3, -23.6)], 1), "R", on=sid)
    return sid


def _body(c, back=False):
    for x in (-2.4, 2.4):
        _leg(c, x, back_view=back)
    # 袴
    hk = c.poly([(-4.6, -26.5), (4.6, -26.5), (7.4, -14.5), (-7.4, -14.5)])
    hid = c.add(hk, "R", "r", shade=(2, 1))
    for k in (-3.2, 0, 3.2):
        c.paint(c.line([(k * 0.55, -25), (k * 1.05, -15)], 1), "r", on=hid)
    # 胴
    tor = c.poly([(-4.4, -37.5), (4.4, -37.5), (4.0, -31), (3.6, -27.5), (-3.6, -27.5), (-4.0, -31)])
    tid = c.add(tor, "W", "w", shade=(1, 0))
    if not back:
        # 襟：右前（見る側から見て左の襟が上）
        c.paint(c.line([(-1.8, -38), (1.4, -30.5)], 1), "T", on=tid)
        c.paint(c.line([(1.8, -38), (0.2, -33.5)], 1), "t", on=tid)
        c.paint(c.poly([(-0.9, -38), (0.9, -38), (0.1, -35.8)]), "S", on=tid)
    # 帯
    ob = c.add(c.poly([(-3.9, -30), (3.9, -30), (3.9, -27.0), (-3.9, -27.0)]), "T", "t", shade=(0, 1))
    if back:
        c.add(c.poly([(-2.6, -30.5), (2.6, -30.5), (3.2, -27.8), (1, -28.6), (0.6, -25.2), (-0.6, -25.2), (-1, -28.6), (-3.2, -27.8)]), "R", "r", shade=(1, 1))
    else:
        c.dot(0, -26.2, "G")
    # 袖と手
    for side in (-1, 1):
        _sleeve(c, side)
        c.add(c.ellipse(side * 6.3, -22.8, 1.2, 1.2), "S", "s", shade=None)


def _stamp(c, grid, anchor, at):
    g = grid.strip("\n").split("\n")
    gx, gy = int(round(at[0])) - anchor[0], int(round(at[1])) - anchor[1]
    for j, row in enumerate(g):
        for i, ch in enumerate(row):
            if ch != ".":
                c.dot(gx + i, gy + j, ch)


def front():
    c = Flat(W, H, OX, OY, PAL)
    # 尻尾（右後ろから覗く）
    tp = [(3, -24), (8, -22), (11.5, -26), (12, -32), (10.5, -36)]
    tail = c.limb(tp[0], tp[1], 1.2, 2.4) | c.limb(tp[1], tp[2], 2.4, 3.2) | c.limb(tp[2], tp[3], 3.2, 2.8) | c.limb(tp[3], tp[4], 2.8, 1.6)
    tid = c.add(tail, "H", "h", shade=(1, 1))
    c.paint(c.ellipse(10.6, -36.5, 2.6, 2.8) & tail, "R", on=tid)
    c.add(c.poly([(9.2, -38), (10.2, -41.5), (11.8, -38)]), "R", "r", shade=None, sep=False)
    c.paint(c.ellipse(10.4, -36.5, 0.6, 1.2) & tail, "O", on=tid)
    # 後ろ髪（両肩の後ろ）
    for side in (-1, 1):
        c.add(c.poly([(side * 3, -45), (side * 5.6, -41), (side * 6.2, -30), (side * 5.2, -28.5), (side * 3.5, -33), (side * 3, -38)]), "H", "h", shade=(1 if side > 0 else 0, 0))
    _body(c)
    c.add(c.limb((0, -37.5), (0, -38.5), 1.1, 1.1), "S", "s", shade=None)
    _stamp(c, heads.FRONT, heads.FRONT_ANCHOR, (0, -39.4))
    return c.image()


def back():
    c = Flat(W, H, OX, OY, PAL)
    _body(c, back=True)
    # 長い後ろ髪（腰まで）
    c.add(c.poly([(-5.2, -44), (5.2, -44), (5.8, -34), (5.2, -27.5), (2.8, -26.5), (0, -27.6), (-2.8, -26.5), (-5.2, -27.5), (-5.8, -34)]), "H", "h", shade=(1, 0))
    _stamp(c, heads.BACK, heads.BACK_ANCHOR, (0, -39.4))
    hm = c.poly([(-5.5, -40), (5.5, -40), (6, -30), (-6, -30)])
    for x in (-2.5, 0.5, 3):
        c.paint(c.line([(x, -38), (x - 0.3, -28.5)], 1) & hm, "h")
    # 尻尾（腰の中央から上へ、右へ流れる）
    tp = [(0, -25.5), (3, -22), (8, -23), (11, -28.5), (10.5, -35)]
    tail = c.limb(tp[0], tp[1], 1.2, 2.4) | c.limb(tp[1], tp[2], 2.4, 3.2) | c.limb(tp[2], tp[3], 3.2, 2.8) | c.limb(tp[3], tp[4], 2.8, 1.6)
    tid = c.add(tail, "H", "h", shade=(1, 1))
    c.paint(c.ellipse(10.5, -35.5, 2.6, 2.8) & tail, "R", on=tid)
    c.add(c.poly([(9.1, -37), (10.1, -40.5), (11.8, -37)]), "R", "r", shade=None, sep=False)
    c.paint(c.ellipse(10.3, -35.5, 0.6, 1.2) & tail, "O", on=tid)
    return c.image()
