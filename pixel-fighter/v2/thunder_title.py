# -*- coding: utf-8 -*-
"""天ヶ瀬 夕斗（雷属性）の技名：文字も稲妻も火花も、すべてドット絵で描く。

  低い解像度（1 ドット＝q px）の小さな絵を毎フレーム描いて、拡大（にじませない）して重ねる。
  フレーム番号だけで絵が決まる（状態を持たない）ので、ヒットストップで止めても崩れない。

  動き（i＝出始めてからのフレーム）
    0–3    上から稲妻が落ちて、画面が白く光る
    3–6    文字が横に裂けた帯（電気のノイズ）からカチッと揃う
    6–12   一瞬大きく → 定位置へ（インパクト）
    12〜    文字の輪郭を小さな電撃が這い、文字と文字の間を弧が跳ぶ。周期で全体が白く明滅し、上から細い稲妻
    常に    十字の火花がまたたき、白い桜の花びらが少しだけ流れる
    最後    文字が横一線の光に縮んで、技を出した側と反対へ駆け抜けて消える（瞬雷）
"""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import ui_kit

INK = (6, 8, 20)
SHADES = [(255, 255, 255), (214, 232, 255), (150, 196, 255), (84, 140, 255), (52, 92, 220)]   # 文字の塗り（上→下）
RIM = (28, 40, 120)
BOLT = (255, 255, 255)
GLOW = (110, 170, 255)
GLOW2 = (60, 100, 230)
GOLD = (232, 190, 90)
PETAL = [(250, 246, 255), (214, 210, 240)]


def _dilate(m):
    o = m.copy()
    o[1:] |= m[:-1]; o[:-1] |= m[1:]; o[:, 1:] |= m[:, :-1]; o[:, :-1] |= m[:, 1:]
    return o


def _line(x0, y0, x1, y1):
    """ドットの直線（Bresenham）"""
    x0, y0, x1, y1 = int(round(x0)), int(round(y0)), int(round(x1)), int(round(y1))
    dx, dy = abs(x1 - x0), -abs(y1 - y0)
    sx, sy = (1 if x0 < x1 else -1), (1 if y0 < y1 else -1)
    err = dx + dy
    while True:
        yield x0, y0
        if x0 == x1 and y0 == y1:
            return
        e2 = 2 * err
        if e2 >= dy:
            err += dy; x0 += sx
        if e2 <= dx:
            err += dx; y0 += sy


