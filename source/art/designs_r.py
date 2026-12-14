"""Invitation backgrounds, part R: Sidr honey on a honeycomb around a hexagonal label, with a Sidr sprig and bees
(Emirati; birthday, newborn), a macro heap of pastel sugared almonds with gold and silver ones, a few tumbling out of
focus (Egyptian; katb, wedding), and a risograph poster of Najdi motifs in a grid of tiles (Saudi; graduation,
gatherings)."""
import numpy as np
import cv2
from kit import *  # noqa: F401,F403
from kit import shadow, shift, H, W, C, F, P, M, foil, ellipse, line, bez, bez3, finish, fbm, blur, grain, comp, grid, rng, hexc, ramp, norm01, normals, lambert, spec, bevel
from designs_b import paper
from designs_g import sstep, Pile, resample, path_frame
from designs_j import unit3, revolve, glass_shade
from designs_l import poly, blur_xy

SQ3 = float(np.sqrt(3.0))
LIGHT_R = unit3((-0.45, -0.62, 0.65))


def rounded(mask, r):
    """Round the corners of a hard mask by r pixels (erode, then grow back with a soft edge)."""
    m = (mask > 0.5).astype(np.uint8)
    d_in = cv2.distanceTransform(m, cv2.DIST_L2, 5).astype(F)
    core = (d_in > r).astype(np.uint8)
    d_out = cv2.distanceTransform(1 - core, cv2.DIST_L2, 5).astype(F)
    return np.clip(r + 0.5 - d_out, 0, 1)


def inset_poly(pts, d):
    """Convex polygon (clockwise on screen) moved inward by d along every edge."""
    p = np.array(pts, F)
    n = len(p)
    lines = []
    for i in range(n):
        a, b = p[i], p[(i + 1) % n]
        t = (b - a) / np.linalg.norm(b - a)
        nrm = np.array([-t[1], t[0]], F)          # inward for a clockwise polygon in screen space
        lines.append((a + nrm * d, t))
    out = []
    for i in range(n):
        (p1, t1), (p2, t2) = lines[i - 1], lines[i]
        A = np.array([[t1[0], -t2[0]], [t1[1], -t2[1]]], F)
        s = np.linalg.solve(A, p2 - p1)
        out.append(tuple(p1 + t1 * s[0]))
    return out


# ------------------------------------------------------------------ Emirati: Sidr honey, honeycomb, hexagonal label, Sidr sprig and bees
def hex_cells(X, Y, r, ox=0.0, oy=0.0):
    """Pointy-top hexagonal grid of circumradius r: axial cell ids, cell centres and each pixel's distance to its
    cell's edge (0 on the edge, the apothem at the centre)."""
    x, y = X - ox, Y - oy
    cx_ = (SQ3 / 3 * x - y / 3) / r
    cz_ = (2 / 3 * y) / r
    cy_ = -cx_ - cz_
    rx, ry, rz = np.round(cx_), np.round(cy_), np.round(cz_)
    ex, ey, ez = np.abs(rx - cx_), np.abs(ry - cy_), np.abs(rz - cz_)
    m1 = (ex > ey) & (ex > ez)
    m2 = ~m1 & (ey > ez)
    rx = np.where(m1, -ry - rz, rx)
    rz = np.where(~m1 & ~m2, -rx - ry, rz)
    q, s = rx.astype(np.int64), rz.astype(np.int64)
    ccx = r * SQ3 * (q + s / 2) + ox
    ccy = r * 1.5 * s + oy
    dx, dy = X - ccx, Y - ccy
    a = r * SQ3 / 2
    e = np.maximum(np.abs(dx), np.maximum(np.abs(0.5 * dx + 0.8660254 * dy), np.abs(-0.5 * dx + 0.8660254 * dy)))
    return q, s, ccx.astype(F), ccy.astype(F), (a - e).astype(F), a


def cell_rand(q, s, seed):
    h = (q * 73856093) ^ (s * 19349663) ^ (seed * 83492791)
    h = (h ^ (h >> 13)) * 1274126177
    return ((h ^ (h >> 16)) & 0xFFFF).astype(F) / 65535.0


def smax3(a, b, c, k=0.35):
    """Smooth maximum of three arrays (rounds the corners of a max)."""
    m = np.maximum(a, np.maximum(b, c))
    return m + np.log(np.exp((a - m) / k) + np.exp((b - m) / k) + np.exp((c - m) / k)) * k


