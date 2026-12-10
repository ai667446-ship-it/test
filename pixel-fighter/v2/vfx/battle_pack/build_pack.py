# -*- coding: utf-8 -*-
"""Battle VFX Pack Vol.1 の SVG を、ブラウザの file:// でも読めるよう pack.js に埋め込む。

SVG の中身は 1 文字も変えない（文字列のまま入れる）。素材を足したら、これを実行し直す。
    python3 vfx/battle_pack/build_pack.py
"""
import hashlib
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    names = sorted(f for f in os.listdir(HERE) if f.endswith(".svg"))
    pack, sums = {}, {}
    for f in names:
        with open(os.path.join(HERE, f), encoding="utf-8") as fh:
            s = fh.read()
        pack[f[:-4]] = s
        sums[f[:-4]] = hashlib.sha256(s.encode("utf-8")).hexdigest()[:16]
    with open(os.path.join(HERE, "pack.js"), "w", encoding="utf-8") as fh:
        fh.write("// 自動生成（build_pack.py）：Battle VFX Pack Vol.1 の SVG 原本を、そのまま文字列で持つ。手で編集しない。\n")
        fh.write("const BFX_SVG = " + json.dumps(pack, ensure_ascii=False, indent=1) + ";\n")
        fh.write("const BFX_SHA = " + json.dumps(sums) + ";\n")
    print(f"{len(pack)} 素材 → pack.js")


if __name__ == "__main__":
    main()
