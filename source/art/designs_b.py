"""Invitation backgrounds, part B, plus opener assets (seals, doors, curtains, ribbon, paper)."""
import numpy as np
import cv2
from lib import *  # noqa: F401,F403
from designs_a import H, W, smooth, satin, pearls_on, catenary_pts, add_gold, turb, velvet

BRASS = [(0.0, hexc('24160A')), (0.25, hexc('5C3D17')), (0.5, hexc('9C6E2C')), (0.7, hexc('C99A4B')),
         (0.86, hexc('E9C982')), (1.0, hexc('FFF0C4'))]


def C(h):
    return np.array(hexc(h), F) / 255


# ---------- shared materials ----------

def paper(h, w, seed, base='F7F1E4'):
    img = np.zeros((h, w, 3), F) + C(base)
    img = img * (0.965 + 0.05 * fbm(h, w, 3, 5, seed))[..., None]
    fib = np.zeros((h, w), F)
    r = rng(seed + 1)
    for _ in range(int(h * w / 900)):
        x0, y0 = r.random() * w, r.random() * h
        a = r.random() * np.pi
        L = 4 + r.random() * 16
        cv2.line(fib, (int(x0), int(y0)), (int(x0 + L * np.cos(a)), int(y0 + L * np.sin(a))), float(0.4 + 0.6 * r.random()), 1, cv2.LINE_AA)
    img = img - blur(fib, 0.5)[..., None] * 0.035
    img = img + grain(h, w, 0.022, seed + 2)[..., None]
    return np.clip(img, 0, 1)


def deckle_mask(h, w, box, seed, amp=7):
    x0, y0, x1, y1 = box
    m = np.zeros((h, w), F)
    m[y0:y1, x0:x1] = 1
    n = (fbm(h, w, 60, 3, seed) - 0.5) * 2
    d_in = cv2.distanceTransform((m > 0.5).astype(np.uint8), cv2.DIST_L2, 5)
    d_out = cv2.distanceTransform((m < 0.5).astype(np.uint8), cv2.DIST_L2, 5)
    sd = d_in - d_out
    return np.clip((sd + n * amp) / 1.5, 0, 1)


def wax_seal(size=360, base='8E1B2E', seed=3, emblem='star'):
    h = w = size
    cx = cy = size / 2
    yy, xx = np.mgrid[0:h, 0:w].astype(F)
    ang = np.arctan2(yy - cy, xx - cx)
    rr = np.hypot(xx - cx, yy - cy)
    r0 = size * 0.40
    edge = r0 * (1 + 0.06 * np.sin(ang * 5 + 1) + 0.04 * np.sin(ang * 9 + 2) + 0.03 * np.sin(ang * 13))
    blob = np.clip((edge - rr) / 1.5, 0, 1)
    hgt = bevel(blob, size * 0.09) * 1.0
    inner_r = size * 0.29
    rim = np.exp(-((rr - inner_r) / (size * 0.018)) ** 2) * 0.35
    press = np.clip((inner_r - rr) / 2, 0, 1) * -0.28
    def em(d, s):
        c = size / 2
        if emblem == 'star':
            pts = star8(c * s, c * s, size * 0.17 * s, np.pi / 8)
            d.polygon(pts, fill=255)
            d.ellipse([(c - size * 0.205) * s, (c - size * 0.205) * s, (c + size * 0.205) * s, (c + size * 0.205) * s], outline=255, width=int(size * 0.016 * s))
            for k in range(16):
                a = k * np.pi / 8
                px, py = c + size * 0.245 * np.cos(a), c + size * 0.245 * np.sin(a)
                rad = size * 0.012
                d.ellipse([(px - rad) * s, (py - rad) * s, (px + rad) * s, (py + rad) * s], fill=255)
        else:
            for k in range(8):
                a = k * np.pi / 4
                px, py = c + size * 0.1 * np.cos(a), c + size * 0.1 * np.sin(a)
                rad = size * 0.075
                d.ellipse([(px - rad) * s, (py - rad) * s, (px + rad) * s, (py + rad) * s], fill=255)
            d.ellipse([(c - size * 0.05) * s, (c - size * 0.05) * s, (c + size * 0.05) * s, (c + size * 0.05) * s], fill=0)
    emask = draw_mask(h, w, em)
    eh = bevel(emask, size * 0.012) * 0.22
    hgt = hgt + rim + press + eh
    hgt = hgt + fbm(h, w, 12, 3, seed) * 0.05
    n = normals(blur(hgt, 1.0), size * 0.06)
    L = (-0.45, -0.6, 0.7)
    dif = lambert(n, L)
    sp = spec(n, L, 55)
    b = C(base)
    col = b * (0.35 + 0.8 * dif)[..., None] + sp[..., None] * 0.75
    col = col + b * (np.power(1 - np.clip(hgt, 0, 1), 3) * 0.25)[..., None]
    return np.clip(col, 0, 1), blob


