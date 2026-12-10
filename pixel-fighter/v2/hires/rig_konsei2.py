# -*- coding: utf-8 -*-
"""紺星・正面の切り絵リグ（試作 2）。パーツ分解資料から切り出した別々のパーツ（parts/k2_*.png）を、
関節の位置で重ねて 1 体に組む。体の下に隠れていた部分（ベスト・脚・コートの裏）が資料にあるので、
腕やコートを動かしても穴があかない。

重ね順（奥 → 手前）：後ろ髪 → コート（左右）→ 脚 → 胴 → 腕 → ケープ → 頭
・腕：肩で回し、肘で曲げる（1 枚の袖を肘の所で 2 つに分ける）
・後ろ髪・コート：上を留めて、下ほど大きくずらす（なびき）
・胴：呼吸で上下、腰で少し傾ける

  python3 parts_cut.py && python3 rig_konsei2.py → out/konsei2_poses.png, out/konsei2_anim.mp4
"""
import math
import os
import subprocess

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
PARTS = os.path.join(HERE, "parts")
OUT = os.path.join(HERE, "out")
FONT = "/usr/share/fonts/truetype/fonts-japanese-gothic.ttf"


def load(name):
    return Image.open(os.path.join(PARTS, f"k2_{name}.png")).convert("RGBA")


