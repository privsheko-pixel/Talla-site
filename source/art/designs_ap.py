"""Invitation background, part AP: «نول القرية», a hand-woven wool tapestry in the spirit of Egyptian village weaving
(Egyptian; sebou, gathering).

A tapestry woven freehand from hand-dyed wool hangs flat on a warm plaster wall, its top hem wrapped round a turned
wooden rod, its warp ends knotted into a fringe at the bottom. A Tree of Life grows from the middle of a village by the
Nile: a short trunk forks into two limbs that climb both sides of the cloth like an arch and meet loosely at the top
under a little madder blossom, round a big field of plain undyed cream wool where the words go. A saffron sun with
woven rays shines under the arch between two rock doves on their perches. In the fork of the trunk sits a nest: three
chicks with their beaks wide open and their mother bringing them a berry (a new arrival in the family), a kingfisher
looking on from the other limb. A hoopoe raises its crest up to the left, a bulbul sings up to the right, two sparrows
sit on little perches along the sides; the branches carry two-tone leaves (a few young ones in saffron), blossoms and
pomegranates, two of them split open on their seeds. Under the tree, the village: mud-brick houses with blue and pink
domes and stepped parapets, a dovecote studded with pots, two date palms heavy with dates, a goat and her kid, a water
buffalo with an egret riding on its back; under that a strip of the Nile in indigo with fish and blue lotus, and a
border of stepped triangles. The palette is natural dyes: undyed cream and oatmeal, madder red and rose, indigo and
sky blue, saffron and ochre, olive and leaf greens, walnut brown, a touch of turquoise.

How it is made. The scene is first painted as a cartoon (NolCart): a map of wool colours drawn with flat shapes and no
outlines, at twice the card's size; eyes and other one-bump details are pinned to single bumps (dot). Where two colour
areas meet along a horizontal edge (the river's bands, the sun's rings, the nest's twigs, the ground) the cartoon
interlocks them in teeth of different lengths, one warp wide: the weaver's hatching (nol_comb). Then it is woven
(nol_weave): 144 hand-strung warps 6 px apart, their spacing a touch uneven, carry weft passes 2.5 px high; every pass
takes one colour per warp, the colour the cartoon mostly has in that cell, so every edge comes out in the steps and
diagonals of real weaving. Weft-faced plain weave shows only every other pass on each warp, so each warp is a rib of
little bumps two passes tall, offset by one pass from its neighbours' (a colour changed pass by pass shows as vertical
dashes, as it does on the loom); each bump is shaded as plied wool (a rounded bead with slanted ply grooves and a
little fuzz) under light from the upper left. Round things are woven with eccentric wefts: the passes arch over the
sun, the fruit and the domes and sag in the nest (nol_ecc). Where two colours meet along a vertical edge for five passes
or more, each weft turns back on its own warp and leaves a slit, a dark hairline. Every dye has its lots (nol_abrash):
broad horizontal bands of a slightly different shade that do not change at quite the same pass across the cloth, and
every pass its own small difference; fibres stray over the edges and a few loose hairs lie on top. Then the cloth is
hung (nol_hang): it ripples very slightly (least where the words go) and the window's light falls off toward the lower
right, its selvedges wave over a sliver of plaster wall with the cloth's shadow, the hem round the rod is a woven
cylinder throwing a soft shadow, and the warp ends below the last pass are gathered four by four into knots
(nol_fringe). Rendered at S = 2 (NOL_S=1 for a fast preview, NOL_FLAT=1 for the bare cartoon).
"""
import os
import numpy as np
import cv2
from kit import H, W, F, C, fbm, blur, rng, finish, shift, plaster

S = int(os.environ.get('NOL_S', '2'))             # the cloth is woven at S x the card's size and brought down at the end
HH, WW = H * S, W * S
CS = 2                                              # the cartoon is drawn at twice the card's size
X0, X1 = 18.0, 882.0                                # the selvedges (card px)
NWARP = 144
PW = (X1 - X0) / NWARP                              # warp pitch: 6.0 px
PF = 2.5                                            # one weft pass
NPASS = int(H / PF) + 8
ROD_Y, ROD_R = 26.0, 14.5                           # the turned rod: its axis and radius
HEM_R = ROD_R + 3.2                                 # the hem wrapped round it
TOP = ROD_Y + HEM_R - 2.0                           # where the flat cloth starts
BOT = 1550.0                                        # the last weft pass; the warp ends are knotted below
CLEAR = (148.0, 462.0, 752.0, 1104.0)               # the calm cream field for the words: nothing is drawn in it


def ap_unit(*v):
    v = np.array(v, F)
    return v / np.linalg.norm(v)


LIGHT = ap_unit(-0.46, -0.62, 0.64)                 # a window up to the left
EXPO = 1.10                                         # exposure of the woven cloth
RELIEF, FIELD_CALM = 0.78, 0.30                     # depth of the yarn's relief, and how much calmer it is in the field
KMEAN = 0.92                                        # the yarn's mean shading
NZ = {'bump': 0.035, 'fuzz': 0.045, 'hairs': 9000, 'stray': 1.0}    # each bump's own shade, fuzz, loose hairs, stray fibres

# ------------------------------------------------------------------ the wools
NOL_COLS = {
    'cream': '#EBE1C8', 'ivory': '#F2EAD6', 'oat': '#D8C9A9', 'fawn': '#B7976A', 'camel': '#94714A',
    'walnut': '#684327', 'dkwal': '#432C1C', 'char': '#2B2420', 'madder': '#B0392A', 'dkmad': '#80231D',
    'rose': '#D67B69', 'blush': '#E9B39F', 'indigo': '#25386A', 'dkind': '#18254B', 'blue': '#3E6497',
    'sky': '#85A8C9', 'pale': '#C2D4E0', 'saffron': '#E6A630', 'ochre': '#BE832C', 'gold': '#F0C96A',
    'olive': '#7A7833', 'leaf': '#547B39', 'dkleaf': '#35562A', 'lime': '#99AC53', 'turq': '#2A9792',
    'orange': '#D3682B', 'slate': '#6B7580', 'dove': '#A9B1B7', 'white': '#F5F0E4', 'pink': '#D8906B',
}
NAMES = list(NOL_COLS)
K = {n: i for i, n in enumerate(NAMES)}
NL = len(NAMES)
# how much each wool's dye lots differ (lightness), and how warm or cool a lot can run
ABRASH = {n: (0.040, 0.020) for n in NAMES}
ABRASH.update({'cream': (0.020, 0.016), 'ivory': (0.016, 0.012), 'oat': (0.030, 0.018), 'white': (0.016, 0.010),
               'indigo': (0.070, 0.020), 'dkind': (0.060, 0.015), 'madder': (0.050, 0.020), 'walnut': (0.050, 0.020)})


def lofbm(cells, octaves, seed):
    """Low-frequency noise at the working size: made at the card's size and scaled up (kind to memory)."""
    a = fbm(H, W, cells, octaves, seed)
    return a if S == 1 else cv2.resize(a, (WW, HH), interpolation=cv2.INTER_LINEAR)


def ap_ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# ------------------------------------------------------------------ geometry
def crv(pts, n=10, closed=False):
    """Catmull-Rom curve through a few control points."""
    p = np.asarray(pts, np.float64).reshape(-1, 2)
    p = np.vstack([p[-1:], p, p[:2]]) if closed else np.vstack([p[:1], p, p[-1:]])
    out = []
    for i in range(1, len(p) - 2):
        p0, p1, p2, p3 = p[i - 1], p[i], p[i + 1], p[i + 2]
        for t in np.linspace(0, 1, n, endpoint=False):
            t2, t3 = t * t, t * t * t
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    if not closed:
        out.append(p[-2])
    return np.array(out)


def resample(pts, step=1.0):
    p = np.asarray(pts, np.float64).reshape(-1, 2)
    seg = np.hypot(*np.diff(p, axis=0).T)
    cum = np.concatenate([[0.0], np.cumsum(seg)])
    L = float(cum[-1])
    s = np.linspace(0, L, max(2, int(L / step) + 1))
    return np.stack([np.interp(s, cum, p[:, 0]), np.interp(s, cum, p[:, 1])], 1), s, L


def tube_pts(pts, w0, w1=None, prof=None):
    """Outline of a stroke along a path whose width runs from w0 to w1 (or follows prof(t) * w0)."""
    q, s, L = resample(pts, 0.6)
    t = np.gradient(q, axis=0)
    t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9)
    nv = np.stack([-t[:, 1], t[:, 0]], 1)
    u = s / max(L, 1e-9)
    w = prof(u) * w0 if prof is not None else w0 + ((w0 if w1 is None else w1) - w0) * u
    return np.vstack([q + nv * (w[:, None] / 2), (q - nv * (w[:, None] / 2))[::-1]])


def ell_pts(cx, cy, rx, ry, ang=0.0, n=48):
    t = np.linspace(0, 2 * np.pi, n, endpoint=False)
    x, y = rx * np.cos(t), ry * np.sin(t)
    a = np.radians(ang)
    return np.stack([cx + x * np.cos(a) - y * np.sin(a), cy + x * np.sin(a) + y * np.cos(a)], 1)


