"""Invitation backgrounds, part O: the Egyptian zaffa candelabra lit for the henna night and the wedding procession,
a Kuwaiti toy boom with sadu sails on stitched felt waves (newborns, birthdays), and Egypt's North Coast seen from above (graduations, gatherings)."""
import numpy as np
import cv2
from kit import *  # noqa: F401,F403
from kit import shadow, shift, PAL, BRASS, H, W, C, F, P, M, rgba, foil, paint, layer, vgrad, glow, ellipse, line, bez, bez3, leaf_pts, emboss, finish, fbm, blur, grain, comp, gold_render, grid, rng, warp, hexc, normals, lambert, spec, ramp, norm01, linen, star_points
from designs_a import catenary_pts
from designs_g import sstep, Pile, path_frame, resample
from designs_j import unit3, revolve, metal_shade
from designs_l import poly, blur_xy, smooth_curve, wood_tex


def disc(X, Y, cx, cy, r):
    """Anti-aliased disc."""
    return np.clip(r - np.hypot(X - cx, Y - cy) + 0.5, 0, 1)


def gauss(X, Y, cx, cy, r):
    return np.exp(-((X - cx) ** 2 + (Y - cy) ** 2) / (r * r))


# ------------------------------------------------------------------ Egyptian: the zaffa candelabra (shamadan), every candle lit, pearl strings on its rings
def drape(seed, base, sheen, period=124):
    """Velvet backdrop hanging in soft vertical folds."""
    X, Y = grid(H, W)
    wob = (fbm(H, W, 3, 3, seed) - 0.5) * 70
    ph = (X + wob + 0.05 * Y) / period * 2 * np.pi
    fold = 0.5 + 0.5 * np.sin(ph + 0.7 * np.sin(ph * 0.5 + 1.3))
    lum = 0.5 + 0.42 * fold ** 1.6
    pile = fbm(H, W, 160, 2, seed + 1)
    patches = fbm(H, W, 4, 4, seed + 2)
    lum = lum * (0.9 + 0.2 * patches) * (1 + 0.05 * (pile - 0.5))
    b = np.array(C(base), F)
    sh = np.array(C(sheen), F)
    img = b[None, None, :] * lum[..., None] + sh[None, None, :] * (np.clip(fold - 0.75, 0, 1) * 0.5 * patches)[..., None]
    return np.clip(img + grain(H, W, 0.02, seed + 3)[..., None] * b, 0, 1)


def flame_layer(X, Y, fx, fy, h, w, lean, seed):
    """A candle flame standing on (fx, fy): blue root, white core, golden body, orange tip. Returns rgb, alpha."""
    x0, x1 = int(max(0, fx - w * 2)), int(min(W, fx + w * 2 + 1))
    y0, y1 = int(max(0, fy - h * 1.25)), int(min(H, fy + h * 0.3))
    rgb = np.zeros((H, W, 3), F)
    a = np.zeros((H, W), F)
    if x1 <= x0 or y1 <= y0:
        return rgb, a
    xs, ys = X[y0:y1, x0:x1], Y[y0:y1, x0:x1]
    t = (fy - ys) / h
    u = np.clip((t + 0.16) / 1.16, 0, 1)
    hw = (w / 2) * np.sin(np.pi * u ** 0.55) ** 0.85 + 0.01
    cx = fx + lean * np.clip(t, 0, 1) ** 2
    dd = np.abs(xs - cx) / hw
    inside = (t > -0.16) & (t < 1.0)
    al = sstep(1.05, 0.7, dd) * inside * (1 - 0.25 * sstep(0.7, 1.0, t))
    core = sstep(0.62, 0.15, dd) * sstep(0.78, 0.25, t) * sstep(-0.12, 0.08, t)
    body = np.array(C('#FFC85A'), F) * (1 - sstep(0.45, 1.0, t))[..., None] + np.array(C('#FF8A2E'), F) * sstep(0.45, 1.0, t)[..., None]
    col = body * (1 - core)[..., None] + np.array(C('#FFFBEA'), F) * core[..., None]
    root = sstep(0.1, -0.08, t) * sstep(0.2, 0.75, dd)
    col = col * (1 - root * 0.75)[..., None] + np.array(C('#4D6BFF'), F) * (root * 0.75)[..., None]
    al = np.clip(al * (1 - 0.45 * root), 0, 1)
    rgb[y0:y1, x0:x1] = np.clip(col, 0, 1)
    a[y0:y1, x0:x1] = al
    return rgb, a


