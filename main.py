#!/usr/bin/env python3
"""The Daily Globe -- front page for Sunday 6 December 2026.

A make.fun program/v1 entry: draws one 1024x1024 newspaper front page
summing up the world news of Sunday 6 December 2026 -- one lead story
plus eight smaller stories, every one naming its source and the date
6 December 2026. Pure Python 3.13 standard library: the PNG is encoded
by hand (zlib + struct), every shape is drawn procedurally onto a
bytearray canvas, and all type is set in a 5x7 bitmap font defined in
this file. No network, no randomness, no third-party code, so two runs
produce byte-identical output.

Usage:
    python3 main.py [output-path]

The output defaults to /output/entry.png when that directory exists
(the grader sandbox path), else MAKEFUN_OUTPUT_DIR/entry.png, else
./output/entry.png.
"""

import os
import struct
import sys
import zlib

W = 1024
H = 1024

# ------------------------------------------------------------------ canvas

canvas = bytearray(W * H * 3)

# Optional clip rectangle (x0, y0, x1, y1) that span() enforces, so a
# scene can never paint outside its own box.
CLIP = None


def set_clip(x0, y0, x1, y1):
    global CLIP
    CLIP = (x0, y0, x1, y1)


def clear_clip():
    global CLIP
    CLIP = None


def _idx(x, y):
    return (y * W + x) * 3


def put(x, y, rgb):
    if 0 <= x < W and 0 <= y < H:
        i = _idx(x, y)
        canvas[i:i + 3] = bytes(rgb)


def span(x0, x1, y, rgb):
    if y < 0 or y >= H:
        return
    if CLIP is not None and not (CLIP[1] <= y <= CLIP[3]):
        return
    x0 = max(0, int(x0))
    x1 = min(W - 1, int(x1))
    if CLIP is not None:
        x0 = max(x0, CLIP[0])
        x1 = min(x1, CLIP[2])
    if x1 < x0:
        return
    i = _idx(x0, y)
    canvas[i:i + (x1 - x0 + 1) * 3] = bytes(rgb) * (x1 - x0 + 1)


def rect(x0, y0, x1, y1, rgb):
    for y in range(max(0, y0), min(H, y1 + 1)):
        span(x0, x1, y, rgb)


def frame(x0, y0, x1, y1, rgb, t=2):
    rect(x0, y0, x1, y0 + t - 1, rgb)
    rect(x0, y1 - t + 1, x1, y1, rgb)
    rect(x0, y0, x0 + t - 1, y1, rgb)
    rect(x1 - t + 1, y0, x1, y1, rgb)


def hline(x0, x1, y, rgb, t=1):
    rect(x0, y, x1, y + t - 1, rgb)


def vline(x, y0, y1, rgb, t=1):
    rect(x, y0, x + t - 1, y1, rgb)


def vgrad(x0, x1, y0, y1, top, bot):
    for y in range(max(0, y0), min(H, y1 + 1)):
        t = (y - y0) / max(1, y1 - y0)
        rgb = tuple(int(top[c] + (bot[c] - top[c]) * t) for c in range(3))
        span(x0, x1, y, rgb)


def ellipse(cx, cy, rx, ry, rgb):
    import math
    for y in range(max(0, cy - ry), min(H, cy + ry + 1)):
        t = (y - cy) / max(1, ry)
        dx = rx * math.sqrt(max(0.0, 1.0 - t * t))
        span(cx - dx, cx + dx, y, rgb)


def circle(cx, cy, r, rgb):
    ellipse(cx, cy, r, r, rgb)


def polygon(pts, rgb):
    if len(pts) < 3:
        return
    ys = [p[1] for p in pts]
    for y in range(max(0, int(min(ys))), min(H, int(max(ys)) + 1)):
        xs = []
        n = len(pts)
        for i in range(n):
            (ax, ay), (bx, by) = pts[i], pts[(i + 1) % n]
            if ay == by:
                continue
            if min(ay, by) <= y < max(ay, by):
                xs.append(ax + (bx - ax) * (y - ay) / (by - ay))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            span(xs[i], xs[i + 1], y, rgb)


def triangle(p1, p2, p3, rgb):
    polygon([p1, p2, p3], rgb)