def rect(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


class Tf:
    """A motif's own frame: drawn facing right at unit scale, placed at (ox, oy), scaled, maybe mirrored, turned."""

    def __init__(self, ox, oy, s=1.0, flip=False, rot=0.0):
        self.ox, self.oy, self.s, self.fl = ox, oy, s, (-1.0 if flip else 1.0)
        self.c, self.sn = np.cos(np.radians(rot)), np.sin(np.radians(rot))

    def __call__(self, pts):
        p = np.asarray(pts, np.float64).reshape(-1, 2).copy()
        p[:, 0] *= self.fl
        x = p[:, 0] * self.c - p[:, 1] * self.sn
        y = p[:, 0] * self.sn + p[:, 1] * self.c
        return np.stack([x * self.s + self.ox, y * self.s + self.oy], 1)

    def pt(self, x, y):
        return tuple(self([(x, y)])[0])


def warp_x(i):
    return X0 + i * PW


# ------------------------------------------------------------------ the cartoon
class NolCart:
    """The cartoon: a wool (an index into NOL_COLS) for every pixel, at CS x the card, drawn with flat shapes."""

    def __init__(self):
        self.lab = np.full((H * CS, W * CS), K['cream'], np.uint8)
        self.dots = []                  # single bumps that must be woven in a wool: (x, y, wool) - eyes, tiny beaks
        self.ecc = []                   # eccentric wefts: (cx, cy, rx, amp, y_top, y_bottom)

    def q(self, pts):
        return np.round(np.asarray(pts, np.float64).reshape(-1, 2) * CS * 16).astype(np.int32)

    def fill(self, pts, col, only=None):
        if only is None:
            cv2.fillPoly(self.lab, [self.q(pts)], K[col], cv2.LINE_8, 4)
        else:
            self.put(self.mask(pts) & only, col)

    def mask(self, pts):
        m = np.zeros(self.lab.shape, np.uint8)
        cv2.fillPoly(m, [self.q(pts)], 1, cv2.LINE_8, 4)
        return m.view(bool)

    def put(self, m, col):
        self.lab[m] = K[col]

    def tube(self, pts, w0, w1=None, col='walnut', caps=True, prof=None, only=None):
        o = tube_pts(pts, w0, w1, prof)
        self.fill(o, col, only)
        if caps:
            q = np.asarray(pts, np.float64).reshape(-1, 2)
            ww1 = (prof(1.0) * w0 if prof is not None else (w0 if w1 is None else w1))
            ww0 = (prof(0.0) * w0 if prof is not None else w0)
            for (x, y), w in ((q[0], ww0), (q[-1], ww1)):
                if w > 2.5:
                    self.fill(ell_pts(x, y, w / 2, w / 2, 0, 20), col, only)

    def ell(self, cx, cy, rx, ry, col, ang=0.0, only=None):
        self.fill(ell_pts(cx, cy, rx, ry, ang), col, only)

    def dot(self, x, y, col):
        self.dots.append((float(x), float(y), K[col]))


def nol_comb(c, xa, xb, yfun, up, dn, lo=3, hi=9, seed=0, only=None, slope=0.9):
    """Hatching: along a boundary y = yfun(x) between wool `up` above and `dn` below, interlock the two in teeth one
    warp wide and lo..hi passes long, the long and short ones in an uneven rhythm, as a weaver does it."""
    r = rng(seed)
    i0, i1 = int(np.ceil((xa - X0) / PW)), int(np.floor((xb - X0) / PW))
    for i in range(i0, i1):
        xl, xr = warp_x(i), warp_x(i + 1)
        y = float(yfun((xl + xr) / 2))
        if not np.isfinite(y):
            continue
        if slope is not None:
            dy = abs(float(yfun(xr)) - float(yfun(xl))) / PW
            if not np.isfinite(dy) or dy > slope:
                continue
        t = PF * (lo + (hi - lo) * (0.5 + 0.5 * np.sin(i * 2.17 + seed)) ** 1.5 * (0.6 + 0.4 * r.random()))
        if (i + seed) % 2 == 0:
            c.fill(rect(xl, y, xr, y + t), up, only)
        else:
            c.fill(rect(xl, y - t, xr, y), dn, only)


# ------------------------------------------------------------------ motifs: plants and fruit
def leaf(c, bx, by, ang, L, wd, cols=('leaf', 'dkleaf'), bend=0.25):
    """A two-tone almond leaf: the half facing up lighter, the other deeper, meeting along the midrib."""
    t = np.linspace(0, 1, 24)
    a = np.radians(ang)
    ux, uy = np.cos(a), np.sin(a)
    nx, ny = -uy, ux
    off = bend * L * 0.22 * np.sin(np.pi * t)
    mx, my = bx + ux * L * t + nx * off, by + uy * L * t + ny * off
    w = wd / 2 * np.sin(np.pi * np.clip(t, 0, 1) ** 0.8) ** 0.8
    s1 = np.stack([mx + nx * w, my + ny * w], 1)
    s2 = np.stack([mx - nx * w, my - ny * w], 1)
    mid = np.stack([mx, my], 1)
    up_first = ny < 0
    c.fill(np.vstack([s1, mid[::-1]]), cols[0] if up_first else cols[1])
    c.fill(np.vstack([s2, mid[::-1]]), cols[1] if up_first else cols[0])


def inside(px, py, boxes, pad=4.0):
    return any(x0 - pad < px < x1 + pad and y0 - pad < py < y1 + pad for (x0, y0, x1, y1) in boxes)


def leaves_along(c, pts, seed, every=30.0, L=(40, 54), wd=(16, 21), start=0.05, end=1.0, side=0, spread=48,
                 avoid=(), cols=None):
    """Leaves in alternate pairs along a branch. A leaf that would reach into the calm field (or an `avoid` box)
    lies closer along the branch and shorter, or is left out."""
    r = rng(seed)
    q, _, Ltot = resample(pts, 1.0)
    pal = cols or [('leaf', 'dkleaf'), ('lime', 'olive'), ('olive', 'dkleaf'), ('lime', 'leaf'), ('leaf', 'dkleaf'),
                   ('lime', 'olive'), ('olive', 'dkleaf'), ('lime', 'leaf'), ('gold', 'ochre')]
    pos = start * Ltot + r.uniform(0, every * 0.5)
    k = 0
    boxes = (CLEAR,) + tuple(avoid)
    while pos < end * Ltot:
        i = min(len(q) - 1, int(pos))
        j = min(len(q) - 1, i + 3)
        tx, ty = q[j] - q[max(0, i - 3)]
        base = np.degrees(np.arctan2(ty, tx))
        sd = (1 if k % 2 == 0 else -1) if side == 0 else side
        ln0, wd0, sp0 = r.uniform(*L), r.uniform(*wd), spread + r.uniform(-10, 10)
        bx, by = q[i]
        for sp, f in ((sp0, 1.0), (sp0 * 0.55, 0.85), (sp0 * 0.3, 0.7)):
            ang = base + sd * sp
            ln = ln0 * f
            tip = (bx + np.cos(np.radians(ang)) * ln, by + np.sin(np.radians(ang)) * ln)
            mid = ((bx + tip[0]) / 2, (by + tip[1]) / 2)
            if not (inside(*tip, boxes) or inside(*mid, boxes)):
                leaf(c, bx, by, ang, ln, wd0 * (0.8 + 0.2 * f), pal[(k + int(seed)) % len(pal)], bend=sd * 0.3)
                break
        pos += every * r.uniform(0.8, 1.2)
        k += 1


def pomegranate(c, cx, cy, r, tilt=0.0, stalk=None, split=False):
    """A pomegranate hanging by its stalk: madder body, a rosy light on its upper left, a shade low on the right, a
    stepped crown below. Woven with eccentric wefts."""
    if stalk is not None:
        c.tube([stalk, (cx + 0.1 * r, cy - 0.85 * r)], 5.0, 4.0, 'walnut')
    c.ell(cx, cy, r, r * 0.95, 'madder')
    c.ell(cx - 0.30 * r, cy - 0.34 * r, 0.46 * r, 0.30 * r, 'rose', ang=-35)
    c.ell(cx + 0.40 * r, cy + 0.36 * r, 0.44 * r, 0.26 * r, 'dkmad', ang=-35)
    T = Tf(cx, cy, r, rot=tilt)
    c.fill(T([(-0.30, 0.80), (0.30, 0.80), (0.58, 1.44), (0.27, 1.16), (0.11, 1.52), (0.0, 1.22), (-0.11, 1.52),
              (-0.27, 1.16), (-0.58, 1.44)]), 'dkmad')
    if split:                       # the skin split open on one side: seeds in a pale pith
        sd = 1 if tilt <= 0 else -1
        Ts = Tf(cx, cy, r, flip=sd < 0)
        m = c.mask(Ts([(0.02, -0.10), (0.70, -0.42), (0.92, 0.12), (0.52, 0.62), (0.06, 0.36)])) & \
            c.mask(ell_pts(cx, cy, r * 0.90, r * 0.86))
        c.put(m, 'blush')
        ys_, xs_ = np.nonzero(m[::int(round(PF * CS)), ::int(round(PW * CS))])
        for yy, xx in zip(ys_, xs_):
            x_, y_ = (xx * round(PW * CS) + 0.5) / CS, (yy * round(PF * CS) + 0.5) / CS
            if (int((x_ - X0) / PW) + int(y_ / PF)) % 3 != 0:
                c.dot(x_, y_, 'madder')
    c.ecc.append((cx, cy, r * 1.7, r * 0.30, cy - 2.4 * r, cy + 1.3 * r))


def dates(c, x, y, seed, strands=5, length=34.0, wide=1.0, cols=('ochre', 'madder', 'dkmad', 'saffron', 'madder', 'orange')):
    """A bunch of dates: a stalk, and strands hanging from it with long dates on them."""
    r = rng(seed)
    c.tube(crv([(x, y), (x + 5, y + 8), (x + 8, y + 16)], 6), 5.5, 4.5, 'ochre')
    hx, hy = x + 8, y + 16
    for k in range(strands):
        sx = hx + (k - (strands - 1) / 2) * 10.5 * wide
        ln = length * (0.75 + 0.25 * r.random()) * (1 - 0.25 * abs(k - (strands - 1) / 2) / max(1, strands / 2))
        c.tube([(hx, hy), (sx, hy + 7), (sx + r.normal(0, 1), hy + 9 + ln)], 2.6, 2.2, 'ochre', caps=False)
        for m in range(3):
            yy = hy + 15 + m * ln / 3.2
            col = cols[int(r.integers(0, len(cols)))]
            c.ell(sx + r.normal(0, 1), yy, 4.4, 7.4, col, ang=r.uniform(-10, 10))


def blossom(c, x, y, r, petal='rose', heart='saffron'):
    for k in range(5):
        a = -np.pi / 2 + k * 2 * np.pi / 5
        c.ell(x + np.cos(a) * r * 0.62, y + np.sin(a) * r * 0.62, r * 0.50, r * 0.42, petal, ang=np.degrees(a))
    c.ell(x, y, r * 0.38, r * 0.38, heart)


# ------------------------------------------------------------------ motifs: birds (all drawn facing right)
def dove(c, x, y, s=1.0, flip=False):
    """A rock dove: blue-grey, a paler wing with two black bars, a black band at the end of its tail, the sheen of
    turquoise and rose on its neck."""
    T = Tf(x, y, s, flip)
    tail = T([(-26, -27), (-64, -26), (-66, -15), (-26, -15)])
    c.fill(tail, 'slate')
    c.fill(T(rect(-67, -28, -57, -13)), 'char', only=c.mask(tail))
    c.fill(T(ell_pts(-4, -24, 32, 18, -8)), 'dove')
    c.fill(T(ell_pts(17, -31, 16, 15.5)), 'dove')
    c.fill(T(ell_pts(29, -46, 11, 10.5)), 'dove')
    c.fill(T(ell_pts(20, -34, 8, 7.5, 20)), 'turq')
    c.fill(T(ell_pts(15, -28, 6.5, 5.5, 20)), 'rose')
    wing = T(crv([(-40, -22), (-26, -35), (-4, -40), (10, -34), (4, -25), (-14, -19)], 6, closed=True))
    c.fill(wing, 'pale')
    wm = c.mask(wing)
    for xb in (-20, -6):
        c.fill(T([(xb - 3.5, -44), (xb + 3.5, -44), (xb - 2.5, -14), (xb - 9.5, -14)]), 'char', only=wm)
    c.fill(T([(37, -50), (48, -46), (37, -42)]), 'blush')
    c.dot(*T.pt(31, -48), 'char')
    for fx in (-4, 6):
        c.tube(T([(fx, -10), (fx + 1, 0)]), 3.6 * s, 3.6 * s, 'rose', caps=False)


def hoopoe(c, x, y, s=1.0, flip=False):
    T = Tf(x, y, s, flip)
    tail = T([(-22, -34), (-66, -22), (-70, -9), (-20, -22)])
    c.fill(tail, 'char')
    c.fill(T([(-48, -32), (-41, -33), (-45, -14), (-52, -13)]), 'white', only=c.mask(tail))
    c.fill(T(ell_pts(0, -30, 30, 17, -12)), 'pink')
    c.fill(T(ell_pts(7, -21, 20, 9, -12)), 'blush')
    wing = T(crv([(-34, -32), (-14, -44), (12, -44), (20, -34), (4, -24), (-24, -22)], 6, closed=True))
    wm = c.mask(wing)
    c.put(wm, 'char')
    for k in range(4):
        xb = -25 + k * 10.5
        c.fill(T([(xb, -48), (xb + 5.5, -48), (xb + 1.5, -18), (xb - 4, -18)]), 'white', only=wm)
    for k, a in enumerate(np.linspace(-172, -80, 6)):
        ar = np.radians(a)
        ln = 29 + 6 * np.sin(k * 0.9)
        tip = (26 + np.cos(ar) * ln, -50 + np.sin(ar) * ln)
        mid = (26 + np.cos(ar) * ln * 0.70, -50 + np.sin(ar) * ln * 0.70)
        c.tube(T([(26, -50), mid]), 4.0 * s, 8.0 * s, 'orange')
        c.tube(T([mid, tip]), 8.0 * s, 5.0 * s, 'char')
    c.fill(T(ell_pts(26, -50, 11.5, 11)), 'pink')
    c.tube(T(crv([(34, -52), (50, -50), (69, -41)], 8)), 4.6 * s, 1.8 * s, 'char', caps=False)
    c.dot(*T.pt(29, -52), 'char')
    for fx in (-4, 6):
        c.tube(T([(fx, -14), (fx + 1, 0)]), 3.2 * s, 3.2 * s, 'char', caps=False)


def kingfisher(c, x, y, s=1.0, flip=False):
    T = Tf(x, y, s, flip)
    c.fill(T([(-12, -16), (-31, -2), (-23, 4), (-6, -9)]), 'indigo')
    c.fill(T(ell_pts(0, -22, 17, 19, -25)), 'orange')
    wing = T(crv([(-18, -12), (-15, -32), (-3, -42), (9, -37), (4, -22), (-8, -9)], 6, closed=True))
    c.fill(wing, 'turq')
    c.fill(T(crv([(-18, -12), (-14, -23), (-6, -16), (-10, -8)], 4, closed=True)), 'blue')
    c.fill(T(ell_pts(10, -45, 13.5, 12)), 'blue')
    c.fill(T(ell_pts(3, -50, 8, 5, -10)), 'turq')
    c.fill(T(ell_pts(15, -41, 8.5, 4.2, 8)), 'orange')
    c.fill(T(ell_pts(19, -33, 6.5, 4.8, 20)), 'white')
    c.fill(T(ell_pts(1, -38, 4.8, 3.8)), 'white')
    c.fill(T([(20, -49), (49, -43), (20, -40)]), 'char')
    c.dot(*T.pt(14, -47), 'char')
    for fx in (-2, 5):
        c.tube(T([(fx, -5), (fx + 1, 1)]), 3.2 * s, 3.2 * s, 'madder', caps=False)


def bulbul(c, x, y, s=1.0, flip=False, body='fawn', belly='oat', head='char', wing='camel', vent='saffron', berry=False):
    T = Tf(x, y, s, flip)
    c.fill(T([(-14, -22), (-50, -12), (-48, -2), (-12, -12)]), 'dkwal')
    c.fill(T(ell_pts(0, -22, 22, 13.5, -18)), body)
    c.fill(T(ell_pts(6, -15, 15, 8, -18)), belly)
    c.fill(T(ell_pts(-13, -13, 7, 5, -10)), vent)
    c.fill(T(crv([(-22, -20), (-8, -33), (10, -31), (4, -20), (-14, -14)], 6, closed=True)), wing)
    c.fill(T(ell_pts(18, -37, 11, 10)), head)
    c.fill(T([(9, -44), (3, -56), (16, -46)]), head)
    c.fill(T([(27, -41), (37, -37), (27, -33)]), 'char' if head != 'char' else 'dkwal')
    c.dot(*T.pt(21, -39), 'white' if head == 'char' else 'char')
    if berry:
        c.ell(*T.pt(40, -37), 6.0 * s, 6.0 * s, 'madder')
    for fx in (-3, 5):
        c.tube(T([(fx, -9), (fx + 1, 0)]), 3.2 * s, 3.2 * s, 'dkwal', caps=False)


def sparrow(c, x, y, s=1.0, flip=False):
    T = Tf(x, y, s, flip)
    c.fill(T([(-12, -16), (-37, -9), (-35, -1), (-10, -9)]), 'dkwal')
    c.fill(T(ell_pts(0, -17, 19, 11.5, -15)), 'fawn')
    c.fill(T(ell_pts(5, -12, 12, 6.5, -15)), 'oat')
    wing = T(crv([(-18, -16), (-6, -27), (8, -24), (2, -14), (-12, -11)], 6, closed=True))
    c.fill(wing, 'camel')
    c.fill(T([(-12, -23), (-2, -25), (-6, -14), (-14, -14)]), 'dkwal', only=c.mask(wing))
    c.fill(T(ell_pts(14, -29, 9.5, 9)), 'slate')
    c.fill(T(ell_pts(17, -26, 5.5, 4)), 'white')
    c.fill(T([(16, -22), (25, -22), (19, -15)]), 'char')
    c.fill(T([(22, -32), (30, -29), (22, -26)]), 'char')
    c.dot(*T.pt(17, -31), 'char')
    for fx in (-2, 5):
        c.tube(T([(fx, -7), (fx + 1, 0)]), 3.0 * s, 3.0 * s, 'dkwal', caps=False)


def chick(c, x, y, ang, s=1.0):
    """A chick's head on its neck rising out of the nest, its beak gaping wide toward `ang` (degrees, 0 = right)."""
    T = Tf(x, y, s, rot=ang + 90)
    c.tube([(x, y + 30 * s), (x, y + 4 * s)], 15 * s, 14 * s, 'dove')
    c.fill(T(ell_pts(0, 0, 13.5, 12.5)), 'dove')
    c.fill(T(crv([(-13, 2), (-9, 11), (0, 14), (9, 11), (13, 2), (0, 7)], 5, closed=True)), 'slate')
    c.fill(T([(-9, -6), (-21, -27), (-12, -27), (-2, -9)]), 'gold')
    c.fill(T([(9, -6), (21, -27), (12, -27), (2, -9)]), 'saffron')
    c.fill(T([(-5, -9), (-13, -25), (13, -25), (5, -9)]), 'madder')
    c.dot(*T.pt(-9, -1), 'char')
    c.dot(*T.pt(9, -1), 'char')


def nest(c, cx, cy, w=124.0, h=44.0, seed=0):
    """A nest: a bowl of twigs in bands of browns hatched into each other, a few twig ends sticking out. Its wefts sag
    like the bowl."""
    hw = w / 2
    bowl = crv([(-hw, 0), (-hw + 5, 16), (-hw + 22, 33), (0, h), (hw - 22, 33), (hw - 5, 16), (hw, 0), (hw - 12, -6),
                (0, -8), (-hw + 12, -6)], 8, closed=True) + np.array([cx, cy])
    m = c.mask(bowl)
    c.put(m, 'camel')
    cols = ['fawn', 'walnut', 'ochre', 'dkwal', 'camel']
    ys = [cy - 9, cy + 4, cy + 15, cy + 25, cy + 34, cy + h + 4]
    for k in range(5):
        c.fill(rect(cx - hw - 4, ys[k], cx + hw + 4, ys[k + 1]), cols[k], only=m)
    for k in range(1, 5):
        yb = ys[k]
        nol_comb(c, cx - hw, cx + hw, lambda xx, yb=yb: yb + 0 * xx, cols[k - 1], cols[k], 2, 5, seed + k, only=m)
    r = rng(seed)
    for k in range(8):
        sd = -1 if k % 2 == 0 else 1
        a = np.radians((196 if sd < 0 else -16) + r.uniform(-22, 22))
        bx = cx + sd * hw * r.uniform(0.62, 0.95)
        by = cy + r.uniform(-4, h * 0.55)
        c.tube([(bx, by), (bx + np.cos(a) * r.uniform(14, 24), by + np.sin(a) * r.uniform(6, 14))], 4.2, 3.0,
               ['dkwal', 'walnut', 'fawn'][k % 3], caps=False)
    c.ecc.append((cx, cy + h * 0.5, hw + 16, -6.0, cy - 12, cy + h + 14))


# ------------------------------------------------------------------ motifs: the village and the river
def house(c, x0, x1, ytop, yb, wall='ochre', dome=None, windows=(), door=None, band=None, steps=False):
    c.fill(rect(x0, ytop, x1, yb), wall)
    if steps:                                          # a stepped parapet
        n = max(3, int(round((x1 - x0) / 15)))
        for k in range(0, n, 2):
            xa = x0 + (x1 - x0) * k / n
            c.fill(rect(xa, ytop - 8, xa + (x1 - x0) / n, ytop), wall)
    if band:
        c.fill(rect(x0, ytop + 6, x1, ytop + 12), band)
    if dome:
        dx, dr, dcol = dome
        c.fill([(dx - dr, ytop + 1)] + [(dx + dr * np.cos(a), ytop + 1 - dr * 0.95 * np.sin(a)) for a in np.linspace(np.pi, 0, 30)],
               dcol)
        c.tube([(dx, ytop - dr * 0.95 + 2), (dx, ytop - dr * 0.95 - 10)], 3.6, 3.6, 'walnut', caps=False)
        c.ell(dx, ytop - dr * 0.95 - 11, 4.2, 4.2, 'saffron')
        c.ecc.append((dx, ytop - dr * 0.4, dr * 1.4, dr * 0.16, ytop - dr * 1.9, ytop + 4))
    for (wx, wy, ww, wh, wc) in windows:
        c.fill(rect(wx - ww / 2, wy, wx + ww / 2, wy + wh), wc)
        c.ell(wx, wy, ww / 2, ww / 2.4, wc)
    if door:
        ddx, dw, dh, dcol = door
        c.fill(rect(ddx - dw / 2, yb - dh, ddx + dw / 2, yb), dcol)
        c.ell(ddx, yb - dh, dw / 2, dw / 2.2, dcol)


def dovecote(c, cx, ytop, yb, wb=68.0, wt=40.0):
    """A village dovecote: a tower tapering up to a round white top, studded with rows of pots, plaster ledges between
    the rows for the pigeons to land on."""
    body = crv([(-wb / 2, 0), (-wb / 2 + 4, -(yb - ytop) * 0.55), (-wt / 2, -(yb - ytop)), (wt / 2, -(yb - ytop)),
                (wb / 2 - 4, -(yb - ytop) * 0.55), (wb / 2, 0)], 8) + np.array([cx, yb])
    c.fill(body, 'fawn')
    ledges = np.arange(ytop + 14, yb - 26, 16.0)
    for k, yy in enumerate(ledges):
        frac = (yy - ytop) / (yb - ytop)
        half = (wt + (wb - wt) * frac ** 0.8) / 2 - 7
        i0, i1 = int(np.ceil((cx - half - X0) / PW)), int(np.floor((cx + half - X0) / PW))
        for i in range(i0, i1 + 1):
            if (i + k) % 2 == 0:
                c.dot(warp_x(i) + PW / 2, yy, 'dkwal')
        c.fill(rect(cx - half - 7, yy + 6.0, cx + half + 7, yy + 9.0), 'ivory')
    c.fill(rect(cx - wt / 2 - 5, ytop - 6, cx + wt / 2 + 5, ytop + 2), 'ivory')
    c.fill([(cx - 20, ytop - 5)] + [(cx + 20 * np.cos(a), ytop - 5 - 24 * np.sin(a)) for a in np.linspace(np.pi, 0, 24)], 'pale')
    c.ell(cx, ytop - 31, 4.0, 4.0, 'madder')
    c.ecc.append((cx, ytop - 14, 28, 3.2, ytop - 44, ytop))
    c.fill(rect(cx - 7, yb - 24, cx + 7, yb), 'dkwal')
    c.ell(cx, yb - 24, 7, 6, 'dkwal')


def palm(c, x, yb, ytop, lean=0.0, seed=0):
    """A date palm: a trunk ringed in two browns, a crown of arching two-tone fronds, dates under the crown."""
    trunk = crv([(x, yb), (x + lean * 0.4, (yb + ytop) / 2), (x + lean, ytop)], 10)
    tm = c.mask(tube_pts(trunk, 15, 11))
    c.put(tm, 'camel')
    for k, yy in enumerate(np.arange(ytop + 6, yb, 10.0)):
        xx = x + lean * (1 - (yy - ytop) / (yb - ytop))
        c.fill([(xx - 10, yy), (xx + 10, yy - 6), (xx + 10, yy - 1), (xx - 10, yy + 5)], 'walnut', only=tm)
    cx, cy = x + lean, ytop
    dc = ('ochre', 'orange', 'saffron', 'ochre', 'dkmad')
    dates(c, cx - 18, cy + 4, seed + 1, strands=3, length=16, wide=0.85, cols=dc)
    dates(c, cx + 2, cy + 6, seed + 2, strands=3, length=18, wide=0.85, cols=dc)
    tips = ((-74, 22), (-66, -16), (-38, -44), (-4, -52), (32, -46), (62, -18), (72, 24), (-46, 38), (48, 40))
    for k, (tx, ty) in enumerate(tips):
        L = float(np.hypot(tx, ty))
        a = float(np.degrees(np.arctan2(ty, tx)))
        bend = 0.9 if tx < 0 else -0.9
        cols = [('leaf', 'dkleaf'), ('lime', 'olive'), ('olive', 'dkleaf')][k % 3]
        leaf(c, cx, cy, a, L, 15, cols, bend=bend)


def buffalo(c, x, y, s=1.0, flip=False):
    """A water buffalo walking, its heavy horns swept back along its neck, an egret riding on its back."""
    T = Tf(x, y, s, flip)
    for lx, ln in ((-38, 0), (-24, 3), (18, 0), (32, 3)):
        c.fill(T(rect(lx - 6, -30, lx + 6, -ln)), 'char')
        c.fill(T(rect(lx - 6, -6 - ln, lx + 6, -ln)), 'dkwal')
    c.fill(T(crv([(-54, -34), (-48, -52), (-26, -58), (4, -60), (26, -66), (40, -62), (46, -44), (38, -26), (6, -22),
                  (-34, -22), (-52, -26)], 8, closed=True)), 'char')
    c.tube(T(crv([(-40, -54), (-10, -58), (22, -64)], 8)), 6.5 * s, 4.5 * s, 'slate', caps=False)
    c.tube(T(crv([(-52, -48), (-59, -36), (-59, -18)], 6)), 3.6 * s, 3.0 * s, 'char', caps=False)
    c.fill(T(ell_pts(-59, -15, 4, 6)), 'char')
    c.fill(T(crv([(36, -60), (50, -58), (62, -48), (72, -32), (70, -22), (58, -22), (44, -38)], 8, closed=True)), 'char')
    c.fill(T(ell_pts(68, -25, 8, 6.5, 30)), 'dkwal')
    for sd in (-1, 1):
        c.tube(T(crv([(52 + sd * 4, -58), (52 + sd * 18, -62), (52 + sd * 28, -74), (52 + sd * 22, -88)], 8)),
               12.0 * s, 3.4 * s, 'slate', caps=False)
        c.fill(T(ell_pts(52 + sd * 12, -53, 7.5, 3.6, sd * 20)), 'dkwal')
    c.dot(*T.pt(57, -48), 'oat')
    # the egret on its back, its body on the buffalo's dark back so it shows
    c.fill(T(ell_pts(-16, -60, 14, 7.5, -10)), 'white')
    c.fill(T([(-28, -60), (-40, -54), (-26, -56)]), 'white')
    c.tube(T(crv([(-4, -64), (0, -73), (-2, -80)], 6)), 5.6 * s, 4.6 * s, 'white', caps=False)
    c.fill(T(ell_pts(0, -82, 5.8, 5)), 'white')
    c.fill(T([(4, -84), (17, -81), (4, -79)]), 'saffron')
    c.dot(*T.pt(1, -83), 'char')


def goat(c, x, y, s=1.0, flip=False, col='camel', patch='dkwal', horns=True):
    """A village goat: long drooping ears, horns swept back, a beard, a short tail held up."""
    T = Tf(x, y, s, flip)
    for lx in (-15, -8, 11, 18):
        c.fill(T(rect(lx - 3, -24, lx + 3, 0)), col)
        c.fill(T(rect(lx - 3, -4, lx + 3, 0)), 'dkwal' if col != 'dkwal' else 'oat')
    c.fill(T(ell_pts(0, -29, 25, 12.5)), col)
    c.fill(T(ell_pts(-8, -32, 10, 7, 8)), patch)
    c.fill(T([(-21, -35), (-27, -48), (-17, -38)]), col)
    c.tube(T([(14, -33), (25, -48)]), 12 * s, 10 * s, col)
    c.fill(T(ell_pts(32, -47, 12, 7.5, 38)), col)
    if horns:
        c.tube(T(crv([(26, -54), (21, -64), (12, -67)], 6)), 5.0 * s, 2.4 * s, 'char', caps=False)
    c.fill(T(ell_pts(24, -42, 10, 4.0, 72)), patch)
    c.fill(T([(36, -40), (38, -30), (32, -38)]), patch)
    c.dot(*T.pt(31, -50), 'char')


def fish(c, cx, cy, L, col, stripe, flip=False, fin=None):
    T = Tf(cx, cy, L / 52.0, flip)
    body = T(crv([(-22, 0), (-10, -9), (8, -10.5), (22, -5), (27, 0), (22, 5), (8, 10.5), (-10, 9)], 8, closed=True))
    m = c.mask(body)
    c.put(m, col)
    c.fill(T([(-20, 0), (-34, -11), (-29, 0), (-34, 11)]), fin or stripe)
    c.fill(T([(-4, -9), (4, -16), (8, -9)]), fin or stripe)
    for xb in (-6, 6):
        c.fill(T(rect(xb - 2.6, -12, xb + 2.6, 12)), stripe, only=m)
    c.dot(*T.pt(17, -2), 'char')


def lotus(c, x, ybase, ytop, lean=0.0):
    """A blue lotus: a stem rising from the riverbed and a cup of pointed petals."""
    c.tube(crv([(x, ybase), (x + lean * 0.5, (ybase + ytop) / 2), (x + lean, ytop + 8)], 8), 4.6, 4.0, 'leaf', caps=False)
    fx, fy = x + lean, ytop
    c.fill([(fx - 10, fy + 10), (fx + 10, fy + 10), (fx + 5, fy + 16), (fx - 5, fy + 16)], 'leaf')
    for a, L, wd, col in ((-152, 21, 10, 'blue'), (-28, 21, 10, 'blue'), (-122, 25, 11, 'sky'), (-58, 25, 11, 'sky'),
                          (-90, 27, 12, 'pale')):
        a2 = np.radians(a)
        base = (fx, fy + 9)
        tip = (fx + np.cos(a2) * L, fy + 9 + np.sin(a2) * L)
        t = np.linspace(0, 1, 14)
        nx, ny = -np.sin(a2), np.cos(a2)
        w = wd / 2 * np.sin(np.pi * t ** 0.75)
        mx, my = base[0] + (tip[0] - base[0]) * t, base[1] + (tip[1] - base[1]) * t
        c.fill(np.vstack([np.stack([mx + nx * w, my + ny * w], 1), np.stack([mx - nx * w, my - ny * w], 1)[::-1]]), col)


def lily_pad(c, x, y, rx, ry):
    m = c.mask(ell_pts(x, y, rx, ry))
    c.put(m, 'leaf')
    c.fill([(x, y), (x + rx * 1.1, y - ry * 0.35), (x + rx * 1.1, y + ry * 0.1)], 'indigo', only=m)
    c.fill(ell_pts(x - rx * 0.25, y - ry * 0.25, rx * 0.5, ry * 0.4), 'lime', only=m)


# ------------------------------------------------------------------ the composition
LIMB_L = [(440, 1266), (396, 1232), (324, 1196), (246, 1162), (184, 1116), (138, 1050), (114, 962), (104, 862),
          (99, 762), (101, 662), (106, 566), (116, 476), (136, 396), (170, 322), (220, 254), (284, 196), (352, 154),
          (420, 128)]
LIMB_R = [(460, 1266), (506, 1230), (580, 1194), (660, 1158), (722, 1110), (766, 1044), (788, 958), (797, 860),
          (801, 762), (799, 662), (794, 566), (784, 476), (764, 396), (730, 322), (680, 254), (616, 196), (548, 154),
          (480, 128)]
LIMB_W = [46, 42, 36, 30, 26, 22, 19, 18, 17, 16, 16, 15, 14, 12, 10, 8, 6, 4]


def limb_prof(n):
    w = np.array(LIMB_W, np.float64)
    return lambda u: np.interp(u, np.linspace(0, 1, n), w) / w[0]


# boxes kept clear of leaves: the sun, the top corners (the guest page's buttons), the birds' own places
AVOID = ((358, 168, 542, 356), (0, 0, 200, 150), (700, 0, 900, 150), (410, 96, 490, 140))


def nol_tree(c, seed):
    """The Tree of Life: trunk with bark streaks, two limbs climbing the sides into an arch, branches, leaves, fruit."""
    trunk = crv([(362, 1452), (394, 1440), (410, 1418), (417, 1380), (420, 1332), (425, 1292), (431, 1262),
                 (469, 1262), (475, 1292), (480, 1332), (483, 1380), (490, 1418), (506, 1440), (538, 1452)], 6)
    tm = c.mask(trunk)
    c.put(tm, 'walnut')
    for k, (xa, wdt, col) in enumerate(((424, 7, 'dkwal'), (439, 6, 'camel'), (454, 7, 'dkwal'), (468, 5, 'camel'))):
        path = crv([(xa - 6 + 3 * k, 1452), (xa + 2, 1380), (xa - 1, 1320), (xa + 1, 1250)], 8)
        c.tube(path, wdt, wdt, col, caps=False, only=tm)
    for xr, sd in ((380, -1), (520, 1)):
        c.tube(crv([(450 + sd * 30, 1424), (xr, 1446), (xr + sd * 18, 1452)], 6), 10, 5, 'dkwal', caps=False)
    for pts, sd in ((LIMB_L, -1), (LIMB_R, 1)):
        path = crv(pts, 10)
        prof = limb_prof(len(pts))
        c.tube(path, LIMB_W[0], col='walnut', prof=prof)
        q, s, L = resample(path, 1.0)
        t = np.gradient(q, axis=0)
        t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9)
        nv = np.stack([-t[:, 1], t[:, 0]], 1)
        w = prof(s / L) * LIMB_W[0]
        outer = nv * (1 if sd < 0 else -1)
        streak = q + outer * (w[:, None] * 0.27)
        c.tube(streak[40:], LIMB_W[0] * 0.30, col='dkwal', prof=lambda u: np.interp(u, [0, 1], [0.34, 0.05]), caps=False)
    br = [
        # upper left
        ([(136, 398), (176, 386), (214, 388), (254, 400)], 10, 4),
        ([(216, 258), (260, 264), (304, 266), (330, 258)], 10, 5),
        ([(172, 324), (148, 282), (136, 232)], 9, 3),
        ([(116, 480), (88, 444), (64, 418)], 9, 3),
        # upper right
        ([(764, 398), (724, 386), (686, 390), (648, 404)], 10, 4),
        ([(684, 258), (640, 264), (596, 266), (570, 258)], 10, 5),
        ([(728, 324), (752, 282), (764, 232)], 9, 3),
        ([(784, 480), (812, 444), (836, 418)], 9, 3),
        # perches on the sides
        ([(103, 846), (128, 840), (152, 842)], 7, 5),
        ([(800, 712), (774, 706), (750, 710)], 7, 5),
        ([(101, 650), (78, 618), (60, 596)], 7, 3),
        ([(799, 910), (822, 880), (840, 860)], 7, 3),
        ([(100, 1010), (76, 990), (58, 960)], 7, 3),
        ([(800, 560), (824, 532), (842, 506)], 7, 3),
        # lower canopy
        ([(324, 1198), (292, 1228), (256, 1244)], 10, 4),
        ([(246, 1164), (212, 1192), (184, 1206)], 9, 3),
        ([(580, 1196), (612, 1228), (648, 1244)], 10, 4),
        ([(660, 1160), (692, 1190), (718, 1204)], 9, 3),
        ([(184, 1118), (150, 1122), (120, 1136)], 8, 3),
        ([(722, 1112), (756, 1118), (784, 1130)], 8, 3),
    ]
    for pts, w0, w1 in br:
        c.tube(crv(pts, 8), w0, w1, 'walnut')
    leaves_along(c, crv(LIMB_L, 10), seed + 1, every=30, start=0.07, end=0.99, avoid=AVOID)
    leaves_along(c, crv(LIMB_R, 10), seed + 2, every=30, start=0.07, end=0.99, avoid=AVOID)
    for k, (pts, _, _) in enumerate(br):
        leaves_along(c, crv(pts, 8), seed + 10 + k, every=22, L=(32, 44), wd=(13, 17), start=0.25, avoid=AVOID)
    pomegranate(c, 326, 300, 23, tilt=8, stalk=(324, 266), split=True)
    pomegranate(c, 252, 432, 21, tilt=-6, stalk=(252, 402))
    pomegranate(c, 128, 614, 19, tilt=10, stalk=(104, 596))
    pomegranate(c, 770, 1006, 20, tilt=-8, stalk=(794, 992))
    pomegranate(c, 286, 1258, 20, tilt=6, stalk=(288, 1232))
    pomegranate(c, 606, 1254, 20, tilt=-6, stalk=(608, 1226))
    pomegranate(c, 574, 300, 23, tilt=-8, stalk=(576, 266), split=True)
    blossom(c, 652, 424, 12, 'rose', 'gold')
    blossom(c, 166, 228, 13, 'rose', 'saffron')
    blossom(c, 450, 118, 15, 'madder', 'gold')
    leaf(c, 438, 122, -158, 34, 14, ('lime', 'olive'), bend=0.4)
    leaf(c, 462, 122, -22, 34, 14, ('leaf', 'dkleaf'), bend=-0.4)
    blossom(c, 738, 226, 13, 'blush', 'madder')
    blossom(c, 132, 940, 11, 'rose', 'saffron')
    blossom(c, 774, 600, 11, 'blush', 'madder')


