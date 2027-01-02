#!/usr/bin/env python3
"""Gives flat 2D pictures the soft 2.5D look: light, highlights, soft shadows and depth. No AI, no internet: only sums on the pixels, on this computer.

A character (its folder, its zip, or a story zip with characters in it):
    .venv/Scripts/python tools/make25.py character stories/bangalore-ka-signal.zip --only montu
A background (a picture, or one inside a zip):
    .venv/Scripts/python tools/make25.py background stories/bangalore-ka-signal.zip:images/road-day.jpg

The originals are only read. New copies go to stories/2.5d (or --out): <name>-character.zip, or the layers of the background, and a before/after preview.
The joints, poses and everything else in the character's json stay as they are. Only "look" becomes "2.5d", which makes the app draw shadows between the pieces.
Needs numpy, scipy and pillow.
"""
import argparse
import io
import json
import math
import os
import sys
import zipfile
from concurrent.futures import ThreadPoolExecutor
from threading import Lock

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "stories", "2.5d")
PARTS = ("head", "body", "upperarm", "forearm", "hand", "thigh", "shin", "foot", "arm", "leg")
UP = 2                                   # the new pictures are this much bigger, so that soft light stays smooth in a close-up
WARM, COOL = np.array([1.05, .97, .84]), np.array([.40, .36, .44])


# ---------- small helpers. Colours are worked on as light (linear), 0 to 1 ----------
def lin(c):
    return np.asarray(c, np.float32) ** 2.2


def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def unit(v):
    v = np.array(v, np.float32)
    return v / np.linalg.norm(v)


def luma(c):
    return c @ np.array([.30, .59, .11], np.float32)


def spread(c, m):
    """Fills what is outside the mask m with the nearest colour inside it."""
    if not m.any():
        return c
    i = nd.distance_transform_edt(~m, return_distances=False, return_indices=True)
    return c[tuple(i)]


def blur(a, r):
    return nd.gaussian_filter(a, (r, r, 0) if a.ndim == 3 else r)


def read(im, up=1):
    """Picture -> colour and alpha. The colour runs out under the clear edge, so no dark or white line appears."""
    a = np.asarray(im.convert("RGBA"), np.float32) / 255
    rgb = spread(a[..., :3], a[..., 3] > .6)
    if up > 1:
        size = (im.width * up, im.height * up)
        big = [np.asarray(Image.fromarray(q).resize(size, Image.BICUBIC)) for q in (*np.moveaxis(rgb, -1, 0), a[..., 3])]
        rgb, al = np.stack(big[:3], -1), big[3]
        return np.clip(rgb, 0, 1), step(.12, .88, np.clip(al, 0, 1))
    return rgb, a[..., 3]


def image(c, a=None):
    """Light -> picture, with a grain too fine to see that hides bands in soft shades."""
    c = np.clip(c, 0, 1) ** (1 / 2.2) + (np.random.default_rng(1).random(c.shape, np.float32) - .5) / 255
    if a is not None:
        c = np.concatenate([c, a[..., None]], -1)
    return Image.fromarray((np.clip(c, 0, 1) * 255).round().astype(np.uint8))


def swell(m):
    """Height of a cushion with the outline m: half a ball on a circle. Solved at a smaller size, it is smooth anyway."""
    k = max(1, math.ceil(max(m.shape) / 260))
    h, w = (math.ceil(s / k) for s in m.shape)
    q = nd.zoom(np.pad(m, ((0, h * k - m.shape[0]), (0, w * k - m.shape[1]))).astype(np.float32).reshape(h, k, w, k).mean((1, 3)), 1)
    ins = np.pad(q > .5, 1)
    n = int(ins.sum())
    if n < 4:
        return np.zeros(m.shape, np.float32)
    ids = np.full(ins.shape, -1)
    ids[ins] = np.arange(n)
    r, c = [np.arange(n)], [np.arange(n)]
    for ax, d in ((0, 1), (0, -1), (1, 1), (1, -1)):
        o = np.roll(ids, d, ax)
        ok = ins & (o >= 0)
        r.append(ids[ok])
        c.append(o[ok])
    v = np.concatenate([np.full(n, 4.)] + [np.full(len(x), -1.) for x in r[1:]])
    u = np.zeros(ins.shape)
    u[ins] = spsolve(coo_matrix((v, (np.concatenate(r), np.concatenate(c))), (n, n)).tocsc(), np.full(n, 4.))
    u = nd.map_coordinates(u[1:-1, 1:-1], np.meshgrid((np.arange(m.shape[0]) + .5) / k - .5, (np.arange(m.shape[1]) + .5) / k - .5, indexing="ij"), order=1, mode="nearest")
    return (np.sqrt(np.maximum(blur(u, k * .8), 0) + .15) * k).astype(np.float32)


