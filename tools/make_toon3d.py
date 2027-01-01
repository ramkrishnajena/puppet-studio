#!/usr/bin/env python3
"""Makes the two 3D test characters, web/models/chiku.glb and web/models/mithi.glb. Needs only Python.

Run:  python tools/make_toon3d.py
Each one is a small cartoon person with a skeleton (the bone names Mixamo uses), smooth joints and a face
that can blink, talk, smile and frown (morph targets). They are made here from scratch, so they are free to use.
"""
import json
import math
import os
import struct

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "web", "models")

# name: (parent, position). +y is up, +z is where the character looks, +x is its own left. It stands in a T-pose
BONES = {
    "Hips": (None, (0, .64, 0)), "Spine": ("Hips", (0, .74, 0)), "Spine2": ("Spine", (0, .90, 0)),
    "Neck": ("Spine2", (0, 1.07, 0)), "Head": ("Neck", (0, 1.13, 0)),
    "LeftShoulder": ("Spine2", (.06, 1.00, 0)), "LeftArm": ("LeftShoulder", (.17, 1.00, 0)),
    "LeftForeArm": ("LeftArm", (.43, 1.00, 0)), "LeftHand": ("LeftForeArm", (.67, 1.00, 0)),
    "LeftUpLeg": ("Hips", (.095, .62, 0)), "LeftLeg": ("LeftUpLeg", (.095, .345, 0)), "LeftFoot": ("LeftLeg", (.095, .085, 0)),
}
for k, (p, (x, y, z)) in list(BONES.items()):
    if k.startswith("Left"):
        BONES[k.replace("Left", "Right")] = (p.replace("Left", "Right"), (-x, y, z))
NAMES = list(BONES)
IDX = {n: i for i, n in enumerate(NAMES)}
MORPHS = ["eyeBlinkLeft", "eyeBlinkRight", "jawOpen", "mouthSmile", "mouthFrown", "browInnerUp", "browDown"]
HEAD, HR = (0, 1.385, 0), (.265, .262, .245)  # middle and half sizes of the head


