#!/usr/bin/env python3
"""Paints the village people and the goat of "Rath Ka Pahiya": 2.5D layers, in the same way as Bapi (paint25.py).

Run:  .venv/Scripts/python tools/paint25_village.py [meena chhotu dadi sarpanch laxmi]
Every one gets a zip of their own in stories/ (or in the folder OUT25). The sizes of each body are in "rig", see web/3d/rig25.js.
"""
import math
import sys

import numpy as np
import torch

import brush25
import paint25 as p
from paint25 import (CREAM, INK, RED, Sheet, T, blur, both, brow, cloth, curve, ear, egg, face, folds, foot, foot_front, g2, hair_back, iris, join, leg, lids, lin, limb, lock, mark, near, noise, nose, palm, skin_tone, smooth_row, step)

LAY = lambda k, c, c0: c0 * (1 - k[..., None]) + c * k[..., None]


def look(skin, hair, light):
    p.SKIN, p.HAIR = lin(skin), (lin(hair), lin(light))


def brush(s, x, y, ang, ln, w, col, **k):
    """Strokes on a layer. Places and lengths in stage units."""
    rgb, a = s.rgb.cpu().numpy().astype(np.float32), s.a.cpu().numpy().astype(np.float32)
    P = p.P
    brush25.lay(rgb, a, (np.asarray(x) - s.box[0]) * P, (np.asarray(y) - s.box[1]) * P, ang, np.asarray(ln) * P, np.asarray(w) * P, col, **k)
    s.rgb, s.a = torch.tensor(rgb, device=p.DEV), torch.tensor(a, device=p.DEV)


def npc(h):
    return lin(h).cpu().numpy()


# ---------- patterns of cloth: u across, v along, in stage units ----------
def butti(x, y, n, r):
    """Small block-printed flowers in rows, every second row moved by half. Gives 0 to 1."""
    row = torch.floor(y / n)
    u, v = (x / n + .5 * (row % 2)) % 1 - .5, (y / n) % 1 - .5
    q, a = torch.sqrt(u * u + v * v) * n, torch.atan2(v, u)
    return step(.25, -.15, q - r * (.72 + .28 * torch.cos(a * 5))), step(.2, -.1, q - r * .30)


def ikat(c, v, w, ground, white, dark, zig=.158):
    """A woven border, 24 units high: lines, and stepped temple points between them. v counts up from the edge."""
    bar = lambda a, b: step(a - .25, a + .1, v) * step(b + .25, b - .1, v)
    c = LAY(step(24.2, 23.8, v) * step(-.4, 0, v), ground, c)
    for a, b, k in ((2.6, 3.8, white), (4.8, 5.5, dark), (20.4, 21.5, white), (18.8, 19.4, dark)):
        c = LAY(bar(a, b), k, c)
    zz = torch.floor(((w * zig + .5) % 1 - .5).abs() * 2 * 6) / 6
    m = ((v - 12.1) / 5.9).abs()
    c = LAY(step(1.04, .96, m + zz * .95), white, c)
    c = LAY(step(.64, .56, m + zz * .95), dark, c)
    return LAY(step(.27, .19, m + zz * .95), ground * 1.1, c)


def neck_skin(s, w, top, bottom, old=0.):
    x, y, ax = s.x, s.y, s.x.abs()
    n = join(both(ax - w - .0022 * (y - top - 18).clamp(min=-30) ** 2 * (y > top + 18), top - y), egg(x, y, 0, top + 42, w * 2, 11), 10)
    h = blur(s.swell(n, .55), .5) - .9 * g2(ax, y, 7, top + 38.5, 7, 1.5) - .8 * g2(x, y, 0, top + 40, 1.8, 2.5)
    if old:
        for k in range(3):
            h = h - old * torch.exp(-((y - top - 20 - k * 5 - .012 * x * x) / .6) ** 2)
    s.put(both(n, y - bottom), s.light(h, skin_tone(s)))
    s.dim(.80 * step(top + 33, top + 14, y - .012 * x * x), [.50, .33, .30])


def tube_arm(sx, rows, up, fore, cloth_to=None, col=None, bangles=()):
    """An arm with its own thickness. cloth_to: a sleeve down to there."""
    L = up + fore
    s = Sheet(-22, -12, 22, L + 12)
    x, y = s.x, s.y
    d = limb(s, rows, [(-12, 0), (up * .7, .4 * sx), (up + 16, .5 * sx), (L - 4, 0), (L + 12, 0)])
    h = blur(s.swell(d, .80), .6) + .9 * g2(x, y, 2.5 * sx, up, 3.6, 3.4) + .5 * g2(x, y, -2 * sx, up + 14, 3.5, 13)
    s.put(d, s.light(h, skin_tone(s)))
    s.dim(.34 * g2(x, y, 1.5 * sx, up + .5, 5, 4), [.80, .56, .48])
    if cloth_to:
        c = both(x.abs() - smooth_row(y, [(-12, rows[1][1] + 3), (up, rows[3][1] + 4.5), (cloth_to, rows[-2][1] + 5.5), (L + 12, rows[-2][1] + 6)]), both(-11 - y, y - cloth_to - .7 * torch.sin(x * .3), 2), 4)
        s.dim(.6 * step(cloth_to + 7, cloth_to, y), [.46, .32, .28])
        F = [(((-12, up - 22), (0, up - 14), (11, up - 20)), 2.2, .9), (((-12, up - 4), (-1, up + 5), (12, up - 1)), 2.0, 1.1), (((12, up + 10), (2, up + 18), (-11, up + 12)), 2.0, .8), (((-10, up + 26), (0, up + 32), (10, up + 27)), 1.8, .6)]
        s.put(c, cloth(s, c, col, F, .62, 61 + sx))
        s.dim(.45 * torch.exp(-((y - cloth_to + 3.4 - .7 * torch.sin(x * .3)) / .3) ** 2) * (c < 0), [.55, .45, .38])
    else:
        s.dim(.85 * step(up - 10, up - 26, y), [.42, .28, .26])
    half = smooth_row(y, rows)
    for t0, col_, th in bangles:
        q = (y - t0 - .030 * x * x + .5).abs() - th
        s.dim(.40 * step(2.0, 0, q - .2) * (d < 0), [.5, .34, .30])
        e = torch.maximum(q, x.abs() - half - .7)
        s.put(e, lin(col_) * (1.15 - .05 * x - .30 * ((y - t0) / th) + .9 * g2(x, y, -2.2, t0 - .2, 1.2, .6))[..., None].clamp(min=.2), .35)
    return s


# ---------- Meena, 9 ----------
TEAL, PINK, GOLD = lin("#1f8a86"), lin("#c42a5c"), lin("#e9b040")


def girl_outline(x, y):
    d = egg(x, y, 0, -14, 42, 44)
    d = join(d, egg(x, y, 0, 7, 40.0, 35), 10)
    d = join(d, egg(x, y, 0, 31, 17, 16.5), 20)
    return join(d, torch.minimum(egg(x, y, -21, 17, 15, 15), egg(x, y, 21, 17, 15, 15)), 14)


def parted(s, front, rim, n, w, rng, tone=(.84, 1.12), hi=-46, px=0.):
    """Combed hair: strands from the parting to the side of the head. front and rim: (start y, middle x, y, end x, y) for the hairline and the outside."""
    L = []
    for sx in (-1, 1):
        for v in np.linspace(1, 0, n):
            q = [a + (b - a) * v + rng.normal(0, .5) for a, b in zip(front, rim)]
            L.append((v, curve((px + sx * .3, q[0]), (px * .5 + sx * q[1], q[2]), (sx * q[3], q[4]), 14)))
    for v, c in sorted(L, key=lambda z: -z[0] + rng.uniform(-.06, .06)):
        lock(s, c, w * rng.uniform(.75, 1.2), rng.uniform(*tone), hi + rng.normal(0, 1.5), rng)


def girl_hair():
    s = Sheet(-58, -80, 58, 26)
    x, y, ax = s.x, s.y, s.x.abs()
    d = egg(x, y, 0, -18, 46.5, 49.5)
    line = -38 + .0135 * ax ** 2.0 + .000006 * ax ** 4
    d = both(d, torch.where(ax < 47, y - line.clamp(max=12), ax - 47), 4)
    s.put(d + 2.2, lin("#1a0e0a").expand(s.h, s.w, 3))
    rng = np.random.default_rng(3)
    parted(s, (-37, 24, -37, 45, 7), (-67, 44, -73, 48.5, 4), 46, 3.3, rng)
    s.dim(.7 * torch.exp(-(x / .55) ** 2) * (y < -37) * (y > -66), [.5, .36, .30])
    for i in range(16):  # a few fine hairs that got loose
        sx = 1 if i % 2 else -1
        lock(s, curve((sx * rng.uniform(4, 30), -34 - rng.uniform(0, 3)), (sx * rng.uniform(28, 36), -24), (sx * rng.uniform(33, 41), rng.uniform(-12, 2)), 10), rng.uniform(.35, .7), 1., -40, rng)
    return s


def ribbon(s, cx, cy, k, col):
    """A bow."""
    x, y = s.x - cx, s.y - cy
    for sx in (-1, 1):
        q = join(egg(x * sx + y * .25, y - x * sx * .25, 5.2 * k, -.4 * k, 4.6 * k, 3.3 * k), egg(x * sx, y, 2 * k, 0, 2.4 * k, 1.5 * k), 2)
        t, _, _ = near(x * sx, y, curve((0, 1), (3.5 * k, 4 * k), (4.4 * k, 9.5 * k), 8), np.linspace(.9 * k, 1.9 * k, 8))
        s.dim(.45 * step(1.5, -.3, t), [.4, .3, .3])
        s.put(t, cloth(s, t, col * .86, [], .5, 4))
        s.dim(.45 * step(1.5, -.3, q), [.4, .3, .3])
        s.put(q, cloth(s, q, col, [(((0, 0), (4 * k, -1), (9 * k, -1.5 * k)), 1.1, .5)], .75, 5))
        s.dim(.5 * g2(x * sx, y, 4.5 * k, 0, 2.4 * k, .7 * k), [.45, .30, .32])
    q = egg(x, y, 0, 0, 1.9 * k, 2.0 * k)
    s.put(q, cloth(s, q, col * 1.05, [], .8, 6))


