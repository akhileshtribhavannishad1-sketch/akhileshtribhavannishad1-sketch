#!/usr/bin/env python3
"""
Build high-resolution, faithful planet, dust-ring, and craggy asteroid rock
assets matching the grainy cyan-mint-on-black aesthetic of the source moon art.

Generates:
  assets/sphere-{dark,light}.png
  assets/ring-inner-{dark,light}.png
  assets/ring-outer-{dark,light}.png
  assets/rocks/rock-{0..13}-{dark,light}.png

Uses only Pillow + Python standard library.
"""
import math
import os
import random
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
ASSETS = os.path.join(ROOT, "assets")
ROCKS_DIR = os.path.join(ASSETS, "rocks")

DEFAULT_SRC = (
    "/home/akhilesh/.gemini/antigravity/brain/"
    "3b3009ac-6d22-479b-a20f-60c33fae6b8d/.user_uploaded/"
    "media_1798647898740_9fe90ac8.jpg"
)


# ---- Palette mapping --------------------------------------------------------
def dark_color(lum, jitter=0.0):
    """Map normalized luminance [0..1] to the exact source mint-cyan-on-obsidian ramp."""
    v = max(0.0, min(1.0, lum + jitter))
    stops = [
        (0.00, (5, 10, 11)),
        (0.18, (15, 29, 28)),
        (0.36, (44, 72, 66)),
        (0.56, (94, 134, 123)),
        (0.76, (148, 194, 179)),
        (0.92, (198, 240, 224)),
        (1.00, (224, 255, 244)),
    ]
    return _lerp_ramp(stops, v)


def light_color(lum, jitter=0.0):
    """Map normalized luminance [0..1] to crisp deep-cobalt ink on warm paper (#f3f3f1)."""
    v = max(0.0, min(1.0, lum + jitter))
    # Inverted contrast: dark moon shadow = deep navy ink, lit face = crisp pale slate-blue
    stops = [
        (0.00, (24, 44, 92)),
        (0.22, (42, 68, 130)),
        (0.45, (72, 100, 168)),
        (0.70, (124, 148, 206)),
        (0.88, (186, 200, 232)),
        (1.00, (226, 231, 242)),
    ]
    return _lerp_ramp(stops, v)


def _lerp_ramp(stops, v):
    for i in range(len(stops) - 1):
        t0, c0 = stops[i]
        t1, c1 = stops[i + 1]
        if v <= t1:
            f = (v - t0) / max(1e-6, (t1 - t0))
            return (
                int(round(c0[0] + (c1[0] - c0[0]) * f)),
                int(round(c0[1] + (c1[1] - c0[1]) * f)),
                int(round(c0[2] + (c1[2] - c0[2]) * f)),
            )
    return stops[-1][1]


def clamp(v, lo=0.0, hi=1.0):
    return lo if v < lo else (hi if v > hi else v)


def smoothstep(edge0, edge1, x):
    t = clamp((x - edge0) / max(1e-6, edge1 - edge0))
    return t * t * (3.0 - 2.0 * t)


