"""Invitation backgrounds, part T: a chandelier of pearls and crystal in a bright panelled hall (Kuwaiti; wedding, birthday),
a children's scene pressed in plasticine, with a rainbow over the pyramids and ducks on the Nile (Egyptian; newborn,
birthday), and the Sarawat mountains in ink wash with gold contour lines (Saudi; wedding, newborn)."""
import numpy as np
import cv2
from kit import *  # noqa: F401,F403
from kit import shift, H, W, C, F, P, M, ellipse, line, bez, bez3, finish, fbm, blur, comp, grid, rng, hexc, ramp, norm01, normals, GOLD
from designs_g import sstep
from designs_j import unit3, metal_shade
from designs_l import blur_xy

# ------------------------------------------------------------------ Kuwaiti: strands of pearls and crystal round a gold ring of candles
SC = 2                                   # the chandelier is drawn at twice the card's size
CH = 800                                 # and only needs the top of the card
WARM = np.array([1.0, 0.86, 0.66], F)


class Hung:
    """Looking up a little at something hung above eye level: x right, y = height on the card at the axis, z toward us."""

    def __init__(self, cx, horizon, dist):
        self.cx, self.h0, self.D = cx, horizon, dist

    def __call__(self, x, y, z):
        k = self.D / (self.D - z)
        return self.cx + x * k, self.h0 - (self.h0 - y) * k, k


def _down(a, n):
    return cv2.resize(a.astype(F), (n, n), interpolation=cv2.INTER_AREA)