def braid(sx):
    """A plait with a red ribbon. (0, 0) is where it leaves the head, behind the ear."""
    s = Sheet(-18, -12, 18, 112)
    rng = np.random.default_rng(8 + sx)
    n = 11
    for i in range(n * 2):
        k, a = i // 2, 1 if i % 2 else -1
        w = 7.2 - .30 * k
        y0 = -6 + k * 7.1 + (3.5 if a > 0 else 0)
        for j in range(5):  # strands that run over to the other side
            o = (j - 2) * w * .26
            lock(s, curve((a * w * .95, y0 + o), (a * w * .55, y0 + 7.5 + o), (-a * w * .62, y0 + 10.5 + o * .7), 8), w * .27, rng.uniform(.80, 1.15), y0 + 4, rng)
    for i in range(13):
        lock(s, curve((rng.uniform(-3, 3), 76), (rng.uniform(-5, 5), 88), (rng.uniform(-5.5, 5.5), rng.uniform(95, 105)), 8), 1.9, rng.uniform(.8, 1.1), 84, rng)
    s.dim(.35 * step(2, 9, s.x.abs()), [.5, .4, .4])
    ribbon(s, 0, 77, 1.35, RED * 1.1)
    return s


def girl_body():
    s = Sheet(-52, -146, 52, 8)
    x, y, ax = s.x, s.y, s.x.abs()
    neck_skin(s, 11.5, -146, -84)
    half = smooth_row(y, [(-118, 13), (-113.5, 19), (-109, 30), (-103, 37.5), (-94, 38.8), (-76, 36), (-50, 32.5), (-32, 32), (-16, 35), (8, 38)])
    d = both((ax - half) * .9, both(-118 - y, y + 22 + .006 * x * x, 2), 3)
    d = torch.maximum(d, -egg(x, y, 0, -118, 18.5, 20))                                          # round neck
    a, b = butti(x + 3, y, 13, 2.5)
    col = LAY(b, PINK, LAY(a, GOLD * 1.05, TEAL.expand(s.h, s.w, 3)))
    F = [(((-34, -84), (-22, -76), (-8, -80)), 2.1, .8), (((34, -86), (24, -75), (9, -78)), 2.1, .8), (((-18, -60), (-15, -44), (-17, -28)), 1.9, 1.0), (((-7, -56), (-6, -42), (-8, -28)), 1.7, .8), (((6, -58), (6, -42), (7, -28)), 1.7, .9), (((18, -62), (16, -44), (18, -28)), 1.9, 1.0)]
    s.put(d, cloth(s, d, col, F, .50, 3))
    yoke = egg(x, y, 0, -116, 30, 32)                                                            # a pink yoke with a frill
    q = both(d, yoke)
    s.dim(.40 * step(2.6, 0, yoke + 1.4 * torch.sin(torch.atan2(y + 116, x) * 22)) * (d < 0) * (yoke > -1), [.45, .36, .36])
    s.put(both(d, yoke - 1.6 - 1.0 * torch.sin(torch.atan2(y + 116, x) * 22)), cloth(s, both(d, yoke - 2), PINK, [], .5, 6))
    s.put(both(q, -(yoke + 2.2)), lin("#e7c04f") * .9, .5)
    s.put(both(d, both(egg(x, y, 0, -118, 20.5, 22.2), -egg(x, y, 0, -118, 18.5, 20))), GOLD * .95, .4)
    sash = both(d, (y + 31 - .005 * x * x).abs() - 5.2)                                           # the sash
    s.dim(.5 * step(-37.5, -34, y) * step(-21, -28, y) * 0 + .45 * step(3, 0, (y + 30).abs() - 5) * (d < 0), [.5, .4, .4])
    s.put(sash, cloth(s, sash, PINK, [(((-34, -32), (0, -29), (34, -32)), 1.3, .6)], .35, 9))
    q, _, _ = near(x, y, curve((-10.5, -117), (0, -92), (10.5, -117), 20), [.1] * 20)             # a string of beads
    t = torch.atan2(y + 117, x) * 15
    s.put(q - .95 - .35 * torch.cos(t * 2), lin("#d33a2c") * (1.1 + .5 * torch.cos(t * 2))[..., None].clamp(min=.35), .4)
    return s


def frill_skirt(top, hem, w0, w1, base, tone, seed=0):
    """A gathered skirt: folds that open towards the hem. tone(u, v) paints the cloth: u across in units at the hem, v up from the hem."""
    s = Sheet(-w1 - 8, top - 4, w1 + 8, hem + 8)
    x, y = s.x, s.y
    t = ((y - top) / (hem - top)).clamp(0, 1)
    half = w0 + (w1 - w0) * t ** .85
    u = x / half
    low = hem + 2.6 * torch.sin(u * 9.4 + seed) * .8 - 3.0 * u * u
    d = both((u.abs() - 1) * half, both(top - y, y - low, 1), 3)
    ph = u * 10.5 + .5 * torch.sin(u * 7 + seed) + .25 * torch.sin(y * .05 + u * 5)
    h = blur(s.swell(d, .42), .8) + (1.1 + 2.3 * t) * (torch.cos(ph).abs() ** .7)
    c = tone(u * w1, low - y)
    s.put(d, s.light(blur(h, .5), c * (1 + .04 * noise(x, y, .5, seed))[..., None], "cloth"))
    s.dim(.34 * (1 - torch.cos(ph).abs()) ** 2 * step(0, .3, t), [.45, .36, .38])
    s.dim(.35 * step(.16, 0, t), [.5, .40, .40])
    s.dim(.5 * step(1.1, .2, low - y) * (d < 0), [.45, .36, .36])
    return s


def puff(sx):
    s = Sheet(-26, -20, 26, 36)
    x, y = s.x, s.y
    d = both(join(egg(x, y, 0, 4, 18, 18), x.abs() - 12.0, 6), both(-15 - y + .03 * x * x, y - 24), 5)
    a, b = butti(x, y, 11, 2.2)
    col = LAY(b, PINK, LAY(a, GOLD * 1.05, TEAL.expand(s.h, s.w, 3)))
    L = [(((i * 4, -10), (i * 5.4, 6), (i * 3.7, 22)), 1.3, .75) for i in range(-3, 4)]
    s.put(d, cloth(s, d, col, L, .70, 31 + sx))
    q = both(x.abs() - 13.2, (y - 24.5 - .012 * x * x).abs() - 2.4, 1)
    s.dim(.5 * step(18, 22, y), [.5, .4, .4])
    s.put(q, cloth(s, q, PINK, [], .5, 7))
    return s


def jhumka(s, sx, k=1., col="#e0a93a"):
    x, y = s.x, s.y
    cx, cy = -1.5 * sx, 12.5
    for a, b, r in ((0, 0, 1.6 * k), (0, 3.2 * k, 1.1 * k)):
        q = egg(x, y, cx + a, cy + b, r, r)
        s.put(q, s.light(s.swell(q, 1), lin(col).expand(s.h, s.w, 3), "hair") * 1.5)
    q = both(egg(x, y, cx, cy + 8.0 * k, 2.9 * k, 3.6 * k), y - cy - 8.4 * k)
    s.put(q, s.light(s.swell(q, 1), lin(col).expand(s.h, s.w, 3), "hair") * 1.5)
    for i in (-1, 0, 1):
        q = egg(x, y, cx + i * 1.9 * k, cy + 9.4 * k, .7 * k, .8 * k)
        s.put(q, lin("#f4d98a"), .3)
    return s


def longear(sx, k=1., col="#e0a93a"):
    """An ear with an earring: the layer is a little longer."""
    e = ear(sx)
    s = Sheet(-10, -16, 10, 26)
    s.rgb[:e.h], s.a[:e.h] = e.rgb, e.a
    return jhumka(s, sx, k, col)


def dot(col, r, cy=-14.5):
    s = Sheet(-5, -22, 5, -6)
    q = egg(s.x, s.y, 0, cy, r, r)
    s.put(q, lin(col) * (1.05 - .1 * (s.y - cy))[..., None], .5)
    return s


def anklet(s):
    x, y = s.x, s.y
    q = (y - 115.5 - .035 * x * x).abs() - .75
    s.dim(.4 * step(1.8, 0, q) * (s.a > .5), [.5, .34, .3])
    s.put(torch.maximum(q, x.abs() - 7.1), lin("#cfcac0") * (1.25 - .05 * x + .4 * torch.sin(x * 4))[..., None], .35)
    for i in range(-3, 4):
        bx = i * 2.0
        b = egg(x, y, bx, 117.3 + .035 * bx * bx, .8, .95)
        s.put(b, lin("#e4e0d6") * (1.1 - .3 * (y - 117.3))[..., None].clamp(min=.3), .3)
    return s


