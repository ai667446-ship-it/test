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
  Petals     花の魔法の花びら（花弁の衝撃・ガードの火花・蓮が散るとき）
  LotusRing  花環の展開：足もとに広がる蓮の輪（回る花びらと立ちのぼる光の粒）
  Lotus      天華の開花：背後で大きな蓮がひらく。shatter() で斬り散らされる
  PetalBlade 花弁の刃：弧を描いて飛ぶ大きな花びら（宵蓮の飛び道具）
  PetalPillar 花環の罠：足もとから噴き上がる花びらの柱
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


class HitSparks(Effect):
    """当たりの火花（全キャラ共通）。速さ・大きさ・寿命にばらつきを付ける：
    速く短い細い火花、遅く長く残る太い火花、ごく一部の大きな火花（明るい芯つき）。白 → キャラの色 → 暗い色へ冷え、ちらつく"""

    def __init__(self, x, y, dir, n=16, speed=4.5, spread=55, rng=None, col=(255, 220, 140)):
        rng = rng or np.random.default_rng(2)
        self.p = []
        c = np.array(col, np.float32)
        self.ramp = [(255, 255, 250), tuple(int(v) for v in c + (255 - c) * 0.5), tuple(int(v) for v in c),
                     tuple(int(v) for v in c * 0.55)]
        for _ in range(n):
            a = dir + math.radians(rng.normal(0, spread * 0.55))
            big = rng.random() < 0.15
            s = speed * (rng.uniform(0.25, 0.7) if big else rng.uniform(0.5, 1.7))
            life = int(rng.uniform(16, 30) if big else rng.uniform(6, 18))
            self.p.append([x, y, math.cos(a) * s, math.sin(a) * s - 0.5, 0, life, 2 if big else 1,
                           rng.uniform(0.80, 0.92), rng.random()])

    def update(self):
        for q in self.p:
            q[0] += q[2]
            q[1] += q[3]
            q[2] *= q[7]
            q[3] = q[3] * q[7] + 0.12
            q[4] += 1
        self.p = [q for q in self.p if q[4] < q[5]]
        self.dead = not self.p

    def draw(self, fx):
        for x, y, vx, vy, age, life, w, drag, ph in self.p:
            u = age / life
            if u > 0.5 and math.sin(age * 2.3 + ph * 6) < -0.4:
                continue                                           # 消えぎわのちらつき
            c = self.ramp[min(3, int(u * 4))]
            L = 1.2 + 1.4 * (1 - u)
            fx.lines.append(((x - vx * L, y - vy * L), (x, y), c + (255,), w))
            if w > 1 and u < 0.4:
                fx.lines.append(((x - vx * 0.6, y - vy * 0.6), (x, y), (255, 255, 255, 255), 1))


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
                               s * rng.uniform(0.6, 2.4) * size, -rng.uniform(0.15, 0.6),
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
            fx.dust.blob(x, min(y, self.ground - 1), r, 0.72 * (1 - u) ** 1.5, sx=1.25, sy=1.0)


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

    def __init__(self, x, y, size=1.0, rng=None, ground=None, color="fire"):
        rng = rng or np.random.default_rng(13)
        self.x, self.y, self.size, self.t = x, y, size, 0
        self.color = color          # "fire"（炎）/ "ice"（蒼い魔力）/ "elec"（雷）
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
        F = {"fire": fx.boom, "ice": fx.ice, "elec": fx.elec, "lime": fx.lime}[self.color]
        if t < 5:   # 白熱した芯
            F.blob(self.x, self.y, (3 + 4 * s) * min(1, (t + 1) / 2), 1.6, mode="max")
        for q in self.puffs:
            if t < q["delay"]:
                continue
            k = t - q["delay"]
            u = k / self.life
            if u < 1:
                grow = 0.6 + 0.9 * (1 - (1 - u) ** 2)
                F.blob(q["x"], q["y"], q["r0"] * grow, q["heat"] * (1 - u) ** 1.3 + 0.05, mode="max")
            v = k / self.smoke_life
            if self.color == "fire" and 0.3 < v < 1:      # 燃え尽きたところから黒煙（魔力の爆発は煙を残さない）。ふくらみながら昇って薄れる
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


PETAL = [(255, 236, 240), (255, 196, 212), (246, 150, 182), (214, 100, 150)]   # 明るい → 濃い
LOTUS = [(255, 240, 244), (255, 206, 222), (240, 150, 186), (190, 90, 140)]
GOLD = (255, 214, 130)


