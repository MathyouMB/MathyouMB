"""Generate the SVG assets for the GitHub profile README.

Styled after https://matthewmacraebovell.com (the Engineering look: Geist,
navy ink with a blue accent, and the logo's corners as tiles and marks).

    pip install fonttools brotli
    python scripts/generate.py

Writes every asset into ./assets.
"""

import base64
import io
import re
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "scripts" / "fonts"
BRAND = ROOT / "scripts" / "brand"
OUT = ROOT / "assets"

# The site's Engineering theme
BG = "#f9fafc"
INK = "#0f172a"
MUTED = "#5b6880"
LINE = "rgba(15,23,42,0.13)"
ACCENT = "#3f66ea"  # the blue words in the headlines

# Brand inks the marks and tiles come in
INKS = {"navy": "#131c46", "blue": "#517aff", "tint": "#c5d3ff"}

# The corners of the logo, in a 1 by 1 square
PIECES = [
    "M0 0A1 1 0 0 1 1 1H0Z",  # quarter circle
    "M0 1V.5A.5 .5 0 0 1 .5 0H1V.5A.5 .5 0 0 1 .5 1Z",  # leaf
    "M0 0H.5A.5 .5 0 0 1 .5 1H0Z",  # half circle
    "M0 0H1V1H0Z",  # square
]

ROLES = [
    "Software Engineer",
    "Writer",
    "Speaker",
    "Researcher",
    "Community Builder",
    "Game Designer",
    "Adventurer",
]

TAGLINE = "Building things, sharing ideas, and exploring what's next."

# (file key, label, mark) — each kind of work keeps its mark from the site
BUTTONS = [
    ("engineering", "Engineering", (3, "navy")),
    ("research", "Research", (1, "blue")),
    ("blog", "Blog", (2, "blue")),
    ("talks", "Talks", (0, "navy")),
    ("games", "Games", (1, "tint")),
    ("website", "matthewmacraebovell.com", "solid"),
    ("linkedin", "LinkedIn", None),
    ("coffee", "Coffee chat", None),
]


# ── fonts ────────────────────────────────────────────────────────────────


def all_text():
    parts = ["Matthew MacRae-Bovell", "OTTAWA, CANADA", "→", TAGLINE]
    parts += ROLES + [b[1] for b in BUTTONS]
    return "".join(parts)


def subset_font(name, text):
    font = TTFont(FONTS / name)
    opts = subset.Options()
    opts.flavor = "woff2"
    opts.layout_features = ["kern", "liga", "calt"]
    sub = subset.Subsetter(opts)
    sub.populate(text=text)
    sub.subset(font)
    buf = io.BytesIO()
    font.flavor = "woff2"
    font.save(buf)
    return base64.b64encode(buf.getvalue()).decode()


class Measure:
    def __init__(self, name):
        self.path = FONTS / name
        self.cache = {}

    def width(self, text, size, weight=400):
        if weight not in self.cache:
            inst = instancer.instantiateVariableFont(
                TTFont(self.path), {"wght": weight}
            )
            self.cache[weight] = (inst.getBestCmap(), inst["hmtx"], inst["head"].unitsPerEm)
        cmap, hmtx, upm = self.cache[weight]
        return sum(hmtx[cmap.get(ord(c), ".notdef")][0] for c in text) * size / upm


TEXT = all_text()
SANS = subset_font("GeistVF.woff", TEXT)
MONO = subset_font("GeistMonoVF.woff", TEXT)
sans_m = Measure("GeistVF.woff")


def font_css(mono=True):
    css = f"@font-face{{font-family:G;font-weight:100 900;src:url(data:font/woff2;base64,{SANS}) format('woff2')}}"
    if mono:
        css += f"@font-face{{font-family:GM;font-weight:100 900;src:url(data:font/woff2;base64,{MONO}) format('woff2')}}"
    css += ".s{font-family:G,'Geist',-apple-system,'Segoe UI',Helvetica,Arial,sans-serif}"
    if mono:
        css += ".m{font-family:GM,'Geist Mono',ui-monospace,SFMono-Regular,Menlo,monospace}"
    return css


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def logo():
    """The horizontal blue logo's inner paths and its viewBox width."""
    svg = (BRAND / "logo-horizontal-blue.svg").read_text()
    width = float(re.search(r'viewBox="0 0 ([\d.]+) 80"', svg).group(1))
    inner = re.search(r"</title>(.*)</svg>", svg, re.S).group(1)
    return inner, width


# ── hero ─────────────────────────────────────────────────────────────────