def meena():
    look("#bd7a4b", "#2b1911", "#96603f")
    whole = face(True, girl_outline, .45)
    w = lin("#f3e6cf")
    def tone(u, v):
        a, b = butti(u, v, 13, 2.5)
        c = LAY(b, PINK, LAY(a, GOLD * 1.05, TEAL.expand(*u.shape, 3)))
        return ikat(c, v - 1, u, PINK, GOLD * 1.1, lin("#5a1230"))
    R = [(-12, 8), (0, 8.8), (24, 8.6), (45, 7.5), (56, 7.4), (70, 7.8), (90, 6.4), (104, 5.5), (112, 5.7), (120, 6.2)]
    legs = {}
    for n, sx in (("leg_l", -1), ("leg_r", 1)):
        legs[n] = anklet(recolour(leg, sx, INK=p.SKIN))
    layers = {"hairback": hair_back(), "ear_l": longear(-1), "ear_r": longear(1), "face": face(False, girl_outline, .45), "lids_l": lids(whole, -1), "lids_r": lids(whole, 1), "mark": dot("#b5152a", 2.1), "nose": nose(), "brow_l": brow(-1), "brow_r": brow(1), "iris": iris(), "hair": girl_hair(),
              "braid_l": braid(-1), "braid_r": braid(1), "body": girl_body(), "skirt": frill_skirt(-30, 84, 33, 57, TEAL, tone, 2), "sleeve_l": puff(-1), "sleeve_r": puff(1),
              "arm_l": tube_arm(-1, R, 56, 52, bangles=[(t, c, .8) for t, c in ((91, "#d8344a"), (93.3, "#e9b040"), (95.6, "#1f9a74"), (97.9, "#d8344a"))]), "arm_r": tube_arm(1, R, 56, 52, bangles=[(t, c, .8) for t, c in ((93.3, "#e9b040"), (95.6, "#d8344a"), (97.9, "#1f9a74"))]), **legs,
              "foot_l": foot(-1), "foot_r": foot(1), "toes_l": foot_front(-1), "toes_r": foot_front(1), "palm": palm(False), "back": palm(True)}
    info = {"look": "2.5d", "looks_like": "2.5D look. Girl of about 9 from a village in Odisha: black hair in two plaits with red ribbons, red bindi, earrings, teal frock with pink border, bangles, anklets, bare feet",
            "good_for": "clever girl, finds the clue", "skin": ["#63331d", "#925430", "#bd7a4b", "#dea370", "#f2c79a"], "lash": "#170b08", "lip": "#a8503f",
            "rig": {"thigh": 67, "shin": 64, "shx": 33.5, "shy": -99, "legx": 15, "lashes": 1, "eye": 1.05, "hand": .93, "from": 10, "sk0": -30, "sk1": 92, "head": .97}}
    return "meena", layers, info


# ---------- Chhotu, 6 ----------
def boy_outline(x, y):
    d = egg(x, y, 0, -13, 43, 43)
    d = join(d, egg(x, y, 0, 10, 42.5, 34), 10)
    d = join(d, egg(x, y, 0, 30, 24, 16), 18)
    return join(d, torch.minimum(egg(x, y, -24, 19, 17.5, 16), egg(x, y, 24, 19, 17.5, 16)), 14)


def short_hair():
    """Short, thick hair that stands up a little, and one lock that never lies down."""
    s = Sheet(-58, -92, 58, 20)
    x, y, ax = s.x, s.y, s.x.abs()
    d = both(egg(x, y, 0, -18, 46.5, 48), y + 31 - .0105 * ax ** 2, 4)
    s.put(d + 1.5, lin("#1d110b").expand(s.h, s.w, 3))
    rng = np.random.default_rng(21)
    L = []
    for i in range(520):
        a, r = rng.uniform(-math.pi * 1.04, math.pi * .04), rng.uniform(.30, 1.0) ** .7
        q = np.array([46 * r * math.cos(a), -18 + 48 * r * math.sin(a)])
        if q[1] > -33 + .0105 * q[0] ** 2 + 2:
            continue
        L.append(q)
    for q in sorted(L, key=lambda v: v[1] - abs(v[0]) * .25):
        out = np.array([q[0] * .9 + 6, (q[1] + 62) * .8 + 9])
        out = out / (np.linalg.norm(out) + 1e-6)
        ln = rng.uniform(8, 13)
        e = q + out * ln + rng.normal(0, 1.2, 2)
        e[1] = min(e[1], -25 + .0125 * e[0] ** 2)
        lock(s, curve(q, (q + e) / 2 + np.array([out[1], -out[0]]) * 1.6, e, 9), rng.uniform(1.8, 2.9), rng.uniform(.8, 1.2), -50, rng)
    for i in range(7):  # the lock at the crown
        b = np.array([7 + rng.normal(0, 2), -62.])
        lock(s, curve(b, b + np.array([-1, -14]), b + np.array([rng.uniform(3, 13), -rng.uniform(17, 25)]), 10), rng.uniform(1.5, 2.3), rng.uniform(.9, 1.2), -76, rng)
    return s


def tshirt():
    s = Sheet(-52, -130, 52, 14)
    x, y, ax = s.x, s.y, s.x.abs()
    neck_skin(s, 11.5, -128, -66)
    half = smooth_row(y, [(-102, 13), (-98, 18), (-94, 29), (-88, 36.5), (-79, 38), (-60, 37.5), (-38, 39.5), (-20, 40.5), (0, 39), (14, 38)])
    d = both((ax - half) * .9, both(-102 - y, y - 1 - 1.2 * torch.sin(x * .1) + .004 * x * x, 2), 3)
    d = torch.maximum(d, -egg(x, y, 0, -103, 14.5, 13))
    wave = y + 1.1 * torch.sin(x * .09 + .5) - .010 * x * x
    k = (wave / 13.5) % 1
    col = lin("#e8dcc2").expand(s.h, s.w, 3)
    col = LAY(step(.02, .06, k) * step(.50, .46, k), lin("#c94a2c"), col)
    L = [(((-34, -66), (-24, -58), (-9, -62)), 2.1, .8), (((34, -68), (24, -58), (9, -61)), 2.1, .8), (((-37, -16), (-20, -7), (-4, -11)), 2.3, .8), (((38, -14), (22, -5), (6, -10)), 2.3, .8)]
    h_belly = 3.0 * g2(x, y, 0, -34, 22, 22)
    c = s.light(blur(s.swell(d, .55), .5) + folds(s, L) + h_belly + .8 * noise(x, y, .055, 2), col * (1 + .03 * noise(x, y, 12, 1)[..., None]), "cloth")
    s.put(d, c)
    s.put(both(d, both(egg(x, y, 0, -103, 17, 15.6), -egg(x, y, 0, -103, 14.5, 13))), lin("#b23e24") * .9, .4)
    s.dim(.5 * torch.exp(-((y + 2.2 - 1.2 * torch.sin(x * .1) + .004 * x * x) / .3) ** 2) * (d < 0), [.5, .4, .34])
    q, _, _ = near(x, y, curve((-9.5, -101), (0, -79), (9.5, -101), 20), [.38] * 20)                # black thread with a little copper charm
    s.put(q, INK, .3)
    c = egg(x, y, 0, -89, 2.1, 2.5)
    s.put(c, s.light(s.swell(c, .9), lin("#c98a4b").expand(s.h, s.w, 3), "cloth") * 1.2)
    return s


def recolour(make, *a, **names):
    """Calls a painter of paint25.py with other colours."""
    old = {k: getattr(p, k) for k in names}
    for k, v in names.items():
        setattr(p, k, v)
    try:
        return make(*a)
    finally:
        for k, v in old.items():
            setattr(p, k, v)


def tee_sleeve(sx):
    s = Sheet(-24, -18, 24, 40)
    x, y = s.x, s.y
    half = smooth_row(y, [(-18, 9), (-10, 11.0), (2, 12.8), (18, 14.0), (30, 15.0), (40, 15.5)])
    d = both(x.abs() - half, both(torch.where(y < 6, egg(x, y, 0, 6, 28, 20), y * 0 - 9), y - 25 - .7 * torch.sin(x * .2), 1.4), 4)
    d = both(d, -11 - y + .045 * x * x, 4)
    k = ((y + .012 * x * x + 3) / 13.5) % 1
    col = LAY(step(.02, .06, k) * step(.50, .46, k), lin("#c94a2c"), lin("#e8dcc2").expand(s.h, s.w, 3))
    s.put(d, cloth(s, d, col, [(((-12, 6), (-2, 12), (9, 8)), 1.9, .8), (((-7, 14), (-8, 20), (-6, 26)), 2, .6)], .58, 31 + sx))
    s.dim(.5 * step(23.8, 25, y - .7 * torch.sin(x * .2)) * (d < 0), [.50, .36, .30])
    return s


def small_leg(sx):
    """Hip (0, 0), knee 52, ankle 100: round and short."""
    s = Sheet(-20, -6, 20, 110)
    x, y = s.x, s.y
    d = limb(s, [(-6, 14), (16, 14.6), (38, 12.4), (48, 11.2), (54, 11.0), (62, 10.2), (74, 10.8), (88, 8.6), (97, 7.0), (104, 7.0), (110, 7.4)], [(-6, 0), (52, 0), (74, .9 * sx), (100, 0), (110, 0)])
    h = blur(s.swell(d, .78), .6) + 1.5 * g2(x, y, 0, 52, 5.0, 4.6) + .9 * g2(x.abs(), y, 5.0, 100, 2, 2.6)
    s.put(d, s.light(h, skin_tone(s)))
    s.dim(.30 * g2(x, y, 0, 52, 6, 5), [.78, .54, .46])
    s.dim(.40 * g2(x, y, 0, 58.5, 5.5, 1.3), [.62, .42, .36])
    s.dim(.80 * step(50, 36, y), [.44, .30, .28])
    s.over(.16 * step(84, 110, y) * (d < 0) * (.7 + .3 * noise(x, y, 2, 4)), lin("#d2a57c"))
    return s


def small_shorts(sx):
    s = Sheet(-28, -22, 28, 50)
    x, y = s.x, s.y
    half = smooth_row(y, [(-22, 16), (-6, 19.5), (20, 20.5), (40, 21.5), (50, 21.5)])
    d = both(x.abs() - half, both(-19 - y, y - 38 - 1.0 * torch.sin(x * .16 + sx), 1.6), 3)
    L = [(((-17 * sx, 2), (-6 * sx, 9), (8 * sx, 7)), 2.1, .9), (((-9, 18), (-11, 28), (-8, 38)), 2.4, .8), (((6, 20), (8, 30), (6, 38)), 2.4, .8)]
    s.put(d, cloth(s, d, p.SHORTS, L, .50, 23 + sx))
    s.over(.5 * torch.exp(-((y - 33 - 1.0 * torch.sin(x * .16 + sx)) / .3) ** 2) * (d < -.5), lin("#e8dcc2"))
    s.dim(.5 * step(37.2, 38.2, y - torch.sin(x * .16 + sx)) * (d < 0), [.42, .34, .30])
    return s


