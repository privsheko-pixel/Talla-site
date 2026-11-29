"""Invitation backgrounds, part D: Gulf and Egyptian scenes (sea, desert, skylines, lanterns, coffee)."""
import numpy as np
import cv2
from kit import *  # noqa: F401,F403
from kit import shadow, shift, PAL, H, W, C, F, P, M, rgba, foil, paint, layer, vgrad, glow, plaster, linen, star_points, ellipse, line, bez, bez3, leaf_pts, pointed_arch, emboss, finish, cells_to_img, satin, velvet, fbm, blur, grain, comp, gold_render, grid, rng, warp, smooth, rounded_rect_ring, hexc, pearls_on, catenary_pts, skyline_mask, stars_field, sparkle_pts, paper
from designs_c import sadu_rows


# ------------------------------------------------------------------ shapes
def palm(d, s, x, y, h, lean=0.0, n=11, seed=1, sc=1.0):
    r = rng(seed)
    top = (x + lean * h, y - h)
    trunk = bez((x, y), (x + lean * h * 0.2, y - h * 0.5), top, 30)
    for i, (px, py) in enumerate(trunk):
        t = i / (len(trunk) - 1)
        w = (9 - 4 * t) * sc
        ellipse(d, s, px, py, w, w * 0.9, fill=255)
    for k in range(n):
        a = np.pi + 0.15 + k * (np.pi - 0.3) / (n - 1) + r.normal() * 0.08
        L = (70 + r.random() * 40) * sc
        tip = (top[0] + L * np.cos(a), top[1] + L * np.sin(a) * 0.55 + L * 0.42)
        ctrl = (top[0] + L * 0.55 * np.cos(a), top[1] - L * 0.32 + L * 0.3 * np.sin(a) * 0.4)
        spine = bez(top, ctrl, tip, 18)
        d.line(P(spine, s), fill=255, width=max(1, int(3.2 * sc * s)), joint='curve')
        for j in range(2, len(spine) - 1):
            (x0, y0), (x1, y1) = spine[j - 1], spine[j]
            dx, dy = x1 - x0, y1 - y0
            Ls = np.hypot(dx, dy) or 1
            nx, ny = -dy / Ls, dx / Ls
            ll = (16 - 11 * j / len(spine)) * sc
            for sg in (1, -1):
                d.line(P([(x1, y1), (x1 + nx * sg * ll + dx / Ls * ll * 0.8, y1 + ny * sg * ll + dy / Ls * ll * 0.8 + ll * 0.25)], s), fill=255, width=max(1, int(2.2 * sc * s)))
    ellipse(d, s, top[0], top[1] + 6 * sc, 9 * sc, 7 * sc, fill=255)


def barjeel(d, s, x, y, w, h):
    d.rectangle(P([(x, y - h), (x + w, y)], s), fill=255)
    for k in range(3):
        sx = x + w * (0.2 + 0.3 * k)
        d.rectangle(P([(sx - w * 0.06, y - h * 0.92), (sx + w * 0.06, y - h * 0.58)], s), fill=0)
    for k in range(5):
        tx = x + k * w / 4
        d.polygon(P([(tx - w * 0.07, y - h), (tx + w * 0.07, y - h), (tx, y - h - w * 0.16)], s), fill=255)
    d.rectangle(P([(x - w * 0.06, y - h * 0.55), (x + w * 1.06, y - h * 0.5)], s), fill=255)


def kuwait_towers(d, s, x, y, sc):
    def needle(cx, hgt, w0):
        d.polygon(P([(cx - w0, y), (cx + w0, y), (cx + 1.6 * sc, y - hgt), (cx - 1.6 * sc, y - hgt)], s), fill=255)
    needle(x, 560 * sc, 15 * sc)
    ellipse(d, s, x, y - 300 * sc, 64 * sc, 64 * sc, fill=255)
    ellipse(d, s, x, y - 420 * sc, 30 * sc, 30 * sc, fill=255)
    needle(x + 112 * sc, 420 * sc, 12 * sc)
    ellipse(d, s, x + 112 * sc, y - 268 * sc, 52 * sc, 52 * sc, fill=255)
    needle(x + 196 * sc, 300 * sc, 7 * sc)


