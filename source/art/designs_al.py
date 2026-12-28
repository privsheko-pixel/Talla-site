"""Invitation background, part AL: «حنّاء وكادي», a sun print of the Hejaz bridal plants (Saudi; katb, henna).

A cyanotype: the fragrant plants a bride in the Hejaz and the south is decked with, laid by hand straight on a sheet of
cream cotton watercolour paper brushed with the iron sensitiser and left in the sun, then washed. The open paper printed
a deep, slightly uneven Prussian blue; under the plants it stayed white. Where a thing lay flat against the paper its
edge is crisp and it prints clean paper white; thin petals and young leaves let some sun through and print a pale blue
with their veins showing bluer; whatever stood off the paper printed soft-edged and lighter, in its own penumbra. Up
the left side a slender branch of henna «حنّاء» rises from the corner and bends in over the top: pairs of small
opposite elliptical leaves at uneven spacing, some pressed over across the stem, tufts of little leaves on short shoots
in the axils, and at the tip an airy panicle of tiny four-petalled flowers with long stamens and round buds. Up the
right side a long strap of a kadi leaf «كادي» (Pandanus), keeled, finely veined and set with small forward-pointing
spines along its edges, rises and bends in over the top, its tip lifting off the paper; a henna branch climbs beside it
to a smaller upright panicle, and a second kadi leaf leans out past the coated paper and vanishes. A third kadi leaf
leans in low from the left corner. At the base, laid loosely: an open Taif rose «ورد طائفي» low left of centre (rings
of broad ruffled petals, the single layers blue, the overlaps and rolled rims paler, the raised heart of stamens
soft), a sprig of Arabian jasmine «فل» reaching over it with starry semi-double flowers and pointed buds, sweet basil
«ريحان» with thin cupped veined leaves and a spike of flowers in tiers, a rose bud with leafy sepals on a prickly stem
and a leaf of five toothed leaflets, and the kadi's flower: creamy boat-shaped bracts splaying from a stout axis, the
catkins of tiny flowers in their axils standing off the paper; another jasmine sprig and loose jasmine buds. The
middle stays open, deep blue, for the words. The emulsion was brushed on in long strokes back and forth, so a narrow
margin of the cream paper shows all round: clean rounded edges where the loaded brush came down, with a darker rim
where the wet edge dried, and dry streaks where it ran out; faint bands where strokes overlap, a few pinholes.

How it is drawn. Every flat organ (leaf, petal, bract, sepal) is a blade round a curved midrib: each pixel near it finds
its nearest point on the midrib's polyline, so it knows how far along the blade it is and how far off the midrib; the
outline is a width profile along it, less marginal teeth that rise slowly to a forward-pointing tip, antialiased from
the distance to it. The blade's absorbance (how much sun it stops, as minus the log of what it lets through) is thinned
along its veins (the midrib; pinnate veins curving toward the tip; or parallel veins, fanning in a petal) and thickened
at a rolled rim, with a little texture that follows the blade. Stems are round (thinner, so more see-through, at their
sides); buds and anthers are small lumps; henna flowers and buds are sprites stamped turned and scaled. Each thing also
has a height off the paper (a petal's tip on the paper, its base raised; a leaf's edges cupped up), and is added into
one of five absorbance maps by height, at twice the card's size (a height between two maps is shared). The sun through
each map, blurred by the penumbra of its height, multiplied over all of them, is the exposure. The blue builds up with
the exposure and saturates; how deep it can get follows the emulsion's thickness. That is drawn stroke by stroke: a
band with wavy long edges, a rounded start with a rim, and an end where the bristles (a noise across the brush) run dry
one by one and break into streaks; the thin emulsion clings to the tops of the paper's tooth, pools in its hollows and
is mottled as it was brushed. The colour is the paper seen through that much Prussian blue (Beer-Lambert, per channel),
the washed paper a hair cooler than the bare margin; then the paper's relief in light from the upper left, and grain.
The open middle is kept clear: leaves turn in toward their stem, shorten or drop where they would reach into it."""
import os
import numpy as np
import cv2
from PIL import Image, ImageDraw  # noqa: F401
from kit import *  # noqa: F401,F403
from kit import H, W, F, fbm, blur, grid, rng, hexc, finish
from lib import tile_fbm, norm01, normals, lambert

KD_SS = int(os.environ.get('KADI_SS', '2'))          # supersampling of the plants' layers (1 for a fast preview)
KD_SIG = (0.0, 1.0, 2.4, 4.5, 8.0)                   # blur (card px) of the shadow cast from each height off the paper
KD_NB = len(KD_SIG)
KD_K = 3.0                                           # how fast the blue builds up with the light it gets
KD_CLEAR = (166.0, 366.0, 734.0, 1074.0)             # the open middle kept for the words (x0, y0, x1, y1)


def kd_clear(*pts, pad=0.0):
    """True when none of the points (card px) falls in the open middle (grown by pad)."""
    x0, y0, x1, y1 = KD_CLEAR
    return not any(x0 - pad < p[0] < x1 + pad and y0 - pad < p[1] < y1 + pad for p in pts)


def kd_ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def kd_lin(h):
    return np.power(np.array(hexc(h), F) / 255.0, 2.2).astype(F)


_KD_NZ = []


def kd_tex(u, v):
    """Smooth tileable noise (0..1) at (u, v), one cell per unit."""
    if not _KD_NZ:
        z = tile_fbm(256, 8, 4, 77)
        _KD_NZ.append(((z - z.min()) / (z.max() - z.min())).astype(F))
    return cv2.remap(_KD_NZ[0], ((u * 32.0) % 256).astype(F), ((v * 32.0) % 256).astype(F), cv2.INTER_LINEAR,
                     borderMode=cv2.BORDER_WRAP)


def kd_n1(n, cells, seed, octaves=3, gain=0.5):
    """1D smooth noise (0..1) at n samples, `cells` cells across."""
    r = rng(seed)
    out = np.zeros(n, F)
    amp, norm, c = 1.0, 0.0, float(cells)
    for _ in range(octaves):
        k = int(np.ceil(c)) + 3
        g = r.random(k).astype(F)
        up = cv2.resize(g[None, :], (int(n * k / c), 1), interpolation=cv2.INTER_CUBIC)[0]
        off = int(n / c)
        out += amp * up[off:off + n]
        norm += amp
        amp *= gain
        c *= 2
    return out / norm


