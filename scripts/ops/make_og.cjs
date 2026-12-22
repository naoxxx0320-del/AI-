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
const FOOT = '<div class="foot"><div class="mark">AI</div><div><div class="name">すみだAI教室</div><div class="op">運営：AIプロジェクトチーム</div></div></div>';
// 見た目はサイトと同じ「花火の夜」。見出しの書体は public/assets/fonts のものを使う
const page = (body) => `<!doctype html><html lang="ja"><head><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Noto+Sans+JP:wght@700&display=block" rel="stylesheet">
<style>
@font-face{font-family:Maru;font-weight:900;src:url(${b64('public/assets/fonts/maru-900.woff2', 'font/woff2')}) format("woff2")}
*{margin:0;box-sizing:border-box}
body{width:1200px;height:630px;overflow:hidden;position:relative;background:#0A1C4A;color:#fff;font-family:'Noto Sans JP',sans-serif;font-weight:700}
.fire{position:absolute;right:-60px;bottom:-34px;width:640px}
.river{position:absolute;left:0;bottom:0;width:1200px}
.in{position:absolute;inset:54px 64px 46px;display:flex;flex-direction:column;align-items:flex-start}
.pill{font-size:28px;color:#0A1C4A;background:#FFC94D;border-radius:999px;padding:7px 28px}
h1{font-family:Maru,'Noto Sans JP';font-weight:900;margin-top:30px;line-height:1.36;word-break:auto-phrase;text-wrap:balance;line-break:strict;font-feature-settings:"palt"}
.sub{margin-top:12px;font-size:40px;color:#FFC94D}
.foot{margin-top:auto;display:flex;align-items:center;gap:20px}
.mark{width:68px;height:68px;border-radius:50%;background:#fff;color:#0A1C4A;font-size:28px;display:grid;place-items:center}
.name{font-family:Maru;font-weight:900;font-size:36px;line-height:1.15}
.op{font-size:20px;color:#D5E1F8;margin-top:4px}
</style></head><body>${body}</body></html>`;
// サイト全体の画像（og-image.png）
const homeHtml = () => page(`<img class="river" src="${b64('public/assets/art/hanabi-river.svg', 'image/svg+xml')}" alt="">
<div class="in"><span class="pill">墨田区発・シニアのためのAI/スマホ教室</span><h1 style="font-size:70px">はじめてのAIを、<br>暮らしの楽しみに。</h1>${FOOT}</div>`);

function html({ title, cat }) {
  // 【】の部分は2行目に回して小さく出す
  const m = title.match(/^(.*?)(【.*】)?$/);
  const main = m[1];
  const sub = m[2] || '';
  const size = main.length <= 14 ? 76 : main.length <= 22 ? 66 : 56;
  return page(`<img class="fire" src="${b64('public/assets/art/hanabi-still.svg', 'image/svg+xml')}" alt="">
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
    await tab.waitForTimeout(2800); // 花火が開ききるのを待つ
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
