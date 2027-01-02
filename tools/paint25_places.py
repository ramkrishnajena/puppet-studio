#!/usr/bin/env python3
"""Paints the places of "Rath Ka Pahiya" for 2D Studio: an Odisha village in soft light.

Run:  .venv/Scripts/python tools/paint25_places.py [aangan ghar_raat khet talaab mandir rathyatra]
Every place is three pictures with depth: <name>.webp (sky and what is far away), <name>_mid.webp (the ground and the houses, clear elsewhere)
and <name>_front.webp (leaves and flowers near the camera, in front of the people). In a manifest they go together as "background" and
"background_layers", and the camera moves each one by its own depth. They are written to OUT25, or to stories/places. All painted by code: original and free to use.
"""
import math
import os
import sys

import numpy as np
import torch

import paint25 as p
from paint25 import Sheet, T, blur, both, curve, egg, g2, join, lin, near, noise, smooth_row, step
from paint25_village import LAY, brush, npc

OUT = os.environ.get("OUT25") or os.path.join(p.ROOT, "stories", "places")
SUN = np.array([1.06, .98, .82])


def stage():
    return Sheet(0, 0, 1707, 960)


def stamp(s, q, x, y, k=1., tint=None, flip=False, a=1.):
    """Lays a small layer on a big one, with its (0, 0) at (x, y)."""
    rgb, al = q.rgb * k, q.a * a
    if tint is not None:
        rgb = rgb * T(tint)
    x0 = q.box[0]
    if flip:
        rgb, al, x0 = rgb.flip(1), al.flip(1), -q.box[2]
    i, j = round((y + q.box[1] - s.box[1]) * p.P), round((x + x0 - s.box[0]) * p.P)
    i0, j0, i1, j1 = max(0, i), max(0, j), min(s.h, i + q.h), min(s.w, j + q.w)
    if i1 <= i0 or j1 <= j0:
        return
    c, m = rgb[i0 - i:i1 - i, j0 - j:j1 - j], al[i0 - i:i1 - i, j0 - j:j1 - j]
    R, A = s.rgb[i0:i1, j0:j1], s.a[i0:i1, j0:j1]
    na = m + A * (1 - m)
    s.rgb[i0:i1, j0:j1] = (c * m[..., None] + R * (A * (1 - m))[..., None]) / na.clamp(min=1e-5)[..., None]
    s.a[i0:i1, j0:j1] = na


def shade(s, cx, cy, rx, ry, k, col=(.42, .36, .40)):
    s.dim(k * step(1.15, .25, torch.sqrt(((s.x - cx) / rx) ** 2 + ((s.y - cy) / ry) ** 2 + 1e-9)), col)


def glow(s, cx, cy, r, col, k):
    """Light that is added, for lamps and the sun."""
    q = torch.sqrt((s.x - cx) ** 2 + (s.y - cy) ** 2)
    s.rgb = s.rgb + T(col) * (k * (torch.exp(-(q / r) ** 2) * .6 + .4 * torch.exp(-q / (r * .9))))[..., None]


def soften(s, r):
    a = blur(s.a, r)
    s.rgb = torch.stack([blur(s.rgb[..., i] * s.a, r) for i in range(3)], -1) / a.clamp(min=1e-4)[..., None]
    s.a = a


def sky(s, top, mid, low, horizon, clouds=.5, seed=1, cloud="#fff3e0"):
    t = (s.y / horizon).clamp(0, 1)
    c = LAY(step(0, .62, t), lin(mid), lin(top).expand(s.h, s.w, 3))
    c = LAY(step(.55, 1, t), lin(low), c)
    n = noise(s.x, s.y * 2.6, .0042, seed) + .45 * noise(s.x, s.y * 2.2, .014, seed + 2)
    k = step(.10, .95, n + .25 - .5 * (t - .45).abs()) * clouds
    lit = .86 + .22 * (noise(s.x - 14, s.y * 2.6 - 24, .0042, seed) - n + .35).clamp(-.5, 1)
    s.over(torch.ones_like(s.a), LAY(k * step(1.05, .75, t), lin(cloud) * lit[..., None], c))


def ground(s, y0, far, near_, seed=3, rough=.10, edge=3.):
    """Bare earth from y0 down to the bottom."""
    x, y = s.x, s.y
    t = ((y - y0) / (960 - y0)).clamp(0, 1)
    u, v = (x - 850) / (.25 + .75 * t), 260 / (.10 + t)
    c = LAY(step(0, .8, t), lin(near_), lin(far).expand(s.h, s.w, 3))
    n = .55 * noise(x, y * 3.2, .006, seed) + .35 * noise(u, v * 2, .02, seed + 1) + .25 * noise(u, v * 4, .11, seed + 2)
    c = c * (1 + rough * 2.2 * n)[..., None]
    s.put(y0 - y + edge * noise(x, y, .02, seed + 5), c, 2.)
    rng = np.random.default_rng(seed)
    m = 2600                                                                                      # little stones and straws
    d = rng.uniform(0, 1, m) ** .8
    gx, gy = rng.uniform(0, 1707, m), y0 + 8 + d * (950 - y0)
    brush(s, gx, gy, rng.normal(0, .5, m), (1.5 + 6 * d) * rng.uniform(.4, 1.3, m), .5 + .9 * d, npc(near_) * np.exp(rng.normal(0, .42, (m, 1))), alpha=.45, prof=2)


def leaves(s, blobs, n, ln, w, dark, light, seed=0, droop=.9, warm="#c9d66a", a=.95):
    """A crown of leaves made of round clusters (cx, cy, rx, ry), lit from the upper left."""
    rng = np.random.default_rng(seed)
    d, l, h = npc(dark), npc(light), npc(warm)
    bt, bb = min(b[1] - b[3] for b in blobs), max(b[1] + b[3] for b in blobs)
    for cx, cy, rx, ry in blobs:
        m = int(n * rx * ry / 1000)
        an, r = rng.uniform(0, 2 * math.pi, m), rng.uniform(0, 1, m) ** .5
        ux, uy = np.cos(an) * r, np.sin(an) * r
        k = .36 - .26 * ux - .40 * uy + .30 * (.45 - (cy + uy * ry - bt) / (bb - bt)) + rng.normal(0, .15, m)
        o = np.argsort(k + rng.normal(0, .16, m))
        k = np.clip(k, 0, 1.15)[:, None]
        c = d * (1 - k) + l * k
        c = c + (h - c) * np.clip(k - .80, 0, 1) * .9
        c = c * np.exp(rng.normal(0, .12, (m, 1)))
        brush(s, (cx + ux * rx)[o], (cy + uy * ry)[o], (droop + 1.0 * ux * -1 + rng.normal(0, .7, m))[o], ln * rng.uniform(.6, 1.3, m)[o], w * rng.uniform(.7, 1.25, m)[o], c[o], alpha=a, bend=rng.normal(.2, .4, m), prof=2, side=.16)


def trunk(s, pts, rs, col, seed=0, rings=0):
    lo, hi = np.min(pts, 0), np.max(pts, 0)
    r = max(rs) + 4
    q = Sheet(lo[0] - r, lo[1] - r, hi[0] + r, hi[1] + r)
    d, t, sd = near(q.x, q.y, pts, rs)
    d = d + .9 * noise(q.x, q.y, .12, seed)
    h = blur(q.swell(d, .9), .7)
    h = h + (1.3 * torch.sin(t * rings * 6.28).abs() if rings else 2.0 * noise(q.x * 3.2, q.y * .7, .09, seed + 1))
    c = lin(col) * (1 + .22 * noise(q.x * 2.5, q.y, .10, seed + 2))[..., None]
    q.put(d, q.light(h, c, "cloth"))
    stamp(s, q, 0, 0)


def palm_tree(s, x, y, h, lean=30, k=1., seed=0, dark="#25401f", light="#86a548", bark="#8b7560", nut=1.):
    rng = np.random.default_rng(seed)
    top = np.array([x + lean, y - h])
    trunk(s, curve((x, y), (x + lean * .1, y - h * .5), top, 14), np.linspace(9, 5.5, 14) * k, bark, seed, int(h / 9))
    n = 19
    for i, a in enumerate(sorted(rng.uniform(-math.pi * 1.12, math.pi * .12, n), key=lambda v: -abs(v + math.pi / 2) + rng.uniform(-.3, .3))):
        L = rng.uniform(95, 130) * k
        e = top + np.array([math.cos(a) * L, math.sin(a) * L * .62 + L * .42 * abs(math.cos(a)) + 8])
        m = top + np.array([math.cos(a) * L * .55, math.sin(a) * L * .72 - 8 * k])
        c = curve(top, m, e, 70)
        t = np.gradient(c, axis=0)
        t = t / np.linalg.norm(t, axis=1, keepdims=True)
        u = np.linspace(0, 1, 70)
        lit = np.clip(.45 - .35 * math.sin(a) * 1 - .2 * math.cos(a) + rng.normal(0, .08), 0, 1)
        col = npc(dark) * (1 - lit) + npc(light) * lit
        brush(s, [c[0, 0]], [c[0, 1]], math.atan2(*(c[-1] - c[0])[::-1]), 1, 1, col)
        for sd in (-1, 1):
            an = np.arctan2(t[:, 1], t[:, 0]) + sd * (.75 - .25 * u)
            ln = 30 * k * np.sin(np.clip(u * 1.02 + .10, 0, 1) * math.pi) ** .6 * rng.uniform(.85, 1.1, 70)
            brush(s, c[:, 0], c[:, 1], an, ln, 1.25 * k, col * (1.12 if sd < 0 else .78) * np.exp(rng.normal(0, .1, (70, 1))), bend=(1.57 - an) * .45, prof=1, side=.15)
        brush(s, c[:-1:3, 0], c[:-1:3, 1], np.arctan2(t[:-1:3, 1], t[:-1:3, 0]), L / 18, 1.1 * k, col * 1.35, prof=0)
    for i in range(6):  # coconuts
        q = Sheet(-9, -9, 9, 9)
        d = egg(q.x, q.y, 0, 0, 7.2 * k, 7.8 * k)
        q.put(d, q.light(q.swell(d, .9), nut * lin("#7c8a34" if i % 3 else "#a8742e").expand(q.h, q.w, 3), "cloth"))
        stamp(s, q, top[0] + (i - 2.5) * 5.5 * k, top[1] + (7 + 3 * (i % 2)) * k)


