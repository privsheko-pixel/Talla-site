"""Invitation background, part AK: «رسم على المية», a sheet of ebru, paper marbled on water (Egyptian; wedding,
graduation).

The card is one sheet lifted off a marbler's tray of thickened water. Its upper part is clean warm-ivory paper, the
pale ground, with three big pale drops that have only just landed near its edges: faint concentric rings of sand and
blush, each with the slightly stronger rim of a fresh drop. The lower two fifths is a finely combed nonpareil: stones
of indigo, Nile blue, teal, gold ochre, a touch of oxblood and a little ivory sprinkled one ink after another (the
first inks squeezed into veins between the later stones), drawn back and forth across the tray with a stylus
(«gel-git») into long horizontal streaks, then combed upward with a fine comb into rows of tiny feathered arches. The
comb is lifted out toward the top, so the field ends in a soft wave with a feathered rim, low under the words and
higher at the sides. Out of it rise ebru flowers made the traditional way, framing the sides: on the left a tall
crimson tulip with a gold flame inside it and a rose carnation with a frilled fan of petals, on the right a tall blue
tulip streaked with teal and a small amber one, on curving green stems, with slender blade leaves that drag a little
of the field's ink up with them, and a light sprinkle of gold dust round them. The middle above stays calm paper.

How it is drawn. Mathematical marbling (Jaffer & Lu): the tray is a list of what the marbler did, in order, and every
sample of the card (three a pixel each way) is traced backwards through it, vectorised in numpy, a band of rows at a
time. An ink drop of radius r at c: a point inside the newest drop takes its ink; a point outside goes back to
c + (p - c) sqrt(1 - r^2 / |p - c|^2), where it was before the drop pushed it aside. A stylus stroke across the tray
moves points along it by a lambda / (d + lambda), d the distance from the stroke, so it is taken off exactly; the comb
is the same with d the (smoothed) distance to the nearest tine, and where it is lifted out its pull fades, undone by a
few fixed-point steps; waves of the bath sway it sideways. A short stylus pull (the petals, the leaves) drags the
bath near the stylus point in small steps, undone step by step backwards. Drops made after the field push the bath
only nearby (the push fades out a few radii away, as the tray's skin damps it), so far bands skip them; the pale rings
are laid straight onto the bare paper by the square-root law of drops nested on one spot. Whatever meets no ink on the
way back is bare paper. Each sample also keeps where inside its drop it fell, so the ink's own cloudiness, pigment
specks and pinholes ride with the ink and are streaked by every pull and comb; drops get a slightly stronger rim, the
ink thins a hair at every boundary between two inks (a translucent edge), and the ink film is laid on the paper by
Beer-Lambert, so a thin film is a paler shade of the same hue. Then the samples are averaged to pixels, the paper's
tooth is lit from the upper left over its cloudy formation, and a gentle film shoulder and fine grain finish it."""
import time
import numpy as np
import cv2
from PIL import Image, ImageDraw  # noqa: F401
from kit import *  # noqa: F401,F403
from kit import H, W, F, fbm, blur, grid, rng, hexc, finish  # noqa: F401
from lib import tile_fbm

EB_LOG = False


def eb_log(*a):
    if EB_LOG:
        print(*a, flush=True)


def eb_lin(h):
    return np.power(np.array(hexc(h), F) / 255.0, 2.2).astype(F)


def eb_disp(x):
    return np.power(np.clip(x, 0, None), 1 / 2.2).astype(F)


