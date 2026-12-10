# -*- coding: utf-8 -*-
"""紺星のパーツの確認と、最初の 3 モーションの書き出し。

  python3 run.py check    [--parts DIR]   納品チェック（キャンバス・RGBA・透明・白フチ・足りないパーツ）→ out/parts_report.txt
  python3 run.py preview  [--parts DIR]   重ね合わせの確認（立ち姿＋関節の印）→ out/composite_preview.png
  python3 run.py seams    [--parts DIR]   関節を大きく回したときの隙間 → out/seams.png と表
  python3 run.py motions  [--parts DIR] [idle,advance,slash]   → out/<名前>.mp4（1080×1080・60fps）と out/<名前>_sheet.png
  python3 run.py all      [--parts DIR]
--parts を省くと parts/ を使い、無ければ parts_placeholder/（仮のパーツ）を使う。
"""
import collections
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import motions
from rig import Rig, S, T, check_part, load_spec

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
FPS = 60
SIZE = (1080, 1080)
VIEW_K = 0.5                     # キャンバス 2048 → 出力 1024
FONT = "/usr/share/fonts/truetype/fonts-japanese-gothic.ttf"


def font(n):
    try:
        return ImageFont.truetype(FONT, n)
    except OSError:
        return ImageFont.load_default()


def parts_dir(argv):
    if "--parts" in argv:
        return os.path.abspath(argv[argv.index("--parts") + 1])
    real = os.path.join(HERE, "parts")
    if os.path.isdir(real) and any(f.endswith(".png") for f in os.listdir(real)):
        return real
    return os.path.join(HERE, "parts_placeholder")


def view(camx=0.0, k=VIEW_K, cy=600):
    return T(SIZE[0] / 2, cy) @ S(k) @ T(-(1024 + camx), -1080)


MOTION_K, MOTION_CY = 0.40, 640          # モーションは少し引いて、刀と斬撃が画面に収まるように


def background(k=VIEW_K, cy=600):
    bg = Image.new("RGBA", SIZE, (14, 16, 34, 255))
    d = ImageDraw.Draw(bg)
    for y in range(SIZE[1]):
        v = y / SIZE[1]
        d.line([(0, y), (SIZE[0], y)], fill=(int(14 + 10 * v), int(16 + 12 * v), int(34 + 30 * v), 255))
    fy = cy + (1920 - 1080) * k
    d.line([(0, fy), (SIZE[0], fy)], fill=(70, 80, 140, 255), width=2)
    return bg


