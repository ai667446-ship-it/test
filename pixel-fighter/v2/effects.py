# -*- coding: utf-8 -*-
"""技のエフェクト（ドット絵）。anim.py から毎フレーム呼ぶ。

炎と煙は「熱量マップ」に丸い塊を足していき、しきい値＋ディザで数段階の色に落とす（build/fx.py と同じ考え方を
毎フレーム速く描けるように numpy でまとめた版）。火花は線、土煙は煙と同じ描き方で地面に沿わせる。

  Shockwave  当たりの白い煙の衝撃波（三日月形に広がって薄れる）
  Sparks     火花（当たった方向へ飛び散り、重力で落ちながら色が冷える）
  Ember      狐火の火の粉（ゆらめきながら昇って消える）
  Dust       床の土煙（踏み込み・踏み切り・着地）
  FoxSwirl   舞：体のまわりを回る狐火（奥側は体の後ろ、手前側は体の前）
  Kyubi      決め「緋扇・九尾焔」：振り下ろした軌跡の炎の三日月＋扇から伸びる九本の炎の尾
  Explosion  爆発：白熱した芯 → 火の玉（ふくらみながら昇って冷える）→ 黒煙。破片と地面の衝撃の輪つき
  Meteor     狐火の火球：九本の尾の先から放物線で飛び、着いた所で爆発する（爆撃）
"""
import math
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "build"))
from engine import PAL  # noqa: E402

BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0
FIRE = [PAL[k] for k in ("fire5", "fire4", "fire3", "fire2", "fire1", "fire0")]
FIRE_LV = [0.10, 0.22, 0.38, 0.58, 0.80, 1.05]
SMOKE = [PAL[k] for k in ("white3", "white2", "white1", "white0")]
SMOKE_LV = [0.16, 0.34, 0.60, 0.95]
DUST = [(76, 64, 108), (110, 98, 138), (150, 140, 172)]
DUST_LV = [0.18, 0.40, 0.75]
SMOKE_DARK = [(34, 28, 46), (52, 44, 66), (78, 68, 92), (108, 98, 120)]
SMOKE_DARK_LV = [0.15, 0.35, 0.62, 0.95]
SPARK_COL = [PAL["fire0"], PAL["fire1"], PAL["fire2"], PAL["fire3"], PAL["fire4"]]