def d_shamadan():
    X, Y = grid(H, W)
    r = rng(9301)
    # ---- deep wine velvet hanging behind, warmed by the candles
    img = drape(9302, '#3B0D22', '#9A3A5A')
    img = img * (0.62 + 0.38 * sstep(-200, 1300, Y))[..., None]
    img = glow(img, 450, 1180, 520, '#7A2A2E', 0.5)
    img = glow(img, 450, 1150, 260, '#B4572C', 0.18)

    # ---- bokeh of other candles in the hall, kept soft and away from the names
    bk = np.zeros((H, W), F)
    for _ in range(46):
        bx = r.random() * W
        by = r.random() * 1250
        rad = 12 + 34 * r.random() ** 1.6
        k = 0.05 + 0.14 * r.random()
        if 150 < bx < 750 and 110 < by < 800:
            k *= 0.28
        dd = np.hypot(X - bx, Y - by)
        bk += (np.clip(rad - dd, 0, 1.5) / 1.5 * (0.75 + 0.25 * sstep(rad * 0.55, rad, dd))) * k
    bk = blur(bk, 1.6)
    img = img + bk[..., None] * np.array(C('#FFC27A'), F)

    CX = 450
    EL = 0.15                    # the rings are seen from a little above
    tiers = [(1484, 300, 11), (1324, 222, 9), (1178, 150, 7), (1054, 86, 5)]
    LTB = unit3((-0.35, -0.75, 0.6))

    items = []   # (depth, kind, data)
    flames = []

    # column: a turned brass stem with a knop between each ring and a cup on top for the crowning candle
    prof = [(958, 0), (960, 15), (966, 19), (972, 13), (980, 8)]
    def knop(yc, rr):
        return [(yc - rr * 1.1, 9), (yc - rr * 0.8, rr * 0.75), (yc - rr * 0.3, rr), (yc + rr * 0.3, rr), (yc + rr * 0.8, rr * 0.75), (yc + rr * 1.1, 9)]
    prof += knop(1010, 16)
    prof += [(1046, 9), (1050, 24), (1058, 24), (1062, 10)]
    prof += knop(1118, 20)
    prof += [(1170, 10), (1174, 27), (1182, 27), (1186, 11)]
    prof += knop(1252, 24)
    prof += [(1316, 11), (1320, 30), (1328, 30), (1332, 12)]
    prof += knop(1406, 27)
    prof += [(1476, 12), (1480, 34), (1488, 34), (1492, 13), (1530, 15), (1560, 26), (1590, 38), (1610, 44)]
    cm, cN, cS = revolve(CX, prof)
    items.append((0.0, 'column', None))

    for ti, (ty, R, n) in enumerate(tiers):
        ry = R * EL
        items.append((-R * 0.62, 'arc', (ty, R, ry, 'back')))
        items.append((R * 0.62, 'arc', (ty, R, ry, 'front')))
        items.append((R * 0.63, 'drops', (ty, R, ry)))
        for k in range(6):
            th = np.pi / 6 + k * np.pi / 3
            items.append((R * np.sin(th) * 0.5 - 1, 'arm', (ty, R, ry, th)))
        for i in range(n):
            th = np.pi / 2 + np.pi / n + 2 * np.pi * i / n
            z = R * np.sin(th)
            if np.sin(th) < 0 and abs(np.cos(th)) < 0.15:
                continue   # hidden behind the stem: only its flame would peek out
            items.append((z, 'candle', (ti, ty, R, ry, th, i)))
    # the crowning candle on the top cup
    items.append((1.0, 'candle', (4, 958, 0, 0, np.pi / 2, 0)))
    items.sort(key=lambda t: t[0])

    def brass_mask(mask, width=3, seed=1, rough=0.3):
        g, ga = gold_render(mask, width=width, seed=seed, palette=BRASS, rough=rough)
        return g, ga

    garland_spots = {0: [], 1: []}
    for depth, kind, data in items:
        if kind == 'column':
            col = metal_shade(cN, BRASS, LTB, amb=0.2, k=0.66, env=0.22, sp=0.8, pw=50)
            img = shadow(img, cm, 6, 8, 6, 0.3)
            img = comp(img, col, cm)
        elif kind == 'arc':
            ty, R, ry, side = data
            def fn(d, s, ty=ty, R=R, ry=ry, side=side):
                a0, a1 = (180, 360) if side == 'back' else (0, 180)
                d.arc([(CX - R) * s, (ty - ry) * s, (CX + R) * s, (ty + ry) * s], a0, a1, fill=255, width=max(1, int(8 * s)))
                d.arc([(CX - R + 3) * s, (ty - ry + 9) * s, (CX + R - 3) * s, (ty + ry + 9) * s], a0, a1, fill=255, width=max(1, int(3 * s)))
            m = M(fn)
            g, ga = brass_mask(m, 3, 9310 + int(R))
            img = shadow(img, m, 3, 6, 4, 0.35)
            img = comp(img, g, ga)
        elif kind == 'arm':
            ty, R, ry, th = data
            # a bracket rising from below the ring at the column out to the ring, with a small curl near the stem
            pts = []
            for p_ in np.linspace(0, 1, 40):
                rho = 13 + (R - 15) * p_
                hh = 52 * (1 - p_) ** 1.7
                pts.append((CX + np.cos(th) * rho, ty + hh + np.sin(th) * rho * EL))
            cx_, cy_ = pts[6]
            curl = [(cx_ + np.cos(th) * 9 * np.cos(a) - 0, cy_ + 9 * np.sin(a) - 4) for a in np.linspace(np.pi * 0.5, np.pi * 2.3, 18)]
            m = M(lambda d, s, pts=pts, curl=curl: (line(d, s, pts, 4.6), line(d, s, curl, 3.2)))
            g, ga = brass_mask(m, 2, 9320 + int(th * 10))
            img = shadow(img, m, 2, 4, 3, 0.3)
            img = comp(img, g, ga)
        elif kind == 'drops':
            ty, R, ry = data
            def fn(d, s, ty=ty, R=R, ry=ry):
                for a in np.radians(np.arange(8, 176, 12)):
                    px, py = CX + np.cos(a) * R, ty + np.sin(a) * ry + 5
                    line(d, s, [(px, py), (px, py + 7)], 1.6)
                    d.polygon(P([(px, py + 7), (px + 3.6, py + 13), (px, py + 21), (px - 3.6, py + 13)], s), fill=255)
            m = M(fn)
            g, ga = brass_mask(m, 1, 9340 + int(R))
            img = shadow(img, m, 1, 3, 2, 0.3)
            img = comp(img, g, ga)
        else:
            ti, ty, R, ry, th, i = data
            sc = 1 + 0.05 * np.sin(th)
            bx = CX + np.cos(th) * R
            by = ty + np.sin(th) * ry
            if ti == 4:
                sc = 1.08
            # bobeche cup
            cup = [(by - 16 * sc, 19 * sc), (by - 11 * sc, 17 * sc), (by - 5 * sc, 11 * sc), (by, 7 * sc)]
            m, N, S = revolve(bx, cup)
            colc = metal_shade(N, BRASS, LTB, amb=0.24, k=0.62, env=0.2, sp=0.9, pw=40)
            img = comp(img, colc, m)
            lip = M(lambda d, s, bx=bx, by=by, sc=sc: ellipse(d, s, bx, by - 16 * sc, 19 * sc, 3.2 * sc, outline=255, width=max(1, int(2.2 * s))))
            g, ga = brass_mask(lip, 1, 9330 + i)
            img = comp(img, g, ga)
            # candle
            hgt = (84 + 14 * r.random()) * sc * (0.92 if ti == 4 else 1.0)
            rad = 11.5 * sc
            top = by - 14 * sc - hgt
            cprof = [(top, rad * 0.94), (top + 3, rad), (by - 12 * sc, rad)]
            m, N, S = revolve(bx, cprof)
            dif = np.clip((N * unit3((-0.2, -0.4, 0.9))).sum(2), 0, 1)
            near_top = np.exp(-np.clip(Y - top, 0, None) / 26.0)
            wax = np.array(C('#F6ECDA'), F)
            colw = wax[None, None, :] * (0.5 + 0.5 * dif)[..., None] + (near_top * 0.32)[..., None] * np.array(C('#FFD9A0'), F)
            # two or three drips running down the front
            dr = np.zeros((H, W), F)
            for _ in range(int(r.integers(0, 3))):
                dxp = bx + (r.random() - 0.5) * rad * 1.2
                L = 10 + 26 * r.random()
                dr = np.maximum(dr, M(lambda d, s, dxp=dxp, L=L, top=top: (line(d, s, [(dxp, top + 2), (dxp, top + L)], 3.6 * sc), ellipse(d, s, dxp, top + L, 2.6 * sc, 3.0 * sc, fill=255))))
            colw = colw + (dr * 0.06)[..., None] - (shift(dr, 1, 1) * (1 - dr) * 0.1)[..., None]
            img = comp(img, np.clip(colw, 0, 1), m)
            topface = M(lambda d, s, bx=bx, top=top, rad=rad: ellipse(d, s, bx, top + 1, rad * 0.94, rad * 0.22, fill=255))
            img = comp(img, np.zeros((H, W, 3), F) + C('#FFF1D6'), topface * 0.9)
            wick = M(lambda d, s, bx=bx, top=top: line(d, s, [(bx, top + 1), (bx + 0.6, top - 7)], 1.8))
            img = comp(img, np.zeros((H, W, 3), F) + C('#2A1A12'), wick)
            flames.append((bx, top - 4, (36 + 10 * r.random()) * sc, 12.5 * sc, (r.random() - 0.5) * 5, ti))
            if ti in (0, 1) and np.sin(th) > -0.2:
                garland_spots[ti].append((th, bx, by))

    # ---- pearl strings looping between the cups on the two lower rings, a pearl drop under every loop
    from designs_a import pearls_on
    pearl_pts = []
    for ti in (0, 1):
        spots = sorted(garland_spots[ti], key=lambda t: t[1])
        sag = 34 if ti == 0 else 28
        for (_, x0_, y0_), (_, x1_, y1_) in zip(spots, spots[1:]):
            pts = catenary_pts((x0_, y0_ + 3), (x1_, y1_ + 3), sag, 8.6)
            pearl_pts += [p_ for j, p_ in enumerate(pts) if 0 < j < len(pts) - 1]
            mx_, my_ = (x0_ + x1_) / 2, (y0_ + y1_) / 2 + 3 + sag
            pearl_pts += [(mx_, my_ + 9 + k * 8.6) for k in range(3)]
    img = pearls_on(img, pearl_pts, 4.3, 9360)

    # ---- the flames, then the light they throw on everything
    light = np.zeros((H, W), F)
    for (fx, fy, h, w, lean, ti) in flames:
        light += gauss(X, Y, fx, fy - h * 0.4, 30) * 0.5 + gauss(X, Y, fx, fy - h * 0.4, 120) * 0.08
    warm = np.array(C('#FFB15C'), F)
    img = img + (np.clip(light, 0, 2.2) * 0.42)[..., None] * warm[None, None, :]
    big = gauss(X, Y, 450, 1180, 430)
    img = img + (big * 0.16)[..., None] * np.array(C('#FF9A4A'), F)
    for (fx, fy, h, w, lean, ti) in flames:
        frgb, fa = flame_layer(X, Y, fx, fy, h, w, lean, 9350)
        img = comp(img, frgb, fa)
        img = img + (gauss(X, Y, fx, fy - h * 0.45, 10) * 0.55)[..., None] * np.array(C('#FFE6B0'), F)
    return finish(np.clip(img, 0, 1), 0.28, 0.012, 9390)


