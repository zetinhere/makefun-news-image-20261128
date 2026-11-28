#!/usr/bin/env python3
"""news-image-20261128: one image summing up Saturday 28 November 2026.

A world-atlas broadsheet: a header naming the day, a simplified world map
with numbered pins for the six biggest stories, six story panels (each with
its own pictogram, region tag, headline and facts), and an "also today"
band. Pure Python 3.13 standard library only (os/struct/zlib) - no network,
no fonts, no image libraries. A small rasterizer and a hand-defined 6x8
bitmap font render every word exactly as written, so the output bytes are
identical on every run.
"""
import os
import struct
import zlib

W, H = 1024, 1024

# ---------------------------------------------------------------- palette
PAPER = (248, 244, 236)      # warm newsprint
INK = (24, 30, 40)           # near-black text
NAVY = (18, 34, 64)          # header / bands
NAVY_DARK = (10, 22, 44)
RED = (178, 34, 52)          # accent / pins
RED_DARK = (140, 22, 40)
GOLD = (214, 164, 48)        # date rule / labels
SEA = (208, 224, 234)        # map sea
LAND = (120, 148, 138)       # map land
LAND_DARK = (96, 122, 112)
STEEL = (52, 84, 120)
TEAL = (16, 96, 100)
ORANGE = (214, 110, 32)
WHITE = (255, 255, 255)
GREY = (110, 116, 126)
GREY_LINE = (196, 200, 206)
PANEL = (255, 255, 255)
PURPLE = (96, 66, 140)

# ---------------------------------------------------------------- 6x8 font
# Each glyph: 8 rows of 6 bits, "1" = ink. Uppercase + digits + punctuation.
F = {
    "A": ("011110", "100001", "100001", "100001", "111111", "100001", "100001", "100001"),
    "B": ("111110", "100001", "100001", "111110", "100001", "100001", "100001", "111110"),
    "C": ("011110", "100001", "100000", "100000", "100000", "100000", "100001", "011110"),
    "D": ("111100", "100010", "100001", "100001", "100001", "100001", "100010", "111100"),
    "E": ("111111", "100000", "100000", "111110", "100000", "100000", "100000", "111111"),
    "F": ("111111", "100000", "100000", "111110", "100000", "100000", "100000", "100000"),
    "G": ("011110", "100001", "100000", "101111", "100001", "100001", "100011", "011110"),
    "H": ("100001", "100001", "100001", "111111", "100001", "100001", "100001", "100001"),
    "I": ("011110", "001100", "001100", "001100", "001100", "001100", "001100", "011110"),
    "J": ("001111", "000010", "000010", "000010", "000010", "100010", "100010", "011100"),
    "K": ("100001", "100010", "100100", "111000", "100100", "100010", "100001", "100001"),
    "L": ("100000", "100000", "100000", "100000", "100000", "100000", "100000", "111111"),
    "M": ("100001", "110011", "101101", "101101", "100001", "100001", "100001", "100001"),
    "N": ("100001", "110001", "101001", "100101", "100011", "100001", "100001", "100001"),
    "O": ("011110", "100001", "100001", "100001", "100001", "100001", "100001", "011110"),
    "P": ("111110", "100001", "100001", "111110", "100000", "100000", "100000", "100000"),
    "Q": ("011110", "100001", "100001", "100001", "100101", "100010", "011110", "000011"),
    "R": ("111110", "100001", "100001", "111110", "100100", "100010", "100001", "100001"),
    "S": ("011111", "100000", "100000", "011110", "000001", "000001", "000001", "111110"),
    "T": ("111111", "001100", "001100", "001100", "001100", "001100", "001100", "001100"),
    "U": ("100001", "100001", "100001", "100001", "100001", "100001", "100001", "011110"),
    "V": ("100001", "100001", "100001", "100001", "100001", "010010", "010010", "001100"),
    "W": ("100001", "100001", "100001", "100001", "101101", "101101", "110011", "100001"),
    "X": ("100001", "100001", "010010", "001100", "010010", "100001", "100001", "100001"),
    "Y": ("100001", "100001", "010010", "001100", "001100", "001100", "001100", "001100"),
    "Z": ("111111", "000001", "000010", "001100", "010000", "100000", "100000", "111111"),
    "0": ("011110", "100001", "100011", "101001", "110001", "100001", "100001", "011110"),
    "1": ("001100", "011100", "001100", "001100", "001100", "001100", "001100", "011110"),
    "2": ("011110", "100001", "000001", "000110", "001100", "010000", "100000", "111111"),
    "3": ("111110", "000001", "000001", "011110", "000001", "000001", "100001", "011110"),
    "4": ("000100", "001100", "010100", "100100", "111111", "000100", "000100", "000100"),
    "5": ("111111", "100000", "111110", "000001", "000001", "100001", "100001", "011110"),
    "6": ("011110", "100000", "100000", "111110", "100001", "100001", "100001", "011110"),
    "7": ("111111", "000001", "000010", "000100", "001000", "001000", "001000", "001000"),
    "8": ("011110", "100001", "100001", "011110", "100001", "100001", "100001", "011110"),
    "9": ("011110", "100001", "100001", "011111", "000001", "000001", "000001", "011110"),
    " ": ("000000", "000000", "000000", "000000", "000000", "000000", "000000", "000000"),
    ".": ("000000", "000000", "000000", "000000", "000000", "000000", "011000", "011000"),
    ",": ("000000", "000000", "000000", "000000", "000000", "011000", "001000", "010000"),
    ":": ("000000", "011000", "011000", "000000", "011000", "011000", "000000", "000000"),
    "-": ("000000", "000000", "000000", "111111", "000000", "000000", "000000", "000000"),
    "'": ("001100", "001100", "001000", "000000", "000000", "000000", "000000", "000000"),
    "(": ("000110", "001000", "010000", "010000", "010000", "010000", "001000", "000110"),
    ")": ("011000", "000100", "000010", "000010", "000010", "000010", "000100", "011000"),
    "/": ("000001", "000010", "000010", "001100", "010000", "010000", "100000", "100000"),
    "%": ("110001", "110010", "000100", "001000", "010000", "100011", "100011", "000000"),
    "+": ("000000", "001100", "001100", "111111", "001100", "001100", "000000", "000000"),
    "!": ("001100", "001100", "001100", "001100", "001100", "000000", "001100", "001100"),
    "?": ("011110", "100001", "000001", "000110", "001100", "000000", "001100", "001100"),
    "$": ("001100", "011111", "101100", "011110", "001101", "111110", "001100", "000000"),
    "&": ("011000", "100100", "101000", "010000", "101101", "100100", "100101", "011010"),
    "*": ("000000", "010010", "001100", "111111", "001100", "010010", "000000", "000000"),
}


