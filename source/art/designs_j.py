"""Invitation backgrounds, part J: Emirati perfume and incense niches, Egyptian paper kites over Cairo rooftops, Gulf camel and calf in letterpress."""
import numpy as np
import cv2
from kit import *  # noqa: F401,F403
from kit import shadow, shift, PAL, SILVER, H, W, C, F, P, M, rgba, foil, paint, layer, vgrad, glow, plaster, star_points, ellipse, line, bez, bez3, emboss, finish, fbm, blur, grain, comp, gold_render, grid, rng, warp, hexc, normals, lambert, spec, ramp, norm01, pointed_arch
from lib import GOLD
from designs_g import sstep, path_frame, resample
from designs_h import ystops


def unit3(v):
    v = np.array(v, F)
    return v / np.linalg.norm(v)


# ------------------------------------------------------------------ turned / revolved objects seen from the front
def revolve(cx, prof, ss=2):
    """Surface of revolution around x=cx. prof = [(y, r), ...] top to bottom.
    Returns mask, normals (H,W,3), sx (signed x across the body, -1..1)."""
    ys = np.array([p[0] for p in prof], F)
    rs = np.array([p[1] for p in prof], F)
    y0, y1 = int(np.floor(ys.min())) - 2, int(np.ceil(ys.max())) + 2
    rmax = rs.max() + 2
    x0, x1 = int(np.floor(cx - rmax)), int(np.ceil(cx + rmax))
    hh, ww = (y1 - y0) * ss, (x1 - x0) * ss
    yy, xx = np.mgrid[0:hh, 0:ww].astype(F)
    py = (yy + 0.5) / ss + y0
    px = (xx + 0.5) / ss + x0
    r = np.interp(py, ys, rs, left=0, right=0)
    dr = np.gradient(np.interp(np.arange(y0, y1, 1.0 / ss, dtype=F) + 0.5 / ss, ys, rs, left=0, right=0), 1.0 / ss)
    dr = np.repeat(dr[:, None], ww, 1)[:hh]
    inside = (np.abs(px - cx) < r) & (py >= ys.min()) & (py <= ys.max())
    sx = np.clip((px - cx) / np.maximum(r, 1e-3), -1, 1)
    cz = np.sqrt(np.clip(1 - sx * sx, 0, 1))
    n = np.dstack([sx, -dr * cz, cz])
    n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-6)
    edge = np.clip((r - np.abs(px - cx)) * ss * 0.5, 0, 1) * inside
    def down(a):
        return cv2.resize(a.astype(F), (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA)
    m = np.zeros((H, W), F)
    N = np.zeros((H, W, 3), F)
    N[..., 2] = 1
    S = np.zeros((H, W), F)
    ya, yb, xa, xb = max(0, y0), min(H, y1), max(0, x0), min(W, x1)
    sl = (slice(ya - y0, yb - y0), slice(xa - x0, xb - x0))
    m[ya:yb, xa:xb] = down(edge)[sl]
    nd = np.dstack([down(n[..., i]) for i in range(3)])
    nd /= np.maximum(np.linalg.norm(nd, axis=2, keepdims=True), 1e-6)
    N[ya:yb, xa:xb] = nd[sl]
    S[ya:yb, xa:xb] = down(sx)[sl]
    return m, N, S


def metal_shade(N, pal, light, amb=0.22, k=0.62, env=0.18, sp=0.9, pw=60):
    dif = np.clip((N * light).sum(2), 0, 1)
    e = 0.5 + 0.5 * np.sin(N[..., 0] * 4.6 + N[..., 1] * 2.2)
    t = amb + k * dif + env * e
    col = ramp(t, pal)
    hv = unit3(light + np.array([0, 0, 1], F))
    s = np.clip((N * hv).sum(2), 0, 1) ** pw
    return np.clip(col + s[..., None] * sp, 0, 1)


def glass_shade(N, S, m, col, light, facets=0, dark=0.35):
    """Coloured glass: bright where light passes straight through, deep and reflective at the rims."""
    if facets:
        th = np.arcsin(np.clip(S, -1, 1))
        step = np.pi / facets
        thq = np.round(th / step) * step
        sx = np.sin(thq)
        cz = np.cos(thq)
        Nf = np.dstack([sx, N[..., 1] * 0.6, cz])
        Nf /= np.maximum(np.linalg.norm(Nf, axis=2, keepdims=True), 1e-6)
        facet_tone = 0.86 + 0.14 * np.cos(thq * 3.1 + 0.6)
    else:
        Nf = N
        facet_tone = 1.0
    c = np.array(C(col), F)
    nz = np.clip(Nf[..., 2], 0, 1)
    through = 0.35 + 0.95 * nz ** 1.6
    body = c[None, None, :] * (through * facet_tone)[..., None]
    rim = (1 - nz) ** 2.2
    body = body * (1 - dark * rim)[..., None] + rim[..., None] * c * 0.25
    hv = unit3(light + np.array([0, 0, 1], F))
    s = np.clip((Nf * hv).sum(2), 0, 1) ** 70
    streak = np.exp(-((S + 0.52) / 0.09) ** 2) * 0.55 + np.exp(-((S - 0.62) / 0.05) ** 2) * 0.22
    out = body + (s * 0.9 + streak)[..., None] * np.array([1.0, 0.97, 0.92], F)
    # light focused through the glass gathers low in the body
    return np.clip(out, 0, 1)


def strands(src, h, seed, n=4, spread=1.0, lean=0.0, width=2.2):
    """Wisps of incense smoke rising from src, curling and thinning as they climb. Returns alpha."""
    x0, y0 = src
    r = rng(seed)
    acc = np.zeros((H, W), F)
    for k in range(n):
        ph = r.random() * 6.28
        fr = 5.5 + r.random() * 3.5
        amp = (18 + r.random() * 26) * spread
        dr = (r.random() - 0.5) * 70 * spread + lean
        t = np.linspace(0, 1, 420)
        yy = y0 - t * h * (0.82 + 0.25 * r.random())
        sw = np.sin(t * fr + ph) * amp * t ** 0.9 + np.sin(t * fr * 2.3 + ph * 1.7) * amp * 0.35 * t ** 1.4
        xx = x0 + sw + dr * t ** 1.6 + (r.random() - 0.5) * 4
        pts = list(zip(xx, yy))
        wk = width * (0.7 + 0.6 * r.random())
        def fn(d, s, pts=pts, wk=wk):
            for i in range(0, len(pts) - 6, 6):
                tt = i / len(pts)
                line(d, s, pts[i:i + 7], wk * (0.6 + 2.6 * tt), fill=int(255 * (1 - tt) ** 0.7))
        acc = np.maximum(acc, M(fn, 2))
    x, y = grid(H, W)
    up = np.clip((y0 - y) / h, 0, 1)
    dx = (fbm(H, W, 7, 3, seed + 1) - 0.5) * 60 * up
    dy = (fbm(H, W, 7, 3, seed + 2) - 0.5) * 30 * up
    acc = warp(acc, dx, dy)
    a = blur(acc, 1.0) * 0.6 * (1 - 0.5 * up) + blur(acc, 5) * 0.55 + blur(acc, 16) * 0.4
    return np.clip(a * (1 - up) ** 0.6, 0, 1)


# ------------------------------------------------------------------ Emirati majlis wall at night: three gypsum niches holding a mabkhara, a rosewater sprinkler and oud bottles
def d_bakhoor():
    x, y = grid(H, W)
    wall = plaster('491A3D', 941, amt=0.06)
    # lime wash: soft cloudy variation in the plum
    cloud = fbm(H, W, 3, 4, 942)
    wall = wall * (0.92 + 0.16 * cloud)[..., None]
    NICHES = [(118, 282, 368, 0), (350, 550, 318, 0), (618, 782, 368, 0)]  # x0, x1, spring y
    AK = 0.6
    FLOOR = 606
    # ---- light: each niche is lit from inside; the glow spills onto the wall around it
    lit = np.zeros((H, W), F)
    for x0, x1, ys, _ in NICHES:
        cx = (x0 + x1) / 2
        lit += np.exp(-(((x - cx) / ((x1 - x0) * 0.95)) ** 2 + ((y - (ys + FLOOR) / 2) / 300) ** 2))
    lit = np.clip(lit, 0, 1.4)
    fall = 0.5 + 0.5 * sstep(1600, 640, y)
    wall = wall * (0.62 + 0.5 * lit * 0.55 + 0.25 * fall)[..., None]
    wall = wall + (lit * 0.06)[..., None] * C('FFB46A')
    # a quiet incised trellis in the lime plaster, barely lighter than the wall
    def trellis(d, s):
        for k in range(-14, 16):
            x0_ = k * 76
            d.line([(x0_ * s, 0), ((x0_ + 1600 * 0.62) * s, 1600 * s)], fill=255, width=int(1.6 * s))
            d.line([((x0_ + 1600 * 0.62) * s, 0), (x0_ * s, 1600 * s)], fill=255, width=int(1.6 * s))
    tr = M(trellis, 2)
    dots = M(lambda d, s: [ellipse(d, s, k * 76 + (j % 2) * 38, j * 61.3, 2.6, 2.6, fill=255) for j in range(28) for k in range(-1, 14)], 2)
    tr = np.clip(tr * 0.8 + dots, 0, 1) * (0.25 + 0.75 * sstep(1520, 700, y))
    wall = wall * (1 + 0.04 * tr)[..., None] + (tr * 0.008)[..., None] * C('FFD9A8')
    img = wall.copy()

    # ---- carved gypsum: frames around the niches, a ledge under them and a low frieze near the floor
    light = unit3([-0.35, -0.75, 0.55])
    outer = np.zeros((H, W), F)
    inner = np.zeros((H, W), F)
    backs = []
    for i, (x0, x1, ys, _) in enumerate(NICHES):
        po, _ = pointed_arch(x0 - 22, x1 + 22, ys, FLOOR + 6, k=AK)
        pi_, apex = pointed_arch(x0, x1, ys, FLOOR, k=AK)
        pb, _ = pointed_arch(x0 + 16, x1 - 16, ys + 8, FLOOR, k=AK)
        outer = np.maximum(outer, M(lambda d, s, po=po: d.polygon(P(po, s), fill=255)))
        mi = M(lambda d, s, pi_=pi_: d.polygon(P(pi_, s), fill=255))
        mb = M(lambda d, s, pb=pb: d.polygon(P(pb, s), fill=255))
        inner = np.maximum(inner, mi)
        backs.append((mi, mb, x0, x1, ys, apex))
    band = np.clip(outer - inner, 0, 1)
    # the band carries a carved pattern: a row of small rosettes between two beads
    def carve(d, s):
        for x0, x1, ys, _ in NICHES:
            for off in (-19, -3):
                po2, _ = pointed_arch(x0 + off, x1 - off, ys, FLOOR + 6, k=AK)
                d.line(P(po2[1:-1], s), fill=255, width=int(2.0 * s))
            # a row of small triangles pointing into the niche, the Gulf gypsum sawtooth
            pm, _ = pointed_arch(x0 - 11, x1 + 11, ys, FLOOR + 6, k=AK)
            pts = resample(pm[1:-1], 1.0)
            pts = pts[pts[:, 1] < FLOOR - 2]
            _, tg, nn, _ = path_frame(pts)
            for j in range(3, len(pts) - 6, 12):
                px, py = pts[j]
                tx, ty = tg[j]
                nx, ny = nn[j]
                tri = [(px - tx * 5 - nx * 4, py - ty * 5 - ny * 4), (px + tx * 5 - nx * 4, py + ty * 5 - ny * 4), (px + nx * 5, py + ny * 5)]
                d.polygon(P(tri, s), fill=255)
    cv = M(carve, 3) * band
    hgt = blur(band, 3.5) * 0.8 + blur(cv, 1.2) * 0.5
    n = normals(hgt, 7)
    gyp = np.zeros((H, W, 3), F) + C('EEDDC2')
    dif = np.clip((n * light).sum(2), 0, 1)
    gyp = gyp * (0.5 + 0.62 * dif)[..., None]
    glowb = np.zeros((H, W), F)
    for x0, x1, ys, _ in NICHES:
        glowb += np.exp(-(((x - (x0 + x1) / 2) / 160) ** 2 + ((y - 470) / 260) ** 2))
    gyp = gyp * (0.66 + 0.42 * np.clip(glowb, 0, 1))[..., None]
    gyp = gyp * (0.97 + 0.06 * fbm(H, W, 60, 2, 943))[..., None] * np.array([1.0, 0.95, 0.85], F)
    img = shadow(img, band, 0, 6, 8, 0.45, color=C('12040E'))
    img = comp(img, gyp, band)

    # ---- inside the niches: warm plaster, side walls in shade, a downlight on the back wall
    for mi, mb, x0, x1, ys, apex in backs:
        cx = (x0 + x1) / 2
        side = np.clip(mi - mb, 0, 1)
        back = np.zeros((H, W, 3), F) + C('E2BF8C')
        cone = np.exp(-((x - cx) / ((x1 - x0) * 0.32 + (y - apex) * 0.32)) ** 2) * sstep(apex - 10, apex + 70, y)
        bl = 0.42 + 0.7 * cone * (1 - 0.35 * sstep(apex, FLOOR, y)) + 0.2 * sstep(apex + 160, FLOOR, y)
        back = back * bl[..., None] * (0.96 + 0.08 * fbm(H, W, 30, 3, 944))[..., None]
        back = back * (1 - 0.5 * sstep(apex + 70, apex - 6, y))[..., None]
        sw = np.zeros((H, W, 3), F) + C('A06A48')
        sw = sw * (0.5 + 0.35 * sstep(apex + 40, FLOOR, y))[..., None] * np.where(x < cx, 0.85, 0.62)[..., None]
        img = comp(img, sw, side)
        img = comp(img, back, mb)
        # floor of the niche, seen just from below its lip
        fl = mb * sstep(FLOOR - 16, FLOOR - 10, y)
        img = comp(img, np.zeros((H, W, 3), F) + C('8C5A3A'), fl * 0.55)
        # soft shadow cast by the arch on the top of the back wall
        img = img * (1 - 0.45 * mi * sstep(apex + 90, apex, y))[..., None]

    # ---- the objects
    # centre: a mabkhara in dark lacquered wood with gold mounts, embers glowing
    cxm = 450
    lightc = unit3([-0.3, -0.85, 0.45])
    wood_prof = [(462, 58), (468, 58), (472, 54), (488, 44), (504, 34), (516, 29), (528, 29), (540, 34), (556, 42), (566, 46), (570, 46)]
    mw, Nw, Sw = revolve(cxm, wood_prof)
    # square sections read better than round: flatten the normals into facets
    Nq = Nw.copy()
    Nq[..., 0] = np.sign(Nw[..., 0]) * np.clip(np.abs(Nw[..., 0]) * 1.6 - 0.25, 0, 0.92)
    Nq /= np.maximum(np.linalg.norm(Nq, axis=2, keepdims=True), 1e-6)
    wd = np.zeros((H, W, 3), F) + C('4A1D14')
    dif = np.clip((Nq * lightc).sum(2), 0, 1)
    wd = wd * (0.35 + 0.9 * dif)[..., None]
    grain_ = 0.9 + 0.12 * np.sin(y * 0.9 + fbm(H, W, 20, 2, 945) * 9)
    wd = wd * grain_[..., None]
    hv = unit3(lightc + np.array([0, 0, 1], F))
    wd = wd + (np.clip((Nq * hv).sum(2), 0, 1) ** 40 * 0.35)[..., None]
    img = shadow(img, mw, 6, 4, 6, 0.4)
    img = comp(img, np.clip(wd, 0, 1), mw)
    # gold mounts: top rim, waist ring, base plinth and feet, studs
    gm_prof_top = [(452, 64), (456, 66), (462, 66), (466, 62)]
    gm_ring = [(522, 32), (525, 33.5), (530, 33.5), (533, 32)]
    gm_base = [(568, 50), (572, 56), (588, 56), (592, 52)]
    for prof, sp_ in ((gm_prof_top, 1.0), (gm_ring, 0.9), (gm_base, 1.0)):
        mg, Ng, _ = revolve(cxm, prof)
        Ng[..., 0] = np.sign(Ng[..., 0]) * np.clip(np.abs(Ng[..., 0]) * 1.5 - 0.2, 0, 0.92)
        Ng /= np.maximum(np.linalg.norm(Ng, axis=2, keepdims=True), 1e-6)
        img = comp(img, metal_shade(Ng, GOLD, lightc, sp=sp_), mg)
    feet = M(lambda d, s: [ellipse(d, s, fx, 597, 9, 7, fill=255) for fx in (cxm - 44, cxm + 44)])
    img = foil(img, feet, 'gold', width=3, sh=(2, 3, 3, 0.4))
    studs = M(lambda d, s: [ellipse(d, s, cxm + dx_, yy_, 4.2, 4.2, fill=255) for dx_, yy_ in ((-30, 482), (0, 484), (30, 482), (-22, 552), (0, 554), (22, 552))])
    img = foil(img, studs, 'gold', width=2, sh=(1, 2, 2, 0.4))
    mirror = M(lambda d, s: [d.polygon(P(star_points(cxm + dx_, 546 if abs(dx_) < 1 else 543, 7, 8, 0.55), s), fill=255) for dx_ in (-24, 24)])
    img = foil(img, mirror, 'silver', width=2, sh=None)
    # embers and their glow
    emb = M(lambda d, s: ellipse(d, s, cxm, 452, 46, 9, fill=255))
    ecol = np.zeros((H, W, 3), F) + C('FF7A2A')
    ecol = ecol * (0.6 + 0.7 * fbm(H, W, 40, 2, 946))[..., None]
    img = comp(img, np.clip(ecol, 0, 1), emb * sstep(452, 446, y))
    img = glow(img, cxm, 448, 70, 'FF9A4A', 0.22)
    img = glow(img, cxm, 450, 24, 'FFD08A', 0.35)

    # left: a silver rosewater sprinkler (mrash) and a small ruby bottle
    cxl = 186
    mr_prof = [(346, 1.5), (350, 4), (358, 5.5), (364, 5), (376, 4.6), (418, 5.6), (428, 10), (434, 11), (440, 10), (450, 6.5), (474, 7.5), (492, 17), (510, 32), (530, 39), (548, 38), (566, 29), (576, 17), (582, 13), (590, 19), (598, 23), (602, 23)]
    mm, Nm, _ = revolve(cxl, mr_prof)
    lightl = unit3([0.25, -0.85, 0.5])
    img = shadow(img, mm, 5, 4, 5, 0.38)
    img = comp(img, metal_shade(Nm, SILVER, lightl, amb=0.28, k=0.58, env=0.2), mm)
    for prof in ([(424, 8.5), (428, 10.5), (432, 10.5), (436, 8.5)], [(488, 14), (492, 18), (496, 20), (500, 18)], [(578, 15), (582, 17), (586, 17), (590, 15)]):
        mg, Ng, _ = revolve(cxl, prof)
        img = comp(img, metal_shade(Ng, GOLD, lightl), mg)
    # engraved leaves on the bulb
    eng = M(lambda d, s: [line(d, s, bez((cxl + dx_ * 0.2, 548), (cxl + dx_ * 0.8, 520), (cxl + dx_, 500), 10), 1.4) for dx_ in (-30, -12, 12, 30)])
    img = img * (1 - 0.35 * eng * mm)[..., None]
    rb_prof = [(548, 5), (552, 8), (558, 8), (562, 6), (566, 9), (574, 22), (586, 27), (598, 24), (602, 20), (604, 16)]
    rbm, Nrb, Srb = revolve(250, rb_prof)
    img = shadow(img, rbm, 4, 3, 4, 0.35)
    img = comp(img, glass_shade(Nrb, Srb, rbm, 'B0213A', lightl), rbm * sstep(560, 566, y) + rbm * (y < 560) * 0)
    capm, Ncap, _ = revolve(250, [(540, 4), (542, 7), (552, 8.5), (562, 7)])
    img = comp(img, metal_shade(Ncap, GOLD, lightl), capm)
    img = glow(img, 250, 606, 26, 'FF4A5A', 0.12)

    # right: a tall faceted amethyst oud bottle with a gold dauber, and a round emerald one
    cxr = 676
    lightr = unit3([-0.45, -0.8, 0.45])
    ob_prof = [(470, 9), (478, 11), (490, 16), (508, 25), (530, 33), (552, 36), (572, 33), (588, 26), (598, 19), (604, 15)]
    obm, Nob, Sob = revolve(cxr, ob_prof)
    img = shadow(img, obm, 5, 4, 6, 0.4)
    img = comp(img, glass_shade(Nob, Sob, obm, '6A2E8C', lightr, facets=7), obm)
    # perfume oil inside, a little darker, with a bright meniscus
    oil = obm * sstep(512, 516, y)
    img = img * (1 - 0.22 * oil)[..., None]
    men = obm * np.exp(-((y - 514) / 1.6) ** 2)
    img = img + (men * 0.35)[..., None]
    for prof in ([(456, 8), (460, 12), (468, 12.5), (474, 10)], [(352, 1), (358, 2.6), (420, 4.2), (456, 6.5)], [(414, 5), (420, 8.5), (428, 8.5), (434, 5)]):
        mg, Ng, _ = revolve(cxr, prof)
        img = comp(img, metal_shade(Ng, GOLD, lightr), mg)
    eb_prof = [(536, 5), (540, 8), (546, 8), (552, 7), (558, 12), (568, 22), (582, 26), (594, 24), (602, 18), (605, 14)]
    ebm, Neb, Seb = revolve(752, eb_prof)
    img = shadow(img, ebm, 4, 3, 4, 0.35)
    img = comp(img, glass_shade(Neb, Seb, ebm, '1E7A52', lightr, facets=9), ebm * sstep(552, 556, y))
    capm, Ncap, _ = revolve(752, [(522, 3), (526, 7), (548, 8), (554, 7)])
    img = comp(img, metal_shade(Ncap, GOLD, lightr), capm)
    img = glow(img, 676, 606, 40, 'B07AD8', 0.1)
    img = glow(img, 752, 606, 26, '4ACF8A', 0.1)

    # ---- the ledge under the niches
    led = M(lambda d, s: d.rectangle([0, (FLOOR + 2) * s, W * s, (FLOOR + 40) * s], fill=255))
    lh = np.clip((y - FLOOR - 2) / 38, 0, 1)
    prof = 0.6 + 0.4 * np.sin(lh * np.pi * 1.0) - 0.25 * np.exp(-((lh - 0.78) / 0.06) ** 2) + 0.18 * np.exp(-((lh - 0.2) / 0.08) ** 2)
    lcol = np.zeros((H, W, 3), F) + C('EAD6B4')
    lcol = lcol * (prof * (0.7 + 0.4 * np.clip(glowb, 0, 1)))[..., None] * (0.97 + 0.06 * fbm(H, W, 50, 2, 947))[..., None]
    dent = M(lambda d, s: [d.polygon(P([(k * 16, FLOOR + 25), (k * 16 + 16, FLOOR + 25), (k * 16 + 8, FLOOR + 36)], s), fill=255) for k in range(58)])
    lcol = lcol * (1 - 0.28 * dent)[..., None]
    img = shadow(img, led, 0, 8, 10, 0.5, color=C('12040E'))
    img = comp(img, lcol, led)

    # ---- incense smoke rising out of the centre niche and drifting over the wall
    sm = strands((cxm, 446), 520, 951, n=5, spread=1.0, lean=-30, width=2.0)
    sm = np.maximum(sm, strands((cxm + 4, 446), 470, 952, n=3, spread=0.7, lean=40, width=1.6) * 0.8)
    img = comp(img, np.zeros((H, W, 3), F) + C('F3E6F1'), np.clip(sm * 0.62, 0, 0.75))

    # ---- a low carved frieze near the floor
    fr0 = 1488
    frz = M(lambda d, s: d.rectangle([0, fr0 * s, W * s, (fr0 + 44) * s], fill=255))
    def frp(d, s):
        for k in range(-1, 20):
            cx_ = k * 48 + 24
            d.polygon(P(star_points(cx_, fr0 + 22, 13, 8, 0.58, np.pi / 8), s), fill=255)
        d.line([(0, (fr0 + 4) * s), (W * s, (fr0 + 4) * s)], fill=255, width=int(2 * s))
        d.line([(0, (fr0 + 40) * s), (W * s, (fr0 + 40) * s)], fill=255, width=int(2 * s))
    fp = M(frp, 3)
    fh = blur(frz, 2) * 0.4 + blur(fp, 1.0) * 0.6
    nf = normals(fh, 6)
    fcol = np.zeros((H, W, 3), F) + C('E2CCA8')
    fcol = fcol * (0.55 + 0.5 * np.clip((nf * light).sum(2), 0, 1))[..., None] * 0.78
    img = shadow(img, frz, 0, -4, 8, 0.3, color=C('12040E'))
    img = comp(img, fcol, frz)
    # floor shadow below the frieze
    img = img * (1 - 0.35 * sstep(fr0 + 44, 1600, y))[..., None]
    return finish(img, 0.26, 0.012, 953)


# ------------------------------------------------------------------ Egyptian paper kites over Cairo rooftops on a summer afternoon
def kite_geom(cx, cy, R, ang, stretch=1.14):
    ca, sa = np.cos(ang), np.sin(ang)
    def T(px, py):
        return (cx + px * ca - py * sa, cy + px * sa + py * ca)
    V = [T(R * np.cos(a), R * np.sin(a) * stretch) for a in np.deg2rad([-90, -30, 30, 90, 150, 210])]
    return V, T


def kite(img, sky, cx, cy, R, ang, cols, seed, haze=0.0, fringe=None, glow_k=0.0):
    """A six-sided Egyptian kite in tissue paper, lit from behind. cols = (seg A, seg B, border, centre)."""
    x, y = grid(H, W)
    V, T = kite_geom(cx, cy, R, ang)
    inner = [(cx + (vx - cx) * 0.78, cy + (vy - cy) * 0.78) for vx, vy in V]
    core = [(cx + (vx - cx) * 0.24, cy + (vy - cy) * 0.24) for vx, vy in V]
    full = M(lambda d, s: d.polygon(P(V, s), fill=255), 2)
    rgb = np.zeros((H, W, 3), F)
    for i in range(6):
        tri = [(cx, cy), V[i], V[(i + 1) % 6]]
        mk = M(lambda d, s, tri=tri: d.polygon(P(tri, s), fill=255), 2)
        rgb = comp(rgb, np.zeros((H, W, 3), F) + C(cols[i % 2]), mk)
    inm = M(lambda d, s: d.polygon(P(inner, s), fill=255), 2)
    rgb = comp(rgb, np.zeros((H, W, 3), F) + C(cols[2]), np.clip(full - inm, 0, 1))
    cm = M(lambda d, s: d.polygon(P(core, s), fill=255), 2)
    rgb = comp(rgb, np.zeros((H, W, 3), F) + C(cols[3]), cm)
    star = M(lambda d, s: d.polygon(P(star_points(cx, cy, R * 0.13, 6, 0.5, ang - np.pi / 2), s), fill=255), 3)
    rgb = comp(rgb, np.zeros((H, W, 3), F) + C(cols[2]), star)
    # sticks and the string round the edge, seen through the paper
    def sk(d, s):
        for i in range(3):
            d.line(P([V[i], V[i + 3]], s), fill=255, width=max(1, int(R * 0.03 * s)))
        d.line(P(V + [V[0]], s), fill=200, width=max(1, int(R * 0.016 * s)))
        d.line(P(inner + [inner[0]], s), fill=110, width=max(1, int(R * 0.012 * s)))
    lines_ = M(sk, 3)
    cells = max(10, int(900 / R * 2.2))
    crinkle = fbm(H, W, cells, 4, seed)
    ridges = np.abs(np.sin((x * 0.7 + y * 0.45) / max(4, R * 0.05) + fbm(H, W, cells, 2, seed + 1) * 9))
    fib = fbm(H, W, 220, 2, seed + 2)
    billow = blur(lines_ + (1 - full), R * 0.12)
    lum = (0.9 + 0.2 * (crinkle - 0.5) + 0.05 * (ridges - 0.5) + 0.04 * (fib - 0.5)) * (1.06 - 0.24 * np.clip(billow, 0, 1))
    rgb = rgb * lum[..., None] * 1.06 + 0.03
    # the paper is folded over each stick: a slightly deeper band either side, then the stick's shadow
    rgb = rgb * (1 - 0.16 * np.clip(blur(lines_, R * 0.035) * 2.2, 0, 1))[..., None]
    rgb = rgb * (1 - 0.42 * blur(lines_, 0.6))[..., None]
    # tissue paper lets a little of the sky through
    rgb = rgb * 0.86 + sky * 0.14
    # sunlight glowing through the paper
    gl = np.exp(-(((x - cx) ** 2 + (y - cy) ** 2) / (R * R * 0.6)))
    rgb = rgb + (gl * 0.05)[..., None] * C('FFF2D0')
    sun = np.clip(1 - ((x - cx) * 0.6 + (y - cy) * 0.8) / (R * 2.2), 0.5, 1.5)
    rgb = rgb * (0.9 + 0.14 * sun)[..., None]
    edge = np.clip(full - M(lambda d, s: d.polygon(P([(cx + (vx - cx) * 0.965, cy + (vy - cy) * 0.965) for vx, vy in V], s), fill=255), 2), 0, 1)
    rgb = rgb * (1 - 0.25 * edge)[..., None]
    rgb = np.clip(rgb, 0, 1)
    if haze:
        rgb = rgb * (1 - haze) + sky * haze
    if glow_k:
        img = glow(img, cx, cy, R * 1.3, 'FFF6DE', glow_k)
    a = full
    if fringe is not None:
        fm = M(fringe, 2)
        fc = np.zeros((H, W, 3), F) + C(cols[0])
        fc = fc * (0.85 + 0.3 * fbm(H, W, 90, 2, seed + 3))[..., None]
        if haze:
            fc = fc * (1 - haze) + sky * haze
        img = comp(img, np.clip(fc, 0, 1), fm * 0.95)
    return comp(img, rgb, a)


def tail_path(p0, p1, p2, p3):
    return resample(bez3(p0, p1, p2, p3, 220), 1.0)


def d_kites():
    x, y = grid(H, W)
    sky = ystops([(0, '2C6BB0'), (260, '4D8DCB'), (560, '93C4E2'), (860, 'CFE8EE'), (1100, 'EEF0E4'), (1300, 'F9E7CC'), (1460, 'F8D6B0'), (1600, 'F2C79E')])
    sky = glow(sky, 40, 40, 420, 'FFF1CE', 0.22)
    sky = glow(sky, 40, 40, 140, 'FFFBEF', 0.35)
    # a few soft fair-weather clouds, kept to the sides
    cl = np.clip((fbm(H, W, 5, 5, 1201) - 0.48) * 3.0, 0, 1)
    cl = cl * (np.exp(-((x - 60) / 260) ** 2) * np.exp(-((y - 760) / 160) ** 2) + np.exp(-((x - 880) / 240) ** 2) * np.exp(-((y - 980) / 150) ** 2) + 0.7 * np.exp(-((x - 520) / 300) ** 2) * np.exp(-((y - 1290) / 70) ** 2))
    cl = blur(cl, 3)
    sky = comp(sky, np.zeros((H, W, 3), F) + C('FFFFFF'), np.clip(cl * 0.6, 0, 1))
    img = sky.copy()

    # ---- strings first, so the kites sit on top of them
    for (ax, ay), (bx, by), w, L in (((700, 268), (990, 1700), 1.5, 1500), ((214, 202), (-140, 1700), 1.3, 1500), ((470, 104), (-420, 1700), 1.0, 300), ((126, 478), (-260, 1700), 0.9, 240), ((810, 600), (1120, 1700), 0.9, 260)):
        pts = bez((ax, ay), ((ax + bx) / 2 + 24, (ay + by) / 2 + 40), (bx, by), 60)
        st = M(lambda d, s, pts=pts, w=w: d.line(P(pts, s), fill=255, width=max(1, int(w * s))), 3)
        fade = np.clip(1 - np.hypot(x - ax, y - ay) / L, 0, 1) ** 0.7
        img = comp(img, np.zeros((H, W, 3), F) + C('3B3F55'), st * 0.5 * fade)

    # ---- tails: a string with little paper bows tied along it
    def tail(img, pts, cols, size, haze, seed, gap=26):
        r = rng(seed)
        tm = M(lambda d, s: d.line(P([tuple(p) for p in pts], s), fill=255, width=max(1, int(1.1 * s))), 3)
        img = comp(img, np.zeros((H, W, 3), F) + C('4A4A5C'), tm * 0.55 * (1 - haze))
        p, t, n, _ = path_frame(pts)
        for k, i in enumerate(range(gap // 2, len(p), gap)):
            px, py = p[i]
            tx, ty = t[i]
            nx, ny = n[i]
            sz = size * (0.8 + 0.4 * r.random())
            turn = 0.35 + 0.65 * abs(np.sin(k * 1.7 + seed))
            bw = sz * turn
            tri1 = [(px, py), (px + nx * bw + tx * sz * 0.55, py + ny * bw + ty * sz * 0.55), (px + nx * bw - tx * sz * 0.55, py + ny * bw - ty * sz * 0.55)]
            tri2 = [(px, py), (px - nx * bw + tx * sz * 0.55, py - ny * bw + ty * sz * 0.55), (px - nx * bw - tx * sz * 0.55, py - ny * bw - ty * sz * 0.55)]
            bm = M(lambda d, s, a_=tri1, b_=tri2: (d.polygon(P(a_, s), fill=255), d.polygon(P(b_, s), fill=255)), 3)
            c = np.array(C(cols[k % len(cols)]), F) * (0.92 + 0.16 * turn)
            if haze:
                c = c * (1 - haze) + np.array(C('CFE8EE'), F) * haze
            img = comp(img, np.zeros((H, W, 3), F) + np.clip(c, 0, 1), bm)
            img = img * (1 - 0.3 * M(lambda d, s, px=px, py=py: ellipse(d, s, px, py, 1.8, 1.8, fill=255), 3))[..., None]
        return img

    # far kites, hazy and small
    img = tail(img, tail_path((470, 148), (476, 190), (500, 222), (540, 262)), ['E94B3C', 'FFFFFF'], 6, 0.42, 3, gap=16)
    img = kite(img, sky, 470, 104, 44, 0.08, ('E94B3C', 'FFF4E8', '2E7BD6', 'F5B700'), 1211, haze=0.4)
    img = tail(img, tail_path((126, 507), (130, 530), (146, 548), (170, 566)), ['F5B700', '2E9E6B'], 4.5, 0.5, 4, gap=13)
    img = kite(img, sky, 126, 478, 26, -0.12, ('F5B700', '2E9E6B', 'E94B3C', 'FFFFFF'), 1212, haze=0.5)
    img = tail(img, tail_path((812, 626), (816, 646), (834, 660), (860, 672)), ['8E44AD', 'F5B700'], 4, 0.55, 5, gap=12)
    img = kite(img, sky, 810, 600, 22, 0.15, ('8E44AD', 'F7E9C8', 'F5B700', 'E94B3C'), 1213, haze=0.55)

    # the medium kite, top left, its tail sweeping across above the text
    t2 = tail_path((196, 318), (180, 420), (330, 380), (470, 452))
    t2b = tail_path((470, 452), (560, 492), (600, 430), (700, 470))
    img = tail(img, np.concatenate([t2, t2b]), ['13A3A0', 'F5B700', 'E84A7F'], 9, 0.0, 6, gap=24)
    def fr2(d, s):
        V, _ = kite_geom(214, 202, 104, -0.16)
        r = rng(77)
        for vx, vy in (V[2], V[4]):
            for j in range(9):
                ex = vx + (r.random() - 0.3) * 30 + 14
                ey = vy + 46 + r.random() * 30
                line(d, s, bez((vx, vy), (vx + (ex - vx) * 0.3 + r.normal() * 6, vy + 24), (ex, ey), 16), 2.2)
    img = kite(img, sky, 214, 202, 104, -0.16, ('13A3A0', 'FFF4E0', 'F5B700', 'E84A7F'), 1214, fringe=fr2, glow_k=0.06)

    # the big kite, top right, close to us
    t1 = tail_path((728, 436), (760, 520), (700, 600), (790, 660))
    t1b = tail_path((790, 660), (850, 700), (870, 640), (930, 700))
    img = tail(img, np.concatenate([t1, t1b]), ['E84A7F', 'F5B700', 'FFFFFF', '2E7BD6'], 12, 0.0, 7, gap=30)
    def fr1(d, s):
        V, _ = kite_geom(700, 262, 158, 0.16)
        r = rng(78)
        for vx, vy in (V[2], V[4]):
            for j in range(11):
                ex = vx + (r.random() - 0.3) * 46 + 18
                ey = vy + 64 + r.random() * 46
                line(d, s, bez((vx, vy), (vx + (ex - vx) * 0.3 + r.normal() * 8, vy + 34), (ex, ey), 18), 2.8)
    img = kite(img, sky, 700, 262, 158, 0.16, ('E84A7F', 'FFF2DE', '2E7BD6', 'F5B700'), 1215, fringe=fr1, glow_k=0.08)

    # ---- Cairo rooftops at the bottom: far domes and a minaret in the haze, near roofs with a pigeon tower
    def far(d, s):
        rr = rng(1220)
        xx = -20
        while xx < W + 20:
            w_ = 46 + rr.random() * 64
            h_ = 26 + rr.random() * 58
            d.rectangle([xx * s, (1492 - h_) * s, (xx + w_) * s, 1600 * s], fill=255)
            if rr.random() < 0.45:
                d.rectangle([(xx + w_ * 0.2) * s, (1492 - h_ - 14) * s, (xx + w_ * 0.5) * s, (1492 - h_) * s], fill=255)
            xx += w_ - 4
        # domes of the old city and two slender Mamluk minarets
        for dx_, dy_, r_ in ((690, 1452, 50), (612, 1470, 28), (430, 1470, 30), (300, 1478, 20)):
            ellipse(d, s, dx_, dy_, r_, r_ * 0.96, fill=255)
            d.rectangle([(dx_ - r_) * s, dy_ * s, (dx_ + r_) * s, 1600 * s], fill=255)
            d.polygon(P([(dx_ - 5, dy_ - r_ * 0.92), (dx_, dy_ - r_ - 16), (dx_ + 5, dy_ - r_ * 0.92)], s), fill=255)
        for mx, top, sc in ((778, 1250, 1.0), (520, 1330, 0.7)):
            segs = ((top + 78 * sc, 1600, 11 * sc), (top + 50 * sc, top + 80 * sc, 8.5 * sc), (top + 16 * sc, top + 50 * sc, 6.5 * sc), (top, top + 16 * sc, 5 * sc))
            for (yt, yb, hw) in segs:
                d.rectangle([(mx - hw) * s, yt * s, (mx + hw) * s, yb * s], fill=255)
            for yb_ in (top + 80 * sc, top + 50 * sc):
                d.rectangle([(mx - 15 * sc) * s, (yb_ - 4 * sc) * s, (mx + 15 * sc) * s, yb_ * s], fill=255)
            ellipse(d, s, mx, top, 6 * sc, 9 * sc, fill=255)
            d.line(P([(mx, top - 8 * sc), (mx, top - 24 * sc)], s), fill=255, width=max(1, int(1.6 * s)))
    fm_ = M(far, 3)
    fcol = ystops([(1240, 'D2B6B8'), (1460, 'BFA0AA'), (1600, 'A88A9A')])
    frim = np.clip(fm_ - shift(fm_, 2, 0), 0, 1)
    fcol = fcol + blur(frim, 0.6)[..., None] * C('FFE2B8') * 0.35
    img = comp(img, fcol, fm_ * 0.9)

    def near(d, s):
        pts = [(-10, 1600), (-10, 1528), (120, 1528), (120, 1540), (250, 1540), (250, 1518), (390, 1518), (390, 1548), (560, 1548), (560, 1530), (700, 1530), (700, 1552), (910, 1552), (910, 1600)]
        d.polygon(P(pts, s), fill=255)
        # parapet posts
        for px in range(-10, 910, 26):
            d.rectangle([px * s, 1514 * s, (px + 5) * s, 1560 * s], fill=255)
        # a water tank on stilts and satellite dishes
        # two round plastic water tanks on a steel stand
        d.rectangle([580 * s, 1500 * s, 668 * s, 1506 * s], fill=255)
        for lx in (584, 620, 662):
            d.line(P([(lx, 1504), (lx, 1532)], s), fill=255, width=int(3.4 * s))
        for tx_ in (602, 646):
            d.rounded_rectangle([(tx_ - 19) * s, 1452 * s, (tx_ + 19) * s, 1502 * s], radius=7 * s, fill=255)
            ellipse(d, s, tx_, 1452, 19, 6, fill=255)
            ellipse(d, s, tx_, 1446, 7, 5, fill=255)
        # satellite dishes tilted up toward the sky, each with its feed arm
        for (sx_, sy_, r_, rot_) in ((300, 1500, 15, -0.5), (456, 1528, 11, 0.45), (840, 1532, 12, -0.4)):
            pts_ = [(sx_ + np.cos(t) * r_ * np.cos(rot_) - np.sin(t) * r_ * 0.42 * np.sin(rot_), sy_ + np.cos(t) * r_ * np.sin(rot_) + np.sin(t) * r_ * 0.42 * np.cos(rot_)) for t in np.linspace(0, 2 * np.pi, 40)]
            d.polygon(P(pts_, s), fill=255)
            fx_, fy_ = sx_ - np.sin(rot_) * r_ * 1.1, sy_ - np.cos(rot_) * r_ * 1.1
            d.line(P([(sx_ + np.cos(rot_) * r_ * 0.8, sy_ + np.sin(rot_) * r_ * 0.8), (fx_, fy_)], s), fill=255, width=max(1, int(1.6 * s)))
            ellipse(d, s, fx_, fy_, 2.6, 2.6, fill=255)
            d.line(P([(sx_, sy_), (sx_ + 3, sy_ + 20)], s), fill=255, width=int(2.6 * s))
        # the wooden pigeon tower (ghiyya): a lattice base, a slatted loft with a landing ledge, a pole with a rag
        bx0, bx1, tx0, tx1, yb, yt = 100, 190, 112, 178, 1530, 1404
        d.line(P([(bx0, yb), (tx0, yt)], s), fill=255, width=int(4 * s))
        d.line(P([(bx1, yb), (tx1, yt)], s), fill=255, width=int(4 * s))
        for k in range(5):
            t0, t1_ = k / 5, (k + 1) / 5
            ya, yb_ = yb + (yt - yb) * t0, yb + (yt - yb) * t1_
            xa_l, xa_r = bx0 + (tx0 - bx0) * t0, bx1 + (tx1 - bx1) * t0
            xb_l, xb_r = bx0 + (tx0 - bx0) * t1_, bx1 + (tx1 - bx1) * t1_
            d.line(P([(xa_l, ya), (xa_r, ya)], s), fill=255, width=int(2.6 * s))
            d.line(P([(xa_l, ya), (xb_r, yb_)], s), fill=255, width=int(1.8 * s))
            d.line(P([(xa_r, ya), (xb_l, yb_)], s), fill=255, width=int(1.8 * s))
        lx0, lx1, ly0, ly1 = 86, 204, 1334, 1406
        d.rectangle([lx0 * s, ly1 * s, lx1 * s, (ly1 + 4) * s], fill=255)
        d.rectangle([(lx0 - 14) * s, (ly1 - 2) * s, (lx1 + 14) * s, (ly1 + 2) * s], fill=255)
        for k in range(7):
            yy = ly0 + k * (ly1 - ly0) / 6
            d.line(P([(lx0, yy), (lx1, yy)], s), fill=255, width=int(2.4 * s))
        for xx in np.linspace(lx0, lx1, 9):
            d.line(P([(xx, ly0), (xx, ly1)], s), fill=255, width=int(2.2 * s))
        d.rectangle([(lx0 - 6) * s, (ly0 - 6) * s, (lx1 + 6) * s, ly0 * s], fill=255)
        d.line(P([(lx1 - 10, ly0 - 6), (lx1 + 6, 1236)], s), fill=255, width=int(2.4 * s))
        d.polygon(P([(lx1 + 6, 1236), (lx1 + 36, 1243), (lx1 + 30, 1256), (lx1 + 7, 1252)], s), fill=255)
        for k in range(4):
            px_ = lx0 - 8 + k * 9 + (40 if k > 1 else 0)
            ellipse(d, s, px_, ly1 - 6, 4, 3, fill=255)
            ellipse(d, s, px_ - 3, ly1 - 9, 2.2, 2.2, fill=255)
        # an old TV antenna and a washing line between the tank and a pole
        for ax_, ay_ in ((372, 1518), (520, 1548)):
            d.line(P([(ax_, ay_), (ax_, ay_ - 58)], s), fill=255, width=int(2 * s))
            for k in range(4):
                w_ = 22 - k * 4
                d.line(P([(ax_ - w_, ay_ - 56 + k * 9), (ax_ + w_, ay_ - 56 + k * 9)], s), fill=255, width=int(1.4 * s))
        d.line(P([(760, 1552), (760, 1492)], s), fill=255, width=int(3 * s))
    nm = M(near, 3)
    # washing hung out to dry
    wl = bez((650, 1478), (705, 1500), (760, 1494), 30)
    wlm = M(lambda d, s: d.line(P(wl, s), fill=255, width=int(1.4 * s)), 3)
    img = comp(img, np.zeros((H, W, 3), F) + C('5A4456'), wlm)
    for k, (cl_, wv, hv) in enumerate((('E8A33D', 16, 26), ('3E8FC9', 20, 22), ('F2EDE4', 14, 30), ('D9566F', 18, 24))):
        px_, py_ = wl[4 + k * 6]
        cm_ = M(lambda d, s, px_=px_, py_=py_, wv=wv, hv=hv: d.polygon(P([(px_ - wv / 2, py_), (px_ + wv / 2, py_), (px_ + wv / 2 + 1, py_ + hv), (px_ - wv / 2 - 1, py_ + hv - 2)], s), fill=255), 3)
        img = comp(img, np.zeros((H, W, 3), F) + np.array(C(cl_), F) * 0.82, cm_)
    ncol = ystops([(1230, '6E5566'), (1540, '5A4456'), (1600, '4A3848')])
    # warm rim light along the left-facing edges
    rim = np.clip(nm - shift(nm, 2, 0), 0, 1) + np.clip(nm - shift(nm, 0, 2), 0, 1) * 0.6
    ncol = ncol + blur(rim, 0.6)[..., None] * C('FFC98E') * 0.45
    img = comp(img, ncol, nm)

    # ---- pigeons circling the tower
    def birds(d, s):
        r = rng(1230)
        for k in range(8):
            bx = 210 + 150 * np.cos(k * 0.8) + r.normal() * 18
            by = 1300 + 38 * np.sin(k * 0.8) + r.normal() * 10
            sc = 0.8 + 0.5 * r.random()
            ph = r.random()
            ellipse(d, s, bx, by, 6 * sc, 2.6 * sc, fill=255)
            up = (ph - 0.5) * 2
            for sgn in (-1, 1):
                wing = [(bx + sgn * 2 * sc, by - 1), (bx + sgn * 9 * sc, by - 7 * sc * up), (bx + sgn * 15 * sc, by - 3 * sc * up + 2)]
                line(d, s, wing, 2.2 * sc)
    bm_ = M(birds, 3)
    img = comp(img, np.zeros((H, W, 3), F) + C('4E4A60'), bm_ * 0.85)
    return finish(img, 0.12, 0.01, 1240)


# ------------------------------------------------------------------ Gulf newborn: a mother camel nuzzling her calf, letterpress on cotton paper
def crspline(pts, n=14, closed=True):
    """Catmull-Rom spline through pts."""
    p = np.array(pts, F)
    if closed:
        p = np.concatenate([p[-1:], p, p[:2]])
    else:
        p = np.concatenate([p[:1], p, p[-1:]])
    out = []
    for i in range(1, len(p) - 2):
        p0, p1, p2, p3 = p[i - 1], p[i], p[i + 1], p[i + 2]
        for t in np.linspace(0, 1, n, endpoint=False):
            t2, t3 = t * t, t * t * t
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    if not closed:
        out.append(p[-2])
    return [tuple(v) for v in out]


def limb(d, s, T, pts, widths):
    """A tapering leg through pts (local coords) with the given half-widths, drawn as a filled outline."""
    sp = crspline(pts, 10, closed=False)
    wv = np.interp(np.linspace(0, 1, len(sp)), np.linspace(0, 1, len(widths)), widths)
    pp, _, nn, _ = path_frame([T(*q) for q in sp])
    k = T.k
    left = [tuple(pp[i] + nn[i] * wv[i] * k) for i in range(len(pp))]
    right = [tuple(pp[i] - nn[i] * wv[i] * k) for i in range(len(pp))]
    d.polygon(P(left + right[::-1], s), fill=255)
    for i in range(len(pp)):
        r_ = wv[i] * k
        d.ellipse([(pp[i][0] - r_) * s, (pp[i][1] - r_) * s, (pp[i][0] + r_) * s, (pp[i][1] + r_) * s], fill=255)


class Xf:
    """Local camel coordinates (x right, y up from the ground) to image pixels."""
    def __init__(self, ox, gy, k):
        self.ox, self.gy, self.k = ox, gy, k

    def __call__(self, px, py):
        return (self.ox + px * self.k, self.gy - py * self.k)


MOTHER = {
    'body': [(-95, 150), (-114, 182), (-104, 220), (-74, 246), (-42, 266), (-8, 296), (24, 300), (58, 282), (92, 254), (116, 240), (128, 216), (125, 182), (104, 150), (62, 146), (0, 140), (-58, 145)],
    'neck': [(-72, 246), (-102, 238), (-132, 222), (-160, 200), (-182, 182), (-194, 170), (-200, 152), (-188, 142), (-170, 146), (-150, 156), (-130, 170), (-114, 186)],
    'head': [(-188, 178), (-202, 182), (-222, 174), (-240, 162), (-252, 150), (-256, 140), (-250, 133), (-240, 132), (-226, 136), (-210, 142), (-198, 150), (-188, 162)],
    'ear': [(-186, 176), (-178, 186), (-172, 186), (-176, 178)],
    'eye': (-208, 168),
    'legs': [
        ([(-90, 168), (-93, 128), (-97, 84), (-99, 40), (-101, 14), (-105, 5)], [17, 14, 10, 7, 6.5, 8]),
        ([(-62, 162), (-63, 122), (-65, 82), (-64, 40), (-62, 14), (-58, 5)], [15, 12, 9.5, 6.5, 6, 7.5]),
        ([(108, 186), (100, 140), (108, 104), (114, 78), (108, 40), (104, 14), (100, 5)], [22, 16, 11, 9.5, 7, 6.5, 8]),
        ([(84, 168), (76, 130), (84, 100), (90, 76), (84, 40), (80, 14), (76, 5)], [18, 13, 10, 8.5, 6.5, 6, 7.5]),
    ],
    'feet': [(-106, 5, 15), (-57, 5, 13), (99, 5, 14), (75, 5, 12)],
    'tail': [(126, 214), (132, 188), (134, 160), (133, 146)],
}

CALF = {
    'body': [(60, 112), (70, 132), (60, 154), (34, 168), (8, 178), (-18, 174), (-44, 164), (-64, 154), (-75, 136), (-72, 116), (-58, 104), (-24, 102), (18, 100), (46, 104)],
    'neck': [(50, 160), (62, 172), (76, 180), (90, 184), (98, 176), (102, 164), (100, 160), (92, 152), (82, 140), (72, 128), (68, 124)],
    'head': [(90, 186), (104, 188), (122, 180), (134, 168), (140, 158), (138, 151), (130, 149), (120, 151), (108, 156), (100, 164), (94, 176)],
    'ear': [(90, 182), (84, 192), (79, 191), (83, 183)],
    'eye': (114, 174),
    'legs': [
        ([(54, 112), (56, 86), (58, 60), (59, 30), (60, 10), (62, 4)], [10, 8.5, 7.5, 5.2, 4.6, 6]),
        ([(34, 108), (35, 84), (36, 58), (35, 30), (34, 10), (32, 4)], [9, 7.5, 7, 5, 4.4, 5.6]),
        ([(-60, 122), (-54, 96), (-58, 74), (-62, 54), (-58, 28), (-56, 10), (-54, 4)], [14, 10, 7.5, 6.5, 5, 4.6, 6]),
        ([(-44, 114), (-38, 92), (-42, 72), (-46, 52), (-42, 28), (-40, 10), (-38, 4)], [12, 9, 7, 6, 4.8, 4.4, 5.6]),
    ],
    'feet': [(63, 4, 9), (31, 4, 8), (-53, 4, 9), (-37, 4, 8)],
    'tail': [(-72, 148), (-79, 130), (-81, 114), (-80, 106)],
}

CALF_DX = -398   # calf's local x origin relative to the mother's, so their noses meet


def camel_mask(spec, T, ss=3):
    def fn(d, s):
        for part in ('body', 'neck', 'head'):
            d.polygon(P([T(*q) for q in crspline(spec[part], 12)], s), fill=255)
        d.polygon(P([T(*q) for q in crspline(spec['ear'], 6)], s), fill=255)
        for pts, wd in spec['legs']:
            limb(d, s, T, pts, wd)
        for fx, fy, fw in spec['feet']:
            cx_, cy_ = T(fx, fy)
            ellipse(d, s, cx_, cy_, fw * T.k, 4.6 * T.k, fill=255)
        tl = [T(*q) for q in crspline(spec['tail'], 10, closed=False)]
        d.line(P(tl, s), fill=255, width=max(1, int(3.2 * T.k * s)))
        tx, ty = tl[-1]
        ellipse(d, s, tx, ty + 4 * T.k, 4.2 * T.k, 9 * T.k, fill=255)
    return M(fn, ss)


def deboss(img, m, depth=1.0, d=2):
    """Letterpress impression lit from the top left: shade inside the top-left edges, a catch light inside the bottom-right ones."""
    out = 1 - m
    sh = m * blur(shift(out, d, d), 1.0)
    hi = m * blur(shift(out, -d, -d), 1.0)
    img = img * (1 - 0.2 * depth * sh)[..., None]
    img = img + (0.09 * depth * hi)[..., None]
    # the paper bulges very slightly just outside the bottom-right edges
    rim = out * blur(shift(m, d + 1, d + 1), 1.4)
    return np.clip(img + (0.035 * depth * rim)[..., None], 0, 1)


def d_hewar():
    from designs_b import paper as cotton
    x, y = grid(H, W)
    img = cotton(H, W, 1301, 'F6F0E6')
    tooth = fbm(H, W, 160, 2, 1302)
    img = img * (0.985 + 0.03 * tooth)[..., None]
    img = img * (1.02 - 0.05 * sstep(0, 1700, x * 0.4 + y * 0.9))[..., None]

    # ---- the two camels, printed in two warm inks and pressed into the paper
    k = 1.05
    mid = (CALF_DX - 82 + 136) / 2
    Tm = Xf(450 - mid * k, 1452, k)
    Tc = Xf(450 + (CALF_DX - mid) * k, 1452, k)
    mm = camel_mask(MOTHER, Tm)
    cm = camel_mask(CALF, Tc)
    def ink(img, m, col, seed):
        c = np.zeros((H, W, 3), F) + C(col)
        c = c * (0.985 + 0.03 * (fbm(H, W, 90, 2, seed) - 0.5))[..., None]
        c = c * (0.97 + 0.06 * (tooth - 0.5))[..., None]
        er = cv2.erode(m, np.ones((3, 3), np.uint8))
        c = c * (1 - 0.07 * blur(np.clip(m - er, 0, 1), 0.8))[..., None]
        img = comp(img, np.clip(c, 0, 1), m * 0.96)
        return deboss(img, m, 1.0, 2)
    img = ink(img, mm, 'BC8E66', 1303)
    img = ink(img, cm, 'D8B590', 1304)
    for spec, T in ((MOTHER, Tm), (CALF, Tc)):
        ex, ey = T(*spec['eye'])
        em = M(lambda d, s, ex=ex, ey=ey: d.arc([(ex - 5) * s, (ey - 4) * s, (ex + 5) * s, (ey + 4) * s], 10, 170, fill=255, width=int(1.8 * s)), 3)
        img = comp(img, np.zeros((H, W, 3), F) + C('6E4A32'), em * 0.75)

    # ---- the ground: a gold foil line of dunes under their feet and a faint blind one below it
    g1 = [(132, 1458), (250, 1450), (360, 1458), (470, 1453), (580, 1448), (700, 1456), (778, 1454)]
    gl = crspline(g1, 16, closed=False)
    def gline(d, s):
        pts = np.array(gl)
        n_ = len(pts)
        for i in range(n_ - 1):
            t = i / (n_ - 1)
            w_ = 3.0 * np.sin(np.pi * t) ** 0.6 + 0.4
            d.line(P([tuple(pts[i]), tuple(pts[i + 1])], s), fill=255, width=max(1, int(w_ * s)))
    img = foil(img, M(gline, 3), 'gold', width=2, sh=(1, 2, 2, 0.22))
    g2 = crspline([(270, 1488), (390, 1481), (520, 1487), (640, 1480)], 16, closed=False)
    img = deboss(img, M(lambda d, s: d.line(P(g2, s), fill=255, width=int(2.4 * s)), 3), 0.8, 1)

    # ---- a gold crescent and stars above the text
    cr = M(lambda d, s: (ellipse(d, s, 450, 250, 50, 50, fill=255), ellipse(d, s, 472, 236, 45, 45, fill=0)), 3)
    stars = M(lambda d, s: [d.polygon(P(star_points(px, py, r_, 4, 0.22, -np.pi / 2), s), fill=255) for px, py, r_ in ((512, 206, 13), (538, 262, 7), (382, 214, 6), (408, 300, 5))], 3)
    img = foil(img, np.clip(cr + stars, 0, 1), 'gold', width=2.5, sh=(1, 3, 3, 0.22))

    # ---- blind pressed Sadu borders at the top and the bottom
    def sadu_band(d, s, y0):
        d.line([(0, y0 * s), (W * s, y0 * s)], fill=255, width=int(2 * s))
        d.line([(0, (y0 + 44) * s), (W * s, (y0 + 44) * s)], fill=255, width=int(2 * s))
        for k_ in range(-1, 24):
            cx_ = k_ * 40 + 20
            if k_ % 2 == 0:
                d.polygon(P([(cx_, y0 + 9), (cx_ + 11, y0 + 22), (cx_, y0 + 35), (cx_ - 11, y0 + 22)], s), fill=255)
            else:
                d.polygon(P([(cx_ - 13, y0 + 9), (cx_ + 13, y0 + 9), (cx_, y0 + 20)], s), fill=255)
                d.polygon(P([(cx_ - 13, y0 + 35), (cx_ + 13, y0 + 35), (cx_, y0 + 24)], s), fill=255)
    sb = M(lambda d, s: (sadu_band(d, s, 72), sadu_band(d, s, 1520)), 3)
    img = deboss(img, sb, 0.9, 1)
    return finish(img, 0.1, 0.01, 1309)
