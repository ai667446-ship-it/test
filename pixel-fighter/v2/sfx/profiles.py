# -*- coding: utf-8 -*-
"""出来事 → 鳴らす素材の層。キャラクターごとの音響プロフィールもここに書く。

層の書き方（dict）：
  src   素材の種類（manifest.json のキー）／synth="sub" で補助の重低音
  bus   move・attack・magic・impact・tail・ui（engine.BUSES）
  gain  dB　pitch 半音（pitch_var はゆらぎの幅）　at 出来事からのずれ（秒。負＝先に鳴らす）
  len   長さの上限（秒）　offset 素材の途中から　hp/lp フィルター（Hz）　reverse 逆再生
  sustain=True 持続音（出来事の dur に合わせて伸ばす）　release 消える長さ
  min_s この強さ以上のときだけ鳴らす層　s_db 強さ 1 あたりの音量の増減（dB）　which 素材の番号を固定
出来事に duck（深さ 0〜0.75）を書くと、その瞬間ほかの音を引っ込めて打撃を目立たせる。

■ 音響プロフィール
  紺星（k.）：星・蒼光・結晶・金属・透明感。結晶とガラスの澄んだ響き、鈴のきらめき、鉢の深い共鳴、
              硬い金属の芯。必殺は重い低音に「星が砕ける」ガラスの崩れを重ねる。
  影環ルミナ（r.）：黄緑の魔力・エネルギーの圧縮・毒。魔法陣は不気味な低い唸り、充填は液体が押し縮められる粘り、
              光線は詰まったエネルギーの破裂（低い芯＋鋭い発射音）、着弾はじゅっと焼ける泡と気化、
              幻の消散・転移は霧が抜けるようなシュッという気化音。必殺は重低音に毒の拡散（泡・噴出）を重ねる。
  共通（c.）：足音・衣擦れ・風切り・体への打撃・倒れ込み。全員で同じ基準の重さ・残響にそろえる。
今後のキャラは、同じ形で「<頭文字>.<技>.<段階>」を足す。
"""

# 使わない素材（題名から用途に合わないと判断したもの）
EXCLUDE = ("whoosh_fast_01.wav", "cloth_01.wav", "glass_ding_03.wav", "explosion_04.wav", "magic_spell_03.wav",
           "hit_heavy_01.wav", "charge_02.wav", "punch_02.wav", "metal_ring_01.wav")


def L(src, bus="attack", **kw):
    d = dict(src=src, bus=bus)
    d.update(kw)
    return d


def SUB(bus="impact", **kw):
    d = dict(synth="sub", bus=bus, pitch_var=0)
    d.update(kw)
    return d


EVENTS = {}


def ev(name, *layers, duck=0.0, duck_len=0.25):
    EVENTS[name] = dict(layers=list(layers), duck=duck, duck_len=duck_len)


# ================================================================== 共通（動作・打撃）
ev("c.step", L("step_stone", "move", gain=-4, pitch_var=1.5, which=(1, 2, 4)), L("cloth", "move", gain=-14, at=-0.02))
ev("c.land", L("land_heavy", "move", gain=-2), L("step_stone", "move", gain=-6, which=(1, 2)),
   L("cloth", "move", gain=-12, at=-0.03), L("debris", "tail", gain=-20, lp=2500, len=0.5, min_s=1.0))
ev("c.dash", L("dash_wind", "move", gain=-2, which=(1, 2)), L("cloth", "move", gain=-8), L("step_stone", "move", gain=-6, which=(1, 4)))
ev("c.backstep", L("whoosh_fast", "move", gain=-6, pitch=-2), L("cloth", "move", gain=-8), L("step_stone", "move", gain=-8, at=0.08))
ev("c.jump", L("cloth", "move", gain=-6), L("whoosh_fast", "move", gain=-10, pitch=-3), L("step_stone", "move", gain=-6, which=(4,)))
ev("c.swing", L("whoosh_fast", "move", gain=-4, which=(2, 3, 4)), L("cloth", "move", gain=-12))
ev("c.swing_heavy", L("whoosh_heavy", "move", gain=-2), L("whoosh_fast", "move", gain=-8, pitch=-4), L("cloth", "move", gain=-10))
ev("c.bodyfall", L("bodyfall", "impact", gain=-1, which=(1, 2)), L("land_heavy", "impact", gain=-6, which=(1, 3)),
   L("debris", "tail", gain=-14, lp=3000, len=0.8), SUB(gain=-10, len=0.4), duck=0.3)
