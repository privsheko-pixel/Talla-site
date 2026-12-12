"""Invitation backgrounds, part P: an Emirati bride's gold laid in its open case (katb, henna night),
an Egyptian royal cartouche set in a sandstone temple wall (graduation, birthday), and dried date-palm fronds,
pampas and date strands around a terracotta arch (Saudi; engagement, newborn)."""
import numpy as np
import cv2
from kit import *  # noqa: F401,F403
from kit import GOLD, warp, shadow, H, W, C, F, P, M, foil, paint, vgrad, glow, ellipse, line, bez, bez3, leaf_pts, emboss, finish, fbm, blur, grain, comp, grid, rng, hexc, normals, lambert, spec, ramp, norm01, linen, star_points, bevel
from designs_a import velvet, satin
from designs_b import leather
from designs_g import sstep, resample, path_frame
from designs_j import unit3, metal_shade
from designs_l import poly, rect, smooth_curve

LT = unit3((-0.45, -0.6, 0.66))   # soft window light from the top left
GOLD22 = [(0.0, hexc('2E1A03')), (0.2, hexc('6E430A')), (0.42, hexc('AE7618')), (0.6, hexc('DBA437')), (0.76, hexc('F3CB66')), (0.9, hexc('FDE6A0')), (1.0, hexc('FFF8E0'))]


def disc(X, Y, cx, cy, r):
    """Anti-aliased disc."""
    return np.clip(r - np.hypot(X - cx, Y - cy) + 0.5, 0, 1)


def rrect(x0, y0, x1, y1, r):
    return M(lambda d, s: d.rounded_rectangle([x0 * s, y0 * s, x1 * s - 1, y1 * s - 1], radius=r * s, fill=255))


def rring(x0, y0, x1, y1, r, w):
    return M(lambda d, s: d.rounded_rectangle([x0 * s, y0 * s, x1 * s - 1, y1 * s - 1], radius=r * s, outline=255, width=max(1, int(w * s))))


class Relief:
    """Height field (in px) and coverage for small raised metalwork, all shaded together at the end."""

    def __init__(self):
        self.h = np.zeros((H, W), F)
        self.a = np.zeros((H, W), F)

    def win(self, cx, cy, r):
        xa, ya = max(0, int(cx - r - 2)), max(0, int(cy - r - 2))
        xb, yb = min(W, int(cx + r + 3)), min(H, int(cy + r + 3))
        if xb <= xa or yb <= ya:
            return None
        yy, xx = np.mgrid[ya:yb, xa:xb].astype(F)
        return (slice(ya, yb), slice(xa, xb)), xx + 0.5, yy + 0.5

    def put(self, sl, z, al):
        self.h[sl] = np.where(al > 0.04, np.maximum(self.h[sl], z), self.h[sl])
        self.a[sl] = np.maximum(self.a[sl], al)

    def dome(self, cx, cy, r, on=0.0, k=0.85):
        w = self.win(cx, cy, r)
        if w is None:
            return
        sl, xx, yy = w
        d = np.hypot(xx - cx, yy - cy) / r
        z = on + r * k * np.sqrt(np.clip(1 - d * d, 0, 1))
        self.put(sl, z, np.clip((1 - d) * r + 0.5, 0, 1))

    def odome(self, cx, cy, rx, ry, ang, on=0.0, k=0.85):
        """Elongated dome (rx along angle ang, ry across)."""
        w = self.win(cx, cy, max(rx, ry))
        if w is None:
            return
        sl, xx, yy = w
        ca, sa = np.cos(ang), np.sin(ang)
        u = ((xx - cx) * ca + (yy - cy) * sa) / rx
        v = (-(xx - cx) * sa + (yy - cy) * ca) / ry
        d = np.sqrt(u * u + v * v)
        z = on + ry * k * np.sqrt(np.clip(1 - d * d, 0, 1))
        self.put(sl, z, np.clip((1 - d) * min(rx, ry) + 0.5, 0, 1))

    def ring(self, cx, cy, r, t, on=0.0, sx=1.0, ang=0.0):
        """Round wire ring seen from above: radius r, wire thickness t, squashed to an oval by sx along angle ang."""
        w = self.win(cx, cy, r * max(1.0, sx) + t)
        if w is None:
            return
        sl, xx, yy = w
        ca, sa = np.cos(ang), np.sin(ang)
        u = ((xx - cx) * ca + (yy - cy) * sa) / sx
        v = -(xx - cx) * sa + (yy - cy) * ca
        q = (np.hypot(u, v) - r) / (t / 2)
        z = on + (t / 2) * np.sqrt(np.clip(1 - q * q, 0, 1))
        self.put(sl, z, np.clip((1 - np.abs(q)) * t / 2 + 0.5, 0, 1))

    def raise_mask(self, m, height, width, on=0.0, profile='round'):
        hgt = bevel(m, width, profile) * height + on
        self.h = np.where(m > 0.5, np.maximum(self.h, hgt), self.h)
        self.a = np.maximum(self.a, m)

    def cut(self, m, depth):
        self.h = self.h - m * depth * (self.a > 0.5)

    def shade(self, img, pal=GOLD22, sh=(2, 4, 3, 0.5), strength=0.17, light=LT):
        N = normals(blur(self.h, 0.55), strength)
        rgb = metal_shade(N, pal, light, amb=0.16, k=0.7, env=0.2, sp=0.8, pw=36)
        if sh:
            img = shadow(img, self.a, *sh)
            img = shadow(img, self.a, sh[0] * 3, sh[1] * 3, sh[2] * 4, sh[3] * 0.35)
        return comp(img, rgb, np.clip(self.a, 0, 1))


def cabochon(img, cx, cy, r, col, sq=1.0):
    """Polished domed stone (garnet, turquoise) with a window highlight."""
    X, Y = grid(H, W)
    x0, x1, y0, y1 = int(cx - r - 3), int(cx + r + 4), int(cy - r - 3), int(cy + r + 4)
    xx, yy = X[y0:y1, x0:x1] + 0.5, Y[y0:y1, x0:x1] + 0.5
    dx, dy = (xx - cx) / (r * sq), (yy - cy) / r
    d2 = dx * dx + dy * dy
    al = np.clip((1 - np.sqrt(d2)) * r + 0.5, 0, 1)
    nz = np.sqrt(np.clip(1 - d2, 0, 1))
    N = np.dstack([dx, dy, nz])
    dif = np.clip((N * LT).sum(2), 0, 1)
    c = C(col)
    body = c[None, None, :] * (0.35 + 0.75 * dif)[..., None]
    inner = np.exp(-((dx - 0.25) ** 2 + (dy - 0.3) ** 2) / 0.25)        # light scattered inside, opposite the window
    body = body + c[None, None, :] * (inner * 0.45)[..., None]
    sp = np.clip((N * unit3((-0.35, -0.5, 1.0))).sum(2), 0, 1) ** 60
    body = np.clip(body + sp[..., None] * 1.1, 0, 1)
    rim = (1 - nz) ** 3
    body = body * (1 - 0.35 * rim)[..., None]
    reg = img[y0:y1, x0:x1]
    img[y0:y1, x0:x1] = comp(reg, body, al)
    return img


