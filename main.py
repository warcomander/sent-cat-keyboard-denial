#!/usr/bin/env python3
"""SENT. - a procedural one-frame cartoon rendered with the standard library only.

An orange tabby sprawls across a giant keyboard, one paw planted on a huge
red ENTER key, the other raised palm-out in denial, while the monitor behind
it shows keyboard-mash gibberish already stamped SENT.
"""
import math
import os
import struct
import zlib

SS = 2                      # supersampling factor, box-downscaled at the end
W = H = 1024
CW = W * SS

# palette
INK = (43, 26, 18)          # very dark brown outline
WALL = (18, 74, 78)
WALL_D = (13, 58, 63)
WALL_L = (26, 92, 94)
DESK = (122, 76, 44)
DESK_D = (96, 57, 32)
BEZEL = (38, 40, 48)
SCREEN = (196, 240, 238)
SCREEN_D = (150, 214, 216)
SCREEN_BAR = (64, 140, 150)
GIB = (24, 74, 92)
RED = (214, 40, 38)
RED_D = (158, 24, 26)
CAT = (245, 146, 44)
CAT_L = (252, 178, 84)
CAT_D = (205, 104, 28)
STRIPE = (176, 82, 24)
CREAM = (255, 238, 205)
PINK = (244, 130, 140)
PINK_D = (214, 92, 106)
KEY = (244, 232, 205)
KEY_D = (205, 188, 152)
KEY_SIDE = (168, 150, 116)
BOARD = (44, 46, 56)
BOARD_D = (30, 31, 40)
YELLOW = (252, 214, 84)
PAPER = (250, 246, 232)
GREEN = (66, 150, 84)
GREEN_D = (42, 110, 60)
COFFEE = (84, 48, 28)
WHITE = (255, 255, 255)
AMBER = (232, 164, 32)