def paste(img, rgb, alpha, x, y, shadow_k=0.5, sh=(4, 9, 9)):
    h, w = alpha.shape
    region = img[y:y + h, x:x + w]
    a_sh = blur(np.roll(np.roll(alpha, sh[1], 0), sh[0], 1), sh[2]) * shadow_k
    region = comp(region, np.zeros(3, F), np.clip(a_sh, 0, 1))
    img[y:y + h, x:x + w] = comp(region, rgb, alpha)
    return img


# ---------- designs ----------

def d_silk():
    img = satin(21, 'FFF6EA', 'E2C9A6', '8E6C4B', 1.25)
    a = catenary_pts((-30, 260), (520, -30), 120, 24)
    b = catenary_pts((420, 1660), (960, 1240), 140, 24)
    img = pearls_on(img, a, 11.5, 5)
    img = pearls_on(img, b, 11.5, 6)
    def fn(d, s):
        rounded_rect_ring(d, s, (70, 70, W - 70, H - 70), 200, 2.4)
    img = add_gold(img, draw_mask(H, W, fn), width=2, sh=(1, 3, 3, 0.25))
    return vignette(img, 0.22)


def leather(seed, base):
    r = rng(seed)
    pts = np.full((H, W), 255, np.uint8)
    n = 26000
    pts[r.integers(0, H, n), r.integers(0, W, n)] = 0
    d = cv2.distanceTransform(pts, cv2.DIST_L2, 3).astype(F)
    cells = 1 - np.clip(d / 6.0, 0, 1)
    hgt = blur(cells, 1.2) * 0.5 + fbm(H, W, 5, 4, seed + 1) * 0.6
    return hgt


