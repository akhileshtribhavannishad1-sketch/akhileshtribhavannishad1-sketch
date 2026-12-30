#!/usr/bin/env python3
"""
Render Akhilesh Tribhavan Nishad's GitHub profile README cards as animated,
dual-theme SVGs into cards/.

Design architecture adapted from sagarithm/sagarithm (MIT License):
- Light theme: warm paper-and-ink aesthetic (#f3f3f1 background, #111111 ink)
- Dark theme: sleek obsidian/slate aesthetic (#0d1117 background, #f0f6fc ink)
- Typography: Fraunces (headings/editorial), Inter (body/UI), Geist Mono (code/meta)
- Zero blank lines / seamless 880px tiling on GitHub profile READMEs
"""
import base64
import datetime
import json
import os
import re
from html import escape

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
DATA = os.path.join(ROOT, "data", "contributions.json")
REPOS_DATA = os.path.join(ROOT, "data", "repos.json")
ASSETS = os.path.join(ROOT, "assets")
OUT = os.path.join(ROOT, "cards")
FONTS = os.path.join(ROOT, "fonts")

# ---- THEME PALETTES ---------------------------------------------------------
THEMES = {
    "light": {
        "bg": "#f3f3f1",
        "bg_deep": "#e2e2de",
        "ink": "#111111",
        "ink_soft": "#3a3a3c",
        "muted": "#6e6e73",
        "rule": "#dcdcd7",
        "frame": "#e2e2de",
        "tech": "#2f55ff",
        "oss": "#10b981",
        "agent": "#8b5cf6",
        "studio": "#ef3b2d",
        "heatmap_shades": ["#e2e2de", "#c8d3ff", "#94a8ff", "#6280ff", "#2f55ff", "#1a3be0"],
        "activity_bar_default": "#111111",
        "activity_bar_partial": "#c9c9c4",
    },
    "dark": {
        "bg": "#0d1117",
        "bg_deep": "#161b22",
        "ink": "#f0f6fc",
        "ink_soft": "#c9d1d9",
        "muted": "#8b949e",
        "rule": "#30363d",
        "frame": "#30363d",
        "tech": "#58a6ff",
        "oss": "#3fb950",
        "agent": "#bc8cff",
        "studio": "#ff7b72",
        "heatmap_shades": ["#161b22", "#0e366e", "#1158b0", "#1f6feb", "#58a6ff", "#79c0ff"],
        "activity_bar_default": "#30363d",
        "activity_bar_partial": "#21262d",
    },
}

W = 880  # standard GitHub README column width at 100%
GAP = 12
BOTTOM = 12

SERIF = "'Fraunces', Georgia, serif"
SANS = "'Inter', system-ui, -apple-system, sans-serif"
MONO = "'Geist Mono', ui-monospace, SFMono-Regular, Menlo, monospace"

FONT_FILES = {
    "fraunces-light": ("Fraunces", "normal", 300, "Fraunces-Light.ttf"),
    "fraunces-semi": ("Fraunces", "normal", 600, "Fraunces-SemiBold.ttf"),
    "fraunces-semi-italic": ("Fraunces", "italic", 600, "Fraunces-SemiBold.ttf"),
    "inter-reg": ("Inter", "normal", 400, "Inter-Regular.ttf"),
    "inter-bold": ("Inter", "normal", 700, "Inter-Bold.ttf"),
    "mono": ("Geist Mono", "normal", 400, "geistmono-400.woff"),
}

