# -*- coding: utf-8 -*-
"""紫苑（毒属性）の技名：文字も滴も霧も粒も、すべてドット絵で描く。

  低い解像度（1 ドット＝q px）の小さな絵を毎フレーム描いて、拡大（にじませない）して重ねる。
  フレーム番号だけで絵が決まる（状態を持たない）ので、ヒットストップで止めても崩れない。

  動き（i＝出始めてからのフレーム）
    0–3    技を出した側から勢いよく滑り込む（文字は白く光る）
    3–9    一瞬大きく → 定位置へ（インパクト）
    9〜     文字の下端から毒がにじんで膨らみ、雫になって落ち、床で弾けて小さな飛沫。各滴は周期でループ
    常に    文字のまわりに薄い毒霧（市松の網目で半透明）と、ゆっくり昇る紫の粒
    最後    文字がドット単位でほどけ、紫の粒になって昇って消える
"""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import ui_kit

INK = (10, 6, 14)
SHADES = [(236, 206, 255), (206, 150, 255), (168, 88, 240), (128, 52, 200), (96, 30, 160)]   # 文字の塗り（上→下）
RIM = (70, 16, 110)
DROP = [(196, 120, 255), (150, 70, 230), (100, 34, 170)]
MIST = (120, 50, 170)
SPARK = [(214, 160, 255), (168, 88, 240), (240, 220, 255)]


def _dilate(m):
    o = m.copy()
    o[1:] |= m[:-1]; o[:-1] |= m[1:]; o[:, 1:] |= m[:, :-1]; o[:, :-1] |= m[:, 1:]
    return o


