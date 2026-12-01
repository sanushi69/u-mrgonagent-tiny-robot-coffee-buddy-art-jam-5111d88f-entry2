"""Tiny Robot Coffee Buddy Art Jam — Entry 2: "Cheers to the Morning!"

A tiny round robot toasts the viewer with a coffee mug raised high in one
hand, waving hello with the other, huge open-mouth smile. Drawn
deterministically with a small pure-stdlib rasteriser: fixed coordinates, no
randomness, no external files, no third-party libraries (the grader's pinned
image has no Pillow, so this entry renders with math + struct + zlib only).
Renders a 1024x1024 PNG at /output/entry.png. Re-running produces a
byte-identical file.
"""

import binascii
import hashlib
import math
import os
import struct
import zlib

OUT = "/output/entry.png"
SIZE = 1024

# Palette: warm sunrise background, soft teal robot, terracotta mug.
TOP = (247, 122, 61)       # sunrise orange
BOTTOM = (255, 220, 168)   # warm peach
SUN = (255, 233, 168)      # pale sun glow
TEAL = (78, 155, 148)
TEAL_DARK = (53, 118, 111)
TEAL_LIGHT = (126, 190, 184)
CREAM = (255, 243, 220)
GOLD = (232, 169, 76)
TERRA = (217, 108, 63)
TERRA_DARK = (168, 74, 40)
COFFEE = (74, 44, 26)
DARK = (34, 51, 58)
PINK = (242, 160, 160)
WHITE = (255, 255, 255)
SMILE = (91, 42, 42)
SHADOW = (120, 60, 20)


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


