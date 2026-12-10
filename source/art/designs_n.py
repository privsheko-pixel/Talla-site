"""Invitation backgrounds, part N: rose sharbat on a brass tray over a crochet doily (Egyptian), a falcon-feather quill (Emirati), Najd lavender in watercolour (Saudi)."""
import numpy as np
import cv2
from PIL import Image, ImageDraw
from kit import *  # noqa: F401,F403
from kit import star_points, shadow, shift, PAL, H, W, C, F, P, M, rgba, foil, paint, layer, vgrad, glow, ellipse, line, bez, bez3, leaf_pts, emboss, finish, fbm, blur, grain, comp, gold_render, grid, rng, warp, hexc, normals, lambert, spec, ramp, norm01, BRASS, SILVER, linen
from designs_g import sstep, Pile
from designs_i import draw_rose, petal
from designs_j import unit3
from designs_l import poly, rect, blur_xy, smooth_curve

LT = unit3((-0.45, -0.6, 0.66))   # window light from the top left


def mix_c(a, b, t):
    return a[None, None, :] * (1 - t)[..., None] + b[None, None, :] * t[..., None]


def wrap(a):
    return (a + np.pi) % (2 * np.pi) - np.pi


def disc(X, Y, cx, cy, r):
    """Anti-aliased disc."""
    return np.clip(r - np.hypot(X - cx, Y - cy) + 0.5, 0, 1)


# ------------------------------------------------------------------ Egyptian: rose sharbat for the katb el-kitab, on a brass tray over grandma's crochet doily
def doily_mask(cx, cy, r0, n=56):
    """Crochet doily edge around a tray of radius r0: a band of posts, shell fans, chain arches and a picot edge."""
    def fn(d, s):
        step = 2 * np.pi / n
        tw = 3.0
        for rr in (r0 + 2, r0 + 15):
            ellipse(d, s, cx, cy, rr, rr, outline=255, width=max(1, int(3.2 * s)))
        for k in range(n * 7):
            a = k * step / 7
            line(d, s, [(cx + np.cos(a) * (r0 + 2), cy + np.sin(a) * (r0 + 2)), (cx + np.cos(a) * (r0 + 15), cy + np.sin(a) * (r0 + 15))], 2.4)
        for k in range(n):
            am = (k + 0.5) * step
            bx, by = cx + np.cos(am) * (r0 + 17), cy + np.sin(am) * (r0 + 17)
            for j in range(7):
                aj = am + (j - 3) * step * 0.125
                tx, ty = cx + np.cos(aj) * (r0 + 42), cy + np.sin(aj) * (r0 + 42)
                line(d, s, [(bx, by), (tx, ty)], tw * 0.85)
            arc = [(cx + np.cos(a) * (r0 + 43), cy + np.sin(a) * (r0 + 43)) for a in np.linspace(am - step * 0.4, am + step * 0.4, 14)]
            line(d, s, arc, tw)
            a0 = am
            ch = [(cx + np.cos(a) * (r0 + 45 + 10 * np.sin(np.pi * (a - a0) / step)), cy + np.sin(a) * (r0 + 45 + 10 * np.sin(np.pi * (a - a0) / step))) for a in np.linspace(a0, a0 + step, 16)]
            line(d, s, ch, tw * 0.8)
            sc = [(cx + np.cos(a) * (r0 + 55 + 9 * max(0.0, np.sin(np.pi * (a - (a0 - step / 2)) / step)) ** 0.8), cy + np.sin(a) * (r0 + 55 + 9 * max(0.0, np.sin(np.pi * (a - (a0 - step / 2)) / step)) ** 0.8)) for a in np.linspace(a0 - step / 2, a0 + step / 2, 18)]
            line(d, s, sc, tw)
            px, py = cx + np.cos(a0) * (r0 + 68), cy + np.sin(a0) * (r0 + 68)
            ellipse(d, s, px, py, 3.4, 3.4, outline=255, width=max(1, int(2.2 * s)))
            line(d, s, [(cx + np.cos(a0 + step / 2) * (r0 + 55), cy + np.sin(a0 + step / 2) * (r0 + 55)), (cx + np.cos(a0 + step / 2) * (r0 + 52), cy + np.sin(a0 + step / 2) * (r0 + 52))], 2.2)
    return M(fn)


