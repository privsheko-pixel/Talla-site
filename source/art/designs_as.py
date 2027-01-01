"""Invitation background, part AS: «ملح سيوة», the salt lakes of Siwa at the gentle end of the day (Egyptian; wedding,
katb al-kitab).

A salt lake at the Siwa oasis in Egypt's Western Desert, seen from a low camera standing on the salt shore as the sun
goes down behind us on the right. The upper part of the card is open sky, a clean gradient from powder blue and lilac
high up to peach and apricot near the horizon, with only a few very thin high wisps above the words and low over the
hill. Far off across the water a long band of date-palm groves runs along the shore; on the left the old Shali
fortress climbs its hill, a heap of melted-looking mud-brick (kershef) houses, walls and towers with small dark
windows and the cone of the old minaret, its faces that look toward the sun glowing warm ochre and the others in lilac
shade; on the right the small rocky Dakrour hill. The lake lies mirror-still and turquoise, holding the sky, the palms
and the fortress, broken only by the faintest ripples, the reflection of the sky strong far off and the clear
turquoise water showing more as it comes near. In front the white salt crust of the shore: the raised polygonal
ridges of a salt pan, big and chunky at our feet and smaller and denser toward the water, where the plates break up
and shallow turquoise water lies between them over the white salt; the ridges catch the low sun with a peach tint on
their lit sides and lilac in the shade, and tiny salt crystals glitter. The sky is left clean for the words.

How it is drawn. A camera stands 90 cm over the salt and looks level across the lake, so the horizon is a straight row
of the card (62.5% down). The sky is a function of the direction of view (elevation and side), worked out at twice the
card's size and kept as the picture the lake mirrors. The far shore is drawn at four times the card's size
(SIWA_SS=2): palms as silhouettes with fronds and leaflets, lit on the side toward the sun; the fortress and the hill
as small 2.5D reliefs (sw_relief): every block of the fortress is a melted, tapering box with rounded tops and edges,
lumps, drip grooves and window holes, with its sunlit side face swept toward the vanishing point, and all of it goes
into a depth buffer that is lit by the low sun with shadows marched over the depths, sky light and occlusion; haze
lays the colour of the horizon over each layer by its distance. The ground is a plane: every pixel below the horizon
knows the point of the plane it looks at, in metres. The salt crust there is a height field: a jittered hexagonal
Voronoi of cells about 47 cm across, raised ridges along the cell borders (their height and width set per border), a
crack along some of them, a slight dish and tilt to each plate, crystalline lumps in octaves that fade where they get
finer than a pixel, and a shore line with puddles that lets the water in between the plates. The ridges near us
stand up into the view by parallax (each column is searched for the nearest surface the view ray meets), the low sun
lights them (peach) with shadows marched toward it over the height field, the sky lights them (lilac), and occlusion
darkens the cracks; a few crystal facets flash the sun back as glints. The water mirrors the sky and the far shore
along rays bent by small ripple trains (each faded where it gets finer than a pixel, the slope it loses blurring the
mirror instead), mixed by Fresnel with the light coming up through it: the salt bottom seen through clear water that
takes red first, then green, over a turquoise body colour. Haze over the distance, a soft bloom, a film's shoulder,
a faint vignette and grain. Seeded throughout. SIWA_SS=1 gives a quick look."""
import os
import numpy as np
import cv2
from PIL import Image, ImageDraw
from kit import H, W, F, fbm, blur, rng, hexc, finish
from lib import tile_fbm

SS = int(os.environ.get('SIWA_SS', '2'))        # supersampling of the salt and the lake (1 for a quick look)
BS = 2 * SS                                      # supersampling of the far shore

SW_F = 1100.0                  # focal length in card px
SW_HZ = 1000                   # the horizon row
SW_CX = 450.0
SW_CAM = 0.9                   # the camera's height over the salt, m
SW_PAD = 74                    # rows of ground worked out below the card: near ridges rise into view, shadows reach
SW_B0, SW_B1 = 876, 1010       # the rows of the far-shore band
_AZ, _EL = np.radians(104.0), np.radians(9.0)
SW_SUN = np.array([np.cos(_EL) * np.sin(_AZ), np.sin(_EL), np.cos(_EL) * np.cos(_AZ)], F)   # right, low, a bit behind


def sw_lin(h):
    return np.power(np.array(hexc(h), F) / 255.0, 2.2).astype(F)


def sw_disp(x):
    return np.power(np.clip(x, 0, None), 1 / 2.2).astype(F)


def sw_ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def sw_mix(a, b, t):
    t = np.asarray(t, F)
    if t.ndim == np.ndim(a) - 1:
        t = t[..., None]
    return a * (1 - t) + b * t


def sw_n1(u, seed):
    """Smooth 1D noise (unit variance-ish)."""
    v = rng(seed).normal(0, 1, 4096).astype(F)
    u = np.asarray(u, np.float64) + 2048.0
    i = np.floor(u).astype(np.int64)
    t = (u - i).astype(F)
    t = t * t * (3 - 2 * t)
    return v[i % 4096] * (1 - t) + v[(i + 1) % 4096] * t


def sw_hash(i, j, s):
    """Deterministic pseudo-random floats in [0, 1) for integer lattice coordinates."""
    h = (np.asarray(i, np.int64) * 374761393 + np.asarray(j, np.int64) * 668265263 + int(s) * 1442695041) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((h ^ (h >> 16)) & 0xFFFFFF).astype(F) / F(16777216.0)


# ------------------------------------------------------------------ light and sky
SUN_COL = sw_lin('FFD0A2') * 3.0       # the low sun, peach-gold
AMB_COL = sw_lin('C6C8E8') * 0.92      # the sky dome, lilac-blue
WARM_AMB = sw_lin('F6C9A8') * 0.22     # the brighter, warmer sky on the sun's side
SW_SKY = [(0.0, 'F5DAC9'), (0.7, 'F8D0B6'), (2.2, 'F7C8B2'), (5.5, 'F1C6BF'), (10.0, 'E6C8D2'), (16.0, 'D6CAE0'),
          (24.0, 'C5CCE6'), (34.0, 'B5C8E6'), (46.0, 'AAC2E3')]
_SE = np.array([e for e, _ in SW_SKY], F)
_SC = np.array([sw_lin(h) for _, h in SW_SKY], F)
SW_GLOW = sw_lin('FFC898')


