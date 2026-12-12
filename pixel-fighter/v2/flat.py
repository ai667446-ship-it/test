# -*- coding: utf-8 -*-
"""フラット塗り（輪郭線なし・2トーン）用のキャンバス。
パーツを下から積み、各パーツは「基本色＋影色」。影は光と反対側（右下）の縁に付く。
上に重なったパーツの縁には、そのパーツの影色を1ドット入れて塊を分ける。
"""
import math
import numpy as np
from PIL import Image, ImageDraw


class Flat:
    def __init__(self, w, h, ox, oy, pal, s=1):
        """s：密度（1＝舞台と同じドット、2＝1ドットを 2×2 に細かく描く HD）。座標は常に舞台のドット単位で渡す"""
        self.s = s
        w, h = w * s, h * s
        self.w, self.h, self.ox, self.oy, self.pal = w, h, ox, oy, dict(pal)
        self.col = np.full((h, w), "", dtype=object)
        self.pid = np.full((h, w), -1, dtype=int)
        self.sep = {}
        self.n = 0

    # ------------------------------------------------ 形
    def _P(self, pts):
        s = self.s
        return [((x + self.ox) * s + (s - 1) / 2, (y + self.oy) * s + (s - 1) / 2) for x, y in pts]

    def poly(self, pts):
        im = Image.new("L", (self.w, self.h), 0)
        ImageDraw.Draw(im).polygon(self._P(pts), fill=255)
        return np.array(im) > 0

    def ellipse(self, cx, cy, rx, ry):
        im = Image.new("L", (self.w, self.h), 0)
        s = self.s
        cx, cy = (cx + self.ox) * s + (s - 1) / 2, (cy + self.oy) * s + (s - 1) / 2
        rx, ry = rx * s, ry * s
        ImageDraw.Draw(im).ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=255)
        return np.array(im) > 0

    def line(self, pts, width=1):
        im = Image.new("L", (self.w, self.h), 0)
        ImageDraw.Draw(im).line(self._P(pts), fill=255, width=width if self.s == 1 or width == 1 else width * self.s - 1)
        return np.array(im) > 0

    def limb(self, a, b, r0, r1):
        """a→b の太さが r0→r1 で変わる手足（カプセル形）。"""
        ax, ay = a
        bx, by = b
        dx, dy = bx - ax, by - ay
        L = math.hypot(dx, dy) or 1
        nx, ny = -dy / L, dx / L
        m = self.poly([(ax + nx * r0, ay + ny * r0), (bx + nx * r1, by + ny * r1),
                       (bx - nx * r1, by - ny * r1), (ax - nx * r0, ay - ny * r0)])
        m |= self.ellipse(ax, ay, r0, r0) | self.ellipse(bx, by, r1, r1)
        return m

    # ------------------------------------------------ 塗り
    def add(self, mask, base, shadow=None, shade=(1, 1), sep=True, hi=True):
        """shade=(dx,dy): 影を付ける方向とドット数。(1,1)=右と下に1ドット"""
        shadow = shadow or base
        pid = self.n
        self.n += 1
        c = np.full(mask.shape, base, dtype=object)
        if shade:
            sx, sy = shade[0] * self.s, shade[1] * self.s
            if sx:
                c[mask & ~shift(mask, -int(math.copysign(1, sx)) * abs(sx), 0)] = shadow
            if sy:
                c[mask & ~shift(mask, 0, -int(math.copysign(1, sy)) * abs(sy))] = shadow
        if self.s > 1 and shade and hi:
            top = mask & ~shift(mask, 0, 1) & (c == base)
            key = base + "^"
            if key not in self.pal:
                self.pal[key] = tuple(min(255, int(v + (255 - v) * 0.22 + 6)) for v in self.pal[base])
            c[top] = key
        self.col[mask] = c[mask]
        self.pid[mask] = pid
        if sep:
            self.sep[pid] = shadow
        return pid

    def paint(self, mask, name, on=None):
        m = mask & (self.pid >= 0)
        if on is not None:
            m &= np.isin(self.pid, on if isinstance(on, (list, tuple)) else [on])
        self.col[m] = name

    def dot(self, x, y, name):
        s = self.s
        for j in range(s):
            for i in range(s):
                self.px((int(round(x)) + self.ox) * s + i, (int(round(y)) + self.oy) * s + j, name)

    def px(self, X, Y, name):
        """キャンバスの 1 画素（HD では 1/2 ドット）を直接塗る"""
        if 0 <= X < self.w and 0 <= Y < self.h:
            self.col[Y, X] = name
            if self.pid[Y, X] < 0:
                self.pid[Y, X] = 10 ** 6

    def stamp(self, x, y, rows, key):
        for j, row in enumerate(rows):
            for i, ch in enumerate(row):
                if ch in key:
                    self.dot(x + i, y + j, key[ch])

    # ------------------------------------------------ 仕上げ
    def image(self):
        col = self.col.copy()
        pid = self.pid
        h, w = pid.shape
        filled = pid >= 0
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            nb = np.full_like(pid, -1)
            nb[max(-dy, 0):h + min(-dy, 0), max(-dx, 0):w + min(-dx, 0)] = \
                pid[max(dy, 0):h + min(dy, 0), max(dx, 0):w + min(dx, 0)]
            edge = filled & (nb >= 0) & (nb < pid) & (pid < 10 ** 6)
            for p, c in self.sep.items():
                col[edge & (pid == p)] = c
        img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        px = img.load()
        ys, xs = np.nonzero(col != "")
        for y, x in zip(ys, xs):
            px[int(x), int(y)] = self.pal[col[y, x]] + (255,)
        if self.s > 1:
            img = hd_finish(img)
        return img