def petal_poly(x, y, ang, L, w):
    """先のとがった花びら（しずく形）の頂点"""
    ca, sa = math.cos(ang), math.sin(ang)
    pts = []
    for k in range(9):
        u = k / 8
        r = math.sin(math.pi * u) ** 0.8 * w * (1 - 0.35 * u)
        px, py = u * L, r
        pts.append((x + px * ca - py * sa, y + px * sa + py * ca))
    for k in range(7, 0, -1):
        u = k / 8
        r = math.sin(math.pi * u) ** 0.8 * w * (1 - 0.35 * u)
        px, py = u * L, -r
        pts.append((x + px * ca - py * sa, y + px * sa + py * ca))
    return pts


class Petals(Effect):
    """花びらの粒：dir へ扇状に飛び、ひらひら回りながら減速して落ちる"""

    def __init__(self, x, y, dir, n=20, speed=4.0, spread=40, rng=None, life=(24, 44), gravity=0.04):
        rng = rng or np.random.default_rng(4)
        self.p = []
        self.g = gravity
        for _ in range(n):
            a = dir + math.radians(rng.uniform(-spread, spread))
            sp = speed * rng.uniform(0.35, 1.15)
            self.p.append([x + rng.uniform(-2, 2), y + rng.uniform(-2, 2), math.cos(a) * sp, math.sin(a) * sp,
                           rng.uniform(0, math.tau), rng.uniform(-0.35, 0.35), 0, int(rng.uniform(*life)),
                           int(rng.integers(0, 3)), rng.uniform(1.6, 2.8)])

    def update(self):
        for q in self.p:
            q[0] += q[2]
            q[1] += q[3]
            q[2] *= 0.9
            q[3] = q[3] * 0.9 + self.g
            q[4] += q[5]
            q[6] += 1
        self.p = [q for q in self.p if q[6] < q[7]]
        self.dead = not self.p

    def draw(self, fx):
        for x, y, vx, vy, ang, _, age, life, col, L in self.p:
            u = age / life
            flip = abs(math.cos(ang * 1.7))          # ひらひら：幅が変わる
            c = PETAL[min(3, col + int(u * 2))]
            fx.polys.append((petal_poly(x, y, ang, L * (1 - 0.4 * u), 0.5 + 0.8 * flip), c + (255,)))


class LotusRing(Effect):
    """花環の展開：足もとに蓮の輪。花びらが輪の上を回り、光の粒が立ちのぼる"""
    layer = "back"

    def __init__(self, x, ground, r=20, life=60, rng=None):
        self.x, self.g, self.r, self.t, self.life = x, ground, r, 0, life
        self.rng = rng or np.random.default_rng(6)
        self.spawn = []
        self.ended = None

    def end(self):
        self.ended = self.t

    def update(self):
        self.t += 1
        if self.ended is None and self.t % 3 == 0:
            a = self.rng.uniform(0, math.tau)
            self.spawn.append(Petals(self.x + math.cos(a) * self.r, self.g - 1 + math.sin(a) * self.r * 0.25,
                                     -math.pi / 2, 1, 0.9, 20, self.rng, (20, 34), gravity=-0.02))
        if self.ended is not None and self.t - self.ended > 12:
            self.dead = True

    def draw(self, fx):
        grow = min(1, self.t / 14)
        fade = 1.0 if self.ended is None else max(0, 1 - (self.t - self.ended) / 12)
        r = self.r * (1 - (1 - grow) ** 3)
        for k in range(12):         # 輪の上に寝かせた花びら（回る）
            a = self.t * 0.05 + k * math.tau / 12
            px, py = self.x + math.cos(a) * r, self.g - 1 + math.sin(a) * r * 0.25
            c = LOTUS[1 if math.sin(a) > 0 else 2]
            fx.polys_back.append((petal_poly(px, py, a + math.pi / 2, 5 * grow, 1.4), c + (int(255 * fade),)))
        # 光る輪
        fx.rings.append((self.x, self.g - 1, r, r * 0.25, GOLD + (int(220 * fade),)))
        fx.rings.append((self.x, self.g - 1, r * 0.7, r * 0.7 * 0.25, LOTUS[1] + (int(160 * fade),)))


