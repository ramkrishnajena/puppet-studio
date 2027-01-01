#!/usr/bin/env python3
"""Makes the detailed 3D people: web/models/sheikh-badar.glb, bablu.glb and noor.glb.

Run:  .venv/Scripts/python tools/make_real3d.py [name ...]
They are sculpted here from formulas (see tools/sculpt.py), so they are original and free to use. Each has the same skeleton names as the
other built-in characters, and a face that can blink, talk, smile, frown and move its brows.
"""
import math
import os
import sys

import torch

from sculpt import (T, axis, ball, both, box, cut, egg, even, field, join, length, mesh, noise, orb, path, ring, rings, shade, step, stick, sweep, tube, write)

OUT = os.environ.get("OUT3D") or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "web", "models")
MORPHS = ["eyeBlinkLeft", "eyeBlinkRight", "jawOpen", "mouthSmile", "mouthFrown", "browInnerUp", "browDown"]
AD = (.50, -.866, 0)  # the way an arm points while it is sculpted
SH, EL, WR = .175, .275, .525  # shoulder side, elbow and wrist along the arm
SHY = 1.350


def along(s, t, dz=0.):
    return (s * (SH + AD[0] * t), SHY + AD[1] * t, -.005 + dz)


BONES = {"Hips": (None, (0, .92, 0)), "Spine": ("Hips", (0, 1.03, 0)), "Spine2": ("Spine", (0, 1.20, 0)), "Neck": ("Spine2", (0, 1.43, -.01)), "Head": ("Neck", (0, 1.495, 0)),
         "LeftShoulder": ("Spine2", (.06, 1.39, 0)), "LeftArm": ("LeftShoulder", along(1, 0)), "LeftForeArm": ("LeftArm", along(1, EL)), "LeftHand": ("LeftForeArm", along(1, WR)),
         "LeftUpLeg": ("Hips", (.092, .90, 0)), "LeftLeg": ("LeftUpLeg", (.095, .49, 0)), "LeftFoot": ("LeftLeg", (.095, .085, -.01))}
for _k, (_p, (_x, _y, _z)) in list(BONES.items()):
    if _k.startswith("Left"):
        BONES[_k.replace("Left", "Right")] = (_p.replace("Left", "Right"), (-_x, _y, _z))
NAMES = list(BONES)
IX = {n: i for i, n in enumerate(NAMES)}


# ---------- which bones move which point ----------
ARM = [.075, .115]  # how thick the sleeves are: points nearer than the first follow the arm fully


def weights(p, kind):
    """kind: body (trunk, sleeves, robe), legs (trousers), trunk (never follows an arm), head, or the name of one bone."""
    w = torch.zeros((len(p), len(NAMES)), device=p.device)
    if kind in IX:
        w[:, IX[kind]] = 1
        return w
    y, x = p[:, 1], p[:, 0]
    a = [step(.93, 1.05, y), step(1.06, 1.24, y), step(1.40, 1.47, y), step(1.46, 1.52, y)]
    chain = ["Hips", "Spine", "Spine2", "Neck", "Head"]
    if kind == "neck":
        a[2], a[3] = step(1.37, 1.45, y), step(1.44, 1.53, y)
    if kind == "scarf":  # hangs from the head and lies on the shoulders
        a[2], a[3] = step(1.28, 1.42, y), step(1.36, 1.54, y)
    left = torch.ones_like(y)
    for i in range(4, 0, -1):
        k = a[i - 1] * left
        w[:, IX[chain[i]]] = k
        left = left - k
    w[:, IX["Hips"]] = left
    hipw = left.clone()
    # legs: a robe shares them softly from side to side, trousers do not
    soft = .012 if kind == "legs" else .10
    down = (1 - step(.74, .98, y)) * hipw
    knee = 1 - step(.43, .55, y)
    foot = (1 - step(.07, .12, y)) if kind == "legs" else torch.zeros_like(y)
    for s, n in ((1, "Left"), (-1, "Right")):
        side = step(-soft, soft, x * s) * down
        w[:, IX[n + "UpLeg"]] = side * (1 - knee)
        w[:, IX[n + "Leg"]] = side * knee * (1 - foot)
        w[:, IX[n + "Foot"]] = side * knee * foot
    w[:, IX["Hips"]] = hipw - down
    if kind in ("body", "neck"):
        for s, n in ((1, "Left"), (-1, "Right")):
            q = p - T(along(s, 0))
            t = q[:, 0] * s * AD[0] + q[:, 1] * AD[1]
            perp = length(q - t[:, None] * T((s * AD[0], AD[1], 0)))
            k = step(-.07, .09, t) * (1 - step(ARM[0], ARM[1], perp - .12 * t.clamp(0, 9))) * step(.09, .18, x * s + .25 * t.clamp(0, 9))
            w *= (1 - k)[:, None]
            e, h = step(EL - .045, EL + .045, t), step(WR - .02, WR + .03, t)
            w[:, IX[n + "Arm"]] += k * (1 - e)
            w[:, IX[n + "ForeArm"]] += k * e * (1 - h)
            w[:, IX[n + "Hand"]] += k * h
    return w.clamp(min=0)


