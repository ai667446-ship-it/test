# -*- coding: utf-8 -*-
"""高解像度モデルの試作（紺星・横向き・身長約 197px）。設定資料から切り出した絵をパーツに分け、関節で回して姿勢を作る
（切り絵アニメ／2D ボーンの方式）。

・パーツ：手前の腕（上腕・前腕＋手）、頭（首を軸に傾ける）、体（腰を軸に傾ける）、コートの裾（なびき）、後ろ髪（なびき）
・腕を外した跡は、まわりの体の色でうめる（腕の後ろに隠れていた所は元の絵に無いため）
・回転は 4 倍に拡大して回してから戻す（ドットの崩れを減らす）

  python3 rig_konsei.py → out/konsei_hires_poses.png, out/konsei_hires_anim.mp4
"""
import math
import os
import subprocess

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "parts", "konsei_side.png")
OUT = os.path.join(HERE, "out")

# 関節（切り出した絵の座標。左向き）
SHOULDER, ELBOW, WRIST = (28, 50), (29, 78), (26, 104)
NECK, HIP = (17, 43), (20, 96)
# 手前の腕の範囲（多角形）：上腕と前腕
UPPER = [(21, 45), (36, 44), (37, 60), (35, 80), (22, 81), (20, 62)]
LOWER = [(21, 78), (36, 78), (35, 96), (32, 113), (18, 113), (19, 96)]


def poly_mask(size, pts):
    m = Image.new("L", size, 0)
    ImageDraw.Draw(m).polygon(pts, fill=255)
    return np.array(m) > 0


def inpaint(arr, hole, iters=40):
    """穴（hole）を、まわりの不透明な画素の平均で少しずつうめる"""
    a = arr.astype(np.float32).copy()
    known = (a[..., 3] > 0) & ~hole
    a[hole] = 0
    for _ in range(iters):
        if not (hole & ~known).any():
            break
        acc = np.zeros_like(a)
        cnt = np.zeros(a.shape[:2], np.float32)
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1), (2, 0), (-2, 0)):
            sh = np.roll(np.roll(a, dy, 0), dx, 1)
            kn = np.roll(np.roll(known, dy, 0), dx, 1)
            acc += sh * kn[..., None]
            cnt += kn
        fill = hole & ~known & (cnt > 0)
        a[fill] = acc[fill] / cnt[fill][:, None]
        known = known | fill
    # 穴の中に少しだけ暗い筋（布のしわ）を入れて、のっぺりさせない
    rng = np.random.default_rng(3)
    noise = rng.uniform(0.88, 1.04, a.shape[:2])
    a[hole, :3] *= noise[hole][:, None]
    return np.clip(a, 0, 255).astype(np.uint8)


def rot_about(im, pivot, deg, scale=4):
    """pivot を中心に deg 度（画面で時計回り＝正）回す。4 倍に拡大して回し、戻す"""
    W, H = im.size
    big = im.resize((W * scale, H * scale), Image.NEAREST)
    big = big.rotate(-deg, resample=Image.NEAREST, center=(pivot[0] * scale, pivot[1] * scale))
    return big.resize((W, H), Image.NEAREST)