# ---- Clean moon sphere extraction -------------------------------------------
def build_spheres(src_path):
    im = Image.open(src_path).convert("RGB")
    px = im.load()
    # Measured exact circle on source 632x462 image (shifted slightly down to clear top halo)
    CX, CY, R = 274.0, 206.5, 97.5
    out_size = 240
    margin = 6.0
    scale = (R + margin) * 2.0 / out_size
    half = out_size / 2.0

    rng = random.Random(42)

    sphere_dark = Image.new("RGBA", (out_size, out_size), (0, 0, 0, 0))
    sphere_light = Image.new("RGBA", (out_size, out_size), (0, 0, 0, 0))
    sd = sphere_dark.load()
    sl = sphere_light.load()

    for oy in range(out_size):
        for ox in range(out_size):
            dx = (ox + 0.5 - half) * scale
            dy = (oy + 0.5 - half) * scale
            dist = math.hypot(dx, dy)
            if dist > R + 1.4:
                continue

            # Anti-aliased circular edge
            if dist <= R - 0.9:
                alpha = 255
            else:
                alpha = int(round(255 * clamp((R + 0.9 - dist) / 1.8)))
            if alpha <= 0:
                continue

            sx = max(0, min(im.width - 1, int(round(CX + dx))))
            sy = max(0, min(im.height - 1, int(round(CY + dy))))
            r, g, b = px[sx, sy]
            lum = (0.299 * r + 0.587 * g + 0.114 * b) / 255.0

            # Clean stray foreground bright pebbles overlapping the bottom-right night side
            # Terminator curve leans slightly right at top and curves toward bottom-center
            nx = dx / R
            ny = dy / R
            # Natural sphere terminator in source image
            term_x = 0.24 - 0.18 * ny + 0.08 * (1.0 - ny * ny)
            shadow_mask = smoothstep(term_x - 0.12, term_x + 0.28, nx)

            # Bottom overlap zone where a couple of ring rocks poke into the sphere rim
            bottom_clean = smoothstep(0.59, 0.80, ny) * smoothstep(-0.14, 0.16, nx)
            # Clear small bright speck in lower-right terminator shadow
            mid_speck = smoothstep(0.20, 0.34, nx) * smoothstep(0.32, 0.52, ny) * (1.0 if lum > 0.15 else 0.0)
            kill_rock = max(
                bottom_clean,
                mid_speck,
                smoothstep(0.42, 0.60, nx) * (1.0 if lum > 0.18 else 0.0),
            )
            if kill_rock > 0.0:
                # Replace foreground rock pixels cleanly with dark cratered lunar night-side noise
                grain = rng.uniform(-0.02, 0.03)
                night_lum = clamp(0.03 + 0.05 * (1.0 - shadow_mask) + grain, 0.0, 0.16)
                lum = lum * (1.0 - kill_rock) + night_lum * kill_rock

            # Push subtle night-side depth so dark half blends crisply while remaining opaque
            if nx > 0.45:
                lum *= clamp(1.0 - 0.72 * smoothstep(0.45, 0.85, nx), 0.18, 1.0)

            # Slight contrast polish matching original high-contrast grainy look
            lum = clamp(lum ** 0.94, 0.0, 1.0)

            # Slight dark rim on far bottom-right edge, crisp bright rim on sunlit left edge
            rd, gd, bd = dark_color(lum)
            # Keep deep obsidian shadow pure enough to match GitHub #0d1117 seamlessly
            if lum < 0.05:
                rd, gd, bd = 6, 11, 13
            sd[ox, oy] = (rd, gd, bd, alpha)

    # Also tighten slightly above top-left limb so no black sky pixel leaks in light mode
            if lum < 0.06 and ny < -0.55 and nx < 0.05:
                continue
            # Light theme: crisp blue-ink moon where shadowed right side is rich navy
            # and sunlit left side is crisp slate-white paper glow (still opaque to occlude back ring!)
            rl, gl, bl = light_color(lum)
            sl[ox, oy] = (rl, gl, bl, alpha)

    sphere_dark.save(os.path.join(ASSETS, "sphere-dark.png"), optimize=True)
    sphere_light.save(os.path.join(ASSETS, "sphere-light.png"), optimize=True)
    print("wrote assets/sphere-dark.png & sphere-light.png")


