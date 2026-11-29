"""Invitation backgrounds, part A: marble, velvet, Cairo night, gold foil tiles."""
import numpy as np
import cv2
from lib import *  # noqa: F401,F403

H, W = 1600, 900


def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def vein(phase, width):
    v = np.abs(np.sin(phase * np.pi))
    return np.exp(-(v * v) / (2 * width * width))


def turb(h, w, cells, octaves, seed):
    total = np.zeros((h, w), F)
    amp, norm, c = 1.0, 0.0, cells
    for i in range(octaves):
        total += amp * np.abs(vnoise(h, w, c, seed + 37 * i) * 2 - 1)
        norm += amp
        amp *= 0.5
        c *= 2
    return total / norm


def marble(seed, dark=False, rose=False):
    x, y = grid(H, W)
    wx = (fbm(H, W, 1.6, 4, seed + 1) - 0.5) * 160
    wy = (fbm(H, W, 1.6, 4, seed + 2) - 0.5) * 160
    tb = warp(turb(H, W, 2.2, 5, seed + 3), wx, wy)
    tb2 = warp(turb(H, W, 3.0, 5, seed + 4), wy, wx)
    fade = smooth(0.3, 0.75, fbm(H, W, 1.8, 4, seed + 6))
    ph1 = x * 0.0016 + y * 0.0034 + tb * 3.2
    core = vein(ph1, 0.022) * fade
    halo = blur(vein(ph1, 0.09), 6) * (0.3 + 0.7 * fade)
    ph2 = x * 0.0028 + y * 0.0019 + tb2 * 4.0 + 0.3
    core2 = vein(ph2, 0.012) * smooth(0.45, 0.75, fbm(H, W, 2.2, 4, seed + 8))
    ph3 = x * 0.0012 + y * 0.0041 + tb * 2.6 + 0.61
    goldv = vein(ph3, 0.010) * smooth(0.55, 0.8, fbm(H, W, 1.7, 4, seed + 9))
    cloud = blur(fbm(H, W, 2.5, 6, seed + 10), 3)
    if not dark:
        if rose:
            img = ramp(0.5 + 0.5 * cloud, [(0, hexc('E3CCC4')), (0.5, hexc('F1E3DE')), (1, hexc('FBF4F1'))])
            img = comp(img, np.array(hexc('D7B9AF'), F) / 255, np.clip(halo * 0.5, 0, 1))
            img = comp(img, np.array(hexc('A57E74'), F) / 255, np.clip(blur(core, 0.8) * 0.7, 0, 1))
            img = comp(img, np.array(hexc('BFA19A'), F) / 255, np.clip(blur(core2, 0.6) * 0.5, 0, 1))
            img = comp(img, np.array(hexc('C98C76'), F) / 255, np.clip(blur(goldv, 0.6) * 0.9, 0, 1))
        else:
            img = ramp(0.5 + 0.5 * cloud, [(0, hexc('D6D3CE')), (0.5, hexc('EBE9E5')), (1, hexc('FAF9F6'))])
            img = comp(img, np.array(hexc('C3C4C7'), F) / 255, np.clip(halo * 0.55, 0, 1))
            img = comp(img, np.array(hexc('8C8F96'), F) / 255, np.clip(blur(core, 0.8) * 0.8, 0, 1))
            img = comp(img, np.array(hexc('A7AAB0'), F) / 255, np.clip(blur(core2, 0.6) * 0.55, 0, 1))
            img = comp(img, np.array(hexc('C9A35B'), F) / 255, np.clip(blur(goldv, 0.6) * 0.8, 0, 1))
    else:
        img = ramp(0.5 + 0.5 * cloud, [(0, hexc('060607')), (0.6, hexc('101113')), (1, hexc('1E1F23'))])
        img = comp(img, np.array(hexc('34353B'), F) / 255, np.clip(halo * 0.6, 0, 1))
        img = comp(img, np.array(hexc('D8D5CE'), F) / 255, np.clip(blur(core, 0.8) * 0.7, 0, 1))
        img = comp(img, np.array(hexc('7E8087'), F) / 255, np.clip(blur(core2, 0.6) * 0.5, 0, 1))
        img = comp(img, np.array(hexc('E2B65E'), F) / 255, np.clip(blur(goldv, 0.6) * 1.0, 0, 1))
    d = ((x - W * 0.2) * 0.55 + (y - H * 0.1) * -0.84)
    gloss = np.exp(-(d / 280) ** 2) * 0.06
    img = img + gloss[..., None] * (0.6 if dark else 1)
    img = img + grain(H, W, 0.014, seed + 11)[..., None]
    return np.clip(img, 0, 1)