def text_w(s, scale):
    """Pixel width of s at scale (7 px per char cell)."""
    return len(s) * 7 * scale


def wrap(s, max_chars):
    """Greedy word wrap to lines of at most max_chars characters."""
    lines, cur = [], ""
    for word in s.split(" "):
        if cur and len(cur) + 1 + len(word) > max_chars:
            lines.append(cur)
            cur = word
        else:
            cur = cur + " " + word if cur else word
    if cur:
        lines.append(cur)
    return lines


# ---------------------------------------------------------------- rasterizer
class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(bg * (w * h))

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(c)

    def rect(self, x, y, w, h, c):
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.w, x + w), min(self.h, y + h)
        for yy in range(y0, y1):
            base = (yy * self.w + x0) * 3
            self.px[base:(base + (x1 - x0) * 3)] = bytes(c) * (x1 - x0)

    def hline(self, x, y, w, c):
        self.rect(x, y, w, 1, c)

    def vline(self, x, y, h, c):
        self.rect(x, y, 1, h, c)

    def line(self, x0, y0, x1, y1, c):
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err, x, y = dx - dy, x0, y0
        while True:
            self.set(x, y, c)
            if x == x1 and y == y1:
                return
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x += sx
            if e2 < dx:
                err += dx
                y += sy

    def circle(self, cx, cy, r, c):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                if (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r:
                    self.set(xx, yy, c)

    def ring(self, cx, cy, r, t, c):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                d2 = (xx - cx) ** 2 + (yy - cy) ** 2
                if (r - t) ** 2 <= d2 <= r * r:
                    self.set(xx, yy, c)

    def ellipse(self, cx, cy, rx, ry, c):
        for yy in range(cy - ry, cy + ry + 1):
            for xx in range(cx - rx, cx + rx + 1):
                if ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 <= 1.0:
                    self.set(xx, yy, c)

    def triangle(self, pts, c):
        (x0, y0), (x1, y1), (x2, y2) = pts
        ymin, ymax = min(y0, y1, y2), max(y0, y1, y2)
        for yy in range(ymin, ymax + 1):
            xs = []
            for (ax, ay), (bx, by) in (((x0, y0), (x1, y1)),
                                       ((x1, y1), (x2, y2)),
                                       ((x2, y2), (x0, y0))):
                if ay == by:
                    continue
                if min(ay, by) <= yy < max(ay, by):
                    xs.append(ax + (yy - ay) * (bx - ax) / (by - ay))
            if len(xs) >= 2:
                xa, xb = int(min(xs)), int(max(xs))
                self.rect(xa, yy, xb - xa + 1, 1, c)

    def text(self, x, y, s, scale, c, bold=False):
        """Draw uppercase text; unknown chars render as space."""
        cx = x
        for ch in s:
            g = F.get(ch, F[" "])
            for row in range(8):
                bits = g[row]
                for col in range(6):
                    if bits[col] == "1":
                        self.rect(cx + col * scale, y + row * scale,
                                  scale, scale, c)
                        if bold:
                            self.rect(cx + col * scale + 1, y + row * scale,
                                      scale, scale, c)
            cx += 7 * scale
        return cx

    def png(self):
        raw = bytearray()
        for yy in range(self.h):
            raw.append(0)
            raw += self.px[yy * self.w * 3:(yy + 1) * self.w * 3]
        comp = zlib.compress(bytes(raw), 9)

        def chunk(kind, data):
            out = struct.pack(">I", len(data)) + kind + data
            out += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
            return out

        ihdr = struct.pack(">IIBBBBB", self.w, self.h, 8, 2, 0, 0, 0)
        return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
                + chunk(b"IDAT", comp) + chunk(b"IEND", b""))

