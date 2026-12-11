# -*- coding: utf-8 -*-
"""試合開始の「〇〇 VS 〇〇」演出：2 人の 1 枚絵を左右の斜めのパネルに出す（1920×1080・60fps・約 2.6 秒）。

  0.00  左右からパネルが滑り込む（集中線）
  0.23  境目に閃光と稲妻が走る
  0.30  名前がそれぞれ外から叩き込まれる
  0.50  中央に「VS」が叩きつけられる（色ずれ・衝撃の輪・揺れ）
  0.50〜2.15  ゆっくり寄りながら保持（光の粒）
  2.15〜2.60  パネルが左右へ抜けて、試合の画面へ

使い方：intro = VSIntro(左の絵, 左の名前, 左の色, 右の絵, 右の名前, 右の色) → intro.frame(i)（RGBA）・intro.sfx（効果音の一覧）
試し：python3 vs_intro.py → out/vs_intro_test.mp4（銀霆 vs 紺星。絵は設定資料の顔のアップを仮に使う）
"""
import math
import os
import subprocess

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

import titletext

HERE = os.path.dirname(os.path.abspath(__file__))
FONT = "/usr/share/fonts/truetype/fonts-japanese-gothic.ttf"
W, H, FPS = 1920, 1080, 60
N = int(2.6 * FPS)
F_SEAM, F_NAME, F_VS, F_OUT = 14, 18, 30, 129
# 斜めの境目：上で x=1080、下で x=840
SEAM_TOP, SEAM_BOT = 1080, 840


def ease_out(u, p=3):
    u = max(0.0, min(1.0, u))
    return 1 - (1 - u) ** p


def ease_in(u, p=3):
    u = max(0.0, min(1.0, u))
    return u ** p


def seam_x(y, off=0):
    return SEAM_TOP + (SEAM_BOT - SEAM_TOP) * y / H + off


def cover(im, w, h, focus=(0.5, 0.4)):
    """im を w×h を覆う大きさにして、focus（相対位置）を中心に切り出す"""
    k = max(w / im.width, h / im.height)
    big = im.resize((math.ceil(im.width * k), math.ceil(im.height * k)), Image.LANCZOS)
    x = int(min(max(0, big.width * focus[0] - w / 2), big.width - w))
    y = int(min(max(0, big.height * focus[1] - h / 2), big.height - h))
    return big.crop((x, y, x + w, y + h))


def text_layer(txt, size, fill, stroke=10, stroke_fill=(10, 8, 20), glow=None):
    f = ImageFont.truetype(FONT, size)
    l, t, r, b = f.getbbox(txt, stroke_width=stroke)
    im = Image.new("RGBA", (r - l + 40, b - t + 40))
    d = ImageDraw.Draw(im)
    if glow:
        g = Image.new("RGBA", im.size)
        ImageDraw.Draw(g).text((20 - l, 20 - t), txt, font=f, fill=glow, stroke_width=stroke + 6, stroke_fill=glow)
        im.alpha_composite(g.filter(ImageFilter.GaussianBlur(10)))
    d.text((20 - l, 20 - t), txt, font=f, fill=fill, stroke_width=stroke, stroke_fill=stroke_fill)
    return im


def jag(rng, p0, p1, n=14, amp=26):
    pts = []
    for i in range(n + 1):
        u = i / n
        x = p0[0] + (p1[0] - p0[0]) * u
        y = p0[1] + (p1[1] - p0[1]) * u
        if 0 < i < n:
            x += rng.uniform(-amp, amp)
        pts.append((x, y))
    return pts


