# -*- coding: utf-8 -*-
"""演出用の見出し文字（VS・名前・必殺技名）。

  fonts/ の太い書体（SIL OFL）を使い、次を重ねて 1 枚の RGBA にする：
    落ち影 → 外側の光 → 色の太い縁 → 黒い縁 → 縦のグラデーション（金属っぽい塗り）→ 上半分の照り
  斜体（shear）で勢いを出す。sheen(im, u) で光の筋を左から右へ走らせられる。
"""
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
HEAVY = os.path.join(HERE, "fonts", "DelaGothicOne-Regular.ttf")        # 極太ゴシック（VS など）
MINCHO = os.path.join(HERE, "fonts", "ShipporiMinchoB1-ExtraBold.ttf")   # 太い明朝（名前・技名）


def _grad(size, stops):
    """縦のグラデーション。stops = [(位置0〜1, (r,g,b)), ...]"""
    w, h = size
    ys = np.linspace(0, 1, h)
    pos = np.array([p for p, _ in stops])
    cols = np.array([c for _, c in stops], np.float32)
    rgb = np.stack([np.interp(ys, pos, cols[:, k]) for k in range(3)], -1)
    return np.repeat(rgb[:, None, :], w, 1)


def fancy(txt, font, size, stops, edge=(10, 8, 16), rim=None, glow=None, shear=0.18, stroke=None, spacing=0):
    """stops：塗りのグラデーション、edge：黒い縁、rim：その外の色の縁、glow：外側の光"""
    f = ImageFont.truetype(font, size)
    sw = stroke if stroke is not None else max(4, size // 22)
    rw = sw + max(4, size // 28) if rim else sw
    pad = rw + size // 3 + 40
    l, t, r, b = f.getbbox(txt)
    w = r - l + 2 * pad + spacing * (len(txt) - 1)
    h = b - t + 2 * pad
    org = (pad - l, pad - t)

    def mask(width):
        m = Image.new("L", (w, h))
        d = ImageDraw.Draw(m)
        if spacing:
            x = org[0]
            for ch in txt:
                d.text((x, org[1]), ch, font=f, fill=255, stroke_width=width, stroke_fill=255)
                x += f.getlength(ch) + spacing
        else:
            d.text(org, txt, font=f, fill=255, stroke_width=width, stroke_fill=255)
        return m

    body, m_edge, m_rim = mask(0), mask(sw), mask(rw)
    out = Image.new("RGBA", (w, h))
    sh = Image.new("RGBA", (w, h), (0, 0, 0, 0))                     # 落ち影
    sh.putalpha(m_rim.point(lambda v: int(v * 0.7)))
    out.alpha_composite(sh.filter(ImageFilter.GaussianBlur(size // 40 + 1)), (size // 30, size // 24))
    if glow:
        g = Image.new("RGBA", (w, h), glow[:3] + (0,))
        g.putalpha(m_rim.filter(ImageFilter.GaussianBlur(size // 9)).point(lambda v: min(255, int(v * 1.6))))
        out.alpha_composite(g)
    if rim:
        layer = Image.new("RGBA", (w, h), rim[:3] + (255,))
        layer.putalpha(m_rim)
        out.alpha_composite(layer)
    layer = Image.new("RGBA", (w, h), edge[:3] + (255,))
    layer.putalpha(m_edge)
    out.alpha_composite(layer)
    bb = body.getbbox() or (0, 0, w, h)
    fill = np.zeros((h, w, 3), np.float32)
    fill[bb[1]:bb[3]] = _grad((w, bb[3] - bb[1]), stops)
    a = np.asarray(body).astype(np.float32)
    # 上半分の照り：文字の上側に細い白い筋
    hl = np.asarray(body.filter(ImageFilter.GaussianBlur(1)).transform(body.size, Image.AFFINE, (1, 0, 0, 0, 1, size // 18)))
    lit = np.clip(a - hl.astype(np.float32), 0, 255) / 255.0
    fill = fill + (255 - fill) * lit[..., None] * 0.8
    face = Image.fromarray(np.dstack([fill.clip(0, 255), a]).astype(np.uint8), "RGBA")
    out.alpha_composite(face)
    if shear:
        out = out.transform((w + int(h * shear), h), Image.AFFINE, (1, -shear, h * shear * 0.5 + 0, 0, 1, 0),
                            Image.BICUBIC)
    return out.crop(out.getbbox())


def sheen(im, u, width=0.16, strength=0.85):
    """光の筋（斜め）を u=0〜1 で左から右へ。文字の中だけ光る"""
    if not 0 <= u <= 1:
        return im
    w, h = im.size
    xs = np.arange(w)[None, :] + np.arange(h)[:, None] * 0.45
    c = -0.3 * w + u * 1.6 * w
    band = np.clip(1 - np.abs(xs - c) / (width * w), 0, 1) ** 1.5
    a = np.asarray(im).astype(np.float32)
    k = band[..., None] * strength * (a[..., 3:4] / 255.0)
    a[..., :3] = a[..., :3] + (255 - a[..., :3]) * k
    return Image.fromarray(a.clip(0, 255).astype(np.uint8), "RGBA")


def gold(size, txt="VS"):
    return fancy(txt, HEAVY, size, [(0, (255, 255, 236)), (0.42, (255, 214, 90)), (0.55, (214, 120, 20)),
                                    (1, (255, 196, 70))], edge=(24, 10, 4), rim=(255, 246, 210),
                 glow=(255, 130, 20), shear=0.16)


def name(txt, size, col):
    pale = tuple(int(255 - (255 - c) * 0.35) for c in col)
    return fancy(txt, MINCHO, size, [(0, (255, 255, 255)), (0.5, pale), (1, col)], edge=(8, 6, 14),
                 rim=col, glow=col, shear=0.12)


def skill(txt, size, col):
    pale = tuple(int(255 - (255 - c) * 0.3) for c in col)
    return fancy(txt, MINCHO, size, [(0, (255, 255, 255)), (0.45, (255, 255, 255)), (0.6, pale), (1, col)],
                 edge=(6, 4, 10), rim=col, glow=col, shear=0.14, spacing=size // 18)


def tag(txt, size, col):
    """「必殺」の札：色の斜めの札に白い極太文字"""
    f = ImageFont.truetype(HEAVY, size)
    l, t, r, b = f.getbbox(txt)
    w, h = r - l + size, b - t + size // 2
    im = Image.new("RGBA", (w + 20, h + 20))
    d = ImageDraw.Draw(im)
    sk = h * 0.3
    d.polygon([(10 + sk, 10), (10 + w, 10), (10 + w - sk, 10 + h), (10, 10 + h)], fill=(8, 6, 12, 255))
    d.polygon([(14 + sk, 14), (6 + w, 14), (6 + w - sk, 6 + h), (14, 6 + h)], fill=col + (255,))
    d.text((10 + size // 2 - l, 10 + size // 4 - t), txt, font=f, fill=(255, 255, 255, 255),
           stroke_width=max(2, size // 14), stroke_fill=(8, 6, 12, 255))
    return im


if __name__ == "__main__":
    bg = Image.new("RGBA", (1800, 1000), (40, 36, 52, 255))
    bg.alpha_composite(gold(300), (40, 20))
    bg.alpha_composite(name("紫苑", 190, (176, 96, 250)), (700, 40))
    bg.alpha_composite(name("結", 190, (80, 222, 192)), (1300, 40))
    bg.alpha_composite(tag("必殺", 54, (80, 222, 192)), (40, 420))
    bg.alpha_composite(sheen(skill("墨華繚乱", 200, (80, 222, 192)), 0.4), (40, 500))
    bg.alpha_composite(skill("百花毒ノ舞", 160, (176, 96, 250)), (900, 760))
    bg.convert("RGB").save(os.path.join(HERE, "out", "titletext_check.png"))