class Lotus(Effect):
    """天華の開花：中心 (x, y) に大きな蓮がつぼみから開いていく。shatter() で花びらが斬り散らされる"""
    layer = "back"

    def __init__(self, x, y, size=1.0, open_frames=40, rng=None):
        self.x, self.y, self.size, self.t, self.n = x, y, size, 0, open_frames
        self.rng = rng or np.random.default_rng(8)
        self.spawn = []
        self.broken = None

    def shatter(self):
        if self.broken is not None:
            return
        self.broken = self.t
        u = min(1, self.t / self.n)
        for layer in range(3):
            for k in range(8):
                a = -math.pi / 2 + (k - 3.5) * (0.42 - layer * 0.08) * (0.4 + u)
                self.spawn.append(Petals(self.x + math.cos(a) * 10 * self.size, self.y + math.sin(a) * 10 * self.size,
                                         a, 2, 4.5, 25, self.rng, (30, 50), gravity=0.05))

    def update(self):
        self.t += 1
        if self.broken is not None and self.t - self.broken > 8:
            self.dead = True

    def draw(self, fx):
        u = min(1.0, self.t / self.n)
        u = 1 - (1 - u) ** 2
        fade = 1.0 if self.broken is None else max(0.0, 1 - (self.t - self.broken) / 8)
        s = self.size
        # 金の光（中心）
        fx.glows.append((self.x, self.y - 4 * s, (10 + 14 * u) * s, 0.35 * u * fade))
        # 外側の大きな花びら → 内側の小さな花びら（後ろから順に）
        for layer, (n, L, spread, col) in enumerate(((7, 26, 1.25, 3), (7, 22, 0.95, 2), (5, 17, 0.6, 1), (3, 11, 0.3, 0))):
            for k in range(n):
                off = (k - (n - 1) / 2) / max(1, (n - 1) / 2)
                a = -math.pi / 2 + off * spread * (0.25 + 0.75 * u)
                Ls = L * s * (0.35 + 0.65 * u)
                fx.polys_back.append((petal_poly(self.x, self.y, a, Ls, (3.6 - layer * 0.5) * s),
                                      LOTUS[col] + (int(255 * fade),)))
        fx.polys_back.append((petal_poly(self.x, self.y + 1, -math.pi / 2, 6 * s * u, 3 * s), GOLD + (int(255 * fade),)))


class PetalBlade(Effect):
    """花弁の刃：大きな蓮の花びらが弧を描いて飛び、花びらと光の粒を引く。frames フレームで (x1,y1) に着く"""

    def __init__(self, x0, y0, x1, y1, frames=12, arc=10, rng=None):
        self.p0, self.p1, self.n, self.arc = (x0, y0), (x1, y1), frames, arc
        self.t, self.hist = 0, []
        self.rng = rng or np.random.default_rng(12)
        self.spawn = []

    def pos(self, u):
        x = self.p0[0] + (self.p1[0] - self.p0[0]) * u
        y = self.p0[1] + (self.p1[1] - self.p0[1]) * u - self.arc * 4 * u * (1 - u)
        return x, y

    def update(self):
        self.t += 1
        self.hist.append(self.pos(min(1, self.t / self.n)))
        self.hist = self.hist[-6:]
        if self.t % 2 == 0:
            x, y = self.hist[-1]
            self.spawn.append(Petals(x, y, math.pi, 1, 0.8, 60, self.rng, (12, 22), gravity=0.03))
        self.dead = self.t >= self.n

    def draw(self, fx):
        if len(self.hist) < 2:
            return
        (x0, y0), (x1, y1) = self.hist[-2], self.hist[-1]
        ang = math.atan2(y1 - y0, x1 - x0)
        for k, (hx, hy) in enumerate(self.hist[:-1]):          # 残光
            u = (k + 1) / len(self.hist)
            fx.polys.append((petal_poly(hx, hy, ang + math.pi, 5 * u, 1.2 * u), LOTUS[2] + (int(150 * u),)))
        fx.polys.append((petal_poly(x1, y1, ang + math.pi, 10, 2.8), LOTUS[1] + (255,)))
        fx.polys.append((petal_poly(x1, y1, ang + math.pi, 6, 1.2), LOTUS[0] + (255,)))
        fx.glows.append((x1, y1, 9, 0.35))


