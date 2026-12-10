// 全キャラ共通のエフェクトライブラリ（Battle VFX Pack Vol.1）。
//
// ・素材（vfx/battle_pack/*.svg）の形・パス・グラデーションの構成・CSS アニメーションは一切変えない。
//   1 回の発生ごとに原本の SVG を複製して、独立した層（<div class="bfx-layer">）として置く。
// ・層の位置・拡大率・回転・発光・透明度・明るさは CSS 変数（--x --y --sx --sy --r --o --glow --gc --b）で動かす。
// ・色は「パレット」で差し替える：原本の色を明るさで並べた段階（深い→光→本体→明るい→芯）に対応させて置き換えるので、
//   グラデーションの濃淡の関係はそのまま。形は変わらない。
// ・時刻は自前の時計で決める：素材の CSS アニメーションを止めて、層の開始からの経過時間を currentTime に入れる。
//   書き出し（render.js が onFrame(t) を呼ぶ）でも、ブラウザでの再生（requestAnimationFrame）でも同じ見え方になる。
//   開始前・終了後の層は表示しない（攻撃の出だし〜消えるまでだけ見える）。
//
// 使い方：
//   const st = BFX.Stage(document.getElementById("root"));
//   st.spawn({ m: "explosion", x: 300, y: 300, s: .3, pal: "lime" }, 0.0);   // 素材 1 枚
//   st.preset("k_hit", 300, 300, { pal: "konsei", s: 1.2 }, 0.0);            // 組み合わせ（BFX_PRESETS）
//   st.update(t);                                                             // 毎フレーム
const BFX = (() => {
  // 素材ごとの基準点（SVG の座標）と、原本のアニメーションの長さ（秒）。magic-circle は回り続ける（長さなし）
  const MAT = {
    slash: { anchor: [960, 540], life: 0.34 },
    laser: { anchor: [120, 540], life: 0.62 },          // 光線の根もと（+x へ伸びる）
    shockwave: { anchor: [960, 540], life: 0.55 },
    particles: { anchor: [960, 540], life: 0.70 },
    afterimage: { anchor: [960, 540], life: 0.28 },
    explosion: { anchor: [960, 540], life: 0.72 },
    "ground-burst": { anchor: [960, 920], life: 0.65 }, // 地面（噴き上がりの根もと）
    "magic-circle": { anchor: [400, 400], life: null, spin: 8.0 },
  };

  // パレット：深い → 光 → 本体 → 明るい → 芯（原本の色をこの 5 段に対応させる）
  const ORIG = ["#061b55", "#1a8fff", "#48d8ff", "#c8f8ff", "#ffffff"];
  const PALETTES = {
    orig: ORIG,                                                   // 原本（シアン）
    konsei: ["#0b1150", "#3550ff", "#7c95ff", "#dfe6ff", "#ffffff"], // 紺星：星・青い光・結晶
    lime: ["#2f5a08", "#7fd21a", "#c4f43c", "#f2ffb8", "#ffffff"],   // 影環ルミナ：毒・ライムの魔力
    toxic: ["#1d3a05", "#5fae12", "#a8e830", "#e4ffa0", "#f8fff0"],  // ルミナの濃い毒（煙・必殺の残り）
    white: ["#3a3a48", "#9a9ab0", "#d4d4e2", "#f2f2f8", "#ffffff"],  // 無属性（着地・叩きつけ・ぶつかり）
    ember: ["#4a0f02", "#e0400a", "#ff8a2a", "#ffe0a0", "#ffffff"],  // 炎（今後のキャラ用）
    violet: ["#25074a", "#8a2bff", "#c07bff", "#f0dcff", "#ffffff"], // 紫電（今後のキャラ用）
    aqua: ["#05324a", "#0fa3d6", "#5fe6ff", "#d6fbff", "#ffffff"],   // 凪：風と水（シアン・水色）
    poison: ["#2a0848", "#7a1fd0", "#b45cff", "#ead2ff", "#fbf4ff"], // 紫苑：毒と刀（紫）
  };

  // ---- 色の変換（原本の明るさの段階 → パレットの同じ段階）
  const hex2rgb = h => {
    h = h.replace("#", "");
    if (h.length === 3) h = h.split("").map(c => c + c).join("");
    return [0, 2, 4].map(i => parseInt(h.slice(i, i + 2), 16) / 255);
  };
  const lin = c => (c <= 0.04045 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4));
  const unlin = c => (c <= 0.0031308 ? c * 12.92 : 1.055 * Math.pow(c, 1 / 2.4) - 0.055);
  const lum = rgb => { const [r, g, b] = rgb.map(lin); return 0.2126 * r + 0.7152 * g + 0.0722 * b; };
  const ORIG_L = ORIG.map(h => lum(hex2rgb(h)));
  const toHex = rgb => "#" + rgb.map(c => Math.round(Math.max(0, Math.min(1, c)) * 255).toString(16).padStart(2, "0")).join("");
  const cache = {};
  function mapColor(hex, palName) {
    const pal = PALETTES[palName];
    if (!pal || palName === "orig") return hex;
    const key = palName + hex;
    if (cache[key]) return cache[key];
    const L = lum(hex2rgb(hex));
    let i = 0;
    while (i < ORIG_L.length - 2 && L > ORIG_L[i + 1]) i++;
    const u = Math.max(0, Math.min(1, (L - ORIG_L[i]) / (ORIG_L[i + 1] - ORIG_L[i] || 1)));
    const a = hex2rgb(pal[i]).map(lin), b = hex2rgb(pal[i + 1]).map(lin);
    return (cache[key] = toHex(a.map((v, k) => unlin(v + (b[k] - v) * u))));
  }

  // ---- CSS（層の変形・発光・透明度は CSS 変数で決める）
  const STYLE = `
.bfx-layer{position:absolute;left:0;top:0;width:0;height:0;overflow:visible;pointer-events:none;visibility:hidden;
  --x:0px;--y:0px;--r:0deg;--sx:1;--sy:1;--ax:0px;--ay:0px;--o:1;--glow:0px;--gc:transparent;--b:1;opacity:var(--o);}
.bfx-tf{position:absolute;left:0;top:0;transform-origin:0 0;
  transform:translate(var(--x),var(--y)) rotate(var(--r)) scale(var(--sx),var(--sy)) translate(var(--ax),var(--ay));}
.bfx-layer.fx{filter:drop-shadow(0 0 var(--glow) var(--gc)) brightness(var(--b));}
.bfx-layer.on{visibility:visible}
.bfx-tf>svg{display:block;overflow:visible}`;
  // 層の作り：外側 .bfx-layer（表示・透明度・発光のフィルター。画面の大きさのまま掛かる）
  //           └ 内側 .bfx-tf（位置・回転・拡大の transform）└ SVG
  function injectStyle() {
    if (document.getElementById("bfx-style")) return;
    const s = document.createElement("style");
    s.id = "bfx-style";
    s.textContent = STYLE;
    document.head.appendChild(s);
  }

  // ---- 原本の SVG を複製する（id は発生ごとに別名にして、ほかの層と混ざらないようにする。色はパレットで置き換え）
  let serial = 0;
  function cloneSVG(name, palName) {
    const src = BFX_SVG[name];
    if (!src) throw new Error("素材がありません: " + name);
    const doc = new DOMParser().parseFromString(src, "image/svg+xml");
    const svg = doc.documentElement;
    const pre = "b" + (++serial) + "_";
    const ids = [];
    svg.querySelectorAll("[id]").forEach(e => { ids.push(e.id); e.id = pre + e.id; });
    const fixRef = v => v.replace(/url\(#([^)]+)\)/g, (m, id) => (ids.includes(id) ? `url(#${pre}${id})` : m));
    svg.querySelectorAll("*").forEach(e => {
      for (const at of Array.from(e.attributes)) {
        if (at.value.includes("url(#")) e.setAttribute(at.name, fixRef(at.value));
        if (["fill", "stroke", "stop-color"].includes(at.name) && /^#[0-9a-f]{3,6}$/i.test(at.value))
          e.setAttribute(at.name, mapColor(at.value, palName));
      }
      if (e.tagName === "style") {
        let css = e.textContent;
        for (const id of ids) css = css.split("#" + id + "{").join("#" + pre + id + "{").split("#" + id + " ").join("#" + pre + id + " ");
        e.textContent = css;
      }
    });
    const [, , w, h] = svg.getAttribute("viewBox").split(/\s+/).map(Number);
    svg.setAttribute("width", w);
    svg.setAttribute("height", h);
    return document.importNode(svg, true);
  }

  // ---- 値：数値 / [[u, v], ...]（層の中の時刻 u=0..1 で直線補間）
  const val = (v, u) => {
    if (!Array.isArray(v)) return v;
    if (u <= v[0][0]) return v[0][1];
    for (let i = 1; i < v.length; i++)
      if (u <= v[i][0]) { const [a, va] = v[i - 1], [b, vb] = v[i]; return va + (vb - va) * (u - a) / (b - a || 1); }
    return v[v.length - 1][1];
  };

  function Stage(root) {
    injectStyle();
    const layers = [];
    // 1 枚の素材を置く。spec：m 素材, x y 位置(px), s 拡大率, sx sy 縦横別, r 回転(度), o 透明度, glow 発光(px),
    //   b 明るさ, pal パレット, start 開始(秒, t0 から), life 見せる長さ(秒。原本の長さを伸び縮み), flip 左右反転,
    //   fade 終わりのフェード(秒。magic-circle など), spin 回転の速さ(倍)
    function spawn(spec, t0 = 0) {
      const m = MAT[spec.m];
      if (!m) throw new Error("素材がありません: " + spec.m);
      const pal = spec.pal || "orig";
      const div = document.createElement("div");
      div.className = "bfx-layer bfx-" + spec.m;
      const tfd = document.createElement("div");
      tfd.className = "bfx-tf";
      div.appendChild(tfd);
      let draw = null;
      if (m.build) {                                   // 自作の部品：SVG を組み立てて、毎フレーム draw(u) で動かす
        const z = m.size, svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
        svg.setAttribute("viewBox", `${-z / 2} ${-z / 2} ${z} ${z}`);
        svg.setAttribute("width", z); svg.setAttribute("height", z);
        const ramp = PALETTES[pal === "orig" ? "konsei" : pal] || PALETTES.konsei;
        draw = m.build(svg, ramp, (spec.seed || 1) + (++serial));
        tfd.appendChild(svg);
      } else {
        tfd.appendChild(cloneSVG(spec.m, pal));
      }
      root.appendChild(div);
      div.style.setProperty("--ax", -m.anchor[0] + "px");
      div.style.setProperty("--ay", -m.anchor[1] + "px");
      const gc = mapColor("#36bfff", pal);
      const L = { spec, div, m, draw, t0: t0 + (spec.start || 0), life: spec.life || m.life || 1.0, gc };
      layers.push(L);
      return L;
    }
    // 組み合わせ（BFX_PRESETS）：中心 (x, y) に、各層を相対位置で置く。opt.s で全体の大きさ、opt.pal で色、opt.flip で向き
    function preset(name, x, y, opt = {}, t0 = 0) {
      const P = BFX_PRESETS[name];
      if (!P) throw new Error("組み合わせがありません: " + name);
      const k = opt.s || 1, fl = opt.flip ? -1 : 1;
      return P.layers.map(l => spawn(Object.assign({}, l, {
        x: x + fl * (l.x || 0) * k, y: y + (l.y || 0) * k, s: (l.s || 1) * k,
        r: fl * (l.r || 0), flip: (l.flip ? !opt.flip : !!opt.flip),
        pal: l.pal || opt.pal || "orig",
        start: (l.start || 0) * (opt.time || 1), life: l.life ? l.life * (opt.time || 1) : undefined,
      }), t0));
    }
    // 時刻を進める。終わった層は DOM から外す（autoRemove=false のときは残す：静止画の一覧など、時刻を戻す使い方用）
    function update(t, autoRemove = true) {
      for (let i = layers.length - 1; i >= 0; i--) {
        const L = layers[i];
        const { spec, div, m } = L;
        const dt = t - L.t0, u = dt / L.life;
        const on = dt >= 0 && u <= 1;
        if (autoRemove && u > 1) { div.remove(); layers.splice(i, 1); continue; }
        div.classList.toggle("on", on);
        if (!on) continue;
        if (L.draw) L.draw(u, dt);
        else {
          // 素材自身の CSS アニメーション：経過時間に合わせて止めた位置に置く
          const speed = m.life ? m.life / L.life : (spec.spin || 1);
          for (const a of div.querySelector("svg").getAnimations({ subtree: true })) {
            a.pause();
            a.currentTime = dt * 1000 * speed;
          }
        }
        const s = val(spec.s ?? 1, u), fl = spec.flip ? -1 : 1;
        div.style.setProperty("--x", val(spec.x ?? 0, u) + "px");
        div.style.setProperty("--y", val(spec.y ?? 0, u) + "px");
        div.style.setProperty("--sx", fl * s * val(spec.sx ?? 1, u));
        div.style.setProperty("--sy", s * val(spec.sy ?? 1, u));
        div.style.setProperty("--r", val(spec.r ?? 0, u) + "deg");
        let o = val(spec.o ?? 1, u);
        if (spec.fadein) o *= Math.min(1, dt / spec.fadein);
        if (spec.fade) o *= Math.min(1, (L.life - dt) / spec.fade);
        div.style.setProperty("--o", Math.max(0, o));
        // 発光・明るさは使う層だけフィルターを掛ける（使わない層は transform と opacity だけ）
        const gl = val(spec.glow ?? 0, u), br = val(spec.b ?? 1, u);
        const need = gl > 0 || br !== 1;
        div.classList.toggle("fx", need);
        if (need) {
          div.style.setProperty("--glow", gl + "px");
          div.style.setProperty("--gc", L.gc);
          div.style.setProperty("--b", br);
        }
      }
    }
    // 終わった層を外す（ブラウザで繰り返し再生するとき用。書き出しでは使わなくてよい）
    function sweep(t) {
      for (let i = layers.length - 1; i >= 0; i--)
        if (t - layers[i].t0 > layers[i].life + 0.05) { layers[i].div.remove(); layers.splice(i, 1); }
    }
    function clear() { layers.forEach(L => L.div.remove()); layers.length = 0; }
    return { spawn, preset, update, sweep, clear, layers };
  }

  // 自作の部品を素材として登録する：{ life 秒, size 枠の大きさ px, build(svg, パレット, 種) → draw(u, 経過秒) }
  function register(name, def) { MAT[name] = Object.assign({ anchor: [def.size / 2, def.size / 2] }, def); }
  return { Stage, MAT, PALETTES, mapColor, register };
})();