def checker(size, n=32):
    im = Image.new("RGBA", size, (200, 200, 205, 255))
    d = ImageDraw.Draw(im)
    for y in range(0, size[1], n):
        for x in range((y // n) % 2 * n, size[0], 2 * n):
            d.rectangle([x, y, x + n - 1, y + n - 1], fill=(170, 170, 178, 255))
    return im


# ------------------------------------------------------------------ 納品チェック
def cmd_check(pdir):
    spec = load_spec()
    rows, n_ok = [], 0
    names = list(spec["parts"]) + [e for e in spec["effects"] if e not in spec["parts"]]
    strands = sorted(f for f in os.listdir(pdir) if f.startswith("hair_strands_")) if os.path.isdir(pdir) else []
    for name in names + strands:
        path = os.path.join(pdir, name)
        if not os.path.exists(path):
            rows.append((name, "なし", ""))
            continue
        canvas = spec["canvas"] if name not in spec["effects"] or name in spec["parts"] else None
        bad = check_part(path, canvas) if canvas else [b for b in check_part(path, Image.open(path).size[0])
                                                       if not b.startswith("キャンバス")]
        rows.append((name, "要修正" if bad else "OK", " / ".join(bad)))
        n_ok += not bad
    extra = sorted(set(f for f in os.listdir(pdir) if f.endswith(".png")) - set(names) - set(strands)) if os.path.isdir(pdir) else []
    lines = [f"パーツのフォルダ：{pdir}", ""]
    w = max(len(r[0]) for r in rows) + 2
    lines += [f"{r[0]:<{w}}{r[1]:<5} {r[2]}" for r in rows]
    if extra:
        lines += ["", "rig.json に無いファイル（使わない）：" + "、".join(extra)]
    need = [r[0] for r in rows if r[1] == "なし" and r[0] in spec["parts"] and not spec["parts"][r[0]].get("effect")]
    lines += ["", f"OK {n_ok} 枚 / 要修正 {sum(r[1] == '要修正' for r in rows)} 枚 / 無い {sum(r[1] == 'なし' for r in rows)} 枚",
              "本体で無いもの：" + ("、".join(need) if need else "なし")]
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "parts_report.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))


# ------------------------------------------------------------------ 重ね合わせの確認
def cmd_preview(pdir):
    rig = Rig(pdir)
    V = view()
    ch, W = rig.render({}, (0, 0), V, SIZE)
    left = checker(SIZE)
    left.alpha_composite(ch)
    d = ImageDraw.Draw(left)
    f = font(15)
    for b, v in rig.bones.items():
        p = V @ W[b] @ np.array([*v["pivot"], 1.0])
        if v["parent"]:
            q = V @ W[v["parent"]] @ np.array([*rig.bones[v["parent"]]["pivot"], 1.0])
            d.line([(q[0], q[1]), (p[0], p[1])], fill=(255, 60, 120, 220), width=2)
        col = (40, 220, 255, 255) if "spring" in v else (255, 60, 120, 255)
        d.ellipse([p[0] - 6, p[1] - 6, p[0] + 6, p[1] + 6], fill=col, outline=(0, 0, 0, 255))
        d.text((p[0] + 8, p[1] - 8), b, font=f, fill=(0, 0, 0, 255), stroke_width=2, stroke_fill=(255, 255, 255, 255))
    right = background()
    right.alpha_composite(ch)
    sheet = Image.new("RGB", (SIZE[0] * 2, SIZE[1] + 70), (20, 20, 28))
    sheet.paste(left.convert("RGB"), (0, 70))
    sheet.paste(right.convert("RGB"), (SIZE[0], 70))
    dd = ImageDraw.Draw(sheet)
    dd.text((16, 12), f"重ね合わせの確認（{os.path.basename(pdir)}）：赤＝関節　水色＝遅れて揺れる骨（髪・裾）", font=font(26), fill=(255, 255, 255))
    miss = [m for m in rig.missing if not load_spec()["parts"][m].get("effect")]
    dd.text((16, 44), "無いパーツ：" + ("、".join(miss) if miss else "なし"), font=font(18), fill=(255, 200, 120))
    os.makedirs(OUT, exist_ok=True)
    sheet.save(os.path.join(OUT, "composite_preview.png"))
    print("→ out/composite_preview.png")


# ------------------------------------------------------------------ 関節の隙間
JOINTS = [("head", 25), ("upper_arm_L", 120), ("forearm_L", 110), ("hand_L", 50), ("upper_arm_R", 120),
          ("forearm_R", 110), ("hand_R", 50), ("thigh_L", 60), ("lower_leg_L", 80), ("foot_L", 30),
          ("thigh_R", 60), ("lower_leg_R", 80), ("foot_R", 30), ("torso", 20)]


def holes(img, p, r):
    a = np.asarray(img.getchannel("A"))
    yy, xx = np.ogrid[:a.shape[0], :a.shape[1]]
    m = (xx - p[0]) ** 2 + (yy - p[1]) ** 2 <= r * r
    return int((a[m] < 64).sum()), int(m.sum())


def cmd_seams(pdir):
    """関節ごとに、そこでつながる 2 つの骨のパーツだけを描いて確かめる：
    ・重なり：子のパーツも親のパーツも、関節の円（半径 r）を覆っているか（回しても隙間が出ない条件）
    ・回したとき：関節を ± に大きく回して、関節の円に透明な所が増えないか"""
    rig = Rig(pdir)
    V = view()
    r = 16
    rows, tiles = [], []
    has = lambda b: any(p["bone"] == b for p in rig.parts.values())
    for b, amp in JOINTS:
        par = rig.bones[b].get("joins", rig.bones[b]["parent"])
        if b == "torso":
            continue                                   # 胴は腰で回る：脚の付け根（thigh）の確認で見る
        if not has(b) or not has(par):
            rows.append(f"{b:<13} （{b if not has(b) else par} にパーツが無いので確かめない）")
            continue
        pair = {b, par}
        base, W0 = rig.render({}, (0, 0), V, SIZE, only=pair)
        p0 = V @ W0[b] @ np.array([*rig.bones[b]["pivot"], 1.0])
        h0, n = holes(base, p0, r)
        cov = {}
        for who in (b, par):
            im_, _ = rig.render({}, (0, 0), V, SIZE, only={who})
            cov[who] = 1 - holes(im_, p0, r)[0] / n
        res = []
        for sg in (-1, 1):
            im, W = rig.render({b: sg * amp}, (0, 0), V, SIZE, only=pair)
            p = V @ W[b] @ np.array([*rig.bones[b]["pivot"], 1.0])
            h, _ = holes(im, p, r)
            res.append(h - h0)
            bg = checker(SIZE, 8)
            bg.alpha_composite(im)
            c = bg.crop((int(p[0]) - 60, int(p[1]) - 60, int(p[0]) + 60, int(p[1]) + 60)).resize((180, 180), Image.NEAREST)
            dc = ImageDraw.Draw(c)
            dc.ellipse([90 - r * 1.5, 90 - r * 1.5, 90 + r * 1.5, 90 + r * 1.5], outline=(255, 0, 90), width=2)
            dc.text((4, 2), f"{b} {sg * amp:+d}°", font=font(14), fill=(0, 0, 0), stroke_width=2, stroke_fill=(255, 255, 255))
            tiles.append(c.convert("RGB"))
        prob = []
        if cov[b] < 0.6:
            prob.append(f"{b} の絵が関節まで届いていない（覆い {cov[b]:.0%}）")
        if cov[par] < 0.6:
            prob.append(f"{par} の絵が関節まで届いていない（覆い {cov[par]:.0%}）")
        if max(res) > n * 0.05:
            prob.append("回すと隙間が出る")
        rows.append(f"{b:<13} ±{amp:>3}°  覆い 子 {cov[b]:>4.0%} / 親 {cov[par]:>4.0%}  回したときの隙間の増え {res[0]:>4} / {res[1]:>4} px  "
                    + ("OK" if not prob else "← " + "、".join(prob) + "（関節の下まで描き足す）"))
    cols = 8
    sheet = Image.new("RGB", (180 * cols, 180 * max(1, (len(tiles) + cols - 1) // cols)), (30, 30, 30))
    for i, t in enumerate(tiles):
        sheet.paste(t, ((i % cols) * 180, (i // cols) * 180))
    os.makedirs(OUT, exist_ok=True)
    sheet.save(os.path.join(OUT, "seams.png"))
    with open(os.path.join(OUT, "seams.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(rows) + "\n")
    print("\n".join(rows))
    print("→ out/seams.png")


# ------------------------------------------------------------------ モーション
def tint(img, col, a):
    """残像：形はそのまま、青く染めて薄く"""
    al = img.getchannel("A").point(lambda v: int(v * a))
    out = Image.new("RGBA", img.size, col + (0,))
    out.putalpha(al)
    return out


def cmd_motions(pdir, names):
    os.makedirs(OUT, exist_ok=True)
    spec = load_spec()
    face = spec.get("face", -1)
    fx_img = None
    fx_path = os.path.join(pdir, "slash_blue_01.png")
    if os.path.exists(fx_path):
        fx_img = Image.open(fx_path).convert("RGBA")
    for name in names:
        fn, secs = motions.MOTIONS[name]
        rig = Rig(pdir)
        n = round(secs * FPS) * (2 if name != "slash" else 1)
        path = os.path.join(OUT, f"{name}.mp4")
        ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{SIZE[0]}x{SIZE[1]}",
                               "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", path],
                              stdin=subprocess.PIPE)
        camx, ghosts, prev_tip, frames = 0.0, collections.deque(maxlen=4), None, []
        bg = background(MOTION_K, MOTION_CY)
        for i in range(n):
            t = (i / FPS) % secs if name != "slash" else i / FPS
            pose, root, slots, fx = fn(t, face)
            if name == "advance":           # 前進は 2 回目も続けて進む
                root = (root[0] + face * 430 * secs * (i // round(secs * FPS)), root[1])
            pose = rig.secondary(pose, root)
            camx += (root[0] - camx) * 0.12
            V = view(camx, MOTION_K, MOTION_CY)
            ch, W = rig.render(pose, root, V, SIZE, slots)
            frame = bg.copy()
            # 速い所だけ：刀の先の速さで残像を出す（通常時は出さない）
            tip = V @ W["katana"] @ np.array([850, 1750, 1.0]) if "katana" in W else None
            speed = 0.0 if tip is None or prev_tip is None else float(np.hypot(*(tip[:2] - prev_tip[:2])))
            prev_tip = tip
            if fx.get("fast") and speed > 26:   # モーションが「速い」と印を付けた区間の、本当に速い所だけ
                for k, g in enumerate(reversed(ghosts)):
                    frame.alpha_composite(tint(g, (90, 140, 255), 0.42 - 0.12 * k))
            ghosts.append(ch)
            frame.alpha_composite(ch)
            if "slash" in fx and fx_img is not None:       # 斬撃は本体とは別の層：肩を中心に、刀の届く半径で
                sh = V @ W["upper_arm_R"] @ np.array([*rig.bones["upper_arm_R"]["pivot"], 1.0])
                k = 2.4 * MOTION_K
                e = fx_img.resize((int(fx_img.width * k), int(fx_img.height * k)), Image.BILINEAR)
                if face > 0:
                    e = e.transpose(Image.FLIP_LEFT_RIGHT)
                e.putalpha(e.getchannel("A").point(lambda v, a=fx["slash"]: int(v * a)))
                lay = Image.new("RGBA", SIZE)
                lay.paste(e, (int(sh[0] - e.width / 2), int(sh[1] - e.height / 2)), e)
                frame.alpha_composite(lay)
            rgb = frame.convert("RGB")
            ff.stdin.write(rgb.tobytes())
            if i % 6 == 0:
                frames.append(rgb)
        ff.stdin.close()
        ff.wait()
        cols = 6
        th = [f.resize((360, 360)) for f in frames]
        sheet = Image.new("RGB", (360 * cols, 360 * ((len(th) + cols - 1) // cols)), (0, 0, 0))
        for j, f in enumerate(th):
            sheet.paste(f, ((j % cols) * 360, (j // cols) * 360))
            ImageDraw.Draw(sheet).text(((j % cols) * 360 + 6, (j // cols) * 360 + 4), f"{j * 6 / FPS:.2f}s", font=font(16), fill=(255, 255, 255))
        sheet.save(os.path.join(OUT, f"{name}_sheet.png"))
        print(f"→ out/{name}.mp4（{n} フレーム）と out/{name}_sheet.png")


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return
    pdir = parts_dir(argv)
    if pdir.endswith("parts_placeholder") and not os.path.isdir(pdir):
        import make_placeholders
        make_placeholders.main(pdir)
    cmd = argv[1]
    names = [a for a in argv[2:] if not a.startswith("--") and not os.path.isdir(a)]
    names = names[0].split(",") if names else list(motions.MOTIONS)
    if cmd in ("check", "all"):
        cmd_check(pdir)
    if cmd in ("preview", "all"):
        cmd_preview(pdir)
    if cmd in ("seams", "all"):
        cmd_seams(pdir)
    if cmd in ("motions", "all"):
        cmd_motions(pdir, names)


if __name__ == "__main__":
    main(sys.argv)