def chhotu():
    look("#b06c40", "#2c1a12", "#94603f")
    whole = face(True, boy_outline, .38)
    R = [(-10, 8.4), (0, 9.4), (20, 9.4), (38, 8.4), (47, 8.2), (58, 8.5), (76, 7.0), (88, 6.0), (94, 6.2), (103, 6.6)]
    tika = mark()                                                                                 # instead of sandal paste: a black dot at the side, against the evil eye
    tika = Sheet(12, -34, 40, -14)
    q = egg(tika.x, tika.y, 27, -23.5, 2.3, 2.2) + .25 * noise(tika.x, tika.y, 5, 3)
    tika.put(q, lin("#140c0c"), .8, .92)
    blue = lin("#33557f")
    layers = {"hairback": hair_back(), "ear_l": ear(-1), "ear_r": ear(1), "face": face(False, boy_outline, .38), "lids_l": lids(whole, -1), "lids_r": lids(whole, 1), "mark": tika, "nose": nose(), "brow_l": brow(-1), "brow_r": brow(1), "iris": iris(), "hair": short_hair(),
              "body": tshirt(), "hips": recolour(p.hips, SHORTS=blue), "shorts_l": recolour(small_shorts, -1, SHORTS=blue), "shorts_r": recolour(small_shorts, 1, SHORTS=blue), "sleeve_l": tee_sleeve(-1), "sleeve_r": tee_sleeve(1),
              "arm_l": tube_arm(-1, R, 47, 44), "arm_r": tube_arm(1, R, 47, 44, bangles=[(81, "#1c100c", .7)]), "leg_l": small_leg(-1), "leg_r": small_leg(1), "foot_l": foot(-1), "foot_r": foot(1), "toes_l": foot_front(-1), "toes_r": foot_front(1), "palm": palm(False), "back": palm(True)}
    info = {"look": "2.5d", "looks_like": "2.5D look. Small boy of about 6 from a village in Odisha: short black hair with one lock standing up, round cheeks, a missing tooth, red and cream striped T-shirt, blue shorts, bare feet",
            "good_for": "cute, funny, always hungry little brother", "skin": ["#582b18", "#854a29", "#b06c40", "#d29462", "#eab98a"], "lash": "#1a0e0a", "lip": "#a4523c",
            "rig": {"thigh": 52, "shin": 48, "torso": 102, "up": 47, "fore": 44, "shx": 34, "shy": -83.5, "legx": 17, "eye": 1.08, "hand": .90, "gap": 1, "from": 20, "mouth": 1.04, "tall": 10}}
    return "chhotu", layers, info


# ---------- Dadi Maa ----------
WHITE, MAROON = lin("#eadfca"), lin("#8c1f2b")


def old_outline(x, y):
    d = egg(x, y, 0, -14, 41, 43)
    d = join(d, egg(x, y, 0, 8, 38.5, 34), 10)
    d = join(d, egg(x, y, 0, 32, 20, 17), 16)
    return join(d, torch.minimum(egg(x, y, -23, 20, 13.5, 15), egg(x, y, 23, 20, 13.5, 15)), 12)


def wrinkles(s, full=1.):
    x, y = s.x, s.y
    L = [((13.5, 21.5), (19.5, 27), (19, 35), .9, .46), ((21, 40), (16, 43.5), (11, 44.5), .7, .26),
         ((31.5, 4), (35, 2.5), (38, .5), .55, .42), ((31.8, 6.5), (35.5, 7.5), (38, 8), .55, .40), ((31, 9), (34.5, 11.5), (37, 14), .55, .34),
         ((9.5, 13), (17, 18.5), (27, 13.5), .8, .40), ((12, 17), (18, 21.5), (25, 18), .7, .24)]
    for a, b, c, w, k in L:
        for sx in (1, -1):
            q, t, _ = near(x * sx, y, curve(a, b, c, 12), [.1] * 12)
            e = torch.sin(t.clamp(.02, .98) * math.pi) ** .6
            s.dim(k * full * torch.exp(-(q.clamp(min=0) / w) ** 2) * e, [.50, .32, .28])
            s.over(.10 * full * torch.exp(-((q - w * 1.7).clamp(min=-9) / w) ** 2) * e, T([1., .84, .66]))
    for yy, w, k in ((-22.5, 22, .30), (-27.5, 20, .26), (-17.8, 15, .20)):
        q = y - yy - .004 * x * x - .6 * torch.sin(x * .25 + yy)
        s.dim(k * full * torch.exp(-(q / .6) ** 2) * step(w, w * .5, x.abs()), [.52, .34, .30])
    return s


def old_face(eyes):
    return wrinkles(face(eyes, old_outline, .30))


def grey_hair():
    s = Sheet(-58, -80, 58, 26)
    x, y, ax = s.x, s.y, s.x.abs()
    d = egg(x, y, 0, -18, 45, 48)
    line = -37 + .0135 * ax ** 2.0 + .000006 * ax ** 4
    d = both(d, torch.where(ax < 45.5, y - line.clamp(max=8), ax - 45.5), 4)
    s.put(d + 2.0, lin("#5f5954").expand(s.h, s.w, 3))
    rng = np.random.default_rng(3)
    parted(s, (-36, 24, -36, 43.5, 4), (-65, 43, -71, 47, 2), 50, 2.8, rng, (.62, 1.25))
    s.dim(.5 * torch.exp(-(x / .6) ** 2) * (y < -36) * (y > -64), [.7, .5, .42])
    q = both(torch.exp(-(x / 1.3) ** 2) * -1 + .45, both(-49 - y, y + 37))                         # sindoor in the parting
    s.put(q * 2, lin("#b3201c"), .8, .9)
    return s


def bun():
    s = Sheet(-60, -72, 60, 48)
    x, y = s.x, s.y
    rng = np.random.default_rng(5)
    d = join(egg(x, y, 0, -14, 43, 45), egg(x, y, 0, 14, 31, 18), 10)
    s.put(d, lin("#4c4642").expand(s.h, s.w, 3))
    for i in range(40):
        x0 = rng.uniform(-33, 33)
        lock(s, curve((x0, -8), (x0 * 1.16, 12), (x0 * .9, 26 - .012 * x0 * x0), 10), rng.uniform(2.4, 3.4), rng.uniform(.5, .7), -90, rng)
    q = egg(x, y, 35, 24, 17, 15.5)                                                               # the bun, low at the back
    s.put(q, lin("#6a645e").expand(s.h, s.w, 3))
    for i in range(54):
        a, r = rng.uniform(0, 6.28), rng.uniform(.25, .95)
        c = np.array([[35 + 16 * r * math.cos(a + t), 24 + 14.5 * r * math.sin(a + t)] for t in np.linspace(0, 1.5, 9)])
        lock(s, c, rng.uniform(1.4, 2.4), rng.uniform(.6, 1.1), 14, rng)
    for i in range(7):  # a string of jasmine round it
        a = -1.9 + i * .52
        for k in range(3):
            b = egg(x, y, 35 + 17 * math.cos(a) + rng.normal(0, 1.3), 24 + 15.5 * math.sin(a) + rng.normal(0, 1.3), 2.3, 2.0)
            s.put(b, s.light(s.swell(b, .8), lin("#f3eedd").expand(s.h, s.w, 3), "cloth"))
    return s


def sari_tone(s, u, v, w):
    """White handloom with a fine check, and the border at v = 0."""
    c = WHITE.expand(*u.shape, 3)
    c = LAY(.16 * step(.90, .97, torch.sin(u * .8)), MAROON, LAY(.14 * step(.90, .97, torch.sin(v * .8)), MAROON, c))
    return ikat(c, v, w, MAROON, WHITE * 1.02, lin("#2b1012"))


def sari_body():
    s = Sheet(-54, -146, 54, 20)
    x, y, ax = s.x, s.y, s.x.abs()
    neck_skin(s, 11.5, -146, -84, .8)
    half = smooth_row(y, [(-120, 13), (-115, 19), (-110, 30), (-104, 37), (-95, 38.5), (-78, 38), (-56, 37), (-36, 38), (-12, 43), (20, 46)])
    body = both((ax - half) * .9, both(-120 - y, y - 8 - .004 * x * x, 2), 3)
    bl = torch.maximum(body, -egg(x, y, 0, -119, 16, 21))
    s.put(both(bl, y + 50), cloth(s, bl, MAROON, [(((-34, -86), (-24, -78), (-10, -82)), 2.1, .8), (((-34, -66), (-22, -60), (-8, -64)), 2.1, .7)], .50, 3))
    sari = both(body, -y - 58 + .10 * x - 2.0 * torch.sin(x * .1))                                  # wrapped round the waist
    L = [(((-42, -46), (-10, -36), (40, -50)), 2.0, 1.1), (((-43, -30), (-8, -20), (42, -36)), 2.1, 1.1), (((-44, -14), (-6, -6), (44, -20)), 2.1, 1.0), (((-44, 0), (0, 6), (44, -4)), 2.0, .7)]
    s.dim(.5 * step(4, 0, sari) * (bl < 0), [.45, .35, .35])
    s.put(sari, cloth(s, sari, sari_tone(s, x, y, x) if 0 else LAY(.16 * step(.90, .97, torch.sin(x * .8)), MAROON, WHITE.expand(s.h, s.w, 3)), L, .50, 5))
    # the end of the sari goes over the shoulder: from the right hip up to her left shoulder
    a, b = np.array([-46., -34.]), np.array([27., -122.])
    e = (b - a) / np.linalg.norm(b - a)
    t, n = (x - a[0]) * e[0] + (y - a[1]) * e[1], (x - a[0]) * e[1] * -1 + (y - a[1]) * e[0]
    n = n - 5 * torch.sin(t * .028)                                                               # n grows to the lower right
    wide = smooth_row(t, [(-20, 52), (30, 46), (70, 35), (110, 24), (140, 22)])
    pal = both(both(body, both(-n - 3, n - wide, 1), 1), (y + 121.5) * -1)
    c = LAY(.16 * step(.90, .97, torch.sin(t * .8)), MAROON, WHITE.expand(s.h, s.w, 3))
    k = n / wide
    c = ikat(c, (n + 2.6) * 1.55, t * 1.35, MAROON, WHITE * 1.02, lin("#2b1012"))
    pl = 1.5 * torch.cos(k * 15).abs() ** .7 * step(-30, 40, t) + .5
    h = blur(s.swell(pal, .45), .6) + pl
    s.dim(.55 * step(4.5, 0, pal) * (body < 0), [.42, .32, .32])
    s.put(pal, s.light(blur(h, .5), c, "cloth"))
    s.dim(.34 * (1 - torch.cos(k * 15).abs()) ** 2 * (pal < 0) * step(12, 20, n), [.5, .42, .42])
    for r0, col, th in ((22, "#5b3320", 1.15), (30, "#c9932f", .8)):                                  # tulsi beads and a thin gold chain
        q, tt, _ = near(x, y, curve((-11, -118), (0, -118 + r0 * 1.9), (11, -118), 24), [.1] * 24)
        ph = tt * (64 if th > 1 else 90)
        s.dim(.4 * step(2.2, 0, q - th), [.5, .36, .32])
        s.put(q - th - .3 * torch.cos(ph * 2), lin(col) * (1.2 + .6 * torch.cos(ph * 2))[..., None].clamp(min=.3), .4)
    return s


