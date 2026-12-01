# -*- coding: utf-8 -*-
"""白緋（シラヒ）：白狐の巫女。右向き。原点 = 足元中央。"""
import math
from engine import Canvas, rot

W, H = 96, 96          # 1フレームの作業サイズ
OX, OY = 44, 90        # 原点の位置（足元）


def sleeve(cv, shoulder, ang, length, drape, ramp="white", cord=True):
    """巫女の広い袖。ang=腕の向き（0=右, +=下）。袖の下側は重力で垂れる。"""
    d = (math.cos(ang), math.sin(ang))
    n = (-d[1], d[0])
    if n[1] < 0:            # n は常に「下側」を向くように
        n = (-n[0], -n[1])
    sx, sy = shoulder
    ex, ey = sx + d[0] * length, sy + d[1] * length
    w = 4
    top_s = (sx - n[0] * 3, sy - n[1] * 3)
    top_e = (ex - n[0] * w, ey - n[1] * w)
    cuf_b = (ex + n[0] * w, ey + n[1] * w)
    bot_e = (cuf_b[0] - d[0] * 1, cuf_b[1] + drape)
    bot_m = ((sx + ex) / 2 + n[0] * w - d[0] * 1, (sy + ey) / 2 + n[1] * w + drape * 0.8)
    bot_s = (sx + n[0] * 3, sy + n[1] * 3 + 1)
    m = cv.mask_poly([top_s, top_e, cuf_b, bot_e, bot_m, bot_s])
    cv.add(m, ramp, shade=3)
    r = cv.lines
    # 袖口の内側（暗い開口部）
    cv.paint(cv.mask_line([top_e, cuf_b], 2) & m, "white3")
    # 布のたるみ
    cv.paint(cv.mask_line([(sx + n[0] * 1, sy + n[1] * 1 + 1), (bot_m[0], bot_m[1] - 2)], 1) & m, "white2")
    if cord:  # 袖の下端に通した緋の紐
        cv.paint(cv.mask_line([(bot_e[0], bot_e[1] - 1), (bot_m[0], bot_m[1] - 1)], 1) & m, "red1")
        cv.pixel(int(round(bot_e[0] - cv.ox * 0)), int(round(bot_e[1])), "red2")
    return (ex + d[0] * 1.5, ey + d[1] * 1.5)


def hand(cv, p, fist=False):
    x, y = p
    m = cv.mask_ellipse(x, y, 1.6, 1.6 if fist else 2.0)
    cv.add(m, "skin", shade=1, hi=0)


