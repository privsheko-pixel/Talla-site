"""Invitation backgrounds, part U: a snow globe holding a snowy Giza, on a table with fir and baubles (Egyptian; gathering,
birthday), a ring of liquid gold caught mid-swirl (Emirati; graduation, engagement) and the green jalwa cloth billowing
over the bride in a shower of petals and coins (Kuwaiti; henna, katb ketab)."""
import numpy as np
import cv2
from kit import *  # noqa: F401,F403
from kit import shift, H, W, C, F, P, M, ellipse, line, bez, bez3, finish, fbm, blur, comp, grid, rng, hexc, ramp, norm01, normals, lambert, rgba, paint, GOLD, BRASS, shadow
from designs_g import sstep
from designs_j import unit3, metal_shade, revolve, crspline
from designs_l import blur_xy

# ------------------------------------------------------------------ Egyptian: Giza under snow, inside a glass globe
GX, GY, GR = 450.0, 684.0, 358.0         # the globe on the card
PITCH = 0.17                             # we look down into it a little
GROUND = -0.722                          # height of the snow inside (globe radius = 1)
SUN = unit3((-0.74, 0.50, 0.45))         # warm light from the left
#        x      z     half-base height  turn  courses cap
PYRS = [(-0.345, -0.24, 0.246, 0.312, 0.62, 26, 0.0),
        (0.245, -0.46, 0.238, 0.304, 0.62, 25, 0.24),
        (0.535, -0.08, 0.126, 0.160, 0.62, 14, 0.0)]


def lights_out_of_focus(n, seed, cols, where, rad, k=1.0, soft=1.3):
    """Lamps far behind the plane of focus: pale discs with a slightly brighter rim. where(r) -> x, y."""
    X, Y = grid(H, W)
    r = rng(seed)
    lay = np.zeros((H, W, 3), F)
    for _ in range(n):
        x, y = where(r)
        q = rad[0] + (rad[1] - rad[0]) * r.random() ** 1.5
        x0, x1, y0, y1 = int(max(0, x - q - 6)), int(min(W, x + q + 6)), int(max(0, y - q - 6)), int(min(H, y + q + 6))
        if x1 <= x0 or y1 <= y0:
            continue
        s = (slice(y0, y1), slice(x0, x1))
        d = np.hypot(X[s] - x, Y[s] - y)
        dsk = np.clip((q - d) / soft, 0, 1)
        rim = np.exp(-((d - q + 2.2) / 2.4) ** 2)
        b = k * (0.10 + 0.55 * r.random() ** 2.2)
        lay[s] += ((dsk * 0.75 + rim * 0.35) * b)[..., None] * C(cols[int(r.integers(0, len(cols)))])
    return lay


def globe_rays(ss):
    """Where the view through each bit of the glass goes: entry point and bent direction, in the globe's own upright axes."""
    n = int(round(2 * GR * ss))
    v, u = np.mgrid[0:n, 0:n].astype(F)
    u, v = (u + 0.5) / (GR * ss) - 1, 1 - (v + 0.5) / (GR * ss)
    r2 = u * u + v * v
    nz = np.sqrt(np.clip(1 - r2, 0, 1))
    eta = 1 / 1.16
    a = eta * nz - np.sqrt(np.clip(1 - eta * eta * (1 - nz * nz), 0, 1))
    dx, dy, dz = a * u, a * v, -eta + a * nz
    ca, sa = np.cos(PITCH), np.sin(PITCH)
    up = lambda y, z: (y * ca + z * sa, -y * sa + z * ca)
    oy, oz = up(v, nz)
    dy, dz = up(dy, dz)
    return u, v, nz, r2, (u, oy, oz), (dx, dy, dz)


def hit_pyramid(o, d, py):
    """Nearest hit on a pyramid: distance (1e9 = miss), face (0..3), place along the base edge (-1..1), height (0..1)."""
    cx, cz, b, h, turn = py[:5]
    ct, st = np.cos(turn), np.sin(turn)
    ox, oy, oz = o[0] - cx, o[1] - GROUND, o[2] - cz
    ox, oz = ox * ct - oz * st, ox * st + oz * ct
    dx, dy, dz = d[0] * ct - d[2] * st, d[1], d[0] * st + d[2] * ct
    near = np.full(ox.shape, -1e9, F)
    far = np.full(ox.shape, 1e9, F)
    face = np.zeros(ox.shape, np.int64)
    for i, (nx, ny, nz, q) in enumerate(((1 / b, 1 / h, 0, 1), (0, 1 / h, 1 / b, 1), (-1 / b, 1 / h, 0, 1), (0, 1 / h, -1 / b, 1), (0, -1, 0, 0))):
        dn = dx * nx + dy * ny + dz * nz
        on = ox * nx + oy * ny + oz * nz
        t = (q - on) / np.where(np.abs(dn) < 1e-6, 1e-6, dn)
        ent = dn < 0
        hit = ent & (t > near)
        near = np.where(hit, t, near)
        face = np.where(hit, i, face)
        far = np.where(~ent & (t < far), t, far)
    ok = (near < far) & (near > 1e-4)
    t = np.where(ok, near, 1e9)
    X_, Y_, Z_ = ox + dx * t, oy + dy * t, oz + dz * t
    along = np.where((face == 0) | (face == 2), Z_, X_) / b
    return t, face, np.where(ok, along, 0), np.where(ok, np.clip(Y_ / h, 0, 1), 0)


def face_normal(py, face):
    b, h, turn = py[2], py[3], py[4]
    ct, st = np.cos(turn), np.sin(turn)
    ln = np.hypot(1 / b, 1 / h)
    tab = []
    for nx, nz in ((1, 0), (0, 1), (-1, 0), (0, -1)):
        x, y, z = nx / b / ln, 1 / h / ln, nz / b / ln
        tab.append((x * ct + z * st, y, -x * st + z * ct))
    tab.append((0, 1, 0))
    return np.array(tab, F)[np.clip(face, 0, 4)]


def snowy_giza(ss=2):
    """The scene in the globe, traced through the curve of the glass."""
    u, v, nz, r2, o, d = globe_rays(ss)
    n = u.shape[0]
    inside = r2 < 1
    # the backdrop: blue evening over a warm horizon, read off where the view leaves the globe
    b_ = o[0] * d[0] + o[1] * d[1] + o[2] * d[2]
    dd = d[0] ** 2 + d[1] ** 2 + d[2] ** 2
    t_out = -2 * b_ / dd
    ex, ey, ez = o[0] + d[0] * t_out, o[1] + d[1] * t_out, o[2] + d[2] * t_out
    hgt = (ey - GROUND) / 1.7
    sky = ramp(np.clip(hgt, 0, 1), [(0, hexc('FBCB8E')), (0.05, hexc('F0B287')), (0.100, hexc('A98796')), (0.150, hexc('5B618B')), (0.23, hexc('30507F')), (0.46, hexc('1C3C69')), (1, hexc('0F254B'))])
    sky = sky + (np.exp(-((ex + 0.25) / 0.55) ** 2) * np.exp(-np.clip(hgt, 0, 1) / 0.07) * 0.20)[..., None] * C('#FFD9A0')
    # low dunes under snow along the horizon
    az = ex * 2.1
    for amp, off, col, sd in ((0.050, 0.050, '#8C9CBC', 3.1), (0.034, 0.022, '#B9C6DC', 7.7)):
        ridge = GROUND + off + amp * (0.5 + 0.5 * np.sin(az * 2.3 + sd)) * (0.6 + 0.4 * np.sin(az * 5.1 + sd * 2))
        m = sstep(0.006, -0.006, ey - ridge)
        lit = 0.92 + 0.14 * sstep(-0.05, 0.0, ey - ridge)
        sky = comp(sky, C(col)[None, None, :] * lit[..., None], m)
    img = sky
    best = np.full((n, n), 1e8, F)
    # the snow
    tg = (GROUND - o[1]) / np.where(np.abs(d[1]) < 1e-6, -1e-6, d[1])
    gx, gz = o[0] + d[0] * tg, o[2] + d[2] * tg
    okg = (tg > 0) & (gx * gx + gz * gz + GROUND ** 2 < 1.0) & inside
    nm = fbm(1024, 1024, 9, 5, 7001)
    soft = blur(fbm(1024, 1024, 7, 3, 7002), 9)
    sx, sz = np.clip((gx + 1) * 512, 0, 1023).astype(F), np.clip((gz + 1) * 512, 0, 1023).astype(F)
    gnx, gny = cv2.Sobel(soft, cv2.CV_32F, 1, 0, ksize=3), cv2.Sobel(soft, cv2.CV_32F, 0, 1, ksize=3)
    nx_, nz_ = cv2.remap(gnx, sx, sz, cv2.INTER_LINEAR) * 22, cv2.remap(gny, sx, sz, cv2.INTER_LINEAR) * 22
    ln = np.sqrt(nx_ ** 2 + nz_ ** 2 + 1)
    dif = np.clip((-nx_ * SUN[0] + SUN[1] - nz_ * SUN[2]) / ln, 0, 1)
    sh = np.ones((n, n), F)
    so = (gx, np.full_like(gx, GROUND + 1e-3), gz)
    sd_ = (np.full_like(gx, SUN[0]), np.full_like(gx, SUN[1]), np.full_like(gx, SUN[2]))
    for py in PYRS:
        sh = np.minimum(sh, (hit_pyramid(so, sd_, py)[0] > 1e8).astype(F))
    sh = blur(sh, 1.2 * ss)
    snow = C('#7F9AC4')[None, None, :] * 0.96 + (dif * sh * 1.02)[..., None] * C('#FFE9CB')
    snow = np.clip(snow, 0, 1.06)
    img = comp(img, snow, okg.astype(F))
    best = np.where(okg, tg, best)
    low = (o[1] < GROUND) & inside
    lump = cv2.resize(blur(fbm(512, 512, 26, 3, 7004), 2.0), (n, n), interpolation=cv2.INTER_CUBIC)
    ln_ = normals(lump * 26 * ss, 0.5)
    ld = np.clip(0.55 * np.clip(-0.62 * (u + 0.1) + 0.30 + 0.5 * nz, 0, 1) + 0.50 * lambert(ln_, (-0.6, -0.6, 0.5)), 0, 1)
    pressed = C('#6F8BB8')[None, None, :] + ld[..., None] * np.array([0.62, 0.50, 0.36], F)
    img = comp(img, np.clip(pressed, 0, 1.04), low.astype(F))
    best = np.where(low, 0.0, best)
    # the pyramids: courses of blocks with snow lying along them
    r = rng(7003)
    for k, py in enumerate(PYRS):
        t, face, al, hh = hit_pyramid(o, d, py)
        m = (t < best) & inside
        if not m.any():
            continue
        nrm = face_normal(py, face)
        nc, cap = py[5], py[6]
        c_ = hh * nc
        row = np.floor(c_)
        fr = c_ - row
        jit = np.array(r.random(nc + 2), F)[np.clip(row, 0, nc + 1).astype(int)]
        edge = 1 - hh
        blk = al * 11 * py[2] / 0.3 + jit * 3 + face * 1.7
        bi = np.floor(blk)
        bf = blk - bi
        tone = np.sin((bi * 12.9898 + row * 78.233 + face * 3.1)) * 43758.5453
        tone = tone - np.floor(tone)
        joint = np.maximum(np.exp(-((bf) / 0.07) ** 2) + np.exp(-((1 - bf) / 0.07) ** 2), 0) * 0.5
        dif = np.clip(nrm[..., 0] * SUN[0] + nrm[..., 1] * SUN[1] + nrm[..., 2] * SUN[2], 0, 1)
        p = (o[0] + d[0] * t, o[1] + d[1] * t, o[2] + d[2] * t)
        sh = np.ones((n, n), F)
        for j, q in enumerate(PYRS):
            if j != k:
                sh = np.minimum(sh, (hit_pyramid((p[0] + nrm[..., 0] * 2e-3, p[1] + 2e-3, p[2] + nrm[..., 2] * 2e-3), sd_, q)[0] > 1e8).astype(F))
        sh = blur(sh, 1.0 * ss)
        stone = C('#D9AE74')[None, None, :] * (0.86 + 0.28 * tone)[..., None]
        ledge = sstep(0.74, 0.98, fr) * (hh < 1 - cap)
        under = sstep(0.16, 0.0, fr) * (hh < 1 - cap)
        lum = 0.36 + 1.02 * dif * sh
        col = stone * lum[..., None] * (1 - 0.30 * joint * (hh < 1 - cap))[..., None] * (1 - 0.34 * under)[..., None]
        col = col * (np.array([0.90, 0.96, 1.16], F) * (1 - dif * sh)[..., None] + np.array([1.06, 1.0, 0.92], F) * (dif * sh)[..., None])
        # snow: on every ledge, drifted thicker low down and in patches
        f1 = cv2.remap(nm, np.clip((al * 0.5 + 0.5) * 520 + face * 130 + k * 60, 0, 1023).astype(F), np.clip((1 - hh) * 420 + k * 90, 0, 1023).astype(F), cv2.INTER_LINEAR)
        f2 = cv2.remap(fbm(1024, 1024, 60, 3, 7005 + k), np.clip((al * 0.5 + 0.5) * 900, 0, 1023).astype(F), np.clip((1 - hh) * 900, 0, 1023).astype(F), cv2.INTER_LINEAR)
        drift = sstep(0.50, 0.60, f1 * 0.62 + f2 * 0.38 + 0.10 * ledge + 0.12 * (1 - hh) ** 3 - 0.02)
        sn = np.clip(np.maximum(drift * 0.92, ledge * sstep(0.30, 0.52, f2 + 0.10) * 0.95), 0, 1)
        if cap:
            sn = np.maximum(sn, sstep(1 - cap - 0.02, 1 - cap + 0.015, hh + 0.05 * (f2 - 0.5)))
        snc = C('#86A0CA')[None, None, :] * 0.92 + (dif * sh * 0.86)[..., None] * C('#FFE7C6')
        col = comp(col, np.clip(snc, 0, 1.05), sn)
        # soft sky light along the edge that faces away
        img = np.where(m[..., None], col, img)
        best = np.where(m, t, best)
    # distance haze, stronger low down
    haze = np.clip((best - 0.9) / 1.5, 0, 1) * (best < 1e7)
    img = comp(img, np.zeros_like(img) + C('#C9B6BC'), haze * 0.22)
    return img, inside


