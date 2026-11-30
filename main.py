#!/usr/bin/env python3
"""Cutest Cat Picture Showdown (make.fun) -- pure standard library.

Draws one cute cat picture entirely in code: a round, smiling calico
kitten hugging a blue plush fish, wearing a daisy crown, in warm window
light. No photos, no downloads, no network.

Pure Python standard library only (os, math, struct, zlib): the
grader's pinned python3.13 image has no Pillow, so the PNG is encoded
by hand and every shape is drawn into an RGB bytearray with scanline
rasterizers (filled ellipses / polygons via per-row slice assignment,
so a 1024x1024 frame renders in seconds). Output is deterministic:
same bytes every run. The program never touches the /output
directory's permissions; it only writes /output/entry.png and chmods
that file to 0644.

Run:  python3 -P -s main.py
Writes /output/entry.png (1024x1024, <= 1 MiB).
"""

import math
import os
import struct
import zlib

SIZE = 1024
OUT_DIR = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
OUT_PATH = os.path.join(OUT_DIR, "entry.png")


def C(r, g, b):
    return bytes((r, g, b))


def lerp_rgb(a, b, t):
    return bytes((int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3)))


# ---- palette (warm, soft, storybook) -------------------------------------
CREAM = C(255, 246, 232)
CREAM_DARK = C(247, 226, 196)
ORANGE = C(242, 166, 90)
INK = C(58, 51, 64)
EYE = C(51, 36, 28)
PINK = C(242, 125, 141)
BLUSH = C(255, 196, 205)
FISH = C(94, 169, 214)
FISH_DARK = C(62, 127, 168)
FISH_BELLY = C(205, 234, 247)
DAISY_WHITE = C(255, 255, 255)
DAISY_YELLOW = C(255, 201, 60)
DAISY_HI = C(255, 224, 130)
LEAF = C(124, 184, 92)
FLOOR = C(233, 184, 119)
FLOOR_LINE = C(217, 160, 94)
WHISKER = C(160, 139, 122)
WHITE = C(255, 255, 255)
SPARK = C(255, 226, 150)
WALL_TOP = (255, 237, 211)
WALL_BOT = (255, 217, 160)
GLOW_COL = (255, 214, 140)
RAY_COL = (255, 244, 200)
HALO_COL = (255, 250, 235)
SHADOW_COL = (120, 70, 30)


def wall_color(y):
    """Warm wall gradient colour (tuple) at row y."""
    return lerp_rgb(WALL_TOP, WALL_BOT, y / (SIZE - 1))