def sw_sky(dx, dy, dz):
    """Linear radiance of the sky in a direction: powder blue and lilac high up, peach and apricot near the horizon,
    warmer on the side of the low sun (behind us on the right)."""
    e = np.degrees(np.arcsin(np.clip(dy, 0, 1))).astype(F)
    col = np.stack([np.interp(e, _SE, _SC[:, c]) for c in range(3)], -1).astype(F)
    side = np.clip(0.5 + 1.2 * dx, 0, 1)
    low = np.exp(-e / 8.0)
    col = col * (1 + 0.10 * (side - 0.5) * low)[..., None] + (0.05 * low * low * side)[..., None] * SW_GLOW
    return col.astype(F)


def sw_dirs(x, y):
    dx = (x - SW_CX) / SW_F
    dy = (SW_HZ - y) / SW_F
    n = np.sqrt(dx * dx + dy * dy + 1)
    return (dx / n).astype(F), (dy / n).astype(F), (1 / n).astype(F)


def sw_sky_img(q, rows, seed):
    y = ((np.arange(rows * q, dtype=F) + 0.5) / q)[:, None]
    x = ((np.arange(W * q, dtype=F) + 0.5) / q)[None, :]
    dx, dy, dz = sw_dirs(x, y)
    sky = sw_sky(dx, np.maximum(dy, 0), dz)
    hh, ww = rows * q, W * q
    # a few very thin high wisps: above the words, and low on the right over the hill
    st = cv2.resize(fbm(max(8, hh // 26), max(8, ww // 3), 7, 5, seed), (ww, hh), interpolation=cv2.INTER_CUBIC)
    st2 = cv2.resize(fbm(max(8, hh // 30), max(8, ww // 4), 9, 4, seed + 1), (ww, hh), interpolation=cv2.INTER_CUBIC)
    band = np.exp(-((y - 92) / 40) ** 2) + np.exp(-((y - 938) / 9) ** 2) * sw_ss(560, 660, x) * 0.8
    cl = np.clip((st - 0.55) * 4.0, 0, 1) * np.clip((st2 - 0.42) * 3.0, 0, 1) * band
    cl = cv2.GaussianBlur(cl.astype(F), (0, 0), sigmaX=6 * q, sigmaY=0.9 * q)
    sky = sky * (1 + 0.07 * cl)[..., None] + (0.05 * cl)[..., None] * SW_GLOW
    return sky.astype(F)


# ------------------------------------------------------------------ the far shore
def sw_canvas(bs):
    return (SW_B1 - SW_B0) * bs, W * bs


def sw_mask(fn, bs):
    h, w = sw_canvas(bs)
    im = Image.new('L', (w, h), 0)
    fn(ImageDraw.Draw(im), bs)
    return np.asarray(im).astype(F) / 255.0


def sw_palm(d, k, x, base, h, lean, r, wd=1.0):
    """A date palm in silhouette: a slim trunk and a crown of arching fronds with leaflets on the bigger ones."""
    def P(px, py):
        return (px * k, (py - SW_B0) * k)
    prev = None
    for t in np.linspace(0, 1, 9):
        p = (x + lean * t ** 1.6, base - h * t)
        if prev is not None:
            d.line([P(*prev), P(*p)], fill=255, width=max(1, int(round(wd * (1.2 - 0.5 * t) * k))))
        prev = p
    tx, ty = x + lean, base - h
    nf = int(r.integers(13, 18))
    for i in range(nf):
        th = -np.pi - 0.45 + (i + r.uniform(0.2, 0.8)) * (np.pi + 0.9) / nf
        L = h * r.uniform(0.27, 0.38) * (1.0 - 0.18 * abs(np.sin(th)))
        droop = 0.45 + 0.45 * abs(np.cos(th))
        pts = [(tx + L * (np.cos(th) * t), ty + L * (np.sin(th) * t + droop * t * t)) for t in np.linspace(0, 1, 9)]
        for j in range(8):
            wj = max(1, int(round((0.11 * L * (1 - j / 8.5) + 0.3) * k)))
            d.line([P(*pts[j]), P(*pts[j + 1])], fill=255, width=wj)
        if h * k > 70:
            for t in np.linspace(0.25, 0.9, 6):
                j = int(t * 8)
                px, py = pts[j]
                ang = np.arctan2(pts[j + 1][1] - py, pts[j + 1][0] - px)
                for sgn in (-1, 1):
                    a2 = ang + sgn * 1.1
                    ll = 0.16 * L * (1.1 - t)
                    d.line([P(px, py), P(px + ll * np.cos(a2), py + ll * np.sin(a2) + 0.35 * ll)], fill=255,
                           width=max(1, int(0.2 * k)))
    d.ellipse([P(tx - h * 0.045, ty - h * 0.035), P(tx + h * 0.045, ty + h * 0.05)], fill=255)


def sw_rim(m, bs, dx=1.3, dy=0.7):
    """Where a silhouette faces the sun (right, a little up): lit rim fraction."""
    sx, sy = max(1, int(dx * bs)), max(1, int(dy * bs))
    right = np.zeros_like(m)
    right[:, :-sx] = m[:, sx:]
    up = np.zeros_like(m)
    up[sy:] = m[:-sy]
    rim = m * np.clip((1 - right) + 0.45 * (1 - up), 0, 1)
    return np.clip(blur(rim, 0.45 * bs), 0, 1)


def sw_haze_row(bs):
    x = ((np.arange(W * bs, dtype=F) + 0.5) / bs)
    dx, dy, dz = sw_dirs(x, np.full_like(x, SW_HZ - 7.0))
    return sw_sky(dx, dy, dz)


class SwRelief:
    """A small 2.5D scene over part of the far-shore band at bs x: depth (card px toward the far side), normal in the
    camera's frame (x right, y up, z away), albedo."""

    def __init__(self, x0, x1, bs):
        self.x0, self.x1, self.bs = x0, x1, bs
        self.h, self.w = (SW_B1 - SW_B0) * bs, (x1 - x0) * bs
        self.z = np.full((self.h, self.w), 1e6, F)
        self.n = np.zeros((self.h, self.w, 3), F)
        self.n[..., 2] = -1
        self.alb = np.zeros((self.h, self.w, 3), F)
        j, i = np.mgrid[0:self.h, 0:self.w].astype(F)
        self.X = x0 + (i + 0.5) / bs
        self.Y = SW_B0 + (j + 0.5) / bs

    def mask(self, pts):
        im = Image.new('L', (self.w, self.h), 0)
        ImageDraw.Draw(im).polygon([((x - self.x0) * self.bs, (y - SW_B0) * self.bs) for x, y in pts], fill=255)
        return np.asarray(im) > 127

    def dist(self, m):
        return cv2.distanceTransform(m.astype(np.uint8), cv2.DIST_L2, 5).astype(F) / self.bs

    def normals(self, P):
        gy, gx = np.gradient(P.astype(F))
        gx, gy = gx * self.bs, gy * self.bs
        n = np.dstack([-gx, gy, -np.ones_like(gx)])
        return n / np.linalg.norm(n, axis=2, keepdims=True)

    def put(self, m, z, n, alb, force=False):
        z = np.broadcast_to(np.asarray(z, F), m.shape)
        sel = m if force else m & (z < self.z)
        self.z[sel] = z[sel]
        self.n[sel] = np.broadcast_to(np.asarray(n, F), self.n.shape)[sel]
        self.alb[sel] = np.broadcast_to(np.asarray(alb, F), self.alb.shape)[sel]

    def shade(self, sun, amb, bounce, reach=60.0):
        bs = self.bs
        a = (self.z < 1e5).astype(F)
        n = self.n
        lit = np.clip((n * SW_SUN).sum(2), 0, 1)
        sh = np.ones_like(lit)
        jj, ii = np.mgrid[0:self.h, 0:self.w].astype(F)
        for s in np.geomspace(0.6, reach, 18):
            zs = cv2.remap(self.z, (ii + SW_SUN[0] * s * bs).astype(F), (jj - SW_SUN[1] * s * bs).astype(F), cv2.INTER_NEAREST,
                           borderMode=cv2.BORDER_CONSTANT, borderValue=1e6)
            sh = np.minimum(sh, np.where(zs < self.z + SW_SUN[2] * s - 0.6, 0.0, 1.0).astype(F))
        sh = blur(sh, 0.5 * bs)
        zf = np.where(a > 0, self.z, np.max(np.where(a > 0, self.z, 0)) + 15).astype(F)
        ao = np.clip(1 - 0.05 * (zf - blur(zf, 3.0 * bs)), 0.6, 1.08)
        up = n[..., 1]
        light = sun * (lit * sh)[..., None] + amb * ((0.62 + 0.38 * up) * ao)[..., None] \
            + bounce * (np.clip(-up, 0, 1) * 0.5 + 0.2)[..., None]
        return self.alb * light, a


def sw_block(rel, x0, x1, top, bot, z, depth, seed, lumps, win=True, rc_max=5.0):
    """A melted mud-brick block: tapering walls, a sagging rounded top, rounded edges, lumps and drip grooves, window
    holes, and its sunlit side face swept toward the vanishing point."""
    r = rng(seed)
    hgt = bot - top
    tap = min(1.8, hgt * 0.06)
    rc = min(rc_max, (x1 - x0) * 0.34, hgt * 0.45)
    xs = np.linspace(x0 + tap, x1 - tap, 30)
    dl = np.minimum(xs - xs[0], xs[-1] - xs)
    corner = np.where(dl < rc, rc - np.sqrt(np.maximum(rc * rc - (rc - dl) ** 2, 0)), 0)
    ytop = top + 0.55 * sw_n1(xs / 2.6, seed) + 0.9 * np.sin(np.pi * (xs - xs[0]) / (xs[-1] - xs[0])) * r.uniform(-0.6, 1.0) + corner
    front = [(x0, bot)] + list(zip(xs, ytop)) + [(x1, bot)]
    fm = rel.mask(front)
    rho = depth / 650.0

    def back(p):
        return (p[0] + (SW_CX - p[0]) * rho, p[1] + (SW_HZ - p[1]) * rho)
    rpts = [(x, y) for x, y in zip(xs, ytop) if x > xs[-1] - rc - 0.5] + [(x1, bot)]
    side = rpts + [back(p) for p in rpts[::-1]]
    sm = rel.mask(side) & ~fm
    X, Y = rel.X, rel.Y
    # the front face: rounded edges, lumps, drips running down from the top
    d = rel.dist(fm)
    rb = 1.5
    bev = rb * np.sqrt(1 - (1 - np.clip(d / rb, 0, 1)) ** 2)
    drip = np.clip(sw_n1(X * 0.55 + seed, seed + 3) - 0.6, 0, None) * np.exp(-np.clip(Y - top, 0, None) / (0.45 * hgt + 1))
    P = bev + 0.45 * lumps - 0.5 * drip
    alb0 = sw_lin('C49B6E') * r.uniform(0.92, 1.06)
    tone = 1 + 0.08 * lumps - 0.10 * drip
    alb = alb0 * tone[..., None]
    rel.put(fm, z - P, rel.normals(P), alb)
    # the side face toward the sun
    sd = max(0.5, (x1 - x0) * 0 + abs(SW_CX - x1) * rho)
    zs = z + depth * np.clip((X - (x1 - tap)) / sd, 0, 1) - 0.4 * lumps
    ns = np.zeros(X.shape + (3,), F)
    ns[..., 0] = 1.0
    ns[..., 1] = 0.08 * lumps
    ns[..., 2] = -0.15 + 0.12 * lumps
    ns /= np.linalg.norm(ns, axis=2, keepdims=True)
    rel.put(sm, zs, ns, alb0 * (1 + 0.08 * lumps)[..., None])
    # window holes
    if win and hgt > 11 and x1 - x0 > 9:
        holes = []
        yy = top + 5.5 + r.uniform(0, 2)
        while yy < bot - 4:
            xx = x0 + 3.5 + r.uniform(0, 3)
            while xx < x1 - 4:
                if r.random() < 0.5:
                    ww, hh = r.uniform(2.2, 3.2), r.uniform(3.0, 4.4)
                    holes.append([(xx, yy + hh), (xx, yy + 0.5), (xx + ww / 2, yy - 0.2), (xx + ww, yy + 0.5), (xx + ww, yy + hh)])
                xx += r.uniform(5.5, 9.0)
            yy += r.uniform(6.5, 9.0)
        for hpts in holes:
            hm = rel.mask(hpts) & fm
            rel.put(hm, z + 2.0, (0.0, 0.0, -1.0), sw_lin('241A17'), force=True)


def sw_fortress(bs, seed):
    """Shali: melted mud-brick houses, walls and towers stacked up a hill of rubble, the old minaret near the top."""
    rel = SwRelief(88, 436, bs)
    r = rng(seed)
    lumps = (fbm(rel.h, rel.w, 42, 4, seed) - 0.5) * 2.2
    X, Y = rel.X, rel.Y
    # the hill of rubble and fallen houses
    xs = np.linspace(92, 432, 90)
    prof = 1003.5 - 46 * np.exp(-((xs - 262) / 112) ** 2) - 2.2 * sw_n1(xs / 7.0, seed) - 1.2 * sw_n1(xs / 2.5, seed + 1)
    m = rel.mask([(92, 1012)] + list(zip(xs, prof)) + [(432, 1012)])
    dome = np.sqrt(np.clip(rel.dist(m) / 26.0, 0, 1))
    P = 16 * dome + 0.9 * lumps
    rel.put(m, 100 - P, rel.normals(P), sw_lin('A9825C') * (1 + 0.12 * lumps)[..., None])

    def hill_y(x):
        return float(np.interp(x, xs, prof))
    # tiers of houses, from the top of the hill down to its foot
    tiers = [(214, 322, (910, 930), 0, 78, (16, 30)),
             (170, 360, (930, 951), 6, 64, (15, 34)),
             (130, 392, (950, 968), 10, 50, (16, 38)),
             (106, 418, (970, 986), 13, 36, (18, 44))]
    k = 0
    for ti, (xa, xb, (ta, tb), drop, z, (wa, wb)) in enumerate(tiers):
        x = xa + r.uniform(-3, 3)
        while x < xb:
            w = r.uniform(wa, wb)
            x1 = min(x + w, xb + 4)
            top = r.uniform(ta, tb)
            if ti == 2 and r.random() < 0.18:
                top -= r.uniform(8, 14)                               # a tower rising above its neighbours
            bot = max(hill_y((x + x1) / 2) + drop + 14, top + 12) if ti < 3 else 1006
            sw_block(rel, x, x1, top, bot, z + r.uniform(-3, 3), r.uniform(7, 15), seed + 17 * k, lumps)
            x = x1 - r.uniform(0.5, 3.5)
            k += 1
    # the old mosque's minaret: a tapering cone with a rounded cap and a little balcony
    mx = 289.0
    pts = [(mx - 5.6, 972), (mx - 3.1, 910), (mx - 2.0, 905.2), (mx, 903.6), (mx + 2.0, 905.2), (mx + 3.1, 910), (mx + 5.6, 972)]
    mm = rel.mask(pts)
    d = rel.dist(mm)
    P = 3.2 * np.sqrt(np.clip(d / 3.2, 0, 1)) + 0.35 * lumps
    rel.put(mm, 70 - P, rel.normals(P), sw_lin('C9A176') * (1 + 0.08 * lumps)[..., None])
    ring = rel.mask([(mx - 4.9, 924), (mx + 4.9, 924), (mx + 4.6, 926.2), (mx - 4.6, 926.2)])
    rel.put(ring, 67.5, (0.0, 0.25, -0.97), sw_lin('BE976C'))
    for wy in (934, 948):
        hm = rel.mask([(mx - 0.8, wy + 2.6), (mx - 0.8, wy), (mx + 0.8, wy), (mx + 0.8, wy + 2.6)])
        rel.put(hm, 72, (0.0, 0.0, -1.0), sw_lin('241A17'), force=True)
    rgb, a = rel.shade(SUN_COL * 0.74, AMB_COL * 0.92, sw_lin('D9B9A0') * 0.18)
    return rel, rgb, a


def sw_dakrour(bs, seed):
    """The small rocky Dakrour hill: two humps of weathered sandstone with gullies and strata, lit from the right."""
    rel = SwRelief(584, 810, bs)
    xs = np.linspace(590, 806, 90)
    prof = (1004 - 44 * np.exp(-((xs - 670) / 40) ** 2) - 33 * np.exp(-((xs - 742) / 28) ** 2) - 10 * np.exp(-((xs - 782) / 15) ** 2)
            - 3.2 * np.abs(sw_n1(xs / 6.5, seed)) - 1.6 * np.abs(sw_n1(xs / 2.2, seed + 1)) - 0.6 * sw_n1(xs / 0.9, seed + 4))
    m = rel.mask([(590, 1012)] + list(zip(xs, prof)) + [(806, 1012)])
    X, Y = rel.X, rel.Y
    g = fbm(rel.h, rel.w, 30, 5, seed + 2) - 0.5
    g2 = cv2.resize(fbm(max(8, rel.h // 3), max(8, rel.w), 30, 3, seed + 5), (rel.w, rel.h), interpolation=cv2.INTER_CUBIC) - 0.5
    strata = np.sin(Y * 0.9 + 3.0 * sw_n1(X / 11.0, seed + 3)) * 0.25
    P = 14 * np.sqrt(np.clip(rel.dist(m) / 20.0, 0, 1)) + 6.0 * g + 3.0 * g2 + strata
    alb = sw_lin('A8835E') * (1 + 0.6 * g + 0.06 * strata)[..., None]
    rel.put(m, 160 - P, rel.normals(P), alb)
    rgb, a = rel.shade(SUN_COL * 0.60, AMB_COL * 0.85, sw_lin('D9B9A0') * 0.12)
    return rel, rgb, a


def sw_skyline(bs, seed):
    """The far shore over the band rows, as one premultiplied colour and coverage (linear RGB)."""
    r = rng(seed)
    hzc = sw_haze_row(bs)[None, :, :]
    hh, ww = sw_canvas(bs)
    prem = np.zeros((hh, ww, 3), F)
    acc = np.zeros((hh, ww), F)

    def over(rgb, a):
        nonlocal prem, acc
        prem = rgb * a[..., None] + prem * (1 - a)[..., None]
        acc = a + acc * (1 - a)

    def palms_layer(rows, shade, lit, haze, rk):
        m = sw_mask(lambda d, k: [sw_palm(d, k, *p, r=r, wd=wd) for p, wd in rows], bs)
        rim = sw_rim(m, bs) * rk
        col = sw_mix(np.zeros((hh, ww, 3), F) + shade, np.zeros((hh, ww, 3), F) + lit, rim)
        return sw_mix(col, np.broadcast_to(hzc, col.shape), haze), m

    # far groves: many small palms, hazy
    far = []
    x = -8.0
    while x < 912:
        dens = 0.55 + 0.45 * np.sin(x / 57.0 + 1.3) ** 2
        far.append(((x, 1001.0, r.uniform(11, 23), r.uniform(-1.5, 1.5)), 0.8))
        x += r.uniform(2.2, 6.5) / dens
    col, m = palms_layer(far, sw_lin('5C6A4E'), sw_lin('A39467'), 0.58, 0.6)
    over(col, m)
    # a low hazy tree line along the far groves
    tl = sw_mask(lambda d, k: [d.ellipse([(xx - rw) * k, (1001 - rh - SW_B0) * k, (xx + rw) * k, (1003 - SW_B0) * k], fill=255)
                               for xx, rw, rh in zip(np.arange(-10, 912, 5.5), r.uniform(3, 7, 168), r.uniform(4, 9, 168))], bs)
    over(sw_mix(np.zeros((hh, ww, 3), F) + sw_lin('5A6848'), np.broadcast_to(hzc, (hh, ww, 3)), 0.55), tl)
    # Dakrour on the right, Shali on the left
    rel, rgb, a = sw_dakrour(bs, seed + 1)
    hz = hzc[:, rel.x0 * bs:rel.x1 * bs]
    full, fa = np.zeros((hh, ww, 3), F), np.zeros((hh, ww), F)
    full[:, rel.x0 * bs:rel.x1 * bs] = sw_mix(rgb, np.broadcast_to(hz, rgb.shape), 0.36)
    fa[:, rel.x0 * bs:rel.x1 * bs] = a
    over(full, blur(fa, 0.3 * bs))
    rel, rgb, a = sw_fortress(bs, seed + 2)
    hz = hzc[:, rel.x0 * bs:rel.x1 * bs]
    full, fa = np.zeros((hh, ww, 3), F), np.zeros((hh, ww), F)
    full[:, rel.x0 * bs:rel.x1 * bs] = sw_mix(rgb, np.broadcast_to(hz, rgb.shape), 0.19)
    fa[:, rel.x0 * bs:rel.x1 * bs] = a
    over(full, blur(fa, 0.3 * bs))
    # nearer palms, in clusters, taller, with the sun on their right sides
    near = []
    for cx, n, spread in ((40, 7, 40), (125, 6, 34), (405, 8, 40), (478, 7, 40), (548, 8, 46), (612, 3, 24), (820, 8, 50), (885, 4, 24)):
        for _ in range(n):
            xx = cx + r.uniform(-spread, spread)
            hgt = r.uniform(20, 40) if not (560 < xx < 800) else r.uniform(16, 26)
            near.append(((xx, 1002.0, hgt, r.uniform(-3.0, 3.0)), 1.0))
    for xx in np.linspace(230, 330, 6):
        near.append(((xx + r.uniform(-6, 6), 1002.0, r.uniform(14, 22), r.uniform(-2, 2)), 0.9))
    col, m = palms_layer(near, sw_lin('475538'), sw_lin('B29A5E'), 0.30, 0.9)
    over(col, m)
    # scrub, reeds and small trees right at the water
    def scrub(d, k):
        xx = -10.0
        while xx < 912:
            rw, rh = r.uniform(2.5, 7.5), r.uniform(1.5, 5.0)
            d.ellipse([(xx - rw) * k, (1002 - rh * 1.6 - SW_B0) * k, (xx + rw) * k, (1003.2 - SW_B0) * k], fill=255)
            if r.random() < 0.12:
                tw, th = r.uniform(5, 9), r.uniform(6, 11)
                d.ellipse([(xx - tw) * k, (1001 - th * 1.5 - SW_B0) * k, (xx + tw) * k, (1001 - SW_B0) * k], fill=255)
            if r.random() < 0.3:
                for _ in range(4):
                    rx = xx + r.uniform(-4, 4)
                    d.line([(rx * k, (1002.5 - SW_B0) * k), ((rx + r.uniform(-1, 1)) * k, (1002.5 - r.uniform(4, 9) - SW_B0) * k)],
                           fill=255, width=max(1, int(0.35 * k)))
            xx += rw * r.uniform(0.7, 1.4)
    m = sw_mask(scrub, bs)
    rim = sw_rim(m, bs, 1.0, 0.8) * 0.8
    col = sw_mix(np.zeros((hh, ww, 3), F) + sw_lin('46553A'), np.zeros((hh, ww, 3), F) + sw_lin('968A52'), rim)
    over(sw_mix(col, np.broadcast_to(hzc, col.shape), 0.27), m)
    return prem, acc


# ------------------------------------------------------------------ the salt crust
class SwTex:
    """Tiling noise sampled in world metres; each use fades where it gets finer than a pixel."""

    def __init__(self, seed, n=512):
        self.n = n
        self.t = []
        for k in range(3):
            t = tile_fbm(n, 8, 4, seed + 7 * k)
            self.t.append(((t - t.mean()) / (t.std() + 1e-6)).astype(F))

    def at(self, X, Z, lam, fp, k=0, ang=0.0):
        c, s = np.cos(ang), np.sin(ang)
        sc = self.n / 8.0 / lam
        mx = np.mod((X * c - Z * s) * sc, self.n).astype(F)
        my = np.mod((X * s + Z * c) * sc, self.n).astype(F)
        v = cv2.remap(self.t[k], mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
        return v * np.exp(-(3.0 * fp / lam) ** 2)


def sw_cells(X, Z, a, jit, seed):
    """Jittered hexagonal Voronoi in world metres: distance to the nearest cell border, the nearest cell and the cell
    across that border, and the nearest cell's point."""
    rh = a * 0.8660254
    jb = np.floor(Z / rh).astype(np.int64)
    d1 = np.full(X.shape, np.inf, F)
    i1 = np.zeros(X.shape, np.int64)
    j1 = np.zeros(X.shape, np.int64)
    p1x = np.zeros(X.shape, F)
    p1z = np.zeros(X.shape, F)

    def cands():
        for dj in (-1, 0, 1, 2):
            jj = jb + dj
            ib = np.floor(X / a - 0.5 * (jj & 1)).astype(np.int64)
            for di in (-1, 0, 1, 2):
                ii = ib + di
                px = ((ii + 0.5 * (jj & 1)) + jit * (sw_hash(ii, jj, seed) - 0.5)) * a
                pz = (jj + jit * 0.9 * (sw_hash(ii, jj, seed + 1) - 0.5)) * rh
                yield ii, jj, px.astype(F), pz.astype(F)
    for ii, jj, px, pz in cands():
        d = (X - px) ** 2 + (Z - pz) ** 2
        m = d < d1
        d1[m], i1[m], j1[m], p1x[m], p1z[m] = d[m], ii[m], jj[m], px[m], pz[m]
    e = np.full(X.shape, np.inf, F)
    i2 = np.zeros(X.shape, np.int64)
    j2 = np.zeros(X.shape, np.int64)
    for ii, jj, px, pz in cands():
        L = np.sqrt((px - p1x) ** 2 + (pz - p1z) ** 2) + F(1e-7)
        ee = ((X - px) ** 2 + (Z - pz) ** 2 - d1) / (2 * L)
        ee[(ii == i1) & (jj == j1)] = np.inf
        m = ee < e
        e[m], i2[m], j2[m] = ee[m], ii[m], jj[m]
    return e, i1, j1, i2, j2, p1x, p1z


def sw_salt(X, Z, fp, tex, seed):
    """Height of the salt surface over the water level (m) and what the shading needs to know about it."""
    e, i1, j1, i2, j2, p1x, p1z = sw_cells(X, Z, 0.47, 0.62, seed)
    k1 = i1 * 100003 + j1
    k2 = i2 * 100003 + j2
    lo, hi = np.minimum(k1, k2), np.maximum(k1, k2)
    del k1, k2
    q1, q2, q3 = sw_hash(lo, hi, seed + 5), sw_hash(lo, hi, seed + 6), sw_hash(lo, hi, seed + 7)
    del lo, hi
    var = np.clip(1 + 0.35 * tex.at(X, Z, 0.32, fp, 0, 0.4), 0.3, 1.8)
    A = (0.013 + 0.018 * q1) * var                      # ridge height
    w = 0.034 + 0.020 * q2                              # ridge half width
    weff = np.sqrt(w * w + (0.7 * fp) ** 2)
    ridge = A * (w / weff) * np.exp(-(e / weff) ** 2)
    rn = ridge / (A + 1e-6)
    dish = 0.004 * np.exp(-e / 0.09)
    c1, c2 = sw_hash(i1, j1, seed + 2) - 0.5, sw_hash(i1, j1, seed + 3) - 0.5
    tilt = 0.016 * (c1 * (X - p1x) + c2 * (Z - p1z)) * sw_ss(0.0, 0.12, e)
    gw = 0.0055 + 0.004 * q2
    geff = np.sqrt(gw * gw + (0.7 * fp) ** 2)
    crack = ((q3 > 0.3) * (gw / geff) * np.exp(-(e / geff) ** 2)).astype(F) * np.clip(var - 0.6, 0, 1)
    micro = 0.0016 * tex.at(X, Z, 0.11, fp, 1, 0.7) + 0.0008 * tex.at(X, Z, 0.03, fp, 2, 1.9) + 0.0005 * tex.at(X, Z, 0.011, fp, 0, 2.6)
    hgt = ridge + dish + tilt + micro * (1 + 0.6 * rn) - 0.012 * crack
    c3 = sw_hash(i1, j1, seed + 4)
    del e, i1, j1, i2, j2, p1x, p1z, q1, q2, q3, var, A, w, weff, ridge, dish, c1, c2, tilt, micro
    # the shore: the crust slopes gently down under the lake; puddles let the water in between the plates
    zs = 4.7 + 0.10 * X + 0.7 * sw_n1(X / 2.0, seed + 8) + 0.3 * sw_n1(X / 0.7, seed + 9)
    dz_ = zs - Z
    base = np.where(dz_ > 0, np.minimum(0.017 * dz_, 0.02), 0.03 * dz_ - 0.004 * dz_ * dz_)
    base = np.maximum(base, -9.0)
    pud = np.clip((tex.at(X, Z, 1.3, fp * 0, 1, 2.4) - 0.7) * 2.2, 0, 1) * sw_ss(2.3, 3.4, Z)
    base = base - 0.05 * pud
    hgt = hgt + base
    return hgt.astype(F), rn.astype(F), crack, c3


def sw_ripples(X, Z, fpX, fpZ, tex, seed):
    """Slopes of the faint ripples on the lake, each train faded where it gets finer than a pixel; the slope variance
    it loses there comes back as roughness."""
    r = rng(seed)
    hx = np.zeros(X.shape, F)
    hz = np.zeros(X.shape, F)
    lost = np.zeros(X.shape, F)
    patch = np.clip(0.75 + 0.45 * tex.at(X, Z, 4.0, fpZ * 0, 2, 0.3), 0.2, 1.6)
    for ang, lam, amp in ((8, 2.2, 0.0016), (-14, 1.3, 0.0016), (23, 0.8, 0.0015), (-31, 0.5, 0.0014), (3, 0.31, 0.0013),
                          (41, 0.2, 0.0011), (-6, 0.13, 0.0010)):
        a = np.radians(ang + 90)                                   # mostly running across the view
        ux, uz = np.cos(a), np.sin(a)
        k = 2 * np.pi / lam
        ph = r.uniform(0, 2 * np.pi)
        fp = np.sqrt((ux * fpX) ** 2 + (uz * fpZ) ** 2)
        fade = np.exp(-3.0 * (2 * fp / lam) ** 2)
        c = (np.cos(k * (ux * X + uz * Z) + ph) * amp * fade * patch).astype(F)
        hx += c * ux
        hz += c * uz
        lost += 0.5 * (amp * patch) ** 2 * (1 - fade * fade)
    return hx, hz, lost


SIG = np.array([12.0, 1.9, 1.15], F)        # the lake's absorption per metre (red goes first, then green)
BODY = sw_lin('36C0C0') * 1.05             # light scattered up out of the deep turquoise water


def sw_ground(env, envb, tex, ss, seed):
    """The salt shore and the lake, every row below the horizon down past the card (in strips, to keep memory low),
    then searched for parallax and brought to the card at 1x (linear RGB, rows SW_HZ..H) with the glint map."""
    J = (H + SW_PAD - SW_HZ) * ss
    Wc = W * ss
    jy = ((np.arange(J, dtype=F) + 0.5) / ss)[:, None]           # card rows below the horizon
    xs = ((np.arange(Wc, dtype=F) + 0.5) / ss)[None, :]
    Zr = SW_F * SW_CAM / jy
    Z = np.broadcast_to(Zr, (J, Wc)).astype(F)
    X = ((xs - SW_CX) * Zr / SW_F).astype(F)
    step = 96 * ss
    strips = [(r0, min(J, r0 + step)) for r0 in range(0, J, step)]

    def fps(r0, r1):
        fx_ = Z[r0:r1] / (SW_F * ss)
        fz_ = Z[r0:r1] ** 2 / (SW_F * SW_CAM * ss)
        return fx_.astype(F), fz_.astype(F)
    hgt = np.empty((J, Wc), F)
    rn = np.empty((J, Wc), F)
    crack = np.empty((J, Wc), F)
    c3 = np.empty((J, Wc), F)
    for r0, r1 in strips:
        fx_, fz_ = fps(r0, r1)
        hgt[r0:r1], rn[r0:r1], crack[r0:r1], c3[r0:r1] = sw_salt(X[r0:r1], Z[r0:r1], np.maximum(fx_, fz_), tex, seed)
    # ---- normals of the salt (world metres)
    gr, gc = np.gradient(hgt)
    hX = gc / (Z / (SW_F * ss))
    hZ = gr / (-Z * Z / (SW_F * SW_CAM * ss))
    del gr, gc
    nn = np.sqrt(hX * hX + hZ * hZ + 1)
    NX, NY, NZ = (-hX / nn).astype(F), (1 / nn).astype(F), (-hZ / nn).astype(F)
    del hX, hZ, nn
    # ---- shadows: march toward the sun over the height field
    SH = np.ones((J, Wc), F)
    for sd in np.geomspace(0.004, 0.42, 16):
        for r0, r1 in strips:
            Zs_ = Z[r0:r1]
            Z2 = np.maximum(Zs_ + sd * SW_SUN[2], 0.3)
            mc = ((SW_CX + SW_F * (X[r0:r1] + sd * SW_SUN[0]) / Z2) * ss - 0.5).astype(F)
            mr = ((SW_F * SW_CAM / Z2) * ss - 0.5).astype(F)
            occ = cv2.remap(hgt, mc, mr, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
            pen = 0.0012 + 0.028 * sd
            np.minimum(SH[r0:r1], np.clip((hgt[r0:r1] + sd * SW_SUN[1] - occ) / pen + 0.5, 0, 1), out=SH[r0:r1])
    AO = np.clip(1 - 30 * (blur(hgt, 3.0 * ss) - hgt), 0.5, 1.05).astype(F)
    col = np.empty((J, Wc, 3), F)
    glint = np.empty((J, Wc), F)
    hzc = sw_haze_row(ss)[None, :, :]
    hl = np.hypot(SW_SUN[0], SW_SUN[2])
    gr_ = rng(seed + 11)
    for r0, r1 in strips:
        Zs_, Xs_ = Z[r0:r1], X[r0:r1]
        fpX, fpZ = fps(r0, r1)
        fp = np.maximum(fpX, fpZ)
        h_ = hgt[r0:r1]
        nx, ny, nz, sh, ao = NX[r0:r1], NY[r0:r1], NZ[r0:r1], SH[r0:r1], AO[r0:r1]
        # ---- the salt's colour and light
        mott = tex.at(Xs_, Zs_, 0.9, fp, 2, 1.1)
        alb = sw_lin('F2EEE8') * (1 + 0.035 * mott + 0.03 * rn[r0:r1] - 0.05 * (c3[r0:r1] - 0.5))[..., None]
        alb = alb * (1 - 0.05 * np.clip(mott, 0, 2))[..., None] ** np.array([0.0, 0.4, 1.0], F)   # faint beige mottling
        alb = sw_mix(alb, sw_lin('9A9088'), np.clip(crack[r0:r1] * 0.75, 0, 1))
        wetz = sw_ss(0.007, 0.0, h_) * (h_ > -0.002)
        alb = alb * (1 - 0.28 * wetz)[..., None] * (1 - 0.2 * wetz[..., None] * np.array([0.5, 0.1, 0.0], F))
        dif = np.clip(nx * SW_SUN[0] + ny * SW_SUN[1] + nz * SW_SUN[2], 0, 1) * sh
        side = np.clip((nx * SW_SUN[0] + nz * SW_SUN[2]) / hl, 0, 1)
        amb = (AMB_COL * 0.9) * ((0.60 + 0.40 * ny) * ao)[..., None] + WARM_AMB * (side * ao)[..., None]
        # view directions (from the camera toward each ground point) for spec and the water
        vx = ((xs - SW_CX) / SW_F) * np.ones((r1 - r0, 1), F)
        vy = np.broadcast_to(-jy[r0:r1] / SW_F, (r1 - r0, Wc))
        vn = np.sqrt(vx * vx + vy * vy + 1)
        dx, dy, dz = (vx / vn).astype(F), (vy / vn).astype(F), (1 / vn).astype(F)
        hx_, hy_, hz_ = SW_SUN[0] - dx, SW_SUN[1] - dy, SW_SUN[2] - dz
        hn = np.sqrt(hx_ * hx_ + hy_ * hy_ + hz_ * hz_)
        hx_, hy_, hz_ = hx_ / hn, hy_ / hn, hz_ / hn
        sheen = np.power(np.clip(nx * hx_ + ny * hy_ + nz * hz_, 0, 1), 24) * sh * 0.05
        salt = (alb * ((SUN_COL * 0.86) * dif[..., None] + amb) + (sheen[..., None] * SUN_COL)) * 0.9
        # glints: a few crystal facets (cubes face every way) turned just right to throw the sun back at us
        t3 = gr_.normal(0, 1.0, (r1 - r0, Wc, 3)).astype(F)
        fx, fy, fz = t3[..., 0] + 0.3 * nx, np.abs(t3[..., 1]) + 0.3 * ny, t3[..., 2] + 0.3 * nz
        cg = (fx * hx_ + fy * hy_ + fz * hz_) / np.sqrt(fx * fx + fy * fy + fz * fz)
        keep = gr_.random((r1 - r0, Wc)) < 0.7
        glint[r0:r1] = np.power(np.clip(cg, 0, 1), 900) * keep * sh * (h_ > 0.001) * sw_ss(13.0, 3.5, Zs_)
        del t3, fx, fy, fz, cg, keep, hx_, hy_, hz_, hn
        # ---- the water: ripples, the mirror, Fresnel, and the clear turquoise water over white salt
        rx_, rz_, lost = sw_ripples(Xs_, Zs_, fpX, fpZ, tex, seed + 12)
        wn = np.sqrt(rx_ * rx_ + rz_ * rz_ + 1)
        wx, wy, wz = -rx_ / wn, 1 / wn, -rz_ / wn
        dd = dx * wx + dy * wy + dz * wz
        rx, ry, rz = dx - 2 * dd * wx, np.maximum(dy - 2 * dd * wy, 2e-4), dz - 2 * dd * wz
        mx = ((SW_CX + SW_F * rx / rz) * 2 - 0.5).astype(F)
        my = ((SW_HZ + 0.6 - SW_F * ry / rz) * 2 - 0.5).astype(F)
        refl = cv2.remap(env, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        reflb = cv2.remap(envb, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        lanes = np.clip(0.5 + 0.9 * sw_n1(np.log(Zs_) * 9.0 + 0.02 * Xs_, seed + 13), 0, 1) * sw_ss(8.0, 40.0, Zs_)
        refl = sw_mix(refl, reflb, np.clip(np.sqrt(lost) / 0.0035 + 0.5 * lanes, 0, 1) * 0.85)
        refl = refl * (1 - 0.06 * lanes)[..., None]
        del reflb, mx, my, rx, ry, rz, wx, wy, wz, rx_, rz_, lost
        cosi = np.clip(-dd, 0, 1)
        fr = (0.02 + 0.98 * (1 - cosi) ** 5) * 0.74
        sin_t = np.sqrt(np.clip(1 - cosi * cosi, 0, 1)) / 1.333
        pv = 1 / np.sqrt(1 - sin_t * sin_t)
        depth = np.clip(-h_, 0, None)
        Tv = np.exp(-SIG * (depth * pv)[..., None])
        Ts = np.exp(-SIG * (depth * 1.5)[..., None])
        lw = np.array([SW_SUN[0] / hl * 0.74, 0.67, SW_SUN[2] / hl * 0.74], F)
        difw = np.clip(nx * lw[0] + ny * lw[1] + nz * lw[2], 0, 1) * sh
        bottom = alb * (SUN_COL * 0.55 * difw[..., None] * Ts + amb * np.exp(-SIG * (depth * 1.3)[..., None]))
        water = refl * fr[..., None] + (bottom * Tv + BODY * (1 - Tv)) * (1 - fr)[..., None]
        del refl, Tv, Ts, bottom, difw
        c = sw_mix(salt, water, sw_ss(0.0, 0.0015, -h_))
        col[r0:r1] = sw_mix(c, np.broadcast_to(hzc, c.shape), (1 - np.exp(-Zs_ / 3800.0)))
        del salt, water, alb, amb, c
    del NX, NY, NZ, SH, AO, rn, crack, c3
    # ---- parallax: each column searched for the nearest surface the view ray meets
    s_ = np.maximum(hgt, 0)
    g = np.arange(J, dtype=F)[:, None] - s_ * (jy / SW_CAM) * ss
    Jv = (H - SW_HZ) * ss
    D = int(np.ceil(float(s_.max()) * (H + SW_PAD - SW_HZ) / SW_CAM * ss)) + 2
    D = min(D, J - Jv - 2)
    del s_, hgt
    jrow = np.arange(Jv, dtype=F)[:, None]
    hit = np.zeros((Jv, Wc), np.int32)
    for d_ in range(D + 1):
        hit[g[d_:d_ + Jv] <= jrow] = d_
    j0 = (np.arange(Jv)[:, None] + hit).astype(np.int64)
    del hit
    g0 = np.take_along_axis(g, j0, 0)
    g1 = np.take_along_axis(g, j0 + 1, 0)
    t = np.clip((jrow - g0) / np.maximum(g1 - g0, 1e-4), 0, 1)
    del g, g0, g1
    out = np.empty((Jv, Wc, 3), F)
    for c in range(3):
        out[..., c] = np.take_along_axis(col[..., c], j0, 0) * (1 - t) + np.take_along_axis(col[..., c], j0 + 1, 0) * t
    gl = np.take_along_axis(glint, j0, 0)
    del col, glint, t, j0
    img = cv2.resize(out, (W, H - SW_HZ), interpolation=cv2.INTER_AREA) if ss > 1 else out
    glm = cv2.resize(gl, (W, H - SW_HZ), interpolation=cv2.INTER_AREA) if ss > 1 else gl
    return img, glm


def sw_stars(img, glm, seed):
    """Glints (display RGB in, out): each a bright point with a soft halo, the brightest a small four-pointed flare."""
    r = rng(seed)
    g = np.zeros((H, W), F)
    g[SW_HZ:] = glm
    pt = np.clip(g * 5.0, 0, 1.0)
    fl = np.zeros((H, W), F)
    ys, xs = np.nonzero(g > 0.03)
    if len(ys):
        order = np.argsort(-g[ys, xs])[:90]
        for i in order:
            y, x = ys[i], xs[i]
            b = float(min(1.0, g[y, x] * 4.0)) * r.uniform(0.6, 1.0)
            L = int(3 + 9 * b * (0.45 + 0.55 * (y - SW_HZ) / (H - SW_HZ)))
            for t in range(-L, L + 1):
                k = b * (1 - abs(t) / (L + 1)) ** 2.2
                if 0 <= x + t < W:
                    fl[y, x + t] += k
                if 0 <= y + t < H:
                    fl[y + t, x] += k
    halo = blur(pt, 1.2) * 2.5 + blur(pt, 3.5) * 1.5
    add = np.clip(pt + 1.3 * blur(fl, 0.55) + halo * 0.5, 0, None)
    tint = np.array([1.0, 0.98, 0.95], F)
    return np.clip(img + (1 - 0.72 * img) * np.clip(add, 0, 1)[..., None] * tint, 0, 1)


def sw_tone(x, k=0.80):
    return np.where(x < k, x, k + (1 - k) * (1 - np.exp(-(x - k) / (1 - k)))).astype(F)


# ------------------------------------------------------------------ the card
def d_siwa(seed=331):
    ss, bs = SS, BS
    tex = SwTex(seed + 1)
    # ---- the sky at twice the card's size (the lake mirrors it)
    sky2 = sw_sky_img(2, SW_B1, seed + 2)
    # ---- the far shore
    prem, acc = sw_skyline(bs, seed + 3)
    hb = SW_B1 - SW_B0
    p2 = cv2.resize(prem, (2 * W, 2 * hb), interpolation=cv2.INTER_AREA)
    a2 = cv2.resize(acc, (2 * W, 2 * hb), interpolation=cv2.INTER_AREA)
    env = sky2.copy()
    env[2 * SW_B0:] = p2 + env[2 * SW_B0:] * (1 - a2)[..., None]
    envb = cv2.GaussianBlur(env, (0, 0), sigmaX=1.6, sigmaY=7.0)
    del p2, a2
    # ---- the salt and the lake
    ground, glm = sw_ground(env, envb, tex, ss, seed + 4)
    del env, envb
    img = np.zeros((H, W, 3), F)
    img[:SW_HZ] = cv2.resize(sky2, (W, SW_B1), interpolation=cv2.INTER_AREA)[:SW_HZ]
    img[SW_HZ:] = ground
    del sky2, ground
    p1 = cv2.resize(prem, (W, hb), interpolation=cv2.INTER_AREA)
    a1 = cv2.resize(acc, (W, hb), interpolation=cv2.INTER_AREA)
    img[SW_B0:SW_B1] = p1 + img[SW_B0:SW_B1] * (1 - a1)[..., None]
    # ---- a soft bloom round the brightest light, the film's shoulder, then the glints
    br = np.clip(img - 0.95, 0, None)
    img = img + blur(br, 5.0) * 0.35 + blur(br, 16.0) * 0.18
    img = sw_disp(sw_tone(img))
    img = sw_stars(img, glm, seed + 5)
    return finish(img, 0.10, 0.010, seed + 9)
