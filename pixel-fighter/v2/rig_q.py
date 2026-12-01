# -*- coding: utf-8 -*-
"""白緋 v3 の斜め前（3/4・左向き）。開幕の立ち姿＝バトルの基本姿勢。
体は相手（左）に向けつつ胸と両肩を見せ、足は肩幅に開いて膝を軽く曲げる。
"""
import math
import heads
from flat import Flat
from rig import PAL, W, H, OX, OY


def _leg(c, hip, knee, ankle, toe_dir, near):
    calf = (knee[0] + (ankle[0] - knee[0]) * 0.35 + 0.4, knee[1] + (ankle[1] - knee[1]) * 0.35)
    m = c.limb(knee, calf, 1.5, 1.9) | c.limb(calf, ankle, 1.9, 1.1)
    c.add(m, "L" if near else "l", "l", shade=(1, 0))
    c.add(c.ellipse(knee[0], knee[1], 1.5, 1.4), "S" if near else "s", "s", shade=None)
    ax, ay = ankle
    t = toe_dir
    foot = c.poly([(ax + 1.3, ay - 0.8), (ax + 1.5, ay + 1.2), (ax + t * 3.2, ay + 1.2), (ax + t * 2.6, ay + 0.1), (ax - 0.8, ay - 0.9)])
    c.add(foot, "L" if near else "l", "l", shade=(0, 1))
    c.add(c.line([(ax + 1.6, ay + 2), (ax + t * 3.4, ay + 2)], 1), "D", "D", shade=None)
    c.dot(ax + t * 1.5, ay + 0.2, "R")


def _stamp(c, grid, anchor, at):
    g = grid.strip("\n").split("\n")
    gx, gy = int(round(at[0])) - anchor[0], int(round(at[1])) - anchor[1]
    for j, row in enumerate(g):
        for i, ch in enumerate(row):
            if ch != ".":
                c.dot(gx + i, gy + j, ch)


