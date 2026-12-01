# -*- coding: utf-8 -*-
"""白緋 v3：骨格から組む等身の高いキャラ（約6頭身・身長54ドット）。
横向きは左向き（顔が -x 側）。原点 = 足元中央（地面）。y は上がマイナス。
"""
import math
from flat import Flat

PAL = {
    "H": (242, 240, 252), "h": (178, 170, 208),   # 髪・耳・尻尾
    "S": (250, 222, 204), "s": (220, 164, 146),   # 肌
    "W": (255, 250, 238), "w": (214, 196, 186),   # 白衣
    "L": (236, 234, 240), "l": (176, 172, 190),   # 脚絆（すねの白布）
    "R": (222, 52, 60), "r": (150, 30, 62),       # 緋
    "T": (78, 170, 166), "t": (40, 104, 116),     # 青緑
    "D": (58, 44, 58), "d": (96, 74, 84),         # 草履・目
    "A": (240, 160, 48), "O": (255, 140, 64), "Y": (255, 230, 150),  # 目・炎
    "k": (58, 40, 58), "a": (240, 160, 48),
    "G": (248, 200, 80),
}

W, H, OX, OY = 96, 124, 50, 116   # 跳躍（腰の高さで表す）・振り上げた扇が切れないよう広め

D = math.radians


def P(a, length, ang):
    """a から角度 ang（0=右, 90=下）に length 進んだ点"""
    return (a[0] + math.cos(D(ang)) * length, a[1] + math.sin(D(ang)) * length)


# 標準の立ちポーズ（角度は度。0=右, 90=真下, 180=左）
STAND = dict(
    lean=0.0,          # 上体の傾き（+で前＝左へ）
    hip=(0.0, -25.0),  # 腰の位置
    # 前脚（手前・左寄り）と後脚
    f_thigh=103, f_shin=96, b_thigh=80, b_shin=86,
    # 前腕（手前）と後腕： 上腕・前腕
    f_up=104, f_low=140, b_up=94, b_low=120,
    head_tilt=0.0,
    hair=0.0, tail=0.0, ear=0.0,
    face="normal",
)


