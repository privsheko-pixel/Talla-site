"""Invitation backgrounds, part Y: a pop-up storybook opened at a right angle on a Nubian village at night, with a
felucca on paper waves (Egyptian; sebou, birthday), pecked rock art on a desert-varnished sandstone cliff of Hail
(Saudi; gathering, birthday), and a shadow-play screen lit from behind by oil lamps, with translucent leather
peacocks facing a tree of life (Egyptian; engagement, henna)."""
import numpy as np
import cv2
from kit import *  # noqa: F401,F403
from kit import H, W, C, F, P, M, fbm, blur, comp, grid, rng, hexc, ramp, norm01, normals, GOLD, finish, bez, bez3, line, paint, shift, foil, ellipse, star_points, leaf_pts, vgrad, lambert, spec
from designs_g import sstep, path_frame


def y_clip(a):
    return np.clip(a, 0, 1)


def y_fill(col):
    return np.zeros((H, W, 3), F) + (C(col) if isinstance(col, str) else np.array(col, F))


# ------------------------------------------------------------------ Egyptian: the pop-up storybook
# One-point perspective. The book stands open at a right angle: its upper page is the backdrop (the plane Z = 0)
# and its lower page lies flat as the floor (Y = 0). The camera is PU_YC above the floor and PU_ZC in front of the
# backdrop, looking straight at it, so the backdrop is seen square on and the floor runs away to the horizon PU_CY.
PU_CY, PU_YC, PU_ZC, PU_X0 = 700.0, 560.0, 2200.0, 450.0
PU_SPINE = PU_CY + PU_YC                  # 1260: where the two pages meet
PU_HALF = 360.0                           # half the page's width
PU_LIGHT = (-0.45, -0.55)                 # the bedside lamp is up to the left: shadows fall right and down


def pu_s(Z):
    return PU_ZC / (PU_ZC - Z)


def pu_pt(X, Y, Z):
    s = pu_s(Z)
    return (PU_X0 + X * s, PU_CY - (Y - PU_YC) * s)


def pu_pts(pts, Z):
    return [pu_pt(X, Y, Z) for X, Y in pts]


def pu_floor_xz(x, y):
    """World X and Z of a floor pixel (only meaningful below the spine)."""
    s = np.maximum((y - PU_CY) / PU_YC, 1.0001)
    return (x - PU_X0) / s, PU_ZC * (1 - 1 / s)


def pu_cloth(base, seed, k=0.07):
    """Book cloth: a fine linen weave with a little wear."""
    x, y = grid(H, W)
    wx = 0.5 + 0.5 * np.sin(x * np.pi / 1.6 + fbm(H, W, 40, 2, seed) * 2.5)
    wy = 0.5 + 0.5 * np.sin(y * np.pi / 1.6 + fbm(H, W, 40, 2, seed + 1) * 2.5)
    lum = 1 - k * (wx * wy - 0.25) - k * (fbm(H, W, 120, 2, seed + 2) - 0.5) - 0.06 * (fbm(H, W, 4, 3, seed + 3) - 0.5)
    return y_fill(base) * lum[..., None]


def pu_fibre(seed, k=0.035):
    return 1 + k * (fbm(H, W, 110, 2, seed) - 0.5) + 0.7 * k * (fbm(H, W, 16, 3, seed + 1) - 0.5)


def pu_layer(img, mask, rgb, Z, seed, sh=0.34, rim=0.16, base_y=None):
    """Composite one die-cut card piece standing at depth Z: its soft shadow on whatever stands behind it,
    a lit rim along its upper-left cut edges, a darker rim lower right, and a little shade near its foot."""
    s = pu_s(Z)
    dx, dy = int(round(10 * s)), int(round(8 * s))
    a = blur(shift(mask, dx, dy), 6 * s) * sh
    img = img * (1 - a[..., None]) + a[..., None] * C('0A0F25')
    col = rgb * pu_fibre(seed)[..., None]
    if base_y is not None:
        x, y = grid(H, W)
        col = col * (1 - 0.22 * sstep(base_y - 60 * s, base_y, y))[..., None]
    up = y_clip(mask - shift(mask, 2, 2))
    dn = y_clip(mask - shift(mask, -2, -2))
    col = col + blur(up, 0.7)[..., None] * rim - blur(dn, 0.7)[..., None] * rim * 0.9
    return comp(img, y_clip(col), mask)


def pu_star_mask(stars, ss=3):
    def fn(d, s):
        for (cx, cy, r, rot) in stars:
            d.polygon(P(star_points(cx, cy, r, 5, 0.45, rot - np.pi / 2), s), fill=255)
    return M(fn, ss)


def pu_house(d, s, Z, x0, x1, h, roof, dome_r=0.0, dome_x=None):
    """One Nubian house as a world-space outline: walls that lean in a little, then a flat parapet, a dome or a vault."""
    lean = 6
    pts = [(x0, 0), (x1, 0), (x1 - lean, h)]
    if roof == 'dome':
        cx = (x0 + x1) / 2 if dome_x is None else dome_x
        pts.append((cx + dome_r, h))
        for t in np.linspace(0, np.pi, 40):
            pts.append((cx + dome_r * np.cos(t), h + dome_r * 1.05 * np.sin(t) ** 0.9))
        pts.append((cx - dome_r, h))
    elif roof == 'vault':
        r = (x1 - x0 - 2 * lean) / 2
        cx = (x0 + x1) / 2
        for t in np.linspace(0, np.pi, 40):
            pts.append((cx + r * np.cos(t), h + r * 0.62 * np.sin(t)))
    elif roof == 'steps':
        n = 5
        w = (x1 - x0 - 2 * lean) / n
        for i in range(n, 0, -1):
            xa = x0 + lean + i * w
            pts += [(xa, h), (xa - w * 0.5, h + 22)]
    pts.append((x0 + lean, h))
    d.polygon(P(pu_pts(pts, Z), s), fill=255)


