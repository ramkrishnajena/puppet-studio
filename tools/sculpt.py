"""Small sculpting kit for tools/make_real3d.py: shapes as distance fields, turned into smooth meshes, and a GLB writer.

Needs numpy and torch (both are in the .venv once the natural voices are set up). Everything is made from formulas, no files are read.
"""
import json
import math
import struct

import numpy as np
import torch

DEV = "cuda" if torch.cuda.is_available() else "cpu"
T = lambda v: torch.tensor(v, dtype=torch.float32, device=DEV)


# ---------- shapes: each takes points (N, 3) and gives the distance to the surface, negative inside ----------
def length(v):
    return torch.sqrt((v * v).sum(-1) + 1e-12)


def ball(p, c, r):
    return length(p - T(c)) - r


def egg(p, c, r):
    q = p - T(c)
    k0, k1 = length(q / T(r)), length(q / (T(r) * T(r)))
    return k0 * (k0 - 1) / k1


def stick(p, a, b, ra, rb=None):
    rb = ra if rb is None else rb
    a, b = T(a), T(b)
    ab = b - a
    t = (((p - a) * ab).sum(-1) / (ab * ab).sum()).clamp(0, 1)
    return length(p - a - t[:, None] * ab) - (ra + (rb - ra) * t)


def path(p, pts, rs, k=0.0):
    d = None
    for i in range(len(pts) - 1):
        s = stick(p, pts[i], pts[i + 1], rs[i], rs[i + 1])
        d = s if d is None else join(d, s, k) if k else torch.minimum(d, s)
    return d


def box(p, c, h, r=0.0):
    q = (p - T(c)).abs() - (T(h) - r)
    return length(q.clamp(min=0)) + q.max(-1).values.clamp(max=0) - r


def tube(p, c, r, half, axis=0, rnd=0.0):
    """A cylinder along an axis."""
    q = p - T(c)
    o = [i for i in range(3) if i != axis]
    a = torch.sqrt(q[:, o[0]] ** 2 + q[:, o[1]] ** 2) - r + rnd
    b = q[:, axis].abs() - half + rnd
    return torch.minimum(torch.maximum(a, b), T(0.)) + torch.sqrt(a.clamp(min=0) ** 2 + b.clamp(min=0) ** 2) - rnd


def ring(p, c, R, r, axis=1):
    q = p - T(c)
    o = [i for i in range(3) if i != axis]
    return torch.sqrt((torch.sqrt(q[:, o[0]] ** 2 + q[:, o[1]] ** 2) - R) ** 2 + q[:, axis] ** 2) - r


def rings(p, rows, k=3.0):
    """An upright body: rows of (height, half width, half depth, middle z), smooth in between."""
    y = p[:, 1]
    ys = np.array([r[0] for r in rows])
    grid = np.linspace(ys[0], ys[-1], 256)
    from scipy.interpolate import PchipInterpolator
    tab = T(np.stack([PchipInterpolator(ys, [r[i] for r in rows])(grid) for i in (1, 2, 3)], -1).tolist())
    u = ((y - ys[0]) / (ys[-1] - ys[0]) * 255).clamp(0, 254.999)
    i = u.long()
    f = (u - i)[:, None]
    a = tab[i] * (1 - f) + tab[i + 1] * f
    x, z = p[:, 0], p[:, 2] - a[:, 2]
    e = torch.sqrt((x / a[:, 0]) ** 2 + (z / a[:, 1]) ** 2 + 1e-9)
    d = (e - 1) * torch.minimum(a[:, 0], a[:, 1]) * .85
    return torch.maximum(d, torch.maximum(ys[0] - y, y - ys[-1]))


def join(a, b, k):
    h = (k - (a - b).abs()).clamp(min=0) / k
    return torch.minimum(a, b) - h * h * k * .25


def cut(a, b, k=0.0):
    """a without b."""
    if not k:
        return torch.maximum(a, -b)
    return -join(-a, b, k)


def both(a, b, k=0.0):
    return torch.maximum(a, b) if not k else -join(-a, -b, k)


def step(a, b, x):
    t = ((x - a) / (b - a)).clamp(0, 1)
    return t * t * (3 - 2 * t)


def noise(p, f=1.0, seed=0.0):
    """Soft noise, about -1 to 1, from a few turned waves."""
    q = p * f + seed
    x, y, z = q[:, 0], q[:, 1], q[:, 2]
    return (torch.sin(x * 1.7 + 2.1 * torch.sin(y * 1.3 + z * .7)) + torch.sin(y * 1.9 + 1.7 * torch.sin(z * 1.1 - x * .9)) + torch.sin(z * 1.6 + 1.9 * torch.sin(x * 1.2 + y * .8))) / 3


