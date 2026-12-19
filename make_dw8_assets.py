#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""dw8-android-violet: the Dynasty Warriors 8 XL launcher's own art (no game images): two crossed
halberds and a violet flame on Basara's violet, as reo_assets_violet / bsr_icons.
    python3 make_dw8_assets.py <out dir>"""
import io
import math
import sys
from pathlib import Path

import cairocffi as cairo
from PIL import Image, ImageFilter

out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)


def halberd(c, s):
    """One halberd along +y (from -1 to 1), in a unit box scaled by s."""
    c.save()
    c.scale(s, s)
    # shaft
    c.rectangle(-0.035, -0.62, 0.07, 1.55)
    c.fill()
    # grip bands
    for y in (0.35, 0.47):
        c.rectangle(-0.06, y, 0.12, 0.035)
        c.fill()
    # spear tip
    c.move_to(0, -1.0)
    c.curve_to(0.09, -0.85, 0.08, -0.72, 0.05, -0.62)
    c.line_to(-0.05, -0.62)
    c.curve_to(-0.08, -0.72, -0.09, -0.85, 0, -1.0)
    c.fill()
    # crescent blade (one side), as on a ji
    c.move_to(0.03, -0.58)
    c.curve_to(0.30, -0.66, 0.40, -0.48, 0.34, -0.30)
    c.curve_to(0.26, -0.40, 0.15, -0.42, 0.03, -0.40)
    c.close_path()
    c.fill()
    # small back spike
    c.move_to(-0.03, -0.55)
    c.line_to(-0.16, -0.50)
    c.line_to(-0.03, -0.45)
    c.close_path()
    c.fill()
    c.restore()


def flame(c, s):
    c.save()
    c.scale(s, s)
    c.move_to(0, -0.55)
    c.curve_to(0.22, -0.30, 0.30, -0.05, 0.16, 0.16)
    c.curve_to(0.10, 0.25, -0.10, 0.25, -0.16, 0.16)
    c.curve_to(-0.26, 0.00, -0.18, -0.12, -0.08, -0.20)
    c.curve_to(-0.06, -0.08, 0.00, -0.05, 0.03, -0.12)
    c.curve_to(0.06, -0.25, 0.04, -0.40, 0, -0.55)
    c.close_path()
    g = cairo.LinearGradient(0, -0.55, 0, 0.25)
    g.add_color_stop_rgb(0, 0.86, 0.78, 1.0)
    g.add_color_stop_rgb(1, 0.55, 0.24, 1.0)
    c.set_source(g)
    c.fill()
    c.restore()


def emblem(size, transparent=True, scale=1.0):
    """The emblem alone (white halberds, violet flame) with a soft glow, RGBA."""
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, size, size)
    c = cairo.Context(surf)
    c.translate(size / 2, size / 2)
    s = size * 0.36 * scale
    c.set_source_rgb(0.95, 0.93, 1.0)
    for ang in (-38, 38):
        c.save()
        c.rotate(math.radians(ang))
        halberd(c, s)
        c.restore()
        c.set_source_rgb(0.95, 0.93, 1.0)
    c.translate(0, s * 0.62)
    flame(c, s * 0.75)
    img = Image.frombuffer('RGBA', (size, size), bytes(surf.get_data()), 'raw', 'BGRA', 0, 1).copy()
    glow = img.split()[3].filter(ImageFilter.GaussianBlur(size * 0.02))
    halo = Image.new('RGBA', (size, size), (196, 161, 255, 0))
    halo.putalpha(glow.point(lambda v: int(v * 0.7)))
    return Image.alpha_composite(halo, img)


def background(w, h, rays=True):
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, w, h)
    c = cairo.Context(surf)
    cx, cy, r = w * 0.5, h * 0.42, max(w, h) * 0.75
    g = cairo.RadialGradient(cx, cy * 0.7, 0, cx, cy, r)
    g.add_color_stop_rgb(0, 0.36, 0.17, 0.71)
    g.add_color_stop_rgb(0.55, 0.20, 0.08, 0.42)
    g.add_color_stop_rgb(1, 0.07, 0.03, 0.15)
    c.set_source(g)
    c.paint()
    if rays:
        c.set_line_width(max(1, w / 400))
        for i in range(12):
            a = i * math.pi / 6 + 0.13
            c.move_to(cx, cy)
            c.line_to(cx + math.cos(a) * r * 2, cy + math.sin(a) * r * 2)
        c.set_source_rgba(0.75, 0.60, 1.0, 0.10)
        c.stroke()
    return Image.frombuffer('RGBA', (w, h), bytes(surf.get_data()), 'raw', 'BGRA', 0, 1).convert('RGB')


def webp(img, name, **kw):
    img.save(out / name, 'WEBP', quality=90, method=4, **kw)


# Square icon (512) and profile picture (256).
icon = background(512, 512).convert('RGBA')
icon.alpha_composite(emblem(512, scale=1.05))
webp(icon.convert('RGB'), 'icon.webp')
prof = background(256, 256).convert('RGBA')
prof.alpha_composite(emblem(256, scale=1.1))
webp(prof.convert('RGB'), 'ic_profile_dw8.webp')
# Adaptive icon layers (432, the emblem inside the 66 % safe zone).
webp(background(432, 432), 'ic_dw8_background.webp')
webp(emblem(432, scale=0.72), 'ic_dw8_foreground.webp', lossless=True)
# Legacy launcher icons: square and round.
for d, px in (('mdpi', 48), ('hdpi', 72), ('xhdpi', 96), ('xxhdpi', 144), ('xxxhdpi', 192)):
    big = icon.resize((px * 4, px * 4), Image.LANCZOS)
    mask = Image.new('L', big.size, 0)
    from PIL import ImageDraw
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, big.width - 1, big.height - 1), radius=big.width // 5, fill=255)
    sq = Image.new('RGBA', big.size, (0, 0, 0, 0)); sq.paste(big, (0, 0), mask)
    webp(sq.resize((px, px), Image.LANCZOS), f'ic_launcher-{d}.webp', lossless=True)
    mask = Image.new('L', big.size, 0)
    ImageDraw.Draw(mask).ellipse((0, 0, big.width - 1, big.height - 1), fill=255)
    rd = Image.new('RGBA', big.size, (0, 0, 0, 0)); rd.paste(big, (0, 0), mask)
    webp(rd.resize((px, px), Image.LANCZOS), f'ic_launcher_round-{d}.webp', lossless=True)
# Wallpaper (1080x2400): dark violet, the emblem faint low on the screen.
wall = background(1080, 2400)
dark = Image.new('RGB', wall.size, (10, 5, 22))
wall = Image.blend(wall, dark, 0.55).convert('RGBA')
em = emblem(900, scale=1.0)
em.putalpha(em.split()[3].point(lambda v: int(v * 0.16)))
wall.alpha_composite(em, (90, 1250))
wall.convert('RGB').save(out / 'bg_wallpaper.jpeg', 'JPEG', quality=85)
print('dw8 assets:', ', '.join(sorted(p.name for p in out.iterdir())))