# ---- Stippled concentric asteroid dust disks -------------------------------
def build_dust_disk(filename, size, r_inner, r_outer, n_grains, n_pebbles, seed, dark=True):
    """
    Build a top-down circular stippled asteroid dust disk PNG with pure alpha.
    When placed inside SVG `scale(1, 0.34)` and rotated 0..360 deg via animateTransform,
    every single grain orbits smoothly along a true 3D perspective-correct ellipse!
    """
    rng = random.Random(seed)
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    c = size / 2.0
    max_r = size * 0.49
    ri = r_inner * max_r
    ro = r_outer * max_r
    band_w = ro - ri

    # 1. Very soft underlying smoky stipple band so disk has continuous density like Image 1
    px = im.load()
    for y in range(size):
        dy = y + 0.5 - c
        for x in range(size):
            dx = x + 0.5 - c
            r = math.hypot(dx, dy)
            if r < ri - 12 or r > ro + 16:
                continue
            ang = math.atan2(dy, dx)
            # Subtle organic density waves so rotation is unmistakably visible!
            wave = (
                0.76
                + 0.16 * math.sin(ang * 3.0 + 0.7)
                + 0.12 * math.sin(ang * 7.0 - 1.3)
                + 0.09 * math.sin(ang * 13.0 + 2.1)
                + 0.10 * math.sin((r - ri) / max(1.0, band_w) * math.pi * 2.5 + ang * 2.0)
            )
            edge_in = smoothstep(ri - 10, ri + band_w * 0.24, r)
            edge_out = 1.0 - smoothstep(ro - band_w * 0.28, ro + 12, r)
            radial = edge_in * edge_out * clamp(wave, 0.22, 1.0)
            if radial <= 0.01:
                continue
            # Sandy stippled noise (sparse grainy texture, never flat smooth gradient!)
            n = rng.random()
            if n > radial * 0.70:
                continue
            lum = clamp(0.18 + 0.42 * (n / max(0.05, radial)) + rng.uniform(-0.08, 0.08))
            if dark:
                rgb = dark_color(lum)
                a = int(round(radial * rng.uniform(55, 165)))
            else:
                # For light mode, use darker ink tones for delicate stipple visibility
                rgb = light_color(1.0 - lum * 0.72)
                a = int(round(radial * rng.uniform(45, 145)))
            px[x, y] = (rgb[0], rgb[1], rgb[2], a)

    # 2. Dense fine dust grains (crisp 1-2px stippled particles with clumped streams)
    n_streams = 5
    stream_centers = [ri + band_w * rng.uniform(0.18, 0.82) for _ in range(n_streams)]
    stream_phases = [rng.uniform(0, math.tau) for _ in range(n_streams)]

    for i in range(n_grains):
        if i % 3 == 0:
            # Clumped orbital stream for clear rotational motion cue
            si = i % n_streams
            ang = rng.uniform(0, math.tau)
            r = stream_centers[si] + rng.gauss(0, band_w * 0.09) + 6.0 * math.sin(ang * 2.0 + stream_phases[si])
        else:
            ang = rng.uniform(0, math.tau)
            u = rng.betavariate(2.0, 2.0)
            r = ri + band_w * (u * 1.06 - 0.03)
        if r < ri - 10 or r > ro + 14:
            continue
        x = c + r * math.cos(ang)
        y = c + r * math.sin(ang)

        # Slightly tall ellipse compensates for scale(1, 0.34) so specks appear naturally round!
        rx_p = rng.choice([0.9, 1.1, 1.3, 1.6])
        ry_p = rx_p * rng.uniform(1.6, 2.3)
        lum = rng.uniform(0.28, 0.96)
        if dark:
            rgb = dark_color(lum)
            a = int(round(rng.uniform(120, 250)))
        else:
            rgb = light_color(1.0 - lum * 0.85)
            a = int(round(rng.uniform(110, 235)))
        dr.ellipse([x - rx_p, y - ry_p, x + rx_p, y + ry_p], fill=(rgb[0], rgb[1], rgb[2], a))

    # 3. Scattered bright micro-pebbles (slightly larger grainy chips inside the dust)
    for _ in range(n_pebbles):
        ang = rng.uniform(0, math.tau)
        # Cluster some bright pebbles in arcs for rich asymmetric visual rhythm
        if rng.random() < 0.45:
            ang = (rng.choice([0.4, 2.1, 3.8, 5.2]) + rng.gauss(0, 0.42)) % math.tau
        r = ri + band_w * clamp(rng.betavariate(1.8, 1.8), 0.04, 0.96)
        x = c + r * math.cos(ang)
        y = c + r * math.sin(ang)
        pr = rng.uniform(1.6, 3.2)
        py_stretch = pr * 1.9
        # Draw tiny craggy shaded pebble (bright top-left, dark underside)
        lum_hi = rng.uniform(0.68, 0.98)
        lum_lo = rng.uniform(0.16, 0.40)
        c_hi = dark_color(lum_hi) if dark else light_color(0.08)
        c_lo = dark_color(lum_lo) if dark else light_color(0.32)
        dr.ellipse([x - pr, y - py_stretch, x + pr, y + py_stretch], fill=(c_lo[0], c_lo[1], c_lo[2], 235))
        dr.ellipse(
            [x - pr * 0.85, y - py_stretch * 0.85, x + pr * 0.35, y + py_stretch * 0.25],
            fill=(c_hi[0], c_hi[1], c_hi[2], 245),
        )

    out_path = os.path.join(ASSETS, filename)
    # Palette-quantize with FASTOCTREE to keep crisp stippled alpha while slashing PNG size ~3x
    q = im.quantize(colors=96, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE)
    q.save(out_path, optimize=True)
    print(f"wrote assets/{filename} ({os.path.getsize(out_path) // 1024} KB)")


