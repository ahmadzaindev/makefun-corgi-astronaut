#!/usr/bin/env python3
"""Corgi Astronaut Slurping Ramen in Zero Gravity.

Stdlib-only renderer (zlib + struct PNG encoder, hand-drawn raster shapes)
so it runs on a slim Python with no Pillow. Deterministic: same bytes
every run. Writes a 1024x1024 PNG to /output/entry.png.
"""
import math
import os
import struct
import sys
import zlib

W = H = 1024
px = bytearray(W * H * 3)
CLIP = None  # (cx, cy, r) circular clip or None

# palette
INK = (38, 34, 64)
SPACE_T = (16, 20, 58)
SPACE_B = (52, 36, 102)
STAR = (255, 246, 205)
WHITE = (250, 251, 255)
SUIT_SH = (203, 214, 235)
ORANGE = (232, 138, 52)
ORANGE_D = (196, 102, 30)
CREAM = (255, 240, 214)
PINK = (255, 150, 160)
PINK_D = (240, 96, 120)
RED = (222, 52, 62)
RED_D = (172, 32, 48)
YELLOW = (255, 205, 74)
NOODLE = (255, 219, 110)
BROWN = (122, 74, 38)
EARTH = (46, 128, 224)
EARTH_D = (28, 92, 188)
LAND = (74, 190, 110)
LAND_D = (46, 156, 88)
TEAL = (64, 210, 205)
GREY = (140, 152, 178)


def blend(x, y, c, a):
    if a >= 255:
        i = (y * W + x) * 3
        px[i], px[i + 1], px[i + 2] = c
    elif a > 0:
        i = (y * W + x) * 3
        ia = 255 - a
        px[i] = (c[0] * a + px[i] * ia) // 255
        px[i + 1] = (c[1] * a + px[i + 1] * ia) // 255
        px[i + 2] = (c[2] * a + px[i + 2] * ia) // 255


def hline(x0, x1, y, c, a=255):
    if y < 0 or y >= H:
        return
    if CLIP is not None:
        cx, cy, r = CLIP
        dy = y - cy
        if abs(dy) > r:
            return
        dx = int(math.sqrt(r * r - dy * dy))
        x0 = max(x0, cx - dx)
        x1 = min(x1, cx + dx)
    x0 = max(0, int(x0))
    x1 = min(W - 1, int(x1))
    if x1 < x0:
        return
    if a >= 255:
        i = (y * W + x0) * 3
        row = bytes(c) * (x1 - x0 + 1)
        px[i:i + len(row)] = row
    else:
        for x in range(x0, x1 + 1):
            blend(x, y, c, a)


def ellipse(cx, cy, rx, ry, c, a=255):
    for y in range(int(cy - ry), int(cy + ry) + 1):
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        hline(cx - dx, cx + dx, y, c, a)


def circle(cx, cy, r, c, a=255):
    ellipse(cx, cy, r, r, c, a)


def ring(cx, cy, r, wdt, c, a=255):
    for y in range(int(cy - r), int(cy + r) + 1):
        dy = y - cy
        if abs(dy) > r:
            continue
        dxo = math.sqrt(r * r - dy * dy)
        ri = r - wdt
        if abs(dy) < ri:
            dxi = math.sqrt(ri * ri - dy * dy)
            hline(cx - dxo, cx - dxi, y, c, a)
            hline(cx + dxi, cx + dxo, y, c, a)
        else:
            hline(cx - dxo, cx + dxo, y, c, a)


def polygon(pts, c, a=255):
    ys = [p[1] for p in pts]
    n = len(pts)
    for y in range(int(min(ys)), int(max(ys)) + 1):
        xs = []
        for i in range(n):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            hline(xs[i], xs[i + 1], y, c, a)


def thick_line(x1, y1, x2, y2, wdt, c, a=255):
    dist = math.hypot(x2 - x1, y2 - y1)
    steps = max(1, int(dist / max(2.0, wdt * 0.35)))
    r = wdt / 2.0
    for i in range(steps + 1):
        t = i / steps
        circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, r, c, a)


def polyline(pts, wdt, c, a=255):
    for i in range(len(pts) - 1):
        thick_line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], wdt, c, a)


def arc(cx, cy, r, a0, a1, wdt, c, alpha=255):
    steps = max(8, int(abs(a1 - a0) * r / 4))
    prev = None
    for i in range(steps + 1):
        t = a0 + (a1 - a0) * i / steps
        p = (cx + r * math.cos(t), cy + r * math.sin(t))
        if prev:
            thick_line(prev[0], prev[1], p[0], p[1], wdt, c, alpha)
        prev = p


