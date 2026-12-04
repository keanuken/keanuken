"""Generate editorial SVG assets for the GitHub profile README (light + dark).

Setup (once):
  pip install fonttools brotli
  mkdir fonts && cd fonts && npm pack @fontsource/inter-tight @fontsource/jetbrains-mono \
    && for f in *.tgz; do mkdir -p "${f%.tgz}" && tar xzf "$f" -C "${f%.tgz}"; done
Run:
  python3 generate_assets.py assets
"""
import base64, glob, io, os, sys
from fontTools.ttLib import TTFont
from fontTools import subset

FONT_DIR = os.path.join(os.path.dirname(__file__), "fonts")
OUT = sys.argv[1] if len(sys.argv) > 1 else "out"
os.makedirs(OUT, exist_ok=True)

CHARS = "".join(chr(c) for c in range(0x20, 0x7F)) + "°′″·—©×"


def font_b64(name):
    path = glob.glob(f"{FONT_DIR}/*/package/files/{name}")[0]
    f = TTFont(path)
    opts = subset.Options()
    opts.flavor = "woff2"
    opts.layout_features = ["kern", "liga"]
    s = subset.Subsetter(opts)
    s.populate(text=CHARS)
    s.subset(f)
    f.flavor = "woff2"
    buf = io.BytesIO()
    f.save(buf)
    return base64.b64encode(buf.getvalue()).decode()


FONTS = {
    ("Display", 900): font_b64("inter-tight-latin-900-normal.woff2"),
    ("Mono", 400): font_b64("jetbrains-mono-latin-400-normal.woff2"),
    ("Mono", 500): font_b64("jetbrains-mono-latin-500-normal.woff2"),
}


def font_css(which):
    out = []
    for (fam, w), b in FONTS.items():
        if fam in which:
            out.append(
                f"@font-face{{font-family:'{fam}';font-weight:{w};"
                f"src:url(data:font/woff2;base64,{b}) format('woff2');}}"
            )
    return "".join(out)


THEMES = {
    "light": dict(bg="#F3F1EC", ink="#141414", mute="#8B877F", faint="#D9D5CC",
                  side="#E6E2D9", accent="#FF3D00"),
    "dark": dict(bg="#111111", ink="#ECE9E2", mute="#7A766F", faint="#2C2B29",
                 side="#1B1B1A", accent="#FF5722"),
}

BASE_CSS = """
.d{font-family:'Display','Inter','Helvetica Neue',Arial,sans-serif;font-weight:900}
.m{font-family:'Mono','JetBrains Mono',ui-monospace,Menlo,monospace;font-weight:400}
.mb{font-family:'Mono','JetBrains Mono',ui-monospace,Menlo,monospace;font-weight:500}
@media (prefers-reduced-motion: reduce){*{animation:none!important}}
"""


def crop_marks(W, H, c, m=18, l=14):
    p = []
    for x, y, dx, dy in [(m, m, 1, 1), (W - m, m, -1, 1), (m, H - m, 1, -1), (W - m, H - m, -1, -1)]:
        p.append(f"M{x} {y + dy * l}V{y}H{x + dx * l}")
    return f'<path d="{" ".join(p)}" fill="none" stroke="{c}" stroke-width="1"/>'


def reg_mark(x, y, c, r=9):
    return (f'<g stroke="{c}" stroke-width="1" fill="none"><circle cx="{x}" cy="{y}" r="{r}"/>'
            f'<path d="M{x - r - 5} {y}H{x + r + 5}M{x} {y - r - 5}V{y + r + 5}"/></g>')


# ---------------------------------------------------------------- header
def iso(cx, cy, w, h, u, v):
    return (cx + (u - v) * w / 2, cy + (u + v) * h / 2)


def pts(ps):
    return " ".join(f"{x:.1f},{y:.1f}" for x, y in ps)