class Canvas:
    def __init__(self):
        self.px = bytearray(CW * CW * 3)

    def _span(self, y, x0, x1, color, alpha=255):
        if y < 0 or y >= CW:
            return
        x0 = max(0, x0)
        x1 = min(CW - 1, x1)
        if x1 < x0:
            return
        base = (y * CW + x0) * 3
        n = x1 - x0 + 1
        if alpha >= 255:
            self.px[base:base + n * 3] = bytes(color) * n
        else:
            a = alpha / 255.0
            ia = 1.0 - a
            r, g, b = color
            for i in range(base, base + n * 3, 3):
                self.px[i] = int(self.px[i] * ia + r * a)
                self.px[i + 1] = int(self.px[i + 1] * ia + g * a)
                self.px[i + 2] = int(self.px[i + 2] * ia + b * a)

    def rect(self, x, y, w, h, color, alpha=255):
        for yy in range(int(y * SS), int((y + h) * SS)):
            self._span(yy, int(x * SS), int((x + w) * SS) - 1, color, alpha)

    def polygon(self, pts, color, alpha=255):
        p = [(x * SS, y * SS) for x, y in pts]
        ys = [q[1] for q in p]
        y0, y1 = max(0, int(min(ys))), min(CW - 1, int(max(ys)))
        n = len(p)
        for y in range(y0, y1 + 1):
            yc = y + 0.5
            xs = []
            for i in range(n):
                x1, yy1 = p[i]
                x2, yy2 = p[(i + 1) % n]
                if (yy1 <= yc < yy2) or (yy2 <= yc < yy1):
                    xs.append(x1 + (yc - yy1) * (x2 - x1) / (yy2 - yy1))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self._span(y, int(math.ceil(xs[i])), int(math.floor(xs[i + 1])), color, alpha)

    def ellipse(self, cx, cy, rx, ry, color, alpha=255):
        for yy in range(int((cy - ry) * SS), int((cy + ry) * SS) + 1):
            t = ((yy + 0.5) / SS - cy) / ry
            if abs(t) >= 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            self._span(yy, int((cx - dx) * SS), int((cx + dx) * SS) - 1, color, alpha)

    def circle(self, cx, cy, r, color, alpha=255):
        self.ellipse(cx, cy, r, r, color, alpha)

    def capsule(self, x1, y1, x2, y2, width, color, alpha=255):
        ang = math.atan2(y2 - y1, x2 - x1)
        r = width / 2.0
        pts = []
        for i in range(9):
            a = ang + math.pi / 2 + i * math.pi / 8
            pts.append((x2 + r * math.cos(a), y2 + r * math.sin(a)))
        for i in range(9):
            a = ang - math.pi / 2 + i * math.pi / 8
            pts.append((x1 + r * math.cos(a), y1 + r * math.sin(a)))
        self.polygon(pts, color, alpha)

    def stroke(self, pts, width, color, alpha=255, closed=False):
        seq = list(pts) + ([pts[0]] if closed else [])
        for i in range(len(seq) - 1):
            self.capsule(seq[i][0], seq[i][1], seq[i + 1][0], seq[i + 1][1],
                         width, color, alpha)
        for x, y in seq:
            self.circle(x, y, width / 2.0, color, alpha)

    def bezier(self, p0, p1, p2, p3, width, color, alpha=255, steps=28):
        pts = []
        for i in range(steps + 1):
            t = i / steps
            u = 1 - t
            pts.append((
                u**3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t**3 * p3[0],
                u**3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t**3 * p3[1]))
        self.stroke(pts, width, color, alpha)
        return pts

    def rounded_rect(self, x, y, w, h, r, color, alpha=255):
        pts = []
        for cx, cy, a0 in ((x + w - r, y + r, -90), (x + w - r, y + h - r, 0),
                           (x + r, y + h - r, 90), (x + r, y + r, 180)):
            for i in range(7):
                a = math.radians(a0 + i * 15)
                pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
        self.polygon(pts, color, alpha)
        return pts

    def outlined_ellipse(self, cx, cy, rx, ry, fill, lw=7):
        self.ellipse(cx, cy, rx + lw, ry + lw, INK)
        self.ellipse(cx, cy, rx, ry, fill)

    def outlined_polygon(self, pts, fill, lw=7):
        self.polygon(pts, fill)
        self.stroke(pts, lw, INK, closed=True)

    def outlined_rounded(self, x, y, w, h, r, fill, lw=7):
        pts = self.rounded_rect(x, y, w, h, r, fill)
        self.stroke(pts, lw, INK, closed=True)
        return pts


# 5x7 bitmap glyphs, rows top to bottom
FONT = {
    'A': ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    'B': ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    'C': ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    'D': ("11100", "10010", "10001", "10001", "10001", "10010", "11100"),
    'E': ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    'F': ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    'G': ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    'H': ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    'I': ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    'J': ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    'K': ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    'L': ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    'M': ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    'N': ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    'O': ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    'P': ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    'Q': ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    'R': ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    'S': ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    'T': ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    'U': ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    'V': ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    'W': ("10001", "10001", "10001", "10101", "10101", "10101", "01010"),
    'X': ("10001", "01010", "00100", "00100", "00100", "01010", "10001"),
    'Y': ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    'Z': ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    ',': ("00000", "00000", "00000", "00000", "00000", "01100", "00100"),
    '!': ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    '?': ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    ' ': ("00000",) * 7,
}


def text_width(text, size):
    return len(text) * size * 0.72 - size * 0.22


