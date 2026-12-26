"""Invitation backgrounds, part AF: quilled paper, «ورق مبروم» (Egyptian; henna, engagement).

Narrow strips of coloured paper, curled and pinched into tight coils, loose coils, teardrops, marquises and open
scrolls, stand glued on edge on a sheet of warm ivory cotton paper, in henna-night colours (henna terracotta, deep
green, mustard, dusty rose, maroon, and a few strips with a gilded edge). A crown across the top: a henna rosette (a
gilded bullseye, rose and terracotta teardrop petals, green sepals, a ring of dots) between two paisleys («كشمير»)
with gilded outlines, coiled eyes and dotted edges, vines sweeping out under them with marquise leaves, tendrils,
little blossoms and curled ends, and a pendant of tight coils falling from the rosette. A smaller echo at the foot.
The middle of the card stays clean ivory for the text.

How it is drawn. Every strip is a polyline in card coordinates: its path seen from above. A Bench rasterises the
strips of one part of the card at S times the card's size (their footprint, colour, and which have a gilded edge),
then builds the picture the way a camera a little in front of the card sees it: first the paper, darkened at the
foot of every wall and in the narrow channels between turns, with the soft shadow each wall throws down and to the
right; then the walls, stacked in thin slices from the paper up to the top edge, every slice moved a touch up the
card (a raised thing is seen a little higher). So the face of a wall that looks toward the camera shows as a band,
the walls in front hide the ones behind, and the top edges come last, catching the light."""
import numpy as np
import cv2
from kit import *  # noqa: F401,F403
from kit import H, W, C, F, fbm, blur, comp, grid, rng, ramp, finish, GOLD, normals


def af_unit(v):
    v = np.array(v, F)
    return v / np.linalg.norm(v)


AF_H = 24.0                                   # strip height (3 mm) in card px
AF_T = 1.6                                    # paper thickness in card px
AF_TILT = np.array([0.02, -0.085], F)          # where the top of a wall appears, per px of height
AF_L = af_unit((-0.48, -0.56, 0.78))          # soft light from the upper left
AF_CAM = af_unit(-AF_TILT)                    # the camera, as seen from the card: a little toward the bottom


# ------------------------------------------------------------------ geometry helpers
def af_cr(pts, n=12, closed=False):
    """Catmull-Rom curve through control points."""
    p = np.array(pts, F)
    p = np.vstack([p[-1:], p, p[:2]]) if closed else np.vstack([p[:1], p, p[-1:]])
    out = []
    for i in range(1, len(p) - 2):
        p0, p1, p2, p3 = p[i - 1], p[i], p[i + 1], p[i + 2]
        for t in np.linspace(0, 1, n, endpoint=False):
            t2, t3 = t * t, t * t * t
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    out.append(p[1] if closed else p[-2])
    return np.array(out, F)


def af_resample(pts, step=0.7):
    """Even spacing along a polyline."""
    p = np.asarray(pts, F)
    seg = np.hypot(*np.diff(p, axis=0).T)
    cum = np.concatenate([[0.0], np.cumsum(seg)])
    L = float(cum[-1])
    if L < 1e-6:
        return p
    n = max(2, int(L / step) + 1)
    s = np.linspace(0, L, n)
    return np.stack([np.interp(s, cum, p[:, 0]), np.interp(s, cum, p[:, 1])], 1).astype(F)


def af_offset(pts, d, closed=False):
    """A parallel curve at distance d (positive: to the left of the direction of travel, in y-down coordinates)."""
    p = np.asarray(pts, F)
    if closed:
        tg = np.roll(p, -1, 0) - np.roll(p, 1, 0)
    else:
        tg = np.gradient(p, axis=0)
    tg /= np.linalg.norm(tg, axis=1, keepdims=True) + 1e-9
    nv = np.stack([tg[:, 1], -tg[:, 0]], 1)
    return p + nv * d


def af_rot(pts, ang, c=(0.0, 0.0)):
    p = np.asarray(pts, F)
    ca, sa = np.cos(ang), np.sin(ang)
    x, y = p[:, 0], p[:, 1]
    return np.stack([x * ca - y * sa + c[0], x * sa + y * ca + c[1]], 1).astype(F)


def af_len(pts):
    p = np.asarray(pts, F)
    return float(np.hypot(*np.diff(p, axis=0).T).sum())


# ------------------------------------------------------------------ the strip shapes
def af_tight(c, R, a0=0.0, ccw=1, t=AF_T):
    """A tight coil: the strip rolled with every turn on the one before, from a pin-hole centre out to R."""
    r0 = 0.55 * t
    sp = 1.22 * t                                  # a hair over the paper: the seams between the turns stay visible
    n = max(0.6, (R - r0) / sp)
    th_end = 2 * np.pi * n
    b = sp / (2 * np.pi)
    L = r0 * th_end + 0.5 * b * th_end ** 2
    s = np.linspace(0, L, max(24, int(L / 0.6)))
    th = (np.sqrt(r0 * r0 + 2 * b * s) - r0) / b
    r = r0 + b * th
    a = a0 + ccw * th
    return np.stack([c[0] + r * np.cos(a), c[1] + r * np.sin(a)], 1).astype(F)