def nol_sun(c, cx=450.0, cy=262.0):
    """A saffron sun: sixteen woven rays, long and short, round a disc of three rings hatched into each other."""
    for k in range(16):
        a = -np.pi / 2 + k * np.pi / 8 + np.pi / 16
        long_ = k % 2 == 0
        r0, r1 = 50.0, (94.0 if long_ else 76.0)
        hw = np.pi / 16 * (0.66 if long_ else 0.58)
        c.fill([(cx + r0 * np.cos(a - hw), cy + r0 * np.sin(a - hw)), (cx + r1 * np.cos(a), cy + r1 * np.sin(a)),
                (cx + r0 * np.cos(a + hw), cy + r0 * np.sin(a + hw))], 'saffron' if long_ else 'ochre')
    c.ell(cx, cy, 56, 55, 'ochre')
    c.ell(cx, cy, 47, 46, 'saffron')
    c.ell(cx, cy, 29, 28.5, 'gold')
    for r_, inn, out, sd in ((46.5, 'saffron', 'ochre', 5), (28.7, 'gold', 'saffron', 7)):
        def top(x, r_=r_):
            d = r_ * r_ - (x - cx) ** 2
            return cy - np.sqrt(d) if d > 0 else np.nan

        def bot(x, r_=r_):
            d = r_ * r_ - (x - cx) ** 2
            return cy + np.sqrt(d) if d > 0 else np.nan
        ring = c.mask(ell_pts(cx, cy, r_ + 7.5, r_ + 7.5)) & ~c.mask(ell_pts(cx, cy, r_ - 7, r_ - 7))
        nol_comb(c, cx - r_, cx + r_, top, out, inn, 2, 5, sd, only=ring, slope=0.8)
        nol_comb(c, cx - r_, cx + r_, bot, inn, out, 2, 5, sd + 1, only=ring, slope=0.8)
    c.ecc.append((cx, cy, 112, 13.0, cy - 160, cy + 34))