# ---------- the head, in its own space: eyes at height 0, +z to the front, about life size ----------
class Head:
    def __init__(self, c):
        self.c = c
        self.s = c.get("head", 1.36)
        self.at = (0, 1.495 + .103 * self.s, .012)
        self.ex, self.ez, self.er = .0325, c.get("ez", .0705), .0152
        self.ey = 0.
        self.my, self.mw = -.0655, .0245 * c.get("mouth", 1)
        self.open = c.get("lids", .0092)

    def q(self, p):
        return (p - T(self.at)) / self.s

    def skull(self, q):
        c = self.c
        w, j = c.get("wide", 1), c.get("jaw", 1)
        d = egg(q, (0, .045, -.014), (.076 * w, .089, .096))
        d = join(d, egg(q, (0, -.03, .022), (.060 * w, .084, .064)), .03)
        m = torch.stack([q[:, 0].abs(), q[:, 1], q[:, 2]], -1)
        d = join(d, ball(m, (.043 * j, -.060, .012), .021 * j), .05)
        d = join(d, egg(q, (0, -.101, .056), (.025 * j, .0165, .0180)), .035)
        d = join(d, ball(m, (.044 * w, -.024, .051), .0195 + .005 * c.get("cheek", 0)), .03)
        if c.get("chin2"):
            d = join(d, egg(q, (0, -.108, .02), (.05, .024, .045)), .03)
        return d, m

    def face(self, q, lids=True):
        c = self.c
        d, m = self.skull(q)
        brow = c.get("brow", 1)
        d = join(d, stick(m, (.012, .0245, .082), (.046, .0245, .066), .0075 * brow, .006 * brow), .02)
        # eye sockets, then the lids around each eyeball
        d = cut(d, egg(m, (self.ex, -.001, .088), (.021, .0155, .0185)), .014)
        # nose
        n, nw = c.get("nose", 1), c.get("nosew", 1)
        hook = c.get("hook", 0)
        nose = path(q, [(0, .014, .080), (0, -.008, .0885 + hook), (0, -.030, .0985 * (.5 + .5 * n))], [.0062, .0070, .0088 * nw], .006)
        nose = join(nose, ball(q, (0, -.0335, .1005 * (.45 + .55 * n)), .0108 * nw), .008)
        nose = join(nose, egg(m, (.0115 * nw, -.0365, .089), (.0078, .0066, .0095)), .006)
        d = join(d, nose, .012)
        d = cut(d, egg(m, (.0062 * nw, -.0435, .0945), (.0036, .0035, .0052)), .003)
        # mouth: a soft mound, then the two lips
        z = self.lipz(m)
        d = join(d, egg(q, (0, self.my, .066), (.032, .024, .0195)), .02)
        up, lo = c.get("lip", 1) * .0044, c.get("lip", 1) * .0054
        W = self.mw
        curve = lambda t: (t, 0)
        d = join(d, path(m, [(0, self.my + .0036, .0845), (.007, self.my + .0052, .0838), (W * .75, self.my + .0018, .0765), (W * 1.02, self.my - .0002, .0685)], [up, up, up * .6, up * .25], .004), .006)
        d = join(d, path(m, [(0, self.my - .0058, .0830), (W * .5, self.my - .0052, .0795), (W * .98, self.my - .0008, .0690)], [lo, lo * .9, lo * .3], .004), .006)
        d = cut(d, stick(q, (0, self.my - .0165, .0865), (0, self.my - .0165, .0870), .0035), .010)
        if c.get("fold"):  # the line from nose to mouth
            d = cut(d, path(m, [(.018, -.040, .083), (.029, -.056, .075), (.033, -.070, .066)], [.0016, .0018, .001]), .010 * c["fold"])
        # ears
        ear = egg(m, (.077 * c.get("wide", 1), -.006, -.010), (.0085, .0285, .0175))
        ear = cut(ear, egg(m, (.0855 * c.get("wide", 1), -.003, -.007), (.0055, .0185, .0100)), .005)
        ear = join(ear, ball(m, (.074 * c.get("wide", 1), -.031, -.004), .0065), .008)
        d = join(d, ear, .006)
        # neck
        nk = c.get("neck", .047)
        d = join(d, stick(q, (0, -.075, -.018), (0, -.21, -.024), nk, nk * 1.08), .025)
        if lids:
            e = m - T((self.ex, self.ey, self.ez))
            r = length(e)
            bag = ball(e, (0, 0, 0), self.er + .0026)
            bag = join(bag, egg(e, (0, .0058, -.002), (.0190, .0120, .0165)), .004)
            d = join(d, bag, .008)
            hole = self.almond(e)
            d = cut(d, torch.maximum(hole, -(e[:, 2])), .0012)
            d = cut(d, ball(e, (0, 0, 0), self.er + .0004))
        slit = egg(q, (0, self.my, .060), (self.mw, .0026, .040))
        return cut(d, torch.maximum(slit, .046 - q[:, 2]), .001)

    def lipz(self, m):
        return .0845

    def almond(self, e):
        """The opening between the lids: a distance in the plane of the face."""
        x, y = e[:, 0], e[:, 1]
        W = .0148
        u = (x / W).clamp(-1, 1)
        tilt = self.c.get("tilt", .05) * x
        top = self.open * (1 - u.abs() ** 2.3)
        bot = -self.open * .78 * (1 - u.abs() ** 2.6)
        return torch.maximum(torch.maximum(y - tilt - top, bot - (y - tilt)), x.abs() - W) * .8

    # how each face shape moves a point. Hair, brows and beard use the same rules, so they stay on the skin
    def moves(self, q, split=True, closed=False):
        x, y, z = q.unbind(-1)
        ax, sx = x.abs(), torch.sign(x)
        O = torch.zeros_like(x)
        st = lambda a, b, c: torch.stack([a, b, c], -1)
        g = lambda cx, cy, cz, r: torch.exp(-((ax - cx) ** 2 + (y - cy) ** 2 + ((z - cz) * .7) ** 2) / (2 * r * r))
        out = {}
        for n, s in (("eyeBlinkLeft", 1), ("eyeBlinkRight", -1)):
            e = q * T((s, 1, 1)) - T((self.ex, self.ey, self.ez))
            r = length(e)
            near = (1 - step(self.er + .0065, self.er + .0135, r)) * (e[:, 2] > -.004)
            u = (e[:, 0] / .0148).clamp(-1, 1)
            te = torch.asin((self.open * (1 - u.abs() ** 2.3) / self.er).clamp(0, .95))
            el = torch.atan2(e[:, 1] - self.c.get("tilt", .05) * e[:, 0], e[:, 2].clamp(min=.001))
            top = el > -.02
            goal = -.45 * te
            f = (1 - step(0., .75, el - te)) * top
            turn_ = (goal - te) * f
            f2 = (1 - step(0., .5, -el - te * .78)) * (~top)
            turn_ = turn_ + (te * .78 - .47 * te) * f2
            turn_ = turn_ * near
            c, si = torch.cos(turn_), torch.sin(turn_)
            dy, dz = e[:, 1] * c + e[:, 2] * si - e[:, 1], e[:, 2] * c - e[:, 1] * si - e[:, 2]
            out[n] = st(O, dy, dz + .0006 * f * near)
        # the jaw turns around the ears. Between the corners of the mouth the skin parts at the lips
        inside = (ax < self.mw * 1.02) & (z > .040)
        low = 1 - step(self.my - .034, self.my + .012, y)
        if split:
            lip = (y < self.my).float()
            corner = (1 - (ax / (self.mw * 1.05)).clamp(0, 1) ** 2.2)
            lipw = lip * (.25 + .75 * corner)
            k = step(0, .012, (y - self.my).abs())
            low = torch.where(inside, torch.where(lip > 0, lipw * (1 - k) + k * torch.maximum(low, lipw * .9), O), low * (1 - .35 * torch.exp(-((ax - self.mw) ** 2 + (y - self.my) ** 2) / .00018)))
        jaw = low * step(-.03, .045, z) * step(-.165, -.118, y)
        th = .30
        out["jawOpen"] = st(-x * .10 * jaw, -(z + .01) * th * jaw, (y - .0) * th * .55 * jaw)
        if split:
            upl = torch.where(inside & (y >= self.my), (1 - step(0, .014, y - self.my)) * (1 - (ax / self.mw).clamp(0, 1) ** 2), O)
            out["jawOpen"] = out["jawOpen"] + st(O, upl * .0026, O)
        cor, che = g(self.mw, self.my, .070, .0125), g(.040, -.028, .062, .018)
        out["mouthSmile"] = st(sx * .0085 * cor + sx * .002 * che, .0095 * cor + .0055 * che, -.0045 * cor + .003 * che)
        mid = torch.exp(-(ax ** 2 + (y - self.my) ** 2) / (2 * .011 ** 2)) * (z > .04)
        out["mouthSmile"] = out["mouthSmile"] + st(O, -.0015 * mid, -.0012 * mid)
        out["mouthFrown"] = st(sx * .001 * cor, -.0085 * cor + .002 * mid, -.001 * cor)
        br = torch.exp(-((y - .028) / .0135) ** 2) * (1 - step(.055, .075, ax)) * step(.02, .05, z)
        out["browInnerUp"] = st(O, br * (.0065 + .0045 * torch.exp(-(ax / .018) ** 2)), O)
        out["browDown"] = st(-sx * .0022 * br, -br * (.0035 + .0040 * torch.exp(-((ax - .012) / .014) ** 2)), .0012 * br)
        return {k: v * self.s for k, v in out.items()}


def done(sdf, p, n, tri, mat, kind, occ, **k):
    c = shade(occ, p, n, k.get("reach", .05), k.get("power", .8))[:, None].repeat(1, 3)
    if "paint" in k:
        c = c * k["paint"](p, n)
    o = {"p": p, "n": n, "tri": tri, "mat": mat, "c": c, "w": weights(p, kind)}
    return o