# ---------- from a shape to a mesh ----------
def axis(*parts):
    """Places of the grid along one axis: (from, to, step), (to, step) ... so the face can be finer than the back of the head."""
    a, out = parts[0][0], []
    for q in parts:
        b, s = q[-2], q[-1]
        n = max(1, round((b - a) / s))
        out += list(np.linspace(a, b, n, endpoint=False))
        a = b
    return np.array(out + [a])


def even(lo, hi, s):
    return [axis((a, b, s)) for a, b in zip(lo, hi)]


def field(sdf, p, n=2_000_000):
    return torch.cat([sdf(c) for c in p.split(n)])


def grad(sdf, p, e):
    g = [field(sdf, p + T([e if i == k else 0. for i in range(3)])) - field(sdf, p - T([e if i == k else 0. for i in range(3)])) for k in range(3)]
    g = torch.stack(g, -1)
    return g / (length(g)[:, None] + 1e-9)


def mesh(sdf, axes, tight=3, e=.0015):
    """Surface nets: one point in every cell the surface goes through, pulled onto the surface. Gives points, normals, triangles."""
    X = [T(a.tolist()) for a in axes]
    g = torch.stack(torch.meshgrid(*X, indexing="ij"), -1).reshape(-1, 3)
    d = field(sdf, g).reshape([len(a) for a in axes])
    s = d < 0
    nx, ny, nz = [len(a) - 1 for a in axes]
    c = torch.zeros((nx, ny, nz), dtype=torch.int8, device=DEV)
    for i in (0, 1):
        for j in (0, 1):
            for k in (0, 1):
                c += s[i:nx + i, j:ny + j, k:nz + k].to(torch.int8)
    on = (c > 0) & (c < 8)
    idx = torch.full(on.shape, -1, dtype=torch.long, device=DEV)
    idx[on] = torch.arange(int(on.sum()), device=DEV)
    cell = on.nonzero()
    at = torch.zeros((len(cell), 3), device=DEV)
    num = torch.zeros(len(cell), device=DEV)
    G = g.reshape(*d.shape, 3)
    for ax in range(3):
        for u in (0, 1):
            for v in (0, 1):
                o = [u, v]
                o.insert(ax, 0)
                a = cell + torch.tensor(o, device=DEV)
                o[ax] = 1
                b = cell + torch.tensor(o, device=DEV)
                da, db = d[a[:, 0], a[:, 1], a[:, 2]], d[b[:, 0], b[:, 1], b[:, 2]]
                hit = (da < 0) != (db < 0)
                t = (da / (da - db + 1e-12)).clamp(0, 1)[:, None]
                q = G[a[:, 0], a[:, 1], a[:, 2]] * (1 - t) + G[b[:, 0], b[:, 1], b[:, 2]] * t
                at += q * hit[:, None]
                num += hit
    at /= num[:, None]
    tri = []
    for ax in range(3):
        o = [i for i in range(3) if i != ax]
        sl = [slice(1, -1)] * 3
        sl[ax] = slice(None)
        lo, hi = [slice(None)] * 3, [slice(None)] * 3
        lo[ax], hi[ax] = slice(0, -1), slice(1, None)
        A, B = s[tuple(lo)], s[tuple(hi)]
        cr = (A != B)
        m = torch.zeros_like(cr)
        m[tuple(sl)] = True
        cr &= m
        e0 = cr.nonzero()
        flip = A[e0[:, 0], e0[:, 1], e0[:, 2]]
        def at_(du, dv):
            z = e0.clone()
            z[:, o[0]] -= du
            z[:, o[1]] -= dv
            return idx[z[:, 0], z[:, 1], z[:, 2]]
        q = [at_(1, 1), at_(0, 1), at_(0, 0), at_(1, 0)]
        if ax == 1:
            flip = ~flip
        for a, b, c_ in ((0, 1, 2), (0, 2, 3)):
            t = torch.stack([q[a], torch.where(flip, q[b], q[c_]), torch.where(flip, q[c_], q[b])], -1)
            tri.append(t)
    tri = torch.cat(tri)
    for _ in range(tight):
        at = at - (field(sdf, at).clamp(-.01, .01) * .9)[:, None] * grad(sdf, at, e)
    return at, grad(sdf, at, e * 1.4), tri


def shade(sdf, p, n, reach=.05, power=1.0):
    """How open to the sky each point is (1 open, 0 closed in), for soft dark creases."""
    o, w = torch.zeros(len(p), device=DEV), 0
    for i, f in enumerate((.12, .3, .6, 1.)):
        h = reach * f
        k = .75 ** i
        o += k * ((h - field(sdf, p + n * h)) / h).clamp(0, 1)
        w += k
    return (1 - o / w * .95).clamp(.12, 1) ** power


