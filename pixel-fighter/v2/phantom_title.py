# -*- coding: utf-8 -*-
"""影環ルミナ（幻・風属性）の技名：文字も魔法陣も光の欠片も、すべてドット絵で描く。

  低い解像度（1 ドット＝q px）の小さな絵を毎フレーム描いて、拡大（にじませない）して重ねる。
  フレーム番号だけで絵が決まる（状態を持たない）ので、ヒットストップで止めても崩れない。

  動き（i＝出始めてからのフレーム）
    0–7    文字の後ろにライムの魔法陣が描かれていく。風上（左）から光の欠片が吹き寄せられて文字の形に集まる
    7–11   集まりきって白く光り、一瞬大きく（インパクト）
    11〜   魔法陣がゆっくり回る。光の欠片が風に流れる。周期で細いレーザーが帯の下を走り抜け、
           文字が一瞬ずれた残像（幻）を見せる
    最後   文字が光の欠片にほどけ、風下（右）へ吹き散らされて消える
"""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import ui_kit

INK = (10, 14, 8)
SHADES = [(255, 255, 255), (246, 255, 220), (230, 252, 160), (206, 244, 96), (176, 222, 60)]
RIM = (150, 210, 40)
LIME = [(47, 90, 8), (127, 210, 26), (196, 244, 60), (242, 255, 184), (255, 255, 255)]


def _dilate(m):
    o = m.copy()
    o[1:] |= m[:-1]; o[:-1] |= m[1:]; o[:, 1:] |= m[:, :-1]; o[:, :-1] |= m[:, 1:]
    return o


