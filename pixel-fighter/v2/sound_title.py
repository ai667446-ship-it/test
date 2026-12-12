# -*- coding: utf-8 -*-
"""鳴海 しずく（音・振動属性）の技名：文字も波紋も波形も星も、すべてドット絵で描く。

  低い解像度（1 ドット＝q px）の小さな絵を毎フレーム描いて、拡大（にじませない）して重ねる。
  フレーム番号だけで絵が決まる（状態を持たない）ので、ヒットストップで止めても崩れない。

  動き（i＝出始めてからのフレーム）
    0–4    文字の中心から音の波紋（同心の輪）が広がり、文字が横に激しく震えながら現れる
    4–10   震えがおさまって定位置へ。一瞬大きく（インパクト）
    10〜    文字の下を波形（オシロスコープの線）が流れ、文字が 1 文字ずつ順に小さく跳ねる（イコライザーのように）
            周期で文字の後ろから波紋の輪が広がる。金の四芒星がまたたく
    最後    文字が横の走査線ごとにずれて揺れながら薄れ、最後に小さな波紋を残して消える（音が消えていく）
"""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import ui_kit

INK = (26, 28, 40)                                 # チャコール
SHADES = [(255, 255, 255), (236, 244, 255), (206, 226, 252), (172, 204, 246), (146, 182, 236)]
RIM = (246, 150, 168)                              # コーラルピンクの縁
WAVE = [(120, 220, 236), (190, 240, 250)]          # 瞳のターコイズ
RING = (180, 206, 250)
STAR = [(255, 214, 110), (230, 160, 50)]


def _dilate(m):
    o = m.copy()
    o[1:] |= m[:-1]; o[:-1] |= m[1:]; o[:, 1:] |= m[:, :-1]; o[:, :-1] |= m[:, 1:]
    return o