def palm_tree(img, x, y, h, lean, seed, snow=1.0, dim=1.0):
    """A little date palm with snow lying on its fronds."""
    r = rng(seed)
    path = bez((x, y), (x + lean * 0.2, y - h * 0.5), (x + lean, y - h), 30)
    tr = M(lambda d, s: [line(d, s, path[i:i + 2], 7.2 - 2.6 * i / 29) for i in range(29)], 4)
    X, Y = grid(H, W)
    sid = np.clip((X - np.interp(Y, [p[1] for p in path][::-1], [p[0] for p in path][::-1])) / 4.0, -1, 1)
    ring = 0.82 + 0.18 * np.sin(Y * 1.45)
    col = C('#7A5336')[None, None, :] * ((0.98 - 0.42 * sid) * ring * dim)[..., None]
    img = comp(img, np.clip(col, 0, 1), tr)
    tx, ty = path[-1]
    fr = []
    for i in range(13):
        a = np.pi * (-0.08 + 1.16 * i / 12) + r.normal(0, 0.05)
        L = h * (0.50 + 0.10 * r.random())
        ex, ey = tx + L * np.cos(a) * 0.98, ty - L * np.sin(a) * 0.62 + L * 0.30
        mx, my = tx + L * 0.52 * np.cos(a), ty - L * (0.34 + 0.42 * np.sin(a))
        fr.append((bez((tx, ty), (mx, my), (ex, ey), 22), a))
    order = sorted(range(13), key=lambda i: np.sin(fr[i][1]))

    def leaves(d, s, rr, up):
        for i in order:
            pts, a = fr[i]
            for j in range(2, 22):
                t = j / 21
                (x0, y0), (x1, y1) = pts[j - 1], pts[j]
                tt = np.arctan2(y1 - y0, x1 - x0)
                ln = h * 0.145 * np.sin(np.pi * min(1, t * 0.86 + 0.14)) ** 0.7
                for sg in (-1, 1):
                    q = tt + sg * (0.78 - 0.25 * t) + rr.normal(0, 0.05)
                    qx, qy = x1 + ln * np.cos(q), y1 + ln * np.sin(q) + ln * 0.22
                    if up:
                        if rr.random() < 0.50 * snow and np.sin(a) > -0.4:
                            g = int(220 + 35 * rr.random())
                            d.line(P([(x1, y1 - 1.0), (x1 + (qx - x1) * 0.72, y1 - 1.2 + (qy - y1) * 0.60)], s), fill=(g, g, 255, 235), width=max(1, int(1.7 * s)))
                    else:
                        g = 0.55 + 0.45 * (np.sin(a) * 0.5 + 0.5) + rr.normal(0, 0.05)
                        c = C('#4C7A4E') * g * dim
                        d.line(P([(x1, y1), (qx, qy)], s), fill=tuple(int(255 * v) for v in np.clip(c, 0, 1)) + (255,), width=max(1, int(1.9 * s)))
    rgb, a = rgba(lambda d, s: leaves(d, s, rng(seed + 1), False), 4)
    img = comp(img, rgb, a)
    rgb, a = rgba(lambda d, s: leaves(d, s, rng(seed + 1), True), 4)
    return comp(img, rgb * np.array([0.97, 0.985, 1.0], F), a * 0.92)


CAMEL = {
    'body': [(-95, 150), (-112, 182), (-102, 216), (-74, 244), (-42, 266), (-8, 298), (22, 304), (56, 284), (92, 254), (116, 240), (128, 216), (125, 182), (104, 150), (62, 146), (0, 140), (-58, 145)],
    'neck': [(-66, 250), (-98, 236), (-126, 232), (-148, 246), (-162, 274), (-170, 304), (-186, 306), (-196, 290), (-190, 252), (-178, 214), (-156, 184), (-122, 164), (-92, 158), (-72, 190)],
    'head': [(-164, 316), (-180, 325), (-202, 319), (-224, 307), (-238, 296), (-241, 286), (-231, 279), (-214, 280), (-200, 284), (-186, 286), (-170, 294)],
    'ear': [(-170, 316), (-163, 331), (-156, 329), (-160, 312)],
    'eye': (-199, 308),
    'legs': [
        ([(-90, 168), (-91, 128), (-93, 84), (-92, 40), (-90, 14), (-92, 5)], [17, 14, 10, 7, 6.5, 8]),
        ([(-62, 162), (-58, 122), (-52, 82), (-46, 40), (-42, 14), (-42, 5)], [15, 12, 9.5, 6.5, 6, 7.5]),
        ([(108, 186), (100, 140), (108, 104), (114, 78), (108, 40), (104, 14), (100, 5)], [22, 16, 11, 9.5, 7, 6.5, 8]),
        ([(84, 168), (70, 130), (72, 100), (74, 76), (64, 40), (58, 14), (54, 5)], [18, 13, 10, 8.5, 6.5, 6, 7.5]),
    ],
    'feet': [(-95, 5, 15), (-45, 5, 13), (97, 5, 14), (51, 5, 12)],
    'tail': [(126, 214), (134, 188), (136, 160), (133, 142)],
}


def shade_soft(img, m, base, light, width, rim=None, k=0.80, amb=0.42, tex=0.0, seed=1):
    """Fill a small shape as if it were rounded: light on one side, cooler shade on the other."""
    dt = cv2.distanceTransform((m > 0.5).astype(np.uint8), cv2.DIST_L2, 5).astype(F)
    t = np.clip(dt / width, 0, 1)
    h = width * np.sqrt(np.clip(1 - (1 - t) ** 2, 0, 1))
    if tex:
        h = h + tex * (fbm(H, W, 420, 2, seed) - 0.5)
    n = normals(blur(h, 1.0), 0.17)
    dd = np.clip((n * unit3(light)).sum(2), 0, 1)
    rgb = C(base)[None, None, :] * (amb + k * dd)[..., None] * (np.array([0.90, 0.96, 1.14], F) * (1 - dd)[..., None] + np.array([1.05, 1.0, 0.93], F) * dd[..., None])
    if rim:
        rgb = rgb + ((1 - np.clip(n[..., 2], 0, 1)) ** 1.5 * 0.55)[..., None] * C(rim)[None, None, :]
    return comp(img, np.clip(rgb, 0, 1.1), m)


def camel_in_scarf(img, ox, gy, k):
    """A camel out for a walk in the snow, with a red scarf and a striped saddle cloth."""
    from designs_j import Xf, limb
    T = Xf(ox, gy, k)
    L = (-0.62, -0.62, 0.55)
    far, near = (1, 3), (0, 2)
    img = shadow(img, M(lambda d, s: ellipse(d, s, ox + 6, gy + 1, 118 * k, 9 * k, fill=255)), 8, 2, 4, 0.34, (0.16, 0.22, 0.42))
    legs = lambda which: M(lambda d, s: [limb(d, s, T, *CAMEL['legs'][i]) for i in which] + [ellipse(d, s, *T(CAMEL['feet'][i][0], 5), CAMEL['feet'][i][2] * k, 4.6 * k, fill=255) for i in which], 4)
    img = shade_soft(img, legs(far), '#8E6440', L, 5, k=0.5, amb=0.45)
    img = shade_soft(img, legs(near), '#C08D58', L, 5)
    tail = M(lambda d, s: (line(d, s, [T(*q) for q in crspline(CAMEL['tail'], 10, closed=False)], 4.6 * k), ellipse(d, s, *T(133, 138), 5 * k, 10 * k, fill=255)), 4)
    img = shade_soft(img, tail, '#8A5F3A', L, 3)
    part = lambda nm: M(lambda d, s: d.polygon(P([T(*q) for q in crspline(CAMEL[nm], 12)], s), fill=255), 4)
    img = shade_soft(img, np.maximum(part('body'), part('neck')), '#C99660', L, 15, tex=0.9, seed=7101)
    img = shade_soft(img, np.maximum(part('head'), part('ear')), '#D2A26C', L, 8)
    ex, ey = T(*CAMEL['eye'])
    img = paint(img, M(lambda d, s: ellipse(d, s, ex, ey, 3.0 * k + 0.6, 3.4 * k + 0.6, fill=255), 4), '#2A1A12')
    img = paint(img, M(lambda d, s: line(d, s, [T(-238, 285), T(-222, 284), T(-210, 288)], 0.9), 4), '#6E4628', 0.8)
    # saddle cloth over the hump
    cl = [(-40, 268), (-8, 301), (22, 307), (52, 288), (64, 250), (58, 204), (20, 196), (-24, 200), (-46, 222)]
    cm = M(lambda d, s: d.polygon(P([T(*q) for q in crspline(cl, 10)], s), fill=255), 4)
    img = shade_soft(img, cm, '#B3202E', L, 14)
    Y = grid(H, W)[1]
    fy = (gy - Y) / k
    for lo, hi, c in ((206, 212, '#F0C659'), (219, 228, '#1E6A73'), (235, 241, '#F0C659')):
        img = paint(img, cm * sstep(lo - 2, lo + 1, fy) * sstep(hi + 2, hi - 1, fy), c, 0.86)
    img = paint(img, M(lambda d, s: [line(d, s, [T(x, 203 + 0.004 * (x - 8) ** 2), T(x + 1, 190 + 0.004 * (x - 8) ** 2)], 1.3) for x in range(-40, 62, 9)], 4), '#F0C659', 0.95)
    # the scarf
    sc = M(lambda d, s: d.polygon(P([T(*q) for q in crspline([(-143, 250), (-150, 268), (-172, 276), (-194, 268), (-194, 246), (-184, 232), (-162, 232)], 8)], s), fill=255), 4)
    tl = M(lambda d, s: (d.polygon(P([T(-176, 240), T(-158, 240), T(-146, 176), T(-170, 170)], s), fill=255), d.polygon(P([T(-160, 244), T(-144, 238), T(-118, 186), T(-138, 176)], s), fill=255)), 4)
    img = shade_soft(img, tl, '#B81F2E', L, 5)
    img = shade_soft(img, sc, '#D62A38', L, 8)
    img = paint(img, np.maximum(tl, sc) * (np.sin((grid(H, W)[0] * 0.5 + Y) * 1.55) > 0.72), '#FBEBDD', 0.75)
    # a little snow on the hump and the head
    cap = M(lambda d, s: (d.polygon(P([T(*q) for q in crspline([(-16, 297), (-6, 306), (20, 311), (40, 303), (48, 291), (24, 298)], 8)], s), fill=255), ellipse(d, s, *T(-184, 326), 9 * k, 3.2 * k, fill=255)), 4)
    return paint(img, cap, '#F4F6FF', 0.95)


def lathe(cx, prof, tilt, ss=2):
    """A turned piece on a vertical axis seen from a little above: prof = [(y, r), ...] top to bottom, tilt = sine of the
    viewing angle. Returns (at ss x the card) mask, normals, angle round the axis and height on the axis."""
    ys = np.array([p[0] for p in prof], F)
    rs = np.array([p[1] for p in prof], F)
    tb = np.arange(ys[0], ys[-1], 0.25, dtype=F)
    k = cv2.getGaussianKernel(13, 2.0).ravel().astype(F)
    rb = np.convolve(np.pad(np.interp(tb, ys, rs).astype(F), 6, mode='edge'), k, 'valid')
    drb = np.gradient(rb, 0.25)
    y0, y1 = int(ys[0]) - 4, int(min(H, ys[-1] + tilt * rs.max() + 6))
    yy, xx = np.mgrid[y0 * ss:y1 * ss, 0:W * ss].astype(F)
    py, px = (yy + 0.5) / ss, (xx + 0.5) / ss - cx
    rad = lambda q: np.interp(q, tb, rb).astype(F)
    yo = py.copy()
    for _ in range(18):
        yo = 0.45 * yo + 0.55 * (py - tilt * np.sqrt(np.clip(rad(yo) ** 2 - px * px, 0, None)))
    r = rad(yo)
    m = np.clip((r - np.abs(px)) * ss * 0.5 + 0.5, 0, 1) * np.clip((yo - ys[0]) * ss + 0.5, 0, 1) * np.clip((ys[-1] - yo) * ss + 0.5, 0, 1)
    th = np.arcsin(np.clip(px / np.maximum(r, 1e-3), -1, 1))
    dr = np.interp(yo, tb, drb).astype(F)
    cp = np.sqrt(1 - tilt * tilt)
    ny, nz = -dr, np.cos(th)
    n = np.dstack([np.sin(th), ny * cp + nz * tilt, -ny * tilt + nz * cp]).astype(F)
    n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-6)
    return (y0, y1), m, n, th, yo


