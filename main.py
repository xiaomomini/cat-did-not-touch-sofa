"""Cat beside a dented sofa -- a pure-stdlib 1024x1024 PNG renderer.

Scene: a dusty-teal sofa with a cat-shaped dent in one seat cushion,
claw tears spilling stuffing, scattered fur tufts, and an orange tabby
sitting innocently on the floor beside it, looking away from the sofa.
Only the Python standard library is used (math/os/random/struct/zlib).
"""

import binascii
import math
import os
import random
import struct
import zlib

W = H = 1024  # 1024 x 1024 canvas, the gate's exact size
PIX = bytearray(W * H * 3)

# Palette
WALL_TOP = (243, 232, 206)
WALL_LOW = (205, 213, 188)
FLOOR_A = (168, 130, 88)
FLOOR_B = (146, 109, 71)
WOOD_DARK = (103, 75, 49)
RUG = (176, 98, 79)
RUG_IN = (193, 116, 92)
CREAM = (244, 231, 199)
SOFA = (92, 128, 119)
SOFA_LIGHT = (124, 160, 148)
SOFA_DARK = (66, 99, 93)
SOFA_DEEP = (47, 74, 70)
PILLOW = (204, 156, 76)
PILLOW_LIGHT = (222, 176, 98)
STUFFING = (238, 228, 202)
TEAR_DARK = (72, 60, 50)
CAT = (232, 145, 62)
CAT_DARK = (205, 112, 42)
CAT_STRIPE = (176, 88, 34)
CAT_CREAM = (249, 226, 185)
PINK = (240, 158, 152)
PINK_DARK = (205, 96, 96)
INK = (52, 42, 36)


def clamp(v, lo=0, hi=255):
    return lo if v < lo else hi if v > hi else int(v)


def lerp_color(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def set_px(x, y, c):
    x = int(x)
    y = int(y)
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        PIX[i], PIX[i + 1], PIX[i + 2] = c[0], c[1], c[2]


def blend_px(x, y, c, a):
    if a >= 1.0:
        set_px(x, y, c)
        return
    if a <= 0.0:
        return
    x = int(x)
    y = int(y)
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        PIX[i] = int(PIX[i] * (1 - a) + c[0] * a)
        PIX[i + 1] = int(PIX[i + 1] * (1 - a) + c[1] * a)
        PIX[i + 2] = int(PIX[i + 2] * (1 - a) + c[2] * a)


def fill_rect(x0, y0, x1, y1, c):
    x0, x1 = max(0, int(x0)), min(W - 1, int(x1))
    y0, y1 = max(0, int(y0)), min(H - 1, int(y1))
    if x1 < x0 or y1 < y0:
        return
    row = bytes(c) * (x1 - x0 + 1)
    for y in range(y0, y1 + 1):
        s = (y * W + x0) * 3
        PIX[s:s + len(row)] = row


def fill_rect_alpha(x0, y0, x1, y1, c, a):
    for y in range(int(y0), int(y1) + 1):
        for x in range(int(x0), int(x1) + 1):
            blend_px(x, y, c, a)


def fill_ellipse(cx, cy, rx, ry, c, a=1.0):
    for y in range(int(cy - ry), int(cy + ry) + 1):
        dy = (y - cy) / ry if ry else 1.0
        if abs(dy) > 1.0:
            continue
        dx = rx * math.sqrt(max(0.0, 1.0 - dy * dy))
        for x in range(int(cx - dx), int(cx + dx) + 1):
            blend_px(x, y, c, a)


def fill_circle(cx, cy, r, c, a=1.0):
    fill_ellipse(cx, cy, r, r, c, a)


def fill_rounded_rect(x0, y0, x1, y1, r, c):
    for y in range(int(y0), int(y1) + 1):
        qy = max(y0 + r - y, 0, y - (y1 - r))
        for x in range(int(x0), int(x1) + 1):
            qx = max(x0 + r - x, 0, x - (x1 - r))
            if qx * qx + qy * qy <= r * r:
                set_px(x, y, c)


def fill_polygon(pts, c, a=1.0):
    ys = [p[1] for p in pts]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        xs = []
        for i in range(len(pts)):
            xa, ya = pts[i]
            xb, yb = pts[(i + 1) % len(pts)]
            if (ya <= y + 0.5 < yb) or (yb <= y + 0.5 < ya):
                xs.append(xa + (y + 0.5 - ya) * (xb - xa) / (yb - ya))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            for x in range(int(round(xs[i])), int(round(xs[i + 1])) + 1):
                blend_px(x, y, c, a)


def draw_line(x0, y0, x1, y1, c, width=3, a=1.0):
    steps = int(max(abs(x1 - x0), abs(y1 - y0)) * 2) + 1
    r = max(0.6, width / 2.0)
    for i in range(steps + 1):
        t = i / steps if steps else 0.0
        fill_ellipse(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, r, r, c, a)


def draw_polyline(pts, c, width=3, a=1.0):
    for i in range(len(pts) - 1):
        draw_line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], c, width, a)