ev("c.bounce", L("bodyfall", "impact", gain=-8, which=(3,)), L("cloth", "move", gain=-12))
# 吹き飛ばされて床に叩きつけられる（地響き＋砕けた石が降る）・床を削って滑る・止まったあとの土煙
ev("c.crash", L("land_heavy", "impact", gain=-1, which=(1, 3)), L("boom", "impact", gain=-9, which=(2,), len=0.9, lp=1600),
   L("bodyfall", "impact", gain=-6, which=(1,)), L("debris", "tail", gain=-8, len=1.4, lp=4000), SUB(gain=-5, len=0.6),
   duck=0.35)
ev("c.skid", L("debris", "tail", gain=-10, len=0.9, lp=2200), L("dash_wind", "move", gain=-10, which=(1,), lp=1800))
ev("c.rubble", L("debris", "tail", gain=-12, len=1.6, lp=3200), L("step_stone", "move", gain=-14, which=(2, 4)))

# ================================================================== 紺星（星・結晶・金属）
# 結晶の矢：振り → 発射のきらめき → 地面に刺さって割れる
ev("k.arrow.cast", L("whoosh_fast", "attack", gain=-6, pitch=3, which=(3, 5)), L("glass_ding", "attack", gain=-12, pitch=5, len=0.3),
   L("chime", "tail", gain=-20, which=(2,), len=0.6, pitch=4))
ev("k.arrow.land", L("ice_crack", "impact", gain=-5, which=(2, 3)), L("glass_shatter", "tail", gain=-14, lp=9000, len=0.6),
   L("debris", "tail", gain=-18, which=(2,), len=0.6), duck=0.15)
# 六角の障壁：張る（金属の鉢＋ガラス）、受ける（硬い衝突＋振動）、割られる（ガラスの崩れ＋低音）
ev("k.barrier.up", L("metal_ring", "magic", gain=-10, which=(2,), pitch=5), L("glass_ding", "magic", gain=-12, which=(1,), pitch=3),
   L("chime", "tail", gain=-18, which=(2,), len=1.0))
ev("k.guard", L("block", "impact", gain=-3, which=(1, 2)), L("metal_ring", "impact", gain=-7, which=(4, 2)),
   L("glass_ding", "tail", gain=-12, pitch=-2, len=0.5), SUB(gain=-14, len=0.25), duck=0.25)
ev("k.barrier.break", L("glass_shatter", "impact", gain=0, which=(1, 2)), L("ice_crack", "impact", gain=-4, which=(1,)),
   L("boom", "impact", gain=-6, which=(2,), len=1.2, lp=2000), SUB(gain=-6), L("debris", "tail", gain=-14, which=(3,), len=1.0), duck=0.5)
# 踏み込みと掌打（体術）
ev("k.dash", L("dash_wind", "move", gain=0, which=(1,)), L("cloth", "move", gain=-6), L("glass_ding", "tail", gain=-20, pitch=7, len=0.2),
   L("step_stone", "move", gain=-4, which=(4,)))
ev("k.palm.hit", L("punch", "impact", gain=0, which=(1, 5)), L("hit_heavy", "impact", gain=-6, which=(2, 4)),
   L("glass_ding", "tail", gain=-12, pitch=-3, len=0.5), SUB(gain=-8), duck=0.45)
ev("k.kick.hit", L("hit_heavy", "impact", gain=0, which=(2,)), L("punch", "impact", gain=-3, which=(1, 3)),
   L("ice_crack", "impact", gain=-10, which=(1,)), SUB(gain=-5, len=0.6), L("debris", "tail", gain=-16, len=0.6), duck=0.55)
# 斬撃（魔力の刃）：鋭い風切り＋金属の鳴り → 命中は重い衝突＋氷の割れ＋刃の鳴り
ev("k.slash.swing", L("whoosh_fast", "move", gain=-3, which=(2, 3), pitch=2), L("metal_ring", "attack", gain=-15, which=(2,), pitch=7, len=0.25),
   L("glass_ding", "tail", gain=-18, pitch=6, len=0.25))
ev("k.slash.hit", L("hit_heavy", "impact", gain=-2, which=(2,)), L("ice_crack", "impact", gain=-6, which=(1, 3)),
   L("metal_ring", "impact", gain=-11, which=(4,), pitch=4, len=0.35), L("punch", "impact", gain=-7, which=(1,)), SUB(gain=-8, len=0.35),
   duck=0.45)
