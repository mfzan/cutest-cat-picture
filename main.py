#!/usr/bin/env python3
"""Cutest Cat Picture Showdown (make.fun).

Draws one cute cat picture with Pillow, entirely in code: a round,
smiling calico kitten hugging a blue plush fish, wearing a daisy
crown, in warm window light. No photos, no downloads, no network.

Run:  python3 main.py
Writes /output/entry.png (1024x1024, deterministic PNG).
"""

import math
import os
import stat

from PIL import Image, ImageDraw, ImageFilter

SIZE = 1024          # final image is SIZE x SIZE
SS = 2               # supersample factor for smooth edges
W = SIZE * SS        # working canvas is W x W

OUT_DIR = "/output"
OUT_PATH = os.path.join(OUT_DIR, "entry.png")

# ---- palette (warm, soft, storybook) -------------------------------------
CREAM = (255, 246, 232, 255)
CREAM_DARK = (247, 226, 196, 255)
ORANGE = (242, 166, 90, 255)
ORANGE_DARK = (224, 138, 58, 255)
INK = (58, 51, 64, 255)          # calico black patch
EYE = (51, 36, 28, 255)
PINK = (242, 125, 141, 255)
BLUSH = (255, 179, 193, 110)
FISH = (94, 169, 214, 255)
FISH_DARK = (62, 127, 168, 255)
FISH_BELLY = (205, 234, 247, 255)
DAISY_WHITE = (255, 255, 255, 255)
DAISY_YELLOW = (255, 201, 60, 255)
LEAF = (124, 184, 92, 255)
WALL_TOP = (255, 237, 211)
WALL_BOTTOM = (255, 217, 160)
FLOOR = (233, 184, 119)
FLOOR_LINE = (217, 160, 94)
WHISKER = (160, 139, 122, 255)
GLOW = (255, 214, 140, 90)


