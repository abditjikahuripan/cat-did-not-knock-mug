#!/usr/bin/env python3
"""Cat Mug v2 upgrade: 3-tone shaded, thumbnail-first innocent cat.

Audit vs v1: flat single-tone fills, no rim light, mug handle read as
a bucket, pawprint trail tiny/hidden, eyes barely darting. At 160px
it read "orange cat + blue thing", not the joke.
v2 per visual_character_design + game_visual_wow gates:
- complementary palette (ginger cat vs teal mug) on warm cream wall
- 3-tone shading (base/shadow/highlight) + rim light + contact AO
- cat ~65% of frame, huge eyes looking up-away, raised brows, tiny
  mouth, blush, sweat drop, coffee splash on cheek
- frozen coffee splash crown + glossy puddle, BIG wet pawprint
  trail in the foreground leading straight to the cat's wet paw
- clear tipped mug (rim ellipse, handle curve, heart), crooked frame

Renderer: pure-stdlib supersampled rasterizer (2x, box downsample).
The kit only guarantees python3.13 in the grader image, with no
Pillow promised, so this port keeps the exact v2 drawing calls on a
span-fill engine that needs nothing beyond math/os/struct/zlib.
Writes /output/entry.png (1024x1024) when /output exists, else
./entry.png.
"""
import math
import os
import struct
import zlib

S = 2
W = H = 1024
CW, CH = W * S, H * S
buf = bytearray(CW * CH * 3)
_tables = {}


def _blend_span(y, x0, x1, color, alpha):
    """Fill pixels [x0, x1) on canvas row y with color at alpha/255."""
    x0 = max(0, x0)
    x1 = min(CW, x1)
    if x1 <= x0 or not 0 <= y < CH:
        return
    i = (y * CW + x0) * 3
    n = x1 - x0
    if alpha >= 255:
        buf[i:i + n * 3] = bytes(color) * n
        return
    a = alpha / 255.0
    for k in range(3):
        key = (color[k], alpha)
        table = _tables.get(key)
        if table is None:
            c = color[k]
            table = bytes(int(v * (1 - a) + c * a) for v in range(256))
            _tables[key] = table
        seg = bytes(buf[i + k:i + n * 3:3]).translate(table)
        buf[i + k:i + n * 3:3] = seg


def _split(fill):
    return fill[:3], (fill[3] if len(fill) > 3 else 255)


def ellipse(box, fill):
    color, alpha = _split(fill)
    cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
    rx, ry = (box[2] - box[0]) / 2, (box[3] - box[1]) / 2
    if rx <= 0 or ry <= 0:
        return
    for y in range(int((cy - ry) * S), int((cy + ry) * S) + 1):
        t = (y / S - cy) / ry
        if abs(t) >= 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        _blend_span(y, int((cx - dx) * S), int((cx + dx) * S), color, alpha)


def poly(pts, fill):
    color, alpha = _split(fill)
    ys = [p[1] for p in pts]
    n = len(pts)
    for y in range(int(min(ys) * S), int(max(ys) * S) + 1):
        py = y / S
        nodes = []
        for i in range(n):
            xi, yi = pts[i]
            xj, yj = pts[(i + 1) % n]
            if (yi > py) != (yj > py):
                nodes.append(xi + (py - yi) * (xj - xi) / (yj - yi))
        nodes.sort()
        for a, b in zip(nodes[::2], nodes[1::2]):
            _blend_span(y, int(a * S), int(b * S), color, alpha)


def _disc(cx, cy, r, color, alpha):
    ellipse((cx - r, cy - r, cx + r, cy + r), color + (alpha,))


def line(pts, fill, width):
    color, alpha = _split(fill)
    r = width / 2
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        dx, dy = x1 - x0, y1 - y0
        length = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / length * r, dx / length * r
        poly([(x0 + nx, y0 + ny), (x1 + nx, y1 + ny),
              (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)], color + (alpha,))
        _disc(x0, y0, r, color, alpha)
    _disc(pts[-1][0], pts[-1][1], r, color, alpha)


def arc(box, start, end, fill, width):
    """Pillow-style arc: 0 deg at 3 o'clock, clockwise (y down)."""
    color, alpha = _split(fill)
    cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
    rx, ry = (box[2] - box[0]) / 2, (box[3] - box[1]) / 2
    steps = max(8, int(abs(end - start) * max(rx, ry) / 40))
    for i in range(steps + 1):
        ang = math.radians(start + (end - start) * i / steps)
        _disc(cx + rx * math.cos(ang), cy + ry * math.sin(ang),
              width / 2, color, alpha)


