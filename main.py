#!/usr/bin/env python3
"""Eight arms, one ramen pot.

Draws a cheerful octopus chef serving a steaming bowl of ramen
and writes the picture as a 1024x1024 PNG using only the
Python standard library.
"""

import math
import os
import struct
import zlib

W = 1024
H = 1024
OUT = "/output/entry.png"

# ---------------------------------------------------------------- canvas

class Canvas:
    def __init__(self, width, height):
        self.w = width
        self.h = height
        self.px = bytearray(width * height * 3)

    def blend(self, x, y, color, alpha=1.0):
        if x < 0 or y < 0 or x >= self.w or y >= self.h:
            return
        i = (y * self.w + x) * 3
        if alpha >= 1.0:
            self.px[i] = color[0]
            self.px[i + 1] = color[1]
            self.px[i + 2] = color[2]
        else:
            keep = 1.0 - alpha
            self.px[i] = int(self.px[i] * keep + color[0] * alpha)
            self.px[i + 1] = int(self.px[i + 1] * keep + color[1] * alpha)
            self.px[i + 2] = int(self.px[i + 2] * keep + color[2] * alpha)

    def fill(self, color):
        row = bytes(color) * self.w
        for y in range(self.h):
            start = y * self.w * 3
            self.px[start:start + self.w * 3] = row

    def vertical_gradient(self, top, bottom, y0=0, y1=None):
        if y1 is None:
            y1 = self.h
        span = max(1, y1 - y0 - 1)
        for y in range(y0, y1):
            t = (y - y0) / span
            color = tuple(int(top[c] + (bottom[c] - top[c]) * t)
                          for c in range(3))
            row = bytes(color) * self.w
            start = y * self.w * 3
            self.px[start:start + self.w * 3] = row

    def rect(self, x0, y0, x1, y1, color, alpha=1.0):
        for y in range(max(0, y0), min(self.h, y1)):
            for x in range(max(0, x0), min(self.w, x1)):
                self.blend(x, y, color, alpha)

    def ellipse(self, cx, cy, rx, ry, color, alpha=1.0):
        x0 = int(cx - rx)
        x1 = int(cx + rx) + 1
        y0 = int(cy - ry)
        y1 = int(cy + ry) + 1
        for y in range(max(0, y0), min(self.h, y1)):
            dy = (y - cy) / ry
            for x in range(max(0, x0), min(self.w, x1)):
                dx = (x - cx) / rx
                if dx * dx + dy * dy <= 1.0:
                    self.blend(x, y, color, alpha)

    def circle(self, cx, cy, r, color, alpha=1.0):
        self.ellipse(cx, cy, r, r, color, alpha)

    def ring(self, cx, cy, rx, ry, width, color, alpha=1.0,
             start=0.0, end=math.tau):
        steps = max(48, int(max(rx, ry) * 4))
        for i in range(steps + 1):
            t = start + (end - start) * i / steps
            x = cx + rx * math.cos(t)
            y = cy + ry * math.sin(t)
            self.circle(x, y, width / 2.0, color, alpha)

    def thick_line(self, x0, y0, x1, y1, width, color, alpha=1.0):
        dist = math.hypot(x1 - x0, y1 - y0)
        steps = max(2, int(dist * 2))
        for i in range(steps + 1):
            t = i / steps
            x = x0 + (x1 - x0) * t
            y = y0 + (y1 - y0) * t
            self.circle(x, y, width / 2.0, color, alpha)

    def polygon(self, points, color, alpha=1.0):
        ys = [p[1] for p in points]
        y0 = max(0, int(min(ys)))
        y1 = min(self.h - 1, int(max(ys)) + 1)
        n = len(points)
        for y in range(y0, y1 + 1):
            nodes = []
            for i in range(n):
                x_a, y_a = points[i]
                x_b, y_b = points[(i + 1) % n]
                if (y_a <= y < y_b) or (y_b <= y < y_a):
                    t = (y - y_a) / (y_b - y_a)
                    nodes.append(x_a + t * (x_b - x_a))
            nodes.sort()
            for j in range(0, len(nodes) - 1, 2):
                xa = max(0, int(nodes[j]))
                xb = min(self.w - 1, int(nodes[j + 1]))
                for x in range(xa, xb + 1):
                    self.blend(x, y, color, alpha)

    def bezier(self, p0, p1, p2, p3, width0, width1, color, alpha=1.0):
        steps = 90
        for i in range(steps + 1):
            t = i / steps
            u = 1.0 - t
            x = (u ** 3 * p0[0] + 3 * u * u * t * p1[0]
                 + 3 * u * t * t * p2[0] + t ** 3 * p3[0])
            y = (u ** 3 * p0[1] + 3 * u * u * t * p1[1]
                 + 3 * u * t * t * p2[1] + t ** 3 * p3[1])
            width = width0 + (width1 - width0) * t
            self.circle(x, y, width / 2.0, color, alpha)

    def save_png(self, path):
        raw = bytearray()
        stride = self.w * 3
        for y in range(self.h):
            raw.append(0)
            raw.extend(self.px[y * stride:(y + 1) * stride])

        def chunk(kind, data):
            body = kind + data
            return (struct.pack(">I", len(data)) + body
                    + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF))

        png = b"\x89PNG\r\n\x1a\n"
        png += chunk(b"IHDR", struct.pack(">IIBBBBB", self.w, self.h,
                                          8, 2, 0, 0, 0))
        png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
        png += chunk(b"IEND", b"")
        folder = os.path.dirname(path)
        if folder:
            os.makedirs(folder, exist_ok=True)
        with open(path, "wb") as fh:
            fh.write(png)
        os.chmod(path, 0o644)