# ---- Realistic craggy stippled asteroid boulder sprites ---------------------
def _hash2(ix, iy, seed):
    h = (ix * 374761393 + iy * 668265263 + seed * 1442695041) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((h ^ (h >> 16)) & 0xFFFFFF) / float(0xFFFFFF)


def _value_noise(x, y, seed):
    ix = math.floor(x)
    iy = math.floor(y)
    fx = x - ix
    fy = y - iy
    ux = fx * fx * (3.0 - 2.0 * fx)
    uy = fy * fy * (3.0 - 2.0 * fy)
    a = _hash2(ix, iy, seed)
    b = _hash2(ix + 1, iy, seed)
    c = _hash2(ix, iy + 1, seed)
    d = _hash2(ix + 1, iy + 1, seed)
    return a + (b - a) * ux + (c - a) * uy + (a - b - c + d) * ux * uy


def _fbm(x, y, seed, octaves=4):
    val = 0.0
    amp = 0.5
    freq = 1.0
    norm = 0.0
    for o in range(octaves):
        val += amp * _value_noise(x * freq, y * freq, seed + o * 31)
        norm += amp
        amp *= 0.5
        freq *= 2.05
    return val / norm


def build_rock_sprite(idx, out_size, elongated, angularity, seed, dark=True):
    """
    Generate a 3x-supersampled ultra-crisp, realistic, craggy, pockmarked,
    stippled lunar asteroid boulder lit dramatically from the left/top-left.
    Zero flat polygons, zero blurry edges, zero circular dot artifacts!
    """
    rng = random.Random(seed)
    ss = 2  # 2x supersampling -> crisp anti-aliased edge
    sz = out_size * ss
    c = sz / 2.0
    max_rad = sz * 0.40

    # Build angular, chiseled, convex-ish boulder silhouette via random fracture half-planes
    # (never star-spikes or flowers — real fractured rocky asteroid chunks!)
    n_planes = rng.randint(6, 10)
    planes = []
    for p in range(n_planes):
        ang = (p + rng.uniform(-0.32, 0.32)) * (math.tau / n_planes)
        dist = rng.uniform(0.70, 0.94) - angularity * rng.uniform(0.0, 0.08)
        planes.append((math.cos(ang), math.sin(ang), dist))
    tilt = rng.uniform(-0.85, 0.85)
    sx_ell = 1.0 + elongated * 0.42
    sy_ell = 1.0 - elongated * 0.25

    # Pre-place 2-5 tiny sculpted impact craters across the rock face
    craters = []
    for _ in range(rng.randint(2, 5)):
        ca = rng.uniform(0, math.tau)
        cd = rng.uniform(0.08, 0.56)
        cr = rng.uniform(0.11, 0.22)
        craters.append((cd * math.cos(ca), cd * math.sin(ca), cr))

    # Light direction: strong from left / slightly top-left, matching the moon!
    lx, ly, lz = -0.84, -0.34, 0.42
    llen = math.sqrt(lx * lx + ly * ly + lz * lz)
    lx, ly, lz = lx / llen, ly / llen, lz / llen

    # Compute height field inside mask first so we can derive authentic rocky normals!
    hfield = {}
    inside = set()
    cos_t, sin_t = math.cos(tilt), math.sin(tilt)

    def rock_sdf(ux, uy):
        # Intersection of random fracture half-planes + fine rocky edge chipping
        dmax = -10.0
        for px_n, py_n, pd in planes:
            dmax = max(dmax, (ux * px_n + uy * py_n) / pd)
        chip = (_fbm(ux * 3.8 + 7.0, uy * 3.8 + 7.0, seed + 55, octaves=3) - 0.5) * 0.16
        return dmax + chip

    for y in range(sz):
        for x in range(sz):
            dx0 = (x + 0.5 - c) / max_rad
            dy0 = (y + 0.5 - c) / max_rad
            # Rotate into rock's local frame
            ux = (dx0 * cos_t + dy0 * sin_t) / sx_ell
            uy = (-dx0 * sin_t + dy0 * cos_t) / sy_ell
            rn = rock_sdf(ux, uy)
            if rn > 1.07:
                continue

            # Rounded-angular dome height
            if rn < 1.0:
                dome = math.sqrt(max(0.0, 1.0 - (max(0.0, rn) * 0.90) ** 2))
            else:
                dome = 0.0

            # Multi-octave rocky ridge & fracture bump map
            n_coarse = _fbm(ux * 2.6 + 5.0, uy * 2.6 + 5.0, seed + 10, octaves=4)
            n_fine = _fbm(ux * 8.0 + 13.0, uy * 8.0 + 13.0, seed + 99, octaves=3)
            # Ridged noise creates real chiseled asteroid facets and crags!
            ridge = 1.0 - abs(n_coarse * 2.0 - 1.0)
            height = dome * 0.68 + ridge * 0.48 + (n_fine - 0.5) * 0.26

            # Carve realistic craters with slight raised rim
            for crx, cry, crr in craters:
                dc = math.hypot(ux - crx, uy - cry) / crr
                if dc < 1.0:
                    height -= (1.0 - dc * dc) * 0.28
                elif dc < 1.38:
                    rim = 1.0 - abs(dc - 1.12) / 0.26
                    height += max(0.0, rim) * 0.09

            hfield[(x, y)] = (height, rn, n_fine)
            if rn <= 1.04:
                inside.add((x, y))

    im = Image.new("RGBA", (sz, sz), (0, 0, 0, 0))
    px = im.load()

    for (x, y) in inside:
        height, rn, n_fine = hfield[(x, y)]
        alpha = 255 if rn <= 0.95 else int(round(255 * clamp((1.03 - rn) / 0.08)))
        if alpha <= 0:
            continue

        # Surface normal via central differences on height field
        hl = hfield.get((x - 1, y), (height * 0.65, 1.0, 0.5))[0]
        hr = hfield.get((x + 1, y), (height * 0.65, 1.0, 0.5))[0]
        hu = hfield.get((x, y - 1), (height * 0.65, 1.0, 0.5))[0]
        hd = hfield.get((x, y + 1), (height * 0.65, 1.0, 0.5))[0]

        bump = 3.2
        nx = (hl - hr) * bump
        ny = (hu - hd) * bump
        nz = 1.0
        nlen = math.sqrt(nx * nx + ny * ny + nz * nz)
        nx, ny, nz = nx / nlen, ny / nlen, nz / nlen

        # Lambertian + harsh crater contrast + grainy stipple matching Image 1
        ndotl = nx * lx + ny * ly + nz * lz
        stipple = (rng.random() - 0.5) * 0.14 + (n_fine - 0.5) * 0.16
        # Dramatic left-lit crescent shadow just like the moon
        ux_glob = (x + 0.5 - c) / max_rad
        left_bias = clamp(0.62 - ux_glob * 0.68, 0.0, 1.0)
        raw_lum = ndotl * 0.85 + left_bias * 0.42 + stipple
        # High-contrast rocky curve so highlights glow crisp mint and shadow crevices fall pitch black
        lum = clamp((raw_lum - 0.08) * 1.18, 0.0, 1.0) ** 1.08

        # Subtle crisp rim highlight on lit edge
        if rn > 0.82 and ux_glob < -0.15:
            lum = clamp(lum + 0.12, 0.0, 1.0)

        if dark:
            rgb = dark_color(lum)
        else:
            rgb = light_color(lum)
        px[x, y] = (rgb[0], rgb[1], rgb[2], alpha)

    # Crisp downsample to final sprite resolution
    out = im.resize((out_size, out_size), Image.Resampling.LANCZOS)
    suffix = "dark" if dark else "light"
    os.makedirs(ROCKS_DIR, exist_ok=True)
    path = os.path.join(ROCKS_DIR, f"rock-{idx}-{suffix}.png")
    out.save(path, optimize=True)