def draw_arc(cx, cy, rx, ry, start_deg, end_deg, c, width=4, a=1.0):
    n = max(2, int(abs(end_deg - start_deg) / 3))
    pts = []
    for i in range(n + 1):
        t = math.radians(start_deg + (end_deg - start_deg) * i / n)
        pts.append((cx + rx * math.cos(t), cy + ry * math.sin(t)))
    draw_polyline(pts, c, width, a)


def soft_shadow(cx, cy, rx, ry):
    for scale, alpha in ((1.0, 0.07), (0.87, 0.09), (0.73, 0.11), (0.58, 0.13)):
        fill_ellipse(cx, cy, rx * scale, ry * scale, (48, 42, 36), alpha)


def draw_fur_tuft(cx, cy, scale, c, rng):
    fill_ellipse(cx, cy, 15 * scale, 8 * scale, c)
    for i in range(7):
        off = (i - 3) * 6.5 * scale
        h = (13 + rng.random() * 9) * scale
        tip_x = cx + off * 1.7 + (rng.random() - 0.5) * 5 * scale
        shade = lerp_color(c, CREAM, 0.35) if i % 2 else c
        fill_polygon([(cx + off - 4 * scale, cy + 2),
                      (cx + off + 4 * scale, cy + 2),
                      (tip_x, cy - h)], shade)


def draw_claw_tear(cx, cy, length, width, angle_deg):
    a = math.radians(angle_deg)
    ux, uy = math.cos(a), math.sin(a)
    px, py = -uy, ux
    ts = [-0.5, -0.33, -0.16, 0.0, 0.17, 0.34, 0.5]
    ws = [0.02, 0.8, 1.0, 0.7, 0.95, 0.6, 0.02]
    outer = []
    for t, w in zip(ts, ws):
        outer.append((cx + ux * t * length + px * w * width * 0.5,
                      cy + uy * t * length + py * w * width * 0.5))
    for t, w in zip(reversed(ts), reversed(ws)):
        outer.append((cx + ux * t * length - px * w * width * 0.5,
                      cy + uy * t * length - py * w * width * 0.5))
    fill_polygon(outer, STUFFING)
    inner = [(cx + (x - cx) * 0.8, cy + (y - cy) * 0.45) for x, y in outer]
    fill_polygon(inner, TEAR_DARK)
    for t in (-0.28, 0.0, 0.28):
        fill_ellipse(cx + ux * t * length, cy + uy * t * length,
                     width * 0.30, width * 0.22, STUFFING)
    ex = cx + ux * length * 0.5
    ey = cy + uy * length * 0.5
    draw_polyline([(ex, ey), (ex + px * 14, ey + py * 14 + 10),
                   (ex + px * 2, ey + py * 6 + 26)], STUFFING, 3)


def draw_background(rng):
    # warm cream wall, wood floor, rug: a lived-in room
    for y in range(720):
        c = lerp_color(WALL_TOP, WALL_LOW, y / 719.0)
        PIX[y * W * 3:(y + 1) * W * 3] = bytes(c) * W
    fill_rect(0, 720, W - 1, H - 1, FLOOR_A)
    for row, y in enumerate(range(720, H, 46)):
        fill_rect(0, y, W - 1, min(y + 45, H - 1), FLOOR_A if row % 2 else FLOOR_B)
        fill_rect(0, y, W - 1, y + 2, WOOD_DARK)
        for x in range((row * 173) % 260, W, 260):
            fill_rect(x, y, x + 3, min(y + 45, H - 1), WOOD_DARK)
    fill_polygon([(105, 385), (335, 385), (545, 720), (235, 720)], (250, 242, 214), 0.16)
    fill_rect(82, 104, 334, 374, WOOD_DARK)
    fill_rect(97, 119, 319, 359, (248, 240, 211))
    draw_line(208, 119, 208, 359, WOOD_DARK, 10)
    draw_line(97, 239, 319, 239, WOOD_DARK, 10)
    fill_rect(70, 372, 346, 388, (214, 196, 168))
    fill_rect(678, 118, 904, 288, WOOD_DARK)
    fill_rect(694, 134, 888, 272, (168, 198, 196))
    fill_circle(828, 178, 26, (244, 205, 120))
    fill_polygon([(694, 272), (760, 205), (822, 248), (880, 212), (888, 272)], (112, 148, 108))
    fill_polygon([(694, 272), (730, 238), (790, 262), (888, 272)], (82, 120, 92))
    fill_rect(0, 694, W - 1, 724, (232, 224, 202))
    fill_rect(0, 694, W - 1, 698, (196, 188, 168))
    fill_ellipse(512, 912, 458, 102, RUG)
    fill_ellipse(512, 912, 424, 86, RUG_IN)
    draw_arc(512, 912, 388, 70, 0, 360, CREAM, 7, 0.85)
    draw_arc(512, 912, 332, 54, 0, 360, (150, 84, 68), 6, 0.9)
    for x in range(215, 820, 112):
        fill_polygon([(x, 888), (x + 27, 912), (x, 936), (x - 27, 912)], CREAM, 0.8)
    for x in range(105, 935, 20):
        draw_line(x, 1002, x - 5, 1019, CREAM, 3)