# ------------------------------------------------------------------ curves
def kd_spline(pts, step=2.0):
    """A Catmull-Rom curve through the points, resampled every `step` card px."""
    P = np.asarray(pts, np.float64)
    if len(P) > 2:
        Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
        out = []
        for i in range(len(P) - 1):
            p0, p1, p2, p3 = Q[i], Q[i + 1], Q[i + 2], Q[i + 3]
            n = max(4, int(np.hypot(*(p2 - p1)) / step * 2) + 1)
            t = np.linspace(0, 1, n, endpoint=False)[:, None]
            out.append(0.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                              + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
        out.append(P[-1:])
        P = np.vstack(out)
    seg = np.hypot(*(P[1:] - P[:-1]).T)
    cum = np.concatenate([[0.0], np.cumsum(seg)])
    n = max(2, int(np.ceil(cum[-1] / step)) + 1)
    s = np.linspace(0, cum[-1], n)
    return np.stack([np.interp(s, cum, P[:, 0]), np.interp(s, cum, P[:, 1])], 1)


def kd_len(P):
    return float(np.hypot(*(P[1:] - P[:-1]).T).sum())


def kd_at(P, s):
    """Point and unit tangent at arc length s along a curve."""
    seg = np.hypot(*(P[1:] - P[:-1]).T)
    cum = np.concatenate([[0.0], np.cumsum(seg)])
    s = float(np.clip(s, 0, cum[-1]))
    i = int(np.clip(np.searchsorted(cum, s) - 1, 0, len(P) - 2))
    f = (s - cum[i]) / max(seg[i], 1e-9)
    p = P[i] * (1 - f) + P[i + 1] * f
    u = P[min(i + 2, len(P) - 1)] - P[max(i - 1, 0)]
    return p, u / max(np.hypot(*u), 1e-9)


def kd_rot(v, a):
    c, s = np.cos(a), np.sin(a)
    return np.array([c * v[0] - s * v[1], s * v[0] + c * v[1]])


def kd_perp(v):
    return np.array([-v[1], v[0]])


def kd_dir(a):
    return np.array([np.cos(a), np.sin(a)])


def kd_frame(P, x0, y0, w, h, margin):
    """For every pixel of a box (layer pixels): the arc length s along the curve P (layer pixels) of the nearest point
    on it and the signed distance d from it (inf where farther than margin from the curve), and the curve's length."""
    S = np.zeros((h, w), F)
    D = np.full((h, w), np.inf, F)
    best = np.full((h, w), np.inf, F)
    seg = P[1:] - P[:-1]
    L = np.maximum(np.hypot(seg[:, 0], seg[:, 1]), 1e-9)
    cum = np.concatenate([[0.0], np.cumsum(L)])
    for i in range(len(seg)):
        ax, ay = P[i]
        bx, by = P[i + 1]
        i0, i1 = max(int(min(ay, by) - margin) - y0, 0), min(int(max(ay, by) + margin) + 2 - y0, h)
        j0, j1 = max(int(min(ax, bx) - margin) - x0, 0), min(int(max(ax, bx) + margin) + 2 - x0, w)
        if i1 <= i0 or j1 <= j0:
            continue
        ux, uy = seg[i] / L[i]
        yy = (np.arange(i0, i1, dtype=F) + (y0 + 0.5 - ay))[:, None]
        xx = (np.arange(j0, j1, dtype=F) + (x0 + 0.5 - ax))[None, :]
        tc = np.clip(xx * ux + yy * uy, 0, L[i])
        ex, ey = xx - tc * ux, yy - tc * uy
        d2 = ex * ex + ey * ey
        b = best[i0:i1, j0:j1]
        upd = d2 < b
        if not upd.any():
            continue
        b[upd] = d2[upd]
        S[i0:i1, j0:j1][upd] = (cum[i] + tc)[upd]
        sd = np.where(xx * (-uy) + yy * ux >= 0, 1.0, -1.0)
        D[i0:i1, j0:j1][upd] = (sd * np.sqrt(d2))[upd]
    return S, D, float(cum[-1])


# ------------------------------------------------------------------ what lies on the paper
class Layers:
    """What lies on the paper, sorted by how high it stands off it: for each height, the absorbance (minus the log of
    the share of sunlight let through) of the plant matter there, at ss times the card's size."""

    def __init__(self, h, w, ss):
        self.h, self.w, self.ss = h, w, ss
        self.A = np.zeros((KD_NB, h, w), F)

    def put(self, i, x0, y0, a):
        h, w = a.shape
        ys, xs = max(0, y0), max(0, x0)
        ye, xe = min(self.h, y0 + h), min(self.w, x0 + w)
        if ye > ys and xe > xs:
            self.A[i, ys:ye, xs:xe] += a[ys - y0:ye - y0, xs - x0:xe - x0]

    def add(self, x0, y0, a, lift):
        """Add absorbance a (a patch with its corner at x0, y0) standing lift (0..1, a number or a patch) off the
        paper; a lift between two heights is shared between them."""
        if np.ndim(lift) == 0:
            lv = float(np.clip(lift, 0, 1)) * (KD_NB - 1)
            i = min(int(lv), KD_NB - 2)
            f = lv - i
            if f < 0.999:
                self.put(i, x0, y0, a * (1 - f))
            if f > 0.001:
                self.put(i + 1, x0, y0, a * f)
            return
        lv = np.clip(np.broadcast_to(lift, a.shape), 0, 1) * (KD_NB - 1)
        for i in range(KD_NB):
            wi = np.clip(1 - np.abs(lv - i), 0, 1)
            if wi.max() > 0:
                self.put(i, x0, y0, a * wi)

    def stamp(self, spr, cx, cy, ang, sc=1.0, dl=0.0):
        """Add a sprite (a small Layers drawn round its middle) turned by ang and scaled by sc, its middle at the card
        point (cx, cy), raised by dl."""
        ss = self.ss
        n = int(np.ceil(max(spr.h, spr.w) * sc * 1.42)) + 4
        X, Y = cx * ss, cy * ss
        x0, y0 = int(np.floor(X - n / 2)), int(np.floor(Y - n / 2))
        c, s = np.cos(ang) * sc, np.sin(ang) * sc
        R = np.array([[c, -s], [s, c]])
        t = R @ (0.5 - np.array([spr.w / 2, spr.h / 2])) + np.array([X - x0, Y - y0]) - 0.5
        M = np.hstack([R, t[:, None]])
        for j in range(KD_NB):
            if not spr.used[j]:
                continue
            out = cv2.warpAffine(spr.A[j], M, (n, n), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT,
                                 borderValue=0)
            lv = float(np.clip(j + dl * (KD_NB - 1), 0, KD_NB - 1))
            i = min(int(lv), KD_NB - 2)
            f = lv - i
            self.put(i, x0, y0, out * (1 - f))
            if f > 0.001:
                self.put(i + 1, x0, y0, out * f)

    def seal(self):
        self.used = [bool(self.A[j].any()) for j in range(KD_NB)]
        return self

    def light(self):
        """The share of the sun that reached each card pixel: the shadow from each height blurred by its penumbra."""
        T = np.ones((H, W), F)
        for i, s in enumerate(KD_SIG):
            if not self.A[i].any():
                continue
            t = np.exp(-self.A[i])
            if self.ss != 1:
                t = cv2.resize(t, (W, H), interpolation=cv2.INTER_AREA)
            if s > 0:
                t = cv2.GaussianBlur(t, (0, 0), s)
            T *= t
        return T


def kd_box(lay, P, m):
    x0, y0 = max(int(np.floor(P[:, 0].min() - m)), 0), max(int(np.floor(P[:, 1].min() - m)), 0)
    x1, y1 = min(int(np.ceil(P[:, 0].max() + m)) + 1, lay.w), min(int(np.ceil(P[:, 1].max() + m)) + 1, lay.h)
    return x0, y0, x1, y1


def kd_blade(lay, mid, wid, prof=(0.8, 0.8), A=3.0, asym=0.0, teeth=None, midrib=None, pin=None, par=None,
             rim=None, tex=None, thick=0.15, notch=None, lift=0.0, seed=0):
    """A flat organ round a midrib (card px): a leaf, petal, bract or sepal. Its half width is wid times a profile
    along it (two exponents: the base and the tip; or a function of t in 0..1), less any teeth on the margin (period,
    depth, sharpness: rising slowly to a point toward the tip). Its absorbance A is thinned along the veins (they let
    more light through): the midrib (widths at the base and tip, strength), pinnate veins (pairs, slope, curve toward
    the tip, width, strength) or parallel ones (count, width, strength); thickened at a rolled rim (width, strength)
    and textured (amplitude, cell sizes along and across). lift: a number or a function of (t, distance from the
    midrib as a share of the half width)."""
    ss = lay.ss
    P = np.asarray(mid, np.float64) * ss
    Wd = wid * ss
    m = Wd * (1 + abs(asym)) + 3
    x0, y0, x1, y1 = kd_box(lay, P, m)
    if x1 <= x0 or y1 <= y0:
        return
    S, D, L = kd_frame(P, x0, y0, x1 - x0, y1 - y0, m)
    ok = np.isfinite(D)
    if not ok.any():
        return
    D = np.where(ok, D, 1e4).astype(F)
    t = (S / max(L, 1e-6)).astype(F)
    if callable(prof):
        f = prof(t)
    else:
        a_, b_ = prof
        tm = a_ / (a_ + b_)
        tt = np.clip(t, 1e-5, 1 - 1e-5)
        f = (tt / tm) ** a_ * ((1 - tt) / (1 - tm)) ** b_
    hw = (Wd * f * np.where(D >= 0, 1 + asym, 1 - asym)).astype(F)
    if teeth:
        per, dep, sh = teeth[:3]
        u = S / (per * ss) + np.where(D >= 0, 0.0, 0.47) + (seed % 13) * 0.077
        if len(teeth) > 3:
            u = u + teeth[3] * np.sin(S / (per * ss * 2.3) + seed)
        fr = u - np.floor(u)
        tooth = np.where(fr < 0.8, (fr / 0.8) ** sh, (1 - fr) / 0.2)
        hw = hw - dep * ss * (1 - tooth) * kd_ss(0.0, 0.1, t) * kd_ss(1.0, 0.9, t)
    ad = np.abs(D)
    cov = np.clip(hw - ad + 0.5, 0, 1)
    if notch:
        nd, nw = notch
        q = np.clip(1 - (ad / (nw * Wd)) ** 2, 0, 1)
        cov = cov * np.clip(L - nd * ss * q - S + 0.5, 0, 1)
    vn = np.clip(ad / np.maximum(hw, 0.5), 0, 1)
    a = A * (1 + thick * (1 - vn * vn))
    v = np.zeros_like(a)
    if midrib:
        w0, w1, k = midrib
        mw = np.maximum((w0 + (w1 - w0) * t) * ss * 0.5, 0.35)
        v = np.maximum(v, k * np.exp(-(ad / mw) ** 2))
    if pin:
        n, g1, g2, vw, k = pin
        q = ad / Wd
        sv = S - 0.06 * L - (g1 * ad + g2 * Wd * q * q)
        sp = 0.86 * L / n
        ph = sv / sp + np.where(D >= 0, 0.0, 0.5)
        kk = np.round(ph)
        dist = np.abs(ph - kk) * sp / np.sqrt(1 + (g1 + 2 * g2 * q) ** 2)
        vwp = vw * ss * (1 - 0.45 * vn)
        line = np.exp(-(dist / vwp) ** 2) * (kk >= 0) * (kk < n) * kd_ss(0.97, 0.6, vn) * kd_ss(0.5 * ss, 1.6 * ss, ad)
        v = np.maximum(v, k * line)
    if par:
        n, vw, k = par[:3]
        ph = vn * n
        if len(par) > 3:
            ph = ph + par[3] * (kd_tex(S / (7.0 * ss) + (seed % 23) * 0.41, vn * 1.5) - 0.5)
        sp = np.maximum(hw, 0.5) / n
        dist = np.abs(ph - np.round(ph)) * sp
        line = np.exp(-(dist / (vw * ss)) ** 2) * kd_ss(1.2 * vw * ss, 3.2 * vw * ss, sp) * kd_ss(1.0, 0.92, vn)
        v = np.maximum(v, k * line)
    a = a * (1 - v)
    if rim:
        rw, k = rim
        a = a + A * k * np.exp(-np.maximum(hw - ad, 0) / (rw * ss))
    if tex:
        amp, su, sv_ = tex
        nz = kd_tex(S / (su * ss) + (seed % 31) * 0.37, D / (sv_ * ss) + (seed % 17) * 0.29)
        a = a * (1 + amp * 2 * (nz - 0.5))
    lv = lift(t, vn) if callable(lift) else lift
    lay.add(x0, y0, (np.maximum(a, 0) * cov).astype(F), lv)


def kd_stem(lay, path, w0, w1=None, A=4.5, lift=0.1):
    """A round stem along a path (card px), tapering from w0 to w1 wide; thinner (more see-through) at its sides."""
    ss = lay.ss
    w1 = w0 if w1 is None else w1
    P = np.asarray(path, np.float64) * ss
    m = max(w0, w1) * ss * 0.5 + 2
    x0, y0, x1, y1 = kd_box(lay, P, m)
    if x1 <= x0 or y1 <= y0:
        return
    S, D, L = kd_frame(P, x0, y0, x1 - x0, y1 - y0, m)
    ok = np.isfinite(D)
    if not ok.any():
        return
    ad = np.where(ok, np.abs(D), 1e4)
    t = S / max(L, 1e-6)
    hw = (w0 + (w1 - w0) * t) * ss * 0.5
    cov = np.clip(hw - ad + 0.5, 0, 1)
    a = A * np.sqrt(np.clip(1 - (ad / (hw + 0.5)) ** 2, 0.05, 1))
    lv = lift(t) if callable(lift) else lift
    lay.add(x0, y0, (a * cov).astype(F), lv)


def kd_dot(lay, c, r0, A=4.0, lift=0.2, squash=1.0, ang=0.0):
    """A small round (or squashed) lump: a bud, an anther, the heart of a flower."""
    ss = lay.ss
    X, Y = c[0] * ss, c[1] * ss
    R = r0 * ss
    x0, y0 = int(np.floor(X - R - 2)), int(np.floor(Y - R - 2))
    n = int(np.ceil(2 * R + 5))
    yy, xx = np.mgrid[y0:y0 + n, x0:x0 + n].astype(F) + 0.5
    ca, sa = np.cos(ang), np.sin(ang)
    du, dv = (xx - X) * ca + (yy - Y) * sa, (-(xx - X) * sa + (yy - Y) * ca) / squash
    d = np.hypot(du, dv)
    cov = np.clip(R - d + 0.5, 0, 1)
    a = A * np.sqrt(np.clip(1 - (d / (R + 0.5)) ** 2, 0.05, 1))
    lay.add(x0, y0, (a * cov).astype(F), lift)


# ------------------------------------------------------------------ henna «حنّاء»
def kd_henna_flower(ss, seed):
    """A henna flower seen face on: four crinkled, clawed petals, the calyx's four lobes between them, eight long
    stamens in pairs and the ovary in the middle (a sprite)."""
    r = rng(seed)
    n = 24
    spr = Layers(n * ss, n * ss, ss)
    c = np.array([n / 2, n / 2])
    rot = r.uniform(0, np.pi / 2)
    for k in range(4):
        a = rot + k * np.pi / 2 + r.normal(0, 0.12)
        d = kd_dir(a)
        ln = r.uniform(4.8, 5.9)
        p0 = c + d * 0.9
        p1 = p0 + d * ln + kd_perp(d) * r.normal(0, 0.4)
        kd_blade(spr, kd_spline([p0, (p0 + p1) / 2, p1], 0.4), ln * 0.52, prof=(0.55, 0.42), A=r.uniform(1.45, 1.75),
                 teeth=(1.7, 0.45, 1.0), rim=(0.45, 0.55), par=(3, 0.28, 0.3), tex=(0.25, 1.4, 1.2),
                 lift=0.02, seed=seed + k)
        a2 = a + np.pi / 4 + r.normal(0, 0.08)
        d2 = kd_dir(a2)
        kd_blade(spr, [c + d2 * 0.6, c + d2 * 3.4], 1.15, prof=(0.3, 1.0), A=2.4, lift=0.02, seed=seed + 10 + k)
        for e in (-0.17, 0.17):
            d3 = kd_dir(a2 + e + r.normal(0, 0.06))
            ln3 = r.uniform(5.6, 7.4)
            end = c + d3 * ln3 + kd_perp(d3) * r.normal(0, 0.5)
            kd_stem(spr, kd_spline([c + d3 * 1.2, c + d3 * ln3 * 0.55, end], 0.4), 0.48, 0.4, A=2.6, lift=0.05)
            kd_dot(spr, end, 0.62, A=3.0, lift=0.05, squash=0.7, ang=a2)
    kd_dot(spr, c, 1.35, A=3.4, lift=0.04)
    return spr.seal()


def kd_henna_bud(ss, seed):
    r = rng(seed)
    n = 10
    spr = Layers(n * ss, n * ss, ss)
    kd_dot(spr, (n / 2, n / 2), r.uniform(1.7, 2.3), A=3.6, lift=0.04, squash=r.uniform(0.82, 1.0), ang=r.uniform(0, 3))
    return spr.seal()


def kd_panicle(lay, base, u, length, seed, spr, lift=0.22, bend=0.0, spread=1.0):
    """A henna panicle: a rachis with side branches, longest low down, forking into short pedicels that end in
    flowers and round buds."""
    r = rng(seed)
    fls, bds = spr
    nrm = kd_perp(u)
    R = kd_spline([base + u * length * f + nrm * bend * length * f * f for f in (0.0, 0.35, 0.7, 1.0)], 1.2)
    Lr = kd_len(R)
    kd_stem(lay, R, 1.5, 0.6, A=4.2, lift=lift)
    s = 5.0
    side = 1 if r.random() < 0.5 else -1

    def bloom(q, dd, small=1.0):
        if r.random() < 0.62:
            lay.stamp(fls[r.integers(len(fls))], q[0], q[1], r.uniform(0, 2 * np.pi), r.uniform(0.9, 1.12) * small,
                      dl=r.uniform(0.0, 0.06))
        else:
            q = q + dd * 1.2
            lay.stamp(bds[r.integers(len(bds))], q[0], q[1], r.uniform(0, 2 * np.pi), r.uniform(0.85, 1.15) * small,
                      dl=r.uniform(0.0, 0.05))

    while s < Lr - 5:
        f = s / Lr
        p, uu = kd_at(R, s)
        ln = (0.38 * length * (1 - f) ** 0.8 + 7) * r.uniform(0.75, 1.15) * spread
        d = kd_rot(uu, np.radians(r.uniform(38, 64)) * side)
        q1 = p + d * ln + uu * ln * 0.12
        while ln > 6 and not kd_clear(q1, p + d * ln * 0.5, pad=8):
            ln *= 0.8
            q1 = p + d * ln + uu * ln * 0.12
        if ln <= 6:
            side = -side
            s += r.uniform(7, 11) * (1 - 0.3 * f)
            continue
        lat = kd_spline([p, p + d * ln * 0.55 + uu * ln * 0.12, q1], 1.0)
        kd_stem(lay, lat, 0.95, 0.55, A=3.8, lift=lift + 0.04)
        ends = [(q1, kd_at(lat, kd_len(lat))[1])]
        Ll = kd_len(lat)
        sb = Ll * r.uniform(0.2, 0.4)
        while sb < Ll - 3:
            pp, u2 = kd_at(lat, sb)
            dd = kd_rot(u2, np.radians(r.uniform(35, 75)) * r.choice([-1, 1]))
            q2 = pp + dd * r.uniform(4, 8)
            if kd_clear(q2, pad=8):
                kd_stem(lay, [pp, q2], 0.6, 0.5, A=3.4, lift=lift + 0.05)
                ends.append((q2, dd))
            sb += r.uniform(5, 8)
        for q, dd in ends:
            bloom(q, dd)
        side = -side
        s += r.uniform(7, 11) * (1 - 0.3 * f)
    tip, ut = kd_at(R, Lr)
    for k in range(3):
        dd = kd_rot(ut, r.uniform(-0.9, 0.9))
        q = tip + dd * r.uniform(1, 6)
        if kd_clear(q, pad=8):
            bloom(q, dd, 0.9)


def kd_henna_leaf(lay, p, dv, ln, seed, lift, wf=0.19):
    """One small henna leaf on a very short stalk from p toward dv: elliptic, entire, a little curved."""
    r = rng(seed)
    b0 = p + dv * 1.8
    tip = b0 + dv * ln
    ctrl = (b0 + tip) / 2 + kd_perp(dv) * r.normal(0, 0.07) * ln
    kd_stem(lay, [p, b0 + dv * 1.5], 1.2, 1.0, A=4.0, lift=lift)
    kd_blade(lay, kd_spline([b0, ctrl, tip], 1.2), ln * wf * r.uniform(0.85, 1.12), prof=(0.85, 0.8),
             A=r.uniform(2.6, 3.3), asym=r.normal(0, 0.07), midrib=(1.2, 0.4, 0.45), pin=(5, 0.9, 0.5, 0.4, 0.3),
             thick=0.2, tex=(0.06, 8, 3), lift=lambda t, vn: lift + 0.05 * vn * vn + 0.1 * kd_ss(0.75, 1.0, t),
             seed=seed)


def kd_henna(lay, pts, seed, spr, leaf=48.0, w=(3.4, 1.3), gap=(46.0, 26.0), pan=180.0, pan_bend=0.0, lift=0.04,
             twigs=(), bare=0.0, drop=0.14, tuft=0.5, lean=0.0):
    """A slender henna branch: a stem with pairs of small opposite elliptical leaves at uneven spacing (some pressed
    over across the stem, a few fallen), tufts of little leaves on short shoots in many axils, side twigs from some,
    and a panicle at the tip. bare: the share of the stem at the base that has lost its leaves; lean: turns the
    leaves of one side more along the stem (-1..1)."""
    r = rng(seed)
    P = kd_spline(pts, 2.0)
    L = kd_len(P)
    kd_stem(lay, P, w[0], w[1], A=4.6, lift=lambda t: lift + 0.04 * t)
    s = max(gap[0] * 0.6, bare * L)
    k = 0
    while s < L - 12:
        f = s / L
        p, u = kd_at(P, s)
        size = leaf * (0.74 + 0.3 * np.sin(np.pi * min(1.0, 0.3 + 0.9 * f))) * r.uniform(0.82, 1.14)
        for sd in (1, -1):
            if r.random() < drop:
                continue
            if r.random() < 0.22:                       # pressed over across the stem
                ln, ang = size * r.uniform(0.55, 0.8), r.uniform(6, 22)
            else:
                ln, ang = size * r.uniform(0.86, 1.1), r.uniform(24, 68) - 14 * lean * sd
            b0 = p
            for _ in range(12):
                dv = kd_rot(u, np.radians(ang) * sd)
                b0 = p + dv * ((w[0] + (w[1] - w[0]) * f) * 0.5)
                if kd_clear(b0 + dv * ln, b0 + dv * ln * 0.5 + kd_perp(dv) * ln * 0.2,
                            b0 + dv * ln * 0.5 - kd_perp(dv) * ln * 0.2, pad=4):
                    break
                ang, ln = max(ang - 7, 4), ln * 0.93
            else:
                continue
            kd_henna_leaf(lay, b0, dv, ln, seed + 7 * k + sd, lift + (0.05 if ang < 22 else 0.0))
            if r.random() < tuft:                        # a short shoot in the axil with a tuft of little leaves
                da = kd_rot(u, np.radians(ang * r.uniform(0.35, 0.6)) * sd)
                sl = r.uniform(4, 12)
                q = b0 + da * sl
                lfs = [(kd_rot(da, np.radians(r.uniform(-55, 55))), size * r.uniform(0.36, 0.58))
                       for _ in range(r.integers(2, 5))]
                lfs = [(dm, lm) for dm, lm in lfs if kd_clear(q + dm * lm, pad=4)]
                if lfs and kd_clear(q, pad=2):
                    kd_stem(lay, [b0, q], 1.1, 0.9, A=4.0, lift=lift)
                    for m, (dm, lm) in enumerate(lfs):
                        kd_henna_leaf(lay, q, dm, lm, seed + 300 + 13 * k + 5 * m + sd, lift + 0.03, wf=0.21)
        for (tk, tsd, tl, tang, tpan) in twigs:
            if tk == k:
                d = kd_rot(u, np.radians(tang) * tsd)
                q1 = p + d * tl
                ctrl = p + d * tl * 0.5 + u * tl * 0.12 + kd_perp(d) * tsd * tl * 0.04
                kd_henna(lay, [p, ctrl, q1 + u * tl * 0.12], seed + 100 + k, spr, leaf=leaf * 0.8,
                         w=(1.8, 0.9), gap=(30.0, 20.0), pan=tpan, lift=lift + 0.02, drop=0.1, tuft=0.3)
        s += (gap[0] + (gap[1] - gap[0]) * f) * r.uniform(0.7, 1.3)
        k += 1
    if pan:
        tip, ut = kd_at(P, L)
        kd_panicle(lay, tip, ut, pan, seed + 50, spr, lift=lift + 0.06, bend=pan_bend)


# ------------------------------------------------------------------ kadi «كادي» (Pandanus)
def kd_kadi_leaf(lay, pts, wid, seed, lift=0.04, curl=0.3):
    """A long strap of a kadi leaf: nearly even in width, tapering over its last third to a fine point, its edges set
    with small forward-pointing spines, a keel down the middle and fine parallel veins; thick, so it prints nearly
    white. The tip curls up off the paper."""
    P = kd_spline(pts, 3.0)

    def prof(t):
        t = np.clip(t, 0, 1)
        return (1 - t ** 3.6) ** 1.5 * (0.8 + 0.2 * kd_ss(0.0, 0.06, t))

    kd_blade(lay, P, wid, prof, A=4.0, teeth=(9.5, 1.7, 2.2, 0.25), midrib=(2.2, 0.8, 0.55), par=(6, 0.4, 0.2),
             thick=0.12, tex=(0.05, 14, 4), lift=lambda t, vn: lift + curl * kd_ss(0.8, 1.0, t) + 0.05 * vn * vn,
             seed=seed)


def kd_kadi_flower(lay, base, ang, size, seed, spr=None):
    """The kadi's flower: a stout axis with creamy, boat-shaped bracts (long, pointed, papery, see-through with
    parallel veins) splaying out from it alternately, the lowest the longest, and the catkin-like spikes of tiny
    flowers in their axils."""
    r = rng(seed)
    u = kd_dir(ang)
    n = kd_perp(u)
    axis = kd_spline([base, base + u * size * 0.45 + n * size * 0.03, base + u * size * 0.82], 2.0)
    La = kd_len(axis)
    kd_stem(lay, axis, 8.0, 3.6, A=4.6, lift=0.16)
    nb = 7
    for k in range(nb):
        f = 0.05 + 0.88 * k / (nb - 1)
        p, uu = kd_at(axis, f * La)
        sd = 1 if k % 2 == 0 else -1
        bl = size * (1.0 - 0.5 * f) * r.uniform(0.9, 1.06)
        d = kd_rot(uu, np.radians(r.uniform(14, 28) + 12 * (1 - f)) * sd)
        tip = p + d * bl + kd_perp(d) * sd * bl * r.uniform(0.04, 0.12)
        ctrl = p + d * bl * 0.5 + kd_perp(d) * sd * bl * 0.02
        kd_blade(lay, kd_spline([p, ctrl, tip], 2.0), bl * r.uniform(0.105, 0.125), prof=(0.5, 1.5),
                 A=r.uniform(1.8, 2.1), par=(7, 0.38, 0.32), rim=(1.2, 0.35), tex=(0.1, 10, 3), thick=0.1,
                 lift=lambda t, vn: 0.12 + 0.24 * t + 0.08 * vn * vn, seed=seed + k)
        if k < nb - 1 and r.random() < 0.85:
            dc = kd_rot(uu, np.radians(r.uniform(4, 12)) * sd)
            cl = size * r.uniform(0.2, 0.3)
            q0 = p + dc * 6
            kd_blade(lay, kd_spline([q0, q0 + dc * cl * 0.5 + kd_perp(dc) * sd * 2, q0 + dc * cl], 1.5),
                     r.uniform(5.5, 6.8), prof=(0.35, 0.35), A=3.6, teeth=(2.6, 1.3, 1.0), tex=(0.35, 2.0, 2.0),
                     thick=0.4, lift=0.62, seed=seed + 40 + k)


# ------------------------------------------------------------------ Arabian jasmine «فل»
def kd_jflower(lay, c, R, seed, lift=0.06):
    """An open Arabian jasmine flower, semi-double: six to eight oblong petals with rounded tips, a few shorter ones
    between them, and the mouth of the tube in the middle."""
    r = rng(seed)
    rot = r.uniform(0, 2 * np.pi)
    for ring, (nn, ln, wd, A) in enumerate(((r.integers(6, 9), 1.0, 0.21, 1.9), (r.integers(4, 6), 0.66, 0.19, 1.7))):
        a0 = rot + (np.pi / nn if ring else 0.0)
        for k in range(nn):
            a = a0 + 2 * np.pi * k / nn + r.normal(0, 0.07)
            d = kd_dir(a)
            L_ = R * ln * r.uniform(0.9, 1.06)
            p0 = c + d * R * 0.14
            p1 = p0 + d * L_
            ctrl = (p0 + p1) / 2 + kd_perp(d) * r.normal(0, 0.07) * L_
            kd_blade(lay, kd_spline([p0, ctrl, p1], 0.8), L_ * wd / ln * r.uniform(0.92, 1.08), prof=(0.62, 0.36),
                     A=A * r.uniform(0.9, 1.1), par=(3, 0.32, 0.24), rim=(0.7, 0.3), tex=(0.12, 4, 2), thick=0.08,
                     lift=lambda t, vn, lr=lift + 0.05 * ring: lr + 0.07 * (1 - t), seed=seed + 11 * ring + k)
    kd_dot(lay, c, R * 0.13, A=4.2, lift=lift + 0.2)


def kd_jbud(lay, base, d, ln, seed, lift=0.08):
    """A jasmine bud: a long, pointed, rounded-based bud on the thin lobes of its calyx."""
    r = rng(seed)
    tip = base + d * ln
    kd_blade(lay, kd_spline([base, base + d * ln * 0.5 + kd_perp(d) * r.normal(0, 0.05) * ln, tip], 0.8), ln * 0.19,
             prof=(0.55, 1.2), A=3.6, thick=0.45, par=(2, 0.3, 0.12), lift=lift, seed=seed)
    for k in range(5):
        dd = kd_rot(d, np.radians(r.uniform(-60, 60)))
        e = base + dd * r.uniform(3.5, 5.5)
        kd_stem(lay, [base - d * 0.5, e], 0.7, 0.4, A=2.6, lift=lift + 0.1)


def kd_jasmine(lay, pts, seed, leaves=2, flowers=2, buds=3, leaf=56.0, fr=24.0, lift=0.06):
    """A short sprig of Arabian jasmine: pairs of glossy ovate leaves and a little cluster of flowers and buds."""
    r = rng(seed)
    P = kd_spline(pts, 1.5)
    L = kd_len(P)
    kd_stem(lay, P, 2.0, 1.1, A=4.4, lift=lift + 0.04)
    for i in range(leaves):
        s = L * (0.2 + 0.55 * i / max(leaves - 1, 1)) if leaves > 1 else L * 0.4
        p, u = kd_at(P, s)
        for sd in (1, -1):
            dv = kd_rot(u, np.radians(r.uniform(40, 64)) * sd)
            ln = leaf * r.uniform(0.85, 1.08) * (1 - 0.18 * i / max(leaves, 1))
            b0 = p + dv * 4.0
            tip = b0 + dv * ln
            ctrl = (b0 + tip) / 2 + kd_perp(dv) * (r.normal(0, 0.05) * ln + 0.05 * ln * sd)
            kd_stem(lay, [p, b0 + dv * 2], 1.3, 1.1, A=4.0, lift=lift)
            kd_blade(lay, kd_spline([b0, ctrl, tip], 1.2), ln * 0.29, prof=(0.48, 0.95), A=r.uniform(2.6, 3.0),
                     asym=r.normal(0, 0.05), midrib=(1.5, 0.5, 0.45), pin=(5, 0.7, 0.9, 0.42, 0.32), thick=0.15,
                     lift=lambda t, vn: lift + 0.1 * vn ** 3 + 0.08 * kd_ss(0.8, 1.0, t), seed=seed + 5 * i + sd)
    tip, u = kd_at(P, L)
    m = flowers + buds
    angs = np.linspace(-62, 62, m) + r.normal(0, 7, m)
    order = r.permutation(m)
    for j in range(m):
        d = kd_rot(u, np.radians(angs[j]))
        pl = r.uniform(5, 15)
        q = tip + d * pl
        kd_stem(lay, [tip, tip + d * pl * 0.5 + kd_perp(d) * r.normal(0, 1.2), q], 1.0, 0.8, A=4.0, lift=lift + 0.04)
        if order[j] < flowers:
            kd_jflower(lay, q + d * fr * 0.15, fr * r.uniform(0.9, 1.08), seed + 30 + j, lift=lift)
        else:
            kd_jbud(lay, q, d, r.uniform(13, 18), seed + 30 + j, lift=lift + 0.02)


# ------------------------------------------------------------------ sweet basil «ريحان»
def kd_basil(lay, pts, seed, pairs=3, leaf=64.0, spike=80.0, lift=0.06):
    """A sprig of sweet basil: a square stem with opposite ovate leaves on stalks (thin, cupped, finely toothed and
    clearly veined), little leaves in the axils, and a spike of flowers in tiers at the top."""
    r = rng(seed)
    P = kd_spline(pts, 1.5)
    L = kd_len(P)
    kd_stem(lay, P, 2.6, 1.6, A=4.4, lift=lift + 0.04)
    for i in range(pairs):
        s = L * (0.14 + 0.72 * i / max(pairs - 1, 1))
        p, u = kd_at(P, s)
        for sd in (1, -1):
            dv = kd_rot(u, np.radians(r.uniform(44, 70)) * sd)
            ln = leaf * r.uniform(0.88, 1.08) * (1 - 0.22 * i / max(pairs, 1))
            pet = ln * r.uniform(0.14, 0.2)
            b0 = p + dv * pet
            kd_stem(lay, kd_spline([p, p + dv * pet * 0.5 + kd_perp(dv) * sd * 1.2, b0], 1.0), 1.5, 1.2, A=4.0,
                    lift=lift)
            tip = b0 + dv * ln
            ctrl = (b0 + tip) / 2 + kd_perp(dv) * (r.normal(0, 0.05) * ln + 0.04 * ln * sd)
            kd_blade(lay, kd_spline([b0, ctrl, tip], 1.2), ln * 0.31, prof=(0.55, 0.85), A=r.uniform(1.8, 2.1),
                     asym=r.normal(0, 0.05), teeth=(8.5, 1.1, 1.0), midrib=(1.6, 0.5, 0.5),
                     pin=(6, 0.75, 0.7, 0.45, 0.45), thick=0.1, tex=(0.08, 6, 4),
                     lift=lambda t, vn: lift + 0.24 * vn ** 2 + 0.06 * (1 - t), seed=seed + 5 * i + sd)
            if i > 0:
                dl_ = kd_rot(u, np.radians(r.uniform(18, 32)) * sd)
                sl = ln * r.uniform(0.22, 0.3)
                q0 = p + dl_ * 2.5
                kd_blade(lay, kd_spline([q0, q0 + dl_ * sl], 1.0), sl * 0.3, prof=(0.55, 0.85), A=2.0,
                         midrib=(0.8, 0.4, 0.4), lift=lift + 0.1, seed=seed + 60 + 5 * i + sd)
    tip, u = kd_at(P, L)
    R = kd_spline([tip, tip + u * spike * 0.5 + kd_perp(u) * r.normal(0, 3), tip + u * spike], 1.2)
    Lr = kd_len(R)
    kd_stem(lay, R, 1.7, 0.8, A=4.0, lift=lift + 0.06)
    s = 4.0
    while s < Lr - 2:
        f = s / Lr
        p, uu = kd_at(R, s)
        for sd in (1, -1):
            db = kd_rot(uu, np.radians(r.uniform(60, 80)) * sd)
            kd_blade(lay, [p + db * 1.0, p + db * (7.0 - 3.0 * f)], 2.2 - 0.8 * f, prof=(0.5, 0.8), A=2.2,
                     lift=lift + 0.1, seed=seed + 200 + int(s))
            if f < 0.8:
                for e in range(2):
                    dfl = kd_rot(uu, np.radians(r.uniform(22, 50) + 20 * e) * sd)
                    q0 = p + dfl * 2.0
                    kd_blade(lay, [q0, q0 + dfl * 4.2], 1.6, prof=(0.6, 0.6), A=2.8, lift=lift + 0.14,
                             seed=seed + 300 + int(s) + e)
                    q1 = q0 + dfl * 3.6
                    for lo in (-0.6, 0.0, 0.55):
                        d2 = kd_rot(dfl, lo + r.normal(0, 0.1))
                        kd_blade(lay, [q1, q1 + d2 * r.uniform(4.0, 5.5)], 1.6, prof=(0.5, 0.45), A=1.5,
                                 lift=lift + 0.18, seed=seed + 400 + int(s) + e)
            else:
                kd_dot(lay, p + db * 2.0, 1.6, A=3.2, lift=lift + 0.16)
        s += 13.0 * (1 - 0.45 * f) * r.uniform(0.9, 1.1)


# ------------------------------------------------------------------ Taif rose «ورد طائفي»
def kd_petal_prof(t):
    t = np.clip(t, 1e-5, 1 - 1e-5)
    return (t / 0.68) ** 0.85 * ((1 - t) / 0.32) ** 0.36 * (1 - 0.0 * t)


def kd_rose(lay, c, R, seed):
    """An open Taif rose laid on its face: six rings of thin, broad, ruffled petals, the inner ones smaller and more
    cupped, overlapping round the heart (single layers print a soft blue, rolled rims and overlaps paler), fine
    branching veins fanning from each petal's base, and a ring of stamens round the heart."""
    r = rng(seed)
    # (count, length, half width, offset from the heart, absorbance, lift at the base and at the rim, bend)
    rings = ((7, 1.00, 0.46, 0.14, 0.95, 0.14, 0.02, 0.05), (8, 0.86, 0.40, 0.12, 0.95, 0.17, 0.04, 0.07),
             (8, 0.70, 0.34, 0.10, 1.0, 0.2, 0.07, 0.1), (9, 0.55, 0.28, 0.08, 1.0, 0.23, 0.1, 0.14),
             (9, 0.41, 0.22, 0.06, 1.05, 0.26, 0.13, 0.18), (8, 0.28, 0.16, 0.04, 1.1, 0.3, 0.18, 0.22))
    for ri, (n, ln, wd, off, A, lb, lt, bd) in enumerate(rings):
        a0 = r.uniform(0, 2 * np.pi)
        for k in range(n):
            a = a0 + 2 * np.pi * k / n + r.normal(0, 0.16)
            d = kd_dir(a)
            L_ = R * ln * r.uniform(0.86, 1.1)
            p0 = c + d * R * off
            p1 = p0 + d * L_ + kd_perp(d) * r.choice([-1, 1]) * bd * L_
            ctrl = (p0 + p1) / 2 + kd_perp(d) * r.normal(0, 0.06) * L_
            kd_blade(lay, kd_spline([p0, ctrl, p1], 1.0), R * wd * r.uniform(0.9, 1.1), prof=kd_petal_prof,
                     A=A * r.uniform(0.9, 1.1), teeth=(R * 0.15, R * 0.016, 1.0, 0.3), par=(8, 0.22, 0.17, 0.9),
                     rim=(1.0, 0.4), tex=(0.16, 7, 3), thick=0.04, asym=r.normal(0, 0.08),
                     notch=(R * 0.04, 0.3) if r.random() < 0.5 else None,
                     lift=lambda t, vn, lb=lb, lt=lt: lb + (lt - lb) * t + 0.04 * vn * vn, seed=seed + 20 * ri + k)
    for k in range(36):
        d = kd_dir(r.uniform(0, 2 * np.pi))
        q0 = c + d * R * 0.05
        q1 = c + d * R * r.uniform(0.12, 0.2)
        kd_stem(lay, [q0, q1], 0.7, 0.5, A=2.6, lift=0.34)
        kd_dot(lay, q1, 0.95, A=3.0, lift=0.34)
    kd_dot(lay, c, R * 0.07, A=4.0, lift=0.4)


def kd_rose_bud(lay, base, d, ln, seed, lift=0.14):
    """A Taif rose bud: two outer petals furled round it from either side, crossing at the point, an inner one
    showing between them (single layers print a pale blue, the overlaps white), the narrow sepals with small leafy
    lobes curling away, and the hip below."""
    r = rng(seed)
    n = kd_perp(d)
    for k, (sd, wd, A) in enumerate(((1, 0.24, 1.9), (-1, 0.23, 1.9), (0, 0.17, 1.7))):
        p0 = base + n * sd * ln * 0.06
        tip = base + d * ln * (1.0 if sd == 0 else 0.93) - n * sd * ln * 0.1
        ctrl = base + d * ln * 0.42 + n * sd * ln * 0.11
        kd_blade(lay, kd_spline([p0, ctrl, tip], 1.0), ln * wd, prof=(0.75, 0.95), A=A * r.uniform(0.92, 1.08),
                 rim=(1.0, 0.35), par=(4, 0.3, 0.12, 0.6), tex=(0.1, 6, 3), thick=0.1,
                 lift=lambda t, vn: lift + 0.06 * vn, seed=seed + k)
    for k in range(5):
        a = np.radians(-84 + 42 * k + r.normal(0, 7))
        ds = kd_rot(d, a)
        sl = ln * r.uniform(0.45, 0.66)
        sd = 1.0 if a >= 0 else -1.0
        q0 = base + ds * 2.0
        q1 = base + ds * sl + kd_perp(ds) * sd * sl * 0.3
        mid = kd_spline([q0, base + ds * sl * 0.5 + kd_perp(ds) * sd * sl * 0.07, q1], 1.0)
        kd_blade(lay, mid, 2.0, prof=(0.35, 1.0), A=2.6, midrib=(0.8, 0.4, 0.3), lift=lift - 0.06, seed=seed + 5 + k)
        for f, e in ((0.42, 1), (0.62, -1)):
            p, uu = kd_at(mid, kd_len(mid) * f)
            dl_ = kd_rot(uu, np.radians(48) * e)
            kd_blade(lay, [p, p + dl_ * r.uniform(4.0, 6.0)], 1.3, prof=(0.4, 0.9), A=2.4, lift=lift - 0.04,
                     seed=seed + 30 + 2 * k + (e > 0))
    kd_blade(lay, [base - d * ln * 0.24, base + d * 3], ln * 0.11, prof=(0.6, 0.5), A=4.0, lift=lift - 0.06,
             seed=seed + 20)


def kd_rose_leaf(lay, base, d, ln, seed, lift=0.05):
    """A rose leaf: a stalk with two pairs of toothed ovate leaflets and one at the end."""
    r = rng(seed)
    end = base + d * ln
    kd_stem(lay, kd_spline([base, base + d * ln * 0.5 + kd_perp(d) * ln * 0.04, end], 1.0), 1.4, 0.8, A=4.0,
            lift=lift)
    spots = [(0.38, 1, 0.34), (0.38, -1, 0.34), (0.72, 1, 0.38), (0.72, -1, 0.38), (1.0, 0, 0.44)]
    for k, (f, sd, sz) in enumerate(spots):
        p = base + d * ln * f
        dl_ = d if sd == 0 else kd_rot(d, np.radians(r.uniform(52, 68)) * sd)
        L_ = ln * sz * r.uniform(0.9, 1.1)
        q0 = p + dl_ * 1.5
        q1 = q0 + dl_ * L_
        kd_blade(lay, kd_spline([q0, (q0 + q1) / 2 + kd_perp(dl_) * r.normal(0, 0.04) * L_, q1], 1.0), L_ * 0.3,
                 prof=(0.55, 0.8), A=r.uniform(2.3, 2.6), teeth=(3.6, 0.8, 1.8), midrib=(1.0, 0.4, 0.45),
                 pin=(6, 0.8, 0.6, 0.32, 0.32), asym=r.normal(0, 0.05),
                 lift=lambda t, vn: lift + 0.06 * vn ** 2, seed=seed + k)


def kd_rose_stem(lay, pts, w0, w1, seed, lift=0.08):
    """A rose stem with a few hooked prickles."""
    r = rng(seed)
    P = kd_spline(pts, 2.0)
    L = kd_len(P)
    kd_stem(lay, P, w0, w1, A=4.6, lift=lift)
    s = r.uniform(10, 20)
    sd = 1
    while s < L - 12:
        p, u = kd_at(P, s)
        wv = (w0 + (w1 - w0) * s / L) * 0.5
        dp = kd_rot(-u, np.radians(r.uniform(55, 75)) * sd)
        q0 = p + kd_perp(u) * sd * (wv - 0.8)
        kd_blade(lay, kd_spline([q0, q0 + dp * 3.5 + kd_perp(dp) * sd * 0.6, q0 + dp * 6.5], 0.5),
                 2.2, prof=(0.06, 1.5), A=4.2, lift=lift, seed=seed + int(s))
        sd = -sd
        s += r.uniform(16, 30)


# ------------------------------------------------------------------ the arrangement
def kd_scene(lay, seed):
    ss = lay.ss
    spr = ([kd_henna_flower(ss, seed + 1000 + i) for i in range(8)],
           [kd_henna_bud(ss, seed + 1100 + i) for i in range(4)])
    # ---- the left: a tall henna branch hugging the edge and bending in over the top, a kadi leaf leaning in low
    kd_henna(lay, [(146, 1610), (134, 1400), (124, 1150), (118, 900), (120, 700), (134, 530), (166, 414), (216, 336),
                   (276, 286), (344, 258)], seed + 5, spr, leaf=48.0, pan=180.0, pan_bend=0.1, bare=0.04,
             twigs=((1, -1, 70, 44, 0.0), (3, -1, 60, 40, 0.0)))
    kd_kadi_leaf(lay, [(92, 1650), (126, 1460), (172, 1310), (226, 1200), (272, 1128)], 26.0, seed + 4)
    # ---- the right: a tall kadi leaf bending in over the top, a henna branch up the edge, one kadi leaf bending out
    kd_kadi_leaf(lay, [(816, 1650), (792, 1420), (772, 1200), (764, 960), (766, 760), (770, 600), (756, 470),
                       (718, 372), (664, 318), (606, 296)], 27.0, seed + 1, curl=0.16)
    kd_henna(lay, [(798, 1610), (792, 1400), (788, 1150), (786, 900), (784, 700), (778, 560), (762, 450), (740, 390)],
             seed + 6, spr, leaf=44.0, gap=(64.0, 40.0), pan=140.0, pan_bend=0.12, bare=0.05, tuft=0.25, drop=0.22,
             twigs=((2, -1, 80, 44, 64.0),))
    kd_kadi_leaf(lay, [(866, 1650), (834, 1450), (814, 1260), (806, 1090), (814, 930), (846, 800)], 22.0, seed + 2,
                 curl=0.15)
    # ---- the base, one gathering: jasmine, the Taif rose, basil, a rose bud and its leaf, the kadi's flower
    kd_jasmine(lay, [(108, 1546), (178, 1424), (250, 1334)], seed + 12, leaves=2, flowers=3, buds=4)
    kd_rose(lay, np.array([324.0, 1398.0]), 80.0, seed + 11)
    kd_basil(lay, [(488, 1650), (476, 1480), (454, 1360), (434, 1280)], seed + 14, pairs=3, leaf=62.0, spike=84.0)
    kd_rose_stem(lay, [(550, 1650), (542, 1500), (550, 1390), (564, 1318)], 3.4, 2.8, seed + 8)
    kd_rose_leaf(lay, np.array([542.0, 1482.0]), kd_dir(np.radians(-152)), 88.0, seed + 10)
    kd_rose_bud(lay, np.array([564.0, 1318.0]), kd_dir(np.radians(-72)), 68.0, seed + 9)
    kd_kadi_flower(lay, np.array([704.0, 1606.0]), np.radians(-112), 272.0, seed + 7)
    kd_jasmine(lay, [(612, 1612), (640, 1520), (652, 1456)], seed + 13, leaves=1, flowers=1, buds=2, leaf=46.0)
    r = rng(seed + 15)
    for (x, y) in ((392, 1262), (232, 1528), (508, 1226), (618, 1262), (188, 1262), (414, 1508)):
        kd_jbud(lay, np.array([x, y], float), kd_dir(r.uniform(0, 2 * np.pi)), r.uniform(14, 18), seed + 200 + x)


# ------------------------------------------------------------------ the emulsion, brushed on by hand
def kd_coat(seed):
    """The sensitiser brushed on in long horizontal strokes, back and forth: its thickness (0 on the bare paper, about 1
    in a stroke, a little more where two overlap) and the darker rim it leaves where a wet edge dried."""
    r = rng(seed)
    xs = np.arange(W, dtype=F) + 0.5
    coat = np.zeros((H, W), F)
    ovl = np.zeros((H, W), F)
    rim = np.zeros((H, W), F)
    top, bot, n = 64.0, 1536.0, 9
    pitch = (bot - top) / n
    hh = pitch / 2 + 11.0
    NV = 2048
    vv = np.linspace(-1.4, 1.4, NV).astype(F)
    for k in range(n):
        yc0 = top + (k + 0.5) * pitch + r.normal(0, 2.5)
        tilt = r.normal(0, 0.005)
        dirn = 1 if k % 2 == 0 else -1
        a = r.uniform(91, 101) if dirn > 0 else r.uniform(799, 809)
        b = r.uniform(798, 806) if dirn > 0 else r.uniform(94, 102)
        Ls = abs(b - a)
        y0, y1 = max(int(yc0 - hh - 8), 0), min(int(yc0 + hh + 9), H)
        ys = (np.arange(y0, y1, dtype=F) + 0.5)[:, None]
        sk = seed + 37 * k
        yc = yc0 + tilt * (xs - 450) + (kd_n1(W, 3, sk + 1) - 0.5) * 5.0
        v = (ys - yc[None, :]) / hh
        u = (xs[None, :] - a) * dirn
        q = 0.6 * kd_n1(NV, 3, sk + 2) + 0.3 * kd_n1(NV, 18, sk + 3, 2) + 0.1 * kd_n1(NV, 90, sk + 9, 2)
        fl = 5 + 26 * kd_n1(NV, 24, sk + 4, 2) ** 2
        st = kd_n1(NV, 120, sk + 5, 2)
        sb = (kd_n1(NV, 5, sk + 6, 2) - 0.5) * 2.0
        qv, flv, stv, sbv = (np.interp(v, vv, z).astype(F) for z in (q, fl, st, sb))
        ue = Ls - 42 * qv ** 1.3
        us = 4.0 * v * v + 2.0 * sbv
        c_start = np.clip(u - us + 0.5, 0, 1)
        dry = kd_ss(ue - 22, ue + flv, u)
        brk = cv2.resize(fbm(max(8, y1 - y0), 90, 60, 2, sk + 10), (W, y1 - y0), interpolation=cv2.INTER_CUBIC)
        bri = np.clip((stv - 0.5) * 2.6 + 0.5, 0, 1) * 0.75 + 0.25 * brk
        keep = np.clip((bri - 1.05 * dry + 0.32) * 3.5, 0, 1)
        c_end = keep * (1 - 0.55 * dry) * (1 - kd_ss(ue + 0.5 * flv, ue + 1.2 * flv + 3, u))
        en = (kd_n1(W, 9, sk + 7) - 0.5) * 3.0 + (kd_n1(W, 160, sk + 8, 2) - 0.5) * 1.6
        dtb = (1 - np.abs(v)) * hh + en[None, :]
        c_tb = np.clip(dtb + 0.5, 0, 1)
        th = c_start * c_end * c_tb * (1 + 0.05 * (stv - 0.5))
        sl = coat[y0:y1]
        ovl[y0:y1] += np.minimum(sl, th)
        coat[y0:y1] = np.maximum(sl, th)
        rm = np.exp(-np.maximum(u - us, 0) / 2.5) * c_tb * (1 - dry)
        if k == 0:
            rm = np.maximum(rm, np.exp(-np.maximum(dtb, 0) / 2.5) * (v < 0))
        if k == n - 1:
            rm = np.maximum(rm, np.exp(-np.maximum(dtb, 0) / 2.5) * (v > 0))
        rim[y0:y1] = np.maximum(rim[y0:y1], rm * th)
    coat = coat + 0.05 * blur(ovl, 6.0)
    return coat, rim


# ------------------------------------------------------------------ developing the print
KD_PAPER = 'F2EBDC'      # the cream cotton paper
KD_WASH = 'EEEDE5'       # the paper where the emulsion was washed out, a hair cooler
KD_DEEP = '173B74'       # the open paper fully printed


def kd_develop(T, coat, rim, seed):
    r = rng(seed)
    tooth = norm01(0.6 * fbm(H, W, 230, 3, seed + 1) + 0.4 * fbm(H, W, 600, 2, seed + 2))
    # dry brush: where the emulsion is thin it clings to the tops of the paper's tooth
    c = np.clip(coat + 3.2 * (tooth - 0.5) * coat * np.clip(1 - coat, 0, 1), 0, None)
    # pinholes in the emulsion, and a few drops flicked onto the bare paper
    pin = np.zeros((H, W), F)
    for _ in range(46):
        x, y = r.uniform(110, 790), r.uniform(80, 1520)
        rr = r.uniform(0.5, 1.5)
        x0, y0 = int(x - 4), int(y - 4)
        yy, xx = np.mgrid[y0:y0 + 9, x0:x0 + 9].astype(F) + 0.5
        disc = np.clip(rr - np.hypot(xx - x, yy - y) + 0.5, 0, 1)
        pin[y0:y0 + 9, x0:x0 + 9] = np.maximum(pin[y0:y0 + 9, x0:x0 + 9], disc)
    c = c * (1 - 0.7 * pin)
    # the depth of blue the emulsion can reach: its thickness, pooled in the hollows, uneven as it was brushed
    mott = fbm(H, W, 4, 4, seed + 3) - 0.5
    strk = cv2.resize(fbm(H, 48, 90, 3, seed + 4), (W, H), interpolation=cv2.INTER_CUBIC) - 0.5
    cap = np.where(c < 1, np.power(np.clip(c, 0, 1), 0.8), 1 + 0.6 * (c - 1))
    cap = cap * (1 + 0.14 * mott + 0.05 * strk + 0.07 * (0.5 - tooth)) + 0.16 * rim
    # sunlight through the plants: the blue builds up with it and saturates
    E = T * (1 + 0.03 * (fbm(H, W, 3, 3, seed + 5) - 0.5))
    Dx = (1 - np.exp(-KD_K * E)) / (1 - np.exp(-KD_K))
    dens = Dx * cap
    pap = kd_lin(KD_PAPER) + (kd_lin(KD_WASH) - kd_lin(KD_PAPER)) * np.clip(c, 0, 1)[..., None]
    OD = np.log10(kd_lin(KD_WASH) / kd_lin(KD_DEEP))
    col = pap * np.power(10.0, -dens[..., None] * OD).astype(F)
    # the paper's relief in soft light from the upper left
    sh = lambert(normals(blur(tooth, 1.0), 2.5), (-0.5, -0.6, 0.62))
    sh = sh / max(float(sh.mean()), 1e-3)
    col = col * (1 + 0.026 * (sh - 1))[..., None]
    return np.power(np.clip(col, 0, None), 1 / 2.2).astype(F)


def d_kadi(seed=263, ss=KD_SS):
    lay = Layers(H * ss, W * ss, ss)
    kd_scene(lay, seed)
    T = lay.light()
    del lay
    coat, rim = kd_coat(seed + 1)
    img = kd_develop(T, coat, rim, seed + 2)
    return finish(img, 0.05, 0.012, seed + 3)
