# -*- coding: utf-8 -*-
"""仮のパーツ（動作確認用）。本物のパーツが届くまで、骨組み・重ね順・二次動作・関節の隙間の確認に使う。

仕様書のファイル名・2048×2048・RGBA・背景透明・同じ基準位置で、簡単な図形のパーツを書き出す。
関節は丸く重ねて、回しても隙間が出ないようにしてある（本物のパーツでも同じことが要る）。
  python3 make_placeholders.py [出力先=parts_placeholder]
"""
import os
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
C = 2048
HAIR, HAIR2 = (22, 26, 58, 255), (40, 60, 140, 255)
SKIN = (242, 218, 204, 255)
WHITE, BLUE, GOLD = (236, 238, 246, 255), (52, 84, 200, 255), (196, 170, 96, 255)
BLACK, BROWN = (30, 30, 40, 255), (70, 56, 50, 255)
NAVY = (36, 44, 92, 255)


def new():
    im = Image.new("RGBA", (C, C))
    return im, ImageDraw.Draw(im)


def capsule(d, a, b, r, fill, outline=None):
    d.line([a, b], fill=fill, width=2 * r)
    for p in (a, b):
        d.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=fill)
    if outline:
        d.line([a, b], fill=outline, width=6)


def mirror(pts):
    return [(2 * 1024 - x, y) for x, y in pts]


