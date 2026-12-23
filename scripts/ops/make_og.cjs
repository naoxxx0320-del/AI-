// 記事ごとのSNS共有用画像（OGP画像、1200×630）を作る。
// 使い方：node scripts/ops/make_og.cjs        … 画像がない記事だけ作る
//         node scripts/ops/make_og.cjs --all  … すべて作り直す
//         node scripts/ops/make_og.cjs --home … サイト全体の画像（og-image.png）も作り直す
// 記事の見出し（Article の headline）とカテゴリ（articleSection）を src/pages/blog/*.astro から読み、
// public/assets/og/<記事のファイル名>.jpg に書き出す。記事側の og.image と Article.image の設定は別に行う。
const fs = require('fs');
const path = require('path');
const { chromium } = require('playwright');

const ROOT = path.resolve(__dirname, '../..');
const SRC = path.join(ROOT, 'src/pages/blog');
const OUT = path.join(ROOT, 'public/assets/og');
const all = process.argv.includes('--all');

function readArticle(file) {
  const s = fs.readFileSync(file, 'utf8');
  const m = s.match(/"jsonld": \[\n {4}("(?:[^"\\]|\\.)*")\n {2}\]/);
  if (!m) return null;
  const graph = JSON.parse(JSON.parse(m[1]))['@graph'] || [];
  const art = graph.find((n) => n['@type'] === 'Article');
  return art ? { title: art.headline, cat: art.articleSection } : null;
}

const esc = (s) => s.replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);

const b64 = (f, type) => `data:${type};base64,${fs.readFileSync(path.join(ROOT, f)).toString('base64')}`;
const FOOT = '<div class="foot"><div class="name">すみだAI教室</div><div class="op">運営：AIプロジェクトチーム</div></div>';
// 見た目はサイトと同じ「土俵」。教室名とトップの題は筆の書体、記事の題は読みやすいゴシック
const page = (body) => `<!doctype html><html lang="ja"><head><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Noto+Sans+JP:wght@700;900&display=block" rel="stylesheet">
<style>
@font-face{font-family:Sumoji;src:url(${b64('public/assets/fonts/sumo.woff2', 'font/woff2')}) format("woff2")}
*{margin:0;box-sizing:border-box}
body{width:1200px;height:630px;overflow:hidden;position:relative;background:#C79C66;color:#1D130C;font-family:'Noto Sans JP',sans-serif;font-weight:700}
.ring{position:absolute;width:1400px;height:1400px;top:-385px}
.maku{position:absolute;left:0;top:0;right:0;height:26px;background:#46256A}
.in{position:absolute;inset:70px 70px 48px;display:flex;flex-direction:column;align-items:flex-start}
.pill{font-size:28px;color:#fff;background:#46256A;border-radius:6px;padding:6px 24px}
h1{font-weight:900;margin-top:28px;line-height:1.38;max-width:840px;word-break:auto-phrase;text-wrap:balance;line-break:strict}
.sub{margin-top:12px;font-size:38px;color:#7E1A0B}
.foot{margin-top:auto;display:flex;align-items:baseline;gap:22px}
.fd,.name{font-family:Sumoji;font-weight:400;-webkit-text-stroke:.026em}.name{font-size:52px;line-height:1.1}
.op{font-size:22px}
.home{text-align:center;align-items:center;justify-content:center}.home h1{max-width:none;font-size:150px;line-height:1.15;margin:0;white-space:nowrap}.home p{font-size:36px;margin-top:22px}.home .name{font-size:58px;margin-bottom:12px}
</style></head><body>${body}<div class="maku"></div></body></html>`;
const ringImg = (left) => `<img class="ring" style="left:${left}px" src="${b64('public/assets/art/dohyo.svg', 'image/svg+xml')}" alt="">`;
// サイト全体の画像（og-image.png）
const homeHtml = () => page(`${ringImg(-100)}<div class="in home"><div class="name">すみだAI教室</div><h1 class="fd">AIと、ひと稽古。</h1><p>墨田区発・シニアのためのAI・スマホ教室</p></div>`);

function html({ title, cat }) {
  // 【】の部分は2行目に回して小さく出す
  const m = title.match(/^(.*?)(【.*】)?$/);
  const main = m[1];
  const sub = m[2] || '';
  const size = main.length <= 14 ? 76 : main.length <= 22 ? 66 : 56;
  return page(`${ringImg(815)}
<div class="in"><span class="pill">${esc(cat)}</span>
<h1 style="font-size:${size}px">${esc(main)}</h1>${sub ? `<p class="sub">${esc(sub)}</p>` : ''}${FOOT}</div>`);
}

(async () => {
  fs.mkdirSync(OUT, { recursive: true });
  const files = fs.readdirSync(SRC).filter((f) => f.endsWith('.astro') && f !== 'index.astro');
  const browser = await chromium.launch();
  const tab = await browser.newPage({ viewport: { width: 1200, height: 630 }, reducedMotion: 'reduce' });
  let made = 0;
  if (process.argv.includes('--home')) {
    await tab.setContent(homeHtml(), { waitUntil: 'networkidle' });
    await tab.evaluate(() => document.fonts.ready);
    await tab.screenshot({ path: path.join(ROOT, 'public/assets/og-image.png') });
    console.log('作成: public/assets/og-image.png');
  }
  for (const f of files) {
    const slug = f.replace(/\.astro$/, '');
    const out = path.join(OUT, `${slug}.jpg`);
    if (!all && fs.existsSync(out)) continue;
    const a = readArticle(path.join(SRC, f));
    if (!a) continue;
    await tab.setContent(html(a), { waitUntil: 'networkidle' });
    await tab.evaluate(() => document.fonts.ready);
    await tab.screenshot({ path: out, type: "jpeg", quality: 85 });
    made++;
    console.log(`作成: public/assets/og/${slug}.jpg（${a.cat}／${a.title}）`);
  }
  await browser.close();
  console.log(`${made}枚を作成`);
})();