def person(c):
    ARM[:] = c.get("arm", (.075, .115))
    H = Head(c)
    parts = []
    skin_rgb = T([1., 1., 1.])

    headsdf = lambda p: H.face(H.q(p)) * H.s
    plain = lambda p: H.face(H.q(p), False) * H.s
    cloth = {n: f for n, f in c["cloth"](H).items()}
    solid = [f["sdf"] for f in cloth.values()] + [plain]
    occ = lambda p: torch.stack([f(p) for f in solid]).min(0).values

    def face_mesh(sdf, mat, axes, split=True, paint=None, shut=False, reach=.03, kind="neck", power=.7):
        p, n, t = mesh(sdf, axes)
        q = H.q(p)
        mv = H.moves(q, split)
        if shut:  # the mouth is sculpted a little open, so the lips are two skins. Now it is closed
            x, y, z = q.unbind(-1)
            k = torch.exp(-((y - H.my) / .0042) ** 2) * (1 - step(H.mw * .9, H.mw * 1.15, x.abs())) * step(.05, .062, z)
            p = p + torch.stack([x * 0, -(y - H.my) * .93 * k, x * 0], -1) * H.s
        o = done(sdf, p, n, t, mat, kind, occ, reach=reach, power=power, **({"paint": paint} if paint else {}))
        o["m"] = mv
        if shut:
            x, y, z = q.unbind(-1)
            deep = (z < .0745 - .30 * x.abs()) & ((y - H.my).abs() < .010) & (x.abs() < H.mw) & (z > .03)
            k = deep[t].sum(-1) >= 2
            parts.append({**o, "tri": t[k], "mat": "mouth"})
            o["tri"] = t[~k]
        parts.append(o)
        return o

    def world(ax, k):
        return ax * H.s + H.at[k]
    fine = c.get("fine", 1)
    X = axis((-.10, -.052, .0055 * fine), (.052, .0021 * fine), (.10, .0055 * fine))
    Y = axis((-.19, -.085, .006 * fine), (-.071, .0023 * fine), (-.060, .0009), (-.048, .0018), (-.022, .0024 * fine), (.022, .0015), (.035, .0026 * fine), (.145, .0075 * fine))
    Z = axis((-.118, .03, .0075 * fine), (.052, .003 * fine), (.134, .0019 * fine))
    AX = [world(a, k) for k, a in enumerate((X, Y, Z))]

    base = T(c["skin_lin"])

    def skin_paint(p, n):
        q = H.q(p)
        x, y, z = q.unbind(-1)
        ax = x.abs()
        m = torch.stack([ax, y, z], -1)
        col = torch.ones((len(p), 3), device=p.device)
        def mixin(k, rgb):
            return col * (1 - k[:, None]) + col * T(rgb) * k[:, None]
        g = lambda a, b, r: torch.exp(-((ax - a) ** 2 + (y - b) ** 2) / (2 * r * r)) * (z > .02)
        col = mixin(g(.040, -.030, .014) * .55, [1.02, .74, .70])  # cheeks
        col = mixin(torch.exp(-(ax ** 2 + (y + .034) ** 2) / (2 * .011 ** 2)) * (z > .07) * .45, [1., .76, .70])  # nose
        col = mixin(g(.034, -.014, .007) * .35, [.80, .70, .76])  # under the eyes
        W = H.mw
        top = H.my + .0088 - .0016 * torch.exp(-(ax / .003) ** 2) - .0078 * (ax / W).clamp(0, 1) ** 2
        bot = H.my - .0112 + .0100 * (ax / W).clamp(0, 1) ** 2
        lip = step(-.0012, .0012, top - y) * step(-.0012, .0012, y - bot) * (ax < W * 1.05) * (z > .055)
        col = mixin(lip, c.get("lips", [.86, .52, .50]))
        if c.get("stubble"):
            b = step(-.035, -.055, y) * step(-.01, .02, z) + 0
            b = b * (1 - lip) * (.8 + .2 * noise(p, 900))
            col = mixin(b.clamp(0, 1) * c["stubble"], [.58, .60, .66])
        deep = (z < .0745 - .30 * ax) & ((y - H.my).abs() < .0034) & (ax < W) & (z > .03)
        col[deep] = T([.16, .05, .06])
        e = m - T((H.ex, 0, H.ez))
        near = (length(e) < H.er + .0024)
        col = mixin(near.float() * .5, [.72, .52, .50])
        line = (length(e) < H.er + .0042) & (e[:, 1] > 0) & (H.almond(e).abs() < .0013)
        if c.get("liner"):
            col = mixin(line.float() * c["liner"], [.12, .09, .10])
        return col * (.97 + .03 * noise(p, 160)[:, None])

    face_mesh(headsdf, "skin", AX, True, skin_paint, True)

    # eyes, lashes, teeth and tongue
    e3 = lambda s, d=(0, 0, 0): tuple(H.at[i] + H.s * v for i, v in enumerate((s * H.ex + d[0], d[1], H.ez + d[2])))
    iris, rim = T(c["iris"]), T([v * .35 for v in c["iris"]])
    for s in (1, -1):
        p, n, t = orb(e3(s), H.er * H.s)
        look = T((-s * .045, -.01, 1.))
        look = look / length(look)
        a = torch.acos((n * look).sum(-1).clamp(-1, 1))
        ang = torch.atan2(n[:, 1], n[:, 0])
        col = T([.93, .91, .89]).repeat(len(p), 1)
        col = torch.where((a < .56)[:, None], rim, col)
        ray = .82 + .25 * torch.sin(ang * 23 + 3 * torch.sin(ang * 7))
        col = torch.where((a < .505)[:, None], iris * ray[:, None] * (.75 + 1.1 * (a / .505) ** 2)[:, None] * (1.15 - .5 * n[:, 1:2] * 2), col)
        col = torch.where((a < .235)[:, None], T([.012, .01, .012]), col)
        shade_ = 1 - .55 * step(.10, .62, n[:, 1]) - .18 * step(.45, .95, n[:, 0].abs())
        col = col * shade_[:, None]
        parts.append({"p": p, "n": n, "tri": t, "mat": "eye", "c": col, "w": weights(p, "Head")})
        # the glint that makes an eye look alive
        up = T((.20 if s > 0 else .20, .30, 1.))
        up = up / length(up)
        gp, gn, gt = orb((0, 0, 0), .0021 * H.s, 14, 10)
        gp = gp * T((1, 1, .35)) + T(e3(s)) + up * (H.er * H.s + .0001)
        zc = T(e3(s))
        m0 = {k: torch.zeros_like(gp) for k in MORPHS}
        m0["eyeBlinkLeft" if s > 0 else "eyeBlinkRight"] = (zc - gp) * .6
        parts.append({"p": gp, "n": gn, "tri": gt, "mat": "glint", "w": weights(gp, "Head"), "m": m0})
        # upper lashes along the edge of the lid
        W, pts, rad = .0148, [], []
        for i in range(25):
            u = -1 + i / 12
            y = H.open * (1 - abs(u) ** 2.3) + c.get("tilt", .05) * u * W
            r = H.er + .0019
            z = math.sqrt(max(1e-8, r * r - (u * W) ** 2 - y * y))
            pts.append(e3(s, (s * u * W, y + .0002, z)))
            rad.append(H.s * c.get("lash", .0008) * (.35 + .65 * (1 - abs(u) ** 3)) * (1.25 if u > .2 else 1))
        p, n, t = sweep(pts, rad, 6)
        mv = H.moves(H.q(p), True)
        parts.append({"p": p, "n": n, "tri": t, "mat": "lash", "w": weights(p, "Head"), "m": mv})
    p, n, t = orb((0, 0, 0), 1., 24, 18)
    p = (p * T((.027, .034, .026)) + T((0, H.my - .010, .036))) * H.s + T(H.at)
    parts.append({"p": p, "n": -n, "tri": t[:, [0, 2, 1]], "mat": "mouth", "w": weights(p, "Head")})
    th = lambda p: torch.maximum(torch.maximum(egg(H.q(p), (0, H.my, .053), (.0215, .03, .0250)), (H.q(p)[:, 1] - H.my - .0050).abs() - .0042), .05 - H.q(p)[:, 2]) * H.s
    lo, hi = [H.at[0] - .024 * H.s, H.at[1] + (H.my - .004) * H.s, H.at[2] + .045 * H.s], [H.at[0] + .024 * H.s, H.at[1] + (H.my + .014) * H.s, H.at[2] + .083 * H.s]
    p, n, t = mesh(th, even(lo, hi, .0016))
    qx = H.q(p)[:, 0]
    gap = .78 + .22 * step(0, .0005, ((qx + .0035) % .007 - .0035).abs())
    parts.append({"p": p, "n": n, "tri": t, "mat": "teeth", "c": gap[:, None].repeat(1, 3), "w": weights(p, "Head")})
    tg = lambda p: egg(H.q(p), (0, H.my - .0060, .052), (.0155, .0042, .022)) * H.s
    lo, hi = [H.at[0] - .018 * H.s, H.at[1] + (H.my - .012) * H.s, H.at[2] + .027 * H.s], [H.at[0] + .018 * H.s, H.at[1] + H.my * H.s, H.at[2] + .077 * H.s]
    p, n, t = mesh(tg, even(lo, hi, .003))
    mv = {k: torch.zeros_like(p) for k in MORPHS}
    mv["jawOpen"] = torch.stack([p[:, 0] * 0, torch.full_like(p[:, 0], -.017), p[:, 0] * 0], -1) * H.s
    parts.append({"p": p, "n": n, "tri": t, "mat": "tongue", "w": weights(p, "Head"), "m": mv})

    # brows
    def brows(p):
        q = H.q(p)
        m = torch.stack([q[:, 0].abs(), q[:, 1], q[:, 2]], -1)
        b = c["brows"]
        d = path(m, [(.0120, .0258 + b.get("in", 0), .0900), (.0240, .0290 + b.get("mid", 0), .0865), (.0370, .0282 + b.get("mid", 0), .0785), (.0490, .0215, .0650)], [.0030 * b["r"], .0040 * b["r"], .0032 * b["r"], .0012 * b["r"]], .004)
        skin = H.face(q, False)
        d = torch.maximum(d, skin - .0024 * b["r"])
        return (d - .0006 * torch.sin(m[:, 0] * 2600 + m[:, 1] * 1700)) * H.s
    bx = [world(axis((-.055, .055, .0017)), 0), world(axis((.012, .042, .0014)), 1), world(axis((.058, .100, .0017)), 2)]
    face_mesh(brows, "brow", bx, True, None, False, .01, "Head", .4)

    for name, f in c["hair"](H).items():
        w = f["box"]
        bx = [world(axis((w[0][k], w[1][k], w[2][k] if isinstance(w[2], tuple) else w[2])), k) for k in range(3)]
        face_mesh(lambda p, g=f["sdf"]: g(H.q(p)) * H.s, f["mat"], bx, f.get("split", True), None, False, f.get("reach", .02), f.get("kind", "Head"), f.get("power", 1.))

    # hands
    for s, side in ((1, "Left"), (-1, "Right")):
        o = T(along(s, WR))
        ax = T((s * AD[0], AD[1], 0))        # along the arm
        fr = T((0, 0, 1.))                   # to the front: the thumb side
        ou = torch.linalg.cross(fr, ax) * s  # the back of the hand
        R = torch.stack([ax, fr, ou], 0)

        def hand(p, R=R, o=o, s=s):
            q = (p - o) @ R.T / c.get("hand", 1.12)
            d = stick(q, (-.10, 0, 0), (.0, 0, 0), .0245, .0205)
            palm = box(q, (.047, .002, 0), (.040, .036, .0125), .012)
            d = join(d, palm, .03)
            d = join(d, egg(q, (.030, .027, -.006), (.028, .016, .014)), .015)
            for i, (z, l) in enumerate(((.029, .068), (.0095, .077), (-.0105, .071), (-.029, .055))):
                r = .0088 - .0006 * (i == 3)
                curl = .10 + .07 * i
                a, b = (.083 - .004 * abs(i - 1.3), z, -.001), (.083 + l * .45, z * 1.05, -.004 - l * curl * .5)
                e = (.083 + l * .92, z * 1.03, -.010 - l * (curl * 1.9))
                d = join(d, path(q, [a, b, e], [r * 1.04, r, r * .86], .004), .006)
            d = join(d, path(q, [(.022, .034, -.006), (.052, .056, -.014), (.078, .062, -.020)], [.0125, .0102, .0088], .006), .012)
            return d * c.get("hand", 1.12)
        z = o.tolist()
        end = along(s, WR + .20)
        lo = [min(z[0], end[0]) - .06, end[1] - .05, -.085]
        hi = [max(z[0], end[0]) + .06, z[1] + .07, .09]
        p, n, t = mesh(hand, even(lo, hi, .0046 * fine))
        keep = ((p - o) @ ax) > -.055
        t = t[keep[t].all(-1)]
        def knuck(p, n, o=o, R=R):
            q = (p - o) @ R.T
            k = torch.exp(-((q[:, 0] - .150) / .010) ** 2) * .2 + torch.exp(-((q[:, 0] - .095) / .010) ** 2) * .2
            return torch.ones((len(p), 3), device=p.device) * (1 - k[:, None] * T([.0, .55, .6]))
        pp = done(hand, p, n, t, "skin", "body", hand, reach=.02, paint=knuck)
        parts.append(pp)

    # clothes
    for name, f in cloth.items():
        p, n, t = mesh(f["sdf"], f["axes"] if "axes" in f else even(f["lo"], f["hi"], f["res"] * fine))
        mine = [g["sdf"] for k, g in cloth.items() if k != name] + [plain]
        if "hide" in f:
            t = t[~f["hide"](p)[t].all(-1)]
        o = done(f["sdf"], p, n, t, f["mat"], f["kind"], occ, reach=f.get("reach", .07), **({"paint": f["paint"]} if "paint" in f else {}))
        if f.get("face"):
            o["m"] = H.moves(H.q(p), False)
        parts.append(o)
    for w in c.get("wires", lambda H: [])(H):
        p, n, t = sweep(w["pts"], w["r"], w.get("seg", 10), w.get("closed", False))
        parts.append({"p": p, "n": n, "tri": t, "mat": w["mat"], "w": weights(p, w["bone"])})
    for g in c.get("extra", lambda H: [])(H):
        p, n, t = mesh(g["sdf"], even(g["lo"], g["hi"], g["res"]))
        parts.append(done(g["sdf"], p, n, t, g["mat"], g["bone"], g["sdf"], reach=.02))
    write(os.path.join(OUT, c["file"] + ".glb"), c["name"], parts, {**MATS, **c["mats"]}, BONES, MORPHS, "tools/make_real3d.py")