def fanous(cx, ty, sc=1.0):
    """Ramadan lantern: returns (frame drawing fn, glass drawing fn)."""
    def X(dx):
        return cx + dx * sc
    def Y(dy):
        return ty + dy * sc
    def frame(d, s):
        ellipse(d, s, X(0), Y(10), 10 * sc, 10 * sc, outline=255, width=max(1, int(3 * sc * s)))
        ellipse(d, s, X(0), Y(28), 7 * sc, 7 * sc, fill=255)
        d.pieslice([X(-24) * s, Y(34) * s, X(24) * s, Y(86) * s], 180, 360, fill=255)
        d.rectangle(P([(X(-38), Y(60)), (X(38), Y(70))], s), fill=255)
        d.polygon(P([(X(-36), Y(70)), (X(36), Y(70)), (X(58), Y(124)), (X(-58), Y(124))], s), outline=255, width=max(1, int(5 * sc * s)))
        for k in (-1, 1):
            d.line(P([(X(k * 12), Y(70)), (X(k * 20), Y(124))], s), fill=255, width=max(1, int(3 * sc * s)))
        d.rectangle(P([(X(-62), Y(122)), (X(62), Y(134))], s), fill=255)
        d.polygon(P([(X(-58), Y(134)), (X(58), Y(134)), (X(50), Y(250)), (X(-50), Y(250))], s), outline=255, width=max(1, int(6 * sc * s)))
        for k in (-1, 1):
            d.line(P([(X(k * 19), Y(134)), (X(k * 17), Y(250))], s), fill=255, width=max(1, int(5 * sc * s)))
        for k in (-1, 0, 1):
            bx = k * 37
            arc, _ = pointed_arch(X(bx - 13), X(bx + 13), Y(170), Y(236), 0.8, 12)
            d.line(P(arc, s), fill=255, width=max(1, int(2.2 * sc * s)), joint='curve')
        d.rectangle(P([(X(-54), Y(248)), (X(54), Y(260))], s), fill=255)
        d.polygon(P([(X(-48), Y(260)), (X(48), Y(260)), (X(14), Y(302)), (X(-14), Y(302))], s), fill=255)
        d.polygon(P([(X(-8), Y(300)), (X(8), Y(300)), (X(0), Y(336))], s), fill=255)
        ellipse(d, s, X(0), Y(340), 5 * sc, 5 * sc, fill=255)
    def glass(d, s, cols):
        d.polygon(P([(X(-34), Y(72)), (X(34), Y(72)), (X(55), Y(122)), (X(-55), Y(122))], s), fill=cols[0])
        for k, c in zip((-1, 0, 1), cols[1:4]):
            x0, x1 = (k - 0.5) * 38, (k + 0.5) * 38
            d.polygon(P([(X(max(x0, -56)), Y(136)), (X(min(x1, 56)), Y(136)), (X(min(x1 * 0.9, 48)), Y(248)), (X(max(x0 * 0.9, -48)), Y(248))], s), fill=c)
    return frame, glass


def dallah(d, s, cx, by, sc=1.0):
    def X(dx):
        return cx + dx * sc
    def Y(dy):
        return by + dy * sc
    prof = [(72, 0), (78, -14), (74, -40), (66, -70), (54, -100), (40, -130), (32, -152), (34, -160), (46, -168), (36, -176), (30, -190), (38, -204), (50, -212)]
    pts = [(X(px), Y(py)) for px, py in prof] + [(X(-px), Y(py)) for px, py in prof[::-1]]
    d.polygon(P(pts, s), fill=255)
    ellipse(d, s, X(0), Y(0), 76 * sc, 10 * sc, fill=255)
    lid = [(52, -212), (44, -226), (26, -238), (16, -262), (10, -270), (14, -276), (8, -286), (11, -292), (5, -304), (0, -316)]
    pts = [(X(px), Y(py)) for px, py in lid] + [(X(-px), Y(py)) for px, py in lid[::-1]]
    d.polygon(P(pts, s), fill=255)
    ellipse(d, s, X(0), Y(-320), 6 * sc, 6 * sc, fill=255)
    sp_out = bez3((-50, -60), (-118, -96), (-150, -170), (-196, -246), 30)
    sp_in = bez3((-34, -96), (-92, -120), (-126, -178), (-182, -246), 30)
    poly = [(X(px), Y(py)) for px, py in sp_out] + [(X(px), Y(py)) for px, py in sp_in[::-1]]
    d.polygon(P(poly, s), fill=255)
    d.polygon(P([(X(-196), Y(-246)), (X(-214), Y(-262)), (X(-180), Y(-252))], s), fill=255)
    hd = bez3((40, -186), (118, -196), (110, -86), (58, -60), 30)
    d.line(P([(X(px), Y(py)) for px, py in hd], s), fill=255, width=max(1, int(11 * sc * s)), joint='curve')
    for yy in (-40, -100, -176):
        pass