# ---------------------------------------------------------------- palette

CREAM = (252, 240, 214)
WALL_TOP = (250, 225, 188)
WALL_BOT = (238, 192, 146)
WOOD = (146, 92, 52)
WOOD_DARK = (110, 66, 36)
WOOD_LIGHT = (178, 122, 72)
RED = (196, 48, 44)
RED_DARK = (154, 34, 34)
TEAL = (36, 112, 116)
TEAL_DARK = (24, 82, 88)
OCTO = (238, 110, 96)
OCTO_DARK = (206, 78, 70)
OCTO_LIGHT = (250, 154, 132)
OCTO_PALE = (255, 205, 184)
INK = (42, 32, 34)
WHITE = (255, 252, 246)
BROTH = (244, 178, 82)
BROTH_LIGHT = (252, 205, 118)
NOODLE = (252, 226, 150)
NOODLE_DARK = (232, 190, 96)
GREEN = (86, 160, 74)
GREEN_DARK = (56, 120, 54)
EGG_WHITE = (255, 250, 238)
YOLK = (248, 168, 36)
PINK = (248, 150, 172)
NORI = (34, 58, 46)
STEAM = (255, 255, 255)


def lerp_color(a, b, t):
    return tuple(int(a[c] + (b[c] - a[c]) * t) for c in range(3))


# ---------------------------------------------------------------- scenery

