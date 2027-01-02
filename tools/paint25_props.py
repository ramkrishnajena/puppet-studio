#!/usr/bin/env python3
"""Paints the things of "Rath Ka Pahiya": the children's small rath, its wheels, and what lies around.

Run:  .venv/Scripts/python tools/paint25_props.py [name ...]     They are written as PNG to OUT25, or to stories/places.
A prop of size 100 is 180 stage units high in 2D Studio. All painted by code: original and free to use.
"""
import math
import os
import sys

import numpy as np
import torch

import paint25 as p
from paint25 import Sheet, T, blur, both, curve, egg, g2, join, lin, near, noise, smooth_row, step
from paint25_places import OUT, face_of_god, glow, shade, stamp, soften
from paint25_village import LAY, brush, npc


def wood(q, d, col, seed=0, along="x", flat=.55, shine=1.):
    a, b = (q.x, q.y) if along == "x" else (q.y, q.x)
    g = noise(a * .35, b * 3.2, .10, seed) + .5 * noise(a * .2, b * 7, .16, seed + 1)
    h = blur(q.swell(d, flat), .4) + .5 * g
    q.put(d, q.light(h, lin(col) * (1 + .20 * g)[..., None], "cloth") * shine)


def nail(q, x, y, r=1.5):
    e = egg(q.x, q.y, x, y, r, r)
    q.dim(.5 * step(1.6, 0, e), [.4, .32, .30])
    q.put(e, lin("#4b4540") * (1.3 - .35 * (q.y - y) - .35 * (q.x - x))[..., None].clamp(min=.2), .4)


def wheel(R=46, spokes=8, rim="#8a5330", paint_=None, bites=(), old=0., pad=1.):
    """A wooden cart wheel. (0, 0) is the hub."""
    s = Sheet(-R * pad, -R * pad, R * pad, R * pad)
    x, y = s.x, s.y
    r, a = torch.sqrt(x * x + y * y + 1e-6), torch.atan2(y, x)
    bite = torch.ones_like(r) * 99
    for an, dist, br in bites:
        cx, cy = math.cos(an) * R * dist, math.sin(an) * R * dist
        u, v = x - cx, y - cy
        bite = torch.minimum(bite, torch.sqrt(u * u + v * v) - br * (1 + .11 * torch.cos(torch.atan2(v, u) * 9 + an * 5)))
    for i in range(spokes):
        t = math.pi * 2 * (i + .5) / spokes
        ux, uy = math.cos(t), math.sin(t)
        along, off = x * ux + y * uy, -x * uy + y * ux
        d = both(off.abs() - R * .068 - .02 * (R * .8 - along).clamp(min=0) * .3, torch.maximum(R * .14 - along, along - R * .80))
        d = torch.maximum(d, -bite)
        q = s
        g = noise(along * .3, off * 3, .12, i)
        c = lin(rim) * (1.12 + .22 * g)[..., None] * T([1.05, 1.0, .95])
        s.dim(.45 * step(2.4, -.2, d + .6), [.45, .35, .32])
        s.put(d, s.light(blur(s.swell(d, .9), .3) + .3 * g, c, "cloth"))
    ring = both(torch.maximum(r - R + .6, R * .77 - r), -bite, 1.2)
    ang = a * 6 / (2 * math.pi)
    g = noise(torch.cos(a) * r, torch.sin(a) * r, .16, 3) + .5 * torch.sin(r * 2.1 + 2 * noise(x, y, .05, 5))
    seam = ((ang % 1 - .5).abs() * r * 1.05)
    h = blur(s.swell(ring, .85), .4) + .35 * g - 1.6 * torch.exp(-(seam / .9) ** 2)
    s.dim(.45 * step(2.6, 0, ring), [.45, .35, .32])
    s.put(ring, s.light(h, lin(rim) * (1 + .13 * g)[..., None], "cloth"))
    s.dim(.55 * torch.exp(-(seam / .7) ** 2) * (ring < 0), [.35, .26, .24])
    if paint_:
        k = both(torch.maximum(r - R * .96, R * .82 - r), ring + .5)
        n = 24
        u = ((a / (2 * math.pi) * n) % 1 - .5) * 2
        s.put(k, lin(paint_[0]) * (1.05 - .10 * (x + y) / R + .10 * g)[..., None], .8, .93)
        e = torch.sqrt((u * r * math.pi / n) ** 2 + (r - R * .89) ** 2) - R * .030
        s.put(both(e, k), lin(paint_[1]), .6, .95)
    if bites:                                                                                     # pale, fresh wood with tooth marks
        e = both(ring, bite - R * .065)
        s.put(e, lin("#e6bf86") * (1 + .22 * torch.sin(torch.atan2(y, x) * 60))[..., None], .8)
        s.dim(.35 * step(R * .03, 0, bite) * (ring < 0), [.6, .46, .36])
    hub = r - R * .19
    s.dim(.5 * step(3, 0, hub), [.42, .32, .30])
    wood(s, hub, "#6b3c20" if not paint_ else paint_[0], 7, flat=.9)
    for q, c in ((.115, paint_[1] if paint_ else "#4b4540"), (.085, "#2b211c")):
        e = r - R * q
        s.put(e, s.light(s.swell(e, .6), lin(c).expand(s.h, s.w, 3), "hair") * 1.3)
    for i in range(6):
        nail(s, math.cos(i * math.pi / 3 + .26) * R * .88, math.sin(i * math.pi / 3 + .26) * R * .88, R * .024) if not bites and not paint_ else None
    if old:
        s.over(.30 * old * step(-.1, .9, noise(x, y, .05, 9)) * (s.a > .5), lin("#b9a68a"))
        s.dim(.4 * old * step(.2, .9, noise(x, y, .09, 11)) * 1., [.6, .55, .48])
    return s