class VSIntro:
    def __init__(self, left_im, left_name, left_col, right_im, right_name, right_col,
                 left_focus=(0.5, 0.4), right_focus=(0.5, 0.4), plates=None, vs_img=None):
        """plates：(左の名前の板, 右の名前の板) を渡すとそれを使う（ui_kit.name_plate）。vs_img も同様"""
        self.cols = (left_col, right_col)
        # パネルの中身（少し大きめに作って、ゆっくり寄る）
        pw = 1200
        self.art = [cover(left_im, pw, H + 80, left_focus), cover(right_im, pw, H + 80, right_focus)]
        for i, c in enumerate(self.cols):            # 属性の色を薄くかけ、外側を暗く
            a = self.art[i].convert("RGB")
            tint = Image.new("RGB", a.size, c)
            a = Image.blend(a, ImageChops.multiply(a, tint), 0.25)
            v = np.array(a).astype(np.float32)
            xs = np.linspace(0, 1, a.width)[None, :, None]
            dark = (1 - xs) if i == 0 else xs                  # 画面の外側ほど暗く
            v *= 1 - 0.45 * dark ** 2
            self.art[i] = Image.fromarray(v.clip(0, 255).astype(np.uint8), "RGB").convert("RGBA")
        self.names = []
        for nm, col in ((left_name, left_col), (right_name, right_col)):
            size = 190
            while True:                                     # 長い名前は、画面の半分に収まる大きさまで縮める
                im = titletext.name(nm, size, tuple(col[:3]))
                if im.width <= 840 or size <= 90:
                    break
                size -= 10
            self.names.append(im)
        if plates:
            self.names = list(plates)
        self.vs = vs_img if vs_img is not None else titletext.gold(300)
        # 境目のマスク
        self.mask = []
        for side in (0, 1):
            m = Image.new("L", (W + 400, H), 0)
            d = ImageDraw.Draw(m)
            if side == 0:
                d.polygon([(0, 0), (SEAM_TOP + 200, 0), (SEAM_BOT + 200, H), (0, H)], fill=255)
            else:
                d.polygon([(SEAM_TOP + 200, 0), (W + 400, 0), (W + 400, H), (SEAM_BOT + 200, H)], fill=255)
            self.mask.append(m)
        rng = np.random.default_rng(11)
        self.bolts = [jag(rng, (seam_x(0) + rng.uniform(-30, 30), -20), (seam_x(H) + rng.uniform(-30, 30), H + 20))
                      for _ in range(3)]
        self.lines = [(rng.uniform(0, H), rng.uniform(0.3, 1.0), rng.uniform(200, 700)) for _ in range(60)]
        self.dots = [(rng.uniform(0, W), rng.uniform(0, H), rng.uniform(0.5, 1.5), rng.uniform(0, 6.28)) for _ in range(70)]
        # 効果音：(フレーム, 種類, x(0..320), 大きさ)
        self.sfx = [(0, "dash", 80, 1.0), (0, "dash", 240, 1.0), (F_SEAM, "thunder", 160, 1.0),
                    (F_NAME, "punch", 70, 1.0), (F_NAME + 5, "punch", 250, 1.0),
                    (F_VS, "punch", 160, 1.5), (F_VS, "clash", 160, 1.2), (F_OUT, "dash", 160, 1.2)]

    def shake(self, i):
        amp = 0.0
        for f0, a in ((F_SEAM, 10), (F_NAME, 6), (F_NAME + 5, 6), (F_VS, 22)):
            if 0 <= i - f0 < 14:
                amp = max(amp, a * (1 - (i - f0) / 14) ** 2)
        return (math.sin(i * 2.7) * amp, math.cos(i * 3.9) * amp * 0.7)

    def frame(self, i):
        # 抜けるときは背景も透けて、下の試合の画面が見えてくる
        bg_a = 1 - ease_in((i - F_OUT) / ((N - F_OUT) * 0.7), 2)
        fr = Image.new("RGBA", (W, H), (8, 6, 18, int(255 * bg_a)))
        d = ImageDraw.Draw(fr)
        # 集中線（流れる）
        for y0, sp, ln in self.lines:
            x = (i * 60 * sp + y0 * 3) % (W + ln) - ln
            col = (60, 60, 110, int(255 * bg_a))
            d.line([(x, y0), (x + ln, y0 + ln * 0.08)], fill=col, width=2)
        enter = ease_out(i / F_SEAM, 4)
        leave = ease_in((i - F_OUT) / (N - F_OUT), 2)
        push = 1 + 0.04 * max(0.0, (i - F_VS) / (F_OUT - F_VS))
        for side in (0, 1):
            art = self.art[side]
            if push > 1.0001:
                w2, h2 = int(art.width * push), int(art.height * push)
                art = art.resize((w2, h2), Image.BILINEAR).crop(((w2 - self.art[side].width) // 2,
                                                                (h2 - self.art[side].height) // 2,
                                                                (w2 + self.art[side].width) // 2,
                                                                (h2 + self.art[side].height) // 2))
            panel = Image.new("RGBA", (W + 400, H))
            if side == 0:
                panel.alpha_composite(art, (SEAM_TOP + 200 - art.width + 80, -40))
            else:
                panel.alpha_composite(art, (SEAM_BOT + 200 - 80, -40))
            panel.putalpha(ImageChops.multiply(panel.getchannel("A"), self.mask[side]))
            off = (1 - enter) * 1400 + leave * 1500
            x = -200 + (-off if side == 0 else off)
            fr.alpha_composite(panel, (int(x), 0)) if x >= 0 else fr.alpha_composite(panel.crop((int(-x), 0, panel.width, H)), (0, 0))
        # 境目の光と稲妻
        if i >= F_SEAM - 2 and leave < 0.05:
            g = Image.new("RGBA", (W, H))
            gd = ImageDraw.Draw(g)
            k = max(0.35, 1 - (i - F_SEAM) / 20)
            gd.line([(seam_x(0), 0), (seam_x(H), H)], fill=(255, 255, 255, int(255 * k)), width=int(10 + 30 * k))
            fr.alpha_composite(g.filter(ImageFilter.GaussianBlur(14)))
            d = ImageDraw.Draw(fr)
            d.line([(seam_x(0), 0), (seam_x(H), H)], fill=(255, 255, 255, 255), width=4)
            if i - F_SEAM < 16 or (i // 3) % 7 == 0:
                rng = np.random.default_rng(i)
                for b in self.bolts[:2 if i - F_SEAM > 16 else 3]:
                    pts = [(x + rng.uniform(-6, 6), y) for x, y in b]
                    bl = Image.new("RGBA", (W, H))
                    ImageDraw.Draw(bl).line(pts, fill=(170, 220, 255, 255), width=10)
                    fr.alpha_composite(bl.filter(ImageFilter.GaussianBlur(8)))
                    ImageDraw.Draw(fr).line(pts, fill=(255, 255, 255, 255), width=3)
        # 名前（外から叩き込み、着いたら少し押し戻る）
        for side in (0, 1):
            f0 = F_NAME + 5 * side
            if i < f0:
                continue
            u = (i - f0) / 8
            nm = self.names[side]
            tx = (60 if side == 0 else W - 60 - nm.width)
            ty = (H - nm.height - 60) if side == 0 else 50
            slide = (1 - ease_out(u, 4)) * 900 * (-1 if side == 0 else 1)
            over = math.sin(min(1, max(0, u - 1) * 2) * math.pi) * 12 * (1 if side == 0 else -1)
            ox = tx + slide + over - leave * 1500 * (1 if side == 0 else -1) * 1
            if u < 1:                      # 速い間は残像
                for k_, al in ((2, 0.25), (1, 0.45)):
                    gh = nm.copy()
                    gh.putalpha(gh.getchannel("A").point(lambda v: int(v * al)))
                    fr.alpha_composite(gh, (int(ox - slide * 0.25 * k_), int(ty))) if ox - slide * 0.25 * k_ >= 0 else None
            if 0 <= ox <= W - 10:
                fr.alpha_composite(nm, (int(ox), int(ty)))
            elif ox < 0 and ox + nm.width > 0:
                fr.alpha_composite(nm.crop((int(-ox), 0, nm.width, nm.height)), (0, int(ty)))
        # VS（大きく叩きつける：3 倍 → 1 倍、色ずれ、衝撃の輪）
        if i >= F_VS and leave < 0.6:
            u = (i - F_VS) / 6
            s = 1 + 2.2 * (1 - ease_out(u, 3))
            vs = titletext.sheen(self.vs, (i - F_VS - 8) / 26) if 0 <= i - F_VS - 8 <= 26 else self.vs
            vs = vs.resize((int(vs.width * s), int(vs.height * s)), Image.BILINEAR)
            cx, cy = seam_x(H / 2), H / 2
            if (1 - leave) < 1:
                vs.putalpha(vs.getchannel("A").point(lambda v: int(v * (1 - leave / 0.6))))
            sep = int(18 * max(0.0, 1 - (i - F_VS) / 18))
            if sep:
                r_, g_, b_, a_ = vs.split()
                red = Image.merge("RGBA", (r_, Image.new("L", vs.size, 0), Image.new("L", vs.size, 0), a_.point(lambda v: v // 2)))
                cyan = Image.merge("RGBA", (Image.new("L", vs.size, 0), g_, b_, a_.point(lambda v: v // 2)))
                fr.alpha_composite(red, (int(cx - vs.width / 2 - sep), int(cy - vs.height / 2)))
                fr.alpha_composite(cyan, (int(cx - vs.width / 2 + sep), int(cy - vs.height / 2)))
            fr.alpha_composite(vs, (int(cx - vs.width / 2), int(cy - vs.height / 2)))
            if i - F_VS < 22:                              # 衝撃の輪
                k = (i - F_VS) / 22
                r = 120 + 900 * ease_out(k, 2)
                ring = Image.new("RGBA", (W, H))
                ImageDraw.Draw(ring).ellipse([cx - r, cy - r * 0.62, cx + r, cy + r * 0.62],
                                             outline=(255, 230, 170, int(230 * (1 - k))), width=int(26 * (1 - k)) + 2)
                fr.alpha_composite(ring.filter(ImageFilter.GaussianBlur(3)))
        # 光の粒
        if F_VS <= i < F_OUT + 10:
            d = ImageDraw.Draw(fr)
            for x, y, sp, ph in self.dots:
                yy = (y - (i - F_VS) * 3 * sp) % H
                a = int(140 + 110 * math.sin(i * 0.2 + ph))
                d.ellipse([x - 2, yy - 2, x + 2, yy + 2], fill=(255, 240, 200, a))
        dx, dy = self.shake(i)
        if dx or dy:
            fr = ImageChops.offset(fr, int(dx), int(dy))
        if i >= F_OUT:                                     # 抜けた後に残る暗い膜を消す（透明の所の色は残さない）
            a = np.array(fr)
            a[..., 3] = np.where(a[..., 3] < 4, 0, a[..., 3])
            fr = Image.fromarray(a, "RGBA")
        return fr


def portraits():
    """影環ルミナ・紺星の 1 枚絵（対戦表示用のキャラ絵）"""
    ref = os.path.join(HERE, "ref")
    ru = Image.open(os.path.join(ref, "rumina_vs.png")).convert("RGB")
    ko = Image.open(os.path.join(ref, "konsei_vs.png")).convert("RGB")
    return ru, ko


def make_intro():
    ru, ko = portraits()
    return VSIntro(ru, "影環ルミナ", (170, 230, 60), ko, "紺星", (90, 80, 230), left_focus=(0.5, 0.3), right_focus=(0.42, 0.3))


def main():
    import sys
    sys.path.insert(0, HERE)
    import sound
    ref = os.path.join(HERE, "ref")
    intro = make_intro()
    tmp = os.path.join(HERE, "out", "_vs")
    os.makedirs(tmp, exist_ok=True)
    for i in range(N):
        intro.frame(i).convert("RGB").save(os.path.join(tmp, f"{i:04d}.png"))
    wav = os.path.join(tmp, "a.wav")
    sound.render(intro.sfx, N, FPS, wav, stage_w=320)
    out = os.path.join(HERE, "out", "vs_intro_test.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", os.path.join(tmp, "%04d.png"),
                    "-i", wav, "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-c:a", "aac", "-b:a", "192k",
                    "-shortest", out], check=True)
    for f in os.listdir(tmp):
        os.remove(os.path.join(tmp, f))
    os.rmdir(tmp)
    print(out)


if __name__ == "__main__":
    main()
