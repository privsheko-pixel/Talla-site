"""Invitation background, part AX: «هدايا وشرايط», wrapped gifts floating in a pastel studio (Emirati; birthday,
katb ketab).

A luxury product shot, the kind made for a high-end gift-shop campaign: six wrapped presents float weightlessly in
front of a seamless paper backdrop that runs from warm ivory at the top to a soft blush at the foot. A big window light
comes in from the upper left, so every box has a bright top, a lit left side and a shaded right side, and each one
throws a very soft shadow onto the backdrop behind it, down and to the right, and the farther a box floats from the
paper the softer and farther off its shadow falls. The boxes differ in size and shape and tumble at different angles:
a big ivory cube whose paper is embossed with the plait of a woven palm-leaf mat («خوص») under a wide dusty-rose satin
ribbon edged with thin gold braid and a full satin bow; a tall sage-green box with a narrow Sadu band printed round it
(red, black, white and ochre teeth and lozenges) tied with a gold talli braid and a talli bow; a flat blush box in
satin paper with an ivory satin ribbon and bow; a round champagne hatbox printed with fine gold palm fronds, with a
deep sage satin ribbon and bow and a blank cream gift tag on a cord floating off its bow; and two small boxes higher up
at the two sides, one in blush paper with a silver talli band and one in embossed ivory with a gold talli cross. Two
loose satin ribbon curls drift between them and a few tiny gold flecks hang in the air. The two top corners and the
whole upper part of the backdrop stay calm and bright for the words.

How it is drawn. A small ray tracer in numpy. A pinhole camera with a long lens looks at a backdrop plane; every gift
is made of analytic shapes intersected exactly by each ray: boxes (slab test, with the normal bent round a small
radius near the edges so the paper folds read as rounded), the hatbox as two capped cylinders (body and a slightly
wider lid), the bows' knots as ellipsoids, and every bent piece of ribbon (the bow loops and the tails, which end in a
V cut) as a band on an elliptic cylinder: a quadratic for the ray, then a test of the angle round the ellipse and of
the height across the band, whose width pinches where it is gathered into the knot. The drifting curls are helical
bands on a cylinder (the ray meets the cylinder, then the height is compared with the helix at that angle). The paper
patterns come from tiles sampled at each face's own coordinates: a height tile of plaited diagonal strips for the
embossed palm weave (turned into a bent normal), the Sadu band and the palm-frond print drawn with PIL; the ribbons
are bands in each box's own coordinates (|x| or |z| under the ribbon's half width) with a satin sheen stretched
across the fibres (Kajiya-Kay), and the talli braid is a metal with chevron ridges in its normal and small coloured
lozenges in the middle, reflecting a studio around it (the window as a bright softbox, a thin strip light on the
right, the paper behind, the dark room in front). The light is a disc: soft shadows come from shadow rays to points on
it (a Vogel spiral turned at random per sample), tested only against the pieces whose bounding spheres can be in the
way; the backdrop's shadows are worked out on a coarse grid with many rays, together with a broad occlusion under the
cluster, and then enlarged. The inside of each loop and the ribbon near the knot are darkened for the light they
cannot see. Rays are traced twice per pixel each way, in strips: first what each ray meets, then the share of the
light each visible point sees, smoothed within each shape (a normalised blur that stops at the shape's edge) so the
penumbrae come out clean, then the shading, averaged down to card pixels. The cord of the tag and the gold flecks are
laid over with a depth test, the two high boxes and the nearest one are softened a little for depth of field (a blur
of their own coverage laid back over), and a light bloom and a soft shoulder finish the linear image before gamma.
Seeded throughout. HADAYA_SS=1 gives a quick look."""
import os
import numpy as np
import cv2
from PIL import Image, ImageDraw
from kit import H, W, F, rng, hexc, finish, leaf_pts, bez, fbm
from lib import tile_fbm

SS = max(1, int(os.environ.get('HADAYA_SS', '2')))    # rays per pixel each way (1 for a quick look)
NSO = 10 if SS > 1 else 4                              # shadow rays per object sample
NSB = 56 if SS > 1 else 20                             # shadow rays per backdrop sample (coarse grid)

FOC, CX, CY = 2600.0, 450.0, 800.0      # a long lens
ZB = 13.5                               # the backdrop plane
INF = np.inf
GA = np.pi * (3 - np.sqrt(5))


def hd_unit(v):
    v = np.asarray(v, np.float64)
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def hd_lin(h):
    return (np.array(hexc(h), np.float64) / 255.0) ** 2.2


def hd_ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


LDIR = hd_unit([-0.50, 0.46, -0.74])                  # toward the window light
LCEN = np.array([0.0, -0.8, 10.5]) + LDIR * 16.0      # centre of the light's disc
LRAD = 1.9
LU1 = hd_unit(np.cross(LDIR, [0.0, 1.0, 0.0]))
LU2 = np.cross(LDIR, LU1)
RIM = hd_unit([0.86, 0.22, 0.46])                      # a thin strip light behind on the right
KEYC = np.array([1.0, 0.965, 0.92]) * 1.12
AMBU = np.array([0.33, 0.323, 0.316])
AMBD = np.array([0.275, 0.232, 0.224])
BNC = np.array([0.09, 0.072, 0.070])
RIMC = np.array([0.20, 0.195, 0.19])
GOLDF = np.array([1.0, 0.74, 0.36])
SILVF = np.array([0.88, 0.89, 0.92])


def hd_rot(ax, ay, az):
    a, b, c = np.radians([ax, ay, az])
    rx = np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]])
    ry = np.array([[np.cos(b), 0, np.sin(b)], [0, 1, 0], [-np.sin(b), 0, np.cos(b)]])
    rz = np.array([[np.cos(c), -np.sin(c), 0], [np.sin(c), np.cos(c), 0], [0, 0, 1]])
    return rz @ ry @ rx


def hd_at(sx, sy, z):
    """World point seen at card pixel (sx, sy) at depth z."""
    return np.array([(sx - CX) * z / FOC, (CY - sy) * z / FOC, z])


# ------------------------------------------------------------------ shapes
class HdBox:
    kind = 'box'
    convex = True

    def __init__(self, c, h, R, mat, rr=0.018, clip=None):
        self.c, self.h, self.R, self.mat, self.rr, self.clip = np.asarray(c, float), np.asarray(h, float), R, mat, rr, clip
        self.bc, self.br = self.c, float(np.linalg.norm(self.h))

    def hit(self, o, d):
        dl = d @ self.R
        ol = np.broadcast_to((o - self.c) @ self.R, dl.shape)
        dl = np.where(np.abs(dl) < 1e-12, 1e-12, dl)
        t1 = (-self.h - ol) / dl
        t2 = (self.h - ol) / dl
        tn = np.minimum(t1, t2).max(-1)
        tf = np.maximum(t1, t2).min(-1)
        t = np.where(tn > 1e-6, tn, tf)
        ok = (tf >= tn) & (t > 1e-6)
        if self.clip is not None:
            ok &= ~self.clip(ol + t[:, None] * dl)
        return np.where(ok, t, INF)