def draw_room(cv):
    cv.vertical_gradient(WALL_TOP, WALL_BOT, 0, 800)
    # soft glow behind the chef
    for r in range(420, 60, -12):
        t = (420 - r) / 360.0
        cv.circle(512, 430, r, lerp_color(WALL_BOT, CREAM, 0.25 + 0.55 * t),
                  alpha=0.16)
    # wall planks
    for x in range(64, 1024, 128):
        cv.rect(x, 0, x + 4, 790, (226, 176, 128), alpha=0.55)
    # noren curtain across the top
    cv.rect(0, 0, 1024, 26, WOOD_DARK)
    for i in range(5):
        x0 = 28 + i * 200
        cv.rect(x0, 26, x0 + 168, 150, TEAL)
        cv.rect(x0, 26, x0 + 168, 40, TEAL_DARK)
        cv.rect(x0, 136, x0 + 168, 150, TEAL_DARK)
        cv.circle(x0 + 84, 92, 30, CREAM)
        cv.ring(x0 + 84, 92, 30, 30, 5, TEAL_DARK)
        cv.circle(x0 + 84, 92, 11, RED)
    # hanging lanterns
    for cx in (108, 916):
        cv.thick_line(cx, 150, cx, 196, 5, INK)
        cv.ellipse(cx, 248, 52, 58, RED)
        cv.ellipse(cx - 14, 228, 26, 38, (226, 96, 84), alpha=0.8)
        for dy in (-34, -12, 12, 34):
            half = 52 * math.sqrt(max(0.0, 1 - (dy / 58.0) ** 2))
            cv.ring(cx, 248 + dy, half, 7, 3, RED_DARK, alpha=0.7)
        cv.rect(cx - 18, 188, cx + 18, 202, INK)
        cv.rect(cx - 18, 296, cx + 18, 310, INK)
        cv.thick_line(cx, 310, cx, 348, 4, RED_DARK)
        cv.circle(cx, 356, 7, YOLK)
    # shelf with jars on the left, bowls on the right
    cv.rect(36, 452, 252, 468, WOOD)
    cv.rect(36, 452, 252, 458, WOOD_LIGHT)
    jar_colors = [(214, 84, 60), (240, 180, 70), (90, 150, 90)]
    for i, col in enumerate(jar_colors):
        x = 66 + i * 66
        cv.rect(x, 392, x + 46, 452, col)
        cv.rect(x - 3, 380, x + 49, 394, WOOD_DARK)
        cv.rect(x + 7, 402, x + 15, 442, WHITE, alpha=0.35)
    cv.rect(772, 452, 988, 468, WOOD)
    cv.rect(772, 452, 988, 458, WOOD_LIGHT)
    for i in range(3):
        x = 806 + i * 62
        cv.polygon([(x - 26, 418), (x + 26, 418), (x + 16, 450),
                    (x - 16, 450)], WHITE)
        cv.ring(x, 418, 26, 7, 4, TEAL)
        cv.rect(x - 20, 432, x + 20, 437, RED, alpha=0.85)
    # counter
    cv.rect(0, 788, 1024, 1024, WOOD)
    cv.rect(0, 788, 1024, 812, WOOD_LIGHT)
    cv.rect(0, 812, 1024, 820, WOOD_DARK)
    for y in (866, 928, 982):
        cv.rect(0, y, 1024, y + 5, WOOD_DARK, alpha=0.55)
    for x in range(40, 1024, 170):
        cv.rect(x, 820, x + 4, 1024, WOOD_DARK, alpha=0.35)
    # soft shadow where the bowl will sit
    cv.ellipse(512, 952, 330, 42, (70, 40, 20), alpha=0.35)


# ---------------------------------------------------------------- octopus

def tentacle(cv, p0, p1, p2, p3, w0=64, w1=30):
    # dark outline pass, then body, then a pale underside highlight
    cv.bezier(p0, p1, p2, p3, w0 + 14, w1 + 12, OCTO_DARK)
    cv.bezier(p0, p1, p2, p3, w0, w1, OCTO)
    cv.bezier((p0[0], p0[1] - 8), (p1[0], p1[1] - 8),
              (p2[0], p2[1] - 6), (p3[0], p3[1] - 4),
              w0 * 0.45, w1 * 0.45, OCTO_LIGHT, alpha=0.65)
    # suckers along the curve
    for i in range(2, 9):
        t = i / 10.0
        u = 1.0 - t
        x = (u ** 3 * p0[0] + 3 * u * u * t * p1[0]
             + 3 * u * t * t * p2[0] + t ** 3 * p3[0])
        y = (u ** 3 * p0[1] + 3 * u * u * t * p1[1]
             + 3 * u * t * t * p2[1] + t ** 3 * p3[1])
        r = 9 - 4 * t
        cv.circle(x, y + 10, r, OCTO_PALE, alpha=0.9)
        cv.ring(x, y + 10, r, r, 2.5, OCTO_DARK, alpha=0.55)


