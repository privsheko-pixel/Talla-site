"""Invitation background, part AN: «عود الطرب», an Egyptian oud on oxblood velvet on a tarab night (Egyptian; katb,
wedding).

A handmade oud of the kind made in the workshops of Muhammad Ali Street lies on its back on rumpled oxblood velvet,
rolled onto the side of its bowl, its neck rising to the right and leaving the card. The pale spruce soundboard is
book-matched (fine straight grain, tighter toward the joint, a little silk across it) under an old honey varnish that
deepens toward the rim; round it runs a purfling of a rosewood binding, bone and ebony lines, a herringbone of maple
and rosewood and a thread of mother-of-pearl. One big rosette («القمرية») of carved fretwork (an eight-point star of
two squares, a ring of sixteen interlaced circles and an outer arcade of pointed arches, in a marquetry ring with
pearl dots) sits under the strings toward the neck, two small eight-point ones lower down either side; a figured
rosewood pickguard with a pearl line and a little inlaid star lies between them, and the low rosewood bridge with
rounded ears sits near the tail. Eleven strings (a single bass and five pairs: three wound, three nylon) run from the
bridge over the ebony fingerboard and the bone nut into the pegbox, bent sharply back, its pegs (paddle heads turned
every which way, a bone dot on each) six a side. The bowl shows as a band of alternating maple and rosewood staves with
bone fillets. A tortoiseshell risha lies across the strings. A sprig of Arabian jasmine «فل» (three open semi-double
flowers, a cluster of buds, glossy leaves) lies beside the body, with a fallen flower and bud by the neck. A shaded
lamp up and off to the left throws a warm pool over the instrument and the folds round it and leaves the top of the
card dark for the words; a weak warm kicker from the lower right lights the staves; a few gold specks float in the
beam.

How it is drawn. The instrument lies with its axis in the picture plane and the camera looks straight down, so every
view ray stays in one cross-section of it: each sample knows how far along the axis it is (a) and its offset across
(s), and the hits are solved in 2-D. The bowl and the back of the neck are half-ellipses (half-width and depth from a
pear-shaped profile), hit analytically, each stave a slightly flattened facet; the soundboard is a plane carrying a
height map (bridge, fingerboard end) that the ray marches through, and everything painted on it is drawn once in the
board's own coordinates (od_maps) and looked up per sample, so the rosettes and purfling foreshorten correctly. Through
the openings the ray passes the fretwork's cut edge and sees the dark inside, lit in patches where the lamp shines in
through the same holes. The strings are cylinders over that (a glint where the light's half-vector is square to
them), with their shadows, the bridge's and the plectrum's projected onto the board along the lamp direction; the
pegbox and pegs are splatted points. All of it is a small G-buffer, shaded once (lamp spot, Blinn varnish highlights,
kicker, a mother-of-pearl colour play). The cast shadow on the velvet is marched over the instrument's height toward
the lamp. OUD_SS=1 renders a fast preview.
"""
import os
import numpy as np
import cv2
from PIL import Image, ImageDraw
from scipy.interpolate import PchipInterpolator
from kit import *  # noqa: F401,F403
from kit import H, W, C, F, fbm, blur, comp, grid, rng, finish
from designs_g import sstep

OD_SS = int(os.environ.get('OUD_SS', '2'))            # supersampling of the instrument (1 for a fast preview)

# ------------------------------------------------------------------ the instrument (cm)
OD_LB, OD_WM, OD_TM = 48.5, 18.2, 0.37                # body: length, half-width at the widest, where (from the tail)
OD_LN, OD_TF = 20.0, 0.5                              # neck length (body joint to nut), fingerboard thickness
OD_AN = OD_LB + OD_LN                                 # the nut
OD_LP, OD_BETA = 19.0, np.radians(54.0)               # pegbox length, and how far it is bent back
OD_BR = 8.0                                           # bridge (middle of it, from the tail)
OD_FE = 41.6                                          # the fingerboard runs down onto the soundboard to here
OD_ROSE = (33.2, 0.0, 4.5)                            # the big rosette (a, b, radius of the opening)
OD_ROSE2 = ((21.4, 8.6, 2.15), (21.4, -8.6, 2.15))    # the two small ones
OD_NS = 21                                            # staves in the bowl
# six courses from the bass side (-b, nearest the player's face) to the treble side: b at the bridge, b at the nut,
# diameter (cm), wound (metal) or nylon; the bass is single, the rest are pairs
OD_COURSES = ((-3.30, -1.64, 0.120, 1, 1), (-1.98, -0.98, 0.105, 1, 2), (-0.66, -0.33, 0.095, 1, 2),
              (0.66, 0.33, 0.092, 0, 2), (1.98, 0.98, 0.082, 0, 2), (3.28, 1.63, 0.072, 0, 2))

# ------------------------------------------------------------------ where it lies on the card (px)
OD_K = 12.0                                           # px per cm
OD_TAIL = (110.0, 1372.0)                             # the tail end of the body, on its axis
OD_TH = np.radians(-21.0)                             # the axis, tail to neck, in the picture
OD_RHO = np.radians(-41.0)                            # rolled onto the side of its bowl
OD_Z0 = 18.7 * OD_K                                   # the axis above the velvet
OD_LAMP = np.array([-360.0, 600.0, 1250.0], F)           # key: a shaded lamp up and off to the left, aimed at the oud
OD_AIM = np.array([380.0, 1300.0, 0.0], F)
OD_KICK = np.array([1400.0, 2100.0, 300.0], F)        # a warm kicker low on the right, off a wall
OD_WARM = np.array([1.0, 0.84, 0.62], F)
OD_WIN = (900, 1600)                                  # card rows the instrument is drawn in

# local maps of the soundboard, fingerboard and neck top: a along columns, b along rows
OD_LA0, OD_LA1 = -0.6, OD_AN + 0.6
OD_LB0, OD_LB1 = -OD_WM - 0.6, OD_WM + 0.6
OD_RES = 24.0 if OD_SS > 1 else 14.0                  # local map px per cm


def od_profile():
    """Half-width w(a) and depth d(a) of the body and neck (cm)."""
    up = PchipInterpolator([0.0, 0.175, 0.333, 0.49, 0.65, 0.79, 0.90, 0.96, 1.0],
                           [1.0, 0.983, 0.93, 0.835, 0.69, 0.505, 0.33, 0.215, 0.157])

    def w(a):
        a = np.asarray(a, F)
        t = a / OD_LB
        lo = OD_WM * np.sqrt(np.clip(1 - ((OD_TM - t) / OD_TM) ** 2, 0, 1))
        hi = OD_WM * up(np.clip((t - OD_TM) / (1 - OD_TM), 0, 1)).astype(F)
        neck = 0.157 * OD_WM + (2.2 - 0.157 * OD_WM) * np.clip((a - OD_LB) / OD_LN, 0, 1)
        out = np.where(t <= OD_TM, lo, hi)
        return np.where(a > OD_LB, neck, out).astype(F)

    def d(a):
        a = np.asarray(a, F)
        body = w(np.minimum(a, OD_LB)) * 1.02
        neck = 2.92 + (2.3 - 2.92) * np.clip((a - OD_LB) / OD_LN, 0, 1)
        return np.where(a > OD_LB, neck, body).astype(F)
    return w, d


OD_W, OD_D = od_profile()


def od_wf(a):
    """Half-width of the fingerboard: the neck's, a little wider where it runs onto the soundboard."""
    a = np.asarray(a, F)
    return np.where(a < OD_LB, 0.157 * OD_WM + 0.035 * (OD_LB - a), OD_W(np.maximum(a, OD_LB))).astype(F)


def od_frame():
    """The instrument's axes in the world (x right, y down the card, z up off the velvet): a (tail to neck), b (across
    the soundboard) and c (out of the soundboard, toward the strings)."""
    u = np.array([np.cos(OD_TH), np.sin(OD_TH), 0.0], F)
    vp = np.array([-np.sin(OD_TH), np.cos(OD_TH), 0.0], F)
    z = np.array([0.0, 0.0, 1.0], F)
    N = np.cos(OD_RHO) * z + np.sin(OD_RHO) * vp
    B = np.cos(OD_RHO) * vp - np.sin(OD_RHO) * z
    return u, B, N, vp


OD_U, OD_B, OD_N, OD_VP = od_frame()
OD_SR, OD_CR = float(np.sin(OD_RHO)), float(np.cos(OD_RHO))


def od_world(a, b, c):
    """Local cm -> card px (x, y) and height z (px)."""
    a, b, c = (np.asarray(v, F) for v in (a, b, c))
    x = OD_TAIL[0] + OD_K * (a * OD_U[0] + b * OD_B[0] + c * OD_N[0])
    y = OD_TAIL[1] + OD_K * (a * OD_U[1] + b * OD_B[1] + c * OD_N[1])
    z = OD_Z0 + OD_K * (a * OD_U[2] + b * OD_B[2] + c * OD_N[2])
    return x, y, z


def od_tow(na, nb, nc):
    """Local vector components -> world vectors (stacked on the last axis)."""
    return (na[..., None] * OD_U + nb[..., None] * OD_B + nc[..., None] * OD_N).astype(F)


def od_light_local(P):
    """Direction to the key lamp from a world point, in the instrument's axes."""
    l = OD_LAMP - np.asarray(P, F)
    l = l / np.linalg.norm(l)
    return float(l @ OD_U), float(l @ OD_B), float(l @ OD_N)


# ------------------------------------------------------------------ local maps
def od_lshape():
    return int(round((OD_LB1 - OD_LB0) * OD_RES)), int(round((OD_LA1 - OD_LA0) * OD_RES))


def od_lgrid():
    nb, na = od_lshape()
    a = OD_LA0 + (np.arange(na, dtype=F) + 0.5) / OD_RES
    b = OD_LB0 + (np.arange(nb, dtype=F) + 0.5) / OD_RES
    return np.meshgrid(a, b)


def od_ldraw(fn, ss=3):
    """Draw in white in local cm: fn(draw, T, k) with T(a, b) -> canvas px and k = canvas px per cm."""
    nb, na = od_lshape()
    im = Image.new('L', (na * ss, nb * ss), 0)
    k = OD_RES * ss
    T = lambda a, b: ((a - OD_LA0) * k, (b - OD_LB0) * k)
    fn(ImageDraw.Draw(im), T, k)
    return np.asarray(im.resize((na, nb), Image.BOX)).astype(F) / 255