class HdCyl:
    kind = 'cyl'
    convex = True

    def __init__(self, c, rad, hh, R, mat, rr=0.02):
        self.c, self.rad, self.hh, self.R, self.mat, self.rr = np.asarray(c, float), rad, hh, R, mat, rr
        self.bc, self.br = self.c, float(np.hypot(rad, hh))

    def hit(self, o, d):
        dl = d @ self.R
        ol = np.broadcast_to((o - self.c) @ self.R, dl.shape)
        a = dl[:, 0] ** 2 + dl[:, 2] ** 2
        b = ol[:, 0] * dl[:, 0] + ol[:, 2] * dl[:, 2]
        c = ol[:, 0] ** 2 + ol[:, 2] ** 2 - self.rad ** 2
        disc = b * b - a * c
        sq = np.sqrt(np.maximum(disc, 0))
        a = np.maximum(a, 1e-12)
        best = np.full(len(dl), INF)
        for t in ((-b + sq) / a, (-b - sq) / a):
            y = ol[:, 1] + t * dl[:, 1]
            ok = (disc > 0) & (np.abs(y) <= self.hh) & (t > 1e-6)
            best = np.where(ok & (t < best), t, best)
        dy = np.where(np.abs(dl[:, 1]) < 1e-12, 1e-12, dl[:, 1])
        for yc in (self.hh, -self.hh):
            t = (yc - ol[:, 1]) / dy
            x = ol[:, 0] + t * dl[:, 0]
            z = ol[:, 2] + t * dl[:, 2]
            ok = (x * x + z * z <= self.rad ** 2) & (t > 1e-6)
            best = np.where(ok & (t < best), t, best)
        return best


class HdEll:
    kind = 'ell'
    convex = True

    def __init__(self, c, r3, R, mat):
        self.c, self.r3, self.R, self.mat = np.asarray(c, float), np.asarray(r3, float), R, mat
        self.bc, self.br = self.c, float(self.r3.max())

    def hit(self, o, d):
        dl = (d @ self.R) / self.r3
        ol = np.broadcast_to(((o - self.c) @ self.R) / self.r3, dl.shape)
        a = (dl * dl).sum(-1)
        b = (ol * dl).sum(-1)
        c = (ol * ol).sum(-1) - 1
        disc = b * b - a * c
        sq = np.sqrt(np.maximum(disc, 0))
        t0, t1 = (-b - sq) / a, (-b + sq) / a
        t = np.where(t0 > 1e-6, t0, t1)
        return np.where((disc > 0) & (t > 1e-6), t, INF)


class HdBand:
    """A ribbon bent along an ellipse: c + a cos(th) e1 + b sin(th) e2 + z e3 with |z| < width(th)/2. The knot end is at
    th = pi; a loop runs all the way round, a tail from pi to pi + span and ends in a V cut."""
    kind = 'band'
    convex = False

    def __init__(self, c, a, b, R, w0, mat, pinch=0.28, span=None, notch=0.16):
        self.c, self.a, self.b, self.R, self.w0, self.mat = np.asarray(c, float), a, b, R, w0, mat
        self.pinch, self.span, self.notch = pinch, span, notch
        self.bc, self.br = self.c, float(max(a, b) + w0 * 0.6)

    def width(self, th):
        k = hd_ss(0.0, 1.15, np.abs(th - np.pi))
        return self.w0 * (self.pinch + (1 - self.pinch) * k)

    def valid(self, pl):
        th = np.mod(np.arctan2(pl[:, 1] / self.b, pl[:, 0] / self.a), 2 * np.pi)
        w = self.width(th)
        az = np.abs(pl[:, 2])
        ok = az < w / 2
        if self.span is not None:
            tau = (th - np.pi) / self.span
            ok &= (tau >= 0) & (tau <= 1 - self.notch * (1 - 2 * az / np.maximum(w, 1e-9)))
        return ok

    def hit(self, o, d):
        dl = d @ self.R
        ol = np.broadcast_to((o - self.c) @ self.R, dl.shape)
        ia, ib = 1 / self.a ** 2, 1 / self.b ** 2
        A = dl[:, 0] ** 2 * ia + dl[:, 1] ** 2 * ib
        B = ol[:, 0] * dl[:, 0] * ia + ol[:, 1] * dl[:, 1] * ib
        C = ol[:, 0] ** 2 * ia + ol[:, 1] ** 2 * ib - 1
        disc = B * B - A * C
        sq = np.sqrt(np.maximum(disc, 0))
        A = np.maximum(A, 1e-14)
        best = np.full(len(dl), INF)
        for t in ((-B + sq) / A, (-B - sq) / A):
            ok = (disc > 0) & (t > 1e-6) & self.valid(ol + t[:, None] * dl)
            best = np.where(ok, t, best)
        return best


class HdCurl:
    """A satin ribbon curled into a helix on a cylinder of radius rc about local z: (rc cos f, rc sin f, pitch f)."""
    kind = 'curl'
    convex = False

    def __init__(self, c, rc, pitch, w, f0, f1, R, mat):
        self.c, self.rc, self.pitch, self.w, self.f0, self.f1, self.R, self.mat = np.asarray(c, float), rc, pitch, w, f0, f1, R, mat
        zm = pitch * (f0 + f1) / 2
        self.bc = self.c + R @ np.array([0, 0, zm])
        self.br = float(np.hypot(rc, pitch * (f1 - f0) / 2 + w))

    def match(self, pl):
        th = np.arctan2(pl[:, 1], pl[:, 0])
        k = np.round((pl[:, 2] / self.pitch - th) / (2 * np.pi))
        f = th + 2 * np.pi * k
        return f, pl[:, 2] - self.pitch * f

    def hit(self, o, d):
        dl = d @ self.R
        ol = np.broadcast_to((o - self.c) @ self.R, dl.shape)
        a = dl[:, 0] ** 2 + dl[:, 1] ** 2
        b = ol[:, 0] * dl[:, 0] + ol[:, 1] * dl[:, 1]
        c = ol[:, 0] ** 2 + ol[:, 1] ** 2 - self.rc ** 2
        disc = b * b - a * c
        sq = np.sqrt(np.maximum(disc, 0))
        a = np.maximum(a, 1e-14)
        best = np.full(len(dl), INF)
        for t in ((-b + sq) / a, (-b - sq) / a):
            f, dz = self.match(ol + t[:, None] * dl)
            ok = (disc > 0) & (t > 1e-6) & (np.abs(dz) < self.w / 2) & (f >= self.f0) & (f <= self.f1)
            best = np.where(ok, t, best)
        return best


def hd_rect(pr):
    """Card-pixel rectangle that holds a shape (from its bounding sphere)."""
    z = pr.bc[2]
    r = FOC * pr.br / max(z - pr.br, 0.5) * 1.12 + 4
    cx, cy = CX + FOC * pr.bc[0] / z, CY - FOC * pr.bc[1] / z
    return cx - r, cx + r, cy - r, cy + r


# ------------------------------------------------------------------ textures
def hd_tiles(seed):
    T = {}
    # the plait of a palm-leaf mat, pressed into the paper: two sets of diagonal strips over and under
    n, N = 256, 8
    yy, xx = (np.mgrid[0:n, 0:n] + 0.5) / n
    a, b = (xx + yy) * N, (xx - yy) * N
    ia, ib = np.floor(a), np.floor(b)
    fa, fb = a - ia, b - ib
    top = np.mod(ia + ib, 4) < 2
    r = rng(seed)
    jit = r.random((64, 64))
    fib_a = 0.5 + 0.5 * np.sin(2 * np.pi * (fa * 5.0 + jit[(ia % 64).astype(int), 0] * 3))
    fib_b = 0.5 + 0.5 * np.sin(2 * np.pi * (fb * 5.0 + jit[(ib % 64).astype(int), 1] * 3))
    ha = np.sin(np.pi * fa) ** 0.5 * (0.55 + 0.45 * np.sin(np.pi * fb)) + 0.06 * fib_a
    hb = np.sin(np.pi * fb) ** 0.5 * (0.55 + 0.45 * np.sin(np.pi * fa)) + 0.06 * fib_b
    hk = np.where(top, ha, hb).astype(F)
    hk = cv2.GaussianBlur(np.tile(hk, (3, 3)), (0, 0), 1.3)[n:2 * n, n:2 * n]
    T['khoos_h'] = hk
    T['khoos_gx'] = (np.roll(hk, -1, 1) - np.roll(hk, 1, 1)) * 0.5
    T['khoos_gy'] = (np.roll(hk, -1, 0) - np.roll(hk, 1, 0)) * 0.5
    T['grain'] = tile_fbm(256, 20, 4, seed + 3).astype(F)
    T['sadu'] = hd_sadu_tile()
    T['frond'] = hd_frond_tile()
    return T


