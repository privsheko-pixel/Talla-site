"""Invitation backgrounds, part K: bougainvillea over an Alexandrian balcony, a Gulf navigator's astrolabe under the stars, Egyptian cotton at dawn."""
import numpy as np
import cv2
from PIL import Image, ImageDraw
from kit import *  # noqa: F401,F403
from kit import shadow, shift, PAL, H, W, C, F, P, M, rgba, foil, paint, layer, vgrad, glow, plaster, star_points, ellipse, line, bez, bez3, emboss, finish, fbm, blur, grain, comp, gold_render, grid, rng, warp, hexc, normals, lambert, spec, ramp, norm01, stars_field, sparkle_pts
from lib import GOLD
from designs_g import sstep, path_frame, resample, limewash
from designs_h import ystops


def mix(a, b, t):
    a, b = np.array(C(a) if isinstance(a, str) else a, F), np.array(C(b) if isinstance(b, str) else b, F)
    return np.clip(a * (1 - t) + b * t, 0, 1)


def rgb255(c):
    return tuple(int(round(v * 255)) for v in c)


def affine(pts, cx, cy, ang, sx=1.0, sy=1.0, skew=0.0):
    """Local points -> canvas: scale, skew, rotate by ang, move to (cx, cy)."""
    ca, sa = np.cos(ang), np.sin(ang)
    out = []
    for x, y in pts:
        x, y = x * sx + y * skew, y * sy
        out.append((cx + x * ca - y * sa, cy + x * sa + y * ca))
    return out


# ------------------------------------------------------------------ Egyptian: bougainvillea pouring over an Alexandrian balcony on a sunny afternoon
MAG = ['#C2185B', '#D81B60', '#E0337A', '#B3155A', '#E54C8C', '#CF2A6E', '#D63384']
LEAF = ['#3E7B3A', '#4A8A42', '#2F6630', '#5B9A4E', '#447F3C']


def bract_shape(L, Wd, n=16):
    """Bougainvillea bract in local coordinates: attached at (0,0), pointing along +x, widest past the middle."""
    up, dn = [], []
    for i in range(n + 1):
        u = i / n
        w = Wd * np.sin(np.pi * min(1.0, u ** 1.25)) ** 0.78
        up.append((u * L, -w))
        dn.append((u * L, w))
    return up + dn[::-1]


def leaf_shape(L, Wd, n=14):
    up, dn = [], []
    for i in range(n + 1):
        u = i / n
        w = Wd * np.sin(np.pi * u ** 0.8) ** 0.9 * (1 - 0.15 * u)
        up.append((u * L, -w))
        dn.append((u * L, w))
    return up + dn[::-1]


def bougainvillea(d, s, items):
    """Paint clusters and leaves (already depth-sorted) on an RGBA ImageDraw.
    items: ('b', cx, cy, ang, L, tilt, col, shade) or ('l', cx, cy, ang, L, tilt, col, shade) or ('st', pts, w, col)."""
    for it in items:
        if it[0] == 'st':
            _, pts, w_, col = it
            d.line(P(pts, s), fill=rgb255(col) + (255,), width=max(1, int(w_ * s)), joint='curve')
            continue
        kind, cx, cy, ang, L, tilt, col, sh = it
        if kind == 'l':
            base = np.array(C(col), F) * sh
            pts = affine(leaf_shape(L, L * 0.36), cx, cy, ang, 1.0, tilt)
            d.polygon(P(pts, s), fill=rgb255(np.clip(base * 0.82, 0, 1)) + (255,))
            half = affine([(x, min(0.0, y)) for x, y in leaf_shape(L, L * 0.36)], cx, cy, ang, 1.0, tilt)
            d.polygon(P(half, s), fill=rgb255(np.clip(base * 1.12, 0, 1)) + (255,))
            rib = affine([(L * 0.05, 0), (L * 0.92, 0)], cx, cy, ang, 1.0, tilt)
            d.line(P(rib, s), fill=rgb255(np.clip(base * 0.62, 0, 1)) + (220,), width=max(1, int(1.1 * s)))
            continue
        # a cluster of three papery bracts round a tiny cream flower
        base = np.array(C(col), F)
        for k in range(3):
            a = ang + k * 2.094 + (np.sin(cx * 0.37 + k * 1.9) * 0.22)
            Lk = L * (0.9 + 0.2 * abs(np.sin(cy * 0.21 + k)))
            shp = bract_shape(Lk, Lk * 0.62)
            lit = sh * (1.0 + 0.16 * np.cos(a + 2.4))            # bracts facing the sun (top left) are brighter
            pts = affine(shp, cx, cy, a, 1.0, 1.0)
            pts = [(cx + (x - cx), cy + (y - cy) * tilt) for x, y in pts]
            edge = np.clip(mix(base, '#FFD3E6', 0.30) * lit * 1.05, 0, 1)
            d.polygon(P(pts, s), fill=rgb255(edge) + (255,))
            inner = affine([(x * 0.86, y * 0.8) for x, y in shp], cx, cy, a, 1.0, 1.0)
            inner = [(cx + (x - cx), cy + (y - cy) * tilt) for x, y in inner]
            d.polygon(P(inner, s), fill=rgb255(np.clip(base * lit, 0, 1)) + (255,))
            core = affine([(x * 0.42, y * 0.5) for x, y in shp], cx, cy, a, 1.0, 1.0)
            core = [(cx + (x - cx), cy + (y - cy) * tilt) for x, y in core]
            d.polygon(P(core, s), fill=rgb255(np.clip(base * 0.74 * lit, 0, 1)) + (255,))
            for v in (-0.22, 0.0, 0.22):
                vp = affine([(Lk * 0.1, 0), (Lk * 0.5, v * Lk * 0.35), (Lk * 0.8, v * Lk * 0.5)], cx, cy, a, 1.0, 1.0)
                vp = [(cx + (x - cx), cy + (y - cy) * tilt) for x, y in vp]
                d.line(P(vp, s), fill=rgb255(np.clip(base * 0.7 * lit, 0, 1)) + (150,), width=max(1, int(0.8 * s)))
        if L > 15 and (int(cx * 7 + cy * 13) % 10) < 3:
            r_ = L * 0.11
            for k in range(5):
                a = ang + k * 1.2566
                ellipse(d, s, cx + np.cos(a) * r_, cy + np.sin(a) * r_ * tilt, r_ * 0.75, r_ * 0.75, fill=(250, 246, 230, 255))
            ellipse(d, s, cx, cy, r_ * 0.55, r_ * 0.55, fill=(236, 214, 120, 255))