def finjan(d, s, cx, by, sc=1.0):
    d.polygon(P([(cx - 26 * sc, by - 46 * sc), (cx + 26 * sc, by - 46 * sc), (cx + 17 * sc, by), (cx - 17 * sc, by)], s), fill=255)
    ellipse(d, s, cx, by - 46 * sc, 26 * sc, 6 * sc, fill=255)
    ellipse(d, s, cx, by + 2 * sc, 22 * sc, 4 * sc, fill=255)


def crescent(d, s, cx, cy, r, phase=0.62, rot=0.0):
    ellipse(d, s, cx, cy, r, r, fill=255)
    ox, oy = r * phase * np.cos(rot), r * phase * np.sin(rot)
    ellipse(d, s, cx + ox, cy + oy, r * 0.9, r * 0.9, fill=0)


# ------------------------------------------------------------------ designs
def d_pearl_sea():
    x, y = grid(H, W)
    img = vgrad([(0, '0A3A47'), (0.45, '0E4F5E'), (1, '05202A')])
    ang = (x - W * 0.5) / (y + 400)
    rays = (0.5 + 0.5 * np.sin(ang * 22 + fbm(H, W, 2, 2, 4)[0:1, :] * 4)) ** 3
    img = img + (rays * smooth(1100, 0, y) * 0.16)[..., None] * C('8FE3DC')
    img = glow(img, W / 2, -80, 520, '6FD0CC', 0.22)
    img = img + stars_field(260, 6, 0, H, 0.6)[..., None] * C('BFF0EA') * 0.35
    for (p0, p1, sag, sd, rr) in [((-30, 40), (930, 30), 330, 3, 10.5), ((-30, 110), (930, 120), 190, 2, 9.5), ((-30, 170), (930, 160), 90, 1, 8.5)]:
        img = pearls_on(img, catenary_pts(p0, p1, sag, rr * 2.2), rr, sd)
    def fn(d, s):
        rounded_rect_ring(d, s, (52, 52, W - 52, H - 52), 30, 2.4)
        cx, by = W / 2, 1480
        for k in range(15):
            a = np.pi + 0.18 + k * (np.pi - 0.36) / 14
            d.line(P([(cx, by), (cx + 150 * np.cos(a), by + 150 * np.sin(a))], s), fill=255, width=int(3.4 * s))
        rim = []
        for k in range(15):
            a0 = np.pi + 0.18 + (k - 0.5) * (np.pi - 0.36) / 14
            a1 = np.pi + 0.18 + (k + 0.5) * (np.pi - 0.36) / 14
            for t in np.linspace(a0, a1, 6):
                rr = 150 + 9 * np.sin((t - a0) / (a1 - a0) * np.pi)
                rim.append((cx + rr * np.cos(t), by + rr * np.sin(t)))
        d.line(P(rim, s), fill=255, width=int(4 * s), joint='curve')
        d.polygon(P([(cx - 40, by), (cx + 40, by), (cx + 26, by + 22), (cx - 26, by + 22)], s), fill=255)
        for row, yy in enumerate((1400, 1430)):
            for side in (-1, 1):
                pts = []
                for xx in np.linspace(80, 330, 60):
                    pts.append((cx + side * (cx - xx), yy + 9 * np.sin(xx / 22 + row)))
                d.line(P(pts, s), fill=255, width=int(2.2 * s), joint='curve')
    img = foil(img, M(fn), 'gold', 2.6, sh=(2, 4, 4, 0.45))
    img = pearls_on(img, [(W / 2, 1426)], 36, 7)
    img = glow(img, W / 2, 1426, 110, 'FFF6E4', 0.2)
    return finish(img, 0.3)