def brass_tray(img, X, Y, cx, cy, R, seed):
    """Round engraved brass tray seen from above: rolled rim, engraved band of roundels, spun-metal sheen."""
    dx, dy = X - cx, Y - cy
    r = np.hypot(dx, dy)
    th = np.arctan2(dy, dx)
    m = np.clip(R - r + 0.5, 0, 1)
    img = shadow(img, m, 14, 20, 18, 0.32)
    img = shadow(img, m, 3, 5, 4, 0.28)
    thL = np.arctan2(LT[1], LT[0])
    aniso = np.exp(-(wrap(th - thL) / 0.36) ** 2) + 0.6 * np.exp(-(wrap(th - thL - np.pi) / 0.32) ** 2)
    rings = 0.5 + 0.5 * np.sin(r * 2.3 + 2.5 * fbm(H, W, 30, 2, seed))
    t = 0.38 + 0.36 * aniso * np.clip(r / R, 0.15, 1) ** 0.5 + 0.035 * (rings - 0.5) + 0.06 * (fbm(H, W, 6, 3, seed + 1) - 0.5) - 0.08 * (dx + dy) / (2 * R)
    rw = 20.0
    q = np.clip((r - (R - rw)) / rw, 0, 1)
    lip = np.sqrt(np.clip(1 - (2 * q - 1) ** 2, 0, 1)) * (r > R - rw)
    nl = normals(blur(lip * 9, 0.7), 1.0)
    lit = np.clip((nl * LT).sum(2), 0, 1)
    t = np.where(r > R - rw, 0.16 + 0.8 * lit, t)
    b0, b1 = R - 74, R - 30
    bm = (b0 + b1) / 2
    per = 2 * np.pi * bm / round(2 * np.pi * bm / 44)
    u = (th * bm / per) % 1.0
    v = (r - bm)
    cxu = (u - 0.5) * per
    dd = np.hypot(cxu, v)
    eng = np.exp(-((dd - 15.5) / 1.1) ** 2)
    ang = np.arctan2(v, cxu)
    pet = 6.5 + 4.5 * np.abs(np.cos(2 * ang))
    eng += np.exp(-((dd - pet) / 0.9) ** 2) * (dd < 12)
    eng += np.exp(-(dd / 1.6) ** 2)
    gx = (((u + 0.5) % 1.0) - 0.5) * per
    eng += np.exp(-((np.abs(gx) * 1.4 + np.abs(v) * 0.55 - 7) / 0.9) ** 2) * (np.abs(v) < 14)
    eng = eng * ((r > b0) & (r < b1))
    for rr in (b0 - 3, b1 + 3, R - rw - 3):
        eng += np.exp(-((r - rr) / 0.9) ** 2)
    # centre rosette: eight engraved petals inside two rings
    rp = 104 * np.abs(np.cos(4 * th)) ** 0.7
    eng += np.exp(-((r - rp) / 1.0) ** 2) * (r < 106) * (r > 8)
    rp2 = 62 * np.abs(np.cos(4 * th + np.pi / 4)) ** 0.7
    eng += np.exp(-((r - rp2) / 1.0) ** 2) * (r < 64) * (r > 6)
    eng += np.exp(-((r - 120) / 1.0) ** 2) + np.exp(-((r - 127) / 1.0) ** 2)
    eng = np.clip(eng, 0, 1) * (r < R - rw)
    col = ramp(np.clip(t - 0.24 * eng, 0, 1), BRASS)
    col = col * (1 + 0.06 * (shift(eng, 1, 1) - eng))[..., None]
    return comp(img, np.clip(col, 0, 1), m), m