def banana(s, x, y, h, seed=0, k=1.):
    rng = np.random.default_rng(seed)
    trunk(s, curve((x, y), (x + 2, y - h * .3), (x + 4, y - h * .55), 8), np.linspace(11, 7, 8) * k, "#8c9a5a", seed)
    b = np.array([x + 4, y - h * .52])
    for a in sorted(rng.uniform(-2.9, -.25, 9), key=lambda v: abs(v + 1.57)):
        L = h * rng.uniform(.52, .74)
        e = b + np.array([math.cos(a) * L * .95, math.sin(a) * L * .75 + abs(math.cos(a)) * L * .55])
        m = b + np.array([math.cos(a) * L * .45, math.sin(a) * L * 1.0 - 8])
        q = Sheet(-L - 40, -L - 40, L + 40, L + 40)
        w = 17 * k * np.sin(np.linspace(.10, 1, 22) * math.pi) ** .55 + .5
        d, t, sd = near(q.x + b[0] - b[0], q.y, curve((0, 0), m - b, e - b, 22), w)
        rib = .5 + .5 * torch.sin(t * 150 + sd.abs() * 1.1)
        cut = step(.93, .99, noise(t * 300, sd * .3, .045, seed + 1) * .5 + .62)
        lit = .55 + .30 * torch.tanh(-sd / 5) - .12 * math.cos(a) + .12 * rib
        c = lin("#2f5a24") * (1 - lit)[..., None] + lin("#a9c552") * lit[..., None]
        q.put(d + cut * 4 * (sd.abs() > 4), c * (.9 + .15 * t)[..., None], 1.)
        q.put(near(q.x, q.y, curve((0, 0), m - b, e - b, 22), np.linspace(1.6, .4, 22) * k)[0], lin("#c3cf7c"), .8)
        stamp(s, q, *b)


def grass(s, n, xs, ys, ln, dark, light, seed=0, lean=0., w=1.1, scale=None):
    """Blades standing up. Later ones are nearer."""
    rng = np.random.default_rng(seed)
    x, y = rng.uniform(*xs, n), rng.uniform(*ys, n)
    o = np.argsort(y)
    x, y = x[o], y[o]
    t = (y - ys[0]) / max(1, ys[1] - ys[0])
    k = scale(t) if scale else .5 + .5 * t
    c = npc(dark) + (npc(light) - npc(dark)) * rng.uniform(0, 1, (n, 1)) ** 1.1
    brush(s, x, y, -math.pi / 2 + lean + rng.normal(0, .22, n), ln * k * rng.uniform(.6, 1.25, n), w * k, c, bend=rng.normal(.25, .35, n), prof=1, side=.12)


# ---------- white rice-paste drawings of Odisha: jhoti chita ----------
def jhoti(x, y, R):
    """A round lotus drawing with dots and creepers. Gives how near a line is: 0 on the line, in units."""
    r, a = torch.sqrt(x * x + y * y + 1e-6), torch.atan2(y, x)
    L = [(r - R * .09).abs()]
    for n, r0, r1, o in ((8, .12, .36, 0.), (16, .36, .58, .5), (16, .66, .92, 0.)):
        u = ((a / (2 * math.pi) * n + o) % 1 - .5) * 2                                            # -1 to 1 across a petal
        t = ((r / R - r0) / (r1 - r0)).clamp(0, 1)
        w = torch.sqrt((t * (1.02 - t) * 4).clamp(min=0)) * (1 - .35 * t)
        e = ((u.abs() - w) * r * math.pi / n).abs()
        L.append(torch.where((r / R > r0 - .01) & (r / R < r1 + .01), e, e * 0 + 99))
        L.append(torch.where((r / R > r0 + .07) & (r / R < r1 - .05), (u.abs() * r * math.pi / n), e * 0 + 99))
    L += [(r - R * .62).abs(), (r - R * .96).abs(), (r - R).abs()]
    n = 32
    u = ((a / (2 * math.pi) * n) % 1 - .5) * 2 * r * math.pi / n
    L.append((torch.sqrt(u * u + (r - R * 1.07) ** 2) - R * .017).clamp(min=0))
    n = 12                                                                                        # creepers outside
    v = ((a / (2 * math.pi) * n) % 1 - .5) * 2
    L.append(torch.where(r < R * 1.32, (r - R * (1.20 + .08 * torch.cos(v * math.pi * 2))).abs(), r * 0 + 99))
    L.append((torch.sqrt((v * r * math.pi / n) ** 2 + (r - R * 1.20) ** 2) - R * .022).clamp(min=0))
    return torch.stack(L).min(0).values


def paddy(x, y, h):
    """A drawn ear of paddy: a bent stalk with grains on both sides."""
    c = curve((0, 0), (0, -h * .6), (h * .22, -h), 14)
    L = [near(x, y, c, [.01] * 14)[0].abs()]
    for i in range(5, 14):
        px, py = c[i]
        for sd in (-1, 1):
            u, v = x - px - sd * h * .055, y - py - h * .02
            L.append((torch.sqrt((u * .75 + v * .6 * sd) ** 2 / .35 + (v * .8 - u * sd * .6) ** 2 * .55) - h * .022).clamp(min=0))
    return torch.stack(L).min(0).values


def chita(s, d, w, k=.9, col="#f5efe0", seed=1):
    """Paints the drawing d with lines w wide, like rice paste put on with a finger."""
    n = noise(s.x, s.y, .10, seed)
    s.over(step(w * 1.25, w * .55, d + .25 * w * noise(s.x, s.y, .30, seed + 1)) * k * (.84 + .22 * n).clamp(0, 1), lin(col))


# ---------- houses ----------
def thatch(s, x0, x1, top, eave, inset, seed=0, dark="#6a4a28", light="#d9b06a"):
    rng = np.random.default_rng(seed)
    x, y = s.x, s.y
    t = (y - top) / (eave - top)
    l, r = x0 + inset * (1 - t), x1 - inset * (1 - t)
    s.put(both(torch.maximum(l - x, x - r), torch.maximum(top - y, y - eave + 3), 6), lin("#4a3018"), 2)
    rows = np.arange(top + 2, eave + 6, 15.)
    for i, yy in enumerate(rows):
        u = (yy - top) / (eave - top)
        a, b = x0 + inset * (1 - u), x1 - inset * (1 - u)
        n = int((b - a) * 1.5)
        gx = rng.uniform(a, b, n)
        sl = (gx - (x0 + x1) / 2) / ((x1 - x0) / 2)
        kk = np.clip(rng.uniform(.1, .95, n) + .10 * np.sin(gx * .06 + i) - .12 * sl, 0, 1)[:, None]
        c = (npc(dark) * (1 - kk) + npc(light) * kk) * (.62 + .50 * u)
        brush(s, gx, yy - 16 + rng.uniform(-5, 6, n), math.pi / 2 - sl * inset / (eave - top) * .9 * -1 * 1. + rng.normal(0, .07, n), rng.uniform(20, 36, n), rng.uniform(.6, 1.3, n), c, prof=0, side=.18, soft=1.3)
    # the ridge
    n = int((x1 - x0) * .9)
    gx = rng.uniform(x0 + inset - 6, x1 - inset + 6, n)
    brush(s, gx, top - 5 + rng.uniform(-4, 4, n), rng.normal(0, .35, n), rng.uniform(18, 32, n), 1.2, npc("#b98f50") * np.exp(rng.normal(0, .25, (n, 1))), prof=3)
    q = both((y - top - 8).abs() - 2, torch.maximum(x0 + inset - x, x - x1 + inset))
    s.put(q, lin("#8b6a3c") * (1 + .3 * torch.sin(x * .8))[..., None], 1.5)


def wall(s, x0, x1, y0, y1, seed=0, col="#c98a55", band="#8e3f26", h=40):
    """A smooth mud wall, washed with colour, with a dark red band below."""
    x, y = s.x, s.y
    d = torch.maximum(torch.maximum(x0 - x, x - x1), torch.maximum(y0 - y, y - y1))
    c = lin(col) * (1 + .10 * noise(x, y, .010, seed) + .05 * noise(x, y, .05, seed + 1) + .03 * noise(x, y * 3, .2, seed + 2))[..., None]
    c = c * (1.06 - .16 * step(x0, x1, x))[..., None]
    e = y1 - h + 1.6 * noise(x, y, .04, seed + 3)
    c = LAY(step(-.8, .8, y - e), lin(band) * (1 + .14 * noise(x, y, .02, seed + 4))[..., None], c)
    s.put(d, c, 1.)
    s.dim(.55 * step(y0 + 75, y0 - 5, y) * (d < 0), [.46, .34, .32])                               # shadow of the roof
    return d


def post(s, x, y0, y1, r=7, col="#7a4a2a", seed=0):
    trunk(s, [(x, y0), (x + .5, (y0 + y1) / 2), (x, y1)], [r * .9, r, r * 1.05], col, seed)