def pearl_sprites(n, kinds, seed):
    """Small pearls n px across: soft satin body, a window highlight, warm light from the candles below, faint overtones."""
    r = rng(seed + n)
    q = max(3, 48 // n + 1)
    m = n * q
    v, u = np.mgrid[0:m, 0:m].astype(F)
    u, v = (u + 0.5) / m * 2 - 1, (v + 0.5) / m * 2 - 1
    d2 = u * u + v * v
    nz = np.sqrt(np.clip(1 - d2, 0, 1))
    al = _down((d2 < 0.96).astype(F), n)
    out = []
    for _ in range(kinds):
        tone = C(['#F6EFE4', '#F8F1EA', '#F3E9DC', '#F4ECE8'][r.integers(0, 4)]) * (0.95 + 0.06 * r.random())
        dif = np.clip(-0.42 * u - 0.62 * v + 0.66 * nz, 0, 1)
        warm = np.clip(0.25 * u + 0.75 * v + 0.35 * nz, 0, 1)
        o = tone[None, None, :] * (0.68 + 0.40 * dif)[..., None] + (warm ** 2 * 0.20)[..., None] * WARM
        rim = (1 - nz) ** 3
        o = o * (1 - 0.42 * rim)[..., None] + (rim * 0.12)[..., None] * np.array([1.0, 0.86, 0.84], F)
        sp = np.exp(-((u + 0.34) ** 2 + (v + 0.40) ** 2) / 0.030) * 0.75 + np.exp(-((u - 0.30) ** 2 + (v - 0.46) ** 2) / 0.020) * 0.30
        o = np.clip(o + sp[..., None], 0, 1.25)
        out.append((np.dstack([_down(o[..., i], n) for i in range(3)]), al))
    return out


def crystal_sprites(n, kinds, seed, spark=1.0):
    """Octagonal cut-glass beads n px across: a flat table and two rings of facets, each throwing back its own bit of the room."""
    r = rng(seed + n * 7)
    q = max(3, 64 // n + 1)
    m = n * q
    v, u = np.mgrid[0:m, 0:m].astype(F)
    u, v = (u + 0.5) / m * 2 - 1, (v + 0.5) / m * 2 - 1
    out = []
    for _ in range(kinds):
        rot = r.random() * np.pi / 4
        th = rot + np.arange(8) * np.pi / 4
        dd = np.stack([u * np.cos(t) + v * np.sin(t) for t in th], 0)
        k = dd.argmax(0)
        e = dd.max(0)
        al = np.clip((0.97 - e) * n * 0.5 + 0.5, 0, 1)
        o = facet_light(r, e, k, 8, spark)
        out.append((np.dstack([_down(o[..., i], n) for i in range(3)]), _down(al, n)))
    return out


def facet_light(r, e, k, nk, spark=1.0, cuts=(0.42, 0.72)):
    """Brightness and colour per facet: dark room, pale wall, candle light or a clean flash, with a little rainbow."""
    ring_ = (e > cuts[0]).astype(int) + (e > cuts[1]).astype(int)
    idx = ring_ * nk + k * (ring_ > 0)
    tab = np.zeros((3 * nk, 3), F)
    for i in range(3 * nk):
        p = r.random()
        if p < 0.26:
            c = np.array([0.30, 0.33, 0.38], F) * (0.7 + 0.6 * r.random())
        elif p < 0.60:
            c = np.array([0.74, 0.76, 0.78], F) * (0.85 + 0.25 * r.random())
        elif p < 0.82:
            c = WARM * (0.86 + 0.3 * r.random())
        else:
            c = np.array([1.12, 1.10, 1.06], F) * spark
        if r.random() < 0.16:
            h = r.random()
            c = c * (0.72 + 0.5 * np.array([np.clip(1.6 - 4 * abs(h - 0.05), 0, 1), np.clip(1.6 - 4 * abs(h - 0.45), 0, 1), np.clip(1.6 - 4 * abs(h - 0.8), 0, 1)], F))
        tab[i] = c
    o = tab[idx]
    # every facet is a touch brighter at one edge, and the edges themselves catch the light
    o = o * (0.92 + 0.16 * np.clip(e, 0, 1))[..., None]
    ed = np.minimum(np.abs(e - cuts[0]), np.abs(e - cuts[1]))
    o = o + (np.exp(-(ed / 0.035) ** 2) * 0.30)[..., None]
    return np.clip(o, 0, 1.4)


def drop_sprite(w, h, r, spark=1.0, long=False):
    """A cut-glass drop hanging point up: narrow shoulders, full below, two rings of facets round a tall table."""
    q = 4
    v, u = np.mgrid[0:h * q, 0:w * q].astype(F)
    u, v = (u + 0.5) / (w * q) * 2 - 1, (v + 0.5) / (h * q)
    half = (np.sin(np.pi * np.clip(v, 0, 1) ** (1.0 if long else 1.45)) ** (0.55 if long else 0.75)) * (1 - 0.10 * v)
    half = np.maximum(half, 0.02)
    e1 = np.abs(u) / half
    cy = 0.5 if long else 0.62
    a = np.arctan2((v - cy) * 2 * h / w, u)
    e2 = np.clip(np.abs(v - cy) / np.where(v < cy, cy, 1 - cy), 0, 1)
    e = np.maximum(e1 ** 1.3, e2 ** 1.6)
    nk = 12
    k = (np.floor((a + np.pi) / (2 * np.pi) * nk).astype(int)) % nk
    o = facet_light(r, e, k, nk, spark, (0.36, 0.70))
    al = np.clip((1 - e1) * half * w * 0.5 + 0.4, 0, 1) * ((v > 0.01) & (v < 0.99))
    f = lambda x: cv2.resize(x.astype(F), (w, h), interpolation=cv2.INTER_AREA)
    return np.dstack([f(o[..., i]) for i in range(3)]), f(al)


class Sheet:
    """A layer of sprites painted back to front at SC times the card's size."""

    def __init__(self):
        self.rgb = np.zeros((CH * SC, W * SC, 3), F)
        self.a = np.zeros((CH * SC, W * SC), F)

    def put(self, spr, x, y, k=1.0, tint=None):
        c, al = spr
        n, m = al.shape
        x0, y0 = int(round(x * SC - m / 2)), int(round(y * SC - n / 2))
        xa, ya, xb, yb = max(0, x0), max(0, y0), min(W * SC, x0 + m), min(CH * SC, y0 + n)
        if xb <= xa or yb <= ya:
            return
        s = (slice(ya - y0, yb - y0), slice(xa - x0, xb - x0))
        al = al[s]
        c = c[s] * k
        if tint is not None:
            c = c * tint
        d = (slice(ya, yb), slice(xa, xb))
        self.rgb[d] = self.rgb[d] * (1 - al[..., None]) + c * al[..., None]
        self.a[d] = self.a[d] + al * (1 - self.a[d])

    def over(self, rgb, al):
        self.rgb = self.rgb * (1 - al[..., None]) + rgb * al[..., None]
        self.a = self.a + al * (1 - self.a)


def hmask(fn, ss=1):
    """Mask on the chandelier's sheet from a drawing function in card coordinates."""
    from PIL import Image, ImageDraw
    im = Image.new('L', (W * SC * ss, CH * SC * ss), 0)
    fn(ImageDraw.Draw(im), SC * ss)
    if ss > 1:
        im = im.resize((W * SC, CH * SC), Image.LANCZOS)
    return np.asarray(im).astype(F) / 255


def gold_band(eye, R, y0, y1, relief, seed, light=(-0.45, -0.55, 0.7)):
    """The front of a gold hoop: relief(theta, v) -> height; each column of the sheet finds its own angle round the hoop."""
    th = np.linspace(-np.pi / 2, np.pi / 2, 2400)
    X0, Yt, _ = eye(R * np.sin(th), y0, R * np.cos(th))
    _, Yb, _ = eye(R * np.sin(th), y1, R * np.cos(th))
    xs = (np.arange(W * SC) + 0.5) / SC
    good = (xs > X0.min()) & (xs < X0.max())
    t = np.interp(xs, X0, th)
    yt, yb = np.interp(xs, X0, Yt), np.interp(xs, X0, Yb)
    ys = ((np.arange(CH * SC) + 0.5) / SC)[:, None]
    v = (ys - yt[None, :]) / (yb - yt)[None, :]
    al = np.clip(np.minimum(v, 1 - v) * (yb - yt)[None, :] * SC + 0.5, 0, 1) * good[None, :]
    T = np.repeat(t[None, :], CH * SC, 0)
    h = relief(T, np.clip(v, 0, 1)) * al
    n = normals(blur(h, 0.8), 1.0)
    n[..., 0] += np.sin(T) * 0.95
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    rgb = metal_shade(n, GOLD, unit3(light), amb=0.14, k=0.66, env=0.22, sp=0.75, pw=42)
    return np.clip(rgb * (0.97 + 0.06 * fbm(CH * SC, W * SC, 160, 2, seed))[..., None], 0, 1.2), al


def turned(sh, eye, prof, light=(-0.45, -0.55, 0.7)):
    """Turned brass on the axis: prof = [(y, r), ...] top to bottom."""
    ys = (np.arange(CH * SC) + 0.5) / SC
    r = np.interp(ys, [p[0] for p in prof], [p[1] for p in prof], left=0, right=0)
    dr = np.gradient(r, 1.0 / SC)
    xs = (np.arange(W * SC) + 0.5) / SC - eye.cx
    sx = xs[None, :] / np.maximum(r[:, None], 1e-3)
    al = np.clip((r[:, None] - np.abs(xs[None, :])) * SC + 0.5, 0, 1) * (r[:, None] > 0.3)
    sx = np.clip(sx, -1, 1)
    cz = np.sqrt(np.clip(1 - sx * sx, 0, 1))
    n = np.dstack([sx, -dr[:, None] * cz, cz])
    n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-6)
    rgb = metal_shade(n, GOLD, unit3(light), amb=0.14, k=0.66, env=0.22, sp=0.8, pw=46)
    sh.over(rgb, al)


def star_flare(acc, x, y, L, k, col, rot=0.0, rays=4):
    """A sparkle: a hot point with thin tapering rays."""
    n = int(L * 1.15) + 2
    x0, y0 = int(x) - n, int(y) - n
    if x0 < 0 or y0 < 0 or x0 + 2 * n >= acc.shape[1] or y0 + 2 * n >= acc.shape[0]:
        return
    yy, xx = np.mgrid[0:2 * n, 0:2 * n].astype(F)
    dx, dy = xx - n - (x - int(x)), yy - n - (y - int(y))
    g = np.exp(-(dx * dx + dy * dy) / (2 * (L * 0.055 + 0.7) ** 2)) * 1.2
    for i in range(rays // 2):
        a = rot + i * np.pi / (rays // 2)
        u, w = dx * np.cos(a) + dy * np.sin(a), -dx * np.sin(a) + dy * np.cos(a)
        ln = L * (1.0 if i == 0 else 0.72)
        g = g + np.exp(-np.abs(w) / (0.35 + 0.012 * L)) * np.clip(1 - np.abs(u) / ln, 0, 1) ** 2.6 * 0.95
    acc[y0:y0 + 2 * n, x0:x0 + 2 * n] += (g * k)[..., None] * col


def cusped(x0, y0, x1, y1, q, n=16):
    """A rectangle whose corners are bitten out by quarter circles, as on old French panelling."""
    pts = []
    for cx, cy, a0 in ((x1, y0, np.pi), (x1, y1, 1.5 * np.pi), (x0, y1, 0.0), (x0, y0, 0.5 * np.pi)):
        pts += [(cx + q * np.cos(a0 - t), cy + q * np.sin(a0 - t)) for t in np.linspace(0, np.pi / 2, n)]
    return pts


def panelled_wall(seed):
    """A painted wall with white plaster mouldings. Returns the height field, the white parts and a drawing helper."""
    st = {'h': (fbm(H, W, 5, 4, seed) - 0.5) * 1.2, 'm': np.zeros((H, W), F)}

    def mould(pts, w, up):
        """A rounded moulding w px wide along a closed outline."""
        m = M(lambda d, s: line(d, s, list(pts) + list(pts[:2]), w))
        dt = cv2.distanceTransform((m > 0.5).astype(np.uint8), cv2.DIST_L2, 5).astype(F)
        t = np.clip(dt / (w / 2), 0, 1)
        st['h'] = st['h'] + up * np.sqrt(np.clip(1 - (1 - t) ** 2, 0, 1)) * m
        st['m'] = np.maximum(st['m'], m)

    def lump(m, w, up):
        dt = cv2.distanceTransform((m > 0.5).astype(np.uint8), cv2.DIST_L2, 5).astype(F)
        t = np.clip(dt / w, 0, 1)
        st['h'] = st['h'] + up * np.sqrt(np.clip(1 - (1 - t) ** 2, 0, 1)) * m
        st['m'] = np.maximum(st['m'], m)
    return st, mould, lump


def d_thuraya():
    X, Y = grid(H, W)
    eye = Hung(450.0, 1260.0, 4300.0)
    r = rng(6101)
    # ---- the chandelier's frame, in card px at the axis
    yc, rc = 118.0, 50.0                    # crown
    y0, R = 372.0, 252.0                    # candle ring
    hb = 34.0                               # height of its gold band
    yb = 566.0                              # bottom of the basket
    n_s = 76

    pearls = {n: pearl_sprites(n, 5, 6110) for n in range(6, 30)}
    glass = {n: crystal_sprites(n, 14, 6120) for n in range(6, 40)}
    pick = lambda bank, n: bank[int(np.clip(n, min(bank), max(bank)))]

    beads = []                              # (z, x, y, size, kind, shade)
    for i in range(n_s):
        th = 2 * np.pi * (i + 0.5) / n_s
        s_, c_ = np.sin(th), np.cos(th)
        # the tent: steep from the crown, then sweeping out to the ring
        t = np.linspace(0, 1, 400)
        rr = rc * 0.96 + (R * 0.985 - rc * 0.96) * (0.22 * t + 0.78 * t ** 2.5)
        yy = yc + 20 + (y0 - yc - 20) * (t ** 0.92)
        L = np.concatenate([[0], np.cumsum(np.hypot(np.diff(rr), np.diff(yy)))])
        p, j = 2.0, 0
        while p < L[-1] - 2:
            b = 3.0 + 3.1 * (p / L[-1]) ** 1.1
            rq, yq = np.interp(p + b, L, rr), np.interp(p + b, L, yy)
            kind = 'c' if j % 5 == 4 else 'p'
            beads.append((rq * c_, rq * s_, yq, b * (1.18 if kind == 'c' else 1.0), kind, 1))
            p += b * 2 * 0.98
            j += 1
        # the basket: cut glass from the ring down to the finial
        t = np.linspace(0, 1, 400)
        rr = R * 0.955 * np.cos(t * np.pi / 2) ** 0.86 + 15 * t
        yy = y0 + hb + 2 + (yb - y0 - hb - 2) * np.sin(t * np.pi / 2) ** 1.06
        L = np.concatenate([[0], np.cumsum(np.hypot(np.diff(rr), np.diff(yy)))])
        p = 1.0
        while p < L[-1] - 2:
            b = 6.6 - 3.0 * (p / L[-1]) ** 1.2
            rq, yq = np.interp(p + b, L, rr), np.interp(p + b, L, yy)
            beads.append((rq * c_, rq * s_, yq, b, 'c', 1))
            p += b * 2 * 0.97

    back, front = Sheet(), Sheet()
    sparks = []

    def bead(z, x, y, b, kind, _):
        px, py, k = eye(x, y, z)
        n = int(round(b * 2 * k * SC))
        far = z < 0
        sh = back if far else front
        lit = 0.88 + 0.13 * r.random()
        bank = pearls if kind == 'p' else glass
        spr = pick(bank, n)
        # beads round the back are seen through the light of the candles
        sh.put(spr[r.integers(0, len(spr))], px, py, (0.66 if far else 1.0) * lit * (1.0 if kind == 'p' else 1.06), WARM * 1.06 if far else None)
        if kind == 'c' and not far and r.random() < 0.028:
            sparks.append((px, py, 9 + 22 * r.random() ** 2))

    # ---- the arms: a scroll out from the ring to a dish with its candle
    n_a = 12
    arms = []
    for i in range(n_a):
        th = 2 * np.pi * (i + 0.5) / n_a
        arms.append((np.cos(th), np.sin(th)))
    cups = {}

    def arm(sh, c_, s_):
        path = bez3((R - 2, y0 + 22), (R + 36, y0 + 50), (R + 60, y0 + 40), (R + 58, y0 + 2), 40)
        pts = [eye(q * s_, yv, q * c_)[:2] for q, yv in path]
        curl = [eye((R + 22 + 11 * np.cos(a) * (1 - a / 9)) * s_, y0 + 24 - 11 * np.sin(a) * (1 - a / 9), (R + 22) * c_)[:2] for a in np.linspace(0, 5.2, 30)]
        m = hmask(lambda d, s: (line(d, s, pts, 5.0), line(d, s, curl, 2.6)))
        dt = cv2.distanceTransform((m > 0.5).astype(np.uint8), cv2.DIST_L2, 5).astype(F)
        hh = np.sqrt(np.clip(1 - (1 - np.clip(dt / 5.0, 0, 1)) ** 2, 0, 1)) * 4
        rgb = metal_shade(normals(blur(hh, 0.8), 0.5), GOLD, unit3((-0.45, -0.55, 0.7)), amb=0.12, k=0.66, env=0.2, sp=0.7, pw=40)
        sh.over(rgb * (0.78 if c_ < 0 else 1.0), m)
        px, py, k = eye((R + 58) * s_, y0 + 2, (R + 58) * c_)
        cups[(c_, s_)] = (px, py, k)

    def candle(sh, c_, s_):
        px, py, k = cups[(c_, s_)]
        far = c_ < 0
        # dish
        dish = hmask(lambda d, s: (ellipse(d, s, px, py, 19 * k, 4.6 * k, fill=255), d.polygon(P([(px - 13 * k, py + 2), (px + 13 * k, py + 2), (px + 4 * k, py + 13 * k), (px - 4 * k, py + 13 * k)], s), fill=255)))
        yy = ((np.arange(CH * SC) + 0.5) / SC)[:, None]
        xx = ((np.arange(W * SC) + 0.5) / SC)[None, :]
        u = np.clip((xx - px) / (19 * k), -1, 1)
        n = np.dstack([np.repeat(u, CH * SC, 0), np.repeat(np.clip((yy - py) / 9, -0.5, 0.9), W * SC, 1), np.repeat(np.sqrt(1 - u * u * 0.9), CH * SC, 0)])
        n /= np.linalg.norm(n, axis=2, keepdims=True)
        sh.over(metal_shade(n, GOLD, unit3((-0.45, -0.55, 0.7)), amb=0.16, k=0.66, env=0.2, sp=0.8, pw=40) * (0.82 if far else 1.0), dish)
        # candle
        w, h = 6.6 * k, 44 * k
        cm = hmask(lambda d, s: d.rounded_rectangle([(px - w) * s, (py - h) * s, (px + w) * s, (py - 1) * s], radius=2.2 * s, fill=255))
        uu = np.clip((xx - px) / w, -1, 1)
        body = (0.80 + 0.20 * np.sqrt(1 - uu * uu * 0.95) - 0.10 * uu)
        up = np.clip((py - yy) / h, 0, 1)
        wax = C('#FFF6E6')[None, None, :] * (body * 1.0)[..., None] * (0.88 + 0.16 * up)[..., None] + (0.22 * up ** 3)[..., None] * WARM
        sh.over(np.clip(np.broadcast_to(wax, sh.rgb.shape), 0, 1.15) * (0.92 if far else 1.0), cm)
        flames.append((px, py - h, k, far))

    flames = []
    beads.sort(key=lambda q: q[0])
    for c_, s_ in [a for a in arms if a[0] < 0]:
        arm(back, c_, s_)
        candle(back, c_, s_)
    for q in beads:
        if q[0] < 0:
            bead(*q)
    for q in beads:
        if q[0] >= 0:
            bead(*q)

    # ---- gold: crown, ring and finials, over the strands
    def crown_relief(T, v):
        return 3.0 * np.sin(np.pi * v) + 2.2 * np.clip(np.cos(T * 18) * 1.4, 0, 1) * np.sin(np.pi * v)

    def ring_relief(T, v):
        k = 30
        fr = (T * k / np.pi) % 1.0 - 0.5
        ov = np.clip(1 - (fr / 0.40) ** 2 - ((v - 0.5) / 0.26) ** 2, 0, 1)
        bd = lambda c: np.clip(1 - (((T * 3 * k / np.pi) % 1.0 - 0.5) / 0.42) ** 2 - ((v - c) / 0.065) ** 2, 0, 1) ** 0.5
        edge = np.exp(-((v - 0.03) / 0.035) ** 2) + np.exp(-((v - 0.97) / 0.035) ** 2)
        return 7.0 * np.sqrt(ov) + 3.0 * (bd(0.13) + bd(0.87)) + 3.2 * edge

    gb, ga = gold_band(eye, R + 3, y0 - 2, y0 + hb, ring_relief, 6130)
    front.over(gb, ga)
    cb, ca = gold_band(eye, rc + 2, yc + 4, yc + 24, crown_relief, 6131)
    front.over(cb, ca)
    turned(front, eye, [(-4, 3.4), (46, 3.4), (50, 8), (56, 12), (63, 7), (70, 5), (78, 15), (92, 21), (101, 13), (106, 24), (112, 40), (118, 49), (123, 50), (124, 0)])
    turned(front, eye, [(yb - 16, 0), (yb - 15, 22), (yb - 8, 27), (yb + 1, 18), (yb + 7, 8), (yb + 12, 11), (yb + 18, 5), (yb + 19, 0)])

    # ---- festoons of larger pearls from dish to dish, and a drop under each
    for i in range(n_a):
        (c0, s0), (c1, s1) = arms[i], arms[(i + 1) % n_a]
        if c0 < 0 and c1 < 0:
            continue
        a0, a1 = np.arctan2(s0, c0), np.arctan2(s1, c1)
        if a1 < a0:
            a1 += 2 * np.pi
        for t in np.linspace(0, 1, 15)[1:-1]:
            a = a0 + (a1 - a0) * t
            if np.cos(a) < -0.05:
                continue
            q, yv = (R + 52), y0 + 8 + 40 * (1 - (2 * t - 1) ** 2)
            px, py, k = eye(q * np.sin(a), yv, q * np.cos(a))
            spr = pick(pearls, int(round(9.4 * k * SC)))
            front.put(spr[r.integers(0, len(spr))], px, py, 1.02)
            if abs(t - 0.5) < 0.01:
                w, h = int(15 * k * SC) | 1, int(34 * k * SC)
                front.put(drop_sprite(w, h, r, 1.05), px, py + 21 * k)
                sparks.append((px, py + 24 * k, 16 + 14 * r.random()))
    for c_, s_ in sorted([a for a in arms if a[0] >= 0]):
        arm(front, c_, s_)
        candle(front, c_, s_)
        px, py, k = cups[(c_, s_)]
        w, h = int(12 * k * SC) | 1, int(26 * k * SC)
        front.put(drop_sprite(w, h, r, 1.0), px, py + 25 * k)
    # the big drop at the very bottom
    spr = pick(glass, 38)
    front.put(drop_sprite(26 * SC | 1, 46 * SC, r, 1.1), 450, yb + 40)
    sparks.append((450, yb + 44, 30))

    # ---- the hall: powder-blue panels framed in white plaster
    box = lambda x0, y0, x1, y1: [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    st, mould, lump = panelled_wall(6140)
    for x0_, y0_, x1_, y1_ in ((66, 648, 834, 1480), (66, -80, 834, 612)):
        mould(box(x0_, y0_, x1_, y1_), 17, 5.0)
        mould(cusped(x0_ + 34, y0_ + 34, x1_ - 34, y1_ - 34, 40), 5.5, 2.6)
        pearls_ = []
        pt = np.array(cusped(x0_ + 45, y0_ + 45, x1_ - 45, y1_ - 45, 42) , F)
        pt = np.concatenate([pt, pt[:1]], 0)
        L = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(pt, axis=0).T))])
        for q in np.linspace(0, L[-1], int(L[-1] / 9.4), endpoint=False):
            pearls_.append((np.interp(q, L, pt[:, 0]), np.interp(q, L, pt[:, 1])))
        lump(M(lambda d, s: [ellipse(d, s, x, y, 2.9, 2.9, fill=255) for x, y in pearls_]), 2.6, 2.8)
        for cx, cy in ((x0_ + 43, y0_ + 43), (x1_ - 43, y0_ + 43), (x0_ + 43, y1_ - 43), (x1_ - 43, y1_ - 43)):
            pet = []
            for k in range(8):
                a = k * np.pi / 4
                pet.append((cx + 10.5 * np.cos(a), cy + 10.5 * np.sin(a)))
            lump(M(lambda d, s: [ellipse(d, s, x, y, 5.9, 5.9, fill=255) for x, y in pet]), 4.8, 3.2)
            lump(M(lambda d, s: ellipse(d, s, cx, cy, 5.2, 5.2, fill=255)), 4.4, 4.0)
    for x0_, x1_ in ((-80, 38), (862, 980)):
        mould(box(x0_, -80, x1_, 1480), 17, 5.0)
    mould(box(-60, 1512, 960, 1700), 15, 5.0)
    mould(box(-60, 1530, 960, 1700), 5, 2.4)
    nrm = normals(blur(st['h'], 0.9), 0.15)
    lx, ly, lz = 450 - X, 400 - Y, 330.0
    d = np.sqrt(lx * lx + ly * ly + lz * lz)
    ld = np.dstack([lx / d, ly / d, lz / d])
    cand = np.clip((nrm * ld).sum(2), 0, 1) * (330.0 / d) ** 0.9
    sky = np.clip((nrm * unit3((-0.5, -0.5, 0.71))).sum(2), 0, 1) / 0.71
    field = C('#C3D7E1')[None, None, :] * (0.975 + 0.05 * (fbm(H, W, 3, 4, 6141)))[..., None]
    inside = M(lambda d, s: (d.rectangle([66 * s, 648 * s, 834 * s, 1480 * s], fill=255), d.rectangle([66 * s, -10, 834 * s, 612 * s], fill=255)))
    paint_ = comp(field * 1.0, C('#DCE7EC')[None, None, :] * np.ones_like(field), 0.62 * (1 - inside))
    paint_ = comp(paint_, C('#F7F7F4')[None, None, :] * np.ones_like(field), np.clip(st['m'], 0, 1) * 0.94)
    day = np.clip(0.70 + 0.32 * sstep(420, 1000, Y), 0, 1)          # the ceiling end of the wall is dimmer than the rest
    sh_ = np.clip(1 - sky, 0, 1)[..., None] * np.array([0.60, 0.52, 0.46], F)              # shadows keep some of the blue
    img = paint_ * (1 - sh_) * day[..., None] * np.array([0.985, 1.0, 1.015], F) + paint_ * (0.30 * cand)[..., None] * WARM
    img = blur(img, 1.3)

    # the light of the candles on the wall, and flecks of it thrown about by the glass
    img = img + glow_at(X, Y, 450, 380, 360, 240)[..., None] * 0.07 * WARM
    fl = np.zeros((H, W, 3), F)
    for _ in range(230):
        a = r.random() * 2 * np.pi
        q = 150 + 620 * r.random() ** 0.8
        fx, fy = 450 + np.cos(a) * q * 0.9, 400 + np.sin(a) * q
        if not (6 < fx < W - 6 and 6 < fy < 606):
            continue
        L = 3.0 + 7.5 * r.random() * (0.6 + q / 700)
        ang = np.arctan2(fy - 400, fx - 450) + r.normal() * 0.25
        g = fleck(X, Y, fx, fy, L, L * (0.28 + 0.3 * r.random()), ang)
        hue = r.random()
        tint = np.array([1.0, 0.95, 0.86], F) if hue < 0.62 else np.array([[1.0, 0.72, 0.66], [0.70, 0.92, 1.0], [0.82, 0.78, 1.0], [0.78, 1.0, 0.82]][r.integers(0, 4)], F)
        fade = 0.20 * np.exp(-q / 330) + 0.02
        fl[g[0]] += (g[1] * fade * (0.5 + r.random()))[..., None] * tint
    img = img + fl

    def lay(img, sh):
        a = cv2.resize(sh.a, (W, CH), interpolation=cv2.INTER_AREA)
        c = cv2.resize(sh.rgb * sh.a[..., None], (W, CH), interpolation=cv2.INTER_AREA) / np.maximum(a, 1e-4)[..., None]
        img[:CH] = img[:CH] * (1 - a[..., None]) + c * a[..., None]
        return img

    def flame(img, x, y, k, far):
        """A candle-flame bulb with its halo."""
        fh, fw = 25 * k, 6.6 * k
        yy, xx = Y - (y - 1), X - x
        t = np.clip(-yy / fh, 0, 1)
        wd = fw * np.sin(np.pi * np.clip(t, 0, 1) ** 0.62) ** 0.9 + 0.01
        m = np.clip((wd - np.abs(xx)) + 0.5, 0, 1) * ((yy < 0.5) & (yy > -fh))
        core = np.clip(1 - np.abs(xx) / wd, 0, 1)
        hx = np.hypot(xx, yy + fh * 0.45)
        halo = np.array([1.0, 0.74, 0.40], F)
        img = img + (np.exp(-(hx / (19 * k)) ** 2) * 0.26 + np.exp(-(hx / (54 * k)) ** 2) * 0.10)[..., None] * halo * (0.6 if far else 1.0)
        col = ramp(np.clip(0.05 + 1.05 * core ** 0.8 - 0.30 * t, 0, 1), [(0.0, hexc('E8791C')), (0.35, hexc('FFB347')), (0.7, hexc('FFE49A')), (1.0, hexc('FFFBEC'))])
        img = comp(img, col * (0.95 if far else 1.04), m)
        return img

    # a soft darker breath behind the glass so it reads against the pale wall
    veil = blur(cv2.resize(np.maximum(back.a, front.a), (W, CH), interpolation=cv2.INTER_AREA), 16)
    img[:CH] = img[:CH] * (1 - 0.26 * veil)[..., None]
    img = lay(img, back)
    for x, y, k, far in flames:
        if far:
            img = flame(img, x, y, k, True)
    img = img + glow_at(X, Y, 450, 330, 120, 130)[..., None] * 0.30 * WARM + glow_at(X, Y, 450, 470, 150, 60)[..., None] * 0.22 * WARM
    img = lay(img, front)
    for x, y, k, far in flames:
        if not far:
            img = flame(img, x, y, k, False)
    acc = np.zeros((H, W, 3), F)
    for x, y, L in sparks:
        star_flare(acc, x, y, L, 0.85, np.array([1.0, 0.97, 0.90], F), 0.12)
    img = img + acc
    img = np.where(img < 0.88, img, 0.88 + 0.12 * (1 - np.exp(-(img - 0.88) / 0.12)))
    return finish(img, 0.10, 0.006, 6190)


