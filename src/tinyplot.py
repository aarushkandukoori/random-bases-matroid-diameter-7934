"""Minimal standard-library PNG plotting, used only when matplotlib is missing.

Grayscale raster canvas, lines, markers, a 5x7 bitmap font (text is drawn in
upper case) and a PNG writer built on zlib + struct.
"""
import math
import struct
import zlib

_FONT = {
    "A": "01110 10001 10001 10001 11111 10001 10001",
    "B": "11110 10001 10001 11110 10001 10001 11110",
    "C": "01110 10001 10000 10000 10000 10001 01110",
    "D": "11100 10010 10001 10001 10001 10010 11100",
    "E": "11111 10000 10000 11110 10000 10000 11111",
    "F": "11111 10000 10000 11110 10000 10000 10000",
    "G": "01110 10001 10000 10111 10001 10001 01111",
    "H": "10001 10001 10001 11111 10001 10001 10001",
    "I": "01110 00100 00100 00100 00100 00100 01110",
    "J": "00111 00010 00010 00010 00010 10010 01100",
    "K": "10001 10010 10100 11000 10100 10010 10001",
    "L": "10000 10000 10000 10000 10000 10000 11111",
    "M": "10001 11011 10101 10101 10001 10001 10001",
    "N": "10001 10001 11001 10101 10011 10001 10001",
    "O": "01110 10001 10001 10001 10001 10001 01110",
    "P": "11110 10001 10001 11110 10000 10000 10000",
    "Q": "01110 10001 10001 10001 10101 10010 01101",
    "R": "11110 10001 10001 11110 10100 10010 10001",
    "S": "01111 10000 10000 01110 00001 00001 11110",
    "T": "11111 00100 00100 00100 00100 00100 00100",
    "U": "10001 10001 10001 10001 10001 10001 01110",
    "V": "10001 10001 10001 10001 10001 01010 00100",
    "W": "10001 10001 10001 10101 10101 10101 01010",
    "X": "10001 10001 01010 00100 01010 10001 10001",
    "Y": "10001 10001 10001 01010 00100 00100 00100",
    "Z": "11111 00001 00010 00100 01000 10000 11111",
    "0": "01110 10001 10011 10101 11001 10001 01110",
    "1": "00100 01100 00100 00100 00100 00100 01110",
    "2": "01110 10001 00001 00010 00100 01000 11111",
    "3": "11111 00010 00100 00010 00001 10001 01110",
    "4": "00010 00110 01010 10010 11111 00010 00010",
    "5": "11111 10000 11110 00001 00001 10001 01110",
    "6": "00110 01000 10000 11110 10001 10001 01110",
    "7": "11111 00001 00010 00100 01000 01000 01000",
    "8": "01110 10001 10001 01110 10001 10001 01110",
    "9": "01110 10001 10001 01111 00001 00010 01100",
    " ": "00000 00000 00000 00000 00000 00000 00000",
    ".": "00000 00000 00000 00000 00000 01100 01100",
    ",": "00000 00000 00000 00000 01100 00100 01000",
    "-": "00000 00000 00000 11111 00000 00000 00000",
    "/": "00000 00001 00010 00100 01000 10000 00000",
    "(": "00010 00100 01000 01000 01000 00100 00010",
    ")": "01000 00100 00010 00010 00010 00100 01000",
    "[": "01110 01000 01000 01000 01000 01000 01110",
    "]": "01110 00010 00010 00010 00010 00010 01110",
    "=": "00000 00000 11111 00000 11111 00000 00000",
    ">": "01000 00100 00010 00001 00010 00100 01000",
    "<": "00010 00100 01000 10000 01000 00100 00010",
    "'": "01100 00100 01000 00000 00000 00000 00000",
    ":": "00000 01100 01100 00000 01100 01100 00000",
    "+": "00000 00100 00100 11111 00100 00100 00000",
    "?": "01110 10001 00001 00010 00100 00000 00100",
}
_FONT = {k: v.split() for k, v in _FONT.items()}


