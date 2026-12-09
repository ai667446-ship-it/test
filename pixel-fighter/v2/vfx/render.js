// エフェクトの HTML を開き、CSS アニメーションの時刻を 1 フレームずつ進めて透過 PNG の連番に書き出す。
//   node render.js <effect.html> <出力フォルダ> <秒数> [fps=60] [幅] [高さ]
const { chromium } = require("playwright");
const path = require("path");
const fs = require("fs");
(async () => {
  const [file, outDir, secs, fps = 60, W, H] = process.argv.slice(2);
  fs.mkdirSync(outDir, { recursive: true });
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: +(W || 1200), height: +(H || 600) }, deviceScaleFactor: 1 });
  await page.goto("file://" + path.resolve(file));
  await page.waitForFunction(() => window.VFX_READY === true);
  const n = Math.round(+secs * +fps);
  for (let i = 0; i < n; i++) {
    const t = (i * 1000) / +fps;
    await page.evaluate(t => {
      for (const a of document.getAnimations()) { a.pause(); a.currentTime = t; }
      if (window.onFrame) window.onFrame(t / 1000);
    }, t);
    await page.screenshot({ path: path.join(outDir, String(i).padStart(4, "0") + ".png"), omitBackground: true });
  }
  await browser.close();
  console.log(`${n} frames -> ${outDir}`);
})();
