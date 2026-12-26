"""Invitation backgrounds, part AE: «أنوار الرياض» (Riyadh Lights; Saudi; graduation, gathering).

Riyadh at the very end of dusk, seen from a plane about a kilometre up. The city's endless orthogonal grid glows sodium
gold all the way to the horizon in true perspective: broad arterials brighter, the main highway running away from us
in a river of white headlights and red tail-lights, a crossing highway with a cloverleaf, generic towers with lit
floors, dark parks, lit football pitches, the green lights of minarets among the houses, and a winding dark wadi with a
few lamps along its road. Dust in the air
turns the far city into a warm glowing haze, and the far lights soften into bokeh. Above, a deep blue-violet sky keeps
the last thin band of orange along the horizon, a slim crescent moon and a few stars; the sky holds the text.

How it is made: a pinhole camera EYE metres above a flat ground plane, its horizon at YH. The city is drawn in
scene-linear light (lamps far above 1) into a buffer at S times the card's size covering the land. Road surfaces are
evaluated for every pixel from its ground position (box-filtered pulse trains, so the grid never aliases into moire
near the horizon); lamps, house lights, car trails and windows are point lights projected from the ground and splatted
with sub-pixel weights (a point light's flux falls off with depth, so the far city piles up into a glowing band, as it
does in a photograph). Then towers far to near, haze by depth, depth of field, multi-scale bloom and a film shoulder."""
import numpy as np
import cv2
from kit import *  # noqa: F401,F403
from kit import H, W, F, blur, rng, hexc, fbm, grid

S = 2                                   # the land is drawn at twice the card's size
YH = 892.0                              # the horizon (px from the top)
CX = 450.0                              # the optical centre
FOC = 760.0                             # focal length (px)
EYE = 1000.0                            # the camera's height above the ground (m)
TH = np.deg2rad(22.0)                   # the street grid turned this much from our line of sight
SN, CS = float(np.sin(TH)), float(np.cos(TH))
Y0 = int(YH) - 60                       # the land buffer starts a little above the horizon (for the glow)
ZMIN = FOC * EYE / (H - YH)             # the nearest ground we see (bottom of the card)
ZCITY = 48000.0                         # roughly where the city gives way to desert
HAZE = 30000.0                          # visibility scale of the dusty air (m)
AIRZ = 22000.0                          # depth scale of the air's own glow (m)
HW_X = 300.0                            # where the main highway enters at the bottom of the card
ZC = 2700.0                             # where the crossing highway meets it (depth, m)
LOD = 6000.0                            # beyond this, far lights are thinned (and made brighter to match)
FLUX = 1.0                              # overall exposure of point lights
PFALL = 1.7                             # point lights fall off as depth^-PFALL

SODIUM = np.array([1.0, 0.47, 0.12], F)
LED = np.array([1.0, 0.74, 0.46], F)
COOL = np.array([0.80, 0.90, 1.0], F)
HEAD = np.array([1.0, 0.90, 0.74], F)
TAIL = np.array([1.0, 0.075, 0.025], F)

GR = 32.0                               # ground rasters: metres per cell
GXR = 32000.0                           # and their extent: x in [-GXR, GXR], depth in [0, GZR]
GZR = 64000.0


def an_tone(x):
    return 1.0 - np.exp(-np.maximum(x, 0))


def an_lin(hexcol):
    """Display colour (hex) -> the scene-linear value that tones back to it."""
    c = np.array(hexc(hexcol), F) / 255.0
    return -np.log(np.clip(1.0 - c, 1e-4, 1))


def sstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def hsh(a, b, c=0.0):
    """Repeatable pseudo-random numbers in [0, 1) from (arrays of) numbers."""
    v = np.sin(np.asarray(a, np.float64) * 12.9898 + np.asarray(b, np.float64) * 78.233 + np.asarray(c, np.float64) * 37.719) * 43758.5453
    return (v - np.floor(v)).astype(F)


def noise1d(r, length, cell, lo=0.0, hi=1.0):
    """A smooth random function of distance (0..length metres), values lo..hi."""
    n = int(length / cell) + 4
    v = r.random(n)
    v = np.convolve(np.concatenate([v[:1], v, v[-1:]]), [0.25, 0.5, 0.25], 'valid')
    return lambda d: lo + (hi - lo) * np.interp(np.asarray(d) / cell, np.arange(n), v)


# ------------------------------------------------------------------ the camera
def to_grid(X, Z):
    return X * SN + Z * CS, X * CS - Z * SN


def from_grid(sa, sb):
    return sa * SN + sb * CS, sa * CS - sb * SN


def project(X, Z, Yw=0.0):
    """Ground (or raised) point -> card pixel (x, y)."""
    return CX + FOC * X / Z, YH + FOC * (EYE - Yw) / Z


def haze_t(Z):
    """How much of a light at depth Z gets through the dusty air."""
    return np.exp(-(np.asarray(Z, np.float64) / HAZE) ** 1.35).astype(F)


def air_k(Z):
    """How much of the air's own glow is in front of something at depth Z (rises late, steeply, to the horizon)."""
    return ((1 - np.exp(-(np.asarray(Z, np.float64) / AIRZ) ** 1.35)) ** 2.0).astype(F)


def pt_flux(Z, p=None):
    """How bright a point light looks from depth Z (relative to one at the bottom of the card), haze included."""
    Z = np.maximum(np.asarray(Z, F), ZMIN * 0.8)
    return ((ZMIN / Z) ** (PFALL if p is None else p) * haze_t(Z)).astype(F)


def keep_far(r, Z):
    """Thin out far lights (they are sub-pixel and pile up): keep mask and the weight that keeps the total."""
    p = np.clip((LOD / np.maximum(Z, 1.0)) ** 1.25, 0.03, 1.0)
    k = r.random(np.shape(Z)) < p
    return k, (1.0 / p).astype(F)