def glass(img, X, Y, gx, gy, cam, rb, rr, h, fill, liq, seed, petal_in=None):
    """A gold-rimmed tumbler of rose sharbat seen almost straight down: a sliver of wall on the side facing
    the middle of the picture, the drink deep at the edges and glowing where the light comes through the
    thick base, a window reflection, and a red caustic thrown beside the shadow."""
    camx, camy, hc = cam
    def proj(z):
        k = hc / (hc - z)
        return camx + (gx - camx) * k, camy + (gy - camy) * k, k
    x0, x1 = int(max(0, gx - rr * 1.25 - 40)), int(min(W, gx + rr * 1.25 + 70))
    y0, y1 = int(max(0, gy - rr * 1.25 - 40)), int(min(H, gy + rr * 1.25 + 70))
    if x1 <= x0 or y1 <= y0:
        return img
    sl = (slice(y0, y1), slice(x0, x1))
    Xs, Ys = X[sl], Y[sl]
    body = np.zeros(Xs.shape, F)
    drink = np.zeros(Xs.shape, F)
    for z in np.linspace(0, h, 18):
        px, py, k = proj(z)
        rad = (rb + (rr - rb) * z / h) * k
        body = np.maximum(body, disc(Xs, Ys, px, py, rad))
        if z <= fill:
            drink = np.maximum(drink, disc(Xs, Ys, px, py, rad - 3.0))
    tx, ty, tk = proj(h)
    trad = rr * tk
    lx, ly, lk = proj(fill)
    lrad = (rb + (rr - rb) * fill / h) * lk - 3.0
    bx, by, bk = proj(6)
    top = disc(Xs, Ys, lx, ly, lrad)
    full = np.zeros((H, W), F)
    full[sl] = body
    fd = np.zeros((H, W), F)
    fd[sl] = drink
    img = shadow(img, full, 20, 26, 10, 0.32)
    caus = blur(shift(fd, 15, 19), 6)
    core = blur(shift(disc(X, Y, bx, by, rb * 0.55) * 1.0, 22, 28), 5)
    img = img + ((caus * 0.22 + core * 0.3))[..., None] * np.array(C(liq), F)[None, None, :] * np.array([1.15, 0.45, 0.5], F)
    sub = img[sl].copy()
    dist_t = np.hypot(Xs - tx, Ys - ty)
    wall = sub * (0.93 + 0.05 * np.clip(dist_t / trad, 0, 1))[..., None] + 0.035
    out = comp(sub, np.clip(wall, 0, 1), body)
    c = np.array(C(liq), F)
    dl = np.clip(np.hypot(Xs - lx, Ys - ly) / max(lrad, 1), 0, 1)
    # light from the window passes down through the drink and lights the far side of the glass bottom
    ox, oy = bx - LT[0] * rb * 0.75, by - LT[1] * rb * 0.75
    far = np.exp(-((np.hypot(Xs - ox, Ys - oy) / (rb * 0.9)) ** 2) * 1.6) * 0.85
    deep = c * (0.46 + 0.1 * (1 - dl))[..., None] + far[..., None] * np.clip(c * 0.9 + np.array([0.16, 0.03, 0.06], F), 0, 1) * 0.7
    deep = deep * (1 - 0.3 * dl ** 4)[..., None]
    side = np.clip(drink - top, 0, 1)
    sidec = np.clip(c * 1.1 + 0.02, 0, 1)
    out = comp(out, sidec, side * 0.9)
    out = comp(out, np.clip(deep, 0, 1), top)
    ring_b = np.exp(-((np.hypot(Xs - bx, Ys - by) - rb * 0.8) / 1.6) ** 2) * top
    out = out * (1 - 0.16 * ring_b)[..., None] + ring_b[..., None] * 0.05
    if petal_in is not None:
        pp = Pile()
        pr = rng(seed + 50)
        petal(pp, lx + petal_in[0], ly + petal_in[1], 15, pr.random() * np.pi, '#D9375A', pr)
        out = comp(out, pp.rgb[sl], pp.a[sl])
    # crisp reflection of the window panes on the flat surface of the drink
    wx0, wy0 = lx - lrad * 0.62, ly - lrad * 0.62
    win = np.zeros(Xs.shape, F)
    for (ax, ay, bw, bh) in ((0.0, 0.0, 0.3, 0.2), (0.34, 0.0, 0.3, 0.2), (0.0, 0.24, 0.3, 0.2), (0.34, 0.24, 0.3, 0.2)):
        qx0, qy0 = wx0 + ax * lrad, wy0 + ay * lrad
        win = np.maximum(win, np.clip(1.2 - np.maximum(np.abs(Xs - (qx0 + bw * lrad / 2)) / (bw * lrad / 2), np.abs(Ys - (qy0 + bh * lrad / 2)) / (bh * lrad / 2)) * 1.2, 0, 1) ** 0.5)
    win = blur(win, 0.8) * top * (1 - 0.6 * dl ** 2)
    out = out + (win * 0.2)[..., None]
    men = np.exp(-((np.hypot(Xs - lx, Ys - ly) - lrad + 1.0) / 1.0) ** 2) * top
    out = out + (men * 0.32)[..., None]
    # the empty glass above the drink: clear, with the tray showing through and bright inner edge
    empty = np.clip(body - drink, 0, 1) * (dist_t < trad - 1)
    out = out + (empty * 0.05)[..., None]
    band = np.zeros(Xs.shape, F)
    for z in np.linspace(h - 12, h - 2, 6):
        px, py, k = proj(z)
        band = np.maximum(band, disc(Xs, Ys, px, py, (rb + (rr - rb) * z / h) * k))
    band = np.clip(band - disc(Xs, Ys, tx, ty, trad - 5.0), 0, 1)
    fb = np.zeros((H, W), F)
    fb[sl] = band
    grgb, ga = gold_render(fb, width=2, seed=seed, palette=PAL['gold'], rough=0.2)
    out = comp(out, grgb[sl], ga[sl])
    rim = np.exp(-((dist_t - trad + 0.8) / 0.9) ** 2)
    out = out + (rim * 0.45)[..., None]
    ang = np.arctan2(Ys - ty, Xs - tx)
    thL = np.arctan2(LT[1], LT[0])
    glint = (np.exp(-(wrap(ang - thL) / 0.16) ** 2) * 0.55 + np.exp(-(wrap(ang - thL - np.pi) / 0.12) ** 2) * 0.25) * np.exp(-((dist_t - trad + 2.5) / 1.6) ** 2)
    out = out + glint[..., None]
    img[sl] = np.clip(out, 0, 1)
    return img


