# -*- coding: utf-8 -*-
"""残りの素材プロンプト.md から、スマホでコピーしやすい HTML を作る。
  python3 make_mobile.py → プロンプト_スマホ用.html
"""
import html, json, os, re
HERE = os.path.dirname(os.path.abspath(__file__))
md = open(os.path.join(HERE, "残りの素材プロンプト.md"), encoding="utf-8").read()

groups = {"紺星": "k", "影環ルミナ": "r", "背景": "b"}
cards, grp = [], None
for part in re.split(r"\n(?=# |### )", md):
    head = part.split("\n", 1)[0]
    if head.startswith("# "):
        name = head[2:].split("（")[0].strip()
        grp = groups.get(name)
        continue
    if not head.startswith("### ") or grp is None:
        continue
    title = head[4:].strip()
    m = re.search(r"保存名 `([^`]+)`", title)
    save = m.group(1) if m else ""
    title = re.sub(r"（保存名.*?）", "", title).strip()
    att = re.search(r"添付するもの：(.+)", part)
    attach = re.sub(r"`", "", att.group(1)).strip() if att else ""
    attach = re.sub(r"(届いた画像/紺星/|v2/ref/)", "", attach).split("。")[0]
    attach = re.sub(r"0\d_([^.、]+)\.png", r"「\1」の表", attach)
    code = re.search(r"```\n(.*?)```", part, re.S)
    if not code:
        continue
    body = code.group(1).rstrip()
    lines = body.split("\n")
    vari = [l for l in lines if re.match(r"^（[A-Z]+\d）", l)]
    if vari:  # 番号ごとに1枚へ分ける
        for v in vari:
            tag = re.match(r"^（([A-Z]+\d)）", v).group(1)
            text = "\n".join(l for l in lines if l not in vari or l == v)
            text = text.replace(v, v.split("）", 1)[1])
            short = re.split(r"[：（]", v.split("）", 1)[1])[0]
            cards.append(dict(g=grp, id=tag, title=f"{tag} {short}", save=tag + ".png",
                              attach=attach, text=text))
    else:
        cid = title.split("：")[0].strip()
        cards.append(dict(g=grp, id=(grp + cid), title=title.replace("：", " "), save=save, attach=attach, text=body))

page = open(os.path.join(HERE, "mobile_template.html"), encoding="utf-8").read()
page = page.replace("/*DATA*/[]", json.dumps(cards, ensure_ascii=False))

# 添付用の参考画像（スマホに無いもの）をページに埋め込む。長押しで保存できる
import base64, io
from PIL import Image
REFS = [("stage_now.png", "BG0 に添付（今の背景）"), ("rumina_vs.png", "ルミナ A・B1 に添付"),
        ("rumina_design.png", "ルミナ A に添付")]
figs = []
for f, note in REFS:
    im = Image.open(os.path.join(HERE, "..", "v2", "ref", f)).convert("RGB")
    im.thumbnail((1280, 1280))
    buf = io.BytesIO(); im.save(buf, "JPEG", quality=88)
    figs.append(f'<figure><img alt="{f}" src="data:image/jpeg;base64,{base64.b64encode(buf.getvalue()).decode()}">'
                f'<figcaption><b>{f}</b>　{note}</figcaption></figure>')
page = page.replace("<!--REFS-->", "".join(figs))
open(os.path.join(HERE, "プロンプト_スマホ用.html"), "w", encoding="utf-8").write(page)
print(len(cards), "cards")
for c in cards: print(c["g"], c["id"], c["title"], "|", c["save"], "|", c["attach"])