def layer(i, cx, cy, w, h, t, T, label, sub):
    top = [(cx, cy - h), (cx + w, cy), (cx, cy + h), (cx - w, cy)]
    left = [(cx - w, cy), (cx, cy + h), (cx, cy + h + t), (cx - w, cy + t)]
    right = [(cx + w, cy), (cx, cy + h), (cx, cy + h + t), (cx + w, cy + t)]
    g = [f'<g>']
    g.append(f'<polygon points="{pts(left)}" fill="{T["side"]}" stroke="{T["ink"]}" stroke-width="1.2"/>')
    g.append(f'<polygon points="{pts(right)}" fill="{T["faint"]}" stroke="{T["ink"]}" stroke-width="1.2"/>')
    g.append(f'<polygon points="{pts(top)}" fill="{T["bg"]}" stroke="{T["ink"]}" stroke-width="1.2"/>')

    def line(a, b, sw=0.8, c=None, extra=""):
        return (f'<line x1="{a[0]:.1f}" y1="{a[1]:.1f}" x2="{b[0]:.1f}" y2="{b[1]:.1f}" '
                f'stroke="{c or T["mute"]}" stroke-width="{sw}"{extra}/>')

    P = lambda u, v: iso(cx, cy, w, h, u, v)
    if i == 0:  # interface: endpoints grid
        for u in (-0.5, 0, 0.5):
            for v in (-0.5, 0, 0.5):
                q = [P(u - .12, v - .12), P(u + .12, v - .12), P(u + .12, v + .12), P(u - .12, v + .12)]
                g.append(f'<polygon points="{pts(q)}" fill="none" stroke="{T["ink"]}" stroke-width="0.9"/>')
    elif i == 1:  # domain: rule flow
        path = [P(-.75, -.5), P(.0, -.5), P(.0, .0), P(-.5, .0), P(-.5, .5), P(.6, .5)]
        d = "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in path)
        g.append(f'<path d="{d}" fill="none" stroke="{T["ink"]}" stroke-width="1"/>')
        for p in path:
            g.append(f'<circle cx="{p[0]:.1f}" cy="{p[1]:.1f}" r="2.4" fill="{T["bg"]}" stroke="{T["ink"]}" stroke-width="1"/>')
    elif i == 2:  # persistence: table grid
        for k in range(1, 6):
            u = -1 + k * 2 / 6
            g.append(line(P(u, -1), P(u, 1)))
        for k in range(1, 3):
            v = -1 + k * 2 / 3
            g.append(line(P(-1, v), P(1, v)))
        hdr = [P(-1, -1), P(1, -1), P(1, -1 + 2 / 3), P(-1, -1 + 2 / 3)]
        g.append(f'<polygon points="{pts(hdr)}" fill="{T["ink"]}" opacity=".08"/>')
    elif i == 3:  # runtime: containers
        boxes = [(u, v) for u in (-0.55, 0.0, 0.55) for v in (-0.45, 0.4)]
        for u, v in sorted(boxes, key=lambda b: b[0] + b[1]):
            b = 0.19
            q = [P(u - b, v - b), P(u + b, v - b), P(u + b, v + b), P(u - b, v + b)]
            q2 = [(x, y - 10) for x, y in q]
            sw = 'stroke="%s" stroke-width="0.9" stroke-linejoin="round"' % T["ink"]
            g.append(f'<polygon points="{pts([q[3], q[2], q2[2], q2[3]])}" fill="{T["side"]}" {sw}/>')
            g.append(f'<polygon points="{pts([q[1], q[2], q2[2], q2[1]])}" fill="{T["faint"]}" {sw}/>')
            g.append(f'<polygon points="{pts(q2)}" fill="{T["bg"]}" {sw}/>')
    # leader + label
    rx, ry = cx + w, cy
    lx = 956
    g.append(f'<path d="M{rx + 6} {ry}H{lx - 8}" stroke="{T["ink"]}" stroke-width="0.8"/>')
    g.append(f'<circle cx="{rx}" cy="{ry}" r="2.5" fill="{T["ink"]}"/>')
    g.append(f'<text x="{lx}" y="{ry - 3}" class="mb" font-size="14" letter-spacing="1" fill="{T["ink"]}">'
             f'<tspan class="n{i}" fill="{T["mute"]}">0{i + 1}</tspan>  {label}</text>')
    g.append(f'<text x="{lx}" y="{ry + 17}" class="m" font-size="13.5" fill="{T["mute"]}">{sub}</text>')
    g.append('</g>')
    return "\n".join(g)