def d_dunes():
    x, y = grid(H, W)
    img = vgrad([(0, 'EBC4C6'), (0.35, 'F6D6CF'), (0.6, 'FDE7D6'), (1, 'FFF0E2')], 0, 1000)
    img = glow(img, 640, 300, 200, 'FFF4EC', 0.25)
    def sky(d, s):
        crescent(d, s, 650, 250, 44, 0.5, -0.5)
        d.polygon(P(star_points(560, 200, 10, 5, 0.42, -np.pi / 2), s), fill=255)
        for (sx, sy, sr) in [(250, 180, 5), (330, 300, 4), (760, 420, 4), (140, 380, 3)]:
            d.polygon(P(star_points(sx, sy, sr, 4, 0.3, -np.pi / 2), s), fill=255)
    img = foil(img, M(sky), 'rose', 2, sh=(1, 2, 3, 0.2))
    layers = [(1060, 'E8B3A0', 'D9967F', 1), (1170, 'E2A48D', 'C98066', 2), (1300, 'D9937A', 'B86B54', 3), (1440, 'CC8268', 'A85A45', 4)]
    for base, c1, c2, sd in layers:
        r = rng(sd)
        ph = r.random(3) * 6
        ridge = base - 70 * np.sin(x[0] / (260 + 40 * sd) + ph[0]) - 30 * np.sin(x[0] / 110 + ph[1]) - 18 * fbm(1, W, 6, 2, sd)[0]
        mask = (y >= ridge[None, :]).astype(F)
        mask = blur(mask, 0.8)
        crest_d = np.clip((y - ridge[None, :]) / 220, 0, 1)
        slope = np.gradient(ridge)[None, :]
        lit = np.clip(0.5 + slope * 0.9, 0, 1)
        col = ramp(crest_d * 0.6 + (1 - lit) * 0.4, [(0, hexc(c1)), (1, hexc(c2))])
        rip = 1 - 0.035 * (0.5 + 0.5 * np.sin((y - ridge[None, :] * 0.6) / 6 + fbm(H, W, 20, 2, sd) * 8))
        img = comp(img, col * rip[..., None], mask)
    return finish(img, 0.16)


