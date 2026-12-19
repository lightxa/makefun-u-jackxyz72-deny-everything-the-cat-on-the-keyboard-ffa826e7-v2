#!/usr/bin/env python3
"""It Sent Itself: a cat caught sprawled on a keyboard, paw on ENTER,
insisting the gibberish message to the boss sent itself.
Pure stdlib rasterizer (supersampled) + PNG writer. No assets, no network.
"""
import os, struct, zlib, math

SS = 2
W = H = 1024
CW, CH = W * SS, H * SS
px = bytearray(CW * CH * 3)

def C(hexs):
    return (int(hexs[1:3], 16), int(hexs[3:5], 16), int(hexs[5:7], 16))

INK    = C("#2b1a12")
ORANGE = C("#f59a3c")
ORANGE_D = C("#d9761f")
CREAM  = C("#fff3e0")
PINK   = C("#ff8fab")
WHITE  = C("#ffffff")
RED    = C("#e63946")
YELLOW = C("#ffd60a")

def _span(y, x0, x1, col, alpha=255):
    if y < 0 or y >= CH:
        return
    x0 = max(0, int(x0)); x1 = min(CW - 1, int(x1))
    if x1 < x0:
        return
    base = (y * CW + x0) * 3
    if alpha == 255:
        px[base:base + (x1 - x0 + 1) * 3] = bytes(col) * (x1 - x0 + 1)
    else:
        a = alpha / 255.0; ia = 1 - a
        r, g, b = col
        for i in range(base, base + (x1 - x0 + 1) * 3, 3):
            px[i]     = int(px[i] * ia + r * a)
            px[i + 1] = int(px[i + 1] * ia + g * a)
            px[i + 2] = int(px[i + 2] * ia + b * a)

def rect(x0, y0, x1, y1, col, alpha=255):
    for y in range(int(y0 * SS), int(y1 * SS) + 1):
        _span(y, x0 * SS, x1 * SS, col, alpha)

def ellipse(cx, cy, rx, ry, col, alpha=255):
    for yy in range(int((cy - ry) * SS), int((cy + ry) * SS) + 1):
        t = (yy / SS - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        _span(yy, (cx - dx) * SS, (cx + dx) * SS, col, alpha)

def ring(cx, cy, rx, ry, col, wdt=7, fill=None):
    """Ellipse with outline: outer ink, inner fill (drawn in one pass pair)."""
    ellipse(cx, cy, rx, ry, col)
    if fill is not None:
        ellipse(cx, cy, rx - wdt, ry - wdt, fill)

def polygon(points, col, alpha=255):
    ys = [p[1] for p in points]
    for yy in range(int(min(ys) * SS), int(max(ys) * SS) + 1):
        y = yy / SS
        nodes = []
        n = len(points)
        for i in range(n):
            x1, y1 = points[i]; x2, y2 = points[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            _span(yy, nodes[i] * SS, nodes[i + 1] * SS, col, alpha)

def line(x0, y0, x1, y1, col, wdt=6, alpha=255):
    steps = max(2, int(math.hypot(x1 - x0, y1 - y0) * SS))
    for i in range(steps + 1):
        t = i / steps
        ellipse(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, wdt / 2, wdt / 2, col, alpha)

def rrect(x0, y0, x1, y1, r, col, alpha=255):
    rect(x0 + r, y0, x1 - r, y1, col, alpha)
    rect(x0, y0 + r, x1, y1 - r, col, alpha)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r), (x0 + r, y1 - r), (x1 - r, y1 - r)):
        ellipse(cx, cy, r, r, col, alpha)

def rrect_outline(x0, y0, x1, y1, r, col, fill, wdt=7):
    rrect(x0, y0, x1, y1, r, col)
    rrect(x0 + wdt, y0 + wdt, x1 - wdt, y1 - wdt, max(2, r - wdt), fill)