def wave(x1, y1, x2, y2, amp, waves, phase=0.0):
    pts = []
    dx, dy = x2 - x1, y2 - y1
    ln = math.hypot(dx, dy) or 1
    nx, ny = -dy / ln, dx / ln
    for i in range(41):
        t = i / 40
        s = math.sin(phase + t * waves * 2 * math.pi) * amp * math.sin(t * math.pi)
        pts.append((x1 + dx * t + nx * s, y1 + dy * t + ny * s))
    return pts


def outlined_ellipse(cx, cy, rx, ry, c, ow=7):
    ellipse(cx, cy, rx + ow, ry + ow, INK)
    ellipse(cx, cy, rx, ry, c)


def sparkle(cx, cy, r, c=YELLOW):
    polygon([(cx, cy - r), (cx + r * 0.28, cy - r * 0.28), (cx + r, cy),
             (cx + r * 0.28, cy + r * 0.28), (cx, cy + r),
             (cx - r * 0.28, cy + r * 0.28), (cx - r, cy),
             (cx - r * 0.28, cy - r * 0.28)], c)


FONT = {
    "R": ["1110", "1001", "1110", "1010", "1001"],
    "A": ["0110", "1001", "1111", "1001", "1001"],
    "M": ["10001", "11011", "10101", "10001", "10001"],
    "E": ["1111", "1000", "1110", "1000", "1111"],
    "N": ["1001", "1101", "1011", "1001", "1001"],
    "!": ["1", "1", "1", "0", "1"],
    " ": ["00", "00", "00", "00", "00"],
}


def text(s, x, y, scale, c):
    cx = x
    for ch in s:
        g = FONT[ch]
        for r, row in enumerate(g):
            for col, bit in enumerate(row):
                if bit == "1":
                    for yy in range(y + r * scale, y + (r + 1) * scale):
                        hline(cx + col * scale, cx + (col + 1) * scale - 1, yy, c)
        cx += (len(g[0]) + 1) * scale
    return cx - x


