# Kit visual de README (estilo Island / ENODEUS): genera SVG animados para GitHub.
# Uso: import readme_kit as K; K.OUT = 'docs/assets/ui'; K.nav(...); K.section(...); ...
import os, html

OUT = 'assets/ui'
MID = '#07132D'; CY = '#00D9FF'; VI = '#873DFF'; SU = '#FFB52E'; CO = '#FF6B47'; GR = '#2BFF88'; INK = '#E8F1FF'
COLS = [CY, VI, SU, CO]
FONT = "font-family=\"'JetBrains Mono','SF Mono',Menlo,Consolas,monospace\""
DEFS = f'''<defs>
<linearGradient id="g" x1="0" x2="1"><stop offset="0" stop-color="{CY}"/><stop offset=".55" stop-color="{VI}"/><stop offset="1" stop-color="{SU}"/></linearGradient>
<linearGradient id="bg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0B1B3F"/><stop offset="1" stop-color="{MID}"/></linearGradient>
<pattern id="px" width="8" height="8" patternUnits="userSpaceOnUse"><rect width="1" height="1" fill="{CY}" opacity=".18"/></pattern>
<filter id="glow" x="-20%" y="-50%" width="140%" height="200%"><feGaussianBlur stdDeviation="3" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
</defs>'''

ICONS = {
 'reel':  ["XX..XX..XX", "XXXXXXXXXX", "..........", "XXXXXXXXXX", "X........X", "X..X.....X", "X..XXX...X", "X..XXXXX.X", "X..XXX...X", "XXXXXXXXXX"],
 'plug':  ["..X....X..", "..X....X..", ".XXXXXXXX.", ".X......X.", ".X......X.", "..X....X..", "...XXXX...", "....XX....", "....XX....", "....XX...."],
 'fx':    ["....X.....", "...XXX....", "XXXXXXXXX.", ".XXXXXXX..", "..XXXXX...", ".XXX.XXX..", ".XX...XX..", "X.......X.", "..........", ".........."],
 'text':  ["XXXXXXXXXX", "XXXXXXXXXX", "....XX....", "....XX....", "....XX....", "....XX....", "....XX....", "....XX....", "...XXXX...", ".........."],
 'up':    ["....XX....", "...XXXX...", "..XXXXXX..", ".XX.XX.XX.", "....XX....", "....XX....", "....XX....", "X...XX...X", "X........X", "XXXXXXXXXX"],
 'out':   ["XXXXXXXX..", "X......XX.", "X..XX..X.X", "X..XXX.XXX", "X..XX....X", "X........X", "X.XXXXXX.X", "X........X", "X........X", "XXXXXXXXXX"],
 'office':["....XX....", "...XXXX...", "..XXXXXX..", "XXXXXXXXXX", "X.X.XX.X.X", "XXXXXXXXXX", "X.X.XX.X.X", "XXXXXXXXXX", "X.X.XX.X.X", "XXXXXXXXXX"],
 'phone': ["XXX.......", "XXXX......", "XXX.......", ".XX.......", ".XXX......", "..XXX.....", "...XXX.XXX", "....XXXXXX", ".....XXXXX", "......XXX."],
 'mic':   ["...XXXX...", "..XXXXXX..", "..XXXXXX..", "..XXXXXX..", "X.XXXXXX.X", "X..XXXX..X", ".X......X.", "..XXXXXX..", "....XX....", "..XXXXXX.."],
 'book':  ["XXXX..XXXX", "X..XXXX..X", "X.X.XX.X.X", "X..X..X..X", "X.X.XX.X.X", "X..X..X..X", "X.X.XX.X.X", "X...XX...X", "XXXXXXXXXX", ".........."],
 'shield':["XXXXXXXXXX", "X........X", "X...XX...X", "X..XXXX..X", "X...XX...X", "X...XX...X", ".X......X.", "..X....X..", "...X..X...", "....XX...."],
 'chart': [".......XX.", ".......XX.", "....XX.XX.", "....XX.XX.", ".XX.XX.XX.", ".XX.XX.XX.", ".XX.XX.XX.", ".XX.XX.XX.", "..........", "XXXXXXXXXX"],
 'chip':  ["..X.X.X...", ".XXXXXXX..", "XX.....XX.", ".X.XXX.X..", "XX.X.X.XX.", ".X.XXX.X..", "XX.....XX.", ".XXXXXXX..", "..X.X.X...", ".........."],
 'brain': ["..XXXXX...", ".XX.X.XX..", "XX..X..XX.", "X.XXXXX.X.", "XX..X..XX.", "X.XXXXX.X.", "XX..X..XX.", ".XX.X.XX..", "..XXXXX...", "....X....."],
}