def door(s, x, y1, w=86, h=168, open_=False, night=False):
    X, y = s.x - x, s.y
    f = torch.maximum(X.abs() - w / 2 - 9, torch.maximum(y1 - h - 9 - y, y - y1))
    s.put(f, lin("#5b3018") * (1 + .18 * noise(s.x, s.y * .3, .12, 5))[..., None], 1)
    chita(s, (torch.maximum(X.abs() - w / 2 - 17, y1 - h - 17 - y)).abs() + 99. * (y > y1), 1.5)
    d = torch.maximum(X.abs() - w / 2, torch.maximum(y1 - h - y, y - y1))
    if open_:
        s.put(d, lin("#1c0f0a"), 1)
        if night:
            s.put(d, LAY(step(h * 1.1, 0, torch.sqrt(X * X + (y - y1 + h * .45) ** 2)), lin("#f0a440") * .9, lin("#4a2208").expand(s.h, s.w, 3)), 1)
        return
    gr = 1 + .22 * noise(s.x * 4, s.y * .25, .10, 7)
    s.put(d, lin("#2f6b62") * gr[..., None], 1)
    for a in (-1, 1):
        for k in range(3):
            q = torch.maximum((X - a * w / 4).abs() - w / 4 + 8, (y - (y1 - h + 30 + k * (h - 24) / 3)).abs() - 19)
            s.dim(.45 * torch.exp(-(q / 1.6) ** 2), [.35, .30, .30])
            s.over(.16 * torch.exp(-((q + 2.2) / 1.2) ** 2), lin("#9fd0c0"))
    s.dim(.8 * torch.exp(-(X / 1.2) ** 2) * (d < 0), [.25, .2, .2])
    s.put(egg(X, y, 7, y1 - h * .48, 3, 3), lin("#caa04a"), 1)
    s.put(egg(X, y, -7, y1 - h * .48, 3, 3), lin("#caa04a"), 1)


def window(s, x, y, w=54, h=58, lit=False):
    X, Y = s.x - x, s.y - y
    d = torch.maximum(X.abs() - w / 2, Y.abs() - h / 2)
    chita(s, (d - 13).abs(), 1.3)
    s.put(d - 6, lin("#5b3018"), 1)
    s.put(d, lin("#f2a742") if lit else lin("#20120c"), 1)
    for k in range(-2, 3):
        s.put(torch.maximum((X - k * w / 5).abs() - 1.5, d), lin("#6b3c20"), 1)
    s.put(torch.maximum(Y.abs() - 1.5, d), lin("#6b3c20"), 1)


def pot(s, x, y, r, col="#b0562f", seed=0, k=1.):
    q = Sheet(-r * 1.4, -r * 2.1, r * 1.4, r * .4)
    X, Y = q.x, q.y
    d = egg(X, Y, 0, -r * .82, r, r * .84)
    d = join(d, both(X.abs() - r * .42, (Y + r * 1.62).abs() - r * .22), r * .3)
    d = join(d, both(X.abs() - r * .60, (Y + r * 1.84).abs() - r * .07, 1), r * .1)
    c = lin(col) * (1 + .12 * noise(X, Y * 3, .08, seed))[..., None]
    q.put(d, q.light(blur(q.swell(d, .9), .8), c, "cloth"))
    q.over(step(1.6, .8, (Y + r * 1.05 + 2.2 * torch.sin(X * 9 / r)).abs()) * (d < -1) * .85, lin("#f2e8d2"))
    q.put(both(egg(X, Y, 0, -r * 1.86, r * .50, r * .07), d + .5), lin("#2a130b"), 1)
    shade(s, x + r * .3, y, r * 1.5, r * .35, .55)
    stamp(s, q, x, y, k)


def tulsi(s, x, y, k=1.):
    """The raised place of the tulsi plant, in the middle of a courtyard."""
    X, Y = (s.x - x) / k, (s.y - y) / k
    shade(s, x + 30 * k, y + 2, 120 * k, 20 * k, .6)
    for w, a, b, c in ((64, -20, 0, "#a8482c"), (52, -36, -20, "#c2623a"), (37, -112, -36, "#cf7a48"), (48, -124, -112, "#b5532f")):
        d = torch.maximum(X.abs() - w, torch.maximum(a - Y, Y - b))
        s.put(d * k, lin(c) * (1.12 - .22 * step(-w, w, X) + .06 * noise(s.x, s.y, .05, 3))[..., None], 1)
        s.over(.25 * step(2.4, .6, (Y - a - 1).abs()) * (d < 0), lin("#ffe2bd"))
    chita(s, jhoti(X, Y + 74, 20) * k, 1.1 * k)
    for sx in (-1, 1):
        chita(s, paddy((X - sx * 28) * sx, Y + 40, 62) * k, 1.0 * k)
    chita(s, (Y + 28 + 3 * torch.sin(X * .35)).abs() * k + 99 * (X.abs() > 50), 1.0 * k)
    leaves(s, [(x - 14 * k, y - 160 * k, 24 * k, 26 * k), (x + 16 * k, y - 156 * k, 24 * k, 24 * k), (x, y - 184 * k, 24 * k, 26 * k)], 620, 9 * k, 2.8 * k, "#22401d", "#8fb04a", 5)


def khatia(s, x, y, w=210):
    """A string bed."""
    shade(s, x + 10, y, w * .62, 20, .6)
    for dx, yy, k in ((-w / 2 + 16, -12, .7), (w / 2 - 10, -12, .7), (-w / 2, 0, 1), (w / 2, 0, 1)):
        trunk(s, [(x + dx, y + yy - 58), (x + dx, y + yy)], [5 * k + 1, 4.4 * k + 1], "#8b5a32", 2)
    X, Y = s.x - x, s.y - y
    d = torch.maximum(X.abs() - w / 2 - 4, (Y + 52 + 0 * X).abs() - 11)
    wv = .5 + .25 * torch.sin((X + Y * 2.2) * .62) + .25 * torch.sin((X - Y * 2.2) * .62)
    s.put(d, lin("#c9a66c") * (.55 + .6 * wv)[..., None], 1)
    for yy in (-63, -41):
        q = torch.maximum(X.abs() - w / 2 - 7, (Y - yy).abs() - 3.6)
        s.put(q, lin("#8b5a32") * (1.2 - .12 * (Y - yy))[..., None], 1)
    q = torch.maximum((X + w * .22).abs() - w * .20, (Y + 60 - .0 * X).abs() - 9)                    # a folded red cloth
    s.put(q - 2, lin("#a8322a") * (1.05 + .18 * torch.sin(Y * 1.3) - .004 * X)[..., None], 2)
    s.over((q < 0) * step(1.2, .5, (Y + 57).abs()) * .8, lin("#f0dcb0"))


def house(s, x0, x1, y1, wall_h, roof_h, door_x, windows=(), seed=0, posts=(), lit=False, over=46, plinth=30):
    """Mud walls with drawings, a thatched roof that reaches over a raised veranda."""
    y0 = y1 - plinth - wall_h
    wall(s, x0, x1, y0 - 10, y1 - plinth, seed)
    for i, (a, b) in enumerate(windows):
        window(s, a, b, lit=lit)
    door(s, door_x, y1 - plinth, open_=lit, night=lit)
    # drawings: a lotus over the door's side, ears of paddy in rows, steps of dots
    X, Y = s.x, s.y
    cx = [c for c in np.arange(x0 + 60, x1 - 40, 96) if abs(c - door_x) > 92 and all(abs(c - a) > 78 for a, b in windows)]
    for i, c in enumerate(cx):
        if i % 2 == 0:
            chita(s, jhoti(X - c, Y - (y0 + wall_h * .46), 30), 1.2)
        base = y1 - plinth - 44
        for k in range(-2, 3):
            chita(s, paddy((X - c - k * 15) * (1 if k >= 0 else -1), Y - base, 50 - abs(k) * 8), 1.0)
        for r in range(4):
            for k in range(4 - r):
                pass
    chita(s, (Y - (y1 - plinth - 20) + 5 * torch.sin(X * .16)).abs() + 99. * ((X < x0 + 4) | (X > x1 - 4)) + 99. * ((X - door_x).abs() < 62), 1.2)
    u = (X % 39.3) - 19.6
    chita(s, (torch.sqrt(u * u + (Y - (y1 - plinth - 20)) ** 2) - 2.2).clamp(min=0) + 99. * ((X < x0 + 4) | (X > x1 - 4)) + 99. * ((X - door_x).abs() < 62), 1.0)
    # the raised floor in front of it
    q = torch.maximum(torch.maximum(x0 - 26 - X, X - x1 - 26), torch.maximum(y1 - plinth - Y, Y - y1))
    t = (Y - y1 + plinth) / plinth
    s.put(q, LAY(step(.33, .40, t), lin("#8e3f26") * (1 + .1 * noise(X, Y, .02, 4))[..., None], lin("#cf9a66") * (1 + .07 * noise(X, Y, .03, 2))[..., None]), 1)
    s.dim(.45 * step(.55, .36, t) * (t > .36) * (q < 0), [.4, .3, .3])
    chita(s, (Y - y1 + 9 + 2.6 * torch.sin(X * .24)).abs() + 99. * (q > -2), 1.0)
    for i, a in enumerate(posts):
        post(s, a, y0 - 6, y1 - plinth * .72, 7.5, "#7a4a2a", i)
    thatch(s, x0 - over, x1 + over, y0 - roof_h, y0 + 30, 90, seed + 1)
    # the eave throws a soft shadow
    s.dim(.50 * step(y0 + 92, y0 + 28, Y + 3 * noise(X, Y, .05, 6)) * (Y > y0 + 26) * (X > x0 - 10) * (X < x1 + 10), [.44, .32, .32])


def corner(s, which, n=7, seed=0, dark="#16301a", light="#6c8f3a", big=1.):
    """Leaves near the camera in a corner of the picture, out of focus."""
    rng = np.random.default_rng(seed)
    for c in which:
        sx, sy = (-1 if "l" in c else 1), (-1 if "t" in c else 1)
        bx, by = (-60 if sx < 0 else 1767), (-50 if sy < 0 else 1010)
        for i in range(n):
            a = (rng.uniform(.05, 1.35) if sx < 0 else math.pi - rng.uniform(.05, 1.35)) * (1 if sy < 0 else -1)
            L = rng.uniform(170, 330) * big
            m = 11
            u = np.linspace(.15, 1, m)
            x, y = bx + math.cos(a) * L * u, by + math.sin(a) * L * u * .75
            for sd in (-1, 1):
                k = rng.uniform(.1, .9, (m, 1))
                brush(s, x, y, a + sd * rng.uniform(.5, 1.0, m) + .25 * (1 if sy < 0 else -.4), rng.uniform(60, 96, m) * big, 13 * big, npc(dark) * (1 - k) + npc(light) * k, prof=2, side=.2)
    soften(s, 3.2)


