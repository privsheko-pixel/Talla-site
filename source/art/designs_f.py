"""Invitation backgrounds, part F: flowers (jasmine garlands, Taif roses, orange blossom, painted fresco)."""
import numpy as np
import cv2
from PIL import Image, ImageDraw
from kit import *  # noqa: F401,F403
from kit import shadow, shift, H, W, C, F, P, M, rgba, foil, paint, layer, vgrad, glow, plaster, star_points, ellipse, line, bez, bez3, leaf_pts, pointed_arch, emboss, finish, velvet, fbm, blur, grain, comp, gold_render, grid, rng, warp, smooth, rounded_rect_ring, hexc, catenary_pts, paper, sparkle_pts
from designs_e import watercolor, rot


def soften(rgb, a, seed, wob=1.6, bl=0.7):
    w = (fbm(H, W, 60, 2, seed) - 0.5) * 2 * wob
    rgb, a = warp(rgb, w, -w), np.clip(warp(a, w, -w), 0, 1)
    return blur(rgb, bl), np.clip(blur(a, bl), 0, 1)


def edge_dark(img, a, k=0.25, s=2.0):
    e = np.clip(a - blur(a, s), 0, 1)
    return np.clip(img * (1 - e * k)[..., None], 0, 1)


# ------------------------------------------------------------------ flowers
def jasmine(d, s, cx, cy, r, rr, open_=True):
    a0 = rr.random() * np.pi
    if not open_:
        pts = leaf_pts(cx, cy + r * 0.6, cx + r * 0.3, cy - r * 0.9, r * 0.38)
        d.polygon(P(pts, s), fill='#FBF7EF')
        d.polygon(P(leaf_pts(cx + r * 0.05, cy - r * 0.2, cx + r * 0.3, cy - r * 0.9, r * 0.2), s), fill='#F3DCD8')
        return
    for layer_, (n, sc, col) in enumerate([(6, 1.0, '#F2EEE6'), (6, 0.72, '#FFFFFF')]):
        for k in range(n):
            a = a0 + k * 2 * np.pi / n + layer_ * np.pi / n
            px, py = cx + np.cos(a) * r * 0.48 * sc, cy + np.sin(a) * r * 0.48 * sc
            pts = rot([(px - r * 0.42 * sc, py - r * 0.3 * sc), (px + r * 0.42 * sc, py + r * 0.3 * sc)], px, py, 0)
            d.ellipse([(px - r * 0.46 * sc) * s, (py - r * 0.32 * sc) * s, (px + r * 0.46 * sc) * s, (py + r * 0.32 * sc) * s], fill=col)
    ellipse(d, s, cx, cy, r * 0.22, r * 0.22, fill='#EFE7D2')
    ellipse(d, s, cx, cy, r * 0.1, r * 0.1, fill='#D9CDA3')


def rose(d, s, cx, cy, R, rr, pal=('#F7C9D2', '#EE9BB0', '#D9637F', '#B23A5A')):
    rings = [(1.0, 7, pal[0]), (0.8, 6, pal[1]), (0.6, 6, pal[1]), (0.42, 5, pal[2]), (0.26, 4, pal[3])]
    a0 = rr.random() * np.pi
    for i, (rf, n, col) in enumerate(rings):
        for k in range(n):
            a = a0 + k * 2 * np.pi / n + i * 0.5
            px, py = cx + np.cos(a) * R * rf * 0.42, cy + np.sin(a) * R * rf * 0.42
            pr = R * rf * 0.62
            box = [(px - pr) * s, (py - pr * 0.8) * s, (px + pr) * s, (py + pr * 0.8) * s]
            d.ellipse(box, fill=col)
            arc = [(px + pr * 0.9 * np.cos(t), py + pr * 0.72 * np.sin(t)) for t in np.linspace(a - 1.0, a + 1.0, 10)]
            d.line(P(arc, s), fill=pal[min(3, i + 1)], width=max(1, int(1.6 * s)))
    sp = [(cx + R * 0.16 * (1 - t) * np.cos(t * 9 + a0), cy + R * 0.16 * (1 - t) * np.sin(t * 9 + a0)) for t in np.linspace(0, 1, 30)]
    d.line(P(sp, s), fill=pal[3], width=max(1, int(2.2 * s)), joint='curve')


