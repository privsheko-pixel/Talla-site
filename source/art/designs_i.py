"""Invitation backgrounds, part I: Egyptian Sebou sieve, Saudi balloons over AlUla at dawn, Egyptian Red Sea reef in paper-cut."""
import numpy as np
import cv2
from kit import *  # noqa: F401,F403
from kit import shadow, shift, PAL, H, W, C, F, P, M, rgba, foil, paint, layer, vgrad, glow, star_points, ellipse, line, bez, bez3, leaf_pts, emboss, finish, fbm, blur, grain, comp, gold_render, grid, rng, warp, smooth, hexc, normals, lambert, spec, ramp, norm01, stars_field, linen
from designs_g import Pile, path_frame, resample, LIGHT
from designs_h import sstep, ystops


def polar(cx, cy):
    x, y = grid(H, W)
    dx, dy = x - cx, y - cy
    return x, y, dx, dy, np.hypot(dx, dy), np.arctan2(dy, dx)


# ------------------------------------------------------------------ small flat-lay pieces: roses, baby's breath, wheat, leaves, petals
def draw_rose(img, X, Y, cx, cy, R, col, seed, rot=0.0):
    """Spray rose seen from above: rings of cupped petals, each ring a little darker and casting a soft
    shadow on the one below it, with a tight spiral bud in the middle."""
    r2 = rng(seed)
    base = np.array(C(col), F)
    d = np.hypot(X - cx, Y - cy) / R
    rings = [(9, 0.64, 0.46, 0.34), (7, 0.44, 0.40, 0.30), (5, 0.26, 0.32, 0.24), (3, 0.1, 0.22, 0.17)]
    for i, (n, rad, a_, b_) in enumerate(rings):
        pl = Pile()
        off = r2.random() * 2 * np.pi
        for k in range(n):
            a = rot + off + k * 2 * np.pi / n + r2.normal() * 0.08
            c = base * (1.02 - 0.06 * i + 0.04 * r2.random())
            pl.add(cx + np.cos(a) * R * rad, cy + np.sin(a) * R * rad, R * a_, R * b_, a + np.pi / 2, c, 0.3, 0.06, pw=8)
        img = shadow(img, pl.a, 1, 2, 2.2, 0.28 if i else 0.2)
        tone = 0.8 + 0.28 * np.clip(d, 0, 1) ** 0.7
        img = comp(img, np.clip(pl.rgb * tone[..., None], 0, 1), pl.a)

    def sw(dr, s):
        t = np.linspace(0.4, 3.4 * np.pi, 70)
        q = R * (0.03 + 0.07 * t / np.pi)
        line(dr, s, [(cx + np.cos(rot + a) * v, cy + np.sin(rot + a) * v) for a, v in zip(t, q)], 1.2)
    img = img * (1 - 0.28 * M(sw))[..., None]
    return img


def gyps(pile, stems, cx, cy, n, spread, seed, ang=0.0):
    """Baby's breath: thin branching stems ending in clusters of tiny white florets."""
    r2 = rng(seed)
    for k in range(n):
        a = ang + r2.normal() * 0.7
        L = spread * (0.55 + 0.5 * r2.random())
        tx, ty = cx + np.cos(a) * L, cy + np.sin(a) * L
        mx, my = cx + np.cos(a) * L * 0.5 + r2.normal() * 6, cy + np.sin(a) * L * 0.5 + r2.normal() * 6
        stems.append(bez((cx, cy), (mx, my), (tx, ty), 16))
        for j in range(int(5 + 4 * r2.random())):
            b = a + r2.normal() * 0.9
            l2 = spread * (0.12 + 0.14 * r2.random())
            ex, ey = tx + np.cos(b) * l2, ty + np.sin(b) * l2
            stems.append([(tx, ty), (ex, ey)])
            for _ in range(int(2 + 3 * r2.random())):
                fx, fy = ex + r2.normal() * 3.2, ey + r2.normal() * 3.2
                rr = 2.1 + 0.9 * r2.random()
                c = np.array(C('#FDFBF6'), F) * (0.9 + 0.1 * r2.random())
                pile.add(fx, fy, rr, rr * 0.9, r2.random() * np.pi, c, 0.5, 0.04, pw=10)


def wheat(pile, awns, x0, y0, ang, L, seed, col='#D9B36A'):
    """A wheat ear: grains in two alternating rows along the stalk, with long fine awns."""
    r2 = rng(seed)
    ux, uy = np.cos(ang), np.sin(ang)
    nx, ny = -uy, ux
    n = 11
    for i in range(n):
        t = 0.25 + 0.75 * i / (n - 1)
        for sg in (-1, 1):
            off = sg * (5.2 - 2.4 * i / n)
            px, py = x0 + ux * L * t + nx * off, y0 + uy * L * t + ny * off
            a = ang + sg * 0.38
            c = np.array(C(col), F) * (0.92 + 0.12 * r2.random())
            pile.add(px, py, 7.4 - 2.2 * i / n, 3.8, a, c, 0.8, 0.2, crease=0.25, pw=18)
            ln = 34 + 10 * r2.random()
            awns.append([(px + np.cos(a) * 6, py + np.sin(a) * 6), (px + np.cos(a + sg * 0.12) * ln, py + np.sin(a + sg * 0.12) * ln)])
    awns.append([(x0, y0), (x0 + ux * L * 0.3, y0 + uy * L * 0.3)])


def leaf(pile, ribs, px, py, L, ang, col, r2, wid=0.4):
    """Soft olive/eucalyptus leaf from (px,py) pointing along ang, with a pale midrib."""
    c = np.array(C(col), F) * (0.88 + 0.16 * r2.random())
    mx, my = px + np.cos(ang) * L * 0.55, py + np.sin(ang) * L * 0.55
    pile.add(mx, my, L * 0.58, L * 0.58 * wid, ang, c, 0.2, 0.08, pw=8)
    ribs.append([(px + np.cos(ang) * L * 0.08, py + np.sin(ang) * L * 0.08), (px + np.cos(ang) * L * 0.95, py + np.sin(ang) * L * 0.95)])


def petal(pile, cx, cy, sz, ang, col, rr_):
    c = np.array(C(col), F) * (0.95 + 0.06 * rr_.random())
    pile.add(cx, cy, sz, sz * 0.72, ang, c, 0.12, 0.05, pw=6)


# ------------------------------------------------------------------ Sebou sieve: the ghorbal wrapped in satin, with a lace cloth inside
def bow_geom(bx, by, span=146, drop=200):
    """Satin bow: two loops, a knot and two tails with V-cut ends."""
    g = {}
    g['top'], g['bot'], g['loop'] = {}, {}, {}
    for sg in (-1, 1):
        top = bez3((bx + sg * 16, by - 10), (bx + sg * 46, by - 74), (bx + sg * (span - 20), by - 88), (bx + sg * span, by - 30), 48)
        bot = bez3((bx + sg * span, by - 30), (bx + sg * (span + 10), by + 22), (bx + sg * 76, by + 38), (bx + sg * 16, by + 14), 48)
        g['top'][sg], g['bot'][sg] = top, bot
        g['loop'][sg] = top + bot[1:]
    g['inner'] = {}
    for sg in (-1, 1):
        # the opening at the far end of each loop, where the inner face of the ribbon shows
        a = bez3((bx + sg * (span - 44), by - 52), (bx + sg * (span - 20), by - 66), (bx + sg * (span - 4), by - 48), (bx + sg * (span - 3), by - 26), 24)
        b = bez3((bx + sg * (span - 3), by - 26), (bx + sg * (span - 14), by - 40), (bx + sg * (span - 30), by - 46), (bx + sg * (span - 44), by - 52), 24)
        g['inner'][sg] = a + b[1:]
    g['tails'] = []
    for sg, dx_, dy_ in ((-1, -62, drop), (1, 70, drop + 26)):
        g['tails'].append(bez3((bx + sg * 6, by + 10), (bx + sg * 18, by + 78), (bx + dx_ - sg * 34, by + dy_ * 0.62), (bx + dx_, by + dy_), 48))
    return g


def ribbon_strip(path, wid, notch=14):
    """Mask of a ribbon of width `wid` following `path`, V-cut at the end, plus its frame."""
    p, t, n, s = path_frame(path)
    left = p + n * wid / 2
    right = p - n * wid / 2
    tip = p[-1] - t[-1] * notch
    poly = list(map(tuple, left)) + [tuple(tip)] + list(map(tuple, right[::-1]))
    edges = [list(map(tuple, left)) + [tuple(tip)], list(map(tuple, right)) + [tuple(tip)]]
    return M(lambda d, s_: d.polygon(P(poly, s_), fill=255)), p, t, n, s, edges


def nearest_on(path_p, X, Y, step=1):
    """Index of the nearest path point for every pixel (coarse, via a distance search over the samples)."""
    best = np.full(X.shape, 1e9, F)
    idx = np.zeros(X.shape, np.int32)
    for i in range(0, len(path_p), step):
        dd = (X - path_p[i, 0]) ** 2 + (Y - path_p[i, 1]) ** 2
        m = dd < best
        best = np.where(m, dd, best)
        idx = np.where(m, i, idx)
    return idx