def header(theme):
    T = THEMES[theme]
    W, H = 1200, 620
    cx, w, h, t = 820, 118, 59, 12
    ys = [178, 270, 362, 454]
    labels = [("INTERFACE", "REST APIs · HTTP"),
              ("DOMAIN", "Business rules · Flows"),
              ("PERSISTENCE", "PostgreSQL · SQL Server"),
              ("RUNTIME", "Linux · Docker · K8s")]
    D = 7.2  # seconds per cycle
    # keyframes: packet drops and rests on each layer top, finally commits on PERSISTENCE
    stops = [(0, 92, 0), (10, ys[0] - h, 1), (22, ys[0] - h, 1), (32, ys[1] - h, 1), (44, ys[1] - h, 1),
             (54, ys[2] - h, 1), (78, ys[2] - h, 1), (84, ys[2] - h, 0), (100, ys[2] - h, 0)]
    kf = " ".join(f"{p}%{{transform:translateY({y}px);opacity:{o}}}" for p, y, o in stops)
    css = BASE_CSS + f"""
@keyframes drop{{{kf}}}
.pk{{animation:drop {D}s cubic-bezier(.6,0,.3,1) infinite}}
@keyframes ping{{0%,100%{{opacity:0;transform:scale(.6)}}6%{{opacity:1}}20%{{opacity:0;transform:scale(1.25)}}}}
.r{{transform-box:fill-box;transform-origin:center;opacity:0;animation:ping {D}s ease-out infinite}}
.r0{{animation-delay:{D * .10:.2f}s}}.r1{{animation-delay:{D * .32:.2f}s}}.r2{{animation-delay:{D * .54:.2f}s}}
@keyframes hl{{0%,100%{{fill:{T['mute']}}}4%,30%{{fill:{T['accent']}}}}}
.n0{{animation:hl {D}s infinite {D * .10:.2f}s}}.n1{{animation:hl {D}s infinite {D * .32:.2f}s}}.n2{{animation:hl {D}s infinite {D * .54:.2f}s}}
@keyframes cm{{0%,53%{{opacity:0}}56%,80%{{opacity:1}}86%,100%{{opacity:0}}}}
.cm{{animation:cm {D}s infinite}}
@keyframes blink{{0%,60%{{opacity:1}}61%,100%{{opacity:.15}}}}
.bl{{animation:blink 1.6s steps(1) infinite}}
@keyframes trace{{from{{stroke-dashoffset:0}}to{{stroke-dashoffset:-600}}}}
.tr{{stroke-dasharray:300 300;animation:trace 6s linear infinite}}
"""
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" '
         f'aria-label="Keanu JP. — Backend Engineering, Bandung, Indonesia">',
         f'<style>{font_css(("Display", "Mono"))}{css}</style>',
         f'<rect width="{W}" height="{H}" fill="{T["bg"]}"/>',
         crop_marks(W, H, T["mute"])]

    # top rail
    o.append(f'<g class="m" font-size="14" letter-spacing="1.4" fill="{T["ink"]}">'
             f'<text x="48" y="58">KEANU JALER PANGESTU</text>'
             f'<text x="600" y="58" text-anchor="middle">INDEX N°01 — BACKEND</text>'
             f'<text x="1152" y="58" text-anchor="end">06°55′S  107°36′E</text></g>')
    o.append(f'<path d="M48 74H1152" stroke="{T["ink"]}" stroke-width="1.5"/>')
    # ruler ticks under rail
    ticks = "".join(f"M{48 + k * 12} 74v{8 if k % 10 == 0 else 4}" for k in range(0, 93))
    o.append(f'<path d="{ticks}" stroke="{T["ink"]}" stroke-width="0.8"/>')

    # masthead
    o.append(f'<text x="40" y="250" class="d" font-size="174" letter-spacing="-7" fill="{T["ink"]}">KEANU</text>')
    o.append(f'<text x="40" y="420" class="d" font-size="174" letter-spacing="-7" fill="{T["ink"]}">JP<tspan fill="{T["accent"]}">.</tspan></text>')
    # small marginalia next to JP.
    o.append(f'<g class="m" font-size="13.5" fill="{T["mute"]}">'
             + "".join(f'<text x="346" y="{322 + k * 21}"><tspan fill="{T["ink"]}">{a}</tspan><tspan x="406">{b}</tspan></text>'
                       for k, (a, b) in enumerate([("ROLE", "Back End Developer"), ("AT", "PT Data Integrasi Inovasi"),
                                                   ("STACK", "Node.js / PostgreSQL"), ("PREV", "Fintech · KPSG")]))
             + '</g>')
    o.append(f'<path d="M346 296h24" stroke="{T["accent"]}" stroke-width="2"/>')

    # role block
    o.append(f'<path d="M48 470H600" stroke="{T["ink"]}" stroke-width="1.5"/>')
    o.append(f'<text x="48" y="500" class="mb" font-size="17" letter-spacing="3" fill="{T["ink"]}">BACKEND ENGINEERING</text>')
    o.append(f'<text x="600" y="500" class="m" font-size="14" text-anchor="end" fill="{T["mute"]}">Bandung, Indonesia</text>')
    o.append(f'<text x="48" y="528" class="m" font-size="14" fill="{T["mute"]}">Databases, transactions &amp; production reliability.</text>')

    # figure plate
    o.append(f'<path d="M650 96V536" stroke="{T["faint"]}" stroke-width="1"/>')
    o.append(f'<text x="956" y="108" class="mb" font-size="13.5" letter-spacing="1.4" fill="{T["ink"]}">FIG. 01</text>')
    o.append(f'<text x="956" y="127" class="m" font-size="13" fill="{T["mute"]}">Exploded view of</text>')
    o.append(f'<text x="956" y="144" class="m" font-size="13" fill="{T["mute"]}">one transaction.</text>')
    o.append(reg_mark(1132, 116, T["mute"]))
    # axis
    o.append(f'<path d="M{cx} 92V{ys[-1] + h + t + 22}" stroke="{T["mute"]}" stroke-width="0.8" stroke-dasharray="2 4"/>')
    for i in reversed(range(4)):
        o.append(layer(i, cx, ys[i], w, h, t, T, *labels[i]))
    # ping rings
    for i in range(3):
        cy = ys[i]
        q = [(cx, cy - h), (cx + w, cy), (cx, cy + h), (cx - w, cy)]
        o.append(f'<polygon class="r r{i}" points="{pts(q)}" fill="none" stroke="{T["accent"]}" stroke-width="1.6"/>')
    # commit tag
    o.append(f'<g class="cm"><path d="M{cx - w - 8} {ys[2]}H{cx - w - 26}" stroke="{T["accent"]}" stroke-width="1.2"/>'
             f'<text x="{cx - w - 32}" y="{ys[2] + 4}" text-anchor="end" class="mb" font-size="13.5" letter-spacing="1.4" fill="{T["accent"]}">COMMIT</text></g>')
    # packet (re-drawn on top so it passes "through" layers)
    o.append(f'<g class="pk"><polygon points="{pts([(cx, -9), (cx + 9, -4.5), (cx, 0), (cx - 9, -4.5)])}" fill="{T["accent"]}"/>'
             f'<path d="M{cx} -9V-34" stroke="{T["accent"]}" stroke-width="1.4"/></g>')

    # bottom strip
    o.append(f'<path d="M48 556H1152" stroke="{T["ink"]}" stroke-width="1.5"/>')
    o.append(f'<circle class="bl" cx="54" cy="584" r="5" fill="{T["accent"]}"/>')
    o.append(f'<text x="68" y="588" class="mb" font-size="14" letter-spacing="1.4" fill="{T["ink"]}">ON CALL — PRODUCTION</text>')
    # heartbeat
    hb, x = [], 300.0
    import math
    for k in range(48):
        base = 584
        if k % 12 == 6:
            hb += [(x, base), (x + 4, base - 16), (x + 8, base + 9), (x + 12, base)]
            x += 12
        else:
            hb.append((x, base + 1.5 * math.sin(k * 1.7)))
            x += 11
    d = "M" + " L".join(f"{a:.1f} {b:.1f}" for a, b in hb if a < 820)
    o.append(f'<path d="{d}" fill="none" stroke="{T["faint"]}" stroke-width="1.2"/>')
    o.append(f'<path class="tr" d="{d}" fill="none" stroke="{T["ink"]}" stroke-width="1.2"/>')
    o.append(f'<text x="1152" y="588" class="m" font-size="14" letter-spacing="1.4" text-anchor="end" fill="{T["mute"]}">GITHUB.COM/KEANUKEN</text>')
    o.append("</svg>")
    return "\n".join(o)