def draw_text(c, x, y, text, size, color, angle=0.0, align='left', bold=0.16):
    """Bitmap text; size is cap height. angle in degrees, rotates about x,y."""
    unit = size / 7.0
    adv = unit * 6.05
    total = adv * len(text) - unit * 1.05
    ox = {'left': 0.0, 'center': -total / 2.0, 'right': -total}[align]
    oy = -size / 2.0 if align == 'center' else 0.0
    ca, sa = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    x, y = x + ox * ca - oy * sa, y + ox * sa + oy * ca
    ox = 0.0
    grow = unit * bold
    for gi, ch in enumerate(text.upper()):
        glyph = FONT.get(ch, FONT[' '])
        for row in range(7):
            for col in range(5):
                if glyph[row][col] != '1':
                    continue
                lx = ox + gi * adv + col * unit
                ly = row * unit
                corners = []
                for dx, dy in ((-grow, -grow), (unit + grow, -grow),
                               (unit + grow, unit + grow), (-grow, unit + grow)):
                    px, py = lx + dx, ly + dy
                    corners.append((x + px * ca - py * sa, y + px * sa + py * ca))
                c.polygon(corners, color)


def rot_rect(cx, cy, w, h, angle):
    ca, sa = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    return [(cx + dx * ca - dy * sa, cy + dx * sa + dy * ca)
            for dx, dy in ((-w / 2, -h / 2), (w / 2, -h / 2),
                           (w / 2, h / 2), (-w / 2, h / 2))]


# ---------------------------------------------------------------- scene parts

def draw_room(c):
    c.rect(0, 0, W, H, WALL)
    for x in range(0, W, 128):                       # wall panelling
        c.rect(x, 0, 5, 660, WALL_D)
    c.rect(0, 0, W, 26, WALL_D)
    c.ellipse(512, 300, 620, 330, WALL_L, alpha=70)  # soft centre glow
    # desk surface
    c.polygon([(0, 668), (1024, 640), (1024, 1024), (0, 1024)], DESK)
    c.stroke([(0, 668), (1024, 640)], 8, INK)
    for i, y in enumerate((726, 806, 892, 972)):     # wood grain
        c.bezier((-20, y), (300, y - 14), (720, y + 12), (1044, y - 22),
                 5, DESK_D, alpha=150)
    # scattered papers flat on the desk, mostly cropped by the frame edges
    for cx, cy, ang in ((52, 1006, -12), (986, 1012, 14), (992, 560, 68)):
        c.outlined_polygon(rot_rect(cx, cy, 170, 118, ang), PAPER, 6)
        for k in range(3):
            p = rot_rect(cx, cy - 28 + k * 28, 118, 8, ang)
            c.polygon(p, (176, 182, 190))


def draw_lamp_and_plant(c):
    # warm desk lamp, top-left corner
    c.circle(84, 96, 150, YELLOW, alpha=46)
    c.circle(84, 96, 96, YELLOW, alpha=52)
    c.stroke([(8, 330), (40, 196), (94, 122)], 17, INK)
    c.stroke([(8, 330), (40, 196), (94, 122)], 9, (86, 92, 104))
    c.outlined_polygon([(38, 136), (72, 44), (138, 40), (162, 126)], YELLOW, 7)
    c.circle(102, 118, 24, (255, 246, 196))
    c.circle(90, 112, 25, INK, alpha=0)
    # potted plant, top-right corner
    for ang, ln in ((-52, 118), (-26, 142), (0, 128), (28, 138), (54, 106)):
        ex = 948 + ln * math.sin(math.radians(ang))
        ey = 168 - ln * math.cos(math.radians(ang))
        c.bezier((948, 176), (948 + (ex - 948) * 0.4, 120), (ex, ey + 44),
                 (ex, ey), 30, GREEN_D)
        c.bezier((948, 176), (948 + (ex - 948) * 0.4, 120), (ex, ey + 44),
                 (ex, ey), 19, GREEN)
    c.outlined_polygon([(898, 168), (998, 168), (982, 246), (914, 246)],
                       (196, 96, 62), 7)
    c.rect(892, 152, 112, 26, (214, 112, 72))
    c.stroke([(892, 152), (1004, 152), (1004, 178), (892, 178)], 6, INK,
             closed=True)