def draw_cat_dent(cx, cy):
    # The cushion holds the whole imprint of a cat that never sat here:
    # body hollow, head with two ear peaks, and a clear tail curling out.
    # Slightly deeper teal than the cushion so the silhouette separates, with
    # a lit rim on the near side where the fabric folds in.
    body = (84, 122, 108)
    head = (92, 132, 116)
    deep = (62, 98, 88)
    cuff = (196, 222, 204)
    # body hollow
    fill_ellipse(cx - 8, cy + 4, 96, 44, body)
    fill_ellipse(cx - 10, cy + 14, 78, 30, deep)
    # head with two ears at the right end
    fill_ellipse(cx + 54, cy - 18, 38, 36, head)
    fill_polygon([(cx + 28, cy - 40), (cx + 36, cy - 84), (cx + 64, cy - 44)], head)
    fill_polygon([(cx + 64, cy - 44), (cx + 88, cy - 84), (cx + 96, cy - 34)], head)
    fill_ellipse(cx + 54, cy - 12, 18, 16, deep)
    # tail: a distinct tapered stroke sweeping right then curling down and left
    draw_polyline([(cx + 88, cy + 20), (cx + 126, cy + 24), (cx + 130, cy + 48),
                   (cx + 96, cy + 60), (cx + 44, cy + 58)], body, 16)
    draw_polyline([(cx + 126, cy + 26), (cx + 128, cy + 44), (cx + 96, cy + 54)], deep, 6, 0.6)
    # claw scratches dragged across the press line of the dent lip
    draw_line(cx + 20, cy - 20, cx + 40, cy - 34, cuff, 3, 0.7)
    draw_line(cx + 26, cy - 14, cx + 46, cy - 28, cuff, 3, 0.7)
    # lit rim: near lower edge plus left edge of the body hollow
    draw_arc(cx - 8, cy + 8, 96, 46, 20, 160, cuff, 7, 0.85)
    draw_arc(cx - 8, cy + 8, 92, 42, 190, 330, cuff, 5, 0.5)


def draw_claw_band(x, y, n=3):
    for i in range(n):
        draw_line(x + i * 16, y, x + i * 16 + 44, y - 32, (26, 44, 41), 10)
        draw_line(x + i * 16 + 2, y - 2, x + i * 16 + 44, y - 33, CREAM, 3, 0.95)
        draw_line(x + i * 16 + 37, y - 14, x + i * 16 + 56, y - 30, STUFFING, 5, 0.95)
        draw_line(x + i * 16 + 30, y - 6, x + i * 16 + 44, y - 18, STUFFING, 4, 0.9)


def draw_stuffing(cx, cy, scale=1.0):
    # A bright handful of polyfill bursting out of the scratch band.
    blobs = [(-22, 4, 15), (-4, -8, 17), (14, 2, 16), (28, 12, 12), (0, 12, 14)]
    for dx, dy, r in blobs:
        fill_circle(cx + dx * scale, cy + dy * scale, r * scale, STUFFING)
    for dx, dy, r in [(-10, 0, 7), (8, -2, 6)]:
        fill_circle(cx + dx * scale, cy + dy * scale, r * scale, (252, 245, 222))
    draw_line(cx - 26 * scale, cy + 16 * scale, cx - 34 * scale, cy + 26 * scale, (120, 154, 142), 3)
    draw_line(cx + 22 * scale, cy + 18 * scale, cx + 30 * scale, cy + 28 * scale, (120, 154, 142), 3)