def d_hekaya(seed=91):
    x, y = grid(H, W)
    r = rng(seed)
    # ---- the room behind: a dusky wall with a few blurred fairy lights
    img = vgrad([(0, '1E1736'), (0.5, '2A2042'), (1, '1A1430')])
    bok = np.zeros((H, W), F)
    for _ in range(40):
        bx, by = r.uniform(0, W), r.uniform(0, H)
        if 70 < bx < 830 and by > 90:
            continue
        cv2.circle(bok, (int(bx), int(by)), int(r.uniform(5, 13)), float(r.uniform(0.35, 1.0)), -1, cv2.LINE_AA)
    img = img + blur(bok, 2.2)[..., None] * C('FFC46B') * 0.55
    # ---- the upper cover board standing behind its page: plum book cloth
    page_l, page_r, page_t = PU_X0 - PU_HALF, PU_X0 + PU_HALF, 110
    cov = np.zeros((H, W), F)
    cov[96:int(PU_SPINE) + 4, int(page_l) - 14:int(page_r) + 14] = 1
    cov = blur(cov, 0.8)
    img = img * (1 - blur(shift(cov, 6, 8), 8)[..., None] * 0.5)
    img = comp(img, pu_cloth('6B1E3A', seed + 1), cov)
    # ---- the standing page: a night sky printed on thick cream paper
    pg = np.zeros((H, W), F)
    pg[page_t:int(PU_SPINE) + 2, int(page_l):int(page_r)] = 1
    pg = blur(pg, 0.7)
    sky = vgrad([(0, '15214A'), (0.35, '1D2E63'), (0.62, '2C3F7E'), (0.78, '4A4E8C'), (0.88, '8A6A9C'), (0.95, 'D99A86'), (1, 'EDB98A')], page_t, PU_SPINE)
    # a soft moon glow printed round where the pop-up moon will hang
    mx, my = pu_pt(-112, 440, 90)
    glow_ = np.exp(-((x - mx) ** 2 + (y - my) ** 2) / (2 * 150.0 ** 2))
    sky = sky + glow_[..., None] * C('8F86C8') * 0.35
    ink = 1 + 0.05 * (fbm(H, W, 7, 4, seed + 2) - 0.5) + 0.03 * (fbm(H, W, 60, 2, seed + 3) - 0.5)
    sky = sky * ink[..., None] * pu_fibre(seed + 4, 0.03)[..., None]
    # printed stars: a scatter of tiny dots, fewer down the middle where the words go
    dots = np.zeros((H, W), F)
    for _ in range(420):
        sx, sy = r.uniform(page_l + 30, page_r - 30), r.uniform(page_t + 30, 1120)
        mid = abs(sx - PU_X0) < 250 and 160 < sy < 780
        if mid and r.random() < 0.7:
            continue
        dots[int(sy), int(sx)] += r.uniform(0.4, 1.0) * (0.45 if mid else 1.0)
    dots = blur(dots, 0.8) * 2.2
    sky = sky + y_clip(dots)[..., None] * C('FFF3D8') * 0.8
    img = img * (1 - blur(shift(pg, 4, 5), 4)[..., None] * 0.35)
    img = comp(img, y_clip(sky), pg)
    # gold-foil stars, mostly up the sides and along the top
    stars = []
    for (sx, sy, rr) in ((150, 230, 13), (190, 420, 9), (140, 610, 11), (760, 260, 12), (720, 470, 8), (770, 640, 13),
                         (300, 170, 7), (610, 180, 8), (240, 720, 7), (660, 760, 9), (180, 900, 6), (735, 860, 7), (430, 830, 6)):
        stars.append((sx, sy, rr, r.uniform(-0.3, 0.3)))
    img = foil(img, pu_star_mask(stars), 'gold', width=2, seed=seed + 5, sh=(1, 2, 2, 0.3))
    # the page's printed border: a double gold rule with a small star at each corner
    def border(d, s):
        for ins, wd in ((24, 3.2), (34, 1.3)):
            d.rounded_rectangle([(page_l + ins) * s, (page_t + ins) * s, (page_r - ins) * s, (PU_SPINE + 40) * s], radius=10 * s, outline=255, width=max(1, int(wd * s)))
        for cx in (page_l + 29, page_r - 29):
            d.polygon(P(star_points(cx, page_t + 29, 11, 4, 0.32, -np.pi / 2), s), fill=255)
    img = foil(img, M(border), 'gold', width=2, seed=seed + 6, sh=(1, 2, 2, 0.25))
    # ---- the floor page, the lower board's cloth round it and the bedspread beyond
    X, Z = pu_floor_xz(x, y)
    below = sstep(PU_SPINE - 1, PU_SPINE + 1, y)
    bed = y_fill('39314F') * (1 - 0.12 * (fbm(H, W, 6, 3, seed + 7) - 0.5))[..., None]
    img = comp(img, bed, below * (np.abs(X) > PU_HALF + 16))
    img = comp(img, pu_cloth('6B1E3A', seed + 8), below * (np.abs(X) <= PU_HALF + 16) * (np.abs(X) > PU_HALF + 8))
    edge = below * (np.abs(X) <= PU_HALF + 8) * (np.abs(X) > PU_HALF)
    stack = 0.86 + 0.1 * (np.sin(Z * 0.9) > 0)
    img = comp(img, y_fill('EFE4CF') * stack[..., None], edge)
    fl = below * (np.abs(X) <= PU_HALF)
    # printed on the floor: a sand bank, the Nile with printed ripples, and the near bank
    sand = y_fill('8B6A78')
    river = y_fill('27477E') * (1 + 0.35 * (np.sin(Z * 0.11 + np.sin(X * 0.03) * 2.2) > 0.75))[..., None]
    flp = comp(sand, river, sstep(300, 320, Z))
    rip = (np.sin(Z * 0.085 + np.sin(X * 0.018 + Z * 0.006) * 2.2) > 0.9) * sstep(560, 620, Z)
    flp = flp + rip[..., None] * C('6E9AD4') * 0.3
    # the moon's path on the water, printed as broken gold dashes
    wob = X + 112 + 18 * np.sin(Z * 0.05)
    path = np.exp(-(wob / (16 + 0.07 * (Z - 560))) ** 2) * (np.sin(Z * 0.3 + np.sin(X * 0.08) * 1.5) > 0.2) * sstep(590, 660, Z)
    flp = flp + path[..., None] * C('F6D48A') * 0.6
    flp = flp * pu_fibre(seed + 9, 0.04)[..., None]
    img = comp(img, flp, fl)
    # the gutter: both pages curve into the spine and darken there
    gut = np.exp(-np.abs(y - PU_SPINE) / 16.0) * (np.abs(x - PU_X0) < PU_HALF + 2)
    img = img * (1 - 0.45 * gut[..., None])

    # ---- pop-up pieces, back to front
    # far palm grove and low hills, a single dark card
    Zf = 35

    def far(d, s):
        pts = [(-350, 0)]
        for X_ in np.linspace(-350, 350, 60):
            pts.append((X_, 120 + 26 * np.sin(X_ * 0.012 + 1) + 14 * np.sin(X_ * 0.031)))
        pts.append((350, 0))
        d.polygon(P(pu_pts(pts, Zf), s), fill=255)
        for px, ph in ((-300, 300), (-250, 250), (-30, 270), (60, 310), (250, 280), (300, 240)):
            d.line(P(pu_pts([(px, 100), (px + 6, ph * 0.55), (px + 4, ph)], Zf), s), fill=255, width=int(7 * s))
            for k in range(7):
                a = np.pi * (0.08 + 0.84 * k / 6)
                tip = (px + 4 + 70 * np.cos(a), ph + 30 * np.sin(a) - 26)
                mid = (px + 4 + 38 * np.cos(a), ph + 30 * np.sin(a) * 0.9 + 6)
                d.polygon(P(pu_pts(leaf_pts(px + 4, ph, tip[0], tip[1], 9, 8), Zf), s), fill=255)
                del mid
    mfar = M(far)
    img = pu_layer(img, mfar, y_fill('2E3866'), Zf, seed + 10, sh=0.25, rim=0.08)
    # the moon and a cloud on thin wire stalks
    Zm = 90
    mx_, my_ = pu_pt(-112, 440, Zm)
    sm = pu_s(Zm)

    def moon(d, s):
        R = 70 * sm
        ellipse(d, s, mx_, my_, R, R, fill=255)
    def moon_cut(d, s):
        R = 70 * sm
        ellipse(d, s, mx_ + R * 0.52, my_ - R * 0.18, R * 0.86, R * 0.86, fill=255)
    mm = y_clip(M(moon) - M(moon_cut))
    wire = M(lambda d, s: d.line(P([(mx_ - 10, my_ + 40), (mx_ - 4, pu_pt(0, 0, Zm)[1])], s), fill=255, width=int(2 * s)))
    img = comp(img, y_fill('1A1A2A'), wire * 0.8)
    img = img + (np.exp(-((x - mx_) ** 2 + (y - my_) ** 2) / (2 * 70.0 ** 2)) * 0.25)[..., None] * C('FFE9B0')
    img = foil(img, mm, 'gold', width=7, seed=seed + 11, sh=(9, 8, 7, 0.35))
    cx_, cy_ = pu_pt(168, 418, 100)

    def cloud(d, s):
        sc = pu_s(100)
        for (ox, oy, rr) in ((-70, 6, 30), (-30, -16, 40), (18, -24, 46), (64, -4, 34), (96, 10, 24)):
            ellipse(d, s, cx_ + ox * sc, cy_ + oy * sc, rr * sc, rr * sc * 0.9, fill=255)
        d.rectangle([(cx_ - 92 * sc) * s, (cy_ + 4 * sc) * s, (cx_ + 116 * sc) * s, (cy_ + 30 * sc) * s], fill=255)
    mc = M(cloud)
    wire2 = M(lambda d, s: d.line(P([(cx_ + 8, cy_ + 20), (cx_ + 14, pu_pt(0, 0, 100)[1])], s), fill=255, width=int(2 * s)))
    img = comp(img, y_fill('1A1A2A'), wire2 * 0.8)
    img = pu_layer(img, mc, y_fill('B9B4DC'), 100, seed + 12, sh=0.3, rim=0.2, base_y=cy_ + 34)

    # the Nubian village: one long card printed with bright house fronts
    Zv = 140
    houses = [(-352, -214, 228, 'dome', 46, None, '79B4DE'), (-236, -84, 300, 'steps', 0, None, 'E6B24E'),
              (-98, 92, 246, 'dome', 74, None, 'F1E6D2'), (74, 214, 322, 'vault', 0, None, 'DE8F7B'),
              (198, 352, 236, 'dome', 50, 286, '8FCFB7')]
    vmask = M(lambda d, s: [pu_house(d, s, Zv, *hh[:5], dome_x=hh[5]) for hh in houses])
    vcol = np.zeros((H, W, 3), F)
    for i, hh in enumerate(houses):
        hm = M(lambda d, s, hh=hh: pu_house(d, s, Zv, *hh[:5], dome_x=hh[5]))
        vcol = comp(vcol, y_fill(hh[6]), hm)
    # domes and vaults painted white over the coloured fronts
    for hh in houses:
        x0_, x1_, h_, roof, dr, dxo = hh[:6]
        if roof in ('dome', 'vault'):
            def top(d, s, x0_=x0_, x1_=x1_, h_=h_, roof=roof, dr=dr, dxo=dxo):
                if roof == 'dome':
                    cx = (x0_ + x1_) / 2 if dxo is None else dxo
                    pts = [(cx + dr * np.cos(t), h_ + dr * 1.05 * np.sin(t) ** 0.9) for t in np.linspace(0, np.pi, 40)]
                else:
                    rr = (x1_ - x0_ - 12) / 2
                    cx = (x0_ + x1_) / 2
                    pts = [(cx + rr * np.cos(t), h_ + rr * 0.62 * np.sin(t)) for t in np.linspace(0, np.pi, 40)]
                d.polygon(P(pu_pts(pts, Zv), s), fill=255)
            vcol = comp(vcol, y_fill('F6F0E4'), M(top))
    # painted bands: white zigzag along each parapet, dark arched doors, lit windows
    def zig(d, s):
        for x0_, x1_, h_, roof, *_ in houses:
            n = int((x1_ - x0_) / 18)
            pts = []
            for k in range(n + 1):
                xx = x0_ + 8 + (x1_ - x0_ - 16) * k / n
                pts.append((xx, h_ - 14 if k % 2 else h_ - 30))
            d.line(P(pu_pts(pts, Zv), s), fill=255, width=int(3.2 * s))
            d.line(P(pu_pts([(x0_ + 8, h_ - 40), (x1_ - 8, h_ - 40)], Zv), s), fill=255, width=int(2.2 * s))
    vcol = comp(vcol, y_fill('FFFDF6'), M(zig) * 0.92)
    def doors(d, s):
        for x0_, x1_, h_, roof, *_ in houses:
            cx = (x0_ + x1_) / 2 + (18 if roof == 'steps' else 0)
            w2 = 20
            pts = [(cx - w2, 0), (cx - w2, 70)] + [(cx + w2 * np.cos(t), 70 + w2 * np.sin(t)) for t in np.linspace(np.pi, 0, 20)] + [(cx + w2, 0)]
            d.polygon(P(pu_pts(pts, Zv), s), fill=255)
    vcol = comp(vcol, y_fill('3B2A4E'), M(doors))
    wins = []
    for x0_, x1_, h_, roof, *_ in houses:
        cx = (x0_ + x1_) / 2
        for ox in (-(x1_ - x0_) * 0.28, (x1_ - x0_) * 0.28):
            wins.append((cx + ox, h_ * 0.52))
        if h_ > 280:
            wins.append((cx, h_ * 0.8))
    def win(d, s):
        for wx, wy in wins:
            pts = [(wx - 10, wy - 14), (wx - 10, wy + 4)] + [(wx + 10 * np.cos(t), wy + 4 + 10 * np.sin(t)) for t in np.linspace(np.pi, 0, 14)] + [(wx + 10, wy - 14)]
            d.polygon(P(pu_pts(pts, Zv), s), fill=255)
    wm = M(win)
    vcol = comp(vcol, y_fill('FFD27A'), wm)
    # little painted triangles and dots by the doors
    def deco(d, s):
        for x0_, x1_, h_, roof, *_ in houses:
            cx = (x0_ + x1_) / 2 + (18 if roof == 'steps' else 0)
            for k in range(-2, 3):
                tx = cx + k * 11
                d.polygon(P(pu_pts([(tx - 5, 104), (tx + 5, 104), (tx, 116)], Zv), s), fill=255)
            for side in (-1, 1):
                ex, ey = pu_pt(cx + side * 38, 56, Zv)
                ellipse(d, s, ex, ey, 6, 6, fill=255)
    vcol = comp(vcol, y_fill('2D5E9E'), M(deco) * 0.85)
    vcol = vcol * (1 - 0.18 * (fbm(H, W, 8, 2, seed + 13) - 0.5))[..., None]
    img = pu_layer(img, vmask, vcol, Zv, seed + 14, sh=0.38, base_y=pu_pt(0, 0, Zv)[1])
    img = img + blur(wm, 9)[..., None] * C('FFB347') * 0.35
    # ---- palms in front of the village, up the two sides
    Zp = 260
    def palm(d, s, px, ph, lean, fronds=9, R=150):
        trunk = bez3((px, 0), (px + lean * 0.2, ph * 0.4), (px + lean * 0.7, ph * 0.75), (px + lean, ph), 30)
        p, t_, n_, _ = path_frame(trunk)
        wid = [16 - 6 * i / len(p) for i in range(len(p))]
        poly = [tuple(p[i] + n_[i] * wid[i] / 2) for i in range(len(p))] + [tuple(p[i] - n_[i] * wid[i] / 2) for i in range(len(p))][::-1]
        d.polygon(P(pu_pts(poly, Zp), s), fill=255)
        hx, hy = px + lean, ph
        for k in range(fronds):
            a = np.pi * (-0.1 + 1.2 * k / (fronds - 1))
            droop = 0.55 + 0.25 * np.sin(k * 1.7)
            tip = (hx + R * np.cos(a), hy + R * np.sin(a) * droop - R * 0.28)
            ctrl = (hx + R * 0.55 * np.cos(a), hy + R * 0.42 * np.sin(a) + 26)
            rib = bez((hx, hy), ctrl, tip, 18)
            pr, tr, nr, _ = path_frame(rib)
            L = len(pr)
            side1 = [tuple(pr[i] + nr[i] * 16 * np.sin(np.pi * i / (L - 1)) ** 0.7) for i in range(L)]
            side2 = [tuple(pr[i] - nr[i] * 12 * np.sin(np.pi * i / (L - 1)) ** 0.7) for i in range(L)]
            d.polygon(P(pu_pts(side1 + side2[::-1], Zp), s), fill=255)
    def palms(d, s):
        palm(d, s, -322, 420, 30, R=136)
        palm(d, s, -256, 330, -26, R=112)
        palm(d, s, 306, 396, -28, R=130)
    pm = M(palms)
    # cut slits in the fronds so they read as palm leaves
    def slits(d, s):
        for (px, ph, lean, R) in ((-322, 420, 30, 136), (-256, 330, -26, 112), (306, 396, -28, 130)):
            hx, hy = px + lean, ph
            for k in range(9):
                a = np.pi * (-0.1 + 1.2 * k / 8)
                for j in range(3, 9):
                    u = j / 10
                    ax = hx + R * u * np.cos(a)
                    ay = hy + R * u * np.sin(a) * 0.62 - R * 0.28 * u * u + 18 * np.sin(np.pi * u)
                    nx, ny = -np.sin(a), np.cos(a)
                    d.line(P(pu_pts([(ax, ay), (ax + nx * 18 - np.cos(a) * 8, ay + ny * 18 - np.sin(a) * 8)], Zp), s), fill=255, width=max(1, int(2.4 * s)))
    pm = y_clip(pm - M(slits) * 0.9)
    pcol = y_fill('3E8A5A')
    trunkm = M(lambda d, s: [d.polygon(P(pu_pts([(px - 8, 0), (px + 8, 0), (px + lean + 5, ph), (px + lean - 5, ph)], Zp), s), fill=255) for px, ph, lean in ((-322, 420, 30), (-256, 330, -26), (306, 396, -28))])
    rings = (np.sin(y * 0.55) > 0.3).astype(F) * 0.22
    pcol = comp(pcol, y_fill('8A5A3A') * (1 - rings)[..., None], trunkm)
    img = pu_layer(img, pm, pcol, Zp, seed + 15, sh=0.36, base_y=pu_pt(0, 0, Zp)[1])

    # ---- the river: two strips of wave-cut card with the felucca riding between them
    def waves(Zw, h, amp, ph, k):
        def fn(d, s):
            pts = [(-350, 0)]
            for X_ in np.linspace(-350, 350, 140):
                u = (X_ * k + ph) % (2 * np.pi)
                crest = h + amp * (0.5 + 0.5 * np.cos(u)) ** 2.2 + amp * 0.25 * np.sin(X_ * 0.07 + ph)
                pts.append((X_, crest))
            pts.append((350, 0))
            d.polygon(P(pu_pts(pts, Zw), s), fill=255)
        return M(fn)
    Zw1, Zw2, Zb = 380, 490, 435
    m1 = waves(Zw1, 40, 26, 0.6, 0.045)
    w1 = y_fill('4F86C2') * (1 + 0.18 * (np.sin(y * 0.35 + x * 0.02) > 0.6))[..., None]
    img = pu_layer(img, m1, w1, Zw1, seed + 16, sh=0.34, base_y=pu_pt(0, 0, Zw1)[1])
    # the felucca: a small trading boat under its tall lateen sail, riding between the two strips of waves
    sb = pu_s(Zb)
    bk, box, boy = 0.8, -26.0, 40.0

    def bt(pts):
        return pu_pts([(box + X_ * bk, boy + Y_ * bk) for X_, Y_ in pts], Zb)

    def hull(d, s):
        pts = [(-30, 92)] + [(-30 + 250 * t, 92 - 52 * np.sin(np.pi * t) ** 0.8 + 18 * t) for t in np.linspace(0, 1, 30)] + [(232, 118), (160, 96), (40, 96)]
        d.polygon(P(bt(pts), s), fill=255)

    def sail(d, s):
        # the luff is laced straight along the yard; the leech bellies out a little
        tack, peak, clew = (-4, 104), (226, 418), (176, 104)
        lee = bez(peak, (236, 250), clew, 20)
        d.polygon(P(bt([tack, peak] + lee[1:]), s), fill=255)

    def mast(d, s):
        d.line(P(bt([(118, 96), (118, 330)]), s), fill=255, width=int(4.5 * s))
        d.line(P(bt([(-22, 100), (238, 436)]), s), fill=255, width=int(3.5 * s))
        # a pennant at the masthead
        d.polygon(P(bt([(236, 432), (276, 446), (238, 452)]), s), fill=255)
    hm = M(hull)
    sm_ = M(sail)
    mm_ = M(mast)
    boat = y_clip(hm + sm_ + mm_)
    bcol = y_fill('F4EEE2')

    def seam_fn(d, s):
        for t in np.linspace(0.18, 0.86, 5):
            a = (-6 + (226 + 6) * t, 112 + (420 - 112) * t)
            b = (176 + (226 - 176) * t * 0.7, 104 + (420 - 104) * t * 0.98)
            d.line(P(bt([a, b]), s), fill=255, width=max(1, int(1.3 * s)))
    seams = M(seam_fn)
    bcol = bcol * (1 - 0.12 * seams)[..., None] * (1 - 0.1 * sstep(bt([(0, 420)])[0][1], bt([(0, 110)])[0][1], y))[..., None]
    bcol = comp(bcol, y_fill('7A4A2E'), hm)
    stripe = M(lambda d, s: d.line(P(bt([(-24, 86), (226, 108)]), s), fill=255, width=int(5 * s)))
    bcol = comp(bcol, y_fill('D9A24E'), stripe * hm)
    bcol = comp(bcol, y_fill('5A3A24'), mm_)
    pen = M(lambda d, s: d.polygon(P(bt([(236, 432), (276, 446), (238, 452)]), s), fill=255))
    bcol = comp(bcol, y_fill('D8434B'), pen)
    img = pu_layer(img, boat, bcol, Zb, seed + 17, sh=0.36, base_y=bt([(0, 60)])[0][1])
    # a lantern hanging at the stern
    px_, py_ = bt([(-20, 96)])[0]
    lx, ly = bt([(-34, 128)])[0]
    pole = M(lambda d, s: d.line(P([(px_, py_), (px_ - 4, ly - 26), (lx, ly - 26), (lx, ly - 10)], s), fill=255, width=max(1, int(2.2 * s))))
    img = comp(img, y_fill('3A2A20'), pole)
    img = img + (np.exp(-((x - lx) ** 2 + (y - ly) ** 2) / (2 * 15.0 ** 2)) * 0.6)[..., None] * C('FFB347')
    lant = M(lambda d, s: d.rounded_rectangle([(lx - 6) * s, (ly - 10) * s, (lx + 6) * s, (ly + 9) * s], radius=3 * s, fill=255))
    img = comp(img, y_fill('3A2A20'), lant)
    img = comp(img, y_fill('FFE3A0'), M(lambda d, s: ellipse(d, s, lx, ly, 3.6, 5.5, fill=255)))
    m2 = waves(Zw2, 30, 30, 2.2, 0.04)
    w2 = y_fill('2F64A6') * (1 + 0.2 * (np.sin(y * 0.3 - x * 0.025) > 0.65))[..., None]
    img = pu_layer(img, m2, w2, Zw2, seed + 18, sh=0.36, base_y=pu_pt(0, 0, Zw2)[1])
    # foam dots printed along the front crests
    # ---- the near bank: lotus and papyrus at the two sides
    Zn = 610

    def bank(d, s):
        for side in (-1, 1):
            for k, (bx, bh) in enumerate(((300, 180), (240, 140), (190, 120), (150, 90))):
                X_ = side * bx
                d.line(P(pu_pts([(X_, 0), (X_ + side * 6, bh)], Zn), s), fill=255, width=int(5 * s))
                # papyrus umbel: a fan of thin rays
                for j in range(13):
                    a = np.pi * (0.12 + 0.76 * j / 12)
                    d.line(P(pu_pts([(X_ + side * 6, bh), (X_ + side * 6 + 46 * np.cos(a), bh + 40 * np.sin(a))], Zn), s), fill=255, width=max(1, int(3 * s)))
            # broad leaves at the foot
            for (lx0, ang, L) in ((330, 2.2, 90), (270, 1.9, 80), (210, 1.2, 70)):
                X_ = side * lx0
                tip = (X_ + side * L * np.cos(ang), L * np.sin(ang))
                d.polygon(P(pu_pts(leaf_pts(X_, 0, tip[0], tip[1], 16, 12), Zn), s), fill=255)
    bm = M(bank)
    img = pu_layer(img, bm, y_fill('2F6B4A'), Zn, seed + 19, sh=0.38, base_y=pu_pt(0, 0, Zn)[1])
    # lotus flowers standing in front of the bank
    def lotus(d, s):
        for side in (-1, 1):
            for (lx0, lh, R) in ((255, 70, 30), (175, 46, 24)):
                X_ = side * lx0
                d.line(P(pu_pts([(X_, 0), (X_, lh)], Zn + 30), s), fill=255, width=int(4 * s))
                for j in range(7):
                    a = np.pi * (0.1 + 0.8 * j / 6)
                    tip = (X_ + R * 1.1 * np.cos(a), lh + R * 1.2 * np.sin(a))
                    d.polygon(P(pu_pts(leaf_pts(X_, lh, tip[0], tip[1], R * 0.32, 10), Zn + 30), s), fill=255)
    lm = M(lotus)
    lcol = y_fill('F29BB5') * (1 + 0.25 * sstep(1290, 1240, y))[..., None]
    img = pu_layer(img, lm, lcol, Zn + 30, seed + 20, sh=0.34, base_y=pu_pt(0, 0, Zn + 30)[1])

    # ---- lamp light from the upper left, a little falloff, grain
    lamp = np.exp(-((x + 200) ** 2 + (y - 300) ** 2) / (2 * 900.0 ** 2))
    img = img * (0.86 + 0.24 * lamp)[..., None]
    return finish(img, vig=0.22, gr=0.012, seed=seed + 21)