# ---- 5x7 pixel font (fits the computer theme, no font files needed) ----
FONT = {
 'A':["01110","10001","10001","11111","10001","10001","10001"],
 'B':["11110","10001","10001","11110","10001","10001","11110"],
 'C':["01110","10001","10000","10000","10000","10001","01110"],
 'D':["11100","10010","10001","10001","10001","10010","11100"],
 'E':["11111","10000","10000","11110","10000","10000","11111"],
 'F':["11111","10000","10000","11110","10000","10000","10000"],
 'G':["01110","10001","10000","10111","10001","10001","01111"],
 'H':["10001","10001","10001","11111","10001","10001","10001"],
 'I':["01110","00100","00100","00100","00100","00100","01110"],
 'J':["00111","00010","00010","00010","00010","10010","01100"],
 'K':["10001","10010","10100","11000","10100","10010","10001"],
 'L':["10000","10000","10000","10000","10000","10000","11111"],
 'M':["10001","11011","10101","10101","10001","10001","10001"],
 'N':["10001","11001","10101","10011","10001","10001","10001"],
 'O':["01110","10001","10001","10001","10001","10001","01110"],
 'P':["11110","10001","10001","11110","10000","10000","10000"],
 'Q':["01110","10001","10001","10001","10101","10010","01101"],
 'R':["11110","10001","10001","11110","10100","10010","10001"],
 'S':["01111","10000","10000","01110","00001","00001","11110"],
 'T':["11111","00100","00100","00100","00100","00100","00100"],
 'U':["10001","10001","10001","10001","10001","10001","01110"],
 'V':["10001","10001","10001","10001","10001","01010","00100"],
 'W':["10001","10001","10001","10101","10101","10101","01010"],
 'X':["10001","01010","00100","00100","00100","01010","10001"],
 'Y':["10001","01010","00100","00100","00100","00100","00100"],
 'Z':["11111","00001","00010","00100","01000","10000","11111"],
 '0':["01110","10001","10011","10101","11001","10001","01110"],
 '1':["00100","01100","00100","00100","00100","00100","01110"],
 '2':["01110","10001","00001","00110","01000","10000","11111"],
 '3':["11111","00010","00100","00010","00001","10001","01110"],
 '4':["00010","00110","01010","10010","11111","00010","00010"],
 '5':["11111","10000","11110","00001","00001","10001","01110"],
 '6':["00110","01000","10000","11110","10001","10001","01110"],
 '7':["11111","00001","00010","00100","01000","01000","01000"],
 '8':["01110","10001","10001","01110","10001","10001","01110"],
 '9':["01110","10001","10001","01111","00001","00010","01100"],
 '!':["00100","00100","00100","00100","00100","00000","00100"],
 '?':["01110","10001","00001","00110","00100","00000","00100"],
 ';':["00000","00100","00000","00000","00100","00100","01000"],
 ',':["00000","00000","00000","00000","00100","00100","01000"],
 '.':["00000","00000","00000","00000","00000","00000","00100"],
 ':':["00000","00100","00000","00000","00000","00100","00000"],
 "'":["00100","00100","01000","00000","00000","00000","00000"],
 '-':["00000","00000","00000","01110","00000","00000","00000"],
 ' ':["00000"]*7,
}
def text(x, y, s, col, scale=6):
    cx = x
    for ch in s.upper():
        glyph = FONT.get(ch, FONT[' '])
        for row_i, row in enumerate(glyph):
            for col_i, bit in enumerate(row):
                if bit == '1':
                    rect(cx + col_i * scale, y + row_i * scale,
                         cx + (col_i + 1) * scale - 1, y + (row_i + 1) * scale - 1, col)
        cx += 6 * scale
    return cx - x

def text_w(s, scale):
    return len(s) * 6 * scale - scale

# ================= scene =================
# background: deep teal wall gradient + desk
top, bot = C("#123a4a"), C("#0a2432")
for y in range(0, 700):
    t = y / 700
    col = tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3))
    rect(0, y, W, y + 1, col)
rect(0, 700, W, H, C("#7a4a2b"))
rect(0, 700, W, 716, C("#96603a"))
for i in range(6):  # desk plank lines
    line(0, 760 + i * 48, W, 752 + i * 48, C("#5f3820"), 3, 120)
# wall sparkles
for (sx, sy) in [(60,120),(950,90),(900,560),(70,600),(980,300),(40,330)]:
    line(sx-14, sy, sx+14, sy, YELLOW, 5, 160)
    line(sx, sy-14, sx, sy+14, YELLOW, 5, 160)