BASE_CSS = """
@keyframes rise{from{opacity:0;transform:translateY(16px)}to{opacity:1;transform:none}}
@keyframes fade{from{opacity:0}to{opacity:1}}
@keyframes grow{from{transform:scaleY(0)}to{transform:scaleY(1)}}
@keyframes pop{0%{opacity:0;transform:scale(.3)}70%{opacity:1;transform:scale(1.15)}100%{opacity:1;transform:none}}
@keyframes pulse{0%,100%{opacity:1}50%{opacity:.25}}
@keyframes nudge{0%,100%{transform:none}50%{transform:translateX(4px)}}
@keyframes nudgeup{0%,100%{transform:none}50%{transform:translate(3px,-3px)}}
.r{opacity:0;animation:rise .8s cubic-bezier(.2,.7,.2,1) both;transform-box:fill-box}
.f{opacity:0;animation:fade .9s ease-out both}
.g{transform-box:fill-box;transform-origin:bottom;transform:scaleY(0);animation:grow .8s cubic-bezier(.2,.7,.2,1) both}
.p{opacity:0;transform-box:fill-box;transform-origin:center;animation:pop .4s ease-out both}
.live{animation:pulse 1.6s ease-in-out infinite}
.n{transform-box:fill-box;animation:nudge 1.8s ease-in-out infinite}
.nu{transform-box:fill-box;animation:nudgeup 1.8s ease-in-out infinite}
@keyframes tilein{0%{opacity:0;transform:translateY(70px) scale(.65) rotate(-7deg)}55%{opacity:1;transform:translateY(-8px) scale(1.04) rotate(1.5deg)}75%{transform:translateY(2px) scale(.99) rotate(-.6deg)}100%{opacity:1;transform:none}}
@keyframes slidein{from{opacity:0;transform:translateX(-22px)}to{opacity:1;transform:none}}
@keyframes arrowin{0%{opacity:0;transform:translateX(-26px)}60%{opacity:1;transform:translateX(5px)}100%{opacity:1;transform:none}}
@keyframes roll{from{transform:translateY(52px)}to{transform:none}}
@keyframes sheen{0%{transform:translateX(-260px) skewX(-20deg)}22%,100%{transform:translateX(420px) skewX(-20deg)}}
@keyframes ring{0%{opacity:.7;transform:scale(.2)}100%{opacity:0;transform:scale(2.4)}}
@keyframes float{0%,100%{transform:translateY(0)}50%{transform:translateY(-6px)}}
@keyframes twinkle{0%,100%{opacity:.18;transform:scale(.75)}50%{opacity:1;transform:scale(1.25)}}
@keyframes aura{0%,100%{opacity:.42}50%{opacity:.72}}
.fl{transform-box:fill-box;animation:float 7s ease-in-out infinite}
.tw{transform-box:fill-box;transform-origin:center;animation:twinkle 3.2s ease-in-out infinite}
.au{animation:aura 6s ease-in-out infinite}
.ti{opacity:0;transform-box:fill-box;transform-origin:50% 60%;animation:tilein 1.0s cubic-bezier(.2,.8,.2,1) both}
.sl{opacity:0;transform-box:fill-box;animation:slidein .6s cubic-bezier(.2,.7,.2,1) both}
.ai{opacity:0;transform-box:fill-box;animation:arrowin .7s cubic-bezier(.2,.7,.2,1) both}
.ro{transform-box:fill-box;animation:roll .8s cubic-bezier(.15,.8,.2,1) both}
.sh{animation:sheen 5s ease-in-out infinite}
.rg{opacity:0;transform-box:fill-box;transform-origin:center;animation:ring 1s ease-out both}
@media (prefers-reduced-motion: reduce){.r,.f,.g,.p,.live,.n,.nu,.ti,.sl,.ai,.ro,.rg,.fl,.tw,.au{animation:none!important;opacity:1!important;transform:none!important}.sh,.rg{display:none}}
"""


def font_face(keys):
    out = []
    seen = set()
    for k in keys:
        if k in ("serif", "fraunces"):
            subkeys = ["fraunces-light", "fraunces-semi", "fraunces-semi-italic"]
        elif k == "serif-i":
            subkeys = ["fraunces-semi-italic"]
        elif k in ("sans", "inter"):
            subkeys = ["inter-reg"]
        elif k in ("sans-b", "inter-bold"):
            subkeys = ["inter-bold"]
        else:
            subkeys = [k]

        for sk in subkeys:
            if sk not in FONT_FILES:
                continue
            fam, style, weight, fn = FONT_FILES[sk]
            combo = (fam, style, weight)
            if combo in seen:
                continue
            seen.add(combo)
            font_path = os.path.join(FONTS, fn)
            if os.path.exists(font_path):
                raw = open(font_path, "rb").read()
                b64 = base64.b64encode(raw).decode()
                fmt = "woff" if raw[:4] == b"wOFF" else ("woff2" if raw[:4] == b"wOF2" else "truetype")
                out.append(
                    f"@font-face{{font-family:'{fam}';font-style:{style};font-weight:{weight};"
                    f"src:url(data:font/{fmt};base64,{b64}) format('{fmt}')}}"
                )
    return "".join(out)


def svg(w, h, body, fonts, label, left=0, right=0, bottom=BOTTOM):
    if left:
        body = f'<g transform="translate({left:.3f} 0)">{body}</g>'
    w, h = w + left + right, h + bottom
    css = font_face(fonts) + BASE_CSS
    if os.environ.get("STATIC"):
        css += ".r,.f,.g,.p,.live,.n,.nu,.ti,.sl,.ai,.ro{animation:none!important;opacity:1!important;transform:none!important}.sh,.rg{display:none}"
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w:.3f}" height="{h}" viewBox="0 0 {w:.3f} {h}" '
        f'role="img" aria-label="{escape(label)}"><title>{escape(label)}</title>'
        f"<style>{css}</style>{body}</svg>"
    )


def write(name, content):
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, name)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"wrote cards/{name} ({len(content) // 1024} KB)")


def d(s):
    return f'style="animation-delay:{s:.2f}s"'


def wrap(text, n):
    lines, line = [], ""
    for word in text.split():
        if line and len(line) + 1 + len(word) > n:
            lines.append(line)
            line = word
        else:
            line = f"{line} {word}".strip()
    return lines + [line] if line else lines


def text_lines(x, y, lines, lh, attrs):
    return "".join(
        f'<text x="{x}" y="{y + i * lh}" {attrs}>{escape(l)}</text>' for i, l in enumerate(lines)
    )