# palette
WALL_T, WALL_B = (255, 243, 214), (248, 220, 178)
WOOD, WOOD_D, WOOD_L = (186, 124, 78), (146, 90, 52), (214, 158, 104)
FUR, FUR_SH, FUR_HI, FUR_D = (246, 152, 66), (216, 108, 38), (255, 190, 110), (196, 92, 30)
CREAM, CREAM_SH = (255, 242, 222), (244, 214, 182)
TEAL, TEAL_D, TEAL_HI = (28, 138, 158), (16, 96, 116), (96, 196, 210)
COFFEE, COFFEE_L = (84, 46, 24), (140, 90, 52)
INK, WHITE, PINK = (52, 36, 28), (255, 253, 248), (250, 170, 170)
RED = (232, 84, 84)


def background():
    for y in range(H):
        t = y / H
        c = tuple(int(WALL_T[i] * (1 - t) + WALL_B[i] * t) for i in range(3))
        for yy in range(y * S, (y + 1) * S):
            _blend_span(yy, 0, CW, c, 255)
    # window + light beam (depth layer 1)
    poly([(60, 60), (350, 60), (350, 470), (60, 470)], (255, 250, 228))
    for x in (60, 196, 332):
        poly([(x, 60), (x + 18, 60), (x + 18, 470), (x, 470)], (222, 186, 138))
    poly([(60, 252), (350, 252), (350, 270), (60, 270)], (222, 186, 138))
    poly([(60, 452), (350, 452), (350, 470), (60, 470)], (222, 186, 138))
    poly([(80, 470), (350, 470), (760, 1024), (240, 1024)], (255, 246, 200, 70))
    # crooked picture frame (collateral damage)
    poly([(742, 96), (962, 132), (942, 308), (724, 268)], (150, 104, 62))
    poly([(764, 120), (938, 150), (922, 284), (748, 250)], (198, 226, 232))
    ellipse((812, 158, 902, 232), (252, 206, 92))
    poly([(748, 250), (830, 188), (884, 226), (922, 284), (748, 250)], (140, 182, 132))
    # counter with perspective planks
    poly([(0, 700), (W, 700), (W, H), (0, H)], WOOD)
    poly([(0, 700), (W, 700), (W, 728), (0, 728)], WOOD_D)
    for i, y in enumerate(range(782, 1024, 58)):
        line([(0, y), (W, y)], WOOD_D + (110,), 5)
        line([(0, y + 8), (W, y + 8)], WOOD_L + (90,), 4)
    for x in range(-200, 1200, 260):
        line([(x, 728), (x - 90, 1024)], WOOD_D + (60,), 4)


def contact_shadow(cx, cy, rx, ry, alpha=110):
    # soft AO: concentric ellipses, alpha fading toward the rim,
    # standing in for the blurred layer of the Pillow draft
    for i in range(10, 0, -1):
        f = 0.68 + 0.045 * i
        ellipse((cx - rx * f, cy - ry * f, cx + rx * f, cy + ry * f),
                (90, 50, 26, int(alpha * 0.20)))


def mug_and_spill():
    # glossy puddle
    ellipse((70, 800, 560, 920), COFFEE)
    ellipse((120, 812, 430, 880), COFFEE_L + (170,))
    ellipse((170, 826, 330, 856), (255, 240, 220, 90))  # gloss
    ellipse((480, 872, 640, 916), COFFEE)
    for cx, cy, r in ((70, 790, 16), (600, 820, 13), (520, 940, 15), (150, 950, 11)):
        ellipse((cx - r, cy - r * .55, cx + r, cy + r * .55), COFFEE)
    # frozen splash crown right at the mug mouth (not a trail to the cat)
    for ang, dist, r in ((-70, 70, 12), (-45, 92, 10), (-20, 78, 9),
                         (5, 62, 8), (-95, 52, 9), (-55, 46, 7)):
        x = 372 + dist * math.cos(math.radians(ang))
        y = 742 + dist * math.sin(math.radians(ang))
        ellipse((x - r, y - r, x + r, y + r), COFFEE)
    # steam curls
    for bx in (220, 320):
        pts = [(bx + 20 * math.sin(t / 34.0), 770 - t) for t in range(0, 120, 10)]
        line(pts, WHITE + (110,), 8)
    # tipped mug, mouth facing the cat
    poly([(110, 716), (330, 688), (356, 836), (132, 862)], TEAL)
    poly([(110, 716), (330, 688), (338, 738), (120, 764)], TEAL_HI + (150,))
    poly([(132, 862), (356, 836), (350, 800), (126, 824)], TEAL_D + (160,))
    ellipse((96, 716, 146, 862), TEAL_D)                 # base
    ellipse((104, 730, 138, 848), TEAL)
    ellipse((322, 688, 390, 836), TEAL_D)                # rim
    ellipse((332, 702, 380, 822), (58, 34, 22))          # coffee inside
    ellipse((340, 716, 366, 790), COFFEE_L + (160,))
    # handle flopped up: smooth sampled C curve, double stroke
    pts = []
    for i in range(25):
        t = i / 24
        # cubic bezier (176,706)->(176,596)->(322,596)->(322,676)
        x = ((1 - t) ** 3 * 176 + 3 * (1 - t) ** 2 * t * 176
             + 3 * (1 - t) * t ** 2 * 322 + t ** 3 * 322)
        y = ((1 - t) ** 3 * 706 + 3 * (1 - t) ** 2 * t * 596
             + 3 * (1 - t) * t ** 2 * 596 + t ** 3 * 676)
        pts.append((x, y))
    line(pts, TEAL_D, 36)
    line(pts, TEAL, 25)
    line(pts[4:13], TEAL_HI, 7)
    # white stripe + heart
    poly([(196, 704), (232, 700), (244, 850), (208, 854)], WHITE + (235,))
    ellipse((262, 752, 298, 786), RED)
    ellipse((292, 752, 328, 786), RED)
    poly([(264, 772), (326, 772), (295, 822)], RED)
    ellipse((356, 838, 374, 872), COFFEE)                # last drip