class Part:
    """Triangles of one material. Every point can have weights and moved copies for the morph targets."""

    def __init__(self):
        self.pos, self.w, self.tri, self.morph = [], [], [], []

    def add(self, p, w, morph=None):
        self.pos.append(p)
        self.w.append(w)
        self.morph.append(morph or {})
        return len(self.pos) - 1

    def loft(self, rings, seg, weight, morph=None):
        """A closed skin over rings (middle, side, other side): each ring is an ellipse with those two half axes."""
        put = lambda p: self.add(p, weight(p), morph(p) if morph else None)
        first, rows = put(rings[0][0]), []
        for c, u, v in rings[1:-1]:
            rows.append([put(tuple(c[i] + u[i] * math.cos(a) + v[i] * math.sin(a) for i in range(3)))
                         for a in (2 * math.pi * k / seg for k in range(seg))])
        last = put(rings[-1][0])
        # the skin has to face outwards, whichever way the rings were given
        (_, u, v), way, start = rings[len(rings) // 2], [b - a for a, b in zip(rings[0][0], rings[-1][0])], len(self.tri)
        inside = sum(way[i] * (u[(i + 1) % 3] * v[(i + 2) % 3] - u[(i + 2) % 3] * v[(i + 1) % 3]) for i in range(3)) < 0
        for k in range(seg):
            n = (k + 1) % seg
            self.tri += [(first, rows[0][n], rows[0][k]), (last, rows[-1][k], rows[-1][n])]
            for a, b in zip(rows, rows[1:]):
                self.tri += [(a[k], a[n], b[n]), (a[k], b[n], b[k])]
        if inside:
            self.tri[start:] = [(a, c, b) for a, b, c in self.tri[start:]]

    def ball(self, c, r, bone, seg=20, rows=12, morph=None, keep=None):
        """An ellipsoid. keep(t) limits it to a part, t from 0 (top) to 1 (bottom)."""
        top = keep or 1
        rings = []
        for i in range(rows + 1):
            t = math.pi * top * i / rows
            s = math.sin(t) if 0 < i < rows or top < 1 else 0
            rings.append(((c[0], c[1] + r[1] * math.cos(t), c[2]), (r[0] * s, 0, 0), (0, 0, -r[2] * s)))
        self.loft(rings, seg, lambda p: {bone: 1}, morph)

    def normals(self, pos):
        n = [[0, 0, 0] for _ in pos]
        for a, b, c in self.tri:
            p, q, r = pos[a], pos[b], pos[c]
            u, v = [q[i] - p[i] for i in range(3)], [r[i] - p[i] for i in range(3)]
            x = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
            for k in (a, b, c):
                for i in range(3):
                    n[k][i] += x[i]
        out = []
        for x in n:
            d = math.sqrt(sum(i * i for i in x)) or 1
            out.append(tuple(i / d for i in x))
        return out


def smooth(t):
    t = max(0, min(1, t))
    return t * t * (3 - 2 * t)


def chain(axis, stops):
    """Weights along a limb: stops are (place on the axis, bone). Near a stop the two bones share the skin."""
    def w(p):
        v = p[axis] if axis == 1 else abs(p[axis])
        for i in range(len(stops) - 1, 0, -1):
            at, half = stops[i][0], stops[i][2]
            d = (v - at) * (1 if stops[-1][0] > stops[0][0] else -1)
            if d > -half:
                k = smooth((d + half) / (2 * half))
                return {stops[i][1]: k, stops[i - 1][1]: 1 - k} if k < 1 else {stops[i][1]: 1}
        return {stops[0][1]: 1}
    return w


def front(x, y, out=0):
    """A point on the front of the head."""
    k = 1 - ((x - HEAD[0]) / HR[0]) ** 2 - ((y - HEAD[1]) / HR[1]) ** 2
    return HEAD[2] + HR[2] * math.sqrt(max(.02, k)) + out


def build(c, girl):
    P = {k: Part() for k in ("skin", "shirt", "pants", "hair", "shoe", "white", "dark", "mouth", "cheek", "trim")}
    body = chain(1, [(.60, "Hips", 0), (.74, "Spine", .05), (.90, "Spine2", .06)])

    # trunk: shirt above, trousers below
    def rows(a):
        return [((0, y, 0), (rx, 0, 0), (0, 0, -rz)) for y, rx, rz in a]
    hem = .60 if girl else .655
    P["shirt"].loft(rows([(hem, 0, 0), (hem, .158 if not girl else .215, .122 if not girl else .175), (hem + .012, .166 if not girl else .219, .13 if not girl else .18),
                          (.72, .164, .128), (.82, .158, .122), (.92, .158, .118), (.99, .15, .108), (1.035, .115, .088), (1.065, .066, .06), (1.07, 0, 0)]), 28, body)
    P["pants"].loft(rows([(.565, 0, 0), (.57, .09, .07), (.59, .145, .108), (.63, .158, .12), (.69, .156, .12), (.70, 0, 0)]), 28, body)
    P["trim"].loft(rows([(1.05, 0, 0), (1.05, .082, .074), (1.062, .09, .081), (1.074, .082, .074), (1.074, 0, 0)]), 24, lambda p: {"Spine2": 1})
    P["skin"].loft(rows([(1.02, 0, 0), (1.02, .058, .055), (1.10, .056, .054), (1.18, .06, .058), (1.18, 0, 0)]), 20,
                   chain(1, [(1.0, "Spine2", 0), (1.07, "Neck", .03), (1.13, "Head", .03)]))

    for s, side in ((1, "Left"), (-1, "Right")):
        def across(a, s=s):  # rings along x. The other axis is mirrored with it, so the skin always faces out
            return [((s * x, 1.0, 0), (0, r, 0), (0, 0, r * s)) for x, r in a]
        arm = chain(0, [(.05, side + "Shoulder", 0), (.17, side + "Arm", .05), (.43, side + "ForeArm", .05), (.67, side + "Hand", .03)])
        P["shirt"].loft(across([(.09, 0), (.09, .06), (.13, .073), (.18, .074), (.25, .071), (.315, .074), (.325, .07), (.325, 0)]), 20, arm)
        P["skin"].loft(across([(.30, 0), (.30, .05), (.36, .05), (.40, .049), (.43, .048), (.46, .047), (.52, .045), (.60, .041), (.66, .039), (.69, .037), (.69, 0)]), 18, arm)
        hand = lambda p, b=side + "Hand": {b: 1}
        P["skin"].ball((s * .735, 1.0, 0), (.072, .04, .056), side + "Hand", 18, 12)
        P["skin"].ball((s * .70, 1.0, .058), (.036, .022, .024), side + "Hand", 12, 8)
        leg = chain(1, [(.62, side + "UpLeg", 0), (.345, side + "Leg", .05), (.085, side + "Foot", .02)])
        hip = lambda p, leg=leg: leg(p) if p[1] < .58 else {"Hips": smooth((p[1] - .58) / .06) * .6, side + "UpLeg": 1 - smooth((p[1] - .58) / .06) * .6}
        x = s * .095
        P["pants"].loft([((x, y, 0), (r, 0, 0), (0, 0, -r)) for y, r in
                         ((.115, 0), (.115, .062), (.125, .066), (.20, .063), (.28, .063), (.315, .064), (.345, .065), (.375, .067), (.44, .072), (.52, .079), (.585, .082), (.635, .07), (.65, 0))], 20,
                        lambda p, f=hip: f(p))
        P["skin"].loft([((x, y, 0), (r, 0, 0), (0, 0, -r)) for y, r in ((.06, 0), (.06, .042), (.10, .042), (.14, .042), (.14, 0))], 14, lambda p, b=side: {b + "Foot": 1})
        # shoe: an egg, cut flat at the floor
        before = len(P["shoe"].pos)
        P["shoe"].ball((x, .045, .035), (.072, .062, .128), side + "Foot", 22, 14)
        for i in range(before, len(P["shoe"].pos)):
            px, py, pz = P["shoe"].pos[i]
            P["shoe"].pos[i] = (px, max(0, py), pz)

    # head
    P["skin"].ball(HEAD, HR, "Head", 36, 24)
    for s in (1, -1):
        P["skin"].ball((s * .262, 1.365, -.005), (.034, .052, .03), "Head", 14, 10)
    P["skin"].ball((0, 1.345, front(0, 1.345, .006)), (.024, .02, .024), "Head", 14, 10)
    for s in (1, -1):
        P["cheek"].ball((s * .155, 1.305, front(.155, 1.305, -.006)), (.034, .022, .012), "Head", 14, 8)
    # hair: a cap that is a little bigger than the head, tipped back, and a fringe
    cap = Part()
    cap.ball((0, 0, 0), (HR[0] * 1.07, HR[1] * 1.09, HR[2] * 1.1), "Head", 36, 16, keep=.53)
    tip, h, at = -.50, P["hair"], len(P["hair"].pos)
    for (x, y, z), w in zip(cap.pos, cap.w):
        h.add((x, HEAD[1] + y * math.cos(tip) - z * math.sin(tip), y * math.sin(tip) + z * math.cos(tip)), w)
    h.tri += [tuple(i + at for i in t) for t in cap.tri]
    for x, y, r in ((-.13, 1.565, .07), (-.045, 1.59, .078), (.05, 1.588, .078), (.135, 1.56, .068)):
        h.ball((x, y, front(x, y, -.02)), (r, .05, .05), "Head", 16, 10)
    if girl:
        for s in (1, -1):
            h.ball((s * .315, 1.43, -.06), (.075, .085, .075), "Head", 18, 12)
            h.ball((s * .345, 1.32, -.06), (.055, .11, .055), "Head", 18, 12)
            P["trim"].ball((s * .275, 1.455, -.055), (.034, .034, .034), "Head", 12, 8)
    else:
        h.ball((.02, 1.665, -.01), (.05, .06, .045), "Head", 14, 10)
        h.ball((-.045, 1.655, -.02), (.04, .045, .04), "Head", 14, 10)

    # face: these parts change shape
    for s, blink in ((1, "eyeBlinkLeft"), (-1, "eyeBlinkRight")):
        ex, ey = s * .098, 1.395
        ez = front(ex, ey)
        shut = lambda p, n=blink: {n: (0, (ey - .008 - p[1]) * .97, 0)}
        P["white"].ball((ex, ey, ez - .012), (.052, .064, .03), "Head", 22, 14, morph=shut)
        line = lambda p, n=blink: {n: ((p[0] - ex + s * .008) * .55, (ey - .008 - p[1]) * .86, .004)}
        P["dark"].ball((ex - s * .008, ey - .004, ez + .010), (.029, .037, .014), "Head", 18, 12, morph=line)
        P["white"].ball((ex - s * .008 + .010, ey + .012, ez + .022), (.009, .010, .006), "Head", 10, 8, morph=lambda p, n=blink: {n: (ex - p[0], ey - p[1], ez - .03 - p[2])})
        bx, by = s * .10, 1.492
        brow = lambda p: {"browInnerUp": (0, .028 + .014 * (1 - abs(p[0]) / .1), 0), "browDown": (-s * .008, -.02 - .026 * (1 - (abs(p[0]) - .05) / .1), .006)}
        pts = [(bx + s * (t - .5) * .096, by + .012 * (1 - (2 * t - 1) ** 2)) for t in (i / 8 for i in range(9))]
        rings = [((x, y, front(x, y, .008)), (0, .0115, 0), (0, 0, .010 * s)) for x, y in pts]
        h.loft([(rings[0][0], 0, 0)] + rings + [(rings[-1][0], 0, 0)], 10, lambda p: {"Head": 1}, brow)
    mx, my, wide = 0, 1.262, .062

    def talk(p):
        t = (p[0] - mx) / wide
        up = p[1] - my - .010 * t * t
        return {"jawOpen": (-(p[0] - mx) * .28, up * 5.2 - .014, .004), "mouthSmile": ((p[0] - mx) * .28, .030 * t * t - .008, -.010 * t * t),
                "mouthFrown": (0, -.034 * t * t + .010, 0)}
    rings = []
    for i in range(15):
        t = -1 + i / 7
        x = mx + wide * t
        y = my + .010 * t * t
        r = .0062 * math.sqrt(max(.12, 1 - t * t * .88))
        rings.append(((x, y, front(x, y, .004)), (0, r, 0), (0, 0, .007)))
    P["mouth"].loft([(rings[0][0], 0, 0)] + rings + [(rings[-1][0], 0, 0)], 12, lambda p: {"Head": 1}, talk)
    return P, c


def glb(path, parts, colours, name):
    data, views, acc = bytearray(), [], []

    def put(rows, fmt, ctype, kind, target=None, box=False):
        while len(data) % 4:
            data.append(0)
        raw = b"".join(struct.pack("<" + fmt, *r) for r in rows)
        views.append({"buffer": 0, "byteOffset": len(data), "byteLength": len(raw), **({"target": target} if target else {})})
        data.extend(raw)
        a = {"bufferView": len(views) - 1, "componentType": ctype, "count": len(rows), "type": kind}
        if box:
            a["min"], a["max"] = [min(r[i] for r in rows) for i in range(3)], [max(r[i] for r in rows) for i in range(3)]
        acc.append(a)
        return len(acc) - 1

    f32 = lambda rows: [struct.unpack("<3f", struct.pack("<3f", *r)) for r in rows]
    mats, prims = [], {"Body": [], "Face": []}
    for key, part in parts.items():
        if not part.pos:
            continue
        rgb = [(int(colours[key][i:i + 2], 16) / 255) ** 2.2 for i in (1, 3, 5)]
        rough = {"white": .25, "dark": .15, "mouth": .5, "hair": .6, "shoe": .45}.get(key, .75)
        mats.append({"name": key, "pbrMetallicRoughness": {"baseColorFactor": [*[round(x, 4) for x in rgb], 1], "metallicFactor": 0, "roughnessFactor": rough}})
        nor = part.normals(part.pos)
        js, ws = [], []
        for w in part.w:
            top = sorted(((v, IDX[b]) for b, v in w.items() if v > 0), reverse=True)[:4]
            total = sum(v for v, _ in top)
            top += [(0, 0)] * (4 - len(top))
            js.append([b for _, b in top])
            ws.append([v / total for v, _ in top])
        prim = {"attributes": {"POSITION": put(f32(part.pos), "3f", 5126, "VEC3", 34962, True), "NORMAL": put(nor, "3f", 5126, "VEC3", 34962),
                               "JOINTS_0": put(js, "4B", 5121, "VEC4", 34962), "WEIGHTS_0": put(ws, "4f", 5126, "VEC4", 34962)},
                "indices": put([t for t in part.tri], "3H", 5123, "SCALAR", 34963), "material": len(mats) - 1}
        acc[prim["indices"]]["count"] *= 3
        face = any(part.morph)
        if face:
            prim["targets"] = []
            for m in MORPHS:
                d = [x.get(m, (0, 0, 0)) for x in part.morph]
                moved = part.normals([tuple(a + b for a, b in zip(p, q)) for p, q in zip(part.pos, d)])
                prim["targets"].append({"POSITION": put(f32(d), "3f", 5126, "VEC3", 34962, True),
                                        "NORMAL": put([tuple(a - b for a, b in zip(x, y)) for x, y in zip(moved, nor)], "3f", 5126, "VEC3", 34962)})
        prims["Face" if face else "Body"].append(prim)
    nodes = []
    for n in NAMES:
        p, at = BONES[n]
        up = BONES[p][1] if p else (0, 0, 0)
        kids = [IDX[k] for k in NAMES if BONES[k][0] == n]
        nodes.append({"name": "mixamorig:" + n, "translation": [round(a - b, 5) for a, b in zip(at, up)], **({"children": kids} if kids else {})})
    inv = [(1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, -BONES[n][1][0], -BONES[n][1][1], -BONES[n][1][2], 1) for n in NAMES]
    skin = {"joints": list(range(len(NAMES))), "skeleton": 0, "inverseBindMatrices": put(inv, "16f", 5126, "MAT4")}
    meshes = [{"name": "Body", "primitives": prims["Body"]},
              {"name": "Face", "primitives": prims["Face"], "weights": [0] * len(MORPHS), "extras": {"targetNames": MORPHS}}]
    nodes += [{"name": "Body", "mesh": 0, "skin": 0}, {"name": "Face", "mesh": 1, "skin": 0}]
    nodes.append({"name": name, "children": [0, len(nodes) - 2, len(nodes) - 1]})
    while len(data) % 4:
        data.append(0)
    doc = {"asset": {"version": "2.0", "generator": "Puppet Studio tools/make_toon3d.py"}, "scene": 0, "scenes": [{"nodes": [len(nodes) - 1]}], "nodes": nodes,
           "meshes": meshes, "skins": [skin], "materials": mats, "accessors": acc, "bufferViews": views, "buffers": [{"byteLength": len(data)}]}
    js = json.dumps(doc, separators=(",", ":")).encode()
    js += b" " * (-len(js) % 4)
    with open(path, "wb") as f:
        f.write(struct.pack("<4sII", b"glTF", 2, 28 + len(js) + len(data)) + struct.pack("<I4s", len(js), b"JSON") + js + struct.pack("<I4s", len(data), b"BIN\0") + data)
    print(f"{path}: {os.path.getsize(path) // 1024} KB, {sum(len(p.tri) for p in parts.values())} triangles, {len(NAMES)} bones")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    same = {"white": "#ffffff", "dark": "#1d1b22", "mouth": "#7a1f2b"}
    P, _ = build(None, False)
    glb(os.path.join(OUT, "chiku.glb"), P, {**same, "skin": "#d79a6b", "shirt": "#2f7de1", "pants": "#2b2d52", "hair": "#2a1a12", "shoe": "#e94f37", "cheek": "#e5836a", "trim": "#ffc93c"}, "Chiku")
    P, _ = build(None, True)
    glb(os.path.join(OUT, "mithi.glb"), P, {**same, "skin": "#e8b48a", "shirt": "#ff7a3d", "pants": "#7b3fa0", "hair": "#4a2415", "shoe": "#ffffff", "cheek": "#f08a7c", "trim": "#ffd23f"}, "Mithi")
