# -*- coding: utf-8 -*-
"""宵蓮（よいはす）— 設定資料 ref/hana_design_5754.png をもとにしたドット絵。白緋と同じ骨格・可動域・IK で動かす。
宵（夜のはじまり）の黒髪と、蓮の魔法から。魔術師：浮いたまま距離を取り、花弁の刃・花環・天華の開花で戦う。

・黒髪ボブ（アホ毛つき）、琥珀色の目。約7頭身（白緋より少し背が高い：身長 約62ドット）
・白いケープ（重ね着・裾がとがる）、白いフリルの高い襟、黒いリボン、袖口の広がる白いブラウス
・黒い短パン、黒タイツ、生成りのヒール。肩に金の小さな飾り（魔力で光る）
・武器なし：花の魔法（蓮・花びら・ピンクがかった金の光）

描き方は rig.py と同じ（左向き・原点は足元・y は上がマイナス）。脚は太もも 13・すね 13。
"""
import math

from flat import Flat
from rig import P, D

THIGH, SHIN = 13.0, 13.0

PAL = {
    "H": (46, 40, 62), "h": (26, 22, 38), "I": (92, 82, 116),      # 髪（中・影・つや）
    "S": (250, 226, 210), "s": (222, 178, 162),                     # 肌
    "W": (250, 248, 252), "w": (200, 196, 218),                     # ケープ・ブラウス
    "F": (234, 230, 244), "f": (178, 172, 198),                     # フリル
    "K": (74, 62, 80), "k": (40, 32, 46), "Q": (112, 98, 120),        # タイツ・短パン・タイツのつや
    "B": (22, 18, 28), "b": (60, 50, 70),                           # リボン（黒）
    "E": (238, 216, 182), "e": (196, 168, 132),                     # ヒール
    "G": (255, 206, 120), "O": (255, 178, 196),                     # 金の飾り・魔力（花弁）
    "a": (236, 160, 52), "A": (150, 84, 24),                        # 琥珀の目
    "L": (40, 30, 44),                                              # まつげ
}

W, H, OX, OY = 100, 128, 52, 120

STAND = dict(
    lean=0.0, hip=(0.0, -28.5),
    f_thigh=96, f_shin=92, b_thigh=84, b_shin=84,
    f_up=98, f_low=118, b_up=88, b_low=104,
    cape=0.0, hair=0.0, face="normal",
)

# 頭（左向き）。H/h/I 髪、S/s 肌、L まつげ、a/A 琥珀の目
HEAD = {
    "normal": """
.....HH......
...HHHHHH....
..HHHHHIHHH..
.HHHHHHHIHHh.
HHHHHHHHHHHhh
HSHHHSHHHHHhh
HSSSSSHHHHhhh
LLSSLLSHHHhhh
SaSSAaSHHhhhh
SSSSSSSHHhhhh
SSSSSSHHHhhhh
.sSSSHHHhhhh.
..ssSHHhhhh..
""",
    "closed": """
.....HH......
...HHHHHH....
..HHHHHIHHH..
.HHHHHHHIHHh.
HHHHHHHHHHHhh
HSHHHSHHHHHhh
HSSSSSHHHHhhh
SSSSSSSHHHhhh
LLSSLLSHHhhhh
SSSSSSSHHhhhh
SSSSSSHHHhhhh
.sSSSHHHhhhh.
..ssSHHhhhh..
""",
    "shout": """
.....HH......
...HHHHHH....
..HHHHHIHHH..
.HHHHHHHIHHh.
HHHHHHHHHHHhh
HSHHHSHHHHHhh
HSSSSSHHHHhhh
LSSSLLSHHHhhh
SaSSaaSHHhhhh
SSSSSSSHHhhhh
SssSSSHHHhhhh
.sSSSHHHhhhh.
..ssSHHhhhh..
""",
}
HEAD_ANCHOR = (5, 13)       # 首の付け根に合わせる点


