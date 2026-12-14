# -*- coding: utf-8 -*-
"""設定画（イラスト）からドット絵のキャラを作る：背景を消す → 縮小 → 全部の絵で共通の色セットに減色 → 1px の輪郭。

同じキャラの絵は必ず同じ色セットでまとめて減色する（1 枚ずつ減色すると、コマごとに髪や服の色が変わってしまう）。

  python3 pixelize.py mia     → ref/mia_px/ に 128px のスプライトと拡大の見本
"""
import os
import sys

import numpy as np
from PIL import Image, ImageEnhance, ImageFilter
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))

# キャラごとの元絵（ファイル, 切り抜き枠, 名前）と、高さ・色数
SETS = {
    "mia": dict(h=128, k=24, src=[("ref/mia_design.png", (668, 20, 776, 410), "front"),
                                  ("ref/mia_design.png", (818, 20, 924, 410), "side"),
                                  ("ref/mia_design.png", (940, 20, 1062, 410), "back")]),
    # 動き用：ChatGPT で作ったポーズ集（白背景・右向き）。全ポーズ同じ縮尺（立ち姿でおよそ 128px）
    "mia_pose": dict(scale=128 / 505, k=22, fringe=False,
                     fixed=[(250, 226, 212), (222, 182, 170), (236, 184, 40), (60, 40, 50)],   # 肌・肌の影・瞳・まつげ
                     src=[("ref/mia_poses.webp", (92, 11, 396, 489), "stance"),
                          ("ref/mia_poses.webp", (527, 18, 963, 489), "punch"),
                          ("ref/mia_poses.webp", (1030, 0, 1477, 487), "kick"),
                          ("ref/mia_poses.webp", (49, 526, 398, 1016), "hit"),
                          ("ref/mia_poses.webp", (590, 503, 857, 866), "jump"),
                          ("ref/mia_poses.webp", (1064, 498, 1441, 1024), "finish")]),
}
OUTLINE = (12, 10, 20)

# 顔は 128px でも 10 ドットほどしかなく、縮小では目が消えて髪と肌が混ざる → 手で打つ（. は元のまま）
FACE_COL = {"H": (232, 232, 244), "h": (172, 170, 192), "s": (252, 228, 216), "S": (226, 184, 176), "k": (40, 28, 44),
            "y": (255, 214, 60), "Y": (184, 122, 24), "w": (255, 255, 255), "m": (186, 92, 96)}
FACES = {
    "mia": {
        "front": (14, 9, ["hHHhHHHHhHh",
                          "HhsHsssHshH",
                          "HkkksssskkH",
                          "HyYksssyYkH",
                          "HYysssssYyH",
                          "hsssssssssh",
                          "hSsssssssSh",
                          "hSsssmsssSh",
                          ".hSsssssSh.",
                          "..hSSsSSh.."]),
        "side": (4, 9, ["..hHHHHHH",
                        ".hsHsHHHH",
                        ".hsskkkHH",
                        ".ssswyYHH",
                        "sssssYsHH",
                        "ssssssShH",
                        ".sssssShH",
                        ".msssSShH",
                        "..sssShHH",
                        "...SShHHH"]),
    },
}


def paint_face(im, name, tag):
    f = FACES.get(name, {}).get(tag)
    if not f:
        return im
    x0, y0, rows = f
    a = np.asarray(im).copy()
    for dy, row in enumerate(rows):
        for dx, ch in enumerate(row):
            if ch in FACE_COL:
                a[y0 + dy, x0 + dx] = FACE_COL[ch] + (255,)
    return Image.fromarray(a, "RGBA")


