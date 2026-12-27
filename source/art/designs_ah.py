"""Invitation background, part AH: «رمّان وخوص», pomegranates on a palm-weave tray (Emirati; katb, henna).

An Emirati heritage flat lay seen from straight above in soft daylight from the upper left. A big round tray of khoos
«خوص» sits low on the card, its centre below the bottom edge so the upper part of the disc fills the lowest two fifths:
a long braid of palm-leaf strips «سفّة» coiled in a spiral and sewn edge to edge, natural golden straw (each strip a
touch paler, honey or greenish, sun-faded here and there) with the traditional dyed rings in magenta, deep green and
violet (solid rings, blocks of chevrons, a zigzag, stripes), and a wrapped binding rounding the rim. On it lie ripe
pomegranates: whole fruits with deep red leathery rind, faint ribs, blush, lenticels and a crown of pointed sepals with
dried stamens inside, turned every way; one broken in half and lying face up, its ruby arils packed in pale membranes
inside a band of white pith, a crescent of the red outside showing; one with its rind torn open over a hollow of
arils; loose arils spilled over the weave and a few on the cloth; sprigs of glossy narrow leaves (some young and
bronze) and scarlet, crinkled blossoms with golden stamens and the waxy sepal tips between the petals. A flowering
sprig lies across the rim onto the cloth on the right, a bud with two leaves on the left. The tray rests on plain ivory
linen that fills the upper part of the card and holds the text.

How it is drawn. The tray is worked at twice the card's size, a band of rows at a time: every pixel finds its turn of
the spiral and its place along and across the braid, and from that its blade of the herringbone, a height (the braid's
dome, each blade's rounded strip and the step where it laps the next, the zigzag where the two halves interlock, seams
and stitch dimples between turns) and the direction of the leaf fibres, so the straw has a satin sheen that runs along
each blade and flips between the two halves of every chevron (Kajiya-Kay). Everything on it is rendered one thing at a
time into a layer at three times the card's size (colour, coverage, height, which thing it is): a fruit as a lumpy
sphere with ribs, rind noise on the sphere and the window's soft reflection, its crown as a cloud of points splatted
into a depth buffer; every aril as its own translucent bead (rounded facets, a deep rim, a glow on the side away from
the light, the pale seed inside, a sharp highlight), so no two are alike; leaves draped over what is under them;
blossoms as crinkled petals overlapping like a pinwheel that let the light through. A last pass marches toward the
light over the height of the whole scene for soft cast shadows (the penumbra widens with distance, nothing shades
itself) and darkens what lies low beside taller things, worked out separately for the ground and for the things so
their antialiased edges stay clean."""
import os
import numpy as np
import cv2
from kit import H, W, C, F, fbm, blur, rng, finish, grid

RM_S = int(os.environ.get('RUMMAN_S', '2'))          # the tray's supersampling
RM_Q = int(os.environ.get('RUMMAN_Q', '3'))          # the tiles' supersampling


def rm_unit(v):
    v = np.asarray(v, F)
    return v / np.linalg.norm(v)


def rm_ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


RM_L = rm_unit((-0.42, -0.50, 0.76))                 # soft daylight from the upper left
RM_HV = rm_unit(RM_L + np.array([0.0, 0.0, 1.0], F))  # half vector toward the camera
RM_TANE = float(RM_L[2] / np.hypot(RM_L[0], RM_L[1]))  # rise of a ray toward the light per px
RM_SUN = np.array([1.04, 1.00, 0.93], F)
RM_SKY = np.array([0.95, 0.98, 1.04], F)

# the tray: centre below the bottom edge, the braid's width, the spiral's start
TCX, TCY = 450.0, 1642.0
BW = 27.0
R0 = 30.0
NT = 25                                              # turns of the braid; the outer edge sits near R0 + NT * BW
T0 = 8.0                                             # the tray's thickness over the cloth
TRAY_Y0 = 900                                        # top of the band of the card the tray is worked in
PHI_END = np.pi / 2                                  # the braid's end is tucked in at the bottom, off the card


def rm_hash(*args):
    """Hash of integer arrays to floats in [0, 1)."""
    shp = np.broadcast(*[np.asarray(a) for a in args]).shape
    h = np.full(shp, 2166136261, np.uint32)
    for a in args:
        a = (np.asarray(a).astype(np.int64) + (1 << 30)).astype(np.uint32)
        h = (h ^ a) * np.uint32(16777619)
        h = h ^ (h >> np.uint32(13))
    h = h * np.uint32(0x2C1B3C6D)
    h = h ^ (h >> np.uint32(12))
    h = h * np.uint32(0x297A2D39)
    h = h ^ (h >> np.uint32(15))
    return (h >> np.uint32(8)).astype(F) / F(16777216.0)


def rm_noise1(x, seed, n=4096):
    """Smooth 1-D value noise in [0, 1) at unit cell size (wraps every n cells)."""
    r = rng(seed)
    tab = r.random(n + 1).astype(F)
    tab[-1] = tab[0]
    x = np.asarray(x, F)
    i = np.floor(x)
    f = x - i
    i = (i.astype(np.int64) % n)
    f = f * f * (3 - 2 * f)
    return tab[i] * (1 - f) + tab[i + 1] * f


def rm_noise3(p, cells, seed, octaves=3, gain=0.5):
    """Value noise on 3-D points p (..., 3), `cells` cells per unit, a few octaves, in [0, 1)."""
    out = np.zeros(p.shape[:-1], F)
    amp, tot, c = 1.0, 0.0, float(cells)
    for o in range(octaves):
        q = p * c + 17.3 * o
        i = np.floor(q)
        f = q - i
        f = f * f * (3 - 2 * f)
        i = i.astype(np.int64)
        acc = np.zeros(p.shape[:-1], F)
        for dz in (0, 1):
            for dy in (0, 1):
                for dx in (0, 1):
                    v = rm_hash(i[..., 0] + dx, i[..., 1] + dy, i[..., 2] + dz, seed + 31 * o)
                    w = (f[..., 0] if dx else 1 - f[..., 0]) * (f[..., 1] if dy else 1 - f[..., 1]) * (f[..., 2] if dz else 1 - f[..., 2])
                    acc += v * w
        out += amp * acc
        tot += amp
        amp *= gain
        c *= 2.0
    return out / tot


def rm_down(a, w, h):
    """Bring a supersampled layer down to w x h."""
    return cv2.resize(a.astype(F), (w, h), interpolation=cv2.INTER_AREA)