def down2(a):
    """A layer worked out at twice the card's size, brought down to it."""
    if a.ndim == 2:
        return cv2.resize(a.astype(F), (W, H), interpolation=cv2.INTER_AREA)
    return np.dstack([cv2.resize(a[..., i].astype(F), (W, H), interpolation=cv2.INTER_AREA) for i in range(a.shape[2])])


def box_light(r, c, w, h, soft=0.06):
    """A softbox seen in direction r: c = where it stands, w, h = half its size at unit distance."""
    c = unit3(c)
    a = np.cross(np.array([0, 1, 0], F), c)
    a = a / np.linalg.norm(a)
    b = np.cross(c, a)
    f = r[..., 0] * c[0] + r[..., 1] * c[1] + r[..., 2] * c[2]
    p = (r[..., 0] * a[0] + r[..., 1] * a[1] + r[..., 2] * a[2]) / np.maximum(f, 1e-3)
    q = (r[..., 0] * b[0] + r[..., 1] * b[1] + r[..., 2] * b[2]) / np.maximum(f, 1e-3)
    return sstep(w + soft, w - soft, np.abs(p)) * sstep(h + soft, h - soft, np.abs(q)) * (f > 0.02), p, q


def mirror(n):
    """Where a mirror facing n sends the line of sight (x right, y down, z toward the viewer)."""
    return np.dstack([2 * n[..., 2] * n[..., 0], 2 * n[..., 2] * n[..., 1], 2 * n[..., 2] ** 2 - 1])


def cosy_room(r, seed, k_lamps=1.0):
    """The room round the globe as polished things reflect it: a window, dark walls, strings of small warm lamps."""
    up = -r[..., 1]
    e = (C('#2A1710')[None, None, :] * (0.55 + 0.75 * sstep(-0.6, 1.0, up))[..., None]).astype(F)
    win, p, q = box_light(r, (-0.62, -0.60, 0.50), 0.36, 0.46, 0.03)
    bars = np.maximum(np.exp(-(p / 0.028) ** 2), np.exp(-(q / 0.028) ** 2))
    e = e + (win * (1 - 0.85 * bars) * 2.6)[..., None] * np.array([0.92, 0.97, 1.08], F)
    side, _, _ = box_light(r, (0.92, -0.10, 0.25), 0.10, 0.75, 0.08)
    e = e + (side * 0.85)[..., None] * C('#FFC98A')
    low = np.clip(r[..., 1], 0, 1) ** 2
    e = e + (low * 0.30)[..., None] * C('#C77A3A')
    rr = rng(seed)
    for _ in range(46):
        a = rr.uniform(0, 6.283)
        t = rr.uniform(0.35, 1.0)
        z = rr.uniform(-0.75, 0.15)
        d_ = np.array([np.sin(a) * np.sqrt(1 - z * z), rr.uniform(-0.6, 0.45), z], F)
        d_ /= np.linalg.norm(d_)
        c_ = r[..., 0] * d_[0] + r[..., 1] * d_[1] + r[..., 2] * d_[2]
        e = e + (np.exp((c_ - 1) / 0.0022) * 2.4 * t * k_lamps)[..., None] * C(['#FFC15E', '#FFD894', '#FF9B45'][int(rr.integers(0, 3))])
    return e


def sphere_at(cx, cy, R):
    X, Y = grid(H, W)
    x, y = (X - cx) / R, (Y - cy) / R
    q = x * x + y * y
    nz = np.sqrt(np.clip(1 - q, 0, 1))
    return np.dstack([x, y, nz]), np.clip((1 - np.sqrt(q)) * R + 0.5, 0, 1)


def bauble(img, cx, cy, R, kind, seed, ang=0.0):
    """A glass bauble with its brass cap; gold is mirror-bright, red is lacquer, frost is matt with gold bands."""
    n, m = sphere_at(cx, cy, R)
    img = shadow(img, M(lambda d, s: ellipse(d, s, cx + R * 0.16, cy + R * 0.86, R * 0.98, R * 0.30, fill=255)), 4, 4, 9, 0.62, (0.03, 0.01, 0.0))
    r = mirror(n)
    e = cosy_room(r, seed)
    fr = 0.05 + 0.95 * (1 - n[..., 2]) ** 5
    dif = np.clip((n * unit3((-0.55, -0.62, 0.56))).sum(2), 0, 1)
    if kind == 'gold':
        tint = C('#F2B544') * 1.02
        sky_, _, _ = box_light(r, (-0.15, -0.95, 0.28), 0.95, 0.55, 0.5)
        rgb = (e + (0.10 + 0.62 * sky_)[..., None]) * tint[None, None, :] * 1.10 + (0.16 + 0.62 * dif ** 1.3)[..., None] * C('#D8962B')
        rgb = rgb * (1 - fr)[..., None] + e * fr[..., None]
    elif kind == 'red':
        rgb = C('#A5101E')[None, None, :] * (0.20 + 0.95 * dif)[..., None] + e * (0.07 + 0.55 * fr)[..., None] + (np.clip(dif, 0, 1) ** 30 * 0.16)[..., None]
    else:
        rgb = C('#EFE6D6')[None, None, :] * (0.34 + 0.72 * dif)[..., None] * (np.array([0.92, 0.95, 1.08], F) * (1 - dif)[..., None] + dif[..., None]) + e * (0.03 + 0.16 * fr)[..., None]
        X, Y = grid(H, W)
        ca, sa = np.cos(ang), np.sin(ang)
        v = ((X - cx) * -sa + (Y - cy) * ca) / R
        uu = ((X - cx) * ca + (Y - cy) * sa) / R
        lon = np.arctan2(uu, n[..., 2])
        cell = ((lon * 4.4) % 1.0 - 0.5) * 0.46
        pat = np.clip(sstep(0.034, 0.018, np.abs(np.abs(v) - 0.30)) + sstep(0.020, 0.010, np.abs(np.abs(v) - 0.40)) + sstep(0.145, 0.120, np.abs(cell) * 1.15 + np.abs(v)) * (1 - sstep(0.075, 0.055, np.abs(cell) * 1.15 + np.abs(v))), 0, 1)
        rgb = comp(rgb, e * C('#F2B544') * 1.2 + (0.12 + 0.5 * dif)[..., None] * C('#C88A2C'), pat)
    ao = 1 - 0.45 * np.clip(n[..., 1], 0, 1) ** 3
    img = comp(img, np.clip(rgb * ao[..., None], 0, 1.3), m)
    # cap and loop
    ca, sa = np.sin(ang), -np.cos(ang)
    hx, hy = cx + ca * R * 0.99, cy + sa * R * 0.99
    tx, ty = -sa, ca
    w_, h_ = R * 0.17, R * 0.17
    cap = M(lambda d, s: d.polygon(P([(hx - tx * w_, hy - ty * w_), (hx + tx * w_, hy + ty * w_), (hx + tx * w_ + ca * h_, hy + ty * w_ + sa * h_), (hx - tx * w_ + ca * h_, hy - ty * w_ + sa * h_)], s), fill=255))
    X, Y = grid(H, W)
    q = np.clip(((X - hx) * tx + (Y - hy) * ty) / w_, -1, 1)
    rib = 0.86 + 0.14 * np.cos(q * 24)
    cn = np.dstack([tx * q, ty * q, np.sqrt(np.clip(1 - q * q, 0, 1))])
    img = comp(img, metal_shade(cn, GOLD, unit3((-0.5, -0.55, 0.67)), amb=0.20, k=0.62, env=0.2, sp=0.7, pw=30) * rib[..., None], cap)
    lp = M(lambda d, s: d.ellipse([(hx + ca * h_ * 1.75 - R * 0.10) * s, (hy + sa * h_ * 1.75 - R * 0.10) * s, (hx + ca * h_ * 1.75 + R * 0.10) * s, (hy + sa * h_ * 1.75 + R * 0.10) * s], outline=255, width=max(1, int(2.4 * s))))
    return paint(img, lp, '#E2B65A')


def fir(img, branches, seed, dark='#0B2114', light='#6C9A58', frost=0.07, sh=0.5, dim=1.0):
    """Sprigs of fir: branches = [(p0, p1, p2, needle length), ...], side shoots grow on their own."""
    r = rng(seed)
    shoots = []
    for p0, p1, p2, L in branches:
        main = bez(p0, p1, p2, 60)
        shoots.append((main, L))
        sgn = 1
        for i in range(7, 55, 6):
            x0, y0 = main[i]
            t = np.arctan2(main[i + 1][1] - main[i - 1][1], main[i + 1][0] - main[i - 1][0])
            ln = np.hypot(p2[0] - p0[0], p2[1] - p0[1]) * (0.44 - 0.30 * i / 60) * r.uniform(0.85, 1.15)
            a = t + sgn * r.uniform(0.62, 0.86)
            sgn = -sgn
            ex, ey = x0 + ln * np.cos(a), y0 + ln * np.sin(a)
            b = a - sgn * 0.22
            shoots.append((bez((x0, y0), (x0 + ln * 0.5 * np.cos(b), y0 + ln * 0.5 * np.sin(b)), (ex, ey), 36), L * 0.86))
    needles = []
    for pts, L in shoots:
        n = len(pts)
        seg = np.hypot(np.diff([p[0] for p in pts]), np.diff([p[1] for p in pts])).sum()
        for j in range(int(seg * 2.3)):
            t = r.random()
            f = t * (n - 1.001)
            i = int(f)
            x = pts[i][0] + (pts[i + 1][0] - pts[i][0]) * (f - i)
            y = pts[i][1] + (pts[i + 1][1] - pts[i][1]) * (f - i)
            a = np.arctan2(pts[i + 1][1] - pts[i][1], pts[i + 1][0] - pts[i][0])
            sg = 1 if r.random() < 0.5 else -1
            lift = r.random()                                       # 0 = lies at the side, 1 = points at us
            q = a + sg * (1.02 - 0.46 * t) * (1 - 0.70 * lift) + r.normal(0, 0.07)
            ln = L * (0.72 + 0.28 * r.random()) * (1 - 0.40 * t ** 2) * (1 - 0.30 * lift)
            needles.append((lift + r.normal(0, 0.15), x, y, q, ln, sg))
    needles.sort(key=lambda v: v[0])
    cd, cl = C(dark), C(light)

    def fn(d, s):
        for pts, L in shoots:
            d.line(P(pts, s), fill=tuple(int(255 * v) for v in C('#4A2F1C') * dim) + (255,), width=max(2, int(3.4 * s)))
        for lift, x, y, q, ln, sg in needles:
            facing = 0.5 - 0.5 * np.sin(q + 0.75)                   # needles turned to the upper left catch the light
            g = np.clip(0.10 + 0.62 * np.clip(lift, 0, 1) * facing + 0.26 * facing + r.normal(0, 0.07), 0, 1)
            c = cd * (1 - g) + cl * g
            if r.random() < frost:
                c = c * 0.35 + C('#D5E6DA') * 0.65
            c = np.clip(c * dim, 0, 1)
            mx, my = x + ln * 0.55 * np.cos(q - 0.05 * sg), y + ln * 0.55 * np.sin(q - 0.05 * sg)
            ex, ey = x + ln * np.cos(q), y + ln * np.sin(q) + ln * 0.03
            d.line(P([(x, y), (mx, my), (ex, ey)], s), fill=tuple(int(255 * v) for v in c) + (255,), width=max(1, int(round(1.35 * s))))
    rgb, a = rgba(fn, 3)
    if sh:
        img = shadow(img, a, 7, 13, 9, sh, (0.02, 0.01, 0.0))
    return comp(img, rgb, a)


def berries(img, pts, R, seed):
    """Little red berries, glossy, in a cluster."""
    r = rng(seed)
    for x, y in pts:
        q = R * r.uniform(0.86, 1.12)
        n, m = sphere_at(x, y, q)
        dif = np.clip((n * unit3((-0.5, -0.65, 0.57))).sum(2), 0, 1)
        rgb = C('#B4121F')[None, None, :] * (0.26 + 0.92 * dif)[..., None] + (np.exp(-((n[..., 0] + 0.36) ** 2 + (n[..., 1] + 0.42) ** 2) / 0.030) * 0.85)[..., None] + ((1 - n[..., 2]) ** 3 * 0.16)[..., None] * C('#FFB98A')
        img = shadow(img, m, 3, 5, 4, 0.5, (0.03, 0.01, 0.0))
        img = comp(img, np.clip(rgb, 0, 1.1), m)
        img = paint(img, M(lambda d, s: ellipse(d, s, x + q * 0.30, y + q * 0.42, q * 0.13, q * 0.12, fill=255)), '#3A0A0C', 0.8)
    return img