def light_rays(s, k=.10, col=(1., .86, .58)):
    """A breath of warm air light from the upper left, and a darker foot of the picture."""
    q = torch.exp(-(((s.x - 120) * .8 + (s.y + 80) * 1.1) / 900) ** 2)
    s.rgb = s.rgb + T(col) * (q * k)[..., None]
    s.dim(.20 * step(860, 1000, s.y), [.62, .50, .50])


# ---------- the places ----------
def aangan():
    far = stage()
    sky(far, "#7fb2d6", "#bcd9e2", "#f6e3bd", 560, .7, 4)
    glow(far, 250, 250, 420, [1., .78, .42], .30)
    leaves(far, [(x, 520 - 26 * math.sin(x * .011), 90, 62) for x in range(-20, 1760, 95)], 170, 13, 4, "#54754f", "#b9c987", 2)
    for x, h, l, k in ((700, 300, 40, .8), (1190, 340, -46, .85), (980, 250, 24, .65)):
        palm_tree(far, x, 560, h, l, k, int(x), "#4d6d48", "#b2c67a", "#a2917c")
    far.over(.34 * torch.ones_like(far.a), lin("#f5e2c0"))
    soften(far, 1.3)
    mid = stage()
    ground(mid, 628, "#d8ae78", "#bd8350", 3)
    # a low mud wall with a creeper, and the neighbours' trees
    leaves(mid, [(905, 470, 110, 92), (1010, 430, 120, 104), (1120, 480, 110, 84), (1015, 520, 150, 60)], 230, 17, 5, "#27481f", "#9dbb52", 7)
    trunk(mid, curve((1010, 650), (1002, 590), (1016, 520), 8), np.linspace(19, 13, 8), "#6f4f38", 3)
    banana(mid, 800, 640, 190, 3)
    banana(mid, 1215, 640, 170, 8)
    wall(mid, 630, 1340, 560, 640, 9, "#cc945e", "#9a4a2c", 22)
    n = np.random.default_rng(1)
    brush(mid, n.uniform(630, 1340, 900), 560 + n.normal(0, 3, 900), n.normal(0, .3, 900), 20, 1.3, npc("#c79d5c") * np.exp(n.normal(0, .25, (900, 1))), prof=3)
    for i in range(8):
        chita(mid, jhoti(mid.x - 716 - i * 74, mid.y - 592, 15), 1.0)
    house(mid, 40, 640, 676, 236, 176, 330, ((520, 520),), 1, (20, 190, 470, 660))
    house(mid, 1330, 1760, 690, 240, 180, 1610, ((1450, 524),), 11, (1312, 1500))
    grass(mid, 700, (660, 1320), (640, 656), 20, "#3d5f26", "#a3b650", 4)
    shade(mid, 340, 694, 420, 26, .5)
    shade(mid, 1560, 706, 330, 26, .5)
    tulsi(mid, 1010, 690, .95)
    khatia(mid, 1400, 742, 190)
    pot(mid, 96, 716, 27, seed=1)
    pot(mid, 146, 724, 21, "#9a4526", 2)
    pot(mid, 590, 712, 23, "#b9612f", 3)
    # the great drawing on the floor
    k = ((mid.y - 628) / 332).clamp(min=.02)
    u, v = (mid.x - 850) / (.52 + .62 * k), (mid.y - 845) / (.20 + .16 * k)
    chita(mid, jhoti(u, v, 300), 3.4 / (1 + .3 * k), .80)
    for i, (x, y, sx) in enumerate(((1190, 905, 1), (1235, 886, -1), (1290, 874, 1), (1345, 858, -1), (1392, 848, 1), (1440, 834, -1))):   # the small feet of Lakshmi
        X, Y = (mid.x - x) * .9 - (mid.y - y) * .9, (mid.y - y) * 2.0
        d = torch.minimum(egg(X, Y, 0, 6, 8, 15), torch.stack([egg(X, Y, -7 + j * 3.6, -15 - 2.4 * math.sin(j), 2, 2.8) for j in range(5)]).min(0).values)
        chita(mid, d.clamp(min=0), 1.1, .75)
    light_rays(mid, .05)
    front = stage()
    corner(front, ("tl", "tr"), 8, 2)
    return far, mid, front


def ghar_raat():
    far = stage()
    sky(far, "#0c1838", "#1d3260", "#3c5480", 600, .30, 9, "#8093b8")
    r = np.random.default_rng(3)
    for i in range(230):
        x, y, k = r.uniform(0, 1707), r.uniform(0, 430) , r.uniform(.2, 1) ** 2
        far.rgb += T([.85, .92, 1.]) * (k * 1.1 * g2(far.x, far.y, x, y, .9 + .6 * k))[..., None]
    far.put(egg(far.x, far.y, 1330, 150, 46, 46), lin("#f4ecd2") * (1.0 + .10 * noise(far.x, far.y, .05, 3))[..., None], 2.5)
    glow(far, 1330, 150, 190, [.60, .68, .85], .36)
    leaves(far, [(x, 540 - 30 * math.sin(x * .012), 95, 70) for x in range(-20, 1760, 95)], 160, 13, 4, "#101f2c", "#33506a", 2, warm="#5a7a94")
    for x, h, l in ((1180, 350, 40), (1500, 320, -40), (180, 330, 36)):
        palm_tree(far, x, 590, h, l, .9, x, "#0d1a26", "#35526a", "#3a4358", .12)
    soften(far, 1.2)
    mid = stage()
    ground(mid, 628, "#b98c60", "#9a6a42", 5)
    leaves(mid, [(1420, 470, 130, 120), (1560, 430, 150, 130), (1680, 500, 120, 110)], 210, 18, 5, "#27481f", "#8cab4a", 7)
    trunk(mid, curve((1560, 612), (1552, 575), (1565, 520), 8), np.linspace(24, 16, 8), "#6f4f38", 3)
    wall(mid, -20, 1760, 566, 648, 9, "#cc945e", "#9a4a2c", 22)
    banana(mid, 1265, 650, 200, 5)
    house(mid, 250, 1130, 690, 252, 196, 700, ((420, 530), (980, 530)), 1, (232, 530, 868, 1146), True)
    shade(mid, 700, 712, 540, 26, .5)
    pot(mid, 290, 730, 27, seed=1)
    pot(mid, 340, 738, 21, "#9a4526", 2)
    k = ((mid.y - 628) / 332).clamp(min=.02)
    chita(mid, jhoti((mid.x - 700) / (.52 + .62 * k), (mid.y - 842) / (.20 + .16 * k), 210), 3.0, .7)
    # night: everything goes blue, then the lamps bring the warm light back
    lum = mid.rgb.mean(-1, keepdim=True)
    lamp = (torch.exp(-(((mid.x - 700) / 230) ** 2 + ((mid.y - 620) / 170) ** 2)) * 1.0 + .75 * torch.exp(-(((mid.x - 420) / 90) ** 2 + ((mid.y - 545) / 90) ** 2)) + .75 * torch.exp(-(((mid.x - 980) / 90) ** 2 + ((mid.y - 545) / 90) ** 2)) + .55 * torch.exp(-(((mid.x - 700) / 330) ** 2 + ((mid.y - 800) / 90) ** 2))).clamp(0, 1)[..., None]
    lit = mid.rgb.clone()
    hole = torch.stack([torch.maximum((mid.x - a).abs() - b, (mid.y - c).abs() - h) for a, b, c, h in ((420, 27, 530, 29), (980, 27, 530, 29), (700, 43, 577, 84))]).min(0).values[..., None]
    bright = (hole < 0) & (lit[..., :1] > .3)
    blue = (mid.rgb * .55 + lum * .45) * T([.17, .29, .60]) * 1.05
    mid.rgb = blue * (1 - lamp * .8) + lit * T([1.0, .66, .36]) * lamp * .95 + bright * lit * .45
    for x, y in ((612, 486), (788, 486)):  # lanterns under the eave
        q = Sheet(-20, -36, 20, 22)
        d = egg(q.x, q.y, 0, 0, 10, 13)
        q.put(near(q.x, q.y, curve((-9, -10), (0, -38), (9, -10), 12), [.9] * 12)[0], lin("#2a1c14"), 1)
        q.put(d, LAY(step(13, 2, torch.sqrt(q.x ** 2 + (q.y - 2) ** 2)), lin("#fff0b8") * 1.2, lin("#e88a22").expand(q.h, q.w, 3)), 1)
        for yy in (-12, 13):
            q.put(both(q.x.abs() - 9, (q.y - yy).abs() - 3, 1), lin("#33231a"), 1)
        stamp(mid, q, x, y)
        glow(mid, x, y, 70, [1., .58, .20], .42)
    front = stage()
    corner(front, ("tl", "tr", "br"), 7, 4, "#060d16", "#1b3040")
    return far, mid, front


def rows_of_paddy(s, y0, y1, near_h, seed, dark="#3c6a1e", light="#b5cc4c", xs=(0, 1707), n=9000):
    grass(s, n, xs, (y0, y1), near_h, dark, light, seed, .12, 1.25, lambda t: .35 + .65 * t)


