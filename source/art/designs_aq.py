"""Invitation background, part AQ: «دفوف وجمر», frame drums warming over a brass brazier before a henna night (Gulf;
henna, engagement).

Before the zaffa starts, the women's band warms its big frame drums (the tar) over a charcoal brazier so the goatskin
tightens. A low brass brazier, a footed bowl softly hammered all over with engraved bands (a dog-tooth frieze with
dots, a rope line, a ring of notches on the foot), is heaped with glowing charcoal: blocky lumps under patches of grey
ash, their crevices and the cracks along their grain burning yellow-orange, a few fresh black pieces at the edge. Three
drums stand round it. Two lean in from the front with their open backs to the coals, so the fire shines through their
heads: the skin glows amber and gold, hotter on the side toward the fire, mottled, with faint fibres, the darker band
of the spine, veins and hair follicles; a dark ring runs round where the skin wraps over the hoop, the shadow of the
hoop's far edge lies inside it as a soft crescent, and the bowl's rim shades their lowest part. The third stands behind
the bowl facing it, lit warm from the front. The hoops are honey wood with painted bands and a row of brass tacks. A
length of deep green silk bound with gold talli is thrown over the back drum and hangs down its face in soft folds. On
the dark sadu rug in front lie strings of razqi, Arabian jasmine, and crimson rose petals. Sparks fly up from the
coals in short streaks and thin warm smoke curls up; above, the tent is a warm aubergine darkness fading to black (a
sadu wall at most guessed at the very edges), calm for the words. A lantern somewhere off the card, high on the left,
gives a little fill.

How it is drawn. Everything is a real 3-D scene (cm; x right, y up, z toward the camera) seen through one camera a
little above, looking down; each card pixel of the lower part sends DUFF_SS x DUFF_SS rays. The coal bed is a height
field of a power-diagram Voronoi (each lump a slab with bevelled edges and its own tilt) whose heat, ash and cracks
(isolines of noise stretched along each lump's grain) make its glow; its light is DUFF_NL small emitters over the heap
plus a few for the flame above it, coloured like the fire's light. Light from them is blocked by the bowl's lip (an
exact test where the line crosses the lip's cylinder) and by the drums (a head passes amber light, a hoop none). The
drums are hit analytically, a disc for the head and a cylinder for the hoop, tacks as little spheres; each head is a map
in its own coordinates holding the skin's thickness (clouds, a spine, an island or two, fibres from noise smeared along
a turning direction field, branching veins, follicles) and the light reaching its back through the open back (the hoop
wall in the way gives the crescent) and its front. A head shows the light let through it, tinted and dimmed by its
thickness: part spread evenly, most scattered on forward (a Henyey-Greenstein lobe about each emitter's direction,
evaluated toward the camera), so each head has a soft pale-gold hot spot on the side facing the brazier and falls off
to deep amber on the far side; a faint darker ring a little inside the rim where the hoop's inner edge stands behind
the skin; over that the little it reflects and a faint sheen of the lantern broken by the skin's relief. The brazier is a surface of revolution ray-marched together with the coals and
refined by bisection; its brass is a hammered metal (dents from a jittered grid of hammer blows, engraving from an
unrolled map) that mirrors a small world: the dark tent, the rug, each drum (found by intersecting the reflected ray
with its head and reading that head's own light) and the coals; the lantern adds a sheen and a glint. The lit heads
then act as soft lamps of their own, warming the rug in front of them (Lambertian discs). The rug (sadu bands of
madder, black and ivory) and the tent wall are lit on a coarse grid and brought up, with a ring of emitters under the
lip for the firelight that pools on the rug round the bowl, an occlusion term for what each drum hides of the rug
under and behind it (its head and back plane as rings of patches), and a contact shade traced along each hoop where
it rests on the rug. The silk is a strip of warp threads
each dropped from the hoop's rim like a little chain that rests on the drum where it meets it, folded across and
splatted with a depth test, its sheen anisotropic along the threads. The jasmine and the petals reuse the oud's jasmine
(designs_an.od_flower, od_bud) and the jalwa's petals (designs_u.rose_petal), each drawn in its own small window,
hidden where the still life stands in front, and lit by the light falling where it lies. Depth of field blends a few
blurred copies by each pixel's circle of confusion. Sparks are point lights splatted along short curved paths, the smoke
a few swaying streamlines. All in linear light, rolled off softly on the brightest channel so colours keep their hue,
with only the hottest light bleaching toward yellow-white. DUFF_SS=1 DUFF_NL=16 gives a quick look, DUFF_T=1 times the
parts.
"""
import os
import numpy as np
import cv2
from kit import *  # noqa: F401,F403
from kit import H, W, C, F, fbm, blur, grid, rng, finish
from designs_g import sstep

DQ_SS = int(os.environ.get('DUFF_SS', '2'))           # samples per card px (each way) over the still life
DQ_NL = int(os.environ.get('DUFF_NL', '48'))          # emitters over the coal bed
DQ_DBG = os.environ.get('DUFF_T', '') == '1'          # print how long each part takes


def tick(msg, t0=[None]):
    import time
    if DQ_DBG:
        now = time.time()
        print(f'  {msg}: {now - (t0[0] or now):.1f}s', flush=True)
        t0[0] = now


def LIN(h):
    """sRGB hex -> linear rgb."""
    return (np.array(C(h), F) ** 2.2).astype(F)