def sweep(pts, rad, seg=10, closed=False):
    """A round wire along points. rad is one number or one per point."""
    P = np.array(pts, float)
    n = len(P)
    R = np.full(n, rad) if np.isscalar(rad) else np.array(rad, float)
    tg = (np.roll(P, -1, 0) - np.roll(P, 1, 0)) if closed else np.gradient(P, axis=0)
    tg /= np.linalg.norm(tg, axis=1)[:, None] + 1e-9
    up = np.array([0, 0, 1.]) if abs(tg[0][2]) < .8 else np.array([0, 1., 0])
    V, N = [], []
    for i in range(n):
        u = np.cross(tg[i], up)
        u /= np.linalg.norm(u) + 1e-9
        up = np.cross(u, tg[i])
        for k in range(seg):
            a = 2 * math.pi * k / seg
            d = u * math.cos(a) + up * math.sin(a)
            V.append(P[i] + d * R[i])
            N.append(d)
    F = []
    for i in range(n if closed else n - 1):
        j = (i + 1) % n
        for k in range(seg):
            l = (k + 1) % seg
            F += [(i * seg + k, j * seg + l, i * seg + l), (i * seg + k, j * seg + k, j * seg + l)]
    return T(np.array(V).tolist()), T(np.array(N).tolist()), torch.tensor(F, device=DEV)


def orb(c, r, seg=48, rows=32, pole=2):
    """A ball with its pole to the front, so rings around the iris stay round."""
    V, N, F = [], [], []
    for i in range(rows + 1):
        t = math.pi * (i / rows) ** 1.25
        for k in range(seg):
            a = 2 * math.pi * k / seg
            d = (math.sin(t) * math.cos(a), math.sin(t) * math.sin(a), math.cos(t))
            N.append(d)
            V.append([c[j] + r * d[j] for j in range(3)])
    for i in range(rows):
        for k in range(seg):
            l = (k + 1) % seg
            a, b, e, f = i * seg + k, i * seg + l, (i + 1) * seg + k, (i + 1) * seg + l
            F += [(a, e, f), (a, f, b)]
    return T(V), T(N), torch.tensor(F, device=DEV)


# ---------- file ----------
def lin(h):
    return [(int(h[i:i + 2], 16) / 255) ** 2.2 for i in (1, 3, 5)]