def khet():
    far = stage()
    sky(far, "#6fa9d2", "#b4d8e4", "#fbe7c0", 520, .85, 12)
    glow(far, 1380, 200, 380, [1., .80, .46], .30)
    x, y = far.x, far.y
    for b, a, c, sd in ((420, 60, "#a9bfc4", 1), (462, 38, "#93b09c", 2)):
        far.put(b + a * noise(x, y * 0 + 3, .003, sd) * .8 + 6 * noise(x, y * 0, .02, sd) - y, lin(c), 2)
    leaves(far, [(q, 498 - 9 * math.sin(q * .03), 62, 26) for q in range(-20, 1760, 58)], 260, 9, 3, "#4b7044", "#a9c078", 3)
    for q, h, l in ((240, 190, 20), (310, 230, -22), (1120, 210, 24), (1500, 240, -26), (1560, 190, 16), (760, 170, 14)):
        palm_tree(far, q, 512, h, l, .55, q, "#4d6d48", "#b2c67a", "#a2917c")
    far.over(.20 * torch.ones_like(far.a) * (y < 520), lin("#f7e5c4"))
    soften(far, 1.1)
    mid = stage()
    x, y = mid.x, mid.y
    mid.put(505 - y, lin("#8aa83c") * (1 + .10 * noise(x, y * 4, .01, 3))[..., None], 2)
    # fields with mud banks between them
    edges = [505, 530, 566, 618, 690]
    for i, (a, b) in enumerate(zip(edges, edges[1:])):
        rows_of_paddy(mid, a + 3, b + 2, 13 + i * 9, 20 + i, ("#54802a", "#4d7a26", "#447222", "#3c6a1e")[i], ("#c9d973", "#c4d866", "#bcd25a", "#b2cb4e")[i], n=(5000, 6000, 7500, 9000)[i])
        e = b + (2 + 2.5 * i) * torch.sin(x * (.0042 - .0005 * i) + i * 2)
        q = (y - e).abs() - 3 - i * 1.6
        mid.put(q, lin("#9a7344") * (1 - .05 * (y - e) + .12 * noise(x, y, .03, i))[..., None], 2)
        grass(mid, 420, (0, 1707), (b - 1, b + 4 + i), 8 + i * 3, "#5d7f2c", "#b9c85c", i, 0, 1.0)
    mid.rgb = mid.rgb * (1.0 + .24 * noise(x, y * 5, .0035, 77) + .10 * noise(x, y * 4, .012, 78))[..., None]      # the wind goes over the fields
    for i, (a, b, c, e) in enumerate(((330, 532, 180, 690), (700, 532, 640, 690), (1190, 532, 1330, 690))):           # banks between the fields, towards the viewer
        r = near(x, y, curve((a, b), ((a + c) / 2 + 10, (b + e) / 2), (c, e), 14), np.linspace(1.6, 7, 14))[0]
        mid.put(r, lin("#9a7344") * (1.05 + .14 * noise(x, y, .04, i))[..., None], 2)
    # the path, and the path that the people stand on
    ground(mid, 716, "#c69a62", "#b07a48", 6, .11, 7)
    grass(mid, 2600, (0, 1707), (700, 724), 27, "#3e6420", "#a9c04a", 8, 0, 1.3)
    for i, (a, b) in enumerate(((60, 770), (420, 905), (800, 780), (1130, 925), (1560, 800), (1660, 930))):
        grass(mid, 70, (a - 60, a + 60), (b - 7, b + 7), 24, "#4d6f26", "#aebb52", 18 + i, 0, 1.3)
    mid.dim(.30 * step(716, 745, y) * step(790, 745, y), [.6, .48, .44])
    for hx in (1330,):  # a scarecrow with a pot for a head
        trunk(mid, [(hx, 700), (hx, 520)], [4.5, 4], "#8a6238", 2)
        trunk(mid, [(hx - 62, 566), (hx + 62, 560)], [3.5, 3.2], "#8a6238", 3)
        q = Sheet(-70, -60, 70, 90)
        X, Y = q.x, q.y
        d = join(both(X.abs() - 27 - .10 * Y, (Y - 22).abs() - 34, 4), near(X, Y, [(-58, 2), (58, -4)], [10, 10])[0], 8)
        q.put(d, q.light(blur(q.swell(d, .5), 1.), LAY(step(.0, .4, torch.sin(X * .42)) * .6, lin("#e9dcc0"), lin("#a8452f").expand(q.h, q.w, 3)), "cloth"))
        stamp(mid, q, hx, 564)
        pot(mid, hx, 536, 22, "#a9562e", 4)
        for a in (-1, 1):
            mid.put(egg(x, y, hx + a * 7.5, 518, 3.4, 4), lin("#f4ead2"), 1)
            mid.put(egg(x, y, hx + a * 7.5, 518.6, 1.7, 2), lin("#1c100c"), .6)
    light_rays(mid, .05)
    front = stage()
    rng = np.random.default_rng(6)
    for x0, x1, n in ((-20, 300, 130), (1440, 1730, 130)):
        g = rng.uniform(x0, x1, n)
        out = np.abs(g - 853) / 853
        k = rng.uniform(.1, 1, (n, 1))
        brush(front, g, np.full(n, 985.), -math.pi / 2 + rng.normal(0, .2, n), 150 * out ** 2 * rng.uniform(.6, 1.1, n), 4.2, npc("#2f5a18") * (1 - k) + npc("#a9c548") * k, bend=rng.normal(.3, .4, n), prof=1)
    soften(front, 2.6)
    return far, mid, front


def talaab():
    far = stage()
    sky(far, "#7cb3d4", "#c0dce0", "#f8e6c4", 470, .8, 21)
    glow(far, 420, 190, 360, [1., .80, .46], .28)
    far.put(432 - far.y, lin("#55784c"), 8)
    leaves(far, [(q, 430 - 22 * math.sin(q * .017), 80, 50) for q in range(-20, 1760, 78)], 230, 11, 3.6, "#3f6540", "#a9c27a", 3)
    for q, h, l in ((560, 280, 34), (650, 320, -30), (1010, 260, 30), (1390, 300, -36), (1470, 250, 20)):
        palm_tree(far, q, 462, h, l, .72, q, "#43643f", "#a9c06f", "#9a8872")
    far.over(.24 * torch.ones_like(far.a), lin("#f7e5c4"))
    # the water mirrors what is above it
    x, y = far.x, far.y
    i0 = round(470 * p.P)
    n = far.h - i0
    up = far.rgb[max(0, i0 - n):i0].flip(0)
    m = torch.zeros((n, far.w, 3), device=p.DEV)
    m[:up.shape[0]] = up
    m[up.shape[0]:] = up[-1:]
    sh = (2.2 * noise(x[i0:], y[i0:] * 9, .02, 4) * (1 + (y[i0:] - 470) * .05)).round().long()
    col = (torch.arange(far.w, device=p.DEV)[None] + sh).clamp(0, far.w - 1)
    m = m[torch.arange(n, device=p.DEV)[:, None].expand(n, far.w), col]
    t = ((y[i0:] - 470) / 250).clamp(0, 1)[..., None]
    m = m * T([.70, .86, .84]) * (1 - .30 * t) + lin("#2f6f6a") * (.10 + .30 * t)
    rip = step(.55, 1.1, noise(x[i0:], y[i0:] * 16, .010, 7) + .25 * noise(x[i0:], y[i0:] * 16, .05, 8))
    far.rgb[i0:] = m + T([1., .96, .86]) * (rip * .16)[..., None]
    soften(far, .9)
    mid = stage()
    x, y = mid.x, mid.y
    rng = np.random.default_rng(4)
    for i in range(64):  # lotus leaves
        cx, cy = rng.uniform(60, 1660), 500 + 190 * rng.uniform(0, 1) ** 1.3
        if 560 < cx < 900 and cy > 600:
            continue
        r = 9 + 30 * (cy - 480) / 200 * rng.uniform(.7, 1.2)
        d = egg(x, y, cx, cy, r, r * .30)
        an = torch.atan2((y - cy) * 3.3, x - cx)
        d = torch.maximum(d, 3 - ((an + 1.2).abs() * r * .8))
        mid.dim(0 * y, [1, 1, 1])
        mid.put(d, lin("#4f8a3a") * (1.05 + .25 * torch.sin(an * 9) * .5 - .012 * (x - cx) - .03 * (y - cy))[..., None], 1.2)
    for i in range(15):  # lotus flowers
        cx, cy = rng.uniform(90, 1620), 520 + 150 * rng.uniform(0, 1)
        if 540 < cx < 920 and cy > 590:
            continue
        k = .5 + .8 * (cy - 500) / 170
        q = Sheet(-26, -34, 26, 8)
        for a in (-1.15, 1.15, -.75, .75, -.38, .38, 0):
            u, v = q.x * math.cos(a) + q.y * math.sin(a), -q.x * math.sin(a) + q.y * math.cos(a)
            d = egg(u, v, 0, -13 * k, 5.4 * k, 14 * k)
            q.dim(.3 * step(2, 0, d), [.6, .4, .5])
            q.put(d, LAY(step(-24 * k, -6 * k, v), lin("#f6d9de"), lin("#d9587e").expand(q.h, q.w, 3)) * (1.05 - .02 * u)[..., None], .9)
        stamp(mid, q, cx, cy)
    # stone steps to the water, in the middle
    for i in range(6):
        a, w = 604 + i * 23, 150 + i * 13
        d = torch.maximum((x - 735).abs() - w, torch.maximum(a - y, y - a - 24))
        tt = (y - a) / 23
        c = LAY(step(.50, .58, tt), lin("#8d7868"), lin("#cbb59a").expand(mid.h, mid.w, 3)) * (1 + .13 * noise(x, y, .04, i) + .06 * noise(x, y, .2, i + 9))[..., None]
        mid.put(d, c, 1)
        mid.dim(.45 * torch.exp(-(((x + i * 31) % 96 - 48) / 1.2) ** 2) * (d < 0), [.5, .42, .40])
    ground(mid, 726, "#c69d68", "#ae7a4a", 8, .11, 8)
    q = (x - 735).abs() > 168
    keep = mid.a.clone()
    for a, b in ((-20, 560), (912, 1740)):
        grass(mid, 3000, (a, b), (700, 742), 30, "#35591f", "#a3bd4c", int(a) + 30, 0, 1.3)
        grass(mid, 260, (a, b), (690, 715), 74, "#4a6f2a", "#b3b860", int(a) + 31, .05, 1.6)
    for i, (a, b) in enumerate(((520, 770), (880, 920), (1130, 780), (1390, 905), (1610, 800))):
        grass(mid, 70, (a - 60, a + 60), (b - 7, b + 7), 24, "#4d6f26", "#aebb52", 18 + i, 0, 1.3)
    # a banyan on the left with hanging roots
    for a in ((90, 770, 150, 560, 130, 330, 62, 40), (60, 770, 40, 560, 20, 300, 44, 30), (165, 770, 190, 600, 250, 360, 34, 22)):
        trunk(mid, curve(a[:2], a[2:4], a[4:6], 12), np.linspace(a[6], a[7], 12), "#7c614a", a[0])
    trunk(mid, curve((130, 400), (260, 330), (420, 330), 10), np.linspace(26, 9, 10), "#7c614a", 6)
    for q in (230, 262, 300, 345, 386):
        trunk(mid, curve((q, 340), (q + 4, 450), (q - 3, rng.uniform(560, 690)), 8), np.linspace(4, 1.6, 8), "#8a6f56", int(q))
    leaves(mid, [(30, 250, 170, 130), (190, 190, 180, 120), (350, 240, 150, 92), (120, 340, 120, 60), (470, 290, 90, 54), (60, 90, 200, 110), (260, 80, 190, 100)], 200, 19, 6, "#1f3f1b", "#93b54a", 6)
    shade(mid, 190, 785, 330, 34, .5)
    for a, b in ((-20, 90), (70, 200), (150, 250)):                                                  # grass and roots round its foot
        trunk(mid, curve((a + 50, 740), (a + 40, 784), (a + (-10 if a < 100 else 110), 796), 8), np.linspace(17, 4, 8), "#7c614a", a + 60)
    grass(mid, 900, (-10, 290), (784, 838), 34, "#35591f", "#9fb84a", 71, 0, 1.3)
    light_rays(mid, .05)
    front = stage()
    corner(front, ("tr", "br"), 7, 8)
    return far, mid, front