def honeycomb(X, Y, r, seed, light=LIGHT_R):
    """Beeswax comb, a little irregular like a real frame: pale capped cells in clusters, glossy honey in most,
    a few empty ones. Returns rgb and the per-pixel honey mask."""
    wx = (fbm(H, W, 5, 3, seed + 10) - 0.5) * 9
    wy = (fbm(H, W, 5, 3, seed + 11) - 0.5) * 9
    Xw, Yw = X + wx, Y + wy
    q, s, ccx, ccy, d, a = hex_cells(Xw, Yw, r, 11.0, 7.0)
    dx, dy = Xw - ccx, Yw - ccy
    hv = cell_rand(q, s, seed)
    hv2 = cell_rand(q + 7, s - 3, seed + 1)
    clus = fbm(H, W, 3.2, 3, seed + 2)
    cl = clus[np.clip(ccy.astype(int), 0, H - 1), np.clip(ccx.astype(int), 0, W - 1)]
    capped = (cl + 0.22 * (hv - 0.5)) > 0.615
    empty = (~capped) & (hv2 < 0.05)
    honey = ~capped & ~empty
    w2 = 3.4 + 0.8 * fbm(H, W, 30, 2, seed + 12)
    wall = sstep(w2 + 0.9, w2 - 0.9, d)
    # rounded distance inside the cell (no ridges along the diagonals)
    ds = a - smax3(np.abs(dx), np.abs(0.5 * dx + 0.8660254 * dy), np.abs(-0.5 * dx + 0.8660254 * dy), 2.2)
    di = np.maximum(ds - w2, 0)
    t = np.clip(di / (a - w2), 0, 1)
    h_wall = 1.0 - 0.22 * np.clip(d / w2, 0, 1.4) ** 2
    h_cap = 0.80 + 0.12 * np.sqrt(t) + 0.03 * (fbm(H, W, 110, 2, seed + 3) - 0.5)
    h_hon = 0.58 + 0.16 * np.exp(-di / 3.2)
    h_emp = 0.10 + 0.70 * np.exp(-di / 9.0)
    h_in = np.where(capped, h_cap, np.where(empty, h_emp, h_hon))
    hgt = wall * h_wall + (1 - wall) * h_in
    n = normals(blur(hgt, 0.9), 8.0)
    dif = lambert(n, light)
    sp_soft = spec(n, light, 14)
    # wax walls
    wax = ramp(np.clip(0.22 + 0.78 * dif, 0, 1), [(0.0, hexc('6E4410')), (0.35, hexc('B57B22')), (0.62, hexc('E0AA42')), (0.82, hexc('F6D57F')), (1.0, hexc('FFF2C8'))])
    wax = wax * (0.93 + 0.12 * fbm(H, W, 70, 2, seed + 4))[..., None]
    # caps: pale beeswax, matte, slightly domed, a faint ring where they meet the wall
    cap = C('#F3D488')[None, None, :] * (0.60 + 0.50 * dif)[..., None] * (0.95 + 0.08 * fbm(H, W, 140, 2, seed + 5))[..., None]
    cap = cap * (1 - 0.12 * np.exp(-di / 2.5))[..., None] + (sp_soft * 0.10)[..., None]
    # honey: deep amber, darker toward the light side, glowing where light comes back through it,
    # with the reflection of a bright window in the upper left of every cell
    u, v = dx / a, dy / a
    glowk = np.clip(0.55 * (u + v) + 0.35, 0, 1) ** 1.6
    hcol = ramp(np.clip(0.18 + 0.55 * t + 0.0 * u, 0, 1), [(0.0, hexc('EBA53A')), (0.45, hexc('C9701A')), (1.0, hexc('8E4208'))])
    hcol = hcol * (1 - 0.18 * np.clip(-(u + v), 0, 1))[..., None]
    hcol = hcol + C('#FFB23C')[None, None, :] * (0.55 * glowk * (t > 0.05))[..., None]
    win = np.exp(-(((u + 0.34) / 0.20) ** 2 + ((v + 0.36) / 0.13) ** 2)) * 0.85 + np.exp(-(((u + 0.12) / 0.07) ** 2 + ((v + 0.44) / 0.06) ** 2)) * 0.6
    hcol = hcol + (win * (t > 0.08))[..., None] * C('#FFF6DE')
    hcol = hcol * (1 - 0.30 * np.exp(-di / 2.2))[..., None]
    # empty cells: amber wax floor in shadow
    ecol = ramp(np.clip(1 - t, 0, 1), [(0.0, hexc('8A5414')), (0.6, hexc('B07428')), (1.0, hexc('D9A048'))]) * (0.68 + 0.42 * dif)[..., None]
    inside = np.where(capped[..., None], cap, np.where(empty[..., None], ecol, hcol))
    img = wall[..., None] * wax + (1 - wall)[..., None] * inside
    return np.clip(img, 0, 1), (honey & (wall < 0.5)).astype(F)


def honey_layer(img, m, seed, thick=9.0, light=LIGHT_R, glow_k=0.5):
    """Clear amber honey poured over a surface: it tints what is under it by its thickness, with a hard gloss,
    a bright rim and a warm caustic glow on the surface below."""
    hgt = bevel(m, thick) * 1.0
    hgt = blur(hgt, 1.2)
    n = normals(hgt, 7.0)
    tk = np.clip(hgt, 0, 1) * (0.85 + 0.3 * fbm(H, W, 40, 2, seed))
    T = np.exp(-tk[..., None] * np.array([0.35, 1.15, 3.2], F) * 1.6)
    scat = C('#C9711A')[None, None, :] * (1 - T) * 0.55
    col = img * T + scat
    sp1 = spec(n, light, 220) * 1.3
    sp2 = spec(n, unit3((0.5, -0.3, 0.8)), 60) * 0.25
    rim = np.clip(blur(m, 1.0) - blur(m, 3.5), 0, 1) * 0.25
    col = col + (sp1 + sp2)[..., None] + rim[..., None] * C('#FFD27A')
    # caustic: light focused through the honey lands just below and to the right of it
    ca = blur(shift(m, 4, 9), 6) * (1 - m) * glow_k
    out = img * (1 + ca[..., None] * C('#FFB54A') * 0.9)
    out = comp(out, np.clip(col, 0, 1), np.clip(m, 0, 1))
    return np.clip(out, 0, 1)


def drip_mask(x0, y0, L, w, bulb, lean=0.0):
    """A honey drip hanging from (x0, y0): a narrowing stem and a round bead at the end."""
    def fn(d, s):
        pts = []
        n = 24
        for i in range(n + 1):
            u = i / n
            yy = y0 - 6 + (L - bulb * 0.6) * u
            ww = w * (1.0 - 0.45 * u) + 2.5 * (1 - u) ** 3 * w
            pts.append((x0 + lean * u * u - ww / 2, yy))
        for i in range(n, -1, -1):
            u = i / n
            yy = y0 - 6 + (L - bulb * 0.6) * u
            ww = w * (1.0 - 0.45 * u) + 2.5 * (1 - u) ** 3 * w
            pts.append((x0 + lean * u * u + ww / 2, yy))
        d.polygon(P(pts, s), fill=255)
        bx, by = x0 + lean, y0 - 6 + L - bulb * 0.55
        d.ellipse([(bx - bulb) * s, (by - bulb * 1.08) * s, (bx + bulb) * s, (by + bulb * 1.02) * s], fill=255)
    return M(fn)


def ovate(x0, y0, ang, L, wd, n=18):
    """Ovate leaf outline from its base along angle ang: broadest below the middle, a short point."""
    d = np.array([np.cos(ang), np.sin(ang)], F)
    nv = np.array([-d[1], d[0]], F)
    ts = np.linspace(0, 1, n)
    prof = np.sin(np.pi * ts ** 0.8) ** 0.85 * (1 - 0.18 * ts)
    side1 = [(x0 + d[0] * L * t + nv[0] * wd * p, y0 + d[1] * L * t + nv[1] * wd * p) for t, p in zip(ts, prof)]
    side2 = [(x0 + d[0] * L * t - nv[0] * wd * p, y0 + d[1] * L * t - nv[1] * wd * p) for t, p in zip(ts, prof)]
    return side1 + side2[::-1]