# ------------------------------------------------------------------ Saudi: rock art of Hail on a varnished cliff
# Sandstone in beds of cream, apricot, rose and ochre; dark desert varnish where water ran down over the centuries;
# figures pecked through the varnish (camel riders, ibex, dancers holding hands, ostriches) so the paler stone shows.
RK_STONE = ['E6B48E', 'E0A882', 'D99B76', 'E7B992', 'D3916C', 'DEA67E', 'CE8C66', 'E4B08A']


def rk_beds(seed):
    """Colour by bedding plane: bands of different sand, warped a little, with soft boundaries."""
    x, y = grid(H, W)
    r = rng(seed)
    t = y + 46 * (fbm(H, W, 3, 3, seed) - 0.5) + 0.06 * x
    edges = [0.0]
    while edges[-1] < H + 200:
        edges.append(edges[-1] + r.uniform(60, 170))
    cols = [C(RK_STONE[r.integers(0, len(RK_STONE))]) for _ in edges]
    out = np.zeros((H, W, 3), F) + cols[0]
    ledge = np.zeros((H, W), F)
    for i in range(1, len(edges)):
        k = sstep(edges[i] - 16, edges[i] + 16, t)
        out = out * (1 - k[..., None]) + k[..., None] * cols[i]
        ledge += np.exp(-((t - edges[i]) / 2.2) ** 2) * r.uniform(0.4, 1.0)
    return out, ledge, t


