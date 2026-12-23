#!/usr/bin/env python3
"""The Cat Clearly Did Not Knock Over That Mug.

One square picture, drawn by a pure-stdlib supersampled rasterizer.
Storytelling at a glance: a prim house cat sits bolt upright beside a
freshly tipped mug, eyes darting away, while a trail of wet coffee
pawprints leads straight from the spill to its own front paws.
"""
import math
import os
import struct
import zlib

S = 2
W = H = 1024
CW, CH = W * S, H * S
buf = bytearray(CW * CH * 3)


def blend(x, y, color, a=1.0):
    if 0 <= x < CW and 0 <= y < CH:
        i = (y * CW + x) * 3
        if a >= 1.0:
            buf[i:i + 3] = bytes(color)
        else:
            for k in range(3):
                buf[i + k] = int(buf[i + k] * (1 - a) + color[k] * a)


def rect(x0, y0, x1, y1, color, a=1.0):
    for y in range(int(y0 * S), int(y1 * S)):
        for x in range(int(x0 * S), int(x1 * S)):
            blend(x, y, color, a)


def ellipse(cx, cy, rx, ry, color, a=1.0, rot=0.0):
    cr, sr = math.cos(rot), math.sin(rot)
    ext = max(rx, ry) + 2
    for y in range(int((cy - ext) * S), int((cy + ext) * S)):
        fy = y / S - cy
        for x in range(int((cx - ext) * S), int((cx + ext) * S)):
            fx = x / S - cx
            u = (fx * cr + fy * sr) / rx
            v = (-fx * sr + fy * cr) / ry
            if u * u + v * v <= 1.0:
                blend(x, y, color, a)


def poly(points, color, a=1.0):
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    n = len(points)
    for y in range(int(min(ys) * S), int(max(ys) * S)):
        py = y / S
        for x in range(int(min(xs) * S), int(max(xs) * S)):
            px = x / S
            inside = False
            j = n - 1
            for i in range(n):
                xi, yi = points[i]
                xj, yj = points[j]
                if (yi > py) != (yj > py) and px < (xj - xi) * (py - yi) / (yj - yi) + xi:
                    inside = not inside
                j = i
            if inside:
                blend(x, y, color, a)


def line(x0, y0, x1, y1, width, color, a=1.0):
    steps = max(2, int(math.hypot(x1 - x0, y1 - y0) * 2))
    for i in range(steps + 1):
        t = i / steps
        ellipse(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t,
                width / 2, width / 2, color, a)


def curve(points, width, color, a=1.0):
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        line(x0, y0, x1, y1, width, color, a)


# palette
WALL = (250, 231, 199)
WALL_SH = (240, 214, 175)
COUNTER = (176, 116, 72)
COUNTER_D = (146, 90, 52)
FUR = (244, 150, 66)       # ginger tabby
FUR_D = (214, 112, 40)
CREAM = (255, 240, 218)
PINK = (248, 168, 168)
COFFEE = (92, 52, 30)
COFFEE_L = (130, 82, 48)
MUG = (62, 128, 160)
MUG_D = (42, 96, 124)
INK = (52, 38, 30)
WHITE = (255, 252, 246)


def background():
    rect(0, 0, W, 700, WALL)
    # window light panel, left
    rect(70, 80, 360, 470, (255, 246, 220))
    rect(70, 80, 360, 470, WALL_SH, 0.0)
    for x in (70, 208, 348):
        rect(x, 80, x + 12, 470, (214, 178, 132))
    rect(70, 268, 360, 280, (214, 178, 132))
    rect(70, 458, 360, 470, (214, 178, 132))
    # crooked picture frame on the wall (collateral damage)
    poly([(760, 120), (950, 150), (935, 300), (748, 272)], (150, 104, 62))
    poly([(778, 140), (930, 165), (918, 282), (768, 256)], (196, 222, 228))
    ellipse(850, 205, 42, 34, (250, 205, 90))
    poly([(778, 256), (845, 205), (895, 238), (918, 282), (768, 256)], (140, 180, 130))
    # counter
    rect(0, 700, W, H, COUNTER)
    rect(0, 700, W, 724, COUNTER_D)
    for i, y in enumerate(range(770, 1024, 62)):
        rect(0, y, W, y + 5, COUNTER_D, 0.45)
    # soft shadows
    ellipse(640, 905, 265, 42, (120, 70, 40), 0.35)
    ellipse(265, 872, 215, 36, (120, 70, 40), 0.35)