def leaf(d, s, x0, y0, x1, y1, w, col='#5E8A5A', vein='#3E6A44'):
    d.polygon(P(leaf_pts(x0, y0, x1, y1, w), s), fill=col)
    d.line(P([(x0, y0), (x0 + (x1 - x0) * 0.92, y0 + (y1 - y0) * 0.92)], s), fill=vein, width=max(1, int(1.4 * s)))


def blossom(d, s, cx, cy, r, rr):
    a0 = rr.random() * np.pi
    for k in range(5):
        a = a0 + k * 2 * np.pi / 5
        d.polygon(P(leaf_pts(cx, cy, cx + np.cos(a) * r, cy + np.sin(a) * r, r * 0.34), s), fill='#FFFDF6')
        d.line(P([(cx + np.cos(a) * r * 0.2, cy + np.sin(a) * r * 0.2), (cx + np.cos(a) * r * 0.75, cy + np.sin(a) * r * 0.75)], s), fill='#EDE6D3', width=max(1, int(1.2 * s)))
    ellipse(d, s, cx, cy, r * 0.2, r * 0.2, fill='#D7E3A0')
    for k in range(10):
        a = a0 + k * 2 * np.pi / 10
        ex, ey = cx + np.cos(a) * r * 0.42, cy + np.sin(a) * r * 0.42
        d.line(P([(cx, cy), (ex, ey)], s), fill='#E8D58A', width=max(1, int(1.2 * s)))
        ellipse(d, s, ex, ey, r * 0.06, r * 0.06, fill='#E0A93B')


# ------------------------------------------------------------------ designs
def d_full_yasmin():
    img = velvet(113, '0C3A30', '3E9C80')
    img = blur(img, 3)
    img = glow(img, W / 2, H / 2, 520, '1E5C4E', 0.3)
    rr = rng(7)
    def garlands(d, s):
        for (p0, p1, sag) in [((-40, -10), (940, -10), 330), ((-40, -40), (940, -40), 220), ((-40, 60), (940, 60), 130)]:
            pts = catenary_pts(p0, p1, sag, 30)
            for i, (x, y) in enumerate(pts):
                if i % 7 == 3:
                    leaf(d, s, x, y, x + 30 * (1 if i % 2 else -1), y - 16, 7, '#2F6B4C', '#1F4A35')
                jasmine(d, s, x + rr.normal() * 2, y + rr.normal() * 2, 19 + rr.random() * 6, rr, open_=rr.random() > 0.15)
        for x0, L in [(70, 560), (830, 560), (135, 380), (765, 380)]:
            for k in range(int(L / 28)):
                jasmine(d, s, x0 + rr.normal() * 2, 1600 - 50 - k * 28, 17 + rr.random() * 5, rr, open_=rr.random() > 0.2)
            jasmine(d, s, x0, 1600 - 50 - L, 18, rr, open_=False)
    rgb, a = rgba(garlands)
    rgb, a = soften(rgb, a, 3, 0.6, 0.4)
    img = shadow(img, a, 2, 6, 6, 0.55)
    img = comp(img, rgb, a)
    def fn(d, s):
        cx = W / 2
        for yy in (520, 1240):
            line(d, s, [(cx - 150, yy), (cx - 24, yy)], 2.2)
            line(d, s, [(cx + 24, yy), (cx + 150, yy)], 2.2)
            d.polygon(P(star_points(cx, yy, 12, 8, 0.55), s), fill=255)
    img = foil(img, M(fn), 'gold', 2, sh=(1, 3, 3, 0.4))
    return finish(img, 0.3)