def glow_at(X, Y, cx, cy, rx, ry):
    return np.exp(-(((X - cx) / rx) ** 2 + ((Y - cy) / ry) ** 2))


def fleck(X, Y, cx, cy, a, b, ang):
    """A small oval patch of refracted light: (window, mask)."""
    n = int(a * 2.2) + 3
    xa, ya, xb, yb = max(0, int(cx) - n), max(0, int(cy) - n), min(W, int(cx) + n), min(H, int(cy) + n)
    s = (slice(ya, yb), slice(xa, xb))
    dx, dy = X[s] - cx, Y[s] - cy
    u, v = dx * np.cos(ang) + dy * np.sin(ang), -dx * np.sin(ang) + dy * np.cos(ang)
    return s, np.exp(-((u / a) ** 2 + (v / b) ** 2) ** 1.5)


# ------------------------------------------------------------------ Saudi: the Sarawat range in ink wash, its terraces and crests drawn in gold
XR, ZR = 15.0, 60.0                      # the land: x from -15 to 15, depth from 0 to 60
NX, NZ = 1800, 2400


class Land:
    """A height map of folded mountains: long ridges, spurs running off them, and a valley winding away from us."""

    def __init__(self, seed):
        Zg, Xg = np.mgrid[0:NZ, 0:NX].astype(F)
        self.Z, self.X = Zg / NZ * ZR, (Xg / NX * 2 - 1) * XR
        big = self.bend(self.ridged(8.5, 6, seed, 0.46), seed + 500, 4.0)
        lo, hi = np.percentile(big, 0.5), np.percentile(big, 99.5)
        big = np.maximum((big - lo) / (hi - lo), 0)                     # summits keep their points
        big = np.where(big > 0.9, 0.9 + (big - 0.9) * 0.7, big)
        roll = self.noise(5.0, seed + 77) * 0.6 + self.noise(2.4, seed + 78) * 0.4
        valley = 2.4 * np.sin(self.Z * 0.11 + seed) * sstep(6, 20, self.Z) - 0.2
        side = np.abs(self.X - valley)
        amp = 1.2 + 5.6 * sstep(7, 34, self.Z) * (0.45 + 0.55 * sstep(0, 6, side)) + 1.6 * sstep(0.3, 3, side) * sstep(4, 9, self.Z)
        self.h = blur(big ** 1.15 * amp + (roll - 0.5), 2.0)
        self.gx = np.gradient(self.h, 2 * XR / NX, axis=1)
        self.gz = np.gradient(self.h, ZR / NZ, axis=0)

    def noise(self, lam, seed):
        g = rng(seed).random((int(ZR / lam) + 4, int(2 * XR / lam) + 4)).astype(F)
        return cv2.remap(g, (self.X + XR) / lam + 1.5, self.Z / lam + 1.5, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)

    def ridged(self, lam, octaves, seed, gain):
        tot, amp, nrm, w = np.zeros((NZ, NX), F), 1.0, 0.0, 1.0
        for i in range(octaves):
            q = (1 - np.abs(2 * np.clip(self.noise(lam, seed + 31 * i), 0, 1) - 1)) ** 1.5 * w
            w = np.clip(q * 1.6, 0, 1)
            tot, nrm, amp, lam = tot + q * amp, nrm + amp, amp * gain, lam / 2.0
        return tot / nrm

    def bend(self, a, seed, k):
        yy, xx = np.mgrid[0:NZ, 0:NX].astype(F)
        return cv2.remap(a, xx + (self.noise(9, seed) - 0.5) * k * NX / (2 * XR), yy + (self.noise(9, seed + 1) - 0.5) * k * NZ / ZR, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)

    def see(self, focal, horizon, eye, ss, steps=2600):
        """Cast a ray through every pixel. Returns visible mask, depth, height and the land's slope there."""
        W2, H2 = W * ss, H * ss
        Zs = np.geomspace(4.5, 58.0, steps).astype(F)
        xs = (np.arange(W2, dtype=F) + 0.5) / ss
        Xs = (xs[None, :] - 450) / focal * Zs[:, None]
        hs = cv2.remap(self.h, ((Xs / XR + 1) / 2 * NX).astype(F), np.repeat(Zs[:, None] / ZR * NZ, W2, 1).astype(F), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        m = np.minimum.accumulate((horizon - focal * (hs - eye) / Zs[:, None]) * ss, axis=0)
        rows = np.arange(H2, dtype=F) + 0.5
        idx = np.stack([np.searchsorted(-m[:, c], -rows, side='left') for c in range(W2)], 1)
        vis = idx < steps
        ii = np.clip(idx, 1, steps - 1)
        cc = np.repeat(np.arange(W2)[None, :], H2, 0)
        y1, y0 = m[ii, cc], np.minimum(m[ii - 1, cc], 1e5)
        t = np.clip((y0 - rows[:, None]) / np.maximum(y0 - y1, 1e-4), 0, 1)
        Zv = Zs[ii - 1] + (Zs[ii] - Zs[ii - 1]) * t
        hv = eye + (horizon - rows[:, None] / ss) * Zv / focal
        qx, qz = (((xs[None, :] - 450) / focal * Zv / XR + 1) / 2 * NX).astype(F), (Zv / ZR * NZ).astype(F)
        return vis, Zv, hv, cv2.remap(self.gx, qx, qz, cv2.INTER_LINEAR), cv2.remap(self.gz, qx, qz, cv2.INTER_LINEAR)


def leaf_gold(h, w, seed, lo=0.42, hi=0.92):
    """Gold leaf seen flat on: softly crumpled tones."""
    t = norm01(fbm(h, w, 26, 4, seed)) * 0.6 + norm01(fbm(h, w, 90, 3, seed + 1)) * 0.4
    return ramp(np.clip(lo + (hi - lo) * t, 0, 1), GOLD)


class InkSheet:
    """Small things drawn with the same ink, paper and gold as the mountains, at ss times the card's size."""

    def __init__(self, img, tooth, leaf_, ss):
        self.img, self.tooth, self.leaf, self.ss = img, tooth, leaf_, ss

    def mask(self, fn, box):
        """Draw in card coordinates inside a window; returns (slices, mask)."""
        from PIL import Image, ImageDraw
        x0, y0, x1, y1 = [int(v) for v in box]
        x0, y0, x1, y1 = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
        q = 3
        im = Image.new('L', ((x1 - x0) * self.ss * q, (y1 - y0) * self.ss * q), 0)
        k = self.ss * q
        fn(ImageDraw.Draw(im), lambda pts: [((x - x0) * k, (y - y0) * k) for x, y in pts], k)
        im = im.resize(((x1 - x0) * self.ss, (y1 - y0) * self.ss), Image.LANCZOS)
        sl = (slice(y0 * self.ss, y1 * self.ss), slice(x0 * self.ss, x1 * self.ss))
        return sl, np.asarray(im).astype(F) / 255

    def wash(self, fn, box, col, k=1.0, pool=0.25):
        """Opaque wash that keeps the paper's tooth and darkens a little where it pooled at the edge."""
        sl, m = self.mask(fn, box)
        t = self.tooth[sl]
        c = C(col)[None, None, :] * (0.95 + 0.12 * (t - 0.5))[..., None]
        rim = np.clip(m - blur(m, 2.4), 0, 1) * 1.6
        c = c * (1 - pool * rim)[..., None]
        self.img[sl] = comp(self.img[sl], np.clip(c, 0, 1), np.clip(m * k, 0, 1))

    def gold(self, fn, box, k=0.95):
        sl, m = self.mask(fn, box)
        self.img[sl] = comp(self.img[sl], self.leaf[sl], np.clip(m * k, 0, 1))

    def tower(self, x, y, w, h, depth, floors, seed, lean=0.06, wall='#EADCBF'):
        """A stone house of the highlands: battered walls, rows of white quartz, deep little windows, a stepped parapet.
        (x, y) = foot of the corner nearest us, w = front, depth = side."""
        r = rng(seed)
        t = lean * h * 0.5
        box = (x - depth - 12, y - h - 18, x + w + 12, y + 14)
        fl, ft = [(x, y), (x + w, y - w * 0.05)], [(x + w - t, y - h), (x + t * 0.4, y - h)]
        sl_, st_ = [(x - depth, y - depth * 0.16), (x, y)], [(x + t * 0.4, y - h), (x - depth + t, y - h)]
        poly = lambda pts: (lambda d, f, k: d.polygon(f(pts), fill=255))
        # the shade it throws on whatever stands behind it
        q, m = self.mask(poly([(a + 6, b + 3) for a, b in fl + ft]), box)
        self.img[q] = self.img[q] * (1 - 0.42 * blur(m, 5.0))[..., None]
        self.wash(poly(sl_ + st_), box, '#857C6A')
        self.wash(poly(fl + ft), box, wall)
        at = lambda u, v: (x + w * u - (t * u - t * 0.4 * (1 - u)) * v, y - w * 0.05 * u * (1 - v) - h * v)
        ats = lambda u, v: (x - depth * u + (t * u + t * 0.4 * (1 - u)) * v, y - depth * 0.16 * u * (1 - v) - h * v)
        # stepped corners of the parapet
        for u in (0.02, 0.5, 0.98):
            a = at(u, 1.0)
            self.wash(lambda d, f, k, a=a: d.polygon(f([(a[0] - 4.2, a[1] + 1), (a[0] + 4.2, a[1] + 1), (a[0] + 2.2, a[1] - 7), (a[0] - 2.2, a[1] - 7)]), fill=255), box, '#FBF6EA')
        # courses in gold, quartz in white
        lines_ = [0.93] + [i / floors for i in range(1, floors)]
        self.gold(lambda d, f, k: [(d.line(f([at(0, v), at(1, v)]), fill=255, width=int(0.9 * k)), d.line(f([ats(0, v), ats(1, v)]), fill=200, width=int(0.8 * k))) for v in lines_], box, 0.85)

        def quartz(d, f, k):
            for v in (0.965, 0.90):
                n = int(w / 4.6)
                for i in range(n):
                    q = f([at((i + 0.5) / n, v)])[0]
                    d.ellipse([q[0] - 1.15 * k, q[1] - 1.0 * k, q[0] + 1.15 * k, q[1] + 1.0 * k], fill=255)
                n = int(depth / 4.6)
                for i in range(n):
                    q = f([ats((i + 0.5) / n, v)])[0]
                    d.ellipse([q[0] - 1.0 * k, q[1] - 0.9 * k, q[0] + 1.0 * k, q[1] + 0.9 * k], fill=230)
        self.wash(quartz, box, '#FFFDF6', 0.95, 0.0)
        wins = []
        for i in range(floors):
            v = (i + 0.42) / floors
            m = 2 if w > 40 else 1
            for j in range(m):
                if i == 0 and j == 0:
                    continue
                wins.append(((j + 1) / (m + 1) + (r.random() - 0.5) * 0.05, v))
        ww, wh = 3.4, 5.0
        rect_ = lambda c, a, b: [(c[0] - a, c[1] - b), (c[0] + a, c[1] - b), (c[0] + a, c[1] + b), (c[0] - a, c[1] + b)]
        self.wash(lambda d, f, k: [d.polygon(f(rect_(at(u, v), ww + 1.5, wh + 1.5)), fill=255) for u, v in wins], box, '#FFFDF6', 0.95, 0.0)
        self.wash(lambda d, f, k: [d.polygon(f(rect_(at(u, v), ww, wh)), fill=255) for u, v in wins], box, '#173C40', 1.0, 0.0)
        self.wash(lambda d, f, k: [d.polygon(f(rect_(ats(0.5, (i + 0.45) / floors), 2.4, 4.4)), fill=255) for i in range(1, floors)], box, '#173C40', 0.9, 0.0)
        # a lamp lit behind two of them
        lit = [wins[i] for i in r.permutation(len(wins))[:max(1, len(wins) // 3)]]
        self.wash(lambda d, f, k: [d.polygon(f(rect_(at(u, v), ww, wh)), fill=255) for u, v in lit], box, '#F3B95A', 0.95, 0.0)
        self.gold(lambda d, f, k: (d.line(f([fl[0], fl[1], ft[0], ft[1], fl[0]]), fill=255, width=int(0.9 * k)), d.line(f([sl_[0], st_[1], st_[0]]), fill=255, width=int(0.9 * k))), box, 0.9)

    def juniper(self, x, y, h, seed, col='#123A3C', k=0.96):
        """A wind-bent juniper in a few wet dabs."""
        r = rng(seed)
        box = (x - h * 0.7, y - h * 1.15, x + h * 0.7, y + 4)
        dabs = []
        for i in range(70):
            v = r.random() ** 0.85
            tier = 0.5 + 0.5 * np.cos(v * 24 + seed)                          # branches hold their needles in loose tiers
            wd = h * (0.31 * (1 - v) ** 0.75 + 0.02) * (0.62 + 0.38 * tier)
            u = (r.random() * 2 - 1) * (0.4 + 0.6 * r.random())
            dabs.append((x + u * wd + v * h * 0.06, y - h * (0.10 + 0.88 * v) + abs(u) * h * 0.03, h * (0.026 + 0.030 * r.random()) * (1.2 - 0.5 * v)))

        def fn(d, f, kk):
            d.line(f([(x, y + 2), (x + h * 0.02, y - h * 0.5)]), fill=255, width=max(1, int(h * 0.05 * kk)))
            for a, b, q in dabs:
                c = f([(a, b)])[0]
                d.ellipse([c[0] - q * 1.7 * kk, c[1] - q * kk, c[0] + q * 1.7 * kk, c[1] + q * kk], fill=255)
        self.wash(fn, box, col, k, 0.0)

    def bird(self, x, y, a, tilt, k=0.85):
        pts = lambda sg: bez((x, y), (x + sg * a * 0.45, y - a * 0.62), (x + sg * a, y - a * 0.10 + tilt * sg * a * 0.3), 14)

        def fn(d, f, kk):
            for sg in (-1, 1):
                q = pts(sg)
                for i in range(len(q) - 1):
                    d.line(f([q[i], q[i + 1]]), fill=255, width=max(1, int((1.9 - 1.3 * i / len(q)) * a / 12 * kk)))
        self.wash(fn, (x - a - 3, y - a, x + a + 3, y + a), '#20494D', k, 0.0)


def d_sarawat():
    ss = 2
    focal, horizon, eye = 1700.0, 1168.0, 3.0
    vis, Zv, hv, gx, gz = Land(31).see(focal, horizon, eye, ss)
    H2, W2 = H * ss, W * ss
    X, Y = grid(H2, W2)
    X, Y = X / ss, Y / ss
    big = lambda a: cv2.resize(a.astype(F), (W2, H2), interpolation=cv2.INTER_LINEAR)
    # ---- paper and a breath of sky
    tooth = norm01(fbm(H2, W2, 520, 2, 6301) * 0.6 + fbm(H2, W2, 180, 2, 6302) * 0.4)
    bloom = big(norm01(fbm(H, W, 9, 4, 6303)))
    paper_ = C('#FDFBF5')[None, None, :] * (0.988 + 0.018 * (tooth - 0.5))[..., None]
    sky = np.clip(0.12 * sstep(330, -160, Y) + 0.24 * np.exp(-((Y - 955) / 195) ** 2), 0, 1) * (0.40 + 0.80 * bloom)
    img = paper_ * (1 - sky[..., None] * (1 - C('#B9D3D6')))
    # ---- the sun: a disc of gold leaf, sinking into the mist
    sx_, sy_, sr = 408.0, 994.0, 94.0
    dsun = np.hypot(X - sx_, Y - sy_)
    img = img * (1 - 0.42 * np.exp(-(dsun / 230) ** 2)[..., None] * (1 - C('#FBE3B0')))
    sun = np.clip((sr - dsun) * ss + 0.5, 0, 1)
    veil = 1 - 0.55 * sstep(974, 1084, Y + 16 * (bloom - 0.5))
    img = comp(img, np.clip(leaf_gold(H2, W2, 6310, 0.60, 0.93) * 1.03, 0, 1), sun * veil * 0.97)
    # ---- the mountains: ink laid wetter and paler the further they are
    d = np.clip((np.log(Zv) - np.log(5)) / (np.log(55) - np.log(5)), 0, 1)
    nn = np.sqrt(gx ** 2 + gz ** 2 + 1)
    dif = np.clip((0.80 * gx + 0.60 + 0.10 * gz) / nn, 0, 1)          # the sun is behind the left shoulder of the valley
    tone = ramp(d, [(0.0, hexc('12383D')), (0.28, hexc('235257')), (0.5, hexc('4E7F80')), (0.74, hexc('8CAEAC')), (1.0, hexc('C2D3D0'))])
    tone = tone * (0.66 + 0.62 * dif)[..., None]
    fogh = 0.55 + 3.3 * sstep(8, 45, Zv) + 0.80 * np.exp(-((Zv - 14.6) / 3.0) ** 2) * sstep(11.3, 12.4, Zv)      # a sea of cloud lies in the valley
    fog = np.clip((fogh - hv) / (0.6 + 2.0 * sstep(6, 40, Zv)), 0, 1) * sstep(5.5, 12, Zv)
    fog = np.clip(fog * (0.80 + 0.36 * bloom), 0, 0.97)
    # pigment: it settles in the paper, gathers at the crests and blooms where it dried slowly
    lz = np.where(vis, np.log(Zv), 5.0)
    jump = np.zeros_like(lz)
    jump[1:] = np.clip(lz[:-1] - lz[1:], 0, None)
    crest = (jump > 0.05).astype(F)
    below = np.zeros_like(crest)
    for k in range(1, 15):
        below = np.maximum(below, shift(crest, 0, k) * (1 - k / 15))
    dens = (0.90 + 0.22 * (tooth - 0.5) * (0.4 + d) + 0.16 * (big(norm01(fbm(H, W, 26, 4, 6304))) - 0.5)) * (1 - fog)
    ink_ = 1 - (1 - tone) * np.clip(dens, 0, 1.06)[..., None]
    ink_ = ink_ * (1 - 0.16 * below * (1 - fog))[..., None]
    land = img * 0 + paper_
    land = land * np.clip(ink_, 0, 1)
    img = comp(img, land, vis.astype(F))
    # ---- gold: contour lines for the terraces, every fifth one stronger, and a brushed line along each crest
    leaf_ = leaf_gold(H2, W2, 6311, 0.52, 0.94)
    close = Zv < 11.7

    def contours(sp, wpx, where):
        u = hv / sp
        g = np.hypot(np.gradient(u, axis=1), np.gradient(u, axis=0))
        fr = np.abs(u - np.round(u))
        return np.clip(wpx - fr / np.maximum(g, 1e-4) + 0.5, 0, 1) * (g < 0.30) * vis * where
    # the near slopes are farmed: every step of the hillside is a field with a dark foot and a pale lip
    step_ = (hv / 0.085) % 1.0
    img = img * (1 + (0.15 * (step_ - 0.5) * close * vis)[..., None])
    sp = 0.15
    fine = contours(sp, 0.50, ~close) * (1 - fog) ** 1.2 * (0.30 + 0.36 * (1 - d)) + contours(0.085, 0.75, close) * 0.62
    bold = contours(sp * 5, 1.05, ~close) * (1 - fog) ** 1.1 * 0.78 + contours(0.085 * 5, 1.2, close) * 0.85
    edge = cv2.dilate(crest, np.ones((4, 3), np.uint8))
    edge = blur(edge, 0.7) * np.clip(1.15 - fog, 0, 1) * np.clip(0.55 + 0.9 * big(norm01(fbm(H, W, 40, 2, 6305))), 0, 1)
    img = comp(img, leaf_, np.clip(np.maximum(fine, bold), 0, 1))
    img = comp(img, leaf_, np.clip(edge, 0, 1))
    # ---- a village on the near shoulder, junipers round it, swifts over the valley
    top = np.where((close & vis).any(0), (close & vis).argmax(0), H2)[::ss] / ss
    at = lambda x: float(top[int(np.clip(x, 0, W - 1))])
    ik = InkSheet(np.clip(img, 0, 1.1), tooth, leaf_, ss)
    r = rng(6320)
    for x, h in ((100, 46), (112, 34), (262, 40), (276, 30), (318, 26), (352, 34), (395, 22), (430, 26)):
        ik.juniper(x, at(x) + 4, h, int(x), '#15403F')
    ik.tower(146, at(146) + 12, 36, 146, 26, 5, 6332, 0.10)
    ik.tower(212, at(212) + 12, 34, 88, 24, 3, 6331, 0.07, '#E6D6B6')
    ik.tower(176, at(176) + 24, 32, 50, 20, 2, 6333, 0.05, '#F1E6CE')
    ik.juniper(128, at(128) + 16, 38, 81, '#0F3638')
    ik.juniper(222, at(222) + 24, 44, 82, '#0F3638')
    ik.juniper(240, at(240) + 22, 30, 83, '#0F3638')
    for x, h in ((690, 30), (706, 22), (742, 34), (760, 24), (798, 36), (812, 26)):
        ik.juniper(x, at(x) + 4, h, int(x), '#15403F')
    for x, y, a_, t in ((570, 922, 13, 0.5), (600, 906, 10, -0.4), (621, 930, 9, 0.6), (644, 911, 11, 0.1), (674, 934, 8, -0.5)):
        ik.bird(x, y, a_, t)
    img = ik.img
    out = cv2.resize(np.clip(img, 0, 1.2).astype(F), (W, H), interpolation=cv2.INTER_AREA)
    return finish(out, 0.03, 0.006, 6390)


# ------------------------------------------------------------------ Egyptian: a child's picture pressed in plasticine, rainbow and pyramids, ducks on the Nile
class Clay:
    """Plasticine on a board. Every piece has rounded shoulders, finger dents, the odd fingerprint, a waxy sheen and a
    soft contact shadow on whatever is under it. Coordinates are the card's; the board is worked at twice its size."""
    S = 2

    def __init__(self, img, seed):
        self.img = img
        h, w = img.shape[:2]
        self.h, self.w = h, w
        self.r = rng(seed)
        self.prints = self.fingerprints(h, w, seed + 1)
        self.dents = fbm(h, w, 46, 3, seed + 2) - 0.5
        self.knead = fbm(h, w, 14, 4, seed + 3) - 0.5
        self.light = unit3((-0.46, -0.62, 0.64))

    def fingerprints(self, h, w, seed, n=250):
        """Patches of loop-shaped ridges scattered over the whole board, -1..1."""
        r = rng(seed)
        out = np.zeros((h, w), F)
        for _ in range(n):
            cx, cy = r.random() * w, r.random() * h
            a, b = (30 + 16 * r.random()) * self.S, (40 + 22 * r.random()) * self.S
            ang = r.random() * np.pi
            n_ = int(b * 1.2)
            xa, ya, xb, yb = max(0, int(cx) - n_), max(0, int(cy) - n_), min(w, int(cx) + n_), min(h, int(cy) + n_)
            yy, xx = np.mgrid[ya:yb, xa:xb].astype(F)
            dx, dy = xx - cx, yy - cy
            u, v = dx * np.cos(ang) + dy * np.sin(ang), -dx * np.sin(ang) + dy * np.cos(ang)
            fall = np.clip(1 - (u / a) ** 2 - (v / b) ** 2, 0, 1)
            rho = np.hypot(u * 1.25, v * 0.8 + 0.18 * b * np.cos(u / a * 1.4)) + 4 * np.sin(v / b * 3 + r.random() * 6)
            ridge = np.sin(rho * 2 * np.pi / (4.6 * self.S))
            out[ya:yb, xa:xb] = np.where(fall > 0.02, ridge * np.sqrt(fall), out[ya:yb, xa:xb])
        return blur(out, 0.8)

    def window(self, pts, pad):
        p = np.array(pts, F) * self.S
        x0, y0 = np.floor(p.min(0) - pad).astype(int)
        x1, y1 = np.ceil(p.max(0) + pad).astype(int)
        return max(0, x0), max(0, y0), min(self.w, x1), min(self.h, y1)

    def mask(self, box, fn):
        from PIL import Image, ImageDraw
        x0, y0, x1, y1 = box
        q = 2
        im = Image.new('L', ((x1 - x0) * q, (y1 - y0) * q), 0)
        k = self.S * q
        fn(ImageDraw.Draw(im), lambda pts: [(x * k - x0 * q, y * k - y0 * q) for x, y in pts], k)
        return np.asarray(im.resize((x1 - x0, y1 - y0), Image.LANCZOS)).astype(F) / 255

    def press(self, box, m, col, up=7.0, edge=7.0, dent=1.5, print_=0.55, sh=(3, 5, 5, 0.42), extra=None, col2=None, gloss=1.0):
        """Lay a piece down: m = its coverage in the window, up/edge = how high it stands and how round its shoulders are."""
        x0, y0, x1, y1 = box
        sl = (slice(y0, y1), slice(x0, x1))
        S = self.S
        solid = (m > 0.5).astype(np.uint8)
        dt = cv2.distanceTransform(solid, cv2.DIST_L2, 5).astype(F)
        t = np.clip(dt / (edge * S), 0, 1)
        z = up * S * np.sqrt(np.clip(1 - (1 - t) ** 2, 0, 1))
        inner = np.clip(dt / (3 * S), 0, 1)
        z = z + (self.dents[sl] * dent * 2.2 * S + self.prints[sl] * print_ * 0.42) * inner
        if extra is not None:
            z = z + extra * S * inner
        gy, gx = np.gradient(blur(z, 0.7))
        n = np.dstack([-gx, -gy, np.full_like(z, 1.0)])
        n /= np.linalg.norm(n, axis=2, keepdims=True)
        # shadow: tight in the corner where it touches, wider where it stands clear
        a = m
        for dx, dy, s_, k in ((sh[0] * 0.3, sh[1] * 0.3, 1.2, sh[3] * 0.9), (sh[0], sh[1], sh[2], sh[3])):
            pad = int(3 * s_ * S + 12 * S)
            X0, Y0, X1, Y1 = max(0, x0 - pad), max(0, y0 - pad), min(self.w, x1 + pad), min(self.h, y1 + pad)
            big = np.zeros((Y1 - Y0, X1 - X0), F)
            big[y0 - Y0:y1 - Y0, x0 - X0:x1 - X0] = a
            big = blur(shift(big, int(dx * S), int(dy * S)), s_ * S) * k
            self.img[Y0:Y1, X0:X1] *= 1 - big[..., None] * np.array([1.0, 0.94, 0.84], F)
        c = C(col) if isinstance(col, str) else np.array(col, F)
        c = np.broadcast_to(c, z.shape + (3,)).copy()
        if col2 is not None:                                             # another colour kneaded in, not quite mixed
            mx = np.clip(self.knead[sl] * 3.2 + 0.25, 0, 1)[..., None]
            c = c * (1 - 0.55 * mx) + C(col2) * 0.55 * mx
        c = c * (1 + 0.10 * self.knead[sl])[..., None]
        ndl = (n * self.light).sum(2)
        d = np.clip((ndl + 0.30) / 1.30, 0, 1)
        o = c * (0.40 + 0.72 * d)[..., None]
        o = o * (1 - (1 - c) * ((1 - d) * 0.42)[..., None])               # shade is a deeper version of the colour itself
        hv = unit3(self.light + np.array([0, 0, 1], F))
        nh = np.clip((n * hv).sum(2), 0, 1)
        o = o + ((nh ** 16 * 0.10 + nh ** 70 * 0.15) * gloss)[..., None]
        o = o + (np.clip(1 - n[..., 2], 0, 1) ** 2 * 0.10)[..., None] * c
        self.img[sl] = comp(self.img[sl], np.clip(o, 0, 1.1), m)

    def slab(self, pts, col, up=6.0, edge=7.0, wob=1.4, **k):
        """A rolled-flat piece cut to an outline, its edge slightly uneven."""
        p = np.array(pts, F)
        if wob:
            q = np.concatenate([p, p[:1]], 0)
            L = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(q, axis=0).T))])
            s_ = np.arange(0, L[-1], 5.0)
            p = np.stack([np.interp(s_, L, q[:, 0]), np.interp(s_, L, q[:, 1])], 1)
            ph = self.r.random(4) * 6.28
            w = np.sin(s_ / 17 + ph[0]) * 0.6 + np.sin(s_ / 41 + ph[1]) + np.sin(s_ / 9 + ph[2]) * 0.3
            t = np.gradient(p, axis=0)
            t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-4)
            p = p + np.stack([-t[:, 1], t[:, 0]], 1) * (w * wob)[:, None]
        box = self.window(p, 4)
        pl = [tuple(v) for v in p]
        self.press(box, self.mask(box, lambda d, f, k_: d.polygon(f(pl), fill=255)), col, up, edge, **k)

    def ball(self, x, y, rx, ry=None, ang=0.0, col='#FFFFFF', flat=0.62, **k):
        ry = rx if ry is None else ry
        a = np.linspace(0, 2 * np.pi, 48, endpoint=False)
        ph = self.r.random(3) * 6.28
        q = 1 + 0.018 * np.sin(2 * a + ph[0]) + 0.012 * np.sin(3 * a + ph[1])
        ca, sa = np.cos(ang), np.sin(ang)
        pts = [(x + rx * np.cos(t) * g * ca - ry * np.sin(t) * g * sa, y + rx * np.cos(t) * g * sa + ry * np.sin(t) * g * ca) for t, g in zip(a, q)]
        m = min(rx, ry)
        k.setdefault('dent', min(1.5, m * 0.05))
        self.slab(pts, col, up=m * flat, edge=m * 0.98, wob=0, **k)

    def rope(self, path, rad, col, r1=None, taper=False, **k):
        """A coil rolled under the palm: uneven thickness, rounded ends."""
        p = np.array(path, F)
        L = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))])
        s_ = np.arange(0, L[-1] + 0.01, 1.4)
        xs, ys = np.interp(s_, L, p[:, 0]), np.interp(s_, L, p[:, 1])
        ph = self.r.random(3) * 6.28
        w = 1 + 0.045 * np.sin(s_ / 23 + ph[0]) + 0.035 * np.sin(s_ / 9.5 + ph[1])
        rr = np.interp(s_, [0, L[-1]], [rad, rad if r1 is None else r1]) * w
        if taper:
            rr = rr * np.clip(np.minimum(s_, L[-1] - s_) / (rad * 2.2) + 0.45, 0, 1)
        box = self.window(np.stack([xs, ys], 1), rad * self.S + 6)

        def fn(d, f, kk):
            for (a, b), q in zip(f(list(zip(xs, ys))), rr):
                d.ellipse([a - q * kk, b - q * kk, a + q * kk, b + q * kk], fill=255)
        k.setdefault('dent', 0.5)
        self.press(box, self.mask(box, fn), col, rad * 0.86, rad * 0.98, **k)

    def score(self, pts, w=1.5, deep=0.30):
        """A line pressed in with the edge of a stick."""
        box = self.window(pts, 14)
        x0, y0, x1, y1 = box
        sl = (slice(y0, y1), slice(x0, x1))
        m = self.mask(box, lambda d, f, kk: d.line(f(pts), fill=255, width=max(1, int(w * kk)), joint='curve'))
        g = blur(m, 0.8 * self.S / 2)
        lit = np.clip(shift(g, 2, 3) - g, 0, 1)
        self.img[sl] = self.img[sl] * (1 - deep * g)[..., None] + (lit * 0.10)[..., None]