def draw_back_tentacles(cv):
    # far left arm waving, far right arm raised with a ladle
    tentacle(cv, (330, 560), (190, 540), (130, 430), (168, 330), 62, 30)
    tentacle(cv, (694, 560), (840, 540), (905, 450), (872, 356), 62, 30)
    # lower side arms curling toward the counter
    tentacle(cv, (320, 640), (180, 660), (120, 760), (206, 820), 66, 34)
    tentacle(cv, (704, 640), (850, 660), (910, 760), (824, 820), 66, 34)
    # ladle in the raised right arm
    cv.thick_line(872, 356, 812, 252, 13, WOOD_DARK)
    cv.thick_line(872, 356, 812, 252, 7, WOOD_LIGHT)
    cv.ellipse(800, 238, 44, 30, (196, 200, 206))
    cv.ellipse(800, 234, 36, 22, BROTH)
    cv.ellipse(788, 228, 16, 8, BROTH_LIGHT)
    # small wave lines by the waving arm
    for r in (34, 54):
        cv.ring(168, 318, r, r, 6, TEAL, alpha=0.75,
                start=math.radians(200), end=math.radians(320))


def draw_head(cv):
    # mantle with a darker rim
    cv.ellipse(512, 452, 212, 206, OCTO_DARK)
    cv.ellipse(512, 446, 202, 198, OCTO)
    # belly shading at the bottom of the mantle
    cv.ellipse(512, 590, 150, 70, OCTO_LIGHT, alpha=0.55)
    # glossy highlight
    cv.ellipse(428, 348, 62, 92, OCTO_LIGHT, alpha=0.75)
    cv.ellipse(412, 322, 28, 48, (255, 196, 176), alpha=0.9)
    # spots on the mantle
    spots = [(620, 330, 17), (656, 392, 12), (388, 470, 13),
             (640, 486, 10), (356, 402, 10)]
    for x, y, r in spots:
        cv.circle(x, y, r, OCTO_DARK, alpha=0.4)
    # chef headband (hachimaki) hugging the curve of the mantle
    cv.polygon([(336, 322), (688, 322), (702, 404), (322, 404)], WHITE)
    cv.polygon([(336, 322), (688, 322), (692, 346), (332, 346)],
               (238, 230, 216))
    cv.polygon([(326, 386), (698, 386), (702, 404), (322, 404)],
               (232, 222, 206))
    # soft shadow where the band meets the skin below it
    cv.polygon([(322, 404), (702, 404), (700, 416), (324, 416)],
               OCTO_DARK, alpha=0.35)
    cv.circle(512, 367, 30, RED)
    cv.ring(512, 367, 30, 30, 4, RED_DARK)
    cv.circle(502, 357, 9, (226, 110, 100), alpha=0.9)
    # knot tails fluttering on the right
    cv.polygon([(700, 344), (776, 318), (762, 372), (702, 384)], WHITE)
    cv.polygon([(702, 384), (766, 392), (736, 438), (700, 404)],
               (240, 232, 218))
    cv.circle(700, 368, 20, WHITE)
    cv.ring(700, 368, 20, 20, 4, (220, 208, 190))
    # eyes: bright, looking down at the bowl with pride
    for cx in (432, 592):
        cv.ellipse(cx, 492, 40, 48, WHITE)
        cv.ellipse(cx, 500, 27, 34, INK)
        cv.circle(cx - 9, 486, 10, WHITE)
        cv.circle(cx + 9, 512, 5, WHITE, alpha=0.9)
        cv.ring(cx, 492, 40, 48, 5, OCTO_DARK, alpha=0.65,
                start=math.radians(180), end=math.radians(360))
    # happy raised brows
    cv.ring(432, 452, 42, 26, 9, OCTO_DARK,
            start=math.radians(195), end=math.radians(345))
    cv.ring(592, 452, 42, 26, 9, OCTO_DARK,
            start=math.radians(195), end=math.radians(345))
    # rosy cheeks
    cv.ellipse(372, 548, 38, 22, PINK, alpha=0.75)
    cv.ellipse(652, 548, 38, 22, PINK, alpha=0.75)
    # open smiling mouth with tongue
    cv.ellipse(512, 566, 46, 38, (120, 36, 40))
    cv.ellipse(512, 584, 32, 20, (240, 120, 130))
    cv.ellipse(512, 548, 46, 18, OCTO)
    cv.ring(512, 560, 46, 36, 6, OCTO_DARK,
            start=math.radians(15), end=math.radians(165))


# ---------------------------------------------------------------- ramen

