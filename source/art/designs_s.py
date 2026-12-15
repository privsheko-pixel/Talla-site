"""Invitation backgrounds, part S: a carved gypsum wall with a fanlight of coloured glass in an old Kuwaiti house
(henna night, katb), an old Egyptian newspaper beside a glass of tea (engagement, graduation), and a whirling tannoura
under the lanterns (Egyptian; henna night, gatherings)."""
import numpy as np
import cv2
from kit import *  # noqa: F401,F403
from kit import shadow, shift, H, W, C, F, P, M, foil, ellipse, line, bez, bez3, finish, fbm, blur, grain, comp, grid, rng, hexc, ramp, norm01, normals, draw_mask, vgrad, pointed_arch
from designs_g import sstep
from designs_j import unit3
from designs_l import blur_xy

# ------------------------------------------------------------------ Kuwaiti: chip-carved white gypsum, a fanlight of coloured glass and its light falling across the wall
K = 2                      # the wall is modelled at twice the card's size so the carving stays crisp
HK, WK = H * K, W * K
SUN = unit3((-0.62, -0.55, 0.56))


def MK(fn):
    """Mask at the wall's resolution from a drawing function in card coordinates."""
    return draw_mask(HK, WK, lambda d, s: fn(d, s * K), 2)


def chip(m, slope=0.62, deepest=9.0):
    """Chip carving: inside the mask the surface falls away from every edge to a V, like a knife cut."""
    dt = cv2.distanceTransform((m > 0.5).astype(np.uint8), cv2.DIST_L2, 5).astype(F)
    return -np.minimum(dt * slope, deepest)


def raised(m, height, width):
    """A moulding: rises from the mask's edge over `width` px with a rounded shoulder."""
    dt = cv2.distanceTransform((m > 0.5).astype(np.uint8), cv2.DIST_L2, 5).astype(F)
    t = np.clip(dt / max(1e-3, width), 0, 1)
    return height * np.sqrt(np.clip(1 - (1 - t) ** 2, 0, 1))