ev("k.slash.heavy", L("whoosh_heavy", "move", gain=-1), L("magic_spell", "magic", gain=-8, len=0.6, pitch=-2),
   L("glass_shatter", "attack", gain=-10, len=0.5), L("boom", "impact", gain=-10, which=(2,), len=0.8, lp=2200), duck=0.3)
ev("k.wave.hit", L("boom", "impact", gain=-3, which=(2,), len=1.0), L("ice_crack", "impact", gain=-4, which=(1, 2)),
   L("debris", "tail", gain=-12, len=0.8), SUB(gain=-6, len=0.5), duck=0.45)
# 魔法陣：発動の共鳴（鉢）→ 展開のきらめき → 完成の解放
ev("k.spikes", L("ice_crack", "impact", gain=0, which=(1, 2)), L("glass_shatter", "impact", gain=-5, which=(3,)),
   L("boom", "impact", gain=-8, which=(2,), len=0.8, lp=1800), L("debris", "tail", gain=-12, which=(1, 3), len=1.0), SUB(gain=-8), duck=0.5)
ev("k.shardrain.cast", L("whoosh_fast", "attack", gain=-8, pitch=4), L("glass_ding", "attack", gain=-12, pitch=8, len=0.25))
ev("k.shard.hit", L("ice_crack", "impact", gain=-3, which=(1, 3)), L("punch", "impact", gain=-6, which=(3,)),
   L("glass_shatter", "tail", gain=-14, len=0.5), duck=0.3)
# 蒼耀の奔流（光線の 4 段階）：充填 → 発射の衝撃 → 持続 → 着弾
ev("k.beam.fire", L("boom", "impact", gain=-2, which=(2,), len=1.4), L("glass_shatter", "attack", gain=-6, which=(1,), len=0.8),
   L("laser_shot", "attack", gain=-5, which=(2,), pitch=-4), L("metal_ring", "tail", gain=-12, which=(2,), pitch=-5), SUB(gain=-4, len=0.7),
   duck=0.5)
ev("k.beam.loop", L("beam_loop", "magic", gain=-3, which=(1,), sustain=True, release=0.3, pitch_var=0, offset=0.4),
   L("chime", "magic", gain=-16, which=(2,), sustain=True, release=0.5, pitch=2, hp=2000))
# 必殺の決着での結晶の崩壊（星が砕ける）

# ================================================================== 影環ルミナ（黄緑の魔力・圧縮・毒）
# 魔法陣：不気味な低い唸り＋滑るような展開音＋泡
# 光線の 4 段階：充填（押し縮められる粘り）→ 発射（詰まったエネルギーの破裂）→ 持続 → 着弾（焼ける泡・気化）
ev("r.chain.pass", L("laser_shot", "attack", gain=-6, which=(1, 4), pitch=2), L("magic_spell", "attack", gain=-14, which=(2,), len=0.3, pitch=4))
ev("r.chain.break", L("glass_shatter", "impact", gain=-1, which=(1, 2)), L("boom", "impact", gain=-4, which=(2,), len=1.0),
   L("acid_sizzle", "tail", gain=-6, which=(2,)), L("bubbles", "tail", gain=-12, which=(1,), len=1.0, pitch=-4), SUB(gain=-5), duck=0.55)
# 環状展開：6 つの陣（厚み）→ 収束の大きな着弾
ev("r.ring.open", L("drone_low", "magic", gain=0, which=(2,), len=1.2, offset=3.0, fade_out=0.4),
   L("magic_spell", "magic", gain=-6, which=(1, 4)), L("chime", "magic", gain=-14, which=(3,), pitch=-6),
   L("bubbles", "tail", gain=-14, which=(3,), len=0.8, pitch=-6))
ev("r.ring.hit", L("boom", "impact", gain=0, which=(2,), len=1.5), L("explosion", "impact", gain=-6, which=(1,)),
   L("acid_sizzle", "tail", gain=-4, which=(2,)), L("gas_hiss", "tail", gain=-10, which=(2,), len=1.0, lp=4000),
   L("bubbles", "tail", gain=-10, which=(1,), len=1.4, pitch=-5), SUB(gain=-3, len=0.8, decay=0.4), duck=0.65, duck_len=0.45)
# 風の足さばき・転移・幻の消散と出現
ev("r.windstep", L("dash_wind", "move", gain=0, which=(1, 2)), L("cloth", "move", gain=-8), L("gas_hiss", "move", gain=-18, which=(3,), len=0.3))
ev("r.vanish", L("gas_hiss", "tail", gain=-4, which=(1, 3), len=0.9), L("dash_wind", "move", gain=-4, which=(3,), len=1.0),
   L("bubbles", "tail", gain=-12, which=(1,), len=0.8, pitch=3), L("chime", "tail", gain=-16, which=(2,), len=1.0, pitch=-5))