class SoundTitle:
    IN, SETTLE, PUNCH, OUT = 4, 8, 12, 14

    def __init__(self, name, attr="音術", q=4, size=34, seed=11):
        self.q = q
        f = ImageFont.truetype(ui_kit.MINCHO, size)
        l, t, r, b = f.getbbox(name)
        gap = max(2, size // 8)
        tw = int(sum(f.getlength(c) for c in name) + gap * (len(name) - 1)) + 2
        th = b - t + 2
        m = Image.new("L", (tw, th))
        d = ImageDraw.Draw(m)
        x = 1
        spans = []
        for c in name:
            d.text((x - l, 1 - t), c, font=f, fill=255)
            spans.append((int(x), int(x + f.getlength(c))))
            x += f.getlength(c) + gap
        body = np.asarray(m) > 110
        body = body | np.roll(body, 1, 1)
        self.pad_x, self.pad_top, self.room = 14, 12, 12
        H = th + self.pad_top + self.room
        W = tw + 2 * self.pad_x
        self.W, self.H, self.th, self.tw = W, H, th, tw
        self.mask = np.zeros((H, W), bool)
        self.mask[self.pad_top:self.pad_top + th, self.pad_x:self.pad_x + tw] = body
        self.spans = [(a + self.pad_x, b_ + self.pad_x) for a, b_ in spans]
        edge = _dilate(self.mask) & ~self.mask
        rim = _dilate(_dilate(self.mask)) & ~self.mask & ~edge
        rgb = np.zeros((H, W, 3), np.uint8)
        a = np.zeros((H, W), np.uint8)
        y0 = self.pad_top
        for y in range(y0, y0 + th):
            k = min(len(SHADES) - 1, int((y - y0) / th * len(SHADES)))
            rgb[y][self.mask[y]] = SHADES[k]
        a[self.mask] = 255
        rgb[edge] = INK
        a[edge] = 255
        rgb[rim] = RIM
        a[rim] = 235
        self.rgb, self.a = rgb, a
        self.full = self.mask | edge | rim
        sh_m = np.zeros_like(self.mask)
        sh_m[1:, 1:] = self.full[:-1, :-1]
        self.shadow = sh_m & ~self.full
        rng = np.random.default_rng(seed)
        self.stars = [(rng.uniform(4, W - 4), rng.uniform(2, H - 3), int(rng.integers(0, 70))) for _ in range(7)]
        self.row_noise = rng.integers(-1, 2, size=H)
        self.attr = ui_kit.dot_label(attr, int(30 * q / 4), (255, 255, 255), bg=(232, 120, 146))

    # --------------------------------------------------------------
    def _px(self, cv, x, y, col, al=255):
        x, y = int(round(x)), int(round(y))
        if 0 <= x < self.W and 0 <= y < self.H:
            cv[y, x, :3] = col
            cv[y, x, 3] = max(cv[y, x, 3], al)

    def _ring(self, cv, cx, cy, r, col, al, sq=0.55, dotted=False):
        n = max(12, int(r * 5))
        for k in range(n):
            if dotted and k % 2:
                continue
            an = k / n * math.tau
            self._px(cv, cx + math.cos(an) * r, cy + math.sin(an) * r * sq, col, al)

    def _star(self, cv, x, y, s, al=255):
        self._px(cv, x, y, (255, 250, 230), al)
        for d_ in range(1, s + 1):
            c = STAR[0] if d_ < s else STAR[1]
            for dx, dy in ((d_, 0), (-d_, 0), (0, d_), (0, -d_)):
                self._px(cv, x + dx, y + dy, c, al)

    def _letters(self, cv, shift_rows=None, hop=None, al_mul=1.0, white=False):
        """文字を描く。shift_rows[y]＝その行の横ずれ、hop[x]＝その列の上下のずれ"""
        H, W = self.H, self.W
        rgb, a, full, sh = self.rgb, self.a, self.full, self.shadow
        if hop is not None:
            rgb2, a2, full2, sh2 = np.zeros_like(rgb), np.zeros_like(a), np.zeros_like(full), np.zeros_like(sh)
            for x0, x1 in self.spans:
                dy = hop.get((x0, x1), 0)
                sl = slice(max(0, x0 - 3), min(W, x1 + 3))
                rgb2[:, sl] = np.roll(rgb[:, sl], -dy, 0)
                a2[:, sl] = np.roll(a[:, sl], -dy, 0)
                full2[:, sl] = np.roll(full[:, sl], -dy, 0)
                sh2[:, sl] = np.roll(sh[:, sl], -dy, 0)
            rgb, a, full, sh = rgb2, a2, full2, sh2
        if shift_rows is not None:
            rgb, a, full, sh = rgb.copy(), a.copy(), full.copy(), sh.copy()
            for y in range(H):
                dx = int(shift_rows[y])
                if dx:
                    rgb[y] = np.roll(rgb[y], dx, 0); a[y] = np.roll(a[y], dx, 0)
                    sh[y] = np.roll(sh[y], dx, 0); full[y] = np.roll(full[y], dx, 0)
        cv[sh] = (0, 0, 0, int(140 * al_mul))
        sel = a > 0
        cv[sel, :3] = rgb[sel]
        cv[sel, 3] = (a[sel] * al_mul).astype(np.uint8)
        if white:
            m = sel & (rgb.sum(-1) > 500)
            cv[m, :3] = (255, 255, 255)

    def render(self, i, hold):
        end = self.PUNCH + hold
        if i < 0 or i >= end + self.OUT:
            return None
        W, H = self.W, self.H
        cv = np.zeros((H, W, 4), np.uint8)
        live = i < end
        cx, cy = self.pad_x + self.tw / 2, self.pad_top + self.th / 2
        y0b, y1b = self.pad_top - 3, self.pad_top + self.th + 3
        # ---- 文字の後ろのチャコールの板（斜め）：上に金、下に淡い青の細線
        if live and i >= 2:
            for y in range(y0b, y1b):
                x0b = 4 + (y1b - y) // 3
                x1b = W - 4 - (y - y0b) // 3
                row = cv[y, x0b:x1b]
                row[row[:, 3] == 0] = (22, 24, 36, 205)
            for x in range(4 + (y1b - y0b) // 3, W - 4):
                cv[y0b - 1, x] = STAR[0] + (255,)
            for x in range(4, W - 4 - (y1b - y0b) // 3):
                cv[y1b, x] = RING + (255,)
        # ---- 入り：中心から広がる同心の波紋
        if i < 14:
            for k in range(3):
                r = (i - k * 3) * 6.5
                if r > 0:
                    self._ring(cv, cx, cy, r, RING if k else (255, 255, 255), int(255 * max(0, 1 - i / 14)), sq=0.45)
        # ---- 周期の波紋（文字の後ろから広がる・点線）
        if live and i >= self.PUNCH:
            k = (i - self.PUNCH) % 48
            if k < 30:
                r = 6 + k * 2.2
                self._ring(cv, cx, cy, r, RING, int(200 * (1 - k / 30)), sq=0.42, dotted=True)
        # ---- 波形（文字の下を流れるオシロスコープの線）
        if live and i >= self.SETTLE:
            yb = y1b + 4
            amp_in = min(1.0, (i - self.SETTLE) / 10)
            prev = None
            for x in range(6, W - 6):
                env = math.sin(math.pi * (x - 6) / (W - 12))
                v = (math.sin(x * 0.55 - i * 0.35) * 0.6 + math.sin(x * 1.3 + i * 0.22) * 0.4)
                y = yb + v * 3.2 * env * amp_in
                if prev is not None:
                    for yy in range(int(min(prev, y)), int(max(prev, y)) + 1):
                        self._px(cv, x, yy, WAVE[0], 230)
                self._px(cv, x, y, WAVE[1], 255)
                prev = y
        # ---- 文字
        if live:
            if i < self.IN:
                return cv if i < 1 else self._enter(cv, i)
            if i < self.SETTLE:                                 # 横の震えがおさまっていく
                amp = 4 * (1 - (i - self.IN) / (self.SETTLE - self.IN))
                rows = [int(round(amp * math.sin(y * 1.7 + i * 2.1))) for y in range(H)]
                self._letters(cv, shift_rows=rows, white=i < self.IN + 2)
            else:
                hop = {}
                k = (i - self.PUNCH) // 4
                n = len(self.spans)
                if i >= self.PUNCH:                             # 1 文字ずつ順に小さく跳ねる
                    j = k % (n + 3)
                    if j < n:
                        hop[self.spans[j]] = 1
                self._letters(cv, hop=hop)
        else:                                                   # 出口：走査線ごとにずれて薄れる
            u = (i - end) / self.OUT
            rows = [int(round(self.row_noise[y] * u * 10 + math.sin(y * 0.9 + i) * u * 6)) for y in range(H)]
            self._letters(cv, shift_rows=rows, al_mul=max(0.0, 1 - u))
            self._ring(cv, cx, cy, 8 + u * 40, RING, int(220 * (1 - u)), sq=0.45)
        # ---- 金の四芒星（またたく・文字の上には乗せない）
        if live and i >= self.SETTLE:
            for sx, sy, ph in self.stars:
                tt = (i + ph) % 70
                if tt > 10 or self.full[int(sy), int(sx)]:
                    continue
                s = 2 if 3 <= tt <= 6 else 1
                self._star(cv, sx, sy, s)
        return cv

    def _enter(self, cv, i):
        amp = 10
        rows = [int(round(amp * math.sin(y * 1.3 + i * 2.7) * (1 if (y // 2) % 2 else -1))) for y in range(self.H)]
        self._letters(cv, shift_rows=rows, white=True)
        return cv

    def frame(self, i, hold):
        cv = self.render(i, hold)
        if cv is None:
            return None
        im = Image.fromarray(cv, "RGBA")
        if self.SETTLE <= i < self.PUNCH:                       # 一瞬大きく
            u = (i - self.SETTLE) / (self.PUNCH - self.SETTLE)
            s = 1 + 0.18 * (1 - u) ** 2
            w2, h2 = int(im.width * s), int(im.height * s)
            big = im.resize((w2, h2), Image.NEAREST)
            im = big.crop(((w2 - im.width) // 2, (h2 - im.height) // 2,
                           (w2 - im.width) // 2 + im.width, (h2 - im.height) // 2 + im.height))
        return im.resize((im.width * self.q, im.height * self.q), Image.NEAREST)

    def draw(self, frame, i, hold, side=1, y=150, margin=30):
        im = self.frame(i, hold)
        if im is None:
            return
        W = frame.width
        x = W - margin - im.width if side > 0 else margin
        frame.alpha_composite(im, (int(x), int(y)))
        if self.SETTLE <= i < self.PUNCH + hold:                # 属性の札
            ax = x + self.pad_x * self.q + 10
            frame.alpha_composite(self.attr, (int(ax), int(y + (self.pad_top - 3) * self.q - self.attr.height - 6)))


if __name__ == "__main__":
    import os
    HERE = os.path.dirname(os.path.abspath(__file__))
    t1 = SoundTitle("共鳴崩", "必殺", q=4)
    t2 = SoundTitle("響刃", "音術", q=4)
    frames = [1, 3, 6, 10, 14, 24, 40, 58, 80, 100, 106, 112]
    sheet = Image.new("RGB", (960 * 3, 300 * 4), (40, 44, 60))
    for j, i in enumerate(frames):
        bg = Image.new("RGBA", (1920, 600), (150, 160, 182, 255))
        t1.draw(bg, i, 90, side=1, y=20)
        t2.draw(bg, i, 90, side=-1, y=300)
        sheet.paste(bg.convert("RGB").resize((960, 300)), ((j % 3) * 960, (j // 3) * 300))
        if i == 58:
            bg.crop((900, 0, 1920, 330)).convert("RGB").save(os.path.join(HERE, "out", "sound_title_zoom.png"))
    sheet.save(os.path.join(HERE, "out", "sound_title_check.png"))
