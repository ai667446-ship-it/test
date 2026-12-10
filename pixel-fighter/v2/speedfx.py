# -*- coding: utf-8 -*-
"""全キャラ共通の高速アクション表現：スメア作画・多重残像・高速移動ブラー・インパクトフレーム。

キャラの絵（ドット絵）そのものに速度感を持たせる。キャラごとの属性・色には依存しない（色は各キャラの絵から取る）。
流れ：通常作画 → 予備動作 → スメア → 多重残像・高速移動 → インパクトフレーム → 通常作画・決めポーズ

  Speed(theme)   1 キャラ分の状態。毎フレーム feed() してから layers() で重ねる絵を受け取る
  impact_frame() 攻撃が当たった最初の 1 フレームを、2 色のインパクトフレームに描きかえる

■ スメア（1〜3 フレームだけ）
  ① 多重の手足：直前のフレームから今までの途中の姿（サブフレーム）を 3 枚描いて重ねる。腕・扇・脚が弧に沿って
     何本にも分かれて見える（アニメの「多重の手足」）。色は元の絵のまま
  ② 流線：シルエットの後ろ側の端の色を、動きと逆向きに引き伸ばす（髪・袖・尻尾が筋になる）。行ごとに長さを変える
  ③ 輪郭の変形：動く向きに伸ばし、垂直方向に少し縮める
  3 フレーム続いたら必ず 1 フレーム以上は元の絵に戻す
■ 多重残像：4・7・10 フレーム前の絵を、元の色を残したまま theme 色へ寄せて半透明に。1 枚ごとに少し傾け・伸ばす。
  本体から 6 ドット以内の残像は出さない（本体を見やすく）
■ ブラー：動きの向きにだけ伸びるぼかし（同じ絵を進行方向の後ろへずらして平均）。速さに合わせて強くなり、止まったら即消える
"""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter


def _alpha(im, a):
    if a >= 1:
        return im
    arr = np.array(im)
    arr[..., 3] = (arr[..., 3] * a).astype(np.uint8)
    return Image.fromarray(arr, "RGBA")


def tint(im, col, amount, alpha):
    """元の色を残したまま col に寄せ、明るさを少し上げて半透明に"""
    arr = np.array(im).astype(np.float32)
    rgb = arr[..., :3]
    rgb = rgb * (1 - amount) + np.array(col, np.float32) * amount
    rgb = rgb + (255 - rgb) * 0.12
    arr[..., :3] = rgb
    arr[..., 3] *= alpha
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")


def _place(layer, im, pos):
    layer.alpha_composite(im, (int(round(pos[0])), int(round(pos[1]))))