def shift(mask, dx, dy):
    out = np.zeros_like(mask)
    h, w = mask.shape
    out[max(dy, 0):h + min(dy, 0), max(dx, 0):w + min(dx, 0)] = \
        mask[max(-dy, 0):h + min(-dy, 0), max(-dx, 0):w + min(-dx, 0)]
    return out


def _nb(m, dx, dy):
    """m を (dx,dy) ずらしたもの（はみ出しは False）"""
    return shift(m, dx, dy)


def hd_finish(img):
    """HD の仕上げ：①1 画素のとげ・欠けを直す ②シルエットの外に色つきの輪郭（光の側は明るく）
    ③輪郭の L 字の角を落として段差を一定にする（ピクセルパーフェクト）"""
    a = np.array(img)
    rgb = a[..., :3].astype(np.int32)
    m = a[..., 3] > 0
    for _ in range(2):
        n4 = sum(_nb(m, dx, dy).astype(int) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        n8 = n4 + sum(_nb(m, dx, dy).astype(int) for dx, dy in ((1, 1), (-1, 1), (1, -1), (-1, -1)))
        spur = m & (n8 == 0)                       # 細い線（刃・房）は残し、浮いた 1 画素だけ消す
        m &= ~spur
        notch = ~m & (n4 >= 3)
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            src = notch & _nb(m, dx, dy)
            rgb[src] = np.roll(np.roll(rgb, dy, 0), dx, 1)[src]
            notch &= ~src
            m |= src
    # 輪郭：どの向きの内側に接しているかで明るさを変える（光は左上から）
    out = np.zeros_like(m)
    col = np.zeros_like(rgb)
    wgt = np.zeros(m.shape, np.float32)
    for dx, dy, k in ((1, 0, 0.42), (0, 1, 0.42), (-1, 0, 0.26), (0, -1, 0.24)):
        # 隣（dx,dy の向き）に塗りがある外側の画素
        nb_fill = _nb(m, -dx, -dy) & ~m
        src = np.roll(np.roll(rgb, -dy, 0), -dx, 1)
        add = nb_fill & (wgt < k)
        col[add] = (src[add] * k + np.array([12, 10, 26]) * (1 - k)).astype(np.int32)
        wgt[add] = k
        out |= nb_fill
    # L 字の角：横と縦の両方に輪郭があり、その斜めも輪郭なら角を落とす
    for _ in range(1):
        for dx, dy in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
            h_ = _nb(out, -dx, 0)
            v_ = _nb(out, 0, -dy)
            corner = out & h_ & v_ & ~_nb(out, dx, 0) & ~_nb(out, 0, dy)
            # 落としても内側の塗りが外に出ない（角の画素が塗りに斜めでしか触れていない）ときだけ
            touch = _nb(m, -dx, -dy)
            corner &= touch & ~_nb(m, -dx, 0) | corner & touch & ~_nb(m, 0, -dy)
            out &= ~corner
    res = np.zeros_like(a)
    res[m, :3] = rgb[m]
    res[m, 3] = 255
    res[out, :3] = col[out]
    res[out, 3] = 255
    return Image.fromarray(res.astype(np.uint8), "RGBA")