def d_murtaasha():
    X, Y = grid(H, W)
    r = rng(5101)
    # ---- the table: pale sand linen, window light from the upper left
    img = linen('#E8DAC4', 5102, 0.045)
    img = img * (0.92 + 0.12 * np.exp(-(((X + 100) / 900) ** 2 + ((Y + 200) / 1300) ** 2)))[..., None]

    BX0, BX1 = 92, 808
    LY0, LY1 = 54, 952           # lid, opened flat above the hinge
    BY0, BY1 = 974, 1560         # the base with its velvet tray
    RIM = 20
    outer = np.maximum(rrect(BX0, LY0, BX1, LY1, 16), rrect(BX0, BY0, BX1, BY1, 16))
    hinge_band = rect(BX0 + 30, LY1 - 4, BX1 - 30, BY0 + 4)
    outer = np.maximum(outer, hinge_band)
    img = shadow(img, outer, 10, 18, 16, 0.42)
    img = shadow(img, outer, 3, 5, 4, 0.35)

    # ---- the case: burgundy leather with rounded edges
    hgt = leather(5103, None) * 0.6 + bevel(outer, 9, 'round') * 6
    n = normals(blur(hgt, 0.9), 0.9)
    lit = np.clip((n * LT).sum(2), 0, 1)
    sp = spec(n, LT, 28)
    case = C('#5C1424')[None, None, :] * (0.45 + 0.75 * lit)[..., None] + sp[..., None] * 0.1
    img = comp(img, np.clip(case, 0, 1), outer)

    # ---- the lid lining: padded ivory satin
    lx0, ly0, lx1, ly1 = BX0 + RIM, LY0 + RIM, BX1 - RIM, LY1 - RIM
    lid = rrect(lx0, ly0, lx1, ly1, 8)
    dd = cv2.distanceTransform((lid > 0.5).astype(np.uint8), cv2.DIST_L2, 5).astype(F)
    puff = (1 - (1 - np.clip(dd / 60, 0, 1)) ** 2.4) * 16
    pn = normals(blur(puff, 3), 0.5)
    plit = np.clip((pn * LT).sum(2), 0, 1)
    # soft diagonal drape with a satin sheen on the crests, kept quiet where the names go
    u = X * 0.62 + Y * 0.78 + (fbm(H, W, 1.5, 3, 5104) - 0.5) * 240
    fold = 0.5 + 0.5 * np.sin(u / 160.0 + 0.7 * np.sin(u / 430.0))
    crest_ = np.clip((fold - 0.62) / 0.38, 0, 1) ** 2
    lum = 0.95 + 0.035 * (fold - 0.5) + 0.07 * crest_ + 0.012 * (fbm(H, W, 40, 2, 5110) - 0.5)
    fabric = C('#F6EEE1')[None, None, :] * lum[..., None]
    fabric = fabric * (1 + 0.14 * (plit - LT[2]))[..., None]
    et = (1 - np.clip(dd / 34, 0, 1)) ** 2
    fabric = fabric * (1 - 0.1 * et)[..., None] * (1 - et * 0.5)[..., None] + (C('#D8C2A2')[None, None, :] * (et * 0.5)[..., None]) * fabric
    glow_ = np.exp(-(((X - 330) / 420) ** 2 + ((Y - 330) / 520) ** 2))
    fabric = fabric * (1 + 0.035 * glow_)[..., None]
    img = comp(img, np.clip(fabric, 0, 1), lid)
    # the leather rim casts a soft shadow onto the lining
    edge = np.clip(blur(1 - lid, 7) - (1 - lid), 0, 1) * lid
    img = img * (1 - 0.35 * edge)[..., None]
    # gold piping where the lining meets the leather, and a stamped border and crest
    pipe = rring(lx0 - 2, ly0 - 2, lx1 + 2, ly1 + 2, 9, 3.4)
    img = foil(img, pipe, 'gold', width=2, seed=5105, sh=(1, 2, 2, 0.35))
    stamp = np.maximum(rring(lx0 + 20, ly0 + 20, lx1 - 20, ly1 - 20, 4, 1.6), rring(lx0 + 27, ly0 + 27, lx1 - 27, ly1 - 27, 3, 0.9))
    cx, cy = 450, ly0 + 54

    def crest(d, s):
        d.polygon(P(star_points(cx, cy, 15, 8, 0.72, np.pi / 8), s), outline=255, width=max(1, int(1.7 * s)))
        ellipse(d, s, cx, cy, 5, 5, fill=255)
        for k in (-1, 1):
            line(d, s, [(cx + k * 26, cy), (cx + k * 118, cy)], 1.4)
            ellipse(d, s, cx + k * 124, cy, 2.6, 2.6, fill=255)
            ellipse(d, s, cx + k * 34, cy, 2.2, 2.2, fill=255)
        for (sx, sy) in ((lx0 + 20, ly0 + 20), (lx1 - 20, ly0 + 20), (lx0 + 20, ly1 - 20), (lx1 - 20, ly1 - 20)):
            d.polygon(P([(sx, sy - 7), (sx + 7, sy), (sx, sy + 7), (sx - 7, sy)], s), fill=255)
    stamp = np.maximum(stamp, M(crest))
    img = foil(img, stamp, 'gold', width=1.5, seed=5106, sh=(0, 1, 1, 0.18))

    # ---- hinge: the backs of lid and base meet; two gold hinges
    hb = rect(BX0 + 30, LY1 - 2, BX1 - 30, BY0 + 2)
    img = img * (1 - 0.25 * hb * np.clip(1 - np.abs(Y - (LY1 + BY0) / 2) / 14, 0, 1))[..., None]
    hg = Relief()
    for hx in (238, 662):
        hm = rrect(hx - 34, LY1 - 7, hx + 34, BY0 + 7, 6)
        hg.raise_mask(hm, 5, 6)
        for k in (-1, 1):
            hg.dome(hx + k * 24, (LY1 + BY0) / 2, 3.2, on=4.5)
    img = hg.shade(img, sh=(2, 4, 3, 0.4), strength=0.2)

    # ---- the base: crimson velvet tray with an inner wall, a velvet strap and a raised pad
    tx0, ty0, tx1, ty1 = BX0 + RIM, BY0 + RIM, BX1 - RIM, BY1 - RIM
    tray = rrect(tx0, ty0, tx1, ty1, 8)
    vel = velvet(5107, '#86182E', '#D0546A')
    td = cv2.distanceTransform((tray > 0.5).astype(np.uint8), cv2.DIST_L2, 5).astype(F)
    wall = 1 - np.clip(td / 16, 0, 1)
    vel = vel * (1 - 0.5 * wall ** 1.5)[..., None]
    # the top wall faces the light less: darker band along the top and left
    vel = vel * (1 - 0.18 * np.clip(1 - (Y - ty0) / 18, 0, 1) - 0.12 * np.clip(1 - (X - tx0) / 16, 0, 1))[..., None]
    pad = rrect(146, ty0 + 66, 754, ty1 - 30, 46)
    pd = cv2.distanceTransform((pad > 0.5).astype(np.uint8), cv2.DIST_L2, 5).astype(F)
    ph = (1 - (1 - np.clip(pd / 30, 0, 1)) ** 2) * 14
    pn = normals(blur(ph, 2.5), 0.45)
    tilt = 1 - pn[..., 2]
    plit = np.clip((pn * LT).sum(2), 0, 1)
    sheen = np.clip(tilt * 3.2, 0, 1) * (0.5 + 0.8 * plit)
    raised = vel * (1 + 0.6 * (plit - LT[2]))[..., None] + (sheen * 0.22)[..., None] * C('#FF8EA0')[None, None, :]
    vel = shadow(vel, pad, 3, 7, 8, 0.38)
    vel = comp(vel, raised, pad)
    strap_m = rrect(176, ty0 + 30, 724, ty0 + 72, 10)
    st_h = (1 - (1 - np.clip(cv2.distanceTransform((strap_m > 0.5).astype(np.uint8), cv2.DIST_L2, 5).astype(F) / 10, 0, 1)) ** 2) * 8
    sn = normals(blur(st_h, 1.5), 0.5)
    slit = np.clip((sn * LT).sum(2), 0, 1)
    strap = velvet(5108, '#7A1428', '#C24860') * (0.62 + 0.7 * slit)[..., None]
    img = comp(img, np.clip(vel, 0, 1), tray)
    tedge = np.clip(blur(1 - tray, 6) - (1 - tray), 0, 1) * tray
    img = img * (1 - 0.4 * tedge)[..., None]
    pipe = rring(tx0 - 2, ty0 - 2, tx1 + 2, ty1 + 2, 9, 3.4)
    img = foil(img, pipe, 'gold', width=2, seed=5109, sh=(1, 2, 2, 0.35))

    # ---- the murta'asha: a collar of granulated plaques laid in a U, every plaque trembling with a gold leaf
    jw = Relief()
    cxn, cyn, rx, ry = 450, ty0 + 52, 226, 296
    th = np.linspace(0.06, np.pi - 0.06, 900)
    path = np.stack([cxn + rx * np.cos(th[::-1]), cyn + ry * np.sin(th[::-1])], 1)
    pts = resample(path, 1.0)
    p, t, nrm, s = path_frame(pts)
    step = 35.0
    marks = np.arange(step / 2, s[-1], step)
    mid = s[-1] / 2
    marks = marks + (mid - marks[np.argmin(np.abs(marks - mid))])           # one plaque right at the bottom
    units = []
    for m_ in marks:
        i = int(np.clip(np.searchsorted(s, m_), 0, len(p) - 1))
        q = p[i]
        tg = t[i]
        nv = np.array([q[0] - cxn, (q[1] - cyn) * (rx / ry) ** 2], F)
        nv = nv / max(1e-6, np.linalg.norm(nv))
        if q[1] < ty0 + 74:          # under the strap
            continue
        units.append((q, tg, nv))
    plaques = []
    for (q, tg, nv) in units:
        a_, b_ = 13.0, 11.0
        cs = [q + tg * a_ + nv * b_, q - tg * a_ + nv * b_, q - tg * a_ - nv * b_, q + tg * a_ - nv * b_]
        plaques.append([tuple(c) for c in cs])
    plm = M(lambda d, s_: [d.polygon(P(pp, s_), fill=255) for pp in plaques])
    jw.raise_mask(plm, 2.4, 2.2)
    groove = M(lambda d, s_: [d.polygon(P([tuple(q + (np.array(c) - q) * 0.72) for c in pp], s_), outline=255, width=max(1, int(1.1 * s_))) for (q, _, _), pp in zip(units, plaques)])
    jw.cut(groove * plm, 0.9)
    for (q, tg, nv) in units:
        jw.dome(q[0], q[1], 4.6, on=2.0)
        for (u_, v_) in ((7.6, 5.8), (-7.6, 5.8), (7.6, -5.8), (-7.6, -5.8)):
            c = q + tg * u_ + nv * v_
            jw.dome(c[0], c[1], 1.9, on=2.0)
    # little rings joining the plaques
    for (qa, _, _), (qb, _, _) in zip(units, units[1:]):
        c = (qa + qb) / 2
        if np.linalg.norm(qb - qa) < 45:
            jw.ring(c[0], c[1], 3.0, 2.0, on=0.5)

    def dangle(q, nv, L, leaf_w, leaf_l, kind='leaf'):
        """A short chain from q outward along nv, ending in a leaf or a coin. Returns the tip."""
        a = q.copy()
        nl = max(1, int(L / 8))
        ang = np.arctan2(nv[1], nv[0])
        for k in range(nl):
            c = a + nv * (k * 8 + 4)
            jw.ring(c[0], c[1], 2.4, 1.5, on=0.2, sx=1.55, ang=ang)
        base = a + nv * (nl * 8 + 2)
        if kind == 'coin':
            cc = base + nv * 7.5
            jw.ring(cc[0], cc[1], 6.4, 2.0, on=0.6)
            jw.dome(cc[0], cc[1], 5.8, on=0.4, k=0.25)
            jw.dome(cc[0], cc[1], 1.8, on=1.6)
            return cc + nv * 7
        tip = base + nv * leaf_l
        lp = leaf_pts(base[0], base[1], tip[0], tip[1], leaf_w / 2, 12)
        return lp, base, tip

    leaves, ribs = [], []
    for i, (q, tg, nv) in enumerate(units):
        start = q + nv * 11
        res = dangle(start, nv, 16, 11, 21, 'leaf')
        lp, b0, tp = res
        leaves.append(lp)
        ribs.append((b0 + nv * 3, tp - nv * 3))
        jw.dome(b0[0], b0[1], 2.2, on=1.0)

    # ---- the centre piece: a granulated medallion with a garnet, turquoise beads and a fringe of longer leaves
    bot = units[int(np.argmax([u[0][1] for u in units]))][0]
    mcx, mcy, R = bot[0], bot[1] + 58, 30
    jw.ring(bot[0], bot[1] + 22, 4.0, 2.2, on=0.6)
    medal = M(lambda d, s_: ellipse(d, s_, mcx, mcy, R, R, fill=255))
    jw.raise_mask(medal, 2.6, 3.5)
    for k in range(26):
        a = k / 26 * 2 * np.pi
        jw.dome(mcx + np.cos(a) * (R - 4.5), mcy + np.sin(a) * (R - 4.5), 2.3, on=2.3)
    jw.ring(mcx, mcy, 15.5, 2.2, on=2.4)
    for k in range(8):
        a = k / 8 * 2 * np.pi + np.pi / 8
        jw.ring(mcx + np.cos(a) * 21, mcy + np.sin(a) * 21, 2.9, 1.3, on=2.4)
    for k in range(7):
        a = np.pi / 2 + (k - 3) * 0.26
        nv = np.array([np.cos(a), np.sin(a)], F)
        st0 = np.array([mcx, mcy], F) + nv * (R + 1)
        lp, b0, tp = dangle(st0, nv, 24 - abs(k - 3) * 3, 13, 27, 'leaf')
        leaves.append(lp)
        ribs.append((b0 + nv * 3, tp - nv * 3))
        jw.dome(b0[0], b0[1], 2.4, on=1.0)

    # ---- a pair of shaghab earrings: crescents with a hook and a fringe
    ear_stones = []
    for (ex, ey, flip) in ((212, 1436, 1), (688, 1436, -1)):
        cres = np.clip(disc(X, Y, ex, ey, 30) - disc(X, Y, ex, ey - 15, 26), 0, 1)
        jw.raise_mask(cres, 2.4, 3.2)
        for k in range(11):
            a = np.pi * (0.12 + 0.76 * k / 10)
            jw.dome(ex + np.cos(a) * 25.5, ey + np.sin(a) * 25.5, 1.9, on=2.2)
        bar = M(lambda d, s_, ex=ex, ey=ey: line(d, s_, bez((ex - 26, ey - 15), (ex, ey - 27), (ex + 26, ey - 15), 24), 3.2))
        jw.raise_mask(bar, 2.0, 1.6)
        hook = M(lambda d, s_, ex=ex, ey=ey, flip=flip: line(d, s_, bez3((ex, ey - 21), (ex + flip * 3, ey - 50), (ex - flip * 25, ey - 54), (ex - flip * 23, ey - 37), 30), 2.2))
        jw.raise_mask(hook, 1.4, 1.2)
        jw.dome(ex, ey - 21, 3.0, on=1.6)
        ear_stones.append((ex, ey + 20))
        for k in range(5):
            a = np.pi / 2 + (k - 2) * 0.42
            nv = np.array([np.cos(a), np.sin(a)], F)
            st0 = np.array([ex, ey], F) + nv * 29
            lp, b0, tp = dangle(st0, nv, 16, 10, 19, 'leaf')
            leaves.append(lp)
            ribs.append((b0 + nv * 3, tp - nv * 3))
            jw.dome(b0[0], b0[1], 2.0, on=1.0)

    lm = M(lambda d, s_: [d.polygon(P(lp, s_), fill=255) for lp in leaves])
    jw.raise_mask(lm, 2.2, 3.0)
    rm = M(lambda d, s_: [line(d, s_, [tuple(a), tuple(b)], 1.3) for a, b in ribs])
    jw.h = jw.h + rm * lm * 0.9
    img = jw.shade(img)

    # stones
    img = cabochon(img, mcx, mcy, 11.5, '#A8112C')
    for k in range(8):
        a = k / 8 * 2 * np.pi + np.pi / 8
        img = cabochon(img, mcx + np.cos(a) * 21, mcy + np.sin(a) * 21, 2.6, '#38B2AE')
    for (sx_, sy_) in ear_stones:
        img = cabochon(img, sx_, sy_, 5.6, '#A8112C')

    # the strap goes over the collar's ends
    img = shadow(img, strap_m, 2, 5, 5, 0.45)
    img = comp(img, np.clip(strap, 0, 1), strap_m)
    sti = M(lambda d, s_: [line(d, s_, [(x_, yy), (x_ + 7, yy)], 1.2) for yy in (ty0 + 36, ty0 + 66) for x_ in range(186, 714, 12)])
    img = comp(img, np.zeros((H, W, 3), F) + C('#E3A0AC'), sti * 0.55)

    # ---- two Arabian jasmine flowers and a bud dropped on the velvet
    def petal_poly(cx, cy, a, dist, rl, rw, n=18):
        ca, sa = np.cos(a), np.sin(a)
        ex, ey = cx + ca * dist, cy + sa * dist
        return [(ex + ca * rl * np.cos(t) - sa * rw * np.sin(t), ey + sa * rl * np.cos(t) + ca * rw * np.sin(t)) for t in np.linspace(0, 2 * np.pi, n, endpoint=False)]
    for (jx, jy, R, rot, layers) in ((312, 1478, 17, 0.2, 2), (592, 1482, 15, 1.1, 2), (356, 1502, 8, 0.6, 1)):
        for L_ in range(layers):
            k_ = 1 - 0.38 * L_
            n_ = 6 if L_ == 0 else 5
            pet = M(lambda d, s_, jx=jx, jy=jy, R=R, rot=rot, k_=k_, n_=n_, L_=L_: [d.polygon(P(petal_poly(jx, jy, rot + L_ * 0.5 + i * 2 * np.pi / n_, R * 0.52 * k_, R * 0.52 * k_, R * 0.34 * k_), s_), fill=255) for i in range(n_)])
            pnn = normals(blur(pet, 1.8), 5)
            pl = np.clip((pnn * LT).sum(2), 0, 1)
            col = C('#FFFCF4')[None, None, :] * (0.8 + 0.28 * pl)[..., None]
            if L_ == 0:
                img = shadow(img, pet, 2, 4, 3, 0.45)
            else:
                img = shadow(img, pet, 1, 2, 2, 0.18)
            img = comp(img, np.clip(col, 0, 1), pet)
        img = comp(img, np.zeros((H, W, 3), F) + C('#EBDDB0'), disc(X, Y, jx, jy, R * 0.13 + 0.6))

    return finish(img, 0.16, 0.008, 5190)


