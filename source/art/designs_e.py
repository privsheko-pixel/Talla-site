"""Invitation backgrounds, part E: engagement, henna, newborn, birthday and graduation motifs."""
import numpy as np
import cv2
from kit import *  # noqa: F401,F403
from kit import shadow, shift, PAL, H, W, C, F, P, M, rgba, foil, paint, layer, vgrad, glow, linen, star_points, ellipse, line, bez, bez3, leaf_pts, emboss, finish, satin, velvet, fbm, blur, grain, comp, gold_render, grid, rng, warp, smooth, rounded_rect_ring, hexc, pearls_on, catenary_pts, stars_field, sparkle_pts, paper, normals, lambert, spec, ramp
from designs_d import crescent


def watercolor(img, blots, seed):
    x, y = grid(H, W)
    for i, (cx, cy, r, col, k) in enumerate(blots):
        n = fbm(H, W, 5, 5, seed + i * 7)
        d = np.hypot(x - cx, (y - cy) * 0.9) / r + (n - 0.5) * 0.9
        m = smooth(1.0, 0.55, d)
        edge = np.exp(-((d - 0.92) / 0.06) ** 2)
        gran = 0.97 + 0.06 * fbm(H, W, 50, 2, seed + i)
        img = comp(img, C(col) * gran[..., None], m * k)
        img = img * (1 - edge * k * 0.06)[..., None]
    return np.clip(img, 0, 1)


def rot(pts, cx, cy, a):
    ca, sa = np.cos(a), np.sin(a)
    return [(cx + (px - cx) * ca - (py - cy) * sa, cy + (px - cx) * sa + (py - cy) * ca) for px, py in pts]


# ------------------------------------------------------------------ engagement
def d_rings():
    img = paper(H, W, 41, 'FCF4F1')
    img = watercolor(img, [(170, 150, 330, 'F3CFCB', 0.55), (760, 260, 300, 'F8DCC9', 0.5), (450, 1520, 420, 'F1CDD3', 0.55), (90, 1350, 260, 'E9DAF0', 0.4), (820, 1480, 240, 'F8DCC9', 0.45)], 5)
    def ring(cx, cy):
        return M(lambda d, s: ellipse(d, s, cx, cy, 98, 98, outline=255, width=int(18 * s)))
    ra, rb = ring(398, 330), ring(502, 330)
    img = foil(img, ra, 'gold', 6, sh=(3, 7, 8, 0.32))
    img = foil(img, rb, 'gold', 6, sh=(3, 7, 8, 0.32))
    x, y = grid(H, W)
    top = (np.hypot(x - 450, y - 248) < 30).astype(F)
    img = foil(img, ra * blur(top, 2), 'gold', 6, sh=None)
    gem = M(lambda d, s: d.polygon(P([(540, 226), (572, 226), (584, 240), (556, 272), (528, 240)], s), fill=255))
    img = foil(img, gem, 'silver', 2, sh=(1, 2, 2, 0.3))
    def sp(d, s):
        for (cx, cy, r) in [(596, 200, 24), (282, 240, 14), (632, 420, 12), (300, 452, 10), (460, 172, 9)]:
            d.polygon(P(sparkle_pts(cx, cy, r, 0.16), s), fill=255)
        cx = W / 2
        line(d, s, [(cx - 150, 1300), (cx - 22, 1300)], 2)
        line(d, s, [(cx + 22, 1300), (cx + 150, 1300)], 2)
        d.polygon(P(sparkle_pts(cx, 1300, 12, 0.2), s), fill=255)
        for side in (-1, 1):
            bx = 450 + side * 300
            stem = bez((bx, 1560), (bx - side * 40, 1460), (bx + side * 30, 1380), 20)
            d.line(P(stem, s), fill=255, width=int(2.4 * s), joint='curve')
            for k in range(3, 18, 3):
                (x0, y0), (x1, y1) = stem[k - 1], stem[k]
                for sg in (1, -1):
                    d.polygon(P(leaf_pts(x1, y1, x1 + sg * 30 + (x1 - x0) * 2, y1 - 18, 6), s), fill=255)
    img = foil(img, M(sp), 'gold', 1.8, sh=(1, 2, 2, 0.22))
    return finish(img, 0.12)