def lotus_strip(h, per):
    """One repeat of a lotus-and-bud frieze as a height mask, h px tall, per px wide."""
    from PIL import Image, ImageDraw
    s = 4
    im = Image.new('L', (per * s, h * s), 0)
    d = ImageDraw.Draw(im)
    q = lambda pts: [(x * s, y * s) for x, y in pts]
    c, b = per / 2, h - 13
    petal = lambda cx, cy, a, L, w: [(cx + L * t * np.sin(a) + w * np.sin(np.pi * t) ** 0.8 * sg * np.cos(a), cy - L * t * np.cos(a) + w * np.sin(np.pi * t) ** 0.8 * sg * np.sin(a)) for sg, rr in ((-1, np.linspace(0, 1, 14)), (1, np.linspace(1, 0, 14))) for t in rr]
    for a, L, w in ((-0.98, 23, 4.2), (0.98, 23, 4.2), (-0.50, 27, 4.8), (0.50, 27, 4.8), (0, 30, 5.2)):
        d.polygon(q(petal(c, b, a, L, w)), fill=255)
        d.line(q([(c, b), (c + L * 0.8 * np.sin(a), b - L * 0.8 * np.cos(a))]), fill=90, width=s)
    for x in (0, per):
        d.polygon(q(petal(x, b, 0, 22, 5.0)), fill=255)
    for x0, x1 in ((0, c), (c, per)):
        pts = [(x0 + (x1 - x0) * t, b + 6 * np.sin(np.pi * t)) for t in np.linspace(0, 1, 16)]
        d.line(q(pts), fill=255, width=int(2.4 * s))
    for y in (4, h - 4):
        d.line(q([(0, y), (per, y)]), fill=255, width=int(2.0 * s))
    for i in range(6):
        ellipse(d, s, per * (i + 0.5) / 6, 8.6, 1.5, 1.5, fill=255)
    return np.asarray(im.resize((per * 2, h * 2), Image.LANCZOS)).astype(F) / 255


def d_snowglobe():
    X, Y = grid(H, W)
    L = unit3((-0.52, -0.60, 0.60))
    # ---- the room behind: a lit tree out of focus on either side, dark between
    bg = vgrad([(0, '160B08'), (0.35, '29140C'), (0.62, '3A1E11'), (1, '2A140B')], 0, 1180)
    bg = bg * (0.88 + 0.24 * fbm(H, W, 4, 3, 7301))[..., None]
    for cx, w in ((20, 250), (880, 250)):
        tree = np.exp(-((X - cx) / (w * (0.45 + 0.55 * np.clip(Y / 1150, 0, 1)))) ** 2)
        bg = comp(bg, np.zeros_like(bg) + C('#14301F'), tree * 0.72)
    side = lambda r: ((r.normal(90, 120) if r.random() < 0.5 else r.normal(810, 120)), r.uniform(-10, 1130))
    allover = lambda r: (r.uniform(0, W), r.uniform(0, 1100))
    gold = ['#FFB84A', '#FFC766', '#FF9F3D', '#FFD58A']
    bg = bg + lights_out_of_focus(112, 7302, gold, side, (12, 34), 1.10)
    bg = bg + lights_out_of_focus(22, 7303, ['#F0402F', '#F0402F', '#FFC24E'], side, (12, 26), 1.0)
    bg = bg + lights_out_of_focus(26, 7304, gold, allover, (20, 52), 0.22)
    # ---- the table: dark varnished boards
    ty = 1118
    tab = np.zeros((H, W, 3), F)
    gr = fbm(H, W, 170, 3, 7310)
    gr = cv2.resize(gr[:, 400:470], (W, H), interpolation=cv2.INTER_CUBIC)
    wood = ramp(np.clip(0.16 + 0.62 * norm01(gr) + 0.16 * (fbm(H, W, 5, 3, 7311) - 0.5), 0, 1), [(0, hexc('1E0E08')), (0.45, hexc('3F2012')), (0.8, hexc('5F341C')), (1, hexc('7C4A2A'))])
    tab = wood * (0.70 + 0.55 * np.exp(-((X - 300) / 420) ** 2) * sstep(ty, 1500, Y))[..., None]
    for yb in (1166, 1230, 1318, 1432, 1582):
        tab = tab * (1 - 0.62 * np.exp(-((Y - yb) / 1.7) ** 2) + 0.16 * np.exp(-((Y - yb - 3) / 1.5) ** 2))[..., None]
    mir = cv2.remap(bg.astype(F), X, np.clip(2 * ty - Y, 0, H - 1).astype(F), cv2.INTER_LINEAR)
    mir = np.dstack([blur_xy(mir[..., i], 10, 34) for i in range(3)])
    tab = tab + mir * (0.34 * np.exp(-(Y - ty) / 260))[..., None]
    img = comp(bg, tab, sstep(ty - 12, ty + 12, Y))
    # ---- fir behind the stand, a little soft
    back = fir(img, [((60, 1330), (150, 1230), (286, 1196), 36), ((850, 1330), (756, 1236), (622, 1204), 36)], 7320, frost=0.08, sh=0.4, dim=0.72)
    k = sstep(1060, 1110, Y)
    img = comp(img, np.dstack([blur(back[..., i], 1.6) for i in range(3)]), k)
    room = img.copy()
    # ---- what the globe holds
    rgb, ins = snowy_giza(2)
    n = int(round(2 * GR))
    rgb = cv2.resize(rgb.astype(F), (n, n), interpolation=cv2.INTER_AREA)
    x0, y0 = int(GX - GR), int(GY - GR)
    inner = np.zeros((H, W, 3), F)
    inner[y0:y0 + n, x0:x0 + n] = rgb
    inner = palm_tree(inner, 232, 945, 100, -13, 7201)
    inner = palm_tree(inner, 668, 952, 82, 11, 7202)
    inner = camel_in_scarf(inner, 468, 964, 0.285)
    r = rng(7330)
    fl = np.zeros((H, W), F)
    for _ in range(330):
        a, q = r.uniform(0, 6.283), np.sqrt(r.random()) * 0.97
        x, y = GX + GR * q * np.cos(a), GY + GR * q * np.sin(a)
        if y > 985:
            continue
        sz = 0.9 + 2.5 * r.random() ** 2.2
        calm = 1 - 0.50 * np.exp(-((x - 450) / 210) ** 4) * (380 < y < 800)
        xi, yi, w_ = int(x), int(y), int(sz * 3 + 3)
        s_ = (slice(max(0, yi - w_), yi + w_), slice(max(0, xi - w_), xi + w_))
        d = np.hypot(X[s_] - x, Y[s_] - y)
        soft = 0.6 + (1.6 if r.random() < 0.22 else 0.35)
        fl[s_] = np.maximum(fl[s_], np.clip((sz - d) / soft + 0.5, 0, 1) * r.uniform(0.45, 1.0) * calm)
    inner = comp(inner, np.zeros_like(inner) + C('#FFFDF8'), fl * 0.92)
    # ---- the glass
    nx, ny = (X - GX) / GR, (Y - GY) / GR
    q = np.sqrt(nx * nx + ny * ny)
    nz = np.sqrt(np.clip(1 - q * q, 0, 1))
    gm = np.clip((1 - q) * GR + 0.5, 0, 1)
    # close to the edge the glass bends in the room behind, upside down
    bx, by = GX - nx * GR * 1.10, GY - ny * GR * 1.10
    bent = cv2.remap(room.astype(F), np.clip(bx, 0, W - 1).astype(F), np.clip(by, 0, 1110).astype(F), cv2.INTER_LINEAR)
    edge = sstep(0.885, 1.0, q)
    inner = comp(inner, bent * 1.15 + C('#1A3257') * 0.20, edge * 0.82)
    inner = inner * (1 - 0.34 * sstep(0.90, 0.97, q) * (1 - sstep(0.975, 1.0, q)))[..., None]
    N = np.dstack([nx, ny, nz])
    fr = 0.03 + 0.97 * (1 - nz) ** 4.2
    refl = cosy_room(mirror(N), 7340, 1.0)
    win_free = np.clip(refl, 0, 1.0)
    inner = inner + (win_free * (fr * 0.85 * sstep(0.62, 0.92, q))[..., None])
    # the window, bent round the shoulder of the glass
    an = np.arctan2(-ny, -nx)                                        # 0 = left, positive = up
    wa, wr = (an - 0.70) / 0.225, (q - 0.893) / 0.043
    pane = sstep(1.03, 0.97, np.abs(wa)) * sstep(1.08, 0.94, np.abs(wr))
    pane = pane * (1 - 0.9 * np.exp(-(wa / 0.055) ** 2)) * (1 - 0.9 * np.exp(-(wr / 0.10) ** 2))
    inner = inner + (blur(pane, 0.9) * (0.40 + 0.16 * wr))[..., None] * np.array([0.90, 0.97, 1.08], F)
    glint = np.exp(-((an + np.pi - 0.72) / 0.20) ** 2) * np.exp(-((q - 0.90) / 0.022) ** 2) + np.exp(-((an - np.pi * 0.92) / 0.16) ** 2) * np.exp(-((q - 0.93) / 0.014) ** 2) * 0.6
    inner = inner + (glint * 0.42)[..., None] * C('#FFE0B0')
    rim = np.exp(-((q - 0.990) * GR / 1.7) ** 2)
    inner = inner + (rim * (0.42 + 0.30 * np.clip(-nx - ny, 0, 1)))[..., None] * C('#FFEBD0')
    halo = np.exp(-np.clip((q - 1) * GR, 0, None) / 38) * (q > 1)
    img = img + (halo * 0.16)[..., None] * C('#FFC07A')
    img = comp(img, np.clip(inner, 0, 1.15), gm)
    # ---- the stand: brass collar, walnut, an engraved brass band, walnut plinth
    prof = [(968, 192), (974, 206), (984, 214), (996, 216), (1006, 208), (1012, 200), (1018, 202), (1036, 196), (1056, 197), (1076, 208), (1090, 228), (1098, 246),
            (1102, 252), (1106, 254), (1162, 257), (1166, 255), (1170, 262), (1180, 276), (1198, 289), (1216, 295), (1232, 293), (1242, 284)]
    (ya, yb), m, N, th, yo = lathe(GX, prof, 0.17)
    brass = np.maximum(sstep(1014, 1011, yo), sstep(1100, 1103, yo) * sstep(1168, 1165, yo))
    per = 58
    strip = lotus_strip(60, per)
    u_ = ((th * 255) % per) * 2
    v_ = (yo - 1104) * 2
    st2 = np.concatenate([strip, strip], 1)
    hmap = blur(st2, 1.1)
    gxs, gys = cv2.Sobel(hmap, cv2.CV_32F, 1, 0, ksize=3), cv2.Sobel(hmap, cv2.CV_32F, 0, 1, ksize=3)
    samp = lambda a: cv2.remap(a, u_.astype(F), v_.astype(F), cv2.INTER_LINEAR, borderValue=0)
    dhx, dhy, hh = samp(gxs), samp(gys), samp(hmap)
    Nb = N.copy()
    Nb[..., 0] -= dhx * 0.55 * np.cos(th)
    Nb[..., 2] += dhx * 0.55 * np.sin(th)
    Nb[..., 1] -= dhy * 0.55
    Nb /= np.maximum(np.linalg.norm(Nb, axis=2, keepdims=True), 1e-6)
    rb = mirror(Nb)
    env = cosy_room(rb, 7350, 0.5)
    met = env * C('#E9B455')[None, None, :] * 0.95 + metal_shade(Nb, BRASS, L, amb=0.12, k=0.60, env=0.16, sp=0.5, pw=34) * 0.62
    met = met * (1 - 0.34 * (1 - hh) * sstep(1103, 1106, yo) * sstep(1165, 1162, yo))[..., None]
    g2 = cv2.resize(norm01(fbm(400, 800, 90, 3, 7351)[:, 100:160]), (800, 400), interpolation=cv2.INTER_CUBIC)
    g3 = fbm(400, 800, 7, 3, 7352)
    tg = np.clip(0.5 * g2 + 0.5 * g3, 0, 1)
    wt = cv2.remap(tg.astype(F), np.clip((th / np.pi + 0.5) * 799, 0, 799).astype(F), np.clip((yo - 960) * 1.35, 0, 399).astype(F), cv2.INTER_LINEAR)
    wcol = ramp(wt, [(0, hexc('1F0D07')), (0.4, hexc('46210F')), (0.65, hexc('6E3A1B')), (1, hexc('935629'))])
    dif = np.clip((N * L).sum(2), 0, 1)
    rw = mirror(N)
    fw = 0.045 + 0.955 * (1 - np.clip(N[..., 2], 0, 1)) ** 5
    walnut = wcol * (0.22 + 1.02 * dif)[..., None] * np.array([1.04, 1.0, 0.95], F) + cosy_room(rw, 7353, 0.6) * (fw * 0.95 + 0.055)[..., None]
    stand = comp(walnut, met, brass)
    # corners between the parts stay dark; the globe shades the collar
    ao = 1 - 0.60 * np.exp(-((yo - 1014) / 5) ** 2) - 0.55 * np.exp(-((yo - 1100) / 4) ** 2) - 0.60 * np.exp(-((yo - 1168.5) / 4) ** 2) - 0.45 * sstep(1226, 1244, yo)
    stand = np.clip(stand * np.clip(ao, 0.15, 1)[..., None], 0, 1.25)
    full = lambda a, z=0.0: np.concatenate([np.full((ya * 2,) + a.shape[1:], z, F), a.astype(F), np.full(((H - yb) * 2,) + a.shape[1:], z, F)], 0)
    al = down2(full(m))
    srgb = down2(full(stand * m[..., None])) / np.maximum(al, 1e-3)[..., None]
    # contact shadow and the stand mirrored in the varnish
    cs = M(lambda d, s: ellipse(d, s, 462, 1250, 312, 56, fill=255))
    img = shadow(img, cs, 10, 12, 16, 0.80, (0.02, 0.01, 0.0))
    fy = 2 * (1243 + 0.17 * np.sqrt(np.clip(290 ** 2 - (X - GX) ** 2, 0, None))) - Y
    ma = cv2.remap(al, X, fy.astype(F), cv2.INTER_LINEAR, borderValue=0) * (Y > 1236)
    mr = cv2.remap(srgb.astype(F), X, fy.astype(F), cv2.INTER_LINEAR)
    mr = np.dstack([blur_xy(mr[..., i], 2, 6) for i in range(3)])
    img = comp(img, mr, blur(ma, 2) * 0.30 * np.exp(-np.clip(Y - 1290, 0, None) / 60))
    img = comp(img, srgb, al)
    # ---- fir, baubles and berries along the front
    img = fir(img, [((-30, 1560), (70, 1410), (262, 1388), 40), ((-20, 1420), (70, 1330), (176, 1326), 36)], 7360)
    img = fir(img, [((930, 1570), (826, 1420), (640, 1396), 40), ((925, 1430), (838, 1340), (736, 1330), 36)], 7361)
    img = bauble(img, 168, 1452, 74, 'gold', 7370, -0.35)
    img = bauble(img, 744, 1462, 80, 'red', 7371, 0.40)
    img = bauble(img, 290, 1512, 46, 'frost', 7372, 0.55)
    img = bauble(img, 628, 1520, 42, 'gold', 7373, -0.50)
    img = fir(img, [((120, 1640), (262, 1560), (420, 1566), 36)], 7362)
    img = fir(img, [((800, 1650), (650, 1584), (486, 1584), 36)], 7363)
    img = berries(img, [(430, 1526), (452, 1540), (462, 1518), (474, 1541), (441, 1553)], 12.5, 7380)
    img = berries(img, [(86, 1372), (104, 1386), (80, 1394)], 11.5, 7381)
    img = berries(img, [(842, 1380), (822, 1394), (846, 1402)], 11.5, 7382)
    # a pinch of snow spilled on the table
    sp = np.zeros((H, W), F)
    r = rng(7390)
    for _ in range(420):
        x, y = 450 + r.normal(0, 190), 1300 + abs(r.normal(0, 62))
        if y > 1592:
            continue
        sz = 0.7 + 1.7 * r.random() ** 2
        xi, yi = int(x), int(y)
        s_ = (slice(max(0, yi - 5), min(H, yi + 5)), slice(max(0, xi - 5), min(W, xi + 5)))
        sp[s_] = np.maximum(sp[s_], np.clip(sz - np.hypot(X[s_] - x, (Y[s_] - y) * 1.5) + 0.5, 0, 1) * r.uniform(0.35, 0.95))
    img = comp(img, np.zeros_like(img) + C('#F3EEE8'), sp * 0.85)
    bloom = np.dstack([blur(np.clip(img[..., i] - 0.80, 0, 1), 12) for i in range(3)])
    img = img + bloom * 0.55
    img = np.clip(img, 0, 1) ** 0.97
    return finish(img, 0.26, 0.012, 7399)