WH = 46       # radius of a wheel of the small rath, in units of the picture
XS = (-74, 74)


def cart(stage="full", left=True, right=True, bare=False):
    """The small rath. (0, 0) is on the ground under its middle. stage: frame (only wood) or full."""
    s = Sheet(-150, -332, 150, 1)
    x, y = s.x, s.y
    yb = -WH - 8                                                                                  # height of the floor of the cart
    for cx in XS:                                                                                 # axles
        q = egg(x, y, cx, -WH, 7.5, 7.5)
        wood(s, q, "#5a3319", 3, flat=.9)
        q = egg(x, y, cx, -WH, 3, 3)
        s.put(q, lin("#c99a62"), .5)
        s.dim(.5 * torch.exp(-((torch.sqrt((x - cx) ** 2 + (y + WH) ** 2) - 1.6) / .35) ** 2), [.5, .4, .3])
    # bamboo posts
    top = -232
    for px, k in ((-62, .78), (62, .78), (-88, 1.), (88, 1.)):
        t = ((y - top) / 14) % 1 if 0 else None
        q = torch.maximum((x - px).abs() - 5.2, torch.maximum(top - y, y - yb + 4))
        wood(s, q, "#b98f4a" if k == 1 else "#96713a", int(px) + 90, "y", .8)
        for yy in np.arange(top + 20, yb, 38):
            s.dim(.45 * torch.exp(-((y - yy) / 1.1) ** 2) * (q < 0), [.45, .36, .28])
            s.over(.25 * torch.exp(-((y - yy + 2.2) / 1.1) ** 2) * (q < 0), lin("#f0dca4"))
        if stage == "full":                                                                       # red paper wound round them
            s.over(step(-.1, .1, torch.sin((y + (x - px) * 1.1) * .24)) * (q < 0) * .9, lin("#c8261e") * k)
    if stage == "full":
        # the back cloth, and the three gods in front of it
        q = torch.maximum(x.abs() - 82, torch.maximum(-226 - y, y - yb + 2))
        f = .5 + .5 * torch.sin(x * .33 + .5 * torch.sin(y * .03))
        s.put(q, lin("#8e1d2c") * (.75 + .5 * f)[..., None], 1)
        a, b = torch.remainder(x + 9 * (torch.floor(y / 18) % 2), 18) - 9, torch.remainder(y, 18) - 9
        s.over(step(.5, -.3, torch.sqrt(a * a + b * b) - 1.9) * (q < -2) * .8, lin("#f0c65a"))
        s.dim(.5 * step(-190, -226, y) * (q < 0), [.4, .3, .32])
        for who, dx, k in (("b", -46, .50), ("j", 46, .50), ("s", 0, .47)):
            face_of_god(s, dx, -116, k, who)
        q = torch.maximum(x.abs() - 80, (y + 76).abs() - 9)                                        # a seat with a white cloth
        s.put(q, lin("#f1e6cd") * (.9 + .16 * torch.sin(x * .5))[..., None], 1)
        s.over(step(1.3, .5, (y + 71).abs()) * (q < 0), lin("#c8261e"))
    # the floor: three planks
    for i in range(2):
        q = both(x.abs() - 112 + 3 * i, (y - yb + 3 - i * 13 + 6).abs() - 6.3, 1.5)
        wood(s, q, ("#a8703e", "#8f5a30")[i], 20 + i)
        for nx in (-100, -50, 0, 50, 100):
            nail(s, nx, yb + i * 13 - 9)
    if stage == "full":
        n = 20                                                                                    # a skirt of cloth points with bells
        u = torch.remainder(x + n / 2, n) - n / 2
        i = torch.floor((x + n / 2) / n) % 2
        q = torch.maximum(torch.maximum(u.abs() - (yb + 24 - y) * .55, x.abs() - 110), yb - 1 - y)
        s.dim(.4 * step(2.2, 0, q), [.45, .35, .34])
        s.put(q, LAY(i, lin("#1e6a5a"), lin("#f0b224").expand(s.h, s.w, 3)) * (1.1 - .012 * (y - yb) - .02 * u)[..., None], .8)
        s.put(torch.maximum(torch.sqrt(u * u + (y - yb - 24) ** 2) - 2.3, x.abs() - 108), lin("#e8b23a") * (1.2 - .2 * (y - yb - 24))[..., None].clamp(min=.3), .5)
        # the tower, sewn from an old sari of Dadi and a red cloth
        t = ((y + 322) / 92).clamp(0, 1)
        half = 7 + 97 * t ** .88 + 3.5 * torch.sin(t * 7).abs() * t
        d = torch.maximum(x.abs() - half, torch.maximum(-318 - y, y + 226))
        st = torch.sin(x / half * math.pi * 3.5)
        c = LAY(step(-.15, .15, st), lin("#c8261e"), lin("#f0b224").expand(s.h, s.w, 3)) * (1 + .05 * noise(x, y, .05, 2))[..., None]
        c = LAY(step(.0, .03, t - .60) * step(.68, .65, t), lin("#f4ead2"), c)
        c = LAY(step(.0, .02, t - .625) * step(.655, .64, t), lin("#1e6a5a"), c)
        h = blur(s.swell(d, .50), .8) + 1.5 * st.abs() + 1.0 * torch.sin(x * .12 + y * .1)
        s.put(d, s.light(h, c, "cloth"))
        p_ = torch.maximum((x + 34 - .2 * y - 55).abs() - 9, (y + 262).abs() - 8)                  # a patch, because it is home-made
        s.put(both(p_, d + 1), lin("#4f7fa0") * (1 + .08 * torch.sin(x * 2.5) * torch.sin(y * 2.5))[..., None], .8)
        s.over(step(.5, .1, (p_ + 1.6).abs()) * (torch.sin((x + y) * 1.9) > 0) * (d < 0), lin("#f4ead2"))
        u = torch.remainder(x + 8, 16) - 8                                                         # its frill
        q = torch.maximum(torch.maximum(egg(u, y, 0, -224, 8.6, 15), x.abs() - 106), -230 - y)
        s.dim(.45 * step(3, 0, q), [.4, .3, .32])
        s.put(q, lin("#f0b224") * (1.08 - .03 * u - .012 * (y + 224))[..., None], .8)
        s.over(step(.9, .3, (egg(u, y, 0, -224, 8.6, 15) + 2.6).abs()) * (q < 0), lin("#c8261e"))
        q = torch.maximum(x.abs() - 107, (y + 229).abs() - 4.2)
        s.put(q, s.light(s.swell(q, .8), lin("#1e6a5a").expand(s.h, s.w, 3), "cloth") * 1.1)
        rng = np.random.default_rng(3)                                                            # marigolds
        for (ax, bx, sag) in ((-96, -32, 30), (-32, 32, 30), (32, 96, 30)):
            for j, (gx, gy) in enumerate(curve((ax, -210), ((ax + bx) / 2, -210 + sag * 1.9), (bx, -210), 15)):
                r = rng.uniform(4.4, 5.3)
                an = torch.atan2(y - gy, x - gx)
                e = egg(x, y, gx, gy, r, r) + .5 * torch.sin(an * 8)
                s.dim(.3 * step(1.6, 0, e), [.45, .35, .34])
                s.put(e, (lin("#f29a14") if j % 5 else lin("#d8432a")) * (1.05 - .07 * (x - gx) - .07 * (y - gy) + .18 * torch.sin(an * 8 + 1))[..., None].clamp(min=.2), .6)
        for yy, rx, ry, cc in ((-318, 9, 4, "#1e6a5a"), (-324, 6, 6, "#e8b23a")):
            e = egg(x, y, 0, yy, rx, ry)
            s.put(e, s.light(s.swell(e, .9), lin(cc).expand(s.h, s.w, 3), "hair") * 1.35)
    else:
        for yy in (-226, -150):                                                                   # cross bars tied with rope
            q = torch.maximum(x.abs() - 96, (y - yy).abs() - 4.4)
            wood(s, q, "#a98244", int(-yy), flat=.8)
            for px in (-88, 88, -62, 62):
                q = both((x - px).abs() - 7.5, (y - yy).abs() - 7, 2)
                s.put(q, s.light(s.swell(q, .8) + .7 * torch.sin((x + y) * 2.0), lin("#c9ab74").expand(s.h, s.w, 3), "cloth"))
    for cx, on in zip(XS, (left, right)):
        if on:
            w = wheel(WH, 8, "#8a5330", ("#c8261e", "#f0c65a") if stage == "full" else None, old=0. if stage == "full" else .6)
            s.dim(.42 * step(WH + 9, WH - 4, torch.sqrt((x - cx - 4) ** 2 + (y + WH - 4) ** 2)) * (y < yb + 12), [.45, .35, .34])
            stamp(s, w, cx, -WH)
        elif bare:                                                                                # the end of the axle, with no wheel on it
            q = egg(x, y, cx, -WH + 2, 30, 30)
            s.dim(.35 * step(8, -8, q) * (y < yb + 26), [.4, .3, .3])
            q = egg(x, y, cx, -WH, 13, 13)
            wood(s, q, "#5a3319", 3, flat=.9)
            q = egg(x, y, cx, -WH, 9.5, 9.5)
            s.put(q, lin("#dcae72") * (1.05 + .10 * torch.sin(torch.sqrt((x - cx) ** 2 + (y + WH) ** 2) * 2.4))[..., None], .6)
            for ux, uy in ((1, .4), (-.5, 1)):
                s.dim(.5 * step(.9, .1, ((x - cx) * uy - (y + WH) * ux).abs()) * (q < -1), [.5, .38, .3])
    return s


