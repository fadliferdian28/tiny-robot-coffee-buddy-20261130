# Tiny Robot Coffee Buddy — draws one 1024x1024 PNG of a cute robot holding coffee.
# Stdlib only (struct + zlib). Writes directly to /output/entry.png. Deterministic.
import math
import os
import struct
import zlib

W, H = 1024, 1024

# --- palette ---
CREAM_TOP = (255, 238, 214)
CREAM_BOT = (255, 214, 170)
GLOW = (255, 226, 160)
TEAL = (69, 179, 154)
TEAL_DARK = (44, 122, 103)
TEAL_LIGHT = (120, 205, 183)
CORAL = (255, 107, 94)
BROWN = (107, 66, 38)
DARK = (38, 50, 56)
WHITE = (255, 255, 255)
BLUSH = (255, 179, 167)
YELLOW = (255, 209, 102)
SHADOW = (138, 109, 75)


def new_canvas():
    return bytearray(W * H * 3)


def set_px(buf, x, y, col):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        buf[i], buf[i + 1], buf[i + 2] = col


def blend_px(buf, x, y, col, alpha):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        buf[i] = int(buf[i] * (1 - alpha) + col[0] * alpha)
        buf[i + 1] = int(buf[i + 1] * (1 - alpha) + col[1] * alpha)
        buf[i + 2] = int(buf[i + 2] * (1 - alpha) + col[2] * alpha)


def disc(buf, cx, cy, r, col):
    r2 = r * r
    for y in range(max(0, cy - r), min(H, cy + r + 1)):
        dy = y - cy
        dx = int(math.sqrt(max(0, r2 - dy * dy)))
        base = (y * W + max(0, cx - dx)) * 3
        for x in range(max(0, cx - dx), min(W, cx + dx + 1)):
            buf[base], buf[base + 1], buf[base + 2] = col
            base += 3


def disc_alpha(buf, cx, cy, r, col, alpha):
    r2 = r * r
    for y in range(max(0, cy - r), min(H, cy + r + 1)):
        dy = y - cy
        dx = int(math.sqrt(max(0, r2 - dy * dy)))
        for x in range(max(0, cx - dx), min(W, cx + dx + 1)):
            blend_px(buf, x, y, col, alpha)


def ellipse(buf, cx, cy, rx, ry, col):
    for y in range(max(0, cy - ry), min(H, cy + ry + 1)):
        t = (y - cy) / ry
        dx = int(rx * math.sqrt(max(0.0, 1.0 - t * t)))
        base = (y * W + max(0, cx - dx)) * 3
        for x in range(max(0, cx - dx), min(W, cx + dx + 1)):
            buf[base], buf[base + 1], buf[base + 2] = col
            base += 3


def ellipse_alpha(buf, cx, cy, rx, ry, col, alpha):
    for y in range(max(0, cy - ry), min(H, cy + ry + 1)):
        t = (y - cy) / ry
        dx = int(rx * math.sqrt(max(0.0, 1.0 - t * t)))
        for x in range(max(0, cx - dx), min(W, cx + dx + 1)):
            blend_px(buf, x, y, col, alpha)


def rrect(buf, x0, y0, x1, y1, rad, col):
    # Fill a rounded rectangle via scanlines.
    for y in range(max(0, y0), min(H, y1 + 1)):
        if y < y0 + rad:
            dy = (y0 + rad) - y
            dx = int(math.sqrt(max(0, rad * rad - dy * dy)))
            lo, hi = x0 + rad - dx, x1 - rad + dx
        elif y > y1 - rad:
            dy = y - (y1 - rad)
            dx = int(math.sqrt(max(0, rad * rad - dy * dy)))
            lo, hi = x0 + rad - dx, x1 - rad + dx
        else:
            lo, hi = x0, x1
        lo = max(0, lo)
        hi = min(W - 1, hi)
        base = (y * W + lo) * 3
        for x in range(lo, hi + 1):
            buf[base], buf[base + 1], buf[base + 2] = col
            base += 3