def draw(pose=None):
    p = dict(STAND)
    if pose:
        p.update(pose)
    c = Flat(W, H, OX, OY, PAL)
    lean = p["lean"]
    hx, hy = p["hip"]
    up = D(-90 - lean)
    cf = p.get("cape", 0.0)     # ケープのなびき（+で後ろへ流れる）

    def T(d, side=0.0):
        return (hx + math.cos(up) * d + math.cos(up + D(90)) * side,
                hy + math.sin(up) * d + math.sin(up + D(90)) * side)

    hip_f, hip_b = (hx - 0.8, hy + 0.5), (hx + 1.2, hy + 0.5)

    def leg(hipj, th, sh, front):
        knee = P(hipj, THIGH, th)
        ankle = P(knee, SHIN, sh)
        base, shd = ("K", "k") if front else ("k", "k")
        c.add(c.limb(hipj, knee, 1.9, 1.5), base, shd, shade=(1, 0))
        lid = c.add(c.limb(knee, ankle, 1.5, 0.9), base, shd, shade=(1, 0))
        if front:   # すねの前側のつや（黒タイツの脚らしさ）
            c.paint(c.line([P(knee, 2, sh + 0), P(knee, 9, sh)], 1) & c.limb(knee, ankle, 0.6, 0.4), "Q", on=lid)
        # ヒール：つま先は前（左）、かかとが高い
        shoe = c.poly([(ankle[0] + 1.2, ankle[1] - 0.6), (ankle[0] + 1.3, ankle[1] + 2.0),
                       (ankle[0] + 0.6, ankle[1] + 2.0), (ankle[0] - 0.4, ankle[1] + 1.4),
                       (ankle[0] - 3.4, ankle[1] + 2.0), (ankle[0] - 3.2, ankle[1] + 0.8), (ankle[0] - 0.6, ankle[1] - 0.6)])
        c.add(shoe, "E" if front else "e", "e", shade=(0, 1))
        c.dot(ankle[0] + 1.0, ankle[1] + 2.4, "e")         # ヒールの先
        return knee, ankle

    def arm(sh, a_up, a_low, front):
        el = P(sh, 7.2, a_up)
        wr = P(el, 6.6, a_low)
        base, shd = ("W", "w") if front else ("w", "w")
        armm = c.limb(sh, el, 1.6, 1.4) | c.limb(el, wr, 1.4, 1.2)
        aid = c.add(armm, base, shd, shade=(1, 1))
        # 袖口が広がる（ベルスリーブ）：前腕の先で扇形に開く
        ax, ay = wr[0] - el[0], wr[1] - el[1]
        L_ = math.hypot(ax, ay) or 1
        ux, uy = ax / L_, ay / L_
        nx, ny = -uy, ux
        mid = (el[0] + ax * 0.45, el[1] + ay * 0.45)
        bell = c.poly([(mid[0] + nx * 1.4, mid[1] + ny * 1.4), (wr[0] + nx * 3.4 + ux * 0.8, wr[1] + ny * 3.4 + uy * 0.8),
                       (wr[0] - nx * 3.4 + ux * 0.8, wr[1] - ny * 3.4 + uy * 0.8), (mid[0] - nx * 1.4, mid[1] - ny * 1.4)])
        bid = c.add(bell, base, shd, shade=(1, 1))
        c.paint(c.line([(wr[0] + nx * 3.4 + ux * 0.8, wr[1] + ny * 3.4 + uy * 0.8),
                        (wr[0] - nx * 3.4 + ux * 0.8, wr[1] - ny * 3.4 + uy * 0.8)], 1), "f", on=bid)
        hand = P(wr, 1.9, a_low)
        c.add(c.ellipse(hand[0], hand[1], 1.3, 1.3), "S" if front else "s", "s", shade=None)
        return el, wr, hand

    # ======== ケープの後ろ側（体の後ろに長く垂れ、なびく）
    back_cape = c.poly([T(15, 2.0), T(12, 7.5 + cf * 0.4), T(2, 10.5 + cf * 0.9), T(-7, 9.5 + cf * 1.2),
                        T(-4.5, 7.5 + cf), T(-9.5, 6.0 + cf * 0.9), T(-5, 4.0 + cf * 0.6), T(-8, 2.0 + cf * 0.4), T(3, 2)])
    c.add(back_cape, "w", "w", shade=None)
    # 後ろの脚・腕
    leg(hip_b, p["b_thigh"], p["b_shin"], False)
    arm(T(13.2, 1.2), p["b_up"], p["b_low"], False)

    # ======== 短パン（黒）
    shorts = c.poly([T(3.2, -3.6), T(3.2, 3.6), P(hip_b, 5.5, p["b_thigh"]), P(hip_f, 5.2, p["f_thigh"]),
                     (P(hip_f, 5.2, p["f_thigh"])[0] - 1.8, P(hip_f, 5.2, p["f_thigh"])[1])])
    c.add(shorts, "k", "k", shade=None)
    leg(hip_f, p["f_thigh"], p["f_shin"], True)

    # ======== 胴（白いブラウス）
    torso = c.poly([T(14.5, -2.8), T(14.5, 2.8), T(9, 3.4), T(2.5, 3.2), T(2.5, -3.2), T(8.5, -4.2), T(11.5, -4.0)])
    c.add(torso, "W", "w", shade=(1, 0))

    # ======== ケープ（肩から腰の下まで大きく広がる。裾はとがった布が重なる）
    cape = c.poly([T(15.6, -3.6), T(15.6, 4.6), T(9, 8.2 + cf * 0.3), T(0, 9.5 + cf * 0.6),
                   T(-4.5, 8.0 + cf * 0.6), T(-1.5, 6.0), T(-6.0, 4.4 + cf * 0.3), T(-2.0, 2.4), T(-6.5, 0.4),
                   T(-2.5, -1.6), T(-5.5, -3.8), T(-1.0, -5.6), T(6.5, -6.4), T(11.5, -5.6)])
    kid = c.add(cape, "W", "w", shade=(2, 1))
    # 重ね目（上の短い1枚の裾）
    c.paint(c.line([T(10, -5.6), T(6.5, -3.0), T(7.5, 0.5), T(4.5, 3.5), T(6.5, 6.5), T(3.0, 8.5)], 1), "f", on=kid)
    c.paint(c.line([T(-1.0, -5.0), T(0.5, 3.0)], 1), "F", on=kid)
    # 肩の金の飾り
    c.dot(*T(13.6, 2.2), "G")
    c.dot(*T(12.8, 3.0), "G")
    c.dot(*T(13.8, 3.2), "O")

    # ======== 首・頭
    c.add(c.limb(T(17.0, 0), T(18.2, -0.2), 1.1, 1.1), "S", "s", shade=(1, 0))
    g = [r for r in HEAD.get(p["face"], HEAD["normal"]).strip("\n").split("\n")]
    ax_, ay_ = HEAD_ANCHOR
    top = T(18.0)
    gx, gy = int(round(top[0])) - ax_, int(round(top[1])) - ay_ + int(p.get("head_dy", 0))
    hs = p.get("hair", 0.0)
    for j, row in enumerate(g):
        # ボブの後ろ側の毛先だけ、なびきで少しずらす
        shift = int(round(hs * 0.3)) if j >= 9 else 0
        for i, ch in enumerate(row):
            if ch != ".":
                c.dot(gx + i + (shift if i >= 7 else 0), gy + j, ch)

    # ======== 襟（白いフリルの高い襟）と黒いリボン
    ruff = c.poly([T(18.0, -2.6), T(18.6, 0.2), T(17.8, 2.6), T(15.4, 3.8), T(14.6, 0.4), T(14.8, -3.8)])
    rid = c.add(ruff, "F", "f", shade=(1, 0))
    c.paint(c.line([T(17.2, -2.4), T(15.6, -3.2)], 1), "f", on=rid)
    bow = T(15.0, -4.4)
    for sgn in (-1, 1):       # リボンの輪（上下に2つ）
        c.add(c.poly([bow, P(bow, 2.6, -90 - lean + sgn * 50 - 40), P(bow, 2.6, -90 - lean + sgn * 50 + 10)]),
              "B", "B", shade=None, sep=False)
    tail_a = 100 - lean * 0.8 + cf * 2.5
    c.add(c.line([bow, P(bow, 8.5, tail_a)], 1), "B", "B", shade=None, sep=False)
    c.add(c.line([(bow[0] + 0.6, bow[1]), P((bow[0] + 0.6, bow[1]), 7, tail_a - 14)], 1), "b", "b", shade=None, sep=False)
    c.dot(bow[0], bow[1], "b")

    # ======== 前の腕（いちばん手前）
    _, _, fh = arm(T(13.2, -0.6), p["f_up"], p["f_low"], True)
    return c.image()