def pawprint(cx, cy, s, rot, alpha=235):
    # rotated pad + toes; rotation applied to part centers, each part
    # drawn as an ellipse (small enough that axis alignment is fine)
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))

    def place(dx, dy, rx, ry):
        x = cx + (dx * ca - dy * sa) * s
        y = cy + (dx * sa + dy * ca) * s
        ellipse((x - rx * s, y - ry * s, x + rx * s, y + ry * s),
                COFFEE + (alpha,))

    place(0, 0, 26, 20)
    for dx, dy in ((-30, -24), (-10, -34), (12, -34), (30, -22)):
        place(dx, dy, 10, 13)


def cat():
    cx = 690
    # tail wrapped primly in front, striped tip
    tail = [(872, 838), (922, 896), (868, 946), (770, 966), (672, 960)]
    line(tail, FUR_SH, 48)
    line(tail, FUR, 38)
    line([(740, 964), (690, 961)], FUR_D, 38)
    ellipse((640, 940, 700, 982), CREAM)
    # body sitting bolt upright + haunches, 3-tone
    ellipse((cx - 196, 540, cx + 196, 960), FUR)
    ellipse((cx + 40, 560, cx + 196, 950), FUR_SH + (120,))       # shadow side
    ellipse((cx - 196, 560, cx - 60, 900), FUR_HI + (110,))       # highlight side
    ellipse((cx - 252, 752, cx - 96, 956), FUR)
    ellipse((cx + 96, 752, cx + 252, 956), FUR_SH)
    ellipse((cx - 126, 620, cx + 126, 956), CREAM)                # chest/belly
    ellipse((cx + 30, 640, cx + 126, 950), CREAM_SH + (130,))
    # front legs straight, paws together
    poly([(cx - 84, 740), (cx - 16, 740), (cx - 16, 930), (cx - 84, 930)], FUR)
    poly([(cx + 16, 740), (cx + 84, 740), (cx + 84, 930), (cx + 16, 930)], FUR_SH)
    ellipse((cx - 104, 902, cx - 2, 958), CREAM)
    ellipse((cx + 2, 902, cx + 104, 958), CREAM_SH)
    for dx in (-76, -52, -28, 28, 52, 76):
        line([(cx + dx, 914), (cx + dx, 942)], FUR_D + (170,), 5)
    ellipse((cx - 92, 922, cx - 14, 954), COFFEE + (205,))        # wet paw
    # body stripes
    for sx, sy in ((-168, 668), (-182, 748), (168, 668), (182, 748)):
        ellipse((cx + sx - 46, sy - 14, cx + sx + 46, sy + 14), FUR_D + (190,))
    # ears
    poly([(cx - 186, 428), (cx - 164, 246), (cx - 40, 362)], FUR)
    poly([(cx + 186, 428), (cx + 164, 246), (cx + 40, 362)], FUR_SH)
    poly([(cx - 156, 404), (cx - 144, 292), (cx - 68, 368)], PINK)
    poly([(cx + 156, 404), (cx + 144, 292), (cx + 68, 368)], PINK)
    # head (big, chibi-leaning) 3-tone
    ellipse((cx - 216, 282, cx + 216, 640), FUR)
    ellipse((cx + 60, 300, cx + 216, 630), FUR_SH + (110,))
    ellipse((cx - 216, 310, cx - 80, 560), FUR_HI + (100,))
    ellipse((cx - 140, 446, cx + 140, 632), CREAM)                # muzzle
    ellipse((cx + 40, 470, cx + 140, 624), CREAM_SH + (120,))
    for dx in (-68, 0, 68):                                       # forehead stripes
        ellipse((cx + dx - 15, 300, cx + dx + 15, 392), FUR_D + (210,))
    for sx in (-188, 188):
        ellipse((cx + sx - 44, 488, cx + sx + 44, 514), FUR_D + (190,))
    # rim light on the shadow-side silhouette
    arc((cx - 216, 282, cx + 216, 640), -58, 30, (255, 226, 160, 235), 9)
    # raised innocent brows
    line([(cx - 142, 404), (cx - 94, 384), (cx - 48, 390)], FUR_D, 12)
    line([(cx + 48, 390), (cx + 94, 384), (cx + 142, 404)], FUR_D, 12)
    # HUGE eyes looking up and away from the mug (to viewer's right)
    for ex in (cx - 96, cx + 96):
        ellipse((ex - 56, 408, ex + 56, 540), WHITE)
        ellipse((ex + 2, 420, ex + 54, 496), (84, 158, 82))       # iris up-right
        ellipse((ex + 16, 428, ex + 42, 488), INK)
        ellipse((ex + 8, 424, ex + 26, 442), WHITE)               # big highlight
        ellipse((ex + 34, 466, ex + 44, 476), WHITE)              # small highlight
        arc((ex - 56, 408, ex + 56, 540), 180, 340, INK, 8)       # upper lid
    # nose + tiny "who, me?" mouth + blush
    poly([(cx - 22, 536), (cx + 22, 536), (cx, 560)], (236, 110, 122))
    line([(cx, 560), (cx, 574)], INK, 7)
    line([(cx, 574), (cx - 28, 590), (cx - 52, 576)], INK, 7)
    line([(cx, 574), (cx + 28, 590), (cx + 52, 576)], INK, 7)
    ellipse((cx - 168, 540, cx - 96, 578), PINK + (140,))
    ellipse((cx + 96, 540, cx + 168, 578), PINK + (140,))
    # whiskers
    for side in (-1, 1):
        for dy, tilt in ((-16, -30), (2, -4), (20, 24)):
            line([(cx + side * 104, 548 + dy), (cx + side * 268, 548 + dy + tilt)],
                 WHITE + (240,), 6)
    # guilty sweat drop + coffee splash evidence on cheek
    ellipse((cx + 222, 372, cx + 254, 424), (140, 204, 238))
    poly([(cx + 226, 382), (cx + 250, 382), (cx + 238, 340)], (140, 204, 238))
    ellipse((cx + 230, 386, cx + 242, 400), WHITE + (230,))
    for dx, dy, r in ((-168, 592, 11), (-144, 614, 7), (-186, 618, 6)):
        ellipse((cx + dx - r, dy - r * .8, cx + dx + r, dy + r * .8), COFFEE + (220,))