class PetalPillar(Effect):
    """花環の罠：足もとの輪から花びらの柱が噴き上がる"""

    def __init__(self, x, ground, height=70, frames=30, rng=None):
        self.x, self.g, self.h, self.t, self.n = x, ground, height, 0, frames
        rng = rng or np.random.default_rng(14)
        self.spawn = [Petals(x, ground - 4, -math.pi / 2, 40, 6.5, 22, rng, (24, 44), gravity=0.05)]
        self.seeds = rng.uniform(0, math.tau, 18)

    def update(self):
        self.t += 1
        self.dead = self.t >= self.n

    def draw(self, fx):
        u = self.t / self.n
        rise = min(1, self.t / 6)
        fade = 1 - max(0, (u - 0.5) / 0.5)
        top = self.h * rise
        for k, ph in enumerate(self.seeds):
            hgt = (self.t * 5 + k * 9) % max(1, top)
            a = ph + self.t * 0.35
            px = self.x + math.cos(a) * (5 + 3 * math.sin(k))
            py = self.g - 2 - hgt
            c = LOTUS[0 if math.sin(a) > 0 else 2]
            target = fx.polys if math.sin(a) > 0 else fx.polys_back
            target.append((petal_poly(px, py, -math.pi / 2 + math.sin(a) * 0.6, 6, 1.8), c + (int(255 * fade),)))
        for k in range(5):           # 光の柱
            fx.glows.append((self.x, self.g - top * (k + 0.5) / 5, 10, 0.3 * fade))


# ================================================================== 雷と蒼い魔力（第3戦）
ELEC = [(30, 50, 110), (50, 110, 210), (110, 190, 255), (190, 238, 255), (248, 254, 255)]
ELEC_LV = [0.12, 0.3, 0.55, 0.85, 1.15]
ICE = [(40, 60, 120), (60, 130, 210), (110, 200, 245), (190, 240, 255), (245, 254, 255)]
LIME = [(30, 60, 10), (70, 130, 20), (130, 200, 40), (200, 244, 90), (248, 255, 220)]      # 影環ルミナ（幻・風）
CRYSTAL = [(230, 250, 255), (150, 220, 250), (80, 160, 225), (40, 90, 170)]


def jag(rng, x0, y0, x1, y1, n=8, amp=4.0):
    """2点の間をぎざぎざに結ぶ稲妻の折れ線"""
    pts = [(x0, y0)]
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy) or 1
    nx, ny = -dy / L, dx / L
    for k in range(1, n):
        u = k / n
        o = rng.uniform(-amp, amp) * math.sin(math.pi * u) ** 0.5
        pts.append((x0 + dx * u + nx * o, y0 + dy * u + ny * o))
    pts.append((x1, y1))
    return pts


class Bolt(Effect):
    """稲妻：毎フレーム形が変わる。枝分かれつき。width は芯の太さ"""

    def __init__(self, x0, y0, x1, y1, life=8, width=2, branches=3, rng=None, glow=0.5):
        self.a, self.b, self.t, self.life, self.w, self.nb, self.g = (x0, y0), (x1, y1), 0, life, width, branches, glow
        self.rng = rng or np.random.default_rng(15)

    def update(self):
        self.t += 1
        self.dead = self.t >= self.life

    def draw(self, fx):
        fade = 1 - self.t / self.life
        L = math.dist(self.a, self.b)
        pts = jag(self.rng, *self.a, *self.b, max(4, int(L / 6)), min(7, L / 8))
        fx.bolts.append((pts, self.w + 2, ELEC[3] + (int(200 * fade),)))
        fx.bolts.append((pts, max(1, self.w), ELEC[4] + (int(255 * fade),)))
        for _ in range(self.nb):
            k = int(self.rng.integers(1, len(pts) - 1))
            x, y = pts[k]
            a = self.rng.uniform(0, math.tau)
            l = self.rng.uniform(4, 12)
            br = jag(self.rng, x, y, x + math.cos(a) * l, y + math.sin(a) * l, 3, 2)
            fx.bolts.append((br, 1, ELEC[3] + (int(220 * fade),)))
        fx.glows.append(((self.a[0] + self.b[0]) / 2, (self.a[1] + self.b[1]) / 2, max(8, L / 3), 0.25 * fade * self.g))