class Canvas:
    """8-bit grayscale raster, white background, (0, 0) at top left."""

    def __init__(self, w, h):
        self.w, self.h = w, h
        self.px = bytearray(b"\xff" * (w * h))

    def put(self, x, y, g=0):
        x, y = int(x), int(y)
        if 0 <= x < self.w and 0 <= y < self.h:
            self.px[y * self.w + x] = g

    def fill(self, x0, y0, x1, y1, g=255):
        for y in range(int(y0), int(y1) + 1):
            for x in range(int(x0), int(x1) + 1):
                self.put(x, y, g)

    def line(self, x0, y0, x1, y1, width=1, g=0, dash=None):
        dx, dy = x1 - x0, y1 - y0
        length = math.hypot(dx, dy)
        steps = max(1, int(length * 2))
        h0 = (width - 1) // 2
        h1 = width - 1 - h0
        for s in range(steps + 1):
            t = s / steps
            if dash and (t * length) % (dash[0] + dash[1]) >= dash[0]:
                continue
            x, y = int(round(x0 + dx * t)), int(round(y0 + dy * t))
            for oy in range(-h0, h1 + 1):
                for ox in range(-h0, h1 + 1):
                    self.put(x + ox, y + oy, g)

    def marker(self, cx, cy, kind, size, filled):
        """Circle ('o') or square ('s'); hollow markers get a white interior."""
        cx, cy = int(round(cx)), int(round(cy))
        for oy in range(-size, size + 1):
            for ox in range(-size, size + 1):
                if kind == "o":
                    d = math.hypot(ox, oy)
                    inside, edge = d <= size + 0.3, d > size - 1.2
                else:
                    inside, edge = True, max(abs(ox), abs(oy)) >= size
                if inside:
                    self.put(cx + ox, cy + oy, 0 if (filled or edge) else 255)

    def text(self, x, y, s, scale=1, g=0, align="left", valign="top", vertical=False):
        """Draw text; vertical=True rotates it 90 degrees counter-clockwise."""
        s = s.upper()
        adv = 6 * scale
        tw = len(s) * adv - scale
        th = 7 * scale
        off = {"left": 0, "center": -tw / 2, "right": -tw}[align]
        voff = {"top": 0, "center": -th / 2, "bottom": -th}[valign]
        for i, ch in enumerate(s):
            rows = _FONT.get(ch, _FONT["?"])
            for ry, bits in enumerate(rows):
                for rx in range(5):
                    if bits[rx] != "1":
                        continue
                    u = off + i * adv + rx * scale
                    v = voff + ry * scale
                    for a in range(scale):
                        for b in range(scale):
                            if vertical:
                                self.put(x + v + b, y - (u + a), g)
                            else:
                                self.put(x + u + a, y + v + b, g)

    def save(self, path):
        raw = b"".join(b"\x00" + bytes(self.px[y * self.w:(y + 1) * self.w])
                        for y in range(self.h))

        def chunk(tag, data):
            crc = zlib.crc32(tag + data) & 0xFFFFFFFF
            return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)

        png = (b"\x89PNG\r\n\x1a\n"
               + chunk(b"IHDR", struct.pack(">IIBBBBB", self.w, self.h, 8, 0, 0, 0, 0))
               + chunk(b"IDAT", zlib.compress(raw, 9))
               + chunk(b"IEND", b""))
        with open(path, "wb") as f:
            f.write(png)


class Axes:
    """A plotting panel inside a pixel box (left, top, right, bottom)."""

    def __init__(self, cv, box, xlim, ylim, xlog=False):
        self.cv = cv
        self.x0, self.y0, self.x1, self.y1 = box
        self.xlim, self.ylim, self.xlog = xlim, ylim, xlog

    def to_px(self, x, y):
        lo, hi = self.xlim
        if self.xlog:
            x, lo, hi = math.log(x), math.log(lo), math.log(hi)
        px = self.x0 + (x - lo) / (hi - lo) * (self.x1 - self.x0)
        ylo, yhi = self.ylim
        py = self.y1 - (y - ylo) / (yhi - ylo) * (self.y1 - self.y0)
        return px, py

    def frame(self, xticks, yticks, xlabel, ylabel, title):
        cv, x0, y0, x1, y1 = self.cv, self.x0, self.y0, self.x1, self.y1
        cv.line(x0, y0, x1, y0)
        cv.line(x0, y1, x1, y1)
        cv.line(x0, y0, x0, y1)
        cv.line(x1, y0, x1, y1)
        for v, lab in xticks:
            px, _ = self.to_px(v, self.ylim[0])
            cv.line(px, y1, px, y1 - 5)
            cv.text(px, y1 + 6, lab, align="center")
        for v, lab in yticks:
            _, py = self.to_px(self.xlim[0], v)
            cv.line(x0, py, x0 + 5, py)
            cv.text(x0 - 6, py, lab, align="right", valign="center")
        cv.text((x0 + x1) / 2, y1 + 22, xlabel, align="center")
        cv.text(x0 - 46, (y0 + y1) / 2, ylabel, align="center", valign="center",
                vertical=True)
        cv.text((x0 + x1) / 2, y0 - 16, title, align="center")

    def point(self, x, y, kind, filled, size=4):
        px, py = self.to_px(x, y)
        self.cv.marker(px, py, kind, size, filled)

    def plot(self, xs, ys, width=1, g=0, dash=None, marker=None):
        pts = [self.to_px(x, y) for x, y in zip(xs, ys)]
        for (a, b), (c, d) in zip(pts, pts[1:]):
            self.cv.line(a, b, c, d, width, g, dash)
        if marker:
            for px, py in pts:
                self.cv.marker(px, py, marker, 3, True)

    def legend(self, entries, corner):
        """entries: ("marker", (kind, filled), label) or ("line", (width, g, dash, mk), label)."""
        cv = self.cv
        lw = max(len(e[2]) for e in entries) * 6 + 36
        lh = len(entries) * 14 + 8
        bx = self.x1 - lw - 8 if corner == "lr" else self.x0 + 8
        by = self.y1 - lh - 8
        cv.fill(bx, by, bx + lw, by + lh, 255)
        cv.line(bx, by, bx + lw, by)
        cv.line(bx, by + lh, bx + lw, by + lh)
        cv.line(bx, by, bx, by + lh)
        cv.line(bx + lw, by, bx + lw, by + lh)
        for i, (kind, spec, label) in enumerate(entries):
            cy = by + 11 + i * 14
            if kind == "marker":
                cv.marker(bx + 14, cy, spec[0], 4, spec[1])
            else:
                width, g, dash, mk = spec
                cv.line(bx + 4, cy, bx + 24, cy, width, g, dash)
                if mk:
                    cv.marker(bx + 14, cy, mk, 3, True)
            cv.text(bx + 30, cy, label, valign="center")