def draw_bowl(cv):
    # bowl body: deep red with a teal band and cream pattern dots
    cv.polygon([(212, 742), (812, 742), (742, 918), (282, 918)], RED_DARK)
    cv.polygon([(226, 742), (798, 742), (734, 906), (290, 906)], RED)
    cv.polygon([(258, 826), (766, 826), (734, 906), (290, 906)], TEAL)
    for i in range(9):
        x = 330 + i * 46
        cv.circle(x, 864, 9, CREAM, alpha=0.9)
    cv.rect(226, 742, 798, 760, (226, 96, 84), alpha=0.8)
    # foot ring
    cv.polygon([(392, 918), (632, 918), (648, 950), (376, 950)], RED_DARK)
    cv.rect(376, 944, 648, 952, INK, alpha=0.35)
    # rim and broth surface
    cv.ellipse(512, 742, 300, 62, WHITE)
    cv.ring(512, 742, 296, 59, 6, TEAL)
    cv.ellipse(512, 740, 272, 50, BROTH)
    cv.ellipse(512, 736, 240, 40, BROTH_LIGHT, alpha=0.8)
    # noodle swirls on the surface
    for cx, cy, rx in ((400, 736, 74), (540, 748, 88), (648, 730, 58),
                       (468, 722, 52)):
        for k in range(3):
            cv.ring(cx, cy, rx - k * 16, (rx - k * 16) * 0.36, 7,
                    NOODLE if k % 2 == 0 else NOODLE_DARK, alpha=0.95)
    # chashu slices
    for cx, cy in ((356, 724), (676, 748)):
        cv.ellipse(cx, cy, 52, 26, (196, 120, 92))
        cv.ellipse(cx, cy, 42, 19, (232, 168, 138))
        cv.ellipse(cx, cy, 24, 10, (246, 204, 176))
        cv.ring(cx, cy, 52, 26, 4, (160, 92, 66))
    # halved eggs with glossy yolks
    for cx, cy in ((470, 756), (596, 724)):
        cv.ellipse(cx, cy, 40, 24, EGG_WHITE)
        cv.ring(cx, cy, 40, 24, 3, (226, 206, 178))
        cv.ellipse(cx, cy, 20, 13, YOLK)
        cv.ellipse(cx - 6, cy - 4, 7, 4, (255, 214, 120))
    # narutomaki swirl slices
    for cx, cy in ((292, 748), (730, 722)):
        cv.ellipse(cx, cy, 30, 18, WHITE)
        cv.ring(cx, cy, 30, 18, 3, PINK)
        for r in (16, 10, 5):
            cv.ring(cx, cy, r, r * 0.62, 4, PINK,
                    start=math.radians(20), end=math.radians(330))
    # nori sheets standing at the back of the bowl
    cv.polygon([(640, 742), (700, 640), (756, 652), (716, 748)], NORI)
    cv.polygon([(652, 736), (704, 656), (716, 660), (678, 740)],
               (52, 84, 66), alpha=0.8)
    cv.polygon([(268, 748), (300, 656), (352, 668), (336, 750)], NORI)
    # scattered spring onions
    onions = [(420, 724), (500, 736), (560, 760), (624, 744), (382, 752),
              (664, 724), (452, 762), (528, 720), (598, 758), (340, 736)]
    for x, y in onions:
        cv.ring(x, y, 8, 5, 4, GREEN)
        cv.circle(x, y, 2.5, GREEN_DARK)


