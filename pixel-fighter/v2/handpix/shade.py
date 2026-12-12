# -*- coding: utf-8 -*-
"""ドット絵の「塗り」工程：平塗りの部品に、光源（左上）からの立体の明暗を面（クラスター）で入れる。
- 素材ごとの色ランプ（暗→明）で、部品の形から面の向きを出して明暗を決める（枕状にはしない：光は左上から一方向）
- 部品の中に手で引いた濃い線は「房・ひだの境目」として扱い、境目ごとに別の塊として塗る
- 上に重なる部品は、下の部品に落ち影を落とす
- 塗った後に 1 ドットだけの塊（孤立ドット）を周りの色へ吸収し、面をまとめる
- 輪郭は光の当たる側だけ素材の中間色に落とす（セルアウト）"""
import numpy as np
from scipy import ndimage

L = np.array([-0.62, -0.70, 0.36])
L = L / np.linalg.norm(L)


def shade(layers, mats, W, H, cast=(1, 2)):
    """layers: 奥→手前の (canvas[list[list[str]]], mat_keys) ; mats: 素材名 → dict(
       chars=平塗りに戻す文字, lines=境目として扱う文字, ramp=[暗..明], out=輪郭文字, lit_out=光側の輪郭)"""
    ch_mat = {}
    for m, d in mats.items():
        for c in d["chars"] + d.get("lines", ""):
            ch_mat[c] = m
    out = [["."] * W for _ in range(H)]
    above = np.zeros((H, W), bool)            # 手前の部品が覆う範囲（落ち影用）
    shaded = []
    for cv in reversed(layers):               # 手前から処理して、奥の部品へ影を落とす
        a = np.array(cv)
        res = a.copy()
        occ = a != "."
        shadow = np.zeros((H, W), bool)
        dy, dx = cast
        shadow[dy:, dx:] = above[:-dy, :-dx]
        for m, d in mats.items():
            ramp = d["ramp"]
            body = np.isin(a, list(d["chars"]))
            lines = np.isin(a, list(d.get("lines", ""))) if d.get("lines") else np.zeros_like(body)
            lab, n = ndimage.label(body)       # 境目で分かれた塊ごとに塗る
            for k in range(1, n + 1):
                r = lab == k
                if r.sum() < 2:
                    continue
                h = ndimage.distance_transform_edt(np.pad(r, 1))[1:-1, 1:-1]
                h = np.minimum(h, d.get("round", 3.0))
                h = ndimage.gaussian_filter(h, 0.8)
                gy, gx = np.gradient(h)
                nz = np.full_like(h, d.get("flat", 0.9))
                nx, ny = -gx, -gy
                nn = np.sqrt(nx ** 2 + ny ** 2 + nz ** 2)
                lam = (nx * L[0] + ny * L[1] + nz * L[2]) / nn
                ys, xs = np.nonzero(r)          # 塊全体の向き（右下ほど暗い）
                cx = (xs - xs.min()) / max(1, xs.max() - xs.min())
                cy = (ys - ys.min()) / max(1, ys.max() - ys.min())
                v = lam[ys, xs] - d.get("turn", 0.35) * (cx - 0.35) - d.get("down", 0.15) * (cy - 0.3)
                v = np.where(shadow[ys, xs], v - d.get("cast_k", 0.45), v)
                th = d["th"]                    # 段の境目（len(ramp)-1 個）
                idx = np.searchsorted(th, v)
                res[ys, xs] = np.array(list(ramp))[idx]
            if lines.any():
                res[lines] = ramp[0]
        shaded.append((res, occ))
        above |= occ
    # 奥→手前に重ねる
    for res, occ in reversed(shaded):
        for y, x in zip(*np.nonzero(occ)):
            out[y][x] = res[y, x]
    out = np.array(out)
    out = clean(out, ch_mat, mats)
    out = selout(out, mats)
    return ["".join(r) for r in out]


def clean(a, ch_mat, mats, passes=2):
    """同じ素材の中で 1 ドットだけの色を、4 近傍で一番多い同素材の色へ吸収（面をまとめる）"""
    shade_chars = {c: m for m, d in mats.items() for c in d["ramp"]}
    H, W = a.shape
    for _ in range(passes):
        b = a.copy()
        for y in range(H):
            for x in range(W):
                c = a[y, x]
                if c not in shade_chars:
                    continue
                nb = [a[yy, xx] for yy, xx in ((y-1, x), (y+1, x), (y, x-1), (y, x+1))
                      if 0 <= yy < H and 0 <= xx < W]
                if c in nb:
                    continue
                same = [q for q in nb if shade_chars.get(q) == shade_chars[c]]
                if same:
                    b[y, x] = max(set(same), key=same.count)
        a = b
    return a


def selout(a, mats):
    """輪郭のうち、内側の隣が明るい面（光の当たる左上側）は素材の中間色に落とす"""
    H, W = a.shape
    b = a.copy()
    for m, d in mats.items():
        o, lo = d.get("out"), d.get("lit_out")
        if not o or not lo:
            continue
        lit = set(d["ramp"][-2:])
        for y in range(H):
            for x in range(W):
                if a[y, x] != o:
                    continue
                outer = [(y, x-1), (y-1, x)]     # 左・上が外（透明）で、右・下が明るい面
                if any(0 <= yy < H and 0 <= xx < W and a[yy, xx] == "." or yy < 0 or xx < 0
                       for yy, xx in outer):
                    inner = [a[yy, xx] for yy, xx in ((y, x+1), (y+1, x)) if yy < H and xx < W]
                    if any(q in lit for q in inner):
                        b[y, x] = lo
    return b


def antialias(rows, mats, min_step=3):
    """輪郭の長い段（3 ドット以上の水平・垂直の段）の角だけに、輪郭と面の間の中間色を 1 ドット置く。
    45 度の段や直線には入れない（入れすぎるとぼやけるため）"""
    a = np.array([list(r) for r in rows])
    H, W = a.shape
    b = a.copy()
    for m, d in mats.items():
        o = d.get("out")
        mid = d.get("aa")
        if not o or not mid:
            continue
        for y in range(1, H - 1):
            x = 0
            while x < W:                      # 横の段：輪郭が min_step 以上続く行
                if a[y, x] != o:
                    x += 1
                    continue
                x0 = x
                while x < W and a[y, x] == o:
                    x += 1
                run = x - x0
                if run < min_step:
                    continue
                for ex, sx in ((x0, -1), (x - 1, 1)):   # 段の端の内側に半調
                    for sy in (-1, 1):
                        yy, xx = y + sy, ex - sx
                        if 0 <= xx < W and a[yy, xx] in d["ramp"] and a[yy, ex] == o:
                            b[yy, xx] = mid
    return ["".join(r) for r in b]
