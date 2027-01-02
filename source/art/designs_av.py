"""Invitation background, part AV: «حمام الغيّة», a flock of pigeons wheeling over an old Cairo rooftop at golden hour
(Egyptian; engagement, graduation).

On the roofs of old Cairo, in Darb al-Ahmar and all around the old Islamic city, keepers build tall wooden lofts for
their pigeons («غيّة») and in the late afternoon let the flock out to wheel over the domes and minarets, steering it
with a cloth on a long bamboo pole («الراية»). This is that hour, seen from a low camera on such a roof, looking out
toward the low sun and a little up. On the left the loft stands big in the foreground on the roof, in front of the
low parapet: a tall cage of thin slats on short cross-braced legs, a smaller upper box, a board platform on top with
a low rail and a zigzag fringe of cut boards under its edge, landing boards sticking out under small openings and a
couple of perch sticks, painted a faded turquoise with whitewashed posts and a worn red-ochre trim, the grey wood
showing where the paint has worn away. It is backlit: the faces toward us lie in
a cool shade lit by the sky, the faces toward the sun glow golden, and the bright sky shines through the gaps of the
lattice. A bamboo pole tied to its front post rises above it with a crimson cloth at its tip that the low sun shines
through. A few pigeons sit on the platform rail and the landing boards, two more come in to land with their wings
raised and their tails fanned. A large flock, white, blue-grey, chequered, pied, a few dark and a few ash-red, wheels
in a wide loose ring around the open middle of the sky: the near birds pass over the top of the card, big and crisp;
the ring comes down the left side toward the loft, runs far off and tiny along the bottom over the city, in the haze
and the glare of the sun, and climbs again up the right. Every bird is lit from behind: its shaded side takes the
colour of the sky, a thin golden rim runs round the edge that faces the sun and the low sun glows through the flight
feathers, most of all for the birds near the sun. Far below and behind, the domes and minarets of the old city stand
in layers of warm haze, the nearest a dusty rose and the farthest nearly the colour of the sky, and the sun sits low
over them in a soft glare with faint shafts of light rising between the minarets; dust motes drift in the sunlit air.
The parapet is plastered brick openwork that the sunlit haze shines through; on it stand a clay water jar and a
shallow water dish with two pigeons beside them, and grain lies scattered on the shaded roof below. The sky runs from
apricot and peach at the horizon through soft gold to a pale blue-lilac high up, and its calm middle is left for the
words.

How it is drawn. A pinhole camera 1.55 m over the roof is pitched 9 degrees up; every point of the scene is a point in
metres (X right, Y up, Z ahead) projected through it, so the verticals of the loft lean in a little toward the top. The
sky is a function of the direction of view: its elevation picks the colour from a gradient and the angle to the sun
adds the glare (three widths) and the disc. The old city is six layers of silhouettes at 300 m to 4.2 km (blocks,
domes on drums, minarets with balconies and finials, water tanks and tiny lofts on the nearest roofs), drawn at
three times the card's size and hazed by their distance with the colour of the horizon below the sun, denser low
down, with a rim of light on the edges nearest the sun. The loft, the pole, the cloth, the parapet, the jar and the
dish (and the roof under them) are boxes and small meshes in metres that go through a little rasteriser with a depth
buffer at three times the card's size: each face is lit by the low sun (cosine, less on the narrow sides of slats that
the next slat shades),
by the bright sky toward the sun and the bluer sky behind us, and by the warm light bouncing off the roofs; paint wear
reveals the grey wood by a noise threshold per face, and the cloth lets the sun through. Each pigeon is a small 3D
model in metres: a body and head of spheres, a fan of tail feathers, and wings of an arm panel (coverts and eleven
secondaries) and a hand (coverts and ten separate primaries) that turn at the shoulder and the wrist through the wing
beat (the hand lags behind the arm, folds back on the upstroke and spreads its fingers), or hold a V to glide, or
reach up to land. Each is placed along the ring at its own distance (so its size follows from the camera), faced
along the ring with a bank toward its middle (the part of the sky that holds the words, a superellipse, is kept clear
but for four far specks), and drawn from its own polygons, nearest part last, in card-pixel space
at four to six times the card's size; each feather is shaded by its normal (sky, bounce, the sun and the sun shining
through it), its plumage chosen by feather (bars, chequers, pied patches, an iridescent neck), and a rim of sunlight is
laid along the edge that faces the sun; several moments of the wing beat are averaged into each bird, so the wing tips
blur. Far birds fade into the haze. Everything is summed in linear light; the light shafts are a radial blur of the
open sky toward the sun, then a bloom of several widths, a soft shoulder, grain and a light vignette. Seeded
throughout. GHIYA_SS=1 gives a quick look."""
import os
import numpy as np
import cv2
from PIL import Image, ImageDraw
from kit import H, W, F, fbm, rng, hexc, finish

SS = max(1, int(os.environ.get('GHIYA_SS', '3')))      # supersampling of the loft and the skyline (1 for a quick look)

FOC = 780.0                   # focal length in card px
CX = 450.0                    # principal point, column
HZ = 1318.0                   # the horizon row
PITCH = np.radians(9.0)       # the camera looks this much up
CP, SPI = float(np.cos(PITCH)), float(np.sin(PITCH))
CY = HZ - FOC * np.tan(PITCH)  # principal point, row
HC = 1.55                     # the camera's height over the roof, m
SUN_UV = (612.0, 1262.0)      # where the sun sits on the card


def gy_ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def gy_lin(h):
    return ((np.array(hexc(h), F) / 255.0) ** 2.2).astype(F)