def rk_camel(d, s, x0, y0, L, f=1, rider=True, calf=False):
    """A dromedary in profile, pecked as a filled body with stick legs; f = 1 faces right."""
    X = lambda u: x0 + f * u * L  # noqa: E731
    Y = lambda v: y0 - v * L      # noqa: E731
    pts = []
    for t in np.linspace(0, 2 * np.pi, 40):
        bx, by = 0.42 * np.cos(t), 0.62 + 0.15 * np.sin(t)
        if np.sin(t) > 0:
            by += 0.2 * np.exp(-((np.cos(t) + 0.12) / 0.32) ** 2) * np.sin(t)
        pts.append((X(bx), Y(by)))
    d.polygon(P(pts, s), fill=255)
    w = max(1, int(0.075 * L * s))
    neck = bez((X(0.34), Y(0.66)), (X(0.6), Y(0.62)), (X(0.62), Y(0.98)), 14)
    d.line(P(neck, s), fill=255, width=w, joint='curve')
    ellipse(d, s, X(0.67), Y(0.99), 0.085 * L, 0.045 * L, fill=255)
    lw = max(1, int(0.05 * L * s))
    for u, kn in ((-0.3, -0.04), (-0.2, 0.03), (0.2, -0.03), (0.3, 0.04)):
        d.line(P([(X(u), Y(0.52)), (X(u + kn), Y(0.26)), (X(u), Y(0.0))], s), fill=255, width=lw, joint='curve')
    d.line(P([(X(-0.41), Y(0.66)), (X(-0.5), Y(0.42))], s), fill=255, width=max(1, int(0.03 * L * s)))
    if rider:
        d.line(P([(X(-0.02), Y(0.94)), (X(0.0), Y(1.2))], s), fill=255, width=max(1, int(0.05 * L * s)))
        ellipse(d, s, X(0.0), Y(1.27), 0.055 * L, 0.055 * L, fill=255)
        d.line(P([(X(0.0), Y(1.12)), (X(0.14), Y(1.05)), (X(0.22), Y(1.16))], s), fill=255, width=max(1, int(0.035 * L * s)))
        d.line(P([(X(-0.34), Y(0.86)), (X(0.34), Y(1.58))], s), fill=255, width=max(1, int(0.03 * L * s)))
        d.line(P([(X(-0.02), Y(0.95)), (X(0.1), Y(0.82))], s), fill=255, width=max(1, int(0.035 * L * s)))
    if calf:
        rk_camel(d, s, X(0.75), y0, L * 0.45, f, rider=False)


def rk_ibex(d, s, x0, y0, L, f=1, horn=1.0):
    X = lambda u: x0 + f * u * L  # noqa: E731
    Y = lambda v: y0 - v * L      # noqa: E731
    body = [(X(-0.34), Y(0.42)), (X(-0.3), Y(0.6)), (X(0.24), Y(0.62)), (X(0.34), Y(0.56)), (X(0.3), Y(0.4)), (X(-0.3), Y(0.38))]
    d.polygon(P(body, s), fill=255)
    lw = max(1, int(0.05 * L * s))
    for u in (-0.27, -0.18, 0.18, 0.27):
        d.line(P([(X(u), Y(0.42)), (X(u + 0.02), Y(0.0))], s), fill=255, width=lw)
    d.line(P([(X(0.28), Y(0.58)), (X(0.4), Y(0.78))], s), fill=255, width=max(1, int(0.07 * L * s)))
    d.polygon(P([(X(0.36), Y(0.82)), (X(0.52), Y(0.72)), (X(0.38), Y(0.7))], s), fill=255)
    d.line(P([(X(-0.33), Y(0.6)), (X(-0.4), Y(0.72))], s), fill=255, width=max(1, int(0.04 * L * s)))
    # the great ringed horns sweep back over the body in a half circle
    hr = 0.3 * horn
    arc = [(X(0.12 + hr * np.cos(a)), Y(0.84 + hr * np.sin(a))) for a in np.linspace(0.05, np.radians(200), 30)]
    d.line(P(arc, s), fill=255, width=max(1, int(0.06 * L * s)), joint='curve')
    for a in np.linspace(0.35, np.radians(185), 7):
        ellipse(d, s, X(0.12 + hr * np.cos(a)), Y(0.84 + hr * np.sin(a)), 0.042 * L, 0.042 * L, fill=255)