class PoisonTitle:
    IN, PUNCH, OUT = 3, 9, 12

    def __init__(self, name, attr="毒術", q=4, size=30, seed=5):
        self.q = q
        f = ImageFont.truetype(ui_kit.MINCHO, size)
        l, t, r, b = f.getbbox(name)
        gap = max(1, size // 9)
        tw = int(sum(f.getlength(c) for c in name) + gap * (len(name) - 1)) + 2
        th = b - t + 2
        m = Image.new("L", (tw, th))
        d = ImageDraw.Draw(m)
        x = 1
        for c in name:                                   # 1 文字ずつ（字間を少し開ける）
            d.text((x - l, 1 - t), c, font=f, fill=255)
            x += f.getlength(c) + gap
        body = np.asarray(m) > 120                       # にじみなしの 2 値（ドットの角を立てる）
        # 右へ傾けて鋭さを出す（行ごとにずらす：ドットの段々のまま）
        sh = th // 5
        bw = tw + sh
        sk = np.zeros((th, bw), bool)
        for y in range(th):
            dx = int(round(sh * (1 - y / th)))
            sk[y, dx:dx + tw] = body[y]
        body = sk
        self.pad_x, self.pad_top, self.room = 10, 9, 26  # 周りの余白（霧・粒）と、下の滴の落ちる場所
        H = th + self.pad_top + self.room
        W = bw + 2 * self.pad_x
        self.W, self.H = W, H
        self.mask = np.zeros((H, W), bool)
        self.mask[self.pad_top:self.pad_top + th, self.pad_x:self.pad_x + bw] = body
        edge = _dilate(self.mask) & ~self.mask
        rim = _dilate(_dilate(self.mask)) & ~self.mask & ~edge
        # 文字の色：上から下へ段々。上端 1 ドットは明るい照り
        rgb = np.zeros((H, W, 3), np.uint8)
        a = np.zeros((H, W), np.uint8)
        y0, y1 = self.pad_top, self.pad_top + th
        for y in range(y0, y1):
            k = min(len(SHADES) - 1, int((y - y0) / th * len(SHADES)))
            rgb[y][self.mask[y]] = SHADES[k]
        top = self.mask & ~np.roll(self.mask, 1, 0)
        rgb[top] = (250, 240, 255)
        a[self.mask] = 255
        rgb[edge] = INK
        a[edge] = 255
        rgb[rim] = RIM
        a[rim] = 230
        self.rgb, self.a = rgb, a
        self.letters = self.mask.copy()
        self.th = th
        self.backing = True
        # 影（右下へ 1 ドット）
        sh_m = np.zeros_like(self.mask)
        sh_m[1:, 1:] = (self.mask | edge | rim)[:-1, :-1]
        self.shadow = sh_m & ~(self.mask | edge | rim)
        # 滴の出どころ：文字の下端（真下が空いている）ドット
        rng = np.random.default_rng(seed)
        below = self.mask & ~np.roll(self.mask, -1, 0)
        ys, xs = np.nonzero(below)
        low = ys >= y0 + th * 0.55                           # 文字の下半分の端だけ
        cand = sorted(set(zip(xs[low], ys[low])))
        best = {}
        for x_, y_ in cand:                                  # 列ごとに一番下
            if y_ > best.get(x_, -1):
                best[x_] = y_
        cols = sorted(best)
        n = max(4, len(name) * 2)
        pick = [cols[int(j)] for j in np.linspace(2, len(cols) - 3, n)] if len(cols) > 6 else cols
        self.drips = []
        for j, x_ in enumerate(pick):
            self.drips.append(dict(x=x_ + int(rng.integers(-1, 2)) * 0, y=best[x_], T=int(rng.integers(46, 74)),
                                   off=int(rng.integers(0, 40)), big=rng.random() < 0.4))
        self.floor = y1 + self.room - 3
        # 霧と粒
        self.mist = [(rng.uniform(0, W), rng.uniform(y0 - 4, y1 + 6), rng.uniform(4, 9), rng.uniform(0, 6.28))
                     for _ in range(12)]
        self.sparks = [(rng.uniform(4, W - 4), rng.uniform(0, 1), rng.uniform(0.18, 0.4), int(rng.integers(0, 3)))
                       for _ in range(22)]
        self.dissolve = rng.random((H, W))
        attr_im = ui_kit.dot_label(attr, int(30 * q / 4), (255, 255, 255), bg=(150, 70, 220))
        self.attr = attr_im

    # --------------------------------------------------------------
    def _px(self, cv, x, y, col, al=255):
        x, y = int(round(x)), int(round(y))
        if 0 <= x < self.W and 0 <= y < self.H:
            cv[y, x, :3] = col
            cv[y, x, 3] = max(cv[y, x, 3], al)

    def render(self, i, hold):
        """低解像度の 1 枚（RGBA ndarray）。i < 0 や消え終わりは None"""
        end = self.PUNCH + hold
        if i < 0 or i >= end + self.OUT:
            return None
        W, H = self.W, self.H
        cv = np.zeros((H, W, 4), np.uint8)
        live = i < end
        # ---- 毒霧（市松の網目で半透明・ゆっくり揺れる）
        fade_all = 1.0 if live else max(0.0, 1 - (i - end) / self.OUT)
        if i >= self.IN:
            yy, xx = np.mgrid[0:H, 0:W]
            checker = ((xx + yy + i // 10) % 2 == 0)
            for mx, my, r, ph in self.mist:
                cx = mx + math.sin(i / 40 + ph) * 3
                cy = my + math.cos(i / 55 + ph) * 1.5
                inside = (xx - cx) ** 2 / (r * 1.8) ** 2 + (yy - cy) ** 2 / r ** 2 < 1
                sel = inside & checker & (cv[..., 3] == 0)
                cv[sel, :3] = MIST
                cv[sel, 3] = int(95 * fade_all * min(1.0, (i - self.IN) / 10))
        # ---- 文字の後ろの黒い板（刃のように斜め・端は段々）：どんな背景でも文字を読めるように
        if self.backing and i >= 1:
            v_ = 1.0 if live else max(0.0, 1 - (i - end) / 6)
            y0b, y1b = self.pad_top - 2, self.pad_top + self.th + 2
            for y in range(y0b, y1b):
                sk_ = (y1b - y) // 2
                x0b = 3 + sk_
                x1b = W - 3 - (y - y0b) // 2
                row = cv[y, x0b:x1b]
                emp = row[:, 3] == 0
                row[emp] = (12, 6, 18, int(190 * v_))
            for x in range(3 + (y1b - y0b) // 2, W - 3):       # 上下の紫の細線
                if live:
                    cv[y0b - 1, x] = (150, 70, 220, 255)
            for x in range(3, W - 3 - (y1b - y0b) // 2):
                if live:
                    cv[y1b, x] = (110, 40, 170, 255)
        # ---- 影と文字
        if live or i < end + self.OUT:
            v = 0.0 if live else (i - end) / self.OUT
            keep = self.dissolve >= v if not live else np.ones((H, W), bool)
            sh = self.shadow & keep
            cv[sh] = (0, 0, 0, 150)
            sel = (self.a > 0) & keep
            cv[sel, :3] = self.rgb[sel]
            cv[sel, 3] = self.a[sel]
            if i < self.IN + 2:                               # 入りの瞬間は白く光る
                cv[self.mask & keep, :3] = (255, 255, 255)
            if not live:                                      # ほどけたドットは紫の粒になって昇る
                gone = self.letters & ~keep & (self.dissolve > v - 0.35)
                ys, xs = np.nonzero(gone)
                for y_, x_ in zip(ys[::2], xs[::2]):
                    k = (v - self.dissolve[y_, x_]) * self.OUT
                    self._px(cv, x_ + math.sin(x_ * 1.7 + k) * 1.2, y_ - k * 1.4,
                             SPARK[(x_ + y_) % 3], int(255 * (1 - (v - self.dissolve[y_, x_]) / 0.35)))
        # ---- 毒の滴（下端からにじむ → 膨らむ → 落ちる → 弾ける）
        if i >= self.PUNCH and live:
            t0 = i - self.PUNCH
            for dr in self.drips:
                k = t0 - dr["off"]
                if k < 0:
                    continue
                k %= dr["T"]
                x, y = dr["x"], dr["y"]
                grow = 22 if dr["big"] else 16
                if k < grow:                                  # 文字の端から垂れ下がり、先が膨らむ
                    L = 1 + int(4 * k / grow)
                    for j in range(L):
                        self._px(cv, x, y + 1 + j, DROP[min(2, j)])
                        if j < 2:
                            self._px(cv, x + 1, y + 1 + j, DROP[1])   # 付け根は 2 ドット幅
                    if L >= 3:
                        for dx, dy in ((-1, 0), (1, 0), (0, 1), (-1, 1), (1, 1)):
                            self._px(cv, x + dx, y + L + dy, DROP[1 if dy == 0 else 2])
                        self._px(cv, x, y + L, DROP[0])        # 照り
                    continue
                k2 = k - grow
                fy = y + 6 + 0.08 * k2 * k2                   # 落下（重力）
                if fy < self.floor:
                    r_ = 1 if dr["big"] else 0
                    for dx in range(-r_, r_ + 1):              # 雫（大きいのは 3×3）
                        for dy in range(0, 2 + r_):
                            self._px(cv, x + dx, fy + dy, DROP[1] if dy else DROP[0])
                    self._px(cv, x, fy - 1, DROP[2], 170)      # 尾
                    self._px(cv, x, fy - 2, DROP[2], 90)
                    self._px(cv, x, y + 1, DROP[2])            # 元にわずかに残る
                    continue
                t_hit = math.sqrt((self.floor - y - 6) / 0.08)
                s = k2 - t_hit                                # 床で弾ける
                if s < 12:
                    n = 8 if dr["big"] else 6
                    for j in range(n):
                        ang = math.pi * (0.12 + 0.76 * j / (n - 1))
                        vx, vy = math.cos(ang) * 1.0, -math.sin(ang) * (1.0 if j % 2 else 0.7)
                        px = x + vx * s * 1.2
                        py = self.floor + vy * s * 1.5 + 0.13 * s * s
                        al = int(255 * (1 - s / 12))
                        self._px(cv, px, py, DROP[j % 2], al)
                        if dr["big"] and s < 6:
                            self._px(cv, px + 1, py, DROP[2], al)
                    if s < 8:
                        w_ = 1 + int(min(s, 4))                # 床に広がる小さな毒だまり
                        for dx in range(-w_, w_ + 1):
                            self._px(cv, x + dx, self.floor + 2, DROP[2], int(220 * (1 - s / 8)))
        # ---- 昇る紫の粒（またたく）
        if i >= self.IN:
            for sx, ph, sp, c in self.sparks:
                yv = (ph * H - (i * sp)) % H
                if (i // 6 + int(ph * 10)) % 3 == 0:
                    continue
                x = sx + math.sin(i / 20 + ph * 6) * 1.5
                if self.mask[int(yv) % H, int(x) % W]:
                    continue                                  # 文字の上には乗せない（輪郭を邪魔しない）
                self._px(cv, x, yv, SPARK[c], int(220 * fade_all))
        return cv

    def frame(self, i, hold):
        """出力用：拡大した RGBA。入りの滑り込みと一瞬の拡大もここで（拡大もドット単位）"""
        cv = self.render(i, hold)
        if cv is None:
            return None
        im = Image.fromarray(cv, "RGBA")
        if self.IN <= i < self.PUNCH:                         # 一瞬大きく
            u = (i - self.IN) / (self.PUNCH - self.IN)
            s = 1 + 0.22 * (1 - u) ** 2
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
        if i < self.IN:                                       # 出した側から滑り込む
            k = 1 - i / self.IN
            x += int(k * k * 500) * (1 if side > 0 else -1)
        frame.alpha_composite(im, (int(x), int(y)))
        end = self.PUNCH + hold
        if self.IN <= i < end:                                # 属性の札
            ax = x + self.pad_x * self.q + 10
            frame.alpha_composite(self.attr, (int(ax), int(y + self.pad_top * self.q - self.attr.height - 2)))


if __name__ == "__main__":
    import os
    HERE = os.path.dirname(os.path.abspath(__file__))
    pt = PoisonTitle("百花毒ノ舞", "必殺", q=4)
    pt2 = PoisonTitle("毒蝕の印", "毒術", q=4)
    frames = [1, 4, 6, 12, 30, 45, 60, 75, 90, 100, 108, 114]
    sheet = Image.new("RGB", (960 * 3, 300 * 4), (200, 196, 188))
    for j, i in enumerate(frames):
        bg = Image.new("RGBA", (1920, 600), (198, 194, 186, 255))
        pt.draw(bg, i, 90, side=1, y=40)
        pt2.draw(bg, i, 90, side=-1, y=300)
        sheet.paste(bg.convert("RGB").resize((960, 300)), ((j % 3) * 960, (j // 3) * 300))
        if i == 60:
            bg.crop((900, 0, 1920, 330)).convert("RGB").save(os.path.join(HERE, "out", "poison_title_zoom.png"))
    sheet.save(os.path.join(HERE, "out", "poison_title_check.png"))