def nol_borders(c):
    """The heading stripes under the rod and the stepped border above the fringe."""
    c.fill(rect(0, 0, W, TOP + 7), 'walnut')
    c.fill(rect(0, TOP + 7, W, TOP + 10), 'cream')
    c.fill(rect(0, TOP + 10, W, TOP + 15), 'madder')
    c.fill(rect(0, TOP + 15, W, TOP + 18), 'cream')
    c.fill(rect(0, TOP + 18, W, TOP + 21), 'walnut')
    yb0, yb1 = 1512.0, BOT + 6
    c.fill(rect(0, yb0, W, yb0 + 5), 'walnut')
    c.fill(rect(0, yb0 + 5, W, yb1 - 9), 'cream')
    c.fill(rect(0, yb1 - 9, W, yb1), 'walnut')
    tw, th = 8 * PW, 26.0
    y0 = yb0 + 5
    for k in range(int(W / tw) + 2):
        x = X0 + k * tw
        col = ['madder', 'indigo', 'saffron', 'indigo'][k % 4]
        pts = [(x, y0 + th)]
        for st in range(4):
            pts += [(x + st * tw / 8, y0 + th - st * th / 4), (x + st * tw / 8, y0 + th - (st + 1) * th / 4)]
        pts += [(x + tw / 2, y0)]
        for st in range(3, -1, -1):
            pts += [(x + tw - st * tw / 8, y0 + th - (st + 1) * th / 4), (x + tw - st * tw / 8, y0 + th - st * th / 4)]
        pts += [(x + tw, y0 + th)]
        c.fill(pts, col)
        c.dot(x + tw / 2 + PW * 0.5, y0 + th * 0.62, 'cream' if col != 'saffron' else 'madder')