class Land:
    """The S-times buffer for everything below (and just above) the horizon, in card coordinates."""

    def __init__(self):
        self.h, self.w = (H - Y0) * S, W * S
        self.img = np.zeros((self.h, self.w, 3), F)
        ys = Y0 + (np.arange(self.h, dtype=F) + 0.5) / S
        xs = (np.arange(self.w, dtype=F) + 0.5) / S
        self.xs, self.ys = xs, ys
        dy = ys - YH
        self.grow = dy > 0.35                                        # rows that see the ground
        Zr = FOC * EYE / np.maximum(dy, 0.35)
        Zr = np.where(self.grow, Zr, 1e6)
        self.Zr = Zr.astype(F)
        self.X = ((xs[None, :] - CX) * Zr[:, None] / FOC).astype(F)
        self.Z = np.repeat(self.Zr[:, None], self.w, 1)
        self.sa, self.sb = to_grid(self.X, self.Z)
        # pixel footprint in metres along the grid axes (the box filter's width)
        dZdy = (Zr * Zr / (FOC * EYE))[:, None] / S
        dXdx = (Zr / FOC)[:, None] / S
        dXdy = (xs[None, :] - CX) / FOC * dZdy
        self.fa = (np.abs(dXdx * SN) + np.abs(dXdy * SN + dZdy * CS)).astype(F)
        self.fb = (np.abs(dXdx * CS) + np.abs(dXdy * CS - dZdy * SN)).astype(F)
        self.depth = self.Z.copy()                                   # towers write their own depth here

    def to_buf(self, x, y):
        return x * S - 0.5, (y - Y0) * S - 0.5

    def splat(self, x, y, wts, col):
        """Point lights at card coords (x, y) with flux wts (in card pixels) and colour col (3,) or (N, 3)."""
        bx, by = self.to_buf(np.asarray(x, F).ravel(), np.asarray(y, F).ravel())
        wts = np.broadcast_to(np.asarray(wts, F).ravel(), bx.shape)
        col = np.asarray(col, F)
        m = (bx >= 0) & (bx < self.w - 1) & (by >= 0) & (by < self.h - 1) & (wts > 0)
        if not m.any():
            return
        bx, by, wts = bx[m], by[m], wts[m]
        if col.ndim == 2:
            col = col[m]
        xi, yi = np.floor(bx).astype(np.int64), np.floor(by).astype(np.int64)
        fx, fy = bx - xi, by - yi
        idx = yi * self.w + xi
        ii = np.concatenate([idx, idx + 1, idx + self.w, idx + self.w + 1])
        ww = np.concatenate([(1 - fx) * (1 - fy), fx * (1 - fy), (1 - fx) * fy, fx * fy]) * np.tile(wts * (S * S), 4)
        n = self.h * self.w
        flat = self.img.reshape(-1, 3)
        for c in range(3):
            cw = ww * col[c] if col.ndim == 1 else ww * np.tile(col[:, c], 4)
            if ii.size < 80000:
                np.add.at(flat[:, c], ii, cw.astype(F))
            else:
                flat[:, c] += np.bincount(ii, weights=cw, minlength=n).astype(F)

    def ground_pts(self, X, Z, flux, col, Yw=0.0):
        """Point lights at (X, Yw, Z); flux relative to a lamp at the bottom of the card."""
        X, Z = np.asarray(X, F).ravel(), np.asarray(Z, F).ravel()
        ok = Z > ZMIN * 0.9
        Yw = np.broadcast_to(np.asarray(Yw, F).ravel(), X.shape)[ok]
        x, y = project(X[ok], Z[ok], Yw)
        f = np.broadcast_to(np.asarray(flux, F).ravel(), X.shape)[ok] * pt_flux(Z[ok]) * FLUX
        c = col if np.ndim(col) == 1 else np.asarray(col, F)[ok]
        self.splat(x, y, f, c)

    def trail(self, Xs, Zs, lum, col, mod=None, step=0.5, Yw=0.0):
        """A line of light along a world polyline (at height Yw): lum = flux per metre (relative to a lamp at the
        bottom of the card), mod(distance) -> 0..1 along it. Sampled evenly on the card."""
        Xs, Zs = np.asarray(Xs, np.float64), np.asarray(Zs, np.float64)
        zc = ZMIN * 0.92
        out_x, out_z, out_w, out_d = [], [], [], []
        d0 = 0.0
        for k in range(len(Xs) - 1):
            X0, Z0, X1, Z1 = Xs[k], Zs[k], Xs[k + 1], Zs[k + 1]
            segL = float(np.hypot(X1 - X0, Z1 - Z0))
            if segL < 1e-6 or max(Z0, Z1) < zc:
                d0 += segL
                continue
            a0 = 0.0
            if Z0 < zc:
                a0 = (zc - Z0) / (Z1 - Z0)
            a1 = 1.0
            if Z1 < zc:
                a1 = (zc - Z0) / (Z1 - Z0)
            P0 = (X0 + (X1 - X0) * a0, Z0 + (Z1 - Z0) * a0)
            P1 = (X0 + (X1 - X0) * a1, Z0 + (Z1 - Z0) * a1)
            x0, y0 = project(P0[0], P0[1], Yw)
            x1, y1 = project(P1[0], P1[1], Yw)
            n = max(1, int(np.ceil(np.hypot(x1 - x0, y1 - y0) * S / step)))
            te = np.linspace(0, 1, n + 1)
            ue = (te / P1[1]) / ((1 - te) / P0[1] + te / P1[1])            # screen-even -> world fraction
            uc = 0.5 * (ue[1:] + ue[:-1])
            out_x.append(P0[0] + (P1[0] - P0[0]) * uc)
            out_z.append(P0[1] + (P1[1] - P0[1]) * uc)
            sl = segL * (a1 - a0)
            out_w.append(np.diff(ue) * sl)
            out_d.append(d0 + segL * a0 + uc * sl)
            d0 += segL
        if not out_x:
            return
        X, Z, ds, d = (np.concatenate(v) for v in (out_x, out_z, out_w, out_d))
        x, y = project(X, Z, Yw)
        w = lum * ds * pt_flux(Z) * FLUX
        if mod is not None:
            w = w * mod(d)
        self.splat(x, y, w.astype(F), col)

    def poly(self, pts, rgb, depth=None, alpha=1.0):
        """Opaque polygon (card coordinates) composited over the buffer, antialiased."""
        q = np.array(pts, np.float64)
        bx, by = self.to_buf(q[:, 0], q[:, 1])
        bx, by = bx + 0.5, by + 0.5
        x0, y0 = int(max(0, np.floor(bx.min()) - 1)), int(max(0, np.floor(by.min()) - 1))
        x1, y1 = int(min(self.w, np.ceil(bx.max()) + 2)), int(min(self.h, np.ceil(by.max()) + 2))
        if x1 <= x0 or y1 <= y0:
            return None
        m = np.zeros((y1 - y0, x1 - x0), np.uint8)
        cv2.fillPoly(m, [np.round(np.stack([bx - x0, by - y0], 1) * 16).astype(np.int32)], 255, cv2.LINE_AA, 4)
        a = m.astype(F) / 255.0 * alpha
        sl = (slice(y0, y1), slice(x0, x1))
        rgb = np.asarray(rgb, F)
        self.img[sl] = self.img[sl] * (1 - a[..., None]) + rgb * a[..., None]
        if depth is not None:
            self.depth[sl] = np.where(a > 0.5, np.minimum(self.depth[sl], depth), self.depth[sl])
        return sl, a

    def gsample(self, field, X, Z, border=0.0):
        """Sample a ground raster at ground positions (any shape)."""
        X, Z = np.asarray(X, F), np.asarray(Z, F)
        shp = X.shape
        mx, my = ((X + GXR) / GR).ravel(), (Z / GR).ravel()
        n = mx.size
        cols = 2048
        rows = (n + cols - 1) // cols
        pad = rows * cols - n
        mx = np.concatenate([mx, np.zeros(pad, F)]).reshape(rows, cols)
        my = np.concatenate([my, np.zeros(pad, F)]).reshape(rows, cols)
        out = np.empty((rows, cols), F)
        for r0 in range(0, rows, 16000):
            out[r0:r0 + 16000] = cv2.remap(field, mx[r0:r0 + 16000], my[r0:r0 + 16000], cv2.INTER_LINEAR,
                                           borderMode=cv2.BORDER_CONSTANT, borderValue=border)
        return out.ravel()[:n].reshape(shp)


def pulse(u, P, w, s):
    """Box-filtered pulse train: pulses of width w centred on multiples of P, filter width s (all arrays ok)."""
    s = np.maximum(s, 1e-3)

    def Fi(v):
        q = np.floor(v / P)
        return q * w + np.minimum(v - q * P, w)
    v = u + w * 0.5
    return np.clip((Fi(v + s * 0.5) - Fi(v - s * 0.5)) / s, 0, 1)


def band(d, w, s):
    """Box-filtered single band of width w centred on d = 0."""
    s = np.maximum(s, 1e-3)
    lo = np.maximum(d - s * 0.5, -w * 0.5)
    hi = np.minimum(d + s * 0.5, w * 0.5)
    return np.clip((hi - lo) / s, 0, 1)


# ------------------------------------------------------------------ the city plan
RES, DENSE, NEW, EMPTY, PARK, COM = range(6)
HW_W, XW_W = 96.0, 86.0                 # widths of the main and the crossing highway (with service roads)