def spill_and_mug():
    # coffee puddle: big blob + satellite splashes, steaming
    ellipse(330, 862, 235, 52, COFFEE)
    ellipse(255, 845, 150, 40, COFFEE_L, 0.8)
    ellipse(520, 888, 90, 24, COFFEE)
    ellipse(140, 895, 62, 18, COFFEE)
    for cx, cy, r in ((95, 838, 13), (575, 845, 11), (470, 925, 14),
                      (180, 935, 10), (610, 905, 8)):
        ellipse(cx, cy, r, r * 0.55, COFFEE)
    # steam curls rising off the spill
    for bx in (240, 330, 420):
        pts = [(bx + 22 * math.sin(t / 38.0), 800 - t) for t in range(0, 105, 12)]
        curve(pts, 7, WHITE, 0.35)
    # tipped mug lying on its side, mouth facing right toward the cat
    poly([(120, 742), (330, 712), (352, 838), (140, 862)], MUG)
    poly([(120, 742), (330, 712), (338, 760), (128, 788)], MUG_D, 0.55)
    ellipse(338, 775, 30, 64, MUG_D)          # open mouth rim
    ellipse(338, 775, 20, 50, (58, 34, 22))   # coffee still inside
    ellipse(126, 802, 20, 60, MUG_D)          # base
    # handle flopped on top
    curve([(190, 730), (215, 668), (285, 660), (318, 712)], 26, MUG)
    curve([(190, 730), (215, 668), (285, 660), (318, 712)], 12, WALL)
    # a white stripe + heart on the mug body
    poly([(205, 728), (238, 724), (248, 850), (216, 854)], WHITE, 0.9)
    ellipse(282, 782, 17, 15, (232, 92, 92))
    ellipse(306, 782, 17, 15, (232, 92, 92))
    poly([(267, 788), (321, 788), (294, 828)], (232, 92, 92))
    # last drip falling from the rim
    ellipse(368, 845, 9, 15, COFFEE)
    # wet pawprint trail: from the puddle straight to the cat
    prints = [(430, 945, -0.4), (500, 972, 0.3), (565, 942, -0.3)]
    for cx, cy, rot in prints:
        ellipse(cx, cy, 20, 15, COFFEE, 0.9, rot)
        for dx, dy in ((-20, -16), (-7, -22), (7, -22), (20, -16)):
            ellipse(cx + dx, cy + dy, 7, 9, COFFEE, 0.9, rot)