def classic_frame_mask(inset=46):
    def fn(d, s):
        rounded_rect_ring(d, s, (inset, inset, W - inset, H - inset), 26, 7)
        rounded_rect_ring(d, s, (inset + 20, inset + 20, W - inset - 20, H - inset - 20), 18, 2.2)
        for cx, cy in [(inset + 20, inset + 20), (W - inset - 20, inset + 20), (inset + 20, H - inset - 20), (W - inset - 20, H - inset - 20)]:
            pts = star8(cx * s, cy * s, 17 * s, np.pi / 8)
            d.polygon(pts, fill=255)
        # top medallion: khatam outline + ring + dot
        cx, cy = W / 2, 205
        pts = star8(cx * s, cy * s, 54 * s, np.pi / 8)
        d.line(pts + [pts[0]], fill=255, width=int(5 * s), joint='curve')
        d.ellipse([(cx - 23) * s, (cy - 23) * s, (cx + 23) * s, (cy + 23) * s], outline=255, width=int(4 * s))
        d.ellipse([(cx - 7) * s, (cy - 7) * s, (cx + 7) * s, (cy + 7) * s], fill=255)
        # divider lines with diamonds
        for yy in (1215,):
            d.line([(W / 2 - 150) * s, yy * s, (W / 2 - 22) * s, yy * s], fill=255, width=int(2.4 * s))
            d.line([(W / 2 + 22) * s, yy * s, (W / 2 + 150) * s, yy * s], fill=255, width=int(2.4 * s))
            d.polygon([((W / 2) * s, (yy - 12) * s), ((W / 2 + 12) * s, yy * s), ((W / 2) * s, (yy + 12) * s), ((W / 2 - 12) * s, yy * s)], fill=255)
    return draw_mask(H, W, fn)


def add_gold(img, mask, width=4, seed=5, sh=(2, 5, 5, 0.38)):
    rgb, a = gold_render(mask, width=width, seed=seed)
    img = shadow(img, a, dx=sh[0], dy=sh[1], s=sh[2], k=sh[3])
    return comp(img, rgb, a)


def d_marble():
    img = marble(31)
    img = add_gold(img, classic_frame_mask())
    return vignette(img, 0.18)


def d_marble_black():
    img = marble(77, dark=True)
    # gold leaf flakes (confetti)
    r = rng(5)
    def fn(d, s):
        for _ in range(85):
            cx, cy = r.random() * W, r.random() * H
            if 160 < cx < W - 160 and 380 < cy < 1220 and r.random() < 0.85:
                continue
            rad = 4 + r.random() ** 2 * 14
            n = r.integers(4, 7)
            ang = r.random() * 6.28
            pts = []
            for k in range(n):
                a = ang + k * 6.28 / n + r.random() * 0.6
                rr = rad * (0.6 + 0.6 * r.random())
                pts.append(((cx + rr * np.cos(a)) * s, (cy + rr * np.sin(a)) * s))
            d.polygon(pts, fill=255)
    flakes = draw_mask(H, W, fn)
    rgb, a = gold_render(flakes, width=1.5, seed=9, rough=1.0)
    img = shadow(img, a, 1, 3, 3, 0.6)
    img = comp(img, rgb, a)
    img = add_gold(img, classic_frame_mask(), sh=(2, 5, 6, 0.7))
    return vignette(img, 0.25)