def nol_nile(c, seed):
    """The Nile: bands of indigo hatched into each other, little waves, fish, lotus and pads."""
    y0, y1 = 1448.0, 1512.0
    c.fill(rect(0, y0, W, y1), 'indigo')
    c.fill(rect(0, y0 + 20, W, y0 + 40), 'blue')
    c.fill(rect(0, y1 - 10, W, y1), 'dkind')
    nol_comb(c, 0, W, lambda x: y0 + 20 + 2.5 * np.sin(x / 70), 'indigo', 'blue', 3, 8, seed + 1, slope=None)
    nol_comb(c, 0, W, lambda x: y0 + 40 + 2.5 * np.sin(x / 55 + 1), 'blue', 'indigo', 3, 8, seed + 2, slope=None)
    nol_comb(c, 0, W, lambda x: y1 - 10, 'indigo', 'dkind', 2, 5, seed + 3, slope=None)
    r = rng(seed)
    for k in range(24):
        x = 34 + k * 36 + r.uniform(-8, 8)
        y = [y0 + 10, y0 + 30, y0 + 50][k % 3] + r.uniform(-3, 3)
        c.fill(rect(x, y, x + PW * (2 + k % 2), y + PF * 1.6), 'sky' if k % 3 != 1 else 'pale')
    fish(c, 196, 1484, 56, 'madder', 'saffron')
    fish(c, 352, 1472, 46, 'saffron', 'madder', flip=True)
    fish(c, 568, 1488, 54, 'pale', 'indigo', fin='sky')
    fish(c, 726, 1470, 46, 'gold', 'orange', flip=True)
    for (lx, ly, rx, ry) in ((118, 1462, 18, 6.5), (452, 1494, 16, 6), (640, 1460, 17, 6.5), (812, 1490, 16, 6)):
        lily_pad(c, lx, ly, rx, ry)
    lotus(c, 272, 1508, 1450, lean=-4)
    lotus(c, 498, 1506, 1458, lean=5)
    lotus(c, 780, 1508, 1450, lean=-3)


