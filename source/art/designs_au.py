"""Invitation background, part AU: «الموج المضيء», glowing surf on a Gulf beach at night (pan-Gulf; birthday,
gathering).

On some nights the beaches of the Gulf, from Musandam and Fujairah to the Kuwaiti and Saudi coasts, light up with
bioluminescent plankton and every breaking wave flashes electric blue. This is such a night, seen from a low dune at
the top of the beach. Over the sea a deep, clear sky runs from ink navy at the horizon to near-black overhead, full of
fine stars of slightly different colours, the brightest with tiny diffraction glints, and a faint Milky Way with dark
dust lanes crossing it on a diagonal. A thin crescent, its dark face faintly lit by earthshine, hangs low over the
cliffs of a rocky headland on the left, where the far surf flickers blue along the foot of the rocks. Far out a wooden
dhow lies at anchor with its yard lowered and one warm light at the masthead that wavers down the water. Closer in,
three lines of surf come in in true perspective: a thin far line breaking in patches, a second line peeling toward the
left, and the main breaker, whose lip pitches and whose whitewater pours down its face in glowing cyan, with spray and
droplets flying off the peel, brightest where it breaks and fading along the still-dark shoulder; the nearest line has
broken into a spilling bore rolling in. The water between them is dark and mirrors the sky, the moon's glitter and the
glow of each wave in broken streaks. The last thin sheet of water slides up the sand and ends in a lace of glowing
foam. On the right the beach curves out into the sea, and there stands a palm-frond shade («عريش») with a low frond
screen at its back, a Sadu rug and cushions under it and two brass lanterns hanging from its front beam; their orange light pools on the sand, a warm
counterpoint to the blue, with the surf glowing behind the posts and the fringe of fronds. The wet sand in front is
dark and glossy, with a line of glowing footprints along its left edge down to the water; the middle is left calm and
dark for the words.

How it is drawn. A pinhole camera three metres above the water looks level out to sea, so every row below the horizon
is a known distance away on the water or the sand (a ground plane), and a point h above it shows FOC*h/Z higher. The
sky is worked out well above the top of the card too, so the sea and the wet sand can mirror it: a gradient with a
faint airglow, the Milky Way as a band along a diagonal mottled by noise and cut by dust lanes, stars splatted at
sub-pixel positions with a power law of brightness and colours, cross-shaped glints on the brightest, and the crescent
from two discs with earthshine and a halo; then the headland (a ridge of control points and noise) and the dhow (hull,
raked mast, lowered lateen yard and stays, drawn at high resolution). The sea bends each view ray off a surface of wave
trains (swell and chop, each faded where it gets finer than a pixel) and picks up what it sees of the sky, mixed with a
near-black body colour by the Fresnel law, so the moon and the masthead light come out as glitter paths by themselves.
Each line of surf is a curve at a distance across the card with a height along it, a broken part with a peel point and
a bore behind it. Column by column its face is laid over what is behind it (so nearer waves hide farther ones and
their light), and it gives off light: a lip line, whitewater pouring down the face in falling streaks, mist above the
crest, a bore of streaky foam on the water in front and droplets flying from the peel as short streaks, as in a long
exposure. The light of the raised parts is mirrored about the wave's own foot onto the water in front (a point h above
the water shows FOC*h/Z below the foot) and broken into dashes by the ripples; what falls on the swash and the wet sand
is blurred. The swash ends in a foam lace read from a tile of Voronoi cell walls (distance to the nearest wall and to
the nearest junction of three cells) at each pixel's place on the sand: a packed rim, thin strands behind it, torn in
places. The sand is a dark albedo lit by the sky, by the surf's blue light falling off with the distance from the
water and by the lanterns (cosine over distance squared from each lantern to each point of the ground), and the wet
sand mirrors the sky and the surf softly. The footprints are feet made of signed distances (heel, ball, the outer edge
of the arch, toes) laid on the ground plane, glowing at the rims and where the weight pressed; the newest, nearest the
water, glow most. The shade's posts, roof, fringe, rug, cushions and lanterns are drawn at high resolution and lit by
the lanterns' distance. Everything is summed in linear light; the glow gets a bloom of several widths, then a soft
shoulder turns bright blue into cyan and white as film does, with a little grain. Seeded throughout. BAHR_SS=1 gives a
quick look."""
import os
import numpy as np
import cv2
from PIL import Image, ImageDraw
from scipy.spatial import cKDTree
from kit import H, W, F, fbm, rng, hexc, finish
from lib import tile_fbm

SS = max(1, int(os.environ.get('BAHR_SS', '3')))      # supersampling of the fine parts (1 for a quick look)

HZ = 480.0            # the horizon row
CX = 450.0            # the principal point
FOC = 850.0           # focal length in card px
HC = 3.0              # the camera's height above the water, m
SKY0 = -800           # the sky is worked out from this row (above the card) for the reflections in the wet sand
SKY1 = 540            # ... down to this one

GLOW = np.array([0.006, 0.24, 1.0], F)       # the plankton's light, linear
DEEP = np.array([0.004, 0.09, 1.0], F)       # its faint haze, a deeper blue
WARM = np.array([1.0, 0.44, 0.11], F)        # the lanterns
MAST = np.array([1.0, 0.60, 0.28], F)        # the dhow's masthead light


def bh_ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def bh_lin(h):
    return ((np.array(hexc(h), F) / 255.0) ** 2.2).astype(F)


def bh_blur(a, sx, sy=None):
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


def bh_dist(y):
    """Distance (m) to the point of the water or sand seen at row y."""
    return FOC * HC / np.maximum(y - HZ, 1e-3)


def bh_pt(X, h, Z):
    """Card position of a point X m to the right, h m up and Z m out."""
    return CX + FOC * X / Z, HZ + FOC * (HC - h) / Z


def bh_tex(tex, u, v):
    """Sample a tiling texture at texel coordinates (arrays of the output's shape)."""
    n = tex.shape[0]
    return cv2.remap(tex, np.mod(u, n).astype(F), np.mod(v, n).astype(F), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)


def bh_line1(n, cells, seed, octaves=3):
    return fbm(1, n, cells, octaves, seed)[0]


def bh_down(a, ss):
    """Average an ss-times supersampled array down to card pixels."""
    if ss == 1:
        return a
    h, w = a.shape[0] // ss, a.shape[1] // ss
    return cv2.resize(a, (w, h), interpolation=cv2.INTER_AREA)