def cut_bg(im, tol=45):
    """枠の縁につながる、背景に近い色の部分を透明にする"""
    a = np.asarray(im.convert("RGB")).astype(int)
    edge = np.concatenate([a[0], a[-1], a[:, 0], a[:, -1]])
    bgc = np.median(edge, axis=0)
    near = np.abs(a - bgc).sum(-1) < tol
    lab, _ = ndimage.label(near)
    ids = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
    fg = ~np.isin(lab, list(ids))
    fg = ndimage.binary_opening(fg, iterations=1)
    lab2, n = ndimage.label(fg)                               # いちばん大きなかたまり（キャラ本体）だけ残す
    if n > 1:
        sizes = ndimage.sum(fg, lab2, range(1, n + 1))
        fg = lab2 == (1 + int(np.argmax(sizes)))
        fg = ndimage.binary_fill_holes(fg)
    return Image.fromarray(np.dstack([a, np.where(fg, 255, 0)]).astype(np.uint8), "RGBA")


def shrink(im, h=None, scale=None):
    im = im.crop(im.getbbox())
    if scale:
        w, h = max(1, round(im.width * scale)), max(1, round(im.height * scale))
    else:
        w = max(1, round(im.width * h / im.height))
    a = im.getchannel("A").resize((w, h), Image.BOX)
    rgb = im.convert("RGB").filter(ImageFilter.UnsharpMask(2, 120, 2))
    rgb = ImageEnhance.Color(ImageEnhance.Contrast(rgb).enhance(1.15)).enhance(1.35)   # 縮小で沈む色を起こす
    out = rgb.resize((w, h), Image.LANCZOS).convert("RGBA")
    out.putalpha(a)
    return out


def face_masks(cut, size):
    """元絵で肌・まつげ・瞳を見つけ、縮小後の各ドットに占める割合にする（顔の部品を減色で消さないため）"""
    cut = cut.crop(cut.getbbox())
    a = np.asarray(cut).astype(int)
    r, g, b, al = a[..., 0], a[..., 1], a[..., 2], a[..., 3] > 0
    skin = al & (r > 215) & (r - b >= 8) & (r - b < 60) & (g <= r - 3) & (g > b - 3) & (np.abs(g - (r + b) / 2) < 20)
    lab, n = ndimage.label(ndimage.binary_closing(skin, iterations=2))
    if n:                                                     # 顔：上のほうの大きな肌のかたまりのうち、一番前（右）
        top = a.shape[0] * 0.3
        best, bx = None, -1
        for j, sl in enumerate(ndimage.find_objects(lab), 1):
            sz = (lab[sl] == j).sum()
            cx = (sl[1].start + sl[1].stop) / 2
            if sl[0].start < top and sz > 250 and cx > bx:
                best, bx = j, cx
        face = lab == best if best else np.zeros_like(skin)
    else:
        face = np.zeros_like(skin)
    near = ndimage.binary_dilation(face, iterations=6) & ndimage.binary_fill_holes(face | ndimage.binary_dilation(face, iterations=3))
    eye_y = near & (r > 140) & (g > 95) & (b < 130) & (r - b > 60) & (g - b > 30)   # 黄色い瞳
    lash = near & (r + g + b < 200)                                          # まつげ・眉・口の線
    out = []
    for m in (skin & ndimage.binary_dilation(face, iterations=2), eye_y, lash):
        im = Image.fromarray((m * 255).astype(np.uint8), "L").resize(size, Image.BOX)
        out.append(np.asarray(im) / 255.0)
    return out


def palette(imgs, k, seed=0):
    """全部の絵の色をまとめて k 色に（k-means）"""
    px = np.concatenate([np.asarray(i).astype(float)[np.asarray(i)[..., 3] > 110][:, :3] for i in imgs])
    rng = np.random.default_rng(seed)
    C = px[rng.choice(len(px), k, replace=False)]
    for _ in range(30):
        lab = ((px[:, None] - C[None]) ** 2).sum(-1).argmin(1)
        C = np.array([px[lab == j].mean(0) if (lab == j).any() else C[j] for j in range(k)])
    return C