MATS = {"eye": {"color": "#ffffff", "rough": .08, "coat": 1}, "glint": {"color": "#ffffff", "rough": .1, "glow": "#ffffff"}, "lash": {"color": "#120c0c", "rough": .6},
        "teeth": {"color": "#f3ead9", "rough": .25}, "tongue": {"color": "#b4525a", "rough": .4}, "mouth": {"color": "#6a2228", "rough": 1, "dull": 1, "glow": "#2c0b0e"}, "gold": {"color": "#e0a93e", "metal": 1, "rough": .24}}


# ---------- pieces the outfits share ----------
def sleeve(p, s, r0, r1, t1=WR - .015, fold=.004, r2=None):
    d = path(p, [along(s, -.03), along(s, .06), along(s, EL), along(s, t1)], [r0 * .9, r0, (r0 + r1) / 2 if r2 is None else r2, r1], .03)
    q = p - T(along(s, 0))
    t = q[:, 0] * s * AD[0] + q[:, 1] * AD[1]
    bend = torch.exp(-((t - EL) / .09) ** 2)
    wr = torch.sin(t * 150 + 5 * q[:, 2] * 12 + 2 * noise(p, 14)) * bend + .6 * torch.sin(t * 90 + 30 * q[:, 2]) * step(.35, .5, t)
    d = d - fold * wr * .55
    return torch.maximum(d, t - t1)