def light(h, albedo, key, kind, ao=1.):
    """The light of tools/paint25.py on a height field: warm from the upper left, cool from the sky, a little through the skin."""
    gy, gx = np.gradient(h)
    k = 1 / np.sqrt(gx * gx + gy * gy + 1)
    nx, ny, nz = -gx * k, -gy * k, k
    nl = nx * key[0] + ny * key[1] + nz * key[2]
    wrap = np.array({"skin": [.60, .42, .34], "hair": [.35, .30, .27], "cloth": [.46, .40, .38]}[kind], np.float32)
    dif = np.clip((nl[..., None] + wrap) / (1 + wrap), 0, None) ** (1.2 + wrap * .5)
    up = (.5 - .5 * ny)[..., None]
    o = np.broadcast_to(np.asarray(ao, np.float32), h.shape)[..., None]
    amb = (np.array([.33, .34, .40]) * up + np.array([.33, .22, .15]) * (1 - up)) * (.5 + .5 * nz[..., None])
    c = albedo * (np.array([1.14, 1.03, .88]) * dif * (.35 + .65 * o) + amb * o)
    hv = unit([key[0], key[1], key[2] + 1])
    nh = np.clip(nx * hv[0] + ny * hv[1] + nz * hv[2], 0, 1)
    sp, sharp = {"skin": (.085, 20), "hair": (.050, 16), "cloth": (.040, 11)}[kind]
    rim = (1 - nz) ** 2.2 * np.clip(nx * .8 - ny * .25, 0, None)
    return (c + np.array([1., .93, .82]) * (sp * nh ** sharp)[..., None] * o + albedo * np.array([1., .74, .50]) * rim[..., None] * .5).astype(np.float32)


def grain(shape, along, across, seed):
    """Soft streaks, about -1 to 1: brush strokes, threads, hair."""
    g = nd.gaussian_filter(np.random.default_rng(seed).standard_normal(shape).astype(np.float32), (along, across))
    return g / (g.std() + 1e-6) * .5


# ---------- characters ----------
def paint_part(im, part, skin):
    """One piece of the body. skin: the colour of the face, to know skin from cloth."""
    rgb, a = read(im, UP)
    m, L = a > .5, luma(rgb)
    sat = rgb.max(-1) - rgb.min(-1)
    dark = m & (L < .26) & (sat < .22)
    # dark lines are outlines. Dark areas (hair, thin doodle legs) are things of their own, and keep their colour
    line = max(im.size) * UP * .016
    if part not in ("head", "body", "img"):
        line = max(line, min(im.size) * UP * .075)
    solid = nd.binary_dilation(nd.distance_transform_edt(np.pad(dark, 2))[2:-2, 2:-2] > line, iterations=int(line + 1)) & dark
    ink, fill = dark & ~solid, m & ~dark
    if not fill.any() or fill.sum() < .05 * m.sum():
        ink, solid, fill = np.zeros_like(m), m, m
    base = spread(rgb, fill | solid)
    q = np.stack([blur(base[..., i], UP * 3.) for i in range(3)], -1)
    base = np.where(ink[..., None], q, base)                                                 # no streaks under the old outline
    soft = blur(base, UP * 2.5)
    near = step(.30, .16, np.abs(soft - base).sum(-1)) * ~solid
    base = base + (soft - base) * blur(near.astype(np.float32), UP)[..., None]               # a blush melts into the cheek, a stripe stays a stripe
    # the outline becomes a darker tone of the colour beside it. Lines on the inside stay a bit clearer than the edge
    deep = nd.distance_transform_edt(np.pad(m, 1))[1:-1, 1:-1]
    edge = step(line * 4.5, line * 2., deep)
    tone = lin(base)
    w = blur(ink.astype(np.float32), UP * .9)
    w = np.clip(w * 1.1, 0, 1) * (.74 - .34 * edge)
    # height: the whole piece is a cushion, and every shape between the lines swells a little by itself
    whole = swell(m)
    lab, n = nd.label(~ink & m)
    size = nd.sum_labels(np.ones_like(lab), lab, np.arange(1, n + 1)) if n else []
    small = np.zeros(m.shape, np.float32)
    box = nd.find_objects(lab)
    kinds = np.zeros(m.shape, np.uint8)                                                      # 0 cloth, 1 skin, 2 hair
    for i in np.argsort(size)[::-1][:12] if n else []:
        if size[i] < 60:
            continue
        b = tuple(slice(max(0, s.start - 2), s.stop + 2) for s in box[i])
        q = lab[b] == i + 1
        small[b] = np.maximum(small[b], swell(q) * q)
    near = np.abs(base - skin).sum(-1) < .30
    kinds[near] = 1
    kinds[solid & (part == "head")] = 2
    thin = part in ("upperarm", "forearm", "thigh", "shin", "arm", "leg")
    h = whole * (.62 if part == "head" else .68) + blur(small, UP * 1.5) * .16
    # pieces that turn get light from the front, so that it never comes from below when the arm goes up
    key = unit([-.20, -.16, .92]) if thin or part == "hand" else unit([-.46, -.58, .68])
    y = np.linspace(0, 1, m.shape[0])[:, None]
    ao = np.ones(m.shape, np.float32)
    if part == "body":
        ao *= 1 - .30 * step(.16, .0, y) - .30 * step(.72, 1., y)                            # under the chin, and the underside
    if part == "foot":
        ao *= 1 - .30 * step(.55, 1., y)
    ao *= 1 - .22 * step(line * 5, 0, deep)                                                  # a soft edge all round
    out = np.zeros(rgb.shape, np.float32)
    base_l = tone.copy()
    black = solid & (L < .2)
    base_l[black] = np.maximum(base_l[black], lin([.20, .16, .16]))                          # pure black takes no light
    near_ink = blur(solid.astype(np.float32), UP * 1.2)[..., None]
    for k, kind in enumerate(("cloth", "skin", "hair")):
        q = blur((kinds == k).astype(np.float32), UP * .8)
        if q.max() > .01:
            g = grain(m.shape, 16 * UP, .8 * UP, 5) * .16 if kind == "hair" else grain(m.shape, 2.4 * UP, 2.4 * UP, 7) * (.020 if kind == "skin" else .034)
            out += light(h, base_l * (1 + g[..., None]), key, kind, ao) * q[..., None]
    if thin or part == "foot":                                                               # a line of light along dark, glossy pieces
        gx = np.gradient(blur(whole, UP))[1]
        out += (near_ink[..., 0] * np.exp(-((gx - .38) / .22) ** 2) * .055)[..., None] * np.array([1., .93, .86])
    out = out * (1 - w[..., None] * (1 - np.array([.20, .14, .13])))
    if part == "head" and (kinds == 2).any():                                                # the hair throws a soft shadow on the forehead
        hair = (kinds == 2).astype(np.float32)
        s = blur(nd.shift(hair, (UP * 6, UP * 2), order=1), UP * 5) * (1 - blur(hair, UP))
        out *= 1 - s[..., None] * .55 * (1 - np.array([.62, .40, .34]))
    return image(out, a)