def apply(im, C, fringe=True):
    a = np.asarray(im).astype(float)
    m = a[..., 3] > 110
    out = np.zeros(a.shape, np.uint8)
    lab = ((a[m][:, :3][:, None] - C[None]) ** 2).sum(-1).argmin(1)
    out[m, :3] = C[lab].astype(np.uint8)
    out[m, 3] = 255
    # ぽつんと 1 つだけ違う色の点（ゴミ）を、まわりで一番多い色にそろえる
    idx = np.full(m.shape, -1)
    idx[m] = lab
    H, W = m.shape
    for y in range(1, H - 1):
        for x in range(1, W - 1):
            if idx[y, x] < 0:
                continue
            nb = idx[y - 1:y + 2, x - 1:x + 2].ravel()
            nb = nb[nb >= 0]
            if (nb == idx[y, x]).sum() == 1 and len(nb) >= 6:
                v = np.bincount(nb).argmax()
                out[y, x, :3] = C[v].astype(np.uint8)
    # 頭まわりの黒いにじみ（設定画の背景の影が残ったもの）を外側から削る
    for _ in range(3 if fringe else 0):
        al = out[..., 3] > 0
        edge = al & ndimage.binary_dilation(~al)
        dark = out[..., :3].astype(int).sum(-1) < 150
        kill = edge & dark
        kill[26:] = False
        out[kill] = 0
    # 1px の輪郭
    al = out[..., 3] > 0
    ring = ndimage.binary_dilation(al) & ~al
    out[ring] = OUTLINE + (255,)
    return Image.fromarray(out, "RGBA")


def build(name):
    cfg = SETS[name]
    raw, masks = [], {}
    for f, box, tag in cfg["src"]:
        cut = cut_bg(Image.open(os.path.join(HERE, f)).convert("RGB").crop(box))
        sm = shrink(cut, cfg.get("h"), cfg.get("scale"))
        raw.append((tag, sm))
        if cfg.get("fixed"):
            masks[tag] = face_masks(cut, sm.size)
    C = palette([r for _, r in raw], cfg["k"])
    if cfg.get("fixed"):                                      # 小さくて k-means に埋もれる色（肌・瞳）は必ず入れる
        C = np.concatenate([C, np.array(cfg["fixed"], float)])
    d = os.path.join(HERE, "ref", f"{name}_px")
    os.makedirs(d, exist_ok=True)
    outs = []
    for tag, r in raw:
        o = paint_face(apply(r, C, cfg.get("fringe", True)), name, tag)
        if tag in masks:                                      # 顔：肌を肌色に、瞳とまつげを 1 ドットでも残す
            sk, ey, la = masks[tag]
            a = np.asarray(o).copy()
            lum = a[..., :3].astype(int).sum(-1)
            on = (a[..., 3] > 0)
            fx = cfg["fixed"]
            sel = on & (sk > 0.45)
            a[sel & (lum >= 560)] = fx[0] + (255,)
            a[sel & (lum < 560)] = fx[1] + (255,)
            a[on & (la > 0.22)] = fx[3] + (255,)
            a[on & (ey > 0.06)] = fx[2] + (255,)
            o = Image.fromarray(a, "RGBA")
        o.save(os.path.join(d, f"{tag}.png"))
        outs.append(o)
    # 色見本と拡大の見本（×4）
    sw = Image.new("RGB", (len(C) * 16, 16))
    for j, c in enumerate(sorted(C.tolist(), key=sum)):
        sw.paste(tuple(int(v) for v in c), (j * 16, 0, j * 16 + 16, 16))
    sw.save(os.path.join(d, "palette.png"))
    S = 4
    W = sum(o.width * S + 40 for o in outs) + 40
    H = max(o.height for o in outs)
    prev = Image.new("RGBA", (W, H * S + 80), (46, 34, 70, 255))
    x = 40
    for o in outs:
        prev.alpha_composite(o.resize((o.width * S, o.height * S), Image.NEAREST), (x, 40 + (H - o.height) * S))
        x += o.width * S + 40
    prev.save(os.path.join(d, "preview.png"))
    return outs


if __name__ == "__main__":
    for n in sys.argv[1:] or ["mia"]:
        build(n)