# ------------------------------------------------------------------ Egyptian: a royal cartouche of gold rope and lapis, set in a sandstone temple wall with painted sunken reliefs
PIG = {'blue': '#3E73A8', 'red': '#A9472F', 'green': '#4F8A68', 'yellow': '#D6A43E', 'black': '#2A2420'}
SUNL = unit3((-0.55, -0.62, 0.56))   # low raking sun from the upper left, to read the carving


def sandstone(seed):
    """Nubian sandstone: warm ochre with drifting tone, faint bedding and fine sand grain."""
    X, Y = grid(H, W)
    tone = fbm(H, W, 2.5, 5, seed)
    bed = 0.5 + 0.5 * np.sin(Y / 6.5 + (fbm(H, W, 3, 3, seed + 1) - 0.5) * 16 + X * 0.006)
    sand = fbm(H, W, 300, 2, seed + 2)
    speck = sstep(0.8, 0.9, fbm(H, W, 420, 1, seed + 3))
    t = 0.56 + 0.26 * (tone - 0.5) + 0.04 * (bed - 0.5) + 0.1 * (sand - 0.5) - 0.06 * speck
    img = ramp(t, [(0.0, hexc('A9844F')), (0.35, hexc('C8A675')), (0.6, hexc('DBC196')), (0.85, hexc('EAD6B2')), (1.0, hexc('F4E6C8'))])
    blush = fbm(H, W, 4, 3, seed + 5)
    img = img * (1 + 0.05 * (blush - 0.5))[..., None] * np.array([1.0, 0.985, 0.96], F)[None, None, :] ** (blush[..., None] * 2)
    return np.clip(img + grain(H, W, 0.022, seed + 4)[..., None], 0, 1)


