"""Tiny Robot Coffee Buddy Art Jam — Entry 2: "Cheers to the Morning!"

A tiny round robot toasts the viewer with a coffee mug raised high in one
hand, waving hello with the other, huge open-mouth smile. Drawn
deterministically with Pillow: fixed coordinates, no randomness, no external
files. Renders at 2x and downscales to a clean 1024x1024 PNG at
/output/entry.png. Re-running produces a byte-identical file.
"""

import hashlib
import math
import os
from PIL import Image, ImageDraw, ImageFilter

OUT = "/output/entry.png"
SIZE = 1024
SS = 2  # supersample factor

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


def s(v):
    """Scale a 1024-space coordinate to the supersampled canvas."""
    return v * SS


def box(x0, y0, x1, y1):
    return [s(x0), s(y0), s(x1), s(y1)]


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def draw_heart(d, cx, cy, r, fill):
    """A small heart centred at (cx, cy) with lobe radius r."""
    d.ellipse(box(cx - r, cy - r, cx, cy + r * 0.4), fill=fill)
    d.ellipse(box(cx, cy - r, cx + r, cy + r * 0.4), fill=fill)
    d.polygon([(s(cx - r), s(cy)), (s(cx + r), s(cy)),
               (s(cx), s(cy + r * 1.5))], fill=fill)