# ---------- temple, mural, big rath ----------
def deula(s, x, y, w, h, col="#d9c3a0", seed=0, flag=True):
    """A temple tower of Odisha: a curved body with ribs, a ribbed stone wheel, a pot and a flag on top."""
    q = Sheet(-w, -h - 110, w, 8)
    X, Y = q.x, q.y
    t = (-Y / h).clamp(0, 1)
    half = w * .5 * smooth_row(t, [(0, 1.0), (.18, 1.0), (.20, .93), (.55, .84), (.8, .66), (.93, .44), (1.0, .34)])
    d = both((X.abs() - half) * .96, torch.maximum(-h - Y, Y), 2)
    u = X / half
    rib = torch.cos(u * 3.14159 * 3.5)
    lay = torch.cos(t * h * .42)
    hh = blur(q.swell(d, .55), 1.) + 2.6 * rib.abs() ** .5 + 1.1 * (lay > .2) * (t > .2) + 1.5 * (torch.cos(t * h * .105) > .93)
    c = lin(col) * (1 + .10 * noise(X, Y, .03, seed) + .06 * noise(X, Y, .2, seed + 1) - .10 * step(.25, 0, t))[..., None]
    q.put(d, q.light(blur(hh, .6), c, "cloth"))
    q.dim(.34 * (1 - rib.abs()) ** 3 * (d < 0), [.42, .32, .34])
    n = torch.maximum((X.abs() - w * .15), torch.maximum(-h * .17 - Y, Y))                          # niche
    q.put(n, lin("#4a2a20"), 1)
    for yy, rx, ry, cc in ((-h - 5, .20, 6, "#c0a884"), (-h - 17, .27, 12, "#e0c9a4"), (-h - 32, .14, 7, "#c9b18c"), (-h - 46, .11, 11, "#d9a53c"), (-h - 60, .05, 7, "#d9a53c")):
        e = egg(X, Y, 0, yy, w * rx, ry)
        q.put(e, q.light(blur(q.swell(e, .8), .5) + .9 * torch.cos(X / (w * rx) * 16).abs() * (ry == 12), lin(cc).expand(q.h, q.w, 3), "cloth"))
    if flag:
        q.put(torch.maximum(X.abs() - 1.1, torch.maximum(-h - 104 - Y, Y + h + 58)), lin("#6b4a2a"), 1)
        f = torch.maximum(-X + 1, torch.maximum(X - 46 + (Y + h + 92).abs() * 1.6, (Y + h + 90 + 3 * torch.sin(X * .16)).abs() - 13))
        q.put(f, lin("#d8432a") * (1.05 + .22 * torch.sin(X * .16 + 1))[..., None], 1)
    stamp(s, q, x, y)


def face_of_god(s, cx, cy, k, who):
    """The three of Puri in the way of pattachitra painters. who: j, b or s."""
    x, y = (s.x - cx) / k, (s.y - cy) / k
    put = lambda d, c, a=1.: s.put(d * k, lin(c), .9, a)
    body, line = {"j": ("#16110f", "#f3ead6"), "b": ("#f4ecdc", "#16110f"), "s": ("#e9b02c", "#16110f")}[who]
    h = 46 if who != "s" else 38
    robe = {"j": "#e2a11f", "b": "#2c5ea8", "s": "#c22a2a"}[who]
    put(both(x.abs() - 30 - .12 * y, both(h * .55 - y, y - 92), 5), robe)
    for i in range(5):
        put(torch.maximum((y - 58 - i * 8 + .008 * x * x).abs() - .9, x.abs() - 34), "#f7ecd0" if i % 2 else "#b3261f", .9)
    if who != "s":
        for sx in (-1, 1):
            put(both(near(x * sx, y, [(26, 42), (52, 42), (54, 30)], [8, 8, 7])[0], -99 - y), body)
            put(egg(x * sx, y, 54, 26, 7.5, 7.5), "#d9a53c")
            put(egg(x * sx, y, 54, 26, 4, 4), "#b3261f")
    head = both(egg(x, y, 0, 6, 45 if who == "j" else 40, h), y - 40, 10)
    put(head - 2.2, "#b3261f")
    put(head, body)
    if who == "j":                                                                               # great round eyes
        for sx in (-1, 1):
            for r, c in ((16.5, "#b3261f"), (14.3, "#f8f2e4"), (8.2, "#b3261f"), (6.6, "#120d0c")):
                put(egg(x * sx, y, 19, 2, r, r), c)
            put(egg(x, y, sx * 19 - 2, 0, 1.8, 1.8), "#ffffff")
        put((near(x, y, curve((-20, 24), (0, 35), (20, 24), 12), np.sin(np.linspace(.1, 1, 12) * math.pi * .93) * 2.6 + .5)[0]), "#d2302a")
    else:
        for sx in (-1, 1):
            for r, c in ((1.16, "#b3261f"), (1., "#fbf6ea")):
                put(both(egg(x * sx, y, 17, 9, 15 * r, 17 * r), egg(x * sx, y, 17, -5, 15 * r, 17 * r), 1), c)
            put(egg(x * sx, y, 16, 2, 5.6, 5.8), "#120d0c")
        put((near(x, y, curve((-15, 22), (0, 30), (15, 22), 12), np.sin(np.linspace(.1, 1, 12) * math.pi * .93) * 2.2 + .5)[0]), "#d2302a")
    put(near(x, y, [(0, 2), (-1, 12), (3, 15)], [.9, 1.2, 1.])[0], line, .9)
    put(both((near(x, y, curve((-7, -26), (0, -10), (7, -26), 12), [1.5] * 12)[0]), -99 - y), "#f6e7c0" if who == "j" else "#b3261f")   # tilak
    put(egg(x, y, 0, -20, 1.8, 5), "#d2302a")
    for i in range(7):                                                                           # a crown of flowers and leaves
        a = -math.pi * (.14 + .72 * i / 6)
        bx, by = 44 * math.cos(a), 4 + (h + 3) * math.sin(a)
        put(egg(x, y, bx * 1.10, by * 1.10 - 4, 7, 9), "#2c7a46")
        put(egg(x, y, bx, by, 6.4, 6.4), "#e8a020" if i % 2 else "#d8432a")
        put(egg(x, y, bx, by, 2.6, 2.6), "#f8eed2")
    put(both(egg(x, y, 0, -h - 11, 9, 17), -y - h * 0 - 99), "#d9a53c")
    put(egg(x, y, 0, -h - 10, 4.4, 9), "#b3261f")


def border(s, d, w=16, cols=("#b3261f", "#f2e2b8", "#1e5a50")):
    """Painted frames round a picture, inwards from the edge d = 0, with flowers."""
    x, y = s.x, s.y
    s.put(d, lin(cols[0]), 1)
    s.put(d + 2, lin(cols[1]), 1)
    s.put(d + 3.6, lin(cols[2]), 1)
    u, v = (x % w) - w / 2, (y % w) - w / 2
    r, a = torch.sqrt(u * u + v * v), torch.atan2(v, u)
    k = (d < -5) & (d > -w - 2)
    s.over(step(.7, -.3, r - w * .36 * (.72 + .28 * torch.cos(a * 5))) * k, lin("#f4d06a"))
    s.over(step(.6, -.3, r - w * .12) * k, lin("#d8432a"))
    s.put(d + w + 2, lin(cols[1]), 1)
    s.put(d + w + 4, lin(cols[0]), 1)