def d_leather():
    base = C('0E4A3A')
    hgt = leather(4, base)
    # debossed geometric border and cartouche
    def fn(d, s):
        for k in range(0, 23):
            cy = 98 + k * 64
            for cx in (98, W - 98):
                d.polygon(star8(cx * s, cy * s, 22 * s, np.pi / 8), fill=255)
        for k in range(1, 12):
            cx = 98 + k * 64
            if cx > W - 120:
                break
            for cy in (98, H - 98):
                d.polygon(star8(cx * s, cy * s, 22 * s, np.pi / 8), fill=255)
    deboss = draw_mask(H, W, fn)
    cx, cy = W / 2, H / 2 + 20
    yy, xx = np.mgrid[0:H, 0:W].astype(F)
    ang = np.arctan2(yy - cy, xx - cx)
    rx, ry = 300, 470
    rr = np.sqrt(((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2)
    lobe = 1 + 0.035 * np.cos(ang * 16)
    cart = np.clip((lobe - rr) * 160, 0, 1)
    ring = np.clip((lobe - rr) * 160, 0, 1) - np.clip((lobe * 0.975 - rr) * 160, 0, 1)
    hgt = hgt - bevel(deboss, 4) * 0.55 - cart * 0.18
    n = normals(blur(hgt, 0.8), 9)
    L = (-0.4, -0.65, 0.7)
    dif = lambert(n, L)
    sp = spec(n, L, 25)
    img = base * (0.42 + 0.75 * dif)[..., None] + sp[..., None] * 0.12
    img = img * (0.9 + 0.2 * fbm(H, W, 2, 4, 9))[..., None]
    # gold tooling: double lines + cartouche ring
    def tool(d, s):
        rounded_rect_ring(d, s, (52, 52, W - 52, H - 52), 6, 3)
        rounded_rect_ring(d, s, (146, 146, W - 146, H - 146), 6, 2)
    tl = np.clip(draw_mask(H, W, tool) + ring, 0, 1)
    img = add_gold(img, tl, width=2.2, sh=(1, 2, 2, 0.35))
    return vignette(img, 0.3)


def ebru(seed):
    x, y = grid(H, W)
    r = rng(seed)
    cols = [C('0B1E4F'), C('163A7A'), C('E9D9B0'), C('C99A3E'), C('0E5E6B'), C('F4EEDF'), C('2D2A6E')]
    widths = r.integers(10, 46, 120)
    stripe = np.zeros(W * 3, int)
    pos, k = 0, 0
    while pos < W * 3:
        w_ = widths[k % len(widths)]
        stripe[pos:pos + w_] = r.integers(0, len(cols))
        pos += w_
        k += 1
    idx = stripe[(x + W).astype(int)]
    img = np.zeros((H, W, 3), F)
    for i, c in enumerate(cols):
        img[idx == i] = c
    dx = 60 * np.sin(y / 70.0) + 25 * np.sin(y / 23.0 + 1)
    dy = 30 * np.sin(x / 40.0)
    img = np.dstack([warp(img[..., c], dx, dy) for c in range(3)])
    for _ in range(9):
        cx, cy = r.random() * W, r.random() * H
        rad = 90 + r.random() * 170
        dd = np.hypot(x - cx, y - cy)
        f = np.exp(-(dd / rad) ** 2)
        a = (x - cx) * f * -0.55
        b = (y - cy) * f * -0.55
        img = np.dstack([warp(img[..., c], a, b) for c in range(3)])
    comb = 14 * np.sin(x / 9.0) * np.sin(y / 300.0)
    img = np.dstack([warp(img[..., c], comb * 0.3, comb) for c in range(3)])
    img = blur(img, 0.7)
    return np.clip(img * (0.92 + 0.12 * fbm(H, W, 3, 4, seed + 3))[..., None], 0, 1)


def d_paper_seal():
    img = ebru(11)
    box = (105, 150, W - 105, H - 150)
    m = deckle_mask(H, W, box, 7)
    pap = paper(H, W, 5)
    x, y = grid(H, W)
    pap = pap * (1 - 0.05 * (y / H))[..., None]
    img = shadow(img, m, 6, 14, 16, 0.55)
    img = comp(img, pap, m)
    seal, a = wax_seal(250, '8E1B2E', 4)
    img = paste(img, seal, a, int(W / 2 - 125), 1215, 0.55, (3, 8, 8))
    return vignette(img, 0.2)


def d_nile():
    x, y = grid(H, W)
    hz = 1010
    sky = ramp(y / hz, [(0, hexc('241A55')), (0.38, hexc('6E3478')), (0.66, hexc('D2566A')), (0.86, hexc('F79A5B')), (1, hexc('FFD27A'))])
    sx, sy = 450, 965
    dsun = np.hypot(x - sx, y - sy)
    sky = sky + (np.exp(-(dsun / 260) ** 2) * 0.45)[..., None] * C('FFB25E')
    cl = fbm(H, W, 3, 5, 3)
    cl = cv2.resize(cv2.resize(cl, (W, H // 6)), (W, H))
    clouds = smooth(0.52, 0.75, cl) * (y < hz - 60) * smooth(150, 500, y)
    lightc = ramp(y / hz, [(0, hexc('6A3C8A')), (0.6, hexc('F08A7A')), (1, hexc('FFD9A0'))])
    sky = comp(sky, lightc * 1.05, clouds * 0.55)
    sun = np.clip((70 - dsun) / 2, 0, 1)
    sky = comp(sky, C('FFF3C9'), sun)
    sky = sky + (np.exp(-(dsun / 110) ** 2) * 0.5)[..., None] * C('FFE1A0')
    img = sky.copy()
    # water: reflection with ripples
    wy = y > hz
    ry = np.clip(2 * hz - y, 0, hz - 1)
    rip = (fbm(H, W, 40, 3, 5) - 0.5) * 18 * smooth(hz, H, y)
    ripy = (fbm(H, W, 30, 3, 6) - 0.5) * 8
    refl = np.dstack([cv2.remap(sky[..., c], (x + rip).astype(F), (ry + ripy).astype(F), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT) for c in range(3)])
    water = refl * 0.72 + C('1A0F3A') * 0.18
    img[wy] = water[wy]
    r = rng(9)
    glit = np.zeros((H, W), F)
    for _ in range(1400):
        gy = int(hz + 4 + (r.random() ** 1.6) * (H - hz - 10))
        spread = 30 + (gy - hz) * 0.55
        gx = int(sx + r.normal() * spread * 0.55)
        L = int(4 + r.random() * 18 * (gy - hz) / (H - hz) + 3)
        if 0 <= gx < W - L:
            glit[gy, gx:gx + L] += 0.6 + 0.6 * r.random()
    img = img + blur(glit, 0.8)[..., None] * C('FFE3A6') * 0.9
    # far bank with palms
    def bank(d, s):
        pts = [(0, (hz + 6) * s)]
        for k in range(0, W + 20, 20):
            pts.append((k * s, (hz - 4 - 6 * np.sin(k / 60.0)) * s))
        pts += [(W * s, (hz + 6) * s)]
        d.polygon(pts, fill=255)
        for px in (40, 95, 690, 760, 830):
            top = hz - 70 - (px % 37)
            d.line([(px) * s, (hz - 2) * s, (px + 6) * s, top * s], fill=255, width=int(4 * s))
            for k in range(7):
                a = -np.pi + 0.2 + k * 0.45
                ex, ey = px + 6 + 38 * np.cos(a), top + 22 * np.sin(a) + 10
                d.line([(px + 6) * s, top * s, ((px + 6 + ex) / 2) * s, (top - 8) * s, ex * s, ey * s], fill=255, width=int(4 * s), joint='curve')
    img = comp(img, C('1E0F2B'), draw_mask(H, W, bank))
    def boat(d, s):
        bx, by = 250, 1130
        d.polygon([((bx - 70) * s, by * s), ((bx + 80) * s, by * s), ((bx + 60) * s, (by + 16) * s), ((bx - 52) * s, (by + 16) * s)], fill=255)
        d.line([bx * s, by * s, (bx - 4) * s, (by - 190) * s], fill=255, width=int(4 * s))
        d.polygon([((bx - 6) * s, (by - 200) * s), ((bx + 95) * s, (by - 8) * s), ((bx - 2) * s, (by - 10) * s)], fill=255)
        d.line([(bx - 70) * s, (by - 150) * s, (bx + 30) * s, (by - 230) * s], fill=255, width=int(3 * s))
    bm = draw_mask(H, W, boat)
    img = comp(img, C('170A22'), bm)
    refl_b = np.flipud(bm)
    refl_b = np.roll(refl_b, -(H - 2 * 1146), 0)
    img = comp(img, C('170A22'), np.clip(warp(refl_b, rip * 0.6, ripy) * 0.35 * (y > 1146), 0, 1))
    img = img + grain(H, W, 0.015, 4)[..., None]
    return np.clip(vignette(img, 0.2), 0, 1)


def star_cross_cells(x0, y0, x1, y1, step):
    polys = []
    for gy in np.arange(y0 - step, y1 + step, step):
        for gx in np.arange(x0 - step, x1 + step, step):
            polys.append(('star', star8(gx, gy, step * 0.42, np.pi / 8)))
            cx, cy = gx + step / 2, gy + step / 2
            r = step * 0.30
            cross = [(cx - r * 0.38, cy - r), (cx + r * 0.38, cy - r), (cx + r * 0.38, cy - r * 0.38), (cx + r, cy - r * 0.38), (cx + r, cy + r * 0.38),
                     (cx + r * 0.38, cy + r * 0.38), (cx + r * 0.38, cy + r), (cx - r * 0.38, cy + r), (cx - r * 0.38, cy + r * 0.38), (cx - r, cy + r * 0.38),
                     (cx - r, cy - r * 0.38), (cx - r * 0.38, cy - r * 0.38)]
            polys.append(('cross', cross))
    return polys


def d_glass():
    x, y = grid(H, W)
    wall = ramp(fbm(H, W, 6, 5, 2), [(0, hexc('120B14')), (0.6, hexc('221522')), (1, hexc('34222E'))])
    wall = wall * (0.85 + 0.25 * fbm(H, W, 40, 3, 3))[..., None]
    ax0, ay0, ax1, ay1 = 160, 130, 740, 1000
    def arch(d, s):
        span = ax1 - ax0
        cxa = (ax0 + ax1) / 2
        ys = ay0 + 0.866 * span * 0.62
        pts = [(ax0, ay1), (ax0, ys)]
        for k in range(1, 41):
            th = np.pi - k * (np.pi / 3) / 40
            px = ax1 + span * np.cos(th)
            py = ys + (ys - ay0) / (0.866 * span) * span * np.sin(th) * -1
            pts.append((px, py))
        for k in range(40, -1, -1):
            th = np.pi - k * (np.pi / 3) / 40
            px = ax0 - span * np.cos(th) + 0
            px = 2 * cxa - (ax1 + span * np.cos(th))
            py = ys + (ys - ay0) / (0.866 * span) * span * np.sin(th) * -1
            pts.append((px, py))
        pts += [(ax1, ys), (ax1, ay1)]
        d.polygon([(px * s, py * s) for px, py in pts], fill=255)
    am = draw_mask(H, W, arch)
    am = cv2.erode(am, np.ones((3, 3), np.uint8))
    glass = np.zeros((H, W, 3), F)
    cells = np.zeros((H, W), F)
    palette = {'star': [C('C81E3A'), C('E8A12A'), C('1D5FB8')], 'cross': [C('0F8C7A'), C('2C3E9E'), C('D9452B')]}
    r = rng(5)
    lead = np.zeros((H, W), F)
    from PIL import Image, ImageDraw
    ss = 2
    li = Image.new('L', (W * ss, H * ss), 0)
    ld = ImageDraw.Draw(li)
    ci = Image.new('L', (W * ss, H * ss), 0)
    cd = ImageDraw.Draw(ci)
    polys = star_cross_cells(ax0, ay0, ax1, ay1, 116)
    for i, (kind, poly) in enumerate(polys):
        cd.polygon([(px * ss, py * ss) for px, py in poly], fill=int(1 + i % 250))
        ld.line([(px * ss, py * ss) for px, py in poly] + [(poly[0][0] * ss, poly[0][1] * ss)], fill=255, width=int(7 * ss))
    lead = np.asarray(li.resize((W, H), Image.LANCZOS)).astype(F) / 255
    cid = np.asarray(ci.resize((W, H), Image.NEAREST)).astype(int)
    bgc = C('F2C14E') * 0.9
    glass[:] = C('2A5DA8')
    for k in range(1, 251):
        sel = cid == k
        if not sel.any():
            continue
        kind = polys[(k - 1)][0] if k - 1 < len(polys) else 'star'
        glass[sel] = palette[kind][r.integers(0, 3)]
    glass[cid == 0] = bgc
    tex = 0.78 + 0.35 * fbm(H, W, 30, 3, 8)
    xx, yy = grid(H, W)
    center = np.exp(-(((xx - 450) / 420) ** 2 + ((yy - 560) / 520) ** 2))
    glass = glass * (tex * (0.55 + 0.75 * center))[..., None]
    lead_n = normals(blur(lead, 1.2), 3)
    lead_col = C('1A1A1E') * (0.5 + 0.9 * lambert(lead_n, (-0.4, -0.6, 0.7)))[..., None]
    win = comp(glass, lead_col, lead)
    img = comp(wall, win, am)
    glow = blur(am * center, 40)[..., None] * C('F2A35A') * 0.55
    img = img + glow * (1 - am)[..., None]
    frame = np.clip(cv2.dilate(am, np.ones((15, 15), np.uint8)) - am, 0, 1)
    img = add_gold(img, frame, width=4, sh=(2, 4, 6, 0.6))
    return np.clip(vignette(img, 0.3), 0, 1)


def d_clouds():
    x, y = grid(H, W)
    sky = ramp(y / H, [(0, hexc('9FB2EA')), (0.45, hexc('C9C3EF')), (0.75, hexc('F2CADB')), (1, hexc('FBE3D7'))])
    mx, my = 640, 280
    dm = np.hypot(x - mx, y - my)
    sky = sky + (np.exp(-(dm / 180) ** 2) * 0.35)[..., None] * C('FFF6E0')
    moon = np.clip((62 - dm) / 1.5, 0, 1)
    crater = fbm(H, W, 30, 4, 4)
    sky = comp(sky, C('FFF8E8') * (0.9 + 0.1 * crater)[..., None], moon)
    def cloud_layer(seed, yc, height, scale):
        t = turb(H, W, 3 * scale, 5, seed)
        prof = np.exp(-((y - yc) / height) ** 2)
        dens = smooth(0.25, 0.55, t * 0.8 + prof * 0.9 - 0.45)
        return dens
    img = sky
    for seed, yc, hgt_, sc, lit in [(11, 560, 110, 1.0, 'FFFFFF'), (12, 1180, 170, 1.2, 'FFF9FB'), (13, 1500, 200, 1.4, 'FFFFFF')]:
        dns = cloud_layer(seed, yc, hgt_, sc)
        shade = np.clip(blur(dns, 10) - blur(np.roll(dns, -14, 0), 10), 0, 1)
        col = C(lit) * (1 - 0.35 * shade)[..., None] + C('D9C6E6') * (0.35 * shade)[..., None]
        img = comp(img, col, np.clip(dns, 0, 1) * 0.95)
    r = rng(3)
    spk = np.zeros((H, W), F)
    for _ in range(60):
        px, py = int(r.random() * W), int(r.random() * H * 0.9)
        rad = 3 + r.random() * 7
        cv2.line(spk, (int(px - rad), py), (int(px + rad), py), 1.0, 1, cv2.LINE_AA)
        cv2.line(spk, (px, int(py - rad)), (px, int(py + rad)), 1.0, 1, cv2.LINE_AA)
    img = img + blur(spk, 0.6)[..., None] * C('FFFFFF') * 0.8 + blur(spk, 3)[..., None] * C('FFE7B0') * 0.4
    return np.clip(img + grain(H, W, 0.01, 2)[..., None], 0, 1)


def balloon(img, cx, cy, rx, ry, base, seed, gold=False):
    h, w = img.shape[:2]
    x0, x1 = max(0, int(cx - rx - 4)), min(w, int(cx + rx + 5))
    y0, y1 = max(0, int(cy - ry - 4)), min(h, int(cy + ry + 22))
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(F)
    dx, dy = (xx - cx) / rx, (yy - cy) / ry
    dy = np.where(dy > 0, dy * (1 - 0.12 * dy), dy)
    d2 = dx * dx + dy * dy
    inside = np.clip((1 - d2) * rx * 0.5, 0, 1)
    knot = np.clip(1 - np.hypot(xx - cx, (yy - (cy + ry + 6)) * 1.4) / 7, 0, 1)
    nz = np.sqrt(np.clip(1 - d2, 0, 1))
    nn = np.dstack([dx, dy, nz])
    L = unit((-0.5, -0.65, 0.6))
    dif = np.clip((nn * L).sum(2), 0, 1)
    sp = np.power(np.clip((nn * unit((-0.35, -0.5, 1.0))).sum(2), 0, 1), 80)
    soft = np.power(np.clip((nn * unit((-0.3, -0.45, 1.0))).sum(2), 0, 1), 8)
    rim = np.power(1 - nz, 3)
    b = C(base)
    if gold:
        col = ramp(0.25 + 0.55 * dif + 0.25 * soft, GOLD)
    else:
        col = b * (0.45 + 0.6 * dif)[..., None] + b * rim[..., None] * 0.35
        col = col + soft[..., None] * 0.18
    col = np.clip(col + sp[..., None] * 0.95, 0, 1)
    a = np.clip(inside + knot, 0, 1)[..., None]
    img[y0:y1, x0:x1] = img[y0:y1, x0:x1] * (1 - a) + col * a
    return img


def d_balloons():
    x, y = grid(H, W)
    img = ramp(y / H, [(0, hexc('FFF6EE')), (0.6, hexc('FCE7E4')), (1, hexc('F7DCD6'))])
    r = rng(4)
    bok = np.zeros((H, W), F)
    for _ in range(26):
        cv2.circle(bok, (int(r.random() * W), int(r.random() * H)), int(18 + r.random() * 40), 0.5 + 0.5 * r.random(), -1, cv2.LINE_AA)
    img = img + blur(bok, 6)[..., None] * C('FFFFFF') * 0.25
    strings = np.zeros((H, W), F)
    specs = [(170, 260, 95, 118, 'F2A7B5', False), (310, 175, 88, 110, 'C9A45C', True), (95, 470, 80, 100, 'FFFFFF', False),
             (730, 290, 96, 120, 'A9C3B0', False), (600, 170, 82, 103, 'F2A7B5', False), (805, 520, 78, 98, 'C9A45C', True),
             (250, 1380, 80, 100, 'FFFFFF', False), (690, 1360, 86, 108, 'F2A7B5', False)]
    for (cx, cy, rx, ry, col, gold) in specs:
        pts = []
        for k in range(40):
            t = k / 39
            pts.append((cx + 18 * np.sin(t * 7 + cx), cy + ry + 8 + t * 260))
        pts = np.array(pts, np.int32)
        cv2.polylines(strings, [pts], False, 1.0, 1, cv2.LINE_AA)
    img = comp(img, C('B9A28A'), np.clip(strings * 0.8, 0, 1))
    shadow_layer = np.zeros((H, W), F)
    for (cx, cy, rx, ry, col, gold) in specs:
        cv2.ellipse(shadow_layer, (int(cx + 14), int(cy + 26)), (int(rx), int(ry)), 0, 0, 360, 1.0, -1)
    img = comp(img, C('B07A7A'), np.clip(blur(shadow_layer, 22) * 0.18, 0, 1))
    for i, (cx, cy, rx, ry, col, gold) in enumerate(specs):
        img = balloon(img, cx, cy, rx, ry, col, i, gold)
    def conf(d, s):
        for _ in range(70):
            cx, cy = r.random() * W, r.random() * H
            if 140 < cx < 760 and 560 < cy < 1220:
                continue
            ww, hh = 6 + r.random() * 8, 3 + r.random() * 4
            a = r.random() * np.pi
            pts = [(cx + dx * np.cos(a) - dy * np.sin(a), cy + dx * np.sin(a) + dy * np.cos(a)) for dx, dy in [(-ww, -hh), (ww, -hh), (ww, hh), (-ww, hh)]]
            d.polygon([(px * s, py * s) for px, py in pts], fill=255)
    cm = draw_mask(H, W, conf)
    rgb, a = gold_render(cm, width=1.2, seed=3, rough=1.0)
    img = comp(img, rgb, a)
    return np.clip(img + grain(H, W, 0.012, 5)[..., None], 0, 1)


# ---------- opener assets ----------

def wood_leaf(w=450, h=1600, seed=2):
    x, y = np.mgrid[0:h, 0:w].astype(F)[::-1]
    yy, xx = np.mgrid[0:h, 0:w].astype(F)
    n = fbm(h, w, 3, 5, seed)
    streak = cv2.resize(fbm(h // 8, w, 40, 3, seed + 1), (w, h))
    rings = np.sin((xx * 0.03 + n * 5 + streak * 2) * 2.0)
    fine = cv2.resize(fbm(h // 20, w, 120, 2, seed + 7), (w, h))
    t = 0.48 + 0.12 * rings + 0.22 * (streak - 0.5) + 0.18 * (fine - 0.5)
    img = ramp(t, [(0, hexc('2B160A')), (0.45, hexc('5E3517')), (0.75, hexc('7E4B24')), (1, hexc('9A6334'))])
    def panels(d, s):
        for (py0, py1) in [(90, 700), (780, 1510)]:
            d.rounded_rectangle([60 * s, py0 * s, (w - 60) * s, py1 * s], radius=8 * s, outline=255, width=int(16 * s))
        cx, cy = w / 2, 395
        for rr in (150, 104):
            d.line([(px, py) for px, py in star8(cx * s, cy * s, rr * s, np.pi / 8)] + [star8(cx * s, cy * s, rr * s, np.pi / 8)[0]], fill=255, width=int(9 * s), joint='curve')
        d.ellipse([(cx - 26) * s, (cy - 26) * s, (cx + 26) * s, (cy + 26) * s], fill=255)
        for ky in range(830, 1480, 92):
            for kx in range(100, w - 90, 92):
                d.polygon(star8((kx + 23) * s, (ky + 23) * s, 30 * s, np.pi / 8), outline=255, width=int(6 * s))
    m = draw_mask(h, w, panels)
    hgt = -bevel(m, 5) * 1.0 + fbm(h, w, 30, 3, seed + 2) * 0.06
    nn = normals(blur(hgt, 0.8), 9)
    lit = 0.45 + 0.75 * lambert(nn, (-0.4, -0.6, 0.7))
    img = img * lit[..., None]
    ring_m = draw_mask(h, w, lambda d, s: d.ellipse([(w - 110) * s, 760 * s, (w - 46) * s, 824 * s], outline=255, width=int(11 * s)))
    rgb, a = gold_render(ring_m, width=5, palette=BRASS, seed=4)
    img = shadow(img, a, 3, 7, 6, 0.6)
    img = comp(img, rgb, a)
    edge = np.clip((w - 1 - xx) / 14, 0, 1)
    img = img * (0.55 + 0.45 * edge)[..., None]
    return np.clip(img, 0, 1)


def curtain_leaf(w=450, h=1600, seed=3, base='7A0E2C'):
    yy, xx = np.mgrid[0:h, 0:w].astype(F)
    r = rng(seed)
    hgt = np.zeros((h, w), F)
    for k in range(9):
        f = 0.02 + r.random() * 0.05
        ph = r.random() * 6.28
        hgt += np.sin(xx * f + ph + yy * 0.0004 * k) * (1.0 / (k + 1)) * 30
    hgt += fbm(h, w, 6, 4, seed) * 10
    nn = normals(blur(hgt, 2), 0.6)
    dif = lambert(nn, (-0.5, -0.3, 0.6))
    graze = np.power(1 - np.clip(nn[..., 2], 0, 1), 1.5)
    b = C(base)
    img = b * (0.25 + 0.95 * dif)[..., None] + C('F08AA6') * (graze * 0.35)[..., None]
    img = img * (0.9 + 0.15 * fbm(h, w, 40, 2, seed + 1))[..., None]
    fringe = np.zeros((h, w), F)
    fringe[h - 60:h - 50, :] = 1
    for k in range(0, w, 7):
        fringe[h - 50:h - 8 - (k % 3) * 4, k:k + 3] = 1
    rgb, a = gold_render(fringe, width=2, seed=6)
    img = comp(img, rgb, a)
    return np.clip(img, 0, 1)


def ribbon_band(w=130, h=1600, base='F3E6D3'):
    yy, xx = np.mgrid[0:h, 0:w].astype(F)
    u = xx / (w - 1)
    prof = 0.55 + 0.45 * np.sin(u * np.pi)
    wr = fbm(h, w, 8, 3, 5)
    sheen = np.exp(-((u - 0.38 - 0.08 * (wr - 0.5)) / 0.12) ** 2)
    b = C(base)
    img = b * (0.62 + 0.42 * prof)[..., None] + (sheen * 0.35)[..., None]
    edge = np.clip(np.minimum(xx, w - 1 - xx) / 3, 0, 1)
    img = img * (0.75 + 0.25 * edge)[..., None]
    return np.clip(img, 0, 1)


def bow(w=520, h=360, base='F3E6D3', seed=2):
    cx, cy = w / 2, h * 0.40
    def fn(d, s):
        for side in (-1, 1):
            pts = []
            for k in range(80):
                t = k / 79 * 2 * np.pi
                lx = 105 * (1 - np.cos(t)) * 0.5 * (1 + 0.25 * np.sin(t))
                ly = 70 * np.sin(t) * (0.35 + 0.65 * (1 - np.cos(t)) * 0.5)
                ang = np.deg2rad(-14) * side
                rx = lx * np.cos(ang) - ly * np.sin(ang)
                ry = lx * np.sin(ang) + ly * np.cos(ang)
                pts.append(((cx + side * (rx + 18)) * s, (cy + ry) * s))
            d.polygon(pts, fill=255)
            tail = [(cx + side * 8, cy + 18), (cx + side * 40, cy + 24), (cx + side * 120, h - 20), (cx + side * 96, h - 40), (cx + side * 84, h - 6), (cx + side * 4, cy + 34)]
            d.polygon([(px * s, py * s) for px, py in tail], fill=255)
        d.rounded_rectangle([(cx - 30) * s, (cy - 36) * s, (cx + 30) * s, (cy + 38) * s], radius=16 * s, fill=255)
    m = draw_mask(h, w, fn)
    hgt = bevel(m, 30)
    yy, xx = np.mgrid[0:h, 0:w].astype(F)
    crease = np.exp(-(((np.abs(xx - cx) - 70) / 18) ** 2)) * (np.abs(yy - cy) < 60)
    hgt = hgt - 0.25 * crease * m + 0.08 * np.sin(np.hypot(xx - cx, yy - cy) * 0.09) * m
    nn = normals(blur(hgt, 1.5), 38)
    L = (-0.45, -0.6, 0.65)
    b = C(base)
    col = b * (0.42 + 0.68 * lambert(nn, L))[..., None] + spec(nn, L, 22)[..., None] * 0.4
    return np.clip(col, 0, 1), m