def _w(name, s):
    os.makedirs(OUT, exist_ok=True)
    open(os.path.join(OUT, name), 'w', encoding='utf-8').write(s)


def e(t):
    return html.escape(t)


def nav(key, label, col=CY):
    wd = 40 + len(label) * 13
    _w(f'nav-{key}.svg', f'''<svg xmlns="http://www.w3.org/2000/svg" width="{wd}" height="44" viewBox="0 0 {wd} 44">{DEFS}
<rect x="1.5" y="1.5" width="{wd-3}" height="41" rx="8" fill="url(#bg)" stroke="{col}" stroke-width="2"/>
<rect x="1.5" y="1.5" width="{wd-3}" height="41" rx="8" fill="url(#px)"/>
<rect x="8" y="35" width="{wd-16}" height="2" fill="{col}" opacity=".6"><animate attributeName="opacity" values=".2;.9;.2" dur="2.4s" repeatCount="indefinite"/></rect>
<text x="{wd/2}" y="27" text-anchor="middle" {FONT} font-size="15" font-weight="700" fill="{INK}" letter-spacing="2">{e(label)}</text></svg>''')


def section(fn, num, title, sub):
    _w(fn, f'''<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="96" viewBox="0 0 1000 96">{DEFS}
<rect width="1000" height="96" rx="12" fill="url(#bg)"/><rect width="1000" height="96" rx="12" fill="url(#px)"/>
<text x="28" y="62" {FONT} font-size="44" font-weight="800" fill="url(#g)" filter="url(#glow)">{num}</text>
<text x="112" y="46" {FONT} font-size="24" font-weight="800" fill="{INK}" letter-spacing="3">{e(title)}</text>
<text x="112" y="72" {FONT} font-size="14" fill="{CY}" opacity=".85">// {e(sub)}</text>
<rect x="112" y="84" width="860" height="2" fill="url(#g)" opacity=".7"/>
<rect x="112" y="82" width="40" height="6" rx="3" fill="{SU}" filter="url(#glow)"><animate attributeName="x" values="112;932;112" dur="6s" repeatCount="indefinite"/></rect>
<circle cx="965" cy="30" r="5" fill="{GR}"><animate attributeName="opacity" values="1;.25;1" dur="1.6s" repeatCount="indefinite"/></circle>
</svg>''')


def pulse(fn='pulse.svg'):
    p = 'M0 11 H380 L395 3 L410 19 L425 7 L440 15 L455 11 H1000'
    _w(fn, f'''<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="22" viewBox="0 0 1000 22">{DEFS}
<path d="{p}" fill="none" stroke="url(#g)" stroke-width="2"/>
<circle r="4" fill="{SU}" filter="url(#glow)"><animateMotion dur="4s" repeatCount="indefinite" path="{p}"/></circle></svg>''')


def ticker(fn, items, tag='LIVE'):
    seg = e('   ◆   '.join(items) + '   ◆   ')
    _w(fn, f'''<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="40" viewBox="0 0 1000 40">{DEFS}
<rect width="1000" height="40" rx="8" fill="url(#bg)" stroke="{CY}" stroke-opacity=".35"/>
<clipPath id="c"><rect x="120" y="0" width="870" height="40"/></clipPath>
<rect x="8" y="8" width="104" height="24" rx="5" fill="{CO}"/><text x="60" y="25" text-anchor="middle" {FONT} font-size="12" font-weight="800" fill="{MID}">{e(tag)}</text>
<g clip-path="url(#c)"><text y="26" {FONT} font-size="14" fill="{INK}">
<tspan x="0">{seg}{seg}</tspan>
<animate attributeName="x" from="130" to="-1900" dur="28s" repeatCount="indefinite"/></text></g></svg>''')


