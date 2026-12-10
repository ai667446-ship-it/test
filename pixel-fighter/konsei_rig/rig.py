# -*- coding: utf-8 -*-
"""紺星のパーツ（透過 PNG）を骨組みで動かす。

・パーツはすべて 2048×2048 の共通キャンバスに、立ち姿の位置で描かれている前提（仕様書 1）
・骨（rig.json の bones）は関節の位置（pivot）と親を持つ。角度は画面での時計回りが +（度）
・パーツは骨に付いて回る。髪束・コートの裾は spring で遅れて追従する（二次動作）
・hair_strands_01..n.png は自動で骨を作る（回転の中心＝絵の上端の中央）
"""
import glob
import json
import math
import os
import re

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))


def T(x, y):
    return np.array([[1, 0, x], [0, 1, y], [0, 0, 1]], float)


def R(deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]], float)


def S(k):
    return np.array([[k, 0, 0], [0, k, 0], [0, 0, 1]], float)


def load_spec(path=os.path.join(HERE, "rig.json")):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


# ------------------------------------------------------------------ 納品チェック（仕様書 10）
def check_part(path, canvas):
    """1 枚のパーツの問題点（空なら OK）"""
    bad = []
    im = Image.open(path)
    if im.size != (canvas, canvas):
        bad.append(f"キャンバスが {im.size[0]}×{im.size[1]}（{canvas}×{canvas} にそろえる）")
    if im.mode != "RGBA":
        bad.append(f"形式が {im.mode}（RGBA にする）")
        im = im.convert("RGBA")
    a = np.asarray(im.getchannel("A"))
    if a.max() == 0:
        bad.append("絵がない（全部透明）")
        return bad
    if a.min() == 255:
        bad.append("背景が透明でない")
    corners = [a[0, 0], a[0, -1], a[-1, 0], a[-1, -1]]
    if max(corners) > 0:
        bad.append("四隅が透明でない（背景色が残っている）")
    rgb = np.asarray(im.convert("RGB")).astype(int)
    edge = (a > 10) & (a < 250)
    if edge.sum() > 200:
        white = edge & (rgb.min(axis=2) > 225)
        if white.sum() / edge.sum() > 0.35:
            bad.append(f"縁に白フチ（半透明の縁の {white.sum() / edge.sum():.0%} が白）")
    return bad


# ------------------------------------------------------------------ 骨組み
class Spring:
    """遅れて追従する回転（二次動作）。k：戻る強さ, d：減衰, g：動きへの反応"""

    def __init__(self, k, d, g):
        self.k, self.d, self.g = k, d, g
        self.a, self.v = 0.0, 0.0

    def step(self, drive):
        self.v = (self.v + (self.g * drive - self.a) * self.k) * self.d
        self.a += self.v
        return self.a