def draw_sofa(rng):
    soft_shadow(505, 795, 415, 56)
    for x in (185, 795):
        fill_polygon([(x, 768), (x + 42, 768), (x + 34, 810), (x + 8, 810)], WOOD_DARK)
    fill_rounded_rect(158, 350, 862, 612, 72, SOFA)
    fill_ellipse(510, 398, 305, 34, SOFA_LIGHT, 0.45)
    fill_rect_alpha(158, 385, 255, 580, SOFA_DEEP, 0.16)
    fill_rect_alpha(770, 385, 862, 580, SOFA_DEEP, 0.16)
    for x in (350, 510, 670):
        draw_polyline([(x, 398), (x - 8, 500), (x, 588)], SOFA_DEEP, 6)
        draw_polyline([(x + 8, 404), (x, 500), (x + 8, 582)], SOFA_LIGHT, 3)
    draw_line(210, 548, 815, 548, SOFA_DEEP, 5)
    for bx in (265, 430, 595, 765):
        for by in (468, 522):
            fill_circle(bx, by, 8, SOFA_DEEP)
            fill_circle(bx - 2, by - 2, 3, SOFA_LIGHT)
    fill_polygon([(282, 472), (405, 446), (430, 568), (306, 594)], PILLOW)
    fill_polygon([(296, 482), (398, 460), (418, 556), (316, 580)], PILLOW_LIGHT)
    fill_circle(358, 520, 10, (160, 114, 52))
    fill_rounded_rect(145, 632, 875, 782, 40, SOFA_DARK)
    fill_rounded_rect(248, 542, 774, 662, 46, SOFA_LIGHT)
    fill_ellipse(510, 566, 250, 26, (142, 176, 164), 0.5)
    draw_line(510, 558, 510, 652, SOFA_DEEP, 6)
    draw_cat_dent(622, 606)
    fill_rounded_rect(108, 468, 268, 782, 58, SOFA_DARK)
    fill_rounded_rect(752, 468, 912, 782, 58, SOFA_DARK)
    for ax in (188, 832):
        fill_ellipse(ax, 494, 70, 27, SOFA_LIGHT)
        fill_ellipse(ax, 488, 48, 16, (142, 176, 164), 0.6)
    draw_polyline([(256, 525), (262, 640), (258, 735)], SOFA_DEEP, 6)
    draw_polyline([(764, 525), (758, 640), (762, 735)], SOFA_DEEP, 6)
    draw_claw_band(300, 720, 4)
    draw_claw_band(372, 736, 3)
    draw_claw_band(590, 720, 3)
    draw_claw_band(176, 660, 3)
    draw_stuffing(400, 700, 1.35)
    draw_stuffing(700, 700, 1.0)
    draw_stuffing(220, 652, 0.95)
    draw_fur_tuft(540, 578, 0.8, CAT, rng)
    draw_fur_tuft(708, 640, 0.7, CAT_CREAM, rng)
    draw_fur_tuft(190, 545, 0.75, CAT, rng)