def carve(img, m, depth=2.4, width=2.4, light=SUNL, k=1.0):
    """Sunken relief: cut the mask into the stone and light its walls."""
    hgt = -bevel(m, width, 'round') * depth
    n = normals(blur(hgt, 0.8), 0.45)
    l = np.clip((n * light).sum(2), 0, 1)
    shade = (l - light[2]) * 1.15 * k
    floor = -0.05 * m * k
    return np.clip(img * (1 + shade + floor)[..., None], 0, 1)


def pigment(img, m, col, seed, k=0.85):
    """Paint inside a carving, softly worn: the stone shows through in places."""
    wear = 0.55 + 0.45 * sstep(0.25, 0.55, fbm(H, W, 16, 4, seed))
    c = C(col)[None, None, :]
    lum = img.mean(2, keepdims=True) / 0.78
    painted = np.clip(c * (0.82 + 0.25 * (lum - 1)) * (0.94 + 0.12 * fbm(H, W, 80, 2, seed + 1))[..., None], 0, 1)
    return comp(img, painted, np.clip(m * wear * k, 0, 1))


def glyph(name, cx, cy, s=1.0):
    """Polygons and strokes for a few classic signs, about 44 x 60 px at s=1. Returns (draw fn, colour)."""
    def L(pts, w):
        return ('L', [(cx + x * s, cy + y * s) for x, y in pts], w * s)

    def Pg(pts):
        return ('P', [(cx + x * s, cy + y * s) for x, y in pts], 0)

    def E(x, y, rx, ry, w=0):
        return ('E', (cx + x * s, cy + y * s, rx * s, ry * s), w * s)
    parts, col = [], 'blue'
    if name == 'ankh':
        parts = [E(0, -17, 10, 13, 6), Pg([(-21, -3), (21, -3), (21, 4), (-21, 4)]), Pg([(-4, 4), (4, 4), (6, 30), (-6, 30)])]
        col = 'yellow'
    elif name == 'djed':
        parts = [Pg([(-6, -8), (6, -8), (7, 26), (-7, 26)]), Pg([(-12, 26), (12, 26), (12, 30), (-12, 30)])]
        parts += [Pg([(-17, y), (17, y), (17, y + 3.6), (-17, y + 3.6)]) for y in (-29, -22, -15)]
        parts += [Pg([(-11, -11), (11, -11), (11, -8), (-11, -8)])]
        col = 'blue'
    elif name == 'lotus':
        parts = [Pg(leaf_pts(0, 8, 0, -28, 7.5, 10)), Pg(leaf_pts(0, 8, -19, -20, 6.5, 10)), Pg(leaf_pts(0, 8, 19, -20, 6.5, 10)),
                 Pg([(-3, 6), (3, 6), (2, 30), (-2, 30)]), Pg([(-12, 12), (12, 12), (4, 4), (-4, 4)])]
        col = 'green'
    elif name == 'star':
        parts = [Pg(star_points(0, 0, 25, 5, 0.36, -np.pi / 2))]
        col = 'yellow'
    elif name == 'akhet':
        parts = [E(0, -4, 12, 12), Pg([(-24, 26), (-24, 8) ] + [(-12 + 12 * np.cos(a), 8 - 14 * np.sin(a)) for a in np.linspace(np.pi, 0, 10)] + [(0, 26)]),
                 Pg([(0, 26)] + [(12 + 12 * np.cos(a), 8 - 14 * np.sin(a)) for a in np.linspace(np.pi, 0, 10)] + [(24, 8), (24, 26)])]
        col = 'red'
    elif name == 'was':
        parts = [L([(0, 28), (0, -20)], 4.5), L([(0, -20), (9, -29), (14, -24)], 4.5), L([(0, 26), (-6, 31)], 3.5), L([(0, 26), (6, 31)], 3.5)]
        col = 'blue'
    elif name == 'papyrus':
        parts = [Pg([(-3, -6), (3, -6), (2, 30), (-2, 30)]), Pg([(-2, -4), (2, -4)] + [(19 * np.cos(a), -6 - 26 * np.sin(a) ** 0.7) for a in np.linspace(0.25, np.pi - 0.25, 12)])]
        col = 'green'
    elif name == 'nefer':
        parts = [E(0, 10, 11, 15), Pg([(-2.5, -4), (2.5, -4), (2.5, -30), (-2.5, -30)]), Pg([(-9, -20), (9, -20), (9, -16), (-9, -16)]), Pg([(-7, -27), (7, -27), (7, -24), (-7, -24)])]
        col = 'red'
    elif name == 'water':
        zig = [(-22 + i * 4.4, (-4 if i % 2 else 4)) for i in range(11)]
        parts = [L([(x, y + dy) for x, y in zig], 3.2) for dy in (-14, 0, 14)]
        col = 'blue'
    elif name == 'reed':
        parts = [Pg(leaf_pts(-2, 30, 4, -30, 7, 12)), L([(-2, 30), (-6, 32)], 3)]
        col = 'green'

    def fn(d, sc):
        for kind, geo, w in parts:
            if kind == 'L':
                d.line(P(geo, sc), fill=255, width=max(1, int(w * sc)), joint='curve')
            elif kind == 'P':
                d.polygon(P(geo, sc), fill=255)
            else:
                x, y, rx, ry = geo
                if w:
                    d.ellipse([(x - rx) * sc, (y - ry) * sc, (x + rx) * sc, (y + ry) * sc], outline=255, width=max(1, int(w * sc)))
                else:
                    d.ellipse([(x - rx) * sc, (y - ry) * sc, (x + rx) * sc, (y + ry) * sc], fill=255)
    return fn, col