# ---------------------------------------------------------------- pictograms
# Each draws a small icon inside a 56x56 box at (x, y), in colour c.

def pic_blast(cv, x, y, c):
    cx, cy = x + 28, y + 28
    for k in range(8):
        ang = k * 3.14159 / 4
        dx, dy = int(24 * _cos(ang)), int(24 * _sin(ang))
        cv.line(cx, cy, cx + dx, cy + dy, c)
        cv.line(cx + dx, cy + dy, cx + int(16 * _cos(ang + 0.35)),
                cy + int(16 * _sin(ang + 0.35)), c)
    cv.circle(cx, cy, 9, c)
    cv.circle(cx, cy, 4, WHITE)


def _cos(a):
    # cosine via a tiny table-free series (angles are multiples of pi/4 here,
    # but keep it general and deterministic)
    a = a % 6.283185307179586
    t, s, n = 1.0, 1.0, 1
    while n <= 8:
        t = -t * a * a / ((2 * n - 1) * (2 * n))
        s += t
        n += 1
    return s


def _sin(a):
    return _cos(a - 1.5707963267948966)


def pic_drone(cv, x, y, c):
    cx, cy = x + 28, y + 30
    cv.rect(cx - 12, cy - 6, 24, 12, c)
    cv.rect(cx - 4, cy - 3, 8, 6, WHITE)
    for sx in (-1, 1):
        for sy in (-1, 1):
            cv.line(cx + sx * 10, cy + sy * 4, cx + sx * 20, cy + sy * 12, c)
            cv.ring(cx + sx * 20, cy + sy * 12, 7, 2, c)
            cv.hline(cx + sx * 20 - 9, cy + sy * 12, 18, c)


def pic_shield(cv, x, y, c):
    cx, cy = x + 28, y + 30
    pts = [(cx - 16, cy - 16), (cx + 16, cy - 16), (cx + 16, cy + 2),
           (cx, cy + 20), (cx - 16, cy + 2)]
    for i in range(len(pts)):
        ax, ay = pts[i]
        bx, by = pts[(i + 1) % len(pts)]
        cv.line(ax, ay, bx, by, c)
    cv.line(cx, cy - 26, cx, cy - 8, c)
    cv.triangle([(cx - 5, cy - 8), (cx + 5, cy - 8), (cx, cy + 2)], c)


def pic_cross(cv, x, y, c):
    cx, cy = x + 28, y + 28
    cv.circle(cx, cy, 22, c)
    cv.rect(cx - 5, cy - 14, 10, 28, WHITE)
    cv.rect(cx - 14, cy - 5, 28, 10, WHITE)


