"""Invitation backgrounds, part C: Saudi, Kuwaiti, Emirati and Egyptian heritage designs."""
import numpy as np
import cv2
from kit import *  # noqa: F401,F403
from kit import shadow, shift, PAL, H, W, C, F, P, M, rgba, foil, paint, layer, vgrad, glow, plaster, linen, star_points, ellipse, line, bez, bez3, leaf_pts, pointed_arch, emboss, finish, cells_to_img, satin, velvet, fbm, blur, grain, comp, gold_render, grid, rng, warp, smooth, rounded_rect_ring, hexc


# ------------------------------------------------------------------ Sadu weaving (Kuwait, Saudi, UAE)
def sadu_rows(cols, T=10, D=12):
    """Index grid for a Sadu band. Palette slots: 0 dark, 1 light, 2 red, 3 accent, 4 beige."""
    rows = []
    def solid(c, n):
        for _ in range(n):
            rows.append([c] * cols)
    def ribs(c1, c2, n=2):
        for r in range(n):
            rows.append([c1 if (x + r) % 2 == 0 else c2 for x in range(cols)])
    def comb(up, alt, bg, eye):
        for r in range(T):
            row = []
            for x in range(cols):
                p, k = x % (2 * T), x // (2 * T)
                c = bg
                if abs(p - T + 0.5) < r + 1:
                    c = up if k % 2 == 0 else alt
                    if abs(p - T + 0.5) + abs(r - T * 0.62) < T * 0.2:
                        c = eye
                row.append(c)
            rows.append(row)
    def diamonds(outer, inner, bg):
        for r in range(D):
            row = []
            for x in range(cols):
                p = x % D
                dd = abs(p - D / 2 + 0.5) + abs(r - D / 2 + 0.5)
                row.append(inner if dd < D * 0.2 else outer if dd < D / 2 else bg)
            rows.append(row)
    solid(0, 2); ribs(0, 1); solid(1, 1); solid(2, 2)
    comb(2, 0, 1, 3)
    solid(2, 2); ribs(1, 0)
    diamonds(0, 3, 4)
    ribs(0, 1); solid(0, 2)
    return np.array(rows, np.int32)


def sadu_bands(img, pal, top=(70, 6), bottom=True, seed=3, T=10, D=12):
    cw, ch = top[1], top[1]
    cols = W // cw + 1
    g = sadu_rows(cols, T, D)
    rgb, a = cells_to_img(g, pal, cw, ch, 0, top[0], seed)
    img = shadow(img, a, 0, 6, 7, 0.35)
    img = comp(img, rgb, a)
    hb = g.shape[0] * ch
    if bottom:
        rgb2, a2 = cells_to_img(g[::-1], pal, cw, ch, 0, H - top[0] - hb, seed + 7)
        img = shadow(img, a2, 0, -6, 7, 0.35)
        img = comp(img, rgb2, a2)
    return img, top[0] + hb


def d_sadu_blush():
    img = linen('F7EFE8', 4)
    img, yb = sadu_bands(img, ['6E2633', 'FBF3EE', 'C66D7B', 'E8A9A4', 'F2D8D3'], (64, 6), seed=5)
    def fn(d, s):
        cx = W / 2
        for yy in (yb + 70, H - yb - 70):
            line(d, s, [(cx - 170, yy), (cx - 26, yy)], 2.2)
            line(d, s, [(cx + 26, yy), (cx + 170, yy)], 2.2)
            d.polygon(P([(cx, yy - 11), (cx + 11, yy), (cx, yy + 11), (cx - 11, yy)], s), fill=255)
    img = foil(img, M(fn), 'rose', 2, sh=(1, 2, 2, 0.25))
    return finish(img, 0.14)


def d_sadu_heritage():
    img = linen('EADFC9', 6, 0.07)
    img, yb = sadu_bands(img, ['1E1A19', 'F1E8D8', 'A3262B', 'C4622D', 'D7BF98'], (40, 7), seed=8, T=11, D=13)
    def fn(d, s):
        cx = W / 2
        for yy in (yb + 64, H - yb - 64):
            for k in range(-3, 4):
                x = cx + k * 34
                r = 9 if k else 13
                d.polygon(P([(x, yy - r), (x + r, yy), (x, yy + r), (x - r, yy)], s), fill=255)
    img = foil(img, M(fn), 'gold', 2, sh=(1, 3, 3, 0.3))
    return finish(img, 0.18)


# ------------------------------------------------------------------ Najd (Saudi)
def najdi_frieze(d, s, y0, x0, x1, n, up=True, cut=True):
    tw = (x1 - x0) / n
    for i in range(n):
        cx = x0 + tw * (i + 0.5)
        h = tw * 0.8
        if up:
            d.polygon(P([(cx - tw * 0.38, y0), (cx + tw * 0.38, y0), (cx, y0 - h)], s), fill=255)
            if cut:
                d.polygon(P([(cx - tw * 0.15, y0 - tw * 0.12), (cx + tw * 0.15, y0 - tw * 0.12), (cx, y0 - h * 0.6)], s), fill=0)
        else:
            d.polygon(P([(cx - tw * 0.38, y0), (cx + tw * 0.38, y0), (cx, y0 + h)], s), fill=255)
            if cut:
                d.polygon(P([(cx - tw * 0.15, y0 + tw * 0.12), (cx + tw * 0.15, y0 + tw * 0.12), (cx, y0 + h * 0.6)], s), fill=0)


