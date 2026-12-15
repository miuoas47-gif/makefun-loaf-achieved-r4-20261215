#!/usr/bin/env python3
"""Loaf Achieved: a flour-dusted robot hoists its first lopsided sourdough.

Pure Python standard library. The picture is drawn into an in-memory RGB
buffer with hand-written shape helpers, then encoded as a PNG by hand
(zlib + struct, explicit IHDR/IDAT/IEND chunks and CRCs).
Deterministic: identical bytes on every run.
"""
import os
import struct
import zlib

W = H = 1024

# Warm bakery palette (RGB tuples).
CREAM = (253, 240, 214)
PEACH = (250, 214, 165)
APRICOT = (247, 183, 120)
FLOOR = (196, 128, 82)
FLOOR_DARK = (164, 99, 60)
RUG = (214, 90, 74)
RUG_LIGHT = (236, 140, 108)
TEAL = (46, 140, 140)
TEAL_DARK = (30, 100, 106)
TEAL_LIGHT = (110, 190, 182)
STEEL = (150, 170, 178)
STEEL_DARK = (92, 112, 122)
FACE = (255, 248, 230)
INK = (43, 36, 40)
CRUST = (196, 116, 44)
CRUST_DARK = (146, 76, 28)
CRUST_LIGHT = (232, 164, 84)
SCORE = (250, 226, 178)
FLOUR = (255, 252, 244)
FLOUR_SHADE = (238, 226, 204)
BLUSH = (244, 140, 130)
GOLD = (250, 196, 70)
RED = (208, 70, 60)
WOOD = (150, 96, 56)
WHEAT = (224, 170, 80)