def streak_smear(layer_size, im, pos, v, strength, seed):
    """流線＋輪郭の変形。im を pos に置いた絵を、速度 v の逆向きへ引き伸ばした絵（舞台サイズの層）を返す"""
    W, H = layer_size
    base = Image.new("RGBA", (W, H))
    _place(base, im, pos)
    ang = math.degrees(math.atan2(v[1], v[0]))
    # 動きを +x 向きにそろえる（PIL の rotate は反時計回り。画面は y が下なので角度をそのまま渡す）
    cx, cy = pos[0] + im.width / 2, pos[1] + im.height / 2
    rot = base.rotate(ang, resample=Image.NEAREST, center=(cx, cy))
    a = np.array(rot)
    alpha = a[..., 3] > 0
    out = a.copy()
    rng = np.random.default_rng(seed)
    rows = np.where(alpha.any(axis=1))[0]
    if len(rows) == 0:
        return base
    span = rows[-1] - rows[0] + 1
    band = rng.uniform(0.3, 1.0, span // 2 + 2)              # 2 行ずつ長さを変える（ぎざぎざの筋）
    for y in rows:
        xs = np.where(alpha[y])[0]
        x0 = xs[0]                                           # 後ろ側（動きと逆）の端
        mid = (y - rows[0]) / max(1, span - 1)
        prof = math.sin(math.pi * mid) ** 0.6                # 体の中ほどが長く、上下の端は短い
        L = int(strength * 22 * band[(y - rows[0]) // 2] * (0.35 + 0.65 * prof))
        if L <= 0:
            continue
        col = a[y, x0:x0 + 2, :3].mean(axis=0)
        for k in range(1, L + 1):
            xx = x0 - k
            if xx < 0:
                break
            if out[y, xx, 3] == 0:
                fade = (1 - k / (L + 1)) ** 1.4
                out[y, xx, :3] = col
                out[y, xx, 3] = int(235 * fade)
    sm = Image.fromarray(out, "RGBA")
    # 輪郭の変形：動く向きに伸ばし（1+0.35s）、縦に少し縮める
    sx, sy = 1 + 0.35 * strength, 1 - 0.12 * strength
    sm = sm.transform(sm.size, Image.AFFINE, (1 / sx, 0, cx - cx / sx, 0, 1 / sy, cy - cy / sy), resample=Image.NEAREST)
    return sm.rotate(-ang, resample=Image.NEAREST, center=(cx, cy))


def dir_blur(layer_size, im, pos, v, strength):
    """動きの向きだけに伸びるブラー（進行方向の後ろへずらした絵の平均）"""
    W, H = layer_size
    n = 7
    L = 3 + strength * 16
    ux, uy = v[0] / (math.hypot(*v) or 1), v[1] / (math.hypot(*v) or 1)
    acc = np.zeros((H, W, 4), np.float32)
    for k in range(n):
        tmp = Image.new("RGBA", (W, H))
        d = L * k / (n - 1)
        _place(tmp, im, (pos[0] - ux * d, pos[1] - uy * d))
        acc += np.array(tmp, np.float32)
    acc /= n
    out = Image.fromarray(np.clip(acc, 0, 255).astype(np.uint8), "RGBA")
    return _alpha(out, 0.75 * min(1, strength))


class Speed:
    """1 キャラ分。theme：残像に寄せる色（キャラの代表色）"""

    def __init__(self, theme, seed=1, smear_speed=3.0, blur_speed=2.2, ghost_speed=2.0, tip_smear=5.0):
        self.theme = theme
        self.hist = []              # (絵, 位置, 速さ, 速度ベクトル)
        self.smear_run = 0          # 連続でスメアにしたフレーム数
        self.blur = 0.0
        self.seed = seed
        self.th = dict(smear=smear_speed, blur=blur_speed, ghost=ghost_speed, tip=tip_smear)

    def feed(self, im, pos, v, tip_speed=0.0, stopped=False):
        """毎フレーム呼ぶ。v：腰の速度（舞台ドット/フレーム）。tip_speed：武器・手の先の速さ"""
        spd = math.hypot(*v)
        self.cur = (im, pos, spd, v, tip_speed, stopped)
        self.hist.append((im, pos, spd, v))
        self.hist = self.hist[-14:]
        # ブラー：速さで強くなり、止まったら即消える
        target = 0.0 if stopped else max(0.0, (spd - self.th["blur"]) / 3.0)
        self.blur = target if target > self.blur else (0.0 if target == 0 else self.blur * 0.5 + target * 0.5)

    def wants_smear(self):
        """速い瞬間だけ。3 フレーム続いたら、次は必ず元の絵に戻す"""
        im, pos, spd, v, tip, stopped = self.cur
        fast = (spd > self.th["smear"] or tip > self.th["tip"]) and not stopped
        return fast and self.smear_run < 3

    def layers(self, size, subframes=None):
        """(本体の後ろに置く層のリスト, 本体の絵の層)。subframes：[(絵, 位置), ...] 直前→今の途中の姿（古い順）"""
        im, pos, spd, v, tip, stopped = self.cur
        W, H = size
        back = []
        # ---- 多重残像：速さに応じて 2〜4 体。時間差で置き、古いものほど薄い。速い動きが終わっても数フレームかけて消える
        recent = max(h[2] for h in self.hist[-6:])
        self.fast_ago = 0 if recent > self.th["ghost"] else getattr(self, "fast_ago", 99) + 1
        if self.fast_ago < 8 and not stopped:
            n_g = 2 + (recent > self.th["ghost"] * 1.8) + (recent > self.th["ghost"] * 3.0)
            linger = 1.0 - self.fast_ago / 8
            sets = ((12, 0.16, 0.10), (10, 0.22, -0.10), (7, 0.34, 0.08), (4, 0.48, -0.05))[4 - n_g:]
            for k, (ago, a, sh) in enumerate(sets):
                a *= linger
                if len(self.hist) <= ago:
                    continue
                gim, gpos, _, gv = self.hist[-1 - ago]
                if math.hypot(gpos[0] - pos[0], gpos[1] - pos[1]) < 6:
                    continue                                   # 本体に重なりすぎる残像は出さない
                g = tint(gim, self.theme, 0.45 + 0.15 * k, a)
                # 1 枚ごとに少し傾ける・伸ばす（同じ絵の複製にしない）
                g = g.transform(g.size, Image.AFFINE, (1, sh, -sh * g.height / 2, 0, 1, 0), resample=Image.NEAREST)
                lay = Image.new("RGBA", (W, H))
                _place(lay, g, gpos)
                back.append(lay)
        # ---- ブラー
        if self.blur > 0.05:
            back.append(dir_blur(size, im, pos, v if spd > 0.1 else (1, 0), self.blur))
        # ---- スメア
        body = Image.new("RGBA", (W, H))
        smear = self.wants_smear()
        if smear:
            self.smear_run += 1
            s = min(1.0, max(spd / 5.0, tip / 9.0))
            if subframes:                                       # ① 多重の手足
                for j, (sim, spos) in enumerate(subframes):
                    lay = Image.new("RGBA", (W, H))
                    _place(lay, _alpha(sim, 0.35 + 0.2 * j), spos)
                    back.append(lay)
            vv = v if spd > 0.8 else ((-1, 0) if not subframes else self._tip_dir(subframes, pos))
            if spd > 0.8 or subframes:
                body = streak_smear(size, im, pos, vv, s, self.seed + len(self.hist))   # ②③
            else:
                _place(body, im, pos)
        else:
            self.smear_run = 0
            _place(body, im, pos)
        self.last_smear = smear
        return back, body

    @staticmethod
    def _tip_dir(subframes, pos):
        sim, spos = subframes[0]
        return (pos[0] - spos[0] or -1.0, pos[1] - spos[1])


# ------------------------------------------------------------------ インパクトフレーム
DARK = (14, 10, 34)


def silhouette_of(im, col):
    a = np.array(im)
    out = np.zeros_like(a)
    m = a[..., 3] > 0
    out[m, :3] = col
    out[m, 3] = 255
    return Image.fromarray(out, "RGBA")


def impact_frame(size, attacker, target, hit_at, hit_dir, squash=0.35):
    """インパクトフレーム（1 フレーム）の舞台の絵。
    attacker/target：(絵, 位置)。背景は暗い一色、攻撃側は黒、受けた側は白で、打たれた向きへ大きく潰れ伸びる"""
    W, H = size
    out = Image.new("RGBA", (W, H), DARK + (255,))
    # 打点から放射する太い明暗の帯（背景を割る）
    d = ImageDraw.Draw(out)
    for k in range(18):
        a = hit_dir + (k / 18) * math.tau
        w = 0.07 if k % 2 else 0.035
        L = 400
        d.polygon([hit_at, (hit_at[0] + math.cos(a - w) * L, hit_at[1] + math.sin(a - w) * L),
                   (hit_at[0] + math.cos(a + w) * L, hit_at[1] + math.sin(a + w) * L)], fill=(40, 34, 80, 255))
    tim, tpos = target
    s = silhouette_of(tim, (255, 252, 244))
    # 受けた側：打たれた向きへ伸ばし、直角方向に縮める（1 フレームだけの強い変形）
    cx, cy = tpos[0] + tim.width / 2, tpos[1] + tim.height / 2
    lay = Image.new("RGBA", (W, H))
    _place(lay, s, tpos)
    ang = math.degrees(hit_dir)
    lay = lay.rotate(ang, resample=Image.NEAREST, center=(cx, cy))
    sx, sy = 1 + squash, 1 - squash * 0.5
    lay = lay.transform(lay.size, Image.AFFINE, (1 / sx, 0, cx - cx / sx, 0, 1 / sy, cy - cy / sy), resample=Image.NEAREST)
    lay = lay.rotate(-ang, resample=Image.NEAREST, center=(cx, cy))
    out.alpha_composite(lay)
    aim, apos = attacker
    edge = silhouette_of(aim, (255, 252, 244))
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        _place(out, edge, (apos[0] + dx, apos[1] + dy))       # 攻撃側：白い縁取りの黒い影
    _place(out, silhouette_of(aim, (8, 6, 18)), apos)
    return out