def d_sharbat():
    X, Y = grid(H, W)
    r = rng(8101)
    # ---- ivory cotton tablecloth in soft window light
    img = linen('#FBF7EF', 8102, 0.045)
    img = img * (1.03 - 0.06 * sstep(0, 1700, X * 0.35 + Y * 0.9))[..., None]
    # soft shadow of an olive branch in the window, falling across the top corner
    def branch(d, s):
        stem = bez3((930, -30), (760, 60), (640, 170), (500, 196), 60)
        line(d, s, stem, 4)
        for i in range(4, len(stem) - 2, 4):
            (x0, y0), (x1, y1) = stem[i], stem[i + 1]
            ta = np.arctan2(y1 - y0, x1 - x0)
            for sg in (-1, 1):
                a = ta + sg * (0.75 + 0.15 * r.random())
                L = 70 + 30 * r.random()
                d.polygon(P(leaf_pts(x0, y0, x0 + np.cos(a) * L, y0 + np.sin(a) * L, 9 + 3 * r.random(), 14), s), fill=255)
    sh = blur(M(branch), 7)
    img = img * (1 - 0.12 * sh)[..., None]

    CX, CY, RT = 450, 1532, 404
    # ---- the crochet doily under the tray: white cotton thread, standing a little proud of the cloth
    dm = doily_mask(CX, CY, RT)
    WARM = (0.32, 0.22, 0.14)
    img = shadow(img, dm, 3, 4, 2.2, 0.4, WARM)
    img = shadow(img, dm, 1, 1, 0.8, 0.22, WARM)
    hgt = blur(dm, 1.1)
    nd = normals(hgt, 4.0)
    lit = np.clip((nd * LT).sum(2), 0, 1)
    thread = np.zeros((H, W, 3), F) + C('#FFFFFF')
    twist = 0.5 + 0.5 * np.sin((X * 0.9 + Y * 0.9) * 1.3)
    thread = thread * (0.8 + 0.24 * lit - 0.05 * twist)[..., None] * (1 - 0.04 * (fbm(H, W, 200, 2, 8103) - 0.5))[..., None]
    img = comp(img, np.clip(thread, 0, 1), dm)

    # ---- the brass tray
    img, tray = brass_tray(img, X, Y, CX, CY, RT, 8104)

    # ---- rose petals that fell on the tray before the glasses
    pl = Pile()
    for (px, py) in ((300, 1452), (600, 1440), (412, 1372), (708, 1520), (186, 1530), (540, 1560)):
        for _ in range(2):
            petal(pl, px + r.normal() * 10, py + r.normal() * 8, 15 + 4 * r.random(), r.random() * np.pi, ('#C61F45', '#D93A5C', '#B5173A')[r.integers(0, 3)], r)
    img = shadow(img, pl.a, 2, 4, 3, 0.3)
    img = comp(img, np.clip(pl.rgb, 0, 1), pl.a)

    # ---- glasses of rose sharbat
    cam = (450, 820, 5200)
    spots = [(200, 1392), (330, 1278), (482, 1240), (632, 1292), (750, 1402), (466, 1440), (300, 1562), (636, 1566)]
    for i, (gx, gy) in enumerate(spots):
        jx, jy = r.normal() * 4, r.normal() * 4
        img = glass(img, X, Y, gx + jx, gy + jy, cam, 33, 56, 150, 96 + 10 * r.random(), '#A90D2A', 8110 + i, petal_in=(8, 6) if i == 2 else None)

    # ---- two red roses and loose petals on the cloth around the doily
    img = draw_rose(img, X, Y, 132, 1128, 62, '#C21D3F', 8120, 0.4)
    img = draw_rose(img, X, Y, 790, 1150, 52, '#D23557', 8121, 1.3)
    pl = Pile()
    for (px, py, n) in ((214, 1062, 2), (700, 1072, 2), (96, 1010, 1), (836, 1040, 1), (232, 104, 1), (842, 222, 2), (110, 236, 1), (640, 66, 1)):
        for _ in range(n):
            petal(pl, px + r.normal() * 14, py + r.normal() * 10, 15 + 5 * r.random(), r.random() * np.pi, ('#C61F45', '#D93A5C', '#E46A82')[r.integers(0, 3)], r)
    img = shadow(img, pl.a, 3, 5, 4, 0.28)
    img = comp(img, np.clip(pl.rgb, 0, 1), pl.a)

    # ---- sugared almonds (mlabbes) scattered by the roses
    al = Pile()
    for (px, py, col) in ((214, 1150, '#FBF6EE'), (236, 1128, '#F5D3DA'), (196, 1176, '#FBF6EE'), (700, 1160, '#FBF6EE'), (676, 1186, '#D8E6F2'), (722, 1190, '#F5D3DA'), (660, 1150, '#FBF6EE')):
        al.add(px + r.normal() * 3, py + r.normal() * 3, 13.5, 9.5, r.random() * np.pi, col, hs=0.9, gloss=0.35, pw=30)
    img = shadow(img, al.a, 3, 5, 3, 0.3)
    img = comp(img, np.clip(al.rgb, 0, 1), al.a)

    # ---- the two wedding bands, hers in gold and his in silver, set down by the window
    for (cx, cy, ro, bw, pal, sd) in ((430, 84, 27, 7.0, 'gold', 8130), (472, 98, 31, 8.0, 'silver', 8131)):
        band = np.clip(disc(X, Y, cx, cy, ro) - disc(X, Y, cx, cy, ro - bw), 0, 1)
        img = shadow(img, band, 6, 8, 4, 0.34, (0.3, 0.2, 0.12))
        img = foil(img, band, pal, width=3, seed=sd, sh=None, rough=0.15)
        rr_ = np.hypot(X - cx, Y - cy)
        th_ = np.arctan2(Y - cy, X - cx)
        gl = np.exp(-((rr_ - (ro - bw / 2)) / (bw * 0.22)) ** 2) * np.exp(-(wrap(th_ - np.arctan2(LT[1], LT[0])) / 0.5) ** 2) * band
        img = img + (gl * 0.35)[..., None]
    return finish(img, 0.1, 0.008, 8190)


# ------------------------------------------------------------------ Emirati: a falcon's flight feather cut into a quill with a gold nib, for graduates
def curve_frame(pts):
    """Arc length, unit tangents and normals of a dense polyline."""
    p = np.asarray(pts, F)
    seg = np.diff(p, axis=0)
    ln = np.hypot(seg[:, 0], seg[:, 1])
    S = np.concatenate([[0], np.cumsum(ln)]).astype(F)
    t = np.vstack([seg, seg[-1:]])
    t = t / np.maximum(np.hypot(t[:, 0], t[:, 1]), 1e-6)[:, None]
    n = np.stack([-t[:, 1], t[:, 0]], 1)
    return p, S, t, n


def curve_coords(pts, X, Y, box):
    """For pixels inside box: arc length of the nearest curve point (s) and signed distance (d)."""
    from scipy.spatial import cKDTree
    p, S, t, n = curve_frame(pts)
    x0, y0, x1, y1 = box
    xs, ys = X[y0:y1, x0:x1], Y[y0:y1, x0:x1]
    q = np.stack([xs.ravel(), ys.ravel()], 1)
    dist, idx = cKDTree(p).query(q)
    v = q - p[idx]
    d = (v * n[idx]).sum(1)
    along = (v * t[idx]).sum(1)
    s = S[idx] + np.where((idx == 0) | (idx == len(p) - 1), along, 0)
    return s.reshape(xs.shape).astype(F), d.reshape(xs.shape).astype(F), S[-1]


