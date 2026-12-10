# -*- coding: utf-8 -*-
"""紺星・横向き（右向き）の切り絵リグ（試作 3）。横向きパーツ資料から切り出したパーツ（parts/ks_*.png）を、
関節の目安図（ref/konsei_side_parts.png の「関節・接続位置の目安」）から測った骨の長さで組む。

骨（ドット）：首〜腰 91、肩〜肘 40、肘〜手首 34、腰〜膝 64、膝〜足首 72、足首の高さ 30
角度：手足は「真下 = 0、前（右）へ振ると +」。胴と頭は「前へ倒すと +」。膝と肘の曲げは 0 以上（逆には曲がらない）
重ね順（奥 → 手前）：後ろ髪 → 奥の腕 → コート後ろ → 奥の脚 → 胴 → 手前の脚 → コート前 → 手前の腕 → 肩マント → 頭

  python3 side_cut.py && python3 rig_konsei_side.py → out/konsei3_poses.png, out/konsei3_anim.mp4
"""
import math
import os
import subprocess

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
PARTS = os.path.join(HERE, "parts")
OUT = os.path.join(HERE, "out")
FONT = "/usr/share/fonts/truetype/fonts-japanese-gothic.ttf"

NECK_HIP, UPPER, FORE, THIGH, SHIN, ANKLE_H = 91, 40, 34, 64, 72, 30
CW, CH, GROUND = 620, 360, 340


def load(name, scale=1.0):
    im = Image.open(os.path.join(PARTS, f"ks_{name}.png")).convert("RGBA")
    if scale != 1.0:
        im = im.resize((round(im.width * scale), round(im.height * scale)), Image.LANCZOS)
    return im


class Piece:
    """回す軸（pivot）を中心に置いた正方形のキャンバスに入れておき、回して貼る"""

    def __init__(self, im, pivot):
        R = int(max(math.hypot(pivot[0] - x, pivot[1] - y) for x in (0, im.width) for y in (0, im.height))) + 2
        self.R = R
        self.c = Image.new("RGBA", (2 * R, 2 * R))
        self.c.alpha_composite(im, (int(round(R - pivot[0])), int(round(R - pivot[1]))))

    def paste(self, dst, at, deg):
        """deg：画面で時計回り＝正"""
        im = self.c.rotate(-deg, resample=Image.BICUBIC) if abs(deg) > 0.05 else self.c
        x, y = int(round(at[0] - self.R)), int(round(at[1] - self.R))
        dst.alpha_composite(im, (x, y)) if x >= 0 and y >= 0 else _paste_clip(dst, im, x, y)


def _paste_clip(dst, im, x, y):
    cx, cy = max(0, -x), max(0, -y)
    if cx >= im.width or cy >= im.height:
        return
    dst.alpha_composite(im.crop((cx, cy, im.width, im.height)), (x + cx, y + cy))


def limb(im, top, bottom, length, overlap=6, width_k=1.0):
    """斜めでもよい手足の絵を、top → bottom が真下を向き、長さが length + overlap になるよう回して縮める"""
    ang = math.degrees(math.atan2(bottom[0] - top[0], bottom[1] - top[1]))
    p = Piece(im, top)
    c = p.c.rotate(-ang, resample=Image.BICUBIC)
    L = math.hypot(bottom[0] - top[0], bottom[1] - top[1])
    k = (length + overlap) / L
    c = c.resize((round(c.width * k * width_k), round(c.height * k)), Image.LANCZOS)
    piv = (p.R * k * width_k, p.R * k)
    bb = c.getbbox()
    c = c.crop(bb)
    return c, (piv[0] - bb[0], piv[1] - bb[1])


def ends(im, rows=6):
    a = np.array(im)[..., 3] > 100
    ys = np.where(a.any(1))[0]
    def c(sel):
        yy, xx = np.where(a[sel])
        return xx.mean(), yy.mean() + sel.start
    return c(slice(ys[0], ys[0] + rows)), c(slice(ys[-1] - rows, ys[-1]))


def dim(im, k=0.72):
    """奥の手足を少し暗く（奥行き）"""
    r, g, b, a = im.split()
    rgb = ImageEnhance.Brightness(Image.merge("RGB", (r, g, b))).enhance(k)
    return Image.merge("RGBA", (*rgb.split(), a))


def fwd(p, ang, L):
    """真下 = 0、前（右）へ + の向きへ L 進んだ点"""
    a = math.radians(ang)
    return (p[0] + L * math.sin(a), p[1] + L * math.cos(a))


