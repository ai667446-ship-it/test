# -*- coding: utf-8 -*-
"""白緋の武器：緋扇（ひおうぎ）。黒漆の骨に白い扇面、縁は緋、中央に狐火の紋。
閉じた状態＝黒い棒＋緋の房。開いた状態＝要（手元）を中心にした扇形。
"""
import math


def draw_fan(c, hand, ang, state="closed", spread=130, radius=9.5):
    """hand: 要（かなめ）の位置 / ang: 扇の向き（度。0=右,90=下,180=左,-90=上）"""
    hx, hy = hand
    if state == "closed":
        tip = (hx + math.cos(math.radians(ang)) * 6.5, hy + math.sin(math.radians(ang)) * 6.5)
        c.add(c.limb(hand, tip, 0.9, 0.9), "D", "d", shade=None)
        c.dot(tip[0], tip[1], "R")
        # 要から下がる緋の房
        c.dot(hx, hy + 1.5, "R")
        c.dot(hx, hy + 2.5, "r")
        return
    a0 = math.radians(ang - spread / 2)
    a1 = math.radians(ang + spread / 2)
    n = 14
    outer = [(hx + math.cos(a0 + (a1 - a0) * i / n) * radius,
              hy + math.sin(a0 + (a1 - a0) * i / n) * radius) for i in range(n + 1)]
    inner_r = 2.6
    inner = [(hx + math.cos(a1 - (a1 - a0) * i / n) * inner_r,
              hy + math.sin(a1 - (a1 - a0) * i / n) * inner_r) for i in range(n + 1)]
    paper = c.poly(outer + inner)
    pid = c.add(paper, "W", "w", shade=None)
    # 折り目（交互に影）
    for i in range(0, n, 2):
        aa = a0 + (a1 - a0) * (i + 0.5) / n
        c.paint(c.line([(hx + math.cos(aa) * (inner_r + 0.5), hy + math.sin(aa) * (inner_r + 0.5)),
                        (hx + math.cos(aa) * (radius - 1), hy + math.sin(aa) * (radius - 1))], 1), "w", on=pid)
    # 緋の縁
    edge = c.poly(outer + [(hx + math.cos(a1 - (a1 - a0) * i / n) * (radius - 1.6),
                            hy + math.sin(a1 - (a1 - a0) * i / n) * (radius - 1.6)) for i in range(n + 1)])
    c.paint(edge & paper, "R", on=pid)
    # 中央の狐火の紋
    am = math.radians(ang)
    mx, my = hx + math.cos(am) * (radius * 0.6), hy + math.sin(am) * (radius * 0.6)
    c.dot(mx, my, "R")
    c.dot(mx + math.cos(am) * 1, my + math.sin(am) * 1, "O")
    # 親骨（両端の黒い骨）と要
    for aa in (a0, a1):
        c.add(c.line([hand, (hx + math.cos(aa) * radius, hy + math.sin(aa) * radius)], 1), "D", "D", shade=None, sep=False)
    c.dot(hx, hy, "D")