def write(out, name, parts, mats, bones, morphs, note):
    """parts: dicts with p, n, tri, mat, and maybe c (colour), j + w (bones), m ({morph: moved}), node (for loose pieces, with its middle)."""
    data, views, acc = bytearray(), [], []

    def put(a, kind, target=None, box_=False):
        while len(data) % 4:
            data.append(0)
        ct = {"float32": 5126, "uint8": 5121, "uint32": 5125, "uint16": 5123, "int16": 5122, "int8": 5120}[str(a.dtype)]
        size = a.itemsize * (a.shape[1] if a.ndim > 1 else 1)
        gap = -size % 4 if target == 34962 else 0  # every point must start at a multiple of four
        raw = (np.concatenate([a, np.zeros((len(a), gap // a.itemsize), a.dtype)], 1) if gap else a).tobytes()
        views.append({"buffer": 0, "byteOffset": len(data), "byteLength": len(raw), **({"byteStride": size + gap} if gap else {}), **({"target": target} if target else {})})
        data.extend(raw)
        x = {"bufferView": len(views) - 1, "componentType": ct, "count": a.size if kind == "SCALAR" else len(a), "type": kind}
        if ct == 5121 and kind == "VEC4" and target == 1:
            pass
        if box_:
            x["min"], x["max"] = a.min(0).tolist(), a.max(0).tolist()
        acc.append(x)
        return len(acc) - 1

    def small(t, bits, **k):
        """Numbers from -1 to 1 as short whole numbers: much smaller files, and finer than the eye can see."""
        top = 2 ** (bits - 1) - 1
        i = put((t.detach().clamp(-1, 1) * top).round().cpu().numpy().astype(f"int{bits}"), "VEC3", 34962, **k)
        acc[i]["normalized"] = True
        return i

    f = lambda t: t.detach().cpu().numpy().astype("float32")
    names = list(bones or {})
    used, prims, loose = [], {"Body": [], "Face": []}, {}
    total = 0
    for q in parts:
        if q["mat"] not in used:
            used.append(q["mat"])
        mid = T(q["node"][1]) if "node" in q else 0
        at = {"POSITION": put(f(q["p"] - mid), "VEC3", 34962, True), "NORMAL": small(q["n"], 8)}
        if "c" in q:
            col = (q["c"].clamp(0, 1) * 255).round().to(torch.uint8).cpu().numpy()
            at["COLOR_0"] = put(np.concatenate([col, np.full((len(col), 1), 255, "uint8")], 1), "VEC4", 34962)
            acc[-1]["normalized"] = True
        if bones and "w" in q:
            w = q["w"]
            top = w.topk(min(4, w.shape[1]), -1)
            ww = top.values / top.values.sum(-1, keepdim=True)
            jj = top.indices.to(torch.uint8).cpu().numpy()
            jj[(ww.cpu().numpy() == 0)] = 0
            at["JOINTS_0"], at["WEIGHTS_0"] = put(jj, "VEC4", 34962), put(f(ww), "VEC4", 34962)
        tri = q["tri"].cpu().numpy().astype("uint32" if len(q["p"]) > 65535 else "uint16")
        total += len(tri)
        pr = {"attributes": at, "indices": put(tri, "SCALAR", 34963), "material": used.index(q["mat"])}
        if q.get("m"):
            pr["targets"] = [{"POSITION": small(q["m"].get(k, torch.zeros_like(q["p"])), 16, box_=True)} for k in morphs]
        if "node" in q:
            loose.setdefault(q["node"][0], (q["node"][1], []))[1].append(pr)
        else:
            prims["Face" if q.get("m") else "Body"].append(pr)
    nodes, skins = [], []
    top = []
    if bones:
        ix = {n: i for i, n in enumerate(names)}
        for n in names:
            p, at = bones[n]
            up = bones[p][1] if p else (0, 0, 0)
            kids = [ix[k] for k in names if bones[k][0] == n]
            nodes.append({"name": "mixamorig:" + n, "translation": [round(a - b, 5) for a, b in zip(at, up)], **({"children": kids} if kids else {})})
        inv = np.array([(1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, -bones[n][1][0], -bones[n][1][1], -bones[n][1][2], 1) for n in names], "float32")
        skins = [{"joints": list(range(len(names))), "skeleton": 0, "inverseBindMatrices": put(inv, "MAT4")}]
        top.append(0)
    meshes = []
    for k, v in prims.items():
        if not v:
            continue
        m = {"name": k, "primitives": v}
        if k == "Face":
            m.update(weights=[0] * len(morphs), extras={"targetNames": morphs})
        meshes.append(m)
        nodes.append({"name": k, "mesh": len(meshes) - 1, **({"skin": 0} if bones else {})})
        top.append(len(nodes) - 1)
    for k, (c, v) in loose.items():
        meshes.append({"name": k, "primitives": v})
        nodes.append({"name": k, "mesh": len(meshes) - 1, "translation": list(c)})
        top.append(len(nodes) - 1)
    nodes.append({"name": name, "children": top})
    ms, ext = [], set()
    for k in used:
        m = dict(mats[k])
        x = {"name": k, "pbrMetallicRoughness": {"baseColorFactor": [*[round(v, 4) for v in lin(m["color"])], m.get("alpha", 1)], "metallicFactor": m.get("metal", 0), "roughnessFactor": m.get("rough", .7)}}
        if m.get("glow"):
            x["emissiveFactor"] = lin(m["glow"])
        if m.get("alpha", 1) < 1:
            x["alphaMode"] = "BLEND"
        if m.get("detail") in ("cloth", "knit"):
            x["doubleSided"] = True
        e = {}
        if m.get("dull"):
            e["KHR_materials_specular"] = {"specularFactor": 0}
        if m.get("coat"):
            e["KHR_materials_clearcoat"] = {"clearcoatFactor": m["coat"], "clearcoatRoughnessFactor": m.get("coat_rough", .05)}
        if m.get("sheen"):
            e["KHR_materials_sheen"] = {"sheenColorFactor": lin(m["sheen"]), "sheenRoughnessFactor": .5}
        if e:
            x["extensions"] = e
            ext |= set(e)
        if m.get("detail"):
            x["extras"] = {"detail": m["detail"]}
        ms.append(x)
    while len(data) % 4:
        data.append(0)
    doc = {"asset": {"version": "2.0", "generator": "Puppet Studio " + note}, "scene": 0, "scenes": [{"nodes": [len(nodes) - 1]}], "nodes": nodes, "meshes": meshes,
           "materials": ms, "accessors": acc, "bufferViews": views, "buffers": [{"byteLength": len(data)}]}
    if skins:
        doc["skins"] = skins
    ext.add("KHR_mesh_quantization")
    doc["extensionsRequired"] = ["KHR_mesh_quantization"]
    if ext:
        doc["extensionsUsed"] = sorted(ext)
    js = json.dumps(doc, separators=(",", ":")).encode()
    js += b" " * (-len(js) % 4)
    with open(out, "wb") as fh:
        fh.write(struct.pack("<4sII", b"glTF", 2, 28 + len(js) + len(data)) + struct.pack("<I4s", len(js), b"JSON") + js + struct.pack("<I4s", len(data), b"BIN\0") + data)
    print(f"{out}: {(len(data) + len(js)) // 1024} KB, {total} triangles")