def rath():
    return cart()


def rath_khali():
    """For wheels that roll: the picture is twice as wide, so that both wheels lie in front of it. Its middle is the left end of the rath."""
    c = cart(left=False, right=False)
    s = Sheet(-300, -332, 300, 1)
    stamp(s, c, 150, 0)
    return s


def rath_dhancha():
    return cart("frame")


def turned(c, deg, box, at=(0, 0)):
    """The layer, turned about a point."""
    s = Sheet(*box)
    a = math.radians(deg)
    X, Y = s.x - at[0], s.y - at[1]
    u, v = X * math.cos(a) + Y * math.sin(a) + at[0], -X * math.sin(a) + Y * math.cos(a) + at[1]
    gx, gy = (u - c.box[0]) / (c.box[2] - c.box[0]) * 2 - 1, (v - c.box[1]) / (c.box[3] - c.box[1]) * 2 - 1
    src = torch.cat([c.rgb * c.a[..., None], c.a[..., None]], -1).permute(2, 0, 1)[None]
    o = torch.nn.functional.grid_sample(src, torch.stack([gx, gy], -1)[None], mode="bicubic", align_corners=False)[0].permute(1, 2, 0).clamp(min=0)
    s.a = o[..., 3].clamp(0, 1)
    s.rgb = o[..., :3] / s.a.clamp(min=1e-4)[..., None]
    return s