# ------------------------------------------------------------------ henna
def d_mehndi():
    img = paper(H, W, 47, 'F7E5CF')
    img = glow(img, W / 2, H / 2, 600, 'FFF3E2', 0.25)
    HEN = '6B2B10'
    def mandala(d, s, cx, cy):
        def ringp(n, r0, r1, wdt, fill_every=0):
            for k in range(n):
                a = k * 2 * np.pi / n
                pts = leaf_pts(cx + r0 * np.cos(a), cy + r0 * np.sin(a), cx + r1 * np.cos(a), cy + r1 * np.sin(a), wdt)
                if fill_every and k % fill_every == 0:
                    d.polygon(P(pts, s), fill=255)
                else:
                    d.line(P(pts + [pts[0]], s), fill=255, width=int(2.4 * s), joint='curve')
        ellipse(d, s, cx, cy, 70, 70, outline=255, width=int(3 * s))
        ellipse(d, s, cx, cy, 40, 40, fill=255)
        ringp(16, 78, 150, 17)
        for k in range(32):
            a = k * 2 * np.pi / 32
            ellipse(d, s, cx + 166 * np.cos(a), cy + 166 * np.sin(a), 4, 4, fill=255)
        for k in range(24):
            a0, a1 = k * 2 * np.pi / 24, (k + 1) * 2 * np.pi / 24
            pts = [(cx + (180 + 14 * np.sin((t - a0) / (a1 - a0) * np.pi)) * np.cos(t), cy + (180 + 14 * np.sin((t - a0) / (a1 - a0) * np.pi)) * np.sin(t)) for t in np.linspace(a0, a1, 10)]
            d.line(P(pts, s), fill=255, width=int(2.4 * s), joint='curve')
        ringp(24, 200, 276, 15, 2)
        ellipse(d, s, cx, cy, 292, 292, outline=255, width=int(2 * s))
        ringp(40, 300, 332, 6)
        for k in range(40):
            a = (k + 0.5) * 2 * np.pi / 40
            ellipse(d, s, cx + 342 * np.cos(a), cy + 342 * np.sin(a), 3.4, 3.4, fill=255)
    def paisley(d, s, cx, cy, sc, a):
        out = []
        for t in np.linspace(0, 2 * np.pi, 80):
            r = 1 + 0.55 * np.cos(t)
            px = r * np.cos(t) * 60 * sc
            py = r * np.sin(t) * 42 * sc
            out.append((cx + px, cy + py))
        tail = bez((cx + 95 * sc, cy), (cx + 150 * sc, cy - 40 * sc), (cx + 120 * sc, cy - 110 * sc), 16)
        pts = rot(out, cx, cy, a)
        d.line(P(pts + [pts[0]], s), fill=255, width=int(3 * s), joint='curve')
        d.line(P(rot(tail, cx, cy, a), s), fill=255, width=int(3 * s), joint='curve')
        inner = rot([(cx + (px - cx) * 0.62 + 12 * sc, cy + (py - cy) * 0.62) for px, py in out], cx, cy, a)
        d.line(P(inner + [inner[0]], s), fill=255, width=int(2 * s), joint='curve')
        ellipse(d, s, *rot([(cx + 20 * sc, cy)], cx, cy, a)[0], 12 * sc, 12 * sc, fill=255)
        for k in range(14):
            t = k / 14 * 2 * np.pi
            r = 1 + 0.55 * np.cos(t)
            px, py = cx + r * np.cos(t) * 74 * sc, cy + r * np.sin(t) * 54 * sc
            q = rot([(px, py)], cx, cy, a)[0]
            ellipse(d, s, q[0], q[1], 3, 3, fill=255)
    def fn(d, s):
        mandala(d, s, W / 2, -30)
        paisley(d, s, 140, 1430, 1.1, -0.6)
        paisley(d, s, 760, 1430, 1.1, np.pi + 0.6)
        vine = bez3((230, 1500), (360, 1420), (540, 1580), (670, 1500), 40)
        d.line(P(vine, s), fill=255, width=int(2.6 * s), joint='curve')
        for k in range(4, 38, 4):
            (x0, y0), (x1, y1) = vine[k - 1], vine[k]
            sg = 1 if (k // 4) % 2 else -1
            d.polygon(P(leaf_pts(x1, y1, x1 + (x1 - x0) * 3, y1 + sg * 26, 7), s), fill=255)
        for k in range(30):
            ellipse(d, s, 80 + k * 25, 1580, 2.6, 2.6, fill=255)
    hm = M(fn)
    stain = 0.8 + 0.3 * fbm(H, W, 40, 3, 3)
    img = comp(img, C(HEN) * stain[..., None], hm * 0.92)
    gold = M(lambda d, s: [ellipse(d, s, W / 2 + 166 * np.cos(k * np.pi / 16), -30 + 166 * np.sin(k * np.pi / 16), 4.5, 4.5, fill=255) for k in range(32)] + [ellipse(d, s, W / 2, -30, 18, 18, fill=255)])
    img = foil(img, gold, 'gold', 2, sh=(1, 2, 2, 0.3))
    return finish(img, 0.2)


# ------------------------------------------------------------------ newborn (sebou)
def candle(d, s, cx, by, h, col, stripe):
    d.rectangle(P([(cx - 11, by - h), (cx + 11, by)], s), fill=col)
    for k in range(int(h / 26)):
        yy = by - h + 10 + k * 26
        d.polygon(P([(cx - 11, yy), (cx + 11, yy - 10), (cx + 11, yy - 2), (cx - 11, yy + 8)], s), fill=stripe)
    d.line(P([(cx, by - h), (cx, by - h - 10)], s), fill='#3A2A20', width=int(2 * s))


def flame_glow(img, pts, k=1.0):
    fl = np.zeros((H, W), F)
    for cx, cy in pts:
        fm = M(lambda d, s, cx=cx, cy=cy: d.polygon(P(leaf_pts(cx, cy + 4, cx, cy - 34, 8), s), fill=255))
        fl = np.maximum(fl, fm)
    img = img + blur(fl, 30)[..., None] * C('FFC36B') * 0.55 * k
    img = img + blur(fl, 8)[..., None] * C('FFB04A') * 0.5 * k
    core = np.clip(fl, 0, 1)
    return comp(img, C('FFF3C4'), core)


def vessel(kind, body, accent):
    def fn(d, s):
        cx, cy = 450, 1300
        if kind == 'ibrik':
            spout = bez3((372, 1300), (300, 1270), (270, 1180), (232, 1100), 30)
            sp_in = bez3((380, 1262), (318, 1236), (292, 1170), (250, 1096), 30)
            d.polygon(P(spout + sp_in[::-1], s), fill=body)
            d.line(P(bez3((520, 1150), (600, 1150), (610, 1260), (548, 1300), 30), s), fill=body, width=int(16 * s), joint='curve')
            ellipse(d, s, cx, cy, 128, 118, fill=body)
            d.polygon(P([(cx - 26, 1196), (cx + 26, 1196), (cx + 20, 1110), (cx - 20, 1110)], s), fill=body)
            ellipse(d, s, cx, 1104, 40, 12, fill=body)
            d.pieslice(P([(cx - 30, 1070), (cx + 30, 1130)], s), 180, 360, fill=body)
            ellipse(d, s, cx, 1066, 8, 8, fill=accent)
        else:
            ellipse(d, s, cx, cy, 120, 126, fill=body)
            d.polygon(P([(cx - 50, 1196), (cx + 50, 1196), (cx + 26, 1120), (cx - 26, 1120)], s), fill=body)
            d.polygon(P([(cx - 26, 1124), (cx + 26, 1124), (cx + 40, 1086), (cx - 40, 1086)], s), fill=body)
            ellipse(d, s, cx, 1086, 40, 10, fill=body)
            for side in (-1, 1):
                d.line(P(bez3((cx + side * 30, 1140), (cx + side * 92, 1130), (cx + side * 96, 1200), (cx + side * 84, 1222), 24), s), fill=body, width=int(12 * s), joint='curve')
        ellipse(d, s, cx, cy + 118, 70, 12, fill=body)
        for yy, c in ((1240, 'white'), (1330, accent)):
            r = 118
            half = np.sqrt(max(r * r - (yy - cy) ** 2, 0)) - 4
            d.rectangle(P([(cx - half, yy - 6), (cx + half, yy + 6)], s), fill=c if c != 'white' else '#FFFFFF')
        for k in range(-3, 4):
            ellipse(d, s, cx + k * 30, 1285, 6, 6, fill='#FFFFFF')
            d.polygon(P(star_points(cx + k * 30 + 15, 1372, 6, 5, 0.45, -np.pi / 2), s), fill='#FFFFFF')
    return fn


def sebou(kind):
    base = 'E3EEF8' if kind == 'ibrik' else 'FBE6EC'
    body = '#8EC0E6' if kind == 'ibrik' else '#F2AFC2'
    accent = '#2F5E9E' if kind == 'ibrik' else '#C2557A'
    img = paper(H, W, 61 if kind == 'ibrik' else 63, base)
    x, y = grid(H, W)
    img = img + stars_field(380, 5, 0, H, 0.5)[..., None] * C('FFFFFF') * 0.5
    img = glow(img, W / 2, 1250, 420, 'FFFFFF', 0.25)
    def cnd(d, s):
        for (cx, h, c, st) in [(300, 330, '#FFFFFF', accent), (600, 360, '#FFFFFF', accent), (380, 250, '#FFF8E8', '#E2B54A'), (520, 270, '#FFF8E8', '#E2B54A')]:
            candle(d, s, cx, 1280, h, c, st)
    crgb, ca = rgba(cnd)
    shade = 0.86 + 0.14 * np.cos((x % 22) / 22 * np.pi)
    img = layer(img, crgb, ca, tex=None, sh=(3, 6, 6, 0.25))
    img = flame_glow(img, [(300, 1280 - 340), (600, 1280 - 370), (380, 1280 - 260), (520, 1280 - 280)])
    vr, va = rgba(vessel(kind, body, accent))
    vx = np.clip((x - 330) / 240, 0, 1)
    vtex = 0.82 + 0.3 * np.clip(np.sin(vx * np.pi), 0, 1) ** 0.8
    img = layer(img, vr, va, tex=vtex, sh=(4, 10, 10, 0.3))
    edge = np.clip(va - blur(va, 2.5) * 0.98, 0, 1)
    img = foil(img, np.clip(edge * 3, 0, 1), 'gold', 1, sh=None)
    def fn(d, s):
        for (hx, L, k) in [(140, 210, 's'), (240, 120, 'm'), (660, 150, 's'), (760, 240, 's')]:
            d.line(P([(hx, 0), (hx, L)], s), fill=255, width=int(1.6 * s))
            if k == 's':
                d.polygon(P(star_points(hx, L + 20, 20, 5, 0.45, -np.pi / 2), s), fill=255)
            else:
                crescent(d, s, hx, L + 22, 22, 0.45, -np.pi / 2)
        ellipse(d, s, 450, 1430, 160, 14, fill=255)
    img = foil(img, M(fn), 'gold', 2.2, sh=(1, 3, 3, 0.25))
    return finish(img, 0.14)


def d_ibrik():
    return sebou('ibrik')


def d_qolla():
    return sebou('qolla')


def d_crescent_baby():
    x, y = grid(H, W)
    img = vgrad([(0, 'FBF3EA'), (0.6, 'F9E6DF'), (1, 'F3D8D6')])
    cl = fbm(H, W, 3, 5, 12)
    cl = cv2.resize(cv2.resize(cl, (W, H // 5)), (W, H))
    img = comp(img, C('FFFFFF'), smooth(0.5, 0.72, cl) * smooth(1150, 1450, y) * 0.8)
    img = comp(img, C('FFFFFF'), smooth(0.52, 0.75, fbm(H, W, 4, 5, 13)) * smooth(260, 60, y) * 0.5)
    def fn(d, s):
        crescent(d, s, 450, 250, 120, 0.5, -1.2)
        for (hx, L, kind) in [(352, 140, 'star'), (410, 220, 'heart'), (470, 170, 'star'), (530, 250, 'star'), (500, 110, 'dot')]:
            top = 300 if hx < 470 else 330
            d.line(P([(hx, top), (hx, top + L)], s), fill=255, width=int(1.6 * s))
            cy = top + L + 18
            if kind == 'star':
                d.polygon(P(star_points(hx, cy, 18, 5, 0.45, -np.pi / 2), s), fill=255)
            elif kind == 'heart':
                ellipse(d, s, hx - 8, cy - 4, 10, 10, fill=255)
                ellipse(d, s, hx + 8, cy - 4, 10, 10, fill=255)
                d.polygon(P([(hx - 17, cy), (hx + 17, cy), (hx, cy + 20)], s), fill=255)
            else:
                ellipse(d, s, hx, cy, 9, 9, fill=255)
        for (sx, sy, r) in [(170, 200, 9), (720, 180, 11), (790, 400, 7), (120, 470, 7)]:
            d.polygon(P(sparkle_pts(sx, sy, r, 0.2), s), fill=255)
    img = foil(img, M(fn), 'gold', 2.6, sh=(2, 5, 6, 0.25))
    return finish(img, 0.1)


def d_bunting():
    x, y = grid(H, W)
    img = paper(H, W, 71, 'FFF8F1')
    cols = ['#F5B5C3', '#AEE1D2', '#F8D98C', '#C9B7EC', '#A9D3F2']
    def flags(d, s, p0, p1, sag, off):
        pts = catenary_pts(p0, p1, sag, 66)
        d.line(P(catenary_pts(p0, p1, sag, 4), s), fill='#C9A35A', width=int(2.4 * s), joint='curve')
        for i in range(len(pts) - 1):
            (x0, y0), (x1, y1) = pts[i], pts[i + 1]
            mx, my = (x0 + x1) / 2, (y0 + y1) / 2
            dx, dy = x1 - x0, y1 - y0
            L = np.hypot(dx, dy) or 1
            nx, ny = -dy / L, dx / L
            a = (x0 + dx * 0.08, y0 + dy * 0.08)
            b = (x1 - dx * 0.08, y1 - dy * 0.08)
            tip = (mx + nx * 84, my + ny * 84)
            d.polygon(P([a, b, tip], s), fill=cols[(i + off) % len(cols)])
    def fn(d, s):
        flags(d, s, (-20, 40), (920, 40), 150, 0)
        flags(d, s, (-20, 210), (920, 200), 110, 2)
        r = rng(4)
        for _ in range(140):
            cx, cy = r.random() * W, 1280 + r.random() * 320
            ellipse(d, s, cx, cy, 4 + r.random() * 5, 4 + r.random() * 5, fill=cols[r.integers(0, 5)])
    rgb, a = rgba(fn)
    img = layer(img, rgb, a, tex=0.92 + 0.1 * fbm(H, W, 60, 2, 3), sh=(2, 6, 6, 0.18))
    def g(d, s):
        cx = W / 2
        line(d, s, [(cx - 140, 1240), (cx - 22, 1240)], 2)
        line(d, s, [(cx + 22, 1240), (cx + 140, 1240)], 2)
        d.polygon(P(star_points(cx, 1240, 12, 5, 0.45, -np.pi / 2), s), fill=255)
    img = foil(img, M(g), 'gold', 1.8, sh=(1, 2, 2, 0.2))
    return finish(img, 0.1)


# ------------------------------------------------------------------ birthday
def d_confetti_noir():
    x, y = grid(H, W)
    img = vgrad([(0, '17161B'), (0.5, '1E1C22'), (1, '111014')])
    img = glow(img, W / 2, H / 2, 500, '2A2630', 0.6)
    r = rng(17)
    def fn(d, s):
        for _ in range(170):
            cx, cy = r.random() * W, r.random() * H
            if 140 < cx < 760 and 400 < cy < 1220:
                continue
            kind = r.random()
            if kind < 0.5:
                w, h = 6 + r.random() * 8, 14 + r.random() * 14
                pts = rot([(cx - w / 2, cy - h / 2), (cx + w / 2, cy - h / 2), (cx + w / 2, cy + h / 2), (cx - w / 2, cy + h / 2)], cx, cy, r.random() * np.pi)
                d.polygon(P(pts, s), fill=255)
            elif kind < 0.75:
                ellipse(d, s, cx, cy, 3 + r.random() * 4, 3 + r.random() * 4, fill=255)
            elif kind < 0.9:
                d.polygon(P(star_points(cx, cy, 8 + r.random() * 10, 5, 0.45, r.random()), s), fill=255)
            else:
                pts = [(cx + k * 7, cy + 12 * np.sin(k * 0.8 + r.random())) for k in range(12)]
                d.line(P(rot(pts, cx, cy, r.random() * np.pi), s), fill=255, width=int(3 * s), joint='curve')
        for yy in (360, 1260):
            line(d, s, [(150, yy), (W / 2 - 30, yy)], 2)
            line(d, s, [(W / 2 + 30, yy), (W - 150, yy)], 2)
            d.polygon(P(star_points(W / 2, yy, 16, 5, 0.45, -np.pi / 2), s), fill=255)
    img = foil(img, M(fn), 'gold', 2, sh=(2, 4, 4, 0.6), rough=1.0)
    bok = np.zeros((H, W), F)
    for _ in range(40):
        cx, cy = r.random() * W, r.random() * H
        cv2.circle(bok, (int(cx), int(cy)), int(10 + r.random() * 30), 0.4 + 0.6 * r.random(), -1, cv2.LINE_AA)
    img = img + blur(bok, 6)[..., None] * C('E8C36A') * 0.12
    return finish(img, 0.25)


def d_neon():
    x, y = grid(H, W)
    row = (y // 46).astype(np.int32)
    off = (row % 2) * 70
    bx = ((x + off) % 140)
    by = y % 46
    mortar = ((bx < 5) | (by < 5)).astype(F)
    bid = ((x + off) // 140).astype(np.int32) * 31 + row * 17
    tone = (np.sin(bid * 12.9898) * 43758.5453) % 1
    brick = C('2A1636') * (0.75 + 0.35 * tone[..., None]) * (0.85 + 0.25 * fbm(H, W, 40, 3, 2))[..., None]
    img = brick * (1 - 0.6 * blur(mortar, 0.8))[..., None]
    img = img * (0.55 + 0.45 * np.exp(-((x - W / 2) ** 2 + (y - H / 2) ** 2) / (2 * 520 ** 2)))[..., None]
    def neon(img, mask, col, k=1.0):
        c = C(col)
        img = img + blur(mask, 40)[..., None] * c * 0.5 * k + blur(mask, 14)[..., None] * c * 0.8 * k + blur(mask, 4)[..., None] * c * 0.9 * k
        return comp(img, np.clip(c * 0.4 + 0.75, 0, 1), np.clip(mask, 0, 1))
    frame = M(lambda d, s: rounded_rect_ring(d, s, (110, 300, W - 110, 1300), 90, 5))
    img = neon(img, frame, 'FF3FA4')
    def stars(d, s):
        for (cx, cy, r) in [(180, 190, 34), (720, 170, 26), (760, 1440, 30), (150, 1430, 22)]:
            pts = star_points(cx, cy, r, 5, 0.45, -np.pi / 2)
            d.line(P(pts + [pts[0]], s), fill=255, width=int(4 * s), joint='curve')
        pts = [(330 + k * 24, 1440 + (16 if k % 2 else -16)) for k in range(11)]
        d.line(P(pts, s), fill=255, width=int(4 * s), joint='curve')
    img = neon(img, M(stars), '3FE6FF', 0.9)
    def heart(d, s):
        cx, cy = 450, 196
        pts = []
        for t in np.linspace(0, 2 * np.pi, 80):
            px = 16 * np.sin(t) ** 3
            py = -(13 * np.cos(t) - 5 * np.cos(2 * t) - 2 * np.cos(3 * t) - np.cos(4 * t))
            pts.append((cx + px * 3.2, cy + py * 3.2))
        d.line(P(pts + [pts[0]], s), fill=255, width=int(4 * s), joint='curve')
    img = neon(img, M(heart), 'FFD34A', 0.9)
    return finish(img, 0.2)


def d_sprinkles():
    x, y = grid(H, W)
    img = vgrad([(0, 'FDE3EA'), (1, 'FCEFE6')])
    img = img * (0.97 + 0.04 * fbm(H, W, 6, 4, 2))[..., None]
    cols = ['#FF7BA9', '#FFD35C', '#6FD8B6', '#7DB8FF', '#B98CF2', '#FFFFFF', '#FF9C5B']
    r = rng(23)
    def fn(d, s):
        for _ in range(900):
            cx, cy = r.random() * W, r.random() * H
            edge = min(cy, H - cy, cx * 2.2, (W - cx) * 2.2)
            if r.random() < np.clip(edge / 300, 0, 1) ** 1.6:
                continue
            a = r.random() * np.pi
            L, w = 9 + r.random() * 6, 3.4
            x0, y0, x1, y1 = cx - L * np.cos(a), cy - L * np.sin(a), cx + L * np.cos(a), cy + L * np.sin(a)
            c = cols[r.integers(0, len(cols))]
            d.line(P([(x0, y0), (x1, y1)], s), fill=c, width=int(2 * w * s))
            ellipse(d, s, x0, y0, w, w, fill=c)
            ellipse(d, s, x1, y1, w, w, fill=c)
    rgb, a = rgba(fn)
    img = layer(img, rgb, a, sh=(1, 2, 2, 0.18))
    hl = np.clip(a - shift(a, 1, 2), 0, 1)
    img = img + blur(hl, 0.6)[..., None] * 0.25
    def g(d, s):
        cx = W / 2
        for yy in (430, 1180):
            line(d, s, [(cx - 120, yy), (cx - 20, yy)], 2)
            line(d, s, [(cx + 20, yy), (cx + 120, yy)], 2)
            d.polygon(P(star_points(cx, yy, 11, 5, 0.45, -np.pi / 2), s), fill=255)
    img = foil(img, M(g), 'rose', 1.6, sh=(1, 2, 2, 0.2))
    return finish(img, 0.08)


def d_cake():
    x, y = grid(H, W)
    img = vgrad([(0, 'FFF1EA'), (0.6, 'FCE3E2'), (1, 'F6D3D8')])
    r = rng(29)
    bok = np.zeros((H, W), F)
    for _ in range(36):
        cv2.circle(bok, (int(r.random() * W), int(r.random() * H * 0.8)), int(12 + r.random() * 34), 0.5 + 0.5 * r.random(), -1, cv2.LINE_AA)
    img = img + blur(bok, 9)[..., None] * C('FFFFFF') * 0.1
    tiers = [(250, 650, 1290, 1440, '#F6C1CF'), (300, 600, 1160, 1290, '#FFF3E4'), (350, 550, 1050, 1160, '#BFE5D8')]
    def body(d, s):
        for x0, x1, y0, y1, c in tiers:
            d.rectangle(P([(x0, y0 + 14), (x1, y1)], s), fill=c)
            ellipse(d, s, (x0 + x1) / 2, y0 + 14, (x1 - x0) / 2, 14, fill=c)
    br, ba = rgba(body)
    cyl = 0.78 + 0.3 * np.clip(np.sin(np.clip((x - 250) / 400, 0, 1) * np.pi), 0, 1) ** 0.6
    img = layer(img, br, ba, tex=cyl, sh=(6, 12, 14, 0.25))
    def icing(d, s):
        rr = rng(3)
        for x0, x1, y0, y1, c in tiers:
            ellipse(d, s, (x0 + x1) / 2, y0 + 14, (x1 - x0) / 2, 14, fill='#FFFFFF')
            d.rectangle(P([(x0, y0 + 14), (x1, y0 + 30)], s), fill='#FFFFFF')
            xx = x0
            while xx < x1 - 10:
                w = 18 + rr.random() * 14
                L = 16 + rr.random() * 34
                d.rectangle(P([(xx, y0 + 26), (min(xx + w, x1), y0 + 26 + L)], s), fill='#FFFFFF')
                ellipse(d, s, xx + w / 2, y0 + 26 + L, w / 2, w / 2, fill='#FFFFFF')
                xx += w + 6 + rr.random() * 10
    ir, ia = rgba(icing)
    img = layer(img, ir, ia, tex=cyl * 0.9 + 0.12, sh=(1, 3, 3, 0.12))
    def dec(d, s):
        rr = rng(8)
        for x0, x1, y0, y1, c in tiers:
            for _ in range(int((x1 - x0) / 9)):
                cx, cy = x0 + 10 + rr.random() * (x1 - x0 - 20), y0 + 70 + rr.random() * (y1 - y0 - 80)
                a = rr.random() * np.pi
                d.line(P([(cx, cy), (cx + 7 * np.cos(a), cy + 7 * np.sin(a))], s), fill=['#FF7BA9', '#FFD35C', '#7DB8FF', '#B98CF2'][rr.integers(0, 4)], width=int(4 * s))
        for k in range(5):
            cx = 372 + k * 39
            candle(d, s, cx, 1060, 90, '#FFFFFF', ['#FF7BA9', '#7DB8FF', '#FFD35C', '#B98CF2', '#6FD8B6'][k])
    dr, da = rgba(dec)
    img = layer(img, dr, da, sh=(1, 2, 2, 0.15))
    img = flame_glow(img, [(372 + k * 39, 1060 - 100) for k in range(5)], 0.8)
    plate = M(lambda d, s: (ellipse(d, s, 450, 1446, 250, 22, fill=255), d.rectangle(P([(430, 1446), (470, 1520)], s), fill=255), ellipse(d, s, 450, 1520, 90, 14, fill=255)))
    img = foil(img, plate, 'gold', 3, sh=(4, 8, 8, 0.25))
    def g(d, s):
        for (sx, sy, rr_) in [(180, 220, 14), (720, 260, 11), (640, 150, 8), (250, 420, 8), (780, 520, 9)]:
            d.polygon(P(sparkle_pts(sx, sy, rr_, 0.2), s), fill=255)
    img = foil(img, M(g), 'gold', 1.6, sh=(1, 2, 2, 0.2))
    return finish(img, 0.1)


# ------------------------------------------------------------------ graduation
def mortarboard(d, s, cx, cy, sc, a):
    top = [(cx - 110 * sc, cy), (cx, cy - 42 * sc), (cx + 110 * sc, cy), (cx, cy + 42 * sc)]
    capb = [(cx - 62 * sc, cy + 14 * sc), (cx + 62 * sc, cy + 14 * sc), (cx + 58 * sc, cy + 78 * sc), (cx, cy + 92 * sc), (cx - 58 * sc, cy + 78 * sc)]
    d.polygon(P(rot(capb, cx, cy, a), s), fill=255)
    d.polygon(P(rot(top, cx, cy, a), s), fill=0)
    inner = [(cx - 100 * sc, cy), (cx, cy - 38 * sc), (cx + 100 * sc, cy), (cx, cy + 38 * sc)]
    d.polygon(P(rot(inner, cx, cy, a), s), fill=255)
    tas = rot([(cx, cy), (cx + 70 * sc, cy + 14 * sc), (cx + 78 * sc, cy + 96 * sc)], cx, cy, a)
    d.line(P(tas, s), fill=255, width=max(1, int(3 * sc * s)), joint='curve')
    tx, ty = tas[-1]
    d.polygon(P(rot([(tx - 8 * sc, ty), (tx + 8 * sc, ty), (tx + 12 * sc, ty + 40 * sc), (tx - 12 * sc, ty + 40 * sc)], tx, ty, a), s), fill=255)
    ellipse(d, s, cx, cy, 7 * sc, 5 * sc, fill=0)


def d_caps():
    x, y = grid(H, W)
    img = vgrad([(0, '0A1434'), (0.55, '13265A'), (1, '0A1434')])
    img = img + (np.exp(-(((x - y * 0.5) - 120) / 220) ** 2) * 0.12)[..., None] * C('4A6BC2')
    img = img + stars_field(400, 8, 0, H, 0.7)[..., None] * C('DDE6FF') * 0.5
    def fn(d, s):
        mortarboard(d, s, 250, 210, 0.9, -0.35)
        mortarboard(d, s, 640, 160, 1.15, 0.28)
        mortarboard(d, s, 470, 360, 0.62, -0.1)
        r = rng(5)
        for _ in range(70):
            cx, cy = r.random() * W, r.random() * H
            if 130 < cx < 770 and 470 < cy < 1300:
                continue
            if r.random() < 0.5:
                d.polygon(P(sparkle_pts(cx, cy, 6 + r.random() * 9, 0.2), s), fill=255)
            else:
                w, h = 5 + r.random() * 6, 11 + r.random() * 10
                d.polygon(P(rot([(cx - w / 2, cy - h / 2), (cx + w / 2, cy - h / 2), (cx + w / 2, cy + h / 2), (cx - w / 2, cy + h / 2)], cx, cy, r.random() * 3), s), fill=255)
        cx = W / 2
        line(d, s, [(cx - 150, 1400), (cx - 24, 1400)], 2.2)
        line(d, s, [(cx + 24, 1400), (cx + 150, 1400)], 2.2)
        d.polygon(P(star_points(cx, 1400, 14, 5, 0.45, -np.pi / 2), s), fill=255)
        rounded_rect_ring(d, s, (44, 44, W - 44, H - 44), 6, 2.2)
    img = foil(img, M(fn), 'gold', 3, sh=(3, 7, 7, 0.55))
    return finish(img, 0.28)


def d_laurel():
    img = paper(H, W, 81, 'F8F3E8')
    img = glow(img, W / 2, 780, 420, 'FFFFFF', 0.1)
    cx, cy, rx, ry = 450, 780, 300, 450
    def branch(d, s, a0, a1):
        ts = np.linspace(a0, a1, 160)
        pts = [(cx + rx * np.cos(t), cy + ry * np.sin(t)) for t in ts]
        d.line(P(pts, s), fill=255, width=int(4 * s), joint='curve')
        n = len(pts)
        for k in range(6, n - 2, 8):
            (x0, y0), (x1, y1) = pts[k - 2], pts[k]
            dx, dy = x1 - x0, y1 - y0
            L = np.hypot(dx, dy) or 1
            ux, uy = dx / L, dy / L
            nx, ny = -uy, ux
            size = 56 - 30 * (k / n)
            for sg in (1, -1):
                tip = (x1 + ux * size * 0.9 + nx * sg * size * 0.55, y1 + uy * size * 0.9 + ny * sg * size * 0.55)
                d.polygon(P(leaf_pts(x1, y1, tip[0], tip[1], size * 0.22), s), fill=255)
            if k % 24 == 6:
                ellipse(d, s, x1 - nx * 22, y1 - ny * 22, 6, 6, fill=255)
        d.polygon(P(leaf_pts(pts[-1][0], pts[-1][1], pts[-1][0] + (pts[-1][0] - pts[-3][0]) * 6, pts[-1][1] + (pts[-1][1] - pts[-3][1]) * 6, 7), s), fill=255)
    def fn(d, s):
        branch(d, s, np.deg2rad(96), np.deg2rad(252))
        branch(d, s, np.deg2rad(84), np.deg2rad(-72))
        bx, by = 450, cy + ry + 4
        for sg in (1, -1):
            loop = bez3((bx, by), (bx + sg * 70, by - 50), (bx + sg * 90, by + 40), (bx, by), 30)
            d.line(P(loop, s), fill=255, width=int(7 * s), joint='curve')
            d.polygon(P([(bx, by), (bx + sg * 30, by + 90), (bx + sg * 48, by + 84), (bx + sg * 8, by)], s), fill=255)
        ellipse(d, s, bx, by, 12, 10, fill=255)
        rounded_rect_ring(d, s, (44, 44, W - 44, H - 44), 4, 2.4)
        rounded_rect_ring(d, s, (58, 58, W - 58, H - 58), 3, 1)
    img = foil(img, M(fn), 'gold', 2.6, sh=(2, 4, 4, 0.3))
    return finish(img, 0.16)


def d_diploma():
    x, y = grid(H, W)
    base = C('163A2C')
    hgt = fbm(H, W, 80, 3, 5) * 0.6 + fbm(H, W, 8, 3, 6) * 0.4
    n = normals(blur(hgt, 1), 6)
    l = lambert(n, (-0.5, -0.6, 0.7))
    img = base * (0.55 + 0.55 * l)[..., None]
    img = glow(img, W / 2, H / 2, 600, '2C6A50', 0.3)
    x0, x1, y0, y1 = 128, 772, 240, 1320
    sheet = paper(H, W, 13, 'F3E7CC')
    dd = np.minimum(np.minimum(x - x0, x1 - x), np.minimum(y - y0, y1 - y))
    sheet = sheet * (1 - 0.16 * np.exp(-np.clip(dd, 0, None) / 40))[..., None]
    sheet = sheet * (0.94 + 0.08 * fbm(H, W, 5, 4, 14))[..., None]
    dm = deckle_mask(H, W, (x0, y0, x1, y1), 4, 3)
    img = shadow(img, dm, 0, 12, 16, 0.55)
    img = comp(img, sheet, dm)
    for (ry0, ry1) in ((206, 262), (1300, 1356)):
        roll = M(lambda d, s, a=ry0, b=ry1: d.rounded_rectangle(P([(x0 - 22, a), (x1 + 22, b)], s), radius=26 * s, fill=255))
        t = np.clip((y - ry0) / (ry1 - ry0), 0, 1)
        shade = 0.62 + 0.5 * np.clip(np.sin(t * np.pi), 0, 1) ** 0.7
        rc = C('EAD9B4') * shade[..., None]
        img = shadow(img, roll, 0, 8, 10, 0.5)
        img = comp(img, rc, roll)
        ends = M(lambda d, s, a=ry0, b=ry1: [ellipse(d, s, xx, (a + b) / 2, 12, (b - a) / 2, fill=255) for xx in (x0 - 22, x1 + 22)])
        img = comp(img, C('C9B187') * shade[..., None], ends)
    def rib(d, s):
        d.polygon(P([(430, 1360), (400, 1500), (420, 1490), (432, 1512), (452, 1380)], s), fill='#9E1F2C')
        d.polygon(P([(470, 1360), (500, 1500), (480, 1490), (468, 1512), (448, 1380)], s), fill='#8A1A26')
    rr, ra = rgba(rib)
    img = layer(img, rr, ra, tex=0.85 + 0.2 * fbm(H, W, 30, 2, 2), sh=(2, 4, 5, 0.4))
    def fn(d, s):
        rounded_rect_ring(d, s, (x0 + 34, y0 + 52, x1 - 34, y1 - 52), 3, 3)
        rounded_rect_ring(d, s, (x0 + 46, y0 + 64, x1 - 46, y1 - 64), 2, 1.2)
        for (cx_, cy_) in [(x0 + 40, y0 + 58), (x1 - 40, y0 + 58), (x0 + 40, y1 - 58), (x1 - 40, y1 - 58)]:
            d.polygon(P(star_points(cx_, cy_, 14, 8, 0.55), s), fill=255)
        ellipse(d, s, 450, 1350, 46, 46, fill=255)
    img = foil(img, M(fn), 'gold', 2.4, sh=(2, 4, 4, 0.35))
    seal_d = M(lambda d, s: (d.polygon(P(star_points(450, 1350, 30, 12, 0.8), s), fill=255), ellipse(d, s, 450, 1350, 18, 18, fill=0)))
    img = foil(img, seal_d * 0.0 + M(lambda d, s: d.polygon(P(star_points(450, 1350, 28, 8, 0.6), s), fill=255)), 'gold', 4, sh=None)
    return finish(img, 0.26)