def card_border(w, h, t, theme_name):
    if theme_name == "dark":
        return f'<rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="14" fill="none" stroke="{t["frame"]}" stroke-width="1"/>'
    return ""


# ---- 1 · Hero Card ----------------------------------------------------------
def _faceted_stone_svg(rng, rid, radius, pal):
    """Build a solid, chunky, multi-faceted 3D-lit vector asteroid stone (no flat paper cutouts)."""
    import math
    n = rng.randint(6, 8)
    angles = sorted(i * (2 * math.pi / n) + rng.uniform(-0.18, 0.18) for i in range(n))
    pts = []
    for a in angles:
        # Irregular but solid convex boulder proportions (never skinny paper scraps)
        r = radius * rng.uniform(0.76, 1.08)
        pts.append((r * math.cos(a), r * math.sin(a)))

    def fmt(p_list):
        return " ".join(f"{x:.1f},{y:.1f}" for x, y in p_list)

    # Slight inner center offset away from top-left light source gives instant 3D ridge volume
    cx_i = radius * rng.uniform(-0.12, 0.06)
    cy_i = radius * rng.uniform(-0.14, 0.04)

    # Select facets facing light (top-left ~ -135 deg) vs mid vs shadow (bottom-right ~ +45 deg)
    facets = []
    for i in range(n):
        p1 = pts[i]
        p2 = pts[(i + 1) % n]
        mx, my = (p1[0] + p2[0]) / 2.0, (p1[1] + p2[1]) / 2.0
        dot = (-0.72 * mx - 0.69 * my) / max(1.0, (mx * mx + my * my) ** 0.5)
        if dot > 0.52:
            col = pal["hi"]
        elif dot > 0.05:
            col = pal["lit"]
        elif dot > -0.45:
            col = pal["mid"]
        else:
            col = pal["dark"]
        facets.append(f'<polygon points="{fmt([p1, p2, (cx_i, cy_i)])}" fill="{col}"/>')

    # Crisp dark bevel rim on underside + tiny sculpted crater on larger hero boulders
    crater = ""
    if radius >= 7.5:
        cr_x = radius * rng.uniform(-0.26, 0.14)
        cr_y = radius * rng.uniform(-0.22, 0.18)
        cr_r = radius * rng.uniform(0.18, 0.28)
        crater = (
            f'<circle cx="{cr_x:.1f}" cy="{cr_y:.1f}" r="{cr_r:.1f}" fill="{pal["dark"]}" opacity="0.72"/>'
            f'<circle cx="{cr_x + cr_r * 0.24:.1f}" cy="{cr_y + cr_r * 0.24:.1f}" r="{cr_r * 0.72:.1f}" fill="{pal["mid"]}" opacity="0.45"/>'
        )

    # Subtle outer outline gives razor-sharp stone solidity against any dark/light background
    return (
        f'<g id="{rid}">'
        f'<polygon points="{fmt(pts)}" fill="{pal["deep"]}" stroke="{pal["deep"]}" stroke-width="0.6" stroke-linejoin="round"/>'
        f'{"".join(facets)}'
        f'{crater}'
        f'</g>'
    )