def spray(r, p0, p1, p2, p3, depth, density=1.0, leafy=0.45, size=1.0, droop=0.0):
    """One hanging branch: a woody stem along a cubic curve, clusters and leaves along it."""
    pts = resample(bez3(p0, p1, p2, p3, 80), 2.0)
    p, t, n, s_ = path_frame(pts)
    items = []
    stem_col = mix('#6B4A2E', '#2F2A1E', 0.2 + 0.5 * depth)
    items.append(('st', [tuple(q) for q in p], 2.2 * size, stem_col))
    step = 15 / density
    k = 0
    pos = r.random() * step
    while pos < s_[-1]:
        i = int(np.searchsorted(s_, pos))
        i = min(i, len(p) - 1)
        side = 1 if k % 2 == 0 else -1
        off = side * (6 + r.random() * 18) * size
        cx, cy = p[i] + n[i] * off + r.normal(0, 3, 2)
        shade = (0.62 + 0.38 * (1 - depth)) * (0.9 + 0.2 * r.random())
        frac = pos / max(1.0, s_[-1])
        if r.random() < leafy:
            ang = np.arctan2(t[i][1], t[i][0]) + side * (0.6 + r.random() * 0.7) + droop
            items.append(('l', cx, cy, ang, (24 + r.random() * 16) * size, 0.55 + 0.45 * r.random(), LEAF[r.integers(len(LEAF))], shade * 0.95))
        else:
            L = (14 + r.random() * 9) * size * (1.0 - 0.25 * frac)
            items.append(('b', cx, cy, r.random() * 6.28, L, 0.55 + 0.45 * r.random(), MAG[r.integers(len(MAG))], shade))
        pos += step * (0.6 + 0.8 * r.random())
        k += 1
    return items


def iron_rail():
    """Wrought-iron railing: rails, plain balusters and lyre panels of C-scrolls with volutes."""
    def fn(d, s):
        d.rectangle([0, 40 * s, W * s, 52 * s], fill=255)
        d.rectangle([0, 166 * s, W * s, 176 * s], fill=255)
        d.rectangle([0, 154 * s, W * s, 158 * s], fill=255)
        for bx in range(-30, W + 60, 120):
            d.rectangle([(bx - 4) * s, 46 * s, (bx + 4) * s, 170 * s], fill=255)
            for yk in (64, 150):
                ellipse(d, s, bx, yk, 7, 4, fill=255)
            cx = bx + 60
            for sg in (-1, 1):
                # C-scroll from the top rail out to the side and back to the bottom rail
                pts = [(cx + sg * 3, 52)]
                for a in np.linspace(-np.pi / 2, np.pi / 2, 40):
                    pts.append((cx + sg * (4 + 34 * np.cos(a)), 104 + 50 * np.sin(a)))
                pts.append((cx + sg * 3, 156))
                line(d, s, pts, 4.2)
                # volutes curling in at the top and bottom
                for vy, dirn in ((72, 1), (136, -1)):
                    vx = cx + sg * 18
                    sp = []
                    for a in np.linspace(0, 4.2, 30):
                        rr = 11 * (1 - a / 5.2)
                        sp.append((vx + sg * rr * np.cos(a * dirn + np.pi), vy + rr * np.sin(a * dirn + np.pi) * dirn))
                    line(d, s, sp, 3.2)
            # collar tying the two scrolls, and a ring at the middle
            d.rectangle([(cx - 7) * s, 99 * s, (cx + 7) * s, 109 * s], fill=255)
            d.ellipse([(cx - 11) * s, 92 * s, (cx + 11) * s, 116 * s], outline=255, width=int(3 * s))
    return M(fn, 3)


