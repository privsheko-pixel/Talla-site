"""Invitation backgrounds, part AA: a Hijazi carrom board («الكيرم») on a majlis rug on a warm evening (Saudi;
gathering, birthday).

The board is seen from straight above under a lamp: a thick dark rosewood frame with mitred corners round a pale
birch playing surface dusted with carrom powder (cleaner trails where the coins slid), four net pockets, the red and
black markings (double baselines with red end circles, corner arrows, and in the middle an eight-petal rosette inspired
by roshan woodwork, worn pale by years of play), and the turned wooden coins, the red queen and an ivory striker near
the pockets and edges, two coins already won resting on the frame. It lies on a red Turkmen-gul rug, with two glasses
of red tea with mint and a tin of carrom powder beside it."""
import numpy as np
import cv2
from kit import *  # noqa: F401,F403
from kit import H, W, C, F, P, M, fbm, blur, comp, grid, rng, hexc, ramp, norm01, normals, finish, shift, shadow, ellipse, line, leaf_pts
from designs_g import sstep
from designs_j import unit3

# ------------------------------------------------------------------ geometry (px on the 900 x 1600 card)
KR_BX0, KR_BY0, KR_BS, KR_FR = 60.0, 410.0, 780.0, 50.0          # board: outer corner, size, frame width
KR_BX1, KR_BY1 = KR_BX0 + KR_BS, KR_BY0 + KR_BS
KR_PX0, KR_PY0 = KR_BX0 + KR_FR, KR_BY0 + KR_FR                   # the playing surface
KR_PX1, KR_PY1 = KR_BX1 - KR_FR, KR_BY1 - KR_FR
KR_CX, KR_CY = (KR_PX0 + KR_PX1) / 2, (KR_PY0 + KR_PY1) / 2
KR_PR = 24.0                                                      # pocket radius
KR_OFF, KR_SEP, KR_BL = 76.0, 27.0, 430.0                         # baseline: distance from the edge, gap, length
KR_LAMP = np.array([250.0, 540.0, 1500.0], F)                     # the key light: a lamp above, up and to the left
KR_POOL = (450.0, 790.0, 700.0)                                   # where its light pools (centre, radius)
KR_WARM = np.array([1.0, 0.93, 0.82], F)                          # tungsten light
KR_RUG = ['#6E1D16', '#1F2336', '#C4AF87', '#43120D', '#AE7A2C', '#3A4F33', '#8F3527']


def kr_light(X, Y, z=0.0):
    """Unit vectors toward the lamp, and how much of its pool of light falls here."""
    lx, ly, lz = KR_LAMP[0] - X, KR_LAMP[1] - Y, KR_LAMP[2] - z
    d = np.sqrt(lx * lx + ly * ly + lz * lz)
    L = np.dstack([lx / d, ly / d, lz / d]).astype(F)
    px, py, pr = KR_POOL
    pool = 0.24 + 0.80 * np.exp(-((X - px) ** 2 + (Y - py) ** 2) / (pr * pr))
    return L, pool.astype(F)


def kr_shade(nrm, L, pool, alb, amb, gloss, power=3000, sheen=0.10, spow=160):
    """Lit colour: diffuse lamp light, a little ambient, the lamp's sharp reflection in the lacquer and a soft sheen."""
    dif = np.clip((nrm * L).sum(2), 0, 1)
    hv = L + np.array([0, 0, 1], F)
    hv = hv / np.linalg.norm(hv, axis=2, keepdims=True)
    nh = np.clip((nrm * hv).sum(2), 0, 1)
    sp = nh ** power * gloss + nh ** spow * sheen
    out = alb * (amb + 0.92 * dif * pool)[..., None] * KR_WARM + (sp * pool)[..., None] * np.array([1.0, 0.92, 0.80], F)
    return out


# ------------------------------------------------------------------ the rug: knotted pile, red field of Turkmen guls
def kr_rug_index(kh, kw):
    """Palette index per knot: a red field of quartered Turkmen guls on an indigo lattice, minor guls between."""
    jj, ii = np.meshgrid(np.arange(kw, dtype=F) + 0.5, np.arange(kh, dtype=F) + 0.5)
    SX, SY = 76.0, 54.0                       # gul spacing in knots
    cx0, cy0 = kw / 2.0, 22.0
    lx = (jj - cx0 + SX / 2) % SX - SX / 2
    ly = (ii - cy0 + SY / 2) % SY - SY / 2
    row = np.floor((ii - cy0 + SY / 2) / SY).astype(np.int32)
    ax, by = 28.0, 19.5
    ox = np.maximum(np.maximum(np.abs(lx) / ax, np.abs(ly) / by), (np.abs(lx) / ax + np.abs(ly) / by) / 1.42)
    idx = np.zeros((kh, kw), np.int32)
    idx[(np.abs(ly) < 0.7) | (np.abs(lx) < 0.7)] = 1
    dmx = SX / 2 - np.abs(lx)
    dia = dmx + np.abs(ly) * 0.9
    idx[dia < 8.5] = 1
    idx[dia < 7.0] = 2
    idx[dia < 5.0] = 4
    idx[dia < 2.6] = 1
    dmy = SY / 2 - np.abs(ly)
    cross = (np.minimum(np.abs(lx), dmy) < 1.2) & (np.maximum(np.abs(lx), dmy) < 6.0)
    idx[cross] = 4
    idx[(np.abs(lx) + dmy < 1.8)] = 2
    q = ((lx >= 0) ^ (ly >= 0)) ^ (row % 2 == 1)
    inside = ox < 0.85
    idx[(ox >= 0.85) & (ox < 0.90)] = 2
    idx[(ox >= 0.90) & (ox < 1.0)] = 1
    idx[inside] = np.where(q, 3, 6)[inside]
    idx[inside & ((np.abs(lx) < 0.7) | (np.abs(ly) < 0.7))] = 1
    qx, qy = np.abs(np.abs(lx) - ax * 0.47), np.abs(np.abs(ly) - by * 0.47)
    mot = qx + qy * 1.35
    sel = inside & (mot < 5.4)
    idx[sel] = np.where(q, 2, 1)[sel]
    sel = inside & (mot < 2.6)
    idx[sel] = np.where(q, 4, 5)[sel]
    ctr = np.abs(lx) + np.abs(ly) * 1.3
    idx[ctr < 5.0] = 1
    idx[ctr < 3.6] = 4
    idx[ctr < 1.6] = 2
    hk = (ox >= 1.0) & (ox < 1.08) & ((np.abs(np.abs(lx) - ax * 0.55) < 1.0) | (np.abs(np.abs(lx) - ax * 0.25) < 1.0))
    idx[hk] = 1
    return idx


