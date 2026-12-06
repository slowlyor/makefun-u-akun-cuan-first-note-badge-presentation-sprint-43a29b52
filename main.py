#!/usr/bin/env python3
"""FIRST NOTE: Badge Presentation Sprint — make.fun entry.

Draws a 1024x1024 "Detail Passport" rendering of the FIRST NOTE stamp
for SYMPHONY Prelude: header, a large gold/teal stamp medallion, a
details card with the entrant name, Prelude Pass number and the 8-note
melody (as note names and on a five-line staff), and a caption line.

Standard library only. Deterministic: no time, no randomness, no
environment-dependent data. Writes exactly one file:
    <MAKEFUN_OUTPUT_DIR or /output>/entry.png
and nothing else anywhere.
"""

import math
import os
import struct
import zlib

W = 1024
H = 1024

# ---------------------------------------------------------------- palette
BG_TOP = (13, 21, 38)
BG_BOT = (17, 31, 55)
FRAME = (212, 175, 55)
GOLD = (212, 175, 55)
GOLD_LT = (240, 205, 110)
GOLD_DK = (150, 118, 36)
TEAL = (45, 212, 191)
TEAL_DK = (13, 74, 84)
STAMP_BG = (10, 46, 58)
INK = (238, 240, 245)
MUTED = (150, 165, 186)
CARD = (21, 34, 57)
CARD_IN = (25, 40, 66)
LINE = (58, 74, 102)

# ---------------------------------------------------------------- canvas
_px = bytearray(W * H * 3)


