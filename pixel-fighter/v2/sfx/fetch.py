# -*- coding: utf-8 -*-
"""効果音の素材を Freesound から集める（CC0＝パブリックドメインの音だけ）。

  python3 sfx/fetch.py            → 足りない素材だけ取りに行く
  python3 sfx/fetch.py --redo ID  → その素材を取り直す

素材ごとに検索語・長さの範囲・本数を決め、検索結果をダウンロード数の多い順に見て、
音のページで CC0 であることを確かめてから、高音質のプレビュー（MP3）を取り、48kHz の WAV にして lib/ に置く。
出典（URL・作者・題名・ライセンス）は manifest.json に、人が読む一覧は CREDITS.md に、
見つからなかった素材は MISSING.md に書く（架空のファイル名は作らない）。
"""
import html
import json
import os
import re
import subprocess
import sys
import time
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
LIB = os.path.join(HERE, "lib")
MANIFEST = os.path.join(HERE, "manifest.json")
# 題名にこれを含む音は、用途に合わないので使わない（銃声・車・電子音の UI など）
EXCLUDE = ["gun", "car ", "car crash", "elevator", "cartoon", "retro", "snare", "cig", "button", "8bit", "8-bit", "chiptune",
           "machine", "rocket", "stick", "pipe", "champagne", "blanket", "chop", "damage sound", "heal", "music", "loop beat"]
UA = "Mozilla/5.0 (pixel-fighter sfx fetch)"

# 素材：id → (用途, [検索語...], 最短秒, 最長秒, 本数)
CATALOG = {
    # ---- A 動作音
    "step_stone": ("石の床の足音・着地", ["footstep stone", "footsteps concrete boots", "footstep", "single footstep"], 0.08, 2.0, 4),
    "land_heavy": ("重い着地・踏み切り", ["jump land", "body land ground"], 0.15, 1.5, 3),
    "cloth": ("衣擦れ・コートのはためき", ["cloth whoosh", "cloth movement fabric"], 0.1, 1.2, 4),
    "whoosh_fast": ("短く鋭い風切り（攻撃の振り始め）", ["swoosh fast", "whoosh short"], 0.1, 0.8, 5),
    "whoosh_heavy": ("重い風切り（蹴り・大振り）", ["heavy whoosh", "whoosh deep"], 0.2, 1.5, 3),
    "dash_wind": ("ダッシュの風圧", ["wind gust short", "air whoosh pass by", "whoosh air", "swish"], 0.2, 2.5, 3),
    # ---- B 素材音
    "glass_ding": ("結晶・ガラスの澄んだ響き（紺星）", ["glass ding", "crystal glass ring"], 0.3, 4.0, 4),
    "glass_shatter": ("結晶が砕ける（紺星）", ["glass shatter", "glass break"], 0.3, 3.0, 4),
    "ice_crack": ("結晶の棘が突き出す・割れる（紺星）", ["ice crack", "ice break"], 0.2, 2.5, 3),
    "metal_ring": ("硬質な金属の響き（障壁・星）", ["metal hit ring", "metal clang"], 0.3, 3.0, 4),
    "chime": ("星のきらめき（紺星の魔力）", ["wind chimes", "sparkle chime"], 0.5, 4.0, 3),
    "bowl": ("深い共鳴（紺星の魔法陣）", ["singing bowl", "tibetan bowl", "crystal bowl", "gong resonance"], 1.0, 25.0, 2),
    "bubbles": ("泡立ち（ルミナの毒）", ["bubbling liquid", "boiling bubbles"], 0.5, 5.0, 3),
    "acid_sizzle": ("じゅっと焼ける・気化（ルミナの着弾）", ["acid sizzle", "sizzle hiss"], 0.3, 4.0, 3),
    "gas_hiss": ("ガスの噴出・気化（ルミナの霧）", ["gas hiss", "steam release", "hiss", "aerosol spray"], 0.3, 6.0, 3),
    "slime": ("粘る液体・圧縮（ルミナの充填）", ["slime squish", "goo squelch"], 0.15, 2.0, 3),
    "debris": ("細かい破片・瓦礫", ["debris falling", "rubble small"], 0.3, 4.0, 3),
    # ---- エネルギー（レーザー・魔法陣・必殺）
    "charge": ("エネルギーの充填", ["energy charge", "power up charge"], 0.5, 4.0, 4),
    "laser_shot": ("レーザーの発射", ["laser shot", "laser blast"], 0.15, 1.5, 5),
    "beam_loop": ("持続するエネルギー音（光線）", ["energy beam", "force field hum"], 1.0, 8.0, 3),
    "magic_spell": ("魔法の発動・解放", ["magic spell cast", "magic whoosh"], 0.3, 3.0, 4),
    "drone_low": ("不気味な低周波の共鳴（ルミナの魔法陣）", ["dark drone low", "low rumble drone", "drone dark", "sub bass rumble"], 2.0, 40.0, 2),
    "riser": ("エネルギーの急激な増幅", ["riser whoosh", "reverse riser"], 0.8, 5.0, 3),
    # ---- C インパクト
    "punch": ("体への打撃", ["punch impact", "body punch"], 0.1, 1.2, 5),
    "hit_heavy": ("重い打撃・吹き飛ばし", ["heavy impact hit", "kick impact"], 0.15, 2.0, 4),
    "boom": ("衝撃波・重低音の破裂", ["cinematic boom", "impact boom"], 0.5, 5.0, 4),
    "explosion": ("爆発", ["explosion", "explosion distant", "explosion large", "explosion boom"], 0.8, 8.0, 4),
    "bodyfall": ("倒れ込み", ["body fall", "bodyfall"], 0.2, 2.0, 3),
    "block": ("ガード（硬い衝突）", ["shield block", "shield hit"], 0.1, 1.5, 3),
    # ---- D 余韻・環境
    "night_wind": ("夜風（環境音）", ["night wind ambience", "wind ambience"], 8.0, 120.0, 1),
}