class Plan:
    """Superblocks between arterials, each with its own street grid; the highways, the wadi, parks, pitches and towers;
    and rasters on the ground (masks, noises)."""

    def __init__(self, seed):
        r = rng(seed)
        self.r = r
        Xb = (HW_X - CX) * ZMIN / FOC
        self.sb_hw = Xb * CS - ZMIN * SN                     # the main highway: a street along a (constant sb)
        self.sa_x = (ZC + self.sb_hw * SN) / CS              # the crossing highway: along b (constant sa)
        Zc = np.array([ZMIN * 0.9, ZMIN * 0.9, ZCITY * 1.4, ZCITY * 1.4])
        Xc = np.array([-1, 1, -1, 1]) * (CX + 120) / FOC * Zc
        sa_c, sb_c = to_grid(Xc, Zc)
        self.AV = self.arterials(r, self.sb_hw, sb_c.min() - 3000, sb_c.max() + 3000, 1500, 2300)
        self.CR = self.arterials(r, self.sa_x, sa_c.min() - 3000, sa_c.max() + 3000, 1400, 2100)
        nb, na = len(self.AV) - 1, len(self.CR) - 1
        self.nb, self.na = nb, na
        u = r.random((nb, na))
        kind = np.full((nb, na), RES)
        kind[u > 0.56] = DENSE
        kind[u > 0.72] = NEW
        kind[u > 0.84] = EMPTY
        kind[u > 0.89] = COM
        kind[u > 0.975] = PARK
        # the superblocks right under us are lived in
        ca = 0.5 * (self.CR[:-1] + self.CR[1:])
        cb = 0.5 * (self.AV[:-1] + self.AV[1:])
        CBb, CAa = np.meshgrid(cb, ca, indexing='ij')
        Xs_, Zs_ = from_grid(CAa, CBb)
        near = Zs_ < 4500
        kind = np.where(near & ((kind == EMPTY) | (kind == PARK) | (kind == NEW)), np.where(u > 0.5, DENSE, RES), kind)
        self.kind = kind
        self.cz = Zs_
        long_a = r.random((nb, na)) < 0.5
        self.da_t = np.where(long_a, r.uniform(120, 170, (nb, na)), r.uniform(62, 95, (nb, na)))
        self.db_t = np.where(long_a, r.uniform(62, 95, (nb, na)), r.uniform(120, 170, (nb, na)))
        for k_, f_ in ((DENSE, 0.8), (COM, 2.2)):
            self.da_t[kind == k_] *= f_
            self.db_t[kind == k_] *= f_
        Lb = np.diff(self.AV)[:, None] * np.ones((1, na))
        La = np.diff(self.CR)[None, :] * np.ones((nb, 1))
        self.nA = np.maximum(2, np.round(Lb / self.db_t)).astype(int)           # strips across b
        self.nB = np.maximum(2, np.round(La / self.da_t)).astype(int)
        self.dbe = Lb / self.nA
        self.dae = La / self.nB
        self.colA = np.maximum(2, np.round(480 / self.dbe)).astype(int)        # every n-th street is a collector
        self.colB = np.maximum(2, np.round(480 / self.dae)).astype(int)
        self.bright = r.uniform(0.7, 1.25, (nb, na)).astype(F)
        self.led = (r.random((nb, na)) < 0.12)
        self.drop = np.select([kind == NEW, kind == COM], [0.35, 0.25], 0.12).astype(F)
        self.house = np.select([kind == RES, kind == DENSE, kind == NEW, kind == COM, kind == EMPTY], [1.0, 1.7, 0.18, 0.6, 0.10], 0.02).astype(F)
        self.streets = (kind != EMPTY) & (kind != PARK)
        self.plot = np.select([kind == DENSE, kind == COM], [r.uniform(28, 40, (nb, na)), r.uniform(50, 80, (nb, na))],
                              r.uniform(19, 26, (nb, na))).astype(F)
        R = 80.0
        self.loops = [(self.sa_x + qa * (R + 46), self.sb_hw + qb * (R + 52), R) for qa in (-1, 1) for qb in (-1, 1)]
        self.rasters(seed)
        self.features(seed + 1)

    @staticmethod
    def arterials(r, through, lo, hi, a, b):
        xs = [through]
        x = through
        while x < hi:
            x += r.uniform(a, b)
            xs.append(x)
        x = through
        while x > lo:
            x -= r.uniform(a, b)
            xs.insert(0, x)
        return np.array(xs, np.float64)

    def cell(self, sa, sb):
        i = np.clip(np.searchsorted(self.AV, sb) - 1, 0, self.nb - 1)
        j = np.clip(np.searchsorted(self.CR, sa) - 1, 0, self.na - 1)
        return i, j

    # -------------------------------------------------------------- the wadi and the noises, on the ground
    def rasters(self, seed):
        nx, nz = int(2 * GXR / GR), int(GZR / GR)
        self.nx, self.nz = nx, nz
        # the wadi: from the left edge of the card in the middle distance, winding away towards the horizon
        Zs = np.geomspace(1500, GZR, 1400)
        xs_card = np.interp(np.log(Zs), np.log([1500, 2600, 4000, 8000, 30000, GZR]), [-330, -40, 95, 195, 270, 290])
        Xc = (xs_card - CX) * Zs / FOC
        mea = 380 * np.sin(Zs / 1900.0 + 1.3) + 170 * np.sin(Zs / 760.0 + 0.4) + 70 * np.sin(Zs / 330.0 + 2.0)
        Xw = Xc + mea * np.clip(Zs / 4000.0, 0.25, 1.5)
        self.wadi = np.stack([Xw, Zs], 1)
        m = np.zeros((nz, nx), np.uint8)
        pts = np.stack([(Xw + GXR) / GR, Zs / GR], 1)
        cv2.polylines(m, [np.round(pts * 16).astype(np.int32)], False, 255, 1, cv2.LINE_AA, 4)
        dist = cv2.distanceTransform((m < 128).astype(np.uint8), cv2.DIST_L2, 5).astype(F) * GR
        wob = fbm(nz, nx, 70, 3, seed + 3) - 0.5
        self.wadi_w = 150.0                                   # half-width of the valley floor
        self.dwadi = dist + wob * 110.0
        self.nbig = fbm(nz, nx, 22, 3, seed + 4).astype(F)                   # districts brighter or dimmer
        self.nmid = fbm(nz, nx, 110, 3, seed + 5).astype(F)                  # blocks
        Zg = (np.arange(nz, dtype=F)[:, None] + 0.5) * GR
        Xg = (np.arange(nx, dtype=F)[None, :] + 0.5) * GR - GXR
        edge = ZCITY * (1 + 0.5 * (fbm(nz, nx, 9, 3, seed + 7) - 0.5)) - 0.35 * np.abs(Xg)
        self.urban = (1 - sstep(edge - 4000, edge + 2000, Zg)).astype(F)
        self.wmask = sstep(self.wadi_w - 40, self.wadi_w + 90, self.dwadi).astype(F)  # 0 in the wadi, 1 outside
        self.city = (self.urban * self.wmask).astype(F)

    # -------------------------------------------------------------- parks, pitches, lots, towers
    def features(self, seed):
        r = rng(seed)
        self.parks, self.pitches, self.lots, self.towers = [], [], [], []
        for i in range(self.nb):
            for j in range(self.na):
                z = self.cz[i, j]
                if z < ZMIN * 0.5 or z > ZCITY * 1.1:
                    continue
                sa0, sa1, sb0, sb1 = self.CR[j], self.CR[j + 1], self.AV[i], self.AV[i + 1]
                kind = self.kind[i, j]
                dae, dbe = self.dae[i, j], self.dbe[i, j]
                if kind == PARK:
                    self.parks.append((sa0 + 60, sa1 - 60, sb0 + 60, sb1 - 60, True))
                elif kind in (RES, DENSE) and r.random() < 0.35:
                    ka, kb = r.integers(2, 4), r.integers(2, 4)
                    a0 = sa0 + dae * r.integers(1, max(2, self.nB[i, j] - ka))
                    b0 = sb0 + dbe * r.integers(1, max(2, self.nA[i, j] - kb))
                    self.parks.append((a0 + 8, a0 + ka * dae - 8, b0 + 8, b0 + kb * dbe - 8, False))
                if kind in (RES, DENSE, NEW):
                    for _ in range(r.poisson(1.3)):
                        a = sa0 + dae * (r.integers(1, self.nB[i, j]) - 0.5)
                        b = sb0 + dbe * (r.integers(1, self.nA[i, j]) - 0.5)
                        big = r.random() < 0.3
                        self.pitches.append((a, b, 50 if big else 22, 32 if big else 14, r.random() < 0.5))
                if kind == COM:
                    for _ in range(r.integers(2, 5)):
                        a = sa0 + dae * (r.integers(1, self.nB[i, j]) - 0.5)
                        b = sb0 + dbe * (r.integers(1, self.nA[i, j]) - 0.5)
                        self.lots.append((a, b, dae * 0.42, dbe * 0.42))
        # mosques in the neighbourhoods: a lit courtyard and minarets crowned with green lights
        self.mosques = []
        for i in range(self.nb):
            for j in range(self.na):
                if self.kind[i, j] not in (RES, DENSE, NEW) or not (ZMIN * 0.9 < self.cz[i, j] < ZCITY):
                    continue
                for _ in range(r.poisson(2.2)):
                    a = self.CR[j] + self.dae[i, j] * (r.integers(1, self.nB[i, j]) - 0.5)
                    b = self.AV[i] + self.dbe[i, j] * (r.integers(1, self.nA[i, j]) - 0.5)
                    self.mosques.append((a, b, r.uniform(14, 30), int(r.integers(1, 3)), r.uniform(28, 48)))
        # towers: a business district along the main highway around the crossing, more scattered elsewhere
        placed = []

        def ok(a, b, rad):
            for (pa, pb, pr) in placed:
                if abs(pa - a) < pr + rad + 14 and abs(pb - b) < pr + rad + 14:
                    return False
            return True
        for (da_, db_, T_, w_) in ((760, 190, 370, 24), (1550, -230, 315, 22), (2700, 270, 340, 23)):
            a, b = self.sa_x + da_, self.sb_hw + db_
            placed.append((a, b, w_))
            self.towers.append(dict(a=a, b=b, wa=w_, wb=w_ * 0.9, T=T_, seed=int(r.integers(1 << 30)), crown=True))
        tries = 0
        while len(self.towers) < 49 and tries < 4000:
            tries += 1
            a = self.sa_x + r.uniform(-1700, 6500) * r.random() ** 0.6 * np.sign(r.random() - 0.22)
            side = 1 if r.random() < 0.55 else -1
            b = self.sb_hw + side * r.uniform(HW_W * 0.5 + 30, 520) * (0.4 + 0.6 * r.random())
            if abs(a - self.sa_x) < XW_W * 0.5 + 40 or (abs(a - self.sa_x) < 330 and abs(b - self.sb_hw) < 340):
                continue
            X, Z = from_grid(a, b)
            if Z < 1500 or Z > 16000:
                continue
            near_c = np.exp(-((a - self.sa_x - 1200) / 2600) ** 2)
            T = 60 + 280 * r.random() ** 1.5 * (0.45 + 0.55 * near_c)
            wa, wb = r.uniform(13, 30), r.uniform(13, 30)
            if not ok(a, b, max(wa, wb)):
                continue
            placed.append((a, b, max(wa, wb)))
            self.towers.append(dict(a=a, b=b, wa=wa, wb=wb, T=T, seed=int(r.integers(1 << 30))))
        while len(self.towers) < 82 and tries < 9000:
            tries += 1
            i, j = r.integers(self.nb), r.integers(self.na)
            if self.kind[i, j] not in (DENSE, COM) or not (4500 < self.cz[i, j] < 24000):
                continue
            a = self.CR[j] + r.uniform(60, self.CR[j + 1] - self.CR[j] - 60)
            b = self.AV[i] + r.uniform(60, self.AV[i + 1] - self.AV[i] - 60)
            wa, wb = r.uniform(12, 24), r.uniform(12, 24)
            if not ok(a, b, max(wa, wb)):
                continue
            placed.append((a, b, max(wa, wb)))
            self.towers.append(dict(a=a, b=b, wa=wa, wb=wb, T=35 + 110 * r.random() ** 2, seed=int(r.integers(1 << 30))))

    def in_parks(self, sa, sb):
        m = np.zeros(np.shape(sa), bool)
        for (a0, a1, b0, b1, _) in self.parks:
            m |= (sa > a0) & (sa < a1) & (sb > b0) & (sb < b1)
        return m