def d_balcony():
    r = rng(1301)
    x, y = grid(H, W)
    # ---- sunlit plaster, warmer and brighter toward the sun at the top left
    wall = limewash('F1DCC2', 1302, amt=0.035)
    sun = np.clip(1.06 - 0.10 * (x / W) - 0.10 * (y / H), 0.88, 1.08)
    wall = wall * sun[..., None]
    wall = comp(wall, np.zeros((H, W, 3), F) + C('F7D9BE'), np.clip(0.25 * (1 - y / H), 0, 1))
    img = wall.copy()
    # ---- the balcony door behind the railing: two louvred shutters in Alexandrian green, in the shade of the balcony above
    recess = (y < 176).astype(F)
    img = img * (1 - 0.13 * recess)[..., None]
    def shutters(d, s):
        for x0, x1 in ((292, 446), (454, 608)):
            d.rectangle([x0 * s, -10 * s, x1 * s, 176 * s], fill=255)
    sm = M(shutters, 2)
    sc = np.zeros((H, W, 3), F) + C('2E716C')
    slat = ((y % 14) < 9).astype(F)
    louv = 0.78 + 0.26 * slat * np.clip((y % 14) / 9, 0, 1)
    frame = ((np.abs(x - 292) < 10) | (np.abs(x - 446) < 10) | (np.abs(x - 454) < 10) | (np.abs(x - 608) < 10)).astype(F)
    louv = np.where(frame > 0, 0.95, louv)
    sc = sc * louv[..., None] * (0.92 + 0.1 * fbm(H, W, 40, 2, 1310))[..., None]
    img = shadow(img, sm, dx=-6, dy=4, s=5, k=0.25)
    img = comp(img, np.clip(sc, 0, 1), sm)
    img = img * (1 - 0.5 * blur(((np.abs(x - 450) < 4) & (y < 176)).astype(F), 1.5))[..., None]

    # ---- the stone slab of the balcony and its two consoles
    slab = np.zeros((H, W), F)
    slab[176:228] = 1
    stone = limewash('F6E9D8', 1303, amt=0.025)
    band = np.ones((H, W), F)
    band[176:184] = 1.10
    band[206:212] = 0.86
    yy = np.arange(H, dtype=F)
    torus = np.clip(1 - ((yy - 219) / 9) ** 2, 0, 1)
    tshade = 0.80 + 0.28 * np.clip((228 - yy) / 18, 0, 1) * torus[...]
    band = band * np.where((yy >= 212) & (yy < 228), tshade, 1.0)[:, None]
    stone = stone * band[..., None]
    # shadow the slab throws on the wall below it, longer to the right (sun from the left)
    sl = np.clip(1 - (y - 228) / (60 + 40 * x / W), 0, 1) * (y >= 226)
    img = img * (1 - 0.30 * blur(sl, 6))[..., None]

    def console(d, s, cx):
        pts = [(cx - 22, 228), (cx + 22, 228), (cx + 22, 246)]
        pts += [(cx + 20 - 8 * np.sin(t * np.pi), 246 + 56 * t) for t in np.linspace(0, 1, 18)]
        pts += [(cx + 6 + 10 * np.cos(a), 316 + 10 * np.sin(a)) for a in np.linspace(0, np.pi * 1.6, 16)]
        pts += [(cx - 8, 300), (cx - 22, 250)]
        d.polygon(P(pts, s), fill=255)
    con = M(lambda d, s: [console(d, s, cx) for cx in (150, 750)], 3)
    img = shadow(img, con, dx=16, dy=20, s=8, k=0.32, color=C('6E4A3A'))
    cn = normals(blur(con, 4), 6)
    csh = 0.78 + 0.32 * lambert(cn, (-0.7, -0.5, 0.5))
    img = comp(img, stone * csh[..., None] * 0.98, con)
    img = comp(img, stone, slab)
    img = img * (1 - 0.18 * np.clip(blur((np.abs(yy - 176) < 1.5).astype(F)[:, None].repeat(W, 1), 1.2), 0, 1))[..., None]

    # ---- plant layers: a mass behind the railing, and sprays that spill over it and pour down the right side
    back, front, low = [], [], []
    for k in range(80):
        cx = r.random() * (W + 80) - 40
        cy = r.random() * 150 - 10
        if 330 < cx < 560:
            cy = cy * 0.35
        if r.random() < 0.3:
            back.append(('l', cx, cy, r.random() * 6.28, 26 + r.random() * 12, 0.6 + 0.4 * r.random(), LEAF[r.integers(len(LEAF))], 0.62))
        else:
            back.append(('b', cx, cy, r.random() * 6.28, 15 + r.random() * 8, 0.6 + 0.4 * r.random(), MAG[r.integers(len(MAG))], 0.66 + 0.15 * r.random()))
    for k in range(24):
        x0 = r.random() * W
        if 340 < x0 < 550:
            continue
        back += spray(r, (x0, -20), (x0 + r.normal(0, 30), 40), (x0 + r.normal(0, 40), 100), (x0 + r.normal(0, 40), 120 + r.random() * 60), 0.8, 1.1, 0.4, 0.9)
    # right cascade: long sprays arching out over the slab and hanging down the wall
    for k, (x0, x3, y3, bow) in enumerate(((560, 860, 640, 60), (620, 900, 760, 40), (700, 820, 700, 70), (760, 930, 600, 20), (520, 780, 500, 90), (640, 880, 860, 30), (820, 900, 820, 10), (600, 760, 430, 80))):
        front += spray(r, (x0, 30), (x0 + bow, 120), (x3 - 40 + bow * 0.4, y3 * 0.55), (x3, y3), 0.15 + 0.1 * (k % 3), 1.25, 0.42, 1.12 - 0.04 * (k % 3), 0.4)
    # left: a shorter fall
    for k, (x0, x3, y3, bow) in enumerate(((240, 40, 470, -60), (180, 110, 420, -30), (300, 150, 340, -70), (120, -20, 520, -40), (60, 60, 380, 0))):
        front += spray(r, (x0, 30), (x0 + bow, 110), (x3 + 30, y3 * 0.6), (x3, y3), 0.2 + 0.08 * k, 1.2, 0.45, 1.05, -0.4)
    # the top edge, over the railing, dense
    for k in range(70):
        cx = r.random() * (W + 60) - 30
        cy = r.random() * 70 + 10
        if 330 < cx < 560 and r.random() < 0.75:
            cy = r.random() * 26 - 4
        front.append(('b', cx, cy, r.random() * 6.28, 17 + r.random() * 9, 0.6 + 0.4 * r.random(), MAG[r.integers(len(MAG))], 0.85 + 0.2 * r.random()))
        if r.random() < 0.35:
            front.append(('l', cx + r.normal(0, 14), cy + r.normal(0, 10), r.random() * 6.28, 26 + r.random() * 10, 0.6 + 0.4 * r.random(), LEAF[r.integers(len(LEAF))], 0.85))
    # depth: things lower on the wall are nearer to us, so paint top to bottom
    front.sort(key=lambda it: -1e9 if it[0] == 'st' else it[2])
    stems = [it for it in front if it[0] == 'st']
    rest = [it for it in front if it[0] != 'st']

    brgb, ba = rgba(lambda d, s: bougainvillea(d, s, back), 2)
    brgb = brgb * (0.78 + 0.2 * fbm(H, W, 60, 2, 1304))[..., None]
    img = shadow(img, ba, dx=10, dy=16, s=6, k=0.28, color=C('5A2E3A'))
    img = comp(img, np.clip(brgb, 0, 1), ba)

    # ---- railing in front of the back mass
    rail = iron_rail()
    rn = normals(blur(rail, 1.6), 5)
    rc = ramp(np.clip(0.25 + 0.75 * lambert(rn, (-0.6, -0.7, 0.4)) + 0.3 * spec(rn, (-0.6, -0.7, 0.5), 30), 0, 1), [(0, hexc('151612')), (0.5, hexc('2C2E28')), (0.8, hexc('5A5C52')), (1, hexc('B9B7A6'))])
    img = shadow(img, rail, dx=12, dy=16, s=4, k=0.35, color=C('4A3428'))
    img = comp(img, rc, rail)

    frgb, fa = rgba(lambda d, s: bougainvillea(d, s, stems + rest), 2)
    tex = 0.9 + 0.14 * fbm(H, W, 90, 3, 1305) + 0.05 * (fbm(H, W, 300, 1, 1306) - 0.5)
    frgb = frgb * tex[..., None]
    # dappled shadow of the whole plant on the warm wall
    img = shadow(img, fa, dx=22, dy=30, s=9, k=0.34, color=C('5A2E44'))
    img = shadow(img, fa, dx=6, dy=8, s=2.5, k=0.25, color=C('3A1E2E'))
    img = comp(img, np.clip(frgb, 0, 1), fa)

    # ---- dappled light from a tree out of frame, kept faint and away from the middle
    img = glow(img, 0, 0, 700, 'FFF3DC', 0.10)

    # ---- a stone ledge near the bottom with a few bracts that have fallen on it
    ledge = np.zeros((H, W), F)
    ledge[1486:1516] = 1
    lst = limewash('F4E6D3', 1308, amt=0.025)
    lb = np.ones(H, F)
    lb[1486:1490] = 1.12
    lb[1506:1516] = 0.82
    img = comp(img, lst * lb[:, None, None], ledge)
    img = img * (1 - 0.24 * blur(((y >= 1516) & (y < 1560)).astype(F) * np.clip(1 - (y - 1516) / 44, 0, 1), 5))[..., None]
    fallen = []
    for k, fx_ in enumerate((180, 236, 610, 668, 700)):
        fallen.append(('b', fx_ + r.normal(0, 6), 1482 + r.normal(0, 2), r.random() * 6.28, 13 + r.random() * 4, 0.32, MAG[k % len(MAG)], 0.95))
    lrgb, la = rgba(lambda d, s: bougainvillea(d, s, fallen), 3)
    img = shadow(img, la, dx=3, dy=3, s=2, k=0.3, color=C('5A2E44'))
    img = comp(img, lrgb, la)
    return finish(img, 0.10, 0.012, 1309)