def rm_normals(z, step=1.0):
    """Unit normals of a height field sampled every `step` card px."""
    gx = cv2.Sobel(z.astype(F), cv2.CV_32F, 1, 0, ksize=3) / (8.0 * step)
    gy = cv2.Sobel(z.astype(F), cv2.CV_32F, 0, 1, ksize=3) / (8.0 * step)
    n = np.dstack([-gx, -gy, np.ones_like(gx)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    return n


def rm_dot(n, v):
    return n[..., 0] * v[0] + n[..., 1] * v[1] + n[..., 2] * v[2]


# ------------------------------------------------------------------ the cloth
def rm_linen(seed):
    """Plain natural ivory linen: fine threads, each a touch different, with slubs (thicker, paler runs) along them."""
    x, y = grid(H, W)
    p = 3.4
    sl_x = fbm(H, W, 6, 2, seed) - 0.5                       # threads wander a little
    sl_y = fbm(H, W, 6, 2, seed + 1) - 0.5
    xx, yy = x + sl_x * 3.0, y + sl_y * 3.0
    warp = 0.5 + 0.5 * np.cos(xx * 2 * np.pi / p)
    weft = 0.5 + 0.5 * np.cos(yy * 2 * np.pi / p)
    iw, jf = np.floor(xx / p), np.floor(yy / p)
    # slubs: a 1-D noise along every thread, so a slub is one thread wide and a few dozen px long
    slub_w = rm_ss(0.80, 0.97, rm_noise1(yy / 26.0 + iw * 57.31, seed + 2, 8192)) * (0.5 + 0.5 * warp)
    slub_f = rm_ss(0.80, 0.97, rm_noise1(xx / 26.0 + jf * 61.17, seed + 3, 8192)) * (0.5 + 0.5 * weft)
    tw = rm_noise1(iw, seed + 4)                              # every thread a touch different
    tf = rm_noise1(jf + 999, seed + 4)
    cross = ((iw + jf) % 2).astype(F)
    lum = 1.0 + 0.026 * (warp * cross + weft * (1 - cross) - 0.5) + 0.022 * (slub_w + slub_f) \
        - 0.012 * (tw + tf - 1.0)
    lum -= 0.012 * (fbm(H, W, 3, 3, seed + 5) - 0.5)
    img = (np.zeros((H, W, 3), F) + C('#EFE6D6')) * lum[..., None]
    tint = (fbm(H, W, 4, 2, seed + 6) - 0.5) * 0.016
    img += np.dstack([tint, tint * 0.4, -tint * 0.6])
    return np.clip(img, 0, 1)


# ------------------------------------------------------------------ the khoos tray
NAT, NAT_P, NAT_H, NAT_G = C('#D3B271'), C('#E6CF98'), C('#BF9450'), C('#C2AE7C')
MAG, GRN, VIO = C('#A9195B'), C('#1B5F40'), C('#523079')
# the rings from the rim in: (kind, colour, period). kind: nat, solid, chev (blocks of coloured chevrons), stripe
# (every period-th blade), zig (the two halves offset: a zigzag), half (the outer half coloured)
RINGS = [('bind', None, 0), ('solid', MAG, 0), ('nat', None, 0), ('chev', GRN, 3), ('nat', None, 0), ('solid', VIO, 0),
         ('zig', MAG, 4), ('nat', None, 0), ('nat', None, 0), ('solid', GRN, 0), ('nat', None, 0), ('nat', None, 0),
         ('stripe', MAG, 3), ('nat', None, 0), ('nat', None, 0), ('nat', None, 0), ('nat', None, 0), ('solid', MAG, 0),
         ('nat', None, 0), ('nat', None, 0), ('nat', None, 0), ('chev', GRN, 3), ('nat', None, 0), ('nat', None, 0),
         ('nat', None, 0)]


def rm_tray_strip(seed, ya, yb, wob, S, tone=None):
    """Card rows ya..yb of the tray (worked at S times the size, one card row of margin each side for the normals).
    wob: a smooth wander of the coil (card px) over the whole band, so the seams agree from strip to strip."""
    m = 1
    y_a, y_b = ya - m, yb + m
    hh, ww = (y_b - y_a) * S, W * S
    jj, ii = np.meshgrid(np.arange(ww, dtype=F), np.arange(hh, dtype=F))
    X = (jj + 0.5) / S
    Y = y_a + (ii + 0.5) / S
    del jj, ii
    dx, dy = X - TCX, Y - TCY
    r = np.hypot(dx, dy)
    phi = np.arctan2(dy, dx)
    # the coil is sewn by hand: its turns wander a little
    wy = np.clip(((Y - TRAY_Y0) / (H - TRAY_Y0)) * (wob.shape[0] - 1), 0, wob.shape[0] - 1)
    wx = np.clip(X / W * (wob.shape[1] - 1), 0, wob.shape[1] - 1)
    rw = r + cv2.remap(wob, wx, wy, cv2.INTER_LINEAR)
    tn_ = cv2.remap(tone, wx, wy, cv2.INTER_LINEAR) if tone is not None else None
    del X, Y, wx, wy
    ph = np.mod(phi - PHI_END, 2 * np.pi)
    k = np.clip(np.round((rw - R0 - BW * ph / (2 * np.pi)) / BW), 0, NT - 1)
    th = ph + 2 * np.pi * k
    v = rw - (R0 + BW * th / (2 * np.pi))                    # across the braid, + outward
    ell = R0 * th + BW * th * th / (4 * np.pi)                # along the braid
    ki = k.astype(np.int32)
    j = (NT - 1) - ki                                         # ring counted from the rim
    r_out = R0 + BW * (ph / (2 * np.pi) + NT - 1) + BW / 2
    alpha = np.clip((r_out - rw) * S + 0.5, 0, 1)
    del ph, k, th, rw
    u = np.clip(2 * v / BW, -1, 1)
    el = np.dstack([-np.sin(phi), np.cos(phi)])               # along, in card coordinates
    ev = np.dstack([np.cos(phi), np.sin(phi)])                # across (outward)
    del phi

    # ---- the herringbone of the braid
    p = 9.0                                                   # blade pitch along the braid
    c = 0.85                                                  # slope of the blades
    zz = 0.20 * p * (2 * np.abs(np.mod(ell / p, 1.0) - 0.5) - 0.5)   # the interlocked zigzag down the middle
    right = (v > zz)
    jit = 0.30 * (rm_noise1(ell / (2.6 * p) + ki * 7.31, seed + 5) - 0.5)   # blades not all the same width
    Q = (ell + c * np.abs(v)) / p + np.where(right, F(0.5), F(0.0)) + jit
    del jit
    n = np.floor(Q)
    f = Q - n
    ni = n.astype(np.int64)
    del n
    side = right.astype(np.int32)
    # blade colours: natural straw varies from blade to blade (paler, honey, a few greenish)
    bid = rm_hash(ki, side, ni, seed)
    bid2 = rm_hash(ki, side, ni, seed + 7)
    pale = (0.55 * rm_ss(0.55, 1.0, bid))[..., None]
    honey = (0.60 * rm_ss(0.25, 0.0, bid))[..., None]
    alb = NAT * (1 - pale) + NAT_P * pale
    alb = alb * (1 - honey) + NAT_H * honey
    del pale, honey
    alb = np.where((bid2 > 0.9)[..., None], alb * 0.5 + NAT_G * 0.5, alb)
    alb = alb * (0.95 + 0.10 * rm_hash(ki, seed + 3))[..., None]      # every turn a batch of its own
    if tn_ is not None:                                       # paler where the sun has faded it, darker with handling
        alb = alb * (1 + tn_)[..., None]
        del tn_
    dyed = np.zeros(v.shape, F)
    dcol = np.zeros(v.shape + (3,), F)
    for jr, (kind, col, per) in enumerate(RINGS):
        mm = (j == jr)
        if kind in ('nat', 'bind') or not mm.any():
            continue
        if kind == 'solid':
            sel = mm
        elif kind == 'chev':
            sel = mm & (np.mod(ni, 2 * per) < per)
        elif kind == 'stripe':
            sel = mm & (np.mod(ni, per) == 0)
        elif kind == 'zig':
            sel = mm & (np.mod(ni + side * per, 2 * per) < per)
        else:
            sel = mm & right
        dyed[sel] = 1.0
        dcol[sel] = col
    # fibres along every strip; the dye takes unevenly; the strip ends darker where they fold at the braid's edge
    xi = (ell + c * np.abs(v)) / np.sqrt(1 + c * c)           # across the strips (constant along a strip)
    fib = rm_noise1(xi * 0.9 + ni * 37.0 + side * 11.0, seed + 11)
    fib2 = rm_noise1(xi * 2.3 + ni * 53.0, seed + 12)
    del xi
    dk = (0.80 + 0.32 * bid2 + 0.12 * (fib - 0.5))[..., None]
    alb = alb * (1 - dyed[..., None]) + dcol * dk * dyed[..., None]
    del dcol, dk
    alb = alb * (1 + 0.10 * (fib - 0.5) + 0.06 * (fib2 - 0.5))[..., None]
    alb = alb * (1 - 0.18 * rm_ss(0.55, 1.0, np.abs(u)) ** 1.5)[..., None]
    del fib2, bid, bid2

    # height: the braid's dome, rounded strips lapping each other, the middle seam, seams and stitches between turns
    hgt = 2.0 * (1 - u * u) ** 0.4
    hgt += 0.55 * np.sin(np.pi * f) ** 0.7 + 0.30 * (1 - f)
    hgt -= 0.35 * np.exp(-((v - zz) / 1.0) ** 2)
    st = np.mod(ell + 13.0 * ki, 34.0)
    dimple = np.exp(-((st - 3.0) / 2.2) ** 2) * rm_ss(0.7, 1.0, np.abs(u))
    hgt -= 0.9 * dimple
    del st, zz
    # ---- the binding round the rim: strips wrapped over the last coil
    bind = (j == 0)
    pw = 7.5
    Qb = (ell + 0.55 * v) / pw
    fb = Qb - np.floor(Qb)
    nb = np.floor(Qb).astype(np.int64)
    hb = 3.4 * np.sqrt(np.clip(1 - u * u, 0, 1)) + 0.5 * np.sin(np.pi * fb) ** 0.6 + 0.2 * (1 - fb)
    fall = np.where(bind & (u > 0), np.sqrt(np.clip(1 - u * u, 0, 1)) ** 0.6, 1.0)   # the binding's outer half rounds down
    hgt = np.where(bind, hb, hgt)
    bb = rm_hash(nb, seed + 21)
    balb = NAT * (0.90 + 0.18 * bb)[..., None] * (1 + 0.10 * (rm_noise1(Qb * 9.0, seed + 22) - 0.5))[..., None]
    alb = np.where(bind[..., None], balb, alb)
    f = np.where(bind, fb, f)
    del Qb, nb, hb, bb, balb, fb, ell, v, ni
    # fibre direction in the card plane
    sc = np.where(right, F(-c), F(c))
    t2 = (sc[..., None] * el + ev) / np.sqrt(1 + c * c)
    t2 = np.where(bind[..., None], el * (-0.48) + ev * 0.88, t2)       # the wraps run across the coil
    del el, ev, sc, right, side, j, bind
    hgt = (hgt + T0) * fall
    del r, r_out, fall

    # ---- light
    N = rm_normals(hgt, 1.0 / S)
    dif = np.clip(rm_dot(N, RM_L), 0, 1)
    t3 = np.dstack([t2[..., 0], t2[..., 1], np.zeros_like(u)])
    del t2
    tn = (t3 * N).sum(2)
    t3 -= tn[..., None] * N
    tl = np.linalg.norm(t3, axis=2, keepdims=True)
    t3 /= np.maximum(tl, 1e-6)
    t3 *= np.clip(tl / 0.5, 0, 1)                             # where the fibre runs into the slope, no sheen
    th_ = rm_dot(t3, RM_HV)
    kk = np.clip(1 - th_ * th_, 0, 1)
    del t3, th_, tn
    sheen = (kk ** 20 * 0.10 + kk ** 160 * 0.30) * (0.6 + 0.8 * fib) * (1 - 0.5 * dyed)
    ao = (0.60 + 0.40 * (1 - u * u) ** 0.3) * (0.80 + 0.20 * np.sin(np.pi * np.clip(f, 0, 1)) ** 0.4) * (1 - 0.35 * dimple)
    amb = (0.40 + 0.10 * N[..., 2]) * ao
    col = alb * (amb[..., None] * RM_SKY + (0.70 * dif * (0.55 + 0.45 * ao))[..., None] * RM_SUN)
    col += (sheen * ao)[..., None] * np.array([1.0, 0.95, 0.84], F)
    del N, dif, kk, sheen, amb, alb, fib, dimple, u, f, dyed, ao
    h_out = yb - ya
    sl = slice(m * S, (m + h_out) * S)
    rgb = np.dstack([rm_down(col[sl, :, i], W, h_out) for i in range(3)])
    return rgb, rm_down(alpha[sl], W, h_out), rm_down(hgt[sl] * alpha[sl], W, h_out)


def rm_tray(seed, S=RM_S, rows=120):
    """The coiled tray over the band y >= TRAY_Y0: lit colour, coverage and height (card px) at card size."""
    wob = ((fbm(90, 120, 4, 3, seed + 40) - 0.5) * 2.6).astype(F)
    tone = ((fbm(90, 120, 3, 3, seed + 41) - 0.5) * 0.12).astype(F)
    parts = [rm_tray_strip(seed, ya, min(H, ya + rows), wob, S, tone) for ya in range(TRAY_Y0, H, rows)]
    rgb = np.concatenate([p_[0] for p_ in parts], 0)
    a = np.concatenate([p_[1] for p_ in parts], 0)
    h = np.concatenate([p_[2] for p_ in parts], 0)
    return np.clip(rgb, 0, 1.2), a, h


# ------------------------------------------------------------------ light for the things on the tray
RM_BOUNCE = np.array([0.95, 0.80, 0.56], F)           # warm light thrown up by the straw and the linen
_wx = rm_unit(np.cross(RM_L, np.array([0.0, 0.0, 1.0], F)))
_wy = rm_unit(np.cross(_wx, RM_L))
RM_WIN = (_wx, _wy)                                    # the window's frame, for its reflection


def rm_lit(N, alb, kd=0.80, wrap=0.2, amb=0.36, bounce=0.10, spec=0.0, win=(0.16, 0.22), soft=0.35, sheen=0.0,
           spow=12, specc=(1.0, 0.98, 0.95), gloss=None):
    """Diffuse window light with a little wrap, sky and bounce, the window's reflection (a soft rounded rectangle)
    and a broad sheen."""
    ndl = rm_dot(N, RM_L)
    dif = np.clip((ndl + wrap) / (1 + wrap), 0, 1)
    nz = N[..., 2]
    sky = amb * (0.70 + 0.30 * nz)
    bnc = bounce * np.clip(1 - nz, 0, 1)
    col = alb * (sky[..., None] * RM_SKY + (kd * dif)[..., None] * RM_SUN + bnc[..., None] * RM_BOUNCE)
    if spec or sheen:
        rz = 2 * nz[..., None] * N
        rz[..., 2] -= 1.0
        rl = rm_dot(rz, RM_L)
        s = np.zeros_like(rl)
        if spec:
            a_ = rm_dot(rz, RM_WIN[0]) / win[0]
            b_ = rm_dot(rz, RM_WIN[1]) / win[1]
            mm = (np.abs(a_) ** 4 + np.abs(b_) ** 4) ** 0.25
            s += spec * rm_ss(1.0, 1.0 - soft, mm) * (rl > 0)
        if sheen:
            s += sheen * np.clip(rl, 0, 1) ** spow
        if gloss is not None:
            s = s * gloss
        col = col + s[..., None] * np.array(specc, F)
    return col


# ------------------------------------------------------------------ the layer of things, worked at Q times the size
class Layer:
    """Premultiplied colour, coverage, height (card px) and object id over the band y0..H, at q times the card."""

    def __init__(self, y0, q, zbg):
        self.q, self.y0 = q, y0
        self.hq, self.wq = (H - y0) * q, W * q
        self.rgb = np.zeros((self.hq, self.wq, 3), F)
        self.a = np.zeros((self.hq, self.wq), F)
        self.z = np.zeros((self.hq, self.wq), F)
        self.id = np.zeros((self.hq, self.wq), np.int16)
        self.zbg = cv2.resize(zbg.astype(F), (self.wq, self.hq), interpolation=cv2.INTER_LINEAR)

    def box(self, x0, y0, x1, y1):
        q = self.q
        j0, j1 = max(0, int(np.floor(x0 * q))), min(self.wq, int(np.ceil(x1 * q)))
        i0, i1 = max(0, int(np.floor((y0 - self.y0) * q))), min(self.hq, int(np.ceil((y1 - self.y0) * q)))
        if j1 <= j0 + 1 or i1 <= i0 + 1:
            return None
        xs = (np.arange(j0, j1, dtype=F) + 0.5) / q
        ys = self.y0 + (np.arange(i0, i1, dtype=F) + 0.5) / q
        X, Y = np.meshgrid(xs, ys)
        return (slice(i0, i1), slice(j0, j1)), X, Y

    def under(self, sl):
        """Height of what is already there (things laid before, or the tray)."""
        return self.z[sl] + (1 - self.a[sl]) * self.zbg[sl]

    def put(self, sl, col, cov, z, oid):
        c = cov[..., None]
        self.rgb[sl] = self.rgb[sl] * (1 - c) + col * c
        self.a[sl] = self.a[sl] * (1 - cov) + cov
        self.z[sl] = self.z[sl] * (1 - cov) + z * cov
        self.id[sl] = np.where(cov > 0.5, np.int16(oid), self.id[sl])

    def surface(self, x, y):
        """Height of the surface at a card point."""
        i = int(np.clip((y - self.y0) * self.q, 0, self.hq - 1))
        j = int(np.clip(x * self.q, 0, self.wq - 1))
        return float(self.z[i, j] + (1 - self.a[i, j]) * self.zbg[i, j])

    def down(self):
        q = self.q
        h, w = H - self.y0, W
        rgb = np.dstack([rm_down(self.rgb[..., i], w, h) for i in range(3)])
        return rgb, rm_down(self.a, w, h), rm_down(self.z, w, h), self.id[q // 2::q, q // 2::q][:h, :w]


def rm_sub(big_sl, arr, sl):
    """The part of arr (laid over big_sl of the layer) under the window sl; zero outside."""
    out = np.zeros((sl[0].stop - sl[0].start, sl[1].stop - sl[1].start), F)
    i0, i1 = max(big_sl[0].start, sl[0].start), min(big_sl[0].stop, sl[0].stop)
    j0, j1 = max(big_sl[1].start, sl[1].start), min(big_sl[1].stop, sl[1].stop)
    if i1 > i0 and j1 > j0:
        out[i0 - sl[0].start:i1 - sl[0].start, j0 - sl[1].start:j1 - sl[1].start] = \
            arr[i0 - big_sl[0].start:i1 - big_sl[0].start, j0 - big_sl[1].start:j1 - big_sl[1].start]
    return out


def rm_grad(z, q):
    """Gradient of a height field on the q grid, per card px."""
    gy, gx = np.gradient(z.astype(F))
    return gx * q, gy * q


def rm_nrm(gx, gy):
    n = np.dstack([-gx, -gy, np.ones_like(gx)])
    return n / np.linalg.norm(n, axis=2, keepdims=True)


# ------------------------------------------------------------------ arils
AR_DEEP, AR_MID, AR_GLOW, AR_SEED = C('#42030F'), C('#9C0C24'), C('#FF3046'), C('#F6CFC6')
AWAY = -np.array([RM_L[0], RM_L[1]], F) / np.hypot(RM_L[0], RM_L[1])     # away from the light, in the card


def rm_aril(lay, cx, cy, L, Wd, ang, z0, seed, oid, tint=0.0, bright=1.0, clip=None, shade=None, hz=None):
    """One aril: a translucent ruby bead with rounded facets, a deep rim, a glow on the side away from the light, the
    pale seed seen through it, and a sharp highlight. clip/shade: (layer slice, array) masks it is laid within."""
    rb = 0.62 * L + 1.5
    win = lay.box(cx - rb, cy - rb, cx + rb, cy + rb)
    if win is None:
        return
    sl, X, Y = win
    q = lay.q
    r = rng(seed)
    xr, yr = X - cx, Y - cy
    ca, sa = np.cos(ang), np.sin(ang)
    u = xr * ca + yr * sa
    v = -xr * sa + yr * ca
    a = L / 2
    b = Wd / 2 * (1 - 0.20 * np.clip(u / a, -1, 1))
    D = ((np.abs(u) / a) ** 2.4 + (np.abs(v) / b) ** 2.4) ** (1 / 2.4)
    for _ in range(int(r.integers(3, 6))):                   # pressed facets
        be = r.uniform(0, 2 * np.pi)
        dk = r.uniform(0.80, 0.95)
        Fk = (u * np.cos(be) / a + v * np.sin(be) / b) / dk
        D = np.log(np.exp(14 * D) + np.exp(14 * Fk)) / 14
    cov = np.clip((1 - D) * min(a, Wd / 2) * q + 0.5, 0, 1)
    if clip is not None:
        cov = cov * rm_sub(clip[0], clip[1], sl)
    if cov.max() <= 0.01:
        return
    hz = 0.46 * Wd if hz is None else hz
    h = hz * np.sqrt(np.clip(1 - D * D, 0, 1))
    gx, gy = rm_grad(h, q)
    N = rm_nrm(gx, gy)
    t = h / hz
    dif = np.clip(rm_dot(N, RM_L), 0, 1)
    rad = 0.5 * (a + Wd / 2)
    gxc, gyc = cx + 0.34 * rad * AWAY[0], cy + 0.34 * rad * AWAY[1]
    glow = np.exp(-((X - gxc) ** 2 + (Y - gyc) ** 2) / (0.48 * rad) ** 2) * t ** 0.4
    us = -0.10 * a
    sm = rm_ss(1.0, 0.45, ((u - us) / (0.40 * a)) ** 2 + (v / (0.24 * Wd)) ** 2)
    deep = AR_DEEP * (1 + 0.25 * tint)
    mid = AR_MID * np.array([1.0 + 0.10 * tint, 1.0 + 0.6 * max(tint, 0), 1.0 + 0.5 * max(tint, 0)], F)
    col = deep + (mid - deep) * (t ** 0.7)[..., None]
    col = col * (0.48 + 0.66 * dif)[..., None] + glow[..., None] * AR_GLOW * 0.55 + (sm * t * 0.20)[..., None] * AR_SEED
    col = col * (0.60 + 0.40 * N[..., 2] ** 0.7)[..., None] * bright
    rz = 2 * N[..., 2:3] * N
    rz[..., 2] -= 1.0
    rl = rm_dot(rz, RM_L)
    s = 0.95 * rm_ss(0.955, 0.988, rl) + 0.20 * np.clip(rl, 0, 1) ** 24
    col = col + s[..., None] * np.array([1.0, 0.96, 0.96], F)
    if shade is not None:
        col = col * (1 - rm_sub(shade[0], shade[1], sl))[..., None]
    lay.put(sl, col, cov, z0 + h, oid)


def rm_spill(lay, pts, seed, oid0, size=1.0):
    """Loose arils lying on whatever is under them."""
    r = rng(seed)
    for i, (x, y) in enumerate(pts):
        L = (12.5 + r.normal(0, 1.0)) * size
        z0 = lay.surface(x, y)
        rm_aril(lay, x, y, L, L * r.uniform(0.70, 0.80), r.uniform(0, np.pi * 2), z0, seed * 101 + i, oid0 + i,
                tint=r.uniform(-0.4, 0.5), bright=r.uniform(0.92, 1.08))


# ------------------------------------------------------------------ pomegranate rind
RD_DEEP, RD, RD_HI, BL_O, BL_Y = C('#5E0A12'), C('#9A1722'), C('#B4252B'), C('#C45A36'), C('#C79058')


class Fruit:
    """A pomegranate's frame (crown axis a, e1, e2), its shape and its rind."""

    def __init__(self, R, axis, seed, blush=0.4, tone=0.0, stretch=0.0, pal=None):
        self.R, self.seed, self.blush, self.tone, self.stretch = R, seed, blush, tone, stretch
        a = rm_unit(axis)
        ref = np.array([0.0, 0.0, 1.0], F) if abs(a[2]) < 0.9 else np.array([0.0, 1.0, 0.0], F)
        e1 = rm_unit(np.cross(a, ref))
        self.a, self.e1, self.e2 = a, e1, rm_unit(np.cross(a, e1))
        self.ps0 = rng(seed).uniform(0, 2 * np.pi)
        self.pal = pal

    def frame(self, d):
        cl = rm_dot(d, self.a)
        psi = np.arctan2(rm_dot(d, self.e2), rm_dot(d, self.e1))
        return cl, psi

    def delta(self, d):
        cl, psi = self.frame(d)
        dl = 0.026 * np.cos(6 * psi + self.ps0) * (1 - cl * cl) * (0.6 + 0.4 * np.clip(cl + 0.5, 0, 1)) \
            - 0.05 * np.clip(cl, 0, 1) ** 3 - 0.03 * np.clip(-cl, 0, 1) ** 4 + 0.022 * (rm_noise3(d, 1.2, self.seed + 9, 2) - 0.5)
        if self.stretch:
            dl = dl + self.stretch * (cl * cl - 0.33)
        return dl

    def albedo(self, d):
        cl, psi = self.frame(d)
        s = self.seed
        n1 = rm_noise3(d, 1.5, s + 1, 3)
        n2 = rm_noise3(d, 4.5, s + 2, 2)
        if self.pal is not None:
            base, deep, hi = self.pal
            col = np.zeros(d.shape, F) + base
            col = col * (1 - 0.4 * rm_ss(0.3, 0.8, n2))[..., None] + deep * (0.4 * rm_ss(0.3, 0.8, n2))[..., None]
            col = col * (1 - 0.5 * rm_ss(0.5, 0.9, n1))[..., None] + hi * (0.5 * rm_ss(0.5, 0.9, n1))[..., None]
            return col
        t_ = self.tone
        base = RD * (1 - abs(t_)) + (C('#B8342A') if t_ > 0 else C('#6C0E20')) * abs(t_)
        col = np.zeros(d.shape, F) + base
        k = (0.45 * rm_ss(0.35, 0.75, n2))[..., None]
        col = col * (1 - k) + RD_DEEP * k
        k = (0.35 * rm_ss(0.55, 0.85, n1))[..., None]
        col = col * (1 - k) + RD_HI * k
        # blush: pinkish orange and tan patches, more toward the base
        b = rm_ss(0.44, 0.82, n1 * 0.8 + 0.25 * np.clip(-cl, 0, 1) + 0.15 * rm_noise3(d, 3.0, s + 3, 2)) * self.blush
        bc = BL_O * (1 - n2[..., None] * 0.6) + BL_Y * (n2[..., None] * 0.6)
        col = col * (1 - 0.80 * b[..., None]) + bc * (0.80 * b[..., None])
        k = (0.55 * rm_ss(0.72, 0.98, cl))[..., None]                 # darker toward the crown
        col = col * (1 - k) + RD_DEEP * 0.8 * k
        # faint streaks down the meridians, and lenticels
        stk = rm_noise1(psi * (44 / (2 * np.pi)) + 300, s + 4) * (1 - cl * cl)
        col = col * (1 + 0.10 * (stk - 0.5))[..., None]
        sp = rm_noise3(d, 40.0, s + 5, 1)
        col = col * (1 - 0.30 * rm_ss(0.84, 0.92, sp))[..., None]
        col = col * (1 + 0.20 * rm_ss(0.10, 0.03, sp))[..., None]
        return col


def rm_circle_noise(ang, k, seed, octaves=2):
    """Noise round a circle (seamless in the angle)."""
    p = np.stack([np.cos(ang) * k, np.sin(ang) * k, np.zeros_like(ang) + 5.5], -1).astype(F)
    return rm_noise3(p, 1.0, seed, octaves)


def rm_crown(fr, cx, cy, q, cs=1.0, flare=1.0, n=6, seed=0, g0=0.26, zl0=0.86):
    """The crown (calyx) as points in the card: a short tube from the pole with a ring of pointed sepals that flare
    out and dry toward the tips, dried stamens inside. Returns screen x, y, depth (rel. the fruit's centre),
    normals, albedo and gloss."""
    R = fr.R * 1.0
    a, e1, e2 = fr.a, fr.e1, fr.e2
    r_ = rng(seed)
    step = 0.42 / q
    P, Nn, A, G = [], [], [], []

    def add(p, nn, alb, g):
        P.append(p.reshape(-1, 3))
        Nn.append(nn.reshape(-1, 3))
        A.append(np.broadcast_to(alb, p.shape).reshape(-1, 3) if np.ndim(alb) == 1 else alb.reshape(-1, 3))
        G.append(np.broadcast_to(np.asarray(g, F), p.shape[:-1]).reshape(-1))
    hgt = 0.21 * cs
    rfun = lambda s: (0.205 + 0.11 * (1 - s) ** 3 + 0.035 * s ** 3) * cs
    ns = max(8, int(hgt * R / step))
    na = max(24, int(2 * np.pi * 0.23 * cs * R / step))
    s = np.linspace(0, 1, ns, dtype=F)[:, None]
    al = np.linspace(0, 2 * np.pi, na, endpoint=False, dtype=F)[None, :]
    ur = np.cos(al)[..., None] * e1 + np.sin(al)[..., None] * e2
    rs = rfun(s)[..., None]
    zs = (zl0 + s * hgt)[..., None]
    drds = np.gradient(rfun(np.linspace(0, 1, ns, dtype=F)))[:, None, None] * (ns - 1)
    pos = (rs * ur + zs * a) * R
    nn = ur - (drds / hgt) * a
    nn /= np.linalg.norm(nn, axis=-1, keepdims=True)
    c_base, c_deep, c_tip = (RD, RD_DEEP * 0.75, C('#4A1A10')) if fr.pal is None else (fr.pal[0], fr.pal[1], fr.pal[1])
    tube_alb = (c_base * (1 - 0.5 * s) + c_deep * (0.5 * s))[:, None, :] * np.ones((1, na, 1), F)
    add(pos, nn, tube_alb.astype(F), 0.6)
    # the inner wall and the floor, seen when the crown faces the camera
    sel = s[:, 0] > 0.45
    pos_i = ((rs - 0.03 * cs) * ur + zs * a) * R
    add(pos_i[sel], -np.broadcast_to(ur, pos_i.shape)[sel], C('#2A0A0A'), 0.0)
    rr = np.sqrt(np.linspace(0, 1, max(6, int(0.18 * cs * R / step)), dtype=F))[:, None] * 0.18 * cs
    fl = (rr[..., None] * ur + (zl0 + 0.55 * hgt) * a) * R
    add(fl, np.broadcast_to(a, fl.shape), C('#3A1A10'), 0.0)
    # dried stamens: short bristles up from the floor
    for i in range(int(70 * cs + 10)):
        rad = r_.uniform(0.0, 0.16) * cs
        th = r_.uniform(0, 2 * np.pi)
        base = (rad * (np.cos(th) * e1 + np.sin(th) * e2) + (zl0 + 0.55 * hgt) * a) * R
        dirv = rm_unit(a * r_.uniform(0.6, 1.0) + (np.cos(th) * e1 + np.sin(th) * e2) * r_.uniform(0.2, 0.7))
        ln = r_.uniform(0.05, 0.11) * cs * R
        tt = np.linspace(0, 1, max(3, int(ln / step)), dtype=F)[:, None]
        add(base + tt * ln * dirv, np.broadcast_to(rm_unit(dirv * 0.3 + a), (len(tt), 3)),
            C('#8A6A3C') * r_.uniform(0.7, 1.15), 0.1)
    # the sepals
    g1 = 0.80 * flare
    L_sep = 0.20 * cs
    nsl = max(10, int(L_sep * 1.25 * R / step))
    a0 = r_.uniform(0, 2 * np.pi)
    for i in range(n):
        ai = a0 + 2 * np.pi * i / n + r_.normal(0, 0.06)
        u_r = np.cos(ai) * e1 + np.sin(ai) * e2
        u_t = -np.sin(ai) * e1 + np.cos(ai) * e2
        sv = np.linspace(0, 1, nsl, dtype=F)
        gam = g0 + g1 * sv ** 1.5 * r_.uniform(0.8, 1.2)
        D = np.cos(gam)[:, None] * a + np.sin(gam)[:, None] * u_r
        Cl = np.cumsum(D, 0) * (L_sep / nsl)
        Cl = Cl - Cl[0] + (rfun(1.0) * u_r + (zl0 + hgt) * a)
        w0 = 0.80 * np.pi * rfun(1.0) / n
        wv = w0 * (1 - sv) ** 1.1 + 0.004
        nw = max(5, int(2 * w0 * R / step))
        om = np.linspace(-1, 1, nw, dtype=F)
        pos = (Cl[:, None, :] + (wv[:, None] * om[None, :])[..., None] * u_t) * R
        cup = (0.012 * cs * (1 - om ** 2))[None, :, None] * np.cross(u_t, D)[:, None, :] * R
        pos = pos - cup
        nout = np.cross(u_t, D)
        nout = nout / np.linalg.norm(nout, axis=-1, keepdims=True)
        tilt = (om[None, :, None] * 0.45) * u_t
        no = nout[:, None, :] + tilt
        no /= np.linalg.norm(no, axis=-1, keepdims=True)
        dry = rm_ss(0.35, 1.0, sv)[:, None, None]
        alb = (c_base * 0.9 * (1 - dry) + c_tip * dry) * np.ones((1, nw, 1), F)
        add(pos, no, alb.astype(F), 0.45)
        add(pos - nout[:, None, :] * 0.024 * cs * R, -no, (alb * 0.55).astype(F), 0.2)
    P = np.concatenate(P)
    return P, np.concatenate(Nn), np.concatenate(A), np.concatenate(G)


def rm_splat(P, Nn, A, G, sl, cx, cy, q, zbuf, nbuf, abuf, gbuf, x0, y0):
    """Splat points (card px rel. a centre) into window buffers, keeping the nearest to the camera."""
    hq, wq = zbuf.shape
    ji = np.floor((P[:, 0] + cx - x0) * q).astype(np.int64)
    ii = np.floor((P[:, 1] + cy - y0) * q).astype(np.int64)
    ok = (ji >= 0) & (ji < wq) & (ii >= 0) & (ii < hq)
    ji, ii, z = ji[ok], ii[ok], P[ok, 2]
    idx = ii * wq + ji
    zf = zbuf.reshape(-1)
    zmax = np.full(zf.shape, -1e9, F)
    np.maximum.at(zmax, idx, z)
    win = (z >= zmax[idx] - 1e-4) & (z > zf[idx])
    idx, sel = idx[win], np.where(ok)[0][win]
    zf[idx] = P[sel, 2]
    nbuf.reshape(-1, 3)[idx] = Nn[sel]
    abuf.reshape(-1, 3)[idx] = A[sel]
    gbuf.reshape(-1)[idx] = G[sel]
    hit = np.zeros(zf.shape, F)
    hit[idx] = 1.0
    return hit.reshape(hq, wq)


def rm_body(lay, fr, cx, cy, oid, crown=1.0, flare=1.0, hole=None, gloss=1.0, nsep=6, spec=0.34, g0=0.26):
    """A whole pomegranate (optionally with its rind torn open). The rind is worked only where the fruit is."""
    R, q = fr.R, lay.q
    hs = R * 1.55 + 4
    sl, X, Y = lay.box(cx - hs, cy - hs, cx + hs, cy + hs)
    x0, y0 = sl[1].start / q, lay.y0 + sl[0].start / q
    xr, yr = X - cx, Y - cy
    del X, Y
    beta = np.arctan2(yr, xr)
    bs = np.linspace(-np.pi, np.pi, 721, dtype=F)
    dsil = np.stack([np.cos(bs), np.sin(bs), np.zeros_like(bs)], -1)
    Rs = R * (1 + np.interp(beta, bs, fr.delta(dsil))).astype(F)
    rho = np.hypot(xr, yr) / Rs
    cov = np.clip((1 - rho) * Rs * q + 0.5, 0, 1).astype(F)
    sel = rho < 1 + 1.5 / (R * q)
    ii, jj = np.nonzero(sel)
    rr = np.minimum(rho[sel], 0.9995)
    dz = np.sqrt(1 - rr * rr)
    d = np.stack([xr[sel] / Rs[sel], yr[sel] / Rs[sel], dz], -1)
    d /= np.linalg.norm(d, axis=-1, keepdims=True)
    del beta, rr
    dl = fr.delta(d)
    zrel1 = R * (1 + dl) * d[:, 2]
    disp1 = R * dl + 0.14 * (rm_noise3(d, 13.0, fr.seed + 6, 2) - 0.5) + 0.05 * (rm_noise3(d, 45.0, fr.seed + 7, 1) - 0.5)
    shp = rho.shape
    disp = np.zeros(shp, F)
    disp[ii, jj] = disp1
    gx, gy = rm_grad(disp, q)
    del disp
    N1 = d + np.stack([-gx[ii, jj] * dz, -gy[ii, jj] * dz, np.zeros_like(dz)], -1)
    N1 /= np.linalg.norm(N1, axis=-1, keepdims=True)
    del gx, gy
    alb1 = fr.albedo(d)
    glo1 = np.full(dz.shape, gloss, F)
    out = {}
    if hole is not None:
        h = rm_unit(hole['dir'])
        h1 = rm_unit(np.cross(h, np.array([0.0, 1.0, 0.0], F)))
        h2 = np.cross(h, h1)
        cg = np.clip(rm_dot(d, h), -1, 1)
        g = np.arccos(cg)
        ps = np.arctan2(rm_dot(d, h2), rm_dot(d, h1))
        tb = hole['ang'] * (1 + 0.55 * (rm_circle_noise(ps, 1.6, fr.seed + 30) - 0.5)
                            + 0.22 * (rm_circle_noise(ps, 5.0, fr.seed + 31) - 0.5))
        band = 0.11
        holem = g < tb
        wall = holem & (g > tb - band)
        bed = holem & ~wall
        th_ = np.clip((tb - g) / band, 0, 1)                 # 0 at the outer lip, 1 at the bed
        tw = h[None, :] - cg[:, None] * d
        tw /= np.maximum(np.linalg.norm(tw, axis=-1, keepdims=True), 1e-6)
        nw = tw * 0.75 + d * 0.65
        nw /= np.linalg.norm(nw, axis=-1, keepdims=True)
        N1 = np.where(wall[:, None], nw, N1)
        k = (0.45 * rm_ss(0.25, 0.0, th_))[:, None]
        pith = C('#F2E5CB') * (1 - k) + C('#E2A08C') * k
        pith = pith * (0.94 + 0.10 * rm_noise3(d, 30.0, fr.seed + 33, 2))[:, None]
        alb1 = np.where(wall[:, None], pith, alb1)
        alb1 = np.where(bed[:, None], C('#3A0610'), alb1)
        glo1 = np.where(holem, F(0.15), glo1)
        zrel1 = np.where(wall, zrel1 - 0.12 * R * th_, zrel1)
        zrel1 = np.where(bed, zrel1 - 0.12 * R, zrel1)
        hm = np.zeros(shp, F)
        hm[ii, jj] = holem
        bm = np.zeros(shp, F)
        bm[ii, jj] = bed
        # the rim shades the arils on the side the light comes from
        ds = 0.12 * R / RM_TANE * q
        M_ = np.float32([[1, 0, -ds * AWAY[0]], [0, 1, -ds * AWAY[1]]])
        hm_s = cv2.warpAffine(hm, M_, (shp[1], shp[0]), flags=cv2.INTER_LINEAR, borderValue=0)
        shade = blur(np.clip(hm - hm_s, 0, 1), 1.2 * q) * 0.62
        out = dict(bed=(sl, blur(bm, 0.4 * q)), shade=(sl, shade))
    zbuf = np.full(shp, -1e9, F)
    zbuf[ii, jj] = zrel1
    nbuf = np.zeros(shp + (3,), F)
    nbuf[..., 2] = 1
    nbuf[ii, jj] = N1
    abuf = np.zeros(shp + (3,), F)
    abuf[ii, jj] = alb1
    gbuf = np.zeros(shp, F)
    gbuf[ii, jj] = glo1
    del N1, alb1, glo1, d, dz, zrel1
    if crown:
        P, Nn, A_, G = rm_crown(fr, cx, cy, q, cs=crown, flare=flare, n=nsep, seed=fr.seed + 50, g0=g0,
                                zl0=0.86 + 0.62 * fr.stretch)
        hit = rm_splat(P, Nn, A_, G, sl, cx, cy, q, zbuf, nbuf, abuf, gbuf, x0, y0)
        cov = np.maximum(cov, hit)
    zbuf = np.where(zbuf < -1e8, 0, zbuf)
    col = rm_lit(nbuf, abuf, kd=0.92, wrap=0.22, amb=0.25, bounce=0.20, spec=spec, win=(0.27, 0.36), soft=0.75,
                 sheen=0.12, spow=8, gloss=gbuf)
    zb = lay.surface(cx, cy)
    lay.put(sl, col, cov, zb + 0.965 * R + zbuf, oid)
    out['z0'] = zb + 0.965 * R
    return out


def rm_fill(lay, cx, cy, R, seed, oid, region, shade=None, zfun=None, size=13.0, avoid=None):
    """Pack arils into a region (layer slice, mask) round (cx, cy): a jittered hexagonal packing, long axes pointing
    to the centre, every one its own size, colour and tilt."""
    sl, m = region
    r = rng(seed)
    q = lay.q
    sp = size * 0.70
    pts = []
    rows = int(2.2 * R / (sp * 0.866)) + 2
    for iy in range(-rows, rows + 1):
        for ix in range(-rows, rows + 1):
            x = cx + (ix + 0.5 * (iy % 2)) * sp + r.normal(0, 0.18 * sp)
            y = cy + iy * sp * 0.866 + r.normal(0, 0.18 * sp)
            i = int((y - lay.y0) * q) - sl[0].start
            j = int(x * q) - sl[1].start
            if 0 <= i < m.shape[0] and 0 <= j < m.shape[1] and m[i, j] > 0.5:
                if avoid is not None and avoid[i, j] < 1.0:
                    continue
                pts.append((x, y))
    order = r.permutation(len(pts))
    for k in order:
        x, y = pts[k]
        ang = np.arctan2(y - cy, x - cx) + r.normal(0, 0.45)
        L = size * r.uniform(0.88, 1.12)
        z0 = zfun(x, y) if zfun else lay.surface(x, y)
        rm_aril(lay, x, y, L, L * r.uniform(0.68, 0.80), ang, z0 + r.uniform(-1.0, 1.5), seed * 7 + int(k), oid,
                tint=r.uniform(-0.5, 0.5), bright=r.uniform(0.80, 1.10), clip=region, shade=shade)
    return len(pts)


def rm_half(lay, fr, cx, cy, oid, tilt=0.55, tdir=(0.64, 0.77), seed=0, size=14.0, nsep=6):
    """A pomegranate broken in half, lying on its dome with the broken face up (tipped a little toward tdir, so a
    crescent of the outside shows on the far side): a skin line and a band of white pith round the face, cream
    membranes parting the chambers, and the arils packed in them."""
    R, q = fr.R, lay.q
    r = rng(seed)
    tx, ty = rm_unit(tdir)
    f = np.array([np.sin(tilt) * tx, np.sin(tilt) * ty, np.cos(tilt)], F)
    g1 = rm_unit(np.cross(f, np.array([0.0, 0.0, 1.0], F)))
    g2 = rm_unit(np.cross(f, g1))
    hs = R * 1.06 + 4
    sl, X, Y = lay.box(cx - hs, cy - hs, cx + hs, cy + hs)
    xr, yr = X - cx, Y - cy
    del X, Y
    beta = np.arctan2(yr, xr)
    Re = R * (1 + 0.020 * (rm_circle_noise(beta, 2.5, seed + 1) - 0.5) + 0.012 * (rm_circle_noise(beta, 11.0, seed + 2) - 0.5))
    r2 = xr * xr + yr * yr
    ztop = np.sqrt(np.clip(Re * Re - r2, 0, None))
    zpl = -(xr * f[0] + yr * f[1]) / f[2]
    rf = np.sqrt(r2 + zpl * zpl)                              # distance from the centre within the face
    ext = ztop <= zpl
    cov = np.where(ext, np.clip((Re - np.sqrt(r2)) * q + 0.5, 0, 1), np.clip((Re - rf) * q * f[2] + 0.5, 0, 1)).astype(F)
    zb = lay.surface(cx, cy)
    zc = zb + 0.965 * R
    # the outside: the same rind as the whole fruits
    dz = ztop / Re
    d = np.dstack([xr / Re, yr / Re, dz])
    d /= np.linalg.norm(d, axis=2, keepdims=True)
    disp = 0.14 * (rm_noise3(d, 13.0, fr.seed + 6, 2) - 0.5)
    gx, gy = rm_grad(disp, q)
    Nx = d + np.dstack([-gx * dz, -gy * dz, np.zeros_like(gx)])
    Nx /= np.linalg.norm(Nx, axis=2, keepdims=True)
    col_x = rm_lit(Nx, fr.albedo(d), kd=0.92, wrap=0.22, amb=0.25, bounce=0.20, spec=0.34, win=(0.27, 0.36), soft=0.75,
                   sheen=0.12, spow=8)
    del d, disp, gx, gy, Nx
    # the face: skin line, pith, chambers
    bw = 0.068 * R
    skin = rm_ss(Re - 2.6, Re - 0.9, rf)
    pith_t = np.clip((Re - rf) / bw, 0, 1)
    tex = rm_noise3(np.dstack([xr / 9.0, yr / 9.0, zpl / 9.0]), 1.0, seed + 5, 3)
    pith = C('#F6E5C2') * (1 - 0.5 * rm_ss(0.45, 0.0, pith_t))[..., None] + C('#E9A88E') * (0.5 * rm_ss(0.45, 0.0, pith_t))[..., None]
    pith = pith * (0.93 + 0.12 * tex)[..., None]
    alb = pith * (1 - skin)[..., None] + RD * 0.8 * skin[..., None]
    inner = rm_ss(Re - bw + 0.6, Re - bw - 0.6, rf)          # the chambers inside the pith
    # membranes: septa from the central column out to the pith, wobbling; drawn in the face's own plane
    cen = np.array([r.normal(0, 0.05 * R), r.normal(0, 0.05 * R)], F)
    mem = np.zeros(xr.shape, np.uint8)
    ox, oy = sl[1].start, sl[0].start

    def scr(s1, s2):
        P3 = np.outer(s1, g1) + np.outer(s2, g2)
        xs = (P3[:, 0] + cx) * q - ox
        ys = (P3[:, 1] + cy - lay.y0) * q - oy
        return np.round(np.stack([xs, ys], 1) * 16).astype(np.int32)
    # an irregular network, not a wheel: walls set off from round the small core, wandering out to the pith, some
    # forking, and a few short cross walls between neighbours
    rmax = float(Re.max()) - bw * 0.6
    a0 = r.uniform(0, 2 * np.pi)
    walls = []
    for i in range(nsep):
        ai = a0 + 2 * np.pi * i / nsep + r.normal(0, 0.30)
        p_ = cen + r.uniform(0.06, 0.20) * R * np.array([np.cos(ai), np.sin(ai)], F)
        hd = ai + r.normal(0, 0.35)
        curv = r.normal(0, 0.006)
        path = [p_.copy()]
        k = 0
        while np.hypot(*p_) < rmax and k < 400:
            hd += curv * 2.0 + (rm_noise1(k * 0.11 + i * 7.7, seed + 7) - 0.5) * 0.22
            p_ = p_ + 2.0 * np.array([np.cos(hd), np.sin(hd)], F)
            path.append(p_.copy())
            k += 1
        path = np.array(path)
        walls.append(path)
        th_w = r.uniform(0.6, 0.9)
        cv2.polylines(mem, [scr(path[:, 0], path[:, 1])], False, 255, max(1, int(round(th_w * q))), cv2.LINE_AA, 4)
        if r.random() < 0.5 and len(path) > 12:
            k0 = int(r.integers(len(path) // 3, len(path) * 2 // 3))
            hb = hd + r.choice([-1, 1]) * r.uniform(0.5, 0.9)
            q_ = path[k0].copy()
            br = [q_.copy()]
            for kk in range(int(r.integers(6, 16))):
                hb += (r.random() - 0.5) * 0.3
                q_ = q_ + 2.0 * np.array([np.cos(hb), np.sin(hb)], F)
                if np.hypot(*q_) > rmax:
                    break
                br.append(q_.copy())
            br = np.array(br)
            cv2.polylines(mem, [scr(br[:, 0], br[:, 1])], False, 255, max(1, int(round(1.1 * q))), cv2.LINE_AA, 4)
    for i in range(2):                                         # cross walls
        wa, wb = walls[i * 2 % nsep], walls[(i * 2 + 1) % nsep]
        fa = r.uniform(0.35, 0.7)
        pa, pb = wa[int(fa * (len(wa) - 1))], wb[int(fa * (len(wb) - 1))]
        mid = (pa + pb) / 2 + r.normal(0, 0.05 * R, 2)
        cc = rm_bez(pa, mid, pb, 16)
        cv2.polylines(mem, [scr(cc[:, 0], cc[:, 1])], False, 255, max(1, int(round(1.0 * q))), cv2.LINE_AA, 4)
    ang = np.linspace(0, 2 * np.pi, 40, endpoint=False)
    rr_ = 0.075 * R * (1 + 0.5 * (rm_circle_noise(ang, 2.0, seed + 9) - 0.5))
    cv2.fillPoly(mem, [scr(cen[0] + rr_ * np.cos(ang), cen[1] + rr_ * np.sin(ang))], 255, cv2.LINE_AA, 4)
    memf = np.clip(mem.astype(F) / 255 * 1.25, 0, 1) * inner * (0.75 + 0.5 * rm_noise3(np.dstack([xr / 6.0, yr / 6.0, zpl / 6.0]), 1.0, seed + 15, 2))
    memf = np.clip(memf, 0, 1)
    dist = cv2.distanceTransform((mem < 128).astype(np.uint8), cv2.DIST_L2, 5).astype(F) / q
    memc = C('#F8DD92') * (0.95 + 0.12 * tex)[..., None]
    alb = alb * (1 - inner[..., None]) + C('#2C040B') * inner[..., None]
    alb = alb * (1 - memf[..., None]) + memc * memf[..., None]
    zf = zpl - 2.0 * inner + 0.8 * memf
    gx, gy = rm_grad(zf + 0.5 * tex, q)
    Nf = np.dstack([-gx, -gy, np.ones_like(gx)]) * 0.3 + f * 0.7
    Nf /= np.linalg.norm(Nf, axis=2, keepdims=True)
    col_f = rm_lit(Nf, alb, kd=0.70, wrap=0.3, amb=0.42, bounce=0.06, spec=0.12, sheen=0.14,
                   spow=20, gloss=(memf * 0.8 + (1 - inner) * 0.4))
    col = np.where(ext[..., None], col_x, col_f)
    z = zc + np.where(ext, ztop, zf)
    lay.put(sl, col, cov, z, oid)
    # the arils, packed in the chambers and kept off the membranes
    region = (sl, (inner * (1 - memf) * (~ext)).astype(F))
    zfun = lambda x, y: zc - ((x - cx) * f[0] + (y - cy) * f[1]) / f[2] - 2.5
    n = rm_fill(lay, cx, cy, R, seed + 11, oid, region, zfun=zfun, size=size, avoid=dist)
    # a thin film of membrane over the arils along the septa
    zz = lay.under(sl)
    film = rm_ss(4.0, 1.2, dist) * inner * (~ext) * (0.25 + 0.5 * rm_noise3(np.dstack([xr / 4.0, yr / 4.0, zpl / 4.0]), 1.0, seed + 13, 2))
    lay.put(sl, np.zeros(xr.shape + (3,), F) + C('#F3DCA4') * 0.92, (film * 0.8).astype(F), zz, oid)
    return n


def rm_polyframe(X, Y, pts):
    """For every pixel: distance to a polyline, its side, the fraction along it, and the local unit tangent."""
    P = np.asarray(pts, F)
    seg = P[1:] - P[:-1]
    ln = np.hypot(seg[:, 0], seg[:, 1]) + 1e-6
    cum = np.concatenate([[0.0], np.cumsum(ln)])
    best = np.full(X.shape, 1e12, F)
    s = np.zeros(X.shape, F)
    sg = np.zeros(X.shape, F)
    tx = np.zeros(X.shape, F)
    ty = np.zeros(X.shape, F)
    for i in range(len(seg)):
        ax, ay = P[i]
        bx, by = seg[i]
        t = np.clip(((X - ax) * bx + (Y - ay) * by) / (ln[i] ** 2), 0, 1)
        qx, qy = ax + t * bx - X, ay + t * by - Y
        d2 = qx * qx + qy * qy
        m = d2 < best
        best = np.where(m, d2, best)
        s = np.where(m, (cum[i] + t * ln[i]) / cum[-1], s)
        sg = np.where(m, np.sign(bx * (Y - ay) - by * (X - ax)), sg)
        tx = np.where(m, bx / ln[i], tx)
        ty = np.where(m, by / ln[i], ty)
    return np.sqrt(best), s, sg, tx, ty


def rm_bez(p0, c, p1, n=28):
    t = np.linspace(0, 1, n, dtype=F)[:, None]
    p0, c, p1 = (np.asarray(v, F) for v in (p0, c, p1))
    return (1 - t) ** 2 * p0 + 2 * (1 - t) * t * c + t * t * p1


LF_G0, LF_G1, LF_MID = C('#1C4822'), C('#467E34'), C('#A4BE72')
LF_Y0, LF_Y1, LF_YMID = C('#A8341E'), C('#6E7A2E'), C('#D49A6A')


def rm_leaf(lay, p0, p1, bend, width, seed, oid, kind='green', lift=1.0, arch=2.2):
    """A glossy, narrow pomegranate leaf from its stalk end p0 to its tip p1, its midrib bowed by `bend` (fraction of
    its length): folded a little along the midrib, edges rolled down, fine veins; it drapes over what is under it."""
    q = lay.q
    p0, p1 = np.asarray(p0, F), np.asarray(p1, F)
    L = float(np.linalg.norm(p1 - p0))
    td = (p1 - p0) / L
    nv = np.array([-td[1], td[0]], F)
    pts = rm_bez(p0, (p0 + p1) / 2 + nv * bend * L, p1)
    pad = width * 0.7 + 2
    win = lay.box(pts[:, 0].min() - pad, pts[:, 1].min() - pad, pts[:, 0].max() + pad, pts[:, 1].max() + pad)
    if win is None:
        return
    sl, X, Y = win
    dist, s, sg, tx, ty = rm_polyframe(X, Y, pts)
    w = 0.5 * width * np.clip(s, 0, 1) ** 0.55 * np.clip(1 - s, 0, 1) ** 0.85 / 0.391
    cov = np.clip((w - dist) * q + 0.5, 0, 1) * (s > 0.001) * (s < 0.999)
    if cov.max() <= 0:
        return
    r = rng(seed)
    tt = sg * dist
    wn = np.clip(tt / np.maximum(w, 0.5), -1.2, 1.2)
    zu = blur(lay.under(sl), 2.0 * q)
    z = zu + lift + arch * np.sin(np.pi * np.clip(s, 0, 1)) - 0.30 * w * wn * wn
    z -= 0.45 * np.exp(-(tt / 0.9) ** 2)
    ph = (s * L - np.abs(tt) * 1.15) / 7.0
    vein = np.exp(-((np.mod(ph, 1.0) - 0.5) / 0.10) ** 2) * (np.abs(wn) < 0.85)
    z -= 0.14 * vein
    gx, gy = rm_grad(z, q)
    N = rm_nrm(gx, gy)
    nz_ = rm_noise3(np.dstack([X / 7.0, Y / 7.0, np.full_like(X, seed * 0.37)]), 1.0, seed, 2)
    if kind == 'young':
        k = rm_ss(0.0, 0.9, s)[..., None]
        alb = LF_Y1 * (1 - k) + LF_Y0 * k
        mid = LF_YMID
    else:
        k = (0.25 + 0.35 * s + 0.35 * nz_)[..., None] * r.uniform(0.7, 1.2)
        alb = LF_G0 * (1 - k) + LF_G1 * k
        mid = LF_MID
    alb = alb * (1 - 0.10 * vein)[..., None]
    km = (np.exp(-(tt / 0.8) ** 2) * 0.55 * (1 - 0.5 * s))[..., None]
    alb = alb * (1 - km) + mid * km
    col = rm_lit(N, alb, kd=0.80, wrap=0.12, amb=0.28, bounce=0.06, spec=0.65, win=(0.16, 0.22), soft=0.55, sheen=0.14,
                 spow=30, specc=(0.92, 0.97, 1.0))
    lay.put(sl, col, cov.astype(F), z, oid)


def rm_stem(lay, pts, width, seed, oid, col=('#5E3622', '#46502A'), lift=0.6, taper=0.35):
    """A twig or leaf stalk: a little round stem along a polyline."""
    q = lay.q
    pts = np.asarray(pts, F)
    pad = width + 2
    win = lay.box(pts[:, 0].min() - pad, pts[:, 1].min() - pad, pts[:, 0].max() + pad, pts[:, 1].max() + pad)
    if win is None:
        return
    sl, X, Y = win
    dist, s, sg, tx, ty = rm_polyframe(X, Y, pts)
    w = 0.5 * width * (1 - taper * s)
    cov = np.clip((w - dist) * q + 0.5, 0, 1)
    nn = np.clip(sg * dist / np.maximum(w, 0.3), -1, 1)
    nzz = np.sqrt(np.clip(1 - nn * nn, 0, 1))
    N = np.dstack([-ty * nn, tx * nn, nzz])
    N /= np.linalg.norm(N, axis=2, keepdims=True)
    zu = blur(lay.under(sl), 2.0 * q)
    z = zu + lift + w * nzz
    k = (rm_noise1(s * 6.0, seed) * 0.6 + 0.2)[..., None]
    alb = C(col[0]) * (1 - k) + C(col[1]) * k
    c_ = rm_lit(N, alb, kd=0.78, wrap=0.2, amb=0.32, spec=0.25, win=(0.12, 0.18), soft=0.6)
    lay.put(sl, c_, cov.astype(F), z, oid)


PT_RED, PT_ORA, PT_DEEP, PT_GLOW = C('#D62417'), C('#EC4220'), C('#900E0B'), C('#FF401A')
SP_COL = C('#D2441E')


def rm_flower(lay, cx, cy, Rb, rot, seed, oid, n=6):
    """A pomegranate blossom seen from above: thick waxy sepals between crinkled scarlet petals that overlap like a
    pinwheel and let the light through, and a mass of golden stamens."""
    q = lay.q
    r = rng(seed)
    sl, X, Y = lay.box(cx - 1.2 * Rb, cy - 1.2 * Rb, cx + 1.2 * Rb, cy + 1.2 * Rb)
    xr, yr = X - cx, Y - cy
    rho = np.hypot(xr, yr)
    beta = np.arctan2(yr, xr)
    rn = rho / Rb
    zb = lay.surface(cx, cy)
    shp = X.shape
    Z = np.full(shp, -1e9, F)
    ALB = np.zeros(shp + (3,), F)
    KIND = np.zeros(shp, np.int8)
    THIN = np.zeros(shp, F)
    for i in range(n):                                        # sepals, under the petals
        bs = rot + np.pi / n + 2 * np.pi * i / n + r.normal(0, 0.05)
        u = xr * np.cos(bs) + yr * np.sin(bs)
        v = -xr * np.sin(bs) + yr * np.cos(bs)
        u0, u1 = 0.30 * Rb, Rb * r.uniform(1.00, 1.10)
        t = np.clip((u - u0) / (u1 - u0), 0, 1)
        hw = 0.21 * Rb * (1 - t) ** 0.85
        m = (u > u0 * 0.8) & (u < u1) & (np.abs(v) < hw)
        zs = zb + 0.03 * Rb + 0.12 * Rb * t + 0.06 * Rb * np.sqrt(np.clip(1 - (v / np.maximum(hw, 1e-3)) ** 2, 0, 1))
        up = m & (zs > Z)
        Z[up] = zs[up]
        KIND[up] = 1
        ALB[up] = SP_COL * r.uniform(0.9, 1.08)
    for i in range(n):                                        # petals
        bp = rot + 2 * np.pi * i / n + r.normal(0, 0.07)
        db = np.mod(beta - bp + np.pi, 2 * np.pi) - np.pi
        Dmax = np.pi / n * 1.38
        D = Dmax * np.clip(rn / 0.9, 0.22, 1) ** 0.45
        ruf = rm_noise1(beta * Rb * 0.26 + i * 100.0, seed + i) - 0.5
        edge = Rb * (0.74 + 0.18 * np.clip(np.cos(np.clip(db / Dmax, -1, 1) * np.pi / 2), 0, 1) ** 0.5) * (1 + 0.12 * ruf) * r.uniform(0.94, 1.04)
        m = (np.abs(db) < D) & (rho < edge) & (rho > 0.06 * Rb)
        P3 = np.dstack([rho / 6.0, db * rho / 2.4, np.full(shp, i * 5.3, F)])
        cr = 4.2 * (rm_noise3(P3, 1.0, seed + 20 + i, 2) - 0.5)
        P3 = np.dstack([rho / 10.0, db * rho / 10.0, np.full(shp, i * 2.1, F)])
        cr += 3.4 * (rm_noise3(P3, 1.0, seed + 40 + i, 2) - 0.5)
        zp = zb + 0.16 * Rb + 0.24 * Rb * rn ** 1.2 + 2.2 * db / Dmax + cr * (0.35 + 0.65 * rn)
        up = m & (zp > Z)
        Z[up] = zp[up]
        KIND[up] = 2
        k = rm_ss(0.15, 0.55, rn)[..., None]
        pc = PT_DEEP * (1 - k) + PT_RED * k
        k2 = (rm_ss(0.6, 1.0, rho / edge) * 0.55)[..., None]
        pc = pc * (1 - k2) + PT_ORA * k2
        ALB[up] = (pc * r.uniform(0.95, 1.05) * (1 + 0.10 * np.clip(cr / 3.0, -1, 1))[..., None])[up]
        THIN[up] = (0.35 + 0.65 * rm_ss(0.4, 1.0, rho / edge))[up]
    # filaments and anthers
    fil = np.zeros(shp, np.uint8)
    pts = []
    for k_ in range(150):
        ra = Rb * (0.05 + 0.25 * np.sqrt(r.random()))
        ba = r.uniform(0, 2 * np.pi)
        pts.append((cx + ra * np.cos(ba), cy + ra * np.sin(ba), r.uniform(1.1, 1.7), r.uniform(0, 3.0)))
        x1, y1 = (cx + ra * np.cos(ba) - sl[1].start / q) * q, (cy + ra * np.sin(ba) - lay.y0 - sl[0].start / q) * q
        x0_, y0_ = (cx - sl[1].start / q) * q, (cy - lay.y0 - sl[0].start / q) * q
        cv2.line(fil, (int(x0_ * 16 + 0.5 * (x1 - x0_) * 16), int(y0_ * 16 + 0.5 * (y1 - y0_) * 16)), (int(x1 * 16), int(y1 * 16)),
                 255, max(1, int(0.7 * q)), cv2.LINE_AA, 4)
    zf = zb + 0.30 * Rb
    fm = (fil > 100) & (zf > Z)
    Z[fm] = zf
    KIND[fm] = 4
    ALB[fm] = C('#E0702A')
    for (ax, ay, ra, dzz) in pts:
        dd = np.hypot(X - ax, Y - ay)
        hh = zb + 0.33 * Rb + dzz + np.sqrt(np.clip(ra * ra - dd * dd, 0, None))
        m = (dd < ra) & (hh > Z)
        Z[m] = hh[m]
        KIND[m] = 3
        ALB[m] = C('#F0C23A') * r.uniform(0.8, 1.1)
    has = KIND > 0
    Zg = np.where(has, Z, zb)
    gx, gy = rm_grad(Zg, q)
    N = rm_nrm(gx, gy)
    dif = np.clip(rm_dot(N, RM_L), 0, 1)
    col = rm_lit(N, ALB, kd=0.88, wrap=0.30, amb=0.26, bounce=0.10, sheen=0.07, spow=6)
    col_s = rm_lit(N, ALB, kd=0.78, wrap=0.2, amb=0.34, spec=0.32, win=(0.14, 0.2), soft=0.6)
    col = np.where((KIND == 1)[..., None], col_s, col)
    col = col + ((KIND == 2) * THIN * (1 - dif) * 0.30)[..., None] * PT_GLOW
    # the petals' folds and their edges over one another shade what lies under them
    aof = 1 - 0.50 * np.clip((blur(Zg, 1.2 * q) - Zg) / 2.5, 0, 1) - 0.30 * np.clip((blur(Zg, 4.0 * q) - Zg) / 7.0, 0, 1)
    col = col * np.clip(aof, 0.3, 1)[..., None]
    cov = has.astype(F)
    lay.put(sl, col, cov, Zg, oid)


# ------------------------------------------------------------------ shadows and contact shade over the whole scene
def rm_shadows(h_all, id_all, h_bg, id_bg, h_obj, k=0.52):
    """March toward the light over the scene's height for soft cast shadows (the penumbra widens with distance; a
    thing does not shade itself), and darken what lies low beside taller things. Worked out twice: for the cloth and
    the tray under everything (h_bg), and for the things themselves (h_obj: their own height, even at their edges),
    so a thing's antialiased edge composites cleanly over its shaded ground. Returns both shade factors."""
    hh, ww = h_all.shape
    ux, uy = RM_L[0] / np.hypot(RM_L[0], RM_L[1]), RM_L[1] / np.hypot(RM_L[0], RM_L[1])
    dmax = float(h_all.max()) / RM_TANE * 1.05
    idf = id_all.astype(F)
    sh_b = np.zeros_like(h_all)
    sh_o = np.zeros_like(h_all)
    for t in np.geomspace(0.8, max(2.0, dmax), 40):
        M_ = np.float32([[1, 0, -t * ux], [0, 1, -t * uy]])
        Hd = cv2.warpAffine(h_all, M_, (ww, hh), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE) - t * RM_TANE
        Id = cv2.warpAffine(idf, M_, (ww, hh), flags=cv2.INTER_NEAREST, borderMode=cv2.BORDER_REPLICATE)
        soft = 0.8 + 0.10 * t
        sb = 0.5 + 0.085 * t
        sh_b = np.maximum(sh_b, blur(np.clip((Hd - h_bg) / soft, 0, 1) * (Id != id_bg), sb))
        sh_o = np.maximum(sh_o, blur(np.clip((Hd - h_obj) / soft, 0, 1) * (Id != idf), sb))
    ao_b = np.ones_like(h_all)
    ao_o = np.ones_like(h_all)
    low = rm_ss(36.0, 14.0, h_obj)                               # only low things (arils, leaves) take contact shade
    for s_, kk, sc in ((2.5, 0.26, 6.0), (8.0, 0.30, 14.0), (22.0, 0.20, 36.0)):
        bl = blur(h_all, s_)
        ao_b *= 1 - kk * np.clip((bl - h_bg) / sc, 0, 1)
        ao_o *= 1 - kk * np.clip((bl - h_obj) / sc, 0, 1) * low
    return (1 - k * sh_b) * ao_b, (1 - k * sh_o) * ao_o


def rm_tint(f):
    """Shade factor to colour: shadows a touch warmer (light thrown back by the straw and the linen)."""
    return f[..., None] * np.array([1.0, 0.99, 0.98], F) ** (1 - f)[..., None]


# ------------------------------------------------------------------ the picture
LY0 = 820                                             # the band of the card the things are worked in


def rm_sprig(lay, p0, p1, bend, leaves, seed, oid, stem_w=3.0):
    """A twig with leaves along it. leaves: (fraction along, side, length, width, kind)."""
    p0, p1 = np.asarray(p0, F), np.asarray(p1, F)
    L = float(np.linalg.norm(p1 - p0))
    td = (p1 - p0) / L
    nv = np.array([-td[1], td[0]], F)
    pts = rm_bez(p0, (p0 + p1) / 2 + nv * bend * L, p1, 24)
    r = rng(seed)
    seg = np.diff(pts, axis=0)
    cum = np.concatenate([[0.0], np.cumsum(np.hypot(seg[:, 0], seg[:, 1]))])
    for k, (fr_, side, ln, wd, kind) in enumerate(leaves):
        sv = fr_ * cum[-1]
        i = int(np.clip(np.searchsorted(cum, sv) - 1, 0, len(seg) - 1))
        P = pts[i] + seg[i] * (sv - cum[i]) / max(np.hypot(*seg[i]), 1e-6)
        ta = np.arctan2(seg[i][1], seg[i][0]) + side * r.uniform(0.55, 0.95)
        tip = P + ln * np.array([np.cos(ta), np.sin(ta)], F)
        st = P + 5.0 * np.array([np.cos(ta), np.sin(ta)], F)
        rm_stem(lay, [P, st], 2.0, seed + 40 + k, oid)
        rm_leaf(lay, st, tip, side * r.uniform(0.04, 0.14), wd, seed + k, oid, kind)
    rm_stem(lay, pts, stem_w, seed + 90, oid)
    return pts


def rm_scene(lay, seed):
    """Lay everything on the tray, back to front."""
    oid = [2]

    def nid():
        oid[0] += 1
        return oid[0]
    G, Y_ = 'green', 'young'
    # sprigs and leaves tucked under the fruit
    rm_sprig(lay, (452, 1262), (420, 1070), 0.10, [(0.30, -1, 58, 21, G), (0.32, 1, 54, 20, G), (0.60, -1, 56, 20, G),
                                                    (0.62, 1, 52, 19, Y_), (0.92, -1, 44, 17, Y_), (0.95, 1, 40, 16, Y_)],
             seed + 100, nid(), stem_w=3.4)
    rm_sprig(lay, (626, 1338), (836, 1262), -0.12, [(0.35, 1, 60, 22, G), (0.38, -1, 56, 21, G), (0.66, 1, 56, 21, G),
                                                     (0.70, -1, 50, 19, G), (0.95, 1, 44, 17, Y_)], seed + 110, nid(), stem_w=3.4)
    for i, (p0, p1, b, w, kd) in enumerate([((120, 1282), (58, 1226), 0.10, 20, G), ((136, 1290), (74, 1336), -0.10, 19, G),
                                            ((850, 1560), (788, 1612), 0.10, 21, G), ((298, 1548), (272, 1466), 0.10, 19, G),
                                            ((304, 1552), (346, 1478), -0.10, 18, Y_)]):
        rm_leaf(lay, p0, p1, b, w, seed + 130 + i, nid(), kd)
    # the fruit
    half = Fruit(92, (0.0, 0.0, 1.0), seed + 1, blush=0.3)
    rm_half(lay, half, 318, 1192, nid(), seed=seed + 2, size=14.5)
    f1 = Fruit(104, (-0.45, -0.35, 0.82), seed + 3, blush=0.40, tone=0.15)
    rm_body(lay, f1, 538, 1240, nid())
    f3 = Fruit(96, (-0.55, 0.55, 0.45), seed + 4, blush=0.65, tone=0.35)
    rm_body(lay, f3, 178, 1445, nid())
    f2 = Fruit(100, (0.2, -0.85, 0.45), seed + 5, blush=0.30, tone=-0.30)
    rm_body(lay, f2, 702, 1425, nid())
    f5 = Fruit(92, (0.1, -0.3, 0.95), seed + 11, blush=0.5, tone=0.0)
    rm_body(lay, f5, 575, 1628, nid())
    ft = Fruit(96, (0.40, 0.75, 0.25), seed + 6, blush=0.45, tone=-0.1)
    tid = nid()
    hd = rm_unit((-0.25, -0.15, 0.95))
    o = rm_body(lay, ft, 418, 1430, tid, hole=dict(dir=hd, ang=0.60))
    rm_fill(lay, 418 + hd[0] * 86, 1430 + hd[1] * 86, 70, seed + 7, tid, o['bed'], shade=o['shade'],
            zfun=lambda x, y: o['z0'] + 96 * 0.78 - 0.12 * 96, size=14.5)
    # blossoms
    rm_flower(lay, 448, 1086, 48, 0.3, seed + 8, nid(), n=6)
    rm_flower(lay, 128, 1262, 40, -0.2, seed + 9, nid(), n=5)
    # a flowering sprig lying across the rim onto the cloth
    rm_sprig(lay, (818, 1068), (686, 926), -0.10, [(0.22, 1, 54, 20, G), (0.25, -1, 50, 19, G), (0.52, 1, 56, 20, G),
                                                    (0.55, -1, 48, 18, Y_), (0.80, 1, 40, 16, Y_)], seed + 140, nid(), stem_w=3.0)
    rm_flower(lay, 672, 914, 45, 1.1, seed + 12, nid(), n=7)
    # a bud with two leaves fallen on the cloth at the left
    bid = nid()
    rm_leaf(lay, (196, 962), (128, 930), 0.12, 18, seed + 150, bid, 'green')
    rm_leaf(lay, (200, 966), (236, 912), -0.12, 16, seed + 151, bid, 'green')
    rm_stem(lay, [(214, 978), (204, 970), (192, 958)], 2.6, seed + 152, bid)
    bud = Fruit(13.0, (-0.66, -0.60, 0.30), seed + 12, stretch=0.40, pal=(C('#D23A1C'), C('#9E1E10'), C('#EE6034')))
    rm_body(lay, bud, 180, 946, nid(), crown=2.5, flare=0.15, nsep=5, spec=0.5, g0=-0.04)
    # loose arils on the tray and the cloth
    spill = [(300, 1318), (338, 1324), (480, 1330), (505, 1352), (455, 1316), (612, 1360), (640, 1532), (258, 1560),
             (528, 1528), (560, 1100), (590, 1082), (252, 958), (276, 940), (232, 990), (548, 930), (520, 948), (780, 990),
             (322, 1346), (346, 1336), (312, 1372), (364, 1322), (296, 1300), (378, 1352), (270, 1334), (352, 1300),
             (606, 1556), (660, 1566), (232, 1290), (395, 1292)]
    rm_spill(lay, spill, seed + 10, nid() + 100, size=1.2)


def d_rumman(seed=231):
    img = rm_linen(seed)
    rgb, a, h = rm_tray(seed + 1)
    y0 = TRAY_Y0
    img[y0:] = img[y0:] * (1 - a[..., None]) + rgb * a[..., None]
    h_bg = np.zeros((H, W), F)
    h_bg[y0:] = h
    id_bg = np.zeros((H, W), np.int16)
    id_bg[y0:][a > 0.5] = 1
    del rgb, a, h
    lay = Layer(LY0, RM_Q, h_bg[LY0:])
    rm_scene(lay, seed + 20)
    rgb, a, z, ids = lay.down()
    del lay
    # the band the shadows are worked in: a little above the layer, for the arils on the cloth
    b0 = LY0
    hb, ib = h_bg[b0:], id_bg[b0:]
    h_all = hb * (1 - a) + z
    h_obj = np.where(a > 1e-3, z / np.maximum(a, 1e-3), hb)
    # a pixel partly covered by a thing belongs to it (so the thing does not shade its own edge)
    idd = cv2.dilate(ids.astype(F), np.ones((3, 3), np.uint8)).astype(np.int16)
    ids = np.where((a > 0.02) & (ids <= 1), idd, ids)
    id_all = np.where(ids > 1, ids, ib)
    f_b, f_o = rm_shadows(h_all, id_all, hb, ib, h_obj)
    img[b0:] = img[b0:] * rm_tint(f_b) * (1 - a[..., None]) + rgb * rm_tint(f_o)
    del rgb, a, z, ids, idd, h_all, h_obj, f_b, f_o
    # the window's light falls off across the whole table
    x, y = grid(H, W)
    img *= (1.035 - 0.075 * (0.60 * y / H + 0.40 * x / W) ** 1.15)[..., None]
    return finish(img, 0.10, 0.008, seed + 5)
