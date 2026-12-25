#!/usr/bin/env python3
"""One Image: Grandpa Napping Through His Own Birthday Surprise.

Stdlib-only rasterizer (no PIL): draws a 1024x1024 scene and writes a PNG.
Angle: a big golden dream bubble above the sleeping grandpa shows him awake,
blowing out his birthday candles while his family cheers -- while the real
family freezes around the untouched, still-lit cake below.
Deterministic: no randomness, two runs are byte-identical.
Output: /output/entry.png by default; override with argv[1] or $OUTPUT_PATH.
"""
import math
import os
import struct
import sys
import zlib

W = H = 1024
buf = bytearray(W * H * 3)


def C(hexs):
    return (int(hexs[1:3], 16), int(hexs[3:5], 16), int(hexs[5:7], 16))


# ---------- palette ----------
WALL_TOP = C("#143d47")
WALL_BOT = C("#1f5f68")
FLOOR = C("#6e4433")
FLOOR_D = C("#5d382a")
RUG = C("#8c3b46")
RUG_IN = C("#a04a55")
CREAM = C("#fff3d6")
CREAM_D = C("#ffe7b8")
WHITE = C("#ffffff")
INK = C("#263238")
GOLD = C("#f4b942")
CORAL = C("#ef6351")
TEAL = C("#2a9d8f")
PURPLE = C("#7b5ea7")
PINK = C("#f28bb4")
GREEN = C("#57a773")
BLUE = C("#3a7ca5")
MUSTARD = C("#e9b44c")
CHAIR = C("#9e2b3a")
CHAIR_L = C("#b83a4a")
CHAIR_D = C("#7e2130")
SKIN1 = C("#f2c49b")
SKIN2 = C("#c68642")
SKIN3 = C("#8d5524")
SKIN4 = C("#ffdbac")
HAIR_D = C("#3a2a20")
HAIR_B = C("#14100e")
HAIR_R = C("#a34a24")
GREY = C("#f4f4f4")
GREY_D = C("#cfd8dc")
FLAME = C("#ff9f1c")
FLAME_IN = C("#ffe66d")


# ---------- primitives ----------
def px(x, y, col, alpha=1.0):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        if alpha >= 1.0:
            buf[i], buf[i + 1], buf[i + 2] = col
        else:
            buf[i] = int(buf[i] * (1 - alpha) + col[0] * alpha)
            buf[i + 1] = int(buf[i + 1] * (1 - alpha) + col[1] * alpha)
            buf[i + 2] = int(buf[i + 2] * (1 - alpha) + col[2] * alpha)


def rect(x0, y0, x1, y1, col, alpha=1.0):
    x0, x1 = max(0, int(x0)), min(W - 1, int(x1))
    y0, y1 = max(0, int(y0)), min(H - 1, int(y1))
    if x1 < x0 or y1 < y0:
        return
    if alpha >= 1.0:
        row = bytes(col) * (x1 - x0 + 1)
        for y in range(y0, y1 + 1):
            i = (y * W + x0) * 3
            buf[i:i + len(row)] = row
    else:
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                px(x, y, col, alpha)


def ellipse(cx, cy, rx, ry, col, alpha=1.0):
    for y in range(int(cy - ry), int(cy + ry) + 1):
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        rect(cx - dx, y, cx + dx, y, col, alpha)


def circle(cx, cy, r, col, alpha=1.0):
    ellipse(cx, cy, r, r, col, alpha)


def rrect(x0, y0, x1, y1, r, col, alpha=1.0):
    rect(x0 + r, y0, x1 - r, y1, col, alpha)
    rect(x0, y0 + r, x1, y1 - r, col, alpha)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                   (x0 + r, y1 - r), (x1 - r, y1 - r)):
        circle(cx, cy, r, col, alpha)


