// 作例サイトのサムネイル（1200×630）を作る。一覧・説明ページ・SNS共有の画像に使う。
// 使い方：node scripts/ops/make_sample_thumb.cjs        … 画像がない作例だけ作る
//         node scripts/ops/make_sample_thumb.cjs --all  … すべて作り直す
const fs = require('fs');
const path = require('path');
const { chromium } = require('playwright');

const ROOT = path.resolve(__dirname, '../..');
const data = JSON.parse(fs.readFileSync(path.join(ROOT, 'src/data/samples.json'), 'utf8'));
const OUT = path.join(ROOT, 'public/assets/samples');
const all = process.argv.includes('--all');

(async () => {
  fs.mkdirSync(OUT, { recursive: true });
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1200, height: 630 } });
  let made = 0;
  for (const s of data.samples) {
    const out = path.join(OUT, `${s.slug}.jpg`);
    if (!all && fs.existsSync(out)) continue;
    const file = path.join(ROOT, 'public/samples/site', s.slug, 'index.html');
    if (!fs.existsSync(file)) { console.log(`見つからない: ${file}`); continue; }
    await page.goto('file://' + file, { waitUntil: 'load' });
    await page.waitForTimeout(300);
    await page.screenshot({ path: out, type: 'jpeg', quality: 85 });
    made++;
    console.log(`作成: public/assets/samples/${s.slug}.jpg`);
  }
  await browser.close();
  console.log(`${made}枚を作成`);
})();
