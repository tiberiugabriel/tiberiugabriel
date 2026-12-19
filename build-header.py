"""Build the animated header and link cards for the GitHub profile README.

Run: python3 build-header.py
Writes assets/header-dark.svg and assets/header-light.svg next to this file.
GitHub renders SVG through <img>: CSS animations work, scripts do not.
"""

import hashlib
import math
import re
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


def field_rows(cols: int = 0, rows_n: int = 0, seed: int = 7, fade: int = 18, phase: float = 0.0) -> list[str]:
    cols, rows_n = cols or FIELD_COLS, rows_n or FIELD_ROWS
    rnd = random.Random(seed)
    grid = [[rnd.random() for _ in range(12)] for _ in range(12)]

    def noise(x: float, y: float) -> float:
        x0, y0 = int(x), int(y)
        fx, fy = x - x0, y - y0
        sx, sy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
        a = grid[y0 % 12][x0 % 12] + (grid[y0 % 12][(x0 + 1) % 12] - grid[y0 % 12][x0 % 12]) * sx
        b = grid[(y0 + 1) % 12][x0 % 12] + (grid[(y0 + 1) % 12][(x0 + 1) % 12] - grid[(y0 + 1) % 12][x0 % 12]) * sx
        return a + (b - a) * sy

    rows = []
    for y in range(rows_n):
        line = ""
        for x in range(cols):
            warp = 3.2 * noise(x / 9, y / 6)
            band = 0.5 + 0.5 * math.sin(x * 0.16 - y * 0.42 + warp + phase)
            v = band**1.6 * (0.55 + 0.45 * noise(x / 4, y / 3))
            # Fade toward the text side only.
            t = min(1.0, x / fade)
            v *= t * t * (3 - 2 * t)
            line += GLYPHS[min(len(GLYPHS) - 1, int(v * len(GLYPHS) * 1.15))]
        rows.append(line.rstrip())
    return rows


def icon(x: float, y: float, size: float) -> str:
    body = ICON.split(">", 1)[1].rsplit("</svg>", 1)[0]
    return f'<svg x="{x}" y="{y}" width="{size}" height="{size * 586 / 676:.1f}" viewBox="0 0 676 586">{body}</svg>'


def style(c: dict) -> str:
    return f"""<style>
text{{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;white-space:pre}}
.a{{fill:{c['accent']}}} .f{{fill:{c['fg']}}} .m{{fill:{c['muted']}}}
.r{{opacity:0;animation:in .5s ease-out forwards}}
.fd{{opacity:0;animation:fd 1.2s ease-out forwards}}
.fr{{opacity:0;animation:fr {WAVE_S}s linear infinite}}
.cur{{animation:blink 1s steps(1) infinite}}
@keyframes in{{from{{opacity:0;transform:translateX(-6px)}}to{{opacity:1;transform:none}}}}
@keyframes fd{{to{{opacity:var(--o)}}}}
@keyframes fr{{0%,{100 / WAVE_FRAMES:.3f}%{{opacity:1}}{100 / WAVE_FRAMES + 0.001:.3f}%,100%{{opacity:0}}}}
@keyframes blink{{50%{{opacity:0}}}}
@media (prefers-reduced-motion:reduce){{.r{{animation:none;opacity:1}}.fd{{animation:none;opacity:var(--o)}}.fr,.cur{{animation:none}}.fr0{{opacity:1}}}}
</style>"""


def defs(c: dict, w: float, h: float) -> str:
    return (
        f'<defs><clipPath id="card"><rect width="{w}" height="{h}" rx="14"/></clipPath></defs>'
    )


# Waves: the field is drawn as WAVE_FRAMES frames, each with the bands
# shifted a little further, and CSS shows one frame at a time. The last
# frame leads back into the first, so the loop has no seam.
WAVE_FRAMES, WAVE_S = 16, 4


