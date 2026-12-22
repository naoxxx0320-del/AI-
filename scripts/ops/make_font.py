#!/usr/bin/env python3
"""見出し用の書体（Zen Maru Gothic / SIL OFL 1.1）を、サイトの見出しで使う文字だけに絞って作る。
新しい記事などで見出しに新しい漢字が増えたら、npm run build のあとに実行する（check_site.py が知らせる）。
必要: pip install fonttools brotli
使い方: python3 scripts/ops/make_font.py  → public/assets/fonts/maru-900.woff2 と maru-900.txt（収録文字）"""
import html, pathlib, re, string, subprocess, sys, tarfile, tempfile
from fontTools import subset
from fontTools.ttLib import TTFont
ROOT = pathlib.Path(__file__).resolve().parents[2]
DIST, OUT = ROOT/'dist', ROOT/'public/assets/fonts'

def heading_chars():
    c = set()
    for p in DIST.rglob('*.html'):
        if 'samples/site' in p.as_posix(): continue
        t = p.read_text(encoding='utf-8')
        c |= set(html.unescape(re.sub(r'<[^>]+>', '', ''.join(re.findall(r'<h[12][^>]*>(.*?)</h[12]>', t, re.S)))))
    return {x for x in c if not x.isspace()}

if __name__ == '__main__':
    if not DIST.exists(): sys.exit('先に npm run build を実行してください')
    OUT.mkdir(parents=True, exist_ok=True)
    chars = heading_chars() | set(string.printable.strip()) | {chr(i) for i in range(0x3041, 0x30FF)}
    chars |= set('、。「」『』【】！？・ー〜（）：／…—→ すみだAI教室代表講師竹内直政旅行計画手紙文今日献立声聞自宅出張円分年月初回体験')
    with tempfile.TemporaryDirectory() as d:
        subprocess.run(['npm', 'pack', '@fontsource/zen-maru-gothic@5.3.2', '--silent'], cwd=d, check=True, stdout=subprocess.DEVNULL)
        with tarfile.open(next(pathlib.Path(d).glob('*.tgz'))) as t: t.extractall(d, filter='data')
        src = f'{d}/package/files/zen-maru-gothic-japanese-900-normal.woff2'
        have = TTFont(src).getBestCmap()
        o = subset.Options(flavor='woff2', layout_features=['palt', 'kern', 'liga'])
        font = subset.load_font(src, o); s = subset.Subsetter(o)
        s.populate(unicodes=[ord(c) for c in chars if ord(c) in have]); s.subset(font)
        subset.save_font(font, str(OUT/'maru-900.woff2'), o)
        (OUT/'LICENSE-ZenMaruGothic.txt').write_text(pathlib.Path(f'{d}/package/LICENSE').read_text(encoding='utf-8'), encoding='utf-8')
    got = ''.join(sorted(c for c in chars if ord(c) in have))
    (OUT/'maru-900.txt').write_text(got, encoding='utf-8')
    print(len(got), '文字', (OUT/'maru-900.woff2').stat().st_size, 'bytes 未収録:', ''.join(sorted(c for c in chars if ord(c) not in have)))