def shoe(p, s, L=.135, h=.075, w=.046, z=.045, y=.0):
    m = p * T((s, 1, 1))
    d = egg(m, (.100, .030, z), (w, h * .72, L))
    d = join(d, egg(m, (.096, .055, -.028), (w * .86, h * .9, .062)), .03)
    return torch.maximum(d, .002 - p[:, 1])


def drape(p, n, k, amp, y0=.0, y1=1.0, seed=0.):
    """Folds that run down a robe, deeper near the floor."""
    a = torch.atan2(p[:, 0], p[:, 2])
    w = 1 - step(y0, y1, p[:, 1])
    f = torch.sin(a * k + 1.6 * noise(p, 4, seed) + seed) + .5 * torch.sin(a * k * 1.9 + 2.3 * noise(p, 5, seed + 3))
    return amp * w * f


LO, HI = (-.66, 0, -.24), (.66, 1.52, .26)


# ---------- Sheikh Badar: stout and warm, silver beard, round gold glasses, white robe under an emerald cloak ----------
def badar():
    trunk = [(.035, .215, .165, -.005), (.30, .200, .160, .0), (.62, .205, .172, .010), (.88, .222, .190, .022), (1.02, .224, .198, .030), (1.16, .212, .176, .022), (1.28, .196, .140, .006), (1.37, .150, .108, -.006), (1.43, .078, .072, -.010), (1.475, .058, .058, -.010)]

    def robe0(p):
        d = rings(p, trunk)
        for s in (1, -1):
            d = join(d, sleeve(p, s, .068, .058), .05)
        return d

    def robe(p):
        d = robe0(p) - drape(p, None, 9, .0085, .15, 1.0, 1.)
        return d - .0016 * torch.sin(p[:, 1] * 70 + 6 * noise(p, 5)) * torch.exp(-((p[:, 1] - .93) / .09) ** 2)

    def cloak0(p):
        d = rings(p, [(a, b + .030 + .030 * (a < .7), z + .032 + .012 * (a < .7), m - .006) for a, b, z, m in trunk[:-2]] + [(1.43, .105, .098, -.012), (1.462, .088, .084, -.014)])
        for s in (1, -1):
            d = join(d, sleeve(p, s, .092, .108, .40, .004, .098), .07)
        return d - drape(p, None, 8, .010, .2, 1.25, 4.)

    def inarm(p):
        return (p[:, 0].abs() - SH) * AD[0] + (p[:, 1] - SHY) * AD[1] * (p[:, 0].abs() > .2)

    def slit(p):  # open down the front
        w = .060 + .085 * step(1.42, .9, p[:, 1]) - .01 * step(.6, .1, p[:, 1])
        return torch.maximum(p[:, 0].abs() - w, .0 - p[:, 2])

    def cloak(p):
        d = cut(cloak0(p), slit(p), .006)
        return cut(d, robe0(p) + .004)

    def band(p):
        e = slit(p)
        d = both(cloak0(p) - .0055, both(e - .019, -e - .002, .003), .004)
        d = torch.minimum(d, 9 + 0 * d)
        return torch.maximum(d, -(robe0(p) + .004))

    def shoes(p):
        return torch.minimum(shoe(p, 1), shoe(p, -1))

    def scarf(H):
        def f(p):
            q = H.q(p)
            x, y, z = q.unbind(-1)
            ax = x.abs()
            d = egg(q, (0, .047, -.016), (.0895, .0985, .1085))
            # falls behind the ears onto the shoulders and the back
            fall = rings(torch.stack([x, -y, z + .034], -1), [(-.06, .074, .080, .0), (.02, .092, .082, .0), (.10, .104, .076, .0), (.17, .122, .074, -.002), (.235, .142, .074, -.006), (.30, .150, .066, -.016)])
            d = join(d, fall, .05)
            a = torch.atan2(x, -z - .01)
            d = d - .0042 * step(.01, -.16, y) * (torch.sin(a * 11 + 1.3 * noise(q, 22)) + .5 * torch.sin(a * 19 + 2))
            d = d - .0012 * torch.sin(a * 16) * step(.10, .04, y) * (z < .05)
            # open for the face, and lower down for beard and chest
            op = .064 + .016 * step(-.02, -.12, y) + .010 * step(-.14, -.26, y)
            top = .0665 - 2.2 * ax ** 2 * 4
            hole = torch.maximum(torch.maximum(ax - op, y - top), .012 - .02 * step(-.1, -.2, y) - z)
            d = cut(d, hole, .010)
            return d * H.s
        return f

    def agal(H):
        def f(p):
            q = H.q(p)
            a = torch.atan2(q[:, 0], q[:, 2])
            d = 9.
            for i, y in enumerate((.0745, .0890)):
                u = q - T((0, y, -.016))
                tilt = u[:, 1] - .10 * u[:, 2]
                e = torch.sqrt((u[:, 0] / .0905) ** 2 + (u[:, 2] / .1085) ** 2 + 1e-9)
                k = .945 if i else 1.
                r = (e - k) * .095
                x = torch.sqrt(r * r + tilt * tilt) - .0072 - .0007 * torch.sin(a * 60 + tilt * 500)
                d = x if i == 0 else torch.minimum(d, x)
            return d * H.s
        return f

    def cloth(H):
        g = scarf(H)
        return {
            "robe": {"sdf": robe, "hide": lambda p: (cloak0(p) < -.012) & (slit(p) > .035) & (p[:, 1] > .04) & (p[:, 1] < 1.40) & (inarm(p) < .33), "mat": "robe", "kind": "body", "lo": LO, "hi": HI, "res": .0125},
            "cloak": {"sdf": cloak, "mat": "cloak", "kind": "body", "lo": LO, "hi": (.66, 1.50, .28), "res": .0115},
            "band": {"sdf": band, "mat": "gold_cloth", "kind": "body", "lo": (-.2, .0, .0), "hi": (.2, 1.49, .28), "res": .0046},
            "shoes": {"sdf": shoes, "mat": "leather", "kind": "legs", "lo": (-.17, -.01, -.11), "hi": (.17, .15, .2), "res": .008},
            "scarf": {"sdf": g, "mat": "scarf", "kind": "scarf", "lo": (-.26, 1.18, -.26), "hi": (.26, 1.86, .18), "res": .0072},
            "agal": {"sdf": agal(H), "mat": "cord", "kind": "Head", "lo": (-.16, 1.68, -.2), "hi": (.16, 1.82, .19), "res": .0042}}

    def hair(H):
        def beard(q):
            x, y, z = q.unbind(-1)
            ax = x.abs()
            d = H.face(q, False) - .0075 - .0085 * step(-.06, -.115, y) * step(.0, .05, z)
            d = join(d, egg(q, (0, -.118, .058), (.034, .030, .026)), .02)
            edge = torch.maximum(-.040 - .62 * (ax - .040).clamp(min=0) * 0 + 0 * ax, T(-.046) + .95 * (ax - .046).clamp(min=0))  # top line climbs to the ears
            k = y - edge
            d = both(d, k, .010)
            d = both(d, -z + .004 + .0 * ax, .01)
            d = cut(d, egg(q, (0, H.my - .0005, .09), (.0275, .0122, .05)), .006)
            d = both(d, -(y + .152), .01)
            s = torch.sin(x * 900 + 260 * y * torch.sign(x) + 4 * noise(q, 60)) * torch.sin(y * 130 + 6 * noise(q, 45, 2.))
            return d - .0013 * s - .0009 * torch.sin(ax * 1500 + y * 300)

        def tache(q):
            m = torch.stack([q[:, 0].abs(), q[:, 1], q[:, 2]], -1)
            d = path(m, [(.0015, -.0515, .0935), (.0120, -.0535, .0925), (.0240, -.0590, .0835), (.0325, -.0600, .0735), (.0365, -.0530, .0690)], [.0045, .0062, .0052, .0034, .0014], .006)
            return d - .0007 * torch.sin(m[:, 0] * 700 + m[:, 1] * 1900)
        return {"beard": {"sdf": beard, "mat": "beard", "box": ((-.082, -.160, -.004), (.082, -.020, .102), .0026), "split": True, "kind": "Head"},
                "tache": {"sdf": tache, "mat": "beard", "box": ((-.042, -.070, .055), (.042, -.038, .105), .0017), "split": True}}

    def wires(H):
        w, c3 = [], lambda v: tuple(H.at[i] + H.s * v[i] for i in range(3))
        for s in (1, -1):
            w.append({"pts": [c3((s * .0345 + .0225 * math.cos(a), -.002 + .0215 * math.sin(a), .0985 - .10 * abs(.0225 * math.cos(a) * s + .0) * (math.cos(a) * s > 0))) for a in (2 * math.pi * i / 48 for i in range(48))], "r": .0011 * H.s, "closed": True, "mat": "gold", "bone": "Head"})
            w.append({"pts": [c3((s * .0570, .003, .0962)), c3((s * .0660, .004, .085)), c3((s * .0745, .003, .045)), c3((s * .0790, .002, .002))], "r": .0011 * H.s, "mat": "gold", "bone": "Head"})
        w.append({"pts": [c3((-.0122, .001, .0985)), c3((-.006, .0055, .1005)), c3((.006, .0055, .1005)), c3((.0122, .001, .0985))], "r": .0011 * H.s, "mat": "gold", "bone": "Head"})
        return w

    def extra(H):  # a falcon pin on the cloak, and a ring
        def pin(p):
            q = (p - T((.135, 1.235, .186))) / 1.0
            m = torch.stack([q[:, 0].abs(), q[:, 1], q[:, 2]], -1)
            d = egg(q, (0, 0, 0), (.007, .016, .005))
            d = join(d, ball(q, (0, .018, .001), .0062), .004)
            return join(d, path(m, [(.004, .006, 0), (.019, .014, -.002), (.031, .002, -.004)], [.005, .004, .0015], .003), .004)
        return [{"sdf": pin, "lo": (.095, 1.20, .165), "hi": (.175, 1.275, .205), "res": .0022, "mat": "gold", "bone": "Spine2"}]
    return {"file": "sheikh-badar", "name": "Sheikh Badar", "skin_lin": [1, 1, 1], "wide": 1.07, "jaw": 1.14, "cheek": 1, "chin2": 1, "nose": 1.12, "nosew": 1.18, "hook": .0025, "brow": 1.2, "lip": .9, "fold": 1,
            "neck": .052, "iris": [.20, .11, .045], "lids": .0074, "arm": (.105, .155), "tilt": -.02, "hand": 1.16, "brows": {"r": 1.35, "mid": .001}, "lips": [.84, .56, .54],
            "cloth": cloth, "hair": hair, "wires": wires, "extra": extra,
            "mats": {"skin": {"color": "#c98d63", "rough": .52, "detail": "skin"}, "robe": {"color": "#e3ded3", "rough": .78, "detail": "cloth"}, "cloak": {"color": "#0f5a4a", "rough": .62, "sheen": "#4fae96", "detail": "cloth"},
                     "gold_cloth": {"color": "#d9a441", "metal": .75, "rough": .38, "detail": "knit"}, "scarf": {"color": "#e8e4db", "rough": .82, "detail": "cloth"}, "cord": {"color": "#15130f", "rough": .6, "detail": "knit"},
                     "leather": {"color": "#5a351f", "rough": .4, "coat": .4}, "beard": {"color": "#b9b4ac", "rough": .62, "detail": "hair"}, "brow": {"color": "#8c867e", "rough": .7, "detail": "hair"}}}