def nol_village(c, seed):
    """The village band: houses with domes and stepped parapets, a dovecote, two date palms, a buffalo and goats."""
    gy = 1428.0
    palm(c, 104, gy, 1302, lean=-6, seed=seed + 1)
    palm(c, 656, gy, 1308, lean=6, seed=seed + 2)
    dovecote(c, 254, 1304, gy, 60, 38)
    house(c, 286, 350, 1354, gy, 'ochre', dome=(318, 28, 'sky'),
          windows=[(302, 1372, 12, 15, 'indigo'), (334, 1372, 12, 15, 'indigo')], door=(318, 15, 24, 'walnut'))
    house(c, 350, 414, 1334, gy, 'rose', windows=[(366, 1356, 12, 15, 'indigo'), (398, 1356, 12, 15, 'indigo'),
                                                  (382, 1394, 12, 15, 'indigo')], band='sky', steps=True)
    house(c, 490, 568, 1338, gy, 'oat', windows=[(510, 1360, 13, 15, 'blue'), (548, 1360, 13, 15, 'blue')],
          door=(529, 17, 28, 'turq'), band='madder', steps=True)
    house(c, 568, 644, 1360, gy, 'ochre', dome=(606, 29, 'blush'), windows=[(588, 1380, 12, 15, 'dkwal'),
                                                                            (624, 1380, 12, 15, 'dkwal')])
    c.fill(rect(0, gy, W, 1448), 'olive')
    c.fill(rect(0, gy + 6, W, gy + 12), 'lime')
    nol_comb(c, 0, W, lambda x: gy + 6, 'olive', 'lime', 1, 4, seed + 5, slope=None)
    nol_comb(c, 0, W, lambda x: gy + 12, 'lime', 'olive', 1, 4, seed + 6, slope=None)
    nol_comb(c, 0, W, lambda x: 1448.0, 'olive', 'indigo', 2, 5, seed + 7, slope=None)
    goat(c, 146, gy + 9, 1.02, False, 'camel', 'dkwal')
    goat(c, 202, gy + 10, 0.70, True, 'fawn', 'white', horns=False)
    buffalo(c, 750, gy + 10, 1.0, True)


def nol_birds(c):
    dove(c, 264, 262, 1.06)
    dove(c, 636, 262, 1.06, flip=True)
    hoopoe(c, 196, 388, 1.22)
    bulbul(c, 712, 388, 1.3, flip=True)
    sparrow(c, 120, 846, 1.25)
    sparrow(c, 780, 712, 1.25, flip=True)
    kingfisher(c, 590, 1194, 1.3, flip=True)
    # the nest in the fork: three chicks calling, their mother bringing a berry
    nest(c, 450, 1226, 130, 42, seed=77)
    chick(c, 418, 1198, -122, 1.05)
    chick(c, 451, 1188, -92, 1.12)
    chick(c, 484, 1199, -60, 1.05)
    bulbul(c, 344, 1200, 1.35, flip=False, body='walnut', belly='rose', head='char', wing='dkwal', vent='saffron',
           berry=True)


def nol_cartoon(seed):
    c = NolCart()
    nol_borders(c)
    nol_sun(c)
    nol_nile(c, seed + 100)
    nol_village(c, seed + 200)
    nol_tree(c, seed + 300)
    nol_birds(c)
    return c


# ------------------------------------------------------------------ weaving
def nol_ecc(X, Y, ecc):
    """Eccentric wefts: a displacement (px) added to y before the passes are counted, so they arch over round things."""
    D = np.zeros(X.shape, F)
    for cx, cy, rx, amp, yt, yb in ecc:
        x0, x1 = int(max(0, (cx - rx) * S)), int(min(WW, (cx + rx) * S + 1))
        y0, y1 = int(max(0, yt * S)), int(min(HH, yb * S + 1))
        if x1 <= x0 or y1 <= y0:
            continue
        Xw, Yw = X[y0:y1, x0:x1], Y[y0:y1, x0:x1]
        u = np.clip(np.abs(Xw - cx) / rx, 0, 1)
        dome = 0.5 + 0.5 * np.cos(np.pi * u)
        wy = ap_ss(yt, yt + 0.62 * (cy - yt), Yw) * (1 - ap_ss(cy, yb, Yw))
        D[y0:y1, x0:x1] += (amp * dome * wy).astype(F)
    return D


def nol_abrash(seed):
    """Dye lots: for every wool and pass, a colour factor - broad bands of a slightly different shade (abrash) and a
    small difference for every pass."""
    r = rng(seed)
    tab = np.ones((NL, NPASS, 3), F)
    warm = np.array([1.0, 0.0, -1.0], F)
    for n, li in K.items():
        sl, sb = ABRASH[n]
        pos, vals = 0, []
        while pos < NPASS:
            ln = int(r.integers(14, 70))
            vals.append((pos, pos + ln, r.normal(0, sl), r.normal(0, sb)))
            pos += ln
        lum = np.zeros(NPASS, F)
        wm = np.zeros(NPASS, F)
        for a, b, dl, db in vals:
            lum[a:b] = dl
            wm[a:b] = db
        k = np.array([0.15, 0.7, 1.0, 0.7, 0.15], F)
        k /= k.sum()
        lum = np.convolve(lum, k, 'same') + r.normal(0, 0.010, NPASS).astype(F)
        wm = np.convolve(wm, k, 'same')
        tab[li] = (1 + lum[:, None]) * (1 + wm[:, None] * warm[None, :] * 0.6)
    return tab