def sidr_leaf(img, X, Y, x0, y0, ang, L, wd, seed, under=False):
    """A glossy Sidr leaf with its three veins from the base; under=True shows the paler underside."""
    pts = ovate(x0, y0, ang, L, wd)
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    bx0, bx1 = int(max(0, min(xs) - 12)), int(min(W, max(xs) + 14))
    by0, by1 = int(max(0, min(ys) - 12)), int(min(H, max(ys) + 16))
    if bx1 <= bx0 or by1 <= by0:
        return img
    m = poly(pts)
    sub = (slice(by0, by1), slice(bx0, bx1))
    d = np.array([np.cos(ang), np.sin(ang)], F)
    nv = np.array([-d[1], d[0]], F)
    xx, yy = X[sub] - x0, Y[sub] - y0
    u = (xx * d[0] + yy * d[1]) / L
    v = (xx * nv[0] + yy * nv[1]) / wd
    base = C('#9DB56A') if under else C('#3F6A26')
    lite = C('#C7D69A') if under else C('#6E9A3E')
    side = np.clip(0.5 + 0.9 * v, 0, 1)
    col = base[None, None, :] * (1 - side)[..., None] + lite[None, None, :] * side[..., None]
    col = col * (0.9 + 0.18 * np.clip(1 - np.abs(v), 0, 1))[..., None]
    if not under:
        gl = np.exp(-((v - 0.35) / 0.22) ** 2) * np.exp(-((u - 0.4) / 0.28) ** 2) * 0.32
        col = col + gl[..., None]
    veins = np.zeros_like(u)
    for k in (-1, 0, 1):
        curve = k * 0.62 * np.sin(np.pi * np.clip(u, 0, 1) * 0.9) ** 0.9 * (1 - 0.25 * u)
        veins = np.maximum(veins, np.exp(-((v - curve) * wd / 1.0) ** 2) * (u > 0.02) * (u < (0.96 if k == 0 else 0.8)))
    col = col * (1 + 0.35 * veins[..., None]) if not under else col * (1 - 0.12 * veins[..., None])
    full = np.zeros_like(img)
    full[sub] = col
    img = shadow(img, m, 3, 6, 4, 0.32, color=(0.25, 0.13, 0.02))
    return comp(img, np.clip(full, 0, 1), m)


def bee(img, pile_fn, cx, cy, ang, k=1.0, flying=False, seed=0):
    """A honeybee seen from above, pointing along ang (radians), about 74*k px long."""
    ca, sa = np.cos(ang), np.sin(ang)
    g = lambda u, v: (cx + (u * ca - v * sa) * k, cy + (u * sa + v * ca) * k)
    X, Y = grid(H, W)
    # wings first (they sit under the body seen from above only at the root; drawn translucent over it later)
    wings = []
    for sg in (-1, 1):
        for (ru, rv, L, wd, wa) in ((-6, 5, 30, 11, 0.62), (-2, 4, 21, 8, 0.95)):
            a0 = ang + np.pi + sg * wa * (1.25 if flying else 1.0)
            r0 = g(ru, sg * rv)
            wings.append(((r0[0] + np.cos(a0) * L * k * 0.5, r0[1] + np.sin(a0) * L * k * 0.5), L * k * 0.5, wd * k * 0.5, a0))
    # legs
    legs = M(lambda d, s: [line(d, s, [g(u, sg * 6), g(u + du, sg * 15), g(u + du * 1.6, sg * 22)], 1.6 * k)
                            for sg in (-1, 1) for (u, du) in ((-12, -6), (-5, 1), (2, 8))])
    img = shadow(img, legs, 2, 4, 2, 0.2)
    img = comp(img, np.zeros_like(img) + C('#2A1A0C'), legs * 0.9)
    p = Pile()
    abdomen_c = g(16, 0)
    p.add(*abdomen_c, 20 * k, 13 * k, ang, '#D99A2B', 0.9, 0.35)
    p.add(*g(-5, 0), 12.5 * k, 11.5 * k, ang, '#A8691F', 0.8, 0.15)
    p.add(*g(-19, 0), 8.5 * k, 9.5 * k, ang, '#2A1A0C', 0.7, 0.08)
    img = shadow(img, p.a, 3, 7, 5, 0.35, color=(0.2, 0.1, 0.0))
    # stripes on the abdomen and fuzz on the thorax
    u = ((X - cx) * ca + (Y - cy) * sa) / k
    stripes = (np.sin((u - 8) * 2 * np.pi / 8.6) > 0.15).astype(F) * (u > 6) * (u < 35)
    stripes = blur(stripes, 0.9)
    rgb = p.rgb * (1 - 0.72 * stripes * (np.hypot(X - abdomen_c[0], Y - abdomen_c[1]) < 22 * k))[..., None]
    fuzz = (fbm(H, W, 220, 1, seed) - 0.5) * 0.25 * (np.hypot(X - g(-5, 0)[0], Y - g(-5, 0)[1]) < 13 * k)
    rgb = rgb * (1 + fuzz[..., None])
    img = comp(img, np.clip(rgb, 0, 1), p.a)
    # eyes
    eyes = M(lambda d, s: [ellipse(d, s, *g(-21, sg * 5.5), 3.6 * k, 3.6 * k, fill=255) for sg in (-1, 1)])
    img = comp(img, np.zeros_like(img) + C('#140C06'), eyes * 0.9)
    # antennae
    ant = M(lambda d, s: [line(d, s, bez(g(-25, sg * 3), g(-34, sg * 4), g(-38, sg * 11), 12), 1.3 * k) for sg in (-1, 1)])
    img = comp(img, np.zeros_like(img) + C('#22160A'), ant * 0.85)
    # wings: clear film with a pale sheen and dark veins
    for (c0, L, wd, a0) in wings:
        wm = M(lambda d, s, c0=c0, L=L, wd=wd, a0=a0: d.polygon(P([(c0[0] + L * np.cos(t) * np.cos(a0) - wd * np.sin(t) * np.sin(a0),
                                                                        c0[1] + L * np.cos(t) * np.sin(a0) + wd * np.sin(t) * np.cos(a0)) for t in np.linspace(0, 2 * np.pi, 40)], s), fill=255))
        if flying:
            wm = blur(wm, 2.2)
        edge = np.clip(wm - blur(wm, 1.3), 0, 1) * 2
        img = img * (1 - 0.12 * wm[..., None]) + (wm * 0.42)[..., None] * C('#F4F8FF')
        img = comp(img, np.zeros_like(img) + C('#3A2A1A'), np.clip(edge, 0, 1) * 0.5)
    return np.clip(img, 0, 1)