def stadium_path(cx, ytop, ybot, r, n=1400):
    """Closed outline of a vertical stadium (cartouche): semicircles of radius r, top at ytop, bottom at ybot, starting at the bottom centre."""
    yc0, yc1 = ytop + r, ybot - r
    L_straight = yc1 - yc0
    per = 2 * L_straight + 2 * np.pi * r
    out = []
    for i in range(n):
        u = i / n * per
        if u < np.pi * r / 2:                                   # bottom arc, centre -> left
            a = np.pi / 2 + u / r
            out.append((cx + r * np.cos(a), yc1 + r * np.sin(a)))
        elif u < np.pi * r / 2 + L_straight:                    # left side, upward
            v = u - np.pi * r / 2
            out.append((cx - r, yc1 - v))
        elif u < np.pi * r * 1.5 + L_straight:                  # top arc, left -> right
            v = u - (np.pi * r / 2 + L_straight)
            a = np.pi + v / r
            out.append((cx + r * np.cos(a), yc0 + r * np.sin(a)))
        elif u < np.pi * r * 1.5 + 2 * L_straight:              # right side, downward
            v = u - (np.pi * r * 1.5 + L_straight)
            out.append((cx + r, yc0 + v))
        else:                                                   # bottom arc, right -> centre
            v = u - (np.pi * r * 1.5 + 2 * L_straight)
            a = v / r
            out.append((cx + r * np.cos(a), yc1 + r * np.sin(a)))
    return np.array(out, F)


def lapis(seed):
    """Polished lapis lazuli: deep ultramarine with lighter drifts, a few calcite wisps and golden pyrite."""
    X, Y = grid(H, W)
    wx = (fbm(H, W, 2, 4, seed) - 0.5) * 160
    wy = (fbm(H, W, 2, 4, seed + 9) - 0.5) * 160
    mott = warp(fbm(H, W, 4, 6, seed + 1), wx, wy)
    fine = fbm(H, W, 60, 3, seed + 2)
    t = 0.5 + 0.75 * (mott - 0.5) + 0.1 * (fine - 0.5)
    img = ramp(t, [(0.0, hexc('0A1238')), (0.3, hexc('13256B')), (0.55, hexc('1B3790')), (0.78, hexc('2A4FAE')), (1.0, hexc('4D70C4'))])
    cal = sstep(0.7, 0.86, warp(fbm(H, W, 6, 5, seed + 3), wy, wx)) * sstep(0.45, 0.75, fbm(H, W, 50, 3, seed + 4))
    img = comp(img, np.zeros((H, W, 3), F) + C('#AEB9D3'), cal * 0.28)
    r = rng(seed + 5)
    sp = np.zeros((H, W), F)
    n = 900
    xs, ys = r.integers(0, W, n), r.integers(0, H, n)
    np.add.at(sp, (ys, xs), r.random(n) ** 2 * 1.4 + 0.5)
    clump = sstep(0.5, 0.72, fbm(H, W, 9, 3, seed + 6))
    sp = (blur(sp, 1.0) * 2.6 + blur(sp, 2.4) * 1.0) * (0.12 + 0.88 * clump)
    big = np.zeros((H, W), F)
    m_ = 70
    bx, by = r.integers(0, W, m_), r.integers(0, H, m_)
    np.add.at(big, (by, bx), r.random(m_) * 1.5 + 1.0)
    sp = sp + (blur(big, 1.4) * 9 + blur(big, 3.5) * 2.5) * (0.3 + 0.7 * clump)
    img = img + np.clip(sp, 0, 1.4)[..., None] * C('#C8902A')[None, None, :] * 0.95
    return np.clip(img, 0, 1)