def d_ward_taifi():
    img = paper(H, W, 121, 'FCF5F1')
    img = watercolor(img, [(120, 120, 360, 'F5D3DA', 0.55), (800, 1500, 380, 'F5D3DA', 0.55), (760, 200, 220, 'F9E4D6', 0.35), (150, 1420, 220, 'E9EFD9', 0.35)], 9)
    rr = rng(11)
    def bouquet(d, s, cx, cy, flip):
        sg = -1 if flip else 1
        for k in range(9):
            a = rr.random() * 2 * np.pi
            L = 90 + rr.random() * 90
            x1, y1 = cx + np.cos(a) * L, cy + np.sin(a) * L
            leaf(d, s, cx + np.cos(a) * 40, cy + np.sin(a) * 40, x1, y1, 16 + rr.random() * 8, ['#6F9A62', '#5E8A5A', '#88AE76'][k % 3], '#3E6A44')
        for (dx, dy, R) in [(0, 0, 86), (100 * sg, 70, 62), (-60 * sg, 110, 58), (130 * sg, -40, 44), (40 * sg, -100, 40)]:
            rose(d, s, cx + dx, cy + dy, R, rr)
        for (dx, dy) in [(190 * sg, 130), (-140 * sg, -60), (200 * sg, 30)]:
            bx, by = cx + dx, cy + dy
            d.polygon(P(leaf_pts(bx, by + 18, bx, by - 26, 12), s), fill='#E07A93')
            for k in (-1, 1):
                d.polygon(P(leaf_pts(bx, by + 18, bx + k * 12, by - 8, 5), s), fill='#5E8A5A')
    def fn(d, s):
        bouquet(d, s, 130, 150, False)
        bouquet(d, s, 770, 1450, True)
    rgb, a = rgba(fn)
    rgb, a = soften(rgb, a, 5, 1.4, 0.8)
    img = shadow(img, a, 2, 5, 7, 0.2)
    img = comp(img, rgb * (0.94 + 0.1 * fbm(H, W, 40, 2, 3))[..., None], a)
    img = edge_dark(img, a, 0.3)
    def g(d, s):
        cx = W / 2
        for yy in (470, 1150):
            line(d, s, [(cx - 140, yy), (cx - 22, yy)], 2)
            line(d, s, [(cx + 22, yy), (cx + 140, yy)], 2)
            d.polygon(P([(cx, yy - 10), (cx + 10, yy), (cx, yy + 10), (cx - 10, yy)], s), fill=255)
    img = foil(img, M(g), 'rose', 1.6, sh=(1, 2, 2, 0.2))
    return finish(img, 0.1)


