# -*- coding: utf-8 -*-
"""吹き飛びの演出（アニメの戦闘シーン風）：どの対戦でも使える共通部品。

KnockFX.step() を毎フレーム、キャラごとに呼ぶと、動きから自動で次を出す：
  ・打ち上げ／吹き飛び中 ……… 体の後ろに引く煙の尾と、進む向きと逆に流れる風の線
  ・床に叩きつけられた瞬間 …… 土煙のドームが横へ爆ぜ、砕けた石が跳ね、床にひびとくぼみ（強さは速さで決まる）
  ・床を削って滑る間 ………… 削った溝と、後ろに立ちのぼる土煙の壁、前へ飛ぶ小石
  ・滑り止まったとき ………… 体を包む大きな土煙が湧き上がり、ゆっくり晴れていく。舞台の端なら背後の壁が砕けて石が降る
戻り値の events（("crash", 強さ) など）で、カメラの揺れと効果音を付ける。
"""
import math

import numpy as np

import fx5
from anim import GROUND

DUST = [(74, 66, 92), (112, 102, 128), (150, 140, 164), (188, 180, 200)]     # 土煙：影 → 明（舞台の石の色）
ROCK = [(54, 48, 66), (92, 84, 108), (132, 124, 148)]
WIND = (236, 240, 255)


class Puffs(fx5.Effect):
    """土煙：丸い塊が広がりながら昇って薄れる。下側に影、左上に明るい面（ドットの塊で描く）"""

    def __init__(self, rng, pts, front=True, life=(40, 70), drag=0.92, rise=0.04):
        # pts: (x, y, vx, vy, r0, r1)
        self.p = []
        for x, y, vx, vy, r0, r1 in pts:
            self.p.append([x, y, vx, vy, r0, r1, int(rng.uniform(*life)), 0, rng.uniform(0, 1)])
        self.front, self.drag, self.rise = front, drag, rise

    def update(self):
        self.t += 1
        for q in self.p:
            q[0] += q[2]
            q[1] += q[3]
            q[2] *= self.drag
            q[3] = q[3] * self.drag - self.rise
            q[7] += 1
        self.p = [q for q in self.p if q[7] < q[6]]
        self.dead = not self.p

    def draw(self, L):
        d = L.front if self.front else L.back
        for x, y, vx, vy, r0, r1, life, age, ph in sorted(self.p, key=lambda q: -q[1]):
            u = age / life
            r = r0 + (r1 - r0) * (1 - (1 - min(1.0, u * 1.6)) ** 3)
            if u > 0.7:
                r *= 1 - (u - 0.7) * 0.8                    # 晴れるときは塊が痩せる
            a = 235 * min(1.0, (1 - u) / 0.45) * min(1.0, age / 2 + 0.3)
            if r < 0.8:
                continue
            k = 1 if u < 0.5 else 0
            d.ellipse([x - r, y - r * 0.85, x + r, y + r * 0.85], fill=fx5.rgba(DUST[k], a))
            r2 = r * 0.72
            d.ellipse([x - r2 - r * 0.18, y - r2 * 0.85 - r * 0.2, x + r2 - r * 0.18, y + r2 * 0.85 - r * 0.2],
                      fill=fx5.rgba(DUST[k + 1], a))
            if r > 3:
                r3 = r * 0.36
                d.ellipse([x - r3 - r * 0.32, y - r3 - r * 0.38, x + r3 - r * 0.32, y + r3 - r * 0.38],
                          fill=fx5.rgba(DUST[k + 2], a * 0.9))


class Rocks(fx5.Effect):
    """砕けた石：小さな角ばった塊が放物線で飛び、床で一度跳ねて転がる"""

    def __init__(self, rng, pts, life=(50, 90)):
        # pts: (x, y, vx, vy, size)
        self.p = [[x, y, vx, vy, s, int(rng.uniform(*life)), 0, rng.uniform(0, math.tau), int(rng.integers(3)), 0]
                  for x, y, vx, vy, s in pts]

    def update(self):
        self.t += 1
        for q in self.p:
            q[0] += q[2]
            q[1] += q[3]
            q[3] += 0.16
            q[7] += q[2] * 0.3
            if q[1] > GROUND and q[3] > 0:
                q[1] = GROUND
                if q[9] < 1:
                    q[3] *= -0.32
                    q[2] *= 0.6
                    q[9] += 1
                else:
                    q[3] = 0
                    q[2] *= 0.8
            q[6] += 1
        self.p = [q for q in self.p if q[6] < q[5]]
        self.dead = not self.p

    def draw(self, L):
        for x, y, vx, vy, s, life, age, an, c, _ in self.p:
            a = 255 * min(1.0, (life - age) / 15)
            pts = [(x + math.cos(an + k * 2.1) * s, y + math.sin(an + k * 2.1) * s * 0.8) for k in range(3)]
            L.front.polygon(pts, fill=fx5.rgba(ROCK[c], a))
            L.front.point((x - s * 0.3, y - s * 0.3), fill=fx5.rgba(ROCK[2], a))