def save_png(path):
    # box-downsample the 2x supersampled buffer to 1024x1024
    raw = bytearray()
    stride = CW * 3
    for y in range(H):
        raw.append(0)
        r0 = (2 * y) * stride
        r1 = r0 + stride
        out = bytearray(W * 3)
        for x in range(W):
            i = x * 6
            j = x * 3
            out[j] = (buf[r0 + i] + buf[r0 + i + 3]
                      + buf[r1 + i] + buf[r1 + i + 3]) >> 2
            out[j + 1] = (buf[r0 + i + 1] + buf[r0 + i + 4]
                          + buf[r1 + i + 1] + buf[r1 + i + 4]) >> 2
            out[j + 2] = (buf[r0 + i + 2] + buf[r0 + i + 5]
                          + buf[r1 + i + 2] + buf[r1 + i + 5]) >> 2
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
    contact_shadow(690, 952, 300, 46)
    contact_shadow(280, 884, 260, 40, 90)
    mug_and_spill()
    # BIG foreground pawprint trail: puddle -> cat's wet paw
    pawprint(386, 964, 1.1, -18)
    pawprint(468, 990, 1.25, 14)
    pawprint(548, 964, 1.05, -12)
    cat()
    out_dir = "/output" if os.path.isdir("/output") else "."
    path = os.path.join(out_dir, "entry.png")
    size = save_png(path)
    print(f"wrote {path} {W}x{H} {size} bytes")


if __name__ == "__main__":
    main()
