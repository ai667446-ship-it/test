# -*- coding: utf-8 -*-
"""必殺技のカットイン（高解像度の絵を、画面を斜めに横切る帯の中で見せる）。

  素材：ref/cutin/cutin_<名前>.png（人物・緑 #00FF00 の背景）と cutin_<名前>_bg.png（背景・人物なし）
  CutIn(...).frame(i) → 1920×1080 の重ね絵（i = カットインが始まってからのフレーム数, 0〜N-1）

■ 動き（60fps・N=54 フレーム ≒ 0.9 秒）
  0–7    画面が暗くなり、帯が細い線から一気に開く（白い閃光）
  7–46   背景はゆっくり、人物は速く流れる（奥行き）。集中線が帯の中を走る。技名が反対側から滑り込む
  46–54  帯が線に閉じて消える
左側のキャラ（side=-1）は人物が左・技名が右、右側のキャラ（side=1）はその逆。
"""
import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

import titletext
import ui_kit
from poison_title import PoisonTitle
from ink_title import InkTitle
from thunder_title import ThunderTitle
from sound_title import SoundTitle
from revana_title import RevanaTitle

HERE = os.path.dirname(os.path.abspath(__file__))
W, H = 1920, 1080
N = 54
MINCHO = "/usr/share/fonts/truetype/fonts-japanese-mincho.ttf"
GOTHIC = "/usr/share/fonts/truetype/fonts-japanese-gothic.ttf"


def chroma(path):
    """緑の背景を抜く。半透明の縁は緑を差し引いて元の色に戻す（緑かぶりを消す）"""
    a = np.asarray(Image.open(path).convert("RGB")).astype(np.float32)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    key = g - np.maximum(r, b)
    alpha = np.clip(1 - key / 235.0, 0, 1)
    alpha[alpha < 0.08] = 0
    al = np.maximum(alpha, 1e-3)
    g2 = (g - (1 - alpha) * 255) / al                       # 緑との混ざりを解く
    g2 = np.minimum(np.clip(g2, 0, 255), np.where(key > 0, np.maximum(r, b), 255))   # 緑かぶりを消す
    hh, ww = alpha.shape                                     # 絵の外周で切れている水・墨などは縁をぼかす
    fx_ = np.minimum(np.arange(ww), np.arange(ww)[::-1]) / 140.0
    fy_ = np.minimum(np.arange(hh), np.arange(hh)[::-1]) / 140.0
    alpha = alpha * np.clip(np.minimum(fy_[:, None], fx_[None, :]), 0, 1)
    out = np.dstack([r, g2, b, alpha * 255]).clip(0, 255).astype(np.uint8)
    im = Image.fromarray(out, "RGBA")
    m = im.getchannel("A").filter(ImageFilter.MinFilter(3))   # 縁を 1px 削る
    im.putalpha(Image.fromarray(np.minimum(np.asarray(m), np.asarray(im.getchannel("A")))))
    return im


def _ease_out(u):
    return 1 - (1 - u) ** 3