def planet_artwork(theme_name):
    import random
    t = THEMES[theme_name]
    sphere_path = os.path.join(ASSETS, f"sphere-{theme_name}.png")
    if not os.path.exists(sphere_path):
        return ""

    # Original 440x284 planet frame mapped cleanly onto Hero card right half
    pw, ph = 394, 254
    px, py = 468, 92
    sc = pw / 440.0
    CX_SRC, CY_SRC, R_SRC, PAD = 195, 120, 81, 4
    sx = px + (CX_SRC - R_SRC - PAD) * sc
    sy = py + (CY_SRC - R_SRC - PAD) * sc
    sw = (2 * R_SRC + 2 * PAD) * sc
    cx = px + CX_SRC * sc
    cy = py + CY_SRC * sc

    sphere_b64 = base64.b64encode(open(sphere_path, "rb").read()).decode()

    # Exact crater-sampled 3D stone palettes matching sphere-dark.png / sphere-light.png
    if theme_name == "dark":
        pal = {
            "deep": "#0f171a",
            "dark": "#243536",
            "mid":  "#52726f",
            "lit":  "#8ab6b0",
            "hi":   "#c9faf9",
        }
        aura_col = "#36d7c4"
        aura_op = "0.22"
        belt_col = "#6ebcb4"
        belt_op = "0.10"
    else:
        pal = {
            "deep": "#122040",
            "dark": "#21386b",
            "mid":  "#3b5a9e",
            "lit":  "#6585cc",
            "hi":   "#a9c1f2",
        }
        aura_col = "#2f55ff"
        aura_op = "0.09"
        belt_col = "#2f55ff"
        belt_op = "0.08"

    rng = random.Random(2027)
    # Build 10 distinct solid 3D faceted boulder geometries once inside <defs>
    stone_defs = []
    # Mix of heavy boulders, mid chunks, and crisp rocky pebbles
    base_radii = [11.5, 10.2, 9.0, 7.8, 6.8, 5.8, 4.9, 4.2, 3.6, 3.0]
    for k, rad in enumerate(base_radii):
        stone_defs.append(_faceted_stone_svg(rng, f"st_{k}_{theme_name}", rad, pal))

    orbit_defs = []
    back_stones = []
    front_stones = []

    # 72 solid revolving stones forming a dense, unmistakably rocky 3D asteroid belt
    # Path starts at (-rx, 0): [0, 0.5] = BACK/TOP behind sphere, [0.5, 1.0] = FRONT/BOTTOM across sphere
    n_stones = 72
    for i in range(n_stones):
        band = i % 3
        if band == 0:  # inner dense fast belt
            rx = rng.uniform(98, 128)
            ry = rx * rng.uniform(0.30, 0.34)
            dur = rng.uniform(12.5, 16.5)
            st_idx = rng.choice([4, 5, 6, 7, 8, 9])
            scale = rng.uniform(0.75, 1.08)
        elif band == 1:  # main mid belt packed with hero boulders
            rx = rng.uniform(128, 164)
            ry = rx * rng.uniform(0.30, 0.35)
            dur = rng.uniform(17.5, 24.5)
            st_idx = rng.choice([0, 1, 2, 3, 4, 5, 6])
            scale = rng.uniform(0.78, 1.15)
        else:  # outer slower drifting boulders & chunks
            rx = rng.uniform(164, 198)
            ry = rx * rng.uniform(0.29, 0.34)
            dur = rng.uniform(25.5, 36.0)
            st_idx = rng.choice([1, 2, 3, 5, 6, 7, 8, 9])
            scale = rng.uniform(0.65, 1.02)

        pid = f"sp_{i}_{theme_name}"
        orbit_defs.append(
            f'<path id="{pid}" d="M {-rx:.1f},0 A {rx:.1f},{ry:.1f} 0 0,1 {rx:.1f},0 A {rx:.1f},{ry:.1f} 0 0,1 {-rx:.1f},0"/>'
        )
        sid = f"st_{st_idx}_{theme_name}"
        phase = ((i / n_stones) + rng.uniform(-0.012, 0.012)) % 1.0
        begin = -phase * dur
        spin_dur = rng.uniform(8.0, 20.0)
        spin_dir = 360 if (i % 2 == 0) else -360
        spin_begin = -rng.uniform(0, spin_dur)

        def make_stone(is_front):
            # Full crisp solidity in foreground, gentle depth dim behind the moon
            vis_hi = "1" if is_front else "0.74"
            op_vals = f"0;0;{vis_hi};{vis_hi};0" if is_front else f"{vis_hi};{vis_hi};0;0;{vis_hi}"
            return (
                f'<g opacity="0">'
                f'<animate attributeName="opacity" values="{op_vals}" '
                f'keyTimes="0;0.495;0.50;0.995;1" dur="{dur:.2f}s" begin="{begin:.2f}s" repeatCount="indefinite"/>'
                f'<animateMotion dur="{dur:.2f}s" begin="{begin:.2f}s" repeatCount="indefinite">'
                f'<mpath href="#{pid}"/>'
                f'</animateMotion>'
                f'<g transform="scale({scale:.2f})">'
                f'<g>'
                f'<animateTransform attributeName="transform" type="rotate" '
                f'from="0" to="{spin_dir}" dur="{spin_dur:.2f}s" begin="{spin_begin:.2f}s" repeatCount="indefinite"/>'
                f'<use href="#{sid}"/>'
                f'</g></g></g>'
            )

        back_stones.append(make_stone(False))
        front_stones.append(make_stone(True))

    tilt_transform = f"translate({cx:.1f} {cy + 6:.1f}) rotate(-21)"

    return f"""
<defs>
  <radialGradient id="planet_aura_{theme_name}" cx="50%" cy="50%" r="50%">
    <stop offset="0%" stop-color="{aura_col}" stop-opacity="{aura_op}"/>
    <stop offset="55%" stop-color="{t['tech']}" stop-opacity="0.06"/>
    <stop offset="100%" stop-color="{aura_col}" stop-opacity="0"/>
  </radialGradient>
  <radialGradient id="belt_glow_{theme_name}" cx="50%" cy="50%" r="50%">
    <stop offset="42%" stop-color="{belt_col}" stop-opacity="0"/>
    <stop offset="68%" stop-color="{belt_col}" stop-opacity="{belt_op}"/>
    <stop offset="88%" stop-color="{belt_col}" stop-opacity="0.03"/>
    <stop offset="100%" stop-color="{belt_col}" stop-opacity="0"/>
  </radialGradient>
  {''.join(stone_defs)}
  {''.join(orbit_defs)}
</defs>
<g class="f" {d(0.2)}>
  <ellipse class="au" cx="{cx - 10:.1f}" cy="{cy - 4:.1f}" rx="172" ry="134" fill="url(#planet_aura_{theme_name})"/>
  <g transform="{tilt_transform}">
    <ellipse cx="0" cy="0" rx="200" ry="66" fill="url(#belt_glow_{theme_name})"/>
    {''.join(back_stones)}
  </g>
  <image href="data:image/png;base64,{sphere_b64}" x="{sx:.1f}" y="{sy:.1f}" width="{sw:.1f}" height="{sw:.1f}" preserveAspectRatio="xMidYMid meet"/>
  <g transform="{tilt_transform}">
    {''.join(front_stones)}
  </g>
</g>
"""