# ------------------------------------------------------------------ Emirati: a ring of liquid gold caught mid-swirl
VX = 2.0                                 # card px per voxel
ZN = 92                                  # voxels from the wall toward the viewer
ZW = 14                                  # the wall sits this many voxels above the back of the box


class Pour:
    """Liquid built from spheres strung along paths, melted together the way surface tension would."""

    def __init__(self):
        self.gw, self.gh = int(W / VX), int(H / VX)
        self.v = np.zeros((self.gh, self.gw, ZN), F)

    def ball(self, x, y, z, r):
        """A sphere at card px x, y and height z above the wall."""
        cx, cy, cz, q = x / VX, y / VX, z / VX + ZW, r / VX
        a0, a1 = int(max(0, cx - q - 2)), int(min(self.gw, cx + q + 3))
        b0, b1 = int(max(0, cy - q - 2)), int(min(self.gh, cy + q + 3))
        c0, c1 = int(max(0, cz - q - 2)), int(min(ZN, cz + q + 3))
        if a1 <= a0 or b1 <= b0 or c1 <= c0:
            return
        yy, xx, zz = np.ogrid[b0:b1, a0:a1, c0:c1]
        d = np.sqrt((xx + 0.5 - cx) ** 2 + (yy + 0.5 - cy) ** 2 + (zz + 0.5 - cz) ** 2)
        s = (slice(b0, b1), slice(a0, a1), slice(c0, c1))
        self.v[s] = np.maximum(self.v[s], np.clip(q - d + 0.5, 0, 1).astype(F))

    def strand(self, pts, rad):
        """pts = [(x, y, z), ...] close together, rad the same length."""
        for (x, y, z), r in zip(pts, rad):
            if r > 1.2:
                self.ball(x, y, z, r)

    def melt(self, s):
        from scipy.ndimage import gaussian_filter
        self.v = gaussian_filter(self.v, s, mode='constant')


def at(v, x, y, z):
    """Trilinear look-up in a volume, x, y, z in voxels."""
    from scipy.ndimage import map_coordinates
    return map_coordinates(v, [y - 0.5, x - 0.5, z - 0.5], order=1, mode='constant', cval=0.0).astype(F)


def gold_studio(r):
    """What polished gold sees in a photographer's studio: one big softbox high on the left, a tall strip on the right,
    a row of lamps behind, a warm floor, and darkness in between, which is what makes it look like metal."""
    up = -r[..., 1]
    e = np.zeros(r.shape, F) + (0.05 + 0.16 * sstep(-0.1, 1.0, up))[..., None]
    key, p, q = box_light(r, (-0.52, -0.72, 0.46), 0.62, 0.40, 0.10)
    e = e + (key * (2.5 + 0.9 * np.clip(q, -1, 1)))[..., None] * np.array([1.0, 0.985, 0.95], F)
    st, _, _ = box_light(r, (0.90, -0.05, 0.42), 0.10, 1.05, 0.05)
    e = e + (st * 1.9)[..., None] * np.array([1.0, 0.97, 0.92], F)
    tp, _, _ = box_light(r, (0.28, -0.95, -0.12), 1.1, 0.12, 0.05)
    e = e + (tp * 1.5)[..., None]
    fl = np.clip(r[..., 1], 0, 1) ** 1.6
    e = e + (fl * 0.42)[..., None] * np.array([1.0, 0.80, 0.58], F)
    lf, _, _ = box_light(r, (-0.95, 0.25, 0.18), 0.16, 0.55, 0.08)
    return e + (lf * 0.9)[..., None] * np.array([1.0, 0.92, 0.82], F)


AU = np.array([1.0, 0.655, 0.235], F)    # gold's own colour at each bounce (linear light)


def filmic(x):
    """Linear light to what the screen shows: bright things roll off to pale gold instead of clipping."""
    x = np.maximum(x, 0) * 0.92
    return np.clip((x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14), 0, 1) ** (1 / 2.2)


def liquid_gold(pour, wall, wall_rgb, seed, ss=2):
    """Light the liquid: mirror reflections with one bounce inside the gold, its shadow and the caustics it throws on the wall."""
    v = pour.v
    mip = v.max(2)
    solid = v > 0.5
    top = ZN - 1 - np.argmax(solid[:, :, ::-1], axis=2)
    hit = solid.any(2)
    # height of the surface between two voxels
    ii, jj = np.nonzero(hit)
    k = top[ii, jj]
    a, b = v[ii, jj, k], v[ii, jj, np.minimum(k + 1, ZN - 1)]
    z0 = np.zeros(mip.shape, F)
    z0[ii, jj] = k + 0.5 + np.clip((a - 0.5) / np.maximum(a - b, 1e-4), 0, 1)
    # spread heights just past the outline so that edges interpolate well
    far = cv2.distanceTransformWithLabels((~hit).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    lab = far[1]
    look = np.zeros(lab.max() + 1, F)
    look[lab[hit]] = z0[hit]
    z0 = np.where(hit, z0, look[lab])
    Hs, Ws = H * ss, W * ss
    mf = cv2.resize(mip, (Ws, Hs), interpolation=cv2.INTER_CUBIC)
    zf = cv2.resize(z0, (Ws, Hs), interpolation=cv2.INTER_LINEAR)
    gx, gy = cv2.Sobel(mf, cv2.CV_32F, 1, 0, ksize=3) / 8, cv2.Sobel(mf, cv2.CV_32F, 0, 1, ksize=3) / 8
    al = np.clip((mf - 0.5) / np.maximum(np.hypot(gx, gy), 1e-3) + 0.5, 0, 1)
    iy, ix = np.nonzero(al > 0)
    x, y, z = (ix + 0.5) / ss / VX, (iy + 0.5) / ss / VX, zf[iy, ix].astype(F)
    for _ in range(3):                                              # settle onto the surface
        f = at(v, x, y, z) - 0.5
        df = (at(v, x, y, z + 0.7) - at(v, x, y, z - 0.7)) / 1.4
        z = np.clip(z - np.clip(f / np.where(np.abs(df) < 0.02, -0.02, df), -1.2, 1.2), 1, ZN - 2)

    def normal(x, y, z):
        e = 1.1
        n = np.stack([at(v, x - e, y, z) - at(v, x + e, y, z), at(v, x, y - e, z) - at(v, x, y + e, z), at(v, x, y, z - e) - at(v, x, y, z + e)], 1)
        return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-6)
    n = normal(x, y, z)
    n[:, 2] = np.maximum(n[:, 2], 0.02)
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    r = np.stack([2 * n[:, 2] * n[:, 0], 2 * n[:, 2] * n[:, 1], 2 * n[:, 2] ** 2 - 1], 1).astype(F)

    def seen(p, r, tint):
        """The studio in direction r, or the wall behind when r points back at it."""
        e = gold_studio(r[:, None, :])[:, 0, :]
        t = (p[2] - ZW) / np.maximum(-r[:, 2], 1e-3)
        hx, hy = (p[0] + r[:, 0] * t) * VX, (p[1] + r[:, 1] * t) * VX
        w = cv2.remap(wall, hx[:, None].astype(F), hy[:, None].astype(F), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)[:, 0, :] if len(hx) < 32000 else \
            np.concatenate([cv2.remap(wall, hx[i:i + 30000, None].astype(F), hy[i:i + 30000, None].astype(F), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)[:, 0, :] for i in range(0, len(hx), 30000)])
        back = sstep(0.06, -0.10, r[:, 2])[:, None]
        return (e * (1 - back) + w * 0.85 * back) * tint
    col = seen((x, y, z), r, AU)
    # does the reflection run into more gold?
    px, py, pz = x + r[:, 0] * 2.4 + n[:, 0] * 1.2, y + r[:, 1] * 2.4 + n[:, 1] * 1.2, z + r[:, 2] * 2.4 + n[:, 2] * 1.2
    live = np.arange(len(x))
    got = np.zeros(len(x), bool)
    for _ in range(40):
        s = at(v, px[live], py[live], pz[live])
        h_ = s > 0.5
        got[live[h_]] = True
        live = live[~h_ & (pz[live] > ZW - 4) & (pz[live] < ZN + 4)]
        if not len(live):
            break
        px[live] += r[live, 0] * 2.0
        py[live] += r[live, 1] * 2.0
        pz[live] += r[live, 2] * 2.0
    g = np.nonzero(got)[0]
    n2 = normal(px[g], py[g], pz[g])
    dt = (r[g] * n2).sum(1, keepdims=True)
    r2 = (r[g] - 2 * dt * n2).astype(F)
    col[g] = seen((px[g], py[g], pz[g]), r2, AU * AU) * 0.92
    # grazing edges lose their colour a little
    fr = (1 - n[:, 2:3]) ** 5
    col = col * (1 - fr * 0.5) + fr * 0.5 * col.mean(1, keepdims=True)
    # rgb on the fine grid, then down to the card
    col = filmic(col)
    fine = np.zeros((Hs, Ws, 3), F)
    fine[iy, ix] = col * al[iy, ix][:, None]
    al1 = cv2.resize(al.astype(F), (W, H), interpolation=cv2.INTER_AREA)
    rgb = np.dstack([cv2.resize(fine[..., i], (W, H), interpolation=cv2.INTER_AREA) for i in range(3)]) / np.maximum(al1, 1e-3)[..., None]
    # caustics: the key light bounced off the gold onto the wall
    L = unit3((-0.52, -0.72, 0.46))
    dl = (n * L).sum(1)
    lit = dl > 0.05
    rl = 2 * dl[:, None] * n - L
    dn = lit & (rl[:, 2] < -0.08)
    t = (z[dn] - ZW) / -rl[dn, 2]
    cx, cy = (x[dn] + rl[dn, 0] * t) * VX, (y[dn] + rl[dn, 1] * t) * VX
    ca = np.zeros((H, W), F)
    ok = (cx >= 0) & (cx < W - 1) & (cy >= 0) & (cy < H - 1)
    np.add.at(ca, (cy[ok].astype(int), cx[ok].astype(int)), dl[dn][ok] / np.maximum(n[dn, 2][ok], 0.15))
    ca = (blur(ca, 1.6) * 0.5 + blur(ca, 4.0) * 0.5) / (ss * ss)
    # soft shadow from a light that is itself wide
    hz = np.where(hit, (z0 - ZW) * VX, 0).astype(F)
    hz = cv2.resize(hz, (W, H), interpolation=cv2.INTER_LINEAR)
    sh = np.zeros((H, W), F)
    for f in (0.35, 0.55, 0.75, 0.95, 1.15):
        sh += blur(shift(al1, int(52 * f), int(72 * f)), 9 + 16 * f) / 5
    near = blur(al1, 5) * (1 - al1)
    img = wall * (1 - 0.78 * np.clip(sh, 0, 1) - 0.16 * near)[..., None]
    calm = np.exp(-(np.hypot((grid(H, W)[0] - 450) / 300, (grid(H, W)[1] - 800) / 520)) ** 8)        # the names go here
    img = img + (np.clip(blur(ca, 3.0), 0, 2) * 0.42 * (1 - calm))[..., None] * AU * wall_rgb
    img = img + (blur(al1, 40) * 0.20)[..., None] * AU * wall_rgb
    img = (img / (1 + img ** 6) ** (1 / 6)) ** (1 / 2.2)
    return comp(img, np.clip(rgb, 0, 1), al1), al1