# ---- monitor ----
ellipse(512, 500, 430, 60, C("#000000"), 70)          # glow/shadow pool
rrect_outline(86, 46, 938, 478, 34, INK, C("#22303c"), 8)
rrect(112, 72, 912, 428, 18, C("#c9f4ff"))
rrect(112, 72, 912, 428, 18, C("#8fe3ff"), 60)
rect(112, 72, 912, 128, C("#1d6f8e"))                  # mail header bar
text(140, 86, "TO: BOSS", WHITE, 5)
ellipse(862, 100, 17, 17, RED); ellipse(812, 100, 17, 17, YELLOW)
GREEN = C("#0b7a43")
text(140, 152, "ASDFGHJKL;;;;", GREEN, 9)
text(140, 232, "QWERTYUIOP!!!!", GREEN, 9)
text(140, 312, "ZXCVBNM,,,", GREEN, 9)
rect(140 + text_w("ZXCVBNM,,,", 9) + 14, 312, 140 + text_w("ZXCVBNM,,,", 9) + 58, 375, GREEN)  # cursor
# SENT stamp
rrect_outline(668, 316, 904, 414, 14, RED, C("#ffe3e6"), 9)
text(686, 340, "SENT!", RED, 7)
# monitor stand
polygon([(452,478),(572,478),(606,540),(418,540)], C("#22303c"))
rrect(392, 532, 632, 562, 14, C("#22303c"))

# ---- keyboard (perspective trapezoid, cat sprawls over it) ----
polygon([(52,742),(972,742),(1006,992),(18,992)], INK)
polygon([(66,756),(958,756),(990,978),(34,978)], C("#33424f"))
key_cols = [C("#e8eef2"), C("#d5dee6"), C("#c3d0db")]
for row in range(4):
    y0 = 772 + row * 52; y1 = y0 + 40
    inset0 = 84 - row * 8; inset1 = 84 - (row + 1) * 8
    n = 13
    for k in range(n):
        t0, t1 = k / n, (k + 1) / n
        xa = inset0 + (W - 2 * inset0) * t0 + 4
        xb = inset0 + (W - 2 * inset0) * t1 - 4
        xc = inset1 + (W - 2 * inset1) * t1 - 4
        xd = inset1 + (W - 2 * inset1) * t0 + 4
        polygon([(xa, y0), (xb, y0), (xc, y1), (xd, y1)], key_cols[(row + k) % 3])
# glowing ENTER key, bottom right (the crime scene)
ellipse(846, 912, 156, 72, RED, 90)
rrect_outline(726, 858, 966, 964, 16, INK, RED, 7)
text(764, 916, "ENTER", WHITE, 6)

# ---- tail curling up on the right ----
for i in range(26):
    t = i / 25
    tx = 760 + 150 * math.sin(t * 2.4)
    ty = 830 - 300 * t
    ellipse(tx, ty, 44 - 12 * t, 44 - 12 * t, INK)
