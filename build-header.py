"""Build the animated header and link cards for the GitHub profile README.

Run: python3 build-header.py
Writes assets/header-dark.svg and assets/header-light.svg next to this file.
GitHub renders SVG through <img>: CSS animations work, scripts do not.
"""

import base64
import hashlib
import math

from PIL import Image, ImageDraw, ImageFilter
import re
import random
from pathlib import Path
from xml.sax.saxutils import escape

HERE = Path(__file__).parent
ICON = (HERE / "assets/tg-icon.svg").read_text()
# Unbounded (OFL), the site's display face, subset to the letters of the
# name. Embedded as a data URI: GitHub's image proxy loads nothing else.
NAME_FONT = base64.b64encode((HERE / "assets/unbounded-name.woff2").read_bytes()).decode()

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


def diagonal(x: float, y: float, phase: float, noise) -> float:
    """Signal bands sliding diagonally, as on the site hero."""
    warp = 3.2 * noise(x / 9, y / 6)
    band = 0.5 + 0.5 * math.sin(x * 0.16 - y * 0.42 + warp + phase)
    return band**1.6 * (0.55 + 0.45 * noise(x / 4, y / 3))


def field_rows(
    cols: int = 0, rows_n: int = 0, seed: int = 7, fade: int = 18, phase: float = 0.0, pattern=None
) -> list[str]:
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
            v = (pattern or diagonal)(x, y, phase, noise)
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
@font-face{{font-family:Unbounded;font-weight:200 900;src:url(data:font/woff2;base64,{NAME_FONT}) format("woff2")}}
.name{{font-family:Unbounded,ui-sans-serif,system-ui,sans-serif}}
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


def defs(c: dict, w: float, h: float, x: float = 0) -> str:
    return f'<defs><clipPath id="card"><rect x="{x}" width="{w}" height="{h}" rx="14"/></clipPath></defs>'


# Waves: the field is drawn as WAVE_FRAMES frames, each with the bands
# shifted a little further, and CSS shows one frame at a time. The last
# frame leads back into the first, so the loop has no seam.
WAVE_FRAMES, WAVE_S = 16, 4


def field(theme: str, x0: float, make_rows, delay: float = 0.3, font: float = 12, cell_h: float = CELL_H) -> list[str]:
    opacity = 0.55 if theme == "dark" else 0.7
    out = [f'<g class="a fd" font-size="{font}" style="--o:{opacity};animation-delay:{delay}s">']
    for k in range(WAVE_FRAMES):
        rows = make_rows(2 * math.pi * k / WAVE_FRAMES)
        lag = -k * WAVE_S / WAVE_FRAMES
        out.append(f'<g class="fr fr{k}" style="animation-delay:{lag:.2f}s">')
        for i, row in enumerate(rows):
            out.append(f'<text x="{x0}" y="{cell_h * 0.75 + i * cell_h:.1f}">{escape(row)}</text>')
        out.append("</g>")
    out.append("</g>")
    return out


# Link cards under the header. Two cards side by side are exactly as wide
# as the header: each SVG is half the header (W / 2) and carries the gap
# on its inner side, so the README places them with no space between.
CARD_SVG_W, CARD_H, CARD_GAP = W // 2, 88, 6
CARD_W = CARD_SVG_W - CARD_GAP
CARD_FIELD_X = 270  # field start, from the card's left edge
# Cards use a finer grid than the header, so the icons read in glyphs.
CARD_FONT = 6
CARD_CW, CARD_CH = CARD_FONT * 0.6, CARD_FONT * 1.0
ICON_PX = 60  # icon box, in pixels
# The icon gets its own, finer glyph grid: more cells means smoother curves.
ICON_FONT = 4.2
ICON_CW, ICON_CH = ICON_FONT * 0.6, ICON_FONT * 1.0
ICON_RAMP = " .:-=+*#%@"

# Icons drawn with PIL in Lucide's 24-unit grid, then sampled into glyphs.
ICON_SCALE = 20