class CutIn:
    def __init__(self, name, attr, title, color, side=-1, ink=False, art=None, face_y=0.3):
        """art：人物の切り抜きがないときは、1 枚絵（人物入り）を背景として流す。face_y は顔の高さ（絵の高さに対する割合）"""
        d = os.path.join(HERE, "ref", "cutin")
        if art is not None:
            self.char = None
            self.bg = Image.open(os.path.join(HERE, art)).convert("RGBA")
        else:
            self.char = chroma(os.path.join(d, f"cutin_{name}.png"))
            self.bg = Image.open(os.path.join(d, f"cutin_{name}_bg.png")).convert("RGBA")
        self.attr, self.title, self.col, self.side, self.ink = attr, title, color, side, ink
        self.name = name
        # 帯の大きさに合わせて拡大
        bw = int(W * 1.25)
        self.bg = self.bg.resize((bw, int(self.bg.height * bw / self.bg.width)), Image.LANCZOS)
        if side > 0:
            self.bg = self.bg.transpose(Image.FLIP_LEFT_RIGHT)
        self.bg_y = (H - self.bg.height) // 2
        if self.char is None:                                  # 顔を帯の中ほどに
            self.bg_y = int(min(0, max(H - self.bg.height, H / 2 - 30 - self.bg.height * face_y)))
        else:
            ch = int(H * 0.98)
            self.char = self.char.resize((int(self.char.width * ch / self.char.height), ch), Image.LANCZOS)
        self.text = self._title_image()
        self.ptitle = (PoisonTitle(title, attr, q=6, size=30) if name == "shion" else
                       InkTitle(title, attr, q=6, size=30) if name == "yui" else
                       ThunderTitle(title, attr, q=6, size=32) if name == "yuto" else
                       SoundTitle(title, attr, q=6, size=32) if name == "shizuku" else
                       RevanaTitle(title, attr, q=6, size=32) if name == "revana" else None)   # 属性ごとの動く技名
        rng = np.random.default_rng(7)
        self.lines = [(rng.uniform(0, 1), rng.uniform(0.05, 0.95), rng.uniform(140, 420), rng.uniform(2, 7),
                       rng.uniform(0.6, 1.4)) for _ in range(34)]

    def _title_image(self):
        """技名プレート（ui_kit：結は筆文字と墨の払い、紫苑は刃の板）。対戦中の技名と同じ見た目"""
        im = ui_kit.skill_image(self.name, self.title, self.attr, 150)
        if im.width > 1150:
            im = im.resize((1150, int(im.height * 1150 / im.width)), Image.LANCZOS)
        return im

    def _band(self, open_):
        """帯の四隅（右上がり）。open_：0=線, 1=全開"""
        hh = 290 * open_
        tilt = 90 * self.side                   # 左のキャラ（side=-1）は右上がり
        cy_l, cy_r = H / 2 - tilt, H / 2 + tilt
        return [(-40, cy_l - hh), (W + 40, cy_r - hh), (W + 40, cy_r + hh), (-40, cy_l + hh)]

    def frame(self, i):
        out = Image.new("RGBA", (W, H))
        if i < 0 or i >= N:
            return out
        if i < 7:
            op = _ease_out(i / 7)
        elif i >= N - 8:
            op = 1 - (i - (N - 8)) / 8
        else:
            op = 1.0
        dim = min(1.0, i / 4) if i < N - 8 else op
        out.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, int(150 * dim))))
        band = self._band(max(0.02, op))
        mask = Image.new("L", (W, H))
        ImageDraw.Draw(mask).polygon(band, fill=255)
        u = i / (N - 1)
        s = self.side
        # 中身：背景（ゆっくり）→ 集中線 → 人物（速く）→ 技名
        lay = Image.new("RGBA", (W, H), (240, 236, 228, 255) if self.ink else (16, 10, 28, 255))
        bx = int(-(self.bg.width - W) * (0.15 + 0.5 * u)) if s < 0 else int(-(self.bg.width - W) * (0.65 - 0.5 * u))
        lay.alpha_composite(self.bg, (bx, self.bg_y))
        d = ImageDraw.Draw(lay)
        for x0, y0, ln, w, sp in self.lines:
            x = ((x0 + u * sp * 2.2) % 1.3 - 0.15) * W
            if s > 0:
                x = W - x
            y = band[0][1] + (band[3][1] - band[0][1]) * y0 + (x / W - 0.5) * (band[0][1] - band[1][1])
            col = (20, 20, 26, 150) if self.ink else (255, 255, 255, 120)
            d.line([(x, y), (x - s * ln, y)], fill=col, width=int(w))
        slide = _ease_out(min(1.0, i / 12))
        cw = self.char.width if self.char is not None else 0
        if s < 0:
            cx = int(-cw * 0.35 + (W * 0.02 + cw * 0.35) * slide + 60 * u)
        else:
            cx = int(W + cw * 0.35 - (W * 0.02 + cw * 0.35 + cw) * slide - 60 * u)
        if self.char is not None:
            lay.alpha_composite(self.char, (cx, (H - self.char.height) // 2 + 20))
        ts = _ease_out(min(1.0, max(0.0, (i - 6) / 12)))
        tw, th = self.text.size
        if s < 0:
            tx = int(W + 40 - (tw + 120) * ts)
        else:
            tx = int(-tw - 40 + (tw + 120) * ts)
        ty = int(H / 2 - th / 2 + 80)
        if self.ptitle is not None:                     # 紫苑＝毒の滴る技名、結＝墨で書く技名（ドット絵で動く）
            i0 = 6
            hold = N - 12 - i0 - self.ptitle.PUNCH
            ph = self.ptitle.H * self.ptitle.q
            self.ptitle.draw(lay, i - i0, hold, side=-s, y=int(H / 2 - ph / 2 + 70), margin=70)
        else:
            lay.alpha_composite(self.text, (tx, ty))
        out.paste(lay, (0, 0), mask)
        # 帯の縁：黒い太線＋色の細線
        d = ImageDraw.Draw(out)
        (x0_, y0_), (x1_, y1_), (x2_, y2_), (x3_, y3_) = band
        for (pa, pb) in (((x0_, y0_), (x1_, y1_)), ((x3_, y3_), (x2_, y2_))):
            d.line([pa, pb], fill=(8, 8, 12, 255), width=16)
            d.line([pa, pb], fill=self.col + (255,), width=5)
        if i < 6:                                                   # 開く瞬間の閃光
            out.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, int(200 * (1 - i / 6)))))
        return out


if __name__ == "__main__":
    import sys
    SETS = {"yui": ("必殺", "墨華繚乱", (80, 222, 192), -1, True),
            "shion": ("必殺", "百花毒ノ舞", (178, 92, 230), 1, False),
            "nagi": ("必殺", "蒼渦の奔流", (90, 170, 255), 1, False),
            "yuto": ("必殺", "天雷一閃", (84, 140, 255), -1, False),
            "shizuku": ("必殺", "共鳴崩", (150, 196, 250), 1, False)}
    for name in sys.argv[1:] or ["yui"]:
        attr, title, col, side, ink = SETS[name]
        c = CutIn(name, attr, title, col, side=side, ink=ink)
        sheet = Image.new("RGB", (960 * 3, 540 * 2))
        for j, i in enumerate((3, 10, 20, 32, 44, 50)):
            bg = Image.new("RGBA", (W, H), (200, 196, 188, 255))
            bg.alpha_composite(c.frame(i))
            sheet.paste(bg.convert("RGB").resize((960, 540)), ((j % 3) * 960, (j // 3) * 540))
        sheet.save(os.path.join(HERE, "out", f"cutin_{name}_check.png"))