# ------------------------------------------------------------------ the land: road surfaces
def an_roads(land, plan):
    """Lit asphalt of every street and the dim roofs between them, evaluated per pixel from its ground position (box
    filtered, so nothing aliases near the horizon). Done in bands of rows to keep memory low."""
    AV, CR = plan.AV.astype(np.float64), plan.CR.astype(np.float64)
    loops = plan.loops
    for r0 in range(0, land.h, 192):
        sl = slice(r0, min(land.h, r0 + 192))
        g = land.grow[sl][:, None]
        if not g.any():
            continue
        sa, sb, fa, fb = land.sa[sl], land.sb[sl], land.fa[sl], land.fb[sl]
        X, Z = land.X[sl], land.Z[sl]
        i, j = plan.cell(sa, sb)
        lb = (sb - AV[i]).astype(F)
        la = (sa - CR[j]).astype(F)
        Lb = (AV[i + 1] - AV[i]).astype(F)
        La = (CR[j + 1] - CR[j]).astype(F)
        dbe, dae = plan.dbe[i, j].astype(F), plan.dae[i, j].astype(F)
        kind = plan.kind[i, j]
        parks = plan.in_parks(sa, sb)
        streets = plan.streets[i, j] & ~parks
        city = land.gsample(plan.city, X, Z)
        urban = land.gsample(plan.urban, X, Z)
        nmid = land.gsample(plan.nmid, X, Z)
        # local streets, with some block sides missing (T-junctions)
        kA, kB = np.round(lb / dbe), np.round(la / dae)
        sA, sB = np.floor(la / dae), np.floor(lb / dbe)
        dropA = hsh(i * 131.0 + j * 17.0 + kA * 3.1, sA * 7.7 + 0.5, 1.0) < plan.drop[i, j]
        dropB = hsh(i * 131.0 + j * 17.0 + kB * 3.1, sB * 7.7 + 0.5, 2.0) < plan.drop[i, j]
        locA = pulse(lb, dbe, 11.0, fb) * ~dropA
        locB = pulse(la, dae, 11.0, fa) * ~dropB
        colA = pulse(lb, dbe * plan.colA[i, j], 22.0, fb)
        colB = pulse(la, dae * plan.colB[i, j], 22.0, fa)
        loc = np.maximum(locA, locB) * streets
        col = np.maximum(colA, colB) * (streets + (kind == EMPTY) * 0.6)
        art = np.maximum(band(np.minimum(lb, Lb - lb), 44.0, fb), band(np.minimum(la, La - la), 44.0, fa))
        hw = band(sb - plan.sb_hw, HW_W, fb)
        xw = band(sa - plan.sa_x, XW_W, fa) * (np.abs(sb - plan.sb_hw) < 30000)
        for (ca, cb, R) in loops:
            hw = np.maximum(hw, band(np.hypot(sa - ca, sb - cb) - R, 10.0, np.maximum(fa, fb)) * 0.8)
        bri = plan.bright[i, j] * (0.55 + 0.9 * nmid)
        lampc = np.where(plan.led[i, j][..., None], LED, SODIUM)
        T = haze_t(Z) * g
        lum = (loc * 0.034 + col * 0.060) * bri * city
        lum_art = art * 0.075 * np.maximum(city, 0.35 * urban)
        hwl = hw * 0.10 * np.maximum(urban, 0.25) + xw * 0.075 * np.maximum(urban, 0.25)
        out = lum[..., None] * lampc + lum_art[..., None] * SODIUM + hwl[..., None] * np.array([1.0, 0.55, 0.22], F)
        # houses on their plots along the long sides of each block: roofs faintly lit by the street lamps
        longA = dae >= dbe
        along = np.where(longA, la, lb)
        f_al, f_ac = np.where(longA, fa, fb), np.where(longA, fb, fa)
        d_al, d_ac = np.where(longA, dae, dbe), np.where(longA, dbe, dae)
        a_b = along - d_al * np.round(along / d_al)
        c_b = np.where(longA, lb - dbe * kA, la - dae * kB)
        pw = plan.plot[i, j]
        sets = np.where(kind == DENSE, 4.0, np.where(kind == COM, 10.0, 5.5))
        dep = np.maximum(d_ac * 0.5 - 2.5 - (5.5 + sets), 3.0)
        rows_ = band(np.abs(c_b) - (5.5 + sets + dep * 0.5), dep, f_ac)
        plots = pulse(along - pw * 0.5, pw, pw - np.where(kind == DENSE, 6.0, 5.0), f_al)
        ends = band(a_b, np.maximum(d_al - 2 * 9.0, 1.0), f_al)
        pid = np.floor((along - pw * 0.5) / pw + 0.5)
        ph = hsh(i * 131.0 + j * 17.0 + pid * 1.37, np.sign(c_b) + kA * 0.31 + kB * 0.17, 5.0)
        ph2 = hsh(pid * 0.71 + i * 3.3, j * 1.9 + np.sign(c_b) * 0.5 + kA * 0.13 + kB * 0.29, 9.0)
        built = np.where(kind == NEW, ph < 0.25, ph2 > 0.09) & streets & (kind != EMPTY)
        front = np.clip(1.35 - 0.9 * (np.abs(c_b) - (5.5 + sets)) / dep, 0.35, 1.35)
        roof = rows_ * plots * ends * built * (0.25 + 1.5 * ph * ph) * front * city
        rl = np.where(kind == DENSE, 0.042, np.where(kind == COM, 0.038, 0.032))
        out += (roof * rl * (0.7 + 0.6 * nmid))[..., None] * np.array([1.0, 0.72, 0.50], F)
        # the faint glow of yards, walls and trees between them
        amb = (0.004 + 0.007 * nmid) * plan.house[i, j] * city * (1 - 0.6 * ~streets)
        out += amb[..., None] * np.array([1.0, 0.62, 0.36], F)
        land.img[sl] += (out * T[..., None]).astype(F)


# ------------------------------------------------------------------ the land: lamps and house lights
def an_lamps(land, plan, seed):
    r = rng(seed)
    Xs, Zs, Fs, Cs = [], [], [], []
    for i in range(plan.nb):
        for j in range(plan.na):
            sa0, sa1 = plan.CR[j], plan.CR[j + 1]
            sb0, sb1 = plan.AV[i], plan.AV[i + 1]
            cx_, cz_ = from_grid(np.array([sa0, sa0, sa1, sa1]), np.array([sb0, sb1, sb0, sb1]))
            if cz_.max() < ZMIN * 0.9 or cz_.min() > ZCITY * 1.5:
                continue
            Zm = np.maximum(cz_, 1.0)
            xs_ = CX + FOC * cx_ / Zm
            if cz_.min() > 0 and (xs_.min() > W + 200 or xs_.max() < -200):
                continue
            kind = plan.kind[i, j]
            La, Lb = sa1 - sa0, sb1 - sb0
            dae, dbe = plan.dae[i, j], plan.dbe[i, j]
            nA, nB = plan.nA[i, j], plan.nB[i, j]
            bri = plan.bright[i, j]
            col = LED if plan.led[i, j] else SODIUM
            if plan.streets[i, j]:
                sp = r.uniform(30, 40)
                for fam in (0, 1):
                    n_st, d_st, L_along, d_along = (nA, dbe, La, dae) if fam == 0 else (nB, dae, Lb, dbe)
                    ks = np.arange(1, n_st)
                    pos = np.arange(r.uniform(0, sp), L_along, sp)
                    K, P = np.meshgrid(ks, pos, indexing='ij')
                    seg = np.floor(P / d_along)
                    drop = hsh(i * 131.0 + j * 17.0 + K * 3.1, seg * 7.7 + 0.5, 1.0 + fam) < plan.drop[i, j]
                    across = K * d_st + np.where((np.round(P / sp) % 2) == 0, 4.5, -4.5)
                    ncol = plan.colA[i, j] if fam == 0 else plan.colB[i, j]
                    is_col = (K % ncol) == 0
                    keep = ~drop | is_col
                    if fam == 0:
                        sa_, sb_ = sa0 + P[keep], sb0 + across[keep]
                    else:
                        sa_, sb_ = sa0 + across[keep], sb0 + P[keep]
                    fl = np.where(is_col[keep], 24.0, 16.0) * bri
                    X, Z = from_grid(sa_, sb_)
                    inp = plan.in_parks(sa_, sb_)
                    Xs.append(X[~inp])
                    Zs.append(Z[~inp])
                    Fs.append((fl * (0.7 + 0.6 * r.random(X.shape)))[~inp])
                    Cs.append(np.broadcast_to(col, ((~inp).sum(), 3)))
            # house and building lights: along the street fronts and scattered in the blocks
            area = La * Lb / 1e6
            n = int(area * 1000 * plan.house[i, j] * (0.55 + 0.45 * sstep(1500, 4500, plan.cz[i, j])))
            if n > 0:
                fam = r.random(n) < 0.5
                front = r.random(n) < 0.72
                sa_ = sa0 + r.random(n) * La
                sb_ = sb0 + r.random(n) * Lb
                off = (r.uniform(9, 26, n)) * np.where(r.random(n) < 0.5, 1, -1)
                sbf = sb0 + np.round((sb_ - sb0) / dbe) * dbe + off
                saf = sa0 + np.round((sa_ - sa0) / dae) * dae + off
                sb_ = np.where(front & fam, sbf, sb_)
                sa_ = np.where(front & ~fam, saf, sa_)
                keep = ~plan.in_parks(sa_, sb_)
                sa_, sb_ = sa_[keep], sb_[keep]
                n = sa_.size
                X, Z = from_grid(sa_, sb_)
                u = r.random(n)
                hc = np.where((u < 0.56)[:, None], np.array([1.0, 0.62, 0.32], F),
                              np.where((u < 0.88)[:, None], np.array([1.0, 0.84, 0.62], F),
                                       np.where((u < 0.98)[:, None], COOL, np.array([0.55, 1.0, 0.75], F))))
                hf = (r.lognormal(-0.2, 0.85, n)).astype(F) * (1.35 if kind == DENSE else 1.0)
                hf = np.where(r.random(n) < 0.05, r.uniform(4, 9, n), hf).astype(F)
                Xs.append(X)
                Zs.append(Z)
                Fs.append(hf)
                Cs.append(hc)
    X = np.concatenate(Xs)
    Z = np.concatenate(Zs)
    Fl = np.concatenate(Fs).astype(F)
    Cl = np.concatenate(Cs).astype(F)
    x_ = CX + FOC * X / np.maximum(Z, 1)
    ok = (Z > ZMIN * 0.9) & (x_ > -30) & (x_ < W + 30)
    X, Z, Fl, Cl = X[ok], Z[ok], Fl[ok], Cl[ok]
    city = land.gsample(plan.city, X, Z)
    nb_ = land.gsample(plan.nbig, X, Z)
    Fl = Fl * city * (0.5 + 1.0 * nb_)
    k, wgt = keep_far(r, Z)
    land.ground_pts(X[k], Z[k], Fl[k] * wgt[k], Cl[k], Yw=6.0)
    return len(X)


