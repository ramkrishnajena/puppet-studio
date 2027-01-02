#!/usr/bin/env python3
"""Paints the layers of the 2.5D characters for 2D Studio, and packs them: stories/bapi-character.zip.

Run:  .venv/Scripts/python tools/paint25.py [name ...]
Everything is a flat picture, painted here from soft shapes: no photos and no 3D models, so it is original and free to use.
A shape is a distance field in the plane. It is swelled up like a cushion, lit from the upper left with warm light, and painted over.
web/3d/rig25.js puts the layers together, and moves each one by its own depth. Needs numpy, scipy, torch and pillow.
"""
import io
import json
import math
import os
import sys
import zipfile

import numpy as np
import torch
import torch.nn.functional as F
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.environ.get("OUT25") or os.path.join(ROOT, "stories")
DEV = "cuda" if torch.cuda.is_available() else "cpu"
P = 6  # pixels for one stage unit: three times what a 1080p video needs, so zooms stay sharp
T = lambda v: torch.tensor(v, dtype=torch.float32, device=DEV)
lin = lambda h: T([(int(h[i:i + 2], 16) / 255) ** 2.2 for i in (1, 3, 5)])
KEY = np.array([-.46, -.60, .66])
KEY = KEY / np.linalg.norm(KEY)


# ---------- shapes in the plane. x to the right, y down, in stage units ----------
POSES = [{"name": "hands up", "v": {"sL": -2.9, "eL": -.2, "sR": 2.9, "eR": .2}}, {"name": "namaste", "v": {"sL": -.3, "eL": 2.55, "sR": .3, "eR": -2.55}},
         {"name": "arms open", "v": {"sL": -1.3, "eL": -.25, "sR": 1.3, "eR": .25}}, {"name": "thinking", "v": {"sR": .4, "eR": -2.6, "headTilt": .15}}]


def step(a, b, x):
    t = ((x - a) / (b - a)).clamp(0, 1)
    return t * t * (3 - 2 * t)


def egg(x, y, cx, cy, rx, ry):
    u, v = (x - cx) / rx, (y - cy) / ry
    k = torch.sqrt(u * u + v * v + 1e-9)
    g = torch.sqrt((u / rx) ** 2 + (v / ry) ** 2 + 1e-9)
    return k * (k - 1) / g


def join(a, b, k):
    h = (k - (a - b).abs()).clamp(min=0) / k
    return torch.minimum(a, b) - h * h * k * .25


def both(a, b, k=0.):
    return -join(-a, -b, k) if k else torch.maximum(a, b)


def near(x, y, pts, rs):
    """Distance to a line of points with changing width, and how far along it (0 to 1) and to which side the closest place is."""
    pts, d, along, side = np.array(pts, float), None, None, None
    seg = np.linalg.norm(np.diff(pts, axis=0), axis=1)
    tot, s0 = seg.sum(), 0
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        ab = b - a
        t = (((x - a[0]) * ab[0] + (y - a[1]) * ab[1]) / (ab @ ab + 1e-9)).clamp(0, 1)
        q = torch.sqrt((x - a[0] - t * ab[0]) ** 2 + (y - a[1] - t * ab[1]) ** 2 + 1e-9) - (rs[i] + (rs[i + 1] - rs[i]) * t)
        u = (s0 + t * seg[i]) / tot
        sd = ((x - a[0]) * -ab[1] + (y - a[1]) * ab[0]) / (seg[i] + 1e-9)
        if d is None:
            d, along, side = q, u, sd
        else:
            k = q < d
            d, along, side = torch.where(k, q, d), torch.where(k, u, along), torch.where(k, sd, side)
        s0 += seg[i]
    return d, along, side


def curve(a, b, c, n=12):
    t = np.linspace(0, 1, n)[:, None]
    a, b, c = map(np.array, (a, b, c))
    return (1 - t) ** 2 * a + 2 * t * (1 - t) * b + t * t * c


def smooth_row(y, rows):
    """A value that changes softly with the height: rows of (y, value)."""
    from scipy.interpolate import PchipInterpolator
    g = np.linspace(rows[0][0], rows[-1][0], 400)
    tab = T(PchipInterpolator(*zip(*rows))(g).tolist())
    u = ((y - rows[0][0]) / (rows[-1][0] - rows[0][0]) * 399).clamp(0, 398.99)
    i = u.long()
    return tab[i] * (1 - (u - i)) + tab[i + 1] * (u - i)


def noise(x, y, f, seed=0):
    """Soft cloudy noise, -1 to 1."""
    g = torch.Generator().manual_seed(int(seed * 97 + 5))
    o, w = torch.zeros_like(x), 0
    for k in range(3):
        n = torch.rand((1, 1, 64, 64), generator=g).to(DEV) * 2 - 1
        s = f * 2 ** k / 32
        gx, gy = (x * s + .37 * k) % 2 - 1, (y * s + .11 * k) % 2 - 1
        n = F.pad(n[:, :, :63, :63], (0, 1, 0, 1), mode="circular")
        o += F.grid_sample(n, torch.stack([gx, gy], -1)[None], mode="bicubic", align_corners=True)[0, 0] * .5 ** k
        w += .5 ** k
    return o / w * 1.5