def draw(pose=None):
    p = {"face": "normal", "tail": 0.0, "hair": 0.0, "bob": 0}
    if pose:
        p.update(pose)
    c = Flat(W, H, OX, OY, PAL)
    b = p["bob"]           # 呼吸：上半身を下げる
    ts, hs = p["tail"], p["hair"]

    # 尻尾（右後ろ）
    tp = [(3, -24 + b), (8, -22 + b), (12, -27 + b), (12.5 + ts * 0.5, -34 + b), (10.5 + ts, -39 + b)]
    tail = c.limb(tp[0], tp[1], 1.2, 2.6) | c.limb(tp[1], tp[2], 2.6, 3.4) | c.limb(tp[2], tp[3], 3.4, 3.0) | c.limb(tp[3], tp[4], 3.0, 1.6)
    tid = c.add(tail, "H", "h", shade=(1, 1))
    tx, ty = tp[4]
    c.paint(c.ellipse(tx, ty - 0.5, 2.8, 3.0) & tail, "R", on=tid)
    c.add(c.poly([(tx - 1.6, ty - 2), (tx - 0.4, ty - 5.6), (tx + 1.4, ty - 2)]), "R", "r", shade=None, sep=False)
    c.paint(c.ellipse(tx - 0.2, ty - 0.6, 0.6, 1.3) & tail, "O", on=tid)

    # 後ろ髪（右＝後ろ側に多く流れる）
    c.add(c.poly([(-3, -46 + b), (5.5, -45 + b), (7.2 + hs * 0.3, -36 + b), (7.6 + hs, -28.5 + b), (5.6 + hs, -27 + b),
                  (3.2, -30 + b), (2.5, -38 + b), (-4.5, -40 + b)]), "H", "h", shade=(2, 0))

    # 奥の腕（右腕：画面左寄り・前に少し出して軽く曲げる）
    sh = (-3.3, -36.6 + b)
    hand = (-6.6, -27.8 + b)
    arm = c.limb(sh, (-5.2, -31.5 + b), 1.4, 1.3) | c.limb((-5.2, -31.5 + b), hand, 1.3, 1.1)
    c.add(arm, "W", "w", shade=(1, 1))
    sl = c.poly([(-2.6, -37 + b), (-5.6, -34 + b), (-7.4, -27.5 + b), (-7.2, -24.5 + b), (-3.8, -24.8 + b), (-3.2, -31 + b)])
    sid = c.add(sl, "W", "w", shade=(1, 1))
    c.paint(c.line([(-7.1, -24.6 + b), (-4, -24.8 + b)], 1), "R", on=sid)

    # 脚（膝を軽く曲げ、肩幅に開く）
    _leg(c, (2, -24), (3.8, -13.6), (4.6, -2.2), -1, False)       # 後ろ脚（画面右）
    # 袴
    hk = c.poly([(-4.2, -26.8 + b), (4.4, -26.8 + b), (7.6, -14.6), (-8.4, -14.6)])
    hid = c.add(hk, "R", "r", shade=(2, 1))
    for k, kk in ((-2.6, -5.2), (0.2, -1.2), (2.6, 3.4)):
        c.paint(c.line([(k, -25 + b), (kk, -15)], 1), "r", on=hid)
    _leg(c, (-2.4, -24), (-4.2, -13.6), (-5.6, -2.2), -1, True)   # 前脚（画面左）

    # 胴（斜め前：襟の合わせ目が中心より左）
    tor = c.poly([(-4.0, -37.6 + b), (4.0, -37.6 + b), (3.8, -31 + b), (3.4, -27.4 + b), (-3.6, -27.4 + b), (-4.2, -31 + b)])
    t2 = c.add(tor, "W", "w", shade=(2, 0))
    c.paint(c.line([(-2.4, -38 + b), (0.2, -30.6 + b)], 1), "T", on=t2)
    c.paint(c.line([(1.0, -38 + b), (-0.6, -33.8 + b)], 1), "t", on=t2)
    c.paint(c.poly([(-1.6, -38 + b), (0.4, -38 + b), (-0.6, -36 + b)]), "S", on=t2)
    # 帯と背中側に見える結び目
    c.add(c.poly([(-3.8, -30 + b), (3.6, -30 + b), (3.6, -27 + b), (-3.8, -27 + b)]), "T", "t", shade=(0, 1))
    c.add(c.poly([(3.2, -30.4 + b), (5.4, -31 + b), (5.6, -27.6 + b), (4.2, -25.6 + b), (3.2, -27 + b)]), "R", "r", shade=(1, 1))
    c.dot(-1.2, -26.2 + b, "G")

    # 手前の腕（左腕：画面右・体の横に垂らす）と袖
    sl2 = c.poly([(3.0, -37.6 + b), (5.4, -36 + b), (7.6, -28 + b), (7.6, -23.6 + b), (4.4, -23.6 + b), (3.4, -30 + b)])
    sid2 = c.add(sl2, "W", "w", shade=(1, 1))
    c.paint(c.line([(4.5, -23.7 + b), (7.5, -23.7 + b)], 1), "R", on=sid2)
    c.add(c.ellipse(4.2, -23.0 + b, 1.2, 1.2), "S", "s", shade=None)
    if p.get("fan", "closed"):
        from fan import draw_fan
        draw_fan(c, (4.2, -23.0 + b), p.get("fan_ang", 100), p.get("fan", "closed"), p.get("fan_spread", 130))
    c.add(c.ellipse(-6.9, -27.0 + b, 1.2, 1.2), "S", "s", shade=None)

    # 首・頭
    c.add(c.limb((-0.4, -37.5 + b), (-0.6, -38.6 + b), 1.1, 1.1), "S", "s", shade=None)
    face = p["face"] if p["face"] in heads.QUARTER else "normal"
    _stamp(c, heads.QUARTER[face], heads.QUARTER_ANCHOR, (-0.8, -39.4 + b))
    return c.image()