# ------------------------------------------------------------------ Kuwaiti graduation: a brass astrolabe standing at the bottom of a lapis night, the pole star above
def ring_mask(cx, cy, r0, r1, ss=3):
    return M(lambda d, s: (ellipse(d, s, cx, cy, r1, r1, fill=255), ellipse(d, s, cx, cy, r0, r0, fill=0)), ss)


def polar_xy(cx, cy, r, a):
    return (cx + r * np.cos(a), cy + r * np.sin(a))


# star pointers on the rete: (angle, root radius, tip radius, bend, width)
PTRS = ((-2.70, 432, 340, 0.08, 11), (-2.42, 424, 304, -0.09, 10), (-2.15, 306, 396, 0.1, 9), (-1.88, 440, 356, 0.07, 10),
        (-1.32, 440, 350, -0.07, 10), (-1.04, 306, 398, -0.1, 9), (-0.76, 424, 306, 0.09, 10), (-0.48, 432, 342, -0.08, 11),
        (-2.95, 318, 250, 0.12, 9), (-0.20, 318, 254, -0.12, 9), (-1.60, 192, 276, 0.0, 9))


def brass_shade(mask, width=4, seed=7, light=(-0.45, -0.7, 0.6), k=1.0):
    rgb, a = gold_render(mask, width=width, seed=seed, palette=PAL['brass'], light=light, rough=0.5)
    return np.clip(rgb * k, 0, 1), a