def field(theme: str, x0: float, make_rows, delay: float = 0.3) -> list[str]:
    opacity = 0.55 if theme == "dark" else 0.7
    out = [f'<g class="a fd" font-size="12" style="--o:{opacity};animation-delay:{delay}s">']
    for k in range(WAVE_FRAMES):
        rows = make_rows(2 * math.pi * k / WAVE_FRAMES)
        lag = -k * WAVE_S / WAVE_FRAMES
        out.append(f'<g class="fr fr{k}" style="animation-delay:{lag:.2f}s">')
        for i, row in enumerate(rows):
            out.append(f'<text x="{x0}" y="{CELL_H * 0.75 + i * CELL_H:.1f}">{escape(row)}</text>')
        out.append("</g>")
    out.append("</g>")
    return out


# Link cards under the header: same card, same field, one per channel.
LINKS = [
    ("website", "~/web", "tiberiugabriel.com", 11),
    ("instagram", "~/instagram", "@tiberiugabriel", 23),
    ("linkedin", "~/linkedin", "in/tiberiugabriel", 37),
    ("email", "~/mail", "contact@tiberiugabriel.com", 51),
]
CARD_W, CARD_H, CARD_FIELD_X = 440, 84, 300


def build_link(theme: str, label: str, value: str, seed: int) -> str:
    c = THEMES[theme]
    cols = math.ceil((CARD_W - CARD_FIELD_X) / CELL_W) + 1
    n = math.ceil(CARD_H / CELL_H) + 1
    o = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{CARD_W}" height="{CARD_H}" viewBox="0 0 {CARD_W} {CARD_H}" role="img" aria-label="{escape(value)}">',
        style(c),
        defs(c, CARD_W, CARD_H),
        f'<rect width="{CARD_W}" height="{CARD_H}" rx="14" fill="{c["bg"]}" stroke="{c["border"]}"/>',
        '<g clip-path="url(#card)">',
        *field(theme, CARD_FIELD_X, lambda ph: field_rows(cols, n, seed, 12, ph), 0.2),
        "</g>",
        f'<text class="r a" style="animation-delay:.1s" x="22" y="34" font-size="12" font-weight="700">{escape(label)}</text>',
        f'<text class="r f" style="animation-delay:.2s" x="22" y="58" font-size="15" font-weight="700">{escape(value)}'
        f'<tspan class="a"> -&gt;</tspan></text>',
        "</svg>",
    ]
    return "\n".join(o)


def build(theme: str) -> str:
    c = THEMES[theme]
    o = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" '
        f'aria-label="Tiberiu Gabriel, full-stack developer. Next.js, React, Astro, WordPress. Claude as development partner.">',
        style(c),
        defs(c, W, H),
        f'<rect width="{W}" height="{H}" rx="14" fill="{c["bg"]}" stroke="{c["border"]}"/>',
        '<g clip-path="url(#card)">',
    ]

    o.extend(field(theme, FIELD_X, lambda ph: field_rows(phase=ph)))
    o.append("</g>")

    # Title row: small mark, then the handle.
    o.append(f'<g class="r" style="animation-delay:.1s">{icon(PAD, PAD - 4, 26)}</g>')
    o.append(
        f'<text class="r" style="animation-delay:.2s" x="{PAD + 38}" y="{PAD + 15}" font-size="18" font-weight="700">'
        f'<tspan class="f">tiberiu</tspan><tspan> </tspan><tspan class="a">gabriel</tspan></text>'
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
        for slug, label, value, seed in LINKS:
            (out / f"link-{slug}-{name}.svg").write_text(build_link(name, label, value, seed))
    # GitHub and browsers cache images by URL: stamp each asset URL in the
    # README with a content hash so a rebuilt SVG shows up right away.
    readme = HERE / "README.md"
    text = re.sub(
        r"\./(assets/[\w-]+\.svg)(\?v=\w+)?",
        lambda m: f"./{m.group(1)}?v={hashlib.sha1((HERE / m.group(1)).read_bytes()).hexdigest()[:8]}",
        readme.read_text(),
    )
    readme.write_text(text)
    print("ok")