def blur(a, r):
    """Blur of a picture (H, W) by r stage units."""
    s = max(.3, r * P)
    k = int(s * 3) | 1
    g = torch.exp(-(torch.arange(-(k // 2), k // 2 + 1, device=DEV).float() / s) ** 2 / 2)
    g = g / g.sum()
    b = F.pad(a[None, None], (k // 2,) * 4, mode="replicate")
    return F.conv2d(F.conv2d(b, g[None, None, None]), g[None, None, :, None])[0, 0]


class Sheet:
    """One layer: a canvas in stage units from (x0, y0) to (x1, y1), with the joint at (0, 0)."""

    def __init__(self, x0, y0, x1, y1):
        self.box = (x0, y0, x1, y1)
        self.w, self.h = round((x1 - x0) * P), round((y1 - y0) * P)
        self.y, self.x = torch.meshgrid(y0 + (torch.arange(self.h, device=DEV) + .5) / P, x0 + (torch.arange(self.w, device=DEV) + .5) / P, indexing="ij")
        self.rgb, self.a = torch.zeros((self.h, self.w, 3), device=DEV), torch.zeros((self.h, self.w), device=DEV)

    def swell(self, d, flat=1.):
        """Height of a cushion with this outline. On a circle it is half a ball."""
        m = (d < 0).float()[None, None]
        u = None
        for s in (16, 8, 4, 2, 1):
            q = F.interpolate(m, size=(max(4, self.h // s), max(4, self.w // s)), mode="area") if s > 1 else m
            u = torch.zeros_like(q) if u is None else F.interpolate(u, size=q.shape[-2:], mode="bilinear")
            px = s / P
            for _ in range(140 if s > 1 else 60):
                v = F.pad(u, (1, 1, 1, 1))
                u = (v[:, :, 1:-1, 2:] + v[:, :, 1:-1, :-2] + v[:, :, 2:, 1:-1] + v[:, :, :-2, 1:-1] + 4 * px * px) / 4 * q
        return torch.sqrt(u[0, 0].clamp(min=0) + .02) * flat

    def light(self, h, albedo, kind="skin", ao=None):
        """Lit colour of a height field. Light goes a little round the edge, redder in skin, like painted soft shadows."""
        gx = F.pad(h[None, None], (1, 1, 1, 1), mode="replicate")[0, 0]
        nx, ny = -(gx[1:-1, 2:] - gx[1:-1, :-2]) * P / 2, -(gx[2:, 1:-1] - gx[:-2, 1:-1]) * P / 2
        k = 1 / torch.sqrt(nx * nx + ny * ny + 1)
        nx, ny, nz = nx * k, ny * k, k
        nl = nx * KEY[0] + ny * KEY[1] + nz * KEY[2]
        wrap = T({"skin": [.55, .34, .26], "hair": [.35, .30, .27], "cloth": [.42, .36, .34]}[kind])
        dif = (((nl[..., None] + wrap) / (1 + wrap)).clamp(min=0)) ** (1.25 + wrap * .5)
        up = .5 - .5 * ny
        o = torch.ones_like(h) if ao is None else ao
        sky, ground = T([.34, .35, .40]), T([.33, .21, .13])
        amb = (sky * up[..., None] + ground * (1 - up[..., None])) * (.55 + .45 * nz[..., None])
        c = albedo * (T([1.02, .92, .76]) * .98 * dif * (.35 + .65 * o[..., None]) + amb * o[..., None] ** T([.85, 1.05, 1.1]))
        hv = np.array([KEY[0], KEY[1], KEY[2] + 1])
        hv /= np.linalg.norm(hv)
        nh = (nx * hv[0] + ny * hv[1] + nz * hv[2]).clamp(0, 1)
        sp = {"skin": (.060, 22), "hair": (.03, 20), "cloth": (.012, 10)}[kind]
        c = c + T([1., .93, .82]) * (sp[0] * nh ** sp[1] * o)[..., None]
        rim = ((1 - nz) ** 2.2 * (nx * .8 + ny * -.25).clamp(min=0))[..., None]   # light from behind on the far edge
        return c + albedo * T([1., .74, .50]) * rim * .55

    def put(self, d, rgb, soft=None, alpha=1.):
        """Lays a colour over the layer inside the shape d. soft: width of the edge in units."""
        a = ((.5 - d * P) if soft is None else step(soft / 2, -soft / 2, d)).clamp(0, 1) * alpha
        self.over(a, rgb)

    def over(self, a, rgb):
        rgb = rgb if rgb.ndim == 3 else rgb.expand(self.h, self.w, 3)
        na = a + self.a * (1 - a)
        self.rgb = (rgb * a[..., None] + self.rgb * (self.a * (1 - a))[..., None]) / na.clamp(min=1e-5)[..., None]
        self.a = na

    def dim(self, k, rgb):
        """Multiplies what is there towards a colour: soft shadows, blush, creases."""
        k = k.clamp(0, 1)[..., None]
        self.rgb = self.rgb * (1 - k + T(rgb) * k)

    def image(self):
        # let the colour run out under the clear edge, so that no dark line shows when the picture is made smaller
        rgb, a = self.rgb * self.a[..., None], self.a
        wide = torch.stack([blur(rgb[..., i], .8) for i in range(3)], -1) / blur(a, .8).clamp(min=1e-4)[..., None]
        c = self.rgb * a[..., None] + wide * (1 - a[..., None])
        c = torch.where((a > .001)[..., None] | (blur(a, .8) > 1e-3)[..., None], c, torch.zeros_like(c)).clamp(0, 1)
        c = torch.cat([c ** (1 / 2.2), a[..., None]], -1)
        c = c + (torch.rand_like(c) - .5) / 255 * (a > .01)[..., None]
        return Image.fromarray((c.clamp(0, 1) * 255).round().byte().cpu().numpy(), "RGBA")


# ---------- Bapi ----------
SKIN, SHIRT, SHORTS, RED = lin("#b87445"), lin("#dfa036"), lin("#6b5038"), lin("#c0281f")
CREAM, INK = lin("#f4ead6"), lin("#1c100c")
HAIR = (lin("#3a2318"), lin("#a9704a"))  # a lock of hair, and the light on it. Other people are painted by changing these, see paint25_village.py


def g2(x, y, cx, cy, rx, ry=None):
    return torch.exp(-((x - cx) / rx) ** 2 / 2 - ((y - cy) / (ry or rx)) ** 2 / 2)


def skin_tone(s, base=None, seed=1):
    return (SKIN if base is None else base) * (1 + .045 * noise(s.x, s.y, .9, seed)[..., None] + .03 * noise(s.x, s.y, 4, seed + 1)[..., None])


def face_outline(x, y):
    d = egg(x, y, 0, -14, 42.5, 44)
    d = join(d, egg(x, y, 0, 8, 41.0, 35), 10)
    d = join(d, egg(x, y, 0, 31, 22, 16.5), 18)
    return join(d, torch.minimum(egg(x, y, -22, 18, 16, 16), egg(x, y, 22, 18, 16, 16)), 14)


EYE = (18.6, 5.0)


def face(eyes=True, outline=None, shade=.55):
    s = Sheet(-50, -64, 50, 54)
    x, y, ax = s.x, s.y, s.x.abs()
    d = (outline or face_outline)(x, y)
    h = s.swell(d, .62)
    h = h + 2.6 * (g2(ax, y, 24, 17, 9.5, 8.5)) + 1.6 * g2(x, y, 0, 41, 8, 5.5)                # cheeks, chin
    h = h + 1.5 * g2(ax, y, 17, -9, 11, 3.6) - 2.0 * g2(ax, y, *EYE, 12.5, 8) + (1.9 if eyes else .4) * g2(ax, y, EYE[0], EYE[1] + .6, 8.6, 6.4)   # brow bone, socket, lid
    h = h + 2.0 * g2(x, y, 0, 29, 13, 7) - .5 * g2(x, y, 0, 24, 1.5, 2.6) - .8 * g2(x, y, 0, 36.2, 6, 1.5)  # round the mouth
    h = h + .9 * g2(x, y, 0, -30, 20, 12)
    c = s.light(blur(h, .55), skin_tone(s))
    s.put(d, c)
    s.dim(.42 * g2(ax, y, 25, 19, 8, 6.4), [1.10, .66, .52])                                    # warm cheeks
    s.dim(.25 * g2(x, y, 0, 41, 7, 4.5), [1.06, .78, .68])
    s.dim(.40 * g2(ax, y, 11.5, 1, 4.5, 6), [.74, .56, .52])                                    # beside the bridge of the nose
    s.dim(.30 * g2(ax, y, EYE[0], EYE[1] + 9.5, 8, 1.8), [.72, .56, .54])                       # under the eye
    for sx in (1, -1) if eyes else ():
        q, t, _ = near(x * sx, y, curve((9.2, 1.0), (17, -8.4), (29.0, 1.2), 16), [.2] * 16)   # fold of the upper lid
        s.dim(.60 * torch.exp(-(q.clamp(min=0) / .55) ** 2) * step(0, .18, t) * step(1, .8, t), [.42, .26, .22])
    for sx in (1, -1):
        q, t, _ = near(x * sx, y, curve((14.6, 23), (18.5, 27), (18.6, 32), 10), [.2] * 10)    # the faint smile line
        s.dim(.16 * torch.exp(-(q.clamp(min=0) / 1.0) ** 2) * torch.sin(t * math.pi), [.50, .32, .28])
    s.dim(shade * step(-16, -36, y + .010 * x * x), [.52, .36, .33])                              # shadow of the hair
    s.dim(.34 * step(34, 47, y + .006 * x * x) * step(0, -5, d) + .20 * step(38, 48, y), [.62, .44, .40])
    return s


def lids(whole, sx):
    """The place of one eye with its closed lid, taken from the painted face. (0, 0) is the middle of the eye."""
    s = Sheet(-17, -13, 17, 13)
    i, j = round((EYE[1] - 13 + 64) * P), round((sx * EYE[0] - 17 + 50) * P)
    s.rgb = whole.rgb[i:i + s.h, j:j + s.w].clone()
    s.a = step(1.0, .62, torch.sqrt((s.x / 15.5) ** 2 + (s.y / 12.0) ** 2 + 1e-9))
    return s


def mark():
    """Sandal paste with a red dot."""
    s = Sheet(-5, -22, 5, -6)
    x, y = s.x, s.y - 5.5
    s.put(egg(x, y, 0, -19.5, 1.75, 5.2) + .35 * noise(x, y, 6, 3), CREAM * T([.95, .86, .66]), .9, .88)
    s.put(egg(x, y, 0, -16.6, 1.25, 1.35), lin("#b5251c"), .5, .95)
    return s


def nose():
    """Alone, with soft edges, so that it can slide over the face when the head turns."""
    s = Sheet(-15, -14, 15, 29)
    x, y, ax = s.x, s.y, s.x.abs()
    h = 3.4 * g2(x, y, 0, 15.6, 4.7, 4.2) + 2.2 * g2(x, y, 0, 5, 3.0, 8) + 1.9 * g2(ax, y, 5.9, 17.0, 2.5, 2.5)
    c = s.light(blur(h * 1.12 + 5, .4), skin_tone(s) * T([1.03, .95, .92]))
    s.over(step(1.02, .62, torch.sqrt((x / 11.5) ** 2 + ((y - 9) / 17.0) ** 2 + 1e-9)) * step(-10, 6, y), c)
    s.dim(.34 * g2(x, y, .3, 14.5, 4.6, 4), [1.06, .70, .58])
    s.dim(.55 * g2(x, y, 1.2, 21.0, 5.6, 1.3), [.50, .32, .28])                                 # its shadow
    for sx in (1, -1):
        s.put(egg(x * sx - (y - 18.9) * .5, y, 3.3, 19.1, 1.55, .85), lin("#3a170f"), .9, .80)   # nostrils
        q, _, _ = near(x * sx, y, curve((7.3, 13.8), (9.2, 17), (6.6, 19.4), 8), [.1] * 8)
        s.dim(.38 * torch.exp(-(q.clamp(min=0) / .7) ** 2), [.50, .32, .28])
    s.over(.42 * g2(x, y, -1.3, 13.6, 1.25, 1.05), T([1., .88, .74]))
    s.over(.13 * g2(x, y, -.7, 3, .9, 5), T([1., .88, .74]))
    return s


def ear(sx):
    s = Sheet(-10, -16, 10, 17)
    x, y = s.x * sx, s.y
    d = join(egg(x + .16 * y, y, .8, -2, 6.6, 11.6), egg(x, y, -2.4, 9.0, 3.9, 4.2), 5)
    h = s.swell(d, .55) - 1.5 * g2(x + .16 * y, y, .6, -1, 2.9, 6.2)
    s.put(d, s.light(blur(h, .4), skin_tone(s) * T([1.04, .88, .82])))
    s.dim(.62 * g2(x + .16 * y, y, .2, .5, 2.4, 5.2), [.52, .28, .22])
    q, _, _ = near(x, y, curve((-1.5, -9.2), (6.6, -11), (4.6, 2), 12), [.1] * 12)
    s.dim(.35 * torch.exp(-(q.clamp(min=0) / .7) ** 2), [.50, .30, .26])
    s.dim(.45 * step(-1, -7, x), [.55, .38, .34])
    return s


def brow(sx):
    s = Sheet(-13, -6, 13, 6)
    x, y = s.x * sx, s.y
    mid, t, side = near(x, y, curve((-9.8, 1.6), (-1, -4.0), (11.0, 1.8), 18), [.01] * 18)
    w = 2.0 * step(-.02, .14, t) * (1 - .78 * step(.45, 1.0, t))
    s.put(mid - w, lin("#2a1710"), 1.1, .86)
    rng = np.random.default_rng(4)
    for i in range(70):
        u = rng.uniform(.0, .97)
        p = curve((-9.8, 1.6), (-1, -4.0), (11.0, 1.8), 101)[int(u * 100)]
        o = rng.uniform(-.8, .9) * 2.0 * min(1, u * 6 + .25) * (1 - .75 * max(0, u - .45) / .55)
        a = -1.05 + 1.35 * u ** .7 + rng.normal(0, .12)
        ln = rng.uniform(2.0, 3.4)
        q, tt, _ = near(x, y, [(p[0] - .6, p[1] + o), (p[0] - .6 + ln * math.cos(a) * .6, p[1] + o + ln * math.sin(a) * .55), (p[0] - .6 + ln * math.cos(a * .6), p[1] + o + ln * math.sin(a * .6) * .8)], [.30, .24, .06])
        s.put(q, lin("#1b0e0a") * (1 + rng.uniform(0, .8)), .35, .8)
    return s


def iris():
    s = Sheet(-7, -7, 7, 7)
    x, y = s.x, s.y
    r, a = torch.sqrt(x * x + y * y), torch.atan2(y, x)
    c = lin("#4a2412") * (.55 + .85 * step(6.0, 2.4, r))[..., None]
    ray = .5 + .5 * torch.sin(a * 34 + 2.4 * torch.sin(a * 9 + 1))
    c = c * (1 + .35 * ray * step(5.6, 3, r))[..., None] + lin("#b46a2c")[None, None] * (.55 * step(-1, 5.0, y) * step(6.0, 4.0, r) * step(2.2, 3.6, r))[..., None]
    s.put(r - 6.0, c, .5)
    s.dim(step(4.9, 6.0, r) * .8, [.25, .18, .16])
    s.put(r - 2.75, lin("#0a0504"), .5)
    s.dim(.55 * step(1.0, -6, y), [.42, .36, .36])
    return s


def lock(s, pts, w, tone, hi, rng):
    """One lock of hair: dark at the edges, lighter along the middle, with fine strands and a soft band of light."""
    n = len(pts)
    u = np.linspace(0, 1, n)
    rs = w * np.minimum(1, u * 3.2 + .45) * (1 - u ** 2.6) + .04
    lo, up = pts.min(0) - w - 1.5, pts.max(0) + w + 1.5
    x0, y0 = s.box[0], s.box[1]
    i0, i1 = max(0, int((lo[1] - y0) * P)), min(s.h, int((up[1] - y0) * P) + 1)
    j0, j1 = max(0, int((lo[0] - x0) * P)), min(s.w, int((up[0] - x0) * P) + 1)
    if i1 - i0 < 2 or j1 - j0 < 2:
        return
    x, y = s.x[i0:i1, j0:j1], s.y[i0:i1, j0:j1]
    d, t, sd = near(x, y, pts, rs)
    r = T(np.interp(np.linspace(0, 1, 101), u, rs).tolist())[(t * 100).long()].clamp(min=.1)
    v = (sd / r).clamp(-1, 1)
    strand = .5 + .5 * torch.sin(v * 9 + 2.0 * torch.sin(t * 5 + tone * 9)) * .7
    body = (1 - .62 * v.abs() ** 2.2) * (.72 + .36 * strand) * (.60 + .55 * t)
    band = torch.exp(-((y - hi) / 6.5) ** 2) * (1 - v.abs()) ** .8 * (.45 + .55 * strand)
    lit = (.80 - .28 * step(-6, 34, x)) * tone
    c = HAIR[0] * (body * lit * 1.05)[..., None] + HAIR[1] * (band * .40 * lit)[..., None]
    a = (.5 - d * P * .8).clamp(0, 1)
    sh = step(1.5, -.4, d) * .38                                          # each lock darkens what lies under it
    R, A = s.rgb[i0:i1, j0:j1], s.a[i0:i1, j0:j1]
    R = R * (1 - sh * (1 - a))[..., None]
    na = a + A * (1 - a)
    s.rgb[i0:i1, j0:j1] = (c * a[..., None] + R * (A * (1 - a))[..., None]) / na.clamp(min=1e-5)[..., None]
    s.a[i0:i1, j0:j1] = na


def hair():
    s = Sheet(-58, -80, 58, 20)
    x, y = s.x, s.y
    d = egg(x, y, 0, -19, 47.5, 51)
    brim = T([0.]) - 29 + .0085 * (x + 4) ** 2 * (x < 60)
    d = both(d, y - brim.clamp(max=3), 4)
    s.put(d + 2.5, lin("#24140d").expand(s.h, s.w, 3))
    rng = np.random.default_rng(11)
    crown = np.array([9., -64.])
    L = []
    for i in range(150):  # the round of the head: locks that follow it down on both sides of the crown
        a = -math.pi * rng.uniform(-.06, 1.06)
        way = 1 if a > -1.30 + rng.normal(0, .08) else -1
        r0 = rng.uniform(.80, .985)
        ring = lambda t, r: np.array([47.5 * r * math.cos(t), -19 + 51 * r * math.sin(t)])
        L.append((r0, curve(ring(a, r0), ring(a + way * .22, r0 + .035), ring(a + way * rng.uniform(.36, .55), r0 + rng.uniform(.0, .055)), 12)))
    for r0, c in sorted(L, key=lambda v: -v[0]):
        lock(s, c, rng.uniform(2.6, 4.2), rng.uniform(.80, 1.12), -52, rng)
    L = []
    for ring_, (n, ln, wd) in enumerate(((34, 1.00, 4.3), (34, .84, 4.2), (30, .66, 4.0), (26, .47, 3.7), (18, .30, 3.2))):
        for i in range(n):
            a = -math.pi * 1.10 + (i + rng.uniform(-.35, .35)) / (n - 1) * math.pi * 1.20 * 1.0 + math.pi * .5 + math.pi / 2
            L.append((ring_, a, ln * rng.uniform(.90, 1.10), wd * rng.uniform(.75, 1.2)))
    for ring_, a, ln, wd in sorted(L, key=lambda v: (v[0], abs(v[1] - math.pi / 2) < .9, rng.random())):
        # end of the lock on the edge of the hair: temples low, fringe over the forehead, swept to the left of the picture
        dx, dy = math.cos(a), math.sin(a)
        ex = 50 * dx
        edge = -18.5 + 3.5 * math.sin(ex * .33 + 1) if abs(ex) < 34 else -15 + (abs(ex) - 34) * 1.15
        rim = np.array([ex * (1.0 if dy > 0 else 1.02), edge if dy > -.05 else -19 + 51 * dy * 1.02])
        sweep = -7.5 * max(0, 1 - abs(ex) / 40) - 2 + rng.normal(0, 2.0)
        end = crown + (rim + np.array([sweep, rng.normal(0, 1.4)]) - crown) * ln
        start = crown + (end - crown) * rng.uniform(.04, .16) + rng.normal(0, 1.2, 2)
        out = (start + end) / 2 - np.array([0, -19.])
        bulge = (start + end) / 2 + out / (np.linalg.norm(out) + 1e-6) * np.linalg.norm(end - start) * .20 + np.array([2.0 if abs(ex) < 38 else 0, 0])
        lock(s, curve(start, bulge, end, 14), wd, rng.uniform(.82, 1.22), -44 + .006 * ex * ex + rng.normal(0, 1.5), rng)
    for i in range(11):  # loose ends against the sky
        a = -math.pi * rng.uniform(.08, .92)
        p = np.array([47 * math.cos(a), -19 + 50.5 * math.sin(a)])
        t = np.array([-math.sin(a), math.cos(a)]) * (1 if math.cos(a) > .18 else -1)
        lock(s, curve(p - t * 7, p + np.array([math.cos(a), math.sin(a)]) * 1.0, p + t * 5 + np.array([math.cos(a), math.sin(a)]) * rng.uniform(2, 5), 10), rng.uniform(1.0, 1.9), 1., -60, rng)
    return s


def hair_back():
    s = Sheet(-52, -62, 52, 44)
    d = join(egg(s.x, s.y, 0, -14, 44.5, 46), egg(s.x, s.y, 0, 14, 33, 20), 10)
    s.put(d, lin("#180d09").expand(s.h, s.w, 3))
    rng = np.random.default_rng(5)
    for i in range(46):
        x0 = rng.uniform(-35, 35)
        lock(s, curve((x0, -8), (x0 * 1.16, 14), (x0 * .98 + rng.normal(0, 2), 30 - .012 * x0 * x0 + rng.normal(0, 2)), 10), rng.uniform(2.4, 3.6), rng.uniform(.5, .75), -90, rng)
    return s


def folds(s, lines, seed=0):
    """Creases of cloth: each line is a soft valley with a ridge on its lit side."""
    h = torch.zeros_like(s.x)
    for pts, w, k in lines:
        q, t, sd = near(s.x, s.y, curve(*pts, 14), [.01] * 14)
        e = torch.sin(t.clamp(0, 1) * math.pi).clamp(min=0) ** 1.2
        h += k * e * (torch.exp(-((sd.sign() * q - w * .9) / w) ** 2) * .8 - torch.exp(-(q / w) ** 2))
    return h


def cloth(s, d, base, lines, flat=.5, seed=0, grain=1.):
    h = blur(s.swell(d, flat), .5) + folds(s, lines) + .9 * noise(s.x, s.y, .055, seed) + .06 * noise(s.x, s.y, .5, seed + 4)
    weave = 1 + grain * (.030 * noise(s.x, s.y, 14, seed + 1) + .035 * torch.sin(s.x * 9.5) * torch.sin(s.y * 9.5))
    return s.light(h, base * weave[..., None] * (1 + .07 * noise(s.x, s.y, .06, seed + 2)[..., None]), "cloth")


def body():
    """Neck, chest and shirt. (0, 0) is the middle of the hips, the neck is at -118."""
    s = Sheet(-54, -146, 54, 12)
    x, y, ax = s.x, s.y, s.x.abs()
    n = join(both(ax - 12.8 - .0022 * (y + 128).clamp(min=-30) ** 2 * (y > -128), -146 - y), egg(x, y, 0, -104, 26, 11), 10)
    s.put(both(n, y + 84), s.light(blur(s.swell(n, .55), .5) - .9 * g2(ax, y, 7, -107.5, 7, 1.5) - .8 * g2(x, y, 0, -106, 1.8, 2.5), skin_tone(s)))
    s.dim(.80 * step(-113, -132, y - .012 * x * x), [.50, .33, .30])                             # shadow of the chin
    half = smooth_row(y, [(-118, 15), (-113.5, 21), (-109.5, 33), (-104, 41.5), (-95, 43.0), (-80, 40.5), (-55, 37.5), (-30, 38), (-6, 41.5), (12, 42.5)])
    d = both((ax - half) * .9, both(-118.5 - y, y - 5.5 - 1.4 * torch.sin(x * .09 + 1), 2), 3)
    neck = torch.maximum(ax - (-93 - y) * .46 - .6, y + 91)                                      # the open collar
    d = torch.maximum(d, -neck)
    L = [(((-37, -84), (-26, -76), (-12, -79)), 2.2, .9), (((38, -86), (28, -74), (13, -72)), 2.2, .9), (((-38, -40), (-20, -33), (-3, -37)), 2.4, .8), (((39, -34), (22, -25), (6, -30)), 2.4, .9),
         (((-40, -14), (-24, -6), (-8, -12)), 2.6, .9), (((41, -12), (26, -4), (10, -10)), 2.2, .8), (((-30, -60), (-26, -30), (-31, 2)), 3.0, .7), (((30, -62), (25, -28), (29, 3)), 3.0, .8), (((-9, -50), (-12, -25), (-9, 4)), 2.6, .5)]
    s.put(d, cloth(s, d, SHIRT, L, .50, 3))
    s.dim(.40 * step(-97, -112, y) * step(30, 12, ax), [.60, .46, .42])
    # the front edge with its stitches, and buttons
    s.dim(.60 * torch.exp(-((x - 3.9) / .42) ** 2) * (y > -90) * (d < -.4), [.42, .32, .26])
    s.dim(.26 * step(3.4, .2, x - 3.9) * (x > 3.9) * (y > -90) * (d < 0), [.52, .42, .36])
    s.dim(.30 * (torch.exp(-((x + 3.1) / .22) ** 2)) * (torch.sin(y * 3.4) > -.2) * (y > -90) * (d < -.6), [.45, .34, .28])
    for by in (-80, -60, -40, -20):
        s.dim(.55 * g2(x, y, .9, by + .9, 1.9), [.45, .34, .30])
        b = egg(x, y, .4, by, 1.75, 1.75)
        s.put(b, s.light(s.swell(b, .5), lin("#eadcbd").expand(s.h, s.w, 3), "cloth"))
        for hx, hy in ((-.45, -.45), (.45, .45)):
            s.put(egg(x, y, .4 + hx, by + hy, .27, .27), lin("#5b4026"), .2)
    for sx in (1, -1):  # collar
        q = x * sx
        c = both(both(-(q - 1.5 - (-91 - y) * .50), egg(q, y, 14, -105, 15.5, 13.5), 1.2), q * .55 - y - 124 + 0 * q, 1)
        s.dim(.45 * step(3.2, -.5, c) * (c > -.3) * (d < 0), [.50, .38, .32])
        s.put(c, cloth(s, c, SHIRT * 1.06, [], .30, 8))
        s.dim(.30 * torch.exp(-((c + 1.4) / .22) ** 2) * (torch.sin((x + y) * 3.2) > -.3), [.50, .38, .30])
    # a mended place: a blue patch with big stitches
    u, v = (x + 25) * .995 + (y + 17) * .09, (y + 17) * .995 - (x + 25) * .09
    p = torch.maximum(u.abs() - 7.2, v.abs() - 7.6) + .25 * noise(x, y, 3, 9)
    s.dim(.45 * step(1.6, -.3, p), [.55, .44, .40])
    s.put(p, cloth(s, p, lin("#56808c"), [(((-30, -20), (-24, -15), (-19, -18)), 1.6, .4)], .16, 12, 1.6))
    st = torch.minimum((torch.maximum(u.abs() - 6.1, v.abs() - 6.5)).abs() - .27, 9 * torch.ones_like(u))
    s.put(torch.maximum(st, -(torch.sin((u - v) * 2.6) + .1)), CREAM * .8, .3, .9)
    # black thread with a silver charm
    q, _, _ = near(x, y, curve((-11.5, -116), (0, -88.5), (11.5, -116), 20), [.42] * 20)
    s.dim(.35 * step(1.4, 0, q - .2) * (y < -93), [.5, .36, .32])
    s.put(torch.maximum(q, y + 99.5), INK, .3)
    c = both(x.abs() - 3.4, (y + 101.0).abs() - 1.55, .8)
    s.put(c, s.light(s.swell(c, .9), lin("#c9c3b4").expand(s.h, s.w, 3), "cloth") * 1.15)
    s.dim(.5 * (torch.exp(-((x.abs() - 2.3) / .28) ** 2)) * (c < 0), [.4, .4, .42])
    return s


def scarf(sx, long):
    """One end of the gamucha. (0, 0) is where it lies on the shoulder; it hangs down."""
    s = Sheet(-20, -14, 20, long + 8)
    x, y = s.x, s.y
    mid = smooth_row(y, [(-14, -5.0 * sx), (-6, -3.4 * sx), (8, 0), (30, .6 * sx), (long + 8, 0)])
    half = smooth_row(y, [(-14, 6.5), (-5, 8.6), (10, 10.2), (40, 11.2), (long + 8, 12.0)])
    u = (x - mid) / half
    d = both((u.abs() - 1) * half, both(y - long + .5 * torch.sin(x * 1.3), -12 - y + .05 * x * x, 2), 1.4)
    L = [(((-4 * sx, -12), (-4, 30), (-5, long)), 1.9, 1.25), (((3, -12), (3.5, 30), (2.5, long)), 1.7, 1.15), (((7.5, 0), (8, 40), (7, long)), 1.3, .7), (((-8.4, 4), (-8.6, 40), (-9, long)), 1.3, .7)]
    v, w = long - y, u * 11.5
    wob = .25 * noise(x, y, 1.5, 7)
    col = RED.expand(s.h, s.w, 3)
    lay = lambda k, c, c0: c0 * (1 - k[..., None]) + c * k[..., None]
    dark = RED * T([.42, .30, .34])
    chk = torch.maximum(step(.55, .8, torch.sin((w + wob) * 1.62 + .8)), step(.55, .8, torch.sin((y + wob) * 1.62)))
    col = lay(.75 * chk * step(24, 26, v), dark, col)
    white, black = CREAM * .92, INK * 1.3
    bar = lambda a, b: step(a - .25, a + .1, v + wob * .5) * step(b + .25, b - .1, v + wob * .5)
    col = lay(step(.5, .1, (w.abs() - 9.1).abs() - .45), white, col)
    for a, b, c in ((3.2, 4.3, white), (5.2, 5.9, black), (20.3, 21.4, white), (18.7, 19.3, black)):
        col = lay(bar(a, b), c, col)
    zz = torch.floor(((w * .158 + .5) % 1 - .5).abs() * 2 * 6) / 6                               # ikat: stepped temple points
    m = ((v - 12.3) / 5.6).abs() + .05 * noise(x, y, 7, 2)
    col = lay(step(1.04, .96, m + zz * .95), white, col)
    col = lay(step(.64, .56, m + zz * .95), black, col)
    col = lay(step(.27, .19, m + zz * .95), RED * 1.1, col)
    s.put(d, cloth(s, d, col, L, .30, 5, 1.7))
    for i in range(17):  # fringe
        fx = -10.6 + i * 1.33
        q, _, _ = near(x, y, [(fx, long - .6), (fx + .25 * math.sin(i * 2.1), long + 2.4), (fx + .6 * math.sin(i * 1.7), long + 4.6 + .8 * math.sin(i * 3.3))], [.42, .36, .16])
        s.put(q, (RED if i % 4 else CREAM * .8) * (.72 + .2 * math.sin(i)), .35)
    return s


def hips():
    """The seat of the shorts, under the shirt. (0, 0) is the middle of the hips."""
    s = Sheet(-48, -16, 48, 34)
    x, y = s.x, s.y
    d = both(x.abs() - 38.5 - .06 * (y + 10), both(-14 - y, y - 22 + .035 * (x.abs() - 0) ** 1.5 * .35, 5), 5)
    s.put(d, cloth(s, d, SHORTS, [(((-12, 4), (-5, 12), (0, 18)), 1.8, .8), (((12, 4), (5, 12), (0, 18)), 1.8, .8)], .42, 21))
    s.dim(.55 * step(13, 3, y), [.42, .32, .28])
    return s


def shorts(sx):
    """One leg of the shorts. (0, 0) is the hip joint, the knee is at 70."""
    s = Sheet(-28, -22, 28, 62)
    x, y = s.x, s.y
    half = smooth_row(y, [(-22, 16), (-6, 19.5), (20, 20.0), (46, 21.0), (62, 21.5)])
    d = both(x.abs() - half, both(-19 - y, y - 52 - 1.0 * torch.sin(x * .16 + sx), 1.6), 3)
    L = [(((-17 * sx, 2), (-6 * sx, 10), (8 * sx, 8)), 2.1, .9), (((16 * sx, 18), (6 * sx, 27), (-7 * sx, 25)), 2.1, .8), (((-9, 26), (-11, 40), (-8, 52)), 2.6, .9), (((6, 30), (8, 42), (6, 52)), 2.6, .9)]
    s.put(d, cloth(s, d, SHORTS, L, .50, 23 + sx))
    s.dim(.5 * torch.exp(-((y - 46.2 - 1.0 * torch.sin(x * .16 + sx)) / .35) ** 2) * (d < 0), [.45, .36, .32])
    s.over(.5 * torch.exp(-((y - 45.1 - 1.0 * torch.sin(x * .16 + sx)) / .22) ** 2) * (torch.sin(x * 3.1) > -.2) * (d < -.5), lin("#b39466"))
    s.dim(.5 * step(51.2, 52.2, y - torch.sin(x * .16 + sx)) * (d < 0), [.42, .34, .30])
    return s


def sleeve(sx):
    """(0, 0) is the shoulder joint, the elbow is at 56."""
    s = Sheet(-24, -18, 24, 46)
    x, y = s.x, s.y
    half = smooth_row(y, [(-18, 9), (-10, 11.5), (2, 13.6), (20, 15.0), (36, 16.6), (46, 17.0)])
    d = both(x.abs() - half, both(torch.where(y < 6, egg(x, y, 0, 6, 30, 21), y * 0 - 9), y - 37.5 - .8 * torch.sin(x * .2), 1.4), 4)
    d = both(d, -11.5 - y + .045 * x * x, 4)
    L = [(((-13, 6), (-3, 12), (9, 8)), 2.0, .8), (((14, 14), (4, 22), (-8, 19)), 2.0, .8), (((-8, 20), (-9, 30), (-7, 38)), 2.2, .7), (((6, 22), (7, 31), (5, 38)), 2.2, .7)]
    s.put(d, cloth(s, d, SHIRT, L, .58, 31 + sx))
    s.dim(.45 * torch.exp(-((y - 33.0 - .8 * torch.sin(x * .2)) / .32) ** 2) * (d < 0), [.50, .38, .30])
    s.dim(.5 * step(36.6, 37.6, y - .8 * torch.sin(x * .2)) * (d < 0), [.50, .36, .30])
    return s


def limb(s, rows, mid=None):
    half = smooth_row(s.y, rows)
    c = smooth_row(s.y, mid) if mid else 0
    return both((s.x - c).abs() - half, both(rows[0][0] + 1 - s.y, s.y - rows[-1][0] + 1, 2), 5)


def arm(sx):
    """Shoulder (0, 0), elbow 56, wrist 108."""
    s = Sheet(-18, -12, 18, 120)
    x, y = s.x, s.y
    d = limb(s, [(-12, 8.5), (0, 10.0), (24, 9.9), (45, 8.5), (56, 8.3), (70, 8.7), (90, 7.0), (104, 5.9), (112, 6.1), (120, 6.6)], [(-12, 0), (40, .4 * sx), (72, .5 * sx), (104, 0), (120, 0)])
    h = blur(s.swell(d, .80), .6) + .9 * g2(x, y, 2.5 * sx, 56, 3.6, 3.4) + .5 * g2(x, y, -2 * sx, 70, 3.5, 13)
    s.put(d, s.light(h, skin_tone(s)))
    s.dim(.34 * g2(x, y, 1.5 * sx, 56.5, 5, 4), [.80, .56, .48])
    s.dim(.85 * step(46, 30, y), [.42, .28, .26])                                                # under the sleeve
    for k, t0 in enumerate((94.0, 96.0, 98.0) if sx < 0 else (96.5,)):                      # thread at the wrist
        col = lin("#c3241b") if sx < 0 else INK
        q = (y - t0 - .028 * x * x + .5).abs() - .85
        s.dim(.40 * step(2.0, 0, q - .2) * (d < 0), [.5, .34, .30])
        e = torch.maximum(q, x.abs() - 6.6)
        s.put(e, col * (1.05 - .05 * x - .35 * ((y - t0) / .85) + .25 * torch.sin((x * 1.5 + y) * 3.0))[..., None].clamp(min=.2), .35)
    return s


def leg(sx):
    """Hip (0, 0), knee 70, ankle 136."""
    s = Sheet(-20, -6, 20, 146)
    x, y = s.x, s.y
    d = limb(s, [(-6, 14), (20, 14.6), (50, 12.0), (64, 10.5), (72, 10.3), (84, 9.3), (98, 10.2), (116, 7.8), (130, 6.2), (138, 6.5), (146, 7.0)], [(-6, 0), (70, 0), (98, .9 * sx), (134, 0), (146, 0)])
    h = blur(s.swell(d, .78), .6) + 1.8 * g2(x, y, 0, 70, 5.0, 5.2) - .7 * g2(x.abs(), y, 6.2, 74, 2, 5) + .5 * g2(x, y, -1.5 * sx, 100, 3, 18) + .9 * g2(x.abs(), y, 5.0, 135, 2, 2.6)
    s.put(d, s.light(h, skin_tone(s)))
    s.dim(.30 * g2(x, y, 0, 70, 6, 5), [.78, .54, .46])
    s.dim(.40 * g2(x, y, 0, 77.5, 5.5, 1.4), [.62, .42, .36])
    s.dim(.80 * step(66, 47, y), [.44, .30, .28])                                                # under the shorts
    if sx < 0:  # a small old scratch
        q, _, _ = near(x, y, [(2.5, 72.5), (5.2, 75.5)], [.45, .2])
        s.dim(.5 * step(.6, 0, q), [.72, .36, .30])
    s.over(.16 * step(112, 146, y) * (d < 0) * (.7 + .3 * noise(x, y, 2, 4)), lin("#d2a57c"))     # village dust
    if sx > 0:
        q = (y - 121.0 - .03 * x * x).abs() - .55
        s.put(torch.maximum(q, x.abs() - 6.9), INK, .35)
    return s


def foot(sx):
    """Seen from the front and a little from the side. Ankle (0, 0), the ground is at 14. The toes go to the right of the picture."""
    s = Sheet(-14, -10, 36, 18)
    x, y = s.x, s.y
    d = join(egg(x, y, .5, 0, 6.8, 10), egg(x, y, -3.0, 7.4, 7.0, 6.4), 7)
    d = join(d, near(x, y, [(0, 4), (10, 7.2), (19, 9.2)], [7, 6.2, 5.0])[0], 7)
    d = both(d, y - 13.8, 2)
    toes = [(18.2, 9.9, 3.1, 3.3), (21.2, 10.3, 3.0, 3.1), (23.8, 10.7, 3.0, 3.0), (26.0, 10.9, 3.3, 3.0), (28.0, 10.3, 4.6, 3.6)]
    h = blur(s.swell(d, .62), .4) + 1.4 * g2(x, y, -1.2, 2.4, 2.4) - .35 * g2(x, y, 9, 4, 1, 4)
    s.put(d, s.light(h, skin_tone(s)))
    s.dim(.40 * step(8.5, 13.8, y), [.55, .38, .32])
    for i, (tx, ty, rx, ry) in enumerate(toes):
        q = join(egg(x, y, tx, ty, rx, ry), egg(x, y, tx - 4.5, ty - 1.2, 4.2, ry * .85), 3)
        s.dim(.50 * step(1.4, -.4, q), [.46, .30, .26])
        s.put(q, s.light(s.swell(q, .75), skin_tone(s) * T([1.04, .94, .90])))
        nl = egg(x + (y - ty) * .1, y, tx + rx * .42, ty - ry * .28, rx * .40, ry * .40)
        s.put(nl, lin("#e0ac8c") * (1.05 - .06 * (y - ty))[..., None], .4, .85)
        s.dim(.35 * torch.exp(-(nl.clamp(min=0) / .35) ** 2) * (nl > 0), [.60, .40, .34])
    s.dim(.34 * step(11.0, 14, y), [.5, .36, .30])
    s.over(.26 * step(4, 14, y) * (s.a > .5) * (.7 + .3 * noise(x, y, 2, 6)), lin("#d2a57c"))
    return s


def foot_front(sx):
    """The foot seen from the front: the toes come towards you. The big toe is on the inner side."""
    s = Sheet(-15, -10, 15, 18)
    x, y = s.x * sx, s.y
    d = join(egg(x, y, 0, -1, 6.6, 9), egg(x, y, .6, 7.0, 9.6, 6.6), 6)
    h = blur(s.swell(d, .62), .4) + 1.0 * g2(x, y, 0, 1.5, 3.4, 5) + .8 * g2(x.abs(), y, 5.2, -1.5, 1.8, 2.4)
    s.put(both(d, y - 13.6, 2), s.light(h, skin_tone(s)))
    s.dim(.35 * step(5, 12, y), [.62, .44, .38])
    for tx, ty, rx, ry in ((9.0, 9.4, 2.1, 2.5), (6.3, 10.3, 2.3, 2.7), (3.1, 10.9, 2.5, 2.9), (-.6, 11.1, 2.7, 3.0), (-5.4, 10.6, 3.7, 3.5)):
        q = join(egg(x, y, tx, ty, rx, ry), egg(x, y, tx * .9, ty - 3.2, rx * .8, 2.6), 2)
        s.dim(.45 * step(1.3, -.4, q), [.48, .32, .27])
        s.put(q, s.light(s.swell(q, .75), skin_tone(s) * T([1.04, .94, .90])))
        nl = egg(x, y, tx, ty + ry * .12, rx * .58, ry * .42)
        s.put(nl, lin("#e0ac8c") * (1.05 - .05 * (y - ty))[..., None], .4, .85)
    s.dim(.30 * step(11.0, 14, y), [.5, .36, .30])
    s.over(.22 * step(4, 14, y) * (s.a > .5) * (.7 + .3 * noise(x, y, 2, 6)), lin("#d2a57c"))
    s.a = s.a * step(-9, -3, y)
    return s


def palm(back):
    """The hand without fingers. Wrist (0, 0), fingers go down from 16, the thumb is on the right."""
    s = Sheet(-13, -7, 15, 22)
    x, y = s.x, s.y
    d = near(x, y, [(0, -6), (0, 1)], [5.9, 6.0])[0]
    d = join(d, near(x, y, [(-4.3, 6), (-4.9, 13.6)], [4.0, 3.5])[0], 5)
    d = join(d, near(x, y, [(3.6, 5.5), (4.8, 14.0)], [4.4, 3.6])[0], 5)
    d = join(d, egg(x, y, 0, 10.5, 7.6, 7.8), 3)
    d = join(d, near(x, y, [(3.6, 4.0), (7.6, 9.0)], [4.3, 3.2])[0], 4)
    h = blur(s.swell(d, .60), .4)
    c = skin_tone(s)
    if back:
        for kx, ky in ((5.2, 14.4), (1.8, 15.2), (-1.8, 14.9), (-5.2, 13.6)):
            h = h + .75 * g2(x, y, kx, ky, 1.25, 1.5) + .22 * g2(x - (ky - y) * kx * -.03, y, kx * .72, 9.5, .6, 4.5)
    else:
        c = c * T([1.16, 1.02, .98])
        h = h + 1.25 * g2(x, y, 4.4, 7.0, 2.9, 3.9) + .9 * g2(x, y, -4.3, 9.0, 2.2, 4.4) + .6 * g2(x, y, 0, 14.6, 6, 1.4) - .55 * g2(x, y, .2, 10, 2, 2.8)
    s.put(d, s.light(h, c))
    s.a = s.a * step(-6.5, -1.0, y)                                                             # melts into the wrist
    if back:
        for kx, ky in ((5.2, 14.4), (1.8, 15.2), (-1.8, 14.9), (-5.2, 13.6)):
            s.dim(.30 * g2(x, y, kx, ky, 1.5), [.86, .60, .52])
    else:
        for a, b, e, w in (((7.0, 11.6), (1.5, 11.0), (-2.0, 3.0), .42), ((6.8, 12.4), (1.0, 11.6), (-5.6, 13.4), .36), ((1.8, 15.2), (-3.0, 14.4), (-7.0, 11.6), .36)):
            q, t, _ = near(x, y, curve(a, b, e, 14), [.05] * 14)
            s.dim(w * torch.exp(-(q.clamp(min=0) / .36) ** 2) * torch.sin(t.clamp(.03, .97) * math.pi) ** .4, [.58, .32, .26])
        s.dim(.20 * g2(x, y, 0, 14.2, 6, 2), [1.08, .76, .66])
    return s


def bapi():
    whole = face()
    layers = {"hairback": hair_back(), "ear_l": ear(-1), "ear_r": ear(1), "face": face(False), "lids_l": lids(whole, -1), "lids_r": lids(whole, 1), "mark": mark(), "nose": nose(), "brow_l": brow(-1), "brow_r": brow(1), "iris": iris(), "hair": hair(),
              "body": body(), "scarf_l": scarf(-1, 66), "scarf_r": scarf(1, 82), "hips": hips(), "shorts_l": shorts(-1), "shorts_r": shorts(1), "sleeve_l": sleeve(-1), "sleeve_r": sleeve(1),
              "arm_l": arm(-1), "arm_r": arm(1), "leg_l": leg(-1), "leg_r": leg(1), "foot_l": foot(-1), "foot_r": foot(1), "toes_l": foot_front(-1), "toes_r": foot_front(1), "palm": palm(False), "back": palm(True)}
    info = {"look": "2.5d", "looks_like": "boy of about 10 from a village in Odisha: messy black hair, big brown eyes, mustard shirt with a blue patch, brown shorts, bare feet, red gamucha with a white ikat border. Painted 2.5D look",
            "good_for": "curious, warm-hearted village hero", "skin": ["#5f2f1a", "#8c4f2c", "#b87445", "#d99c68", "#efc092"], "lash": "#1c0f0a", "lip": "#a4523c"}
    return "bapi", layers, info


ALL = {"bapi": bapi}


def save(make):
    name, layers, info = make()
    os.makedirs(OUT, exist_ok=True)
    out, total = os.path.join(OUT, name + "-character.zip"), 0
    info = {**info, "layers": {k: [round(-s.box[0] / (s.box[2] - s.box[0]), 5), round(-s.box[1] / (s.box[3] - s.box[1]), 5), round(s.box[2] - s.box[0], 3)] for k, s in layers.items()}}
    with zipfile.ZipFile(out, "w", zipfile.ZIP_STORED) as z:
        for k, s in layers.items():
            b = io.BytesIO()
            s.image().save(b, "PNG", optimize=True)
            total += b.tell()
            z.writestr(f"{name}/{name}_layer_{k}.png", b.getvalue())
        if info.get("body") != "goat":
            info["poses"] = POSES
        z.writestr(f"{name}/{name}.json", json.dumps(info, indent=1))
    print(f"{out}: {len(layers)} layers, {total // 1024} KB")


if __name__ == "__main__":
    for n in sys.argv[1:] or ALL:
        save(ALL[n])