def main(out):
    os.makedirs(out, exist_ok=True)
    P = {}

    im, d = new()                                                    # 後ろ髪（長い）
    d.polygon([(880, 330), (1168, 330), (1210, 760), (1190, 1180), (1024, 1240), (858, 1180), (838, 760)], fill=HAIR)
    d.line([(1024, 420), (1024, 1200)], fill=HAIR2, width=10)
    P["hair_back"] = im

    im, d = new()                                                    # 頭・耳・首
    d.rectangle([985, 480, 1063, 610], fill=SKIN)
    d.ellipse([904, 300, 1144, 540], fill=SKIN)
    d.ellipse([890, 400, 930, 460], fill=SKIN)
    d.ellipse([1118, 400, 1158, 460], fill=SKIN)
    P["head_base"] = im

    im, d = new()
    for x in (978, 1070):
        d.ellipse([x - 22, 410, x + 22, 446], fill=(250, 250, 255, 255))
        d.ellipse([x - 14, 412, x + 14, 444], fill=(50, 90, 220, 255))
        d.ellipse([x - 6, 420, x + 6, 432], fill=(10, 14, 40, 255))
    P["eyes_open"] = im
    im, d = new()
    for x in (978, 1070):
        d.arc([x - 22, 414, x + 22, 444], 20, 160, fill=(40, 30, 50, 255), width=6)
    P["eyes_blink"] = im
    im, d = new()
    d.line([(1010, 492), (1038, 492)], fill=(150, 80, 90, 255), width=5)
    P["mouth_neutral"] = im
    im, d = new()
    d.ellipse([1006, 482, 1042, 506], fill=(130, 50, 70, 255))
    P["mouth_attack"] = im

    im, d = new()                                                    # 前髪
    d.polygon([(890, 330), (950, 270), (1024, 255), (1098, 270), (1158, 330), (1160, 420), (1120, 380), (1090, 440),
               (1050, 390), (1010, 450), (975, 385), (935, 440), (888, 420)], fill=HAIR)
    P["hair_front"] = im
    im, d = new()                                                    # 横髪（左＝本人の左＝画面の右）
    d.polygon([(1110, 380), (1160, 380), (1180, 620), (1150, 820), (1120, 760), (1130, 600)], fill=HAIR)
    d.ellipse([1130, 330, 1200, 400], fill=BLUE)                     # 青い花飾り
    P["hair_side_L"] = im
    im, d = new()
    d.polygon(mirror([(1110, 380), (1160, 380), (1180, 620), (1150, 820), (1120, 760), (1130, 600)]), fill=HAIR)
    P["hair_side_R"] = im
    im, d = new()                                                    # 独立した毛束
    d.polygon([(1150, 470), (1180, 470), (1270, 760), (1250, 1010), (1225, 1000), (1235, 770)], fill=HAIR2)
    P["hair_strands_01"] = im
    im, d = new()
    d.polygon(mirror([(1150, 470), (1180, 470), (1270, 760), (1250, 1010), (1225, 1000), (1235, 770)]), fill=HAIR2)
    P["hair_strands_02"] = im

    im, d = new()                                                    # コート（背面）
    d.polygon([(880, 600), (1168, 600), (1240, 1500), (808, 1500)], fill=WHITE)
    d.polygon([(940, 640), (1108, 640), (1150, 1480), (898, 1480)], fill=NAVY)
    P["coat_back"] = im
    for side, sg in (("L", 1), ("R", -1)):                           # 裾
        im, d = new()
        pts = [(1100, 1020), (1180, 1020), (1270, 1620), (1150, 1640)]
        pts = pts if sg > 0 else mirror(pts)
        d.polygon(pts, fill=WHITE)
        d.line([pts[2], pts[3]], fill=BLUE, width=18)
        P[f"coat_tail_{side}"] = im

    im, d = new()                                                    # 胴（首下〜腰。肩・脇・腰の下まで）
    d.polygon([(905, 590), (1143, 590), (1100, 1100), (948, 1100)], fill=BLACK)
    d.rectangle([990, 530, 1058, 600], fill=SKIN)                    # 首の付け根（頭を回しても隙間が出ないように）
    d.ellipse([930, 1040, 1118, 1180], fill=BLACK)                   # 脚の付け根の下まで
    d.ellipse([870, 570, 950, 690], fill=BLACK)
    d.ellipse([1098, 570, 1178, 690], fill=BLACK)
    P["torso_base"] = im
    im, d = new()                                                    # 胸元
    d.polygon([(985, 600), (1063, 600), (1024, 700)], fill=WHITE)
    d.polygon([(1000, 610), (1048, 610), (1024, 660)], fill=BLUE)
    d.rectangle([960, 720, 1088, 980], outline=(70, 70, 90, 255), width=8)
    P["outfit_front"] = im
    im, d = new()                                                    # ベルト・スカート
    d.polygon([(940, 1040), (1108, 1040), (1170, 1270), (878, 1270)], fill=NAVY)
    d.rectangle([945, 1000, 1103, 1055], fill=BROWN)
    P["waist_parts"] = im
    im, d = new()
    d.ellipse([1004, 1008, 1044, 1048], fill=GOLD)                   # 留め具
    P["ornaments"] = im

    for side, sg in (("L", 1), ("R", -1)):
        x = lambda v: v if sg > 0 else 2048 - v
        im, d = new()
        capsule(d, (x(1150), 630), (x(1185), 860), 46, WHITE)
        P[f"upper_arm_{side}"] = im
        im, d = new()
        capsule(d, (x(1185), 860), (x(1205), 1060), 40, WHITE)
        d.line([(x(1180), 1020), (x(1232), 1030)], fill=BLUE, width=14)
        P[f"forearm_{side}"] = im
        im, d = new()
        d.ellipse([x(1205) - 36, 1050, x(1205) + 36, 1130], fill=SKIN)
        P[f"hand_{side}"] = im
        im, d = new()
        capsule(d, (x(1080), 1110), (x(1090), 1480), 54, BLACK)
        P[f"thigh_{side}"] = im
        im, d = new()
        capsule(d, (x(1090), 1480), (x(1095), 1830), 44, BLACK)
        P[f"lower_leg_{side}"] = im
        im, d = new()                                                # 靴（つま先は前＝画面の左）
        fx = x(1095)
        d.polygon([(fx + 44, 1790), (fx - 44, 1790), (fx - 96, 1890), (fx - 96, 1920), (fx + 50, 1920)], fill=BROWN)
        P[f"foot_{side}"] = im

    im, d = new()                                                    # 刀（右手に下げて持つ）
    d.polygon([(836, 1150), (852, 1150), (866, 1700), (850, 1760), (838, 1700)], fill=(200, 214, 236, 255))
    d.line([(844, 1160), (856, 1690)], fill=(120, 150, 210, 255), width=4)
    P["katana_body"] = im
    im, d = new()
    d.ellipse([815, 1128, 871, 1156], fill=GOLD)
    P["katana_guard"] = im
    im, d = new()
    d.rectangle([833, 1020, 853, 1132], fill=NAVY)
    for y in range(1028, 1130, 16):
        d.line([(833, y), (853, y + 8)], fill=(90, 110, 190, 255), width=4)
    P["katana_hilt"] = im

    # エフェクト（本体と別の層）：青い斬撃の弧。中心＝画像の中心
    im = Image.new("RGBA", (1024, 1024))
    d = ImageDraw.Draw(im)
    for w, col in ((70, (40, 80, 255, 110)), (40, (90, 140, 255, 200)), (14, (235, 245, 255, 255))):
        d.arc([112, 112, 912, 912], 150, 300, fill=col, width=w)
    P["slash_blue_01"] = im

    for k, v in P.items():
        v.save(os.path.join(out, k + ".png"))
    print(f"{len(P)} 枚 → {out}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "parts_placeholder"))