def eb_ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# ------------------------------------------------------------------ the bath and what the marbler does on it
class Bath:
    """The tray of thickened water, in card pixels. It records what the marbler does, in order: ink drops, straight
    strokes of a stylus across the tray, combs, waves of the whole bath and short stylus pulls."""

    def __init__(self):
        self.ops = []
        self.drops = []          # (x, y, r, ink, tone): tone is that drop's own strength of the ink
        self.inks = []
        self.reach = None        # when set, r -> how far a new drop's push reaches (it fades out before that)

    def ink(self, hx, op=0.96, grain=1.0, mottle=1.0, rim=0.0):
        self.inks.append(dict(col=eb_lin(hx), op=op, grain=grain, mottle=mottle, rim=rim))
        return len(self.inks) - 1

    def drop(self, x, y, r, ink, tone=1.0):
        self.drops.append((float(x), float(y), float(r), int(ink), float(tone)))
        if self.reach is None:
            self.ops.append(('d', len(self.drops) - 1))
        else:
            self.ops.append(('dl', len(self.drops) - 1, float(self.reach(r))))

    def rings(self, x, y, seq):
        """Drops of (radius, ink) falling one after another on the same spot of bare bath: concentric rings, the
        first drop outermost. Laid straight down: the bare bath round them has nothing to show being pushed."""
        ids = []
        for r, ink in seq:
            self.drops.append((float(x), float(y), float(r), int(ink), 1.0))
            ids.append(len(self.drops) - 1)
        self.ops.append(('r', float(x), float(y), ids))

    def speck(self, x, y, r, ink, tone=1.0):
        """A tiny drop (gold dust): it pushes the bath only close around itself."""
        self.drops.append((float(x), float(y), float(r), int(ink), float(tone)))
        self.ops.append(('s', len(self.drops) - 1))

    def tine(self, x, y, ang, alpha, lam):
        """A straight stroke across the whole tray through (x, y), moving toward ang (0 right, pi/2 down)."""
        self.ops.append(('t', float(x), float(y), float(np.cos(ang)), float(np.sin(ang)), float(alpha), float(lam)))

    def comb(self, ang, s, off, alpha, lam, fade=None):
        """A comb of tines s apart moving toward ang; fade(x, y) scales the pull (the comb lifted out)."""
        self.ops.append(('c', float(np.cos(ang)), float(np.sin(ang)), float(s), float(off), float(alpha),
                         float(lam), fade))

    def wave(self, ang, amp, wl, ph):
        """The bath swayed toward ang by amp * sin(across / wl)."""
        self.ops.append(('w', float(np.cos(ang)), float(np.sin(ang)), float(amp), float(wl), float(ph)))

    def pull(self, pts, sig, step=0.3):
        """The stylus drawn along a polyline; it drags the bath within about 2 sig of its point."""
        P = np.asarray(pts, np.float64)
        seg = np.hypot(*np.diff(P, axis=0).T)
        L = np.concatenate([[0.0], np.cumsum(seg)])
        n = max(2, int(np.ceil(L[-1] / (step * sig))) + 1)
        t = np.linspace(0, L[-1], n)
        S = np.stack([np.interp(t, L, P[:, 0]), np.interp(t, L, P[:, 1])], 1)
        self.ops.append(('p', S.astype(np.float64), float(sig)))

    def cull(self, y):
        """Marker: going back in time, whatever is still above y here meets no more ink."""
        self.ops.append(('cull', float(y)))


def eb_specks(bath, ops, x, y, ID, U, V, alive, grid):
    """The last tiny drops, while the sample points still sit on their regular grid: each is worked on the small
    block of samples around it (its push fades out a few radii away)."""
    gx0, gy0, ss, hs, ws = grid
    X, Y, I2 = x.reshape(hs, ws), y.reshape(hs, ws), ID.reshape(hs, ws)
    U2, V2, A2 = U.reshape(hs, ws), V.reshape(hs, ws), alive.reshape(hs, ws)
    for op in ops[::-1]:
        cx, cy, r, _, _ = bath.drops[op[1]]
        rc = 4 * r + 6
        i0, i1 = max(0, int((cy - rc - gy0) * ss)), min(hs, int((cy + rc - gy0) * ss) + 2)
        j0, j1 = max(0, int((cx - rc - gx0) * ss)), min(ws, int((cx + rc - gx0) * ss) + 2)
        if i1 <= i0 or j1 <= j0:
            continue
        xs, ys, al = X[i0:i1, j0:j1], Y[i0:i1, j0:j1], A2[i0:i1, j0:j1]
        dx, dy = xs - cx, ys - cy
        d2 = dx * dx + dy * dy
        hit = (d2 < r * r) & al
        if hit.any():
            I2[i0:i1, j0:j1][hit] = op[1]
            U2[i0:i1, j0:j1][hit] = dx[hit]
            V2[i0:i1, j0:j1][hit] = dy[hit]
            al[hit] = False
        d = np.sqrt(d2)
        f = np.sqrt(np.clip(1 - r * r / np.maximum(d2, 1e-9), 0, None))
        wgt = eb_ss(rc, 0.6 * rc, d) * al
        xs += (cx + dx * f - xs) * wgt
        ys += (cy + dy * f - ys) * wgt


