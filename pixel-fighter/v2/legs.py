# -*- coding: utf-8 -*-
"""下半身の自動制御（足の接地・歩幅・空中の脚・着地の沈み込み）。

キーフレームの脚は「体に対する足の位置」で書いてあるので、そのままだと
  - 体が横へ動くと足ごと滑る（足すべり）
  - 跳んでいる間も立ったときの脚の形のまま固まる（空中で硬直）
になる。LegSolver はキーフレームのポーズを毎フレーム受け取り、脚だけを作り直す。

■ 地面：足は着いた場所（世界座標）に固定。体が動いて足が置いていかれたら、片足ずつ踏み出す。
         踏み出す先は進む向きへ少し先回りし、足は弧を描いて上がる。
         キーフレームが足そのものを速く動かしている（踏み込み・蹴り足の引き）ときはそれに従う。
■ 空中：脚を角度で作る。上昇中は膝を抱え込み、頂点で前脚を畳み後ろ脚を伸ばし、落下中は着地に備えて伸ばす。
         横へ速く動いているときは脚が後ろへ流れる。吹き飛ばされているときは脚がばたつく。
         角度はばねで追いかけるので、地面の脚からなめらかにつながる。
■ 着地：落ちてきた速さに応じて腰が沈み、膝で受けてから戻る。

キャラは左向きで描く（前＝-x）。flipped のキャラは世界では右向き。
"""
import math

from poses import resolve, norm, check

GROUND_EPS = 0.6        # pos の y がこれより上（マイナス）なら空中


def _ease(u):
    return u * u * (3 - 2 * u)


