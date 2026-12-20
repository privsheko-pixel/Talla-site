"""Invitation backgrounds, part W: Alexandria in winter seen through a rain-beaded window at night, the corniche
lights curving round the bay to the floodlit Qaitbay citadel (Egyptian; engagement, gathering), a bunch of ripening
rutab dates backlit by the sun over the dunes of Liwa (Emirati; graduation, newborn), and the Mawlid sugar bride
with her pleated paper fan (Egyptian; henna, birthday)."""
import numpy as np
import cv2
from PIL import Image, ImageDraw
from kit import *  # noqa: F401,F403
from kit import H, W, C, F, fbm, blur, comp, grid, rng, hexc, ramp, norm01
from lib import bevel, normals
from designs_g import sstep
from designs_l import blur_xy


def w_tone(x, k=1.25):
    """Soft film shoulder for a scene with lights brighter than white."""
    return 1.0 - np.exp(-np.maximum(x, 0) * k)


def w_disc(r):
    """Antialiased bokeh disc with a slightly brighter rim, normalised."""
    n = int(np.ceil(r)) + 1
    y, x = np.mgrid[-n:n + 1, -n:n + 1].astype(F)
    d = np.hypot(x, y)
    m = np.clip(r + 0.5 - d, 0, 1) * (0.86 + 0.14 * np.clip(d / max(r, 1e-3), 0, 1) ** 4)
    return (m / m.sum()).astype(F)


def w_bokeh(img, r):
    return cv2.filter2D(img.astype(F), -1, w_disc(r), borderType=cv2.BORDER_REFLECT)


def w_stretch_noise(cells_x, cells_y, octaves, seed):
    """fbm with different feature sizes across and down (cells counted on each axis)."""
    big = max(cells_x, cells_y)
    hh = int(round(H * cells_y / big)) if cells_y < big else H
    ww = int(round(W * cells_x / big)) if cells_x < big else W
    n = fbm(max(8, hh), max(8, ww), big, octaves, seed)
    return cv2.resize(n, (W, H), interpolation=cv2.INTER_CUBIC)


# ------------------------------------------------------------------ Egyptian: Alexandria in winter through a wet window
AX_HZ = 1075.0                                  # the horizon (px)
AX_ARC_X = np.array([228, 300, 400, 520, 650, 780, 900, 980], F)       # the corniche wall curving round the bay
AX_ARC_Y = np.array([1082, 1090, 1107, 1134, 1174, 1225, 1285, 1327], F)
AX_ROOF_X = np.array([300, 380, 470, 560, 660, 760, 860, 960], F)      # the city's roofline behind the corniche
AX_ROOF_Y = np.array([1073, 1070, 1066, 1061, 1053, 1043, 1031, 1020], F)


def ax_arc(x):
    return np.interp(x, AX_ARC_X, AX_ARC_Y)


def ax_near(x):
    """0 at the citadel end of the corniche, 1 where it leaves the card on the right."""
    return np.clip((x - 228.0) / 700.0, 0, 1)


def ax_citadel(ss=3):
    """Mask of the Qaitbay citadel: an outer wall with round bastions, the square keep with its corner turrets,
    and the little minaret on top. Base on the horizon at x 105..335."""
    def fn(d, s):
        base = 1082
        # the low breakwater and rocks the fort stands on
        d.polygon([(60 * s, (base + 5) * s), (350 * s, (base + 5) * s), (338 * s, (base - 3) * s), (92 * s, (base - 3) * s)], fill=255)
        # outer curtain wall with crenels
        d.rectangle([108 * s, (base - 24) * s, 334 * s, base * s], fill=255)
        for x in np.arange(110, 334, 7):
            d.rectangle([x * s, (base - 28) * s, (x + 4) * s, (base - 24) * s], fill=255)
        # round bastions
        for bx, br, bh in ((110, 11, 32), (178, 9, 30), (262, 9, 30), (332, 11, 33)):
            d.rectangle([(bx - br) * s, (base - bh) * s, (bx + br) * s, base * s], fill=255)
            d.ellipse([(bx - br) * s, (base - bh - 4) * s, (bx + br) * s, (base - bh + 4) * s], fill=255)
        # the keep, a little tapered, with corner turrets and crenels
        k0, k1, kt = 186, 268, base - 88
        d.polygon([(k0 * s, (base - 20) * s), (k1 * s, (base - 20) * s), ((k1 - 3) * s, kt * s), ((k0 + 3) * s, kt * s)], fill=255)
        for x in np.arange(k0 + 4, k1 - 4, 6):
            d.rectangle([x * s, (kt - 4) * s, (x + 3) * s, kt * s], fill=255)
        for tx in (k0 + 4, k1 - 4):
            d.rectangle([(tx - 7) * s, (kt - 8) * s, (tx + 7) * s, (base - 20) * s], fill=255)
            d.pieslice([(tx - 7) * s, (kt - 16) * s, (tx + 7) * s, (kt - 1) * s], 180, 360, fill=255)
        # the minaret on the keep
        mx = (k0 + k1) / 2
        d.rectangle([(mx - 5) * s, (kt - 30) * s, (mx + 5) * s, kt * s], fill=255)
        d.rectangle([(mx - 7) * s, (kt - 22) * s, (mx + 7) * s, (kt - 19) * s], fill=255)
        d.rectangle([(mx - 3.5) * s, (kt - 42) * s, (mx + 3.5) * s, (kt - 30) * s], fill=255)
        d.pieslice([(mx - 4) * s, (kt - 49) * s, (mx + 4) * s, (kt - 38) * s], 180, 360, fill=255)
    return M(fn, ss)


def ax_citadel_windows(ss=3):
    def fn(d, s):
        base = 1082
        kt = base - 88
        for row, yy in enumerate((kt + 14, kt + 34, kt + 52)):
            for x in np.arange(196, 262, 12 if row else 16):
                d.rectangle([x * s, yy * s, (x + 3) * s, (yy + 7) * s], fill=255)
                d.ellipse([x * s, (yy - 2) * s, (x + 3) * s, (yy + 2) * s], fill=255)
        for x in np.arange(124, 330, 22):
            if 180 < x < 272:
                continue
            d.rectangle([x * s, (base - 16) * s, (x + 3) * s, (base - 9) * s], fill=255)
    return M(fn, ss)


def ax_scale_mask(m, k=0.8, cx=220.0, cy=1082.0):
    A = np.array([[k, 0, cx * (1 - k)], [0, k, cy * (1 - k)]], np.float32)
    return cv2.warpAffine(m.astype(F), A, (W, H), flags=cv2.INTER_LINEAR)


