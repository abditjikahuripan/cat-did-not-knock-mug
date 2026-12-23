#!/usr/bin/env python3
"""Cat Mug v3: giant close-up innocent cat, paw still on the mug.

Why v3 (v2 ranked 2336/2678): v2 read as flat clip-art at thumbnail
size -- pale wall washed the ginger cat out, the tipped mug's handle
read as a padlock, and the joke needed a second look. Pairwise
visual-comedy judging is won at a glance, so v3 is a bold redesign:

- GIANT cat head fills ~70% of the frame width, huge shiny eyes
  glancing at the viewer, brows raised, tiny guilty "o" mouth.
- Dark teal night-kitchen background + warm spotlight halo so the
  orange cat pops hard at 160px (complementary contrast).
- One paw is STILL touching the coral mug, caught mid-fall and
  tilted, coffee erupting in a crown splash with big droplets.
- Huge wet pawprint trail across the foreground to the cat.
- 3-tone shading, cyan rim light, thick dark outlines, cheek fluff,
  sweat drops, crooked picture frame as collateral damage.

Renderer: pure-stdlib supersampled rasterizer (2x, box downsample).
The kit only guarantees python3.13 in the grader image, with no
Pillow promised, so everything here is math/os/struct/zlib only.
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
    color, alpha = _split(fill)
    cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
    rx, ry = (box[2] - box[0]) / 2, (box[3] - box[1]) / 2
    steps = max(8, int(abs(end - start) * max(rx, ry) / 40))
    for i in range(steps + 1):
        ang = math.radians(start + (end - start) * i / steps)
        _disc(cx + rx * math.cos(ang), cy + ry * math.sin(ang),
              width / 2, color, alpha)


def bez(p0, p1, p2, p3, n=28):
    return [tuple((1 - t) ** 3 * a + 3 * (1 - t) ** 2 * t * b
                  + 3 * (1 - t) * t ** 2 * c + t ** 3 * d
                  for a, b, c, d in zip(p0, p1, p2, p3))
            for t in (i / n for i in range(n + 1))]


def rot_pts(pts, cx, cy, deg):
    ca, sa = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return [(cx + (x - cx) * ca - (y - cy) * sa,
             cy + (x - cx) * sa + (y - cy) * ca) for x, y in pts]


def ellipse_rot(cx, cy, rx, ry, deg, fill):
    pts = []
    for i in range(48):
        a = 2 * math.pi * i / 48
        pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
    poly(rot_pts(pts, cx, cy, deg), fill)


# palette: dark teal night vs ginger cat vs coral mug (complementary)
BG_T, BG_B = (16, 58, 74), (6, 26, 38)
FLOOR, FLOOR_D = (74, 44, 52), (48, 28, 36)
FUR, FUR_SH, FUR_HI, FUR_D = (248, 156, 64), (214, 104, 34), (255, 198, 118), (178, 78, 24)
CREAM, CREAM_SH = (255, 244, 224), (242, 212, 178)
CORAL, CORAL_D, CORAL_HI = (238, 78, 58), (186, 44, 38), (255, 138, 104)
COFFEE, COFFEE_L = (92, 50, 26), (150, 96, 54)
INK, WHITE, PINK = (34, 22, 30), (255, 253, 248), (252, 164, 164)
CYAN = (120, 224, 238)


def background():
    for y in range(H):
        t = y / H
        c = tuple(int(BG_T[i] * (1 - t) + BG_B[i] * t) for i in range(3))
        for yy in range(y * S, (y + 1) * S):
            _blend_span(yy, 0, CW, c, 255)
    # warm spotlight halo behind the giant head (value contrast)
    for i in range(28, 0, -1):
        f = i / 28
        ellipse((600 - 510 * f, 420 - 450 * f, 600 + 510 * f, 420 + 450 * f),
                (255, 196, 110, 7))
    # hanging lamp top-left, cone of light
    line([(118, 0), (118, 96)], INK, 8)
    poly([(52, 168), (184, 168), (148, 92), (88, 92)], (255, 190, 84))
    poly([(64, 160), (172, 160), (160, 140), (76, 140)], (255, 222, 140))
    ellipse((92, 150, 144, 196), (255, 240, 190))
    poly([(70, 180), (168, 180), (430, 800), (0, 800)], (255, 220, 150, 34))
    # crooked picture frame, collateral damage, top-right corner
    frame = [(852, 58), (1006, 96), (982, 238), (830, 196)]
    poly(frame, (146, 96, 54))
    poly([(872, 84), (984, 112), (966, 214), (852, 184)], (170, 216, 224))
    ellipse((908, 104, 968, 158), (252, 206, 92))
    poly([(852, 184), (916, 128), (966, 214)], (96, 150, 110))
    # table / floor
    poly([(0, 806), (W, 806), (W, H), (0, H)], FLOOR)
    poly([(0, 806), (W, 806), (W, 830), (0, 830)], FLOOR_D)
    line([(0, 808), (W, 808)], (255, 196, 130, 120), 5)
    for y in (896, 958):
        line([(0, y), (W, y)], FLOOR_D + (140,), 6)


def contact_shadow(cx, cy, rx, ry, alpha=120):
    for i in range(10, 0, -1):
        f = 0.68 + 0.045 * i
        ellipse((cx - rx * f, cy - ry * f, cx + rx * f, cy + ry * f),
                (8, 10, 18, int(alpha * 0.22)))


def pawprint(cx, cy, s, rot, alpha=240):
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))

    def place(dx, dy, rx, ry):
        x = cx + (dx * ca - dy * sa) * s
        y = cy + (dx * sa + dy * ca) * s
        ellipse((x - rx * s, y - ry * s, x + rx * s, y + ry * s),
                COFFEE + (alpha,))

    place(0, 6, 34, 26)
    for dx, dy in ((-40, -26), (-14, -40), (14, -40), (40, -24)):
        place(dx, dy, 13, 17)
    # gloss so the print reads wet
    ellipse((cx - 22 * s, cy - 8 * s, cx + 4 * s, cy + 4 * s),
            (255, 230, 200, 70))


def splash():
    # coffee erupting up-left from the mug mouth (rim lip ~ (150, 700)),
    # clear of the giant head so the crown reads at thumbnail size
    # (impact burst behind the mug is drawn in impact_burst();
    # here just the flying droplets + pour + puddle over the rim)
    # big droplets on ballistic arcs, flying left and up
    for cx, cy, r in ((64, 500, 22), (186, 452, 26), (322, 528, 19),
                      (368, 632, 14), (40, 640, 14), (282, 436, 13),
                      (104, 404, 12)):
        ellipse((cx - r, cy - r * 1.25, cx + r, cy + r * 1.25), COFFEE_L)
        ellipse((cx - r * .45, cy - r * .8, cx - r * .05, cy - r * .3),
                (255, 236, 210, 210))
    # stream pouring down the mug's left side to the puddle
    stream = bez((96, 736), (58, 822), (70, 892), (104, 948), 24)
    line(stream, COFFEE, 24)
    line(stream[2:14], COFFEE_L, 10)
    # glossy puddle, foreground left: irregular blob, not an ellipse,
    # kept clear of the pawprints
    blob = []
    for i in range(36):
        a = 2 * math.pi * i / 36
        wob = 1 + 0.13 * math.sin(3 * a + 1.2) + 0.08 * math.sin(7 * a)
        blob.append((248 + 232 * wob * math.cos(a),
                     956 + 52 * wob * math.sin(a)))
    poly(blob, COFFEE)
    blob2 = [(248 + (x - 248) * .72, 950 + (y - 956) * .66) for x, y in blob]
    poly(blob2, COFFEE_L + (150,))
    ellipse((104, 930, 252, 950), (255, 240, 220, 90))
    for cx, cy, r in ((44, 886, 18), (180, 1006, 13)):
        ellipse((cx - r, cy - r * .55, cx + r, cy + r * .55), COFFEE)


def impact_burst():
    # cartoon impact starburst behind the falling mug: instant
    # "crash" read at thumbnail size, in warm tan against the teal
    cx, cy = 196, 792
    pts = []
    for i in range(24):
        a = 2 * math.pi * i / 24 - 0.4
        r = 238 if i % 2 == 0 else 148
        pts.append((cx + r * math.cos(a), cy + r * 0.88 * math.sin(a)))
    poly(pts, (255, 190, 96, 200))
    pts2 = [(cx + (x - cx) * .78, cy + (y - cy) * .78) for x, y in pts]
    poly(pts2, (255, 216, 140, 200))


def mug():
    """Coral mug caught mid-fall, tilted, mouth up-right, paw on top.

    Drawn in mug-local coords then rotated -34 deg about (238, 838)
    so the body, rim, handle and band all tilt as one rigid object.
    """
    cx, cy, deg = 238, 838, -34

    def R(pts):
        return rot_pts(pts, cx, cy, deg)

    # handle first (behind body), on the left side, a clear C
    handle = bez((118, 770), (28, 790), (28, 900), (122, 918), 30)
    line(R(handle), INK, 58)
    line(R(handle), CORAL_D, 44)
    line(R(handle), CORAL, 30)
    # body with thick ink outline
    body = [(112, 726), (368, 726), (352, 952), (128, 952)]
    poly(R([(104, 716), (376, 716), (360, 962), (120, 962)]), INK)
    poly(R(body), CORAL)
    # 3-tone: highlight left, shadow right
    poly(R([(112, 726), (196, 726), (188, 952), (128, 952)]), CORAL_HI + (150,))
    poly(R([(292, 726), (368, 726), (352, 952), (286, 952)]), CORAL_D + (165,))
    # cream band + star badge
    poly(R([(116, 812), (362, 812), (358, 884), (120, 884)]), CREAM)
    star = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        r = 40 if i % 2 == 0 else 17
        star.append((240 + r * math.cos(a), 848 + r * math.sin(a)))
    poly(R(star), (250, 176, 52))
    # rim: white lip ellipse + coffee surface inside
    ellipse_rot(cx + (240 - cx) * math.cos(math.radians(deg))
                - (726 - cy) * math.sin(math.radians(deg)),
                cy + (240 - cx) * math.sin(math.radians(deg))
                + (726 - cy) * math.cos(math.radians(deg)),
                138, 40, deg, INK)
    # (recompute rim centre cleanly below via rotation of local point)
    rx, ry = R([(240, 726)])[0]
    ellipse_rot(rx, ry, 132, 38, deg, WHITE)
    ellipse_rot(rx, ry, 112, 29, deg, COFFEE)
    ellipse_rot(rx - 26, ry - 6, 52, 13, deg, COFFEE_L)
    # motion arcs: it is still falling
    arc((60, 640, 460, 1040), 150, 215, WHITE + (170,), 10)
    arc((6, 600, 520, 1080), 158, 208, CYAN + (130,), 8)


def cat_body():
    # sitting body: big haunches + cream chest, head will cover top
    ellipse((300, 700, 980, 1060), INK)
    ellipse((312, 706, 968, 1052), FUR)
    ellipse((700, 720, 968, 1040), FUR_SH + (130,))
    ellipse((312, 720, 560, 1000), FUR_HI + (100,))
    ellipse((470, 760, 820, 1052), CREAM)
    ellipse((660, 780, 820, 1040), CREAM_SH + (130,))
    # haunch stripes
    for sx, sy in ((392, 880), (372, 952), (900, 880), (918, 952)):
        ellipse((sx - 58, sy - 17, sx + 58, sy + 17), FUR_D + (200,))
    # right front leg planted primly: rounded capsule + cream paw
    line([(774, 856), (774, 986)], INK, 108)
    line([(774, 856), (774, 986)], FUR_SH, 92)
    line([(748, 880), (748, 962)], FUR_HI, 26)
    ellipse((700, 972, 852, 1032), INK)
    ellipse((710, 978, 842, 1026), CREAM)
    for dx in (744, 776, 808):
        line([(dx, 990), (dx, 1018)], FUR_D, 7)
    # tail curling round the right side, striped tip in front
    tail = bez((936, 884), (1004, 962), (928, 1026), (846, 1018), 26)
    line(tail, INK, 62)
    line(tail, FUR, 48)
    line(tail[15:20], FUR_D, 48)
    line(tail[21:26], CREAM, 48)


def guilty_arm_and_paw():
    # left arm reaching down-left; paw STILL on the falling mug.
    # Drawn after the mug so the paw visibly touches its top edge.
    arm = bez((512, 826), (430, 822), (368, 798), (322, 760), 24)
    line(arm, INK, 100)
    line(arm, FUR, 82)
    line(arm[2:12], FUR_HI, 28)
    # paw gripping the mug rim area (~ (318, 742) after tilt)
    ellipse((252, 688, 386, 786), INK)
    ellipse((262, 696, 376, 778), CREAM)
    ellipse((262, 696, 376, 740), WHITE + (160,))
    for dx in (292, 322, 352):
        line([(dx, 716), (dx - 4, 758)], FUR_D, 8)
    # coffee-wet toes
    ellipse((270, 748, 368, 782), COFFEE + (215,))


def cat_head():
    cx, cy = 602, 428
    # ears with ink outline + pink inner
    for sgn in (-1, 1):
        ear = [(cx + sgn * 318, cy - 120), (cx + sgn * 272, cy - 392),
               (cx + sgn * 62, cy - 238)]
        poly([(x + sgn * 10, y - 8) for x, y in ear], INK)
        poly(ear, FUR if sgn < 0 else FUR_SH)
        inner = [(cx + sgn * 262, cy - 150), (cx + sgn * 238, cy - 322),
                 (cx + sgn * 112, cy - 224)]
        poly(inner, PINK)
        poly([(cx + sgn * 262, cy - 150), (cx + sgn * 238, cy - 322),
              (cx + sgn * 196, cy - 210)], (238, 128, 140))
    # giant head: ink silhouette, base, 3-tone shading
    ellipse((cx - 368, cy - 330, cx + 368, cy + 330), INK)
    ellipse((cx - 356, cy - 318, cx + 356, cy + 318), FUR)
    ellipse((cx + 90, cy - 300, cx + 356, cy + 300), FUR_SH + (115,))
    ellipse((cx - 356, cy - 300, cx - 130, cy + 180), FUR_HI + (105,))
    # cheek fluff zigzags
    for sgn in (-1, 1):
        fluff = []
        for i, dy in enumerate((-60, 10, 84, 158)):
            fluff.append((cx + sgn * 338, cy + dy))
            fluff.append((cx + sgn * 398, cy + dy + 36))
        fluff.append((cx + sgn * 300, cy + 236))
        poly(fluff, FUR if sgn < 0 else FUR_SH)
    # cream muzzle
    ellipse((cx - 216, cy + 66, cx + 216, cy + 318), CREAM)
    ellipse((cx + 60, cy + 96, cx + 216, cy + 300), CREAM_SH + (120,))
    # forehead + cheek stripes
    for dx in (-118, 0, 118):
        ellipse((cx + dx - 24, cy - 316, cx + dx + 24, cy - 176), FUR_D + (215,))
    for sgn in (-1, 1):
        for dy in (30, 104):
            ellipse((cx + sgn * 300 - 62, cy + dy - 18,
                     cx + sgn * 300 + 62, cy + dy + 18), FUR_D + (195,))
    # rim light: short arcs hugging the silhouette edge only
    arc((cx - 362, cy - 324, cx + 362, cy + 324), -54, -12, CYAN + (235,), 12)
    arc((cx - 362, cy - 324, cx + 362, cy + 324), 202, 240,
        (255, 226, 160, 220), 10)
    # raised innocent brows, high and arched
    line(bez((cx - 238, cy - 168), (cx - 160, cy - 216),
             (cx - 84, cy - 212), (cx - 34, cy - 172)), FUR_D, 17)
    line(bez((cx + 34, cy - 172), (cx + 84, cy - 212),
             (cx + 160, cy - 216), (cx + 238, cy - 168)), FUR_D, 17)
    # HUGE shiny eyes glancing at the viewer, slightly toward the mug
    for ex in (cx - 150, cx + 150):
        ellipse((ex - 104, cy - 148, ex + 104, cy + 96), INK)
        ellipse((ex - 96, cy - 140, ex + 96, cy + 88), WHITE)
        ellipse((ex - 96, cy - 140, ex + 96, cy - 40), (226, 240, 244, 160))
        # iris + pupil offset up-right, away from the mug: the
        # innocent act, glancing at the viewer like nothing happened
        ellipse((ex - 34, cy - 130, ex + 70, cy + 22), (64, 172, 92))
        ellipse((ex - 34, cy - 130, ex + 70, cy - 42), (110, 214, 130, 170))
        ellipse((ex - 10, cy - 116, ex + 46, cy + 10), INK)
        ellipse((ex - 24, cy - 140, ex + 16, cy - 100), WHITE)
        ellipse((ex + 30, cy - 56, ex + 50, cy - 36), WHITE)
        arc((ex - 96, cy - 140, ex + 96, cy + 88), 182, 356, INK, 13)
        # lower lid blush line
        arc((ex - 80, cy - 60, ex + 80, cy + 96), 24, 156, PINK + (150,), 8)
    # nose + tiny guilty "o" mouth, off-centre
    poly([(cx - 34, cy + 128), (cx + 34, cy + 128), (cx, cy + 166)],
         (238, 104, 118))
    ellipse((cx - 18, cy + 132, cx + 2, cy + 146), (255, 190, 196, 200))
    line([(cx, cy + 166), (cx, cy + 188)], INK, 9)
    ellipse((cx + 16, cy + 186, cx + 62, cy + 238), INK)
    ellipse((cx + 24, cy + 194, cx + 54, cy + 230), (122, 52, 58))
    ellipse((cx + 30, cy + 216, cx + 48, cy + 230), PINK)
    line(bez((cx, cy + 188), (cx - 34, cy + 210), (cx - 66, cy + 208),
             (cx - 88, cy + 190)), INK, 9)
    # blush
    ellipse((cx - 292, cy + 118, cx - 176, cy + 176), PINK + (145,))
    ellipse((cx + 176, cy + 118, cx + 292, cy + 176), PINK + (145,))
    # whiskers, thick white, fanning wide
    for sgn in (-1, 1):
        for dy, tilt in ((-26, -52), (8, -8), (42, 40)):
            line([(cx + sgn * 150, cy + 150 + dy),
                  (cx + sgn * 430, cy + 150 + dy + tilt)], WHITE + (245,), 9)
    # sweat drops flying off: the act is not holding
    for sx, sy, s in ((cx - 404, cy - 196, 1.0), (cx + 398, cy - 128, 0.8),
                      (cx - 372, cy - 300, 0.62)):
        ellipse((sx - 24 * s, sy - 8 * s, sx + 24 * s, sy + 58 * s),
                (140, 216, 244))
        poly([(sx - 20 * s, sy + 6 * s), (sx + 20 * s, sy + 6 * s),
              (sx, sy - 52 * s)], (140, 216, 244))
        ellipse((sx - 12 * s, sy + 8 * s, sx + 2 * s, sy + 26 * s),
                WHITE + (235,))


def save_png(path):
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
    contact_shadow(640, 1006, 380, 44)
    contact_shadow(250, 972, 280, 40, 100)
    cat_body()
    impact_burst()
    mug()
    splash()
    guilty_arm_and_paw()
    cat_head()
    # HUGE wet pawprint trail across the foreground floor, puddle -> cat;
    # two separated prints so they read as prints, not a brown blob
    pawprint(500, 986, 1.05, -14)
    pawprint(648, 1002, 1.22, 10)
    out_dir = "/output" if os.path.isdir("/output") else "."
    path = os.path.join(out_dir, "entry.png")
    size = save_png(path)
    print(f"wrote {path} {W}x{H} {size} bytes")


if __name__ == "__main__":
    main()