def velvet(seed, base, sheen):
    x, y = grid(H, W)
    wx = (fbm(H, W, 2, 4, seed + 5) - 0.5) * 120
    wy = (fbm(H, W, 2, 4, seed + 6) - 0.5) * 120
    patches = warp(fbm(H, W, 3.2, 5, seed), wx, wy)
    patches = blur(patches, 4)
    pile = fbm(H, W, 9, 3, seed + 1)
    k = 41
    kern = np.zeros((k, k), F)
    cv2.line(kern, (0, k - 1), (k - 1, 0), 1.0, 1)
    kern /= kern.sum()
    streak = cv2.filter2D(fbm(H, W, 30, 2, seed + 2), -1, kern)
    lum = 0.30 + 0.55 * smooth(0.25, 0.85, patches) + 0.10 * (pile - 0.5) + 0.12 * (norm01(streak) - 0.5)
    b = np.array(hexc(base), F) / 255
    sh = np.array(hexc(sheen), F) / 255
    hl = np.power(smooth(0.55, 0.95, patches), 2.0)
    img = b * lum[..., None] + sh * (hl * 0.35)[..., None]
    img = img + grain(H, W, 0.025, seed + 4)[..., None] * b
    return np.clip(img, 0, 1)


def arch_mask(x0, y0, x1, y1):
    r = (x1 - x0) / 2
    def fn(d, s):
        d.rectangle([x0 * s, (y0 + r) * s, x1 * s, y1 * s], fill=255)
        d.ellipse([x0 * s, y0 * s, x1 * s, (y0 + 2 * r) * s], fill=255)
    return draw_mask(H, W, fn)


def satin(seed, light_hex, mid_hex, dark_hex, scale=1.0):
    x, y = grid(H, W)
    wx = (fbm(H, W, 1.6, 4, seed) - 0.5) * 380 * scale
    u = (x * 0.55 + y * 0.83)
    phase = (u + wx) / (95 * scale)
    hgt = np.sin(phase) * 0.6 + np.sin(phase * 0.47 + 1.3) * 0.9 + fbm(H, W, 3, 3, seed + 1) * 1.2
    n = normals(blur(hgt.astype(F), 2), 26)
    dif = lambert(n, (-0.5, -0.55, 0.65))
    s = spec(n, (-0.5, -0.55, 0.65), 18)
    t = 0.15 + 0.7 * dif + 0.35 * s
    img = ramp(t, [(0, hexc(dark_hex)), (0.55, hexc(mid_hex)), (1, hexc(light_hex))])
    return np.clip(img + grain(H, W, 0.01, seed + 2)[..., None], 0, 1)


def pearls_on(img, pts, rad, seed=1):
    """Render glossy pearls centred on pts (list of (x,y))."""
    h, w = img.shape[:2]
    occ = np.zeros((h, w), F)
    for (cx, cy) in pts:
        cv2.circle(occ, (int(cx), int(cy + rad * 0.55)), int(rad * 0.95), 1.0, -1, lineType=cv2.LINE_AA)
    img = comp(img, np.zeros(3, F), np.clip(blur(occ, rad * 0.45) * 0.45, 0, 1))
    r = rng(seed)
    for (cx, cy) in pts:
        rr = rad * (0.92 + 0.12 * r.random())
        x0, x1 = max(0, int(cx - rr - 2)), min(w, int(cx + rr + 3))
        y0, y1 = max(0, int(cy - rr - 2)), min(h, int(cy + rr + 3))
        if x1 <= x0 or y1 <= y0:
            continue
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(F)
        dx, dy = (xx - cx) / rr, (yy - cy) / rr
        d2 = dx * dx + dy * dy
        inside = np.clip((1 - d2) * rr, 0, 1)
        nz = np.sqrt(np.clip(1 - d2, 0, 1))
        nn = np.dstack([dx, dy, nz])
        dif = np.clip((nn * unit((-0.45, -0.6, 0.66))).sum(2), 0, 1)
        sp = np.power(np.clip((nn * unit((-0.2, -0.35, 1.0))).sum(2), 0, 1), 60)
        rim = np.power(1 - nz, 2.2)
        base = np.array(hexc('F3ECE2'), F) / 255
        irid = np.array(hexc('E7D2E4'), F) / 255
        col = base * (0.42 + 0.62 * dif)[..., None] + irid * (rim * 0.35)[..., None] + sp[..., None] * 0.95
        sub = img[y0:y1, x0:x1]
        a = inside[..., None]
        img[y0:y1, x0:x1] = sub * (1 - a) + np.clip(col, 0, 1) * a
    return img