def paint_face(im, kind):
    """Eyes or a mouth: white turns into a ball with the shadow of the lid, lines into warm dark brown."""
    rgb, a = read(im, UP)
    m = a > .5
    if not m.any():
        return image(lin(rgb), a)
    L, sat, c = luma(rgb), rgb.max(-1) - rgb.min(-1), lin(rgb)
    dark = (L < .26) & (sat < .22)
    c = np.where(dark[..., None], np.maximum(c * .8, lin([.13, .075, .06])), c)
    lab, n = nd.label(m)
    for i, b in enumerate(nd.find_objects(lab)):
        q = lab[b] == i + 1
        if (q & ~dark[b]).sum() < .2 * q.sum():
            continue                                                                        # a brow or a closed eye is only a line
        hh, ww = q.shape
        y, x = np.mgrid[0:hh, 0:ww].astype(np.float32)
        u, v = x / ww * 2 - 1, y / hh * 2 - 1
        if kind == "eyes":
            k = 1.03 - .30 * step(-.15, -1., v) - .26 * np.clip(u * u + v * v * .8, 0, 1) ** 2
            tint = np.stack([k, k * .985, k * .965 + .01], -1)
            tint = np.where((L[b] > .9)[..., None] & (nd.uniform_filter(dark[b].astype(np.float32), hh // 5 + 1) > .5)[..., None], 1.15, tint)   # the glint stays bright
        else:
            k = 1.06 - .45 * step(.1, -1., v) - .14 * u * u
            tint = np.stack([k, k, k], -1)
        c[b] = np.where(q[..., None], c[b] * tint, c[b])
    out = image(c, a)
    # a hint of shadow under it, so that it lies in the face and not on a sheet above it
    s = blur(nd.shift(a, (UP * 1.6, UP * .8), order=1), UP * 2.2) * .26
    al = a + s * (1 - a)
    q = (c * a[..., None] + lin([.45, .20, .14]) * (s * (1 - a))[..., None]) / np.maximum(al, 1e-4)[..., None]
    return image(np.where((al > .004)[..., None], q, c), al) if kind else out


def piece(key):
    return key[:-2] if key.endswith(("_l", "_r")) else key


def paint_character(files, name, tell=None):
    """files: {"head": picture, "eyes_normal": picture ...} -> the same, painted. tell: called after every picture."""
    hd = files.get("head")
    skin = np.array([.95, .76, .57], np.float32)
    if hd is not None:
        rgb, a = read(hd)
        h, w = a.shape
        mid = (slice(int(h * .45), int(h * .9)), slice(int(w * .25), int(w * .75)))           # the middle of the face
        px = rgb[mid][a[mid] > .9]
        if len(px):
            skin = np.median(px, 0)
    def one(k):
        t = piece(k)
        q = paint_part(files[k], t, skin) if t in PARTS or t == "img" else paint_face(files[k], k.split("_")[0])
        if tell:
            tell()
        return q
    with ThreadPoolExecutor(4) as pool:
        out = dict(zip(files, pool.map(one, files)))
    print(f"  {name}: {len(out)} pictures painted")
    return out


# ---------- putting a character together, for the preview: the same sums as drawRig in web/index.html ----------
DEF = {"head": {"a": [.5, .9]}, "body": {"a": [.5, .03], "b": [.5, .97]}, "hand": {"a": [.5, .12]}, "foot": {"a": [.35, .3]}}
LIMB = {"a": [.5, .06], "b": [.5, .94]}


def assemble(ims, joints, s=2.0, soft=False, pose=(0.16, .1, 0.05), face=("normal", "normal")):
    """The figure standing, as the app draws it. soft: with the shadows between the pieces, as with "look": "2.5d"."""
    W, H, ox, oy = int(420 * s), int(500 * s), 210 * s, 470 * s
    can = Image.new("RGBA", (W, H))

    def J(k, n):
        t = piece(k)
        return (joints.get(k) or joints.get(t) or {}).get(n) or DEF.get(t, LIMB).get(n)

    def sc(k):
        return (joints.get(k) or joints.get(piece(k)) or {}).get("s", 1)

    def get(t, i):
        k = t + ("_r" if i else "_l")
        return k if k in ims else t if t in ims else None

    def lay(im, M, cast):
        """M: 2x3, from the picture to the stage."""
        nonlocal can
        A = np.vstack([np.array(M), [0, 0, 1]])
        A = np.array([[s, 0, ox], [0, s, oy], [0, 0, 1]]) @ A
        # smaller first, then turned: smooth edges
        f = min(1., np.hypot(A[0, 0], A[1, 0]) * 1.3)
        q = im.resize((max(1, round(im.width * f)), max(1, round(im.height * f))), Image.LANCZOS) if f < .9 else im
        A = A @ np.diag([im.width / q.width, im.height / q.height, 1])
        v = np.linalg.inv(A)
        p = q.transform((W, H), Image.AFFINE, tuple(v[0]) + tuple(v[1]), Image.BICUBIC)
        if soft and cast:
            dx, dy, r, k = cast
            sh = blur(nd.shift(np.asarray(p)[..., 3] / 255., (dy * s, dx * s), order=1), r * s / 2) * k
            c = np.asarray(can).astype(np.float32)
            c[..., :3] = c[..., :3] * (1 - sh[..., None] * (1 - np.array([.20, .08, .05])))
            can = Image.fromarray(c.round().astype(np.uint8), "RGBA")
        can = Image.alpha_composite(can, p)

    def seg(k, P1, P2, cast):
        im, a, b = ims[k], J(k, "a"), J(k, "b")
        A, B = np.array(a) * im.size, np.array(b) * im.size
        d = B - A
        g, ln = math.atan2(d[1], d[0]), math.hypot(*d)
        D = np.array(P2) - P1
        t, z = math.atan2(D[1], D[0]), math.hypot(*D) / ln
        R = lambda q: np.array([[math.cos(q), -math.sin(q)], [math.sin(q), math.cos(q)]])
        M = R(t) @ np.diag([z, z * sc(k)]) @ R(-g)
        lay(im, np.column_stack([M, np.array(P1) - M @ A]), cast)

    def end(k, P, ang, size, cast):
        im = ims[k]
        z = size * sc(k) / im.width
        M = np.array([[math.cos(ang), -math.sin(ang)], [math.sin(ang), math.cos(ang)]]) * z
        lay(im, np.column_stack([M, np.array(P) - M @ (np.array(J(k, "a")) * im.size)]), cast)

    U, L, TOR = 78, 76, 120
    arm, bend, leg = pose
    hip = -(U + L) * math.cos(leg) - 8

    def on_body(q):
        im = ims["body"]
        A, B, Q = (np.array(v) * im.size for v in (J("body", "a"), J("body", "b"), q))
        d = B - A
        ln = math.hypot(*d)
        u, e = d / ln, Q - A
        return -(-e[0] * u[1] + e[1] * u[0]) * TOR / ln * sc("body"), e @ u * TOR / ln
    bj = joints.get("body", {})
    for i in (0, 1):
        sg = 1 if i else -1
        x = on_body(bj["hr" if i else "hl"])[0] if "body" in ims and bj.get("hr" if i else "hl") else 18 * sg
        K = (x + U * math.sin(leg * sg), hip + U * math.cos(leg))
        F = (K[0] + L * math.sin(leg * sg), K[1] + L * math.cos(leg))
        for t, p, q in (("shin", K, F), ("thigh", (x, hip), K)):
            if get(t, i):
                seg(get(t, i), p, q, (1, 2, 3, .3))
        if get("foot", i):
            end(get("foot", i), F, 0, 54, (1, 2, 4, .3))
    if "body" in ims:
        seg("body", (0, hip - TOR), (0, hip), (1, 7, 9, .5))
    for i in (0, 1):
        sg = 1 if i else -1
        o = on_body(bj["sr" if i else "sl"]) if "body" in ims and bj.get("sr" if i else "sl") else (40 * sg, 14)
        S = (o[0], hip - TOR + o[1])
        E = (S[0] + 68 * math.sin(arm * sg), S[1] + 68 * math.cos(arm))
        a2 = (arm - bend) * sg
        N = (E[0] + 62 * math.sin(a2), E[1] + 62 * math.cos(a2))
        for t, p, q in (("forearm", E, N), ("upperarm", S, E)):
            if get(t, i):
                seg(get(t, i), p, q, (4, 6, 8, .42))
        if get("hand", i):
            end(get("hand", i), N, math.atan2(N[1] - E[1], N[0] - E[0]) - math.pi / 2, 36, (3, 5, 7, .36))
    for k in ("head", "eyes_" + face[0], "mouth_" + face[1]):
        if k in ims:
            im, hd = ims[k], ims["head"]
            w = 130 * sc("head")
            h = w * hd.height / hd.width
            a = J("head", "a")
            z = w / im.width
            lay(im, [[z, 0, -a[0] * w], [0, z, hip - TOR - 58 + 52 - a[1] * h]], (3, 9, 12, .5) if k == "head" else None)
    return can


def on_ground(fig, bg, s, soft):
    """The figure on a picture, with its shadow on the ground."""
    bg = bg.convert("RGBA").copy()
    x, y = bg.width / 2, bg.height * .86
    sh = Image.new("L", bg.size)
    d = ImageDraw.Draw(sh)
    if soft:
        yy, xx = np.mgrid[0:bg.height, 0:bg.width]
        q = np.hypot((xx - x) / (88 * s), (yy - y) / (17 * s))
        v = np.clip(1 - q, 0, 1) ** 1.5 * .62
        sh = Image.fromarray((v * 255).astype(np.uint8))
    else:
        d.ellipse([x - 60 * s, y - 12 * s, x + 60 * s, y + 12 * s], fill=46)
    bg.paste(Image.new("RGBA", bg.size, (38, 20, 16, 255)), (0, 0), sh)
    bg.alpha_composite(fig, (round(x - 210 * s), round(y - 470 * s))) if x >= 210 * s else bg.alpha_composite(fig.crop((round(210 * s - x), 0, round(210 * s + x), fig.height)), (0, round(y - 470 * s)))
    return bg.convert("RGB")


def compare(pairs, out):
    """Before on the left, after on the right."""
    gap, rows = 16, []
    for b, a in pairs:
        r = Image.new("RGB", (b.width + a.width + gap, b.height), "#ffffff")
        r.paste(b, (0, 0))
        r.paste(a, (b.width + gap, 0))
        rows.append(r)
    sheet = Image.new("RGB", (max(r.width for r in rows), sum(r.height + gap for r in rows) - gap), "#ffffff")
    y = 0
    for r in rows:
        sheet.paste(r, (0, y))
        y += r.height + gap
    sheet.save(out)
    print("  preview:", os.path.relpath(out, ROOT))


# ---------- reading and writing ----------
def load(src):
    """All files of a folder or a zip: {path: bytes}."""
    if os.path.isdir(src):
        top = os.path.basename(os.path.abspath(src))
        return {f"{top}/{f}": open(os.path.join(src, f), "rb").read() for f in sorted(os.listdir(src)) if os.path.isfile(os.path.join(src, f))}
    with zipfile.ZipFile(src) as z:
        return {n: z.read(n) for n in z.namelist() if not n.endswith("/")}


def characters(files):
    """{folder: (name, json, {part: bytes})} of every character that is made of pieces."""
    out = {}
    for n in files:
        d, _, f = n.rpartition("/")
        if not f.endswith(".json") or not d:
            continue
        base = f[:-5]
        pics = {p.rpartition("/")[2][len(base) + 1:-4]: b for p, b in files.items() if p.startswith(f"{d}/{base}_") and p.endswith(".png")}
        try:
            info = json.loads(files[n])
        except ValueError:
            continue
        if "body" in pics and "head" in pics and not info.get("layers"):
            out[d] = (base, info, pics)
    return out


def do_character(src, only, out):
    made = []
    for d, (base, info, pics) in characters(load(src)).items():
        if only and base not in only:
            continue
        ims = {k: Image.open(io.BytesIO(b)).convert("RGBA") for k, b in pics.items() if piece(k) in PARTS or k.startswith(("eyes_", "mouth_"))}
        new = paint_character(ims, base)
        os.makedirs(out, exist_ok=True)
        path = os.path.join(out, f"{base}-character.zip")
        info2 = {**info, "look": "2.5d"}
        with zipfile.ZipFile(path, "w", zipfile.ZIP_STORED) as z:
            for k, im in new.items():
                b = io.BytesIO()
                im.save(b, "PNG", compress_level=7)
                z.writestr(f"{base}/{base}_{k}.png", b.getvalue())
            z.writestr(f"{base}/{base}.json", json.dumps(info2, indent=1, ensure_ascii=False))
        print(f"  {os.path.relpath(path, ROOT)}: {os.path.getsize(path) // 1024} KB")
        j = info.get("joints", {})
        wall = Image.new("RGB", (900, 1120), "#cfe0e6")
        ImageDraw.Draw(wall).rectangle([0, 800, 900, 1120], fill="#b9a88f")
        kw = [dict(), dict(pose=(1.0, -1.5, .12), face=("happy", "laugh"))]
        compare([(on_ground(assemble(ims, j, 2., False, **k), wall, 2., False), on_ground(assemble(new, j, 2., True, **k), wall, 2., True)) for k in kw], os.path.join(out, f"{base}-before-after.png"))
        made.append(base)
    if not made:
        sys.exit("No character made of pieces (name_head.png, name_body.png ... and name.json) was found there.")


def do_app():
    """For the button in the app (studio/look25.py): {"files": {part: path}, "out": {part: path}} comes in, a line "painted 3" goes out after every picture."""
    global UP
    job = json.load(sys.stdin)
    ims = {}
    for k, p in job["files"].items():
        try:
            ims[k] = Image.open(p).convert("RGBA")
        except OSError:
            sys.exit(f'The picture "{k}" cannot be read. Import it again as a PNG.')
    if "img" in ims and np.asarray(ims["img"])[..., 3].min() > 200:
        sys.exit("This picture has no transparent background. Cut the character out first (PNG), then import it again.")
    for im in ims.values():
        im.thumbnail((3000, 3000), Image.LANCZOS)
    if max(max(im.size) for im in ims.values()) > 1000:                                      # big enough already
        UP = 1
    n, lock = [0], Lock()

    def tell():
        with lock:
            n[0] += 1
            print("painted", n[0], flush=True)
    for k, im in paint_character(ims, "character", tell).items():
        im.save(job["out"][k], "PNG", compress_level=6)


# ---------- backgrounds ----------
def find_sky(rgb, sure=False):
    """What is smooth and touches the top edge: the sky with its clouds. None if there is no sky (a room)."""
    h, w = rgb.shape[:2]
    k = max(1, h // 480)
    g = blur(blur(rgb, k * .6)[::k, ::k], 2.)                                                # grain in the picture is not an edge
    e = np.hypot(nd.sobel(g, 0), nd.sobel(g, 1)).max(-1)
    dim = float(np.clip(np.median(luma(g[:max(3, len(g) // 12)])) / .5, .3, 1))               # at night the colours lie closer together
    lab, n = nd.label(e < .20 * dim)
    top = np.bincount(lab[:3].ravel(), minlength=n + 1)
    top[0] = 0
    keep = np.isin(lab, np.nonzero(top > .03 * lab.shape[1])[0])
    keep = nd.binary_fill_holes(nd.binary_closing(np.pad(keep, 6, mode="edge"), iterations=4))[6:-6, 6:-6]
    low = np.nonzero(keep.any(1))[0]
    if keep.mean() < .06 or low.size == 0 or low[-1] > .80 * keep.shape[0]:
        return None
    col = np.median(rgb[::k, ::k][keep], 0)
    if not sure and col[2] < col[0] * 1.08 and luma(col) > .25:                              # a sky is blue or dark. A beige one needs --sky
        return None
    m = nd.zoom(keep.astype(np.float32), (h / keep.shape[0], w / keep.shape[1]), order=1)
    # then up to the very edge of the houses: what lies next to the sky and has its colour is sky too, so no blue rim stays on the roofs
    m = nd.binary_dilation(m > .5, iterations=k)
    g = blur(rgb, max(.6, k * .35))
    near = nd.binary_dilation(m, iterations=24 * k) & ~m
    hue = spread(blur(rgb, 2. * k), nd.binary_erosion(m, iterations=3 * k, border_value=1))
    m = nd.binary_propagation(m, mask=m | near & (np.abs(g - hue).max(-1) < .13 * dim))
    m = nd.binary_closing(np.pad(m, 4, mode="edge"), iterations=2)[4:-4, 4:-4]
    return blur(nd.binary_dilation(m, iterations=max(1, k // 3)).astype(np.float32), .8)


def find_floor(rgb):
    """The height (0 to 1) where the floor begins: the longest level edge in the lower half."""
    g = blur(rgb, 2.)
    d = np.abs(np.diff(g, axis=0)).max(-1)
    h = d.shape[0]
    row = np.median(d, 1) + .3 * d.mean(1)
    a, b = int(h * .5), int(h * .84)
    q = row[a:b]
    return (a + int(np.nonzero(q > .55 * q.max())[0][-1])) / h                              # the lowest of the strong ones: above it are skirting boards


def fill(c, hole):
    """Paints the hole with soft colours from around it: what would be seen behind the thing that was there."""
    if not hole.any():
        return c
    k = 4
    s, m = c[::k, ::k] * ~hole[::k, ::k, None], (~hole[::k, ::k]).astype(np.float32)
    if m.sum() < 9:
        return c
    o, w = np.zeros_like(s), np.zeros_like(m)
    for r in (2, 5, 12, 30, 80, 200):
        q = blur(m, r)
        t = (1 - w) * np.clip(q * 8, 0, 1)
        o += blur(s, r) / np.maximum(q, 1e-5)[..., None] * t[..., None]
        w += t
    o = o / np.maximum(w, 1e-5)[..., None]
    o = np.stack([nd.zoom(o[..., i], (c.shape[0] / o.shape[0], c.shape[1] / o.shape[1]), order=1) for i in range(3)], -1)
    f = blur(hole.astype(np.float32), 2)[..., None]
    return np.where(hole[..., None], o, c * (1 - f) + o * f)


def relief(rgb, px):
    """Light on the edges of things: every shape between dark or sharp lines gets a soft round border."""
    g = blur(rgb, px * 2.2)
    e = np.hypot(nd.sobel(g, 0), nd.sobel(g, 1)).max(-1) > .28
    e = nd.binary_opening(e, iterations=1)
    d = nd.distance_transform_edt(~e)
    r = 13 * px
    h = blur(np.sqrt(np.clip(1 - (1 - np.clip(d / r, 0, 1)) ** 2, 0, 1)) * r * .5, px * 1.6)
    gy, gx = np.gradient(h)
    return np.clip((-gx * -.55 - gy * -.70) * .42, -.22, .20)


def do_background(src, out, ground, sky_on, hints, depths):  # sky_on: True, False, or None to find out
    if ".zip:" in src:
        z, n = src.split(".zip:", 1)
        data, name = zipfile.ZipFile(z + ".zip").read(n), n
    else:
        data, name = open(src, "rb").read(), src
    name = os.path.splitext(os.path.basename(name))[0]
    im = Image.open(io.BytesIO(data)).convert("RGB")
    rgb = np.asarray(im, np.float32) / 255
    h, w = rgb.shape[:2]
    px = h / 1400
    c = lin(rgb)
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    y, x = y / h, x / w
    floor = ground or find_floor(rgb)
    sky = find_sky(rgb, sky_on is True) if sky_on is not False else None
    night = float(luma(rgb).mean()) < .30
    print(f"  {name}: {'sky found' if sky is not None else 'no sky, so a room: light only' + (', and your cuts' if hints else '')}, floor at {floor:.2f}, {'night' if night else 'day'}")
    # one light for the whole place
    k = np.ones((h, w), np.float32)
    k *= 1 + (relief(rgb, px) * (1 if sky is None else 1 - sky))
    k *= 1 + .12 * step(.9, 0, np.hypot(x - .12, y - .05)) - .20 * step(.55, 1.25, np.hypot(x - .15, (y - .1) * .9))      # from the upper left
    below = y > floor
    k *= np.where(below, 1 - .34 * np.exp(-(y - floor) / .035), 1 - .24 * np.exp(-(floor - y) / .05) * (1 if sky is None else 1 - sky))   # where wall and floor meet
    k *= 1 + below * .16 * np.exp(-(((x - .5) / .42) ** 2 + ((y - .88) / .07) ** 2))                                      # a pool of light where people stand
    k *= 1 - .26 * np.clip(np.hypot((x - .5) * 1.25, (y - .5) * 1.1) - .42, 0, 1)
    t = np.clip(k - 1, -1, 1)[..., None]
    lit = c * k[..., None] * np.where(t > 0, 1 + t * (WARM - 1) * (.3 if night else 1.), 1 + t * (1 - np.array([1.12, 1., .84])) * -.5)
    # the masks, from near to far. Hints cut out more things by hand: [{"depth": 1.4, "points": [[x, y], ...]}], 0 to 1 of the picture
    cuts = []
    for q in sorted(hints, key=lambda q: -q["depth"]):
        m = Image.new("L", (w, h))
        ImageDraw.Draw(m).polygon([(a * w, b * h) for a, b in q["points"]], fill=255)
        cuts.append((q["depth"], blur(np.asarray(m, np.float32) / 255, 1.)))
    far_d, mid_d = depths or ((.35, .8) if sky is not None else (.8 if hints else 1., .8))
    if sky is not None:                                                                     # a room stays whole, or a zoom would tear the sofa from the floor
        cuts = sorted(cuts + [(mid_d, 1 - sky)], key=lambda q: -q[0])
    layers, taken = [], np.zeros((h, w), np.float32)
    for d, m in cuts:
        layers.append([d, fill(lit, taken > .02), m])
        taken = np.maximum(taken, m)
    far = fill(lit, taken > .02)
    if sky is None and hints:                                                                         # a near thing throws a soft shadow on the wall behind it
        far = far * (1 - .30 * blur(nd.shift(taken, (h * .006, w * .008), order=0), 14 * px)[..., None] * (1 - COOL))
    elif sky is not None:
        haze = step(.0, .9, y / max(floor, .1))[..., None] * (.05 if night else .14)
        far = far * (1 - haze) + blur(far, 60 * px) * haze * 1.12
    os.makedirs(out, exist_ok=True)
    image(far).save(os.path.join(out, name + ".webp"), quality=93, method=4)
    ls, names = [], ("mid", "front", "front2", "front3", "front4")
    for i, (d, col, m) in enumerate(sorted(layers, key=lambda q: q[0])[:5]):
        f = f"{name}_{names[i]}.webp"
        image(col, m).save(os.path.join(out, f), quality=93, method=4)
        ls.append({"image": f"images/{f}", "depth": d})
    info = {"background": f"images/{name}.webp", **({"background_depth": far_d, "background_layers": ls} if ls else {})}
    print("  for the manifest: " + json.dumps(info)[1:-1])
    json.dump(info, open(os.path.join(out, name + ".json"), "w"), indent=1)
    view = [view_bg(out, name, far_d, ls, (w, h), z, px_) for z, px_ in ((1., .5), (1.3, .40))]
    s = 620 / w if w < h else 900 / w
    size = (round(w * s), round(h * s))
    flat = lambda z, cx: crop_zoom(im, z, cx, .5)
    compare([(flat(1., .5).resize(size, Image.LANCZOS), view[0].resize(size, Image.LANCZOS)), (flat(1.3, .40).resize(size, Image.LANCZOS), view[1].resize(size, Image.LANCZOS))], os.path.join(out, f"{name}-before-after.png"))


def crop_zoom(im, z, cx, cy):
    w, h = im.size
    return im.transform((w, h), Image.AFFINE, (1 / z, 0, cx * w - w / 2 / z, 0, 1 / z, cy * h - h / 2 / z), Image.BICUBIC)


def view_bg(out, name, far_d, ls, size, z, cx):
    """What the camera of the app shows at this zoom: each layer moves by its depth (camDepth in web/index.html)."""
    can = Image.new("RGBA", size)
    for f, d in [(name + ".webp", far_d)] + [(os.path.basename(q["image"]), q["depth"]) for q in ls]:
        zd = 1 + (z - 1) * d
        k = (1 - 1 / zd) / (1 - 1 / z) if z > 1 else d
        can.alpha_composite(crop_zoom(Image.open(os.path.join(out, f)).convert("RGBA"), zd, .5 + (cx - .5) * k, .5))
    return can.convert("RGB")


def main():
    ap = argparse.ArgumentParser(description="Flat 2D pictures -> soft 2.5D look. Nothing is sent anywhere, and the originals are not changed.")
    sub = ap.add_subparsers(dest="what", required=True)
    a = sub.add_parser("character", help="a character folder, a character zip or a story zip")
    a.add_argument("source")
    a.add_argument("--only", nargs="+", help="only these characters, as in the file names: montu")
    b = sub.add_parser("background", help="a picture, or story.zip:images/name.jpg")
    b.add_argument("source")
    b.add_argument("--ground", type=float, help="where the floor begins, 0 (top) to 1. Found by itself if not given")
    b.add_argument("--sky", action=argparse.BooleanOptionalAction, help="there is a sky (an orange one is not found by itself), or --no-sky: it is a room")
    b.add_argument("--cut", help='a json file with things to cut out by hand: [{"depth": 1.4, "points": [[0, 0.2], [0.1, 0.2], [0.1, 1], [0, 1]]}]')
    b.add_argument("--depth", nargs=2, type=float, metavar=("FAR", "MID"), help="how much the two layers move with the camera, 1 = like the people")
    sub.add_parser("app", help="used by the button in the app")
    for q in (a, b):
        q.add_argument("--out", default=OUT)
    o = ap.parse_args()
    if o.what == "app":
        do_app()
    elif o.what == "character":
        do_character(o.source, o.only, o.out)
    else:
        do_background(o.source, o.out, o.ground, o.sky, json.load(open(o.cut, encoding="utf8")) if o.cut else [], o.depth)


if __name__ == "__main__":
    main()
