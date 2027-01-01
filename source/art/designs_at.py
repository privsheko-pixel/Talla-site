"""Invitation background, part AT: «رسم بالرمل», a sand painting glowing on a light table (Saudi; engagement, henna).

At Gulf engagements and henna nights a sand artist often performs on a lit glass table: a story is drawn in sand with
the fingers and the light coming up through the glass makes it glow. This card is such a painting, photographed
straight down onto the table. Across the top a night sky is laid in a thin, even veil of sand that glows a dim amber,
spread with the flat of the hand so it keeps the faint streaks and arcs of the sweeps; a crescent moon has been wiped
out of it with a fingertip (bright, with a soft thinned halo round it and a little heap of pushed-aside sand along its
edge), stars are poked through as pinpricks and fingertip dots, a few of the brighter ones flicked into four points,
and a falcon glides across in thicker, darker sand. Lower down the sky thins into a wide calm glow near the horizon,
almost bare glass, clean for the words. The bottom is the drawn scene in thick, confident sand: rolling dunes in layers,
the far ones thin and honey-coloured, the near ones so thick they are nearly black, combed with finger-swept wind
lines that let the light through as fine amber threads, and a fan of sweeps in one corner; a Najdi mud-brick palace in the manner of old Diriyah on the
middle dunes, stepped walls and tall battered towers with rows of pointed crenellations, one face of each tower
scraped thinner than the other, and small triangular windows, slits and an open door wiped clean so they glow; date
palms on the near dunes, their trunks notched with the fingernail and their fronds drawn as quick sweeps of leaflets,
with a bunch or two of dates; a line of footprints leading in over the near dune toward the palace.

How it is drawn. Everything is one field of sand thickness over the glass, worked at RAML_SS times the card's size
(Sand). Silhouettes are laid from far to near as antialiased polygons (each layer covers what is behind it), with
their own thickness and gradients (thinner at a dune's crest, thinner on a tower's lit face), so depth reads the way a
sand artist builds it, by how much light gets through. A finger stroke (Sand.groove) follows a path with a tapering
width and pressure: it clears that fraction of the sand from a furrow with a Gaussian section and heaps the moved sand
in two low ridges along its flanks; the nearest point of the path for each pixel in a band round it comes from a k-d
tree. Dots, pinpricks and wiped shapes (with a rim of pushed sand) work the same way. Then a fine organic wobble,
grain at two scales (stronger where the sand is thin, where the grains stand apart) and a few loose grains on bare
glass. The light table shines warm white, brighter in the middle, through the sand with Beer-Lambert absorption that
takes blue far more than red, so thin sand goes gold and honey, thicker amber and umber, thick sand almost black; a
little room light falls on the sand from above and catches the ridges and the grains; bright parts bloom a little as
in a photograph, and the highlights roll off to cream. Seeded throughout. RAML_SS=1 gives a quick look (RAML_T=1 prints
how long each part takes)."""
import os
import time
import numpy as np
import cv2
from scipy.spatial import cKDTree
from kit import H, W, F, fbm, blur, rng, finish

SS = int(os.environ.get('RAML_SS', '2'))          # working scale of the sand field (1 for a quick look)
DBG = os.environ.get('RAML_T', '') == '1'         # print how long each part takes

K_ABS = np.array([0.70, 1.20, 2.20], F)            # absorption per unit of sand thickness (r, g, b): blue goes first
LAMP = np.array([1.22, 1.08, 0.86], F)            # the light table, warm white
SAND = np.array([0.80, 0.62, 0.42], F)            # the sand's own colour in the room light
ROOM = 0.05                                       # room light falling on the sand from above
TOP = np.array([-0.45, -0.55, 0.70], F)           # its direction (up and to the left)
TOP = TOP / np.linalg.norm(TOP)


def tick(msg, t0=[None]):
    if DBG:
        now = time.time()
        if t0[0] is not None:
            print(f'  {msg}: {now - t0[0]:.1f}s', flush=True)
        t0[0] = now