class Beam(Effect):
    """光線。kind="elec"（雷：稲妻を束ねた光線）/ "ice"（蒼い結晶の光線）。end を外から動かせる（押し合い）"""

    def __init__(self, x0, y0, x1, y1, width=6, kind="elec", life=30, grow=4, rng=None):
        self.start, self.end, self.w, self.kind, self.t, self.life, self.grow = (x0, y0), (x1, y1), width, kind, 0, life, grow
        self.rng = rng or np.random.default_rng(16)
        self.spawn = []

    def update(self):
        self.t += 1
        if self.kind == "ice" and self.t % 2 == 0:
            u = self.rng.uniform(0.2, 1.0)
            x = self.start[0] + (self.end[0] - self.start[0]) * u
            y = self.start[1] + (self.end[1] - self.start[1]) * u
            self.spawn.append(Shards(x, y + self.rng.uniform(-self.w, self.w), 1, 2.0, self.rng))
        self.dead = self.t >= self.life

    def draw(self, fx):
        g = min(1, self.t / self.grow)
        fade = 1.0 if self.t < self.life - 6 else (self.life - self.t) / 6
        (x0, y0), (x1, y1) = self.start, self.end
        xe = x0 + (x1 - x0) * g
        ye = y0 + (y1 - y0) * g
        w = self.w * fade * (0.9 + 0.1 * math.sin(self.t * 1.3))
        F = fx.elec if self.kind == "elec" else fx.ice
        # 芯は細く白く、外側は色（雷＝明るい水色／蒼＝深い青）。重ねすぎて白く飛ばないよう控えめに
        F.stroke([(x0, y0), (xe, ye)], w * 0.7, w, (0.75 if self.kind == "elec" else 0.62) * fade + 0.08, step=1.5)
        F.stroke([(x0, y0), (xe, ye)], w * 0.25, w * 0.3, 0.7 * fade, step=1.5)
        if self.kind == "elec":
            for k in range(3):
                pts = jag(self.rng, x0, y0, xe, ye, max(5, int(abs(xe - x0) / 7)), w * 0.9)
                fx.bolts.append((pts, 1, ELEC[4] + (int(255 * fade),)))
        else:
            for k in range(int(abs(xe - x0) / 9)):           # 光線の縁の結晶
                u = (k + 0.5) / max(1, int(abs(xe - x0) / 9))
                x = x0 + (xe - x0) * u
                y = y0 + (ye - y0) * u
                for sgn in (-1, 1):
                    h = w * self.rng.uniform(0.6, 1.2)
                    fx.polys.append(([(x - 2, y), (x + 2, y), (x + sgn * 1.5, y + sgn * h)], CRYSTAL[1] + (int(220 * fade),)))
        fx.glows.append((xe, ye, w * 2.5, 0.3 * fade))
        fx.glows.append((x0, y0, w * 2, 0.25 * fade))


class Orb(Effect):
    """魔力掌打の蒼い光弾（短く飛ぶ）"""

    def __init__(self, x0, y0, x1, y1, frames=6, size=4.0):
        self.p0, self.p1, self.n, self.s, self.t = (x0, y0), (x1, y1), frames, size, 0

    def update(self):
        self.t += 1
        self.dead = self.t >= self.n

    def draw(self, fx):
        u = self.t / self.n
        x = self.p0[0] + (self.p1[0] - self.p0[0]) * u
        y = self.p0[1] + (self.p1[1] - self.p0[1]) * u
        fx.ice.stroke([(self.p0[0] + (x - self.p0[0]) * 0.6, y), (x, y)], self.s * 0.4, self.s, 0.9)
        fx.ice.blob(x, y, self.s, 1.6)
        fx.glows.append((x, y, self.s * 3, 0.4))


class Shards(Effect):
    """結晶のかけら（ひし形）が飛び散る"""

    def __init__(self, x, y, n=10, speed=3.0, rng=None, dir=None, spread=math.pi):
        rng = rng or np.random.default_rng(17)
        self.p = []
        for _ in range(n):
            a = (dir if dir is not None else rng.uniform(0, math.tau)) + rng.uniform(-spread, spread) * (0 if dir is None else 1)
            sp = speed * rng.uniform(0.3, 1.1)
            self.p.append([x, y, math.cos(a) * sp, math.sin(a) * sp, 0, int(rng.uniform(14, 28)), rng.uniform(1.2, 2.4),
                           rng.uniform(0, math.tau)])

    def update(self):
        for q in self.p:
            q[0] += q[2]
            q[1] += q[3]
            q[2] *= 0.9
            q[3] = q[3] * 0.9 + 0.12
            q[4] += 1
            q[7] += 0.3
        self.p = [q for q in self.p if q[4] < q[5]]
        self.dead = not self.p

    def draw(self, fx):
        for x, y, _, _, age, life, s, a in self.p:
            u = age / life
            r = s * (1 - 0.5 * u)
            ca, sa = math.cos(a), math.sin(a)
            pts = [(x + ca * r * 1.6, y + sa * r * 1.6), (x - sa * r * 0.6, y + ca * r * 0.6),
                   (x - ca * r * 1.6, y - sa * r * 1.6), (x + sa * r * 0.6, y - ca * r * 0.6)]
            fx.polys.append((pts, CRYSTAL[min(3, int(u * 3))] + (255,)))


