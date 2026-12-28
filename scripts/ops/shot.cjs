// ページの画面を撮り、横にはみ出していないかも調べる。1枚ずつ順に撮る（同時に撮ると幅が崩れて写ることがある）。
// 使い方：npm run build のあとで
//   node scripts/ops/shot.cjs <保存先フォルダ> /blog/ /samples/site/xxx/ …      … 375・768・1440px、明るい表示
//   node scripts/ops/shot.cjs <保存先フォルダ> --dark --width=375 /blog/ …       … 暗い表示、幅を指定
//   node scripts/ops/shot.cjs --overflow                                        … サイトマップの全ページのはみ出しだけ調べる
const fs = require('fs');
const http = require('http');
const path = require('path');
const { chromium } = require('playwright');

const DIST = path.resolve(__dirname, '../../dist');
const TYPES = { '.html': 'text/html; charset=utf-8', '.css': 'text/css', '.js': 'text/javascript', '.svg': 'image/svg+xml', '.woff2': 'font/woff2' };
const args = process.argv.slice(2), opts = args.filter((a) => a.startsWith('--')), rest = args.filter((a) => !a.startsWith('--'));
const only = opts.includes('--overflow'), colorScheme = opts.includes('--dark') ? 'dark' : 'light';
const w = opts.find((o) => o.startsWith('--width='));
const widths = w ? w.slice(8).split(',').map(Number) : only ? [320, 375, 768, 1100] : [375, 768, 1440];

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
  const pages = only ? [...fs.readFileSync(path.join(DIST, 'sitemap.xml'), 'utf8').matchAll(/<loc>https:\/\/sumida-ai\.jp(.*?)<\/loc>/g)].map((m) => m[1]) : rest.slice(1);
  if (!only) fs.mkdirSync(rest[0], { recursive: true });
  const browser = await chromium.launch();
  let bad = 0;
  for (const width of widths) {
    const tab = await browser.newPage({ viewport: { width, height: 900 }, colorScheme, reducedMotion: 'reduce' });
    for (const p of pages) {
      const res = await tab.goto(origin + p);
      if (!res.ok()) throw new Error(`${p} が開けない（${res.status()}）`);
      const over = await tab.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
      if (over > 0) { bad++; console.log(`はみ出し ${over}px: ${p}（${width}px）`); }
      if (only) continue;
      // 下のほうの欄も描かせてから撮る
      await tab.addStyleTag({ content: '*{content-visibility:visible!important}.reveal{opacity:1!important;transform:none!important}' });
      await tab.waitForTimeout(300);
      const file = path.join(rest[0], `${p.replace(/^\/|\/$|\.html$/g, '').replace(/\W+/g, '-') || 'home'}-${width}-${colorScheme}.png`);
      await tab.screenshot({ path: file, fullPage: true });
      console.log(file);
    }
    await tab.close();
  }
  await browser.close();
  server.close();
  console.log(`調べたページ: ${pages.length}、幅: ${widths.join('・')}、はみ出し: ${bad}件`);
  process.exitCode = bad ? 1 : 0;
})().catch((e) => { console.error(e); process.exit(2); });