def rt_ss(a, b, x):
    t = np.clip((np.asarray(x, F) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def rt_curve(pts, n=16):
    """Catmull-Rom curve through points."""
    P_ = np.asarray(pts, F)
    Q = np.vstack([2 * P_[0] - P_[1], P_, 2 * P_[-1] - P_[-2]])
    out = []
    for i in range(1, len(Q) - 2):
        for t in np.linspace(0, 1, n, endpoint=False):
            t2, t3 = t * t, t * t * t
            out.append(0.5 * ((2 * Q[i]) + (-Q[i - 1] + Q[i + 1]) * t + (2 * Q[i - 1] - 5 * Q[i] + 4 * Q[i + 1] - Q[i + 2]) * t2
                              + (-Q[i - 1] + 3 * Q[i] - 3 * Q[i + 1] + Q[i + 2]) * t3))
    out.append(P_[-1])
    return np.array(out, F)


def rt_bez(p0, p1, p2, p3, n=40):
    t = np.linspace(0, 1, n, dtype=F)[:, None]
    p = [np.asarray(v, F) for v in (p0, p1, p2, p3)]
    return (1 - t) ** 3 * p[0] + 3 * (1 - t) ** 2 * t * p[1] + 3 * (1 - t) * t * t * p[2] + t ** 3 * p[3]


def rt_resample(P, step):
    """Points every `step` along a polyline, with their arc-length fraction."""
    P = np.asarray(P, np.float64)
    seg = np.hypot(*np.diff(P, axis=0).T)
    cum = np.concatenate([[0.0], np.cumsum(seg)])
    L = cum[-1]
    n = max(2, int(np.ceil(L / max(step, 1e-3))) + 1)
    s = np.linspace(0, L, n)
    out = np.stack([np.interp(s, cum, P[:, 0]), np.interp(s, cum, P[:, 1])], 1)
    return out.astype(F), (s / max(L, 1e-6)).astype(F)


def rt_ridge(base, bumps):
    """A dune line y(x): a base level lifted by skewed Gaussian crests (centre, height, spread, skew)."""
    def f(x):
        x = np.asarray(x, F)
        y = np.full(x.shape, base, F)
        for c, h, s, sk in bumps:
            z = (x - c) / s
            z = np.where(z < 0, z * (1 + sk), z * (1 - sk))
            y = y - h * np.exp(-z * z)
        return y
    return f


class Sand:
    """The sand on the glass: a thickness field at S times the card's size. Shapes and strokes are given in card px."""

    def __init__(self, S, seed):
        self.S = S
        self.h, self.w = H * S, W * S
        self.t = np.zeros((self.h, self.w), F)
        self.r = rng(seed)
        self.oy = 0.0            # where the part being drawn sits, moved down this many card px

    def box(self, x0, y0, x1, y1, pad):
        S = self.S
        y0, y1 = y0 + self.oy, y1 + self.oy
        a = max(0, int(np.floor((y0 - pad) * S)))
        b = min(self.h, int(np.ceil((y1 + pad) * S)) + 1)
        c = max(0, int(np.floor((x0 - pad) * S)))
        d = min(self.w, int(np.ceil((x1 + pad) * S)) + 1)
        return slice(a, b), slice(c, d)

    def coords(self, sl):
        ys, xs = sl
        y = (np.arange(ys.start, ys.stop, dtype=F) + 0.5) / self.S - self.oy
        x = (np.arange(xs.start, xs.stop, dtype=F) + 0.5) / self.S
        return np.meshgrid(x, y)

    def shape(self, polys, soft=0.5, pad=3):
        """Antialiased coverage of polygons in a crop of the field: (mask, slices)."""
        allp = np.concatenate([np.asarray(p, F).reshape(-1, 2) for p in polys])
        sl = self.box(allp[:, 0].min(), allp[:, 1].min(), allp[:, 0].max(), allp[:, 1].max(), pad + 3 * soft)
        ys, xs = sl
        if ys.stop <= ys.start or xs.stop <= xs.start:
            return None, sl
        m = np.zeros((ys.stop - ys.start, xs.stop - xs.start), np.uint8)
        sh = 3
        for p in polys:
            q = (np.asarray(p, np.float64).reshape(-1, 2) + (0.0, self.oy)) * self.S
            q[:, 0] -= xs.start
            q[:, 1] -= ys.start
            cv2.fillPoly(m, [np.round(q * (1 << sh)).astype(np.int32)], 255, cv2.LINE_AA, sh)
        m = m.astype(F) / 255
        if soft > 0:
            m = blur(m, soft * self.S)
        return m, sl

    def lay(self, polys, thick, soft=0.5, grad=None, mode='over'):
        """Lay sand in the polygons: 'over' covers what is there, 'add' heaps on top, 'wipe' clears `thick` of it."""
        m, sl = self.shape(polys, soft)
        if m is None:
            return None, sl
        T = self.t[sl]
        v = thick
        if grad is not None:
            X, Y = self.coords(sl)
            v = thick * grad(X, Y)
        if mode == 'over':
            T[...] = T * (1 - m) + v * m
        elif mode == 'add':
            T[...] = T + v * m
        elif mode == 'wipe':
            T[...] = T * (1 - v * m)
        return m, sl

    def rim(self, m, sl, amount=0.35, off=1.6, width=1.3, inner=False):
        """The little heap of sand pushed aside along the edge of a wiped shape."""
        S = self.S
        T = self.t[sl]
        out = (m < 0.5).astype(np.uint8)
        d = cv2.distanceTransform(out, cv2.DIST_L2, 5) / S
        Tl = blur(T, 3 * S)
        dep = amount * np.exp(-((d - off) / width) ** 2) * (d > 0)
        if inner:
            din = cv2.distanceTransform(1 - out, cv2.DIST_L2, 5) / S
            dep = dep + 0.5 * amount * np.exp(-((din - off) / width) ** 2) * (din > 0) * (m > 0.5)
        T[...] = T + dep * Tl

    def groove(self, pts, w, press=0.95, ridge=0.42, taper=(0.15, 0.3), wmin=0.3, pmin=0.35):
        """A finger drawn along pts: clears `press` of the sand in a furrow of half-width ~w (card px) and heaps the
        moved sand in two low ridges along its flanks; width and pressure taper at both ends."""
        S = self.S
        P = (np.asarray(pts, F).reshape(-1, 2) + np.array([0.0, self.oy], F)) * S
        if len(P) > 1:
            P, tt = rt_resample(P, max(0.5, 0.3 * w * S))
        else:
            tt = np.zeros(1, F)
        env = np.ones_like(tt)
        a, b = taper
        if len(P) > 1:
            if a > 0:
                env = env * rt_ss(0, a, tt)
            if b > 0:
                env = env * rt_ss(0, b, 1 - tt)
        ws = w * S * (wmin + (1 - wmin) * env)
        ps = press * (pmin + (1 - pmin) * env)
        R = 3.0 * float(ws.max()) + 2
        x0, y0 = P.min(0) / S
        x1, y1 = P.max(0) / S
        sl = self.box(x0, y0 - self.oy, x1, y1 - self.oy, R / S + 1)
        ys, xs = sl
        if ys.stop <= ys.start or xs.stop <= xs.start:
            return
        band = np.zeros((ys.stop - ys.start, xs.stop - xs.start), np.uint8)
        Q = P - np.array([xs.start, ys.start], F)
        if len(Q) > 1:
            cv2.polylines(band, [np.round(Q).astype(np.int32)], False, 1, int(2 * R + 3))
        else:
            cv2.circle(band, (int(round(Q[0, 0])), int(round(Q[0, 1]))), int(R + 2), 1, -1)
        iy, ix = np.nonzero(band)
        if len(iy) == 0:
            return
        d, i = cKDTree(Q).query(np.c_[ix + 0.5, iy + 0.5])
        u = (d / ws[i]).astype(F)
        cut = ps[i] * np.exp(-u * u)
        heap = ridge * ps[i] * np.exp(-((u - 1.55) / 0.55) ** 2)
        T = self.t[sl]
        Tl = blur(T, max(1.0, 0.8 * float(ws.max())))
        T[iy, ix] = T[iy, ix] * (1 - cut) + heap * Tl[iy, ix]

    def dot(self, x, y, r, press=0.95, ridge=0.45):
        self.groove([(x, y)], r, press, ridge)


# ------------------------------------------------------------------ the sky
def rt_sky(sand, seed):
    """A thin even veil laid with the flat of the hand: dim amber at the top, thinning into an almost bare glow over
    the horizon, with the faint streaks and arcs of the sweeps."""
    S, h, w = sand.S, sand.h, sand.w
    y = (np.arange(h, dtype=F) + 0.5) / S
    ky = [0, 90, 195, 272, 330, 380, 428, 478, 555, 900, 1120, 1600]
    kt = [1.00, 0.95, 0.80, 0.60, 0.40, 0.24, 0.13, 0.07, 0.042, 0.032, 0.038, 0.05]
    prof = np.interp(y, ky, kt).astype(F)
    prof = cv2.GaussianBlur(prof[:, None], (1, int(60 * S) * 2 + 1), 18 * S)[:, 0]
    # hand sweeps: horizontal streaks bent into wide arcs
    hs, ws_ = max(8, h // 3), max(8, w // 14)
    st = fbm(hs, ws_, 10, 4, seed + 1)
    st = cv2.resize(st, (w, h + int(140 * S)), interpolation=cv2.INTER_CUBIC)
    X = (np.arange(w, dtype=F) + 0.5)[None, :].repeat(h, 0)
    Yg = (np.arange(h, dtype=F) + 0.5)[:, None].repeat(w, 1)
    bend = ((X / S - 450) ** 2 / 2600.0) * S
    st = cv2.remap(st, X, (Yg + bend).astype(F), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    broad = fbm(h, w, 3, 3, seed + 2)
    var = (1 + 0.24 * (st - 0.5) * 2) * (1 + 0.10 * (broad - 0.5) * 2)
    sand.t[...] = prof[:, None] * var
    del st, broad, X, Yg, bend
    r = sand.r
    # a few wide sweeps with the side of the hand where the veil thins
    for k in range(6):
        y0 = 300 + 34 * k + r.uniform(-10, 10)
        xa, xb = r.uniform(40, 260), r.uniform(560, 860)
        xs = np.linspace(xa, xb, 30)
        ys = y0 + (xs - 450) ** 2 / r.uniform(2400, 3600) + r.uniform(-12, 12) * np.sin((xs - xa) / (xb - xa) * np.pi)
        sand.groove(np.c_[xs, ys], r.uniform(10, 18), press=r.uniform(0.10, 0.22), ridge=0.35, taper=(0.3, 0.3))


def rt_moon(sand, cx, cy, R):
    """The crescent wiped out with a fingertip, a soft thinned halo round it and a heap along its edge."""
    sl = sand.box(cx - 3.4 * R, cy - 3.4 * R, cx + 3.4 * R, cy + 3.4 * R, 2)
    X, Y = sand.coords(sl)
    d = np.hypot(X - cx, Y - cy)
    T = sand.t[sl]
    T[...] = T * (1 - 0.42 * np.exp(-np.maximum(d - 0.9 * R, 0) / (0.75 * R)) * rt_ss(0.0, 0.5 * R, d))
    ox, oy = cx + 0.40 * R, cy - 0.22 * R
    disk = lambda a, b, rr, n=120: [(a + rr * np.cos(t), b + rr * np.sin(t)) for t in np.linspace(0, 2 * np.pi, n, endpoint=False)]  # noqa: E731
    m1, sl1 = sand.shape([disk(cx, cy, R)], soft=0.35)
    X1, Y1 = sand.coords(sl1)
    cut = np.hypot(X1 - ox, Y1 - oy) / (0.86 * R)
    m = m1 * rt_ss(0.98, 1.03, cut)
    T1 = sand.t[sl1]
    T1[...] = T1 * (1 - 0.975 * m)
    sand.rim(m, sl1, amount=0.55, off=1.5, width=1.4)
    # a faint second pass of the fingertip inside, a little less clean
    T1[...] = T1 * (1 - 0.6 * m * rt_ss(0.3, 1.0, fbm(*m.shape, 8, 2, 77)))


def rt_stars(sand, seed, moon, avoid):
    r = rng(seed)
    mx, my, mr = moon
    pts = []
    while len(pts) < 96:
        x, y = r.uniform(30, 870), r.uniform(24, 400)
        if np.hypot(x - mx, y - my) < mr + 28 or any(np.hypot(x - a, y - b) < rr for a, b, rr in avoid):
            continue
        if y > 340 and r.random() < 0.6:
            continue
        pts.append((x, y))
    for i, (x, y) in enumerate(pts):
        k = r.random()
        if k < 0.58:
            sand.dot(x, y, r.uniform(0.9, 1.5), press=r.uniform(0.8, 0.97), ridge=0.35)
        elif k < 0.88:
            sand.dot(x, y, r.uniform(1.9, 2.8), press=r.uniform(0.88, 0.98), ridge=0.5)
        else:
            sand.dot(x, y, r.uniform(2.8, 3.4), press=0.98, ridge=0.5)
            L = r.uniform(10, 14)
            for a in (0, np.pi / 2):
                c, s = np.cos(a), np.sin(a)
                sand.groove([(x - L * c, y - L * s), (x + L * c, y + L * s)], 1.0, press=0.8, ridge=0.3, taper=(0.5, 0.5), wmin=0.12)


def rt_falcon(sand, cx, cy, ang, sc, thick):
    """A falcon gliding, seen from below: long pointed swept wings, a narrow fanned tail."""
    lead = rt_curve([(14, 5), (15, 17), (14, 29), (4, 44), (-16, 64)], 8)             # out to the wrist, swept back to the tip
    trail = rt_curve([(-16, 64), (-11, 50), (-11, 40), (-14, 28), (-12, 15), (-9, 5)], 8)  # the hand, then the secondaries
    body = [(31, 0), (30, -3.0), (27, -5.0), (22, -6.2), (14, -7.4), (6, -8.0), (-4, -7.0), (-12, -5.2), (-15, -4.4),
            (-32, -6.8), (-34.5, -3.5), (-35, 0), (-34.5, 3.5), (-32, 6.8), (-15, 4.4), (-12, 5.2), (-4, 7.0), (6, 8.0),
            (14, 7.4), (22, 6.2), (27, 5.0), (30, 3.0)]
    polys = [np.array(body, F)]
    for sgn, fore in ((1, 1.0), (-1, 0.8)):                                          # the far wing foreshortened
        wpts = np.vstack([lead, trail]) * np.array([1, sgn * fore], F)
        polys.append(wpts)
    c, s = np.cos(ang), np.sin(ang)
    Rm = np.array([[c, -s], [s, c]], F)
    polys = [(p @ Rm.T) * sc + np.array([cx, cy], F) for p in polys]
    sand.lay(polys, thick, soft=0.45)
    # the primaries drawn apart with a fingernail at each tip
    for sgn in (1, -1):
        fore = 1.0 if sgn > 0 else 0.8
        for k in range(3):
            a = np.array([-5 - 2.4 * k, sgn * fore * (47 + 2.6 * k)], F)
            b = np.array([-12 - 2.6 * k, sgn * fore * (57 + 1.6 * k)], F)
            a, b = (a @ Rm.T) * sc + (cx, cy), (b @ Rm.T) * sc + (cx, cy)
            sand.groove([a, b], 0.55, press=0.75, ridge=0.2, taper=(0.5, 0.1), wmin=0.2)


# ------------------------------------------------------------------ the scene
def rt_dune(sand, f, thick, seed, crest=0.7, band=45.0, lo=-30, hi=930, mod=0.12, slope=0.0, depth=90.0):
    xs = np.linspace(lo, hi, 240)
    poly = np.vstack([np.c_[xs, f(xs)], [[hi, 1630], [lo, 1630]]])
    small = fbm(64, 36, 3, 3, seed)

    def grad(X, Y):
        fy = f(X)
        g = crest + (1 - crest) * rt_ss(0, band, Y - fy)
        mm = cv2.resize(small, (X.shape[1], X.shape[0]), interpolation=cv2.INTER_CUBIC) if mod else 0.5
        g = g * (1 + mod * (mm - 0.5) * 2)
        if slope:
            fp = (f(X + 1.0) - f(X - 1.0)) * 0.5            # > 0 on the lee side of a crest
            g = g * (1 + slope * np.tanh(fp * 4.0) * np.exp(-np.maximum(Y - fy, 0) / depth))
        return g
    sand.lay([poly], thick, soft=0.55, grad=grad)
    # sand heaped up along the silhouette where the finger pushed it into shape
    rt_edge_heap(sand, f, lo, hi, 0.22)


def rt_edge_heap(sand, f, xa, xb, amt, off=1.2, width=1.6):
    """A thin dark line of heaped sand along a dune's silhouette."""
    xs = np.linspace(xa, xb, 200)
    ys = f(xs)
    sl = sand.box(xa, ys.min() - 6, xb, ys.max() + 8, 2)
    X, Y = sand.coords(sl)
    d = Y - f(X)
    T = sand.t[sl]
    T[...] = T * (1 + amt * np.exp(-((d - off) / width) ** 2))


def rt_wind(sand, f, xa, xb, offs, seed, w=(1.1, 1.9), press=(0.5, 0.88), wobble=3.0, wide=0):
    """Finger-swept wind lines following a dune's shape, and a few wide soft sweeps of the flat of the finger."""
    r = rng(seed)
    for k in range(wide):
        o = r.uniform(12, 40)
        x0, x1 = xa + r.uniform(0, 0.4) * (xb - xa), xb - r.uniform(0, 0.4) * (xb - xa)
        xs = np.linspace(x0, x1, 40)
        ys = f(xs) + o + 4 * np.sin(np.linspace(0, np.pi, 40))
        sand.groove(np.c_[xs, ys], r.uniform(4.0, 6.0), press=r.uniform(0.28, 0.42), ridge=0.4, taper=(0.3, 0.4), wmin=0.4)
    for o0, o1 in offs:
        x0 = xa + r.uniform(0, 0.25) * (xb - xa)
        x1 = xb - r.uniform(0, 0.25) * (xb - xa)
        xs = np.linspace(x0, x1, 48)
        t = (xs - x0) / (x1 - x0)
        ys = f(xs) + o0 + (o1 - o0) * t + wobble * np.sin(t * np.pi * r.uniform(0.8, 2.0) + r.uniform(0, 6))
        if r.random() < 0.5:
            xs, ys = xs[::-1], ys[::-1]
        sand.groove(np.c_[xs, ys], r.uniform(*w), press=r.uniform(*press), ridge=0.45, taper=(r.uniform(0.08, 0.25), r.uniform(0.2, 0.45)))


def rt_block(x0, x1, yt, yb, batter=0.05):
    dx = batter * (yb - yt)
    return [(x0 - dx, yb), (x0, yt), (x1, yt), (x1 + dx, yb)]


def rt_merlons(x0, x1, yt, size=10.0, gap=3.0, corner=1.35):
    """Pointed Najdi crenellations along a parapet top, taller at the corners."""
    n = max(2, int(round((x1 - x0 + gap) / (size + gap))))
    wd = (x1 - x0 - gap * (n - 1)) / n
    out = []
    for i in range(n):
        a = x0 + i * (wd + gap)
        hh = size * (corner if i in (0, n - 1) else 1.0)
        out.append([(a, yt + 1.5), (a + wd / 2, yt - hh), (a + wd, yt + 1.5)])
    return out


def rt_tri(cx, cy, s):
    return [(cx - s / 2, cy + s * 0.45), (cx, cy - s * 0.5), (cx + s / 2, cy + s * 0.45)]


def rt_fort(sand, seed):
    """A Najdi mud-brick palace in the manner of old Diriyah: stepped walls, tall battered towers with pointed
    crenellations, triangular windows, slits and a door wiped clean."""
    yb = 1396
    parts = []   # (polygons, thickness, lit-face split x or None)
    # far walls and the left low wall
    parts.append(([rt_block(282, 660, 1284, yb, 0.02)] + rt_merlons(282, 660, 1284, 8.5, 3.0, 1.2), 1.0, None))
    parts.append(([rt_block(232, 300, 1304, yb, 0.03)] + rt_merlons(232, 300, 1304, 8.0, 3.0, 1.3), 1.3, None))
    # right wing, stepped
    parts.append(([rt_block(590, 694, 1270, yb, 0.03)] + rt_merlons(590, 694, 1270, 9.0, 3.0, 1.3), 1.45, None))
    parts.append(([rt_block(690, 742, 1306, yb, 0.03)] + rt_merlons(690, 742, 1306, 8.0, 3.0, 1.3), 1.7, None))
    # middle front wall
    parts.append(([rt_block(368, 512, 1258, yb, 0.02)] + rt_merlons(368, 512, 1258, 9.0, 3.0, 1.25), 1.8, None))
    # left tower and main tower
    parts.append(([rt_block(300, 372, 1212, yb, 0.055)] + rt_merlons(300, 372, 1212, 10.0, 3.2, 1.45), 2.05, 338.0))
    parts.append(([rt_block(506, 596, 1190, yb, 0.055)] + rt_merlons(506, 596, 1190, 11.0, 3.2, 1.45), 2.2, 553.0))
    for polys, th, split in parts:
        if split is None:
            sand.lay(polys, th, soft=0.4)
        else:
            sp = split
            sand.lay(polys, th, soft=0.4, grad=lambda X, Y, sp=sp: 1.0 - 0.36 * rt_ss(sp - 1.5, sp + 1.5, X))
    # a band just under each parapet, pressed in lightly with the side of a finger
    for xa, xb, y in ((300, 372, 1224), (506, 596, 1203), (368, 512, 1270), (590, 694, 1282)):
        sand.groove([(xa + 3, y), (xb - 3, y)], 0.9, press=0.35, ridge=0.35, taper=(0.05, 0.05))
    # windows: rows of little triangles, slits and the door, wiped clean so the light comes through
    wins = []
    for cx in (530, 551, 572):
        wins.append(rt_tri(cx, 1226, 9))
    for cx in (540.5, 561.5):
        wins.append(rt_tri(cx, 1252, 9))
    wins.append(rt_tri(551, 1268, 9))
    for cx in (320, 336, 352):
        wins.append(rt_tri(cx, 1246, 8))
    for cx in np.linspace(386, 494, 7):
        wins.append(rt_tri(cx, 1288, 7))
    for cx in np.linspace(606, 678, 5):
        wins.append(rt_tri(cx, 1297, 7))
    for cx in (704, 728):
        wins.append(rt_tri(cx, 1330, 7))
    wins.append(rt_tri(266, 1328, 7))
    slits = [[(548, 1296), (554, 1296), (554, 1330), (548, 1330)], [(333, 1276), (339, 1276), (339, 1306), (333, 1306)],
             [(632, 1322), (638, 1322), (638, 1348), (632, 1348)]]
    door = [[(428, 1322), (452, 1322), (452, 1400), (428, 1400)]]
    sand.lay(wins + slits, 0.96, soft=0.3, mode='wipe')
    m2, sl2 = sand.lay(door, 0.9, soft=0.35, mode='wipe')
    sand.rim(m2, sl2, amount=0.25, off=1.2, width=1.0)
    # small triangles above the door
    sand.lay([rt_tri(433, 1309, 6), rt_tri(447, 1309, 6)], 0.95, soft=0.3, mode='wipe')


def rt_palm(sand, base, top, L, seed, thick=2.45, nf=13, wt=(9.0, 6.0)):
    """A date palm: a curved trunk notched with the fingernail, a crown of fronds drawn as sweeps of leaflets, dates."""
    r = rng(seed)
    bx, by = base
    tx, ty = top
    c1 = (bx + (tx - bx) * 0.15 + r.uniform(-8, 8), by + (ty - by) * 0.35)
    c2 = (tx - (tx - bx) * 0.25, by + (ty - by) * 0.75)
    spine = rt_bez(base, c1, c2, top, 60)
    tang = np.gradient(spine, axis=0)
    tang /= np.linalg.norm(tang, axis=1, keepdims=True)
    nrm = np.c_[-tang[:, 1], tang[:, 0]]
    tt = np.linspace(0, 1, len(spine), dtype=F)[:, None]
    wd = wt[0] * (1 - tt) + wt[1] * tt
    wd = wd * (1 + 0.10 * np.exp(-((tt - 0.02) / 0.05) ** 2))
    trunk = np.vstack([spine + nrm * wd, (spine - nrm * wd)[::-1]])
    sand.lay([trunk], thick, soft=0.45)
    # leaf-base notches: little chevrons all the way up
    n = int(np.hypot(tx - bx, ty - by) / 8.5)
    for k in range(2, n):
        s = k / n
        i = int(s * (len(spine) - 1))
        p, nv, tv, ww = spine[i], nrm[i], tang[i], float(wd[i, 0])
        a = p + nv * ww * 0.95 - tv * 2.5
        b = p + tv * 1.8 + nv * r.uniform(-1, 1)
        c = p - nv * ww * 0.95 - tv * 2.5
        sand.groove([a, b, c], 0.75, press=r.uniform(0.45, 0.7), ridge=0.35, taper=(0.2, 0.2), wmin=0.4)
    # the crown
    polys = []
    angs = np.linspace(-200, 20, nf) + r.uniform(-6, 6, nf)
    for j, ang in enumerate(angs):
        a = np.radians(ang)
        up = max(0.0, -np.sin(a))          # 1 when the frond starts straight up
        ln = L * r.uniform(0.84, 1.08) * (0.80 + 0.20 * np.cos(a) ** 2)
        d0 = np.array([np.cos(a), np.sin(a)], F)
        sg = np.sign(np.cos(a)) if abs(np.cos(a)) > 0.15 else (1.0 if j % 2 else -1.0)
        p0 = np.array(top, F) + d0 * 4
        droop = ln * (0.30 + 0.42 * (1 - up))
        side = np.array([sg * ln * 0.42 * up, 0], F)
        p1 = p0 + d0 * ln * 0.45
        p2 = p0 + d0 * ln * 0.75 + side * 0.6 + np.array([0, droop * 0.25], F)
        p3 = p0 + d0 * ln * 0.85 + side + np.array([0, droop], F)
        rach = rt_bez(p0, p1, p2, p3, 34)
        tg = np.gradient(rach, axis=0)
        tg /= np.linalg.norm(tg, axis=1, keepdims=True)
        nv = np.c_[-tg[:, 1], tg[:, 0]]
        rw = np.linspace(2.4, 0.5, len(rach))[:, None]
        polys.append(np.vstack([rach + nv * rw, (rach - nv * rw)[::-1]]))
        nl = 22
        for q in range(2, nl):
            s = q / nl
            i = int(s * (len(rach) - 1))
            p, t_, n_ = rach[i], tg[i], nv[i]
            ll = ln * 0.34 * np.sin(np.pi * min(1.0, s * 1.08)) ** 0.55 * (1 - 0.35 * s) * r.uniform(0.85, 1.12)
            for sg in (1, -1):
                dirv = t_ * np.cos(np.radians(38)) + sg * n_ * np.sin(np.radians(38))
                dirv = dirv + np.array([0, 0.55], F)         # leaflets hang
                dirv /= np.linalg.norm(dirv)
                e = p + dirv * ll
                mid = p + dirv * ll * 0.5 + np.array([0, ll * 0.06], F)
                bw = 1.35
                perp = np.array([-dirv[1], dirv[0]], F)
                polys.append(np.array([p + perp * bw, mid + perp * bw * 0.6, e, mid - perp * bw * 0.6, p - perp * bw], F))
    # the heart of the crown
    hub = [(top[0] + 7 * np.cos(t), top[1] + 6 * np.sin(t)) for t in np.linspace(0, 2 * np.pi, 24, endpoint=False)]
    polys.append(np.array(hub, F))
    sand.lay(polys, thick + 0.1, soft=0.35)
    # a bunch or two of dates hanging under the crown
    for k in range(r.integers(1, 3) + 1):
        hx = top[0] + r.uniform(-11, 11)
        hy = top[1] + r.uniform(8, 13)
        dots = []
        for q in range(16):
            px = hx + r.normal(0, 3.2) + (q % 4 - 1.5) * 0.6
            py = hy + abs(r.normal(0, 4.5)) + q * 0.45
            rr = r.uniform(1.5, 2.1)
            dots.append([(px + rr * np.cos(t), py + rr * 1.15 * np.sin(t)) for t in np.linspace(0, 2 * np.pi, 10, endpoint=False)])
        sand.lay(dots, thick, soft=0.3)


def rt_tracks(sand, pts, seed):
    """Footprints leading in over the near dune: fingertip dots, smaller with distance."""
    r = rng(seed)
    P, tt = rt_resample(rt_curve(pts, 12), 17.0)
    tg = np.gradient(P, axis=0)
    tg /= np.linalg.norm(tg, axis=1, keepdims=True) + 1e-6
    for i, (p, t) in enumerate(zip(P, tt)):
        sc = 1.0 - 0.5 * t
        n = np.array([-tg[i, 1], tg[i, 0]], F)
        q = p + n * (5.0 * sc) * (1 if i % 2 else -1)
        sand.groove([q - tg[i] * 2.2 * sc, q + tg[i] * 2.2 * sc], 2.7 * sc, press=r.uniform(0.75, 0.88), ridge=0.55, taper=(0.3, 0.3))


def rt_fan(sand, c, radii, angs, seed):
    """A fan of arcs swept with the fingers from one point, the artist's flourish in the foreground."""
    r = rng(seed)
    for R in radii:
        a0 = np.radians(angs[0] + r.uniform(-4, 6))
        a1 = np.radians(angs[1] + r.uniform(-6, 4))
        t = np.linspace(a0, a1, 40)
        rr = R + r.uniform(-3, 3) + 4 * np.sin(np.linspace(0, np.pi, 40))
        sand.groove(np.c_[c[0] + rr * np.cos(t), c[1] + rr * np.sin(t)], r.uniform(1.2, 1.8), press=r.uniform(0.35, 0.6),
                    ridge=0.45, taper=(0.2, 0.35))


def rt_grains(sand, seed, n):
    """Loose grains fallen on the bare glass."""
    r = rng(seed)
    S = sand.S
    y = r.uniform(0, sand.h - 2, n * 3).astype(int)
    x = r.uniform(0, sand.w - 2, n * 3).astype(int)
    keep = sand.t[y, x] < 0.25
    y, x = y[keep][:n], x[keep][:n]
    v = r.uniform(0.4, 1.6, len(y)).astype(F)
    np.add.at(sand.t, (y, x), v)
    big = r.random(len(y)) < 0.25
    np.add.at(sand.t, (y[big] + 1, x[big]), v[big] * 0.7)
    if S > 1:
        np.add.at(sand.t, (y[big], x[big] + 1), v[big] * 0.6)


def rt_finish_sand(sand, seed):
    """An organic wobble on every edge and stroke, then grain at two scales, stronger where the sand is thin."""
    S, h, w = sand.S, sand.h, sand.w
    dx = (fbm(h // 2, w // 2, 90, 2, seed) - 0.5) * 2.2
    dy = (fbm(h // 2, w // 2, 90, 2, seed + 1) - 0.5) * 2.2
    dx = cv2.resize(dx, (w, h), interpolation=cv2.INTER_LINEAR) * S
    dy = cv2.resize(dy, (w, h), interpolation=cv2.INTER_LINEAR) * S
    X = (np.arange(w, dtype=F))[None, :] + dx
    Y = (np.arange(h, dtype=F))[:, None] + dy
    T = cv2.remap(sand.t, X.astype(F), Y.astype(F), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    del X, Y, dx, dy
    r = rng(seed + 2)
    g = r.standard_normal((h, w), dtype=F)
    g = cv2.GaussianBlur(g, (3, 3), 0.45 * S) * (0.55 + 0.3 * S)                     # single grains
    gc = r.standard_normal((H * 2 // 3, W * 2 // 3), dtype=F)
    g += 0.55 * cv2.resize(gc, (w, h), interpolation=cv2.INTER_LINEAR) * 1.6        # little clusters of grains
    del gc
    clump = fbm(h, w, 260, 2, seed + 3) - 0.5
    amp = 0.18 + 0.50 * np.exp(-T / 0.22)
    T = T * (1 + amp * g) * (1 + 0.22 * clump)
    sand.t = np.maximum(T, 0)


def rt_light(sand, seed):
    """Light from the table through the sand, plus a little room light on its surface. Returns rgb at the card size."""
    S, h, w = sand.S, sand.h, sand.w
    T = sand.t
    y = ((np.arange(h, dtype=F) + 0.5) / S - 860) / 1050
    x = ((np.arange(w, dtype=F) + 0.5) / S - 450) / 560
    e = 1.0 - 0.24 * np.clip(x[None, :] ** 2 + y[:, None] ** 2, 0, 2) ** 1.1
    img = np.empty((h, w, 3), F)
    for c in range(3):
        img[..., c] = e * LAMP[c] * np.exp(-K_ABS[c] * T)
    # the room light on the sand: relief of ridges and grains
    Tb = cv2.GaussianBlur(T, (0, 0), 0.8 * S)
    gx = cv2.Sobel(Tb, cv2.CV_32F, 1, 0, ksize=3) * (S / 8.0) * 2.2
    gy = cv2.Sobel(Tb, cv2.CV_32F, 0, 1, ksize=3) * (S / 8.0) * 2.2
    nz = 1.0 / np.sqrt(1 + gx * gx + gy * gy)
    shade = np.clip((-gx * TOP[0] - gy * TOP[1] + TOP[2]) * nz / TOP[2], 0, 3)
    del gx, gy, nz, Tb
    cover = 1 - np.exp(-2.2 * T)
    r = rng(seed)
    alb = 1 + 0.45 * cv2.GaussianBlur(r.standard_normal((h, w), dtype=F), (3, 3), 0.5 * S) * (0.5 + 0.35 * S)
    refl = ROOM * cover * shade * alb
    del cover, shade, alb
    img += refl[..., None] * SAND
    del refl
    if S > 1:
        img = cv2.resize(img, (W, H), interpolation=cv2.INTER_AREA)
    return img


def rt_photo(img):
    """Bloom round the bright glass, then roll the highlights off to cream like a photograph of the table."""
    b = np.clip(img - 0.80, 0, None)
    img = img + 0.30 * blur(b, 14) + 0.18 * blur(b, 4)
    k = 0.74
    img = np.where(img < k, img, k + (1 - k) * (1 - np.exp(-(img - k) / (1 - k))))
    return 0.010 + 0.99 * img


def d_raml(seed=331):
    S = SS
    tick('start')
    sand = Sand(S, seed)
    rt_sky(sand, seed)
    tick('sky')
    moon = (632.0, 238.0, 50.0)
    rt_moon(sand, *moon)
    falcon = (258.0, 318.0)
    rt_stars(sand, seed + 5, moon, [(falcon[0], falcon[1], 80)])
    rt_falcon(sand, falcon[0], falcon[1], np.radians(200), 1.05, 2.1)
    tick('moon, stars, falcon')
    # far dunes, thin and honey-coloured
    fa = rt_ridge(1204, [(110, 30, 120, 0.3), (430, 16, 170, -0.2), (770, 34, 130, 0.35)])
    fb = rt_ridge(1262, [(60, 26, 120, 0.2), (300, 40, 130, -0.3), (640, 20, 170, 0.2), (880, 30, 100, 0.0)])
    sand.oy = 22.0
    rt_dune(sand, fa, 0.42, seed + 11, crest=0.65, band=40)
    rt_wind(sand, fa, 0, 900, [(12, 20), (26, 30)], seed + 12, w=(0.9, 1.3), press=(0.3, 0.5), wobble=2)
    rt_dune(sand, fb, 0.78, seed + 13, crest=0.68, band=40)
    rt_wind(sand, fb, 0, 900, [(10, 18), (22, 30), (36, 44)], seed + 14, w=(0.9, 1.4), press=(0.35, 0.6), wobble=2)
    sand.oy = 26.0
    fc = rt_ridge(1350, [(150, 22, 140, 0.2), (470, 30, 230, 0.0), (800, 26, 120, -0.2)])
    rt_dune(sand, fc, 1.2, seed + 15, crest=0.7, band=40)
    rt_wind(sand, fc, 0, 900, [(10, 14), (22, 30)], seed + 16, w=(1.0, 1.5), press=(0.45, 0.7))
    tick('far dunes')
    rt_fort(sand, seed + 20)
    tick('fort')
    fd = rt_ridge(1402, [(470, 38, 260, 0.0), (120, 14, 110, 0.0), (840, 16, 110, 0.0)])
    rt_dune(sand, fd, 1.8, seed + 21, crest=0.55, band=44, slope=0.3)
    rt_wind(sand, fd, 0, 900, [(9, 14), (20, 30), (34, 42), (48, 60)], seed + 22, w=(1.1, 1.8), press=(0.55, 0.85), wide=1)
    tick('middle dunes')
    rt_palm(sand, (163, 1462), (140, 1204), 84, seed + 30, thick=2.45)
    rt_palm(sand, (214, 1472), (206, 1322), 46, seed + 31, thick=2.35, nf=10, wt=(6.0, 4.2))
    rt_palm(sand, (748, 1470), (772, 1228), 80, seed + 32, thick=2.45)
    tick('palms')
    sand.oy = 14.0
    fe = rt_ridge(1480, [(170, 62, 170, 0.2), (760, 50, 150, -0.2), (470, 18, 220, 0.0)])
    rt_dune(sand, fe, 2.9, seed + 33, crest=0.5, band=46, slope=0.35)
    rt_wind(sand, fe, 0, 900, [(10, 16), (22, 34), (38, 48), (54, 66), (70, 80)], seed + 34, w=(1.3, 2.2), press=(0.6, 0.9), wide=2)
    sand.oy = 10.0
    ff = rt_ridge(1556, [(330, 50, 230, 0.1), (720, 22, 160, 0.0)])
    rt_dune(sand, ff, 4.2, seed + 35, crest=0.45, band=52, slope=0.35)
    rt_wind(sand, ff, 0, 900, [(10, 14), (22, 30), (36, 44), (52, 58), (68, 78)], seed + 36, w=(1.4, 2.4), press=(0.65, 0.92), wide=2)
    rt_fan(sand, (955, 1690), np.arange(120, 220, 20), (200, 240), seed + 38)
    rt_tracks(sand, [(120, 1598), (190, 1560), (290, 1522), (380, 1486), (440, 1462)], seed + 37)
    sand.oy = 0.0
    tick('near dunes')
    rt_grains(sand, seed + 40, 420 * S * S)
    rt_finish_sand(sand, seed + 41)
    tick('grain')
    img = rt_light(sand, seed + 42)
    del sand
    img = rt_photo(img)
    tick('light')
    return finish(img, 0.10, 0.008, seed + 9)