def od_sample(m, a, b, border=0.0, nearest=False):
    """Look up a local map at (a, b) cm, for arrays of any shape (remap wants 2-D maps under 32767 a side)."""
    shp = np.shape(a)
    mx = ((np.ravel(a) - OD_LA0) * OD_RES - 0.5).astype(F)
    my = ((np.ravel(b) - OD_LB0) * OD_RES - 0.5).astype(F)
    n = mx.size
    cols = 4096
    rows = max(1, -(-n // cols))
    pad = rows * cols - n
    mx = np.concatenate([mx, np.zeros(pad, F)]).reshape(rows, cols)
    my = np.concatenate([my, np.zeros(pad, F)]).reshape(rows, cols)
    out = cv2.remap(m, mx, my, cv2.INTER_NEAREST if nearest else cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT,
                    borderValue=border)
    out = out.reshape((rows * cols,) + m.shape[2:])[:n]
    return out.reshape(shp + m.shape[2:])


def od_shift(m, da, db):
    """Shift a local map by (da, db) cm."""
    M_ = np.float32([[1, 0, da * OD_RES], [0, 1, db * OD_RES]])
    return cv2.warpAffine(m, M_, (m.shape[1], m.shape[0]), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)


def od_circle(d, T, k, ac, bc, r, w, n=None, fill=None):
    n = n or max(48, int(r * 40))
    pts = [T(ac + r * np.cos(t), bc + r * np.sin(t)) for t in np.linspace(0, 2 * np.pi, n + 1)]
    if fill is not None:
        d.polygon(pts, fill=fill)
    else:
        d.line(pts, fill=255, width=max(1, int(round(w * k))), joint='curve')


def od_lines(d, T, k, segs, w):
    for seg in segs:
        d.line([T(*p) for p in seg], fill=255, width=max(1, int(round(w * k))), joint='curve')


def od_rose_big(d, T, k, ac, bc, R):
    """The big rosette's fretwork, drawn as its wooden straps: rings, an eight-point star of two squares in the
    middle, a ring of sixteen interlaced circles, and an outer arcade of twenty-four pointed arches."""
    pol = lambda r, t: (ac + r * np.cos(t), bc + r * np.sin(t))
    od_circle(d, T, k, ac, bc, R, 0.34)
    od_circle(d, T, k, ac, bc, 3.06, 0.17)
    od_circle(d, T, k, ac, bc, 1.52, 0.15)
    od_circle(d, T, k, ac, bc, 0.46, 0.13)
    od_circle(d, T, k, ac, bc, 0.16, 0, fill=255)
    for rot in (0.0, np.pi / 4):
        sq = [pol(1.50, rot + np.pi / 4 + i * np.pi / 2) for i in range(5)]
        od_lines(d, T, k, [sq], 0.12)
    for i in range(8):
        t = i * np.pi / 4 + np.pi / 8
        od_lines(d, T, k, [[pol(0.46, t), pol(1.12, t)]], 0.10)
    segs = []
    for i in range(16):
        t = i * np.pi / 8
        cx, cy = pol(2.29, t)
        segs.append([(cx + 0.92 * np.cos(q), cy + 0.92 * np.sin(q)) for q in np.linspace(0, 2 * np.pi, 41)])
    od_lines(d, T, k, segs, 0.11)
    arc = []
    for i in range(24):
        t0, t1 = i * np.pi / 12, (i + 1) * np.pi / 12
        tm = (t0 + t1) / 2
        arc.append([pol(3.06, t0), pol(3.98, t0)])
        # a pointed arch between the two piers, springing at r = 3.72 and peaking at r = 4.32
        left = [pol(3.72 + 0.60 * np.sin(np.pi / 2 * q) ** 1.3, t0 + (tm - t0) * q) for q in np.linspace(0, 1, 9)]
        right = [pol(3.72 + 0.60 * np.sin(np.pi / 2 * q) ** 1.3, t1 - (t1 - tm) * q) for q in np.linspace(0, 1, 9)]
        arc.append(left)
        arc.append(right)
        arc.append([pol(3.34, tm), pol(3.52, tm)])
    od_lines(d, T, k, arc, 0.10)


def od_rose_small(d, T, k, ac, bc, R):
    """A small rosette: an eight-point star {8/3} round a little ring, ribs out to the rim."""
    pol = lambda r, t: (ac + r * np.cos(t), bc + r * np.sin(t))
    od_circle(d, T, k, ac, bc, R, 0.30)
    od_circle(d, T, k, ac, bc, 0.62, 0.11)
    od_circle(d, T, k, ac, bc, 0.12, 0, fill=255)
    star = [pol(R - 0.1, (i * 3 % 8) * np.pi / 4 + np.pi / 8) for i in range(9)]
    od_lines(d, T, k, [star], 0.11)
    for i in range(8):
        t = i * np.pi / 4
        od_lines(d, T, k, [[pol(0.62, t), pol(R, t)]], 0.09)


def od_spline(pts, n=12):
    """Closed Catmull-Rom spline through points."""
    P_ = np.asarray(pts, F)
    out = []
    m = len(P_)
    for i in range(m):
        p0, p1, p2, p3 = P_[(i - 1) % m], P_[i], P_[(i + 1) % m], P_[(i + 2) % m]
        for t in np.linspace(0, 1, n, endpoint=False):
            t2, t3 = t * t, t * t * t
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    return [tuple(p) for p in out]


def od_guard_pts():
    half = [(9.15, 0.0), (9.05, 1.6), (9.3, 3.0), (9.95, 4.05), (11.1, 4.7), (12.9, 4.85), (14.9, 4.5), (16.8, 3.85),
            (18.5, 3.2), (19.9, 2.8), (21.2, 2.62), (22.5, 2.25), (23.7, 1.55), (24.7, 0.78), (25.3, 0.0)]
    pts = half + [(a, -b) for a, b in half[-2:0:-1]]
    return od_spline(pts, 8)


def od_bridge_draw(d, T, k):
    """The bridge's outline: a straight bar with a rounded ear at each end and a small bead beyond it."""
    d.rounded_rectangle([*T(OD_BR - 0.66, -7.1), *T(OD_BR + 0.66, 7.1)], radius=0.3 * k, fill=255)
    for sg in (-1, 1):
        x0, y0 = T(OD_BR - 0.82, sg * 7.35 - 0.92)
        x1, y1 = T(OD_BR + 0.82, sg * 7.35 + 0.92)
        d.ellipse([x0, y0, x1, y1], fill=255)
        x0, y0 = T(OD_BR - 0.34, sg * 8.55 - 0.36)
        x1, y1 = T(OD_BR + 0.34, sg * 8.55 + 0.36)
        d.ellipse([x0, y0, x1, y1], fill=255)


def od_maps(seed):
    """Everything painted on or set into the soundboard and the fingerboard, in local cm: albedo, height above the
    soundboard, gloss, openings, mother-of-pearl, and a key for the material."""
    r = rng(seed)
    nb, na = od_lshape()
    A_, B_ = od_lgrid()
    w = OD_W(np.clip(A_, 0, OD_LB))
    board = ((A_ >= 0) & (A_ <= OD_LB) & (np.abs(B_) <= w)).astype(np.uint8)
    edge = cv2.distanceTransform(board, cv2.DIST_L2, 5).astype(F) / OD_RES        # cm in from the rim

    # ---- spruce, book-matched: fine straight grain, tighter toward the joint, waving a little; silk across it
    prof_b = np.linspace(0, OD_WM + 1, 6000, dtype=F)
    lines = []
    x = 0.16
    while x < OD_WM + 1:
        lines.append(x)
        x += (0.10 + 0.075 * x / OD_WM) * r.uniform(0.75, 1.3)
    lines = np.array(lines, F)
    idx = np.clip(np.searchsorted(lines, prof_b) - 1, 0, len(lines) - 2)
    ph = np.clip((prof_b - lines[idx]) / (lines[idx + 1] - lines[idx]), 0, 1)
    late = np.exp(-((1 - ph) / 0.16)) + 0.35 * np.exp(-(ph / 0.05))
    dens = r.uniform(0.6, 1.0, len(lines)).astype(F)[idx] * np.clip((prof_b - 0.05) / 0.8, 0.12, 1)
    wave = 0.035 * np.sin(A_ * 0.55 + 1.3) + 0.06 * (fbm(nb, na, 4, 3, seed + 1) - 0.5)
    g = np.interp(np.abs(B_) + wave, prof_b, late * dens).astype(F)
    silk = sstep(0.62, 0.9, fbm(nb, na, 70, 2, seed + 2)) * (0.6 + 0.4 * np.sin(A_ * 9.0 + 3 * fbm(nb, na, 6, 2, seed + 3)))
    tone = fbm(nb, na, 3, 3, seed + 4)
    early, latec = C('#ECCD93'), C('#B98A4E')
    spruce = early[None, None] * (1 - 0.55 * g)[..., None] + latec[None, None] * (0.55 * g)[..., None]
    spruce = spruce * (0.95 + 0.07 * tone + 0.035 * silk)[..., None]
    # aged varnish: deeper and warmer toward the rim and the tail
    age = np.exp(-edge / 2.8) * 0.16 + np.exp(-np.clip(A_, 0, None) / 9.0) * 0.06
    alb = spruce * (1 - age)[..., None] * np.array([1.0, 0.95, 0.86], F) ** (1 + 3 * age[..., None])
    gloss = np.full((nb, na), 0.55, F)
    mop = np.zeros((nb, na), F)
    kind = np.zeros((nb, na), F)

    # ---- purfling round the rim: binding, light and dark lines, a herringbone of maple and rosewood, mother-of-pearl
    arc = np.cumsum(np.sqrt(1 + np.gradient(OD_W(np.linspace(0, OD_LB, 2000)), OD_LB / 2000) ** 2)) * OD_LB / 2000
    S = np.interp(np.clip(A_, 0, OD_LB), np.linspace(0, OD_LB, 2000), arc).astype(F) * np.sign(B_ + 1e-4)
    MAPLE, ROSE, EBONY, BONE = C('#E3C28A'), C('#4A2114'), C('#1A0F0B'), C('#F1E7D4')
    band = lambda e0, e1: (edge >= e0) & (edge < e1) & (board > 0)
    herr = (np.mod(S / 0.34 + np.abs(edge - 0.54) / 0.46, 1.0) < 0.5)
    alb = np.where(band(0, 0.17)[..., None], ROSE * 0.75, alb)
    alb = np.where(band(0.17, 0.24)[..., None], BONE, alb)
    alb = np.where(band(0.24, 0.30)[..., None], EBONY, alb)
    alb = np.where((band(0.30, 0.78) & herr)[..., None], MAPLE, alb)
    alb = np.where((band(0.30, 0.78) & ~herr)[..., None], ROSE, alb)
    alb = np.where(band(0.78, 0.84)[..., None], EBONY, alb)
    alb = np.where(band(0.84, 0.97)[..., None], BONE, alb)
    alb = np.where(band(0.97, 1.03)[..., None], EBONY, alb)
    mop = np.where(band(0.84, 0.97), 1.0, mop)
    gloss = np.where(band(0, 1.03), 0.75, gloss)

    # ---- the rosettes: a marquetry ring round each opening, and the carved fretwork in it
    holes = np.zeros((nb, na), F)
    for (ac, bc, R), big in [(OD_ROSE, True)] + [(q, False) for q in OD_ROSE2]:
        rr = np.hypot(A_ - ac, B_ - bc)
        th = np.arctan2(B_ - bc, A_ - ac)
        n = 110 if big else 60
        rope = np.mod(th * n / (2 * np.pi) + (rr - R) / 0.42, 1.0) < 0.5
        ring = lambda e0, e1: (rr >= R + e0) & (rr < R + e1)
        alb = np.where(ring(0.10, 0.18)[..., None], EBONY, alb)
        alb = np.where((ring(0.18, 0.60) & rope)[..., None], MAPLE, alb)
        alb = np.where((ring(0.18, 0.60) & ~rope)[..., None], ROSE, alb)
        alb = np.where(ring(0.60, 0.67)[..., None], EBONY, alb)
        alb = np.where(ring(0.67, 0.80)[..., None], BONE, alb)
        alb = np.where(ring(0.80, 0.86)[..., None], EBONY, alb)
        mop = np.where(ring(0.67, 0.80), 1.0, mop)
        gloss = np.where(ring(0.10, 0.86), 0.75, gloss)
        if big:
            dots = od_ldraw(lambda d, T, k: [od_circle(d, T, k, ac + (R + 1.22) * np.cos(t), bc + (R + 1.22) * np.sin(t), 0.13, 0, fill=255)
                                             for t in np.linspace(0, 2 * np.pi, 33)[:-1]])
            alb = comp(alb, BONE[None, None] + np.zeros_like(alb), dots)
            mop = np.maximum(mop, dots)
        fret = od_ldraw(lambda d, T, k: (od_rose_big if big else od_rose_small)(d, T, k, ac, bc, R))
        inside = np.clip((R - rr) * OD_RES + 0.5, 0, 1)
        holes = np.maximum(holes, inside * (1 - fret))
        # the fretwork is cut from a darker, warmer piece set under the opening
        alb = comp(alb, alb * np.array([0.80, 0.66, 0.50], F), inside * fret)

    # ---- the pickguard: figured rosewood, a fine mother-of-pearl line round it and a little inlaid star at its tip
    gp = od_guard_pts()
    guard = od_ldraw(lambda d, T, k: d.polygon([T(a, b) for a, b in gp], fill=255))
    gfig = fbm(nb, na, 9, 3, seed + 6)
    gwood = ramp(np.clip(0.35 + 0.5 * (gfig - 0.5) + 0.25 * np.sin(A_ * 3.1 + gfig * 9) ** 8, 0, 1),
                 [(0, (34, 14, 8)), (0.5, (66, 30, 16)), (1, (112, 58, 30))])
    alb = comp(alb, gwood, guard)
    gin = cv2.distanceTransform((guard > 0.5).astype(np.uint8), cv2.DIST_L2, 5) / OD_RES
    gl = ((gin > 0.22) & (gin < 0.32)).astype(F) * guard
    star = od_ldraw(lambda d, T, k: d.polygon([T(a, b) for a, b in [(22.7 + (0.75 if i % 2 == 0 else 0.3) * np.cos(i * np.pi / 8),
                                                                       (0.75 if i % 2 == 0 else 0.3) * np.sin(i * np.pi / 8)) for i in range(16)]], fill=255))
    alb = comp(alb, BONE[None, None] + np.zeros_like(alb), np.maximum(gl, star))
    mop = np.maximum(mop, np.maximum(gl, star))
    gloss = np.where(guard > 0.5, 0.8, gloss)
    kind = np.where(guard > 0.5, 2.0, kind)

    # ---- the bridge: rosewood, low and rounded, with curled ends
    bm = od_ldraw(od_bridge_draw)
    bdist = cv2.distanceTransform((bm > 0.5).astype(np.uint8), cv2.DIST_L2, 5) / OD_RES
    bh = 0.62 * np.clip(1 - (np.clip(np.abs(B_) - 6.6, 0, None) / 2.6) ** 1.2, 0.3, 1)
    hgt = bm * bh * sstep(0.0, 0.2, bdist) * (1 - 0.28 * ((A_ - OD_BR) / 0.7) ** 2)
    bwood = ramp(np.clip(0.45 + 0.4 * (fbm(nb, na, 20, 3, seed + 7) - 0.5) + 0.2 * np.sin(B_ * 7 + 5 * gfig) ** 6, 0, 1),
                 [(0, (24, 11, 7)), (0.5, (52, 24, 13)), (1, (92, 46, 24))])
    alb = comp(alb, bwood, bm)
    gloss = np.where(bm > 0.5, 0.45, gloss)
    kind = np.where(bm > 0.5, 3.0, kind)

    # ---- the fingerboard: ebony, from the nut down onto the soundboard with a rounded end
    def fb_fn(d, T, k):
        aa = np.linspace(OD_FE + 1.3, OD_AN, 60)
        up_ = [T(a, float(od_wf(a))) for a in aa]
        dn = [T(a, -float(od_wf(a))) for a in aa[::-1]]
        wE = float(od_wf(OD_FE + 1.3))
        end = [T(OD_FE + 1.3 - 1.3 * np.sin(t), -wE * np.cos(t)) for t in np.linspace(0, np.pi, 30)]
        d.polygon(up_ + dn + end, fill=255)
    fbm_ = od_ldraw(fb_fn)
    ebony = ramp(np.clip(0.35 + 0.6 * (cv2.resize(fbm(nb, max(8, na // 30), 60, 3, seed + 8), (na, nb)) - 0.5), 0, 1),
                 [(0, (12, 8, 7)), (0.6, (26, 17, 13)), (1, (48, 30, 20))])
    alb = comp(alb, ebony, fbm_)
    fdist = cv2.distanceTransform((fbm_ > 0.5).astype(np.uint8), cv2.DIST_L2, 5) / OD_RES
    hgt = np.maximum(hgt, fbm_ * OD_TF * (0.82 + 0.18 * sstep(0.0, 0.12, fdist)))
    gloss = np.where(fbm_ > 0.5, 0.5, gloss)
    kind = np.where(fbm_ > 0.5, 4.0, kind)
    hgt = blur(hgt, 0.6)
    mop = mop * (1 - fbm_) * (1 - bm)
    return dict(alb=np.clip(alb, 0, 1).astype(F), hgt=hgt.astype(F), gloss=gloss, mop=mop, holes=holes.astype(F),
                kind=kind, fb=fbm_, bridge=bm, guard=guard)


# ------------------------------------------------------------------ strings
def od_strings():
    """Every string as (b at bridge, b at nut, radius cm, wound)."""
    out = []
    for bb, bn, dia, wound, n in OD_COURSES:
        offs = (0.0,) if n == 1 else (-1.0, 1.0)
        for o in offs:
            out.append((bb + o * 0.20, bn + o * 0.095, dia / 2, wound))
    return out


OD_SA, OD_SC0 = OD_BR + 0.62, 0.50                    # where the strings leave the bridge, and their height there
OD_SC1 = OD_TF + 0.32                                 # their height at the nut


def od_string_at(a, sb, sn):
    """Lateral position and height of a string at axial position a."""
    t = (a - OD_SA) / (OD_AN - OD_SA)
    return sb + (sn - sb) * t, OD_SC0 + (OD_SC1 - OD_SC0) * t


def od_shadow_map(maps, seed):
    """Light let through onto the soundboard and fingerboard: the strings', the bridge's, the fingerboard's and the
    plectrum's shadows from the key lamp (a shade a hand wide, so they soften with height)."""
    la, lb, lc = od_light_local(od_world(25.0, 0.0, 0.0))
    sa, sb_ = -la / lc, -lb / lc
    S = np.ones(maps['hgt'].shape, F)
    # strings onto the soundboard (and onto the fingerboard where it is under them)
    for base in (0.0, OD_TF):
        def fn(d, T, k):
            for bb, bn, rad, wound in od_strings():
                pts = []
                for a in np.linspace(OD_SA, OD_AN, 40):
                    b, c = od_string_at(a, bb, bn)
                    h = c - base
                    pts.append(T(a + h * sa, b + h * sb_))
                d.line(pts, fill=255, width=max(1, int(round(2 * rad * k * 1.5))))
        m = od_ldraw(fn)
        m = np.clip(blur(m, 0.05 * OD_RES) * 1.3, 0, 1)
        where = maps['fb'] if base > 0 else (1 - maps['fb'])
        S = S * (1 - 0.78 * m * where)
    for key, h in (('bridge', 0.5), ('fb', OD_TF)):
        m = od_shift(maps[key], h * sa, h * sb_)
        m = blur(np.clip(m - maps[key], 0, 1), 0.07 * OD_RES)
        S = S * (1 - 0.55 * m)
    return S


# ------------------------------------------------------------------ the plectrum (risha)
OD_RISHA = dict(a=16.2, b=0.3, ang=np.radians(57.0), L=13.6, wid=0.95)


def od_risha_mask():
    """Outline of the long thin plectrum lying across the strings, in local cm, and its length coordinate."""
    q = OD_RISHA
    ca, sa = np.cos(q['ang']), np.sin(q['ang'])

    def fn(d, T, k):
        pts = []
        n = 40
        for i in range(n + 1):
            t = -1 + 2 * i / n
            half = q['wid'] / 2 * (1 - abs(t) ** 2.4) ** 0.55 * (1 - 0.18 * t)
            pts.append((t * q['L'] / 2, half))
        pts = pts + [(x, -y) for x, y in pts[::-1]]
        d.polygon([T(q['a'] + x * ca - y * sa, q['b'] + x * sa + y * ca) for x, y in pts], fill=255)
    m = od_ldraw(fn)
    A_, B_ = od_lgrid()
    along = ((A_ - q['a']) * ca + (B_ - q['b']) * sa) / (q['L'] / 2)
    return m, along


def od_risha_height(along):
    """Height of the plectrum's underside: resting on the strings, its ends drooping a little."""
    top = max(od_string_at(OD_RISHA['a'], 0, 0)[1] + 0.06, 0.55)
    return top - 0.25 * np.clip(np.abs(along) - 0.55, 0, None) ** 2


# ------------------------------------------------------------------ the body, the neck and what lies on them
def od_trace(X, Y, maps, rmask, ralong, seed):
    """Per sample: nearest surface of the body, neck, fingerboard, strings and plectrum along the view ray. Returns a
    G-buffer: z (px above the velvet), world normal, albedo, gloss, specular power, mother-of-pearl, opening light,
    and coverage."""
    shp = X.shape
    sr, cr = OD_SR, OD_CR
    rx, ry = X - OD_TAIL[0], Y - OD_TAIL[1]
    a = (rx * OD_U[0] + ry * OD_U[1]) / OD_K
    s = (rx * OD_VP[0] + ry * OD_VP[1]) / OD_K
    del rx, ry
    ac = np.clip(a, 0, OD_AN)
    w, d = OD_W(ac), OD_D(ac)
    inside = (a >= 0) & (a <= OD_AN)
    zl = np.full(shp, -np.inf, F)
    part = np.zeros(shp, np.int8)

    # the bowl and the back of the neck: half-ellipse cross-sections
    zb, phi = od_ellipse_hit(s, w, d)
    zb = np.where(inside, zb, -np.inf)
    take = zb > zl
    zl = np.where(take, zb, zl)
    part[take] = np.where(a[take] <= OD_LB, 2, 4)

    # the soundboard with what stands on it (bridge, fingerboard end): march down the ray through the height map
    body = inside & (a <= OD_LB)
    hit_c = np.full(shp, -1.0, F)
    steps = np.linspace(0.75, 0.0, 16)
    for c in steps:
        bb = (s - c * sr) / cr
        h = od_sample(maps['hgt'], a, bb)
        new = body & (hit_c < 0) & (h >= c - 1e-4) & (np.abs(bb) <= w + 0.02)
        hit_c = np.where(new, c, hit_c)
    # refine: one step back up, then bisect
    lo, hi = hit_c.copy(), np.minimum(hit_c + (steps[0] - steps[1]), 0.75)
    for _ in range(5):
        mid = (lo + hi) / 2
        bb = (s - mid * sr) / cr
        h = od_sample(maps['hgt'], a, bb)
        under = h >= mid
        lo, hi = np.where(under, mid, lo), np.where(under, hi, mid)
    hc = np.where(hit_c >= 0, np.maximum(lo, 0), -1)
    bsb = (s - np.maximum(hc, 0) * sr) / cr
    zsb = -bsb * sr + np.maximum(hc, 0) * cr
    sb_ok = body & (hit_c >= 0) & (np.abs(bsb) <= w)
    take = sb_ok & (zsb > zl)
    zl = np.where(take, zsb, zl)
    part[take] = 1

    # the fingerboard over the neck: a flat top and its edge, and the bone nut at the end
    neck = inside & (a > OD_LB)
    nut = (a > OD_AN - 0.45)
    tf = np.where(nut, OD_TF + 0.36, OD_TF)
    wn = OD_W(ac)
    bt = (s - tf * sr) / cr
    ztop = -bt * sr + tf * cr
    take = neck & (np.abs(bt) <= wn) & (ztop > zl)
    zl = np.where(take, ztop, zl)
    part[take] = np.where(nut[take], 6, 3)
    for sg in (-1.0, 1.0):
        cs = (s - sg * wn * cr) / sr
        zs = -sg * wn * sr + cs * cr
        take = neck & (cs >= 0) & (cs <= tf) & (zs > zl)
        zl = np.where(take, zs, zl)
        part[take] = np.where(nut[take], 6, 5)

    # ---- the G-buffer
    alb = np.zeros(shp + (3,), F)
    nrm = np.zeros(shp + (3,), F)
    gloss = np.zeros(shp, F)
    pw = np.full(shp, 900.0, F)
    mop = np.zeros(shp, F)
    glow = np.zeros(shp, F)
    shadow_l = np.ones(shp, F)

    # soundboard
    m = part == 1
    am, bm_, hcm = a[m], bsb[m], np.maximum(hc[m], 0)
    alb[m] = od_sample(maps['alb'], am, bm_)
    gloss[m] = od_sample(maps['gloss'], am, bm_)
    mop[m] = od_sample(maps['mop'], am, bm_)
    shadow_l[m] = od_sample(maps['shadow'], am, bm_, 1.0)
    e = 1.0 / OD_RES
    hx = (od_sample(maps['hgt'], am + e, bm_) - od_sample(maps['hgt'], am - e, bm_)) / (2 * e)
    hy = (od_sample(maps['hgt'], am, bm_ + e) - od_sample(maps['hgt'], am, bm_ - e)) / (2 * e)
    ln = np.stack([-hx, -hy, np.ones_like(hx)], -1)
    ln /= np.linalg.norm(ln, axis=-1, keepdims=True)
    nrm[m] = od_tow(ln[:, 0], ln[:, 1], ln[:, 2])
    # the openings: look in past the fretwork's edge, to the dark inside lit in patches through the holes
    hole = od_sample(maps['holes'], am, bm_) * (hcm < 0.02)
    if hole.any():
        la, lb, lc = od_light_local(od_world(OD_ROSE[0], 0, 0))
        wall = np.zeros_like(hole)
        for dc in (0.09, 0.18, 0.27):
            bb2 = (s[m] + dc * sr) / cr
            wall = np.maximum(wall, (1 - od_sample(maps['holes'], am, bb2)) * (hole > 0.5))
        depth = 0.78 * OD_D(np.clip(am, 0, OD_LB))
        bin_ = (s[m] + depth * sr) / cr
        lit = od_sample(maps['holes'], am + depth * la / lc, bin_ + depth * lb / lc)
        inner = C('#1B0D07')[None] * 0.35 + (lit * 0.55)[:, None] * C('#B07A42')[None]
        inner = inner * (0.5 + 0.5 * np.clip(1 - np.abs(bin_) / (OD_D(am) + 1), 0, 1))[:, None]
        wallc = alb[m] * 0.42
        tgt = np.where((wall > 0.5)[:, None], wallc, inner)
        alb[m] = alb[m] * (1 - hole[:, None]) + tgt * hole[:, None]
        glow[m] = hole * (1 - wall)
        gloss[m] = gloss[m] * (1 - hole)
    del am, bm_, hcm

    # bowl staves: alternating maple and rosewood, thin bone fillets, each stave a slightly flat facet
    m = part == 2
    if m.any():
        am, fm = a[m], phi[m]
        wa, da = w[m], d[m]
        dwa = (OD_W(np.clip(am + 0.05, 0, OD_LB)) - OD_W(np.clip(am - 0.05, 0, OD_LB))) / 0.1
        dda = dwa * 1.02
        step = np.pi / OD_NS
        k = np.clip(np.floor(fm / step), 0, OD_NS - 1)
        fc = (k + 0.5) * step

        def bowl_n(f):
            na_ = -(np.cos(f) ** 2 * dwa / wa + np.sin(f) ** 2 * dda / da)
            nb_ = np.cos(f) / wa
            nc_ = -np.sin(f) / da
            v = np.stack([na_, nb_, nc_], -1)
            return v / np.linalg.norm(v, axis=-1, keepdims=True)
        nt, ncn = bowl_n(fm), bowl_n(fc)
        nl = ncn * 0.62 + nt * 0.38
        nl /= np.linalg.norm(nl, axis=-1, keepdims=True)
        nrm[m] = od_tow(nl[:, 0], nl[:, 1], nl[:, 2])
        arcw = np.sqrt((wa * np.sin(fm)) ** 2 + (da * np.cos(fm)) ** 2)
        dist = np.abs(fm - np.round(fm / step) * step) * arcw                 # cm from the nearest seam
        r = rng(seed + 11)
        tint = r.uniform(0.9, 1.08, OD_NS).astype(F)[k.astype(int)]
        g = 0.5 + 0.5 * np.sin(am * 2.1 + k * 1.7 + 4 * np.sin(am * 0.37 + k))
        light = (k % 2 == 0)
        mapl = C('#D9B57C')[None] * (0.9 + 0.12 * g)[:, None]
        rose = C('#4A2013')[None] * (0.75 + 0.45 * g ** 3)[:, None]
        col = np.where(light[:, None], mapl, rose) * tint[:, None]
        col = np.where((dist < 0.075)[:, None], C('#EFE4CC')[None], col)
        col = np.where(((dist >= 0.075) & (dist < 0.11))[:, None], C('#140B07')[None], col)
        alb[m] = col
        gloss[m] = 0.95
        pw[m] = 520.0
    # back of the neck: dark walnut with a maple centre stripe
    m = part == 4
    if m.any():
        am, fm = a[m], phi[m]
        nb_ = np.cos(fm) / OD_W(np.clip(am, 0, OD_AN))
        nc_ = -np.sin(fm) / OD_D(np.clip(am, 0, OD_AN))
        v = np.stack([np.zeros_like(nb_), nb_, nc_], -1)
        v /= np.linalg.norm(v, axis=-1, keepdims=True)
        nrm[m] = od_tow(v[:, 0], v[:, 1], v[:, 2])
        stripe = np.abs(fm - np.pi / 2) < 0.12
        alb[m] = np.where(stripe[:, None], C('#C9A16A')[None], C('#3E1D10')[None] * (0.9 + 0.2 * np.sin(am * 3 + fm * 5))[:, None])
        gloss[m] = 0.9
        pw[m] = 400.0
    # fingerboard top and edge, nut
    for code in (3, 5, 6):
        m = part == code
        if not m.any():
            continue
        am = a[m]
        if code == 3:
            bm_ = bt[m]
            alb[m] = od_sample(maps['alb'], am, bm_)
            shadow_l[m] = od_sample(maps['shadow'], am, bm_, 1.0)
            nrm[m] = OD_N
        elif code == 5:
            alb[m] = C('#16100C')
            nrm[m] = np.where((s[m] > 0)[:, None], OD_B, -OD_B)
        else:
            alb[m] = C('#EDE3CF')
            nrm[m] = OD_N
        gloss[m] = 0.5 if code != 6 else 0.3
        pw[m] = 300.0

    # ---- strings, in front of everything under them
    band = inside & (a > OD_SA - 0.9) & (np.abs(s) < 4.5)
    if band.any():
        ii = np.nonzero(band)
        ab, sbd = a[ii], s[ii]
        zcur = zl[ii]
        best = np.full(ab.shape, -np.inf, F)
        cov = np.zeros(ab.shape, F)
        q_ = np.zeros(ab.shape, F)
        wnd = np.zeros(ab.shape, F)
        rpx = 0.5 / OD_K
        for bb, bn, rad, wound in od_strings():
            b_, c_ = od_string_at(np.clip(ab, OD_SA, OD_AN), bb, bn)
            on_bridge = ab < OD_SA
            # over the bridge the string is tied: it lies along the bridge's top to its back edge
            c_ = np.where(on_bridge, 0.62 + rad, c_)
            ss_ = b_ * cr + c_ * sr
            zs = -b_ * sr + c_ * cr
            rr = max(rad, 0.62 / OD_K)
            dd = (sbd - ss_) / rr
            cv = np.clip((rr - np.abs(sbd - ss_)) / (2 * rpx) + 0.5, 0, 1) * (ab <= OD_AN) * (ab > OD_BR - 0.75)
            take = (cv > 0) & (zs > best) & (zs > zcur)
            best = np.where(take, zs, best)
            cov = np.where(take, cv, cov)
            q_ = np.where(take, np.clip(dd, -1, 1), q_)
            wnd = np.where(take, wound, wnd)
        hitS = cov > 0
        if hitS.any():
            sub = tuple(v[hitS] for v in ii)
            qq = q_[hitS]
            nb2 = qq * cr - np.sqrt(1 - qq ** 2) * sr
            nc2 = qq * sr + np.sqrt(1 - qq ** 2) * cr
            ns = od_tow(np.zeros_like(nb2), nb2, nc2)
            cv = cov[hitS][:, None]
            wd = wnd[hitS]
            scol = np.where((wd > 0.5)[:, None], C('#B9AE9A')[None], C('#F4EEDF')[None])
            # nylon is half see-through: some of what is under it shows
            tr = np.where(wd > 0.5, 0.0, 0.35)[:, None] * cv
            alb[sub] = alb[sub] * (1 - cv + tr) + scol * (cv - tr)
            nrm[sub] = nrm[sub] * (1 - cv) + ns * cv
            nrm[sub] /= np.linalg.norm(nrm[sub], axis=-1, keepdims=True) + 1e-6
            gloss[sub] = gloss[sub] * (1 - cv[:, 0]) + np.where(wd > 0.5, 1.6, 0.9) * cv[:, 0]
            pw[sub] = pw[sub] * (1 - cv[:, 0]) + np.where(wd > 0.5, 90.0, 140.0) * cv[:, 0]
            shadow_l[sub] = shadow_l[sub] * (1 - cv[:, 0]) + cv[:, 0]
            zl[sub] = np.where(cv[:, 0] > 0.5, best[hitS], zl[sub])
            part[sub] = np.where(cv[:, 0] > 0.5, 7, part[sub])
            mop[sub] = mop[sub] * (1 - cv[:, 0])
            glow[sub] = glow[sub] * (1 - cv[:, 0])

    # ---- the plectrum: tortoiseshell, lying across the strings
    pb = inside & (np.abs(s) < 9) & (a > 6) & (a < 27)
    if pb.any():
        ii = np.nonzero(pb)
        ab, sbd = a[ii], s[ii]
        hr = 0.62
        for _ in range(3):
            brr = (sbd - hr * sr) / cr
            al = od_sample(ralong, ab, brr, 9.0)
            hr = od_risha_height(al) + 0.05
        brr = (sbd - hr * sr) / cr
        cvr = od_sample(rmask, ab, brr)
        zr = -brr * sr + hr * cr
        take = (cvr > 0.02) & (zr > zl[ii])
        if take.any():
            sub = tuple(v[take] for v in ii)
            cv = cvr[take]
            aa_, bb_ = ab[take], brr[take]
            q = OD_RISHA
            ca, sa = np.cos(q['ang']), np.sin(q['ang'])
            across = (-(aa_ - q['a']) * sa + (bb_ - q['b']) * ca) / (q['wid'] / 2)
            along = ((aa_ - q['a']) * ca + (bb_ - q['b']) * sa) / (q['L'] / 2)
            tex = fbm(64, 512, 18, 4, seed + 31)
            tu = ((np.clip(along, -1, 1) + 1) * 255.5).astype(F)
            tv = ((np.clip(across, -1, 1) + 1) * 31.5).astype(F)
            blot = cv2.remap(tex, tu[None, :], tv[None, :], cv2.INTER_LINEAR)[0]
            dark = sstep(0.50, 0.64, blot)
            tort = C('#B8742A')[None] * (1 - dark)[:, None] + C('#3B1A0A')[None] * dark[:, None]
            tort = tort * (0.9 + 0.2 * np.clip(1 - np.abs(across), 0, 1))[:, None]
            tilt = np.clip(across, -1, 1) * 0.45
            dl = -0.5 * np.sign(along) * np.clip(np.abs(along) - 0.55, 0, None)
            nl = np.stack([dl * ca, tilt * ca + dl * sa, np.ones_like(tilt)], -1)
            nl /= np.linalg.norm(nl, axis=-1, keepdims=True)
            nr = od_tow(nl[:, 0], nl[:, 1], nl[:, 2])
            c2 = cv[:, None]
            alb[sub] = alb[sub] * (1 - c2) + tort * c2
            nrm[sub] = nrm[sub] * (1 - c2) + nr * c2
            gloss[sub] = gloss[sub] * (1 - cv) + 1.3 * cv
            pw[sub] = pw[sub] * (1 - cv) + 260.0 * cv
            shadow_l[sub] = shadow_l[sub] * (1 - cv) + cv
            mop[sub] *= (1 - cv)
            glow[sub] *= (1 - cv)
            zl[sub] = np.where(cv > 0.5, zr[take], zl[sub])
            part[sub] = np.where(cv > 0.5, 8, part[sub])

    covr = (part > 0).astype(F)
    z = np.where(part > 0, OD_Z0 + OD_K * zl, 0).astype(F)
    return dict(z=z, nrm=nrm, alb=alb, gloss=gloss, pw=pw, mop=mop, glow=glow, sh=shadow_l, cov=covr, part=part)


def od_ellipse_hit(s, w, d):
    """The ray down through lateral offset s (cm) in a cross-section, against the half-ellipse b = w cos f, c = -d sin f
    (0 <= f <= pi). Returns the nearest hit's depth toward the camera (cm, -inf if none) and its angle f."""
    sr, cr = OD_SR, OD_CR
    R = np.sqrt((w * cr) ** 2 + (d * sr) ** 2) + 1e-6
    psi = np.arctan2(d * sr, w * cr)
    ok = np.abs(s) <= R
    ac = np.arccos(np.clip(s / R, -1, 1))
    best = np.full(s.shape, -np.inf, F)
    bphi = np.zeros(s.shape, F)
    for sg in (1.0, -1.0):
        f = np.mod(sg * ac - psi, 2 * np.pi)
        val = ok & (f <= np.pi)
        zl = -w * np.cos(f) * sr - d * np.sin(f) * cr
        take = val & (zl > best)
        best = np.where(take, zl, best)
        bphi = np.where(take, f, bphi)
    return best, bphi


# ------------------------------------------------------------------ the pegbox and pegs (splatted points)
def od_pegbox_points(seed):
    """Points on the bent-back pegbox, its pegs and the strings running to them: world position, normal, albedo,
    gloss and specular power."""
    r = rng(seed)
    pv = np.array([np.cos(OD_BETA), 0.0, -np.sin(OD_BETA)], F)      # along the pegbox (local a, b, c)
    qv = np.array([np.sin(OD_BETA), 0.0, np.cos(OD_BETA)], F)       # out of its open front
    bv = np.array([0.0, 1.0, 0.0], F)
    o = np.array([OD_AN, 0.0, OD_TF], F)
    step = 0.45 / (OD_K * OD_SS)
    Ps, Ns, As, Gs, Ws = [], [], [], [], []

    def add(Pl, Nl, alb, g, pw_):
        Pw = np.stack(od_world(Pl[..., 0], Pl[..., 1], Pl[..., 2]), -1).reshape(-1, 3)
        Nw = od_tow(Nl[..., 0], Nl[..., 1], Nl[..., 2]).reshape(-1, 3)
        Ps.append(Pw)
        Ns.append(Nw)
        As.append(np.broadcast_to(np.asarray(alb, F), Pw.shape[:-1] + (3,)).reshape(-1, 3) if np.ndim(alb) == 1 else alb.reshape(-1, 3))
        Gs.append(np.full(len(Pw), g, F))
        Ws.append(np.full(len(Pw), pw_, F))

    def L(p, b, q):                       # pegbox coords -> local
        return o[None] + p[..., None] * pv + b[..., None] * bv + q[..., None] * qv

    def Ln(p, b, q):
        v = p[..., None] * pv + b[..., None] * bv + q[..., None] * qv
        return v / np.linalg.norm(v, axis=-1, keepdims=True)
    hw = lambda p: 2.25 - 0.45 * p / OD_LP
    dep = lambda p: 3.0 - 0.6 * p / OD_LP
    WOOD = C('#3B1B0F')
    pp = np.arange(0, OD_LP, step, dtype=F)
    # outer faces of the cheeks, with a soft round-over at the front edge
    qq = np.arange(0, 1, step / 3.0, dtype=F)
    P_, Q_ = np.meshgrid(pp, qq)
    for sg in (-1, 1):
        dq = dep(P_)
        q = -Q_ * dq
        b = sg * hw(P_) * np.ones_like(q)
        nb_ = sg * np.ones_like(q)
        nq = np.clip((q + 0.35) / 0.35, 0, 1) * 0.8
        grain = 0.85 + 0.25 * np.sin(P_ * 4.0 + 6 * np.sin(Q_ * 3 + sg))
        add(L(P_, b, q), Ln(np.zeros_like(q), nb_, nq), (WOOD[None, None] * grain[..., None]), 0.8, 380.0)
    # the rims of the cheeks (front edges), the open slot between them, and the back
    bw = np.arange(0, 0.55, step, dtype=F)
    P_, Bw = np.meshgrid(pp, bw)
    for sg in (-1, 1):
        b = sg * (hw(P_) - Bw)
        add(L(P_, b, np.zeros_like(b)), Ln(np.zeros_like(b), np.zeros_like(b), np.ones_like(b)), WOOD * 1.25, 0.9, 380.0)
        # inner face of the cheek, seen down in the slot
        Q2, P2 = np.meshgrid(np.arange(0, 1, step / 2.6, dtype=F), pp)
        q2 = -Q2 * (dep(P2) - 0.5)
        b2 = sg * (hw(P2) - 0.55) * np.ones_like(q2)
        add(L(P2, b2, q2), Ln(np.zeros_like(q2), -sg * np.ones_like(q2), np.zeros_like(q2)), WOOD * 0.55, 0.2, 60.0)
    bb_ = np.arange(-1, 1, step / 2.0, dtype=F)
    P_, Bq = np.meshgrid(pp, bb_)
    flo = -(dep(P_) - 0.5)
    add(L(P_, Bq * (hw(P_) - 0.55), flo), Ln(np.zeros_like(flo), np.zeros_like(flo), np.ones_like(flo)), WOOD * 0.4, 0.1, 40.0)
    # back of the box
    P_, Bq = np.meshgrid(pp, bb_)
    bk = -dep(P_) + 0.25 * (1 - Bq ** 2)
    add(L(P_, Bq * hw(P_), bk), Ln(np.zeros_like(bk), Bq * 0.7, -np.ones_like(bk)), WOOD * 0.9, 0.8, 300.0)
    # the closed end, slightly rounded
    Bq, Qe = np.meshgrid(bb_, np.arange(0, 1, step / 3.0, dtype=F))
    pe = OD_LP + 0.35 * np.sqrt(np.clip(1 - Bq ** 2, 0, 1)) * np.sin(np.pi * Qe)
    add(L(pe, Bq * hw(OD_LP), -Qe * dep(OD_LP)), Ln(np.ones_like(pe), Bq * 0.6, np.zeros_like(pe)), WOOD * 1.1, 0.8, 300.0)

    # pegs: six a side, staggered; each a tapered shaft through both cheeks, a turned collar and a paddle head
    PEG = C('#22100A')
    pegs = []
    for i in range(12):
        sg = -1 if i % 2 == 0 else 1
        p0 = 2.7 + i * 1.33
        pegs.append((p0, sg))
    for i, (p0, sg) in enumerate(pegs):
        qc = -dep(p0) * 0.48
        rot = r.uniform(-0.9, 0.9)
        # shaft: from the far cheek's outside to the collar
        tt = np.arange(-hw(p0) - 0.35, hw(p0) + 0.5, step, dtype=F)
        an = np.arange(0, 2 * np.pi, step / 0.4, dtype=F)
        T_, A_ = np.meshgrid(tt, an)
        rad = 0.36 + 0.05 * (T_ * -sg + hw(p0)) / (2 * hw(p0))
        loc = o[None, None] + (p0 + rad * np.cos(A_))[..., None] * pv + (sg * T_)[..., None] * bv + (qc + rad * np.sin(A_))[..., None] * qv
        nl = np.cos(A_)[..., None] * pv + np.sin(A_)[..., None] * qv
        add(loc, nl, PEG * 1.1, 0.9, 300.0)
        # collar
        tc = np.arange(hw(p0) + 0.15, hw(p0) + 0.75, step, dtype=F)
        T_, A_ = np.meshgrid(tc, an)
        prof = 0.48 + 0.16 * np.sin(np.pi * (T_ - hw(p0) - 0.15) / 0.6)
        loc = o[None, None] + (p0 + prof * np.cos(A_))[..., None] * pv + (sg * T_)[..., None] * bv + (qc + prof * np.sin(A_))[..., None] * qv
        add(loc, np.cos(A_)[..., None] * pv + np.sin(A_)[..., None] * qv, C('#2C150C') * 1.2, 1.0, 300.0)
        # head: a flat paddle (an ellipse 3.3 x 2.0 cm, 0.7 thick), turned to its own angle about the shaft
        hu = np.arange(-1, 1, step / 1.6, dtype=F)
        U_, V_ = np.meshgrid(hu, hu)
        ins = U_ ** 2 + V_ ** 2 < 1
        U_, V_ = U_[ins], V_[ins]
        along = hw(p0) + 0.75 + 1.65 * (U_ + 1)
        wide = 1.0 * V_ * (1 - 0.25 * (U_ + 1) / 2)
        e1 = np.cos(rot) * pv + np.sin(rot) * qv            # the paddle's width direction
        e2 = -np.sin(rot) * pv + np.cos(rot) * qv           # its face normal
        dome = 0.35 * np.sqrt(np.clip(1 - U_ ** 2 - V_ ** 2, 0, 1))
        for fs in (1, -1):
            loc = o[None] + p0 * pv + qc * qv + (sg * along)[:, None] * bv + wide[:, None] * e1 + (fs * dome)[:, None] * e2
            nn = fs * e2[None] + (U_[:, None] * 0.6 * sg * bv[None] + V_[:, None] * 0.8 * e1[None])
            dot = (np.hypot(U_ - 0.05, V_ / 1.2) < 0.16)
            alb = np.where(dot[:, None], C('#EFE6D3')[None], PEG[None] * (0.95 + 0.2 * np.sin(U_ * 9 + V_ * 3))[:, None])
            add(loc, nn, alb, 1.0, 340.0)
    # the strings from the nut down into the slot, each to its peg, a few turns wound round it
    for i, (bb, bn, rad, wound) in enumerate(od_strings()):
        p0, sg = pegs[i]
        qc = -dep(p0) * 0.48
        start = np.array([OD_AN, bn, OD_SC1], F)
        end = o + p0 * pv + qc * qv + (sg * (0.3 + 0.1 * i % 3)) * bv
        n = int(np.linalg.norm(end - start) / step) + 2
        t = np.linspace(0, 1, n, dtype=F)
        an = np.arange(0, 2 * np.pi, step / max(rad, 0.03), dtype=F)
        T_, A_ = np.meshgrid(t, an)
        dvec = (end - start) / np.linalg.norm(end - start)
        e1 = np.cross(dvec, bv)
        e1 /= np.linalg.norm(e1)
        e2 = np.cross(dvec, e1)
        loc = start[None, None] + T_[..., None] * (end - start) + rad * (np.cos(A_)[..., None] * e1 + np.sin(A_)[..., None] * e2)
        nl = np.cos(A_)[..., None] * e1 + np.sin(A_)[..., None] * e2
        add(loc, nl, C('#B9AE9A') if wound else C('#F1EADA'), 1.2, 120.0)
        # a few turns round the shaft
        tt = np.linspace(-0.45, 0.45, 30, dtype=F)
        A2, T2 = np.meshgrid(an, tt)
        pr = 0.40 + rad
        loc = o[None, None] + (p0 + pr * np.cos(A2 + T2 * 40))[..., None] * pv + (sg * (0.3 + T2))[..., None] * bv + (qc + pr * np.sin(A2 + T2 * 40))[..., None] * qv
        add(loc, np.cos(A2)[..., None] * pv + np.sin(A2)[..., None] * qv, C('#B9AE9A') if wound else C('#F1EADA'), 1.0, 120.0)
    return (np.concatenate(Ps).astype(F), np.concatenate(Ns).astype(F), np.concatenate(As).astype(F),
            np.concatenate(Gs), np.concatenate(Ws))


def od_splat(G, pts, X0, Y0, q):
    """Splat points into the G-buffer (rows from Y0, q samples per card px), keeping the nearest to the camera."""
    P_, N_, A_, G_, W_ = pts
    hq, wq = G['z'].shape
    ji = np.floor((P_[:, 0] - X0) * q).astype(np.int64)
    ii = np.floor((P_[:, 1] - Y0) * q).astype(np.int64)
    ok = (ji >= 0) & (ji < wq) & (ii >= 0) & (ii < hq)
    idx = ii[ok] * wq + ji[ok]
    z = P_[ok, 2]
    sel = np.nonzero(ok)[0]
    zf = G['z'].reshape(-1)
    cov = G['cov'].reshape(-1)
    zmax = np.full(zf.shape, -1e9, F)
    np.maximum.at(zmax, idx, z)
    cur = np.where(cov > 0.5, zf, -1e9)
    win = (z >= zmax[idx] - 1e-3) & (z > cur[idx])
    idx, sel = idx[win], sel[win]
    zf[idx] = P_[sel, 2]
    G['nrm'].reshape(-1, 3)[idx] = N_[sel] / (np.linalg.norm(N_[sel], axis=-1, keepdims=True) + 1e-6)
    G['alb'].reshape(-1, 3)[idx] = A_[sel]
    G['gloss'].reshape(-1)[idx] = G_[sel]
    G['pw'].reshape(-1)[idx] = W_[sel]
    for k in ('mop', 'glow'):
        G[k].reshape(-1)[idx] = 0
    G['sh'].reshape(-1)[idx] = 1
    cov[idx] = 1
    G['part'].reshape(-1)[idx] = 9


# ------------------------------------------------------------------ light
def od_spot(P):
    """The lamp's pool: a shaded lamp aimed at the instrument, its light falling off away from the aim."""
    axis = OD_AIM - OD_LAMP
    axis = axis / np.linalg.norm(axis)
    d = P - OD_LAMP
    dist = np.linalg.norm(d, axis=-1)
    cosang = (d @ axis) / dist
    ang = np.degrees(np.arccos(np.clip(cosang, -1, 1)))
    return (np.exp(-(ang / 21.0) ** 2) * 0.90 + 0.10) * (1500.0 / dist) ** 2


def od_shade(G, X, Y):
    """Lamp light on the G-buffer: diffuse, the varnish's sharp and soft reflections of the lamp, a warm kicker from
    the right, mother-of-pearl colour play, and the dim inside seen through the rosettes."""
    P_ = np.stack([X, Y, G['z']], -1)
    n = G['nrm']
    l = OD_LAMP - P_
    l /= np.linalg.norm(l, axis=-1, keepdims=True)
    spot = od_spot(P_)
    dif = np.clip((n * l).sum(-1), 0, 1)
    v = np.array([0, 0, 1], F)
    h = l + v
    h /= np.linalg.norm(h, axis=-1, keepdims=True)
    nh = np.clip((n * h).sum(-1), 0, 1)
    kl = OD_KICK - P_
    kl /= np.linalg.norm(kl, axis=-1, keepdims=True)
    kd = np.clip((n * kl).sum(-1), 0, 1)
    kh = kl + v
    kh /= np.linalg.norm(kh, axis=-1, keepdims=True)
    knh = np.clip((n * kh).sum(-1), 0, 1)
    nz = np.clip(n[..., 2], 0, 1)
    fres = 0.04 + 0.96 * (1 - nz) ** 5
    sh = G['sh']
    alb = G['alb']
    light = (0.055 + 1.05 * dif * spot * sh)[..., None] * OD_WARM + (0.36 * kd)[..., None] * np.array([1.0, 0.72, 0.48], F)
    col = alb * light
    g = G['gloss']
    spec = g * (nh ** G['pw'] * 1.6 + 0.10 * nh ** 24) * spot * sh
    kspec = g * (knh ** (G['pw'] * 0.12) * 0.42 + 0.07 * knh ** 10)
    col = col + spec[..., None] * np.array([1.0, 0.88, 0.70], F) + kspec[..., None] * np.array([1.0, 0.70, 0.45], F)
    col = col + (g * fres * 0.10)[..., None] * np.array([0.55, 0.30, 0.20], F)
    # mother-of-pearl: bright, with a play of pinks, greens and blues that shifts with the angle
    mp = G['mop']
    if mp.any():
        ph = (X * 0.11 + Y * 0.07 + n[..., 0] * 6 + n[..., 1] * 4)
        irid = 0.92 + 0.08 * np.stack([np.sin(ph), np.sin(ph + 2.1), np.sin(ph + 4.2)], -1)
        pearl = (0.20 + 0.85 * dif * spot)[..., None] * irid * np.array([1.0, 0.95, 0.88], F) + (nh ** 60 * spot * 0.8)[..., None]
        col = col * (1 - mp[..., None]) + pearl * mp[..., None]
    return np.clip(col, 0, 1.2)


def od_render(seed):
    """The oud on its own: colour, coverage and height (card px) over the window rows."""
    y0, y1 = OD_WIN
    q = OD_SS
    hq, wq = (y1 - y0) * q, W * q
    ys = y0 + (np.arange(hq, dtype=F) + 0.5) / q
    xs = (np.arange(wq, dtype=F) + 0.5) / q
    X, Y = np.meshgrid(xs, ys)
    maps = od_maps(seed)
    rmask, ralong = od_risha_mask()
    maps['shadow'] = od_shadow_map(maps, seed)
    # the plectrum's shadow on the soundboard
    la, lb, lc = od_light_local(od_world(16, 0, 0))
    rh = 0.62
    rs = od_shift(rmask, -rh * la / lc, -rh * lb / lc)
    maps['shadow'] = maps['shadow'] * (1 - 0.6 * blur(rs, 0.1 * OD_RES))
    G = od_trace(X, Y, maps, rmask, ralong, seed)
    del maps
    od_splat(G, od_pegbox_points(seed + 3), 0.0, float(y0), q)
    col = od_shade(G, X, Y)
    cov = G['cov']
    z = G['z']
    small = lambda a_: cv2.resize(a_, (W, y1 - y0), interpolation=cv2.INTER_AREA)
    col = small(col * cov[..., None])
    cov1 = small(cov)
    col = col / np.maximum(cov1, 1e-4)[..., None]
    zmax = cv2.resize(cv2.dilate(z, np.ones((q, q), np.uint8)), (W, y1 - y0), interpolation=cv2.INTER_NEAREST) if q > 1 else z
    return col, cov1, zmax


# ------------------------------------------------------------------ the velvet
def od_velvet(seed):
    """Oxblood cotton velvet, rumpled a little: broad soft folds (more of them low down, where the instrument pressed
    into it), the pile catching the lamp where the cloth turns away from us, and faint crushed patches."""
    X, Y = grid(H, W)
    low = sstep(700, 1500, Y)
    hgt = 40 * fbm(H, W, 1.8, 3, seed) + (14 + 34 * low) * fbm(H, W, 4.2, 2, seed + 1)
    # long soft folds running diagonally, pushed up around the instrument
    for (cx, cy, ang, amp, lam, wid) in ((180, 1560, -0.35, 34, 120, 300), (780, 1480, 0.55, 30, 110, 260),
                                         (40, 1120, -0.9, 26, 120, 240), (880, 900, 0.9, 10, 200, 260), (420, 1010, 0.15, 12, 90, 260)):
        u = (X - cx) * np.cos(ang) + (Y - cy) * np.sin(ang)
        v = -(X - cx) * np.sin(ang) + (Y - cy) * np.cos(ang)
        hgt = hgt + amp * np.cos(v / lam * np.pi) * np.exp(-(u / (wid * 2.2)) ** 2 - (v / (lam * 1.6)) ** 2)
    hgt = blur(hgt, 4)
    gy, gx = np.gradient(hgt)
    n = np.dstack([-gx, -gy, np.ones_like(gx)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    P_ = np.dstack([X, Y, hgt])
    l = OD_LAMP - P_
    l /= np.linalg.norm(l, axis=2, keepdims=True)
    dif = np.clip((n * l).sum(2), 0, 1)
    spot = od_spot(P_)
    turn = np.clip((1 - n[..., 2]) * 9, 0, 1)
    sheen = turn * np.clip((n * l).sum(2) * 0.6 + 0.4, 0, 1)
    pile = 0.94 + 0.07 * fbm(H, W, 110, 2, seed + 3) + 0.08 * (fbm(H, W, 12, 3, seed + 4) - 0.5)
    base = C('#62191A')
    amb = base[None, None] * pile[..., None] * (0.085 * OD_WARM) + (sheen * 0.04 * 0.30)[..., None] * C('#B65A4A')[None, None]
    key = base[None, None] * pile[..., None] * ((0.90 * dif * spot)[..., None] * OD_WARM) + (sheen * spot * 0.30)[..., None] * C('#B65A4A')[None, None]
    return amb, key, hgt


def od_motes(img, seed):
    """A few specks of dust floating in the lamp's beam, a couple of them soft and out of focus."""
    r = rng(seed)
    X, Y = grid(H, W)
    acc = np.zeros((H, W), F)
    n = 46
    t = r.random(n) ** 0.7
    px = 30 + 560 * t + r.normal(0, 90, n)
    py = 640 + 560 * t + r.normal(0, 110, n)
    for x, y in zip(px, py):
        if not (20 < x < 880 and 560 < y < 1560):
            continue
        big = r.random() < 0.16
        rad = r.uniform(3.5, 7.0) if big else r.uniform(0.6, 1.4)
        k = (r.uniform(0.10, 0.22) if big else r.uniform(0.35, 0.9)) * (0.4 + 0.6 * float(od_spot(np.array([x, y, 80.0], F))))
        if 140 < y < 880 and 120 < x < 780:
            k *= 0.35
        x0, x1, y0, y1 = int(max(0, x - 12)), int(min(W, x + 13)), int(max(0, y - 12)), int(min(H, y + 13))
        d = np.hypot(X[y0:y1, x0:x1] - x, Y[y0:y1, x0:x1] - y)
        acc[y0:y1, x0:x1] += k * (np.clip(rad - d + 0.5, 0, 1) * 0.6 + np.exp(-(d / (rad * 0.9)) ** 2) * 0.5 if big else np.exp(-(d / rad) ** 2))
    return img + acc[..., None] * np.array([1.0, 0.80, 0.48], F)


def od_cast_shadow(zmap, hgt_v):
    """Soft shadow of the instrument on the velvet, by marching from each point toward the lamp over the height map."""
    y0, y1 = OD_WIN
    hz = np.zeros((H, W), F)
    hz[y0:y1] = zmap
    small = 2
    hs = cv2.resize(hz, (W // small, H // small), interpolation=cv2.INTER_AREA)
    X, Y = grid(H // small, W // small)
    X, Y = X * small, Y * small
    vel = cv2.resize(hgt_v, (W // small, H // small))
    d = np.dstack([OD_LAMP[0] - X, OD_LAMP[1] - Y, OD_LAMP[2] - vel])
    d /= np.linalg.norm(d, axis=2, keepdims=True)
    sh = np.ones(X.shape, F)
    for t in np.arange(4, 520, 5, dtype=F):
        px, py, pz = X + d[..., 0] * t, Y + d[..., 1] * t, vel + d[..., 2] * t
        occ = cv2.remap(hs, (px / small).astype(F), (py / small).astype(F), cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
        sh = np.minimum(sh, np.clip((pz - occ) / (0.16 * t + 3.0) + 0.5, 0, 1))
    sh = cv2.resize(sh, (W, H), interpolation=cv2.INTER_LINEAR)
    return blur(sh, 5.0)


# ------------------------------------------------------------------ a sprig of Arabian jasmine (fell) on the velvet
class OdSprig:
    """Small things lying on the velvet, drawn at twice the card's size in a window and lit by the same lamp: each part
    is a mask with a height (card px above the cloth), shaded, stacked by height, with soft shadows."""

    def __init__(self, x0, y0, x1, y1, ss=2):
        self.x0, self.y0, self.ss = x0, y0, ss
        self.dx = 0
        self.h, self.w = (y1 - y0) * ss, (x1 - x0) * ss
        ys = y0 + (np.arange(self.h, dtype=F) + 0.5) / ss
        xs = x0 + (np.arange(self.w, dtype=F) + 0.5) / ss
        self.X, self.Y = np.meshgrid(xs, ys)
        self.rgb = np.zeros((self.h, self.w, 3), F)
        self.a = np.zeros((self.h, self.w), F)
        self.z = np.zeros((self.h, self.w), F)

    def T(self, x, y):
        return ((x - self.x0) * self.ss, (y - self.y0) * self.ss)

    def mask(self, pts=None, fn=None):
        im = Image.new('L', (self.w, self.h), 0)
        d = ImageDraw.Draw(im)
        if pts is not None:
            d.polygon([self.T(x, y) for x, y in pts], fill=255)
        if fn is not None:
            fn(d)
        return np.asarray(im).astype(F) / 255

    def put(self, m, hgt, alb, gloss=0.25, pw=30.0, trans=0.0):
        gy, gx = np.gradient(hgt)
        n = np.dstack([-gx * self.ss, -gy * self.ss, np.ones_like(gx)])
        n /= np.linalg.norm(n, axis=2, keepdims=True)
        P_ = np.dstack([self.X, self.Y, hgt])
        l = OD_LAMP - P_
        l /= np.linalg.norm(l, axis=2, keepdims=True)
        spot = od_spot(P_)
        dif = np.clip((n * l).sum(2), 0, 1)
        hv = l + np.array([0, 0, 1], F)
        hv /= np.linalg.norm(hv, axis=2, keepdims=True)
        sp = np.clip((n * hv).sum(2), 0, 1) ** pw * gloss * spot
        kl = OD_KICK - P_
        kl /= np.linalg.norm(kl, axis=2, keepdims=True)
        kd = np.clip((n * kl).sum(2), 0, 1)
        alb = np.asarray(alb, F)
        if alb.ndim == 1:
            alb = alb[None, None]
        col = alb * ((0.07 + 0.95 * dif * spot)[..., None] * OD_WARM + (0.22 * kd)[..., None] * np.array([1.0, 0.72, 0.48], F))
        col = col + sp[..., None] * np.array([1.0, 0.92, 0.80], F)
        col = col + (trans * spot * (1 - dif) * 0.35)[..., None] * alb * OD_WARM
        top = m * (hgt >= self.z - 0.3)
        self.rgb = comp(self.rgb, np.clip(col, 0, 1), top)
        self.z = np.where(top > 0.5, hgt, self.z)
        self.a = np.maximum(self.a, m)

    def shadow_on(self, img, k=0.70):
        """Darken the velvet under the parts: shadows thrown away from the lamp, longer for higher parts."""
        q = self.ss
        sh = np.zeros_like(self.a)
        for zc, s_ in ((3.0, 1.6), (9.0, 3.2), (16.0, 5.0)):
            band = self.a * np.clip(1 - np.abs(self.z - zc) / 7.0, 0, 1)
            lx, ly, lz = OD_LAMP - np.array([self.X.mean(), self.Y.mean(), zc], F)
            dx, dy = -zc * lx / lz, -zc * ly / lz
            M_ = np.float32([[1, 0, dx * q], [0, 1, dy * q]])
            sh = np.maximum(sh, blur(cv2.warpAffine(band, M_, (self.w, self.h)), s_ * q))
        sh = np.maximum(sh, blur(self.a, 1.2 * q) * 0.8)
        sh = cv2.resize(sh, (self.w // q, self.h // q), interpolation=cv2.INTER_AREA)
        y0, x0 = int(self.y0), int(self.x0) + self.dx
        img[y0:y0 + sh.shape[0], x0:x0 + sh.shape[1]] *= (1 - k * np.clip(sh, 0, 1))[..., None]
        return img

    def onto(self, img):
        q = self.ss
        rgb = cv2.resize(self.rgb * self.a[..., None], (self.w // q, self.h // q), interpolation=cv2.INTER_AREA)
        a = cv2.resize(self.a, (self.w // q, self.h // q), interpolation=cv2.INTER_AREA)
        rgb = rgb / np.maximum(a, 1e-4)[..., None]
        y0, x0 = int(self.y0), int(self.x0) + self.dx
        img[y0:y0 + a.shape[0], x0:x0 + a.shape[1]] = comp(img[y0:y0 + a.shape[0], x0:x0 + a.shape[1]], rgb, a)
        return img


def od_path(pts, n=60):
    """Smooth open curve through points (Catmull-Rom), as an (n, 2) array."""
    P_ = np.asarray(pts, F)
    P_ = np.vstack([2 * P_[0] - P_[1], P_, 2 * P_[-1] - P_[-2]])
    out = []
    for i in range(1, len(P_) - 2):
        p0, p1, p2, p3 = P_[i - 1], P_[i], P_[i + 1], P_[i + 2]
        for t in np.linspace(0, 1, n // (len(P_) - 3), endpoint=False):
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(P_[-2])
    return np.array(out, F)


def od_leaf(sp, base, ang, L, wd, z0, seed, bend=0.0):
    """A glossy ovate jasmine leaf: folded a little along its midrib, pinnate veins, the tip lower than the base."""
    r = rng(seed)
    t = np.linspace(0, 1, 40)
    mid = np.stack([base[0] + L * t * np.cos(ang + bend * t), base[1] + L * t * np.sin(ang + bend * t)], -1)
    tang = np.gradient(mid, axis=0)
    tang /= np.linalg.norm(tang, axis=1, keepdims=True)
    nrm_ = np.stack([-tang[:, 1], tang[:, 0]], -1)
    hw = wd * np.sin(np.pi * np.clip(t, 0, 1) ** 0.72) ** 0.8 * (1 - 0.1 * t)
    hw[0] = wd * 0.08
    pts = [tuple(p) for p in mid + nrm_ * hw[:, None]] + [tuple(p) for p in (mid - nrm_ * hw[:, None])[::-1]]
    m = sp.mask(pts)
    # coordinates along and across the leaf for every sample
    dx, dy = sp.X - base[0], sp.Y - base[1]
    ca, sa = np.cos(ang + bend * 0.5), np.sin(ang + bend * 0.5)
    u = np.clip((dx * ca + dy * sa) / L, 0, 1)
    v = (-dx * sa + dy * ca)
    hwu = np.interp(u, t, hw) + 1e-3
    vv = np.clip(np.abs(v) / hwu, 0, 1)
    hgt = z0 * (1 - 0.6 * u) + 4.5 * (1 - vv) ** 1.1 * (1 - 0.45 * u) - 1.2 * vv ** 3 + 2.0 * np.sin(np.pi * u) * (v > 0)
    veins = np.exp(-((np.mod((u * 7.5 - vv * 1.6) + r.random(), 1.0) - 0.5) / 0.06) ** 2) * (vv > 0.08) * (vv < 0.85)
    hgt = hgt - 0.35 * veins
    alb = C('#21401A')[None, None] * (0.85 + 0.25 * u)[..., None]
    alb = comp(alb, C('#7FA05A')[None, None] + np.zeros_like(alb), np.exp(-(np.abs(v) / 0.9) ** 2) * (u < 0.92) * 0.8)
    alb = comp(alb, C('#557E3A')[None, None] + np.zeros_like(alb), veins * 0.5)
    sp.put(m, hgt, alb, gloss=0.75, pw=40.0, trans=0.2)


def od_stem(sp, path, wd, z0, col='#56602E'):
    pts = [sp.T(x, y) for x, y in path]
    m = sp.mask(fn=lambda d: d.line(pts, fill=255, width=int(wd * sp.ss), joint='curve'))
    core = blur(m, wd * sp.ss * 0.25)
    sp.put(m, z0 + 1.6 * core, C(col), gloss=0.2, pw=20.0)


def od_bud(sp, base, ang, L, wd, z0, seed, open_=0.0):
    """A long jasmine bud: a slender spindle on a short green calyx of thread-like sepals."""
    t = np.linspace(0, 1, 30)
    prof = wd * np.sin(np.pi * np.clip(t * 0.92 + 0.04, 0, 1)) ** 0.9 * (0.55 + 0.45 * np.clip(t * 1.6, 0, 1)) * (1 - 0.55 * t ** 3)
    ca, sa = np.cos(ang), np.sin(ang)
    mid = np.stack([base[0] + L * t * ca, base[1] + L * t * sa], -1)
    nv = np.array([-sa, ca])
    pts = [tuple(p) for p in mid + nv * prof[:, None]] + [tuple(p) for p in (mid - nv * prof[:, None])[::-1]]
    m = sp.mask(pts)
    dx, dy = sp.X - base[0], sp.Y - base[1]
    u = np.clip((dx * ca + dy * sa) / L, 0, 1)
    v = -dx * sa + dy * ca
    pu = np.interp(u, t, prof) + 1e-3
    hgt = z0 + pu * 0.9 * np.sqrt(np.clip(1 - (v / pu) ** 2, 0, 1))
    alb = comp(C('#FBF6EA')[None, None] + np.zeros(m.shape + (3,), F), C('#DCC9A0')[None, None] + np.zeros(m.shape + (3,), F),
               np.clip(1 - u / 0.3, 0, 1) * 0.6)
    alb = comp(alb, C('#E9C9C4')[None, None] + np.zeros_like(alb), np.clip((u - 0.75) / 0.25, 0, 1) * 0.35)
    # the calyx: five thread-like sepals at the base
    def cal(d):
        for k_ in range(5):
            a2 = ang + np.pi + (k_ - 2) * 0.45
            p0 = (base[0] + 2 * ca, base[1] + 2 * sa)
            p1 = (base[0] + 9 * np.cos(a2 + np.pi) * 0.9 + 6 * ca, base[1] + 9 * np.sin(a2 + np.pi) * 0.9 + 6 * sa)
            d.line([sp.T(*p0), sp.T(*p1)], fill=255, width=max(1, int(1.1 * sp.ss)))
    cm = sp.mask(fn=cal)
    sp.put(m, hgt, alb, gloss=0.25, pw=24.0, trans=0.6)
    sp.put(cm, z0 + 1.0 + blur(cm, 1.0), C('#5C7434'), gloss=0.2, pw=20.0)


def od_flower(sp, cx, cy, R, rot, z0, seed, tilt=(0.0, 0.0)):
    """An open Arabian jasmine flower: two whorls of rounded white petals, cupped a little, a creamy throat."""
    r = rng(seed)
    for whorl, (n, rr, wdk, zk) in enumerate(((7, 1.0, 0.33, 0.0), (5, 0.72, 0.38, 2.6))):
        for i in range(n):
            a = rot + (i + 0.5 * whorl) * 2 * np.pi / n + r.normal(0, 0.08)
            L = R * rr * r.uniform(0.92, 1.06)
            wd = R * wdk * r.uniform(0.9, 1.1)
            t = np.linspace(0, 1, 30)
            prof = wd * np.sin(np.pi * (0.12 + 0.88 * t)) ** 0.55 * np.clip(t * 3, 0.25, 1)
            ca, sa = np.cos(a), np.sin(a)
            mid = np.stack([cx + L * t * ca, cy + L * t * sa], -1)
            nv = np.array([-sa, ca])
            pts = [tuple(p) for p in mid + nv * prof[:, None]] + [tuple(p) for p in (mid - nv * prof[:, None])[::-1]]
            m = sp.mask(pts)
            dx, dy = sp.X - cx, sp.Y - cy
            u = np.clip((dx * ca + dy * sa) / L, 0, 1)
            v = -dx * sa + dy * ca
            pu = np.interp(u, t, prof) + 1e-3
            vv = np.clip(np.abs(v) / pu, 0, 1)
            lift = z0 + zk + 3.4 * (1 - u) ** 1.4 + 1.2 * np.sin(np.pi * u) + 1.3 * vv ** 2 + (dx * tilt[0] + dy * tilt[1])
            alb = C('#FFFFFB')[None, None] * (1 - 0.05 * vv ** 2)[..., None] + np.zeros(m.shape + (3,), F)
            alb = comp(alb, C('#F2E6C4')[None, None] + np.zeros_like(alb), np.clip(1 - u / 0.25, 0, 1) * 0.5)
            sp.put(m, lift, alb, gloss=0.18, pw=18.0, trans=0.7)
    eye = sp.mask(fn=lambda d: d.ellipse([*sp.T(cx - R * 0.14, cy - R * 0.14), *sp.T(cx + R * 0.14, cy + R * 0.14)], fill=255))
    sp.put(eye, z0 + 7.0 + blur(eye, 1.0), C('#D8C489'), gloss=0.1, pw=10.0)


def od_jasmine(img, seed):
    """The sprig laid beside the oud: a stem with pairs of glossy leaves, three open flowers and a cluster of buds,
    and a fallen flower and a bud by the neck."""
    sp = OdSprig(70, 940, 640, 1190)
    stem = od_path([(430, 1072), (370, 1062), (300, 1068), (232, 1084), (168, 1108)])
    od_stem(sp, stem, 2.6, 2.0)
    side = od_path([(300, 1068), (286, 1046), (276, 1022)], 20)
    od_stem(sp, side, 2.0, 2.5)
    for (bx, by, ang, L, wd, sd, bend) in ((392, 1064, -2.15, 50, 12.5, 1, 0.25), (384, 1066, 2.1, 40, 10, 2, -0.2),
                                           (330, 1063, -2.0, 54, 13.5, 3, 0.3), (318, 1066, 2.45, 36, 9, 4, -0.15),
                                           (240, 1082, -2.35, 46, 11.5, 5, 0.2)):
        od_leaf(sp, (bx, by), ang, L, wd, 3.5, seed + sd, bend)
    for (bx, by, ang, L, wd, sd) in ((166, 1108, 3.55, 23, 4.4, 11), (171, 1104, -2.35, 21, 4.1, 12), (164, 1112, 2.65, 19, 3.8, 13),
                                     (276, 1023, -2.05, 20, 4.0, 14), (279, 1025, -1.15, 18, 3.7, 15)):
        od_bud(sp, (bx, by), ang, L, wd, 3.0, seed + sd)
    od_flower(sp, 140, 1092, 20.0, 0.3, 4.0, seed + 21, (0.02, -0.03))
    od_flower(sp, 205, 1056, 18.5, 1.1, 5.0, seed + 22)
    od_flower(sp, 268, 1004, 17.5, 0.7, 4.5, seed + 23)
    # fallen by the neck
    od_flower(sp, 592, 1046, 16.0, 0.2, 2.0, seed + 24, (0.0, 0.04))
    od_bud(sp, (530, 1070), -0.4, 20, 4.0, 1.5, seed + 25)
    sp.dx = 12                          # laid down a hand's width further right than it was drawn
    img = sp.shadow_on(img)
    return sp.onto(img)


def d_oud(seed=271):
    amb, key, hv = od_velvet(seed + 1)
    col, cov, z = od_render(seed + 2)
    sh = od_cast_shadow(z, hv)
    # under the instrument the cloth still gets light bounced off the room and the soundboard
    bounce = blur(np.pad(cov, ((OD_WIN[0], H - OD_WIN[1]), (0, 0))), 40) * 0.5
    img = amb * (1 + 0.6 * bounce)[..., None] + key * (0.06 + 0.94 * sh)[..., None]
    y0, y1 = OD_WIN
    img[y0:y1] = comp(img[y0:y1], col, cov)
    img = od_jasmine(img, seed + 5)
    img = od_motes(img, seed + 7)
    return finish(img, 0.30, 0.010, seed + 9)