# ---------------------------------------------------------------- ticker
def ticker(theme):
    T = THEMES[theme]
    W, H = 1200, 68
    words = ["HEALTHCARE SYSTEMS", "FINANCIAL TECHNOLOGY", "ENTERPRISE APPLICATIONS",
             "REST APIs", "POSTGRESQL", "SQL SERVER", "INCIDENT RESPONSE", "DATA INTEGRITY"]
    fs, ls, gap = 19, 2.4, 52
    cw = fs * 0.6 + ls
    items, x = [], 0.0
    for wd in words:
        items.append((x, wd))
        x += len(wd) * cw + gap
    period = x
    css = BASE_CSS + f"@keyframes mv{{from{{transform:translateX(0)}}to{{transform:translateX(-{period:.1f}px)}}}}.mv{{animation:mv 40s linear infinite}}"
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="Healthcare systems, financial technology, enterprise applications">',
         f'<style>{font_css(("Mono",))}{css}</style>',
         f'<rect width="{W}" height="{H}" fill="{T["ink"]}"/>', '<g class="mv">']
    rep = 0
    while rep * period < W + period:
        for x0, wd in items:
            X = x0 + rep * period + 24
            o.append(f'<text x="{X:.1f}" y="41" class="mb" font-size="{fs}" letter-spacing="{ls}" fill="{T["bg"]}">{wd}</text>')
            sx = X + len(wd) * cw - ls + gap / 2 - 4
            o.append(f'<rect x="{sx:.1f}" y="30" width="8" height="8" fill="{T["accent"]}" transform="rotate(45 {sx + 4:.1f} 34)"/>')
        rep += 1
    o.append("</g></svg>")
    return "\n".join(o)