class LegSolver:
    def __init__(self, legs, flipped):
        self.legs = legs
        self.sgn = -1 if flipped else 1
        self.anchor = {}            # 足 → 世界の x（着いている足）
        self.swing = {}             # 足 → [始めの x, 経過, 長さ, 上げる高さ]
        self.prev_local = {}        # 足 → 前フレームのキーフレーム上の足の x（体に対する）
        self.prev_pos = None
        self.air = False
        self.air_ang = {}           # 足 → [股関節の角度（胴に対する）, 膝の曲げ]
        self.air_vel = {}
        self.dip = 0.0
        self.dip_v = 0.0
        self.vy_prev = 0.0
        self.t = 0
        self.out = None
        self.events = []            # "step"（踏み出した足が着いた）／"land"（着地）。読んだら空にする

    # ------------------------------------------------------------ 内部
    def _reset_ground(self, p, pos):
        for k in "fb":
            if k + "_foot" in p:
                self.anchor[k] = pos[0] + self.sgn * p[k + "_foot"][0]
                self.prev_local[k] = p[k + "_foot"][0]
        self.swing.clear()

    def _ground(self, p, pos, vx):
        q = dict(p)
        fwd = -self.sgn                       # 世界での前の向き（+1 で右）
        for k in "fb":
            fk = k + "_foot"
            if fk not in p:                   # 蹴り足など角度で書いた脚は手を付けない
                self.anchor.pop(k, None)
                self.swing.pop(k, None)
                self.prev_local.pop(k, None)
                continue
            lx, ly = p[fk]
            want = pos[0] + self.sgn * lx     # キーフレームが望む足の世界 x
            moved = abs(lx - self.prev_local.get(k, lx))
            self.prev_local[k] = lx
            if k not in self.anchor:
                self.anchor[k] = want
            if p.get("skid"):                # 滑る（吹き飛ばされて床を削る）：足も一緒に動く
                self.anchor[k] = want
                self.swing.pop(k, None)
                continue
            if moved > 1.1 and k not in self.swing:
                self.anchor[k] = want         # キーフレームが足を速く動かしている → 従う
                continue
        # 踏み出す足を決める（片足ずつ。速いときは両足とも可）
        speed = abs(vx)
        errs = []
        for k in "fb":
            if p.get("skid"):
                break
            if k in self.anchor and k not in self.swing and k + "_foot" in p:
                want = pos[0] + self.sgn * p[k + "_foot"][0]
                errs.append((abs(self.anchor[k] - want), k))
        errs.sort(reverse=True)
        thresh = 4.5 if speed < 0.4 else 3.0
        for e, k in errs:
            busy = len(self.swing) > 0
            if e > 30:                         # 瞬間移動：足ごと移す
                self.anchor[k] = pos[0] + self.sgn * p[k + "_foot"][0]
                continue
            if e > thresh and (not busy or speed > 2.2 or e > 14):
                dur = int(max(4, min(10, round(10 - speed * 1.6))))
                lift = min(5.0, 1.6 + e * 0.28)
                self.swing[k] = [self.anchor[k], 0, dur, lift]
        for k in "fb":
            fk = k + "_foot"
            if fk not in p:
                continue
            lx, ly = p[fk]
            want = pos[0] + self.sgn * lx
            if k in self.swing:
                x0, n, dur, lift = self.swing[k]
                n += 1
                u = min(1.0, n / dur)
                tgt = want + vx * (dur - n) * 0.5           # 先回り
                x = x0 + (tgt - x0) * _ease(u)
                y = ly - lift * math.sin(math.pi * u)
                if u >= 1.0:
                    self.anchor[k] = x
                    del self.swing[k]
                    self.events.append("step")
                else:
                    self.swing[k][1] = n
                q[fk] = ((x - pos[0]) * self.sgn, y)
            elif k in self.anchor:
                q[fk] = ((self.anchor[k] - pos[0]) * self.sgn, ly)
        return q

    def _air_targets(self, p, vx, vy, blown):
        """(股関節の角度, 膝の曲げ) を前脚・後ろ脚について"""
        fwd_v = vx * -self.sgn
        rise = max(0.0, min(1.0, -vy / 2.5))
        fall = max(0.0, min(1.0, vy / 2.5))
        tuck = max(0.05, min(1.0, 0.5 + 0.5 * rise - 0.55 * fall))
        trail = max(-30.0, min(30.0, fwd_v * 5.0))
        if blown:                                  # 吹き飛ばされ：脚がばたつく
            w = math.sin(self.t * 0.55)
            return {"f": (55 + 30 * w - trail * 0.5, 70 + 30 * w), "b": (20 - 30 * w - trail * 0.5, 60 - 25 * w)}
        f = (20 + 75 * tuck - trail * 0.4, 25 + 95 * tuck)
        b = (-12 + 40 * tuck - trail * 0.7 + 4 * math.sin(self.t * 0.3), 40 + 60 * tuck)
        return {"f": f, "b": b}

    def _air(self, p, vx, vy):
        q = dict(p)
        r = resolve(p, *self.legs)
        down = 90 - r.get("lean", 0)
        blown = r.get("lean", 0) < -20 or p.get("face") == "closed" and r.get("lean", 0) < -10
        tg = self._air_targets(p, vx, vy, blown)
        for k in "fb":
            authored = k + "_foot" not in p           # 角度で書いた脚（蹴り・跳躍のポーズ）
            th, sh = r[k + "_thigh"], r[k + "_shin"]
            cur_h, cur_k = norm(th - down), norm(th - sh)
            if k not in self.air_ang:
                self.air_ang[k] = [cur_h, cur_k]
                self.air_vel[k] = [0.0, 0.0]
            if authored and not blown:
                # キーフレームの脚に、速さに応じた揺れだけ足す
                tgt = (cur_h - max(-20, min(20, vx * -self.sgn * 3)) + 5 * math.sin(self.t * 0.35 + (k == "b")), cur_k)
            else:
                tgt = tg[k]
            a, v = self.air_ang[k], self.air_vel[k]
            for i in range(2):                         # ばね（少し揺れて追いつく）
                v[i] = v[i] * 0.72 + (tgt[i] - a[i]) * 0.16
                a[i] += v[i]
            hip_r = max(-30, min(118, a[0]))
            knee = max(0, min(145, a[1]))
            q.pop(k + "_foot", None)
            q[k + "_thigh"] = down + hip_r
            q[k + "_shin"] = down + hip_r - knee
        return q

    def _fix_reach(self, p, q, pos):
        """固定した足が遠すぎて股関節・膝が可動域を外れるときは、キーフレームの足へ寄せて踏み直す"""
        for it in range(6):
            bad = check(resolve(q, *self.legs), lean_max=40, lean_min=-35)
            legs_bad = [k for k in "fb" if any(b.startswith(k + "股") or b.startswith(k + "膝") for b in bad)]
            if not legs_bad:
                return q
            for k in legs_bad:
                fk = k + "_foot"
                if fk not in q or fk not in p:
                    continue
                (ax, ay), (bx, by) = q[fk], p[fk]
                q[fk] = (ax + (bx - ax) * 0.4, ay + (by - ay) * 0.4)
                if k not in self.swing and k in self.anchor:
                    self.anchor[k] = pos[0] + self.sgn * q[fk][0]
        return p

    # ------------------------------------------------------------ 外から
    def step(self, p, pos, rot=0.0, stopped=False):
        """キーフレームのポーズ p（ksample の後）と位置 pos から、脚を作り直したポーズを返す"""
        if stopped and self.out is not None:
            return self.out
        self.t += 1
        vx = vy = 0.0
        if self.prev_pos is not None:
            vx, vy = pos[0] - self.prev_pos[0], pos[1] - self.prev_pos[1]
        self.prev_pos = pos
        in_air = pos[1] < -GROUND_EPS
        if abs(rot) > 8:                               # 回転中・倒れている：キーフレームのまま
            self.anchor.clear()
            self.swing.clear()
            self.air_ang.clear()
            self.air = in_air
            self.out = p
            return p
        if in_air:
            q = self._air(p, vx, vy)
            self.air = True
            self.vy_prev = vy
        else:
            if self.air:                               # 着地
                self.air = False
                self.air_ang.clear()
                self._reset_ground(p, pos)
                self.dip_v += min(3.2, 0.5 + max(0.0, self.vy_prev) * 0.7)
                self.events.append("land")
            q = self._ground(p, pos, vx)
            q = self._fix_reach(p, q, pos)
        # 着地の沈み込み（ばね）
        self.dip_v = self.dip_v * 0.7 - self.dip * 0.22
        self.dip += self.dip_v
        if abs(self.dip) > 0.05 and not in_air:
            hx, hy = q["hip"]
            q["hip"] = (hx, hy + max(-1.0, min(4.0, self.dip)))
        self.out = q
        return q