class ShardShot(Effect):
    """結晶の矢：細長いひし形が一直線に飛ぶ（frames フレームで着く）"""

    def __init__(self, x0, y0, x1, y1, frames=10):
        self.p0, self.p1, self.n, self.t, self.hist = (x0, y0), (x1, y1), frames, 0, []

    def update(self):
        self.t += 1
        u = min(1, self.t / self.n)
        self.hist = (self.hist + [(self.p0[0] + (self.p1[0] - self.p0[0]) * u, self.p0[1] + (self.p1[1] - self.p0[1]) * u)])[-5:]
        self.dead = self.t >= self.n

    def draw(self, fx):
        if len(self.hist) < 2:
            return
        (x0, y0), (x1, y1) = self.hist[0], self.hist[-1]
        a = math.atan2(y1 - y0, x1 - x0)
        ca, sa = math.cos(a), math.sin(a)
        fx.polys.append(([(x1 + ca * 4, y1 + sa * 4), (x1 - sa * 1.4, y1 + ca * 1.4), (x1 - ca * 5, y1 - sa * 5),
                          (x1 + sa * 1.4, y1 - ca * 1.4)], CRYSTAL[0] + (255,)))
        fx.bolts.append(([(x0, y0), (x1 - ca * 4, y1 - sa * 4)], 1, CRYSTAL[1] + (180,)))
        fx.glows.append((x1, y1, 6, 0.3))


class Barrier(Effect):
    """六角形の障壁（ガード）。break_() で割れる"""

    def __init__(self, x, y, face=1, life=14, rng=None):
        self.x, self.y, self.f, self.t, self.life = x, y, face, 0, life
        self.rng = rng or np.random.default_rng(18)
        self.spawn = []

    def break_(self):
        self.spawn.append(Shards(self.x, self.y, 18, 4.0, self.rng))
        self.dead = True

    def update(self):
        self.t += 1
        if self.t >= self.life:
            self.dead = True

    def draw(self, fx):
        fade = 1 - max(0, (self.t - self.life * 0.6) / (self.life * 0.4))
        g = min(1, self.t / 3)
        pts = [(self.x + math.cos(math.radians(60 * k + 30)) * 4.5 * g, self.y + math.sin(math.radians(60 * k + 30)) * 13 * g)
               for k in range(6)]
        fx.polys_glass.append((pts, (130, 220, 255, int(110 * fade)), (220, 248, 255, int(240 * fade))))
        fx.glows.append((self.x, self.y, 12, 0.25 * fade))


class MagicCircle(Effect):
    """魔法陣（足もとに寝かせた円＋六芒星）。erupt() で結晶の棘が噴き出す"""
    layer = "back"

    def __init__(self, x, ground, r=18, rng=None, color=(130, 225, 255)):
        self.x, self.g, self.r, self.t, self.col = x, ground, r, 0, color
        self.rng = rng or np.random.default_rng(19)
        self.spawn = []
        self.ended = None

    def erupt(self, n=7, h=26):
        self.spawn.append(Spikes(self.x, self.g, self.r * 0.9, n, h, self.rng))
        self.end()

    def end(self):
        if self.ended is None:
            self.ended = self.t

    def update(self):
        self.t += 1
        if self.ended is not None and self.t - self.ended > 10:
            self.dead = True

    def draw(self, fx):
        g = min(1, self.t / 10)
        fade = 1.0 if self.ended is None else max(0, 1 - (self.t - self.ended) / 10)
        r = self.r * (1 - (1 - g) ** 3)
        a = int(230 * fade)
        fx.rings.append((self.x, self.g - 1, r, r * 0.25, self.col + (a,)))
        fx.rings.append((self.x, self.g - 1, r * 0.78, r * 0.78 * 0.25, self.col + (a,)))
        rot = self.t * 0.04
        for tri in (0, 1):                       # 六芒星（寝かせる）
            pts = [(self.x + math.cos(rot + tri * math.pi / 3 + k * math.tau / 3) * r * 0.76,
                    self.g - 1 + math.sin(rot + tri * math.pi / 3 + k * math.tau / 3) * r * 0.76 * 0.25) for k in range(3)]
            fx.lines_back.append((pts + [pts[0]], self.col + (a,)))
        fx.glows.append((self.x, self.g - 2, r, 0.18 * fade))