ev("r.appear", L("riser", "magic", gain=-6, which=(3,), offset=1.4, len=1.4), L("gas_hiss", "magic", gain=-12, which=(3,), reverse=True, len=0.6),
   L("slime", "magic", gain=-12, which=(1,), reverse=True, pitch=-4), L("drone_low", "magic", gain=-8, which=(2,), len=0.8, offset=5.0))
ev("r.clone", L("gas_hiss", "magic", gain=-10, which=(3,), reverse=True, len=0.5), L("magic_spell", "magic", gain=-10, which=(1,), len=0.8, pitch=-4))
ev("r.guard", L("block", "impact", gain=-4, which=(1,)), L("dash_wind", "move", gain=-8, which=(1,)),
   L("ice_crack", "tail", gain=-14, which=(3,), len=0.3), duck=0.2)
# 必殺「万環レーザー」：溜め → 急激な増幅 → 解放 → 持続 → 降り注ぐ光線 → 大きな衝撃と余韻
# 光線どうしのぶつかり合い（必殺の押し合い）

# ================================================================== 被弾（共通の重さの基準＋属性の色）
ev("hit.crystal", L("punch", "impact", gain=0, which=(1, 5)), L("hit_heavy", "impact", gain=-5, which=(2,)),
   L("ice_crack", "impact", gain=-6, which=(1, 2)), L("glass_shatter", "tail", gain=-14, len=0.6), SUB(gain=-6), duck=0.55)
ev("hit.light", L("punch", "impact", gain=-2, which=(3, 5)), L("cloth", "move", gain=-12), SUB(gain=-14, len=0.25), duck=0.3)
ev("illusion.pierce", L("boom", "impact", gain=-8, which=(2,), len=0.6, lp=1500), L("glass_ding", "tail", gain=-12, pitch=-5, len=0.8))

# ================================================================== 光線の 5 段階（ルミナ）
# 発射前：エネルギーが集まる低い振動（溜めの長さに合わせて伸びる）→ 発射の瞬間：鋭い空気の破裂
# → 飛翔中：高密度のエネルギーが流れる持続音 → 命中：爆発＋重い衝撃 → 消失：散っていくエネルギーの残響
ev("r.laser.charge", L("drone_low", "magic", gain=-2, which=(2,), offset=2.0, sustain=True, release=0.03, lp=600, fade_in=0.04),
   L("charge", "magic", gain=-10, which=(3,), len=0.4, pitch=-7, lp=3000),
   L("slime", "magic", gain=-12, pitch=-8, which=(1,), len=0.4),
   SUB(bus="magic", gain=-10, len=0.3, sub=(55, 45), decay=0.3))
ev("r.laser.fire", L("boom", "attack", gain=-4, which=(4,), hp=1800, len=0.10),            # 空気が裂ける鋭い破裂
   L("laser_shot", "attack", gain=-4, which=(2, 4), pitch=-1),
   L("gas_hiss", "attack", gain=-10, which=(1,), len=0.14, hp=3000),
   SUB(bus="attack", gain=-9, len=0.22, sub=(150, 55)), duck=0.25)
ev("r.laser.travel", L("beam_loop", "magic", gain=-8, which=(3,), sustain=True, release=0.10, pitch=3, pitch_var=0),
   L("beam_loop", "magic", gain=-16, which=(1,), sustain=True, release=0.10, hp=1500, offset=0.8),
   L("gas_hiss", "magic", gain=-18, which=(1,), sustain=True, release=0.10, hp=3000))
ev("r.laser.impact", L("explosion", "impact", gain=-5, which=(1,), len=0.8),                # 爆発
   L("boom", "impact", gain=-6, which=(2,), len=0.7, lp=1600),                            # 重い衝撃
   L("punch", "impact", gain=-3, which=(5, 1)),
   L("acid_sizzle", "tail", gain=-8, which=(1, 2), len=0.8), L("slime", "impact", gain=-12, which=(1,)),
   SUB(gain=-5, len=0.45, decay=0.3), duck=0.45)
ev("r.laser.block", L("block", "impact", gain=-3, which=(1, 2)), L("explosion", "impact", gain=-12, which=(1,), len=0.5),
   L("metal_ring", "impact", gain=-10, which=(4,)), L("acid_sizzle", "tail", gain=-12, which=(1,), len=0.5),
   SUB(gain=-10, len=0.3), duck=0.3)