def sidr_sprig(img, X, Y, ctrl, seed, n_leaves=9, fruit=True, flip=1.0, size=1.0):
    """A zig-zag Sidr twig with alternate leaves, little thorns, clusters of tiny flowers and kanar fruits."""
    r = rng(seed)
    pts = np.array(bez3(*ctrl, 160), F)
    p, t, nrm, s = path_frame(pts)
    Lt = s[-1]
    twig = []
    for i in range(len(p)):
        zig = 3.0 * np.sin(s[i] / 26.0 * np.pi)
        twig.append(tuple(p[i] + nrm[i] * zig))
    tw = M(lambda d, s_: line(d, s_, twig, 4.6 * size))
    img = shadow(img, tw, 3, 6, 4, 0.3, color=(0.25, 0.12, 0.0))
    bark = C('#7C5A3C')[None, None, :] * (0.85 + 0.3 * fbm(H, W, 80, 2, seed + 1))[..., None]
    img = comp(img, np.clip(bark, 0, 1), tw)
    nodes = np.linspace(0.06, 0.96, n_leaves)
    leaves, fruits = [], []
    for j, u in enumerate(nodes):
        i = int(u * (len(p) - 1))
        side = 1 if j % 2 == 0 else -1
        ta = np.arctan2(t[i][1], t[i][0])
        a = ta + side * flip * (0.75 + 0.25 * r.random())
        L = (42 + 12 * r.random()) * size * (1 - 0.25 * u)
        leaves.append((p[i][0], p[i][1], a, L, L * 0.36, r.random() < 0.18))
        # thorn pair at the node
        if fruit and r.random() < 0.6:
            fa = ta - side * flip * (0.9 + 0.4 * r.random())
            fd = 15 + 8 * r.random()
            fruits.append((p[i][0] + np.cos(fa) * fd * size, p[i][1] + np.sin(fa) * fd * size, (8.5 + 3.5 * r.random()) * size))
    for (x0, y0, a, L, wd, under) in leaves:
        img = sidr_leaf(img, X, Y, x0, y0, a, L, wd, seed + int(x0), under)
    if fruits:
        cols = ['#C9C25A', '#E5BE48', '#E09A34', '#C66A2A', '#9A4A22']
        pile = Pile()
        for (fx, fy, fr) in fruits:
            pile.add(fx, fy, fr, fr * 0.94, r.random() * 3, cols[r.integers(0, len(cols))], 0.9, 0.55)
        img = shadow(img, pile.a, 3, 6, 4, 0.35, color=(0.25, 0.1, 0.0))
        img = comp(img, np.clip(pile.rgb, 0, 1), pile.a)
        # tiny flower clusters at a few nodes
        fl = Pile()
        for (fx, fy, fr) in fruits[::2]:
            for k in range(5):
                aa = r.random() * 6.28
                dd = fr * (1.3 + r.random())
                fl.add(fx + np.cos(aa) * dd, fy + np.sin(aa) * dd, 3.2 * size, 3.2 * size, 0, '#D8D87A', 0.6, 0.3)
        img = comp(img, np.clip(fl.rgb, 0, 1), fl.a * 0.95)
    return img