def d_ghorbal():
    cx, cy = 450.0, 800.0
    R0, RW, RC = 370.0, 344.0, 318.0       # rim outer edge, rim inner edge (the mesh starts), cloth edge
    x, y, dx, dy, r, th = polar(cx, cy)
    ux, uy = dx / np.maximum(r, 1e-3), dy / np.maximum(r, 1e-3)
    lit = np.array([-0.62, -0.78], F)       # daylight from the upper left (in-plane)
    face = -(ux * lit[0] + uy * lit[1])     # +1 on the lower-right side of the hoop, -1 on the upper-left
    L3 = (-0.5, -0.62, 0.6)

    # ---- soft sage cotton tablecloth
    img = linen('DCE4D3', 911, 0.05)
    img = glow(img, 150, 120, 950, 'FFFFFF', 0.12)
    img = img * (1 - 0.07 * sstep(500, 1900, y + x * 0.5))[..., None]
    table = img.copy()

    disk = M(lambda d, s: ellipse(d, s, cx, cy, R0, R0, fill=255))
    img = shadow(img, disk, 22, 30, 28, 0.28)
    img = shadow(img, disk, 5, 7, 6, 0.2)

    # ---- the floor of the sieve: the tablecloth seen through a fine brass-wire mesh, shaded by the wall on the upper left
    k = 40.0
    q = np.hypot(dx + lit[0] * k, dy + lit[1] * k)
    cast = sstep(RW - 12, RW + 10, q)
    floor = table * (0.76 * (1 - 0.26 * cast))[..., None]
    pitch = 5.5
    fx, fy = x / pitch, y / pitch
    dvx = np.abs(fx - np.round(fx)) * pitch
    dhy = np.abs(fy - np.round(fy)) * pitch
    wv = np.clip(1.2 - dvx / 0.8, 0, 1)
    wh = np.clip(1.2 - dhy / 0.8, 0, 1)
    ci, ri = np.round(fx), np.round(fy)
    ov = 0.5 + 0.5 * np.cos((fy + ci) * np.pi)
    oh = 0.5 + 0.5 * np.cos((fx + ri) * np.pi)
    wire = np.clip(np.maximum(wv * (0.6 + 0.4 * ov), wh * (0.6 + 0.4 * oh)), 0, 1)
    wcol = np.zeros((H, W, 3), F) + C('E2D3A6')
    wcol = wcol * (0.78 + 0.4 * np.maximum(ov * wv, oh * wh))[..., None] * (1 - 0.3 * cast)[..., None]
    mesh_img = comp(floor, wcol, wire * 0.85)
    inside = sstep(RW + 0.8, RW - 0.8, r)
    img = comp(img, mesh_img, inside)

    # ---- the rim: a rounded top lip and the inside wall of bent beech, grain running round the hoop
    lipw = 8.0
    lip_t = np.clip((r - (R0 - lipw)) / lipw, 0, 1)
    lip = np.sqrt(np.clip(1 - (2 * lip_t - 1) ** 2, 0, 1)) * ((r > R0 - lipw) & (r <= R0))
    hgt = np.where((r > R0 - lipw) & (r <= R0), 1.0 + 0.35 * lip, 0.0)
    dif = lambert(normals(blur(hgt * 30, 0.8), 1.0), L3)
    gn = fbm(H, W, 18, 3, 912)
    ring = 0.5 + 0.5 * np.sin(r * 2.1 + (gn - 0.5) * 9 + np.sin(th * 3) * 1.5)
    wood = np.zeros((H, W, 3), F) + C('DDBE8E')
    wood = wood * (0.86 + 0.12 * ring + 0.1 * (fbm(H, W, 60, 2, 913) - 0.5))[..., None]
    wall_zone = ((r > RW) & (r <= R0 - lipw)).astype(F)
    wsh = 0.56 + 0.42 * np.clip(0.5 + 0.5 * face, 0, 1)
    wsh = wsh * (0.9 + 0.1 * sstep(RW, R0 - lipw, r))
    shade = np.where(wall_zone > 0, wsh, 0.62 + 0.62 * dif)
    rim_col = np.clip(wood * shade[..., None], 0, 1)
    rim_m = sstep(RW - 0.8, RW + 0.8, r) * sstep(R0 + 0.8, R0 - 0.8, r)
    # satin ribbon wound round the hoop, with a gold thread at each edge
    Rm = (RW + R0) / 2
    per = 2 * np.pi * Rm / 26
    ph = ((th * Rm + (r - RW) * 1.9) / per) % 1.0
    fr = 0.56
    band = sstep(0.0, 0.025, ph) * sstep(fr, fr - 0.025, ph)
    acr = np.clip(ph / fr, 0, 1)
    sheen = 0.82 + 0.26 * np.exp(-((acr - 0.32) / 0.14) ** 2) - 0.1 * np.exp(-((acr - 0.86) / 0.1) ** 2)
    rib = np.zeros((H, W, 3), F) + C('F6EEE2')
    rib = rib * (sheen * np.where(wall_zone > 0, 0.7 + 0.32 * np.clip(0.5 + 0.5 * face, 0, 1), 0.86 + 0.26 * dif))[..., None]
    edge_g = sstep(0.0, 0.02, ph) * sstep(0.06, 0.04, ph) + sstep(fr - 0.06, fr - 0.04, ph) * sstep(fr, fr - 0.02, ph)
    rib = comp(rib, C('CFAE68') * (0.85 + 0.35 * dif)[..., None], np.clip(edge_g, 0, 1) * 0.9)
    rim_col = comp(rim_col, np.clip(rib, 0, 1), band)
    rim_col = rim_col * (1 - 0.2 * sstep(fr, fr + 0.03, ph) * sstep(fr + 0.14, fr + 0.04, ph))[..., None]
    img = comp(img, rim_col, rim_m)

    # ---- lace cloth (broderie anglaise) lying in the sieve
    ns = 60
    rc = RC + 6.0 * np.abs(np.cos(th * ns / 2)) ** 0.7
    cloth_m = sstep(rc + 0.8, rc - 0.8, r)
    sag = (r / RC) ** 2
    cshade = 1 + 0.04 * sag * face + 0.02 * (1 - sag)
    folds = fbm(H, W, 7, 3, 914)
    cshade = cshade * (1 - 0.03 * (folds - 0.5) * sstep(200, 318, r))
    ccol = np.zeros((H, W, 3), F) + C('FCFAF5')
    ccol = ccol * (1 - 0.016 * (fbm(H, W, 120, 2, 915) - 0.5))[..., None] * cshade[..., None]
    ccol = ccol * (1 - 0.13 * cast * sstep(230, 318, r))[..., None]
    img = shadow(img, cloth_m, 2, 3, 3, 0.22)
    img = comp(img, np.clip(ccol, 0, 1), cloth_m)
    RE = RC - 13.0      # ring of eyelets just inside the scallops

    def stitches(d, s):
        for k_ in range(ns):
            a = (k_ + 0.5) * 2 * np.pi / ns
            if k_ % 2 == 0:
                ex, ey = cx + np.cos(a) * RE, cy + np.sin(a) * RE
                ellipse(d, s, ex, ey, 2.6, 2.6, outline=255, width=max(1, int(1.5 * s)))
                for j in range(6):
                    b = a + j * np.pi / 3
                    pts = leaf_pts(ex + np.cos(b) * 4, ey + np.sin(b) * 4, ex + np.cos(b) * 10.5, ey + np.sin(b) * 10.5, 2.6, 8)
                    d.line(P(pts + [pts[0]], s), fill=255, width=max(1, int(1.3 * s)))
            else:
                ex, ey = cx + np.cos(a) * (RE + 3), cy + np.sin(a) * (RE + 3)
                pts = leaf_pts(ex - np.cos(a) * 5, ey - np.sin(a) * 5, ex + np.cos(a) * 5, ey + np.sin(a) * 5, 3.0, 10)
                d.line(P(pts + [pts[0]], s), fill=255, width=max(1, int(1.3 * s)))
    stm = M(stitches)
    edge = sstep(rc - 4.0, rc - 1.5, r) * cloth_m
    img = emboss(img, np.clip(stm + edge, 0, 1), 0.38, width=1.0)

    def holes(d, s):
        for k_ in range(ns):
            a = (k_ + 0.5) * 2 * np.pi / ns
            if k_ % 2 == 0:
                ex, ey = cx + np.cos(a) * RE, cy + np.sin(a) * RE
                ellipse(d, s, ex, ey, 1.1, 1.1, fill=255)
                for j in range(6):
                    b = a + j * np.pi / 3
                    d.polygon(P(leaf_pts(ex + np.cos(b) * 4.8, ey + np.sin(b) * 4.8, ex + np.cos(b) * 9.6, ey + np.sin(b) * 9.6, 1.3, 6), s), fill=255)
            else:
                ex, ey = cx + np.cos(a) * (RE + 3), cy + np.sin(a) * (RE + 3)
                d.polygon(P(leaf_pts(ex - np.cos(a) * 4, ey - np.sin(a) * 4, ex + np.cos(a) * 4, ey + np.sin(a) * 4, 1.7, 8), s), fill=255)
    hm = M(holes)
    img = comp(img, mesh_img * 0.96, hm * 0.75)
    # a fine running stitch (white on white) marks the plain middle of the cloth
    run = M(lambda d, s: [d.line(P([(cx + np.cos(a0) * 290, cy + np.sin(a0) * 290), (cx + np.cos(a0 + 0.017) * 290, cy + np.sin(a0 + 0.017) * 290)], s), fill=255, width=max(1, int(1.6 * s))) for a0 in np.arange(0, 2 * np.pi, 2 * np.pi / 200)])
    img = emboss(img, run, 0.22, width=0.9)

    # ---- flower spray tucked on the upper-left of the hoop, and a smaller one on the right
    rr = rng(931)
    lv, ribs = Pile(), []
    fl, stems, awns = Pile(), [], []

    def on_rim(deg, rad=R0 - 10):
        a = np.radians(deg)
        return cx + np.cos(a) * rad, cy + np.sin(a) * rad
    for deg in np.linspace(176, 266, 17):
        px, py = on_rim(deg + rr.normal() * 2, R0 - 8 + rr.normal() * 9)
        a = np.radians(deg) + np.pi / 2 * (1 if rr.random() < 0.5 else -1) + rr.normal() * 0.45
        leaf(lv, ribs, px, py, 30 + 10 * rr.random(), a, '#8FAA93', rr)
    for deg in (0, 12, 26, 36):
        px, py = on_rim(deg + rr.normal() * 2, R0 - 6)
        a = np.radians(deg) + np.pi / 2 * (1 if rr.random() < 0.5 else -1) + rr.normal() * 0.35
        leaf(lv, ribs, px, py, 26 + 8 * rr.random(), a, '#8FAA93', rr)
    for deg, aoff, L in ((172, -0.1, 98), (270, 0.15, 94), (42, 0.1, 82)):
        px, py = on_rim(deg, R0 - 4)
        tang = np.radians(deg) + (np.pi / 2 if deg >= 200 or deg < 90 else -np.pi / 2)
        wheat(fl, awns, px, py, tang + aoff, L, int(deg))
    for deg in (184, 200, 222, 244, 258, 8, 30):
        px, py = on_rim(deg, R0 - 6 + rr.normal() * 6)
        gyps(fl, stems, px, py, 3, 32, int(deg * 3), np.radians(deg) + rr.normal() * 0.4)
    ribm = M(lambda d, s: [line(d, s, pts, 1.1) for pts in ribs])
    img = shadow(img, lv.a, 3, 5, 4, 0.28)
    img = comp(img, lv.rgb, lv.a)
    img = comp(img, np.zeros((H, W, 3), F) + C('C9D8C6'), ribm * lv.a * 0.55)
    stem_m = M(lambda d, s: [line(d, s, pts, 1.15) for pts in stems])
    awn_m = M(lambda d, s: [line(d, s, pts, 0.9) for pts in awns])
    img = shadow(img, np.clip(stem_m + awn_m, 0, 1), 2, 3, 2, 0.2)
    img = paint(img, stem_m, '#A7B59E', 0.9)
    img = paint(img, awn_m, '#C8A866', 0.8)
    img = shadow(img, fl.a, 2, 4, 3, 0.3)
    img = comp(img, fl.rgb, fl.a)
    for deg, Rr, col in ((194, 31, '#EDBFC2'), (214, 25, '#FBF5EC'), (236, 32, '#EDBFC2'), (254, 23, '#C7DAEA'), (18, 25, '#EDBFC2'), (2, 19, '#C7DAEA')):
        px, py = on_rim(deg, R0 - 8)
        img = shadow(img, M(lambda d, s, px=px, py=py, Rr=Rr: ellipse(d, s, px, py, Rr * 1.02, Rr * 1.02, fill=255)), 3, 5, 5, 0.3)
        img = draw_rose(img, x, y, px, py, Rr, col, int(deg * 7), rr.random() * np.pi)

    # ---- satin bow at the bottom of the hoop, edged with gold thread
    bx, by = cx, cy + R0 - 4
    g = bow_geom(bx, by)
    bcol = np.array(C('F1E2CB'), F)
    gold_l = []
    for i, pts in enumerate(g['tails']):
        tm, p_, t_, n_, s_, edges = ribbon_strip(pts, 36, 17)
        idx = nearest_on(p_, x, y, 2)
        tw = 0.5 + 0.5 * np.cos(s_[idx] / 48.0 + i * 1.9)
        acr_t = ((x - p_[idx, 0]) * n_[idx, 0] + (y - p_[idx, 1]) * n_[idx, 1]) / 18.0
        cc = (np.zeros((H, W, 3), F) + bcol) * (0.72 + 0.24 * tw + 0.1 * np.exp(-((acr_t - 0.25 * (tw - 0.5)) / 0.3) ** 2))[..., None]
        img = shadow(img, tm, 6, 9, 7, 0.26)
        img = comp(img, np.clip(cc, 0, 1), tm)
        gold_l += edges
    loops = M(lambda d, s: [d.polygon(P(g['loop'][sg], s), fill=255) for sg in (-1, 1)])
    # across-the-ribbon coordinate inside each loop: 0 on the top edge, 1 on the bottom edge
    yt = np.full(W, np.nan, F)
    yb = np.full(W, np.nan, F)
    for sg in (-1, 1):
        tp, bp = np.array(g['top'][sg]), np.array(g['bot'][sg])
        o1, o2 = np.argsort(tp[:, 0]), np.argsort(bp[:, 0])
        xs_ = np.arange(W, dtype=F)
        sel = (xs_ >= min(tp[:, 0].min(), bp[:, 0].min())) & (xs_ <= max(tp[:, 0].max(), bp[:, 0].max()))
        yt[sel] = np.interp(xs_[sel], tp[o1, 0], tp[o1, 1])
        yb[sel] = np.interp(xs_[sel], bp[o2, 0], bp[o2, 1])
    yt = np.nan_to_num(yt, nan=by)
    yb = np.nan_to_num(yb, nan=by + 1)
    fcr = np.clip((y - yt[None, :]) / np.maximum(yb[None, :] - yt[None, :], 1), 0, 1)
    ax = np.abs(x - bx)
    gl = np.clip(ax / 146.0, 0, 1)
    satin = 0.8 + 0.3 * np.exp(-((fcr - 0.27) / 0.1) ** 2) + 0.08 * np.exp(-((fcr - 0.62) / 0.09) ** 2)
    satin = satin - 0.2 * sstep(0.8, 1.0, fcr) - 0.12 * sstep(0.1, 0.0, fcr)
    satin = satin + (0.07 * np.cos(fcr * 26) - 0.1) * sstep(0.3, 0.1, gl)      # gathered pleats by the knot
    lcol = (np.zeros((H, W, 3), F) + bcol) * satin[..., None]
    img = shadow(img, loops, 6, 9, 8, 0.28)
    img = comp(img, np.clip(lcol, 0, 1), loops)
    inner = M(lambda d, s: [d.polygon(P(g['inner'][sg], s), fill=255) for sg in (-1, 1)])
    icol = (np.zeros((H, W, 3), F) + bcol) * (0.6 + 0.18 * sstep(by - 62, by - 24, y))[..., None]
    img = shadow(img, inner, 0, 2, 2, 0.25)
    img = comp(img, np.clip(icol, 0, 1), inner * 0.92)
    for sg in (-1, 1):
        gold_l.append(g['inner'][sg][:25])
    for sg in (-1, 1):
        gold_l += [g['top'][sg], g['bot'][sg]]
    knot = M(lambda d, s: d.rounded_rectangle(P([(bx - 20, by - 29), (bx + 20, by + 26)], s), radius=12 * s, fill=255))
    kd = lambert(normals(blur(knot, 6) * 40, 1.0), L3)
    kcol = (np.zeros((H, W, 3), F) + bcol) * (0.6 + 0.46 * kd)[..., None] * (1 - 0.08 * (0.5 + 0.5 * np.cos((x - bx) * 0.3)))[..., None]
    img = shadow(img, knot, 3, 4, 4, 0.32)
    img = comp(img, np.clip(kcol, 0, 1), knot)
    gm = M(lambda d, s: [line(d, s, pts, 1.6) for pts in gold_l]) * np.clip(loops + 1, 0, 1)
    img = comp(img, np.zeros((H, W, 3), F) + C('C9A75E'), gm * 0.75 * (1 - knot))
    img = comp(img, np.zeros((H, W, 3), F) + C('C9A75E'), M(lambda d, s: d.rounded_rectangle(P([(bx - 20, by - 29), (bx + 20, by + 26)], s), radius=12 * s, outline=255, width=max(1, int(1.4 * s)))) * 0.7)

    # ---- sugared almonds, silver dragees and sprigs of baby's breath on the cloth
    pp, st2 = Pile(), []
    rr2 = rng(941)
    alm = Pile()
    pastel = ['#FFFFFF', '#F8CFD7', '#CFE3F3', '#FFFFFF', '#F8CFD7', '#E3F0E2']
    for (px, py, n_, sp) in ((724, 236, 7, 46), (118, 300, 3, 30), (196, 1396, 6, 44), (770, 1430, 3, 30)):
        for _ in range(n_):
            qx_, qy_ = px + rr2.normal() * sp, py + rr2.normal() * sp * 0.7
            if np.hypot(qx_ - cx, qy_ - cy) < R0 + 30 or not (30 < qx_ < 870):
                continue
            alm.add(qx_, qy_, 17, 11.5, rr2.random() * np.pi, np.array(C(pastel[rr2.integers(len(pastel))]), F) * (0.98 + 0.04 * rr2.random()), 0.8, 0.45, pw=18)
        for _ in range(n_ // 2 + 1):
            qx_, qy_ = px + rr2.normal() * sp * 1.1, py + rr2.normal() * sp * 0.8
            if np.hypot(qx_ - cx, qy_ - cy) < R0 + 30 or not (30 < qx_ < 870):
                continue
            alm.add(qx_, qy_, 5.2, 5.2, 0, C('#D9D9DC'), 1.0, 0.95, pw=40)
    gyps(pp, st2, 646, 290, 4, 46, 951, -0.3)
    gyps(pp, st2, 262, 1436, 4, 42, 952, 2.6)
    sm2 = M(lambda d, s: [line(d, s, pts, 1.15) for pts in st2])
    img = paint(img, sm2, '#A7B59E', 0.85)
    img = shadow(img, pp.a, 3, 5, 4, 0.26)
    img = comp(img, pp.rgb, pp.a)
    img = shadow(img, alm.a, 4, 6, 4, 0.32)
    img = comp(img, alm.rgb, alm.a)
    return finish(img, 0.12, 0.01, 9)


# ------------------------------------------------------------------ AlUla at dawn: hot-air balloons over the sandstone and the oasis
def env_profile(t):
    """Half-width of a hot-air balloon envelope (fraction of the widest), t = 0 at the crown, 1 at the throat."""
    t = np.clip(t, 0, 1)
    a = 0.4
    top = np.sin(np.pi / 2 * np.clip(t / a, 0, 1)) ** 0.6
    bot = 1 - 0.8 * np.clip((t - a) / (1 - a), 0, 1) ** 1.75
    return np.where(t < a, top, bot)


def balloon(img, cx, top, Hh, Wm, pal, seed, sky_at, haze=0.0, flame=False, band=None, tilt=0.0, light=(-0.86, -0.18, 0.48)):
    """One hot-air balloon: gored envelope lit by the low sun on the left, skirt, ropes, wicker basket."""
    r2 = rng(seed)
    pad = 8
    skirt_h, rope_h, bask_h, bask_w = Hh * 0.07, Hh * 0.13, Wm * 0.13, Wm * 0.15
    total = Hh + skirt_h + rope_h + bask_h + pad
    x0, x1 = int(max(0, cx - Wm / 2 - pad)), int(min(W, cx + Wm / 2 + pad))
    y0, y1 = int(max(0, top - pad)), int(min(H, top + total))
    if x1 <= x0 or y1 <= y0:
        return img
    ss = 2
    yy, xx = np.mgrid[0:(y1 - y0) * ss, 0:(x1 - x0) * ss].astype(F)
    X = (xx + 0.5) / ss + x0
    Y = (yy + 0.5) / ss + y0
    X = X - tilt * (Y - top)                      # a slight lean
    t = (Y - top) / Hh
    f = env_profile(t)
    hw = Wm / 2 * f
    u = np.clip((X - cx) / np.maximum(hw, 1e-3), -1, 1)
    env_a = np.clip((hw - np.abs(X - cx)) * 1.3, 0, 1) * (t >= 0) * (t <= 1) * np.clip(t * Hh * 1.5, 0, 1)
    # surface normal of the solid of revolution
    dt = 1e-3
    slope = (Wm / 2) * (env_profile(t + dt) - env_profile(t - dt)) / (2 * dt) / Hh
    nz = np.sqrt(np.clip(1 - u * u, 0, 1))
    n = np.dstack([u, -slope * nz, nz])
    n = n / np.linalg.norm(n, axis=2, keepdims=True)
    L = np.array(light, F) / np.linalg.norm(light)
    dif = np.clip((n * L).sum(2), 0, 1)
    amb = 0.36 + 0.14 * np.clip(-n[..., 1], 0, 1)
    # gores
    N = 8
    phi = np.arcsin(u)
    gp = (phi + np.pi / 2) / (np.pi / N) + 0.5 * (seed % 2)
    gi = np.floor(gp).astype(np.int32)
    fr = gp - gi
    cols = np.array([C(c) for c in pal], F)
    base = cols[gi % len(cols)]
    if band is not None:
        b0, b1, bcols = band
        inb = (t > b0) & (t < b1)
        v = (t - b0) / (b1 - b0)
        tri = v < np.abs(((fr * 2) % 1.0) - 0.5) * 2
        bc = np.where(tri[..., None], C(bcols[0]), C(bcols[1]))
        base = np.where(inb[..., None], bc, base)
        edge = (np.abs(t - b0) < 0.006) | (np.abs(t - b1) < 0.006)
        base = np.where(edge[..., None], C('F3D58A'), base)
    bulge = np.sin(np.clip(fr, 0, 1) * np.pi)
    seam = np.exp(-(np.minimum(fr, 1 - fr) / 0.05) ** 2)
    sh = (amb + 0.85 * dif) * (0.9 + 0.12 * bulge) * (1 - 0.22 * seam)
    col = base * sh[..., None]
    # warm rim of sunlight on the left edge, cool sky light on the shaded side
    col = col + (np.clip(-u, 0, 1) ** 6 * 0.25)[..., None] * C('FFD9A8')
    col = col + (np.clip(u, 0, 1) ** 3 * 0.08)[..., None] * C('8C8CC8')
    if flame:
        fl = np.exp(-((t - 1.0) / 0.22) ** 2) * (1 - np.abs(u) * 0.5)
        col = col + (fl * 0.28)[..., None] * C('FFB060')
    # skirt below the throat, ropes and basket
    ty = top + Hh
    sk_hw0, sk_hw1 = Wm / 2 * 0.2, Wm / 2 * 0.15
    st = np.clip((Y - ty) / skirt_h, 0, 1)
    shw = sk_hw0 + (sk_hw1 - sk_hw0) * st
    sk_a = np.clip((shw - np.abs(X - cx)) * 1.3, 0, 1) * (Y >= ty - 1) * (Y <= ty + skirt_h)
    sk_col = cols[0][None, None, :] * (0.45 + 0.45 * np.clip(-(X - cx) / max(sk_hw0, 1), 0, 1))[..., None] * 0.8
    by0 = ty + skirt_h + rope_h
    rope_a = np.zeros_like(X)
    for side in (-1, 1):
        for k in (0.45, 1.0):
            ax_, ay_ = cx + side * sk_hw1 * k, ty + skirt_h
            bx_, by_ = cx + side * bask_w / 2 * (0.95 if k == 1.0 else 0.4), by0
            vx, vy = bx_ - ax_, by_ - ay_
            L2 = vx * vx + vy * vy
            tt = np.clip(((X - ax_) * vx + (Y - ay_) * vy) / L2, 0, 1)
            dd = np.hypot(X - (ax_ + vx * tt), Y - (ay_ + vy * tt))
            rope_a = np.maximum(rope_a, np.clip(0.9 - dd / max(0.6, Wm / 260), 0, 1))
    bk_a = np.clip((bask_w / 2 - np.abs(X - cx)) * 1.3, 0, 1) * np.clip((Y - by0) * 1.3, 0, 1) * np.clip((by0 + bask_h - Y) * 1.3, 0, 1)
    weave = 0.82 + 0.18 * (0.5 + 0.5 * np.sin((X - cx) * 2.2 / max(1, Wm / 120)) * np.sin((Y - by0) * 2.2 / max(1, Wm / 120)))
    bk_col = np.zeros(X.shape + (3,), F) + C('9A6A3C')
    bk_col = bk_col * (weave * (0.62 + 0.5 * np.clip(-(X - cx) / (bask_w / 2), 0, 1)))[..., None]
    rim_b = (Y - by0 < max(1.2, bask_h * 0.16))
    bk_col = np.where(rim_b[..., None], bk_col * 0.75, bk_col)
    # assemble back-to-front: ropes, basket, skirt, envelope
    rgb = np.zeros(X.shape + (3,), F)
    a = np.zeros(X.shape, F)
    for c_, a_ in ((np.zeros(X.shape + (3,), F) + C('5A4436'), rope_a), (bk_col, bk_a), (sk_col, sk_a), (col, env_a)):
        rgb = rgb * (1 - a_[..., None]) + c_ * a_[..., None]
        a = a + a_ * (1 - a)
    rgb = cv2.resize(rgb, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA)
    a = cv2.resize(a, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA)
    if haze > 0:
        rgb = rgb * (1 - haze) + sky_at[y0:y1, x0:x1] * haze
    if flame:
        pass
    sl = (slice(y0, y1), slice(x0, x1))
    img[sl] = img[sl] * (1 - a[..., None]) + np.clip(rgb, 0, 1) * a[..., None]
    if flame:
        img = glow(img, cx, ty + skirt_h * 0.6, Wm * 0.09, 'FFC070', 0.55)
        img = glow(img, cx, ty + skirt_h * 0.6, Wm * 0.03, 'FFF2C8', 0.8)
    return img


def streaks(seed, nx, ny, H_=H, W_=W):
    """Anisotropic noise: changes quickly across x and slowly down y (vertical flutes in sandstone)."""
    r2 = rng(seed)
    g = r2.random((ny, nx)).astype(F)
    return cv2.resize(g, (W_, H_), interpolation=cv2.INTER_CUBIC)


def dome_line(bumps, ybase, seed, wob=2.5):
    """Skyline of eroded sandstone: rounded domes and steep-sided towers (p small = steeper sides).
    Also returns, for every column, where it sits across the dome that forms the skyline there (-1 left .. 1 right)
    and that dome's height, so the mass can be shaded as rounded forms."""
    xs = np.arange(W, dtype=F)
    top = np.full(W, ybase, F)
    au = np.zeros(W, F)
    ah = np.ones(W, F)
    for c, w, a, p in bumps:
        u = (xs - c) / w
        tp = ybase - a * np.clip(1 - u * u, 0, 1) ** p
        b = tp < top
        top, au, ah = np.where(b, tp, top), np.where(b, u, au), np.where(b, a, ah)
    n = fbm(8, W, 40, 3, seed)[4] - 0.5
    return top + n * wob * 2, au, ah


def sandstone(img, line_, seed, lit, mid, dark, X, Y, light=(-0.85, -0.2, 0.5), haze=0.0, sky=None, hole=None, base_dark=(1080, 1330), cracks=24):
    """Eroded sandstone mass under a skyline: each dome lit on its left by the low sun and in shade on its right,
    tops catching the sky, fine erosion relief, a few vertical cracks and dark streaks of desert varnish."""
    top, au, ah = line_
    m = sstep(top[None, :] - 0.8, top[None, :] + 0.8, Y)
    if hole is not None:
        m = m * (1 - hole)
    U = np.clip(au[None, :], -1, 1)
    v = np.clip((Y - top[None, :]) / (ah[None, :] * 0.9 + 1), 0, 1)
    nx = U * (0.5 + 0.5 * v)
    ny = -0.9 * (1 - v) ** 2
    nz = np.sqrt(np.clip(1 - nx * nx, 0.05, 1))
    n = np.dstack([nx, ny, nz])
    det = blur(fbm(H, W, 34, 4, seed) * 5 + streaks(seed, 70, 4) * 2.2, 1.4)
    dn = normals(det, 1.0)
    n = n + 0.45 * (dn - np.array([0, 0, 1], F))
    n = n / np.linalg.norm(n, axis=2, keepdims=True)
    dif = lambert(n, light)
    col = ramp(np.clip(dif * 1.1, 0, 1), [(0, hexc(dark)), (0.38, hexc(mid)), (0.78, hexc(lit)), (1, hexc('FFD6A6'))])
    bed = 0.5 + 0.5 * np.sin(Y * 0.19 + (fbm(H, W, 12, 3, seed + 3) - 0.5) * 10)
    col = col * (0.96 + 0.05 * bed)[..., None]
    col = col * (1 - 0.2 * sstep(base_dark[0], base_dark[1], Y))[..., None]
    r2 = rng(seed + 9)

    def crk(d, s):
        for _ in range(cracks):
            cx_ = r2.uniform(0, W)
            ci = int(np.clip(cx_, 0, W - 1))
            y0_ = top[ci] + r2.uniform(4, 30)
            L = r2.uniform(40, 160)
            pts = [(cx_ + np.sin(q * 0.08 + cx_) * 2.5, y0_ + q) for q in np.linspace(0, L, 14)]
            line(d, s, pts, r2.uniform(1.0, 2.2))
    cm = M(crk)
    col = col * (1 - 0.28 * cm)[..., None]
    varn = np.clip((streaks(seed + 7, 90, 3) - 0.62) * 3, 0, 1) * sstep(0, 60, Y - top[None, :])
    col = col * (1 - 0.14 * varn)[..., None]
    col = col * (1 + 0.04 * (fbm(H, W, 80, 2, seed + 4) - 0.5) + grain(H, W, 0.02, seed + 5))[..., None]
    rimm = np.clip(m - shift(m, 0, 3), 0, 1) * (U < 0.2)
    col = col + blur(rimm, 1.0)[..., None] * C('FFD8AE') * 0.3
    if haze > 0 and sky is not None:
        col = col * (1 - haze) + sky * haze
    return comp(img, np.clip(col, 0, 1), m), m


def palm(d, s, x0, y0, h, lean, sc=1.0, seed=1):
    """Date palm silhouette: a slim, slightly curved trunk and a crown of arching, feathery fronds."""
    r2 = rng(seed)
    tx, ty = x0 + lean, y0 - h
    trunk = bez((x0, y0), (x0 + lean * 0.15, y0 - h * 0.55), (tx, ty), 20)
    p, t_, n_, _ = path_frame(trunk)
    wd = [3.2 * sc * (1 - 0.3 * i / len(p)) + 0.6 for i in range(len(p))]
    d.polygon(P([tuple(p[i] + n_[i] * wd[i]) for i in range(len(p))] + [tuple(p[i] - n_[i] * wd[i]) for i in range(len(p))][::-1], s), fill=255)
    angs = list(np.radians(np.linspace(-150, -30, 7))) + [np.radians(-178), np.radians(-2), np.radians(-200), np.radians(20)]
    for a in angs:
        a = a + r2.normal() * 0.1
        L = (34 + 12 * r2.random()) * sc * (0.8 if abs(np.degrees(a) + 90) > 80 else 1.0)
        dx_, dy_ = np.cos(a), np.sin(a)
        droop = 0.55 + 0.5 * (1 - abs(dy_))
        pts = [(tx + dx_ * L * q, ty + dy_ * L * q + droop * L * q * q) for q in np.linspace(0, 1, 16)]
        pp, tt, nn_, _ = path_frame(pts)
        d.line(P(pts, s), fill=255, width=max(1, int(2.0 * sc * s)), joint='curve')
        for i in range(2, len(pp)):
            ll = (7.5 - 4.5 * i / len(pp)) * sc
            for sg in (-1, 1):
                q = pp[i] + nn_[i] * sg * ll + tt[i] * ll * 0.6 + np.array([0, ll * 0.35])
                d.line(P([tuple(pp[i]), tuple(q)], s), fill=255, width=max(1, int(1.3 * sc * s)))


def d_ula():
    x, y = grid(H, W)
    sky = ystops([(0, '2F3A68'), (220, '4C5689'), (430, '8F8FB9'), (640, 'C9BBD2'), (860, 'EBCFD0'), (1040, 'F6D2BE'), (1160, 'F8C7A2'), (1250, 'F6B585')])
    # the sun just below the horizon on the left
    sky = glow(sky, 150, 1215, 520, 'FFC98E', 0.26)
    sky = glow(sky, 150, 1215, 180, 'FFE4B8', 0.4)
    # thin high clouds catching the first light, kept faint
    cl = np.clip((fbm(H, W, 4, 5, 701) - 0.5) * 2.6, 0, 1)
    cl = cl * np.clip(0.55 + 0.45 * np.sin(y * 0.022 + (fbm(H, W, 3, 3, 702) - 0.5) * 6), 0, 1)
    cl = blur(cl, 2) * sstep(140, 330, y) * sstep(1180, 960, y)
    cl_col = ystops([(0, 'B7A7C9'), (500, 'E9C7CF'), (1100, 'FFDCC4')])
    sky = comp(sky, cl_col, np.clip(cl * 0.33 * (1 - 0.55 * sstep(430, 640, y) * sstep(1000, 820, y)), 0, 1))
    st = stars_field(260, 703, 0, 260, 0.6) * sstep(280, 40, y)
    sky = sky + st[..., None] * C('FFF4E0') * 0.5
    img = sky.copy()

    # ---- far balloons first (hazy), then the near ones
    balloons = [
        # cx, top, height, width, palette, seed, haze, band, tilt
        (108, 86, 60, 46, ['E2574C', 'F4C95D'], 11, 0.38, None, 0.02),
        (418, 34, 92, 70, ['6A4C9C', 'F2A65A', 'F7EBD9'], 12, 0.26, None, -0.02),
        (340, 1020, 52, 40, ['D9493B', 'F7E6C4'], 13, 0.42, None, 0.0),
        (560, 1072, 38, 30, ['2E8B8B', 'F4C95D'], 14, 0.5, None, 0.0),
        (800, 968, 50, 38, ['F4C95D', 'C2453A', 'F7EBD9'], 15, 0.44, None, 0.03),
        (452, 1110, 30, 23, ['5C7CC4', 'F7EBD9'], 16, 0.52, None, 0.0),
        (210, 200, 148, 116, ['2F6DB5', 'F7F1E3', 'F2B635'], 17, 0.1, None, -0.03),
        (682, 64, 250, 198, ['C84B32', 'F6E7C8'], 18, 0.0, (0.5, 0.58, ['1F7A5A', 'F3D58A']), 0.02),
    ]
    for (bx, bt, bh, bw, pal, sd, hz, band, tl) in balloons:
        img = balloon(img, bx, bt, bh, bw, pal, sd, sky, haze=hz, flame=(sd in (17, 18)), band=band, tilt=tl)

    # ---- far mesas on the horizon, hazy rose
    ftop, _, _ = dome_line([(60, 150, 34, 0.25), (250, 120, 22, 0.3), (520, 170, 44, 0.2), (700, 110, 26, 0.3), (860, 140, 36, 0.25)], 1176, 711, 1.2)
    fm = sstep(ftop[None, :] - 0.8, ftop[None, :] + 0.8, y)
    fcol = ystops([(1120, 'DDA79C'), (1200, 'C99090')]) * (0.97 + 0.05 * streaks(712, 220, 5))[..., None]
    img = comp(img, fcol, fm)
    # ---- a rock with a natural arch in the middle distance
    arch = dome_line([(452, 66, 100, 0.3), (402, 36, 58, 0.45), (504, 38, 68, 0.45)], 1262, 713, 1.2)
    hole = M(lambda d, s: (ellipse(d, s, 452, 1238, 25, 44, fill=255)))
    img, _ = sandstone(img, arch, 731, 'F0A878', 'C27C6A', '8A5868', x, y, haze=0.3, sky=sky, hole=hole, base_dark=(1180, 1270), cracks=4)
    # ---- the big outcrops on either side: broad domes and steep towers
    left = dome_line([(40, 150, 262, 0.17), (186, 86, 212, 0.26), (282, 66, 142, 0.34), (348, 44, 72, 0.5)], 1300, 721, 1.6)
    right = dome_line([(590, 46, 88, 0.45), (664, 78, 176, 0.28), (778, 108, 250, 0.19), (884, 96, 222, 0.24)], 1300, 722, 1.6)
    img = shadow(img, sstep(right[0][None, :] - 0.8, right[0][None, :] + 0.8, y), 6, 2, 10, 0.16, color=C('6A3E4E'))
    img, _ = sandstone(img, right, 741, 'F6A56E', 'BF6E60', '6A3C52', x, y)
    img, _ = sandstone(img, left, 751, 'F8AE76', 'C47460', '6E3E56', x, y)

    # ---- the oasis: palm groves in front of the rocks, then the sand
    def grove(d, s):
        rr = rng(761)
        spots = [(-6, 120), (40, 92), (84, 134), (126, 104), (176, 146), (222, 96), (268, 122), (318, 88), (370, 70), (420, 58), (468, 64), (512, 74), (560, 96), (606, 140), (652, 108), (700, 150), (748, 112), (796, 138), (842, 98), (892, 126)]
        for px, h in spots:
            palm(d, s, px + rr.normal() * 5, 1338 + rr.normal() * 3, h, rr.normal() * 10, 0.85 + h / 260, abs(int(px * 7 + 3)))
        # low undergrowth along the base of the grove
        for k in range(46):
            bx_ = -10 + k * 20 + rr.normal() * 4
            ellipse(d, s, bx_, 1338 + rr.normal() * 2, 18 + 8 * rr.random(), 9 + 5 * rr.random(), fill=255)
    gm = M(grove, 2)
    gcol = ystops([(1180, '553646'), (1345, '3A2534')])
    gcol = gcol + blur(np.clip(gm - shift(gm, 2, 0), 0, 1), 0.8)[..., None] * C('F2A877') * 0.5
    img = comp(img, gcol, gm)
    from designs_h import crest as _crest, dune as _dune
    yc1 = _crest(1342, [(150, 300, 26, 0.3), (600, 340, 20, -0.2), (920, 300, 30, 0.2)], 771, 2)
    img, _ = _dune(img, yc1, [(0, 'E9A983'), (0.4, 'C98472'), (1, 'A0605E')], 150, 772, face=0.16, rim='FFD2A8', rimk=0.5, tex=0.04)
    yc2 = _crest(1452, [(-40, 380, 46, 0.35), (520, 420, 30, -0.2), (1000, 300, 52, 0.1)], 773, 2)
    img, gm2 = _dune(img, yc2, [(0, 'F2B88C'), (0.35, 'DA9476'), (1, 'A86862')], 170, 774, face=0.28, rim='FFE2C0', rimk=0.6, tex=0.04)
    ph = (np.clip(y - 1450, 0, None) ** 0.8) * 0.6 + (fbm(H, W, 6, 3, 775) - 0.5) * 22 + x * 0.03
    img = img * (1 - 0.07 * (0.5 + 0.5 * np.sin(ph)) * gm2 * sstep(1460, 1530, y))[..., None]
    # a small caravan walking along the near dune crest, its long shadows stretching away from the sun
    def camel(d, s, cx_, cy_, k, step):
        # dromedary walking left: long legs, one hump, an S-curved neck held forward
        Q = lambda px, py: (cx_ + px * k, cy_ + py * k)
        ellipse(d, s, cx_, cy_ - 31 * k, 15 * k, 7 * k, fill=255)
        ellipse(d, s, cx_ + 1 * k, cy_ - 38 * k, 8.5 * k, 7.5 * k, fill=255)
        neck = bez3(Q(-10, -34), Q(-19, -31), Q(-24, -36), Q(-25, -45), 14)
        pp, tt, nn_, _ = path_frame(neck)
        wd = [k * (4.2 - 2.0 * i / len(pp)) for i in range(len(pp))]
        d.polygon(P([tuple(pp[i] + nn_[i] * wd[i]) for i in range(len(pp))] + [tuple(pp[i] - nn_[i] * wd[i]) for i in range(len(pp))][::-1], s), fill=255)
        ellipse(d, s, cx_ - 28.5 * k, cy_ - 45.5 * k, 5.2 * k, 2.7 * k, fill=255)
        for lx, sw in ((-10, step), (-6, -step), (8, -step), (11.5, step)):
            line(d, s, [Q(lx, -27), Q(lx + sw, -13), Q(lx + sw * 0.4, 0)], 2.0 * k)
        line(d, s, [Q(14, -33), Q(16.5, -25)], 1.3 * k)
    cam = [(604, 1.0, 2.6, True), (654, 0.94, -2.6, False), (704, 0.97, 2.2, False)]
    def caravan(d, s):
        for cx_, k, stp, rider in cam:
            cy_ = float(yc2[int(cx_)]) + 1
            camel(d, s, cx_, cy_, k, stp)
            if rider:
                ellipse(d, s, cx_ + 1 * k, cy_ - 51 * k, 4.4 * k, 7 * k, fill=255)
                ellipse(d, s, cx_ + 1 * k, cy_ - 60 * k, 3.3 * k, 3.4 * k, fill=255)
        for (ax, ay), (bx_, by_) in (((627, yc2[627] - 31), (634, yc2[634] - 46)), ((675, yc2[675] - 31), (682, yc2[682] - 46))):
            line(d, s, [(ax, ay), ((ax + bx_) / 2 + 2, (ay + by_) / 2 + 6), (bx_, by_)], 0.9)
    cvm = M(caravan)
    shad = np.zeros((H, W), F)
    for cx_, k, _, _ in cam:
        cy_ = float(yc2[int(cx_)])
        shad = np.maximum(shad, np.exp(-(((y - cy_ - 3) / 3.2) ** 2)) * sstep(cx_ - 6, cx_ + 10, x) * sstep(cx_ + 150, cx_ + 30, x))
    img = img * (1 - 0.22 * shad)[..., None]
    ccol = np.zeros((H, W, 3), F) + C('4A2E3E')
    ccol = ccol + blur(np.clip(cvm - shift(cvm, 1, 0), 0, 1), 0.5)[..., None] * C('FFB884') * 0.35
    img = comp(img, ccol, cvm)
    return finish(img, 0.1, 0.01, 776)


# ------------------------------------------------------------------ Red Sea reef in layered paper-cut
def paper(img, mask, col, seed, sh=(4, 9, 9, 0.26), shc='0D4A62', grad=0.1, rim=0.14, tex=0.035):
    """Composite one cut-paper layer: soft shadow on the layer behind, fibre texture, lighter towards its top edge."""
    if sh:
        img = shadow(img, mask, sh[0], sh[1], sh[2], sh[3], color=C(shc))
    x, y = grid(H, W)
    c = np.zeros((H, W, 3), F) + (C(col) if isinstance(col, str) else col)
    fib = 1 + tex * (fbm(H, W, 90, 2, seed) - 0.5) + 0.6 * tex * (fbm(H, W, 14, 3, seed + 1) - 0.5)
    c = c * fib[..., None]
    if grad:
        top_d = blur(mask, 18)
        c = c * (1 - grad * (1 - top_d))[..., None] if False else c
        inner = np.clip(mask - shift(mask, 0, 10), 0, 1)
        c = c * (1 + grad * blur(inner, 8))[..., None]
    if rim:
        e = np.clip(mask - shift(mask, 0, 2), 0, 1)
        c = c + blur(e, 0.8)[..., None] * rim
    return comp(img, np.clip(c, 0, 1), mask)


def coral_branch(d, s, x0, y0, ang, L, wid, depth, r2, tips):
    """Branching (staghorn) coral: thick rounded limbs forking upward."""
    x1, y1 = x0 + np.cos(ang) * L, y0 + np.sin(ang) * L
    mx, my = (x0 + x1) / 2 + r2.normal() * L * 0.08, (y0 + y1) / 2 + r2.normal() * L * 0.08
    pts = bez((x0, y0), (mx, my), (x1, y1), 12)
    p, t_, n_, _ = path_frame(pts)
    w0, w1 = wid, wid * 0.72
    ws = [w0 + (w1 - w0) * i / (len(p) - 1) for i in range(len(p))]
    d.polygon(P([tuple(p[i] + n_[i] * ws[i] / 2) for i in range(len(p))] + [tuple(p[i] - n_[i] * ws[i] / 2) for i in range(len(p))][::-1], s), fill=255)
    ellipse(d, s, x1, y1, w1 / 2, w1 / 2, fill=255)
    ellipse(d, s, x0, y0, w0 / 2, w0 / 2, fill=255)
    if depth <= 0:
        tips.append((x1, y1, w1))
        return
    nb = 2 if r2.random() < 0.7 else 3
    for k in range(nb):
        a2 = ang + (k - (nb - 1) / 2) * (0.62 + 0.2 * r2.random()) + r2.normal() * 0.12
        a2 = a2 * 0.8 + (-np.pi / 2) * 0.2
        coral_branch(d, s, x1, y1, a2, L * (0.7 + 0.12 * r2.random()), w1 * 0.86, depth - 1, r2, tips)


def fan_coral(cx, base_y, rx, ry, seed):
    """Sea fan: a lacy fan of paper with a lattice of small cut-out holes and a short stem."""
    r2 = rng(seed)

    def fn(d, s):
        pts = [(cx + np.cos(a) * rx, base_y - ry * 0.15 + np.sin(a) * ry) for a in np.linspace(np.pi * 1.02, np.pi * 1.98, 40)]
        d.polygon(P([(cx - 8, base_y)] + pts + [(cx + 8, base_y)], s), fill=255)
        line(d, s, [(cx, base_y + 18), (cx, base_y - 10)], 9)
        for i in range(9):
            for j in range(14):
                a = np.pi * 1.06 + (np.pi * 0.88) * (j + 0.5 * (i % 2)) / 14
                rr_ = (0.2 + 0.085 * i) * 1.0
                hx, hy = cx + np.cos(a) * rx * rr_, base_y - ry * 0.15 + np.sin(a) * ry * rr_
                if rr_ < 0.93:
                    ellipse(d, s, hx + r2.normal() * 1.5, hy + r2.normal() * 1.5, 3.2 + 1.6 * rr_, 2.4 + 1.2 * rr_, fill=0)
    return M(fn)


def kelp(x0, y0, h, amp, ph, wid, seed, blades=True):
    r2 = rng(seed)

    def fn(d, s):
        ys = np.linspace(y0, y0 - h, 50)
        xs_ = x0 + amp * np.sin((y0 - ys) * 0.012 + ph) * (0.4 + 0.6 * (y0 - ys) / h)
        pts = list(zip(xs_, ys))
        p, t_, n_, _ = path_frame(pts)
        ws = [wid * (1 - 0.75 * i / len(p)) + 1 for i in range(len(p))]
        d.polygon(P([tuple(p[i] + n_[i] * ws[i] / 2) for i in range(len(p))] + [tuple(p[i] - n_[i] * ws[i] / 2) for i in range(len(p))][::-1], s), fill=255)
        if blades:
            for i in range(6, len(p) - 2, 5):
                sg = 1 if (i // 5) % 2 else -1
                bl = wid * (2.4 - 1.4 * i / len(p))
                tip = p[i] + n_[i] * sg * bl * 2.2 - t_[i] * bl * 1.2
                d.polygon(P(leaf_pts(p[i][0], p[i][1], tip[0], tip[1], bl * 0.45, 10), s), fill=255)
    return M(fn)


def fish(d_body, s, cx, cy, L, ang=0.0, kind='anthias', flip=False):
    """Fish outline points for a body+tail mask, facing +x (or -x if flip)."""
    sg = -1 if flip else 1
    ca, sa = np.cos(ang), np.sin(ang)
    def T(px, py):
        px = px * sg
        return (cx + px * ca - py * sa, cy + px * sa + py * ca)
    if kind == 'butterfly':
        body = [T(L * 0.5 * np.cos(a), L * 0.42 * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 40)]
        tail = [T(-L * 0.42, 0), T(-L * 0.66, -L * 0.2), T(-L * 0.6, 0), T(-L * 0.66, L * 0.2)]
        snout = [T(L * 0.45, -L * 0.06), T(L * 0.62, -L * 0.02), T(L * 0.62, L * 0.03), T(L * 0.45, L * 0.08)]
        d_body.polygon(P(body, s), fill=255)
        d_body.polygon(P(snout, s), fill=255)
    else:
        top = [T(L * 0.5 - L * q, -L * 0.17 * np.sin(np.pi * min(1, q / 0.95)) ** 0.8) for q in np.linspace(0, 0.8, 20)]
        bot = [T(L * 0.5 - L * q, L * 0.15 * np.sin(np.pi * min(1, q / 0.95)) ** 0.8) for q in np.linspace(0.8, 0, 20)]
        d_body.polygon(P(top + bot, s), fill=255)
        tail = [T(-L * 0.26, 0), T(-L * 0.58, -L * 0.22), T(-L * 0.46, 0), T(-L * 0.58, L * 0.2)]
    d_body.polygon(P(tail, s), fill=255)
    return T


def d_reef():
    x, y = grid(H, W)
    img = ystops([(0, 'D6F5F3'), (220, 'B2EAEC'), (520, '8EDCE5'), (820, '6ACADC'), (1060, '4BB4CE'), (1320, '2F95B5'), (1600, '1F7698')])
    # sun rays slanting down from the surface
    rays = np.zeros((H, W), F)
    def ray_fn(d, s):
        for x0_, w0, w1, dx_ in ((150, 30, 120, 260), (330, 24, 110, 300), (520, 34, 150, 320), (700, 22, 100, 330), (860, 30, 120, 300)):
            d.polygon(P([(x0_ - w0 / 2, 0), (x0_ + w0 / 2, 0), (x0_ + dx_ + w1 / 2, 1300), (x0_ + dx_ - w1 / 2, 1300)], s), fill=255)
    rays = blur(M(ray_fn, 1), 16) * sstep(1300, 300, y)
    img = img + rays[..., None] * C('FFFFFF') * 0.12

    # ---- the surface: three wavy layers of paper along the top
    for i, (base, A, f, ph, col) in enumerate(((150, 16, 0.011, 0.4, 'C6EFF0'), (104, 14, 0.014, 1.9, 'E0F8F7'), (58, 12, 0.017, 3.1, 'F3FCFB'))):
        yy = base + A * np.sin(x[0] * f + ph) + A * 0.5 * np.sin(x[0] * f * 2.3 + ph * 1.7)
        m = sstep(yy[None, :] + 0.8, yy[None, :] - 0.8, y)
        img = paper(img, m, col, 811 + i, sh=(2, 7, 8, 0.16), shc='2F8FA8', grad=0.0, rim=0.0)

    # ---- bubbles, mostly up the sides
    def bub(d, s):
        r2 = rng(821)
        for _ in range(26):
            bx_ = r2.choice([r2.uniform(40, 170), r2.uniform(730, 870), r2.uniform(170, 730)], p=None) if False else (r2.uniform(30, 160) if r2.random() < 0.45 else r2.uniform(740, 880))
            by_ = r2.uniform(330, 1160)
            rr_ = r2.uniform(5, 13)
            ellipse(d, s, bx_, by_, rr_, rr_, outline=255, width=max(1, int(2.0 * s)))
            ellipse(d, s, bx_ - rr_ * 0.35, by_ - rr_ * 0.35, rr_ * 0.22, rr_ * 0.22, fill=255)
    img = comp(img, np.zeros((H, W, 3), F) + C('F4FFFE'), M(bub) * 0.55)

    # ---- tall kelp up both sides (frames the text)
    for i, (x0_, h, amp, ph, wid, col) in enumerate(((60, 900, 26, 0.5, 26, '3E9E86'), (112, 720, 22, 2.2, 22, '4DB08F'), (842, 940, 24, 1.3, 26, '3E9E86'), (790, 700, 20, 3.0, 22, '4DB08F'), (20, 620, 18, 1.0, 18, '5CBE98'), (884, 600, 18, 2.4, 18, '5CBE98'))):
        km = kelp(x0_, 1560, h, amp, ph, wid, 830 + i)
        img = paper(img, km, col, 840 + i, sh=(3, 7, 7, 0.22))

    # ---- back reef: hazy rounded heads and branching silhouettes
    top1, _, _ = dome_line([(40, 120, 120, 0.4), (200, 100, 80, 0.5), (360, 110, 110, 0.4), (520, 90, 70, 0.5), (660, 120, 120, 0.4), (820, 110, 100, 0.45)], 1300, 851, 2)
    m1 = sstep(top1[None, :] - 0.8, top1[None, :] + 0.8, y)
    def back_br(d, s):
        r2 = rng(852)
        for bx_ in (130, 300, 470, 610, 760):
            tips = []
            coral_branch(d, s, bx_, 1250, -np.pi / 2 + r2.normal() * 0.15, 40, 26, 2, r2, tips)
    m1 = np.clip(m1 + M(back_br), 0, 1)
    img = paper(img, m1, '5FB0C4', 853, sh=(3, 8, 8, 0.2))

    # ---- middle reef: pink staghorn, lilac sea fans, teal weed
    def mid_br(d, s):
        r2 = rng(861)
        for bx_, L in ((90, 50), (250, 46), (560, 48), (720, 52)):
            tips = []
            coral_branch(d, s, bx_, 1380, -np.pi / 2 + r2.normal() * 0.12, L, 32, 2, r2, tips)
    img = paper(img, M(mid_br), 'EE9A8E', 862)
    img = paper(img, fan_coral(410, 1360, 120, 150, 863), 'A98ED6', 864)
    img = paper(img, fan_coral(840, 1380, 90, 120, 865), 'C79BDF', 866)
    mtop, _, _ = dome_line([(120, 150, 60, 0.5), (420, 170, 44, 0.5), (760, 160, 66, 0.45)], 1420, 867, 2)
    img = paper(img, sstep(mtop[None, :] - 0.8, mtop[None, :] + 0.8, y), '3F9FA6', 868)

    # ---- front reef: orange branching coral, yellow brain coral, magenta anemone, green weed
    def front_br(d, s):
        r2 = rng(871)
        for bx_, L, a in ((180, 56, -1.72), (640, 58, -1.45)):
            tips = []
            coral_branch(d, s, bx_, 1520, a, L, 40, 2, r2, tips)
    img = paper(img, M(front_br), 'F58C46', 872)
    brain = M(lambda d, s: (ellipse(d, s, 420, 1530, 120, 86, fill=255), ellipse(d, s, 830, 1540, 96, 70, fill=255)))
    brain = brain * sstep(1560, 1556, y) if False else brain
    img = paper(img, brain, 'F6C94E', 873)
    grooves = np.clip(np.abs(np.sin((x * 0.09 + fbm(H, W, 9, 3, 874) * 9) + y * 0.05)) < 0.18, 0, 1).astype(F)
    img = comp(img, np.zeros((H, W, 3), F) + C('D9A22E'), blur(grooves, 0.8) * brain * 0.55)
    def anem(d, s):
        r2 = rng(875)
        for ax_, ay_ in ((300, 1520), (560, 1524)):
            for k in range(13):
                a = -np.pi + k * np.pi / 12 + r2.normal() * 0.05
                L = 46 + 10 * r2.random()
                pts = bez((ax_, ay_), (ax_ + np.cos(a) * L * 0.6, ay_ + np.sin(a) * L * 0.7 - 12), (ax_ + np.cos(a) * L, ay_ + np.sin(a) * L * 0.85), 12)
                line(d, s, pts, 9)
                ellipse(d, s, pts[-1][0], pts[-1][1], 6, 6, fill=255)
            ellipse(d, s, ax_, ay_ + 10, 30, 18, fill=255)
    img = paper(img, M(anem), 'E0548A', 876)
    # sand along the very bottom with a starfish and shells
    sand_y = 1548 + 10 * np.sin(x[0] * 0.012 + 0.6) + 5 * np.sin(x[0] * 0.031 + 2)
    sm = sstep(sand_y[None, :] - 0.8, sand_y[None, :] + 0.8, y)
    img = paper(img, sm, 'F3DDA8', 877, sh=(2, -5, 7, 0.18))
    star = M(lambda d, s: d.polygon(P(star_points(748, 1572, 26, 5, 0.42, -np.pi / 2 + 0.2), s), fill=255))
    img = paper(img, blur(star, 1.2), 'F07A48', 878, sh=(2, 3, 3, 0.25))
    dots = M(lambda d, s: [ellipse(d, s, 748 + np.cos(a) * rr_, 1572 + np.sin(a) * rr_, 2.0, 2.0, fill=255) for a in np.radians(np.arange(0, 360, 72) - 90 + 11.5) for rr_ in (8, 15)])
    img = comp(img, np.zeros((H, W, 3), F) + C('FFD0A8'), dots * 0.8)
    def shell(d, s):
        cx_, cy_ = 120, 1574
        d.polygon(P([(cx_, cy_ + 14)] + [(cx_ + np.cos(a) * 24, cy_ + np.sin(a) * 20) for a in np.linspace(np.pi * 1.1, np.pi * 1.9, 20)], s), fill=255)
    shm = M(shell)
    img = paper(img, shm, 'FBEBD6', 879, sh=(2, 3, 3, 0.25))
    rid = M(lambda d, s: [line(d, s, [(120, 1588), (120 + np.cos(a) * 22, 1574 + np.sin(a) * 18)], 1.2) for a in np.linspace(np.pi * 1.15, np.pi * 1.85, 7)])
    img = comp(img, np.zeros((H, W, 3), F) + C('E2BFA0'), rid * shm)

    # ---- a school of orange anthias (upper left) and a pair of butterflyfish (right)
    sch = []
    r2s = rng(881)
    for i in range(11):
        sch.append((116 + (i % 4) * 70 + r2s.normal() * 10 + (i // 4) * 26, 196 + (i // 4) * 56 + r2s.normal() * 8, 46 + 8 * r2s.random(), r2s.normal() * 0.07))
    scm = M(lambda d, s: [fish(d, s, fx, fy, L, a) for fx, fy, L, a in sch])
    img = paper(img, scm, 'F7925A', 882, sh=(3, 6, 5, 0.22))
    belly = M(lambda d, s: [d.polygon(P([(fx + L * 0.44, fy + 1), (fx - L * 0.2, fy + 2), (fx - L * 0.2, fy + L * 0.16), (fx + L * 0.3, fy + L * 0.12)], s), fill=255) for fx, fy, L, a in sch])
    img = comp(img, np.zeros((H, W, 3), F) + C('FFC09A'), belly * scm * 0.75)
    stripe = M(lambda d, s: [line(d, s, [(fx + L * 0.42, fy + 2), (fx + L * 0.12, fy + 5)], 2.0) for fx, fy, L, a in sch])
    img = comp(img, np.zeros((H, W, 3), F) + C('C77BD0'), stripe * scm * 0.9)
    eyes = M(lambda d, s: [ellipse(d, s, fx + L * 0.33, fy - L * 0.03, 2.4, 2.4, fill=255) for fx, fy, L, a in sch])
    img = comp(img, np.zeros((H, W, 3), F) + C('24303C'), eyes)
    for (fx, fy, L, fl) in ((812, 640, 64, True), (850, 704, 54, True)):
        bm = M(lambda d, s, fx=fx, fy=fy, L=L, fl=fl: fish(d, s, fx, fy, L, 0.05, 'butterfly', fl))
        img = paper(img, bm, 'F8D447', 883, sh=(3, 6, 5, 0.22))
        face_ = M(lambda d, s, fx=fx, fy=fy, L=L: ellipse(d, s, fx - L * 0.36, fy + L * 0.02, L * 0.2, L * 0.24, fill=255)) * bm
        img = comp(img, np.zeros((H, W, 3), F) + C('FFF6DA'), face_ * 0.85)
        band_ = M(lambda d, s, fx=fx, fy=fy, L=L: line(d, s, [(fx - L * 0.25, fy - L * 0.34), (fx - L * 0.3, fy - L * 0.05), (fx - L * 0.25, fy + L * 0.2)], max(3.0, L * 0.07))) * bm
        img = comp(img, np.zeros((H, W, 3), F) + C('3A3A46'), band_ * 0.85)
        fin = M(lambda d, s, fx=fx, fy=fy, L=L: (line(d, s, [(fx - L * 0.1, fy - L * 0.38), (fx + L * 0.36, fy - L * 0.22)], 2.4), line(d, s, [(fx - L * 0.1, fy + L * 0.38), (fx + L * 0.36, fy + L * 0.22)], 2.4))) * bm
        img = comp(img, np.zeros((H, W, 3), F) + C('F2A93A'), fin * 0.8)
        img = comp(img, np.zeros((H, W, 3), F) + C('1E2A36'), M(lambda d, s, fx=fx, fy=fy, L=L: ellipse(d, s, fx - L * 0.28, fy - L * 0.06, 2.8, 2.8, fill=255)))

    # ---- a green sea turtle gliding across the top right
    tcx, tcy = 690, 250
    def tbody(d, s):
        # flippers first
        d.polygon(P(leaf_pts(tcx - 30, tcy - 26, tcx + 20, tcy - 104, 26, 16), s), fill=255)
        d.polygon(P(leaf_pts(tcx - 30, tcy + 26, tcx + 26, tcy + 100, 24, 16), s), fill=255)
        d.polygon(P(leaf_pts(tcx + 62, tcy - 22, tcx + 100, tcy - 52, 13, 12), s), fill=255)
        d.polygon(P(leaf_pts(tcx + 62, tcy + 22, tcx + 100, tcy + 50, 13, 12), s), fill=255)
        ellipse(d, s, tcx - 92, tcy, 28, 21, fill=255)
        line(d, s, [(tcx + 80, tcy), (tcx + 100, tcy + 4)], 8)
    skin = M(tbody)
    img = paper(img, skin, 'A9D79F', 891, sh=(4, 9, 9, 0.24))
    spots = M(lambda d, s: [ellipse(d, s, px, py, 3.2, 2.6, fill=255) for px, py in ((tcx - 98, tcy - 8), (tcx - 86, tcy + 6), (tcx - 104, tcy + 8), (tcx - 2, tcy - 78), (tcx + 6, tcy + 74), (tcx - 10, tcy - 58), (tcx - 6, tcy + 56))])
    img = comp(img, np.zeros((H, W, 3), F) + C('7FB67A'), spots * skin * 0.9)
    shell_m = M(lambda d, s: ellipse(d, s, tcx + 6, tcy, 76, 56, fill=255))
    img = paper(img, shell_m, '4F9A6C', 892, sh=(3, 6, 6, 0.26))
    def plates(d, s):
        pts = [(tcx + 6 + np.cos(a) * 30, tcy + np.sin(a) * 22) for a in np.linspace(0, 2 * np.pi, 7)[:-1]]
        d.polygon(P(pts + [pts[0]], s), outline=255, width=max(1, int(3 * s)))
        for a in np.linspace(0, 2 * np.pi, 7)[:-1]:
            line(d, s, [(tcx + 6 + np.cos(a) * 30, tcy + np.sin(a) * 22), (tcx + 6 + np.cos(a) * 70, tcy + np.sin(a) * 51)], 3)
        ellipse(d, s, tcx + 6, tcy, 66, 47, outline=255, width=max(1, int(3 * s)))
    img = comp(img, np.zeros((H, W, 3), F) + C('8ED0A2'), M(plates) * shell_m * 0.85)
    eye = M(lambda d, s: ellipse(d, s, tcx - 104, tcy - 6, 3.6, 3.6, fill=255))
    img = comp(img, np.zeros((H, W, 3), F) + C('1F3A2E'), eye)
    return finish(img, 0.08, 0.008, 899)
