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
def planet_artwork(theme_name):
    import random
    from PIL import Image as _PILImage

    t = THEMES[theme_name]
    sphere_path = os.path.join(ASSETS, f"sphere-{theme_name}.png")
    ring_in_path = os.path.join(ASSETS, f"ring-inner-{theme_name}.png")
    ring_out_path = os.path.join(ASSETS, f"ring-outer-{theme_name}.png")
    rocks_dir = os.path.join(ASSETS, "rocks")
    if not (
        os.path.exists(sphere_path)
        and os.path.exists(ring_in_path)
        and os.path.exists(ring_out_path)
        and os.path.isdir(rocks_dir)
    ):
        return ""

    # Hero card planet composition (right half of 880x432 card)
    cx, cy = 660.0, 214.0
    sw = 152.0  # sphere image size (includes tiny margin around ~71.5px moon radius)
    sx = cx - sw / 2.0
    sy = cy - sw / 2.0
    tilt_deg = -22
    sy_ring = 0.34
    ring_in_sz = 360.0
    ring_out_sz = 368.0

    sphere_b64 = base64.b64encode(open(sphere_path, "rb").read()).decode()
    ring_in_b64 = base64.b64encode(open(ring_in_path, "rb").read()).decode()
    ring_out_b64 = base64.b64encode(open(ring_out_path, "rb").read()).decode()

    # Load all 14 craggy stippled asteroid boulder sprites once into <defs>
    rock_defs = []
    rock_sizes = []
    for idx in range(14):
        rp = os.path.join(rocks_dir, f"rock-{idx}-{theme_name}.png")
        if not os.path.exists(rp):
            continue
        with _PILImage.open(rp) as rim:
            rw, rh = rim.size
        rb64 = base64.b64encode(open(rp, "rb").read()).decode()
        rid = f"rk_{idx}_{theme_name}"
        rock_defs.append(
            f'<image id="{rid}" href="data:image/png;base64,{rb64}" '
            f'x="{-rw / 2:.1f}" y="{-rh / 2:.1f}" width="{rw}" height="{rh}"/>'
        )
        rock_sizes.append(rid)

    if not rock_sizes:
        return ""

    if theme_name == "dark":
        aura_col = "#36d7c4"
        aura_op = "0.20"
        dust_op_in = "0.94"
        dust_op_out = "0.88"
        shadow_col = "#0d1117"
        shadow_op = "0.86"
        star_col = "#d8fff6"
    else:
        aura_col = "#2f55ff"
        aura_op = "0.08"
        dust_op_in = "0.82"
        dust_op_out = "0.74"
        shadow_col = "#1c2d5c"
        shadow_op = "0.14"
        star_col = "#3152a8"

    # Subtle distant stars far outside the ring for quiet cosmic depth
    stars = [
        (486, 62, 1.1, 0.2, 3.1),
        (542, 46, 1.4, 0.9, 3.6),
        (618, 38, 1.0, 1.6, 2.8),
        (764, 52, 1.5, 0.4, 3.4),
        (838, 92, 1.2, 1.3, 2.9),
        (848, 330, 1.4, 0.7, 3.5),
        (752, 378, 1.1, 1.9, 3.0),
        (524, 372, 1.3, 1.1, 3.3),
    ]
    star_svg = "".join(
        f'<circle class="tw" cx="{sx_p}" cy="{sy_p}" r="{sr}" fill="{star_col}" '
        f'style="animation-delay:{sd:.1f}s;animation-duration:{sdur:.1f}s"/>'
        for sx_p, sy_p, sr, sd, sdur in stars
    )

    rng = random.Random(2027)
    orbit_defs = []
    back_stones = []
    front_stones = []

    # 84 realistic craggy stippled asteroid stones orbiting in Keplerian 3D ellipses
    # Path starts at (-rx, 0):
    #   [0.0..0.5] = BACK/TOP behind moon sphere (occluded by opaque sphere + night shadow dip)
    #   [0.5..1.0] = FRONT/BOTTOM sweeping boldly across the front of the moon sphere
    n_stones = 84
    for i in range(n_stones):
        band = i % 3
        if band == 0:  # inner dense fast belt hugging the moon
            rx = rng.uniform(86.0, 118.0)
            ry = rx * rng.uniform(sy_ring - 0.015, sy_ring + 0.015)
            dur = rng.uniform(18.0, 25.0)
            rk_idx = rng.choice([5, 6, 7, 8, 9, 10, 11, 12, 13])
            scale = rng.uniform(0.55, 0.88)
        elif band == 1:  # main mid belt packed with dramatic hero boulders
            rx = rng.uniform(118.0, 152.0)
            ry = rx * rng.uniform(sy_ring - 0.015, sy_ring + 0.015)
            dur = rng.uniform(27.0, 38.0)
            rk_idx = rng.choice([0, 1, 2, 3, 4, 5, 6, 7, 8, 9])
            scale = rng.uniform(0.46, 0.84)
        else:  # outer slower drifting chunks & debris fragments
            rx = rng.uniform(152.0, 184.0)
            ry = rx * rng.uniform(sy_ring - 0.02, sy_ring + 0.015)
            dur = rng.uniform(40.0, 56.0)
            rk_idx = rng.choice([0, 1, 2, 4, 5, 7, 8, 10, 11, 12, 13])
            scale = rng.uniform(0.38, 0.78)

        pid = f"sp_{i}_{theme_name}"
        orbit_defs.append(
            f'<path id="{pid}" d="M {-rx:.1f},0 A {rx:.1f},{ry:.1f} 0 0,1 {rx:.1f},0 A {rx:.1f},{ry:.1f} 0 0,1 {-rx:.1f},0"/>'
        )
        rid = rock_sizes[rk_idx % len(rock_sizes)]
        phase = ((i / n_stones) + rng.uniform(-0.010, 0.010)) % 1.0
        begin = -phase * dur
        # Subtle natural libration keeps left-side lighting believable & cohesive with the moon
        wob_ang = rng.uniform(4.0, 11.0)
        wob_dur = rng.uniform(7.0, 14.0)
        wob_begin = -rng.uniform(0.0, wob_dur)
        base_tilt = rng.uniform(-16.0, 16.0)
        s_front = scale * 1.08
        s_back = scale * 0.84

        def make_stone(is_front):
            if is_front:
                # Crisp foreground presence with subtle depth scale peak at front center
                op_vals = "0;0;0.96;1;0.96;0"
                op_kt = "0;0.494;0.50;0.75;0.994;1"
                sc_val = f"{s_front:.2f}"
            else:
                # Gentle dip through moon's cast night shadow on the upper-right back arc
                op_vals = "0.78;0.82;0.34;0.14;0;0;0.78"
                op_kt = "0;0.16;0.34;0.48;0.50;0.994;1"
                sc_val = f"{s_back:.2f}"
            return (
                f'<g opacity="0">'
                f'<animate attributeName="opacity" values="{op_vals}" '
                f'keyTimes="{op_kt}" dur="{dur:.2f}s" begin="{begin:.2f}s" repeatCount="indefinite"/>'
                f'<animateMotion dur="{dur:.2f}s" begin="{begin:.2f}s" repeatCount="indefinite">'
                f'<mpath href="#{pid}"/>'
                f'</animateMotion>'
                f'<g transform="scale({sc_val}) rotate({base_tilt:.1f})">'
                f'<g>'
                f'<animateTransform attributeName="transform" type="rotate" '
                f'values="{-wob_ang:.1f};{wob_ang:.1f};{-wob_ang:.1f}" '
                f'dur="{wob_dur:.2f}s" begin="{wob_begin:.2f}s" repeatCount="indefinite"/>'
                f'<use href="#{rid}"/>'
                f'</g></g></g>'
            )

        back_stones.append(make_stone(False))
        front_stones.append(make_stone(True))

    ring_in_id = f"ring_in_img_{theme_name}"
    ring_out_id = f"ring_out_img_{theme_name}"
    clip_back = f"ring_back_{theme_name}"
    clip_front = f"ring_front_{theme_name}"
    shadow_grad = f"eclipse_shadow_{theme_name}"
    tilt_group = f"translate({cx:.1f} {cy:.1f}) rotate({tilt_deg})"

    return f"""
<defs>
  <radialGradient id="planet_aura_{theme_name}" cx="50%" cy="50%" r="50%">
    <stop offset="0%" stop-color="{aura_col}" stop-opacity="{aura_op}"/>
    <stop offset="52%" stop-color="{t['tech']}" stop-opacity="0.05"/>
    <stop offset="100%" stop-color="{aura_col}" stop-opacity="0"/>
  </radialGradient>
  <linearGradient id="{shadow_grad}" x1="0%" y1="50%" x2="100%" y2="50%">
    <stop offset="0%" stop-color="{shadow_col}" stop-opacity="0"/>
    <stop offset="40%" stop-color="{shadow_col}" stop-opacity="0"/>
    <stop offset="56%" stop-color="{shadow_col}" stop-opacity="{shadow_op}"/>
    <stop offset="72%" stop-color="{shadow_col}" stop-opacity="0.22"/>
    <stop offset="100%" stop-color="{shadow_col}" stop-opacity="0"/>
  </linearGradient>
  <clipPath id="{clip_back}"><rect x="-260" y="-140" width="520" height="140"/></clipPath>
  <clipPath id="{clip_front}"><rect x="-260" y="0" width="520" height="140"/></clipPath>
  <image id="{ring_in_id}" href="data:image/png;base64,{ring_in_b64}" x="{-ring_in_sz / 2:.1f}" y="{-ring_in_sz / 2:.1f}" width="{ring_in_sz:.1f}" height="{ring_in_sz:.1f}"/>
  <image id="{ring_out_id}" href="data:image/png;base64,{ring_out_b64}" x="{-ring_out_sz / 2:.1f}" y="{-ring_out_sz / 2:.1f}" width="{ring_out_sz:.1f}" height="{ring_out_sz:.1f}"/>
  {''.join(rock_defs)}
  {''.join(orbit_defs)}
</defs>
<g class="f" {d(0.15)}>
  <ellipse class="au" cx="{cx - 12:.1f}" cy="{cy - 4:.1f}" rx="176" ry="136" fill="url(#planet_aura_{theme_name})"/>
  {star_svg}
  <!-- BACK HALF: dust disks + craggy rocks revolving behind moon -->
  <g transform="{tilt_group}">
    <g clip-path="url(#{clip_back})">
      <g transform="scale(1 {sy_ring})">
        <g opacity="{dust_op_out}">
          <animateTransform attributeName="transform" type="rotate" from="0" to="360" dur="58s" repeatCount="indefinite"/>
          <use href="#{ring_out_id}"/>
        </g>
        <g opacity="{dust_op_in}">
          <animateTransform attributeName="transform" type="rotate" from="0" to="360" dur="34s" repeatCount="indefinite"/>
          <use href="#{ring_in_id}"/>
        </g>
      </g>
      <!-- Moon cast shadow behind upper-right limb -->
      <rect x="0" y="-110" width="135" height="110" fill="url(#{shadow_grad})"/>
    </g>
    {''.join(back_stones)}
  </g>
  <!-- OPAQUE MOON SPHERE -->
  <image href="data:image/png;base64,{sphere_b64}" x="{sx:.1f}" y="{sy:.1f}" width="{sw:.1f}" height="{sw:.1f}" preserveAspectRatio="xMidYMid meet"/>
  <!-- FRONT HALF: synchronized dust disks + craggy rocks revolving in front of moon -->
  <g transform="{tilt_group}">
    <g clip-path="url(#{clip_front})">
      <g transform="scale(1 {sy_ring})">
        <g opacity="{dust_op_out}">
          <animateTransform attributeName="transform" type="rotate" from="0" to="360" dur="58s" repeatCount="indefinite"/>
          <use href="#{ring_out_id}"/>
        </g>
        <g opacity="{dust_op_in}">
          <animateTransform attributeName="transform" type="rotate" from="0" to="360" dur="34s" repeatCount="indefinite"/>
          <use href="#{ring_in_id}"/>
        </g>
      </g>
    </g>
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
