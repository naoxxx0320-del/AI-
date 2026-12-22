#!/usr/bin/env python3
"""サイトの絵（花火の隅田川）を SVG で作る。特定の建物・商標の形は描かない。
使い方: python3 scripts/ops/make_art.py  → public/assets/art/*.svg"""
import math, random, pathlib
OUT = pathlib.Path(__file__).resolve().parents[2] / 'public/assets/art'
OUT.mkdir(parents=True, exist_ok=True)
R = random.Random(7)
f = lambda v: f'{v:.1f}'.rstrip('0').rstrip('.')

def burst(cx, cy, r, cols, n=34, cls='', rings=3):
    """菊の花火。外ほど垂れる細い花びらと、先の光の粒"""
    o = [f'<g transform="translate({cx} {cy})"><g class="fw {cls}">',
         f'<circle r="{f(r*1.25)}" fill="url(#g{cols[0][1:]})"/>']
    for k in range(rings):
        rr = r*(1-.31*k); m = int(n*(1-.22*k)); c = cols[k % len(cols)]
        petals = tips = ''
        for i in range(m):
            a = 2*math.pi*(i+.5*(k % 2))/m; q = rr*R.uniform(.93, 1.05)
            s = rr*.34; x, y = q*math.cos(a), q*math.sin(a)+r*.09
            mx, my = q*.68*math.cos(a), q*.68*math.sin(a)-r*.015
            petals += f'M{f(s*math.cos(a))} {f(s*math.sin(a))}Q{f(mx)} {f(my)} {f(x)} {f(y)}'
            tips += f'M{f(x)} {f(y)}h.01'
        o.append(f'<path d="{petals}" stroke="{c}" stroke-width="{f(max(1.6,r*.017))}" opacity=".85"/>')
        o.append(f'<path d="{tips}" stroke="{"#fff6d8" if k==0 else c}" stroke-width="{f(max(3.5,r*.045))}"/>')
    o.append(f'<circle r="{f(r*.05)}" fill="#fff6d8"/></g></g>')
    return ''.join(o)

def glow(c):
    return (f'<radialGradient id="g{c[1:]}"><stop offset="0" stop-color="{c}" stop-opacity=".42"/>'
            f'<stop offset="1" stop-color="{c}" stop-opacity="0"/></radialGradient>')

RED, GOLD, PINK, AQUA, WHITE = '#ff6b4a', '#ffc94d', '#ff9fb8', '#7fd6ee', '#fff1c9'
STYLE = '''<style>.fw{stroke-linecap:round;fill:none}
@media (prefers-reduced-motion:no-preference){
.fw{animation:b 1.5s cubic-bezier(.12,.75,.2,1) both}.d1{animation-delay:.25s}.d2{animation-delay:.6s}.d3{animation-delay:.95s}
.bt{animation:s 7s ease-in-out infinite alternate}
@keyframes b{from{transform:scale(.12);opacity:0}35%{opacity:1}to{transform:none;opacity:1}}
@keyframes s{from{transform:translateX(-8px)}to{transform:translateX(10px)}}}</style>'''