def catenary_pts(p0, p1, sag, step):
    (x0, y0), (x1, y1) = p0, p1
    L = np.hypot(x1 - x0, y1 - y0)
    n = max(2, int(L * 1.15 / step))
    pts = []
    for i in range(n + 1):
        t = i / n
        x = x0 + (x1 - x0) * t
        y = y0 + (y1 - y0) * t + sag * 4 * t * (1 - t)
        pts.append((x, y))
    out = [pts[0]]
    acc = 0
    for a, b in zip(pts, pts[1:]):
        acc += np.hypot(b[0] - a[0], b[1] - a[1])
        if acc >= step:
            out.append(b)
            acc = 0
    return out


def d_velvet(base='5E0B22', sheen='E37A97', seed=12):
    img = velvet(seed, base, sheen)
    x0, y0, x1, y1 = 150, 300, 750, 1330
    outer = arch_mask(x0 - 40, y0 - 40, x1 + 40, y1 + 40)
    inner = arch_mask(x0, y0, x1, y1)
    torus = np.clip(arch_mask(x0 - 30, y0 - 30, x1 + 30, y1 + 30) - arch_mask(x0 - 8, y0 - 8, x1 + 8, y1 + 8), 0, 1)
    fillet = np.clip(arch_mask(x0 - 3, y0 - 3, x1 + 3, y1 + 3) - inner, 0, 1)
    band = np.clip(torus + fillet, 0, 1)
    # panel: ivory satin
    pan = satin(4, 'FFF9F0', 'EDE0CC', 'B8A285', 0.8)
    img = comp(img, pan, inner)
    # inner shadow inside the panel
    ish = blur(1 - inner, 14) * inner
    img = comp(img, np.zeros(3, F), np.clip(ish * 0.55, 0, 1))
    # frame: band + bead moulding + crest shell
    def beads(d, s):
        r = (x1 - x0) / 2 + 17
        cx, cy = (x0 + x1) / 2, y0 + (x1 - x0) / 2
        for k in range(0, 46):
            a = np.pi + k * np.pi / 45
            px, py = cx + r * np.cos(a), cy + r * np.sin(a)
            d.ellipse([(px - 5.5) * s, (py - 5.5) * s, (px + 5.5) * s, (py + 5.5) * s], fill=255)
        for yy in np.arange(cy + 18, y1 + 10, 19):
            for px in (x0 - 17, x1 + 17):
                d.ellipse([(px - 5.5) * s, (yy - 5.5) * s, (px + 5.5) * s, (yy + 5.5) * s], fill=255)
        # crest: scallop shell
        sx, sy = (x0 + x1) / 2, y0 - 40
        for k in range(-4, 5):
            a = -np.pi / 2 + k * 0.29
            ex, ey = sx + 92 * np.cos(a), sy + 92 * np.sin(a)
            d.line([sx * s, (sy + 6) * s, ex * s, ey * s], fill=255, width=int(15 * s))
            d.ellipse([(ex - 13) * s, (ey - 13) * s, (ex + 13) * s, (ey + 13) * s], fill=255)
        d.ellipse([(sx - 22) * s, (sy - 10) * s, (sx + 22) * s, (sy + 30) * s], fill=255)
        # side scroll volutes
        for side in (-1, 1):
            vx = (x0 + x1) / 2 + side * ((x1 - x0) / 2 + 17)
            vy = y0 + (x1 - x0) / 2 + 40
            pts = []
            for k in range(70):
                th = k * 0.16
                rr = 34 * np.exp(-0.16 * th)
                pts.append(((vx + side * 30 + side * rr * np.cos(th)) * s, (vy + rr * np.sin(th)) * s))
            d.line(pts, fill=255, width=int(8 * s), joint='curve')
        # base plinth
        d.rounded_rectangle([(x0 - 60) * s, (y1 + 26) * s, (x1 + 60) * s, (y1 + 52) * s], radius=10 * s, fill=255)
    orn = draw_mask(H, W, beads)
    frame = np.clip(band + orn, 0, 1)
    rgb, a = gold_render(frame, width=11, seed=3)
    img = shadow(img, a, 4, 10, 12, 0.6)
    img = comp(img, rgb, a)
    # pearl swags hanging from the crest
    cx = (x0 + x1) / 2
    left = catenary_pts((cx - 60, y0 - 8), (x0 - 50, y0 + 330), 70, 25)
    right = [(2 * cx - px, py) for (px, py) in catenary_pts((cx - 60, y0 - 8), (x0 - 50, y0 + 330), 70, 25)]
    img = pearls_on(img, left + right, 11.5, 3)
    return vignette(img, 0.3)