# ---------- Bablu: thin, big moustache, hair swept up, apron and a checked towel on the shoulder ----------
def bablu():
    def shirt0(p):
        d = rings(p, [(.86, .142, .100, .0), (.90, .146, .104, .0), (1.02, .140, .102, .002), (1.16, .150, .106, .002), (1.27, .168, .106, .0), (1.345, .158, .094, -.006), (1.40, .095, .075, -.010), (1.445, .066, .063, -.010)])
        for s in (1, -1):
            d = join(d, sleeve(p, s, .058, .056, .235, .003, .058), .045)
        return d

    def shirt(p):
        d = shirt0(p) - .0035 * noise(p, 17) * (1 - step(1.2, 1.35, p[:, 1])) - .0022 * torch.sin(p[:, 1] * 120 + 7 * noise(p, 6)) * torch.exp(-((p[:, 1] - .95) / .06) ** 2)
        v = torch.maximum(torch.maximum(p[:, 0].abs() - (p[:, 1] - 1.335) * .42, -p[:, 2] + .02), 1.33 - p[:, 1])
        return cut(d, v, .004)

    def collar(p):
        m = torch.stack([p[:, 0].abs(), p[:, 1], p[:, 2]], -1)
        return path(m, [(.005, 1.445, -.088), (.060, 1.448, -.045), (.068, 1.432, .025), (.048, 1.385, .078)], [.011, .012, .012, .009], .008) + .002

    def pants(p):
        d = rings(p, [(.80, .128, .098, .0), (.86, .140, .102, .0), (.93, .138, .100, .0), (.95, .134, .098, .0)])
        for s in (1, -1):
            l = path(p, [(s * .085, .86, .0), (s * .092, .68, .004), (s * .096, .49, .006), (s * .096, .30, -.004), (s * .096, .13, -.006)], [.083, .077, .064, .060, .060], .03)
            l = torch.maximum(l, .135 - p[:, 1])
            d = join(d, l, .035)
        f = torch.sin(p[:, 1] * 95 + 5 * noise(p, 9)) * (torch.exp(-((p[:, 1] - .49) / .07) ** 2) + torch.exp(-((p[:, 1] - .2) / .07) ** 2))
        return d - .0028 * f - .002 * noise(p, 16)

    def apron(p):
        b = torch.minimum(shirt0(p), rings(p, [(.44, .150, .112, .014), (.60, .150, .116, .014), (.80, .150, .114, .008), (.92, .150, .110, .002), (.96, .147, .108, .0)]))
        d = both(b - .0150, -(b + .003), .002)
        y = p[:, 1]
        w = .128 - .056 * step(1.0, 1.13, y)
        d = torch.maximum(d, p[:, 0].abs() - w)
        d = torch.maximum(torch.maximum(d, y - 1.285), .46 - y)
        d = torch.maximum(d, .035 - p[:, 2])
        return d - .0020 * torch.sin(p[:, 0] * 60 + 2 * noise(p, 7)) * step(.9, .5, y)

    def pocket(p):
        b = rings(p, [(.44, .150, .112, .014), (.60, .150, .116, .014), (.80, .150, .114, .008), (.92, .150, .110, .002), (.96, .147, .108, .0)])
        d = torch.maximum(b - .0200, -(b - .006))
        return torch.maximum(torch.maximum(d, box(p, (0, .80, .12), (.072, .055, .08), .012)), .035 - p[:, 2])

    def feet(p):
        m = p * T((torch.sign(T(1.)), 1, 1))
        d = None
        for s in (1, -1):
            q = p * T((s, 1, 1))
            f = stick(q, (.096, .18, -.008), (.096, .06, -.010), .037, .035)
            f = join(f, egg(q, (.100, .038, .050), (.039, .026, .100)), .035)
            for i in range(5):
                f = join(f, ball(q, (.100 - .028 + i * .0145, .030, .138 - .006 * i - .001 * i * i), .0115 - .0011 * i), .006)
            d = f if d is None else torch.minimum(d, f)
        return torch.maximum(d, .017 - p[:, 1])

    def sandal(p):
        d = None
        for s in (1, -1):
            q = p * T((s, 1, 1))
            sole = torch.maximum(egg(q, (.100, .012, .038), (.048, .05, .128)), (q[:, 1] - .010).abs() - .009)
            for e in (.060, .140):
                sole = torch.minimum(sole, path(q, [(.098, .046, .112), ((.098 + e) / 2 + (e - .1) * .25, .066, .075), (e, .020, .020)], [.005, .0065, .006], .004))
            d = sole if d is None else torch.minimum(d, sole)
        return d

    def towel(p):
        b = shirt0(p)
        d = both(b - .0215, -(b - .000), .004)
        x = p[:, 0] - .088 - .03 * step(1.3, 1.0, p[:, 1])
        d = both(d, x.abs() - .047, .006)
        d = torch.maximum(d, 1.02 - p[:, 1] - .05 * (p[:, 2] < 0))
        return d - .0035 * torch.sin(p[:, 0] * 190 + 2 * noise(p, 9))

    def check(p, n):
        u, v = p[:, 0], torch.where(p[:, 1] > 1.36, p[:, 2], p[:, 1])
        a, b = (torch.sin(u * 300) > .1).float(), (torch.sin(v * 300) > .1).float()
        k = (.5 * a + .5 * b)[:, None]
        return T([1., 1., 1.]) * (1 - k) + T([.80, .10, .07]) * k

    def cloth(H):
        return {"shirt": {"sdf": shirt, "mat": "shirt", "kind": "body", "lo": (-.42, .84, -.16), "hi": (.42, 1.47, .16), "res": .0095},
                "collar": {"sdf": collar, "mat": "shirt", "kind": "body", "lo": (-.1, 1.35, -.12), "hi": (.1, 1.475, .11), "res": .006},
                "pants": {"sdf": pants, "mat": "pants", "kind": "legs", "lo": (-.19, .10, -.14), "hi": (.19, .97, .14), "res": .0095},
                "apron": {"sdf": apron, "mat": "apron", "kind": "trunk", "lo": (-.16, .43, .0), "hi": (.16, 1.31, .16), "res": .0062},
                "pocket": {"sdf": pocket, "mat": "apron", "kind": "trunk", "lo": (-.09, .72, .05), "hi": (.09, .87, .15), "res": .005},
                "feet": {"sdf": feet, "mat": "skin", "kind": "legs", "lo": (-.16, .0, -.07), "hi": (.16, .2, .18), "res": .0062},
                "sandal": {"sdf": sandal, "mat": "rubber", "kind": "legs", "lo": (-.16, -.005, -.1), "hi": (.16, .08, .18), "res": .0055},
                "towel": {"sdf": towel, "mat": "towel", "kind": "trunk", "lo": (.02, .94, -.16), "hi": (.2, 1.47, .16), "res": .0052, "paint": check}}

    def extra(H):  # bare forearms
        o = []
        for s, n in ((1, "Left"), (-1, "Right")):
            f = lambda p, s=s: path(p, [along(s, .18), along(s, EL - .01), along(s, EL + .07), along(s, WR), along(s, WR + .01)], [.036, .0335, .0345, .0245, .0240], .02)
            a, b = along(s, .17), along(s, WR + .02)
            o.append({"sdf": f, "lo": (min(a[0], b[0]) - .05, b[1] - .05, -.06), "hi": (max(a[0], b[0]) + .05, a[1] + .05, .06), "res": .007, "mat": "skin", "bone": "body"})
        return o

    def hair(H):
        def top(q):
            x, y, z = q.unbind(-1)
            ax = x.abs()
            m = torch.stack([ax, y, z], -1)
            d = egg(q, (0, .050, -.018), (.0845, .0955, .1035))
            line = .058 - .9 * (ax - .045).clamp(min=0) - 0 * z  # hair line
            cutf = torch.maximum(y * -1 + line, .020 - z + 0 * y)
            hole = torch.minimum(torch.maximum(line - y, 0 * z + (.030 - z) * -1 * -1), torch.maximum(.012 - y - .55 * (z + .02).clamp(min=0) * -1, T(-9.)))
            face = torch.maximum(y - .062 + 1.3 * (ax - .050).clamp(min=0), .028 - z)      # the face
            side = torch.maximum(y - .018 - .35 * (-z + .01), -.012 - z)                   # around the ears
            low = y + .050
            d = cut(d, face, .006)
            d = cut(d, side, .006)
            d = cut(d, torch.maximum(low, -1 + 0 * y), .01)
            # swept up and back, in thick strands
            for i, (x0, z0, h, r) in enumerate(((-.050, .052, .020, .019), (-.030, .066, .031, .022), (-.008, .072, .038, .023), (.016, .069, .036, .0225), (.038, .058, .028, .020), (.055, .038, .016, .018))):
                b = path(q, [(x0, .074, z0), (x0 + .010, .094 + h * .45, z0 + .004), (x0 + .022, .106 + h * .8, z0 - .030), (x0 * .9 + .018, .108 + h * .4, z0 - .075)], [r * .8, r, r * .85, r * .5], .012)
                d = join(d, b, .010)
            s = torch.sin(x * 620 + 90 * z + 5 * noise(q, 30)) + .5 * torch.sin(x * 1150 - 200 * y)
            return d - .0014 * s

        def tache(q):
            m = torch.stack([q[:, 0].abs(), q[:, 1], q[:, 2]], -1)
            d = path(m, [(.0010, -.0500, .0945), (.0110, -.0530, .0940), (.0230, -.0570, .0850), (.0330, -.0535, .0735), (.0385, -.0440, .0690), (.0365, -.0375, .0700)], [.0045, .0070, .0058, .0040, .0026, .0012], .006)
            return d - .0008 * torch.sin(m[:, 0] * 650 + m[:, 1] * 1900)
        return {"hair": {"sdf": top, "mat": "hair", "box": ((-.095, -.055, -.128), (.095, .172, .105), .0042), "split": False, "reach": .03},
                "tache": {"sdf": tache, "mat": "hair", "box": ((-.045, -.066, .055), (.045, -.032, .106), .0017)}}

    def wires(H):
        m = lambda s: [(s * .070, 1.275, .116), (s * .078, 1.34, .092), (s * .070, 1.405, .045), (s * .045, 1.43, -.05)]
        return [{"pts": m(s), "r": .006, "mat": "apron", "bone": "Spine2"} for s in (1, -1)]
    return {"file": "bablu", "name": "Bablu", "skin_lin": [1, 1, 1], "wide": .95, "jaw": .90, "nose": 1.22, "nosew": 1.08, "brow": .9, "lip": 1., "fold": .7, "stubble": .45, "neck": .041, "iris": [.17, .085, .03], "lids": .0086, "ez": .0712,
            "brows": {"r": 1.15, "mid": .002, "in": .002}, "lips": [.82, .52, .50], "cloth": cloth, "hair": hair, "wires": wires, "extra": extra,
            "mats": {"skin": {"color": "#a8683f", "rough": .5, "detail": "skin"}, "shirt": {"color": "#2a8fa8", "rough": .8, "detail": "cloth"}, "pants": {"color": "#4b4a45", "rough": .85, "detail": "cloth"},
                     "apron": {"color": "#e8792b", "rough": .78, "detail": "knit"}, "towel": {"color": "#f3ece0", "rough": .9, "detail": "knit"}, "rubber": {"color": "#2f5fa8", "rough": .55}, "hair": {"color": "#17110e", "rough": .45, "detail": "hair"},
                     "brow": {"color": "#17110e", "rough": .6, "detail": "hair"}}}