def poly(points, col, alpha=1.0):
    ys = [p[1] for p in points]
    n = len(points)
    for y in range(int(min(ys)), int(max(ys)) + 1):
        nodes = []
        for i in range(n):
            x1, y1 = points[i]
            x2, y2 = points[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            rect(nodes[i], y, nodes[i + 1], y, col, alpha)


def line(x1, y1, x2, y2, width, col, alpha=1.0):
    r = width / 2
    for y in range(int(min(y1, y2) - r - 1), int(max(y1, y2) + r + 2)):
        for x in range(int(min(x1, x2) - r - 1), int(max(x1, x2) + r + 2)):
            dx, dy = x2 - x1, y2 - y1
            L2 = dx * dx + dy * dy
            t = 0 if L2 == 0 else max(0, min(1, ((x - x1) * dx + (y - y1) * dy) / L2))
            if (x - (x1 + t * dx)) ** 2 + (y - (y1 + t * dy)) ** 2 <= r * r:
                px(x, y, col, alpha)


def polyline(points, width, col, alpha=1.0):
    for a, b in zip(points, points[1:]):
        line(a[0], a[1], b[0], b[1], width, col, alpha)


def arc(cx, cy, r, a0, a1, width, col, alpha=1.0):
    steps = max(8, int(abs(a1 - a0) * r / 4))
    pts = [(cx + r * math.cos(a0 + (a1 - a0) * i / steps),
            cy + r * math.sin(a0 + (a1 - a0) * i / steps)) for i in range(steps + 1)]
    polyline(pts, width, col, alpha)


def ring(cx, cy, r, width, col, alpha=1.0):
    arc(cx, cy, r, 0, 2 * math.pi, width, col, alpha)


def star(cx, cy, r, col, alpha=1.0):
    pts = []
    for i in range(8):
        ang = i * math.pi / 4 - math.pi / 2
        rad = r if i % 2 == 0 else r * 0.32
        pts.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
    poly(pts, col, alpha)


def flame(cx, cy, s, lean=0.0):
    """Teardrop candle flame; lean shifts the tip sideways (being blown)."""
    poly([(cx - 9 * s, cy), (cx + 9 * s, cy),
          (cx + lean * s, cy - 34 * s)], FLAME)
    ellipse(cx + lean * 0.35 * s, cy - 9 * s, 8 * s, 13 * s, FLAME)
    ellipse(cx + lean * 0.45 * s, cy - 7 * s, 4 * s, 7 * s, FLAME_IN)


def candle(cx, top, hgt, col, s=1.0, lean=0.0):
    rect(cx - 6 * s, top, cx + 6 * s, top + hgt, col)
    rect(cx - 6 * s, top + hgt * 0.35, cx + 6 * s, top + hgt * 0.55, WHITE)
    flame(cx, top - 2, s, lean)


def balloon(cx, cy, rx, ry, col):
    ellipse(cx, cy, rx, ry, col)
    ellipse(cx - rx * 0.35, cy - ry * 0.35, rx * 0.28, ry * 0.2, WHITE, 0.55)
    poly([(cx - 8, cy + ry - 2), (cx + 8, cy + ry - 2), (cx, cy + ry + 14)], col)


def party_hat(cx, cy, w, hgt, col, tilt=0.0):
    tip = (cx + tilt, cy - hgt)
    poly([(cx - w, cy), (cx + w, cy), tip], col)
    # stripes
    for t in (0.35, 0.65):
        y = cy - hgt * t
        half = w * (1 - t)
        xc = cx + tilt * t
        line(xc - half, y, xc + half, y - tilt * 0.12, 7, WHITE, 0.85)
    circle(tip[0], tip[1], 11, GOLD)


def zzz(cx, cy, s, col):
    polyline([(cx - s, cy - s), (cx + s, cy - s), (cx - s, cy + s),
              (cx + s, cy + s)], max(5, s * 0.42), col)


def face_eyes_open(cx, cy, gap, r=5):
    circle(cx - gap, cy, r, INK)
    circle(cx + gap, cy, r, INK)
    circle(cx - gap + 2, cy - 2, r * 0.35, WHITE)
    circle(cx + gap + 2, cy - 2, r * 0.35, WHITE)


def cheeks(cx, cy, gap, r=11):
    circle(cx - gap, cy, r, PINK, 0.55)
    circle(cx + gap, cy, r, PINK, 0.55)


def person(x, head_y, r, skin, hair, shirt, pants, hair_style="cap",
           mouth="smile", brow_raise=0, legs=True):
    """Standing figure; returns dict of anchors. Arms drawn by caller."""
    neck = head_y + r
    hip = neck + r * 2.1
    foot = hip + r * 2.3
    if legs:
        line(x - r * 0.32, hip, x - r * 0.42, foot, r * 0.52, pants)
        line(x + r * 0.32, hip, x + r * 0.42, foot, r * 0.52, pants)
        ellipse(x - r * 0.48, foot + 4, r * 0.42, r * 0.2, INK)
        ellipse(x + r * 0.48, foot + 4, r * 0.42, r * 0.2, INK)
    # torso (bust figures extend further down, into the cloud)
    tbot = hip + r * (0.3 if legs else 1.0)
    poly([(x - r * 0.95, neck + r * 0.25), (x + r * 0.95, neck + r * 0.25),
          (x + r * 0.78, tbot), (x - r * 0.78, tbot)], shirt)
    ellipse(x, neck + r * 0.3, r * 0.95, r * 0.42, shirt)
    # head + hair
    if hair_style == "long":
        rrect(x - r * 1.05, head_y - r * 0.9, x + r * 1.05, head_y + r * 1.5, r * 0.7, hair)
    circle(x, head_y, r, skin)
    if hair_style == "cap":
        ellipse(x, head_y - r * 0.42, r * 1.02, r * 0.72, hair)
        ellipse(x, head_y - r * 0.05, r * 0.92, r * 0.62, skin)
    elif hair_style == "bun":
        circle(x, head_y - r * 1.05, r * 0.42, hair)
        ellipse(x, head_y - r * 0.45, r * 1.02, r * 0.7, hair)
        ellipse(x, head_y - r * 0.02, r * 0.92, r * 0.62, skin)
    elif hair_style == "long":
        ellipse(x, head_y - r * 0.48, r * 1.05, r * 0.72, hair)
        ellipse(x, head_y - r * 0.02, r * 0.9, r * 0.64, skin)
    elif hair_style == "curly":
        for dx, dy in ((-0.7, -0.55), (-0.25, -0.85), (0.25, -0.85), (0.7, -0.55),
                       (-0.95, -0.1), (0.95, -0.1)):
            circle(x + dx * r, head_y + dy * r, r * 0.45, hair)
        ellipse(x, head_y + r * 0.08, r * 0.88, r * 0.72, skin)
    face_eyes_open(x, head_y + r * 0.08, r * 0.36, max(4, r * 0.1))
    # brows
    by = head_y - r * 0.22 - brow_raise
    arc(x - r * 0.36, by + r * 0.12, r * 0.2, math.pi * 1.15, math.pi * 1.85, 4, HAIR_D)
    arc(x + r * 0.36, by + r * 0.12, r * 0.2, math.pi * 1.15, math.pi * 1.85, 4, HAIR_D)
    ellipse(x, head_y + r * 0.34, r * 0.13, r * 0.18, skin)  # nose base
    if mouth == "smile":
        arc(x, head_y + r * 0.42, r * 0.34, math.pi * 0.15, math.pi * 0.85, 5, C("#8a3b2e"))
    elif mouth == "cheer":
        ellipse(x, head_y + r * 0.52, r * 0.3, r * 0.36, C("#7c2d24"))
        ellipse(x, head_y + r * 0.66, r * 0.2, r * 0.16, PINK)
    elif mouth == "o":
        circle(x, head_y + r * 0.55, r * 0.17, C("#7c2d24"))
    elif mouth == "half":  # half-shout, frozen
        ellipse(x, head_y + r * 0.56, r * 0.22, r * 0.3, C("#7c2d24"))
        rect(x - r * 0.18, head_y + r * 0.34, x + r * 0.18, head_y + r * 0.46, WHITE)
    cheeks(x, head_y + r * 0.42, r * 0.62, r * 0.22)
    return {"x": x, "head": (x, head_y), "r": r, "neck": neck, "hip": hip,
            "shoulder_l": (x - r * 0.9, neck + r * 0.45),
            "shoulder_r": (x + r * 0.9, neck + r * 0.45), "foot": foot}


def arm(points, sleeve, skin, width=26):
    polyline(points, width, sleeve)
    circle(points[-1][0], points[-1][1], width * 0.52, skin)


def cake(cx, top, w, tiers=2, lean=0.0, lit=True):
    """Layer cake with candles; top = y of top surface."""
    tier_h = w * 0.30
    cols = [PINK, C("#8a5a3b"), CORAL]
    y = top
    for i in range(tiers):
        tw = w * (1 - i * 0.24)
        rrect(cx - tw / 2, y, cx + tw / 2, y + tier_h, 12, cols[i % 3])
        # icing drips on the top edge of each tier
        for k in range(7):
            dx = -tw / 2 + tw * (k + 0.5) / 7
            circle(cx + dx, y + 6, tw * 0.045, WHITE)
        y += tier_h
    ellipse(cx, y + 6, w * 0.52, 12, GREY_D)  # plate
    ellipse(cx, y + 2, w * 0.52, 10, WHITE)
    top_w = w * (1 - (tiers - 1) * 0.24)
    n = 5
    for i in range(n):
        cx_c = cx - top_w * 0.36 + top_w * 0.72 * i / (n - 1)
        candle(cx_c, top - w * 0.16, w * 0.16,
               [CORAL, TEAL, GOLD, PURPLE, PINK][i], s=w / 190, lean=lean)
    return y


# ---------- scene ----------
def draw():
    # wall gradient
    for y in range(0, 800):
        t = y / 800
        col = tuple(int(WALL_TOP[i] * (1 - t) + WALL_BOT[i] * t) for i in range(3))
        rect(0, y, W - 1, y, col)
    # floor
    rect(0, 800, W - 1, H - 1, FLOOR)
    for i in range(6):
        rect(0, 800 + i * 38, W - 1, 802 + i * 38, FLOOR_D)
    rect(0, 792, W - 1, 800, C("#12333c"))
    # rug
    ellipse(512, 948, 470, 66, RUG)
    ellipse(512, 948, 400, 50, RUG_IN)
    ellipse(512, 948, 320, 36, RUG)

    # bunting across the top (real room, behind the dream bubble)
    bunt_cols = [CORAL, GOLD, TEAL, PINK, PURPLE]
    for strand, (y0, sag) in enumerate(((6, 74), (2, 52))):
        pts = [(x, y0 + sag * math.sin(math.pi * x / W)) for x in range(0, W + 1, 32)]
        polyline(pts, 4, C("#0e2c34"))
        for i in range(13):
            x = 28 + i * 80 + strand * 40
            if x > 1000:
                continue
            y = y0 + sag * math.sin(math.pi * x / W)
            poly([(x - 26, y), (x + 26, y), (x, y + 52)],
                 bunt_cols[(i + strand * 2) % 5])

    # real balloons at the edges
    for cx, cy, col in ((66, 430, CORAL), (128, 500, GOLD), (958, 430, TEAL),
                        (896, 505, PINK)):
        polyline([(cx, cy + 78), (cx + 14, cy + 150), (cx - 8, cy + 220)], 3, GREY_D)
        balloon(cx, cy, 46, 58, col)

    # ===== dream bubble (golden cloud) =====
    puffs = [(250, 250, 105), (370, 185, 125), (512, 160, 140), (655, 185, 125),
             (775, 250, 105), (700, 320, 100), (512, 345, 115), (325, 320, 100),
             (512, 255, 150)]
    for cx, cy, r in puffs:  # glow
        circle(cx, cy, r + 22, GOLD, 0.10)
    for cx, cy, r in puffs:  # white border
        circle(cx, cy, r + 10, WHITE)
    for cx, cy, r in puffs:  # cream fill
        circle(cx, cy, r, CREAM)
    ellipse(512, 255, 330, 165, CREAM)

    # confetti + sparkles inside the dream
    conf = [(230, 170, CORAL), (300, 120, TEAL), (470, 95, PINK), (620, 105, CORAL),
            (740, 150, TEAL), (800, 300, GOLD), (205, 320, GOLD), (420, 130, PURPLE),
            (565, 140, TEAL), (680, 300, PINK), (350, 345, CORAL)]
    for cx, cy, col in conf:
        rect(cx - 9, cy - 4, cx + 9, cy + 4, col)
    for cx, cy in ((265, 225), (760, 215), (520, 90), (660, 130)):
        star(cx, cy, 17, GOLD)

    # --- inside the dream: cheering kid (left) ---
    kid = person(238, 268, 40, SKIN2, HAIR_B, GREEN, BLUE,
                 hair_style="curly", mouth="cheer", legs=False)
    arm([kid["shoulder_l"], (185, 320), (168, 262)], GREEN, SKIN2, 22)
    arm([kid["shoulder_r"], (292, 318), (308, 258)], GREEN, SKIN2, 22)
    party_hat(238, 232, 30, 58, TEAL, tilt=-8)

    # --- inside the dream: grandpa AWAKE, blowing the candles ---
    gx, gy, gr = 392, 238, 58
    # body
    poly([(gx - 62, gy + 52), (gx + 62, gy + 52), (gx + 52, gy + 168),
          (gx - 52, gy + 168)], BLUE)
    ellipse(gx, gy + 56, 62, 26, BLUE)
    arm([(gx - 55, gy + 80), (gx - 88, gy + 140)], BLUE, SKIN1, 26)
    arm([(gx + 55, gy + 80), (gx + 92, gy + 128)], BLUE, SKIN1, 26)
    # head: white side hair, bald top
    circle(gx - gr - 4, gy + 6, 26, GREY)
    circle(gx + gr + 4, gy + 6, 26, GREY)
    circle(gx, gy, gr, SKIN1)
    ellipse(gx, gy - gr - 2, 30, 14, GREY)  # thin top tuft
    # puffed cheeks (blowing!)
    circle(gx - 34, gy + 26, 24, SKIN1)
    circle(gx + 34, gy + 26, 24, SKIN1)
    cheeks(gx, gy + 30, 40, 13)
    # squeezed-shut happy eyes + brows
    arc(gx - 24, gy - 2, 13, math.pi * 1.1, math.pi * 1.9, 6, INK)
    arc(gx + 24, gy - 2, 13, math.pi * 1.1, math.pi * 1.9, 6, INK)
    ring(gx - 24, gy - 4, 21, 5, INK)
    ring(gx + 24, gy - 4, 21, 5, INK)
    line(gx - 3, gy - 8, gx + 3, gy - 8, 5, INK)
    ellipse(gx, gy + 18, 10, 13, C("#e0aa7e"))  # nose
    # white moustache + pursed lips aimed at the cake
    ellipse(gx - 18, gy + 40, 22, 10, GREY)
    ellipse(gx + 18, gy + 40, 22, 10, GREY)
    circle(gx + 6, gy + 46, 9, C("#b85c4a"))
    circle(gx + 6, gy + 46, 4, C("#7c2d24"))
    party_hat(gx - 18, gy - gr + 6, 34, 66, CORAL, tilt=14)

    # wind from his lips to the flames
    for dy, ln in ((-30, 120), (-44, 140), (-58, 115)):
        pts = [(gx + 20 + i * ln / 6,
                gy + 46 + dy * i / 6 + 6 * math.sin(i * 1.4))
               for i in range(7)]
        polyline(pts, 6, C("#7fc8d8"), 0.9)

    # dream cake, flames leaning away from the blow
    cake(585, 272, 185, tiers=2, lean=16)
    rect(520, 384, 650, 396, C("#a9744f"))  # little table
    rect(576, 396, 594, 420, C("#8a5a3b"))

    # --- inside the dream: cheering woman + man (right) ---
    wom = person(742, 252, 44, SKIN4, HAIR_R, CORAL, PURPLE,
                 hair_style="bun", mouth="cheer", legs=False)
    arm([wom["shoulder_l"], (688, 300), (672, 238)], CORAL, SKIN4, 24)
    arm([wom["shoulder_r"], (798, 300), (816, 240)], CORAL, SKIN4, 24)
    party_hat(742, 212, 32, 60, GOLD, tilt=10)
    man = person(828, 300, 38, SKIN3, HAIR_B, TEAL, C("#37474f"),
                 hair_style="cap", mouth="cheer", legs=False)
    arm([man["shoulder_l"], (780, 348), (766, 292)], TEAL, SKIN3, 22)
    arm([man["shoulder_r"], (878, 348), (892, 290)], TEAL, SKIN3, 22)
    party_hat(828, 266, 28, 52, PURPLE, tilt=-10)

    # front cloud layer: dream figures emerge waist-up, no dangling legs
    for cx, cy, r in ((260, 402, 66), (375, 402, 66), (490, 402, 66),
                      (605, 402, 66), (720, 402, 66), (825, 395, 58)):
        circle(cx, cy + 8, r + 8, WHITE)
    for cx, cy, r in ((260, 402, 66), (375, 402, 66), (490, 402, 66),
                      (605, 402, 66), (720, 402, 66), (825, 395, 58)):
        circle(cx, cy, r, CREAM)

    # dream-bubble chain down to the sleeping head
    for cx, cy, r in ((628, 452, 34), (592, 508, 24), (562, 552, 16)):
        circle(cx, cy, r + 7, WHITE)
        circle(cx, cy, r, CREAM)

    # ===== real room: frozen family =====
    # shadows
    for cx in (168, 318, 512, 838):
        ellipse(cx, 952, 95, 18, C("#000000"), 0.22)

    # left: woman, finger to lips ("ssst"), other hand raised mid-cheer
    lw = person(168, 618, 52, SKIN4, HAIR_D, PURPLE, C("#37474f"),
                hair_style="bun", mouth="o", brow_raise=8)
    arm([lw["shoulder_r"], (238, 700), (196, 668)], PURPLE, SKIN4, 30)
    line(192, 670, 171, 643, 13, SKIN4)  # finger up to her lips
    arm([lw["shoulder_l"], (92, 690), (66, 612)], PURPLE, SKIN4, 30)
    party_hat(168, 572, 38, 72, TEAL, tilt=-12)

    # left-mid: kid on tiptoe holding a balloon, mouth half-shout
    kid2 = person(318, 668, 42, SKIN2, HAIR_B, MUSTARD, TEAL,
                  hair_style="curly", mouth="half", brow_raise=7)
    arm([kid2["shoulder_l"], (262, 730), (246, 664)], MUSTARD, SKIN2, 24)
    arm([kid2["shoulder_r"], (374, 726), (398, 676)], MUSTARD, SKIN2, 24)
    polyline([(246, 664), (232, 600), (244, 548)], 3, GREY_D)
    balloon(244, 492, 40, 50, CORAL)
    party_hat(318, 632, 32, 60, PINK, tilt=12)

    # right: man holding the REAL cake, candles still lit, frozen mid-step
    rm = person(838, 612, 54, SKIN3, HAIR_B, TEAL, C("#4e342e"),
                hair_style="cap", mouth="half", brow_raise=8)
    party_hat(838, 564, 40, 74, GOLD, tilt=12)
    # cake held out toward grandpa (drawn before his arms so hands grip it)
    for cx, cy in ((728, 722), (838, 694), (948, 722)):
        circle(cx, cy, 62, GOLD, 0.14)  # candle glow
    cake(838, 745, 225, tiers=2, lean=0)
    arm([rm["shoulder_l"], (722, 782), (740, 866)], TEAL, SKIN3, 30)
    arm([rm["shoulder_r"], (954, 782), (936, 866)], TEAL, SKIN3, 30)

    # ===== grandpa asleep in his armchair (centre) =====
    # chair back + arms
    rrect(372, 548, 652, 952, 70, CHAIR_D)
    rrect(392, 568, 632, 932, 56, CHAIR)
    ellipse(512, 700, 108, 128, CHAIR_L)
    rrect(348, 742, 446, 952, 44, CHAIR)
    rrect(578, 742, 676, 952, 44, CHAIR)
    ellipse(397, 752, 50, 30, CHAIR_L)
    ellipse(627, 752, 50, 30, CHAIR_L)

    hx, hy, hr = 512, 636, 78
    # body under a blanket
    poly([(hx - 84, hy + 70), (hx + 84, hy + 70), (hx + 96, hy + 210),
          (hx - 96, hy + 210)], BLUE)
    ellipse(hx, hy + 74, 84, 34, BLUE)
    # blanket over the lap
    poly([(hx - 98, hy + 150), (hx + 98, hy + 150), (hx + 104, hy + 300),
          (hx - 104, hy + 300)], MUSTARD)
    for i, col in enumerate((CORAL, TEAL, CORAL)):
        y = hy + 196 + i * 42
        poly([(hx - 100 + i * 2, y), (hx + 100 - i * 2, y),
              (hx + 101 - i * 2, y + 20), (hx - 101 + i * 2, y + 20)], col)
    ellipse(hx, hy + 150, 98, 18, MUSTARD)  # soft blanket top edge
    line(hx - 82, hy + 92, hx - 44, hy + 164, 34, BLUE)  # sleeves
    line(hx + 82, hy + 92, hx + 44, hy + 164, 34, BLUE)
    # hands resting on the blanket
    circle(hx - 42, hy + 168, 21, SKIN1)
    circle(hx + 42, hy + 168, 21, SKIN1)
    # slippers poking out
    ellipse(hx - 58, hy + 312, 40, 20, CORAL)
    ellipse(hx + 58, hy + 312, 40, 20, CORAL)

    # head, tilted in sleep
    circle(hx - hr - 6, hy + 10, 34, GREY)   # white side hair
    circle(hx + hr + 6, hy + 10, 34, GREY)
    circle(hx, hy, hr, SKIN1)
    ellipse(hx, hy - hr - 4, 38, 17, GREY)   # top tuft
    cheeks(hx, hy + 38, 52, 16)
    # closed, contented eyes (curved down) + glasses askew
    arc(hx - 32, hy - 6, 16, math.pi * 0.1, math.pi * 0.9, 7, INK)
    arc(hx + 32, hy - 14, 16, math.pi * 0.1, math.pi * 0.9, 7, INK)
    ring(hx - 32, hy - 2, 27, 6, INK)
    ring(hx + 32, hy - 10, 27, 6, INK)
    line(hx - 5, hy - 10, hx + 5, hy - 14, 6, INK)
    # white brows
    arc(hx - 32, hy - 34, 20, math.pi * 1.15, math.pi * 1.85, 9, GREY)
    arc(hx + 32, hy - 42, 20, math.pi * 1.15, math.pi * 1.85, 9, GREY)
    ellipse(hx, hy + 24, 13, 17, C("#e0aa7e"))  # nose
    # moustache + peaceful smile
    ellipse(hx - 24, hy + 52, 29, 13, GREY)
    ellipse(hx + 24, hy + 52, 29, 13, GREY)
    arc(hx, hy + 56, 20, math.pi * 0.2, math.pi * 0.8, 6, C("#8a3b2e"))
    # party hat slipped sideways
    party_hat(hx - 44, hy - hr + 16, 42, 82, PURPLE, tilt=-34)

    # Zzz drifting up on the other side
    zzz(380, 556, 16, C("#8fd0e2"))
    zzz(330, 502, 24, C("#8fd0e2"))
    zzz(250, 442, 34, C("#a8dcee"))


def write_png(path):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += buf[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    parent = os.path.dirname(os.path.abspath(path))
    os.makedirs(parent, exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)


def main():
    out = (sys.argv[1] if len(sys.argv) > 1
           else os.environ.get("OUTPUT_PATH", "/output/entry.png"))
    draw()
    write_png(out)


if __name__ == "__main__":
    main()