def nrm(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


# ------------------------------------------------------------------ the camera (cm; x right, y up, z toward the camera)
DQ_E = np.radians(37.0)                               # looking down this much
DQ_TGT = np.array([0.0, 15.0, 0.0], F)
DQ_DIST = 290.0
DQ_F = 1760.0                                         # focal length in card px
DQ_PP = (448.0, 1262.0)                               # where the target lands on the card
DQ_FW = np.array([0.0, -np.sin(DQ_E), -np.cos(DQ_E)], F)
DQ_RT = np.array([1.0, 0.0, 0.0], F)
DQ_UP = np.array([0.0, np.cos(DQ_E), -np.sin(DQ_E)], F)
DQ_CAM = (DQ_TGT - DQ_DIST * DQ_FW).astype(F)
DQ_WALL = -150.0                                      # the tent wall
DQ_FIRE = np.array([1.0, 0.50, 0.17], F)              # colour of the coals' light
DQ_LAMP = np.array([-185.0, 150.0, 150.0], F)         # a lantern off the card, high on the left, in front
DQ_LAIM = np.array([6.0, 8.0, 4.0], F)
DQ_LCOL = np.array([1.0, 0.80, 0.56], F)
DQ_LPOW = 12000.0
DQ_FWD, DQ_KF = 0.70, 3.0                             # share of the light a head scatters on forward, and its scale
DQ_HG = 0.74                                          # how forward that scattering is
DQ_POOL = 150.0                                       # firelight spilling round the bowl onto the rug
DQ_Y0 = 800                                           # card rows from here down hold the still life


def dq_proj(P):
    d = np.asarray(P, F) - DQ_CAM
    zc = d @ DQ_FW
    return DQ_PP[0] + DQ_F * (d @ DQ_RT) / zc, DQ_PP[1] - DQ_F * (d @ DQ_UP) / zc, zc


def dq_rays(X, Y):
    """Unit view rays through card positions (any shape) -> (n, 3)."""
    a = ((np.ravel(X) - DQ_PP[0]) / DQ_F).astype(F)
    b = (-(np.ravel(Y) - DQ_PP[1]) / DQ_F).astype(F)
    D = DQ_FW[None] + a[:, None] * DQ_RT[None] + b[:, None] * DQ_UP[None]
    return nrm(D).astype(F)


# ------------------------------------------------------------------ the brazier
DQ_RIM = 18.5                                         # top of the lip
DQ_LIPR = 21.2                                        # outer edge of the lip
DQ_FLOOR = 7.6                                        # floor of the bowl inside
DQ_PROF = [(0.0, 12.2), (0.4, 12.45), (0.9, 12.35), (1.4, 11.7), (2.3, 10.1), (3.3, 8.5), (4.2, 7.55), (4.8, 7.35),
           (5.25, 7.95), (5.7, 8.1), (6.15, 7.85), (6.7, 9.1), (8.0, 12.2), (10.0, 15.0), (12.5, 17.35), (14.8, 18.85),
           (16.3, 19.5), (17.2, 19.85), (17.75, 20.45), (18.15, 21.0), (18.5, 21.2)]
DQ_TY = np.arange(0.0, DQ_RIM + 1e-4, 0.02, dtype=F)


def dq_profile():
    ys = np.array([p[0] for p in DQ_PROF], F)
    rs = np.array([p[1] for p in DQ_PROF], F)
    r = np.interp(DQ_TY, ys, rs).astype(F)
    k = cv2.getGaussianKernel(31, 4.0).ravel().astype(F)
    r = np.convolve(np.pad(r, 15, mode='edge'), k, 'valid').astype(F)
    ri = np.where(DQ_TY > DQ_FLOOR, np.minimum(r - 0.5, 19.35), 0.0).astype(F)
    return r, ri


DQ_RO, DQ_RI = dq_profile()
DQ_DRO = np.gradient(DQ_RO, 0.02).astype(F)
DQ_DRI = np.gradient(DQ_RI, 0.02).astype(F)


def r_out(y):
    return np.interp(y, DQ_TY, DQ_RO, left=0, right=0).astype(F)


def r_in(y):
    return np.interp(y, DQ_TY, DQ_RI, left=0, right=19.35).astype(F)


# ------------------------------------------------------------------ the coals: a height field over the bowl
DQ_CR = 19.4                                          # half-size of the coal map (cm)
DQ_CRES = 12.0                                        # coal map px per cm


def dq_cgrid():
    n = int(2 * DQ_CR * DQ_CRES)
    c = -DQ_CR + (np.arange(n, dtype=F) + 0.5) / DQ_CRES
    return np.meshgrid(c, c)                          # x along columns, z along rows


def dq_csample(m, x, z, border=0.0):
    shp = np.shape(x)
    mx = ((np.ravel(x) + DQ_CR) * DQ_CRES - 0.5).astype(F)
    mz = ((np.ravel(z) + DQ_CR) * DQ_CRES - 0.5).astype(F)
    n = mx.size
    cols = 4096
    rows = max(1, -(-n // cols))
    pad = rows * cols - n
    mx = np.concatenate([mx, np.zeros(pad, F)]).reshape(rows, cols)
    mz = np.concatenate([mz, np.zeros(pad, F)]).reshape(rows, cols)
    out = cv2.remap(m, mx, mz, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=border)
    out = out.reshape((rows * cols,) + m.shape[2:])[:n]
    return out.reshape(shp + m.shape[2:])


def remap1(m, cx, cy, border=cv2.BORDER_REPLICATE):
    """Look up a 2-D map at flat positions (column cx, row cy), in rows of 4096 so remap's size limit holds."""
    n = cx.size
    cols = 4096
    rows = max(1, -(-n // cols))
    pad = rows * cols - n
    mx = np.concatenate([np.ravel(cx).astype(F), np.zeros(pad, F)]).reshape(rows, cols)
    my = np.concatenate([np.ravel(cy).astype(F), np.zeros(pad, F)]).reshape(rows, cols)
    out = cv2.remap(m, mx, my, cv2.INTER_LINEAR, borderMode=border)
    return out.reshape((rows * cols,) + m.shape[2:])[:n]


def heat_col(T):
    """Glow of charcoal by heat (0..1.4): dark red, red-orange, orange, yellow; linear radiance."""
    T = np.asarray(T, F)
    stops = [(0.0, (0.0, 0.0, 0.0)), (0.18, (0.06, 0.004, 0.0)), (0.38, (0.42, 0.035, 0.004)), (0.58, (1.35, 0.20, 0.018)),
             (0.78, (2.8, 0.75, 0.10)), (1.0, (4.6, 1.85, 0.42)), (1.2, (7.0, 3.6, 1.2)), (1.45, (9.0, 6.0, 2.8))]
    pos = np.array([p for p, _ in stops], F)
    cols = np.array([c for _, c in stops], F)
    return np.stack([np.interp(T, pos, cols[:, i]) for i in range(3)], -1).astype(F)


def dq_coals(seed):
    """The heap: height (cm), emitted light, ash cover and albedo, as maps over the bowl."""
    r = rng(seed)
    X, Z = dq_cgrid()
    n = X.shape[0]
    rho = np.hypot(X, Z)
    # lumps: a power diagram of jittered seeds, bigger lumps toward the middle
    sp = 3.05
    gx = np.arange(-DQ_CR - sp, DQ_CR + sp, sp)
    S = np.array([(x + r.uniform(-0.45, 0.45) * sp, z + r.uniform(-0.45, 0.45) * sp) for x in gx for z in gx], F)
    S = S[np.hypot(S[:, 0], S[:, 1]) < 21.5]
    m = len(S)
    wgt = r.uniform(0.0, 1.1, m).astype(F)
    F1 = np.full(X.shape, 1e9, F)
    F2 = np.full(X.shape, 1e9, F)
    I1 = np.zeros(X.shape, np.int32)
    for i in range(m):
        d = np.hypot(X - S[i, 0], Z - S[i, 1]) - wgt[i]
        closer = d < F1
        F2 = np.where(closer, F1, np.minimum(F2, d))
        I1 = np.where(closer, i, I1)
        F1 = np.where(closer, d, F1)
    edge = F2 - F1                                     # distance to the nearest crevice (x2)
    srho = np.hypot(S[:, 0], S[:, 1])
    off = r.normal(0, 0.45, m).astype(F)
    tilt = r.normal(0, 0.24, (m, 2)).astype(F)
    gang = r.uniform(0, np.pi, m).astype(F)
    base = 16.6 + 5.9 * np.clip(1 - (rho / 19.0) ** 2, 0, 1) ** 0.85
    lump = off[I1] + tilt[I1, 0] * (X - S[I1, 0]) + tilt[I1, 1] * (Z - S[I1, 1])
    bev = sstep(0.0, 0.42, edge) ** 0.8
    rough = 0.22 * (fbm(n, n, 30, 3, seed + 1) - 0.5)
    hgt = base + lump + 1.10 * bev - 1.0 + rough
    hgt = np.where(rho < 19.6, hgt, 0.0).astype(F)
    # heat: hottest low in the middle, cooler toward the rim; a few fresh black pieces at the edge
    heat = np.clip(1.02 - 0.62 * (srho / 18.5) ** 2 + r.normal(0, 0.13, m), 0.05, 1.1).astype(F)
    fresh = (srho > 11.5) & (r.random(m) < 0.30)
    heat[fresh] = 0.0
    hi = heat[I1]
    crev = np.exp(-edge / 0.22)
    # cracks along the grain of each lump, and a few across it
    ga = gang[I1]
    qa = (X - S[I1, 0]) * np.cos(ga) + (Z - S[I1, 1]) * np.sin(ga)
    qb = -(X - S[I1, 0]) * np.sin(ga) + (Z - S[I1, 1]) * np.cos(ga)
    nz1 = fbm(n, n, 7, 3, seed + 2)
    nz2 = fbm(n, n, 16, 2, seed + 3)
    tex = rng(seed + 4).random((64, 512)).astype(F)
    tex = cv2.GaussianBlur(tex, (0, 0), 2.2, 0.9)
    tex = (tex - tex.min()) / (tex.max() - tex.min())
    cu = np.mod(qa * 2.2 + I1 * 13.7, 512.0) - 0.5
    cv_ = np.mod(qb * 9.0 + I1 * 5.3, 64.0) - 0.5
    gr = cv2.remap(tex, cu.astype(F), cv_.astype(F), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
    c1 = np.exp(-((gr - 0.5) / 0.026) ** 2) * (nz1 > 0.45)
    c2 = np.exp(-((nz2 - 0.5) / 0.013) ** 2) * 0.7
    crack = np.clip(c1 + c2, 0, 1) * sstep(0.10, 0.40, edge)
    # ash: grey skins on the tops of the lumps, thicker on the cooler ones
    af = fbm(n, n, 14, 3, seed + 5)
    ash = sstep(0.34, 0.52, af + 0.30 * bev - 0.26 * hi + 0.14) * (hi > 0.02)
    T = hi * (0.36 + 0.70 * crev + 0.80 * crack) * (1 - 0.80 * ash * (1 - crack)) + 0.22 * crev * hi
    T = T * (0.84 + 0.30 * fbm(n, n, 5, 2, seed + 6))
    emit = heat_col(T) * 0.20
    ashc = np.array([0.42, 0.40, 0.38], F)
    alb = np.where((hi < 0.02)[..., None], np.array([0.035, 0.033, 0.032], F), ashc * (0.6 + 0.4 * ash)[..., None] * ash[..., None]
                   + np.array([0.05, 0.045, 0.04], F) * (1 - ash)[..., None])
    return dict(h=hgt, emit=emit.astype(F), alb=alb.astype(F), ash=ash.astype(F), heat=hi.astype(F), seeds=S, sheat=heat)


def dq_lights(co, n, seed):
    """Emitters standing in for the coal bed: points over the heap, each with its share of the glow, and a soft
    glow of flame and hot air just above it."""
    r = rng(seed)
    k = np.arange(n) + 0.5
    rad = 17.0 * np.sqrt(k / n)
    th = k * 2.39996323 + r.uniform(0, 6.28)
    x, z = rad * np.cos(th), rad * np.sin(th)
    h = dq_csample(co['h'], x, z)
    e = blur(co['heat'] * (1 - 0.5 * co['ash']), 2.0 * DQ_CRES)
    em = dq_csample(e, x, z)[:, None] * DQ_FIRE[None] * 4.2
    area = np.pi * 17.0 ** 2 / n
    Q = np.stack([x, h + 0.4, z], -1).astype(F)
    Wq = (em * area).astype(F)
    # the flame glow: a few points a little above the middle, giving light in every direction
    fl = np.array([[0.0, 26.5, 0.0], [-4.0, 25.0, 3.0], [4.0, 25.5, -2.0]], F)
    fw = np.array([DQ_FIRE] * 3, F) * 60.0
    return np.concatenate([Q, fl]), np.concatenate([Wq, fw]), np.concatenate([np.ones(len(Q), F), np.zeros(3, F)])


# ------------------------------------------------------------------ the drums
class Drum:
    """A frame drum standing on its back rim and leaning back. foot = where the back rim touches the rug (x, z);
    yaw turns the head toward +x, tilt leans it back."""

    def __init__(self, foot, yaw, tilt, R, dh, seed, band, tau=0.42, alb=0.62, skin_col='#DCC49A', lampk=1.0):
        yaw, tilt = np.radians(yaw), np.radians(tilt)
        self.n = np.array([np.sin(yaw) * np.cos(tilt), np.sin(tilt), np.cos(yaw) * np.cos(tilt)], F)
        u = np.cross(np.array([0, 1, 0], F), self.n)
        self.u = (u / np.linalg.norm(u)).astype(F)
        self.v = np.cross(self.n, self.u).astype(F)
        self.R, self.dh, self.Ri = R, dh, R - 1.15
        c = np.array([foot[0], 0.0, foot[1]], F) + R * self.v + dh * self.n
        self.c = c.astype(F)
        self.seed, self.band, self.tau, self.alb, self.skin_col, self.lampk = seed, band, tau, alb, skin_col, lampk
        self.res = 8.0                                 # head map px per cm
        self.nm = int(2 * (R + 0.4) * self.res)

    # --- the head's own coordinates
    def grid(self):
        c = -(self.R + 0.4) + (np.arange(self.nm, dtype=F) + 0.5) / self.res
        return np.meshgrid(c, c)                      # a along columns, b along rows

    def sample(self, m, a, b, border=0.0):
        mx = ((np.ravel(a) + self.R + 0.4) * self.res - 0.5).astype(F)
        my = ((np.ravel(b) + self.R + 0.4) * self.res - 0.5).astype(F)
        n = mx.size
        cols = 4096
        rows = max(1, -(-n // cols))
        pad = rows * cols - n
        mx = np.concatenate([mx, np.zeros(pad, F)]).reshape(rows, cols)
        my = np.concatenate([my, np.zeros(pad, F)]).reshape(rows, cols)
        out = cv2.remap(m, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=border)
        return out.reshape((rows * cols,) + m.shape[2:])[:n]

    def world(self, a, b, s=0.0):
        return (self.c[None] + np.asarray(a, F).reshape(-1, 1) * self.u + np.asarray(b, F).reshape(-1, 1) * self.v
                + np.asarray(s, F).reshape(-1, 1) * self.n).astype(F)

    def skin(self):
        """Thickness of the goatskin (about 1): soft clouds of thicker and thinner skin, a thicker band down the
        spine, a few darker islands, faint fibres running in drifting directions, veins and hair follicles."""
        r = rng(self.seed)
        A, B = self.grid()
        n = self.nm
        sd = self.seed
        t = 1.0 + 0.26 * (fbm(n, n, 2.5, 4, sd + 1) - 0.5) + 0.16 * (fbm(n, n, 8, 3, sd + 2) - 0.5) + 0.06 * (fbm(n, n, 40, 2, sd + 3) - 0.5)
        ang = r.uniform(0, np.pi)
        off = r.uniform(-0.3, 0.3) * self.R
        dsp = -A * np.sin(ang) + B * np.cos(ang) - off - 2.0 * (fbm(n, n, 3, 2, sd + 4) - 0.5) * self.R * 0.3
        t = t + 0.30 * np.exp(-(dsp / (0.15 * self.R)) ** 2) * (0.6 + 0.8 * fbm(n, n, 7, 2, sd + 5))
        isl = fbm(n, n, 5, 3, sd + 6)
        t = t + 0.10 * sstep(0.62, 0.74, isl)
        # fibres: white noise smeared along a slowly turning direction (4 orientations blended), kept faint
        wn = rng(sd + 7).random((n, n)).astype(F)
        wn = blur(wn, 0.6)
        theta = (fbm(n, n, 2.5, 2, sd + 8) * 2.4 * np.pi).astype(F)
        L = int(1.6 * self.res) | 1
        fib = np.zeros((n, n), F)
        wsum = np.zeros((n, n), F)
        for k in range(4):
            a0 = k * np.pi / 4
            ker = np.zeros((L, L), F)
            cc = L // 2
            cv2.line(ker, (int(cc - cc * np.cos(a0)), int(cc - cc * np.sin(a0))), (int(cc + cc * np.cos(a0)), int(cc + cc * np.sin(a0))), 1.0, 1)
            ker /= ker.sum()
            wk = np.cos(theta - a0) ** 8
            fib += cv2.filter2D(wn, -1, ker) * wk
            wsum += wk
        fib = fib / wsum
        fib = (fib - fib.mean()) / (fib.std() + 1e-6)
        t = t + 0.016 * np.clip(fib, -2.5, 3.0)
        # veins: a few branching lines, darker where they run together
        vm = np.zeros((n, n), F)
        for _ in range(int(r.integers(4, 7))):
            p = np.array([r.uniform(-0.75, 0.75) * self.R, r.uniform(-0.75, 0.75) * self.R])
            dirn = r.uniform(0, 2 * np.pi)
            wv = r.uniform(0.10, 0.16)
            stack = [(p, dirn, wv, int(r.integers(22, 40)))]
            while stack:
                p, dirn, wv, nst = stack.pop()
                for step in range(nst):
                    q = p + 0.6 * np.array([np.cos(dirn), np.sin(dirn)])
                    cv2.line(vm, tuple(int(v) for v in ((p + self.R + 0.4) * self.res)), tuple(int(v) for v in ((q + self.R + 0.4) * self.res)),
                             1.0, max(1, int(round(wv * self.res))))
                    p = q
                    dirn += r.normal(0, 0.22)
                    wv *= 0.98
                    if r.random() < 0.06 and len(stack) < 6:
                        stack.append((p.copy(), dirn + r.choice([-1, 1]) * r.uniform(0.5, 1.1), wv * 0.7, int(nst * 0.5)))
        t = t + 0.24 * blur(vm, 0.9)
        # follicles: tiny specks
        sp = (rng(sd + 9).random((n, n)) > 0.9975).astype(F)
        t = t + 0.9 * blur(sp, 0.8)
        rho = np.hypot(A, B)
        return t.astype(F), rho

    def maps(self, Q, Wq, iso, others, ambient):
        """Head maps: thickness, light through the open back onto the skin, light on its front."""
        t, rho = self.skin()
        A, B = self.grid()
        cs = 2                                         # light worked out every cs map px, then smoothed up
        a2, b2 = A[::cs, ::cs], B[::cs, ::cs]
        P = self.world(a2, b2, 0.0)
        Eb = dq_irr(P, -np.broadcast_to(self.n, P.shape), Q, Wq, iso, others, hoop=(self, 'back'))
        vw = nrm(DQ_CAM[None] - P).astype(F)
        Efw = dq_irr(P, -np.broadcast_to(self.n, P.shape), Q, Wq, iso, others, hoop=(self, 'back'), view=vw, g_hg=DQ_HG)
        Ef = dq_irr(P, np.broadcast_to(self.n, P.shape), Q, Wq, iso, others, hoop=(self, 'front'))
        El = dq_lamp(P + self.n * 0.2, np.broadcast_to(self.n, P.shape).astype(F), others)
        Ef = Ef + El * self.lampk
        up = lambda e: cv2.resize(e.reshape(a2.shape + (3,)), (self.nm, self.nm), interpolation=cv2.INTER_LINEAR)
        self.Eb = blur(up(Eb), 0.6 * self.res)
        self.Efw = blur(up(Efw), 0.6 * self.res)
        gy, gx = np.gradient(blur(t, 0.8))
        self.tg = np.dstack([gx, gy]).astype(F) * self.res
        self.Ef = blur(up(Ef), 0.6 * self.res) + ambient
        self.El = blur(up(El), 0.6 * self.res)
        self.t, self.rho = t, rho
        # the inside of the skin as the brazier sees it: lit straight from the coals
        self.inner = (self.Eb * 0.55 / np.pi).astype(F)
        self.front = (self.Ef * self.alb * 0.8 / np.pi).astype(F)

    # --- ray hits
    def hit(self, O, D):
        """Nearest hit along rays (n,3) from O: distance (inf if none), kind (1 head, 2 hoop), local a, b, s."""
        w = O - self.c
        Dn = D @ self.n
        wn = float(w @ self.n)
        with np.errstate(divide='ignore', invalid='ignore'):
            tf = -wn / Dn
        Pf = w[None] + tf[:, None] * D
        af, bf = Pf @ self.u, Pf @ self.v
        ok_f = (Dn < 0) & (tf > 0) & (af * af + bf * bf <= self.R ** 2)
        Dp = D - Dn[:, None] * self.n[None]
        wp = w - wn * self.n
        Aq = (Dp * Dp).sum(1)
        Bq = 2 * (Dp @ wp)
        Cq = float(wp @ wp) - self.R ** 2
        disc = Bq * Bq - 4 * Aq * Cq
        sq = np.sqrt(np.clip(disc, 0, None))
        t1 = (-Bq - sq) / (2 * np.maximum(Aq, 1e-9))
        s1 = wn + t1 * Dn
        ok_c = (disc > 0) & (t1 > 0) & (s1 <= 0) & (s1 >= -self.dh)
        t = np.where(ok_f, tf, np.inf)
        take = ok_c & (t1 < t)
        t = np.where(take, t1, t)
        kind = np.where(take, 2, np.where(ok_f, 1, 0)).astype(np.int8)
        P = w[None] + t[:, None] * D
        P = np.where(np.isfinite(t)[:, None], P, 0)
        return t, kind, P @ self.u, P @ self.v, P @ self.n

    def tacks(self):
        k = int(round(2 * np.pi * self.R / 3.1))
        ph = (np.arange(k) + 0.5) * 2 * np.pi / k
        cen = self.c[None] + self.R * (np.cos(ph)[:, None] * self.u + np.sin(ph)[:, None] * self.v) - 0.95 * self.n
        return cen.astype(F), ph


def dq_rimvis(P, Q):
    """Light from Q (inside the bowl) reaching P: blocked where the line passes under the lip of the bowl."""
    px, pz = P[:, 0:1], P[:, 2:3]
    dx, dz = Q[None, :, 0] - px, Q[None, :, 2] - pz
    a = dx * dx + dz * dz
    b = 2 * (px * dx + pz * dz)
    c = px * px + pz * pz - DQ_LIPR ** 2
    disc = np.clip(b * b - 4 * a * c, 0, None)
    t = (-b - np.sqrt(disc)) / (2 * np.maximum(a, 1e-6))
    y = P[:, 1:2] + np.clip(t, 0, 1) * (Q[None, :, 1] - P[:, 1:2])
    outside = (c > 0)
    return np.where(outside, sstep(DQ_RIM - 0.5, DQ_RIM + 0.6, y), 1.0).astype(F)


def dq_drumocc(P, Q, d):
    """How much light from Q reaches P past drum d: the head lets some amber light through, the hoop none."""
    cP = (P - d.c) @ d.n                                 # (m,)
    cQ = (Q - d.c) @ d.n                                 # (k,)
    sP, sQ = cP[:, None], cQ[None, :]
    out = np.ones((len(P), len(Q)), F)
    tr = np.ones((len(P), len(Q), 3), F)

    def rad_at(sv):
        with np.errstate(divide='ignore', invalid='ignore'):
            t = (sP - sv) / (sP - sQ)
        ok = (t > 0) & (t < 1)
        t = np.clip(np.nan_to_num(t), 0, 1)
        X = P[:, None, :] + t[..., None] * (Q[None, :, :] - P[:, None, :]) - d.c
        a, b = X @ d.u, X @ d.v
        return ok, np.sqrt(a * a + b * b)
    okf, rf = rad_at(0.0)
    okb, rb = rad_at(-d.dh)
    skin = okf & (rf < d.Ri)
    hoop = (okf & (rf >= d.Ri - 0.2) & (rf < d.R + 0.3)) | (okb & (rb >= d.Ri - 0.4) & (rb < d.R + 0.4))
    hoop = hoop | (okf & okb & (rf < d.Ri) & (rb > d.R))
    out = np.where(hoop, 0.0, out)
    tr = np.where((skin & ~hoop)[..., None], np.array([0.30, 0.17, 0.065], F), tr)
    return out[..., None] * tr


def dq_irr(P, N, Q, Wq, iso, drums, hoop=None, rim=True, chunk=20000, view=None, g_hg=0.65):
    """Light from the coal bed arriving at points P (m,3) with normals N (m,3) (None: facing every emitter). With
    view (m,3), each emitter's light is weighted by how much of it a thin skin scatters on toward the viewer (a
    Henyey-Greenstein lobe about the light's own direction), giving radiance instead of irradiance."""
    m = len(P)
    E = np.zeros((m, 3), F)
    for s0 in range(0, m, chunk):
        p = P[s0:s0 + chunk]
        d = Q[None, :, :] - p[:, None, :]
        dist2 = (d * d).sum(-1) + 4.0
        dirn = d / np.sqrt(dist2)[..., None]
        if N is not None:
            cosp = np.clip((N[s0:s0 + chunk][:, None, :] * dirn).sum(-1), 0, 1)
        else:
            cosp = np.ones(dist2.shape, F)
        # a lumpy bed of coals glows a little sideways as well as up; the flame glow is the same every way
        up = np.clip(-dirn[..., 1], -1, 1)
        ce = np.where(iso[None, :] > 0.5, 0.30 + 0.70 * np.clip(up, 0, 1), 1.0)
        vis = dq_rimvis(p, Q) if rim else np.ones(dist2.shape, F)
        g = (cosp * ce * vis / dist2)[..., None]
        if hoop is not None:
            dr, side = hoop
            sQ = (Q - dr.c) @ dr.n
            if side == 'back':
                # through the open back only: where the line crosses the back plane it must be inside the hoop
                sp = (p - dr.c) @ dr.n
                with np.errstate(divide='ignore', invalid='ignore'):
                    t = (sp[:, None] + dr.dh) / (sp[:, None] - sQ[None, :])
                X = p[:, None, :] + np.clip(t, 0, 1)[..., None] * d - dr.c
                rb = np.sqrt((X @ dr.u) ** 2 + (X @ dr.v) ** 2)
                g = g * (sstep(dr.Ri + 0.25, dr.Ri - 0.35, rb) * (sQ[None, :] < -dr.dh))[..., None]
            else:
                g = g * (sQ[None, :] > 0)[..., None]
        for dr in drums:
            g = g * dq_drumocc(p, Q, dr)
        if view is not None:
            mu = np.clip((-dirn * view[s0:s0 + chunk][:, None, :]).sum(-1), -1, 1)
            hg = (1 - g_hg ** 2) / (4 * np.pi * (1 + g_hg ** 2 - 2 * g_hg * mu) ** 1.5)
            g = g * hg[..., None]
        E[s0:s0 + chunk] = (g * Wq[None, :, :]).sum(1)
    return E


def dq_lamp(P, N, drums, braz=True, soft=4.0):
    """Light from the lantern: a soft spot aimed at the still life, with the drums' and the bowl's shadows."""
    d = DQ_LAMP[None] - P
    dist2 = (d * d).sum(1)
    w = d / np.sqrt(dist2)[:, None]
    cosn = np.clip((N * w).sum(1), 0, 1) if N is not None else np.ones(len(P), F)
    axis = nrm(DQ_LAIM - DQ_LAMP)
    ang = np.degrees(np.arccos(np.clip(-w @ axis, -1, 1)))
    cone = np.exp(-(ang / 17.0) ** 2) * 0.88 + 0.12
    Ls = DQ_LAMP[None] + np.array([[0, 0, 0], [soft, 0, 0], [-soft, 0, 0], [0, soft, 0], [0, -soft, 0]], F)
    vis = np.ones((len(P), 3), F)
    for dr in drums:
        vis = vis * dq_drumocc(P, Ls, dr).mean(1)
    if braz:
        # the bowl as a squat cylinder in the way
        px, pz = P[:, 0:1], P[:, 2:3]
        dx, dz = Ls[None, :, 0] - px, Ls[None, :, 2] - pz
        a = dx * dx + dz * dz
        b = 2 * (px * dx + pz * dz)
        c = px * px + pz * pz - 20.5 ** 2
        disc = b * b - 4 * a * c
        sq = np.sqrt(np.clip(disc, 0, None))
        t0 = (-b - sq) / (2 * np.maximum(a, 1e-6))
        t1 = (-b + sq) / (2 * np.maximum(a, 1e-6))
        y0 = P[:, 1:2] + np.clip(t0, 0, 1) * (Ls[None, :, 1] - P[:, 1:2])
        hitb = (disc > 0) & (t1 > 0) & (t0 < 1) & (c > 0) & (y0 < DQ_RIM + 0.5)
        vis = vis * (1 - hitb.mean(1))[:, None]
    return (DQ_LPOW * cone * cosn / dist2)[:, None] * vis * DQ_LCOL[None]


DQ_GLOWS = []                                         # (place, facing, rgb intensity): the drums as soft lamps


def dq_glow(P, N):
    """Light from the glowing drum heads and their lit insides, each a soft lamp facing its own way."""
    E = np.zeros((len(P), 3), F)
    for (gp, gn, gi) in DQ_GLOWS:
        d = gp[None] - P
        dist2 = (d * d).sum(1) + 60.0
        w = d / np.sqrt(dist2)[:, None]
        ce = np.clip(-(w @ gn), 0, 1)
        cp = np.clip((N * w).sum(1), 0, 1) if N is not None else np.ones(len(P), F)
        E += gi[None] * (ce * cp / dist2)[:, None]
    return E


# ------------------------------------------------------------------ the rug and the tent wall
def dq_sadu(u, v):
    """Sadu weaving, as bands along u (cm), v across them: madder red, black and ivory, with orange and green
    threads. Returns linear albedo."""
    RED, BLK, IVO, ORA, GRN = LIN('#7A1A1C'), LIN('#16100E'), LIN('#D8C7A4'), LIN('#B86A22'), LIN('#24583A')
    per = 46.0
    q = np.mod(v, per)
    out = np.zeros(u.shape + (3,), F) + RED
    # thin stripes
    for lo, hi, col in ((0.0, 1.2, BLK), (1.2, 1.8, IVO), (1.8, 2.6, BLK), (13.6, 14.4, BLK), (14.4, 15.0, ORA), (15.0, 15.8, BLK),
                        (30.2, 31.0, BLK), (31.0, 31.6, IVO), (31.6, 32.4, BLK), (44.4, 46.0, BLK)):
        out = np.where(((q >= lo) & (q < hi))[..., None], col, out)
    # horse teeth (dhirs al-khail): little triangles in a row
    for lo, hi, ca, cb in ((2.6, 5.0, BLK, IVO), (11.2, 13.6, IVO, BLK), (32.4, 34.8, BLK, IVO), (42.0, 44.4, IVO, BLK)):
        inb = (q >= lo) & (q < hi)
        f = np.mod(u / 2.4, 1.0)
        tt = (q - lo) / (hi - lo)
        tooth = np.abs(f - 0.5) * 2 < tt
        out = np.where((inb & tooth)[..., None], ca, np.where(inb[..., None], cb, out))
    # the main band: a chain of eyes (diamonds) with a hooked outline
    for lo, hi in ((5.0, 11.2), (34.8, 42.0)):
        inb = (q >= lo) & (q < hi)
        cv_ = (lo + hi) / 2
        hh = (hi - lo) / 2
        pu = 7.0
        fu = (np.mod(u / pu, 1.0) - 0.5) * pu
        dd = np.abs(fu) / (pu / 2) + np.abs(q - cv_) / hh
        ring = (dd > 0.62) & (dd < 0.86)
        eye = dd < 0.34
        dot = (np.abs(np.abs(fu) - pu / 2) < 0.55) & (np.abs(q - cv_) < 0.55)
        o2 = np.where(ring[..., None], IVO, np.where(eye[..., None], np.where((np.mod(np.floor(u / pu), 2) == 0)[..., None], GRN, ORA), BLK))
        o2 = np.where(dot[..., None], IVO, o2)
        o2 = np.where(((dd >= 0.34) & (dd <= 0.62))[..., None], RED, o2)
        out = np.where(inb[..., None], o2, out)
    # a quiet field between bands: red with a tiny lozenge every so often
    inb = (q >= 15.8) & (q < 30.2)
    fu = np.mod(u / 9.0, 1.0) - 0.5
    fv = (q - 23.0) / 6.0
    loz = (np.abs(fu) * 9.0 / 1.3 + np.abs(fv) * 6.0 / 1.3) < 1.0
    out = np.where((inb & loz)[..., None], IVO * 0.8, out)
    # wool: rows of weft, a little uneven dye (abrash)
    ab = 0.86 + 0.22 * np.sin(v * 0.37 + 2.0 * np.sin(u * 0.011)) * 0.5
    return out * ab[..., None]


def dq_ao(P, N, drums):
    """How much of what is above each rug point the drums hide (cosine-weighted, 0..1): each drum's head and back
    plane as rings of little patches."""
    occ = np.zeros(len(P), F)
    rings = ((0.30, 6), (0.62, 12), (0.92, 18))
    for d in drums:
        nsamp = sum(k for _, k in rings)
        dA = np.pi * d.R ** 2 / nsamp * 0.5
        for sv in (0.0, -d.dh):
            for rf, k in rings:
                for j in range(k):
                    ph = 2 * np.pi * j / k + rf * 3.0
                    S = d.c + d.R * rf * (np.cos(ph) * d.u + np.sin(ph) * d.v) + sv * d.n
                    w = S[None] - P
                    dist2 = (w * w).sum(1) + 9.0
                    wn = w / np.sqrt(dist2)[:, None]
                    cp = np.clip((N * wn).sum(1), 0, 1)
                    cs = np.abs(wn @ d.n)
                    occ += cp * cs * dA / (np.pi * dist2)
    return np.clip(occ, 0, 1)


def dq_contact(img, drums):
    """Contact shade on the rug along the part of each hoop that rests on it or nearly does: a soft dark line under
    the rims, darkest where they touch, and a broader soft shade beneath."""
    from designs_q import splat
    tight = np.zeros((H, W), F)
    wide = np.zeros((H, W), F)
    ph = np.linspace(0, 2 * np.pi, 720, endpoint=False)
    for d in drums:
        for sv in np.linspace(0.0, -d.dh, 6):
            P = d.c[None] + d.R * (np.cos(ph)[:, None] * d.u + np.sin(ph)[:, None] * d.v) + sv * d.n
            near = np.clip(1 - P[:, 1] / 4.0, 0, 1) ** 1.5             # within 4 cm of the rug
            if not (near > 0).any():
                continue
            G = P.copy()
            G[:, 1] = 0.0                                              # straight below, on the rug
            x, y, _ = dq_proj(G[near > 0])
            splat(tight, x.astype(F), y.astype(F), (near[near > 0] * 0.6).astype(F))
            splat(wide, x.astype(F), y.astype(F), (near[near > 0] * 0.6).astype(F))
    sh = np.clip(blur(tight, 2.0) * 2.2, 0, 1) * 0.75 + np.clip(blur(wide, 9.0) * 3.0, 0, 1) * 0.45
    return img * (1 - np.clip(sh, 0, 0.85))[..., None]


def dq_pool():
    """Emitters standing in for the firelight that spills round the bowl onto the rug: a ring just under the lip."""
    k = 12
    ph = (np.arange(k) + 0.5) * 2 * np.pi / k
    Qp = np.stack([21.9 * np.cos(ph), np.full(k, 15.5), 21.9 * np.sin(ph)], -1).astype(F)
    Wp = np.tile(DQ_FIRE * DQ_POOL, (k, 1)).astype(F)
    return Qp, Wp, np.zeros(k, F)


def dq_background(seed, Q, Wq, iso, drums):
    """The rug and the tent wall at card size: linear light, and the depth of each pixel."""
    X, Y = grid(H, W)
    X, Y = X + 0.5, Y + 0.5
    D = dq_rays(X, Y)
    with np.errstate(divide='ignore'):
        tf = np.where(D[:, 1] < -1e-6, -DQ_CAM[1] / D[:, 1], np.inf)
        tw = np.where(D[:, 2] < -1e-6, (DQ_WALL - DQ_CAM[2]) / D[:, 2], np.inf)
    floor = tf < tw
    t = np.where(floor, tf, tw)
    P = DQ_CAM[None] + t[:, None] * D
    fl = floor.reshape(H, W)
    Px, Py, Pz = P[:, 0].reshape(H, W), P[:, 1].reshape(H, W), P[:, 2].reshape(H, W)
    # albedo: a sadu rug (bands running across, left to right) and the goat-hair wall with a woven divider
    alb_f = dq_sadu(Px, Pz + 20.0)
    pile = 0.86 + 0.20 * fbm(H, W, 160, 2, seed + 1) + 0.10 * (fbm(H, W, 14, 3, seed + 2) - 0.5)
    alb_f = (alb_f * 0.28 + LIN('#4A1418') * 0.72) * pile[..., None] * 0.55
    hair = LIN('#211612') * (0.8 + 0.4 * fbm(H, W, 40, 3, seed + 3))[..., None]
    sad = dq_sadu(Px, Py + 9.0) * 0.16
    band = (sstep(30, 36, Py) * sstep(128, 122, Py))
    edge = np.clip(np.abs(X - 450) / 450, 0, 1)
    vis_w = sstep(0.55, 1.0, edge) * 0.8                # the wall only shows at the edges
    alb_w = hair * (1 - band[..., None] * vis_w[..., None]) + sad * (band * vis_w)[..., None]
    alb = np.where(fl[..., None], alb_f, alb_w).astype(F)
    # light, worked out on a coarse grid (it is soft) then brought up
    q = 4
    ys, xs = np.arange(q // 2, H, q), np.arange(q // 2, W, q)
    Pc = P.reshape(H, W, 3)[np.ix_(ys, xs)].reshape(-1, 3)
    flc = fl[np.ix_(ys, xs)].reshape(-1)
    Nc = np.where(flc[:, None], np.array([0, 1, 0], F), np.array([0, 0, 1], F)).astype(F)
    sel = (Pc[:, 1] < 260) & (np.abs(Pc[:, 0]) < 400)
    E = np.zeros((len(Pc), 3), F)
    E[sel] = dq_irr(Pc[sel], Nc[sel], Q, Wq, iso, drums) + dq_lamp(Pc[sel], Nc[sel], drums)
    # warm light the lit drums throw about, and the firelight pooling on the rug round the bowl
    E += dq_glow(Pc, Nc)
    Qp, Wp, isop = dq_pool()
    E[sel] += dq_irr(Pc[sel], Nc[sel], Qp, Wp, isop, drums, rim=False)
    # the drums standing on the rug hide some of what would light it: darker under and behind each, a contact shade
    occ = dq_ao(Pc, Nc, drums)
    E *= (1 - 0.85 * np.clip(occ * 1.6, 0, 1))[:, None]
    E = E.reshape(len(ys), len(xs), 3)
    E = cv2.resize(E, (W, H), interpolation=cv2.INTER_CUBIC)
    E = np.clip(E, 0, None)
    img = alb * E / np.pi
    depth = t.reshape(H, W)
    return img.astype(F), depth.astype(F)


# ------------------------------------------------------------------ what polished brass sees
def dq_env(P, R, drums, co):
    """Radiance arriving at P from direction R: the dark tent, the rug, the drums (their own maps) and the coals."""
    up = R[:, 1]
    env = (LIN('#4A2230') * 0.016)[None] * (0.4 + 0.6 * sstep(-0.1, 0.9, up))[:, None]
    env = env + (LIN('#8A3A22') * 0.040)[None] * sstep(0.05, -0.45, up)[:, None]
    # a lantern somewhere high on the left, off the card
    lamp = nrm(DQ_LAMP[None] - P)
    cl = (R * lamp).sum(1)
    env = env + (np.exp((cl - 1) / 0.0012) * 7.0 + np.exp((cl - 1) / 0.035) * 0.30)[:, None] * DQ_LCOL
    best = np.full(len(P), np.inf, F)
    for d in drums:
        Rn = R @ d.n
        with np.errstate(divide='ignore', invalid='ignore'):
            t = ((d.c[None] - P) @ d.n) / Rn
        X = P + np.nan_to_num(t)[:, None] * R - d.c
        a, b = X @ d.u, X @ d.v
        ok = (t > 0) & (a * a + b * b < d.R ** 2) & (t < best)
        if not ok.any():
            continue
        back = Rn > 0                                   # the brazier looks into the open back
        rad = np.where(back[:, None], d.sample(d.inner, a, b), d.sample(d.front, a, b)) * 1.4
        rim = (a * a + b * b > d.Ri ** 2)
        rad = np.where(rim[:, None], rad * 0.15, rad)
        env = np.where(ok[:, None], rad, env)
        best = np.where(ok, t, best)
    # the coals, for what can see over the lip into the bowl
    with np.errstate(divide='ignore', invalid='ignore'):
        tc = (21.0 - P[:, 1]) / R[:, 1]
    X = P + np.nan_to_num(tc)[:, None] * R
    okc = (tc > 0) & (np.hypot(X[:, 0], X[:, 2]) < 17.5) & (tc < best)
    if okc.any():
        em = dq_csample(blur(co['emit'], 0.6 * DQ_CRES), X[:, 0], X[:, 2])
        env = np.where(okc[:, None], em, env)
    return env.astype(F)


# ------------------------------------------------------------------ the brazier and the coals, ray-marched together
def dq_hammer(u, v, cell=1.45):
    """Hammer blows: a jittered grid of shallow round dents; returns the slope (du, dv) of the surface."""
    gu, gv = np.floor(u / cell), np.floor(v / cell)
    best = np.full(u.shape, 1e9, F)
    bu = np.zeros(u.shape, F)
    bv = np.zeros(u.shape, F)
    for ou in (-1, 0, 1):
        for ov in (-1, 0, 1):
            cu, cv_ = gu + ou, gv + ov
            hsh = np.sin(cu * 127.1 + cv_ * 311.7) * 43758.5453
            j1 = np.mod(hsh, 1.0)
            j2 = np.mod(hsh * 1.37 + 0.5, 1.0)
            su, sv = (cu + 0.15 + 0.7 * j1) * cell, (cv_ + 0.15 + 0.7 * j2) * cell
            du, dv = u - su, v - sv
            dd = du * du + dv * dv
            take = dd < best
            best = np.where(take, dd, best)
            bu = np.where(take, du, bu)
            bv = np.where(take, dv, bv)
    k = 0.36 / cell
    return -bu * k, -bv * k


def dq_engrave(seed):
    """Engraving on the outside of the brazier, unrolled: rows are height (cm x 20), columns the angle round it."""
    from PIL import Image, ImageDraw
    hh, ww = int(DQ_RIM * 20), 2400
    s = 2
    im = Image.new('L', (ww * s, hh * s), 0)
    d = ImageDraw.Draw(im)
    Y = lambda y: (y * 20) * s
    Xa = lambda a: (a / (2 * np.pi) * ww) * s

    def hline(y, w):
        d.line([(0, Y(y)), (ww * s, Y(y))], fill=255, width=max(1, int(w * 20 * s)))
    # the frieze on the bowl: dog-tooth triangles between two lines, a dot in each
    y0, y1 = 12.5, 14.6
    hline(y0, 0.06)
    hline(y1, 0.06)
    hline(y0 - 0.25, 0.04)
    hline(y1 + 0.25, 0.04)
    nt = 40
    for i in range(nt):
        a0, a1 = i * 2 * np.pi / nt, (i + 1) * 2 * np.pi / nt
        am = (a0 + a1) / 2
        d.line([(Xa(a0), Y(y1 - 0.15)), (Xa(am), Y(y0 + 0.15)), (Xa(a1), Y(y1 - 0.15))], fill=255, width=max(1, int(0.05 * 20 * s)))
        r_ = 0.16 * 20 * s
        cx, cy = Xa(am), Y(y1 - 0.62)
        d.ellipse([cx - r_, cy - r_, cx + r_, cy + r_], fill=255)
        cx, cy = Xa(a0), Y(y0 + 0.55)
        d.ellipse([cx - r_ * 0.8, cy - r_ * 0.8, cx + r_ * 0.8, cy + r_ * 0.8], fill=255)
    # a rope line under the lip
    yr = 16.4
    for i in range(160):
        a0 = i * 2 * np.pi / 160
        d.line([(Xa(a0), Y(yr + 0.22)), (Xa(a0 + 0.03), Y(yr - 0.22))], fill=255, width=max(1, int(0.05 * 20 * s)))
    hline(yr - 0.35, 0.035)
    hline(yr + 0.35, 0.035)
    # lines on the bowl's lower curve and on the collar
    hline(9.4, 0.05)
    hline(6.0, 0.05)
    # notches round the foot
    for i in range(90):
        a0 = i * 2 * np.pi / 90
        d.line([(Xa(a0), Y(0.55)), (Xa(a0), Y(1.05))], fill=255, width=max(1, int(0.06 * 20 * s)))
    hline(1.25, 0.04)
    m = np.asarray(im.resize((ww, hh), Image.BOX)).astype(F) / 255
    return m


def dq_brazier(Xs, Ys, co, drums, Q, Wq, iso, seed):
    """Ray-march the brazier with its heap of coals for card samples (Xs, Ys flat). Returns t, colour, hit mask."""
    D = dq_rays(Xs, Ys)
    O = DQ_CAM
    n = len(D)
    # where each ray is inside the bounding cylinder
    a = D[:, 0] ** 2 + D[:, 2] ** 2
    b = 2 * (O[0] * D[:, 0] + O[2] * D[:, 2])
    c = O[0] ** 2 + O[2] ** 2 - 21.4 ** 2
    disc = b * b - 4 * a * c
    ok = disc > 0
    sq = np.sqrt(np.clip(disc, 0, None))
    t0 = (-b - sq) / (2 * a)
    t1 = (-b + sq) / (2 * a)
    # and the slab 0 < y < 25.5
    ty0 = (25.5 - O[1]) / D[:, 1]
    ty1 = (0.0 - O[1]) / D[:, 1]
    t0 = np.maximum(t0, ty0)
    t1 = np.minimum(t1, ty1)
    ok &= t1 > t0
    idx = np.nonzero(ok)[0]
    T = np.full(n, np.inf, F)
    if len(idx) == 0:
        return T, np.zeros((n, 3), F), np.zeros(n, bool)
    d = D[idx]
    ta, tb = t0[idx], t1[idx]

    step = 0.11
    tt = ta.copy()
    hit = np.zeros(len(idx), bool)
    th = np.full(len(idx), np.inf, F)
    while True:
        act = ~hit & (tt < tb)
        if not act.any():
            break
        ii = np.nonzero(act)[0]
        inn = np.zeros(len(idx), bool)
        p_t = tt[ii]
        dd = d[ii]
        p = O[None] + p_t[:, None] * dd
        rho = np.hypot(p[:, 0], p[:, 2])
        y = p[:, 1]
        ro, ri = r_out(y), r_in(y)
        brass = (y >= 0) & (y <= DQ_RIM) & (rho <= ro) & ~((rho < ri) & (y > DQ_FLOOR))
        hc = dq_csample(co['h'], p[:, 0], p[:, 2])
        coal = (y > DQ_FLOOR) & (rho < np.where(y < DQ_RIM, ri, 19.35)) & (y <= hc)
        inn[ii] = brass | coal
        new = inn & ~hit
        th = np.where(new, tt, th)
        hit |= new
        tt = np.where(~hit, tt + step, tt)
    # refine by bisection
    hi_ = th.copy()
    lo_ = th - step
    for _ in range(7):
        mid = (lo_ + hi_) / 2
        ins = np.zeros(len(idx), bool)
        hh = np.nonzero(hit)[0]
        p = O[None] + mid[hh, None] * d[hh]
        rho = np.hypot(p[:, 0], p[:, 2])
        y = p[:, 1]
        ro, ri = r_out(y), r_in(y)
        brass = (y >= 0) & (y <= DQ_RIM) & (rho <= ro) & ~((rho < ri) & (y > DQ_FLOOR))
        hc = dq_csample(co['h'], p[:, 0], p[:, 2])
        coal = (y > DQ_FLOOR) & (rho < np.where(y < DQ_RIM, ri, 19.35)) & (y <= hc)
        ins[hh] = brass | coal
        hi_ = np.where(ins, mid, hi_)
        lo_ = np.where(ins, lo_, mid)
    th = np.where(hit, hi_, np.inf)
    hh = np.nonzero(hit)[0]
    p = O[None] + th[hh, None] * d[hh]
    dv = d[hh]
    rho = np.hypot(p[:, 0], p[:, 2])
    y = p[:, 1]
    ro, ri = r_out(y), r_in(y)
    hc = dq_csample(co['h'], p[:, 0], p[:, 2])
    is_coal = (y > DQ_FLOOR) & (rho < np.where(y < DQ_RIM, ri, 19.35)) & (y <= hc + 0.02) & (np.abs(y - hc) < 0.35)
    ex, ez = p[:, 0] / np.maximum(rho, 1e-6), p[:, 2] / np.maximum(rho, 1e-6)
    d_out = np.abs(rho - ro)
    d_in = np.where(y > DQ_FLOOR, np.abs(rho - ri), 1e9)
    d_top = np.where(rho > ri - 0.05, np.abs(y - DQ_RIM), 1e9)
    kind = np.where(is_coal, 3, np.where((d_top < d_out) & (d_top < d_in), 2, np.where(d_in < d_out, 1, 0)))
    col = np.zeros((len(hh), 3), F)
    # ---- brass
    m = kind != 3
    if m.any():
        pm, dm, km = p[m], dv[m], kind[m]
        yy = pm[:, 1]
        dro = np.interp(yy, DQ_TY, DQ_DRO).astype(F)
        dri = np.interp(yy, DQ_TY, DQ_DRI).astype(F)
        exm, ezm = ex[m], ez[m]
        no = nrm(np.stack([exm, -dro, ezm], -1))
        ni = -nrm(np.stack([exm, -dri, ezm], -1))
        nt = np.tile(np.array([0, 1, 0], F), (len(pm), 1))
        N = np.where((km == 0)[:, None], no, np.where((km == 1)[:, None], ni, nt))
        # the lip's outer edge is rounded over
        rr = np.hypot(pm[:, 0], pm[:, 2])
        lipround = sstep(DQ_LIPR - 0.7, DQ_LIPR, rr) * (km == 2)
        N = nrm(N + lipround[:, None] * np.stack([exm, np.zeros_like(exm), ezm], -1) * 1.4)
        # hammer dents on the outside and the lip
        ang = np.arctan2(pm[:, 2], pm[:, 0])
        hu, hv = dq_hammer(ang * np.maximum(r_out(yy), 6.0), yy)
        tang = np.stack([-ezm, np.zeros_like(exm), exm], -1)
        upv = nrm(np.cross(N, tang))
        dent = (np.where(km == 0, 1.0, np.where(km == 2, 0.5, 0.25)) * np.where(yy < 7.0, 0.3, 1.0))[:, None]
        N = nrm(N + dent * (hu[:, None] * tang + hv[:, None] * upv))
        # engraving: dark lines with their own slope
        eng = dq_engrave(seed + 2)
        ec = ((ang + np.pi) / (2 * np.pi) * eng.shape[1]).astype(F)
        er = (yy * 20).astype(F)
        ev = remap1(eng, ec, er) * (km == 0)
        egx = remap1(cv2.Sobel(eng, cv2.CV_32F, 1, 0, ksize=3), ec, er) * (km == 0)
        egy = remap1(cv2.Sobel(eng, cv2.CV_32F, 0, 1, ksize=3), ec, er) * (km == 0)
        N = nrm(N + 0.25 * (egx[:, None] * tang - egy[:, None] * upv))
        V = -dm
        Rv = nrm(dm - 2 * (dm * N).sum(1, keepdims=True) * N)
        F0 = np.array([0.93, 0.74, 0.40], F)
        cosv = np.clip((N * V).sum(1), 0, 1)
        fres = F0[None] + (1 - F0[None]) * ((1 - cosv) ** 5)[:, None]
        env = dq_env(pm + N * 0.05, Rv, drums, co)
        # rough brass blurs what it mirrors a little: mix in what a slightly bent ray sees
        Rv2 = nrm(Rv + 0.12 * np.stack([np.sin(ang * 7.0), np.cos(ang * 5.0) * 0.5, np.cos(ang * 7.0)], -1))
        env = 0.65 * env + 0.35 * dq_env(pm + N * 0.05, Rv2, drums, co)
        tarn = 0.82 + 0.18 * np.clip(0.5 + 0.8 * np.sin(ang * 3.0 + yy * 0.7) * np.cos(ang * 1.3 - yy * 0.4), 0, 1)
        spec = env * fres * tarn[:, None] * (1 - 0.75 * ev)[:, None]
        # direct light from the coals onto the lip and the inside, as a glossy reflection and a little diffuse
        lit = km != 0
        if lit.any():
            E = dq_irr(pm[lit] + N[lit] * 0.1, N[lit], Q, Wq, iso, [], rim=False)
            spec[lit] += E * F0[None] * 0.12
        El = dq_lamp(pm + N * 0.1, N, drums, braz=False)
        lv = nrm(DQ_LAMP[None] - pm)
        hv = nrm(lv + V)
        nh = np.clip((N * hv).sum(1), 0, 1)
        sheen = (0.35 * nh ** 12 + 1.6 * nh ** 140)[:, None] * El * F0[None]
        diff = El * F0[None] * 0.05 + sheen
        col_b = spec + diff
        # patina in the engraving
        col_b = col_b * (1 - 0.55 * ev)[:, None]
        col[m] = col_b
    # ---- coals
    m = kind == 3
    if m.any():
        pm = p[m]
        em = dq_csample(co['emit'], pm[:, 0], pm[:, 2])
        al = dq_csample(co['alb'], pm[:, 0], pm[:, 2])
        glow = dq_csample(blur(co['emit'], 1.2 * DQ_CRES), pm[:, 0], pm[:, 2])
        # ash and black charcoal are lit by the glow of their neighbours
        e2 = 1.0 / DQ_CRES
        hx = (dq_csample(co['h'], pm[:, 0] + e2, pm[:, 2]) - dq_csample(co['h'], pm[:, 0] - e2, pm[:, 2])) / (2 * e2)
        hz = (dq_csample(co['h'], pm[:, 0], pm[:, 2] + e2) - dq_csample(co['h'], pm[:, 0], pm[:, 2] - e2)) / (2 * e2)
        Nc = nrm(np.stack([-hx, np.ones_like(hx), -hz], -1))
        El = dq_lamp(pm + Nc * 0.1, Nc, drums, braz=False)
        col[m] = em + al * (glow * 0.85 + El / np.pi)
    T[idx[hh]] = th[hh]
    out = np.zeros((n, 3), F)
    out[idx[hh]] = col
    hitm = np.zeros(n, bool)
    hitm[idx[hh]] = True
    return T, out, hitm


# ------------------------------------------------------------------ shading the drums
def dq_band(d, ph, s):
    """Albedo of the hoop's outside: the skin lapped over the edge (tacked), then honey wood with a painted band."""
    wood = LIN('#9A6430') * (0.85 + 0.3 * (0.5 + 0.5 * np.sin(ph * 90 * d.R / 26 + 4 * np.sin(ph * 7 + s))))[:, None]
    out = wood
    lap = s > -2.3
    sk = LIN('#C9AD84') * 0.85
    out = np.where(lap[:, None], sk, out)
    q = -s                                              # depth from the front edge, cm
    if d.band == 'rg':
        stripes = ((2.9, 3.4, '#1E5A3C'), (3.4, 4.4, '#9E2020'), (4.4, 4.9, '#1E5A3C'), (5.15, 5.45, '#C9932E'))
    elif d.band == 'gold':
        stripes = ((2.8, 3.2, '#C9932E'), (3.2, 4.6, '#1C3A6E'), (4.6, 5.0, '#C9932E'))
    else:
        stripes = ((3.0, 3.5, '#9E2020'), (3.5, 4.3, '#E0B850'), (4.3, 4.8, '#9E2020'))
    for lo, hi, cc in stripes:
        out = np.where(((q >= lo) & (q < hi))[:, None], LIN(cc), out)
    # little painted diamonds along the middle stripe
    k = int(round(2 * np.pi * d.R / 2.2))
    f = np.mod(ph / (2 * np.pi) * k, 1.0) - 0.5
    mid = 0.5 * (stripes[1][0] + stripes[1][1])
    dia = (np.abs(f) * 2.2 / 0.5 + np.abs(q - mid) / 0.42) < 1.0
    out = np.where(dia[:, None], LIN('#EED9A0'), out)
    return out


def dq_drum_shade(d, kind, a, b, s, P, D, Q, Wq, iso, drums, co, amb):
    """Colour of drum samples: the head (light let through plus light reflected) or the hoop."""
    out = np.zeros((len(a), 3), F)
    V = -D
    h = kind == 1
    if h.any():
        ah, bh = a[h], b[h]
        th = d.sample(d.t, ah, bh, 1.0)
        rr = np.hypot(ah, bh)
        Eb = d.sample(d.Eb, ah, bh)
        Ef = d.sample(d.Ef, ah, bh)
        # light through the skin: part of it is scattered on along its way (a soft hot spot where the line from the
        # coals through the skin points at us), the rest spreads evenly; thicker skin lets less through and reddens it
        Efw = d.sample(d.Efw, ah, bh)
        tau = d.tau * np.exp(-3.0 * (th - 1.0))
        tint = np.stack([np.ones_like(th), 0.84 ** (th * 1.7), 0.52 ** (th * 2.0)], -1)
        over = sstep(d.Ri - 0.25, d.Ri + 0.05, rr)                  # the skin over the hoop: wood behind it
        # the hoop's inner edge seen through the skin: a faint darker ring a little inside the rim
        ring = 1 - 0.24 * np.exp(-((rr - (d.Ri - 0.9)) / 0.45) ** 2) - 0.10 * sstep(d.Ri - 5.0, d.Ri - 0.6, rr)
        fwd = DQ_FWD
        trans = (Eb * (1 - fwd) / np.pi + Efw * fwd * DQ_KF) * tint * (tau * (1 - over) * ring)[:, None]
        # what the skin reflects: cream, darker where thick and round the edge where hands hold it
        albc = LIN(d.skin_col) * (1.0 - 0.35 * np.clip(th - 1.0, 0, 1))[:, None]
        albc = albc * (1 - 0.30 * over)[:, None] * d.alb
        refl = albc * Ef / np.pi
        # a faint sheen of the lantern on the stretched skin, broken by its relief (the thickness map as bumps)
        lamp = nrm(DQ_LAMP[None] - P[h])
        tgr = d.sample(d.tg, ah, bh)
        Nn = nrm(d.n[None] - 0.20 * (tgr[:, 0:1] * d.u[None] + tgr[:, 1:2] * d.v[None]))
        bend = sstep(d.R - 0.8, d.R, rr)
        radial = (ah[:, None] * d.u + bh[:, None] * d.v) / np.maximum(rr, 1e-6)[:, None]
        Nh = nrm(Nn * (1 - bend)[:, None] + radial * bend[:, None] * 1.3)
        hv = nrm(lamp + V[h])
        sh = np.clip((Nh * hv).sum(1), 0, 1) ** 40 * 0.035
        out[h] = trans + refl + sh[:, None] * d.sample(d.El, ah, bh)
    c = kind == 2
    if c.any():
        ac, bc, sc = a[c], b[c], s[c]
        ph = np.arctan2(bc, ac)
        Nr = nrm(ac[:, None] * d.u + bc[:, None] * d.v)
        alb = dq_band(d, ph, sc)
        oth = [x for x in drums if x is not d]
        E = dq_irr(P[c] + Nr * 0.1, Nr, Q, Wq, iso, oth)
        El = dq_lamp(P[c] + Nr * 0.1, Nr, oth)
        lamp = nrm(DQ_LAMP[None] - P[c])
        hv = nrm(lamp + V[c])
        spv = np.clip((Nr * hv).sum(1), 0, 1) ** 40
        out[c] = alb * ((E + El) / np.pi + amb) + (spv[:, None] * 0.05) * El
    return out


def dq_tacks(d, D, Xs, Ys, tcur, Q, Wq, iso, drums, co):
    """Brass tacks round the hoop: little domes. Returns distance and colour where a tack is nearer than tcur."""
    cen, ph = d.tacks()
    rad = 0.36
    O = DQ_CAM
    best = tcur.copy()
    col = np.zeros((len(D), 3), F)
    hitany = np.zeros(len(D), bool)
    sh = Xs.shape
    x0, y0 = float(Xs[0, 0]), float(Ys[0, 0])
    q = 1.0 / (Xs[0, 1] - Xs[0, 0]) if sh[1] > 1 else 1.0
    F0 = np.array([0.95, 0.66, 0.30], F)
    for i in range(len(cen)):
        out_dir = np.cos(ph[i]) * d.u + np.sin(ph[i]) * d.v
        cc = cen[i] - 0.12 * out_dir
        px, py, _ = dq_proj(cc[None])
        c0, c1 = int((px[0] - x0) * q) - 8 * DQ_SS, int((px[0] - x0) * q) + 8 * DQ_SS
        r0, r1 = int((py[0] - y0) * q) - 8 * DQ_SS, int((py[0] - y0) * q) + 8 * DQ_SS
        c0, r0 = max(c0, 0), max(r0, 0)
        c1, r1 = min(c1, sh[1]), min(r1, sh[0])
        if c1 <= c0 or r1 <= r0:
            continue
        ii = (np.arange(r0, r1)[:, None] * sh[1] + np.arange(c0, c1)[None, :]).ravel()
        Dd = D[ii]
        w = O - cc
        bq = Dd @ w
        cq = float(w @ w) - rad * rad
        disc = bq * bq - cq
        t = -bq - np.sqrt(np.clip(disc, 0, None))
        take = (disc > 0) & (t > 0) & (t < best[ii])
        if not take.any():
            continue
        ii, t = ii[take], t[take]
        P = O[None] + t[:, None] * D[ii]
        N = nrm(P - cc)
        keep = (N @ out_dir) > -0.1
        if not keep.any():
            continue
        ii, t, P, N = ii[keep], t[keep], P[keep], N[keep]
        Rv = nrm(D[ii] - 2 * (D[ii] * N).sum(1, keepdims=True) * N)
        env = dq_env(P + N * 0.05, Rv, drums, co)
        E = dq_irr(P + N * 0.05, N, Q, Wq, iso, [x for x in drums if x is not d]) + dq_lamp(P + N * 0.05, N, [x for x in drums if x is not d])
        best[ii] = t
        col[ii] = env * F0 + E * F0 * 0.08 + E * 0.02
        hitany[ii] = True
    return best, col, hitany


# ------------------------------------------------------------------ the object buffer
class Buf:
    """Samples over the lower card (rows DQ_Y0..H) at DQ_SS each way: distance, colour, coverage."""

    def __init__(self):
        self.ss = DQ_SS
        self.h, self.w = (H - DQ_Y0) * self.ss, W * self.ss
        self.t = np.full((self.h, self.w), np.inf, F)
        self.col = np.zeros((self.h, self.w, 3), F)

    def window(self, x0, x1, y0, y1):
        x0, x1 = max(0, int(x0)), min(W, int(np.ceil(x1)))
        y0, y1 = max(DQ_Y0, int(y0)), min(H, int(np.ceil(y1)))
        s = self.ss
        ys = y0 + (np.arange((y1 - y0) * s, dtype=F) + 0.5) / s
        xs = x0 + (np.arange((x1 - x0) * s, dtype=F) + 0.5) / s
        Xs, Ys = np.meshgrid(xs, ys)
        sl = (slice((y0 - DQ_Y0) * s, (y1 - DQ_Y0) * s), slice(x0 * s, x1 * s))
        return Xs, Ys, sl

    def put(self, sl, t, col):
        cur = self.t[sl]
        shp = cur.shape
        t = t.reshape(shp)
        take = t < cur
        self.t[sl] = np.where(take, t, cur)
        self.col[sl] = np.where(take[..., None], col.reshape(shp + (3,)), self.col[sl])

    def splat(self, P, col):
        """Points (n,3) with colours (n,3): nearest wins."""
        x, y, z = dq_proj(P)
        s = self.ss
        ji = np.floor(x * s).astype(np.int64)
        ii = np.floor((y - DQ_Y0) * s).astype(np.int64)
        ok = (ji >= 0) & (ji < self.w) & (ii >= 0) & (ii < self.h)
        idx = ii[ok] * self.w + ji[ok]
        tz = np.linalg.norm(P[ok] - DQ_CAM, axis=1).astype(F)
        cc = col[ok]
        tf = self.t.reshape(-1)
        cf = self.col.reshape(-1, 3)
        zmin = np.full(tf.shape, np.inf, F)
        np.minimum.at(zmin, idx, tz)
        win = (tz <= zmin[idx] + 1e-4) & (tz < tf[idx])
        tf[idx[win]] = tz[win]
        cf[idx[win]] = cc[win]

    def resolve(self):
        s = self.ss
        cov = np.isfinite(self.t).astype(F)
        col = self.col * cov[..., None]
        small = lambda a: cv2.resize(a, (W, H - DQ_Y0), interpolation=cv2.INTER_AREA)
        return small(col), small(cov)


def dq_bbox(pts):
    x, y, _ = dq_proj(np.asarray(pts, F))
    return float(x.min()) - 3, float(x.max()) + 3, float(y.min()) - 3, float(y.max()) + 3


def dq_drum_box(d):
    ph = np.linspace(0, 2 * np.pi, 64)
    ring = d.c[None] + d.R * (np.cos(ph)[:, None] * d.u + np.sin(ph)[:, None] * d.v)
    return dq_bbox(np.concatenate([ring, ring - d.dh * d.n]))


def dq_render_drum(buf, d, Q, Wq, iso, drums, co, amb):
    x0, x1, y0, y1 = dq_drum_box(d)
    Xs, Ys, sl = buf.window(x0, x1, y0, y1)
    D = dq_rays(Xs, Ys)
    t, kind, a, b, s = d.hit(DQ_CAM, D)
    tb, cb, hb = dq_tacks(d, D, Xs, Ys, np.minimum(t, buf.t[sl].reshape(-1)), Q, Wq, iso, drums, co)
    vis = np.isfinite(t) & (t < buf.t[sl].reshape(-1))
    col = np.zeros((len(D), 3), F)
    if vis.any():
        ii = np.nonzero(vis)[0]
        P = DQ_CAM[None] + t[ii, None] * D[ii]
        col[ii] = dq_drum_shade(d, kind[ii], a[ii], b[ii], s[ii], P, D[ii], Q, Wq, iso, drums, co, amb)
    t = np.where(vis, t, np.inf)
    t = np.where(hb, tb, t)
    col = np.where(hb[:, None], cb, col)
    buf.put(sl, t, col)


# ------------------------------------------------------------------ the green silk with its talli edge
def dq_silk(buf, d, Q, Wq, iso, drums, seed):
    """A length of deep green silk thrown over the upper right of the back drum's hoop: it wraps over the rim, slides
    down the face and the side in soft vertical folds and spills onto the rug, its two long edges and its end bound in
    gold talli. Each thread of the warp (a column) is dropped like a little chain from where it leaves the rim: it falls
    straight down, rests on whatever of the drum is in the way, and once on the rug runs on outward; folds are added
    across, gathered while it hangs and opening out on the rug. Worked out on a coarse grid, smoothed up, splatted."""
    nw, step = 70, 0.40
    Lt = 44.0
    ph0, ph1 = np.radians(92.0), np.radians(150.0)
    W_ = np.linspace(0, 1, nw)
    out_h = nrm(np.array([d.n[0] - 0.55 * d.u[0], 0.0, d.n[2] - 0.55 * d.u[2]], F))      # where it runs on the rug
    cols = []
    for w in W_:
        ph = ph0 + (ph1 - ph0) * w
        rad = np.cos(ph) * d.u + np.sin(ph) * d.v
        # over the rim: from the back edge to the front edge, on the hoop's outside
        wrap = [d.c + (d.R + 0.8) * rad + sv * d.n for sv in np.arange(-d.dh - 1.0, 0.81, step)]
        p = d.c + (d.R + 0.8) * rad + 0.8 * d.n + 0.6 * rad
        path = []
        L = 0.0
        while L < Lt:
            path.append(p.copy())
            if p[1] > 0.45:
                q = p + np.array([0, -step, 0], F)
                # rest on the drum: in front of its face, or outside its hoop
                x = q - d.c
                sa, sb, sn = x @ d.u, x @ d.v, x @ d.n
                rr = np.hypot(sa, sb)
                if rr < d.R + 0.8 and sn < 0.7 and sn > -d.dh - 1.0:
                    if sn > -0.4:
                        q = q + (0.7 - sn) * d.n                  # lies on the face and the edge over the rim
                    else:
                        q = d.c + (sa / rr * (d.R + 0.8)) * d.u + (sb / rr * (d.R + 0.8)) * d.v + sn * d.n
                q[1] = max(q[1], 0.45)
                p = p + nrm(q - p) * step
            else:
                p = p + out_h * step
                p[1] = 0.45
            L += step
        cols.append(np.array(wrap + path, F))
    n_s = min(len(c) for c in cols)
    G = np.stack([c[:n_s] for c in cols], 1)                              # (ns, nw, 3): along, across
    nwrap = len(np.arange(-d.dh - 1.0, 0.81, step))
    ns = G.shape[0]
    Sg = np.arange(ns)[:, None] * step * np.ones((1, nw))
    hang = np.clip((Sg - nwrap * step) / 10.0, 0, 1)
    onrug = (G[..., 1] < 0.6).astype(F)
    onrug = blur(onrug, 2.0)
    # folds across: deep while it hangs, soft swells on the rug
    k = 2.6
    warpw = W_ + 0.06 * np.sin(W_ * 7.0 + 1.3) + 0.03 * np.sin(W_ * 17.0)
    phs = 2 * np.pi * (k * warpw[None, :] + 0.02 * Sg) + 0.7 * np.sin(Sg * 0.10 + 1.0)
    amp = (0.35 + 1.9 * hang * (1 - onrug) + 1.2 * onrug) * np.clip(1 - 0.6 * (Sg < nwrap * step), 0, 1)
    fold = amp * (np.sin(phs) + 0.35 * np.sin(2.3 * phs + 1.7))
    dS = np.gradient(G, axis=0)
    dW = np.gradient(G, axis=1)
    Nn = nrm(np.cross(dS, dW))
    V = nrm(DQ_CAM[None, None] - G)
    Nn = np.where(((Nn * V).sum(-1) < 0)[..., None], -Nn, Nn)
    G = G + fold[..., None] * Nn
    G[..., 1] = np.maximum(G[..., 1], 0.12 + 0.4 * np.abs(fold) * onrug)
    # folds never dip into the drum: over the head the cloth stays in front of it
    x = G - d.c
    sa, sb, sn = x @ d.u, x @ d.v, x @ d.n
    over = (np.hypot(sa, sb) < d.R + 0.6) & (sn > -1.5)
    G = G + (np.where(over, np.clip(0.45 + 0.35 * np.clip(fold, 0, None) - sn, 0, None), 0.0))[..., None] * d.n
    # smooth up to splatting density
    dens = 0.085 / DQ_SS
    ny, nx = int(ns * step / dens), int(nw * (28.0 / nw) / dens * 1.4)
    up = lambda a: cv2.resize(a.astype(F), (nx, ny), interpolation=cv2.INTER_CUBIC)
    Gd = np.dstack([up(G[..., i]) for i in range(3)])
    dS = np.gradient(Gd, axis=0)
    dW = np.gradient(Gd, axis=1)
    N = nrm(np.cross(dS, dW))
    V = nrm(DQ_CAM[None, None] - Gd)
    N = np.where(((N * V).sum(-1) < 0)[..., None], -N, N)
    Sd = np.linspace(0, ns * step, ny)[:, None] * np.ones((1, nx))
    Wd = np.ones((ny, 1)) * np.linspace(0, 1, nx)[None, :]
    tg = nrm(dS)
    # light: worked out on the coarse grid at the same places, then smoothed up
    Gc = cv2.resize(Gd, (max(8, nx // 6), max(8, ny // 6)), interpolation=cv2.INTER_AREA)
    Nc = nrm(cv2.resize(N, (Gc.shape[1], Gc.shape[0]), interpolation=cv2.INTER_AREA))
    Pc, Ncf = Gc.reshape(-1, 3), Nc.reshape(-1, 3)
    E = dq_irr(Pc + Ncf * 0.2, Ncf, Q, Wq, iso, drums) + dq_lamp(Pc + Ncf * 0.2, Ncf, drums) + 0.5 * dq_glow(Pc + Ncf * 0.2, Ncf)
    E = np.dstack([cv2.resize(E[:, i].reshape(Gc.shape[:2]), (nx, ny), interpolation=cv2.INTER_LINEAR) for i in range(3)])
    # silk: deep green, a satin sheen along the threads toward the lantern and the coals
    lv = nrm(DQ_LAMP[None, None] - Gd)
    cv_ = nrm(np.array([0, 23.0, 0], F)[None, None] - Gd)
    def satin(L, p1, p2):
        hv = nrm(L + V)
        th = (tg * hv).sum(-1)
        return np.clip(1 - th * th, 0, 1) ** p1 * np.clip((N * hv).sum(-1), 0, 1) ** p2
    silk = LIN('#084A31')
    col = silk[None, None] * E / np.pi * 1.05 + (satin(lv, 30, 10) * 0.07)[..., None] * E * np.array([0.55, 1.0, 0.70], F) \
        + (satin(cv_, 24, 10) * 0.05)[..., None] * E * np.array([0.60, 1.0, 0.62], F)
    # talli along both long edges and across the end: gold thread with little diamonds and a red stripe
    ew = np.minimum(Wd, 1 - Wd) * 28.0
    ee = (ns * step - Sd)
    tal = (ew < 2.4) | (ee < 2.4)
    tv = np.where(ew < 2.4, ew, ee)
    tu = np.where(ew < 2.4, Sd, Wd * 28.0)
    dia = (np.abs(np.mod(tu / 1.5, 1.0) - 0.5) * 1.5 / 0.55 + np.abs(tv - 1.2) / 0.8) < 1.0
    red = (np.abs(tv - 1.2) < 0.17) & ~dia
    tcol = np.where(dia[..., None], LIN('#FFE9B0'), np.where(red[..., None], LIN('#B01E2A'), LIN('#D9A646')))
    hv = nrm(lv + V)
    glint = np.clip((N * hv).sum(-1), 0, 1) ** 10
    hc = nrm(cv_ + V)
    glc = np.clip((N * hc).sum(-1), 0, 1) ** 6
    tsp = 0.55 + 0.45 * np.sin(tu * 11.0 + tv * 4.0)
    talc = tcol * E / np.pi * (0.45 + (1.4 * glint + 1.0 * glc) * tsp)[..., None]
    col = np.where(tal[..., None], talc, col)
    buf.splat(Gd.reshape(-1, 3).astype(F), col.reshape(-1, 3).astype(F))


# ------------------------------------------------------------------ jasmine strings and rose petals on the rug
DQ_AXES = np.array([[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]], F)


def dq_cube(P, Q, Wq, iso, drums):
    """Light arriving at small things from six directions (an ambient cube), (n, 6, 3)."""
    out = []
    for e in DQ_AXES:
        N = np.tile(e, (len(P), 1)).astype(F)
        out.append(dq_irr(P + 0.4 * N, N, Q, Wq, iso, drums) + dq_lamp(P + 0.4 * N, N, drums) + dq_glow(P + 0.4 * N, N))
    return np.stack(out, 1)


def dq_floor2d(img, Q, Wq, iso, drums, seed, tfront):
    """Strings of razqi and crimson rose petals on the rug, drawn the way the oud's jasmine and the jalwa's petals are
    (designs_an.OdSprig, designs_u.rose_petal) at their place on the rug, then lit by the light that falls there."""
    from designs_an import OdSprig, od_flower, od_bud
    items = []

    def garland(path, sd):
        rr = rng(sd)
        path = np.array(path, F)
        seg = np.linalg.norm(np.diff(path, axis=0), axis=1)
        sarc = np.concatenate([[0], np.cumsum(seg)])
        s0, k = 1.0, 0
        while s0 < sarc[-1] - 0.8:
            x, z = np.interp(s0, sarc, path[:, 0]), np.interp(s0, sarc, path[:, 1])
            x2, z2 = np.interp(s0 + 0.5, sarc, path[:, 0]), np.interp(s0 + 0.5, sarc, path[:, 1])
            if k % 3 != 2:
                items.append(('flower', x, z, x2, z2, rr.uniform(1.45, 1.70), rr.uniform(0, 6.28), int(rr.integers(1e6))))
                s0 += 3.0 + rr.uniform(0.0, 0.5)
            else:
                items.append(('buds', x, z, x2, z2, rr.uniform(1.9, 2.2), rr.uniform(-0.3, 0.3), int(rr.integers(1e6))))
                s0 += 2.2
            k += 1
    garland([(-47, 40), (-40, 44.5), (-31, 47.5), (-21, 48.5), (-12, 47), (-4, 45.5), (4, 47.5), (10, 52)], seed + 1)
    garland([(18, 48.5), (24, 46.5), (31, 47.5), (37, 51.5)], seed + 2)
    items.append(('flower', -53.0, 31.0, -52.0, 31.5, 1.6, 2.0, 11))
    items.append(('flower', 44.0, 44.0, 45.0, 44.5, 1.55, 0.7, 12))
    pet = ((4, 54.5, 3.4, 0.4), (-12, 55.5, 3.1, 2.0), (-31, 37, 3.3, 4.0), (47, 49.5, 3.5, 1.2), (17, 56, 3.0, 5.1),
           (-24, -38, 3.4, 2.6), (-42, -22, 3.2, 0.8), (-6, -54, 3.3, 3.3), (62, -6, 3.3, 1.9), (-62, 12, 3.2, 5.6),
           (-27, 54, 3.0, 1.1), (28, 55, 3.2, 3.9))
    for (x, z, L, a) in pet:
        items.append(('petal', x, z, x + 1, z, L, a, 0))
    # where each lies on the card, how big a cm is there, and the light that falls on it
    P = np.array([[it[1], 0.6, it[2]] for it in items], F)
    sx, sy, _ = dq_proj(P)
    dist = np.linalg.norm(P - DQ_CAM[None], axis=1)

    def seen(y0, x0, hh, ww, i):
        """1 where nothing of the still life stands in front of item i."""
        tf = tfront[y0:y0 + hh, x0:x0 + ww]
        return (~(tf < dist[i] - 2.0)).astype(F)
    sx2, sy2, _ = dq_proj(np.array([[it[3], 0.6, it[4]] for it in items], F))
    P1 = P.copy()
    P1[:, 0] += 1.0
    kx, ky, _ = dq_proj(P1)
    kpx = np.hypot(kx - sx, ky - sy)
    cube = dq_cube(P, Q, Wq, iso, drums)
    Ein = (cube[:, 2] * 0.75 + cube.mean(1) * 0.25)                  # mostly from above
    # the eye forgives firelight on white: let the light on the little white things be less orange than it is
    Ewb = Ein.mean(1, keepdims=True) * np.array([1.0, 0.90, 0.76], F)[None] * 3.2
    import designs_u as U
    for i, it in enumerate(items):
        kind, x, z, _, _, size, rot, sd = it
        if kind == 'petal':
            continue
        R = size * kpx[i]
        ang = np.arctan2(sy2[i] - sy[i], sx2[i] - sx[i])
        m_ = int(3.2 * R) + 4
        sp = OdSprig(int(max(0, sx[i] - m_)), int(max(0, sy[i] - m_)), int(min(W, sx[i] + m_)), int(min(H, sy[i] + m_)))
        if kind == 'flower':
            od_flower(sp, sx[i], sy[i], R, rot, 3.0, sd, (0.0, 0.0))
        else:
            for sg in (-1, 1):
                a2 = ang + sg * 0.42 + rot
                od_bud(sp, (sx[i] - 0.3 * R * np.cos(a2), sy[i] - 0.3 * R * np.sin(a2)), a2, R * 1.05, R * 0.21, 2.0, sd + sg)
        q = sp.ss
        y0s, x0s = int(sp.y0), int(sp.x0)
        if seen(y0s, x0s, sp.h // q, sp.w // q, i).mean() < 0.5:
            continue
        img = sp.shadow_on(img, 0.55)
        rgb = (np.clip(sp.rgb / np.array([1.0, 0.84, 0.62], F), 0, 1.2) ** 2.2) * Ewb[i][None, None] / np.pi
        rgb = cv2.resize(rgb * sp.a[..., None], (sp.w // q, sp.h // q), interpolation=cv2.INTER_AREA)
        a = cv2.resize(sp.a, (sp.w // q, sp.h // q), interpolation=cv2.INTER_AREA)
        hh, wwd = a.shape
        a = a * seen(y0s, x0s, hh, wwd, i)
        img[y0s:y0s + hh, x0s:x0s + wwd] = img[y0s:y0s + hh, x0s:x0s + wwd] * (1 - a[..., None]) + rgb
    # the petals: drawn on black and on white (in a small canvas) to separate colour and cover, then lit where they lie
    pal = [('#F4C6C0', '#C21F3E', '#8E0F2C'), ('#F6D2C8', '#D23A52', '#A3183A'), ('#EFB9B4', '#B5163A', '#7E0C26')]
    for j, i in enumerate([i for i, it in enumerate(items) if it[0] == 'petal']):
        _, x, z, _, _, L, a, _ = items[i]
        Lp = L * kpx[i]
        x0, x1 = int(max(0, sx[i] - 3 * Lp)), int(min(W, sx[i] + 3 * Lp))
        y0, y1 = int(max(0, sy[i] - 3 * Lp)), int(min(H, sy[i] + 3 * Lp))
        if x1 <= x0 or y1 <= y0:
            continue
        oW, oH = U.W, U.H
        U.W, U.H = x1 - x0, y1 - y0
        try:
            blk = U.rose_petal(np.zeros((y1 - y0, x1 - x0, 3), F), sx[i] - x0, sy[i] - y0, Lp, a, 0.62, pal[j % 3], seed + 50 + j)
            wht = U.rose_petal(np.ones((y1 - y0, x1 - x0, 3), F), sx[i] - x0, sy[i] - y0, Lp, a, 0.62, pal[j % 3], seed + 50 + j)
        finally:
            U.W, U.H = oW, oH
        al = np.clip(1 - (wht - blk).mean(-1), 0, 1) * seen(y0, x0, y1 - y0, x1 - x0, i)
        col = np.clip(blk / np.maximum(al, 1e-4)[..., None], 0, 1) ** 2.2 * Ewb[i] / np.pi * 0.8
        sub = img[y0:y1, x0:x1]
        sub = sub * (1 - 0.45 * blur(np.roll(np.roll(al, 2, 0), 1, 1), 1.6))[..., None]
        img[y0:y1, x0:x1] = sub * (1 - al[..., None]) + col * al[..., None]
    return img


# ------------------------------------------------------------------ sparks, smoke, glow
def dq_sparks(seed):
    """Sparks flung up from the coals: each a short bright streak along its curved path, cooling (yellow to deep
    orange) and slowing as it rises; most die close to the coals, a few climb high; a few embers float far up, soft."""
    from designs_q import splat
    r = rng(seed)
    hot = np.zeros((H, W), F)
    warm = np.zeros((H, W), F)
    soft = np.zeros((H, W), F)
    for _ in range(85):
        x0, z0 = r.normal(0, 5.0), r.normal(0, 4.0)
        y0 = 22.5 + r.uniform(0, 2)
        top = 5 + 100 * r.random() ** 2.6                      # how high this one gets
        here = r.uniform(0.12, 1.0) ** 0.9                     # where it is now, along its path
        ph, fq = r.uniform(0, 6.28), r.uniform(0.08, 0.30)
        dx, dz = r.normal(0, 0.45), r.normal(0, 0.25)
        ts = np.linspace(max(0.0, here - r.uniform(0.02, 0.07) * (60 / top) ** 0.5), here, 24)
        y = y0 + top * ts
        x = x0 + dx * top * ts + r.uniform(1.0, 4.5) * np.sin(fq * y + ph) * ts
        z = z0 + dz * top * ts
        sx, sy, _ = dq_proj(np.stack([x, y, z], -1))
        cool = here * top / 100.0
        k = r.uniform(0.35, 1.25) * (1 - 0.65 * np.clip(cool, 0, 1)) * (1 - 0.5 * here)
        ws = (np.linspace(0.1, 1.0, len(sx)) ** 1.8 * k * 0.22).astype(F)
        if cool < 0.35:
            splat(hot, sx.astype(F), sy.astype(F), ws)
        else:
            splat(warm, sx.astype(F), sy.astype(F), ws)
    # embers floating high, out of focus, kept off the middle where the words go
    for _ in range(11):
        x = r.uniform(100, 800)
        y = r.uniform(430, 880)
        if 230 < x < 670:
            x = x - 230 if x < 450 else x + 230
        rr = r.uniform(1.4, 3.4)
        X0, X1, Y0_, Y1 = int(max(0, x - 12)), int(min(W, x + 13)), int(max(0, y - 12)), int(min(H, y + 13))
        yy, xx = np.mgrid[Y0_:Y1, X0:X1].astype(F)
        dd = np.hypot(xx - x, yy - y)
        soft[Y0_:Y1, X0:X1] += np.exp(-(dd / rr) ** 2) * r.uniform(0.15, 0.45) * (0.4 + 0.6 * (y - 430) / 450)
    return hot, warm, soft


def dq_smoke(seed):
    """Thin curls of warm smoke rising from the coals: a few streamlines that drift, sway and curl as they rise,
    spreading and thinning; drawn as soft lines."""
    r = rng(seed)
    acc = np.zeros((H, W), F)
    from designs_q import splat
    for _ in range(6):
        x, y, z = r.normal(0, 4.0), 23.5, r.normal(0, 3.0)
        ph, ph2 = r.uniform(0, 6.3), r.uniform(0, 6.3)
        drift = r.normal(-0.01, 0.03)
        pts = []
        for i in range(520):
            pts.append((x, y, z))
            rise = 0.16 + 0.10 * np.sin(i * 0.05 + ph)
            y += rise
            curl = 0.22 * np.sin(y * 0.16 + ph) + 0.16 * np.sin(y * 0.37 + ph2) * min(1.0, i / 200)
            x += drift + curl * 0.45
            z += 0.06 * np.cos(y * 0.13 + ph)
        P = np.array(pts, F)
        sx, sy, _ = dq_proj(P)
        t = np.arange(len(sx)) / len(sx)
        fade = sstep(0.0, 0.08, t) * (1 - t) ** 2.2
        splat(acc, sx.astype(F), sy.astype(F), (fade * 0.45).astype(F))
    return blur(acc, 1.8) * 0.45 + blur(acc, 4.5) * 1.0 + blur(acc, 11.0) * 1.0


def dq_dof(img, depth, focus=258.0, K=13.0):
    """Depth of field: each pixel blurred by its circle of confusion, blended between a few blurred copies."""
    coc = np.clip(K * np.abs(depth - focus) / np.maximum(depth, 1.0), 0, 7.0)
    levels = np.array([0.0, 1.0, 2.0, 3.5, 5.2, 7.0], F)
    stack = np.stack([img] + [np.dstack([blur(img[..., i], float(sg)) for i in range(3)]) for sg in levels[1:]], 0)
    pos = np.interp(coc, levels, np.arange(len(levels), dtype=F))
    i0 = np.clip(np.floor(pos).astype(np.int64), 0, len(levels) - 2)
    fr = (pos - i0)[..., None]
    yy, xx = np.mgrid[0:img.shape[0], 0:img.shape[1]]
    return stack[i0, yy, xx] * (1 - fr) + stack[i0 + 1, yy, xx] * fr


def dq_tone(img):
    """Linear light -> screen: a soft shoulder on the brightest channel that keeps each colour's hue, and the very
    brightest light bleached toward yellow-white the way fire burns out on film."""
    img = np.clip(img, 0, None)
    k = 0.72
    sh = lambda v: np.where(v < k, v, k + (1 - k) * (1 - np.exp(-(v - k) / (1 - k))))
    lum = img.max(-1)
    out = img * (sh(lum) / np.maximum(lum, 1e-6))[..., None]
    over = np.clip((lum - 1.2) / 7.0, 0, 1) ** 0.8
    out = out * (1 - over[..., None]) + sh(img) * over[..., None]
    return np.clip(out, 0, 1) ** (1 / 2.2)


def d_duff(seed=313):
    tick('start')
    co = dq_coals(seed + 1)
    Q, Wq, iso = dq_lights(co, DQ_NL, seed + 2)
    tick('coals')
    # the drums: two in front with their backs to the coals, one behind the bowl facing them
    dA = Drum((-33.0, 30.0), -44.0, 19.0, 25.0, 7.5, seed + 10, 'rg', tau=0.62, alb=0.12, lampk=0.10)
    dB = Drum((38.0, 34.0), 57.0, 17.0, 21.5, 7.0, seed + 11, 'gold', tau=0.62, alb=0.12, lampk=0.10)
    dC = Drum((16.0, -30.0), -36.0, 22.0, 24.0, 7.5, seed + 12, 'red', tau=0.40, alb=0.26, skin_col='#D9AE72')
    drums = [dA, dB, dC]
    amb = (LIN('#3A1A30') * 0.004).astype(F)
    for d in drums:
        d.maps(Q, Wq, iso, [x for x in drums if x is not d], amb)
    tick('drum maps')
    # the drums as soft lamps: the light through the front two heads glows out in front of them, their lit insides
    # and the lit face of the back one throw warm light about
    DQ_GLOWS.clear()
    for d in drums:
        m = d.rho < d.Ri
        area = np.pi * d.Ri ** 2
        if d is not dC:
            th = d.t[m]
            tint = np.stack([np.ones_like(th), 0.84 ** (th * 1.7), 0.52 ** (th * 2.0)], -1)
            Lt = (d.Eb[m] * tint * (d.tau * np.exp(-2.3 * (th - 1.0)))[:, None]).mean(0) / np.pi
            DQ_GLOWS.append(((d.c + d.n * 2.0).astype(F), d.n.astype(F), (Lt * area).astype(F)))
            DQ_GLOWS.append(((d.c - d.n * 2.0).astype(F), (-d.n).astype(F), (d.Eb[m].mean(0) * 0.5 / np.pi * area).astype(F)))
        else:
            DQ_GLOWS.append(((d.c + d.n * 2.0).astype(F), d.n.astype(F), (d.Ef[m].mean(0) * d.alb * LIN(d.skin_col) / np.pi * area).astype(F)))
    bg, depth = dq_background(seed + 3, Q, Wq, iso, drums)
    bg = dq_contact(bg, drums)
    tick('background')
    # the upper card: warm plum darkness, faintly lit from below
    X, Y = grid(H, W)
    plum = np.zeros((H, W, 3), F) + LIN('#5E2A5C') * 0.0150
    onwall = 1 - 0.78 * sstep(840, 1180, Y)
    glowy = np.exp(-(((X - 450) / 560) ** 2 + ((Y - 1180) / 430) ** 2))
    bg = bg + plum * ((0.12 + 0.88 * sstep(0, 950, Y) ** 1.3) * onwall)[..., None] + (glowy * 0.0045)[..., None] * LIN('#B04A3A')
    # the still life
    buf = Buf()
    for d in sorted(drums, key=lambda q: -np.linalg.norm(q.c - DQ_CAM)):
        dq_render_drum(buf, d, Q, Wq, iso, drums, co, amb)
    tick('drums')
    x0, x1, y0, y1 = dq_bbox([(x, y, z) for x in (-22, 22) for y in (0, 25.5) for z in (-22, 22)])
    Xs, Ys, sl = buf.window(x0, x1, y0, y1)
    t, col, _ = dq_brazier(Xs.ravel(), Ys.ravel(), co, drums, Q, Wq, iso, seed + 4)
    buf.put(sl, t, col)
    tick('brazier')
    dq_silk(buf, dC, Q, Wq, iso, [dA, dB], seed + 5)
    tick('silk')
    ocol, ocov = buf.resolve()
    img = bg.copy()
    # contact shade under everything that stands on the rug
    cshade = blur(ocov, 6.0)
    img[DQ_Y0:] = img[DQ_Y0:] * (1 - 0.35 * cshade * (1 - ocov))[..., None]
    img[DQ_Y0:] = img[DQ_Y0:] * (1 - ocov[..., None]) + ocol
    ss = buf.ss
    tmin = buf.t.reshape(buf.h // ss, ss, buf.w // ss, ss).min(axis=(1, 3))
    tfront = np.full((H, W), np.inf, F)
    tfront[DQ_Y0:] = tmin
    img = dq_floor2d(img, Q, Wq, iso, drums, seed + 6, tfront)
    tick('floor things')
    # depth of field, focused between the front drums and the brazier
    dep = depth.copy()
    dep[DQ_Y0:] = np.where(np.isfinite(tmin) & (ocov > 0.5), tmin, dep[DQ_Y0:])
    img = dq_dof(img, dep)
    # smoke, a warm haze over the coals, sparks
    sm = dq_smoke(seed + 7)
    cx, cy, _ = dq_proj(np.array([0, 22.0, 0], F))
    haze = np.exp(-(((X - cx) / 150) ** 2 + ((Y - cy + 40) / 170) ** 2))
    img = img + (haze * 0.018)[..., None] * np.array([1.0, 0.45, 0.14], F)
    lit_s = np.exp(-np.clip(cy - Y, 0, None) / 260.0)
    img = img + (sm * 0.115 * (0.10 + lit_s))[..., None] * np.array([1.0, 0.62, 0.40], F)
    hot, warm, soft = dq_sparks(seed + 8)
    sp_h = blur(hot, 0.55) * 1.7 + blur(hot, 2.2) * 0.55 + blur(hot, 8.0) * 0.30
    sp_w = blur(warm, 0.55) * 1.4 + blur(warm, 2.2) * 0.45 + blur(warm, 8.0) * 0.25
    img = img + (sp_h[..., None] * np.array([1.0, 0.70, 0.30], F) + sp_w[..., None] * np.array([1.0, 0.42, 0.10], F)) * 0.40
    img = img + (soft * 0.022)[..., None] * np.array([1.0, 0.50, 0.18], F)
    # bloom
    expo = 9.0
    img = img * expo
    hot = np.clip(img - 1.0, 0, None)
    img = img + np.dstack([blur(hot[..., i], 5) for i in range(3)]) * 0.22 + np.dstack([blur(hot[..., i], 26) for i in range(3)]) * 0.16
    img = dq_tone(img)
    tick('glow and tone')
    return finish(img, 0.22, 0.012, seed + 9)
