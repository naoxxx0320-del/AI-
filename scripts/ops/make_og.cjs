// 記事ごとのSNS共有用画像（OGP画像、1200×630）を作る。
// 使い方：node scripts/ops/make_og.cjs        … 画像がない記事だけ作る
//         node scripts/ops/make_og.cjs --all  … すべて作り直す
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

function html({ title, cat }) {
  // 【】の部分は2行目に回して小さく出す
  const m = title.match(/^(.*?)(【.*】)?$/);
  const main = m[1];
  const sub = m[2] || '';
  const size = main.length <= 14 ? 76 : main.length <= 22 ? 66 : 56;
  return `<!doctype html><html lang="ja"><head><meta charset="utf-8">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Noto+Sans+JP:wght@500;700&display=block" rel="stylesheet">
<style>
*{margin:0;box-sizing:border-box}
body{width:1200px;height:630px;font-family:'Noto Sans JP',sans-serif;background:#F8F3EC;color:#22252B;
  background-image:radial-gradient(circle at 92% 8%,#F3DCCB 0,rgba(243,220,203,0) 38%),radial-gradient(circle at 0% 100%,#E6ECE3 0,rgba(230,236,227,0) 40%)}
.card{position:absolute;inset:30px;border:2px solid #E4DCCF;border-radius:28px;background:rgba(255,255,255,.35);padding:60px 68px 52px;display:flex;flex-direction:column}
.pill{align-self:flex-start;font-size:26px;font-weight:700;color:#3E6B4F;background:#E3EEE6;border:2px solid #B9CFBF;border-radius:999px;padding:8px 26px}
h1{margin-top:38px;font-size:${size}px;line-height:1.32;font-weight:700;letter-spacing:.01em;line-break:strict;word-break:normal}
.sub{margin-top:14px;font-size:36px;font-weight:700;color:#C65A2E}
.foot{margin-top:auto;display:flex;align-items:center;gap:20px}
.mark{width:66px;height:66px;border-radius:16px;background:#1F4E79;color:#fff;font-weight:700;font-size:28px;display:flex;align-items:center;justify-content:center}
.name{font-size:34px;font-weight:700;color:#1F4E79;line-height:1.1}
.op{font-size:20px;color:#7A7468;margin-top:6px}
.blog{margin-left:auto;font-size:24px;font-weight:700;color:#1F4E79;background:#E8EFF6;border-radius:999px;padding:10px 26px}
</style></head><body><div class="card">
<span class="pill">${esc(cat)}</span>
<h1>${esc(main)}</h1>${sub ? `<p class="sub">${esc(sub)}</p>` : ''}
<div class="foot"><div class="mark">AI</div><div><div class="name">すみだAI教室</div><div class="op">運営：AIプロジェクトチーム</div></div><span class="blog">ブログ</span></div>
</div></body></html>`;
}

(async () => {
  fs.mkdirSync(OUT, { recursive: true });
  const files = fs.readdirSync(SRC).filter((f) => f.endsWith('.astro') && f !== 'index.astro');
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1200, height: 630 } });
  let made = 0;
  for (const f of files) {
    const slug = f.replace(/\.astro$/, '');
    const out = path.join(OUT, `${slug}.jpg`);
    if (!all && fs.existsSync(out)) continue;
    const a = readArticle(path.join(SRC, f));
    if (!a) continue;
    await page.setContent(html(a), { waitUntil: 'networkidle' });
    await page.evaluate(() => document.fonts.ready);
    await page.screenshot({ path: out, type: "jpeg", quality: 85 });
    made++;
    console.log(`作成: public/assets/og/${slug}.jpg（${a.cat}／${a.title}）`);
  }
  await browser.close();
  console.log(`${made}枚を作成`);
})();