def _icon_image(name: str) -> Image.Image:
    k = ICON_SCALE
    img = Image.new("L", (24 * k, 24 * k), 0)
    d = ImageDraw.Draw(img)
    sw = int(2.0 * k)

    def box(x0, y0, x1, y1):
        return [x0 * k, y0 * k, x1 * k, y1 * k]

    if name == "globe":
        d.ellipse(box(2, 2, 22, 22), outline=255, width=sw)
        d.ellipse(box(7.6, 2, 16.4, 22), outline=255, width=sw)
        d.line(box(2, 12, 22, 12), fill=255, width=sw)
    elif name == "instagram":
        d.rounded_rectangle(box(2, 2, 22, 22), radius=5.5 * k, outline=255, width=sw)
        d.ellipse(box(7.6, 7.6, 16.4, 16.4), outline=255, width=sw)
        d.ellipse(box(16.2, 5.2, 18.8, 7.8), fill=255)
    elif name == "linkedin":
        d.rectangle(box(2, 9, 6.4, 22), fill=255)
        d.ellipse(box(1.8, 1.8, 6.6, 6.6), fill=255)
        d.rectangle(box(9.6, 9, 14, 22), fill=255)
        d.pieslice(box(9.6, 8.6, 22.2, 21), 180, 360, fill=255)
        d.pieslice(box(14, 12.6, 17.8, 16.4), 180, 360, fill=0)
        d.rectangle(box(14, 14.5, 17.8, 22), fill=0)
        d.rectangle(box(17.8, 14.5, 22.2, 22), fill=255)
    elif name == "mail":
        d.rounded_rectangle(box(2, 4, 22, 20), radius=2.4 * k, outline=255, width=sw)
        d.line([2.8 * k, 6.8 * k, 12 * k, 12.6 * k, 21.2 * k, 6.8 * k], fill=255, width=sw, joint="curve")
    return img


def icon_glyphs(name: str, cols: int, rows: int) -> list[str]:
    """The icon as rows of glyphs, the ramp following the anti-aliased coverage."""
    img = _icon_image(name).resize((cols, rows), Image.LANCZOS)
    out = []
    for y in range(rows):
        line = ""
        for x in range(cols):
            v = img.getpixel((x, y)) / 255
            line += ICON_RAMP[min(len(ICON_RAMP) - 1, int(v * len(ICON_RAMP)))] if v > 0.06 else " "
        out.append(line.rstrip())
    return out


def icon_halo(name: str, cols: int, rows: int) -> set:
    """Field cells (relative to the icon box) that stay empty around the icon."""
    img = _icon_image(name).filter(ImageFilter.MaxFilter(3)).resize((cols, rows), Image.BOX)
    img = img.filter(ImageFilter.MaxFilter(3))
    return {(x, y) for y in range(rows) for x in range(cols) if img.getpixel((x, y)) > 20}


def ripples(cx: float, cy: float):
    """Rings that grow out from the icon."""

    def p(x, y, phase, noise):
        r = math.hypot((x - cx) * CELL_W, (y - cy) * CELL_H) / CELL_H
        return (0.5 + 0.5 * math.sin(r * 1.5 - phase)) ** 2 * (0.6 + 0.4 * noise(x / 3, y / 3))

    return p


def rising(x, y, phase, noise):
    """Columns that drift upward, each at its own offset."""
    return (0.5 + 0.5 * math.sin(y * 0.9 + phase + 6 * noise(x / 1.6, 3.5))) ** 2.2


def signal(cy: float):
    """An oscilloscope trace that runs to the right."""

    def p(x, y, phase, noise):
        trace = cy + 2.0 * math.sin(x * 0.42 - phase) + 0.7 * math.sin(x * 1.1 - 2 * phase)
        return max(0.0, 1 - abs(y - trace) / 1.4) ** 1.4 + 0.15 * noise(x / 3, y / 2)

    return p