def d_zahr():
    x, y = grid(H, W)
    img = vgrad([(0, 'FFFBF2'), (0.6, 'FDF3E6'), (1, 'F9E9D8')])
    img = img * (0.98 + 0.03 * fbm(H, W, 5, 4, 3))[..., None]
    rr = rng(17)
    def branch(d, s, pts, flip):
        d.line(P(pts, s), fill='#6B5A3A', width=int(4 * s), joint='curve')
        for i in range(3, len(pts) - 1, 3):
            (x0, y0), (x1, y1) = pts[i - 1], pts[i]
            sg = 1 if (i // 3) % 2 else -1
            L = 70 + rr.random() * 30
            ang = np.arctan2(y1 - y0, x1 - x0) + sg * (0.7 + rr.random() * 0.4)
            leaf(d, s, x1, y1, x1 + np.cos(ang) * L, y1 + np.sin(ang) * L, 15, ['#2F5B33', '#3C6E3E'][i % 2], '#1F3F24')
        for i in range(2, len(pts), 4):
            bx, by = pts[i]
            for k in range(3):
                a = rr.random() * 2 * np.pi
                fx, fy = bx + np.cos(a) * 28, by + np.sin(a) * 28
                if rr.random() < 0.7:
                    blossom(d, s, fx, fy, 22 + rr.random() * 6, rr)
                else:
                    ellipse(d, s, fx, fy, 9, 11, fill='#FFFDF6')
    def fn(d, s):
        branch(d, s, bez3((-20, 260), (160, 230), (260, 120), (420, 40), 26), False)
        branch(d, s, bez3((920, 360), (760, 330), (700, 190), (560, 90), 22), True)
        branch(d, s, bez3((-20, 1500), (180, 1460), (300, 1560), (480, 1520), 24), False)
        branch(d, s, bez3((920, 1380), (780, 1420), (700, 1520), (600, 1600), 20), True)
    rgb, a = rgba(fn)
    rgb, a = soften(rgb, a, 9, 0.5, 0.5)
    img = shadow(img, a, 3, 8, 8, 0.25)
    gloss = np.clip(a - shift(a, 2, 3), 0, 1)
    img = comp(img, rgb, a)
    img = img + blur(gloss, 1.2)[..., None] * 0.12
    def g(d, s):
        rounded_rect_ring(d, s, (54, 54, W - 54, H - 54), 4, 1.8)
        cx = W / 2
        line(d, s, [(cx - 140, 560), (cx - 22, 560)], 2)
        line(d, s, [(cx + 22, 560), (cx + 140, 560)], 2)
        d.polygon(P(star_points(cx, 560, 10, 5, 0.42, -np.pi / 2), s), fill=255)
    img = foil(img, M(g), 'gold', 1.8, sh=(1, 2, 2, 0.2))
    return finish(img, 0.1)


def d_jidariya():
    img = plaster('E9D3B4', 131, 0.08)
    x, y = grid(H, W)
    arch, apex = pointed_arch(150, 750, 520, 1440, 0.62)
    win = M(lambda d, s: d.polygon(P(arch, s), fill=255))
    rr = rng(21)
    def mural(d, s):
        outer, _ = pointed_arch(110, 790, 520, 1480, 0.62)
        d.polygon(P(outer, s), fill='#A8553E')
        mid, _ = pointed_arch(124, 776, 520, 1466, 0.62)
        d.polygon(P(mid, s), fill='#D9B27A')
        d.polygon(P(arch, s), fill='#F6EBD6')
        for i in range(0, len(arch) - 1, 6):
            (x0, y0) = arch[i]
            if y0 > 1430:
                continue
            for off in (-1,):
                leaf(d, s, x0, y0, x0 + rr.normal() * 26, y0 - 22 - rr.random() * 16, 9, '#7E9A6A', '#5E7A50')
            if i % 18 == 0:
                for k in range(5):
                    a = k * 2 * np.pi / 5
                    d.polygon(P(leaf_pts(x0, y0, x0 + np.cos(a) * 16, y0 + np.sin(a) * 16, 6), s), fill=['#C2665A', '#4E7FA0', '#E0A84A'][(i // 18) % 3])
                ellipse(d, s, x0, y0, 4, 4, fill='#F4E6C8')
        for (cx, cy) in [(140, 300), (760, 300), (100, 760), (800, 760)]:
            for k in range(8):
                a = k * np.pi / 4
                d.polygon(P(leaf_pts(cx, cy, cx + np.cos(a) * 34, cy + np.sin(a) * 34, 10), s), fill=['#C2665A', '#E0A84A'][k % 2])
            ellipse(d, s, cx, cy, 9, 9, fill='#4E7FA0')
        d.rectangle(P([(0, 1500), (W, 1600)], s), fill='#A8553E')
        for i in range(0, W, 60):
            d.polygon(P([(i, 1500), (i + 60, 1500), (i + 30, 1540)], s), fill='#D9B27A')
    rgb, a = rgba(mural)
    rgb, a = soften(rgb, a, 4, 1.2, 0.6)
    loss = smooth(0.7, 0.74, fbm(H, W, 22, 5, 6))
    fade = 0.95 + 0.07 * fbm(H, W, 6, 4, 7)
    tex = (0.97 + 0.05 * fbm(H, W, 120, 2, 8)) * fade
    img = comp(img, np.clip(rgb * tex[..., None], 0, 1), a * (1 - loss * 0.85))
    crack = (np.abs(fbm(H, W, 5, 5, 9) - 0.5) < 0.0025) & (fbm(H, W, 3, 2, 10) > 0.6)
    img = img * (1 - blur(crack.astype(F), 0.5) * 0.18)[..., None]
    def g(d, s):
        cx = W / 2
        d.polygon(P(star_points(cx, apex + 70, 14, 8, 0.55), s), fill=255)
        line(d, s, [(cx - 120, 1330), (cx - 20, 1330)], 2)
        line(d, s, [(cx + 20, 1330), (cx + 120, 1330)], 2)
    img = foil(img, M(g), 'gold', 1.8, sh=(1, 2, 2, 0.25))
    return finish(img, 0.22)