def cat():
    cx = 680
    # tail curled primly around the front, striped tip
    curve([(845, 845), (905, 885), (880, 935), (760, 950), (640, 945)],
          46, FUR)
    curve([(700, 947), (640, 945)], 46, FUR_D)
    curve([(760, 950), (725, 949)], 46, CREAM)
    # body: sitting bolt upright, chest out
    ellipse(cx, 745, 185, 205, FUR)
    ellipse(cx, 790, 118, 150, CREAM)          # belly/chest
    # haunches
    ellipse(cx - 168, 855, 78, 92, FUR)
    ellipse(cx + 168, 855, 78, 92, FUR)
    # front legs straight down, paws together like a choirboy
    rect(cx - 72, 760, cx - 18, 925, FUR)
    rect(cx + 18, 760, cx + 72, 925, FUR)
    ellipse(cx - 45, 928, 46, 24, CREAM)
    ellipse(cx + 45, 928, 46, 24, CREAM)
    for dx in (-58, -45, -32, 32, 45, 58):     # toe lines
        line(cx + dx, 916, cx + dx, 938, 4, FUR_D, 0.7)
    # one paw is still wet with coffee
    ellipse(cx - 45, 932, 34, 16, COFFEE, 0.75)
    # body stripes
    for sx, sy, rot in ((-150, 680, 0.5), (-165, 750, 0.3), (150, 680, -0.5),
                        (165, 750, -0.3)):
        ellipse(cx + sx, sy, 42, 13, FUR_D, 0.8, rot)
    # ears
    poly([(cx - 168, 430), (cx - 150, 268), (cx - 42, 368)], FUR)
    poly([(cx + 168, 430), (cx + 150, 268), (cx + 42, 368)], FUR)
    poly([(cx - 140, 408), (cx - 132, 312), (cx - 66, 374)], PINK)
    poly([(cx + 140, 408), (cx + 132, 312), (cx + 66, 374)], PINK)
    # head
    ellipse(cx, 468, 198, 172, FUR)
    ellipse(cx, 540, 128, 92, CREAM)           # muzzle
    # forehead stripes
    for dx in (-62, 0, 62):
        ellipse(cx + dx, 338, 13, 42, FUR_D, 0.85)
    for sx, rot in ((-168, 0.6), (168, -0.6)):
        ellipse(cx + sx, 500, 40, 12, FUR_D, 0.8, rot)
    # raised innocent eyebrows
    curve([(cx - 128, 402), (cx - 88, 386), (cx - 46, 390)], 10, FUR_D)
    curve([(cx + 46, 390), (cx + 88, 386), (cx + 128, 402)], 10, FUR_D)
    # huge eyes darting away from the mug (to the viewer's right)
    for ex in (cx - 86, cx + 86):
        ellipse(ex, 468, 47, 56, WHITE)
        ellipse(ex + 20, 462, 24, 32, (86, 150, 84))   # iris, looking away
        ellipse(ex + 24, 462, 11, 22, INK)
        ellipse(ex + 15, 446, 8, 8, WHITE)
    # nose + tiny "who, me?" mouth
    poly([(cx - 20, 532), (cx + 20, 532), (cx, 554)], (232, 110, 120))
    curve([(cx, 554), (cx, 568)], 6, INK)
    curve([(cx, 568), (cx - 26, 582), (cx - 48, 570)], 6, INK)
    curve([(cx, 568), (cx + 26, 582), (cx + 48, 570)], 6, INK)
    ellipse(cx - 118, 552, 34, 18, PINK, 0.55)  # blush
    ellipse(cx + 118, 552, 34, 18, PINK, 0.55)
    # whiskers, slightly trembling angles
    for side in (-1, 1):
        for dy, tilt in ((-14, -26), (2, -4), (18, 20)):
            line(cx + side * 95, 545 + dy, cx + side * 245, 545 + dy + tilt,
                 5, WHITE, 0.95)
    # one guilty sweat drop
    ellipse(cx + 205, 392, 14, 22, (140, 200, 235))
    poly([(cx + 193, 386), (cx + 217, 386), (cx + 205, 356)], (140, 200, 235))
    ellipse(cx + 200, 388, 5, 8, WHITE, 0.9)
    # coffee splash evidence on the cheek it swears was nowhere near
    for dx, dy, r in ((-152, 585, 9), (-132, 605, 6), (-168, 608, 5)):
        ellipse(cx + dx, dy, r, r * 0.8, COFFEE, 0.85)
    # tail wrapped primly in front of the paws, striped tip tucked in
    curve([(880, 900), (905, 945), (820, 972), (700, 975), (610, 962)], 42, FUR)
    curve([(700, 975), (655, 970)], 42, FUR_D)
    curve([(655, 970), (610, 962)], 42, CREAM)


def save_png(path):
    # downsample the 2x supersampled buffer to the final 1024x1024
    raw = bytearray()
    for y in range(0, CH, 2):
        raw.append(0)
        row = buf[y * CW * 3:(y + 1) * CW * 3]
        out = bytearray(W * 3)
        for x in range(W):
            i = x * 2 * 3
            out[x * 3:x * 3 + 3] = row[i:i + 3]
        raw += out

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def main():
    background()
    spill_and_mug()
    cat()
    out_dir = "/output" if os.path.isdir("/output") else "."
    size = save_png(os.path.join(out_dir, "entry.png"))
    print(f"wrote entry.png {W}x{H} {size} bytes")


if __name__ == "__main__":
    main()