def rath_toota():
    """One wheel is gone: the rath leans on its bare axle, which stands on a brick."""
    s = turned(cart(left=False, bare=True), -8, (-168, -338, 168, 1), (74, 0))
    x, y = s.x, s.y
    b = Sheet(-168, -338, 168, 1)
    q = both((x + 74).abs() - 20, (y + 6).abs() - 6.4, 1)
    b.put(q, b.light(b.swell(q, .5) + .5 * noise(x, y, .2, 2), lin("#b5532f") * (1 + .14 * noise(x, y, .1, 3))[..., None], "cloth"))
    b.over(s.a, s.rgb)
    return b


def pahiya():
    return wheel(WH, 8, "#8a5330", ("#c8261e", "#f0c65a"))


def pahiya_khaya():
    return wheel(WH, 8, "#8a5330", ("#c8261e", "#f0c65a"), ((-.95, .98, 15), (-.10, 1.0, 11), (.95, 1.03, 10), (2.7, 1.0, 13)))


def pahiya_naya():
    return wheel(WH, 10, "#a8703e", ("#1e6a5a", "#f4ead2"))


def purane_pahiye():
    """Four old cart wheels, leaning on each other."""
    s = Sheet(-120, -112, 120, 8)
    rng = np.random.default_rng(2)
    for cx, k, sx in ((-52, 1.0, .80), (58, 1.0, .72), (20, .98, .92), (-20, 1.02, 1.)):
        w = wheel(WH * k, 8, "#7d5230", None, old=1.)
        q = Sheet(-WH * k, -WH * k, WH * k, WH * k)
        src = torch.cat([w.rgb * w.a[..., None], w.a[..., None]], -1).permute(2, 0, 1)[None]
        gx = q.x / (WH * k) / sx
        o = torch.nn.functional.grid_sample(src, torch.stack([gx, q.y / (WH * k)], -1)[None], mode="bicubic", align_corners=False)[0].permute(1, 2, 0).clamp(min=0)
        q.a = o[..., 3].clamp(0, 1)
        q.rgb = o[..., :3] / q.a.clamp(min=1e-4)[..., None]
        d = torch.sqrt(((s.x - cx) / sx) ** 2 + (s.y + WH * k) ** 2) - WH * k
        s.dim(.45 * step(6, -2, d), [.45, .35, .34])
        stamp(s, q, cx, -WH * k)
    n = 120                                                                                       # straw at the foot
    brush(s, rng.uniform(-100, 100, n), rng.uniform(-6, 2, n), rng.normal(0, .5, n), rng.uniform(8, 22, n), .7, npc("#d8b268") * np.exp(rng.normal(0, .25, (n, 1))), prof=3)
    return s