def d_sidr():
    X, Y = grid(H, W)
    # ---- the comb, lit from the top left, a little warmer and brighter toward the light
    img, hmask = honeycomb(X, Y, 37.0, 4101)
    lightfall = 0.86 + 0.24 * np.clip(1 - (X / W * 0.45 + Y / H * 0.75), 0, 1)
    img = img * lightfall[..., None]
    # ---- the hexagonal label (inside the part of the card a phone shows)
    hexp = [(450, 392), (800, 594), (800, 1126), (450, 1328), (100, 1126), (100, 594)]
    lab = rounded(poly(hexp), 16)
    img = shadow(img, lab, 0, 12, 16, 0.55, color=(0.22, 0.1, 0.0))
    img = shadow(img, lab, 0, 3, 3, 0.35, color=(0.2, 0.08, 0.0))
    card = paper(H, W, 4110, 'FBF2DC')
    card = card * (0.97 + 0.05 * np.clip(1 - Y / H, 0, 1))[..., None]
    card = card * (1 - 0.05 * np.clip((np.hypot(X - 450, Y - 860) - 260) / 300, 0, 1))[..., None]
    img = comp(img, card, lab)
    edge = np.clip(lab - blur(lab, 1.5), 0, 1)
    img = img * (1 - 0.25 * edge[..., None])
    # ---- gold rules inside the label, and a gold bee and hexagon trio at the top
    rule1 = M(lambda d, s: d.line(P(inset_poly(hexp, 20) + [inset_poly(hexp, 20)[0]], s), fill=255, width=int(3.0 * s), joint='curve'))
    rule2 = M(lambda d, s: d.line(P(inset_poly(hexp, 29) + [inset_poly(hexp, 29)[0]], s), fill=255, width=int(1.3 * s), joint='curve'))
    img = foil(img, np.clip(rule1 + rule2, 0, 1), 'gold', width=1.6, seed=4111, sh=(1, 2, 2, 0.25))

    def trio(d, s):
        for (hx, hy) in ((450, 488), (431, 521), (469, 521)):
            pts = [(hx + 17 * np.cos(np.pi / 6 + i * np.pi / 3), hy + 17 * np.sin(np.pi / 6 + i * np.pi / 3)) for i in range(6)]
            d.line(P(pts + [pts[0]], s), fill=255, width=int(2.4 * s), joint='curve')
    img = foil(img, M(trio), 'gold', width=1.6, seed=4112, sh=(1, 2, 2, 0.22))
    # ---- honey seeping over the top edges of the label from the comb, with drips
    top_l = lambda x: 594 - (x - 100) * (202 / 350)
    top_r = lambda x: 392 + (x - 450) * (202 / 350)
    edge_y = lambda x: top_l(x) if x <= 450 else top_r(x)

    def pour(d, s):
        xs = np.linspace(165, 748, 110)
        r = rng(4120)
        wav = 9 + 8 * np.sin(xs / 41.0) + 5 * np.sin(xs / 14.0 + 1.3) + r.normal(0, 1.0, len(xs))
        env = np.clip(np.minimum(xs - 165, 748 - xs) / 40.0, 0, 1)
        upper = [(x, edge_y(x) - 30) for x in xs]
        lower = [(x, edge_y(x) + max(1.0, w * e)) for x, w, e in zip(xs[::-1], wav[::-1], env[::-1])]
        d.polygon(P(upper + lower, s), fill=255)
    pm = sstep(0.35, 0.65, blur(M(pour), 1.6))
    for (x0, L, w, b, lean) in ((226, 70, 15, 10.5, -1.0), (318, 36, 12, 8.5, 0.0), (588, 88, 16, 11.5, 1.5), (676, 50, 13, 9.0, 0.5)):
        pm = np.maximum(pm, drip_mask(x0, edge_y(x0) + 6, L, w, b, lean))
    pm = pm * np.clip(blur((lab > 0.5).astype(F), 1.2) * 1.4, 0, 1)
    img = honey_layer(img, np.clip(pm, 0, 1), 4121, thick=9.0, glow_k=0.22)
    # ---- a small gold hexagon between two rules under the text
    hx6 = [(450 + 11 * np.cos(np.pi / 6 + i * np.pi / 3), 1238 + 11 * np.sin(np.pi / 6 + i * np.pi / 3)) for i in range(6)]
    orn = M(lambda d, s: (d.line(P(hx6 + [hx6[0]], s), fill=255, width=int(2.2 * s), joint='curve'),
                          line(d, s, [(388, 1238), (430, 1238)], 1.5), line(d, s, [(470, 1238), (512, 1238)], 1.5)))
    img = foil(img, orn, 'gold', width=1.6, seed=4113, sh=(1, 2, 2, 0.22))
    # ---- Sidr sprigs: a big one across the bottom left corner of the label, a smaller one on the comb up top
    img = sidr_sprig(img, X, Y, [(-40, 1600), (110, 1470), (250, 1350), (420, 1300)], 4130, n_leaves=12, size=1.3)
    img = sidr_sprig(img, X, Y, [(860, 96), (790, 170), (720, 205), (640, 292)], 4131, n_leaves=8, flip=-1.0, size=1.05)
    # ---- bees: one landing on the comb at the bottom right, one flying in at the top left
    img = bee(img, None, 700, 1430, np.radians(-128), 1.3, False, 4140)
    img = bee(img, None, 205, 285, np.radians(28), 1.2, True, 4141)
    # ---- warm light and a soft vignette
    img = img * (1 + 0.07 * np.exp(-((X - 220) ** 2 + (Y - 260) ** 2) / (2 * 430.0 ** 2)))[..., None]
    return finish(img, 0.2, 0.01, 4199)


# ------------------------------------------------------------------ Egyptian: sugared almonds for the katb, a macro heap of pastel dragees with jasmine, a few tumbling out of focus
DRAGEE = ['#FBF8F3', '#F6CAD3', '#CDE9DB', '#DDD3F2', '#D2E4F4', '#F7E7B6', '#FBF8F3', '#F6CAD3', '#FBF8F3']


def _rgbmix(a, b, t):
    return a * (1 - t) + b * t