def d_cairo_dawn():
    x, y = grid(H, W)
    img = vgrad([(0, 'B9D2E6'), (0.4, 'E6E3DA'), (0.72, 'F6DDBB'), (1, 'F3C994')], 0, 1460)
    img = glow(img, 450, 1400, 380, 'FFE6B8', 0.35)
    cl = fbm(H, W, 3, 5, 9)
    cl = cv2.resize(cv2.resize(cl, (W, H // 7)), (W, H))
    img = comp(img, C('FFF6EA'), smooth(0.55, 0.78, cl) * smooth(1250, 700, y) * 0.5)
    far = skyline_mask(1440, 15, 0.7)
    img = comp(img, C('E9C99C'), far * 0.55)
    near = skyline_mask(1500, 9, 0.95)
    img = foil(img, near, 'gold', 3, sh=(0, 3, 6, 0.25))
    def fn(d, s):
        crescent(d, s, 450, 230, 34, 0.48, -np.pi / 2)
        cx = 450
        line(d, s, [(cx - 130, 330), (cx - 20, 330)], 2)
        line(d, s, [(cx + 20, 330), (cx + 130, 330)], 2)
        d.polygon(P(star_points(cx, 330, 10, 8, 0.55), s), fill=255)
        for (bx, by, k) in [(220, 520, 1), (262, 548, 0.8), (640, 470, 0.9)]:
            line(d, s, bez((bx - 14 * k, by - 4 * k), (bx - 6 * k, by - 10 * k), (bx, by), 8) + bez((bx, by), (bx + 6 * k, by - 10 * k), (bx + 14 * k, by - 4 * k), 8), 2)
    img = foil(img, M(fn), 'gold', 2, sh=(1, 2, 3, 0.2))
    return finish(img, 0.14)


def d_palms():
    x, y = grid(H, W)
    img = vgrad([(0, 'EFB97C'), (0.45, 'F7D7A4'), (0.75, 'FCE9C6'), (1, 'FFF2D9')], 0, 1320)
    img = glow(img, 300, 1240, 160, 'FFF3D2', 0.5)
    img = glow(img, 300, 1240, 420, 'FFD28A', 0.25)
    sun = M(lambda d, s: ellipse(d, s, 300, 1240, 70, 70, fill=255))
    img = comp(img, C('FFF6E0'), sun * 0.85)
    ground = 1370
    def far(d, s):
        d.rectangle(P([(0, ground - 20), (W, H)], s), fill=255)
        for k, xx in enumerate((40, 120, 640, 830)):
            palm(d, s, xx, ground - 15, 150 + 30 * (k % 2), 0.08 * (-1) ** k, 9, 20 + k, 0.7)
    img = comp(img, C('C98F5A'), M(far) * 0.6)
    def near(d, s):
        d.polygon(P([(0, ground)] + [(xx, ground - 10 * np.sin(xx / 120)) for xx in range(0, W + 30, 30)] + [(W, H), (0, H)], s), fill=255)
        barjeel(d, s, 520, ground, 74, 300)
        barjeel(d, s, 650, ground, 58, 220)
        d.rectangle(P([(470, ground - 120), (760, ground)], s), fill=255)
        for k in range(6):
            ax = 486 + k * 46
            d.rectangle(P([(ax, ground - 92), (ax + 18, ground - 40)], s), fill=0)
        palm(d, s, 160, ground, 330, 0.12, 12, 3, 1.15)
        palm(d, s, 300, ground, 250, -0.1, 11, 4, 0.95)
        palm(d, s, 830, ground, 290, -0.14, 12, 5, 1.05)
    nm = M(near)
    img = comp(img, vgrad([(0, '5A3622'), (1, '3A2216')], 900, H), nm)
    rim = np.clip(nm - shift(nm, 3, 3), 0, 1)
    img = img + blur(rim, 1)[..., None] * C('F6C27A') * 0.5
    def fn(d, s):
        rounded_rect_ring(d, s, (40, 40, W - 40, H - 40), 4, 2.4)
        cx = W / 2
        line(d, s, [(cx - 130, 200), (cx - 20, 200)], 2)
        line(d, s, [(cx + 20, 200), (cx + 130, 200)], 2)
        d.polygon(P(star_points(cx, 200, 10, 8, 0.55), s), fill=255)
    img = foil(img, M(fn), 'gold', 2, sh=(1, 2, 3, 0.2))
    return finish(img, 0.18)


def d_ghabga():
    x, y = grid(H, W)
    img = vgrad([(0, '04202F'), (0.5, '0A3445'), (0.82, '15505F'), (1, '0A2C38')], 0, H)
    img = img + stars_field(900, 31, 0, 1100, 1.0)[..., None] * C('E8F4F2') * 0.8
    img = glow(img, 690, 250, 160, 'FFE3A8', 0.22)
    def moon(d, s):
        crescent(d, s, 690, 250, 62, 0.42, -2.6)
    mm = M(moon)
    img = foil(img, mm, 'gold', 3, sh=None)
    img = img + blur(mm, 18)[..., None] * C('FFD98A') * 0.35
    sea = 1380
    def towers(d, s):
        kuwait_towers(d, s, 610, sea, 0.95)
    tm = M(towers)
    tcol = vgrad([(0, '0B2F40'), (1, '06212E')], 800, sea)
    img = comp(img, tcol, tm)
    rim = np.clip(tm - shift(tm, -3, 2), 0, 1)
    img = img + blur(rim, 0.8)[..., None] * C('FFD98A') * 0.6
    dots = np.zeros((H, W), F)
    r = rng(4)
    for (cx, cy, rr) in [(610, sea - 285, 61), (610, sea - 399, 28), (716, sea - 255, 49)]:
        for _ in range(int(rr * 4)):
            a, d0 = r.random() * 2 * np.pi, np.sqrt(r.random()) * rr * 0.9
            cv2.circle(dots, (int(cx + d0 * np.cos(a)), int(cy + d0 * np.sin(a))), 2, 1.0, -1, cv2.LINE_AA)
    img = img + dots[..., None] * C('7FD3C8') * 0.6
    wy = y > sea
    ry = np.clip(2 * sea - y, 0, sea - 1)
    rip = (fbm(H, W, 40, 3, 5) - 0.5) * 16
    refl = np.dstack([cv2.remap(img[..., c], (x + rip).astype(F), (ry + rip * 0.3).astype(F), cv2.INTER_LINEAR) for c in range(3)])
    img[wy] = (refl * 0.55 + C('05202B') * 0.4)[wy]
    def orn(d, s):
        for (hx, L, kind) in [(120, 230, 'star'), (200, 140, 'moon'), (290, 300, 'star')]:
            d.line(P([(hx, 0), (hx, L)], s), fill=255, width=int(2 * s))
            if kind == 'star':
                d.polygon(P(star_points(hx, L + 26, 26, 8, 0.55), s), fill=255)
                ellipse(d, s, hx, L + 26, 8, 8, fill=0)
            else:
                crescent(d, s, hx, L + 26, 24, 0.45, -np.pi / 2)
        d.line(P([(60, 1440), (W - 60, 1440)], s), fill=255, width=int(2 * s))
    img = foil(img, M(orn), 'gold', 2.2, sh=(1, 3, 3, 0.4))
    return finish(img, 0.3)


def d_fanous():
    x, y = grid(H, W)
    img = vgrad([(0, '0B1440'), (0.55, '17276A'), (1, '0A1236')])
    img = img + stars_field(700, 12, 0, H, 0.9)[..., None] * C('DDE4FF') * 0.6
    specs = [(170, 120, 0.82, ['#E9483B', '#F2B53A', '#2FA36B', '#E9483B']), (450, 40, 1.0, ['#2F7FD8', '#F2B53A', '#E9483B', '#2F7FD8']), (730, 150, 0.78, ['#2FA36B', '#E9483B', '#F2B53A', '#2FA36B'])]
    for cx, ty, sc, cols in specs:
        frame, glass = fanous(cx, ty, sc)
        grgb, ga = rgba(lambda d, s, g=glass, c=cols: g(d, s, c))
        hot = glow(np.zeros((H, W, 3), F), cx, ty + 190 * sc, 70 * sc, 'FFF3C8', 0.9)
        img = img + blur(ga, 40 * sc)[..., None] * (grgb * 0.6 + 0.4) * 0.45
        img = comp(img, np.clip(grgb * 0.75 + hot * 0.6, 0, 1), ga * 0.95)
        img = foil(img, M(frame), 'brass', 1.6, sh=(2, 4, 4, 0.5))
        chain = M(lambda d, s, cx=cx, ty=ty: d.line(P([(cx, 0), (cx, ty)], s), fill=255, width=int(2 * s)))
        img = foil(img, chain, 'brass', 1, sh=None)
    def fn(d, s):
        crescent(d, s, 300, 470, 26, 0.45, -2.4)
        for (sx, sy, sr) in [(610, 520, 9), (90, 560, 7), (820, 640, 7)]:
            d.polygon(P(star_points(sx, sy, sr, 5, 0.42, -np.pi / 2), s), fill=255)
        rounded_rect_ring(d, s, (44, 44, W - 44, H - 44), 6, 2.2)
        for i in range(14):
            bx = 70 + i * ((W - 140) / 13)
            arc, _ = pointed_arch(bx - 22, bx + 22, H - 130, H - 90, 0.8, 10)
            d.line(P(arc, s), fill=255, width=int(2.4 * s), joint='curve')
        d.rectangle(P([(64, H - 90), (W - 64, H - 86)], s), fill=255)
    img = foil(img, M(fn), 'gold', 2, sh=(1, 3, 3, 0.4))
    return finish(img, 0.3)


def d_dallah():
    img = velvet(91, '3A1F14', 'B4784C')
    img = glow(img, 450, 1250, 380, 'A0623A', 0.25)
    def fn(d, s):
        dallah(d, s, 400, 1450, 1.3)
        finjan(d, s, 640, 1450, 1.15)
        finjan(d, s, 740, 1450, 0.98)
        rounded_rect_ring(d, s, (46, 46, W - 46, H - 46), 5, 2.6)
        rounded_rect_ring(d, s, (60, 60, W - 60, H - 60), 4, 1.2)
        cx = W / 2
        line(d, s, [(cx - 140, 210), (cx - 22, 210)], 2)
        line(d, s, [(cx + 22, 210), (cx + 140, 210)], 2)
        d.polygon(P(star_points(cx, 210, 11, 8, 0.55), s), fill=255)
    img = foil(img, M(fn), 'gold', 3, sh=(3, 6, 7, 0.55))
    g = sadu_rows(W // 5 + 1, 6, 8)
    rgb, a = cells_to_img(g[:16], ['1E1A19', 'F1E8D8', 'A3262B', 'C4622D', 'D7BF98'], 5, 5, 0, H - 44 - 80, 3)
    a[H - 44:] = 0
    img = shadow(img, a, 0, -3, 4, 0.4)
    img = comp(img, rgb, a)
    return finish(img, 0.3)