def main():
    W = SIZE * SS
    img = Image.new("RGB", (W, W))
    d = ImageDraw.Draw(img)

    # --- Background: vertical sunrise gradient. ---
    grad = Image.new("RGB", (1, W))
    gd = ImageDraw.Draw(grad)
    for y in range(W):
        gd.point((0, y), fill=lerp(TOP, BOTTOM, y / (W - 1)))
    img.paste(grad.resize((W, W)))

    # --- Soft sun glow behind the robot. ---
    glow = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse(box(512 - 340, 400 - 340, 512 + 340, 400 + 340),
               fill=SUN + (255,))
    glow = glow.filter(ImageFilter.GaussianBlur(90 * SS // 2))
    img.paste(Image.alpha_composite(img.convert("RGBA"), glow).convert("RGB"),
              (0, 0))

    d = ImageDraw.Draw(img)

    # --- Ground shadow. ---
    shadow = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    sd.ellipse(box(290, 905, 734, 945), fill=(120, 60, 20, 70))
    shadow = shadow.filter(ImageFilter.GaussianBlur(8 * SS))
    img.paste(Image.alpha_composite(img.convert("RGBA"), shadow).convert("RGB"),
              (0, 0))
    d = ImageDraw.Draw(img)

    # --- Feet. ---
    d.ellipse(box(400, 868, 482, 908), fill=TEAL_DARK)
    d.ellipse(box(542, 868, 624, 908), fill=TEAL_DARK)

    # --- Waving arm (viewer left) + hand + fingers. ---
    d.line([(s(364), s(600)), (s(225), s(480))], fill=TEAL, width=44 * SS)
    d.ellipse(box(215 - 34, 470 - 34, 215 + 34, 470 + 34), fill=TEAL)
    for fx, fy in [(185, 420), (215, 406), (245, 420)]:
        d.ellipse(box(fx - 14, fy - 14, fx + 14, fy + 14), fill=TEAL)
    # Two short motion strokes beside the waving hand.
    d.arc(box(128, 396, 196, 476), start=90, end=270,
          fill=TEAL_DARK, width=6 * SS)
    d.arc(box(104, 412, 156, 468), start=90, end=270,
          fill=TEAL_DARK, width=5 * SS)

    # --- Body. ---
    d.rounded_rectangle(box(340, 500, 684, 890), radius=120 * SS,
                        fill=TEAL, outline=TEAL_DARK, width=6 * SS)
    # Belly panel + a small coffee-bean emblem on it.
    d.rounded_rectangle(box(400, 640, 624, 860), radius=90 * SS, fill=CREAM)
    d.ellipse(box(482, 720, 542, 780), fill=COFFEE)
    d.line([(s(512), s(726)), (s(506), s(750)), (s(514), s(774))],
           fill=CREAM, width=5 * SS, joint="curve")

    # --- Raised arm (viewer right) holding the mug up. ---
    d.line([(s(660), s(600)), (s(790), s(380))], fill=TEAL, width=44 * SS)
    d.ellipse(box(795 - 34, 365 - 34, 795 + 34, 365 + 34), fill=TEAL)

    # --- Head. ---
    d.ellipse(box(512 - 175, 380 - 175, 512 + 175, 380 + 175), fill=TEAL,
              outline=TEAL_DARK, width=6 * SS)
    # Ears.
    d.ellipse(box(330 - 28, 380 - 28, 330 + 28, 380 + 28), fill=GOLD,
              outline=TEAL_DARK, width=5 * SS)
    d.ellipse(box(694 - 28, 380 - 28, 694 + 28, 380 + 28), fill=GOLD,
              outline=TEAL_DARK, width=5 * SS)
    # Antenna.
    d.line([(s(512), s(210)), (s(512), s(150))], fill=TEAL_DARK,
           width=10 * SS)
    d.ellipse(box(512 - 22, 135 - 22, 512 + 22, 135 + 22), fill=GOLD,
              outline=TEAL_DARK, width=5 * SS)

    # --- Face: big eyes, open-mouth smile, blush. ---
    for ex in (440, 584):
        d.ellipse(box(ex - 42, 360 - 42, ex + 42, 360 + 42), fill=WHITE,
                  outline=TEAL_DARK, width=4 * SS)
        d.ellipse(box(ex - 20, 364 - 20, ex + 20, 364 + 20), fill=DARK)
        d.ellipse(box(ex + 6, 350 - 7, ex + 20, 350 + 7), fill=WHITE)
    # Happy raised eyebrows.
    d.arc(box(398, 300, 482, 350), start=200, end=340,
          fill=TEAL_DARK, width=7 * SS)
    d.arc(box(542, 300, 626, 350), start=200, end=340,
          fill=TEAL_DARK, width=7 * SS)
    # Open smile (bottom half-disc) + tongue.
    d.pieslice(box(448, 420, 576, 520), start=0, end=180, fill=(91, 42, 42))
    d.ellipse(box(490, 465, 534, 500), fill=PINK)

    # Blush (soft, blurred).
    blush = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    bd = ImageDraw.Draw(blush)
    bd.ellipse(box(385 - 26, 440 - 26, 385 + 26, 440 + 26),
               fill=PINK + (200,))
    bd.ellipse(box(639 - 26, 440 - 26, 639 + 26, 440 + 26),
               fill=PINK + (200,))
    blush = blush.filter(ImageFilter.GaussianBlur(6 * SS))
    img.paste(Image.alpha_composite(img.convert("RGBA"), blush).convert("RGB"),
              (0, 0))
    d = ImageDraw.Draw(img)

    # --- The mug, raised high in a toast. ---
    d.rounded_rectangle(box(720, 190, 880, 350), radius=24 * SS,
                        fill=TERRA, outline=TERRA_DARK, width=5 * SS)
    # Cream band.
    d.rounded_rectangle(box(724, 265, 876, 305), radius=12 * SS, fill=CREAM)
    # Coffee surface.
    d.ellipse(box(730, 190, 870, 225), fill=COFFEE)
    # Handle, attached to the mug's right edge.
    d.arc(box(830, 232, 910, 328), start=270, end=90, fill=TERRA,
          width=16 * SS)

    # --- Steam curls (smooth sine S-curves) + a tiny heart in the steam. ---
    def steam_curl(cx, phase):
        pts = []
        for i in range(31):
            t = i / 30
            pts.append((s(cx + 14 * math.sin(t * 3 * math.pi + phase)),
                        s(185 - t * 119)))
        d.line(pts, fill=WHITE, width=10 * SS, joint="curve")

    steam_curl(758, 0.0)
    steam_curl(832, 1.2)
    draw_heart(d, 800, 42, 13, WHITE)

    # --- Downscale to 1024x1024 and save. ---
    img = img.resize((SIZE, SIZE), Image.LANCZOS)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    img.save(OUT, format="PNG")
    data = open(OUT, "rb").read()
    print(f"wrote {OUT}: {img.size[0]}x{img.size[1]} PNG, "
          f"{len(data)} bytes, md5 {hashlib.md5(data).hexdigest()}")


if __name__ == "__main__":
    main()