def af_outline(shape, tip=1.0, bulge=0.10, n=360):
    """Closed outline of a pinched coil in its own frame: the round part has radius 1 round the origin, the tip
    (or tips) along the x axis. 'circle', 'tear' (one tip at +x), 'eye' (tips at +x and -x)."""
    if shape == 'circle':
        a = np.linspace(0, 2 * np.pi, n, endpoint=False)
        return np.stack([np.cos(a), np.sin(a)], 1)
    Lt = 1.0 + tip
    al = np.arccos(1.0 / Lt)
    pts = []
    if shape == 'tear':
        arc = np.linspace(al, 2 * np.pi - al, n)
        pts.append(np.stack([np.cos(arc), np.sin(arc)], 1))
        # side from the round part's lower tangent point to the tip, bowed out a little
        p0 = np.array([np.cos(al), -np.sin(al)])
        p1 = np.array([Lt, 0.0])
        mid = (p0 + p1) / 2 + np.array([0.0, -1.0]) * bulge * np.linalg.norm(p1 - p0)
        t = np.linspace(0, 1, n // 3)[:, None]
        pts.append((1 - t) ** 2 * p0 + 2 * (1 - t) * t * mid + t * t * p1)
        p0b = np.array([np.cos(al), np.sin(al)])
        midb = (p0b + p1) / 2 + np.array([0.0, 1.0]) * bulge * np.linalg.norm(p1 - p0b)
        pts.append(((1 - t) ** 2 * p1 + 2 * (1 - t) * t * midb + t * t * p0b)[1:])
        return np.vstack(pts)
    # 'eye': the round part pulled out to two points
    arc1 = np.linspace(al, np.pi - al, n // 2)
    arc2 = np.linspace(np.pi + al, 2 * np.pi - al, n // 2)
    t = np.linspace(0, 1, n // 4)[:, None]

    def side(p0, p1, sgn):
        mid = (p0 + p1) / 2 + np.array([0.0, sgn]) * bulge * np.linalg.norm(p1 - p0)
        return (1 - t) ** 2 * p0 + 2 * (1 - t) * t * mid + t * t * p1
    pR, pL = np.array([Lt, 0.0]), np.array([-Lt, 0.0])
    pts = [side(pR, np.array([np.cos(al), np.sin(al)]), 1.0),
           np.stack([np.cos(arc1), np.sin(arc1)], 1),
           side(np.array([np.cos(np.pi - al), np.sin(np.pi - al)]), pL, 1.0),
           side(pL, np.array([np.cos(np.pi + al), np.sin(np.pi + al)]), -1.0),
           np.stack([np.cos(arc2), np.sin(arc2)], 1),
           side(np.array([np.cos(2 * np.pi - al), np.sin(2 * np.pi - al)]), pR, -1.0)]
    return np.vstack(pts)


def af_raycast(poly, k, phis):
    """Distance from point k to a closed polygon along each direction phi (the polygon must be star-shaped about k)."""
    P = np.asarray(poly, np.float64)
    Q = np.roll(P, -1, 0)
    d = np.stack([np.cos(phis), np.sin(phis)], 1).astype(np.float64)
    e = Q - P                                       # edges
    w = P - np.asarray(k, np.float64)
    # k + r d = P + u e  ->  r d - u e = w
    den = d[:, None, 0] * (-e[None, :, 1]) - d[:, None, 1] * (-e[None, :, 0])
    den = np.where(np.abs(den) < 1e-12, 1e-12, den)
    r = (w[None, :, 0] * (-e[None, :, 1]) - w[None, :, 1] * (-e[None, :, 0])) / den
    u = (d[:, None, 0] * w[None, :, 1] - d[:, None, 1] * w[None, :, 0]) / den
    ok = (u >= -1e-9) & (u <= 1 + 1e-9) & (r > 0)
    r = np.where(ok, r, np.inf)
    return r.min(1)


def af_bend_map(x, y, xb, kap, p, Lb, sgn=1):
    """Bend everything beyond x = xb round to one side, more and more toward the end (a curled tip)."""
    xs = np.linspace(0, Lb * 1.6, 600)
    kk = kap * (xs / Lb) ** p
    th = np.concatenate([[0.0], np.cumsum((kk[1:] + kk[:-1]) / 2 * np.diff(xs))])
    cx = np.concatenate([[0.0], np.cumsum(np.cos((th[1:] + th[:-1]) / 2) * np.diff(xs))])
    cy = np.concatenate([[0.0], np.cumsum(np.sin((th[1:] + th[:-1]) / 2) * np.diff(xs))])
    xp = np.clip(x - xb, 0, None)
    T = np.interp(xp, xs, th) * sgn
    PX = np.interp(xp, xs, cx) + xb
    PY = np.interp(xp, xs, cy) * sgn
    nx, ny = -np.sin(T), np.cos(T)
    bx = np.where(x > xb, PX + y * nx, x)
    by = np.where(x > xb, PY + y * ny, y)
    return bx, by


def af_coil(c, R, shape='circle', ang=0.0, turns=7, tip=1.0, pinch=5.0, bulge=0.10, kx=0.0, hole=0.12, gam=1.35,
            bend=0.0, bend_at=0.35, bend_p=1.2, ccw=1, jit=0.25, seed=0, t=AF_T, tail=0.35):
    """A loose coil (rolled, let go, then pinched into shape). The centre eye sits at (kx, 0) of the shape's own
    frame; turns open out from it to the outline, pulled together where the coil was pinched; the strip end is
    glued on the outside. Returns card points."""
    r_ = rng(seed)
    poly = af_outline(shape, tip, bulge)
    m = 720
    phis = np.linspace(0, 2 * np.pi, m, endpoint=False)
    rr = af_raycast(poly, (kx, 0.0), phis)
    if shape == 'circle':
        w = np.zeros(m)
    elif shape == 'tear':
        w = np.clip(np.cos(phis), 0, 1) ** pinch
    else:
        w = np.abs(np.cos(phis)) ** pinch
    n_tot = turns
    th_end = 2 * np.pi * n_tot
    # arc-length-ish sampling: denser angular steps toward the outside
    k = max(200, int(n_tot * 2 * np.pi * R * 0.75 / 0.9))
    u = np.linspace(0, 1, k) ** 0.62
    th = th_end * u
    s0 = hole
    s = s0 + (1 - s0) * u ** gam
    if jit:
        sp = (1 - s0) / n_tot
        nz = np.interp(th, np.linspace(0, th_end, 40), r_.normal(0, 1, 40))
        s = s + jit * sp * 0.35 * nz * np.sin(np.pi * np.clip(u, 0, 1))
    phi = (th * ccw) % (2 * np.pi)
    rp = np.interp(phi, phis, rr, period=2 * np.pi)
    wp = np.interp(phi, phis, w, period=2 * np.pi)
    # the shape grows from a round eye into the outline, and the pinch pulls every turn but the inner ones to the tip
    msh = np.clip((s - s0) / (1 - s0), 0, 1) ** 0.8
    rs = (1 - msh) * 1.0 + msh * rp
    rho = s * rs
    g = np.clip((s - s0) / (1 - s0), 0, 1) ** 0.6
    rho = rho + (rp - rho) * wp * g
    # the last turn: the outline itself, then the end lapped and glued a paper's width outside it
    th2 = np.linspace(0, 2 * np.pi * (1 + tail / (2 * np.pi)), max(60, int(2 * np.pi * R * 1.2 / 0.9)))
    phi2 = (th_end + th2) * ccw % (2 * np.pi)
    rp2 = np.interp(phi2, phis, rr, period=2 * np.pi)
    rho2 = rp2 + (t / R) * np.clip(th2 / (2 * np.pi), 0, 1) * 1.05
    phi_all = np.concatenate([phi, phi2[1:]])
    rho_all = np.concatenate([rho, rho2[1:]])
    x = kx + rho_all * np.cos(phi_all)
    y = rho_all * np.sin(phi_all)
    if bend:
        Lt = 1 + tip
        x, y = af_bend_map(x, y, bend_at, bend, bend_p, Lt - bend_at, 1 if bend > 0 else -1)
    pts = np.stack([x, y], 1) * R
    return af_rot(pts, ang, c)


def af_scroll(p0, a0, L, kmax=0.40, k0=0.0, p=2.4, ccw=1, step=0.7):
    """An open scroll: a free end of strip rolled in on itself, the curl tightening toward the end (an Euler spiral)."""
    n = max(8, int(L / step))
    s = np.linspace(0, L, n)
    kap = k0 + (kmax - k0) * (s / L) ** p
    th = a0 + ccw * np.concatenate([[0.0], np.cumsum((kap[1:] + kap[:-1]) / 2 * np.diff(s))])
    mid = (th[1:] + th[:-1]) / 2
    x = p0[0] + np.concatenate([[0.0], np.cumsum(np.cos(mid) * np.diff(s))])
    y = p0[1] + np.concatenate([[0.0], np.cumsum(np.sin(mid) * np.diff(s))])
    return np.stack([x, y], 1).astype(F)


# ------------------------------------------------------------------ the bench: rasterise and light a part of the card
class Bench:
    def __init__(self, box, S=2):
        x0, y0, x1, y1 = box
        self.S = S
        self.x0, self.y0 = float(x0), float(y0)
        self.w = int(round((x1 - x0) * S))
        self.h = int(round((y1 - y0) * S))
        self.foot = np.zeros((self.h, self.w), np.uint8)
        self.core = np.zeros((self.h, self.w), np.uint8)
        self.alb = np.zeros((self.h, self.w, 3), F)
        self.gild = np.zeros((self.h, self.w), F)
        self.has = np.zeros((self.h, self.w), np.uint8)

    def q(self, pts):
        p = np.asarray(pts, F).reshape(-1, 2)
        return np.round((p - np.array([self.x0, self.y0], F)) * self.S * 16).astype(np.int32)

    def strip(self, pts, col, gild=False, t=1.0):
        q = self.q(pts)
        T = max(1, int(round(AF_T * t * self.S - 1.2)))      # cv2's antialiased lines come out ~1.2 px wider
        cv2.polylines(self.foot, [q], False, 255, T, cv2.LINE_AA, 4)
        cv2.polylines(self.core, [q], False, 255, max(1, T - 2), cv2.LINE_AA, 4)
        c = tuple(float(v) for v in (C(col) if isinstance(col, str) else col))
        # colour and gilding (float buffers take no antialiasing: their fringe is filled in at render time)
        cv2.polylines(self.alb, [q], False, c, T, cv2.LINE_8, 4)
        cv2.polylines(self.gild, [q], False, 1.0 if gild else 0.0, T, cv2.LINE_8, 4)
        cv2.polylines(self.has, [q], False, 255, T, cv2.LINE_8, 4)

    def strips(self, items):
        for it in items:
            self.strip(*it[:2], **(it[2] if len(it) > 2 else {}))

    def _shift(self, a, dx, dy):
        M_ = np.float32([[1, 0, dx], [0, 1, dy]])
        return cv2.warpAffine(a, M_, (self.w, self.h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)

    def render(self, paper, seed=1):
        S = self.S
        a = self.foot.astype(F) / 255
        core = self.core.astype(F) / 255
        # fill the colour into the antialiased fringe of the footprint from the nearest drawn pixels
        alb, gd, has = self.alb, self.gild, self.has
        for _ in range(3):
            miss = (has == 0) & (self.foot > 0)
            if not miss.any():
                break
            wsum = cv2.blur((has > 0).astype(F), (3, 3))
            fill = cv2.blur(alb, (3, 3)) / np.maximum(wsum, 1e-6)[..., None]
            gfill = cv2.blur(gd, (3, 3)) / np.maximum(wsum, 1e-6)
            ok = miss & (wsum > 0)
            alb = np.where(ok[..., None], fill, alb)
            gd = np.where(ok, gfill, gd)
            has = np.where(ok, 255, has).astype(np.uint8)
        # the walls' normals: the main direction across them (structure tensor), turned to face the camera
        gx = cv2.Sobel(a, cv2.CV_32F, 1, 0, ksize=3)
        gy = cv2.Sobel(a, cv2.CV_32F, 0, 1, ksize=3)
        jxx, jxy, jyy = blur(gx * gx, 0.9 * S), blur(gx * gy, 0.9 * S), blur(gy * gy, 0.9 * S)
        beta = 0.5 * np.arctan2(2 * jxy, jxx - jyy)
        del gx, gy, jxx, jxy, jyy
        nx, ny = np.cos(beta), np.sin(beta)
        flip = (nx * AF_CAM[0] + ny * AF_CAM[1]) < 0
        nx = np.where(flip, -nx, nx)
        ny = np.where(flip, -ny, ny)
        direct = np.clip(nx * AF_L[0] + ny * AF_L[1], 0, 1) / np.hypot(AF_L[0], AF_L[1])
        hv = af_unit(np.array(AF_L, F) + af_unit((0.0, 0.35, 1.0)))
        hxy = hv[:2] / np.linalg.norm(hv[:2])
        glint = np.abs(nx * hxy[0] + ny * hxy[1])
        del nx, ny, beta, flip
        # the paper: shade at the foot of the walls and in the channels, and the walls' shadows down to the right
        o1, o2, o3 = blur(a, 1.0 * S), blur(a, 3.5 * S), blur(a, 11 * S)
        ao = np.clip(1 - 0.30 * o1 - 0.34 * o2 - 0.20 * o3, 0.42, 1)
        lxy = np.array(AF_L[:2], F)
        lxy_n = lxy / np.linalg.norm(lxy)
        Ls = AF_H * np.linalg.norm(lxy) / AF_L[2] * S
        # (worked at half size: the shadow is soft, and many small steps leave no stripes)
        hw, hh_ = max(8, self.w // 2), max(8, self.h // 2)
        ah = cv2.resize(a, (hw, hh_), interpolation=cv2.INTER_AREA)
        shh = np.zeros_like(ah)
        n_st = 28
        for i in range(1, n_st + 1):
            d = Ls * 0.5 * i / n_st
            M_ = np.float32([[1, 0, -lxy_n[0] * d], [0, 1, -lxy_n[1] * d]])
            stp = cv2.warpAffine(ah, M_, (hw, hh_), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
            stp = blur(stp, 0.25 + 1.6 * i / n_st)
            shh = np.maximum(shh, stp * (1 - 0.72 * (i / n_st) ** 0.8))
        shh = 0.7 * blur(shh, 0.6) + 0.3 * blur(shh, 2.5)
        sh = cv2.resize(shh, (self.w, self.h), interpolation=cv2.INTER_LINEAR)
        del ah, shh
        # light bounced off the coloured walls tints the paper down in the channels
        bl = blur(alb * a[..., None], 2.5 * S) / np.maximum(blur(a, 2.5 * S), 1e-4)[..., None]
        kb = np.clip(o2 * 1.6, 0, 1) * 0.55
        tint = (1 - kb)[..., None] + kb[..., None] * np.clip(0.35 + 0.85 * bl, 0, 1.2)
        shade = (ao * (1 - 0.24 * sh))[..., None]
        img = paper * shade * (tint * (1 - shade) + shade)
        del sh, bl, tint, shade
        # the walls, slice by slice from the paper up
        NL = 7
        tx, ty = AF_TILT * AF_H * S
        sat = 0.30
        for j in range(NL):
            z = (j + 0.5) / NL
            lit = 0.70 + 0.30 * direct + 0.04 * z - 0.24 * (1 - z) ** 2 * np.clip(o2 * 1.3, 0, 1)
            lit = np.clip(lit, 0.15, 1.2)
            col = alb * lit[..., None]
            col = col * (1 - (1 - alb) * (np.clip(1 - lit, 0, 1) * sat)[..., None])
            img = img * (1 - self._shift(a, tx * z, ty * z))[..., None] + self._shift(col * a[..., None], tx * z, ty * z)
        # the top edges
        prof = np.clip(blur(core, 0.5 * S) * 1.4, 0, 1)
        top = alb * (0.96 + 0.14 * prof)[..., None] + (0.07 + 0.08 * prof)[..., None] * (1 - alb)
        if gd.any():
            # a gilded edge: a thin rounded foil, brightest where it runs across the light
            g = rng(seed)
            spark = blur((g.random(a.shape) > 0.9975).astype(F), 0.7 * S)
            tt = np.clip(0.40 + 0.42 * glint ** 2 + 0.20 * prof + 0.8 * spark * prof, 0, 1)
            gold = ramp(tt, GOLD)
            top = comp(top, gold, gd)
        img = img * (1 - self._shift(a, tx, ty))[..., None] + self._shift(top * a[..., None], tx, ty)
        return np.clip(img, 0, 1)


# ------------------------------------------------------------------ the paper
def af_paper(seed, S, base='F5ECDA'):
    """Thick cotton paper: a soft tooth lit from the upper left, cotton fibres, a broad fall of light."""
    hh, ww = H * S, W * S
    tooth = fbm(hh, ww, 520, 2, seed) + 0.45 * fbm(hh, ww, 150, 2, seed + 1)
    n = normals(blur(tooth, 0.8 * S), 0.8 * S)
    lam = (n * AF_L).sum(2)
    del n
    lam = lam - float(lam.mean())
    x, y = grid(hh, ww)
    u, v = x / ww, y / hh
    del x, y
    fall = 1.03 - 0.055 * (0.62 * v + 0.38 * u) ** 1.2
    del u, v
    mott = fbm(hh, ww, 5, 4, seed + 2) - 0.5
    lum = fall * (1 + 0.021 * lam) * (1 + 0.020 * mott)
    img = (np.zeros((hh, ww, 3), F) + C(base)) * lum[..., None]
    del lum, lam, mott, tooth
    fib = np.zeros((hh, ww), F)
    r = rng(seed + 3)
    for _ in range(int(hh * ww / (1400 * S))):
        x0, y0 = r.random() * ww, r.random() * hh
        a = r.random() * np.pi
        L = (5 + r.random() * 14) * S
        bend = r.normal(0, 0.25)
        pts = np.array([(x0 + L * t * np.cos(a + bend * t), y0 + L * t * np.sin(a + bend * t)) for t in np.linspace(0, 1, 5)])
        cv2.polylines(fib, [np.round(pts * 16).astype(np.int32)], False, float(r.choice([-1.0, 1.0]) * (0.4 + 0.6 * r.random())), 1, cv2.LINE_AA, 4)
    img = img * (1 + blur(fib, 0.45 * S) * 0.035)[..., None]
    return np.clip(img, 0, 1)


# ------------------------------------------------------------------ motifs (each returns a list of strips)
TER, ORA, GRN, GRL, MUS, ROS, MAR = '#A8472A', '#BC6131', '#2C5537', '#5A8050', '#C99528', '#C8877F', '#691B28'


def af_split(pts, cuts, cols, gild=()):
    """One strip joined from pieces of different colours: cut a path at fractions of its length."""
    p = np.asarray(pts, F)
    seg = np.hypot(*np.diff(p, axis=0).T)
    cum = np.concatenate([[0.0], np.cumsum(seg)]) / max(seg.sum(), 1e-6)
    edges = [0.0] + list(cuts) + [1.0]
    out = []
    for i, col in enumerate(cols):
        sel = np.where((cum >= edges[i] - 1e-6) & (cum <= edges[i + 1] + 1e-6))[0]
        if len(sel) > 1:
            out.append((p[sel[0]:sel[-1] + 1], col, dict(gild=(i in gild))))
    return out


def af_bullseye(c, R, bands, a0=0.0, ccw=1):
    """A tight coil of strips of different colours joined end to end: bands = [(outer radius, colour, gilded)]."""
    pts = af_tight(c, R, a0, ccw)
    r = np.hypot(pts[:, 0] - c[0], pts[:, 1] - c[1])
    out, lo = [], 0.0
    for hi, col, g in bands:
        idx = np.where((r >= lo - 0.8) & (r <= hi + 0.8))[0]
        if len(idx) > 1:
            out.append((pts[idx[0]:idx[-1] + 1], col, dict(gild=g)))
        lo = hi
    return out


def af_along(path, s):
    """Point and unit tangent at arc length s along a polyline."""
    p = np.asarray(path, F)
    seg = np.hypot(*np.diff(p, axis=0).T)
    cum = np.concatenate([[0.0], np.cumsum(seg)])
    s = float(np.clip(s, 0, cum[-1]))
    i = int(np.clip(np.searchsorted(cum, s) - 1, 0, len(seg) - 1))
    f = (s - cum[i]) / max(seg[i], 1e-6)
    pt = p[i] + (p[i + 1] - p[i]) * f
    tg = p[min(i + 1, len(p) - 1)] - p[i]
    tg = tg / (np.linalg.norm(tg) + 1e-9)
    return pt, tg


def af_flower(c, r_core, n, R, tip, pet_cols, core_bands, rot=0.0, gap=1.2, between=None, ring=None, seed=0,
              turns=4.5, kx=-0.12, pinch=5.0):
    """A henna flower: a bullseye centre, teardrop petals with their points to it, things set between the petals,
    and a ring of tight-coil dots round it all."""
    out = af_bullseye(c, r_core, core_bands, a0=rot)
    D = r_core + gap + (1 + tip) * R
    for i in range(n):
        th = rot + 2 * np.pi * i / n
        pc = (c[0] + D * np.cos(th), c[1] + D * np.sin(th))
        col = pet_cols[i % len(pet_cols)]
        out.append((af_coil(pc, R, 'tear', ang=th + np.pi, turns=turns, tip=tip, kx=kx, pinch=pinch, seed=seed + i), col))
    if between:
        kind, rr, dist, col = between[:4]
        for i in range(n):
            th = rot + 2 * np.pi * (i + 0.5) / n
            pc = (c[0] + dist * np.cos(th), c[1] + dist * np.sin(th))
            if kind == 'eye':
                out.append((af_coil(pc, rr, 'eye', ang=th, turns=3.5, tip=1.5, seed=seed + 40 + i), col))
            elif kind == 'tear':
                out.append((af_coil(pc, rr, 'tear', ang=th + np.pi, turns=3.5, tip=1.1, kx=-0.1, seed=seed + 40 + i), col))
            else:
                out.append((af_tight(pc, rr, a0=th), col, dict(gild=len(between) > 4 and between[4])))
    if ring:
        rr, dist, col, m = ring[:4]
        for i in range(m):
            th = rot + 2 * np.pi * (i + 0.5) / m
            out.append((af_tight((c[0] + dist * np.cos(th), c[1] + dist * np.sin(th)), rr, a0=th), col))
    return out


def af_paisley(c, rho, ang, mirror=1, tip=2.0, bend=2.0, cols=None, seed=0, dot_span=(0.0, 1.0), ring=11, necks=None):
    """A boteh (the paisley, «كشمير»): a gilded outline bent over at its point, an inner outline, a coiled eye in its
    round body, teardrops up its neck, tight-coil dots outside, and the outline's end rolled into a scroll."""
    cols = cols or dict(line=MAR, inner=MUS, eye=(MAR, TER), neck=(ROS, GRN, TER), dots=MAR)
    Lt = 1.0 + tip
    strips = []                                   # (local pts, colour, opts), local units: bulb radius 1, tip on +x
    outl = af_outline('tear', tip, 0.16, n=420)
    i0 = int(np.argmax(outl[:, 0]))
    outl = np.vstack([outl[i0:], outl[:i0 + 1]])
    strips.append((outl, cols['line'], dict(gild=True)))
    area = 0.5 * np.sum(outl[:-1, 0] * outl[1:, 1] - outl[1:, 0] * outl[:-1, 1])
    inw = -1.0 if area > 0 else 1.0
    inner = af_offset(af_resample(outl, 0.01), inw * 0.13, closed=True)
    keep = inner[:, 0] < Lt - 0.75
    idx = np.where(keep)[0]
    # the longest run of kept points (the inner outline stops short of the point on both sides)
    runs = np.split(idx, np.where(np.diff(idx) != 1)[0] + 1)
    run = max(runs, key=len)
    strips.append((inner[run], cols['inner'], {}))
    ek = (-0.08, 0.0)
    tl = AF_T / rho                               # the paper's thickness in these units
    eye = af_coil(ek, 0.60, 'circle', turns=5.5, hole=0.10, gam=1.25, seed=seed + 1, t=tl)
    for p_, col, op in af_split(eye, [0.32], cols['eye']):
        strips.append((p_, col, op))
    # a ring of tiny tight coils round the eye
    for k in range(ring):
        th = 2 * np.pi * (k + 0.5) / ring
        strips.append((af_tight((ek[0] + 0.735 * np.cos(th), ek[1] + 0.735 * np.sin(th)), 0.058, a0=th, t=tl), cols['inner'], {}))
    necks = necks or [(1.30, 0.32, 0.9), (2.00, 0.19, 0.9)]
    for k, (xc, rr, tp) in enumerate(necks):
        strips.append((af_coil((xc, 0.0), rr, 'tear', ang=0.0, turns=3.2 if rr > 0.2 else 2.4, tip=tp, kx=-0.08, seed=seed + 5 + k, t=tl),
                       cols['neck'][k % len(cols['neck'])], {}))
    strips.append((af_tight((2.42, 0.0), 0.085, t=tl), cols['neck'][2], {}))
    # dots outside the outline, round the body and up the outer side
    dots = af_offset(af_resample(outl, 0.01), -inw * 0.24, closed=True)
    seg = np.hypot(*np.diff(dots, axis=0).T)
    cum = np.concatenate([[0.0], np.cumsum(seg)])
    pos = np.arange(0.18, cum[-1], 0.36)
    dot_pts = []
    for s_ in pos:
        if not dot_span[0] <= s_ / cum[-1] <= dot_span[1]:
            continue
        i = int(np.searchsorted(cum, s_))
        q = dots[min(i, len(dots) - 1)]
        if q[0] < Lt - 0.95:
            dot_pts.append(q)
    # now bend the point over, mirror, scale, turn and place everything
    bend_at = 0.55
    sgn = 1 if bend > 0 else -1

    def place(p):
        p = np.asarray(p, F)
        x, y = af_bend_map(p[:, 0], p[:, 1], bend_at, abs(bend), 1.3, Lt - bend_at, sgn)
        q = np.stack([x, y * mirror], 1) * rho
        return af_rot(q, ang, c)
    out = [(place(p_), col, op) for p_, col, op in strips]
    for k, q in enumerate(dot_pts):
        qq = place(np.array([q]))[0]
        out.append((af_tight(qq, 0.075 * rho * (0.85 + 0.3 * ((k * 7919) % 5) / 5)), cols['dots'], {}))
    # the outline strip's end runs on past the point and rolls up
    tipq = place(np.array([[Lt, 0.0], [Lt - 0.04, 0.0]]))
    d = tipq[0] - tipq[1]
    a0 = np.arctan2(d[1], d[0])
    turn = sgn * mirror
    out.append((af_scroll(tipq[0], a0, 0.95 * rho, kmax=5.2 / rho, k0=abs(bend) * 0.9 / rho, p=1.5, ccw=turn), cols['line'], dict(gild=True)))
    return out


def af_vine(ctrl, cols=(GRN, GRL), leaves=(), tendrils=(), curl=None, seed=0, gild=False):
    """A stem of two strips glued face to face, with marquise leaves, open-curl tendrils, and a curled end.
    leaves: (fraction along, side, size, colour, angle); tendrils: (fraction, side, length, kmax);
    curl: (length, kmax, turn)."""
    path = af_resample(af_cr(ctrl, 16), 0.7)
    L = af_len(path)
    out = [(af_offset(path, 0.85), cols[0], dict(gild=gild)), (af_offset(path, -0.85), cols[1], {})]
    for k, (f, side, size, col, da) in enumerate(leaves):
        pt, tg = af_along(path, f * L)
        a = np.arctan2(tg[1], tg[0]) + side * da
        lc = pt + (size * 2.45 + 1.5) * np.array([np.cos(a), np.sin(a)])
        out.append((af_coil(lc, size, 'eye', ang=a, turns=3.5 + size / 8, tip=1.55, bend=0.35 * side, bend_at=-0.6, seed=seed + k), col))
    for k, (f, side, Lt, km) in enumerate(tendrils):
        pt, tg = af_along(path, f * L)
        a = np.arctan2(tg[1], tg[0]) + side * 0.55
        out.append((af_scroll(pt, a, Lt, kmax=km, k0=0.004, p=1.6, ccw=side), cols[1], {}))
    if curl:
        Lc, km, turn = curl
        pt, tg = af_along(path, L)
        a = np.arctan2(tg[1], tg[0])
        cc = af_scroll(pt, a, Lc, kmax=km, k0=0.01, p=1.5, ccw=turn)
        out.append((af_offset(cc, 0.85), cols[0], dict(gild=gild)))
        out.append((af_offset(cc, -0.85), cols[1], {}))
    return out, path


# ------------------------------------------------------------------ the design
def af_rosette(c, seed, sc=1.0):
    """The big henna flower: a gilded centre, a ring of small rose teardrops, a ring of henna teardrops set between
    them, green marquise sepals, and a ring of dots."""
    out = af_bullseye(c, 16 * sc, [(6.5 * sc, MUS, True), (11.5 * sc, MAR, False), (16 * sc, TER, False)])
    n = 8
    rot = -np.pi / 2
    # inner petals
    R1, t1 = 8.0 * sc, 1.05
    D1 = 17.5 * sc + (1 + t1) * R1
    for i in range(n):
        th = rot + 2 * np.pi * i / n
        out.append((af_coil((c[0] + D1 * np.cos(th), c[1] + D1 * np.sin(th)), R1, 'tear', ang=th + np.pi, turns=3.0,
                            tip=t1, kx=-0.1, seed=seed + i), ROS))
    # outer petals, between the inner ones, their points tucked in
    R2, t2 = 15.0 * sc, 1.0
    D2 = 31.0 * sc + (1 + t2) * R2
    for i in range(n):
        th = rot + 2 * np.pi * (i + 0.5) / n
        out.append((af_coil((c[0] + D2 * np.cos(th), c[1] + D2 * np.sin(th)), R2, 'tear', ang=th + np.pi, turns=4.6,
                            tip=t2, kx=-0.12, seed=seed + 10 + i), TER if i % 2 == 0 else ORA))
    # sepals in line with the inner petals
    for i in range(n):
        th = rot + 2 * np.pi * i / n
        d = 63.0 * sc
        out.append((af_coil((c[0] + d * np.cos(th), c[1] + d * np.sin(th)), 6.2 * sc, 'eye', ang=th, turns=3.2, tip=1.55,
                            seed=seed + 20 + i), GRN))
    # dots
    for i in range(2 * n):
        th = rot + 2 * np.pi * (i + 0.5) / (2 * n)
        d = 90.0 * sc
        big = i % 2 == 0
        out.append((af_tight((c[0] + d * np.cos(th), c[1] + d * np.sin(th)), (4.8 if big else 3.6) * sc, a0=th),
                    MAR if big else MUS, dict(gild=not big)))
    return out


def af_blossom(c, r, rot, seed, cols=(ROS, MUS)):
    """A little five-petal blossom: teardrops round a gilded tight coil."""
    out = [(af_tight(c, r * 0.42, a0=rot), cols[1], dict(gild=True))]
    Rp = r * 0.36
    D = r * 0.46 + 2.0 * Rp
    for i in range(5):
        th = rot + 2 * np.pi * i / 5
        out.append((af_coil((c[0] + D * np.cos(th), c[1] + D * np.sin(th)), Rp, 'tear', ang=th + np.pi, turns=2.6, tip=1.0,
                            kx=-0.1, seed=seed + i), cols[0]))
    return out


def af_top(seed, k=1.26, kx=1.12, cy=226.0):
    """The crown across the top: the rosette between two paisleys, vines sweeping out under them and rising into
    curls at the sides, blossoms on the vines, a pendant of dots under the rosette. Laid out round (450, cy): sizes
    and heights at k, but spread across only at kx (the phone shows x 80..820)."""
    cx = 450.0
    P_ = lambda x, y: (cx + (x - 450.0) * kx, cy + (y - 214.0) * k)
    out = af_rosette(P_(450, 214), seed, sc=k)
    out += af_paisley(P_(296, 298), 50 * k, np.deg2rad(-124), mirror=1, bend=-2.1, seed=seed + 21, dot_span=(0.05, 0.64))
    out += af_paisley(P_(604, 298), 50 * k, np.deg2rad(-56), mirror=-1, bend=-2.1, seed=seed + 22, dot_span=(0.05, 0.64))
    for m in (1, -1):
        X = lambda x, y: P_(cx + m * (x - cx), y)
        ctrl = [X(414, 318), X(366, 356), X(296, 382), X(226, 378), X(178, 356), X(156, 322)]
        lv = [(0.15, -m, 8.0 * k, GRL, 0.85), (0.29, m, 7.0 * k, GRN, 0.95), (0.46, -m, 8.5 * k, GRN, 0.8), (0.62, m, 6.5 * k, GRL, 0.95),
              (0.78, -m, 7.0 * k, GRN, 0.85), (0.92, m, 5.5 * k, GRL, 1.0)]
        st, path = af_vine(ctrl, leaves=lv, tendrils=[(0.36, m, 54 * k, 0.21 / k), (0.70, -m, 46 * k, 0.24 / k)],
                           curl=(112 * k, 0.15 / k, m), seed=seed + 40 + m)
        out += st
        L = af_len(path)
        pt, tg = af_along(path, 0.53 * L)
        nrm = np.array([tg[1], -tg[0]]) * m
        out += af_blossom(pt + nrm * 29 * k, 22 * k, 0.3 * m, seed + 60 + m)
    # pendant under the rosette: a falling row of tight coils and a teardrop
    for j_, (yy, rr, col) in enumerate(((322, 5.4, MUS), (340, 4.5, MAR), (355, 3.7, TER), (367, 3.0, MAR))):
        out.append((af_tight(P_(450, yy), rr * k, a0=j_), col, dict(gild=(j_ == 0))))
    out.append((af_coil(P_(450, 385), 6.0 * k, 'tear', ang=-np.pi / 2, turns=2.8, tip=1.0, kx=-0.1, seed=seed + 9), ROS))
    return out


def af_bottom(seed, cy=1398.0, k=1.14):
    """The echo at the foot: a small henna flower between two little paisleys lying outward, short vines, dots."""
    cx = 450.0
    out = af_flower((cx, cy), 12.5 * k, 8, 10.0 * k, 1.1, (TER, ORA), [(5.2 * k, MUS, True), (9.0 * k, MAR, False), (12.5 * k, TER, False)],
                    rot=-np.pi / 2, between=('eye', 4.3 * k, 45 * k, GRN), ring=(3.3 * k, 60 * k, MAR, 16), seed=seed)
    for m in (1, -1):
        X = lambda x, y: (cx + m * (x - cx) * k, cy + (y - cy) * k)
        # a small paisley lying outward, its point curling up
        out += af_paisley(X(338, cy + 6), 30 * k, 0.0 if m == -1 else np.pi, mirror=1 if m == -1 else -1, bend=-1.9, seed=seed + 30 + m,
                          dot_span=(0.03, 0.66), ring=9, necks=[(1.30, 0.32, 0.9), (2.0, 0.19, 0.9)])
        ctrl = [X(330, cy + 44), X(272, cy + 56), X(214, cy + 44), X(178, cy + 12), X(178, cy - 30)]
        lv = [(0.20, -m, 6.5 * k, GRL, 0.85), (0.42, m, 6.0 * k, GRN, 0.95), (0.62, -m, 6.0 * k, GRN, 0.85)]
        st, path = af_vine(ctrl, leaves=lv, tendrils=[(0.50, m, 40 * k, 0.26 / k)], curl=(70 * k, 0.20 / k, m), seed=seed + 40 + m)
        out += st
    return out


def af_build(box, strips, paper, S, seed):
    b = Bench(box, S)
    b.strips(strips)
    y0, y1 = int(round(box[1] * S)), int(round(box[3] * S))
    x0, x1 = int(round(box[0] * S)), int(round(box[2] * S))
    paper[y0:y1, x0:x1] = b.render(paper[y0:y1, x0:x1], seed)
    return paper


def d_quill(seed=171, S=2):
    img = af_paper(seed, S)
    img = af_build((0, 0, 900, 600), af_top(seed + 1), img, S, seed + 2)
    img = af_build((0, 1220, 900, 1570), af_bottom(seed + 3), img, S, seed + 4)
    out = cv2.resize(np.clip(img, 0, 1), (W, H), interpolation=cv2.INTER_AREA) if S != 1 else img
    return finish(out, 0.10, 0.008, seed + 5)