def gy_blur(a, sx, sy=None):
    """Gaussian blur; the wide ones on a smaller copy."""
    sy = sx if sy is None else sy
    m = max(sx, sy)
    if m <= 0:
        return a
    if m < 8:
        return cv2.GaussianBlur(a, (0, 0), sigmaX=max(sx, 0.05), sigmaY=max(sy, 0.05))
    k = int(m // 4)
    h, w = a.shape[:2]
    sm = cv2.resize(a, (max(2, w // k), max(2, h // k)), interpolation=cv2.INTER_AREA)
    sm = cv2.GaussianBlur(sm, (0, 0), sigmaX=max(sx / k, 0.05), sigmaY=max(sy / k, 0.05))
    return cv2.resize(sm, (w, h), interpolation=cv2.INTER_LINEAR)


def gy_unit(v):
    v = np.asarray(v, np.float64)
    return v / np.linalg.norm(v)


def gy_cam(P):
    """World points (..., 3) in metres (X right, Y up from the roof, Z ahead) to camera space."""
    P = np.asarray(P, np.float64)
    X, Y, Z = P[..., 0], P[..., 1] - HC, P[..., 2]
    return np.stack([X, Y * CP - Z * SPI, Y * SPI + Z * CP], -1)


def gy_uv(Pc):
    """Camera-space points to card pixels."""
    return np.stack([CX + FOC * Pc[..., 0] / Pc[..., 2], CY - FOC * Pc[..., 1] / Pc[..., 2]], -1)


def gy_back(u, v, z):
    """Card pixel and depth (camera z, m) to camera space."""
    return np.array([(u - CX) * z / FOC, -(v - CY) * z / FOC, z], np.float64)


SUN = gy_unit([(SUN_UV[0] - CX) / FOC, -(SUN_UV[1] - CY) / FOC, 1.0])     # toward the sun, camera space
UPW = np.array([0.0, CP, SPI])                                             # world up, camera space
SUN_C = np.array([1.0, 0.70, 0.43], F) * 4.6      # sunlight
SKY_S = np.array([0.95, 0.70, 0.46], F) * 0.62    # sky light from the side of the sun
SKY_B = np.array([0.50, 0.55, 0.72], F) * 0.50    # sky light from behind us
BOUNCE = np.array([0.62, 0.45, 0.32], F) * 0.30   # off the warm roofs below


def gy_light(n, thin=0.0, occl=1.0, narrow=1.0):
    """Irradiance on a face with camera-space unit normal n (facing the camera); thin > 0 lets the sun through."""
    ns = float(n @ SUN)
    nu = float(n @ UPW)
    sky = (SKY_S * (0.5 + 0.5 * ns) + SKY_B * (0.5 - 0.5 * ns)) * (0.62 + 0.38 * nu)
    e = sky * occl + BOUNCE * (0.5 - 0.5 * nu) * occl + SUN_C * max(ns, 0.0) * narrow
    if thin > 0:
        e = e + SUN_C * float(np.clip(0.30 - 0.70 * ns, 0, 1)) * thin
    return e.astype(F)


# ------------------------------------------------------------------ the sky
SKY_STOPS = [(-3, 'E89A6C'), (0, 'EE9E6E'), (2.5, 'F2AC78'), (6, 'F5BC84'), (12, 'F7CA92'), (20, 'F7D6A6'),
             (30, 'F5DFBA'), (40, 'F1E2C9'), (49, 'E9E0D4'), (57, 'DDDAE0'), (64, 'D0D1E6'), (72, 'C2C8E6')]


def gy_dirs(y0, y1, x0=0, x1=W):
    yy = (np.arange(y0, y1, dtype=F) + 0.5)[:, None]
    xx = (np.arange(x0, x1, dtype=F) + 0.5)[None, :]
    dx = (xx - CX) / FOC + 0 * yy
    dy = -(yy - CY) / FOC + 0 * xx
    n = np.sqrt(dx * dx + dy * dy + 1)
    return dx / n, dy / n, 1 / n


def gy_sky_dir(dx, dy, dz):
    el = np.degrees(np.arcsin(np.clip(dy * CP + dz * SPI, -1, 1)))
    gam = np.arccos(np.clip(dx * SUN[0] + dy * SUN[1] + dz * SUN[2], -1, 1))
    ys = np.array([s for s, _ in SKY_STOPS], F)
    cs = np.array([gy_lin(c) for _, c in SKY_STOPS], F)
    sky = np.stack([np.interp(el, ys, cs[:, c]) for c in range(3)], -1).astype(F)
    low = np.exp(-np.maximum(el, 0) / 12.0)
    glow = 0.62 * np.exp(-gam / 0.040) + 0.34 * np.exp(-gam / 0.13) * (0.45 + 0.55 * low) + 0.16 * np.exp(-gam / 0.40) * low
    sky = sky + glow[..., None] * np.array([1.0, 0.66, 0.36], F)
    disc = gy_ss(0.0085, 0.0062, gam)
    sky = sky * (1 - disc[..., None]) + disc[..., None] * np.array([26.0, 21.0, 14.0], F)
    return sky, el, gam


def gy_sky(seed):
    dx, dy, dz = gy_dirs(0, H)
    sky, el, gam = gy_sky_dir(dx, dy, dz)
    mott = fbm(H, W, 3, 3, seed) - 0.5
    sky = sky * (1 + 0.035 * mott)[..., None]
    return sky.astype(F), el.astype(F), gam.astype(F)


def gy_haze_row(el_deg=0.6):
    """The colour of the haze along the horizon, per column (the sky just over it)."""
    x = np.arange(W, dtype=F) + 0.5
    v = CY - FOC * np.tan(np.radians(el_deg) - PITCH) + 0 * x
    dx = (x - CX) / FOC
    dy = -(v - CY) / FOC
    n = np.sqrt(dx * dx + dy * dy + 1)
    s, _, _ = gy_sky_dir(dx / n, dy / n, 1 / n)
    return s


# ------------------------------------------------------------------ the old city
def gy_city_layer(D, seed, near):
    """One layer of the skyline at D metres: coverage over the band of rows [B0, B1) (card px)."""
    r = rng(seed)
    k = SS
    B0, B1 = int(HZ) - 330, int(HZ) + 240
    im = Image.new('L', (W * k, (B1 - B0) * k), 0)
    d = ImageDraw.Draw(im)
    rows = []

    def pt(X, Y):
        p = gy_uv(gy_cam([X, Y, D]))
        return ((p[0]) * k, (p[1] - B0) * k)

    def poly(pts):
        d.polygon([pt(X, Y) for X, Y in pts], fill=255)

    xa = (0 - CX) * D / FOC * 1.15
    xb = (W - CX) * D / FOC * 1.15
    base = -14.0
    x = xa
    while x < xb:
        w = r.uniform(7, 24)
        h = r.uniform(-3.5, 4.5) + (2.0 if r.random() < 0.3 else 0.0)
        poly([(x, base), (x, h), (x + w, h), (x + w, base)])
        if near and r.random() < 0.35:
            # water tanks and small structures on the roofs
            tx = x + r.uniform(0.5, max(0.6, w - 3))
            poly([(tx, h), (tx, h + 1.6), (tx + 2.2, h + 1.6), (tx + 2.2, h)])
        if near and r.random() < 0.12:
            # a tiny loft on a neighbour's roof with its pole
            lx = x + r.uniform(0.5, max(0.6, w - 3))
            poly([(lx, h), (lx, h + 2.2), (lx + 0.15, h + 2.2), (lx + 0.15, h)])
            poly([(lx + 1.5, h), (lx + 1.5, h + 2.2), (lx + 1.65, h + 2.2), (lx + 1.65, h)])
            poly([(lx - 0.1, h + 2.2), (lx - 0.1, h + 4.0), (lx + 1.75, h + 4.0), (lx + 1.75, h + 2.2)])
            poly([(lx + 1.6, h + 4.0), (lx + 1.75, h + 7.5), (lx + 1.85, h + 7.5), (lx + 1.75, h + 4.0)])
        u = r.random()
        if u < 0.19:
            # a dome on a drum
            R = r.uniform(5, 11)
            cx = x + w / 2
            dh = r.uniform(3, 8)
            poly([(cx - R, h), (cx - R, h + dh), (cx + R, h + dh), (cx + R, h)])
            prof = []
            ogee = r.random() < 0.6
            for t in np.linspace(-1, 1, 41):
                y = (1 - t * t) ** 0.62 * R * (1.18 if ogee else 0.95)
                if ogee:
                    y += 0.22 * R * max(0.0, 1 - abs(t) * 3.2) ** 2
                prof.append((cx + t * R, h + dh + y))
            poly([(cx - R, h + dh)] + prof + [(cx + R, h + dh)])
            top = h + dh + R * (1.18 if ogee else 0.95) + (0.22 * R if ogee else 0)
            poly([(cx - 0.25, top - 0.5), (cx - 0.12, top + 3.0), (cx + 0.12, top + 3.0), (cx + 0.25, top - 0.5)])
        elif u < 0.40:
            # a minaret: square base, an octagonal shaft, balconies, a pavilion and a finial
            cx = x + r.uniform(0.2, 0.8) * w
            Ht = r.uniform(34, 62)
            bw = r.uniform(2.8, 4.2)
            style = r.random()
            y = h
            segs = [(0.38, 1.0), (0.30, 0.82), (0.18, 0.66)] if style < 0.6 else [(0.55, 0.78), (0.30, 0.62)]
            for frac, wf in segs:
                hh = Ht * frac
                poly([(cx - bw * wf / 2, y), (cx - bw * wf / 2, y + hh), (cx + bw * wf / 2, y + hh), (cx + bw * wf / 2, y)])
                y += hh
                # a balcony with its corbels
                bwf = bw * wf * 1.45
                poly([(cx - bw * wf / 2, y - 1.6), (cx - bwf / 2, y - 0.2), (cx - bwf / 2, y + 0.8), (cx + bwf / 2, y + 0.8),
                      (cx + bwf / 2, y - 0.2), (cx + bw * wf / 2, y - 1.6)])
            if style < 0.6:
                # a pavilion on columns and a bulb
                pw = bw * 0.55
                poly([(cx - pw / 2, y), (cx - pw / 2, y + 3.2), (cx + pw / 2, y + 3.2), (cx + pw / 2, y)])
                y += 3.2
                prof = []
                for t in np.linspace(-1, 1, 25):
                    prof.append((cx + t * pw * 0.62, y + (1 - t * t) ** 0.5 * pw * 0.9 + max(0, 1 - abs(t) * 2.5) ** 2 * pw * 0.6))
                poly([(cx - pw * 0.62, y)] + prof + [(cx + pw * 0.62, y)])
                y += pw * 1.45
            else:
                # a pencil minaret: a long cone
                pw = bw * 0.62
                poly([(cx - pw / 2, y), (cx, y + Ht * 0.24), (cx + pw / 2, y)])
                y += Ht * 0.24
            poly([(cx - 0.09, y - 0.3), (cx - 0.05, y + 2.6), (cx + 0.05, y + 2.6), (cx + 0.09, y - 0.3)])
        x += w + (r.uniform(0, 5) if r.random() < 0.5 else 0)
    m = np.asarray(im, F) / 255.0
    m = cv2.resize(m, (W, B1 - B0), interpolation=cv2.INTER_AREA)
    return B0, B1, m


CITY = ((4200.0, 0.0), (2600.0, 0.0), (1500.0, 0.0), (900.0, 0.0), (520.0, 1.0), (300.0, 1.0))


def gy_city(img, seed, haze):
    """Lays the skyline over the sky, far to near; returns the image and the coverage of the band."""
    cov = np.zeros((H, W), F)
    DH = 1500.0
    for i, (D, near) in enumerate(CITY):
        B0, B1, m = gy_city_layer(D, seed + 17 * i, near > 0)
        yy = (np.arange(B0, B1, dtype=F) + 0.5)[:, None]
        a = 1 - np.exp(-D / DH)
        # ground haze: the lower parts fade more
        low = gy_ss(HZ - 40 * 300 / D, HZ + 30, yy)
        a = np.clip(a + (1 - a) * 0.38 * low, 0, 1)
        own = gy_lin('#3A2A2C') * (0.55 + 0.25 * (D < 600)) * 0.35
        a3 = np.broadcast_to(a, (B1 - B0, W))[..., None]
        col = own[None, None, :] * (1 - a3) + haze[None, :, :] * a3 * (0.97 - 0.05 * (D < 600))
        # a rim of sun on the edges nearest the sun
        dxs = SUN_UV[0] - (np.arange(W, dtype=F) + 0.5)[None, :]
        dys = SUN_UV[1] - yy
        dd = np.sqrt(dxs * dxs + dys * dys) + 1e-3
        toR = cv2.warpAffine(m, np.float32([[1, 0, -1.3], [0, 1, 0]]), (W, B1 - B0))     # m at p + (1.3, 0)
        toL = cv2.warpAffine(m, np.float32([[1, 0, 1.3], [0, 1, 0]]), (W, B1 - B0))
        toU = cv2.warpAffine(m, np.float32([[1, 0, 0], [0, 1, 1.0]]), (W, B1 - B0))
        side = np.where(dxs > 0, toR, toL)
        edge = np.clip(m - np.minimum(side, toU * 0.5 + side * 0.5), 0, 1)
        rim = edge * np.exp(-dd / 160.0) * (1 - a3[..., 0]) * 2.2
        col = col + rim[..., None] * SUN_C * 0.25
        img[B0:B1] = img[B0:B1] * (1 - m[..., None]) + col * m[..., None]
        cov[B0:B1] = np.maximum(cov[B0:B1], m)
    return img, cov


# ------------------------------------------------------------------ a small rasteriser with a depth buffer
class GyRaster:
    def __init__(self, box, s):
        self.x0, self.y0, self.x1, self.y1 = box
        self.s = s
        self.w, self.h = (self.x1 - self.x0) * s, (self.y1 - self.y0) * s
        self.iz = np.zeros((self.h, self.w), F)
        self.id = np.zeros((self.h, self.w), np.int32)
        self.attr = [None]

    def face(self, Pc, attr):
        """A planar convex polygon given in camera space (N, 3)."""
        if (Pc[:, 2] < 0.05).any():
            return
        n = np.cross(Pc[1] - Pc[0], Pc[2] - Pc[0])
        if np.linalg.norm(n) < 1e-12:
            return
        dd = float(n @ Pc[0])
        if abs(dd) < 1e-9:
            return
        uv = gy_uv(Pc)
        s = self.s
        cu = (uv[:, 0] - self.x0) * s
        cv = (uv[:, 1] - self.y0) * s
        bx0, bx1 = max(0, int(np.floor(cu.min()))), min(self.w, int(np.ceil(cu.max())) + 1)
        by0, by1 = max(0, int(np.floor(cv.min()))), min(self.h, int(np.ceil(cv.max())) + 1)
        if bx1 <= bx0 or by1 <= by0:
            return
        m = np.zeros((by1 - by0, bx1 - bx0), np.uint8)
        pts = np.round(np.stack([cu - bx0 - 0.5, cv - by0 - 0.5], -1) * 16).astype(np.int32)
        cv2.fillPoly(m, [pts], 1, lineType=cv2.LINE_8, shift=4)
        if not m.any():
            return
        jj = (np.arange(by0, by1, dtype=np.float64) + 0.5)[:, None] / s + self.y0
        ii = (np.arange(bx0, bx1, dtype=np.float64) + 0.5)[None, :] / s + self.x0
        iz = ((n[0] * (ii - CX) / FOC - n[1] * (jj - CY) / FOC + n[2]) / dd).astype(F)
        sub = self.iz[by0:by1, bx0:bx1]
        upd = (m > 0) & (iz > sub)
        self.attr.append(attr)
        k = len(self.attr) - 1
        sub[upd] = iz[upd]
        self.id[by0:by1, bx0:bx1][upd] = k

    def slab(self, A, B, N, w, t, attrs, thin=0.0):
        """An oriented box (world coordinates) from A to B, width w across, thickness t along N. attrs(normal_world)
        gives the face attribute; only faces that look toward the camera are drawn."""
        A, B, N = np.asarray(A, np.float64), np.asarray(B, np.float64), gy_unit(N)
        L = B - A
        Wd = gy_unit(np.cross(N, L))
        N = gy_unit(np.cross(L, Wd))
        c = []
        for e in (A, B):
            for i in (-1, 1):
                for j in (-1, 1):
                    c.append(e + Wd * w / 2 * i + N * t / 2 * j)
        c = np.array(c)
        cc = gy_cam(c)
        quads = [((0, 1, 3, 2), -gy_unit(L)), ((4, 6, 7, 5), gy_unit(L)), ((0, 4, 5, 1), -Wd), ((2, 3, 7, 6), Wd),
                 ((0, 2, 6, 4), -N), ((1, 5, 7, 3), N)]
        for qi, (q, nw) in enumerate(quads):
            P = cc[list(q)]
            nc = gy_cam(nw[None, :] + np.array([0, HC, 0]))[0] - gy_cam(np.array([[0, HC, 0]]))[0]
            if float(nc @ P.mean(0)) >= 0:
                continue
            self.face(P, attrs(nw, nc, qi in (2, 3)))


# ------------------------------------------------------------------ the loft
LOFT_O = np.array([-2.50, 0.0, 4.90])       # its front-left foot, m
LOFT_PSI = np.radians(-5.0)                 # turned a little so its right face looks toward the sun
LOFT_A = np.array([np.cos(LOFT_PSI), 0, -np.sin(LOFT_PSI)])     # its right
LOFT_B = np.array([np.sin(LOFT_PSI), 0, np.cos(LOFT_PSI)])      # its back
LOFT_W, LOFT_D = 1.34, 1.20
Y_LEG, Y_CAGE, Y_BOX, Y_TOP = 0.80, 2.90, 3.70, 3.75


def gy_lp(a, y, b):
    """A point of the loft by its own coordinates: a across from the left, y up, b back from the front."""
    return LOFT_O + LOFT_A * a + np.array([0, y, 0]) + LOFT_B * b


def gy_loft(seed):
    """The loft, its pole and cloth, the parapet with its jar and dish: colour and coverage over the card, and the
    places for perched birds (world points)."""
    r = rng(seed)
    box = (0, 760, 900, H)
    R = GyRaster(box, SS)
    UP = np.array([0.0, 1.0, 0.0])
    TURQ = gy_lin('#6AA39C')
    TURQ2 = gy_lin('#82B3AA')
    WASH = gy_lin('#E2D9C6')
    WOOD = gy_lin('#8A7864')
    WOOD2 = gy_lin('#6E5E4E')
    OCHRE = gy_lin('#A8644E')

    def mat(alb, wear=0.0, occl=1.0, thin=0.0, kind=0, narrowk=1.0, sun=1.0):
        jit = float(r.uniform(0.86, 1.12))
        seedf = float(r.uniform(0, 1000))

        def f(nw, nc, narrow_face=False):
            n = gy_unit(nc)
            narrow = (narrowk if narrow_face else 1.0) * sun
            e = gy_light(n, thin=thin, occl=occl, narrow=narrow)
            ew = gy_light(n, occl=occl, narrow=narrow)
            return dict(paint=(alb * jit * e).astype(F), wood=(WOOD * jit * ew).astype(F), wear=wear, seed=seedf, kind=kind)
        return f

    # ---- the parapet: a low plastered wall along the roof's edge, with a coping
    PZ, PT, PH = 6.55, 0.30, 0.86
    wall = gy_lin('#C9B497')
    YW = 0.44
    R.slab([-9, 0, PZ + PT / 2], [9, 0, PZ + PT / 2], [0, 0, -1], YW * 2, PT, mat(wall * 0.92, wear=0.0, kind=2))
    R.slab([-9, YW, PZ + PT / 2], [9, YW, PZ + PT / 2], [0, 1, 0], PT + 0.03, 0.05, mat(gy_lin('#CDB89A'), kind=2))
    X = -6.0
    while X < 6.0:
        wp = float(r.uniform(0.19, 0.25))
        R.slab([X, YW, PZ + PT / 2], [X, PH - 0.06, PZ + PT / 2], [0, 0, -1], wp, PT * 0.85,
               mat(gy_lin('#C4A888') * float(r.uniform(0.88, 1.06)), kind=2))
        X += float(r.uniform(0.33, 0.39))
    R.slab([-9, PH - 0.035, PZ + PT / 2], [9, PH - 0.035, PZ + PT / 2], [0, 1, 0], PT + 0.07, 0.07, mat(gy_lin('#D8C6A8'), kind=2))
    # the roof in front of it, in the parapet's shadow
    fl = np.array([[-9, 0, 2.0], [9, 0, 2.0], [9, 0, PZ], [-9, 0, PZ]])
    nwf = np.array([0.0, 1.0, 0.0])
    ncf = gy_cam(nwf[None, :] + np.array([0, HC, 0]))[0] - gy_cam(np.array([[0, HC, 0]]))[0]
    R.face(gy_cam(fl), mat(gy_lin('#8E7C66'), kind=6, sun=0.0, occl=0.62)(nwf, ncf))
    # the jar: a revolved profile of small facets
    def revolve(cx, cz, y0, prof, alb, nseg=16):
        for i in range(len(prof) - 1):
            (y1, r1), (y2, r2) = prof[i], prof[i + 1]
            for j in range(nseg):
                a1, a2 = 2 * np.pi * j / nseg, 2 * np.pi * (j + 1) / nseg
                P = np.array([[cx + r1 * np.cos(a1), y0 + y1, cz + r1 * np.sin(a1)], [cx + r1 * np.cos(a2), y0 + y1, cz + r1 * np.sin(a2)],
                              [cx + r2 * np.cos(a2), y0 + y2, cz + r2 * np.sin(a2)], [cx + r2 * np.cos(a1), y0 + y2, cz + r2 * np.sin(a1)]])
                am = (a1 + a2) / 2
                nw = gy_unit([np.cos(am) * (y2 - y1), -(r2 - r1), np.sin(am) * (y2 - y1)])
                nc = gy_cam(nw[None, :] + np.array([0, HC, 0]))[0] - gy_cam(np.array([[0, HC, 0]]))[0]
                Pc = gy_cam(P)
                if float(nc @ Pc.mean(0)) >= 0:
                    continue
                R.face(Pc, mat(alb, kind=3)(nw, nc))
    jar = [(0.0, 0.07), (0.03, 0.11), (0.09, 0.135), (0.15, 0.13), (0.21, 0.105), (0.25, 0.07), (0.28, 0.045), (0.31, 0.042),
           (0.33, 0.055), (0.34, 0.05)]
    revolve(2.05, PZ + 0.15, PH + 0.07, jar, gy_lin('#A65A3A'))
    dish = [(0.0, 0.10), (0.03, 0.15), (0.06, 0.17), (0.065, 0.165)]
    revolve(0.95, PZ + 0.14, PH + 0.07, dish, gy_lin('#9A5536'))
    # the water in the dish mirrors the bright sky
    wat = np.array([[0.95 + 0.155 * np.cos(a), PH + 0.07 + 0.055, PZ + 0.14 + 0.155 * np.sin(a)] for a in np.linspace(0, 2 * np.pi, 24, endpoint=False)])
    R.face(gy_cam(wat), dict(paint=np.array([2.2, 1.55, 1.0], F), wood=np.array([2.2, 1.55, 1.0], F), wear=0.0, seed=0.0, kind=4))

    # ---- the legs with their cross braces
    corners = [(0, 0), (LOFT_W, 0), (LOFT_W, LOFT_D), (0, LOFT_D)]
    for (a, b) in corners:
        R.slab(gy_lp(a, 0, b), gy_lp(a, Y_LEG + 0.02, b), LOFT_B, 0.075, 0.075, mat(WASH, wear=0.35, narrowk=0.8))
    for (a0, b0), (a1, b1) in ((corners[0], corners[1]), (corners[1], corners[2]), (corners[3], corners[0]), (corners[2], corners[3])):
        nrm = np.cross(gy_lp(a1, 0, b1) - gy_lp(a0, 0, b0), UP)
        R.slab(gy_lp(a0, 0.1, b0), gy_lp(a1, Y_LEG - 0.05, b1), nrm, 0.055, 0.03, mat(WOOD2 * 1.2, wear=0.0, occl=0.9))
        R.slab(gy_lp(a1, 0.1, b1), gy_lp(a0, Y_LEG - 0.05, b0), nrm, 0.055, 0.03, mat(WOOD2 * 1.2, wear=0.0, occl=0.9))
        R.slab(gy_lp(a0, 0.42, b0), gy_lp(a1, 0.42, b1), nrm, 0.06, 0.03, mat(WOOD2 * 1.2, occl=0.9))
    # ---- the cage: a floor, corner posts, rails, slats on all four sides (the far ones seen through the gaps)
    R.slab(gy_lp(-0.04, Y_LEG + 0.03, LOFT_D / 2), gy_lp(LOFT_W + 0.04, Y_LEG + 0.03, LOFT_D / 2), UP, LOFT_D + 0.08, 0.06,
           mat(WOOD, occl=0.9))
    for (a, b) in corners:
        R.slab(gy_lp(a, Y_LEG, b), gy_lp(a, Y_CAGE + 0.03, b), LOFT_B, 0.07, 0.07, mat(WASH, wear=0.3, narrowk=0.8))
    sides = [((0, 0), (LOFT_W, 0), 1.0), ((LOFT_W, 0), (LOFT_W, LOFT_D), 1.0), ((LOFT_W, LOFT_D), (0, LOFT_D), 0.55),
             ((0, LOFT_D), (0, 0), 0.55)]
    doors = {0: (0.62, 0.92, Y_LEG + 0.55, Y_LEG + 0.95), 1: (0.38, 0.68, Y_LEG + 0.95, Y_LEG + 1.32)}
    boards = []
    for si, ((a0, b0), (a1, b1), occl) in enumerate(sides):
        p0, p1 = gy_lp(a0, 0, b0), gy_lp(a1, 0, b1)
        L = float(np.linalg.norm(p1 - p0))
        dirv = (p1 - p0) / L
        nrm = gy_unit(np.cross(UP, dirv))         # outward
        out = nrm * 0.02
        n_sl = int(L / 0.085)
        for k in range(1, n_sl):
            t = k / n_sl * L
            base = p0 + dirv * t
            y0, y1 = Y_LEG + 0.06, Y_CAGE - 0.02
            dr = doors.get(si)
            wd = 0.028 + r.uniform(-0.003, 0.004)
            col = TURQ if r.random() < 0.8 else TURQ2
            if dr and dr[0] < t < dr[1]:
                R.slab(base + UP * y0, base + UP * dr[2], nrm, wd, 0.015, mat(col, wear=0.45, occl=occl, narrowk=0.45))
                R.slab(base + UP * dr[3], base + UP * y1, nrm, wd, 0.015, mat(col, wear=0.45, occl=occl, narrowk=0.45))
            else:
                R.slab(base + UP * y0, base + UP * y1, nrm, wd, 0.015, mat(col, wear=0.45, occl=occl, narrowk=0.45))
        for yy, cc in ((Y_LEG + 0.07, WASH), ((Y_LEG + Y_CAGE) / 2 - 0.05, WASH), (Y_CAGE - 0.05, OCHRE)):
            R.slab(p0 + UP * yy + out, p1 + UP * yy + out, nrm, 0.07, 0.022, mat(cc, wear=0.4, occl=occl))
        if si in doors:
            dr = doors[si]
            # the opening's frame and its landing board
            for t in (dr[0], dr[1]):
                R.slab(p0 + dirv * t + UP * dr[2] + out, p0 + dirv * t + UP * dr[3] + out, nrm, 0.035, 0.022, mat(WASH, wear=0.3, occl=occl))
            R.slab(p0 + dirv * (dr[0] - 0.04) + UP * dr[3] + out, p0 + dirv * (dr[1] + 0.04) + UP * dr[3] + out, nrm, 0.04, 0.022,
                   mat(WASH, wear=0.3, occl=occl))
            mid = p0 + dirv * ((dr[0] + dr[1]) / 2) + UP * dr[2]
            R.slab(mid - dirv * 0.26 + nrm * 0.19, mid + dirv * 0.26 + nrm * 0.19, UP, 0.38, 0.025, mat(WOOD * 1.05, occl=occl))
            boards.append((mid + nrm * 0.22 + UP * 0.012, dirv, nrm))
    # ---- the upper box: slightly smaller, closer slats, and the platform with its rail on top
    ins = 0.12
    ucor = [(ins, ins), (LOFT_W - ins, ins), (LOFT_W - ins, LOFT_D - ins), (ins, LOFT_D - ins)]
    R.slab(gy_lp(-0.02, Y_CAGE + 0.02, LOFT_D / 2), gy_lp(LOFT_W + 0.02, Y_CAGE + 0.02, LOFT_D / 2), UP, LOFT_D + 0.04, 0.05,
           mat(WOOD, occl=0.95))
    for (a, b) in ucor:
        R.slab(gy_lp(a, Y_CAGE, b), gy_lp(a, Y_BOX + 0.02, b), LOFT_B, 0.06, 0.06, mat(WASH, wear=0.3, narrowk=0.8))
    for si in range(4):
        (a0, b0), (a1, b1) = ucor[si], ucor[(si + 1) % 4]
        p0, p1 = gy_lp(a0, 0, b0), gy_lp(a1, 0, b1)
        L = float(np.linalg.norm(p1 - p0))
        dirv = (p1 - p0) / L
        nrm = gy_unit(np.cross(UP, dirv))
        occl = 1.0 if si < 2 else 0.55
        n_sl = int(L / 0.07)
        for k in range(1, n_sl):
            base = p0 + dirv * (k / n_sl * L)
            if si == 0 and 0.35 < k / n_sl < 0.6:
                R.slab(base + UP * (Y_CAGE + 0.05), base + UP * (Y_CAGE + 0.16), nrm, 0.024, 0.014, mat(TURQ2, wear=0.4, occl=occl, narrowk=0.45))
                R.slab(base + UP * (Y_CAGE + 0.46), base + UP * Y_BOX, nrm, 0.024, 0.014, mat(TURQ2, wear=0.4, occl=occl, narrowk=0.45))
                continue
            R.slab(base + UP * (Y_CAGE + 0.05), base + UP * Y_BOX, nrm, 0.024, 0.014, mat(TURQ2, wear=0.4, occl=occl, narrowk=0.45))
        R.slab(p0 + UP * (Y_BOX - 0.03) + nrm * 0.015, p1 + UP * (Y_BOX - 0.03) + nrm * 0.015, nrm, 0.06, 0.02, mat(OCHRE, wear=0.4, occl=occl))
        if si == 0:
            mid = p0 + dirv * (L * 0.475) + UP * (Y_CAGE + 0.16)
            R.slab(mid - dirv * 0.2 + nrm * 0.15, mid + dirv * 0.2 + nrm * 0.15, UP, 0.30, 0.022, mat(WOOD * 1.05))
            boards.append((mid + nrm * 0.17 + UP * 0.011, dirv, nrm))
    # the platform: boards with an overhang, and a low rail with posts
    ov = 0.10
    nb = 7
    for k in range(nb):
        b0_ = -ov + (LOFT_D + 2 * ov) * k / nb
        b1_ = -ov + (LOFT_D + 2 * ov) * (k + 0.94) / nb
        R.slab(gy_lp(-ov, Y_TOP, (b0_ + b1_) / 2), gy_lp(LOFT_W + ov, Y_TOP, (b0_ + b1_) / 2), UP, b1_ - b0_, 0.045,
               mat(WOOD * r.uniform(0.9, 1.15)))
    for (a0, b0, a1, b1) in ((-ov, -ov, LOFT_W + ov, -ov), (LOFT_W + ov, -ov, LOFT_W + ov, LOFT_D + ov)):
        p0, p1 = gy_lp(a0, 0, b0), gy_lp(a1, 0, b1)
        L = float(np.linalg.norm(p1 - p0))
        nt = int(L / 0.11)
        for k in range(nt):
            q0 = p0 + (p1 - p0) * (k / nt)
            q1 = p0 + (p1 - p0) * ((k + 1) / nt)
            qm = (q0 + q1) / 2
            tri = np.array([q0 + UP * (Y_TOP - 0.02), q1 + UP * (Y_TOP - 0.02), qm + UP * (Y_TOP - 0.13)])
            Pc = gy_cam(tri)
            nc = gy_unit(np.cross(Pc[1] - Pc[0], Pc[2] - Pc[0]))
            if float(nc @ Pc.mean(0)) > 0:
                nc = -nc
            R.face(Pc, mat(WASH if k % 2 == 0 else TURQ2, wear=0.0)(np.array([0, 0, -1.0]), nc))
    for (a, y, b, dv) in ((LOFT_W, Y_LEG + 0.95, 0.35, LOFT_A), (0.2, Y_CAGE + 0.35, 0.0, -LOFT_B)):
        q = gy_lp(a, y, b)
        R.slab(q, q + dv * 0.32, UP, 0.022, 0.022, mat(WOOD * 1.1))
    rail_y = Y_TOP + 0.30
    rc = [(-ov + 0.03, -ov + 0.03), (LOFT_W + ov - 0.03, -ov + 0.03), (LOFT_W + ov - 0.03, LOFT_D + ov - 0.03), (-ov + 0.03, LOFT_D + ov - 0.03)]
    for si in range(4):
        (a0, b0), (a1, b1) = rc[si], rc[(si + 1) % 4]
        p0, p1 = gy_lp(a0, 0, b0), gy_lp(a1, 0, b1)
        nrm = gy_unit(np.cross(UP, p1 - p0))
        for t in np.linspace(0, 1, 5):
            q = p0 + (p1 - p0) * t
            R.slab(q + UP * Y_TOP, q + UP * rail_y, nrm, 0.03, 0.03, mat(WASH, wear=0.3))
        R.slab(p0 + UP * rail_y, p1 + UP * rail_y, UP, 0.035, 0.03, mat(WASH, wear=0.25))
    # ---- the bamboo pole tied to the front-left post, and the cloth at its tip
    pa = gy_lp(-0.05, 0.9, -0.05)
    pb = gy_lp(0.06, 5.02, 0.14)
    pdir = gy_unit(pb - pa)
    bam = gy_lin('#C9A86A')
    seg = 14
    for k in range(seg):
        qa = pa + (pb - pa) * k / seg
        qb = pa + (pb - pa) * (k + 0.97) / seg
        wd = 0.042 * (1 - 0.35 * k / seg)
        R.slab(qa, qb, LOFT_B, wd, wd, mat(bam, narrowk=0.9))
        R.slab(qb - pdir * 0.01, qb + pdir * 0.02, LOFT_B, wd * 1.25, wd * 1.25, mat(bam * 0.7))
    for yy in (Y_LEG + 0.35, Y_CAGE - 0.3, Y_TOP + 0.12):
        t = (yy - pa[1]) / (pb[1] - pa[1])
        q = pa + (pb - pa) * t
        R.slab(q - UP * 0.03, q + UP * 0.03, LOFT_B, 0.07, 0.07, mat(gy_lin('#5A4A3A')))
    # the cloth: a fluttering sheet hanging off the tip, a mesh of small quads; the sun shines through it
    red = gy_lin('#8E1C26')
    nu_, nv_ = 16, 8
    cl_w, cl_h = 0.62, 0.40
    side = gy_unit(np.array([1.0, 0.05, 0.35]))
    grid_p = np.zeros((nv_ + 1, nu_ + 1, 3))
    for i in range(nv_ + 1):
        for j in range(nu_ + 1):
            s_ = j / nu_
            t_ = i / nv_
            base = pb - pdir * (t_ * cl_h) + side * (s_ * cl_w)
            wave = 0.10 * s_ ** 1.2 * np.sin(s_ * 7.5 - 1.2 + t_ * 1.4) + 0.03 * np.sin(s_ * 17 + t_ * 5)
            sag = -0.10 * s_ ** 2 * t_ - 0.08 * s_ ** 1.5
            base = base + np.array([0, 1, 0]) * sag + gy_unit(np.cross(side, pdir)) * wave
            grid_p[i, j] = base
    for i in range(nv_):
        for j in range(nu_):
            P = np.array([grid_p[i, j], grid_p[i, j + 1], grid_p[i + 1, j + 1], grid_p[i + 1, j]])
            Pc = gy_cam(P)
            nc = gy_unit(np.cross(Pc[1] - Pc[0], Pc[3] - Pc[0]))
            if float(nc @ Pc.mean(0)) > 0:
                nc = -nc
            ns = float(nc @ SUN)
            e = gy_light(nc) * red + np.array([0.92, 0.20, 0.08], F) * SUN_C * float(np.clip(0.25 - 0.75 * ns, 0, 1)) * 0.05 + red * SUN_C * max(ns, 0.0)
            for tri in ((0, 1, 2), (0, 2, 3)):
                R.face(Pc[list(tri)], dict(paint=e.astype(F), wood=e.astype(F), wear=0.0, seed=0.0, kind=5))
    # ---- shade it: per-pixel paint wear and texture, then down to card pixels
    ids = R.id
    hh, ww = ids.shape
    kinds = np.array([0] + [a['kind'] for a in R.attr[1:]], np.int32)
    paint = np.array([[0, 0, 0]] + [a['paint'] for a in R.attr[1:]], F)
    woodc = np.array([[0, 0, 0]] + [a['wood'] for a in R.attr[1:]], F)
    wear = np.array([0] + [a['wear'] for a in R.attr[1:]], F)
    fs = np.array([0] + [a['seed'] for a in R.attr[1:]], F)
    nz = cv2.resize(fbm(hh // SS, ww // SS, 60, 4, seed + 1), (ww, hh), interpolation=cv2.INTER_LINEAR)
    streak = cv2.resize(fbm(max(8, hh // (SS * 24)), ww // SS, 160, 2, seed + 2), (ww, hh), interpolation=cv2.INTER_LINEAR)
    fine = cv2.resize(fbm(hh // SS, ww // SS, 300, 2, seed + 3), (ww, hh), interpolation=cv2.INTER_LINEAR)
    thr = np.mod(fs[ids] * 0.173, 1.0) * 0.25
    wv = gy_ss(0.60 - wear[ids] * 0.35 + thr, 0.66 - wear[ids] * 0.35 + thr, nz * 0.35 + streak * 0.65) * (wear[ids] > 0)
    col = paint[ids] * (1 - wv[..., None]) + woodc[ids] * wv[..., None]
    tex = 0.88 + 0.16 * streak + 0.10 * (fine - 0.5)
    # the plaster of the parapet: patches and cracks
    pl = (kinds[ids] == 2)
    plaster = 0.86 + 0.22 * nz + 0.08 * (fine - 0.5) - 0.18 * gy_ss(0.70, 0.76, fbm(hh // SS, ww // SS, 20, 3, seed + 4).repeat(SS, 0).repeat(SS, 1)[:hh, :ww])
    tex = np.where(pl, plaster, tex)
    flo = (kinds[ids] == 6)
    grainm = gy_ss(0.80, 0.86, fbm(hh // SS, ww // SS, 420, 1, seed + 5).repeat(SS, 0).repeat(SS, 1)[:hh, :ww])
    tex = np.where(flo, (0.78 + 0.3 * nz) * (1 + 0.9 * grainm), tex)
    col = col * tex[..., None]
    a = (ids > 0).astype(F)
    col = cv2.resize(col * a[..., None], (ww // SS, hh // SS), interpolation=cv2.INTER_AREA)
    a = cv2.resize(a, (ww // SS, hh // SS), interpolation=cv2.INTER_AREA)
    fullc = np.zeros((H, W, 3), F)
    fulla = np.zeros((H, W), F)
    rows = (np.arange(box[1], box[3], dtype=F) + 0.5)[:, None, None]
    col = col * (0.72 + 0.28 * gy_ss(1590.0, 1060.0, rows))
    fullc[box[1]:box[3], box[0]:box[2]] = col
    fulla[box[1]:box[3], box[0]:box[2]] = a
    # a soft darkening where the parapet meets the roof and under the loft
    places = dict(boards=boards, rail=(rc, rail_y), parapet=(PZ + 0.15, PH + 0.07), pole_tip=pb)
    return fullc, fulla, places


# ------------------------------------------------------------------ the pigeons
PLUMES = {
    'white': dict(body='EEE7DB', wing='F3EDE3', under='F1EBE1', prim='ECE4D6', sec='EFE8DD', tail='EEE7DB', head='F0E9DD',
                  thin=0.95),
    'grey': dict(body='767C88', wing='A3A9B2', under='CDD0D6', prim='3E4046', sec='8A9099', tail='7E848E', head='656B76',
                 neck=('4F8574', '7C5A8A'), bars='2A2C31', band='2E3035', thin=0.55),
    'check': dict(body='60646E', wing='747882', under='B9BDC5', prim='36383E', sec='5A5E68', tail='62666F', head='51555F',
                  neck=('4A7A69', '6F5382'), bars='2A2C31', band='2A2C31', speck=0.5, thin=0.45),
    'pied': dict(body='EDE5D9', wing='F0E9DF', under='EFE9DF', prim='EBE3D5', sec='EDE6DB', tail='EDE5D9', head='3C3C42',
                 pied=('3C3C44', 0.22), thin=0.85),
    'dark': dict(body='2C2C32', wing='36363C', under='4C4C54', prim='242428', sec='2E2E34', tail='2C2C32', head='28282E',
                 neck=('3F6B5F', '604672'), thin=0.22),
    'red': dict(body='9C5C42', wing='C29272', under='DAC2AE', prim='DACABA', sec='B88A6C', tail='BA9682', head='8C503A',
                neck=('8C6C42', '7C4C5C'), thin=0.7),
}
PLUME_P = (('white', 0.30), ('grey', 0.27), ('check', 0.13), ('pied', 0.15), ('dark', 0.08), ('red', 0.07))
LEG = '#B4584E'
BEAK = '#3A3436'

# body and head: spheres (x forward, z up, radius), in flight and standing
BODY_F = ((-0.098, 0.0, 0.022), (-0.074, 0.0, 0.034), (-0.046, 0.0, 0.044), (-0.016, 0.0, 0.050), (0.014, -0.002, 0.051),
          (0.040, 0.000, 0.046), (0.062, 0.004, 0.037), (0.082, 0.008, 0.028), (0.098, 0.010, 0.023))
HEAD_F = (0.122, 0.013, 0.025)
BODY_P = ((-0.100, -0.020, 0.022), (-0.076, -0.013, 0.034), (-0.047, -0.006, 0.044), (-0.016, 0.0, 0.050), (0.012, 0.006, 0.051),
          (0.036, 0.016, 0.046), (0.052, 0.032, 0.036), (0.060, 0.050, 0.028), (0.064, 0.066, 0.024))
HEAD_P = (0.074, 0.086, 0.025)
BW_ = 0.100       # shoulder to wrist
HAND = 0.055      # wrist to the last primary's root


def gy_feather(root, tip, w, n=7):
    """A feather outline in its plane: a long blade from root to tip, rounded at the end."""
    root, tip = np.asarray(root, np.float64), np.asarray(tip, np.float64)
    d = tip - root
    L = float(np.linalg.norm(d)) + 1e-9
    u = d / L
    nrm = np.array([-u[1], u[0]])
    ts = np.linspace(0, 1, n)
    wd = w * (0.62 + 0.38 * np.sin(np.pi * np.minimum(1.0, ts * 0.9 + 0.1)) ** 0.5) * (1 - 0.75 * np.clip((ts - 0.72) / 0.28, 0, 1) ** 2)
    a = root + d * ts[:, None] + nrm * wd[:, None] / 2
    b = root + d * ts[::-1, None] - nrm * wd[::-1, None] / 2
    return np.concatenate([a, b], 0)


def gy_wing_parts(spread):
    """The left wing's parts in its plane (a forward, b out from the shoulder): list of (kind, pts (N,2), on_hand)."""
    parts = []
    for i in range(10):
        t = i / 9.0
        root = np.array([-0.004 * t, BW_ + HAND * t])
        ang = np.radians(14 + 74 * t + spread * (t - 0.5) * 12)
        Lp = 0.092 + 0.068 * np.sin(np.pi * 0.5 * min(1.0, t / 0.88)) - (0.008 if i == 9 else 0)
        tip = root + Lp * np.array([-np.cos(ang), np.sin(ang)])
        parts.append(('prim', gy_feather(root, tip, 0.024 - 0.007 * t), True))
    for i in range(11):
        t = (i + 0.5) / 11
        b = 0.006 + t * (BW_ - 0.004)
        parts.append(('sec', gy_feather((0.006, b), (-0.100 + 0.018 * t, b + 0.006), BW_ / 11 * 1.55, 5), False))
    tt = np.linspace(0, 1, 9)
    lead = [(0.026 + 0.016 * np.sin(np.pi * 0.5 * q) - 0.004 * q * q, BW_ * q) for q in tt]
    back = [(-0.010, BW_ + 0.004), (-0.040, BW_ * 0.92), (-0.050, BW_ * 0.6), (-0.054, BW_ * 0.25), (-0.050, 0.0)]
    arm = np.array(lead + back)
    parts.append(('cov', arm, False))
    hand = np.array([(0.036, BW_ - 0.004), (0.016, BW_ + HAND * 0.6), (0.002, BW_ + HAND + 0.016), (-0.020, BW_ + HAND * 0.8),
                     (-0.026, BW_ + 0.01), (-0.012, BW_ - 0.004)])
    parts.append(('hcov', hand, True))
    parts.append(('bar', np.array([(-0.040, 0.004), (-0.046, BW_ * 0.95), (-0.056, BW_ * 0.95), (-0.050, 0.004)]), False))
    parts.append(('bar', np.array([(-0.062, 0.004), (-0.066, BW_ * 0.92), (-0.075, BW_ * 0.92), (-0.071, 0.004)]), False))
    return parts


WING_PARTS = {}


def gy_pose(phase, mode):
    """Shoulder and hand elevation, hand sweep, arm reach, finger spread, tail spread and tail slope."""
    if mode == 'glide':
        return 0.30, 0.42, 0.10, 1.0, 0.3, 0.45, 0.08
    if mode == 'land':
        c = np.cos(2 * np.pi * phase)
        return 1.05 + 0.2 * c, 1.30 + 0.25 * c, -0.20, 0.95, 1.0, 2.1, 0.75
    c = np.cos(2 * np.pi * phase)
    s = np.sin(2 * np.pi * phase)
    fold = max(0.0, -s) ** 1.2
    b1 = 0.32 + 0.92 * c
    b2 = b1 + 0.34 * s - 0.10 * fold
    return b1, b2, 0.95 * fold, 1.0 - 0.22 * fold, 0.2 + 0.8 * fold, 0.55, 0.10


def gy_bird_polys(phase, mode):
    """The bird's flat parts in its own frame (x forward, y left, z up), metres: (group, kind, pts (N,3), upper normal)."""
    b1, b2, sweep, reach, spread, tsp, tsl = gy_pose(phase, mode)
    key = round(spread, 3)
    if key not in WING_PARTS:
        WING_PARTS[key] = gy_wing_parts(spread)
    parts = WING_PARTS[key]
    out = []
    YS, ZS = 0.026, 0.012
    cs, ss_ = np.cos(sweep), np.sin(sweep)
    for side in (1, -1):
        grp = 'wl' if side > 0 else 'wr'
        cb1, sb1, cb2, sb2 = np.cos(b1), np.sin(b1), np.cos(b2), np.sin(b2)
        yw = YS + BW_ * reach * cb1
        zw = ZS + BW_ * reach * sb1
        n_arm = np.array([0.0, -side * sb1, cb1])
        n_hand = np.array([0.0, -side * sb2, cb2])
        for kind, pts, on_hand in parts:
            a, b = pts[:, 0], pts[:, 1]
            hand = on_hand | (b > BW_)
            b2_ = b - BW_
            a3 = a * cs - b2_ * ss_
            b3 = a * ss_ + b2_ * cs
            P = np.where(hand[:, None], np.stack([a3, side * (yw + b3 * cb2), zw + b3 * sb2], -1),
                         np.stack([a, side * (YS + b * reach * cb1), ZS + b * reach * sb1], -1))
            out.append((grp, kind, P, n_hand if on_hand else n_arm))
    n = 12
    for i in range(n):
        t = (i + 0.5) / n - 0.5
        ang = t * tsp
        L = 0.118 - 0.024 * abs(t)
        root = np.array([-0.092, 0.0])
        pts = gy_feather(root, root + L * np.array([-np.cos(ang), np.sin(ang)]), 0.030, 5)
        P = np.stack([pts[:, 0], pts[:, 1], (pts[:, 0] + 0.092) * tsl], -1)
        out.append(('tail', 'tail' if abs(t) < 0.42 else 'tailo', P, gy_unit([tsl, 0, 1])))
    hx, _, hz = HEAD_F
    out.append(('body', 'beak', np.array([(hx + 0.014, 0.005, hz), (hx + 0.034, 0.0, hz - 0.004), (hx + 0.014, -0.005, hz)]), np.array([0, 0, 1.0])))
    if mode == 'land':
        for side in (1, -1):
            out.append(('body', 'leg', np.array([(0.0, side * 0.014, -0.03), (0.012, side * 0.014, -0.03), (0.05, side * 0.016, -0.085),
                                                 (0.04, side * 0.016, -0.088)]), np.array([0, side, 0.0])))
    return out


def gy_perched_polys():
    """A pigeon standing: folded wings along its sides, a closed tail, legs and a beak."""
    out = []
    for side in (1, -1):
        g = 'wl' if side > 0 else 'wr'
        nw = gy_unit([0, side, 0.35])
        out.append((g, 'cov', np.array([(0.050, side * 0.038, 0.026), (0.0, side * 0.045, 0.026), (-0.09, side * 0.034, 0.004),
                                        (-0.178, side * 0.012, -0.03), (-0.162, side * 0.018, -0.042), (-0.06, side * 0.043, -0.03),
                                        (0.03, side * 0.044, -0.012)]), nw))
        out.append((g, 'prim', np.array([(-0.07, side * 0.036, -0.004), (-0.178, side * 0.013, -0.03), (-0.164, side * 0.018, -0.042),
                                         (-0.07, side * 0.04, -0.028)]), nw))
        out.append((g, 'bar', np.array([(-0.016, side * 0.0455, 0.02), (-0.03, side * 0.045, -0.024), (-0.04, side * 0.044, -0.024),
                                        (-0.026, side * 0.0455, 0.02)]), nw))
        out.append((g, 'bar', np.array([(-0.042, side * 0.043, 0.016), (-0.056, side * 0.042, -0.026), (-0.066, side * 0.041, -0.026),
                                        (-0.052, side * 0.042, 0.016)]), nw))
        out.append(('legs', 'leg', np.array([(0.004, side * 0.013, -0.036), (0.016, side * 0.013, -0.036), (0.018, side * 0.013, -0.080),
                                             (0.006, side * 0.013, -0.080)]), np.array([0, side, 0.0])))
        out.append(('legs', 'leg', np.array([(-0.006, side * 0.013, -0.078), (0.042, side * 0.017, -0.081), (0.042, side * 0.017, -0.085),
                                             (-0.012, side * 0.013, -0.085)]), np.array([0, 0, 1.0])))
    out.append(('tail', 'tail', np.array([(-0.09, 0.017, -0.012), (-0.21, 0.015, -0.046), (-0.214, -0.015, -0.046), (-0.09, -0.017, -0.012)]),
                np.array([0, 0, 1.0])))
    hx, _, hz = HEAD_P
    out.append(('body', 'beak', np.array([(hx + 0.014, 0.005, hz), (hx + 0.034, 0.0, hz - 0.006), (hx + 0.014, -0.005, hz)]), np.array([0, 0, 1.0])))
    return out


def gy_pick_plume(r):
    u = r.random()
    acc = 0
    for k, p in PLUME_P:
        acc += p
        if u < acc:
            return k
    return 'white'


def gy_bird(r, Pc, fwd, upv, phase, mode, size=1.0, shutter=0.06, subs=3, scale=5, vel=0.0, plume=None):
    """Render one pigeon at camera-space centre Pc, facing fwd with its back toward upv. Returns the sprite's card
    origin, its premultiplied colour and alpha (card pixels), or None."""
    fwd = gy_unit(fwd)
    upv = gy_unit(upv - (upv @ fwd) * fwd)
    left = np.cross(upv, fwd)
    pl = PLUMES[plume or gy_pick_plume(r)]
    cols = {k: gy_lin(v) for k, v in pl.items() if isinstance(v, str)}
    thin = pl['thin']
    fr = rng(int(r.integers(0, 1 << 30)))
    perched = mode == 'perch'
    body, head = (BODY_P, HEAD_P) if perched else (BODY_F, HEAD_F)
    ray = gy_unit(Pc)
    lobe = float(np.exp(-(1 - ray @ SUN) / 0.10))
    lobe_w = float(np.exp(-(1 - ray @ SUN) / 0.35))
    Rm = np.stack([fwd, left, upv], 1) * size
    Rn = np.stack([fwd, left, upv], 1)
    small = float(np.clip(0.68 * FOC / Pc[2] / 30.0, 0.25, 1.0))
    frames = []
    allpts = []
    for sf in range(subs):
        tt = sf / max(1, subs - 1) - 0.5 if subs > 1 else 0.0
        polys = gy_perched_polys() if perched else gy_bird_polys(phase + shutter * tt, mode)
        C = Pc + fwd * vel * tt
        lst = []
        for grp, kind, P, nu in polys:
            Q = C + P @ Rm.T
            uv = gy_uv(Q)
            lst.append((grp, kind, Q, uv, Rn @ nu))
            allpts.append(uv)
        sph = []
        for j, (x, z, rad) in enumerate(body + (head,)):
            Q = C + np.array([x, 0, z]) @ Rm.T
            uv = gy_uv(Q[None, :])[0]
            rr = rad * size * FOC / Q[2]
            sph.append((Q, uv, rr, 'head' if j == len(body) else 'neck' if j >= len(body) - 2 else 'body'))
            allpts.append(np.array([[uv[0] - rr, uv[1] - rr], [uv[0] + rr, uv[1] + rr]]))
        frames.append((lst, sph))
    allpts = np.concatenate(allpts, 0)
    ox, oy = int(np.floor(allpts[:, 0].min())) - 4, int(np.floor(allpts[:, 1].min())) - 4
    ex, ey = int(np.ceil(allpts[:, 0].max())) + 5, int(np.ceil(allpts[:, 1].max())) + 5
    bw, bh = ex - ox, ey - oy
    if bw <= 2 or bh <= 2 or bw > 1000 or bh > 1000 or ex < 0 or ey < 0 or ox > W or oy > H:
        return None
    k = scale
    acc_c = np.zeros((bh * k, bw * k, 3), F)
    acc_a = np.zeros((bh * k, bw * k), F)
    fcache = {}

    def albedo(kind, idx, under):
        key = (kind, idx, under)
        if key in fcache:
            return fcache[key]
        if kind == 'prim':
            c = cols['prim'] if not under else cols['prim'] * 0.85 + cols['under'] * 0.15
        elif kind == 'sec':
            c = cols['sec'] if not under else cols['under'] * 0.75 + cols['sec'] * 0.25
        elif kind in ('cov', 'hcov'):
            c = cols['wing'] if not under else cols['under']
        elif kind == 'bar':
            c = gy_lin(pl['bars']) if pl.get('bars') and not under else None
        elif kind in ('tail', 'tailo'):
            c = cols['tail'] if kind == 'tail' or not under else cols['tail'] * 0.8 + cols['under'] * 0.2
        elif kind == 'leg':
            c = gy_lin(LEG)
        elif kind == 'beak':
            c = gy_lin(BEAK)
        else:
            c = cols['body']
        if c is not None and kind not in ('leg', 'beak', 'bar'):
            c = c * float(fr.uniform(0.92, 1.06))
            if pl.get('pied') and kind in ('prim', 'sec', 'tail', 'tailo') and fr.random() < pl['pied'][1]:
                c = gy_lin(pl['pied'][0]) * float(fr.uniform(0.8, 1.2))
            if pl.get('speck') and kind in ('sec', 'hcov') and not under and fr.random() < pl['speck']:
                c = c * 0.62
        fcache[key] = c
        return c

    for lst, sph in frames:
        im = Image.new('I', (bw * k, bh * k), 0)
        d = ImageDraw.Draw(im)
        lut = [np.zeros(3, F)]
        groups = {}
        for i, it in enumerate(lst):
            groups.setdefault(it[0], []).append(i)
        gz = {g: float(np.mean([lst[i][2][:, 2].mean() for i in ids])) for g, ids in groups.items()}
        gz['sph'] = float(np.mean([q[0][2] for q in sph]))
        order = sorted(gz.keys(), key=lambda g: -gz[g])
        counters = {}
        for g in order:
            if g == 'sph':
                for Q, uv, rr, nm in sph:
                    n = -gy_unit(Q)
                    e = gy_light(n)
                    c = cols['head'] if nm == 'head' else cols['body']
                    if nm == 'neck' and pl.get('neck'):
                        c = gy_lin(pl['neck'][0]) * 0.6 + gy_lin(pl['neck'][1]) * 0.4
                    elif nm == 'neck' and pl.get('pied'):
                        c = cols['head'] * 0.6 + cols['body'] * 0.4
                    lut.append((c * e).astype(F))
                    d.ellipse([(uv[0] - ox - rr) * k, (uv[1] - oy - rr) * k, (uv[0] - ox + rr) * k, (uv[1] - oy + rr) * k], fill=len(lut) - 1)
                continue
            for i in groups[g]:
                grp, kind, Q, uv, nup = lst[i]
                view = gy_unit(Q.mean(0))
                under = float(nup @ view) > 0
                n = -nup if under else nup
                idx = counters.get((g, kind), 0)
                counters[(g, kind)] = idx + 1
                c = albedo(kind, idx, under)
                if c is None:
                    continue
                th = thin * (1.0 if kind in ('prim', 'sec', 'tailo') else 0.6 if kind in ('tail', 'hcov') else 0.3)
                if kind in ('leg', 'beak'):
                    th = 0.0
                e = gy_light(n, thin=th * 0.34 * (0.06 + 0.94 * lobe_w) * small)
                lut.append((c * e).astype(F))
                d.polygon([((x - ox) * k, (y - oy) * k) for x, y in uv], fill=len(lut) - 1)
        ids = np.asarray(im, np.int32)
        lut = np.array(lut, F)
        a = (ids > 0).astype(F)
        acc_c += lut[ids] * a[..., None]
        acc_a += a
    acc_c /= len(frames)
    acc_a /= len(frames)
    # a rim of sunlight along the edges that face the sun
    sv = np.array([SUN_UV[0] - (ox + bw / 2), SUN_UV[1] - (oy + bh / 2)])
    sv = sv / (np.linalg.norm(sv) + 1e-6)
    span = max(bw, bh)
    rw = float(np.clip(0.014 * span, 0.6, 2.4)) * k
    sh = cv2.warpAffine(acc_a, np.float32([[1, 0, -sv[0] * rw], [0, 1, -sv[1] * rw]]), (bw * k, bh * k))
    rim = np.clip(acc_a - sh, 0, 1)
    rim = cv2.GaussianBlur(rim, (0, 0), max(0.5, k * 0.4))
    rk = (0.40 + 1.9 * lobe + 0.5 * lobe_w) * (0.35 + 0.65 * thin) * float(np.clip(span / 34.0, 0.22, 1.0))
    acc_c += rim[..., None] * SUN_C * 0.36 * rk
    col = cv2.resize(acc_c, (bw, bh), interpolation=cv2.INTER_AREA)
    al = cv2.resize(acc_a, (bw, bh), interpolation=cv2.INTER_AREA)
    return ox, oy, col, al


# ------------------------------------------------------------------ the flock
def gy_flock(seed):
    """Places the flock on a loose ring round the words: a list of dicts (camera-space centre, forward, up, phase,
    mode, size)."""
    r = rng(seed)
    birds = []
    C0 = np.array([450.0, 560.0])
    RX, RY = 400.0, 540.0
    keep_c, keep_a = np.array([450.0, 530.0]), np.array([348.0, 378.0])     # a superellipse round the words
    # clumps along the ring
    bumps = [(np.radians(a), w, s) for a, w, s in ((212, 0.9, 0.30), (250, 0.8, 0.32), (292, 0.75, 0.3), (335, 0.4, 0.25),
                                                   (20, 0.3, 0.3), (150, 0.35, 0.3))]

    def ring_pt(t, ro, zf):
        u = C0[0] + (RX + ro) * np.cos(t)
        v = C0[1] - (RY + ro * 1.15) * np.sin(t)
        z = np.exp(np.log(9.0) + (np.log(62.0) - np.log(9.0)) * (1 - np.sin(t)) / 2) * zf
        return u, v, z

    def dens(t):
        w = 0.16 + 0.75 * (1 - np.sin(t)) / 2
        for a, h, s in bumps:
            dd = np.angle(np.exp(1j * (t - a)))
            w += h * np.exp(-(dd / s) ** 2)
        return w

    n, tries = 320, 0
    while len(birds) < n and tries < 20000:
        tries += 1
        t = r.uniform(0, 2 * np.pi)
        if r.random() > dens(t) / 1.6:
            continue
        ro = r.normal(0, 55 + 45 * (1 - np.sin(t)) / 2)
        zf = float(np.exp(r.normal(0, 0.22)))
        u, v, z = ring_pt(t, ro, zf)
        half = 0.36 * FOC / z
        q = np.abs((np.array([u, v]) - keep_c) / (keep_a + half))
        if (q ** 4).sum() < 1.0:
            continue
        if v > 1240 or v < -30 or u < -40 or u > 940:
            continue
        Pc = gy_back(u, v, z)
        u2, v2, z2 = ring_pt(t + 0.02, ro, zf)
        fwd = gy_unit(gy_unit(gy_back(u2, v2, z2) - Pc) + r.normal(0, 0.28, 3))
        cen = gy_back(C0[0], C0[1], z)
        toc = cen - Pc
        toc = toc - (toc @ fwd) * fwd
        upv = gy_unit(UPW + 0.45 * gy_unit(toc) + r.normal(0, 0.15, 3))
        mode = 'glide' if r.random() < 0.28 else 'flap'
        birds.append(dict(P=Pc, fwd=fwd, up=upv, phase=float(r.random()), mode=mode, size=float(r.uniform(0.9, 1.08))))
    # three near, large ones passing over the top and the right
    for u, v, z, fw, ph, md, pl in ((688, 78, 5.3, (-1.0, -0.15, 0.25), 0.05, 'glide', 'white'),
                                    (262, 62, 6.4, (-1.0, 0.25, -0.3), 0.32, 'flap', 'pied'),
                                    (842, 340, 6.9, (-0.2, 1.0, -0.6), 0.86, 'flap', 'grey')):
        Pc = gy_back(u, v, z)
        birds.append(dict(P=Pc, fwd=gy_unit(np.array(fw)), up=gy_unit(UPW + np.array([0.15, 0, 0.2])), phase=ph, mode=md, size=1.0,
                          plume=pl))
    # a few in the open sky, far off and faint
    for u, v in ((318, 800), (598, 846), (668, 300), (236, 420)):
        z = float(r.uniform(120, 170))
        Pc = gy_back(u + r.normal(0, 8), v + r.normal(0, 8), z)
        birds.append(dict(P=Pc, fwd=gy_unit(r.normal(0, 1, 3) * np.array([1, 0.3, 1])), up=UPW, phase=float(r.random()), mode='flap',
                          size=1.0))
    return birds


def gy_comp(img, spr, haze=0.0, hcol=None):
    ox, oy, col, al = spr
    h, w = al.shape
    x0, y0 = max(0, ox), max(0, oy)
    x1, y1 = min(W, ox + w), min(H, oy + h)
    if x1 <= x0 or y1 <= y0:
        return img
    c = col[y0 - oy:y1 - oy, x0 - ox:x1 - ox]
    a = al[y0 - oy:y1 - oy, x0 - ox:x1 - ox]
    if haze > 0:
        hc = hcol[y0:y1, x0:x1]
        c = c * (1 - haze) + hc * a[..., None] * haze
    img[y0:y1, x0:x1] = img[y0:y1, x0:x1] * (1 - a[..., None]) + c
    return img


# ------------------------------------------------------------------ finishing
def gy_shafts(open_sky, sky):
    """Faint shafts of light: a radial blur of the open, bright sky toward the sun (at half size)."""
    hs, ws = H // 2, W // 2
    L = cv2.resize(np.clip(sky - 1.2, 0, 8) * open_sky[..., None], (ws, hs), interpolation=cv2.INTER_AREA)
    sx, sy = SUN_UV[0] / 2, SUN_UV[1] / 2
    yy, xx = np.mgrid[0:hs, 0:ws].astype(F)
    acc = np.zeros_like(L)
    n = 40
    for i in range(n):
        t = i / n * 0.92
        mx = (xx + (sx - xx) * t).astype(F)
        my = (yy + (sy - yy) * t).astype(F)
        acc += cv2.remap(L, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT) * (0.965 ** i)
    acc /= n
    return cv2.resize(acc, (W, H), interpolation=cv2.INTER_LINEAR)


def gy_motes(seed):
    """Dust motes drifting in the sunlit air: tiny sharp specks and a few soft discs."""
    r = rng(seed)
    out = np.zeros((H, W), F)
    n = 120
    u = r.uniform(300, 900, n)
    v = r.uniform(1000, 1400, n)
    dd = np.hypot(u - SUN_UV[0], v - SUN_UV[1])
    b = r.pareto(2.2, n) * 0.06 * np.exp(-dd / 300.0)
    ok = (u >= 0) & (u < W) & (v >= 0) & (v < H)
    np.add.at(out, (v[ok].astype(int), u[ok].astype(int)), b[ok])
    out = cv2.GaussianBlur(out, (0, 0), 0.7)
    for i in range(8):
        cu, cvv = r.uniform(300, 880), r.uniform(950, 1420)
        rad = r.uniform(3, 9)
        yy, xx = np.ogrid[0:H, 0:W]
        y0, y1 = int(max(0, cvv - rad - 3)), int(min(H, cvv + rad + 4))
        x0, x1 = int(max(0, cu - rad - 3)), int(min(W, cu + rad + 4))
        dsub = np.hypot(xx[:, x0:x1] - cu, yy[y0:y1] - cvv)
        disc = gy_ss(rad + 0.8, rad - 0.8, dsub) * (0.7 + 0.3 * gy_ss(rad * 0.5, rad, dsub))
        out[y0:y1, x0:x1] += disc.astype(F) * 0.05 * np.exp(-np.hypot(cu - SUN_UV[0], cvv - SUN_UV[1]) / 380.0)
    return out


def gy_tone(img, k=0.72):
    x = np.maximum(img, 0)
    return np.where(x < k, x, k + (1 - k) * (1 - np.exp(-(x - k) / (1 - k))))


def d_ghiya(seed=407):
    sky, el, gam = gy_sky(seed)
    img = sky.copy()
    haze = gy_haze_row(0.6)
    img, cov = gy_city(img, seed + 10, haze)
    flock = gy_flock(seed + 20)
    lc, la, places = gy_loft(seed + 30)
    r = rng(seed + 40)
    ZL = 5.2            # the far birds go behind the loft, the near ones in front of it
    flock.sort(key=lambda b: -b['P'][2])
    # birds sitting on the landing boards, the platform's rail and the parapet, two more coming in to land
    extra = []
    L0 = gy_cam(np.zeros((1, 3)))[0]

    def cdir(v):
        return gy_unit(gy_cam(np.asarray(v, np.float64)[None, :])[0] - L0)

    for (pt, dirv, nrm) in places['boards']:
        Pw = pt + dirv * r.uniform(-0.12, 0.12) + np.array([0, 0.085, 0])
        f = dirv * (1 if r.random() < 0.5 else -1) + nrm * r.uniform(0.2, 0.8)
        extra.append(dict(P=gy_cam(Pw[None, :])[0], fwd=cdir(f), up=UPW, phase=0.0, mode='perch', size=1.0))
    rc, ry = places['rail']
    for si, tt in ((0, 0.22), (0, 0.72), (1, 0.55), (3, 0.42)):
        (a0, b0), (a1, b1) = rc[si], rc[(si + 1) % 4]
        Pw = gy_lp(a0 + (a1 - a0) * tt, ry + 0.02 + 0.085, b0 + (b1 - b0) * tt)
        f = LOFT_A * (1 if r.random() < 0.5 else -1) + LOFT_B * r.normal(0, 0.8)
        extra.append(dict(P=gy_cam(Pw[None, :])[0], fwd=cdir(f), up=UPW, phase=0.0, mode='perch', size=1.0))
    pz, ph = places['parapet']
    for X, fx in ((0.28, 1.0), (1.42, -1.0)):
        Pw = np.array([X, ph + 0.085, pz])
        f = np.array([fx, 0, r.normal(0, 0.6)])
        extra.append(dict(P=gy_cam(Pw[None, :])[0], fwd=cdir(f), up=UPW, phase=0.0, mode='perch', size=1.0))
    for (a, b, dy, dx) in ((0.30, 0.35, 0.50, -0.30), (1.05, 0.85, 0.85, 0.50)):
        Pw = gy_lp(a, Y_TOP + dy, b) + np.array([dx, 0, 0])
        f = cdir([-np.sign(dx) * 0.8, 0.9, -0.2])
        extra.append(dict(P=gy_cam(Pw[None, :])[0], fwd=f, up=cdir([np.sign(dx) * 0.3, 0.5, 1.0]), phase=float(r.random()),
                          mode='land', size=1.0))
    for b in flock:
        z = b['P'][2]
        if z <= ZL:
            continue
        span = 0.68 * FOC / z
        sc = 6 if span < 20 else 4
        subs = 1 if span < 12 else 3 if span < 40 else 5
        spr = gy_bird(r, b['P'], b['fwd'], b['up'], b['phase'], b['mode'], b['size'], subs=subs, scale=sc, vel=min(0.03, 0.002 * z),
                      shutter=0.025, plume=b.get('plume'))
        if spr is not None:
            img = gy_comp(img, spr, haze=float(1 - np.exp(-z / 600.0)), hcol=sky)
    # the loft, the parapet and what stands on them
    img = img * (1 - la[..., None]) + lc
    for b in extra:
        spr = gy_bird(r, b['P'], b['fwd'], b['up'], b['phase'], b['mode'], b['size'], subs=1 if b['mode'] == 'perch' else 4,
                      scale=4, shutter=0.03)
        if spr is not None:
            img = gy_comp(img, spr)
    for b in flock:
        if b['P'][2] > ZL:
            continue
        spr = gy_bird(r, b['P'], b['fwd'], b['up'], b['phase'], b['mode'], b['size'], subs=5, scale=4, vel=0.015, shutter=0.025)
        if spr is not None:
            img = gy_comp(img, spr)
    open_sky = (1 - la) * (1 - cov)
    # light shafts, motes, bloom
    img = img + gy_shafts(open_sky, sky) * 0.9
    img = img + gy_motes(seed + 50)[..., None] * SUN_C * 0.5
    L = np.clip(img - 1.0, 0, 30)
    bloom = gy_blur(L, 2.0) * 0.22 + gy_blur(L, 8.0) * 0.18 + gy_blur(L, 28.0) * 0.14 + gy_blur(L, 90.0) * 0.10
    img = img + bloom
    img = np.power(gy_tone(img * 1.02), 1 / 2.2)
    return finish(img.astype(F), 0.10, 0.010, seed + 9)


if __name__ == '__main__':
    import sys
    import time
    t = time.time()
    im = d_ghiya()
    out = sys.argv[1] if len(sys.argv) > 1 else 'ghiya.jpg'
    Image.fromarray((np.clip(im, 0, 1) * 255 + 0.5).astype(np.uint8)).save(out, quality=90)
    print(round(time.time() - t, 1), 's')