# The same 5 by 5 square of logo corners as the Engineering page
TILES = [
    dict(
        piece=(i * 7 + (i // 5) * 3) % 4,
        ink=["navy", "blue", "tint"][(i * 5 + i // 5) % 3],
        turn=((i * 3) % 4) * 90,
    )
    for i in range(25)
]

# One tile turns a quarter at a time, every STEP seconds, in this order, so
# the square slowly shifts without anything popping in or out.
STEP = 1.6
ORDER = [7, 18, 1, 13, 24, 5, 16, 22, 3, 11, 20, 9, 0, 14, 23, 6, 17, 2, 10, 21, 8, 19, 4, 12, 15]


def tile_css():
    n = len(TILES)
    period = STEP * n * 4  # every tile turns 4 times, back to where it began
    turn = 0.8 / period * 100  # length of one turn, in %
    css = []
    for slot, i in enumerate(ORDER):
        r = TILES[i]["turn"]
        frames = [f"0%{{transform:rotate({r}deg)}}"]
        for k in range(4):
            at = (slot + k * n) * STEP / period * 100
            frames.append(f"{at:.3f}%{{transform:rotate({r + k * 90}deg)}}")
            frames.append(f"{at + turn:.3f}%{{transform:rotate({r + (k + 1) * 90}deg)}}")
        frames.append(f"100%{{transform:rotate({r + 360}deg)}}")
        css.append(
            f"@keyframes t{i}{{{''.join(frames)}}}"
            f".t{i}{{transform:rotate({r}deg);animation:t{i} {period:.1f}s cubic-bezier(.3,1.3,.4,1) infinite}}"
        )
    return "".join(css)


def hero():
    W, H = 1200, 500
    x0 = 72

    # 5 by 5 grid on the right, like the Engineering hero
    size = 340
    gx, gy = W - x0 - size, 108
    cell = size / 5
    tiles = []
    for i, t in enumerate(TILES):
        cx, cy = (i % 5 + 0.5) * cell, (i // 5 + 0.5) * cell
        s = cell * 0.9
        tiles.append(
            f'<g transform="translate({cx:.2f} {cy:.2f})"><g class="t t{i}">'
            f'<path d="{PIECES[t["piece"]]}" fill="{INKS[t["ink"]]}" '
            f'transform="scale({s:.3f}) translate(-.5 -.5)"/></g></g>'
        )

    logo_inner, logo_w = logo()
    logo_h = 26
    logo_svg = (
        f'<g transform="translate({x0} 48) scale({logo_h / 80:.4f})">{logo_inner}</g>'
    )

    n = len(ROLES)
    step = 2.6
    period = step * n
    show = step / period * 100
    roles = "".join(
        f'<text class="s role" style="animation-delay:{i * step:.1f}s">{esc(r)}</text>'
        for i, r in enumerate(ROLES)
    )

    css = f"""{font_css()}
.t{{transform-origin:0 0}}
{tile_css()}
@keyframes role{{0%{{opacity:0;transform:translateY(10px)}}{show * 0.18:.2f}%,{show * 0.82:.2f}%{{opacity:1;transform:none}}{show:.2f}%,100%{{opacity:0;transform:translateY(-8px)}}}}
.role{{font-size:34px;font-weight:450;letter-spacing:-1.2px;fill:{ACCENT};opacity:0;animation:role {period:.1f}s ease-in-out infinite backwards}}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}.role:first-child{{opacity:1}}}}
"""

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="Matthew MacRae-Bovell — {esc(', '.join(ROLES))}">
<title>Matthew MacRae-Bovell</title>
<style>{css}</style>
<defs><clipPath id="clip"><rect width="{W}" height="{H}" rx="24"/></clipPath></defs>
<g clip-path="url(#clip)">
<rect width="{W}" height="{H}" fill="{BG}"/>
{logo_svg}
<g transform="translate({x0} 0)">
<text class="m" y="168" font-size="14" letter-spacing="0.9" fill="{MUTED}">🇨🇦 OTTAWA, CANADA</text>
<text class="s" y="250" font-size="82" font-weight="450" letter-spacing="-4.5" fill="{INK}">Matthew</text>
<text class="s" y="332" font-size="82" font-weight="450" letter-spacing="-4.5" fill="{INK}">MacRae-Bovell</text>
<g transform="translate(3 392)">{roles}</g>
<text class="s" x="2" y="442" font-size="20" letter-spacing="-0.3" fill="{MUTED}">{esc(TAGLINE)}</text>
</g>
<g transform="translate({gx} {gy})">{''.join(tiles)}</g>
</g>
<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="23.5" fill="none" stroke="{LINE}"/>
</svg>"""


# ── buttons ──────────────────────────────────────────────────────────────


def button(label, mark):
    size, h, padx = 15, 40, 20
    text_w = sans_m.width(label, size, 500)
    icon, gap = (13, 8) if isinstance(mark, tuple) else (0, 0)
    w = round(text_w + icon + gap + padx * 2)
    if mark == "solid":
        fill, stroke, color = INK, INK, BG
    else:
        fill, stroke, color = BG, "rgba(15,23,42,0.2)", INK
    tx = padx + icon + gap + text_w / 2
    icon_svg = ""
    if isinstance(mark, tuple):
        piece, ink = mark
        icon_svg = (
            f'<path d="{PIECES[piece]}" fill="{INKS[ink]}" '
            f'transform="translate({padx} {(h - icon) / 2}) scale({icon})"/>'
        )
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w + 2}" height="{h + 2}" viewBox="-1 -1 {w + 2} {h + 2}" role="img" aria-label="{esc(label)}">
<title>{esc(label)}</title>
<style>{font_css(mono=False)}</style>
<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="{(h - 1) / 2}" fill="{fill}" stroke="{stroke}"/>
{icon_svg}
<text class="s" x="{tx:.2f}" y="{h / 2 + 5.2}" text-anchor="middle" font-size="{size}" font-weight="500" fill="{color}">{esc(label)}</text>
</svg>"""


def main():
    OUT.mkdir(exist_ok=True)
    for old in OUT.glob("*.svg"):
        old.unlink()
    (OUT / "hero.svg").write_text(hero())
    for key, label, mark in BUTTONS:
        (OUT / f"btn-{key}.svg").write_text(button(label, mark))
    print("wrote", len(list(OUT.glob("*.svg"))), "files to", OUT)


if __name__ == "__main__":
    main()