def rot_about(im, pivot, deg, size=None, at=None, scale=3):
    """im を pivot 中心に deg 度（画面で時計回り＝正）回し、pivot が at に来るよう size のキャンバスへ置く"""
    W, H = im.size
    big = im.resize((W * scale, H * scale), Image.NEAREST)
    pad = int(math.hypot(W, H)) * scale
    c = Image.new("RGBA", (W * scale + 2 * pad, H * scale + 2 * pad))
    c.alpha_composite(big, (pad, pad))
    px, py = pivot[0] * scale + pad, pivot[1] * scale + pad
    c = c.rotate(-deg, resample=Image.BICUBIC, center=(px, py))
    c = c.resize((c.width // scale, c.height // scale), Image.LANCZOS)
    out = Image.new("RGBA", size)
    out.alpha_composite(c, (int(round(at[0] - px / scale)), int(round(at[1] - py / scale))))
    return out


def shear(im, top, amt, power=1.6):
    """y=top より下を、下ほど右へ amt ドットずらす（なびき）"""
    a = np.array(im)
    H, W = a.shape[:2]
    P = int(abs(amt)) + 2                     # はみ出した分が反対側へ回り込まないよう、左右に余白を足してずらす
    out = np.zeros((H, W + 2 * P, 4), a.dtype)
    for y in range(H):
        k = max(0.0, (y - top) / max(1, H - top)) ** power
        d = int(round(amt * k))
        out[y, P + d:P + d + W] = a[y]
    return Image.fromarray(out, "RGBA"), P


def ends(im, rows=8):
    """腕の上端（肩）と下端（手先）の中心"""
    a = np.array(im)[..., 3] > 100
    ys = np.where(a.any(1))[0]
    def c(sel):
        yy, xx = np.where(a[sel])
        return xx.mean(), yy.mean() + sel.start
    return c(slice(ys[0], ys[0] + rows)), c(slice(ys[-1] - rows, ys[-1]))


class Arm:
    """斜めに描かれた袖 1 本を、肩 → 手先がまっすぐ下を向くよう回し、肘（中ほど）で上下に分ける"""

    def __init__(self, im, elbow_k=0.47):
        (sx, sy), (hx, hy) = ends(im)
        ang = math.degrees(math.atan2(hx - sx, hy - sy))     # 下向きからの傾き
        W = H = int(math.hypot(*im.size)) * 2
        self.size = (W, H)
        self.S = (W / 2, 30)
        down = rot_about(im, (sx, sy), ang, self.size, self.S)
        a = np.array(down)
        L = math.hypot(hx - sx, hy - sy)
        self.L = L
        self.E = (self.S[0], self.S[1] + L * elbow_k)
        cut = int(self.E[1])
        up, lo = a.copy(), a.copy()
        up[cut + 3:] = 0                                     # 肘で少し重ねる
        lo[:cut - 3] = 0
        self.up, self.lo = Image.fromarray(up, "RGBA"), Image.fromarray(lo, "RGBA")

    def draw(self, size, at, sh, el):
        """sh：肩の角度（下向きから、画面で時計回り＝正）、el：肘の曲げ（同じ向き）"""
        lo = rot_about(self.lo, self.E, el, self.size, self.E)
        arm = Image.new("RGBA", self.size)
        arm.alpha_composite(self.up)
        arm.alpha_composite(lo)
        return rot_about(arm, self.S, sh, size, at)


class Model:
    # 各パーツの留め点（パーツの座標）
    def __init__(self):
        P = {n: load(n) for n in ("head", "hair_back", "capelet", "torso", "legs", "arm_r", "arm_l", "coat_r", "coat_l")}
        self.P = P
        self.arm_r, self.arm_l = Arm(P["arm_r"]), Arm(P["arm_l"])
        self.size = (340, 340)
        self.root = (170, 146)                               # 腰の中心（キャンバス）

    def pose(self, breathe=0.0, lean=0.0, head=0.0, hair=0.0, coat=0.0,
             sh_r=8.0, el_r=0.0, sh_l=-8.0, el_l=0.0):
        """sh_r：画面左の腕（正で体から離れる＝外へ上がる）、sh_l：画面右の腕（負で外へ上がる）"""
        P, size = self.P, self.size
        rx, ry = self.root
        fig = Image.new("RGBA", size)
        # 上半身（胴・腕・ケープ・頭・後ろ髪）を腰で傾けるため、まとめて描いてから回す
        top = Image.new("RGBA", size)
        by = -1.2 * breathe                                   # 呼吸で上がる
        tor = P["torso"]
        tx, ty = rx - 45, ry - 64 + by                        # 胴：腰の線（y=64）を腰の中心へ
        neck = (tx + 45, ty + 3)
        sl, sr = (tx + 14, ty + 19), (tx + 76, ty + 19)       # 肩（画面左・右）
        # 後ろ髪（頭の後ろ、肩の下まで）
        hb, o = shear(P["hair_back"], 30, hair)
        top.alpha_composite(hb, (int(neck[0] - 55) - o, int(neck[1] - 62)))
        # 腕は胴より奥（肩口は胴とケープで隠れる）
        top.alpha_composite(self.arm_r.draw(size, sl, sh_r, el_r))      # キャラの右腕は画面の左
        top.alpha_composite(self.arm_l.draw(size, sr, sh_l, el_l))
        top.alpha_composite(tor, (int(tx), int(ty)))
        # ケープ：ブローチ（82,37）を襟元へ
        top.alpha_composite(P["capelet"], (int(neck[0] - 82), int(neck[1] + 12 - 37)))
        # 頭：あご下（30,60）を首へ、首を軸に傾ける
        hd = rot_about(P["head"], (30, 60), head, size, (neck[0], neck[1] + 2))
        top.alpha_composite(hd)
        top = rot_about(top, (rx, ry), lean, size, (rx, ry))
        # 腰から下：コート（脚の奥）→ 脚
        # 資料では裾を広げて描いてあるので、上端を軸に内側へ寄せて垂らす
        cr, o1 = shear(P["coat_r"], 20, coat)
        cl, o2 = shear(P["coat_l"], 20, coat)
        fig.alpha_composite(rot_about(cr, (150 + o1, 4), -25 - 0.6 * coat, size, (rx - 10, ry - 36)))
        fig.alpha_composite(rot_about(cl, (6 + o2, 4), 25 - 0.6 * coat, size, (rx + 10, ry - 36)))
        fig.alpha_composite(P["legs"], (int(rx - 38), int(ry - 22)))
        fig.alpha_composite(top)
        return fig


POSES = [
    ("立ち", dict()),
    ("詠唱：腕を高く掲げる", dict(sh_l=-140, el_l=25, head=-4, hair=3, coat=2)),
    ("溜め：両腕を開く", dict(sh_r=60, el_r=-20, sh_l=-60, el_l=20, breathe=1, hair=-3, coat=-3)),
    ("被弾：のけぞる", dict(lean=8, head=10, sh_r=35, el_r=20, sh_l=-30, el_l=-20, hair=8, coat=7)),
]


def main():
    os.makedirs(OUT, exist_ok=True)
    m = Model()
    F = ImageFont.truetype(FONT, 18)
    S = 2
    cw, ch = m.size[0] * S, m.size[1] * S
    sheet = Image.new("RGB", (cw * len(POSES) + 20, ch + 60), (24, 22, 40))
    d = ImageDraw.Draw(sheet)
    for i, (name, kw) in enumerate(POSES):
        cell = Image.new("RGBA", m.size, (70, 74, 104, 255))
        cell.alpha_composite(m.pose(**kw))
        sheet.paste(cell.resize((cw, ch), Image.LANCZOS), (10 + i * cw, 50))
        d.text((16 + i * cw, 14), name, font=F, fill=(230, 230, 245))
    sheet.save(os.path.join(OUT, "konsei2_poses.png"))

    # 動きの確認：待機（呼吸・髪とコートの揺れ）→ 溜め → 詠唱 → 被弾 → 戻り（60fps）
    keys = [(0.0, {}), (0.8, dict(breathe=1)), (1.3, POSES[2][1]), (1.5, POSES[2][1]), (1.75, POSES[1][1]),
            (2.4, POSES[1][1]), (2.5, POSES[3][1]), (2.9, POSES[3][1]), (3.5, {})]

    def at(t):
        for (t0, a), (t1, b) in zip(keys, keys[1:]):
            if t0 <= t <= t1:
                u = (t - t0) / (t1 - t0)
                u = u * u * (3 - 2 * u)
                base = dict(sh_r=8.0, sh_l=-8.0)
                A, B = {**base, **a}, {**base, **b}
                ks = set(A) | set(B)
                q = {k: A.get(k, 0) + (B.get(k, 0) - A.get(k, 0)) * u for k in ks}
                q["hair"] = q.get("hair", 0) + 1.5 * math.sin(t * 3.1)     # 常に少し揺れる
                q["coat"] = q.get("coat", 0) + 1.2 * math.sin(t * 2.6 + 1)
                return q
        return {}

    tmp = os.path.join(OUT, "_f")
    os.makedirs(tmp, exist_ok=True)
    bg = Image.new("RGBA", (1920, 1080), (16, 14, 34, 255))
    ImageDraw.Draw(bg).rectangle([0, 960, 1920, 1080], fill=(26, 28, 62, 255))
    n = int(3.8 * 60)
    for i in range(n):
        fig = m.pose(**at(i / 60))
        big = fig.resize((fig.width * 3, fig.height * 3), Image.LANCZOS)
        fr = bg.copy()
        fr.alpha_composite(big, (960 - big.width // 2, 990 - big.height + 72))   # 足もとを床へ
        fr.convert("RGB").save(os.path.join(tmp, f"{i:04d}.png"))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "60", "-i", os.path.join(tmp, "%04d.png"),
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", os.path.join(OUT, "konsei2_anim.mp4")], check=True)
    for f in os.listdir(tmp):
        os.remove(os.path.join(tmp, f))
    os.rmdir(tmp)


if __name__ == "__main__":
    main()