def pearl(img, cx, cy, R, warm, seed):
    """A pearl hanging in front of the wall: satin body, soft overtones, and gold light from the side the ring is on."""
    n, m = sphere_at(cx, cy, R)
    nz = n[..., 2]
    dif = np.clip((n * unit3((-0.52, -0.72, 0.46))).sum(2) * 0.5 + 0.5, 0, 1)
    rgb = C('#F7F0E8')[None, None, :] * (0.52 + 0.52 * dif)[..., None]
    rim = (1 - nz) ** 2.2
    hue = np.arctan2(n[..., 1], n[..., 0]) + seed
    rgb = rgb + (rim * 0.10)[..., None] * np.dstack([np.cos(hue), 0.6 * np.cos(hue + 2.2), np.cos(hue + 4.2)])
    rgb = rgb * (1 - 0.30 * rim)[..., None]
    w = np.clip(n[..., 0] * warm[0] + n[..., 1] * warm[1], 0, 1) ** 1.5
    rgb = rgb * (1 - 0.34 * w)[..., None] + (w * 0.34)[..., None] * C('#E7B04A')
    key, p, q = box_light(mirror(n), (-0.52, -0.72, 0.46), 0.62, 0.40, 0.30)
    rgb = rgb + (key * 0.36)[..., None]
    return comp(img, np.clip(rgb, 0, 1), m)


def d_liquidgold():
    X, Y = grid(H, W)
    r = rng(8101)
    p = Pour()
    cx, cy, ax, ay = 450.0, 800.0, 326.0, 566.0
    pi = np.pi

    def on_ring(a, q=1.0):
        return cx + ax * q * np.cos(a), cy + ay * q * np.sin(a)

    def flow(a0, a1, off, big, seed, tip=0.0):
        """One strand running clockwise from a0 to a1. The main one (tip > 0) swells, then pulls out thin and ends in a fat
        drop; the others leave it, run alongside and melt back into it."""
        rr = rng(seed)
        n = 800
        t = np.linspace(0, 1, n)
        a = a0 + (a1 - a0) * t
        ph = rr.random(4) * 6.283
        q = 1 + 0.012 * np.sin(a * 2.0 + 0.6) + 0.006 * np.sin(a * 4.2 + 1.7)
        x, y = on_ring(a, q)
        arch = np.sin(np.pi * t)
        tw = off * arch ** 0.8 + 7 * np.sin(a * 3.0 + ph[2]) * arch
        ln = np.hypot(np.cos(a) / ax, np.sin(a) / ay)
        nx, ny = np.cos(a) / ax / ln, np.sin(a) / ay / ln
        z = 70 + 13 * np.sin(a * 1.6 + 0.8) + (9 * np.sin(ph[3]) * arch if not tip else 0)
        if tip:
            body = np.sin(np.pi * np.clip(t * 1.02, 0, 1) ** 0.74) ** 1.5
            rad = 7.2 + big * body * (0.92 + 0.08 * np.sin(a * 4.0 + ph[0]))
            L = np.concatenate([[0], np.cumsum(np.hypot(np.diff(x + nx * tw), np.diff(y + ny * tw)))])
            for end, b in ((L[-1], tip), (0.0, tip * 0.8)):         # rounded, swollen ends behind a narrow neck
                d = np.abs(L - end)
                rad = np.maximum(rad, np.sqrt(np.clip(b ** 2 - (d - b * 0.4) ** 2, 0, None)))
                w = np.clip(d - b * 1.4, 0, None)
                rad = np.where((d < b * 4) & (w > 0), np.minimum(rad, 6.6 + 0.02 * w ** 1.3), rad)
        else:
            rad = big * arch ** 0.55 * (0.86 + 0.14 * np.sin(a * 3.6 + ph[0]))
        p.strand(np.stack([x + nx * tw, y + ny * tw, z], 1), rad)
        return a[-1]

    def fling(a, q0, L, turn, r0, bead, seed):
        """A tongue thrown off the ring along its spin: thick where it leaves, a neck, then a round drop, and drops ahead of it."""
        rr = rng(seed)
        x0, y0 = on_ring(a, q0)
        h = np.arctan2(ay * np.cos(a), -ax * np.sin(a))
        t = np.linspace(0, 1, 200)
        th = h - turn * t
        dx, dy = np.cumsum(np.cos(th)) * L / 200, np.cumsum(np.sin(th)) * L / 200
        rad = 6.4 + (r0 - 6.4) * (1 - t) ** 2.6
        d_end = (1 - t) * L
        rad = np.maximum(rad, np.sqrt(np.clip(bead ** 2 - (d_end - bead * 0.5) ** 2, 0, None)))
        z = 72 + 24 * t * rr.uniform(-0.3, 1.0)
        p.strand(np.stack([x0 + dx, y0 + dy, z], 1), rad)
        g = bead * 1.6
        for k in range(int(rr.integers(1, 4))):
            b = bead * rr.uniform(0.45, 0.80) * (0.88 ** k)
            g += b + bead * rr.uniform(0.8, 1.7)
            p.ball(x0 + dx[-1] + g * np.cos(th[-1] - 0.07 * (k + 1)), y0 + dy[-1] + g * np.sin(th[-1] - 0.07 * (k + 1)), z[-1] + 4 * k, b)
            g += b

    for k, (a0, a1) in enumerate(((-0.93 * pi, 0.20 * pi), (0.07 * pi, 1.20 * pi))):
        at_ = lambda s_: a0 + (a1 - a0) * s_
        ea = flow(at_(0.0), at_(0.97), 0, 30, 8110 + k * 10, 13.5)
        for j, (off, big, s0, s1) in enumerate(((-30, 13, 0.05, 0.70), (26, 18, 0.10, 0.80), (46, 10, 0.22, 0.74), (-16, 15, 0.26, 0.90))):
            flow(at_(s0), at_(s1), off, big, 8111 + k * 10 + j)
        g = 34.0
        for m in range(3):                                          # what has already let go, still on the same path
            b = r.uniform(6.0, 9.5) * (1 - 0.14 * m)
            g += b
            x, y = on_ring(ea + g / 450.0, 1 + r.normal(0.012, 0.010))
            p.ball(x, y, 72 + r.normal(0, 8), b)
            g += b + r.uniform(16, 38)
        for m, (fa, q0, L, turn, r0, bead) in enumerate(((0.215, 1.010, 236, 0.62, 25, 14.5), (0.345, 1.020, 176, 0.36, 21, 11.5), (0.475, 1.015, 262, 0.86, 26, 15.5), (0.605, 1.018, 158, 0.30, 18, 10.5))):
            fling(at_(fa) + 0.02 * k, q0, L * (1 - 0.12 * k), turn, r0, bead, 8160 + k * 10 + m)
    for _ in range(26):                                             # fine spray outside the ring
        a = r.uniform(0, 2 * pi)
        x, y = on_ring(a, 1.0 + abs(r.normal(0.12, 0.07)) + 0.03)
        p.ball(x, y, 72 + r.normal(0, 20), 4.4 + 5.0 * r.random() ** 2.2)
    p.melt(1.9)
    wall_rgb = np.array([0.90, 0.835, 0.745], F)
    lamp = 0.66 + 0.44 * np.exp(-(((X - 360) / 640) ** 2 + ((Y - 680) / 880) ** 2))
    pl = 1 - 0.08 * (fbm(H, W, 5, 5, 8201) - 0.5) - 0.05 * (fbm(H, W, 130, 2, 8202) - 0.5)
    wall = wall_rgb[None, None, :] * (lamp * pl)[..., None]
    # pearls caught up in the swirl, and the soft shadows they leave on the wall
    pearls = [(*on_ring(a, q), R, a) for a, q, R in ((-2.02, 1.185, 19), (-0.60, 1.215, 24), (-0.36, 1.12, 11), (-1.12, 1.27, 13), (0.98, 1.20, 21), (1.16, 1.30, 12), (2.30, 1.36, 25), (2.58, 1.25, 12), (1.86, 1.30, 10), (-2.62, 1.16, 10))]
    for x, y, R, a in pearls:
        for f in (0.5, 0.75, 1.0, 1.25):
            wall = wall * (1 - 0.085 * np.exp(-((X - x - 46 * f) ** 2 + (Y - y - 64 * f) ** 2) / (R * 1.2 + 20 * f) ** 2))[..., None]
    img, al = liquid_gold(p, wall.astype(F), wall_rgb, 8300)
    for x, y, R, a in pearls:
        img = pearl(img, x, y, R, (-np.cos(a), -np.sin(a)), a * 2.0)
    bloom = np.dstack([blur(np.clip(img[..., i] - 0.94, 0, 1), 8) for i in range(3)])
    return finish(np.clip(img + bloom * 0.4, 0, 1), 0.12, 0.010, 8399)