def hero(theme_name):
    t = THEMES[theme_name]
    h = 432
    body = f"""
<defs>
  <clipPath id="hero_clip_{theme_name}"><rect width="{W}" height="{h}" rx="14"/></clipPath>
  <linearGradient id="shine_{theme_name}" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="600" y2="0">
    <stop offset="0" stop-color="{t['ink']}"/><stop offset=".42" stop-color="{t['ink']}"/>
    <stop offset=".5" stop-color="{t['tech']}"/><stop offset=".58" stop-color="{t['ink']}"/>
    <stop offset="1" stop-color="{t['ink']}"/>
    <animateTransform attributeName="gradientTransform" type="translate" values="-600 0;600 0;600 0"
      keyTimes="0;.45;1" dur="7s" begin="1.6s" repeatCount="indefinite"/>
  </linearGradient>
</defs>
<rect width="{W}" height="{h}" rx="14" fill="{t['bg']}"/>
<g clip-path="url(#hero_clip_{theme_name})">
  {planet_artwork(theme_name)}
  <g class="f" {d(0)}>
    <rect class="live" x="48" y="49" width="8" height="8" rx="2" fill="{t['tech']}"/>
    <text x="66" y="57" font-family="{MONO}" font-size="11.5" letter-spacing="0.9" fill="{t['muted']}">B.TECH CSE (AI/ML) &#8226; ADYPU &#215; NIAT &apos;30</text>
  </g>
  <text class="r" {d(0.15)} x="44" y="182" font-family="{SERIF}" font-weight="300" font-size="108" letter-spacing="-2.5" fill="{t['ink']}">Akhilesh</text>
  <text class="r" {d(0.30)} x="44" y="280" font-family="{SERIF}" font-weight="600" font-style="italic" font-size="108" letter-spacing="-2.5" fill="url(#shine_{theme_name})">Nishad</text>
  <g class="r" {d(0.55)}>
    {text_lines(48, 330, ["Full-stack & AI/ML developer building web apps,", "n8n workflows, and open-source PRs for GSoC 2027."], 26, f'font-family="{SANS}" font-weight="400" font-size="17" fill="{t["ink_soft"]}"')}
  </g>
  <g class="f" {d(0.8)}>
    <text x="48" y="396" font-family="{MONO}" font-size="12.5" fill="{t['ink']}">akhilesh-nishad-portfolio.vercel.app</text>
    <text class="nu" x="338" y="396" font-family="{MONO}" font-size="13" fill="{t['tech']}">&#8599;</text>
  </g>
</g>
{card_border(W, h, t, theme_name)}
"""
    write(f"hero-{theme_name}.svg", svg(W, h, body, ["serif", "serif-i", "sans", "mono"],
          "Akhilesh Tribhavan Nishad. B.Tech CSE (Data Science & AI/ML), ADYPU x NIAT (Batch of 2030). Full-stack, AI/ML & Open Source."))


# ---- 2 · Blue Contribution Heatmap -----------------------------------------
def level_for(c):
    return 0 if c == 0 else 1 if c <= 2 else 2 if c <= 5 else 3 if c <= 9 else 4 if c <= 13 else 5


def heatmap(data, theme_name):
    t = THEMES[theme_name]
    shades = t["heatmap_shades"]
    days = data["days"]
    first = datetime.date.fromisoformat(days[0]["date"])
    lead = (first.weekday() + 1) % 7
    cell, step, gx, gy = 12, 15, 44, 96
    cells, months, seen = [], [], set()
    for i, day in enumerate(days):
        k = i + lead
        col, row = divmod(k, 7)
        date = datetime.date.fromisoformat(day["date"])
        if date.day <= 7 and (date.year, date.month) not in seen and row == 0:
            seen.add((date.year, date.month))
            months.append((col, date.strftime("%b")))
        c = day["count"]
        delay = 1.0 + col * 0.025 + row * 0.015
        cells.append(
            f'<rect class="p" style="animation-delay:{delay:.2f}s" x="{gx + col * step}" y="{gy + row * step}" '
            f'width="{cell}" height="{cell}" rx="3" fill="{shades[level_for(c)]}">'
            f'<title>{day["date"]}: {c} contribution{"s" if c != 1 else ""}</title></rect>'
        )
    ncols = (len(days) + lead + 6) // 7
    right = gx + ncols * step - 3
    labels = "".join(
        f'<text x="{gx + col * step}" y="{gy + 7 * step + 16}" font-family="{MONO}" font-size="11" fill="{t["muted"]}">{m}</text>'
        for col, m in months if col < ncols - 10
    )
    legend_x = right - len(shades) * 14
    legend = "".join(
        f'<rect x="{legend_x + i * 14}" y="{gy + 7 * step + 6}" width="11" height="11" rx="2.5" fill="{c}"/>'
        for i, c in enumerate(shades)
    )
    h = gy + 7 * step + 44
    body = f"""
<rect width="{W}" height="{h}" rx="14" fill="{t['bg']}"/>
{card_border(W, h, t, theme_name)}
<text class="r" {d(0.8)} x="42" y="62" font-family="{SERIF}" font-weight="300" font-size="34" fill="{t['ink']}">Learning in public <tspan font-weight="600" font-style="italic" fill="{t['tech']}">one commit at a time</tspan></text>
<text class="f" {d(0.8)} x="{right}" y="60" text-anchor="end" font-family="{MONO}" font-size="12" letter-spacing="1" fill="{t['muted']}">REFRESHED DAILY</text>
{''.join(cells)}
<g class="f" {d(2.4)}>{labels}
<text x="{legend_x - 8}" y="{gy + 7 * step + 16}" text-anchor="end" font-family="{MONO}" font-size="11" fill="{t['muted']}">less</text>
{legend}
<text x="{legend_x + len(shades) * 14 + 2}" y="{gy + 7 * step + 16}" font-family="{MONO}" font-size="11" fill="{t['muted']}">more</text></g>
"""
    write(f"heatmap-{theme_name}.svg", svg(W, h, body, ["serif", "serif-i", "mono"],
          f'Learning in public: {data["total_contributions"]:,} contributions ({theme_name})'))