ev("r.laser.fade", L("chime", "tail", gain=-16, which=(2,), pitch=-7, lp=5000, len=1.2, send=0.7),
   L("gas_hiss", "tail", gain=-16, which=(1,), len=0.7, hp=1200, fade_in=0.05),
   L("bowl", "tail", gain=-20, which=(2,), pitch=-12, len=1.0, send=0.8))
# 紺星の光線も同じ段階：溜めに低い振動、消えるときに澄んだ残響
ev("k.beam.charge", L("drone_low", "magic", gain=-4, which=(1,), offset=6.0, sustain=True, release=0.05, lp=500, fade_in=0.1),
   L("charge", "magic", gain=-6, which=(3,)), L("riser", "magic", gain=-10, which=(3,), len=1.4),
   L("bowl", "magic", gain=-10, which=(1,), len=1.6, pitch=-3), L("chime", "tail", gain=-16, which=(1,), len=1.5))
ev("k.beam.fade", L("chime", "tail", gain=-12, which=(2,), len=1.4, send=0.7), L("glass_ding", "tail", gain=-16, which=(1,), pitch=-5, len=1.0),
   L("bowl", "tail", gain=-18, which=(2,), pitch=-5, len=1.2, send=0.8))

# ================================================================== 魔法陣の 4 段階（出現 → 回転 → 完成 → 発動）
# 強さ s ＝ 陣の大きさ × 数の厚み（1.0 が普通の陣 1 つ）。厚いほど層が増え（min_s）、低音と残響が足される
ev("r.circle.appear", L("magic_spell", "magic", gain=-8, which=(4,), pitch=-3, len=0.6),
   L("drone_low", "magic", gain=-10, which=(2,), offset=1.0, len=0.5, fade_in=0.05, fade_out=0.3),
   L("bubbles", "tail", gain=-18, which=(3,), len=0.5, pitch=-5, min_s=1.2))
ev("r.circle.spin", L("drone_low", "magic", gain=-9, which=(2,), offset=3.0, sustain=True, release=0.15, lp=900),
   L("beam_loop", "magic", gain=-20, which=(2,), sustain=True, release=0.15, hp=900, pitch=-7, min_s=1.3),
   L("drone_low", "magic", gain=-12, which=(1,), offset=8.0, sustain=True, release=0.2, lp=200, min_s=1.6))
ev("r.circle.complete", L("glass_ding", "magic", gain=-14, which=(1,), pitch=-8, lp=5000, len=0.5),
   L("metal_ring", "magic", gain=-16, which=(2,), pitch=-9, len=0.6), SUB(bus="magic", gain=-16, len=0.2, min_s=1.2))
ev("r.circle.fire", L("boom", "attack", gain=-10, which=(4,), hp=600, len=0.2),
   L("magic_spell", "magic", gain=-10, which=(1,), len=0.6), L("gas_hiss", "magic", gain=-16, which=(1,), len=0.25, hp=2000),
   L("explosion", "impact", gain=-14, which=(1,), lp=1200, len=0.6, min_s=1.4))
ev("k.circle.appear", L("chime", "magic", gain=-10, which=(2,), len=0.8), L("glass_ding", "magic", gain=-16, which=(4,), pitch=5),
   L("bowl", "magic", gain=-8, which=(1,), len=1.2, min_s=1.2))
ev("k.circle.spin", L("bowl", "magic", gain=-12, which=(2,), sustain=True, release=0.3, lp=6000, offset=0.5),
   L("chime", "magic", gain=-20, which=(2,), sustain=True, release=0.3, hp=2500),
   L("drone_low", "magic", gain=-14, which=(1,), offset=4.0, sustain=True, release=0.3, lp=300, min_s=1.2))
ev("k.circle.complete", L("glass_ding", "magic", gain=-9, which=(1,), len=0.8), L("metal_ring", "magic", gain=-12, which=(2,), pitch=3, len=0.8),
   SUB(bus="magic", gain=-16, len=0.2, min_s=1.2))
ev("k.circle.fire", L("metal_ring", "attack", gain=-8, which=(4,)), L("boom", "attack", gain=-10, which=(4,), hp=800, len=0.2),
   L("chime", "magic", gain=-12, which=(3,), len=0.5), L("glass_shatter", "impact", gain=-14, which=(3,), len=0.6, min_s=1.4))