def d_najdi():
    img = plaster('E6D3B3', 3)
    # carved triangle relief in the plaster along the top and bottom
    def relief(d, s):
        for yy in (470, 1268):
            for i in range(30):
                cx = 15 + i * 30
                d.polygon(P([(cx - 11, yy + 10), (cx + 11, yy + 10), (cx, yy - 9)], s), fill=255)
    img = emboss(img, M(relief), 0.5, width=1.4)
    def fn(d, s):
        rounded_rect_ring(d, s, (46, 46, W - 46, H - 46), 4, 4)
        rounded_rect_ring(d, s, (62, 62, W - 62, H - 62), 3, 1.6)
        y0 = 238
        d.rectangle(P([(92, y0), (W - 92, y0 + 11)], s), fill=255)
        najdi_frieze(d, s, y0 - 4, 92, W - 92, 7)
        cx, cy = W / 2, 372
        d.polygon(P([(cx, cy - 34), (cx + 34, cy), (cx, cy + 34), (cx - 34, cy)], s), outline=255, width=int(4 * s))
        d.polygon(P(star_points(cx, cy, 16, 8, 0.55), s), fill=255)
        for k in (-1, 1):
            line(d, s, [(cx + k * 50, cy), (cx + k * 170, cy)], 2.2)
            d.polygon(P([(cx + k * 186, cy - 8), (cx + k * 194, cy), (cx + k * 186, cy + 8), (cx + k * 178, cy)], s), fill=255)
        for i in range(18):
            cx = 92 + (W - 184) / 18 * (i + 0.5)
            d.polygon(P([(cx - 9, y0 + 52), (cx + 9, y0 + 52), (cx, y0 + 32)], s), fill=255)
        d.rectangle(P([(92, y0 + 64), (W - 92, y0 + 68)], s), fill=255)
        yb = 1352
        d.rectangle(P([(92, yb), (W - 92, yb + 4)], s), fill=255)
        d.rectangle(P([(92, yb + 76), (W - 92, yb + 80)], s), fill=255)
        span = W - 184
        m = 14
        tw = span / m
        for i in range(m):
            x0 = 92 + tw * i
            if i % 2 == 0:
                d.polygon(P([(x0 + 5, yb + 68), (x0 + tw - 5, yb + 68), (x0 + tw / 2, yb + 13)], s), fill=255)
            else:
                d.polygon(P([(x0 + 5, yb + 13), (x0 + tw - 5, yb + 13), (x0 + tw / 2, yb + 68)], s), outline=255, width=int(3 * s))
        najdi_frieze(d, s, H - 92, 92, W - 92, 7, cut=True)
    img = foil(img, M(fn), 'gold', 4, sh=(2, 5, 5, 0.42))
    img = glow(img, W / 2, H * 0.52, 420, 'FFF6E4', 0.10)
    return finish(img, 0.22)