# ---- 3 · Activity Card (Monthly contributions + streaks) ---------------------
def activity(data, theme_name):
    t = THEMES[theme_name]
    h = 340
    monthly = data["monthly"][-12:]
    best = max(monthly, key=lambda m: m["total"])
    top = max(1, best["total"])
    x0, x1, base, maxh, gap = 40, 600, 292, 140, 10
    bw = (x1 - x0 - gap * (len(monthly) - 1)) / len(monthly)
    bars = []
    for i, m in enumerate(monthly):
        partial = i == len(monthly) - 1
        is_best = m is best
        bh = max(4, round(m["total"] / top * maxh))
        x = x0 + i * (bw + gap)
        fill = t["tech"] if is_best else (t["activity_bar_partial"] if partial else t["activity_bar_default"])
        label = datetime.date.fromisoformat(m["month"] + "-01").strftime("%b")
        bars.append(
            f'<rect class="g" style="animation-delay:{2.1 + i * 0.06:.2f}s" x="{x:.1f}" y="{base - bh}" '
            f'width="{bw:.1f}" height="{bh}" rx="4" fill="{fill}"><title>{label}: {m["total"]:,}</title></rect>'
            f'<text class="f" style="animation-delay:{2.1 + i * 0.06:.2f}s" x="{x + bw / 2:.1f}" y="{base + 22}" '
            f'text-anchor="middle" font-family="{MONO}" font-size="11" fill="{t["muted"]}">{label}</text>'
        )
        if is_best and m["total"] > 0:
            bars.append(
                f'<text class="p" style="animation-delay:3.0s" x="{x + bw / 2:.1f}" y="{base - bh - 10}" '
                f'text-anchor="middle" font-family="{MONO}" font-size="11" fill="{t["tech"]}">{m["total"]:,}</text>'
            )
    cs = data["current_streak"]["length"]
    ls = data["longest_streak"]["length"]
    streak_note = "current streak & record" if cs >= ls else f"current streak, longest {ls}"
    total_days = len(data["days"])
    stats = [
        (f'{cs} <tspan font-style="italic">days</tspan>', streak_note),
        (f'{data["active_days"]}<tspan fill="{t["muted"]}"> / {total_days}</tspan>', "days with active commits"),
        (f'{data["best_day"]["count"]}', "commits on busiest day"),
    ]
    side = []
    for i, (big, small) in enumerate(stats):
        y = 104 + i * 92
        side.append(
            f'<g class="r" {d(2.5 + i * 0.14)}>'
            f'<text x="650" y="{y}" font-family="{SERIF}" font-weight="600" font-size="40" fill="{t["ink"]}">{big}</text>'
            f'<text x="650" y="{y + 24}" font-family="{SANS}" font-weight="400" font-size="13" fill="{t["muted"]}">{escape(small)}</text></g>'
        )
        if i < 2:
            side.append(f'<rect class="f" {d(2.5)} x="650" y="{y + 44}" width="190" height="1" fill="{t["rule"]}"/>')
    body = f"""
<rect width="{W}" height="{h}" rx="14" fill="{t['bg']}"/>
{card_border(W, h, t, theme_name)}
<text class="f" {d(1.8)} x="40" y="58" font-family="{MONO}" font-size="12" letter-spacing="1" fill="{t['muted']}">THE LAST 12 MONTHS ON GITHUB</text>
<text class="r" {d(1.9)} x="38" y="114" font-family="{SERIF}" font-weight="300" font-size="52" fill="{t['ink']}">{data["total_contributions"]:,} <tspan font-weight="600" font-style="italic">contributions</tspan></text>
{''.join(bars)}
{''.join(side)}
"""
    write(f"activity-{theme_name}.svg", svg(W, h, body, ["serif", "serif-i", "sans", "mono"],
          f'{data["total_contributions"]:,} contributions in the last year, {cs}-day streak ({theme_name})'))