def eb_trace(bath, x, y, ID, U, V, grid=None):
    """Walk the operations backwards from the sheet for sample points (x, y) (flat float32, changed in place).
    ID gets the drop that coloured each point (-1: the bare bath), U, V where in that drop it fell (px from its
    centre). Drops: inside the newest drop is its ink, outside it the point slides back toward its centre; strokes
    and combs: their displacement taken off; pulls: step by step backwards."""
    n = x.size
    idx = np.arange(n, dtype=np.int32)
    alive = np.ones(n, bool)
    dead = 0
    drops = bath.drops
    err = np.seterr(invalid='ignore', divide='ignore')
    kend = len(bath.ops)
    while grid is not None and kend > 0 and bath.ops[kend - 1][0] == 's':
        kend -= 1
    if kend < len(bath.ops):
        eb_specks(bath, bath.ops[kend:], x, y, ID, U, V, alive, grid)
        dead = int((~alive).sum())
    dx = np.empty(n, F)
    dy = np.empty(n, F)
    d2 = np.empty(n, F)
    bb = (float(x.min()), float(x.max()), float(y.min()), float(y.max()))
    for k in range(kend - 1, -1, -1):
        op = bath.ops[k]
        kind = op[0]
        m = x.size
        if kind == 'dl':
            # a drop whose push fades out within rc: only the points near it, if any of this band's are
            cx, cy, r, _, _ = drops[op[1]]
            rc = op[2]
            if cx + rc < bb[0] or cx - rc > bb[1] or cy + rc < bb[2] or cy - rc > bb[3]:
                continue
            sel = np.flatnonzero((np.abs(x - cx) < rc) & (np.abs(y - cy) < rc) & alive)
            if sel.size == 0:
                continue
            ddx, ddy = x[sel] - cx, y[sel] - cy
            dd2 = ddx * ddx + ddy * ddy
            hit = dd2 < r * r
            if hit.any():
                hs_ = sel[hit]
                g = idx[hs_]
                ID[g] = op[1]
                U[g] = ddx[hit]
                V[g] = ddy[hit]
                alive[hs_] = False
                dead += hs_.size
            f = np.sqrt(np.clip(1 - (r * r) / np.maximum(dd2, 1e-9), 0, None))
            wgt = eb_ss(rc, 0.6 * rc, np.sqrt(dd2))
            f = 1 + (f - 1) * wgt
            x[sel] = cx + ddx * f
            y[sel] = cy + ddy * f
            bb = (min(bb[0], cx - rc), max(bb[1], cx + rc), min(bb[2], cy - rc), max(bb[3], cy + rc))
            continue
        if kind == 'r':
            _, cx, cy, ids = op
            rs = np.array([drops[i][2] for i in ids])
            outer = np.sqrt(np.cumsum((rs * rs)[::-1])[::-1])      # outer radius of each drop's ring
            ro = float(outer[0])
            if cx + ro < bb[0] or cx - ro > bb[1] or cy + ro < bb[2] or cy - ro > bb[3]:
                continue
            sel = np.flatnonzero((np.abs(x - cx) < ro) & (np.abs(y - cy) < ro) & alive)
            if sel.size == 0:
                continue
            ddx, ddy = x[sel] - cx, y[sel] - cy
            rho2 = ddx * ddx + ddy * ddy
            inner2 = np.append(outer[1:] ** 2, 0.0)
            for j, i in enumerate(ids):
                hit = (rho2 < outer[j] ** 2) & (rho2 >= inner2[j])
                if hit.any():
                    hs_ = sel[hit]
                    g = idx[hs_]
                    s_ = np.sqrt(np.clip(rho2[hit] - inner2[j], 0, None) / np.maximum(rho2[hit], 1e-9))
                    ID[g] = i
                    U[g] = ddx[hit] * s_
                    V[g] = ddy[hit] * s_
                    alive[hs_] = False
                    dead += hs_.size
            continue
        if kind in ('d', 's'):
            cx, cy, r, _, _ = drops[op[1]]
            r2 = r * r
            np.subtract(x, cx, out=dx[:m])
            np.subtract(y, cy, out=dy[:m])
            np.multiply(dx[:m], dx[:m], out=d2[:m])
            d2[:m] += dy[:m] * dy[:m]
            hit = d2[:m] < r2
            hit &= alive
            if hit.any():
                hi = np.flatnonzero(hit)
                g = idx[hi]
                ID[g] = op[1]
                U[g] = dx[hi]
                V[g] = dy[hi]
                alive[hi] = False
                dead += hi.size
            # f = sqrt(1 - r^2 / d^2), in place in d2
            np.divide(r2, d2[:m], out=d2[:m])
            np.subtract(1.0, d2[:m], out=d2[:m])
            np.sqrt(d2[:m], out=d2[:m])
            np.multiply(dx[:m], d2[:m], out=x)
            x += cx
            np.multiply(dy[:m], d2[:m], out=y)
            y += cy
        elif kind == 't':
            _, bx, by, mx, my, alpha, lam = op
            dd = np.abs((x - bx) * (-my) + (y - by) * mx)
            z = (alpha * lam) / (dd + lam)
            x -= z * mx
            y -= z * my
        elif kind == 'c':
            _, mx, my, s, off, alpha, lam, fade = op
            u = x * (-my) + y * mx - off
            dd = (s / np.pi) * np.abs(np.sin(u * (np.pi / s)))
            g = (alpha * lam) / (dd + lam)
            if fade is None:
                x -= g * mx
                y -= g * my
            else:
                t = g * fade(x, y)
                for _ in range(3):
                    t = g * fade(x - t * mx, y - t * my)
                x -= t * mx
                y -= t * my
        elif kind == 'w':
            _, mx, my, amp, wl, ph = op
            u = x * (-my) + y * mx
            z = amp * np.sin(u * (2 * np.pi / wl) + ph)
            x -= z * mx
            y -= z * my
        elif kind == 'p':
            _, S, sig = op
            R = 2.0 * sig
            R2 = R * R
            lo = S.min(0) - R - 1
            hi_ = S.max(0) + R + 1
            if hi_[0] < bb[0] or lo[0] > bb[1] or hi_[1] < bb[2] or lo[1] > bb[3]:
                continue
            sel = np.flatnonzero((x > lo[0]) & (x < hi_[0]) & (y > lo[1]) & (y < hi_[1]) & alive)
            if sel.size:
                px = x[sel].astype(np.float64)
                py = y[sel].astype(np.float64)
                for i in range(len(S) - 2, -1, -1):
                    ax, ay = S[i]
                    bx, by = S[i + 1]
                    ddx, ddy = bx - ax, by - ay
                    cxm, cym = 0.5 * (ax + bx), 0.5 * (ay + by)
                    qx, qy = px, py
                    for _ in range(3):
                        rr = ((qx - cxm) ** 2 + (qy - cym) ** 2) * (1.0 / R2)
                        K = np.clip(1.0 - rr, 0, None) ** 3
                        qx = px - ddx * K
                        qy = py - ddy * K
                    px, py = qx, qy
                x[sel] = px
                y[sel] = py
                bb = (min(bb[0], lo[0]), max(bb[1], hi_[0]), min(bb[2], lo[1]), max(bb[3], hi_[1]))
        elif kind == 'cull':
            cm = alive & (y < op[1])
            nc = int(cm.sum())
            alive[cm] = False
            dead += nc
        if dead > 0.3 * m and dead > 20000:
            keep = np.flatnonzero(alive)
            x, y, idx = x[keep], y[keep], idx[keep]
            alive = np.ones(keep.size, bool)
            dead = 0
        if kind in ('t', 'c', 'w') and x.size:
            with np.errstate(invalid='ignore'):
                bb = (float(np.nanmin(x)), float(np.nanmax(x)), float(np.nanmin(y)), float(np.nanmax(y)))
        if x.size == 0 or not alive.any():
            break
    np.seterr(**err)
    return ID, U, V