def thick_line(buf, x0, y0, x1, y1, w, col):
    n = max(2, int(math.hypot(x1 - x0, y1 - y0) / max(1, w // 3)) + 1)
    for i in range(n + 1):
        t = i / n
        disc(buf, int(x0 + (x1 - x0) * t), int(y0 + (y1 - y0) * t), w // 2, col)


def arc(buf, cx, cy, r, a0, a1, w, col):
    steps = max(8, int(r * abs(a1 - a0) / max(1, w // 2)))
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        disc(buf, int(cx + r * math.cos(a)), int(cy + r * math.sin(a)), w // 2, col)


def draw():
    buf = new_canvas()
    # Background: warm vertical gradient, cream to amber.
    for y in range(H):
        t = y / (H - 1)
        r = int(CREAM_TOP[0] * (1 - t) + CREAM_BOT[0] * t)
        g = int(CREAM_TOP[1] * (1 - t) + CREAM_BOT[1] * t)
        b = int(CREAM_TOP[2] * (1 - t) + CREAM_BOT[2] * t)
        base = y * W * 3
        for x in range(W):
            buf[base], buf[base + 1], buf[base + 2] = r, g, b
            base += 3
    # Soft glow disc behind the robot.
    disc_alpha(buf, 512, 470, 430, GLOW, 0.55)
    disc_alpha(buf, 512, 470, 340, GLOW, 0.35)
    # Floor shadow (grounds the robot).
    ellipse_alpha(buf, 512, 898, 260, 26, SHADOW, 0.28)

    # Antenna (behind the head).
    thick_line(buf, 512, 200, 512, 118, 10, TEAL_DARK)
    disc(buf, 512, 106, 20, CORAL)
    disc(buf, 508, 100, 6, WHITE)

    # Body: dark outline then teal fill.
    rrect(buf, 318, 476, 706, 884, 92, TEAL_DARK)
    rrect(buf, 326, 484, 698, 876, 86, TEAL)
    # Belly patch.
    ellipse(buf, 512, 660, 150, 120, TEAL_LIGHT)

    # Head: dark outline then teal fill.
    disc(buf, 512, 372, 196, TEAL_DARK)
    disc(buf, 512, 372, 188, TEAL)

    # Arms reaching in to hold the cup (outline then fill).
    thick_line(buf, 348, 660, 452, 726, 38, TEAL_DARK)
    thick_line(buf, 676, 660, 572, 726, 38, TEAL_DARK)
    thick_line(buf, 348, 660, 452, 726, 28, TEAL)
    thick_line(buf, 676, 660, 572, 726, 28, TEAL)

    # Cup: saucer, body, coffee, handle.
    ellipse(buf, 512, 812, 98, 17, CORAL)
    rrect(buf, 440, 698, 584, 802, 20, (230, 220, 205))
    rrect(buf, 448, 706, 576, 794, 16, (255, 247, 236))
    rrect(buf, 448, 736, 576, 762, 8, CORAL)
    ellipse(buf, 512, 706, 62, 14, BROWN)
    ellipse(buf, 512, 704, 54, 11, (139, 90, 43))
    arc(buf, 594, 748, 32, -1.35, 1.35, 14, TEAL_DARK)
    arc(buf, 592, 748, 30, -1.25, 1.25, 11, (255, 247, 236))
    # Hands gripping the cup sides (drawn after the cup so they read as holding it).
    disc(buf, 446, 746, 21, TEAL_DARK)
    disc(buf, 578, 746, 21, TEAL_DARK)
    disc(buf, 446, 746, 16, TEAL)
    disc(buf, 578, 746, 16, TEAL)

    # Face: big eyes, smile, blush.
    for ex in (428, 596):
        disc(buf, ex, 350, 46, WHITE)
        disc(buf, ex, 352, 21, DARK)
        disc(buf, ex + 8, 342, 9, WHITE)
    arc(buf, 512, 452, 56, math.radians(25), math.radians(155), 8, DARK)
    disc_alpha(buf, 366, 444, 28, BLUSH, 0.85)
    disc_alpha(buf, 658, 444, 28, BLUSH, 0.85)

    # Steam: three wavy lines rising from the coffee.
    for cx in (470, 512, 554):
        for i in range(46):
            y = 688 - i * 3
            x = int(cx + 13 * math.sin(i / 7.0))
            disc_alpha(buf, x, y, 4, WHITE, 0.5)
    return buf


def chunk(typ, data):
    return (struct.pack('>I', len(data)) + typ + data +
            struct.pack('>I', zlib.crc32(typ + data) & 0xffffffff))


def write_png(buf):
    rows = b''.join(b'\x00' + bytes(buf[y * W * 3:(y + 1) * W * 3]) for y in range(H))
    ihdr = struct.pack('>IIBBBBB', W, H, 8, 2, 0, 0, 0)
    png = (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', ihdr) +
           chunk(b'IDAT', zlib.compress(rows, 6)) + chunk(b'IEND', b''))
    out_dir = os.environ.get('MAKEFUN_OUTPUT_DIR', '/output')
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, 'entry.png'), 'wb') as f:
        f.write(png)
    return len(png)


def main():
    size = write_png(draw())
    print('wrote entry.png', size, 'bytes')


if __name__ == '__main__':
    main()
