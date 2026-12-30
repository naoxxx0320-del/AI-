#!/usr/bin/env python3
"""毎日の点検（PDCAの Check）。

使い方:
  npm run build && python3 -I scripts/ops/check_site.py            # ビルド結果と本番を点検
  python3 -I scripts/ops/check_site.py --local-only                # ビルド結果だけ点検

結果は Markdown で標準出力に出す。問題があれば終了コード1。
"""
import json, re, sys, os, datetime, urllib.request, urllib.error, hashlib
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DIST = ROOT / 'dist'
SITE = 'https://sumida-ai.jp'
LOCAL_ONLY = '--local-only' in sys.argv
JST = datetime.timezone(datetime.timedelta(hours=9))
problems, notes = [], []


class Page(HTMLParser):
    def __init__(self):
        super().__init__(); self.title = ''; self._t = False; self.desc = None; self.canon = None
        self.robots = ''; self.h1 = 0; self.links = []; self.imgs_noalt = 0; self.jsonld = []; self._j = False
    def handle_starttag(self, tag, a):
        a = dict(a)
        if tag == 'title': self._t = True
        elif tag == 'meta' and a.get('name') == 'description': self.desc = a.get('content', '')
        elif tag == 'meta' and a.get('name') == 'robots': self.robots = a.get('content', '')
        elif tag == 'link' and a.get('rel') == 'canonical': self.canon = a.get('href')
        elif tag == 'h1': self.h1 += 1
        elif tag == 'a' and a.get('href'): self.links.append(a['href'])
        elif tag == 'img' and 'alt' not in a: self.imgs_noalt += 1
        elif tag == 'script' and a.get('type') == 'application/ld+json': self._j = True; self.jsonld.append('')
    def handle_endtag(self, tag):
        if tag == 'title': self._t = False
        if tag == 'script': self._j = False
    def handle_data(self, d):
        if self._t: self.title += d
        if self._j: self.jsonld[-1] += d


def parse(html):
    p = Page(); p.feed(html); return p


def url_to_file(url):
    path = url.replace(SITE, '') or '/'
    if path.endswith('/'): path += 'index.html'
    return DIST / path.lstrip('/')


def fetch(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'sumida-ai-site-check'})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, r.read().decode('utf-8', 'replace')
    except urllib.error.HTTPError as e:
        return e.code, ''
    except Exception as e:  # noqa
        return 0, str(e)


def main_text(html):
    m = re.search(r'<main[^>]*>(.*)</main>', html, re.S)
    return re.sub(r'\s+', ' ', m.group(1) if m else html)


if not DIST.exists():
    print('dist がありません。先に npm run build を実行してください。'); sys.exit(2)

sitemap = (ROOT / 'public/sitemap.xml').read_text(encoding='utf-8')
urls = re.findall(r'<loc>([^<]+)</loc>', sitemap)
pages = sorted(p for p in DIST.rglob('*.html') if p.name != '404.html')
stats = {'pages': 0, 'links': 0}

# 1. ビルド結果の点検
for f in pages:
    rel = '/' + str(f.relative_to(DIST)).replace('index.html', '')
    html = f.read_text(encoding='utf-8')
    if 'http-equiv="refresh"' in html: continue  # 転送用の古いURL
    p = parse(html); stats['pages'] += 1
    t = p.title.strip()
    if len(t) > 32: notes.append(f'{rel}: タイトルが{len(t)}文字（目安32文字以内）')
    if p.desc is None: problems.append(f'{rel}: description がない')
    elif len(p.desc) > 120: notes.append(f'{rel}: description が{len(p.desc)}文字（目安120文字以内）')
    if p.h1 != 1: problems.append(f'{rel}: h1 が{p.h1}個')
    if p.imgs_noalt: problems.append(f'{rel}: alt のない画像が{p.imgs_noalt}枚')
    for j in p.jsonld:
        try: data = json.loads(j)
        except Exception as e: problems.append(f'{rel}: 構造化データが壊れている（{e}）'); continue
        for node in (data.get('@graph', [data]) if isinstance(data, dict) else []):
            if isinstance(node, dict) and node.get('@type') == 'BreadcrumbList':
                pos = [i.get('position') for i in node.get('itemListElement', [])]
                if pos != list(range(1, len(pos) + 1)):
                    problems.append(f'{rel}: パンくずの構造化データの番号が順番になっていない（{pos}）')
    m_og = re.search(r'<meta property="og:image" content="https://sumida-ai\.jp(/[^"]+)"', html)
    if m_og and not (DIST / m_og.group(1).lstrip('/')).exists():
        problems.append(f'{rel}: SNS用の画像がない（{m_og.group(1)}）')
    if m_og and rel.startswith('/blog/') and m_og.group(1).startswith('/assets/og/') and not m_og.group(1).endswith(rel.rsplit('/', 1)[-1].replace('.html', '.jpg')):
        problems.append(f'{rel}: SNS用の画像が別の記事のものになっている（{m_og.group(1)}）')
    noindex = 'noindex' in p.robots
    if not noindex and p.canon and p.canon not in urls:
        problems.append(f'{rel}: サイトマップに載っていない（{p.canon}）')
    for href in p.links:
        if href.startswith(('http', 'mailto:', 'tel:', '#', 'javascript:')): continue
        stats['links'] += 1
        path = href.split('#')[0].split('?')[0]
        if path == '': continue
        target = (DIST / path.lstrip('/')) if path.startswith('/') else (f.parent / path).resolve()
        if target.is_dir(): target = target / 'index.html'
        if not target.exists(): problems.append(f'{rel}: リンク切れ → {href}')

for u in urls:
    if not url_to_file(u).exists(): problems.append(f'サイトマップのURLがビルドにない: {u}')

