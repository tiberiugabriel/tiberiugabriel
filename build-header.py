"""Build the animated header cards for the GitHub profile README.

Run: python3 build-header.py
Writes assets/header-dark.svg and assets/header-light.svg next to this file.
GitHub renders SVG through <img>: CSS animations work, scripts do not.
"""

import math
import random
from pathlib import Path
from xml.sax.saxutils import escape

HERE = Path(__file__).parent
ICON = (HERE / "assets/tg-icon.svg").read_text()

THEMES = {
    "dark": dict(bg="#131413", fg="#f1e9d6", muted="#8a8f98", accent="#3ccb8e", border="#262826"),
    "light": dict(bg="#f7f5ef", fg="#131413", muted="#5d626b", accent="#1f9d68", border="#e2ded3"),
}

INFO = [
    ("Role", "Full-stack developer"),
    ("Stack", "Next.js, React, Astro, WordPress"),
    ("Data", "PostgreSQL, Supabase, Prisma"),
    ("AI", "Claude, my development partner"),
    ("Builds", "Web apps, SaaS, stores, automation"),
    ("Uptime", "10+ years, 30+ projects shipped"),
    ("Based", "Romania, working remote"),
]

W, H = 900, 330
PAD = 40
GLYPHS = " .:-=+*#"

# Dither field on the right: the same flowing bands as the hero on
# tiberiugabriel.com. It bleeds off the top, bottom and right edges and
# fades out only toward the text on the left.
CELL_W, CELL_H = 7.22, 12.0
FIELD_X = 430
FIELD_COLS = math.ceil((W - FIELD_X) / CELL_W) + 1
FIELD_ROWS = math.ceil(H / CELL_H) + 1


def field_rows() -> list[str]:
    rnd = random.Random(7)
    grid = [[rnd.random() for _ in range(12)] for _ in range(12)]

    def noise(x: float, y: float) -> float:
        x0, y0 = int(x), int(y)
        fx, fy = x - x0, y - y0
        sx, sy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
        a = grid[y0 % 12][x0 % 12] + (grid[y0 % 12][(x0 + 1) % 12] - grid[y0 % 12][x0 % 12]) * sx
        b = grid[(y0 + 1) % 12][x0 % 12] + (grid[(y0 + 1) % 12][(x0 + 1) % 12] - grid[(y0 + 1) % 12][x0 % 12]) * sx
        return a + (b - a) * sy

    rows = []
    for y in range(FIELD_ROWS):
        line = ""
        for x in range(FIELD_COLS):
            warp = 3.2 * noise(x / 9, y / 6)
            band = 0.5 + 0.5 * math.sin(x * 0.16 - y * 0.42 + warp)
            v = band**1.6 * (0.55 + 0.45 * noise(x / 4, y / 3))
            # Fade toward the text side only.
            t = min(1.0, x / 18)
            v *= t * t * (3 - 2 * t)
            line += GLYPHS[min(len(GLYPHS) - 1, int(v * len(GLYPHS) * 1.15))]
        rows.append(line.rstrip())
    return rows


def icon(x: float, y: float, size: float) -> str:
    body = ICON.split(">", 1)[1].rsplit("</svg>", 1)[0]
    return f'<svg x="{x}" y="{y}" width="{size}" height="{size * 586 / 676:.1f}" viewBox="0 0 676 586">{body}</svg>'


def build(theme: str) -> str:
    c = THEMES[theme]
    o = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" '
        f'aria-label="Tiberiu Gabriel, full-stack developer. Next.js, React, Astro, WordPress. Claude as development partner.">',
        f"""<style>
text{{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;white-space:pre}}
.a{{fill:{c['accent']}}} .f{{fill:{c['fg']}}} .m{{fill:{c['muted']}}}
.r{{opacity:0;animation:in .5s ease-out forwards}}
.fd{{opacity:0;animation:fd 1.2s ease-out forwards}}
.scan{{animation:scan 7s 2s ease-in-out infinite}}
.cur{{animation:blink 1s steps(1) infinite}}
@keyframes in{{from{{opacity:0;transform:translateX(-6px)}}to{{opacity:1;transform:none}}}}
@keyframes fd{{to{{opacity:var(--o)}}}}
@keyframes scan{{0%{{transform:translateX(0);opacity:0}}10%{{opacity:1}}70%{{opacity:1}}80%,100%{{transform:translateX({W - FIELD_X + 60}px);opacity:0}}}}
@keyframes blink{{50%{{opacity:0}}}}
@media (prefers-reduced-motion:reduce){{.r{{animation:none;opacity:1}}.fd{{animation:none;opacity:var(--o)}}.scan,.cur{{animation:none}}.scan{{opacity:0}}}}
</style>""",
        f'<defs><linearGradient id="g" x1="0" x2="1"><stop offset="0" stop-color="{c["bg"]}" stop-opacity="0"/>'
        f'<stop offset=".5" stop-color="{c["accent"]}" stop-opacity=".22"/><stop offset="1" stop-color="{c["bg"]}" stop-opacity="0"/></linearGradient>'
        f'<clipPath id="card"><rect width="{W}" height="{H}" rx="14"/></clipPath></defs>',
        f'<rect width="{W}" height="{H}" rx="14" fill="{c["bg"]}" stroke="{c["border"]}"/>',
        '<g clip-path="url(#card)">',
    ]

    # Field: denser glyphs get more opacity, so the noise reads as depth.
    top = CELL_H * 0.75
    o.append(f'<g class="a" font-size="12">')
    for i, row in enumerate(field_rows()):
        o.append(
            f'<text class="fd" style="--o:{0.55 if theme == "dark" else 0.7};animation-delay:{0.3 + i * 0.04:.2f}s" '
            f'x="{FIELD_X}" y="{top + i * CELL_H:.1f}">{escape(row)}</text>'
        )
    o.append("</g>")
    o.append(f'<rect class="scan" x="{FIELD_X - 60}" y="0" width="60" height="{H}" fill="url(#g)"/>')
    o.append("</g>")

    # Title row: small mark, then the handle.
    o.append(f'<g class="r" style="animation-delay:.1s">{icon(PAD, PAD - 4, 26)}</g>')
    o.append(
        f'<text class="r" style="animation-delay:.2s" x="{PAD + 38}" y="{PAD + 15}" font-size="18" font-weight="700">'
        f'<tspan class="f">tiberiu</tspan><tspan class="m">@</tspan><tspan class="a">gabriel</tspan></text>'
    )
    o.append(f'<text class="r m" style="animation-delay:.3s" x="{PAD}" y="{PAD + 44}" font-size="14">{"-" * 15}</text>')

    y, d = PAD + 72, 0.45
    for key, value in INFO:
        o.append(
            f'<text class="r" style="animation-delay:{d:.2f}s" x="{PAD}" y="{y}" font-size="14">'
            f'<tspan class="a" font-weight="700">{escape(key)}</tspan><tspan class="m">: </tspan>'
            f'<tspan class="f">{escape(value)}</tspan></text>'
        )
        y += 24
        d += 0.1

    o.append(
        f'<text class="r m" style="animation-delay:{d + 0.2:.2f}s" x="{PAD}" y="{H - PAD + 6}" font-size="14">'
        f'<tspan class="a">$</tspan> open tiberiugabriel.com<tspan class="cur a"> _</tspan></text>'
    )
    o.append("</svg>")
    return "\n".join(o)


if __name__ == "__main__":
    out = HERE / "assets"
    out.mkdir(exist_ok=True)
    for name in THEMES:
        (out / f"header-{name}.svg").write_text(build(name))
    print("ok")