def d_salsal():
    S = Clay.S
    H2, W2 = H * S, W * S
    X, Y = grid(H2, W2)
    X, Y = X / S, Y / S
    # ---- the board: sky smeared on with a thumb, pale where the names go
    stops = [(0, '#8ED1EA'), (280, '#B5E3F0'), (560, '#DDF3F4'), (820, '#FBF5E6'), (1080, '#FFE9CB'), (1600, '#FFE3BE')]
    y = np.arange(H2, dtype=F) / S
    col = np.stack([np.interp(y, [p for p, _ in stops], [C(h)[c] for _, h in stops]) for c in range(3)], 1)
    wav = (fbm(H2, W2, 7, 3, 6401) - 0.5) * 150
    base = np.stack([np.interp(Y + wav, y, col[:, c]) for c in range(3)], 2).astype(F)
    stroke = norm01(blur_xy(fbm(H2, W2, 120, 2, 6402), 60, 5.0))
    yy, xx = np.mgrid[0:H2, 0:W2].astype(F)
    bend = (fbm(H2, W2, 6, 3, 6403) - 0.5) * 260
    stroke = cv2.remap(stroke, xx, (yy + bend).astype(F), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    cl = Clay(base.copy(), 6410)
    calm = 0.86 - 0.52 * np.exp(-((Y - 600) / 330) ** 4)
    z = stroke * 6.0 * calm + cl.prints * 0.26 * calm + cl.dents * 6.0 * calm
    gy, gx = np.gradient(blur(z, 0.9))
    n = np.dstack([-gx, -gy, np.ones_like(z)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    d = (n * cl.light).sum(2) / cl.light[2]
    hv = unit3(cl.light + np.array([0, 0, 1], F))
    cl.img = np.clip(base * (1 + 0.62 * (d - 1))[..., None] + (np.clip((n * hv).sum(2), 0, 1) ** 40 * 0.05)[..., None], 0, 1).astype(F)
    r = cl.r
    white = '#FBF8F2'

    def cloud(x, y, k, seed):
        q = rng(seed)
        for dx, dy, rr in ((-70, 8, 30), (70, 10, 28), (-38, -14, 38), (36, -10, 36), (0, -30, 42), (-18, 12, 34), (26, 14, 32)):
            cl.ball(x + dx * k, y + dy * k, rr * k * (0.95 + 0.1 * q.random()), col=white, flat=0.50, print_=0.8, sh=(3, 6, 6, 0.26))

    # ---- sun: a coil wound round on itself, with little sausages for rays
    sx, sy = 706.0, 206.0
    for i in range(14):
        a = i * 2 * np.pi / 14 + 0.1
        q0, q1 = 73, (104 if i % 2 else 92)
        cl.rope([(sx + q0 * np.cos(a), sy + q0 * np.sin(a)), (sx + q1 * np.cos(a), sy + q1 * np.sin(a))], 7.4, '#F79A2B' if i % 2 else '#FBC02D', 6.0, sh=(2, 4, 4, 0.32))
    cl.ball(sx, sy, 59, col='#F2A01C', flat=0.12, sh=(3, 6, 7, 0.34))
    t = np.linspace(0.0, 3.62 * 2 * np.pi, 460)
    cl.rope([(sx + (3.4 + 2.36 * q) * np.cos(q + 0.4), sy + (3.4 + 2.36 * q) * np.sin(q + 0.4)) for q in t], 6.7, '#FFD23F', sh=(1.5, 2.5, 2, 0.40))
    cloud(196, 214, 0.92, 1)

    # ---- rainbow, six ropes laid side by side
    cx, cy = 450.0, 1316.0
    bows = ['#E2483D', '#F28C2E', '#F9CF3E', '#67B95E', '#369FD3', '#8A63B8']
    for i, c in enumerate(bows):
        q = 392 - i * 25.4
        cl.rope([(cx + q * np.cos(a), cy - q * np.sin(a)) for a in np.linspace(-0.05, np.pi + 0.05, 200)], 13.2, c, print_=0.7, sh=(3, 5, 4, 0.34))

    # ---- pyramids: two flat pieces each, with courses pressed in
    def pyramid(ax, ay, bl, br, by, mid, lit, dark, rows):
        cl.slab([(ax, ay), (br, by), (bl, by)], lit, 8, 6, 1.0, print_=0.9, sh=(5, 6, 8, 0.36))
        cl.slab([(ax + 1, ay + 3), (br, by), (mid, by)], dark, 8.5, 6, 0.8, print_=0.9, sh=(1, 1, 2, 0.20))
        for i in range(1, rows):
            t_ = i / rows
            yv = ay + (by - ay) * t_
            xl, xm, xr = ax + (bl - ax) * t_, ax + (mid - ax) * t_, ax + (br - ax) * t_
            cl.score([(xl + 7, yv + 1.5), (xm - 1, yv + 3 * t_)], 1.7, 0.26)
            cl.score([(xm + 3, yv + 3 * t_), (xr - 7, yv)], 1.7, 0.26)
            m = int((xm - xl) / 34)
            for j in range(m):
                x_ = xl + (xm - xl) * (j + 0.5 + 0.5 * (i % 2)) / (m + 0.5)
                if x_ < xm - 6:
                    cl.score([(x_, yv + 3), (x_ + 0.5, yv + (by - ay) / rows - 1)], 1.5, 0.22)
    pyramid(602, 1128, 486, 716, 1306, 632, '#EDBE63', '#CF9A44', 6)
    pyramid(428, 1062, 246, 606, 1318, 486, '#F4C869', '#D8A24A', 8)

    # ---- green banks
    bank = lambda y0, a, k, ph: [(x, y0 + a * np.sin(x / k + ph)) for x in np.linspace(-30, 930, 70)]
    cl.slab(bank(1298, 12, 128, 0.4) + [(930, 1480), (-30, 1480)], '#6DB552', 9, 12, 2.0, print_=1.0, col2='#8CCB5E', sh=(0, -5, 7, 0.26))
    cloud(96, 1262, 0.86, 2)
    cloud(806, 1262, 0.86, 3)

    # ---- date palms
    def palm(x, y, h, lean, seed, k=1.0):
        q = rng(seed)
        n_ = int(h / (12.5 * k))
        for i in range(n_):
            t_ = i / (n_ - 1)
            cl.ball(x + lean * t_ ** 1.6, y - h * t_, (12.5 - 4.2 * t_) * k, 8.4 * k, 0.04 * q.normal(), '#A9683A' if i % 2 else '#95592F', flat=0.6, sh=(2, 3, 3, 0.34))
        tx, ty = x + lean, y - h
        for a, L in ((-2.95, 86), (-0.20, 84), (-2.48, 92), (-0.66, 90), (-2.02, 80), (-1.12, 80), (-1.57, 70)):
            L *= k
            ex, ey = tx + np.cos(a) * L, ty + np.sin(a) * L * 0.80 + 26 * k * abs(np.cos(a))
            pth = bez((tx, ty), (tx + np.cos(a) * L * 0.55, ty + np.sin(a) * L * 0.95 - 10 * k), (ex, ey), 26)
            p_ = np.array(pth, F)
            tt = np.gradient(p_, axis=0)
            tt /= np.linalg.norm(tt, axis=1, keepdims=True)
            nn = np.stack([-tt[:, 1], tt[:, 0]], 1)
            wd = 12.5 * k * np.sin(np.pi * np.linspace(0.04, 1, 26) ** 0.8) ** 0.8 + 1.0
            cl.slab([tuple(v) for v in p_ + nn * wd[:, None]] + [tuple(v) for v in (p_ - nn * wd[:, None])[::-1]], ['#3E9B52', '#4CAF5B', '#348A48'][q.integers(0, 3)], 5.5 * k, 8 * k, 0.5, sh=(2, 4, 4, 0.34))
            cl.score(pth[2:-2], 1.6, 0.30)
            for j in range(4, 23, 3):
                for sg in (-1, 1):
                    a0 = p_[j]
                    cl.score([tuple(a0 + nn[j] * sg * 1.5), tuple(a0 + nn[j] * sg * wd[j] * 0.82 + tt[j] * 6 * k)], 1.2, 0.20)
        for dx, dy in ((-9, 9), (8, 10), (0, 15), (-4, 4), (6, 3)):
            cl.ball(tx + dx * k, ty + dy * k, 6.0 * k, col='#E0702B', sh=(1, 2, 2, 0.36))
    palm(246, 1330, 128, -14, 11, 0.86)
    palm(694, 1326, 108, 12, 12, 0.76)

    # ---- flowers on the near bank
    for x, y_, c in ((76, 1352, '#F2789F'), (148, 1368, '#FFFFFF'), (356, 1352, '#F9CF3E'), (520, 1346, '#F2789F'), (598, 1358, '#FFFFFF'), (770, 1354, '#8A63B8'), (842, 1364, '#F9CF3E')):
        cl.rope([(x, y_ + 2), (x + 1, y_ + 24)], 2.6, '#3E9B52', sh=(1, 2, 2, 0.3))
        for i in range(5):
            a = i * 2 * np.pi / 5 - np.pi / 2
            cl.ball(x + 8.4 * np.cos(a), y_ + 8.4 * np.sin(a), 6.2, col=c, sh=(1, 2, 2, 0.30))
        cl.ball(x, y_, 5.2, col='#F28C2E' if c != '#F9CF3E' else '#C8532B', sh=(1, 1.5, 1.5, 0.34))

    # ---- the Nile: ropes of blue laid in waves
    cl.slab(bank(1404, 7, 96, 1.8) + [(930, 1640), (-30, 1640)], '#2C86BE', 8, 10, 1.0, sh=(0, -4, 6, 0.30))
    blues = ['#3AA0D4', '#6CC3E6', '#2F8FC8', '#8FD6EE', '#3AA0D4', '#5BB8E0', '#2F8FC8']

    def wave(i):
        y0 = 1424 + i * 31
        cl.rope([(x, y0 + 8.5 * np.sin(x / 31.0 + i * 1.9)) for x in np.linspace(-30, 930, 260)], 13.0, blues[i], print_=0.7, sh=(2, 4, 4, 0.34))

    def duck(x, y_, k, face=-1, col='#FFD23F', wing='#F9B81E'):
        """A round duck floating on the waves; face = -1 looks left."""
        f = lambda a, b: (x + face * a * k, y_ + b * k)
        body = [f(*p) for p in bez3((-58, -14), (-40, -16), (-30, -30), (0, -30), 14) + bez3((0, -30), (34, -32), (56, -18), (52, 8), 16)[1:] + bez3((52, 8), (46, 34), (-34, 36), (-50, 8), 18)[1:]]
        cl.slab(body, col, 17 * k, 30 * k, 0.5, dent=0.9, sh=(3, 5, 5, 0.34))
        cl.ball(*f(34, -50), 27 * k, col=col, flat=0.74, dent=0.8, sh=(2, 4, 4, 0.30))
        beak = [f(*p) for p in ((54, -58), (80, -50), (82, -44), (56, -38))]
        cl.slab(beak, '#F2792B', 6 * k, 7 * k, 0.4, sh=(1, 2, 2, 0.34))
        cl.score([f(58, -47), f(78, -47)], 1.2 * k + 0.4, 0.34)
        w_ = [f(*p) for p in bez3((22, -6), (10, -24), (-20, -22), (-44, -12), 14) + bez3((-44, -12), (-30, 14), (10, 20), (22, -6), 16)[1:]]
        cl.slab(w_, wing, 7 * k, 11 * k, 0.4, sh=(2, 3, 3, 0.32))
        for q in (0.30, 0.55, 0.80):
            a, b = f(16 - 48 * q, -14 + 5 * q), f(8 - 50 * q, 7 - 9 * q)
            cl.score([a, b], 1.4 * k + 0.4, 0.28)
        cl.ball(*f(42, -56), 4.8 * k, col='#231D1A', flat=0.8, sh=(0.6, 1, 1, 0.3), gloss=2.2)
        cl.ball(*f(43.6, -57.8), 1.5 * k, col='#FFFFFF', flat=0.5, sh=(0, 0, 0.5, 0.0))
        cl.ball(*f(27, -42), 5.0 * k, col='#F7A08A', flat=0.22, sh=(0, 0, 0.5, 0.0))

    wave(0)
    wave(1)
    duck(318, 1466, 1.06)
    wave(2)
    duck(470, 1500, 0.56, wing='#FBC02D')
    duck(556, 1489, 0.52, wing='#FBC02D')
    duck(636, 1500, 0.54, wing='#FBC02D')
    for i in (3, 4, 5, 6):
        wave(i)
    # a pink lotus in the near water
    for a, L in ((-2.7, 30), (-0.44, 30), (-2.2, 35), (-0.94, 35), (-1.57, 38)):
        lx, ly = 742, 1546
        ex, ey = lx + np.cos(a) * L, ly + np.sin(a) * L
        p_ = np.array([lx, ly], F)
        dirv = np.array([np.cos(a), np.sin(a)], F)
        nv = np.array([-dirv[1], dirv[0]], F)
        ts = np.linspace(0, 1, 14)
        wd = 11.5 * np.sin(np.pi * ts ** 0.85) ** 0.8
        cl.slab([tuple(p_ + dirv * L * q + nv * w_) for q, w_ in zip(ts, wd)] + [tuple(p_ + dirv * L * q - nv * w_) for q, w_ in zip(ts[::-1], wd[::-1])], '#F49AB8' if abs(a + 1.57) > 0.1 else '#F7B4CB', 6, 9, 0.3, sh=(1.5, 3, 3, 0.32))
    cl.slab([(700, 1546), (742, 1538), (786, 1547), (742, 1560)], '#3E9B52', 5, 7, 0.6, sh=(2, 3, 3, 0.32))

    out = cv2.resize(np.clip(cl.img, 0, 1.1).astype(F), (W, H), interpolation=cv2.INTER_AREA)
    return finish(out, 0.06, 0.006, 6490)