def sugar_layer(items, seed, light=unit3((-0.42, -0.66, 0.62))):
    """Big sugared almonds, back to front. items: (cx, cy, rx, ry, ang, colour). Each is almond shaped (fuller at
    one end), with soft wrapped light, colour-rich shadows, a satin sheen, a small crisp highlight, a pale rim where
    the sugar lets light through, and a fine orange-peel surface. Returns rgb and alpha."""
    rgb = np.zeros((H, W, 3), F)
    acc = np.zeros((H, W), F)
    rr = rng(seed)
    bump_big = fbm(H, W, 150, 2, seed)
    for (cx, cy, rx, ry, ang, col) in items:
        R = int(rx + 4)
        x0, x1 = int(max(0, np.floor(cx - R))), int(min(W, np.ceil(cx + R)))
        y0, y1 = int(max(0, np.floor(cy - R))), int(min(H, np.ceil(cy + R)))
        if x1 - x0 < 3 or y1 - y0 < 3:
            continue
        ss = 2
        yy, xx = np.mgrid[0:(y1 - y0) * ss, 0:(x1 - x0) * ss].astype(F)
        px, py = (xx + 0.5) / ss + x0 - cx, (yy + 0.5) / ss + y0 - cy
        ca, sa = np.cos(ang), np.sin(ang)
        u = (px * ca + py * sa) / rx
        v = (-px * sa + py * ca) / ry
        w = np.sqrt(np.clip(1 - u * u, 0, 1)) * (1 + 0.14 * u) / 1.03
        q = 1 - (v / np.maximum(w, 1e-3)) ** 2
        inside = (q > 0) & (w > 1e-3) & (np.abs(u) < 1)
        q = np.where(inside, q, 0)
        z = np.sqrt(np.clip(q, 0, 1)) * np.sqrt(np.clip(1 - u * u, 0, 1)) * ry * 0.9
        gy, gx = np.gradient(z, 1.0 / ss)
        n = np.dstack([-gx, -gy, np.ones_like(z)])
        n /= np.linalg.norm(n, axis=2, keepdims=True)
        bump = cv2.resize(bump_big[y0:y1, x0:x1], ((x1 - x0) * ss, (y1 - y0) * ss))
        n[..., 0] += (bump - 0.5) * 0.10
        n /= np.linalg.norm(n, axis=2, keepdims=True)
        dif = np.clip(((n * light).sum(2) + 0.45) / 1.45, 0, 1)
        hv = unit3(light + np.array([0, 0, 1], F))
        nh = np.clip((n * hv).sum(2), 0, 1)
        if col in ('gold', 'silver'):
            from kit import GOLD as _G, SILVER as _S
            env = 0.5 + 0.5 * np.sin(n[..., 0] * 4.6 + n[..., 1] * 2.4)
            o = ramp(np.clip((0.16 if col == 'gold' else 0.34) + 0.6 * dif + 0.24 * env, 0, 1), _G if col == 'gold' else _S)
            o = o + (nh ** 60 * 0.9)[..., None]
        else:
            c = C(col)
            lit = np.clip(c * 1.04 + 0.03, 0, 1)
            sh = c * np.array([0.84, 0.80, 0.86], F) * 0.94 + np.array([0.02, 0.0, 0.03], F)
            o = _rgbmix(sh[None, None, :], lit[None, None, :], dif[..., None])
            o = o + (nh ** 9 * 0.16 + nh ** 70 * 0.42)[..., None]
            rim = (1 - np.clip(n[..., 2], 0, 1)) ** 3
            o = o + (rim * 0.20)[..., None] * c
        al = np.clip(np.minimum(q * 16, (1 - np.abs(u)) * rx * 0.9), 0, 1) * inside
        o = cv2.resize(o.astype(F), (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA)
        al = cv2.resize(al.astype(F), (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA)
        sl = (slice(y0, y1), slice(x0, x1))
        # a soft occlusion where this almond sits over the ones behind it
        occ = blur(acc[sl] * al, 3.0) * 0.0
        rgb[sl] = rgb[sl] * (1 - al[..., None]) + o * al[..., None]
        acc[sl] = acc[sl] + al * (1 - acc[sl])
    return np.clip(rgb, 0, 1), acc


def heap_items(n, ridge, y_hi, k, seed_, pal):
    """Densely packed almonds under a ridge line, sorted back to front."""
    rr = rng(seed_)
    out = []
    tries = 0
    while len(out) < n and tries < n * 60:
        tries += 1
        x = rr.uniform(-50, W + 50)
        top = ridge(x)
        y = rr.uniform(top, y_hi)
        rx = rr.uniform(46, 58) * k * (0.9 + 0.2 * (y - top) / max(1, y_hi - top))
        if any(np.hypot(x - o[0], (y - o[1]) * 1.25) < (rx + o[2]) * 0.62 for o in out):
            continue
        end_on = rr.random() < 0.22
        ry = rx * (rr.uniform(0.78, 0.9) if end_on else rr.uniform(0.6, 0.68))
        out.append((x, y, rx, ry, rr.uniform(-np.pi, np.pi), pal[rr.integers(0, len(pal))]))
    out.sort(key=lambda t: t[1])
    return out


def d_malbas():
    X, Y = grid(H, W)
    r = rng(4301)
    # ---- a blush backdrop melting into ivory, with a few soft lights far behind
    img = ramp(np.clip(Y / 1250, 0, 1), [(0.0, hexc('F7E6DF')), (0.55, hexc('F3D9D3')), (1.0, hexc('EBC8C4'))])
    img = img + (np.exp(-((X - 250) ** 2 + (Y - 260) ** 2) / (2 * 560.0 ** 2)) * 0.05)[..., None] * C('#FFF6EE')
    img = img * (1 + 0.025 * (fbm(H, W, 3, 3, 4302) - 0.5))[..., None]
    bok = np.zeros((H, W), F)
    for _ in range(18):
        bx, by = r.uniform(-40, W + 40), r.uniform(-60, 1160)
        if 150 < bx < 750 and 220 < by < 1120:
            continue
        br = r.uniform(20, 60)
        bok = bok + np.clip((br - np.hypot(X - bx, Y - by)) / 3.0, 0, 1) * r.uniform(0.04, 0.09)
    img = img + blur(bok, 4)[..., None] * C('#FFF8F0')
    # ---- a pale silk surface the almonds rest on, its far edge lost in the blur
    surf = sstep(1236, 1330, Y)
    silk = ramp(np.clip((Y - 1230) / 370, 0, 1), [(0, hexc('F1D5D0')), (1, hexc('E8C3BF'))])
    silk = silk * (1 + 0.04 * np.sin((X * 0.012 + Y * 0.03) + 2 * fbm(H, W, 2, 2, 4304)))[..., None]
    img = img * (1 - surf[..., None]) + silk * surf[..., None]
    # ---- the heap: back row softened by depth of field, then the main heap, then jasmine on it
    ridge_b = lambda x: 1200 + 100 * ((x - 430) / 480.0) ** 2 + 14 * np.sin(x / 60.0)
    ridge_m = lambda x: 1232 + 120 * ((x - 450) / 470.0) ** 2 + 18 * np.sin(x / 70.0 + 1)
    back = heap_items(40, ridge_b, 1330, 0.74, 4310, DRAGEE)
    b_rgb, b_a = sugar_layer(back, 4311)
    img = shadow(img, b_a, 4, 10, 10, 0.16, color=(0.45, 0.2, 0.22))
    img = comp(img, blur(b_rgb * b_a[..., None], 3.0) / np.maximum(blur(b_a, 3.0)[..., None], 1e-3), blur(b_a, 3.0))
    main = heap_items(95, ridge_m, 1640, 1.0, 4312, DRAGEE)
    rr = rng(4316)
    for i in rr.choice(len(main), 9, replace=False):
        x, y, rx, ry, ang, _ = main[i]
        main[i] = (x, y, rx * 0.92, ry * 0.92, ang, 'gold' if rr.random() < 0.6 else 'silver')
    m_rgb, m_a = sugar_layer(main, 4313)
    img = shadow(img, m_a, 5, 12, 9, 0.28, color=(0.45, 0.18, 0.22))
    img = comp(img, m_rgb, m_a)
    front = [(96, 1592, 74, 48, 0.5, '#F6CAD3'), (812, 1580, 70, 46, -0.4, '#CDE9DB'), (470, 1640, 78, 52, 0.1, '#FBF8F3')]
    f_rgb, f_a = sugar_layer(front, 4314)
    fb = 9.0
    img = comp(img, np.clip(blur(f_rgb * f_a[..., None], fb) / np.maximum(blur(f_a, fb)[..., None], 1e-3), 0, 1), np.clip(blur(f_a, fb) * 1.05, 0, 1))
    # ---- three almonds tumbling down out of focus near the top
    fall = [(172, 226, 46, 30, 0.8, '#DDD3F2'), (738, 168, 52, 34, -0.5, '#F6CAD3'), (572, 104, 32, 21, 1.3, '#F7E7B6')]
    t_rgb, t_a = sugar_layer(fall, 4315)
    for (fb2, sel) in ((7.0, [0, 1]), (4.0, [2])):
        mk = np.zeros((H, W), F)
        for i in sel:
            cx, cy, rx, ry, ang, col = fall[i]
            mk = np.maximum(mk, (np.hypot(X - cx, Y - cy) < rx + 4).astype(F))
        aa = blur_xy(t_a * mk, fb2 * 0.7, fb2 * 1.4)
        cc = blur_xy(t_rgb * (t_a * mk)[..., None], fb2 * 0.7, fb2 * 1.4)
        img = comp(img, np.clip(cc / np.maximum(aa[..., None], 1e-3), 0, 1), np.clip(aa, 0, 1))
    img = img * (1 + 0.03 * np.exp(-((X - 300) ** 2 + (Y - 420) ** 2) / (2 * 520.0 ** 2)))[..., None]
    return finish(img, 0.15, 0.008, 4399)


# ------------------------------------------------------------------ Saudi: a risograph poster of Najdi motifs in a grid of tiles over cream paper
RISO = {'terra': '#E0613A', 'sun': '#F0AE3A', 'teal': '#1F7F7A', 'blue': '#2E4E8F'}


class Riso:
    """Flat inks printed one over another on paper: each ink is a mask, slightly off register, with the uneven,
    speckled coverage of a stencil duplicator. Overlaps multiply like real overprinting."""

    def __init__(self, seed):
        self.seed = seed
        self.layers = {k: np.zeros((H, W), F) for k in RISO}

    def add(self, ink, m):
        self.layers[ink] = np.maximum(self.layers[ink], m)

    def cut(self, ink, m):
        self.layers[ink] = self.layers[ink] * (1 - m)

    def print(self, paper_img):
        out = paper_img.copy()
        offs = {'terra': (2, -1), 'sun': (-1, 2), 'teal': (-2, 0), 'blue': (1, 1)}
        for i, k in enumerate(('sun', 'terra', 'teal', 'blue')):
            m = shift(self.layers[k], *offs[k])
            dens = 0.91 + 0.09 * fbm(H, W, 7, 3, self.seed + i)
            r_ = rng(self.seed + 20 + i)
            pin = blur((r_.random((H, W)) > 0.993).astype(F), 0.6) * 2.2          # pinholes where the stencil missed
            fine = 1 - 0.10 * (fbm(H, W, 420, 1, self.seed + 10 + i) - 0.5) - 0.06 * (fbm(H, W, 60, 2, self.seed + 30 + i) - 0.5)
            a = np.clip(m * dens * fine * (1 - np.clip(pin, 0, 0.8)), 0, 1)
            ink = C(RISO[k])
            out = out * (1 - a[..., None] * (1 - ink[None, None, :]))
        return out


def tri_row(d, s, x0, x1, y_base, h, w, up=True):
    n = int(round((x1 - x0) / w))
    w = (x1 - x0) / n
    for i in range(n):
        a = x0 + i * w
        pts = [(a, y_base), (a + w / 2, y_base - h if up else y_base + h), (a + w, y_base)]
        d.polygon(P(pts, s), fill=255)


def d_najdmod():
    X, Y = grid(H, W)
    paper_img = paper(H, W, 4401, 'F3E8D3')
    paper_img = paper_img * (1 - 0.03 * (fbm(H, W, 4, 3, 4402) - 0.5))[..., None]
    rs = Riso(4410)
    rect = lambda x0, y0, x1, y1: M(lambda d, s: d.rectangle([x0 * s, y0 * s, x1 * s, y1 * s], fill=255))
    # tile frames: a wide one and a square on top, three squares below
    T1, T2 = (60, 60, 576, 312), (588, 60, 840, 312)
    T3, T4, T5 = (60, 324, 312, 576), (324, 324, 576, 576), (588, 324, 840, 576)
    # ---- T1: a Najdi wall and watchtower under a big sun, teal sky
    x0, y0, x1, y1 = T1
    rs.add('teal', rect(x0, y0, x1, y1))
    sun = M(lambda d, s: ellipse(d, s, 452, 150, 70, 70, fill=255))
    rs.cut('teal', sun)
    rs.add('sun', sun)
    wall = M(lambda d, s: (d.rectangle([x0 * s, 216 * s, x1 * s, y1 * s], fill=255), tri_row(d, s, x0, x1, 217, 22, 34)))
    tower = M(lambda d, s: (d.polygon(P([(112, y1), (124, 132), (222, 132), (234, y1)], s), fill=255), tri_row(d, s, 120, 226, 133, 20, 26)))
    body = np.clip(wall + tower, 0, 1)
    rs.cut('teal', body)
    rs.cut('sun', body)
    rs.add('terra', body)
    holes = M(lambda d, s: ([d.polygon(P([(cx - 9, 170), (cx + 9, 170), (cx, 186)], s), fill=255) for cx in (150, 173, 196)] +
                            [d.polygon(P([(cx - 10, 248), (cx + 10, 248), (cx, 266)], s), fill=255) for cx in (300, 330, 520)] +
                            [d.rounded_rectangle([392 * s, 238 * s, 438 * s, y1 * s], radius=22 * s, fill=255)]))
    rs.cut('terra', holes)
    rs.add('blue', holes)
    # ---- T2: a date palm on mustard, with red dates
    x0, y0, x1, y1 = T2
    rs.add('sun', rect(x0, y0, x1, y1))
    cxp = 714

    def palm(d, s):
        trunk = [(cxp - 11, y1), (cxp - 5, 152), (cxp + 5, 152), (cxp + 12, y1)]
        d.polygon(P(trunk, s), fill=255)
        for k, a in enumerate(np.linspace(-np.pi * 0.97, -np.pi * 0.03, 7)):
            L = 96 if k in (0, 6) else 84 if k in (1, 5) else 74
            droop = 34 if k in (0, 6) else 14 if k in (1, 5) else 0
            tip = (cxp + np.cos(a) * L, 148 + np.sin(a) * L * 0.72 + droop)
            ctrl = (cxp + np.cos(a) * L * 0.55, 148 + np.sin(a) * L * 0.72 - 20)
            mid = bez((cxp, 148), ctrl, tip, 24)
            mid = np.array(mid, F)
            tg = np.gradient(mid, axis=0)
            tg /= np.maximum(np.linalg.norm(tg, axis=1, keepdims=True), 1e-6)
            nv = np.stack([-tg[:, 1], tg[:, 0]], 1)
            ts = np.linspace(0, 1, len(mid))
            wd = 13 * np.sin(np.pi * np.clip(ts * 0.9 + 0.1, 0, 1)) ** 0.7
            up = mid + nv * wd[:, None]
            lo = mid - nv * wd[:, None] * 0.35
            d.polygon(P([tuple(v) for v in np.vstack([up, lo[::-1]])], s), fill=255)
    pm = M(palm)
    rs.cut('sun', pm * 0.0)
    rs.add('teal', pm)
    dates = M(lambda d, s: [ellipse(d, s, cxp + dx, 168 + dy, 7, 8, fill=255) for dx, dy in ((-17, 4), (-7, 10), (7, 9), (17, 3), (-11, 21), (1, 23), (12, 18))])
    rs.add('terra', dates)
    # ---- T3: the dallah and a finjan in cream on blue
    x0, y0, x1, y1 = T3
    rs.add('blue', rect(x0, y0, x1, y1))

    def dallah(d, s):
        cx, base = 192, 540
        body = [(cx - 52, base), (cx - 56, base - 30), (cx - 46, base - 70), (cx - 22, base - 96), (cx - 16, base - 128), (cx - 30, base - 140),
                (cx + 30, base - 140), (cx + 16, base - 128), (cx + 22, base - 96), (cx + 46, base - 70), (cx + 56, base - 30), (cx + 52, base)]
        d.polygon(P(body, s), fill=255)
        d.polygon(P([(cx - 26, base - 146), (cx, base - 176), (cx + 26, base - 146)], s), fill=255)
        ellipse(d, s, cx, base - 184, 7, 9, fill=255)
        beak = [(cx - 40, base - 62), (cx - 78, base - 118), (cx - 100, base - 146), (cx - 90, base - 147), (cx - 64, base - 121), (cx - 30, base - 84)]
        d.polygon(P(beak, s), fill=255)
        line(d, s, bez((cx + 30, base - 120), (cx + 92, base - 100), (cx + 48, base - 40), 24), 8)
        cup = [(262, 520), (294, 520), (289, 548), (267, 548)]
        d.polygon(P(cup, s), fill=255)
    dm = M(dallah)
    rs.cut('blue', dm)
    band = M(lambda d, s: (d.rectangle([136 * s, 498 * s, 248 * s, 506 * s], fill=255), d.rectangle([170 * s, 410 * s, 214 * s, 416 * s], fill=255)))
    rs.add('sun', dm * band)
    steam = M(lambda d, s: [line(d, s, bez((274 + k * 8, 508), (264 + k * 8, 486), (278 + k * 8, 462), 16), 3) for k in (0, 1)])
    rs.cut('blue', steam)
    # ---- T4: a Najdi door rosette on terracotta
    x0, y0, x1, y1 = T4
    rs.add('terra', rect(x0, y0, x1, y1))
    cx, cy = 450, 450
    from kit import star_points
    st1 = M(lambda d, s: d.polygon(P(star_points(cx, cy, 104, 8, 0.62, np.pi / 8), s), fill=255))
    st2 = M(lambda d, s: d.polygon(P(star_points(cx, cy, 66, 8, 0.6, 0), s), fill=255))
    ring = M(lambda d, s: ellipse(d, s, cx, cy, 30, 30, fill=255))
    corner = M(lambda d, s: [d.polygon(P([(ax, ay), (ax + sx * 46, ay), (ax, ay + sy * 46)], s), fill=255) for (ax, ay, sx, sy) in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1))])
    rs.cut('terra', st1)
    rs.add('blue', st2)
    rs.add('sun', ring)
    rs.cut('blue', ring)
    rs.add('teal', corner)
    rs.cut('terra', corner)
    # ---- T5: painted sawtooth bands like the ones on a Najdi door, on bare paper
    x0, y0, x1, y1 = T5
    for k, (ink, yb) in enumerate((('teal', 372), ('terra', 424), ('sun', 476), ('blue', 528), ('terra', 572))):
        tm = M(lambda d, s, yb=yb, k=k: tri_row(d, s, x0 + 6, x1 - 6, yb, 36, 36, up=True))
        rs.add(ink, tm)
    lines_ = M(lambda d, s: [d.rectangle([x0 * s, yy * s, x1 * s, (yy + 4) * s], fill=255) for yy in (374, 426, 478, 530)])
    rs.add('blue', lines_ * 0.0)
    frame5 = M(lambda d, s: d.rectangle([x0 * s, y0 * s, x1 * s, y1 * s], outline=255, width=int(5 * s)))
    rs.add('blue', frame5)
    # ---- a sawtooth border along the bottom, three inks in turn over a blue rule
    inks = ('terra', 'teal', 'sun')
    for j, ink in enumerate(inks):
        tm = M(lambda d, s, j=j: [d.polygon(P([(60 + i * 39, 1546), (60 + i * 39 + 19.5, 1516), (60 + (i + 1) * 39, 1546)], s), fill=255) for i in range(20) if i % 3 == j])
        rs.add(ink, tm)
    rs.add('blue', rect(60, 1550, 840, 1555))
    img = rs.print(paper_img)
    return finish(img, 0.08, 0.012, 4499)