def lerp(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def ellipse_poly(cx, cy, rx, ry, rot_deg=0, n=40):
    """Points of a rotated ellipse, for draw.polygon."""
    rot = math.radians(rot_deg)
    pts = []
    for i in range(n):
        t = 2.0 * math.pi * i / n
        x = rx * math.cos(t)
        y = ry * math.sin(t)
        pts.append((cx + x * math.cos(rot) - y * math.sin(rot),
                    cy + x * math.sin(rot) + y * math.cos(rot)))
    return pts


def s(v):
    """Scale a 1024-space coordinate to the working canvas."""
    return v * SS


def daisy(draw, cx, cy, r, petal_n=8):
    """One daisy: white petals around a yellow centre."""
    cx, cy, r = s(cx), s(cy), s(r)
    for i in range(petal_n):
        ang = 2.0 * math.pi * i / petal_n - math.pi / 2.0
        px = cx + math.cos(ang) * r * 0.62
        py = cy + math.sin(ang) * r * 0.62
        draw.polygon(
            ellipse_poly(px, py, r * 0.52, r * 0.26,
                         math.degrees(ang) + 90), fill=DAISY_WHITE)
    draw.ellipse([cx - r * 0.34, cy - r * 0.34,
                  cx + r * 0.34, cy + r * 0.34], fill=DAISY_YELLOW)
    draw.ellipse([cx - r * 0.16, cy - r * 0.20,
                  cx + r * 0.02, cy - r * 0.02], fill=(255, 224, 130, 255))


def sparkle(draw, cx, cy, r):
    """A tiny four-point star."""
    cx, cy, r = s(cx), s(cy), s(r)
    pts = [(cx, cy - r), (cx + r * 0.22, cy - r * 0.22),
           (cx + r, cy), (cx + r * 0.22, cy + r * 0.22),
           (cx, cy + r), (cx - r * 0.22, cy + r * 0.22),
           (cx - r, cy), (cx - r * 0.22, cy - r * 0.22)]
    draw.polygon(pts, fill=(255, 226, 150, 220))


def build():
    img = Image.new("RGBA", (W, W), (255, 237, 211, 255))
    draw = ImageDraw.Draw(img)

    # ---- warm wall: vertical gradient ------------------------------------
    for y in range(W):
        draw.line([(0, y), (W, y)], fill=lerp(WALL_TOP, WALL_BOTTOM, y / W))

    # ---- sun glow, top right ---------------------------------------------
    glow = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    for rad, alpha in ((560, 60), (420, 70), (280, 80)):
        gd.ellipse([W - rad, -rad // 2, W + rad // 3, rad * 3 // 2],
                   fill=(255, 214, 140, alpha))
    glow = glow.filter(ImageFilter.GaussianBlur(90))
    img.alpha_composite(glow)
    draw = ImageDraw.Draw(img)

    # ---- light rays from the top-right corner ----------------------------
    rays = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    rd = ImageDraw.Draw(rays)
    for x0, x1 in ((700, 820), (830, 900), (920, 990)):
        rd.polygon([(s(x0), 0), (s(x1), 0), (s(x1 - 260), W), (s(x0 - 260), W)],
                   fill=(255, 244, 200, 34))
    img.alpha_composite(rays)
    draw = ImageDraw.Draw(img)

    # ---- wooden floor -----------------------------------------------------
    draw.rectangle([0, s(824), W, W], fill=FLOOR + (255,))
    draw.line([(0, s(824)), (W, s(824))], fill=FLOOR_LINE + (255,), width=s(4))
    for x in (140, 380, 620, 860):
        draw.line([(s(x), s(824)), (s(x - 24), W)], fill=FLOOR_LINE + (255,),
                  width=s(3))

    # ---- soft halo behind the kitten --------------------------------------
    halo = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    hd = ImageDraw.Draw(halo)
    hd.ellipse([s(512 - 330), s(430 - 330), s(512 + 330), s(430 + 330)],
               fill=(255, 250, 235, 130))
    halo = halo.filter(ImageFilter.GaussianBlur(60))
    img.alpha_composite(halo)
    draw = ImageDraw.Draw(img)

    # ---- soft floor shadow -------------------------------------------------
    shadow = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    sd.ellipse([s(512 - 300), s(880 - 42), s(512 + 300), s(880 + 42)],
               fill=(120, 70, 30, 90))
    shadow = shadow.filter(ImageFilter.GaussianBlur(26))
    img.alpha_composite(shadow)
    draw = ImageDraw.Draw(img)

    # ---- tail curling out on the right (tube along a curve) ---------------
    _p0, _p1, _p2 = (700, 840), (862, 932), (880, 790)
    for _i in range(41):
        _t = _i / 40.0
        _x = (1 - _t) ** 2 * _p0[0] + 2 * (1 - _t) * _t * _p1[0] + _t ** 2 * _p2[0]
        _y = (1 - _t) ** 2 * _p0[1] + 2 * (1 - _t) * _t * _p1[1] + _t ** 2 * _p2[1]
        draw.ellipse([s(_x - 17), s(_y - 17), s(_x + 17), s(_y + 17)],
                     fill=CREAM)
    draw.ellipse([s(880 - 18), s(790 - 18), s(880 + 18), s(790 + 18)],
                 fill=ORANGE)

    # ---- round body ---------------------------------------------------------
    draw.ellipse([s(512 - 250), s(660), s(512 + 250), s(660 + 300)],
                 fill=CREAM)
    # orange patch on the body's left side
    draw.polygon(ellipse_poly(s(330), s(800), 110, 80, -25),
                 fill=ORANGE)
    draw.ellipse([s(512 - 250), s(660), s(512 + 250), s(660 + 300)],
                 outline=CREAM_DARK, width=s(3))

    # ---- ears (behind the head) ---------------------------------------------
    draw.polygon([(s(330), s(280)), (s(352), s(108)), (s(486), s(236))],
                 fill=CREAM)
    draw.polygon([(s(694), s(280)), (s(672), s(108)), (s(538), s(236))],
                 fill=CREAM)
    draw.polygon([(s(368), s(252)), (s(380), s(158)), (s(452), s(228))],
                 fill=PINK)
    draw.polygon([(s(656), s(252)), (s(644), s(158)), (s(572), s(228))],
                 fill=PINK)
    # calico colour on the ears: orange left, black right
    draw.polygon([(s(330), s(280)), (s(352), s(108)), (s(420), s(210))],
                 fill=ORANGE)
    draw.polygon([(s(694), s(280)), (s(672), s(108)), (s(604), s(210))],
                 fill=INK)

    # ---- round head -----------------------------------------------------------
    head_box = [s(512 - 235), s(430 - 235), s(512 + 235), s(430 + 235)]
    draw.ellipse(head_box, fill=CREAM)

    # calico patches clipped to the head circle
    patch = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    pd = ImageDraw.Draw(patch)
    pd.polygon(ellipse_poly(s(372), s(292), 150, 108, -28), fill=ORANGE)
    pd.polygon(ellipse_poly(s(648), s(272), 132, 96, 22), fill=INK)
    pd.polygon(ellipse_poly(s(300), s(430), 70, 60, -15), fill=ORANGE)
    mask = Image.new("L", (W, W), 0)
    md = ImageDraw.Draw(mask)
    md.ellipse(head_box, fill=255)
    img.paste(patch, (0, 0), Image.composite(
        patch.split()[3], Image.new("L", (W, W), 0), mask))
    draw = ImageDraw.Draw(img)
    draw.ellipse(head_box, outline=CREAM_DARK, width=s(3))

    # ---- face ------------------------------------------------------------------
    # big round eyes
    for ex in (425, 599):
        draw.ellipse([s(ex - 46), s(430 - 46), s(ex + 46), s(430 + 46)],
                     fill=EYE)
        draw.ellipse([s(ex - 30), s(430 - 44), s(ex + 2), s(430 - 12)],
                     fill=(255, 255, 255, 255))
        draw.ellipse([s(ex + 14), s(430 + 16), s(ex + 30), s(430 + 32)],
                     fill=(255, 255, 255, 255))
        # lashes on the outer top corner
        ox = -1 if ex < 512 else 1
        for k, ang in enumerate((-30, -55, -80)):
            a = math.radians(ang if ox < 0 else 180 - ang)
            x0 = ex + math.cos(a) * 46
            y0 = 430 + math.sin(a) * 46
            x1 = ex + math.cos(a) * (46 + 16)
            y1 = 430 + math.sin(a) * (46 + 16)
            draw.line([(s(x0), s(y0)), (s(x1), s(y1))], fill=EYE, width=s(4))

    # blush
    draw.ellipse([s(352 - 36), s(520 - 20), s(352 + 36), s(520 + 20)],
                 fill=BLUSH)
    draw.ellipse([s(672 - 36), s(520 - 20), s(672 + 36), s(520 + 20)],
                 fill=BLUSH)

    # whiskers
    for side in (-1, 1):
        for dy, tilt in ((-18, -14), (2, 0), (22, 14)):
            x0 = 512 + side * 150
            draw.line([(s(x0), s(500 + dy)),
                       (s(x0 + side * 118), s(500 + dy + tilt))],
                      fill=WHISKER, width=s(4))

    # tiny pink nose + smiling "w" mouth
    draw.polygon([(s(492), s(496)), (s(532), s(496)), (s(512), s(522))],
                 fill=PINK)
    draw.arc([s(470), s(500), s(512), s(544)], start=0, end=180,
             fill=INK, width=s(5))
    draw.arc([s(512), s(500), s(554), s(544)], start=0, end=180,
             fill=INK, width=s(5))

    # ---- blue plush fish hugged across the chest ------------------------------
    fish = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    fd = ImageDraw.Draw(fish)
    # forked tail (behind the body), dorsal fin, body (fish faces left)
    fd.polygon([(s(688), s(748)), (s(782), s(696)), (s(748), s(770)),
                (s(782), s(844)), (s(688), s(792))], fill=FISH_DARK)
    fd.polygon(ellipse_poly(s(512), s(770), 205, 88, -4), fill=FISH)
    fd.polygon(ellipse_poly(s(540), s(692), 58, 24, -10), fill=FISH_DARK)
    # pale belly
    fd.polygon(ellipse_poly(s(512), s(800), 170, 50, -4), fill=FISH_BELLY)
    # stitched seam along the belly
    for i in range(9):
        t = i / 8.0
        x = 390 + t * 240
        y = 806 - 12 * math.sin(math.pi * t)
        fd.line([(s(x), s(y)), (s(x + 13), s(y - 2))],
                fill=(255, 255, 255, 220), width=s(4))
    # gill + smile + button eye (head on the left)
    fd.arc([s(440), s(730), s(490), s(800)], start=300, end=140,
           fill=FISH_DARK, width=s(5))
    fd.arc([s(352), s(768), s(392), s(800)], start=0, end=180,
           fill=FISH_DARK, width=s(5))
    fd.ellipse([s(392 - 16), s(748 - 16), s(392 + 16), s(748 + 16)],
               fill=(255, 255, 255, 255))
    fd.ellipse([s(392 - 8), s(748 - 8), s(392 + 8), s(748 + 8)], fill=INK)
    fd.ellipse([s(384), s(740), s(394), s(750)],
               fill=(255, 255, 255, 255))
    fish = fish.rotate(0, resample=Image.BICUBIC, center=(s(512), s(762)))
    img.alpha_composite(fish)
    draw = ImageDraw.Draw(img)

    # ---- paws wrapped over the fish ----------------------------------------------
    for px, rot in ((388, -15), (636, 15)):
        draw.polygon(ellipse_poly(s(px), s(818), 78, 56, rot), fill=CREAM)
        draw.polygon(ellipse_poly(s(px), s(818), 78, 56, rot),
                     outline=CREAM_DARK)
        # toe lines sit on the paw itself, not dangling below it
        for k in (-1, 0, 1):
            draw.line([(s(px + k * 22), s(826)), (s(px + k * 22), s(842))],
                      fill=CREAM_DARK, width=s(3))

    # ---- daisy crown on the forehead ----------------------------------------------
    crown = [(368, 252, 32), (438, 216, 37), (512, 202, 41),
             (586, 216, 37), (656, 252, 32)]
    draw.arc([s(360), s(150), s(664), s(330)], start=200, end=340,
             fill=LEAF, width=s(6))
    for cx, cy, r in crown:
        daisy(draw, cx, cy, r)

    # ---- floating daisies, petals, sparkles ----------------------------------------
    daisy(draw, 150, 706, 30)
    daisy(draw, 884, 640, 26)
    daisy(draw, 900, 300, 22)
    for px, py, rot in ((250, 180, 25), (800, 150, -30), (140, 430, 60),
                        (905, 500, -55)):
        draw.polygon(ellipse_poly(s(px), s(py), 26, 11, rot),
                     fill=(255, 255, 255, 230))
    sparkle(draw, 700, 560, 16)
    sparkle(draw, 300, 640, 12)
    sparkle(draw, 512, 130, 14)
    sparkle(draw, 850, 830, 12)

    # ---- finish: downscale, save -----------------------------------------------------
    img = img.convert("RGB").resize((SIZE, SIZE), Image.LANCZOS)
    os.makedirs(OUT_DIR, exist_ok=True)
    img.save(OUT_PATH, format="PNG", optimize=True)
    os.chmod(OUT_PATH, 0o644)
    return OUT_PATH


def main():
    os.umask(0o022)
    path = build()
    size = os.path.getsize(path)
    print(f"wrote {path} ({size} bytes)")
    assert size <= 1024 * 1024, "entry.png over 1 MiB"


if __name__ == "__main__":
    main()