def pipeline(fn, labels, subs):
    n = len(labels); xs = [90 + i * (820 / (n - 1)) for i in range(n)]
    nodes = ''
    for i, (x, l, s) in enumerate(zip(xs, labels, subs)):
        col = [CY, VI, SU, CO, CY, SU][i % 6]
        nodes += f'''<g><rect x="{x-62}" y="70" width="124" height="74" rx="10" fill="url(#bg)" stroke="{col}" stroke-width="2"><animate attributeName="stroke-opacity" values=".3;1;.3" dur="{n*0.8}s" begin="{i*0.8}s" repeatCount="indefinite"/></rect>
<text x="{x}" y="100" text-anchor="middle" {FONT} font-size="13" font-weight="800" fill="{INK}">{e(l)}</text>
<text x="{x}" y="122" text-anchor="middle" {FONT} font-size="10.5" fill="{col}">{e(s)}</text>
<text x="{x}" y="58" text-anchor="middle" {FONT} font-size="11" fill="{INK}" opacity=".5">0{i+1}</text></g>'''
    path = 'M' + ' L'.join(f'{x} 107' for x in xs)
    _w(fn, f'''<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="170" viewBox="0 0 1000 170">{DEFS}
<rect width="1000" height="170" rx="14" fill="url(#bg)"/><rect width="1000" height="170" rx="14" fill="url(#px)"/>
<path d="{path}" stroke="{CY}" stroke-opacity=".8" stroke-width="3" stroke-dasharray="6 6" fill="none"><animate attributeName="stroke-dashoffset" from="24" to="0" dur="1s" repeatCount="indefinite"/></path>
{nodes}
<circle r="6" fill="{SU}" filter="url(#glow)"><animateMotion dur="{n*0.8}s" repeatCount="indefinite" path="{path}"/></circle></svg>''')


def stats(fn, cards):
    g = ''
    for i, (big, small, col) in enumerate(cards):
        x = 10 + i * 247
        g += f'''<rect x="{x}" y="10" width="233" height="110" rx="12" fill="url(#bg)" stroke="{col}" stroke-width="2"/>
<rect x="{x}" y="10" width="233" height="110" rx="12" fill="url(#px)"/>
<text x="{x+116}" y="66" text-anchor="middle" {FONT} font-size="32" font-weight="800" fill="{col}" filter="url(#glow)">{e(big)}</text>
<text x="{x+116}" y="96" text-anchor="middle" {FONT} font-size="12" fill="{INK}" letter-spacing="1.5">{e(small)}</text>'''
    _w(fn, f'<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="130" viewBox="0 0 1000 130">{DEFS}{g}</svg>')


def card(fn, icon, title, lines, col):
    px = ''.join(f'<rect x="{30+c*7}" y="{36+r*7}" width="7" height="7" fill="{col}"/>' for r, row in enumerate(ICONS[icon]) for c, ch in enumerate(row) if ch == 'X')
    t = ''.join(f'<text x="128" y="{88+i*22}" {FONT} font-size="13.5" fill="{INK}" opacity=".85">{e(l)}</text>' for i, l in enumerate(lines))
    _w(fn, f'''<svg xmlns="http://www.w3.org/2000/svg" width="480" height="170" viewBox="0 0 480 170">{DEFS}
<rect x="1.5" y="1.5" width="477" height="167" rx="14" fill="url(#bg)" stroke="{col}" stroke-width="2"/><rect x="1.5" y="1.5" width="477" height="167" rx="14" fill="url(#px)"/>
<g filter="url(#glow)">{px}<animate attributeName="opacity" values="1;.6;1" dur="3s" repeatCount="indefinite"/></g>
<text x="128" y="54" {FONT} font-size="19" font-weight="800" fill="{col}" letter-spacing="1">{e(title)}</text>{t}</svg>''')


def badge(label, msg, col, logo=None):
    import urllib.parse as u
    s = f'https://img.shields.io/badge/{u.quote(label, safe="")}-{u.quote(msg, safe="")}-{col}?style=for-the-badge&labelColor=07132D'
    if logo:
        s += f'&logo={logo}&logoColor=white'
    return s


def wrap(text, width=33):
    out, cur = [], ''
    for w in text.split():
        if len(cur) + len(w) + (1 if cur else 0) > width:
            out.append(cur); cur = w
        else:
            cur = (cur + ' ' + w).strip()
    if cur:
        out.append(cur)
    return out[:3]