class Model:
    def __init__(self):
        # ---- 腕：資料の腕は肩〜こぶしが 1 枚。肘で上下に分ける
        arm = load("arm")
        (sx, sy), (hx, hy) = ends(arm)
        a_im, a_piv = limb(arm, (sx, sy), (hx, hy), UPPER + FORE + 14, overlap=0)
        cut = int(a_piv[1] + UPPER)
        up = a_im.copy()
        up_a = np.array(up)
        up_a[cut + 4:] = 0
        lo_a = np.array(a_im)
        lo_a[:cut - 4] = 0
        up, lo = Image.fromarray(up_a, "RGBA"), Image.fromarray(lo_a, "RGBA")
        self.arm = {"near": (Piece(up, a_piv), Piece(lo, (a_piv[0], a_piv[1] + UPPER))),
                    "far": (Piece(dim(up), a_piv), Piece(dim(lo), (a_piv[0], a_piv[1] + UPPER)))}
        # ---- 脚：太もも・すね・ブーツ
        th, th_piv = limb(load("thigh"), (17, 3), (16, 88), THIGH, overlap=10)
        sh, sh_piv = limb(load("shin"), (14, 3), (14, 88), SHIN, overlap=8)
        boot = load("boot", 0.72)
        b_piv = (18 * 0.72, 33 * 0.72)                       # 足首
        self.boot_drop = (80 - 33) * 0.72                    # 足首から靴底まで
        self.leg = {}
        for side, f in (("near", lambda x: x), ("far", dim)):
            self.leg[side] = (Piece(f(th), th_piv), Piece(f(sh), sh_piv), Piece(f(boot), b_piv))
        # ---- 胴：首（22,2）〜腰（24,74）を NECK_HIP に
        k = NECK_HIP / 72
        tor = load("torso", k)
        self.torso = Piece(tor, (24 * k, 74 * k))
        self.torso_h = tor.height
        # ---- 頭：首のつけ根（74,70）を軸に。後ろ髪はうなじ（48,44）の下へ
        hk = 0.8
        self.head = Piece(load("head", hk), (74 * hk, 70 * hk))
        self.head_k = hk
        self.hair = load("hair_back", hk)
        self.hair_piv = (88 * hk, 6 * hk)
        # ---- 肩マント（襟の後ろ（104,22）を首へ）・コート（上の尖り（50,3）を腰へ）
        ck = 0.66
        self.cape = Piece(load("cape", ck), (104 * ck, 22 * ck))
        self.coat_back = load("coat_back", 0.92)
        self.coat_front = load("coat_front", 0.85)

    @staticmethod
    def _shear(im, top, amt, power=1.5):
        a = np.array(im)
        H, W = a.shape[:2]
        P = int(abs(amt)) + 2
        out = np.zeros((H, W + 2 * P, 4), a.dtype)
        for y in range(H):
            k = max(0.0, (y - top) / max(1, H - top)) ** power
            d = int(round(amt * k))
            out[y, P + d:P + d + W] = a[y]
        return Image.fromarray(out, "RGBA"), P

    def joints(self, q, hip):
        """関節の位置（キャンバス）"""
        J = {"hip": hip}
        b = math.radians(q.get("lean", 0))
        up = lambda L, back=0.0: (hip[0] + L * math.sin(b) - back * math.cos(b), hip[1] - L * math.cos(b) - back * math.sin(b))
        J["neck"] = up(NECK_HIP, -2)
        J["shoulder"] = up(NECK_HIP - 16, 4)
        for s in ("near", "far"):
            J[s + "_knee"] = fwd(hip, q[s + "_th"], THIGH)
            J[s + "_ankle"] = fwd(J[s + "_knee"], q[s + "_th"] - q[s + "_kn"], SHIN)
            J[s + "_elbow"] = fwd(J["shoulder"], q[s + "_sh"], UPPER)
            J[s + "_wrist"] = fwd(J[s + "_elbow"], q[s + "_sh"] + q[s + "_el"], FORE)
        return J

    def draw(self, q, hip):
        J = self.joints(q, hip)
        fig = Image.new("RGBA", (CW, CH))
        lean, head = q.get("lean", 0), q.get("head", 0)

        def arm(s):
            up, lo = self.arm[s]
            up.paste(fig, J["shoulder"], -q[s + "_sh"])
            lo.paste(fig, J[s + "_elbow"], -(q[s + "_sh"] + q[s + "_el"]))

        def leg(s):
            th, sh, bt = self.leg[s]
            sh.paste(fig, J[s + "_knee"], -(q[s + "_th"] - q[s + "_kn"]))
            bt.paste(fig, J[s + "_ankle"], -q.get(s + "_ft", 0))
            th.paste(fig, J["hip"], -q[s + "_th"])

        # 後ろ髪（なびき）
        hb, o = self._shear(self.hair, 10, q.get("hair", 0))
        hp = Piece(hb, (self.hair_piv[0] + o, self.hair_piv[1]))
        nape = (J["neck"][0] - 18 * math.cos(math.radians(lean)), J["neck"][1] - 26)
        hp.paste(fig, nape, lean * 0.5 + head * 0.5 - 24 + 2.2 * q.get("hair", 0))   # 立つと下へ垂れ、動くと後ろへなびく
        arm("far")
        cb, o = self._shear(self.coat_back, 15, -q.get("coat", 0))
        Piece(cb, (50 * 0.92 + o, 3)).paste(fig, (J["hip"][0] - 2, J["hip"][1] - 22), lean * 0.4 + 4 - 0.45 * q["far_th"])   # 裾は奥の脚につられる
        leg("far")
        self.torso.paste(fig, J["hip"], lean)
        leg("near")
        cf, o = self._shear(self.coat_front, 15, -q.get("coat", 0))
        Piece(cf, (52 * 0.85 + o, 3)).paste(fig, (J["hip"][0] + 4, J["hip"][1] - 20), lean * 0.4 - 2 - 0.45 * q["near_th"])   # 手前の脚につられる
        arm("near")
        self.cape.paste(fig, (J["neck"][0] + 4, J["neck"][1] + 6), lean)
        self.head.paste(fig, J["neck"], lean + head)
        return fig, J

    def ground_hip(self, q, x):
        """低い方の足の裏が床に着く腰の高さ"""
        J = self.joints(q, (x, 0))
        low = max(J["near_ankle"][1], J["far_ankle"][1])
        return (x, GROUND - self.boot_drop - low)