class Field:
    """熱量マップ。blob で丸い塊を足し、render でドット絵の色に落とす"""

    def __init__(self, w, h):
        self.w, self.h = w, h
        self.f = np.zeros((h, w))
        self.dith = np.tile(BAYER, (h // 4 + 1, w // 4 + 1))[:h, :w]

    def clear(self):
        self.f[:] = 0

    def blob(self, x, y, r, amt=1.0, sx=1.0, sy=1.0, mode="add"):
        """mode="max"：重なったら明るい方を取る（もこもこした塊の形が残る。爆発用）"""
        if r <= 0.05 or amt <= 0:
            return
        x0, x1 = int(max(0, x - r * sx * 2.5)), int(min(self.w, x + r * sx * 2.5 + 1))
        y0, y1 = int(max(0, y - r * sy * 2.5)), int(min(self.h, y + r * sy * 2.5 + 1))
        if x0 >= x1 or y0 >= y1:
            return
        yy, xx = np.mgrid[y0:y1, x0:x1]
        dx, dy = (xx - x) / (r * sx), (yy - y) / (r * sy)
        v = amt * np.exp(-(dx * dx + dy * dy))
        if mode == "max":
            np.maximum(self.f[y0:y1, x0:x1], v, out=self.f[y0:y1, x0:x1])
        else:
            self.f[y0:y1, x0:x1] += v

    def stroke(self, pts, r0, r1, amt=1.0, step=1.2):
        total = sum(math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)) or 1
        acc = 0
        for i in range(len(pts) - 1):
            a, b = pts[i], pts[i + 1]
            seg = math.dist(a, b)
            n = max(1, int(seg / step))
            for k in range(n):
                u = k / n
                tt = (acc + seg * u) / total
                self.blob(a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u, r0 + (r1 - r0) * tt, amt)
            acc += seg

    def render(self, ramp, levels, noise=0.10):
        v = self.f + (self.dith - 0.5) * noise
        lev = np.full(v.shape, -1, dtype=int)
        for i, th in enumerate(levels):
            lev[v > th] = i
        out = np.zeros((self.h, self.w, 4), np.uint8)
        m = lev >= 0
        out[m, :3] = np.array(ramp, np.uint8)[lev[m]]
        out[m, 3] = 255
        return Image.fromarray(out, "RGBA")


# ------------------------------------------------------------------ 個々のエフェクト
class Effect:
    layer = "front"      # front: キャラの前 / back: キャラの後ろ
    dead = False

    def update(self):
        pass

    def draw(self, fx):
        pass


class Shockwave(Effect):
    """白い煙の衝撃波。打った向き dir（ラジアン）へ開いた三日月が広がって薄れる"""

    def __init__(self, x, y, dir, size=1.0, rng=None, span=150, flat=0.85, thick=1.0):
        self.x, self.y, self.dir, self.size, self.thick = x, y, dir, size, thick
        self.span, self.flat = math.radians(span), flat
        self.t, self.life = 0, int(20 + 10 * size)
        rng = rng or np.random.default_rng(1)
        self.jit = rng.uniform(-1, 1, 40)

    def update(self):
        self.t += 1
        self.dead = self.t >= self.life

    def draw(self, fx):
        u = self.t / self.life
        r = (6 + 22 * self.size) * (1 - (1 - u) ** 2.5) + 3
        amt = 1.25 * (1 - u) ** 1.3
        th = (2.6 + 1.5 * self.size) * (1 - u * 0.6) * self.thick
        ring = self.span >= math.tau - 1e-6
        n = 40 if ring else 26
        span = self.span
        for i in range(n):
            a = self.dir - span / 2 + span * i / (n - (0 if ring else 1))
            edge = 1.0 if ring else math.sin(math.pi * i / (n - 1))           # 両端ほど細く
            rr = r * (1 + 0.08 * self.jit[i % 40])
            # 進む向きへ少しずらした三日月（中心が打点より手前）。輪のときは中心のまま
            off = 0 if ring else 0.35
            cx = self.x - math.cos(self.dir) * r * off
            cy = self.y - math.sin(self.dir) * r * off
            fx.smoke.blob(cx + math.cos(a) * rr, cy + math.sin(a) * rr * self.flat,
                          th * (0.4 + 0.6 * edge), amt * (0.5 + 0.5 * edge))


class Sparks(Effect):
    def __init__(self, x, y, dir, n=14, speed=4.5, spread=60, rng=None):
        rng = rng or np.random.default_rng(2)
        self.p = []
        for _ in range(n):
            a = dir + math.radians(rng.uniform(-spread, spread))
            s = speed * rng.uniform(0.4, 1.2)
            self.p.append([x, y, math.cos(a) * s, math.sin(a) * s - 0.6, 0, int(rng.uniform(9, 20))])

    def update(self):
        for q in self.p:
            q[0] += q[2]
            q[1] += q[3]
            q[2] *= 0.86
            q[3] = q[3] * 0.86 + 0.16
            q[4] += 1
        self.p = [q for q in self.p if q[4] < q[5]]
        self.dead = not self.p

    def draw(self, fx):
        for x, y, vx, vy, age, life in self.p:
            c = SPARK_COL[min(len(SPARK_COL) - 1, int(age / life * len(SPARK_COL)))]
            fx.lines.append(((x - vx * 1.6, y - vy * 1.6), (x, y), c + (255,)))


class Ember(Effect):
    """狐火の火の粉：ゆらめいて昇り、小さくなって消える"""

    def __init__(self, x, y, vx=0.0, vy=-0.5, life=26, size=1.0, seed=0):
        self.x, self.y, self.vx, self.vy = x, y, vx, vy
        self.t, self.life, self.size, self.ph = 0, life, size, seed * 1.7

    def update(self):
        self.t += 1
        self.x += self.vx + math.sin(self.t * 0.35 + self.ph) * 0.25
        self.y += self.vy
        self.vx *= 0.92
        self.vy = self.vy * 0.96 - 0.02
        self.dead = self.t >= self.life

    def draw(self, fx):
        u = self.t / self.life
        fx.fire.blob(self.x, self.y, 1.3 * self.size * (1 - u * 0.7), 1.1 * (1 - u) + 0.1)


class Dust(Effect):
    """床の土煙：足もとから dir（+1 右 / -1 左 / 0 両側）へ低く広がる"""
    layer = "back"

    def __init__(self, x, ground, dir=0, size=1.0, rng=None):
        rng = rng or np.random.default_rng(3)
        self.ground, self.t, self.life = ground, 0, int(22 + 10 * size)
        self.p = []
        sides = [dir] if dir else [-1, 1]
        for s in sides:
            for _ in range(int(5 * size) + 2):
                self.p.append([x + rng.uniform(-2, 2), ground - rng.uniform(0.5, 2),
                               s * rng.uniform(0.6, 2.4) * size, -rng.uniform(0.05, 0.35),
                               rng.uniform(1.6, 3.2) * (0.7 + 0.3 * size)])

    def update(self):
        self.t += 1
        for q in self.p:
            q[0] += q[2]
            q[1] += q[3]
            q[2] *= 0.88
            q[3] *= 0.9
            q[4] *= 1.03
        self.dead = self.t >= self.life

    def draw(self, fx):
        u = self.t / self.life
        for x, y, _, _, r in self.p:
            fx.dust.blob(x, min(y, self.ground - 1), r, 1.1 * (1 - u) ** 1.2, sx=1.4, sy=0.8)


class FoxSwirl(Effect):
    """舞：体のまわりを回る狐火。中心は毎フレーム fx.center から取る"""

    def __init__(self, n=5, until=40, rx=15, ry=6):
        self.n, self.t, self.until, self.rx, self.ry = n, 0, until, rx, ry
        self.fade = 1.0

    def update(self):
        self.t += 1
        if self.t > self.until:
            self.fade -= 0.08
        self.dead = self.fade <= 0

    def pos(self, fx, i):
        cx, cy = fx.center
        a = self.t * 0.22 + i * math.tau / self.n
        grow = min(1, self.t / 10)
        return cx + math.cos(a) * self.rx * grow, cy - 4 + math.sin(a) * self.ry * grow + math.sin(a * 2) * 3, math.sin(a)

    def draw(self, fx):
        for i in range(self.n):
            x, y, depth = self.pos(fx, i)
            f = fx.fire if depth > 0 else fx.fire_back      # 手前は体の前、奥は体の後ろ
            s = (1.0 + 0.25 * depth) * self.fade
            f.blob(x, y, 2.2 * s, 1.15 * self.fade)
            f.blob(x + 0.5, y - 2.8 * s, 1.5 * s, 0.75 * self.fade)
            f.blob(x + 1.0, y - 5.0 * s, 0.9 * s, 0.5 * self.fade)


class Kyubi(Effect):
    """決め「緋扇・九尾焔」①：振り下ろした軌跡に残る炎の三日月と、打点で燃え上がる炎"""

    def __init__(self, x, y, arc, rng=None):
        self.x, self.y, self.arc = x, y, arc       # arc: 扇の先が通った点の列（舞台座標）
        self.t, self.life = 0, 44

    def update(self):
        self.t += 1
        self.dead = self.t >= self.life

    def draw(self, fx):
        u = self.t / self.life
        rise = u * 7
        pts = [(x, y - rise * (i / max(1, len(self.arc) - 1))) for i, (x, y) in enumerate(self.arc)]
        # 先端側ほど太い三日月。燃え尽きるにつれ細く・暗く
        fx.fire.stroke(pts, 0.8 * (1 - u) + 0.3, 3.0 * (1 - u) + 0.4, 0.62 * (1 - u) + 0.08)
        # 打点：燃え上がって昇る
        for k in range(4):
            fx.fire.blob(self.x + (k - 1.5) * 2.5, self.y - u * 10 - k * 2, (3.6 - k * 0.6) * (1 - u) + 0.3,
                         0.55 * (1 - u) + 0.05)


class KyubiTails(Effect):
    """決め「緋扇・九尾焔」②：腰の後ろから扇状に伸びる九本の炎の尾（狐の尾）。根元は fx.center に付いていく"""
    layer = "back"

    def __init__(self, grow=18, life=78, seed=5):
        rng = np.random.default_rng(seed)
        self.t, self.grow, self.life = 0, grow, life
        self.tips = [None] * 9          # 前のフレームの尾の先の位置（火球を撃つ位置）
        self.fired = [None] * 9         # 撃った時刻（先の狐火が小さくなって、また灯る）
        self.tails = []
        for i in range(9):
            ang = math.radians(-118 + 132 * i / 8)        # 真上よりやや前(-118°)〜後ろ(+14°)へ扇状
            self.tails.append((ang, rng.uniform(30, 44), rng.uniform(0, math.tau), rng.uniform(0.85, 1.15)))

    def update(self):
        self.t += 1
        self.dead = self.t >= self.life

    def draw(self, fx):
        t = self.t
        g = min(1.0, t / self.grow)
        g = 1 - (1 - g) ** 3                               # 勢いよく伸びて止まる
        fade = 1.0 if t < self.life - 30 else max(0.0, (self.life - t) / 30)
        rx, ry = fx.center[0] + 5, fx.center[1] + 8          # 腰の後ろ
        for ang, L, ph, w in self.tails:
            pts = []
            for k in range(11):
                s = k / 10 * L * g
                # 尾は根元から外へ反り、先が波打つ
                bend = math.sin(t * 0.16 + ph + k * 0.5) * (k / 10) ** 1.5 * 6 * w
                a = ang + (k / 10) * 0.45 * (1 if ang > -math.pi / 2 else -1)
                pts.append((rx + math.cos(a) * s + math.cos(a + math.pi / 2) * bend,
                            ry + math.sin(a) * s + math.sin(a + math.pi / 2) * bend))
            fx.fire_back.stroke(pts, 2.6 * w * fade + 0.2, 1.1 * fade + 0.2, 0.5 * fade + 0.04, step=1.0)
            tx, ty = pts[-1]
            i = self.tails.index((ang, L, ph, w))
            self.tips[i] = (tx, ty)
            # 先端は狐火のしずく。撃った直後は消えて、ゆっくり灯り直す
            relit = 1.0 if self.fired[i] is None else min(1.0, (t - self.fired[i]) / 20)
            fx.fire_back.blob(tx, ty, (2.0 * fade + 0.2) * relit, 0.75 * fade * relit)
            fx.fire_back.blob(tx + 0.4, ty - 2.6, (1.2 * fade + 0.1) * relit, 0.5 * fade * relit)

    def fire(self, i):
        self.fired[i] = self.t
        return self.tips[i]


class Explosion(Effect):
    """爆発。size 1 で直径 25 ドットほど。ground を渡すと地面の衝撃の輪と土煙も出す。
    もこもこした火の玉の塊（重なりは明るい方を取る）が、白熱 → 黄 → 橙 → 緋と冷えながら昇り、黒煙に変わる"""

    def __init__(self, x, y, size=1.0, rng=None, ground=None):
        rng = rng or np.random.default_rng(13)
        self.x, self.y, self.size, self.t = x, y, size, 0
        self.life = int(18 + 10 * size)           # 火の玉が燃えている長さ
        self.smoke_life = int(self.life * 2.2)
        R_ = 9 * size
        self.puffs = []
        for _ in range(int(10 + 8 * size)):
            a = rng.uniform(0, math.tau)
            d = rng.uniform(0, 1) ** 0.7
            ox, oy = math.cos(a) * d * R_, (math.sin(a) * 0.75 - 0.35) * d * R_      # 上へ偏る
            sp = rng.uniform(0.3, 0.8) * size ** 0.6
            self.puffs.append(dict(x=x + ox * 0.35, y=y + oy * 0.35, vx=math.cos(a) * sp, vy=math.sin(a) * sp * 0.6 - 0.25,
                                   r0=rng.uniform(2.8, 4.6) * size ** 0.8, delay=int(rng.uniform(0, 4)),
                                   heat=1.25 - 0.45 * d + rng.uniform(-0.1, 0.1)))   # 中心ほど熱い
        self.spawn = [Sparks(x, y, -math.pi / 2, int(10 + 12 * size), 3.0 + 2.2 * size, 85, rng)]
        for k in range(int(3 + 4 * size)):
            a = -math.pi / 2 + rng.uniform(-1.3, 1.3)
            sp = rng.uniform(1.0, 2.4) * size ** 0.5
            self.spawn.append(Ember(x, y, math.cos(a) * sp, math.sin(a) * sp, int(rng.uniform(24, 40)),
                                    rng.uniform(0.9, 1.3), k))
        if ground is not None:
            self.spawn.append(Shockwave(x, ground - 1, 0, 0.25 + 0.3 * size, rng, span=360, flat=0.2, thick=0.45))
            self.spawn.append(Dust(x, ground, 0, 0.7 + 0.6 * size, rng))

    def update(self):
        self.t += 1
        for q in self.puffs:
            q["x"] += q["vx"]
            q["y"] += q["vy"]
            q["vx"] *= 0.84
            q["vy"] = q["vy"] * 0.86 - 0.045 * self.size ** 0.5     # 熱で昇る
        self.dead = self.t >= self.smoke_life

    def draw(self, fx):
        t, s = self.t, self.size
        if t < 5:   # 白熱した芯
            fx.boom.blob(self.x, self.y, (3 + 4 * s) * min(1, (t + 1) / 2), 1.6, mode="max")
        for q in self.puffs:
            if t < q["delay"]:
                continue
            k = t - q["delay"]
            u = k / self.life
            if u < 1:
                grow = 0.6 + 0.9 * (1 - (1 - u) ** 2)
                fx.boom.blob(q["x"], q["y"], q["r0"] * grow, q["heat"] * (1 - u) ** 1.3 + 0.05, mode="max")
            v = k / self.smoke_life
            if 0.3 < v < 1:      # 燃え尽きたところから黒煙。ふくらみながら昇って薄れる
                w = min(1, (v - 0.3) / 0.15) * (1 - v) ** 0.9
                fx.smoke_dark.blob(q["x"], q["y"] - 3 * v, q["r0"] * (1.2 + 0.9 * v), 1.05 * w, mode="max")


class Meteor(Effect):
    """狐火の火球。(x0,y0) から (x1,y1) へ frames フレームで放物線を描いて飛び、着いたら爆発する"""

    def __init__(self, x0, y0, x1, y1, frames=10, arc=22, size=0.8, ground=None, rng=None):
        self.p0, self.p1, self.n, self.arc, self.size = (x0, y0), (x1, y1), frames, arc, size
        self.t, self.hist, self.ground, self.rng = 0, [], ground, rng
        self.spawn, self.events = [], []

    def pos(self, u):
        x = self.p0[0] + (self.p1[0] - self.p0[0]) * u
        y = self.p0[1] + (self.p1[1] - self.p0[1]) * u - self.arc * 4 * u * (1 - u)
        return x, y

    def update(self):
        self.t += 1
        self.hist.append(self.pos(min(1, self.t / self.n)))
        self.hist = self.hist[-6:]
        if self.t >= self.n:
            self.dead = True
            self.spawn.append(Explosion(self.p1[0], self.p1[1] - 6 * self.size, self.size, self.rng, self.ground))
            self.events.append(("boom", self.size, self.p1))

    def draw(self, fx):
        if not self.hist:
            return
        fx.fire.stroke(self.hist, 0.5, 2.2 * self.size + 0.4, 0.9)
        hx, hy = self.hist[-1]
        fx.fire.blob(hx, hy, 2.6 * self.size + 0.6, 1.4)


# ------------------------------------------------------------------ まとめて描く
class FX:
    def __init__(self, w, h, ground):
        self.w, self.h, self.ground = w, h, ground
        self.items = []
        self.fire, self.fire_back = Field(w, h), Field(w, h)
        self.smoke, self.dust = Field(w, h), Field(w, h)
        self.smoke_dark = Field(w, h)
        self.boom = Field(w, h)          # 爆発の火の玉（重なりは明るい方を取る）
        self.events = []          # 爆発など、anim 側でカメラの揺れや人形の反応に使う出来事
        self.lines = []
        self.center = (0, 0)
        self.rng = np.random.default_rng(7)

    def add(self, e):
        self.items.append(e)
        return e

    def update(self):
        new = []
        for e in self.items:
            e.update()
            if getattr(e, "spawn", None):
                new.extend(e.spawn)
                e.spawn = []
            if getattr(e, "events", None):
                self.events.extend(e.events)
                e.events = []
        self.items = [e for e in self.items if not e.dead] + new

    def render(self):
        """(キャラの後ろに置く層, キャラの前に置く層)"""
        for f in (self.fire, self.fire_back, self.smoke, self.dust, self.smoke_dark, self.boom):
            f.clear()
        self.lines = []
        for e in self.items:
            e.draw(self)
        back = Image.new("RGBA", (self.w, self.h))
        back.alpha_composite(self.dust.render(DUST, DUST_LV, 0.12))
        back.alpha_composite(self.fire_back.render(FIRE, FIRE_LV))
        front = Image.new("RGBA", (self.w, self.h))
        front.alpha_composite(self.smoke_dark.render(SMOKE_DARK, SMOKE_DARK_LV, 0.14))
        front.alpha_composite(self.boom.render(FIRE, FIRE_LV, 0.12))
        front.alpha_composite(self.smoke.render(SMOKE, SMOKE_LV, 0.14))
        front.alpha_composite(self.fire.render(FIRE, FIRE_LV))
        if self.lines:
            from PIL import ImageDraw
            d = ImageDraw.Draw(front)
            for a, b, c in self.lines:
                d.line([a, b], fill=c, width=1)
        return back, front