class Rig:
    def __init__(self, parts_dir, spec=None, work=0.5):
        """work：作業の縮尺（2048 → 1024 で描くなら 0.5）"""
        self.spec = spec or load_spec()
        self.canvas = self.spec["canvas"]
        self.face = self.spec.get("face", -1)
        self.dir = parts_dir
        self.work = work
        self.bones = {k: dict(v) for k, v in self.spec["bones"].items()}
        self.parts = {}            # ファイル名 → dict(bone, z, img, off, slot, state)
        self.missing = []
        for name, p in self.spec["parts"].items():
            path = os.path.join(parts_dir, name)
            if not os.path.exists(path):
                self.missing.append(name)
                continue
            if p.get("effect"):
                continue
            self.parts[name] = dict(p, **self._load(path))
        st = self.spec["strands"]
        for path in sorted(glob.glob(os.path.join(parts_dir, "hair_strands_*.png"))):
            name = os.path.basename(path)
            ld = self._load(path)
            x0, y0, x1, _ = ld["bbox"]
            b = "strand_" + re.sub(r"\D", "", name)
            self.bones[b] = dict(parent=st["bone_parent"], pivot=[(x0 + x1) / 2, y0 + 10], spring=st["spring"])
            self.parts[name] = dict(bone=b, z=st["z"], **ld)
        self.springs = {b: Spring(*v["spring"]) for b, v in self.bones.items() if "spring" in v}
        self.order = [b for b in self._topo()]
        self.prev = None

    def _load(self, path):
        im = Image.open(path).convert("RGBA")
        bb = im.getchannel("A").getbbox() or (0, 0, 1, 1)
        crop = im.crop(bb)
        w, h = max(1, round(crop.width * self.work)), max(1, round(crop.height * self.work))
        return dict(img=crop.resize((w, h), Image.LANCZOS), off=bb[:2], bbox=bb)

    def _topo(self):
        done, out = set(), []
        while len(out) < len(self.bones):
            for b, v in self.bones.items():
                if b not in done and (v["parent"] is None or v["parent"] in done):
                    done.add(b)
                    out.append(b)
        return out

    # ---- 姿勢 → 各骨の変換
    def solve(self, pose, root=(0.0, 0.0)):
        """pose：骨 → その骨の回転（度、親に対して）。root：腰の移動（キャンバス px）。
        戻り値：骨 → 3×3 行列（キャンバス → 動かした後のキャンバス）"""
        W = {}
        for b in self.order:
            v = self.bones[b]
            px, py = v["pivot"]
            M = T(px, py) @ R(pose.get(b, 0.0)) @ T(-px, -py)
            if v["parent"] is None:
                W[b] = T(*root) @ M
            else:
                W[b] = W[v["parent"]] @ M
        return W

    def point(self, W, bone, p=None):
        """骨の関節（または骨に付いた点 p）の、動かした後の位置"""
        p = self.bones[bone]["pivot"] if p is None else p
        q = W[bone] @ np.array([p[0], p[1], 1.0])
        return float(q[0]), float(q[1])

    def angle(self, W, bone):
        return math.degrees(math.atan2(W[bone][1, 0], W[bone][0, 0]))

    def secondary(self, pose, root, dt=1.0):
        """髪束・裾のばね：腰の速さと親の回転の速さで遅れて揺れる。pose に足して返す"""
        W = self.solve(pose, root)
        if self.prev is None:
            self.prev = (root, {b: self.angle(W, b) for b in self.bones})
        proot, pang = self.prev
        vx = (root[0] - proot[0]) / dt
        vy = (root[1] - proot[1]) / dt
        out = dict(pose)
        cur = {b: self.angle(W, b) for b in self.bones}
        for b, sp in self.springs.items():
            par = self.bones[b]["parent"]
            dang = (cur[par] - pang[par] + 180) % 360 - 180
            # 下へ垂れる髪・裾は、進む向きと逆へなびく（時計回り＝先が -x へ。+vx の移動で先は -x へ遅れる）。
            # 親が回るとその分だけ遅れる。上下の弾みも少し
            drive = 0.9 * vx - 0.8 * dang + 0.25 * vy
            out[b] = out.get(b, 0.0) + sp.step(drive)
        self.prev = (root, cur)
        return out

    # ---- 描く
    def render(self, pose, root, view, size, slots=None, only=None):
        """view：3×3（動かした後のキャンバス → 出力の画素）。size：出力の (w, h)。slots：{"eyes": "blink", ...}
        only：この骨に付いたパーツだけ描く（関節の確認用）"""
        slots = slots or {}
        W = self.solve(pose, root)
        frame = Image.new("RGBA", size)
        for name, p in sorted(self.parts.items(), key=lambda kv: kv[1]["z"]):
            if only is not None and p["bone"] not in only:
                continue
            if "slot" in p:
                want = slots.get(p["slot"])
                default = {"eyes": "open", "mouth": "neutral"}.get(p["slot"])
                if p["state"] != (want or default):
                    # 欲しい状態のパーツが無ければ既定のものを出す
                    have = any(q.get("slot") == p["slot"] and q["state"] == want for q in self.parts.values())
                    if have or p["state"] != default:
                        continue
            A = view @ W[p["bone"]] @ T(*p["off"]) @ S(1 / self.work)
            Ai = np.linalg.inv(A)
            # 出力のうち、このパーツが乗る範囲だけ変換する
            w, h = p["img"].size
            cs = [A @ np.array([x, y, 1.0]) for x in (0, w) for y in (0, h)]
            x0 = max(0, int(min(c[0] for c in cs)) - 2)
            y0 = max(0, int(min(c[1] for c in cs)) - 2)
            x1 = min(size[0], int(max(c[0] for c in cs)) + 3)
            y1 = min(size[1], int(max(c[1] for c in cs)) + 3)
            if x1 <= x0 or y1 <= y0:
                continue
            Bi = Ai @ T(x0, y0)
            data = (Bi[0, 0], Bi[0, 1], Bi[0, 2], Bi[1, 0], Bi[1, 1], Bi[1, 2])
            tile = p["img"].transform((x1 - x0, y1 - y0), Image.AFFINE, data, resample=Image.BICUBIC)
            frame.alpha_composite(tile, (x0, y0))
        return frame, W