def draw(pose):
    """pose: dict
    t: 時間(揺れ) / bob: 上下 / lean: 前傾 / fa, ba: 前腕・後腕の角度
    face: normal|shout|hurt|smile|closed / ear: 耳の角度 / tail: 尻尾の振り
    """
    t = pose.get("t", 0.0)
    bob = pose.get("bob", 0)
    lean = pose.get("lean", 0)          # +で前のめり(右)
    fa = pose.get("fa", math.radians(80))
    ba = pose.get("ba", math.radians(100))
    face = pose.get("face", "normal")
    tail_sw = pose.get("tail", 0.0)
    hair_sw = pose.get("hair", 0.0)
    stance = pose.get("stance", 0)      # 足の開き

    cv = Canvas(W, H, OX, OY)
    up = -bob

    def L(x, y, k=1.0):
        """上に行くほど lean の影響が大きい"""
        return (x + lean * (-y / 50.0) * k, y + up * (1 if y < -26 else 0))

    # ---------------- 尻尾（いちばん後ろ）
    sw = tail_sw
    tail_pts = [L(-6, -27), L(-12, -24), L(-19, -26 + sw), L(-25, -32 + sw * 1.5),
                L(-29, -40 + sw * 2), L(-27, -50 + sw * 2.5), L(-24, -55 + sw * 2.5), L(-20, -51 + sw * 2.5), L(-17, -54 + sw * 2.5),
                L(-17, -46 + sw * 2), L(-15, -39 + sw), L(-11, -33), L(-6, -32)]
    tm = cv.mask_poly(tail_pts)
    cv.add(tm, "white", shade=3)
    tcx, tcy = L(-23, -45 + sw * 2.5)
    fl = int(pose.get("t", 0) * 3) % 2
    tip = cv.mask_poly([(tcx - 6, tcy + 3), (tcx - 5, tcy - 3), (tcx - 3 - fl, tcy - 7), (tcx - 1, tcy - 4),
                        (tcx + 1 + fl, tcy - 9), (tcx + 3, tcy - 4), (tcx + 6, tcy - 6 + fl), (tcx + 6, tcy + 2), (tcx, tcy + 5)])
    cv.paint(tip & tm, "red1")
    cv.paint(cv.mask_ellipse(tcx, tcy - 3, 3, 2) & tm, "red0")
    cv.paint(cv.mask_line([(tcx - 6, tcy + 3), (tcx + 6, tcy + 2)], 1) & tm, "red2")
    # 毛並み
    for k in range(3):
        fm = cv.mask_line([L(-14 - k * 3, -30 - k * 3 + sw), L(-18 - k * 3, -33 - k * 3 + sw)], 1)
        cv.paint(fm & tm, "white2")

    # ---------------- 後ろ髪
    hs = hair_sw
    hb = [L(-6, -64), L(-11, -60), L(-13, -52), L(-14 + hs * 0.5, -44),
          L(-16 + hs, -36), L(-15 + hs * 1.5, -30), L(-11 + hs, -31), L(-9 + hs * 0.5, -36),
          L(-6, -40), L(-2, -44), L(2, -52)]
    hbm = cv.mask_poly(hb)
    cv.add(hbm, "hair", shade=3)
    for k in range(3):
        sm = cv.mask_line([L(-9 - k, -52 + k * 2), L(-12 - k + hs, -38 + k * 2)], 1)
        cv.paint(sm & hbm, "white2")

    # ---------------- 後ろの袖（腕）
    bsh = L(-3, -41)
    bhand = sleeve(cv, bsh, ba, 9, 8, ramp=["white1", "white2", "white3", "white3"], cord=False)

    # ---------------- 足・下駄
    st = stance
    for fx in (-5 - st, 3 + st):
        cv.add(cv.mask_poly([(fx, -6), (fx + 4, -6), (fx + 4, -2), (fx, -2)]), "white", shade=1)
        cv.add(cv.mask_poly([(fx - 1, -2), (fx + 5, -2), (fx + 5, 0), (fx - 1, 0)]), "dark", hi=0, shade=0)

    # ---------------- 袴（緋袴）
    hk = [L(-8, -28), L(8, -28), L(11 + st, -10), L(12 + st, -5), L(-12 - st, -5), L(-10 - st, -12)]
    hkm = cv.mask_poly(hk)
    cv.add(hkm, "red", shade=3)
    for px_ in (-4, 1, 6):
        pl = cv.mask_line([L(px_ * 0.8, -26), (px_ * 1.25 + (st if px_ > 0 else -st) * 0.5, -6)], 1)
        cv.paint(pl & hkm, "red2")
    hem = cv.mask_line([(-12 - st, -6), (12 + st, -6)], 1)
    cv.paint(hem & hkm, "red2")

    # ---------------- 胴（白衣）
    tor = [L(-6, -42), L(6, -42), L(8, -34), L(9, -27), L(-9, -27), L(-8, -34)]
    tom = cv.mask_poly(tor)
    cv.add(tom, "white", shade=2)
    # 襟（右前に重なる）
    col1 = cv.mask_line([L(-2, -42), L(4, -33)], 2)
    cv.paint(col1 & tom, "teal1")
    col2 = cv.mask_line([L(4, -42), L(2, -36)], 1)
    cv.paint(col2 & tom, "teal2")
    chest = cv.mask_poly([L(-1, -42), L(3, -42), L(2, -38)])
    cv.paint(chest & tom, "skin1")
    # 帯
    ob = cv.mask_poly([L(-9, -30), L(9, -30), L(9, -26), L(-9, -26)])
    cv.add(ob, "teal", shade=1)
    knot = cv.mask_poly([L(-2, -30), L(2, -30), L(3, -25), L(1, -24), L(-1, -26)])
    cv.add(knot, ["red0", "red1", "red2", "red2"], shade=1)
    # 鈴
    bell = cv.mask_ellipse(*L(1, -22), 1.6, 1.6)
    cv.add(bell, "gold", shade=1)

    # ---------------- 首
    nk = cv.mask_poly([L(0, -47), L(4, -47), L(4, -41), L(0, -41)])
    cv.add(nk, ["skin1", "skin1", "skin2", "skin2"], shade=0, hi=0)

    # ---------------- 頭（大きめ・あごを前に）
    hx, hy = L(2, -56)
    head = cv.mask_ellipse(hx, hy, 10, 9) | cv.mask_poly(
        [(hx - 2, hy + 4), (hx + 9, hy + 2), (hx + 6, hy + 8), (hx + 3, hy + 9.5), (hx - 1, hy + 8)])
    cv.add(head, "skin", shade=1, hi=0)
    hs2 = hs * 0.4
    # 髪：頭頂〜後頭部を覆い、前髪はギザギザ
    hair_top = cv.mask_ellipse(hx - 1, hy - 2, 11.5, 10)
    bangs_pts = [(hx - 14, hy - 14), (hx + 13, hy - 14), (hx + 12, hy - 3),
                 (hx + 10, hy - 1), (hx + 9, hy - 4), (hx + 7, hy - 1), (hx + 5, hy - 4),
                 (hx + 3, hy - 2), (hx + 1, hy - 5), (hx - 1, hy - 1), (hx - 2, hy + 3),
                 (hx - 4, hy + 8), (hx - 14, hy + 10)]
    hm = hair_top & cv.mask_poly(bangs_pts)
    cv.add(hm, "hair", shade=2)
    shine = cv.mask_line([(hx - 8, hy - 5), (hx - 4, hy - 8), (hx + 2, hy - 9), (hx + 5, hy - 8)], 1)
    cv.paint(shine & hm, "white0")
    for a, b in (((hx - 5, hy - 2), (hx - 7, hy + 6)), ((hx + 4, hy - 8), (hx + 3, hy - 4)), ((hx + 9, hy - 7), (hx + 8, hy - 3))):
        cv.paint(cv.mask_line([a, b], 1) & hm, "white2")
    # 奥側の横髪（顔の輪郭の向こう）
    side = cv.mask_poly([(hx + 9, hy - 4), (hx + 12, hy - 3), (hx + 12 + hs2, hy + 6), (hx + 10 + hs2, hy + 10), (hx + 10, hy + 2)])
    cv.add(side, "hair", shade=1)
    # 手前の横髪（頬の横に垂れる）
    side2 = cv.mask_poly([(hx - 3, hy - 2), (hx, hy - 1), (hx - 1 + hs2, hy + 9), (hx - 3 + hs2, hy + 13), (hx - 4, hy + 6)])
    cv.add(side2, "hair", shade=2)

    # ---------------- 耳
    ear_a = pose.get("ear", 0.0)
    for (ex, ey, s) in ((hx - 7, hy - 7, 0.85), (hx + 3, hy - 9, 1.0)):
        tipv = rot((2, -10 * s), ear_a)
        e = cv.mask_poly([(ex - 4 * s, ey + 1), (ex + 4 * s, ey + 1), (ex + tipv[0], ey + tipv[1])])
        cv.add(e, "hair", shade=1)
        tipv2 = rot((1.2, -6 * s), ear_a)
        ei = cv.mask_poly([(ex - 1.5 * s, ey), (ex + 1.5 * s, ey), (ex + tipv2[0], ey + tipv2[1])])
        cv.paint(ei & e, "red2")

    # ---------------- 顔
    fx, fy = int(round(hx)), int(round(hy))
    K = {"o": "outline", "e": "eye", "i": "iris", "w": "white0", "r": "red1",
         "R": "red2", "s": "skin2", "p": "red0", "h": "skin1"}
    ex0, ex1 = fx + 1, fx + 7       # 手前の目 / 奥の目
    if face in ("normal", "shout"):
        cv.stamp(ex0 - 1, fy - 1, ["oooo", ".eiw", ".eii", "..i."], K)
        cv.stamp(ex1, fy - 1, ["oo", "ew", "ei"], K)
    elif face == "smile":
        cv.stamp(ex0 - 1, fy, [".oo.", "o..o"], K)
        cv.stamp(ex1, fy, ["oo", "..o"], K)
    elif face == "hurt":
        cv.stamp(ex0, fy - 1, ["o.o", ".o.", "o.o"], K)
        cv.stamp(ex1, fy, ["o", "o"], K)
    elif face == "closed":
        cv.stamp(ex0 - 1, fy + 1, ["oooo"], K)
        cv.stamp(ex1, fy + 1, ["oo"], K)
    # 隈取り：目尻から跳ねる緋の線
    cv.stamp(ex0 - 2, fy - 1, ["r", "r", "R"], K)
    cv.stamp(ex1 + 2, fy - 2, ["r"], K, only_on_parts=True)
    cv.stamp(ex0 - 1, fy + 4, ["rr"], K)
    # 額の紋：狐火のしずく
    cv.stamp(fx + 2, fy - 7, [".p", "pr", "rp", ".r"], K, only_on_parts=True)
    # 口
    if face == "shout":
        cv.stamp(fx + 5, fy + 5, ["oo", "RR"], K)
    elif face == "hurt":
        cv.stamp(fx + 5, fy + 5, ["oo"], K)
    elif face == "smile":
        cv.stamp(fx + 5, fy + 5, ["o.", ".o"], K)
    else:
        cv.stamp(fx + 6, fy + 5, ["R"], K)

    # ---------------- 前の袖（腕）
    fsh = L(4, -41)
    fhand = sleeve(cv, fsh, fa, 10, 10, ramp=["white0", "white1", "white2", "white3"])
    hand(cv, fhand)

    img = cv.finish()
    return img, {"front_hand": (fhand[0] + OX, fhand[1] + OY),
                 "back_hand": (bhand[0] + OX, bhand[1] + OY)}