def cast_shadow(h, light, reach=34, soft=2.2):
    """Shadows thrown by a height field under a raking light (0 lit .. 1 in shadow)."""
    lx, ly, lz = light
    n = float(np.hypot(lx, ly))
    ux, uy, rise = lx / n, ly / n, lz / n
    out = np.zeros_like(h)
    for t in np.arange(1.0, reach, 1.0):
        T = np.float32([[1, 0, -ux * t], [0, 1, -uy * t]])
        up = cv2.warpAffine(h, T, (h.shape[1], h.shape[0]), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        out = np.maximum(out, np.clip((up - h - rise * t) / soft, 0, 1))
    return out


def vesica(ax, ay, bx, by, k=0.5, n=14):
    """Compass petal between two points: two arcs meeting in points (k = half width over length)."""
    L = np.hypot(bx - ax, by - ay)
    ux, uy = (bx - ax) / L, (by - ay) / L
    nx, ny = -uy, ux
    ts = np.linspace(0, 1, n)
    w = L * k * 4 * ts * (1 - ts) * 0.5
    one = [(ax + ux * L * t + nx * q, ay + uy * L * t + ny * q) for t, q in zip(ts, w)]
    two = [(ax + ux * L * t - nx * q, ay + uy * L * t - ny * q) for t, q in zip(ts, w)]
    return one + two[::-1]


def hexafoil(cx, cy, r, rot=0.0, inset=0.1, k=0.5):
    """Six compass petals in a circle of radius r."""
    out = []
    for i in range(6):
        a = rot + i * np.pi / 3
        out.append(vesica(cx + np.cos(a) * r * inset, cy + np.sin(a) * r * inset, cx + np.cos(a) * r * 0.94, cy + np.sin(a) * r * 0.94, k))
    return out


GLASS = {'b': '#1746B4', 'r': '#BC1236', 'a': '#EA8C16', 'g': '#128552', 't': '#1C93B0', 'c': '#FFE6B8'}


def fan_panes(cx, cy, R):
    """The fanlight's panes in card coordinates: [(polygon, glass key)], a half rosette of compass work."""
    panes = []
    pol = lambda r, a: (cx + r * np.cos(a), cy - r * np.sin(a))
    # the eye: half a disc, then a ring of seven small drops
    eye = [pol(R * 0.115, a) for a in np.linspace(0.0, np.pi, 24)]
    panes.append((eye, 'a'))
    for i in range(7):
        a = np.pi * (i + 0.5) / 7
        p0, p1 = pol(R * 0.155, a), pol(R * 0.262, a)
        panes.append((vesica(*p0, *p1, k=0.62), 't' if i % 2 else 'c'))
    # nine tall lancets
    n = 9
    for i in range(n):
        a = np.pi * (i + 0.5) / n
        half = np.pi / n * 0.39
        pts = [pol(R * 0.30, a)]
        for t in np.linspace(0, 1, 18):
            r_ = R * (0.30 + 0.30 * t)
            pts.append(pol(r_, a - half * np.sin(t * np.pi / 2) ** 0.9 * (0.30 / (0.30 + 0.30 * t) + 0.42)))
        for t in np.linspace(0, 1, 12):
            pts.append(pol(R * (0.60 + 0.085 * t), a - half * 0.92 * np.cos(t * np.pi / 2) ** 0.8))
        left = []
        for t in np.linspace(0, 1, 12):
            left.append(pol(R * (0.60 + 0.085 * t), a + half * 0.92 * np.cos(t * np.pi / 2) ** 0.8))
        for t in np.linspace(1, 0, 18):
            pass
        back = []
        for t in np.linspace(0, 1, 18):
            r_ = R * (0.30 + 0.30 * t)
            back.append(pol(r_, a + half * np.sin(t * np.pi / 2) ** 0.9 * (0.30 / (0.30 + 0.30 * t) + 0.42)))
        pts += left[::-1] + back[::-1]
        panes.append((pts, 'b' if i % 2 == 0 else 'r'))
    # drops between the lancets' tips
    for i in range(n - 1):
        a = np.pi * (i + 1) / n
        panes.append((vesica(*pol(R * 0.545, a), *pol(R * 0.70, a), k=0.42), 'g'))
    # the rim: a chain of roundels with little spandrel panes either side
    m = 13
    rr = R * 0.84
    q = R * 0.078
    for i in range(m):
        a = np.pi * (i + 0.5) / m
        c = pol(rr, a)
        panes.append(([(c[0] + q * np.cos(t), c[1] + q * np.sin(t)) for t in np.linspace(0, 2 * np.pi, 30, endpoint=False)], 'a' if i % 2 == 0 else 't'))
    for i in range(m - 1):
        a = np.pi * (i + 1) / m
        for (r0, sg) in ((0.918, 1), (0.762, -1)):
            b0, b1 = pol(R * r0, a - 0.052), pol(R * r0, a + 0.052)
            tip = pol(R * (r0 - sg * 0.052), a)
            panes.append(([b0, b1, tip], 'r' if sg > 0 else 'b'))
    return panes


def pane_layer(panes, h, w, scale, seed, jit=0.16):
    """All the panes painted into one RGB layer, every piece of glass a slightly different depth of its colour."""
    from PIL import Image, ImageDraw
    r = rng(seed)
    ss = 2
    im = Image.new('RGB', (w * ss, h * ss), (0, 0, 0))
    d = ImageDraw.Draw(im)
    for p, g in panes:
        c = np.clip(C(GLASS[g]) * (1 + jit * (r.random() - 0.5) * 2) + 0.02 * (r.random(3) - 0.5), 0, 1)
        d.polygon([(x * scale * ss, y * scale * ss) for x, y in p], fill=tuple(int(v * 255) for v in c))
    return np.asarray(im.resize((w, h), Image.LANCZOS)).astype(F) / 255


def d_baytoud():
    X, Y = grid(HK, WK)
    X, Y = X / K, Y / K
    cx, cy, R = 450.0, 428.0, 268.0
    px0, px1, py0, py1 = 84.0, 816.0, 62.0, 428.0          # the carved panel around the fanlight

    # ---- height of the wall, in px of the model: hand-trowelled plaster first
    hgt = (fbm(HK, WK, 4, 4, 5501) - 0.5) * 7.0 + (fbm(HK, WK, 60, 3, 5502) - 0.5) * 0.7
    kern = np.zeros((61, 61), F)
    cv2.line(kern, (0, 40), (60, 20), 1.0, 1)
    strokes = cv2.filter2D(fbm(HK, WK, 60, 2, 5503), -1, kern / kern.sum())
    hgt = hgt + (norm01(strokes) - 0.5) * 0.8

    rect = lambda x0, y0, x1, y1, r=0: MK(lambda d, s: d.rounded_rectangle([x0 * s, y0 * s, x1 * s - 1, y1 * s - 1], radius=r * s, fill=255))
    ringr = lambda x0, y0, x1, y1, w, r=0: MK(lambda d, s: d.rounded_rectangle([x0 * s, y0 * s, x1 * s - 1, y1 * s - 1], radius=r * s, outline=255, width=max(1, int(w * s))))

    # ---- the panel: a plain moulding, then compass petals over the whole ground above the arch
    arch_o = MK(lambda d, s: (ellipse(d, s, cx, cy, R + 52, R + 52, fill=255), d.rectangle([0, cy * s, W * s, H * s], fill=0)))
    arch_i = MK(lambda d, s: (ellipse(d, s, cx, cy, R + 4, R + 4, fill=255), d.rectangle([0, cy * s, W * s, H * s], fill=0)))
    ground = rect(px0 + 16, py0 + 16, px1 - 16, py1) * (1 - arch_o)
    r0 = 33.0
    pet = []
    rows = int((py1 - py0) / (r0 * np.sqrt(3) / 2)) + 3
    for j in range(-1, rows):
        for i in range(-1, int((px1 - px0) / r0) + 3):
            x = 450 + (i - 12) * r0 + (j % 2) * r0 / 2
            y = py0 + 8 + j * r0 * np.sqrt(3) / 2
            for a in (0.0, np.pi / 3, 2 * np.pi / 3):
                pet.append(vesica(x + np.cos(a) * 2.4, y + np.sin(a) * 2.4, x + np.cos(a) * (r0 - 2.4), y + np.sin(a) * (r0 - 2.4), 0.5, 10))
    lattice = MK(lambda d, s: [d.polygon(P(p, s), fill=255) for p in pet]) * ground
    hgt = hgt + chip(lattice, 0.7, 7.0)
    for m, hh, wd in ((ringr(px0, py0, px1, 1660, 9), 7.0, 9.0), (ringr(px0 + 13, py0 + 13, px1 - 13, 1660, 2.4), 3.0, 2.4)):
        hgt = hgt + raised(m * (Y < py1 + 1), hh, wd)

    # ---- the archivolt: gadroons cut round the fanlight between two fillets
    band = np.clip(arch_o - arch_i, 0, 1)
    gad = []
    ng = 45
    for i in range(ng):
        a = np.pi * (i + 0.5) / ng
        p = lambda r_: (cx + r_ * np.cos(a), cy - r_ * np.sin(a))
        gad.append(vesica(*p(R + 13), *p(R + 43), k=0.36))
    gm = MK(lambda d, s: [d.polygon(P(p, s), fill=255) for p in gad])
    hgt = hgt + raised(band, 9.0, 8.0) + chip(gm, 0.75, 7.0)
    for rr_ in (R + 9, R + 47):
        fl = MK(lambda d, s, rr_=rr_: d.arc([(cx - rr_) * s, (cy - rr_) * s, (cx + rr_) * s, (cy + rr_) * s], 180, 360, fill=255, width=max(1, int(2.6 * s))))
        hgt = hgt + raised(fl, 2.6, 3.0)

    def frieze(hgt, y0, y1, nr, rr, double=False):
        """A raised band with a row of compass roses in circles and small triangles between them."""
        band_ = rect(px0 - 10, y0, px1 + 10, y1)
        hgt = np.where(band_ > 0.5, np.maximum(hgt * 0.25, 0) + raised(band_, 12.0, 8.0), hgt)
        st, yc = (px1 - px0 - 16) / nr, (y0 + y1) / 2
        cuts, rims = [], []
        for i in range(nr):
            x = px0 + 8 + st * (i + 0.5)
            cuts += hexafoil(x, yc, rr * 0.9, np.pi / 6, 0.08, 0.5)
            if double:
                for k in range(6):
                    a = k * np.pi / 3
                    cuts.append(vesica(x + np.cos(a) * rr * 0.55, yc + np.sin(a) * rr * 0.55, x + np.cos(a) * rr * 0.88, yc + np.sin(a) * rr * 0.88, 0.34))
            rims.append(x)
            if i:
                xb = px0 + 8 + st * i
                for sg in (-1, 1):
                    cuts.append([(xb - rr * 0.28, yc + sg * rr * 0.93), (xb + rr * 0.28, yc + sg * rr * 0.93), (xb, yc + sg * rr * 0.43)])
        rm = MK(lambda d, s: [d.polygon(P(p, s), fill=255) for p in cuts])
        cm = MK(lambda d, s: [d.ellipse([(x - rr) * s, (yc - rr) * s, (x + rr) * s, (yc + rr) * s], outline=255, width=int(2.2 * s)) for x in rims])
        return hgt + chip(rm, 0.75, 8.0) + chip(cm, 0.9, 2.4)

    hgt = frieze(hgt, 432.0, 508.0, 11, 31.0)               # the lintel under the fanlight
    hgt = frieze(hgt, 1486.0, 1580.0, 9, 39.0, True)        # and a taller one at the foot of the wall

    # ---- the plain panel the names go on: sunk a little, with a bead moulding; slim carved shafts either side
    tx0, ty0, tx1, ty1 = 134.0, 532.0, 766.0, 1330.0
    hgt = hgt - 7.0 * blur(rect(tx0, ty0, tx1, ty1, 4), 2.0)
    hgt = hgt + raised(ringr(tx0 - 12, ty0 - 12, tx1 + 12, ty1 + 12, 9, 6), 5.0, 8.0)
    beads = []
    nx_, ny_ = 40, 51
    for t in np.linspace(tx0 + 14, tx1 - 14, nx_ + 1):
        beads += [(t, ty0 + 14), (t, ty1 - 14)]
    for t in np.linspace(ty0 + 14, ty1 - 14, ny_ + 1)[1:-1]:
        beads += [(tx0 + 14, t), (tx1 - 14, t)]
    bm = MK(lambda d, s: [ellipse(d, s, x, y, 4.2, 4.2, fill=255) for x, y in beads])
    hgt = hgt + raised(bm, 4.4, 8.0)
    for x0_ in (px0 + 2, px1 - 24):
        shaft = rect(x0_, ty0 - 12, x0_ + 22, ty1 + 12, 3)
        hgt = hgt + raised(shaft, 8.0, 18.0)
        loz = [vesica(x0_ + 11, y - 15, x0_ + 11, y + 15, 0.42) for y in np.linspace(ty0 + 8, ty1 - 8, 25)]
        hgt = hgt + chip(MK(lambda d, s: [d.polygon(P(p, s), fill=255) for p in loz]), 0.8, 6.0)

    # ---- the fanlight: panes cut right through the plaster, the bars between them rounded over
    panes = fan_panes(cx, cy, R)
    allp = MK(lambda d, s: [d.polygon(P(p, s), fill=255) for p, g in panes])
    open_ = np.clip(arch_i, 0, 1)
    bars = np.clip(open_ - allp, 0, 1)
    slab = -13.0 + raised(bars, 5.0, 11.0) + (fbm(HK, WK, 30, 2, 5504) - 0.5) * 0.8
    hgt = hgt * (1 - open_) + slab * open_
    hgt = hgt * (1 - allp) - 30.0 * allp

    # ---- light on the plaster: low window light from the left, soft fill, shadows warmed by the room
    hb = blur(hgt, 1.15)
    n = normals(hb, 0.155)
    dif = np.clip((n * SUN).sum(2), 0, 1)
    sh = blur(cast_shadow(hb, SUN), 1.3)
    occ = np.clip(blur(hb, 9) - hb, 0, 14) / 14
    fill = np.clip((n * unit3((0.5, 0.35, 0.8))).sum(2), 0, 1)
    key = dif * (1 - 0.80 * sh)
    lum = (key * 1.16)[..., None] * C('#FFF9EF') + (0.32 + 0.19 * fill)[..., None] * C('#E9E3DF')
    plaster_ = C('#FBF8F2')[None, None, :] * (0.985 + 0.03 * (fbm(HK, WK, 5, 4, 5505) - 0.5))[..., None]
    wall = plaster_ * lum * (1 - 0.30 * occ)[..., None]
    fall = 1.05 - 0.17 * np.clip(X / W * 0.55 + Y / H * 0.65, 0, 1.2) ** 1.3
    wall = wall * fall[..., None]

    # ---- the glass: lit from behind by the sky, streaky, with seeds and a darker rim where it meets the plaster
    lit = pane_layer(panes, HK, WK, K, 5507)
    sky = 0.88 + 0.24 * np.clip((cy - Y) / R, 0, 1) + 0.24 * (fbm(HK, WK, 9, 3, 5508) - 0.5)
    streak = 0.92 + 0.16 * norm01(blur_xy(fbm(HK, WK, 160, 2, 5509), 18, 1.5))
    dt = cv2.distanceTransform((allp > 0.5).astype(np.uint8), cv2.DIST_L2, 5).astype(F)
    rimd = 1 - 0.42 * np.exp(-dt / 5.0)
    r = rng(5510)
    seeds = np.zeros((HK, WK), F)
    k_ = 900
    sx_, sy_ = r.integers(int(cx - R) * K, int(cx + R) * K, k_), r.integers(int(cy - R) * K, int(cy) * K, k_)
    np.add.at(seeds, (sy_, sx_), r.random(k_) * 1.6 + 0.4)
    seeds = blur(seeds, 1.2) * 5
    glass = lit * (sky * streak * rimd)[..., None]
    heart = np.clip(dt / 24.0, 0, 1) ** 1.2
    glass = glass * (1 + 0.28 * heart)[..., None] + (0.07 * heart)[..., None] * (lit > 0.02) + (seeds * 0.16)[..., None] * np.clip(lit * 1.5, 0, 1)
    # thickness of the plaster round each pane: the far walls catch the colour coming through
    rev = np.clip(allp - shift(allp, -5, -7), 0, 1)
    rev2 = np.clip(allp - shift(allp, 4, 6), 0, 1)
    lb = blur(lit, 5) / np.maximum(blur(allp, 5)[..., None], 0.15)
    wall_in = np.clip(C('#FAF6EE')[None, None, :] * (0.30 + 0.72 * lb), 0, 1)
    glass = comp(glass, wall_in, np.clip(rev * 0.96, 0, 1))
    glass = glass * (1 - 0.45 * rev2)[..., None]
    img = comp(wall, np.clip(glass, 0, 1.25), allp)
    glow_ = lit * sky[..., None]
    bloom = blur(glow_, 6) * 0.30 + blur(glow_, 24) * 0.24 + blur(glow_, 70) * 0.18
    img = img * (1 - 0.10 * bars)[..., None] + bloom * (1 - 0.8 * allp)[..., None]

    # ---- the same window in coloured light, thrown long and low across the foot of the wall
    size = 640
    hh_ = size // 2 + 6
    tr = np.clip(pane_layer(fan_panes(size / 2, size * 0.5, size * 0.47), hh_, size, 1.0, 5507, 0.05) * 1.08, 0, 1)
    src = np.float32([[0, 0], [size, 0], [size, hh_], [0, hh_]])
    dst = np.float32([[330, 1216], [908, 1306], [748, 1604], [100, 1470]]) * K
    pool = cv2.warpPerspective(tr, cv2.getPerspectiveTransform(src, dst), (WK, HK), flags=cv2.INTER_LINEAR)
    far = np.clip((X * 0.9 + (Y - 1226) * 0.8 - 330) / 560, 0, 1)
    pool = blur(pool, 5.0) * (1 - far)[..., None] + blur(pool, 15.0) * far[..., None]
    grey = pool.mean(2, keepdims=True)
    pool = np.clip(grey + (pool - grey) * 1.25, 0, 1)                       # light through glass is purer than the glass looks
    dif2 = np.clip((n * unit3((-0.45, -0.75, 0.6))).sum(2), 0, 1) / 0.6
    veil = blur(np.clip(pool.max(2), 0, 1), 46)
    img = img * (1 - 0.30 * veil)[..., None]
    img = img + pool * (0.56 * np.clip(dif2, 0.2, 1.4) * (1 - 0.6 * sh))[..., None]

    img = cv2.resize(np.clip(img, 0, 1.3).astype(F), (W, H), interpolation=cv2.INTER_AREA)
    img = np.where(img < 0.86, img, 0.86 + 0.14 * (1 - np.exp(-(img - 0.86) / 0.14)))
    return finish(img, 0.08, 0.006, 5590)


# ------------------------------------------------------------------ Egyptian: the tannoura, two spinning skirts of appliqué cloth under the lanterns of an old wikala
TW, TH = 8192, 1200        # the unrolled skirt: once round the hem by waist-to-hem
RW = 0.085                 # waist radius over hem radius


def skirt_tex(pal, seed, n=16):
    """The skirt's cloth unrolled, drawn band by band like the stitched appliqué of a real tannoura."""
    from PIL import Image, ImageDraw
    im = Image.new('RGB', (TW, TH), tuple(int(v * 255) for v in C(pal['ground'])))
    d = ImageDraw.Draw(im)
    col = lambda k: tuple(int(v * 255) for v in C(pal.get(k, k)))
    Yp = lambda r: r * TH
    rad = lambda r: RW + (1 - RW) * r                        # radius at a band position, hem = 1
    xs = lambda q, r: q * TW / (2 * np.pi * rad(r))          # a length round the skirt, in texture px
    ys = lambda q: q * TH / (1 - RW)                         # a length down the skirt, in texture px

    def band(r0, r1, k):
        d.rectangle([0, Yp(r0), TW, Yp(r1)], fill=col(k))

    def each(m, fn, off=0.0):
        for i in range(-1, m + 1):
            fn((i + off) * TW / m, i)

    def disc(x, r, q, k):
        d.ellipse([x - xs(q, r), Yp(r) - ys(q), x + xs(q, r), Yp(r) + ys(q)], fill=col(k))

    def diamond(x, r, qx, qy, k):
        d.polygon([(x - xs(qx, r), Yp(r)), (x, Yp(r) - ys(qy)), (x + xs(qx, r), Yp(r)), (x, Yp(r) + ys(qy))], fill=col(k))

    def petals(x, r, q, m, w, k, rot=0.0):
        for j in range(m):
            a = rot + j * 2 * np.pi / m
            pts = vesica(0, 0, q * np.cos(a), q * np.sin(a), w, 10)
            d.polygon([(x + xs(u, r), Yp(r) + ys(v)) for u, v in pts], fill=col(k))
    # waist: long rays
    band(0.0, 0.05, 'gold')
    band(0.05, 0.25, 'green')
    each(2 * n, lambda x, i: d.polygon([(x, Yp(0.05)), (x + TW / (2 * n), Yp(0.05)), (x + TW / (4 * n), Yp(0.235))], fill=col('red' if i % 2 else 'gold')))
    band(0.25, 0.278, 'ink')
    each(6 * n, lambda x, i: d.rectangle([x, Yp(0.257), x + TW / (12 * n), Yp(0.271)], fill=col('ivory')))
    # diamonds on ivory
    band(0.278, 0.455, 'ivory')
    each(2 * n, lambda x, i: (diamond(x, 0.366, 0.058, 0.074, 'teal' if i % 2 else 'red'), diamond(x, 0.366, 0.033, 0.042, 'ivory'), diamond(x, 0.366, 0.017, 0.022, 'gold')))
    each(2 * n, lambda x, i: (d.polygon([(x - xs(0.030, 0.30), Yp(0.278)), (x + xs(0.030, 0.30), Yp(0.278)), (x, Yp(0.318))], fill=col('blue')),
                              d.polygon([(x - xs(0.030, 0.43), Yp(0.455)), (x + xs(0.030, 0.43), Yp(0.455)), (x, Yp(0.414))], fill=col('blue'))), 0.5)
    band(0.455, 0.487, 'red')
    each(5 * n, lambda x, i: disc(x, 0.471, 0.0085, 'ivory'))
    # big khayamiya medallions on blue
    band(0.487, 0.755, 'blue')
    each(n, lambda x, i: (disc(x, 0.621, 0.112, 'gold'), disc(x, 0.621, 0.100, 'ivory' if i % 2 else 'red'), petals(x, 0.621, 0.094, 8, 0.42, 'red' if i % 2 else 'ivory'),
                          petals(x, 0.621, 0.062, 8, 0.42, 'teal' if i % 2 else 'gold', np.pi / 8), disc(x, 0.621, 0.020, 'gold' if i % 2 else 'teal')))
    each(n, lambda x, i: (petals(x, 0.621, 0.098, 4, 0.36, 'green', np.pi / 2), petals(x, 0.621, 0.052, 4, 0.36, 'gold', np.pi / 4), disc(x, 0.621, 0.013, 'red')), 0.5)
    band(0.755, 0.785, 'ivory')
    each(5 * n, lambda x, i: d.polygon([(x, Yp(0.785)), (x + TW / (5 * n), Yp(0.785)), (x + TW / (10 * n), Yp(0.757))], fill=col('ink')))
    # a ring of arches
    band(0.785, 0.93, 'gold')

    def arch(x, i, w, top, k):
        ww = TW / (2 * n) * w
        pts = [(x - ww / 2, Yp(0.93))] + [(x + ww / 2 * np.cos(a), Yp(top + 0.045) - ys(0.041) * np.sin(a)) for a in np.linspace(np.pi, 0, 20)] + [(x + ww / 2, Yp(0.93))]
        d.polygon(pts, fill=col(k))
    each(2 * n, lambda x, i: (arch(x, i, 0.86, 0.797, 'ivory'), arch(x, i, 0.70, 0.812, 'red' if i % 2 else 'green'), disc(x, 0.888, 0.016, 'gold')))
    # hem
    band(0.93, 1.0, 'ink')
    each(4 * n, lambda x, i: diamond(x, 0.957, 0.017, 0.016, 'gold' if i % 2 else 'ivory'))
    band(0.982, 1.0, 'gold')
    t = np.asarray(im).astype(F) / 255
    # cloth: weave, a slightly different dye in every patch, stitched lines along the bands
    weave = 1 - 0.05 * (np.sin(np.arange(TW, dtype=F) * np.pi / 3.0)[None, :] * np.sin(np.arange(TH, dtype=F) * np.pi / 3.0)[:, None])
    dye = 0.94 + 0.12 * fbm(TH, TW, 90, 2, seed)
    t = t * (weave * dye)[..., None]
    for r_ in (0.05, 0.25, 0.278, 0.455, 0.487, 0.755, 0.785, 0.93):
        y = int(Yp(r_))
        t[max(0, y - 4):y + 4] *= 0.84
    return np.clip(t, 0, 1)


def spin(tex, deg):
    """Motion blur round the axis, over a sharp flash-lit copy."""
    k = max(3, int(TW * deg / 360)) | 1
    wide = np.concatenate([tex[:, -k:], tex, tex[:, :k]], 1)
    wide = cv2.blur(wide, (k, 1))[:, k:-k]
    return wide


class Cam:
    """A close, level camera: world px at the dancer's axis, x right, y up, z toward us."""

    def __init__(self, horizon, height, dist):
        self.h0, self.H, self.D = horizon, height, dist

    def __call__(self, x, y, z):
        k = self.D / (self.D - z)
        return 450 + x * k, self.h0 - (y - self.H) * k, k


def spinning_cloth(cam, tex, Yc, R, pitch, roll, waves, seed, below=False, ss=2, light=(-0.45, 0.72, 0.53), blur_deg=3.0):
    """Rasterise a spinning skirt as a rippling surface: every sample of the cloth is placed in space, lit and
    projected, nearest one wins. Returns rgb, alpha at card size. `below` shows the underside, lit through the cloth."""
    r = rng(seed)
    ph = r.random(6) * 6.28
    Hs, Ws = H * ss, W * ss
    zb = np.full(Hs * Ws, 1e9, F)
    out = np.zeros((Hs * Ws, 3), F)
    L = unit3(light)
    cp, sp = np.cos(pitch), np.sin(pitch)
    cr, sr = np.cos(roll), np.sin(roll)
    k1, k2, k3 = waves
    soft = spin(tex, blur_deg)
    mix_ = tex * 0.5 + soft * 0.5

    def surf(th, q):
        rr = R * (RW + (1 - RW) * q)
        rip = (0.060 * np.sin(k1 * th + 2.6 * q + ph[0]) + 0.026 * np.sin(k2 * th + 4.6 * q + ph[1]) + 0.012 * np.sin(k3 * th + 7.0 * q + ph[2])) * q ** 1.5
        h = R * (-0.05 * q - 0.05 * q ** 5 + rip)
        rr = rr * (1 - 0.35 * rip ** 2 * 10)
        x, z, y = rr * np.cos(th), rr * np.sin(th), h
        # pitch: the near edge dips (or lifts); roll: one side higher
        y, z = y * cp - z * sp, y * sp + z * cp
        x, y = x * cr - y * sr, x * sr + y * cr
        return x, y + Yc, z
    rings = np.linspace(0, 1, 15)
    for a, b in zip(rings, rings[1:]):
        rm = R * (RW + (1 - RW) * b)
        mag = cam.D / max(60.0, cam.D - rm)
        nt = int(2 * np.pi * rm * mag * ss * 1.55) + 64
        nq = int(R * (b - a) * mag * ss * 2.0) + 8
        th = np.linspace(0, 2 * np.pi, nt, endpoint=False, dtype=F)
        q = np.linspace(a, b, nq, dtype=F)
        Q, T = np.meshgrid(q, th, indexing='ij')
        x, y, z = surf(T, Q)
        e = 2e-3
        x1, y1, z1 = surf(T + e, Q)
        x2, y2, z2 = surf(T, Q + e)
        ux, uy, uz = x1 - x, y1 - y, z1 - z
        vx, vy, vz = x2 - x, y2 - y, z2 - z
        nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
        ln = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-9
        nx, ny, nz = nx / ln, ny / ln, nz / ln
        flip = np.where(ny < 0, -1.0, 1.0)                   # always the upper side's normal
        nx, ny, nz = nx * flip, ny * flip, nz * flip
        px, py, k = cam(x, y, z)
        c = cv2.remap(mix_, (T / (2 * np.pi) * TW).astype(F), (Q * (TH - 1)).astype(F), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
        dif = np.clip(nx * L[0] + ny * L[1] + nz * L[2], 0, 1)
        if below:
            shade = 0.30 + 0.55 * np.clip(dif, 0, 1) ** 1.2
            cc = c ** 1.25 * shade[..., None] * np.array([1.06, 0.92, 0.80], F)
        else:
            view = unit3((0, cam.H - Yc, cam.D))
            hv = unit3(L + view)
            spc = np.clip(nx * hv[0] + ny * hv[1] + nz * hv[2], 0, 1) ** 26
            shade = 0.20 + 1.02 * dif ** 1.35
            cc = c * shade[..., None] * np.array([1.05, 1.0, 0.92], F) + (spc * 0.16)[..., None] * np.array([1.0, 0.9, 0.7], F)
        cc = cc * (0.45 + 0.55 * np.clip(Q * 6, 0, 1))[..., None]          # the waist sits in shadow
        xi, yi = np.floor(px * ss).astype(np.int64), np.floor(py * ss).astype(np.int64)
        ok = (xi >= 0) & (xi < Ws) & (yi >= 0) & (yi < Hs)
        idx = (yi * Ws + xi)[ok]
        dep = (cam.D - z)[ok].astype(F)
        cc = cc[ok]
        order = np.argsort(-dep, kind='stable')
        idx, dep, cc = idx[order], dep[order], cc[order]
        zt = np.full(Hs * Ws, 1e9, F)
        ct = np.zeros((Hs * Ws, 3), F)
        zt[idx] = dep
        ct[idx] = cc
        win = zt < zb
        zb[win] = zt[win]
        out[win] = ct[win]
    a = (zb < 1e8).astype(F).reshape(Hs, Ws)
    rgb = out.reshape(Hs, Ws, 3)
    al = cv2.resize(a, (W, H), interpolation=cv2.INTER_AREA)
    pm = cv2.resize(rgb * a[..., None], (W, H), interpolation=cv2.INTER_AREA)
    return np.clip(pm / np.maximum(al[..., None], 1e-3), 0, 1.4), np.clip(al * 1.02, 0, 1)


def puff(m, width, light, base, rim=None, tex=None, amb=0.42, k=0.72):
    """Soft cloth or skin: shade a mask as if its surface rounds away toward every edge."""
    dt = cv2.distanceTransform((m > 0.5).astype(np.uint8), cv2.DIST_L2, 5).astype(F)
    t = np.clip(dt / width, 0, 1)
    h = width * np.sqrt(np.clip(1 - (1 - t) ** 2, 0, 1))
    if tex is not None:
        h = h + tex
    n = normals(blur(h, 1.4), 0.14)
    d = np.clip((n * unit3(light)).sum(2), 0, 1)
    rgb = (C(base) if isinstance(base, str) else base)[None, None, :] * (amb + k * d)[..., None]
    if rim is not None:
        rgb = rgb + ((1 - np.clip(n[..., 2], 0, 1)) ** 1.6 * 0.9)[..., None] * C(rim)[None, None, :]
    return np.clip(rgb, 0, 1.2)


def wikala_night(hz, foot):
    """The courtyard of a Mamluk wikala at night, far out of focus: an arcade glowing amber, dim lattice windows above,
    lamps as soft discs, stone paving that catches the light. Returns the image."""
    X, Y = grid(H, W)
    img = vgrad([(0, '120B20'), (0.30, '1E1230'), (0.52, '331A33'), (0.76, '54292B'), (1, '2A1420')], 0, foot + 120)
    img = img * (0.94 + 0.12 * fbm(H, W, 6, 3, 6201))[..., None]
    lay = np.zeros((H, W, 3), F)
    # ground-floor arcade
    for i, cx in enumerate((-52, 116, 284, 450, 616, 784, 952)):
        ys, w_ = foot - 250, 62
        pa, _ = pointed_arch(cx - w_, cx + w_, ys, foot, 0.92)
        arch = M(lambda d, s, pa=pa: d.polygon(P(pa, s), fill=255))
        g = np.exp(-(((X - cx) / 95) ** 2 + ((Y - (ys + 30)) / 170) ** 2))
        lay = lay + (arch * (0.34 + 0.75 * g))[..., None] * C('#FF9A3D')
        lamp = np.exp(-(((X - cx) / 9) ** 2 + ((Y - (ys + 4)) / 13) ** 2))
        lay = lay + lamp[..., None] * C('#FFE3A8') * 2.6
    # upper floor: lattice windows, only just alight
    for cx in (34, 200, 367, 533, 700, 866):
        pw, _ = pointed_arch(cx - 26, cx + 26, foot - 520, foot - 440, 0.92)
        win = M(lambda d, s, pw=pw: d.polygon(P(pw, s), fill=255))
        lay = lay + win[..., None] * C('#C56A34') * 0.15
    img = img + blur(lay, 11)
    # a string of lamps and stray lights, as out-of-focus discs
    r = rng(6202)
    bok = np.zeros((H, W, 3), F)
    pal = ['#FFC46B', '#FF9E4A', '#FFDDA0', '#7FD8D2', '#FF7E8E']
    for _ in range(46):
        x, y = r.uniform(-20, W + 20), r.uniform(foot - 400, foot - 60) if r.random() < 0.8 else r.uniform(foot - 560, foot - 400)
        rad = r.uniform(7, 24)
        dsk = np.clip((rad - np.hypot(X - x, Y - y)) / 1.6, 0, 1)
        edge = np.exp(-((np.hypot(X - x, Y - y) - rad + 2) / 2.2) ** 2) * 0.5
        bok = bok + (dsk * 0.6 + edge)[..., None] * C(pal[int(r.integers(0, len(pal)))]) * r.uniform(0.08, 0.28)
    img = img + blur(bok, 1.2)
    # paving: mirrored glow, long and soft, with faint joints running to the vanishing point
    fl = sstep(foot - 3, foot + 3, Y)
    yy = np.clip(2 * foot - Y, 0, H - 1)
    mir = cv2.remap(img.astype(F), X, yy.astype(F), cv2.INTER_LINEAR)
    mir = np.dstack([blur_xy(mir[..., i], 9, 46) for i in range(3)])
    stone = vgrad([(0, '3A1F26'), (0.45, '2A1622'), (1, '150B18')], foot, H)
    dep = np.clip((Y - hz) / max(1.0, foot - hz), 1e-3, None)
    u = (X - 450) / dep
    jx = np.exp(-((((u / 92.0) % 1.0) - 0.5) * 92 * dep / 1.5) ** 2)
    zz = 1.0 / dep
    jz = np.exp(-((((zz * 7.0) % 1.0) - 0.5) / np.maximum(0.012, 0.02 / dep ** 0.5)) ** 2)
    floor_ = stone * (0.9 + 0.2 * fbm(H, W, 30, 3, 6203))[..., None] * (1 - 0.30 * np.clip(jx + jz, 0, 1))[..., None] + mir * 0.34
    img = comp(img, floor_, fl)
    return img


def d_tannoura():
    X, Y = grid(H, W)
    hz, hgt_, dist = 1022.0, 500.0, 800.0
    cam = Cam(hz, hgt_, dist)
    foot = hz + dist * hgt_ / (dist + 1400)
    img = wikala_night(hz, foot)
    # two spotlights from high up, crossing on the dancer
    for (x0, x1, k, col) in ((-60, 470, 0.17, '#FFD9A0'), (960, 430, 0.12, '#FFC7D6')):
        ax = x0 + (x1 - x0) * (Y + 60) / 1260
        wd = 26 + (Y + 60) * 0.17
        beam = np.exp(-((X - ax) / wd) ** 2) * np.clip(1.15 - Y / 1500, 0, 1) * sstep(-80, 260, Y)
        beam = beam * (0.75 + 0.5 * fbm(H, W, 5, 4, 6301 + x0))
        img = img + (beam * k)[..., None] * C(col)

    pal1 = {'ground': '#1B3FA0', 'gold': '#F2AE2A', 'green': '#0E8A58', 'red': '#CF1F3A', 'ink': '#16132E', 'ivory': '#FBF1DA', 'teal': '#129FB0', 'blue': '#1C3FA6'}
    pal2 = {'ground': '#B5154B', 'gold': '#FAB92F', 'green': '#119A8C', 'red': '#EE5A28', 'ink': '#2A1440', 'ivory': '#FFF2DC', 'teal': '#2A6FD0', 'blue': '#C4174F'}
    low, la = spinning_cloth(cam, skirt_tex(pal1, 6101), 352, 360, np.radians(9), np.radians(-4), (9, 14, 23), 6103)
    up, ua = spinning_cloth(cam, skirt_tex(pal2, 6102), 694, 262, np.radians(-9), np.radians(5), (8, 13, 21), 6104, below=True)

    # ---- what the skirt does to the floor: a soft shadow and a smear of its colours in the polish
    sh = np.exp(-(((X - 450) / 330) ** 2 + ((Y - 1500) / 74) ** 2) ** 1.2)
    img = img * (1 - 0.62 * sh)[..., None]
    fy = np.clip(2 * 1512 - Y, 0, H - 1).astype(F)
    rf = cv2.remap((low * la[..., None]).astype(F), X, fy, cv2.INTER_LINEAR)
    img = img + np.dstack([blur_xy(rf[..., i], 10, 26) for i in range(3)]) * (0.30 * sstep(1380, 1470, Y))[..., None]

    LD = (-0.50, -0.62, 0.60)
    folds = (norm01(blur_xy(fbm(H, W, 60, 2, 6311), 1.6, 12)) - 0.5) * 5.0

    # ---- the hem of the white galabeya and his shoes, under the near edge of the skirt
    hem_x = np.linspace(380, 520, 40)
    hem = [(x, 1486 + 6 * np.sin((x - 380) / 140 * np.pi) + 4.5 * np.cos((x - 452) / 7.4)) for x in hem_x]
    gal = M(lambda d, s: d.polygon(P([(410, 1290), (490, 1290)] + bez((490, 1290), (498, 1400), hem[-1], 14) + hem[::-1] + bez(hem[0], (402, 1400), (410, 1290), 14), s), fill=255))
    shoes = M(lambda d, s: (ellipse(d, s, 424, 1494, 22, 9, fill=255), ellipse(d, s, 474, 1497, 22, 9, fill=255)))
    img = comp(img, np.zeros_like(img) + C('#1B0E12'), shoes)
    pleat = 0.80 + 0.26 * np.cos((X - 452) / 7.4 + 1.2 * np.sin(Y / 46.0)) * sstep(1300, 1470, Y)
    img = comp(img, np.clip(puff(gal, 30, LD, '#D9CBC8', tex=folds) * (0.72 * pleat * (0.62 + 0.38 * sstep(1390, 1480, Y)))[..., None], 0, 1), gal)

    # ---- the raised skirt, seen from below with the light coming through it
    img = comp(img, up * 1.12, ua)
    hub = np.exp(-(((X - 450) / 60) ** 2 + ((Y - cam(0, 694, 0)[1]) / 26) ** 2))
    img = img * (1 - 0.45 * hub * ua)[..., None]

    # ---- the lower skirt
    img = shadow(img, la, 0, 16, 16, 0.30)
    img = comp(img, low, la)

    # ---- the dancer from behind: white galabeya, embroidered waistcoat, sash and turban, both arms up
    ysh, ywa = cam(0, 478, 0)[1], cam(0, 354, 0)[1]
    yhd = cam(0, 541, 0)[1]
    yha = cam(0, 684, 0)[1]
    torso = M(lambda d, s: d.polygon(P(bez((386, ysh + 12), (398, ysh - 10), (430, ysh - 14), 10) + bez((470, ysh - 14), (502, ysh - 10), (514, ysh + 12), 10)
                                       + bez((508, ysh + 30), (498, ywa - 46), (491, ywa + 6), 14) + bez((491, ywa + 6), (450, ywa + 20), (409, ywa + 6), 14) + bez((409, ywa + 6), (402, ywa - 46), (392, ysh + 30), 14), s), fill=255))
    ao = np.exp(-(((X - 450) / 74) ** 2 + ((Y - (ywa + 14)) / 26) ** 2))
    img = img * (1 - 0.5 * ao * la)[..., None]
    skin = '#A46C45'

    def arm(sg):
        sho, elb, wri = (450 + sg * 54, ysh + 6), (450 + sg * 92, yhd + 14), (450 + sg * 27, yha + 26)
        ax = np.array(bez3(sho, (450 + sg * 84, ysh - 22), (450 + sg * 104, yhd + 30), elb, 18) + bez3(elb, (450 + sg * 82, yhd - 24), (450 + sg * 44, yha + 58), wri, 22)[1:], F)
        tg = np.gradient(ax, axis=0)
        tg /= np.maximum(np.linalg.norm(tg, axis=1, keepdims=True), 1e-6)
        nv = np.stack([-tg[:, 1], tg[:, 0]], 1)
        t = np.linspace(0, 1, len(ax))
        wid = np.interp(t, [0, 0.25, 0.48, 0.62, 0.86, 1.0], [23, 21, 19.5, 18, 14, 13])
        # the wide sleeve has slid down and hangs in a fold from the elbow
        sleeve = M(lambda d, s: d.polygon(P([tuple(v) for v in np.vstack([ax + nv * wid[:, None], (ax - nv * wid[:, None])[::-1]])], s), fill=255))
        drop = M(lambda d, s: d.polygon(P(bez((elb[0] - sg * 10, elb[1] + 8), (elb[0] + sg * 26, elb[1] + 26), (elb[0] + sg * 8, elb[1] + 62), 12)
                                          + bez((elb[0] + sg * 8, elb[1] + 62), (elb[0] - sg * 22, elb[1] + 60), (elb[0] - sg * 34, elb[1] + 34), 12), s), fill=255))
        hand = M(lambda d, s: d.polygon(P([(wri[0] + sg * 11, wri[1] + 4), (wri[0] - sg * 11, wri[1] - 3)] + bez((wri[0] - sg * 13, wri[1] - 14), (wri[0] - sg * 12, yha - 8), (wri[0] - sg * 2, yha - 10), 10)
                                          + bez((wri[0] + sg * 8, yha - 8), (wri[0] + sg * 14, yha + 8), (wri[0] + sg * 11, wri[1] + 4), 10), s), fill=255))
        cuff = M(lambda d, s: line(d, s, [(wri[0] + sg * 14, wri[1] + 7), (wri[0] - sg * 13, wri[1] - 1)], 5))
        return np.clip(sleeve + drop, 0, 1), hand, cuff

    shade_up = (0.50 + 0.50 * sstep(yha - 10, yhd + 40, Y))[..., None]          # under the raised skirt it is darker
    for sg in (-1, 1):
        sl, hand, cuff = arm(sg)
        img = comp(img, puff(hand, 10, LD, skin, '#FFB46A', amb=0.48) * shade_up, hand)
        knuck = M(lambda d, s, sg=sg: [line(d, s, [(450 + sg * (27 - 7 + q * 5.2), yha - 7), (450 + sg * (27 - 6 + q * 5.0), yha + 11)], 1.3) for q in (0, 1, 2)])
        img = img * (1 - 0.42 * blur(knuck, 0.5) * hand)[..., None]
        img = shadow(img, sl, 1, 4, 4, 0.30)
        img = comp(img, puff(sl, 15, LD, '#F4ECE2', '#FFB268', folds) * shade_up, sl)
        img = comp(img, puff(cuff, 3, LD, '#D9A43A') * shade_up, cuff)
    # neck and the back of the head
    neck = M(lambda d, s: d.polygon(P([(431, yhd + 16), (469, yhd + 16)] + bez((469, yhd + 16), (472, ysh - 8), (492, ysh + 2), 10) + bez((408, ysh + 2), (428, ysh - 8), (431, yhd + 16), 10), s), fill=255))
    img = comp(img, puff(neck, 18, LD, skin, '#FFB46A', amb=0.34, k=0.66), neck)
    img = img * (1 - 0.40 * blur(neck, 1) * np.exp(-((Y - (yhd + 30)) / 11) ** 2))[..., None]
    ears = M(lambda d, s: (ellipse(d, s, 415, yhd + 8, 6.5, 11, fill=255), ellipse(d, s, 485, yhd + 8, 6.5, 11, fill=255)))
    img = comp(img, puff(ears, 6, LD, skin, '#FFB46A', amb=0.36), ears)
    head = M(lambda d, s: ellipse(d, s, 450, yhd, 33, 35, fill=255))
    nape = sstep(yhd + 33, yhd + 20, Y)                                          # short hair fading into the neck
    hc = C('#1C1214')[None, None, :] * nape[..., None] + C(skin)[None, None, :] * (1 - nape[..., None])
    img = comp(img, puff(head, 26, LD, np.array([1.0, 1.0, 1.0], F), None, amb=0.40, k=0.55) * hc + (0.05 * nape)[..., None] * C('#B07A50'), head)
    # shirt, then the waistcoat with its gold embroidery
    img = shadow(img, torso, 1, 5, 6, 0.30)
    img = comp(img, puff(torso, 40, LD, '#F4ECE2', '#FFB268', folds), torso)
    hole = M(lambda d, s: [d.polygon(P(bez((450 + sg * 41, ysh - 16), (450 + sg * 37, ysh + 16), (450 + sg * 60, ysh + 46), 16) + [(450 + sg * 90, ysh + 46), (450 + sg * 90, ysh - 30)], s), fill=255) for sg in (-1, 1)])
    neckl = M(lambda d, s: ellipse(d, s, 450, ysh - 16, 25, 14, fill=255))
    vest = np.clip(torso - hole - neckl, 0, 1)
    vtex = folds * 0.45 - 3.0 * np.exp(-((X - 450) / 7.0) ** 2) * sstep(ysh + 10, ysh + 50, Y)          # the hollow of the spine
    img = shadow(img, vest, 0, 2, 3, 0.35)
    img = comp(img, puff(vest, 34, LD, '#4A1440', '#FF9A5A', vtex, amb=0.50), vest)
    ymid = (ysh + ywa) / 2 + 4
    emb = M(lambda d, s: ([d.polygon(P(vesica(450, ymid, 450 + 19 * np.cos(a), ymid + 19 * np.sin(a), 0.40), s), fill=255) for a in np.arange(8) * np.pi / 4]
                          + [ellipse(d, s, 450 + 25 * np.cos(a), ymid + 25 * np.sin(a), 1.8, 1.8, fill=255) for a in np.arange(16) * np.pi / 8 + 0.2]
                          + [d.polygon(P([(450 - 4.5, y), (450, y - 7), (450 + 4.5, y), (450, y + 7)], s), fill=255) for y in (ymid - 40, ymid + 40)]
                          + [line(d, s, bez((450 + sg * 7, ymid + q * 38), (450 + sg * 26, ymid + q * 44), (450 + sg * 31, ymid + q * 26), 12), 1.7) for sg in (-1, 1) for q in (-1, 1)]))
    e1 = cv2.erode(vest, np.ones((3, 3), np.uint8), iterations=1)
    e2 = cv2.erode(vest, np.ones((3, 3), np.uint8), iterations=4)
    e3 = cv2.erode(vest, np.ones((3, 3), np.uint8), iterations=6)
    e4 = cv2.erode(vest, np.ones((3, 3), np.uint8), iterations=7)
    emb = np.clip(emb * vest + np.clip(e1 - e2, 0, 1) + 0.8 * np.clip(e3 - e4, 0, 1), 0, 1)
    img = foil(img, emb, 'gold', width=1.6, seed=6320, sh=None)
    # the sash, knotted, with two ends flying out with the spin
    sash = M(lambda d, s: d.polygon(P(bez((405, ywa - 10), (450, ywa + 6), (495, ywa - 10), 16) + bez((497, ywa + 14), (450, ywa + 32), (403, ywa + 14), 16), s), fill=255))
    tails = M(lambda d, s: [d.polygon(P(bez3((470, ywa + 12), (500, ywa + 14), (530, ywa + y1), (566, ywa + y1 + 8), 18) + bez3((562, ywa + y1 + 24), (526, ywa + y1 + 16), (498, ywa + 30), (468, ywa + 22), 18), s), fill=255) for y1 in (2, 34)])
    img = shadow(img, np.clip(sash + tails, 0, 1), 2, 8, 6, 0.42)
    img = comp(img, puff(tails, 9, LD, '#D6233F', '#FFB268', folds * 0.8), tails)
    img = comp(img, puff(sash, 13, LD, '#D6233F', '#FFB268', folds), sash)
    img = foil(img, M(lambda d, s: line(d, s, bez((404, ywa + 2), (450, ywa + 18), (496, ywa + 2), 18), 2.2)), 'gold', width=1.4, seed=6321, sh=None)
    # turban: a red felt crown inside a cream wrap, low on the back of the head
    ytb = yhd - 10
    crown = M(lambda d, s: ellipse(d, s, 450, ytb - 24, 31, 27, fill=255))
    img = comp(img, puff(crown, 24, LD, '#B21F30', '#FFB268') * (0.6 + 0.4 * shade_up), crown)
    wrap_ = M(lambda d, s: d.polygon(P(bez3((402, ytb), (402, ytb - 34), (498, ytb - 34), (498, ytb), 26) + bez3((498, ytb), (497, ytb + 32), (403, ytb + 32), (402, ytb), 26), s), fill=255))
    rolls = np.zeros((H, W), F)
    for (a0, a1, bulge) in ((-12, 10, -12), (-4, 18, -6), (6, -10, 10), (16, -2, 14), (-18, -12, -20), (20, 10, 16)):
        ln = M(lambda d, s, a0=a0, a1=a1, bulge=bulge: line(d, s, bez((398, ytb + a0), (450, ytb + (a0 + a1) / 2 + bulge), (502, ytb + a1), 20), 2.0))
        rolls = np.maximum(rolls, blur(ln, 1.1))
    img = shadow(img, wrap_, 0, 5, 5, 0.42)
    img = comp(img, puff(wrap_, 22, LD, '#FBF1E0', '#FFB268', -rolls * 5.5) * (1 - 0.28 * rolls)[..., None] * (0.62 + 0.38 * shade_up), wrap_)

    # ---- dust in the beams, a few glints off the hem
    r = rng(6330)
    acc = np.zeros((H, W), F)
    k_ = 240
    xs, ys = r.uniform(0, W, k_), r.uniform(560, 1500, k_)
    np.add.at(acc, (ys.astype(int), xs.astype(int)), (r.random(k_) ** 4 * 2.6 + 0.15).astype(F))
    img = img + (blur(acc, 0.9) * 1.7 + blur(acc, 3.2) * 2.4)[..., None] * C('#FFDFA6') * 0.75
    img = np.where(img < 0.84, img, 0.84 + 0.16 * (1 - np.exp(-(img - 0.84) / 0.16)))
    return finish(img, 0.20, 0.010, 6390)


# ------------------------------------------------------------------ Egyptian: «الخبر السعيد», an old newspaper on a café table beside a glass of tea
def face(name, size):
    """One of the site's own fonts, shaped for Arabic."""
    from pathlib import Path
    from PIL import ImageFont
    f = Path(__file__).resolve().parents[2] / 'fonts' / f'{name}.woff'
    return ImageFont.truetype(str(f), int(round(size)), layout_engine=ImageFont.Layout.RAQM)


class Press:
    """Set type and rules on one ink mask, the way a page is locked up before printing. Card px throughout."""

    def __init__(self, ss=3):
        from PIL import Image, ImageDraw
        self.s = ss
        self.im = Image.new('L', (W * ss, H * ss), 0)
        self.d = ImageDraw.Draw(self.im)

    def text(self, x, y, t, font, size, anchor='mm', rtl=True, track=0.0, stroke=0.0):
        s, f = self.s, face(font, size * self.s)
        if track and not rtl:
            wds = [f.getlength(c) + track * s for c in t]
            x0 = x * s - (sum(wds) - track * s) / 2
            for c, wd in zip(t, wds):
                self.d.text((x0, y * s), c, font=f, fill=255, anchor='lm')
                x0 += wd
            return
        self.d.text((x * s, y * s), t, font=f, fill=255, anchor=anchor, direction='rtl' if rtl else 'ltr', language='ar' if rtl else 'en',
                    stroke_width=int(stroke * s))

    def para(self, xr, y, w, t, font, size, lead, bold_first=0):
        """A justified right-to-left paragraph; the first `bold_first` words are set bold. Returns the next baseline."""
        s = self.s
        f, fb = face(font, size * s), face(font.replace('Regular', 'Bold'), size * s)
        words = [(wd, fb if i < bold_first else f) for i, wd in enumerate(t.split())]
        ln = lambda it: it[1].getlength(it[0], direction='rtl', language='ar') / s
        sp = size * 0.24
        lines, cur, cw = [], [], 0.0
        for it in words:
            wl = ln(it)
            if cur and cw + sp + wl > w:
                lines.append(cur)
                cur, cw = [], 0.0
            cw += (sp if cur else 0) + wl
            cur.append(it)
        lines.append(cur)
        for i, L in enumerate(lines):
            tot = sum(ln(it) for it in L)
            gap = sp if i == len(lines) - 1 or len(L) == 1 else (w - tot) / (len(L) - 1)
            gap = sp if gap > sp * 2.1 else gap                   # a loose line is better left ragged
            x = xr
            for it in L:
                self.d.text((x * s, y * s), it[0], font=it[1], fill=255, anchor='rs', direction='rtl', language='ar')
                x -= ln(it) + gap
            y += lead
        return y

    def rule(self, x0, x1, y, w=1.4):
        s = self.s
        self.d.rectangle([x0 * s, (y - w / 2) * s, x1 * s, (y + w / 2) * s], fill=255)

    def vrule(self, x, y0, y1, w=1.1):
        s = self.s
        self.d.rectangle([(x - w / 2) * s, y0 * s, (x + w / 2) * s, y1 * s], fill=255)

    def mask(self):
        from PIL import Image
        return np.asarray(self.im.resize((W, H), Image.LANCZOS)).astype(F) / 255


def night_photo(w, h, seed):
    """The front-page photograph: fireworks over the Nile in Cairo, as a tone image 0 (black) .. 1 (white)."""
    from PIL import Image, ImageDraw
    yy, xx = np.mgrid[0:h, 0:w].astype(F)
    hz = h * 0.775
    r = rng(seed)
    # the sky: black overhead, lifting to a lit haze behind the town
    tone = 0.05 + 0.40 * np.clip(yy / hz, 0, 1) ** 2.6
    tone = tone + 0.20 * np.exp(-(((xx - 0.74 * w) / (0.16 * w)) ** 2 + ((yy - 0.62 * h) / (0.30 * h)) ** 2))
    fire = np.zeros((h, w), F)
    for (cx, cy, R_, n, droop) in ((0.31, 0.31, 0.40, 34, 0.20), (0.585, 0.24, 0.27, 26, 0.12), (0.885, 0.28, 0.23, 22, 0.12), (0.085, 0.45, 0.17, 18, 0.10)):
        cx, cy, R_ = cx * w, cy * h, R_ * h
        for k, a in enumerate(np.linspace(0, 2 * np.pi, n, endpoint=False)):
            a = a + r.normal(0, 0.04)
            L = R_ * (1.0 if k % 2 else 0.68) * r.uniform(0.9, 1.06)
            ts = np.linspace(0.16, 1, 18)
            pts = [(cx + np.cos(a) * L * t, cy + np.sin(a) * L * t + droop * R_ * t * t) for t in ts]
            for (p0, p1, t) in zip(pts, pts[1:], ts):
                cv2.line(fire, (int(p0[0]), int(p0[1])), (int(p1[0]), int(p1[1])), float(0.45 + 0.75 * t), max(2, int(h * (0.006 + 0.006 * t))), cv2.LINE_AA)
            cv2.circle(fire, (int(pts[-1][0]), int(pts[-1][1])), max(2, int(h * 0.0125)), 1.25, -1, cv2.LINE_AA)
        tone = tone + 0.16 * np.exp(-(((xx - cx) / (R_ * 0.9)) ** 2 + ((yy - cy) / (R_ * 0.9)) ** 2))
    tone = np.where(yy < hz, np.maximum(tone, np.clip(fire * 1.05, 0, 1)), tone)
    im = Image.new('L', (w, h), 0)
    d = ImageDraw.Draw(im)
    x = -10
    while x < w:
        bw = int(r.uniform(0.030, 0.066) * w)
        bh = int(r.uniform(0.08, 0.20) * h)
        d.rectangle([x, hz - bh, x + bw, hz], fill=255)
        if r.random() < 0.4:
            d.rectangle([x + bw * 0.3, hz - bh - 0.03 * h, x + bw * 0.5, hz - bh], fill=255)
        x += bw + int(r.uniform(0, 0.012) * w)
    # the Cairo Tower: a slim shaft opening like a lotus at the top
    tx = 0.742 * w
    d.polygon([(tx - 0.0125 * w, hz), (tx - 0.0085 * w, hz - 0.43 * h), (tx + 0.0085 * w, hz - 0.43 * h), (tx + 0.0125 * w, hz)], fill=255)
    d.polygon([(tx - 0.0085 * w, hz - 0.42 * h), (tx - 0.019 * w, hz - 0.50 * h), (tx + 0.019 * w, hz - 0.50 * h), (tx + 0.0085 * w, hz - 0.42 * h)], fill=255)
    d.rectangle([tx - 0.013 * w, hz - 0.54 * h, tx + 0.013 * w, hz - 0.50 * h], fill=255)
    d.line([(tx, hz - 0.54 * h), (tx, hz - 0.64 * h)], fill=255, width=max(3, int(0.005 * w)))
    for px, ph in ((0.445 * w, 0.31), (0.474 * w, 0.24), (0.955 * w, 0.30)):
        d.line([(px, hz), (px + 3, hz - ph * h)], fill=255, width=max(3, int(0.0056 * w)))
        for a in np.linspace(-2.95, -0.2, 8):
            pts = bez((px + 3, hz - ph * h), (px + 3 + 0.024 * w * np.cos(a), hz - ph * h + 0.07 * h * np.sin(a)), (px + 3 + 0.040 * w * np.cos(a), hz - ph * h + 0.08 * h * np.sin(a) + 0.05 * h), 8)
            d.line(pts, fill=255, width=max(3, int(0.0052 * w)))
    town = np.asarray(im).astype(F) / 255
    tone = tone * (1 - town)
    k = 170
    wx, wy = r.integers(0, w, k), (hz - 4 - r.random(k) * 0.15 * h).astype(int)
    for a, b in zip(wx, wy):
        if town[np.clip(b, 0, h - 1), a] > 0.5:
            tone[max(0, b - 5):b + 5, max(0, a - 4):a + 4] = 0.95
    # the river, with the light broken up in it, and a felucca
    mir = tone[np.clip((2 * hz - yy).astype(int), 0, h - 1), np.clip((xx + 7 * np.sin(yy * 0.35)).astype(int), 0, w - 1)]
    wat = 0.16 + 0.50 * blur_xy(mir, 14, 6) + 0.30 * np.clip(np.sin(yy * 0.30 + 2.2 * np.sin(xx / 70)), 0, 1) ** 3
    tone = np.where(yy > hz, wat, tone)
    fx, fy = 0.175 * w, hz + 0.115 * h
    for shape, val in (([(fx - 0.030 * w, fy), (fx + 0.040 * w, fy - 0.43 * h), (fx + 0.050 * w, fy - 0.014 * h)], 0.93),
                       ([(fx - 0.066 * w, fy - 0.012 * h), (fx + 0.076 * w, fy - 0.022 * h), (fx + 0.056 * w, fy + 0.05 * h), (fx - 0.046 * w, fy + 0.05 * h)], 0.0)):
        im2 = Image.new('L', (w, h), 0)
        ImageDraw.Draw(im2).polygon(shape, fill=255)
        mk = np.asarray(im2).astype(F) / 255
        tone = tone * (1 - mk) + val * mk
    im3 = Image.new('L', (w, h), 0)
    ImageDraw.Draw(im3).line([(fx - 0.037 * w, fy), (fx + 0.044 * w, fy - 0.46 * h)], fill=255, width=max(3, int(0.0056 * w)))
    tone = tone * (1 - np.asarray(im3).astype(F) / 255)
    return np.clip(blur(tone, 1.2), 0, 1)


def halftone(tone, cell, ang=45.0):
    """Newspaper dots: ink coverage of a tone image through a rotated clustered-dot screen."""
    h, w = tone.shape
    yy, xx = np.mgrid[0:h, 0:w].astype(F)
    a = np.radians(ang)
    u, v = (xx * np.cos(a) + yy * np.sin(a)) / cell, (-xx * np.sin(a) + yy * np.cos(a)) / cell
    scr = 0.5 + 0.25 * (np.cos(2 * np.pi * u) + np.cos(2 * np.pi * v))
    cov = 1 - np.clip(0.05 + 0.97 * tone, 0, 1)
    return np.clip((cov - scr) * cell * 0.9 + 0.5, 0, 1)


def newsprint(seed):
    """Old newspaper stock: warm grey-cream, flecked with wood fibre, browner toward the edges."""
    from designs_b import paper
    img = paper(H, W, seed, 'EFE7D6')
    r = rng(seed + 5)
    fl = np.zeros((H, W), F)
    for _ in range(1500):
        x0, y0 = r.random() * W, r.random() * H
        a, L = r.random() * np.pi, 2 + r.random() ** 2 * 9
        cv2.line(fl, (int(x0), int(y0)), (int(x0 + L * np.cos(a)), int(y0 + L * np.sin(a))), float(0.3 + 0.7 * r.random()), 1, cv2.LINE_AA)
    img = img * (1 - blur(fl, 0.4) * 0.16)[..., None]
    img = img * (1 + 0.045 * (fbm(H, W, 4, 4, seed + 6) - 0.5))[..., None]
    return np.clip(img, 0, 1)


def tea_set(img, X, Y, cx, cy):
    """A glass of tea with mint on a white saucer, a steel spoon and two lumps of sugar, seen from above."""
    from designs_n import glass, disc
    from designs_q import leaf_layer
    from kit import SILVER
    R = 136.0
    L = unit3((-0.45, -0.62, 0.64))
    rr = np.hypot(X - cx, Y - cy)
    m = np.clip(R - rr + 0.5, 0, 1)
    img = shadow(img, m, 16, 22, 18, 0.34, (0.16, 0.10, 0.05))
    img = shadow(img, m, 4, 6, 4, 0.30, (0.16, 0.10, 0.05))
    # porcelain: a flat well, a curved wall, a wide lip
    q = rr / R
    h = 10 * sstep(0.46, 0.66, q) + 5 * sstep(0.66, 0.97, q) - 5 * sstep(0.965, 1.0, q)
    n = normals(blur(h, 2.0), 0.15)
    d = np.clip((n * L).sum(2), 0, 1) / L[2]
    hv = unit3(L + np.array([0, 0, 1], F))
    sp = np.clip((n * hv).sum(2), 0, 1) ** 70
    por = C('#F8F5EF')[None, None, :] * (0.56 + 0.43 * d)[..., None] + (sp * 0.22)[..., None]
    rings = np.exp(-((q - 0.905) / 0.014) ** 2) * 0.92 + np.exp(-((q - 0.865) / 0.006) ** 2) * 0.85 + np.exp(-((q - 0.485) / 0.006) ** 2) * 0.6
    por = comp(por, np.clip(C('#1E4E9C') * (0.62 + 0.42 * d)[..., None], 0, 1), np.clip(rings, 0, 1))
    img = comp(img, np.clip(por, 0, 1), m)
    # spoon, resting across the lip on the far side
    ax, ay, bx, by = cx + 62, cy - 150, cx + 92, cy + 44
    ta = np.arctan2(by - ay, bx - ax)
    ca, sa = np.cos(ta), np.sin(ta)

    def spoon(dr, s):
        hp = [(ax + ca * t + -sa * wd, ay + sa * t + ca * wd) for t, wd in ((-6, 5.5), (6, 7.2), (60, 4.0), (128, 3.2))]
        hp += [(ax + ca * t + sa * wd, ay + sa * t - ca * wd) for t, wd in ((128, 3.2), (60, 4.0), (6, 7.2), (-6, 5.5))]
        dr.polygon(P(hp, s), fill=255)
        dr.ellipse([(ax - 8) * s, (ay - 8) * s, (ax + 6) * s, (ay + 6) * s], fill=255)
        c = (ax + ca * 158, ay + sa * 158)
        dr.polygon(P([(c[0] + 36 * np.cos(t) * ca - 19 * np.sin(t) * sa * (1 + 0.16 * np.cos(t)), c[1] + 36 * np.cos(t) * sa + 19 * np.sin(t) * ca * (1 + 0.16 * np.cos(t))) for t in np.linspace(0, 2 * np.pi, 50)], s), fill=255)
    sm = M(spoon)
    img = shadow(img, sm, 7, 10, 6, 0.34, (0.14, 0.10, 0.08))
    img = foil(img, sm, SILVER, width=6, seed=6501, sh=(2, 3, 2, 0.3), rough=0.05)
    bc = (ax + ca * 158, ay + sa * 158)
    uu, vv = (X - bc[0]) * ca + (Y - bc[1]) * sa, -(X - bc[0]) * sa + (Y - bc[1]) * ca
    bowl = np.clip(1.0 - np.hypot(uu / 30, vv / 14.5), 0, 1)
    img = img * (1 - 0.42 * np.clip(bowl * 2.2, 0, 1) * np.clip(0.5 - (uu / 60 + vv / 24), 0, 1))[..., None]
    img = img + (np.exp(-(((uu - 9) / 8) ** 2 + ((vv - 5) / 3.4) ** 2)) * 0.5)[..., None]
    # two lumps of sugar on the lip
    for (sx, sy, an) in ((cx - 84, cy - 66, 0.35), (cx - 52, cy - 94, -0.22)):
        c_, s_ = np.cos(an), np.sin(an)
        sq = lambda k, ox=0.0, oy=0.0: M(lambda dr, s: dr.polygon(P([(sx + ox + (u * c_ - v * s_) * k, sy + oy + (u * s_ + v * c_) * k) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))], s), fill=255))
        side, top = np.maximum(sq(13.5), sq(14.2, -2.5, 4.5)), sq(14.2, -2.5, -3.0)
        img = shadow(img, side, 7, 9, 4, 0.34, (0.14, 0.10, 0.08))
        gr = 1 - 0.55 * (blur(rng(6510).random((H, W)).astype(F), 0.8) - 0.5)
        img = comp(img, np.clip(C('#D8D2C8')[None, None, :] * gr[..., None], 0, 1), side)
        img = comp(img, np.clip(C('#FFFDF8')[None, None, :] * gr[..., None], 0, 1), blur(top, 0.7))
    # the glass and the tea
    img = glass(img, X, Y, cx - 2, cy + 6, (450, 800, 3600), 50, 72, 168, 138, '#B4581B', 6520)
    k = 3600 / (3600 - 138.0)
    lx, ly = 450 + (cx - 2 - 450) * k, 800 + (cy + 6 - 800) * k
    surf = disc(X, Y, lx, ly, 62)
    keep = img.copy()
    for (a0, L_, wd, ox, oy, cl, sd) in ((0.5, 44, 11.5, -18, 10, '#4F8B3C', 6521), (-0.75, 38, 10.5, -14, 12, '#62A049', 6522), (2.3, 26, 8.0, -16, 11, '#5A9643', 6523)):
        p0 = (lx + ox, ly + oy)
        img = leaf_layer(img, p0, (p0[0] + L_ * np.cos(a0), p0[1] + L_ * np.sin(a0)), wd, cl, sd, sh=(2, 4, 3, 0.35))
    img = comp(keep, img, surf)
    # a little froth of bubbles against the glass
    r = rng(6530)
    for _ in range(16):
        a = r.uniform(1.6, 3.4)
        bx_, by_, br = lx + 57 * np.cos(a) * r.uniform(0.92, 1.0), ly + 57 * np.sin(a) * r.uniform(0.92, 1.0), r.uniform(1.2, 3.0)
        rg = np.exp(-((np.hypot(X - bx_, Y - by_) - br) / 0.7) ** 2)
        img = img + (rg * 0.30)[..., None] * C('#FFE0B4')
    return np.clip(img, 0, 1)