# ------------------------------------------------------------------ Kuwaiti: a toy boom with sadu-woven lateen sails, riding stitched felt waves at sunset
LTF = unit3((-0.45, -0.6, 0.66))
SADU = {'r': '#A8322D', 'k': '#221C19', 'w': '#F1E7D3', 'o': '#D38B3B', 'g': '#4E7A5E'}


def felt_tex(seed):
    fib = norm01(blur(fbm(H, W, 300, 2, seed), 0.6))
    blot = fbm(H, W, 40, 3, seed + 1)
    return 1 + 0.07 * (fib - 0.5) + 0.05 * (blot - 0.5)


def felt(img, mask, col, tex, sh=(3, 6, 6, 0.28), puff=7.0, k=0.9):
    """A cut felt shape, puffed a little at its edges, with a soft shadow below."""
    hgt = blur(mask, puff)
    n = normals(hgt, 9.0)
    lit = np.clip((n * LTF).sum(2), 0, 1)
    shade = 1 + k * (lit - LTF[2])
    rgb = np.array(C(col), F)[None, None, :] * (tex * shade)[..., None]
    if sh:
        img = shadow(img, mask, *sh)
    return comp(img, np.clip(rgb, 0, 1), mask)


def stitches(pts, dash=8.0, gap=6.0, w=2.6):
    """Running stitch along a polyline, as a mask."""
    p = resample(pts, 1.0)
    per = dash + gap
    def fn(d, s):
        i = 0
        n = len(p)
        while i < n - 2:
            j = min(n - 1, i + int(dash))
            line(d, s, [tuple(p[i]), tuple(p[j])], w)
            i += int(per)
    return M(fn)