def d_cartouche():
    X, Y = grid(H, W)
    img = sandstone(5201)
    # warm light from the upper left, a little shade toward the foot of the wall
    img = img * (0.9 + 0.16 * np.exp(-(((X - 120) / 900) ** 2 + ((Y - 100) / 1200) ** 2)))[..., None]
    img = img * (1 - 0.1 * sstep(900, 1600, Y))[..., None]

    # ---- courses of ashlar blocks: fine joints, slightly worn edges
    rows = [0, 286, 602, 905, 1222, 1527, 1700]
    r = rng(5202)
    jm = np.zeros((H, W), F)
    for i, (y0, y1) in enumerate(zip(rows, rows[1:])):
        jm = np.maximum(jm, M(lambda d, s_, y0=y0: line(d, s_, [(-10, y0 + r.normal() * 0.6), (W + 10, y0 + r.normal() * 0.6)], 2.2)))
        x = -int(r.integers(80, 300))
        while x < W:
            x += int(r.integers(330, 520))
            if 0 < x < W:
                jm = np.maximum(jm, M(lambda d, s_, x=x, y0=y0, y1=y1: line(d, s_, [(x, y0), (x + r.normal() * 2, y1)], 2.0)))
    jw_ = blur(jm, 2.5)
    img = img * (1 - 0.18 * np.clip(jw_ * 2.2, 0, 1) - 0.25 * jm)[..., None]
    img = img * (1 + 0.05 * np.clip(shift_(jw_, 3, 3) - jw_, 0, 1))[..., None]

    # ---- painted sunken signs in the four corners the cartouche's rounded ends leave free
    groups = [(112, 286, 'ankh'), (112, 398, 'djed'), (788, 286, 'star'), (788, 398, 'was'),
              (112, 1290, 'lotus'), (112, 1402, 'papyrus'), (788, 1290, 'nefer'), (788, 1402, 'reed')]
    for i, (gx, gy, name) in enumerate(groups):
        fn, col = glyph(name, gx, gy, 0.9)
        m = M(fn)
        img = pigment(img, m, PIG[col], 5210 + i * 7)
        img = carve(img, m, 2.2, 2.0)
    rules = M(lambda d, s_: [line(d, s_, [(x, y0), (x, y1)], 2.2) for x in (80, 144, 756, 820) for (y0, y1) in ((232, 454), (1226, 1456))])
    img = carve(img, rules, 1.8, 1.4)

    # ---- winged sun disk over the cartouche: rows of coverts and long flight feathers, tips curving down
    def wing_edges(sg, t):
        x = 450 + sg * (32 + t * 232)
        top = 142 - 18 * np.sin(np.pi * np.clip(t * 1.1, 0, 1)) + 30 * t ** 2.2
        bot = 194 + 6 * np.sin(np.pi * t * 0.8) + 24 * t ** 2
        return x, top, bot
    ts = np.linspace(0, 1, 60)
    wm = np.zeros((H, W), F)
    rows_m = np.zeros((H, W), F)
    for sg in (-1, 1):
        pts_t = [wing_edges(sg, t)[:2] for t in ts]
        pts_b = [(wing_edges(sg, t)[0], wing_edges(sg, t)[2]) for t in ts[::-1]]
        wm = np.maximum(wm, poly(pts_t + pts_b))
    # rows: coverts (top 28%), secondaries (to 52%), flight feathers below
    def frac_at(sg, f):
        return [(wing_edges(sg, t)[0], wing_edges(sg, t)[1] + f * (wing_edges(sg, t)[2] - wing_edges(sg, t)[1])) for t in ts]
    lines_ = M(lambda d, s_: [line(d, s_, frac_at(sg, f), 1.6) for sg in (-1, 1) for f in (0.28, 0.52)])
    fl = M(lambda d, s_: [line(d, s_, [(wing_edges(sg, t)[0], wing_edges(sg, t)[1] + 0.52 * (wing_edges(sg, t)[2] - wing_edges(sg, t)[1])), (wing_edges(sg, t)[0] + sg * 3, wing_edges(sg, t)[2])], 1.3) for sg in (-1, 1) for t in np.linspace(0.02, 0.98, 22)])
    cov = M(lambda d, s_: [line(d, s_, [(wing_edges(sg, t)[0], wing_edges(sg, t)[1] + 0.3 * (wing_edges(sg, t)[2] - wing_edges(sg, t)[1])), (wing_edges(sg, t)[0], wing_edges(sg, t)[1] + 0.5 * (wing_edges(sg, t)[2] - wing_edges(sg, t)[1]))], 1.1) for sg in (-1, 1) for t in np.linspace(0.02, 0.98, 34)])
    # colour bands follow the rows
    tt = np.zeros((H, W), F)
    for sg in (-1, 1):
        xs_ = np.array([wing_edges(sg, t)[0] for t in ts])
        order = np.argsort(xs_)
        top_y = np.interp(X, xs_[order], np.array([wing_edges(sg, t)[1] for t in ts])[order])
        bot_y = np.interp(X, xs_[order], np.array([wing_edges(sg, t)[2] for t in ts])[order])
        side = (X - 450) * sg > 0
        tt = np.where(side, (Y - top_y) / np.maximum(bot_y - top_y, 1), tt)
    feather_c = np.where((tt < 0.28)[..., None], C(PIG['red'])[None, None, :], np.where((tt < 0.52)[..., None], C(PIG['green'])[None, None, :], C(PIG['blue'])[None, None, :]))
    alt = ((np.floor((np.abs(X - 450) - 32) / 10.5)).astype(int) % 2 == 0) & (tt >= 0.52)
    feather_c = np.where(alt[..., None], C('#5C8FBF')[None, None, :], feather_c)
    wear = 0.6 + 0.4 * sstep(0.25, 0.55, fbm(H, W, 16, 4, 5230))
    lum = img.mean(2, keepdims=True) / 0.78
    img = comp(img, np.clip(feather_c * (0.84 + 0.25 * (lum - 1)), 0, 1), wm * wear * 0.85)
    img = carve(img, wm, 2.6, 2.4)
    img = carve(img, np.clip(lines_ + fl + cov, 0, 1) * wm, 1.0, 0.8, k=0.8)
    disk = disc(X, Y, 450, 157, 28)
    img = pigment(img, disk, PIG['red'], 5231, 0.92)
    img = carve(img, disk, 3.0, 2.6)

    # ---- the cartouche: lapis field inside a gold rope, tied at the foot
    cx, ytop, ybot, R = 450, 240, 1424, 330
    outer = M(lambda d, s_: d.rounded_rectangle([(cx - R) * s_, ytop * s_, (cx + R) * s_, ybot * s_], radius=R * s_, fill=255))
    BW = 34
    inner = M(lambda d, s_: d.rounded_rectangle([(cx - R + BW) * s_, (ytop + BW) * s_, (cx + R - BW) * s_, (ybot - BW) * s_], radius=(R - BW) * s_, fill=255))
    img = shadow(img, outer, 7, 11, 10, 0.4)
    lap = lapis(5240)
    # polished: soft window reflection across the upper left, inner shadow under the rope
    refl = np.exp(-(((X - 300) / 260) ** 2 + ((Y - 420) / 520) ** 2)) * 0.1 + np.exp(-(((X * 0.8 + Y * 0.6) - 900) / 60) ** 2) * 0.05 * sstep(1300, 300, Y)
    lap = np.clip(lap + refl[..., None] * C('#C9D6FF')[None, None, :], 0, 1)
    ins = np.clip(blur(shift_(1 - inner, 4, 6), 7) * inner, 0, 1)
    lap = lap * (1 - 0.55 * ins)[..., None]
    img = comp(img, lap, inner)

    rope = Relief()
    band = np.clip(outer - inner, 0, 1)
    rope.raise_mask(band, 2.5, 3.0)                 # the flat gold mount under the rope
    path = stadium_path(cx, ytop + BW / 2, ybot - BW / 2, R - BW / 2, 2400)
    q = resample(path, 7.4)
    _, tq, _, _ = path_frame(q)
    for (x_, y_), tg in zip(q, tq):
        ang = np.arctan2(tg[1], tg[0]) + 0.95
        rope.odome(x_, y_, 13.5, 5.0, ang, on=2.8, k=0.95)
    for off in (4.0, BW - 4.0):                     # beaded wires either side of the rope
        q2 = resample(stadium_path(cx, ytop + off, ybot - off, R - off, 2400), 6.0)
        for (x_, y_) in q2:
            rope.dome(x_, y_, 2.6, on=2.2)
    # tie bar at the foot
    bar = rrect(cx - 150, ybot + 6, cx + 150, ybot + 40, 10)
    rope.raise_mask(bar, 5.0, 6.0)
    for k in range(-10, 11):
        rope.odome(cx + k * 13.5, ybot + 23, 11.0, 4.6, np.pi / 2 + 0.9, on=5.0, k=0.85)
    img = rope.shade(img, pal=GOLD, sh=(3, 5, 4, 0.5), strength=0.15, light=SUNL)

    # ---- a frieze of five-pointed stars on a blue band at the foot of the wall, like a tomb ceiling
    fb = rect(0, 1496, W, 1562)
    img = pigment(img, fb, '#1F3B78', 5250, 0.9)
    img = carve(img, M(lambda d, s_: [line(d, s_, [(-10, y), (W + 10, y)], 2.4) for y in (1496, 1562)]), 1.8, 1.4)
    stars = M(lambda d, s_: [d.polygon(P(star_points(x, 1529, 18, 5, 0.38, -np.pi / 2), s_), fill=255) for x in range(42, W, 68)])
    img = pigment(img, stars, '#E6BA52', 5251, 0.95)
    img = carve(img, stars, 1.4, 1.2, k=0.7)
    return finish(img, 0.18, 0.01, 5290)