def d_reesha():
    X, Y = grid(H, W)
    r = rng(8201)
    # ---- deep ink-teal paper, lit softly from the top left
    img = vgrad([(0.0, '#123241'), (0.55, '#0D2633'), (1.0, '#0A1B25')])
    img = img * (1 + 0.035 * (fbm(H, W, 5, 4, 8202) - 0.5))[..., None]
    fib = blur_xy(fbm(H, W, 160, 2, 8203), 3, 0.6)
    img = img * (1 + 0.04 * (norm01(fib) - 0.5))[..., None]
    img = glow(img, 330, 330, 420, '#2F6A78', 0.22)
    img = glow(img, 450, 1250, 520, '#163E4C', 0.12)

    # ---- the feather: rachis from the nib end (lower left) to the tip (upper right)
    rach = bez3((176, 676), (372, 580), (612, 352), (832, 86), 2400)
    box = (0, 0, W, 820)
    s, d, L = curve_coords(rach, X, Y, box)
    t = s / L
    T0 = 0.26                                   # where the vanes begin
    ALPHA = 1.75                                # barbs lean towards the tip (cot of the barb angle)
    u = s - np.abs(d) * ALPHA - 0.0016 * d * d * np.sign(d) * 0  # barb origin along the rachis
    tu = u / L
    xv = np.clip((tu - T0) / (1 - T0), 0, 1)
    rise_in = np.sin(np.pi / 2 * np.clip(xv / 0.2, 0, 1)) ** 0.8
    rise_out = np.sin(np.pi / 2 * np.clip(xv / 0.12, 0, 1)) ** 0.8
    w_in = 80.0 * rise_in * (0.86 + 0.14 * np.sin(np.pi * np.clip(xv * 0.9, 0, 1))) * np.sqrt(np.clip(1 - xv ** 2.4, 0, 1))
    w_out = 27.0 * rise_out * (1 - 0.3 * xv) * np.sqrt(np.clip(1 - xv ** 3.0, 0, 1))
    wide = d > 0
    wv = np.where(wide, w_in, w_out)
    rag = 1 + 0.06 * (fbm(H, W, 90, 2, 8204)[0:820] - 0.5) * 2
    edge = np.abs(d) - wv * rag
    vane = sstep(1.2, -1.2, edge) * (tu > T0 - 0.004) * (tu < 1.0)
    # splits where the barbs have come unzipped: thin at the root, opening towards the edge
    for (sk, fk, side) in ((0.37, 0.5, 1), (0.45, 0.62, -1), (0.53, 0.35, 1), (0.6, 0.55, 1), (0.69, 0.45, -1), (0.77, 0.6, 1), (0.86, 0.4, 1)):
        rel = np.clip((np.abs(d) - fk * wv) / np.maximum(wv * (1 - fk), 1), 0, 1)
        gw = 0.4 + 4.2 * rel ** 1.3
        gap = sstep(gw + 0.8, gw - 0.4, np.abs(u - sk * L)) * (np.sign(d) == side) * (np.abs(d) > fk * wv)
        vane = vane * (1 - gap)
    jit = fbm(H, W, 220, 2, 8208)[0:820]
    barb = 0.5 + 0.5 * np.cos(2 * np.pi * (u + 1.4 * jit) / 2.7)
    barbule = 0.5 + 0.5 * np.cos(2 * np.pi * u / 1.35 + np.abs(d) * 0.9)
    wob = 9 * fbm(H, W, 10, 2, 8205)[0:820]
    bar_s = s + np.abs(d) * 0.35 + wob
    ph = (bar_s / 70.0) % 1.0
    bars = sstep(0.0, 0.05, ph) * sstep(0.44, 0.38, ph)
    bar_edge = np.exp(-((ph - 0.41) / 0.03) ** 2) * 0.25
    bars = bars * (0.55 + 0.45 * sstep(0.15, 0.9, np.clip(np.abs(d) / np.maximum(wv, 1), 0, 1))) * (0.75 + 0.25 * sstep(T0 + 0.1, 0.7, tu))
    tipdark = sstep(0.9, 0.99, tu)
    rufous = np.array(C('#CFAE84'), F)
    light = np.array(C('#E6D7BD'), F)
    dark = np.array(C('#6B4B31'), F)
    base_c = mix_c(rufous, light, sstep(T0, 0.6, tu))
    col = base_c * (1 - bars * 0.72)[..., None] + dark[None, None, :] * (bars * 0.72)[..., None]
    col = col * (1 - 0.3 * tipdark - bar_edge)[..., None]
    across = np.clip(np.abs(d) / np.maximum(wv, 1), 0, 1)
    shade = 0.84 + 0.18 * (1 - across) - 0.16 * barb + 0.06 * barbule + 0.07 * np.sign(d) * (1 - across)
    col = col * shade[..., None]
    sheen = np.exp(-((across - 0.35) / 0.25) ** 2) * (d < 0) * 0.07
    col = col + sheen[..., None]
    # barb tips fray the outline a little
    vane = vane * (1 - 0.6 * sstep(0.86, 1.0, across) * (barb < 0.45))
    vm = np.zeros((H, W), F)
    vm[0:820] = vane
    vc = np.zeros((H, W, 3), F)
    vc[0:820] = np.clip(col, 0, 1)
    img = shadow(img, vm, 16, 24, 14, 0.45)
    img = comp(img, vc, vm)

    # ---- rachis and the bare quill, a tapering ivory tube
    tcl = np.clip(t, 0, 1)
    tube_w = np.where(tcl < T0, 10.0 - 1.5 * tcl / T0, 7.5 * np.clip(1 - (tcl - T0) / (1 - T0), 0, 1) ** 0.8 + 1.0)
    tq_raw = np.abs(d) / np.maximum(tube_w / 2, 0.5)
    tq = np.clip(tq_raw, 0, 1)
    tube = sstep(1.08, 0.92, tq_raw) * (s > -2) * (s < L)
    nz = np.sqrt(np.clip(1 - tq ** 2, 0, 1))
    lit = np.clip(0.55 + 0.45 * nz - 0.3 * np.sign(d) * tq, 0, 1.2)
    horn = np.where((t < T0)[..., None], np.array(C('#E8DDC8'), F), np.array(C('#F3EBDD'), F))
    tc = horn * lit[..., None]
    tc = tc + (np.exp(-((d + tube_w * 0.18) / 0.9) ** 2) * 0.25)[..., None]
    tm = np.zeros((H, W), F)
    tm[0:820] = tube
    tcf = np.zeros((H, W, 3), F)
    tcf[0:820] = np.clip(tc, 0, 1)
    img = shadow(img, tm, 8, 12, 6, 0.4)
    img = comp(img, tcf, tm)

    # ---- gold nib: ferrule round the quill and a pointed nib with its slit and breather hole
    p, S, tt, nn = curve_frame(rach)
    ax, ay = -tt[0]
    px0, py0 = p[0]
    nx_, ny_ = -ay, ax
    def at(a, w):
        return (px0 + ax * a + nx_ * w, py0 + ay * a + ny_ * w)
    nib = [at(-4, 9.5), at(14, 10.5)] + [at(14 + 72 * f, 10.5 * (1 - f ** 1.25)) for f in np.linspace(0, 1, 20)] + [at(14 + 72 * f, -10.5 * (1 - f ** 1.25)) for f in np.linspace(1, 0, 20)] + [at(14, -10.5), at(-4, -9.5)]
    nm = poly(nib)
    fer = poly([at(-18, 7.5), at(-2, 7.8), at(-2, -7.8), at(-18, -7.5)])
    hole = M(lambda dd, sc: ellipse(dd, sc, *at(44, 0), 2.6, 2.6, fill=255))
    slit = M(lambda dd, sc: line(dd, sc, [at(44, 0), at(87, 0)], 1.3))
    gm = np.clip(nm + fer, 0, 1) * (1 - hole) * (1 - slit)
    img = shadow(img, gm, 6, 10, 5, 0.45)
    img = foil(img, gm, 'gold', width=4, seed=8206, sh=None, rough=0.25)
    img = img * (1 - 0.35 * M(lambda dd, sc: line(dd, sc, [at(-2, 9), at(-2, -9)], 1.2)))[..., None]
    tipx, tipy = at(88, 0)

    # ---- the gold flourish the nib has just written
    path = smooth_curve([(tipx, tipy), (tipx + 10, tipy + 34), (128, 776), (196, 808), (300, 806), (430, 770), (560, 730), (668, 716), (748, 734), (782, 768), (766, 800), (730, 800), (718, 772), (740, 752)], 560)
    def stroke(dd, sc):
        pts = np.array(path)
        n_ = len(pts)
        for i in range(n_ - 1):
            (x0_, y0_), (x1_, y1_) = pts[i], pts[i + 1]
            a = np.arctan2(y1_ - y0_, x1_ - x0_)
            f = i / (n_ - 1)
            env = min(1.0, f / 0.05) * (1 - sstep(0.9, 1.0, f) * 0.5)
            w = 1.1 + (2.2 + 9.0 * abs(np.sin(a)) ** 1.4) * env * (0.6 + 0.4 * np.sin(np.pi * f) ** 0.5)
            dd.ellipse([(x1_ - w / 2) * sc, (y1_ - w / 2) * sc, (x1_ + w / 2) * sc, (y1_ + w / 2) * sc], fill=255)
        ex, ey = pts[-1]
        dd.ellipse([(ex - 5.5) * sc, (ey - 5.5) * sc, (ex + 5.5) * sc, (ey + 5.5) * sc], fill=255)
    fl = M(stroke)
    img = shadow(img, fl, 2, 3, 2, 0.35)
    img = foil(img, fl, 'gold', width=2, seed=8207, sh=None, rough=0.2)

    # ---- the falcon itself, small and high, gliding up towards the light
    def falcon(dd, sc):
        fx, fy, k_, rot = 322, 232, 0.8, 0.72
        ca, sa = np.cos(rot), np.sin(rot)
        def T(x, y):
            return (fx + (x * ca - y * sa) * k_, fy + (x * sa + y * ca) * k_)
        body = [T(8.5 * np.sin(a_), 29 * np.cos(a_) - 1) for a_ in np.linspace(0, 2 * np.pi, 40)]
        dd.polygon(P(body, sc), fill=255)
        ellipse(dd, sc, *T(0, -29), 7.5 * k_, 7.5 * k_, fill=255)
        dd.polygon(P([T(-2.5, -35), T(0, -41), T(2.5, -35)], sc), fill=255)
        tail = [T(-6, 18), T(-12, 60), T(-6, 64), T(0, 65), T(6, 64), T(12, 60), T(6, 18)]
        dd.polygon(P(tail, sc), fill=255)
        for sg in (-1, 1):
            lead = bez((sg * 6, -12), (sg * 34, -20), (sg * 64, -17), 14) + bez((sg * 64, -17), (sg * 102, -2), (sg * 142, 22), 16)[1:]
            trail = bez((sg * 142, 22), (sg * 104, 18), (sg * 66, 20), 14) + bez((sg * 66, 20), (sg * 34, 26), (sg * 6, 14), 14)[1:]
            dd.polygon(P([T(x, y) for x, y in lead + trail], sc), fill=255)
    fal = M(falcon)
    img = shadow(img, fal, 5, 9, 6, 0.3)
    img = foil(img, fal, 'gold', width=2, seed=8209, sh=None, rough=0.2)

    # ---- a few flecks of gold leaf drifting in the light
    for (cx, cy, rr_) in ((612, 470, 3.2), (700, 420, 2.2), (520, 120, 2.6), (300, 170, 1.8), (770, 610, 2.4), (150, 520, 1.6), (120, 1450, 2.2), (790, 1380, 2.8), (690, 1500, 1.8)):
        g = M(lambda dd, sc, cx=cx, cy=cy, rr_=rr_: dd.polygon(P(star_points(cx, cy, rr_ * 2.2, 4, 0.3, r.random()), sc), fill=255))
        img = foil(img, g, 'gold', width=1, seed=int(cx), sh=None)
    return finish(img, 0.22, 0.01, 8290)