def mural(s, cx, cy, w, h):
    x, y = s.x - cx, s.y - cy
    d = torch.maximum(x.abs() - w / 2, y.abs() - h / 2)
    shade(s, cx + 6, cy + 8, w * .56, h * .58, .25)
    border(s, d, 20)
    s.put(d + 26, lin("#d9622e") * (1 + .05 * noise(s.x, s.y, .02, 3))[..., None], 1)
    q = d + 26
    n = 46                                                                                        # little flowers all over the ground
    u, v = ((s.x + 23 * (torch.floor(s.y / n) % 2)) % n) - n / 2, (s.y % n) - n / 2
    r, a = torch.sqrt(u * u + v * v), torch.atan2(v, u)
    s.over(step(.7, -.3, r - 6.5 * (.7 + .3 * torch.cos(a * 6))) * (q < -4) * .9, lin("#f3c552"))
    s.over(step(.6, -.3, r - 2) * (q < -4), lin("#a8231c"))
    arch = both(egg(x, y, 0, 20, w * .415, h * .46), y - h * .5 + 26)                              # the arch behind them
    s.put(arch - 5, lin("#f2e2b8"), 1)
    s.put(arch - 2, lin("#1e5a50"), 1)
    s.put(arch + 5, lin("#f0c65a") * (1 - .10 * (x / w).abs())[..., None], 1)
    an = torch.atan2(y - 20, x)
    s.over(step(1, 0, (arch + 1.5).abs() - 2.2) * (torch.cos(an * 46) > 0) * (y < h * .5 - 30), lin("#f6ecd0"))
    k = h / 250
    for who, dx in (("b", -w * .255), ("s", 0), ("j", w * .255)):
        face_of_god(s, cx + dx, cy - 4 * k, k * .94, who)
    low = torch.maximum(q, h * .5 - 58 - y)                                                        # a lotus seat
    s.put(low, lin("#b3261f"), 1)
    uu = (x % 30) - 15
    pet = both(egg(uu, y, 0, h * .5 - 34, 13, 21), low + 1)
    s.put(pet - 1.3, lin("#f6ecd0"), 1)
    s.put(pet + 1.3, lin("#d9587e"), 1)
    s.put(pet + 6, lin("#f0a7b6"), 1)


def mandir():
    far = stage()
    sky(far, "#78b0d6", "#bedbe4", "#fae5bf", 560, .8, 31)
    glow(far, 300, 200, 420, [1., .80, .46], .30)
    far.put(560 - far.y, lin("#5c7f52"), 8)
    leaves(far, [(q, 552 - 20 * math.sin(q * .017), 90, 70) for q in range(-20, 1760, 85)], 200, 12, 4, "#4f734a", "#b0c682", 3)
    for q, h, l in ((120, 330, 30), (820, 300, 26), (1630, 330, -30)):
        palm_tree(far, q, 570, h, l, .8, q, "#4d6d48", "#b2c67a", "#a2917c")
    deula(far, 640, 600, 130, 250, "#dccbb0", 4)
    far.over(.26 * torch.ones_like(far.a), lin("#f7e5c4"))
    soften(far, 1.1)
    mid = stage()
    x, y = mid.x, mid.y
    ground(mid, 640, "#d6b48a", "#b98d62", 8, .07)
    t = ((y - 640) / 320).clamp(min=.01)                                                            # paving stones
    u, v = (x - 853) / (.34 + .66 * t), 6.5 / (.14 + t)
    g = torch.minimum(((v * 2) % 1 - .5).abs() * 0 + (((v * 1.6) % 1) - .5).abs() * 90 * (.1 + t) ** 1.4, ((u / 150 + .5 * (torch.floor(v * 1.6) % 2)) % 1 - .5).abs() * 150 * (.34 + .66 * t))
    g = torch.minimum((.5 - (((v * 1.6) % 1) - .5).abs()) * 60 * (.10 + t) ** 1.6, (.5 - ((u / 150 + .5 * (torch.floor(v * 1.6) % 2)) % 1 - .5).abs()) * 150 * (.34 + .66 * t))
    mid.dim(.40 * torch.exp(-(g / (1.0 + 1.3 * t)) ** 2) * (y > 642), [.48, .38, .36])
    # the temple with its porch
    deula(mid, 300, 660, 250, 400, "#dcb98c", 2)
    shade(mid, 330, 672, 300, 26, .5)
    for a, b, c, h_ in ((150, 560, 560, 662), ):
        d = torch.maximum(torch.maximum(430 - x, x - 640), torch.maximum(560 - y, y - 662))
        mid.put(d, lin("#d3ad7c") * (1.04 - .0006 * (x - 430) + .08 * noise(x, y, .04, 2))[..., None], 1)
    for i in range(6):                                                                            # stepped roof of the porch
        w = 128 - i * 17
        d = torch.maximum((x - 535).abs() - w, torch.maximum(548 - i * 19 - y, y - 563 + i * 19))
        mid.put(d, lin("#e0c096") * (1.1 - .035 * (y - 548 + i * 19))[..., None], 1)
    e = egg(x, y, 535, 438, 24, 15)
    mid.put(e, lin("#d9a53c") * (1.1 - .012 * (x - 535))[..., None], 1)
    d = torch.maximum((x - 535).abs() - 30, torch.maximum(578 - y, y - 662))
    mid.put(d - 6, lin("#a8482c"), 1)
    mid.put(d, LAY(step(70, 0, torch.sqrt((x - 535) ** 2 + (y - 625) ** 2)), lin("#e0913a"), lin("#3a1c12").expand(mid.h, mid.w, 3)), 1)
    for w, a in ((210, 662), (226, 674)):
        d = torch.maximum(torch.maximum(160 - (w - 210) - x, x - 660 - (w - 210)), torch.maximum(a - y, y - a - 13))
        mid.put(d, lin("#c9a87e") * (1.12 - .03 * (y - a))[..., None], 1)
    # the long wall with the mural
    wall(mid, 790, 1760, 300, 690, 5, "#ead6b0", "#a8432a", 44)
    for a, h_ in ((788, 22),):
        d = torch.maximum(780 - x, torch.maximum(282 - y, y - 306))
        mid.put(d, lin("#b5532f") * (1.15 - .02 * (y - 282))[..., None], 1)
        s_ = ((x - 780) % 44) - 22
        mid.put(torch.maximum(egg(s_, y, 0, 283, 15, 17), 780 - x), lin("#c86a40") * (1.1 - .012 * s_)[..., None], 1)
    mid.rgb = mid.rgb
    mural(mid, 1240, 470, 640, 306)
    for cx in (850, 1640):
        chita(mid, jhoti(x - cx, y - 470, 44), 1.5, .95, "#a8432a")
        for k in range(-2, 3):
            chita(mid, paddy((x - cx - k * 17) * (1 if k >= 0 else -1), y - 640, 66 - abs(k) * 10), 1.3, .95, "#a8432a")
    chita(mid, (y - 664 + 6 * torch.sin(x * .13)).abs() + 99. * (x < 794), 1.4)
    shade(mid, 1280, 702, 560, 24, .5)
    # marigolds along the top of the wall
    rng = np.random.default_rng(5)
    for i in range(9):
        a, b = 800 + i * 108, 908 + i * 108
        c = curve((a, 312), ((a + b) / 2, 392), (b, 312), 27)
        for j, (gx, gy) in enumerate(c):
            r = rng.uniform(5.2, 6.6)
            q = egg(x, y, gx, gy, r, r)
            mid.put(q, (lin("#f09a1c") if (i + j) % 7 else lin("#d8432a")) * (1.05 - .05 * (x - gx) - .05 * (y - gy) + .2 * torch.sin(torch.atan2(y - gy, x - gx) * 7))[..., None].clamp(min=.2), 1)
    light_rays(mid, .05)
    front = stage()
    corner(front, ("tl", "br"), 7, 12)
    return far, mid, front


def chariot(s, x, y, k, a="#c8261e", b="#f0b224", seed=0):
    """One of the great raths: wheels, a red and coloured cloth tower, a pot and a flag."""
    q = Sheet(-130 * k, -430 * k, 130 * k, 12 * k)
    X, Y = q.x / k, q.y / k
    for i in range(5):                                                                            # the wheels
        cx = -84 + i * 42
        r = torch.sqrt((X - cx) ** 2 + (Y + 27) ** 2)
        an = torch.atan2(Y + 27, X - cx)
        q.put((r - 27) * k, lin("#5a2f1a"), 1.2)
        q.put((r - 23.5) * k, lin("#d8432a"), 1)
        q.put((r - 20) * k, lin("#3a1e12"), 1)
        q.put(torch.maximum(r - 20.5, (torch.sin(an * 6).abs() * r / 6 - 1.4)) * k, lin("#f0c65a"), 1)
        q.put((r - 6) * k, lin("#d8a03a"), 1)
    for yy, h, w, c in ((-62, 10, 106, "#8b4a26"), (-74, 12, 100, "#f0c65a"), (-88, 14, 96, "#1e5a50"), (-100, 10, 92, "#d8432a")):
        d = torch.maximum(X.abs() - w, (Y - yy).abs() - h / 2 - 1)
        q.put(d * k, lin(c) * (1.12 - .0016 * (X + w))[..., None], 1)
        q.over(step(.9, .4, (torch.sin(X * .32)).abs() * 2) * ((Y - yy).abs() < 2) * .9, lin("#f8eed2"))
    d = torch.maximum(X.abs() - 62, torch.maximum(-176 - Y, Y + 104))                              # the open room
    q.put(d * k, lin("#2a120c"), 1)
    q.rgb = q.rgb + lin("#f0902c") * (.45 * g2(X, Y, 0, -126, 40, 34) * (d < 0))[..., None]
    for px in (-88, -60, 60, 88):
        q.put(torch.maximum((X - px).abs() - 5, torch.maximum(-180 - Y, Y + 104)) * k, LAY(step(-.2, .2, torch.sin(Y * .5)), lin("#f0c65a"), lin("#d8432a").expand(q.h, q.w, 3)) * (1.1 - .03 * (X - px))[..., None], 1)
    t = ((Y + 372) / 196).clamp(0, 1)                                                              # the tower of cloth
    half = 20 + 88 * t ** .9 + 6 * torch.sin(t * 9).abs() * t
    d = torch.maximum(X.abs() - half, torch.maximum(-372 - Y, Y + 172))
    st = torch.sin(X / half * 3.14159 * 4.5)
    c = LAY(step(-.15, .15, st), lin(a), lin(b).expand(q.h, q.w, 3)) * (1.14 - .30 * step(-1, 1, X / half) + .10 * st.abs())[..., None]
    band = torch.cos(t * 3.14159 * 5)
    c = LAY(step(.86, .95, band), lin("#f8eed2"), c)
    c = LAY(step(.93, .99, band), lin("#1e5a50"), c)
    q.put(d * k, c, 1.2)
    w = 112
    sc = (X % 16) - 8
    q.put(torch.maximum(torch.maximum(egg(sc, Y, 0, -178, 8.5, 15), X.abs() - w), -Y - 190) * k, lin(b) * (1.1 - .02 * sc)[..., None], 1)
    q.put(torch.maximum(X.abs() - w, (Y + 184).abs() - 6) * k, lin(a), 1)
    for yy, rx, ry, cc in ((-376, 24, 7, "#1e5a50"), (-388, 13, 10, "#e8b23a"), (-402, 7, 7, "#e8b23a")):
        q.put(egg(X, Y, 0, yy, rx, ry) * k, lin(cc) * (1.1 - .02 * X)[..., None], 1)
    q.put(torch.maximum(X.abs() - 1.3, torch.maximum(-430 - Y, Y + 400)) * k, lin("#5a2f1a"), 1)
    q.put(torch.maximum(-X, torch.maximum(X - 44 + (Y + 418).abs() * 2, (Y + 417 + 2 * torch.sin(X * .2)).abs() - 10)) * k, lin(a), 1)
    stamp(s, q, x, y)


