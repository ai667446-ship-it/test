// Battle VFX Pack の動作確認：node bfx_check.js [出力フォルダ]
//  1) 素材ごとに：原本と形（パス・図形の属性）が同じか／CSS アニメーションが動くか／id が他の層と衝突しないか
//     ／時刻を進めると見え方が変わるか（表示 → 消去）／パレットで色だけが変わるか
//  2) 時刻ごとの静止画の一覧（bfx_preview.html?sheet=1）を PNG に書き出す
const { chromium } = require("playwright");
const path = require("path");
const fs = require("fs");
(async () => {
  const out = process.argv[2] || "out/bfx_check";
  fs.mkdirSync(out, { recursive: true });
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1600, height: 900 } });
  const errors = [];
  page.on("pageerror", e => errors.push(String(e)));
  page.on("console", m => { if (m.type() === "error") errors.push(m.text()); });
  await page.goto("file://" + path.resolve("bfx.html") + "?p=slash&pal=orig");
  await page.waitForFunction(() => window.VFX_READY === true);
  const report = await page.evaluate(() => {
    const SHAPE = ["d", "cx", "cy", "r", "rx", "ry", "x1", "x2", "y1", "y2", "offset", "stroke-width", "stroke-dasharray",
      "opacity", "stop-opacity", "stdDeviation", "viewBox", "class", "style", "transform"];
    const res = {};
    document.getElementById("root").innerHTML = "";
    const root = document.getElementById("root");
    const st = BFX.Stage(root);
    for (const m of Object.keys(BFX_SVG)) {
      const orig = new DOMParser().parseFromString(BFX_SVG[m], "image/svg+xml").documentElement;
      const r = {};
      for (const pal of ["orig", "lime"]) {
        const L1 = st.spawn({ m, x: 400, y: 300, s: 0.3, pal }, 0);
        const L2 = st.spawn({ m, x: 400, y: 300, s: 0.3, pal }, 0);   // 同じ素材を 2 つ同時に（衝突の確認）
        const svg = L1.div.querySelector("svg");
        const a = Array.from(orig.querySelectorAll("*")), b = Array.from(svg.querySelectorAll("*"));
        let shapeDiff = 0, colorChanged = 0, colorCount = 0;
        if (a.length !== b.length) shapeDiff += 1000;
        a.forEach((e, i) => {
          const f = b[i]; if (!f || f.tagName !== e.tagName) { shapeDiff++; return; }
          for (const k of SHAPE) if (e.getAttribute(k) !== f.getAttribute(k)) shapeDiff++;
          for (const k of ["fill", "stroke", "stop-color"]) if (e.hasAttribute(k)) {
            const norm = v => v.toLowerCase().replace(/url\(#b\d+_/, "url(#");
            colorCount++; if (norm(e.getAttribute(k)) !== norm(f.getAttribute(k))) colorChanged++;
          }
        });
        const ids1 = Array.from(L1.div.querySelectorAll("[id]")).map(e => e.id);
        const ids2 = new Set(Array.from(L2.div.querySelectorAll("[id]")).map(e => e.id));
        const clash = ids1.filter(i => ids2.has(i)).length;
        // 時刻を進める：開始前は非表示、途中は表示、終了後は非表示。アニメーションの数と、途中の変形が動くか
        st.update(-0.1); const before = getComputedStyle(L1.div).visibility;
        st.update(0.05); const anims = L1.div.querySelector("svg").getAnimations({ subtree: true }).length;
        const tr1 = Array.from(svg.querySelectorAll("*")).map(e => getComputedStyle(e).transform + getComputedStyle(e).opacity).join();
        st.update(L1.life * 0.6); const mid = getComputedStyle(L1.div).visibility;
        const tr2 = Array.from(svg.querySelectorAll("*")).map(e => getComputedStyle(e).transform + getComputedStyle(e).opacity).join();
        st.update(L1.life + 0.1); const after = L1.div.isConnected ? getComputedStyle(L1.div).visibility : "removed";
        r[pal] = { shapeDiff, colorCount, colorChanged, idClash: clash, anims, moves: tr1 !== tr2, before, mid, after };
        st.clear();
      }
      res[m] = r;
    }
    return res;
  });
  // 自作の部品：組み立てられる・時刻で形が変わる・終わったら外れる・何度出しても DOM が残らない
  const comp = await page.evaluate(() => {
    const root = document.getElementById("root"), st = BFX.Stage(root), res = {};
    for (const m of ["glint", "thrust", "toxic_mist", "ice_burst", "impact", "converge", "ignite", "afterglow", "arc_energy"]) {
      const before = root.querySelectorAll("*").length;
      for (let k = 0; k < 5; k++) st.spawn({ m, x: 300, y: 300, s: 0.5, pal: k % 2 ? "lime" : "konsei" }, 0);
      const life = BFX.MAT[m].life;
      st.update(life * 0.15); const a = root.innerHTML.length;
      const snap1 = Array.from(root.querySelectorAll("[transform]")).map(e => e.getAttribute("transform")).join();
      st.update(life * 0.6);
      const snap2 = Array.from(root.querySelectorAll("[transform]")).map(e => e.getAttribute("transform")).join();
      const filters = root.querySelectorAll("filter").length / 5, nodes = root.querySelectorAll(".bfx-layer *").length / 5;
      st.update(life + 0.2);
      res[m] = { moves: snap1 !== snap2, left: root.querySelectorAll("*").length - before, filters, nodes, built: a > 0 };
    }
    return res;
  });
  for (const [m, r] of Object.entries(comp)) {
    const good = r.built && r.moves && r.left === 0 && r.filters <= 2;
    if (!good) errors.push("部品 " + m);
    console.log(`${good ? "OK " : "NG "} ${m.padEnd(13)} 動く=${r.moves} 終了後に残った要素=${r.left} フィルター=${r.filters}/個 要素数=${r.nodes}/個`);
  }
  fs.writeFileSync(path.join(out, "report.json"), JSON.stringify({ report, errors }, null, 1));
  let ok = true;
  for (const [m, r] of Object.entries(report)) {
    const o = r.orig, l = r.lime;
    const good = o.shapeDiff === 0 && l.shapeDiff === 0 && o.colorChanged === 0 && l.colorChanged > 0 && o.idClash === 0 &&
      o.anims > 0 && o.moves && o.before === "hidden" && o.mid === "visible" && ["hidden", "removed"].includes(o.after);
    ok = ok && good;
    console.log(`${good ? "OK " : "NG "} ${m.padEnd(13)} 形の差=${o.shapeDiff}/${l.shapeDiff} 色(原本で変化=${o.colorChanged}, lime で変化=${l.colorChanged}/${l.colorCount}) ` +
      `id衝突=${o.idClash} アニメ=${o.anims} 動く=${o.moves} 表示(前/中/後)=${o.before}/${o.mid}/${o.after}`);
  }
  console.log(errors.length ? "エラー: " + errors.join(" | ") : "ページのエラー: なし");
  // 静止画の一覧
  const p2 = await browser.newPage({ viewport: { width: 1560, height: 600 }, deviceScaleFactor: 1 });
  p2.on("pageerror", e => console.log("sheet error", String(e)));
  await p2.goto("file://" + path.resolve("bfx_preview.html") + "?sheet=1");
  await p2.waitForFunction(() => window.VFX_READY === true);
  await p2.screenshot({ path: path.join(out, "sheet.png"), fullPage: true });
  await browser.close();
  console.log(ok && !errors.length ? "全素材・部品 OK" : "要確認あり", "→", out);
})();