# ================================================================== 必殺（ult バス：低音・ホールの残響・左右の広がり・持続・衝撃の重なり）
# 通常技は impact／attack／magic バス（狭く短い残響）。必殺は同じ素材の種類でも ult バスに通し、
# 衝撃は 2〜3 発を数十 ms ずつずらして重ね、重低音（SUB）を長く、持続音を 2 層以上にする
ev("r.ult.charge", L("drone_low", "ult", gain=0, which=(1,), offset=12.0, sustain=True, release=0.2, fade_in=0.3),
   L("bubbles", "ult", gain=-10, which=(1, 3), pitch=-8, len=1.3), L("slime", "ult", gain=-10, which=(2,), pitch=-8, at=0.5),
   SUB(bus="ult", gain=-10, len=1.0, sub=(48, 40), decay=0.8))
ev("r.ult.riser", L("riser", "ult", gain=-2, which=(2,), offset=2.2, len=1.8), L("charge", "ult", gain=-6, which=(4,), len=1.2, pitch=-5),
   L("beam_loop", "ult", gain=-14, which=(2,), len=0.6, pitch=-5, fade_in=0.3))
ev("r.ult.fire", L("explosion", "ult", gain=-2, which=(3,), len=2.5), L("laser_shot", "ult", gain=-3, which=(2,), pitch=-6),
   L("boom", "ult", gain=-6, which=(2,), len=1.5, at=0.05), L("boom", "ult", gain=-8, which=(4,), hp=1200, len=0.15),
   L("explosion", "ult", gain=-10, which=(1,), at=0.12, lp=2000),
   L("gas_hiss", "ult", gain=-8, which=(2,), len=0.8), SUB(bus="ult", gain=-1, len=1.2, decay=0.7, sub=(80, 32)), duck=0.6, duck_len=0.4)
ev("r.ult.loop", L("beam_loop", "ult", gain=-3, which=(1,), sustain=True, release=0.4, pitch=-3, pitch_var=0, offset=0.6),
   L("beam_loop", "ult", gain=-12, which=(3,), sustain=True, release=0.3, pitch=-8, hp=600),
   L("bubbles", "ult", gain=-12, which=(1,), sustain=True, release=0.4, pitch=-6),
   L("drone_low", "ult", gain=-5, which=(2,), sustain=True, release=0.5, offset=1.0))
ev("k.ult.fire", L("boom", "ult", gain=-3, which=(2,), len=1.4), L("glass_shatter", "ult", gain=-6, which=(1,), len=0.8),
   L("laser_shot", "ult", gain=-6, which=(2,), pitch=-4), L("metal_ring", "ult", gain=-10, which=(2,), pitch=-5, at=0.06),
   SUB(bus="ult", gain=-4, len=0.9, sub=(70, 35)))
ev("k.ult.loop", L("beam_loop", "ult", gain=-5, which=(1,), sustain=True, release=0.3, pitch_var=0, offset=0.4),
   L("chime", "ult", gain=-16, which=(2,), sustain=True, release=0.5, pitch=2, hp=2000),
   L("bowl", "ult", gain=-14, which=(2,), sustain=True, release=0.5, pitch=-5))
ev("x.clash.loop", L("beam_loop", "ult", gain=-5, which=(1,), sustain=True, release=0.5, offset=1.5, pitch=2),
   L("drone_low", "ult", gain=-3, which=(1,), sustain=True, release=0.5, offset=13.0),
   L("acid_sizzle", "ult", gain=-14, which=(2,), sustain=True, release=0.4))
ev("x.clash.beat", L("boom", "ult", gain=-5, which=(1, 2), len=0.8), L("boom", "ult", gain=-10, which=(4,), at=0.04, hp=900, len=0.2),
   L("glass_shatter", "ult", gain=-14, len=0.4), L("acid_sizzle", "tail", gain=-12, which=(1,), len=0.4),
   SUB(bus="ult", gain=-6, len=0.5, decay=0.4), duck=0.3)
ev("r.rain", L("laser_shot", "ult", gain=-5, which=(1, 4), pitch=3), L("explosion", "ult", gain=-12, which=(1,), len=0.5, at=0.03),
   L("acid_sizzle", "tail", gain=-10, which=(1,), len=0.4), L("punch", "impact", gain=-8, which=(5,)),
   SUB(bus="ult", gain=-12, len=0.3), duck=0.2)