class Canvas:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.px = bytearray(w * h * 3)

    def _span(self, y, x0, x1, col):
        """Fill row y from x0..x1 inclusive with opaque colour bytes."""
        if y < 0 or y >= self.h:
            return
        x0 = max(0, int(math.ceil(x0)))
        x1 = min(self.w - 1, int(math.floor(x1)))
        if x1 < x0:
            return
        base = (y * self.w + x0) * 3
        self.px[base:base + (x1 - x0 + 1) * 3] = col * (x1 - x0 + 1)

    def rect(self, x0, y0, x1, y1, col):
        for y in range(max(0, y0), min(self.h, y1 + 1)):
            self._span(y, x0, x1, col)

    def _clip_half(self, clip, y):
        """Half-width of the clip ellipse at row y, or None."""
        if clip is None:
            return None
        ccx, ccy, crx, cry = clip
        dy = (y - ccy) / cry
        if abs(dy) >= 1.0:
            return None
        return ccx, crx * math.sqrt(1.0 - dy * dy)

    def ellipse(self, cx, cy, rx, ry, col, clip=None):
        if rx <= 0 or ry <= 0:
            return
        for y in range(max(0, cy - ry), min(self.h, cy + ry + 1)):
            dy = (y - cy) / ry
            if abs(dy) >= 1.0:
                continue
            dx = rx * math.sqrt(1.0 - dy * dy)
            x0, x1 = cx - dx, cx + dx
            ch = self._clip_half(clip, y)
            if ch is not None:
                ccx, cdx = ch
                x0, x1 = max(x0, ccx - cdx), min(x1, ccx + cdx)
            self._span(y, x0, x1, col)

    def disc(self, cx, cy, r, col, clip=None):
        self.ellipse(cx, cy, r, r, col, clip)

    def ellipse_outline(self, cx, cy, rx, ry, t, col):
        if rx <= t or ry <= t:
            return
        for y in range(max(0, cy - ry), min(self.h, cy + ry + 1)):
            dy = (y - cy) / ry
            if abs(dy) >= 1.0:
                continue
            dxo = rx * math.sqrt(1.0 - dy * dy)
            dyi = (y - cy) / (ry - t)
            if abs(dyi) < 1.0:
                dxi = (rx - t) * math.sqrt(1.0 - dyi * dyi)
                self._span(y, cx - dxo, cx - dxi, col)
                self._span(y, cx + dxi, cx + dxo, col)
            else:
                self._span(y, cx - dxo, cx + dxo, col)

    def polygon(self, pts, col, clip=None):
        """Scanline fill of a simple polygon (list of (x, y))."""
        if not pts:
            return
        ys = [p[1] for p in pts]
        y0 = max(0, int(math.ceil(min(ys))))
        y1 = min(self.h - 1, int(math.floor(max(ys))))
        n = len(pts)
        for y in range(y0, y1 + 1):
            xs = []
            for i in range(n):
                x0, yy0 = pts[i]
                x1, yy1 = pts[(i + 1) % n]
                if (yy0 <= y < yy1) or (yy1 <= y < yy0):
                    xs.append(x0 + (y - yy0) * (x1 - x0) / (yy1 - yy0))
            xs.sort()
            ch = self._clip_half(clip, y)
            for j in range(0, len(xs) - 1, 2):
                xa, xb = xs[j], xs[j + 1]
                if ch is not None:
                    ccx, cdx = ch
                    xa, xb = max(xa, ccx - cdx), min(xb, ccx + cdx)
                self._span(y, xa, xb, col)

    def rot_poly(self, cx, cy, rx, ry, deg, n=40):
        rot = math.radians(deg)
        pts = []
        for i in range(n):
            t = 2.0 * math.pi * i / n
            x = rx * math.cos(t)
            y = ry * math.sin(t)
            pts.append((cx + x * math.cos(rot) - y * math.sin(rot),
                        cy + x * math.sin(rot) + y * math.cos(rot)))
        return pts

    def line(self, x0, y0, x1, y1, col, w=1):
        """Bresenham line; width via disc stamps."""
        dx, dy = abs(x1 - x0), -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        r = max(0, w // 2)
        while True:
            if r == 0:
                self._span(y0, x0, x0, col)
            else:
                self.disc(x0, y0, r, col)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def arc(self, cx, cy, rx, ry, a0, a1, col, w=1):
        """Arc in degrees; 0 = 3 o'clock, angles grow clockwise (y down)."""
        if a1 < a0:
            a1 += 360.0
        r = max(0, w // 2)
        a = a0
        while a <= a1:
            t = math.radians(a)
            x = int(round(cx + rx * math.cos(t)))
            y = int(round(cy + ry * math.sin(t)))
            if r == 0:
                self._span(y, x, x, col)
            else:
                self.disc(x, y, r, col)
            a += 2.0

    def ellipse_grad(self, cx, cy, rx, ry, col, alpha, bgfn):
        """Soft radial glow: alpha falls off linearly to 0 at the edge,
        in bands across each row (still slice assignment, no per-pixel
        loop), over a row-known background."""
        bands = 8
        for y in range(max(0, cy - ry), min(self.h, cy + ry + 1)):
            dy = (y - cy) / ry
            if abs(dy) >= 1.0:
                continue
            dx = rx * math.sqrt(1.0 - dy * dy)
            bg = bgfn(y)
            for k in range(bands):
                f0, f1 = k / bands, (k + 1) / bands
                fmid = (f0 + f1) / 2.0
                rho = math.sqrt(fmid * fmid + dy * dy)
                a = alpha * max(0.0, 1.0 - rho)
                if a <= 0.001:
                    continue
                blended = lerp_rgb(bg, col, a)
                self._span(y, cx + dx * f0, cx + dx * f1, blended)
                self._span(y, cx - dx * f1, cx - dx * f0, blended)

    def poly_alpha(self, pts, col, alpha, bgfn):
        """Translucent polygon over a row-known background."""
        if not pts:
            return
        ys = [p[1] for p in pts]
        y0 = max(0, int(math.ceil(min(ys))))
        y1 = min(self.h - 1, int(math.floor(max(ys))))
        n = len(pts)
        for y in range(y0, y1 + 1):
            xs = []
            for i in range(n):
                x0, yy0 = pts[i]
                x1, yy1 = pts[(i + 1) % n]
                if (yy0 <= y < yy1) or (yy1 <= y < yy0):
                    xs.append(x0 + (y - yy0) * (x1 - x0) / (yy1 - yy0))
            xs.sort()
            blended = lerp_rgb(bgfn(y), col, alpha)
            for j in range(0, len(xs) - 1, 2):
                self._span(y, xs[j], xs[j + 1], blended)


def daisy(c, cx, cy, r, petal_n=8):
    for i in range(petal_n):
        ang = 2.0 * math.pi * i / petal_n - math.pi / 2.0
        px = cx + math.cos(ang) * r * 0.62
        py = cy + math.sin(ang) * r * 0.62
        c.polygon(c.rot_poly(px, py, r * 0.52, r * 0.26,
                             math.degrees(ang) + 90, n=24), DAISY_WHITE)
    c.disc(cx, cy, int(round(r * 0.34)), DAISY_YELLOW)
    c.disc(cx - int(r * 0.08), cy - int(r * 0.10), max(2, int(r * 0.14)),
           DAISY_HI)


def sparkle(c, cx, cy, r):
    pts = [(cx, cy - r), (cx + r * 0.22, cy - r * 0.22),
           (cx + r, cy), (cx + r * 0.22, cy + r * 0.22),
           (cx, cy + r), (cx - r * 0.22, cy + r * 0.22),
           (cx - r, cy), (cx - r * 0.22, cy - r * 0.22)]
    c.polygon(pts, SPARK)


def build():
    c = Canvas(SIZE, SIZE)

    # ---- warm wall: vertical gradient ------------------------------------
    for y in range(SIZE):
        c._span(y, 0, SIZE - 1, wall_color(y))

    # ---- sun glow, top right ---------------------------------------------
    for rad, alpha in ((560, 0.22), (420, 0.26), (280, 0.30)):
        c.ellipse_grad(SIZE, 0, rad, rad, GLOW_COL, alpha, wall_color)

    # ---- light rays from the top-right corner ----------------------------
    for x0, x1 in ((700, 820), (830, 900), (920, 990)):
        c.poly_alpha([(x0, 0), (x1, 0), (x1 - 260, SIZE), (x0 - 260, SIZE)],
                     RAY_COL, 0.13, wall_color)

    # ---- wooden floor -----------------------------------------------------
    c.rect(0, 824, SIZE - 1, SIZE - 1, FLOOR)
    c.rect(0, 824, SIZE - 1, 827, FLOOR_LINE)
    for x in (140, 380, 620, 860):
        c.line(x, 824, x - 24, SIZE - 1, FLOOR_LINE, w=3)

    # ---- soft halo behind the kitten --------------------------------------
    c.ellipse_grad(512, 430, 330, 330, HALO_COL, 0.32, wall_color)
    c.ellipse_grad(512, 430, 240, 240, HALO_COL, 0.38, wall_color)

    # ---- soft floor shadow -------------------------------------------------
    c.ellipse_grad(512, 880, 300, 42, SHADOW_COL, 0.35,
                   lambda y: (233, 184, 119))

    # ---- tail curling out on the right (tube along a curve) ---------------
    p0, p1, p2 = (700, 840), (862, 932), (880, 790)
    for i in range(41):
        t = i / 40.0
        x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t ** 2 * p2[0]
        y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t ** 2 * p2[1]
        c.disc(int(round(x)), int(round(y)), 17, CREAM)
    c.disc(880, 790, 18, ORANGE)

    # ---- round body ---------------------------------------------------------
    c.ellipse(512, 810, 250, 150, CREAM)
    c.polygon(c.rot_poly(330, 800, 110, 80, -25), ORANGE,
              clip=(512, 810, 250, 150))
    c.ellipse_outline(512, 810, 250, 150, 3, CREAM_DARK)

    # ---- ears (behind the head) ---------------------------------------------
    c.polygon([(330, 280), (352, 108), (486, 236)], CREAM)
    c.polygon([(694, 280), (672, 108), (538, 236)], CREAM)
    c.polygon([(368, 252), (380, 158), (452, 228)], PINK)
    c.polygon([(656, 252), (644, 158), (572, 228)], PINK)
    c.polygon([(330, 280), (352, 108), (420, 210)], ORANGE)
    c.polygon([(694, 280), (672, 108), (604, 210)], INK)

    # ---- round head -----------------------------------------------------------
    head_clip = (512, 430, 235, 235)
    c.ellipse(512, 430, 235, 235, CREAM)
    c.ellipse(372, 292, 150, 108, ORANGE, clip=head_clip)
    c.ellipse(648, 272, 132, 96, INK, clip=head_clip)
    c.ellipse(300, 430, 70, 60, ORANGE, clip=head_clip)
    c.ellipse_outline(512, 430, 235, 235, 3, CREAM_DARK)

    # ---- face ------------------------------------------------------------------
    for ex in (425, 599):
        c.disc(ex, 430, 46, EYE)
        c.ellipse(ex - 14, 430 - 28, 16, 14, WHITE)
        c.ellipse(ex + 22, 430 + 24, 8, 8, WHITE)
        ox = -1 if ex < 512 else 1
        for ang in (-30, -55, -80):
            a = math.radians(ang if ox < 0 else 180 - ang)
            x0 = ex + math.cos(a) * 46
            y0 = 430 + math.sin(a) * 46
            x1 = ex + math.cos(a) * 62
            y1 = 430 + math.sin(a) * 62
            c.line(int(round(x0)), int(round(y0)),
                   int(round(x1)), int(round(y1)), EYE, w=4)

    # blush
    c.ellipse(352, 520, 36, 20, BLUSH)
    c.ellipse(672, 520, 36, 20, BLUSH)

    # whiskers
    for side in (-1, 1):
        for dy, tilt in ((-18, -14), (2, 0), (22, 14)):
            x0 = 512 + side * 150
            c.line(x0, 500 + dy, x0 + side * 118, 500 + dy + tilt,
                   WHISKER, w=4)

    # tiny pink nose + smiling "w" mouth
    c.polygon([(492, 496), (532, 496), (512, 522)], PINK)
    c.arc(491, 522, 21, 22, 0, 180, INK, w=5)
    c.arc(533, 522, 21, 22, 0, 180, INK, w=5)

    # ---- blue plush fish hugged across the chest ------------------------------
    c.polygon([(688, 748), (782, 696), (748, 770),
               (782, 844), (688, 792)], FISH_DARK)
    c.polygon(c.rot_poly(512, 770, 205, 88, -4), FISH)
    c.polygon(c.rot_poly(540, 692, 58, 24, -10), FISH_DARK)
    c.polygon(c.rot_poly(512, 800, 170, 50, -4), FISH_BELLY)
    for i in range(9):
        t = i / 8.0
        x = 390 + t * 240
        y = 806 - 12 * math.sin(math.pi * t)
        c.line(int(round(x)), int(round(y)),
               int(round(x + 13)), int(round(y - 2)), WHITE, w=4)
    c.arc(465, 765, 25, 35, 300, 140, FISH_DARK, w=5)
    c.arc(372, 784, 20, 16, 0, 180, FISH_DARK, w=5)
    c.disc(392, 748, 16, WHITE)
    c.disc(392, 748, 8, INK)
    c.disc(389, 745, 5, WHITE)

    # ---- paws wrapped over the fish ----------------------------------------------
    for px, rot in ((388, -15), (636, 15)):
        c.polygon(c.rot_poly(px, 818, 82, 60, rot), CREAM_DARK)
        c.polygon(c.rot_poly(px, 818, 78, 56, rot), CREAM)
        for k in (-1, 0, 1):
            c.line(px + k * 22, 826, px + k * 22, 842, CREAM_DARK, w=3)

    # ---- daisy crown on the forehead ----------------------------------------------
    c.arc(512, 240, 152, 90, 200, 340, LEAF, w=6)
    for cx, cy, r in ((368, 252, 32), (438, 216, 37), (512, 202, 41),
                      (586, 216, 37), (656, 252, 32)):
        daisy(c, cx, cy, r)

    # ---- floating daisies, petals, sparkles ----------------------------------------
    daisy(c, 150, 706, 30)
    daisy(c, 884, 640, 26)
    daisy(c, 900, 300, 22)
    for px, py, rot in ((250, 180, 25), (800, 150, -30), (140, 430, 60),
                        (905, 500, -55)):
        c.polygon(c.rot_poly(px, py, 26, 11, rot), C(255, 255, 255))
    sparkle(c, 700, 560, 16)
    sparkle(c, 300, 640, 12)
    sparkle(c, 512, 130, 14)
    sparkle(c, 850, 830, 12)

    return c


def png_bytes(canvas):
    def chunk(kind, data):
        out = struct.pack(">I", len(data)) + kind + data
        return out + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", canvas.w, canvas.h, 8, 2, 0, 0, 0)
    raw = bytearray()
    stride = canvas.w * 3
    for y in range(canvas.h):
        raw.append(0)  # filter: none
        raw += canvas.px[y * stride:(y + 1) * stride]
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
            chunk(b"IDAT", zlib.compress(bytes(raw), 6)) +
            chunk(b"IEND", b""))


def main():
    os.umask(0o022)
    os.makedirs(OUT_DIR, exist_ok=True)
    path = OUT_PATH
    with open(path, "wb") as f:
        f.write(png_bytes(build()))
    # Only the file is chmodded (0644, world-readable for the grader);
    # the /output directory itself is never chmodded.
    try:
        os.chmod(path, 0o644)
    except OSError:
        pass
    size = os.path.getsize(path)
    print(f"wrote {path} ({size} bytes)")
    assert size <= 1024 * 1024, "entry.png over 1 MiB"


if __name__ == "__main__":
    main()
