#!/usr/bin/env python3
"""見出しの筆文字（Yuji Boku / SIL OFL 1.1）を、使う文字だけに絞り、番付の相撲字に近づけて横幅を縮めて作る。
固定のページの見出し（h1・h2）と class="fd" の文字が対象。記事・作例のページはゴシックなので対象外。
文字が足りなくなると check_site.py が知らせる。npm run build のあとに実行し、もう一度ビルドする。
必要: pip install fonttools brotli
使い方: python3 scripts/ops/make_font.py  → public/assets/fonts/sumo.woff2 と sumo.txt（収録文字）"""
import html, pathlib, re, string, subprocess, sys, tarfile, tempfile
from fontTools import subset
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
ROOT = pathlib.Path(__file__).resolve().parents[2]
DIST, OUT, NARROW = ROOT/'dist', ROOT/'public/assets/fonts', .8

def fude_chars(dist=DIST):
    c = set()
    for p in dist.rglob('*.html'):
        t = p.read_text(encoding='utf-8')
        if '<body class="fude"' not in t: continue
        t = re.sub(r'<a class="post-card.*?</a>', '', t, flags=re.S)  # 記事のカードの題はゴシック
        hit = re.findall(r'<h[12][^>]*>(.*?)</h[12]>', t, re.S)
        hit += [x[1] for x in re.findall(r'<(\w+)[^>]*class="[^"]*\bfd\b[^"]*"[^>]*>(.*?)</\1>', t, re.S)]
        c |= set(html.unescape(re.sub(r'<[^>]+>', '', ''.join(hit))))
    return {x for x in c if not x.isspace()}

if __name__ == '__main__':
    if not DIST.exists(): sys.exit('先に npm run build を実行してください')
    OUT.mkdir(parents=True, exist_ok=True)
    chars = fude_chars() | set(string.digits + string.ascii_letters + '-.,&?!') | {chr(i) for i in range(0x3041, 0x30FD)}
    chars |= set('、。「」『』【】！？・（）：…すみだAI教室一二三四五六七八九十番次の東西')
    with tempfile.TemporaryDirectory() as d:
        subprocess.run(['npm', 'pack', '@fontsource/yuji-boku@5.3.2', '--silent'], cwd=d, check=True, stdout=subprocess.DEVNULL)
        with tarfile.open(next(pathlib.Path(d).glob('*.tgz'))) as t: t.extractall(d, filter='data')
        o = subset.Options(flavor='woff2', layout_features=['vert', 'vrt2'])
        f = subset.load_font(f'{d}/package/files/yuji-boku-japanese-400-normal.woff2', o)
        s = subset.Subsetter(o); s.populate(unicodes=[ord(c) for c in chars]); s.subset(f)
        gs, new = f.getGlyphSet(), {}
        for g in f.getGlyphOrder():
            rec, pen = DecomposingRecordingPen(gs), TTGlyphPen(None)
            gs[g].draw(rec); rec.replay(TransformPen(pen, (NARROW, 0, 0, 1, 0, 0))); new[g] = pen.glyph()
        for g, v in new.items(): f['glyf'][g] = v; v.recalcBounds(f['glyf'])
        for g, (a, l) in list(f['hmtx'].metrics.items()): f['hmtx'][g] = (round(a*NARROW), round(l*NARROW))
        subset.save_font(f, str(OUT/'sumo.woff2'), o)
        (OUT/'LICENSE-YujiBoku.txt').write_text(pathlib.Path(f'{d}/package/LICENSE').read_text(encoding='utf-8'), encoding='utf-8')
    cm = f.getBestCmap(); got = ''.join(sorted(c for c in chars if ord(c) in cm))
    (OUT/'sumo.txt').write_text(got, encoding='utf-8')
    print(len(got), '文字', (OUT/'sumo.woff2').stat().st_size, 'bytes 未収録:', ''.join(sorted(fude_chars() - set(got))))