def sari_skirt():
    top, hem, w0, w1 = -12, 138, 44, 47
    s = Sheet(-60, top - 6, 60, hem + 8)
    x, y = s.x, s.y
    half = smooth_row(y, [(top - 6, 35), (2, 41), (22, 45.5), (70, 42), (110, 42), (hem + 8, 47)])
    low = hem - 1.5 + 1.3 * torch.sin(x * .22) - .0018 * x * x
    d = both(x.abs() - half, both(top - y, y - low, 1), 4)
    c = sari_tone(s, x, y, x)
    c = LAY(.16 * step(.90, .97, torch.sin(x * .8)), MAROON, WHITE.expand(s.h, s.w, 3))
    c = ikat(c, low - y, x * 1.05, MAROON, WHITE * 1.02, lin("#2b1012"))
    pleat = step(-16, -11, x + .05 * (y - 60)) * step(20, 15, x + .02 * (y - 60))                   # pleats in front
    ph = (x + .03 * (y - 60)) * .46
    h = blur(s.swell(d, .46), .8) + pleat * 2.4 * torch.cos(ph).abs() ** .6 + folds(s, [(((-44, 10), (-32, 50), (-36, 120)), 3, 1.2), (((40, 0), (26, 50), (32, 125)), 3, 1.2), (((30, 20), (40, 60), (39, 120)), 2.6, .9), (((-26, 20), (-22, 70), (-25, 130)), 2.6, .9), (((-40, 60), (-20, 72), (40, 52)), 3, .5)])
    s.put(d, s.light(blur(h, .5), c * (1 + .04 * noise(x, y, .5, 3))[..., None], "cloth"))
    s.dim(.42 * pleat * (1 - torch.cos(ph).abs()) ** 2, [.5, .42, .42])
    s.dim(.42 * step(12, -6, y), [.5, .42, .42])
    s.dim(.5 * step(1.2, .2, low - y) * (d < 0), [.45, .36, .36])
    return s


def blouse_sleeve(sx):
    s = Sheet(-24, -18, 24, 42)
    x, y = s.x, s.y
    half = smooth_row(y, [(-18, 9), (-10, 11.0), (2, 12.6), (20, 12.8), (42, 12.6)])
    d = both(x.abs() - half, both(torch.where(y < 6, egg(x, y, 0, 6, 28, 20), y * 0 - 9), y - 30 - .6 * torch.sin(x * .2), 1.4), 4)
    d = both(d, -11 - y + .045 * x * x, 4)
    if sx > 0:                                                                                   # the sari lies over this shoulder
        c = LAY(.16 * step(.90, .97, torch.sin(y * .8)), MAROON, WHITE.expand(s.h, s.w, 3))
        c = ikat(c, (30 - y) * 1.9, x * 1.5, MAROON, WHITE * 1.02, lin("#2b1012"))
    else:
        v = 30 - y
        c = LAY(step(1.6, 2, v) * step(5.0, 4.6, v), lin("#d9a53c"), MAROON.expand(s.h, s.w, 3))
    s.put(d, cloth(s, d, c, [(((-12, 6), (-2, 12), (9, 8)), 1.9, .8), (((11, 14), (3, 21), (-8, 18)), 1.9, .7)], .58, 31 + sx))
    s.dim(.5 * step(28.8, 30, y - .6 * torch.sin(x * .2)) * (d < 0), [.50, .36, .30])
    return s


def specs(w=13.2, h=11.2, col="#3a241a"):
    """Round glasses. (0, 0) is between the eyes."""
    s = Sheet(-46, -16, 46, 18)
    x, y, ax = s.x, s.y, s.x.abs()
    q = egg(ax, y, 18.8, 0, w, h)
    s.put(q, T([.92, .97, 1.]), .8, .08)
    s.over(.20 * step(1.6, -1.6, (x + y * .7 - 8 * torch.sign(x) - 18 * (x > 0) + 18 * (x < 0) + 4).abs() - 1.2) * (q < -1), T([1., 1., 1.]))
    ring = q.abs() - .95
    br, _, _ = near(x, y, curve((-6.3, -1.5), (0, -5.2), (6.3, -1.5), 12), [.85] * 12)
    arm, _, _ = near(ax, y, [(31.5, -2.5), (42, -5.5)], [1., .9])
    f = torch.minimum(torch.minimum(ring, br), arm)
    s.dim(.3 * step(1.5, 0, f), [.4, .3, .3])
    s.put(f, s.light(s.swell(f, 1.2), lin(col).expand(s.h, s.w, 3), "hair") * 1.1)
    s.over(.55 * step(.35, -.1, ring + .55) * (x + y < -14 * torch.sign(-x) * 0 - 2) * (q.abs() < .6), lin("#c99a72"))
    return s


def grey_brow(sx, col="#8d867e", thick=1.):
    b = brow(sx)
    c = lin(col)
    m = b.rgb.mean(-1, keepdim=True)
    b.rgb = c * (.75 + 5.0 * m).clamp(max=1.3)
    b.a = b.a * .9
    return b


def tall_foot(f, k):
    """A foot for a grown-up: the same picture, drawn larger about the ankle."""
    f.box = tuple(v * k for v in f.box)
    return f


def dadi():
    look("#b9784c", "#8f8880", "#d9d4cb")
    whole = old_face(True)
    R = [(-12, 9), (0, 10.2), (24, 10.0), (45, 8.6), (57, 8.4), (70, 8.8), (92, 6.9), (106, 5.9), (113, 6.1), (122, 6.5)]
    n = nose()
    q = egg(n.x, n.y, 6.6, 15.8, 1.15, 1.15)                                                      # a small gold stud
    n.put(q, lin("#f0c24a") * (1.5 - .5 * (n.y - 15.8))[..., None].clamp(min=.3), .3)
    bg = [(t, c, .95) for t, c in ((93, "#f1e7d2"), (95.8, "#b3201c"), (98.6, "#f1e7d2"), (101.4, "#d9a53c"))]
    layers = {"hairback": bun(), "ear_l": longear(-1, .8), "ear_r": longear(1, .8), "face": old_face(False), "lids_l": lids(whole, -1), "lids_r": lids(whole, 1), "mark": dot("#a8131f", 3.0, -14.2), "nose": n, "brow_l": grey_brow(-1), "brow_r": grey_brow(1), "iris": iris(), "specs": specs(), "hair": grey_hair(),
              "body": sari_body(), "skirt": sari_skirt(), "sleeve_l": blouse_sleeve(-1), "sleeve_r": blouse_sleeve(1), "arm_l": tube_arm(-1, R, 57, 53, bangles=bg), "arm_r": tube_arm(1, R, 57, 53, bangles=bg),
              "leg_l": leg(-1), "leg_r": leg(1), "foot_l": tall_foot(foot(-1), 1.04), "foot_r": tall_foot(foot(1), 1.04), "toes_l": tall_foot(foot_front(-1), 1.04), "toes_r": tall_foot(foot_front(1), 1.04), "palm": palm(False), "back": palm(True)}
    info = {"look": "2.5d", "looks_like": "2.5D look. Grandmother from a village in Odisha: grey hair in a bun with jasmine, round glasses, big red bindi, wrinkles, white handloom sari with a maroon ikat border, maroon blouse, bangles",
            "good_for": "loving, wise and funny grandmother", "skin": ["#62341f", "#925634", "#b9784c", "#d9a074", "#eec6a0"], "lash": "#2a1a14", "lip": "#9c5243",
            "rig": {"thigh": 70, "shin": 68, "torso": 120, "up": 57, "fore": 53, "shx": 35, "shy": -101, "legx": 15, "eye": .92, "lid": .07, "stride": .42, "stoop": .05, "head": .95, "sk0": -12, "sk1": 146, "from": 30}}
    return "dadi_maa", layers, info


# ---------- Sarpanch Babu ----------
KURTA, JACKET, DHOTI = lin("#e3cf9f"), lin("#6e2f22"), lin("#ece6d8")


def man_outline(x, y):
    d = egg(x, y, 0, -14, 41, 43)
    d = join(d, egg(x, y, 0, 8, 41, 35), 10)
    d = join(d, egg(x, y, 0, 33, 28, 18), 16)
    return join(d, torch.minimum(egg(x, y, -25, 22, 17, 17), egg(x, y, 25, 22, 17, 17)), 14)


def man_face(eyes):
    s = face(eyes, man_outline, .30)
    x, y = s.x, s.y
    for sx in (1, -1):
        for a, b, c, w, k in (((14, 21), (20, 27), (21, 35), 1.0, .42), ((10, 13.5), (18, 19), (27, 14), .9, .40), ((31.5, 5), (35, 4), (37.5, 2), .55, .30)):
            q, t, _ = near(x * sx, y, curve(a, b, c, 12), [.1] * 12)
            s.dim(k * torch.exp(-(q.clamp(min=0) / w) ** 2) * torch.sin(t.clamp(.02, .98) * math.pi) ** .6, [.50, .32, .28])
    q, t, _ = near(x, y, curve((-17, 44.5), (0, 51), (17, 44.5), 12), [.1] * 12)                  # double chin
    s.dim(.30 * torch.exp(-(q.clamp(min=0) / 1.1) ** 2), [.50, .32, .28])
    s.over(.10 * step(20, 34, y) * step(-1, -5, man_outline(x, y)) * (.6 + .6 * noise(x, y, 9, 3)).clamp(0, 1), lin("#4a4440"))   # shaved this morning
    return s