class Canvas:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.buf = bytearray(w * h * 3)

    def px(self, x, y, color, alpha=255):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            if alpha >= 255:
                self.buf[i:i + 3] = bytes(color)
            elif alpha > 0:
                inv = 255 - alpha
                self.buf[i] = (color[0] * alpha + self.buf[i] * inv) // 255
                self.buf[i + 1] = (color[1] * alpha + self.buf[i + 1] * inv) // 255
                self.buf[i + 2] = (color[2] * alpha + self.buf[i + 2] * inv) // 255

    def rect(self, x0, y0, x1, y1, color, alpha=255):
        for y in range(max(0, y0), min(self.h, y1)):
            for x in range(max(0, x0), min(self.w, x1)):
                self.px(x, y, color, alpha)

    def ellipse(self, cx, cy, rx, ry, color, alpha=255):
        if rx <= 0 or ry <= 0:
            return
        for y in range(cy - ry, cy + ry + 1):
            dy = (y - cy) / ry
            if dy * dy > 1:
                continue
            span = int(rx * (1 - dy * dy) ** 0.5)
            for x in range(cx - span, cx + span + 1):
                self.px(x, y, color, alpha)

    def circle(self, cx, cy, r, color, alpha=255):
        self.ellipse(cx, cy, r, r, color, alpha)

    def ring(self, cx, cy, r, thick, color, alpha=255):
        self.circle(cx, cy, r, color, alpha)
        # Caller paints the hole; here we just outline by shrinking alpha ring.
        for y in range(cy - r, cy + r + 1):
            for x in range(cx - r, cx + r + 1):
                d = ((x - cx) ** 2 + (y - cy) ** 2) ** 0.5
                if r - thick < d <= r:
                    self.px(x, y, color, alpha)

    def rounded_rect(self, x0, y0, x1, y1, rad, color, alpha=255):
        rad = min(rad, (x1 - x0) // 2, (y1 - y0) // 2)
        self.rect(x0 + rad, y0, x1 - rad, y1, color, alpha)
        self.rect(x0, y0 + rad, x1, y1 - rad, color, alpha)
        for cx, cy in ((x0 + rad, y0 + rad), (x1 - rad - 1, y0 + rad),
                       (x0 + rad, y1 - rad - 1), (x1 - rad - 1, y1 - rad - 1)):
            self.circle(cx, cy, rad, color, alpha)

    def line(self, x0, y0, x1, y1, thick, color, alpha=255):
        dist = max(1, int(((x1 - x0) ** 2 + (y1 - y0) ** 2) ** 0.5))
        r = max(1, thick // 2)
        for i in range(dist + 1):
            t = i / dist
            self.circle(int(x0 + (x1 - x0) * t), int(y0 + (y1 - y0) * t),
                        r, color, alpha)

    def polygon(self, pts, color, alpha=255):
        ys = [p[1] for p in pts]
        for y in range(min(ys), max(ys) + 1):
            nodes = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    nodes.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                for x in range(int(nodes[i]), int(nodes[i + 1]) + 1):
                    self.px(x, y, color, alpha)

    def star(self, cx, cy, r, color, alpha=255):
        pts = []
        for i in range(8):
            ang = i * 3.141592653589793 / 4
            rad = r if i % 2 == 0 else r * 0.38
            pts.append((int(cx + rad * _cos(ang)), int(cy + rad * _sin(ang))))
        self.polygon(pts, color, alpha)

    def heart(self, cx, cy, s, color, alpha=255):
        self.circle(cx - s // 2, cy - s // 4, s // 2, color, alpha)
        self.circle(cx + s // 2, cy - s // 4, s // 2, color, alpha)
        self.polygon([(cx - s, cy - s // 8), (cx + s, cy - s // 8),
                      (cx, cy + s)], color, alpha)


def _sin(a):
    # Tiny deterministic trig via Taylor on reduced angle (avoids math import
    # surprises none; math is stdlib too, but this keeps it self-contained).
    import math
    return math.sin(a)


def _cos(a):
    import math
    return math.cos(a)


class Lcg:
    """Deterministic pseudo-random source for flour speckles."""
    def __init__(self, seed):
        self.state = seed & 0x7FFFFFFF

    def next(self, lo, hi):
        self.state = (self.state * 1103515245 + 12345) & 0x7FFFFFFF
        return lo + self.state % (hi - lo + 1)


def draw():
    c = Canvas(W, H)
    rng = Lcg(20261215)

    # --- backdrop: warm gradient wall, big sun disc, floor boards, rug ---
    for y in range(H):
        t = y / H
        col = tuple(int(CREAM[i] + (PEACH[i] - CREAM[i]) * t) for i in range(3))
        c.rect(0, y, W, y + 1, col)
    c.circle(512, 430, 360, APRICOT, 90)
    c.circle(512, 430, 300, (252, 205, 150), 110)
    c.rect(0, 820, W, H, FLOOR)
    for i, y in enumerate(range(820, H, 52)):
        c.rect(0, y, W, y + 6, FLOOR_DARK)
        offset = 140 if i % 2 else 420
        c.rect(offset, y, offset + 6, min(H, y + 52), FLOOR_DARK)
        c.rect(offset + 512, y, offset + 518, min(H, y + 52), FLOOR_DARK)
    c.ellipse(512, 912, 420, 86, RUG)
    c.ellipse(512, 912, 356, 66, RUG_LIGHT)
    c.ellipse(512, 912, 290, 48, RUG)

    # Bunting across the top for a little celebration.
    c.line(-10, 60, 512, 150, 7, STEEL_DARK)
    c.line(512, 150, 1034, 60, 7, STEEL_DARK)
    flag_cols = [RUG, GOLD, TEAL_LIGHT, BLUSH, CRUST_LIGHT]
    for i in range(9):
        t = (i + 0.5) / 9
        x = int(-10 + 1044 * t)
        y = int(60 + 90 * (1 - abs(2 * t - 1)) ** 1.2)
        c.polygon([(x - 34, y), (x + 34, y), (x, y + 74)], flag_cols[i % 5])

    # Flour sacks flanking the scene.
    for sx in (58, 842):
        c.rounded_rect(sx, 724, sx + 124, 884, 34, FLOUR_SHADE)
        c.rounded_rect(sx + 10, 734, sx + 114, 874, 28, FACE)
        c.rect(sx + 10, 764, sx + 114, 780, RUG)
        c.heart(sx + 62, 824, 26, WHEAT)
        c.ellipse(sx + 62, 730, 44, 18, FLOUR)

    # --- flour spill the robot is about to slip on ---
    c.ellipse(660, 920, 240, 44, FLOUR)
    c.ellipse(560, 940, 180, 34, FLOUR_SHADE)
    c.ellipse(770, 905, 130, 30, FLOUR)
    for _ in range(90):
        c.circle(rng.next(430, 920), rng.next(870, 975), rng.next(2, 7), FLOUR)

    # Rolling pin rolling away to the right, motion arcs behind it.
    for r in (58, 84, 110):
        for a_deg in range(150, 231, 6):
            import math
            a = math.radians(a_deg)
            c.circle(int(838 + r * math.cos(a)), int(902 + r * 0.55 * math.sin(a)),
                     5, STEEL_DARK, 150)

    # --- robot, leaning back proudly (parts offset for a comic tilt) ---
    # Legs: one planted, one skidding forward on the flour.
    c.line(452, 760, 430, 862, 54, STEEL_DARK)
    c.line(560, 760, 676, 850, 54, STEEL_DARK)
    c.ellipse(420, 880, 74, 30, TEAL_DARK)          # planted foot
    c.ellipse(420, 868, 74, 24, TEAL)
    c.ellipse(712, 862, 78, 30, TEAL_DARK)          # skidding foot, toe up
    c.ellipse(724, 848, 70, 24, TEAL)
    c.circle(786, 836, 26, TEAL)                    # toe tip kicked up
    # Skid streaks in the flour.
    for i in range(4):
        c.line(600 + i * 8, 896 + i * 14, 716 + i * 8, 884 + i * 14, 7, FLOUR_SHADE)

    # Body: big rounded teal torso.
    c.rounded_rect(336, 512, 648, 800, 84, TEAL_DARK)
    c.rounded_rect(352, 528, 632, 784, 72, TEAL)
    c.ellipse(440, 600, 120, 90, TEAL_LIGHT, 120)   # sheen
    # Apron with a heart pocket.
    c.polygon([(412, 606), (580, 606), (612, 782), (382, 782)], FACE)
    c.line(412, 606, 580, 606, 12, BLUSH)
    c.heart(496, 700, 44, RED)
    c.line(400, 770, 594, 770, 8, FLOUR_SHADE)
    # Flour handprint smears on the apron.
    for hx, hy in ((436, 656), (560, 742)):
        c.circle(hx, hy, 17, FLOUR, 200)
        for dx, dy in ((-20, -16), (-7, -24), (7, -24), (20, -14)):
            c.circle(hx + dx, hy + dy, 7, FLOUR, 200)
    # Chest dial.
    c.circle(496, 560, 30, GOLD)
    c.circle(496, 560, 21, FACE)
    c.line(496, 560, 510, 546, 7, RED)
    c.circle(496, 560, 6, INK)

    # Arms raised high, hoisting the loaf overhead.
    c.line(380, 580, 292, 420, 58, STEEL_DARK)      # left upper arm
    c.line(292, 420, 356, 300, 50, STEEL)           # left forearm up
    c.line(612, 580, 716, 430, 58, STEEL_DARK)      # right upper arm
    c.line(716, 430, 664, 306, 50, STEEL)           # right forearm up
    c.circle(380, 580, 40, TEAL_DARK)
    c.circle(612, 580, 40, TEAL_DARK)
    c.circle(292, 420, 32, GOLD)
    c.circle(716, 430, 32, GOLD)

    # Head, tilted up toward the loaf in wonder.
    c.rounded_rect(356, 300, 640, 540, 76, STEEL_DARK)
    c.rounded_rect(372, 316, 624, 524, 64, STEEL)
    c.rounded_rect(398, 344, 598, 500, 54, FACE)
    # Ears / side dials.
    c.circle(356, 430, 34, GOLD)
    c.circle(640, 430, 34, GOLD)
    c.circle(356, 430, 16, RED)
    c.circle(640, 430, 16, RED)
    # Antenna with a flour puff on top.
    c.line(498, 316, 498, 252, 14, STEEL_DARK)
    c.circle(498, 240, 24, RED)
    c.circle(486, 228, 16, FLOUR)
    c.circle(512, 222, 13, FLOUR)
    c.circle(498, 210, 11, FLOUR)
    # One huge shining eye gazing up, one happy squeezed-shut eye.
    c.ellipse(462, 420, 40, 50, INK)
    c.circle(448, 398, 13, FLOUR)
    c.circle(478, 440, 7, FLOUR)
    for a_deg in range(200, 341, 8):                # closed happy eye (arc)
        import math
        a = math.radians(a_deg)
        c.circle(int(556 + 34 * math.cos(a)), int(428 + 30 * math.sin(a)), 8, INK)
    # Raised brow, blush, open delighted mouth.
    c.line(424, 356, 502, 344, 10, INK)
    c.ellipse(424, 468, 30, 17, BLUSH, 210)
    c.ellipse(580, 468, 30, 17, BLUSH, 210)
    c.ellipse(502, 472, 34, 26, INK)
    c.ellipse(502, 484, 24, 13, RED)
    c.ellipse(502, 458, 34, 12, FACE)
    # Flour dusting across the head.
    for _ in range(46):
        c.circle(rng.next(380, 620), rng.next(320, 520), rng.next(2, 6), FLOUR, 190)
    c.ellipse(420, 340, 52, 20, FLOUR, 170)
    c.ellipse(596, 356, 40, 16, FLOUR, 170)

    # --- the lopsided sourdough, hoisted like a trophy ---
    # Shadow side first, then the proud bulging top.
    c.ellipse(512, 240, 222, 122, CRUST_DARK)
    c.ellipse(500, 218, 222, 126, CRUST)
    c.ellipse(424, 176, 138, 92, CRUST)             # tall lopsided shoulder
    c.ellipse(636, 214, 112, 78, CRUST)             # lower slumped side
    c.ellipse(438, 166, 112, 62, CRUST_LIGHT, 170)
    c.ellipse(620, 202, 80, 44, CRUST_LIGHT, 140)
    # A goofy ear flap curling up on the tall side.
    # Scoring slashes opening pale.
    for sx, sy, ln in ((400, 172, 84), (512, 150, 96), (614, 186, 76)):
        c.line(sx - ln // 2, sy + 16, sx + ln // 2, sy - 16, 26, SCORE)
        c.line(sx - ln // 2, sy + 16, sx + ln // 2, sy - 16, 10, FLOUR)
    # Flour dusting on the crust.
    for _ in range(70):
        x = rng.next(300, 724)
        y = rng.next(130, 300)
        if ((x - 500) / 235) ** 2 + ((y - 228) / 108) ** 2 < 0.92:
            c.circle(x, y, rng.next(2, 6), FLOUR, 200)
    # Hands gripping under the loaf.
    for hx in (368, 652):
        c.circle(hx, 306, 42, TEAL_DARK)
        c.circle(hx, 298, 36, TEAL)
        for dx in (-26, 0, 26):
            c.circle(hx + dx, 268, 15, TEAL)
            c.circle(hx + dx, 264, 9, FLOUR, 220)

    # Steam curls and sparkle stars of triumph.
    for sx, phase in ((392, 0), (512, 2), (632, 4)):
        for i in range(26):
            import math
            t = i / 25
            x = sx + int(26 * math.sin(phase + t * 5.2))
            y = int(108 - t * 74)
            c.circle(x, y, max(3, int(11 * (1 - t * 0.55))), FLOUR, 190)
    for sx, sy, r in ((196, 300, 34), (828, 280, 40), (238, 520, 24),
                      (806, 512, 28), (150, 700, 22), (884, 680, 24)):
        c.star(sx, sy, r, GOLD)
        c.circle(sx, sy, max(4, r // 5), FACE)
    c.heart(176, 420, 30, BLUSH)
    c.heart(852, 404, 34, RED)

    # Flour cloud bursting around the feet.
    for cx, cy, r in ((312, 902, 46), (400, 924, 56), (636, 928, 52),
                      (728, 906, 42), (508, 940, 58), (232, 934, 34),
                      (804, 938, 36)):
        c.circle(cx, cy, r, FLOUR, 235)
    for cx, cy, r in ((356, 946, 48), (588, 952, 52), (706, 940, 36)):
        c.circle(cx, cy, r, FLOUR_SHADE, 200)
    # Re-plant the feet over the cloud so the slip reads clearly.
    c.ellipse(420, 884, 70, 27, TEAL_DARK)
    c.ellipse(420, 873, 70, 21, TEAL)
    c.ellipse(714, 866, 74, 27, TEAL_DARK)
    c.ellipse(726, 852, 66, 21, TEAL)
    c.circle(788, 840, 24, TEAL)
    # Rolling pin in the foreground, escaping to the right.
    c.rounded_rect(770, 922, 962, 966, 22, WOOD)
    c.rounded_rect(788, 930, 944, 944, 7, CRUST_LIGHT)
    c.rounded_rect(730, 934, 776, 956, 11, CRUST_DARK)
    c.rounded_rect(958, 934, 1002, 956, 11, CRUST_DARK)
    for _ in range(120):
        c.circle(rng.next(150, 890), rng.next(820, 990), rng.next(2, 6), FLOUR)

    # Soft vignette corners.
    for cx, cy in ((0, 0), (W, 0), (0, H), (W, H)):
        for r in range(300, 0, -12):
            c.circle(cx, cy, r, CRUST_DARK, 4)
    return c


def encode_png(canvas):
    raw = bytearray()
    stride = canvas.w * 3
    for y in range(canvas.h):
        raw.append(0)  # filter type: none
        raw += canvas.buf[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", canvas.w, canvas.h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    data = encode_png(draw())
    with open(os.path.join(out_dir, "entry.png"), "wb") as fh:
        fh.write(data)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