def d_astrolabe():
    r = rng(1401)
    x, y = grid(H, W)
    # ---- lapis night: deep ultramarine with soft mottling and a few pale calcite veins
    img = ystops([(0, '0D1850'), (380, '13226A'), (900, '1A2C7A'), (1250, '1A2A72'), (1600, '0F1A4C')])
    mott = fbm(H, W, 6, 5, 1402)
    img = img * (0.93 + 0.12 * mott)[..., None]
    # pole-star grid: faint dotted circles round the pole and a few hour lines
    PX, PY = 468, 104
    dots = np.zeros((H, W), F)
    for R_ in (210, 400, 600, 820, 1060, 1320):
        n_ = int(2 * np.pi * R_ / 11)
        for a in np.linspace(0, 2 * np.pi, n_, endpoint=False):
            px, py = int(PX + R_ * np.cos(a)), int(PY + R_ * np.sin(a))
            if 0 <= px < W and 0 <= py < H:
                dots[py, px] = 1
    for a in np.deg2rad(np.arange(15, 180, 30)):
        for t in np.arange(60, 1700, 9):
            px, py = int(PX + t * np.cos(a)), int(PY + t * np.sin(a))
            if 0 <= px < W and 0 <= py < H:
                dots[py, px] = 1
    dots = blur(dots, 0.8) * 2.2
    img = comp(img, np.zeros((H, W, 3), F) + C('C9A85C'), np.clip(dots, 0, 1) * 0.30 * np.clip(1.2 - y / 1300, 0.25, 1)[...])
    # stars like gold flecks in the stone
    st = stars_field(520, 1405, 0, 1500, 1.0)
    img = img + np.clip(st, 0, 1.5)[..., None] * C('FFE7B0') * 0.75
    fl = (r.random((H, W)) > 0.9985).astype(F)
    img = comp(img, np.zeros((H, W, 3), F) + C('D8B060'), blur(fl, 0.6) * 0.9)

    # ---- the Little Bear, hanging from the pole star
    ub = [(468, 104), (424, 128), (386, 146), (350, 176), (300, 168), (286, 210), (340, 220), (350, 176)]
    cl = M(lambda d, s: d.line(P(ub, s), fill=255, width=max(1, int(1.3 * s))), 3)
    img = comp(img, np.zeros((H, W, 3), F) + C('E6C877'), cl * 0.55)
    for k, (sx_, sy_) in enumerate(ub[:7]):
        rr = 13 if k == 0 else 6 + 2 * (k in (4, 6))
        sp = M(lambda d, s, sx_=sx_, sy_=sy_, rr=rr: d.polygon(P(sparkle_pts(sx_, sy_, rr, 0.16), s), fill=255), 3)
        img = glow(img, sx_, sy_, rr * 2.2, 'FFE9B8', 0.35 if k == 0 else 0.12)
        img = comp(img, np.zeros((H, W, 3), F) + C('FFF4D6'), sp)
    img = glow(img, 468, 104, 120, 'FFE3A0', 0.10)
    # Cassiopeia low at the right, a few loose bright stars
    cas = [(690, 170), (724, 214), (770, 192), (806, 236), (842, 206)]
    cm_ = M(lambda d, s: d.line(P(cas, s), fill=255, width=max(1, int(1.1 * s))), 3)
    img = comp(img, np.zeros((H, W, 3), F) + C('E6C877'), cm_ * 0.4)
    for sx_, sy_ in cas + [(140, 90), (160, 330), (800, 420), (110, 640), (820, 780)]:
        sp = M(lambda d, s, sx_=sx_, sy_=sy_: d.polygon(P(sparkle_pts(sx_, sy_, 6, 0.18), s), fill=255), 3)
        img = comp(img, np.zeros((H, W, 3), F) + C('FFF1CF'), sp * 0.9)

    # ---- the astrolabe: centre below the card, throne and ring at the top
    CX, CY = 450, 1660
    RL0, RL1, RP = 452, 522, 448            # limb ring, plate (the plate sits right under the limb)
    # warm light thrown on the night around it
    img = glow(img, CX, 1260, 420, '6A5A7A', 0.14)
    body = M(lambda d, s: ellipse(d, s, CX, CY, RL1, RL1, fill=255), 3)

    def throne(d, s):
        # the kursi: a pierced bracket on the rim, with a shackle and the suspension ring
        pts = [(CX - 118, 1158), (CX - 96, 1128), (CX - 70, 1112), (CX - 58, 1086), (CX - 34, 1072), (CX - 22, 1050), (CX, 1040),
               (CX + 22, 1050), (CX + 34, 1072), (CX + 58, 1086), (CX + 70, 1112), (CX + 96, 1128), (CX + 118, 1158)]
        d.polygon(P(pts, s), fill=255)
        d.rectangle([(CX - 12) * s, 1012 * s, (CX + 12) * s, 1046 * s], fill=255)
    th = M(throne, 3)
    th_holes = M(lambda d, s: (ellipse(d, s, CX, 1100, 16, 16, fill=255), ellipse(d, s, CX - 46, 1120, 9, 9, fill=255), ellipse(d, s, CX + 46, 1120, 9, 9, fill=255),
                               d.polygon(P([(CX - 78, 1144), (CX - 64, 1128), (CX - 50, 1144)], s), fill=255), d.polygon(P([(CX + 50, 1144), (CX + 64, 1128), (CX + 78, 1144)], s), fill=255)), 3)
    th = np.clip(th - th_holes, 0, 1)
    ringm = ring_mask(CX, 990, 17, 30)
    img = shadow(img, np.clip(body + th + ringm, 0, 1), dx=8, dy=14, s=14, k=0.45, color=C('050822'))
    # throne and ring in polished brass
    trgb, ta = brass_shade(th, 6, 1406)
    img = comp(img, trgb, ta)
    rrgb, ra = brass_shade(ringm, 7, 1407)
    img = comp(img, rrgb, ra)

    # plate: brushed brass, engraved with the lines of the sky for one latitude
    plate = M(lambda d, s: ellipse(d, s, CX, CY, RL0 + 3, RL0 + 3, fill=255), 3)
    pr = np.hypot(x - CX, y - CY)
    pa = np.arctan2(y - CY, x - CX)
    brush = fbm(H, W, 3, 3, 1408) * 0.5 + 0.5 * np.sin(pr * 0.9 + fbm(H, W, 20, 2, 1409) * 4) * 0.08
    pcol = ramp(np.clip(0.36 + 0.16 * np.cos(pa + 2.3) * np.clip(pr / RP, 0, 1) + 0.16 * (brush - 0.5), 0, 1), PAL['brass'])
    pcol = pcol * np.array([0.80, 0.74, 0.66], F)
    pcol = pcol * (1 - 0.25 * np.clip((pr - RP + 30) / 30, 0, 1))[..., None]
    img = comp(img, pcol, plate)

    def engrave(d, s):
        w_ = 1.5
        for rr in (RP * 0.43, RP * 0.65):
            ellipse(d, s, CX, CY, rr, rr, outline=255, width=max(1, int(w_ * s)))
        # almucantars: circles of equal altitude, crowding toward the zenith
        for i in range(10):
            cy_ = CY - 150 - 30 * i
            rr = 380 - 38 * i
            ellipse(d, s, CX, cy_, rr, rr * 0.98, outline=255, width=max(1, int(1.1 * s)))
        # azimuth arcs through the zenith
        zx, zy = CX, CY - 470
        for k in range(-5, 6):
            if k == 0:
                d.line(P([(zx, zy), (CX, CY)], s), fill=255, width=max(1, int(1.1 * s)))
                continue
            cx_ = zx + k * 210
            rr = np.hypot(cx_ - zx, 0) * 1.0 + 0.1
            ellipse(d, s, cx_, zy + 60, rr, rr * 1.25, outline=255, width=max(1, int(0.9 * s)))
    eng = M(engrave, 3) * plate
    img = img * (1 - 0.42 * eng)[..., None]
    img = img + (shift(eng, 1, 1) * (1 - eng) * 0.10)[..., None] * C('FFE7B0')

    # limb: a raised rim with the degree scale
    limb = ring_mask(CX, CY, RL0, RL1)
    lrgb, la = brass_shade(limb, 12, 1410, k=1.10)
    img = shadow(img, limb, dx=0, dy=0, s=6, k=0.35)
    img = comp(img, lrgb, la)

    def scale(d, s):
        ellipse(d, s, CX, CY, 466, 466, outline=255, width=max(1, int(1.3 * s)))
        ellipse(d, s, CX, CY, 506, 506, outline=255, width=max(1, int(1.3 * s)))
        for deg in range(0, 360):
            a = np.deg2rad(deg)
            r0 = 466 if deg % 5 else 466
            r1 = 476 if deg % 5 else (486 if deg % 10 else 494)
            d.line(P([polar_xy(CX, CY, r0, a), polar_xy(CX, CY, r1, a)], s), fill=255, width=max(1, int((0.9 if deg % 5 else 1.3) * s)))
            if deg % 10 == 5:
                px, py = polar_xy(CX, CY, 499, a)
                ellipse(d, s, px, py, 2.2, 2.2, fill=255)
    sc_ = M(scale, 3) * limb
    img = img * (1 - 0.5 * sc_)[..., None]
    img = img + (shift(sc_, 1, 1) * (1 - sc_) * 0.12)[..., None] * C('FFF0C8')

    # rete: the pierced star map that turns over the plate
    def rete(d, s):
        ellipse(d, s, CX, CY, RP - 2, RP - 2, outline=255, width=int(16 * s))
        ec_y, ec_r = CY - 128, 322
        ellipse(d, s, CX, ec_y, ec_r, ec_r, outline=255, width=int(24 * s))
        d.line(P([(CX, CY - RP + 6), (CX, CY)], s), fill=255, width=int(14 * s))
        # quatrefoil on the meridian bar
        for (qx, qy) in ((CX, CY - RP + 70), (CX, CY - 250)):
            for a in range(4):
                ang = a * np.pi / 2
                ellipse(d, s, qx + 13 * np.cos(ang), qy + 13 * np.sin(ang), 11, 11, outline=255, width=int(5 * s))
        # star pointers: flame-shaped tongues rooted in the tracery
        for (ang, r0, r1, bend, wd) in PTRS:
            a0, a1 = ang, ang + bend
            p0 = polar_xy(CX, CY, r0, a0)
            p2 = polar_xy(CX, CY, r1, a1)
            mid = polar_xy(CX, CY, (r0 + r1) / 2, (a0 + a1) / 2 + bend * 0.6)
            pts = bez(p0, mid, p2, 24)
            pf, tf, nf, _ = path_frame(pts)
            left, right = [], []
            for i, (pp, nn) in enumerate(zip(pf, nf)):
                u = i / (len(pf) - 1)
                w_ = wd * (1 - u) ** 0.9 * (0.6 + 0.4 * np.sin(np.pi * min(1, u * 1.6 + 0.2)))
                left.append(tuple(pp + nn * w_))
                right.append(tuple(pp - nn * w_))
            d.polygon(P(left + right[::-1], s), fill=255)
            ellipse(d, s, p0[0], p0[1], wd * 0.9, wd * 0.9, fill=255)
        # scrolls tying the ecliptic to the outer ring
        for sg in (-1, 1):
            for a_ in (-2.25, -1.62):
                a = a_ if sg < 0 else -np.pi - a_
                p0 = polar_xy(CX, CY, RP - 8, a)
                p1 = polar_xy(CX, ec_y, ec_r + 10, a + sg * 0.08)
                mid = ((p0[0] + p1[0]) / 2 + sg * 26, (p0[1] + p1[1]) / 2 - 10)
                d.line(P(bez(p0, mid, p1, 20), s), fill=255, width=int(7 * s), joint='curve')
    rm = M(rete, 3)
    holes = M(lambda d, s: [ellipse(d, s, *polar_xy(CX, CY - 128, 322, a), 4, 4, fill=255) for a in np.linspace(-np.pi, 0, 13)], 3)
    rm = np.clip(rm - holes, 0, 1) * body
    img = shadow(img, rm, dx=5, dy=8, s=4, k=0.55, color=C('1A0E04'))
    rgb_, a_ = brass_shade(rm, 4, 1411, k=1.16)
    img = comp(img, rgb_, a_)
    # the star at each pointer's tip
    for (ang, _, r1, bend, _) in PTRS:
        tx, ty = polar_xy(CX, CY, r1, ang + bend)
        if ty < H - 4:
            img = glow(img, tx, ty, 9, 'FFF3D2', 0.55)
    # the rule, a straight bar across the face
    ra_ = -2.05
    ux, uy = np.cos(ra_), np.sin(ra_)
    nx, ny = -uy, ux
    tip = (CX + ux * 512, CY + uy * 512)
    rule = M(lambda d, s: d.polygon(P([(CX + nx * 17, CY + ny * 17), (CX + ux * 440 + nx * 17, CY + uy * 440 + ny * 17), tip, (CX + ux * 440 - nx * 17, CY + uy * 440 - ny * 17), (CX - nx * 17, CY - ny * 17)], s), fill=255), 3)
    img = shadow(img, rule, dx=6, dy=10, s=5, k=0.5, color=C('1A0E04'))
    rrgb2, ra2 = brass_shade(rule, 5, 1412, k=1.14)
    # a fine centre line engraved along it
    cline = M(lambda d, s: d.line(P([(CX, CY), (CX + ux * 470, CY + uy * 470)], s), fill=255, width=max(1, int(1.2 * s))), 3) * rule
    rrgb2 = rrgb2 * (1 - 0.45 * cline)[..., None]
    img = comp(img, rrgb2, ra2)
    # warm sheen across the metal
    sheen = np.exp(-((x - 300) ** 2 + (y - 1300) ** 2) / (2 * 260 ** 2)) * body
    img = img + (sheen * 0.10)[..., None] * C('FFE2A8')
    return finish(img, 0.16, 0.012, 1413)