def draw_front_arms_and_chopsticks(cv):
    # left front arm steadying the bowl rim
    tentacle(cv, (372, 624), (286, 680), (252, 742), (292, 788), 60, 32)
    # right front arm raised, holding chopsticks with lifted noodles
    tentacle(cv, (652, 624), (768, 636), (828, 588), (812, 508), 60, 34)
    # chopsticks angled down toward the bowl
    cv.thick_line(806, 486, 618, 700, 13, WOOD_DARK)
    cv.thick_line(842, 512, 652, 712, 13, WOOD_DARK)
    cv.thick_line(806, 486, 618, 700, 6, WOOD_LIGHT)
    cv.thick_line(842, 512, 652, 712, 6, WOOD_LIGHT)
    # tentacle tip wrapped over the sticks so the grip reads clearly
    cv.bezier((788, 540), (812, 518), (836, 516), (846, 540),
              30, 22, OCTO_DARK)
    cv.bezier((788, 536), (812, 514), (836, 512), (846, 536),
              22, 15, OCTO)
    cv.circle(820, 522, 6, OCTO_PALE, alpha=0.9)
    # noodles hanging from the chopstick tips
    for i in range(7):
        x_top = 622 + i * 6
        sway = 14 * math.sin(i * 1.7)
        cv.bezier((x_top, 696), (x_top + sway, 730),
                  (x_top - sway, 756), (x_top + sway * 0.4, 788),
                  8, 8, NOODLE)
        cv.bezier((x_top, 696), (x_top + sway, 730),
                  (x_top - sway, 756), (x_top + sway * 0.4, 788),
                  3, 3, NOODLE_DARK, alpha=0.7)
    # a lifted bundle of noodles between the sticks
    for i in range(5):
        off = i * 7
        cv.bezier((614 + off, 702), (636 + off, 668),
                  (660 + off, 668), (654 + off, 706),
                  8, 8, NOODLE if i % 2 == 0 else NOODLE_DARK)
    # two middle arms curving out to cradle the sides of the bowl,
    # leaving the patterned front of the bowl fully visible
    tentacle(cv, (442, 648), (360, 720), (318, 812), (392, 886), 56, 30)
    tentacle(cv, (582, 648), (664, 720), (706, 812), (632, 886), 56, 30)
    # curled tips resting against the bowl wall
    cv.circle(392, 886, 17, OCTO_DARK)
    cv.circle(392, 884, 13, OCTO)
    cv.circle(632, 886, 17, OCTO_DARK)
    cv.circle(632, 884, 13, OCTO)


def draw_steam(cv):
    # short, soft curls of steam that stay below the chef's chin
    wisps = [(352, 712, -30), (462, 704, 24), (566, 706, -22),
             (668, 714, 28)]
    for x, y, sway in wisps:
        # very low alpha: many overlapping stamps build the softness up
        for width, alpha in ((34, 0.028), (22, 0.04), (12, 0.055)):
            cv.bezier((x, y), (x + sway, y - 34),
                      (x - sway, y - 66), (x + sway * 0.7, y - 102),
                      width, width * 0.4, STEAM, alpha=alpha)
        # a faint round puff where each curl fades out
        cv.circle(x + sway * 0.7, y - 108, 16, STEAM, alpha=0.16)
        cv.circle(x + sway * 0.7, y - 108, 10, STEAM, alpha=0.18)


def draw_extras(cv):
    # small side dish of pickles on the counter, left
    cv.ellipse(150, 916, 86, 20, (60, 34, 18), alpha=0.3)
    cv.polygon([(76, 884), (224, 884), (196, 922), (104, 922)], TEAL_DARK)
    cv.ellipse(150, 884, 74, 18, WHITE)
    for x, y in ((118, 880), (150, 874), (182, 880), (134, 888),
                 (168, 888)):
        cv.ellipse(x, y, 17, 10, GREEN)
        cv.ellipse(x, y, 10, 5, (150, 206, 120))
    # soy bottle on the right
    cv.ellipse(884, 948, 62, 14, (60, 34, 18), alpha=0.3)
    cv.rect(848, 842, 920, 946, (84, 44, 34))
    cv.rect(848, 842, 862, 946, (140, 92, 70), alpha=0.8)
    cv.polygon([(848, 842), (862, 806), (906, 806), (920, 842)],
               (84, 44, 34))
    cv.rect(868, 778, 900, 810, RED)
    cv.rect(868, 778, 900, 788, RED_DARK)
    cv.rect(858, 872, 910, 922, CREAM)
    cv.circle(884, 897, 15, RED)
    # scattered sesame and onion bits on the counter
    bits = [(300, 964), (724, 958), (782, 978), (256, 982), (660, 984)]
    for x, y in bits:
        cv.ellipse(x, y, 7, 4, CREAM, alpha=0.9)


def main():
    cv = Canvas(W, H)
    draw_room(cv)
    draw_back_tentacles(cv)
    draw_head(cv)
    draw_bowl(cv)
    draw_front_arms_and_chopsticks(cv)
    draw_extras(cv)
    draw_steam(cv)
    cv.save_png(OUT)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
