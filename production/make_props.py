#!/usr/bin/env python3
"""Generate B1-style hand-drawn props for 'The Last 5%' skit.
Style: fine slightly-irregular ink outlines, white opaque fills, limited accent colors.
"""
import math
import os
import random
from PIL import Image, ImageDraw

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "props")
os.makedirs(OUT, exist_ok=True)

INK = (38, 34, 30, 255)          # near-black warm ink
WHITE = (255, 255, 255, 255)
GREEN = (106, 153, 78, 255)      # muted green accent
YELLOW = (232, 178, 59, 255)     # warm yellow accent
RED = (201, 74, 61, 255)         # muted red accent
GRAY = (120, 118, 112, 255)      # dead screen gray

rng = random.Random(20261224)


def jitter_line(draw, p1, p2, width, color=INK, jitter=1.6, segments=7):
    """Draw a slightly irregular hand-drawn line."""
    x1, y1 = p1
    x2, y2 = p2
    pts = []
    for i in range(segments + 1):
        t = i / segments
        x = x1 + (x2 - x1) * t
        y = y1 + (y2 - y1) * t
        if 0 < i < segments:
            x += rng.uniform(-jitter, jitter)
            y += rng.uniform(-jitter, jitter)
        pts.append((x, y))
    draw.line(pts, fill=color, width=width, joint="curve")


def rounded_rect_points(x0, y0, x1, y1, r, n=14):
    """Generate points along a rounded rectangle path (for jittered drawing)."""
    pts = []
    # top edge
    pts += [(x, y0) for x in _frange(x0 + r, x1 - r, n)]
    # top-right corner
    pts += _arc_points(x1 - r, y0 + r, r, -math.pi / 2, 0, n)
    # right edge
    pts += [(x1, y) for y in _frange(y0 + r, y1 - r, n)]
    # bottom-right corner
    pts += _arc_points(x1 - r, y1 - r, r, 0, math.pi / 2, n)
    # bottom edge (right to left)
    pts += [(x, y1) for x in _frange(x1 - r, x0 + r, n)]
    # bottom-left corner
    pts += _arc_points(x0 + r, y1 - r, r, math.pi / 2, math.pi, n)
    # left edge
    pts += [(x0, y) for y in _frange(y1 - r, y0 + r, n)]
    # top-left corner
    pts += _arc_points(x0 + r, y0 + r, r, math.pi, 3 * math.pi / 2, n)
    return pts


def _frange(a, b, n):
    if b <= a:
        return [a]
    step = (b - a) / max(1, n)
    return [a + step * i for i in range(n + 1)]