# ---------- Noor: the manager. Sharp eyes, lilac scarf, plum coat-dress with rose gold, a tablet always in mind ----------
def noor():
    trunk = [(.03, .185, .150, -.002), (.30, .165, .138, .0), (.62, .158, .128, .0), (.88, .156, .124, -.004), (1.04, .128, .100, .0), (1.17, .138, .112, .010), (1.26, .146, .116, .012), (1.35, .136, .090, -.004), (1.41, .080, .066, -.010), (1.46, .050, .050, -.010)]

    def dress0(p):
        d = rings(p, trunk)
        for s in (1, -1):
            d = join(d, sleeve(p, s, .052, .066, WR - .02, .003, .052), .045)
        return d

    def dress(p):
        return dress0(p) - drape(p, None, 8, .0085, .2, 1.0, 2.)

    def front(p):
        d = dress(p)
        x = p[:, 0] - .030 * torch.sin(p[:, 1] * 2.2)
        k = torch.maximum(x.abs() - .0085, -p[:, 2])
        return torch.maximum(torch.maximum(d - .0040, -(d + .004)), k)

    def cuffs(p):
        d, out = dress0(p), None
        for s in (1, -1):
            q = p - T(along(s, 0))
            t = q[:, 0] * s * AD[0] + q[:, 1] * AD[1]
            k = torch.maximum(torch.maximum(d - .0045, (t - WR + .034).abs() - .011), .2 - p[:, 0] * s)
            out = k if out is None else torch.minimum(out, k)
        return out

    def belt(p):
        d = rings(p, trunk)
        return torch.maximum(torch.maximum(d - .008, -(d + .004)), (p[:, 1] - 1.045).abs() - .017)

    def shoes(p):
        return torch.minimum(shoe(p, 1, .115, .062, .037), shoe(p, -1, .115, .062, .037))

    def scarf(H):
        def f(p):
            q = H.q(p)
            x, y, z = q.unbind(-1)
            ax = x.abs()
            d = egg(q, (0, .049, -.020), (.0865, .0985, .1060))
            d = join(d, egg(q, (0, -.035, -.012), (.080, .100, .086)), .03)
            d = join(d, rings(torch.stack([x, -y, z + .012], -1), [(.05, .066, .070, .0), (.10, .066, .074, .002), (.145, .078, .078, .004), (.20, .104, .088, .010), (.245, .118, .092, .012), (.262, .120, .092, .012)]), .03)
            w = torch.sin(y * 150 + 60 * x * (1 + .4 * torch.sin(x * 30)) + 1.5 * noise(q, 18)) * step(-.085, -.12, y)
            d = d - .0040 * w
            a = torch.atan2(x, z)
            d = d - .0013 * torch.sin(a * 13 + y * 60) * (1 - step(.02, .06, z))
            oval = egg(q, (0, -.016, .100), (.0590, .0885, .085))
            return cut(d, oval, .007) * H.s
        return f

    def edge(H):  # the darker band under the scarf at the forehead
        def f(p):
            q = H.q(p)
            d = egg(q, (0, .046, -.016), (.0815, .0935, .1010))
            oval = egg(q, (0, -.020, .100), (.0580, .0850, .085))
            return torch.maximum(cut(d, oval, .003), .01 - q[:, 1]) * H.s
        return f

    def cloth(H):
        return {"dress": {"sdf": dress, "mat": "dress", "kind": "body", "lo": (-.64, 0, -.2), "hi": (.64, 1.48, .2), "res": .0115},
                "front": {"sdf": front, "mat": "rose", "kind": "body", "lo": (-.06, .0, .0), "hi": (.06, 1.45, .19), "res": .0055},
                "cuffs": {"sdf": cuffs, "mat": "rose", "kind": "body", "lo": (-.62, .88, -.1), "hi": (.62, 1.07, .1), "res": .0065},
                "belt": {"sdf": belt, "mat": "rose", "kind": "body", "lo": (-.16, 1.01, -.14), "hi": (.16, 1.08, .14), "res": .006},
                "shoes": {"sdf": shoes, "mat": "leather", "kind": "legs", "lo": (-.17, -.01, -.11), "hi": (.17, .13, .2), "res": .008},
                "scarf": {"sdf": scarf(H), "mat": "scarf", "kind": "scarf", "lo": (-.2, 1.22, -.2), "hi": (.2, 1.86, .18), "res": .0066},
                "edge": {"sdf": edge(H), "mat": "under", "kind": "Head", "lo": (-.13, 1.62, -.18), "hi": (.13, 1.85, .16), "res": .007}}

    def extra(H):
        def pin(p):
            q = p - T((.060, 1.372, .112))
            a = torch.atan2(q[:, 1], q[:, 0])
            return egg(q, (0, 0, 0), (.011, .011, .005)) - .0016 * torch.sin(a * 8)
        return [{"sdf": pin, "lo": (.04, 1.35, .10), "hi": (.08, 1.395, .125), "res": .002, "mat": "rose", "bone": "Spine2"}]
    return {"file": "noor", "name": "Noor", "skin_lin": [1, 1, 1], "head": 1.32, "wide": .94, "jaw": .97, "nose": .90, "nosew": .84, "brow": .55, "lip": 1.18, "cheek": .0, "neck": .036, "iris": [.16, .09, .035], "lids": .0094, "tilt": .07, "lash": .0015, "liner": .85,
            "hand": .98, "mouth": .93, "brows": {"r": .82, "mid": .0035, "in": -.0005}, "lips": [.84, .34, .38], "cloth": cloth, "hair": lambda H: {}, "extra": extra,
            "mats": {"skin": {"color": "#d9a27c", "rough": .48, "detail": "skin"}, "dress": {"color": "#4b1f45", "rough": .58, "sheen": "#a0618f", "detail": "cloth"}, "rose": {"color": "#dd9a82", "metal": .85, "rough": .32},
                     "scarf": {"color": "#b9a2d6", "rough": .66, "sheen": "#e6dcf5", "detail": "cloth"}, "under": {"color": "#3a2144", "rough": .8}, "leather": {"color": "#2a1626", "rough": .3, "coat": .6}, "brow": {"color": "#2b1a14", "rough": .7, "detail": "hair"}}}


ALL = {"badar": badar, "bablu": bablu, "noor": noor}

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for k in sys.argv[1:] or ALL:
        person(ALL[k]())
