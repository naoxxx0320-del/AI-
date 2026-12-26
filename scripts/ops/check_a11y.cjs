// 全ページの見やすさ（文字と背景の色の差、見出しの順番、キーボードで動かせるか など）を機械で調べる。
// 使い方：npm i --no-save axe-core && npm run build && node scripts/ops/check_a11y.cjs
// サイトマップの全ページ・404・thanks・作例サイトを、明るい／暗い表示 × スマホ／パソコンの幅で見る（20〜40秒）。
const fs = require('fs');
const http = require('http');
const path = require('path');
const { chromium } = require('playwright');

const ROOT = path.resolve(__dirname, '../..');
const DIST = path.join(ROOT, 'dist');
const axe = fs.readFileSync(require.resolve('axe-core/axe.min.js', { paths: [ROOT] }), 'utf8');
const TYPES = { '.html': 'text/html; charset=utf-8', '.css': 'text/css', '.js': 'text/javascript', '.svg': 'image/svg+xml', '.woff2': 'font/woff2' };

const server = http.createServer((req, res) => {
  let f = path.join(DIST, decodeURIComponent(req.url.split('?')[0]));
  if (f.endsWith(path.sep)) f = path.join(f, 'index.html');
  if (!f.startsWith(DIST) || !fs.existsSync(f) || fs.statSync(f).isDirectory()) { res.writeHead(404); return res.end(); }
  res.writeHead(200, { 'Content-Type': TYPES[path.extname(f)] || 'application/octet-stream' });
  fs.createReadStream(f).pipe(res);
});

(async () => {
  await new Promise((ok) => server.listen(0, '127.0.0.1', ok));
  const origin = `http://127.0.0.1:${server.address().port}`;
  const site = path.join(DIST, 'samples/site');
  const pages = [...fs.readFileSync(path.join(DIST, 'sitemap.xml'), 'utf8').matchAll(/<loc>https:\/\/sumida-ai\.jp(.*?)<\/loc>/g)].map((m) => m[1])
    .concat('/404.html', '/thanks.html', fs.readdirSync(site).map((s) => `/samples/site/${s}/`));
  const jobs = pages.flatMap((p) => ['light', 'dark'].flatMap((c) => [390, 1100].map((w) => [p, c, w])));
  const total = jobs.length, found = new Map();
  let done = 0;
  const browser = await chromium.launch();
  await Promise.all(Array.from({ length: 6 }, async () => {
    while (jobs.length) {
      const [p, colorScheme, width] = jobs.shift();
      const tab = await browser.newPage({ viewport: { width, height: 900 }, colorScheme, reducedMotion: 'reduce' });
      const res = await tab.goto(origin + p);
      if (!res.ok()) throw new Error(`${p} が開けない（${res.status()}）`);
      // 下のほうの欄も描かせてから調べる
      await tab.addStyleTag({ content: '*{content-visibility:visible!important}.reveal{opacity:1!important;transform:none!important}' });
      await tab.waitForTimeout(150);
      await tab.evaluate(axe);
      const { violations } = await tab.evaluate(() => window.axe.run(document, { resultTypes: ['violations'], rules: { region: { enabled: false } } }));
      for (const v of violations) for (const n of v.nodes) {
        const why = [...n.any, ...n.all, ...n.none][0]?.message || v.help;
        const key = `${p}  ${n.target.join(' ')}\n    ${v.id}：${why.slice(0, 200)}`;
        found.set(key, (found.get(key) || new Set()).add(`${colorScheme}/${width}`));
      }
      done++;
      await tab.close();
    }
  }));
  await browser.close();
  server.close();
  console.log(`調べた画面: ${done}/${total}（${pages.length}ページ）\n直すところ: ${found.size}件`);
  for (const [k, v] of found) console.log(`- ${k}（${[...v].join('、')}）`);
  process.exitCode = found.size ? 1 : 0;
})().catch((e) => { console.error(e); process.exit(2); });
