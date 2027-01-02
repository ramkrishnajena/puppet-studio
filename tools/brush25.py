"""Brush strokes for the painted pictures: thousands of soft, tapered strokes (fur, grass, leaves, straw) laid on a picture one after the other.
Used by paint25_village.py and paint25_places.py. Needs numpy and numba."""
import numpy as np
from numba import njit


@njit(cache=True, fastmath=True)
def _lay(rgb, a, X, Y, W, prof, C, A, soft, side):
    H, L = a.shape
    n, k = X.shape
    for i in range(n):
        w = W[i]
        x0, x1, y0, y1 = X[i].min() - w - 1, X[i].max() + w + 1, Y[i].min() - w - 1, Y[i].max() + w + 1
        for v in range(max(0, int(y0)), min(H, int(y1) + 2)):
            for u in range(max(0, int(x0)), min(L, int(x1) + 2)):
                best, t, sd = 1e9, 0., 0.
                for j in range(k - 1):
                    ax, ay = X[i, j], Y[i, j]
                    bx, by = X[i, j + 1] - ax, Y[i, j + 1] - ay
                    q = ((u + .5 - ax) * bx + (v + .5 - ay) * by) / (bx * bx + by * by + 1e-6)
                    q = 0. if q < 0 else 1. if q > 1 else q
                    dx, dy = u + .5 - ax - q * bx, v + .5 - ay - q * by
                    d = dx * dx + dy * dy
                    if d < best:
                        best, t, sd = d, (j + q) / (k - 1), dx * -by + dy * bx
                if prof == 0:
                    r = w
                elif prof == 1:
                    r = w * (1 - t * t)
                elif prof == 2:
                    r = w * 2 * np.sqrt(max(0., t * (1 - t)))
                else:
                    r = w * min(1., t * 5 + .2) * (1 - t ** 3)
                d = np.sqrt(best)
                m = .5 + (r - d) / soft
                if m <= 0:
                    continue
                m = min(1., m) * min(1., r * 2.2) * A[i]
                e = 1 + side * (1 if sd > 0 else -1) * min(1., d / (r + .3))
                na = m + a[v, u] * (1 - m)
                for c in range(3):
                    rgb[v, u, c] = (C[i, c] * e * m + rgb[v, u, c] * a[v, u] * (1 - m)) / max(na, 1e-5)
                a[v, u] = na


def lay(rgb, a, x, y, ang, length, width, col, alpha=1., bend=0., prof=3, soft=1.2, side=.12, k=6):
    """rgb (H, W, 3) linear colour and a (H, W) are painted on. Every other value is one number for all or one for each stroke. Pixels; ang 0 goes right, pi/2 goes down."""
    x, y = np.atleast_1d(np.asarray(x, np.float64)), np.atleast_1d(np.asarray(y, np.float64))
    n = len(x)
    f = lambda v: np.broadcast_to(np.asarray(v, np.float64), (n,))
    ang, length, width, alpha, bend = map(f, (ang, length, width, alpha, bend))
    X, Y = np.zeros((n, k)), np.zeros((n, k))
    X[:, 0], Y[:, 0] = x, y
    for j in range(1, k):
        g = ang + bend * (j - .5) / (k - 1)
        X[:, j], Y[:, j] = X[:, j - 1] + np.cos(g) * length / (k - 1), Y[:, j - 1] + np.sin(g) * length / (k - 1)
    _lay(rgb, a, X, Y, width.copy(), prof, np.broadcast_to(np.asarray(col, np.float64), (n, 3)).copy(), alpha.copy(), float(soft), float(side))
