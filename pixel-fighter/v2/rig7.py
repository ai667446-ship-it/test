# -*- coding: utf-8 -*-
"""約7頭身キャラ（脚 13・13）の共通の描画部品。服・髪・靴の違いは LOOK（設定の辞書）で切り替える。

銀霆（ginei.py）・紺星（konsei.py）・影環ルミナ（rumina.py）が使う。描き方は rig.py / hana.py と同じ：左向き・原点は足元・y は上がマイナス。
ポーズのパラメータも同じ（lean, hip, f_/b_thigh/shin, f_/b_up/low, face）。加えて
  hair：長い髪のなびき（+ で後ろへ流れる）  cape：コート・スカートのなびき
"""
import math

from flat import Flat
from rig import P, D

THIGH, SHIN = 13.0, 13.0
W, H, OX, OY = 110, 132, 56, 124

STAND = dict(
    lean=0.0, hip=(0.0, -28.5),
    f_thigh=96, f_shin=92, b_thigh=84, b_shin=84,
    f_up=98, f_low=118, b_up=88, b_low=104,
    cape=0.0, hair=0.0, face="normal",
)


def draw(look, pose=None):
    p = dict(STAND)
    if pose:
        p.update(pose)
    c = Flat(W, H, OX, OY, look["pal"])
    lean = p["lean"]
    hx, hy = p["hip"]
    up = D(-90 - lean)
    cf = p.get("cape", 0.0)
    hs = p.get("hair", 0.0)

    def T(d, side=0.0):
        return (hx + math.cos(up) * d + math.cos(up + D(90)) * side,
                hy + math.sin(up) * d + math.sin(up + D(90)) * side)

    hip_f, hip_b = (hx - 0.8, hy + 0.5), (hx + 1.2, hy + 0.5)

    # ---------------------------------------------------------------- 部品
    def leg(hipj, th, sh, front):
        knee = P(hipj, THIGH, th)
        ankle = P(knee, SHIN, sh)
        if look["legs"] == "thighhigh":         # 太ももの途中まで肌、そこから長いソックス
            mid = P(hipj, THIGH * 0.55, th)
            c.add(c.limb(hipj, mid, 1.9, 1.7), "S" if front else "s", "s", shade=(1, 0))
            c.add(c.limb(mid, knee, 1.7, 1.5), "K" if front else "k", "k", shade=(1, 0))
            c.add(c.line([P(mid, -0.3, th + 90), P(mid, 0.3, th - 90)], 1), "V", "V", shade=None, sep=False)
        else:                                   # タイツ
            c.add(c.limb(hipj, knee, 1.9, 1.5), "K" if front else "k", "k", shade=(1, 0))
        lid = c.add(c.limb(knee, ankle, 1.5, 0.9), "K" if front else "k", "k", shade=(1, 0))
        if front:
            c.paint(c.line([P(knee, 2, sh), P(knee, 9, sh)], 1) & c.limb(knee, ankle, 0.6, 0.4), "Q", on=lid)
        e1, e2 = ("E", "e") if front else ("e", "e")
        if look["shoes"] == "boot":            # すねの中ほどまでのブーツ
            top = P(knee, SHIN * 0.45, sh)
            c.add(c.limb(top, ankle, 1.8, 1.5), e1, e2, shade=(1, 0))
            boot = c.poly([(ankle[0] + 1.6, ankle[1] - 1.0), (ankle[0] + 1.6, ankle[1] + 2.0),
                           (ankle[0] - 3.6, ankle[1] + 2.0), (ankle[0] - 3.4, ankle[1] + 0.4), (ankle[0] - 0.8, ankle[1] - 1.0)])
            c.add(boot, e1, e2, shade=(0, 1))
            c.add(c.line([(ankle[0] + 1.6, ankle[1] + 2.2), (ankle[0] - 3.6, ankle[1] + 2.2)], 1), "e", "e", shade=None)
            c.dot(*P(top, 0.2, sh + 90), "V")
        else:                                   # ヒール
            shoe = c.poly([(ankle[0] + 1.2, ankle[1] - 0.6), (ankle[0] + 1.3, ankle[1] + 2.0),
                           (ankle[0] + 0.6, ankle[1] + 2.0), (ankle[0] - 0.4, ankle[1] + 1.4),
                           (ankle[0] - 3.4, ankle[1] + 2.0), (ankle[0] - 3.2, ankle[1] + 0.8), (ankle[0] - 0.6, ankle[1] - 0.6)])
            c.add(shoe, e1, e2, shade=(0, 1))
            c.dot(ankle[0] + 1.0, ankle[1] + 2.4, "e")
        return knee, ankle

    def arm(sh, a_up, a_low, front):
        el = P(sh, 7.2, a_up)
        wr = P(el, 6.6, a_low)
        base, shd = ("D", "d") if front else ("d", "d")
        aid = c.add(c.limb(sh, el, 1.7, 1.5) | c.limb(el, wr, 1.5, 1.4), base, shd, shade=(1, 1))
        if look["sleeve"] == "wide":           # 袖口がゆったり広がる（コート）
            ax, ay = wr[0] - el[0], wr[1] - el[1]
            L_ = math.hypot(ax, ay) or 1
            ux, uy = ax / L_, ay / L_
            nx, ny = -uy, ux
            mid = (el[0] + ax * 0.5, el[1] + ay * 0.5)
            cuff = c.poly([(mid[0] + nx * 1.6, mid[1] + ny * 1.6), (wr[0] + nx * 2.8, wr[1] + ny * 2.8),
                           (wr[0] - nx * 2.8, wr[1] - ny * 2.8), (mid[0] - nx * 1.6, mid[1] - ny * 1.6)])
            cid = c.add(cuff, base, shd, shade=(1, 1))
            c.paint(c.line([(wr[0] + nx * 2.8, wr[1] + ny * 2.8), (wr[0] - nx * 2.8, wr[1] - ny * 2.8)], 1), "V", on=cid)
        else:                                  # 細い袖＋レースの袖口
            c.paint(c.limb(P(wr, -1.2, a_low), wr, 1.6, 1.6), "L", on=aid)
        hand = P(wr, 1.9, a_low)
        c.add(c.ellipse(hand[0], hand[1], 1.3, 1.3), "S" if front else "s", "s", shade=None)
        return el, wr, hand

    def back_hair():
        """背中に流れる長い髪。量感があり、毛先は波打ち、なびきで後ろへ流れる"""
        L = look["hair_len"]                   # 腰からの長さ（マイナスで腰より下）
        vol = look.get("hair_vol", 9.0)        # 背中からの厚み
        wv = look.get("wave", 1.2)             # 波打ち
        pts = [T(22.5, -1.0), T(22.0, 4.5), T(18.5, vol - 1.0 + hs * 0.2)]
        n = 7
        for k in range(n + 1):                 # 外側（後ろ）の線：上から毛先へ
            u = k / n
            d = 17 + (L - 17) * u
            wave = math.sin(u * 8 + hs * 0.25) * wv
            pts.append(T(d, vol + wave + hs * (0.3 + 1.0 * u) + u * 1.2))
        for k in range(5):                     # 毛先のぎざぎざ
            u = k / 4
            pts.append(T(L + 1.5 - 2.5 * (k % 2), vol + 0.8 + hs - (vol - 2.0) * u))
        pts += [T(L * 0.5 + 7, 2.2 + hs * 0.4), T(12, 1.6), T(17, 1.0)]
        m = c.poly(pts)
        hid = c.add(m, "H", "h", shade=(2, 0))
        # つや（波に沿った線）
        for off in (0.35, 0.7):
            c.paint(c.line([T(19, vol * off + 1), T(8, vol * off + 1.5 + hs * 0.4), T(-2, vol * off + 2 + hs * 0.7),
                            T(L + 3, vol * off + 2 + hs)], 1) & m, "I" if off < 0.5 else "h", on=hid)
        if look.get("tips"):                   # 紺星：毛先の 1/3 が水色（ルミナ：下半分がライム）
            t0 = look.get("tip_from", L + 10)
            tip = c.poly([T(t0, -2), T(t0, vol + 6 + hs), T(L - 6, vol + 6 + hs * 1.3), T(L - 6, -2)])
            c.paint(tip & m, "C", on=hid)
            t1 = L + (t0 - L) * 0.6
            c.paint(c.poly([T(t1, -2), T(t1, vol + 6 + hs), T(L - 6, vol + 6 + hs), T(L - 6, -2)]) & m, "c", on=hid)

    # ---------------------------------------------------------------- 後ろから順に
    back_hair()
    if look["outfit"] == "coat":               # コートの後ろ身頃（ふくらはぎまで、なびく）
        coat_b = c.poly([T(15, 3.5), T(9, 6.0 + cf * 0.3), T(-2, 7.5 + cf * 0.7), T(-14, 9.0 + cf * 1.2),
                         T(-21, 10.5 + cf * 1.6), T(-22, 5.0 + cf * 1.4), T(-17, 2.0 + cf), T(2, 2.0)])
        c.add(coat_b, "d", "d", shade=None)
    leg(hip_b, p["b_thigh"], p["b_shin"], False)
    arm(T(13.2, 1.2), p["b_up"], p["b_low"], False)

    # スカート
    if look["outfit"] == "dress":              # ふんわり広がる短いスカート＋レースの裾
        sk = c.poly([T(4.5, -4.2), T(4.5, 4.4), T(-1.5, 7.5 + cf * 0.5), T(-7.5, 8.0 + cf * 0.9),
                     T(-8.5, 1.0 + cf * 0.4), T(-7.0, -6.0), T(-1.0, -5.4)])
        sid = c.add(sk, "D", "d", shade=(2, 1))
        c.paint(c.poly([T(-6.0, 9), T(-9.5, 9 + cf), T(-9.0, -7), T(-6.0, -7)]) & sk, "L", on=sid)
        c.paint(c.line([T(-6.4, -6), T(-7.0, 8 + cf * 0.8)], 1) & sk, "l", on=sid)
    elif look["outfit"] == "suit":             # ボディスーツ：スカートは無く、腰に細い銀のベルト
        pass
    else:                                      # 短い紺のスカート
        sk = c.poly([T(3.5, -3.8), T(3.5, 4.0), T(-4.5, 5.6 + cf * 0.3), T(-5.0, -5.0)])
        sid = c.add(sk, "d", "d", shade=(1, 1))
        c.paint(c.line([T(-4.5, -4.8), T(-4.5, 5.4)], 1), "V", on=sid)

    leg(hip_f, p["f_thigh"], p["f_shin"], True)

    # 胴
    torso = c.poly([T(15.0, -3.0), T(15.0, 3.0), T(9, 3.6), T(2.5, 3.4), T(2.5, -3.4), T(8.5, -4.4), T(11.5, -4.2)])
    tid = c.add(torso, "D", "d", shade=(1, 0))
    if look["outfit"] == "dress":
        # レースの胸当て（白）と腰の細いベルト
        c.paint(c.poly([T(15.2, -3.4), T(15.2, 0.0), T(6.0, -1.0), T(6.0, -4.6)]) & torso, "L", on=tid)
        c.paint(c.line([T(12.5, -3.6), T(8.0, -2.2)], 1) & torso, "l", on=tid)
        c.paint(c.line([T(4.2, -3.6), T(4.2, 3.4)], 1), "l", on=tid)
        c.dot(*T(10.5, -3.0), "G")              # 胸の雷の飾り
    elif look["outfit"] == "suit":
        # 光沢の黒いボディスーツ：背中側にライムの縁の光、胸元の銀の輪、腰の銀のベルト、肩は肌
        c.paint(c.line([T(14.5, 3.2), T(9, 3.6), T(3.0, 3.4)], 1) & torso, "Q", on=tid)
        c.paint(c.line([T(13.5, -3.0), T(9.5, -3.8)], 1) & torso, "I", on=tid)          # 胸のつや
        c.paint(c.poly([T(15.2, -1.0), T(15.2, 2.6), T(13.4, 2.6), T(13.4, -1.0)]) & torso, "S", on=tid)   # 出した肩
        c.paint(c.line([T(3.6, -3.6), T(3.6, 3.6)], 1) & torso, "V", on=tid)
        c.dot(*T(12.2, -3.6), "V")
        c.dot(*T(3.6, -3.4), "G")
    else:
        # 前を開けた長いコートの前身頃（胸の前から脚の前まで垂れる）
        coat_f = c.poly([T(15.4, -2.8), T(15.4, -0.6), T(6, -1.8), T(-6, -2.4 + cf * 0.3), T(-20, -2.2 + cf * 0.7),
                         T(-21, -4.6 + cf * 0.6), T(-8, -5.4), T(4, -5.4), T(10, -4.8)])
        cid = c.add(coat_f, "D", "d", shade=(1, 1))
        c.paint(c.line([T(15, -2.8), T(4, -5.4), T(-8, -5.4), T(-21, -4.6 + cf * 0.6)], 1), "V", on=cid)   # 銀の縁取り
        c.paint(c.line([T(-20.5, -4.6 + cf * 0.6), T(-20, -2.2 + cf * 0.7)], 1), "V", on=cid)
        bro = T(12.0, -3.6)                     # 胸の星のブローチ
        c.dot(*bro, "G")
        for a in (0, 90, 180, 270):
            c.dot(*P(bro, 1, -90 - lean + a), "V")
    # 首・頭
    c.add(c.limb(T(17.0, 0), T(18.2, -0.2), 1.1, 1.1), "S", "s", shade=(1, 0))
    g = look["heads"].get(p["face"], look["heads"]["normal"]).strip("\n").split("\n")
    ax_, ay_ = look["head_anchor"]
    top = T(18.0)
    gx, gy = int(round(top[0])) - ax_, int(round(top[1])) - ay_
    for j, row in enumerate(g):
        for i, ch in enumerate(row):
            if ch != ".":
                c.dot(gx + i, gy + j, ch)
    if look["outfit"] == "coat":                # フード（首の後ろにたまる）と高い襟
        c.add(c.poly([T(17.5, 1.5), T(17.0, 5.8), T(13.0, 6.2), T(13.5, 2.0)]), "D", "d", shade=(1, 1))
        c.add(c.poly([T(17.8, -2.2), T(17.6, 1.6), T(15.0, 1.8), T(15.2, -2.6)]), "V", "v", shade=(1, 0))
    elif look["outfit"] == "suit":              # 黒い高い襟（縁がライム）
        c.add(c.poly([T(17.8, -2.2), T(17.8, 1.6), T(15.4, 2.2), T(15.4, -2.8)]), "D", "d", shade=(1, 0))
        c.dot(*T(17.8, -2.0), "G")
    else:                                       # レースの高い襟と光る耳飾り
        c.add(c.poly([T(17.8, -2.4), T(17.8, 1.8), T(15.2, 2.6), T(15.2, -3.0)]), "L", "l", shade=(1, 0))
        c.dot(*T(19.2, 1.6), "G")
        c.dot(*T(18.2, 1.8), "G")
    arm(T(13.2, -0.6), p["f_up"], p["f_low"], True)
    return c.image()