# slug, label, value, side (left/right column), icon, wave pattern
LINKS = [
    ("website", "~/web", "tiberiugabriel.com", "left", "globe", "diagonal"),
    ("instagram", "~/instagram", "@tiberiugabriel", "right", "instagram", "ripples"),
    ("linkedin", "~/linkedin", "in/tiberiugabriel", "left", "linkedin", "rising"),
    ("email", "~/mail", "contact@tiberiugabriel.com", "right", "mail", "signal"),
]


def build_link(theme: str, label: str, value: str, side: str, icon_name: str, wave: str) -> str:
    c = THEMES[theme]
    ox = 0 if side == "left" else CARD_GAP
    fx = ox + CARD_FIELD_X
    cols = math.ceil((ox + CARD_W - fx) / CARD_CW) + 1
    n = math.ceil(CARD_H / CARD_CH) + 1

    # Icon box: right-aligned, centred vertically.
    ix = ox + CARD_W - 22 - ICON_PX
    iy = (CARD_H - ICON_PX) / 2
    # Field cells covered by the box, and the empty halo inside it.
    ic0, ir0 = round((ix - fx) / CARD_CW), round(iy / CARD_CH)
    icols, irows = round(ICON_PX / CARD_CW), round(ICON_PX / CARD_CH)
    halo = {(ic0 + x, ir0 + y) for (x, y) in icon_halo(icon_name, icols, irows)}

    # Wave patterns are tuned on the header grid; scale the fine cells back
    # to it so the waves keep their physical size.
    kx, ky = CARD_CW / CELL_W, CARD_CH / CELL_H
    cx, cy = (ic0 + icols / 2) * kx, (ir0 + irows / 2) * ky
    base = {"diagonal": diagonal, "ripples": ripples(cx, cy), "rising": rising, "signal": signal(cy)}[wave]

    def pattern(x, y, phase, noise):
        if (x, y) in halo:
            return 0.0
        return base(x * kx, y * ky, phase, noise)

    # The icon itself, on its finer grid, in the foreground colour.
    gcols, grows = round(ICON_PX / ICON_CW), round(ICON_PX / ICON_CH)
    icon_svg = [f'<g class="r f" font-size="{ICON_FONT}" font-weight="700" style="animation-delay:.3s">']
    for i, row in enumerate(icon_glyphs(icon_name, gcols, grows)):
        if row.strip():
            icon_svg.append(f'<text x="{ix:.1f}" y="{iy + ICON_CH * 0.8 + i * ICON_CH:.1f}">{escape(row)}</text>')
    icon_svg.append("</g>")

    o = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{CARD_SVG_W}" height="{CARD_H}" viewBox="0 0 {CARD_SVG_W} {CARD_H}" role="img" aria-label="{escape(value)}">',
        style(c),
        defs(c, CARD_W, CARD_H, ox),
        f'<rect x="{ox + 0.5}" y=".5" width="{CARD_W - 1}" height="{CARD_H - 1}" rx="14" fill="{c["bg"]}" stroke="{c["border"]}"/>',
        '<g clip-path="url(#card)">',
        *field(theme, fx, lambda ph: field_rows(cols, n, 11, 14, ph, pattern), 0.2, CARD_FONT, CARD_CH),
        *icon_svg,
        "</g>",
        f'<text class="r a" style="animation-delay:.1s" x="{ox + 22}" y="36" font-size="12" font-weight="700">{escape(label)}</text>',
        f'<text class="r f" style="animation-delay:.2s" x="{ox + 22}" y="60" font-size="15" font-weight="700">{escape(value)}'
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

    # Title row: small mark, then the wordmark as on the site header.
    o.append(f'<g class="r" style="animation-delay:.1s">{icon(PAD, PAD - 4, 26)}</g>')
    o.append(
        f'<text class="r name f" style="animation-delay:.2s" x="{PAD + 38}" y="{PAD + 16}" font-size="20" '
        f'font-weight="600" letter-spacing="-0.4">TIBERIU GABRIEL</text>'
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
        for slug, *rest in LINKS:
            (out / f"link-{slug}-{name}.svg").write_text(build_link(name, *rest))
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
