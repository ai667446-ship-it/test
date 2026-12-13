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
    hd = look.get("hd", 1)
    c = Flat(W, H, OX, OY, look["pal"], hd)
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
        if look["legs"] == "hakama" and hd > 1 and look.get("long_haori"):
            return hakama_hd(c, hipj, knee, ankle, th, sh, front)
        if look["legs"] == "hakama":            # 袴：太い筒が足首の上まで（下からブーツがのぞく）
            e1, e2 = ("E", "e") if front else ("e", "e")
            top = P(knee, SHIN * 0.55, sh)
            c.add(c.limb(top, ankle, 1.8, 1.5), e1, e2, shade=(1, 0))
            boot = c.poly([(ankle[0] + 1.6, ankle[1] - 1.0), (ankle[0] + 1.8, ankle[1] + 2.0),
                           (ankle[0] - 3.4, ankle[1] + 2.0), (ankle[0] - 3.2, ankle[1] + 0.4), (ankle[0] - 0.8, ankle[1] - 1.0)])
            c.add(boot, e1, e2, shade=(0, 1))
            c.add(c.line([(ankle[0] + 1.8, ankle[1] + 2.2), (ankle[0] + 0.6, ankle[1] + 2.2)], 1), "e", "e", shade=None)
            hem = P(knee, SHIN * 0.74, sh)
            k1, k2 = ("K", "k") if front else ("k", "k")
            hid = c.add(c.limb(hipj, knee, 3.2, 3.6) | c.limb(knee, hem, 3.4, 4.0), k1, k2, shade=(1, 0))
            c.paint(c.line([P(hipj, 1.2, th + 90), P(knee, 1.4, th + 90), P(hem, 1.6, sh + 90)], 1), "Q", on=hid)
            if front:                           # 墨のにじみ（灰色の筆の跡）
                if hd > 1:                      # HD：稲妻形の細い金線
                    zz = [P(P(knee, 2.0, sh), 1.6, sh + 90), P(P(knee, 4.2, sh), 1.4, sh - 90), P(P(knee, 4.6, sh), 0.6, sh + 90),
                          P(P(knee, 7.4, sh), 2.4, sh - 90)]
                    c.paint(c.line(zz, 1) & c.limb(knee, hem, 3.4, 4.0), "G", on=hid)
                else:
                    c.paint(c.line([P(knee, 2.5, sh), P(P(knee, 6.0, sh), 3.0, sh - 90)], 2) & c.limb(knee, hem, 3.4, 4.0), "G", on=hid)
                c.paint(c.line([P(P(knee, 8.5, sh), 2.4, sh + 90), P(P(knee, 10.5, sh), 2.0, sh - 90)], 1)
                        & c.limb(knee, hem, 3.4, 4.0), "g", on=hid)
            else:
                c.paint(c.line([P(knee, 4.0, sh + 30), P(knee, 8.0, sh - 20)], 1) & c.limb(knee, hem, 3.4, 4.0), "g", on=hid)
            return knee, ankle
        if look["legs"] == "thighhigh" and hd > 1 and look.get("dress_hd"):
            return legs_thigh_hd(c, hipj, knee, ankle, th, sh, front)
        if look["legs"] == "thighhigh":         # 太ももの途中まで肌、そこから長いソックス
            mid = P(hipj, THIGH * 0.55, th)
            c.add(c.limb(hipj, mid, 1.9, 1.7), "S" if front else "s", "s", shade=(1, 0))
            c.add(c.limb(mid, knee, 1.7, 1.5), "K" if front else "k", "k", shade=(1, 0))
            c.add(c.line([P(mid, -0.3, th + 90), P(mid, 0.3, th - 90)], 1), "V", "V", shade=None, sep=False)
        elif look["legs"] == "pants":           # 長ズボン（太め・前に折り目）
            c.add(c.limb(hipj, knee, 2.4, 2.0), "K" if front else "k", "k", shade=(1, 0))
        else:                                   # タイツ
            c.add(c.limb(hipj, knee, 1.9, 1.5), "K" if front else "k", "k", shade=(1, 0))
        if look["legs"] == "pants":
            lid = c.add(c.limb(knee, ankle, 2.0, 1.8), "K" if front else "k", "k", shade=(1, 0))
        else:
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
        elif look["shoes"] == "loafer":        # 茶色の革靴（平たい）
            shoe = c.poly([(ankle[0] + 1.6, ankle[1] - 0.4), (ankle[0] + 1.6, ankle[1] + 2.0),
                           (ankle[0] - 3.8, ankle[1] + 2.0), (ankle[0] - 3.6, ankle[1] + 0.6), (ankle[0] - 0.8, ankle[1] - 0.6)])
            c.add(shoe, e1, e2, shade=(0, 1))
            c.add(c.line([(ankle[0] + 1.6, ankle[1] + 2.2), (ankle[0] - 3.8, ankle[1] + 2.2)], 1), "e", "e", shade=None)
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
        ac = look.get("arm", ("D", "d"))
        base, shd = (ac[0], ac[1]) if front else (ac[1], ac[1])
        aid = c.add(c.limb(sh, el, 1.7, 1.5) | c.limb(el, wr, 1.5, 1.4), base, shd, shade=(1, 1))
        if hd > 1 and look.get("long_haori"):
            haori_sleeve_hd(c, el, wr, a_low, base, shd, front)
        elif hd > 1 and look.get("dress_hd"):
            puff_sleeve_hd(c, sh, el, wr, a_up, a_low, front)
        elif look["sleeve"] == "wide":           # 袖口がゆったり広がる（コート）
            ax, ay = wr[0] - el[0], wr[1] - el[1]
            L_ = math.hypot(ax, ay) or 1
            ux, uy = ax / L_, ay / L_
            nx, ny = -uy, ux
            mid = (el[0] + ax * 0.5, el[1] + ay * 0.5)
            cuff = c.poly([(mid[0] + nx * 1.6, mid[1] + ny * 1.6), (wr[0] + nx * 2.8, wr[1] + ny * 2.8),
                           (wr[0] - nx * 2.8, wr[1] - ny * 2.8), (mid[0] - nx * 1.6, mid[1] - ny * 1.6)])
            cid = c.add(cuff, base, shd, shade=(1, 1))
            if hd > 1:                          # 袖のしわ：肘から袖口へ 2 本
                for f_ in (-0.9, 0.8):
                    c.paint(c.line([P(el, 0.8, a_low), (wr[0] + nx * f_ * 2.2 + ux * -0.8, wr[1] + ny * f_ * 2.2 + uy * -0.8)], 1)
                            & cuff, shd, on=cid)
                if front:
                    sakura(c, (mid[0] + ax * 0.25 - nx * 0.6, mid[1] + ay * 0.25 - ny * 0.6), cuff, cid)
            c.paint(c.line([(wr[0] + nx * 2.8, wr[1] + ny * 2.8), (wr[0] - nx * 2.8, wr[1] - ny * 2.8)], 2 if hd > 1 else 1),
                    look.get("cuff", "V"), on=cid)
        elif look["sleeve"] != "kimono":       # 細い袖＋レースの袖口
            c.paint(c.limb(P(wr, -1.2, a_low), wr, 1.6, 1.6), "L", on=aid)
        if look["sleeve"] == "kimono":         # 着物の長い袖：前腕から下へ垂れ、裾に墨のにじみ
            sag = 11.5
            flap = c.poly([el, P(el, 2.2, a_low + 90), P(wr, 1.6, a_low - 90), P(wr, 2.2, a_low + 90),
                           (wr[0] + 1.5, wr[1] + sag * 0.85), (el[0] + (wr[0] - el[0]) * 0.2, el[1] + sag + 1.0),
                           (el[0] + 2.0, el[1] + 2.0)])
            fid = c.add(flap, base, shd, shade=(1, 1))
            c.paint(c.line([(wr[0] + 1.0, wr[1] + sag * 0.8 - 1.2), (el[0] + (wr[0] - el[0]) * 0.3, el[1] + sag)], 2) & flap,
                    "G" if front else "g", on=fid)
        hand = P(wr, 1.9, a_low)
        if hd > 1 and look.get("glove"):        # 指なしの黒い手袋（甲に金の留め具、指先だけ肌）
            c.add(c.ellipse(hand[0], hand[1], 1.3, 1.3), "E" if front else "e", "e", shade=(1, 1), hi=False)
            c.dot(*P(hand, 0.9, a_low), "S" if front else "s")
            if front:
                c.dot(*P(wr, 0.2, a_low), "Y")
        elif look.get("glove"):                 # 黒い手袋（ドット 1 倍）
            c.add(c.ellipse(hand[0], hand[1], 1.4, 1.4), "E" if front else "e", "e", shade=None)
        else:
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
    if look.get("hair_len") is not None:        # 髪なし（ヘルメットの兵士など）は描かない
        back_hair()
    if look.get("haori") and hd > 1 and look.get("long_haori"):
        haori_back_hd(c, T, cf)
    elif look.get("haori"):                    # 羽織の後ろ身頃（白・紺の柄、太ももの中ほどまで、なびく）
        hb = c.poly([T(15, 3.6), T(9, 5.6 + cf * 0.3), T(-2, 6.8 + cf * 0.6), T(-9, 7.6 + cf * 1.0),
                     T(-10, 3.0 + cf * 0.9), T(-6, 1.0 + cf * 0.5), T(2, 2.0)])
        hid = c.add(hb, "J", "j", shade=None)
        for k_ in range(5):
            q_ = T(-6 + k_ * 3.4, 4.6 + (k_ % 2) * 1.6 + cf * 0.4)
            if hd > 1:
                sakura(c, q_, hb, hid)
            else:
                c.paint(c.ellipse(*q_, 0.8, 0.8) & hb, "n", on=hid)
        if hd > 1:                              # 裾の雷雲柄（紺のぎざぎざ線）
            c.paint(c.line([T(-7.5, 1.5 + cf * 0.9), T(-6.5, 3.5 + cf * 0.9), T(-8.0, 5.0 + cf * 0.9),
                            T(-7.0, 7.0 + cf * 0.9)], 1) & hb, "n", on=hid)
    if look["outfit"] == "coat":               # コートの後ろ身頃（ふくらはぎまで、なびく）
        coat_b = c.poly([T(15, 3.5), T(9, 6.0 + cf * 0.3), T(-2, 7.5 + cf * 0.7), T(-14, 9.0 + cf * 1.2),
                         T(-21, 10.5 + cf * 1.6), T(-22, 5.0 + cf * 1.4), T(-17, 2.0 + cf), T(2, 2.0)])
        c.add(coat_b, "d", "d", shade=None)
    if look["outfit"] == "demon":              # 紫のぼろ布のマント（膝下まで・裾はぎざぎざ）
        pts = [T(17, 3.5), T(9, 6.5 + cf * 0.3), T(-2, 8.5 + cf * 0.7), T(-12, 10.0 + cf * 1.2)]
        for k_ in range(7):
            u = k_ / 6
            pts.append(T(-22 + (3.5 if k_ % 2 else 0), 10.5 + cf * 1.6 - u * 9.0))
        pts += [T(-14, 1.6 + cf), T(2, 2.0)]
        cb = c.poly(pts)
        cbid = c.add(cb, "V", "v", shade=(2, 1))
        c.paint(c.line([T(12, 5.0), T(-4, 7.2 + cf * 0.6), T(-18, 8.6 + cf * 1.3)], 1) & cb, "v", on=cbid)
    if look["outfit"] == "tailcoat":           # 燕尾の上着の後ろ身頃（膝まで 2 枚に割れて、なびく・裾に金の縁）
        for k_, off in ((0, 0.0), (1, 2.6)):
            tb = c.poly([T(14, 3.2), T(6, 4.6 + cf * 0.3 + off * 0.3), T(-4, 5.6 + cf * 0.6 + off),
                         T(-15, 6.4 + cf * 1.1 + off * 1.2), T(-16, 3.0 + cf * 1.0 + off), T(-6, 1.8 + cf * 0.4), T(2, 1.6)])
            tid_ = c.add(tb, "d" if k_ else "D", "d", shade=None)
            c.paint(c.line([T(-15.4, 6.2 + cf * 1.1 + off * 1.2), T(-16, 3.0 + cf * 1.0 + off)], 1) & tb, "G", on=tid_)
    leg(hip_b, p["b_thigh"], p["b_shin"], False)
    arm(T(13.2, 1.2), p["b_up"], p["b_low"], False)

    # スカート
    if look["outfit"] == "dress" and hd > 1 and look.get("dress_hd"):
        skirt_hd(c, T, cf)
    elif look["outfit"] == "dress":              # ふんわり広がる短いスカート＋レースの裾
        sk = c.poly([T(4.5, -4.2), T(4.5, 4.4), T(-1.5, 7.5 + cf * 0.5), T(-7.5, 8.0 + cf * 0.9),
                     T(-8.5, 1.0 + cf * 0.4), T(-7.0, -6.0), T(-1.0, -5.4)])
        sid = c.add(sk, "D", "d", shade=(2, 1))
        c.paint(c.poly([T(-6.0, 9), T(-9.5, 9 + cf), T(-9.0, -7), T(-6.0, -7)]) & sk, "L", on=sid)
        c.paint(c.line([T(-6.4, -6), T(-7.0, 8 + cf * 0.8)], 1) & sk, "l", on=sid)
    elif look["outfit"] == "kimono":           # 袴の腰まわり（ひだ）
        sk = c.poly([T(4.0, -4.2), T(4.0, 4.4), T(-5.0, 5.6 + cf * 0.4), T(-9.0, 5.4 + cf * 0.7),
                     T(-9.0, -5.2 + cf * 0.3), T(-4.0, -5.0)])
        sid = c.add(sk, "K", "k", shade=(2, 1))
        for sd in (-2.4, 0.6, 3.2):
            c.paint(c.line([T(3.0, sd), T(-9.0, sd * 1.25 + cf * 0.4)], 1) & sk, "Q", on=sid)
    elif look["outfit"] in ("suit", "vest", "tailcoat", "tactical", "blazer", "demon"):   # スカートなし
        pass
    elif look["outfit"] == "qipao":            # チャイナドレスの短い裾（横に深いスリット・水色の縁）
        sk = c.poly([T(4.5, -4.0), T(4.5, 4.0), T(-3.0, 5.0 + cf * 0.5), T(-8.0, 4.4 + cf * 0.9),
                     T(-8.5, -0.5 + cf * 0.4), T(-7.5, -4.8), T(-1.0, -4.8)])
        sid = c.add(sk, "D", "d", shade=(2, 1))
        c.paint(c.line([T(-8.0, 4.6 + cf * 0.9), T(-8.6, -0.5 + cf * 0.4), T(-7.6, -4.8)], 1) & sk, "L", on=sid)
        c.paint(c.line([T(-2.6, 5.0 + cf * 0.5), T(-7.8, 4.6 + cf * 0.9)], 1) & sk, "L", on=sid)
    else:                                      # 短い紺のスカート
        sk = c.poly([T(3.5, -3.8), T(3.5, 4.0), T(-4.5, 5.6 + cf * 0.3), T(-5.0, -5.0)])
        sid = c.add(sk, "d", "d", shade=(1, 1))
        c.paint(c.line([T(-4.5, -4.8), T(-4.5, 5.4)], 1), "V", on=sid)

    leg(hip_f, p["f_thigh"], p["f_shin"], True)

    # 胴
    torso = c.poly([T(15.0, -3.0), T(15.0, 3.0), T(9, 3.6), T(2.5, 3.4), T(2.5, -3.4), T(8.5, -4.4), T(11.5, -4.2)])
    tid = c.add(torso, "D", "d", shade=(1, 0))
    if look["outfit"] == "dress" and hd > 1 and look.get("dress_hd"):
        bodice_hd(c, T, torso, tid)
    elif look["outfit"] == "dress":
        # レースの胸当て（白）と腰の細いベルト
        c.paint(c.poly([T(15.2, -3.4), T(15.2, 0.0), T(6.0, -1.0), T(6.0, -4.6)]) & torso, "L", on=tid)
        c.paint(c.line([T(12.5, -3.6), T(8.0, -2.2)], 1) & torso, "l", on=tid)
        c.paint(c.line([T(4.2, -3.6), T(4.2, 3.4)], 1), "l", on=tid)
        c.dot(*T(10.5, -3.0), "G")              # 胸の雷の飾り
    elif look["outfit"] == "kimono":
        # 黒い着物：白い半襟が胸の前で交わる・帯（灰の線）と水色の帯締め、前に長い房
        if not (hd > 1 and look.get("long_haori")):
            c.paint(c.line([T(17.6, -0.6), T(14.0, -2.8), T(10.4, -4.4)], 1) & torso, "W", on=tid)
            c.paint(c.line([T(17.2, 0.6), T(13.2, -1.6), T(11.0, -3.0)], 1) & torso, "d", on=tid)
        else:                                  # 黒い上衣の前合わせ（細い紺の線）
            c.paint(c.line([T(15.6, -2.6), T(8.0, -3.6)], 1) & torso, "Q", on=tid)
        if hd > 1 and look.get("long_haori"):
            kimono_front_hd(c, T, cf, torso, tid)
        obi = c.poly([T(7.0, -4.4), T(7.0, 3.6), T(2.0, 3.6), T(2.0, -4.0)])
    if look["outfit"] == "dress" or (look["outfit"] == "kimono" and hd > 1 and look.get("long_haori")):
        pass
    elif look["outfit"] == "kimono":
        oid = c.add(obi, "O", "o", shade=(1, 0))
        c.paint(c.line([T(5.6, -4.4), T(5.6, 3.6)], 1) & obi, "G", on=oid)
        c.paint(c.line([T(4.2, -4.4), T(4.2, 3.6)], 1) & obi, "L", on=oid)
        c.add(c.line([T(4.2, -4.2), T(1.0, -4.8), T(-4.0, -4.6 + cf * 0.2)], 1), "L", "L", shade=None, sep=False)
        c.add(c.limb(T(-4.0, -4.6 + cf * 0.2), T(-7.0, -4.8 + cf * 0.3), 0.8, 1.3), "L", "l", shade=(1, 0))
        if look.get("haori"):                  # 羽織の前身頃：胸の前の白い縁が腿まで垂れる＋金の飾り鎖
            hf = c.poly([T(15.4, -3.0), T(15.4, -1.6), T(6, -3.2), T(-4, -3.6 + cf * 0.2), T(-8, -3.4 + cf * 0.4),
                         T(-8.4, -5.0 + cf * 0.4), T(-2, -5.4), T(6, -5.2), T(11, -4.6)])
            fid = c.add(hf, "J", "j", shade=(1, 0))
            c.paint(c.line([T(-6, -4.4 + cf * 0.3), T(2, -4.6)], 1) & hf, "n", on=fid)
            c.add(c.line([T(13.0, -3.6), T(10.0, -1.0), T(8.0, -3.8)], 1), "Y", "Y", shade=None, sep=False)
            c.dot(*T(9.6, -1.2), "L")
    elif look["outfit"] == "vest":
        # 白いシャツの上に黒いベスト（胸元は V 字にシャツが見える）・裾はとがって腰の下へ
        c.paint(torso, "D", on=tid)
        c.paint(c.poly([T(15.4, -3.6), T(15.4, 0.2), T(9.5, -2.8), T(9.5, -4.8)]) & torso, "W", on=tid)
        c.paint(c.line([T(15.2, 3.0), T(13.2, 3.4)], 1) & torso, "W", on=tid)
        vb = c.poly([T(3.0, -3.6), T(3.0, 3.4), T(0.8, 3.2), T(-0.6, -4.2)])
        c.add(vb, "D", "d", shade=(1, 0))
        for d_ in (8.6, 6.4, 4.2):
            c.dot(*T(d_, -3.9), "v")
        c.paint(c.line([T(7.0, 1.0), T(7.0, 2.6)], 1) & torso, "d", on=tid)
    elif look["outfit"] == "tactical":
        # 戦闘服：胸に厚い防弾ベスト（濃い板・ポーチ）、肩の吊りベルト、腰のベルトとバックル
        c.paint(c.poly([T(15.0, -3.4), T(15.0, 2.6), T(6.0, 3.0), T(6.0, -4.6)]) & torso, "O", on=tid)
        c.paint(c.line([T(15.0, -3.2), T(6.0, -4.4)], 1) & torso, "o", on=tid)
        c.paint(c.line([T(14.6, 1.0), T(6.4, 1.2)], 1) & torso, "o", on=tid)            # 吊りベルト
        for d_ in (9.0, 7.0):                                                            # 前のポーチ
            c.dot(*T(d_, -4.2), "v")
        c.paint(c.line([T(4.0, -3.6), T(4.0, 3.4)], 1) & torso, "o", on=tid)            # ベルト
        c.dot(*T(4.0, -3.6), "V")
        c.dot(*T(12.6, 2.2), "R")                                                        # 肩の赤い隊章
    elif look["outfit"] == "demon":
        # 悪魔の裸の上半身：黒い肌に灰紫の筋肉の線（胸・腹筋）、腰に紫の布
        c.paint(torso, "K", on=tid)
        c.paint(c.line([T(13.6, -3.4), T(11.6, -1.0), T(13.0, 1.6)], 1) & torso, "Q", on=tid)      # 胸
        for d_ in (9.6, 7.4, 5.4):                                                                # 腹筋
            c.paint(c.line([T(d_, -3.6), T(d_, -1.2)], 1) & torso, "Q", on=tid)
        c.paint(c.line([T(10.4, -2.2), T(4.4, -2.2)], 1) & torso, "k", on=tid)
        c.paint(c.line([T(3.4, -3.6), T(3.4, 3.4)], 1) & torso, "V", on=tid)                      # 腰布
    elif look["outfit"] in ("tailcoat", "blazer"):
        # 黒いスーツの上着：胸元は V 字に白いシャツと黒いネクタイ、金の縁取りの襟、金のボタン、腰の前は短く切れる
        c.paint(torso, "D", on=tid)
        c.paint(c.poly([T(15.4, -3.6), T(15.4, 0.4), T(8.5, -2.8), T(8.5, -4.8)]) & torso, "W", on=tid)
        c.paint(c.line([T(15.0, -2.4), T(9.0, -3.6)], 1) & torso, "R", on=tid)          # ネクタイ
        c.paint(c.line([T(15.4, 0.6), T(8.4, -2.8)], 1) & torso, "G", on=tid)           # 襟の金の縁
        for d_ in (7.4, 5.2):
            c.dot(*T(d_, -3.9), "G")
        c.paint(c.line([T(3.0, -3.6), T(3.0, 3.4)], 1) & torso, "d", on=tid)
        c.paint(c.line([T(13.0, 2.6), T(4.0, 3.0)], 1) & torso, "d", on=tid)
        fr_ = c.poly([T(3.4, -3.8), T(3.4, 0.0), T(-1.6, -2.6), T(-2.2, -4.4)])          # 前の短い裾
        c.add(fr_, "D", "d", shade=(1, 0))
    elif look["outfit"] == "qipao":
        # 黒いチャイナドレス：首から脇へ斜めの水色の縁取り・飾りボタン・胸の水色の紋
        c.paint(c.line([T(15.4, -2.4), T(13.0, -1.0), T(11.0, 1.2)], 1) & torso, "L", on=tid)
        for d_ in (13.6, 11.4):
            c.dot(*T(d_, -3.8), "L")
        c.paint(c.line([T(10.0, -3.0), T(8.0, -3.0)], 1) & torso, "l", on=tid)
        c.paint(c.line([T(3.4, -3.6), T(3.4, 3.6)], 1) & torso, "l", on=tid)
        c.paint(c.line([T(13.5, -3.2), T(9.5, -4.0)], 1) & torso, "I", on=tid)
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
    top = T(18.0)
    if hd > 1 and look.get("heads_hd"):         # HD：1/2 ドットで描いた顔をそのまま押す
        g = look["heads_hd"].get(p["face"], look["heads_hd"]["normal"])
        ax_, ay_ = look["head_anchor_hd"]
        gx = int(round((top[0] + OX) * hd)) - ax_
        gy = int(round((top[1] + OY) * hd)) - ay_
        for j, row in enumerate(g):
            for i, ch in enumerate(row):
                if ch != ".":
                    c.px(gx + i, gy + j, ch)
    else:
        g = look["heads"].get(p["face"], look["heads"]["normal"]).strip("\n").split("\n")
        ax_, ay_ = look["head_anchor"]
        gx, gy = int(round(top[0])) - ax_, int(round(top[1])) - ay_
        for j, row in enumerate(g):
            for i, ch in enumerate(row):
                if ch != ".":
                    c.dot(gx + i, gy + j, ch)
    if look["outfit"] == "coat":                # フード（首の後ろにたまる）と高い襟
        c.add(c.poly([T(17.5, 1.5), T(17.0, 5.8), T(13.0, 6.2), T(13.5, 2.0)]), "D", "d", shade=(1, 1))
        c.add(c.poly([T(17.8, -2.2), T(17.6, 1.6), T(15.0, 1.8), T(15.2, -2.6)]), "V", "v", shade=(1, 0))
    elif look["outfit"] == "kimono":            # 着物の襟（首の後ろ）
        c.add(c.poly([T(17.8, -0.4), T(17.6, 2.0), T(15.2, 2.4), T(15.4, -1.6)]), "D", "d", shade=(1, 0))
        c.dot(*T(17.9, -0.6), "Y" if (hd > 1 and look.get("long_haori")) else "W")
    elif look["outfit"] == "demon":             # 肩にかかる紫のぼろ布のマント
        c.add(c.poly([T(18.0, 2.4), T(17.4, 5.6), T(12.0, 6.4), T(12.6, 2.0)]), "V", "v", shade=(1, 1))
        c.add(c.poly([T(17.6, -2.6), T(17.6, 1.0), T(15.4, 1.6), T(15.2, -3.2)]), "V", "v", shade=(1, 0))
    elif look["outfit"] in ("tailcoat", "blazer"):  # 白いシャツの立ち襟＋上着の黒い襟（金の縁）
        c.add(c.poly([T(17.8, -2.4), T(17.8, 1.6), T(15.6, 2.2), T(15.6, -3.0)]), "W", "w", shade=(1, 0))
        c.add(c.poly([T(16.4, 0.8), T(16.2, 3.4), T(13.8, 3.6), T(14.0, 1.0)]), "D", "d", shade=(1, 0))
        c.dot(*T(16.4, 3.2), "G")
    elif look["outfit"] == "vest":              # 白いシャツの襟と水色のリボン
        c.add(c.poly([T(17.8, -2.4), T(17.8, 1.6), T(15.6, 2.2), T(15.6, -3.0)]), "W", "w", shade=(1, 0))
        c.dot(*T(16.0, -3.4), "R")
        c.add(c.line([T(15.6, -3.6), T(13.0, -3.9), T(11.6, -3.4)], 1), "R", "R", shade=None, sep=False)
    elif look["outfit"] == "qipao":             # 立ち襟（縁が水色）
        c.add(c.poly([T(18.0, -2.2), T(18.0, 1.6), T(15.4, 2.2), T(15.4, -2.8)]), "D", "d", shade=(1, 0))
        c.add(c.line([T(18.2, -2.2), T(18.2, 1.6)], 1), "L", "L", shade=None, sep=False)
    elif look["outfit"] == "tactical":          # 戦闘服の立ち襟
        c.add(c.poly([T(17.8, -2.2), T(17.8, 1.8), T(15.4, 2.4), T(15.4, -2.8)]), "D", "d", shade=(1, 0))
    elif look["outfit"] == "suit":              # 黒い高い襟（縁がライム）
        c.add(c.poly([T(17.8, -2.2), T(17.8, 1.6), T(15.4, 2.2), T(15.4, -2.8)]), "D", "d", shade=(1, 0))
        c.dot(*T(17.8, -2.0), "G")
    elif hd > 1 and look.get("dress_hd"):                                 # 白いチョーカー（黒い帯・金の音波の留め具）
        ch = c.limb(T(17.4, -1.6), T(17.4, 1.4), 1.1, 1.1)
        cid_ = c.add(ch, "L", "l", shade=(1, 0))
        c.paint(c.line([T(17.4, -2.6), T(17.4, 2.4)], 1) & ch, "O", on=cid_)
        c.dot(*T(17.2, -2.0), "G")
    else:                                       # レースの高い襟と光る耳飾り
        c.add(c.poly([T(17.8, -2.4), T(17.8, 1.8), T(15.2, 2.6), T(15.2, -3.0)]), "L", "l", shade=(1, 0))
        c.dot(*T(19.2, 1.6), "G")
        c.dot(*T(18.2, 1.8), "G")
    if look.get("saya"):                       # 腰の鞘（黒・金の金具）：後ろ下へ
        a0 = T(5.2, -3.6)
        ang = -p["lean"] + 22
        c.add(c.line([a0, P(a0, 19, ang)], 2), "e", "e", shade=None, sep=False)
        c.dot(*a0, "Y")
        c.dot(*P(a0, 18.5, ang), "Y")
        if hd > 1 and p.get("sheathed") and look.get("weapon") == "katana":   # 納めた刀の柄が鞘口から前へ出る
            katana_hd(c, P(a0, -1.5, ang), dict(p, sw=ang, blen=0.0), hand=False)
    _, _, fhand = arm(T(13.2, -0.6), p["f_up"], p["f_low"], True)
    if look.get("weapon") in ("baton", "knife"):   # 兵士の電撃警棒（先が赤く光る）・大型ナイフ
        sw = p.get("sw")
        if sw is None:
            sw = p["f_low"] + 80
        if look["weapon"] == "baton":
            butt = P(fhand, -2.4, sw)
            tip = P(fhand, 12.5, sw)
            c.add(c.line([butt, tip], 1), "e", "e", shade=None, sep=False)
            c.add(c.line([P(fhand, 3.0, sw), P(fhand, 11.0, sw)], 1), "O", "O", shade=None, sep=False)
            c.dot(*tip, "a")
            c.dot(*P(fhand, 11.4, sw), "A")
        else:
            butt = P(fhand, -2.4, sw)
            guard = P(fhand, 1.6, sw)
            tip = P(guard, 8.5, sw)
            c.add(c.line([butt, guard], 1), "e", "e", shade=None, sep=False)
            c.add(c.line([P(guard, 1.0, sw + 90), P(guard, 1.0, sw - 90)], 1), "o", "o", shade=None, sep=False)
            c.add(c.line([P(guard, 0.6, sw), tip], 1), "B", "B", shade=None, sep=False)
            c.add(c.line([P(P(guard, 0.6, sw), 0.9, sw + 90), P(tip, 0.4, sw + 90)], 1), "V", "V", shade=None, sep=False)
        c.add(c.ellipse(fhand[0], fhand[1], 1.3, 1.3), "E", "e", shade=None)
    if look.get("weapon") == "spear":          # 雷槍：sw＝穂先の向き。黒い柄に金の稲妻の筋、金と白のぎざぎざの穂
        spear(c, fhand, p)
    if look.get("weapon") == "katana" and hd > 1:
        if not p.get("sheathed"):
            katana_hd(c, fhand, p)
    elif look.get("weapon") == "katana":       # 刀：前の手で握る。sw＝刃の向き（度、0＝後ろ・90＝下・180＝前・270＝上）
        sw = p.get("sw", p["f_low"] + 80)
        butt = P(fhand, -3.2, sw)
        guard = P(fhand, 1.6, sw)
        tip = P(guard, 19.0, sw)
        c.add(c.line([butt, guard], 1), "e", "e", shade=None, sep=False)
        c.dot(*butt, "T")
        tas = [P(butt, 1.0, 90 + (sw - 90) * 0.15), P(butt, 2.2, 92 + (sw - 90) * 0.1), P(butt, 3.4, 94)]
        c.add(c.line([butt] + tas, 1), "T", "T", shade=None, sep=False)
        c.add(c.line([P(guard, 1.2, sw + 90), P(guard, 1.2, sw - 90)], 1), "Y", "Y", shade=None, sep=False)
        mid = P(guard, 12.0, sw - 1.5)
        c.add(c.line([P(guard, 0.6, sw), mid, tip], 1), "B", "B", shade=None, sep=False)
        c.add(c.line([P(P(guard, 0.6, sw), 0.9, sw + 90), P(mid, 0.9, sw + 90), P(tip, 0.4, sw + 90)], 1), "V", "V",
              shade=None, sep=False)
        c.add(c.ellipse(fhand[0], fhand[1], 1.3, 1.3), "S", "s", shade=None)
    return c.image()