def khur():
    """Hoof marks that go over the ground: two toes each, and small chips of wood between them."""
    s = Sheet(-660, -27, 660, 5)                                                                  # its middle is the left end, so it lies under everybody
    x, y = s.x - 330, s.y
    rng = np.random.default_rng(5)
    for i in range(11):
        cx, cy = -300 + i * 60 + rng.normal(0, 3), -11 + (6 if i % 2 else -5)
        for sx in (-1, 1):
            u, v = x - cx, (y - cy) * 2.1
            d = egg(u - v * 0, v - sx * 5.2 * (1 - .012 * u), 0, 0, 12 - u * 0, 4.3) + .035 * u * 1.6
            s.put(d - 1.5, lin("#dcae78"), 1.5, .45)
            s.put(d, lin("#4a2b18") * (1.0 + .05 * v * sx)[..., None].clamp(min=.4), 1.2, .80)
            s.over(.30 * g2(x, y, cx + 4, cy + sx * 2.4 + 1.2, 6, .8), lin("#c48f5c"))
    for i in range(16):
        cx, cy = rng.uniform(-310, 310), rng.uniform(-20, 1)
        a = rng.uniform(0, 3.1)
        u, v = (x - cx) * math.cos(a) + (y - cy) * math.sin(a), -(x - cx) * math.sin(a) + (y - cy) * math.cos(a)
        d = both(u.abs() - rng.uniform(3, 6), v.abs() - rng.uniform(.9, 1.7), .6)
        s.dim(.4 * step(2, 0, d), [.5, .4, .36])
        s.put(d, lin("#c8261e" if i % 3 == 0 else "#e6bf86") * (1.05 - .1 * v)[..., None], .6)
    return s


