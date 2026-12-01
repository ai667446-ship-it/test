# -*- coding: utf-8 -*-
"""的：デッサン人形（柔らかめの質感）。白緋と同じ骨格・同じパラメータ・同じ可動域で動かす。

・描き方は rig.py と同じ（左向き・原点は足元・y は上がマイナス）。置くときに左右反転して右向きにする。
・顔は描かない。丸い関節球と、ふっくらした筒形の手足・卵形の頭。布張りのような柔らかい2トーン＋ハイライト。
・人形は腰を大きく折れるので、体の傾き（lean）は 85° まで許す（ほかの関節の範囲は白緋と同じ）。
"""
import math

from flat import Flat
from rig import P, D

PAL = {
    "M": (232, 214, 194), "m": (192, 168, 150),    # 手前の手足・胴（柔らかい生成り色）
    "B": (204, 184, 166), "b": (160, 140, 126),    # 奥の手足
    "J": (214, 194, 174), "j": (170, 148, 132),    # 関節の球
    "K": (248, 238, 226),                          # ハイライト
    "W": (255, 252, 244), "w": (255, 252, 244),
}

W, H, OX, OY = 110, 110, 55, 80      # 腰（y=-24.5）が画像の中央あたりに来る

STAND = dict(
    lean=0.0, hip=(0.0, -24.5),
    f_thigh=96, f_shin=92, b_thigh=84, b_shin=88,
    f_up=96, f_low=104, b_up=86, b_low=96,
    head_tilt=0.0,
)
LEAN_MAX = 85


def draw(pose=None):
    p = dict(STAND)
    if pose:
        p.update(pose)
    c = Flat(W, H, OX, OY, PAL)
    lean = p["lean"]
    hx, hy = p["hip"]
    up = D(-90 - lean)

    def T(d, side=0.0):
        return (hx + math.cos(up) * d + math.cos(up + D(90)) * side,
                hy + math.sin(up) * d + math.sin(up + D(90)) * side)

    def ball(pt, r, front=True):
        c.add(c.ellipse(pt[0], pt[1], r, r), "J" if front else "j", "j", shade=(1, 1))

    def leg(hipj, th, sh, front):
        base, sh_col = ("M", "m") if front else ("B", "b")
        knee = P(hipj, 11, th)
        ankle = P(knee, 11, sh)
        c.add(c.limb(hipj, knee, 2.8, 2.1), base, sh_col, shade=(1, 1))
        c.add(c.limb(knee, ankle, 2.1, 1.5), base, sh_col, shade=(1, 1))
        ball(knee, 2.3, front)
        # 足：丸いくさび形（つま先は前＝左）
        foot = c.poly([(ankle[0] + 1.4, ankle[1] - 0.6), (ankle[0] + 1.4, ankle[1] + 1.8),
                       (ankle[0] - 3.4, ankle[1] + 1.8), (ankle[0] - 3.0, ankle[1] + 0.4), (ankle[0] - 0.6, ankle[1] - 0.8)])
        c.add(foot, base, sh_col, shade=(0, 1))
        ball(ankle, 1.5, front)

    def arm(sh, a_up, a_low, front):
        base, sh_col = ("M", "m") if front else ("B", "b")
        el = P(sh, 6.5, a_up)
        wr = P(el, 6, a_low)
        c.add(c.limb(sh, el, 2.0, 1.6), base, sh_col, shade=(1, 1))
        c.add(c.limb(el, wr, 1.6, 1.3), base, sh_col, shade=(1, 1))
        ball(el, 1.8, front)
        hand = P(wr, 1.8, a_low)
        c.add(c.ellipse(hand[0], hand[1], 1.9, 2.2), base, sh_col, shade=(1, 1))
        ball(sh, 2.3, front)

    hip_f, hip_b = (hx - 0.8, hy + 0.5), (hx + 1.2, hy + 0.5)
    leg(hip_b, p["b_thigh"], p["b_shin"], False)
    arm(T(11.5, 1.0), p["b_up"], p["b_low"], False)

    # 骨盤（丸い台形）→ 腰の関節球 → 胸（卵形）
    pelvis = c.poly([T(3.8, -4.4), T(3.8, 4.4), T(-0.6, 3.8), T(-2.0, 0), T(-0.6, -3.8)])
    c.add(pelvis, "M", "m", shade=(1, 1))
    leg(hip_f, p["f_thigh"], p["f_shin"], True)
    ball(T(5.2), 3.1)
    chest = c.poly([T(6.5, -4.0), T(6.5, 3.8), T(10.5, 5.0), T(13.4, 4.2), T(14.0, 0), T(13.4, -4.4), T(10.5, -5.2)])
    cid = c.add(chest, "M", "m", shade=(1, 1))
    c.paint(c.ellipse(*T(11.2, -2.2), 1.0, 1.3), "K", on=cid)
    # 首（細い軸）と卵形の頭（顔は無い）
    c.add(c.limb(T(13.6), T(16.2), 1.2, 1.2), "J", "j", shade=None)
    hc = T(20.6, -0.4)
    tilt = D(p.get("head_tilt", 0) - lean)
    head = c.poly([(hc[0] + math.cos(a) * 3.9 * math.cos(tilt) - math.sin(a) * 4.7 * math.sin(tilt),
                    hc[1] + math.cos(a) * 3.9 * math.sin(tilt) + math.sin(a) * 4.7 * math.cos(tilt))
                   for a in [k * math.tau / 20 for k in range(20)]])
    hid = c.add(head, "M", "m", shade=(1, 1))
    c.paint(c.ellipse(hc[0] - 1.2, hc[1] - 1.8, 1.0, 1.2), "K", on=hid)
    arm(T(11.5, -0.5), p["f_up"], p["f_low"], True)
    return c.image()