def d_velvet_emerald():
    return d_velvet('0A4632', '58C9A0', 21)


def d_velvet_navy():
    return d_velvet('0C1747', '7088E6', 33)


def d_marble_rose():
    img = marble(53, rose=True)
    img = add_gold(img, classic_frame_mask())
    return vignette(img, 0.16)


def d_cairo_night():
    x, y = grid(H, W)
    sky = ramp(y / H, [(0, hexc('03040C')), (0.35, hexc('0A1030')), (0.7, hexc('1B1C49')), (0.86, hexc('4A2C5E')), (1, hexc('8A4B5A'))])
    # milky way band
    ang = np.deg2rad(-58)
    d = (x - W * 0.62) * np.cos(ang) + (y - H * 0.3) * np.sin(ang)
    band = np.exp(-(d / 170) ** 2)
    tex = fbm(H, W, 6, 6, 21) ** 2
    dust = smooth(0.48, 0.7, fbm(H, W, 7, 5, 22))
    mw = band * (0.35 + 1.2 * tex) * (1 - 0.75 * dust * band)
    sky = sky + mw[..., None] * (np.array(hexc('7B86C9'), F) / 255 * 0.45)
    sky = sky + (band * smooth(0.5, 0.8, tex))[..., None] * np.array(hexc('E7B3C6'), F) / 255 * 0.12
    # stars
    r = rng(8)
    st = np.zeros((H, W), F)
    n = 4200
    sx = r.integers(0, W, n)
    sy = (r.random(n) ** 1.25 * H * 0.86).astype(int)
    br = r.random(n) ** 7 * 2.2 + 0.08
    br = br * (1 + 1.6 * band[sy, sx])
    np.add.at(st, (sy, sx), br)
    stars = blur(st, 0.7) * 2.2 + blur(st, 2.6) * 0.9
    tint = np.dstack([np.ones_like(stars), np.ones_like(stars) * 0.97, np.ones_like(stars) * 1.05])
    sky = sky + stars[..., None] * tint * 0.9
    # crescent moon
    mx, my, mr = 670, 260, 58
    yy, xx = np.mgrid[0:H, 0:W].astype(F)
    dx, dy = (xx - mx) / mr, (yy - my) / mr
    d2 = dx * dx + dy * dy
    disc = np.clip((1 - d2) * mr * 0.8, 0, 1)
    nz = np.sqrt(np.clip(1 - d2, 0, 1))
    lit = np.clip(dx * 0.93 + dy * -0.18 + nz * -0.32, 0, 1)
    crater = fbm(H, W, 40, 4, 30)
    moon = (np.power(lit, 0.7) * (0.82 + 0.25 * crater))[..., None] * np.array(hexc('FFF4D8'), F) / 255
    earth = (0.05 + 0.05 * crater)[..., None] * np.array(hexc('8E9AC8'), F) / 255
    m = moon + earth
    glow = blur(np.power(lit, 0.7) * disc, 24) * 0.7 + blur(np.power(lit, 0.7) * disc, 70) * 0.35
    sky = comp(sky, np.clip(m, 0, 1), disc)
    sky = sky + glow[..., None] * np.array(hexc('FFE7B5'), F) / 255
    # horizon city glow
    hz = np.exp(-((y - 1420) / 190) ** 2)
    sky = sky + hz[..., None] * np.array(hexc('E58A5A'), F) / 255 * 0.28
    # skyline (far + near)
    far = skyline_mask(1395, 5, scale=0.75)
    near = skyline_mask(1470, 9, scale=1.0)
    sky = comp(sky, np.array(hexc('241F43'), F) / 255, far)
    sky = comp(sky, np.array(hexc('0A0A16'), F) / 255, near)
    lights = window_lights(near, 11)
    sky = sky + lights[..., None] * np.array(hexc('FFC774'), F) / 255
    sky = sky + blur(lights, 6)[..., None] * np.array(hexc('FF9F4A'), F) / 255 * 0.6
    sky = sky + grain(H, W, 0.02, 3)[..., None]
    return np.clip(vignette(sky, 0.22), 0, 1)