def auzaar():
    """Hammer, a tin of nails, a saw, a roll of rope and planks."""
    s = Sheet(-110, -62, 110, 6)
    x, y = s.x, s.y
    for i, (a, b, c) in enumerate(((-96, 70, -4), (-84, 82, -14), (-98, 58, -24))):                # planks
        q = both(torch.maximum(a - x, x - b), (y - c).abs() - 4.8, 1)
        wood(s, q, ("#a8703e", "#b98250", "#96602f")[i], i + 2)
    q = near(x, y, [(-62, -32), (16, -46)], [3.6, 3.2])[0]                                         # the saw
    u, v = (x + 10) * .985 - (y + 42) * .17, (y + 42) * .985 + (x + 10) * .17
    bl = both(both(u - 62, -58 - u, 1), both(v - 8 + .07 * (u + 58), -7 - v, .5), .5) + .8 * (((u * .5) % 1) - .5).abs() * (v > 3)
    s.dim(.4 * step(3, 0, bl), [.5, .4, .38])
    s.put(bl, s.light(s.swell(bl, .15), lin("#b9bcbe").expand(s.h, s.w, 3), "hair") * 1.15)
    hd = both(egg(u, v, -66, 1, 17, 11), -(egg(u, v, -66, 1, 7.5, 4.5)), 1)
    wood(s, hd, "#8a4a24", 9, flat=.8)
    ro = torch.ones_like(x) * 99                                                                  # rope
    for i, (yy, rx) in enumerate(((-3, 25), (-9, 24), (-15, 22.5))):
        d = (egg(x, y, 78, yy, rx, 6.5)).abs() - 3.1
        s.dim(.35 * step(2.5, 0, d), [.5, .4, .38])
        s.put(d, s.light(s.swell(d, .9) + .9 * torch.sin((x * 1.0 + y * 2.2) * 1.5), lin("#cfae74").expand(s.h, s.w, 3), "cloth"))
    q = both((x - 30).abs() - 13, torch.maximum(-30 - y, y - 2), 1.5)                              # tin with nails
    rng = np.random.default_rng(2)
    for i in range(12):
        nx, a = 20 + i * 1.8, rng.normal(0, .25)
        s.put(near(x, y, [(nx, -28), (nx + math.sin(a) * 15, -28 - 13 * math.cos(a))], [.9, .9])[0], lin("#8d8f92") * (1 + .3 * math.sin(i)), .5)
        s.put(egg(x, y, nx + math.sin(a) * 15, -28 - 13 * math.cos(a), 1.9, 1.1), lin("#a9abad"), .5)
    s.dim(.4 * step(3, 0, q), [.5, .4, .38])
    s.put(q, s.light(s.swell(q, .9) + .8 * torch.cos(y * 1.4), lin("#4f7fa0").expand(s.h, s.w, 3), "hair") * 1.2)
    wood(s, near(x, y, [(-36, -2.5), (-88, -42)], [3.0, 2.5])[0], "#b98250", 4, flat=.9)              # hammer
    a = math.atan2(-40, -52)
    u, v = (x + 88) * math.cos(a) + (y + 42) * math.sin(a), -(x + 88) * math.sin(a) + (y + 42) * math.cos(a)
    q = both(u.abs() - 5.2, v.abs() - 13 - 1.5 * (v > 8), 1.5)
    s.put(q, s.light(s.swell(q, .9), lin("#56585c").expand(s.h, s.w, 3), "hair") * 1.35)
    return s