class Crater(fx5.Effect):
    """叩きつけられた跡：床のくぼみ（暗い楕円）と、そこから走るひび"""

    def __init__(self, rng, x, size, life=420):
        self.x, self.size, self.life = x, size, life
        self.cracks = []
        for k in range(int(3 + size * 3)):
            side = -1 if k % 2 else 1
            pts = [(x + side * rng.uniform(2, 6) * size, GROUND + 1)]
            for j in range(4):
                px, py = pts[-1]
                pts.append((px + side * rng.uniform(3, 7) * size, GROUND + 1 + rng.uniform(0, 3)))
            self.cracks.append(pts)

    def update(self):
        self.t += 1
        self.dead = self.t >= self.life

    def draw(self, L):
        f = min(1.0, (self.life - self.t) / 80)
        g = min(1.0, self.t / 4)
        w = 9 * self.size * g
        L.back.ellipse([self.x - w, GROUND - 1, self.x + w, GROUND + 3], fill=fx5.rgba((30, 26, 40), 200 * f))
        L.back.line([(self.x - w * 0.8, GROUND - 1), (self.x + w * 0.8, GROUND - 1)], fill=fx5.rgba(ROCK[2], 160 * f))
        n = int(5 * g)
        for pts in self.cracks:
            L.back.line(pts[:max(2, n)], fill=fx5.rgba((26, 22, 36), 230 * f), width=1)


class Gouge(fx5.Effect):
    """床を削った溝：太い暗い筋と、縁のめくれた明るい線"""

    def __init__(self, x0, x1, life=360):
        self.x0, self.x1, self.life = x0, x1, life

    def update(self):
        self.t += 1
        self.dead = self.t >= self.life

    def draw(self, L):
        f = min(1.0, (self.life - self.t) / 80)
        L.back.line([(self.x0, GROUND + 1), (self.x1, GROUND + 1)], fill=fx5.rgba((30, 26, 40), 210 * f), width=2)
        L.back.line([(self.x0, GROUND - 1), (self.x1, GROUND - 1)], fill=fx5.rgba(ROCK[2], 150 * f), width=1)


class WallCrack(fx5.Effect):
    """舞台の端の壁に叩きつけられた跡：放射状のひびと、欠けて落ちる破片"""

    def __init__(self, rng, x, y, size=1.0, life=600):
        self.x, self.y, self.life = x, y, life
        self.lines = []
        for k in range(9):
            an = k / 9 * math.tau + rng.uniform(-0.25, 0.25)
            pts = [(x, y)]
            ln = 0
            for j in range(4):
                ln += rng.uniform(4, 9) * size
                a2 = an + rng.uniform(-0.4, 0.4)
                pts.append((x + math.cos(a2) * ln, y + math.sin(a2) * ln * 0.9))
            self.lines.append(pts)
        self.r = 7 * size

    def update(self):
        self.t += 1
        self.dead = self.t >= self.life

    def draw(self, L):
        f = min(1.0, (self.life - self.t) / 100)
        g = min(1.0, self.t / 5)
        L.back.ellipse([self.x - self.r * g, self.y - self.r * g * 0.9, self.x + self.r * g, self.y + self.r * g * 0.9],
                       fill=fx5.rgba((26, 22, 36), 220 * f))
        for pts in self.lines:
            L.back.line(pts[:max(2, int(5 * g))], fill=fx5.rgba((20, 16, 30), 235 * f), width=1)


class SpeedLines(fx5.Effect):
    """吹き飛ぶ体の後ろへ流れる風の線（体についていく）"""

    def __init__(self, rng, at, life=16):
        self.at, self.rng, self.life = at, rng, life
        self.prev = None
        self.lines = []

    def update(self):
        self.t += 1
        x, y, vx, vy = self.at()
        sp = math.hypot(vx, vy)
        if sp > 1.5 and self.t < self.life - 4:
            ux, uy = -vx / sp, -vy / sp
            for _ in range(2):
                ox = self.rng.uniform(-10, 10) * uy
                oy = self.rng.uniform(-14, 14) * ux + self.rng.uniform(-10, 4)
                ln = self.rng.uniform(10, 26) * min(2.0, sp / 3)
                sx, sy = x + ox - ux * 6, y + oy - uy * 6
                self.lines.append([sx, sy, sx + ux * ln, sy + uy * ln, 6])
        for l_ in self.lines:
            l_[4] -= 1
        self.lines = [l_ for l_ in self.lines if l_[4] > 0]
        self.dead = self.t >= self.life and not self.lines

    def draw(self, L):
        for x0, y0, x1, y1, k in self.lines:
            L.front.line([(x0, y0), (x1, y1)], fill=fx5.rgba(WIND, 50 * k), width=1)