def pic_ballot(cv, x, y, c):
    cx, cy = x + 28, y + 32
    cv.rect(cx - 18, cy - 6, 36, 20, c)
    cv.rect(cx - 18, cy - 6, 36, 4, c)
    cv.line(cx - 14, cy - 22, cx - 2, cy - 8, RED)
    cv.line(cx - 2, cy - 8, cx + 14, cy - 28, RED)
    cv.hline(cx - 12, cy + 4, 24, WHITE)


def pic_vote(cv, x, y, c):
    cx, cy = x + 28, y + 28
    cv.rect(cx - 16, cy - 20, 32, 40, WHITE)
    for xx in range(cx - 16, cx + 16):
        cv.set(xx, cy - 20, c)
        cv.set(xx, cy + 19, c)
    for yy in range(cy - 20, cy + 20):
        cv.set(cx - 16, yy, c)
        cv.set(cx + 15, yy, c)
    cv.line(cx - 10, cy + 2, cx - 2, cy + 12, c)
    cv.line(cx - 2, cy + 12, cx + 12, cy - 12, c)
    cv.hline(cx - 10, cy - 12, 20, c)


PICS = [pic_blast, pic_drone, pic_shield, pic_cross, pic_ballot, pic_vote]

# ---------------------------------------------------------------- stories
# All events happened or were first reported on Saturday 28 November 2026
# (AP / Reuters / AFP reporting of the day).
STORIES = [
    dict(n=1, place="KUNAR", region="AFGHANISTAN", color=RED,
         head="BLAST BESIDE SCHOOL KILLS 7 PUPILS",
         fact="MINING-EXPLOSIVES DEPOT BESIDE THE SCHOOL BLOWS UP; 99 HURT, TOLL MAY RISE",
         pin=(665, 225), label=(688, 212)),
    dict(n=2, place="KYIV", region="UKRAINE", color=STEEL,
         head="MOSCOW CLAIMS RECORD 1,246 DRONES DOWNED",
         fact="400+ SAID TO BE AIMED AT MOSCOW; KYIV OFFERS BLACK SEA CEASEFIRE FOR GRAIN EXPORTS",
         pin=(525, 190), label=(470, 158)),
    dict(n=3, place="RIYADH", region="SAUDI ARABIA", color=TEAL,
         head="SAUDIS DOWN HOUTHI MISSILE OVER RIYADH",
         fact="THIRD WEAPON TYPE FIRED AT THE KINGDOM IN 72 HOURS, SAUDI-LED COALITION SAYS",
         pin=(560, 240), label=(578, 252)),
    dict(n=4, place="GAZA", region="GAZA", color=RED_DARK,
         head="ISRAELI STRIKE KILLS TWO MSF STAFF",
         fact="MEDICAL CHARITY SAYS TWO OF ITS STAFF DIED OUTSIDE A CLINIC; 17 MSF STAFF KILLED IN GAZA SO FAR",
         pin=(515, 225), label=(428, 208)),
    dict(n=5, place="VICTORIA", region="AUSTRALIA", color=NAVY,
         head="LABOR LOSES VICTORIA AFTER 12 YEARS IN POWER",
         fact="CONSERVATIVES WIN IN A LANDSLIDE; JESS WILSON TO BE THE STATE'S FIRST ELECTED WOMAN PREMIER",
         pin=(895, 300), label=(800, 272)),
    dict(n=6, place="TAIPEI", region="TAIWAN", color=PURPLE,
         head="TAIWAN VOTES AS CHINA SENDS WARPLANES",
         fact="LOCAL ELECTIONS AND A NUCLEAR VOTE; 33 WARPLANES AND 8 WARSHIPS AROUND THE ISLAND",
         pin=(835, 240), label=(852, 212)),
]

ALSO = [
    "SPAIN VOTES SUNDAY - RIGHT AHEAD IN POLLS - GERMANY: RECORD BUDGET",
    "KENYA CULT LEADER GUILTY OF 123 DEATHS - PERU CRASH KILLS 8",
]

# ---------------------------------------------------------------- layout
MX = 24                      # outer margin
CW = W - 2 * MX              # content width


def draw_header(cv):
    cv.rect(MX, 24, CW, 116, NAVY)
    cv.rect(MX, 136, CW, 4, RED)
    cv.text(48, 44, "THE WORLD TODAY", 4, WHITE, bold=True)
    cv.text(48, 96, "ONE DAY, ONE IMAGE, SIX STORIES", 2, GOLD)
    cv.vline(620, 40, 84, GOLD)
    cv.text(644, 44, "SATURDAY", 3, WHITE, bold=True)
    cv.text(644, 84, "28 NOVEMBER 2026", 3, GOLD, bold=True)


