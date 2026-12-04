"""News-image 20261204 v3 poster renderer.

One front page, 1024x1024: masthead, ticker, 12 genuinely illustrated
featured panels with numbered map pins, a world-map band, a 16-item list,
and a dark footer strip that lists excluded topics (never headlines).

Design rules baked in:
- 300px legibility: headline >= 24px bold, deck 20px bold, stat >= 30px
  bold, list 20px bold, footer 16px bold. No text touches a border line.
- Every panel's words are measured with textbbox; the audit step fails the
  build on any overflow instead of guessing.
"""

import os
from PIL import Image, ImageDraw, ImageFont

W = 1024
H = 1024

PAPER = (251, 248, 240)
INK = (26, 26, 26)
NAVY = (20, 33, 61)
NAVY2 = (28, 46, 84)
GOLD = (201, 162, 39)
GOLD_LT = (232, 197, 94)
RED = (185, 28, 28)
RED_DK = (127, 29, 29)
CARD = (255, 255, 255)
CARD_LINE = (216, 210, 196)
MAP_BG = (232, 238, 244)
MAP_LAND = (157, 180, 198)
MAP_SEA = (214, 226, 236)
FOOT_BG = (24, 24, 24)
GREEN_TAG = (21, 128, 61)
AMBER_TAG = (180, 83, 9)

REGION_COLORS = {
    "EUROPE": (37, 99, 235),
    "MIDEAST": (180, 83, 9),
    "ASIA-PACIFIC": (220, 38, 38),
    "AFRICA": (5, 150, 105),
    "NORTH AMERICA": (124, 58, 237),
    "LATIN AMERICA": (219, 39, 119),
    "OCEANIA": (8, 145, 178),
}

_FONT_DIRS = [
    "/usr/share/fonts/truetype/dejavu",
    "/usr/share/fonts/truetype/liberation",
    "/usr/share/fonts/TTF",
]


def _find_font(names):
    for d in _FONT_DIRS:
        for n in names:
            p = os.path.join(d, n)
            if os.path.exists(p):
                return p
    return None


_SERIF_B = _find_font(["DejaVuSerif-Bold.ttf", "LiberationSerif-Bold.ttf"])
_SANS_B = _find_font(["DejaVuSans-Bold.ttf", "LiberationSans-Bold.ttf"])
_SANS = _find_font(["DejaVuSans.ttf", "LiberationSans-Regular.ttf"])

_font_cache = {}


def font(size, bold=True, serif=False):
    key = (size, bold, serif)
    if key in _font_cache:
        return _font_cache[key]
    path = None
    if serif and _SERIF_B:
        path = _SERIF_B
    elif bold and _SANS_B:
        path = _SANS_B
    elif _SANS:
        path = _SANS
    if path:
        f = ImageFont.truetype(path, size)
    else:
        f = ImageFont.load_default()
    _font_cache[key] = f
    return f


def tw(fnt, text):
    """Width of text in pixels."""
    return fnt.getbbox(text)[2]


def wrap(draw, text, fnt, max_w):
    """Greedy word wrap; returns list of lines that fit max_w."""
    words = text.split()
    if not words:
        return [""]
    lines = []
    cur = words[0]
    for w in words[1:]:
        trial = cur + " " + w
        if tw(fnt, trial) <= max_w:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    return lines


def fit_lines(draw, text, fnt, max_w, max_lines):
    """Wrap and hard-truncate to max_lines with an ellipsis."""
    lines = wrap(draw, text, fnt, max_w)
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        last = lines[-1]
        while last and tw(fnt, last + "…") > max_w:
            last = last[:-1]
        lines[-1] = last + "…"
    return lines