class Spikes(Effect):
    """地面から結晶の棘が突き出し、少し残って砕ける"""

    def __init__(self, x, ground, spread, n=7, h=26, rng=None):
        rng = rng or np.random.default_rng(20)
        self.x, self.g, self.t, self.life = x, ground, 0, 30
        self.sp = [(x + rng.uniform(-spread, spread), h * rng.uniform(0.5, 1.0), rng.uniform(-0.35, 0.35),
                    rng.uniform(2.2, 3.6), int(rng.uniform(0, 4))) for _ in range(n)]
        self.rng = rng
        self.spawn = []

    def update(self):
        self.t += 1
        if self.t == self.life - 6:
            for x, h, lean, w, _ in self.sp:
                self.spawn.append(Shards(x, self.g - h * 0.5, 4, 2.5, self.rng))
        self.dead = self.t >= self.life

    def draw(self, fx):
        for x, h, lean, w, delay in self.sp:
            k = self.t - delay
            if k <= 0:
                continue
            g = min(1, k / 4)
            hh = h * (1 - (1 - g) ** 3) * (1 if self.t < self.life - 6 else 0.4)
            tip = (x + math.sin(lean) * hh, self.g - hh)
            fx.polys.append(([(x - w, self.g), tip, (x + w, self.g)], CRYSTAL[1] + (255,)))
            fx.polys.append(([(x - w * 0.3, self.g), tip, (x + w * 0.6, self.g)], CRYSTAL[0] + (255,)))
        fx.glows.append((self.x, self.g - 10, 16, 0.25 * max(0, 1 - self.t / self.life)))


class ElecField(Effect):
    """電磁展開：体のまわりを回る雷の輪と、地面から立つ稲妻"""
    layer = "back"

    def __init__(self, life=60, rng=None):
        self.t, self.life = 0, life
        self.rng = rng or np.random.default_rng(21)
        self.spawn = []

    def update(self):
        self.t += 1
        self.dead = self.t >= self.life

    def draw(self, fx):
        cx, cy = fx.center2
        fade = min(1, self.t / 8) * (1 if self.t < self.life - 10 else (self.life - self.t) / 10)
        for k in range(3):
            r = 16 + k * 5
            fx.rings.append((cx, cy - 4 + k * 3, r, r * 0.3, ELEC[2 + (k % 2)] + (int(200 * fade),)))
        for k in range(6):
            a = self.t * 0.2 + k * math.tau / 6
            x, y = cx + math.cos(a) * 18, cy - 4 + math.sin(a) * 6
            fx.elec.blob(x, y, 1.6, 1.4 * fade)
        fx.glows.append((cx, cy, 22, 0.2 * fade))


