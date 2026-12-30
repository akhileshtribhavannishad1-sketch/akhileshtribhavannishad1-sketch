#!/usr/bin/env python3
"""Generate an ASCII SVG portrait from avatar.png using only Pillow (no numpy)."""
import html
import os
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "avatar.png")
OUT = os.path.join(HERE, "..", "akhilesh-ascii.svg")

COLS = 112
ART_W_TARGET = 800
CELL_W = ART_W_TARGET / COLS
CELL_H = CELL_W * 15 / 8
ROWS = round(COLS * 8 / 15)
RAMP = " .:-=+*#%@"

im_raw = Image.open(SRC).convert("RGBA")
im_resized = im_raw.resize((COLS, ROWS), Image.LANCZOS)
px = im_resized.load()

rows_txt = []
for y in range(ROWS):
    chars = []
    for x in range(COLS):
        r, g, b, a = px[x, y]
        if a < 80:
            chars.append(" ")
            continue
        lum = (0.299 * r + 0.587 * g + 0.114 * b) / 255.0
        # Drop bright lavender/white studio background cleanly
        if lum > 0.72:
            chars.append(" ")
            continue
        # Slight contrast stretch for crisp facial features
        norm = max(0.0, min(1.0, (0.72 - lum) / 0.68))
        idx = int(norm * (len(RAMP) - 1) + 0.5)
        chars.append(RAMP[max(0, min(len(RAMP) - 1, idx))])
    rows_txt.append("".join(chars))

PAD = 20
TITLEBAR_H = 30
STATUS_H = 30
ART_W = COLS * CELL_W
ART_H = ROWS * CELL_H
CANVAS_W = ART_W + PAD * 2
CANVAS_H = TITLEBAR_H + ART_H + STATUS_H + PAD
art_top = TITLEBAR_H + PAD * 0.35
font_size = CELL_H * 0.86

parts = [
    f'<svg xmlns="http://www.w3.org/2000/svg" width="{CANVAS_W:.1f}" height="{CANVAS_H:.1f}" '
    f'viewBox="0 0 {CANVAS_W:.1f} {CANVAS_H:.1f}" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace">'
]
for ry, line in enumerate(rows_txt):
    y = art_top + ry * CELL_H + CELL_H * 0.74
    safe = html.escape(line)
    parts.append(
        f'<text xml:space="preserve" x="{PAD}" y="{y:.1f}" fill="#c9d1d9" '
        f'font-size="{font_size:.1f}" textLength="{ART_W:.1f}" lengthAdjust="spacing">{safe}</text>'
    )
parts.append("</svg>")

with open(OUT, "w", encoding="utf-8") as f:
    f.write("".join(parts))
print(f"wrote {OUT} ({len(rows_txt)} rows)")