class Model:
    def __init__(self):
        base = Image.open(SRC).convert("RGBA")
        pad = 60                                   # 腕を振り回せるよう、まわりに余白
        W, H = base.width + pad * 2, base.height + pad
        self.pad = pad
        canvas = Image.new("RGBA", (W, H))
        canvas.alpha_composite(base, (pad, pad // 2))
        self.off = (pad, pad // 2)
        o = lambda p: (p[0] + self.off[0], p[1] + self.off[1])
        self.SH, self.EL, self.NE, self.HI = o(SHOULDER), o(ELBOW), o(NECK), o(HIP)
        arr = np.array(canvas)
        up = poly_mask(canvas.size, [o(p) for p in UPPER]) & (arr[..., 3] > 0)
        lo = poly_mask(canvas.size, [o(p) for p in LOWER]) & (arr[..., 3] > 0)
        def part(m):
            a = np.zeros_like(arr)
            a[m] = arr[m]
            return Image.fromarray(a, "RGBA")
        self.upper, self.lower = part(up), part(lo)
        body = inpaint(arr, up | lo)
        # 体の外にはみ出していた腕の部分（体の輪郭の外）は透明に戻す
        outside = (up | lo) & ~self._body_hull(arr, up | lo)
        body[outside, 3] = 0
        self.body = Image.fromarray(body, "RGBA")
        self.size = canvas.size

    def _body_hull(self, arr, arm):
        """腕を除いた体の、行ごとの左右の端の内側"""
        a = arr[..., 3] > 0
        rest = a & ~arm
        hull = np.zeros_like(a)
        for y in range(a.shape[0]):
            xs = np.where(rest[y])[0]
            if len(xs):
                hull[y, xs[0]:xs[-1] + 1] = True
        return hull

    def pose(self, lean=0.0, head=0.0, sh=0.0, el=0.0, sway=0.0):
        """lean：体を腰から前へ倒す（度・正で前）／head：首を前へ傾ける／sh：肩（正で腕を前へ振り上げる）／
        el：肘を曲げる（正）／sway：コートの裾と後ろ髪のなびき（ドット）"""
        # 裾と髪のなびき：腰より下、または頭より後ろを、下ほど大きく右（後ろ）へずらす
        b = np.array(self.body)
        if sway:
            out = np.zeros_like(b)
            H = b.shape[0]
            for y in range(H):
                k = max(0.0, (y - self.HI[1]) / (H - self.HI[1])) ** 1.5 + max(0.0, (y - self.NE[1]) / 120) * 0.25
                dx = int(round(sway * k))
                out[y] = np.roll(b[y], dx, 0)
            b = out
        body = Image.fromarray(b, "RGBA")
        # 体：首で頭を傾け、腰で上半身を傾ける（腕は別に重ねるので、体だけ）
        fig = body
        if head:
            top = fig.crop((0, 0, self.size[0], self.NE[1] + 2))
            rest = fig.crop((0, self.NE[1] + 2, self.size[0], self.size[1]))
            top = rot_about(top, (self.NE[0], self.NE[1]), -head)
            fig = Image.new("RGBA", self.size)
            fig.alpha_composite(rest, (0, self.NE[1] + 2))
            fig.alpha_composite(top)
        if lean:
            up = fig.crop((0, 0, self.size[0], self.HI[1] + 1))
            low = fig.crop((0, self.HI[1], self.size[0], self.size[1]))
            up = rot_about(up, (self.HI[0], self.HI[1]), -lean)
            fig = Image.new("RGBA", self.size)
            fig.alpha_composite(low, (0, self.HI[1]))
            fig.alpha_composite(up)
        # 腕：前腕を肘で曲げ、上腕と一緒に肩で回す（左向き：下に垂れた腕を時計回り＝正に回すと前へ上がる）。
        # 上半身の傾きの分だけ肩の位置も動かし、腕の角度にも足す
        lower = rot_about(self.lower, self.EL, el)
        arm = Image.new("RGBA", self.size)
        arm.alpha_composite(self.upper)
        arm.alpha_composite(lower)
        arm = rot_about(arm, self.SH, sh - lean)
        a = math.radians(-lean)
        dx, dy = self.SH[0] - self.HI[0], self.SH[1] - self.HI[1]
        nsx = self.HI[0] + dx * math.cos(a) - dy * math.sin(a)
        nsy = self.HI[1] + dx * math.sin(a) + dy * math.cos(a)
        out = Image.new("RGBA", self.size)
        out.alpha_composite(fig)
        out.alpha_composite(arm, (int(round(nsx - self.SH[0])), int(round(nsy - self.SH[1]))))
        fig = out
        return fig


POSES = [
    ("立ち（元の絵）", dict()),
    ("魔力掌打：腕を前へ突き出す", dict(lean=4, sh=84, el=4, sway=4)),
    ("詠唱：腕を前上へ掲げる", dict(lean=-3, head=-4, sh=128, el=-10, sway=2)),
    ("溜め：肘を後ろへ引く", dict(lean=-3, sh=-35, el=110, sway=-2)),
]


def main():
    os.makedirs(OUT, exist_ok=True)
    m = Model()
    from PIL import ImageFont
    F = ImageFont.truetype("/usr/share/fonts/truetype/fonts-japanese-gothic.ttf", 18)
    S = 3
    cw = m.size[0] * S
    sheet = Image.new("RGB", (cw * len(POSES) + 20, m.size[1] * S + 70), (24, 22, 40))
    d = ImageDraw.Draw(sheet)
    for i, (name, kw) in enumerate(POSES):
        fig = m.pose(**kw)
        cell = Image.new("RGBA", m.size, (70, 74, 104, 255))
        cell.alpha_composite(fig)
        sheet.paste(cell.resize((cw, m.size[1] * S), Image.NEAREST), (10 + i * cw, 50))
        d.text((16 + i * cw, 14), name, font=F, fill=(230, 230, 245))
    sheet.save(os.path.join(OUT, "konsei_hires_poses.png"))

    # 動きの確認：呼吸 → 溜め → 掌打 → 戻り → 詠唱（60fps）
    keys = [(0.0, POSES[0][1]), (0.5, dict(sway=1)), (0.9, POSES[3][1]), (1.0, POSES[3][1]), (1.08, POSES[1][1]),
            (1.5, POSES[1][1]), (1.9, dict(sway=1)), (2.3, POSES[2][1]), (2.9, POSES[2][1]), (3.3, dict())]
    def at(t):
        for (t0, a), (t1, b) in zip(keys, keys[1:]):
            if t0 <= t <= t1:
                u = (t - t0) / (t1 - t0)
                u = u * u * (3 - 2 * u)
                ks = set(a) | set(b)
                return {k: a.get(k, 0) + (b.get(k, 0) - a.get(k, 0)) * u for k in ks}
        return keys[-1][1]
    tmp = os.path.join(OUT, "_f")
    os.makedirs(tmp, exist_ok=True)
    bg = Image.new("RGBA", (1920, 1080), (16, 14, 34, 255))
    ImageDraw.Draw(bg).rectangle([0, 900, 1920, 1080], fill=(26, 28, 62, 255))
    n = int(3.4 * 60)
    for i in range(n):
        fig = m.pose(**at(i / 60))
        big = fig.resize((fig.width * 4, fig.height * 4), Image.NEAREST)
        fr = bg.copy()
        fr.alpha_composite(big, (960 - big.width // 2, 900 - big.height + 8))
        fr.convert("RGB").save(os.path.join(tmp, f"{i:04d}.png"))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "60", "-i", os.path.join(tmp, "%04d.png"),
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", os.path.join(OUT, "konsei_hires_anim.mp4")], check=True)
    for f in os.listdir(tmp):
        os.remove(os.path.join(tmp, f))
    os.rmdir(tmp)


if __name__ == "__main__":
    main()
