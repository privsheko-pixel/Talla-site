"""Invitation backgrounds, part AB: Egyptian hand-blown perfume bottles of the Khan el-Khalili and Muski kind (cobalt,
rose, emerald, amethyst, amber and one clear), painted with gold filigree, standing in a loose row on a honed ivory
marble ledge against a warm plaster wall. The late sun comes from behind them, so each bottle glows with its own
colour and throws a long shadow down the marble with a bright coloured caustic pool inside it (Egyptian; henna,
engagement)."""
import numpy as np
import cv2
from kit import *  # noqa: F401,F403
from kit import H, W, C, F, M, P, fbm, blur, comp, grid, rng, hexc, ramp, GOLD, ellipse, finish
from designs_g import sstep
from designs_j import unit3
from designs_u import box_light, mirror


def ab_down(a, w, h):
    """A layer worked out at twice the size, brought down to w x h."""
    if a.ndim == 2:
        return cv2.resize(a.astype(F), (w, h), interpolation=cv2.INTER_AREA)
    return np.dstack([cv2.resize(a[..., i].astype(F), (w, h), interpolation=cv2.INTER_AREA) for i in range(a.shape[2])])


def ab_smooth(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


# ------------------------------------------------------------------ geometry: a turned glass piece seen from a little above
def ab_lathe(cx, prof, tilt, ss=2):
    """Like designs_u.lathe, but worked out only over the piece's own box. prof = [(y, r), ...] top to bottom in card
    px. Returns the box (y0, y1, x0, x1) in card px and, at ss x inside it: coverage, normals (x right, y down, z to
    the viewer), angle round the axis (0 faces the viewer), height on the axis and the radius there."""
    ys = np.array([p[0] for p in prof], F)
    rs = np.array([p[1] for p in prof], F)
    tb = np.arange(ys[0], ys[-1], 0.25, dtype=F)
    k = cv2.getGaussianKernel(13, 2.0).ravel().astype(F)
    rb = np.convolve(np.pad(np.interp(tb, ys, rs).astype(F), 6, mode='edge'), k, 'valid')
    drb = np.gradient(rb, 0.25)
    rmax = float(rs.max())
    y0, y1 = int(ys[0]) - 4, int(min(H, ys[-1] + tilt * rmax + 6))
    x0, x1 = int(max(0, cx - rmax - 5)), int(min(W, cx + rmax + 6))
    yy, xx = np.mgrid[y0 * ss:y1 * ss, x0 * ss:x1 * ss].astype(F)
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
    return (y0, y1, x0, x1), m, n, th, yo, r


def ab_spline(pts, n=10):
    """Catmull-Rom curve through profile points (y, r), so turned outlines are smooth instead of faceted."""
    p = np.array(pts, F)
    q = np.vstack([p[:1], p, p[-1:]])
    out = []
    for i in range(1, len(q) - 2):
        p0, p1, p2, p3 = q[i - 1], q[i], q[i + 1], q[i + 2]
        for t in np.linspace(0, 1, n, endpoint=False):
            t2, t3 = t * t, t * t * t
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    out.append(p[-1])
    o = np.array(out, F)
    o[:, 0] = np.maximum.accumulate(o[:, 0])
    o[:, 1] = np.maximum(o[:, 1], 0)
    return [tuple(v) for v in o]


def ab_shape(kind, top, base, R):
    """Body profiles of the bottles, (y, r) from the lip down to the foot; top/base in card px, R the widest radius."""
    h = base - top
    if kind == 'minaret':    # bulb on a little stemmed foot, long neck with two collars
        t = [(0, .26), (.012, .30), (.03, .30), (.042, .17), (.14, .155), (.15, .25), (.165, .25), (.175, .16), (.29, .15), (.30, .23), (.315, .23),
             (.325, .16), (.40, .19), (.47, .45), (.55, .80), (.64, .99), (.70, 1.0), (.77, .90), (.84, .58), (.885, .24), (.905, .19), (.93, .24),
             (.955, .58), (.975, .64), (1.0, .64)]
    elif kind == 'onion':    # a teardrop that sits on its broad end
        t = [(0, .24), (.012, .28), (.032, .28), (.045, .15), (.21, .13), (.22, .22), (.235, .22), (.245, .14), (.33, .17), (.44, .34), (.56, .62),
             (.68, .86), (.78, .98), (.86, 1.0), (.93, .92), (.975, .70), (.995, .52), (1.0, .50)]
    elif kind == 'gourd':    # two bulbs, the small one on top
        t = [(0, .25), (.012, .29), (.03, .29), (.042, .16), (.14, .15), (.15, .24), (.165, .24), (.175, .16), (.21, .22), (.27, .50), (.33, .56),
             (.39, .48), (.44, .30), (.465, .27), (.50, .38), (.58, .78), (.68, .99), (.75, 1.0), (.83, .93), (.92, .74), (.97, .58), (1.0, .55)]
    elif kind == 'bubble':   # a round bubble on a short foot, a tall thin neck
        t = [(0, .22), (.012, .26), (.03, .26), (.042, .14), (.24, .12), (.25, .21), (.265, .21), (.275, .13), (.42, .13), (.47, .30), (.53, .70),
             (.61, .93), (.70, 1.0), (.79, .94), (.87, .72), (.92, .46), (.945, .30), (.965, .36), (.985, .48), (1.0, .48)]
    else:                    # 'vase': flared lip, shouldered body tapering to a stem and a wide foot
        t = [(0, .34), (.015, .40), (.04, .36), (.07, .21), (.17, .19), (.18, .28), (.195, .28), (.205, .20), (.26, .30), (.33, .72), (.40, .95),
             (.47, 1.0), (.56, .90), (.66, .64), (.75, .38), (.82, .21), (.86, .18), (.90, .24), (.95, .55), (.98, .62), (1.0, .62)]
    return ab_spline([(top + a * h, b * R) for a, b in t])


CRES = {'minaret': 0.80, 'onion': 0.925, 'gourd': 0.905, 'bubble': 0.86, 'vase': 0.66}   # where the bright crescent sits
COLLARS = {'minaret': [0.157, 0.307], 'onion': [0.227], 'gourd': [0.157], 'bubble': [0.257], 'vase': [0.187]}


def ab_stopper(kind, tip, bot, R):
    """Stopper profiles (y, r) from the tip down to where it sits in the neck."""
    h = bot - tip
    if kind == 'flame':      # a long flame rising from a bead
        t = [(0, .0), (.10, .07), (.26, .22), (.45, .55), (.62, .92), (.72, 1.0), (.80, .86), (.86, .50), (.90, .34), (.93, .52), (.965, .52), (.98, .36), (1.0, .34)]
    elif kind == 'spike':    # a ball with a tall thin spike
        t = [(0, .0), (.06, .05), (.40, .13), (.50, .22), (.58, .62), (.68, .94), (.76, 1.0), (.84, .80), (.89, .40), (.92, .52), (.965, .52), (.98, .36), (1.0, .34)]
    elif kind == 'dome':     # an onion dome with a finial
        t = [(0, .0), (.05, .06), (.14, .10), (.18, .18), (.21, .10), (.30, .26), (.46, .70), (.60, .96), (.70, 1.0), (.78, .86), (.84, .42), (.89, .40), (.93, .55), (.97, .55), (.985, .38), (1.0, .36)]
    else:                    # 'tear': a teardrop
        t = [(0, .0), (.08, .12), (.24, .40), (.44, .78), (.60, .98), (.70, 1.0), (.80, .80), (.87, .42), (.91, .50), (.965, .50), (.98, .36), (1.0, .34)]
    return ab_spline([(tip + a * h, b * R) for a, b in t])


# ------------------------------------------------------------------ light
KEY = unit3((-0.58, -0.50, -0.64))           # where the sun is: up to the left, behind the bottles
SUN = np.array([1.0, 0.87, 0.68], F)          # its colour


def ab_room(r, bright=1.0):
    """What a glossy curve reflects: the warm room, a tall window on the left, a lamp front right, the sun behind on
    the left (seen only at grazing angles, as a rim), the pale marble below. Linear light, sources well over 1."""
    up = -r[..., 1]
    e = (np.array([0.66, 0.56, 0.47], F)[None, None, :] * (0.50 + 0.38 * sstep(-0.5, 0.9, up))[..., None]).astype(F)
    low = np.clip(r[..., 1], 0, 1)
    e = e + (low ** 1.5 * 0.55)[..., None] * np.array([1.0, 0.96, 0.90], F)
    win, p, q = box_light(r, (-0.82, -0.20, 0.54), 0.20, 0.66, 0.025)
    bars = np.exp(-(p / 0.020) ** 2) + np.exp(-((q - 0.18) / 0.018) ** 2)
    e = e + (win * np.clip(1 - 0.92 * bars, 0, 1) * 9.0 * bright)[..., None] * np.array([1.0, 0.99, 0.97], F)
    lamp, _, _ = box_light(r, (0.74, -0.34, 0.58), 0.10, 0.22, 0.06)
    e = e + (lamp * 3.2 * bright)[..., None] * np.array([1.0, 0.86, 0.66], F)
    rim = (r * KEY[None, None, :]).sum(2)
    e = e + (np.exp((rim - 1) / 0.05) * 6.0)[..., None] * SUN
    return e


def ab_absorb(col, ref=1.0):
    """Absorption per unit path that makes glass of this colour show `col` through `ref` units of it."""
    c = np.clip(np.array(C(col) if isinstance(col, str) else col, F), 0.02, 0.995)
    return -np.log(c) / ref


# ------------------------------------------------------------------ the marble ledge and the plaster wall
def ab_wall(seed):
    """Soft hand-trowelled lime plaster: big gentle clouds, long faint trowel sweeps, no pits."""
    X, Y = grid(H, W)
    clouds = fbm(H, W, 3, 5, seed) - 0.5
    k = 41
    kern = np.zeros((k, k), F)
    cv2.line(kern, (0, k // 2 + 7), (k - 1, k // 2 - 7), 1.0, 1)
    kern /= kern.sum()
    sweep = cv2.filter2D(fbm(H, W, 26, 3, seed + 1), -1, kern) - 0.5
    fine = fbm(H, W, 160, 2, seed + 2) - 0.5
    lum = 1 + 0.045 * clouds + 0.03 * sweep + 0.012 * fine
    wall = (np.zeros((H, W, 3), F) + C('#F3E5D2')) * lum[..., None]
    # the sun comes in high on the left: a broad warm wash, falling away to the right and down to the ledge
    wash = np.exp(-(((X + 120) / 820) ** 2 + ((Y - 230) / 1000) ** 2))
    wall = wall * (0.83 + 0.24 * wash)[..., None] * (1 + 0.05 * wash)[..., None] * np.array([1.0, 0.99, 0.955], F)
    return wall


def ab_marble(seed, yt):
    """Honed ivory marble: soft cloudy depth and a few long, quiet warm-grey veins, in a little perspective."""
    X, Y = grid(H, W)
    r = rng(seed)
    depth = np.clip((Y - yt) / (H - yt), 0, 1)
    cloud = fbm(H, W, 6, 5, seed + 3)
    mar = (np.zeros((H, W, 3), F) + C('#F6EFE5')) * (0.965 + 0.055 * (cloud - 0.5))[..., None]
    veins = np.zeros((H, W), F)
    fine = np.zeros((H, W), F)

    def vein(d, s, pts, w):
        d.line(P(pts, s), fill=255, width=max(1, int(w * s)), joint='curve')
    for i in range(4):
        x0 = r.uniform(-200, 700)
        y0 = yt + r.uniform(-40, 120)
        ang = r.uniform(0.35, 0.75)
        pts = []
        x, y = x0, y0
        a = ang
        for _ in range(60):
            pts.append((x, y))
            a += r.normal(0, 0.10)
            a = np.clip(a, 0.15, 1.0)
            step = 14 * (0.7 + 0.6 * np.clip((y - yt) / (H - yt), 0, 1))
            x, y = x + np.cos(a) * step, y + np.sin(a) * step * 0.55
        veins = np.maximum(veins, M(lambda d, s: vein(d, s, pts, 2.2 + i * 0.5), 2) * (0.55 if i < 2 else 0.35))
        for j in range(3):
            k0 = int(r.integers(8, 45))
            q = [pts[k0]]
            xx, yy = pts[k0]
            aa = ang + r.choice([-1, 1]) * r.uniform(0.5, 1.1)
            for _ in range(int(r.integers(6, 16))):
                aa += r.normal(0, 0.15)
                xx, yy = xx + np.cos(aa) * 10, yy + np.sin(aa) * 6
                q.append((xx, yy))
            fine = np.maximum(fine, M(lambda d, s: vein(d, s, q, 1.0), 2) * 0.5)
    wob = fbm(H, W, 40, 3, seed + 5)
    veins = blur(veins, 1.6) * (0.55 + 0.6 * wob) + blur(fine, 0.8) * 0.8 * wob
    halo = blur(veins, 9) * 0.35
    mar = comp(mar, C('#B3A595'), np.clip(veins * 0.80, 0, 0.62))
    mar = comp(mar, C('#D8CEC1'), np.clip(halo, 0, 0.3))
    # nearer marble a touch brighter (it faces the light more), a soft sheen of the sun far back
    mar = mar * (0.90 + 0.10 * depth)[..., None]
    mar = mar * (1 + 0.10 * np.exp(-((Y - yt) / 110) ** 2) * (1 - 0.5 * np.clip(X / W, 0, 1)))[..., None]
    return mar


def ab_room_bg(seed, yt):
    X, Y = grid(H, W)
    wall = ab_wall(seed)
    wall = wall * (1 - 0.10 * sstep(760, yt, Y))[..., None]
    mar = ab_marble(seed, yt)
    img = comp(wall, mar, sstep(yt - 1.0, yt + 1.0, Y))
    # the line where the marble meets the wall, with a little soft shadow on the wall just above it
    img = img * (1 - 0.20 * np.exp(-((Y - yt - 1) / 2.6) ** 2) - 0.07 * np.exp(-((Y - yt + 5) / 9.0) ** 2) * (Y < yt))[..., None]
    return img


# ------------------------------------------------------------------ shadows and caustics on the marble
def ab_cast(img, b, yt, sv):
    """Shadow of one bottle (body and stopper) on the ledge: darker at its edges where the light crosses the walls
    edge-on, tinted by the glass and the perfume, with the light the round body gathers falling as a bright pool."""
    X, Y = grid(H, W)
    cx, by = b['cx'], b['base']
    sx, sy = sv
    z = (Y - by) / sy
    on = (Y > yt + 1)
    zc = np.clip(z, 0, None)
    wv = X - cx - zc * sx
    hy, hr = b['hy'], b['hr']
    rz = np.interp(zc, hy, hr, right=0.0).astype(F)
    pen = 1.0 + 0.022 * zc                                   # the penumbra widens away from the foot
    occ = np.clip((rz - np.abs(wv)) / pen + 0.5, 0, 1) * on * sstep(-3, 5, Y - by + 3)
    u = np.clip(wv / np.maximum(rz, 1.0), -1, 1)
    c = np.sqrt(np.clip(1 - u * u, 0.0, 1))
    sg = ab_absorb(b['tint'], 1.0)
    path = 0.30 / np.maximum(c, 0.14)
    liqw = sstep(b['fill_h'] + 4, b['fill_h'] - 4, zc) * sstep(b['foot_h'] - 3, b['foot_h'] + 3, zc)
    sl = ab_absorb(b['liq'], 1.0) if b.get('liq') else sg * 0
    T = np.exp(-(sg[None, None, :] * path[..., None] + sl[None, None, :] * (1.5 * c * liqw)[..., None]))
    T = T * (0.50 + 0.50 * c)[..., None] * (1 - 0.55 * np.exp(-(c / 0.20) ** 2))[..., None]
    # the caustic pool: light gathered by the filled bulb lands beyond the middle of its shadow
    zb, Rb = b['bulb_h'], b['R']
    off = zb + 0.75 * Rb
    lx = X - cx - off * sx
    ly = Y - by - off * sy
    al = np.arctan2(sy, sx)
    pa = lx * np.cos(al) + ly * np.sin(al)
    pb = -lx * np.sin(al) + ly * np.cos(al)
    pool = np.exp(-((pa / (1.05 * Rb)) ** 2 + (pb / (0.40 * Rb)) ** 2))
    core = np.exp(-((pa / (0.36 * Rb)) ** 2 + (pb / (0.10 * Rb)) ** 2))
    tl = np.array(C(b['liq'] if b.get('liq') else b['tint']), F)
    sat = np.clip(tl * 1.3 - 0.10, 0.02, 1)
    strength = b.get('caust', 1.0)
    caust = (pool * 1.25 * strength)[..., None] * sat + (core * 1.6 * strength)[..., None] * np.clip(sat * 0.45 + 0.62, 0, 1.2)
    # bright threads just inside the edges of the empty glass's shadow, where light runs down the walls
    empty = 1 - liqw
    edge = np.exp(-((np.abs(u) - 0.80) / 0.06) ** 2) * empty * sstep(0, 30, zc) * 0.30
    amb = 0.40
    shade = amb + (1 - amb) * 0.44 * T + caust + edge[..., None] * np.clip(sat + 0.3, 0, 1)
    return img * (1 - occ[..., None]) + img * shade * occ[..., None]


# ------------------------------------------------------------------ gold paint on the glass
def ab_deco(kind, th, yo, rr, b):
    """Gold filigree on the bottle as a coverage mask, worked out on the curved surface (arc length round, height)."""
    top, base, R = b['top'], b['base'], b['R']
    h = base - top
    v = (yo - top) / h                     # 0 at the lip, 1 at the foot
    m = np.zeros_like(th)

    def band(v0, w):
        return np.clip((w * h - np.abs(v - v0) * h) * 0.9 + 0.5, 0, 1)

    def dots(v0, k, rad, off=0.0):
        ph = (th + off) * k / (2 * np.pi)
        dph = (ph - np.round(ph)) * 2 * np.pi / k * rr
        return np.clip((rad - np.hypot(dph, (v - v0) * h)) * 0.9 + 0.5, 0, 1)

    def scallop(v0, amp, k, w, off=0.0):
        f = v0 + amp * np.abs(np.sin((th + off) * k / 2))
        return np.clip((w - np.abs(v - f) * h) * 0.9 + 0.5, 0, 1)

    def petals(v0, v1, k, wid, w, off=0.0):
        ph = (th + off) * k / (2 * np.pi)
        ds = (ph - np.round(ph)) * 2 * np.pi / k * rr
        t = np.clip((v - v0) / (v1 - v0), 0, 1)
        half = wid * R * np.clip(np.sin(np.pi * t), 0, 1) ** 0.85 * (1 - 0.35 * t)
        inside = (v > v0) & (v < v1)
        return np.clip((w - np.abs(np.abs(ds) - half)) * 0.9 + 0.5, 0, 1) * inside

    m = np.maximum(m, band(0.02, 0.013))
    for cv in COLLARS.get(kind, []):
        m = np.maximum(m, band(cv, 0.010))
    if kind == 'minaret':
        m = np.maximum(m, scallop(0.50, 0.08, 6, 2.6))
        m = np.maximum(m, dots(0.605, 6, 4.0))
        m = np.maximum(m, petals(0.62, 0.84, 6, 0.20, 1.9, np.pi / 6))
        m = np.maximum(m, dots(0.74, 6, 3.0, np.pi / 6))
        m = np.maximum(m, band(0.865, 0.007))
        m = np.maximum(m, band(0.975, 0.009))
    elif kind == 'onion':
        m = np.maximum(m, petals(0.36, 0.80, 5, 0.30, 2.0))
        m = np.maximum(m, dots(0.64, 5, 4.2))
        m = np.maximum(m, dots(0.56, 5, 2.8, np.pi / 5))
        m = np.maximum(m, scallop(0.86, 0.05, 10, 2.2))
        m = np.maximum(m, dots(0.93, 10, 2.8, np.pi / 10))
    elif kind == 'gourd':
        m = np.maximum(m, band(0.33, 0.007))
        m = np.maximum(m, dots(0.29, 8, 2.8))
        m = np.maximum(m, band(0.455, 0.011))
        m = np.maximum(m, scallop(0.57, 0.10, 7, 2.4))
        m = np.maximum(m, dots(0.69, 7, 3.8, np.pi / 7))
        m = np.maximum(m, scallop(0.80, -0.06, 7, 2.0))
        m = np.maximum(m, band(0.96, 0.009))
    elif kind == 'bubble':
        m = np.maximum(m, petals(0.47, 0.73, 8, 0.16, 1.8))
        m = np.maximum(m, dots(0.76, 8, 3.6))
        m = np.maximum(m, scallop(0.80, 0.05, 16, 1.8))
        m = np.maximum(m, band(0.955, 0.009))
    else:
        m = np.maximum(m, band(0.30, 0.009))
        m = np.maximum(m, scallop(0.36, 0.07, 8, 2.2))
        m = np.maximum(m, dots(0.47, 8, 3.8, np.pi / 8))
        m = np.maximum(m, petals(0.50, 0.72, 8, 0.12, 1.7, np.pi / 8))
        m = np.maximum(m, band(0.79, 0.008))
        m = np.maximum(m, band(0.96, 0.010))
    return np.clip(m, 0, 1)


def ab_gold(n):
    """Polished gold paint: the room mirrored in warm metal, the window as a bright glint."""
    e = ab_room(mirror(n), 0.55)
    lum = e @ np.array([0.3, 0.55, 0.15], F)
    t = np.clip(0.30 + 0.52 * np.tanh(lum * 0.8), 0, 1)
    col = ramp(t, GOLD)
    return col + (np.clip(lum - 1.2, 0, 3) * 0.25)[..., None] * np.array([1.0, 0.92, 0.70], F)


# ------------------------------------------------------------------ one glass piece
def ab_piece(img, cx, prof, tilt, tint, solid, b, deco_kind=None, liq=None, fill_y=None, dip=None, ss=2, seeds=0, seed=0):
    """Glass of one turned piece (a hollow body, or a solid stopper) over the picture so far, in linear-ish light."""
    (y0, y1, x0, x1), m, n, th, yo, rr = ab_lathe(cx, prof, tilt, ss)
    yy, xx = np.mgrid[y0 * ss:y1 * ss, x0 * ss:x1 * ss].astype(F)
    py, px = (yy + 0.5) / ss, (xx + 0.5) / ss
    u = np.sin(th)
    c = np.cos(th)
    if solid:
        # a cut stopper: flat facets round it, each catching the light on its own
        kf = np.pi / 4.0
        ph = np.round(th / kf) * kf
        cp = np.sqrt(1 - tilt * tilt)
        hx, hz = np.sin(ph), np.cos(ph)
        vy = n[..., 1] * 1.0
        n = np.dstack([hx * np.sqrt(np.clip(1 - vy ** 2, 0, 1)), vy, hz * np.sqrt(np.clip(1 - vy ** 2, 0, 1))]).astype(F)
        n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-6)
        fe = np.abs(th / kf - np.round(th / kf))
        n_edge = np.exp(-((0.5 - fe) / 0.06) ** 2)
    nz = np.clip(n[..., 2], 0, 1)
    sg = ab_absorb(tint, 1.0)
    inl = np.zeros_like(c)
    if liq is not None and fill_y is not None:
        inl = ab_smooth((yo - fill_y) * 0.9 + 0.5)
    # what lies behind, bent by the glass: a thin hollow wall hardly moves it; a solid or filled body turns it over
    k_ref = (1.05 if solid else 0.08) * (1 - inl) + 1.25 * inl
    dx = -u * rr * k_ref
    dy = -n[..., 1] * rr * 0.35 * k_ref
    if b.get('bulb_y') is not None and not solid:
        dy = dy * (1 - inl) - (py - b['bulb_y']) * 2.1 * inl
    src = cv2.remap(img.astype(F), (px + dx - 0.5).astype(F), (py + dy - 0.5).astype(F), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    src = src * 0.75 + 0.25 * blur(src, 2.5)
    # absorption: walls seen edge-on are long paths; the perfume is deepest through the middle
    path = (1.55 * c + 0.40) if solid else 0.66 / np.maximum(c, 0.11)
    T = np.exp(-sg[None, None, :] * path[..., None])
    tl = np.array(C(liq if liq is not None else tint), F)
    sat = np.clip(tl * 1.25 - 0.06, 0.02, 1)
    if liq is not None:
        sl = ab_absorb(liq, 1.0)
        T = T * np.exp(-sl[None, None, :] * ((1.10 * c + 0.10) * inl)[..., None])
    col = src * T
    # the sun behind comes through: a glow round the middle, strongest a little right of it and deep in the perfume
    gl = np.exp(-((u - 0.22) / 0.46) ** 2)
    if solid:
        # cut glass: every facet bends the light its own way, some flash bright, some go deep
        fi = np.round(th / kf).astype(np.int32) + 20
        rv = rng(int(b.get('cx', 0)) + 7).random(64).astype(F)
        flash = rv[fi % 64]
        col = col * (0.84 + 0.30 * flash)[..., None]
        col = col + (gl * 0.20 + 0.03)[..., None] * sat * SUN + (np.clip(flash - 0.78, 0, 1) * 1.6 * gl)[..., None] * np.clip(sat * 0.7 + 0.45, 0, 1.2)
    else:
        deep = np.clip((yo - (fill_y if fill_y is not None else yo)) / 70.0, 0, 1)
        col = col + (gl * (0.04 + inl * (0.34 + 0.40 * deep)))[..., None] * sat * SUN
        # light focused down through the perfume lands on the inside of the bottom as a bright crescent
        if liq is not None:
            hb = b['base'] - b['top']
            fb = b['top'] + hb * CRES[b['kind']]
            cres = np.exp(-((yo - fb) / (hb * 0.035)) ** 2) * np.exp(-((u - 0.16) / 0.40) ** 2) * inl
            col = col + (cres * 0.95)[..., None] * np.clip(sat * 0.8 + 0.40, 0, 1.1) * SUN
            # the perfume goes dark towards its edges, where the light bends away and reflects inside
            col = col * (1 - 0.42 * inl * np.exp(-(c / 0.34) ** 2))[..., None]
    # the thick glass of the foot: deep colour and a bright line of light caught in it
    if not solid:
        fpx = b['foot_px']
        fv = np.clip((yo - (b['base'] - fpx)) / fpx, 0, 1)
        col = col * (1 - 0.35 * fv)[..., None]
        col = col + (np.exp(-((fv - 0.6) / 0.13) ** 2) * np.exp(-(u / 0.65) ** 2) * 0.55 * (fv > 0))[..., None] * sat
    # the perfume's surface: we look down on it a little, so it is a thin bright oval with a dark lens just below
    if liq is not None and fill_y is not None:
        men = np.exp(-((yo - fill_y - 0.6) / 0.9) ** 2) * (np.abs(u) < 0.985)
        col = col + (men * 0.65)[..., None] * np.clip(sat * 0.6 + 0.45, 0, 1)
        col = col * (1 - 0.22 * np.exp(-((yo - fill_y - 3.5) / 2.6) ** 2))[..., None]
    # the glass rod of the stopper, seen through the neck and the body
    if dip is not None:
        dxr, dtop, dbot, dw = dip
        alongr = (py > dtop) * (py < dbot) * sstep(dbot, dbot - 14, py)
        rod = np.exp(-((px - cx - dxr) / dw) ** 2) * alongr
        col = col * (1 - 0.30 * rod)[..., None] + (np.exp(-((px - cx - dxr + dw * 0.45) / (dw * 0.30)) ** 2) * alongr * 0.30)[..., None]
    # gold paint, front and (dim, from inside, seen through the glass) the back
    gm = np.zeros_like(c)
    if deco_kind:
        gm = ab_deco(deco_kind, th, yo, rr, b)
        back = ab_deco(deco_kind, np.pi - th, yo, rr, b) * (1 - gm)
        col = col * (1 - 0.50 * back)[..., None] + (back * 0.05)[..., None] * np.array([1.0, 0.75, 0.35], F)
    # reflections of the room, strongest where the surface turns away (Fresnel), and of its bright window and lamp
    fr = (0.075 if solid else 0.04) + 0.92 * (1 - nz) ** 5
    env = ab_room(mirror(n))
    col = col * (1 - fr)[..., None] + env * fr[..., None]
    # the far wall seen from inside throws back a fainter, mirrored window
    if not solid:
        nb = n * np.array([-1, 1, 1], F)
        envb = ab_room(mirror(nb))
        col = col + (envb - 0.6).clip(0, None) * (0.035 * (1 - 0.6 * inl))[..., None]
    if solid:
        col = col + (n_edge * 0.12 * (0.4 + 0.6 * c))[..., None] * np.clip(sat * 0.6 + 0.55, 0, 1.2)
        # the window caught in the cut: one crisp white streak down the facet facing it, a fainter one opposite
        fat = sstep(0.35, 0.75, rr / max(1.0, float(b['R'])))
        col = col + (np.exp(-((u + 0.52) / 0.075) ** 2) * fat * 0.80 + np.exp(-((u - 0.60) / 0.06) ** 2) * fat * 0.22)[..., None] * np.array([1.0, 0.98, 0.95], F)
    # dark outline where the walls turn edge-on, and the sun's rim down the left edge
    col = col * (1 - 0.62 * np.exp(-(c / 0.105) ** 2))[..., None]
    col = col + (np.exp(-((c - 0.05) / 0.045) ** 2) * np.clip(-u, 0, 1) * 0.65)[..., None] * SUN
    if seeds:
        # hand-blown glass keeps a few tiny air bubbles ("seeds"): a bright speck with a dark ring round it
        rg = rng(seed)
        cand = np.argwhere((m > 0.97) & (c > 0.35) & (gm < 0.05))
        if len(cand):
            pick = cand[rg.choice(len(cand), size=min(seeds, len(cand)), replace=False)]
            acc = np.zeros(m.shape, F)
            acc[pick[:, 0], pick[:, 1]] = rg.uniform(0.5, 1.0, len(pick)).astype(F)
            yk, xk = np.mgrid[-7:8, -7:8].astype(F)
            dk = np.hypot(xk, yk)
            for rad, share in ((1.6, 0.7), (3.0, 0.3)):
                sub_ = acc * (rg.random(acc.shape) < share)
                ring = np.exp(-((dk - rad) / 0.7) ** 2) - 0.55 * np.exp(-(dk / (rad * 0.55)) ** 2)
                spot = np.exp(-(((xk + rad * 0.35) ** 2 + (yk + rad * 0.35) ** 2) / (rad * 0.28) ** 2))
                col = col * (1 - 0.30 * np.clip(cv2.filter2D(sub_, -1, ring.astype(F)), 0, 1))[..., None]
                col = col + (0.55 * np.clip(cv2.filter2D(sub_, -1, spot.astype(F)), 0, 1))[..., None]
    if deco_kind:
        gold = ab_gold(n) * (0.70 + 0.30 * nz)[..., None]
        col = comp(col, gold, gm * 0.98)
    a = ab_down(m, x1 - x0, y1 - y0)
    rgb = ab_down(col, x1 - x0, y1 - y0)
    img[y0:y1, x0:x1] = comp(img[y0:y1, x0:x1], rgb, a)
    return img


def ab_bottle(img, b, tilt):
    prof = b['prof']
    dip = (0.0, b['top'] + 4, b['top'] + (b['base'] - b['top']) * 0.42, 2.4)
    fill_y = b['top'] + (b['base'] - b['top']) * (1 - b['fill']) if b.get('liq') else None
    img = ab_piece(img, b['cx'], prof, tilt, b['tint'], False, b, b['kind'], b.get('liq'), fill_y, dip, seeds=int(b['R'] * 0.5), seed=int(b['cx']))
    sb = dict(b, top=b['sp'][0][0], base=b['sp'][-1][0], R=b['sR'])
    img = ab_piece(img, b['cx'], b['sp'], tilt, b.get('stint', b['tint']), True, sb)
    # a thin gold collar where the stopper sits on the lip
    gy = b['sp'][-1][0] - 1.0
    gprof = [(gy - 3.2, b['R'] * 0.20), (gy - 2.2, b['R'] * 0.235), (gy + 0.8, b['R'] * 0.235), (gy + 1.6, b['R'] * 0.20)]
    (y0, y1, x0, x1), m, n, th, yo, rr = ab_lathe(b['cx'], gprof, tilt, 2)
    gold = ab_gold(n)
    img[y0:y1, x0:x1] = comp(img[y0:y1, x0:x1], ab_down(gold, x1 - x0, y1 - y0), ab_down(m, x1 - x0, y1 - y0))
    return img


def ab_tone(img):
    """Highlights roll off softly instead of clipping."""
    k = 0.82
    return np.where(img < k, img, k + (1 - k) * (1 - np.exp(-(img - k) / (1 - k))))


def ab_bloom(img):
    hot = np.clip(img - 0.92, 0, None)
    return img + blur(hot, 5) * 0.55 + blur(hot, 22) * 0.45


def d_qazayez(seed=151):
    yt = 1192
    tilt = 0.13
    img = ab_room_bg(seed, yt)
    # the bottles: kind, centre, lip, foot, widest radius, glass and perfume colours, how full, stopper
    B = [
        dict(kind='bubble', cx=186, top=1092, base=1338, R=66, tint='#E9A23A', liq='#E58A1A', fill=0.44, stop='spike', tip=1012, sR=25),
        dict(kind='vase', cx=750, top=1090, base=1332, R=60, tint='#A47AD8', liq='#8A45C2', fill=0.34, stop='dome', tip=1014, sR=23),
        dict(kind='onion', cx=520, top=1062, base=1356, R=76, tint='#EB6F95', liq='#D93A66', fill=0.40, stop='tear', tip=986, sR=28),
        dict(kind='minaret', cx=322, top=1028, base=1424, R=78, tint='#5A88E6', liq='#2E5AD0', fill=0.36, stop='flame', tip=932, sR=29),
        dict(kind='gourd', cx=652, top=1046, base=1418, R=68, tint='#52BE92', liq='#17A06A', fill=0.34, stop='spike', tip=964, sR=25),
        dict(kind='minaret', cx=430, top=1318, base=1482, R=38, tint='#F3F6F0', liq='#EBC277', fill=0.32, stop='tear', tip=1274, sR=15, caust=0.7),
    ]
    for b in B:
        h = b['base'] - b['top']
        b['prof'] = ab_shape(b['kind'], b['top'], b['base'], b['R'])
        b['sp'] = ab_stopper(b['stop'], b['tip'], b['top'] + 2.0, b['sR'])
        ys = np.array([p[0] for p in b['sp'] + b['prof']], F)
        rs = np.array([p[1] for p in b['sp'] + b['prof']], F)
        hh = np.arange(0, b['base'] - b['tip'] + 1, 1.0, dtype=F)
        # widest of body and stopper at each height above the foot, for the shadow
        rb = np.interp(b['base'] - hh, np.array([p[0] for p in b['prof']], F), np.array([p[1] for p in b['prof']], F), left=0, right=0)
        rsp = np.interp(b['base'] - hh, np.array([p[0] for p in b['sp']], F), np.array([p[1] for p in b['sp']], F), left=0, right=0)
        b['hy'], b['hr'] = hh, np.maximum(rb, rsp).astype(F)
        b['fill_h'] = h * b['fill']
        b['foot_h'] = h * 0.035
        b['foot_px'] = h * 0.055
        b['bulb_h'] = b['base'] - float(ys[len(b['sp']) + int(np.argmax(rs[len(b['sp']):]))])
        b['bulb_y'] = b['base'] - b['bulb_h']
    # faint coloured light the glass throws back onto the wall behind
    X, Y = grid(H, W)
    for b in B:
        g = np.exp(-(((X - b['cx'] - 18) / (b['R'] * 1.7)) ** 2 + ((Y - b['top'] - 30) / ((b['base'] - b['tip']) * 0.45)) ** 2)) * (Y < yt)
        img = img * (1 + 0.06 * g[..., None] * (np.array(C(b['tint']), F) - 0.75))
    sv = (0.50, 0.66)
    for b in sorted(B, key=lambda q: q['base']):
        img = ab_cast(img, b, yt, sv)
    # a soft dark contact under each foot, and the glass's own colour pooled right at it
    for b in B:
        rf = b['prof'][-1][1]
        m = M(lambda d, s: ellipse(d, s, b['cx'], b['base'] + 1, rf * 1.04, max(2.0, rf * tilt * 1.25), fill=255))
        img = img * (1 - 0.42 * blur(m, 2.2))[..., None]
        g = M(lambda d, s: ellipse(d, s, b['cx'] + rf * 0.5, b['base'] + rf * 0.5, rf * 0.9, rf * 0.35, fill=255))
        img = img + (blur(g, 6) * 0.10)[..., None] * np.array(C(b['liq']), F)
    for b in sorted(B, key=lambda q: q['base']):
        img = ab_bottle(img, b, tilt)
    img = ab_bloom(img)
    near = np.clip((grid(H, W)[1] - 1470) / 130, 0, 1)[..., None]
    img = img * (1 - near) + blur(img, 2.2) * near
    img = ab_tone(img)
    return finish(img, 0.14, 0.010, seed + 3)