for i in range(26):
    t = i / 25
    tx = 760 + 150 * math.sin(t * 2.4)
    ty = 830 - 300 * t
    col = ORANGE_D if (i // 4) % 2 else ORANGE
    ellipse(tx, ty, 36 - 11 * t, 36 - 11 * t, col)
ellipse(760 + 150 * math.sin(2.4), 530, 30, 30, CREAM)

# ---- cat body sprawled across the keys ----
ring(452, 832, 336, 150, INK, 9, ORANGE)
ellipse(452, 882, 232, 88, CREAM)                      # belly
for sx in (210, 300, 610, 690):                        # back stripes
    line(sx, 716, sx - 18, 786, ORANGE_D, 17)

# ---- head: huge, caught, innocent ----
# ears
for (pts, inner) in [([(268,470),(300,300),(430,404)], [(306,436),(324,348),(396,404)]),
                     ([(668,470),(636,300),(506,404)], [(630,436),(612,348),(540,404)])]:
    polygon(pts, INK)
    cx = sum(p[0] for p in pts) / 3; cy = sum(p[1] for p in pts) / 3
    polygon([(cx + (p[0]-cx)*0.86, cy + (p[1]-cy)*0.86) for p in pts], ORANGE)
    polygon(inner, PINK)
ring(468, 572, 238, 212, INK, 9, ORANGE)
# forehead stripes
for sx in (392, 468, 544):
    line(sx, 392, sx, 452, ORANGE_D, 19)
# cheeks / muzzle
ellipse(468, 676, 152, 92, CREAM)
ellipse(330, 640, 62, 44, PINK, 110)
ellipse(606, 640, 62, 44, PINK, 110)
# raised innocent eyebrows
line(318, 462, 404, 440, INK, 13)
line(532, 440, 618, 462, INK, 13)
# huge wide eyes staring at the viewer
for ex in (368, 568):
    ring(ex, 552, 66, 84, INK, 7, WHITE)
    ellipse(ex + 10, 540, 30, 44, INK)
    ellipse(ex + 22, 516, 13, 17, WHITE)
    ellipse(ex - 6, 566, 7, 9, WHITE)
# nose + tiny shocked "o" mouth
polygon([(440,640),(496,640),(468,672)], PINK)
line(440, 640, 496, 640, INK, 6); line(496, 640, 468, 672, INK, 6); line(468, 672, 440, 640, INK, 6)
ring(468, 712, 27, 33, INK, 6, C("#7a2e35"))
ellipse(468, 728, 15, 12, PINK)
# whiskers
for (x0,y0,x1,y1) in [(318,656,168,624),(318,684,176,692),(318,710,196,756),
                      (618,656,768,624),(618,684,760,692),(618,710,740,756)]:
    line(x0, y0, x1, y1, INK, 6)
# sweat drops: caught!
for (dx, dy) in [(736, 452), (792, 512)]:
    polygon([(dx, dy-52),(dx-26, dy+16),(dx+26, dy+16)], C("#57c7ff"))
    ellipse(dx, dy+18, 27, 27, C("#57c7ff"))
    ellipse(dx-9, dy+8, 8, 12, WHITE)

# ---- raised paw: the universal "stop, not me" denial gesture ----
line(268, 820, 168, 700, INK, 104)
line(268, 820, 168, 700, ORANGE, 86)
ring(152, 664, 78, 86, INK, 8, CREAM)
ellipse(152, 692, 36, 30, PINK)                        # main pad
for (tx, ty) in [(104,628),(140,612),(178,612),(206,632)]:
    ellipse(tx, ty, 17, 22, PINK)

# ---- other paw planted squarely on ENTER ----
line(640, 838, 828, 884, INK, 96)
line(640, 838, 828, 884, ORANGE, 78)
line(706, 832, 724, 884, ORANGE_D, 15)
line(764, 848, 782, 898, ORANGE_D, 15)
ring(856, 890, 72, 48, INK, 8, ORANGE)
for tx in (812, 852, 892):
    line(tx, 860, tx, 888, INK, 7)
# impact marks around the pressed key
for (x0,y0,x1,y1) in [(742,820,712,782),(852,806,852,760),(962,820,992,782)]:
    line(x0, y0, x1, y1, YELLOW, 14)

# ---- speech bubble: the denial ----
polygon([(268,522),(336,578),(236,568)], INK)
polygon([(266,514),(324,568),(244,560)], WHITE)
rrect_outline(16, 414, 308, 540, 32, INK, WHITE, 8)
text(42, 438, "IT SENT", INK, 6)
text(42, 486, "ITSELF!", RED, 6)

# ================= write PNG =================
def write_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        r0 = (2 * y) * CW * 3; r1 = (2 * y + 1) * CW * 3
        for x in range(W):
            i0 = r0 + 6 * x; i1 = r1 + 6 * x
            raw += bytes((
                (px[i0] + px[i0+3] + px[i1] + px[i1+3]) // 4,
                (px[i0+1] + px[i0+4] + px[i1+1] + px[i1+4]) // 4,
                (px[i0+2] + px[i0+5] + px[i1+2] + px[i1+5]) // 4,
            ))
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff)
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)

def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    try:
        os.makedirs(out_dir, exist_ok=True)
    except OSError:
        out_dir = "output"
        os.makedirs(out_dir, exist_ok=True)
    write_png(os.path.join(out_dir, "entry.png"))

if __name__ == "__main__":
    main()