def shift_(a, dx, dy):
    out = np.zeros_like(a)
    h, w = a.shape[:2]
    ys, yd = (slice(0, h - dy), slice(dy, h)) if dy >= 0 else (slice(-dy, h), slice(0, h + dy))
    xs, xd = (slice(0, w - dx), slice(dx, w)) if dx >= 0 else (slice(-dx, w), slice(0, w + dx))
    out[yd, xd] = a[ys, xs]
    return out


# ------------------------------------------------------------------ Saudi: dried date-palm fronds, pampas plumes and a strand of dates around a terracotta arch (desert boho)
LTB = unit3((-0.4, -0.65, 0.65))


def fibres(axis_pts, n_fib, length, seed, ss=2, spread=(0.3, 0.85), lift=0.32, start=0.0, curl=0.0, jit=4.0):
    """Density of fine fibres springing from a polyline axis (base to tip) and sweeping toward the tip:
    a pampas plume or a bunny tail. Returns an (H, W) density."""
    r = rng(seed)
    p, t, nrm, s = path_frame(np.array(axis_pts, F))
    n = len(p)
    chunks = []
    for _ in range(n_fib):
        u = start + (1 - start) * r.random() ** 0.85
        i = min(n - 1, int(u * (n - 1)))
        tg, nv = t[i], nrm[i]
        side = 1.0 if r.random() < 0.5 else -1.0
        prof = np.sin(np.pi * np.clip((u - start) / max(1e-3, 1 - start) * 0.92 + 0.08, 0, 1)) ** 0.6
        fl = length * (0.3 + 0.7 * r.random()) * (0.35 + 0.65 * prof)
        a = side * (spread[0] + (spread[1] - spread[0]) * r.random())
        d0 = tg * np.cos(a) + nv * np.sin(a)
        m = max(3, int(fl / 0.6))
        ts = np.linspace(0, 1, m)[:, None]
        dirs = d0[None, :] * (1 - lift * ts) + tg[None, :] * (lift * ts) + nv[None, :] * (curl * side * ts * ts)
        root = p[i] + nv * r.normal(0, jit) * prof
        seg = root[None, :] + np.cumsum(dirs * (fl / m), axis=0) + r.normal(0, 0.6, 2)[None, :]
        chunks.append(seg)
    pts = np.concatenate(chunks) * ss
    dens = np.zeros((H * ss, W * ss), F)
    xi, yi = pts[:, 0].astype(int), pts[:, 1].astype(int)
    ok = (xi >= 0) & (xi < W * ss) & (yi >= 0) & (yi < H * ss)
    np.add.at(dens, (yi[ok], xi[ok]), 1.0)
    return cv2.resize(blur(dens, 0.7), (W, H), interpolation=cv2.INTER_AREA)


def fluff(img, dens, k, col_lo, col_hi, seed, sh=(4, 7, 6, 0.22)):
    """Composite a fibre density as a soft, slightly translucent plume with a shadow on the paper."""
    a = 1 - np.exp(-dens * k)
    lightside = blur(a, 6)
    g = np.clip(shift_(lightside, 4, 6) - lightside, -1, 1)          # brighter on the side facing the light
    t = np.clip(0.55 + 1.8 * g + 0.25 * (fbm(H, W, 30, 2, seed) - 0.5), 0, 1)
    col = C(col_lo)[None, None, :] * (1 - t)[..., None] + C(col_hi)[None, None, :] * t[..., None]
    if sh:
        img = shadow(img, a, *sh)
    return comp(img, np.clip(col, 0, 1), np.clip(a * 0.97, 0, 1))


def leaflet(S, a, L, w, droop, n=14):
    """A folded palm leaflet from S at angle a: returns (upper half, lower half) polygons and its midline."""
    d = np.array([np.cos(a), np.sin(a)], F)
    nv = np.array([-d[1], d[0]], F)
    S = np.array(S, F)
    tip = S + d * L + np.array([0, droop], F)
    ctrl = S + d * L * 0.55
    ts = np.linspace(0, 1, n)
    mid = ((1 - ts) ** 2)[:, None] * S + (2 * (1 - ts) * ts)[:, None] * ctrl + (ts ** 2)[:, None] * tip
    tan = np.gradient(mid, axis=0)
    tan /= np.maximum(np.linalg.norm(tan, axis=1, keepdims=True), 1e-6)
    nn = np.stack([-tan[:, 1], tan[:, 0]], 1)
    wid = w * np.sin(np.pi * np.clip(ts * 0.97 + 0.03, 0, 1) ** 0.55) * (1 - ts) ** 0.25
    up = mid + nn * wid[:, None]
    lo = mid - nn * wid[:, None]
    return [tuple(v) for v in np.vstack([mid, up[::-1]])], [tuple(v) for v in np.vstack([mid, lo[::-1]])], mid


def frond(img, ctrl, Lmax, seed, every=13.0, ang=0.78, w=5.2, cols=('#DCC69C', '#B9996A', '#9E7E52'), droop=10.0, base_skip=0.08, sh=(5, 9, 7, 0.26)):
    """A dried date-palm frond: tapering rachis with folded leaflets either side, shorter toward the tip."""
    r = rng(seed)
    rach = np.array(bez3(*ctrl, 120), F)
    q = resample(rach, 1.0)
    p, t, nrm, s = path_frame(q)
    L = s[-1]
    ups, los = [], []
    for m_ in np.arange(L * base_skip, L * 0.985, every):
        i = int(np.searchsorted(s, m_))
        u = m_ / L
        tg = t[i]
        ta = np.arctan2(tg[1], tg[0])
        size = Lmax * (0.55 + 0.45 * np.sin(np.pi * np.clip(u * 0.85 + 0.12, 0, 1))) * (1 - 0.55 * u ** 1.6) * (0.85 + 0.3 * r.random())
        for sg in (-1, 1):
            a = ta + sg * (ang + r.normal() * 0.07) * (1 - 0.25 * u)
            up, lo, _ = leaflet(p[i], a, size, w * (0.8 + 0.3 * r.random()) * (1 - 0.35 * u), droop * (0.6 + 0.8 * r.random()) * (1 - u * 0.5))
            if sg < 0:
                up, lo = lo, up
            ups.append(up)
            los.append(lo)
    mu = M(lambda d, s_: [d.polygon(P(pp, s_), fill=255) for pp in ups])
    ml = M(lambda d, s_: [d.polygon(P(pp, s_), fill=255) for pp in los])
    # tapering rachis
    wid = np.linspace(6.5, 1.2, len(p))
    nn = nrm
    poly_r = np.vstack([p + nn * wid[:, None] / 2, (p - nn * wid[:, None] / 2)[::-1]])
    mr = poly([tuple(v) for v in poly_r])
    allm = np.clip(mu + ml + mr, 0, 1)
    img = shadow(img, allm, *sh)
    tex = 0.9 + 0.2 * fbm(H, W, 150, 2, seed + 1) + 0.06 * (fbm(H, W, 8, 3, seed + 2) - 0.5)
    img = comp(img, np.clip(C(cols[1])[None, None, :] * tex[..., None], 0, 1), ml)
    img = comp(img, np.clip(C(cols[0])[None, None, :] * tex[..., None], 0, 1), mu)
    crease = np.clip(blur(mu, 0.8) * blur(ml, 0.8) * 4, 0, 1)
    img = img * (1 - 0.18 * crease)[..., None]
    img = comp(img, np.clip(C(cols[2])[None, None, :] * (0.95 + 0.1 * fbm(H, W, 60, 2, seed + 3))[..., None], 0, 1), mr)
    return img


