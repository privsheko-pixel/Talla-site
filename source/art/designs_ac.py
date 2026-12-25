"""Invitation backgrounds, part AC: a handmade felt cradle mobile with Emirati motifs, «دوّارة المهد» (Emirati; newborn,
birthday). A pale driftwood branch hangs across the top of a calm limewashed nursery wall. From it, cotton threads
strung with wool felt balls and wooden beads carry stuffed felt shapes edged in blanket stitch: a puffy cloud with a
crescent moon and a little star hanging under it, a dhow with a lateen sail riding a felt wave, a camel in a festive
saddle cloth with tassels, and a date palm heavy with dates on its mound of sand. Soft window light from the upper left
throws their shadows on the wall; the lower half of the card stays quiet for the text.

Everything is worked at twice the card's size (S = 2) and brought down at the end. A felt piece is a pillow: its height
rises from the stitched seam to a soft crown, its surface is a tangle of short fibres (directional noises), stray
fibres stand out of its silhouette, and a blanket stitch runs round its edge with a leg in to every loop (Felt)."""
import numpy as np
import cv2
from kit import *  # noqa: F401,F403
from kit import H, W, C, F, fbm, blur, comp, grid, rng, hexc, ramp, finish, shift
from lib import vnoise

S = 2
HH, WW = H * S, W * S


def ac_unit(v):
    v = np.array(v, F)
    return v / np.linalg.norm(v)


LIGHT = ac_unit((-0.50, -0.64, 0.58))        # soft window light from the upper left


def ac_curve(pts, n=14, closed=False):
    """Catmull-Rom curve through a few control points."""
    p = np.array(pts, F)
    p = np.vstack([p[-1:], p, p[:2]]) if closed else np.vstack([p[:1], p, p[-1:]])
    out = []
    for i in range(1, len(p) - 2):
        p0, p1, p2, p3 = p[i - 1], p[i], p[i + 1], p[i + 2]
        for t in np.linspace(0, 1, n, endpoint=False):
            t2, t3 = t * t, t * t * t
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    if not closed:
        out.append(p[-2])
    return np.array(out, F)


class Xf:
    """Local shape coordinates (origin where the thread holds it, y down) -> card: mirror, scale, turn, move."""

    def __init__(self, ax, ay, rot=0.0, sc=1.0, fl=1):
        self.ax, self.ay, self.rot, self.sc, self.fl = ax, ay, rot, sc, fl
        self.c, self.s = np.cos(rot), np.sin(rot)

    def __call__(self, pts):
        p = np.array(pts, F).reshape(-1, 2) * self.sc
        x, y = p[:, 0] * self.fl, p[:, 1]
        return np.stack([x * self.c - y * self.s + self.ax, x * self.s + y * self.c + self.ay], 1)

    def inv(self, xx, yy):
        dx, dy = xx - self.ax, yy - self.ay
        x = (dx * self.c + dy * self.s) / self.sc
        y = (-dx * self.s + dy * self.c) / self.sc
        return x * self.fl, y

    def ang(self, deg):
        return self.fl * deg + float(np.rad2deg(self.rot))


class Win:
    """A window of the 2x canvas around some card points, with drawing in card coordinates."""

    def __init__(self, pts, pad=30):
        p = np.array(pts, F).reshape(-1, 2)
        self.x0 = int(max(0, np.floor((p[:, 0].min() - pad) * S)))
        self.y0 = int(max(0, np.floor((p[:, 1].min() - pad) * S)))
        self.x1 = int(min(WW, np.ceil((p[:, 0].max() + pad) * S)))
        self.y1 = int(min(HH, np.ceil((p[:, 1].max() + pad) * S)))
        self.sl = (slice(self.y0, self.y1), slice(self.x0, self.x1))
        self.shape = (self.y1 - self.y0, self.x1 - self.x0)

    def q(self, pts):
        p = np.array(pts, F).reshape(-1, 2)
        return np.round((p * S - np.array([self.x0, self.y0], F)) * 16).astype(np.int32)

    def zeros(self):
        return np.zeros(self.shape, np.uint8)

    def poly(self, m, pts, v=255):
        cv2.fillPoly(m, [self.q(pts)], v, cv2.LINE_AA, 4)
        return m

    def disc(self, m, c, r, v=255):
        cv2.circle(m, tuple(int(t) for t in self.q([c])[0]), int(round(r * S * 16)), v, -1, cv2.LINE_AA, 4)
        return m

    def ell(self, m, c, rx, ry, ang_deg=0.0, v=255):
        cv2.ellipse(m, tuple(int(t) for t in self.q([c])[0]), (int(round(rx * S * 16)), int(round(ry * S * 16))), ang_deg, 0, 360, v, -1, cv2.LINE_AA, 4)
        return m

    def stroke(self, m, pts, w, v=255, closed=False):
        cv2.polylines(m, [self.q(pts)], closed, v, max(1, int(round(w * S))), cv2.LINE_AA, 4)
        return m

    def grid(self):
        yy, xx = np.mgrid[self.y0:self.y1, self.x0:self.x1].astype(F)
        return xx / S, yy / S


def ac_f(m):
    return m.astype(F) / 255.0


def ac_round(m, s, g=3.0):
    """Round off the corners of a mask (felt is cut with scissors and then stuffed)."""
    return np.clip((blur(m, s * S) - 0.5) * g + 0.5, 0, 1)


def ac_dashes(win, pts, dash, gap, w):
    """A running stitch along a polyline (card coords): dash, gap, dash..."""
    p = np.array(pts, F)
    seg = np.hypot(*np.diff(p, axis=0).T)
    cum = np.concatenate([[0.0], np.cumsum(seg)])
    L = float(cum[-1])
    m = win.zeros()
    t = gap * 0.5
    while t + dash <= L:
        ts = np.linspace(t, t + dash, 4)
        i = np.clip(np.searchsorted(cum, ts, side='right') - 1, 0, len(seg) - 1)
        f = ((ts - cum[i]) / np.maximum(seg[i], 1e-6))[:, None]
        q = p[i] + (p[i + 1] - p[i]) * f
        win.stroke(m, q, w)
        t += dash + gap
    return ac_f(m)


