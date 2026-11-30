"""Invitation backgrounds, part G: Nubian woven plates, Gulf bisht with zari, Sebou brass mortar flat-lay."""
import numpy as np
import cv2
from kit import *  # noqa: F401,F403
from kit import shadow, shift, PAL, BRASS, H, W, C, F, P, M, rgba, foil, paint, layer, vgrad, glow, plaster, linen, star_points, ellipse, line, bez, bez3, leaf_pts, emboss, finish, fbm, blur, grain, comp, gold_render, grid, rng, warp, smooth, hexc, normals, lambert, spec, ramp, norm01


def sstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def path_frame(pts):
    """Points along a polyline -> (points, unit tangents, unit normals, arc length)."""
    p = np.array(pts, F)
    d = np.gradient(p, axis=0)
    t = d / np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-6)
    n = np.stack([-t[:, 1], t[:, 0]], 1)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    return p, t, n, s


def resample(pts, step):
    p, _, _, s = path_frame(pts)
    q = np.arange(0, s[-1], step)
    return np.stack([np.interp(q, s, p[:, 0]), np.interp(q, s, p[:, 1])], 1)


# ------------------------------------------------------------------ Nubian woven plates
NUBA = {'mag': '#C8326E', 'ora': '#E8892A', 'yel': '#E9B93A', 'grn': '#3E9A5C', 'pur': '#6A3E98', 'tur': '#2A9DA0', 'red': '#C0392B', 'straw': '#D8BC84', 'cream': '#F1E3C2'}


def woven_plate(cx, cy, R, rings, seed, ss=2):
    """A coiled, dyed palm-frond plate seen straight on. Returns rgb, alpha on the full canvas."""
    x0, x1 = int(max(0, np.floor(cx - R - 3))), int(min(W, np.ceil(cx + R + 3)))
    y0, y1 = int(max(0, np.floor(cy - R - 3))), int(min(H, np.ceil(cy + R + 3)))
    hh, ww = (y1 - y0) * ss, (x1 - x0) * ss
    yy, xx = np.mgrid[0:hh, 0:ww].astype(F)
    dx, dy = (xx + 0.5) / ss + x0 - cx, (yy + 0.5) / ss + y0 - cy
    r = np.hypot(dx, dy)
    t = r / R
    u = (np.arctan2(dy, dx) / (2 * np.pi)) % 1.0
    col = np.zeros((hh, ww, 3), F) + C(NUBA['straw'])
    K = lambda k: C(NUBA.get(k, k))
    for ring in rings:
        r0, r1, kind, *a = ring
        m = (t >= r0) & (t < r1)
        s = np.clip((t - r0) / (r1 - r0), 0, 1)
        if kind == 'solid':
            col[m] = K(a[0])
        elif kind in ('teeth', 'teeth_in'):
            n, c1, c2 = a
            f = (u * n) % 1
            tri = 1 - np.abs(2 * f - 1)
            ss_ = s if kind == 'teeth' else 1 - s
            pick = ss_ < tri * 0.96
            col[m & pick] = K(c1)
            col[m & ~pick] = K(c2)
        elif kind == 'check':
            n, c1, c2 = a
            pick = (np.floor(u * n) % 2) == 0
            col[m & pick] = K(c1)
            col[m & ~pick] = K(c2)
        elif kind == 'stripes':
            n, cs = a
            idx = np.floor(u * n).astype(int) % len(cs)
            for i, c in enumerate(cs):
                col[m & (idx == i)] = K(c)
        elif kind == 'diamond':
            n, c1, c2 = a
            f = (u * n) % 1
            pick = np.abs(2 * f - 1) + np.abs(2 * s - 1) < 0.92
            col[m & pick] = K(c1)
            col[m & ~pick] = K(c2)
        elif kind == 'zig':
            n, c1, c2 = a
            f = (u * n) % 1
            tri = 1 - np.abs(2 * f - 1)
            pick = np.abs(s - (0.18 + 0.64 * tri)) < 0.2
            col[m & pick] = K(c1)
            col[m & ~pick] = K(c2)
        elif kind == 'star':
            n, c1, c2 = a
            f = (u * n) % 1
            tri = 1 - np.abs(2 * f - 1)
            pick = s < 0.45 + 0.55 * tri
            col[m & pick] = K(c1)
            col[m & ~pick] = K(c2)
    # coils, wrapping stitches and per-coil variation
    cp = 6.2
    ridge = 0.5 + 0.5 * np.cos(2 * np.pi * r / cp)
    k = np.floor(r / cp)
    jit = (np.sin(k * 12.9898 + seed * 7.13) * 43758.5453) % 1.0
    circ = 2 * np.pi * np.maximum(r, 1)
    stitch = 0.5 + 0.5 * np.cos(2 * np.pi * (u * circ / 4.2 + r / cp * 0.55 + jit))
    lum = 0.78 + 0.16 * ridge + 0.09 * stitch * (0.4 + 0.6 * ridge) + 0.05 * (jit - 0.5)
    # shallow dish: dark inner wall towards the light, bright rim facing it
    L = np.array([-0.62, -0.78], F)
    cosl = (dx * L[0] + dy * L[1]) / np.maximum(r, 1)
    s_in = sstep(0.3, 0.9, t) * (1 - sstep(0.9, 0.95, t))
    s_rim = np.exp(-((t - 0.965) / 0.035) ** 2)
    lum = lum * (1 - 0.13 * s_in * cosl + 0.2 * s_rim * cosl)
    col = col * lum[..., None]
    a = np.clip((R - r) * 1.2 / 1 + 0.5, 0, 1).astype(F)
    col = cv2.resize(col, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA)
    a = cv2.resize(a, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA)
    rgb = np.zeros((H, W, 3), F)
    al = np.zeros((H, W), F)
    rgb[y0:y1, x0:x1] = col
    al[y0:y1, x0:x1] = a
    return np.clip(rgb, 0, 1), al