# ------------------------------------------------------------------ the land: arterials, highways and their traffic
def an_traffic(land, plan, seed):
    r = rng(seed)
    Xs, Zs, Fs = [], [], []
    sa_lo, sa_hi = plan.CR[0], plan.CR[-1]
    sb_lo, sb_hi = plan.AV[0], plan.AV[-1]
    urb = lambda X, Z: np.maximum(land.gsample(plan.urban, X, Z), 0.12)   # noqa: E731
    for fam, lines, lo, hi in ((0, plan.AV, sa_lo, sa_hi), (1, plan.CR, sb_lo, sb_hi)):
        for c in lines:
            main = (fam == 0 and abs(c - plan.sb_hw) < 1) or (fam == 1 and abs(c - plan.sa_x) < 1)
            if main:
                continue
            sp = r.uniform(34, 42)
            t = np.arange(lo + r.uniform(0, sp), hi, sp)
            for off in (-19.0, 19.0):
                sa_, sb_ = (t, np.full_like(t, c + off)) if fam == 0 else (np.full_like(t, c + off), t)
                X, Z = from_grid(sa_, sb_)
                Xs.append(X)
                Zs.append(Z)
                Fs.append(np.full(X.shape, 26.0, F) * (0.8 + 0.4 * r.random(X.shape)))
            # a little traffic: thin trails each way
            for off, colr, k_ in ((-8.0, HEAD, 0.30), (8.0, TAIL, 0.26)):
                if fam == 1:
                    off, colr = -off, (TAIL if colr is HEAD else HEAD)
                P0 = from_grid(*((lo, c + off) if fam == 0 else (c + off, lo)))
                P1 = from_grid(*((hi, c + off) if fam == 0 else (c + off, hi)))
                P0, P1 = (P0, P1) if P0[1] < P1[1] else (P1, P0)
                if P1[1] < ZMIN:
                    continue
                L = np.hypot(P1[0] - P0[0], P1[1] - P0[1])
                nz = noise1d(r, L, 90.0)
                land.trail([P0[0], P1[0]], [P0[1], P1[1]], k_, colr, mod=lambda d, nz=nz: sstep(0.3, 0.8, nz(d)) * 0.9 + 0.1)
    # cars on the local streets: short streaks, white coming towards us, red going away, either across
    for _ in range(700):
        i, j = r.integers(plan.nb), r.integers(plan.na)
        if not plan.streets[i, j] or not (ZMIN < plan.cz[i, j] < 14000):
            continue
        fam = r.integers(2)
        sa0, sb0 = plan.CR[j], plan.AV[i]
        if fam == 0:
            k = r.integers(1, plan.nA[i, j])
            pos = r.uniform(0, plan.CR[j + 1] - sa0)
            L = r.uniform(30, 160)
            a0, a1, b0_ = sa0 + pos, sa0 + pos + L, sb0 + k * plan.dbe[i, j]
            off = r.choice([-2.5, 2.5])
            P0, P1 = from_grid(a0, b0_ + off), from_grid(a1, b0_ + off)
            colr = TAIL if off > 0 else HEAD
        else:
            k = r.integers(1, plan.nB[i, j])
            pos = r.uniform(0, plan.AV[i + 1] - sb0)
            L = r.uniform(30, 160)
            off = r.choice([-2.5, 2.5])
            P0, P1 = from_grid(sa0 + k * plan.dae[i, j] + off, sb0 + pos), from_grid(sa0 + k * plan.dae[i, j] + off, sb0 + pos + L)
            colr = TAIL if r.random() < 0.5 else HEAD
        if min(P0[1], P1[1]) < ZMIN or float(land.gsample(plan.city, P0[0], P0[1])) < 0.5:
            continue
        land.trail([P0[0], P1[0]], [P0[1], P1[1]], r.uniform(0.25, 0.6), colr, mod=lambda d, L=L: sstep(0, 12, d) * sstep(L, L - 25, d))
    X = np.concatenate(Xs)
    Z = np.concatenate(Zs)
    Fl = np.concatenate(Fs).astype(F)
    x_ = CX + FOC * X / np.maximum(Z, 1)
    ok = (Z > ZMIN * 0.9) & (Z < 62000) & (x_ > -30) & (x_ < W + 30)
    X, Z, Fl = X[ok], Z[ok], Fl[ok]
    Fl = Fl * urb(X, Z)
    k, wgt = keep_far(r, Z)
    land.ground_pts(X[k], Z[k], Fl[k] * wgt[k], SODIUM * 1.05, Yw=12.0)


def an_highways(land, plan, seed):
    r = rng(seed)
    sbh, sax = plan.sb_hw, plan.sa_x
    # the main highway: from below the card to beyond the city, along a
    sa_n = (ZMIN * 0.85 + sbh * SN) / CS
    sa_f = (62000 + sbh * SN) / CS
    L = sa_f - sa_n

    def along_a(off):
        X0, Z0 = from_grid(sa_n, sbh + off)
        X1, Z1 = from_grid(sa_f, sbh + off)
        return [X0, X1], [Z0, Z1]
    for k in range(5):                                   # coming towards us on the left, going away on the right
        for side, col, lum in ((-1, HEAD, 1.15), (1, TAIL, 0.95)):
            off = side * (5.6 + 3.6 * k)
            nz = noise1d(r, L, 70.0)
            busy = noise1d(r, L, 900.0)
            Xs, Zs = along_a(off)
            land.trail(Xs, Zs, lum * (0.75 + 0.1 * k), col, mod=lambda d, nz=nz, busy=busy: np.clip(0.25 + 0.75 * nz(d), 0, 1) * (0.55 + 0.45 * busy(d)))
    for k in range(3):                                   # the service roads
        for side, col, lum in ((-1, HEAD, 0.5), (1, TAIL, 0.42)):
            off = side * (32 + 3.6 * k)
            nz = noise1d(r, L, 60.0)
            Xs, Zs = along_a(off)
            land.trail(Xs, Zs, lum, col, mod=lambda d, nz=nz: sstep(0.35, 0.85, nz(d)))
    t = np.arange(sa_n, sa_f, 46.0)
    for off, fl, colr in ((-1.4, 34.0, np.array([1.0, 0.62, 0.30], F)), (1.4, 34.0, np.array([1.0, 0.62, 0.30], F)),
                          (-46.0, 20.0, SODIUM), (46.0, 20.0, SODIUM), (-27.0, 14.0, SODIUM), (27.0, 14.0, SODIUM)):
        tt = t + (0 if abs(off) < 2 else r.uniform(0, 30))
        X, Z = from_grid(tt, np.full_like(tt, sbh + off))
        u = np.maximum(land.gsample(plan.urban, X, Z), 0.35 if abs(off) < 2 else 0.0)
        k_, w_ = keep_far(r, Z)
        land.ground_pts(X[k_], Z[k_], (fl * u * w_)[k_], colr, Yw=14.0)
    # the crossing highway, along b
    sb_lo, sb_hi = sbh - 30000, sbh + 30000

    def along_b(off):
        X0, Z0 = from_grid(sax + off, sb_lo)
        X1, Z1 = from_grid(sax + off, sb_hi)
        return [X0, X1], [Z0, Z1]
    L = sb_hi - sb_lo
    for k in range(4):
        for side, col, lum in ((-1, np.array([1.0, 0.30, 0.12], F), 0.6), (1, np.array([1.0, 0.84, 0.62], F), 0.6)):
            off = side * (5.4 + 3.6 * k)
            nz = noise1d(r, L, 70.0)
            Xs, Zs = along_b(off)
            land.trail(Xs, Zs, lum, col, mod=lambda d, nz=nz: np.clip(0.2 + 0.8 * nz(d), 0, 1))
    t = np.arange(sb_lo, sb_hi, 44.0)
    for off, fl in ((-1.4, 22.0), (1.4, 22.0), (-41.0, 15.0), (41.0, 15.0)):
        X, Z = from_grid(np.full_like(t, sax + off), t)
        land.ground_pts(X, Z, fl, np.array([1.0, 0.6, 0.27], F), Yw=14.0)
    # the cloverleaf where they cross: lamps round the four loops (their tarmac is drawn with the streets) and the outer ramps
    for (ca, cb, R) in plan.loops:
        ang = np.arange(0, 2 * np.pi, 28.0 / R)
        X, Z = from_grid(ca + (R + 7) * np.cos(ang), cb + (R + 7) * np.sin(ang))
        land.ground_pts(X, Z, 15.0, np.array([1.0, 0.55, 0.22], F), Yw=10.0)
        ang = np.arange(0, 2 * np.pi, 0.02)
        X, Z = from_grid(ca + R * np.cos(ang), cb + R * np.sin(ang))
        nz = noise1d(r, 2 * np.pi * R + 10, 30.0)
        land.trail(X, Z, 0.30, np.array([1.0, 0.55, 0.32], F), mod=lambda d, nz=nz: sstep(0.45, 0.8, nz(d)))