# 2. 開催日のデータ
# 作例（AIで作ったサンプルサイト）：本体・サムネイルがあること、架空の表示と noindex があること
for smp in json.loads((ROOT / 'src/data/samples.json').read_text(encoding='utf-8')).get('samples', []):
    sp = DIST / 'samples' / 'site' / smp['slug'] / 'index.html'
    if not sp.exists():
        problems.append(f"作例 {smp['slug']}: サイト本体がない（public/samples/site/{smp['slug']}/index.html）"); continue
    sh = sp.read_text(encoding='utf-8')
    if 'noindex' not in sh: problems.append(f"作例 {smp['slug']}: noindex がない（架空の会社が検索に出てしまう）")
    if '架空' not in sh: problems.append(f"作例 {smp['slug']}: 「架空」の表示がない")
    if not (DIST / 'assets' / 'samples' / f"{smp['slug']}.jpg").exists():
        problems.append(f"作例 {smp['slug']}: サムネイルがない（node scripts/ops/make_sample_thumb.cjs）")
ev = json.loads((ROOT / 'src/data/events.json').read_text(encoding='utf-8')).get('events', [])
now = datetime.datetime.now(JST)
past = [e for e in ev if datetime.datetime.fromisoformat(e['end']).replace(tzinfo=JST) < now]
future = [e for e in ev if e not in past]
# 筆の見出しに、使っている文字がそろっているか（足りないとその字だけ別の書体になる）
_font = set((ROOT / 'public/assets/fonts/sumo.txt').read_text(encoding='utf-8'))
_need = set()
for _p in (ROOT / 'dist').rglob('*.html'):
    _t = _p.read_text(encoding='utf-8')
    if '<body class="fude"' not in _t: continue
    _t = re.sub(r'<a class="post-card.*?</a>', '', _t, flags=re.S)  # 記事のカードの題はゴシック
    _hit = re.findall(r'<h[12][^>]*>(.*?)</h[12]>', _t, re.S)
    _hit += [x[1] for x in re.findall(r'<(\w+)[^>]*class="[^"]*\bfd\b[^"]*"[^>]*>(.*?)</\1>', _t, re.S)]
    # 筆の 1 と 7、Q と A は見分けにくい。数や英字は <span class="cnt"> に入れてゴシックにする
    for _h in _hit:
        _plain = re.sub(r'<[^>]+>', '', re.sub(r'<span class="cnt">.*?</span>', '', _h, flags=re.S))
        if re.search(r'[17QR]', _plain): notes.append(f'/{_p.relative_to(ROOT / "dist").as_posix()}: 筆の見出しに読みまちがえやすい字がある「{_plain.strip()[:40]}」')
    _need |= {c for c in re.sub(r'<[^>]+>|&[a-z#0-9]+;', '', ''.join(_hit)) if not c.isspace()}
_miss = ''.join(sorted(_need - _font - set('〜※｜→')))
if _miss: problems.append(f'筆の見出しにない文字がある: {_miss}（python3 scripts/ops/make_font.py を実行する）')
# ページで使っているのに、見た目の決まりがない class（作り替えのときの消し忘れ・書き忘れを見つける）
_css = set(re.findall(r'\.(-?[A-Za-z_][\w-]*)', re.sub(r'/\*.*?\*/', '', (ROOT / 'public/assets/style.css').read_text(encoding='utf-8'), flags=re.S)))
_ok = {'cat-anshin', 'cat-hajimete', 'cat-kurashi', 'cat-shigoto', 'cat-tsukuru', 'hp', 'online', 'visit', 'num', 'n'}  # 確かめて、なくても困らないもの
_no = {}
for _p in (ROOT / 'dist').rglob('*.html'):
    if 'samples/site' in _p.as_posix(): continue
    for _m in re.findall(r'class="([^"]*)"', _p.read_text(encoding='utf-8')):
        for _c in set(_m.split()) - _css - _ok: _no.setdefault(_c, _p.relative_to(ROOT / 'dist').as_posix())
for _c, _p in sorted(_no.items()): notes.append(f'見た目の決まりがない class「{_c}」（/{_p} など）。画面で崩れていないか確かめる')
notes.append(f'開催日: これからの予定 {len(future)}件、終了 {len(past)}件（終了分は表示から自動で外れる。データからの削除は任意）')
if not future: notes.append('開催日が1件もない。運営者から日程をもらえたら src/data/events.json に登録する')

# 3. 本番との一致
live = {}
if not LOCAL_ONLY:
    for u in urls:
        code, html = fetch(u)
        live[u] = code
        if code != 200: problems.append(f'本番 {u} が {code} を返した'); continue
        local = url_to_file(u).read_text(encoding='utf-8')
        if main_text(html) != main_text(local):
            notes.append(f'本番と手元のビルドで本文が違う: {u}（未公開の変更があれば正常）')
    code, _ = fetch(SITE + '/robots.txt')
    if code != 200: problems.append(f'robots.txt が {code}')

# 出力
problems = list(dict.fromkeys(problems))
print(f'# サイト点検 {now:%Y-%m-%d %H:%M} JST\n')
print(f'- 点検したページ: {stats["pages"]}、内部リンク: {stats["links"]}、サイトマップ: {len(urls)}URL')
if live: print(f'- 本番: {sum(1 for c in live.values() if c == 200)}/{len(live)} ページが正常に表示')
print(f'\n## 要対応（{len(problems)}件）')
print('\n'.join(f'- {x}' for x in problems) or '- なし')
print(f'\n## 気づき（{len(notes)}件）')
print('\n'.join(f'- {x}' for x in notes) or '- なし')
sys.exit(1 if problems else 0)