def draw_monitor_gibberish(c):
    # stand behind the cat
    c.polygon([(452, 470), (572, 470), (596, 668), (428, 668)], BEZEL)
    c.ellipse(512, 672, 150, 26, BOARD_D)
    # bezel + screen
    c.outlined_rounded(96, 52, 832, 432, 30, BEZEL, 9)
    c.rounded_rect(126, 82, 772, 352, 18, SCREEN)
    c.rounded_rect(126, 82, 772, 54, 18, SCREEN_BAR)
    c.rect(126, 112, 772, 24, SCREEN_BAR)
    for i, col in enumerate((RED, YELLOW, GREEN)):   # window dots
        c.circle(166 + i * 46, 109, 14, col)
        c.stroke([(166 + i * 46, 109)], 3, INK)
    draw_text(c, 330, 92, "MAIL", 34, WHITE, bold=0.1)
    # the keyboard-mash email, huge, high enough to clear the cat's head
    draw_text(c, 150, 152, "ASDFGHJKL", 56, GIB)
    draw_text(c, 150, 222, "QWERTYUIOP", 56, GIB)
    draw_text(c, 150, 292, "ZXCVBNM,,,", 56, GIB)
    c.rect(612, 292, 15, 40, GIB)                    # blinking cursor block
    # SENT stamp, tilted, clear of the flat ear on the screen's right side
    stamp = rot_rect(786, 258, 246, 100, -13)
    c.polygon(stamp, WHITE, alpha=135)
    c.stroke(stamp, 11, RED, closed=True)
    draw_text(c, 786, 258, "SENT", 72, RED, angle=-13, align='center', bold=0.2)
    # sticky notes stuck on the bezel where they stay visible
    for cx, cy, ang, col in ((112, 306, -7, YELLOW), (884, 462, 9, PINK),
                             (884, 96, 7, YELLOW)):
        c.outlined_polygon(rot_rect(cx, cy, 76, 76, ang), col, 5)
        for k in range(2):
            c.polygon(rot_rect(cx, cy - 12 + k * 24, 46, 7, ang), INK)


def keycap(c, pts, face=KEY, side=KEY_SIDE, letter=None, letter_size=30):
    depth = 15
    lower = [(x, y + depth) for x, y in pts]
    c.polygon([pts[3], pts[2], lower[2], lower[3]], side)
    c.polygon(pts, face)
    c.stroke(pts, 6, INK, closed=True)
    c.stroke([pts[3], lower[3], lower[2], pts[2]], 6, INK)
    if letter:
        cx = sum(p[0] for p in pts) / 4
        cy = sum(p[1] for p in pts) / 4
        draw_text(c, cx, cy, letter, letter_size, GIB,
                  align='center', bold=0.12)


def draw_keyboard(c):
    # giant board filling the lower frame, slight diagonal
    c.outlined_polygon([(28, 742), (996, 688), (1024, 1024), (0, 1024)],
                       BOARD, 10)
    c.polygon([(52, 758), (972, 706), (994, 1000), (30, 1000)], BOARD_D)
    rows = [
        (712, 60, "QWERTYUIOP", 78),
        (784, 66, "ASDFGHJKL", 84),
        (862, 72, "ZXCVBNM", 90),
    ]
    for ri, (ry, kh, letters, kw) in enumerate(rows):
        x = 66 + ri * 34
        for ch in letters:
            if ri == 1 and x > 640:      # ENTER takes the right of this row
                break
            skew = 14
            pts = [(x, ry), (x + kw, ry - 6), (x + kw - skew, ry + kh),
                   (x - skew, ry + kh + 6)]
            keycap(c, pts, letter=ch, letter_size=34)
            x += kw + 14
    # spacebar, bottom-left/centre
    keycap(c, [(120, 950), (560, 940), (548, 1006), (108, 1012)],
           letter=None)
    draw_text(c, 334, 976, "SPACE", 30, GIB, align='center', bold=0.1)
    # the huge red ENTER key, bottom-right, pressed down; label sits in the
    # strip below where the paw will land so it stays readable
    enter = [(668, 796), (962, 776), (978, 960), (684, 982)]
    c.polygon([(x + 8, y + 20) for x, y in enter], RED_D)
    c.polygon(enter, RED)
    c.stroke(enter, 9, INK, closed=True)
    c.polygon([(668, 796), (962, 776), (966, 812), (674, 834)], (238, 92, 84))
    draw_text(c, 823, 930, "ENTER", 54, WHITE, angle=-3, align='center',
              bold=0.18)
    return enter