# ------------------------------------------------------------------ Egyptian newborn: open cotton bolls at dawn, shot close with a soft background
def put(img, rgb, a, x0, y0, dof=0.0, haze=0.0, hcol=None):
    """Composite a local patch at (x0, y0), optionally out of focus and hazed toward hcol."""
    if dof > 0:
        pad = int(dof * 3) + 2
        A = np.pad(a, pad)
        Rp = np.pad(rgb * a[..., None], ((pad, pad), (pad, pad), (0, 0)))
        A2 = blur(A, dof)
        Rp = np.stack([blur(Rp[..., i], dof) for i in range(3)], -1)
        rgb, a = Rp / np.maximum(A2[..., None], 1e-4), A2
        x0, y0 = x0 - pad, y0 - pad
    if haze and hcol is not None:
        rgb = rgb * (1 - haze) + np.array(hcol, F) * haze
    h, w = a.shape
    xs, ys, xe, ye = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
    if xs >= xe or ys >= ye:
        return img
    aa = np.clip(a[ys - y0:ye - y0, xs - x0:xe - x0], 0, 1)[..., None]
    img[ys:ye, xs:xe] = img[ys:ye, xs:xe] * (1 - aa) + np.clip(rgb[ys - y0:ye - y0, xs - x0:xe - x0], 0, 1) * aa
    return img


def local_draw(S, fn, ss=2):
    im = Image.new('RGBA', (S * ss, S * ss), (0, 0, 0, 0))
    fn(ImageDraw.Draw(im), ss)
    im = im.resize((S, S), Image.LANCZOS)
    a = np.asarray(im).astype(F) / 255
    return a[..., :3], a[..., 3]


def boll(R, ang, seed, light=(0.5, -0.6, 0.62), warm=0.0, burr=True):
    """An open cotton boll: four or five fluffy locks bursting from a dry brown burr. Returns rgb, alpha, half-size."""
    r = rng(seed)
    n_loc = 4 if r.random() < 0.45 else 5
    S = int(R * 4.2) // 2 * 2
    c = S / 2
    yy, xx = np.mgrid[0:S, 0:S].astype(F)
    # the burr: pointed dry bracts between the locks, curling outward
    def draw_burr(d, s):
        for k in range(n_loc):
            a = ang + (k + 0.5) * 2 * np.pi / n_loc + r.normal(0, 0.08)
            L = R * (1.24 + 0.2 * r.random())
            curl = 0.3 * (1 if r.random() < 0.5 else -1)
            pts_l, pts_r = [], []
            for i in range(13):
                u = i / 12
                w_ = R * 0.24 * (1 - u) ** 0.8 + 0.5
                aa = a + curl * u * u
                px, py = c + np.cos(aa) * L * u, c + np.sin(aa) * L * u
                pts_l.append((px - np.sin(aa) * w_, py + np.cos(aa) * w_))
                pts_r.append((px + np.sin(aa) * w_, py - np.cos(aa) * w_))
            d.polygon(P(pts_l + pts_r[::-1], s), fill=(84, 54, 34, 255))
            d.line(P(pts_l, s), fill=(150, 112, 78, 255), width=max(1, int(1.4 * s)))
        ellipse(d, s, c, c, R * 0.3, R * 0.3, fill=(70, 44, 28, 255))
    brgb, ba = local_draw(S, draw_burr, 2) if burr else (np.zeros((S, S, 3), F), np.zeros((S, S), F))
    nz = fbm(S, S, max(3, S / 22), 3, seed) - 0.5
    nf = fbm(S, S, max(8, S / 4), 2, seed + 1) - 0.5
    fs = []
    for k in range(n_loc):
        a = ang + k * 2 * np.pi / n_loc + r.normal(0, 0.1)
        dist = R * (0.38 + 0.08 * r.random())
        lx, ly = c + np.cos(a) * dist, c + np.sin(a) * dist
        ra, rb = R * (0.62 + 0.1 * r.random()), R * (0.52 + 0.08 * r.random())
        u = (xx - lx) * np.cos(a) + (yy - ly) * np.sin(a) + nz * R * 0.3
        v = -(xx - lx) * np.sin(a) + (yy - ly) * np.cos(a) + nz * R * 0.3
        fs.append(np.clip(1 - (u / ra) ** 2 - (v / rb) ** 2, 0, 1))
    fs = np.sort(np.stack(fs), axis=0)
    fmax, f2 = fs[-1], fs[-2]
    # soft, wispy edge: noise only moves the outline, nothing outside the locks
    m = np.clip((fmax - 0.05 + 0.16 * nf) * 7.0, 0, 1) * np.clip(fmax * 20, 0, 1)
    m = blur(m, max(0.6, R * 0.012))
    hgt = blur(fmax ** 0.8, max(1.0, R * 0.09)) - 0.22 * blur(np.clip(f2 * 3.0, 0, 1) * np.clip(fmax * 3, 0, 1), max(1.0, R * 0.05))
    n = normals(hgt, R * 0.10)
    lam = lambert(n, light)
    t = np.clip(0.34 + 0.72 * lam + 0.06 * nf, 0, 1)
    col = ramp(t, [(0.0, hexc('A99C9E')), (0.35, hexc('D3C9C6')), (0.62, hexc('EFE9E2')), (0.84, hexc('FCF9F4')), (1.0, hexc('FFFFFF'))])
    col = col * (1 + 0.05 * nf)[..., None]
    if warm:
        col = col * (1 - warm) + (col * np.array(C('FFE9D2'), F)) * warm
    # thin fibres at the outline let the light through: brighter there, never a dark rim
    inner = np.clip((blur(m, max(1.0, R * 0.07)) - 0.45) * 2.6, 0, 1)
    edge = np.clip(m * (1 - inner), 0, 1)
    col = col * (1 - edge[..., None]) + (col * 0.4 + np.array(C('FBF6EF'), F) * 0.6) * edge[..., None]
    rim = edge * np.clip((xx - c) / S * 2 + 0.6, 0, 1)
    col = col + (rim * 0.18)[..., None] * C('FFF5E6')
    # the burr sits behind and is shaded by the fluff
    brgb = brgb * (1 - 0.5 * blur(m, max(1.0, R * 0.08)))[..., None]
    # fluff over burr with a proper 'over', so soft edges never pick up black
    a = np.clip(m + ba * (1 - m), 0, 1)
    rgb = (np.clip(col, 0, 1) * m[..., None] + brgb * (ba * (1 - m))[..., None]) / np.maximum(a, 1e-4)[..., None]
    return np.clip(rgb, 0, 1), a, int(c)