def d_najdi_door():
    img = plaster('EFE6D6', 11, 0.06)
    # relief frieze and window slits up top
    def relief(d, s):
        for i in range(31):
            cx = 15 + i * 29
            d.polygon(P([(cx - 11, 150), (cx + 11, 150), (cx, 128)], s), fill=255)
    img = emboss(img, M(relief), 0.6, width=1.5)
    holes = M(lambda d, s: [d.polygon(P([(450 + (k - 2) * 120 - 15, 252), (450 + (k - 2) * 120 + 15, 252), (450 + (k - 2) * 120, 220)], s), fill=255) for k in range(5)])
    img = paint(img, holes, '4A3627', 0.92)
    img = comp(img, np.zeros(3, F), np.clip(holes * blur(shift(1 - holes, 2, 3), 1.5), 0, 1) * 0.5)
    # door opening with raised plaster frame
    x0, x1, y0 = 262, 638, 1012
    fr = M(lambda d, s: d.rectangle(P([(x0 - 34, y0 - 60), (x1 + 34, H + 10)], s), fill=255))
    img = emboss(img, fr, 0.5, width=4)
    img = shadow(img, M(lambda d, s: d.rectangle(P([(x0, y0), (x1, H)], s), fill=255)), 0, 10, 12, 0.35)
    # wooden door leaves
    yy, xx = np.mgrid[0:H, 0:W].astype(F)
    grain_tex = fbm(H, W, 3, 4, 5)
    streak = cv2.resize(cv2.resize(fbm(H, W, 30, 3, 6), (W, 60)), (W, H))
    wood = (0.82 + 0.25 * grain_tex + 0.18 * (streak - 0.5))[..., None] * C('6E4426')
    plank = (np.abs(((xx - x0) % 47) - 23.5) > 22.3).astype(F)
    wood = wood * (1 - 0.35 * plank)[..., None]
    door = M(lambda d, s: d.rectangle(P([(x0, y0), (x1, H)], s), fill=255))
    img = comp(img, wood, door)
    # painted decoration: triangles band, rosettes, stripes
    RED, GRN, YEL, WHT, BLU = '#B5302B', '#2F6B3A', '#E2A72A', '#F1E9D8', '#2C4F8A'
    def paint_fn(d, s):
        cx = (x0 + x1) / 2
        def tri_band(yt, h, n, cols):
            tw = (x1 - x0 - 24) / n
            for i in range(n):
                bx = x0 + 12 + i * tw
                d.polygon(P([(bx, yt + h), (bx + tw, yt + h), (bx + tw / 2, yt)], s), fill=cols[i % len(cols)])
        d.rectangle(P([(x0 + 10, y0 + 18), (x1 - 10, y0 + 24)], s), fill=WHT)
        tri_band(y0 + 28, 46, 8, [RED, GRN])
        d.rectangle(P([(x0 + 10, y0 + 78), (x1 - 10, y0 + 84)], s), fill=WHT)
        for row in range(4):
            ry = y0 + 150 + row * 116
            for col in (-1, 1):
                rx = cx + col * 92
                ellipse(d, s, rx, ry, 44, 44, fill=WHT)
                for k in range(8):
                    a = k * np.pi / 4
                    d.polygon(P(leaf_pts(rx, ry, rx + 40 * np.cos(a), ry + 40 * np.sin(a), 11), s), fill=YEL if k % 2 == 0 else RED)
                ellipse(d, s, rx, ry, 10, 10, fill=GRN)
            d.rectangle(P([(cx - 6, ry - 50), (cx + 6, ry + 50)], s), fill=BLU)
        for k, c in enumerate([RED, WHT, GRN, WHT, RED]):
            d.rectangle(P([(x0 + 10, H - 70 + k * 8), (x1 - 10, H - 64 + k * 8)], s), fill=c)
        # lintel above the door
        tw = (x1 - x0 + 40) / 10
        for i in range(10):
            bx = x0 - 20 + i * tw
            d.polygon(P([(bx, y0 - 14), (bx + tw, y0 - 14), (bx + tw / 2, y0 - 50)], s), fill=[RED, GRN, YEL][i % 3])
    rgb, a = rgba(paint_fn)
    wob = (fbm(H, W, 40, 2, 9) - 0.5) * 2.2
    rgb, a = warp(rgb, wob, wob * 0.7), np.clip(warp(a, wob, wob * 0.7), 0, 1)
    wear = 0.86 + 0.18 * fbm(H, W, 18, 3, 12)
    img = layer(img, rgb, a * np.clip(0.7 + 0.5 * fbm(H, W, 30, 3, 13), 0, 1), tex=wear)
    # iron ring knocker and studs
    def iron(d, s):
        cx = (x0 + x1) / 2
        ellipse(d, s, cx + 40, 1300, 22, 22, outline=255, width=int(5 * s))
        ellipse(d, s, cx + 40, 1278, 6, 6, fill=255)
        for row in range(9):
            for col in (x0 + 16, x1 - 16):
                ellipse(d, s, col, y0 + 110 + row * 54, 4.5, 4.5, fill=255)
    img = foil(img, M(iron), 'brass', 2, sh=(1, 3, 3, 0.5))
    # gold frame
    def fn(d, s):
        rounded_rect_ring(d, s, (40, 40, W - 40, H - 40), 4, 3)
        cx = W / 2
        for yy in (330,):
            line(d, s, [(cx - 120, yy), (cx - 20, yy)], 2.4)
            line(d, s, [(cx + 20, yy), (cx + 120, yy)], 2.4)
            d.polygon(P(star_points(cx, yy, 13, 8, 0.55), s), fill=255)
    img = foil(img, M(fn), 'gold', 3, sh=(1, 3, 4, 0.3))
    img = glow(img, W / 2, 560, 380, 'FFF8EA', 0.10)
    return finish(img, 0.2)


def d_asiri():
    img = plaster('F6F1E8', 21, 0.05)
    RED, YEL, GRN, BLU, BLK, ORG, WHT = '#C52430', '#F0B21E', '#23874D', '#2D5FAF', '#1C1B1B', '#E76A23', '#F6F1E8'
    def block(d, s, y, flip):
        rows = []
        def band(h, fn):
            rows.append((h, fn))
        def stripe(c):
            return lambda y0, h: d.rectangle(P([(0, y0), (W, y0 + h)], s), fill=c)
        def tris(c1, c2, n, down=False):
            def f(y0, h):
                tw = W / n
                for i in range(n):
                    bx = i * tw
                    if (down ^ flip):
                        d.polygon(P([(bx, y0), (bx + tw, y0), (bx + tw / 2, y0 + h)], s), fill=c1 if i % 2 == 0 else c2)
                    else:
                        d.polygon(P([(bx, y0 + h), (bx + tw, y0 + h), (bx + tw / 2, y0)], s), fill=c1 if i % 2 == 0 else c2)
            return f
        def diamonds(c1, c2, n):
            def f(y0, h):
                tw = W / n
                for i in range(n):
                    cx = (i + 0.5) * tw
                    d.polygon(P([(cx, y0), (cx + tw / 2, y0 + h / 2), (cx, y0 + h), (cx - tw / 2, y0 + h / 2)], s), fill=c1)
                    d.polygon(P([(cx, y0 + h * 0.3), (cx + tw * 0.2, y0 + h / 2), (cx, y0 + h * 0.7), (cx - tw * 0.2, y0 + h / 2)], s), fill=c2)
            return f
        def zigzag(c, n):
            def f(y0, h):
                tw = W / n
                pts = []
                for i in range(n + 1):
                    pts.append((i * tw, y0 + (h * 0.15 if i % 2 == 0 else h * 0.85)))
                for i in range(n, -1, -1):
                    pts.append((i * tw, y0 + (h * 0.15 if i % 2 == 0 else h * 0.85) + h * 0.32))
                d.polygon(P(pts, s), fill=c)
            return f
        band(7, stripe(BLK)); band(16, stripe(YEL)); band(6, stripe(BLK))
        band(58, tris(RED, GRN, 12)); band(6, stripe(BLK)); band(14, stripe(BLU)); band(6, stripe(BLK))
        band(52, diamonds(ORG, BLK, 10)); band(6, stripe(BLK)); band(40, zigzag(RED, 18)); band(6, stripe(BLK))
        band(48, tris(YEL, BLU, 14, True)); band(6, stripe(BLK)); band(12, stripe(GRN)); band(6, stripe(BLK))
        seq = rows[::-1] if flip else rows
        yy = y
        for h, fn in seq:
            fn(yy, h)
            yy += h
        return yy
    ends = {}
    def fn(d, s):
        ends['top'] = block(d, s, 44, False)
        tot = sum(h for h, _ in [(7, 0), (16, 0), (6, 0), (58, 0), (6, 0), (14, 0), (6, 0), (52, 0), (6, 0), (40, 0), (6, 0), (48, 0), (6, 0), (12, 0), (6, 0)])
        block(d, s, H - 44 - tot, True)
        # thin painted side columns
        for x in (34, W - 46):
            d.rectangle(P([(x, ends['top'] + 30), (x + 12, H - 44 - tot - 30)], s), fill=BLK)
            for k in range(int((H - 2 * (ends['top'] + 40)) / 36)):
                yy = ends['top'] + 44 + k * 36
                d.polygon(P([(x - 8, yy), (x + 20, yy), (x + 6, yy + 24)], s), fill=[RED, YEL, GRN, BLU][k % 4])
    rgb, a = rgba(fn)
    wob = (fbm(H, W, 50, 2, 3) - 0.5) * 2.6
    rgb, a = warp(rgb, wob, -wob), np.clip(warp(a, wob, -wob), 0, 1)
    tex = 0.88 + 0.16 * fbm(H, W, 24, 3, 4)
    img = layer(img, rgb, a * np.clip(0.82 + 0.4 * fbm(H, W, 60, 2, 5), 0, 1), tex=tex)
    def orn(d, s):
        cx = W / 2
        for yy in (ends['top'] + 62, H - ends['top'] - 62):
            line(d, s, [(cx - 130, yy), (cx - 22, yy)], 2.2)
            line(d, s, [(cx + 22, yy), (cx + 130, yy)], 2.2)
            d.polygon(P([(cx, yy - 12), (cx + 12, yy), (cx, yy + 12), (cx - 12, yy)], s), fill=255)
    img = foil(img, M(orn), 'gold', 2, sh=(1, 2, 2, 0.25))
    return finish(img, 0.12)