def draw_desk_props(c):
    # tipped mug on its side + flat coffee puddle, foreground left corner
    c.ellipse(88, 884, 92, 21, COFFEE)
    c.ellipse(156, 898, 42, 12, COFFEE)
    c.ellipse(76, 878, 42, 9, (128, 84, 52))
    mug = rot_rect(66, 812, 96, 112, 72)
    c.outlined_polygon(mug, (64, 148, 168), 7)
    c.bezier((100, 766), (156, 780), (150, 838), (100, 844), 14, INK)
    c.bezier((100, 766), (156, 780), (150, 838), (100, 844), 7, (64, 148, 168))
    c.ellipse(28, 844, 16, 34, COFFEE)               # coffee at the mug mouth
    c.stroke([(18, 804), (114, 784)], 8, WHITE)      # mug stripe
    # mouse dangling by its cable, right edge, clear of the tail
    c.bezier((856, 520), (956, 516), (976, 576), (948, 624), 7, INK)
    c.outlined_ellipse(946, 676, 42, 58, (110, 118, 132), 7)
    c.stroke([(946, 624), (946, 676)], 6, INK)
    c.rounded_rect(936, 638, 20, 34, 9, RED)
    # coiled cable in the bottom-right corner
    for r in (42, 28, 16):
        pts = [(962 + r * math.cos(a), 972 + r * 0.55 * math.sin(a))
               for a in [i * math.pi / 14 for i in range(29)]]
        c.stroke(pts, 6, INK)


def draw_tail(c):
    pts = c.bezier((760, 760), (930, 790), (958, 640), (862, 576),
                   74, INK)
    c.bezier((760, 760), (930, 790), (958, 640), (862, 576), 58, CAT)
    for t in (0.55, 0.72, 0.88):
        i = int(t * (len(pts) - 1))
        x, y = pts[i]
        c.capsule(x - 22, y - 18, x + 24, y + 20, 17, STRIPE)
    c.circle(862, 576, 30, CREAM)                    # cream tail tip


def draw_legs(c):
    # short outer leg segments over the body edge: connected, no belly slash
    c.capsule(238, 806, 176, 866, 98, INK)           # hind leg, left
    c.capsule(238, 806, 176, 866, 82, CAT)
    c.capsule(688, 782, 788, 836, 112, INK)          # foreleg to ENTER
    c.capsule(688, 782, 788, 836, 94, CAT)
    c.capsule(716, 796, 748, 824, 22, STRIPE)
    c.capsule(272, 692, 186, 604, 112, INK)          # raised stop arm
    c.capsule(272, 692, 186, 604, 94, CAT)
    c.capsule(242, 662, 218, 634, 20, STRIPE)
    # hind paw splayed on the left keys, over the leg end
    c.outlined_ellipse(156, 884, 76, 50, CAT_L, 8)
    for dx in (-38, 0, 38):
        c.stroke([(156 + dx, 850), (156 + dx, 882)], 7, INK)