def bad(title):
    t = title.lower() + " "
    return any(w in t for w in EXCLUDE)


def get(url, tries=3):
    for k in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.read()
        except Exception as e:                      # 一時的な失敗はしばらく待って取り直す
            if k == tries - 1:
                raise
            time.sleep(2 * (k + 1))


def search(q):
    url = "https://freesound.org/search/?" + urllib.parse.urlencode(
        {"q": q, "f": 'license:"Creative Commons 0"', "s": "Downloads (most first)"})
    s = get(url).decode("utf-8", "replace")
    out = []
    for m in re.finditer(r'<div\s+class="bw-player"(.*?)tabindex', s, re.S):
        a = dict(re.findall(r'data-([a-z0-9-]+)="([^"]*)"', m.group(1)))
        if "sound-id" not in a:
            continue
        out.append(dict(id=int(a["sound-id"]), user=html.unescape(a["username"]), title=html.unescape(a.get("title", "")),
                        dur=float(a.get("duration", 0)), downloads=int(a.get("num-downloads", 0) or 0),
                        mp3=a["mp3"].replace("-lq.mp3", "-hq.mp3")))
    return out


def is_cc0(user, sid):
    page = get(f"https://freesound.org/people/{urllib.parse.quote(user)}/sounds/{sid}/").decode("utf-8", "replace")
    return "creativecommons.org/publicdomain/zero/1.0" in page


def to_wav(mp3, wav):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", mp3, "-ar", "48000", "-ac", "2", wav], check=True)


def main():
    os.makedirs(LIB, exist_ok=True)
    man = json.load(open(MANIFEST)) if os.path.exists(MANIFEST) else {}
    redo = sys.argv[sys.argv.index("--redo") + 1] if "--redo" in sys.argv else None
    missing = {}
    for key, (use, queries, d0, d1, n) in CATALOG.items():
        have = [e for e in man.get(key, []) if os.path.exists(os.path.join(LIB, e["file"])) and not bad(e["title"])]
        for e in man.get(key, []):
            if e not in have and os.path.exists(os.path.join(LIB, e["file"])):
                os.remove(os.path.join(LIB, e["file"]))
        if key == redo:
            have = []
        if len(have) >= n:
            continue
        seen = {e["freesound_id"] for e in have}
        cands = []
        for q in queries:
            try:
                cands += search(q)
            except Exception as e:
                print("検索に失敗", q, e)
            time.sleep(1.0)
        cands = [c for c in cands if d0 <= c["dur"] <= d1 and c["id"] not in seen and not bad(c["title"])]
        uniq = {}
        for c in cands:
            uniq.setdefault(c["id"], c)
        cands = sorted(uniq.values(), key=lambda c: -c["downloads"])
        for c in cands:
            if len(have) >= n:
                break
            try:
                if not is_cc0(c["user"], c["id"]):
                    continue
                time.sleep(0.6)
                used = {e["file"] for e in have}
                fn = next(f"{key}_{i:02d}.wav" for i in range(1, 99) if f"{key}_{i:02d}.wav" not in used)
                tmp = os.path.join(LIB, "_dl.mp3")
                open(tmp, "wb").write(get(c["mp3"]))
                to_wav(tmp, os.path.join(LIB, fn))
                os.remove(tmp)
            except Exception as e:
                print("取得に失敗", c["id"], e)
                continue
            have.append(dict(file=fn, use=use, freesound_id=c["id"], title=c["title"], author=c["user"],
                             duration=round(c["dur"], 3), license="CC0 1.0",
                             url=f"https://freesound.org/people/{c['user']}/sounds/{c['id']}/"))
            print(f"{key}: {fn} ← {c['title']} / {c['user']} ({c['dur']:.2f}s)")
        man[key] = have
        if len(have) < n:
            missing[key] = (use, queries, len(have), n)
        json.dump(man, open(MANIFEST, "w"), ensure_ascii=False, indent=1)
    # 人が読む一覧
    with open(os.path.join(HERE, "CREDITS.md"), "w") as f:
        f.write("# 効果音素材の出典\n\nすべて Freesound の CC0 1.0（パブリックドメイン）。表記の義務はないが、出典を残す。\n\n")
        f.write("| ファイル | 用途 | 題名 | 作者 | URL |\n|---|---|---|---|---|\n")
        for key, items in man.items():
            for e in items:
                f.write(f"| {e['file']} | {e['use']} | {e['title']} | {e['author']} | {e['url']} |\n")
    with open(os.path.join(HERE, "MISSING.md"), "w") as f:
        f.write("# 不足している素材\n\n")
        if not missing:
            f.write("なし（すべての素材がそろっている）\n")
        for key, (use, qs, got, n) in missing.items():
            f.write(f"- {key}：{use}（{got}/{n} 本。検索語：{', '.join(qs)}）\n")
    print("不足：", list(missing) or "なし")


if __name__ == "__main__":
    main()