def draw_map(cv):
    x0, y0, w, h = MX, 148, CW, 164
    cv.rect(x0, y0, w, h, SEA)
    cv.rect(x0, y0, w, 2, NAVY)
    cv.rect(x0, y0 + h - 2, w, 2, NAVY)
    cv.text(x0 + 14, y0 + 8, "WHERE IT HAPPENED", 2, NAVY, bold=True)
    # simplified continents (abstract blobs, not a precise map)
    for (cx, cy, rx, ry) in [
            (150, 212, 95, 40), (300, 172, 18, 11),      # N America, Greenland
            (265, 278, 42, 36),                          # S America
            (505, 196, 55, 24),                          # Europe
            (520, 256, 48, 40),                          # Africa
            (700, 216, 170, 52),                         # Asia
            (838, 272, 30, 11), (862, 286, 20, 9),       # SE Asia islands
            (878, 294, 50, 15)]:                         # Australia
        cv.ellipse(cx, cy, rx, ry, LAND)
    for (cx, cy, rx, ry) in [(150, 212, 95, 40), (700, 216, 170, 52)]:
        cv.ellipse(cx, cy, rx - 18, ry - 10, LAND_DARK)
    # pins + labels
    for st in STORIES:
        px, py = st["pin"]
        cv.circle(px, py, 12, RED)
        cv.circle(px, py, 12, RED)
        cv.ring(px, py, 12, 2, WHITE)
        cv.text(px - 3, py - 4, str(st["n"]), 1, WHITE, bold=True)
        lx, ly = st["label"]
        cv.text(lx, ly, st["place"], 2, NAVY, bold=True)
        cv.line(px + 10, py + 6, lx + 4, ly + 14, RED)


def draw_panel(cv, st, x0, y0):
    w, h = 478, 176
    cv.rect(x0, y0, w, h, PANEL)
    cv.rect(x0, y0, w, 2, GREY_LINE)
    cv.rect(x0, y0 + h - 2, w, 2, GREY_LINE)
    cv.rect(x0, y0, 6, h, st["color"])
    # number badge
    cv.circle(x0 + 32, y0 + 32, 19, st["color"])
    cv.text(x0 + 29, y0 + 24, str(st["n"]), 2, WHITE, bold=True)
    # region tag + headline
    cv.text(x0 + 60, y0 + 16, st["region"], 2, st["color"], bold=True)
    hl = wrap(st["head"], 23)
    yy = y0 + 42
    for ln in hl[:2]:
        cv.text(x0 + 60, yy, ln, 2, INK, bold=True)
        yy += 20
    # pictogram, top right
    cv.circle(x0 + w - 44, y0 + 44, 30, PAPER)
    cv.ring(x0 + w - 44, y0 + 44, 30, 2, st["color"])
    PICS[st["n"] - 1](cv, x0 + w - 74, y0 + 14, st["color"])
    # facts, full width below
    fl = wrap(st["fact"], 31)
    yy = y0 + 96
    for ln in fl[:3]:
        cv.text(x0 + 16, yy, ln, 2, INK)
        yy += 20


def draw_also(cv):
    x0, y0, w, h = MX, 896, CW, 76
    cv.rect(x0, y0, w, h, NAVY_DARK)
    cv.text(x0 + 16, y0 + 8, "ALSO TODAY", 2, GOLD, bold=True)
    cv.text(x0 + 16, y0 + 30, ALSO[0], 2, WHITE)
    cv.text(x0 + 16, y0 + 52, ALSO[1], 2, WHITE)


def draw_footer(cv):
    cv.text(MX, 984, "SOURCES: AP - REUTERS - AFP - MARKETS: S&P 500 +1.6%, GOLD $3,668.50 +3.8%, BRENT $90.84",
            1, GREY)


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    cv = Canvas(W, H, PAPER)
    draw_header(cv)
    draw_map(cv)
    positions = [(MX, 320), (MX + 498, 320),
                 (MX, 516), (MX + 498, 516),
                 (MX, 712), (MX + 498, 712)]
    for st, (px, py) in zip(STORIES, positions):
        draw_panel(cv, st, px, py)
    draw_also(cv)
    draw_footer(cv)
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    data = cv.png()
    with open(path, "wb") as fh:
        fh.write(data)
    os.chmod(path, 0o644)
    print("wrote %s (%d bytes)" % (path, len(data)))


if __name__ == "__main__":
    main()