def palm_leaf(d, s, cx, cy, L, ang, col, vein, lobes=3):
    """Broad cotton leaf: heart-shaped with shallow lobes, attached at (cx, cy) and pointing along ang."""
    mx, my = cx + np.cos(ang) * L * 0.5, cy + np.sin(ang) * L * 0.5
    pts = []
    for t in np.linspace(-np.pi, np.pi, 90):
        # t = 0 points along the leaf; shallow lobes, a notch at the stalk (t = +-pi)
        lob = np.cos(lobes * t / 2) ** 2
        rr = L * 0.5 * (0.70 + 0.42 * lob ** 3) * (1 - 0.45 * np.exp(-((abs(t) - np.pi) / 0.30) ** 2))
        rr *= 1.0 + 0.10 * np.cos(t)
        pts.append((mx + np.cos(ang + t) * rr * 1.0, my + np.sin(ang + t) * rr * 0.92))
    d.polygon(P(pts, s), fill=col)
    for k in range(-(lobes // 2), lobes // 2 + 1):
        a = ang + k * 0.75
        d.line(P([(cx + np.cos(ang) * L * 0.08, cy + np.sin(ang) * L * 0.08), (mx + np.cos(a) * L * 0.42, my + np.sin(a) * L * 0.42)], s), fill=vein, width=max(1, int(1.1 * s)))


def green_boll(d, s, cx, cy, R, ang):
    pts = []
    for t in np.linspace(0, 2 * np.pi, 40):
        rr = R * (1 - 0.35 * (np.cos(t) + 1) / 2) ** 0.8
        pts.append((cx + np.cos(t + ang) * rr * 0.8, cy + np.sin(t + ang) * rr * 1.1))
    d.polygon(P(pts, s), fill=(118, 146, 84, 255))
    for k in (-1, 0, 1):
        d.line(P([(cx + k * R * 0.25, cy - R * 0.9), (cx + k * R * 0.35, cy + R * 0.7)], s), fill=(84, 110, 60, 200), width=max(1, int(1.2 * s)))
    for k in range(3):
        a = ang + np.pi / 2 + (k - 1) * 0.7
        d.polygon(P([(cx, cy + R * 0.7), (cx + np.cos(a) * R * 0.9 - 6, cy + np.sin(a) * R * 0.9), (cx + np.cos(a) * R * 0.9 + 6, cy + np.sin(a) * R * 0.9)], s), fill=(96, 124, 70, 255))


def cotton_flower(cx, cy, R, seed):
    S = int(R * 3) // 2 * 2
    c = S / 2
    r = rng(seed)
    def fn(d, s):
        for k in range(5):
            a = -np.pi / 2 + k * 2 * np.pi / 5 + r.normal(0, 0.05)
            pts = []
            for t in np.linspace(-1, 1, 30):
                rr = R * (0.2 + 0.8 * (1 - t * t) ** 0.5)
                aa = a + t * 0.62
                pts.append((c + np.cos(aa) * rr, c + np.sin(aa) * rr))
            d.polygon(P([(c, c)] + pts, s), fill=(250, 238, 222, 255))
            d.line(P([(c, c), (c + np.cos(a + 0.3) * R * 0.8, c + np.sin(a + 0.3) * R * 0.8)], s), fill=(230, 196, 196, 255), width=max(1, int(1.2 * s)))
        ellipse(d, s, c, c, R * 0.34, R * 0.34, fill=(186, 92, 118, 255))
        ellipse(d, s, c, c, R * 0.13, R * 0.13, fill=(246, 222, 150, 255))
    rgb, a = local_draw(S, fn, 3)
    yy, xx = np.mgrid[0:S, 0:S].astype(F)
    rr = np.hypot(xx - c, yy - c) / R
    rgb = rgb * (0.88 + 0.12 * np.clip(rr, 0, 1))[..., None]
    rgb = comp(rgb, np.zeros_like(rgb) + C('EDB3C4'), np.clip(0.62 - rr, 0, 1) * 0.8 * (rr > 0.3))
    return rgb, a, int(c)


def d_cotton():
    r = rng(1501)
    x, y = grid(H, W)
    sky = ystops([(0, 'CCD8EA'), (380, 'DDE2EE'), (760, 'EEE8E9'), (1060, 'F6E3D4'), (1300, 'F3D7C3'), (1600, 'E6CBB5')])
    sky = glow(sky, 640, 1150, 360, 'FFEBD2', 0.16)
    sky = glow(sky, 640, 1150, 110, 'FFF6E8', 0.20)
    # very soft high cloud
    cl = blur(np.clip((fbm(H, W, 4, 5, 1502) - 0.5) * 2.5, 0, 1), 6) * np.exp(-((y - 300) / 260) ** 2)
    img = comp(sky, np.zeros((H, W, 3), F) + C('FFFFFF'), cl * 0.35)
    hz = lambda yy_: sky[min(H - 1, max(0, int(yy_))), W // 2]
    # a few loose wisps of cotton drifting in the air, kept to the sides
    for k, (wx, wy, wr) in enumerate(((92, 210, 13), (818, 330, 15), (104, 560, 10), (806, 640, 11), (64, 760, 14), (850, 120, 9), (812, 900, 9))):
        b, ba, c = boll(wr, k * 1.3, 2000 + k, burr=False)
        img = put(img, b, ba * 0.75, wx - c, wy - c, dof=2.4)

    # ---- far field: rows of plants dissolving in the morning haze
    def far(d, s):
        for k in range(260):
            fx_ = r.random() * W
            fy_ = 1190 + r.random() ** 0.7 * 210
            ellipse(d, s, fx_, fy_, 9 + r.random() * 16, 7 + r.random() * 10, fill=(92, 112, 80, 255))
    fr, fa = rgba(far, 2)
    fa = blur(fa, 2.5)
    img = comp(img, fr * 0 + C('A7AE9A'), fa * 0.55 * np.clip((y - 1150) / 80, 0, 1))
    for k in range(150):
        fx_ = int(r.random() * W)
        fy_ = int(1190 + r.random() ** 0.8 * 230)
        R_ = 4 + (fy_ - 1190) / 230 * 7
        b, ba, c = boll(R_, r.random() * 6.28, 1600 + k)
        img = put(img, b, ba, fx_ - c, fy_ - c, dof=1.4, haze=0.45, hcol=hz(fy_))

    # ---- middle distance, a little out of focus
    mid_bolls = [(250, 1250, 30), (330, 1205, 24), (420, 1262, 34), (520, 1220, 26), (600, 1275, 32), (680, 1232, 25), (200, 1340, 36), (470, 1350, 38), (640, 1370, 34), (300, 1400, 30), (560, 1420, 30), (740, 1330, 30)]
    def mid_stems(d, s):
        for bx, by, R_ in mid_bolls:
            pts = bez((bx + r.normal(0, 20), 1600), (bx + r.normal(0, 30), (1600 + by) / 2), (bx, by + R_ * 0.4), 20)
            d.line(P(pts, s), fill=(98, 70, 52, 255), width=max(1, int(4 * s)))
        for k in range(14):
            lx, ly = 150 + r.random() * 620, 1260 + r.random() * 260
            palm_leaf(d, s, lx, ly, 36 + r.random() * 18, r.random() * 6.28, (128, 148, 104, 255), (104, 124, 86, 255), 3 if r.random() < 0.6 else 5)
    mr, ma = rgba(mid_stems, 2)
    mr = mr * (1 - 0.0)
    pre = np.stack([blur(mr[..., i] * ma, 2.2) for i in range(3)], -1)
    ma2 = blur(ma, 2.2)
    mr = pre / np.maximum(ma2[..., None], 1e-4)
    mr = mr * 0.78 + sky * 0.22
    img = comp(img, np.clip(mr, 0, 1), ma2)
    for k, (bx, by, R_) in enumerate(mid_bolls):
        b, ba, c = boll(R_, r.random() * 6.28, 1700 + k)
        img = put(img, b, ba, bx - c, by - c, dof=2.2, haze=0.18, hcol=hz(by))

    # ---- the near plants, sharp: a tall stem rising at each side and a low cluster at the bottom
    near = [(150, 930, 60, 0.3), (86, 1080, 52, 1.6), (212, 1150, 56, 2.4), (118, 1300, 50, 0.9),
            (764, 1000, 58, 2.0), (842, 1132, 50, 0.4), (700, 1186, 46, 1.2), (806, 1310, 54, 2.8),
            (452, 1452, 70, 0.6), (350, 1530, 56, 1.9), (566, 1512, 60, 2.6)]
    def stems(d, s):
        trunks = [((120, 1660), (100, 1360), (170, 1120), (150, 930)), ((128, 1300), (110, 1200), (70, 1130), (86, 1080)), ((140, 1280), (170, 1240), (200, 1200), (212, 1150)),
                  ((800, 1660), (830, 1380), (740, 1180), (764, 1000)), ((790, 1280), (810, 1220), (830, 1170), (842, 1132)), ((785, 1300), (760, 1250), (720, 1220), (700, 1186)),
                  ((806, 1660), (806, 1500), (806, 1400), (806, 1310)), ((118, 1660), (118, 1480), (118, 1380), (118, 1300)),
                  ((452, 1660), (440, 1560), (452, 1500), (452, 1452)), ((350, 1660), (350, 1600), (350, 1560), (350, 1530)), ((566, 1660), (570, 1600), (566, 1550), (566, 1512))]
        for k, (p0, p1, p2, p3) in enumerate(trunks):
            pts = bez3(p0, p1, p2, p3, 40)
            w0, w1 = (7.5, 3.5) if k in (0, 3) else (5, 3)
            for i in range(len(pts) - 1):
                w_ = w0 + (w1 - w0) * i / (len(pts) - 1)
                d.line(P([pts[i], pts[i + 1]], s), fill=(92, 60, 42, 255), width=max(1, int(w_ * s)))
        for (lx, ly, L, a, lb) in ((60, 1210, 84, -2.6, 5), (196, 1010, 70, -0.6, 5), (170, 1400, 76, -0.3, 3), (840, 1050, 80, -0.8, 5), (690, 1290, 72, -2.4, 5), (760, 1420, 70, -1.4, 3), (520, 1580, 64, -0.5, 3), (390, 1600, 70, -2.7, 5)):
            palm_leaf(d, s, lx, ly, L * 0.9, a, (122, 146, 98, 255), (108, 132, 88, 255), 3 if lb == 5 else 5)
        green_boll(d, s, 236, 1066, 18, 0.3)
        green_boll(d, s, 720, 1086, 16, -0.2)
    nr, na = rgba(stems, 2)
    # sunlit edge on stems and leaves
    edge = np.clip(na - shift(na, -2, 2), 0, 1)
    nr = nr + edge[..., None] * C('FFE2B8') * 0.25
    img = shadow(img, na, dx=-4, dy=6, s=5, k=0.12)
    img = comp(img, np.clip(nr, 0, 1), na)
    fl, fla, c = cotton_flower(0, 0, 40, 1550)
    img = put(img, fl, fla, 672 - c, 1060 - c)
    for k, (bx, by, R_, ang) in enumerate(near):
        b, ba, c = boll(R_, ang, 1800 + k, warm=0.15)
        img = put(img, b, ba, bx - c, by - c)

    # ---- two huge, soft bolls right against the lens at the bottom corners
    for (bx, by, R_, s_) in ((30, 1585, 120, 1901), (900, 1560, 104, 1902)):
        b, ba, c = boll(R_, 0.8, s_)
        img = put(img, np.clip(b * 1.04, 0, 1), ba * 0.9, bx - c, by - c, dof=9)
    return finish(img, 0.10, 0.010, 1503)