def d_nakheel():
    X, Y = grid(H, W)
    from designs_b import paper
    img = paper(H, W, 5301, base='F3EADC')
    img = img * (0.95 + 0.08 * np.exp(-(((X - 250) / 800) ** 2 + ((Y - 300) / 1100) ** 2)))[..., None]

    # ---- the arch: a soft terracotta-blush panel with a thin outline a step outside it
    ax0, ax1, ay0, ay1 = 140, 760, 200, 1440
    ar = (ax1 - ax0) / 2
    arch = M(lambda d, s_: (ellipse(d, s_, 450, ay0 + ar, ar, ar, fill=255), d.rectangle([ax0 * s_, (ay0 + ar) * s_, ax1 * s_ - 1, ay1 * s_ - 1], fill=255)))
    pnl = paper(H, W, 5302, base='E8CBB3')
    pnl = pnl * (1.03 - 0.07 * np.clip((Y - ay0) / (ay1 - ay0), 0, 1))[..., None]
    img = shadow(img, arch, 0, 3, 6, 0.08)
    img = comp(img, pnl, arch)
    o = 18
    outline = M(lambda d, s_: (d.arc([(450 - ar - o) * s_, (ay0 - o) * s_, (450 + ar + o) * s_, (ay0 + 2 * ar + o) * s_], 180, 360, fill=255, width=max(1, int(2.2 * s_))),
                               line(d, s_, [(ax0 - o, ay0 + ar), (ax0 - o, ay1 + o)], 2.2), line(d, s_, [(ax1 + o, ay0 + ar), (ax1 + o, ay1 + o)], 2.2),
                               line(d, s_, [(ax0 - o, ay1 + o), (ax1 + o, ay1 + o)], 2.2)))
    img = paint(img, outline, '#B97A5A', 0.85)
    # a Najdi row of small triangles near the arch's foot
    tri = M(lambda d, s_: [d.polygon(P([(x - 8, 166), (x + 8, 166), (x, 152)], s_), fill=255) for x in range(450 - 3 * 24, 450 + 3 * 24 + 1, 24)])
    img = paint(img, tri, '#C07E5E', 0.8)
    dots = M(lambda d, s_: [ellipse(d, s_, x, 144, 1.8, 1.8, fill=255) for x in range(450 - 3 * 24, 450 + 3 * 24 + 1, 24)])
    img = paint(img, dots, '#C07E5E', 0.8)

    def plume(img, ctrl, n_, ln, sd, k=0.42, start=0.48, stem_w=2.6):
        stem = M(lambda d, s_: line(d, s_, bez3(*ctrl, 40), stem_w))
        img = shadow(img, stem, 3, 5, 4, 0.18)
        img = paint(img, stem, '#BFA783', 0.95)
        axis = bez3(*ctrl, 80)
        dens = fibres(axis, n_, ln, sd, start=start, spread=(0.35, 1.15), lift=0.45, jit=5.0, curl=0.25)
        return fluff(img, dens, k, '#D3BE9B', '#FCF6EA', sd + 50)

    def bunny(img, bx, by, a_, L=30, seed=1):
        """Bunny-tail grass head: an oval puff of short soft hairs on a thin stem."""
        stem = M(lambda d, s_: line(d, s_, [(bx - np.cos(a_) * 80 + 10, by - np.sin(a_) * 80 + 26), (bx, by)], 1.6))
        img = paint(img, stem, '#BFA783', 0.9)
        r = rng(seed)
        ca, sa = np.cos(a_), np.sin(a_)
        cx_, cy_ = bx + ca * L * 0.5, by + sa * L * 0.5
        ss = 2
        dens = np.zeros((H * ss, W * ss), F)
        chunks = []
        for _ in range(2400):
            u, v = r.normal(0, 0.32), r.normal(0, 0.32)
            if u * u + v * v > 1:
                continue
            ox, oy = cx_ + ca * u * L * 0.5 - sa * v * L * 0.26, cy_ + sa * u * L * 0.5 + ca * v * L * 0.26
            ang = np.arctan2(oy - cy_, ox - cx_) + r.normal(0, 0.6)
            ln = 6 + r.random() * 9
            ts = np.linspace(0, 1, int(ln / 0.6))[:, None]
            chunks.append(np.array([ox, oy], F)[None, :] + ts * ln * np.array([np.cos(ang), np.sin(ang)], F)[None, :])
        pts = np.concatenate(chunks) * ss
        xi, yi = pts[:, 0].astype(int), pts[:, 1].astype(int)
        ok = (xi >= 0) & (xi < W * ss) & (yi >= 0) & (yi < H * ss)
        np.add.at(dens, (yi[ok], xi[ok]), 1.0)
        dens = cv2.resize(blur(dens, 0.8), (W, H), interpolation=cv2.INTER_AREA)
        return fluff(img, dens, 0.55, '#D8C6A8', '#FFFBF3', seed + 3, sh=(2, 4, 3, 0.22))

    # ---- top right: a frond reaching over the arch's shoulder, two plumes and a bunny tail
    img = frond(img, [(905, 236), (800, 250), (700, 296), (556, 372)], 78, 5310, every=11.5, ang=0.82, w=5.0, droop=8)
    img = plume(img, [(915, 330), (820, 300), (760, 250), (636, 186)], 5200, 62, 5311)
    img = plume(img, [(910, 430), (840, 404), (790, 384), (694, 352)], 3200, 46, 5313, start=0.5)
    img = bunny(img, 728, 292, -2.3, 38, 5315)

    # ---- bottom left: the main bunch
    img = frond(img, [(40, 1640), (150, 1520), (240, 1390), (306, 1160)], 116, 5320, every=11.5, ang=0.8, w=6.0, droop=12)
    img = frond(img, [(20, 1610), (210, 1560), (380, 1500), (610, 1468)], 96, 5321, every=11.5, ang=0.86, w=5.6, droop=14, cols=('#D6BE90', '#B29061', '#987650'))
    img = plume(img, [(100, 1640), (110, 1460), (120, 1330), (146, 1168)], 6400, 66, 5323)
    img = plume(img, [(170, 1640), (300, 1500), (420, 1410), (560, 1346)], 6400, 66, 5324)
    img = plume(img, [(150, 1640), (180, 1470), (250, 1330), (384, 1186)], 8200, 78, 5322)
    for (bx, by, a_, sd) in ((236, 1312, -1.25, 5340), (318, 1360, -0.95, 5341), (460, 1404, -0.55, 5342), (190, 1392, -1.5, 5343)):
        img = bunny(img, bx, by, a_, 40, sd)
    from designs_i import draw_rose
    for (rx_, ry_, R_, col_, sd) in ((252, 1478, 46, '#D3958A', 5345), (362, 1548, 36, '#DDA79A', 5346), (164, 1540, 30, '#C27F72', 5347)):
        img = draw_rose(img, X, Y, rx_, ry_, R_, col_, sd, rot=sd * 0.7)

    return finish(img, 0.1, 0.01, 5390)