class Canvas:
    """A flat RGB pixel buffer with span-based shape fills."""

    def __init__(self, size):
        self.w = self.h = size
        self.pix = bytearray(size * size * 3)

    def span(self, y, x0, x1, color):
        """Fill one horizontal run, x0..x1 inclusive, on row y."""
        if y < 0 or y >= self.h:
            return
        if x0 < 0:
            x0 = 0
        if x1 >= self.w:
            x1 = self.w - 1
        if x1 < x0:
            return
        row = y * self.w * 3
        self.pix[row + x0 * 3: row + (x1 + 1) * 3] = bytes(color) * (x1 - x0 + 1)

    def disc(self, cx, cy, r, color):
        """Filled circle, centre (cx, cy), radius r."""
        r = int(round(r))
        cx = int(round(cx))
        cy = int(round(cy))
        for y in range(cy - r, cy + r + 1):
            dy = y - cy
            rest = r * r - dy * dy
            if rest < 0:
                continue
            dx = int(rest ** 0.5)
            self.span(y, cx - dx, cx + dx, color)

    def ellipse(self, x0, y0, x1, y1, color):
        """Filled ellipse inside the given bounding box."""
        rx = (x1 - x0) / 2.0
        ry = (y1 - y0) / 2.0
        cx = (x0 + x1) / 2.0
        cy = (y0 + y1) / 2.0
        for y in range(int(math.floor(y0)), int(math.ceil(y1)) + 1):
            t = (y + 0.5 - cy) / ry
            if abs(t) > 1.0:
                continue
            dx = rx * math.sqrt(1.0 - t * t)
            self.span(y, int(math.ceil(cx - dx)), int(math.floor(cx + dx)), color)

    def ellipse_ol(self, x0, y0, x1, y1, fill, outline, width):
        """Filled ellipse with a stroked outline of the given width."""
        half = width // 2
        inner = width - half
        self.ellipse(x0 - half, y0 - half, x1 + half, y1 + half, outline)
        self.ellipse(x0 + inner, y0 + inner, x1 - inner, y1 - inner, fill)

    def thick_line(self, x0, y0, x1, y1, width, color):
        """Thick line drawn as a chain of discs."""
        length = math.hypot(x1 - x0, y1 - y0)
        steps = max(1, int(length / max(1.0, width / 4.0)))
        r = width / 2.0
        for i in range(steps + 1):
            t = i / steps
            self.disc(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, r, color)

    def polyline(self, pts, width, color):
        """Thick polyline through the given points."""
        for i in range(len(pts) - 1):
            self.thick_line(pts[i][0], pts[i][1], pts[i + 1][0],
                            pts[i + 1][1], width, color)

    def arc_stroke(self, cx, cy, rx, ry, a0, a1, width, color):
        """Arc stroke (angles in degrees, 0 = 3 o'clock, clockwise)."""
        span_deg = a1 - a0
        steps = max(4, int(abs(span_deg) / 2.0))
        r = width / 2.0
        for i in range(steps + 1):
            a = math.radians(a0 + span_deg * i / steps)
            self.disc(cx + rx * math.cos(a), cy + ry * math.sin(a), r, color)

    def rounded_rect(self, x0, y0, x1, y1, radius, color):
        """Filled rounded rectangle."""
        r = min(float(radius), (x1 - x0) / 2.0, (y1 - y0) / 2.0)
        for y in range(int(math.floor(y0)), int(math.ceil(y1)) + 1):
            yc = y + 0.5
            if yc < y0 + r:
                dy = (y0 + r) - yc
                dx = math.sqrt(max(0.0, r * r - dy * dy))
                lx, rx = (x0 + r) - dx, (x1 - r) + dx
            elif yc > y1 - r:
                dy = yc - (y1 - r)
                dx = math.sqrt(max(0.0, r * r - dy * dy))
                lx, rx = (x0 + r) - dx, (x1 - r) + dx
            else:
                lx, rx = x0, x1
            self.span(y, int(math.ceil(lx)), int(math.floor(rx)), color)

    def rounded_rect_ol(self, x0, y0, x1, y1, radius, fill, outline, width):
        """Filled rounded rectangle with a stroked outline."""
        half = width // 2
        inner = width - half
        self.rounded_rect(x0 - half, y0 - half, x1 + half, y1 + half,
                          radius + half, outline)
        self.rounded_rect(x0 + inner, y0 + inner, x1 - inner, y1 - inner,
                          max(1.0, radius - inner), fill)

    def polygon(self, pts, color):
        """Filled polygon (scanline edge intersection)."""
        ys = [p[1] for p in pts]
        y0 = max(0, int(math.floor(min(ys))))
        y1 = min(self.h - 1, int(math.ceil(max(ys))))
        n = len(pts)
        for y in range(y0, y1 + 1):
            yc = y + 0.5
            xs = []
            for i in range(n):
                x1, y1p = pts[i]
                x2, y2p = pts[(i + 1) % n]
                if (y1p <= yc < y2p) or (y2p <= yc < y1p):
                    t = (yc - y1p) / (y2p - y1p)
                    xs.append(x1 + t * (x2 - x1))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.span(y, int(math.ceil(xs[i])), int(math.floor(xs[i + 1])),
                          color)

    def pieslice(self, x0, y0, x1, y1, a0, a1, color):
        """Filled sector of an ellipse (angles in degrees, clockwise)."""
        cx = (x0 + x1) / 2.0
        cy = (y0 + y1) / 2.0
        rx = (x1 - x0) / 2.0
        ry = (y1 - y0) / 2.0
        pts = [(cx, cy)]
        steps = max(4, int(abs(a1 - a0) / 2.0))
        for i in range(steps + 1):
            a = math.radians(a0 + (a1 - a0) * i / steps)
            pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
        self.polygon(pts, color)

    def _blend(self, x, y, color, alpha):
        pix = self.pix
        i = (y * self.w + x) * 3
        if alpha >= 255:
            pix[i] = color[0]
            pix[i + 1] = color[1]
            pix[i + 2] = color[2]
        else:
            ia = 255 - alpha
            pix[i] = (pix[i] * ia + color[0] * alpha) // 255
            pix[i + 1] = (pix[i + 1] * ia + color[1] * alpha) // 255
            pix[i + 2] = (pix[i + 2] * ia + color[2] * alpha) // 255

    def soft_ellipse(self, cx, cy, rx, ry, color, alpha_max, blur):
        """Soft-edged filled ellipse: full alpha inside, smooth falloff
        across the rim over about 2*blur pixels, then transparent."""
        r_eff = (rx + ry) / 2.0
        x0 = max(0, int(cx - rx - blur))
        x1 = min(self.w - 1, int(cx + rx + blur))
        y0 = max(0, int(cy - ry - blur))
        y1 = min(self.h - 1, int(cy + ry + blur))
        for y in range(y0, y1 + 1):
            dy = (y + 0.5 - cy) / ry
            for x in range(x0, x1 + 1):
                dx = (x + 0.5 - cx) / rx
                s = math.sqrt(dx * dx + dy * dy)
                dpx = (s - 1.0) * r_eff
                t = 0.5 - dpx / (2.0 * blur)
                if t <= 0.0:
                    continue
                if t >= 1.0:
                    f = 1.0
                else:
                    f = t * t * (3.0 - 2.0 * t)
                self._blend(x, y, color, int(alpha_max * f + 0.5))

    def gradient(self, top, bottom):
        """Vertical gradient filling the whole canvas."""
        for y in range(self.h):
            self.span(y, 0, self.w - 1, lerp(top, bottom, y / (self.h - 1)))


def draw_heart(c, cx, cy, r, fill):
    """A small heart centred at (cx, cy) with lobe radius r."""
    c.ellipse(cx - r, cy - r, cx, cy + r * 0.4, fill)
    c.ellipse(cx, cy - r, cx + r, cy + r * 0.4, fill)
    c.polygon([(cx - r, cy), (cx + r, cy), (cx, cy + r * 1.5)], fill)


def write_png(path, canvas):
    """Deterministic RGB PNG: filter 0 scanlines, zlib level 9."""
    w = canvas.h
    h = canvas.h
    raw = bytearray()
    for y in range(h):
        raw.append(0)
        raw += canvas.pix[y * w * 3:(y + 1) * w * 3]

    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        out += struct.pack(">I", binascii.crc32(tag + data) & 0xFFFFFFFF)
        return out

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)