def scene(w=1440, h=760, hz=560):
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}">', STYLE, '<defs>',
         '<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0a1c4a"/><stop offset=".6" stop-color="#17408a"/><stop offset="1" stop-color="#3f6fb5"/></linearGradient>',
         '<linearGradient id="riv" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1d4a93"/><stop offset="1" stop-color="#081740"/></linearGradient>',
         *[glow(c) for c in (RED, GOLD, PINK, AQUA)], '</defs>',
         f'<path fill="url(#sky)" d="M0 0h{w}v{hz}H0z"/>']
    # 星
    o.append('<path stroke="#cfe0ff" stroke-width="2.4" stroke-linecap="round" opacity=".55" d="' +
             ''.join(f'M{R.randint(0,w)} {R.randint(10,330)}h.01' for _ in range(46)) + '"/>')
    # 花火
    o += [burst(1318, 330, 88, [AQUA, WHITE, AQUA], 26, 'd3'), burst(1150, 408, 56, [GOLD, WHITE], 22, 'd2', 2),
          burst(1225, 150, 112, [PINK, WHITE, RED], 30, 'd1'), burst(985, 235, 178, [GOLD, RED, GOLD], 42)]
    # 遠い岸の町なみ（2層）
    for col, lo, hi, step, win in (('#2c5aa3', 30, 74, 46, 0), ('#12306c', 14, 50, 58, 1)):
        x = -10; d = ''; lit = ''
        while x < w+10:
            bw = R.randint(int(step*.6), int(step*1.3)); bh = R.randint(lo, hi)
            if win and R.random() < .35:
                d += f'M{x} {hz}v{-bh+8}l{bw/2:.0f} -13 {bw/2:.0f} 13v{bh-8}z'
            else: d += f'M{x} {hz}v{-bh}h{bw}v{bh}z'
            if win:
                for wx in range(x+8, x+bw-8, 12):
                    for wy in range(hz-bh+12, hz-8, 13):
                        if R.random() < .42: lit += f'M{wx} {wy}h5v6h-5z'
            x += bw + R.randint(0, 5)
        o.append(f'<path fill="{col}" d="{d}"/>')
        if lit: o.append(f'<path fill="#ffd98a" d="{lit}"/>')
    # 川
    o.append(f'<path fill="url(#riv)" d="M0 {hz}h{w}v{h-hz}H0z"/>')
    # 水面に映る光
    for cx, wid, c, n in ((985, 120, GOLD, 26), (1225, 80, PINK, 18), (1318, 60, AQUA, 14), (1150, 40, GOLD, 10), (985, 70, RED, 12)):
        d = ''
        for i in range(n):
            y = hz+8+(h-hz-20)*(i/n)**1.15; l = R.uniform(.25, 1)*wid*(.4+.6*i/n)
            d += f'M{f(cx+R.uniform(-.5,.5)*wid-l/2)} {f(y)}h{f(l)}'
        o.append(f'<path d="{d}" stroke="{c}" stroke-width="3.4" stroke-linecap="round" opacity=".6"/>')
    # 橋（3連の弓形）
    by = hz-6; o.append('<g fill="none" stroke="#0c2458" stroke-linecap="round">')
    for i in range(3):
        x0 = -40+i*196; a = ''
        for j in range(1, 8):
            t = j/8; yy = by-4*62*t*(1-t)*1.02; a += f'M{f(x0+196*t)} {by}V{f(yy)}'
        o.append(f'<path stroke-width="9" d="M{x0} {by}Q{x0+98} {by-126} {x0+196} {by}"/><path stroke-width="3.5" d="{a}"/>')
    o.append(f'<path stroke-width="13" d="M-40 {by+2}H552"/></g>')
    o.append(f'<path fill="#0c2458" d="' + ''.join(f'M{-50+i*196} {by}h24l5 44h-34z' for i in range(4)) + '"/>')
    o.append('<path stroke="#ffd98a" stroke-width="6" stroke-linecap="round" d="' + ''.join(f'M{x} {by-3}h.01' for x in range(-20, 550, 33)) + '"/>')
    # 屋形船
    lan = ''.join(f'<ellipse cx="{x}" cy="-33" rx="7.5" ry="9" fill="#ff5a3c"/><path d="M{x-3} -33h6" stroke="#ffd98a" stroke-width="7" opacity=".55"/>' for x in range(-84, 90, 21))
    o.append(f'<g transform="translate(800 636)"><g class="bt"><path fill="#ffcf73" opacity=".28" d="M-100 26h200l-24 10h-150z"/>'
             f'<path fill="#071434" d="M-104 -42Q0 -62 104 -42l10 6H-114z"/><path fill="#ffd98a" d="M-94 -36H94V2H-94z"/>'
             f'<path stroke="#071434" stroke-width="4" d="M-94 -36V4M-47 -36V4M0 -36V4M47 -36V4M94 -36V4"/>{lan}'
             f'<path fill="#050f29" d="M-150 -10Q-128 2 -104 2H112Q134 0 152 -14 144 24 112 26H-112Q-140 22 -150 -10z"/>'
             f'<path stroke="#c8402a" stroke-width="4" fill="none" d="M-140 8Q-122 12 -104 12H112Q130 11 143 5"/></g></g>')
    # 手前の岸と、花火を見る二人（後ろ姿）
    o.append(f'<path fill="#050f29" d="M820 {h}Q900 706 1010 700H{w}V{h}z"/><path stroke="#23498c" stroke-width="3" fill="none" d="M846 744Q912 704 1010 700H{w}"/>')
    o.append('''<g transform="translate(1100 702)">
<path fill="#1b2f63" d="M-66 6Q-74 -66 -40 -84Q-22 -92 -6 -84Q24 -70 20 6z"/><path fill="#f2cfb2" d="M-32 -96h18v18q-9 7-18 0z"/>
<circle cx="-23" cy="-112" r="25" fill="#cfd5e2"/><path fill="#f2cfb2" d="M-3 -114q7 0 5 8t-7 5z"/>
<path fill="none" stroke="#ffc94d" stroke-width="3" opacity=".8" stroke-linecap="round" d="M-46 -122Q-36 -140 -16 -136M-68 -20Q-66 -62 -44 -80"/>
<path fill="#b8405a" d="M36 6Q26 -58 54 -74Q72 -82 90 -74Q120 -62 116 6z"/><path fill="#f2cfb2" d="M64 -86h17v17q-8 6-17 0z"/>
<circle cx="72" cy="-100" r="23" fill="#8f97ad"/><circle cx="72" cy="-127" r="11" fill="#8f97ad"/><path d="M62 -117q10 5 20 0" stroke="#ff9fb8" stroke-width="4" fill="none"/>
<path fill="none" stroke="#ffc94d" stroke-width="3" opacity=".8" stroke-linecap="round" d="M50 -106Q54 -120 64 -122M34 -14Q32 -52 52 -70"/>
<path fill="none" stroke="#b8405a" stroke-width="19" stroke-linecap="round" d="M106 -52Q134 -56 140 -92"/><circle cx="141" cy="-104" r="9" fill="#f2cfb2"/>
<g transform="translate(142 -136) rotate(6)"><rect x="-19" y="-34" width="38" height="68" rx="6" fill="#050f29"/><rect x="-15.500" y="-29" width="31" height="58" rx="3" fill="#17408a"/>
<g stroke-linecap="round" stroke-width="2.200" stroke="#ffc94d" transform="translate(0 -8)"><path d="M4 0H12M-4 0H-12M0 4V12M0 -4V-12M3 3L9 9M-3 3L-9 9M3 -3L9 -9M-3 -3L-9 -9"/></g><path d="M-15.500 14h31v12q0 3-3 3h-25q-3 0-3-3z" fill="#0a1c4a"/></g></g>''')
    o.append('</svg>')
    return ''.join(o)

(OUT/'hanabi-river.svg').write_text(scene(), encoding='utf-8')
page = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 620 360" width="620" height="360">', STYLE, '<defs>', *[glow(c) for c in (GOLD, PINK, AQUA)], '</defs>',
        burst(150, 235, 58, [AQUA, WHITE], 22, 'd2', 2), burst(520, 95, 84, [PINK, WHITE, RED], 26, 'd1'), burst(345, 170, 138, [GOLD, RED, GOLD], 36), '</svg>']
(OUT/'hanabi.svg').write_text(''.join(page), encoding='utf-8')
(OUT/'hanabi-still.svg').write_text(''.join(page).replace(STYLE, '<style>.fw{stroke-linecap:round;fill:none}</style>'), encoding='utf-8')
for p in OUT.glob('*.svg'): print(p.name, p.stat().st_size)