# ---------------------------------------------------------------- footer
def footer(theme):
    T = THEMES[theme]
    W, H = 1200, 230
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="End of index">',
         f'<style>{font_css(("Display", "Mono"))}{BASE_CSS}</style>',
         f'<rect width="{W}" height="{H}" fill="{T["bg"]}"/>', crop_marks(W, H, T["mute"]),
         f'<path d="M48 52H1152" stroke="{T["ink"]}" stroke-width="1.5"/>',
         f'<text x="48" y="84" class="mb" font-size="14" letter-spacing="1.4" fill="{T["ink"]}">COLOPHON</text>',
         f'<g class="m" font-size="14" fill="{T["mute"]}"><text x="48" y="108">Set in Inter Tight &amp; JetBrains Mono.</text>'
         f'<text x="48" y="128">Illustrated in plain SVG + CSS.</text>'
         f'<text x="48" y="148">Bandung, Indonesia — 2026.</text></g>',
         f'<text x="1152" y="186" class="d" font-size="104" letter-spacing="-4" text-anchor="end" fill="{T["ink"]}">END OF INDEX<tspan fill="{T["accent"]}">.</tspan></text>',
         "</svg>"]
    return "\n".join(o)


for th in THEMES:
    for name, fn in [("header", header), ("ticker", ticker), ("footer", footer)]:
        with open(f"{OUT}/{name}-{th}.svg", "w") as f:
            f.write(fn(th))
print("ok", os.listdir(OUT))