def turban():
    """A pagdi: bands of cloth wound round the head, with a free end."""
    s = Sheet(-64, -98, 64, 20)
    x, y, ax = s.x, s.y, s.x.abs()
    rng = np.random.default_rng(6)
    for i in range(150):  # short grey hair at the temples
        sx = 1 if i % 2 else -1
        v = rng.uniform(0, 1)
        q = np.array([sx * (41.5 - v * 1.0 - rng.uniform(0, 5.5) * (1 - v * .7)), -26 + v * 26])
        lock(s, curve(q, q + np.array([sx * .8, 2.5]), q + np.array([sx * .6, 5]), 6), .9, rng.uniform(.5, 1.0), -20, rng)
    red, yel = lin("#c5371f"), lin("#e6a02c")
    def band(d, t, n, seed, pal=0):
        """t along the band, n across it from 0 to 1."""
        c = red.expand(s.h, s.w, 3)
        c = LAY(step(.80, .84, n) * step(.96, .92, n), yel, c)
        c = LAY(step(.06, .10, n) * step(.20, .16, n), yel, c)
        dt = torch.sqrt((((t / 9) % 1 - .5) * 9) ** 2 + ((n - .5) * 15) ** 2)
        c = LAY(step(1.9, 1.5, dt), yel, c)
        h = blur(s.swell(d, .62), .5) + .9 * torch.cos(n * 11 + seed + .2 * torch.sin(t * .1)).abs()
        s.dim(.5 * step(3.5, 0, d), [.42, .28, .28])
        s.put(d, s.light(blur(h, .5), c, "cloth"))
    dome = both(egg(x, y, 0, -44, 46, 42), y + 30)
    band(dome, x, ((y + 86) / 50) % 1, 1)
    for k in range(5):  # layers that cross over each other in front
        for sx in ((1, -1) if k % 2 else (-1, 1)):
            a, b, c = (sx * 49, -19 - k * 8.5), (sx * 20, -44 - k * 8.0), (-sx * (40 - k * 3), -52 - k * 7.0)
            w = np.array([7.5, 9.5, 10.5, 9.5, 7.5]) * (1 - .05 * k)
            pts = curve(a, b, c, 15)
            q, t, sd = near(x, y, pts, np.interp(np.linspace(0, 1, 15), np.linspace(0, 1, 5), w))
            band(q, t * 110, (sd * sx / 20 + .5).clamp(0, 1), k)
    q, t, sd = near(x, y, curve((-47, -20), (0, -47), (47, -20), 20), [7] * 20)
    band(q, t * 110, (sd / 14 + .5).clamp(0, 1), 3)
    fan = both(both(egg(x + 0, y, 14, -74, 15, 23), (x - 14).abs() * .9 + (y + 66) * .46 - 3), y + 62)    # the stiff fan on top
    fan, t, sd = near(x, y, [(9, -66), (17, -93)], [3.5, 11])
    h = blur(s.swell(fan, .4), .4) + 1.2 * torch.cos(sd * 1.1).abs()
    c = LAY(step(.88, .92, t) * step(1.0, .97, t), yel, red.expand(s.h, s.w, 3))
    s.put(fan, s.light(blur(h, .4), c, "cloth"))
    br = egg(x, y, 7, -60, 4.6, 5.2)                                                              # a brooch
    s.dim(.5 * step(2, 0, br), [.4, .3, .3])
    s.put(br, s.light(s.swell(br, .9), lin("#e0a93a").expand(s.h, s.w, 3), "hair") * 1.5)
    br = egg(x, y, 7, -60, 2.2, 2.6)
    s.put(br, lin("#1f7a55") * (1.3 - .25 * (y + 60))[..., None].clamp(min=.3), .3)
    return s


def moustache():
    """A proud one, turned up at the ends. (0, 0) is the middle of the upper lip."""
    s = Sheet(-36, -18, 36, 14)
    rng = np.random.default_rng(12)
    old = p.HAIR
    p.HAIR = (lin("#2b1c15"), lin("#8c6a54"))
    for i in range(230):
        sx, v = (1 if i % 2 else -1), rng.uniform(0, 1)
        r = rng.uniform(-1, 1)
        a = np.array([sx * (1.0 + v * 9), -2.6 + v * 1.5 + r * 2.2])
        b = np.array([sx * (14 + v * 7), 5.6 + r * 2.4 - v])
        c = np.array([sx * (21 + v * 9.0), 1.5 - v * 11.5 + r * .9])
        lock(s, curve(a, b, c, 12), 1.35, rng.uniform(.7, 1.25), -1, rng)
    p.HAIR = old
    return s


def jacket():
    s = Sheet(-70, -160, 70, 74)
    x, y, ax = s.x, s.y, s.x.abs()
    neck_skin(s, 15.5, -156, -96)
    half = smooth_row(y, [(-130, 16), (-125, 24), (-119, 38), (-112, 47), (-101, 50), (-80, 51), (-50, 56), (-25, 58), (0, 55), (40, 55), (74, 60)])
    low = 60 + 1.6 * torch.sin(x * .12 + 1)
    k = both((ax - half) * .93, both(-130 - y, y - low, 2), 3)
    k = torch.maximum(k, -torch.maximum(torch.maximum(ax - 2.2, y - 70), 20 - y))                   # slit in front
    L = [(((-50, 12), (-38, 30), (-42, 62)), 3, 1.1), (((48, 12), (36, 32), (40, 62)), 3, 1.1), (((-20, 8), (-16, 34), (-20, 62)), 3, .9), (((20, 8), (17, 36), (22, 62)), 3, .9), (((-34, 4), (-28, 30), (-31, 60)), 2.4, .7), (((34, 4), (28, 30), (30, 60)), 2.4, .7)]
    s.put(k, cloth(s, k, KURTA, L, .42, 3))
    s.dim(.45 * torch.exp(-((y - low + 4) / .35) ** 2) * (k < 0), [.6, .5, .42])
    s.dim(.55 * step(24, 6, y) * step(-1, 6, y), [.52, .42, .38])
    col = both(ax - 17.5 - .15 * (y + 130), both(-136 - y + .012 * x * x, y + 120 - .02 * x * x, 2), 2)   # stand-up collar of the kurta
    s.put(col, cloth(s, col, KURTA * 1.05, [], .4, 6))
    s.dim(.5 * (torch.exp(-(x / .5) ** 2)) * (col < 0), [.5, .4, .35])
    j = both((ax - half - 1.2) * .93, both(-128 - y, y - 9 - .0035 * x * x, 2), 3)
    j = torch.maximum(j, -(both(ax - 17 - .1 * (y + 130), y + 112 - 0 * x, 0) if 0 else torch.maximum(ax - (-96 - y) * .50, y + 96)))
    belly = 5.5 * g2(x, y, 0, -34, 30, 30)
    F = [(((-46, -86), (-32, -76), (-12, -80)), 2.3, .9), (((46, -88), (34, -76), (14, -78)), 2.3, .9), (((-54, -22), (-32, -13), (-6, -19)), 2.4, 1.0), (((55, -20), (34, -11), (8, -17)), 2.4, 1.0), (((-52, -48), (-36, -42), (-14, -44)), 2.0, .5), (((52, -50), (36, -43), (14, -45)), 2.0, .5)]
    wv = 1 + .05 * torch.sin((x + y) * 3.0) + .03 * noise(x, y, 12, 1)
    s.dim(.5 * step(3, 0, j) * (k < 0), [.45, .36, .34])
    s.put(j, s.light(blur(s.swell(j, .45), .5) + folds(s, F) + belly + .8 * noise(x, y, .05, 4), JACKET * wv[..., None], "cloth"))
    s.dim(.6 * torch.exp(-((x - 3.2) / .45) ** 2) * (y > -94) * (j < -.4), [.36, .28, .26])
    s.dim(.5 * step(1.6, .2, (j + 1.8).abs()) * (j < 0) * .5, [.5, .4, .38])
    for i, by in enumerate((-84, -66, -48, -30, -12)):
        s.dim(.55 * g2(x, y, .4, by + 1.2, 2.6), [.40, .30, .28])
        b = egg(x, y, 0, by, 2.5, 2.5)
        s.put(b, s.light(s.swell(b, .6), lin("#d9a53c").expand(s.h, s.w, 3), "hair") * 1.4)
    for sx, py, w in ((1, -74, 12), (-1, -18, 14), (1, -18, 14)):                                    # pockets
        u, v = x * sx - 29, y - py
        s.dim(.6 * torch.exp(-(torch.maximum(u.abs() - w, v.abs() - .2).clamp(min=0) / .5) ** 2), [.35, .26, .25])
        s.over(.3 * torch.exp(-(torch.maximum(u.abs() - w, (v - 1.0).abs() - .1).clamp(min=0) / .4) ** 2), JACKET * 1.9)
    for i, c in enumerate(("#20407a", "#b5251c")):                                                   # two pens in the pocket
        q, _, _ = near(x, y, [(24 + i * 4.2, -74.4), (24 + i * 4.2, -82)], [.95, .95])
        s.put(both(q, y + 74.3), s.light(s.swell(q, 1), lin(c).expand(s.h, s.w, 3), "hair") * 1.3)
        q, _, _ = near(x, y, [(24.9 + i * 4.2, -80.5), (24.9 + i * 4.2, -76.0)], [.35, .3])
        s.put(q, lin("#e8e2d4"), .3)
    return s