class ThunderTitle:
    IN, SNAP, PUNCH, OUT = 3, 6, 12, 10

    def __init__(self, name, attr="雷術", q=4, size=34, seed=7):
        self.q = q
        f = ImageFont.truetype(ui_kit.MINCHO, size)   # 太ゴシックだと「雷」「閃」の中が潰れるので明朝を太らせて使う
        l, t, r, b = f.getbbox(name)
        gap = max(1, size // 12)
        tw = int(sum(f.getlength(c) for c in name) + gap * (len(name) - 1)) + 2
        th = b - t + 2
        m = Image.new("L", (tw, th))
        d = ImageDraw.Draw(m)
        x = 1
        self.cx = []                                     # 文字ごとの中心（弧の跳ぶ先）
        for c in name:
            d.text((x - l, 1 - t), c, font=f, fill=255)
            self.cx.append(x + f.getlength(c) / 2)
            x += f.getlength(c) + gap
        body = np.asarray(m) > 110
        body = body | np.roll(body, 1, 1)                # 横に 1 ドット太らせる（縦画が細すぎないように）
        # 前へ傾けて速さを出す（行ごとにずらす：ドットの段々のまま）
        sh = th // 4
        bw = tw + sh
        sk = np.zeros((th, bw), bool)
        for y in range(th):
            dx = int(round(sh * (1 - y / th)))
            sk[y, dx:dx + tw] = body[y]
        body = sk
        self.pad_x, self.pad_top, self.room = 12, 18, 8  # 上は稲妻の落ちてくる場所
        H = th + self.pad_top + self.room
        W = bw + 2 * self.pad_x
        self.W, self.H, self.th, self.bw = W, H, th, bw
        self.cx = [self.pad_x + c + sh / 2 for c in self.cx]
        self.mask = np.zeros((H, W), bool)
        self.mask[self.pad_top:self.pad_top + th, self.pad_x:self.pad_x + bw] = body
        edge = _dilate(self.mask) & ~self.mask
        rim = _dilate(_dilate(self.mask)) & ~self.mask & ~edge
        rgb = np.zeros((H, W, 3), np.uint8)
        a = np.zeros((H, W), np.uint8)
        y0, y1 = self.pad_top, self.pad_top + th
        for y in range(y0, y1):
            k = min(len(SHADES) - 1, int((y - y0) / th * len(SHADES)))
            rgb[y][self.mask[y]] = SHADES[k]
        # 文字の中を斜めに走る 1 ドットの白い筋（刃の照り）
        top = self.mask & ~np.roll(self.mask, 1, 0)           # 上端 1 ドットは白い照り
        rgb[top] = (255, 255, 255)
        a[self.mask] = 255
        rgb[edge] = INK
        a[edge] = 255
        rgb[rim] = RIM
        a[rim] = 235
        self.rgb, self.a = rgb, a
        self.edge = edge
        sh_m = np.zeros_like(self.mask)
        sh_m[1:, 1:] = (self.mask | edge | rim)[:-1, :-1]
        self.shadow = sh_m & ~(self.mask | edge | rim)
        # 輪郭の点（電撃が這う道）
        ey, ex = np.nonzero(edge)
        self.edge_pts = list(zip(ex, ey))
        rng = np.random.default_rng(seed)
        self.seed = seed
        self.sparks = [(rng.uniform(2, W - 2), rng.uniform(2, H - 2), int(rng.integers(0, 60)))
                       for _ in range(16)]
        self.petals = [(rng.uniform(0, 1), rng.uniform(0.25, 0.5), rng.uniform(0, 6.28)) for _ in range(4)]
        self.slice_dx = rng.integers(-14, 15, size=th)    # 入りの横ノイズ
        self.attr = ui_kit.dot_label(attr, int(30 * q / 4), (255, 255, 255), bg=(44, 84, 210))

    # --------------------------------------------------------------
    def _px(self, cv, x, y, col, al=255):
        x, y = int(round(x)), int(round(y))
        if 0 <= x < self.W and 0 <= y < self.H:
            cv[y, x, :3] = col
            cv[y, x, 3] = max(cv[y, x, 3], al)

    def _bolt(self, cv, x0, y0, x1, y1, key, al=255, branch=True):
        """ジグザグの稲妻：芯は白 1 ドット、まわりに青い光 1 ドット"""
        rng = np.random.default_rng(self.seed * 1000 + key)
        n = max(3, int(abs(y1 - y0) / 3))
        pts = [(x0, y0)]
        for j in range(1, n):
            u = j / n
            pts.append((x0 + (x1 - x0) * u + rng.integers(-3, 4), y0 + (y1 - y0) * u))
        pts.append((x1, y1))
        core = []
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            core += list(_line(ax, ay, bx, by))
        for x, y in core:
            for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                self._px(cv, x + dx, y + dy, GLOW, int(al * 0.8))
        for x, y in core:
            self._px(cv, x, y, BOLT, al)
        if branch and len(pts) > 3:                       # 枝分かれ 1 本
            bx, by = pts[len(pts) // 2]
            ex_ = bx + rng.choice([-1, 1]) * rng.integers(4, 8)
            for x, y in _line(bx, by, ex_, by + rng.integers(3, 6)):
                self._px(cv, x, y, GLOW, int(al * 0.9))

    def _arc(self, cv, x0, y0, x1, y1, key, al=255):
        """文字の間を跳ぶ小さな弧（横向きのジグザグ）"""
        rng = np.random.default_rng(self.seed * 7000 + key)
        n = max(3, int(abs(x1 - x0) / 3))
        prev = (x0, y0)
        for j in range(1, n + 1):
            u = j / n
            p = (x0 + (x1 - x0) * u, y0 + (y1 - y0) * u - math.sin(u * math.pi) * 4 + (rng.integers(-2, 3) if j < n else 0))
            for x, y in _line(*prev, *p):
                if not self.mask[min(self.H - 1, max(0, y)), min(self.W - 1, max(0, x))]:
                    self._px(cv, x, y, BOLT if j % 2 else GLOW, al)
            prev = p

    def render(self, i, hold):
        end = self.PUNCH + hold
        if i < 0 or i >= end + self.OUT:
            return None
        W, H = self.W, self.H
        cv = np.zeros((H, W, 4), np.uint8)
        live = i < end
        y0b, y1b = self.pad_top - 2, self.pad_top + self.th + 2
        # ---- 文字の後ろの紺の板（斜め・上下に金の細線）：どんな背景でも文字を読めるように
        if live and i >= self.IN:
            for y in range(y0b, y1b):
                x0b = 3 + (y1b - y) // 2
                x1b = W - 3 - (y - y0b) // 2
                row = cv[y, x0b:x1b]
                row[row[:, 3] == 0] = (8, 12, 34, 200)
            for x in range(3 + (y1b - y0b) // 2, W - 3):
                cv[y0b - 1, x] = GOLD + (255,)
            for x in range(3, W - 3 - (y1b - y0b) // 2):
                cv[y1b, x] = (44, 84, 210, 255)
        # ---- 入り：上から落ちる太い稲妻
        if i < self.SNAP:
            tx = self.cx[0] + (self.cx[-1] - self.cx[0]) * 0.35
            for dx in (0, 1):                                 # 芯を 2 ドット幅に
                self._bolt(cv, tx + 6 + dx, 0, tx + dx, self.pad_top + self.th - 2, key=1)
            self._bolt(cv, tx - 2, 0, tx - 10, self.pad_top + 4, key=2, al=220, branch=False)
            self._bolt(cv, tx + 10, 0, tx + 18, self.pad_top + 2, key=3, al=180, branch=False)
            if i < 2:                                         # 落ちた瞬間、帯のあたりが白く光る
                for y in range(y0b, y1b):                     # 帯と同じ斜めの形で
                    row = cv[y, 3 + (y1b - y) // 2:W - 3 - (y - y0b) // 2]
                    row[row[:, 3] == 0] = (220, 236, 255, 170 if i == 0 else 90)
        # ---- 文字（出口は横一線に縮んで駆け抜ける）
        if live and i >= self.IN:
            src_rgb, src_a, shadow = self.rgb, self.a, self.shadow
            if i < self.SNAP:                                 # 横に裂けた帯 → 揃う
                k = 1 - (i - self.IN) / (self.SNAP - self.IN)
                rgb2 = np.zeros_like(src_rgb); a2 = np.zeros_like(src_a)
                for r_ in range(self.th):
                    y = self.pad_top + r_
                    dx = int(self.slice_dx[(r_ // 3) % len(self.slice_dx)] * k)
                    rgb2[y] = np.roll(src_rgb[y], dx, 0)
                    a2[y] = np.roll(src_a[y], dx, 0)
                for y in list(range(0, self.pad_top)) + list(range(self.pad_top + self.th, H)):
                    rgb2[y], a2[y] = src_rgb[y], src_a[y]
                src_rgb, src_a = rgb2, a2
            cv[shadow] = (0, 0, 0, 150)
            sel = src_a > 0
            cv[sel, :3] = src_rgb[sel]
            cv[sel, 3] = src_a[sel]
            flick = (i - self.PUNCH) % 54
            if i < self.SNAP + 2 or (i >= self.PUNCH and flick < 2):    # 白く明滅
                cv[self.mask & sel, :3] = (255, 255, 255)
            if i >= self.PUNCH and flick < 5:                 # 明滅にあわせて上から細い稲妻
                cyc = (i - self.PUNCH) // 54
                ci = self.cx[cyc % len(self.cx)]
                self._bolt(cv, ci + 5, 0, ci, self.pad_top, key=100 + cyc, al=255 if flick < 3 else 140,
                           branch=False)
        if not live:                                          # 横一線の光になって駆け抜ける
            u = (i - end) / self.OUT
            cy = self.pad_top + self.th // 2
            half = max(1, int((self.th // 2) * (1 - min(1, u * 3))))
            x_l = self.pad_x + int(u * u * W * 1.2)
            for y in range(cy - half, cy + half + 1):
                for x in range(x_l, W):
                    c = BOLT if y == cy else GLOW
                    self._px(cv, x, y, c, int(255 * (1 - u)))
            for k in range(4):                                # 速度線
                y = cy + (k - 1.5) * 5
                for x in range(max(0, x_l - 30), x_l):
                    if (x + k * 3) % 4:
                        self._px(cv, x, y, GLOW2, int(200 * (1 - u)))
            return cv
        # ---- 輪郭を這う電撃（短い白い線が輪郭の上を走る）
        if i >= self.PUNCH and self.edge_pts:
            n = len(self.edge_pts)
            for j in range(3):
                start = ((i - self.PUNCH) * 7 + j * n // 3) % n
                for s in range(6):
                    x, y = self.edge_pts[(start + s * 3) % n]
                    self._px(cv, x, y, BOLT if s % 2 == 0 else GLOW)
        # ---- 文字と文字の間を跳ぶ弧（ときどき）
        if i >= self.PUNCH and len(self.cx) > 1:
            k = (i - self.PUNCH) // 4
            if k % 5 in (0, 1):
                a_ = (k // 5) % (len(self.cx) - 1)
                y = self.pad_top - 1
                self._arc(cv, self.cx[a_], y, self.cx[a_ + 1], y, key=k // 5)
        # ---- 十字の火花（またたく）
        if i >= self.SNAP:
            for sx, sy, ph in self.sparks:
                t = (i + ph) % 60
                if t > 6 or self.mask[int(sy), int(sx)]:
                    continue
                r_ = 1 if t in (2, 3, 4) else 0
                self._px(cv, sx, sy, BOLT)
                for d_ in range(1, r_ + 1):
                    for dx, dy in ((d_, 0), (-d_, 0), (0, d_), (0, -d_)):
                        self._px(cv, sx + dx, sy + dy, GLOW)
        # ---- 白い桜の花びら（少しだけ・文字の上は通さない）
        if i >= self.PUNCH:
            for ph, sp, w in self.petals:
                x = (ph * W + (i - self.PUNCH) * sp) % W
                y = (self.pad_top - 6) + ((ph * 37 + (i - self.PUNCH) * sp * 0.5) % (self.th + 14))
                y += math.sin(i / 14 + w) * 2
                if self.mask[int(y) % H, int(x) % W]:
                    continue
                self._px(cv, x, y, PETAL[0], 220)
                self._px(cv, x + 1, y, PETAL[1], 200)
        return cv

    def frame(self, i, hold):
        cv = self.render(i, hold)
        if cv is None:
            return None
        im = Image.fromarray(cv, "RGBA")
        if self.SNAP <= i < self.PUNCH:                       # 一瞬大きく
            u = (i - self.SNAP) / (self.PUNCH - self.SNAP)
            s = 1 + 0.2 * (1 - u) ** 2
            w2, h2 = int(im.width * s), int(im.height * s)
            big = im.resize((w2, h2), Image.NEAREST)
            im = big.crop(((w2 - im.width) // 2, (h2 - im.height) // 2,
                           (w2 - im.width) // 2 + im.width, (h2 - im.height) // 2 + im.height))
        return im.resize((im.width * self.q, im.height * self.q), Image.NEAREST)

    def draw(self, frame, i, hold, side=1, y=150, margin=30):
        im = self.frame(i, hold)
        if im is None:
            return
        if side < 0 and i >= self.PUNCH + hold:               # 駆け抜けは技を出した側と反対へ
            im = im.transpose(Image.FLIP_LEFT_RIGHT)
        W = frame.width
        x = W - margin - im.width if side > 0 else margin
        frame.alpha_composite(im, (int(x), int(y)))
        if self.SNAP <= i < self.PUNCH + hold:                # 属性の札
            ax = x + self.pad_x * self.q + 10
            frame.alpha_composite(self.attr, (int(ax), int(y + self.pad_top * self.q - self.attr.height - 6)))


if __name__ == "__main__":
    import os
    HERE = os.path.dirname(os.path.abspath(__file__))
    t1 = ThunderTitle("天雷一閃", "必殺", q=4)
    t2 = ThunderTitle("雷連斬", "雷術", q=4)
    frames = [0, 2, 4, 7, 12, 14, 30, 45, 66, 100, 104, 108]
    sheet = Image.new("RGB", (960 * 3, 300 * 4), (40, 44, 60))
    for j, i in enumerate(frames):
        bg = Image.new("RGBA", (1920, 600), (120, 130, 150, 255))
        t1.draw(bg, i, 90, side=1, y=20)
        t2.draw(bg, i, 90, side=-1, y=300)
        sheet.paste(bg.convert("RGB").resize((960, 300)), ((j % 3) * 960, (j // 3) * 300))
        if i == 66:
            bg.crop((900, 0, 1920, 330)).convert("RGB").save(os.path.join(HERE, "out", "thunder_title_zoom.png"))
    sheet.save(os.path.join(HERE, "out", "thunder_title_check.png"))
