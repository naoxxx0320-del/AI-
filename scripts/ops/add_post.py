#!/usr/bin/env python3
"""書き終えた記事を、サイトの必要な場所すべてに登録する。
使い方: python3 scripts/ops/add_post.py 記事.json
先に src/bodies/blog/<slug>.html を書いておく。このあと make_og.cjs で共有用の画像を作り、verify と check_site.py を実行する。

記事.json の例:
{ "slug": "line-nottori", "cat": "anshin", "date": "2026-12-25",
  "title": "見出しと同じ題【補足】", "metaTitle": "検索に出る短い題（24文字まで）", "crumb": "パンくずの短い名前",
  "metaDescription": "検索に出る説明（120文字まで）", "ogDescription": "共有したときの説明", "artDescription": "記事の要約（1文）",
  "excerpt": "一覧のカードの説明", "citation": ["https://…"],
  "linkText": "ほかの記事から張るリンクの文字", "linkFrom": ["既存の記事の slug", "…"] }

すること: 記事のページ（.astro）、ブログ一覧とカテゴリのカード・本数・一覧の構造化データ、既存の記事からのリンクと更新日、サイトマップ。
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SITE = 'https://sumida-ai.jp'
CATS = {'hajimete': 'はじめてのAI', 'kurashi': 'くらしで使う', 'shigoto': '仕事で使う', 'tsukuru': 'つくる（中上級）', 'anshin': '安心・安全'}
LITERAL = re.compile(r'"jsonld": \[\n    ("(?:[^"\\]|\\.)*")\n  \]')

e = json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
slug, cat, date, title = e['slug'], e['cat'], e['date'], e['title']
url = f'{SITE}/blog/{slug}.html'
out = {}  # 最後にまとめて書く（途中で止まっても、中途半端な状態を残さない）


def read(rel):
    return out.get(rel) or (ROOT / rel).read_text(encoding='utf-8')


def edit_graph(rel, fn):
    """ページの構造化データ（JSON の文字列）を取り出し、fn で直して戻す"""
    src = read(rel)
    lit = LITERAL.search(src).group(1)
    data = json.loads(json.loads(lit))
    fn({x['@type']: x for x in data['@graph']})
    out[rel] = src.replace(lit, json.dumps(json.dumps(data, ensure_ascii=False, indent=2), ensure_ascii=False))


def sub1(pattern, repl, text):
    text, n = re.subn(pattern, repl, text)
    assert n == 1, f'見つからない、または複数ある（{n}件）: {pattern}'
    return text


assert cat in CATS and (ROOT / f'src/bodies/blog/{slug}.html').exists(), '本文のファイルかカテゴリを確かめる'
page = f'src/pages/blog/{slug}.astro'
assert not (ROOT / page).exists(), f'{page} はもうある'
assert len(e['metaTitle']) <= 24 and len(e['metaDescription']) <= 120, f"題 {len(e['metaTitle'])}文字、説明 {len(e['metaDescription'])}文字"

# 1. 記事のページ（support-sagi を型にする）
base = 'support-sagi'
out[page] = read(f'src/pages/blog/{base}.astro').replace(f'{base}.html?raw', f'{slug}.html?raw')


def article(g):
    crumbs = g['BreadcrumbList']['itemListElement']
    crumbs[2].update(name=CATS[cat], item=f'{SITE}/blog/c/{cat}.html')
    crumbs[3].update(name=e['crumb'], item=url)
    g['Article'].update(headline=title, description=e['artDescription'], articleSection=CATS[cat], datePublished=date, dateModified=date,
                        image=f'{SITE}/assets/og/{slug}.jpg', mainEntityOfPage=url, citation=e.get('citation', []))
    if not e.get('citation'):
        del g['Article']['citation']


edit_graph(page, article)
m = re.search(r'const meta = (\{.*?\n\}) satisfies', out[page], re.S)
meta = json.loads(m.group(1))
meta.update(title=f"{e['metaTitle']}｜すみだAI教室", description=e['metaDescription'], canonical=url, path=f'/blog/{slug}.html')
meta['og'].update(title=title, description=e['ogDescription'], url=url, image=f'{SITE}/assets/og/{slug}.jpg')
out[page] = out[page].replace(m.group(1), json.dumps(meta, ensure_ascii=False, indent=2))

# 2. 一覧とカテゴリのカード（新しい順の先頭へ）
y, mo, d = (int(x) for x in date.split('-'))
for rel, pre in ((f'src/bodies/blog/index.html', ''), (f'src/bodies/blog/c/{cat}.html', '../')):
    grid = '<div class="grid-3">\n'
    card = (f'      <a class="post-card reveal" href="{pre}{slug}.html">\n        <span class="cat cat-{cat}">{CATS[cat]}</span>\n        <h2>{title}</h2>\n'
            f'        <p class="excerpt">{e["excerpt"]}</p>\n        <time datetime="{date}">{y}年{mo}月{d}日</time>\n        <span class="more">つづきを読む →</span>\n      </a>\n')
    out[rel] = read(rel).replace(grid, grid + card, 1)
    assert card in out[rel]

# 3. カテゴリの本数（カードを数えて入れ直す）
cards = re.findall(r'<a class="post-card[\s\S]*?</a>', out['src/bodies/blog/index.html'])
count = {c: sum(f'cat-{c}"' in x for x in cards) for c in CATS}
for rel in ['src/bodies/blog/index.html'] + [f'src/bodies/blog/c/{c}.html' for c in CATS]:
    s = sub1(r'(>すべて <i>)\d+', rf'\g<1>{len(cards)}', read(rel))
    for c in CATS:
        s = sub1(rf'(<a class="cchip cat-{c}[^>]*>[^<]*<i>)\d+', rf'\g<1>{count[c]}', s)
    out[rel] = s


# 4. 一覧の構造化データ
def listing(g):
    items = g['ItemList']['itemListElement']
    items.insert(0, {'@type': 'ListItem', 'position': 1, 'url': url, 'name': title})
    for i, x in enumerate(items, 1):
        x['position'] = i


for rel in ('src/pages/blog/index.astro', f'src/pages/blog/c/{cat}.astro'):
    edit_graph(rel, listing)

# 5. 既存の記事からのリンクと、その更新日
for old in e['linkFrom']:
    rel = f'src/bodies/blog/{old}.html'
    s = read(rel)
    i = s.index('</p>', s.index('▶ あわせて読みたい：'))
    if f'href="{slug}.html"' not in s:
        out[rel] = s[:i] + f' ／ <a class="text-link" href="{slug}.html">{e["linkText"]}</a>' + s[i:]
    edit_graph(f'src/pages/blog/{old}.astro', lambda g: g['Article'].update(dateModified=date))

# 6. サイトマップ（トップにも新しい記事が出るので、トップの日付も変える）
sm = 'public/sitemap.xml'
s = read(sm)
for loc in ['', 'blog/', f'blog/c/{cat}.html'] + [f'blog/{x}.html' for x in e['linkFrom']]:
    s = sub1(rf'(<loc>{SITE}/{re.escape(loc)}</loc><lastmod>)[0-9-]+', rf'\g<1>{date}', s)
s = sub1(rf'(  <url><loc>{SITE}/blog/</loc>.*\n)', rf'\g<1>  <url><loc>{url}</loc><lastmod>{date}</lastmod><priority>0.7</priority><changefreq>monthly</changefreq></url>\n', s)
out[sm] = s

for rel, text in out.items():
    (ROOT / rel).write_text(text, encoding='utf-8')
print(f'登録しました: {url}\n記事 {len(cards)}本（{"、".join(f"{CATS[c]}{n}" for c, n in count.items())}）\n変えたファイル {len(out)}個')