# ---- 4 · Three Accent Tiles -------------------------------------------------
TILE_W, TILE_H = 880 / 3 - 8, 204


def tile(name, label, color, on, num, word, blurb, delay, pos, theme_name, font_size=34):
    lines = wrap(blurb, 33)
    blurb_svg = "".join(
        f'<text class="r" {d(delay + 0.6 + i * 0.09)} x="24" y="{146 + i * 19}" font-family="{SANS}" font-weight="400" '
        f'font-size="13.5" fill="{on}" opacity=".94">{escape(l)}</text>'
        for i, l in enumerate(lines)
    )
    border = (
        f'<rect x="0.5" y="0.5" width="{TILE_W-1}" height="{TILE_H-1}" rx="14" fill="none" stroke="rgba(255,255,255,0.16)" stroke-width="1"/>'
        if theme_name == "dark" else ""
    )
    body = f"""
<defs>
  <clipPath id="card_{name}_{theme_name}"><rect width="{TILE_W}" height="{TILE_H}" rx="14"/></clipPath>
  <clipPath id="slot_{name}_{theme_name}"><rect x="0" y="60" width="{TILE_W}" height="62"/></clipPath>
  <linearGradient id="gl_{name}_{theme_name}" x1="0" x2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/>
    <stop offset=".5" stop-color="#fff" stop-opacity=".32"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>
</defs>
<g class="ti" {d(delay)}>
  <g clip-path="url(#card_{name}_{theme_name})">
    <rect width="{TILE_W}" height="{TILE_H}" fill="{color}"/>
    {border}
    <circle class="rg" {d(delay + 0.45)} cx="{TILE_W - 40}" cy="{TILE_H - 40}" r="58" fill="none" stroke="{on}" stroke-opacity=".45" stroke-width="2"/>
    <rect class="sh" style="animation-delay:{delay + 1.4:.2f}s" x="0" y="-20" width="90" height="{TILE_H + 40}" fill="url(#gl_{name}_{theme_name})" transform="translate(-260 0)"/>
  </g>
  <text class="sl" {d(delay + 0.3)} x="24" y="38" font-family="{MONO}" font-size="11.5" letter-spacing="1.2" fill="{on}">{label}</text>
  <g class="ai" {d(delay + 0.45)}><text class="n" style="animation-delay:{delay + 1.3:.2f}s" x="250" y="38" font-family="{MONO}" font-size="14" fill="{on}">&#8594;</text></g>
  <g clip-path="url(#slot_{name}_{theme_name})"><g class="ro" {d(delay + 0.4)}>
    <text x="22" y="106" font-family="{SERIF}" font-weight="600" font-size="{font_size}" fill="{on}">{escape(num)} <tspan font-style="italic">{escape(word)}</tspan></text>
  </g></g>
  {blurb_svg}
</g>
"""
    write(f"{name}-{theme_name}.svg", svg(TILE_W, TILE_H, body, ["serif", "serif-i", "sans", "mono"],
          f"{label}: {num} {word}. {blurb}", left=4 * pos, right=8 - 4 * pos))


# ---- 5 · Section Titles & Repo Cards ----------------------------------------
REPO_W, REPO_H = 880 / 3 - 8, 172


def section_title(slug, text, italic, theme_name, delay=3.8):
    fg = "#e6edf3" if theme_name == "dark" else "#111111"
    body = (
        f'<text class="r" {d(delay)} x="2" y="46" font-family="{SERIF}" font-weight="300" font-size="34" fill="{fg}">{escape(text)} '
        f'<tspan font-weight="600" font-style="italic">{escape(italic)}</tspan></text>'
    )
    write(f"title-{slug}-{theme_name}.svg", svg(W, 62, body, ["serif", "serif-i"], f"{text} {italic}", bottom=0))


def repo_card(idx, repo, theme_name):
    t = THEMES[theme_name]
    pos = idx % 3
    color = t[repo["color_key"]]
    delay = 4.0 + idx * 0.1
    stars = int(repo.get("stars") or 0)
    star_str = f"{stars / 1000:.1f}k" if stars >= 1000 else str(stars)
    meta = f"{repo['lang']}  ·  ★ {star_str}" if stars else f"{repo['lang']}  ·  active"
    safe_slug = re.sub(r"[^a-z0-9-]+", "-", repo["label"].lower()).strip("-")
    body = f"""
<rect width="{REPO_W}" height="{REPO_H}" rx="14" fill="{t['bg']}"/>
{card_border(REPO_W, REPO_H, t, theme_name)}
<g class="r" {d(delay)}>
  <rect x="24" y="29" width="8" height="8" rx="2" fill="{color}"/>
  <text x="40" y="38" font-family="{SANS}" font-weight="700" font-size="16" fill="{t['ink']}">{escape(repo['label'])}</text>
  {text_lines(24, 70, wrap(repo['desc'], 34), 20, f'font-family="{SANS}" font-weight="400" font-size="13.5" fill="{t["ink_soft"]}"')}
  <text x="24" y="{REPO_H - 22}" font-family="{MONO}" font-size="11.5" fill="{t['muted']}">{escape(meta)}</text>
</g>
"""
    write(f"repo-{safe_slug}-{theme_name}.svg", svg(REPO_W, REPO_H, body, ["sans", "sans-b", "mono"],
          f"{repo['full_name']}: {repo['desc']} ({theme_name})", left=4 * pos, right=8 - 4 * pos))


