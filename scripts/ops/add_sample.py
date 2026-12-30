#!/usr/bin/env python3
"""作例を一覧のデータ（src/data/samples.json）とサイトマップに登録する。
使い方: python3 scripts/ops/add_sample.py 作例.json
作例.json は samples.json の1件と同じ形（slug, date, name, industry, summary, point, prompt, revisions[{ask, why}], colors）。
さわって動く作例には、play に「何をすると、どうなるか」を1文で入れる（一覧と説明ページに出る。動かない作例には付けない）。
先に public/samples/site/<slug>/index.html を作っておく。このあと make_sample_thumb.cjs でサムネイルを作る。"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = 'https://sumida-ai.jp/samples/'
e = json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
need = {'slug', 'date', 'name', 'industry', 'summary', 'point', 'prompt', 'revisions', 'colors'}
assert need == set(e) - {'play'}, f'項目が違う: {need ^ (set(e) - {"play"})}'
html = (ROOT / f"public/samples/site/{e['slug']}/index.html").read_text(encoding='utf-8')
assert 'content="noindex"' in html and '架空' in html and f"/samples/{e['slug']}.html" in html, 'noindex・架空の帯・説明ページへのリンクを確かめる'

data_path, map_path = ROOT / 'src/data/samples.json', ROOT / 'public/sitemap.xml'
raw = data_path.read_text(encoding='utf-8')
data = json.loads(raw)
assert all(x['slug'] != e['slug'] for x in data['samples']), 'もう登録されている'
data['samples'].append(e)
indent = len(re.search(r'\n( +)"', raw).group(1))
s, n = re.subn(rf'(<loc>{BASE}</loc><lastmod>)[0-9-]+', rf"\g<1>{e['date']}", map_path.read_text(encoding='utf-8'))
assert n == 1
last = list(re.finditer(rf'  <url><loc>{BASE}[^<]+\.html</loc>.*\n', s))[-1]
s = s[:last.end()] + f"  <url><loc>{BASE}{e['slug']}.html</loc><lastmod>{e['date']}</lastmod><priority>0.5</priority><changefreq>monthly</changefreq></url>\n" + s[last.end():]
data_path.write_text(json.dumps(data, ensure_ascii=False, indent=indent) + '\n', encoding='utf-8')
map_path.write_text(s, encoding='utf-8')
print(f"登録しました: {e['name']}（全{len(data['samples'])}件）")