# ------------------------------------------------------------------ Saudi: Najd lavender (khuzama) after the rains, in loose watercolour
class Wash:
    """Transparent watercolour glazes on cold-press paper: pigment pools at the edges, settles in the
    paper's tooth and dries with soft blooms."""

    def __init__(self, img, seed):
        self.img = img
        self.tooth = norm01(fbm(H, W, 260, 2, seed) * 0.6 + fbm(H, W, 90, 2, seed + 1) * 0.4)
        self.bloom = fbm(H, W, 26, 3, seed + 2)
        self.r = rng(seed + 3)

    def glaze(self, sl, dens, col):
        c = np.array(C(col), F)
        d = np.clip(dens * (0.78 + 0.44 * self.tooth[sl]) * (0.82 + 0.36 * self.bloom[sl]), 0, 1)
        self.img[sl] = self.img[sl] * (1 - d[..., None] * (1 - c)[None, None, :])

    def dab(self, cx, cy, rx, ry, ang, col, dens=0.75, wob=0.22, edge=1.0):
        R = max(rx, ry) * (1.4 + wob) + 4
        x0, x1 = int(max(0, cx - R)), int(min(W, cx + R))
        y0, y1 = int(max(0, cy - R)), int(min(H, cy + R))
        if x1 <= x0 or y1 <= y0:
            return
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(F)
        dx, dy = xx - cx, yy - cy
        ca, sa = np.cos(ang), np.sin(ang)
        u, v = dx * ca + dy * sa, -dx * sa + dy * ca
        th = np.arctan2(v / ry, u / rx)
        ph = self.r.random(4) * 2 * np.pi
        rr = 1 + wob * (np.sin(2 * th + ph[0]) * 0.5 + np.sin(3 * th + ph[1]) * 0.33 + np.sin(5 * th + ph[2]) * 0.2 + np.sin(7 * th + ph[3]) * 0.12)
        e = np.sqrt((u / rx) ** 2 + (v / ry) ** 2) / rr
        mn = min(rx, ry)
        m = np.clip((1 - e) * mn * 0.7 + 0.5, 0, 1)
        rim = np.exp(-(((1 - e) * mn) / 1.5) ** 2) * (e < 1.06)
        self.glaze((slice(y0, y1), slice(x0, x1)), dens * (0.5 * m + 0.75 * rim * edge), col)

    def mask(self, m, col, dens=0.7, edge=1.0, soft=0.0):
        ys, xs = np.where(m > 0.01)
        if not len(ys):
            return
        y0, y1, x0, x1 = max(0, ys.min() - 4), min(H, ys.max() + 5), max(0, xs.min() - 4), min(W, xs.max() + 5)
        sl = (slice(y0, y1), slice(x0, x1))
        mm = blur(m, soft)[sl] if soft else m[sl]
        rim = np.clip(mm - blur(mm, 2.2), 0, 1) * 2.2
        self.glaze(sl, dens * (0.55 * mm + 0.8 * rim * edge), col)