# ------------------------------------------------------------------ the sky
def bh_sky(seed):
    """The sky from row SKY0 to SKY1 (linear RGB) and the bright points in it for the bloom (card rows)."""
    rows = np.arange(SKY0, SKY1, dtype=F) + 0.5
    hs = len(rows)
    X = np.broadcast_to((np.arange(W, dtype=F) + 0.5)[None, :], (hs, W))
    Y = np.broadcast_to(rows[:, None], (hs, W))
    stops = [(-800, '010205'), (0, '02040C'), (140, '030716'), (280, '050C21'), (380, '08142D'), (440, '0D1E3A'),
             (468, '142848'), (480, '193050'), (540, '193050')]
    ys = np.array([s for s, _ in stops], F)
    cs = np.array([bh_lin(c) for _, c in stops], F)
    sky = np.stack([np.interp(rows, ys, cs[:, c]) for c in range(3)], -1).astype(F)[:, None, :] * np.ones((1, W, 1), F)
    # a faint teal airglow low down
    sky += (np.exp(-((Y - 425.0) / 60.0) ** 2) * 1.0)[..., None] * np.array([0.0, 0.0030, 0.0026], F)
    # the Milky Way: a band on the diagonal, mottled, cut by dust lanes, brighter toward the horizon
    along = (X - 200.0) * 0.7071 - (Y - 480.0) * 0.7071
    across = (X - 200.0) * 0.7071 + (Y - 480.0) * 0.7071 + (fbm(hs, W, 3, 2, seed + 1) - 0.5) * 70
    n1 = fbm(hs, W, 10, 5, seed + 2)
    n2 = fbm(hs, W, 28, 4, seed + 3)
    cloud = np.clip(0.30 + 1.5 * (n1 - 0.5) + 0.7 * (n2 - 0.5), 0, 1.6)
    lane = bh_ss(0.50, 0.63, fbm(hs, W, 14, 4, seed + 4)) * np.exp(-((across - 16.0) / 36.0) ** 2)
    alk = 0.50 + 0.50 * np.exp(-((along + 80.0) / 430.0) ** 2)
    mw = (np.exp(-(across / 86.0) ** 2) * cloud * (1 - 0.8 * lane) * 0.034 + np.exp(-(across / 200.0) ** 2) * 0.0055)
    mw = mw * alk * bh_ss(HZ + 2, HZ - 50, Y)
    sky += mw[..., None] * bh_lin('#A7AECB')
    del n1, n2, cloud, lane, alk, mw
    # the stars: sub-pixel points with a power law of brightness, a few more of them crowding into the Milky Way
    r = rng(seed + 5)
    n = 7000
    sx = r.uniform(0, W, n)
    sy = r.uniform(SKY0, HZ, n)
    b = 0.016 * r.pareto(1.45, n) + 0.010
    m = 5000
    t = r.uniform(-1100, 900, m)
    a = r.normal(0, 75, m)
    sx = np.concatenate([sx, 200 + t * 0.7071 + a * 0.7071])
    sy = np.concatenate([sy, 480 - t * 0.7071 + a * 0.7071])
    b = np.concatenate([b, 0.010 * r.pareto(2.4, m) + 0.005])
    keep = (sx >= 0) & (sx < W - 1) & (sy >= SKY0) & (sy < HZ)
    sx, sy, b = sx[keep], sy[keep], np.minimum(b[keep], 3.2)
    b = b * (0.30 + 0.70 * bh_ss(HZ, HZ - 120, sy))
    kind = r.random(len(b))
    cols = np.where((kind < 0.30)[:, None], np.array([0.78, 0.86, 1.0]), np.where((kind < 0.84)[:, None], np.array([1.0, 0.98, 0.96]), np.array([1.0, 0.86, 0.68])))
    st = np.zeros((hs, W, 3), F)
    fx, fy = sx - 0.5, sy - SKY0 - 0.5
    ix, iy = np.floor(fx).astype(np.int64), np.floor(fy).astype(np.int64)
    wx, wy = fx - ix, fy - iy
    for ox, oy, ww in ((0, 0, (1 - wx) * (1 - wy)), (1, 0, wx * (1 - wy)), (0, 1, (1 - wx) * wy), (1, 1, wx * wy)):
        jx, jy = np.clip(ix + ox, 0, W - 1), np.clip(iy + oy, 0, hs - 1)
        for c in range(3):
            np.add.at(st[..., c], (jy, jx), (b * ww * cols[:, c]).astype(F))
    st = cv2.GaussianBlur(st, (0, 0), 0.55)
    st = st + cv2.GaussianBlur(st, (0, 0), 1.8) * 0.22
    # glints: thin crosses on the brightest stars high in the card's sky
    vis = (sy > 20) & (sy < HZ - 70) & (sx > 70) & (sx < W - 70)
    top = np.argsort(-(b * vis))[:10]
    imp = np.zeros((hs, W, 3), F)
    for i in top:
        imp[int(sy[i] - SKY0), int(sx[i])] += b[i] * cols[i]
    yk, xk = np.mgrid[-16:17, -16:17].astype(F)
    ang = 0.22
    u_ = xk * np.cos(ang) + yk * np.sin(ang)
    v_ = -xk * np.sin(ang) + yk * np.cos(ang)
    kern = (np.exp(-np.abs(u_) / 4.5) * np.exp(-(v_ / 0.45) ** 2) + np.exp(-np.abs(v_) / 4.5) * np.exp(-(u_ / 0.45) ** 2)) * 0.05
    st = st + cv2.filter2D(imp, -1, kern.astype(F))
    sky += st
    del st, imp
    # the crescent: lit toward the lower right where the sun has set, the rest of the disc in earthshine, a halo
    mx, my, mr = 255.0, 290.0, 13.0
    dx, dy = X - mx, Y - my
    rr = np.hypot(dx, dy)
    disc = np.clip(mr - rr + 0.5, 0, 1)
    la = np.radians(58.0)
    ox, oy = -np.cos(la) * 0.36 * mr, -np.sin(la) * 0.36 * mr
    lit = disc * np.clip(np.hypot(dx - ox, dy - oy) - mr * 1.01 + 0.6, 0, 1)
    limb = 1 - 0.25 * np.clip(rr / mr, 0, 1) ** 3
    moon = (lit * limb * 2.6)[..., None] * np.array([1.0, 0.95, 0.84], F)
    moon += (disc * (1 - lit) * 0.010)[..., None] * np.array([0.72, 0.80, 1.0], F)
    halo = np.exp(-(rr / 22.0) ** 2) * 0.020 + np.exp(-rr / 55.0) * 0.007 + np.exp(-rr / 220.0) * 0.0035
    sky = sky * (1 - disc)[..., None] + moon + (halo * (1 - disc))[..., None] * np.array([0.85, 0.90, 1.0], F)
    bright = np.zeros((H, W, 3), F)
    c0 = -SKY0
    bright[:SKY1] = (lit * limb * 2.6)[c0:c0 + SKY1, :, None] * np.array([1.0, 0.95, 0.84], F)
    return sky.astype(F), bright


def bh_headland(sky, seed):
    """The dark cliffs on the left, rim-lit a little by the moon behind them; returns the profile too."""
    hs = sky.shape[0]
    x = np.arange(W, dtype=F) + 0.5
    cxs = [-20, 40, 92, 128, 170, 215, 262, 300, 338, 372, 402, 432]
    cys = [346, 334, 321, 330, 347, 351, 362, 384, 417, 451, 472, 483]
    top = np.interp(x, cxs, cys).astype(F)
    top = cv2.GaussianBlur(top[None, :], (0, 0), 7)[0]
    top = top + (bh_line1(W, 16, seed) - 0.5) * 18 + (bh_line1(W, 60, seed + 1) - 0.5) * 6 + (bh_line1(W, 180, seed + 2) - 0.5) * 2.5
    top = np.where(x > 436, 1e4, top).astype(F)
    rows = np.arange(SKY0, SKY1, dtype=F)[:, None] + 0.5
    base = HZ + 1.6
    m = np.clip(rows - top[None, :] + 0.5, 0, 1) * np.clip(base - rows + 0.5, 0, 1)
    tex = fbm(hs, W, 36, 4, seed + 3)
    col = bh_lin('#05070C')[None, None, :] * (0.70 + 0.6 * tex)[..., None]
    rim = np.exp(-np.clip(rows - top[None, :], 0, None) / 1.2) * 0.012
    col = col + rim[..., None] * np.array([0.55, 0.66, 1.0], F)
    col = col + (bh_ss(440, 482, rows) * 0.0016)[..., None] * np.array([0.3, 0.5, 1.0], F)
    sky = sky * (1 - m[..., None]) + col * m[..., None]
    return sky, m, top