BASE = dict(lean=2, head=0, near_th=4, near_kn=6, far_th=-4, far_kn=4, near_sh=-6, near_el=14, far_sh=8, far_el=16)
POSES = [
    ("立ち", {}),
    ("踏み出し（歩き）", dict(near_th=26, near_kn=4, far_th=-24, far_kn=20, near_sh=-24, near_el=18, far_sh=26, far_el=20,
                         lean=4, hair=4, coat=3)),
    ("魔力掌打：腕を前へ突き出す", dict(lean=8, near_th=32, near_kn=30, far_th=-28, far_kn=6, near_sh=82, near_el=4,
                              far_sh=-34, far_el=30, hair=8, coat=6, head=-4)),
    ("詠唱：手を高く掲げる", dict(lean=-4, near_sh=150, near_el=20, far_sh=20, far_el=40, head=-8, hair=2)),
    ("しゃがみ", dict(lean=18, near_th=58, near_kn=92, far_th=-6, far_kn=64, far_ft=0, near_sh=40, near_el=50,
                     far_sh=10, far_el=60, head=-14, hair=3, coat=2)),
]


def pose(kw):
    q = dict(BASE)
    q.update(kw)
    return q


def main():
    os.makedirs(OUT, exist_ok=True)
    m = Model()
    F = ImageFont.truetype(FONT, 18)
    S = 2
    PW = 360                                               # シートの 1 こまは人物のまわりだけ
    sheet = Image.new("RGB", (PW * S * len(POSES) + 20, CH * S + 60), (24, 22, 40))
    d = ImageDraw.Draw(sheet)
    for i, (name, kw) in enumerate(POSES):
        q = pose(kw)
        fig, J = m.draw(q, m.ground_hip(q, 300))
        cell = Image.new("RGBA", (CW, CH), (70, 74, 104, 255))
        ImageDraw.Draw(cell).line([(0, GROUND), (CW, GROUND)], fill=(140, 140, 180, 255))
        cell.alpha_composite(fig)
        cell = cell.crop((300 - PW // 2, 0, 300 + PW // 2, CH))
        sheet.paste(cell.resize((PW * S, CH * S), Image.LANCZOS), (10 + i * PW * S, 50))
        d.text((16 + i * PW * S, 14), name, font=F, fill=(230, 230, 245))
    sheet.save(os.path.join(OUT, "konsei3_poses.png"))

    # ---- 動き：待機 → 歩き 2 歩 → 止まる → 掌打 → 戻る → 詠唱 → 戻る（60fps）
    FPS = 60
    T_WALK0, T_WALK1 = 0.8, 2.4                            # 歩く時間（1 歩 0.4 秒）
    keys = [(2.4, {}), (2.55, POSES[2][1] | dict(near_sh=-20, near_el=60, lean=0)), (2.72, POSES[2][1]),
            (3.1, POSES[2][1]), (3.5, {}), (3.9, POSES[3][1]), (4.4, POSES[3][1]), (4.9, {})]

    def at(t):
        q = pose({})
        if t < T_WALK0:
            pass
        elif t < T_WALK1:
            ph = (t - T_WALK0) / 0.8 * math.tau             # 2 歩で 1 周
            w = min(1.0, (t - T_WALK0) / 0.2, (T_WALK1 - t) / 0.2)   # 歩き出しと止まりは小さく
            for s, off in (("near", 0.0), ("far", math.pi)):
                p = ph + off
                q[s + "_th"] = BASE[s + "_th"] * (1 - w) + w * 24 * math.sin(p)
                q[s + "_kn"] = BASE[s + "_kn"] * (1 - w) + w * (6 + 40 * max(0.0, math.cos(p)) ** 1.4)
                q[s + "_ft"] = w * (-12 * max(0.0, math.cos(p)))
                q[s + "_sh"] = BASE[s + "_sh"] * (1 - w) + w * (-20 * math.sin(p))
                q[s + "_el"] = 18
            q["lean"] = 2 + 3 * w
            q["hair"] = 5 * w
            q["coat"] = 4 * w + 2 * w * math.sin(ph * 2)
        else:
            for (t0, a), (t1, b) in zip(keys, keys[1:]):
                if t0 <= t <= t1:
                    u = (t - t0) / (t1 - t0)
                    u = u * u * (3 - 2 * u)
                    A, B = pose(a), pose(b)
                    for k_ in set(A) | set(B):
                        q[k_] = A.get(k_, 0) + (B.get(k_, 0) - A.get(k_, 0)) * u
                    break
        q["hair"] = q.get("hair", 0) + 1.5 * math.sin(t * 3.0)
        q["coat"] = q.get("coat", 0) + 1.0 * math.sin(t * 2.4 + 1)
        q["lean"] = q.get("lean", 0) + 0.6 * math.sin(t * 2.0)        # 呼吸
        return q

    tmp = os.path.join(OUT, "_f")
    os.makedirs(tmp, exist_ok=True)
    bg = Image.new("RGBA", (1920, 1080), (16, 14, 34, 255))
    ImageDraw.Draw(bg).rectangle([0, 1020, 1920, 1080], fill=(26, 28, 62, 255))
    n = int(5.2 * FPS)
    x = 110.0
    prev = None
    for i in range(n):
        t = i / FPS
        q = at(t)
        hip = m.ground_hip(q, x)
        J = m.joints(q, hip)
        # 床に着いている方の足（低い方）が滑らないよう、腰を前へ送る
        if T_WALK0 <= t < T_WALK1:                         # 歩いている間は、後ろへ振っている脚が軸足
            st = "near" if math.cos((t - T_WALK0) / 0.8 * math.tau) <= 0 else "far"
        else:
            st = "near" if J["near_ankle"][1] >= J["far_ankle"][1] else "far"
        if prev is not None and prev[0] == st:
            x += prev[1] - J[st + "_ankle"][0]
            hip = m.ground_hip(q, x)
            J = m.joints(q, hip)
        prev = (st, J[st + "_ankle"][0])
        fig, _ = m.draw(q, hip)
        big = fig.resize((CW * 3, CH * 3), Image.LANCZOS)   # 1860 x 1080
        fr = bg.copy()
        fr.alpha_composite(big, (30, 1020 - GROUND * 3))
        fr.convert("RGB").save(os.path.join(tmp, f"{i:04d}.png"))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", os.path.join(tmp, "%04d.png"),
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", os.path.join(OUT, "konsei3_anim.mp4")], check=True)
    for f in os.listdir(tmp):
        os.remove(os.path.join(tmp, f))
    os.rmdir(tmp)


if __name__ == "__main__":
    import sys
    if "--poses" in sys.argv:
        m = Model()
        ims = []
        for name, kw in POSES:
            q = pose(kw)
            fig, J = m.draw(q, m.ground_hip(q, 300))
            c = Image.new("RGBA", (CW, CH), (70, 74, 104, 255))
            ImageDraw.Draw(c).line([(0, GROUND), (CW, GROUND)], fill=(140, 140, 180, 255))
            c.alpha_composite(fig)
            ims.append(c)
        o = Image.new("RGBA", (CW * len(ims), CH))
        for i, c in enumerate(ims):
            o.alpha_composite(c, (i * CW, 0))
        o.resize((o.width * 2 // 1, o.height * 2 // 1)).save(sys.argv[2])
    else:
        main()