def rk_dancer(d, s, x0, y0, h, arms='up', skirt=False, hands=None):
    """A stick figure dancing: raised arms, or arms out to hold the neighbours' hands."""
    w = max(1, int(0.075 * h * s))
    ellipse(d, s, x0, y0 - 0.9 * h, 0.085 * h, 0.085 * h, fill=255)
    d.line(P([(x0, y0 - 0.8 * h), (x0, y0 - 0.42 * h)], s), fill=255, width=w)
    sh = (x0, y0 - 0.74 * h)
    if arms == 'up':
        for sg in (-1, 1):
            d.line(P([sh, (x0 + sg * 0.2 * h, y0 - 0.7 * h), (x0 + sg * 0.27 * h, y0 - 1.02 * h)], s), fill=255, width=w, joint='curve')
    elif arms == 'hold' and hands:
        for hx, hy in hands:
            mx, my = (sh[0] + hx) / 2, (sh[1] + hy) / 2 + 0.06 * h
            d.line(P([sh, (mx, my), (hx, hy)], s), fill=255, width=w, joint='curve')
    hip = (x0, y0 - 0.42 * h)
    for sg in (-1, 1):
        d.line(P([hip, (x0 + sg * 0.12 * h, y0 - 0.2 * h), (x0 + sg * 0.2 * h, y0)], s), fill=255, width=w, joint='curve')
    if skirt:
        d.polygon(P([(x0 - 0.04 * h, y0 - 0.56 * h), (x0 + 0.04 * h, y0 - 0.56 * h), (x0 + 0.2 * h, y0 - 0.22 * h), (x0 - 0.2 * h, y0 - 0.22 * h)], s), fill=255)


def rk_ostrich(d, s, x0, y0, L, f=1):
    X = lambda u: x0 + f * u * L  # noqa: E731
    Y = lambda v: y0 - v * L      # noqa: E731
    pts = [(X(0.3 * np.cos(t)), Y(0.6 + 0.17 * np.sin(t) + 0.06 * np.sin(t) * (np.cos(t) < 0))) for t in np.linspace(0, 2 * np.pi, 30)]
    d.polygon(P(pts, s), fill=255)
    d.polygon(P([(X(-0.26), Y(0.66)), (X(-0.46), Y(0.78)), (X(-0.4), Y(0.6))], s), fill=255)
    d.line(P(bez((X(0.22), Y(0.68)), (X(0.3), Y(0.9)), (X(0.28), Y(1.2)), 12), s), fill=255, width=max(1, int(0.045 * L * s)), joint='curve')
    ellipse(d, s, X(0.32), Y(1.22), 0.06 * L, 0.035 * L, fill=255)
    for u, k in ((-0.04, 0.06), (0.08, -0.04)):
        d.line(P([(X(u), Y(0.46)), (X(u + k), Y(0.24)), (X(u), Y(0.0))], s), fill=255, width=max(1, int(0.04 * L * s)), joint='curve')


def rk_wusum(d, s, x0, y0, r, kind):
    w = max(1, int(0.22 * r * s))
    if kind == 'ring':
        ellipse(d, s, x0, y0, r, r, outline=255, width=w)
        ellipse(d, s, x0, y0, r * 0.25, r * 0.25, fill=255)
    elif kind == 'ladder':
        d.line(P([(x0 - r * 0.4, y0 - r), (x0 - r * 0.4, y0 + r)], s), fill=255, width=w)
        d.line(P([(x0 + r * 0.4, y0 - r), (x0 + r * 0.4, y0 + r)], s), fill=255, width=w)
        for k in (-0.6, 0.0, 0.6):
            d.line(P([(x0 - r * 0.4, y0 + k * r), (x0 + r * 0.4, y0 + k * r)], s), fill=255, width=w)
    elif kind == 'fork':
        d.line(P([(x0, y0 + r), (x0, y0 - r)], s), fill=255, width=w)
        d.line(P([(x0 - r * 0.6, y0 - r), (x0 - r * 0.6, y0 - r * 0.3), (x0 + r * 0.6, y0 - r * 0.3), (x0 + r * 0.6, y0 - r)], s), fill=255, width=w)
    elif kind == 'sun':
        ellipse(d, s, x0, y0, r * 0.5, r * 0.5, fill=255)
        for k in range(10):
            a = k * np.pi / 5
            d.line(P([(x0 + np.cos(a) * r * 0.7, y0 + np.sin(a) * r * 0.7), (x0 + np.cos(a) * r * 1.1, y0 + np.sin(a) * r * 1.1)], s), fill=255, width=max(1, w - 1))


def rk_peck(mask, seed, density=0.62):
    """Turn a clean figure mask into hammer-stone pecking: a dense field of small pits with a ragged edge."""
    r = rng(seed)
    pits = (r.random((H, W)) < density).astype(F)
    pits = blur(pits, 0.9)
    rag = fbm(H, W, 160, 2, seed + 1) - 0.5
    m = y_clip((blur(mask, 1.2) - 0.32 + 0.9 * rag) * 2.6)
    return y_clip(m * (0.35 + 0.9 * pits)), m