# ------------------------------------------------------------------ the sheet lifted off the bath
EB_PAPER = 'F4EDDF'


def eb_textures(seed, n=512):
    """Tileable textures in the inks' own space (they ride with every drop as it is pulled and combed): a cloudy
    strength of the ink, and pigment specks with a few pinholes."""
    mot = tile_fbm(n, 8, 4, seed) - 0.5
    g = rng(seed + 1).random((n, n)).astype(F)
    g = cv2.GaussianBlur(np.tile(g, (3, 3)), (0, 0), 0.75)[n:2 * n, n:2 * n]
    g = (g - g.mean()) / g.std()
    gran = np.clip(g - 1.55, 0, None) - 1.4 * np.clip(-g - 2.3, 0, None)
    return mot.astype(F), gran.astype(F)


class Shader:
    """Colour of every sample (linear): the paper where the bath was bare, else its drop's ink, with the ink's
    strength varying inside the drop (cloudy, pigment specks, a stronger rim where set; these ride in the drop's own
    space, so they are streaked along with it) and thinning a little at every boundary between two inks. Ink on
    paper: the light goes through the ink film (Beer-Lambert), so a thinner film is a paler shade of the same hue."""

    def __init__(self, bath, seed, paper):
        D = np.array(bath.drops, np.float64)
        nd = len(D)
        self.ink_of = np.append(D[:, 3].astype(np.int32), -1)
        self.r_of = np.append(D[:, 2], 1.0).astype(F)
        self.tone_of = np.append(D[:, 4], 0.0).astype(F)
        rs = rng(seed)
        self.offx = np.append(rs.uniform(0, 512, nd), 0).astype(F)
        self.offy = np.append(rs.uniform(0, 512, nd), 0).astype(F)
        inks = bath.inks
        col = np.array([i['col'] for i in inks] + [paper], F)
        self.paper = paper
        self.lnT = np.log(np.clip(col / paper[None, :], 1e-4, None)).astype(F)
        self.opv = np.array([i['op'] for i in inks] + [0.0], F)
        self.grv = np.array([i['grain'] for i in inks] + [0.0], F)
        self.mov = np.array([i['mottle'] for i in inks] + [0.0], F)
        self.rimv = np.array([i['rim'] for i in inks] + [0.0], F)
        self.mot, self.gran = eb_textures(seed + 3)

    def __call__(self, ID, U, V, ss):
        hs, ws = ID.shape
        inkid = self.ink_of[ID]
        mx = np.mod(U + self.offx[ID], 512).astype(F)
        my = np.mod(V + self.offy[ID], 512).astype(F)
        tg = cv2.remap(self.gran, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
        tm = cv2.remap(self.mot, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
        del mx, my
        dens = self.opv[inkid] * self.tone_of[ID]
        dens *= 1 + 0.20 * self.mov[inkid] * tm
        dens *= 1 + 0.45 * self.grv[inkid] * tg
        del tg, tm
        rho = np.sqrt(U * U + V * V) / self.r_of[ID]
        dens *= 1 + self.rimv[inkid] * eb_ss(0.80, 1.0, rho)
        del rho
        # every boundary between two inks: the ink thins there (a hair of light between the colours)
        e = np.zeros((hs, ws), F)
        dh = (inkid[:, 1:] != inkid[:, :-1]).astype(F)
        e[:, 1:] += dh
        e[:, :-1] += dh
        dv = (inkid[1:, :] != inkid[:-1, :]).astype(F)
        e[1:, :] += dv
        e[:-1, :] += dv
        del dh, dv
        e = cv2.GaussianBlur(np.clip(e, 0, 1), (0, 0), max(0.5, 0.55 * ss))
        dens *= 1 - 0.10 * np.clip(e * 1.4, 0, 1)
        dens = np.clip(dens, 0, 1)
        return (self.paper[None, None, :] * np.exp(dens[..., None] * self.lnT[inkid])).astype(F)


def eb_paper(seed):
    """The sheet: warm ivory with a fine tooth lit from the upper left, faint cloudiness in its formation."""
    r = rng(seed)
    t = r.random((H, W)).astype(F)
    t = cv2.GaussianBlur(t, (0, 0), 0.9)
    t = (t - t.mean()) / t.std()
    hgt = cv2.GaussianBlur(t, (0, 0), 0.6)
    gx = cv2.Sobel(hgt, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(hgt, cv2.CV_32F, 0, 1, ksize=3)
    lit = -(gx * -0.6 + gy * -0.8) * 0.0055
    cloud = fbm(H, W, 18, 4, seed + 1) - 0.5
    big = fbm(H, W, 4, 3, seed + 2) - 0.5
    return (1 + lit + 0.004 * t + 0.02 * cloud + 0.025 * big).astype(F)


def eb_render(bath, ss, seed, paper_hex=EB_PAPER, win=None):
    """Trace every sample of the card (ss per pixel each way) and colour it; returns the linear image at card size
    (or of the window x0, y0, x1, y1 only)."""
    t0 = time.time()
    x0, y0, x1, y1 = win if win else (0, 0, W, H)
    hh, ww = y1 - y0, x1 - x0
    if ss >= 1:
        hs, ws = hh * ss, ww * ss
    else:
        hs, ws = int(hh * ss), int(ww * ss)
    ys = (y0 + (np.arange(hs, dtype=F) + 0.5) / ss).astype(F)
    xs = (x0 + (np.arange(ws, dtype=F) + 0.5) / ss).astype(F)
    ID = np.full(hs * ws, -1, np.int16)
    U = np.zeros(hs * ws, F)
    V = np.zeros(hs * ws, F)
    band = max(1, int(round(100 * max(ss, 1))))          # traced a band of rows at a time (100 card rows)
    for a in range(0, hs, band):
        z = min(hs, a + band)
        X = np.broadcast_to(xs[None, :], (z - a, ws)).ravel().copy()
        Y = np.broadcast_to(ys[a:z, None], (z - a, ws)).ravel().copy()
        eb_trace(bath, X, Y, ID[a * ws:z * ws], U[a * ws:z * ws], V[a * ws:z * ws],
                 grid=(x0, y0 + a / ss, ss, z - a, ws))
    eb_log(f'  traced {hs * ws} points through {len(bath.ops)} operations in {time.time() - t0:.1f}s')
    shade = Shader(bath, seed, eb_lin(paper_hex))
    ID, U, V = ID.reshape(hs, ws), U.reshape(hs, ws), V.reshape(hs, ws)
    if ss < 1:
        return cv2.resize(shade(ID, U, V, ss), (ww, hh), interpolation=cv2.INTER_CUBIC)
    # shaded in bands of rows (with a margin for the boundary blur), each brought down to card pixels
    lin = np.zeros((hh, ww, 3), F)
    step = max(1, hh // 6)
    m = 4 * ss
    for r0 in range(0, hh, step):
        r1 = min(hh, r0 + step)
        a, z = max(0, r0 * ss - m), min(hs, r1 * ss + m)
        part = shade(ID[a:z], U[a:z], V[a:z], ss)[r0 * ss - a:r0 * ss - a + (r1 - r0) * ss]
        lin[r0:r1] = part.reshape(r1 - r0, ss, ww, ss, 3).mean((1, 3))
    eb_log(f'  rendered in {time.time() - t0:.1f}s')
    return lin


# ------------------------------------------------------------------ the combed field
def eb_markers(bath, k0, k1, n=16):
    """Where the rims of the drops made in ops k0..k1 end up once the later drops of that span have pushed them."""
    pts = np.zeros((0, 2))
    for k in range(k0, k1):
        op = bath.ops[k]
        if op[0] != 'd':
            continue
        cx, cy, r = bath.drops[op[1]][:3]
        if len(pts):
            d = pts - (cx, cy)
            d2 = (d * d).sum(1)
            pts = np.array([cx, cy]) + d * np.sqrt(1 + r * r / d2)[:, None]
        a = np.linspace(0, 2 * np.pi, n, endpoint=False)
        pts = np.vstack([pts, np.stack([cx + r * np.cos(a), cy + r * np.sin(a)], 1)])
    return pts


def eb_top(x, y0):
    """The upper edge of the band the field's inks are first sprinkled in: a soft wave, lower under the middle of
    the card (where the words end) and higher at the sides (where the flowers rise)."""
    return y0 + 24 * np.cos(2 * np.pi * (x - 450) / 1000) + 9 * np.sin(2 * np.pi * x / 330 + 1.0)


def eb_push(pts, cx, cy, r):
    """Where points of the bath go when a drop of radius r falls at (cx, cy)."""
    d = pts - (cx, cy)
    d2 = np.maximum((d * d).sum(1), 1e-9)
    return np.array([cx, cy]) + d * np.sqrt(1 + r * r / d2)[:, None]


EB_FIELD = [  # ink, share of the ink sprinkled, smallest and largest radius (px), kept this far under the edge
    ('ochre', 0.12, 7, 16, 0),
    ('teal', 0.19, 12, 26, 6),
    ('nile', 0.14, 12, 24, 16),
    ('indigo', 0.44, 16, 34, 30),
    ('oxblood', 0.05, 6, 13, 34),
    ('ivory', 0.035, 10, 20, 34),
]


def eb_field(b, inks, seed, y0=1375.0, yb=1525.0, x0=-260.0, x1=1160.0, cover=9.0):
    """Stones of the inks sprinkled one ink after another over the lower part of the tray, each ink over the whole
    field as it has grown by then (every drop pushes the older ink aside, so the first inks end up as veins between
    the later stones, and the field spreads up into the bare bath: as much ink as cover times the band it starts
    in). Returns the span of its operations and where the band's upper edge has been pushed to."""
    r = rng(seed)
    xm = np.linspace(x0 - 200, x1 + 200, 240)
    top = np.stack([xm, eb_top(xm, y0)], 1)
    bot = np.stack([xm, np.full_like(xm, yb)], 1)
    area = np.trapezoid(yb - eb_top(xm, y0), xm) * (x1 - x0) / (xm[-1] - xm[0])
    k0 = len(b.ops)
    for name, share, r0, r1, keep in EB_FIELD:
        target = area * cover * share
        got = 0.0
        while got < target:
            rr = float(np.sqrt(r.uniform(r0 * r0, r1 * r1)))
            x = r.uniform(x0, x1)
            o = np.argsort(top[:, 0])
            yt = np.interp(x, top[o, 0], top[o, 1])
            o = np.argsort(bot[:, 0])
            yb_ = np.interp(x, bot[o, 0], bot[o, 1])
            y = yt + keep + 0.6 * rr + (yb_ - yt - keep - 0.6 * rr) * r.uniform(0, 1)
            b.drop(x, y, rr, inks[name], tone=float(r.uniform(0.93, 1.04)))
            top = eb_push(top, x, y, rr)
            bot = eb_push(bot, x, y, rr)
            got += np.pi * rr * rr
    return k0, len(b.ops), top


# ------------------------------------------------------------------ flowers made the traditional way
def eb_v(*a):
    return np.array(a, np.float64)


def eb_bez(*P, n=28):
    """Points along a Bezier curve (quadratic or cubic) through control points P."""
    P = [np.asarray(p, np.float64) for p in P]
    t = np.linspace(0, 1, n)[:, None]
    if len(P) == 2:
        return (1 - t) * P[0] + t * P[1]
    if len(P) == 3:
        return (1 - t) ** 2 * P[0] + 2 * (1 - t) * t * P[1] + t * t * P[2]
    return (1 - t) ** 3 * P[0] + 3 * (1 - t) ** 2 * t * P[1] + 3 * (1 - t) * t * t * P[2] + t ** 3 * P[3]


def eb_frame(tilt):
    """Unit vectors up along a flower's axis (tilt radians, + leans right) and to its right."""
    return eb_v(np.sin(tilt), -np.cos(tilt)), eb_v(np.cos(tilt), np.sin(tilt))


def eb_tulip(b, C, R, tilt, inks):
    """A tulip: a big drop (inks[0]) with smaller drops of the other inks low inside it, then the stylus drawn up
    through it and out past its top (the middle petal's point, the inner rings streaked up into it as nested
    flames), out through its upper sides (the two side petals) and down out of its bottom (the foot of the cup).
    Returns where the stem meets the cup."""
    C = eb_v(*C)
    a, n = eb_frame(tilt)
    b.drop(*C, R, inks[0])
    for i, (ink, rr) in enumerate(zip(inks[1:], (0.52, 0.38, 0.25, 0.13))):
        b.drop(*(C - (0.20 + 0.04 * i) * R * a), rr * R, ink)
    b.pull([C - 0.80 * R * a, C + 0.2 * R * a, C + 2.0 * R * a], 0.24 * R)
    for s in (-1, 1):
        b.pull(eb_bez(C + 0.05 * R * a + s * 0.42 * R * n, C + 0.85 * R * a + s * 0.72 * R * n,
                      C + 1.40 * R * a + s * 1.05 * R * n), 0.21 * R)
    b.pull([C - 0.35 * R * a, C - 1.45 * R * a], 0.20 * R)
    return C - 1.35 * R * a


def eb_carnation(b, C, R, tilt, body, ring, inner, heart, lobes=5, spread=1.05):
    """A carnation: concentric drops, the stylus drawn out from low inside them in a fan of curved strokes (the
    petals, every ring streaked into each), little notches pulled in between them at the rim (the frill), and the
    foot drawn down. Returns where the stem meets the flower."""
    C = eb_v(*C)
    a, n = eb_frame(tilt)
    b.drop(*C, R, body)
    b.drop(*(C - 0.10 * R * a), 0.70 * R, ring)
    b.drop(*(C - 0.18 * R * a), 0.48 * R, inner)
    b.drop(*(C - 0.26 * R * a), 0.24 * R, heart)
    rt = np.sqrt(1 + 0.7 ** 2 + 0.48 ** 2 + 0.24 ** 2) * R
    O = C - 0.55 * R * a
    for t in np.linspace(-spread, spread, lobes):
        u = a * np.cos(t) + n * np.sin(t)
        b.pull(eb_bez(O, O + 0.9 * rt * u, C + 1.55 * rt * u), 0.20 * R)
    for i, t in enumerate(np.linspace(-spread - 0.25, spread + 0.25, 2 * lobes + 3)):
        if i % 2:
            u = a * np.cos(t) + n * np.sin(t)
            b.pull([C + 1.45 * rt * u, C + 1.05 * rt * u], 0.08 * R)
    b.pull([C - 0.2 * R * a, C - 1.5 * rt * a], 0.30 * R)
    return C - 1.25 * rt * a


def eb_stem(b, pts, r, ink, gap=0.8):
    """A stem: a chain of small overlapping green drops along a curve, from the bottom up."""
    P = np.asarray(pts, np.float64)
    seg = np.hypot(*np.diff(P, axis=0).T)
    L = np.concatenate([[0.0], np.cumsum(seg)])
    for t in np.linspace(0, L[-1], max(2, int(L[-1] / (gap * r)))):
        b.drop(np.interp(t, L, P[:, 0]), np.interp(t, L, P[:, 1]), r, ink)


def eb_leaf(b, base, tip, bend, w, green, light):
    """A blade leaf: a green drop with a paler one in it, the stylus set in at the back of the drop and drawn along a
    curve out to the tip (the drop stretches into a slender blade, the pale drop into its vein)."""
    base, tip = eb_v(*base), eb_v(*tip)
    d = tip - base
    L = np.linalg.norm(d)
    d /= L
    nrm = eb_v(-d[1], d[0])
    P = base + 1.0 * w * d
    b.drop(*P, w, green)
    b.drop(*(P - 0.05 * w * d), 0.55 * w, light)
    mid = base + 0.5 * L * d + bend * L * nrm
    b.pull(eb_bez(P - 0.85 * w * d, mid, tip), 1.0 * w)


# ------------------------------------------------------------------ the whole sheet
EB_INKS = {   # hex, strength
    'indigo': ('1D2A55', 0.97), 'nile': ('2E5089', 0.96), 'teal': ('1E6A69', 0.96), 'ivory': ('EEE3CD', 0.92),
    'ochre': ('C39545', 0.95), 'oxblood': ('6E1E24', 0.96),
    'crimson': ('9C2430', 0.97), 'rose': ('B0404B', 0.96), 'cream': ('F5EBD8', 0.95), 'gold': ('D2A247', 0.96),
    'blue': ('27467F', 0.97), 'sea': ('2F7C77', 0.96), 'amber': ('C98E37', 0.96),
    'leaf': ('4F6B3D', 0.96), 'vein': ('94A86C', 0.95), 'stem': ('46613B', 0.96),
    'sand': ('E4D0AE', 0.16), 'blush': ('E9C7BB', 0.16), 'milk': ('F9F5EC', 0.30),
    'dust': ('C9A24E', 0.97), 'dust_hi': ('E2C36E', 0.97), 'dust_lo': ('A9853A', 0.97),
}


def eb_garden(b, k):
    """The flowers rising out of the field up both sides, the centre left calm: on the left a tall crimson tulip and
    a rose carnation lower and further in, on the right a tall blue tulip and a small amber one; blade leaves."""
    # left
    foot = eb_tulip(b, (152, 688), 50, -0.09, [k[i] for i in ('crimson', 'gold', 'cream', 'oxblood', 'cream')])
    eb_stem(b, eb_bez((178, 1072), (200, 968), (146, 866), foot, n=40), 3.0, k['stem'])
    foot = eb_carnation(b, (266, 846), 30, 0.22, k['rose'], k['cream'], k['crimson'], k['gold'], lobes=6,
                        spread=1.15)
    eb_stem(b, eb_bez((226, 1078), (230, 960), foot), 2.7, k['stem'])
    eb_leaf(b, (170, 1052), (74, 786), 0.13, 13, k['leaf'], k['vein'])
    eb_leaf(b, (202, 1062), (334, 936), -0.16, 11, k['leaf'], k['vein'])
    # right
    foot = eb_tulip(b, (750, 728), 48, 0.09, [k[i] for i in ('blue', 'cream', 'sea', 'cream', 'gold')])
    eb_stem(b, eb_bez((724, 1072), (702, 968), (756, 880), foot, n=40), 3.0, k['stem'])
    foot = eb_tulip(b, (646, 864), 31, -0.24, [k[i] for i in ('amber', 'cream', 'crimson', 'cream')])
    eb_stem(b, eb_bez((690, 1078), (686, 975), foot), 2.6, k['stem'])
    eb_leaf(b, (732, 1052), (828, 776), -0.13, 13, k['leaf'], k['vein'])
    eb_leaf(b, (698, 1062), (570, 932), 0.16, 11, k['leaf'], k['vein'])


def eb_pale(b, k):
    """A few big pale drops that have just landed near the edges: faint concentric rings of pale sand and blush,
    each with the slightly stronger rim a fresh drop has."""
    for (x, y), seq, r in [((-40, 470), ('sand', 'blush', 'sand', 'milk', 'blush'), 70),
                           ((906, 572), ('blush', 'sand', 'blush', 'milk', 'sand'), 68),
                           ((604, -64), ('sand', 'blush', 'milk', 'sand'), 58)]:
        b.rings(x, y, [(r, k[name]) for name in seq])


def eb_dust(b, k, seed):
    """A light sprinkle of gold dust: mostly over the field and round the flowers, none in the middle above."""
    r = rng(seed)
    pts = []
    while len(pts) < 240:
        x, y = r.uniform(0, W), r.uniform(560, H)
        side = min(x, W - x)
        if y < 1000 and side > 330 - 0.35 * (y - 560):
            continue
        pts.append((x, y))
    for x, y in pts:
        rr = 0.8 + 2.0 * r.random() ** 3
        name = r.choice(['dust', 'dust', 'dust_hi', 'dust_lo'])
        b.speck(x, y, rr, k[name], tone=float(r.uniform(0.9, 1.05)))


def eb_scene(seed):
    """Everything the marbler does on the tray, in order."""
    b = Bath()
    pale = ('ivory', 'cream', 'milk')
    rims = {'crimson': 0.25, 'rose': 0.22, 'blue': 0.25, 'amber': 0.22, 'sand': 1.6, 'blush': 1.6}
    k = {name: b.ink(hx, op=op * (0.93 if op > 0.9 else 1.0), grain=0.4 if name in pale else 1.0,
                     mottle=0.5 if name in pale else 1.0, rim=rims.get(name, 0.10 if op > 0.9 else 0.0))
         for name, (hx, op) in EB_INKS.items()}
    # ---- the field: the stones; whatever is above them by then never meets their ink
    k0, k1, top = eb_field(b, k, seed)
    mk = eb_markers(b, k0, k1)
    o = np.argsort(top[:, 0])
    xs = np.linspace(-100, 1000, 111)
    prof = np.interp(xs, top[o, 0], top[o, 1])                # the field's edge
    ytop = float(prof[(xs > -40) & (xs < 940)].min())
    eb_log(f'  field: {k1 - k0} drops, its edge from y {ytop:.0f} to {prof.max():.0f}, inks up to {mk[:, 1].min():.0f}')
    b.cull(float(mk[:, 1].min()) - 8)
    # gel-git: the stylus back and forth across the tray, strokes 34 px apart, the first ones lighter
    rg = rng(seed + 5)
    yy, s, i = ytop + 15, 1, 0
    while yy < 1760:
        b.tine(0, yy + rg.uniform(-3, 3), 0.0 if s > 0 else np.pi, 200 * min(1.0, 0.25 + 0.25 * i), 14)
        yy, s, i = yy + 34, -s, i + 1

    # the fine comb (tines 12 px apart) pulled up through it, lifted out toward the field's edge
    def fade(x, y):
        tp = np.interp(x, xs, prof).astype(F)
        return eb_ss(tp - 25, tp + 70, y)
    b.comb(-np.pi / 2, 12.0, rg.uniform(0, 12), 30, 4.5, fade)
    # the bath sways: the rows and the edge undulate, every line a little less than straight
    b.wave(np.pi / 2, 14, 1100, 4.14)
    b.wave(np.pi / 2, 6, 370, 2.6)
    for ang, amp, wl, ph in [(0.2, 3.2, 210, 1.1), (1.7, 2.6, 150, 0.3), (2.9, 2.2, 260, 2.2)]:
        b.wave(ang, amp, wl, ph)
    # ---- flowers, the pale drops, a faint drift of the bath, gold dust. These drops push the bath only near
    # themselves (the tray's walls and the skin on the bath damp a push far off)
    b.reach = lambda r: 4 * r + 40
    eb_garden(b, k)
    eb_pale(b, k)
    for ang, amp, wl, ph in [(0.3, 1.6, 260, 0.4), (1.9, 1.3, 190, 2.0), (3.4, 1.1, 330, 4.1), (4.6, 0.9, 140, 1.2)]:
        b.wave(ang, amp, wl, ph)
    eb_dust(b, k, seed + 21)
    return b


def d_ebru(seed=307, q=1):
    t0 = time.time()
    ss = 3 if q else 0.5
    b = eb_scene(seed)
    lin = eb_render(b, ss, seed) * eb_paper(seed + 11)[..., None]
    # a gentle film: the deepest ink lifted a hair, a soft shoulder, a breath of warmth, fine grain
    lin = 0.006 + 0.99 * lin
    lin = np.where(lin < 0.8, lin, 0.8 + 0.2 * (1 - np.exp(-(lin - 0.8) / 0.2)))
    out = eb_disp(lin * np.array([1.0, 0.995, 0.985], F))
    eb_log(f'  total {time.time() - t0:.1f}s')
    return finish(out, 0.05, 0.010, seed + 9)