def draw(pose=None):
    p = dict(STAND)
    if pose:
        p.update(pose)
    c = Flat(W, H, OX, OY, PAL)
    lean = p["lean"]
    hx, hy = p["hip"]
    # 上体の軸：腰から上へ。lean だけ左に倒す
    up = D(-90 - lean)
    def T(d, side=0.0):
        """腰から上へ d、横へ side（+で後ろ＝右）"""
        return (hx + math.cos(up) * d + math.cos(up + D(90)) * side,
                hy + math.sin(up) * d + math.sin(up + D(90)) * side)

    waist = T(3)
    chest = T(9)
    shoulder = T(12)
    neck = T(14)
    head = T(20.2, 1.5)
    sh_f = T(11.5, -0.5)   # 前（手前）の肩
    sh_b = T(11.5, 1.0)

    hs = p["hair"]
    ts = p["tail"]

    # ======== 尻尾（いちばん後ろ）
    base = T(1.5, 3)
    tp = [base, (base[0] + 5, base[1] + 1), (base[0] + 10 + ts * 0.3, base[1] - 3 + ts * 0.2),
          (base[0] + 12 + ts * 0.6, base[1] - 10 + ts * 0.5), (base[0] + 10 + ts, base[1] - 17 + ts * 0.8)]
    tail = c.limb(tp[0], tp[1], 1.5, 3) | c.limb(tp[1], tp[2], 3, 4.2) | c.limb(tp[2], tp[3], 4.2, 3.8) | c.limb(tp[3], tp[4], 3.8, 2.2)
    tid = c.add(tail, "H", "h", shade=(1, 1))
    tip = c.ellipse(tp[4][0], tp[4][1] - 0.5, 3.2, 3.6) & tail
    c.paint(tip, "R", on=tid)
    c.paint(c.ellipse(tp[4][0] - 0.5, tp[4][1] - 1.0, 0.8, 1.6) & tail, "O", on=tid)
    fl = c.poly([(tp[4][0] - 2, tp[4][1] - 2), (tp[4][0] - 0.5, tp[4][1] - 6), (tp[4][0] + 1.5, tp[4][1] - 2)])
    c.add(fl, "R", "r", shade=None, sep=False)
    c.dot(tp[4][0] - 0.5, tp[4][1] - 3, "R")

    # ======== 後ろ髪
    hb = [(head[0] - 1, head[1] - 5), (head[0] + 3, head[1] - 3), (head[0] + 3.5, head[1] + 3),
          (shoulder[0] + 5 + hs * 0.4, shoulder[1] + 4), (waist[0] + 5 + hs, waist[1] + 1),
          (waist[0] + 3 + hs, waist[1] + 3), (waist[0] + 1 + hs * 0.8, waist[1] + 1),
          (chest[0] + 1, chest[1]), (neck[0] + 1, neck[1])]
    c.add(c.poly(hb), "H", "h", shade=(2, 0))

    # ======== 後ろの脚・腕
    def leg(hipj, th, sh, front):
        knee = P(hipj, 11, th)
        ankle = P(knee, 11, sh)
        # 脚絆（すね）
        calf = (knee[0] + (ankle[0] - knee[0]) * 0.35 + 0.4, knee[1] + (ankle[1] - knee[1]) * 0.35)
        m = c.limb(knee, calf, 1.5, 1.9) | c.limb(calf, ankle, 1.9, 1.0)
        c.add(m, "L" if front else "l", "l", shade=(1, 0))
        # 膝（肌）
        c.add(c.ellipse(knee[0], knee[1], 1.5, 1.5), "S" if front else "s", "s", shade=None)
        # 草履（つま先は左）
        # 足（足袋）と草履
        foot = c.poly([(ankle[0] + 1.2, ankle[1] - 1), (ankle[0] + 1.4, ankle[1] + 1.2),
                       (ankle[0] - 3.6, ankle[1] + 1.2), (ankle[0] - 3.2, ankle[1] + 0.2), (ankle[0] - 1, ankle[1] - 1)])
        c.add(foot, "L" if front else "l", "l", shade=(0, 1))
        c.add(c.line([(ankle[0] + 1.5, ankle[1] + 2), (ankle[0] - 4, ankle[1] + 2)], 1), "D", "D", shade=None)
        c.dot(ankle[0] - 1.8, ankle[1] + 0.3, "R")   # 鼻緒
        return knee, ankle

    hip_f = (hx - 0.8, hy + 0.5)
    hip_b = (hx + 1.2, hy + 0.5)
    kb, ab = leg(hip_b, p["b_thigh"], p["b_shin"], False)

    def arm(sh, a_up, a_low, front):
        el = P(sh, 6.5, a_up)
        wr = P(el, 6, a_low)
        # 腕（白衣の袖の中）
        armm = c.limb(sh, el, 1.6, 1.4) | c.limb(el, wr, 1.4, 1.2)
        c.add(armm, "W" if front else "w", "w", shade=(1, 1))
        # 広い袖：腕の「下・後ろ」側に長方形で垂れる
        ax, ay = wr[0] - el[0], wr[1] - el[1]
        L = math.hypot(ax, ay) or 1
        nx, ny = -ay / L, ax / L
        if nx * 0.4 + ny < 0:
            nx, ny = -nx, -ny
        sw = 4.5
        sm = c.poly([(sh[0] - nx * 1.2, sh[1] - ny * 1.2), (wr[0] - nx * 1.4, wr[1] - ny * 1.4),
                     (wr[0] + nx * sw, wr[1] + ny * sw + 1), (el[0] + nx * (sw + 0.5) - ax / L * 2, el[1] + ny * (sw + 0.5) + 1.5),
                     (sh[0] + nx * 2, sh[1] + ny * 2)])
        sid = c.add(sm | armm, "W" if front else "w", "w", shade=(1, 1))
        c.paint(c.line([(wr[0] + nx * sw, wr[1] + ny * sw + 1), (el[0] + nx * (sw + 0.5) - ax / L * 2, el[1] + ny * (sw + 0.5) + 1.5)], 1), "R", on=sid)
        c.paint(c.line([(wr[0] - nx * 1.4, wr[1] - ny * 1.4), (wr[0] + nx * sw, wr[1] + ny * sw + 1)], 1), "w", on=sid)
        hand = P(wr, 1.6, a_low)
        c.add(c.ellipse(hand[0], hand[1], 1.3, 1.3), "S" if front else "s", "s", shade=None)
        return el, wr, hand

    arm(sh_b, p["b_up"], p["b_low"], False)

    # ======== 袴（膝上丈）：ズボン状に左右の脚に沿う
    def panel(hipj, th, flare=4.6, length=9.2):
        dx_, dy_ = math.cos(D(th)), math.sin(D(th))
        nx_, ny_ = -dy_, dx_
        top = (hipj[0], hipj[1] - 2)
        end = (hipj[0] + dx_ * length, hipj[1] + dy_ * length)
        return c.poly([(top[0] - nx_ * 3.6, top[1] - ny_ * 3.6), (top[0] + nx_ * 3.6, top[1] + ny_ * 3.6),
                       (end[0] + nx_ * flare, end[1] + ny_ * flare), (end[0] - nx_ * flare, end[1] - ny_ * flare)]), top, end
    waist_blk = c.poly([T(4.2, -3.8), T(4.2, 3.4), (hx + 4.2, hy + 2.5), (hx - 4.6, hy + 2.5)])
    pb, tb, eb = panel(hip_b, p["b_thigh"])
    bid = c.add(pb | waist_blk, "R", "r", shade=(2, 1))
    c.paint(c.line([tb, eb], 1), "r", on=bid)
    pf, tf, ef = panel(hip_f, p["f_thigh"])
    fid = c.add(pf, "R", "r", shade=(1, 1))
    c.paint(c.line([(tf[0] - 1, tf[1]), (ef[0] - 1.2, ef[1])], 1), "r", on=fid)

    # ======== 前の脚
    leg(hip_f, p["f_thigh"], p["f_shin"], True)

    # ======== 胴（白衣）
    torso = c.poly([T(12.8, -3), T(12.8, 2.8), T(8, 3.4), T(3.5, 3), T(3.5, -3.2), T(7.5, -4.6), T(10.5, -4.4)])
    tid2 = c.add(torso, "W", "w", shade=(1, 0))
    # 襟（右前：首の前から斜めに帯へ）
    c.paint(c.line([T(13, -0.5), T(9.5, -3.2), T(5.5, -3.6)], 1), "T", on=tid2)
    c.paint(c.line([T(13, 0.6), T(10, -2.2)], 1), "t", on=tid2)
    # 帯
    obi = c.poly([T(5.8, -3.6), T(5.8, 3.1), T(3.2, 3.1), T(3.2, -3.4)])
    oid = c.add(obi, "T", "t", shade=(0, 1))
    c.paint(c.line([T(4.5, -3.4), T(4.5, 3)], 1), "t", on=oid)
    # 後ろの結び目（緋）
    c.add(c.poly([T(5.6, 3), T(5.6, 5.2), T(3.6, 5.8), T(3.2, 3)]), "R", "r", shade=(1, 1))

    # ======== 首・頭（頭は手描き）
    c.add(c.limb(T(12, 0), neck, 1.2, 1.2), "S", "s", shade=(1, 0))
    # 襟元（首の前に見える青緑の重なり）
    c.add(c.poly([T(13.2, -2.2), T(13.2, 0.4), T(11.6, -1.0), T(11.0, -2.8)]), "T", "t", shade=None)
    import heads
    g = [r for r in heads.SIDE[p["face"] if p["face"] in heads.SIDE else "normal"].strip("\n").split("\n")]
    ax_, ay_ = heads.SIDE_ANCHOR
    top = T(14.6)
    gx, gy = int(round(top[0])) - ax_, int(round(top[1])) - ay_ + int(p.get("head_dy", 0))
    for j, row in enumerate(g):
        for i, ch in enumerate(row):
            if ch != ".":
                c.dot(gx + i, gy + j, ch)

    # ======== 前の腕（いちばん手前）
    _, _, fh = arm(sh_f, p["f_up"], p["f_low"], True)
    if p.get("fan"):
        from fan import draw_fan
        draw_fan(c, fh, p.get("fan_ang", 90), p["fan"], p.get("fan_spread", 130))
    return c.image()