def thread(img, m, col='#FBF6EC'):
    img = shadow(img, m, 1, 1, 0.8, 0.35)
    return paint(img, m, col)


def sadu_rows():
    """Rows of a sadu weave, top to bottom, as strings of colour keys per motif band (8-cell repeats)."""
    rows = []
    rows += ['w' * 8] * 2
    rows += ['rrkkrrkk', 'rrkkrrkk', 'kkrrkkrr', 'kkrrkkrr']            # horse teeth
    rows += ['w' * 8]
    for k in range(4):                                                     # triangles
        rows.append(''.join('r' if abs(i - 3.5) <= k + 0.5 else 'k' for i in range(8)))
    rows += ['w' * 8, 'o' * 8, 'w' * 8]
    for k in (0, 1, 2, 3, 2, 1, 0):                                        # eye diamonds
        rows.append(''.join(('k' if abs(i - 3.5) <= 0.5 and k == 3 else 'r') if abs(i - 3.5) <= k + 0.5 else 'w' for i in range(8)))
    rows += ['w' * 8, 'kkkkkkkk', 'w' * 8]
    for k in range(4):                                                     # triangles, reversed
        rows.append(''.join('o' if abs(i - 3.5) <= 3.5 - k else 'r' for i in range(8)))
    rows += ['w' * 8, 'rrkkrrkk', 'kkrrkkrr', 'w' * 8]
    return rows


def sail(img, X, Y, A, B, Cc, seed, cell=7.0):
    """Lateen sail hanging under the yard A(forward, low) -> B(aft, high) to the clew Cc, woven in sadu bands parallel to the yard."""
    m = poly([A, B, Cc])
    ax, ay = A
    bx, by = B
    L = np.hypot(bx - ax, by - ay)
    ux, uy = (bx - ax) / L, (by - ay) / L
    nx, ny = -uy, ux
    if ny < 0:
        nx, ny = -nx, -ny
    u = (X - ax) * ux + (Y - ay) * uy
    v = (X - ax) * nx + (Y - ay) * ny
    vmax = (Cc[0] - ax) * nx + (Cc[1] - ay) * ny
    rows = sadu_rows()
    nr = len(rows)
    ri = (np.floor(v / cell).astype(int)) % nr
    ci = (np.floor(u / cell).astype(int)) % 8
    keys = np.array([[SADU[ch] for ch in row] for row in rows])
    pal = {h: np.array(C(h), F) for h in SADU.values()}
    col = np.zeros((H, W, 3), F)
    hexgrid = keys[ri, ci]
    for h, c in pal.items():
        col = np.where((hexgrid == h)[..., None], c[None, None, :], col)
    # woven texture: little ridges per cell, weft lines across
    cu = (u / cell) % 1.0
    cv_ = (v / cell) % 1.0
    weave = 1 - 0.1 * (0.5 - 0.5 * np.cos(cu * 2 * np.pi)) - 0.08 * (0.5 - 0.5 * np.cos(cv_ * 2 * np.pi * 2))
    vn = np.clip(v / max(vmax, 1), 0, 1)
    belly = 0.86 + 0.2 * np.sin(np.pi * vn) ** 0.8 - 0.08 * sstep(0.85, 1.0, vn)
    fold = 1 - 0.07 * np.exp(-(((u - L * 0.42) - (v - vmax * 0.5) * 0.6) / 40) ** 2)
    col = col * (weave * belly * fold * (1 + 0.05 * (fbm(H, W, 80, 2, seed) - 0.5)))[..., None]
    img = shadow(img, m, 8, 12, 10, 0.25)
    img = comp(img, np.clip(col, 0, 1), m)
    hem = M(lambda d, s: d.line(P([A, B, Cc, A], s), fill=255, width=max(1, int(3.2 * s)), joint='curve'))
    img = comp(img, np.zeros((H, W, 3), F) + np.array(C('#E9DDC6'), F), hem * m * 0.85)
    return img