def spear(c, fhand, p):
    """雷槍（雷神ノア）。柄の後ろ端は手から 12、穂先は手から 20。光る（"B" 白・"Y" 金・"y" 濃い金）"""
    if p.get("no_spear"):
        return
    sw = p.get("sw")
    if sw is None:
        sw = p["f_low"] + 80
    butt = P(fhand, -12.0, sw)
    neck = P(fhand, 14.0, sw)
    c.add(c.line([butt, neck], 1), "e", "e", shade=None, sep=False)
    for k in range(0, 24, 3):                                  # 柄に走る金の稲妻の筋（ぎざぎざ）
        q = P(butt, 1.0 + k, sw)
        c.dot(*P(q, 0.0 if (k // 3) % 2 else 0.4, sw + 90), "y" if k % 2 else "Y")
    c.dot(*butt, "Y")
    c.dot(*P(butt, -1.0, sw), "y")
    c.add(c.line([P(neck, 1.4, sw + 90), P(neck, 1.4, sw - 90)], 1), "Y", "Y", shade=None, sep=False)   # 口金
    tip = P(neck, 8.5, sw)
    head = [P(neck, 0.6, sw + 90), P(P(neck, 2.6, sw), 1.9, sw + 90), P(P(neck, 4.0, sw), 0.6, sw + 90),
            P(P(neck, 5.2, sw), 1.5, sw + 90), tip, P(P(neck, 5.6, sw), 1.2, sw - 90), P(P(neck, 3.6, sw), 0.3, sw - 90),
            P(P(neck, 2.2, sw), 1.6, sw - 90), P(neck, 0.6, sw - 90)]
    hid = c.add(c.poly(head), "Y", "y", shade=None, sep=False)
    c.paint(c.line([P(neck, 0.8, sw), P(neck, 7.2, sw)], 1) & c.poly(head), "B", on=hid)   # 刃の芯は白く光る
    c.add(c.ellipse(fhand[0], fhand[1], 1.3, 1.3), "E", "e", shade=None)                   # 黒い手袋


def sakura(c, q, mask, pid, petal="n", core="Y"):
    """HD の小さな桜（1/2 ドット）：4 枚の花びら＋金のしべ。mask の中だけに描く"""
    X = int(round((q[0] + c.ox) * c.s))
    Y = int(round((q[1] + c.oy) * c.s))
    for dx, dy, k in ((0, -1, petal), (-1, 0, petal), (1, 0, petal), (0, 1, petal), (0, 0, core), (1, 1, petal)):
        x, y = X + dx, Y + dy
        if 0 <= y < c.h and 0 <= x < c.w and mask[y, x] and c.pid[y, x] == pid:
            c.col[y, x] = k


def katana_hd(c, fhand, p, hand=True):
    """HD の刀：鍔（金の楕円）・柄巻（紺と黒の菱）・房・刃（峰は鋼、刃先は白、切っ先に光）。
    blen＝鞘から出ている刃の長さ（納刀の演出用、既定 19）"""
    sw = p.get("sw", p["f_low"] + 80)
    blen = p.get("blen", 19.0)
    s = c.s
    butt = P(fhand, -3.6, sw)
    guard = P(fhand, 1.5, sw)
    # 柄：2 画素幅の黒、菱形の柄巻
    c.add(c.limb(butt, guard, 0.55, 0.55), "e", "e", shade=None, sep=False, hi=False)
    n = 5
    for k in range(n):
        q = P(butt, 0.6 + k * (4.4 / n), sw)
        c.dot(*q, "T") if k % 2 == 0 else None
    c.dot(*butt, "Y")                                          # 柄頭の金具
    # 房（青い組紐）：柄頭から下へ垂れて揺れる
    tas = [P(butt, 1.0, 90 + (sw - 90) * 0.15), P(butt, 2.4, 92 + (sw - 90) * 0.1), P(butt, 3.8, 95)]
    c.add(c.line([butt] + tas, 1), "T", "T", shade=None, sep=False, hi=False)
    c.add(c.ellipse(tas[-1][0], tas[-1][1] + 0.5, 0.6, 0.9), "T", "l", shade=None, sep=False, hi=False)
    if blen > 0.3:
        tip = P(guard, min(19.0, blen + 0.6), sw)
        # 刃：峰（後ろ側）は鋼、刃先側は白。2 画素幅、切っ先は細る
        nx = math.cos(math.radians(sw + 90)) * 0.5
        ny = math.sin(math.radians(sw + 90)) * 0.5
        bl = c.poly([(guard[0] + nx, guard[1] + ny), (tip[0] + nx * 0.3, tip[1] + ny * 0.3), tip,
                     (tip[0] - nx * 0.3, tip[1] - ny * 0.3), (guard[0] - nx, guard[1] - ny)])
        bl |= c.line([guard, tip], 1)
        bid = c.add(bl, "V", "v", shade=None, sep=False, hi=False)
        edge = c.line([P(guard, 0.4, sw - 90), P(tip, 0.1, sw - 90)], 1)
        c.paint(edge & bl, "B", on=bid)
        spine = c.line([P(guard, 0.45, sw + 90), P(tip, 0.1, sw + 90)], 1)   # 峰は濃い鋼（白い服の上でも刃が読める）
        c.paint(spine & bl & ~edge, "v", on=bid)
        if blen >= 18.5:                                       # 切っ先のきらめき
            c.dot(*P(tip, -0.6, sw), "B")
    # 鍔：刃に直交する金の楕円（はばき＝金の小片）
    g1, g2 = P(guard, 1.3, sw + 90), P(guard, 1.3, sw - 90)
    c.add(c.limb(g1, g2, 0.65, 0.65), "Y", "g", shade=(1, 1), sep=False, hi=False)
    if hand:
        c.add(c.ellipse(fhand[0], fhand[1], 1.3, 1.3), "S", "s", shade=(1, 1), hi=False)


# ---------------------------------------------------------------- 夕斗 HD（設定資料の衣装）
def _band(c, T, d0, d1, s0, s1, wav, cf, k0, k1):
    """羽織の裾の紺の雲柄：d0〜d1（体の軸）・横 s0〜s1 の帯。上の縁は波打つ"""
    pts = []
    n = 6
    for i in range(n + 1):
        sd = s0 + (s1 - s0) * i / n
        pts.append(T(d0 + math.sin(i * 1.9) * wav, sd + cf * k0))
    pts += [T(d1, s1 + cf * k1), T(d1, s0 + cf * k1)]
    return c.poly(pts)


def haori_back_hd(c, T, cf):
    """後ろ身頃：ふくらはぎまでの白い羽織。裾は紺の雲柄の帯に白い桜、縁に青い裏地がのぞく"""
    hb = c.poly([T(15, 3.6), T(9, 5.8 + cf * 0.3), T(-2, 7.4 + cf * 0.7), T(-12, 8.6 + cf * 1.2), T(-21, 9.8 + cf * 1.7),
                 T(-23, 7.0 + cf * 1.7), T(-22.6, 3.0 + cf * 1.5), T(-20, 0.6 + cf * 1.2), T(-8, 0.6 + cf * 0.5), T(2, 2.0)])
    hid = c.add(hb, "J", "j", shade=(1, 0))
    band = _band(c, T, -14.5, -24, 0.0, 10.5, 1.4, cf, 1.3, 1.7) & hb
    c.paint(band, "n", on=hid)
    c.paint(c.line([T(-15, 1 + cf * 1.3), T(-17.5, 6 + cf * 1.5)], 1) & band, "N", on=hid)
    for d_, s_ in ((-18.5, 3.0), (-20.5, 7.6)):
        stamp_mask(c, T(d_, s_ + cf * 1.5), BIG_SAKURA, hb, hid, key={"n": "J"})
    pattern(c, T, hb, hid, [(-5, 5.4, "s"), (-10.5, 7.2, "c"), (3, 4.6, "s")], cf)
    c.paint(c.line([T(-22.6, 3.0 + cf * 1.5), T(-23, 7.0 + cf * 1.7), T(-21, 9.8 + cf * 1.7)], 1) & hb, "L", on=hid)
    return hid


BIG_SAKURA = ["..n..", "nnnnn", ".nYn.", "nn.nn"]


def stamp_mask(c, q, rows, mask, pid, key=None):
    """1/2 ドットの小さな模様を q を中心に押す（mask・pid の中だけ）。key で色を差し替え"""
    X = int(round((q[0] + c.ox) * c.s)) - len(rows[0]) // 2
    Y = int(round((q[1] + c.oy) * c.s)) - len(rows) // 2
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch == ".":
                continue
            x, y = X + i, Y + j
            if 0 <= y < c.h and 0 <= x < c.w and mask[y, x] and c.pid[y, x] == pid:
                c.col[y, x] = (key or {}).get(ch, ch)


def cloud(c, T, d, sd, r, mask, pid, col="n"):
    """紺の雲（渦巻き）の線：中心 T(d, sd)、半径 r"""
    pts = []
    for k in range(14):
        a = k / 13 * 5.2
        rr = r * (1 - k / 16)
        pts.append(T(d + math.sin(a) * rr, sd + math.cos(a) * rr))
    c.paint(c.line(pts, 1) & mask, col, on=pid)


def pattern(c, T, mask, pid, spots, cf):
    """白地に紺の大きめの桜と雲の渦"""
    for k, (d, sd, kind) in enumerate(spots):
        q = T(d, sd + cf * (0.2 + 0.05 * max(0.0, -d)))
        if kind == "s":
            stamp_mask(c, q, BIG_SAKURA, mask, pid)
        else:
            cloud(c, T, d, sd + cf * (0.2 + 0.05 * max(0.0, -d)), 1.4, mask, pid)


def haori_sleeve_hd(c, el, wr, a_low, base, shd, front):
    """羽織の袖：前腕の下に四角い袖が重さで垂れる。袖口から青い裏地、白地に紺の桜"""
    ax, ay = wr[0] - el[0], wr[1] - el[1]
    L_ = math.hypot(ax, ay) or 1
    nx, ny = -ay / L_, ax / L_
    sag = 7.5 if front else 6.5
    top_e = (el[0] - nx * 1.6, el[1] - ny * 1.6)
    top_w = (wr[0] - nx * 2.2 + ax / L_ * 0.6, wr[1] - ny * 2.2 + ay / L_ * 0.6)
    bot_w = (wr[0] + nx * 2.2 + ax / L_ * 0.6, wr[1] + ny * 2.2 + ay / L_ * 0.6)
    low_w = (max(top_w[1], bot_w[1]) + sag)
    pts = [top_e, top_w, bot_w, (wr[0] + ax / L_ * 0.2, low_w), (el[0] - ax / L_ * 1.2, max(el[1], wr[1]) + sag - 0.6),
           (el[0] + nx * 1.6, el[1] + ny * 1.6)]
    m = c.poly(pts) | c.limb(el, wr, 1.9, 2.2)
    sid = c.add(m, base, shd, shade=(1, 1))
    # 袖口（手首の側の縁）：青い裏地
    c.paint(c.line([top_w, bot_w, (wr[0] + ax / L_ * 0.2, low_w)], 2) & m, "L" if front else "l", on=sid)
    # 袖の下の縁と、腕との境の折り目
    c.paint(c.line([(wr[0] + ax / L_ * 0.2, low_w), (el[0] - ax / L_ * 1.2, max(el[1], wr[1]) + sag - 0.6)], 1) & m, shd, on=sid)
    c.paint(c.line([P(el, 0.5, a_low + 90), P(wr, 1.6, a_low + 90)], 1) & m, shd, on=sid)
    if front:
        mx, my = (el[0] + wr[0]) / 2, (max(el[1], wr[1]) + low_w) / 2 + 0.5
        stamp_mask(c, (mx - ax / L_ * 0.8, my), BIG_SAKURA, m, sid)
        stamp_mask(c, (mx + ax / L_ * 2.4, my + 2.6), ["n.n", ".Y.", "n.n"], m, sid)


def kimono_front_hd(c, T, cf, torso, tid):
    """羽織を肩から着た姿：手前の身頃が肩からふくらはぎまで覆い、前は開いて黒い上衣と帯がのぞく。
    開きの縁に紺の襟（えり）。白地に紺の桜と雲。帯の結びから青い房 2 本、胸に金の飾り鎖と羽織紐"""
    # 開いた前からのぞく帯（紺地に金の組紐）
    obi = c.poly([T(7.2, -4.8), T(7.2, 0.6), T(1.8, 0.6), T(1.8, -4.4)])
    oid = c.add(obi, "l", "n", shade=(1, 0))
    for d_ in (6.0, 3.2):
        c.paint(c.line([T(d_, -4.8), T(d_, 0.6)], 1) & obi, "G", on=oid)
    c.paint(c.line([T(4.6, -4.8), T(4.6, 0.6)], 1) & obi, "L", on=oid)
    # 手前の身頃（肩から裾まで）
    edge = [T(17.4, -0.4), T(12, -0.6), T(6, -0.4), T(-4, -1.0 + cf * 0.2), T(-14, -2.4 + cf * 0.5),
            T(-22.6, -3.6 + cf * 0.8)]
    hem = [T(-23.6, -2.0 + cf * 1.0), T(-23.6, 4.0 + cf * 1.4), T(-22.0, 8.6 + cf * 1.6)]
    back = [T(-10, 6.6 + cf * 0.9), T(0, 5.4 + cf * 0.4), T(8, 4.6), T(14.5, 4.0), T(17.0, 2.6)]
    hf = c.poly(edge + hem + back)
    fid = c.add(hf, "J", "j", shade=(1, 0))
    # 裾の紺の雲柄の帯と、裾の縁の青い裏地
    band = _band(c, T, -16.5, -25, -5.0, 9.0, 1.3, cf, 1.0, 1.5) & hf
    c.paint(band, "n", on=fid)
    for d_, s_ in ((-20.0, -1.0), (-21.0, 3.4), (-19.4, 6.8)):
        stamp_mask(c, T(d_, s_ + cf * 1.2), BIG_SAKURA, hf, fid, key={"n": "J"})
    c.paint(c.line(hem, 1) & hf, "L", on=fid)
    pattern(c, T, hf, fid, [(10.5, 2.2, "s"), (2.0, 3.0, "c"), (-4.5, 1.6, "s"), (-10.0, 4.4, "s"), (-12.5, 0.6, "c"),
                            (5.0, 1.0, "s"), (-1.0, 5.0, "s")], cf)
    # 背中の縫い目の影（身頃の奥の縁）
    c.paint(c.line(back, 1) & hf, "j", on=fid)
    # 開きの縁の紺の襟（首から裾まで太く）
    eri = c.line(edge, 2) & hf
    c.paint(eri, "n", on=fid)
    c.paint(c.line([P(q, 0.5, 0) for q in edge], 1) & eri, "l", on=fid)
    # 金の飾り鎖（肩から胸へ 2 本）と羽織紐（青い玉）
    for off in (0.0, 1.4):
        pts = [T(15.0 - off * 0.4, 0.4), T(12.0 - off, -1.6), T(8.8 - off, -3.0), T(7.6, -3.8)]
        c.add(c.line(pts, 1), "Y", "Y", shade=None, sep=False, hi=False)
    c.add(c.ellipse(*T(10.6, -2.8), 0.8, 0.8), "L", "l", shade=(1, 1), sep=False, hi=False)
    c.dot(*T(14.8, -1.8), "G")
    # 房：帯の結びから膝下まで 2 本（金の房頭）
    knot = T(3.6, -5.0)
    for k_, (d_, s_) in enumerate(((-11.5, -6.6), (-9.0, -5.0))):
        end = T(d_, s_ + cf * (0.6 + 0.2 * k_))
        c.add(c.line([knot, P(knot, 3.0, 90), end], 1), "L", "L", shade=None, sep=False, hi=False)
        c.add(c.limb(P(end, -2.8, 90), end, 0.6, 1.0), "L", "l", shade=(1, 0), sep=False, hi=False)
        c.dot(*P(end, -3.0, 90), "Y")
    c.add(c.ellipse(knot[0], knot[1], 1.1, 0.8), "Y", "g", shade=(1, 1), sep=False, hi=False)
    c.dot(*knot, "L")


def hakama_hd(c, hipj, knee, ankle, th, sh, front):
    """ふくらんだ黒い袴を足首の上で絞り、金の縁取りの黒いブーツ（すねの中ほどまで）"""
    e1, e2 = ("E", "e") if front else ("e", "e")
    top = P(knee, SHIN * 0.50, sh)
    c.add(c.limb(top, ankle, 1.9, 1.6), e1, e2, shade=(1, 0))
    boot = c.poly([(ankle[0] + 1.6, ankle[1] - 1.0), (ankle[0] + 1.8, ankle[1] + 2.0),
                   (ankle[0] - 3.6, ankle[1] + 2.0), (ankle[0] - 3.4, ankle[1] + 0.4), (ankle[0] - 0.8, ankle[1] - 1.0)])
    bid = c.add(boot, e1, e2, shade=(0, 1))
    c.add(c.line([(ankle[0] + 1.8, ankle[1] + 2.2), (ankle[0] - 3.6, ankle[1] + 2.2)], 1), "Y" if front else "g", "g",
          shade=None, sep=False, hi=False)                     # 靴底の金の縁
    c.paint(c.line([P(top, 1.9, sh + 90), P(top, 1.9, sh - 90)], 1), "Y" if front else "g", on=None)
    c.dot(*P(ankle, -1.4, sh), "Y" if front else "g")
    hem = P(knee, SHIN * 0.70, sh)
    cuff = P(knee, SHIN * 0.78, sh)
    k1, k2 = ("K", "k") if front else ("k", "k")
    hid = c.add(c.limb(hipj, knee, 3.4, 3.9) | c.limb(knee, hem, 3.9, 4.2) | c.limb(hem, cuff, 4.0, 2.2), k1, k2, shade=(1, 0))
    # ひだ（紺の線）と絞り口のしわ
    c.paint(c.line([P(hipj, 1.2, th + 90), P(knee, 1.6, th + 90), P(hem, 1.8, sh + 90)], 1), "Q", on=hid)
    c.paint(c.line([P(hipj, 1.4, th - 90), P(knee, 0.8, th - 90), P(hem, 0.4, sh - 90)], 1), "Q" if front else "k", on=hid)
    for f_ in (-1.2, 0.4, 1.8):
        c.paint(c.line([P(cuff, f_, sh + 90), P(P(cuff, -1.6, sh), f_ * 1.6, sh + 90)], 1), "k", on=hid)
    return knee, ankle


# ---------------------------------------------------------------- しずく HD（設定資料の衣装）
def legs_thigh_hd(c, hipj, knee, ankle, th, sh, front):
    """素肌の太もも → レースの縁の白いニーハイ（金のガーターと星のチャーム）→ 白い厚底ブーツ（黒い底・金の靴ひも）"""
    S_, K_ = ("S", "K") if front else ("s", "k")
    mid = P(hipj, THIGH * 0.60, th)
    c.add(c.limb(hipj, mid, 2.0, 1.8), S_, "s", shade=(1, 0))
    kid = c.add(c.limb(mid, knee, 1.8, 1.5) | c.limb(knee, ankle, 1.5, 1.0), K_, "k", shade=(1, 0))
    c.paint(c.line([P(knee, 1.0, sh), P(knee, 6.0, sh)], 1) & c.limb(knee, ankle, 0.5, 0.4), "Q" if front else "k", on=kid)
    lace = c.limb(P(mid, -0.4, th), P(mid, 0.9, th), 2.2, 2.1)
    lid = c.add(lace, "L" if front else "l", "l", shade=(1, 0), hi=False)
    c.paint(c.line([P(P(mid, 0.9, th), 2.0, th + 90), P(P(mid, 0.9, th), 2.0, th - 90)], 1) & lace, "l", on=lid)
    if front:                                   # 金のガーターと星のチャーム
        g0 = P(P(mid, -0.4, th), 1.2, th + 90)
        c.add(c.line([g0, P(P(hipj, 1.0, th), 1.4, th + 90)], 1), "G", "G", shade=None, sep=False, hi=False)
        c.dot(*P(g0, 0.6, th), "G")
    # 厚底ブーツ
    E_ = "E" if front else "j"
    top = P(knee, SHIN * 0.50, sh)
    bid = c.add(c.limb(top, ankle, 2.0, 1.8), E_, "j", shade=(1, 0))
    c.add(c.limb(P(top, -0.2, sh), P(top, 0.5, sh), 2.2, 2.2), E_, "j", shade=(1, 0), hi=False)
    foot = c.poly([(ankle[0] + 1.8, ankle[1] - 1.0), (ankle[0] + 1.9, ankle[1] + 1.6),
                   (ankle[0] - 3.8, ankle[1] + 1.6), (ankle[0] - 3.8, ankle[1] + 0.2), (ankle[0] - 0.8, ankle[1] - 1.2)])
    c.add(foot, E_, "j", shade=(0, 1))
    sole = c.poly([(ankle[0] + 2.0, ankle[1] + 1.4), (ankle[0] + 2.0, ankle[1] + 3.0), (ankle[0] - 4.0, ankle[1] + 3.0),
                   (ankle[0] - 4.2, ankle[1] + 1.4)])
    c.add(sole, "e", "e", shade=None, hi=False)
    c.paint(c.line([(ankle[0] + 2.0, ankle[1] + 1.4), (ankle[0] - 4.2, ankle[1] + 1.4)], 1) & sole, "G" if front else "g", on=None)
    for k in range(3):                           # 金の靴ひも（前の縁）
        c.dot(*P(P(top, 0.8 + k * 1.6, sh), 1.2, sh + 90), "G" if front else "g")
    return knee, ankle


def puff_sleeve_hd(c, sh, el, wr, a_up, a_low, front):
    """肩を出した大きな白いキルトの袖：上の縁にふわふわの毛、ひし形のキルト、黒いベルトと金の星、手首に広い袖口"""
    S_ = "S" if front else "s"
    c.add(c.limb(sh, P(sh, 2.6, a_up), 1.7, 1.6), S_, "s", shade=(1, 1))          # 出した肩
    a = P(sh, 2.4, a_up)
    puff = c.limb(a, el, 2.8, 4.0) | c.limb(el, P(wr, -0.6, a_low), 4.0, 3.2)
    J_, j_ = ("J", "j") if front else ("j", "j")
    pid = c.add(puff, J_, j_, shade=(1, 1))
    # キルト：ひし形の格子（1/2 ドットの線）
    xs = [a[0], el[0], wr[0]]
    ys = [a[1], el[1], wr[1]]
    x0, x1, y0, y1 = min(xs) - 5, max(xs) + 5, min(ys) - 5, max(ys) + 5
    for k in range(-6, 7):
        o = k * 2.6
        c.paint(c.line([(x0, y0 + o), (x1, y0 + o + (x1 - x0))], 1) & puff, j_ if front else "k", on=pid)
        c.paint(c.line([(x0, y1 + o), (x1, y1 + o - (x1 - x0))], 1) & puff, j_ if front else "k", on=pid)
    # ふわふわの縁（上の口）
    for k in range(5):
        q = P(P(a, -0.2, a_up), (k - 2) * 1.3, a_up + 90)
        c.add(c.ellipse(q[0], q[1], 0.9, 0.9), "L" if front else "l", "l", shade=None, sep=False, hi=False)
    # 黒いベルトと金の星の留め具
    bq = P(el, 0.6, a_low)
    nx, ny = math.cos(math.radians(a_low + 90)), math.sin(math.radians(a_low + 90))
    belt = c.line([(bq[0] + nx * 4.2, bq[1] + ny * 4.2), (bq[0] - nx * 4.2, bq[1] - ny * 4.2)], 2) & puff
    c.paint(belt, "O" if front else "o", on=pid)
    if front:
        st = (bq[0] - nx * 1.6, bq[1] - ny * 1.6)
        X = int(round((st[0] + c.ox) * c.s))
        Y = int(round((st[1] + c.oy) * c.s))
        for dx, dy, k in ((0, -2, "G"), (0, -1, "G"), (-1, 0, "G"), (0, 0, "Y"), (1, 0, "G"), (0, 1, "G"), (0, 2, "G"),
                          (-2, 0, "G"), (2, 0, "G"), (1, 1, "g"), (-1, -1, "g")):
            c.px(X + dx, Y + dy, k)
        dm = P(P(el, -3.0, a_up), 1.4, a_up - 90)      # ひし形の金の飾り
        X = int(round((dm[0] + c.ox) * c.s))
        Y = int(round((dm[1] + c.oy) * c.s))
        for dx, dy in ((0, -2), (-1, -1), (1, -1), (-2, 0), (2, 0), (-1, 1), (1, 1), (0, 2)):
            c.px(X + dx, Y + dy, "g")
        c.px(X, Y, "G")
    # 手首の広い袖口
    cuff = c.limb(P(wr, -1.4, a_low), P(wr, -0.2, a_low), 2.9, 2.9)
    cid = c.add(cuff, J_, j_, shade=(1, 1), hi=False)
    c.paint(c.line([P(P(wr, -0.2, a_low), 2.9, a_low + 90), P(P(wr, -0.2, a_low), 2.9, a_low - 90)], 1) & cuff,
            "L" if front else "l", on=cid)


def skirt_hd(c, T, cf):
    """白いフリルのミニスカート（2 段のフリル・波形の裾・縦のレース）"""
    sk = c.poly([T(4.5, -4.4), T(4.5, 4.6), T(-1.5, 8.0 + cf * 0.5), T(-7.0, 8.6 + cf * 0.9),
                 T(-8.0, 0.5 + cf * 0.4), T(-7.0, -6.8), T(-1.0, -6.0)])
    sid = c.add(sk, "D", "d", shade=(2, 1))
    for sd in (-3.0, 0.5, 4.0):                               # 縦のレースの線
        c.paint(c.line([T(3.0, sd * 0.8), T(-5.5, sd * 1.25 + cf * 0.4)], 1) & sk, "l", on=sid)
    c.paint(c.line([T(-3.2, -6.4), T(-3.6, 8.2 + cf * 0.6)], 1) & sk, "d", on=sid)      # 1 段目の縁
    hem = []
    for k in range(9):                                       # 波形の裾のフリル
        sd = -7.2 + k * 2.0
        hem.append(c.ellipse(*T(-7.4 - (k % 2) * 0.5, sd + cf * 0.85), 1.2, 1.2))
    m = hem[0]
    for h_ in hem[1:]:
        m = m | h_
    fid = c.add(m, "L", "l", shade=(1, 1), hi=False)
    c.paint(c.line([T(-6.4, -7.0 + cf * 0.4), T(-6.4, 8.6 + cf * 0.9)], 1) & m, "l", on=fid)


def bodice_hd(c, T, torso, tid):
    """肩と胸元は素肌、胸から下は白いドレス：胸の縁にフリル、縦のレース、胸元に黒いリボン"""
    c.paint(c.poly([T(16.5, -3.6), T(16.5, 3.6), T(12.4, 3.8), T(11.6, -4.6)]) & torso, "S", on=tid)
    c.paint(c.line([T(12.0, 3.4), T(11.6, -4.6)], 2) & torso, "L", on=tid)          # 胸の縁のフリル
    for sd in (-2.2, 0.6, 2.6):
        c.paint(c.line([T(11.0, sd), T(3.0, sd)], 1) & torso, "d", on=tid)
    c.paint(c.line([T(10.8, -1.0), T(3.0, -1.4)], 1) & torso, "l", on=tid)
    # 黒いリボン（胸元の前）
    b = T(10.6, -4.0)
    X = int(round((b[0] + c.ox) * c.s))
    Y = int(round((b[1] + c.oy) * c.s))
    for j_, row in enumerate(["OO.OO", "OOOOO", ".OoO.", ".O.O.", "O...O"]):
        for i_, ch in enumerate(row):
            if ch != ".":
                c.px(X - 2 + i_, Y - 1 + j_, ch)