def saaya():
    """What the children see at night: something tall with two horns and shining eyes. It is only Laxmi from the front, but much too big."""
    s = Sheet(-130, -285, 130, 8)
    x, y = s.x, s.y
    hem = -4 + 5 * torch.sin(x * .16) + 3 * torch.sin(x * .41 + 1)
    w = 34 + 34 * ((y + 190) / 190).clamp(0, 1) ** .8
    d = both(x.abs() - w, torch.maximum(-182 - y, y - hem), 26)                                       # a body like a cloak
    for q in (egg(x, y, 0, -196, 27, 34), egg(x, y, 0, -172, 17, 24), near(x, y, [(0, -150), (0, -136)], [7, 1])[0]):
        d = join(d, q, 9)
    for sx in (-1, 1):
        X = x * sx
        d = join(d, near(X, y, curve((20, -206), (46, -204), (60, -188), 8), [7, 10, 11, 11, 9, 7, 4, 1])[0], 5)   # ears
        d = join(d, near(X, y, curve((13, -222), (26, -262), (68, -276), 14), np.linspace(8.5, 1, 14))[0], 4)      # horns
    s.put(d, lin("#050914"), 6, .90)
    for sx in (-1, 1):
        e = egg(x * sx, y, 11.5, -202, 6.2, 4.4)
        s.over(.55 * torch.exp(-(e.clamp(min=0) / 6) ** 2), lin("#e8a63c"))
        s.put(e, lin("#ffe28a") * 1.15, 1.2)
        s.put(egg(x * sx, y, 11.5, -202, 4.6, 1.2), lin("#1a1208"), .8)
    return s