def crowd(s, n, xs, y, h, seed, spread=30, blur_=0.):
    """People seen from behind and from the side, far away: heads, shoulders, clothes, some with their hands up."""
    rng = np.random.default_rng(seed)
    cloth_ = ["#d8432a", "#f0b224", "#f4ead2", "#2f8a7a", "#c42a5c", "#3f68a8", "#e9dcc0", "#e07a2a", "#7a2f4a", "#f4ead2"]
    L = sorted([(y + rng.uniform(0, spread), rng.uniform(*xs)) for _ in range(n)])
    for by, bx in L:
        k = h * rng.uniform(.88, 1.1) * (1 + (by - y) / 400) / 100
        q = Sheet(-46 * k, -150 * k, 46 * k, 4)
        X, Y = q.x / k, q.y / k
        c = cloth_[rng.integers(len(cloth_))]
        skin = ["#8c5330", "#a9683f", "#74432a"][rng.integers(3)]
        sway = rng.uniform(-3, 3)
        for sx in (-1, 1):
            q.put(near(X * sx, Y, [(6, -16), (6.5, -3)], [4.2, 3.4])[0] * k, lin(skin) * .85, 1)
        d = join(both(X.abs() - 16 - .05 * (Y + 70), both(-76 - Y, Y + 11), 6), egg(X, Y, 0, -68, 20, 13), 6)
        if rng.random() < .42:
            for sx in (-1, 1):
                a = near(X * sx, Y, [(15, -68), (25, -90), (21, -122)], [5.4, 4.6, 3.8])[0]
                q.put(a * k, lin(skin) * (1.1 - .012 * X)[..., None], 1)
        q.put(d * k, lin(c) * (1.16 - .016 * X + .10 * torch.sin(X * .7 + Y * .04))[..., None].clamp(min=.1), 1)
        q.put(torch.maximum((X + .3 * Y + 22 + sway).abs() - 3.2, d + .5) * k, lin("#f4ead2" if c != "#f4ead2" else "#c8261e"), 1, .8)
        q.put(near(X, Y, [(0, -80), (0, -72)], [5, 6])[0] * k, lin(skin) * .8, 1)
        q.put(egg(X, Y, sway * .3, -94, 12, 14) * k, lin(skin) * (1.1 - .02 * X)[..., None], 1)
        if rng.random() < .25:
            q.put(both(egg(X, Y, 0, -99, 15, 12), Y + 96) * k, lin(["#d8432a", "#f0b224", "#f4ead2"][rng.integers(3)]) * (1.1 - .02 * X)[..., None], 1)
        else:
            q.put(both(egg(X, Y, sway * .3, -97, 13.4, 14), Y + 92 - sway) * k, lin("#1f1410") * (1.3 - .04 * X)[..., None], 1)
        stamp(s, q, bx, by)


def rathyatra():
    far = stage()
    sky(far, "#74aed8", "#bfdde6", "#fce6bb", 560, .8, 41)
    glow(far, 860, 300, 420, [1., .82, .46], .34)
    deula(far, 850, 590, 200, 380, "#e6d6ba", 6)
    deula(far, 1010, 590, 120, 220, "#e0cfb2", 7, False)
    deula(far, 700, 590, 120, 210, "#e0cfb2", 8, False)
    leaves(far, [(q, 560, 80, 54) for q in list(range(-20, 560, 80)) + list(range(1160, 1760, 80))], 190, 12, 4, "#4f734a", "#b0c682", 3)
    far.over(.30 * torch.ones_like(far.a), lin("#fbe8c6"))
    soften(far, 1.1)
    mid = stage()
    x, y = mid.x, mid.y
    ground(mid, 610, "#dcc09a", "#c29468", 9, .07)
    # houses on both sides of the great road, smaller towards the temple
    for sx in (-1, 1):
        for i, (cx, w, top, base, c) in enumerate(((430, 130, 410, 640, "#e8b98a"), (290, 190, 350, 668, "#dfe0c8"), (70, 290, 250, 706, "#eab766"))):
            X = (x - 853.5) * sx + 853.5
            d = torch.maximum((X - cx).abs() - w / 2, torch.maximum(top - y, y - base))
            mid.put(d, lin(c) * (1.08 - .14 * (sx > 0) + .06 * noise(x, y, .02, i))[..., None], 1)
            mid.put(torch.maximum((X - cx).abs() - w / 2 - 7, (y - top).abs() - 8), lin("#a8482c"), 1)
            nw = 2 if w < 200 else 3
            for r in range(2):
                for j in range(nw):
                    wx, wy = cx - w / 2 + (j + .5) * w / nw, top + 50 + r * (base - top) * .42
                    e = torch.maximum((X - wx).abs() - w * .085, torch.maximum(wy - 24 - y, y - wy - 26))
                    mid.put(e - 4, lin("#f6ead0"), 1)
                    mid.put(e, lin("#2f6b62") if (i + j) % 2 else lin("#8b3a26"), 1)
                    mid.dim(.6 * torch.exp(-((X - wx) / 1.2) ** 2) * (e < 0), [.3, .3, .3])
            mid.dim(.3 * step(base - 70, base, y) * (d < 0), [.6, .48, .46])
    crowd(mid, 90, (0, 1707), 628, 46, 3, 14)
    chariot(mid, 560, 690, .80, "#1e6a4a", "#d8432a", 1)
    chariot(mid, 1150, 690, .80, "#1c1c24", "#d8432a", 2)
    chariot(mid, 853, 712, 1.02, "#c8261e", "#f0b224", 3)
    for a in (-1, 1):                                                                              # the ropes
        for o in (0, 22):
            r, _, _ = near(x, y, curve((853 + a * 40, 690), (853 + a * (150 + o), 742), (853 + a * (420 + o * 3), 748), 16), [2.4] * 16)
            mid.put(r, lin("#b98f5a") * (1 + .3 * torch.sin((x + y) * 1.1))[..., None], 1)
    crowd(mid, 46, (-10, 640), 694, 74, 5, 40)
    crowd(mid, 46, (1070, 1720), 694, 74, 6, 40)
    crowd(mid, 9, (640, 1070), 704, 66, 9, 16)
    mid.over(.10 * step(790, 640, y), lin("#fbe6c4"))
    ground_y = 770
    rng = np.random.default_rng(8)
    n = 520                                                                                       # petals on the road
    d = rng.uniform(0, 1, n)
    brush(mid, rng.uniform(0, 1707, n), 772 + d * 180, rng.uniform(0, 3.1, n), 5 + 8 * d, 1.6 + 1.8 * d, np.array([npc(c) for c in rng.choice(["#f09a1c", "#d8432a", "#f4d06a", "#e5719a"], n)]), prof=2, alpha=.9)
    light_rays(mid, .06)
    front = stage()
    x, y = front.x, front.y
    for i in range(5):                                                                            # marigold strings over the road
        a, b = -40 + i * 360, 320 + i * 360
        c = curve((a, -14), ((a + b) / 2, 150), (b, -14), 40)
        for j, (gx, gy) in enumerate(c):
            r = rng.uniform(9, 11.5)
            q = Sheet(-15, -15, 15, 15)
            an = torch.atan2(q.y, q.x)
            e = egg(q.x, q.y, 0, 0, r, r) + .9 * torch.sin(an * 9)
            q.put(e, (lin("#f29a14") if (j // 4) % 3 else lin("#d8432a")) * (1.05 - .035 * q.x - .035 * q.y + .22 * torch.sin(an * 9 + torch.sqrt(q.x ** 2 + q.y ** 2) * .9))[..., None].clamp(min=.15), 1)
            stamp(front, q, gx, gy)
    soften(front, 1.6)
    return far, mid, front


ALL = {"aangan": aangan, "ghar_raat": ghar_raat, "khet": khet, "talaab": talaab, "mandir": mandir, "rathyatra": rathyatra}

if __name__ == "__main__":
    p.P = 1.5
    os.makedirs(OUT, exist_ok=True)
    for n in sys.argv[1:] or ALL:
        far, mid, front = ALL[n]()
        for tail, s in (("", far), ("_mid", mid), ("_front", front)):
            im = s.image()
            if not tail:
                im = im.convert("RGB")
            im.save(os.path.join(OUT, n + tail + ".webp"), quality=90, method=4, alpha_quality=92)
        print(n, [os.path.getsize(os.path.join(OUT, n + t + ".webp")) // 1024 for t in ("", "_mid", "_front")], "KB")