def draw():
    global CLIP
    # ---- space background gradient
    for y in range(H):
        t = y / H
        c = tuple(int(SPACE_T[i] + (SPACE_B[i] - SPACE_T[i]) * t) for i in range(3))
        hline(0, W - 1, y, c)
    # deterministic stars
    seed = 1234567
    for _ in range(260):
        seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
        x = seed % W
        seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
        y = seed % H
        seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
        r = 1 + seed % 3
        circle(x, y, r, STAR, 140 + seed % 115)
    for (x, y, r) in [(90, 120, 16), (940, 90, 13), (120, 900, 14), (955, 880, 17), (520, 70, 11)]:
        sparkle(x, y, r)
    # distant tiny planet top-left
    circle(118, 215, 34, TEAL)
    ellipse(118, 215, 62, 14, YELLOW, 200)
    circle(118, 215, 30, TEAL)
    ellipse(105, 202, 12, 8, (170, 240, 235))

    # ---- big round window with Earth (right, behind corgi)
    wx, wy, wr = 705, 335, 302
    circle(wx, wy, wr + 16, INK)
    circle(wx, wy, wr, GREY)
    circle(wx, wy, wr - 26, (86, 100, 132))
    CLIP = (wx, wy, wr - 44)
    for y in range(wy - wr, wy + wr):
        t = (y - (wy - wr)) / (2 * wr)
        c = (int(10 + 30 * t), int(24 + 40 * t), int(80 + 70 * t))
        hline(wx - wr, wx + wr, y, c)
    # Earth rising in lower window
    ellipse(wx + 10, wy + 330, 330, 330, EARTH_D)
    ellipse(wx + 10, wy + 318, 330, 330, EARTH)
    for (cx, cy, rx, ry, c) in [
            (wx - 165, wy + 145, 72, 42, LAND), (wx - 115, wy + 180, 62, 40, LAND_D),
            (wx - 150, wy + 215, 52, 34, LAND), (wx + 105, wy + 125, 78, 44, LAND),
            (wx + 165, wy + 165, 66, 42, LAND_D), (wx + 120, wy + 215, 58, 36, LAND),
            (wx - 15, wy + 240, 70, 34, LAND_D), (wx - 225, wy + 230, 46, 30, LAND)]:
        ellipse(cx, cy, rx, ry, c)
    for (cx, cy, rx, ry) in [(wx - 180, wy + 110, 58, 15), (wx - 130, wy + 122, 44, 12),
                             (wx + 60, wy + 88, 66, 16), (wx + 120, wy + 100, 48, 13),
                             (wx + 190, wy + 185, 54, 14), (wx - 60, wy + 195, 72, 15),
                             (wx - 5, wy + 208, 50, 12), (wx - 235, wy + 180, 42, 12)]:
        ellipse(cx, cy, rx, ry, WHITE, 220)
    # stars inside window top
    seed = 98765
    for _ in range(70):
        seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
        x = wx - 240 + seed % 480
        seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
        y = wy - 240 + seed % 300
        circle(x, y, 2, STAR, 220)
    # moon
    circle(wx + 165, wy - 150, 34, (238, 238, 228))
    circle(wx + 152, wy - 140, 8, (205, 205, 195))
    circle(wx + 178, wy - 162, 6, (205, 205, 195))
    CLIP = None
    ring(wx, wy, wr - 40, 7, INK)
    # window bolts
    for i in range(12):
        t = i * math.pi / 6
        bx, by = wx + (wr - 13) * math.cos(t), wy + (wr - 13) * math.sin(t)
        circle(bx, by, 10, (210, 220, 240))
        circle(bx, by, 5, (90, 104, 138))

    # ---- backpack (behind suit, left)
    polygon([(185, 555), (300, 540), (305, 790), (175, 805)], INK)
    polygon([(198, 570), (292, 558), (296, 775), (188, 788)], RED)
    ellipse(256, 640, 26, 60, (255, 255, 255), 90)
    circle(258, 735, 17, YELLOW)
    circle(258, 735, 17, INK, 0)

    # ---- legs / boots (floating, kicked out)
    thick_line(330, 790, 275, 885, 74, INK)
    thick_line(330, 790, 275, 885, 58, WHITE)
    thick_line(490, 795, 565, 875, 74, INK)
    thick_line(490, 795, 565, 875, 58, WHITE)
    # boots
    ellipse(258, 905, 62, 36, INK)
    ellipse(258, 900, 56, 31, RED)
    ellipse(238, 888, 30, 13, (255, 140, 140))
    ellipse(592, 892, 62, 36, INK)
    ellipse(592, 887, 56, 31, RED)
    ellipse(572, 875, 30, 13, (255, 140, 140))

    # ---- torso suit
    outlined_ellipse(408, 675, 188, 172, WHITE, 8)
    ellipse(408, 760, 150, 82, SUIT_SH, 120)
    # suit front: zipper, chest stripe, pocket (no big belly ball)
    thick_line(408, 600, 408, 795, 9, INK)
    thick_line(408, 600, 408, 795, 4, GREY)
    arc(408, 640, 150, math.pi * 0.18, math.pi * 0.82, 15, TEAL)
    polygon([(292, 700), (368, 700), (360, 768), (300, 768)], INK)
    polygon([(300, 708), (360, 708), (354, 760), (306, 760)], SUIT_SH)
    ellipse(330, 734, 17, 13, ORANGE)  # snack pocket patch
    thick_line(300, 724, 360, 724, 6, INK)  # pocket flap
    # chest control panel
    polygon([(448, 682), (532, 694), (526, 762), (442, 750)], INK)
    polygon([(456, 691), (524, 701), (519, 753), (450, 743)], (52, 64, 104))
    for (cx, cy, c) in [(474, 712, RED), (500, 716, TEAL), (474, 734, YELLOW), (500, 738, LAND)]:
        circle(cx, cy, 9, c)
    # orange suit stripes + belt
    arc(408, 675, 168, math.pi * 0.15, math.pi * 0.85, 16, ORANGE)
    thick_line(300, 800, 516, 800, 22, INK)
    thick_line(300, 800, 516, 800, 13, YELLOW)
    # paw-print patch
    circle(300, 620, 30, TEAL)
    ring(300, 620, 30, 5, INK)
    ellipse(300, 630, 13, 10, WHITE)
    for (dx, dy) in [(-16, -8), (-6, -15), (6, -15), (16, -8)]:
        ellipse(300 + dx, 620 + dy, 6, 8, WHITE)

    # ---- left arm waving out
    thick_line(265, 640, 165, 555, 72, INK)
    thick_line(265, 640, 165, 555, 56, WHITE)
    thick_line(205, 592, 180, 568, 58, ORANGE)
    outlined_ellipse(148, 532, 42, 38, ORANGE, 6)  # paw
    for (dx, dy) in [(-24, -26), (0, -34), (24, -26)]:
        ellipse(148 + dx, 532 + dy, 13, 16, ORANGE)
        ellipse(148 + dx, 532 + dy, 13, 16, INK, 0)
    ellipse(148, 540, 17, 13, PINK)

    # ---- right arm reaching to chopsticks
    thick_line(545, 650, 640, 565, 72, INK)
    thick_line(545, 650, 640, 565, 56, WHITE)
    thick_line(600, 600, 628, 575, 58, ORANGE)

    # ---- head inside helmet
    outlined_ellipse(402, 408, 158, 132, ORANGE, 7)
    # big pointy corgi ears, drawn over the head, tips inside the helmet
    for (tip, base1, base2) in [((282, 232), (262, 378), (372, 308)),
                                ((522, 232), (432, 308), (542, 378))]:
        polygon([tip, base1, base2], INK)
        polygon([(tip[0], tip[1] + 22), (base1[0] + 17, base1[1] - 12),
                 (base2[0] - 17, base2[1] - 12)], ORANGE)
        polygon([(tip[0], tip[1] + 66), (base1[0] + 40, base1[1] - 30),
                 (base2[0] - 40, base2[1] - 30)], PINK)
    # white blaze + muzzle
    ellipse(402, 350, 52, 82, CREAM)
    outlined_ellipse(402, 472, 96, 66, CREAM, 5)
    ellipse(402, 408, 158, 132, ORANGE, 0)
    # cheeks
    ellipse(292, 462, 34, 22, PINK, 200)
    ellipse(512, 462, 34, 22, PINK, 200)
    # eyes (big, sparkly, looking at noodles -> pupils right)
    for ex in (332, 472):
        outlined_ellipse(ex, 398, 30, 38, (30, 24, 40), 4)
        circle(ex + 10, 384, 11, WHITE)
        circle(ex - 8, 412, 6, WHITE)
    # happy raised brows
    arc(340, 366, 26, math.pi * 1.2, math.pi * 1.8, 8, INK)
    arc(464, 366, 26, math.pi * 1.2, math.pi * 1.8, 8, INK)
    # nose
    outlined_ellipse(402, 448, 30, 21, (38, 30, 48), 4)
    ellipse(391, 441, 10, 6, (150, 150, 180))
    # open slurping mouth
    outlined_ellipse(402, 502, 42, 34, (120, 30, 44), 5)
    ellipse(402, 520, 28, 17, PINK_D)  # tongue
    ellipse(402, 514, 16, 8, PINK)

    # ---- helmet glass bubble over head
    ring(402, 392, 202, 20, INK)
    ring(402, 392, 202, 12, (196, 226, 248))
    circle(402, 392, 192, (170, 220, 255), 34)
    arc(402, 392, 168, math.pi * 1.05, math.pi * 1.55, 22, WHITE, 150)
    arc(402, 392, 150, math.pi * 1.12, math.pi * 1.42, 10, WHITE, 170)
    # helmet collar + side lamp
    arc(402, 540, 118, math.pi * 0.08, math.pi * 0.92, 34, INK)
    arc(402, 540, 118, math.pi * 0.08, math.pi * 0.92, 23, GREY)
    for bx in (330, 402, 474):
        circle(bx, 652 - abs(bx - 402) // 4, 8, YELLOW)
    circle(596, 330, 20, INK)
    circle(596, 330, 14, YELLOW)
    sparkle(632, 300, 18)

    # ---- floating ramen cup (front right)
    cx, cy = 700, 742
    # cup body trapezoid
    polygon([(cx - 148, cy - 88), (cx + 148, cy - 88), (cx + 108, cy + 128),
             (cx - 108, cy + 128)], INK)
    polygon([(cx - 136, cy - 80), (cx + 136, cy - 80), (cx + 99, cy + 118),
             (cx - 99, cy + 118)], RED)
    polygon([(cx - 136, cy - 80), (cx - 60, cy - 80), (cx - 48, cy + 118),
             (cx - 99, cy + 118)], (255, 110, 110), 110)
    # label band + RAMEN text
    polygon([(cx - 126, cy + 6), (cx + 126, cy + 6), (cx + 116, cy + 74),
             (cx - 116, cy + 74)], WHITE)
    text("RAMEN!", cx - 82, cy + 18, 7, RED_D)
    # cup rim + soup
    outlined_ellipse(cx, cy - 88, 150, 42, (255, 170, 70), 7)
    ellipse(cx, cy - 88, 132, 33, (232, 122, 40))
    # noodle mound
    for (dx, dy, rx, ry) in [(-70, -96, 58, 24), (0, -108, 66, 28), (72, -96, 58, 24),
                             (-35, -118, 52, 22), (40, -118, 52, 22)]:
        ellipse(cx + dx, cy + dy, rx, ry, NOODLE)
    for i in range(7):
        pts = wave(cx - 105 + i * 8, cy - 92 - (i % 3) * 12, cx + 105 - i * 6,
                   cy - 100 - (i % 2) * 14, 9, 5, i * 1.3)
        polyline(pts, 7, (214, 150, 44))
        polyline(pts, 4, NOODLE)
    # narutomaki + egg + greens on top
    circle(cx - 88, cy - 104, 27, INK)
    circle(cx - 88, cy - 104, 23, WHITE)
    arc(cx - 88, cy - 104, 13, 0, math.pi * 1.6, 7, PINK_D)
    ellipse(cx + 92, cy - 102, 34, 25, INK)
    ellipse(cx + 92, cy - 104, 30, 22, WHITE)
    circle(cx + 92, cy - 104, 14, (255, 166, 32))
    for (dx, dy) in [(-20, -122), (18, -128), (58, -112), (-58, -112)]:
        circle(cx + dx, cy + dy, 9, LAND_D)
        circle(cx + dx, cy + dy, 5, LAND)

    # noodles: chopsticks -> cup (hanging bundle, soft waves)
    for i, off in enumerate([-24, -8, 8, 24]):
        pts = wave(745 + off, 628, cx + off * 1.5, cy - 118, 10, 2.5, i * 1.7)
        polyline(pts, 12, (196, 128, 34))
        polyline(pts, 7, NOODLE)
    # noodles: the great slurp, chopsticks -> mouth
    for i, off in enumerate([-14, 0, 14]):
        pts = wave(738, 612 + off, 440, 500 + off // 2, 15, 3, i * 2.1)
        polyline(pts, 14, (196, 128, 34))
        polyline(pts, 8, NOODLE)
    # ---- chopsticks + right paw ON TOP so the grip reads clearly
    polyline([(632, 498), (752, 640)], 18, INK)
    polyline([(632, 498), (752, 640)], 11, BROWN)
    polyline([(664, 486), (784, 620)], 18, INK)
    polyline([(664, 486), (784, 620)], 11, (170, 110, 56))
    outlined_ellipse(640, 532, 42, 38, ORANGE, 6)  # right paw gripping sticks
    for (dx, dy) in [(-24, -26), (0, -33), (24, -24)]:
        ellipse(640 + dx, 532 + dy, 13, 15, INK)
        ellipse(640 + dx, 532 + dy, 10, 12, ORANGE)
    ellipse(640, 542, 17, 13, PINK)
    # one rogue noodle loop around helmet top (comedy)
    pts = wave(300, 218, 520, 204, 15, 3, 0.6)
    polyline(pts, 11, (196, 128, 34))
    polyline(pts, 6, NOODLE)
    circle(528, 206, 15, (196, 128, 34))
    circle(528, 206, 11, (150, 88, 52))  # meatball on helmet

    # ---- zero-gravity floaters: droplets, egg, meatballs, steam bubbles
    for (x, y, r) in [(585, 430, 15), (620, 470, 10), (905, 560, 17), (865, 640, 11),
                      (150, 730, 14), (105, 660, 10), (790, 420, 12), (480, 120, 11)]:
        circle(x, y, r, INK)
        circle(x, y, r - 3, (150, 215, 255))
        circle(x - r // 3, y - r // 3, max(3, r // 3), WHITE)
    # floating half egg
    ellipse(128, 838, 36, 28, INK)
    ellipse(128, 836, 32, 25, WHITE)
    circle(128, 836, 15, (255, 166, 32))
    # floating meatballs with motion arcs
    for (x, y) in [(180, 350), (915, 745)]:
        arc(x, y, 44, math.pi * 0.7, math.pi * 1.5, 6, WHITE, 160)
        circle(x, y, 24, INK)
        circle(x, y, 20, (150, 88, 52))
        circle(x - 7, y - 7, 6, (196, 138, 92))
    # steam curls in bubbles above cup
    for (x, y) in [(575, 600), (838, 585)]:
        pts = wave(x, y + 30, x, y - 30, 11, 2, x)
        polyline(pts, 8, WHITE, 165)
    sparkle(905, 300, 15)
    sparkle(95, 520, 13)
    sparkle(650, 905, 14)


def write_png(path):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += px[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    draw()
    if len(sys.argv) > 1:
        out = sys.argv[1]
    else:
        out = "/output/entry.png"
        try:
            os.makedirs("/output", exist_ok=True)
        except OSError:
            out = "entry.png"
    size = write_png(out)
    print("wrote %s (%d bytes, %dx%d)" % (out, size, W, H))


if __name__ == "__main__":
    main()