def d_khabar():
    from designs_l import wood_tex
    X, Y = grid(H, W)
    # ---- the café table: dark walnut, waxed
    g = wood_tex(6401, False)
    fine = norm01(blur_xy(fbm(H, W, 420, 2, 6407), 26, 0.7))
    img = C('#5A3622')[None, None, :] * (g ** 2.2 * (0.86 + 0.28 * fbm(H, W, 5, 4, 6402)) * (0.80 + 0.36 * fine))[..., None]
    img = np.clip(img * (1.12 - 0.30 * (X / W * 0.4 + Y / H * 0.6))[..., None], 0, 1)

    # ---- the page, its edge cut by the press's serrated knife, with a fold across the middle
    x0, x1, y0, y1 = 40.0, 860.0, 44.0, 1564.0
    fold = 1098.0

    def sheet(d, s):
        zig = [(x, y0 + (2.2 if i % 2 else 0)) for i, x in enumerate(np.arange(x0, x1 + 1, 5.0))]
        zag = [(x, y1 - (2.2 if i % 2 else 0)) for i, x in enumerate(np.arange(x1, x0 - 1, -5.0))]
        d.polygon(P(zig + zag, s), fill=255)
    page = M(sheet)
    under = shift(page, 5, 6)
    img = shadow(img, np.maximum(page, under), 8, 14, 15, 0.55)
    stock = newsprint(6403)
    img = comp(img, stock * 0.86, under)                       # a second sheet just showing beneath
    img = shadow(img, page, 1, 2, 2, 0.35)
    ed = cv2.distanceTransform((page > 0.5).astype(np.uint8), cv2.DIST_L2, 5).astype(F)
    tan = np.exp(-ed / 46.0) * (0.55 + 0.6 * fbm(H, W, 9, 3, 6404))
    sheet_ = stock * (1 - 0.20 * tan[..., None] * np.array([0.35, 0.75, 1.5], F))
    # yesterday's type showing faintly through from the other side of the paper
    back = Press(2)
    lorem = 'فرحة كبيرة والناس كلها متجمعة والمزيكا شغالة والضحكة مالية المكان والأهل والصحاب حواليهم من كل ناحية '
    for xr in (806, 560, 314):
        back.para(xr, 318, 222, lorem * 15, 'Amiri-Regular', 21, 27)
    sheet_ = sheet_ * (1 - 0.034 * blur(back.mask()[:, ::-1], 1.0) * sstep(300, 370, Y) * sstep(1086, 1056, Y))[..., None]
    # the fold: light catches its upper lip, the lower half falls away a little
    crease = np.exp(-((Y - fold) / 1.1) ** 2) * (0.7 + 0.6 * fbm(H, W, 60, 2, 6405))
    sheet_ = sheet_ * (1 + 0.035 * np.exp(-((Y - fold + 13) / 11) ** 2) - 0.075 * np.exp(-np.clip(Y - fold, 0, None) / 40) * (Y > fold) - 0.15 * crease)[..., None]
    img = comp(img, np.clip(sheet_, 0, 1), page)

    # ---- the page is set: masthead, date line, columns
    ink = Press(3)
    ink.text(450, 77, 'جريدة بتطلع لما يكون فيه فرحة', 'Amiri-Bold', 23)
    for sg in (-1, 1):
        ink.rule(*sorted((450 + sg * 162, 450 + sg * 366)), 79, 1.3)
    ink.text(450, 166, 'الخبر السعيد', 'ArefRuqaa-Bold', 142)
    ink.rule(84, 816, 268, 3.4)
    ink.rule(84, 816, 273.5, 1.2)
    ink.text(812, 290, 'العدد الأول', 'Amiri-Bold', 21, 'rm')
    ink.text(450, 291, 'THE HAPPY NEWS', 'Cormorant', 20, rtl=False, track=3.2, stroke=0.35)
    ink.text(88, 290, 'طبعة خاصة جدًا', 'Amiri-Bold', 21, 'lm')
    ink.rule(84, 816, 308, 1.2)
    # below the fold
    ink.rule(84, 816, 1110, 1.2)
    ink.rule(84, 816, 1115, 3.2)
    px0, px1, py0, py1 = 344, 816, 1131, 1325
    ink.para(814, 1347, 468, 'سما القاهرة إمبارح بالليل، والفرحة باينة من آخر الشارع.', 'Amiri-Regular', 20, 26)
    ink.vrule(330, 1131, 1300)
    ink.vrule(580, 1366, 1514)
    head = 32
    ink.text(814, 1376, 'النشرة الجوية', 'ArefRuqaa-Bold', head, 'rm')
    ink.para(814, 1416, 222, 'فرحة غامرة على كل المحافظات، وبتزيد بالليل. فرصة كبيرة لدموع السعادة عند الأمهات، ودرجة الحرارة على حسب الرقص. البسوا جزمة مريحة.', 'Amiri-Regular', 20.5, 24.5)
    ink.text(568, 1376, 'وصفة العدد', 'ArefRuqaa-Bold', head, 'rm')
    ink.para(568, 1416, 212, 'المقادير: أهل كتير، وصحاب أكتر، ومزيكا عالية، وكوباية شاي. الطريقة: قلّبهم مع بعض لحد الفجر، وقدّمهم بابتسامة.', 'Amiri-Regular', 20.5, 24.5, 1)
    ink.text(316, 1149, 'إعلانات مبوّبة', 'ArefRuqaa-Bold', head, 'rm')
    y = ink.para(316, 1191, 230, 'مطلوب: ناس بتحب الفرحة. الخبرة مش شرط، والضحكة لازم.', 'Amiri-Regular', 20.5, 25, 1)
    ink.rule(160, 242, y - 9, 1.0)
    ink.para(316, y + 15, 230, 'مفقود: نوم أهل البيت، من أسبوعين. اللي يلاقيه ياخده.', 'Amiri-Regular', 20.5, 25, 1)
    ink.rule(356, 816, 1526, 1.2)
    ink.text(586, 1543, 'ممنوع لفّ الطعمية في العدد ده', 'Amiri-Bold', 21)
    type_ = ink.mask()
    # the photograph, broken into dots
    q = 3
    ph = halftone(night_photo((px1 - px0) * q, (py1 - py0) * q, 6410), 4.1 * q)
    ph = cv2.resize(ph, (px1 - px0, py1 - py0), interpolation=cv2.INTER_AREA)
    type_[py0:py1, px0:px1] = np.maximum(type_[py0:py1, px0:px1], ph)
    frame = M(lambda d, s: d.rectangle([px0 * s, py0 * s, px1 * s, py1 * s], outline=255, width=int(1.6 * s)))
    type_ = np.maximum(type_, frame)
    # black ink: a hair of spread, thin where the paper was uneven
    speck = blur(rng(6412).random((H, W)).astype(F), 0.7)
    cover = 0.84 + 0.16 * sstep(0.25, 0.65, fbm(H, W, 20, 4, 6411)) - 0.34 * sstep(0.60, 0.72, speck)
    a = np.clip(type_ * 1.04, 0, 1) * cover * page
    img = comp(img, np.zeros_like(img) + C('#231D1A'), np.clip(a, 0, 1) * 0.95)
    # second colour: the «عاجل» block and its rules, in red
    red = Press(3)
    red.d.rectangle([394 * 3, 324 * 3, 506 * 3, 366 * 3], fill=255)
    for sg in (-1, 1):
        red.rule(*sorted((450 + sg * 68, 450 + sg * 250)), 343, 2.2)
        red.rule(*sorted((450 + sg * 68, 450 + sg * 250)), 349, 1.0)
    ko = Press(3)
    ko.text(450, 341, 'عاجل', 'ArefRuqaa-Bold', 36)
    rm = np.clip(red.mask() - ko.mask(), 0, 1)
    img = comp(img, np.zeros_like(img) + C('#B3202B'), np.clip(rm * cover, 0, 1) * 0.94)

    # ---- the tea, set down on the corner of the page
    img = tea_set(img, X, Y, 208.0, 1452.0)
    # morning light across the table
    img = img * (1.05 - 0.13 * np.clip((X * 0.45 + Y * 0.75) / 1500, 0, 1.2))[..., None]
    return finish(img, 0.14, 0.008, 6490)