def nol_weave(c, seed):
    """Weave the cartoon. Returns the cloth's colour (HH x WW x 3) under the window light, flat on the loom."""
    r = rng(seed)
    ys = ((np.arange(HH, dtype=F) + 0.5) / S)[:, None]
    xs = ((np.arange(WW, dtype=F) + 0.5) / S)[None, :]
    X = np.broadcast_to(xs, (HH, WW))
    Y = np.broadcast_to(ys, (HH, WW))
    # hand-strung warps: their spacing a little uneven, and none of them perfectly straight
    gaps = PW * (1 + 0.05 * r.standard_normal(NWARP + 40))
    gaps *= PW / gaps.mean()
    bounds = X0 - 20 * PW + np.concatenate([[0.0], np.cumsum(gaps)])
    bounds += X0 - bounds[20]
    wob = (lofbm(3, 2, seed + 1) - 0.5) * 2.6 + (lofbm(24, 2, seed + 2) - 0.5) * 0.7
    U = (np.interp((X + wob).ravel(), bounds, np.arange(len(bounds)) - 20.0).reshape(HH, WW)).astype(F)
    del wob
    # the passes: beaten in a little unevenly, arched by eccentric wefts
    beat = (lofbm(6, 3, seed + 3) - 0.5) * 3.0 + (lofbm(40, 2, seed + 4) - 0.5) * 0.9
    PHI = ((Y + nol_ecc(X, Y, c.ecc) + beat) / PF).astype(F)
    del beat
    i = np.floor(U).astype(np.int32)
    fx = U - i
    ic = np.clip(i, 0, NWARP - 1)
    jc = np.clip(np.floor(PHI).astype(np.int32), 0, NPASS - 1)
    # every cell (a pass over a warp) takes the wool the cartoon mostly has there
    lab = cv2.resize(c.lab, (WW, HH), interpolation=cv2.INTER_NEAREST) if CS != S else c.lab
    cell = (jc.astype(np.int64) * NWARP + ic) * NL + lab
    cnt = np.bincount(cell.ravel(), minlength=NPASS * NWARP * NL).reshape(NPASS, NWARP, NL)
    del cell, lab
    G = cnt.argmax(-1).astype(np.uint8)
    del cnt
    # the bumps: each warp shows every other pass, two passes tall, offset by one pass from its neighbours
    par = (i & 1).astype(F)
    v = (PHI + 0.5 - par) * 0.5
    kk = np.floor(v)
    fv = (v - kk).astype(F)
    jown = np.clip((2 * kk + par).astype(np.int32), 0, NPASS - 1)
    del v, kk
    # single bumps the cartoon insists on (eyes, pot holes)
    for (x, y, li) in c.dots:
        px, py = int(np.clip(x * S, 0, WW - 1)), int(np.clip(y * S, 0, HH - 1))
        G[jown[py, px], ic[py, px]] = li
    # slits: where two wools meet along a vertical join for a few passes, the wefts turn back on their own warps
    d = G[:, :-1] != G[:, 1:]
    same = (G[:-4] == G[2:-2]) & (G[1:-3] == G[2:-2]) & (G[3:-1] == G[2:-2]) & (G[4:] == G[2:-2])
    slit = np.zeros_like(d)
    slit[2:-2] = d[2:-2] & same[:, :-1] & same[:, 1:]
    # fibres straying over the edges: the wool of a bump is looked up a little off its place
    jit = 0.55 * S
    nx = blur(r.standard_normal((HH, WW)).astype(F), jit) * (0.55 / max(0.05, float(np.std(blur(r.standard_normal((64, 64)).astype(F), jit)))))
    ny = blur(r.standard_normal((HH, WW)).astype(F), jit) * (0.55 / max(0.05, float(np.std(blur(r.standard_normal((64, 64)).astype(F), jit)))))
    U2 = U + nx * (NZ['stray'] * 0.9 / PW)
    PHI2 = PHI + ny * (NZ['stray'] * 1.1 / PF)
    del nx, ny
    i2 = np.floor(U2).astype(np.int32)
    v2 = (PHI2 + 0.5 - (i2 & 1)) * 0.5
    j2 = np.clip((2 * np.floor(v2) + (i2 & 1)).astype(np.int32), 0, NPASS - 1)
    i2 = np.clip(i2, 0, NWARP - 1)
    del U2, PHI2, v2
    L = G[j2, i2]
    pal = np.array([C(NOL_COLS[n]) for n in NAMES], F)
    ab = nol_abrash(seed + 5)
    # lots run in sections: the weaver did not change them at the same pass right across the cloth
    sect = np.clip(j2 + np.round(3.0 * np.sin(X / 140.0 + 1.3) + 2.0 * np.sin(X / 53.0)).astype(np.int32), 0, NPASS - 1)
    col = pal[L] * ab[L, sect]
    del sect
    pj = (1 + NZ['bump'] * r.standard_normal((NPASS, NWARP))).astype(F)
    col *= pj[j2, i2][..., None]
    del j2, i2, L
    # the yarn: a rounded bead, slanted ply grooves, a fuzz of fibres
    bx = 2 * fx - 1
    by = 2 * fv - 1
    rib = np.clip(1 - bx * bx, 0, 1) ** 0.5
    bead = np.clip(1 - by * by, 0, 1) ** 0.6
    ply = 0.5 + 0.5 * np.cos(2 * np.pi * (fx * PW * 0.62 + fv * 2 * PF * 0.95) / 2.9)
    fz = blur(r.standard_normal((HH, WW)).astype(F), 0.45 * S)
    fz /= max(1e-6, float(fz.std()))
    hair = fbm(HH, WW, 160, 2, seed + 6) - 0.5
    # the relief is a little quieter in the calm field, where the words go
    fx0, fy0, fx1, fy1 = CLEAR
    rel = (RELIEF * (1 - FIELD_CALM * ap_ss(fx0, fx0 + 70, X) * (1 - ap_ss(fx1 - 70, fx1, X)) *
                     ap_ss(fy0, fy0 + 90, Y) * (1 - ap_ss(fy1 - 90, fy1, Y)))).astype(F)
    h = (1.55 * rib * (0.52 + 0.48 * bead) + 0.16 * ply * rib * bead + NZ['fuzz'] * fz + 0.18 * hair) * rel
    del ply
    gy, gx = np.gradient(h * S)
    del h
    nz = 1.0 / np.sqrt(1 + gx * gx + gy * gy)
    dif = np.clip((-gx * LIGHT[0] - gy * LIGHT[1] + LIGHT[2]) * nz, 0, 1)
    hv = ap_unit(LIGHT[0], LIGHT[1], LIGHT[2] + 1)
    sh = np.clip((-gx * hv[0] - gy * hv[1] + hv[2]) * nz, 0, 1) ** 14
    del gx, gy, nz
    shade = 0.46 + 0.54 * dif / LIGHT[2]
    ao = 1 - 0.27 * rel * (1 - rib ** 0.6 * (0.74 + 0.26 * bead))
    del rel
    k = (shade * ao).astype(F)
    del dif, shade, ao, bead
    # the relief shades the yarn but does not change how bright the cloth is overall (calm field or not)
    kb = int(12 * S) | 1
    k = k / np.maximum(cv2.blur(k, (kb, kb)), 1e-3) * KMEAN
    # wool deepens and richens in its own shade
    col = np.clip(col, 1e-4, 1) ** (1 + 0.35 * np.clip(1 - k, 0, 1))[..., None] * k[..., None]
    col += (sh * 0.07)[..., None] * (0.5 + 0.5 * col)
    col *= (EXPO * (1 + NZ['fuzz'] * 0.55 * fz))[..., None]
    del sh, fz, k
    # slits: a dark hairline between two warps where the wefts turned back
    jp = np.clip(np.floor(PHI).astype(np.int32), 0, NPASS - 1)
    sr = slit[jp, np.clip(i, 0, NWARP - 2)] & (i < NWARP - 1) & (i >= 0)
    sl_ = slit[jp, np.clip(i - 1, 0, NWARP - 2)] & (i >= 1) & (i < NWARP)
    dr = (1 - fx) * PW
    dl = fx * PW
    dark = np.where(sr, np.exp(-(dr / 0.75) ** 2), 0) + np.where(sl_, np.exp(-(dl / 0.75) ** 2), 0)
    col *= (1 - 0.80 * np.clip(dark, 0, 1))[..., None]
    del sr, sl_, dr, dl, dark, jp
    # stray hairs: light fibres lying over the surface, catching the window
    hairs = np.zeros((HH, WW), np.uint8)
    n = int(NZ['hairs'] * S * S)
    xs_ = r.uniform(0, WW, n)
    ys_ = r.uniform(0, HH, n)
    for k_ in range(n):
        a = r.uniform(0, np.pi)
        ln = r.uniform(3, 9) * S
        bend = r.normal(0, 0.25)
        p0 = (xs_[k_], ys_[k_])
        p1 = (p0[0] + np.cos(a) * ln * 0.5, p0[1] + np.sin(a) * ln * 0.5)
        p2 = (p0[0] + np.cos(a + bend) * ln, p0[1] + np.sin(a + bend) * ln)
        pts = np.round(np.array([p0, p1, p2]) * 16).astype(np.int32)
        cv2.polylines(hairs, [pts], False, int(r.integers(40, 120)), 1, cv2.LINE_AA, 4)
    ha = blur(hairs.astype(F) / 255, 0.35 * S)
    del hairs
    col = col * (1 - ha[..., None]) + np.clip(blur(col, 1.2 * S) * 1.10 + 0.03, 0, 1) * ha[..., None]
    del ha
    del U, PHI
    return col.astype(F)