def dhoti_leg(sx):
    """Hip (0, 0), knee 78, ankle 152: folds of white cotton down to the calf."""
    s = Sheet(-34, -14, 34, 164)
    x, y = s.x, s.y
    d = limb(s, [(-14, 14), (100, 11), (112, 10.8), (128, 8.8), (144, 7.0), (152, 7.2), (164, 7.8)], [(-14, 0), (112, .9 * sx), (150, 0), (164, 0)])
    h = blur(s.swell(d, .78), .6) + .9 * g2(x.abs(), y, 5.4, 150, 2, 2.8)
    s.put(d, s.light(h, skin_tone(s)))
    s.dim(.75 * step(136, 120, y), [.44, .30, .28])
    half = smooth_row(y, [(-14, 24), (20, 27), (70, 25), (100, 22.5), (124, 21), (164, 21)])
    low = 125 + 5.5 * (x * sx / 20) + 1.8 * torch.sin(x * .45)
    c = both(x.abs() - half, both(-13 - y, y - low, 1), 4)
    ph = (x + sx * 9 * torch.sin(y * .018)) * .42
    h = blur(s.swell(c, .55), .7) + 1.6 * torch.cos(ph).abs() ** .7 + folds(s, [(((-22 * sx, 64), (-4 * sx, 82), (20 * sx, 74)), 2.6, 1.3), (((20 * sx, 88), (4 * sx, 98), (-18 * sx, 90)), 2.4, .9), (((-22 * sx, 30), (0, 44), (22 * sx, 34)), 2.8, .8)])
    col = DHOTI.expand(s.h, s.w, 3)
    v = low - y
    col = LAY(step(1.4, 1.8, v) * step(5.0, 4.6, v), lin("#a5262a"), col)
    col = LAY(step(6.2, 6.5, v) * step(7.3, 7.0, v), lin("#d9a53c"), col)
    s.put(c, s.light(blur(h, .5), col, "cloth"))
    s.dim(.36 * (1 - torch.cos(ph).abs()) ** 2 * (c < 0), [.55, .48, .46])
    s.dim(.35 * step(10, -12, y) * 0 + .4 * step(1.0, .1, v) * (c < 0), [.5, .42, .4])
    return s


def dhoti_hips():
    s = Sheet(-56, -18, 56, 40)
    x, y = s.x, s.y
    d = both(x.abs() - 46, both(-16 - y, y - 30 + .02 * x * x, 5), 5)
    s.put(d, cloth(s, d, DHOTI, [(((-14, 4), (-5, 16), (0, 28)), 2, 1.0), (((14, 4), (5, 16), (0, 28)), 2, 1.0)], .42, 21))
    return s


def juti(f, sx, front):
    """Leather sandals on a painted foot."""
    x, y = f.x, f.y
    brown = lin("#5a2f1a")
    if front:
        x = x * sx
        sole = both(egg(x, y, .4, 12.0, 11.8, 4.2), 11.5 - y)
        st = both((y - 5.2 - .050 * (x - 1) ** 2).abs() - 2.1, f.a * -9 + 4.5)
    else:
        sole = both(near(x, y, [(-8, 13.6), (30, 13.6)], [2.1, 2.1])[0], 12.2 - y)
        st = both((x - 11 + .55 * (y - 5)).abs() - 3.4, f.a * -9 + 4.5)
    f.dim(.4 * step(1.8, 0, st), [.45, .32, .28])
    f.put(st, f.light(f.swell(st, .6), brown.expand(f.h, f.w, 3), "hair") * 1.35)
    f.put(sole, brown * .7, .4)
    return f


def sarpanch():
    look("#a9673f", "#6e6660", "#c9c3ba")
    whole = man_face(True)
    R = [(-12, 11), (0, 12.4), (26, 12.2), (48, 10.6), (62, 10.2), (76, 10.4), (100, 8.2), (114, 6.9), (122, 7.1), (132, 7.6)]
    gold = lin("#c98d2b")
    def old_scarf(sx, n):
        return recolour(p.scarf, sx, n, RED=lin("#2c6a4c"), CREAM=lin("#f0dfae"))
    def cap(sx):
        s = Sheet(-26, -20, 26, 44)
        x, y = s.x, s.y
        half = smooth_row(y, [(-20, 10), (-11, 13.5), (4, 16.6), (24, 17), (44, 16.4)])
        d = both(x.abs() - half, both(torch.where(y < 6, egg(x, y, 0, 6, 32, 22), y * 0 - 9), y - 42, 1.4), 4)
        d = both(d, -12.5 - y + .040 * x * x, 4)
        s.put(d, cloth(s, d, KURTA, [(((-14, 6), (-2, 14), (11, 9)), 2, .9), (((14, 18), (4, 26), (-10, 22)), 2, .8)], .58, 31 + sx))
        s.a = s.a * step(42, 26, y)                                                               # goes over into the sleeve painted on the arm
        return s
    k = 1.14
    layers = {"hairback": Sheet(-10, -10, 10, 10), "ear_l": ear(-1), "ear_r": ear(1), "face": man_face(False), "lids_l": lids(whole, -1), "lids_r": lids(whole, 1), "mark": mark(), "nose": nose(), "brow_l": brow(-1), "brow_r": brow(1), "iris": iris(), "tache": moustache(), "hair": turban(),
              "body": jacket(), "scarf_l": old_scarf(-1, 84), "hips": dhoti_hips(), "sleeve_l": cap(-1), "sleeve_r": cap(1),
              "arm_l": tube_arm(-1, R, 62, 58, 102, KURTA), "arm_r": tube_arm(1, R, 62, 58, 102, KURTA), "leg_l": dhoti_leg(-1), "leg_r": dhoti_leg(1),
              "foot_l": tall_foot(juti(foot(-1), -1, 0), k), "foot_r": tall_foot(juti(foot(1), 1, 0), k), "toes_l": tall_foot(juti(foot_front(-1), -1, 1), k), "toes_r": tall_foot(juti(foot_front(1), 1, 1), k), "palm": palm(False), "back": palm(True)}
    info = {"look": "2.5d", "looks_like": "2.5D look. Village headman (sarpanch) of about 55: big red and yellow turban, proud black moustache, round belly, cream kurta, brown waistcoat with gold buttons, white dhoti, green gamucha, sandals",
            "good_for": "self-important, funny headman who suspects everyone", "skin": ["#532a17", "#7f4627", "#a9673f", "#cc9062", "#e6b88c"], "lash": "#1c0f0a", "lip": "#94483a",
            "rig": {"thigh": 78, "shin": 74, "sole": 16, "torso": 130, "up": 62, "fore": 58, "shx": 47, "shy": -109, "legx": 21, "eye": .92, "lid": .04, "hand": 1.14, "from": -12, "tall": 22, "seam": 1, "stride": .8}}
    return "sarpanch_babu", layers, info


# ---------- Laxmi, the goat. Painted from the side, looking to the right ----------
FUR, PATCH, HORN = "#e9dcc4", "#8a5230", "#6b5a4a"


def fur(s, d, h, way, n, ln, seed, patch=None, w=.42):
    """Lit body colour, then thousands of short hairs that follow the body. way(x, y): the direction of the hair."""
    rng = np.random.default_rng(seed)
    x, y = s.x, s.y
    k = patch(x, y) if patch else torch.zeros_like(x)
    base = LAY(k, lin(PATCH), lin(FUR).expand(s.h, s.w, 3))
    s.put(d, s.light(blur(h, .7), base, "cloth"))
    rgb, dd = s.rgb.cpu().numpy(), d.cpu().numpy()
    P, (x0, y0, x1, y1) = p.P, s.box
    px, py = rng.uniform(x0, x1, n), rng.uniform(y0, y1, n)
    i, j = ((py - y0) * P).astype(int).clip(0, s.h - 1), ((px - x0) * P).astype(int).clip(0, s.w - 1)
    ok = dd[i, j] < -.3
    px, py, i, j = px[ok], py[ok], i[ok], j[ok]
    col = rgb[i, j] * np.exp(rng.normal(.03, .17, (len(px), 1)))
    o = np.argsort(py + rng.normal(0, 3, len(py)))
    a = way(px, py) + rng.normal(0, .22, len(px))
    brush(s, px[o], py[o], a[o], (ln * rng.uniform(.6, 1.3, len(px)))[o], w * rng.uniform(.7, 1.3, len(px))[o], col[o], alpha=.75, bend=rng.normal(0, .5, len(px)), prof=1, soft=1.1, side=.10)
    return s


def patches(x, y):
    d = torch.minimum(egg(x, y, -52, -146, 34, 24), torch.minimum(egg(x, y, 18, -120, 20, 17), egg(x, y, -8, -160, 14, 9)))
    return step(2.5, -2.5, d + 3.2 * noise(x, y, .12, 4) + 1.5 * noise(x, y, .5, 5))


def goat_body():
    s = Sheet(-106, -186, 84, -66)
    x, y = s.x, s.y
    d = near(x, y, [(-62, -130), (-30, -126), (10, -124), (44, -128)], [34, 35, 35, 34])[0]
    d = join(d, egg(x, y, -66, -134, 32, 31), 14)
    d = join(d, egg(x, y, 56, -132, 24, 30), 14)
    d = join(d, near(x, y, [(-80, -152), (-20, -156), (52, -158)], [8, 8, 9])[0], 12)
    d = join(d, egg(x, y, -18, -98, 40, 16), 14)
    h = s.swell(d, .85) + 3 * g2(x, y, -66, -130, 18, 22) + 2.5 * g2(x, y, 44, -128, 15, 24) - 2.0 * g2(x, y, -38, -124, 8, 20) - 1.6 * g2(x, y, 18, -126, 7, 22)
    fur(s, d, h, lambda a, b: math.pi - .15 - .55 * ((b + 130) / 36).clip(-1, 1) * -1 + .1 * np.sin(a * .05), 26000, 6.5, 1, patches)
    s.dim(.45 * step(-112, -86, y), [.58, .46, .44])
    u = near(x, y, [(-44, -86), (-44, -80)], [8, 6])[0]                                              # udder
    return s