class KnockFX:
    """キャラごとの吹き飛びの状態を見て、演出を自動で出す"""

    def __init__(self, fx, rng, stage_half=160):
        self.fx, self.rng, self.half = fx, rng, stage_half
        self.st = {}

    def launch(self, c, at):
        """大技を受けた瞬間に呼ぶ：風の線（at() → (x, y, vx, vy)）"""
        self.fx.add(SpeedLines(self.rng, at, life=22))
        s = self.st.setdefault(c, dict(air=False, skid=False, skid_x0=None, prev=None, trail=0))
        s["trail"] = 30

    def step(self, c, hip, pos, vx, vy, skid, stopped):
        """hip：腰の舞台座標、pos：足もと（y<0 で宙）、vx, vy：腰の速さ（ドット／フレーム）"""
        ev = []
        if stopped:
            return ev
        s = self.st.setdefault(c, dict(air=False, skid=False, skid_x0=None, prev=None, trail=0))
        rng, fx = self.rng, self.fx
        air = pos[1] < -1.5
        sp = math.hypot(vx, vy)
        x = hip[0]
        # ---- 宙を吹き飛ぶ間：煙の尾
        if s["trail"] > 0:
            s["trail"] -= 1
            if air and sp > 2.0:
                fx.add(Puffs(rng, [(x - vx * 0.5 + rng.uniform(-2, 2), hip[1] + rng.uniform(-6, 4), -vx * 0.08, -vy * 0.05,
                                    rng.uniform(1.5, 2.5), rng.uniform(3.5, 6))], front=False, life=(18, 30), drag=0.9))
        # ---- 床に叩きつけられた
        if s["air"] and not air and abs(vx) > 1.6:
            k = min(2.2, abs(vx) / 2.0 + max(0.0, vy) / 4.0)
            d = 1 if vx > 0 else -1
            pts = []
            for j in range(int(8 + 6 * k)):
                an = rng.uniform(-0.15, 1.0)                   # 横へ低く爆ぜるドーム
                side = d if rng.random() < 0.65 else -d
                v = rng.uniform(1.0, 2.6) * k
                pts.append((x + rng.uniform(-4, 4), GROUND - rng.uniform(1, 5), side * v * math.cos(an), -v * math.sin(an) * 0.6,
                            rng.uniform(2, 3.5), rng.uniform(5, 9) * (0.7 + 0.3 * k)))
            fx.add(Puffs(rng, pts, front=True, life=(34, 60)))
            fx.add(Rocks(rng, [(x + rng.uniform(-6, 6), GROUND - 2, rng.uniform(-1.6, 1.6) + d * 0.8, -rng.uniform(1.5, 3.6) * k,
                                rng.uniform(0.9, 1.8)) for _ in range(int(6 + 6 * k))]))
            fx.add(Crater(rng, x, 0.6 + 0.4 * k))
            fx.add(fx5.Ring(x, GROUND, 16 + 10 * k, DUST[3], 12, sq=0.22))
            ev.append(("crash", k))
        # ---- 床を削って滑る
        if skid and not air and abs(vx) > 0.5:
            if not s["skid"]:
                s["skid"], s["skid_x0"] = True, x
                ev.append(("skid", abs(vx)))
            d = 1 if vx > 0 else -1
            s["n"] = s.get("n", 0) + 1
            if s["n"] % 3 == 0:
                fx.add(Puffs(rng, [(x - d * rng.uniform(2, 10), GROUND - rng.uniform(1, 5), -d * rng.uniform(0.1, 0.6),
                                    -rng.uniform(0.2, 1.0), rng.uniform(1.2, 2.5),
                                    rng.uniform(3, 8) * min(1.4, abs(vx) / 1.6))],
                              front=rng.random() < 0.6, life=(26, 50)))
            if rng.random() < 0.5:
                fx.add(Rocks(rng, [(x + d * 3, GROUND - 1, d * rng.uniform(0.6, 2.2), -rng.uniform(0.8, 2.2),
                                    rng.uniform(0.7, 1.2))], life=(30, 50)))
        elif s["skid"] and not air:                          # ---- 滑り止まった
            x0 = s["skid_x0"]
            if x0 is not None and abs(x - x0) > 4:
                fx.add(Gouge(min(x0, x), max(x0, x)))
            d = 1 if x > (x0 or x) else -1
            pts = [(x + rng.uniform(-14, 14) + d * 4, GROUND - rng.uniform(2, 16), rng.uniform(-0.5, 0.5) + d * 0.3,
                    -rng.uniform(0.1, 0.5), rng.uniform(2, 4), rng.uniform(5, 12)) for _ in range(10)]
            fx.add(Puffs(rng, pts, front=True, life=(60, 100), drag=0.95, rise=0.012))
            edge = abs(x - 160) > self.half - 62
            if edge:                                        # 舞台の端：背後の壁が砕けて石が降る
                wx = x + d * 10
                fx.add(WallCrack(rng, wx, GROUND - 26, 1.3))
                fx.add(Rocks(rng, [(wx + rng.uniform(-10, 10), GROUND - 40 - rng.uniform(0, 20), rng.uniform(-0.6, 0.6),
                                    rng.uniform(-0.5, 0.5), rng.uniform(0.9, 1.7)) for _ in range(10)], life=(60, 100)))
            ev.append(("settle", 1.0 + (0.6 if edge else 0.0)))
            s["skid"], s["skid_x0"] = False, None
        s["air"] = air
        return ev