def khur_paas():
    """The marks from close by, in a round frame that hangs in the air: two toes each, and red chips of wood."""
    s = Sheet(-112, -300, 112, 1)
    x, y = s.x, s.y + 188
    r = torch.sqrt(x * x + y * y + 1e-6)
    s.put(r - 108, lin("#fff6e2"), 1.2)
    s.over(step(.8, -.8, (r - 102).abs() - 1.6), lin("#a4472a"))
    disc = r - 98
    g = noise(x, y, .03, 1) + .5 * noise(x, y, .10, 2) + .3 * noise(x, y, .35, 3)
    s.put(disc, s.light(1.5 * g, lin("#b9814c") * (1.05 + .12 * g)[..., None], "cloth"), 1)
    a = math.radians(24)
    for cx, cy, k in ((-36, 34, 1.), (34, -26, .92)):
        u, v = ((x - cx) * math.cos(a) + (y - cy) * math.sin(a)) / k, (-(x - cx) * math.sin(a) + (y - cy) * math.cos(a)) / k
        for sx in (-1, 1):
            U = u * sx - 12.5 + .10 * (v + 30) * (v < 0)
            q = egg(U, v, 0, 0, 10.5 - .0 * v, 32) + .10 * v.clamp(max=0).abs() * (U.abs() / 10)
            s.put(torch.maximum(q - 3.5, disc), lin("#dcae78"), 3, .55)
            s.put(torch.maximum(q, disc), lin("#4e2d19") * (1.0 + .018 * (v + U) + .12 * g)[..., None].clamp(min=.5), 2.2, .94)
    rng = np.random.default_rng(8)
    for i in range(11):
        t, d_ = rng.uniform(0, 6.28), rng.uniform(30, 84)
        cx, cy, b = math.cos(t) * d_, math.sin(t) * d_, rng.uniform(0, 3.1)
        u, v = (x - cx) * math.cos(b) + (y - cy) * math.sin(b), -(x - cx) * math.sin(b) + (y - cy) * math.cos(b)
        q = both(u.abs() - rng.uniform(5, 11), v.abs() - rng.uniform(1.8, 3.2), 1)
        s.dim(.45 * step(4, 0, q), [.5, .4, .36])
        s.put(q, s.light(s.swell(q, .5), lin("#cf2a20" if i % 2 else "#e6bf86").expand(s.h, s.w, 3), "cloth"), .6)
    return s


def laddu():
    """A leaf plate with laddus."""
    s = Sheet(-60, -60, 60, 6)
    x, y = s.x, s.y
    q = egg(x, y, 0, -5, 54, 9)
    s.put(q, s.light(s.swell(q, .4) + .8 * torch.sin(torch.atan2((y + 5) * 6, x) * 14), lin("#6f9a3e") * (1 + .1 * noise(x, y, .1, 2))[..., None], "cloth"))
    for bx, by in ((-26, -14), (26, -14), (0, -13), (-13, -30), (14, -30), (0, -42)):
        d = egg(x, y, bx, by, 14, 13)
        s.dim(.45 * step(3, 0, d), [.45, .33, .28])
        s.put(d, s.light(blur(s.swell(d, .95), .3) + 1.1 * noise(x, y, .30, int(bx) + 40), lin("#e89a22") * (1 + .16 * noise(x, y, .4, int(bx) + 50))[..., None], "cloth") * 1.05)
    return s


def rassi():
    """The rope of the rath, from its floor (left) up to a hand (right)."""
    s = Sheet(-140, -140, 140, 1)
    x, y = s.x, s.y
    pts = curve((-138, -52), (10, -58), (136, -132), 24)
    d = near(x, y, pts, np.full(24, 3.4))[0]
    s.put(d, s.light(s.swell(d, .9) + .9 * torch.sin((x * 1.3 - y * 1.9) * 1.1), lin("#d3b27a").expand(s.h, s.w, 3), "cloth"))
    return s


ALL = {f.__name__: f for f in (rath, rath_khali, rath_dhancha, rath_toota, pahiya, pahiya_khaya, pahiya_naya, purane_pahiye, khur, auzaar, rassi, khur_paas, saaya, laddu)}

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for n in sys.argv[1:] or ALL:
        p.P = 6 if n in ("pahiya", "pahiya_khaya", "pahiya_naya", "laddu", "auzaar") else 3.4
        im = ALL[n]().image()
        im.save(os.path.join(OUT, n + ".png"), optimize=True)
        print(n, im.size, os.path.getsize(os.path.join(OUT, n + ".png")) // 1024, "KB")