ev("r.final", L("explosion", "ult", gain=0, which=(2, 3)), L("boom", "ult", gain=-2, which=(2, 3), at=0.04),
   L("explosion", "ult", gain=-6, which=(1,), at=0.10), L("boom", "ult", gain=-8, which=(4,), hp=1500, len=0.15),
   L("glass_shatter", "ult", gain=-6, which=(1,)), L("acid_sizzle", "tail", gain=-4, which=(2,)),
   L("gas_hiss", "tail", gain=-8, which=(2,), len=1.5), L("bubbles", "tail", gain=-10, which=(1,), pitch=-6),
   L("debris", "tail", gain=-8, which=(3,)), SUB(bus="ult", gain=0, len=1.6, decay=0.8, sub=(80, 28)), duck=0.75, duck_len=1.2)
ev("k.star.shatter", L("glass_shatter", "ult", gain=-2, which=(1, 3)), L("chime", "ult", gain=-10, which=(1, 2)),
   L("ice_crack", "ult", gain=-6), L("glass_shatter", "ult", gain=-10, which=(2,), at=0.08))

# ================================================================== 鳴海しずく（s.）：音・振動
# 低（衝撃の芯）・中（鉢のような共鳴のうなり）・高（鋭い音波の掃引）の 3 帯域を合成で作り、技ごとに組み合わせる。
# 発生（cast）→ 命中（hit）→ 余韻（tail）を別の出来事として、別のタイミングで鳴らす。


def SY(kind, bus, **kw):
    d = dict(synth=kind, bus=bus, pitch_var=kw.pop("pitch_var", 0.3))
    d.update(kw)
    return d


for j, p in enumerate((0, 2, 4)):            # 響刃の発生（三連は 1 発ごとに音程が上がる）
    ev(f"s.cast{j + 1}" if j else "s.cast",
       SY("sonic", "attack", gain=-9, pitch=p, args=dict(d=0.2, f0=6200, f1=1500, decay=0.07)),
       SY("reso", "magic", gain=-17, pitch=p, args=dict(d=0.3, f=660, decay=0.1)),
       SY("thump", "attack", gain=-15, args=dict(d=0.25, f0=150, f1=70, decay=0.08)))
ev("s.hit", SY("thump", "impact", gain=-4, args=dict(d=0.45, f0=140, f1=44, decay=0.17)),
   SY("reso", "impact", gain=-13, args=dict(d=0.5, f=440, decay=0.16, beat=5.0)),
   SY("sonic", "impact", gain=-14, args=dict(d=0.12, f0=3800, f1=1800, decay=0.05)), duck=0.35)
ev("s.hit3", SY("thump", "impact", gain=-1, args=dict(d=0.8, f0=130, f1=34, decay=0.3)),
   SY("reso", "impact", gain=-10, args=dict(d=0.8, f=392, decay=0.25, beat=6.0)),
   SY("sonic", "impact", gain=-10, args=dict(d=0.2, f0=4500, f1=1400, decay=0.08, noise=0.6)),
   L("ice_crack", "impact", gain=-10, which=(1,)), L("boom", "impact", gain=-10, which=(2,), len=0.8, lp=1500), duck=0.5)
ev("s.tail", SY("reso", "tail", gain=-9, args=dict(d=1.4, f=523, decay=0.5, beat=4.0)))
ev("s.wall.up", SY("reso", "magic", gain=-9, args=dict(d=0.9, f=587, decay=0.35, attack=0.06, beat=6.0)),
   SY("sonic", "magic", gain=-18, args=dict(d=0.35, f0=7000, f1=3200, decay=0.15, noise=0.5)),
   SY("thump", "magic", gain=-16, args=dict(d=0.3, f0=110, f1=60, decay=0.12)))
ev("s.wall.hum", SY("reso", "magic", gain=-22, sustain=True, release=0.25, args=dict(d=1.0, f=294, decay=30.0, beat=7.0)))
ev("s.wall.block", SY("thump", "impact", gain=-6, args=dict(d=0.35, f0=150, f1=60, decay=0.12)),
   SY("sonic", "impact", gain=-11, args=dict(d=0.15, f0=4200, f1=2600, decay=0.06)),
   SY("reso", "tail", gain=-13, args=dict(d=0.6, f=698, decay=0.2, beat=8.0)), duck=0.3)
ev("s.wall.break", SY("thump", "impact", gain=-3, args=dict(d=0.6, f0=140, f1=40, decay=0.22)),
   SY("sonic", "impact", gain=-9, args=dict(d=0.3, f0=5000, f1=900, decay=0.12, noise=0.8)),
   SY("reso", "tail", gain=-12, args=dict(d=1.0, f=466, decay=0.35, beat=9.0)), duck=0.4)