def set_px(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        _px[i] = c[0]
        _px[i + 1] = c[1]
        _px[i + 2] = c[2]


def fill_rect(x0, y0, x1, y1, c):
    x0 = max(0, x0)
    y0 = max(0, y0)
    x1 = min(W - 1, x1)
    y1 = min(H - 1, y1)
    for y in range(y0, y1 + 1):
        base = (y * W + x0) * 3
        for x in range(x0, x1 + 1):
            _px[base] = c[0]
            _px[base + 1] = c[1]
            _px[base + 2] = c[2]
            base += 3


def hline(x0, x1, y, c):
    if x0 > x1:
        x0, x1 = x1, x0
    fill_rect(x0, y, x1, y, c)


def vline(x, y0, y1, c):
    if y0 > y1:
        y0, y1 = y1, y0
    fill_rect(x, y0, x, y1, c)


def line(x0, y0, x1, y1, c):
    dx = abs(x1 - x0)
    dy = -abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    err = dx + dy
    while True:
        set_px(x0, y0, c)
        if x0 == x1 and y0 == y1:
            break
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x0 += sx
        if e2 <= dx:
            err += dx
            y0 += sy


def fill_circle(cx, cy, r, c):
    for dy in range(-r, r + 1):
        dx = int(math.sqrt(r * r - dy * dy))
        hline(cx - dx, cx + dx, cy + dy, c)


def ring(cx, cy, r_out, r_in, c):
    for dy in range(-r_out, r_out + 1):
        dxo = int(math.sqrt(r_out * r_out - dy * dy))
        if abs(dy) < r_in:
            dxi = int(math.sqrt(r_in * r_in - dy * dy))
            hline(cx - dxo, cx - dxi - 1, cy + dy, c)
            hline(cx + dxi + 1, cx + dxo, cy + dy, c)
        else:
            hline(cx - dxo, cx + dxo, cy + dy, c)


def fill_ellipse(cx, cy, rx, ry, c):
    for dy in range(-ry, ry + 1):
        t = 1.0 - (dy * dy) / float(ry * ry)
        dx = int(rx * math.sqrt(max(0.0, t)))
        hline(cx - dx, cx + dx, cy + dy, c)


def polygon(points, c):
    # Scanline fill for a simple polygon.
    ys = [p[1] for p in points]
    for y in range(min(ys), max(ys) + 1):
        xs = []
        n = len(points)
        for i in range(n):
            x0, y0 = points[i]
            x1, y1 = points[(i + 1) % n]
            if (y0 <= y < y1) or (y1 <= y < y0):
                t = (y - y0) / float(y1 - y0)
                xs.append(x0 + t * (x1 - x0))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            hline(int(math.ceil(xs[i])), int(math.floor(xs[i + 1])), y, c)


def rounded_rect(x0, y0, x1, y1, r, c):
    fill_rect(x0 + r, y0, x1 - r, y1, c)
    fill_rect(x0, y0 + r, x1, y1 - r, c)
    fill_circle(x0 + r, y0 + r, r, c)
    fill_circle(x1 - r, y0 + r, r, c)
    fill_circle(x0 + r, y1 - r, r, c)
    fill_circle(x1 - r, y1 - r, r, c)


# ---------------------------------------------------------------- 5x7 font
# Each glyph: 7 rows of 5 bits, '1' = ink.
FONT = {
    'A': ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    'B': ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    'C': ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    'D': ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    'E': ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    'F': ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    'G': ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    'H': ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    'I': ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    'J': ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    'K': ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    'L': ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    'M': ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    'N': ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    'O': ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    'P': ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    'Q': ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    'R': ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    'S': ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    'T': ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    'U': ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    'V': ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    'W': ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    'X': ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    'Y': ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    'Z': ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    'a': ("00000", "00000", "01110", "00001", "01111", "10001", "01111"),
    'b': ("10000", "10000", "10110", "11001", "10001", "10001", "11110"),
    'c': ("00000", "00000", "01110", "10001", "10000", "10001", "01110"),
    'd': ("00001", "00001", "01101", "10011", "10001", "10001", "01111"),
    'e': ("00000", "00000", "01110", "10001", "11111", "10000", "01110"),
    'f': ("00110", "01001", "01000", "11110", "01000", "01000", "01000"),
    'g': ("00000", "01111", "10001", "10001", "01111", "00001", "01110"),
    'h': ("10000", "10000", "10110", "11001", "10001", "10001", "10001"),
    'i': ("00100", "00000", "01100", "00100", "00100", "00100", "01110"),
    'j': ("00010", "00000", "00110", "00010", "00010", "10010", "01100"),
    'k': ("10000", "10000", "10010", "10100", "11000", "10100", "10010"),
    'l': ("01100", "00100", "00100", "00100", "00100", "00100", "01110"),
    'm': ("00000", "00000", "11010", "10101", "10101", "10101", "10101"),
    'n': ("00000", "00000", "10110", "11001", "10001", "10001", "10001"),
    'o': ("00000", "00000", "01110", "10001", "10001", "10001", "01110"),
    'p': ("00000", "00000", "10110", "11001", "10001", "11110", "10000"),
    'q': ("00000", "00000", "01101", "10011", "10001", "01111", "00001"),
    'r': ("00000", "00000", "10110", "11001", "10000", "10000", "10000"),
    's': ("00000", "00000", "01111", "10000", "01110", "00001", "11110"),
    't': ("01000", "01000", "11100", "01000", "01000", "01000", "00110"),
    'u': ("00000", "00000", "10001", "10001", "10001", "10011", "01101"),
    'v': ("00000", "00000", "10001", "10001", "10001", "01010", "00100"),
    'w': ("00000", "00000", "10001", "10101", "10101", "10101", "01010"),
    'x': ("00000", "00000", "10001", "01010", "00100", "01010", "10001"),
    'y': ("00000", "00000", "10001", "10001", "01111", "00001", "01110"),
    'z': ("00000", "00000", "11111", "00010", "00100", "01000", "11111"),
    '0': ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    '1': ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    '2': ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    '3': ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    '4': ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    '5': ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    '6': ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    '7': ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    '8': ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    '9': ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    ' ': ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    '.': ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ',': ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    '-': ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    '#': ("01010", "01010", "11111", "01010", "11111", "01010", "01010"),
    '!': ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    '?': ("01110", "10001", "00001", "00010", "00100", "00000", "00100"),
    ':': ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    '/': ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    '(': ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ')': ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
}

_BLANK = ("00000",) * 7


def text_width(s, scale):
    if not s:
        return 0
    return len(s) * 6 * scale - scale


def draw_text(s, x, y, scale, c):
    """Draw text with its top-left corner at (x, y)."""
    cx = x
    for ch in s:
        glyph = FONT.get(ch, _BLANK)
        for row in range(7):
            bits = glyph[row]
            for col in range(5):
                if bits[col] == '1':
                    fill_rect(cx + col * scale, y + row * scale,
                              cx + col * scale + scale - 1,
                              y + row * scale + scale - 1, c)
        cx += 6 * scale


def draw_text_centered(s, cx, y, scale, c):
    draw_text(s, cx - text_width(s, scale) // 2, y, scale, c)


# ---------------------------------------------------------------- scene
def draw_background():
    for y in range(H):
        t = y / float(H - 1)
        r = int(BG_TOP[0] + (BG_BOT[0] - BG_TOP[0]) * t)
        g = int(BG_TOP[1] + (BG_BOT[1] - BG_TOP[1]) * t)
        b = int(BG_TOP[2] + (BG_BOT[2] - BG_TOP[2]) * t)
        hline(0, W - 1, y, (r, g, b))
    # Thin gold frame.
    fill_rect(18, 18, W - 19, 21, FRAME)
    fill_rect(18, H - 22, W - 19, H - 19, FRAME)
    fill_rect(18, 18, 21, H - 19, FRAME)
    fill_rect(W - 22, 18, W - 19, H - 19, FRAME)


def draw_header():
    draw_text_centered("SYMPHONY Prelude", 512, 50, 5, GOLD_LT)
    hline(332, 692, 106, GOLD_DK)
    fill_circle(512, 106, 3, GOLD)
    draw_text_centered("DETAIL PASSPORT", 512, 122, 3, TEAL)


def draw_eighth_note(cx, head_y, scale, c):
    """One large eighth note: filled head, stem, flag."""
    # Note head (slightly tilted ellipse).
    fill_ellipse(cx, head_y, 17 * scale // 4, 12 * scale // 4, c)
    # Stem up from the right side of the head.
    stem_x = cx + 15 * scale // 4
    vline(stem_x, head_y - 62 * scale // 4, head_y, c)
    fill_rect(stem_x, head_y - 62 * scale // 4, stem_x + 3, head_y, c)
    # Flag curving off the top of the stem.
    top = head_y - 62 * scale // 4
    polygon([(stem_x, top),
             (stem_x + 34 * scale // 4, top + 6),
             (stem_x + 30 * scale // 4, top + 26),
             (stem_x + 14 * scale // 4, top + 22),
             (stem_x + 4, top + 12)], c)


def draw_stamp():
    cx, cy, r = 512, 385, 185
    # Outer gold disc and dotted ring.
    fill_circle(cx, cy, r, GOLD)
    fill_circle(cx, cy, r - 8, GOLD_DK)
    fill_circle(cx, cy, r - 14, STAMP_BG)
    ring(cx, cy, r - 22, r - 26, TEAL)
    # Twelve small gold dots on the ring band.
    for k in range(12):
        a = 2.0 * math.pi * k / 12.0
        dx = int(round((r - 11) * math.cos(a)))
        dy = int(round((r - 11) * math.sin(a)))
        fill_circle(cx + dx, cy + dy, 3, GOLD)
    # Musical-note emblem.
    draw_eighth_note(cx - 6, cy - 55, 5, GOLD_LT)
    # Stamp labels.
    draw_text_centered("FIRST NOTE", cx, cy + 40, 4, GOLD_LT)
    hline(cx - 90, cx + 90, cy + 76, GOLD_DK)
    draw_text_centered("Earned on Soundcheck", cx, cy + 88, 2, TEAL)


def draw_card():
    x0, y0, x1, y1 = 92, 640, 932, 980
    rounded_rect(x0, y0, x1, y1, 22, GOLD_DK)
    rounded_rect(x0 + 3, y0 + 3, x1 - 3, y1 - 3, 20, CARD)
    # Name and pass number.
    draw_text_centered("sunny-falcon-33", 512, 668, 4, INK)
    draw_text_centered("Prelude Pass #0042", 512, 714, 3, GOLD_LT)
    hline(180, 844, 752, LINE)
    # Melody as note names.
    draw_text_centered("C5  E5  G5  A5  G5  E5  D5  C5", 512, 772, 4, INK)
    # Melody on a five-line staff.
    staff_x0, staff_x1 = 176, 880
    staff_top = 850
    for i in range(5):
        y = staff_top + i * 12
        hline(staff_x0, staff_x1, y, MUTED)
        hline(staff_x0, staff_x1, y + 1, MUTED)
    # Diatonic steps above C5: C5=0 D5=1 E5=2 G5=4 A5=5.
    steps = [0, 2, 4, 5, 4, 2, 1, 0]
    for i, step in enumerate(steps):
        nx = 216 + i * 88
        ny = 888 - step * 6
        fill_ellipse(nx, ny, 12, 8, GOLD_LT)
        vline(nx + 11, ny - 34, ny, GOLD_LT)
        fill_rect(nx + 11, ny - 34, nx + 13, ny, GOLD_LT)
    # Footer line.
    draw_text_centered("SOUNDCHECK - FIRST NOTE", 512, 932, 2, MUTED)


def draw_scene():
    draw_background()
    draw_header()
    draw_stamp()
    draw_text_centered(
        "First note struck - eight notes, one beginning. "
        "The Prelude starts here.",
        512, 596, 2, INK)
    draw_card()


# ---------------------------------------------------------------- PNG out
def png_bytes():
    raw = bytearray()
    for y in range(H):
        raw.append(0)  # filter: none
        raw += _px[y * W * 3:(y + 1) * W * 3]
    comp = zlib.compress(bytes(raw), 9)

    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        out += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", comp)
            + chunk(b"IEND", b""))


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    draw_scene()
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as f:
        f.write(png_bytes())
    os.chmod(path, 0o644)


if __name__ == "__main__":
    main()