def d_nuqush(seed=101):
    x, y = grid(H, W)
    r = rng(seed)
    col, ledge, t = rk_beds(seed)
    # ---- where the varnish is: heavy over the top and the foot of the face, running down in streaks at the sides;
    # the middle is a broad pale face that flaked away more recently, so it stayed clean (the words go there)
    sn = cv2.resize(fbm(48, W // 3, 6, 3, seed + 7), (W, H), interpolation=cv2.INTER_CUBIC)
    # the clean face: a big flake scar in the middle of the panel, ragged like a coastline
    wx = 110 * (fbm(H, W, 4, 4, seed + 2) - 0.5)
    wy = 110 * (fbm(H, W, 4, 4, seed + 3) - 0.5)
    dse = (np.abs((x + wx - 450) / 372.0) ** 2.6 + np.abs((y + wy - 718) / 420.0) ** 2.6) ** (1 / 2.6)
    f = 1 - dse + 0.3 * (fbm(H, W, 7, 6, seed + 4) - 0.5) + 0.08 * (fbm(H, W, 36, 3, seed + 26) - 0.5)
    # a core the bays never reach, so the words always sit on clean stone
    core = 1 - (np.abs((x - 450) / 318.0) ** 4 + np.abs((y - 716) / 352.0) ** 4) ** 0.25
    f = np.maximum(f, core * 0.6 + 0.004)
    island = sstep(-0.005, 0.005, f)
    # varnish everywhere else, running down in streaks, thicker in some places than others
    streak = sstep(0.5, 0.66, sn) * sstep(0.0, 0.12, -f + 0.1)
    thick = 0.62 + 0.38 * fbm(H, W, 14, 3, seed + 5)
    var = (1 - island) * thick * (0.86 + 0.14 * streak)
    # a ghost of old varnish creeping in from the scar's rim
    var = var + island * 0.18 * sstep(0.08, 0.0, f) * thick
    clean = island
    # ---- relief: shallow erosion texture and two or three open joints in the stained rock
    det = blur(3.6 * fbm(H, W, 30, 4, seed + 6) + 1.0 * fbm(H, W, 120, 2, seed + 8), 1.4)
    det = det * (1 - 0.4 * island)
    hgt = det.copy()
    # ---- petroglyphs, pecked through the varnish
    def top_fig(d, s):
        rk_camel(d, s, 166, 262, 118, 1, rider=True)
        rk_camel(d, s, 330, 250, 112, 1, rider=True)
        rk_camel(d, s, 486, 246, 96, 1, rider=False, calf=True)
        rk_ibex(d, s, 712, 192, 96, -1)
        rk_ibex(d, s, 790, 300, 78, -1, horn=0.9)
        rk_wusum(d, s, 610, 120, 14, 'ring')
        rk_wusum(d, s, 640, 290, 13, 'fork')
        rk_dancer(d, s, 120, 110, 64)
        rk_dancer(d, s, 175, 112, 60, skirt=True)

    def bot_fig(d, s):
        n, x0_, x1_, base, h = 8, 168, 732, 1312, 150
        xs = np.linspace(x0_, x1_, n)
        for i, fx in enumerate(xs):
            hands = []
            if i > 0:
                hands.append(((xs[i - 1] + fx) / 2, base - 0.62 * h))
            if i < n - 1:
                hands.append(((xs[i + 1] + fx) / 2, base - 0.62 * h))
            rk_dancer(d, s, fx, base, h, arms='up' if i in (0, n - 1) else 'hold', skirt=(i % 2 == 1), hands=hands)
        rk_ostrich(d, s, 196, 1478, 92, 1)
        rk_ostrich(d, s, 290, 1490, 80, 1)
        rk_camel(d, s, 610, 1496, 120, -1, rider=False, calf=True)
        rk_ibex(d, s, 455, 1462, 86, 1)
        rk_wusum(d, s, 122, 1404, 16, 'sun')
        rk_wusum(d, s, 760, 1396, 13, 'ring')
        rk_wusum(d, s, 812, 1440, 14, 'ladder')

    figs = y_clip(M(top_fig) + M(bot_fig))
    peck, _ = rk_peck(figs, seed + 10)
    hgt += 1.0 * peck
    # the figures were pecked into the dark skin, so the varnish reaches round each of them
    under = y_clip(blur(cv2.dilate(figs, np.ones((11, 11), np.uint8)), 4) * 1.6)
    var = np.maximum(var, under * (0.75 + 0.25 * thick))
    # ---- light: a low sun from the upper left rakes across the face; the relief only tilts the light a little
    n = normals(hgt, 0.55)
    li = (-0.62, -0.5, 0.6)
    lam = lambert(n, li)
    flat = lambert(np.dstack([np.zeros_like(hgt), np.zeros_like(hgt), np.ones_like(hgt)]), li)
    shade = 1 + 0.75 * (lam - flat)
    broad = 1 + 0.06 * (blur(fbm(H, W, 3, 3, seed + 12), 30) - 0.5) * 2
    # colour: bedded sandstone with its grain, paler across the clean middle; varnish rust-brown to near black
    stone = col * (1 + 0.05 * (fbm(H, W, 40, 3, seed + 13) - 0.5))[..., None]
    gr_ = r.random((H, W)).astype(F)
    stone = stone * (1 + 0.07 * (gr_ - 0.5) + 0.05 * (blur((gr_ > 0.985).astype(F), 0.7) * 3 - 0.1))[..., None]
    mid = clean
    stone = stone + mid[..., None] * (C('F2D0A8') - stone) * 0.5
    # faint bedding lines and cross-beds in the bare stone
    bl = np.sin(t * 0.21 + 3 * (fbm(H, W, 10, 2, seed + 25) - 0.5)) > 0.96
    stone = stone * (1 - 0.035 * blur(bl.astype(F), 0.8))[..., None]
    vst = cv2.resize(fbm(30, W // 2, 8, 3, seed + 24), (W, H), interpolation=cv2.INTER_CUBIC)
    vt = y_clip(0.7 * fbm(H, W, 12, 3, seed + 14) + 0.5 * (vst - 0.5))
    vcol = ramp(vt, [(0, hexc('261009')), (0.35, hexc('421E11')), (0.65, hexc('64321B')), (1, hexc('844624'))])
    vk = y_clip(var * 1.25)
    img = stone * (1 - vk[..., None]) + vcol * vk[..., None]
    # pecked stone shows through: fresh apricot, duller where the varnish is coming back
    pk = ramp(fbm(H, W, 20, 2, seed + 15), [(0, hexc('C88A60')), (0.5, hexc('DDA678')), (1, hexc('EAC092'))])
    pv = peck * y_clip(vk * 1.6)
    img = img * (1 - pv[..., None] * 0.92) + pk * (pv * 0.92)[..., None]
    img = img * shade[..., None] * broad[..., None]
    img = img + (blur(spec(n, li, 20), 1.2) * vk * 0.1)[..., None] * C('FFE6C8')
    # a few spots of orange lichen on the stained rock
    lich = sstep(0.86, 0.9, fbm(H, W, 40, 3, seed + 16)) * sstep(0.2, 0.5, var)
    img = img * (1 - lich[..., None] * 0.35) + lich[..., None] * C('C9852F') * 0.35
    # the scar sits a little lower than the varnished skin: a thin shadow under its upper-left rim, a lit edge lower right
    rim_sh = y_clip(island - shift(island, 5, 5))
    rim_li = y_clip(island - shift(island, -3, -3))
    img = img * (1 - 0.32 * blur(rim_sh, 2.0))[..., None] + (blur(rim_li, 1.2) * 0.12)[..., None] * C('FFE2C0')
    # warm evening light
    sun = np.exp(-((x + 150) ** 2 + (y + 200) ** 2) / (2 * 1100.0 ** 2))
    img = img * (0.86 + 0.26 * sun)[..., None] * C('FFF0DC')
    return finish(img, vig=0.24, gr=0.016, seed=seed + 17)


# ------------------------------------------------------------------ Egyptian: the shadow-play screen
# A linen screen lit from behind by oil lamps. The figures are translucent painted leather pressed against it, so
# their colours glow, their pierced holes shine bright and their cut edges are dark. Rods held a little back from the
# screen are blurred. Everything is worked out as light passing through: screen = lamps x cloth x leather.
KH_RED, KH_SAFF, KH_TEAL, KH_GREEN, KH_INDIGO = (0.95, 0.12, 0.05), (1.0, 0.62, 0.06), (0.05, 0.52, 0.62), (0.13, 0.56, 0.12), (0.2, 0.14, 0.6)


class Leather:
    """Accumulates translucent leather pieces as a transmission map (1 = clear screen)."""

    def __init__(self, seed):
        self.T = np.ones((H, W, 3), F)
        self._u, self._v = grid(H, W)
        self.mott = 0.5 + 0.75 * fbm(H, W, 14, 3, seed) + 0.18 * (fbm(H, W, 70, 2, seed + 1) - 0.5)
        vein = 1 - np.abs(fbm(H, W, 9, 4, seed + 2) - 0.5) * 2
        self.mott = self.mott * (1 - 0.35 * sstep(0.86, 0.97, vein))

    def piece(self, mask, tint, k=0.78, outline=3.5, holes=None, lines=None, blur_s=0.0, edge_holes=False, inset=True):
        tint = np.array(tint, F) * k
        t = np.ones((H, W, 3), F) * (1 - mask[..., None]) + mask[..., None] * tint[None, None, :] * self.mott[..., None]
        if lines is not None:
            t = t * (1 - 0.6 * lines * mask)[..., None]
        if inset and outline:
            r1 = cv2.erode(mask, np.ones((13, 13), np.uint8))
            r2 = cv2.erode(mask, np.ones((16, 16), np.uint8))
            t = t * (1 - 0.55 * blur(y_clip(r1 - r2), 0.6))[..., None]
        if outline:
            o = int(round(outline))
            e = y_clip(mask - cv2.erode(mask, np.ones((o * 2 + 1,) * 2, np.uint8)))
            t = t * (1 - 0.9 * e)[..., None] + (e * 0.05)[..., None] * np.array((0.6, 0.25, 0.06), F)
        if holes is not None:
            hm = holes * mask
            t = t * (1 - hm[..., None]) + hm[..., None] * 1.0
        if edge_holes:
            ring = y_clip(cv2.erode(mask, np.ones((21, 21), np.uint8)) - cv2.erode(mask, np.ones((23, 23), np.uint8)))
            dots = (np.sin(self._u * 0.55) * np.sin(self._v * 0.55) > 0.5).astype(F)
            eh = y_clip(blur(ring * dots, 0.8) * 2.4) * mask
            t = t * (1 - eh[..., None]) + eh[..., None] * 1.0
        if blur_s:
            t = blur(t, blur_s)
            mask = blur(mask, blur_s)
        self.T = self.T * (1 - mask[..., None]) + self.T * t * mask[..., None]

    def dark(self, mask, k=0.9, blur_s=0.0):
        m = blur(mask, blur_s) if blur_s else mask
        self.T = self.T * (1 - k * m)[..., None]


def kh_cuts(fn, ss=3):
    """Cut-out lines and shapes (bright where the leather is pierced)."""
    return M(fn, ss)


def kh_holes(pts, r, ss=3):
    def fn(d, s):
        for (hx, hy) in pts:
            ellipse(d, s, hx, hy, r, r, fill=255)
    return M(fn, ss)


def kh_band(pts, widths):
    """Polygon around a polyline with the given half-widths."""
    p, t_, n_, _ = path_frame(pts)
    L = len(p)
    return [tuple(p[i] + n_[i] * widths[i]) for i in range(L)] + [tuple(p[i] - n_[i] * widths[i]) for i in range(L)][::-1]


def kh_peacock(f, x0, y0, S, tail_to):
    """Masks for one peacock standing at (x0, y0), facing right if f = 1; its train sweeps down to tail_to."""
    X = lambda u: x0 + f * u * S  # noqa: E731
    Y = lambda v: y0 + v * S      # noqa: E731
    out = {}
    tx, ty = tail_to

    def body(d, s):
        pts = []
        for t in np.linspace(0, 2 * np.pi, 60):
            u, v = 0.34 * np.cos(t), -0.5 + 0.24 * np.sin(t)
            if np.cos(t) < 0:
                u = u * (1 + 0.35 * (-np.cos(t)) ** 2)
                v = v + 0.08 * (-np.cos(t)) ** 2
            pts.append((X(u), Y(v)))
        d.polygon(P(pts, s), fill=255)
        neck = bez3((X(0.2), Y(-0.62)), (X(0.4), Y(-0.8)), (X(0.22), Y(-1.12)), (X(0.36), Y(-1.32)), 30)
        d.polygon(P(kh_band(neck, [0.12 * S * (1 - 0.5 * i / 30) for i in range(30)]), s), fill=255)
        ellipse(d, s, X(0.39), Y(-1.35), 0.08 * S, 0.068 * S, fill=255)
        d.polygon(P([(X(0.45), Y(-1.38)), (X(0.58), Y(-1.33)), (X(0.45), Y(-1.31))], s), fill=255)
    out['body'] = M(body)

    def crest(d, s):
        for (cu, cv) in ((0.3, -1.62), (0.38, -1.67), (0.46, -1.62)):
            d.line(P([(X(0.38), Y(-1.4)), (X(cu), Y(cv))], s), fill=255, width=max(1, int(0.02 * S * s)))
            ellipse(d, s, X(cu), Y(cv), 0.036 * S, 0.036 * S, fill=255)
    out['crest'] = M(crest)

    def wing(d, s):
        top = bez((X(0.16), Y(-0.64)), (X(-0.1), Y(-0.8)), (X(-0.5), Y(-0.56)), 20)
        bot = bez((X(-0.5), Y(-0.56)), (X(-0.16), Y(-0.4)), (X(0.16), Y(-0.55)), 20)
        d.polygon(P(top + bot[1:], s), fill=255)
    out['wing'] = M(wing)
    # the train: long feathers from the rump sweeping down to tail_to, spreading a little, each ending in an eye
    base = (X(-0.46), Y(-0.48))
    feathers = []
    for k in range(5):
        off = (k - 2) * 0.13 * S
        mid = ((base[0] + tx) / 2 - f * 0.25 * S + off * 0.6, (base[1] + ty) / 2 + 0.35 * S + off * 0.3)
        end = (tx + off * 0.9, ty + off * 0.5 * f)
        feathers.append(bez(base, mid, end, 26))

    def train(d, s):
        for fe in feathers:
            L = len(fe)
            d.polygon(P(kh_band(fe, [0.012 * S + 0.07 * S * np.sin(np.pi * min(1, (i + 2) / L)) ** 0.6 for i in range(L)]), s), fill=255)
            ex, ey = fe[-1]
            ellipse(d, s, ex, ey, 0.13 * S, 0.11 * S, fill=255)
    out['train'] = M(train)

    def eyes(d, s):
        for fe in feathers:
            ellipse(d, s, fe[-1][0], fe[-1][1], 0.085 * S, 0.072 * S, fill=255)
    out['eyes'] = M(eyes)

    def eyec(d, s):
        for fe in feathers:
            ellipse(d, s, fe[-1][0], fe[-1][1], 0.042 * S, 0.036 * S, fill=255)
    out['eyec'] = M(eyec)

    def legs(d, s):
        for u in (-0.04, 0.1):
            d.line(P([(X(u), Y(-0.3)), (X(u + 0.03), Y(-0.14)), (X(u - 0.01), Y(0.0))], s), fill=255, width=max(1, int(0.03 * S * s)))
            d.line(P([(X(u - 0.04), Y(0.0)), (X(u + 0.1), Y(0.0))], s), fill=255, width=max(1, int(0.024 * S * s)))
    out['legs'] = M(legs)
    hb = []
    for i in range(7):
        for j in range(4):
            u = -0.28 + i * 0.075 + (j % 2) * 0.037
            v = -0.6 + j * 0.06
            if (u / 0.32) ** 2 + ((v + 0.5) / 0.2) ** 2 < 0.85:
                hb.append((X(u), Y(v)))
    for fe in feathers:
        for t in np.linspace(0.2, 0.8, 7):
            hb.append(fe[int(t * (len(fe) - 1))])
        hb.append(fe[-1])
    for t in np.linspace(0.15, 0.9, 6):
        nk = bez3((X(0.2), Y(-0.62)), (X(0.4), Y(-0.8)), (X(0.22), Y(-1.12)), (X(0.36), Y(-1.32)), 30)
        hb.append(nk[int(t * 29)])
    out['holes'] = kh_holes(hb, 0.017 * S)

    def barbs(d, s):
        for fe in feathers:
            p, t_, n_, _ = path_frame(fe)
            for i in range(3, len(p) - 3, 2):
                for sg in (-1, 1):
                    q = p[i] + n_[i] * sg * 0.06 * S + t_[i] * 0.04 * S
                    d.line(P([tuple(p[i]), tuple(q)], s), fill=255, width=max(1, int(1.3 * s)))
        for i in range(5):
            t = (i + 0.5) / 5
            cu, cv = 0.1 - 0.54 * t, -0.56 - 0.03 * np.sin(t * np.pi)
            ellipse(d, s, X(cu), Y(cv), 0.06 * S, 0.05 * S, outline=255, width=max(1, int(1.4 * s)))
    out['lines'] = M(barbs)

    def body_cuts(d, s):
        for j in range(4):
            for i in range(8):
                u = -0.3 + i * 0.07 + (j % 2) * 0.035
                v = -0.64 + j * 0.06
                if (u / 0.3) ** 2 + ((v + 0.5) / 0.19) ** 2 < 0.8:
                    r = 0.026 * S
                    d.arc([(X(u) - r) * s, (Y(v) - r) * s, (X(u) + r) * s, (Y(v) + r) * s], 15, 165, fill=255, width=max(1, int(1.6 * s)))
        nk = bez3((X(0.2), Y(-0.62)), (X(0.4), Y(-0.8)), (X(0.22), Y(-1.12)), (X(0.36), Y(-1.32)), 30)
        for t in np.linspace(0.12, 0.88, 7):
            hx, hy = nk[int(t * 29)]
            d.polygon(P([(hx - 0.022 * S, hy - 0.01 * S), (hx + 0.022 * S, hy - 0.01 * S), (hx, hy + 0.04 * S)], s), fill=255)
            ellipse(d, s, hx, hy - 0.012 * S, 0.022 * S, 0.02 * S, fill=255)
        ellipse(d, s, X(0.41), Y(-1.37), 0.018 * S, 0.018 * S, fill=255)
    out['body_cuts'] = M(body_cuts)

    def train_cuts(d, s):
        for fe in feathers:
            L = len(fe)
            d.line(P(fe[3:int(L * 0.8)], s), fill=255, width=max(1, int(1.5 * s)), joint='curve')
            p, t_, n_, _ = path_frame(fe)
            for i in range(5, int(L * 0.8), 3):
                for sg in (-1, 1):
                    q = p[i] + n_[i] * sg * 0.045 * S
                    ellipse(d, s, q[0], q[1], 0.011 * S, 0.011 * S, fill=255)
            ex, ey = fe[-1]
            ellipse(d, s, ex, ey, 0.012 * S, 0.012 * S, fill=255)
    out['train_cuts'] = M(train_cuts)

    def wing_cuts(d, s):
        for k in range(4):
            q = 0.15 + 0.2 * k
            pts = bez((X(0.12 - 0.1 * q), Y(-0.62 + 0.02 * q)), (X(-0.12 - 0.2 * q), Y(-0.7 + 0.1 * q)), (X(-0.42 + 0.05 * q), Y(-0.58 + 0.01 * q)), 14)
            d.line(P(pts, s), fill=255, width=max(1, int(1.5 * s)), joint='curve')
    out['wing_cuts'] = M(wing_cuts)
    out['rod'] = (X(-0.05), Y(-0.45))
    return out


def kh_tree(cx, ybase, S):
    """The tree of life: an urn, a trunk and branches curling out into tulips and pomegranates."""
    out = {}
    uh = 0.5 * S

    def urn_pts():
        side = []
        for t in np.linspace(0, 1, 40):
            v = ybase - t * uh
            w = 0.2 + 0.17 * np.sin(np.pi * min(1, t * 1.2)) - 0.1 * sstep(0.72, 0.9, t) + 0.05 * sstep(0.9, 1.0, t)
            side.append((cx + w * S, v))
        return side + [(2 * cx - px, py) for (px, py) in side[::-1]]

    def urn(d, s):
        d.polygon(P(urn_pts(), s), fill=255)
        d.rectangle([(cx - 0.24 * S) * s, (ybase - 0.035 * S) * s, (cx + 0.24 * S) * s, (ybase + 0.03 * S) * s], fill=255)
    out['urn'] = M(urn)
    top = ybase - uh
    tiers = ((0.3, 0.34, 0.0), (0.58, 0.42, 0.0), (0.84, 0.28, 0.0))
    trunk_pts = bez3((cx, top + 4), (cx - 0.04 * S, top - 0.36 * S), (cx + 0.04 * S, top - 0.7 * S), (cx, top - 1.0 * S), 40)
    branches = []
    for (yy, reach, curl) in tiers:
        for sg in (-1, 1):
            b0 = (cx, top - yy * S)
            b1 = (cx + sg * reach * 0.6 * S, top - (yy + 0.0) * S)
            b2 = (cx + sg * reach * S, top - (yy + 0.2) * S)
            br = bez(b0, b1, b2, 20)
            branches.append((br, [br[-1]], sg, yy, reach))

    def trunk(d, s):
        d.polygon(P(kh_band(trunk_pts, [0.04 * S * (1 - 0.45 * i / 40) for i in range(40)]), s), fill=255)
        for br, sp, sg, yy, reach in branches:
            pts = br + sp[1:]
            L = len(pts)
            d.polygon(P(kh_band(pts, [0.024 * S * (1 - 0.7 * i / L) + 0.7 for i in range(L)]), s), fill=255)
    out['trunk'] = M(trunk)
    leaves, tulips, poms = [], [], []
    for k, (br, sp, sg, yy, reach) in enumerate(branches):
        mx, my = br[10]
        leaves.append((mx, my, mx + sg * 0.05 * S, my - 0.16 * S))
        if yy < 0.4:
            leaves.append((mx, my, mx + sg * 0.12 * S, my + 0.07 * S))
        fx, fy = br[-1]
        (tulips if (k // 2) % 2 == 0 else poms).append((fx, fy - 0.06 * S))
    tulips.append((cx, top - 1.06 * S))

    def leaf(d, s):
        for (a, b, c_, e) in leaves:
            d.polygon(P(leaf_pts(a, b, c_, e, 0.045 * S, 12), s), fill=255)
    out['leaves'] = M(leaf)

    def tul(d, s):
        for (fx, fy) in tulips:
            r = 0.1 * S
            pts = [(fx - r, fy - r * 0.2), (fx - r * 0.55, fy - r * 1.25), (fx - r * 0.2, fy - r * 0.55), (fx, fy - r * 1.45), (fx + r * 0.2, fy - r * 0.55), (fx + r * 0.55, fy - r * 1.25), (fx + r, fy - r * 0.2)]
            pts += [(fx + r * np.cos(t), fy - r * 0.2 + r * 0.9 * np.sin(t)) for t in np.linspace(0, np.pi, 16)]
            d.polygon(P(pts, s), fill=255)
            d.line(P([(fx, fy + r * 0.6), (fx, fy + r * 0.9)], s), fill=255, width=max(1, int(0.022 * S * s)))
    out['tulips'] = M(tul)

    def pom(d, s):
        for (fx, fy) in poms:
            r = 0.085 * S
            ellipse(d, s, fx, fy, r, r * 0.95, fill=255)
            d.polygon(P([(fx - r * 0.45, fy - r * 0.8), (fx - r * 0.3, fy - r * 1.35), (fx, fy - r * 0.95), (fx + r * 0.3, fy - r * 1.35), (fx + r * 0.45, fy - r * 0.8)], s), fill=255)
            d.line(P([(fx, fy + r * 0.8), (fx, fy + r * 1.0)], s), fill=255, width=max(1, int(0.022 * S * s)))
    out['poms'] = M(pom)
    hs = []
    for t in np.linspace(0.14, 0.86, 6):
        w = 0.2 + 0.17 * np.sin(np.pi * min(1, t * 1.2)) - 0.1 * sstep(0.72, 0.9, t)
        for q in (-0.6, -0.2, 0.2, 0.6):
            hs.append((cx + q * w * S, ybase - t * uh))
    for (fx, fy) in poms:
        for a in np.linspace(0, 2 * np.pi, 7)[:-1]:
            hs.append((fx + 0.045 * S * np.cos(a), fy + 0.045 * S * np.sin(a)))
        hs.append((fx, fy))
    for (fx, fy) in tulips:
        hs += [(fx - 0.04 * S, fy - 0.02 * S), (fx + 0.04 * S, fy - 0.02 * S), (fx, fy - 0.06 * S)]
    out['holes'] = kh_holes(hs, 0.012 * S)

    def bands(d, s):
        for t in (0.18, 0.5, 0.8):
            yy = ybase - t * uh
            w = 0.2 + 0.17 * np.sin(np.pi * min(1, t * 1.2)) - 0.1 * sstep(0.72, 0.9, t)
            d.line(P([(cx - w * S, yy), (cx + w * S, yy)], s), fill=255, width=max(1, int(0.026 * S * s)))
    out['bands'] = M(bands)

    def tree_cuts(d, s):
        # rosettes round the belly of the urn and teardrops on its shoulder
        for k in range(5):
            rx = cx + (k - 2) * 0.12 * S
            ry = ybase - 0.3 * uh
            for a in np.linspace(0, 2 * np.pi, 9)[:-1]:
                ellipse(d, s, rx + 0.03 * S * np.cos(a), ry + 0.03 * S * np.sin(a), 0.009 * S, 0.009 * S, fill=255)
            ellipse(d, s, rx, ry, 0.011 * S, 0.011 * S, fill=255)
        for k in range(7):
            tx_ = cx + (k - 3) * 0.075 * S
            ty_ = ybase - 0.7 * uh
            d.polygon(P([(tx_ - 0.014 * S, ty_), (tx_ + 0.014 * S, ty_), (tx_, ty_ + 0.05 * S)], s), fill=255)
            ellipse(d, s, tx_, ty_, 0.014 * S, 0.014 * S, fill=255)
        for (fx, fy) in tulips:
            d.line(P([(fx, fy - 0.1 * S), (fx, fy + 0.03 * S)], s), fill=255, width=max(1, int(1.6 * s)))
        for (a, b, c_, e) in leaves:
            d.line(P([(a + (c_ - a) * 0.15, b + (e - b) * 0.15), (a + (c_ - a) * 0.8, b + (e - b) * 0.8)], s), fill=255, width=max(1, int(1.3 * s)))
    out['cuts'] = M(tree_cuts)
    return out


def d_khayal(seed=111):
    x, y = grid(H, W)
    r = rng(seed)
    # ---- the lamps behind the screen: a broad glow behind the middle, brighter low down where the oil lamps stand;
    # the light is creamy where it is strong and turns amber as it falls away toward the frame
    Lt = 0.26 + 0.92 * np.exp(-((x - 450) ** 2 / (2 * 390.0 ** 2) + (y - 800) ** 2 / (2 * 620.0 ** 2)))
    Lt = Lt + 0.34 * np.exp(-((x - 450) ** 2 / (2 * 300.0 ** 2) + (y - 1420) ** 2 / (2 * 240.0 ** 2)))
    Lt = Lt * (1 + 0.05 * (fbm(H, W, 3, 2, seed + 9) - 0.5))
    lcol = np.array((1.0, 0.58, 0.22), F)[None, None, :] * (1 - sstep(0.3, 1.1, Lt)[..., None]) + np.array((1.0, 0.93, 0.78), F)[None, None, :] * sstep(0.3, 1.1, Lt)[..., None]
    # ---- the cloth: fine linen with slubs and a few soft sags where it hangs
    weave = 1 - 0.06 * (0.5 + 0.5 * np.sin(x * np.pi / 1.7)) * (0.5 + 0.5 * np.sin(y * np.pi / 1.7))
    slub = 1 - 0.05 * (fbm(H, W, 120, 2, seed + 1) - 0.5) - 0.05 * (cv2.resize(fbm(H // 8, 30, 40, 2, seed + 2), (W, H)) - 0.5)
    sag = 1 - 0.07 * (0.5 + 0.5 * np.sin(y * 0.011 + 2.0 * fbm(H, W, 3, 2, seed + 3))) * sstep(160, 520, np.abs(x - 450))
    cloth = np.array((1.0, 0.95, 0.86), F)[None, None, :] * (weave * slub * sag)[..., None]
    lea = Leather(seed + 4)
    # ---- the valance across the top: crimson leather pierced with a lattice, and a saffron scalloped hem with drops
    n = 9

    def val(d, s):
        pts = [(-10, -10), (910, -10), (910, 70)]
        for k in range(n, 0, -1):
            xa = k * 900 / n
            for t in np.linspace(0, 1, 14)[1:]:
                pts.append((xa - t * 900 / n, 70 + 26 * np.sin(np.pi * t)))
        pts.append((-10, 70))
        d.polygon(P(pts, s), fill=255)
    vh = []
    for i in range(31):
        for j in range(2):
            vh.append((14 + i * 29.5 + (j % 2) * 14.7, 24 + j * 24))
    for k in range(n):
        vh.append((k * 900 / n + 450 / n, 78))

    def hem(d, s):
        for k in range(n):
            xa = k * 900 / n
            pts = [(xa + t * 900 / n, 70 + 26 * np.sin(np.pi * t)) for t in np.linspace(0, 1, 16)]
            d.line(P(pts, s), fill=255, width=int(8 * s))
            ex, ey = xa + 450 / n, 96
            d.line(P([(ex, ey), (ex, ey + 20)], s), fill=255, width=int(2 * s))
            d.polygon(P([(ex - 6, ey + 18), (ex, ey + 12), (ex + 6, ey + 18), (ex, ey + 36)], s), fill=255)
    lea.piece(M(val), KH_RED, k=0.72, outline=3.0, holes=kh_holes(vh, 3.2), edge_holes=False)
    lea.piece(M(hem), KH_SAFF, k=0.9, outline=2.0, inset=False)
    # ---- the tree of life between the birds
    tr = kh_tree(450, 1512, 300)
    lea.piece(tr['trunk'], (0.5, 0.26, 0.1), k=0.85, outline=2.5, inset=False)
    lea.piece(y_clip(tr['leaves'] - tr['trunk']), KH_GREEN, k=0.95, outline=2.5, holes=tr['cuts'], inset=False)
    lea.piece(tr['tulips'], KH_RED, k=0.95, outline=2.5, holes=tr['cuts'], inset=False)
    lea.piece(tr['poms'], KH_RED, k=0.85, outline=2.5, holes=tr['holes'], inset=False)
    lea.piece(tr['urn'], KH_SAFF, k=0.86, outline=3.5, holes=y_clip(tr['cuts'] + tr['holes'] * 0), lines=tr['bands'], edge_holes=True)
    # ---- the two peacocks, facing each other across the tree, their trains sweeping to the bottom corners
    rods = []
    for f, px, tail in ((1, 198, (122, 1534)), (-1, 702, (778, 1534))):
        pc = kh_peacock(f, px, 1424, 176, tail)
        lea.piece(y_clip(pc['train'] - pc['eyes']), KH_GREEN, k=0.92, outline=3.0, holes=pc['train_cuts'], lines=pc['lines'] * 0.6, inset=False)
        lea.piece(y_clip(pc['eyes'] - pc['eyec']), KH_SAFF, k=0.95, outline=2.0, inset=False)
        lea.piece(pc['eyec'], KH_INDIGO, k=0.9, outline=0, holes=pc['train_cuts'], inset=False)
        lea.piece(y_clip(pc['body'] - pc['wing']), KH_TEAL, k=0.95, outline=3.0, holes=pc['body_cuts'])
        lea.piece(pc['wing'], (1.0, 0.4, 0.1), k=0.92, outline=2.5, holes=pc['wing_cuts'], inset=False)
        lea.piece(pc['crest'], KH_SAFF, k=0.9, outline=1.0, inset=False)
        lea.dark(pc['legs'], 0.85)
        rods.append(pc['rod'])
    # ---- the rods that hold them, a little back from the screen so their shadows are soft
    def rodf(d, s):
        for (ax, ay), bx in zip(rods + [(450, 1420)], (236, 664, 456)):
            d.line(P([(ax, ay), (bx, 1650)], s), fill=255, width=int(6 * s))
    lea.dark(M(rodf), 0.62, blur_s=4.0)
    # ---- light through cloth and leather, then a soft tone curve so the brightest parts go to warm white
    lum = Lt[..., None] * lcol * cloth * lea.T
    k_ = 1.6
    img = (1 - np.exp(-k_ * lum)) / (1 - np.exp(-k_ * 1.15))
    # bloom: the brightest light (the pierced holes, the middle of the screen) spills a little over dark edges
    hi = np.clip(img - 0.8, 0, 1)
    img = img + blur(hi, 5) * 0.35 + blur(hi, 18) * 0.2
    # ---- the dark wooden frame round the screen, and its shadow on the cloth
    fr = 1 - sstep(10, 28, x) * sstep(10, 28, W - x) * sstep(2, 12, y) * sstep(8, 24, H - y)
    img = img * (1 - 0.4 * blur(fr, 30))[..., None]
    wood = y_fill('2A160E') * (1 + 0.15 * (fbm(H, W, 30, 3, seed + 5) - 0.5))[..., None]
    img = comp(img, wood, fr)
    return finish(np.clip(img, 0, 1), vig=0.12, gr=0.014, seed=seed + 6)