# ------------------------------------------------------------------ the land: pitches, car parks, parks, the wadi's lamps, the desert
def an_pitch(land, a, b, wa, wb):
    """A floodlit football pitch drawn per pixel on the ground: mown stripes, white lines, a brighter middle."""
    X, Z = from_grid(np.array([a - wa, a + wa, a + wa, a - wa]), np.array([b - wb, b - wb, b + wb, b + wb]))
    x, y = project(X, Z)
    hz = float(haze_t(Z.mean()))
    if (x.max() - x.min()) < 2.5:
        area = 0.5 * abs((x[0] - x[2]) * (y[1] - y[3]) - (x[1] - x[3]) * (y[0] - y[2]))
        land.splat(np.array([x.mean()]), np.array([y.mean()]), np.array([area * 0.45 * hz]), np.array([0.40, 1.0, 0.36], F))
        return
    bx, by = land.to_buf(x, y)
    x0, x1 = int(max(0, bx.min() - 3)), int(min(land.w, bx.max() + 4))
    y0, y1 = int(max(0, by.min() - 3)), int(min(land.h, by.max() + 4))
    if x1 <= x0 or y1 <= y0:
        return
    sl = (slice(y0, y1), slice(x0, x1))
    u, v = land.sa[sl] - a, land.sb[sl] - b
    fa, fb = land.fa[sl], land.fb[sl]
    if wb > wa:                                             # u along the length
        u, v, fa, fb, wa, wb = v, u, fb, fa, wb, wa
    inside = band(u, 2 * wa, fa) * band(v, 2 * wb, fb)
    rim = band(u, 2 * wa + 8, fa) * band(v, 2 * wb + 8, fb) - inside
    stripes = 1 + 0.10 * (pulse(u, 2 * wa / 9, wa / 9, fa) - 0.5)
    lit = 0.85 + 0.3 * np.exp(-(u / wa) ** 2 - (v / wb) ** 2)
    grass = np.array([0.17, 0.36, 0.11], F) * (stripes * lit)[..., None]
    lw = 0.7 if wa > 30 else 0.45
    lines = np.clip(band(np.abs(u) - (wa - 1.0), lw, fa) * (np.abs(v) < wb - 0.6) + band(np.abs(v) - (wb - 1.0), lw, fb) * (np.abs(u) < wa - 0.6)
                    + band(u, lw, fa) * (np.abs(v) < wb - 1)
                    + band(np.hypot(u, v) - (9.15 if wa > 30 else 3.0), lw, np.maximum(fa, fb)), 0, 1)
    col = grass * (1 - lines[..., None]) + np.array([0.55, 0.62, 0.55], F) * lines[..., None]
    land.img[sl] = land.img[sl] * (1 - inside[..., None]) + col * inside[..., None] * hz
    land.img[sl] += (rim * 0.05 * hz)[..., None] * np.array([0.7, 0.8, 0.6], F)


def an_features(land, plan, seed):
    r = rng(seed)
    # football pitches under floodlights
    for (a, b, wa, wb, rot) in plan.pitches:
        if rot:
            wa, wb = wb, wa
        X, Z = from_grid(np.array([a - wa, a + wa, a + wa, a - wa]), np.array([b - wb, b - wb, b + wb, b + wb]))
        if Z.min() < 2600 or (max(wa, wb) > 40 and Z.min() < 4000):
            continue
        if float(land.gsample(plan.city, X.mean(), Z.mean())) < 0.5:
            continue
        an_pitch(land, a, b, wa, wb)
        land.ground_pts(X, Z, 9.0 if max(wa, wb) > 40 else 5.0, np.array([0.92, 0.97, 1.0], F), Yw=22.0)
    # mosques: a white-lit courtyard and one or two minarets with green lights at the top
    if plan.mosques:
        m = np.array(plan.mosques, np.float64)
        X, Z = from_grid(m[:, 0], m[:, 1])
        ok = (Z > ZMIN * 1.02) & (land.gsample(plan.city, X, Z) > 0.5)
        m, X, Z = m[ok], X[ok], Z[ok]
        land.ground_pts(X, Z, (m[:, 2] * 0.35).astype(F), np.array([0.92, 0.96, 1.0], F), Yw=2.0)
        for k_ in range(2):
            has = m[:, 3] > k_
            ox = np.where(k_ == 0, 1.0, -1.0) * m[has, 2]
            Xm, Zm = from_grid(m[has, 0] + ox, m[has, 1] + m[has, 2] * 0.6)
            land.ground_pts(Xm, Zm, r.uniform(3.0, 6.0, has.sum()).astype(F), np.array([0.25, 1.0, 0.45], F), Yw=m[has, 4])
    # car parks of the malls and showrooms: wide white-lit tarmac with rows of lamps
    for (a, b, wa, wb) in plan.lots:
        X, Z = from_grid(np.array([a - wa, a + wa, a + wa, a - wa]), np.array([b - wb, b - wb, b + wb, b + wb]))
        if Z.min() < ZMIN * 1.02 or float(land.gsample(plan.city, X.mean(), Z.mean())) < 0.5:
            continue
        x, y = project(X, Z)
        land.poly(np.stack([x, y], 1), np.array([0.80, 0.84, 0.92], F) * 0.075 * float(haze_t(Z.mean())))
        ga, gb = np.meshgrid(np.arange(a - wa + 15, a + wa - 10, 32.0), np.arange(b - wb + 15, b + wb - 10, 32.0))
        X, Z = from_grid(ga.ravel(), gb.ravel())
        land.ground_pts(X, Z, 6.5, np.array([0.95, 0.96, 1.0], F), Yw=10.0)
    # parks: dark lawns and trees, lamps along a few winding paths, a lit fountain
    for (a0, a1, b0, b1, big) in plan.parks:
        La, Lb = a1 - a0, b1 - b0
        for k in range(r.integers(3, 6) if big else r.integers(1, 3)):
            n = int((La + Lb) / 6)
            pa = a0 + La * (0.15 + 0.7 * r.random()) + np.cumsum(r.normal(0, 1, n)) * 5
            pb = b0 + Lb * (0.1 + 0.05 * r.random()) + np.linspace(0, Lb * 0.8, n) + np.cumsum(r.normal(0, 1, n)) * 4
            if r.random() < 0.5:
                pa, pb = a0 + (pb - b0) / Lb * La, b0 + (pa - a0) / La * Lb
            ok = (pa > a0) & (pa < a1) & (pb > b0) & (pb < b1)
            idx = np.arange(0, n, 7)
            idx = idx[ok[idx]]
            X, Z = from_grid(pa[idx], pb[idx])
            land.ground_pts(X, Z, 3.2, np.array([0.95, 0.93, 0.85], F), Yw=4.0)
        X, Z = from_grid(np.array([a0 + La * r.uniform(0.3, 0.7)]), np.array([b0 + Lb * r.uniform(0.3, 0.7)]))
        land.ground_pts(X, Z, 9.0, np.array([0.85, 0.95, 1.0], F), Yw=3.0)
    # the wadi: a road winding along its floor, lit in stretches, and scattered farm lights
    wx, wz = plan.wadi[:, 0], plan.wadi[:, 1]
    seg = np.hypot(np.diff(wx), np.diff(wz))
    cum = np.concatenate([[0], np.cumsum(seg)])
    lit = noise1d(r, cum[-1], 900.0)
    tt = np.arange(0, cum[-1], 42.0)
    px, pz = np.interp(tt, cum, wx), np.interp(tt, cum, wz)
    nx_, nz_ = np.gradient(px), np.gradient(pz)
    nn = np.hypot(nx_, nz_) + 1e-6
    off = 55 * np.sin(tt / 700.0)
    px, pz = px - nz_ / nn * off, pz + nx_ / nn * off
    on = lit(tt) > 0.45
    land.ground_pts(px[on], pz[on], 11.0, SODIUM, Yw=8.0)
    n = 900
    k = r.integers(0, len(wx), n)
    ox, oz = r.normal(0, 70, n), r.normal(0, 70, n)
    land.ground_pts(wx[k] + ox, wz[k] + oz, r.lognormal(0.3, 0.8, n).astype(F), np.array([1.0, 0.72, 0.42], F), Yw=4.0)
    # a few big lights far off (floodlit grounds, crowns of distant towers): out of focus they open into discs
    n = 34
    Zb = r.uniform(15000, 46000, n)
    Xb = r.uniform(-1, 1, n) * Zb * 0.56
    cb = np.where((r.random(n) < 0.18)[:, None], np.array([1.0, 0.16, 0.08], F),
                  np.where((r.random(n) < 0.3)[:, None], np.array([0.95, 0.95, 1.0], F), np.array([1.0, 0.70, 0.40], F)))
    land.ground_pts(Xb, Zb, r.uniform(1200, 3600, n).astype(F), cb, Yw=r.uniform(20, 160, n))
    # beyond the city: a few villages and farms in the desert, the highway going on to the horizon
    n = 260
    Zd = r.uniform(ZCITY * 0.9, 62000, n)
    Xd = r.uniform(-1, 1, n) * Zd * 0.62
    keep = land.gsample(plan.urban, Xd, Zd) < 0.5
    cl = r.integers(0, 12, n)
    land.ground_pts(Xd[keep], Zd[keep], (r.lognormal(1.6, 0.7, n) * (1 + (cl == 0) * 2))[keep].astype(F),
                    np.array([1.0, 0.62, 0.30], F), Yw=6.0)