# ---- 6 · Stack & Open Source Summary Card -----------------------------------
def stack_card(theme_name):
    t = THEMES[theme_name]
    h = 204
    body = f"""
<rect width="{W}" height="{h}" rx="14" fill="{t['bg']}"/>
{card_border(W, h, t, theme_name)}
<g class="r" {d(4.7)}>
  <text x="36" y="42" font-family="{MONO}" font-size="11.5" letter-spacing="1.1" fill="{t['muted']}">TECH STACK</text>
  <text x="36" y="80" font-family="{SERIF}" font-weight="600" font-size="23" fill="{t['ink']}">Python &#183; Flask &#183; C++</text>
  <text x="36" y="114" font-family="{SANS}" font-weight="400" font-size="14.5" fill="{t['ink_soft']}">TypeScript &#183; JavaScript &#183; HTML5 &#183; CSS3</text>
  <text x="36" y="142" font-family="{SANS}" font-weight="400" font-size="14.5" fill="{t['ink_soft']}">Playwright &#183; n8n &#183; Git &#183; GitHub</text>
  <text x="36" y="176" font-family="{MONO}" font-size="11.5" fill="{t['tech']}">Hacktoberfest 26 Winner &#183; Batch of 2030</text>
</g>
<rect class="f" {d(4.7)} x="440" y="30" width="1" height="144" fill="{t['rule']}"/>
<g class="r" {d(4.85)}>
  <text x="476" y="42" font-family="{MONO}" font-size="11.5" letter-spacing="1.1" fill="{t['muted']}">OPEN SOURCE &#38; 2027 GOALS</text>
  <text x="476" y="76" font-family="{SANS}" font-weight="700" font-size="14" fill="{t['ink']}">Oppia <tspan font-weight="400" fill="{t['ink_soft']}">&#8212; oppia/oppia (translation PRs, #28613)</tspan></text>
  <text x="476" y="104" font-family="{SANS}" font-weight="700" font-size="14" fill="{t['ink']}">FOSSASIA <tspan font-weight="400" fill="{t['ink_soft']}">&#8212; org member &#183; eventyay PRs &#38; reviews</tspan></text>
  <text x="476" y="132" font-family="{SANS}" font-weight="700" font-size="14" fill="{t['ink']}">Mesa <tspan font-weight="400" fill="{t['ink_soft']}">&#8212; mesa-examples (merged/open PRs, issues)</tspan></text>
  <text x="476" y="160" font-family="{SANS}" font-weight="700" font-size="14" fill="{t['ink']}">QuizMaster <tspan font-weight="400" fill="{t['ink_soft']}">&#8212; niat-web/QuizMaster (Python)</tspan></text>
  <text x="476" y="184" font-family="{MONO}" font-size="11" fill="{t['oss']}">Target: GSoC 2027 &#183; sustained upstream contributions</text>
</g>
"""
    write(f"stack-{theme_name}.svg", svg(W, h, body, ["serif", "sans", "sans-b", "mono"],
          "Tech stack: Python, Flask, C++, TypeScript, JavaScript, HTML5, CSS3, Playwright, n8n, Git, GitHub. Open source: Oppia, FOSSASIA, Mesa, QuizMaster. Target: GSoC 2027."))


if __name__ == "__main__":
    data = json.load(open(DATA, encoding="utf-8"))
    repos = json.load(open(REPOS_DATA, encoding="utf-8"))

    for theme_name in ["light", "dark"]:
        t = THEMES[theme_name]
        hero(theme_name)
        heatmap(data, theme_name)
        activity(data, theme_name)
        tile("build", "BUILD", t["tech"], "#ffffff", "6", "pinned",
             "QuizMaster, obsidia, omnicast-tv, portfolio & Focus Break.", 3.0, 0, theme_name, font_size=36)
        tile("oss", "OPEN SOURCE", t["oss"], "#ffffff", "4", "ecosystems",
             "Oppia, FOSSASIA (org member), Mesa & niat-web.", 3.22, 1, theme_name, font_size=31)
        tile("focus", "TARGET", t["agent"], "#ffffff", "2027", "GSoC",
             "Hacktoberfest 26 Winner. Python, Flask, TS & n8n.", 3.44, 2, theme_name, font_size=34)
        section_title("coding", "What I'm", "building & contributing", theme_name)
        for idx, repo in enumerate(repos):
            repo_card(idx, repo, theme_name)
        stack_card(theme_name)