# ------------------------------------------------------------------ Kuwaiti: the green cloth of the jalwa, billowing over the bride
def billow(nu, nv, span, depth, slack, seed, steps=420, lift=2.6):
    """A cloth held by its four corners and thrown up: a small cloth simulation (springs kept to length, gravity, and air
    pushing from below). Returns points (nv, nu, 3): x right, y up, z toward us; row 0 is the near edge."""
    r = rng(seed)
    u, v = np.meshgrid(np.linspace(-0.5, 0.5, nu), np.linspace(-0.5, 0.5, nv))
    p = np.stack([u * span, np.full_like(u, 0.0), -v * depth], 2).astype(np.float64)
    hu, hv = span * slack / (nu - 1), depth * slack / (nv - 1)
    p[..., 1] += 0.02 * r.normal(size=u.shape) + 0.12 * np.cos(u * np.pi) * np.cos(v * np.pi)
    pins = {(0, 0): p[0, 0].copy(), (0, nu - 1): p[0, -1].copy(), (nv - 1, 0): p[-1, 0].copy(), (nv - 1, nu - 1): p[-1, -1].copy()}
    q = p.copy()
    gust = [blur(r.normal(size=(nv, nu)).astype(F), 5.0) for _ in range(6)]
    gust = [g / np.abs(g).max() for g in gust]
    diag = np.hypot(hu, hv)

    def keep(a, b, rest, k=1.0):
        d = b - a
        ln = np.sqrt((d * d).sum(-1, keepdims=True)) + 1e-9
        c = d * (0.5 * k * (1 - rest / ln))
        a += c
        b -= c
    for s in range(steps):
        fade = max(0.0, 1 - s / (steps * 0.8))
        du = np.gradient(p, axis=1)
        dv = np.gradient(p, axis=0)
        n = np.cross(du, dv)
        n /= np.linalg.norm(n, axis=2, keepdims=True) + 1e-9
        n *= np.sign(n[..., 1:2] + 1e-9)
        g = gust[(s // 24) % 6] * (0.35 + 0.65 * fade)
        air = lift * (1 + 1.1 * g) * (np.cos(u * np.pi * 0.92) * np.cos(v * np.pi * 0.92)) ** 0.5
        acc = n * air[..., None] + np.array([0, -1.0, 0])
        vel = (p - q) * 0.965
        q = p.copy()
        p = p + vel + acc * 0.00075
        for _ in range(16):
            for o in (0, 1):
                keep(p[:, o:nu - 1:2], p[:, o + 1:nu:2], hu)
                keep(p[o:nv - 1:2], p[o + 1:nv:2], hv)
            for o in (0, 1):
                keep(p[o:nv - 1:2, :-1], p[o + 1:nv:2, 1:], diag, 0.35)
                keep(p[o:nv - 1:2, 1:], p[o + 1:nv:2, :-1], diag, 0.35)
            for o in (0, 1, 2, 3):
                keep(p[:, o:nu - 2:4], p[:, o + 2:nu:4], 2 * hu, 0.10)
                keep(p[o:nv - 2:4], p[o + 2:nv:4], 2 * hv, 0.10)
            for (i, j), w in pins.items():
                p[i, j] = w
    return p.astype(F)


TU, TV = 2400, 1920                      # the cloth's own pattern, across x deep


def nashl_tex(seed):
    """Gold thread on green silk, the way a thobe al-nashal is worked: a wide border of stars and diamonds between cords,
    a scalloped edge, a lattice of small flowers and a great rosette in the middle. Returns the gold as a 0..1 mask."""
    from PIL import Image, ImageDraw
    s = 2
    im = Image.new('L', (TU * s, TV * s), 0)
    d = ImageDraw.Draw(im)
    pl = lambda pts, v=255: d.polygon([(x * s, y * s) for x, y in pts], fill=v)
    ln = lambda pts, w, v=255: d.line([(x * s, y * s) for x, y in pts], fill=v, width=max(1, int(w * s)), joint='curve')
    ds = lambda x, y, r, v=255: d.ellipse([(x - r) * s, (y - r) * s, (x + r) * s, (y + r) * s], fill=v)

    def star(x, y, r, n=8, inner=0.50, rot_=0.0, v=255):
        pl(star_points(x, y, r, n, inner, rot_), v)

    def petal(x, y, a, L, w, v=255):
        pts = []
        for sg, rr in ((-1, np.linspace(0, 1, 12)), (1, np.linspace(1, 0, 12))):
            for t in rr:
                q = w * np.sin(np.pi * t ** 0.85) * sg
                pts.append((x + L * t * np.cos(a) - q * np.sin(a), y + L * t * np.sin(a) + q * np.cos(a)))
        pl(pts, v)

    def flower(x, y, k):
        for i in range(8):
            a = i * np.pi / 4
            petal(x + 8 * k * np.cos(a), y + 8 * k * np.sin(a), a, 25 * k, 6.6 * k)
        ds(x, y, 5 * k)
        for i in range(4):
            a = np.pi / 8 + i * np.pi / 2
            ds(x + 35 * k * np.cos(a), y + 35 * k * np.sin(a), 3.2 * k)

    # the border, the same on all four sides
    B = 250
    for side in range(4):
        n_, deep = (TU, TV) if side in (0, 2) else (TV, TU)

        def at_(t, q):                                              # t along the edge, q in from the edge
            return {0: (t, q), 1: (TU - q, t), 2: (t, TV - q), 3: (q, t)}[side]
        for q, w in ((10, 12), (30, 4), (44, 4), (188, 4), (202, 10)):
            ln([at_(q, q), at_(n_ - q, q)], w)
        m_ = int(round((n_ - 2 * B) / 116.0))
        st = (n_ - 2 * B) / m_
        for i in range(m_ + 1):
            t = B + i * st
            x, y = at_(t, 116)
            star(x, y, 54, 8, 0.56)
            star(x, y, 33, 8, 0.56, 0, 0)
            star(x, y, 25, 8, 0.56)
            if i < m_:
                x, y = at_(t + st / 2, 116)
                star(x, y, 30, 4, 0.42)
                for o in (-46, 46):
                    ds(*at_(t + st / 2, 116 + o), 7)
                    ds(*at_(t + st / 2 - 16, 116 + o), 4)
                    ds(*at_(t + st / 2 + 16, 116 + o), 4)
        m2 = int(round(n_ / 24.0))
        for i in range(m2):                                         # little teeth between the cords
            t = (i + 0.5) * n_ / m2
            pl([at_(t - 8, 33), at_(t + 8, 33), at_(t, 43)])
        m3 = int(round((n_ - 2 * 210) / 58.0))
        for i in range(m3):                                         # scallops hanging inward
            t0, t1 = 210 + i * (n_ - 420) / m3, 210 + (i + 1) * (n_ - 420) / m3
            arc = [at_(t0 + (t1 - t0) * q, 206 + 30 * np.sin(np.pi * q)) for q in np.linspace(0, 1, 12)]
            ln(arc, 5)
            ds(*at_((t0 + t1) / 2, 244), 6)
            ds(*at_((t0 + t1) / 2, 222), 4.5)
    for x, y in ((116, 116), (TU - 116, 116), (116, TV - 116), (TU - 116, TV - 116)):
        star(x, y, 78, 12, 0.66)
        star(x, y, 58, 12, 0.66, 0, 0)
        star(x, y, 46, 8, 0.5)
    # the lattice of flowers
    cx, cy = TU / 2, TV / 2
    gx_, gy_ = 152, 132
    for j, y in enumerate(np.arange(B + 92, TV - B - 60, gy_)):
        for x in np.arange(B + 96 + (j % 2) * gx_ / 2, TU - B - 60, gx_):
            q = np.hypot(x - cx, (y - cy) * 1.06)
            if q < 470:
                continue
            flower(x, y, 1.16)
            for o in ((gx_ / 2, 0),):
                ds(x + o[0], y, 5)
                ds(x + o[0] - 11, y, 3)
                ds(x + o[0] + 11, y, 3)
    # the rosette
    for r_, w in ((430, 9), (412, 4), (262, 8), (124, 7)):
        ln([(cx + r_ * np.cos(a), cy + r_ * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 240)], w)
    for i in range(24):
        a = i * np.pi / 12
        petal(cx + 270 * np.cos(a), cy + 270 * np.sin(a), a, 132, 25)
        petal(cx + 286 * np.cos(a), cy + 286 * np.sin(a), a, 98, 14, 0)
        petal(cx + 296 * np.cos(a), cy + 296 * np.sin(a), a, 66, 6)
        a += np.pi / 24
        ds(cx + 446 * np.cos(a), cy + 446 * np.sin(a), 9)
        ds(cx + 392 * np.cos(a), cy + 392 * np.sin(a), 7)
    for i in range(16):
        a = i * np.pi / 8
        petal(cx + 132 * np.cos(a), cy + 132 * np.sin(a), a, 118, 24)
        petal(cx + 148 * np.cos(a), cy + 148 * np.sin(a), a, 84, 12, 0)
        ds(cx + 238 * np.cos(a + np.pi / 16), cy + 238 * np.sin(a + np.pi / 16), 8)
    star(cx, cy, 112, 16, 0.66)
    star(cx, cy, 84, 16, 0.66, 0, 0)
    star(cx, cy, 66, 8, 0.52)
    return np.asarray(im.resize((TU, TV), Image.BOX)).astype(F) / 255


def drape_cloth(p, gold, cam, seed, ss=2):
    """Light the cloth and put it on the card: sun through thin silk from above, a warm lamp in front, gold thread on top."""
    D, f, H0, up = cam
    nv, nu = 2300, 3000
    P3 = np.dstack([cv2.resize(p[..., i], (nu, nv), interpolation=cv2.INTER_CUBIC) for i in range(3)])
    du = np.gradient(P3, axis=1)
    dv = np.gradient(P3, axis=0)
    n = np.cross(du, dv)
    n /= np.linalg.norm(n, axis=2, keepdims=True) + 1e-12
    n *= np.sign(n[..., 1:2] + 1e-12)                                # the upper side
    tu = du / (np.linalg.norm(du, axis=2, keepdims=True) + 1e-12)
    g = cv2.resize(gold, (nu, nv), interpolation=cv2.INTER_AREA)
    V = np.dstack([-P3[..., 0], -(P3[..., 1] + up) + 0.0, D - P3[..., 2]])
    V /= np.linalg.norm(V, axis=2, keepdims=True)
    under = (n * V).sum(2) < 0
    nf = np.where(under[..., None], -n, n)                          # the side that faces us
    sun, lamp = unit3((0.22, 0.90, -0.30)), unit3((-0.42, -0.35, 0.84))
    thru = np.abs((n * sun).sum(2))
    fr = np.clip((nf * lamp).sum(2), 0, 1)
    hv = V + lamp
    hv /= np.linalg.norm(hv, axis=2, keepdims=True)
    th = (tu * hv).sum(2)
    satin = np.clip(1 - th * th, 0, 1) ** 24 * np.clip((nf * hv).sum(2), 0, 1) ** 6
    vv, uu = np.mgrid[0:nv, 0:nu].astype(F)
    weave = 1 + 0.030 * np.sin(uu * 2.1) * np.sin(vv * 2.0) + 0.05 * (cv2.resize(fbm(460, 600, 60, 3, seed), (nu, nv)) - 0.5)
    light = np.where(under, 0.10 + 1.02 * thru ** 1.6, 0.10 + 0.90 * np.clip((n * sun).sum(2), 0, 1)) * 0.86 + 0.34 * fr
    silk = ramp(np.clip(light, 0, 1.25) / 1.25, [(0, hexc('02120C')), (0.22, hexc('043323')), (0.50, hexc('075B3A')), (0.76, hexc('128452')), (0.92, hexc('2FA86E')), (1, hexc('62CB92'))])
    silk = silk * weave[..., None] + (satin * 0.20)[..., None] * C('#CFF5D8')
    # thread: satin stitches that catch the lamp at their own angle
    stitch = 0.5 + 0.5 * np.sin(uu * 0.95 + vv * 0.55)
    spark = cv2.resize(rng(seed + 1).random((nv // 4, nu // 4)).astype(F), (nu, nv), interpolation=cv2.INTER_NEAREST)
    gl = 0.18 + 0.50 * fr ** 1.1 + 0.36 * satin + 0.15 * stitch + 0.15 * thru + 0.30 * (spark > 0.965) * fr
    thread = ramp(np.clip(gl, 0, 1), [(0, hexc('3A2608')), (0.25, hexc('80591A')), (0.5, hexc('C2902B')), (0.74, hexc('EABD55')), (0.9, hexc('F9DD90')), (1, hexc('FFF2CC'))])
    gs = blur(shift(g, 3, 4), 2.0)
    rgb = comp(silk * (1 - 0.40 * gs * (1 - g))[..., None], thread, np.clip(g * 1.1, 0, 1))
    k = f / (D - P3[..., 2])
    px, py = (450 + P3[..., 0] * k) * ss, (H0 - (P3[..., 1] + up) * k) * ss
    Hs, Ws = H * ss, W * ss
    xi, yi = np.floor(px).astype(np.int64), np.floor(py).astype(np.int64)
    ok = (xi >= 0) & (xi < Ws) & (yi >= 0) & (yi < Hs)
    idx, dep, cc = (yi * Ws + xi)[ok], (D - P3[..., 2])[ok], rgb[ok]
    o = np.argsort(-dep, kind='stable')
    out, a = np.zeros((Hs * Ws, 3), F), np.zeros(Hs * Ws, F)
    out[idx[o]] = cc[o]
    a[idx] = 1
    out, a = out.reshape(Hs, Ws, 3), a.reshape(Hs, Ws)
    # close pinholes between samples
    full = cv2.morphologyEx(a, cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8))
    hole = (full > 0.5) & (a < 0.5)
    if hole.any():
        fb = blur(a, 1.4)
        fill = np.dstack([blur(out[..., i] * a, 1.4) for i in range(3)]) / np.maximum(fb, 1e-4)[..., None]
        out[hole] = fill[hole]
        a[hole] = 1
    al = cv2.resize(a, (W, H), interpolation=cv2.INTER_AREA)
    pm = cv2.resize(out * a[..., None], (W, H), interpolation=cv2.INTER_AREA)
    hem = (450 + p[-1, :, 0] * f / (D - p[-1, :, 2]), H0 - (p[-1, :, 1] + up) * f / (D - p[-1, :, 2]), p[-1, :, 2])
    return np.clip(pm / np.maximum(al[..., None], 1e-3), 0, 1.2), al, hem


def rose_petal(img, cx, cy, L, ang, flat, pal, seed, floor=False, soft=0.0):
    """One loose rose petal: broad and cupped, paler at its foot, lit along the curl. flat squashes it as it turns away."""
    r = rng(seed)
    n = int(L * 1.2 * 2.2)
    v, u = np.mgrid[0:n, 0:n].astype(F)
    u, v = (u + 0.5) / n * 2.4 - 1.2, (v + 0.5) / n * 2.4 - 1.2     # u along the petal from its foot (-1) to its lip (1)
    t = np.clip((u + 1) / 2, 0, 1)
    lo_, hi_ = np.clip((0.62 - t) / 0.62, 0, 1), np.clip((t - 0.62) / 0.38, 0, 1)
    wd = 0.90 * np.where(t < 0.62, np.clip(1 - lo_ ** 1.7, 0, 1) ** 0.85, np.clip(1 - hi_ ** 2.6, 0, 1) ** 0.5)
    notch = 0.09 * np.exp(-(v / 0.16) ** 2)
    e = np.minimum((wd - np.abs(v + 0.05 * np.sin(u * 3 + seed))) * n / 2.4, (1 - notch + 0.03 * np.sin(v * 9 + seed) - u) * n / 2.4)
    a = np.clip(e + 0.5, 0, 1) * (u > -1)
    cup = r.uniform(0.35, 0.75)
    h = -cup * (v / 0.9) ** 2 + 0.28 * np.sin(u * 2.1 + r.uniform(0, 2)) + 0.05 * np.sin(v * 7 + u * 3 + seed)
    nn = normals(h * n / 5.0, 0.9)
    ca, sa = np.cos(ang), np.sin(ang)
    lx, ly = -0.45 * ca - 0.62 * sa, 0.45 * sa - 0.62 * ca          # the same lamp, whatever way the petal lies
    dif = np.clip((nn * unit3((lx, ly, 0.66))).sum(2), 0, 1)
    foot, mid, lip = C(pal[0]), C(pal[1]), C(pal[2])
    col = foot * (1 - sstep(0.0, 0.34, t))[..., None] + mid * sstep(0.0, 0.34, t)[..., None]
    col = col * (1 - 0.55 * sstep(0.55, 1.0, t))[..., None] + lip * (0.55 * sstep(0.55, 1.0, t))[..., None]
    vein = 1 - 0.05 * np.sin(np.arctan2(v, u + 1.25) * 60) * (t > 0.1)
    rgb = col * ((0.50 + 0.66 * dif) * vein)[..., None] + (np.clip(dif, 0, 1) ** 14 * 0.16)[..., None]
    edge = np.exp(-np.clip(e, 0, None) / (n * 0.012))
    rgb = np.clip(rgb + (edge * 0.10)[..., None], 0, 1.1)
    k = L / n * 2.4 / 2
    M_ = np.array([[k * ca, -k * sa * flat, 0], [k * sa, k * ca * flat, 0]], np.float32)
    M_[:, 2] = [cx - M_[0, 0] * n / 2 - M_[0, 1] * n / 2, cy - M_[1, 0] * n / 2 - M_[1, 1] * n / 2]
    al = cv2.warpAffine(blur(a, 0.9), M_, (W, H), flags=cv2.INTER_LINEAR)
    pm = cv2.warpAffine(np.dstack([blur(rgb[..., i] * a, 0.9) for i in range(3)]), M_, (W, H), flags=cv2.INTER_LINEAR)
    if soft:
        al, pm = blur(al, soft), np.dstack([blur(pm[..., i], soft) for i in range(3)])
    if floor:
        img = shadow(img, al, 5, 8, 5, 0.34, (0.30, 0.20, 0.12))
    return img * (1 - al[..., None]) + pm


def coin(img, cx, cy, R, ang, tilt, floor=False, soft=0.0):
    """A small gold coin with a star struck on it, turned in the air. tilt = how edge-on it is (0 = facing us)."""
    X, Y = grid(H, W)
    x0, x1, y0, y1 = int(max(0, cx - R - 10)), int(min(W, cx + R + 10)), int(max(0, cy - R - 10)), int(min(H, cy + R + 10))
    if x1 <= x0 or y1 <= y0:
        return img
    ss = 4
    yy, xx = np.mgrid[0:(y1 - y0) * ss, 0:(x1 - x0) * ss].astype(F)
    dx, dy = (xx + 0.5) / ss + x0 - cx, (yy + 0.5) / ss + y0 - cy
    ca, sa = np.cos(ang), np.sin(ang)
    u, v = dx * ca + dy * sa, -dx * sa + dy * ca
    c_, s_ = np.cos(tilt), np.sin(tilt)
    th = R * 0.13 * s_                                              # how much of the edge shows
    q = np.hypot(u, v / max(c_, 0.08)) / R
    q2 = np.hypot(u, (v - th) / max(c_, 0.08)) / R
    face, edge = np.clip((1 - q) * R * ss * 0.4 + 0.5, 0, 1), np.clip((1 - q2) * R * ss * 0.4 + 0.5, 0, 1)
    w = v / max(c_, 0.08) / R
    an = np.arctan2(w, u / R)
    rr = q
    st = 0.56 * (1 - 0.30 * np.abs(((an / (2 * np.pi) * 8) % 1.0) - 0.5) * 2)
    h = (1.2 * sstep(0.86, 0.90, rr) + 0.8 * sstep(st + 0.04, st - 0.04, rr) + 0.5 * np.exp(-((rr - 0.74) / 0.03) ** 2) * (np.sin(an * 28) > 0)) * face
    n = normals(blur(h, 1.4) * 2.2, 1.0)
    n[..., 0] += -s_ * -sa * 0.9
    n[..., 1] += -s_ * ca * 0.9
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    rgb = metal_shade(n, GOLD, unit3((-0.45, -0.62, 0.64)), amb=0.26, k=0.60, env=0.22, sp=0.7, pw=26)
    er = ramp(np.clip(0.34 + 0.34 * np.sin(u / R * 3.0 + 0.8) - 0.10 * (np.sin(u * 2.2) > 0.2), 0, 1), GOLD)
    out = comp(er, rgb, face)
    a = np.maximum(face, edge)
    f = lambda z: cv2.resize(z.astype(F), (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA)
    al = np.zeros((H, W), F)
    pm = np.zeros((H, W, 3), F)
    al[y0:y1, x0:x1] = f(a)
    pm[y0:y1, x0:x1] = np.dstack([f(out[..., i] * a) for i in range(3)])
    if soft:
        al, pm = blur(al, soft), np.dstack([blur(pm[..., i], soft) for i in range(3)])
    if floor:
        img = shadow(img, al, 5, 7, 4, 0.42, (0.26, 0.17, 0.08))
    return img * (1 - al[..., None]) + pm


def razqi(img, items, floor=False):
    """Arabian jasmine: rounded white double flowers, some still in bud."""
    from designs_g import Pile
    p = Pile()
    for x, y, R, rot_, bud in items:
        if bud:
            p.add(x, y, R * 0.86, R * 0.50, rot_, C('#FBF8EC') * 1.16, 0.7, 0.18)
            p.add(x - R * 0.80 * np.cos(rot_), y - R * 0.80 * np.sin(rot_), R * 0.42, R * 0.17, rot_, C('#7FA45E'), 0.6, 0.15)
            continue
        for n_, q, l_, w_, sh in ((7, 0.62, 0.46, 0.36, 1.18), (6, 0.38, 0.40, 0.31, 1.30), (4, 0.15, 0.27, 0.22, 1.36)):
            for i in range(n_):
                a = rot_ + i * 2 * np.pi / n_ + q * 3
                p.add(x + q * R * np.cos(a), y + q * R * np.sin(a), l_ * R, w_ * R, a, C('#FBF7EC') * sh, 0.34, 0.10, crease=0.05)
        p.add(x, y, 0.10 * R, 0.10 * R, 0, C('#F0E3A6') * 1.1, 0.5, 0.1)
    if floor:
        img = shadow(img, p.a, 5, 8, 5, 0.36, (0.30, 0.20, 0.12))
    else:
        img = shadow(img, p.a, 2, 3, 3, 0.10, (0.3, 0.2, 0.12))
    return comp(img, np.clip(p.rgb, 0, 1), p.a)


def d_jalwa():
    X, Y = grid(H, W)
    r = rng(9300)
    # ---- warm light on a plain wall that turns into the floor
    img = vgrad([(0, 'FBF1E2'), (0.40, 'F7E9D6'), (0.80, 'F2DFC8'), (0.90, 'EBD3B8'), (1, 'E2C6A7')])
    img = img * (0.985 + 0.05 * (fbm(H, W, 4, 4, 9301) - 0.5))[..., None]
    img = img + (np.exp(-(((X - 450) / 420) ** 2 + ((Y - 930) / 430) ** 2)) * 0.050)[..., None]
    # ---- the cloth
    p = billow(70, 54, 2.0, 1.6, 1.18, 9001, steps=300, lift=1.9)
    nv, nu = p.shape[:2]
    u, v = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv))
    # ripples running down to the far hem, as when the women have just thrown it up
    rip = (0.040 * np.sin(2 * np.pi * (4.1 * u + 0.20 * np.sin(3.0 * v + 1)) + 0.6) + 0.018 * np.sin(2 * np.pi * (7.4 * u - 0.3 * v) + 2.0)) * v ** 2.2
    rip = rip * np.sin(np.pi * np.clip(u, 0, 1)) ** 0.35
    p = p.copy()
    p[..., 1] += rip.astype(F)
    p[..., 2] += (0.8 * rip).astype(F)
    cam = (3.2, 2300.0, 1150.0, 0.985)
    rgb, al, hem = drape_cloth(p, nashl_tex(9100), cam, 9200)
    # its shade on the wall behind, faintly green
    sh = blur(shift(al, 14, 60), 34)
    img = img * (1 - (0.17 * sh)[..., None] * np.array([1.25, 0.80, 1.05], F))
    # a fringe of gold threads along the far hem
    hx, hy, hz = hem
    t = np.linspace(0, len(hx) - 1, 1500)
    fx, fy = np.interp(t, np.arange(len(hx)), hx), np.interp(t, np.arange(len(hy)), hy)

    def fringe(d, s, lo, hi):
        rr = rng(9310)
        for i in range(0, 1500, 4):
            g = int(rr.uniform(lo, hi))
            sw = 3.0 * np.sin(i * 0.02) + rr.normal(0, 0.8)
            ln_ = 25 + 3 * np.sin(i * 0.31)
            c = C('#F2BC45') * (g / 255)
            d.line(P([(fx[i], fy[i] - 3), (fx[i] + sw * 0.4, fy[i] + ln_ * 0.55), (fx[i] + sw, fy[i] + ln_)], s), fill=tuple(int(255 * min(1, q)) for q in c) + (255,), width=max(1, int(1.5 * s)))
        for i in range(0, 1500, 36):
            c = C('#F3CE73') * rr.uniform(0.85, 1.08)
            ellipse(d, s, fx[i], fy[i] + 1.5, 4.0, 4.6, fill=tuple(int(255 * min(1, q)) for q in c) + (255,))
    frgb, fa = rgba(lambda d, s: fringe(d, s, 150, 262), 3)
    img = shadow(img, fa, 5, 12, 6, 0.22, (0.30, 0.22, 0.12))
    img = comp(img, frgb, fa)
    img = comp(img, np.clip(rgb, 0, 1), al)
    # ---- petals, jasmine and coins thrown over the bride
    pink = [('#F9D9C8', '#D8486F', '#B91F4B'), ('#FBE6D6', '#E77A97', '#D24A72'), ('#F6CDBE', '#BE2449', '#8E1233'), ('#FDEEE3', '#F3B4C1', '#E58AA0')]
    for i, (x, y, L, a, fl, k) in enumerate(((122, 866, 29, 0.6, 0.72, 0), (800, 806, 32, 2.4, 0.58, 1), (770, 1024, 25, 4.1, 0.78, 2), (98, 1132, 32, 5.2, 0.52, 1), (806, 1232, 30, 1.2, 0.76, 0), (150, 1330, 27, 3.0, 0.62, 3), (716, 1376, 26, 0.2, 0.60, 2), (56, 976, 21, 1.9, 0.6, 3), (850, 1086, 22, 5.6, 0.5, 3), (84, 756, 19, 2.2, 0.50, 2), (744, 716, 18, 4.7, 0.58, 3))):
        img = rose_petal(img, x, y, L, a, fl, pink[k], 9400 + i, soft=1.6 if i in (7, 8) else 0.0)
    for x, y, R, a, tl, sf in ((152, 1030, 15, 0.5, 0.75, 0), (782, 926, 16, 2.2, 0.55, 0), (752, 1300, 14, 1.1, 1.05, 0), (112, 1238, 15, 2.8, 0.35, 0), (838, 960, 10, 0.4, 0.9, 1.4), (58, 842, 11, 1.4, 0.6, 1.4), (176, 728, 11, 0.9, 1.1, 0), (726, 842, 10, 2.5, 0.8, 0)):
        img = coin(img, x, y, R, a, tl, soft=sf)
    img = razqi(img, [(72, 1046, 15, 0.4, 0), (828, 1152, 16, 1.3, 0), (190, 1206, 13, 0.6, 1), (714, 892, 13, 2.4, 1), (160, 934, 12, 1.1, 0), (772, 1392, 13, 0.2, 0)])
    # ---- what has already landed
    land = []
    for _ in range(104):
        x = r.uniform(-10, 910)
        side_ = abs(x - 450) / 450
        y = 1612 - abs(r.normal(0, 1)) * (46 + 62 * side_ ** 1.6)
        land.append((y, x, r.random()))
    land.sort()
    rz = []
    for i, (y, x, q) in enumerate(land):
        if q < 0.60:
            img = rose_petal(img, x, y, r.uniform(25, 37), r.uniform(0, 6.28), r.uniform(0.50, 0.80), pink[int(r.integers(0, 4))], 9500 + i, floor=True)
        elif q < 0.82:
            img = coin(img, x, y, r.uniform(13, 17), r.uniform(0, 3.14), r.uniform(0.65, 1.0), floor=True)
        else:
            img = razqi(img, [(x, y, r.uniform(14, 18), r.uniform(0, 6.28), r.random() < 0.3)], floor=True)
    return finish(np.clip(img, 0, 1), 0.10, 0.010, 9399)