def limewash(base, seed, amt=0.06):
    """Soft lime-washed wall: cloudy, brushed, no pits."""
    img = np.zeros((H, W, 3), F) + C(base)
    clouds = fbm(H, W, 3, 5, seed)
    k = 45
    kern = np.zeros((k, k), F)
    cv2.line(kern, (0, k // 2 + 5), (k - 1, k // 2 - 5), 1.0, 1)
    kern /= kern.sum()
    strokes = cv2.filter2D(fbm(H, W, 26, 3, seed + 1), -1, kern)
    lum = 1 + amt * (clouds - 0.5) * 2 + amt * 0.45 * (norm01(strokes) - 0.5)
    img = img * lum[..., None]
    return np.clip(img + grain(H, W, 0.016, seed + 3)[..., None], 0, 1)


def d_nuba():
    img = limewash('B3DAE5', 401, 0.07)
    img = glow(img, 900, -120, 820, 'FFF4D8', 0.26)
    rim = ('solid', 'straw')
    plates = [
        (450, 292, 160, [(0, 0.13, 'star', 8, 'yel', 'mag'), (0.13, 0.2, 'solid', 'ora'), (0.2, 0.38, 'teeth', 16, 'grn', 'yel'), (0.38, 0.44, 'solid', 'mag'),
                          (0.44, 0.62, 'diamond', 18, 'ora', 'pur'), (0.62, 0.67, 'solid', 'straw'), (0.67, 0.86, 'teeth', 26, 'mag', 'cream'), (0.86, 0.93, 'solid', 'grn'), (0.93, 1.01) + rim]),
        (170, 190, 105, [(0, 0.2, 'solid', 'ora'), (0.2, 0.45, 'check', 12, 'tur', 'cream'), (0.45, 0.55, 'solid', 'mag'), (0.55, 0.83, 'teeth_in', 18, 'ora', 'cream'), (0.83, 0.92, 'solid', 'pur'), (0.92, 1.01) + rim]),
        (735, 200, 112, [(0, 0.16, 'solid', 'grn'), (0.16, 0.5, 'stripes', 12, ['mag', 'yel', 'grn', 'ora']), (0.5, 0.57, 'solid', 'cream'), (0.57, 0.84, 'zig', 14, 'red', 'cream'), (0.84, 0.92, 'solid', 'red'), (0.92, 1.01) + rim]),
        (205, 432, 72, [(0, 0.3, 'solid', 'yel'), (0.3, 0.8, 'teeth', 12, 'mag', 'cream'), (0.8, 0.9, 'solid', 'grn'), (0.9, 1.01) + rim]),
        (705, 442, 80, [(0, 0.34, 'star', 6, 'yel', 'pur'), (0.34, 0.84, 'diamond', 12, 'yel', 'mag'), (0.84, 0.91, 'solid', 'ora'), (0.91, 1.01) + rim]),
        (18, 560, 64, [(0, 0.4, 'solid', 'tur'), (0.4, 0.85, 'teeth', 10, 'yel', 'tur'), (0.85, 1.01) + rim]),
        (890, 590, 58, [(0, 0.35, 'solid', 'mag'), (0.35, 0.86, 'check', 10, 'ora', 'cream'), (0.86, 1.01) + rim]),
    ]
    # nails and hanging strings behind the plates
    def strings(d, s):
        for cx, cy, R, _ in plates:
            ny = cy - R - 26
            for sg in (-1, 1):
                a = np.radians(28)
                line(d, s, [(cx, ny), (cx + sg * R * np.sin(a), cy - R * np.cos(a))], 1.5)
            ellipse(d, s, cx, ny, 4, 4, fill=255)
    sm = M(strings)
    img = shadow(img, sm, 3, 5, 2.5, 0.35)
    img = paint(img, sm, '#5A3D27')
    # painted dado: Nubian blue with white teeth, a yellow line and dots
    rr = rng(5)
    def dado(d, s):
        pts = [(0, 1376)] + [(x, 1376 + rr.normal() * 1.4) for x in range(0, 901, 30)] + [(900, 1376), (900, 1600), (0, 1600)]
        d.polygon(P(pts, s), fill=255)
        for x in range(-20, 921, 44):
            d.polygon(P([(x, 1378), (x + 44, 1378), (x + 22, 1340)], s), fill=255)
    dm = M(dado)
    wob = (fbm(H, W, 40, 2, 9) - 0.5) * 3
    dm = np.clip(warp(dm, wob, wob), 0, 1)
    brush = 0.9 + 0.12 * fbm(H, W, 14, 4, 12) + 0.05 * (norm01(cv2.filter2D(fbm(H, W, 60, 2, 13), -1, np.ones((1, 25), F) / 25)) - 0.5)
    img = comp(img, C('2D6CAE') * brush[..., None], dm)
    def deco(d, s):
        for x in range(-20, 921, 44):
            d.polygon(P([(x + 13, 1370), (x + 31, 1370), (x + 22, 1352)], s), fill=255)
        for x in range(0, 901, 32):
            ellipse(d, s, x + 16, 1458, 5, 5, fill=255)
        d.rectangle(P([(0, 1508), (900, 1514)], s), fill=255)
        for x in range(-20, 921, 44):
            d.polygon(P([(x, 1600), (x + 44, 1600), (x + 22, 1552)], s), fill=255)
    wm = M(deco)
    wm = np.clip(warp(wm, wob, -wob), 0, 1)
    img = comp(img, C('F6F1E4') * brush[..., None], wm * 0.95)
    def yl(d, s):
        d.rectangle(P([(0, 1396), (900, 1405)], s), fill=255)
        for x in range(-20, 921, 44):
            d.polygon(P([(x, 1600), (x + 44, 1600), (x + 22, 1566)], s), fill=255)
    ym = np.clip(warp(M(yl), wob, wob), 0, 1)
    img = comp(img, C('EDB73A') * brush[..., None], ym)
    # the plates, each with a soft shadow on the wall
    for i, (cx, cy, R, rings) in enumerate(plates):
        rgb, a = woven_plate(cx, cy, R, rings, i + 1)
        img = shadow(img, a, 7, 13, 10, 0.32)
        img = shadow(img, a, 2, 3, 2, 0.25)
        img = comp(img, rgb, a)
    return finish(img, 0.16, 0.014, 4)


# ------------------------------------------------------------------ Gulf bisht with gold zari
def wool(base, seed, fold=0.5):
    """Fine black camel-hair wool with soft vertical drape."""
    r = rng(seed)
    img = np.zeros((H, W, 3), F) + C(base)
    thr = cv2.resize(r.random((1, W * 2)).astype(F), (W, H), interpolation=cv2.INTER_AREA)
    thr = warp(thr, (fbm(H, W, 6, 2, seed) - 0.5) * 8, np.zeros((H, W), F))
    weft = cv2.resize(r.random((H * 2, 1)).astype(F), (W, H), interpolation=cv2.INTER_AREA)
    folds = cv2.resize(fbm(H // 20, W, 7, 3, seed + 1), (W, H), interpolation=cv2.INTER_CUBIC)
    folds = warp(folds, (fbm(H, W, 3, 2, seed + 2) - 0.5) * 60, np.zeros((H, W), F))
    lum = 0.7 + fold * 1.1 * sstep(0.25, 0.85, folds) + 0.12 * (thr - 0.5) + 0.05 * (weft - 0.5)
    img = img * lum[..., None]
    img = img + (sstep(0.6, 0.92, folds) ** 2 * 0.09)[..., None] * C('B8A68C')
    return np.clip(img + grain(H, W, 0.016, seed + 3)[..., None], 0, 1)


def band_paths():
    top = bez3((214, -40), (194, 110), (70, 230), (66, 470), 60)
    left = top + [(66 + 3.5 * np.sin(yy / 230.0), yy) for yy in range(490, 1700, 20)]
    right = [(900 - x + 2.5 * np.sin(y / 190.0 + 1.3), y) for x, y in left]
    return left, right


def d_bisht():
    hw = 30
    left, right = band_paths()
    x, y = grid(H, W)
    thobe = linen('F5F0E7', 503, 0.028)
    tf = cv2.resize(fbm(H // 24, W, 6, 3, 41), (W, H), interpolation=cv2.INTER_CUBIC)
    thobe = thobe * (0.95 + 0.075 * sstep(0.2, 0.85, tf))[..., None]
    def regions(d, s, which):
        for pts in (left, right):
            p, t, n, _ = path_frame(pts)
            if pts is right:
                n = -n
            outer = [tuple(v) for v in p + n * hw]
            inner = [tuple(v) for v in p - n * hw]
            if which == 'bisht':
                corner = [(-20, -60)] if pts is left else [(920, -60)]
                d.polygon(P(corner + outer + [(outer[-1][0] + (-80 if pts is left else 80), 1700)], s), fill=255)
            else:
                d.polygon(P(outer + inner[::-1], s), fill=255)
    bm = M(lambda d, s: regions(d, s, 'bisht'))
    zm = M(lambda d, s: regions(d, s, 'band'))
    cover = np.clip(bm + zm, 0, 1)
    img = shadow(thobe, cover, 0, 0, 16, 0.32)
    img = shadow(img, cover, 7, 9, 7, 0.2)
    # the thobe: round collar seam, placket with stitching and two gold studs
    def seams(d, s):
        line(d, s, bez((344, -6), (450, 196), (556, -6), 50), 1.2)
        line(d, s, bez((360, -6), (450, 168), (540, -6), 50), 0.9)
        for xx in (436, 464):
            line(d, s, [(xx, 92), (xx, 332)], 1.0)
        line(d, s, [(436, 332), (450, 350), (464, 332)], 1.0)
    sm_ = M(seams)
    img = emboss(img, sm_, -0.22, width=1.2)
    img = paint(img, blur(sm_, 0.6), '#A89D8A', 0.42)
    collar = M(lambda d, s: d.polygon(P(bez((344, -6), (450, 196), (556, -6), 50), s), fill=255))
    img = comp(img, img * 0.94, blur(collar, 2) * 0.6)
    def stitch(d, s):
        q = resample(bez((352, -6), (450, 182), (548, -6), 60), 6)
        for i in range(0, len(q) - 1, 2):
            line(d, s, [tuple(q[i]), tuple(q[i + 1] * 0.6 + q[i] * 0.4)], 0.8)
        for xx in (442, 458):
            for yy in range(102, 326, 8):
                line(d, s, [(xx, yy), (xx, yy + 4)], 0.8)
    img = paint(img, M(stitch), '#A99E8B', 0.45)
    stm = M(lambda d, s: [ellipse(d, s, 450, yy, 8, 8, fill=255) for yy in (146, 258)])
    img = foil(img, stm, 'gold', 3, sh=(1, 3, 3, 0.35))
    # black wool outside the bands
    img = comp(img, wool('1A1512', 507), bm)
    # zari: a dense gold-thread ground, raised twisted cords and almond motifs
    def ground(d, s):
        for pts in (left, right):
            q = resample(pts, 2.4)
            p, t, n, _ = path_frame(q)
            for i in range(len(p)):
                a = p[i] + n[i] * (hw - 6) + t[i] * 5
                b = p[i] - n[i] * (hw - 6) - t[i] * 5
                d.line(P([tuple(a), tuple(b)], s), fill=255, width=max(1, int(1.7 * s)))
    img = foil(img, M(ground), 'gold', 0.9, sh=(0, 2, 3, 0.5), rough=1.2)
    img = comp(img, img * 0.84, M(ground) * 0.5)
    def cords(d, s):
        for pts in (left, right):
            q = resample(pts, 4.6)
            p, t, n, _ = path_frame(q)
            for off in (hw - 3, -(hw - 3)):
                for i in range(len(p)):
                    c = p[i] + n[i] * off
                    a = c - n[i] * 4 - t[i] * 3
                    b = c + n[i] * 4 + t[i] * 3
                    d.line(P([tuple(a), tuple(b)], s), fill=255, width=max(1, int(2.7 * s)))
            for off in (hw - 11, -(hw - 11)):
                q2 = resample(pts, 9)
                p2, t2, n2, _ = path_frame(q2)
                for i in range(len(p2)):
                    ellipse(d, s, *(p2[i] + n2[i] * off), 2.1, 2.1, fill=255)
    img = foil(img, M(cords), 'gold', 1.7, sh=(1, 2, 2, 0.5), rough=0.5)
    def motifs(d, s):
        for pts in (left, right):
            q = resample(pts, 44)
            p, t, n, _ = path_frame(q)
            for i in range(len(p)):
                c = p[i]
                d.polygon(P(leaf_pts(*(c - t[i] * 14), *(c + t[i] * 14), 7.5), s), fill=255)
                m2 = c + t[i] * 22
                d.polygon(P([tuple(m2 - t[i] * 7), tuple(m2 + n[i] * 7), tuple(m2 + t[i] * 7), tuple(m2 - n[i] * 7)], s), fill=255)
    img = foil(img, M(motifs), 'gold', 2.6, sh=(1, 3, 3, 0.6), rough=0.4)
    return finish(img, 0.22, 0.012, 6)


# ------------------------------------------------------------------ Sebou flat-lay: brass mortar, seven grains, sugared almonds
LIGHT = np.array([-0.5, -0.62, 0.6], F) / np.linalg.norm([-0.5, -0.62, 0.6])


class Pile:
    """Small shaded 3D objects (ellipsoids) composited onto one layer, top-down."""

    def __init__(self):
        self.rgb = np.zeros((H, W, 3), F)
        self.a = np.zeros((H, W), F)

    def add(self, cx, cy, rx, ry, ang, col, hs=0.8, gloss=0.5, eye=None, crease=0.0, ss=3, pw=38):
        R = max(rx, ry) + 2
        x0, x1 = int(max(0, np.floor(cx - R))), int(min(W, np.ceil(cx + R)))
        y0, y1 = int(max(0, np.floor(cy - R))), int(min(H, np.ceil(cy + R)))
        if x1 <= x0 or y1 <= y0:
            return
        hh, ww = (y1 - y0) * ss, (x1 - x0) * ss
        yy, xx = np.mgrid[0:hh, 0:ww].astype(F)
        dx, dy = (xx + 0.5) / ss + x0 - cx, (yy + 0.5) / ss + y0 - cy
        ca, sa = np.cos(ang), np.sin(ang)
        u, v = dx * ca + dy * sa, -dx * sa + dy * ca
        e = (u / rx) ** 2 + (v / ry) ** 2
        inside = e < 1
        q = np.sqrt(np.clip(1 - e, 1e-3, 1))
        hsc = hs * min(rx, ry)
        du, dv = -hsc * u / (rx * rx) / q, -hsc * v / (ry * ry) / q
        gx, gy = du * ca - dv * sa, du * sa + dv * ca
        n = np.dstack([-gx, -gy, np.ones_like(gx)])
        n /= np.linalg.norm(n, axis=2, keepdims=True)
        dif = np.clip((n * LIGHT).sum(2), 0, 1)
        hv = LIGHT + np.array([0, 0, 1], F)
        hv /= np.linalg.norm(hv)
        sp = np.clip((n * hv).sum(2), 0, 1) ** pw
        c = np.array(C(col) if isinstance(col, str) else col, F)
        out = c * (0.42 + 0.66 * dif)[..., None]
        if crease:
            out = out * (1 - crease * np.exp(-(v / (ry * 0.16)) ** 2) * (np.abs(u) < rx * 0.8))[..., None]
        if eye:
            ee = (u / (rx * 0.34)) ** 2 + (v / (ry * 0.42)) ** 2
            out = np.where((ee < 1)[..., None], C(eye) * (0.5 + 0.5 * dif)[..., None], out)
        out = out + (sp * gloss)[..., None]
        al = np.clip((1 - np.sqrt(np.clip(e, 0, 4))) * min(rx, ry) * 1.6 + 0.5, 0, 1) * inside
        out = cv2.resize(out.astype(F), (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA)
        al = cv2.resize(al.astype(F), (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA)
        sl = (slice(y0, y1), slice(x0, x1))
        self.rgb[sl] = self.rgb[sl] * (1 - al[..., None]) + out * al[..., None]
        self.a[sl] = self.a[sl] + al * (1 - self.a[sl])


def capsule_mask(p0, p1, r0, r1, n=40):
    def fn(d, s):
        for k in range(n + 1):
            t = k / n
            x = p0[0] + (p1[0] - p0[0]) * t
            y = p0[1] + (p1[1] - p0[1]) * t
            r = r0 + (r1 - r0) * t
            ellipse(d, s, x, y, r, r, fill=255)
    return M(fn)


def d_hon():
    img = linen('F3ECE2', 611, 0.045)
    img = glow(img, 220, 120, 700, 'FFFFFF', 0.1)
    rr = rng(17)
    x, y = grid(H, W)
    # ---- brass tray with the seven grains (bottom left)
    tcx, tcy, TR = 196, 1462, 228
    tray = M(lambda d, s: ellipse(d, s, tcx, tcy, TR, TR, fill=255))
    img = shadow(img, tray, 16, 22, 18, 0.35)
    g, ga = gold_render(tray, width=26, seed=21, palette=BRASS, rough=0.6)
    img = comp(img, g, ga)
    def engr(d, s):
        for rr_ in (186, 150, 64):
            ellipse(d, s, tcx, tcy, rr_, rr_, outline=255, width=max(1, int(1.6 * s)))
        for k in range(32):
            a = k * 2 * np.pi / 32
            a2 = a + np.pi / 32
            d.line(P(leaf_pts(tcx + np.cos(a) * 154, tcy + np.sin(a) * 154, tcx + np.cos(a) * 182, tcy + np.sin(a) * 182, 6), s) + P([leaf_pts(tcx + np.cos(a) * 154, tcy + np.sin(a) * 154, tcx + np.cos(a) * 182, tcy + np.sin(a) * 182, 6)[0]], s), fill=255, width=max(1, int(1.3 * s)))
            ellipse(d, s, tcx + np.cos(a2) * 176, tcy + np.sin(a2) * 176, 2.2, 2.2, fill=255)
        for k in range(12):
            a = k * 2 * np.pi / 12
            d.line(P(leaf_pts(tcx + np.cos(a) * 18, tcy + np.sin(a) * 18, tcx + np.cos(a) * 58, tcy + np.sin(a) * 58, 10), s), fill=255, width=max(1, int(1.2 * s)))
    img = emboss(img, M(engr) * tray, -0.5, width=1.2)
    rim = M(lambda d, s: (ellipse(d, s, tcx, tcy, TR, TR, fill=255), ellipse(d, s, tcx, tcy, TR - 20, TR - 20, fill=0)))
    g, ga = gold_render(rim, width=9, seed=22, palette=BRASS, rough=0.4)
    img = comp(img, g, ga)
    grains = [  # colour, rx, ry, count, hs, gloss, eye, crease, spread
        ('#F3EDDD', 4.4, 2.0, 150, 0.9, 0.25, None, 0.0, 30),   # rice
        ('#D8703A', 3.8, 3.6, 120, 0.35, 0.2, None, 0.0, 30),   # red lentils
        ('#E0BE86', 6.0, 5.6, 34, 0.95, 0.15, None, 0.0, 30),   # chickpeas
        ('#93633A', 8.6, 6.2, 22, 0.6, 0.25, None, 0.0, 32),    # fava beans
        ('#C99446', 4.8, 2.5, 110, 0.9, 0.2, None, 0.35, 30),   # wheat
        ('#EEB52A', 5.0, 4.3, 60, 0.7, 0.35, None, 0.0, 30),    # corn
        ('#EFE7D3', 5.4, 3.9, 40, 0.8, 0.2, '#2A1E18', 0.0, 30),  # black-eyed peas
    ]
    spots = [(tcx + np.cos(a) * 112, tcy + np.sin(a) * 112) for a in np.radians([-90, -38, 14, 66, 168, 220])] + [(tcx, tcy)]
    pile = Pile()
    for (col, rx, ry, n, hs, gl, eye, cr, spread), (px, py) in zip(grains, spots):
        for k in range(int(n * 1.5)):
            rad = abs(rr.normal()) * spread * 0.5
            a = rr.random() * 2 * np.pi
            c = C(col) * (0.9 + 0.2 * rr.random())
            pile.add(px + np.cos(a) * rad, py + np.sin(a) * rad, 1.12 * rx * (0.85 + 0.3 * rr.random()), 1.12 * ry * (0.85 + 0.3 * rr.random()), rr.random() * np.pi, c, hs, gl, eye, cr)
    img = shadow(img, pile.a, 2, 3, 2, 0.4)
    img = comp(img, pile.rgb, pile.a)
    # ---- brass mortar (top right) with its pestle
    mcx, mcy, RO, RI = 700, 246, 150, 113
    body = M(lambda d, s: ellipse(d, s, mcx, mcy, RO, RO, fill=255))
    img = shadow(img, body, 34, 44, 26, 0.42)
    img = shadow(img, body, 6, 8, 6, 0.3)
    lip = M(lambda d, s: (ellipse(d, s, mcx, mcy, RO, RO, fill=255), ellipse(d, s, mcx, mcy, RI, RI, fill=0)))
    g, ga = gold_render(lip, width=17, seed=31, palette=BRASS, rough=0.35)
    img = comp(img, g, ga)
    dx, dy = x - mcx, y - mcy
    r = np.hypot(dx, dy)
    t = np.clip(r / RI, 0, 1)
    cosl = (dx * -0.62 + dy * -0.78) / np.maximum(r, 1)
    inner = ramp(t, [(0.0, hexc('4A3214')), (0.3, hexc('5E4118')), (0.62, hexc('8A6226')), (0.9, hexc('B4873C')), (1.0, hexc('6E4C1C'))])
    inner = inner * (1 - 0.5 * cosl * sstep(0.25, 0.95, t))[..., None]
    crescent = np.clip((np.hypot(x - mcx - 22, y - mcy - 28) - RI) / 10, 0, 1)
    inner = inner * (1 - 0.55 * crescent)[..., None]
    hl = np.exp(-((t - 0.74) / 0.09) ** 2) * sstep(0.2, 0.9, -cosl)
    inner = inner + (hl * 0.45)[..., None] * C('FFE7A8')
    inner = np.where((t < 0.26)[..., None], inner * 1.12, inner)
    im_ = M(lambda d, s: ellipse(d, s, mcx, mcy, RI + 0.5, RI + 0.5, fill=255))
    img = comp(img, np.clip(inner, 0, 1), im_)
    engr2 = M(lambda d, s: ellipse(d, s, mcx, mcy, 132, 132, outline=255, width=max(1, int(1.2 * s))))
    img = emboss(img, engr2, -0.6, width=1.0)
    p0, p1 = (548, 392), (872, 112)
    pm = np.clip(capsule_mask(p0, p1, 16, 12) + M(lambda d, s: (ellipse(d, s, *p0, 31, 31, fill=255), ellipse(d, s, *p1, 22, 22, fill=255))), 0, 1)
    img = shadow(img, pm, 16, 20, 7, 0.45)
    g, ga = gold_render(pm, width=16, seed=33, palette=BRASS, rough=0.3)
    img = comp(img, g, ga)
    # ---- candles lying side by side (bottom right)
    def candle_rgb(p0, p1, rad, col, stripe):
        L = np.hypot(p1[0] - p0[0], p1[1] - p0[1])
        ux, uy = (p1[0] - p0[0]) / L, (p1[1] - p0[1]) / L
        along = (x - p0[0]) * ux + (y - p0[1]) * uy
        across = -(x - p0[0]) * uy + (y - p0[1]) * ux
        m = (np.abs(across) < rad) & (along > 0) & (along < L)
        a = np.clip((rad - np.abs(across)) * 1.5, 0, 1) * np.clip(along * 1.5, 0, 1) * np.clip((L - along) * 1.5, 0, 1)
        q = np.clip(across / rad, -1, 1)
        nz = np.sqrt(np.clip(1 - q * q, 0, 1))
        dif = np.clip(q * (-uy * LIGHT[0] + ux * LIGHT[1]) + nz * LIGHT[2], 0, 1)
        sp = np.exp(-((q + 0.42) / 0.16) ** 2) * 0.35
        st = (np.abs(along - 58) < 5) | (np.abs(along - 76) < 2.5) | (np.abs(along - (L - 64)) < 5)
        c = np.where(st[..., None], C(stripe), C(col))
        out = c * (0.5 + 0.6 * dif)[..., None] + sp[..., None]
        return np.clip(out, 0, 1), a * m
    for (a0, a1, col, stripe) in [((600, 1626), (866, 1270), '#F6C9D3', '#D9AE52'), ((672, 1650), (912, 1330), '#C6DDF1', '#D9AE52')]:
        crgb, ca = candle_rgb(a0, a1, 22, col, stripe)
        img = shadow(img, ca, 9, 12, 7, 0.38)
        img = comp(img, crgb, ca)
        L = np.hypot(a1[0] - a0[0], a1[1] - a0[1])
        ux, uy = (a1[0] - a0[0]) / L, (a1[1] - a0[1]) / L
        face = M(lambda d, s, a1=a1, ux=ux, uy=uy: d.polygon(P([(a1[0] + c_ * 21 * -uy + ux * 6 * np.sqrt(max(0, 1 - c_ * c_)), a1[1] + c_ * 21 * ux + uy * 6 * np.sqrt(max(0, 1 - c_ * c_))) for c_ in np.linspace(-1, 1, 24)] + [(a1[0] + c_ * 21 * -uy, a1[1] + c_ * 21 * ux) for c_ in np.linspace(1, -1, 24)], s), fill=255))
        img = paint(img, face, '#F4EFE6', 0.95)
        wick = M(lambda d, s, a1=a1, a0=a0: line(d, s, [a1, (a1[0] + (a1[0] - a0[0]) * 0.05, a1[1] + (a1[1] - a0[1]) * 0.05)], 2.6))
        img = paint(img, wick, '#3A2A20')
    # ---- eucalyptus sprigs: a thin stem with pairs of round sage leaves
    euc = Pile()
    def sprig(d, s, x0, y0, x1, y1, k, seed):
        r2 = rng(seed)
        pts = bez((x0, y0), ((x0 + x1) / 2 + r2.normal() * 14, (y0 + y1) / 2 - 26), (x1, y1), 40)
        line(d, s, pts, 2.4, fill='#7C8F72')
        p_, t_, n_, _ = path_frame(pts)
        for j in range(k):
            i = int(3 + j * (len(pts) - 6) / max(1, k - 1))
            for sg in (-1, 1):
                sz = 13 + 6 * (1 - j / k) + r2.normal()
                c = p_[i] + n_[i] * sg * (sz * 0.95) + t_[i] * sg * 3
                tone = C('#9EB49A') * (0.9 + 0.15 * r2.random())
                euc.add(c[0], c[1], sz, sz * 0.84, np.arctan2(n_[i][1], n_[i][0]), tone, 0.28, 0.12, pw=8)
    srgb, sa = rgba(lambda d, s: (sprig(d, s, 252, 384, 488, 286, 6, 3), sprig(d, s, 440, 1548, 640, 1404, 6, 4)))
    img = shadow(img, sa, 3, 5, 3, 0.25)
    img = comp(img, srgb, sa)
    img = shadow(img, euc.a, 4, 6, 4, 0.3)
    img = comp(img, euc.rgb, euc.a)
    # ---- sugared almonds
    pastel = ['#F7C3CF', '#BFDDF3', '#FFFFFF', '#CDEBD8', '#F8E3A4', '#DCCDF1', '#F7C3CF', '#FFFFFF', '#BFDDF3']
    alm = Pile()
    def drop(cx, cy, n, sx, sy):
        for _ in range(n):
            px, py = cx + rr.normal() * sx, cy + rr.normal() * sy
            if 110 < px < 790 and 470 < py < 1140:
                continue
            if np.hypot(px - mcx, py - mcy) < RO + 14 or np.hypot(px - tcx, py - tcy) < TR + 10:
                continue
            gold_ = rr.random() < 0.1
            col = C('#E3BE63') if gold_ else C(pastel[rr.integers(len(pastel))]) * (0.96 + 0.05 * rr.random())
            alm.add(px, py, 18, 12, rr.random() * np.pi, col, 0.8, 0.85 if gold_ else 0.42, pw=16 if not gold_ else 40)
    drop(96, 140, 46, 70, 58)
    drop(330, 96, 7, 50, 26)
    drop(250, 300, 4, 30, 26)
    drop(560, 1296, 22, 56, 34)
    drop(450, 1205, 4, 30, 20)
    drop(26, 1000, 4, 12, 50)
    img = shadow(img, alm.a, 4, 6, 4, 0.36)
    img = comp(img, alm.rgb, alm.a)
    return finish(img, 0.14, 0.01, 8)