def d_shera():
    X, Y = grid(H, W)
    r = rng(9401)
    # ---- soft linen sky: powder blue above, apricot at the horizon
    sky = vgrad([(0.0, '#C9DFEA'), (0.42, '#E4ECEC'), (0.72, '#F7E6D6'), (0.82, '#F8DCC4'), (1.0, '#F3CDB2')])
    img = sky * linen('#FFFFFF', 9402, 0.05)
    tex = felt_tex(9403)

    # ---- felt clouds with their running stitches, and three little felt stars
    def cloud(cx, cy, k):
        bumps = [(-1.0, 0.1, 0.42), (-0.55, -0.25, 0.55), (0.0, -0.42, 0.7), (0.55, -0.2, 0.56), (1.0, 0.12, 0.42)]
        def fn(d, s):
            for (bx, by, br) in bumps:
                ellipse(d, s, cx + bx * 120 * k, cy + by * 100 * k, br * 110 * k, br * 110 * k, fill=255)
            d.rectangle([(cx - 120 * k) * s, (cy + 0 * k) * s, (cx + 120 * k) * s, (cy + 52 * k) * s], fill=255)
        return M(fn)
    for (cx, cy, k, col) in ((150, 256, 0.95, '#FBF7F1'), (770, 168, 0.8, '#FFFBF6')):
        m = cloud(cx, cy, k)
        img = felt(img, m, col, tex, sh=(2, 6, 9, 0.14), k=0.55)
        er = cv2.erode((m > 0.5).astype(np.uint8), np.ones((19, 19), np.uint8))
        cs, _ = cv2.findContours(er, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        for c in cs:
            pts = [tuple(map(float, q[0])) for q in c[::2]]
            img = thread(img, stitches(pts + pts[:1], 7, 6, 2.2), '#E7D6C2')
    for (sx, sy, rr) in ((318, 132, 16), (600, 286, 12), (78, 420, 11)):
        m = poly(star_points(sx, sy, rr, 5, 0.48, -np.pi / 2))
        img = felt(img, m, '#F4CF7A', tex, sh=(1, 3, 3, 0.2), puff=3)
        img = thread(img, stitches(star_points(sx, sy, rr * 0.62, 5, 0.48, -np.pi / 2) + [star_points(sx, sy, rr * 0.62, 5, 0.48, -np.pi / 2)[0]], 4, 3, 1.4), '#FFF3D6')

    # ---- a big felt sun settling behind the waves
    sun = disc(X, Y, 706, 1262, 104)
    img = felt(img, sun, '#F6C982', tex, sh=None, puff=6)
    img = thread(img, stitches([(706 + 88 * np.cos(a), 1262 + 88 * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 160)], 7, 6, 2.2), '#FFF0CF')

    def wave_top(base, amp, per, ph):
        xs = np.arange(-30, W + 31, 2, dtype=F)
        c = 0.5 + 0.5 * np.cos(2 * np.pi * (xs + ph) / per)
        return xs, base - amp * c ** 1.7
    layers = [(1300, 24, 170, 20, '#B5DCDA'), (1372, 26, 190, 110, '#8EC6C8'), (1446, 28, 210, 40, '#68ABB5'), (1522, 30, 230, 150, '#4C8F9F')]

    def sea_layer(img, idx):
        base, amp, per, ph, col = layers[idx]
        xs, ys = wave_top(base, amp, per, ph)
        yt = np.interp(X[0], xs, ys)[None, :].repeat(H, 0)
        m = np.clip(Y - yt + 0.5, 0, 1)
        img = felt(img, m, col, tex, sh=(0, -5, 7, 0.22), puff=8)
        img = thread(img, stitches(list(zip(xs, ys + 11)), 9, 7, 2.4), '#F7F3EA')
        return img
    img = sea_layer(img, 0)

    # ---- the boom: hull of oiled teak planks, a painted sadu band under the gunwale, raked stem and high stern
    sheer = smooth_curve([(214, 1256), (300, 1281), (450, 1292), (600, 1282), (688, 1260)], 120)
    keel = smooth_curve([(688, 1260), (676, 1318), (600, 1362), (450, 1376), (300, 1360), (236, 1320), (214, 1256)], 140)
    hull_pts = [tuple(p) for p in sheer] + [tuple(p) for p in keel]
    hull = poly(hull_pts)
    wood = np.zeros((H, W, 3), F) + C('#B3784A')
    grainw = wood_tex(9404, False)
    sheer_y = np.interp(X, sheer[:, 0], sheer[:, 1])
    depth = Y - sheer_y
    plank = np.abs(((depth - 30) / 17.0) % 1.0 - 0.5)
    seams = sstep(0.47, 0.5, plank) * (depth > 28)
    shade = 1.06 - 0.38 * sstep(10, 95, depth) + 0.06 * (fbm(H, W, 6, 2, 9405) - 0.5)
    wood = wood * (grainw * shade * (1 - 0.32 * seams))[..., None]
    band = sstep(6, 8, depth) * sstep(30, 28, depth)
    bu = X / 13.0
    tri = np.abs((bu % 1.0) - 0.5) * 2
    bv = np.clip((depth - 8) / 20.0, 0, 1)
    motif = np.where((bv > tri)[..., None], np.array(C(SADU['r']), F)[None, None, :], np.array(C(SADU['k']), F)[None, None, :])
    motif = np.where((((depth - 8) < 3) | ((depth - 8) > 17))[..., None], np.array(C(SADU['w']), F)[None, None, :], motif)
    wood = comp(wood, np.clip(motif * shade[..., None] * 1.05, 0, 1), band * hull)
    rail = sstep(0, 1.5, depth) * sstep(7, 5, depth)
    wood = comp(wood, np.zeros((H, W, 3), F) + C('#7A4A2A'), rail)
    img = shadow(img, hull, 6, 10, 8, 0.3)
    img = comp(img, np.clip(wood, 0, 1), hull)
    # stem post at the bow and the stern post, and a little rail on the poop
    posts = M(lambda d, s: (line(d, s, [(684, 1262), (731, 1206)], 9), line(d, s, [(218, 1262), (200, 1214)], 9)))
    pc = np.zeros((H, W, 3), F) + C('#8E5A34')
    img = shadow(img, posts, 3, 4, 3, 0.3)
    img = comp(img, pc * wood_tex(9406, False)[..., None], posts)
    railm = M(lambda d, s: (line(d, s, [(214, 1232), (300, 1252)], 3), [line(d, s, [(x_, 1234 + (x_ - 214) * 0.23), (x_, 1258 + (x_ - 214) * 0.26)], 2.4) for x_ in range(222, 300, 13)]))
    img = comp(img, np.zeros((H, W, 3), F) + C('#6E4428'), railm)

    # ---- masts, lateen yards and the two sadu sails
    def spar(img, a, b, w, col='#7E5232'):
        m = M(lambda d, s: line(d, s, [a, b], w))
        img = shadow(img, m, 3, 4, 3, 0.28)
        g = np.zeros((H, W, 3), F) + C(col)
        return comp(img, g * wood_tex(9407, True)[..., None], m)
    # rigging and a pennant streaming from the masthead
    ropes = M(lambda d, s: (line(d, s, [(488, 962), (728, 1210)], 1.6), line(d, s, [(488, 962), (300, 1250)], 1.3), line(d, s, [(326, 1034), (204, 1216)], 1.3),
                            line(d, s, [(352, 1252), (400, 1276)], 1.2), line(d, s, [(238, 1240), (262, 1262)], 1.2)))
    img = comp(img, np.zeros((H, W, 3), F) + C('#5E4030'), ropes * 0.9)
    img = spar(img, (318, 1262), (326, 1032), 7)
    img = sail(img, X, Y, (402, 1116), (168, 1002), (238, 1240), 9410, 4.0)
    img = spar(img, (406, 1120), (160, 998), 5.5)
    img = spar(img, (474, 1290), (488, 960), 9)
    img = sail(img, X, Y, (688, 1138), (256, 938), (352, 1252), 9411, 4.6)
    img = spar(img, (694, 1142), (246, 932), 7)
    flag = poly([(489, 962)] + [(489 + t * 70, 962 + 6 * np.sin(t * 6.0) + t * 4 - 11 * (1 - t)) for t in np.linspace(0, 1, 14)] + [(489, 984)])
    img = felt(img, flag, SADU['r'], tex, sh=(2, 3, 3, 0.25), puff=2)

    for i in (1, 2, 3):
        img = sea_layer(img, i)
    return finish(img, 0.12, 0.008, 9490)


# ------------------------------------------------------------------ Egyptian: the North Coast at noon seen from above, turquoise water, white sand, umbrellas and towels
SUN = unit3((-0.5, -0.62, 0.6))


def umbrella(img, X, Y, cx, cy, R, cols, n, rot, sh=(62, 76)):
    """Beach umbrella seen straight down: striped gores on a shallow cone, sagging between the ribs, and its shadow."""
    x0, x1 = int(max(0, cx - R - 4)), int(min(W, cx + R + 5))
    y0, y1 = int(max(0, cy - R - 4)), int(min(H, cy + R + 5))
    dx, dy = X[y0:y1, x0:x1] - cx, Y[y0:y1, x0:x1] - cy
    rr = np.hypot(dx, dy)
    th = np.arctan2(dy, dx)
    k = ((th - rot) * n / (2 * np.pi)) % 1.0
    idx = np.floor(((th - rot) * n / (2 * np.pi)) % n).astype(int)
    edge = R * (1 - 0.05 * np.sin(np.pi * k) ** 1.3)
    m = np.clip(edge - rr + 0.5, 0, 1)
    full = np.zeros((H, W), F)
    full[y0:y1, x0:x1] = m
    img = shadow(img, full, sh[0], sh[1], 9, 0.3, (0.25, 0.2, 0.12))
    slope = 0.42 * np.clip(rr / R, 0, 1) ** 0.6
    bulge = 0.3 * np.sin(np.pi * k) * np.clip(rr / R, 0, 1)
    tx, ty = -np.sin(th), np.cos(th)
    nx = np.cos(th) * slope + tx * bulge * np.sign(k - 0.5) * -1
    ny = np.sin(th) * slope + ty * bulge * np.sign(k - 0.5) * -1
    N = np.dstack([nx, ny, np.ones_like(nx)])
    N /= np.linalg.norm(N, axis=2, keepdims=True)
    lit = np.clip((N * SUN).sum(2), 0, 1)
    pal = np.array([C(c) for c in cols], F)
    col = pal[idx % len(cols)] * (0.7 + 0.42 * lit)[..., None]
    rib = np.exp(-((np.minimum(k, 1 - k) * 2 * np.pi / n * rr) / 1.3) ** 2) * (rr > 14)
    col = col * (1 - 0.18 * rib)[..., None]
    col = col * (1 + 0.04 * (fbm(y1 - y0, x1 - x0, 30, 2, int(cx + cy)) - 0.5))[..., None]
    sub = img[y0:y1, x0:x1]
    sub = comp(sub, np.clip(col, 0, 1), m)
    fin = np.clip(11 - rr + 0.5, 0, 1)
    fn_ = np.dstack([dx / 11, dy / 11, np.sqrt(np.clip(1 - (rr / 11) ** 2, 0, 1))])
    fl = np.clip((fn_ * SUN).sum(2), 0, 1)
    sub = comp(sub, np.clip(np.array(C('#E8DCC4'), F) * (0.55 + 0.6 * fl)[..., None], 0, 1), fin)
    img[y0:y1, x0:x1] = sub
    return img


def towel(img, X, Y, cx, cy, w, h, ang, stripes, sw, seed):
    """Terry towel spread on the sand, striped across, with a knotted fringe at both ends."""
    ca, sa = np.cos(ang), np.sin(ang)
    u = (X - cx) * ca + (Y - cy) * sa
    v = -(X - cx) * sa + (Y - cy) * ca
    wob = (fbm(H, W, 14, 2, seed) - 0.5) * 4
    m = np.clip(w / 2 - np.abs(u) + wob + 0.5, 0, 1) * np.clip(h / 2 - np.abs(v) + 0.5, 0, 1)
    fr = np.zeros((H, W), F)
    for end in (-1, 1):
        q = (u / 7.0) % 1.0
        band = (np.abs(v - end * (h / 2 + 7)) < 7) & (np.abs(u) < w / 2 - 3)
        fr = np.maximum(fr, band * sstep(0.62, 0.38, np.abs(q - 0.5) * 2))
    img = shadow(img, np.clip(m + fr * 0.6, 0, 1), 9, 12, 6, 0.22, (0.25, 0.2, 0.12))
    i = (np.floor((v + h / 2) / sw).astype(int)) % len(stripes)
    pal = np.array([C(c) for c in stripes], F)
    col = pal[np.clip(i, 0, len(stripes) - 1)]
    terry = 1 + 0.08 * (norm01(fbm(H, W, 380, 1, seed + 1)) - 0.5)
    wr = fbm(H, W, 7, 3, seed + 2)
    creases = 1 - 0.07 * np.exp(-((wr - 0.5) / 0.03) ** 2)
    col = col * (terry * creases * (0.95 + 0.08 * wr))[..., None]
    img = comp(img, np.clip(col, 0, 1), m)
    img = comp(img, np.zeros((H, W, 3), F) + np.array(C(stripes[0]), F) * 0.95, fr * (1 - m))
    return img


def ball(img, X, Y, cx, cy, R, cols, rot):
    m = disc(X, Y, cx, cy, R)
    img = shadow(img, m, 22, 28, 6, 0.3, (0.25, 0.2, 0.12))
    dx, dy = (X - cx) / R, (Y - cy) / R
    nz = np.sqrt(np.clip(1 - dx * dx - dy * dy, 0, 1))
    N = np.dstack([dx, dy, nz])
    lit = np.clip((N * SUN).sum(2), 0, 1)
    th = np.arctan2(dy, dx) - rot
    idx = np.floor((th % (2 * np.pi)) / (2 * np.pi) * len(cols)).astype(int) % len(cols)
    pal = np.array([C(c) for c in cols], F)
    col = pal[idx]
    cap = np.hypot(dx, dy) < 0.2
    col = np.where(cap[..., None], np.array(C('#FFFFFF'), F), col)
    sp = np.clip((N * unit3(SUN + np.array([0, 0, 1], F))).sum(2), 0, 1) ** 40
    col = col * (0.5 + 0.6 * lit)[..., None] + sp[..., None] * 0.7
    return comp(img, np.clip(col, 0, 1), m)


def straw_hat(img, X, Y, cx, cy, R, band='#1F3B5C'):
    dx, dy = X - cx, Y - cy
    rr = np.hypot(dx, dy)
    th = np.arctan2(dy, dx)
    m = disc(X, Y, cx, cy, R)
    img = shadow(img, m, 16, 20, 8, 0.28, (0.25, 0.2, 0.12))
    weave = 0.5 + 0.5 * np.sin(rr * 1.6) * np.sin(th * 120 + rr * 0.2)
    col = np.array(C('#E2C48C'), F)[None, None, :] * (0.86 + 0.14 * weave)[..., None]
    crown_r = R * 0.52
    dome = np.sqrt(np.clip(1 - (rr / crown_r) ** 2, 0, 1))
    N = np.dstack([dx / crown_r, dy / crown_r, dome + 0.2])
    N /= np.linalg.norm(N, axis=2, keepdims=True)
    lit = np.where(rr < crown_r, np.clip((N * SUN).sum(2), 0, 1), 0.8 + 0.1 * np.clip(-(dx + dy) / (R * 2), -1, 1))
    col = col * (0.65 + 0.42 * lit)[..., None]
    col = col * (1 - 0.25 * np.exp(-((rr - crown_r - 2) / 3.0) ** 2))[..., None]
    bm = sstep(crown_r - 9, crown_r - 7, rr) * sstep(crown_r + 1, crown_r - 1, rr)
    col = comp(col, np.array(C(band), F)[None, None, :] * (0.7 + 0.3 * lit)[..., None], bm)
    return comp(img, np.clip(col, 0, 1), m)


def d_sahel():
    X, Y = grid(H, W)
    r = rng(9501)
    shore = 384 - 0.2 * (X[0] - 450) + 22 * np.sin(X[0] / 115 + 0.8) + 8 * np.sin(X[0] / 41 + 2)
    S = shore[None, :].repeat(H, 0)
    dw = S - Y                                   # > 0 in the water
    # ---- the sand: warm white, fine grain, wind ripples
    img = np.zeros((H, W, 3), F) + C('#F3E7D2')
    gr = fbm(H, W, 420, 1, 9502)
    rip = 0.5 + 0.5 * np.sin((X * 0.42 + Y * 0.9) / 6.5 + 3 * fbm(H, W, 6, 3, 9503))
    img = img * (0.985 + 0.05 * (gr - 0.5) - 0.018 * rip + 0.03 * (fbm(H, W, 5, 3, 9504) - 0.5))[..., None]
    img = img + grain(H, W, 0.03, 9505)[..., None] * 0.6
    # wet sand along the water's edge, glossy with the sky
    wet = sstep(-46, -6, dw)
    img = comp(img, np.array(C('#D8C19B'), F)[None, None, :] * (0.97 + 0.05 * gr)[..., None], wet * 0.9)
    img = img + (wet * sstep(-24, -2, dw) * 0.08)[..., None]
    # ---- the sea: pale over the sand, turquoise, then deep blue, with caustics and sun glitter
    wc = ramp(np.clip(dw / 430, 0, 1), [(0.0, hexc('D6F4EE')), (0.04, hexc('A8EBE0')), (0.14, hexc('62D3D2')), (0.34, hexc('2FB3C8')), (0.62, hexc('1C8EBA')), (1.0, hexc('17699C'))])
    n1 = warp(fbm(H, W, 16, 3, 9506), (fbm(H, W, 4, 2, 9507) - 0.5) * 40, (fbm(H, W, 4, 2, 9508) - 0.5) * 40)
    caus = (1 - np.abs(2 * n1 - 1)) ** 7
    n2 = fbm(H, W, 26, 2, 9509)
    caus2 = (1 - np.abs(2 * n2 - 1)) ** 9
    shallow = np.exp(-np.clip(dw, 0, None) / 150)
    wc = wc + ((caus * 0.32 + caus2 * 0.18) * shallow)[..., None] * np.array([0.85, 1.0, 0.95], F)
    glit = (r.random((H, W)) > 0.9993).astype(F) * sstep(90, 240, dw)
    wc = wc + (blur(glit, 0.8) * 2.5)[..., None]
    water = sstep(-1.5, 1.5, dw)
    img = comp(img, np.clip(wc, 0, 1), water)
    # waves: the lacy run-up, then two lines of breakers further out
    lace = fbm(H, W, 60, 3, 9510)
    for (off, wd, k) in ((4, 5.5, 0.9), (52, 7, 0.75), (112, 6, 0.55)):
        jitter = (fbm(H, W, 9, 2, 9511 + off) - 0.5) * 18
        band = np.exp(-((dw - off - jitter) / wd) ** 2)
        broken = sstep(0.36, 0.55, lace + 0.15 * (fbm(H, W, 30, 2, 9520 + off) - 0.5))
        foam = band * broken * k
        face = np.exp(-((dw - off - jitter - wd * 1.6) / (wd * 1.5)) ** 2) * 0.18 * k
        img = img + (face * water)[..., None] * np.array([0.6, 0.95, 0.9], F)
        img = comp(img, np.zeros((H, W, 3), F) + C('#FFFFFF'), np.clip(foam, 0, 1))
    # a red-and-white ring floating in the shallows, its shadow on the sandy bottom
    fx, fy = 262, 196
    ring = np.clip(disc(X, Y, fx, fy, 50) - disc(X, Y, fx, fy, 25), 0, 1)
    img = img * (1 - 0.22 * blur(shift(ring, 34, 46), 7))[..., None]
    rr_ = np.hypot(X - fx, Y - fy)
    th_ = np.arctan2(Y - fy, X - fx)
    tq = (rr_ - 37.5) / 12.5
    nz = np.sqrt(np.clip(1 - tq * tq, 0, 1))
    N = np.dstack([np.cos(th_) * tq, np.sin(th_) * tq, nz])
    lit = np.clip((N * SUN).sum(2), 0, 1)
    seg = (np.floor((th_ + np.pi) / (2 * np.pi) * 8).astype(int)) % 2
    rc = np.where(seg[..., None] == 0, np.array(C('#EF5A4C'), F), np.array(C('#FFFFFF'), F))
    sp = np.clip((N * unit3(SUN + np.array([0, 0, 1], F))).sum(2), 0, 1) ** 30
    img = comp(img, np.clip(rc * (0.55 + 0.55 * lit)[..., None] + sp[..., None] * 0.6, 0, 1), ring)
    # a small white sailing dinghy further out
    bx, by = 668, 112
    hull = poly([(bx - 40, by + 6), (bx - 30, by - 10), (bx + 26, by - 9), (bx + 44, by), (bx + 26, by + 9), (bx - 30, by + 10)])
    sailm = poly([(bx - 4, by - 1), (bx + 6, by - 40), (bx + 12, by - 1)])
    img = img * (1 - 0.25 * blur(shift(np.clip(hull + sailm, 0, 1), 26, 34), 5))[..., None]
    img = comp(img, np.zeros((H, W, 3), F) + C('#F7F7F2'), hull)
    img = comp(img, np.zeros((H, W, 3), F) + C('#FFFFFF'), sailm * 0.95)
    img = comp(img, np.zeros((H, W, 3), F) + C('#2E7FA3'), M(lambda d, s: line(d, s, [(bx - 26, by), (bx + 24, by)], 2)) * 0.6)

    # ---- shells left on the wet sand
    sh_ = Pile()
    for (px, py) in ((120, 520), (146, 532), (700, 372), (812, 350), (520, 452)):
        sh_.add(px, py, 8, 6.5, r.random() * np.pi, C('#FBF1E4') * (0.97 + 0.04 * r.random()), 0.45, 0.25, crease=0.25)
    img = shadow(img, sh_.a, 2, 3, 2, 0.3, (0.25, 0.2, 0.12))
    img = comp(img, sh_.rgb, sh_.a)

    # ---- the beach: towels, a ball, flip-flops, a straw hat and three umbrellas
    img = towel(img, X, Y, 424, 1430, 168, 336, np.radians(-10), ['#F4F1EA', '#1F3B5C', '#F4F1EA', '#E9695A'], 21, 9530)
    img = towel(img, X, Y, 642, 1586, 156, 300, np.radians(14), ['#F7D35E', '#FFFFFF'], 26, 9531)
    img = straw_hat(img, X, Y, 424, 1330, 62)
    for (px, py, ang) in ((292, 1236, -1.32), (334, 1244, -1.12)):
        ca, sa = np.cos(ang), np.sin(ang)
        L = 76
        def at(u, v, px=px, py=py, ca=ca, sa=sa):
            return (px + ca * u - sa * v, py + sa * u + ca * v)
        def hw(u):
            return 14.5 * (0.8 + 0.2 * (u / L + 0.5)) * np.sqrt(max(0.0, 1 - (2 * u / L) ** 2)) + 0.01
        us = np.linspace(-L / 2, L / 2, 40)
        sole = poly([at(u, hw(u)) for u in us] + [at(u, -hw(u)) for u in us[::-1]])
        img = shadow(img, sole, 6, 8, 3, 0.25, (0.25, 0.2, 0.12))
        img = comp(img, np.zeros((H, W, 3), F) + C('#EE6B5B'), sole)
        inner = poly([at(u, hw(u) * 0.8) for u in us[2:-2]] + [at(u, -hw(u) * 0.8) for u in us[2:-2][::-1]])
        img = comp(img, np.zeros((H, W, 3), F) + C('#F4A08F'), inner * 0.6)
        strap = M(lambda d, s, at=at, hw=hw: line(d, s, [at(-L * 0.06, hw(-L * 0.06) * 0.95), at(L * 0.27, 0), at(-L * 0.06, -hw(-L * 0.06) * 0.95)], 4.2))
        img = shadow(img, strap, 2, 3, 1.5, 0.3, (0.25, 0.2, 0.12))
        img = comp(img, np.zeros((H, W, 3), F) + C('#FFFFFF'), strap)
    img = ball(img, X, Y, 552, 1252, 34, ['#E9473F', '#FFFFFF', '#F7C531', '#FFFFFF', '#2A8FD6', '#FFFFFF'], 0.4)
    img = umbrella(img, X, Y, 182, 1418, 178, ['#EE6B5B', '#FFF7EC'], 12, 0.13)
    img = umbrella(img, X, Y, 752, 1330, 150, ['#17A3A6', '#FFF7EC'], 10, 0.3)
    img = umbrella(img, X, Y, 862, 1636, 130, ['#F2B53A', '#FFF7EC'], 8, 0.1)
    return finish(img, 0.1, 0.008, 9590)