def goat_neck():
    """(0, 0) is in the chest, the head at 62. Painted leaning to the right by half a radian."""
    s = Sheet(-36, -86, 64, 34)
    x, y = s.x, s.y
    e = np.array([math.sin(.5), -math.cos(.5)])
    at = lambda t, o=0: (e[0] * t - e[1] * o * 1., e[1] * t + e[0] * o)
    d = near(x, y, [at(-4, -2), at(24, 0), at(62, 2)], [25, 18.5, 14.5])[0]
    h = s.swell(d, .9)
    fur(s, d, h, lambda a, b: np.full(len(a), math.pi / 2 + .35), 15000, 7.5, 2, lambda a, b: step(-22, -34, b + .5 * a + 2 * noise(a, b, .2, 3)) * .0 + step(3, -3, near(a, b, [at(66, 4), at(36, 15)], [13, 8])[0] + 2.5 * noise(a, b, .2, 6)))
    s.dim(.34 * step(4, 18, (x * -e[1] + y * e[0])), [.60, .48, .46])                                # the side that is turned away from the light
    # the strap of the bell
    t, o = x * e[0] + y * e[1], x * -e[1] + y * e[0]
    q = both((t - 37 + .020 * o * o).abs() - 2.7, d - 1)
    s.dim(.5 * step(2.5, 0, q), [.45, .34, .32])
    s.put(q, cloth(s, q, LAY(step(.1, .5, torch.sin(o * 1.25)) * ((t - 37 + .020 * o * o).abs() < 1.3), lin("#e6a92f"), lin("#b3261f").expand(s.h, s.w, 3)), [], .5, 2))
    s.a = s.a * step(33, 12, y)                                                                      # melts into the chest
    return s


def goat_head():
    """(0, 0) is where the neck ends; the nose is at the right."""
    s = Sheet(-34, -70, 62, 34)
    x, y = s.x, s.y
    for cx, sh in ((-4, .55), (4, 1.)):  # horns, curved back
        q, t, sd = near(x, y, curve((cx + 5, -24), (cx + 1, -50), (cx - 21, -62), 18), np.linspace(5.4, 1.0, 18))
        h = blur(s.swell(q, 1.), .3) + .9 * torch.cos(t * 52).abs()
        s.put(q, s.light(blur(h, .3), lin(HORN) * (sh * (1.1 - .5 * t))[..., None], "hair") * 1.25)
    d = egg(x, y, 6, -8, 22, 20)
    d = join(d, near(x, y, [(12, -6), (30, 2), (44, 8)], [17, 12.5, 9.8])[0], 9)
    h = s.swell(d, .92) + 1.6 * g2(x, y, 18, -19, 8, 3.5) - 1.8 * g2(x, y, 21, -11, 7, 5) + 1.2 * g2(x, y, 24, 2, 10, 4)
    def spot(a, b):
        return step(2, -2, torch.minimum(egg(a, b, 16, -12, 15, 12), egg(a, b, -4, -18, 14, 14)) + 1.8 * noise(a, b, .25, 8))
    fur(s, d, h, lambda a, b: np.where(a > 8, math.pi + .25, math.pi - .2) + .25 * np.sin(b * .2), 15000, 4.2, 3, spot, .34)
    # nose and mouth
    s.over(.80 * step(1.05, .5, torch.sqrt(((x - 50) / 7.5) ** 2 + ((y - 4.5) / 7) ** 2 + 1e-9)), lin("#c98f80"))
    q, _, _ = near(x, y, curve((49.5, .8), (52.5, 2), (50.5, 5.2), 8), [.5, .7, .9, 1, 1, .8, .6, .4])
    s.put(q, lin("#2e120e"), .9, .9)
    q, t, _ = near(x, y, curve((52.5, 9.8), (44, 14.5), (31, 13.0), 12), [.25] * 12)
    s.put(q, lin("#4a211a"), .8, .8 )
    s.dim(.35 * step(8, 17, y) * step(26, 34, x), [.6, .46, .44])
    return s


def goat_jaw():
    """(0, 0) is the hinge; drawn behind the head. With the little beard."""
    s = Sheet(-12, -10, 46, 34)
    x, y = s.x, s.y
    d = near(x, y, [(0, 0), (14, 4.5), (29, 5.5)], [7.5, 6.5, 5.2])[0]
    rng = np.random.default_rng(4)
    n = 130
    bx = rng.uniform(12, 27, n)
    c = npc(FUR) * np.exp(rng.normal(-.35, .2, (n, 1)))
    brush(s, bx, 8 + rng.uniform(-1, 1.5, n), math.pi / 2 + rng.normal(.10, .16, n), rng.uniform(11, 20, n) * (1 - np.abs(bx - 19.5) / 14), .75, c, alpha=.9, bend=rng.normal(.2, .2, n), prof=1)
    fur(s, d, s.swell(d, .85), lambda a, b: np.full(len(a), math.pi - .1), 5000, 3.6, 5, None, .32)
    s.dim(.30 * step(0, 9, y), [.62, .5, .48])
    s.over(.55 * step(1, .5, torch.sqrt(((x - 31) / 6) ** 2 + ((y - 2.5) / 4) ** 2 + 1e-9)) * (s.a > .3), lin("#c08476"))
    return s


def goat_ear():
    """(0, 0) is the root; it hangs down and back."""
    s = Sheet(-34, -8, 12, 40)
    x, y = s.x, s.y
    q, t, sd = near(x, y, curve((0, 0), (-13, 4), (-19, 30), 14), 7.6 * np.sin(np.linspace(.35, 1, 14) * math.pi) ** .6 + .6)
    fur(s, q, s.swell(q, .6), lambda a, b: np.full(len(a), 1.9), 4500, 4.5, 6, lambda a, b: torch.ones_like(a), .34)
    s.over(.55 * step(1.0, -2.4, q + 2.2) * step(.06, .25, t) * step(.96, .7, t), lin("#c58a78"))
    s.dim(.30 * step(.25, 0, t), [.5, .4, .38])
    return s


def goat_leg(front):
    L1, L2 = (50, 50) if front else (56, 52)
    s = Sheet(-30, -32, 30, L1 + L2 + 16)
    x, y = s.x, s.y
    if front:
        rows = [(-32, 14), (-12, 17), (8, 14.5), (26, 10.2), (44, 7.4), (50, 7.6), (60, 6.2), (84, 5.0), (94, 5.9), (102, 5.7), (116, 5.7)]
    else:
        rows = [(-32, 20), (-12, 25), (8, 22.5), (28, 15), (46, 9.0), (56, 8.0), (68, 6.3), (90, 5.3), (100, 6.2), (108, 5.9), (124, 5.9)]
    d = torch.maximum(limb(s, rows, [(-32, 0), (L1, .3), (L1 + L2 + 16, 0)]), y - L1 - L2 - 3)
    h = s.swell(d, .9) + 1.0 * g2(x, y, 1, L1, 4, 4)
    fur(s, d, h, lambda a, b: np.full(len(a), math.pi / 2 + .1), 11000, 5.0, 7 + front, None, .36)
    s.dim(.30 * step(L1 - 2, L1 + L2, y), [.66, .54, .50])
    k = L1 + L2                                                                                     # hoof: two toes
    for sx, sh in ((1, .8), (-1, 1.)):
        q = near(x, y, [(sx * 2.2 + .5, k + 2), (sx * 3.1 + 2.5, k + 9)], [4.0, 5.2])[0]
        q = both(q, y - k - 12.3, 1)
        s.dim(.4 * step(1.5, 0, q), [.45, .36, .34])
        s.put(q, s.light(s.swell(q, .8), lin("#3c2a22") * sh, "hair") * 1.3)
    s.a = s.a * step(1.0, .55, torch.sqrt((x / (24 if front else 32)) ** 2 + ((y - 4).clamp(max=0) / 36) ** 2 + 1e-9) * (y < 4) + .5 * (y >= 4) * 0)
    return s


def goat_tail():
    s = Sheet(-30, -26, 14, 16)
    x, y = s.x, s.y
    q, t, sd = near(x, y, curve((4, 2), (-8, -10), (-20, -14), 10), np.linspace(6.5, 3.5, 10))
    rng = np.random.default_rng(9)
    n = 260
    u = rng.uniform(.1, 1, n)
    c = curve((4, 2), (-8, -10), (-20, -14), 101)[(u * 100).astype(int)]
    brush(s, c[:, 0], c[:, 1] + rng.normal(0, 2.5, n), rng.normal(2.9, .5, n), rng.uniform(7, 12, n), .7, npc(PATCH) * np.exp(rng.normal(-.1, .25, (n, 1))), alpha=.9, bend=rng.normal(-.5, .4, n), prof=1)
    fur(s, q, s.swell(q, .8), lambda a, b: np.full(len(a), 3.5), 3000, 5, 10, lambda a, b: torch.ones_like(a), .36)
    return s


def bell():
    """(0, 0) is the ring at the strap."""
    s = Sheet(-11, -4, 11, 24)
    x, y = s.x, s.y
    q = egg(x, y, 0, 19.2, 2.3, 2.5)
    s.put(q, lin("#5a3a14"), .4)
    half = smooth_row(y, [(0, 1.5), (3, 4.5), (8, 6.2), (14, 7.2), (18, 9.2), (24, 9.5)])
    d = both(x.abs() - half, both(1 - y, y - 18 - .02 * x * x * -1, 1), 1.5)
    h = s.swell(d, 1.0)
    s.put(d, s.light(blur(h, .3), lin("#c98d2b").expand(s.h, s.w, 3), "hair") * 1.55)
    s.over(.75 * g2(x, y, -2.6, 8, 1.1, 4.5), T([1., .93, .72]))
    s.dim(.5 * torch.exp(-((y - 14.5) / .4) ** 2) * (d < 0), [.45, .34, .22])
    q = both(egg(x, y, 0, 0, 2.2, 2.6), -egg(x, y, 0, 0, 1.1, 1.4))
    s.put(q, lin("#8f6420"), .4)
    return s


def laxmi():
    layers = {"body": goat_body(), "neck": goat_neck(), "head": goat_head(), "jaw": goat_jaw(), "ear": goat_ear(), "legf": goat_leg(1), "legb": goat_leg(0), "tail": goat_tail(), "bell": bell()}
    info = {"look": "2.5d", "body": "goat", "looks_like": "2.5D look. Cream goat with brown patches, curved horns, a little beard, a red strap with a brass bell. Four legs, seen from the side",
            "good_for": "Dadi's goat, always hungry. Walks, runs, jumps, nods, looks down to eat and chews", "skin": ["#5f2f1a", "#8c4f2c", "#b87445", "#d99c68", "#efc092"], "lash": "#2a140a"}
    return "laxmi", layers, info


ALL = {"meena": meena, "chhotu": chhotu, "dadi": dadi, "sarpanch": sarpanch, "laxmi": laxmi}

if __name__ == "__main__":
    for n in sys.argv[1:] or ALL:
        p.save(ALL[n])