def _arc_points(cx, cy, r, a0, a1, n):
    return [(cx + r * math.cos(a0 + (a1 - a0) * i / n),
             cy + r * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]


def stroke_path(draw, pts, width, color=INK, closed=True, jitter=1.4):
    for i in range(len(pts) - 1):
        jitter_line(draw, pts[i], pts[i + 1], width, color, jitter, segments=3)
    if closed:
        jitter_line(draw, pts[-1], pts[0], width, color, jitter, segments=3)


def new_canvas(w, h):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    return img, ImageDraw.Draw(img)


def save(img, name):
    img.save(os.path.join(OUT, name))
    print("saved", name, img.size)


# ---------------------------------------------------------------- phone
def make_phone(screen_fill=None, screen_off=False):
    W, H = 460, 920
    img, d = new_canvas(W, H)
    x0, y0, x1, y1, r = 60, 60, 400, 860, 64
    # white body (opaque)
    body = rounded_rect_points(x0, y0, x1, y1, r)
    d.polygon(body, fill=WHITE)
    stroke_path(d, body, 7)
    # screen inner outline
    sx0, sy0, sx1, sy1, sr = 96, 130, 364, 790, 40
    screen = rounded_rect_points(sx0, sy0, sx1, sy1, sr)
    if screen_fill:
        d.polygon(screen, fill=screen_fill)
    stroke_path(d, screen, 5)
    # speaker slot
    jitter_line(d, (190, 95), (270, 95), 6)
    # home dot
    d.ellipse([210, 810, 250, 850], outline=INK, width=5)
    if screen_off:
        # dark screen with tiny reflection
        d.polygon(screen, fill=(70, 68, 64, 255))
        jitter_line(d, (120, 200), (170, 150), 4, (130, 128, 122, 255), jitter=1.0)
    return img


save(make_phone(), "phone.png")
save(make_phone(screen_off=True), "phone-dead.png")

# ---------------------------------------------------------------- battery
def make_battery(level, color, flash=False):
    """Horizontal battery, level 0..1. flash = small yellow bolt on body."""
    W, H = 640, 300
    img, d = new_canvas(W, H)
    x0, y0, x1, y1 = 70, 70, 540, 230
    r = 36
    body = rounded_rect_points(x0, y0, x1, y1, r)
    d.polygon(body, fill=WHITE)
    # fill bar (inside, left to right)
    pad = 18
    fw = int((x1 - x0 - 2 * pad) * level)
    if fw > 6:
        fx0, fx1 = x0 + pad, x0 + pad + fw
        d.rounded_rectangle([fx0, y0 + pad, fx1, y1 - pad], radius=18, fill=color)
    stroke_path(d, body, 7)
    # terminal cap
    cap = rounded_rect_points(x1 + 8, 120, x1 + 58, 180, 14)
    d.polygon(cap, fill=WHITE)
    stroke_path(d, cap, 7)
    if flash:
        # yellow bolt centered on body
        bx, by = (x0 + x1) / 2, (y0 + y1) / 2
        bolt = [(bx + 22, by - 70), (bx - 30, by + 12), (bx - 2, by + 12),
                (bx - 22, by + 70), (bx + 32, by - 14), (bx + 2, by - 14)]
        d.polygon(bolt, fill=YELLOW)
        for i in range(len(bolt)):
            jitter_line(d, bolt[i], bolt[(i + 1) % len(bolt)], 5)
    return img


save(make_battery(0.20, GREEN), "battery-20.png")
save(make_battery(0.10, GREEN), "battery-10.png")
save(make_battery(0.05, YELLOW), "battery-5.png")
save(make_battery(0.01, RED), "battery-1.png")
save(make_battery(0.0, GRAY), "battery-0.png")
save(make_battery(0.25, GREEN, flash=True), "battery-charging.png")

# ---------------------------------------------------------------- charger plug
def make_charger():
    W, H = 700, 560
    img, d = new_canvas(W, H)
    # plug body (white, opaque)
    body = rounded_rect_points(300, 80, 560, 330, 40)
    d.polygon(body, fill=WHITE)
    stroke_path(d, body, 7)
    # two prongs
    jitter_line(d, (370, 80), (370, 18), 8)
    jitter_line(d, (490, 80), (490, 18), 8)
    # cable curve from body bottom-left to canvas corner
    pts = [(340, 330)]
    for i in range(1, 9):
        t = i / 8
        x = 340 - 250 * t
        y = 330 + math.sin(t * math.pi * 1.4) * 90 + 130 * t
        pts.append((x + rng.uniform(-6, 6), y))
    for i in range(len(pts) - 1):
        jitter_line(d, pts[i], pts[i + 1], 7, INK, jitter=1.8, segments=4)
    # small charge mark on plug
    bolt = [(448, 150), (410, 220), (432, 220), (412, 285), (476, 205), (452, 205)]
    d.polygon(bolt, fill=YELLOW)
    for i in range(len(bolt)):
        jitter_line(d, bolt[i], bolt[(i + 1) % len(bolt)], 4)
    return img


save(make_charger(), "charger.png")

# ---------------------------------------------------------------- sweat drops (worry accent)
def make_sweat():
    W, H = 200, 200
    img, d = new_canvas(W, H)
    for cx, cy, r in [(60, 60, 16), (130, 100, 12), (80, 150, 9)]:
        pts = _arc_points(cx, cy, r, 0, 2 * math.pi, 10)
        d.polygon(pts, fill=(120, 170, 210, 200))
        stroke_path(d, pts, 4)
    return img


save(make_sweat(), "sweat.png")

print("ALL PROPS DONE →", OUT)