# ------------------------------------------------------------------ hanging it
def nol_rod_and_hem(img, seed):
    """The turned rod across the top, the hem wrapped round it (a woven cylinder) and the rod's turned ends."""
    n = int((ROD_Y + HEM_R + 3) * S)
    sub = img[:n]
    Y = ((np.arange(n, dtype=F) + 0.5) / S)[:, None] * np.ones((1, WW), F)
    X = ((np.arange(WW, dtype=F) + 0.5) / S)[None, :] * np.ones((n, 1), F)
    yc, R = ROD_Y, HEM_R
    # the hem: woven passes running round the cylinder, foreshortened toward its top and bottom
    sn = np.clip((Y - yc) / R, -1, 1)
    th = np.arcsin(sn)
    on = (np.abs(Y - yc) < R) & (X > X0 - 1.5) & (X < X1 + 1.5)
    ph = (th * R + 200.0) / PF
    U = (X - X0) / PW + 0.04 * np.sin(X / 7.0)
    i = np.floor(U)
    fx = U - i
    par = np.mod(i, 2)
    v = (ph + 0.5 - par) * 0.5
    fv = v - np.floor(v)
    jj = np.floor(v) * 2 + par
    stripe = np.mod(np.floor(jj / 3), 6).astype(np.int32)
    cols = np.array([C(NOL_COLS[k]) for k in ('walnut', 'walnut', 'dkmad', 'madder', 'walnut', 'cream')], F)
    base = cols[stripe] * (1 + 0.035 * np.sin(jj * 1.7))[..., None]
    rib = np.clip(1 - (2 * fx - 1) ** 2, 0, 1) ** 0.5
    bead = np.clip(1 - (2 * fv - 1) ** 2, 0, 1) ** 0.6
    lam = np.clip(sn * LIGHT[1] + np.cos(th) * LIGHT[2], 0, 1)
    k = (0.30 + 0.85 * lam) * (0.72 + 0.28 * rib * (0.7 + 0.3 * bead)) * EXPO
    hem = base * k[..., None]
    a = (on.astype(F) * np.clip((R - np.abs(Y - yc)) * S, 0, 1))[..., None]
    sub = sub * (1 - a) + hem * a
    # the rod's ends beyond the cloth: turned wood, a collar and a ball
    out = (X < X0 - 1.5) | (X > X1 + 1.5)
    d = np.minimum(np.abs(X - (X0 - 1.5)), np.abs(X - (X1 + 1.5)))
    prof = ROD_R * (1 - 0.10 * np.exp(-((d - 4.0) / 1.4) ** 2)) + 2.6 * np.exp(-((d - 8.5) / 1.8) ** 2) + \
        3.5 * np.clip(1 - ((d - 15.0) / 4.0) ** 2, 0, 1) ** 0.5
    rr = np.abs(Y - yc) / np.maximum(prof, 1e-3)
    nyr = np.clip((Y - yc) / np.maximum(prof, 1e-3), -1, 1)
    nzr = np.sqrt(np.clip(1 - nyr * nyr, 0, 1))
    lamr = np.clip(nyr * LIGHT[1] + nzr * LIGHT[2], 0, 1)
    grain = cv2.resize(fbm(max(8, n // S), W, 30, 3, seed + 2), (WW, n), interpolation=cv2.INTER_LINEAR)
    grain = 0.90 + 0.18 * grain * (0.7 + 0.3 * np.sin(X * 1.3 + 4 * grain))
    wood = np.array(C('#8A5A31'), F) * (grain * (0.28 + 0.95 * lamr))[..., None]
    wood = wood + (np.clip(nyr * -0.55 + nzr * 0.84, 0, 1) ** 40 * 0.30)[..., None]
    ar = ((out & (rr < 1)).astype(F) * np.clip((1 - rr) * prof * S, 0, 1))[..., None]
    sub = sub * (1 - ar) + wood * ar
    img[:n] = sub
    return img


def nol_fringe(seed):
    """The warp ends: below the last pass they are gathered four by four into knots and hang as a fringe.
    Returns colour and alpha of the fringe (HH x WW)."""
    r = rng(seed)
    sm = np.zeros((HH, WW), np.uint8)          # strands
    km = np.zeros((HH, WW), np.uint8)          # knots
    ys = BOT + 1.0
    yk = BOT + 13.0
    n = NWARP // 4 + 1
    for g in range(n):
        ws = [w for w in range(g * 4, min(NWARP, g * 4 + 4))]
        if not ws:
            continue
        xc = np.mean([warp_x(w) + PW / 2 for w in ws]) + r.normal(0, 0.6)
        kx, ky = xc + r.normal(0, 0.8), yk + r.normal(0, 0.8)
        for j, w in enumerate(ws):
            x0 = warp_x(w) + PW / 2
            pts = np.array([(x0, ys - 2), ((x0 + kx) / 2, (ys + ky) / 2 - 1), (kx + (j - 1.5) * 1.6, ky)])
            cv2.polylines(sm, [np.round(pts * S * 16).astype(np.int32)], False, 255, max(1, int(round(2.3 * S))), cv2.LINE_AA, 4)
            end = BOT + r.uniform(44, 52)
            ex = kx + (j - 1.5) * r.uniform(2.6, 4.2) + r.normal(0, 1.2)
            p = crv([(kx + (j - 1.5) * 1.4, ky + 3), ((kx + ex) / 2 + r.normal(0, 1.0), (ky + end) / 2), (ex, end)], 8)
            cv2.polylines(sm, [np.round(p * S * 16).astype(np.int32)], False, 255, max(1, int(round(2.2 * S))), cv2.LINE_AA, 4)
        cv2.ellipse(km, (int(kx * S * 16), int((ky + 1) * S * 16)), (int(5.4 * S * 16), int(4.6 * S * 16)), r.uniform(-20, 20),
                    0, 360, 255, -1, cv2.LINE_AA, 4)
    a_s = sm.astype(F) / 255
    a_k = km.astype(F) / 255
    al = np.maximum(a_s, a_k)
    # shading: each strand a twisted cord, each knot a lumpy ball
    hgt = blur(a_s, 0.6 * S) * 1.2 + blur(a_k, 1.4 * S) * 2.8 + 0.25 * fbm(HH, WW, 220, 2, seed + 1) * al
    gy, gx = np.gradient(hgt * S)
    nz = 1 / np.sqrt(1 + gx * gx + gy * gy)
    dif = np.clip((-gx * LIGHT[0] - gy * LIGHT[1] + LIGHT[2]) * nz, 0, 1)
    tw = 0.88 + 0.12 * np.sin((np.arange(HH, dtype=F)[:, None] / S) * 2.2 + (np.arange(WW, dtype=F)[None, :] / S) * 1.1)
    col = np.array(C('#E8DFCB'), F) * ((0.42 + 0.72 * dif / LIGHT[2]) * tw)[..., None]
    return np.clip(col, 0, 1), np.clip(al, 0, 1)


def nol_hang(cloth, seed):
    """Hang the woven cloth on the wall: a slight ripple, wavy selvedges over a sliver of plaster, the rod and hem at
    the top, the knotted fringe at the bottom, shadows on the wall."""
    ys = ((np.arange(HH, dtype=F) + 0.5) / S)[:, None]
    xs = ((np.arange(WW, dtype=F) + 0.5) / S)[None, :]
    X = np.broadcast_to(xs, (HH, WW))
    Y = np.broadcast_to(ys, (HH, WW))
    # the hanging cloth: soft vertical undulations (height in px), a little more toward the sides and the bottom,
    # quieter where the words go; lit from the window, and the weave pulled along with them
    calm = 1 - 0.6 * ap_ss(380, 520, Y) * (1 - ap_ss(1060, 1220, Y)) * (1 - ap_ss(250, 120, np.abs(X - 450)))
    und = (np.sin(X / 118.0 + 1.7 * np.sin(Y / 410.0) + 0.6) * 0.62 + np.sin(X / 47.0 + Y / 260.0) * 0.16) * \
        (0.55 + 0.45 * ap_ss(900, 1550, Y)) * calm * 5.0 + (lofbm(3, 3, seed + 1) - 0.5) * 9.0
    gy, gx = np.gradient(und)
    lit = 1 + 0.9 * S * (-gx * LIGHT[0] - gy * LIGHT[1])
    dx = und * 0.30
    Xs = (np.broadcast_to(np.arange(WW, dtype=F)[None, :], (HH, WW)) - dx * S).astype(F)
    Ys = np.broadcast_to(np.arange(HH, dtype=F)[:, None], (HH, WW)).astype(F)
    cloth = cv2.remap(cloth, Xs, Ys, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    # and the window's light falls off gently toward the lower right
    fall = 1.035 - 0.07 * (0.45 * X / W + 0.55 * Y / H)
    cloth = cloth * (np.clip(lit, 0.88, 1.12) * fall)[..., None]
    del gx, gy, lit, Ys, und
    # the selvedges: wavy, each pass turning round the edge warp in a tiny loop
    le = X0 + 1.6 * np.sin(Y / 83.0 + 0.4) + 1.0 * np.sin(Y / 31.0 + 2.0) - 0.55 * np.abs(np.sin(np.pi * Y / (2 * PF))) + dx
    re = X1 + 1.6 * np.sin(Y / 91.0 + 2.1) + 1.0 * np.sin(Y / 29.0) + 0.55 * np.abs(np.sin(np.pi * Y / (2 * PF))) + dx
    ca = np.clip((X - le) * S, 0, 1) * np.clip((re - X) * S, 0, 1)
    ca *= np.clip((BOT + 0.8 * np.sin(X / 9.0) - Y) * S, 0, 1)
    ca *= np.clip((Y - 2.0) * S, 0, 1)
    # the edge warps are doubled and a little proud: a touch of light on the left edge, shade on the right
    ed = np.exp(-((X - le) / 2.2) ** 2) * 0.10 - np.exp(-((re - X) / 2.2) ** 2) * 0.14
    cloth = cloth * (1 + ed)[..., None]
    del ed, dx, Xs
    # the wall
    wall = cv2.resize(plaster('#E7D7BD', seed + 3, 0.06), (WW, HH), interpolation=cv2.INTER_LINEAR) if S != 1 else plaster('#E7D7BD', seed + 3, 0.06)
    wall = wall * (fall * (1.0 - 0.10 * np.clip((Y - 1450) / 150, 0, 1)))[..., None]
    del fall
    fr, fa = nol_fringe(seed + 4)
    # shadows on the wall: the cloth stands a little off it, the fringe lies on it
    sh = np.maximum(ca, 0)
    shc = blur(shift(sh, int(round(6 * S)), int(round(7 * S))), 6.0 * S) * 0.42
    shf = blur(shift(fa, int(round(2.0 * S)), int(round(2.5 * S))), 1.6 * S) * 0.45
    wall = wall * (1 - np.clip(shc + shf, 0, 0.7))[..., None]
    img = wall * (1 - fa[..., None]) + fr * fa[..., None]
    img = img * (1 - ca[..., None]) + cloth * ca[..., None]
    # the rod and the wrapped hem, and the soft shadow they throw on the cloth below
    n = int(130 * S)
    yb = ((np.arange(n, dtype=F) + 0.5) / S)[:, None]
    rodm = ((np.abs(yb - ROD_Y) < HEM_R).astype(F)) * np.ones((1, WW), F)
    sha = blur(shift(rodm, int(round(2 * S)), int(round(6 * S))), 4.5 * S) * 0.42 * (1 - rodm) * (yb > ROD_Y)
    img[:n] *= (1 - sha[..., None])
    img = nol_rod_and_hem(img, seed + 5)
    return img


def nol_flat(c):
    pal = np.array([C(NOL_COLS[n]) for n in NAMES], F)
    return cv2.resize(pal[c.lab], (W, H), interpolation=cv2.INTER_AREA)


def d_nol(seed=5311):
    c = nol_cartoon(seed)
    if os.environ.get('NOL_FLAT'):
        return nol_flat(c)
    cloth = nol_weave(c, seed + 1)
    img = nol_hang(cloth, seed + 2)
    del cloth
    out = cv2.resize(np.clip(img, 0, 1), (W, H), interpolation=cv2.INTER_AREA)
    # a photograph's softness on the wool (and a lighter file: the weave is costly to compress)
    out = blur(out, 0.5)
    return finish(out, 0.10, 0.006, seed + 9)