def skyline_mask(base, seed, scale=1.0):
    r = rng(seed)
    def fn(d, s):
        d.rectangle([0, base * s, W * s, H * s], fill=255)
        xpos = -20
        while xpos < W + 40:
            kind = r.random()
            if kind < 0.42:  # building
                bw = 40 + r.random() * 70
                bh = (30 + r.random() * 70) * scale
                d.rectangle([xpos * s, (base - bh) * s, (xpos + bw) * s, base * s], fill=255)
                xpos += bw
            elif kind < 0.72:  # dome on drum
                dw = (70 + r.random() * 70) * scale
                dh = 25 * scale
                d.rectangle([xpos * s, (base - dh - 30 * scale) * s, (xpos + dw) * s, base * s], fill=255)
                d.ellipse([(xpos + dw * 0.12) * s, (base - dh - 30 * scale - dw * 0.42) * s, (xpos + dw * 0.88) * s, (base - dh - 30 * scale + dw * 0.3) * s], fill=255)
                cx = xpos + dw / 2
                top = base - dh - 30 * scale - dw * 0.42
                d.line([cx * s, top * s, cx * s, (top - 18 * scale) * s], fill=255, width=int(3 * s))
                d.ellipse([(cx - 4) * s, (top - 26 * scale) * s, (cx + 4) * s, (top - 18 * scale) * s], fill=255)
                xpos += dw
            else:  # minaret
                mh = (190 + r.random() * 150) * scale
                mw = 18 * scale
                cx = xpos + 30
                d.rectangle([(cx - mw / 2) * s, (base - mh) * s, (cx + mw / 2) * s, base * s], fill=255)
                for frac in (0.45, 0.72):
                    by = base - mh * frac
                    d.rectangle([(cx - mw * 0.95) * s, (by - 5) * s, (cx + mw * 0.95) * s, (by + 3) * s], fill=255)
                ty = base - mh
                d.ellipse([(cx - mw * 0.75) * s, (ty - mw * 1.6) * s, (cx + mw * 0.75) * s, (ty + mw * 0.2) * s], fill=255)
                d.polygon([((cx - 3) * s, (ty - mw * 1.4) * s), ((cx + 3) * s, (ty - mw * 1.4) * s), (cx * s, (ty - mw * 2.8) * s)], fill=255)
                xpos += 60
            xpos += r.random() * 25
    return draw_mask(H, W, fn)


def window_lights(mask, seed):
    r = rng(seed)
    out = np.zeros((H, W), F)
    for _ in range(170):
        x, y = int(r.random() * W), int(1430 + r.random() * 160)
        if mask[min(H - 1, y), min(W - 1, x)] > 0.9 and mask[max(0, y - 14), min(W - 1, x)] > 0.9:
            w, h = (2, 3) if r.random() < 0.6 else (3, 4)
            out[y:y + h, x:x + w] = 0.55 + 0.45 * r.random()
    return out


def foil_tile(n=512, palette=GOLD, seed=4):
    hgt = tile_fbm(n, 3, 5, seed) * 0.8 + tile_fbm(n, 12, 3, seed + 1) * 0.25
    n_ = normals(blur(hgt, 1.5), 5)
    dif = lambert(n_, (-0.4, -0.6, 0.7))
    env = 0.5 + 0.5 * np.sin(n_[..., 0] * 5 + n_[..., 1] * 3)
    t = 0.40 + 0.38 * dif + 0.22 * env
    col = ramp(t, palette)
    col = np.clip(col + spec(n_, (-0.4, -0.6, 0.7), 40)[..., None] * 0.45, 0, 1)
    return col