def bh_dhow(ss):
    """Coverage of the dhow at anchor (card px box) and where its masthead light is."""
    cx, wy, s = 590.0, 487.5, 2.35
    x0, y0, x1, y1 = 556, 436, 626, 492
    k = ss * 4

    def P(pts):
        return [((cx + u * s - x0) * k, (wy - v * s - y0) * k) for u, v in pts]

    im = Image.new('L', ((x1 - x0) * k, (y1 - y0) * k), 0)
    d = ImageDraw.Draw(im)
    hull = [(-11.5, 3.6), (-10.6, 3.1), (-6.2, 0.4), (-5.0, 0.0), (6.0, 0.0), (7.3, 0.6), (9.0, 2.7), (9.7, 4.4), (5.0, 4.3),
            (4.8, 3.1), (2.0, 2.4), (-4.0, 2.3), (-8.6, 2.8), (-11.6, 3.9)]
    d.polygon(P(hull), fill=255)

    def lw(mm):
        return max(1, int(round(mm * s * k)))

    d.line(P([(-1.0, 2.3), (-2.8, 17.6)]), fill=255, width=lw(0.40))
    d.line(P([(-9.8, 4.6), (8.8, 13.4)]), fill=255, width=lw(0.34))
    d.line(P([(-6.5, 7.1), (5.0, 12.5)]), fill=255, width=lw(0.80))
    for a, b in (((-2.8, 17.4), (-11.5, 3.8)), ((-2.8, 17.4), (9.6, 4.4)), ((-2.6, 15.0), (3.5, 2.6))):
        d.line(P([a, b]), fill=170, width=max(1, k // 5))
    arr = np.asarray(im, F) / 255.0
    arr = cv2.resize(arr, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA)
    full = np.zeros((H, W), F)
    full[y0:y1, x0:x1] = arr
    return full, (cx - 2.8 * s, wy - 18.0 * s)


# ------------------------------------------------------------------ the sea
def bh_sea(sky, seed, y1):
    """The sea from the horizon to row y1 (linear RGB): each view ray bent off the rippled surface picks up the sky."""
    r = rng(seed)
    y = (np.arange(int(HZ), y1, dtype=F) + 0.5)[:, None]
    x = (np.arange(W, dtype=F) + 0.5)[None, :]
    dyp = (y - HZ) / FOC
    Z = HC / dyp
    X = (x - CX) / FOC * Z
    fx = Z / FOC
    fz = Z * Z / (FOC * HC)
    sxs = np.zeros((len(y), W), F)
    szs = np.zeros((len(y), W), F)
    for lo, hi, slope, spread, n in ((4.0, 14.0, 0.040, 0.25, 5), (0.8, 3.5, 0.034, 0.6, 9), (0.2, 0.8, 0.030, 1.2, 9)):
        for _ in range(n):
            lam = float(np.exp(r.uniform(np.log(lo), np.log(hi))))
            k = 2 * np.pi / lam
            ang = float(r.normal(0, spread))
            kx, kz = k * np.sin(ang), k * np.cos(ang)
            a = slope * float(r.uniform(0.6, 1.2)) / k
            att = np.exp(-0.6 * ((kx * fx) ** 2 + (kz * fz) ** 2)).astype(F)
            c = np.cos(kx * X + kz * Z + float(r.uniform(0, 2 * np.pi))).astype(F) * (a * att)
            sxs += c * kx
            szs += c * kz
    el = np.maximum(dyp + 2 * szs, 0.0004)
    ym = HZ - FOC * el
    xm = np.broadcast_to(x, el.shape) + FOC * sxs * 0.5
    src = cv2.GaussianBlur(sky, (0, 0), 0.6)
    refl = cv2.remap(src, xm.astype(F), (ym - SKY0 - 0.5).astype(F), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    th = np.arctan(dyp + szs)
    fr = 0.02 + 0.98 * (1 - np.clip(np.sin(th), 0, 1)) ** 5
    body = bh_lin('#02070C') * 0.85
    sea = refl * fr[..., None] + body * (1 - fr)[..., None]
    return sea.astype(F), fr.astype(F)


def bh_shore(seed):
    """Row of the swash's edge in each column: straight across on the left, curving out to sea on the right."""
    x = np.arange(W, dtype=F) + 0.5
    y = 885.0 - 195.0 * bh_ss(395.0, 668.0, x) - 0.36 * 30.0 * np.log1p(np.exp((x - 668.0) / 30.0))
    Zs = bh_dist(y)
    Xs = (x - CX) / FOC * Zs
    wob = 0.24 * (bh_line1(W, 12, seed) - 0.5) + 0.06 * (bh_line1(W, 40, seed + 1) - 0.5) + 0.11 * (np.abs(np.sin(np.pi * Xs / 1.7)) - 0.6)
    return (y + wob * FOC * HC / (Zs * Zs)).astype(F)


# ------------------------------------------------------------------ the surf
WAVES = (
    # a far line breaking in patches
    dict(Z=75.0, h=0.55, tilt=0.02, bend=-0.02, x0=-80, x1=990, xf=80, xp=None, patch=(0.48, 0.60), lip0=0.10, k=0.32,
         bore=3.0, bk=0.45, curl=0.0, drops=0, froth=0.0, sd=1),
    # the second line, peeling toward the left
    dict(Z=34.0, h=0.80, tilt=-0.03, bend=0.03, x0=-80, x1=990, xf=80, xp=330.0, dirn=-1, patch=(0.60, 0.78), lip0=0.12,
         k=0.62, bore=2.6, bk=0.55, curl=1.0, drops=45, froth=0.0, sd=2),
    # the main breaker: broken on the left, its peel at xp, a dark shoulder to the right ending on the spit
    dict(Z=15.0, h=0.95, tilt=0.02, bend=0.04, x0=-80, x1=805, xf=110, xp=440.0, dirn=1, patch=(0.70, 0.86), lip0=0.10,
         k=1.45, bore=1.9, bk=0.70, curl=1.8, drops=150, froth=0.0, sd=3),
    # the nearest line: a spilling bore across the left and middle, dying where it meets the curving beach
    dict(Z=8.4, h=0.46, tilt=-0.015, bend=0.02, x0=-80, x1=585, xf=130, xp=980.0, dirn=1, patch=(0.62, 0.80), lip0=0.25,
         k=0.70, bore=1.25, bk=0.85, curl=0.0, drops=30, froth=1.0, sd=4),
)


def bh_surf(wv, seed, tex, shore, fr_sea):
    """One line of surf. Returns its rows, its face's coverage and colour, the light it gives off, the light of its
    raised parts mirrored on the water in front (already broken by the ripples and weighted by the Fresnel law), that
    same mirror where it falls on the sand (for the beach to blur), and how much foam covers the water."""
    sd = seed + 100 * wv['sd']
    r = rng(sd)
    x = np.arange(W, dtype=F) + 0.5
    u = (x - CX) / CX
    Z = wv['Z'] * (1 + wv['tilt'] * u + wv['bend'] * u * u + 0.035 * (bh_line1(W, 5, sd) - 0.5))
    fade = bh_ss(wv['x1'], wv['x1'] - wv['xf'], x) * bh_ss(wv['x0'], wv['x0'] + wv['xf'], x)
    h = wv['h'] * (0.70 + 0.60 * bh_line1(W, 8, sd + 1)) * (0.12 + 0.88 * fade)
    ppm = FOC / Z
    yb = HZ + FOC * HC / Z
    yc = yb - h * ppm
    pn = bh_line1(W, 11, sd + 2)
    if wv['xp'] is None:
        brk = bh_ss(wv['patch'][0], wv['patch'][1], pn)
        curl = np.zeros_like(x)
        lum = np.ones_like(x)
        bb = brk
        age = np.full_like(x, 50.0)
    else:
        xp, dn = wv['xp'], wv['dirn']
        age = (xp - x) * dn / ppm                          # metres behind the peel along the crest
        brk = bh_ss(-1.6, 0.9, age) * (1 - 0.75 * bh_ss(wv['patch'][0], wv['patch'][1], pn))
        curl = np.exp(-((age + 0.3) / 1.3) ** 2)
        lum = 0.50 + 0.50 * np.exp(-np.maximum(age, 0) / 7.0)
        bb = bh_ss(0.2, 2.8, age) * (1 - 0.5 * bh_ss(wv['patch'][0], wv['patch'][1], pn))
    reach = np.clip(0.12 + age / 3.2, 0.12, 1.05)       # how far down the face the whitewater has poured
    brk = brk * fade
    bb = bb * fade
    lipn = 0.55 + 0.9 * bh_line1(W, 70, sd + 3)
    spray = 1.1 * ppm
    y_front = HZ + FOC * HC / np.maximum(Z - wv['bore'], 0.5)
    r0 = max(0, int(np.floor((yc - spray).min())) - 3)
    r1 = min(H, int(np.ceil(max((2 * yb - yc + spray).max() + 40, y_front.max() + 4))))
    Y = (np.arange(r0, r1, dtype=F) + 0.5)[:, None]
    shp = (r1 - r0, W)
    Xw = np.broadcast_to((x - CX)[None, :] / ppm[None, :], shp)
    # the face
    t = np.clip((Y - yc) / np.maximum(yb - yc, 0.5), 0, 1)
    face = bh_ss(yc - 0.7, yc + 0.7, Y) * bh_ss(yb + 0.7, yb - 0.7, Y)
    fcol = bh_lin('#030810')[None, None, :] * (0.75 + 0.25 * t)[..., None]
    # the light of its raised parts: the lip, the whitewater pouring down the face, the mist and spray over the crest
    wl = np.maximum(0.8, 0.045 * ppm)
    lip = np.exp(-((Y - yc) / wl) ** 2) * (wv['lip0'] + (1 - wv['lip0']) * brk) * lum * (1 + 1.6 * wv['curl'] * curl) * lipn * 1.6
    tv = bh_tex(tex, Xw * 64.0, np.broadcast_to(t * 12.0, shp) + (x * 0.37)[None, :])
    tv = np.clip(0.15 + 1.7 * (tv - 0.32), 0.08, 1.7)
    if wv['froth']:
        tb = bh_tex(tex, Xw * 150.0, np.broadcast_to(t * 40.0, shp) + (x * 0.11)[None, :])
        tv = tv * (1 - wv['froth']) + np.clip(0.1 + 1.9 * (tb - 0.30), 0.05, 1.8) * wv['froth']
    prof = 0.50 * np.exp(-t / 0.26) + 0.22 * np.exp(-((t - 0.86) / 0.15) ** 2) + 0.05
    casc = brk * lum * face * prof * tv * (1 + 0.6 * wv['curl'] * curl) * bh_ss(reach[None, :] + 0.08, reach[None, :] - 0.12, t)
    bsoft = cv2.GaussianBlur(brk[None, :], (0, 0), 28)[0]
    fglow = face * np.exp(-t / 0.35) * 0.10 * bsoft
    above = (yc - Y) / ppm
    tm = bh_tex(tex, Xw * 20.0, np.broadcast_to(above * 24.0, shp))
    mist = brk * lum * bh_ss(-0.02, 0.03, above) * np.exp(-np.maximum(above, 0) / 0.20) * 0.32 * (1 + 1.2 * wv['curl'] * curl) * (0.6 + 0.8 * tm)
    # droplets flying off the broken crest, drawn as short streaks (the shutter stays open a moment)
    drops = np.zeros(shp, F)
    if wv['drops']:
        wgt = brk * lum * (0.25 + 2.5 * curl)
        wgt = wgt / wgt.sum()
        cols = r.choice(W, wv['drops'], p=wgt)
        hh = r.exponential(0.26, wv['drops']) * (1 + curl[cols]) - 0.12
        px = cols + r.normal(0, 0.25, wv['drops']) * ppm[cols]
        py = yc[cols] - hh * ppm[cols] - r0
        bv = r.uniform(0.25, 1.0, wv['drops']) ** 2 * 1.5
        ok = (px >= 0) & (px < W) & (py >= 0) & (py < shp[0])
        long_ = r.random(wv['drops']) < 0.5
        for grp in (long_, ~long_):
            sel = ok & grp
            im = np.zeros(shp, F)
            np.add.at(im, (py[sel].astype(np.int64), px[sel].astype(np.int64)), bv[sel])
            sy_ = 1.7 if grp is long_ else 0.7
            drops += cv2.GaussianBlur(im, (0, 0), sigmaX=0.5, sigmaY=sy_)
    el = (lip + casc + drops)[..., None] * GLOW + (mist + fglow)[..., None] * DEEP
    el = el * wv['k']
    # the bore: streaky foam on the water in front of the foot, brightest in the roller just in front of it
    Zr = bh_dist(Y)
    s = Z[None, :] - Zr
    Xr = (x - CX)[None, :] / FOC * Zr
    water = bh_ss(shore + 1.0, shore - 1.0, np.broadcast_to(Y, shp))
    th = bh_tex(tex, Xr * 40.0, np.broadcast_to(Zr * 190.0, shp))
    th = np.clip(0.10 + 1.6 * (th - 0.33), 0, 1.6)
    bore = bb * lum * bh_ss(-0.03, 0.06, s) * np.exp(-np.maximum(s, 0) / (0.45 * wv['bore'])) * (0.35 + 0.65 * np.exp(-np.maximum(s, 0) / 0.3))
    bore = bore * th * bh_ss(wv['bore'], wv['bore'] * 0.65, s) * water
    flat = bore[..., None] * GLOW * (wv['k'] * wv['bk'])
    fc = np.clip(bore * 1.6, 0, 1)
    # the mirror: light of the raised parts seen FOC*h/Z below the foot, on the water or the sand in front
    my = 2 * yb[None, :] - Y - r0 - 0.5
    mir = cv2.remap(el, np.broadcast_to(x[None, :] - 0.5, shp).astype(F), my.astype(F), cv2.INTER_LINEAR,
                    borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    mir = mir * bh_ss(yb, yb + 1.5, Y)[..., None]
    dash = bh_tex(tex, Xr * 26.0, np.broadcast_to(Zr * 240.0, shp))
    dash = np.clip(0.15 + 1.9 * (dash - 0.35), 0, 1.9)
    frs = fr_sea[np.clip(np.arange(r0, r1) - int(HZ), 0, fr_sea.shape[0] - 1)]
    mw = cv2.GaussianBlur(mir, (0, 0), sigmaX=1.2, sigmaY=4.5) * (dash * frs * (1 - 0.8 * fc) * water)[..., None]
    ms = mir * (1 - water)[..., None]
    return r0, r1, face, fcol, el + flat, mw, ms, fc, brk, lum


# ------------------------------------------------------------------ the swash and its foam lace
def bh_foam_tile(seed, n=512, pts=620):
    """A tiling pattern of Voronoi cells: distance (texels) to the nearest wall and to the nearest junction."""
    r = rng(seed)
    p = r.random((pts, 2)) * n
    P = np.concatenate([p + np.array([dx, dy]) * n for dx in (-1, 0, 1) for dy in (-1, 0, 1)])
    yy, xx = np.mgrid[0:n, 0:n].astype(F)
    d, _ = cKDTree(P).query(np.c_[xx.ravel(), yy.ravel()], k=3)
    e = (0.5 * (d[:, 1] - d[:, 0])).reshape(n, n).astype(F)
    j = (0.5 * (d[:, 2] - d[:, 0])).reshape(n, n).astype(F)
    return e, j


def bh_swash(shore, seed, foam):
    """The last sheet of water up the sand and the lace of glowing foam at its edge. Returns rows, emission and the
    smooth-water weight of the sheet."""
    e_t, j_t = foam
    y0 = int(shore.min()) - 70
    y1 = int(shore.max()) + 4
    s = SS
    ys = (np.arange(y0 * s, y1 * s, dtype=F) + 0.5) / s
    xs = (np.arange(W * s, dtype=F) + 0.5) / s
    Y = ys[:, None]
    Z = bh_dist(Y)
    X = (xs[None, :] - CX) / FOC * Z
    sh = np.interp(xs, np.arange(W, dtype=F) + 0.5, shore).astype(F)
    Zs = bh_dist(sh)[None, :]
    d = Z - Zs                                             # metres out from the water's edge
    right = bh_ss(430, 640, xs)[None, :]
    sheet_w = 0.9 - 0.35 * right
    T = 230.0                                              # texels per metre: cells about 9 cm
    wx = (fbm(len(ys), len(xs), 30, 2, seed + 1) - 0.5) * 7
    wy = (fbm(len(ys), len(xs), 30, 2, seed + 2) - 0.5) * 7
    e = bh_tex(e_t, X * T + wx, np.broadcast_to(Z * T * 0.8, X.shape) + wy)
    j = bh_tex(j_t, X * T + wx, np.broadcast_to(Z * T * 0.8, X.shape) + wy)
    tear = fbm(len(ys), len(xs), 22, 2, seed + 3)
    phi = 0.95 * np.exp(-np.maximum(d, 0) / 0.035) + 0.11 * bh_ss(0.6 * sheet_w, 0.04, d) * bh_ss(0.45, 0.66, tear)
    phi = phi + 0.06 * bh_ss(0.70, 0.84, tear) * bh_ss(sheet_w, 0.2, d)
    wall = phi * 10.5
    aa = np.maximum(0.8, T * np.maximum(Z / FOC, Z * Z / (FOC * HC)) / s)
    cov = np.maximum(wall - e, (wall * 1.45 - j) * 0.9)
    a = np.clip(cov / aa + 0.5, 0, 1) * bh_ss(-0.01, 0.01, d) * bh_ss(sheet_w, 0.6 * sheet_w, d)
    rimw = 0.035 + 0.03 * fbm(1, len(xs), 14, 2, seed + 4)[0][None, :]
    rim = bh_ss(-0.004, 0.006, d) * bh_ss(rimw + 0.015, rimw, d)
    a = np.maximum(a, rim * 0.95)
    emit = a * (0.30 + 0.70 * np.exp(-np.maximum(d, 0) / 0.08)) * 0.60
    emit = emit + 0.05 * bh_ss(-0.01, 0.02, d) * bh_ss(sheet_w, 0.0, d)
    sheet = bh_ss(-0.01, 0.01, d) * bh_ss(sheet_w + 0.1, sheet_w - 0.1, d) * (1 - a)
    return y0, y1, bh_down(emit.astype(F), s), bh_down(sheet.astype(F), s), bh_down(a.astype(F), s)


# ------------------------------------------------------------------ the footprints
def bh_feet(seed):
    """Glowing footprints walking down to the water along the left edge of the sand. Returns rows, cols, emission."""
    r = rng(seed)
    x0, x1, y0, y1 = 56, 236, 860, 1600
    s = SS
    ys = (np.arange(y0 * s, y1 * s, dtype=F) + 0.5) / s
    xs = (np.arange(x0 * s, x1 * s, dtype=F) + 0.5) / s
    Y = ys[:, None]
    Z = np.broadcast_to(bh_dist(Y), (len(ys), len(xs)))
    X = (xs[None, :] - CX) / FOC * Z
    a0, a1 = np.array([-0.93, 2.62]), np.array([-2.15, 6.18])
    dvec = (a1 - a0) / np.linalg.norm(a1 - a0)
    L = float(np.linalg.norm(a1 - a0))
    out = np.zeros(Z.shape, F)
    n = int(L / 0.66) + 1
    for i in range(n):
        sa = 0.08 + i * 0.66
        side = 1 if i % 2 == 0 else -1
        bend = 0.10 * np.sin(sa / L * np.pi)
        ang = np.arctan2(dvec[0], dvec[1]) + r.normal(0, 0.06) + (0.10 * side)
        ux, uz = np.sin(ang), np.cos(ang)
        cxw = a0[0] + dvec[0] * sa - dvec[1] * (0.085 * side + bend)
        czw = a0[1] + dvec[1] * sa + dvec[0] * (0.085 * side + bend)
        px, pz = X - cxw, Z - czw
        al = px * ux + pz * uz + 0.13                      # from heel (0) to toes (0.26)
        ac = (-px * uz + pz * ux) * side                   # across, + toward the outer side of the foot
        heel = np.hypot(al - 0.045, ac) - 0.034
        ball = np.hypot((al - 0.175) / 0.040, (ac - 0.004) / 0.047) * 0.043 - 0.043
        tt = np.clip((al - 0.05) / 0.12, 0, 1)
        arch = np.hypot(al - (0.05 + 0.12 * tt), ac - (0.016 + 0.006 * tt)) - 0.021
        sole = np.minimum(np.minimum(heel, ball), arch)
        toes = np.full(Z.shape, 1.0, F)
        for ta, tc, tr in ((0.238, -0.027, 0.017), (0.231, -0.004, 0.011), (0.223, 0.013, 0.010), (0.213, 0.028, 0.009), (0.199, 0.041, 0.008)):
            toes = np.minimum(toes, np.hypot(al - ta, ac - tc) - tr)
        dd = np.minimum(sole, toes)
        px_m = np.maximum(Z / FOC, Z * Z / (FOC * HC)) / s
        edge = np.exp(-(dd / np.maximum(0.006, px_m)) ** 2)
        inside = bh_ss(0.6 * px_m, -0.6 * px_m, dd)
        press = np.exp(-(((al - 0.05) / 0.03) ** 2 + (ac / 0.03) ** 2)) + np.exp(-(((al - 0.18) / 0.035) ** 2 + ((ac + 0.01) / 0.04) ** 2))
        halo = np.exp(-np.maximum(dd, 0) / 0.035) * 0.10
        g = 0.85 * edge + inside * (0.32 + 0.45 * press) + halo
        k = (0.38 + 0.62 * i / max(n - 1, 1)) * r.uniform(0.85, 1.1)
        out = np.maximum(out, g * k)
    return y0, y1, x0, x1, bh_down(out.astype(F), s)


# ------------------------------------------------------------------ the palm-frond shade and its lanterns
AZ0, AZ1 = 10.0, 11.7      # front and back rows of posts, m out
AX0, AX1 = 2.95, 4.60      # left and right posts, m to the right
AH0, AH1 = 2.08, 2.42      # the roof's underside and top, m up
LANTERNS = ((3.42, 1.66, 10.05), (4.18, 1.72, 10.05))


def bh_arish(seed):
    """The shade: posts, a roof of fronds with a ragged edge and a fringe, a low frond screen at the back, a rug and
    cushions under it, two lanterns on cords. Returns its colour and coverage over the card and the lanterns' glow
    (for the bloom)."""
    r = rng(seed)
    bx0, by0, bx1, by1 = 630, 480, 900, 760
    k = SS * 2
    bw, bh = bx1 - bx0, by1 - by0

    def P(pts):
        return [((px - bx0) * k, (py - by0) * k) for px, py in pts]

    def pt(X, h, Z):
        return bh_pt(X, h, Z)

    def new():
        im = Image.new('L', (bw * k, bh * k), 0)
        return im, ImageDraw.Draw(im)

    # the rug and cushions (on the sand, under the roof)
    rug_im, d = new()
    d.polygon(P([pt(3.05, 0, 10.15), pt(4.50, 0, 10.15), pt(4.50, 0, 11.45), pt(3.05, 0, 11.45)]), fill=255)
    cush_im, d2 = new()
    for xa, xb in ((3.02, 3.72), (3.78, 4.52)):
        (ax, ay), (bx_, by_) = pt(xa, 0.34, 11.42), pt(xb, 0.0, 11.42)
        d2.rounded_rectangle([(ax - bx0) * k, (ay - by0) * k, (bx_ - bx0) * k, (by_ - by0) * k], radius=int(4 * k))
    # a low screen of palm fronds along the back, its ribs upright
    scr_im, dsc = new()
    dsc.polygon(P([pt(AX0, 0, AZ1 + 0.02), pt(AX1, 0, AZ1 + 0.02), pt(AX1, 1.18, AZ1 + 0.02), pt(AX0, 1.18, AZ1 + 0.02)]), fill=255)
    for i in range(70):
        X_ = AX0 + (AX1 - AX0) * r.random()
        top_ = 1.18 + r.uniform(-0.04, 0.16)
        dsc.line(P([pt(X_, 0, AZ1 + 0.02), pt(X_ + r.normal(0, 0.02), top_, AZ1 + 0.02)]), fill=255, width=max(1, int(round(0.02 * FOC / AZ1 * k))))
    rib_im, drb = new()
    for i in range(60):
        X_ = AX0 + (AX1 - AX0) * r.random()
        drb.line(P([pt(X_, 0.02, AZ1), pt(X_ + r.normal(0, 0.015), 1.15, AZ1)]), fill=255, width=max(1, int(round(0.010 * FOC / AZ1 * k))))
    # posts: back pair, then the front pair, slightly crooked palm trunks
    post_im, dp = new()
    for (X, Z) in ((AX0, AZ1), (AX1, AZ1), (AX0, AZ0), (AX1, AZ0)):
        wd = 0.15 * FOC / Z / 2
        pts_l, pts_r = [], []
        for tq in np.linspace(0, 1, 9):
            px, py = pt(X + 0.03 * np.sin(tq * 3.0 + X), AH0 * tq, Z)
            jit = r.normal(0, 0.15)
            pts_l.append((px - wd + jit, py))
            pts_r.append((px + wd + jit, py))
        dp.polygon(P(pts_l + pts_r[::-1]), fill=255)
    # the roof: its top (seen from above), front and left faces, with the overhang
    ox0, ox1, oz0, oz1 = AX0 - 0.18, AX1 + 0.18, AZ0 - 0.16, AZ1 + 0.12
    roof_im, dr = new()
    dr.polygon(P([pt(ox0, AH1, oz0), pt(ox1, AH1, oz0), pt(ox1, AH1, oz1), pt(ox0, AH1, oz1)]), fill=255)
    dr.polygon(P([pt(ox0, AH1, oz0), pt(ox1, AH1, oz0), pt(ox1, AH0, oz0), pt(ox0, AH0, oz0)]), fill=255)
    dr.polygon(P([pt(ox0, AH1, oz0), pt(ox0, AH1, oz1), pt(ox0, AH0, oz1), pt(ox0, AH0, oz0)]), fill=255)
    # fronds laid over the roof stick out past its edges (a ragged outline), and their stems streak its faces
    st_im, ds = new()
    for i in range(170):
        tq = r.random()
        if i < 110:
            X0_, Z0_ = ox0 + (ox1 - ox0) * tq, oz0 + r.uniform(0.0, 0.5)
            X1_, Z1_ = X0_ + r.normal(0, 0.10), oz0 - r.uniform(0.05, 0.22)
        else:
            X0_, Z0_ = ox0 + r.uniform(0.0, 0.5), oz0 + (oz1 - oz0) * tq
            X1_, Z1_ = ox0 - r.uniform(0.05, 0.2), Z0_ + r.normal(0, 0.10)
        hh_ = AH1 - r.uniform(0.0, 0.08)
        a_, b_ = pt(X0_, hh_, Z0_), pt(X1_, hh_ - r.uniform(0.02, 0.12), Z1_)
        dr.line(P([a_, b_]), fill=255, width=max(1, int(round(0.025 * FOC / Z0_ * k))))
    for i in range(90):
        tq = r.random()
        ya = r.uniform(AH0 + 0.02, AH1 - 0.02)
        X0_ = ox0 + (ox1 - ox0) * tq
        a_, b_ = pt(X0_, ya, oz0), pt(X0_ + r.uniform(0.12, 0.35), ya + r.normal(0, 0.05), oz0)
        ds.line(P([a_, b_]), fill=255, width=max(1, int(round(0.012 * FOC / oz0 * k))))
    # the fringe: leaflets hanging from the front and left edges, some of them bent
    fr_im, df = new()
    for i in range(230):
        tq = r.random()
        if i < 165:
            X, Z = ox0 + (ox1 - ox0) * tq, oz0
        else:
            X, Z = ox0, oz0 + (oz1 - oz0) * tq
        ln = r.uniform(0.08, 0.42) * (1.0 if r.random() < 0.8 else 0.5)
        px, py = pt(X, AH0 + 0.03, Z)
        mx_, my_ = pt(X + r.normal(0, 0.02), AH0 - ln * 0.5, Z)
        qx, qy = pt(X + r.normal(0, 0.05), AH0 - ln, Z)
        df.line(P([(px, py), (mx_ + r.normal(0, 0.5), my_), (qx + r.normal(0, 1.2), qy)]), fill=255,
                width=max(1, int(round(0.014 * FOC / Z * k))), joint='curve')
    # the lanterns' cords and bodies
    lan_im, dl = new()
    glass_im, dg = new()
    for X, hl, Z in LANTERNS:
        (cx_, top_y) = pt(X, AH0, Z)
        (_, cy) = pt(X, hl, Z)
        sc = FOC / Z
        dl.line(P([(cx_, top_y), (cx_, cy - 0.20 * sc)]), fill=255, width=max(1, int(round(0.012 * sc * k))))
        # cap, body, base
        dl.ellipse(P([(cx_ - 0.025 * sc, cy - 0.235 * sc), (cx_ + 0.025 * sc, cy - 0.185 * sc)]), fill=255)
        dl.polygon(P([(cx_ - 0.09 * sc, cy - 0.12 * sc), (cx_, cy - 0.21 * sc), (cx_ + 0.09 * sc, cy - 0.12 * sc)]), fill=255)
        dl.rectangle(P([(cx_ - 0.085 * sc, cy + 0.10 * sc), (cx_ + 0.085 * sc, cy + 0.135 * sc)]), fill=255)
        dl.polygon(P([(cx_ - 0.05 * sc, cy + 0.135 * sc), (cx_ + 0.05 * sc, cy + 0.135 * sc), (cx_, cy + 0.18 * sc)]), fill=255)
        dg.polygon(P([(cx_ - 0.075 * sc, cy - 0.12 * sc), (cx_ + 0.075 * sc, cy - 0.12 * sc), (cx_ + 0.065 * sc, cy + 0.10 * sc),
                      (cx_ - 0.065 * sc, cy + 0.10 * sc)]), fill=255)
        for bx_ in (-0.028, 0.028):
            dl.line(P([(cx_ + bx_ * sc, cy - 0.12 * sc), (cx_ + bx_ * 0.9 * sc, cy + 0.10 * sc)]), fill=255, width=max(1, int(round(0.010 * sc * k))))
    def mk(im):
        return cv2.resize(np.asarray(im, F) / 255.0, (bw, bh), interpolation=cv2.INTER_AREA)

    rug, cu, post, roof, fri, lan, gla, strk, scr, rib = (mk(a) for a in (rug_im, cush_im, post_im, roof_im, fr_im, lan_im, glass_im, st_im,
                                                                      scr_im, rib_im))
    # light from the lanterns on everything in the box (by distance on the card, a little brighter below them)
    yy, xx = np.mgrid[by0:by1, bx0:bx1].astype(F) + 0.5
    lit = np.zeros((bh, bw), F)
    for X, hl, Z in LANTERNS:
        lx, ly = pt(X, hl, Z)
        sc = FOC / Z
        dd = np.hypot(xx - lx, (yy - ly) * 0.8) / sc
        lit += 0.55 / (0.06 + dd * dd)
    col = np.zeros((bh, bw, 3), F)
    a = np.zeros((bh, bw), F)

    def over(m, c):
        nonlocal col, a
        col = col * (1 - m[..., None]) + c * m[..., None]
        a = a + m * (1 - a)

    # the back screen, warm where the lanterns reach it
    vn = cv2.resize(fbm(8, bw, 90, 2, seed + 6), (bw, bh), interpolation=cv2.INTER_LINEAR)
    scrn = bh_lin('#4E3823') * (0.010 + 0.26 * lit)[..., None] * (0.55 + 0.9 * vn + 0.6 * rib)[..., None]
    over(scr, scrn)
    # the rug: a Sadu-like weave of red, black and cream bands across it, lit by the lanterns
    Zg = bh_dist(yy)
    Xg = (xx - CX) / FOC * Zg
    band = np.mod((Zg - 10.15) / 1.3 * 9.0, 1.0)
    rugc = np.where((band < 0.18)[..., None], bh_lin('#1C120E'), np.where((band < 0.30)[..., None], bh_lin('#D8C9AC'), bh_lin('#93261E')))
    teeth = (np.mod(Xg * 9.0, 1.0) < 0.5) & (band > 0.5) & (band < 0.62)
    rugc = np.where(teeth[..., None], bh_lin('#E2D2B2'), rugc)
    irr = np.zeros_like(Zg)
    for X, hl, Z in LANTERNS:
        d2_ = (Xg - X) ** 2 + hl * hl + (Zg - Z) ** 2
        irr += 2.6 * hl / d2_ ** 1.5
    over(rug, rugc * (irr + 0.01)[..., None])
    over(cu, bh_lin('#7E2019') * (0.02 + 0.9 * lit)[..., None] * (0.8 + 0.2 * np.clip((yy - 680) / 24, 0, 1))[..., None])
    wood = bh_lin('#4A3322')
    over(post, wood * (0.015 + 0.55 * lit)[..., None])
    th = fbm(bh, bw, 30, 3, seed + 5)
    thatch = bh_lin('#3C2B1A') * (0.75 + 0.5 * th)[..., None]
    top_face = bh_ss(0, 1, (pt(0, AH1, oz0)[1] - yy))
    rl = (0.010 + 0.45 * lit * (1 - top_face)) * (1 + 0.9 * strk * roof)
    over(roof, thatch * rl[..., None])
    over(fri, bh_lin('#4B3A22') * (0.012 + 0.55 * lit)[..., None])
    over(lan, bh_lin('#8A6A3A') * (0.03 + 0.9 * lit)[..., None])
    # the lantern glass glows
    glow = np.zeros((bh, bw), F)
    for X, hl, Z in LANTERNS:
        lx, ly = pt(X, hl, Z)
        sc = FOC / Z
        glow += np.exp(-(((xx - lx) / (0.07 * sc)) ** 2 + ((yy - ly) / (0.11 * sc)) ** 2))
    gl = gla * (1 - lan) * (0.55 + 1.7 * glow)
    col = col * (1 - gla[..., None] * (1 - lan[..., None])) + gl[..., None] * WARM
    a = np.maximum(a, gla)
    fullc = np.zeros((H, W, 3), F)
    fulla = np.zeros((H, W), F)
    fullg = np.zeros((H, W, 3), F)
    fullc[by0:by1, bx0:bx1] = col
    fulla[by0:by1, bx0:bx1] = a
    fullg[by0:by1, bx0:bx1] = gl[..., None] * WARM
    return fullc, fulla, fullg


# ------------------------------------------------------------------ the beach
def bh_beach(sky, shore, seed, brk_prof):
    """The sand below the water's edge (linear RGB), its reflectance for the mirrored glow, and the lanterns' pool."""
    y0 = int(shore.min()) - 2
    Y = (np.arange(y0, H, dtype=F) + 0.5)[:, None]
    x = (np.arange(W, dtype=F) + 0.5)[None, :]
    shp = (H - y0, W)
    Z = np.broadcast_to(bh_dist(Y), shp)
    X = (x - CX) / FOC * Z
    Zs = bh_dist(shore)[None, :]
    dsh = np.maximum(Zs - Z, 0)                            # metres up the sand from the water's edge
    wet = np.exp(-dsh / 3.2) * 0.7 + 0.3 * bh_ss(700, 480, np.broadcast_to(x, shp))
    tx = tile_fbm(256, 8, 4, seed + 1)
    patch = bh_tex(tx, X * 55.0, Z * 55.0)
    fine = bh_tex(tx, X * 700.0, Z * 700.0)
    att = np.exp(-(Z * Z / (FOC * HC) * 700.0 / 256.0 * 8.0) ** 2)
    wet = np.clip(wet * (0.85 + 0.3 * patch), 0, 1)
    alb = bh_lin('#78746E')[None, None, :] * (1 - 0.62 * wet)[..., None] * (0.92 + 0.16 * patch + 0.10 * att * (fine - 0.5))[..., None]
    amb = np.array([0.0052, 0.0072, 0.0130], F)
    # the surf's light on the sand, falling off up the beach
    prof = cv2.GaussianBlur(brk_prof[None, :], (0, 0), 60)[0][None, :]
    surf = (0.022 + 0.09 * prof) / (1 + (dsh / 1.2) ** 2)
    # the lanterns' light: cosine over distance squared from each
    lan = np.zeros(shp, F)
    for Xl, hl, Zl in LANTERNS:
        d2 = (X - Xl) ** 2 + hl * hl + (Z - Zl) ** 2
        lan += 2.6 * hl / d2 ** 1.5 * np.exp(-np.sqrt((X - Xl) ** 2 + (Z - Zl) ** 2) / 2.4)
    rad = alb * (amb + surf[..., None] * GLOW * 0.6 + lan[..., None] * WARM)
    # wet sand mirrors the sky softly
    gloss = (0.025 + 0.11 * wet ** 1.5) * (0.8 + 0.4 * patch)
    src = bh_blur(sky, 5.0)
    ym = 2 * HZ - Y - SKY0 - 0.5
    refl = cv2.remap(src, np.broadcast_to(x - 0.5, shp).astype(F), np.broadcast_to(ym, shp).astype(F), cv2.INTER_LINEAR,
                     borderMode=cv2.BORDER_REPLICATE)
    rad = rad + refl * gloss[..., None]
    sand = bh_ss(shore - 0.8, shore + 0.8, np.broadcast_to(Y, shp))
    near = np.exp(-dsh / 1.1)
    return y0, rad.astype(F), sand.astype(F), gloss.astype(F), near.astype(F)


# ------------------------------------------------------------------ finishing
def bh_tone(img):
    """A soft shoulder per channel: bright blue runs into cyan and then white, as on film."""
    return 1.0 - np.exp(-np.maximum(img, 0))


def d_bahr(seed=331):
    sky, bright = bh_sky(seed)
    sky, hmask, htop = bh_headland(sky, seed + 10)
    dh, mast = bh_dhow(SS)
    c0 = -SKY0
    # the dhow and its masthead light go into the sky the sea mirrors
    dcol = bh_lin('#04060A')
    sky[c0:c0 + SKY1] = sky[c0:c0 + SKY1] * (1 - dh[:SKY1, :, None]) + dcol * dh[:SKY1, :, None]
    yy, xx = np.mgrid[0:SKY1, 0:W].astype(F) + 0.5
    ml = np.exp(-((xx - mast[0]) ** 2 + (yy - mast[1]) ** 2) / (2 * 0.75 ** 2)) * 5.0
    sky[c0:c0 + SKY1] += ml[..., None] * MAST
    bright[:SKY1] += ml[..., None] * MAST
    del yy, xx
    img = np.zeros((H, W, 3), F)
    img[:int(HZ)] = sky[c0:c0 + int(HZ)]
    shore = bh_shore(seed + 20)
    y_sea = int(shore.max()) + 6
    sea, fr_sea = bh_sea(sky, seed + 30, y_sea)
    img[int(HZ):y_sea] = sea
    # the headland and the dhow come down a little below the horizon
    hm = hmask[c0 + int(HZ) - 2:c0 + int(HZ) + 4]
    img[int(HZ) - 2:int(HZ) + 4] = img[int(HZ) - 2:int(HZ) + 4] * (1 - hm[..., None]) + sky[c0 + int(HZ) - 2:c0 + int(HZ) + 4] * hm[..., None]
    img = img * (1 - dh[..., None]) + dcol * dh[..., None]
    # the beach
    tex = tile_fbm(256, 16, 4, seed + 40)
    E = np.zeros((H, W, 3), F)          # light given off that reaches the camera
    MS = np.zeros((H, W, 3), F)         # mirrored glow falling on the sand, before the sand's gloss
    brk_prof = np.zeros(W, F)
    # far surf flickering at the foot of the headland
    hx = np.arange(W, dtype=F) + 0.5
    fl = bh_ss(0.52, 0.70, bh_line1(W, 60, seed + 50)) * (hx < 430) * (htop < 1e3)
    for dy_, kk in ((0, 0.55), (1, 0.30), (2, 0.10)):
        E[int(HZ) + dy_] += (fl * kk * 0.7)[:, None] * GLOW
    # lines of surf from the farthest to the nearest
    for wv in WAVES:
        r0, r1, face, fcol, e, mw, ms, fc, brk, lum = bh_surf(wv, seed + 60, tex, shore, fr_sea)
        sl = slice(r0, r1)
        a = face[..., None]
        img[sl] = img[sl] * (1 - a) + fcol * a
        E[sl] *= (1 - a)
        MS[sl] *= (1 - a)
        E[sl] += e + mw
        MS[sl] += ms
        if wv['Z'] < 20:
            brk_prof += brk * lum * wv['k']
    # the swash and the beach
    by0, rad, sand, gloss, near = bh_beach(sky, shore, seed + 70, brk_prof)
    img[by0:] = img[by0:] * (1 - sand[..., None]) + rad * sand[..., None]
    E[by0:] *= (1 - sand[..., None])
    ms_soft = bh_blur(MS, 4.0, 16.0)
    E[by0:] += ms_soft[by0:] * (gloss * 1.6 * sand)[..., None]
    foam = bh_foam_tile(seed + 80)
    sy0, sy1, semit, sheet, sa = bh_swash(shore, seed + 90, foam)
    sl = slice(sy0, sy1)
    E[sl] = E[sl] * (1 - 0.7 * sa[..., None]) + semit[..., None] * (GLOW * 0.85 + np.array([0.05, 0.12, 0.0], F))
    E[sl] += bh_blur(MS, 1.5, 5.0)[sl] * (sheet * 0.55)[..., None]
    img[sl] = img[sl] * (1 - 0.6 * sa[..., None])
    # the wet sand just up from the edge mirrors the glowing water above it, softly
    ys_ = (np.arange(by0, H, dtype=F) + 0.5)[:, None]
    my = 2 * shore[None, :] - ys_ - 0.5
    Esrc = E * bh_ss(shore[None, :] - 120, shore[None, :] - 40, (np.arange(H, dtype=F) + 0.5)[:, None])[..., None]
    mir = cv2.remap(Esrc, np.broadcast_to(np.arange(W, dtype=F)[None, :], my.shape).astype(F), my.astype(F), cv2.INTER_LINEAR,
                    borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    mir = bh_blur(mir, 3.0, 10.0) * (near ** 2 * sand * 0.55 * bh_ss(shore[None, :], shore[None, :] + 4, ys_))[..., None]
    E[by0:] += mir
    # footprints
    fy0, fy1, fx0, fx1, fe = bh_feet(seed + 100)
    fsand = sand[fy0 - by0:fy1 - by0, fx0:fx1]
    E[fy0:fy1, fx0:fx1] += (fe * fsand * 0.30)[..., None] * (GLOW * 0.9 + np.array([0.02, 0.10, 0.0], F))
    # the shade with its lanterns stands in front of everything on the right
    ac, aa, ag = bh_arish(seed + 110)
    img = img * (1 - aa[..., None]) + ac * aa[..., None]
    E = E * (1 - aa[..., None])
    # bloom round the glow and the lights
    L = E + bright + ag * 0.6
    bloom = bh_blur(L, 1.6) * 0.26 + bh_blur(L, 6.0) * 0.22 + bh_blur(L, 20.0) * 0.16 + bh_blur(L, 64.0) * 0.10
    img = img + E + bloom
    img = np.power(bh_tone(img * 1.05), 1 / 2.2)
    return finish(img.astype(F), 0.16, 0.010, seed + 9)