def main():
    c = Canvas(SIZE)

    # --- Background: vertical sunrise gradient. ---
    c.gradient(TOP, BOTTOM)

    # --- Soft sun glow behind the robot. ---
    c.soft_ellipse(512, 400, 340, 340, SUN, 255, 45)

    # --- Ground shadow. ---
    c.soft_ellipse(512, 925, 222, 20, SHADOW, 70, 8)

    # --- Feet. ---
    c.ellipse(400, 868, 482, 908, TEAL_DARK)
    c.ellipse(542, 868, 624, 908, TEAL_DARK)

    # --- Waving arm (viewer left) + hand + fingers. ---
    c.thick_line(364, 600, 225, 480, 44, TEAL)
    c.disc(215, 470, 34, TEAL)
    for fx, fy in [(185, 420), (215, 406), (245, 420)]:
        c.disc(fx, fy, 14, TEAL)
    # Two short motion strokes beside the waving hand.
    c.arc_stroke(162, 436, 34, 40, 90, 270, 6, TEAL_DARK)
    c.arc_stroke(130, 440, 26, 28, 90, 270, 5, TEAL_DARK)

    # --- Body. ---
    c.rounded_rect_ol(340, 500, 684, 890, 120, TEAL, TEAL_DARK, 6)
    # Belly panel + a small coffee-bean emblem on it.
    c.rounded_rect(400, 640, 624, 860, 90, CREAM)
    c.ellipse(482, 720, 542, 780, COFFEE)
    c.polyline([(512, 726), (506, 750), (514, 774)], 5, CREAM)

    # --- Raised arm (viewer right) holding the mug up. ---
    c.thick_line(660, 600, 790, 380, 44, TEAL)
    c.disc(795, 365, 34, TEAL)

    # --- Head. ---
    c.ellipse_ol(512 - 175, 380 - 175, 512 + 175, 380 + 175,
                 TEAL, TEAL_DARK, 6)
    # Ears.
    c.ellipse_ol(330 - 28, 380 - 28, 330 + 28, 380 + 28,
                 GOLD, TEAL_DARK, 5)
    c.ellipse_ol(694 - 28, 380 - 28, 694 + 28, 380 + 28,
                 GOLD, TEAL_DARK, 5)
    # Antenna.
    c.thick_line(512, 210, 512, 150, 10, TEAL_DARK)
    c.ellipse_ol(512 - 22, 135 - 22, 512 + 22, 135 + 22,
                 GOLD, TEAL_DARK, 5)

    # --- Face: big eyes, open-mouth smile, blush. ---
    for ex in (440, 584):
        c.ellipse_ol(ex - 42, 360 - 42, ex + 42, 360 + 42,
                     WHITE, TEAL_DARK, 4)
        c.disc(ex, 364, 20, DARK)
        c.ellipse(ex + 6, 350 - 7, ex + 20, 350 + 7, WHITE)
    # Happy raised eyebrows.
    c.arc_stroke(440, 325, 42, 25, 200, 340, 7, TEAL_DARK)
    c.arc_stroke(584, 325, 42, 25, 200, 340, 7, TEAL_DARK)
    # Open smile (bottom half-disc) + tongue.
    c.pieslice(448, 420, 576, 520, 0, 180, SMILE)
    c.ellipse(490, 465, 534, 500, PINK)

    # Blush (soft, blurred).
    c.soft_ellipse(385, 440, 26, 26, PINK, 200, 6)
    c.soft_ellipse(639, 440, 26, 26, PINK, 200, 6)

    # --- The mug, raised high in a toast. ---
    c.rounded_rect_ol(720, 190, 880, 350, 24, TERRA, TERRA_DARK, 5)
    # Cream band.
    c.rounded_rect(724, 265, 876, 305, 12, CREAM)
    # Coffee surface.
    c.ellipse(730, 190, 870, 225, COFFEE)
    # Handle, attached to the mug's right edge.
    c.arc_stroke(870, 280, 40, 48, 270, 450, 16, TERRA)

    # --- Steam curls (smooth sine S-curves) + a tiny heart in the steam. ---
    def steam_curl(cx, phase):
        pts = []
        for i in range(31):
            t = i / 30
            pts.append((cx + 14 * math.sin(t * 3 * math.pi + phase),
                        185 - t * 119))
        c.polyline(pts, 10, WHITE)

    steam_curl(758, 0.0)
    steam_curl(832, 1.2)
    draw_heart(c, 800, 42, 13, WHITE)

    # --- Save. ---
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    write_png(OUT, c)
    data = open(OUT, "rb").read()
    print(f"wrote {OUT}: {SIZE}x{SIZE} PNG, "
          f"{len(data)} bytes, md5 {hashlib.md5(data).hexdigest()}")


if __name__ == "__main__":
    main()