# ------------------------------------------------------------------ まとめて描く
class FX:
    def __init__(self, w, h, ground):
        self.w, self.h, self.ground = w, h, ground
        self.items = []
        self.fire, self.fire_back = Field(w, h), Field(w, h)
        self.smoke, self.dust = Field(w, h), Field(w, h)
        self.smoke_dark = Field(w, h)
        self.boom = Field(w, h)          # 爆発の火の玉（重なりは明るい方を取る）
        self.polys, self.polys_back = [], []     # 花びらなどの形（前・後ろ）
        self.polys_glass = []                    # 半透明の面と縁（障壁）
        self.bolts, self.lines_back = [], []     # 太さつきの折れ線（稲妻）、後ろの細い線（魔法陣）
        self.elec, self.ice = Field(w, h), Field(w, h)
        self.lime = Field(w, h)
        self.center2 = (0, 0)
        self.rings, self.glows = [], []          # 楕円の輪、なめらかな光（anim 側で拡大後に重ねる）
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
        for f in (self.fire, self.fire_back, self.smoke, self.dust, self.smoke_dark, self.boom, self.elec, self.ice, self.lime):
            f.clear()
        self.lines = []
        self.polys, self.polys_back, self.rings, self.glows = [], [], [], []
        self.polys_glass, self.bolts, self.lines_back = [], [], []
        for e in self.items:
            e.draw(self)
        back = Image.new("RGBA", (self.w, self.h))
        back.alpha_composite(self.dust.render(DUST, DUST_LV, 0.12))
        back.alpha_composite(self.fire_back.render(FIRE, FIRE_LV))
        from PIL import ImageDraw
        if self.polys_back or self.rings:
            lay = Image.new("RGBA", (self.w, self.h))
            d = ImageDraw.Draw(lay)
            for x, y, rx, ry, c in self.rings:
                d.ellipse([x - rx, y - ry, x + rx, y + ry], outline=c, width=1)
            for pts, c in self.polys_back:
                d.polygon(pts, fill=c, outline=tuple(int(v * 0.8) for v in c[:3]) + (c[3],))
            back.alpha_composite(lay)
        if self.lines_back:
            lay = Image.new("RGBA", (self.w, self.h))
            d = ImageDraw.Draw(lay)
            for pts, c in self.lines_back:
                d.line(pts, fill=c, width=1)
            back.alpha_composite(lay)
        front = Image.new("RGBA", (self.w, self.h))
        front.alpha_composite(self.smoke_dark.render(SMOKE_DARK, SMOKE_DARK_LV, 0.14))
        front.alpha_composite(self.boom.render(FIRE, FIRE_LV, 0.12))
        front.alpha_composite(self.smoke.render(SMOKE, SMOKE_LV, 0.14))
        front.alpha_composite(self.fire.render(FIRE, FIRE_LV))
        front.alpha_composite(self.ice.render(ICE, ELEC_LV, 0.12))
        front.alpha_composite(self.elec.render(ELEC, ELEC_LV, 0.12))
        front.alpha_composite(self.lime.render(LIME, ELEC_LV, 0.12))
        if self.polys_glass or self.bolts:
            lay = Image.new("RGBA", (self.w, self.h))
            d = ImageDraw.Draw(lay)
            for pts, fill, edge in self.polys_glass:
                d.polygon(pts, fill=fill, outline=edge)
            for pts, wdt, c in self.bolts:
                d.line(pts, fill=c, width=int(wdt), joint="curve")
            front.alpha_composite(lay)
        if self.polys:
            lay = Image.new("RGBA", (self.w, self.h))
            d = ImageDraw.Draw(lay)
            for pts, c in self.polys:
                d.polygon(pts, fill=c)
            front.alpha_composite(lay)
        if self.lines:
            d = ImageDraw.Draw(front)
            for ln in self.lines:
                d.line([ln[0], ln[1]], fill=ln[2], width=ln[3] if len(ln) > 3 else 1)
        return back, front


class Motes(Effect):
    """影環ルミナの光の欠片（1〜2 ドットの菱形）。風に流されて漂い、明るい色から暗い色へ冷えて消える。
    pts：[(x, y, vx, vy, 寿命, 遅れ)]。wind：毎フレーム足す横風。converge=(x, y) を渡すと、そこへ吸い込まれる（現れるとき）"""

    def __init__(self, pts, wind=(0.0, -0.02), converge=None, drag=0.94):
        self.p = [list(q) + [0] for q in pts]
        self.wind, self.conv, self.drag = wind, converge, drag
        self.dead = False

    def update(self):
        for q in self.p:
            q[6] += 1
            if q[6] <= q[5]:
                continue
            if self.conv:
                k = (q[6] - q[5]) / q[4]
                q[0] += (self.conv[0] - q[0]) * (0.05 + 0.3 * k * k)
                q[1] += (self.conv[1] - q[1]) * (0.05 + 0.3 * k * k)
            else:
                q[0] += q[2]
                q[1] += q[3]
                q[2] = q[2] * self.drag + self.wind[0]
                q[3] = q[3] * self.drag + self.wind[1]
        self.p = [q for q in self.p if q[6] - q[5] < q[4]]
        self.dead = not self.p

    def draw(self, fx):
        for x, y, _, _, life, delay, age in self.p:
            if age <= delay:
                continue
            u = (age - delay) / life
            if self.conv:
                u = 1 - u
            c = LIME[4 - min(3, int(u * 4))]
            if u < 0.5:
                fx.polys.append(([(x, y - 1), (x + 1, y), (x, y + 1), (x - 1, y)], c + (255,)))
            else:
                fx.polys.append(([(x, y), (x + 0.6, y), (x + 0.6, y + 0.6), (x, y + 0.6)], c + (int(255 * (1.5 - u)),)))