# 無響：共鳴が逆再生で吸い込まれ、ぷつりと消える（出来事の瞬間で音が切れる）→ 戻るときに低い息
ev("s.mukyo.in", SY("reso", "magic", gain=-9, reverse=True, at=-0.5, fade_out=0.002, args=dict(d=0.5, f=523, decay=0.2)),
   SY("sonic", "magic", gain=-15, reverse=True, at=-0.35, fade_out=0.002, args=dict(d=0.35, f0=6000, f1=2000, decay=0.12)))
ev("s.mukyo.out", SY("thump", "impact", gain=-12, args=dict(d=0.4, f0=90, f1=45, decay=0.2, click=0.0)),
   SY("reso", "tail", gain=-17, args=dict(d=0.8, f=330, decay=0.3, attack=0.05)))
ev("s.ping", SY("sonic", "magic", gain=-10, args=dict(d=0.5, f0=2700, f1=2400, decay=0.18, trem=40.0, noise=0.05)),
   SY("reso", "tail", gain=-14, args=dict(d=0.9, f=880, decay=0.3)))
# 共鳴崩：地鳴りと共鳴が高まり → 亀裂（低＋高）→ 破片が浮くきらめき → 決め（低・中・高をすべて重ねる）→ 長い余韻
ev("s.col.rumble", SY("rumble", "ult", gain=-9, sustain=True, release=0.15, args=dict(d=1.0, f=42, trem=11.0)))
ev("s.col.rise", SY("reso", "magic", gain=-15, sustain=True, release=0.1, args=dict(d=1.0, f=330, decay=30.0, beat=3.0, attack=0.3)),
   SY("reso", "magic", gain=-19, sustain=True, release=0.1, at=0.45, args=dict(d=1.0, f=494, decay=30.0, beat=9.0, attack=0.2)))
ev("s.col.crack", SY("thump", "impact", gain=-4, args=dict(d=0.5, f0=120, f1=40, decay=0.2)),
   SY("sonic", "impact", gain=-9, args=dict(d=0.25, f0=4000, f1=1200, decay=0.1, noise=0.9)),
   L("ice_crack", "impact", gain=-7, which=(1, 2)), L("debris", "tail", gain=-13, len=0.8), duck=0.4)
ev("s.col.float", SY("sonic", "tail", gain=-17, args=dict(d=0.6, f0=9000, f1=6500, decay=0.3, trem=28.0, noise=0.2)))
ev("s.col.final", SY("thump", "ult", gain=-2, args=dict(d=1.2, f0=120, f1=30, decay=0.5)),
   SY("reso", "ult", gain=-7, args=dict(d=2.0, f=262, decay=0.8, beat=4.0)),
   SY("sonic", "ult", gain=-9, args=dict(d=0.35, f0=6000, f1=900, decay=0.14, noise=0.7)), duck=0.6, duck_len=0.5)
ev("s.col.tail", SY("reso", "tail", gain=-8, args=dict(d=2.4, f=392, decay=1.0, beat=3.0)),
   L("debris", "tail", gain=-11, which=(3,), at=0.25, len=1.2))

# ================================================================== 決着・対戦表示
ev("ko", L("boom", "impact", gain=-2, which=(2,)), L("bowl", "tail", gain=-6, which=(2,), len=3.0),
   L("metal_ring", "tail", gain=-10, which=(2,), pitch=-7), duck=0.4)
ev("ui.whoosh", L("whoosh_heavy", "ui", gain=-2), L("dash_wind", "ui", gain=-6, which=(1,)))
ev("ui.seam", L("boom", "ui", gain=-4, which=(2,), len=1.0), L("glass_shatter", "ui", gain=-10, which=(1,), len=0.6), SUB("ui", gain=-6))
ev("ui.name", L("punch", "ui", gain=-2, which=(1, 5)), L("whoosh_fast", "ui", gain=-8, at=-0.05), SUB("ui", gain=-10, len=0.3))
ev("ui.vs", L("explosion", "ui", gain=-2, which=(3,), len=2.0), L("metal_ring", "ui", gain=-8, which=(3,)), SUB("ui", gain=0, len=0.8), duck=0.4)
ev("ui.fight", L("metal_ring", "ui", gain=-6, which=(2,)), L("whoosh_heavy", "ui", gain=-6), L("boom", "ui", gain=-6, which=(4,)))