def ax_scene(seed=11):
    """The view outside, sharp and in scene-linear light (lamps well above 1). Returns rgb, near-ness map."""
    r = rng(seed)
    X, Y = grid(H, W)
    hz = AX_HZ
    # --- the sky: a low winter overcast lit orange by the city from below
    t = np.clip(Y / hz, 0, 1)
    sky = ramp(t, [(0.0, (9, 12, 34)), (0.40, (16, 21, 54)), (0.70, (32, 32, 72)), (0.90, (66, 48, 82)), (1.0, (112, 70, 76))])
    cl = w_stretch_noise(4, 1.8, 6, seed + 1)
    cl2 = w_stretch_noise(12, 4, 4, seed + 2)
    dens = sstep(0.36, 0.80, cl * 0.72 + cl2 * 0.28)
    under = np.exp(-((hz - Y) / 380.0) ** 2)                      # glow on the cloud bellies near the city
    cityx = sstep(160, 640, X) * 0.8 + 0.2
    sky = sky * (1 - 0.42 * dens[..., None] * (1 - under[..., None]))
    rim = np.clip(blur(dens, 3) - blur(np.roll(dens, -10, 0), 3), 0, 1)   # cloud undersides catch the light
    sky = sky + ((dens * 0.6 + rim * 1.6) * under * cityx)[..., None] * np.array([0.22, 0.11, 0.07], F)
    sky = sky + (np.exp(-((hz - Y) / 170.0) ** 2) * cityx)[..., None] * np.array([0.17, 0.09, 0.055], F)
    sky = sky + (np.exp(-((hz - Y) / 70.0) ** 2) * (1 - sstep(260, 520, X)))[..., None] * np.array([0.08, 0.05, 0.04], F)
    img = np.where((Y < hz)[..., None], sky, 0).astype(F)

    # --- the sea: dark, ribbed by the wind, catching the sky's glow near the horizon
    arc = ax_arc(X)
    land_line = np.where(X < 228, hz + 7, arc)
    sea = (Y >= hz) & (Y >= land_line)
    depth_t = np.clip((Y - hz) / (H - hz), 0, 1)
    rib = w_stretch_noise(26, 140, 3, seed + 3)
    rib2 = w_stretch_noise(60, 300, 2, seed + 4)
    rip = w_stretch_noise(16, 300, 2, seed + 7)
    sea_col = ramp(depth_t, [(0.0, (70, 54, 70)), (0.05, (34, 34, 52)), (0.28, (14, 20, 34)), (1.0, (7, 11, 20))])
    sea_col = sea_col * (0.80 + 0.40 * rib[..., None] + 0.14 * rib2[..., None])
    img = np.where(sea[..., None], sea_col, img)

    # --- the city behind the corniche: facades with lit windows, taller towards us
    roof = np.interp(X, AX_ROOF_X, AX_ROOF_Y)
    city = (X >= 296) & (Y >= roof) & (Y < arc - 0.5)
    nr = ax_near(X)
    fac = np.zeros((H, W, 3), F) + np.array([0.030, 0.026, 0.030], F)
    u = (X - 296) / (3.2 + 7.5 * nr)
    v = (Y - roof) / (4.0 + 8.0 * nr)
    ci, ri = np.floor(u).astype(np.int32), np.floor(v).astype(np.int32)
    h1 = np.sin(ci * 12.9898 + ri * 78.233) * 43758.5453
    h1 = h1 - np.floor(h1)
    h2 = np.sin(ci * 39.3468 + ri * 11.135) * 24634.6345
    h2 = h2 - np.floor(h2)
    inwin = ((u - ci) > 0.22) & ((u - ci) < 0.78) & ((v - ri) > 0.25) & ((v - ri) < 0.72)
    lit = (h1 > 0.42) & inwin
    warm = np.array([1.35, 0.86, 0.46], F)
    cool = np.array([0.80, 0.92, 1.12], F)
    wcol = np.where((h2 > 0.78)[..., None], cool, warm) * (0.45 + 0.9 * h2)[..., None]
    fac = np.where(lit[..., None], wcol, fac)
    gap = (np.sin(u * 0.55 + 1.3) > 0.93)
    fac = np.where(gap[..., None], fac * 0.25, fac)
    img = np.where(city[..., None], fac, img)

    # --- the corniche: road, stone wall and the foam where the waves hit it
    wall_w = 1.2 + 5.0 * nr
    road_w = 2.5 + 22.0 * nr
    on_road = (X >= 228) & (Y < arc) & (Y >= arc - road_w)
    img = np.where(on_road[..., None], np.array([0.05, 0.045, 0.05], F) + 0.06 * rib[..., None], img)
    on_wall = (X >= 228) & (np.abs(Y - arc) < wall_w * 0.5 + 0.5)
    img = np.where(on_wall[..., None], np.array([0.30, 0.26, 0.22], F) * (0.7 + 0.6 * nr[..., None]), img)
    foam_n = w_stretch_noise(30, 6, 4, seed + 5)
    fd = (Y - arc - wall_w * 0.5) / (2.0 + 26.0 * nr)
    foam = np.exp(-np.maximum(fd, 0) * 1.4) * (fd >= 0) * sstep(0.45, 0.8, foam_n) * (X >= 228)
    img = img + (foam * (0.55 + 0.7 * nr))[..., None] * np.array([0.62, 0.66, 0.74], F)

    # --- light sources: the citadel floodlit, street lamps along the wall, cars on the road, a far ship
    lights = np.zeros((H, W, 3), F)
    cm = np.clip(ax_scale_mask(ax_citadel()), 0, 1)
    cwin = np.clip(ax_scale_mask(ax_citadel_windows()), 0, 1)
    flood = 0.62 + 0.85 * np.clip((Y - 995) / 90.0, 0, 1)
    ccol = np.array([1.40, 0.86, 0.42], F) * flood[..., None]
    ccol = ccol * (0.84 + 0.30 * fbm(H, W, 140, 2, seed + 6))[..., None]
    img = comp(img, ccol, cm)
    img = comp(img, np.array([0.09, 0.045, 0.03], F) + 0 * img, cwin * cm)
    refl_src = comp(np.zeros((H, W, 3), F), ccol, cm)
    refl_src = refl_src + np.where((city & (Y > arc - 40 - 60 * nr))[..., None], fac * 0.35, 0)
    n_l = 26
    for k in range(n_l):
        tt = (k + 0.5) / n_l
        x = 236 + 700 * tt ** 1.55
        if x > 905:
            continue
        nk = ax_near(np.array(x))
        yb = float(ax_arc(np.array(x)))
        hp = 7 + 70 * nk
        yl = yb - hp
        rr = 0.9 + 3.6 * nk
        inten = 7.0 + 9.0 * nk
        d2 = (X - x) ** 2 + (Y - yl) ** 2
        core = np.exp(-d2 / (2 * rr * rr))
        lights += core[..., None] * np.array([1.0, 0.62, 0.28], F) * inten
        halo = np.exp(-d2 / (2 * (rr * 5) ** 2))
        lights += halo[..., None] * np.array([1.0, 0.6, 0.3], F) * 0.35
        pole = (np.abs(X - x) < 0.4 + 0.8 * nk) & (Y > yl) & (Y < yb)
        img = np.where(pole[..., None], img * 0.4 + 0.02, img)
        pool = np.exp(-((X - x) / (6 + 30 * nk)) ** 2 - ((Y - yb + road_w * 0.4) / (2 + 8 * nk)) ** 2)
        lights += pool[..., None] * np.array([0.9, 0.55, 0.28], F) * 0.9
        refl_src += (core + halo * 0.08)[..., None] * np.array([1.0, 0.62, 0.28], F) * inten * 0.5
    for k in range(70):
        tt = r.random()
        x = 236 + 690 * tt ** 1.3
        nk = float(ax_near(np.array(x)))
        yb = float(ax_arc(np.array(x)))
        lane = r.random()
        yc = yb - (0.25 + 0.6 * lane) * (2.5 + 22 * nk)
        rr = 0.5 + 1.6 * nk
        sep = 1.2 + 6 * nk
        col = np.array([1.0, 0.12, 0.06], F) * (3.0 + 4 * nk) if lane < 0.5 else np.array([1.0, 0.95, 0.85], F) * (2.6 + 4 * nk)
        for sx in (-sep / 2, sep / 2):
            d2 = (X - x - sx) ** 2 + (Y - yc) ** 2
            lights += np.exp(-d2 / (2 * rr * rr))[..., None] * col
    for x, y, c in ((58, hz - 2, (1.0, 0.85, 0.6)), (66, hz - 3, (1.0, 0.85, 0.6)), (40, hz - 1, (0.6, 1.0, 0.6))):
        lights += np.exp(-((X - x) ** 2 + (Y - y) ** 2) / 1.2)[..., None] * np.array(c, F) * 3.5
    # reflections: lights smeared down the water in broken dashes by the ripples
    src = blur_xy(refl_src, 2.0, 0.8)
    acc = np.zeros_like(src)
    for k in range(1, 60):
        acc += np.roll(src, k * 3, axis=0) * np.exp(-k / 14.0)
    jx = (w_stretch_noise(10, 220, 2, seed + 8) - 0.5) * 22
    acc = cv2.remap(acc, (X + jx).astype(F), Y.astype(F), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    brk = (sstep(0.47, 0.60, rip) * 0.85 + 0.15 * sstep(0.3, 0.8, rib))[..., None]
    img = img + np.where(sea[..., None], acc * brk * 0.30, 0)
    img = img + lights
    near = np.clip((Y - AX_HZ) / 460.0, 0, 1) * (0.4 + 0.6 * sstep(200, 800, X))
    return img.astype(F), near.astype(F)


def ax_drops(r, zone):
    """Positions and sizes of the raindrops: big ones low and at the edges, only small ones where the names go."""
    drops = []
    occ = np.zeros((H // 4 + 1, W // 4 + 1), np.int32)

    def free(x, y, rad):
        g = int(rad / 4) + 2
        cx, cy = int(x / 4), int(y / 4)
        y0, y1 = max(0, cy - g), min(occ.shape[0], cy + g + 1)
        x0, x1 = max(0, cx - g), min(occ.shape[1], cx + g + 1)
        return occ[y0:y1, x0:x1].max() == 0

    def mark(x, y, rad):
        g = int(rad / 4) + 1
        cx, cy = int(x / 4), int(y / 4)
        y0, y1 = max(0, cy - g), min(occ.shape[0], cy + g + 1)
        x0, x1 = max(0, cx - g), min(occ.shape[1], cx + g + 1)
        occ[y0:y1, x0:x1] = 1

    z0, z1 = zone

    def in_zone(x, y):
        return z0 - 30 < y < z1 + 30 and 110 < x < 790

    tiers = [(16, 13.0, 23.0), (70, 6.5, 13.0), (300, 3.0, 6.5), (1500, 1.1, 3.0)]
    for n, a, b in tiers:
        tries = 0
        made = 0
        while made < n and tries < n * 40:
            tries += 1
            x = r.uniform(-10, W + 10)
            y = r.uniform(-10, H + 10) if r.random() < 0.6 else r.uniform(H * 0.55, H + 10)
            rad = a + (b - a) * r.random() ** 2
            if b > 13.5 and not (y > 0.5 * H or x < 110 or x > 790):
                continue
            if b > 6.6 and y < 0.14 * H and r.random() < 0.6:
                continue
            if in_zone(x, y):
                if b > 13.5:
                    continue
                if b > 6.6 and r.random() < 0.85:
                    continue
                if b > 3.1 and r.random() < 0.55:
                    continue
            if not free(x, y, rad * 1.15):
                continue
            mark(x, y, rad)
            el = 0.0 if rad < 4 else r.uniform(0.04, 0.22)
            drops.append((x, y, rad, el))
            made += 1
    return drops


def ax_pyramid(img):
    levels = [img]
    for s in (1.4, 2.8, 5.5, 11.0, 20.0):
        levels.append(blur(img, s))
    return levels, (0.0, 1.4, 2.8, 5.5, 11.0, 20.0)


def ax_render_drop(out, alpha_acc, pyr, sig, x, y, rad, el, r, view_r):
    rx, ry = rad, rad * (1 + el)
    x0, x1 = int(np.floor(x - rx - 2)), int(np.ceil(x + rx + 2))
    y0, y1 = int(np.floor(y - ry - 2)), int(np.ceil(y + ry * 1.05 + 2))
    xa, xb, ya, yb = max(0, x0), min(W, x1), max(0, y0), min(H, y1)
    if xa >= xb or ya >= yb:
        return
    yy, xx = np.mgrid[ya:yb, xa:xb].astype(F)
    u = (xx - x) / rx
    v = (yy - y) / ry
    # a little heavier at the bottom: gravity pulls the water down
    v = np.where(v > 0, v * (1 - 0.18 * el), v * (1 + 0.25 * el))
    rr2 = u * u + v * v
    rr = np.sqrt(rr2)
    a = np.clip((1 - rr) * rad + 0.5, 0, 1)
    if a.max() <= 0:
        return
    # what the drop shows: the whole bright view outside, upside down, squeezed into the bead
    anchor = np.array([520.0, 1150.0], F)
    q = anchor + (np.array([x, y], F) - anchor) * 0.3
    scale = view_r * (1 + 0.45 * rr2)
    sx = (q[0] - u * scale).astype(F)
    sy = (q[1] - v * scale * 0.9).astype(F)
    want = view_r / max(rad, 0.8) * 0.33
    li = int(np.argmin([abs(s - want) for s in sig]))
    src = cv2.remap(pyr[li], sx, sy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    src = src * np.array([0.92, 0.98, 1.08], F)
    # dark rim (light from the room and the frame bent away), a bright crescent low inside, and the highlight
    dark = sstep(0.58, 1.0, rr)
    col = src * (1.05 - 0.78 * dark)[..., None]
    lowc = sstep(0.62, 0.92, rr) * (1 - sstep(0.92, 1.0, rr)) * np.clip(v, 0, 1)
    col = col + (lowc * 0.22)[..., None] * np.array([1.0, 0.86, 0.66], F)
    hx, hy = -0.34, -0.44
    hs = 0.010 + 0.025 / max(rad, 1)
    hl = np.exp(-((u - hx) ** 2 + ((v - hy) * 1.3) ** 2) / hs)
    col = col + (hl * (0.75 if rad > 2 else 0.4))[..., None]
    hl2 = np.exp(-((u - 0.38) ** 2 + (v - 0.46) ** 2) / 0.02) * 0.18 * (rad > 5)
    col = col + hl2[..., None] * np.array([1.0, 0.9, 0.75], F)
    patch = out[ya:yb, xa:xb]
    out[ya:yb, xa:xb] = patch * (1 - a[..., None]) + np.clip(col, 0, 1.4) * a[..., None]
    alpha_acc[ya:yb, xa:xb] = np.maximum(alpha_acc[ya:yb, xa:xb], a)


def d_alexrain(seed=11):
    r = rng(seed)
    zone = (int(0.14 * H), int(0.61 * H))
    scene, near = ax_scene(seed)
    X, Y = grid(H, W)
    # what the camera sees through the glass: focused on the drops, so the city is soft and its lights are discs
    b_far = w_tone(w_bokeh(scene, 8.0))
    b_near = w_tone(w_bokeh(scene, 15.0))
    bg = b_far * (1 - near[..., None]) + b_near * near[..., None]
    for (bx, by, br, col, k) in ((826, 1478, 54, (1.0, 0.66, 0.32), 0.42), (690, 1560, 38, (1.0, 0.7, 0.38), 0.34),
                                 (118, 1520, 44, (1.0, 0.22, 0.14), 0.30), (36, 1384, 32, (1.0, 0.68, 0.36), 0.26),
                                 (886, 1290, 30, (0.95, 0.95, 1.0), 0.24), (540, 1590, 30, (1.0, 0.25, 0.16), 0.22),
                                 (300, 1452, 24, (1.0, 0.7, 0.4), 0.16), (760, 1398, 20, (1.0, 0.78, 0.5), 0.16),
                                 (210, 1585, 34, (1.0, 0.62, 0.3), 0.2), (430, 1520, 18, (0.9, 0.92, 1.0), 0.12)):
        d = np.hypot(X - bx, Y - by) / br
        disc = np.clip((1 - d) * br * 0.35, 0, 1) * (0.8 + 0.2 * np.clip(d, 0, 1) ** 6)
        bg = 1 - (1 - bg) * (1 - (disc * k)[..., None] * np.array(col, F))
    lum = bg.mean(2)
    bloom = blur(bg * np.clip((lum - 0.45) * 2.2, 0, 1)[..., None], 22)
    bg = 1 - (1 - bg) * (1 - np.clip(bloom * 0.55, 0, 1))
    sharp = w_tone(blur(scene, 0.7))
    pyr, sig = ax_pyramid(sharp)

    drops = ax_drops(r, zone)
    # trails left by a few big drops that ran down the glass (never through the names)
    trails = np.zeros((H, W), F)
    beads = []
    for (x, y, rad, el) in sorted(drops, key=lambda d: -d[2])[:22]:
        if rad < 9 or not (y > 1150 or ((x < 110 or x > 790) and y > 620)):
            continue
        L = r.uniform(110, 300)
        n = int(L / 3)
        xs = x + np.cumsum(r.normal(0, 0.55, n))
        ys = y - rad * 0.6 - np.arange(n) * 3.0
        wv = rad * (0.72 + 0.22 * np.sin(np.arange(n) * 0.09 + r.random() * 6)) * np.linspace(1, 0.45, n)
        for i in range(0, n, 1):
            cv2.circle(trails, (int(xs[i] * 4), int(ys[i] * 4)), int(wv[i] * 4), 1.0, -1, lineType=cv2.LINE_AA, shift=2)
        for i in range(6, n, 9):
            if r.random() < 0.6:
                beads.append((xs[i] + r.normal(0, wv[i] * 0.2), ys[i], max(1.0, wv[i] * r.uniform(0.35, 0.7)), 0.05))
    trails = np.clip(blur(trails, 0.7), 0, 1)

    # breath of condensation on the glass: heavier low down and in the corners, lifted where water has gathered
    fogn = fbm(H, W, 5, 3, seed + 21)
    edge = np.maximum(sstep(0.55, 1.0, Y / H) * 0.95, sstep(0.30, 0.0, Y / H) * 0.5)
    side = np.maximum(sstep(110, 0, X), sstep(790, W, X)) * 0.45
    fog = np.clip((np.maximum(edge, side) * (0.55 + 0.7 * fogn) + 0.10 * fogn), 0, 0.92)
    clear = np.zeros((H, W), F)
    for (x, y, rad, el) in drops:
        if rad > 2.5:
            cv2.circle(clear, (int(x * 4), int(y * 4)), int(rad * 1.7 * 4), 1.0, -1, lineType=cv2.LINE_AA, shift=2)
    clear = np.maximum(blur(clear, 2.0), trails)
    fog = fog * (1 - 0.92 * clear)
    fogged = blur(bg, 9.0) * 0.82 + np.array([0.075, 0.085, 0.11], F) + blur(bg, 28.0) * 0.35
    img = bg * (1 - fog[..., None]) + fogged * fog[..., None]
    # micro-droplets in the fog
    micro = (fbm(H, W, 420, 1, seed + 22) > 0.76).astype(F) * fog * 0.022
    img = img + micro[..., None]
    # the edges of the wet trails
    tedge = np.clip(blur(trails, 1.2) - blur(trails, 3.0), -1, 1)
    img = img * (1 - 0.15 * np.clip(-tedge, 0, 1)[..., None]) + np.clip(tedge, 0, 1)[..., None] * 0.05

    # the drops, smallest first
    acc = np.zeros((H, W), F)
    allb = sorted(drops + beads, key=lambda d: d[2])
    for (x, y, rad, el) in allb:
        ax_render_drop(img, acc, pyr, sig, x, y, rad, el, r, view_r=260 + 160 * r.random())

    # grade: deep blue shadows, warm lamp light, a soft vignette and film grain
    lum = img.mean(2, keepdims=True)
    img = img + (1 - np.clip(lum * 3, 0, 1)) * np.array([-0.004, 0.004, 0.018], F)
    img = np.clip(img, 0, 1)
    img = img ** 1.04
    v = 1 - 0.28 * np.clip(np.hypot((X - W / 2) / (W * 0.62), (Y - H * 0.46) / (H * 0.62)), 0, 1.4) ** 2.4
    img = img * v[..., None]
    img = img + (rng(seed + 9).random((H, W)).astype(F) - 0.5)[..., None] * 0.016
    return np.clip(img, 0, 1)


# ------------------------------------------------------------------ Emirati: rutab dates backlit over the dunes of Liwa
RT_SUN = (742.0, 300.0)                  # where the low sun sits, behind the bunch
RT_HZ = 905.0                            # the far dunes' foot


def rt_light(v):
    v = np.array(v, F)
    return v / np.linalg.norm(v)


RT_L_SUN = rt_light((0.55, -0.42, -0.72))        # from behind, up and to the right
RT_L_FILL = rt_light((-0.45, -0.55, 0.70))       # the open sky in front
RT_L_BOUNCE = rt_light((0.1, 0.9, 0.4))          # warm light thrown up by the sand
RT_V = np.array([0, 0, 1], F)


def rt_sky_dunes(seed):
    """The background: a warm hazy sky round the sun, and the great dunes of Liwa painted in two tones, the sunlit
    flanks apricot and the slip faces rose, each crest a sharp curve; softened because the lens is on the dates."""
    X, Y = grid(H, W)
    sx, sy = RT_SUN
    d = np.hypot(X - sx, Y - sy)
    t = np.clip(Y / RT_HZ, 0, 1)
    sky = ramp(t, [(0.0, (236, 222, 214)), (0.45, (247, 228, 204)), (0.85, (250, 220, 182)), (1.0, (247, 206, 166))])
    sky = sky + (np.exp(-(d / 260.0) ** 2) * 0.26 + np.exp(-(d / 80.0) ** 2) * 0.5)[..., None] * np.array([1.0, 0.93, 0.78], F)
    sky = sky + (np.exp(-(d / 640.0) ** 2) * 0.10)[..., None] * np.array([1.0, 0.85, 0.6], F)
    img = sky.copy()
    xs = np.arange(W, dtype=F)

    def crest_curve(pts):
        p = np.array(pts, F)
        return np.interp(xs, p[:, 0], p[:, 1])

    def smooth(c, k=41):
        return np.convolve(np.pad(c, k, mode='edge'), np.ones(k) / k, mode='same')[k:-k]

    tex = fbm(H, W, 30, 3, seed + 3)

    def paint(img, crest, spine, lit, shd, haze, depth_px=260.0, glow=0.0, lit2=None, shd2=None):
        """Below `crest`: lit where x > spine(y), shadowed to the left of it; each tone graded with depth."""
        body = Y >= crest[None, :]
        dd = np.clip((Y - crest[None, :]) / depth_px, 0, 1)[..., None]
        sh = sstep(9, -9, X - spine)[..., None]
        l2, s2 = lit2 or lit, shd2 or shd
        litc = np.array(lit, F) / 255 * (1 - dd) + np.array(l2, F) / 255 * dd
        shdc = np.array(shd, F) / 255 * (1 - dd) + np.array(s2, F) / 255 * dd
        col = litc * (1 - sh) + shdc * sh
        # the crest edge catches the sun
        edge = np.exp(-((Y - crest[None, :]) / 3.0) ** 2)[..., None] * (1 - sh)
        col = col + edge * glow * np.array([1.0, 0.92, 0.75], F)
        col = col * (1 + 0.018 * (tex[..., None] - 0.5))
        col = col * (1 - haze) + sky * haze
        return np.where(body[..., None], col, img)

    def spine_of(pts):
        p = np.array(bez3(*pts, 60), F)
        return np.interp(Y, p[:, 1], p[:, 0], left=p[0, 0], right=p[-1, 0])

    # far ridge, hazy
    c0 = smooth(crest_curve([(-50, 872), (120, 850), (260, 866), (420, 842), (600, 858), (760, 836), (950, 856)]))
    img = paint(img, c0, np.full((H, W), -999.0, F), (242, 204, 178), (230, 186, 170), 0.55)
    # the great dune: crest rising from the left to a peak, its slip face falling toward us on the left
    c1 = smooth(crest_curve([(-50, 918), (150, 892), (330, 858), (470, 824), (560, 806), (640, 818), (760, 846), (950, 872)]), 21)
    spine1 = spine_of(((560, 806), (548, 872), (470, 950), (330, 1070)))
    img = paint(img, c1, spine1, (250, 206, 160), (222, 160, 140), 0.18, depth_px=240.0, glow=0.14,
                lit2=(244, 192, 150), shd2=(238, 182, 156))
    # sand blowing off the peak
    plume = np.exp(-((Y - 800 + (560 - X) * 0.12) / 8.0) ** 2) * sstep(560, 380, X) * sstep(260, 420, X)
    img = img + (blur(plume, 6) * 0.10)[..., None] * np.array([1.0, 0.92, 0.8], F)
    # a second ridge crossing in front from the right
    c2 = smooth(crest_curve([(300, 1012), (420, 982), (560, 952), (700, 930), (820, 915), (950, 905)]), 21)
    c2 = np.where(xs < 300, 2000, c2)
    spine2 = spine_of(((708, 929), (690, 968), (640, 1010), (560, 1060)))
    img = paint(img, c2, spine2, (250, 210, 166), (228, 170, 148), 0.10, depth_px=160.0, glow=0.12,
                lit2=(247, 202, 158), shd2=(240, 190, 162))
    # the broad slope in front, all in the sun, where the names go
    c3 = smooth(crest_curve([(-50, 1040), (200, 1052), (420, 1060), (640, 1050), (950, 1030)]), 61)
    k = np.clip((Y - c3[None, :]) / 560.0, 0, 1)
    front = Y >= c3[None, :]
    fcol = ramp(k, [(0.0, (248, 210, 168)), (0.5, (245, 200, 156)), (1.0, (238, 186, 142))])
    img = np.where(front[..., None], fcol, img)
    # a sharp ridge sweeping across the bottom-left corner, the far side in rose shadow
    ridge = 1472 + (X / 540.0) ** 1.8 * 150
    sh = sstep(-2.5, 2.5, Y - ridge) * sstep(700, 560, X)
    shc = np.array([0.88, 0.66, 0.59], F) * (1 + 0.06 * np.clip((Y - ridge) / 120, 0, 1))[..., None]
    img = img * (1 - sh[..., None] * 0.85) + sh[..., None] * 0.85 * shc
    rim = np.exp(-((Y - ridge + 2.5) / 2.2) ** 2) * sstep(700, 560, X)
    img = img + (rim * 0.10)[..., None] * np.array([1.0, 0.92, 0.75], F)
    # very faint wind ripples on the near slope
    rip = np.sin((Y * 1.0 + 26 * np.sin(X / 110.0)) / 5.5)
    img = img * (1 + 0.008 * rip * front * (1 - sh) * k)[..., None]
    img = img + (np.exp(-(d / 430.0) ** 2) * 0.08)[..., None] * np.array([1.0, 0.85, 0.6], F)
    return np.clip(blur(img, 4.0), 0, 1.3)


def rt_strand_path(r, x0, y0, ang, L, droop):
    """A fruit strand leaving the stalk at an angle and bending down under the weight of its dates."""
    n = 60
    pts = [(x0, y0)]
    a = ang
    step = L / n
    x, y = x0, y0
    for i in range(n):
        # gravity pulls the direction toward straight down (pi/2)
        a = a + (np.pi / 2 - a) * droop + r.normal(0, 0.012)
        x += np.cos(a) * step
        y += np.sin(a) * step
        pts.append((x, y))
    return np.array(pts, F)


def rt_layout(r):
    """A close look at a few strands of the bunch, hanging from above the card at three depths.
    Returns strands [(pts, depth)] and dates; depth 2 is in focus, 1 a little behind, 0 far behind."""
    strands, dates = [], []
    specs = [  # x at the top, x drift, length, depth, date size
        (408, -26, 640, 0, 30), (520, 30, 700, 1, 38), (862, -40, 700, 0, 30), (600, -18, 760, 2, 47),
        (784, 34, 720, 2, 45), (700, -12, 820, 1, 39), (470, 12, 520, 1, 36), (920, -30, 640, 1, 38),
    ]
    for (x0, drift, L, depth, a0) in specs:
        n = 50
        tt = np.linspace(0, 1, n)
        xs = x0 + drift * np.sin(tt * np.pi * 0.9) + r.normal(0, 1.5, n).cumsum() * 0.3
        ys = -70 + tt * L
        pts = np.stack([xs, ys], 1).astype(F)
        strands.append((pts, depth))
        seg = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
        s_at = r.uniform(150, 230)
        side = 1 if r.random() < 0.5 else -1
        while s_at < seg[-1] - a0 * 0.4:
            k = min(max(int(np.searchsorted(seg, s_at)), 1), n - 1)
            tan = pts[k] - pts[k - 1]
            tan = tan / max(np.linalg.norm(tan), 1e-6)
            nrm = np.array([-tan[1], tan[0]], F)
            base = pts[k] + nrm * side * a0 * 0.12
            ang = np.radians(r.uniform(16, 34))
            hang = tan * np.cos(ang) + nrm * side * np.sin(ang)
            a = a0 * r.uniform(0.9, 1.08)
            b = a * r.uniform(0.50, 0.56)
            c = base + hang * (a * 1.02 + a0 * 0.08)
            th = np.arctan2(hang[1], hang[0])
            ripe = float(np.clip(r.beta(1.3, 1.5), 0, 1))
            dates.append(dict(c=c, a=a, b=b, th=th, ripe=ripe, depth=depth, z=depth + r.uniform(0, 0.9),
                              base=base, seed=int(r.integers(1 << 30))))
            side = -side
            s_at += a0 * r.uniform(1.25, 1.55)
    return strands, dates


def rt_date_patch(dt, noise):
    """Shade one date: rgb, alpha and its patch box."""
    c, a, b, th = dt['c'], dt['a'], dt['b'], dt['th']
    R = a + 4
    x0, x1 = int(c[0] - R), int(c[0] + R + 1)
    y0, y1 = int(c[1] - R), int(c[1] + R + 1)
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(F)
    dx, dy = xx - c[0], yy - c[1]
    ct, st = np.cos(th), np.sin(th)
    along = dx * ct + dy * st
    across = -dx * st + dy * ct
    u = along / a
    bw = b * (1 - 0.06 * u - 0.05 * u * u)
    v = across / bw
    rr2 = u * u + v * v
    alpha = np.clip((1 - np.sqrt(rr2)) * min(a, b) * 0.9 + 0.5, 0, 1)
    h = np.sqrt(np.clip(1 - rr2, 0, 1))
    rng_ = rng(dt['seed'])
    ph = rng_.uniform(0, 6.28)
    # ripeness creeps up from the tip, its front soft and a little uneven
    ub = 1 - 2.0 * dt['ripe'] + 0.13 * np.sin(v * 2.2 + ph) + 0.05 * np.sin(v * 6.0 + ph * 2)
    ripe = sstep(ub - 0.16, ub + 0.12, u)
    if dt['ripe'] > 0.94:
        ripe = np.ones_like(u)
    # normals of the ellipsoid; the softening flesh is finely wrinkled along the fruit
    sc = noise.shape[0]
    wu = ((along * 0.9 + 1000).astype(np.int32)) % sc
    wv = ((across * 3.2 + 1000).astype(np.int32)) % sc
    wr = noise[wv, wu] - 0.5
    nloc_x = u * (b / a)
    nloc_y = v + wr * 0.55 * ripe
    nz = h + 0.04
    nx = nloc_x * ct - nloc_y * st
    ny = nloc_x * st + nloc_y * ct
    nn = np.sqrt(nx * nx + ny * ny + nz * nz)
    N = np.dstack([nx / nn, ny / nn, nz / nn])
    dif_f = np.clip((N * RT_L_FILL).sum(2), 0, 1)
    dif_b = np.clip((N * RT_L_BOUNCE).sum(2), 0, 1)
    rim = np.clip((N * RT_L_SUN).sum(2), 0, 1)
    speck = (noise[(wv * 3) % sc, (wu * 5) % sc] > 0.78).astype(F) * (1 - ripe) * 0.08
    yel = np.array([0.98, 0.73, 0.15], F) * (1 - 0.06 * rng_.random()) * (1 - speck)[..., None]
    front = np.exp(-((u - ub) / 0.10) ** 2) * (dt['ripe'] < 0.94)
    yel = yel * (1 - 0.25 * front[..., None]) + front[..., None] * np.array([0.25, 0.08, 0.0], F)
    brn = np.array([0.40, 0.14, 0.04], F) * (1 - 0.15 * wr * ripe)[..., None]
    alb = yel * (1 - ripe[..., None]) + brn * ripe[..., None]
    light = 0.28 + 0.60 * dif_f + 0.24 * dif_b
    col = alb * light[..., None]
    # backlight: a golden rim, and the translucent ripe flesh glowing amber where it is thin
    col = col + (rim ** 1.4 * 1.0)[..., None] * np.array([1.0, 0.80, 0.42], F) * (0.5 + 0.5 * (1 - ripe))[..., None]
    thin = (1 - h) ** 1.5
    col = col + ((0.08 + 0.62 * thin) * ripe)[..., None] * np.array([0.92, 0.34, 0.05], F)
    col = col + ((0.05 + 0.16 * thin) * (1 - ripe))[..., None] * np.array([1.0, 0.78, 0.22], F)
    # skin: waxy sheen on the yellow, wet gloss on the ripe part
    Hf = rt_light(RT_L_FILL + RT_V)
    spf = np.clip((N * Hf).sum(2), 0, 1)
    col = col + ((spf ** 10) * 0.10 * (1 - ripe) + (spf ** 36) * 0.42 * ripe)[..., None] * np.array([1.0, 0.97, 0.9], F)
    col = col + ((spf ** 180) * (0.25 + 0.6 * ripe))[..., None]
    return np.clip(col, 0, 1.4).astype(F), alpha.astype(F), (x0, y0, x1, y1)


def rt_cap(dt):
    """The calyx: a little flat three-lobed cap where the date meets its stalk."""
    c, a, th = dt['c'], dt['a'], dt['th']
    dvec = np.array([np.cos(th), np.sin(th)], F)
    p = c - dvec * a * 0.95
    rx, ry = dt['b'] * 0.46, dt['b'] * 0.24
    R = int(rx + 4)
    x0, y0 = int(p[0] - R), int(p[1] - R)
    yy, xx = np.mgrid[y0:y0 + 2 * R + 1, x0:x0 + 2 * R + 1].astype(F)
    dx, dy = xx - p[0], yy - p[1]
    ct, st = np.cos(th), np.sin(th)
    al_ = dx * ct + dy * st
    ac_ = -dx * st + dy * ct
    ang = np.arctan2(al_ / ry, ac_ / rx)
    rr = np.hypot(al_ / ry, ac_ / rx) / (1 + 0.12 * np.cos(3 * ang))
    al = np.clip((1 - rr) * ry * 0.9 + 0.5, 0, 1)
    sh = 0.72 + 0.28 * np.clip(-al_ / ry, -1, 1)
    col = np.array([0.80, 0.56, 0.20], F) * sh[..., None]
    col = col * (1 - 0.3 * sstep(0.7, 1.0, rr))[..., None]
    return col.astype(F), al.astype(F), (x0, y0, x0 + 2 * R + 1, y0 + 2 * R + 1)


def rt_tube_mask(pts, w0, w1, ss=2):
    """Mask and across-coordinate (-1..1) of a tapering tube along pts."""
    im = Image.new('L', (W * ss, H * ss), 0)
    dr = ImageDraw.Draw(im)
    n = len(pts)
    for i in range(n - 1):
        w = w0 + (w1 - w0) * i / (n - 1)
        dr.line([(pts[i][0] * ss, pts[i][1] * ss), (pts[i + 1][0] * ss, pts[i + 1][1] * ss)], fill=255, width=max(1, int(w * ss)))
        dr.ellipse([(pts[i][0] - w / 2) * ss, (pts[i][1] - w / 2) * ss, (pts[i][0] + w / 2) * ss, (pts[i][1] + w / 2) * ss], fill=255)
    im = im.resize((W, H), Image.LANCZOS)
    return np.asarray(im).astype(F) / 255.0


def rt_paste(canvas, acc, col, al, box, shadow=None):
    x0, y0, x1, y1 = box
    xa, ya, xb, yb = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
    if xa >= xb or ya >= yb:
        return
    c = col[ya - y0:yb - y0, xa - x0:xb - x0]
    a = al[ya - y0:yb - y0, xa - x0:xb - x0]
    canvas[ya:yb, xa:xb] = canvas[ya:yb, xa:xb] * (1 - a[..., None]) + c * a[..., None]
    acc[ya:yb, xa:xb] = acc[ya:yb, xa:xb] + a * (1 - acc[ya:yb, xa:xb])


def rt_contact_shadow(canvas, acc, al, box, k=0.42, dx=7, dy=9, s=6.0):
    """Darken what is already drawn behind an object (only the bunch itself, not the far sky)."""
    x0, y0, x1, y1 = box
    pad = int(s * 3) + 12
    X0, Y0, X1, Y1 = x0 - pad, y0 - pad, x1 + pad, y1 + pad
    big = np.zeros((Y1 - Y0, X1 - X0), F)
    big[pad + dy:pad + dy + al.shape[0], pad + dx:pad + dx + al.shape[1]] = al
    sh = blur(big, s) * k
    xa, ya, xb, yb = max(0, X0), max(0, Y0), min(W, X1), min(H, Y1)
    if xa >= xb or ya >= yb:
        return
    sub = sh[ya - Y0:yb - Y0, xa - X0:xb - X0] * acc[ya:yb, xa:xb]
    canvas[ya:yb, xa:xb] = canvas[ya:yb, xa:xb] * (1 - sub[..., None] * np.array([0.85, 0.95, 1.0], F))


def rt_frond(r, base, tip, ctrl, n_leaf, leaf_len, leaf_w, droop, ss=2):
    """A palm frond seen against the light: returns how many leaflet layers cover each pixel, and the midribs."""
    cover = Image.new('F', (W * ss, H * ss), 0.0)
    ribs = Image.new('L', (W * ss, H * ss), 0)
    dr_r = ImageDraw.Draw(ribs)
    rach = np.array(bez(base, ctrl, tip, 80), F)
    dr_r.line([(p[0] * ss, p[1] * ss) for p in rach], fill=255, width=int(7 * ss))
    acc = np.zeros((H * ss, W * ss), F)
    for i in range(n_leaf):
        t = 0.08 + 0.9 * i / n_leaf
        k = int(t * (len(rach) - 1))
        p = rach[k]
        tan = rach[min(k + 1, len(rach) - 1)] - rach[max(k - 1, 0)]
        tan = tan / max(np.linalg.norm(tan), 1e-6)
        for side in (-1, 1):
            nrm = np.array([-tan[1], tan[0]], F) * side
            L = leaf_len * (0.55 + 0.6 * np.sin(np.pi * min(t * 1.15, 1.0))) * r.uniform(0.85, 1.1)
            d0 = tan * 0.55 + nrm * 0.8
            d0 = d0 / np.linalg.norm(d0)
            pts = []
            q = p.copy()
            dd = d0.copy()
            for j in range(18):
                pts.append(q.copy())
                dd = dd + np.array([0, droop], F)
                dd = dd / np.linalg.norm(dd)
                q = q + dd * (L / 17)
            pts = np.array(pts, F)
            wv = leaf_w * np.sin(np.linspace(0.15, np.pi * 0.92, 18)) ** 0.7
            nr2 = np.stack([-np.gradient(pts[:, 1]), np.gradient(pts[:, 0])], 1)
            nr2 = nr2 / np.maximum(np.linalg.norm(nr2, axis=1, keepdims=True), 1e-6)
            poly = np.concatenate([pts + nr2 * wv[:, None] * 0.5, (pts - nr2 * wv[:, None] * 0.5)[::-1]])
            m = Image.new('L', (W * ss, H * ss), 0)
            ImageDraw.Draw(m).polygon([(x * ss, y * ss) for x, y in poly], fill=255)
            acc += np.asarray(m).astype(F) / 255.0
            dr_r.line([(x * ss, y * ss) for x, y in pts[:-3]], fill=150, width=max(1, int(1.2 * ss)))
    cov = cv2.resize(acc, (W, H), interpolation=cv2.INTER_AREA)
    rib = cv2.resize(np.asarray(ribs).astype(F) / 255.0, (W, H), interpolation=cv2.INTER_AREA)
    return cov, rib


def rt_paint_frond(img, cov, rib, blur_s, warm=1.0):
    """Translucent leaflets: bright yellow-green with one layer against the sun, deeper olive where they overlap."""
    X, Y = grid(H, W)
    d = np.hypot(X - RT_SUN[0], Y - RT_SUN[1])
    glow = np.exp(-(d / 420.0) ** 2)
    one = np.array([0.62, 0.66, 0.26], F) * (0.75 + 0.55 * glow[..., None]) * warm
    many = np.array([0.22, 0.25, 0.10], F)
    tr = np.exp(-np.clip(cov - 1, 0, 6) * 0.9)
    col = many + (one - many) * tr[..., None]
    col = col * (1 - 0.25 * rib[..., None]) + rib[..., None] * np.array([0.10, 0.08, 0.02], F) * 0.0
    a = np.clip(cov, 0, 1)
    col = blur(col * a[..., None], blur_s)
    a = blur(a, blur_s)
    col = col / np.maximum(a, 1e-4)[..., None]
    return img * (1 - a[..., None]) + col * a[..., None]


def d_rutab(seed=31):
    r = rng(seed)
    img = rt_sky_dunes(seed)
    X, Y = grid(H, W)
    # a frond far behind the strands, soft against the light
    cov, rib = rt_frond(rng(seed + 1), (1010, 40), (360, 250), (700, -20), 30, 180, 18, 0.12)
    img = rt_paint_frond(img, cov * 0.85, rib, 5.0, warm=1.05)
    strands, dates = rt_layout(r)
    noise = fbm(256, 256, 48, 3, seed + 4)
    # three depths, each drawn on its own layer and softened by how far it is from the plane of focus
    for depth, bl in ((0, 5.5), (1, 2.2), (2, 0.0)):
        layer = np.zeros((H, W, 3), F)
        acc = np.zeros((H, W), F)
        dim = (0.78, 0.9, 1.0)[depth]
        objs = [('s', -1.0, pts) for pts, dp in strands if dp == depth] + [('d', dt['z'], dt) for dt in dates if dt['depth'] == depth]
        objs.sort(key=lambda o: o[1])
        for kind, z, o in objs:
            if kind == 's':
                w0 = (7.0, 9.0, 11.0)[depth]
                m = rt_tube_mask(o, w0, w0 * 0.75)
                lit = 0.62 + 0.38 * np.clip(blur(m, 2) - blur(np.roll(np.roll(m, 3, 0), -3, 1), 2) + 0.5, 0, 1)
                col = np.array([0.92, 0.60, 0.22], F) * (lit * dim)[..., None]
                col = col + (np.clip(m - np.roll(m, -3, 1), 0, 1) * 0.45)[..., None] * np.array([1.0, 0.82, 0.45], F)
                layer = layer * (1 - m[..., None]) + col * m[..., None]
                acc = np.maximum(acc, m)
            else:
                col, al, box = rt_date_patch(o, noise)
                rt_contact_shadow(layer, acc, al, box, k=0.45, s=5.0 + o['a'] * 0.08)
                ped = np.zeros((H, W), F)
                capd = o['c'] - np.array([np.cos(o['th']), np.sin(o['th'])], F) * o['a'] * 0.97
                cv2.line(ped, (int(o['base'][0] * 4), int(o['base'][1] * 4)), (int(capd[0] * 4), int(capd[1] * 4)), 1.0, int(o['a'] * 0.11) + 1, lineType=cv2.LINE_AA, shift=2)
                layer = layer * (1 - ped[..., None]) + (np.array([0.86, 0.56, 0.2], F) * dim) * ped[..., None]
                acc = np.maximum(acc, ped)
                rt_paste(layer, acc, col * dim, al, box)
                cc, ca, cb = rt_cap(o)
                rt_paste(layer, acc, cc * dim, ca, cb)
        if bl > 0:
            layer = blur(layer * acc[..., None], bl)
            acc = blur(acc, bl)
            layer = layer / np.maximum(acc, 1e-4)[..., None]
        # far layers sit in the sun's haze
        haze = (0.30, 0.10, 0.0)[depth]
        layer = layer * (1 - haze) + np.array([1.0, 0.86, 0.66], F) * haze
        img = img * (1 - acc[..., None]) + layer * acc[..., None]
    # a big soft frond right in front of the lens, across the top-left corner
    cov2, rib2 = rt_frond(rng(seed + 2), (-140, 20), (420, 40), (120, -80), 24, 220, 24, 0.18)
    img = rt_paint_frond(img, cov2, rib2, 9.0, warm=1.08)
    # golden haze and bloom round the sun
    d = np.hypot(X - RT_SUN[0], Y - RT_SUN[1])
    lum = img.mean(2)
    bloom = blur(img * np.clip((lum - 0.78) * 3, 0, 1)[..., None], 16)
    img = 1 - (1 - np.clip(img, 0, 1)) * (1 - np.clip(bloom * 0.5, 0, 1))
    img = 1 - (1 - img) * (1 - (np.exp(-(d / 260.0) ** 2) * 0.22)[..., None] * np.array([1.0, 0.9, 0.7], F))
    v = 1 - 0.14 * np.clip(np.hypot((X - W / 2) / (W * 0.7), (Y - H * 0.5) / (H * 0.7)), 0, 1.4) ** 2.6
    img = img * v[..., None]
    img = img + (rng(seed + 9).random((H, W)).astype(F) - 0.5)[..., None] * 0.012
    return np.clip(img, 0, 1)


# ------------------------------------------------------------------ Egyptian: the Mawlid sugar bride and her paper fan
AR_C = (450.0, 1258.0)                  # the bride's waist: centre of the fan behind her and the skirt in front


def ar_polar(cx, cy):
    X, Y = grid(H, W)
    dx, dy = X - cx, Y - cy
    r = np.hypot(dx, dy)
    a = np.arctan2(dy, dx)               # -pi..pi, upward is negative
    return X, Y, r, a


def ar_pleats(a, a0, a1, n):
    """Position across the pleats (0..1 within each) for angles from a0 to a1."""
    t = (a - a0) / (a1 - a0) * n
    return t - np.floor(t), np.floor(t)


def ar_fan(r, a, a0, a1, r0, r1, n, col, foil=None, edge='zig', tooth=7.0, seed=1, light_side=1.0):
    """A ring of pleated paper between radii r0 and r1, angles a0..a1. Returns rgb, alpha."""
    f, k = ar_pleats(a, a0, a1, n)
    # the cut edge: pinked teeth or scallops, one per pleat
    if edge == 'zig':
        rim = r1 - tooth * np.abs(f - 0.5) * 2
    elif edge == 'scallop':
        rim = r1 - tooth * (1 - np.sqrt(np.clip(1 - (2 * f - 1) ** 2, 0, 1)))
    else:
        rim = r1 + 0 * f
    inside = (a >= a0) & (a <= a1)
    al = np.clip(rim - r + 0.5, 0, 1) * np.clip(r - r0 + 0.5, 0, 1) * inside
    # each pleat: one face turned to the light, one away, a bright ridge and a dark valley between
    side = np.sin((a0 + a1) / 2 - a) * 0 + light_side
    lit = np.where(f < 0.5, 1.0, 0.80 - 0.05 * side)
    ridge = np.exp(-((f - 0.0) / 0.05) ** 2) + np.exp(-((f - 1.0) / 0.05) ** 2)
    valley = np.exp(-((f - 0.5) / 0.04) ** 2)
    shade = lit + 0.10 * ridge - 0.16 * valley
    # crepe: fine crinkles running round the fan
    rng_ = rng(seed)
    ph = rng_.uniform(0, 6.28, 4)
    crin = 0.5 + 0.5 * np.sin(r * 1.9 + 2.2 * np.sin(a * 37 + ph[0]) + 1.4 * np.sin(a * 91 + ph[1]))
    shade = shade * (0.95 + 0.06 * crin)
    # toward the centre the paper is gathered and darker
    shade = shade * (0.82 + 0.18 * np.clip((r - r0) / max(r1 - r0, 1), 0, 1) ** 0.5)
    if foil is not None:
        # metal foil: hard contrast between faces and glints along the ridges
        tt = np.clip(0.35 + 0.5 * (shade - 0.7) / 0.4 + 0.25 * ridge, 0, 1)
        rgb = ramp(tt, foil)
        tw = rng_.random(r.shape) > 0.9985
        rgb = rgb + (blur(tw.astype(F), 0.8) * 3.0 * al)[..., None]
    else:
        rgb = np.array(col, F)[None, None, :] * shade[..., None]
    return np.clip(rgb, 0, 1.3).astype(F), al.astype(F)


AR_HEAD = (450.0, 942.0, 46.0, 49.0)     # centre x, y and radii of her face


def ar_body_mask(ss=3):
    cx = AR_C[0]
    hx, hy, hrx, hry = AR_HEAD

    def fn(d, s):
        ellipse(d, s, hx, hy, hrx, hry, fill=255)
        d.rectangle([(cx - 14) * s, (hy + 30) * s, (cx + 14) * s, 1012 * s], fill=255)
        ellipse(d, s, cx, 1026, 76, 22, fill=255)
        body = bez3((cx - 76, 1024), (cx - 92, 1086), (cx - 40, 1150), (cx - 40, 1262), 24) + \
            bez3((cx + 40, 1262), (cx + 40, 1150), (cx + 92, 1086), (cx + 76, 1024), 24)
        d.polygon(P(body, s), fill=255)
        for sg in (-1, 1):
            arm = bez3((cx + sg * 64, 1030), (cx + sg * 120, 1046), (cx + sg * 142, 1108), (cx + sg * 132, 1140), 22) + \
                bez3((cx + sg * 132, 1140), (cx + sg * 120, 1182), (cx + sg * 76, 1214), (cx + sg * 38, 1232), 22)
            line(d, s, arm, 21)
            ellipse(d, s, cx + sg * 36, 1234, 15, 12, fill=255)
    return M(fn, ss)


def ar_sugar(mask, seed):
    """Moulded sugar: a soft pillowy relief, matte warm white with a faint satin sheen and a glow where it is thin."""
    hgt = bevel(mask, 44) * 1.0 + blur(mask, 16) * 0.5
    n = normals(blur(hgt, 1.5), 13)
    L1 = np.array([-0.5, -0.65, 0.58], F)
    L1 = L1 / np.linalg.norm(L1)
    dif = np.clip((n * L1).sum(2), 0, 1)
    Hh = L1 + np.array([0, 0, 1], F)
    Hh = Hh / np.linalg.norm(Hh)
    sp = np.clip((n * Hh).sum(2), 0, 1) ** 16
    thin = 1 - np.clip(hgt / 1.2, 0, 1)
    base = np.array([0.99, 0.965, 0.935], F)
    col = base * (0.74 + 0.30 * dif)[..., None] + (thin * 0.08)[..., None] * np.array([1.0, 0.80, 0.78], F)
    col = col + (sp * 0.07)[..., None]
    # pink light thrown back from the paper fan behind her
    col = col + ((1 - dif) * 0.05)[..., None] * np.array([1.0, 0.45, 0.62], F)
    r = rng(seed)
    g = (r.random((H, W)) > 0.996).astype(F) * mask * dif
    col = col + blur(g, 0.6)[..., None] * 0.7
    col = col * (0.985 + 0.025 * fbm(H, W, 120, 2, seed + 1))[..., None]
    return np.clip(col, 0, 1.2).astype(F), n


def ar_decor(ss=3):
    """What is painted on the sugar: hair, face, the bodice's patterns, bangles and belt. Returns named masks."""
    cx = AR_C[0]
    hx, hy, hrx, hry = AR_HEAD
    out = {}

    def hair(d, s):
        d.chord([(hx - hrx - 2) * s, (hy - hry - 2) * s, (hx + hrx + 2) * s, (hy + hry * 0.55) * s], 180, 360, fill=255)
        for sg in (-1, 1):
            ellipse(d, s, hx + sg * (hrx - 6), hy + 2, 10, 22, fill=255)
        # the fringe parted in the middle, curling down over the forehead
        d.polygon(P([(hx - hrx, hy - 4), (hx - 30, hy - 18), (hx - 10, hy - 26), (hx, hy - 18), (hx + 10, hy - 26),
                     (hx + 30, hy - 18), (hx + hrx, hy - 4), (hx + hrx, hy - 30), (hx - hrx, hy - 30)], s), fill=255)
    out['hair'] = M(hair, ss)

    def brows(d, s):
        for sg in (-1, 1):
            d.arc([(hx + sg * 17 - 11) * s, (hy - 12) * s, (hx + sg * 17 + 11) * s, (hy + 2) * s], 205, 335, fill=255, width=int(2.2 * s))
    out['brows'] = M(brows, ss)

    def eyes(d, s):
        for sg in (-1, 1):
            ex = hx + sg * 17
            d.polygon(P([(ex - 9, hy + 6), (ex - 4, hy + 1), (ex + 4, hy + 1), (ex + 9, hy + 6), (ex + 4, hy + 10), (ex - 4, hy + 10)], s), fill=255)
    out['eyes'] = M(eyes, ss)

    def glints(d, s):
        for sg in (-1, 1):
            ellipse(d, s, hx + sg * 17 - 1.5, hy + 4.5, 1.6, 1.6, fill=255)
    out['glint'] = M(glints, ss)

    def lips(d, s):
        d.polygon(P([(hx - 9, hy + 27), (hx - 3.5, hy + 23.5), (hx, hy + 25.5), (hx + 3.5, hy + 23.5), (hx + 9, hy + 27),
                     (hx + 4, hy + 31.5), (hx - 4, hy + 31.5)], s), fill=255)
    out['lips'] = M(lips, ss)

    def cheeks(d, s):
        for sg in (-1, 1):
            ellipse(d, s, hx + sg * 27, hy + 20, 9, 7, fill=255)
    out['cheek'] = blur(M(cheeks, ss), 3.5)

    def pink(d, s):
        pts = bez3((cx - 66, 1030), (cx - 44, 1086), (cx + 44, 1086), (cx + 66, 1030), 30)
        line(d, s, pts, 5)
        for k in range(-3, 4):
            ellipse(d, s, cx + k * 11, 1112 + abs(k) * 2, 4.5, 4.5, fill=255)
        line(d, s, [(cx - 44, 1152), (cx + 44, 1152)], 4)
        for sg in (-1, 1):
            line(d, s, bez3((cx + sg * 70, 1036), (cx + sg * 112, 1058), (cx + sg * 130, 1100), (cx + sg * 128, 1120), 12), 4)
    out['pink'] = M(pink, ss)

    def green(d, s):
        for k in range(5):
            ellipse(d, s, cx, 1126 + k * 22, 3.4, 3.4, fill=255)
        for sg in (-1, 1):
            for k in range(4):
                ellipse(d, s, cx + sg * 22, 1172 + k * 18, 2.6, 2.6, fill=255)
        pts = bez3((cx - 58, 1040), (cx - 38, 1074), (cx + 38, 1074), (cx + 58, 1040), 30)
        for p in pts[::3]:
            ellipse(d, s, p[0], p[1] + 10, 2.0, 2.0, fill=255)
    out['green'] = M(green, ss)

    def gold(d, s):
        d.rectangle([(cx - 42) * s, 1240 * s, (cx + 42) * s, 1256 * s], fill=255)
        for sg in (-1, 1):
            line(d, s, [(cx + sg * 50, 1218), (cx + sg * 62, 1240)], 6)
            ellipse(d, s, hx + sg * (hrx + 1), hy + 22, 3.4, 3.4, fill=255)
            ellipse(d, s, hx + sg * (hrx + 1), hy + 31, 2.6, 4.0, fill=255)
        for p in bez3((cx - 30, 1010), (cx - 18, 1042), (cx + 18, 1042), (cx + 30, 1010), 13):
            ellipse(d, s, p[0], p[1], 3.0, 3.0, fill=255)
        for k in (-1, 1):
            ellipse(d, s, hx + k * 26, hy - 30, 3.2, 3.2, fill=255)
    out['gold'] = M(gold, ss)
    return out


def ar_crown(ss=3):
    cx = AR_C[0]
    hx, hy, hrx, hry = AR_HEAD

    def fn(d, s):
        base_y = hy - hry + 6
        top = base_y - 42
        pts = [(cx - 46, base_y)]
        for k in range(7):
            x = cx - 46 + k * (92 / 6)
            hgt = top + (10 if k % 2 else 0) + abs(k - 3) * 5
            pts += [(x - 5, base_y - 12), (x, hgt), (x + 5, base_y - 12)]
        pts += [(cx + 46, base_y)]
        d.polygon(P(pts, s), fill=255)
        d.rectangle([(cx - 47) * s, (base_y - 13) * s, (cx + 47) * s, (base_y + 3) * s], fill=255)
    return M(fn, ss)


def ar_crown_jewels(ss=3):
    cx = AR_C[0]
    hx, hy, hrx, hry = AR_HEAD

    def fn(d, s):
        base_y = hy - hry + 6
        top = base_y - 42
        for k in range(7):
            x = cx - 46 + k * (92 / 6)
            hgt = top + (10 if k % 2 else 0) + abs(k - 3) * 5
            ellipse(d, s, x, hgt + 3, 3.2, 3.2, fill=255)
        for k in range(5):
            ellipse(d, s, cx - 30 + k * 15, base_y - 6, 3.0, 3.0, fill=255)
    return M(fn, ss)


def ar_garland(seed):
    """Little pleated paper fans strung across the top of the card."""
    X, Y = grid(H, W)
    img = np.zeros((H, W, 3), F)
    al = np.zeros((H, W), F)
    cols = [(0.93, 0.25, 0.53), (0.16, 0.70, 0.70), None, (0.97, 0.55, 0.62)]
    GOLDF = [(0.0, hexc('6B4A12')), (0.35, hexc('B8862E')), (0.6, hexc('E2B85A')), (0.82, hexc('F8E3A2')), (1.0, hexc('FFF8E0'))]
    string = lambda x: 18 + 70 * (1 - ((x - 450) / 470.0) ** 2)
    xs = np.arange(-10, 930, 76)
    sm = np.zeros((H, W), F)
    pts = [(int(x * 4), int(string(x) * 4)) for x in np.linspace(-20, 920, 60)]
    cv2.polylines(sm, [np.array(pts, np.int32)], False, 1.0, 5, lineType=cv2.LINE_AA, shift=2)
    for k, x in enumerate(xs):
        y = string(x)
        _, _, rr, aa = ar_polar(x, y)
        c = cols[k % 4]
        rgb, a = ar_fan(rr, aa, 0.08, np.pi - 0.08, 6, 34, 12, c if c else (1, 1, 1), foil=GOLDF if c is None else None,
                        edge='zig', tooth=4, seed=seed + k)
        img = comp(img, rgb, a)
        al = np.maximum(al, a)
    return img, al, sm


def ar_frill(x0, x1, y0, y1, n, col, seed):
    """A gathered paper frill hiding where the skirt meets the waist: tight vertical pleats, a scalloped top."""
    X, Y = grid(H, W)
    u = (X - x0) / (x1 - x0)
    f = np.mod(u * n, 1.0)
    top = y0 + 6 * (1 - np.sqrt(np.clip(1 - (2 * f - 1) ** 2, 0, 1)))
    bulge = 7 * np.sin(np.clip(u, 0, 1) * np.pi)
    al = np.clip(Y - top + 0.5, 0, 1) * np.clip(y1 + bulge - Y + 0.5, 0, 1) * ((X >= x0) & (X <= x1))
    shade = np.where(f < 0.5, 1.0, 0.82) + 0.10 * np.exp(-(f / 0.06) ** 2) - 0.14 * np.exp(-((f - 0.5) / 0.05) ** 2)
    shade = shade * (0.9 + 0.1 * np.clip((Y - y0) / max(y1 - y0, 1), 0, 1))
    return (np.array(col, F)[None, None, :] * shade[..., None]).astype(F), al.astype(F)


def d_arousa(seed=51):
    r = rng(seed)
    X, Y = grid(H, W)
    cx, cy = AR_C
    # backdrop: a soft blush studio sweep, and blurred gold lights from the fair at the edges
    t = Y / H
    img = ramp(t, [(0.0, (250, 238, 232)), (0.5, (248, 228, 226)), (1.0, (240, 206, 212))])
    img = img * (1 - 0.10 * np.clip(np.hypot((X - W / 2) / W, (Y - H * 0.42) / H) * 1.6, 0, 1) ** 2)[..., None]
    for (bx, by, br, k) in ((70, 160, 46, 0.22), (840, 120, 52, 0.25), (30, 420, 30, 0.14), (880, 380, 36, 0.18),
                            (150, 40, 26, 0.16), (760, 300, 22, 0.12), (60, 690, 34, 0.12), (870, 640, 28, 0.12)):
        dd = np.hypot(X - bx, Y - by) / br
        disc = np.clip((1 - dd) * br * 0.25, 0, 1)
        img = 1 - (1 - img) * (1 - (disc * k)[..., None] * np.array([1.0, 0.78, 0.45], F))
    _, _, rr, aa = ar_polar(cx, cy)
    PI = np.pi
    aab = np.where(aa > PI / 2, aa - 2 * PI, aa)          # angles for the back fan, so it can run past horizontal
    GOLDF = [(0.0, hexc('6B4A12')), (0.35, hexc('B8862E')), (0.6, hexc('E2B85A')), (0.82, hexc('F8E3A2')), (1.0, hexc('FFF8E0'))]
    SILV = [(0.0, hexc('6E737C')), (0.4, hexc('B5BBC4')), (0.75, hexc('E9EDF2')), (1.0, hexc('FFFFFF'))]
    # a garland of little paper fans across the top
    grgb0, ga0, gs0 = ar_garland(seed + 20)
    img = comp(img, np.array([0.80, 0.62, 0.40], F), gs0 * 0.9)
    img = img * (1 - (blur(np.roll(np.roll(ga0, 8, 0), 5, 1), 6) * 0.18)[..., None])
    img = comp(img, grgb0, ga0)
    # the back fan: rings of pleated crepe and foil rising behind her
    back = []
    back.append(ar_fan(rr, aab, -PI - 0.14, 0.14, 300, 392, 48, (0.98, 0.86, 0.90), edge='scallop', tooth=10, seed=seed + 1))
    back.append(ar_fan(rr, aab, -PI - 0.14, 0.14, 286, 304, 48, None, foil=SILV, edge='zig', tooth=4, seed=seed + 2))
    back.append(ar_fan(rr, aab, -PI - 0.14, 0.14, 190, 290, 48, (0.93, 0.25, 0.53), edge='zig', tooth=9, seed=seed + 3))
    back.append(ar_fan(rr, aab, -PI - 0.14, 0.14, 120, 196, 48, None, foil=GOLDF, edge='zig', tooth=7, seed=seed + 4))
    fa = np.zeros((H, W), F)
    for rgb, al in back:
        fa = np.maximum(fa, al)
    # its shadow on the backdrop
    sh = blur(np.roll(np.roll(fa, 14, 0), 10, 1), 16) * 0.22
    img = img * (1 - sh[..., None] * np.array([0.6, 0.85, 0.8], F))
    for rgb, al in back:
        img = comp(img, rgb, al)
    # the sugar bride
    bm = ar_body_mask()
    sug, nrm = ar_sugar(bm, seed + 5)
    bsh = blur(np.roll(np.roll(bm, 12, 0), 9, 1), 10) * 0.28
    img = img * (1 - bsh[..., None])
    img = comp(img, sug, bm)
    dec = ar_decor()
    # paint sits on the relief: shade it with the sugar's own light
    lightk = np.clip(sug.mean(2) / 0.95, 0.6, 1.1)[..., None]
    img = comp(img, np.array([0.10, 0.07, 0.09], F) * (0.8 + 0.4 * lightk), dec['hair'] * bm)
    hs = np.clip((nrm * np.array([-0.4, -0.7, 0.6], F)).sum(2), 0, 1) ** 24 * dec['hair']
    img = img + (hs * 0.45)[..., None]
    img = comp(img, np.array([0.95, 0.52, 0.58], F) * lightk, dec['cheek'] * bm * 0.55)
    img = comp(img, np.array([0.12, 0.08, 0.08], F), dec['brows'] * 0.9)
    img = comp(img, np.array([0.08, 0.06, 0.07], F), dec['eyes'])
    img = comp(img, np.array([1.0, 1.0, 1.0], F), dec['glint'] * 0.9)
    img = comp(img, np.array([0.86, 0.12, 0.24], F) * lightk, dec['lips'])
    img = comp(img, np.array([0.92, 0.33, 0.55], F) * lightk, dec['pink'] * bm)
    img = comp(img, np.array([0.18, 0.62, 0.48], F) * lightk, dec['green'] * bm)
    grgb, ga = gold_render(dec['gold'], width=2, seed=seed + 6, palette=GOLD)
    img = comp(img, grgb, ga)
    # her crown of gold foil
    cm = ar_crown()
    crgb, ca = gold_render(cm, width=3, seed=seed + 7, palette=GOLD)
    img = img * (1 - (blur(np.roll(cm, 5, 0), 4) * 0.25)[..., None])
    img = comp(img, crgb, ca)
    jm = ar_crown_jewels()
    img = comp(img, np.array([0.85, 0.10, 0.30], F), jm * 0.95)
    img = img + (blur(jm, 0.6) * 0.0)[..., None]
    # the skirt in front: a downward fan of turquoise, pink and gold tiers, layered like ruffles
    skirt = []
    skirt.append(ar_fan(rr, aa, 0, PI, 250, 336, 40, (0.16, 0.70, 0.70), edge='scallop', tooth=11, seed=seed + 8))
    skirt.append(ar_fan(rr, aa, 0, PI, 236, 254, 40, None, foil=GOLDF, edge='zig', tooth=4, seed=seed + 9))
    skirt.append(ar_fan(rr, aa, 0, PI, 150, 242, 36, (0.97, 0.55, 0.62), edge='zig', tooth=9, seed=seed + 10))
    skirt.append(ar_fan(rr, aa, 0, PI, 60, 156, 30, (0.99, 0.86, 0.90), edge='scallop', tooth=8, seed=seed + 11))
    sa = np.zeros((H, W), F)
    for rgb, al in skirt:
        sa = np.maximum(sa, al)
    ssh = blur(np.roll(sa, 10, 0), 12) * 0.25 * (1 - sa)
    img = img * (1 - ssh[..., None])
    for k, (rgb, al) in enumerate(skirt):
        if k:
            # each tier casts a little shadow on the one under it
            prev = blur(np.roll(al, 6, 0), 5) * 0.25
            img = img * (1 - prev[..., None])
        img = comp(img, rgb, al)
    frgb, fal = ar_frill(cx - 168, cx + 168, cy - 10, cy + 20, 34, (0.98, 0.84, 0.88), seed + 13)
    img = img * (1 - (blur(np.roll(fal, 6, 0), 5) * 0.22)[..., None])
    img = comp(img, frgb, fal)

    def belt(d, s):
        d.rounded_rectangle([(cx - 60) * s, (cy - 16) * s, (cx + 60) * s, (cy + 2) * s], radius=6 * s, fill=255)
    bm2 = M(belt, 3)
    brgb, ba = gold_render(bm2, width=3, seed=seed + 14, palette=GOLD)
    img = img * (1 - (blur(np.roll(bm2, 5, 0), 4) * 0.2)[..., None])
    img = comp(img, brgb, ba)

    # a gold rosette at her waist where the paper is gathered
    def ros(d, s):
        ellipse(d, s, cx, cy - 6, 24, 17, fill=255)
    rm = M(ros, 3)
    rrgb, ra = gold_render(rm, width=8, seed=seed + 12, palette=GOLD)
    img = comp(img, rrgb, ra)
    # foil confetti around her
    for i in range(70):
        ang = r.uniform(-PI, 0.15)
        rad = r.uniform(380, 470)
        x, y = cx + np.cos(ang) * rad, cy + np.sin(ang) * rad * 0.95
        if y < 860 or y > 1500 or (abs(x - cx) < 110 and y < 1010):
            continue
        w, h = r.uniform(5, 11), r.uniform(3, 6)
        th = r.uniform(0, np.pi)
        pts = [(x + np.cos(th) * w - np.sin(th) * h, y + np.sin(th) * w + np.cos(th) * h),
               (x - np.cos(th) * w - np.sin(th) * h, y - np.sin(th) * w + np.cos(th) * h),
               (x - np.cos(th) * w + np.sin(th) * h, y - np.sin(th) * w - np.cos(th) * h),
               (x + np.cos(th) * w + np.sin(th) * h, y + np.sin(th) * w - np.cos(th) * h)]
        m = np.zeros((H, W), F)
        cv2.fillPoly(m, [np.array([[int(px * 4), int(py * 4)] for px, py in pts], np.int32)], 1.0, lineType=cv2.LINE_AA, shift=2)
        colr = [(0.93, 0.25, 0.53), (0.95, 0.80, 0.42), (0.16, 0.70, 0.70), (0.85, 0.87, 0.92)][i % 4]
        k = r.uniform(0.75, 1.1)
        img = img * (1 - blur(np.roll(np.roll(m, 4, 0), 3, 1), 2)[..., None] * 0.18)
        img = comp(img, np.array(colr, F) * k, m)
    img = img * (1 - 0.10 * np.clip(np.hypot((X - W / 2) / (W * 0.75), (Y - H * 0.5) / (H * 0.75)), 0, 1.4) ** 2.6)[..., None]
    img = img + (rng(seed + 9).random((H, W)).astype(F) - 0.5)[..., None] * 0.012
    return np.clip(img, 0, 1)