def build_all_rocks():
    # Curated variety: heavy hero boulders, jagged mid rocks, angular shards, chunky pebbles
    specs = [
        # (out_size, elongated, angularity, seed)
        (46, 0.25, 0.85, 1001),  # 0: hero craggy boulder
        (42, 0.55, 0.95, 1002),  # 1: wide hero slab rock
        (38, 0.18, 0.90, 1003),  # 2: chunky cratered rock
        (34, 0.72, 1.05, 1004),  # 3: sharp elongated asteroid shard
        (32, 0.30, 0.88, 1005),  # 4: medium rough boulder
        (28, 0.48, 0.98, 1006),  # 5: angular jagged chunk
        (26, 0.12, 0.80, 1007),  # 6: compact pockmarked stone
        (24, 0.65, 1.00, 1008),  # 7: sliver stone fragment
        (22, 0.35, 0.90, 1009),  # 8: small craggy rock
        (20, 0.22, 0.85, 1010),  # 9: rough pebble chunk
        (18, 0.52, 0.96, 1011),  # 10: angular gravel chip
        (16, 0.28, 0.82, 1012),  # 11: crisp stone chip
        (14, 0.40, 0.92, 1013),  # 12: small debris chip
        (12, 0.20, 0.80, 1014),  # 13: bright tiny pebble
    ]
    for idx, (sz, el, ang, seed) in enumerate(specs):
        build_rock_sprite(idx, sz, el, ang, seed, dark=True)
        build_rock_sprite(idx, sz, el, ang, seed, dark=False)
    print(f"wrote {len(specs) * 2} rock sprites into assets/rocks/")


def main():
    src = DEFAULT_SRC
    if not os.path.exists(src):
        raise SystemExit(f"Source image not found: {src}")
    build_spheres(src)
    # Inner fast dust band: rich sandy stipple hugging the moon
    build_dust_disk("ring-inner-dark.png", 460, 0.46, 0.77, n_grains=5200, n_pebbles=115, seed=701, dark=True)
    build_dust_disk("ring-inner-light.png", 460, 0.46, 0.77, n_grains=5200, n_pebbles=115, seed=701, dark=False)
    # Outer slower drifting dust band: overlapping seamlessly into billowing outer debris
    build_dust_disk("ring-outer-dark.png", 500, 0.62, 0.98, n_grains=5600, n_pebbles=130, seed=902, dark=True)
    build_dust_disk("ring-outer-light.png", 500, 0.62, 0.98, n_grains=5600, n_pebbles=130, seed=902, dark=False)
    build_all_rocks()


if __name__ == "__main__":
    main()