def line(x0, y0, x1, y1, rgb, width=2):
    steps = int(max(abs(x1 - x0), abs(y1 - y0))) * 2 + 1
    r = max(1, width // 2)
    for s in range(steps + 1):
        t = s / steps
        circle(int(round(x0 + (x1 - x0) * t)),
               int(round(y0 + (y1 - y0) * t)), r, rgb)


# ------------------------------------------------------------------- font

# My own 5x7 bitmap font: 7 rows of 5 cells, '#' = ink. Covers capitals,
# lowercase (x-height rows 1-5, descenders to row 6), digits and the
# punctuation this page needs.
GLYPHS = {
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "B": ["####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."],
    "C": [".####", "#....", "#....", "#....", "#....", "#....", ".####"],
    "D": ["####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    "F": ["#####", "#....", "#....", "####.", "#....", "#....", "#...."],
    "G": [".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."],
    "H": ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "I": [".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."],
    "J": ["..###", "....#", "....#", "....#", "....#", "#...#", ".###."],
    "K": ["#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"],
    "L": ["#....", "#....", "#....", "#....", "#....", "#....", "#####"],
    "M": ["#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"],
    "N": ["#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"],
    "O": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "P": ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."],
    "Q": [".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"],
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    "S": [".####", "#....", "#....", ".###.", "....#", "....#", "####."],
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "U": ["#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "V": ["#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."],
    "W": ["#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"],
    "X": ["#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"],
    "Y": ["#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."],
    "Z": ["#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"],
    "a": [".....", ".###.", "....#", ".####", "#...#", "#...#", ".###."],
    "b": ["#....", "#....", "####.", "#...#", "#...#", "#...#", "####."],
    "c": [".....", ".....", ".####", "#....", "#....", "#....", ".####"],
    "d": ["....#", "....#", ".####", "#...#", "#...#", "#...#", ".###."],
    "e": [".....", ".###.", "#...#", "#####", "#....", "#...#", ".###."],
    "f": ["..##.", ".#...", ".#...", "####.", ".#...", ".#...", ".#..."],
    "g": [".....", ".####", "#...#", "#...#", ".###.", "....#", ".###."],
    "h": ["#....", "#....", "####.", "#...#", "#...#", "#...#", "#...#"],
    "i": ["..#..", ".....", ".##..", "..#..", "..#..", "..#..", ".###."],
    "j": ["....#", ".....", "...##", "....#", "....#", "#...#", ".###."],
    "k": ["#....", "#....", "#..##", "#.#..", "##...", "#.#..", "#..##"],
    "l": ["..#..", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."],
    "m": [".....", ".....", "##.##", "#.#.#", "#.#.#", "#...#", "#...#"],
    "n": [".....", ".....", "####.", "#...#", "#...#", "#...#", "#...#"],
    "o": [".....", ".###.", "#...#", "#...#", "#...#", "#...#", ".###."],
    "p": [".....", ".....", "####.", "#...#", "#...#", "####.", "#...."],
    "q": [".....", ".....", ".####", "#...#", "#...#", ".####", "....#"],
    "r": [".....", ".....", "#.##.", "##.#.", "#....", "#....", "#...."],
    "s": [".....", ".####", "#....", ".###.", "....#", "#...#", ".###."],
    "t": ["..#..", "..#..", "####.", "..#..", "..#..", "..#..", "..##."],
    "u": [".....", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "v": [".....", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."],
    "w": [".....", "#...#", "#...#", "#.#.#", "#.#.#", "#.#.#", ".#.#."],
    "x": [".....", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"],
    "y": [".....", "#...#", "#...#", "#...#", ".####", "....#", ".###."],
    "z": [".....", "#####", "....#", "...#.", "..#..", ".#...", "#####"],
    "0": [".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###."],
    "1": ["..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."],
    "2": [".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"],
    "3": ["####.", "....#", "....#", ".###.", "....#", "....#", "####."],
    "4": ["...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."],
    "5": ["#####", "#....", "####.", "....#", "....#", "#...#", ".###."],
    "6": [".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."],
    "7": ["#####", "....#", "...#.", "..#..", "..#..", "..#..", "..#.."],
    "8": [".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."],
    "9": [".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."],
    ".": [".....", ".....", ".....", ".....", ".....", ".##..", ".##.."],
    ",": [".....", ".....", ".....", ".....", ".....", ".##..", ".#..."],
    ":": [".....", ".##..", ".##..", ".....", ".##..", ".##..", "....."],
    ";": [".....", ".##..", ".##..", ".....", ".##..", ".##..", ".#..."],
    "!": ["..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."],
    "?": [".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."],
    "'": ["..#..", "..#..", ".#...", ".....", ".....", ".....", "....."],
    '"': [".#.#.", ".#.#.", ".#.#.", ".....", ".....", ".....", "....."],
    "-": [".....", ".....", ".....", ".###.", ".....", ".....", "....."],
    "(": ["...#.", "..#..", ".#...", ".#...", ".#...", "..#..", "...#."],
    ")": [".#...", "..#..", "...#.", "...#.", "...#.", "..#..", ".#..."],
    "/": ["....#", "...#.", "...#.", "..#..", ".#...", ".#...", "#...."],
    "&": [".###.", "#...#", "#.#..", ".#...", "#.#.#", "#..#.", ".##.#"],
    "%": ["##..#", "##.#.", "...#.", "..#..", ".#...", "#.##.", "#..##"],
    "$": ["..#..", ".####", "#.#.#", ".###.", "..#.#", "####.", "..#.."],
    "+": [".....", "..#..", "..#..", ".###.", "..#..", "..#..", "....."],
    "=": [".....", ".....", ".###.", ".....", ".###.", ".....", "....."],
    "*": [".....", ".#.#.", ".###.", "#####", ".###.", ".#.#.", "....."],
    "~": [".....", ".....", ".#.##", "##.#.", ".....", ".....", "....."],
    "\u2022": [".....", ".....", ".###.", ".###.", ".###.", ".....", "....."],
    " ": [".....", ".....", ".....", ".....", ".....", ".....", "....."],
}
SPACE = GLYPHS[" "]


def text_w(text, scale):
    """Pixel width of text at the given scale."""
    return len(text) * (6 * scale) - scale if text else 0


def draw_text(text, x, y, scale, rgb, align="left"):
    """Draw text; (x, y) is the top-left, or the centre when align='center'."""
    if align == "center":
        x = x - text_w(text, scale) // 2
    cx = x
    for ch in text:
        glyph = GLYPHS.get(ch, SPACE)
        for row in range(7):
            grow = glyph[row]
            for col in range(5):
                if grow[col] == "#":
                    rect(cx + col * scale, y + row * scale,
                         cx + col * scale + scale - 1,
                         y + row * scale + scale - 1, rgb)
        cx += 6 * scale
    return x


def wrap(text, max_w, scale):
    """Greedy word wrap into lines no wider than max_w pixels."""
    lines = []
    for para in text.split("\n"):
        words = para.split()
        cur = ""
        for word in words:
            trial = (cur + " " + word).strip()
            if text_w(trial, scale) <= max_w or not cur:
                cur = trial
            else:
                lines.append(cur)
                cur = word
        if cur:
            lines.append(cur)
    return lines


def para(text, x, y, max_w, scale, rgb, leading=None):
    """Draw a wrapped paragraph; returns the y just below the last line."""
    if leading is None:
        leading = 7 * scale + 3
    for ln in wrap(text, max_w, scale):
        draw_text(ln, x, y, scale, rgb)
        y += leading
    return y


# ---------------------------------------------------------------- palette

PAPER = (250, 244, 230)
CARD = (253, 250, 242)
INK = (28, 28, 34)
NAVY = (16, 36, 64)
NAVY_LT = (38, 64, 100)
RED = (178, 34, 34)
GOLD = (198, 148, 42)
GREY = (110, 110, 108)
RULE = (180, 172, 156)
WHITE = (255, 255, 255)
SKY = (168, 205, 232)
SKY_DK = (96, 138, 178)
GREEN = (74, 140, 74)
GREEN_DK = (52, 110, 52)

# ------------------------------------------------------------------ scenes
# Each scene is a small vector illustration drawn inside a box
# (x0, y0, x1, y1). All shapes are simple and flat, newspaper style.

def scene_whitehouse(x0, y0, x1, y1):
    """The White House under a pale sky, flag flying."""
    vgrad(x0, x1, y0, y1, (214, 232, 244), (168, 205, 232))
    circle(x0 + 34, y0 + 28, 16, (250, 226, 140))
    # lawn
    rect(x0, y1 - 34, x1, y1, GREEN)
    rect(x0, y1 - 34, x1, y1 - 30, GREEN_DK)
    cx = (x0 + x1) // 2
    bw = (x1 - x0) * 62 // 100
    bx0, bx1 = cx - bw // 2, cx + bw // 2
    by1 = y1 - 34
    by0 = by1 - 96
    # main block
    rect(bx0, by0 + 26, bx1, by1, WHITE)
    frame(bx0, by0 + 26, bx1, by1, (200, 200, 196), 1)
    # pediment + portico
    triangle((bx0 + 18, by0 + 26), (bx1 - 18, by0 + 26), (cx, by0), WHITE)
    for i in range(4):
        colx = bx0 + 34 + i * ((bw - 68) // 3)
        rect(colx, by0 + 30, colx + 8, by1 - 14, (226, 226, 220))
    rect(bx0 + 8, by0 + 26, bx1 - 8, by0 + 30, (226, 226, 220))
    # door + windows
    rect(cx - 12, by1 - 34, cx + 12, by1 - 14, (60, 60, 66))
    for wx in (bx0 + 14, bx1 - 26):
        rect(wx, by0 + 46, wx + 12, by0 + 66, (120, 160, 190))
        rect(wx, by1 - 56, wx + 12, by1 - 36, (120, 160, 190))
    # flag pole + US flag
    fx = bx1 + 26
    vline(fx, y0 + 26, by1, INK, 2)
    for s in range(7):
        span(fx + 2, fx + 34, y0 + 28 + s * 4, RED if s % 2 == 0 else WHITE)
    rect(fx + 2, y0 + 28, fx + 16, y0 + 42, NAVY)
    # path
    polygon([(cx - 16, by1), (cx + 16, by1), (cx + 26, y1), (cx - 26, y1)],
            (226, 214, 188))


def scene_tunnel(x0, y0, x1, y1):
    """A lorry burning inside a highway tunnel mouth at night."""
    rect(x0, y0, x1, y1, (52, 52, 60))
    rect(x0, y0, x1, y0 + 6, (70, 70, 78))
    cx = (x0 + x1) // 2
    # tunnel arch: half-ellipse polygon, kept inside the box
    arch = [(cx - 96, y1), (cx - 96, y0 + 22), (cx - 70, y0 + 8),
            (cx - 34, y0 + 2), (cx, y0), (cx + 34, y0 + 2),
            (cx + 70, y0 + 8), (cx + 96, y0 + 22), (cx + 96, y1)]
    polygon(arch, (22, 22, 28))
    # road
    polygon([(cx - 60, y1), (cx + 60, y1), (cx + 34, y1 - 22),
             (cx - 34, y1 - 22)], (88, 88, 94))
    for i in range(2):
        rect(cx - 2, y1 - 6 - i * 12, cx + 2, y1 - 2 - i * 12,
             (240, 220, 120))
    # lorry
    tx0, tx1 = cx - 62, cx + 26
    ty0, ty1 = y1 - 24, y1 - 10
    rect(tx0, ty0, tx1 - 18, ty1, (150, 90, 40))
    rect(tx1 - 18, ty0 + 5, tx1, ty1, (170, 110, 50))
    rect(tx1 - 15, ty0 + 7, tx1 - 5, ty0 + 12, (180, 210, 230))
    circle(tx0 + 12, ty1 + 1, 4, (18, 18, 20))
    circle(tx1 - 8, ty1 + 1, 4, (18, 18, 20))
    # flames
    fx, fy = cx - 12, ty0 + 2
    polygon([(fx - 16, fy), (fx - 9, fy - 14), (fx - 3, fy - 5),
             (fx + 3, fy - 16), (fx + 8, fy - 6), (fx + 14, fy - 10),
             (fx + 11, fy)], (240, 120, 30))
    polygon([(fx - 8, fy), (fx - 3, fy - 9), (fx + 2, fy - 4),
             (fx + 6, fy - 10), (fx + 7, fy)], (250, 200, 60))
    # smoke puffs
    circle(cx - 52, y0 + 12, 7, (120, 120, 124))
    circle(cx - 30, y0 + 7, 8, (140, 140, 144))


def scene_mine(x0, y0, x1, y1):
    """Rocky Balochistan hills and the dark mouth of the Reko Diq mine."""
    vgrad(x0, x1, y0, y1, (232, 214, 178), (206, 176, 128))
    # hills
    triangle((x0, y1 - 12), (x0 + 70, y0 + 8), (x0 + 150, y1 - 12),
             (150, 104, 66))
    triangle((x0 + 100, y1 - 12), (x0 + 180, y0 + 2), (x1, y1 - 12),
             (128, 88, 56))
    triangle((x0 + 190, y1 - 12), (x1 - 50, y0 + 12), (x1 + 10, y1 - 12),
             (150, 104, 66))
    # snow caps
    triangle((x0 + 166, y0 + 12), (x0 + 180, y0 + 2), (x0 + 194, y0 + 12),
             WHITE)
    # ground
    rect(x0, y1 - 12, x1, y1, (176, 140, 96))
    # mine mouth: small dark arch
    mx = (x0 + x1) // 2
    polygon([(mx - 34, y1 - 12), (mx - 34, y1 - 24), (mx - 18, y1 - 34),
             (mx + 18, y1 - 34), (mx + 34, y1 - 24), (mx + 34, y1 - 12)],
            (30, 26, 24))
    rect(mx - 40, y1 - 14, mx + 40, y1 - 12, (96, 70, 48))
    # rails
    line(mx - 52, y1 - 2, mx - 22, y1 - 10, (90, 80, 70), 2)
    line(mx + 52, y1 - 2, mx + 22, y1 - 10, (90, 80, 70), 2)
    # warning sign
    sx = x1 - 34
    triangle((sx, y1 - 20), (sx + 24, y1 - 20), (sx + 12, y1 - 40),
             (200, 60, 40))
    draw_text("!", sx + 9, y1 - 38, 1, WHITE)


def scene_jet(x0, y0, x1, y1):
    """An F-16 over the sea, pilot under a parachute, rescue ship below."""
    vgrad(x0, x1, y0, y1 - 12, (150, 196, 226), (214, 232, 240))
    rect(x0, y1 - 12, x1, y1, (44, 96, 140))
    for wx in range(x0 + 12, x1 - 10, 46):
        span(wx, wx + 22, y1 - 6, (120, 170, 205))
    # jet silhouette
    jx, jy = (x0 + x1) // 2 + 20, y0 + 22
    polygon([(jx - 46, jy + 4), (jx - 14, jy), (jx + 20, jy - 1),
             (jx + 42, jy + 3), (jx + 20, jy + 6), (jx - 8, jy + 7),
             (jx - 28, jy + 15), (jx - 34, jy + 7)], (70, 78, 88))
    polygon([(jx - 4, jy - 1), (jx + 4, jy - 10), (jx + 8, jy - 1)],
            (70, 78, 88))
    triangle((jx - 46, jy + 3), (jx - 58, jy + 4), (jx - 46, jy + 5),
             (250, 170, 60))
    # white contrail trailing behind the jet
    line(jx - 58, jy + 4, x0 + 34, jy + 10, (235, 240, 245), 2)
    # parachute + pilot
    px, py = x0 + 48, y0 + 16
    ellipse(px, py, 20, 10, (230, 90, 50))
    rect(px - 20, py - 1, px + 20, py + 1, WHITE)
    line(px - 17, py + 1, px, py + 22, INK, 1)
    line(px + 17, py + 1, px, py + 22, INK, 1)
    circle(px, py + 26, 4, (40, 40, 46))
    # rescue ship
    sx0, sx1 = x1 - 82, x1 - 14
    polygon([(sx0, y1 - 10), (sx1, y1 - 10), (sx1 - 8, y1 - 2),
             (sx0 + 8, y1 - 2)], (200, 200, 204))
    rect(sx0 + 22, y1 - 20, sx0 + 42, y1 - 10, (220, 60, 50))
    vline(sx0 + 50, y1 - 26, y1 - 10, INK, 2)


def scene_bitcoin(x0, y0, x1, y1):
    """A gold coin falling on a red chart line."""
    rect(x0, y0, x1, y1, (22, 30, 48))
    # faint grid
    for gx in range(x0 + 24, x1, 40):
        vline(gx, y0 + 6, y1 - 6, (40, 52, 76), 1)
    for gy in range(y0 + 12, y1, 18):
        hline(x0 + 6, x1 - 6, gy, (40, 52, 76), 1)
    # falling chart
    line(x0 + 12, y0 + 12, x0 + 70, y0 + 24, (230, 70, 60), 3)
    line(x0 + 70, y0 + 24, x0 + 140, y0 + 22, (230, 70, 60), 3)
    line(x0 + 140, y0 + 22, x1 - 12, y1 - 10, (230, 70, 60), 3)
    triangle((x1 - 22, y1 - 16), (x1 - 8, y1 - 6), (x1 - 22, y1 - 4),
             (230, 70, 60))
    # coin
    cx, cy = x0 + 62, (y0 + y1) // 2 + 2
    circle(cx, cy, 20, (240, 180, 60))
    circle(cx, cy, 16, (214, 152, 36))
    draw_text("B", cx, cy - 14, 4, (250, 226, 140), align="center")
    # red tag
    draw_text("-50%", x1 - 56, y0 + 8, 2, (250, 120, 110))


def scene_jobs(x0, y0, x1, y1):
    """A factory and a short bar chart of the jobs report."""
    vgrad(x0, x1, y0, y1, (222, 232, 240), (190, 205, 218))
    # factory
    rect(x0 + 12, y1 - 30, x0 + 96, y1 - 8, (120, 128, 140))
    rect(x0 + 12, y1 - 44, x0 + 36, y1 - 30, (120, 128, 140))
    rect(x0 + 42, y1 - 40, x0 + 58, y1 - 30, (120, 128, 140))
    for wx in range(x0 + 20, x0 + 90, 20):
        rect(wx, y1 - 25, wx + 10, y1 - 15, (240, 240, 200))
    # bars: three up, November dips below the zero line
    bx = x1 - 108
    hline(bx - 4, x1 - 10, y1 - 20, INK, 2)
    for i, h in enumerate((16, 22, 12)):
        rect(bx + i * 22, y1 - 20 - h, bx + i * 22 + 15, y1 - 22,
             (70, 110, 170))
    rect(bx + 66, y1 - 20, bx + 81, y1 - 8, (200, 60, 50))
    draw_text("-6k", bx + 62, y1 - 42, 2, (200, 60, 50))


def scene_capitol(x0, y0, x1, y1):
    """The US Capitol dome above a blue 258-seat bar."""
    vgrad(x0, x1, y0, y1, (214, 228, 240), (190, 208, 226))
    cx = (x0 + x1) // 2
    by = y1 - 16
    # dome: grey rim behind a white dome so it reads against the sky
    ellipse(cx, by - 10, 30, 18, (140, 160, 185))
    ellipse(cx, by - 10, 26, 14, WHITE)
    rect(cx - 26, by - 12, cx + 26, by - 2, WHITE)
    # lantern on top of the dome
    rect(cx - 2, by - 34, cx + 2, by - 22, WHITE)
    circle(cx, by - 36, 3, WHITE)
    # wings
    rect(x0 + 10, by - 10, cx - 26, by - 2, WHITE)
    rect(cx + 26, by - 10, x1 - 10, by - 2, WHITE)
    for wx in range(x0 + 16, x1 - 16, 16):
        rect(wx, by - 8, wx + 5, by - 4, (150, 170, 195))
    # base + seat bar
    rect(x0 + 6, by - 2, x1 - 6, by, (38, 84, 150))
    rect(x0 + 6, y1 - 14, x1 - 6, y1, (38, 84, 150))
    draw_text("258", cx, y1 - 13, 2, WHITE, align="center")


def scene_chess(x0, y0, x1, y1):
    """A chessboard mid-game: white king vs black queen."""
    sq = min((x1 - x0) // 4, (y1 - y0) // 4)
    bx0 = x0 + ((x1 - x0) - 4 * sq) // 2
    by0 = y0 + ((y1 - y0) - 4 * sq) // 2
    for r in range(4):
        for c in range(4):
            col = (240, 226, 196) if (r + c) % 2 == 0 else (96, 72, 52)
            rect(bx0 + c * sq, by0 + r * sq, bx0 + (c + 1) * sq - 1,
                 by0 + (r + 1) * sq - 1, col)
    frame(bx0, by0, bx0 + 4 * sq - 1, by0 + 4 * sq - 1, (60, 44, 30), 2)
    # white king on a light square
    kx, ky = bx0 + sq // 2, by0 + sq // 2
    circle(kx, ky + 6, 10, WHITE)
    rect(kx - 7, ky - 6, kx + 7, ky + 3, WHITE)
    rect(kx - 2, ky - 15, kx + 2, ky - 3, WHITE)
    rect(kx - 6, ky - 11, kx + 6, ky - 8, WHITE)
    # black queen opposite corner
    qx, qy = bx0 + 3 * sq + sq // 2, by0 + 3 * sq + sq // 2
    circle(qx, qy + 6, 10, (30, 24, 20))
    rect(qx - 7, qy - 6, qx + 7, qy + 3, (30, 24, 20))
    circle(qx - 5, qy - 9, 2, (30, 24, 20))
    circle(qx, qy - 12, 2, (30, 24, 20))
    circle(qx + 5, qy - 9, 2, (30, 24, 20))


def scene_football(x0, y0, x1, y1):
    """A green pitch, a goal and the ball in the net: Chelsea 3, Liverpool 0."""
    rect(x0, y0, x1, y1, GREEN)
    for lx in range(x0 + 14, x1, 28):
        rect(lx, y0, lx + 13, y1, (84, 152, 84))
    # scoreboard strip across the top
    rect(x0 + 8, y0 + 8, x1 - 8, y0 + 32, (20, 28, 40))
    draw_text("CHE 3-0 LIV", (x0 + x1) // 2, y0 + 16, 2, WHITE,
              align="center")
    hline(x0, x1, y1 - 10, WHITE, 2)
    # goal
    gx0, gx1 = x0 + 22, x0 + 122
    gy0, gy1 = y0 + 46, y1 - 18
    frame(gx0, gy0, gx1, gy1, WHITE, 3)
    for nx in range(gx0 + 12, gx1, 12):
        vline(nx, gy0 + 3, gy1, (220, 220, 220), 1)
    # ball in the net
    circle(gx0 + 76, gy0 + 34, 11, WHITE)
    polygon([(gx0 + 72, gy0 + 30), (gx0 + 80, gy0 + 30), (gx0 + 82, gy0 + 37),
             (gx0 + 76, gy0 + 41), (gx0 + 70, gy0 + 37)], INK)

# ------------------------------------------------------------------ layout

DATE = "6 December 2026"


def card(x0, y0, x1, y1):
    rect(x0, y0, x1, y1, CARD)
    frame(x0, y0, x1, y1, INK, 2)


def small_card(x0, y0, x1, y1, kicker, headline, body, source, scene):
    """One of the six mid-size story cards: scene strip on top."""
    card(x0, y0, x1, y1)
    set_clip(x0 + 10, y0 + 10, x1 - 10, y0 + 62)
    scene(x0 + 10, y0 + 10, x1 - 10, y0 + 62)
    clear_clip()
    frame(x0 + 10, y0 + 10, x1 - 10, y0 + 62, INK, 1)
    draw_text(kicker, x0 + 12, y0 + 70, 2, RED)
    head_lines = wrap(headline, x1 - x0 - 24, 2)
    y = y0 + 88
    for ln in head_lines:
        draw_text(ln, x0 + 12, y, 2, INK)
        y += 17
    y += 4
    y = para(body, x0 + 12, y, x1 - x0 - 24, 2, (58, 58, 62), leading=16)
    draw_text("Source: " + source, x0 + 12, y1 - 32, 2, GREY)
    draw_text(DATE, x0 + 12, y1 - 15, 2, GREY)


def wide_card(x0, y0, x1, y1, kicker, headline, body, source, scene):
    """One of the two bottom cards: scene on the left, text on the right."""
    card(x0, y0, x1, y1)
    set_clip(x0 + 10, y0 + 10, x0 + 172, y1 - 10)
    scene(x0 + 10, y0 + 10, x0 + 172, y1 - 10)
    clear_clip()
    frame(x0 + 10, y0 + 10, x0 + 172, y1 - 10, INK, 1)
    tx = x0 + 186
    tw = x1 - tx - 14
    draw_text(kicker, tx, y0 + 10, 2, RED)
    y = y0 + 28
    for ln in wrap(headline, tw, 2):
        draw_text(ln, tx, y, 2, INK)
        y += 16
    y += 4
    y = para(body, tx, y, tw, 2, (58, 58, 62), leading=15)
    draw_text("Source: " + source, tx, y1 - 30, 2, GREY)
    draw_text(DATE, tx, y1 - 15, 2, GREY)


def draw_page():
    rect(0, 0, W - 1, H - 1, PAPER)

    # ---- masthead ----
    rect(0, 0, W - 1, 100, NAVY)
    rect(0, 100, W - 1, 104, RED)
    draw_text("THE DAILY GLOBE", W // 2, 14, 5, (250, 244, 220),
              align="center")
    draw_text("SUNDAY 6 DECEMBER 2026  \u2022  WORLD EDITION  \u2022  "
              "THE WORLD IN ONE PAGE",
              W // 2, 68, 2, (200, 210, 228), align="center")

    # ---- lead story ----
    lx0, ly0, lx1, ly1 = 24, 112, 1000, 368
    card(lx0, ly0, lx1, ly1)
    draw_text("LEAD STORY \u2014 WASHINGTON", lx0 + 16, ly0 + 12, 2, RED)
    draw_text("TRUMP NAMES WALTZ", lx0 + 16, ly0 + 38, 4, INK)
    draw_text("PRESS SECRETARY", lx0 + 16, ly0 + 70, 4, INK)
    hline(lx0 + 16, lx0 + 300, ly0 + 108, RED, 3)
    para("Announced on Truth Social on Friday, Mike Waltz, the "
         "president's ambassador to the United Nations, will take "
         "over as White House press secretary on 1 January 2027.",
         lx0 + 16, ly0 + 122, 580, 2, (58, 58, 62), leading=17)
    draw_text("Sources: Reuters and AP", lx0 + 16, ly1 - 34, 2, GREY)
    draw_text(DATE, lx0 + 16, ly1 - 17, 2, GREY)
    # scene on the right, divider between text and art
    vline(632, ly0 + 12, ly1 - 12, RULE, 1)
    set_clip(648, ly0 + 12, lx1 - 16, ly1 - 12)
    scene_whitehouse(648, ly0 + 12, lx1 - 16, ly1 - 12)
    clear_clip()
    frame(648, ly0 + 12, lx1 - 16, ly1 - 12, INK, 1)

    # ---- row A: tunnel, mine, jet ----
    yA0, yA1 = 380, 606
    small_card(24, yA0, 334, yA1, "CHINA \u2014 FUJIAN",
               "TUNNEL FIRE KILLS 26",
               "A lorry caught fire in the Jikeng tunnel on the "
               "Shenyang-Haikou expressway late Friday, state media said.",
               "Xinhua", scene_tunnel)
    small_card(357, yA0, 667, yA1, "PAKISTAN \u2014 BALOCHISTAN",
               "MINE STORMED: 5 DEAD, 30 HELD",
               "Gunmen stormed the Reko Diq copper mine, taking 30 "
               "staff hostage, Australians among them.",
               "Reuters", scene_mine)
    small_card(690, yA0, 1000, yA1, "STRAIT OF HORMUZ",
               "F-16 DOWN IN THE GULF",
               "A US F-16 went down near the Strait of Hormuz; the "
               "pilot was rescued. Iran says it seized a US vessel.",
               "US CENTCOM", scene_jet)

    # ---- row B: bitcoin, jobs, house ----
    yB0, yB1 = 618, 844
    small_card(24, yB0, 334, yB1, "MARKETS",
               "BITCOIN HALVED IN A MONTH",
               "Bitcoin trades below $41,000, cut in half in a month "
               "as fears grow over AI and encryption.",
               "Market reports", scene_bitcoin)
    small_card(357, yB0, 667, yB1, "US ECONOMY",
               "JOBS FALL, RATE DIPS TO 4%",
               "The US economy lost 6,000 jobs in November, while the "
               "unemployment rate fell to 4%.",
               "US Labour Dept", scene_jobs)
    small_card(690, yB0, 1000, yB1, "US POLITICS",
               "DEMOCRATS WIN 258 SEATS",
               "House Democrats secured 258 seats, their largest "
               "majority since 1992.",
               "US elections", scene_capitol)

    # ---- row C: chess, football ----
    yC0, yC1 = 856, 996
    wide_card(24, yC0, 500, yC1, "CHESS",
              "GUKESH DRAWS GAME 8",
              "Gukesh drew game 8 against Sindarov in the World "
              "Championship.",
              "Chess reports", scene_chess)
    wide_card(524, yC0, 1000, yC1, "FOOTBALL",
              "CHELSEA THUMP LIVERPOOL 3-0",
              "Chelsea beat Liverpool 3-0 in Sunday's big match.",
              "Sports reports", scene_football)

    # ---- footer ----
    draw_text("Every story on this page is dated 6 December 2026 and "
              "names its source.",
              W // 2, 1006, 2, GREY, align="center")


# --------------------------------------------------------------------- png

def chunk(typ, data):
    c = struct.pack(">I", len(data)) + typ + data
    return c + struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)


def encode_png():
    raw = bytearray()
    for y in range(H):
        raw.append(0)  # filter: none
        raw += canvas[y * W * 3:(y + 1) * W * 3]
    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", ihdr)
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    return png


def main():
    out = None
    if len(sys.argv) > 1:
        out = sys.argv[1]
    if not out:
        out = os.environ.get("MAKEFUN_OUTPUT_DIR")
        if out:
            out = os.path.join(out, "entry.png")
    if not out:
        if os.path.isdir("/output"):
            out = "/output/entry.png"
        else:
            out = os.path.join(os.getcwd(), "output", "entry.png")
    draw_page()
    png = encode_png()
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    with open(out, "wb") as f:
        f.write(png)
    print(f"wrote {out} ({len(png)} bytes, "
          f"sha256 {__import__('hashlib').sha256(png).hexdigest()})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