def draw_cat_loaf(c):
    # sprawled loaf body across the keys, high enough that key rows show
    c.outlined_ellipse(478, 692, 324, 156, CAT, 9)
    c.ellipse(478, 616, 284, 82, CAT_L, alpha=110)   # top light
    c.ellipse(452, 786, 158, 50, CREAM)              # belly/chest patch
    # short curved back stripes hugging the top edge
    for x in (286, 368, 588, 664):
        c.bezier((x, 560), (x + 6, 590), (x + 4, 614), (x - 4, 638),
                 22, STRIPE)
    # flank stripes + haunch curves so the loaf reads as a body, not a ring
    for s in (-1, 1):
        c.bezier((478 + s * 292, 648), (478 + s * 316, 706),
                 (478 + s * 300, 768), (478 + s * 252, 812), 9, CAT_D)
        c.capsule(478 + s * 268, 690, 478 + s * 224, 706, 19, STRIPE)
        c.capsule(478 + s * 262, 742, 478 + s * 220, 752, 19, STRIPE)
    # cream chest tuft breaking the chin arc
    c.polygon([(404, 656), (468, 726), (532, 656), (500, 648), (468, 682),
               (436, 648)], CREAM)
    # hind paw splayed on the left keys
    c.outlined_ellipse(156, 884, 76, 50, CAT_L, 8)
    for dx in (-38, 0, 38):
        c.stroke([(156 + dx, 850), (156 + dx, 882)], 7, INK)


def draw_planted_paw(c):
    # impact ticks around the pressed key
    for x1, y1, x2, y2 in ((980, 756, 1006, 722), (1000, 856, 1022, 856)):
        c.stroke([(x1, y1), (x2, y2)], 11, YELLOW)
    # paw planted on the top half of ENTER, label clear below it
    c.outlined_ellipse(826, 852, 98, 58, CAT_L, 9)
    for dx in (-54, -18, 18, 54):                    # toe separations
        c.stroke([(826 + dx, 810), (826 + dx, 852)], 8, INK)


def draw_stop_paw(c):
    # palm out: "stop, wasn't me"
    c.outlined_ellipse(168, 566, 78, 92, CAT_L, 9)
    for dx, dy in ((-50, -64), (-17, -80), (17, -80), (50, -64)):
        c.outlined_ellipse(168 + dx, 566 + dy, 20, 26, CAT_L, 6)
        c.ellipse(168 + dx, 566 + dy + 5, 9, 12, PINK_D)
    # wide bean-shaped main pad, low on the palm
    c.ellipse(168, 606, 34, 26, PINK_D)
    c.ellipse(142, 588, 16, 15, PINK_D)
    c.ellipse(194, 588, 16, 15, PINK_D)


def draw_denial_face(c):
    hx, hy = 468, 478
    # ears: left up, right folded flat sideways
    c.outlined_polygon([(292, 398), (306, 212), (446, 306)], CAT, 9)
    c.polygon([(330, 366), (338, 262), (412, 318)], PINK)
    c.outlined_polygon([(606, 330), (758, 330), (700, 444), (622, 424)],
                       CAT, 9)
    c.polygon([(638, 356), (712, 356), (688, 414)], PINK)
    c.capsule(330, 300, 392, 330, 18, STRIPE)
    # head with cheek fluff
    c.outlined_ellipse(hx, hy, 238, 198, CAT, 10)
    for sx, sy in ((238, 540), (252, 606), (694, 540), (682, 606)):
        c.polygon([(sx, sy - 42), (sx + (34 if sx < hx else -34), sy),
                   (sx, sy + 42)], CAT)
    c.ellipse(hx, 402, 196, 104, CAT_L, alpha=110)
    # forehead stripes
    for dx, ln in ((-72, 58), (0, 72), (72, 58)):
        c.capsule(hx + dx, 306, hx + dx, 306 + ln, 21, STRIPE)
    # cheek stripes
    for s in (-1, 1):
        c.capsule(hx + s * 196, 520, hx + s * 138, 538, 17, STRIPE)
        c.capsule(hx + s * 190, 574, hx + s * 140, 578, 17, STRIPE)
    # innocent raised brows, high and arched
    c.bezier((322, 414), (362, 386), (418, 386), (442, 410), 11, INK)
    c.bezier((500, 410), (526, 386), (582, 386), (620, 414), 11, INK)
    # half-lidded eyes staring straight at the viewer
    for ex in (382, 560):
        c.outlined_ellipse(ex, 494, 58, 48, WHITE, 8)
        c.circle(ex, 504, 28, AMBER)
        c.ellipse(ex, 504, 12, 22, INK)              # slit pupil
        c.circle(ex - 10, 492, 8, WHITE)
        # heavy lid drooping flat over the top half = unimpressed denial
        lid = [(ex - 62, 486), (ex - 40, 442), (ex + 40, 442), (ex + 62, 486),
               (ex + 30, 494), (ex - 30, 494)]
        c.polygon(lid, CAT)
        c.stroke([(ex - 62, 486), (ex - 28, 494), (ex + 28, 494),
                  (ex + 62, 486)], 11, INK)
    # cream muzzle, nose, flat smug mouth
    c.ellipse(hx, 592, 132, 82, CREAM)
    c.polygon([(hx - 26, 560), (hx + 26, 560), (hx, 588)], PINK_D)
    c.stroke([(hx - 26, 560), (hx + 26, 560), (hx, 588)], 6, INK, closed=True)
    c.stroke([(hx, 588), (hx, 606)], 7, INK)
    c.stroke([(hx - 52, 622), (hx + 34, 614), (hx + 58, 600)], 10, INK)
    # whiskers
    for s in (-1, 1):
        for dy, tilt in ((-16, -26), (8, 2), (32, 30)):
            c.stroke([(hx + s * 96, 584 + dy), (hx + s * 238, 584 + dy + tilt)],
                     6, INK)