def hd_sadu_tile():
    S, n, h = 3, 384, 72
    im = Image.new('RGB', (n * S, h * S), '#EFE4D0')
    d = ImageDraw.Draw(im)
    red, blk, wht, och = '#9A2A24', '#2A1B16', '#F0E5D2', '#C8994F'

    def P(pts):
        return [(x * S, y * S) for x, y in pts]

    def R(x0, y0, x1, y1, c):
        d.rectangle([x0 * S, y0 * S, x1 * S - 1, y1 * S - 1], fill=c)
    R(0, 0, n, 5, blk)
    R(0, 5, n, 9, och)
    R(0, 63, n, 67, och)
    R(0, 67, n, 72, blk)
    R(0, 19, n, 53, red)
    tw = 12
    for i in range(n // tw):
        x = i * tw
        d.polygon(P([(x, 19.5), (x + tw / 2, 10), (x + tw, 19.5)]), fill=blk)
        d.polygon(P([(x, 52.5), (x + tw / 2, 62), (x + tw, 52.5)]), fill=blk)
    dw = 48
    for i in range(n // dw + 1):
        cx, cy = i * dw + dw / 2, 36
        d.polygon(P([(cx - 21, cy), (cx, cy - 14), (cx + 21, cy), (cx, cy + 14)]), fill=blk)
        d.polygon(P([(cx - 15, cy), (cx, cy - 10), (cx + 15, cy), (cx, cy + 10)]), fill=wht)
        d.polygon(P([(cx - 8, cy), (cx, cy - 5), (cx + 8, cy), (cx, cy + 5)]), fill=och)
        d.polygon(P([(cx - 3, cy), (cx, cy - 2), (cx + 3, cy), (cx, cy + 2)]), fill=red)
        x = i * dw
        d.polygon(P([(x - 4, cy), (x, cy - 6), (x + 4, cy), (x, cy + 6)]), fill=wht)
    im = im.resize((n, h), Image.LANCZOS)
    a = (np.asarray(im).astype(F) / 255.0) ** 2.2
    # woven threads across the band
    yy, xx = np.mgrid[0:h, 0:n].astype(F)
    thr = 1 - 0.10 * (0.5 - 0.5 * np.cos(xx * np.pi)) - 0.05 * (0.5 - 0.5 * np.cos(yy * np.pi * 0.5))
    return a * thr[..., None]


def hd_frond_tile(n=384):
    S = 3
    im = Image.new('L', (n * S, n * S), 0)
    d = ImageDraw.Draw(im)
    fronds = [(0.20, 0.30, -0.9, 1.0), (0.70, 0.78, 2.4, 0.9), (0.76, 0.24, 0.9, 0.8), (0.26, 0.80, -2.3, 0.85)]
    L0 = 0.36 * n
    for fx, fy, ang, sc in fronds:
        L = L0 * sc
        for ox in (-n, 0, n):
            for oy in (-n, 0, n):
                bx, by = fx * n + ox, fy * n + oy
                u = np.array([np.cos(ang), np.sin(ang)])
                v = np.array([-u[1], u[0]])
                p0 = np.array([bx, by])
                p2 = p0 + u * L
                p1 = p0 + u * L * 0.5 + v * L * 0.13
                pts = bez(p0, p1, p2, 40)
                d.line([(x * S, y * S) for x, y in pts], fill=255, width=max(1, int(0.022 * L * S)))
                for i in range(13):
                    t = 0.12 + 0.84 * i / 12
                    j = int(t * 39)
                    c = np.array(pts[j])
                    tg = np.array(pts[min(j + 1, 39)]) - np.array(pts[max(j - 1, 0)])
                    tg /= np.linalg.norm(tg) + 1e-9
                    nv = np.array([-tg[1], tg[0]])
                    ll = L * 0.30 * (1 - 0.62 * t)
                    for sgn in (1, -1):
                        dirv = tg * np.cos(np.radians(52 - 18 * t)) + sgn * nv * np.sin(np.radians(52 - 18 * t))
                        e = c + dirv * ll
                        lp = leaf_pts(c[0], c[1], e[0], e[1], L * 0.022 * (1 - 0.4 * t), 8)
                        d.polygon([(x * S, y * S) for x, y in lp], fill=255)
    im = im.resize((n, n), Image.LANCZOS)
    return np.asarray(im).astype(F) / 255.0


def hd_samp(tex, u, v):
    """Bilinear, wrapping lookup at texel coordinates."""
    n0, n1 = tex.shape[:2]
    x0, y0 = np.floor(u), np.floor(v)
    fx, fy = (u - x0).astype(F), (v - y0).astype(F)
    x0 = x0.astype(np.int64) % n1
    y0 = y0.astype(np.int64) % n0
    x1, y1 = (x0 + 1) % n1, (y0 + 1) % n0
    if tex.ndim == 3:
        fx, fy = fx[:, None], fy[:, None]
    return (tex[y0, x0] * (1 - fx) * (1 - fy) + tex[y0, x1] * fx * (1 - fy) + tex[y1, x0] * (1 - fx) * fy +
            tex[y1, x1] * fx * fy)


# ------------------------------------------------------------------ light
def hd_env(r):
    """The studio as the metals see it."""
    z = r[:, 2]
    base = 0.16 + 0.55 * hd_ss(-0.35, 0.45, z) + 0.12 * r[:, 1]
    col = np.clip(base, 0.05, None)[:, None] * np.array([0.98, 0.90, 0.86])
    key = hd_ss(0.90, 0.965, r @ LDIR) * 5.5
    strip = hd_ss(0.965, 0.99, r @ RIM) * 2.2
    return col + key[:, None] * KEYC + strip[:, None]


def hd_irr(n, vis):
    ndl = n @ LDIR
    key = np.clip((ndl + 0.18) / 1.18, 0, None) ** 1.25 * vis
    sky = 0.5 + 0.5 * n[:, 1]
    back = np.clip(n[:, 2], 0, 1)
    rim = np.clip(n @ RIM, 0, 1) ** 1.5
    return key[:, None] * KEYC + sky[:, None] * AMBU + (1 - sky)[:, None] * AMBD + back[:, None] * BNC + rim[:, None] * RIMC


def hd_vis(p, n, occ, ns, rs):
    """Share of the window light seen from points p (soft shadows from rays to points on the light's disc)."""
    M = len(p)
    if not occ or M == 0:
        return np.ones(M)
    o = p + n * 2.5e-3
    toL = LCEN - o
    dist = np.linalg.norm(toL, axis=-1)
    dirc = toL / dist[:, None]
    cand = []
    for q in occ:
        v = q.bc - o
        along = (v * dirc).sum(-1)
        perp2 = (v * v).sum(-1) - along * along
        lim = q.br + LRAD * np.clip(along / dist, 0, 1) + 0.01
        idx = np.nonzero((along > -q.br) & (perp2 < lim * lim))[0]
        if len(idx):
            cand.append((q, idx))
    if not cand:
        return np.ones(M)
    rot = rs.random(M) * 2 * np.pi
    cnt = np.zeros(M)
    for k in range(ns):
        rr = np.sqrt((k + 0.5) / ns)
        an = k * GA + rot
        lp = LCEN + LRAD * rr * (np.cos(an)[:, None] * LU1 + np.sin(an)[:, None] * LU2)
        dirs = hd_unit(lp - o)
        blk = np.zeros(M, bool)
        for q, idx in cand:
            blk[idx] |= q.hit(o[idx], dirs[idx]) < INF
        cnt += blk
    return 1 - cnt / ns


def hd_finish_col(n, V, alb, vis, ks=0.04, ke=18.0, T=None, sat=0.0, met=None, mcol=None):
    """Diffuse + sheen + (optional) anisotropic satin + (optional) metal."""
    irr = hd_irr(n, vis)
    Hh = hd_unit(LDIR + V)
    ndh = np.clip((n * Hh).sum(-1), 0, 1)
    ndl = np.clip(n @ LDIR, 0, 1)
    col = alb * irr
    col += (ks * ndh ** ke * vis * (ndl > 0))[:, None] * KEYC
    fr = (1 - np.clip((n * V).sum(-1), 0, 1)) ** 4
    col += (fr * 0.05)[:, None] * np.array([1.0, 0.97, 0.95])
    if T is not None and np.any(sat > 0):
        th = (T * Hh).sum(-1)
        st = np.sqrt(np.clip(1 - th * th, 0, 1))
        sp = (st ** 90 * 0.55 + st ** 12 * 0.07) * vis * hd_ss(-0.1, 0.25, n @ LDIR)
        sr = (T * hd_unit(RIM + V)).sum(-1)
        sp += np.sqrt(np.clip(1 - sr * sr, 0, 1)) ** 60 * 0.18 * hd_ss(0.0, 0.3, n @ RIM)
        col += (sat * sp)[:, None] * (0.45 * alb / np.maximum(alb.max(-1, keepdims=True), 1e-3) + 0.55)
    if met is not None and np.any(met > 0):
        R = hd_unit(-V - 2 * ((-V * n).sum(-1))[:, None] * n)
        mc = mcol * (hd_env(R) * 0.85 + irr * 0.10) + (ndh ** 260 * 2.5 * vis)[:, None] * mcol
        col = col * (1 - met[:, None]) + mc * met[:, None]
    return col


# ------------------------------------------------------------------ materials
def hd_talli(metal, s, w, n, T, per=0.022):
    """The Emirati braid: metal threads in chevrons with small coloured lozenges down the middle."""
    B = hd_unit(np.cross(n, T))
    ph = s / per + 0.9 * np.abs(w)
    sn = np.sin(2 * np.pi * ph)
    hgt = 0.5 - 0.5 * np.cos(2 * np.pi * ph)
    sg = np.sign(w)[:, None]
    n2 = hd_unit(n - 0.42 * sn[:, None] * (T + 0.9 * sg * B))
    edge = hd_ss(0.80, 1.0, np.abs(w))
    n2 = hd_unit(n2 + (edge * 0.9)[:, None] * sg * B)
    dm = np.abs(np.mod(s / (per * 2.6), 1.0) - 0.5) * 2 + np.abs(w) / 0.34
    cen = (dm < 1).astype(np.float64)
    F0 = GOLDF if metal == 'gold' else SILVF
    cc = hd_lin('#7A2438') if metal == 'gold' else hd_lin('#5B4A6A')
    mcol = F0 * (0.72 + 0.28 * hgt)[:, None] * (1 - 0.35 * edge)[:, None]
    alb = np.broadcast_to(cc, n.shape) * (0.8 + 0.2 * hgt)[:, None]
    return n2, alb, 1 - cen * 0.95, mcol


def hd_ribbon_col(mat, n, T, s, w, V, vis, ao):
    """Colour of a ribbon surface: satin (with an optional gold-braid edge) or talli braid."""
    M = len(n)
    if mat['kind'] == 'talli':
        n2, alb, met, mcol = hd_talli(mat['metal'], s, w, n, T)
        col = hd_finish_col(n2, V, alb, vis, ks=0.1, ke=30, met=met, mcol=mcol)
        return col * ao[:, None]
    alb = np.broadcast_to(hd_lin(mat['col']), (M, 3)).copy()
    aw = np.abs(w)
    alb *= (1 - 0.12 * hd_ss(0.90, 1.0, aw))[:, None]           # the rolled selvedge
    ripple = 0.5 + 0.5 * np.sin(s * 95.0 + 2.0 * np.sin(s * 11.0))
    nn = hd_unit(n + 0.03 * (ripple - 0.5)[:, None] * T)
    col = hd_finish_col(nn, V, alb, vis, ks=0.05, ke=10, T=T, sat=np.full(M, mat.get('sat', 1.0)))
    if mat.get('trim'):
        tm = ((aw > 0.80) & (aw < 0.93)).astype(np.float64)
        if tm.any():
            n2, a2, m2, mc2 = hd_talli('gold', s, (aw - 0.865) / 0.065, n, T, per=0.012)
            tc = hd_finish_col(n2, V, a2 * 0 + hd_lin('#C9A060'), vis, ks=0.1, ke=30, met=np.ones(M), mcol=mc2)
            col = col * (1 - tm[:, None]) + tc * tm[:, None]
    return col * ao[:, None]


def hd_shade_wrap(pr, p, d, vis, T):
    """A wrapped box or hatbox: paper pattern, ribbon cross, light."""
    M = len(p)
    ar = np.arange(M)
    pl = (p - pr.c) @ pr.R
    ex = np.eye(3)
    if pr.kind == 'box':
        q = np.abs(pl) / pr.h
        ax = np.argmax(q, -1)
        sg = np.sign(pl[ar, ax])
        nfl = np.zeros((M, 3))
        nfl[ar, ax] = sg
        inner = pr.h - pr.rr
        e = pl - np.clip(pl, -inner, inner)
        ua = np.where(ax == 0, 2, 0)
        va = np.where(ax == 1, 2, 1)
        u, v = pl[ar, ua], pl[ar, va]
        tu, tv = ex[ua], ex[va]
        side = ax != 1
    else:
        rho = np.maximum(np.hypot(pl[:, 0], pl[:, 2]), 1e-9)
        cap = np.abs(np.abs(pl[:, 1]) - pr.hh) < np.abs(rho - pr.rad)
        radial = np.stack([pl[:, 0] / rho, np.zeros(M), pl[:, 2] / rho], -1)
        sy = np.sign(pl[:, 1])
        nfl = np.where(cap[:, None], np.stack([np.zeros(M), sy, np.zeros(M)], -1), radial)
        er = np.maximum(rho - (pr.rad - pr.rr), 0)
        ey = np.maximum(np.abs(pl[:, 1]) - (pr.hh - pr.rr), 0) * sy
        e = er[:, None] * radial + ey[:, None] * ex[1]
        phi = np.arctan2(pl[:, 2], pl[:, 0])
        u = np.where(cap, pl[:, 0], phi * pr.rad)
        v = np.where(cap, pl[:, 2], pl[:, 1])
        tang = np.stack([-np.sin(phi), np.zeros(M), np.cos(phi)], -1)
        tu = np.where(cap[:, None], ex[0], tang)
        tv = np.where(cap[:, None], ex[2], ex[1])
        side = ~cap
    el = np.linalg.norm(e, axis=-1)
    nl = np.where(el[:, None] > 1e-9, e / np.maximum(el, 1e-9)[:, None], nfl)
    RT = pr.R.T
    n = nl @ RT
    tuw, tvw = tu @ RT, tv @ RT
    V = -d
    mat = pr.mat
    paper = mat['paper']
    g = hd_samp(T['grain'], u * 700, v * 700)
    ks, ke = 0.035, 14.0
    met = np.zeros(M)
    mcol = np.broadcast_to(GOLDF, (M, 3))
    if paper == 'khoos':
        sc = 256 / 0.62
        kh = hd_samp(T['khoos_h'], u * sc, v * sc)
        gx = hd_samp(T['khoos_gx'], u * sc, v * sc)
        gy = hd_samp(T['khoos_gy'], u * sc, v * sc)
        n = hd_unit(n - 2.0 * (gx[:, None] * tuw + gy[:, None] * tvw))
        alb = hd_lin(mat.get('col', '#EFE6D6')) * (0.88 + 0.12 * kh)[:, None] * (0.985 + 0.03 * g)[:, None]
    elif paper == 'sage':
        alb = np.broadcast_to(hd_lin('#A4B59C'), (M, 3)) * (0.97 + 0.06 * g)[:, None]
        yb = mat.get('band_y', -0.35)
        bh = 0.13
        inb = side & (np.abs(pl[:, 1] - yb) < bh / 2)
        if inb.any():
            sv = (pl[inb, 1] - yb + bh / 2) / bh * 72
            su = (u[inb] + 0.37) / 0.69 * 384
            alb = alb.copy()
            alb[inb] = hd_samp(T['sadu'], su, sv)
        ks, ke = 0.03, 12.0
    elif paper == 'blush':
        alb = np.broadcast_to(hd_lin(mat.get('col', '#EAC3BA')), (M, 3)) * (0.98 + 0.04 * g)[:, None]
        ks, ke = 0.10, 9.0
    else:   # champagne pearl with gold palm fronds
        base = hd_lin('#E9D8BC')
        vd = np.clip((n * V).sum(-1), 0, 1)
        alb = base * (0.98 + 0.03 * g)[:, None] + ((1 - vd) ** 2 * 0.10)[:, None] * np.array([0.10, -0.02, 0.06])
        fm = hd_samp(T['frond'], u * (384 / 0.55), v * (384 / 0.55))
        if pr.mat.get('lid'):
            fm = fm * (1 - side)
        met = np.clip(fm * 1.15, 0, 1)
        mcol = np.broadcast_to(GOLDF * 0.92, (M, 3))
        ks, ke = 0.08, 16.0
    alb = np.array(alb, np.float64)
    # the ribbon cross
    rib = mat.get('rib')
    ao = np.ones(M)
    ribm = np.zeros(M, bool)
    lid_braid = None
    if rib is not None:
        rw = rib['rw']
        inx = (np.abs(pl[:, 0]) < rw) if 'x' in rib['bands'] else np.zeros(M, bool)
        inz = (np.abs(pl[:, 2]) < rw) if 'z' in rib['bands'] else np.zeros(M, bool)
        ribm = inx | inz
        # the paper right next to a ribbon is in its little shadow
        dx_ = np.abs(pl[:, 0]) - rw if 'x' in rib['bands'] else np.full(M, 9.0)
        dz_ = np.abs(pl[:, 2]) - rw if 'z' in rib['bands'] else np.full(M, 9.0)
        de = np.where(dx_ > 0, dx_, 9.0)
        de = np.minimum(de, np.where(dz_ > 0, dz_, 9.0))
        ao *= 1 - 0.22 * np.exp(-de / 0.010) * (~ribm)
    if pr.kind == 'cyl' and mat.get('lid'):
        # a gold talli braid round the lid's lower edge
        lb = side & (pl[:, 1] < -pr.hh + 0.05) & ~ribm
        if lb.any():
            i = np.nonzero(lb)[0]
            wv = (pl[i, 1] - (-pr.hh + 0.026)) / 0.024
            tl = hd_unit(np.cross(ex[1], nfl[i]))
            braid = hd_ribbon_col(TALLI_G, n[i], tl @ RT, u[i], np.clip(wv, -1, 1), V[i], vis[i], np.ones(len(i)))
            lid_braid = (i, braid)
    if pr.kind == 'cyl' and mat.get('lid_body'):
        # under the lid's overhang
        ao *= 1 - 0.45 * np.exp(-np.maximum(pr.hh - pl[:, 1], 0) / 0.02) * side
    col = hd_finish_col(n, V, alb, vis, ks=ks, ke=ke, met=met, mcol=mcol) * ao[:, None]
    if lid_braid is not None:
        col[lid_braid[0]] = lid_braid[1]
    if ribm.any():
        i = np.nonzero(ribm)[0]
        usex = inx[i]
        wv = np.where(usex, pl[i, 0], pl[i, 2]) / rw
        sv = np.where(usex, pl[i, 1] + pl[i, 2], pl[i, 0] + pl[i, 1])
        axv = np.where(usex[:, None], ex[0], ex[2])
        tl = hd_unit(np.cross(nfl[i], axv))
        nr = nl[i] @ RT
        col[i] = hd_ribbon_col(rib, nr, tl @ RT, sv, wv, V[i], vis[i], np.ones(len(i)))
    return col


def hd_shade_bandlike(pr, p, d, vis):
    """Bow loops, tails, knots and curls: satin or talli ribbon bent in space."""
    M = len(p)
    pl = (p - pr.c) @ pr.R
    RT = pr.R.T
    V = -d
    if pr.kind == 'band':
        nl = np.stack([pl[:, 0] / pr.a ** 2, pl[:, 1] / pr.b ** 2, np.zeros(M)], -1)
        th = np.mod(np.arctan2(pl[:, 1] / pr.b, pl[:, 0] / pr.a), 2 * np.pi)
        tl = np.stack([-pr.a * np.sin(th), pr.b * np.cos(th), np.zeros(M)], -1)
        w = 2 * pl[:, 2] / np.maximum(pr.width(th), 1e-9)
        s = th * (pr.a + pr.b) / 2
        near = np.abs(th - np.pi)
        ao = 0.50 + 0.50 * hd_ss(0.05, 1.1, near)
    elif pr.kind == 'curl':
        nl = np.stack([pl[:, 0], pl[:, 1], np.zeros(M)], -1)
        th = np.arctan2(pl[:, 1], pl[:, 0])
        tl = np.stack([-np.sin(th) * pr.rc, np.cos(th) * pr.rc, np.full(M, pr.pitch)], -1)
        f, dz = pr.match(pl)
        w = 2 * dz / pr.w
        s = f * np.hypot(pr.rc, pr.pitch)
        ao = np.ones(M)
    else:   # the knot
        nl = pl / pr.r3 ** 2
        tl = np.cross(hd_unit(nl), np.array([1.0, 0, 0]))
        tl = np.where(np.linalg.norm(tl, axis=-1, keepdims=True) < 1e-6, np.array([0, 1.0, 0]), tl)
        w = np.clip(pl[:, 0] / pr.r3[0], -1, 1)
        s = np.arctan2(pl[:, 1], pl[:, 2]) * pr.r3[1]
        ao = 0.62 + 0.38 * (1 - np.abs(hd_unit(nl)[:, 0])) ** 0.7
    n = hd_unit(nl @ RT)
    Tw = hd_unit(tl @ RT)
    flip = (n * d).sum(-1) > 0
    n = np.where(flip[:, None], -n, n)
    if pr.kind in ('band', 'curl'):
        ao = ao * np.where(flip, 0.62, 1.0)        # the inside of a loop sees less of the room
    return hd_ribbon_col(pr.mat, n, Tw, s, w, V, vis, ao)


def hd_shade_tag(pr, p, d, vis):
    M = len(p)
    pl = (p - pr.c) @ pr.R
    n = np.broadcast_to(pr.R[:, 2], (M, 3)).copy()
    n = np.where(((n * d).sum(-1) > 0)[:, None], -n, n)
    hw, hl = pr.h[0], pr.h[1]
    cy = hl - 0.05
    r = np.hypot(pl[:, 0], pl[:, 1] - cy)
    ring = hd_ss(0.014, 0.017, r) * (1 - hd_ss(0.026, 0.029, r))
    edge = np.minimum(hw - np.abs(pl[:, 0]), hl - np.abs(pl[:, 1]))
    g = hd_samp(pr.grain, pl[:, 0] * 900, pl[:, 1] * 900)
    alb = hd_lin('#F4EBDC') * (0.97 + 0.05 * g)[:, None] * (1 - 0.10 * np.exp(-edge / 0.004))[:, None]
    return hd_finish_col(n, -d, alb, vis, ks=0.03, ke=10, met=ring, mcol=np.broadcast_to(GOLDF, (M, 3)))


# ------------------------------------------------------------------ the scene
SATIN_ROSE = {'kind': 'satin', 'col': '#D59891', 'trim': True}
SATIN_IVORY = {'kind': 'satin', 'col': '#EEE0CC', 'sat': 1.25}
SATIN_SAGE = {'kind': 'satin', 'col': '#8AA08A'}
SATIN_BLUSH = {'kind': 'satin', 'col': '#E7B3AC'}
SATIN_GOLD = {'kind': 'satin', 'col': '#D9B77A', 'sat': 1.3}
TALLI_G = {'kind': 'talli', 'metal': 'gold'}
TALLI_S = {'kind': 'talli', 'metal': 'silver'}


def hd_bow(c, R, top, mat, w0, la, lb, yaw, tilt=(18, -14), alpha=(24, 20), tails=((-35, 0.42, 0.20), (200, 0.38, 0.16)),
           kh=None):
    """A bow on the top face (local +y at height `top`) of a shape at c with rotation R: a knot, two loops, two tails."""
    Rb = R @ hd_rot(0, yaw, 0)
    kh = w0 * 0.30 if kh is None else kh
    knot = c + Rb @ np.array([0.0, top + kh, 0.0])
    out = [HdEll(knot, [w0 * 0.30, w0 * 0.30, w0 * 0.50], Rb, dict(mat, trim=False))]
    for side, al, be in ((1, alpha[0], tilt[0]), (-1, alpha[1], tilt[1])):
        a1 = np.radians(al)
        e1 = np.array([side * np.cos(a1), np.sin(a1), 0.0])
        e2 = np.array([-side * np.sin(a1), np.cos(a1), 0.0])
        b_ = np.radians(be)
        e2 = np.cos(b_) * e2 + np.sin(b_) * np.array([0, 0, 1.0])
        e3 = np.cross(e1, e2)
        Rl = Rb @ np.stack([e1, e2, e3], 1)
        out.append(HdBand(knot + Rl @ np.array([la, 0, 0]), la, lb, Rl, w0, mat, pinch=0.22))
    for ang, reach, curl in tails:
        g = np.radians(ang)
        o_ = np.array([np.cos(g), 0.0, np.sin(g)])
        up = hd_unit(np.array([0, 1.0, 0]) + 0.25 * o_)
        e2 = -o_
        e1 = hd_unit(up - (up @ o_) * o_)
        e3 = np.cross(e1, e2)
        Rl = Rb @ np.stack([e1, e2, e3], 1)
        kn = knot + Rb @ np.array([0, -kh * 0.5, 0])
        out.append(HdBand(kn + Rl @ np.array([curl, 0, 0]), curl, reach, Rl, w0 * 0.92, mat, pinch=0.35, span=1.25, notch=0.22))
    return out


def hd_scene(seed):
    P = []
    G = []
    G.append(len(P))
    # A: the big ivory cube in embossed palm weave, dusty-rose satin with a gold braid edge, full bow
    c = hd_at(375, 1285, 10.6)
    R = hd_rot(-24, 33, -9)
    P.append(HdBox(c, [0.62, 0.62, 0.62], R, {'paper': 'khoos', 'rib': dict(SATIN_ROSE, rw=0.125, bands='xz')}))
    P += hd_bow(c, R, 0.62, SATIN_ROSE, 0.23, 0.36, 0.16, yaw=8)
    G.append(len(P))
    # B: the tall sage box with a Sadu band and a gold talli cross and bow
    c = hd_at(668, 1175, 11.4)
    R = hd_rot(-14, -30, 17)
    P.append(HdBox(c, [0.34, 0.72, 0.34], R, {'paper': 'sage', 'band_y': -0.40, 'rib': dict(TALLI_G, rw=0.045, bands='xz')}))
    P += hd_bow(c, R, 0.72, TALLI_G, 0.085, 0.19, 0.085, yaw=-20, tilt=(25, -20), alpha=(30, 26),
                tails=((-30, 0.26, 0.12), (190, 0.24, 0.10)))
    G.append(len(P))
    # C: the flat blush box, ivory satin
    c = hd_at(190, 1478, 9.7)
    R = hd_rot(-36, 20, 11)
    P.append(HdBox(c, [0.60, 0.16, 0.45], R, {'paper': 'blush', 'rib': dict(SATIN_IVORY, rw=0.09, bands='xz')}))
    P += hd_bow(c, R, 0.16, SATIN_IVORY, 0.17, 0.27, 0.14, yaw=-12, tails=((-40, 0.33, 0.16), (205, 0.30, 0.14)))
    G.append(len(P))
    # D: the champagne hatbox with gold palm fronds, deep sage satin
    c = hd_at(708, 1468, 10.2)
    R = hd_rot(-31, 10, -13)
    rib = dict(SATIN_SAGE, rw=0.075, bands='xz')
    P.append(HdCyl(c + R @ np.array([0, -0.045, 0]), 0.56, 0.255, R, {'paper': 'champ', 'rib': rib, 'lid_body': True}))
    P.append(HdCyl(c + R @ np.array([0, 0.23, 0]), 0.585, 0.075, R, {'paper': 'champ', 'rib': rib, 'lid': True}, rr=0.015))
    hat_bow = hd_bow(c, R, 0.305, SATIN_SAGE, 0.15, 0.25, 0.11, yaw=30, tails=((-50, 0.30, 0.14), (215, 0.28, 0.13)))
    P += hat_bow
    G.append(len(P))
    # E: small blush box high on the left, silver talli band
    c = hd_at(122, 1012, 12.4)
    R = hd_rot(-22, 38, 24)
    P.append(HdBox(c, [0.25, 0.25, 0.25], R, {'paper': 'blush', 'col': '#E8C0BA', 'rib': dict(TALLI_S, rw=0.035, bands='x')}))
    G.append(len(P))
    # F: small embossed ivory box high on the right, gold talli cross
    c = hd_at(796, 985, 12.1)
    R = hd_rot(14, -36, -28)
    P.append(HdBox(c, [0.30, 0.22, 0.27], R, {'paper': 'khoos', 'col': '#F2EADC', 'rib': dict(TALLI_G, rw=0.03, bands='xz')}))
    G.append(len(P))
    # two loose satin curls
    P.append(HdCurl(hd_at(290, 982, 11.2), 0.095, 0.045, 0.062, -2.0, 10.5, hd_rot(62, 24, -38), SATIN_BLUSH))
    P.append(HdCurl(hd_at(545, 1010, 11.8), 0.07, 0.034, 0.045, -1.0, 9.0, hd_rot(-50, -30, 40), SATIN_GOLD))
    # the gift tag floating off the hatbox bow
    tc = hd_at(548, 1395, 9.9)
    Rt = hd_rot(8, -28, 24)

    def clip(pl, hw=0.10, hl=0.155, cc=0.045):
        cut = (pl[:, 1] > hl - cc) & (np.abs(pl[:, 0]) > hw - (pl[:, 1] - hl + cc))
        hole = np.hypot(pl[:, 0], pl[:, 1] - (hl - 0.05)) < 0.014
        return cut | hole
    tag = HdBox(tc, [0.10, 0.155, 0.004], Rt, {'tag': True}, rr=0.001, clip=clip)
    tag.kind = 'tag'
    P.append(tag)
    hole = tc + Rt @ np.array([0, 0.155 - 0.05, 0])
    cord_from = hat_bow[0].c
    groups = [list(range(G[i], G[i + 1])) for i in range(len(G) - 1)]
    return P, (cord_from, hole), groups


def hd_occluders(P):
    occ = []
    for i, a in enumerate(P):
        lst = []
        for j, b in enumerate(P):
            if i == j and b.convex:
                continue
            v = b.bc - a.bc
            along = v @ LDIR
            perp = np.linalg.norm(v - along * LDIR)
            if along > -(a.br + b.br) and perp < a.br + b.br + max(along, 0) * 0.2 + 0.02:
                lst.append(b)
        occ.append(lst)
    return occ


# ------------------------------------------------------------------ backdrop
def hd_backdrop(P, seed):
    """Radiance of the paper backdrop at card resolution: gradient, window light, soft shadows, broad occlusion."""
    q = 4
    hl, wl = H // q, W // q
    ys = (np.arange(hl) + 0.5) * q
    xs = (np.arange(wl) + 0.5) * q
    X, Y = np.meshgrid(xs, ys)
    D = hd_unit(np.stack([(X - CX) / FOC, -(Y - CY) / FOC, np.ones_like(X)], -1).reshape(-1, 3))
    Pb = D * (ZB / D[:, 2])[:, None]
    M = len(Pb)
    # coverage for the broad occlusion
    cov = np.zeros(M)
    for pr in P:
        x0, x1, y0, y1 = hd_rect(pr)
        m = np.nonzero((X.ravel() > x0) & (X.ravel() < x1) & (Y.ravel() > y0) & (Y.ravel() < y1))[0]
        if len(m):
            t = pr.hit(np.zeros(3), D[m])
            dep = np.clip((ZB - t * D[m, 2]) / 3.0, 0, 1)
            cov[m] = np.maximum(cov[m], (t < INF) * (1 - 0.5 * dep))
    # soft shadows: rays from each point to the light's disc
    rs = rng(seed + 5)
    toL = LCEN - Pb
    dist = np.linalg.norm(toL, axis=-1)
    dirc = toL / dist[:, None]
    cand = []
    for pr in P:
        v = pr.bc - Pb
        along = (v * dirc).sum(-1)
        perp2 = (v * v).sum(-1) - along * along
        lim = pr.br + LRAD * np.clip(along / dist, 0, 1) + 0.02
        idx = np.nonzero((along > 0) & (perp2 < lim * lim))[0]
        if len(idx):
            cand.append((pr, idx))
    rot = rs.random(M) * 2 * np.pi
    cnt = np.zeros(M)
    for k in range(NSB):
        rr = np.sqrt((k + 0.5) / NSB)
        an = k * GA + rot
        lp = LCEN + LRAD * rr * (np.cos(an)[:, None] * LU1 + np.sin(an)[:, None] * LU2)
        dirs = hd_unit(lp - Pb)
        blk = np.zeros(M, bool)
        for pr, idx in cand:
            blk[idx] |= pr.hit(Pb[idx], dirs[idx]) < INF
        cnt += blk
    vis = (1 - cnt / NSB).reshape(hl, wl).astype(F)
    vis = cv2.GaussianBlur(vis, (0, 0), 1.2)
    cov = cv2.GaussianBlur(cov.reshape(hl, wl).astype(F), (0, 0), 14)
    vis = cv2.resize(vis, (W, H), interpolation=cv2.INTER_CUBIC)
    cov = cv2.resize(cov, (W, H), interpolation=cv2.INTER_CUBIC)
    # the paper and the window light on it
    yy, xx = np.mgrid[0:H, 0:W].astype(F) + 0.5
    t = yy / H
    stops = [(0.0, '#F4EBE1'), (0.30, '#F3E7DD'), (0.58, '#F2DDD3'), (1.0, '#EBC5BA')]
    ps = np.array([s for s, _ in stops], F)
    cs = np.array([hd_lin(c) for _, c in stops], F)
    alb = np.stack([np.interp(t, ps, cs[:, i]) for i in range(3)], -1).astype(F)
    alb *= (1 + 0.012 * (fbm(H, W, 5, 4, seed + 7) - 0.5))[..., None]
    Xw = (xx - CX) * ZB / FOC
    Yw = (CY - yy) * ZB / FOC
    lx, ly, lz = LCEN[0] - Xw, LCEN[1] - Yw, LCEN[2] - ZB
    r2 = lx * lx + ly * ly + lz * lz
    cosb = -lz / np.sqrt(r2)
    r20 = float(np.sum((LCEN - np.array([0, 0, ZB])) ** 2))
    key = cosb * (r20 / r2) ** 0.5 * 0.78
    amb = 0.36 * (1 - 0.22 * np.clip(cov, 0, 1))
    fall = 1 - 0.07 * np.clip((xx / W) * 0.6 + (yy / H) * 0.8 - 0.3, 0, 1) ** 1.5
    rad = alb * ((key * vis)[..., None] * KEYC.astype(F) + amb[..., None]) * fall[..., None]
    return rad.astype(F)


# ------------------------------------------------------------------ tracing
def hd_rays(r0, r1):
    rows = (np.arange(r0, r1) + 0.5) / SS
    cols = (np.arange(W * SS) + 0.5) / SS
    Xg, Yg = np.meshgrid(cols, rows)
    return hd_unit(np.stack([(Xg - CX) / FOC, -(Yg - CY) / FOC, np.ones_like(Xg)], -1))


def hd_trace(P, occ, bd, T, seed):
    hs, ws = H * SS, W * SS
    rects = [hd_rect(pr) for pr in P]
    rs = rng(seed + 11)
    step = 40 * SS
    tb = np.full((hs, ws), INF, np.float32)
    ib = np.full((hs, ws), -1, np.int16)
    boxes = {}
    # 1. what each ray sees first
    for r0 in range(0, hs, step):
        r1 = min(hs, r0 + step)
        D = hd_rays(r0, r1)
        for j, (x0, x1, y0, y1) in enumerate(rects):
            a, b = max(r0, int(y0 * SS)), min(r1, int(np.ceil(y1 * SS)))
            c0, c1 = max(0, int(x0 * SS)), min(ws, int(np.ceil(x1 * SS)))
            if a >= b or c0 >= c1:
                continue
            sub = D[a - r0:b - r0, c0:c1].reshape(-1, 3)
            t = P[j].hit(np.zeros(3), sub).reshape(b - a, c1 - c0).astype(np.float32)
            blk = tb[a:b, c0:c1]
            upd = t < blk
            blk[upd] = t[upd]
            ib[a:b, c0:c1][upd] = j
            bb = boxes.get(j, [hs, 0, ws, 0])
            boxes[j] = [min(bb[0], a), max(bb[1], b), min(bb[2], c0), max(bb[3], c1)]
    # 2. how much of the window light each visible point sees
    vis = np.ones((hs, ws), np.float32)
    for r0 in range(0, hs, step):
        r1 = min(hs, r0 + step)
        D = hd_rays(r0, r1)
        ibs = ib[r0:r1]
        for j in np.unique(ibs[ibs >= 0]):
            m = ibs == j
            dd = D[m]
            p = dd * tb[r0:r1][m][:, None].astype(np.float64)
            vis[r0:r1][m] = hd_vis(p, -dd, occ[j], NSO, rs)
    # 3. smooth the noise of the soft shadows within each shape
    sg = 1.6 * SS
    for j, (a, b, c0, c1) in boxes.items():
        a, b, c0, c1 = max(0, a - 8), min(hs, b + 8), max(0, c0 - 8), min(ws, c1 + 8)
        m = (ib[a:b, c0:c1] == j).astype(np.float32)
        if not m.any():
            continue
        v = vis[a:b, c0:c1]
        num = cv2.GaussianBlur(v * m, (0, 0), sg)
        den = cv2.GaussianBlur(m, (0, 0), sg)
        vis[a:b, c0:c1] = np.where(m > 0, num / np.maximum(den, 1e-4), v)
    # 4. shading
    img = np.zeros((H, W, 3), F)
    dep = np.zeros((H, W), F)
    cov = {}
    for r0 in range(0, hs, step):
        r1 = min(hs, r0 + step)
        h = r1 - r0
        D = hd_rays(r0, r1)
        ibs, tbs, vss = ib[r0:r1], tb[r0:r1], vis[r0:r1]
        col = np.zeros((h, ws, 3))
        m = ibs < 0
        nz = np.nonzero(m)
        col[m] = bd[np.minimum((nz[0] + r0) // SS, H - 1), np.minimum(nz[1] // SS, W - 1)]
        for j in np.unique(ibs[ibs >= 0]):
            m = ibs == j
            dd = D[m]
            p = dd * tbs[m][:, None].astype(np.float64)
            v = vss[m].astype(np.float64)
            pr = P[j]
            if pr.kind in ('box', 'cyl'):
                col[m] = hd_shade_wrap(pr, p, dd, v, T)
            elif pr.kind == 'tag':
                pr.grain = T['grain']
                col[m] = hd_shade_tag(pr, p, dd, v)
            else:
                col[m] = hd_shade_bandlike(pr, p, dd, v)
        y0, y1 = r0 // SS, r1 // SS
        img[y0:y1] = col.reshape(h // SS, SS, ws // SS, SS, 3).mean((1, 3))
        tt = np.where(np.isfinite(tbs), tbs, 99.0)
        dep[y0:y1] = tt.reshape(h // SS, SS, ws // SS, SS).min((1, 3))
        del D, col
    # how much of each pixel every shape covers (for the depth of field)
    for j in boxes:
        cov[j] = (ib == j).astype(np.float32).reshape(H, SS, W, SS).mean((1, 3))
    return img, dep, cov


def hd_project(p):
    return CX + FOC * p[..., 0] / p[..., 2], CY - FOC * p[..., 1] / p[..., 2]


def hd_extras(img, dep, cord, seed):
    """The tag's cord and the gold flecks, laid over with a depth test."""
    r = rng(seed + 21)
    S = 3
    # the cord: a floating curve from the bow's knot to the tag's hole
    a, b = cord
    mid = (a + b) / 2 + np.array([-0.05, 0.16, -0.10])
    t = np.linspace(0, 1, 160)[:, None]
    pts = (1 - t) ** 2 * a + 2 * (1 - t) * t * mid + t * t * b
    sx, sy = hd_project(pts)
    dz = np.linalg.norm(pts, axis=-1)
    im = Image.new('L', (W * S, H * S), 0)
    dr = ImageDraw.Draw(im)
    dr.line([(x * S, y * S) for x, y in zip(sx, sy)], fill=255, width=int(2.6 * S), joint='curve')
    cm = np.asarray(im.resize((W, H), Image.LANCZOS)).astype(F) / 255
    dz_img = np.zeros((H, W), F)
    for i in range(len(pts) - 1):
        cv2.line(dz_img, (int(sx[i]), int(sy[i])), (int(sx[i + 1]), int(sy[i + 1])), float(dz[i]), 5)
    vis = (dep > dz_img - 0.05) | (dz_img == 0)
    cm = cm * vis
    tw = 0.5 + 0.5 * np.sin(np.linspace(0, 60, 160))
    tw_img = np.zeros((H, W), F)
    for i in range(len(pts) - 1):
        cv2.line(tw_img, (int(sx[i]), int(sy[i])), (int(sx[i + 1]), int(sy[i + 1])), float(tw[i]), 5)
    ccol = (hd_lin('#C89A52')[None, None, :] * (0.55 + 0.75 * tw_img[..., None])).astype(F)
    img = img * (1 - cm[..., None]) + ccol * cm[..., None]
    # gold flecks
    im = Image.new('RGBA', (W * S, H * S), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    fl = []
    n = 0
    while n < 85:
        x, y = r.uniform(30, 870), r.uniform(880, 1590)
        if y < 1000 and 200 < x < 700:
            continue
        z = r.uniform(9.3, 12.8)
        fl.append((x, y, z))
        n += 1
    for x, y, z in [(r.uniform(40, 150), r.uniform(560, 880), 12.5) for _ in range(4)] + \
                   [(r.uniform(760, 860), r.uniform(600, 880), 12.5) for _ in range(4)]:
        fl.append((x, y, z))
    for x, y, z in fl:
        if dep[int(y), int(x)] < z * 1.001:
            continue
        L = r.uniform(3.5, 8.0) * 10.5 / z
        wd = L * r.uniform(0.35, 0.7)
        an = r.uniform(0, np.pi)
        br = r.random() ** 2
        c = (np.array(hexc('#B9893A')) * (0.75 + 0.4 * br) + np.array([255, 240, 200]) * 0.3 * br ** 3)
        c = tuple(int(min(255, v)) for v in c) + (235,)
        pts = [(x + np.cos(an + k * np.pi / 2) * (L if k % 2 == 0 else wd) / 2, y + np.sin(an + k * np.pi / 2) * (L if k % 2 == 0 else wd) / 2) for k in range(4)]
        dr.polygon([(px * S, py * S) for px, py in pts], fill=c)
    im = im.resize((W, H), Image.LANCZOS)
    arr = np.asarray(im).astype(F) / 255
    img = img * (1 - arr[..., 3:]) + (arr[..., :3] ** 2.2) * arr[..., 3:]
    return img


def hd_tone(x):
    k = 0.82
    return np.where(x < k, x, k + (1 - k) * (1 - np.exp(-(x - k) / (1 - k))))


def d_hadaya(seed=331):
    T = hd_tiles(seed)
    P, cord, groups = hd_scene(seed)
    occ = hd_occluders(P)
    bd = hd_backdrop(P, seed)
    img, dep, cov = hd_trace(P, occ, bd, T, seed)
    img = hd_extras(img, dep, cord, seed)
    # a slight depth of field: the farthest boxes and the nearest one go a little soft
    for grp in groups:
        z = P[grp[0]].bc[2]
        s = 95.0 * abs(1 / z - 1 / 10.8)
        if s < 0.7:
            continue
        m = np.zeros((H, W), F)
        for j in grp:
            if j in cov:
                m += cov[j]
        m = np.clip(m, 0, 1)
        ys, xs = np.nonzero(m > 0)
        if len(ys) == 0:
            continue
        pad = int(4 * s) + 2
        y0, y1, x0, x1 = max(0, ys.min() - pad), min(H, ys.max() + pad), max(0, xs.min() - pad), min(W, xs.max() + pad)
        sub, mm = img[y0:y1, x0:x1], m[y0:y1, x0:x1]
        bl = cv2.GaussianBlur(sub * mm[..., None], (0, 0), s)
        ba = cv2.GaussianBlur(mm, (0, 0), s)
        lay = bl / np.maximum(ba, 1e-4)[..., None]
        a = np.clip(ba, 0, 1)[..., None]
        img[y0:y1, x0:x1] = sub * (1 - a) + lay * a
    # a light bloom round the brightest glints
    hi = np.clip(img - 0.9, 0, None)
    img = img + cv2.GaussianBlur(hi, (0, 0), 3) * 0.35 + cv2.GaussianBlur(hi, (0, 0), 14) * 0.25
    img = np.power(np.clip(hd_tone(img * 1.04), 0, 1), 1 / 2.2).astype(F)
    return finish(img, 0.08, 0.008, seed + 9)