def kr_rug(seed):
    """The knotted pile: one wool colour per 3 px knot, dye lots in soft bands, fuzzy edges, worn patches."""
    ks = 3
    r = rng(seed)
    kh, kw = -(-H // ks), -(-W // ks)
    idx = kr_rug_index(kh, kw)
    pal = np.array([C(c) for c in KR_RUG], F)
    col = pal[idx] * (1 + r.normal(0, 0.045, (kh, kw)).astype(F))[..., None]
    ab = cv2.resize(fbm(kh, 6, 18, 3, seed + 1), (kw, kh), interpolation=cv2.INTER_CUBIC)
    col = col * (0.90 + 0.18 * ab)[..., None]
    big = cv2.resize(col, (kw * ks, kh * ks), interpolation=cv2.INTER_NEAREST)[:H, :W]
    X, Y = grid(H, W)
    # the knots never sit on a perfect grid: nudge them, then let the wool soften every edge
    jx = (fbm(H, W, 90, 2, seed + 4) - 0.5) * 2.4
    jy = (fbm(H, W, 90, 2, seed + 5) - 0.5) * 2.4
    big = cv2.remap(big, (X + jx).astype(F), (Y + jy).astype(F), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    u, v = ((X % ks) + 0.5) / ks, ((Y % ks) + 0.5) / ks
    bump = 0.82 + 0.18 * np.clip(np.sin(np.pi * u) * np.sin(np.pi * v), 0, 1) ** 0.6
    fib = 0.90 + 0.20 * fbm(H, W, 420, 2, seed + 2)
    img = blur(big * (bump * fib)[..., None], 0.95)
    # a few wool fibres standing up and catching the lamp
    glints = (rng(seed + 6).random((H, W)) > 0.9965).astype(F)
    img = img + (blur(glints, 0.6) * 0.5)[..., None] * img * 1.6
    wear = sstep(0.55, 0.88, fbm(H, W, 5, 3, seed + 3))
    img = img * (1 - 0.12 * wear)[..., None] + 0.12 * wear[..., None] * C('#8E6250')
    L, pool = kr_light(X, Y, 0)
    img = img * (0.10 + 0.92 * L[..., 2] * pool)[..., None] * KR_WARM
    return np.clip(img, 0, 1)


def kr_birch(seed):
    """Rotary-cut birch, varnished: pale, a fine straight grain and a broad soft wavy figure."""
    X, Y = grid(H, W)
    fine = cv2.resize(fbm(H // 24, W, 300, 3, seed), (W, H), interpolation=cv2.INTER_CUBIC)
    bend = fbm(H, W, 3, 3, seed + 1) * 170 + fbm(H, W, 11, 2, seed + 2) * 26
    fig = 0.5 + 0.5 * np.sin((X + bend) / 52.0 * 2 * np.pi)
    lum = 1 + 0.05 * (fine - 0.5) * 2 + 0.028 * (fig - 0.5) * 2 + 0.03 * (fbm(H, W, 4, 3, seed + 3) - 0.5)
    tint = (fbm(H, W, 3, 2, seed + 4) - 0.5) * 0.03
    base = np.array(C('#EADDC2'), F)
    img = base[None, None, :] * lum[..., None] + np.dstack([tint, tint * 0.3, -tint * 0.8])
    return np.clip(img, 0, 1)


# ------------------------------------------------------------------ the board
def kr_wood(seed, along, cols, ring=24.0, k=0.8):
    from designs_v import sadaf_wood
    return sadaf_wood(H, W, seed, cols, along=along, ring=ring, k=k)


def kr_board_masks():
    outer = M(lambda d, s: d.rounded_rectangle([KR_BX0 * s, KR_BY0 * s, KR_BX1 * s, KR_BY1 * s], radius=16 * s, fill=255))
    inner = M(lambda d, s: d.rectangle([KR_PX0 * s, KR_PY0 * s, KR_PX1 * s, KR_PY1 * s], fill=255))
    return outer, inner


def kr_marks(d, s, kind):
    """The board's markings: kind 'black' lines, 'red' lines, 'fill' red discs, 'rose' the worn centre motif."""
    w = lambda v: max(1, int(round(v * s)))
    cx, cy = KR_CX, KR_CY
    sides = []
    for k in range(4):
        # (a point at the middle of the outer baseline, the inward normal, the direction along it)
        if k == 0:
            sides.append(((cx, KR_PY0 + KR_OFF), (0, 1), (1, 0)))
        elif k == 1:
            sides.append(((cx, KR_PY1 - KR_OFF), (0, -1), (1, 0)))
        elif k == 2:
            sides.append(((KR_PX0 + KR_OFF, cy), (1, 0), (0, 1)))
        else:
            sides.append(((KR_PX1 - KR_OFF, cy), (-1, 0), (0, 1)))
    for (mx, my), (nx, ny), (tx, ty) in sides:
        a0, a1 = -KR_BL / 2, KR_BL / 2
        for off in (0.0, KR_SEP):
            p0 = (mx + nx * off + tx * a0, my + ny * off + ty * a0)
            p1 = (mx + nx * off + tx * a1, my + ny * off + ty * a1)
            if kind == 'black':
                d.line(P([p0, p1], s), fill=255, width=w(2.3))
        for a in (a0, a1):
            ccx, ccy = mx + nx * KR_SEP / 2 + tx * a, my + ny * KR_SEP / 2 + ty * a
            rr = KR_SEP / 2
            if kind == 'fill':
                ellipse(d, s, ccx, ccy, rr - 1.2, rr - 1.2, fill=255)
            if kind == 'black':
                ellipse(d, s, ccx, ccy, rr, rr, outline=255, width=w(2.0))
    # the four arrows from the corners toward the middle, an open head by the pocket and a little arc at the tail
    for (ex, ey) in ((KR_PX0, KR_PY0), (KR_PX1, KR_PY0), (KR_PX0, KR_PY1), (KR_PX1, KR_PY1)):
        ux, uy = (cx - ex), (cy - ey)
        L = np.hypot(ux, uy)
        ux, uy = ux / L, uy / L
        t0, t1 = 62.0, 222.0
        h0 = (ex + ux * t0, ey + uy * t0)
        h1 = (ex + ux * t1, ey + uy * t1)
        if kind == 'black':
            d.line(P([h0, h1], s), fill=255, width=w(2.2))
            for sg in (-1, 1):
                a = np.arctan2(uy, ux) + sg * 0.55
                d.line(P([h0, (h0[0] + np.cos(a) * 15, h0[1] + np.sin(a) * 15)], s), fill=255, width=w(2.2))
        if kind == 'black':
            rr = 13.0
            ang = np.degrees(np.arctan2(uy, ux))
            d.arc([(h1[0] - rr) * s, (h1[1] - rr) * s, (h1[0] + rr) * s, (h1[1] + rr) * s], ang - 95, ang + 95, fill=255, width=w(2.2))
    if kind == 'rose':
        ellipse(d, s, cx, cy, 86, 86, outline=255, width=w(2.0))
        ellipse(d, s, cx, cy, 80, 80, outline=255, width=w(1.3))
        for k in range(8):
            a = k * np.pi / 4 + np.pi / 8
            p0 = (cx + np.cos(a) * 20, cy + np.sin(a) * 20)
            p1 = (cx + np.cos(a) * 72, cy + np.sin(a) * 72)
            d.polygon(P(leaf_pts(p0[0], p0[1], p1[0], p1[1], 12.5, 14), s), outline=255, width=w(1.6))
            b = k * np.pi / 4
            qx, qy = cx + np.cos(b) * 60, cy + np.sin(b) * 60
            d.polygon(P([(qx + np.cos(b) * 7, qy + np.sin(b) * 7), (qx - np.sin(b) * 4, qy + np.cos(b) * 4), (qx - np.cos(b) * 7, qy - np.sin(b) * 7), (qx + np.sin(b) * 4, qy - np.cos(b) * 4)], s), fill=255)
        for rot in (0.0, np.pi / 4):
            pts = [(cx + 34 * np.cos(rot + np.pi / 4 + i * np.pi / 2), cy + 34 * np.sin(rot + np.pi / 4 + i * np.pi / 2)) for i in range(4)]
            d.polygon(P(pts, s), outline=255, width=w(1.4))
        ellipse(d, s, cx, cy, 15, 15, outline=255, width=w(1.6))


def kr_coin(img, X, Y, cx, cy, R, kind, seed, z0=0.0, rot=0.0):
    """A turned carrom coin from above: a flat face with two grooves and a rounded edge, lacquered."""
    x0, x1 = int(cx - R - 3), int(cx + R + 4)
    y0, y1 = int(cy - R - 3), int(cy + R + 4)
    sl = (slice(y0, y1), slice(x0, x1))
    xs, ys = X[sl] - cx, Y[sl] - cy
    rr = np.hypot(xs, ys)
    q = rr / R
    m = np.clip(R - rr + 0.5, 0, 1)
    th = 6.0 if kind != 'striker' else 7.0
    hgt = th * (1 - 0.55 * sstep(0.76, 1.0, q) ** 1.2)
    grooves = (0.46, 0.71) if kind != 'striker' else (0.80,)
    for g in grooves:
        hgt = hgt - 0.55 * np.exp(-((q - g) / 0.035) ** 2)
    nrm = normals(blur(hgt, 0.45), 0.125)
    L, pool = kr_light(X[sl], Y[sl], z0 + th)
    r = rng(seed)
    a = rot + r.random() * np.pi
    along = xs * np.cos(a) + ys * np.sin(a)
    fb = fbm(y1 - y0, x1 - x0, 6, 2, seed)
    if kind == 'light':
        base = C('#D9BA88') * (0.96 + 0.08 * r.random())
        grain = 0.93 + 0.07 * np.sin(along / 1.9 + fb * 7.0) + 0.03 * np.sin(rr * 2.6)
        alb = base[None, None, :] * grain[..., None]
        gloss, amb = 0.45, 0.30
    elif kind == 'dark':
        base = C('#2C1B12') * (0.94 + 0.1 * r.random())
        grain = 0.90 + 0.12 * np.sin(along / 2.2 + fb * 6.0)
        alb = base[None, None, :] * grain[..., None]
        gloss, amb = 0.75, 0.34
    elif kind == 'queen':
        alb = C('#B21E2A')[None, None, :] * (0.95 + 0.05 * np.sin(rr * 2.4))[..., None]
        gloss, amb = 0.8, 0.32
    else:
        alb = np.zeros(xs.shape + (3,), F) + C('#F1E9D9')
        ring = np.clip(1 - np.abs(q - 0.56) / 0.045, 0, 1) + np.clip(1 - np.abs(q - 0.64) / 0.018, 0, 1) * 0.0
        star = np.zeros(xs.shape, F)
        ang = np.arctan2(ys, xs)
        rs = R * 0.34 * (0.62 + 0.38 * np.abs(np.cos(4 * ang)) ** 6)
        star = np.clip(rs - rr + 0.6, 0, 1)
        alb = comp(alb, C('#B8232B'), np.clip(ring, 0, 1))
        alb = comp(alb, C('#B8232B'), star)
        alb = comp(alb, C('#2A1C14'), np.clip(1 - np.abs(q - 0.66) / 0.02, 0, 1))
        gloss, amb = 1.0, 0.36
    col = kr_shade(nrm, L, pool, alb, amb, gloss, power=700, sheen=0.10, spow=40)
    img[sl] = comp(img[sl], np.clip(col, 0, 1), m)
    return img


def kr_coin_shadow(acc, X, Y, cx, cy, R, th=6.0, z0=0.0):
    """Add a coin's cast shadow (thrown away from the lamp) to a shadow accumulator."""
    dx = th * (cx - KR_LAMP[0]) / (KR_LAMP[2] - z0)
    dy = th * (cy - KR_LAMP[1]) / (KR_LAMP[2] - z0)
    acc = np.maximum(acc, np.clip(R + 0.5 - np.hypot(X - cx - dx * 1.6, Y - cy - dy * 1.6), 0, 1))
    return acc


def kr_glass(img, X, Y, gx, gy, rb, rr, h, fill, liq, seed):
    """A small gold-rimmed tea glass seen almost straight down (after designs_n.glass, lit by the lamp): a sliver of
    wall on the side away from the middle of the picture, tea deep at the edges and glowing where the lamp shines
    through it, the lamp's round reflection on the tea, and an amber caustic thrown beside the shadow."""
    from designs_n import disc
    from kit import PAL, gold_render
    camx, camy, hc = 450.0, 800.0, 3600.0

    def proj(z):
        k = hc / (hc - z)
        return camx + (gx - camx) * k, camy + (gy - camy) * k, k
    x0, x1 = int(max(0, gx - rr * 1.3 - 40)), int(min(W, gx + rr * 1.3 + 60))
    y0, y1 = int(max(0, gy - rr * 1.3 - 40)), int(min(H, gy + rr * 1.3 + 60))
    sl = (slice(y0, y1), slice(x0, x1))
    Xs, Ys = X[sl], Y[sl]
    body = np.zeros(Xs.shape, F)
    drink = np.zeros(Xs.shape, F)
    for z in np.linspace(0, h, 18):
        px, py, k = proj(z)
        rad = (rb + (rr - rb) * z / h) * k
        body = np.maximum(body, disc(Xs, Ys, px, py, rad))
        if z <= fill:
            drink = np.maximum(drink, disc(Xs, Ys, px, py, rad - 2.5))
    tx, ty, tk = proj(h)
    trad = rr * tk
    lx, ly, lk = proj(fill)
    lrad = (rb + (rr - rb) * fill / h) * lk - 2.5
    bx, by, bk = proj(5)
    top = disc(Xs, Ys, lx, ly, lrad)
    full = np.zeros((H, W), F)
    full[sl] = body
    fd = np.zeros((H, W), F)
    fd[sl] = drink
    away = np.array([gx - KR_LAMP[0], gy - KR_LAMP[1]], F)
    away = away / max(1e-3, float(np.hypot(*away)))
    img = shadow(img, full, int(away[0] * 14), int(away[1] * 14), 7, 0.36)
    caus = blur(shift(fd, int(away[0] * 16), int(away[1] * 16)), 5)
    core = blur(shift(disc(X, Y, bx, by, rb * 0.5), int(away[0] * 22), int(away[1] * 22)), 4)
    c = np.array(C(liq), F)
    img = img + ((caus * 0.20 + core * 0.34))[..., None] * c[None, None, :] * np.array([1.2, 0.62, 0.36], F)
    sub = img[sl].copy()
    dist_t = np.hypot(Xs - tx, Ys - ty)
    wall = sub * (0.92 + 0.05 * np.clip(dist_t / trad, 0, 1))[..., None] + 0.03
    out = comp(sub, np.clip(wall, 0, 1), body)
    dl = np.clip(np.hypot(Xs - lx, Ys - ly) / max(lrad, 1), 0, 1)
    tl = np.array([KR_LAMP[0] - gx, KR_LAMP[1] - gy], F)
    tl = tl / max(1e-3, float(np.hypot(*tl)))
    ox, oy = bx + away[0] * rb * 0.55, by + away[1] * rb * 0.55
    far = np.exp(-((np.hypot(Xs - ox, Ys - oy) / (rb * 0.95)) ** 2) * 1.5) * 0.9
    deep = c * (0.42 + 0.12 * (1 - dl))[..., None] + far[..., None] * np.clip(c * 0.95 + np.array([0.20, 0.08, 0.0], F), 0, 1) * 0.75
    deep = deep * (1 - 0.32 * dl ** 4)[..., None]
    side = np.clip(drink - top, 0, 1)
    out = comp(out, np.clip(c * 1.05 + 0.02, 0, 1), side * 0.9)
    out = comp(out, np.clip(deep, 0, 1), top)
    ring_b = np.exp(-((np.hypot(Xs - bx, Ys - by) - rb * 0.8) / 1.5) ** 2) * top
    out = out * (1 - 0.14 * ring_b)[..., None] + ring_b[..., None] * 0.05
    # the lamp's round reflection on the tea, on the side towards the lamp, and the bright meniscus
    rx_, ry_ = lx + tl[0] * lrad * 0.42, ly + tl[1] * lrad * 0.42
    refl = np.exp(-((np.hypot(Xs - rx_, Ys - ry_) / (lrad * 0.17)) ** 2) * 1.4) * top
    out = out + (refl * 0.75)[..., None] * np.array([1.0, 0.92, 0.78], F)
    men = np.exp(-((np.hypot(Xs - lx, Ys - ly) - lrad + 1.0) / 1.0) ** 2) * top
    out = out + (men * 0.30)[..., None]
    empty = np.clip(body - drink, 0, 1) * (dist_t < trad - 1)
    out = out + (empty * 0.05)[..., None]
    band = np.zeros(Xs.shape, F)
    for z in np.linspace(h - 9, h - 1, 6):
        px, py, k = proj(z)
        band = np.maximum(band, disc(Xs, Ys, px, py, (rb + (rr - rb) * z / h) * k))
    band = np.clip(band - disc(Xs, Ys, tx, ty, trad - 4.0), 0, 1)
    fb = np.zeros((H, W), F)
    fb[sl] = band
    grgb, ga = gold_render(fb, width=2, seed=seed, palette=PAL['gold'], rough=0.2)
    out = comp(out, grgb[sl], ga[sl])
    rim = np.exp(-((dist_t - trad + 0.8) / 0.9) ** 2)
    out = out + (rim * 0.40)[..., None]
    ang = np.arctan2(Ys - ty, Xs - tx)
    thL = np.arctan2(tl[1], tl[0])
    wr = lambda a: (a + np.pi) % (2 * np.pi) - np.pi
    glint = (np.exp(-(wr(ang - thL) / 0.16) ** 2) * 0.55 + np.exp(-(wr(ang - thL - np.pi) / 0.12) ** 2) * 0.22) * np.exp(-((dist_t - trad + 2.5) / 1.6) ** 2)
    out = out + glint[..., None]
    img[sl] = np.clip(out, 0, 1)
    return img, (lx, ly, lrad)


def kr_tea(img, X, Y, gx, gy, seed):
    """A small gold-rimmed glass of red tea with a sprig of mint, seen from above."""
    from designs_q import leaf_layer
    img, (lx, ly, lrad) = kr_glass(img, X, Y, gx, gy, 31.0, 44.0, 96.0, 74.0, '#C2581C', seed)
    surf = np.clip(lrad - np.hypot(X - lx, Y - ly) + 0.5, 0, 1)
    keep = img.copy()
    r = rng(seed + 5)
    a0 = r.random() * 6.28
    for (da, L_, wd, ox, oy, cl) in ((0.0, 30, 8.5, -7, 4, '#4E8A3B'), (2.2, 25, 7.5, -5, 7, '#61A049'), (4.1, 20, 6.5, -6, 5, '#578F40')):
        p0 = (lx + ox, ly + oy)
        img = leaf_layer(img, p0, (p0[0] + L_ * np.cos(a0 + da), p0[1] + L_ * np.sin(a0 + da)), wd, cl, seed + 7, sh=(1, 3, 2, 0.35))
    return comp(keep, img, surf)


def kr_tray(img, X, Y, cx, cy, R, seed):
    """A small round tray of polished steel: spun rings, a rolled rim and the lamp's light sliding round it."""
    Lt, pool = kr_light(X, Y, 6)
    dx, dy = X - cx, Y - cy
    rr = np.hypot(dx, dy)
    m = np.clip(R - rr + 0.5, 0, 1)
    img = shadow(img, m, 7, 11, 10, 0.55, (0.08, 0.03, 0.02))
    img = shadow(img, m, 2, 3, 2.5, 0.5, (0.06, 0.02, 0.01))
    q = rr / R
    rim = np.sqrt(np.clip(1 - ((q - 0.94) / 0.06) ** 2, 0, 1)) * (q > 0.88)
    hgt = rim * 6.0 - 1.2 * sstep(0.80, 0.88, q)
    nrm = normals(blur(hgt, 0.6), 0.125)
    th = np.arctan2(dy, dx)
    thL = np.arctan2(KR_LAMP[1] - cy, KR_LAMP[0] - cx)
    wr = lambda a: (a + np.pi) % (2 * np.pi) - np.pi
    # brushed in circles: the light streaks across the tray towards and away from the lamp
    aniso = np.exp(-(wr(th - thL) / 0.30) ** 2) + 0.55 * np.exp(-(wr(th - thL - np.pi) / 0.26) ** 2)
    spin = 0.5 + 0.5 * np.sin(rr * 3.1 + 3.0 * fbm(H, W, 40, 2, seed))
    t = 0.40 + 0.40 * aniso * np.clip(q, 0.2, 1) ** 0.6 + 0.022 * (spin - 0.5) + 0.06 * (fbm(H, W, 3, 2, seed + 1) - 0.5)
    dif = np.clip((nrm * Lt).sum(2), 0, 1)
    t = np.where(q > 0.88, 0.30 + 0.70 * dif ** 3, t)
    steel = ramp(np.clip(t, 0, 1), [(0, hexc('1E1F22')), (0.35, hexc('5B5E64')), (0.65, hexc('A7ABB2')), (0.88, hexc('E4E6EA')), (1, hexc('FFFFFF'))])
    steel = steel * (0.70 + 0.50 * pool)[..., None] * KR_WARM
    return comp(img, np.clip(steel, 0, 1), m)


def kr_bowl(img, X, Y, cx, cy, R, seed):
    """A white porcelain bowl of roasted seeds (the evening's «حب»), with a few husks dropped beside it."""
    from designs_g import Pile
    Lb, pool = kr_light(X, Y, 30)
    rr = np.hypot(X - cx, Y - cy)
    m = np.clip(R - rr + 0.5, 0, 1)
    img = shadow(img, m, 9, 14, 12, 0.55, (0.08, 0.03, 0.02))
    img = shadow(img, m, 2, 3, 3, 0.5, (0.06, 0.02, 0.01))
    q = rr / R
    lip = np.sqrt(np.clip(1 - ((q - 0.95) / 0.05) ** 2, 0, 1)) * (q > 0.9)
    wall = np.clip((q - 0.62) / 0.28, 0, 1) * (q <= 0.9)
    hgt = lip * 3.0 + wall * 14.0 * (q <= 0.9)
    nrm = normals(blur(hgt, 1.0), 0.125)
    por = np.zeros((H, W, 3), F) + C('#F6F2EA')
    band = np.exp(-((q - 0.955) / 0.012) ** 2) * 0.9 + np.exp(-((q - 0.915) / 0.006) ** 2) * 0.7
    por = comp(por, C('#2B5394'), np.clip(band, 0, 1))
    col = kr_shade(nrm, Lb, pool, por, 0.34, 0.6, power=900, sheen=0.06)
    img = comp(img, np.clip(col, 0, 1), m)
    # the seeds: striped sunflower seeds and pale pumpkin seeds heaped inside
    r = rng(seed)
    pile = Pile()
    inner = R * 0.80
    for _ in range(170):
        a, d_ = r.uniform(0, 2 * np.pi), inner * np.sqrt(r.random()) * 0.97
        x, y = cx + d_ * np.cos(a), cy + d_ * np.sin(a)
        if r.random() < 0.62:
            pile.add(x, y, 6.2, 3.1, r.uniform(0, np.pi), C('#2E2C2A') * r.uniform(0.85, 1.25), 0.6, 0.35, crease=0.0)
        else:
            pile.add(x, y, 6.0, 3.7, r.uniform(0, np.pi), C('#E6DCC2') * r.uniform(0.9, 1.05), 0.5, 0.25, crease=0.05)
    keep = np.clip(inner - rr + 0.5, 0, 1)
    img = shadow(img, pile.a * keep, 1, 2, 1.6, 0.45)
    lit = (0.62 + 0.45 * pool)[..., None] * KR_WARM
    stripes = 1 - 0.0
    img = comp(img, np.clip(pile.rgb * lit, 0, 1), pile.a * keep)
    husk = Pile()
    for _ in range(9):
        a, d_ = r.uniform(np.pi * 0.55, np.pi * 1.35), R + r.uniform(14, 60)
        husk.add(cx + d_ * np.cos(a), cy + d_ * np.sin(a), 5.6, 2.2, r.uniform(0, np.pi), C('#3A3632'), 0.25, 0.2)
    img = shadow(img, husk.a, 1, 2, 1.4, 0.4)
    img = comp(img, np.clip(husk.rgb * (0.5 + 0.4 * pool)[..., None], 0, 1), husk.a)
    return img


def d_kairam(seed=151):
    X, Y = grid(H, W)
    r = rng(seed)

    # ---- the rug, and the board's soft shadow on it
    img = kr_rug(seed + 1)
    outer, inner = kr_board_masks()
    img = shadow(img, outer, 10, 16, 22, 0.70, (0.05, 0.02, 0.01))
    img = shadow(img, outer, 2, 3, 3.5, 0.6, (0.04, 0.015, 0.01))

    # ---- the playing surface: rotary-cut birch, varnished, then the ink, then powder
    birch = kr_birch(seed + 2)
    L, pool = kr_light(X, Y, 0)
    flat = np.dstack([np.zeros((H, W), F), np.zeros((H, W), F), np.ones((H, W), F)])
    wear = 0.84 + 0.16 * fbm(H, W, 30, 3, seed + 3)
    black = M(lambda d, s: kr_marks(d, s, 'black')) * wear
    red = np.maximum(M(lambda d, s: kr_marks(d, s, 'red')), M(lambda d, s: kr_marks(d, s, 'fill'))) * wear
    rose = M(lambda d, s: kr_marks(d, s, 'rose'))
    # the middle is worn pale by years of play
    rho = np.hypot(X - KR_CX, Y - KR_CY)
    rose = rose * (0.26 + 0.10 * fbm(H, W, 20, 2, seed + 4)) * (1 - 0.3 * np.exp(-(rho / 46.0) ** 2))
    alb = comp(birch, C('#18100A'), black * 0.9)
    alb = comp(alb, C('#A3201C'), red * 0.92)
    alb = comp(alb, alb * 0.35 + C('#A3241F') * 0.65, rose)
    # carrom powder: a thin film, thicker in patches and against the frame, fine specks, cleaner trails
    patch = sstep(0.25, 0.85, fbm(H, W, 6, 3, seed + 5))
    di = cv2.distanceTransform((inner > 0.5).astype(np.uint8), cv2.DIST_L2, 5)
    film = 0.030 + 0.040 * patch + 0.06 * np.exp(-di / 18.0)
    sp = np.zeros((H, W), F)
    n = 80000
    xs_, ys_ = r.uniform(KR_PX0, KR_PX1, n), r.uniform(KR_PY0, KR_PY1, n)
    keep = r.random(n) < 0.30 + 0.70 * patch[ys_.astype(int), xs_.astype(int)]
    np.add.at(sp, (ys_[keep].astype(int), xs_[keep].astype(int)), (0.25 + 0.75 * r.random(int(keep.sum())) ** 2).astype(F))
    sp = blur(sp, 0.5)
    trails = [((300, 1060), (420, 860), (640, 640)), ((585, 1052), (700, 860), (758, 540)), ((200, 980), (190, 760), (160, 520)),
              ((560, 520), (420, 470), (180, 520)), ((700, 1100), (560, 1110), (260, 1090)), ((450, 1050), (300, 800), (150, 600))]
    tr = M(lambda d, s: [d.line(P(bez(*t, 30), s), fill=255, width=int(24 * s), joint='curve') for t in trails])
    tr = blur(tr, 2.5)
    ridge = np.clip(blur(tr, 5) - tr, 0, 1) * 2.2
    film = film * (1 - 0.65 * tr) + 0.04 * ridge
    sp = sp * (1 - 0.8 * tr)
    alb = alb * (1 - film)[..., None] + film[..., None] * C('#FFFFFF')[None, None, :]
    alb = alb + (np.clip(sp, 0, 1) * 0.26)[..., None]
    gloss = np.clip(0.30 - 2.2 * film, 0.02, 0.3)
    surf = kr_shade(flat, L, pool, alb, 0.16, gloss, power=2600, sheen=0.03, spow=220)
    # the frame's inner edge shades the surface beside it, most on the side away from the lamp
    ao = np.exp(-di / 6.0) * 0.28
    lee = (np.exp(-np.clip(X - KR_PX0, 0, None) / 5.0) * (X > KR_PX0) + np.exp(-np.clip(Y - KR_PY0, 0, None) / 5.0) * (Y > KR_PY0))
    surf = surf * (1 - ao - 0.18 * np.clip(lee, 0, 1))[..., None]
    img = comp(img, np.clip(surf, 0, 1), inner)

    # ---- the four pockets: the hole, the net hanging in the dark, a worn bevel round the edge
    for (px, py) in ((KR_PX0 + KR_PR + 2, KR_PY0 + KR_PR + 2), (KR_PX1 - KR_PR - 2, KR_PY0 + KR_PR + 2), (KR_PX0 + KR_PR + 2, KR_PY1 - KR_PR - 2), (KR_PX1 - KR_PR - 2, KR_PY1 - KR_PR - 2)):
        dd = np.hypot(X - px, Y - py)
        hole = np.clip(KR_PR - dd + 0.5, 0, 1)
        lx_, ly_ = KR_LAMP[0] - px, KR_LAMP[1] - py
        ll = np.hypot(lx_, ly_)
        ux, uy = (X - px) / KR_PR, (Y - py) / KR_PR
        far = np.clip(0.5 - 0.5 * (ux * lx_ + uy * ly_) / ll, 0, 1)       # the wall facing the lamp catches it
        a1, a2 = (X + Y) / 1.4142, (X - Y) / 1.4142
        net = np.maximum(np.exp(-((a1 % 5.5 - 2.75) / 0.5) ** 2), np.exp(-((a2 % 5.5 - 2.75) / 0.5) ** 2))
        depth = np.clip(dd / KR_PR, 0, 1)
        inside = C('#080403')[None, None, :] + (net * (0.04 + 0.14 * (1 - depth) ** 0.5) * (dd < KR_PR - 4))[..., None] * C('#B89070')
        wallk = np.exp(-((dd - KR_PR + 2.0) / 2.2) ** 2) * far ** 1.5
        inside = inside + (wallk * 0.55)[..., None] * C('#D8B486')
        img = comp(img, np.clip(inside, 0, 1), hole)
        bev = np.exp(-((dd - KR_PR - 1.6) / 1.4) ** 2)
        img = img * (1 + 0.28 * bev * (1 - 2 * far))[..., None]

    # ---- the frame: dark rosewood, four mitred pieces with rounded edges, lacquered
    fr = np.clip(outer - inner, 0, 1)
    dl, dr_, dt, db = X - KR_BX0, KR_BX1 - X, Y - KR_BY0, KR_BY1 - Y
    piece = np.argmin(np.stack([dt, db, dl, dr_]), 0)
    WOOD = [(0.0, '#0E0503'), (0.3, '#26110A'), (0.55, '#421E12'), (0.8, '#63311B'), (1.0, '#834526')]
    wh = kr_wood(seed + 6, 'x', WOOD, ring=18.0, k=1.0)
    wv = kr_wood(seed + 7, 'y', WOOD, ring=18.0, k=1.0)
    alb = np.where((piece < 2)[..., None], wh, wv)
    do = cv2.distanceTransform((outer > 0.5).astype(np.uint8), cv2.DIST_L2, 5)
    din = cv2.distanceTransform((inner < 0.5).astype(np.uint8), cv2.DIST_L2, 5)
    ho = np.sqrt(np.clip(1 - (1 - np.clip(do / 16.0, 0, 1)) ** 2, 0, 1))
    hi = np.sqrt(np.clip(1 - (1 - np.clip(din / 7.0, 0, 1)) ** 2, 0, 1))
    hgt = np.minimum(ho, hi) * 16.0
    nrm = normals(blur(hgt, 0.7), 0.125)
    Lf, poolf = kr_light(X, Y, 16)
    fcol = kr_shade(nrm, Lf, poolf, alb, 0.22, 1.3, power=2600, sheen=0.10, spow=120)
    # a faint reflection of the room in the lacquer, brighter on the flat top
    fcol = fcol + (0.035 * nrm[..., 2] ** 8 * poolf)[..., None]
    pj = (piece != shift(piece, 1, 0)) | (piece != shift(piece, 0, 1))
    joint = blur(pj.astype(F), 0.6) * (do > 1.5) * (din > 1.5)
    fcol = fcol * (1 - 0.6 * np.clip(joint * 1.6, 0, 1))[..., None]
    img = comp(img, np.clip(fcol, 0, 1), fr)

    # ---- the coins, the queen and the striker; two won coins resting on the frame
    coins = [((300, 506), 'light'), ((327, 521), 'dark'), ((178, 548), 'light'), ((720, 520), 'queen'), ((759, 566), 'dark'),
             ((152, 700), 'light'), ((166, 940), 'dark'), ((750, 850), 'light'), ((380, 1098), 'dark'), ((409, 1110), 'light'),
             ((180, 1068), 'light'), ((744, 1097), 'dark'), ((520, 494), 'dark')]
    acc = np.zeros((H, W), F)
    for (cx, cy), kind in coins:
        acc = kr_coin_shadow(acc, X, Y, cx, cy, 14.5)
    acc = kr_coin_shadow(acc, X, Y, 585, 1051, 20.5, 7.0)
    for (cx, cy) in ((250, 1165), (281, 1170)):
        acc = kr_coin_shadow(acc, X, Y, cx, cy, 14.5, 6.0, 16.0)
    img = img * (1 - 0.45 * blur(acc, 2.4))[..., None]
    con = np.zeros((H, W), F)
    for (cx, cy), kind in coins + [((585, 1051), 'striker')]:
        con = np.maximum(con, np.clip((20.5 if kind == 'striker' else 14.5) + 1.0 - np.hypot(X - cx, Y - cy), 0, 1))
    img = img * (1 - 0.40 * blur(con, 1.5))[..., None]
    for i, ((cx, cy), kind) in enumerate(coins):
        img = kr_coin(img, X, Y, cx, cy, 14.5, kind, seed + 20 + i)
    img = kr_coin(img, X, Y, 585, 1051, 20.5, 'striker', seed + 40)
    img = kr_coin(img, X, Y, 250, 1165, 14.5, 'light', seed + 41, 16.0)
    img = kr_coin(img, X, Y, 281, 1170, 14.5, 'light', seed + 42, 16.0)

    # ---- beside the board: two glasses of tea with mint on a steel tray, and a bowl of seeds
    img = kr_tray(img, X, Y, 204, 1422, 128.0, seed + 49)
    img = kr_tea(img, X, Y, 176, 1374, seed + 50)
    img = kr_tea(img, X, Y, 270, 1464, seed + 51)
    img = kr_bowl(img, X, Y, 742, 1356, 66.0, seed + 52)

    # ---- warm evening grade
    img = np.where(img < 0.88, img, 0.88 + 0.12 * (1 - np.exp(-(img - 0.88) / 0.12)))
    return finish(img, 0.34, 0.010, seed + 60)