def draw_keycap_hat_and_popped(c):
    # one keycap stuck on the head like a tiny hat
    hat = rot_rect(508, 272, 118, 96, -14)
    c.polygon([(x + 6, y + 16) for x, y in hat], KEY_SIDE)
    c.outlined_polygon(hat, KEY, 8)
    draw_text(c, 508, 272, "!", 62, RED, angle=-14, align='center', bold=0.2)
    # three keycaps popped into the air, with motion arcs
    for cx, cy, ang, ch in ((104, 352, -22, "Q"), (876, 540, 18, "Z"),
                            (668, 150, 24, "?")):
        c.bezier((cx - 66, cy + 74), (cx - 30, cy + 30), (cx + 26, cy + 34),
                 (cx + 62, cy + 80), 7, WHITE, alpha=170)
        cap = rot_rect(cx, cy, 92, 80, ang)
        c.polygon([(x + 5, y + 14) for x, y in cap], KEY_SIDE)
        c.outlined_polygon(cap, KEY, 8)
        draw_text(c, cx, cy, ch, 52, GIB, angle=ang, align='center',
                  bold=0.16)


def render():
    c = Canvas()
    draw_room(c)
    draw_lamp_and_plant(c)
    draw_monitor_gibberish(c)
    draw_keyboard(c)
    draw_tail(c)
    draw_desk_props(c)
    draw_cat_loaf(c)
    draw_legs(c)
    draw_planted_paw(c)
    draw_denial_face(c)
    draw_stop_paw(c)
    draw_keycap_hat_and_popped(c)
    return c


def downscale(c):
    out = bytearray(W * H * 3)
    px = c.px
    for y in range(H):
        r0 = (2 * y) * CW * 3
        r1 = (2 * y + 1) * CW * 3
        o = y * W * 3
        for x in range(W):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            out[o] = (px[i0] + px[i0 + 3] + px[i1] + px[i1 + 3] + 2) >> 2
            out[o + 1] = (px[i0 + 1] + px[i0 + 4] + px[i1 + 1] + px[i1 + 4] + 2) >> 2
            out[o + 2] = (px[i0 + 2] + px[i0 + 5] + px[i1 + 2] + px[i1 + 5] + 2) >> 2
            o += 3
    return out


def write_png(path, rgb):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    write_png(os.path.join(out_dir, "entry.png"), downscale(render()))


if __name__ == "__main__":
    main()
