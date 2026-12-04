"""Invitation backgrounds, part H: Kuwaiti desert camp at night, Egyptian Deco sunrise, Emirati ghaf tree with a cradle."""
import numpy as np
import cv2
from kit import *  # noqa: F401,F403
from kit import shadow, shift, PAL, H, W, C, F, P, M, rgba, foil, paint, layer, vgrad, glow, star_points, ellipse, line, bez, bez3, leaf_pts, emboss, finish, fbm, blur, grain, comp, gold_render, grid, rng, warp, smooth, hexc, normals, lambert, spec, ramp, norm01, stars_field, cells_to_img
from designs_a import catenary_pts
from designs_c import sadu_rows


def sstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def ystops(stops):
    """Vertical gradient from (y_px, hex) stops."""
    y = np.arange(H, dtype=F)
    cols = np.array([C(h) for _, h in stops], F)
    ys = np.array([p for p, _ in stops], F)
    col = np.stack([np.interp(y, ys, cols[:, c]) for c in range(3)], 1)
    return np.repeat(col[:, None, :], W, 1)


def crest(base, bumps, seed, wob=3.0):
    """Dune crest line y(x): sharp-topped, convex-flanked mounds over a base height, plus a little wind noise."""
    xs = np.arange(W, dtype=F)
    h = np.zeros(W, F)
    for cx, hw, a, sk in bumps:
        u = (xs - cx) / hw
        u = np.where(u < 0, u * (1 - sk), u * (1 + sk))  # skew: a long windward side and a short slip face
        v = np.clip(1 - np.abs(u), 0, 1)
        h = np.maximum(h, a * v * (2 - v))
    n = fbm(8, W, 12, 3, seed)[4] - 0.5
    return base - h + n * wob


def dune(img, yc, stops, depth, seed, face=0.16, rim=None, rimk=0.6, tex=0.05, slant=0.8):
    """Fill everything below the crest line yc with a shaded dune: colour by depth below the crest,
    lit and shaded faces near the crest (from the crest slope), soft rim light on the edge."""
    x, y = grid(H, W)
    dy = y - yc[None, :]
    m = np.clip(dy + 0.5, 0, 1)
    d = np.clip(dy / depth, 0, 1)
    col = ramp(d, [(p, hexc(hx)) for p, hx in stops])
    sl = np.gradient(blur(yc[None, :].repeat(3, 0), 2)[1])
    # sample the crest slope further along x the deeper we go, so lit and shaded faces meet on a slanted line
    xi = np.clip(np.rint(x + slant * np.clip(dy, 0, None)), 0, W - 1).astype(np.int32)
    f = np.tanh(sl[xi] * 2.2) * (1 - d) ** 1.4
    col = col * (1 + face * f)[..., None]
    t = 1 + tex * (fbm(H, W, 30, 3, seed) - 0.5) + grain(H, W, 0.03, seed + 1)
    col = col * t[..., None]
    if rim is not None:
        r = np.exp(-np.clip(dy, 0, None) / 2.2) * m
        col = col + r[..., None] * C(rim) * rimk
    return comp(img, np.clip(col, 0, 1), m), m


def bulbs_on(pts, step, r=4.2, seed=1):
    """Bulb centres every `step` px along a polyline."""
    p = np.array(pts, F)
    seg = np.linalg.norm(np.diff(p, axis=0), axis=1)
    s = np.concatenate([[0], np.cumsum(seg)])
    q = np.arange(step * 0.5, s[-1], step)
    return list(zip(np.interp(q, s, p[:, 0]), np.interp(q, s, p[:, 1])))