# ------------------------------------------------------------------ surfaces
def ac_fibrous(seed, L=9, k=8, cells=110):
    """Felt: white noise smeared along short random directions, each direction strong in its own small patches."""
    r = rng(seed)
    n = r.standard_normal((HH, WW)).astype(F)
    acc = np.zeros((HH, WW), F)
    c = L // 2
    for i in range(k):
        th = (i + r.random() * 0.7) * np.pi / k
        ker = np.zeros((L, L), F)
        dx, dy = np.cos(th) * c, np.sin(th) * c
        cv2.line(ker, (int(round(c - dx)), int(round(c - dy))), (int(round(c + dx)), int(round(c + dy))), 1.0, 1, cv2.LINE_AA)
        ker /= ker.sum()
        f = cv2.filter2D(n, -1, ker, borderType=cv2.BORDER_REFLECT)
        acc += f * vnoise(HH, WW, cells, seed + 13 * i + 1) ** 2
    acc = acc / (acc.std() + 1e-6)
    pills = blur(r.standard_normal((HH, WW)).astype(F), 0.9)
    return acc * 0.8 + pills / (pills.std() + 1e-6) * 0.45


def ac_wall(seed):
    """A limewashed nursery wall in warm cream, lit from a window on the upper left."""
    x, y = grid(HH, WW)
    u, v = x / WW, y / HH
    t = np.clip(0.68 * v + 0.28 * u, 0, 1)
    img = ramp(t, [(0.0, hexc('FBF4EA')), (0.40, hexc('F7EBDC')), (1.0, hexc('F0DFC9'))])
    cloud = fbm(HH, WW, 4, 5, seed) - 0.5
    k = 61
    ker = np.zeros((k, k), F)
    cv2.line(ker, (0, k // 2 + 14), (k - 1, k // 2 - 14), 1.0, 1)
    ker /= ker.sum()
    sweep = cv2.filter2D(fbm(HH, WW, 90, 3, seed + 1) - 0.5, -1, ker)
    sweep = sweep / (np.abs(sweep).max() + 1e-6)
    ker2 = np.zeros((k, k), F)
    cv2.line(ker2, (0, k // 2 - 18), (k - 1, k // 2 + 18), 1.0, 1)
    ker2 /= ker2.sum()
    sweep2 = cv2.filter2D(fbm(HH, WW, 90, 3, seed + 2) - 0.5, -1, ker2)
    sweep2 = sweep2 / (np.abs(sweep2).max() + 1e-6)
    lum = 1 + 0.075 * cloud + 0.018 * sweep + 0.014 * sweep2
    glow_ = np.exp(-(((u - 0.10) / 0.62) ** 2 + ((v - 0.02) / 0.50) ** 2))
    img = img * lum[..., None] * (0.94 + 0.075 * glow_)[..., None]
    # a soft mural along the bottom: two dunes brushed on in sand tones, a shade or two deeper than the wall
    xs = np.arange(WW, dtype=F) / S
    wob = fbm(4, WW, 5, 2, seed + 7)[0] - 0.5
    for xp, yb, amp, wd, col, k_ in ((650, 1508, 76, 270, '#EBD8BE', 0.62), (190, 1552, 70, 250, '#E5CDAC', 0.70)):
        top = (yb - amp * np.exp(-((xs - xp) / wd) ** 2) - 10 * wob) * S
        edge = np.clip((y - top[None, :]) / (2.5 * S), 0, 1)
        slip = 1 - 0.05 * np.clip((x / S - xp) / 120, 0, 1)[...]
        brush = 1 + 0.04 * (fbm(HH, WW, 40, 3, seed + 9 + xp) - 0.5) + 0.03 * sweep
        img = comp(img, C(col)[None, None, :] * (brush * slip)[..., None] * (0.97 + 0.04 * glow_)[..., None], edge * k_)
    return img.astype(F)


# ------------------------------------------------------------------ the felt workshop
class Felt:
    def __init__(self, img, seed):
        self.img = img
        self.tex = ac_fibrous(seed + 1)
        self.wisp = ac_fibrous(seed + 2, L=19, k=6, cells=60)
        self.mot = fbm(HH, WW, 26, 3, seed + 3) - 0.5
        self.r = rng(seed + 4)

    # a thread (embroidery floss or cotton cord): a little round, with its own tiny shadow
    def thread(self, win, tm, col, sh=(0.7, 1.1, 0.7, 0.40), shine=0.10):
        sl = win.sl
        img = self.img
        if sh:
            a = blur(shift(tm, int(round(sh[0] * S)), int(round(sh[1] * S))), sh[2] * S) * sh[3]
            img[sl] *= (1 - a[..., None] * np.array([0.95, 0.92, 0.88], F))
        z = blur(tm, 0.6 * S) * 1.6 * S
        gy, gx = np.gradient(z)
        n = np.dstack([-gx, -gy, np.ones_like(z)])
        n /= np.linalg.norm(n, axis=2, keepdims=True)
        d = np.clip(((n * LIGHT).sum(2) + 0.30) / 1.30, 0, 1)
        o = C(col) * (0.55 + 0.55 * d)[..., None]
        hv = ac_unit(LIGHT + np.array([0, 0, 1], F))
        o = o + (np.clip((n * hv).sum(2), 0, 1) ** 24 * shine)[..., None]
        img[sl] = comp(img[sl], np.clip(o, 0, 1), np.clip(tm, 0, 1))

    def blanket(self, win, m, solid, sp, depth, w):
        """Blanket stitch round a piece: a thread along the rim and a leg in to every loop. Returns (all, legs)."""
        cs, _ = cv2.findContours(solid, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        gm = blur(m, 2.2 * S)
        gy, gx = np.gradient(gm)
        out = np.zeros(m.shape, np.uint8)
        legs = np.zeros(m.shape, np.uint8)
        th = max(1, int(round(w * S)))
        hgt, wid = m.shape
        for c in cs:
            if len(c) < 24:
                continue
            c = c[:, 0, :].astype(F)
            cc = np.vstack([c, c[:1]])
            seg = np.hypot(*np.diff(cc, axis=0).T)
            L = float(seg.sum())
            n = int(L / (sp * S))
            if n < 5:
                continue
            cum = np.concatenate([[0.0], np.cumsum(seg)])
            ts = (np.arange(n) + 0.5) * L / n
            i = np.clip(np.searchsorted(cum, ts, side='right') - 1, 0, len(seg) - 1)
            f = ((ts - cum[i]) / np.maximum(seg[i], 1e-6))[:, None]
            p = cc[i] + (cc[i + 1] - cc[i]) * f
            xi = np.clip(p[:, 0].astype(int), 0, wid - 1)
            yi = np.clip(p[:, 1].astype(int), 0, hgt - 1)
            nv = np.stack([gx[yi, xi], gy[yi, xi]], 1)
            nv /= np.linalg.norm(nv, axis=1, keepdims=True) + 1e-9
            jit = self.r.normal(0, 0.35 * S, (n, 2))
            rim = p - nv * 0.5 * S
            inner = p + nv * depth * S + jit
            cv2.polylines(out, [np.round(rim * 16).astype(np.int32)], True, 255, th, cv2.LINE_AA, 4)
            for a, b in zip(rim, inner):
                q = np.round(np.array([a, b]) * 16).astype(int)
                p1, p2 = (int(q[0][0]), int(q[0][1])), (int(q[1][0]), int(q[1][1]))
                cv2.line(out, p1, p2, 255, th, cv2.LINE_AA, 4)
                cv2.line(legs, p1, p2, 255, th, cv2.LINE_AA, 4)
        return ac_f(out), ac_f(legs)

    def piece(self, win, m, col, up=6.0, edge=10.0, fuzz=1.0, st=None, sp=8.0, depth=5.0, sw=1.35, crease=0.22,
              contact=None, deco=(), tk=1.0):
        """A stuffed felt piece over mask m (window coords). st = blanket stitch colour; deco = [(thread mask, colour)]."""
        sl = win.sl
        img = self.img
        c = C(col)
        solid = (m > 0.5).astype(np.uint8)
        if not solid.any():
            return
        if contact:                                     # a small shadow on whatever it is sewn on
            dx, dy, s_, k = contact
            a = blur(shift(m, int(round(dx * S)), int(round(dy * S))), s_ * S) * k
            img[sl] *= (1 - a[..., None] * np.array([0.92, 0.88, 0.84], F))
        dt = cv2.distanceTransform(solid, cv2.DIST_L2, 5).astype(F)
        t = np.clip(dt / (edge * S), 0, 1)
        z = up * S * np.sqrt(np.clip(1 - (1 - t) ** 2, 0, 1))
        tx = self.tex[sl]
        z = z + 0.20 * tk * S * tx * np.clip(dt / (2.0 * S), 0, 1)
        sm = legs = None
        if st is not None:
            sm, legs = self.blanket(win, m, solid, sp, depth, sw)
            z = z - 1.0 * S * blur(legs, 0.9 * S)
        for dm, _ in deco:
            z = z - 0.7 * S * blur(dm, 0.9 * S)
        gy, gx = np.gradient(blur(z, 0.6 * S))
        n = np.dstack([-gx, -gy, np.ones_like(z)])
        n /= np.linalg.norm(n, axis=2, keepdims=True)
        ndl = (n * LIGHT).sum(2)
        d = np.clip((ndl + 0.45) / 1.45, 0, 1)
        alb = c[None, None, :] * (1 + tk * (0.040 * tx + 0.060 * self.mot[sl]))[..., None]
        o = alb * (0.48 + 0.62 * d)[..., None]
        o = o * (1 - (1 - alb) * ((1 - d) * 0.34)[..., None])            # shade is a deeper version of the colour
        rimlit = np.clip(1 - n[..., 2], 0, 1) ** 1.3 * np.clip(-(n[..., 0] * 0.62 + n[..., 1] * 0.78), 0, 1)
        o = o + (rimlit * 0.12)[..., None] * (0.55 + 0.45 * alb)          # fibres catching the light at the turn
        o = o * (1 - crease * np.exp(-dt / (1.25 * S)))[..., None]       # the seam where front and back are sewn
        if fuzz:
            dout = cv2.distanceTransform(1 - solid, cv2.DIST_L2, 5).astype(F)
            wf = np.clip(self.wisp[sl] * 0.50 + 0.22, 0, 1)
            af = np.exp(-dout / (1.35 * S)) * wf * 0.60 * fuzz * (1 - m)
            img[sl] = comp(img[sl], np.clip(c * 0.97, 0, 1)[None, None, :] * np.ones_like(img[sl]), af)
        img[sl] = comp(img[sl], np.clip(o, 0, 1), m)
        if sm is not None:
            self.thread(win, sm, st)
        for dm, dc in deco:
            self.thread(win, dm, dc)

    def ball(self, cx, cy, r, col, fuzz=1.0):
        """A wool felt ball, with the thread running through it."""
        win = Win([(cx - r, cy - r), (cx + r, cy + r)], pad=8)
        sl = win.sl
        img = self.img
        xx, yy = win.grid()
        dx, dy = (xx - cx) / r, (yy - cy) / r
        rr = dx * dx + dy * dy
        rad = np.sqrt(rr)
        m = np.clip((1 - rad) * r * S + 0.5, 0, 1)
        nz = np.sqrt(np.clip(1 - rr, 0, 1))
        tx = self.tex[sl]
        gy, gx = np.gradient(blur(tx, 0.8 * S))
        n = np.dstack([dx - 0.35 * gx, dy - 0.35 * gy, nz + 0.05])
        n /= np.linalg.norm(n, axis=2, keepdims=True)
        d = np.clip(((n * LIGHT).sum(2) + 0.45) / 1.45, 0, 1)
        c = C(col)
        alb = c[None, None, :] * (1 + 0.045 * tx + 0.05 * self.mot[sl])[..., None]
        o = alb * (0.46 + 0.65 * d)[..., None]
        o = o * (1 - (1 - alb) * ((1 - d) * 0.34)[..., None])
        o = o + (np.clip(1 - nz, 0, 1) ** 1.5 * np.clip(-(dx * 0.62 + dy * 0.78), 0, 1) * 0.12)[..., None] * (0.55 + 0.45 * alb)
        o = o * (1 - 0.18 * np.clip(dy, 0, 1) ** 2 * np.clip(1 - nz, 0, 1))[..., None]
        if fuzz:
            dout = np.clip((rad - 1) * r, 0, None) * S
            wf = np.clip(self.wisp[sl] * 0.50 + 0.25, 0, 1)
            af = np.exp(-dout / (1.7 * S)) * wf * 0.64 * fuzz * (1 - m)
            img[sl] = comp(img[sl], np.clip(c * 0.97, 0, 1)[None, None, :] * np.ones_like(img[sl]), af)
        img[sl] = comp(img[sl], np.clip(o, 0, 1), m)

    def bead(self, cx, cy, r, col='#D9B98F'):
        """A turned wooden bead, a touch flattened, oiled."""
        win = Win([(cx - r, cy - r), (cx + r, cy + r)], pad=6)
        sl = win.sl
        img = self.img
        xx, yy = win.grid()
        dx, dy = (xx - cx) / r, (yy - cy) / (r * 0.86)
        rr = dx * dx + dy * dy
        m = np.clip((1 - np.sqrt(rr)) * r * S + 0.5, 0, 1)
        nz = np.sqrt(np.clip(1 - rr, 0, 1))
        n = np.dstack([dx, dy, nz + 0.02])
        n /= np.linalg.norm(n, axis=2, keepdims=True)
        d = np.clip(((n * LIGHT).sum(2) + 0.25) / 1.25, 0, 1)
        grain_ = 0.5 + 0.5 * np.sin(dy * 9.0 + 2.2 * (fbm(*win.shape, 6, 2, int(cx * 7 + cy)) - 0.5) * 3)
        alb = C(col)[None, None, :] * (0.90 + 0.14 * grain_)[..., None]
        o = alb * (0.38 + 0.72 * d)[..., None]
        hv = ac_unit(LIGHT + np.array([0, 0, 1], F))
        o = o + (np.clip((n * hv).sum(2), 0, 1) ** 40 * 0.35)[..., None]
        hole = np.exp(-((dx / 0.22) ** 2 + ((np.abs(dy) - 1.0) / 0.25) ** 2))
        o = o * (1 - 0.45 * hole)[..., None]
        img[sl] = comp(img[sl], np.clip(o, 0, 1), m)


# ------------------------------------------------------------------ the shapes (local coordinates, origin at the thread)
MOON_O, MOON_R = np.array([0.0, 72.0]), 70.0
MOON_I, MOON_RI = np.array([34.0, 56.0]), 57.0


def moon_tip():
    """The crescent's lower horn tip (where the two circles meet), local coordinates."""
    co, R, ci, ri = MOON_O, MOON_R, MOON_I, MOON_RI
    dvec = ci - co
    dd = np.linalg.norm(dvec)
    a = (R * R - ri * ri + dd * dd) / (2 * dd)
    hh = np.sqrt(max(R * R - a * a, 0))
    p0 = co + a * dvec / dd
    perp = np.array([-dvec[1], dvec[0]]) / dd
    return max([p0 + hh * perp, p0 - hh * perp], key=lambda t: t[1])


def sh_star(r=26.0, inner=0.50, rot=0.0):
    pts = []
    for i in range(10):
        a = -np.pi / 2 + rot + i * np.pi / 5
        rr = r if i % 2 == 0 else r * inner
        pts.append((rr * np.cos(a), rr * np.sin(a)))
    return pts


def leaf(x0, y0, ang, L, w, bend=0.25, n=16):
    """A long felt leaf from (x0, y0), its tip drooping by `bend` (radians over its length)."""
    pts_c = []
    x, y = x0, y0
    for i in range(n + 1):
        pts_c.append((x, y))
        a = ang + bend * (i / n) ** 1.4
        x += np.cos(a) * L / n
        y += np.sin(a) * L / n
    pc = np.array(pts_c, F)
    tg = np.gradient(pc, axis=0)
    tg /= np.linalg.norm(tg, axis=1, keepdims=True) + 1e-9
    nv = np.stack([-tg[:, 1], tg[:, 0]], 1)
    tt = np.linspace(0, 1, n + 1)
    wd = w * np.sin(np.pi * np.clip(tt * 0.94 + 0.06, 0, 1)) ** 0.75 * (1 - 0.25 * tt)
    s1 = pc + nv * wd[:, None]
    s2 = pc - nv * wd[:, None]
    return np.vstack([s1, s2[::-1]]), pc


def mk_cloud(xf):
    win = Win(xf([(-104, -8), (110, -8), (110, 124), (-104, 124)]), pad=20)
    m = win.zeros()
    for cx, cy, rr_ in ((-54, 64, 33), (-15, 45, 45), (34, 53, 38), (68, 76, 27)):
        win.disc(m, xf([(cx, cy)])[0], rr_ * xf.sc)
    win.poly(m, xf([(-86, 70), (92, 70), (92, 104), (-86, 104)]))
    for cx, cy in ((-86, 87), (92, 88)):
        win.disc(m, xf([(cx, cy)])[0], 17 * xf.sc)
    return win, ac_round(ac_f(m), 2.0)


def mk_moon(xf, star_off=(6, 48), star_r=30):
    tip = xf([moon_tip()])[0]
    sc_ = (tip[0] + star_off[0], tip[1] + star_off[1])
    win = Win(np.vstack([xf([(-76, -6), (76, -6), (76, 150), (-76, 150)]), [(sc_[0] - star_r, sc_[1] + star_r)]]), pad=20)
    xx, yy = win.grid()
    lx, ly = xf.inv(xx, yy)
    d_o = np.hypot(lx - MOON_O[0], ly - MOON_O[1])
    d_i = np.hypot(lx - MOON_I[0], ly - MOON_I[1])
    k = S * xf.sc
    moon = np.clip((MOON_R - d_o) * k + 0.5, 0, 1) * np.clip((d_i - MOON_RI) * k + 0.5, 0, 1)
    moon = ac_round(moon, 1.6)
    sm = win.zeros()
    win.poly(sm, np.array(sh_star(star_r, 0.50, 0.2), F) + np.array(sc_, F))
    star = ac_round(ac_f(sm), 2.2, 3.4)
    th = win.zeros()
    win.stroke(th, [(tip[0] - 1, tip[1] - 6), (sc_[0], sc_[1] - star_r + 3)], 1.6)
    return win, moon, star, ac_f(th)


def mk_dhow(xf):
    win = Win(xf([(-158, -50), (158, -50), (158, 256), (-158, 256)]), pad=24)
    sail_pts = np.vstack([ac_curve([(-104, 98), (-40, 54), (20, 14), (90, -30)], 8),
                          ac_curve([(90, -30), (86, 40), (72, 96), (62, 128)], 8)[1:],
                          ac_curve([(62, 128), (10, 122), (-50, 112), (-104, 98)], 8)[1:]])
    m = win.zeros()
    win.poly(m, xf(sail_pts))
    sail = ac_round(ac_f(m), 1.4)
    seams = []
    for f_ in (0.30, 0.52, 0.74):
        top = np.array([-104 + 194 * f_, 98 - 128 * f_])
        bot = np.array([-104 + 166 * f_ * 1.02, 98 + 30 * f_ + 6])
        mid = (top + bot) / 2 + np.array([7, 0])
        seams.append(ac_dashes(win, xf(ac_curve([top + (4, 9), mid, bot - (0, 8)], 6)), 6.0, 4.5, 1.25))
    seam = np.clip(sum(seams), 0, 1)
    m = win.zeros()
    win.stroke(m, xf([(-118, 107), (100, -37)]), 6.5)
    yard = ac_f(m)
    m = win.zeros()
    win.stroke(m, xf([(8, 152), (-3, -6)]), 8.0)
    mast = ac_f(m)
    hull_pts = ac_curve([(-142, 100), (-124, 124), (-98, 141), (-40, 150), (22, 150), (78, 142), (106, 122), (114, 124),
                         (110, 166), (80, 198), (14, 212), (-54, 204), (-106, 176), (-132, 134)], 10, closed=True)
    m = win.zeros()
    win.poly(m, xf(hull_pts))
    hull = ac_round(ac_f(m), 1.3)
    gun_top = ac_curve([(-132, 112), (-118, 130), (-98, 144), (-40, 153), (22, 153), (78, 145), (108, 128)], 8)
    gun_bot = gun_top + np.array([0, 8.5], F)
    m = win.zeros()
    win.poly(m, xf(np.vstack([gun_top, gun_bot[::-1]])))
    gun = ac_round(ac_f(m) * hull, 0.8, 2.4)
    tri = win.zeros()
    for t_ in np.linspace(0.16, 0.92, 9):
        i_ = int(t_ * (len(gun_top) - 1))
        p_ = gun_top[i_] + np.array([0, 1.8], F)
        win.stroke(tri, xf([p_ + (-3.6, 5.4), p_ + (0, 0.6), p_ + (3.6, 5.4)]), 1.15)
    tri = ac_f(tri)
    wt = ac_curve([(-152, 194), (-124, 184), (-96, 196), (-66, 183), (-36, 196), (-6, 183), (24, 196), (54, 183), (84, 196), (114, 183), (150, 194)], 6)
    wb = ac_curve([(150, 194), (154, 214), (110, 226), (50, 220), (-10, 228), (-70, 220), (-130, 228), (-154, 216), (-152, 194)], 6)
    m = win.zeros()
    win.poly(m, xf(np.vstack([wt, wb[1:]])))
    wave = ac_round(ac_f(m), 1.9)
    wave_st = ac_dashes(win, xf(wt[4:-4] + np.array([0, 13], F)), 6.5, 4.5, 1.25)
    wb2 = ac_curve([(-142, 212), (-104, 203), (-66, 214), (-28, 203), (10, 214), (48, 203), (86, 214), (124, 203), (146, 214),
                    (144, 236), (104, 246), (50, 240), (-6, 248), (-62, 240), (-116, 247), (-146, 234)], 6, closed=True)
    m = win.zeros()
    win.poly(m, xf(wb2))
    wave2 = ac_round(ac_f(m), 1.9)
    m = win.zeros()
    win.poly(m, xf([(88, -34), (128, -23), (92, -16)]))
    pennant = ac_round(ac_f(m), 0.8, 2.6)
    layers = [
        (wave2, dict(col='#7FA9C3', up=6.0, edge=10, st='#E8F2F7', sp=8.5, depth=4.5)),
        (sail, dict(col='#F8F2E7', up=5.0, edge=11, st='#D79A82', sp=8.0, depth=4.5, deco=[(seam, '#D79A82')], tk=0.7)),
        (pennant, dict(col='#E9A9A0', up=2.5, edge=5, st=None, contact=(1.0, 1.5, 1.2, 0.3))),
        (yard, dict(col='#8A5D3C', up=3.5, edge=3.5, st=None, fuzz=0.5, contact=(1.2, 2.0, 1.6, 0.35))),
        (mast, dict(col='#7D5235', up=4.0, edge=4.0, st=None, fuzz=0.5, contact=(1.5, 2.2, 1.8, 0.35))),
        (hull, dict(col='#C98C5E', up=8.0, edge=13, st='#FBF3E6', sp=8.5, depth=5.5, contact=(1.8, 2.6, 2.4, 0.35))),
        (gun, dict(col='#F4E7D2', up=2.5, edge=4, st=None, fuzz=0.4, contact=(0.8, 1.4, 1.0, 0.30), deco=[(tri, '#C98C5E')])),
        (wave, dict(col='#A6CADC', up=7.0, edge=12, st='#FFFFFF', sp=8.5, depth=5.0, contact=(1.8, 2.8, 2.6, 0.38), deco=[(wave_st, '#FFFFFF')])),
    ]
    return win, layers, np.clip(sail + yard + mast + hull + wave + wave2 + pennant, 0, 1)


def mk_palm(xf):
    win = Win(xf([(-112, -14), (112, -14), (112, 256), (-112, 256)]), pad=22)
    crown = (0.0, 62.0)
    tl = ac_curve([(-9, 60), (-10, 110), (-9, 160), (-14, 206)], 8)
    tr = ac_curve([(9, 60), (10, 110), (13, 160), (18, 206)], 8)
    m = win.zeros()
    win.poly(m, xf(np.vstack([tl, tr[::-1]])))
    trunk = ac_round(ac_f(m), 1.2)
    bark = win.zeros()
    for yb in np.arange(80, 200, 14):
        win.stroke(bark, xf([(-10, yb - 4), (0, yb + 3), (11, yb - 4)]), 1.25)
    bark = ac_f(bark) * trunk
    m = win.zeros()
    win.ell(m, xf([(2, 212)])[0], 60 * xf.sc, 36 * xf.sc, xf.ang(0))
    win.poly(m, xf([(-66, 212), (70, 212), (70, 256), (-66, 256)]), 0)
    mound = ac_round(ac_f(m), 1.6)
    mound_st = ac_dashes(win, xf(ac_curve([(-44, 204), (-24, 189), (4, 184), (32, 189), (50, 203)], 6)), 5.5, 4.5, 1.2)
    leaves = []
    for ang, L, wd, col, bend in ((-96, 64, 12, '#8FAA82', 0.10), (-140, 78, 13, '#A3BC95', -0.55), (-56, 78, 13, '#9DB48E', 0.55),
                                  (-178, 84, 12.5, '#8FAA82', -0.75), (0, 84, 12.5, '#A3BC95', 0.75), (-160, 72, 11, '#B2C6A3', -0.9), (-20, 72, 11, '#86A27A', 0.9)):
        pts_, axis_ = leaf(crown[0], crown[1], np.deg2rad(ang), L, wd, bend)
        m = win.zeros()
        win.poly(m, xf(pts_))
        lm = ac_round(ac_f(m), 1.0, 2.6)
        vein = ac_dashes(win, xf(axis_[2:-3]), 5.0, 3.8, 1.15)
        leaves.append((lm, col, vein))
    dates = []
    for k_, (dx_, dy_) in enumerate(((-15, 72), (-4, 76), (8, 73), (17, 68), (-10, 85), (3, 88), (13, 83), (-1, 99))):
        dates.append((xf([(dx_, dy_)])[0], (7.2 if k_ % 3 else 6.6) * xf.sc, '#C8773E' if k_ % 2 else '#AF5C2D'))
    layers = [(trunk, dict(col='#A3724C', up=6.0, edge=8, st=None, deco=[(bark, '#6E4A30')])),
              (mound, dict(col='#E9D3AA', up=6.5, edge=11, st='#B98E5E', sp=7.5, depth=4.5, deco=[(mound_st, '#B98E5E')], contact=(1.5, 2.5, 2.0, 0.35)))]
    for lm, col, vein in leaves[3:] + leaves[:3]:
        layers.append((lm, dict(col=col, up=4.5, edge=7, st=None, deco=[(vein, '#F4EEDF')], contact=(1.4, 2.4, 2.0, 0.34))))
    allm = np.clip(trunk + mound + sum(l_[0] for l_ in leaves), 0, 1)
    xx, yy = win.grid()
    for (cx_, cy_), rr_, _ in dates:
        allm = np.maximum(allm, np.clip(rr_ + 1 - np.hypot(xx - cx_, yy - cy_), 0, 1))
    return win, layers, dates, allm


def mk_camel(xf):
    win = Win(xf([(-160, -30), (112, -30), (112, 196), (-160, 196)]), pad=22)
    m = win.zeros()
    win.ell(m, xf([(8, 40)])[0], 44 * xf.sc, 37 * xf.sc, xf.ang(-3))          # hump
    win.ell(m, xf([(6, 76)])[0], 80 * xf.sc, 36 * xf.sc, xf.ang(-2))          # body
    win.stroke(m, xf(ac_curve([(-56, 74), (-80, 56), (-94, 30), (-102, 6)], 8)), 30 * xf.sc)   # neck
    win.ell(m, xf([(-114, 2)])[0], 27 * xf.sc, 16 * xf.sc, xf.ang(-12))     # head
    win.ell(m, xf([(-131, 9)])[0], 13 * xf.sc, 11 * xf.sc, xf.ang(0))       # muzzle
    win.ell(m, xf([(-100, -13)])[0], 6 * xf.sc, 9 * xf.sc, xf.ang(-20))     # ear
    for lx_, top_, bot_ in ((-57, 96, 172), (-28, 98, 170), (34, 98, 172), (64, 96, 169)):
        win.poly(m, xf([(lx_ - 9.5, top_), (lx_ + 9.5, top_), (lx_ + 7.5, bot_ - 6), (lx_ - 7.5, bot_ - 6)]))
        win.ell(m, xf([(lx_, bot_ - 6)])[0], 10.5 * xf.sc, 7.5 * xf.sc, xf.ang(0))
        win.disc(m, xf([(lx_ + 0.5, (top_ + bot_) / 2 + 4)])[0], 9.6 * xf.sc)
    win.stroke(m, xf([(84, 72), (92, 88), (95, 106)]), 7 * xf.sc)              # tail
    camel = ac_round(ac_f(m), 2.4, 3.2)
    top_c = ac_curve([(-34, 52), (-24, 24), (-2, 6), (22, 6), (42, 22), (52, 48)], 8)
    hem = ac_curve([(52, 48), (54, 96), (36, 104), (20, 96), (6, 104), (-8, 96), (-22, 104), (-36, 96), (-34, 52)], 6)
    m = win.zeros()
    win.poly(m, xf(np.vstack([top_c, hem[1:]])))
    cloth = ac_round(ac_f(m), 1.0, 2.6) * (camel > 0.3)
    zig = win.zeros()
    win.stroke(zig, xf([(-30 + 6.4 * k_, 74 + (6 if k_ % 2 else -6)) for k_ in range(13)]), 1.3)
    zig = ac_f(zig) * cloth
    band = ac_dashes(win, xf(ac_curve([(-28, 50), (-18, 30), (0, 16), (22, 16), (38, 28), (46, 48)], 6)), 5.0, 3.8, 1.2) * cloth
    tassels = [xf([(-36, 116)])[0], xf([(52, 114)])[0]]
    tas = win.zeros()
    for (px_, py_), (tx_, ty_) in zip(xf([(-36, 99), (52, 97)]), tassels):
        win.stroke(tas, [(px_, py_), (tx_, ty_ - 5)], 1.4)
    tas = ac_f(tas)
    eye = win.zeros()
    ec = xf([(-112, -2)])[0]
    e_ = xf.sc
    win.stroke(eye, [(ec[0] - 5 * e_, ec[1] - 1), (ec[0] - 2 * e_, ec[1] + 2), (ec[0] + 2 * e_, ec[1] + 2), (ec[0] + 5 * e_, ec[1] - 1)], 1.6)
    eye = ac_f(eye)
    halter = ac_dashes(win, xf(ac_curve([(-122, -10), (-126, 4), (-121, 18)], 5)), 4.0, 3.0, 1.2)
    nostril = win.zeros()
    win.disc(nostril, xf([(-138, 6)])[0], 1.6)
    nostril = ac_f(nostril)
    layers = [
        (camel, dict(col='#DDB283', up=8.5, edge=14, st='#FBF3E6', sp=8.5, depth=5.5, deco=[(eye, '#5A3A26'), (halter, '#FBF3E6'), (nostril, '#7A5236')])),
        (tas, 'thread', '#E9C672'),
        (cloth, dict(col='#D98E86', up=3.5, edge=6, st='#FBF3E6', sp=6.5, depth=3.5, contact=(1.4, 2.4, 2.0, 0.35), deco=[(zig, '#E9C672'), (band, '#FBF3E6')])),
    ]
    return win, layers, tassels, np.clip(camel + tas, 0, 1)


# ------------------------------------------------------------------ the design
BL, SA, SK, SG, CR, MU, TE = '#EDC3BA', '#E7D0AC', '#B9D2E2', '#B7CBAE', '#F7F0E4', '#E9C672', '#DD9D84'


def d_mahd(seed=151):
    img = ac_wall(seed)
    felt = Felt(img, seed + 10)
    occ = np.zeros((HH, WW), F)                       # everything that hangs in front of the wall (for its shadow)

    def add_occ(win, m, k=1.0):
        occ[win.sl] = np.maximum(occ[win.sl], np.clip(m * k, 0, 1))

    # ---- the driftwood branch, a little higher at the right, tapering to a tip
    bpts = ac_curve([(-40, 178), (120, 170), (300, 160), (480, 152), (650, 143), (800, 133), (872, 126)], 14)

    def branch_y(x):
        return float(np.interp(x, bpts[:, 0], bpts[:, 1]))

    RB = ([-40, 300, 700, 872], [16.0, 13.5, 10.5, 5.0])
    bwin = Win(bpts, pad=26)
    bm = bwin.zeros()
    for (xa, ya), (xb, yb) in zip(bpts[:-1], bpts[1:]):
        for t in np.linspace(0, 1, 6, endpoint=False):
            xx_, yy_ = xa + (xb - xa) * t, ya + (yb - ya) * t
            bwin.disc(bm, (xx_, yy_), float(np.interp(xx_, *RB)))
    tw = ac_curve([(736, 139), (770, 117), (800, 106), (818, 103)], 8)
    for (xx_, yy_), rr_ in zip(tw, np.linspace(5.0, 2.4, len(tw))):
        bwin.disc(bm, (xx_, yy_), rr_)
    for (xx_, yy_), rr_ in zip(np.linspace([60, 168], [44, 192], 7), np.linspace(9.0, 6.0, 7)):
        bwin.disc(bm, (xx_, yy_), rr_)
    bmask = ac_f(bm)
    add_occ(bwin, bmask)

    # ---- the cord it hangs by: two legs to a point above the card
    cwin = Win([(200, 170), (700, 150), (450, -10)], pad=6)
    cm = cwin.zeros()
    cwin.stroke(cm, [(236, branch_y(236) - 4), (452, -40)], 2.0)
    cwin.stroke(cm, [(664, branch_y(664) - 4), (452, -40)], 2.0)
    cmask = ac_f(cm)
    add_occ(cwin, cmask, 0.7)

    # ---- where everything hangs: x on the branch, beads and felt balls on the way down, then the shape
    X_CL, Y_CL = 208, 250
    X_BA = 372
    X_DH, Y_DH = 452, 490
    X_CA, Y_CA = 620, 246
    X_PA, Y_PA = 733, 446
    strands = [
        dict(x=X_CL, end=Y_CL, items=[('bead', 24, 7.0), ('ball', 54, 15, SK)]),
        dict(x=X_BA, end=branch_y(X_BA) + 176, items=[('ball', 46, 15, BL), ('ball', 90, 16, SA), ('ball', 134, 15, SG), ('bead', 166, 7.0)]),
        dict(x=X_DH, end=Y_DH, items=[('ball', 44, 16, CR), ('ball', 90, 16, MU), ('ball', 136, 17, BL), ('ball', 182, 16, SK), ('bead', 218, 7.5), ('ball', 250, 13, SA)]),
        dict(x=X_CA, end=Y_CA, items=[('bead', 26, 7.0), ('ball', 60, 15, TE)]),
        dict(x=X_PA, end=Y_PA, items=[('ball', 40, 15, SG), ('ball', 84, 16, CR), ('ball', 128, 15, MU), ('ball', 172, 16, BL), ('ball', 216, 15, SK), ('bead', 248, 7.0)]),
    ]
    threads = []
    for s in strands:
        x = s['x']
        y0 = branch_y(x)
        s['y0'] = y0
        y1 = s['end']
        twin = Win([(x, y0 - 18), (x, y1)], pad=8)
        tm = twin.zeros()
        twin.stroke(tm, [(x, y0 - 2), (x + 0.5, y1)], 1.7)
        rb = float(np.interp(x, *RB))
        twin.stroke(tm, [(x - 5, y0 - rb + 1), (x + 4, y0 + rb - 1)], 1.8)
        twin.stroke(tm, [(x - 1, y0 - rb), (x + 7, y0 + rb - 2)], 1.8)
        tmask = ac_f(tm)
        threads.append((twin, tmask))
        add_occ(twin, tmask, 0.75)
        for it in s['items']:
            rr_ = it[2]
            cy_ = y0 + it[1]
            w_ = Win([(x - rr_, cy_ - rr_), (x + rr_, cy_ + rr_)], pad=3)
            xx_, yy_ = w_.grid()
            add_occ(w_, np.clip(rr_ + 1.5 - np.hypot(xx_ - x, yy_ - cy_), 0, 1))

    jobs = []
    # the cloud, and under it the crescent moon on a short thread with a bead, and the little star under the moon
    xf = Xf(X_CL, Y_CL, rot=np.deg2rad(-3), sc=1.04)
    win, cloud = mk_cloud(xf)
    add_occ(win, cloud)
    jobs.append(('piece', win, cloud, dict(col='#FBF7F0', up=8.0, edge=15, st='#8FB4CE', sp=8.5, depth=5.5, tk=0.65)))
    hang = xf([(-8, 100)])[0]
    X_MO, Y_MO = float(hang[0]) - 1, float(hang[1]) + 46
    twin = Win([hang, (X_MO, Y_MO)], pad=8)
    tm = twin.zeros()
    twin.stroke(tm, [hang, (X_MO, Y_MO)], 1.6)
    tm = ac_f(tm)
    add_occ(twin, tm, 0.75)
    threads.append((twin, tm))
    beads2 = [(float(hang[0]) - 0.5, float(hang[1]) + 22, 6.5)]
    xf = Xf(X_MO, Y_MO, rot=np.deg2rad(14), sc=1.04)
    win, moon, star, sth = mk_moon(xf)
    add_occ(win, np.maximum(np.maximum(moon, star), sth * 0.75))
    jobs.append(('thread', win, sth, '#F3EEE6'))
    jobs.append(('piece', win, moon, dict(col='#F1D486', up=7.5, edge=13, st='#FFFDF6', sp=8.5, depth=5.5)))
    jobs.append(('piece', win, star, dict(col='#EDB9AC', up=6.0, edge=9, st='#FFFDF6', sp=7.0, depth=4.0)))

    # the dhow, sailing to the right on its felt wave
    xf = Xf(X_DH, Y_DH, rot=np.deg2rad(2), sc=1.12, fl=-1)
    win, layers, allm = mk_dhow(xf)
    add_occ(win, allm)
    for m_, spec_ in layers:
        jobs.append(('piece', win, m_, spec_))

    # the camel, facing into the card
    xf = Xf(X_CA, Y_CA, rot=np.deg2rad(-2), sc=0.95)
    win, layers, tassels, allm = mk_camel(xf)
    add_occ(win, allm)
    for L_ in layers:
        if L_[1] == 'thread':
            jobs.append(('thread', win, L_[0], L_[2]))
        else:
            jobs.append(('piece', win, L_[0], L_[1]))
    jobs.append(('balls', [(tassels[0], 7.6, MU), (tassels[1], 7.6, MU)], 1.2))

    # the date palm on its mound of sand, hanging by the tip of its top frond
    xf = Xf(X_PA, Y_PA, rot=np.deg2rad(3), sc=0.96)
    win, layers, dates, allm = mk_palm(xf)
    add_occ(win, allm)
    for m_, spec_ in layers:
        jobs.append(('piece', win, m_, spec_))
    jobs.append(('balls', dates, 0.6))

    # ---- shadows of the whole mobile on the wall: a soft near one and a broad one
    sh1 = blur(shift(occ, int(24 * S), int(34 * S)), 7.0 * S)
    sh2 = blur(shift(occ, int(40 * S), int(56 * S)), 22.0 * S)
    tint = np.array([0.80, 0.76, 0.74], F)
    img *= (1 - (0.22 * sh1 + 0.09 * sh2)[..., None] * tint)

    # ---- now hang it all: the cord, the branch, threads, beads and balls, then the shapes
    felt.thread(cwin, cmask, '#F1EBE0', sh=(1.0, 1.4, 1.0, 0.30))
    sl = bwin.sl
    xx, yy = bwin.grid()
    solid = (bmask > 0.5).astype(np.uint8)
    dt = cv2.distanceTransform(solid, cv2.DIST_L2, 5).astype(F) / S
    Rx = np.interp(xx, *RB).astype(F)
    Rx = np.where(yy < np.interp(xx, bpts[:, 0], bpts[:, 1]) - 14, 4.5, Rx)       # the twig is thinner
    Rx = np.maximum(Rx, dt + 0.5)
    z = np.sqrt(np.clip(Rx * Rx - (Rx - dt) ** 2, 0, None)) * S
    hgt, wid = bwin.shape
    lo = cv2.resize(rng(seed + 31).random((hgt, max(8, wid // 26))).astype(F), (wid, hgt), interpolation=cv2.INTER_CUBIC)
    streak = blur(lo, 0.8 * S) - 0.5
    fine = cv2.resize(rng(seed + 32).random((hgt, max(8, wid // 6))).astype(F), (wid, hgt), interpolation=cv2.INTER_CUBIC) - 0.5
    z = z + 0.8 * S * fine
    gy, gx = np.gradient(blur(z, 0.6 * S))
    n = np.dstack([-gx, -gy, np.ones_like(z)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    d = np.clip(((n * LIGHT).sum(2) + 0.32) / 1.32, 0, 1)
    wood = ramp(np.clip(0.5 + 0.9 * streak + 0.35 * fine, 0, 1), [(0, hexc('A99A84')), (0.5, hexc('CFC2AC')), (1, hexc('E3D8C6'))])
    cracks = np.clip((np.abs(np.sin(yy * 0.9 + 5 * lo)) < 0.05) * (lo > 0.62), 0, 1).astype(F) * 0.35
    wood = wood * (1 - cracks)[..., None]
    for kx, ky, kr in ((205, branch_y(205) + 2, 6.0), (590, branch_y(590) - 1, 4.5)):
        dk = np.hypot((xx - kx) / 1.6, yy - ky)
        ring = 0.5 + 0.5 * np.cos(dk * 2.4)
        wood = wood * (1 - 0.32 * np.exp(-(dk / kr) ** 2) - 0.10 * ring * np.exp(-(dk / (kr * 1.8)) ** 2))[..., None]
    o = wood * (0.42 + 0.70 * d)[..., None]
    hv = ac_unit(LIGHT + np.array([0, 0, 1], F))
    o = o + (np.clip((n * hv).sum(2), 0, 1) ** 18 * 0.08)[..., None]
    img[sl] = comp(img[sl], np.clip(o, 0, 1), bmask)

    for twin, tmask in threads:
        felt.thread(twin, tmask, '#F3EEE6')
    for s in strands:
        for it in s['items']:
            if it[0] == 'ball':
                felt.ball(s['x'], s['y0'] + it[1], it[2], it[3])
            else:
                felt.bead(s['x'], s['y0'] + it[1], it[2])
    for bx, by, br in beads2:
        felt.bead(bx, by, br)

    for job in jobs:
        if job[0] == 'piece':
            felt.piece(job[1], job[2], **job[3])
        elif job[0] == 'thread':
            felt.thread(job[1], job[2], job[3])
        elif job[0] == 'balls':
            for (cx_, cy_), rr_, col in job[1]:
                felt.ball(cx_, cy_, rr_, col, fuzz=job[2])

    out = cv2.resize(np.clip(img, 0, 1), (W, H), interpolation=cv2.INTER_AREA)
    return finish(out, 0.16, 0.008, seed + 40)