class PhantomTitle:
    IN, SETTLE, PUNCH, OUT = 7, 7, 11, 14

    def __init__(self, name, attr="幻術", q=4, size=34, seed=21):
        self.q = q
        f = ImageFont.truetype(ui_kit.MINCHO, size)
        l, t, r, b = f.getbbox(name)
        gap = max(2, size // 9)
        tw = int(sum(f.getlength(c) for c in name) + gap * (len(name) - 1)) + 2
        th = b - t + 2
        m = Image.new("L", (tw, th))
        d = ImageDraw.Draw(m)
        x = 1
        for c in name:
            d.text((x - l, 1 - t), c, font=f, fill=255)
            x += f.getlength(c) + gap
        body = np.asarray(m) > 110
        body = body | np.roll(body, 1, 1)
        self.pad_x, self.pad_top, self.room = 16, 12, 10
        H = th + self.pad_top + self.room
        W = tw + 2 * self.pad_x
        self.W, self.H, self.th, self.tw = W, H, th, tw
        self.mask = np.zeros((H, W), bool)
        self.mask[self.pad_top:self.pad_top + th, self.pad_x:self.pad_x + tw] = body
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
        a[rim] = 210
        self.rgb, self.a = rgb, a
        self.full = self.mask | edge | rim
        sh_m = np.zeros_like(self.mask)
        sh_m[1:, 1:] = self.full[:-1, :-1]
        self.shadow = sh_m & ~self.full
        rng = np.random.default_rng(seed)
        ys, xs = np.nonzero(self.full)
        self.px_list = np.stack([xs, ys], 1)
        n = len(xs)
        self.scat = np.stack([-rng.uniform(20, 70, n), rng.uniform(-9, 9, n)], 1)    # 入り：風上（左）から
        self.blow = np.stack([rng.uniform(25, 80, n), rng.uniform(-12, 4, n)], 1)    # 出口：風下（右）へ
        self.order = rng.random(n)
        self.motes = [(rng.uniform(0, W), rng.uniform(2, H - 2), rng.uniform(0.4, 1.1), int(rng.integers(0, 200)))
                      for _ in range(14)]
        self.attr = ui_kit.dot_label(attr, int(30 * q / 4), (16, 22, 8), bg=(196, 244, 60))

    # --------------------------------------------------------------
    def _px(self, cv, x, y, col, al=255):
        x, y = int(round(x)), int(round(y))
        if 0 <= x < self.W and 0 <= y < self.H:
            cv[y, x, :3] = col
            cv[y, x, 3] = max(cv[y, x, 3], al)

    def _circle(self, cv, cx, cy, r, rot, al, draw_u=1.0):
        """寝かせた魔法陣：外輪（描かれていく）・目盛り・六芒星"""
        sq = 0.42
        n = max(16, int(r * 6))
        for k in range(int(n * draw_u)):
            an = k / n * math.tau + rot
            self._px(cv, cx + math.cos(an) * r, cy + math.sin(an) * r * sq, LIME[2], al)
        for k in range(int(12 * draw_u)):
            an = k / 12 * math.tau - rot * 1.5
            for rr in (r * 0.78, r * 0.86):
                self._px(cv, cx + math.cos(an) * rr, cy + math.sin(an) * rr * sq, LIME[3], al)
        if draw_u >= 1:
            for tri in (0, 1):
                pts = [(cx + math.cos(rot * 0.7 + tri * math.pi / 3 + k * math.tau / 3) * r * 0.7,
                        cy + math.sin(rot * 0.7 + tri * math.pi / 3 + k * math.tau / 3) * r * 0.7 * sq) for k in range(3)]
                for j in range(3):
                    (x0, y0), (x1, y1) = pts[j], pts[(j + 1) % 3]
                    L = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
                    for s in range(0, L, 2):
                        self._px(cv, x0 + (x1 - x0) * s / L, y0 + (y1 - y0) * s / L, LIME[1], al)

    def _letters(self, cv, dx=0, al_mul=1.0, white=False, tint=None):
        rgb, a, sh = self.rgb, self.a, self.shadow
        if dx:
            rgb, a, sh = np.roll(rgb, dx, 1), np.roll(a, dx, 1), np.roll(sh, dx, 1)
        cv[sh] = (0, 0, 0, int(140 * al_mul))
        sel = a > 0
        cv[sel, :3] = rgb[sel] if tint is None else tint
        cv[sel, 3] = (a[sel] * al_mul).astype(np.uint8)
        if white:
            m = sel & (rgb.sum(-1) > 450)
            cv[m, :3] = (255, 255, 255)

    def _pixels(self, cv, off, u_each, cols):
        """文字の画素を光の欠片として off だけずらして置く（u_each：画素ごとの進み 0–1）"""
        for (x, y), (ox, oy), u in zip(self.px_list, off, u_each):
            if u <= 0:
                continue
            self._px(cv, x + ox * (1 - u), y + oy * (1 - u), cols[int(u * (len(cols) - 1))], int(255 * min(1, u * 2)))

    def render(self, i, hold):
        end = self.PUNCH + hold
        if i < 0 or i >= end + self.OUT:
            return None
        W, H = self.W, self.H
        cv = np.zeros((H, W, 4), np.uint8)
        live = i < end
        cx, cy = self.pad_x + self.tw / 2, self.pad_top + self.th / 2
        y0b, y1b = self.pad_top - 3, self.pad_top + self.th + 3
        # ---- 黒い斜めの板（上にライム、下に淡いライムの細線）
        if live and i >= 2:
            for y in range(y0b, y1b):
                x0b = 4 + (y1b - y) // 3
                x1b = W - 4 - (y - y0b) // 3
                row = cv[y, x0b:x1b]
                row[row[:, 3] == 0] = (12, 16, 10, 210)
            for x in range(4 + (y1b - y0b) // 3, W - 4):
                cv[y0b - 1, x] = LIME[2] + (255,)
            for x in range(4, W - 4 - (y1b - y0b) // 3):
                cv[y1b, x] = LIME[3] + (255,)
        # ---- 文字の後ろの魔法陣（描かれていく → 回る）
        r = min(self.tw * 0.36, 30)
        if live:
            self._circle(cv, cx, cy + 2, r, i * 0.03, 150 if i >= self.PUNCH else 200, draw_u=min(1.0, i / 7))
        else:
            u = (i - end) / self.OUT
            self._circle(cv, cx, cy + 2, r * (1 + u * 0.3), i * 0.03, int(150 * (1 - u)))
        # ---- 風に流れる光の欠片
        for mx, my, sp, ph in self.motes:
            x = (mx + (i + ph) * sp) % (W + 10) - 5
            y = my + math.sin((i + ph) * 0.08) * 2
            if self.full[int(min(H - 1, max(0, y))), int(min(W - 1, max(0, x)))]:
                continue
            c = LIME[3] if (i + ph) % 20 < 10 else LIME[2]
            self._px(cv, x, y, c, 220)
            if (i + ph) % 37 < 5:
                self._px(cv, x - 1, y, LIME[1], 160)
        # ---- 文字
        if live:
            if i < self.IN:                                       # 風上から吹き寄せられて集まる
                u = i / self.IN
                each = np.clip((u * 1.6 - self.order * 0.6), 0, 1)
                self._pixels(cv, self.scat, each, [LIME[1], LIME[2], LIME[3], LIME[4]])
            else:
                ghost = i >= self.PUNCH and (i - self.PUNCH) % 56 < 4     # 幻の残像
                if ghost:
                    self._letters(cv, dx=3, al_mul=0.45, tint=LIME[2])
                self._letters(cv, white=i < self.IN + 2)
                k = (i - self.PUNCH) % 64 if i >= self.PUNCH else -1   # 細いレーザーが帯の下を走る
                if 0 <= k < 10:
                    xh = 4 + (W - 8) * k / 9
                    for x in range(4, int(xh)):
                        fa = max(0.0, 1 - (xh - x) / 40)
                        self._px(cv, x, y1b + 2, LIME[3], int(255 * fa))
                    self._px(cv, xh, y1b + 2, (255, 255, 255), 255)
                    self._px(cv, xh, y1b + 1, LIME[2], 200)
                    self._px(cv, xh, y1b + 3, LIME[2], 200)
        else:                                                     # 光の欠片にほどけて風下へ
            u = (i - end) / self.OUT
            keep = self.order > u * 1.3
            cv2 = np.zeros_like(cv)
            self._letters(cv2, al_mul=1.0)
            ys, xs = self.px_list[:, 1], self.px_list[:, 0]
            gone = ~keep
            cv2[ys[gone], xs[gone], 3] = 0
            sel = cv2[..., 3] > 0
            cv[sel] = cv2[sel]
            v = np.clip((u * 1.3 - self.order), 0, 1)
            for (x, y), (ox, oy), w in zip(self.px_list, self.blow, v):
                if 0 < w < 1:
                    self._px(cv, x + ox * w, y + oy * w, LIME[3] if w < 0.5 else LIME[1], int(255 * (1 - w)))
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
    t1 = PhantomTitle("万環レーザー", "必殺", q=4)
    t2 = PhantomTitle("連環陣", "幻術", q=4)
    frames = [1, 3, 5, 8, 12, 24, 58, 66, 80, 104, 108, 112]
    sheet = Image.new("RGB", (960 * 3, 300 * 4), (40, 44, 60))
    for j, i in enumerate(frames):
        bg = Image.new("RGBA", (1920, 600), (120, 130, 140, 255))
        t1.draw(bg, i, 90, side=-1, y=20)
        t2.draw(bg, i, 90, side=1, y=300)
        sheet.paste(bg.convert("RGB").resize((960, 300)), ((j % 3) * 960, (j // 3) * 300))
        if i == 66:
            bg.crop((0, 0, 1100, 330)).convert("RGB").save(os.path.join(HERE, "out", "phantom_title_zoom.png"))
    sheet.save(os.path.join(HERE, "out", "phantom_title_check.png"))