def khuzama_spike(wc, x0, y0, ang, L, seed, scale=1.0, cols=('#8467C2', '#A893DA', '#6A4FA6', '#B9A6E4')):
    """One lavender stem: a gently bowed stalk, a few narrow leaves low down and whorls of florets that
    crowd together towards the top and thin out to buds at the tip."""
    r = rng(seed)
    bend = r.normal() * 0.18
    pts = []
    for i in range(41):
        f = i / 40
        a = ang + bend * f
        if i == 0:
            pts.append((x0, y0))
        else:
            px, py = pts[-1]
            pts.append((px + np.cos(a) * L / 40, py + np.sin(a) * L / 40))
    stem = M(lambda d, s: line(d, s, pts[:36], 2.6 * scale))
    wc.mask(stem, '#7F9B78', 0.75)
    for k in range(2):
        i = int(10 + k * 6 + r.integers(0, 4))
        px, py = pts[i]
        a = ang + bend * i / 40 + (0.5 + 0.25 * r.random()) * (1 if (k + seed) % 2 else -1)
        ln = (70 + 40 * r.random()) * scale
        lm = M(lambda d, s, px=px, py=py, a=a, ln=ln: d.polygon(P(leaf_pts(px, py, px + np.cos(a) * ln, py + np.sin(a) * ln, 5.5 * scale, 12), s), fill=255))
        wc.mask(lm, ('#8DA889', '#7E9C82')[k % 2], 0.7)
    n = int(34 * scale + 12)
    for j in range(n):
        f = j / (n - 1)
        i = int(22 + 18 * f)
        px, py = pts[min(i, 40)]
        a = ang + bend * i / 40
        nx_, ny_ = -np.sin(a), np.cos(a)
        rad = (8.2 - 4.4 * f) * scale
        side = (1 if j % 2 else -1) * (0.35 + 0.65 * r.random())
        cx = px + nx_ * side * rad * 0.9 + r.normal() * 1.2
        cy = py + ny_ * side * rad * 0.9 + r.normal() * 1.2
        col = cols[r.integers(0, 4)] if f < 0.85 else cols[2]
        wc.dab(cx, cy, rad * (1.05 + 0.25 * r.random()), rad * (0.72 + 0.22 * r.random()), r.random() * np.pi, col, 0.5 + 0.28 * r.random())
    tx, ty = pts[-1]
    wc.dab(tx, ty, 3.6 * scale, 2.4 * scale, ang, cols[2], 0.8)
    return pts