def draw_cat(rng):
    soft_shadow(865, 948, 158, 37)
    tail = [(958, 828), (982, 905), (938, 960), (838, 976), (762, 952), (744, 916)]
    draw_polyline(tail, CAT_DARK, 31)
    draw_polyline(tail, CAT, 20)
    fill_ellipse(788, 868, 72, 84, CAT_DARK)
    fill_ellipse(942, 868, 72, 84, CAT_DARK)
    fill_ellipse(865, 808, 109, 136, CAT)
    fill_ellipse(865, 752, 83, 96, CAT)
    fill_ellipse(865, 835, 58, 99, CAT_CREAM)
    for sx, sy in ((772, 790), (958, 790), (768, 852), (962, 852)):
        draw_line(sx, sy - 18, sx + (18 if sx < 865 else -18), sy + 22, CAT_STRIPE, 9)
    for lx in (802, 882):
        fill_rounded_rect(lx, 812, lx + 46, 938, 20, CAT_DARK)
        draw_line(lx + 23, 830, lx + 23, 920, CAT, 14)
    for px in (825, 905):
        fill_ellipse(px, 943, 43, 23, CAT)
        fill_ellipse(px, 950, 30, 13, CAT_CREAM)
        for tx in (px - 14, px, px + 14):
            draw_line(tx, 936, tx, 958, CAT_STRIPE, 4)
    fill_polygon([(790, 612), (800, 476), (876, 554)], CAT_DARK)
    fill_polygon([(940, 612), (930, 476), (854, 554)], CAT_DARK)
    fill_polygon([(802, 586), (806, 506), (855, 550)], PINK)
    fill_polygon([(928, 586), (924, 506), (875, 550)], PINK)
    fill_circle(865, 645, 99, CAT)
    fill_ellipse(865, 598, 66, 44, CAT, 0.55)
    fill_polygon([(770, 660), (738, 688), (772, 704), (746, 728), (788, 738)], CAT)
    fill_polygon([(960, 660), (992, 688), (958, 704), (984, 728), (942, 738)], CAT)
    for sx in (820, 865, 910):
        draw_line(sx, 562, sx + (865 - sx) // 6, 604, CAT_STRIPE, 10)
    for sx, sy, ex in ((778, 660, 812), (952, 660, 918)):
        draw_line(sx, sy, ex, sy + 12, CAT_STRIPE, 8)
        draw_line(sx + (6 if sx < 865 else -6), sy + 26, ex, sy + 36, CAT_STRIPE, 7)
    fill_ellipse(832, 704, 41, 30, CAT_CREAM)
    fill_ellipse(898, 704, 41, 30, CAT_CREAM)
    fill_ellipse(865, 716, 37, 27, CAT_CREAM)
    # gaze: pupils slightly off-centre, so the cat looks away from the sofa
    for ex in (828, 902):
        ey = 646 if ex == 828 else 654
        fill_ellipse(ex, ey, 24, 28, (246, 240, 214))
        fill_ellipse(ex, ey, 19, 24, (96, 144, 98))
        fill_ellipse(ex + 2, ey, 7, 19, (24, 20, 18))
        fill_circle(ex - 3, ey - 11, 5, (255, 255, 250))
        draw_arc(ex, ey - 2, 24, 27, 195, 345, CAT_STRIPE, 5)
        draw_arc(ex - 4, ey - 38, 27, 13, 205, 335, CAT_STRIPE, 4)
    fill_polygon([(849, 689), (881, 689), (865, 707)], PINK_DARK)
    draw_line(865, 707, 865, 718, INK, 4)
    draw_arc(850, 716, 15, 11, 15, 170, INK, 4)
    draw_arc(880, 716, 15, 11, 10, 165, INK, 4)
    for side, pts in ((0, [(812, 700), (688, 674)]), (0, [(808, 716), (682, 714)]),
                      (0, [(812, 732), (696, 758)]), (1, [(918, 700), (1018, 674)]),
                      (1, [(922, 716), (1022, 714)]), (1, [(918, 732), (1008, 758)])):
        (x0, y0), (x1, y1) = pts
        draw_line(x0, y0 + 3, x1, y1 + 3, INK, 3)
        draw_line(x0, y0, x1, y1, (252, 246, 228), 3)
    fill_polygon([(824, 748), (844, 786), (859, 758), (873, 792), (889, 760),
                  (906, 748), (882, 732), (848, 732)], CAT_CREAM)
    draw_fur_tuft(772, 700, 0.65, CAT_CREAM, rng)
    draw_fur_tuft(742, 945, 1.15, CAT, rng)
    draw_fur_tuft(985, 965, 0.95, CAT_CREAM, rng)
    draw_fur_tuft(700, 985, 0.8, CAT_DARK, rng)


def finish_image(rng):
    for y in range(H):
        dy = (y - H / 2) / (H / 2)
        for x in range(W):
            dx = (x - W / 2) / (W / 2)
            dist = dx * dx + dy * dy
            factor = 1.0 - 0.17 * max(0.0, dist - 0.5)
            noise = rng.uniform(-5.0, 5.0)
            i = (y * W + x) * 3
            PIX[i] = clamp(PIX[i] * factor + noise)
            PIX[i + 1] = clamp(PIX[i + 1] * factor + noise)
            PIX[i + 2] = clamp(PIX[i + 2] * factor + noise)


def png_chunk(kind, data):
    crc = binascii.crc32(kind + data) & 0xFFFFFFFF
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", crc)


def encode_png():
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw.extend(PIX[y * stride:(y + 1) * stride])
    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + png_chunk(b"IHDR", ihdr)
            + png_chunk(b"IDAT", zlib.compress(bytes(raw), 6))
            + png_chunk(b"IEND", b""))


def main():
    rng = random.Random(20261228)
    draw_background(rng)
    draw_sofa(rng)
    draw_cat(rng)
    finish_image(rng)
    out_dir = os.environ.get("ENTRY_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    data = encode_png()
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as f:
        f.write(data)
    print("wrote %s (%d bytes)" % (path, len(data)))


if __name__ == "__main__":
    main()