# ------------------------------------------------------------------ Kuwaiti winter camp: a Bedouin tent under the stars
def d_camp():
    x, y = grid(H, W)
    img = ystops([(0, '050818'), (420, '0B1030'), (760, '1A1840'), (930, '35234E'), (1040, '6A3552'), (1110, '9A4E55')])
    # the Milky Way: a soft diagonal band of dust and fine stars, kept low so the names stay clear
    u = (x * 0.62 + y * 0.78 - 820) / 260
    band = np.exp(-u * u) * (0.55 + 0.9 * (fbm(H, W, 9, 5, 71) - 0.5))
    band = np.clip(band, 0, 1) * sstep(1180, 640, y)
    img = img + band[..., None] * C('9A8CC8') * 0.2
    dust = stars_field(7000, 73, 0, 1150, 0.6) * band
    img = img + dust[..., None] * C('E9E4FF') * 0.55
    st = stars_field(1300, 74, 0, 1120, 0.9) * (0.35 + 0.65 * sstep(1150, 400, y))
    img = img + st[..., None] * C('FFF6E2') * 0.75
    # a few brighter stars with a soft halo
    rr = rng(75)
    for _ in range(14):
        sx, sy = rr.integers(30, W - 30), rr.integers(40, 980)
        img = glow(img, sx, sy, 7, 'FFF1D0', 0.22)
        img = glow(img, sx, sy, 2.2, 'FFFFFF', 0.7)
    # distant glow on the horizon, warmer behind the camp
    img = glow(img, 640, 1110, 420, 'C8645A', 0.16)

    # far dunes, mid dunes, then the flat ground the camp sits on
    yc1 = crest(1112, [(60, 210, 74, 0.35), (380, 230, 58, -0.3), (700, 220, 96, 0.3), (980, 220, 64, 0)], 81)
    img, m1 = dune(img, yc1, [(0, '6A4258'), (0.35, '3E2A46'), (1, '2A1E36')], 150, 82, face=0.32, rim='F09A78', rimk=0.42)
    yc2 = crest(1215, [(-30, 220, 96, 0.3), (250, 200, 70, -0.35), (930, 210, 80, 0.25)], 83)
    img, m2 = dune(img, yc2, [(0, '5E3846'), (0.45, '3B2632'), (1, '2C1E28')], 130, 84, face=0.34, rim='F4A87E', rimk=0.34)
    gy = 1268
    plane = sstep(gy - 2, gy + 2, y)
    pcol = ystops([(gy, '4A2E33'), (1400, '3A2428'), (1600, '24171B')])
    # wind ripples, closer together towards the horizon
    ph = (np.clip(y - gy, 0, None) ** 0.78) * 0.62 + (fbm(H, W, 6, 3, 85) - 0.5) * 24 + x * 0.035
    rip = 0.5 + 0.5 * np.sin(ph)
    pcol = pcol * (1 - 0.1 * rip * sstep(gy, gy + 120, y))[..., None]
    pcol = pcol * (1 + 0.05 * (fbm(H, W, 40, 3, 86) - 0.5) + grain(H, W, 0.03, 87))[..., None]
    img = comp(img, pcol, plane)

    # ---- the tent (bait al-sha'ar): black goat-hair roof on poles, open front, lit inside
    base = 1296
    poles = [(436, 1176), (566, 1150), (706, 1150), (838, 1178)]
    eave = 1214
    def roof_pts():
        top = [(404, 1222)]
        for (a, b), (c, d_) in zip(poles, poles[1:]):
            top += catenary_pts((a, b), (c, d_), 16, 6)[:-1]
        top += [poles[-1], (872, 1222)]
        low = []
        for (a, _), (c, _) in zip(poles[::-1], poles[::-1][1:]):
            low += catenary_pts((a, eave), (c, eave), 12, 6)[:-1]
        low += [(poles[0][0], eave)]
        return top + low[::1]
    rp = roof_pts()
    def roof(d, s):
        d.polygon(P(rp, s), fill=255)
    rm = M(roof)
    # interior: dark back wall with a Sadu divider (al-qata'), cushions and a carpet, lit by a hanging lantern
    def inside(d, s):
        d.polygon(P([(poles[0][0] - 4, eave - 6), (poles[-1][0] + 4, eave - 6), (poles[-1][0] + 16, base), (poles[0][0] - 16, base)], s), fill=255)
    im_ = M(inside)
    lamp = np.exp(-(((x - 636) / 200) ** 2 + ((y - 1238) / 70) ** 2))
    icol = ystops([(eave - 10, '120B0A'), (1250, '2A160F'), (base, '4A2716')])
    icol = icol + lamp[..., None] * C('FFB060') * 0.32
    img = comp(img, icol, im_)
    pal = ['1B1210', 'EFE2C8', 'A3262A', 'E0A040', 'C9A27A']
    g = sadu_rows(W // 3 + 1, 5, 7)
    srgb, sa = cells_to_img(g, pal, 3, 2, 0, 0, 88)
    band_h = min(g.shape[0] * 2, 44)
    sb = np.zeros((H, W, 3), F)
    sm = np.zeros((H, W), F)
    y0 = eave + 4
    sb[y0:y0 + band_h, :] = srgb[0:band_h, :]
    sm[y0:y0 + band_h, :] = 1
    sm = sm * im_
    shade_in = 0.42 + 0.75 * lamp
    img = comp(img, sb * shade_in[..., None], sm)
    # hanging lantern on the middle of the ridge
    hx, hy = 636, eave + 2
    img = glow(img, hx, hy + 14, 70, 'FFC060', 0.45)
    def hl(d, s):
        d.rounded_rectangle(P([(hx - 7, hy + 4), (hx + 7, hy + 24)], s), radius=3 * s, fill=255)
    img = comp(img, np.zeros((H, W, 3), F) + C('FFE2A0'), M(hl))
    # floor cushions (masnad) in red Sadu cloth
    def cushions(d, s):
        for cx in range(456, 826, 61):
            d.rounded_rectangle(P([(cx, 1254), (cx + 55, 1284)], s), radius=10 * s, fill=255)
    cm = M(cushions) * im_
    ccol = np.zeros((H, W, 3), F) + C('7A2220')
    stripes = (np.sin(x * 0.5) > 0.6).astype(F) * sstep(1262, 1265, y) * sstep(1276, 1273, y)
    ccol = comp(ccol, C('E2C48A'), stripes * 0.85)
    ccol = comp(ccol, C('1A1010'), ((np.abs(y - 1269) < 1.2).astype(F)) * 0.6)
    ccol = ccol * (0.5 + 0.75 * lamp + 0.25 * sstep(1284, 1254, y))[..., None]
    img = shadow(img, cm, 0, 3, 3, 0.55)
    img = comp(img, ccol, cm)
    def carpet(d, s):
        d.polygon(P([(462, base - 6), (812, base - 6), (852, base + 26), (424, base + 26)], s), fill=255)
    km = M(carpet)
    kcol = np.zeros((H, W, 3), F) + C('6E1A1C')
    kb = (np.abs(((x - 636) / 64) % 1 - 0.5) < 0.12).astype(F) * (np.abs(y - (base + 10)) < 7).astype(F)
    kcol = comp(kcol, C('B08445'), np.clip(kb * 0.6 + (np.abs(y - (base - 1)) < 1.4).astype(F) + (np.abs(y - (base + 21)) < 1.4).astype(F), 0, 1) * 0.6)
    kcol = kcol * (0.55 + 0.45 * np.exp(-(((x - 636) / 240) ** 2)))[..., None]
    img = comp(img, kcol, km)
    # warm light spilling out of the tent onto the sand
    spill = np.exp(-(((x - 640) / 250) ** 2)) * sstep(base + 20, base + 6, y) * sstep(base + 170, base + 30, y) * plane
    img = img * (1 + spill[..., None] * C('FFA860') * 0.55)
    # roof: long woven strips running the length of the tent
    rcol = np.zeros((H, W, 3), F) + C('1A1413')
    strip = 0.5 + 0.5 * np.sin((y - 1140) * 2 * np.pi / 15 + (fbm(H, W, 20, 2, 89) - 0.5) * 2)
    rcol = rcol * (0.82 + 0.3 * strip + 0.18 * (fbm(H, W, 70, 2, 90) - 0.5))[..., None]
    rim_r = np.clip(rm - shift(rm, 0, 3), 0, 1)
    rcol = rcol + blur(rim_r, 1)[..., None] * C('C27A62') * 0.5
    img = shadow(img, rm, 0, 5, 6, 0.5)
    img = comp(img, rcol, rm)
    # lamp light on the underside of the front edge
    under = np.clip(rm - shift(rm, 0, -5), 0, 1) * sstep(eave - 14, eave + 4, y)
    img = img + blur(under, 1.5)[..., None] * C('FFB060') * 0.45
    # closed end walls
    def ends(d, s):
        d.polygon(P([(404, 1222), (poles[0][0] - 4, eave), (poles[0][0] - 16, base), (382, base)], s), fill=255)
        d.polygon(P([(872, 1222), (poles[-1][0] + 4, eave), (poles[-1][0] + 16, base), (896, base)], s), fill=255)
    em = M(ends)
    img = comp(img, np.zeros((H, W, 3), F) + C('120D0D'), em)
    # poles and guy ropes
    def poles_d(d, s):
        for px, py in poles:
            line(d, s, [(px, py - 6), (px, base + 2)], 5)
    pm = M(poles_d)
    pcl = np.zeros((H, W, 3), F) + C('3B2418')
    pcl = pcl + (np.exp(-(((x - 640) / 160) ** 2)) * 0.25)[..., None] * C('FFB060')
    img = comp(img, pcl, pm)
    def ropes(d, s):
        line(d, s, [(poles[0][0], poles[0][1]), (318, 1316)], 1.4)
        line(d, s, [(404, 1222), (352, 1300)], 1.2)
        line(d, s, [(poles[-1][0], poles[-1][1]), (908, 1270)], 1.4)
    img = comp(img, np.zeros((H, W, 3), F) + C('8E6A55'), M(ropes) * 0.85)

    # ---- campfire in front: stones, logs, flames and a wide warm glow on the sand
    fx, fy = 236, 1408
    lightp = np.exp(-(((x - fx) / 330) ** 2 + ((y - fy) / 170) ** 2)) * plane
    img = img * (1 + lightp[..., None] * (C('FF9A50') * 0.9))
    img = img + lightp[..., None] * C('FF8A3A') * 0.10
    def stones(d, s):
        for i, a in enumerate(np.linspace(0, 2 * np.pi, 13)[:-1]):
            sx, sy = fx + 58 * np.cos(a), fy + 16 * np.sin(a) + 6
            ellipse(d, s, sx, sy, 13 - (i % 3) * 1.5, 8, fill=255)
    stm = M(stones)
    stc = ystops([(fy - 20, 'A0705A'), (fy + 25, '3A2622')])
    stc = stc * (1 + 0.15 * (fbm(H, W, 60, 2, 91) - 0.5))[..., None]
    img = shadow(img, stm, 0, 3, 3, 0.4)
    img = comp(img, stc, stm)
    def logs(d, s):
        for (a, b), (c, e) in [((fx - 44, fy + 8), (fx + 30, fy - 10)), ((fx + 44, fy + 8), (fx - 26, fy - 12)), ((fx - 8, fy + 12), (fx + 10, fy - 16))]:
            line(d, s, [(a, b), (c, e)], 11)
    lm = M(logs)
    img = comp(img, np.zeros((H, W, 3), F) + C('2E1B14'), lm)
    img = img + blur(lm * sstep(fy + 6, fy - 10, y), 1.5)[..., None] * C('FF7A2A') * 0.5
    def flames(d, s):
        for dx, hgt, wd in [(-20, 86, 22), (0, 118, 30), (18, 92, 24), (-34, 58, 16), (32, 62, 15)]:
            bx = fx + dx
            pts = bez3((bx - wd, fy), (bx - wd * 1.1, fy - hgt * 0.45), (bx - wd * 0.2, fy - hgt * 0.7), (bx + wd * 0.15, fy - hgt)) + \
                bez3((bx + wd * 0.15, fy - hgt), (bx + wd * 0.3, fy - hgt * 0.62), (bx + wd * 1.1, fy - hgt * 0.4), (bx + wd, fy))
            d.polygon(P(pts, s), fill=255)
    fm = M(flames)
    fm = np.clip(warp(fm, (fbm(H, W, 30, 2, 92) - 0.5) * 6, 0), 0, 1)
    fcol = ystops([(fy - 120, 'FFE7A0'), (fy - 60, 'FFC25A'), (fy - 20, 'FF8A2A'), (fy + 4, 'E0501E')])
    core = np.exp(-(((x - fx) / 18) ** 2 + ((y - fy + 30) / 34) ** 2))
    fcol = fcol + core[..., None] * C('FFF6D0') * 0.8
    img = img + blur(fm, 26)[..., None] * C('FF8A30') * 0.55
    img = comp(img, np.clip(fcol, 0, 1), fm * 0.96)
    img = glow(img, fx, fy - 40, 120, 'FF9A40', 0.22)
    # sparks drifting up
    rs = rng(93)
    sp = np.zeros((H, W), F)
    for _ in range(26):
        sx = fx + rs.normal() * 26 + rs.normal() * 10
        sy = fy - 110 - rs.random() ** 1.5 * 260
        cv2.circle(sp, (int(sx), int(sy)), 1, float(0.4 + 0.6 * rs.random()), -1, cv2.LINE_AA)
    img = img + (blur(sp, 0.8) * 1.6 + blur(sp, 4) * 1.2)[..., None] * C('FFB45A')

    # ---- a wooden light pole and strings of warm bulbs
    pole_x = 96
    def lp(d, s):
        line(d, s, [(pole_x, 1034), (pole_x + 3, 1334)], 6)
    lpm = M(lp)
    img = shadow(img, lpm, 4, 0, 3, 0.3)
    img = comp(img, np.zeros((H, W, 3), F) + C('2A1A14'), lpm)
    strands = [
        catenary_pts((pole_x, 1040), (poles[0][0], 1206), 46, 4),
        catenary_pts((-30, 1094), (pole_x, 1040), 22, 4),
        catenary_pts((poles[-1][0], poles[-1][1] - 2), (930, 1120), 18, 4),
    ]
    for (a, _), (c, _) in zip(poles, poles[1:]):
        strands.append(catenary_pts((a, eave), (c, eave), 10, 4))
    def wires(d, s):
        for pts in strands:
            d.line(P(pts, s), fill=255, width=max(1, int(1.3 * s)))
    img = comp(img, np.zeros((H, W, 3), F) + C('120C0A'), M(wires) * 0.8)
    bm = np.zeros((H, W), F)
    rb = rng(94)
    cols = []
    for pts in strands:
        for bx, by in bulbs_on(pts, 25):
            cols.append((bx, by + 4, rb.random()))
    def bulbs(d, s):
        for bx, by, _ in cols:
            ellipse(d, s, bx, by, 3.6, 4.6, fill=255)
    bm = M(bulbs)
    img = img + (blur(bm, 9) * 0.55 + blur(bm, 22) * 0.35)[..., None] * C('FFB45A')
    img = comp(img, np.zeros((H, W, 3), F) + C('FFF1C8'), bm)
    # the bulbs light the sand under them a little

    # ---- a lantern on the sand by the tent and a few desert shrubs
    lx, ly = 384, 1330
    def lantern(d, s):
        d.rounded_rectangle(P([(lx - 11, ly - 30), (lx + 11, ly)], s), radius=4 * s, fill=255)
        d.polygon(P([(lx - 13, ly - 30), (lx + 13, ly - 30), (lx, ly - 42)], s), fill=255)
        d.arc(P([(lx - 8, ly - 54), (lx + 8, ly - 38)], s), 180, 360, fill=255, width=int(2 * s))
    lnm = M(lantern)
    img = glow(img, lx, ly - 15, 60, 'FFB050', 0.35)
    img = comp(img, np.zeros((H, W, 3), F) + C('2A1A12'), lnm)
    def lglass(d, s):
        d.rounded_rectangle(P([(lx - 7, ly - 26), (lx + 7, ly - 4)], s), radius=3 * s, fill=255)
    img = comp(img, np.zeros((H, W, 3), F) + C('FFD58A'), M(lglass))
    def shrubs(d, s):
        r = rng(95)
        for bx, by, sc in [(30, 1470, 1.2), (860, 1500, 1.4), (560, 1360, 0.7), (770, 1352, 0.6)]:
            for _ in range(int(26 * sc)):
                a = -np.pi / 2 + r.normal() * 0.75
                L = (18 + r.random() * 34) * sc
                line(d, s, [(bx, by), (bx + L * np.cos(a), by + L * np.sin(a) * 0.9)], 1.6 * sc)
    shm = M(shrubs)
    img = comp(img, np.zeros((H, W, 3), F) + C('1A1012'), shm)
    return finish(img, 0.22, 0.012, 96)


# ------------------------------------------------------------------ Egyptian Deco: sunrise over a stepped pyramid (Cairo's 1920s Egyptian-revival deco)
def deco_paper(seed):
    from designs_b import paper
    img = paper(H, W, seed, 'F3EAD8')
    return img * (1 + 0.025 * (fbm(H, W, 2, 3, seed + 9) - 0.5))[..., None]


def d_deco():
    x, y = grid(H, W)
    img = deco_paper(501)
    cx, cy = 450, 1338
    dx, dy = x - cx, y - cy
    r = np.hypot(dx, dy) + 1e-3
    ang = np.arctan2(dy, dx)
    # sunburst: alternating ivory rays with fine gold pinstripes, faint where the names sit
    n = 44
    t = (ang + np.pi) / (2 * np.pi) * n
    fr = t - np.floor(t)
    aa = n / (2 * np.pi * r)
    band = sstep(0.5 - aa, 0.5 + aa, fr) * (1 - sstep(1 - aa, 1 + aa, fr)) + (1 - sstep(-aa, aa, fr))
    band = np.clip(band, 0, 1) * (y < cy)
    keep = 0.45 + 0.55 * sstep(380, 900, np.abs(dx) * 1.25 + np.clip(cy - y - 980, 0, None) * 1.6)
    img = img * (1 - 0.035 * band * keep)[..., None]
    edge = np.minimum(fr, 1 - fr)
    pin = np.clip(1 - np.abs(edge - 0.0) / (aa * 1.1), 0, 1) * (r > 270) * (y < cy - 4)
    pin = pin * (0.18 + 0.32 * keep)
    img = comp(img, C('C29A4E'), pin)
    # concentric rings and the rising sun
    def rings(d, s):
        for rr_, w in [(206, 3.2), (238, 1.6), (300, 1.4), (318, 1.0)]:
            d.arc(P([(cx - rr_, cy - rr_), (cx + rr_, cy + rr_)], s), 180, 360, fill=255, width=max(1, int(w * s)))
    img = foil(img, M(rings), 'gold', 2, sh=(1, 2, 2, 0.25))
    def sun(d, s):
        ellipse(d, s, cx, cy, 168, 168, fill=255)
    sm = M(sun) * (y < cy + 2)
    img = foil(img, sm, 'gold', 9, sh=(0, 4, 6, 0.25), rough=0.2)
    # sun face: fine concentric grooves for an engraved look
    rays_s = 0.5 + 0.5 * np.cos(ang * 36)
    grooves = np.clip(rays_s * sstep(52, 64, r) * sstep(156, 148, r) + (np.abs(r - 50) < 1.6) + (np.abs(r - 150) < 1.4), 0, 1) * sm
    img = img * (1 - 0.13 * grooves)[..., None]

    # stepped deco frame (the bottom step covers its lower edge)
    def frame(d, s):
        for m, w in ((12, 2.6), (20, 1.2)):
            st = 22
            pts = [(m + st, m), (W - m - st, m), (W - m - st, m + st * 0.5), (W - m - st * 0.5, m + st * 0.5), (W - m - st * 0.5, m + st), (W - m, m + st),
                   (W - m, H - m - st), (W - m - st * 0.5, H - m - st), (W - m - st * 0.5, H - m - st * 0.5), (W - m - st, H - m - st * 0.5), (W - m - st, H - m),
                   (m + st, H - m), (m + st, H - m - st * 0.5), (m + st * 0.5, H - m - st * 0.5), (m + st * 0.5, H - m - st), (m, H - m - st),
                   (m, m + st), (m + st * 0.5, m + st), (m + st * 0.5, m + st * 0.5), (m + st, m + st * 0.5), (m + st, m)]
            d.line(P(pts, s), fill=255, width=max(1, int(w * s)), joint='curve')
    img = foil(img, M(frame), 'gold', 1.6, sh=(1, 2, 2, 0.25))
    # papyrus-bundle columns at the edges
    col_top, col_bot = 250, H - 26
    def shafts(d, s):
        for x0 in (60, W - 60 - 54):
            d.rectangle(P([(x0, col_top + 48), (x0 + 54, col_bot)], s), fill=255)
    shm = M(shafts)
    scol = np.zeros((H, W, 3), F) + C('0F4C4E')
    img = shadow(img, shm, 3, 0, 5, 0.22)
    img = comp(img, scol, shm)
    def flutes(d, s):
        for x0 in (60, W - 60 - 54):
            for k in range(1, 6):
                line(d, s, [(x0 + k * 9, col_top + 64), (x0 + k * 9, col_bot - 40)], 1.6)
            for yy in (col_top + 56, col_bot - 30):
                d.rectangle(P([(x0 - 4, yy), (x0 + 58, yy + 5)], s), fill=255)
            # binding bands under the capital
            for yy in (col_top + 70, col_top + 80, col_top + 90):
                d.rectangle(P([(x0, yy), (x0 + 54, yy + 3)], s), fill=255)
    img = foil(img, M(flutes), 'gold', 1.4, sh=None)
    def capitals(d, s):
        for x0 in (60, W - 60 - 54):
            mx = x0 + 27
            # open papyrus umbel: a flared bell made of fan ribs
            pts = [(mx - 24, col_top + 52), (mx - 38, col_top + 6), (mx - 26, col_top - 4), (mx, col_top - 10), (mx + 26, col_top - 4), (mx + 38, col_top + 6), (mx + 24, col_top + 52)]
            d.polygon(P(pts, s), fill=255)
    cpm = M(capitals)
    img = comp(img, C('0F4C4E'), cpm)
    def cap_ribs(d, s):
        for x0 in (60, W - 60 - 54):
            mx = x0 + 27
            for k in np.linspace(-1, 1, 7):
                line(d, s, [(mx + k * 20, col_top + 50), (mx + k * 35, col_top + 2 - 8 * (1 - abs(k)))], 1.5)
            line(d, s, [(mx - 38, col_top + 6), (mx - 26, col_top - 4), (mx, col_top - 10), (mx + 26, col_top - 4), (mx + 38, col_top + 6)], 2.4)
    img = foil(img, M(cap_ribs), 'gold', 1.4, sh=None)
    def cap_band(d, s):
        for x0 in (60, W - 60 - 54):
            d.rectangle(P([(x0, col_top + 74), (x0 + 54, col_top + 79)], s), fill=255)
    img = comp(img, C('B5482B'), M(cap_band))

    # stepped pyramid: deep teal steps with gold edges, lapis-and-gold stripes on the base
    steps = [(cy, 158), (cy + 50, 238), (cy + 100, 318), (cy + 152, 398), (cy + 208, 478)]
    def pyr(d, s):
        for (ty, hw), (by, _) in zip(steps, steps[1:] + [(H + 10, 0)]):
            d.rectangle(P([(cx - hw, ty), (cx + hw, by)], s), fill=255)
    pm = M(pyr)
    pcol = ystops([(cy, '125456'), (H, '0A3233')])
    pcol = pcol * (1 + 0.04 * (fbm(H, W, 60, 2, 502) - 0.5))[..., None]
    img = shadow(img, pm, 0, -3, 6, 0.25)
    img = comp(img, pcol, pm)
    # stripes on each step face: alternating teal / turquoise bars, gold rule along each tread
    def treads(d, s):
        for ty, hw in steps:
            d.rectangle(P([(cx - hw, ty), (cx + hw, ty + 5)], s), fill=255)
    img = foil(img, M(treads), 'gold', 2, sh=(0, 3, 3, 0.35))
    def bars(d, s):
        for (ty, hw), (by, _) in zip(steps[1:], steps[2:] + [(H + 10, 0)]):
            if min(by, H) - 8 <= ty + 12:
                continue
            for bx in np.arange(cx - hw + 10, cx + hw - 6, 16):
                d.rectangle(P([(bx, ty + 12), (bx + 6, min(by, H) - 8)], s), fill=255)
    bm_ = M(bars) * pm
    img = comp(img, C('2C8A86'), bm_ * 0.55)
    def chev(d, s):
        ty, hw = steps[0]
        for k in range(-5, 6):
            bx = cx + k * 26
            d.polygon(P([(bx - 9, ty + 18), (bx, ty + 32), (bx + 9, ty + 18), (bx + 9, ty + 24), (bx, ty + 38), (bx - 9, ty + 24)], s), fill=255)
    img = foil(img, M(chev) * pm, 'gold', 1.5, sh=None)
    # carnelian inlay dots on the top step
    def dots(d, s):
        ty, hw = steps[0]
        for k in range(-5, 5):
            ellipse(d, s, cx + k * 26 + 13, ty + 27, 3.5, 3.5, fill=255)
    img = comp(img, C('B5482B'), M(dots) * pm)

    # a small fan at the top
    def fan(d, s):
        fx_, fy_ = 450, 176
        for k in range(9):
            a0 = 180 + k * 20
            d.pieslice(P([(fx_ - 54, fy_ - 54), (fx_ + 54, fy_ + 54)], s), a0 + 2, a0 + 18, fill=255)
        ellipse(d, s, fx_, fy_, 26, 26, fill=0)
        d.rectangle(P([(fx_ - 70, fy_), (fx_ + 70, fy_ + 4)], s), fill=255)
        d.rectangle(P([(fx_ - 44, fy_ + 10), (fx_ + 44, fy_ + 13)], s), fill=255)
        d.rectangle(P([(fx_ - 20, fy_ + 19), (fx_ + 20, fy_ + 22)], s), fill=255)
    fm = M(fan) * (y < 200)
    img = foil(img, fm, 'gold', 1.8, sh=(1, 2, 2, 0.25))
    def fan_core(d, s):
        d.pieslice(P([(450 - 18, 176 - 18), (450 + 18, 176 + 18)], s), 180, 360, fill=255)
    img = comp(img, C('B5482B'), M(fan_core))
    return finish(img, 0.1, 0.01, 503)


# ------------------------------------------------------------------ Emirati ghaf tree with a hanging cradle (newborn)
def taper(d, s, pts, w0, w1, fill=255):
    """A branch: a polyline drawn as overlapping discs that thin from w0 to w1."""
    p = np.array(pts, F)
    seg = np.linalg.norm(np.diff(p, axis=0), axis=1)
    L = np.concatenate([[0], np.cumsum(seg)])
    q = np.arange(0, L[-1], 1.5)
    xs, ys = np.interp(q, L, p[:, 0]), np.interp(q, L, p[:, 1])
    for i, (a, b) in enumerate(zip(xs, ys)):
        r = (w0 + (w1 - w0) * (q[i] / L[-1])) / 2
        d.ellipse([(a - r) * s, (b - r) * s, (a + r) * s, (b + r) * s], fill=fill)


def smooth_path(pts, n=12):
    """Catmull-Rom through the points."""
    p = [pts[0]] + list(pts) + [pts[-1]]
    out = []
    for i in range(1, len(p) - 2):
        p0, p1, p2, p3 = [np.array(v, F) for v in p[i - 1:i + 3]]
        for t in np.linspace(0, 1, n, endpoint=False):
            out.append(tuple(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3)))
    out.append(tuple(pts[-1]))
    return out