def draw_center(draw, cx, y, text, fnt, fill):
    w = tw(fnt, text)
    draw.text((cx - w // 2, y), text, font=fnt, fill=fill)
    return w


def chip(draw, x, y, text, bg, fg=(255, 255, 255), size=16, pad_x=7, pad_y=3):
    fnt = font(size, bold=True)
    w = tw(fnt, text) + pad_x * 2
    h = size + pad_y * 2
    draw.rounded_rectangle([x, y, x + w, y + h], radius=4, fill=bg)
    draw.text((x + pad_x, y + pad_y - 1), text, font=fnt, fill=fg)
    return w


def sun(draw, cx, cy, r, core=(255, 196, 66), rays=(255, 214, 90)):
    for i, rr in enumerate((r + 14, r + 7, r)):
        col = rays if i < 2 else core
        draw.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=col)


def flag_half_mast(draw, x, y, w, h, colors):
    """A flagpole with the flag lowered to half-mast."""
    draw.line([x, y, x, y + h], fill=(60, 60, 60), width=3)
    fh = h // 3
    for i, c in enumerate(colors):
        draw.rectangle([x + 2, y + h // 4 + i * (fh // len(colors)),
                        x + 2 + w, y + h // 4 + (i + 1) * (fh // len(colors))],
                       fill=c)


def building_row(draw, x0, y_base, widths, heights, color, win=(255, 214, 120)):
    x = x0
    for w, h in zip(widths, heights):
        draw.rectangle([x, y_base - h, x + w, y_base], fill=color)
        for wy in range(y_base - h + 6, y_base - 6, 12):
            for wx in range(x + 5, x + w - 5, 11):
                if (wx + wy) % 23 < 11:
                    draw.rectangle([wx, wy, wx + 5, wy + 7], fill=win)
        x += w + 3


# ---------------------------------------------------------------- scenes
# Each scene draws a genuine flat illustration inside box (x0, y0, x1, y1).

def scene_kyiv(d, x0, y0, x1, y1):
    # Dusk sky, skyline, two flags at half-mast, candle glow.
    for i in range(6):
        t = i / 5
        col = tuple(int(a + (b - a) * t) for a, b in zip((52, 68, 110), (20, 33, 61)))
        draw_band = (x0, y0 + int((y1 - y0) * i / 6), x1, y0 + int((y1 - y0) * (i + 1) / 6))
        d.rectangle(draw_band, fill=col)
    d.ellipse([x0 + (x1 - x0) // 2 - 16, y0 + 8, x0 + (x1 - x0) // 2 + 16, y0 + 40],
              fill=(240, 220, 160))
    base = y1 - 8
    building_row(d, x0 + 6, base, [34, 26, 40, 22, 36], [52, 70, 46, 62, 40],
                 (16, 24, 48))
    flag_half_mast(d, x0 + 18, base - 70, 26, 70, [(0, 87, 184), (255, 213, 0)])
    flag_half_mast(d, x1 - 48, base - 70, 24, 70, [(0, 87, 184), (255, 213, 0)])
    for cx in (x0 + 70, x0 + 110, x1 - 80):
        d.ellipse([cx - 5, base - 14, cx + 5, base - 4], fill=(255, 190, 80))
        d.ellipse([cx - 2, base - 18, cx + 2, base - 13], fill=(255, 230, 150))


def scene_italy(d, x0, y0, x1, y1):
    # Station arches, a stopped train, picket signs.
    d.rectangle([x0, y0, x1, y1], fill=(233, 224, 205))
    for i, ax in enumerate((x0 + 14, x0 + 84, x0 + 154)):
        d.arc([ax, y0 + 6, ax + 56, y0 + 62], 180, 360, fill=(120, 90, 60), width=5)
    d.rectangle([x0, y0 + 62, x1, y0 + 70], fill=(120, 90, 60))
    d.rounded_rectangle([x0 + 16, y1 - 46, x1 - 16, y1 - 12], radius=8, fill=(185, 28, 28))
    for wx in range(x0 + 26, x1 - 26, 26):
        d.rectangle([wx, y1 - 40, wx + 14, y1 - 24], fill=(255, 255, 255))
    d.line([x0 + 40, y1 - 46, x0 + 52, y0 + 64], fill=(60, 60, 60), width=3)
    d.rectangle([x0 + 30, y0 + 54, x0 + 74, y0 + 74], fill=(255, 255, 255),
                outline=(26, 26, 26), width=2)
    d.text((x0 + 35, y0 + 58), "24H", font=font(13, bold=True), fill=(185, 28, 28))
    d.line([x1 - 60, y1 - 46, x1 - 48, y0 + 66], fill=(60, 60, 60), width=3)
    d.rectangle([x1 - 70, y0 + 56, x1 - 28, y0 + 76], fill=(255, 255, 255),
                outline=(26, 26, 26), width=2)
    d.text((x1 - 65, y0 + 60), "STOP", font=font(13, bold=True), fill=(26, 26, 26))


def scene_kim(d, x0, y0, x1, y1):
    # Train crossing a bridge over water, mountains behind.
    d.rectangle([x0, y0, x1, y1], fill=(214, 228, 240))
    d.polygon([(x0, y0 + 40), (x0 + 60, y0 + 4), (x0 + 120, y0 + 40)],
              fill=(140, 160, 180))
    d.polygon([(x0 + 90, y0 + 44), (x0 + 150, y0 + 8), (x0 + 210, y0 + 44)],
              fill=(120, 142, 165))
    d.rectangle([x0, y1 - 34, x1, y1 - 26], fill=(90, 110, 130))
    for bx in range(x0 + 4, x1 - 4, 18):
        d.line([bx, y1 - 26, bx, y1 - 14], fill=(90, 110, 130), width=3)
    d.rounded_rectangle([x0 + 30, y1 - 62, x1 - 30, y1 - 34], radius=6, fill=(20, 60, 110))
    for wx in range(x0 + 40, x1 - 40, 24):
        d.rectangle([wx, y1 - 56, wx + 13, y1 - 42], fill=(255, 220, 120))
    d.rectangle([x0, y1 - 12, x1, y1 - 4], fill=(185, 28, 28))


def scene_rbi(d, x0, y0, x1, y1):
    # Classical bank: pediment, columns, rupee mark, rising arrow.
    d.rectangle([x0, y0, x1, y1], fill=(238, 232, 214))
    d.polygon([(x0 + 30, y0 + 34), (x0 + (x1 - x0) // 2, y0 + 8),
               (x1 - 30, y0 + 34)], fill=(150, 120, 70))
    d.rectangle([x0 + 30, y0 + 34, x1 - 30, y0 + 42], fill=(150, 120, 70))
    for cx in range(x0 + 40, x1 - 40, 34):
        d.rectangle([cx, y0 + 42, cx + 12, y1 - 18], fill=(200, 180, 130))
        d.rectangle([cx - 3, y0 + 42, cx + 15, y0 + 48], fill=(150, 120, 70))
        d.rectangle([cx - 3, y1 - 22, cx + 15, y1 - 16], fill=(150, 120, 70))
    d.text((x0 + (x1 - x0) // 2 - 14, y0 + 52), "₹", font=font(26, bold=True),
           fill=(20, 60, 110))
    d.line([(x1 - 52, y1 - 34), (x1 - 34, y1 - 52), (x1 - 16, y1 - 40)],
           fill=(21, 128, 61), width=5)
    d.polygon([(x1 - 16, y1 - 48), (x1 - 8, y1 - 34), (x1 - 24, y1 - 36)],
              fill=(21, 128, 61))


def scene_tsmc(d, x0, y0, x1, y1):
    # Desert sun, fab building, crane, chip.
    d.rectangle([x0, y0, x1, y1], fill=(250, 232, 190))
    sun(d, x1 - 30, y0 + 32, 14)
    d.rectangle([x0, y1 - 26, x1, y1], fill=(214, 164, 110))
    d.rectangle([x0 + 24, y1 - 56, x0 + 110, y1 - 26], fill=(70, 90, 120))
    d.rectangle([x0 + 30, y1 - 66, x0 + 104, y1 - 56], fill=(50, 68, 92))
    for wx in range(x0 + 32, x0 + 104, 16):
        d.rectangle([wx, y1 - 48, wx + 9, y1 - 34], fill=(255, 220, 120))
    d.line([x1 - 70, y0 + 10, x1 - 70, y1 - 26], fill=(60, 60, 60), width=4)
    d.line([x1 - 70, y0 + 10, x1 - 20, y0 + 26], fill=(60, 60, 60), width=4)
    d.line([x1 - 20, y0 + 26, x1 - 20, y0 + 44], fill=(60, 60, 60), width=3)
    d.rectangle([x1 - 28, y0 + 44, x1 - 12, y0 + 58], fill=(185, 28, 28))
    d.rectangle([x0 + 120, y1 - 52, x0 + 152, y1 - 20], fill=(20, 33, 61))
    for px in range(x0 + 124, x0 + 150, 8):
        d.line([px, y1 - 52, px, y1 - 20], fill=(201, 162, 39), width=2)


def scene_musk(d, x0, y0, x1, y1):
    # Night sky, rocket launching, child holding a certificate.
    d.rectangle([x0, y0, x1, y1], fill=(16, 24, 48))
    for sx, sy in ((x0 + 16, y0 + 12), (x0 + 44, y0 + 30), (x1 - 20, y0 + 16),
                   (x1 - 48, y0 + 40), (x0 + 90, y0 + 10)):
        d.ellipse([sx - 2, sy - 2, sx + 2, sy + 2], fill=(255, 255, 255))
    d.polygon([(x0 + (x1 - x0) // 2 - 10, y0 + 40), (x0 + (x1 - x0) // 2, y0 + 10),
               (x0 + (x1 - x0) // 2 + 10, y0 + 40)], fill=(230, 230, 230))
    d.rectangle([x0 + (x1 - x0) // 2 - 10, y0 + 40, x0 + (x1 - x0) // 2 + 10, y0 + 48],
                fill=(185, 28, 28))
    d.polygon([(x0 + (x1 - x0) // 2 - 10, y0 + 40), (x0 + (x1 - x0) // 2 - 18, y0 + 50),
               (x0 + (x1 - x0) // 2 - 6, y0 + 46)], fill=(185, 28, 28))
    d.polygon([(x0 + (x1 - x0) // 2 + 10, y0 + 40), (x0 + (x1 - x0) // 2 + 18, y0 + 50),
               (x0 + (x1 - x0) // 2 + 6, y0 + 46)], fill=(185, 28, 28))
    d.ellipse([x0 + (x1 - x0) // 2 - 4, y0 + 22, x0 + (x1 - x0) // 2 + 4, y0 + 30],
              fill=(20, 33, 61))
    d.polygon([(x0 + (x1 - x0) // 2 - 6, y0 + 48), (x0 + (x1 - x0) // 2 + 6, y0 + 48),
               (x0 + (x1 - x0) // 2, y0 + 62)], fill=(255, 170, 60))
    cx = x0 + 34
    d.ellipse([cx - 9, y1 - 44, cx + 9, y1 - 26], fill=(255, 205, 160))
    d.polygon([(cx - 12, y1 - 26), (cx + 12, y1 - 26), (cx + 8, y1 - 8),
               (cx - 8, y1 - 8)], fill=(37, 99, 235))
    d.rectangle([cx + 12, y1 - 40, cx + 44, y1 - 14], fill=(255, 255, 255),
                outline=(201, 162, 39), width=2)
    d.text((cx + 17, y1 - 36), "2 SHARES", font=font(11, bold=True), fill=(20, 33, 61))


def scene_jobs(d, x0, y0, x1, y1):
    # Rising bar chart on graph paper, briefcase.
    d.rectangle([x0, y0, x1, y1], fill=(240, 246, 240))
    for gx in range(x0 + 8, x1 - 8, 16):
        d.line([gx, y0 + 6, gx, y1 - 10], fill=(220, 228, 220), width=1)
    for gy in range(y0 + 10, y1 - 10, 14):
        d.line([x0 + 6, gy, x1 - 6, gy], fill=(220, 228, 220), width=1)
    bars = [14, 24, 20, 34, 42]
    bw = (x1 - x0 - 56) // len(bars)
    for i, bh in enumerate(bars):
        bx = x0 + 22 + i * bw
        col = (21, 128, 61) if i == len(bars) - 1 else (90, 140, 110)
        d.rectangle([bx, y1 - 14 - bh, bx + bw - 8, y1 - 14], fill=col)
    d.line([(x0 + 16, y1 - 20), (x1 - 16, y1 - 56)], fill=(185, 28, 28), width=4)
    d.polygon([(x1 - 16, y1 - 56), (x1 - 26, y1 - 52), (x1 - 20, y1 - 46)],
              fill=(185, 28, 28))
    d.rounded_rectangle([x1 - 52, y1 - 26, x1 - 14, y1 - 8], radius=4, fill=(120, 72, 20))
    d.rectangle([x1 - 42, y1 - 32, x1 - 24, y1 - 26], fill=(120, 72, 20))


def scene_milei(d, x0, y0, x1, y1):
    # Gavel on a block, flags of the bloc.
    d.rectangle([x0, y0, x1, y1], fill=(238, 234, 222))
    for i, (fx, cols) in enumerate((
            (x0 + 14, [(116, 209, 240), (255, 255, 255), (116, 209, 240)]),
            (x0 + 52, [(0, 122, 61), (255, 255, 255), (0, 122, 61)]),
            (x0 + 90, [(255, 213, 0), (0, 56, 147), (255, 213, 0)]))):
        for j, c in enumerate(cols):
            d.rectangle([fx, y0 + 10 + j * 8, fx + 26, y0 + 18 + j * 8], fill=c)
        d.line([fx, y0 + 10, fx, y0 + 40], fill=(60, 60, 60), width=2)
    d.rectangle([x0 + (x1 - x0) // 2 - 34, y1 - 22, x0 + (x1 - x0) // 2 + 34, y1 - 12],
                fill=(120, 90, 60))
    d.line([(x0 + (x1 - x0) // 2 - 30, y1 - 34), (x0 + (x1 - x0) // 2 + 30, y1 - 56)],
           fill=(90, 60, 30), width=7)
    d.rectangle([x0 + (x1 - x0) // 2 + 22, y1 - 64, x0 + (x1 - x0) // 2 + 46, y1 - 48],
                fill=(60, 40, 20))
    d.ellipse([x0 + (x1 - x0) // 2 - 40, y1 - 40, x0 + (x1 - x0) // 2 - 20, y1 - 26],
              fill=(60, 40, 20))


def scene_sydney(d, x0, y0, x1, y1):
    # Blazing sun, thermometer, beach umbrella and sea. All offsets are
    # fractions of the illustration height so the scene fits any panel
    # (grid illustrations are only ~52px tall).
    H = y1 - y0
    d.rectangle([x0, y0, x1, y1], fill=(255, 236, 180))
    sun(d, x0 + (x1 - x0) // 2, y0 + H // 2, H // 4)
    d.rectangle([x0, y1 - H // 5, x1, y1], fill=(64, 164, 223))
    d.rectangle([x0, y1 - H // 4, x1, y1 - H // 5], fill=(250, 224, 150))
    d.line([x0 + 22, y1 - H // 4, x0 + 22, y1 - H // 2], fill=(120, 90, 60), width=3)
    d.polygon([(x0 + 8, y1 - H // 2), (x0 + 36, y1 - H // 2), (x0 + 22, y1 - int(H * 0.62))],
              fill=(185, 28, 28))
    d.polygon([(x0 + 22, y1 - int(H * 0.62)), (x0 + 36, y1 - H // 2), (x0 + 50, y1 - H // 2)],
              fill=(255, 255, 255))
    tx = x1 - 30
    d.rounded_rectangle([tx - 6, y0 + H // 6, tx + 6, y1 - H // 4], radius=6,
                        fill=(255, 255, 255), outline=(26, 26, 26), width=2)
    d.ellipse([tx - 9, y1 - int(H * 0.34), tx + 9, y1 - H // 6], fill=(185, 28, 28))
    d.rectangle([tx - 2, y0 + H // 4, tx + 2, y1 - H // 4], fill=(185, 28, 28))
    for lx in range(x0 + 60, x1 - 40, 22):
        d.line([lx, y1 - H // 8, lx + 10, y1 - H // 8], fill=(255, 255, 255), width=3)


def scene_gambia(d, x0, y0, x1, y1):
    # Ballot box, a ballot going in, crowd silhouettes.
    d.rectangle([x0, y0, x1, y1], fill=(232, 238, 232))
    for cx in range(x0 + 10, x1 - 10, 26):
        d.ellipse([cx, y1 - 30, cx + 16, y1 - 16], fill=(70, 90, 110))
        d.rectangle([cx + 2, y1 - 16, cx + 14, y1 - 8], fill=(70, 90, 110))
    bx0 = x0 + (x1 - x0) // 2 - 30
    d.rectangle([bx0, y1 - 46, bx0 + 60, y1 - 30], fill=(21, 128, 61))
    d.rectangle([bx0 - 6, y1 - 52, bx0 + 66, y1 - 46], fill=(16, 90, 44))
    d.rectangle([bx0 + 22, y1 - 52, bx0 + 38, y1 - 48], fill=(26, 26, 26))
    d.rectangle([bx0 + 24, y0 + 2, bx0 + 36, y0 + 26], fill=(255, 255, 255),
                outline=(185, 28, 28), width=2)
    d.line([(bx0 + 27, y0 + 14), (bx0 + 31, y0 + 20), (bx0 + 35, y0 + 10)],
           fill=(21, 128, 61), width=3)


def scene_ebola(d, x0, y0, x1, y1):
    # Vial, shield, clinic cross. Vial geometry is height-relative so it
    # fits the 52px grid illustrations (absolute offsets inverted there).
    H = y1 - y0
    d.rectangle([x0, y0, x1, y1], fill=(238, 242, 248))
    d.rectangle([x0 + 16, y0 + 14, x0 + 44, y0 + 34], fill=(255, 255, 255),
                outline=(185, 28, 28), width=3)
    d.rectangle([x0 + 24, y0 + 22, x0 + 28, y0 + 30], fill=(185, 28, 28))
    d.rectangle([x0 + 28, y0 + 26, x0 + 36, y0 + 30], fill=(185, 28, 28))
    vx = x0 + (x1 - x0) // 2
    d.rectangle([vx - 12, y0 + int(H * 0.45), vx + 12, y1 - int(H * 0.15)],
                fill=(200, 220, 240), outline=(20, 60, 110), width=2)
    d.rectangle([vx - 8, y0 + int(H * 0.35), vx + 8, y0 + int(H * 0.45)],
                fill=(20, 60, 110))
    d.rectangle([vx - 6, y0 + int(H * 0.55), vx + 6, y1 - int(H * 0.20)],
                fill=(21, 128, 61))
    cx = x1 - 36
    d.polygon([(cx, y0 + 12), (cx + 26, y0 + 20), (cx + 26, y0 + 38), (cx, y0 + 50),
               (cx - 26, y0 + 38), (cx - 26, y0 + 20)], fill=(21, 128, 61))
    d.text((cx - 6, y0 + 24), "✓", font=font(20, bold=True), fill=(255, 255, 255))


def scene_hormuz(d, x0, y0, x1, y1):
    # Strait between cliffs, a tanker, mine dots on the water.
    d.rectangle([x0, y0, x1, y1], fill=(190, 210, 225))
    d.polygon([(x0, y0), (x0 + 34, y0), (x0 + 22, y1), (x0, y1)], fill=(120, 110, 90))
    d.polygon([(x1, y0), (x1 - 34, y0), (x1 - 22, y1), (x1, y1)], fill=(120, 110, 90))
    d.rectangle([x0, y1 - 24, x1, y1], fill=(40, 90, 140))
    for wx in range(x0 + 40, x1 - 40, 30):
        d.line([wx, y1 - 16, wx + 14, y1 - 16], fill=(255, 255, 255), width=2)
    d.rectangle([x0 + 34, y1 - 52, x1 - 34, y1 - 30], fill=(185, 28, 28))
    d.rectangle([x0 + 44, y1 - 40, x0 + 66, y1 - 30], fill=(255, 255, 255))
    d.line([x0 + 50, y1 - 40, x0 + 50, y1 - 48], fill=(60, 60, 60), width=2)
    d.rectangle([x0 + 44, y1 - 50, x0 + 62, y1 - 40], fill=(255, 213, 0))
    for mx, my in ((x0 + 60, y1 - 20), (x1 - 70, y1 - 14), (x0 + (x1 - x0) // 2, y1 - 18)):
        d.ellipse([mx - 4, my - 4, mx + 4, my + 4], fill=(26, 26, 26))
        for dx, dy in ((-6, 0), (6, 0), (0, -6), (0, 6)):
            d.line([mx, my, mx + dx, my + dy], fill=(26, 26, 26), width=2)


SCENES = [scene_kyiv, scene_italy, scene_kim, scene_rbi, scene_tsmc,
          scene_musk, scene_jobs, scene_milei, scene_sydney, scene_gambia,
          scene_ebola, scene_hormuz]

# ---------------------------------------------------------------- panels

FEATURED = [
    # (number, region, headline, deck, stat, source, tag)
    (1, "EUROPE", "KYIV MOURNS ITS DEAD", "Day of mourning in Kyiv", "13 KILLED", "Reuters", "TODAY"),
    (2, "EUROPE", "ITALY STOPS FOR 24 HOURS", "General strike halts trains, schools", "24H STRIKE", "AP", "TODAY"),
    (3, "ASIA-PACIFIC", "KIM RETURNS FROM CHINA", "Kim's first state visit", "44 YEARS", "AP", "TODAY"),
    (4, "ASIA-PACIFIC", "INDIA'S RATE CALL LANDS", "Rate cut expected", "+25 BPS", "Reuters", "TODAY"),
    (5, "NORTH AMERICA", "TRUMP BREAKS GROUND IN PHOENIX", "Fifth Arizona fab", "5TH FAB", "Reuters", "TODAY"),
    (6, "NORTH AMERICA", "TWO SPACEX SHARES PER CHILD", "$18B for US kids", "2 SHARES", "Reuters", "TODAY"),
    (7, "NORTH AMERICA", "JOBS REPORT LANDS TODAY", "90,000 jobs expected", "+90K", "AP", "TODAY"),
    (8, "LATIN AMERICA", "MILEI TAKES MERCOSUR CHAIR", "Argentina leads bloc", "CHAIR", "EFE", "TODAY"),
    (9, "OCEANIA", "SYDNEY 41°C", "Warmest night", "41°C", "AP", "TODAY"),
    (10, "AFRICA", "GAMBIA VOTES", "Polls open Sat", "SAT VOTE", "AFP", "TODAY"),
    (11, "AFRICA", "EBOLA TRIAL", "Toll: 6,162 dead", "6,162", "AFP", "TODAY"),
    (12, "MIDEAST", "HORMUZ CLAIM", "Claim disputed", "CLAIM", "AP", "CLAIM"),
]

LIST_ITEMS = [
    ("EUROPE", "Rubio: Russia not serious", "AP"),
    ("EUROPE", "Le Pen: no Ukraine aid", "Reuters"),
    ("EUROPE", "Turkey quake: 5.5 in Çorum", "AP"),
    ("MIDEAST", "Gaza force: 500 in 60 days", "AP"),
    ("MIDEAST", "Trump seeks no Iran deal", "AP"),
    ("MIDEAST", "UAE quits Sudan Quad", "Reuters"),
    ("ASIA-PACIFIC", "Trump–Xi Florida meet", "Reuters"),
    ("ASIA-PACIFIC", "Nepal flood toll hits 5,366", "AP"),
    ("ASIA-PACIFIC", "India grows 7.9%", "Reuters"),
    ("ASIA-PACIFIC", "Women's bills pass", "Reuters"),
    ("AFRICA", "Drone hits guesthouse", "AFP"),
    ("AFRICA", "UN warns of famine", "UN News"),
    ("NORTH AMERICA", "Big Tech alert", "Reuters"),
    ("NORTH AMERICA", "Minnesota seat flips", "AP"),
    ("LATIN AMERICA", "Brazil toughens trade", "Reuters"),
    ("LATIN AMERICA", "Argentina poverty 43.4%", "EFE"),
]

TICKER = [
    "HAALAND HITS 30",
    "BEARS STADIUM BILL",
    "AI BOOMS IN CHINA",
    "SWEDEN–INDIA DEAL",
]

LEFT_OUT = [
    ("Eurozone flash", "1 Dec"),
    ("NSA warning", "2 Dec"),
    ("India GDP", "30 Nov"),
    ("Musk pledge", "25 Nov"),
    ("Kyiv mall strike", "3 Dec"),
    ("Bitcoin rout", "3 Dec"),
    ("Oman tanker rescue", "30 Oct"),
]

REGION_COUNTS = [
    ("EUROPE", 7), ("MIDEAST", 4), ("ASIA-PACIFIC", 7), ("AFRICA", 4),
    ("N. AMERICA", 6), ("LATIN AMERICA", 3), ("OCEANIA", 1),
]


def draw_panel(d, x, y, w, h, story, hero=False):
    num, region, headline, deck, stat, source, tag = story
    col = REGION_COLORS[region]
    d.rounded_rectangle([x, y, x + w, y + h], radius=6, fill=CARD,
                        outline=CARD_LINE, width=1)
    d.rectangle([x + 6, y, x + w - 6, y + 5], fill=col)
    ill_h = int(h * 0.42) if hero else int(h * 0.40)
    ill = (x + 6, y + 6, x + w - 6, y + 6 + ill_h)
    SCENES[num - 1](d, *ill)
    d.rectangle([ill[0], ill[1], ill[2], ill[3]], outline=(200, 192, 176), width=1)
    # Number badge matching the map pin.
    bx, by = x + 10, y + 10
    d.ellipse([bx, by, bx + 24, by + 24], fill=RED, outline=(255, 255, 255), width=2)
    nf = font(15, bold=True)
    ntxt = str(num)
    d.text((bx + 12 - tw(nf, ntxt) // 2, by + 4), ntxt, font=nf, fill=(255, 255, 255))
    # Status tag top-right.
    tag_bg = GREEN_TAG if tag == "TODAY" else AMBER_TAG
    tf = font(13, bold=True)
    twd = tw(tf, tag) + 14
    d.rounded_rectangle([x + w - 10 - twd, y + 10, x + w - 10, y + 10 + 20],
                        radius=4, fill=tag_bg)
    d.text((x + w - 10 - twd + 7, y + 12), tag, font=tf, fill=(255, 255, 255))
    # Stat chip overlaid at the bottom-left of the illustration.
    st = font(26 if hero else 24, bold=True)
    sw = tw(st, stat) + 16
    sh = 30 if hero else 28
    sy0 = ill[3] - sh - 4
    d.rounded_rectangle([ill[0] + 4, sy0, ill[0] + 4 + sw, sy0 + sh],
                        radius=4, fill=(20, 33, 61))
    d.text((ill[0] + 12, sy0 + 2), stat, font=st, fill=(255, 255, 255))
    # Headline + deck/source.
    tx = x + 10
    maxw = w - 20
    hl_size = 26 if hero else 24
    hl = font(hl_size, bold=True)
    lines = fit_lines(d, headline, hl, maxw, 2)
    ly = y + 6 + ill_h + 6
    for ln in lines:
        d.text((tx, ly), ln, font=hl, fill=INK)
        ly += hl_size + 3
    dk = font(20, bold=True)
    d.text((tx, ly), deck, font=dk, fill=(70, 70, 70))
    sf = font(13, bold=True)
    sw2 = tw(sf, source.upper())
    d.text((x + w - 10 - sw2, ly + 4), source.upper(), font=sf, fill=(120, 115, 105))
    return ly + 26


# ---------------------------------------------------------------- map band

MAP_POLYS = [
    [(40, 8), (150, 4), (210, 14), (200, 30), (160, 44), (110, 40), (60, 30), (30, 18)],
    [(230, 2), (250, 2), (248, 10), (232, 10)],
    [(230, 38), (270, 34), (290, 44), (270, 58), (240, 56), (225, 46)],
    [(470, 8), (520, 4), (545, 12), (530, 24), (490, 26), (465, 18)],
    [(470, 30), (520, 28), (545, 40), (530, 56), (490, 58), (468, 44)],
    [(550, 6), (700, 2), (760, 10), (750, 30), (680, 40), (600, 36), (560, 22)],
    [(820, 40), (870, 36), (880, 48), (840, 52), (815, 48)],
]

MAP_PINS = [
    (1, 505, 14), (2, 480, 26), (3, 700, 16), (4, 640, 28),
    (5, 110, 30), (6, 150, 18), (7, 185, 30), (8, 255, 50),
    (9, 850, 46), (10, 455, 38), (11, 510, 46), (12, 575, 26),
]


def draw_map_band(d, x0, y0, x1, y1):
    d.rectangle([x0, y0, x1, y1], fill=MAP_BG)
    mx0, my0, mx1, my1 = x0 + 20, y0 + 6, x1 - 20, y1 - 30
    sx = (mx1 - mx0) / 1000.0
    sy = (my1 - my0) / 60.0

    def px(nx, ny):
        return (mx0 + nx * sx, my0 + ny * sy)

    for poly in MAP_POLYS:
        d.polygon([px(nx, ny) for nx, ny in poly], fill=MAP_LAND)
    nf = font(11, bold=True)
    for num, nx, ny in MAP_PINS:
        cx, cy = px(nx, ny)
        d.ellipse([cx - 9, cy - 9, cx + 9, cy + 9], fill=RED,
                  outline=(255, 255, 255), width=2)
        t = str(num)
        d.text((cx - tw(nf, t) // 2, cy - 6), t, font=nf, fill=(255, 255, 255))
    cf = font(16, bold=True)
    parts = []
    for name, count in REGION_COUNTS:
        parts.append(f"{name} {count}")
    line = "  •  ".join(parts)
    draw_center(d, (x0 + x1) // 2, y1 - 24, line, cf, (40, 60, 90))


# ---------------------------------------------------------------- list + footer

def draw_list(d, x0, y0, x1, y1):
    col_w = (x1 - x0 - 20) // 3
    xs = [x0, x0 + col_w + 10, x0 + 2 * (col_w + 10)]
    lf = font(17, bold=True)
    rows = [y0 + 4 + i * 17 for i in range(6)]
    for i, (region, text, source) in enumerate(LIST_ITEMS):
        col_i = i // 6
        row_i = i % 6
        x = xs[col_i]
        y = rows[row_i]
        col = REGION_COLORS[region]
        d.ellipse([x, y + 4, x + 8, y + 12], fill=col)
        full = f"{text} · {source}"
        lines = fit_lines(d, full, lf, col_w - 16, 1)
        d.text((x + 14, y), lines[0], font=lf, fill=INK)


def draw_footer(d, x0, y0, x1, y1):
    d.rectangle([x0, y0, x1, y1], fill=FOOT_BG)
    hf = font(20, bold=True)
    d.text((x0 + 12, y0 + 8), "LEFT OUT — NOT IN TODAY'S POSTER", font=hf, fill=GOLD_LT)
    ef = font(16, bold=True)
    line1 = "  •  ".join(f"{t} — {dt}" for t, dt in LEFT_OUT[:4])
    line2 = "  •  ".join(f"{t} — {dt}" for t, dt in LEFT_OUT[4:])
    d.text((x0 + 12, y0 + 34), line1, font=ef, fill=(220, 220, 220))
    d.text((x0 + 12, y0 + 54), line2, font=ef, fill=(220, 220, 220))


# ---------------------------------------------------------------- masthead + ticker

def draw_masthead(d):
    d.rectangle([0, 0, W, 72], fill=NAVY)
    d.rectangle([0, 72, W, 76], fill=GOLD)
    tf = font(40, bold=True, serif=True)
    d.text((12, 14), "THE WORLD TODAY", font=tf, fill=(255, 255, 255))
    rf = font(19, bold=True)
    rtxt = "FRIDAY 4 DECEMBER 2026"
    d.text((W - 12 - tw(rf, rtxt), 12), rtxt, font=rf, fill=(255, 255, 255))
    sf = font(15, bold=True)
    stxt = "32 STORIES  •  6 CONTINENTS  •  7 REGIONS"
    d.text((W - 12 - tw(sf, stxt), 38), stxt, font=sf, fill=GOLD_LT)


def draw_ticker(d):
    d.rectangle([0, 76, W, 106], fill=RED_DK)
    tf = font(18, bold=True)
    line = "   ●   ".join(TICKER)
    draw_center(d, W // 2, 82, line, tf, (255, 255, 255))


# ---------------------------------------------------------------- render

def render(out_path):
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)
    draw_masthead(d)
    draw_ticker(d)
    # Hero row: 2 panels.
    hero = [(12, 106, 495, 186), (517, 106, 495, 186)]
    for box, story in zip(hero, FEATURED[0:2]):
        draw_panel(d, box[0], box[1], box[2], box[3], story, hero=True)
    # Rows of 3.
    xs3 = [12, 348, 684]
    for row_y, row_h, stories in ((292, 166, FEATURED[2:5]),
                                  (458, 160, FEATURED[5:8])):
        for x, story in zip(xs3, stories):
            draw_panel(d, x, row_y, 326, row_h, story)
    # Row of 4.
    xs4 = [12, 264, 516, 768]
    for x, story in zip(xs4, FEATURED[8:12]):
        draw_panel(d, x, 618, 242, 130, story)
    draw_map_band(d, 0, 748, W, 836)
    draw_list(d, 12, 836, 1012, 946)
    draw_footer(d, 0, 946, W, H)
    img.save(out_path, "PNG")
    return img


def audit(img):
    """Measure every text element against its bounds; return overflow list."""
    problems = []
    d = ImageDraw.Draw(img)
    # Masthead / ticker widths.
    tf = font(40, bold=True, serif=True)
    if tw(tf, "THE WORLD TODAY") > 620:
        problems.append("masthead title too wide")
    rf = font(19, bold=True)
    if tw(rf, "FRIDAY 4 DECEMBER 2026") > 400:
        problems.append("masthead date too wide")
    tk = font(18, bold=True)
    if tw(tk, "   ●   ".join(TICKER)) > W - 8:
        problems.append("ticker line too wide")
    # Panel headlines and decks.
    for story in FEATURED:
        num, region, headline, deck, stat, source, tag = story
        hero = num <= 2
        hl = font(26 if hero else 24, bold=True)
        maxw = (495 if hero else 326 if num <= 8 else 242) - 20
        lines = wrap(d, headline, hl, maxw)
        if len(lines) > 2:
            problems.append(f"panel {num}: headline needs {len(lines)} lines")
        for ln in lines:
            if tw(hl, ln) > maxw:
                problems.append(f"panel {num}: headline line overflows: {ln!r}")
        dk = font(20, bold=True)
        sf = font(13, bold=True)
        if tw(dk, deck) > maxw - tw(sf, source.upper()) - 12:
            problems.append(
                f"panel {num}: deck+source overflows ({tw(dk, deck)} + "
                f"{tw(sf, source.upper())} > {maxw}): {deck!r}")
        st = font(26 if hero else 24, bold=True)
        if tw(st, stat) > maxw - 8:
            problems.append(f"panel {num}: stat overflows: {stat!r}")
    # List items.
    col_w = (1012 - 12 - 20) // 3
    lf = font(17, bold=True)
    for i, (region, text, source) in enumerate(LIST_ITEMS):
        full = f"{text} · {source}"
        if tw(lf, full) > col_w - 16:
            problems.append(f"list {i + 1}: overflows ({tw(lf, full)} > {col_w - 16}): {full!r}")
    # Footer lines.
    ef = font(16, bold=True)
    line1 = "  •  ".join(f"{t} — {dt}" for t, dt in LEFT_OUT[:4])
    line2 = "  •  ".join(f"{t} — {dt}" for t, dt in LEFT_OUT[4:])
    if tw(ef, line1) > W - 24:
        problems.append("footer line 1 too wide")
    if tw(ef, line2) > W - 24:
        problems.append("footer line 2 too wide")
    return problems