def daisy(wc, cx, cy, R, seed, rot=0.0):
    """Chamomile in watercolour: white petals left as paper, picked out by a cool shadow, and a yellow eye."""
    r = rng(seed)
    n = 13
    for k in range(n):
        a = rot + k * 2 * np.pi / n + r.normal() * 0.06
        px, py = cx + np.cos(a) * R * 0.62, cy + np.sin(a) * R * 0.62
        wc.dab(px, py, R * 0.46, R * 0.15, a, '#D7D3E8', 0.32, wob=0.1, edge=1.6)
    wc.dab(cx, cy, R * 0.3, R * 0.3, 0, '#EDB735', 0.85, wob=0.12)
    wc.dab(cx + R * 0.06, cy + R * 0.08, R * 0.16, R * 0.16, 0, '#C98A1E', 0.5, wob=0.1)


def d_khuzama():
    X, Y = grid(H, W)
    r = rng(8301)
    paper = np.zeros((H, W, 3), F) + C('#FCFAF5')
    tooth = fbm(H, W, 260, 2, 8302)
    paper = paper * (1 - 0.03 * (tooth - 0.5) - 0.01 * (fbm(H, W, 60, 2, 8303) - 0.5))[..., None]
    wc = Wash(paper, 8304)
    # soft, wet-into-wet washes behind each bunch
    for (cx, cy, rx, ry, col, dn, sd) in ((140, 1430, 380, 280, '#E2D6F2', 0.6, 1), (400, 1610, 320, 180, '#DFEAD8', 0.55, 2), (820, 170, 280, 220, '#E2D6F2', 0.55, 3), (900, 40, 220, 150, '#DFEAD8', 0.5, 4)):
        bl = blur(np.clip(1 - np.hypot((X - cx) / rx, (Y - cy) / ry) + 0.25 * (fbm(H, W, 6, 3, 8305 + sd) - 0.5), 0, 1) ** 0.6, 10)
        wc.mask(bl, col, dn, edge=0.25)

    # ---- the big bunch rising from the bottom left
    bx, by = 70, 1730
    angs = np.linspace(-1.5, -0.36, 13)
    lens = [600, 700, 650, 760, 620, 720, 600, 660, 560, 600, 520, 470, 430]
    order = [0, 12, 2, 10, 4, 8, 6, 1, 11, 3, 9, 5, 7]
    for i in order:
        a, L = angs[i], lens[i]
        khuzama_spike(wc, 10 + 170 * (i / 12) + r.normal() * 14, by, a + r.normal() * 0.04, L * 0.86, 8310 + i, scale=1.18 if i % 3 else 1.3)
    daisy(wc, 250, 1330, 36, 8320, 0.3)
    daisy(wc, 118, 1200, 28, 8321, 1.1)
    daisy(wc, 420, 1452, 30, 8322, 0.7)
    daisy(wc, 560, 1560, 26, 8323, 1.7)

    # ---- a smaller spray dipping in from the top right
    tx, ty = 960, -70
    for i, (a, L) in enumerate(zip(np.linspace(1.86, 2.92, 8), (430, 520, 470, 540, 460, 400, 380, 330))):
        khuzama_spike(wc, tx + r.normal() * 24, ty, a + r.normal() * 0.04, L * 0.8, 8340 + i, scale=1.0)
    daisy(wc, 668, 160, 26, 8350, 0.2)
    daisy(wc, 790, 300, 22, 8351, 0.9)

    # ---- a few drops flicked from the brush
    for (cx, cy, rr_, col) in ((640, 1340, 4.5, '#8B70C4'), (690, 1300, 2.6, '#8B70C4'), (600, 1390, 3.2, '#9DB596'), (735, 1262, 2.0, '#8B70C4'), (300, 300, 3.0, '#8B70C4'), (262, 270, 1.8, '#9DB596'), (420, 230, 2.4, '#8B70C4'), (820, 1480, 3.6, '#8B70C4'), (780, 1530, 2.2, '#9DB596')):
        wc.dab(cx, cy, rr_, rr_, 0, col, 0.75, wob=0.15)
    img = wc.img
    return finish(img, 0.025, 0.005, 8390)