# ------------------------------------------------------------------ towers
def tower_box(land, G, h0, h1, rt, kind, wcol, p_lit, hz, Zc, T):
    """One box of a tower: ground corners G (4, 2), from height h0 to h1. Faces in horizontal slices (warm uplight
    low, the sky's reflection high), the roof, then the lit windows."""
    cam = np.array([0.0, 0.0])
    ctr = G.mean(0)
    faces = []
    for k in range(4):
        g0, g1 = G[k], G[(k + 1) % 4]
        mid = 0.5 * (g0 + g1)
        e = g1 - g0
        nrm = np.array([e[1], -e[0]])
        if np.dot(nrm, mid - ctr) < 0:
            nrm = -nrm
        if np.dot(nrm, cam - mid) > 0:
            faces.append((k, nrm / np.linalg.norm(nrm)))
    glass = np.array([0.014, 0.013, 0.020], F) * (0.8 + 0.6 * rt.random())
    nsl = 6
    for k, nrm in faces:
        g0, g1 = G[k], G[(k + 1) % 4]
        facing = float(np.clip(-nrm[1], 0, 1))                    # 1 when the face looks straight at us
        for q in range(nsl):
            ha = h0 + (h1 - h0) * q / nsl
            hb = h0 + (h1 - h0) * (q + 1) / nsl
            hm = 0.5 * (ha + hb)
            col = glass * (0.45 + 0.9 * facing) + np.array([0.045, 0.022, 0.010], F) * np.exp(-hm / 30.0) \
                + np.array([0.030, 0.017, 0.010], F) * (1 - hm / max(T, 1.0)) * (0.5 + 0.8 * facing) \
                + np.array([0.008, 0.011, 0.026], F) * (hm / max(T, 1.0)) * (0.6 + 0.6 * (1 - facing))
            quad = [project(g0[0], g0[1], ha), project(g1[0], g1[1], ha), project(g1[0], g1[1], hb), project(g0[0], g0[1], hb)]
            land.poly(quad, col * hz, depth=Zc)
    roof = [project(g[0], g[1], h1) for g in G]
    land.poly(roof, (np.array([0.016, 0.018, 0.026], F) + 0.006 * rt.random()) * hz, depth=Zc)
    for k, nrm in faces:
        g0, g1 = G[k], G[(k + 1) % 4]
        wlen = float(np.linalg.norm(g1 - g0))
        nbay = max(2, int(wlen / 3.2))
        fls = np.arange(h0 + (6.0 if h0 < 1 else 2.0), h1 - 2.5, 3.8)
        if fls.size == 0:
            continue
        if kind == 'office':
            # lit floors read as bands of light, broken where a bay is dark
            x0, y0 = project(g0[0], g0[1], fls.mean())
            x1, y1 = project(g1[0], g1[1], fls.mean())
            ns = max(nbay * 2, int(np.hypot(x1 - x0, y1 - y0) * S / 0.5))
            U, Hh = np.meshgrid((np.arange(ns) + 0.5) / ns, fls)
            fl_on = np.zeros(fls.size, bool)
            q = 0
            while q < fls.size:
                run = int(rt.integers(2, 9))
                fl_on[q:q + run] = rt.random() < p_lit
                q += run
            bay_on = rt.random((fls.size, nbay)) < 0.88
            on = fl_on[:, None] & bay_on[:, np.minimum((U[0] * nbay).astype(int), nbay - 1)]
            lum = (rt.lognormal(-0.25, 0.35, fls.size) * np.repeat(rt.lognormal(0, 0.25, fls.size // 4 + 1), 4)[:fls.size])[:, None] * np.ones_like(U)
            Xw = g0[0] + (g1[0] - g0[0]) * U[on]
            Zw = g0[1] + (g1[1] - g0[1]) * U[on]
            land.ground_pts(Xw, Zw, (lum[on] * 0.26 * wlen / ns).astype(F), wcol, Yw=Hh[on])
        else:
            U, Hh = np.meshgrid((np.arange(nbay) + 0.5) / nbay, fls)
            on = rt.random(U.shape) < p_lit
            fx = rt.lognormal(-0.15, 0.45, U.shape)
            Xw = g0[0] + (g1[0] - g0[0]) * U[on]
            Zw = g0[1] + (g1[1] - g0[1]) * U[on]
            land.ground_pts(Xw, Zw, (fx[on] * 1.0).astype(F), wcol, Yw=Hh[on])
    return faces


def an_towers(land, plan, seed):
    ts = sorted(plan.towers, key=lambda t: -from_grid(t['a'], t['b'])[1])
    for t in ts:
        rt = rng(t['seed'])
        a, b, wa, wb, T = t['a'], t['b'], t['wa'], t['wb'], t['T']

        def corners(wa_, wb_):
            return np.array([from_grid(p[0], p[1]) for p in ((a - wa_, b - wb_), (a + wa_, b - wb_), (a + wa_, b + wb_), (a - wa_, b + wb_))])
        G = corners(wa, wb)
        Zc = float(G[:, 1].mean())
        if Zc < ZMIN * 1.3 or land.gsample(plan.wmask, G[:, 0].mean(), Zc) < 0.5:
            continue
        hz = float(haze_t(Zc))
        office = rt.random() < 0.62
        kind = 'office' if office else 'home'
        if office:
            u_ = rt.random()
            wcol = np.array([1.0, 0.82, 0.58], F) if u_ < 0.38 else (np.array([1.0, 0.93, 0.82], F) if u_ < 0.68 else np.array([0.80, 0.90, 1.0], F))
            p_lit = rt.uniform(0.32, 0.72)
        else:
            wcol = np.array([1.0, 0.70, 0.40], F) if rt.random() < 0.7 else np.array([1.0, 0.86, 0.66], F)
            p_lit = rt.uniform(0.18, 0.42)
        # a podium of shops under some
        if rt.random() < 0.45:
            Gp = corners(wa * 1.7, wb * 1.6)
            hp = rt.uniform(10, 18)
            tower_box(land, Gp, 0.0, hp, rt, 'home', np.array([1.0, 0.78, 0.5], F), 0.55, hz, Zc, T)
        if T > 110 and rt.random() < 0.45:
            h1 = T * rt.uniform(0.55, 0.78)
            tower_box(land, G, 0.0, h1, rt, kind, wcol, p_lit, hz, Zc, T)
            f = rt.uniform(0.6, 0.82)
            G = corners(wa * f, wb * f)
            tower_box(land, G, h1, T, rt, kind, wcol, p_lit, hz, Zc, T)
        else:
            tower_box(land, G, 0.0, T, rt, kind, wcol, p_lit, hz, Zc, T)
        # the plaza round its foot, and the sky catching the edge of the roof
        ang = np.linspace(0, 2 * np.pi, 9)[:-1] + rt.random()
        rp = max(wa, wb) * 1.9 + 12
        Xp, Zp = from_grid(a + rp * np.cos(ang), b + rp * np.sin(ang))
        land.ground_pts(Xp, Zp, rt.uniform(2.5, 5.0, ang.size).astype(F), np.array([1.0, 0.86, 0.66], F), Yw=5.0)
        land.trail(np.append(G[:, 0], G[0, 0]), np.append(G[:, 1], G[0, 1]), 0.06, np.array([0.55, 0.62, 0.85], F), Yw=T)
        # some crowns are outlined in light; tall ones carry red lamps for aircraft
        if t.get('crown') or (T > 100 and rt.random() < 0.4):
            cc = [np.array([1.0, 0.95, 0.85], F), np.array([0.62, 0.82, 1.0], F), np.array([1.0, 0.74, 0.40], F)][rt.integers(3)]
            land.trail(np.append(G[:, 0], G[0, 0]), np.append(G[:, 1], G[0, 1]), 0.5, cc, Yw=T)
        if T > 120:
            land.ground_pts(G[:, 0], G[:, 1], 5.0, np.array([1.0, 0.08, 0.04], F), Yw=T + 1)


# ------------------------------------------------------------------ the sky
MOON = (738.0, 801.0, 11.0)                 # centre and radius of the crescent


def an_sky(seed):
    """Blue hour: violet-navy above, the last orange band low on the right where the sun went down, the city's own
    glow on the haze, thin dark streaks of cloud across the band, a few stars and the young crescent moon."""
    r = rng(seed)
    X, Y = grid(H, W)
    t = np.clip(Y / YH, 0, 1)
    stops = [(0.00, '0B0A29'), (0.22, '0D1036'), (0.46, '111A4C'), (0.68, '16235C'), (0.82, '1B2B6A'),
             (0.91, '233473'), (1.0, '2A3A78')]
    cols = np.array([an_lin(h) for _, h in stops], F)
    pos = np.array([p for p, _ in stops], F)
    sky = np.stack([np.interp(t, pos, cols[:, c]) for c in range(3)], -1).astype(F)
    up = np.maximum(YH - Y, 0).astype(F)
    # the low sky by height above the horizon: towards the set sun (right) and away from it (left)
    hs = np.array([0, 5, 12, 24, 44, 80, 150], F)
    sun_side = np.array([an_lin(c) for c in ('F28A3A', 'EA8644', 'D27C5C', '9E6C78', '645888', '3A4680', '2A3A78')], F)
    off_side = np.array([an_lin(c) for c in ('C47A55', 'B9765C', 'A06E6C', '7A6080', '534E86', '33417C', '2A3A78')], F)
    az = np.exp(-((X - 800) / 540) ** 2)
    lo_s = np.stack([np.interp(up, hs, sun_side[:, c]) for c in range(3)], -1)
    lo_o = np.stack([np.interp(up, hs, off_side[:, c]) for c in range(3)], -1)
    low = lo_o + (lo_s - lo_o) * az[..., None]
    wlow = sstep(150, 70, up)[..., None]
    sky = sky * (1 - wlow) + low * wlow
    dome = (np.exp(-up / 36.0) * (0.75 + 0.25 * fbm(H, W, 6, 2, seed + 1)))[..., None] * np.array([0.07, 0.032, 0.018], F)
    sky = sky + dome
    # soft wisps of cloud low over the horizon: a little darker than the band, their undersides lit warm
    dens = np.zeros((H, W), F)
    edge = np.zeros((H, W), F)
    xs = np.arange(W, dtype=F)
    for k in range(5):
        yk = r.uniform(852, 884)
        th = r.uniform(2.5, 5.0)
        x0 = r.uniform(-200, 600)
        x1 = x0 + r.uniform(250, 600)
        span = sstep(x0, x0 + 120, xs) * sstep(x1, x1 - 120, xs)
        wob = 2.5 * np.sin(xs / r.uniform(140, 260) + r.uniform(0, 6))
        gap = noise1d(r, W, r.uniform(40, 90))(xs)
        dk = (0.35 + 0.65 * sstep(0.3, 0.75, gap)) * span * r.uniform(0.25, 0.5)
        yc = yk + wob
        dens = np.maximum(dens, np.exp(-((Y - yc[None, :]) / th) ** 2) * dk[None, :])
        edge = np.maximum(edge, np.exp(-((Y - yc[None, :] - th * 0.8) / (th * 0.5)) ** 2) * dk[None, :])
    lit = np.exp(-up / 24.0) * (0.35 + 0.65 * az)
    sky = sky * (1 - 0.55 * dens[..., None]) + dens[..., None] * np.array([0.05, 0.035, 0.06], F) \
        + (edge * lit)[..., None] * np.array([0.30, 0.12, 0.06], F)
    # stars: only the brightest show in the blue hour
    n = 80
    sx = r.uniform(30, W - 30, n)
    sy = 24 + 720 * r.random(n) ** 1.3
    mag = r.random(n) ** 3.0
    acc = np.zeros((H, W), F)
    np.add.at(acc, (sy.astype(int), sx.astype(int)), (0.22 + 2.0 * mag).astype(F))
    st = blur(acc, 0.6) * 1.6 + blur(acc, 2.0) * 0.22
    sky = sky + (st * sstep(800, 320, Y))[..., None] * np.array([0.85, 0.9, 1.0], F)
    # the young moon: a thin lit limb towards the set sun (down and to the right), earthshine on the rest
    mx, my, mr = MOON
    dx, dy = X - mx, Y - my
    rr = np.hypot(dx, dy)
    disc = np.clip(mr + 0.5 - rr, 0, 1)
    sdir = np.array([0.50, 0.866])
    u = dx * sdir[0] + dy * sdir[1]
    v = -dx * sdir[1] + dy * sdir[0]
    half = np.sqrt(np.clip(mr * mr - v * v, 0, None))
    litm = np.clip((u - 0.70 * half) * 1.4 + 0.5, 0, 1) * disc
    shade = 0.8 + 0.2 * np.clip(u / mr, 0, 1)
    sky = sky + disc[..., None] * np.array([0.020, 0.024, 0.036], F)
    sky = sky + (litm * shade)[..., None] * np.array([3.0, 2.75, 2.2], F)
    halo = blur(litm, 5.0) * 0.28 + blur(litm, 20.0) * 0.16
    sky = sky + halo[..., None] * np.array([0.9, 0.85, 0.75], F)
    return sky.astype(F)


AIR = an_lin('BE6C3A') * np.array([1.0, 1.0, 1.0], F)       # the dusty air over the far city, lit by it and by the last of the dusk


def an_dof(img):
    """Focus on the middle distance: lights near the horizon open into soft discs, the ground right under us softens a
    little."""
    from designs_w import w_bokeh

    def soften(y0, y1, rad_of_y, rmax):
        part = img[y0:y1].copy()
        levels = [0.0, rmax / 3, rmax * 2 / 3, rmax]
        outs = [part] + [w_bokeh(part, rr) for rr in levels[1:]]
        ys = np.arange(y0, y1, dtype=F)
        lv = np.clip(rad_of_y(ys) / rmax * 3, 0, 3)
        lo = np.floor(lv).astype(int)
        hi = np.minimum(lo + 1, 3)
        fr = (lv - lo)[:, None, None]
        stack = np.stack(outs, 0)
        rows = np.arange(y1 - y0)
        img[y0:y1] = stack[lo, rows] * (1 - fr) + stack[hi, rows] * fr
    soften(int(YH) - 12, int(YH) + 96, lambda ys: 4.2 * sstep(YH + 90, YH + 4, ys) * sstep(YH - 10, YH, ys), 4.2)
    soften(1420, H, lambda ys: 1.3 * sstep(1440, 1600, ys), 1.3)
    return img


# ------------------------------------------------------------------ the design
def d_anwar(seed=161):
    land = Land()
    plan = Plan(seed)
    an_roads(land, plan)
    an_lamps(land, plan, seed + 20)
    an_traffic(land, plan, seed + 30)
    an_highways(land, plan, seed + 40)
    an_features(land, plan, seed + 50)
    an_towers(land, plan, seed + 60)
    small = cv2.resize(land.img, (W, H - Y0), interpolation=cv2.INTER_AREA)
    tz = cv2.resize(air_k(land.depth), (W, H - Y0), interpolation=cv2.INTER_AREA)
    del land
    img = an_sky(seed)
    rows = np.arange(Y0, H)
    below = (rows > YH)[:, None, None]
    img[Y0:] = np.where(below, small + tz[..., None] * AIR, img[Y0:] + small)
    img = an_dof(img)
    bl = np.zeros_like(img)
    for s_, k_ in ((1.0, 0.20), (3.5, 0.12), (12.0, 0.07), (36.0, 0.05)):
        bl += blur(img, s_) * k_
    img = img + bl
    out = an_tone(img)
    X, Y = grid(H, W)
    vig = 1 - 0.14 * np.clip(np.hypot((X - W / 2) / (W * 0.75), (Y - H * 0.42) / (H * 0.62)), 0, 1.5) ** 2.6
    out = out * vig[..., None]
    out = out + (rng(seed + 99).random((H, W)).astype(F) - 0.5)[..., None] * 0.016
    return np.clip(out, 0, 1)