def ghaf_canopy(blobs, seed, fringe=1.0, ss=2, tint=0.0, mass=1.0):
    """Ghaf foliage: a shaded mass of fine, feathery sprigs with weeping fringes on its underside.
    blobs: (cx, cy, rx, ry) ellipses that make up the crown. Returns rgb, alpha."""
    from PIL import Image, ImageDraw
    r = rng(seed)
    def fn(d, s):
        for cx, cy, rx, ry in blobs:
            ellipse(d, s, cx, cy, rx, ry, fill=255)
    m = M(fn, 2)
    m = np.clip(warp(m, (fbm(H, W, 14, 3, seed) - 0.5) * 34, (fbm(H, W, 14, 3, seed + 1) - 0.5) * 26), 0, 1)
    hgt = blur(m, 22)
    lit = lambert(normals(hgt, 90), (-0.45, -0.75, 0.5))
    lit = np.clip(lit * 0.7 + 0.35 * sstep(0.2, 0.95, blur(m, 30)) - 0.3 * (1 - sstep(0.25, 0.75, shift(blur(m, 10), 0, -22))) + tint, 0, 1)
    tones = np.array([(64, 88, 64), (84, 110, 80), (106, 134, 96), (132, 158, 114), (164, 186, 138), (196, 212, 168)], F) / 255
    base = ramp(lit * 0.7, [(i / 5, tuple(int(v * 255) for v in tones[i])) for i in range(6)])
    base = base * (1 + 0.1 * (fbm(H, W, 70, 2, seed + 2) - 0.5))[..., None]
    soft = np.clip((blur(m, 3) - 0.35) * 2.2, 0, 1)
    im = Image.new('RGBA', (W * ss, H * ss), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    def sprig(px, py, L, ang, col, wl=4.0):
        ex, ey = px + np.cos(ang) * L, py + np.sin(ang) * L
        d.line([(px * ss, py * ss), (ex * ss, ey * ss)], fill=col, width=max(1, int(1.1 * ss)))
        for k in np.arange(2.5, L, 3.2):
            t = k / L
            qx, qy = px + (ex - px) * t, py + (ey - py) * t
            for sg in (-1, 1):
                lx, ly = qx + np.cos(ang + sg * 1.0) * wl * (1 - 0.4 * t), qy + np.sin(ang + sg * 1.0) * wl * (1 - 0.4 * t)
                d.line([(qx * ss, qy * ss), (lx * ss, ly * ss)], fill=col, width=max(1, int(1.0 * ss)))
    ys, xs = np.nonzero(m > 0.35)
    pick = r.choice(len(xs), min(len(xs), int(len(xs) / 34)), replace=False)
    order = sorted(pick, key=lambda i: lit[ys[i], xs[i]])
    for i in order:
        px, py = xs[i] + r.random(), ys[i] + r.random()
        tv = np.clip(lit[ys[i], xs[i]] + r.normal() * 0.12, 0, 0.999) * 5.2
        c = tones[min(5, int(tv))]
        col = tuple(int(v * 255) for v in c) + (int(170 + r.random() * 85),)
        ang = np.pi / 2 + r.normal() * 0.7
        sprig(px, py, 7 + r.random() * 12, ang, col)
    # weeping fringe along the underside
    under = (m > 0.5) & (shift(m, 0, -10) < 0.4)
    ys2, xs2 = np.nonzero(under)
    if len(xs2):
        pick2 = r.choice(len(xs2), min(len(xs2), int(len(xs2) * 0.22 * fringe)), replace=False)
        for i in pick2:
            px, py = xs2[i] + r.random(), ys2[i] - 4
            c = tones[int(r.integers(1, 4))]
            col = tuple(int(v * 255) for v in c) + (int(150 + r.random() * 90),)
            ang = np.pi / 2 + r.normal() * 0.22
            sprig(px, py, 16 + r.random() ** 2 * 40, ang, col, 4.6)
    im = im.resize((W, H), Image.LANCZOS)
    st = np.asarray(im).astype(F) / 255
    rgb = comp(base, st[..., :3], st[..., 3])
    a = np.clip(np.maximum(soft * 0.96 * mass, st[..., 3]), 0, 1)
    return rgb, a


def ghaf_crown(xs_, ys_, seed, fringe=1.0, tint=0.0, depth=190, ss=2):
    """A ghaf crown that fills the top of the card down to a wavy underside through (xs_, ys_):
    fuzzy edge, big soft clumps of light and shade, fine feathery sprigs and a weeping fringe."""
    from PIL import Image, ImageDraw
    r = rng(seed)
    x, y = grid(H, W)
    under_y = np.interp(np.arange(W, dtype=F), xs_, ys_)
    under_y = blur(under_y[None, :].repeat(3, 0), 6)[1]
    b = under_y[None, :] + (fbm(H, W, 22, 3, seed) - 0.5) * 34 + (fbm(H, W, 7, 3, seed + 1) - 0.5) * 26
    m = sstep(b + 3, b - 3, y)
    dep = np.clip((b - y) / depth, 0, 1)
    clump = fbm(H, W, 6, 4, seed + 2)
    lit = np.clip(0.12 + 0.5 * dep ** 0.6 + 0.62 * (clump - 0.5) + tint, 0, 1)
    tones = np.array([(64, 88, 64), (84, 110, 80), (106, 134, 96), (132, 158, 114), (164, 186, 138), (196, 212, 168)], F) / 255
    base = ramp(lit * 0.72, [(i / 5, tuple(int(v * 255) for v in tones[i])) for i in range(6)])
    base = base * (1 + 0.1 * (fbm(H, W, 70, 2, seed + 3) - 0.5))[..., None]
    im = Image.new('RGBA', (W * ss, H * ss), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    def sprig(px, py, L, ang, col, wl=4.0):
        ex, ey = px + np.cos(ang) * L, py + np.sin(ang) * L
        d.line([(px * ss, py * ss), (ex * ss, ey * ss)], fill=col, width=max(1, int(1.1 * ss)))
        for k in np.arange(2.5, L, 3.2):
            t = k / L
            qx, qy = px + (ex - px) * t, py + (ey - py) * t
            for sg in (-1, 1):
                lx, ly = qx + np.cos(ang + sg * 1.0) * wl * (1 - 0.4 * t), qy + np.sin(ang + sg * 1.0) * wl * (1 - 0.4 * t)
                d.line([(qx * ss, qy * ss), (lx * ss, ly * ss)], fill=col, width=max(1, int(1.0 * ss)))
    ys, xs = np.nonzero(m > 0.4)
    pick = r.choice(len(xs), min(len(xs), int(len(xs) / 30)), replace=False)
    for i in sorted(pick, key=lambda i: lit[ys[i], xs[i]]):
        tv = np.clip(lit[ys[i], xs[i]] + r.normal() * 0.13, 0, 0.999) * 5.2
        c = tones[min(5, int(tv))]
        sprig(xs[i] + r.random(), ys[i] + r.random(), 7 + r.random() * 12, np.pi / 2 + r.normal() * 0.75, tuple(int(v * 255) for v in c) + (int(170 + r.random() * 85),))
    under = (m > 0.5) & (shift(m, 0, -10) < 0.4)
    ys2, xs2 = np.nonzero(under)
    weep = fbm(1, W, 10, 2, seed + 4)[0]
    if len(xs2):
        pick2 = r.choice(len(xs2), min(len(xs2), int(len(xs2) * 0.3 * fringe)), replace=False)
        for i in pick2:
            c = tones[int(r.integers(1, 4))]
            Lw = 14 + (r.random() ** 2) * 26 + weep[xs2[i]] * 34
            sprig(xs2[i] + r.random(), ys2[i] - 4, Lw, np.pi / 2 + r.normal() * 0.2, tuple(int(v * 255) for v in c) + (int(150 + r.random() * 90),), 4.6)
    im = im.resize((W, H), Image.LANCZOS)
    st = np.asarray(im).astype(F) / 255
    rgb = comp(base, st[..., :3], st[..., 3])
    a = np.clip(np.maximum(np.clip((blur(m, 2.5) - 0.3) * 2.4, 0, 1) * 0.96, st[..., 3]), 0, 1)
    return rgb, a


def d_ghaf():
    x, y = grid(H, W)
    img = ystops([(0, 'C5DAE3'), (420, 'DDE4E0'), (860, 'F2E3D4'), (1220, 'F6D6C2'), (1330, 'F3C6AC')])
    img = glow(img, 250, 1330, 420, 'FFE9C8', 0.32)
    img = glow(img, 250, 1330, 120, 'FFF6E4', 0.45)
    # a few soft clouds near the horizon
    cl = np.clip((fbm(H, W, 3.2, 5, 601) - 0.52) * 3.2, 0, 1) * sstep(900, 1100, y) * sstep(1330, 1180, y)
    img = comp(img, C('FFF4EA'), cl * 0.45)
    # far dunes, then the near sand with wind ripples
    from designs_h import crest as _crest
    yc1 = _crest(1352, [(120, 300, 46, 0.3), (520, 320, 34, -0.2), (900, 300, 52, 0.2)], 602, 2)
    img, _ = dune(img, yc1, [(0, 'F0C9A9'), (0.5, 'E6B994'), (1, 'E2B28C')], 120, 603, face=0.08, rim='FFF0DE', rimk=0.35, tex=0.03)
    yc2 = _crest(1428, [(-60, 360, 40, 0.3), (380, 380, 30, -0.2), (980, 300, 44, 0.1)], 604, 2)
    img, gm = dune(img, yc2, [(0, 'F3D6B4'), (0.4, 'EDCBA2'), (1, 'E1B98E')], 190, 605, face=0.07, rim='FFF6E8', rimk=0.4, tex=0.03)
    ph = (np.clip(y - 1420, 0, None) ** 0.8) * 0.55 + (fbm(H, W, 6, 3, 606) - 0.5) * 20 + x * 0.03
    img = img * (1 - 0.045 * (0.5 + 0.5 * np.sin(ph)) * gm * sstep(1430, 1500, y))[..., None]

    # back foliage first, then the limbs, then the front clumps: gaps show sky and branches
    brgb, ba = ghaf_crown([0, 160, 330, 480, 640, 800, 900], [170, 196, 178, 200, 186, 236, 270], 609, 0.5, tint=-0.14, depth=150)
    brgb = brgb * 0.9 + C('B8C6B8') * 0.1
    img = comp(img, brgb, ba)
    trunk = smooth_path([(804, 1508), (792, 1400), (800, 1230), (788, 1060), (794, 900), (784, 740), (788, 600), (768, 470), (724, 380), (660, 310)])
    br = [
        (smooth_path([(782, 520), (700, 420), (600, 352), (500, 318), (390, 306), (270, 318), (150, 306)]), 30, 6),
        (smooth_path([(788, 560), (840, 470), (890, 420), (930, 400)]), 24, 8),
        (smooth_path([(792, 880), (846, 820), (896, 796), (930, 790)]), 18, 6),
        (smooth_path([(730, 386), (650, 300), (540, 236), (420, 196), (270, 174), (110, 168)]), 24, 5),
        (smooth_path([(668, 318), (650, 210), (630, 120), (600, 50)]), 20, 5),
        (smooth_path([(560, 236), (530, 160), (490, 96)]), 10, 3),
        (smooth_path([(400, 306), (350, 250), (300, 226)]), 9, 3),
        (smooth_path([(798, 1000), (710, 996), (620, 1008), (540, 1022), (430, 1026), (330, 1018), (262, 1002)]), 36, 6),
        (smooth_path([(470, 1026), (420, 990), (384, 958)]), 9, 3),
    ]
    def wood(d, s):
        taper(d, s, trunk, 72, 34)
        taper(d, s, smooth_path([(788, 1462), (760, 1494), (728, 1512)]), 30, 8)
        taper(d, s, smooth_path([(818, 1462), (842, 1494), (872, 1508)]), 30, 8)
        for pts, w0, w1 in br:
            taper(d, s, pts, w0, w1)
    wm = M(wood, 2)
    bark = np.zeros((H, W, 3), F) + C('76584A')
    furrow = 0.5 + 0.5 * np.sin(x * 0.5 + (fbm(H, W, 18, 3, 607) - 0.5) * 18 + y * 0.02)
    bark = bark * (0.82 + 0.22 * furrow + 0.12 * (fbm(H, W, 50, 2, 608) - 0.5))[..., None]
    lit = np.clip(wm - shift(wm, 6, 0), 0, 1)
    bark = bark + blur(lit, 3)[..., None] * C('C9A488') * 0.35
    dk = np.clip(wm - shift(wm, -7, 0), 0, 1)
    bark = bark * (1 - blur(dk, 3) * 0.35)[..., None]
    img = shadow(img, wm, -6, 8, 10, 0.18, color=C('7A5A50'))
    img = comp(img, bark, wm)
    # front crown: a wavy underside with two openings where the limbs show
    frgb, fa = ghaf_crown([0, 70, 150, 240, 300, 338, 376, 460, 540, 574, 608, 690, 770, 830, 900],
                          [236, 266, 292, 288, 262, 176, 262, 304, 296, 196, 290, 322, 372, 424, 436], 614)
    img = shadow(img, fa, -5, 12, 16, 0.12, color=C('7A8A70'))
    img = comp(img, frgb, fa)
    tip = [(300, 998, 56, 13), (236, 1004, 40, 11), (356, 990, 40, 11), (404, 966, 24, 9), (690, 994, 36, 9), (880, 792, 54, 12), (912, 404, 30, 10)]
    trgb, ta = ghaf_canopy(tip, 613, 2.6, mass=0.25)
    img = comp(img, trgb, ta)

    # the cradle (mahd) hanging on four ropes from the low branch
    cx0, cx1, rimy = 446, 650, 1160
    def ropes(d, s):
        for (ax, ay), (bx, by) in [((486, 1030), (cx0 - 1, rimy - 40)), ((486, 1030), (cx0 + 40, rimy - 4)), ((612, 1026), (cx1 + 1, rimy - 40)), ((612, 1026), (cx1 - 40, rimy - 4))]:
            line(d, s, [(ax, ay), (bx, by)], 2.2)
    rm = M(ropes)
    img = comp(img, C('A88A6A'), rm)
    img = comp(img, C('6A5240'), np.clip(rm - shift(rm, -1, 0), 0, 1) * 0.6)
    def knots(d, s):
        for kx, ky in ((486, 1031), (612, 1027)):
            ellipse(d, s, kx, ky, 6, 5, fill=255)
    img = comp(img, C('8A6A4E'), M(knots))
    def body(d, s):
        bot = bez3((cx0, rimy), (cx0 + 4, rimy + 86), (cx1 - 4, rimy + 86), (cx1, rimy))
        d.polygon(P([(cx0 - 4, rimy - 6)] + bot + [(cx1 + 4, rimy - 6)], s), fill=255)
    bm = M(body)
    wood_c = ystops([(rimy - 8, 'D29A68'), (rimy + 34, 'B07648'), (rimy + 70, '84522F')])
    wood_c = wood_c * (1 + 0.05 * np.sin(y * 0.8 + (fbm(H, W, 20, 2, 610) - 0.5) * 10))[..., None]
    wood_c = wood_c * (1 - 0.18 * sstep(0.55, 1.0, np.abs(x - (cx0 + cx1) / 2) / ((cx1 - cx0) / 2)))[..., None]
    img = shadow(img, bm, -3, 8, 8, 0.22, color=C('6A4A3A'))
    img = comp(img, wood_c, bm)
    def band(d, s):
        d.rectangle(P([(cx0 - 4, rimy - 4), (cx1 + 4, rimy + 3)], s), fill=255)
        d.rectangle(P([(cx0 + 2, rimy + 9), (cx1 - 2, rimy + 11)], s), fill=255)
    img = foil(img, M(band) * bm, 'gold', 1.6, sh=None)
    def pillow(d, s):
        ellipse(d, s, 486, rimy - 10, 30, 14, fill=255)
    pm = M(pillow)
    img = shadow(img, pm, -2, 2, 3, 0.2)
    img = comp(img, ystops([(rimy - 26, 'FFFBF4'), (rimy - 2, 'EADCCB')]), pm)
    def blanket(d, s):
        top = [(524, rimy - 10), (630, rimy - 12)]
        hem = [(634, rimy + 40), (618, rimy + 50), (600, rimy + 44), (582, rimy + 52), (564, rimy + 45), (546, rimy + 52), (528, rimy + 44), (518, rimy + 36)]
        d.polygon(P(top + hem, s), fill=255)
    blm = M(blanket)
    bcol = ystops([(rimy - 12, 'F8E3DC'), (rimy + 50, 'EBC9C0')])
    folds = 0.5 + 0.5 * np.sin((x - 520) * 0.16 + (y - rimy) * 0.05)
    bcol = bcol * (1 - 0.09 * folds * sstep(rimy - 4, rimy + 30, y))[..., None]
    bcol = comp(bcol, C('FFF6F0'), (np.abs(y - (rimy - 6)) < 2.2).astype(F) * 0.8)
    pal = ['3A2A2A', 'F6EEE0', 'C4566A', 'E8B860', '9CCBC0']
    g = sadu_rows(W // 2 + 1, 4, 6)
    srgb, _ = cells_to_img(g, pal, 2, 1, 0, 0, 611)
    hem_y = rimy + 22
    hb = min(g.shape[0], 22)
    sb = np.zeros((H, W, 3), F)
    sb[hem_y:hem_y + hb] = srgb[:hb]
    hm = np.zeros((H, W), F)
    hm[hem_y:hem_y + hb] = 1
    bcol = comp(bcol, sb, hm)
    img = shadow(img, blm, -2, 4, 4, 0.25)
    img = comp(img, bcol, blm)
    def posts(d, s):
        for px in (cx0 - 1, cx1 + 1):
            d.rounded_rectangle(P([(px - 4, rimy - 30), (px + 4, rimy + 14)], s), radius=3 * s, fill=255)
            ellipse(d, s, px, rimy - 36, 8, 8, fill=255)
    psm = M(posts)
    img = shadow(img, psm, -2, 3, 3, 0.25)
    img = comp(img, ystops([(rimy - 44, 'C88A56'), (rimy + 14, '8A5632')]), psm)
    img = foil(img, M(lambda d, s: [ellipse(d, s, px, rimy - 36, 4, 4, fill=255) for px in (cx0 - 1, cx1 + 1)]), 'gold', 1.5, sh=None)
    # a small gold crescent and star charm hanging from the branch
    def charm(d, s):
        line(d, s, [(548, 1032), (548, 1084)], 1.2)
    img = comp(img, C('B8925A'), M(charm))
    def moon_star(d, s):
        ellipse(d, s, 548, 1098, 13, 13, fill=255)
        ellipse(d, s, 554, 1094, 11, 11, fill=0)
        d.polygon(P(star_points(536, 1104, 5, 5, 0.45, -np.pi / 2), s), fill=255)
    img = foil(img, M(moon_star), 'gold', 2, sh=(-1, 3, 3, 0.3))
    # the cradle's soft shadow on the sand far below
    sh_ = np.exp(-(((x - 520) / 120) ** 2 + ((y - 1478) / 12) ** 2))
    img = img * (1 - 0.12 * sh_)[..., None]
    # two birds far off over the dunes
    def birds(d, s):
        for bx, by, sc in ((172, 1196, 1.0), (214, 1170, 0.8)):
            d.line(P([(bx - 9 * sc, by - 3 * sc), (bx - 4 * sc, by - 5 * sc), (bx, by), (bx + 4 * sc, by - 5 * sc), (bx + 9 * sc, by - 3 * sc)], s), fill=255, width=max(1, int(1.6 * s)), joint='curve')
    img = comp(img, C('8A7468'), M(birds) * 0.8)
    return finish(img, 0.1, 0.01, 612)