# ------------------------------------------------------------------ Emirati Talli and Gulf henna night
def talli_band(img, y0, rows=18, cw=4, seed=1, colors=('9E1B32', '1E6B4A')):
    cols = W // cw + 1
    idx = np.zeros((rows, cols), np.int32)
    for r in range(rows):
        for x in range(cols):
            if r < 2 or r >= rows - 2:
                idx[r, x] = 3
                continue
            rr = r - 2
            k = ((x + rr) // 2) % 4 if (x // 10) % 2 == 0 else ((x - rr) // 2) % 4
            idx[r, x] = [0, 1, 0, 2][k]
    pal = ['C9A24C', colors[0], colors[1], 'C8CCD3']
    rgb, a = cells_to_img(idx, pal, cw, cw, 0, y0, seed, ridge=0.16)
    img = shadow(img, a, 0, 4, 5, 0.35)
    img = comp(img, rgb, a)
    metal = (idx == 0).astype(F)
    big = cv2.resize(metal, (cols * cw, rows * cw), interpolation=cv2.INTER_NEAREST)
    mm = np.zeros((H, W), F)
    hh = min(big.shape[0], H - y0)
    mm[y0:y0 + hh, :] = big[:hh, :W]
    g, ga = gold_render(mm, width=1.3, seed=seed + 2)
    img = comp(img, g, ga * 0.85)
    sil = (idx == 3).astype(F)
    bigs = cv2.resize(sil, (cols * cw, rows * cw), interpolation=cv2.INTER_NEAREST)
    ms = np.zeros((H, W), F)
    ms[y0:y0 + hh, :] = bigs[:hh, :W]
    sg, sa = gold_render(ms, width=1.2, seed=seed + 3, palette=PAL['silver'])
    return comp(img, sg, sa * 0.9), y0 + rows * cw


def d_talli():
    img = satin(44, 'FFFBF3', 'F1E7D4', 'CDB894', 1.6)
    for y0 in (110, H - 110 - 104):
        img, _ = talli_band(img, y0, rows=26, seed=y0)
    for y0 in (238, H - 238 - 40):
        img, _ = talli_band(img, y0, rows=10, seed=y0 + 1, colors=('1E6B4A', '9E1B32'))
    def fn(d, s):
        for yy in (96, 228, 292, H - 96, H - 228, H - 292):
            d.rectangle(P([(0, yy - 2), (W, yy + 2)], s), fill=255)
        cx = W / 2
        for yy in (360, H - 360):
            for k in range(-2, 3):
                ellipse(d, s, cx + k * 26, yy, 5 if k else 8, 5 if k else 8, fill=255)
            line(d, s, [(cx - 200, yy), (cx - 80, yy)], 1.8)
            line(d, s, [(cx + 80, yy), (cx + 200, yy)], 1.8)
    img = foil(img, M(fn), 'gold', 2, sh=(1, 3, 3, 0.28))
    return finish(img, 0.2)


def d_nashl_green():
    img = velvet(57, '0A4532', '45C28E')
    # V neckline embroidery and a hem band
    path = [(-40, -40), (450, 560), (940, -40)]
    def emb(d, s):
        for (ax, ay), (bx, by) in zip(path, path[1:]):
            L = np.hypot(bx - ax, by - ay)
            ux, uy = (bx - ax) / L, (by - ay) / L
            nx, ny = -uy, ux
            for t in np.arange(0, L, 24):
                px, py = ax + ux * t, ay + uy * t
                d.polygon(P([(px + ux * 10, py + uy * 10), (px + nx * 10, py + ny * 10), (px - ux * 10, py - uy * 10), (px - nx * 10, py - ny * 10)], s), fill=255)
                for off in (-30, 30):
                    ellipse(d, s, px + nx * off, py + ny * off, 4, 4, fill=255)
                for off in (-46, 46):
                    ellipse(d, s, px + nx * off + ux * 12, py + ny * off + uy * 12, 6.5, 6.5, outline=255, width=int(2.4 * s))
            line(d, s, [(ax + nx * 20, ay + ny * 20), (bx + nx * 20, by + ny * 20)], 2)
            line(d, s, [(ax - nx * 20, ay - ny * 20), (bx - nx * 20, by - ny * 20)], 2)
        # pendant
        cx, cy = 450, 612
        d.polygon(P(leaf_pts(cx, cy - 20, cx, cy + 74, 26), s), fill=255)
        ellipse(d, s, cx, cy + 92, 9, 9, fill=255)
        # hem band
        for yy in (1440, 1520):
            d.rectangle(P([(0, yy - 2), (W, yy + 2)], s), fill=255)
        for i in range(0, W + 30, 30):
            d.polygon(P([(i, 1462), (i + 13, 1480), (i, 1498), (i - 13, 1480)], s), fill=255)
            ellipse(d, s, i + 15, 1452, 4, 4, fill=255)
            ellipse(d, s, i + 15, 1508, 4, 4, fill=255)
    img = foil(img, M(emb), 'gold', 2.2, sh=(1, 3, 4, 0.5), rough=0.8)
    # scattered sequins on the dress
    r = rng(14)
    seq = np.zeros((H, W), F)
    for _ in range(260):
        x, y = r.random() * W, r.random() * H
        if 120 < x < 780 and 640 < y < 1400:
            continue
        cv2.circle(seq, (int(x), int(y)), int(3 + r.random() * 2), 1.0, -1, cv2.LINE_AA)
    g, ga = gold_render(seq, width=1.5, seed=3, rough=1.2)
    img = comp(img, g, ga * 0.9)
    return finish(img, 0.3)


# ------------------------------------------------------------------ Egypt
def d_mashrabiya():
    img = velvet(71, '43101C', 'B45266')
    ax0, ax1 = 168, 732
    arch, apex = pointed_arch(ax0, ax1, 560, 1384, 0.8)
    win = M(lambda d, s: d.polygon(P(arch, s), fill=255))
    keep = 1 - np.clip(blur(win, 1) * 0 + cv2.dilate(win, np.ones((41, 41), np.uint8)), 0, 1)
    def lattice(d, s):
        g = 44
        for yy in range(-g, H + g, g):
            d.rectangle(P([(0, yy - 3.5), (W, yy + 3.5)], s), fill=255)
        for xx in range(-g // 2, W + g, g):
            d.rectangle(P([(xx - 3.5, 0), (xx + 3.5, H)], s), fill=255)
        for yy in range(-g, H + g, g):
            for xx in range(-g // 2, W + g, g):
                ellipse(d, s, xx, yy, 10, 10, fill=255)
                ellipse(d, s, xx + g / 2, yy, 6.5, 4.6, fill=255)
                ellipse(d, s, xx, yy + g / 2, 4.6, 6.5, fill=255)
    lat = M(lattice) * keep
    # warm light behind the screen
    img = glow(img, W / 2, H / 2, 520, 'D98A44', 0.16)
    img = foil(img, lat, 'gold', 2.6, sh=(2, 4, 4, 0.55))
    # ivory window
    panel = paper(H, W, 9, 'F6EEDD')
    panel = glow(panel, W / 2, 900, 380, 'FFFFFF', 0.08)
    img = shadow(img, win, 0, 8, 10, 0.4)
    img = comp(img, panel, win)
    def border(d, s):
        d.line(P(arch + [arch[0]], s), fill=255, width=int(8 * s), joint='curve')
        inner, _ = pointed_arch(ax0 + 18, ax1 - 18, 566, 1366, 0.8)
        d.line(P(inner + [inner[0]], s), fill=255, width=int(2 * s), joint='curve')
        cx = W / 2
        d.polygon(P(star_points(cx, apex - 34, 20, 8, 0.6, np.pi / 8), s), fill=255)
        ellipse(d, s, cx, apex - 34, 6, 6, fill=0)
    img = foil(img, M(border), 'gold', 4, sh=(2, 4, 5, 0.35))
    return finish(img, 0.28)


def d_khayamiya():
    img = linen('A9242C', 31, 0.08)
    NAVY, MUS, GRN, CRM, TEAL = '#1F3A84', '#E2A62C', '#2E7D4F', '#F4E7CB', '#2A8C8C'
    px0, px1, py0, py1 = 132, 768, 316, 1310
    arch, apex = pointed_arch(px0, px1, py0 + 170, py1, 0.75)
    win = M(lambda d, s: d.polygon(P(arch, s), fill=255))
    keep = 1 - np.clip(cv2.dilate(win, np.ones((61, 61), np.uint8)), 0, 1)
    def field(d, s):
        sp = 150
        for j, yy in enumerate(range(-40, H + 160, sp)):
            for i, xx in enumerate(range(-40, W + 160, sp)):
                cx = xx + (sp / 2 if j % 2 else 0)
                d.polygon(P(star_points(cx, yy, 58, 8, 0.66, np.pi / 8), s), fill=CRM)
                d.polygon(P(star_points(cx, yy, 50, 8, 0.66, np.pi / 8), s), fill=NAVY)
                d.polygon(P(star_points(cx, yy, 26, 8, 0.55), s), fill=MUS)
                ellipse(d, s, cx, yy, 8, 8, fill=CRM)
                mx, my = cx + sp / 2, yy
                d.polygon(P([(mx, my - 22), (mx + 22, my), (mx, my + 22), (mx - 22, my)], s), fill=MUS)
                d.polygon(P([(mx, my - 11), (mx + 11, my), (mx, my + 11), (mx - 11, my)], s), fill=GRN)
                for k in range(4):
                    a = k * np.pi / 2 + np.pi / 4
                    tx, ty = cx + 86 * np.cos(a), yy + 86 * np.sin(a)
                    d.polygon(P(leaf_pts(tx - 12 * np.cos(a), ty - 12 * np.sin(a), tx + 16 * np.cos(a), ty + 16 * np.sin(a), 7), s), fill=TEAL)
    rgb, a = rgba(field)
    tex = 0.9 + 0.14 * fbm(H, W, 80, 2, 4)
    img = layer(img, rgb, a * keep, tex=tex, sh=(0, 2, 2, 0.35))
    # stitching around everything
    stitch = (cv2.Canny((a * keep * 255).astype(np.uint8), 40, 120) > 0).astype(F)
    x, y = grid(H, W)
    dash = ((x + y) % 9 < 5).astype(F)
    img = comp(img, C('F7EBD2'), blur(stitch * dash, 0.5) * 0.55)
    # panel with sawtooth border
    def frame(d, s):
        outer, _ = pointed_arch(px0 - 26, px1 + 26, py0 + 162, py1 + 26, 0.75)
        d.polygon(P(outer, s), fill=MUS)
        mid, _ = pointed_arch(px0 - 14, px1 + 14, py0 + 166, py1 + 14, 0.75)
        d.polygon(P(mid, s), fill=NAVY)
        d.polygon(P(arch, s), fill=CRM)
    rgb2, a2 = rgba(frame)
    img = layer(img, rgb2, a2, tex=0.93 + 0.1 * fbm(H, W, 70, 2, 7), sh=(0, 6, 8, 0.45))
    def teeth(d, s):
        n = 120
        pts = arch
        for (ax_, ay_), (bx_, by_) in zip(pts, pts[1:]):
            L = np.hypot(bx_ - ax_, by_ - ay_)
            if L < 1:
                continue
            k = max(1, int(L / 18))
            for i in range(k):
                t0, t1 = i / k, (i + 1) / k
                p0 = (ax_ + (bx_ - ax_) * t0, ay_ + (by_ - ay_) * t0)
                p1 = (ax_ + (bx_ - ax_) * t1, ay_ + (by_ - ay_) * t1)
                nx, ny = -(by_ - ay_) / L, (bx_ - ax_) / L
                mx, my = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
                d.polygon(P([p0, p1, (mx - nx * 10, my - ny * 10)], s), fill=255)
    tm = M(teeth) * (1 - win)
    img = paint(img, tm, 'E2A62C', 0.95)
    def orn(d, s):
        cx = W / 2
        d.polygon(P(star_points(cx, apex + 70, 22, 8, 0.6, np.pi / 8), s), fill=255)
        for yy in (py1 - 70,):
            line(d, s, [(cx - 150, yy), (cx - 24, yy)], 2)
            line(d, s, [(cx + 24, yy), (cx + 150, yy)], 2)
            d.polygon(P([(cx, yy - 10), (cx + 10, yy), (cx, yy + 10), (cx - 10, yy)], s), fill=255)
    img = foil(img, M(orn), 'gold', 2, sh=(1, 2, 2, 0.25))
    return finish(img, 0.22)


def girih_lines(d, s, a, x0, y0, x1, y1, w=5):
    R = a / 2
    for j in range(int((y1 - y0) / a) + 3):
        for i in range(int((x1 - x0) / a) + 3):
            cx, cy = x0 + i * a, y0 + j * a
            pts = star_points(cx, cy, R, 8, 0.765, np.pi / 8 + np.pi / 8)
            d.line(P(pts + [pts[0]], s), fill=255, width=int(w * s), joint='curve')
            pts2 = star_points(cx, cy, R * 0.42, 8, 0.7, np.pi / 8 + np.pi / 8)
            d.line(P(pts2 + [pts2[0]], s), fill=255, width=int(w * 0.6 * s), joint='curve')


def d_girih():
    base = C('0D2B3E')
    hgt = fbm(H, W, 60, 3, 4)
    img = (np.zeros((H, W, 3), F) + base) * (0.9 + 0.16 * hgt)[..., None]
    img = glow(img, W / 2, 860, 460, '1E5A72', 0.55)
    arch, apex = pointed_arch(160, 740, 560, 1460, 0.82)
    win = M(lambda d, s: d.polygon(P(arch, s), fill=255))
    keep = 1 - np.clip(cv2.dilate(win, np.ones((47, 47), np.uint8)), 0, 1)
    fills = M(lambda d, s: [d.polygon(P(star_points(x, y, 55 * 0.62, 8, 0.765, np.pi / 4), s), fill=255) for y in range(0, H + 110, 110) for x in range(0, W + 110, 110)])
    img = paint(img, fills * keep, '153F57', 0.9)
    pat = M(lambda d, s: girih_lines(d, s, 110, 0, 0, W, H, 4.5)) * keep
    img = foil(img, pat, 'gold', 2.2, sh=(1, 3, 3, 0.5))
    inner = vgrad([(0, '123B52'), (0.5, '17506A'), (1, '0F3446')], 300, 1460)
    inner = glow(inner, W / 2, 820, 300, '2A7A93', 0.25)
    img = shadow(img, win, 0, 0, 14, 0.4)
    img = comp(img, inner, win)
    def border(d, s):
        d.line(P(arch + [arch[0]], s), fill=255, width=int(7 * s), joint='curve')
        o2, _ = pointed_arch(160 - 16, 740 + 16, 560, 1476, 0.82)
        d.line(P(o2 + [o2[0]], s), fill=255, width=int(2 * s), joint='curve')
        cx = W / 2
        ellipse(d, s, cx, apex + 60, 4, 4, fill=255)
        line(d, s, [(cx - 110, 1360), (cx - 18, 1360)], 2)
        line(d, s, [(cx + 18, 1360), (cx + 110, 1360)], 2)
        d.polygon(P(star_points(cx, 1360, 11, 8, 0.55), s), fill=255)
    img = foil(img, M(border), 'gold', 3.5, sh=(2, 4, 5, 0.45))
    return finish(img, 0.3)


def spiral_vine(d, s, cx, cy, r0, turns, sign, w=3.0, leaf=12):
    pts = []
    n = int(60 * turns)
    for i in range(n):
        t = i / n
        a = sign * t * turns * 2 * np.pi
        r = r0 * (1 - 0.82 * t)
        pts.append((cx + r * np.cos(a), cy + r * np.sin(a)))
    d.line(P(pts, s), fill=255, width=int(w * s), joint='curve')
    for k in range(4, n - 6, 9):
        (x0, y0), (x1, y1) = pts[k], pts[k + 1]
        L = np.hypot(x1 - x0, y1 - y0) or 1
        nx, ny = -(y1 - y0) / L, (x1 - x0) / L
        side = 1 if (k // 9) % 2 else -1
        lx, ly = x0 + nx * side * leaf * 1.6, y0 + ny * side * leaf * 1.6
        d.polygon(P(leaf_pts(x0, y0, lx + (x1 - x0) * 1.5, ly + (y1 - y0) * 1.5, leaf * 0.38), s), fill=255)
    return pts


def d_andalus_arch():
    img = paper(H, W, 17, 'F6EFE1')
    cx, cy, R = 450, 610, 292
    ys = cy + R * np.sin(np.deg2rad(22))
    jx0, jx1 = cx - R * np.cos(np.deg2rad(22)), cx + R * np.cos(np.deg2rad(22))
    yb = 1440
    def arch_poly(r_extra=0):
        rr = R + r_extra
        pts = [(jx0 - r_extra, yb), (jx0 - r_extra, ys)]
        a0, a1 = np.pi + np.deg2rad(22), -np.deg2rad(22)
        for t in np.linspace(np.pi + np.deg2rad(22), -np.deg2rad(22), 140):
            pts.append((cx + rr * np.cos(t), cy - rr * np.sin(t)))
        pts += [(jx1 + r_extra, ys), (jx1 + r_extra, yb)]
        return pts
    inner = arch_poly(0)
    win = M(lambda d, s: d.polygon(P(inner, s), fill=255))
    # voussoirs: alternating terracotta and cream wedges on the horseshoe
    def vous(d, s):
        n = 23
        a_start, a_end = np.pi + np.deg2rad(22), -np.deg2rad(22)
        angs = np.linspace(a_start, a_end, n + 1)
        for i in range(n):
            t0, t1 = angs[i], angs[i + 1]
            ring = []
            for t in np.linspace(t0, t1, 10):
                ring.append((cx + R * np.cos(t), cy - R * np.sin(t)))
            for t in np.linspace(t1, t0, 10):
                ring.append((cx + (R + 56) * np.cos(t), cy - (R + 56) * np.sin(t)))
            d.polygon(P(ring, s), fill='#B4533A' if i % 2 == 0 else '#EFE0C2')
    rgb, a = rgba(vous)
    img = layer(img, rgb, a, tex=0.92 + 0.12 * fbm(H, W, 40, 3, 3), sh=(0, 3, 4, 0.25))
    # spandrel arabesque inside the alfiz
    ax0, ay0, ax1, ay1 = 96, 196, W - 96, 760
    sp = M(lambda d, s: d.rectangle(P([(ax0 + 14, ay0 + 14), (ax1 - 14, ay1)], s), fill=255))
    outside = 1 - M(lambda d, s: d.polygon(P(arch_poly(62), s), fill=255))
    vm = M(lambda d, s: girih_lines(d, s, 64, 0, 0, W, 900, 2.6)) * sp * outside
    img = paint(img, M(lambda d, s: [d.polygon(P(star_points(x, y, 32 * 0.62, 8, 0.765, np.pi / 4), s), fill=255) for y in range(0, 900, 64) for x in range(0, W + 64, 64)]) * sp * outside, 'E9D9B8', 0.9)
    img = foil(img, vm, 'gold', 1.4, sh=(1, 2, 2, 0.25))
    def frame(d, s):
        rounded_rect_ring(d, s, (ax0, ay0, ax1, 1500), 2, 5)
        rounded_rect_ring(d, s, (ax0 + 14, ay0 + 14, ax1 - 14, 1486), 2, 1.6)
        d.line(P(arch_poly(0)[1:-1], s), fill=255, width=int(4 * s), joint='curve')
        d.line(P(arch_poly(60)[2:-2], s), fill=255, width=int(3 * s), joint='curve')
        d.line(P([(ax0 + 14, 1440), (ax1 - 14, 1440)], s), fill=255, width=int(3 * s))
        for x in (jx0 - 28, jx1 + 28):
            d.polygon(P([(x - 34, ys - 6), (x + 34, ys - 6), (x + 18, ys + 22), (x - 18, ys + 22)], s), fill=255)
            d.rectangle(P([(x - 10, ys + 22), (x + 10, 1412)], s), fill=255)
            d.rectangle(P([(x - 22, 1412), (x + 22, 1440)], s), fill=255)
            for yy in (ys + 40, 1394):
                d.rectangle(P([(x - 15, yy - 4), (x + 15, yy + 4)], s), fill=255)
        # little arcade along the top
        for i in range(9):
            bx = ax0 + 40 + i * ((ax1 - ax0 - 80) / 8)
            ellipse(d, s, bx, 150, 14, 14, outline=255, width=int(2.4 * s))
        d.rectangle(P([(ax0, 166), (ax1, 170)], s), fill=255)
    img = foil(img, M(frame), 'gold', 3, sh=(2, 4, 4, 0.32))
    img = glow(img, W / 2, 900, 300, 'FFFDF6', 0.06)
    return finish(img, 0.16)


def lotus_frieze(d_fill, d_line, s, y0, x0, x1, n, up=True):
    """Lotus flowers and buds on a baseline. d_fill draws colour fills, d_line draws gold outlines."""
    span = (x1 - x0) / n
    sg = -1 if up else 1
    cols = ['#2A5DA8', '#37A8A0', '#C2492C']
    for i in range(n):
        cx = x0 + span * (i + 0.5)
        if i % 2 == 0:
            top = y0 + sg * 120
            petals = [(-0.62, 0.55), (-0.3, 0.9), (0, 1.0), (0.3, 0.9), (0.62, 0.55)]
            for k, (dx, hh) in enumerate(petals):
                tip = (cx + dx * 62, y0 + sg * 26 + sg * 92 * hh)
                pts = leaf_pts(cx, y0 + sg * 26, tip[0], tip[1], 13 if k != 2 else 15)
                d_fill.polygon(P(pts, s), fill=cols[k % 3])
                d_line.line(P(pts + [pts[0]], s), fill=255, width=int(2.6 * s), joint='curve')
            d_line.polygon(P([(cx - 24, y0 + sg * 30), (cx + 24, y0 + sg * 30), (cx + 12, y0), (cx - 12, y0)], s), fill=255)
        else:
            tip = (cx, y0 + sg * 86)
            pts = leaf_pts(cx, y0 + sg * 16, tip[0], tip[1], 15)
            d_fill.polygon(P(pts, s), fill=cols[(i // 2) % 3])
            d_line.line(P(pts + [pts[0]], s), fill=255, width=int(2.6 * s), joint='curve')
            d_line.line(P([(cx, y0), (cx, y0 + sg * 16)], s), fill=255, width=int(3 * s))
        if i < n - 1:
            nx = x0 + span * (i + 1.5)
            d_line.line(P(bez((cx, y0 + sg * 6), ((cx + nx) / 2, y0 + sg * 40), (nx, y0 + sg * 6), 20), s), fill=255, width=int(2.2 * s), joint='curve')


def d_lotus():
    img = paper(H, W, 23, 'EEE0C1')
    hs = cv2.resize(cv2.resize(fbm(H, W, 6, 3, 2), (W, 40)), (W, H))
    vs = cv2.resize(cv2.resize(fbm(H, W, 6, 3, 3), (30, H)), (W, H))
    img = img * (0.95 + 0.06 * hs + 0.05 * vs)[..., None]
    from PIL import Image, ImageDraw
    ss = 3
    fill_im = Image.new('RGBA', (W * ss, H * ss), (0, 0, 0, 0))
    line_im = Image.new('L', (W * ss, H * ss), 0)
    df, dl = ImageDraw.Draw(fill_im), ImageDraw.Draw(line_im)
    for yb in (300, 1440):
        lotus_frieze(df, dl, ss, yb, 70, W - 70, 9, True)
    for yy in (146, 156, 312, 1288, 1452, 1462):
        dl.rectangle(P([(64, yy - (2 if yy in (146, 312, 1288, 1462) else 1)), (W - 64, yy + (2 if yy in (146, 312, 1288, 1462) else 1))], ss), fill=255)
    fill_im = fill_im.resize((W, H), Image.LANCZOS)
    fa = np.asarray(fill_im).astype(F) / 255
    img = layer(img, fa[..., :3], fa[..., 3], tex=0.9 + 0.14 * fbm(H, W, 50, 2, 6))
    lm = np.asarray(line_im.resize((W, H), Image.LANCZOS)).astype(F) / 255
    img = foil(img, lm, 'gold', 1.8, sh=(1, 2, 2, 0.3))
    def side(d, s):
        rounded_rect_ring(d, s, (40, 40, W - 40, H - 40), 2, 3)
        cx = W / 2
        d.polygon(P(leaf_pts(cx, 420, cx, 372, 9), s), fill=255)
        for k in (-1, 1):
            d.polygon(P(leaf_pts(cx, 420, cx + k * 26, 384, 7), s), fill=255)
        line(d, s, [(cx - 120, 424), (cx - 22, 424)], 2)
        line(d, s, [(cx + 22, 424), (cx + 120, 424)], 2)
    img = foil(img, M(side), 'gold', 2.2, sh=(1, 2, 3, 0.25))
    return finish(img, 0.2)

