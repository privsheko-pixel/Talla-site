"""Invitation background, part AO: «بادجات مطرّزة», embroidered patches on the back of a denim jacket (Saudi; birthday,
graduation).

A flat-lay seen from straight above: the back of a well-worn indigo denim jacket, its pointed yoke, panel seams and
waistband topstitched in tobacco-gold thread, carries a collection of custom patches and two enamel pins that celebrate
Saudi things. Up on the shoulders: a round merrowed patch with a brass dallah breathing wisps of steam on a deep green
ground, a falcon in flight cut to its own shape, a finjan pin and a chenille sparkle. Down by the waistband: an arched patch
of a desert sunset with a date palm heavy with dates, a fuzzy chenille Taif rose on cream felt, a woven label of Najdi
crenellations and a crescent-and-star pin; copper buttons on the waistband, a few gold sparkles stitched straight onto
the cloth. Between the two groups the denim is sun-faded and calm, for the text.

Everything is worked at twice the card's size (S = 2, or BADGES_S=1 for quick previews) and brought down at the end.
The denim is a real 3/1 twill: indigo warp floats over ecru weft, ring-dyed yarns whose crests wear pale, slubs, seam
roping and fades. A patch is built flat in its own frame and turned into place (Patch): every stitched area knows its
thread direction (satin stitches run square across a spine, fills lie in rows of staggered stitches) and the threads
are shaded as little cylinders (Kajiya-Kay), so areas stitched in different directions catch the window light
differently, as real embroidery does."""
import os
import numpy as np
import cv2
from scipy.spatial import cKDTree
from kit import H, W, F, C, fbm, blur, rng, hexc, ramp, finish, shift

S = int(os.environ.get('BADGES_S', '2'))
HH, WW = H * S, W * S


def ao_unit(v):
    v = np.asarray(v, F)
    return v / np.linalg.norm(v)


LIGHT = ao_unit((-0.50, -0.64, 0.58))          # a big window up to the left
FILL = ao_unit((0.70, 0.30, 0.65))             # a white card bouncing a little light back from the lower right


def ao_ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def ao_norm(nx, ny, nz):
    n = np.stack([nx, ny, nz], -1).astype(F)
    n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-6)
    return n


def ao_curve(pts, n=12, closed=False):
    """Catmull-Rom curve through a few control points (card px)."""
    p = np.asarray(pts, F)
    p = np.vstack([p[-1:], p, p[:2]]) if closed else np.vstack([p[:1], p, p[-1:]])
    out = []
    for i in range(1, len(p) - 2):
        p0, p1, p2, p3 = p[i - 1], p[i], p[i + 1], p[i + 2]
        for t in np.linspace(0, 1, n, endpoint=False):
            t2, t3 = t * t, t * t * t
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    if not closed:
        out.append(p[-2])
    return np.array(out, F)


def ao_path(pts, step=0.35, closed=False):
    """A polyline resampled every `step` card px: points, arc length, unit tangents, total length."""
    p = np.asarray(pts, F).reshape(-1, 2)
    if closed:
        p = np.vstack([p, p[:1]])
    seg = np.hypot(*np.diff(p, axis=0).T)
    cum = np.concatenate([[0.0], np.cumsum(seg)]).astype(F)
    L = float(cum[-1])
    n = max(3, int(L / step) + 1)
    s = np.linspace(0, L, n, endpoint=not closed).astype(F)
    q = np.stack([np.interp(s, cum, p[:, 0]), np.interp(s, cum, p[:, 1])], 1).astype(F)
    if closed:
        t = np.roll(q, -1, 0) - np.roll(q, 1, 0)
    else:
        t = np.gradient(q, axis=0)
    t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-6)
    return q, s, t, L


def ao_rot(pts, deg, c=(0, 0)):
    a = np.deg2rad(deg)
    p = np.asarray(pts, F).reshape(-1, 2) - np.asarray(c, F)
    return np.stack([p[:, 0] * np.cos(a) - p[:, 1] * np.sin(a), p[:, 0] * np.sin(a) + p[:, 1] * np.cos(a)], 1) + np.asarray(c, F)


# ------------------------------------------------------------------ a patch, built flat in its own frame
class Patch:
    """A patch, label or pin built flat in its own frame (card px, origin at its centre, y down), turned into place
    later. Its light is the window turned back by the patch's own turn, so its shading agrees once it is placed; `zoom`
    draws it bigger on the card (its own pixels stay the card's pixels)."""

    def __init__(self, w, h, rot_deg, seed, zoom=1.0):
        self.S = S * zoom
        self.w, self.h = float(w), float(h)
        self.pw, self.ph = int(np.ceil(w * self.S)), int(np.ceil(h * self.S))
        self.rgb = np.zeros((self.ph, self.pw, 3), F)
        self.a = np.zeros((self.ph, self.pw), F)
        self.z = np.zeros((self.ph, self.pw), F)
        self.rot = float(rot_deg)
        c, s = np.cos(np.deg2rad(rot_deg)), np.sin(np.deg2rad(rot_deg))
        self.L = ao_unit((LIGHT[0] * c + LIGHT[1] * s, -LIGHT[0] * s + LIGHT[1] * c, LIGHT[2]))
        self.Fl = ao_unit((FILL[0] * c + FILL[1] * s, -FILL[0] * s + FILL[1] * c, FILL[2]))
        self.sh = np.array([-self.L[0] / self.L[2], -self.L[1] / self.L[2]], F)
        yy, xx = np.mgrid[0:self.ph, 0:self.pw].astype(F)
        self.X = (xx + 0.5) / self.S - self.w / 2
        self.Y = (yy + 0.5) / self.S - self.h / 2
        self.r = rng(seed)
        self.seed = seed

    # ---- masks (card px, local frame)
    def q(self, pts):
        p = np.asarray(pts, F).reshape(-1, 2)
        return np.round((p + np.array([self.w / 2, self.h / 2], F)) * self.S * 16).astype(np.int32)

    def blank(self):
        return np.zeros((self.ph, self.pw), np.uint8)

    def poly(self, pts):
        m = self.blank()
        cv2.fillPoly(m, [self.q(pts)], 255, cv2.LINE_AA, 4)
        return m.astype(F) / 255

    def disc(self, c, r):
        m = self.blank()
        cv2.circle(m, tuple(int(v) for v in self.q([c])[0]), int(round(r * self.S * 16)), 255, -1, cv2.LINE_AA, 4)
        return m.astype(F) / 255

    def ell(self, c, rx, ry, ang=0.0):
        m = self.blank()
        cv2.ellipse(m, tuple(int(v) for v in self.q([c])[0]), (int(round(rx * self.S * 16)), int(round(ry * self.S * 16))), ang, 0, 360, 255, -1, cv2.LINE_AA, 4)
        return m.astype(F) / 255

    def line(self, pts, w, closed=False):
        m = self.blank()
        cv2.polylines(m, [self.q(pts)], closed, 255, max(1, int(round(w * self.S))), cv2.LINE_AA, 4)
        return m.astype(F) / 255

    def tube(self, pts, w0, w1=None, closed=False):
        """A stroke whose width runs from w0 to w1 along it (a tapering column)."""
        q, s, t, L = ao_path(pts, 0.5, closed)
        w1 = w0 if w1 is None else w1
        wd = w0 + (w1 - w0) * (s / max(L, 1e-6))
        nv = np.stack([-t[:, 1], t[:, 0]], 1)
        a = q + nv * (wd[:, None] / 2)
        b = q - nv * (wd[:, None] / 2)
        m = self.poly(np.vstack([a, b[::-1]]))
        for c, r in ((q[0], wd[0] / 2), (q[-1], wd[-1] / 2)):
            if r > 1.2:
                m = np.maximum(m, self.disc(c, r))
        return m

    def win(self, m, pad=3):
        ys, xs = np.nonzero(m > 0.002)
        if len(ys) == 0:
            return None
        y0, y1 = max(0, ys.min() - pad), min(self.ph, ys.max() + pad + 1)
        x0, x1 = max(0, xs.min() - pad), min(self.pw, xs.max() + pad + 1)
        return (slice(y0, y1), slice(x0, x1))

    # ---- shading
    def contact(self, m, k=0.40, s=1.3, d=1.0):
        """The small soft shadow a raised layer throws on what is already there."""
        dx, dy = int(round(self.sh[0] * d * self.S)), int(round(self.sh[1] * d * self.S))
        a = blur(shift(m, dx, dy), s * self.S) * k * (1 - m)
        self.rgb *= (1 - a[..., None] * np.array([0.95, 0.93, 0.90], F))

    def threads(self, sl, m, dx, dy, u, z, col, shine=0.50, p=9.0, gap=0.25, metal=False, jit=None):
        """Shade threads lying along the unit direction (dx, dy) over mask m (window sl): u is the place across a
        thread (0..1, its two edges at 0 and 1), z the height in card px. Composites over the patch."""
        gy, gx = np.gradient(z)
        gx, gy = gx * self.S, gy * self.S
        tz = gx * dx + gy * dy
        T = ao_norm(dx, dy, tz)
        tilt = (2 * u - 1) * 0.95                              # each thread is a little cylinder
        N = ao_norm(-gx - dy * tilt, -gy + dx * tilt, np.ones_like(z))
        L, Fl = self.L, self.Fl
        dif = np.clip(((N * L).sum(-1) + 0.25) / 1.25, 0, 1)
        dff = np.clip((N * Fl).sum(-1), 0, 1)
        tv = T[..., 2]
        sv = np.sqrt(np.clip(1 - tv * tv, 0, 1))

        def kk(l):
            tl = (T * l).sum(-1)
            return np.clip(np.sqrt(np.clip(1 - tl * tl, 0, 1)) * sv - tl * tv, 0, 1)
        body = np.sin(np.pi * np.clip(u, 0, 1))
        alb = (C(col)[None, None, :] * np.ones_like(z)[..., None]) if isinstance(col, str) else col
        if jit is not None:
            alb = alb * jit[..., None]
        sk, sf = kk(L) ** p, kk(Fl) ** p
        if metal:
            o = alb * (0.16 + 0.55 * dif + 0.10 * dff)[..., None] * (1 - gap * (1 - body) ** 2)[..., None]
            o = o + (sk * 1.25 + sf * 0.35)[..., None] * (alb * 0.75 + 0.30) * (0.25 + 0.75 * body ** 2)[..., None]
        else:
            o = alb * (0.30 + 0.78 * dif + 0.14 * dff)[..., None] * (1 - gap * (1 - body) ** 2)[..., None]
            o = o + ((sk + 0.35 * sf) * shine)[..., None] * (alb * 0.40 + 0.60) * (0.30 + 0.70 * body ** 2)[..., None]
        mm = m[..., None]
        self.rgb[sl] = self.rgb[sl] * (1 - mm) + np.clip(o, 0, 1.2) * mm
        self.a[sl] = np.maximum(self.a[sl], m)
        self.z[sl] = self.z[sl] * (1 - m) + z * m

    def _prof(self, m, edge):
        solid = (m > 0.5).astype(np.uint8)
        dt = cv2.distanceTransform(solid, cv2.DIST_L2, 5).astype(F) / self.S
        return np.sqrt(np.clip(1 - (1 - np.clip(dt / edge, 0, 1)) ** 2, 0, 1)) * np.clip(m * 1.2, 0, 1)

    def satin(self, m, spine, col, pitch=1.7, slant=0.0, closed=False, up=1.3, edge=3.0, split=0.0, shine=0.50,
              p=9.0, metal=False, lift=0.0, cast=True):
        """Satin stitches square across a spine (polyline, card px): each stitch runs from one edge of the area to the
        other, so a curved column fans its threads as real satin does. `slant` turns the stitches (degrees); `split`
        breaks long ones into staggered shorter ones."""
        sl = self.win(m)
        if sl is None:
            return
        if cast:
            self.contact(m, 0.30, 1.0, 0.6 * up)
        mw = m[sl]
        X, Y = self.X[sl], self.Y[sl]
        q, s, t, L = ao_path(spine, 0.3, closed)
        if closed:
            pitch = L / max(1, round(L / pitch))
        _, idx = cKDTree(q).query(np.stack([X.ravel(), Y.ravel()], 1), workers=-1)
        idx = idx.reshape(X.shape)
        tx, ty = t[idx, 0], t[idx, 1]
        nx, ny = -ty, tx
        ar = (X - q[idx, 0]) * nx + (Y - q[idx, 1]) * ny        # along the stitch, from the spine
        sp = s[idx]
        sa, ca = np.sin(np.deg2rad(slant)), np.cos(np.deg2rad(slant))
        dx, dy = nx * ca - tx * sa, ny * ca - ty * sa
        ph = (sp * ca + ar * sa) / pitch
        u = ph % 1.0
        k = np.floor(ph)
        z0 = blur(self.z[sl], 0.8 * self.S) + lift
        z = z0 + up * self._prof(mw, edge)
        jit = 1 + 0.05 * (np.sin(k * 12.9898 + self.seed) * 43758.5453 % 1 - 0.5)
        if split:
            off = (np.sin(k * 78.233 + 1.7) * 43758.5453) % 1
            f = ((ar / split + off) % 1.0)
            dim = np.exp(-(np.minimum(f, 1 - f) / 0.05) ** 2)
            z = z - 0.30 * dim * (mw > 0.5)
        self.threads(sl, mw, dx, dy, u, z, col, shine, p, metal=metal, jit=jit)

    def fill(self, m, col, ang=30.0, pitch=1.6, L=6.5, off=0.27, up=0.7, edge=2.0, shine=0.40, p=8.0, lift=0.0,
             cast=False):
        """A tatami fill: rows of short stitches at one angle, their ends staggered so they draw faint diagonals."""
        sl = self.win(m)
        if sl is None:
            return
        if cast:
            self.contact(m, 0.25, 1.0, 0.6 * up)
        mw = m[sl]
        X, Y = self.X[sl], self.Y[sl]
        dx, dy = np.cos(np.deg2rad(ang)), np.sin(np.deg2rad(ang))
        a = X * dx + Y * dy
        b = -X * dy + Y * dx
        ph = b / pitch
        u = ph % 1.0
        k = np.floor(ph)
        f = (a / L + k * off) % 1.0
        arch = np.sin(np.pi * f) ** 0.5
        z = blur(self.z[sl], 0.8 * self.S) + lift + up * self._prof(mw, edge) + 0.22 * arch
        jit = 1 + 0.045 * ((np.sin(k * 12.9898 + self.seed) * 43758.5453) % 1 - 0.5)
        self.threads(sl, mw, np.full_like(X, dx), np.full_like(X, dy), u, z, col, shine, p, jit=jit)

    def run(self, pts, col, w=1.4, st=4.0, closed=False, up=0.6, shine=0.5):
        """A running (back) stitch along a path: threads lying along it, a hole every `st` card px."""
        m = self.line(pts, w, closed)
        sl = self.win(m)
        if sl is None:
            return
        mw = m[sl]
        X, Y = self.X[sl], self.Y[sl]
        q, s, t, _ = ao_path(pts, 0.3, closed)
        _, idx = cKDTree(q).query(np.stack([X.ravel(), Y.ravel()], 1), workers=-1)
        idx = idx.reshape(X.shape)
        tx, ty = t[idx, 0], t[idx, 1]
        ac = (X - q[idx, 0]) * -ty + (Y - q[idx, 1]) * tx
        u = np.clip(ac / w + 0.5, 0, 1)
        f = (s[idx] / st) % 1.0
        z = blur(self.z[sl], 0.8 * self.S) + up * np.sin(np.pi * f) ** 0.4 * np.sqrt(np.clip(1 - (2 * u - 1) ** 2, 0, 1))
        self.contact(m, 0.25, 0.8, 0.5)
        self.threads(sl, mw, tx, ty, u, z, col, shine, 8.0)

    def outline(self, m, grow):
        """The outline of a mask grown by `grow` card px, as a closed polyline (card px): for shaped borders."""
        solid = (m > 0.5).astype(np.uint8)
        if grow > 0:
            d = cv2.distanceTransform(1 - solid, cv2.DIST_L2, 5).astype(F) / self.S
            solid = (d <= grow).astype(np.uint8)
        elif grow < 0:
            d = cv2.distanceTransform(solid, cv2.DIST_L2, 5).astype(F) / self.S
            solid = (d >= -grow).astype(np.uint8)
        cs, _ = cv2.findContours(solid, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        c = max(cs, key=len)[:, 0, :].astype(F)
        c = (c + 0.5) / self.S - np.array([self.w / 2, self.h / 2], F)
        k = int(round(2 * self.S)) + 1                         # smooth away the pixel steps
        cp = np.vstack([c[-k:], c, c[:k]])
        ker = np.ones(k, F) / k
        c = np.stack([np.convolve(cp[:, 0], ker, 'same'), np.convolve(cp[:, 1], ker, 'same')], 1)[k:-k]
        return c[::max(1, int(round(self.S)))]

    def grow(self, m, d):
        """A mask grown (d > 0) or shrunk (d < 0) by |d| card px, with soft edges."""
        solid = (m > 0.5).astype(np.uint8)
        if d >= 0:
            dist = cv2.distanceTransform(1 - solid, cv2.DIST_L2, 5).astype(F) / self.S
            return np.clip((d - dist) * self.S + 0.5, 0, 1) * (1 - solid) + solid
        dist = cv2.distanceTransform(solid, cv2.DIST_L2, 5).astype(F) / self.S
        return np.clip((dist + d) * self.S + 0.5, 0, 1)

    def chenille(self, m, col, seed, up=3.0, loop=1.5, edge=8.0, fuzz=1.0):
        """Chenille: a pile of little yarn loops, matte and fuzzy, puffed up over its felt."""
        sl = self.win(m, pad=int(4 * self.S))
        mw = m[sl]
        hh, ww = mw.shape
        r = rng(seed)
        n = int(hh * ww / (loop * self.S * 1.25) ** 2)
        imp = np.zeros((hh, ww), F)
        np.add.at(imp, ((r.random(n) * hh).astype(int), (r.random(n) * ww).astype(int)), (0.6 + 0.4 * r.random(n)).astype(F))
        b1 = blur(imp, loop * self.S * 0.50)
        b2 = blur(imp, loop * self.S * 0.22)
        loops = b1 * 1.0 - b2 * 0.30                         # each loop a little ring of yarn
        loops = (loops - loops.mean()) / (loops.std() + 1e-6)
        fib = blur(r.standard_normal((hh, ww)).astype(F), 0.45 * self.S)
        fib = fib / (fib.std() + 1e-6)
        z0 = blur(self.z[sl], 0.8 * self.S)
        z = z0 + up * self._prof(mw, edge) + 0.45 * loops + 0.10 * fib
        gy, gx = np.gradient(blur(z, 0.35 * self.S))
        gx, gy = gx * self.S, gy * self.S
        N = ao_norm(-gx, -gy, np.ones_like(z))
        L = self.L
        ndl = (N * L).sum(-1)
        dif = np.clip((ndl + 0.45) / 1.45, 0, 1)
        dff = np.clip((N * self.Fl).sum(-1), 0, 1)
        c = np.array(C(col), F)
        alb = c[None, None, :] * (1 + 0.05 * fib + 0.05 * loops)[..., None]
        o = alb * (0.30 + 0.80 * dif + 0.12 * dff)[..., None]
        o = o * (1 - (1 - alb) * ((1 - dif) * 0.35)[..., None])            # shade is a deeper version of the yarn
        rim = np.clip(1 - N[..., 2], 0, 1) ** 1.2 * np.clip(-(N[..., 0] * L[0] + N[..., 1] * L[1]) / 0.8, 0, 1)
        o = o + (rim * 0.16)[..., None] * (0.5 + 0.5 * alb)                # fibres catching the light at the turn
        a = mw
        if fuzz:
            solid = (mw > 0.5).astype(np.uint8)
            dout = cv2.distanceTransform(1 - solid, cv2.DIST_L2, 5).astype(F) / self.S
            wf = np.clip(fib * 0.35 + 0.45, 0, 1)
            a = np.maximum(mw, np.exp(-dout / 0.9) * wf * 0.8 * fuzz * (1 - mw))
            o = np.where((mw > 0.5)[..., None], o, alb * 0.85 * (0.75 + 0.3 * dif)[..., None])
        self.contact(mw if False else m, 0.35, 1.6, 1.2)
        self.rgb[sl] = self.rgb[sl] * (1 - a[..., None]) + np.clip(o, 0, 1) * a[..., None]
        self.a[sl] = np.maximum(self.a[sl], a)
        self.z[sl] = self.z[sl] * (1 - mw) + z * mw

    def felt(self, m, col, seed, up=1.4, edge=2.2):
        """Wool felt: a matted tangle of short fibres, matte, its cut edge a little soft."""
        sl = self.win(m, pad=int(3 * self.S))
        mw = m[sl]
        hh, ww = mw.shape
        r = rng(seed)
        nz = r.standard_normal((hh, ww)).astype(F)
        acc = np.zeros((hh, ww), F)
        Lk = int(5 * self.S) | 1
        for i in range(6):
            th = (i + r.random()) * np.pi / 6
            ker = np.zeros((Lk, Lk), F)
            c = Lk // 2
            cv2.line(ker, (int(c - np.cos(th) * c), int(c - np.sin(th) * c)), (int(c + np.cos(th) * c), int(c + np.sin(th) * c)), 1.0, 1)
            ker /= ker.sum()
            acc += cv2.filter2D(nz, -1, ker) * fbm(hh, ww, 6, 2, seed + i) ** 2
        acc = acc / (acc.std() + 1e-6)
        z = blur(self.z[sl], 0.8 * self.S) + up * self._prof(mw, edge) + 0.12 * acc
        gy, gx = np.gradient(blur(z, 0.4 * self.S))
        N = ao_norm(-gx * self.S, -gy * self.S, np.ones_like(z))
        dif = np.clip(((N * self.L).sum(-1) + 0.4) / 1.4, 0, 1)
        c = np.array(C(col), F)
        alb = c[None, None, :] * (1 + 0.045 * acc + 0.03 * (fbm(hh, ww, 10, 3, seed + 9) - 0.5))[..., None]
        o = alb * (0.36 + 0.72 * dif)[..., None]
        solid = (mw > 0.5).astype(np.uint8)
        dout = cv2.distanceTransform(1 - solid, cv2.DIST_L2, 5).astype(F) / self.S
        a = np.maximum(mw, np.exp(-dout / 0.5) * np.clip(acc * 0.3 + 0.4, 0, 1) * 0.6 * (1 - mw))
        self.contact(m, 0.30, 1.2, 0.8)
        self.rgb[sl] = self.rgb[sl] * (1 - a[..., None]) + np.clip(o, 0, 1) * a[..., None]
        self.a[sl] = np.maximum(self.a[sl], a)
        self.z[sl] = self.z[sl] * (1 - mw) + z * mw

    def woven(self, m, pal, idx_img, pw=1.05, pf=1.25, float_=5, up=0.7, edge=1.2):
        """A woven label: weft floats in the pattern's colours (idx_img: a colour index per pixel of the patch)."""
        sl = self.win(m)
        mw = m[sl]
        X, Y = self.X[sl], self.Y[sl]
        ci, ri = np.floor(X / pw), np.floor(Y / pf)
        # the colour of a weft float is the pattern's at the middle of its cell
        cx = ((ci + 0.5) * pw + self.w / 2) * self.S
        cy = ((ri + 0.5) * pf + self.h / 2) * self.S
        ix = np.clip(cx.astype(np.int32), 0, self.pw - 1)
        iy = np.clip(cy.astype(np.int32), 0, self.ph - 1)
        cols = np.array([C(c) for c in pal], F)
        alb = cols[idx_img[iy, ix]]
        u = (Y / pf) % 1.0
        f = (X / (pw * float_) + ri * 0.4) % 1.0
        dim = np.exp(-(np.minimum(f, 1 - f) / 0.06) ** 2)
        z = blur(self.z[sl], 0.8 * self.S) + up * self._prof(mw, edge) - 0.25 * dim
        self.contact(m, 0.30, 1.0, 0.6)
        self.threads(sl, mw, np.ones_like(X), np.zeros_like(X), u, z, alb, 0.30, 7.0, gap=0.18)

    def pin(self, body, enamels, metal='gold', up=2.4, rim=None, dots=None):
        """A soft-enamel pin: a struck metal blank with raised walls, glossy enamel sunk between them. With a rim it
        is a domed button instead, its cap struck with a ring of dots."""
        sl = self.win(body, pad=int(3 * self.S))
        bw = body[sl]
        en_all = np.zeros_like(bw)
        for em, _ in enamels:
            en_all = np.maximum(en_all, em[sl])
        zb = up * self._prof(bw, 1.3)
        if rim is not None:
            X, Y = self.X[sl], self.Y[sl]
            rr = np.hypot(X, Y) / max(1e-3, float(np.sqrt(bw.sum() / np.pi) / self.S))
            zb = up * (0.62 + 0.38 * np.sqrt(np.clip(1 - rr * rr, 0, 1))) * self._prof(bw, 1.0)
            zb = zb + 0.9 * rim[sl] * np.sin(np.pi * np.clip((rr - 0.76) / 0.24, 0, 1))
            zb = zb - 0.45 * blur(dots[sl], 0.3 * self.S)
        z = zb.copy()
        col = np.zeros(bw.shape + (3,), F)
        for em, c in enamels:
            e = em[sl]
            pr = self._prof(e, 2.6)
            ze = up * 0.55 + up * 0.30 * (1 - pr)                 # a meniscus: the enamel climbs the walls
            z = z * (1 - e) + ze * e
            col = col * (1 - e[..., None]) + np.array(C(c), F) * e[..., None]
        z = blur(z, 0.35 * self.S)
        gy, gx = np.gradient(z)
        N = ao_norm(-gx * self.S, -gy * self.S, np.ones_like(z))
        L = self.L
        nz = N[..., 2]
        rx, ry, rz = 2 * nz * N[..., 0], 2 * nz * N[..., 1], 2 * nz * nz - 1
        ck = rx * L[0] + ry * L[1] + rz * L[2]
        cf = rx * self.Fl[0] + ry * self.Fl[1] + rz * self.Fl[2]
        dome = ao_ss(0.0, 1.0, rz)
        dif = np.clip((N * L).sum(-1), 0, 1)
        if metal == 'copper':
            pal = [(0.0, hexc('1F0B05')), (0.2, hexc('52200E')), (0.4, hexc('8C4321')), (0.58, hexc('BC6C3C')),
                   (0.74, hexc('DE9A68')), (0.88, hexc('F5C9A4')), (1.0, hexc('FFF0E4'))]
        elif metal == 'gold':
            pal = [(0.0, hexc('2A1804')), (0.2, hexc('6B4510')), (0.4, hexc('A87726')), (0.58, hexc('D9AC4C')),
                   (0.74, hexc('F2D27E')), (0.88, hexc('FFEDB8')), (1.0, hexc('FFFBEA'))]
        else:
            pal = [(0.0, hexc('1D2024')), (0.25, hexc('4B5058')), (0.5, hexc('8E949C')), (0.72, hexc('C9CED5')),
                   (0.9, hexc('EEF1F4')), (1.0, hexc('FFFFFF'))]
        t = 0.14 + 0.22 * dome + 0.30 * ao_ss(0.35, 0.95, ck) + 0.38 * ao_ss(0.75, 0.98, ck) + 0.18 * ao_ss(0.8, 0.97, cf) + 0.08 * dif
        met = ramp(np.clip(t, 0, 1), pal)
        wrap = np.clip(((N * L).sum(-1) + 0.3) / 1.3, 0, 1)
        fres = 0.05 + 0.95 * np.clip(1 - nz, 0, 1) ** 4
        glaze = col * (0.30 + 0.75 * wrap)[..., None]
        refl = (3.2 * ao_ss(0.90, 0.985, ck) + 0.9 * ao_ss(0.5, 0.95, ck) * fres + 1.2 * ao_ss(0.88, 0.98, cf) * 0.6 + 0.25 * dome * fres)
        glaze = glaze + np.clip(refl, 0, 1.4)[..., None]
        o = met * (1 - en_all[..., None]) + glaze * en_all[..., None]
        self.rgb[sl] = self.rgb[sl] * (1 - bw[..., None]) + np.clip(o, 0, 1) * bw[..., None]
        self.a[sl] = np.maximum(self.a[sl], bw)
        self.z[sl] = self.z[sl] * (1 - bw) + z * bw

    # ---- placing it on the jacket
    def place(self, img, cx, cy, lift=2.0, k=0.50, soft=1.0):
        """Turn the patch into place with its centre at (cx, cy) card px, after throwing its shadow on the denim."""
        a = np.deg2rad(self.rot)
        c, s = np.cos(a), np.sin(a)
        R = np.array([[c, -s], [s, c]], F)
        ctr_l = np.array([self.pw / 2, self.ph / 2], F)
        ctr_g = np.array([cx * S, cy * S], F)
        corners = (np.array([[0, 0], [self.pw, 0], [self.pw, self.ph], [0, self.ph]], F) - ctr_l) @ R.T + ctr_g
        pad = int((lift * 2.5 + 14) * S)
        x0, y0 = int(max(0, np.floor(corners[:, 0].min()) - pad)), int(max(0, np.floor(corners[:, 1].min()) - pad))
        x1, y1 = int(min(WW, np.ceil(corners[:, 0].max()) + pad)), int(min(HH, np.ceil(corners[:, 1].max()) + pad))
        if x1 <= x0 or y1 <= y0:
            return
        t = ctr_g - R @ ctr_l - np.array([x0, y0], F)
        M = np.hstack([R, t[:, None]]).astype(np.float64)
        size = (x1 - x0, y1 - y0)
        rgb = cv2.warpAffine(self.rgb, M, size, flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
        al = cv2.warpAffine(self.a, M, size, flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
        sl = (slice(y0, y1), slice(x0, x1))
        sh = np.array([-LIGHT[0] / LIGHT[2], -LIGHT[1] / LIGHT[2]], F)
        tint = np.array([0.92, 0.90, 0.86], F)
        for d_, s_, k_ in ((0.45 * lift, 0.9 * soft, 0.55 * k), (1.0 * lift, 2.6 * soft, 0.75 * k), (2.2 * lift, 7.0 * soft, 0.35 * k)):
            sa = blur(shift(al, int(round(sh[0] * d_ * S)), int(round(sh[1] * d_ * S))), s_ * S) * k_
            img[sl] *= (1 - (sa * (1 - al))[..., None] * tint)
        img[sl] = img[sl] * (1 - al[..., None]) + rgb * al[..., None]


# ------------------------------------------------------------------ the jacket
def ao_streaks(rows, cols, seed, out_shape):
    a = rng(seed).random((rows, cols)).astype(F)
    return cv2.resize(a, (out_shape[1], out_shape[0]), interpolation=cv2.INTER_CUBIC)


YOKE = ((-10.0, 104.0), (450.0, 158.0), (910.0, 104.0))     # the pointed yoke seam across the shoulders
BAND = 1500.0                                               # the top of the waistband


def ao_yoke_y(x):
    return np.interp(x, [p[0] for p in YOKE], [p[1] for p in YOKE])


def ao_panel_x(y, side):
    """The two panel seams running down the back from the yoke to the waistband, a touch closer at the waist."""
    t = np.clip((y - 150.0) / (BAND - 150.0), 0, 1)
    return 450.0 + side * (352.0 - 22.0 * t)


def ao_jacket(seed, calm):
    """The back of a well-worn denim jacket: a right-hand 3/1 twill of indigo warp over ecru weft, its seams raised and
    worn pale along their ridges (roping), faded by the sun where the text sits (calm, 0..1)."""
    r = rng(seed)
    yy, xx = np.mgrid[0:HH, 0:WW].astype(F)
    X = (xx + 0.5) / S
    Y = (yy + 0.5) / S
    del xx, yy
    # ---- relief (card px of height) and extra wear from the seams
    rel = np.zeros((HH, WW), F)
    wadd = np.zeros((HH, WW), F)
    groove = np.zeros((HH, WW), F)
    rope_n = fbm(HH, WW, 30, 2, seed + 11) - 0.5
    # the yoke: a felled seam, its allowance a raised strip above the seam line
    d = (Y - ao_yoke_y(X)) * 0.993
    rel += 0.9 * ao_ss(-19.0, -14.5, d) * (1 - ao_ss(-1.0, 0.2, d))
    crest = np.exp(-((d + 1.8) / 2.2) ** 2) + 0.7 * np.exp(-((d + 16.5) / 2.4) ** 2)
    wadd += 0.42 * crest * (0.45 + 0.55 * (0.5 + 0.5 * np.sin((X - 0.4 * Y) / 6.5 + 4 * rope_n)))
    groove += np.exp(-((d - 0.5) / 0.9) ** 2)
    # the panel seams
    for side in (-1, 1):
        d = (X - ao_panel_x(Y, side)) * side * -1.0             # > 0 toward the middle of the back
        on = ao_ss(150.0, 175.0, Y) * (1 - ao_ss(BAND - 4, BAND + 2, Y))
        rel += 0.8 * ao_ss(-17.0, -12.5, d) * (1 - ao_ss(-1.0, 0.2, d)) * on
        crest = (np.exp(-((d + 1.8) / 2.2) ** 2) + 0.6 * np.exp(-((d + 14.5) / 2.4) ** 2)) * on
        wadd += 0.40 * crest * (0.45 + 0.55 * (0.5 + 0.5 * np.sin((Y + 0.4 * X) / 6.5 + 4 * rope_n)))
        groove += np.exp(-((d - 0.5) / 0.9) ** 2) * on
    # the waistband: a doubled band, its top a folded edge; the back gathers into it in little puckers
    d = Y - BAND
    rel += 1.3 * ao_ss(-0.6, 1.4, d)
    wadd += 0.50 * np.exp(-((d - 2.0) / 2.6) ** 2) * (0.5 + 0.5 * np.sin(X / 6.0 + 4 * rope_n))
    groove += 0.9 * np.exp(-((d + 0.6) / 1.0) ** 2)
    puck = np.exp(np.minimum(d, 0) / 16.0) * (d < 0)
    pk = np.sin(X / 13.0 + 5 * (fbm(HH, WW, 12, 2, seed + 12) - 0.5))
    rel += 0.9 * puck * np.clip(pk, 0, 1) ** 2
    wadd += 0.18 * puck * np.clip(pk, 0, 1) ** 3
    # soft folds of a jacket laid flat, kept out of the calm middle
    folds = (fbm(HH, WW, 2.2, 3, seed + 13) - 0.5)
    rel += 5.0 * folds * (1 - calm)
    del d, crest, puck, pk, rope_n
    # ---- the weave
    Xw = X + (fbm(HH, WW, 2.5, 3, seed) - 0.5) * 7.0 + (fbm(HH, WW, 70, 2, seed + 14) - 0.5) * 0.9
    Yw = Y + (fbm(HH, WW, 2.5, 3, seed + 1) - 0.5) * 7.0 + (fbm(HH, WW, 70, 2, seed + 15) - 0.5) * 0.9
    pw, pf = 1.50, 2.15
    gi, gj = Xw / pw, Yw / pf
    del Xw, Yw
    i, j = np.floor(gi), np.floor(gj)
    fx, fy = gi - i, gj - j
    del gi, gj
    nf = int(H / pf) + 16
    bars = (rng(seed + 16).random(nf).astype(F) - 0.5)
    wbar = bars[np.clip(j.astype(np.int32) + 8, 0, nf - 1)]          # a few weft picks a little thicker or paler
    k = np.mod(i + j, 4.0)                     # 0: the weft shows; 1..3: along a warp float
    weft = (k < 0.5).astype(F)
    t = np.clip((k - 1 + fy) / 3.0, 0, 1)
    hw = np.sqrt(np.clip(1 - (2 * fx - 1) ** 2, 0, 1)) * (0.55 + 0.45 * np.sin(np.pi * t) ** 0.6)
    hf = np.sqrt(np.clip(1 - (2 * fy - 1) ** 2, 0, 1)) * 0.55
    hgt = hw * (1 - weft) + hf * weft
    del t, fy, fx, hw, hf, k, j
    # every warp yarn its own depth of indigo, and slubs (thick, pale stretches) along it
    nw = int(W / pw) + 16
    ii = np.clip(i.astype(np.int32) + 8, 0, nw - 1)
    del i
    dye = (r.random(nw).astype(F) - 0.5)
    slub = ao_streaks(int(H / 7), nw, seed + 2, (HH, nw)) - 0.5
    slub = np.sign(slub) * np.abs(slub * 2) ** 2.2 * 0.5
    slub2 = ao_streaks(int(H / 2.5), nw, seed + 3, (HH, nw)) - 0.5
    yv = dye[ii] * 0.8 + np.take_along_axis(slub, ii, 1) * 1.6 + np.take_along_axis(slub2, ii, 1) * 0.6
    del slub, slub2, ii
    # ---- wear: a sun-faded middle, a broad mottle, the seams' ridges, darker toward the edges
    mott = fbm(HH, WW, 3.5, 5, seed + 4) - 0.5
    mott2 = fbm(HH, WW, 14, 3, seed + 5) - 0.5
    wear = 0.30 + 0.50 * mott * (1 - 0.6 * calm) + 0.20 * mott2 * (1 - 0.5 * calm) + 0.26 * calm + wadd
    cx, cy = X / W - 0.5, Y / H - 0.5
    wear = wear - 0.55 * np.clip(np.hypot(cx * 1.6, cy * 1.1) - 0.36, 0, 1) ** 1.2
    wear = wear + 0.10 * np.clip(rel, 0, None) * (1 - calm)
    wear = np.clip(wear, 0, 1)
    del mott, mott2, cx, cy, wadd
    # ---- colour
    w = np.clip(wear + 0.15 * yv + 0.05 * wbar, 0, 1)
    ind = ramp(w, [(0.0, hexc('111E3B')), (0.45, hexc('223D6C')), (0.75, hexc('35588E')), (1.0, hexc('5E82B6'))])
    crest = np.clip(hgt, 0, 1) ** 3 * (1 - weft)
    core = np.array(C('#A9BFDD'), F)
    ind = ind + (core - ind) * (crest * (0.08 + 0.40 * w) * np.clip(0.85 + 0.9 * yv, 0.2, 1.8))[..., None]
    ind = ind * (1 - 0.22 * yv * (1 - 0.45 * calm))[..., None]
    ecru = np.array(C('#D5D3C9'), F)
    wf = ecru * (0.66 + 0.30 * np.clip(hgt / 0.55, 0, 1))[..., None] * (1 - 0.22 * (1 - w))[..., None]
    wf = wf * 0.62 + ind * 0.38
    col = ind * (1 - weft[..., None]) + wf * weft[..., None]
    del ind, wf, w, crest, wbar
    # the twill's own relief and the seams' and folds', lit by the window: the twill quieter where the text sits
    amp = 1.0 - 0.5 * calm
    th = blur(hgt, 0.35 * S) * 0.9 * amp + blur(rel, 1.0 * S)
    gy, gx = np.gradient(th)
    gx, gy = gx * S, gy * S
    lit = np.clip(1 + (-gx * LIGHT[0] - gy * LIGHT[1]) * 0.55, 0.45, 1.6)
    col = col * lit[..., None]
    col = col * (0.84 + 0.16 * np.clip(hgt, 0, 1) ** 0.7 * amp + 0.16 * (1 - amp))[..., None]
    col = col * (1 - 0.55 * np.clip(blur(groove, 0.5 * S), 0, 1))[..., None]
    return col.astype(F)


def ao_topstitch(img, path, seed, col='#D6963C', st=6.6, gap=2.5, w=1.75):
    """Heavy topstitching thread along a path (card px): each stitch a little twisted cord sunk at its two holes."""
    q, s, _, L = ao_path(path, 0.25)
    r = rng(seed)
    x0, y0 = int(max(0, (q[:, 0].min() - 8) * S)), int(max(0, (q[:, 1].min() - 8) * S))
    x1, y1 = int(min(WW, (q[:, 0].max() + 8) * S)), int(min(HH, (q[:, 1].max() + 8) * S))
    if x1 <= x0 or y1 <= y0:
        return
    sl = (slice(y0, y1), slice(x0, x1))
    m = np.zeros((y1 - y0, x1 - x0), np.uint8)
    holes = np.zeros_like(m)
    th = max(1, int(round(w * S)))

    def pt(v):
        return (int(round((np.interp(v, s, q[:, 0]) * S - x0) * 16)), int(round((np.interp(v, s, q[:, 1]) * S - y0) * 16)))
    pos = r.uniform(0, st)
    while pos + st < L:
        ln = st + r.normal(0, 0.25)
        a, b = pt(pos + 0.35), pt(pos + ln - 0.35)
        cv2.line(m, a, b, 255, th, cv2.LINE_AA, 4)
        for p_ in (pt(pos), pt(pos + ln)):
            cv2.circle(holes, p_, int(0.9 * S * 16), 255, -1, cv2.LINE_AA, 4)
        pos += ln + gap
    tm = m.astype(F) / 255
    ho = holes.astype(F) / 255
    sub = img[sl]
    sub *= (1 - 0.40 * blur(ho, 0.5 * S))[..., None]
    sh = blur(shift(tm, int(round(0.6 * S)), int(round(0.9 * S))), 0.7 * S) * 0.50
    sub *= (1 - sh * (1 - tm))[..., None]
    z = blur(tm, 0.5 * S) * 1.3 * S
    gy, gx = np.gradient(z)
    n = ao_norm(-gx, -gy, np.ones_like(z))
    d = np.clip(((n * LIGHT).sum(-1) + 0.3) / 1.3, 0, 1)
    ply = fbm(y1 - y0, x1 - x0, 90, 2, seed + 1) - 0.5
    o = np.array(C(col), F) * (0.50 + 0.62 * d + 0.25 * ply)[..., None]
    hv = ao_unit(LIGHT + np.array([0, 0, 1], F))
    o = o + (np.clip((n * hv).sum(-1), 0, 1) ** 20 * 0.22)[..., None]
    img[sl] = sub * (1 - tm[..., None]) + np.clip(o, 0, 1) * tm[..., None]


def ao_lin(c, ang, half=260.0):
    """A straight spine through c, square to stitches lying at `ang` degrees: every stitch of the area lies that way."""
    a = np.deg2rad(ang)
    t = np.array([-np.sin(a), np.cos(a)], F)
    c = np.asarray(c, F)
    return [c - t * half, c + t * half]


def ao_star4(c, r, fat=0.12, rot=0.0, n=96, ry=None):
    """A four-point sparkle: an astroid (sharp tips, hollow sides), fattened a little toward a circle."""
    t = np.linspace(0, 2 * np.pi, n, endpoint=False)
    ry = r if ry is None else ry
    x = (np.cos(t) ** 3 * (1 - fat) + np.cos(t) * fat) * r
    y = (np.sin(t) ** 3 * (1 - fat) + np.sin(t) * fat) * ry
    return ao_rot(np.stack([x, y], 1), rot) + np.asarray(c, F)


# ------------------------------------------------------------------ the patches
def mk_dallah(rot, seed, zoom=1.0):
    """A round patch with a merrowed edge: a brass dallah breathing steam, on a deep green fill."""
    R = 124.0
    P = Patch(2 * R + 4, 2 * R + 4, rot, seed, zoom)
    ground = P.disc((0, 0), R - 8)
    P.fill(ground, '#145E3E', ang=44 - rot, pitch=1.9, L=7.0, up=0.5, shine=0.30)
    k, ox, oy = 0.88, 17.0, 4.0

    def T(pts):
        return np.asarray(pts, F).reshape(-1, 2) * k + np.array([ox, oy], F)
    GOLD_, DEEP_, LITE_, LINE_ = '#E8B24A', '#CB8B2B', '#F7D57E', '#5B3512'
    # the long beak of a spout, rising from low on the belly
    sp = T(ao_curve([(-34, 50), (-56, 42), (-72, 26), (-82, 4), (-88, -18), (-91, -33)], 8))
    P.satin(P.tube(sp, 22 * k, 4.0 * k), sp, DEEP_, slant=10, edge=3.0, up=1.2)
    # the handle
    hd = T(ao_curve([(20, -20), (44, -22), (58, -4), (56, 24), (40, 46)], 8))
    P.satin(P.tube(hd, 8 * k, 7 * k), hd, DEEP_, edge=2.6, up=1.2)
    # the belly, stitched in two halves that meet in the middle, so one half catches the window and one does not
    belly = T(ao_curve([(0, 12), (-22, 12), (-42, 28), (-53, 52), (-46, 74), (-30, 86), (0, 86), (30, 86), (46, 74),
                        (53, 52), (42, 28), (22, 12)], 8, closed=True))
    bm = P.poly(belly)
    xm = T([(0, 0)])[0][0]
    left = bm * np.clip((xm - P.X) * P.S + 0.5, 0, 1)
    right = bm * np.clip((P.X - xm) * P.S + 0.5, 0, 1)
    P.satin(left, ao_lin(T([(-26, 50)])[0], -58), GOLD_, edge=3.5, up=1.5, split=11)
    P.satin(right, ao_lin(T([(26, 50)])[0], -122), GOLD_, edge=3.5, up=1.5, split=11)
    band = T(ao_curve([(-50, 38), (-25, 44), (0, 46), (25, 44), (50, 38)], 8))
    P.satin(P.tube(band, 7 * k) * bm, band, '#B5442A', edge=2.0, up=0.6, lift=1.2)
    foot = T([(-31, 84), (31, 84), (37, 94), (-37, 94)])
    P.satin(P.poly(foot), ao_lin(T([(0, 89)])[0], 90), LITE_, edge=2.0, up=1.2)
    # the waist and the flared mouth, the rim, the tall lid with its knob and finial
    neck = T(ao_curve([(-21, 14), (-15, 0), (-17, -12), (-29, -26), (29, -26), (17, -12), (15, 0), (21, 14)], 6))
    P.satin(P.poly(neck), ao_lin(T([(0, -6)])[0], 0), GOLD_, edge=3.0, up=1.3)
    rim = T([(-33, -24), (33, -24), (31, -33), (-31, -33)])
    P.satin(P.poly(rim), ao_lin(T([(0, -28)])[0], 90), LITE_, edge=2.0, up=1.3, lift=0.4)
    lid = T(ao_curve([(-23, -32), (-17, -44), (-9, -58), (0, -68), (9, -58), (17, -44), (23, -32)], 8))
    lm = P.poly(lid)
    P.satin(lm * np.clip((xm - P.X) * P.S + 0.5, 0, 1), ao_lin(T([(-8, -48)])[0], -60), GOLD_, edge=2.6, up=1.4)
    P.satin(lm * np.clip((P.X - xm) * P.S + 0.5, 0, 1), ao_lin(T([(8, -48)])[0], -120), GOLD_, edge=2.6, up=1.4)
    ring2 = T([(-16, -45), (16, -45), (14, -50), (-14, -50)])
    P.satin(P.poly(ring2), ao_lin(T([(0, -47)])[0], 90), LITE_, edge=1.5, up=0.8, lift=1.0)
    P.satin(P.disc(T([(0, -72)])[0], 5.5 * k), ao_lin(T([(0, -72)])[0], 0), LITE_, edge=2.5, up=1.4)
    fin = T([(0, -76), (0, -92)])
    P.satin(P.tube(fin, 3.6 * k, 1.4 * k), fin, DEEP_, edge=1.5, up=1.0)
    for path, cl in ((belly, True), (neck, False), (lid, False)):
        P.run(path, LINE_, w=1.3, st=3.5, closed=cl)
    # steam: two soft wisps rising from the spout
    for pts, w0, w1 in (([(-91, -44), (-97, -56), (-90, -68), (-96, -80), (-91, -92)], 6.0, 1.8),
                        ([(-78, -48), (-82, -57), (-76, -66), (-80, -76)], 4.4, 1.5)):
        st = T(ao_curve(pts, 10))
        P.satin(P.tube(st, w0 * k, w1 * k), st, '#F6F2EA', edge=1.8, up=0.9)
    # a little gold sparkle
    P.satin(P.poly(ao_star4((64, -60), 15, 0.10)), ao_lin((64, -60), 45 - rot), '#F2C75C', edge=1.4, up=0.9, metal=True)
    P.satin(P.poly(ao_star4((80, -30), 7, 0.10)), ao_lin((80, -30), 45 - rot), '#F2C75C', edge=1.0, up=0.7, metal=True)
    # the merrowed edge: an overlocked rope of thread wrapped round the rim
    ring = P.disc((0, 0), R) * (1 - P.disc((0, 0), R - 11))
    circ = [(np.cos(a) * (R - 5.5), np.sin(a) * (R - 5.5)) for a in np.linspace(0, 2 * np.pi, 240, endpoint=False)]
    P.satin(ring, circ, '#F3E6CC', pitch=1.5, slant=18, closed=True, edge=5.5, up=2.6, shine=0.45)
    return P


def mk_falcon(rot, seed, zoom=1.0):
    """A falcon in flight seen from above, wings spread, cut to its own shape and edged in a cream satin border. Its
    feathers are stitched along their length, as an embroiderer lays them."""
    P = Patch(370, 250, rot, seed, zoom)
    # local frame: the falcon flies toward -y, wings along x
    lead = [(12, -40), (46, -52), (86, -60), (124, -54), (158, -38), (172, -31)]
    trail = [(172, -31), (150, -17), (130, -9), (108, -3), (86, 4), (62, 9), (38, 12), (14, 14)]
    covl = [(14, -22), (48, -30), (86, -36), (112, -38)]
    parts = []
    for sgn in (1, -1):
        def M(pts):
            p = np.asarray(pts, F).reshape(-1, 2).copy()
            p[:, 0] *= sgn
            return p
        prim = []
        roots = [(90, -48), (93, -41), (95, -34), (96, -27), (96, -20)]
        tips = [(174, -31), (160, -19), (143, -10), (125, -4), (108, 1)]
        for (rx, ry), (tx, ty) in zip(roots, tips):
            mid = ((rx + tx) / 2 + 2, (ry + ty) / 2 - 3)
            prim.append(M(ao_curve([(rx, ry), mid, (tx, ty)], 8)))
        sec = []
        for x in (22, 37, 52, 67, 82, 96):
            y0 = np.interp(x, [p[0] for p in covl], [p[1] for p in covl]) + 2
            y1 = np.interp(x, [p[0] for p in trail[::-1]], [p[1] for p in trail[::-1]]) + 4
            sec.append(M([(x, y0), (x + 4, y1)]))
        cov = M(ao_curve(lead[:5], 6).tolist() + ao_curve(covl[::-1], 6).tolist())
        parts.append((prim, sec, cov, M(lead[:5]), M(covl)))
    body = ao_curve([(0, -62), (11, -54), (16, -36), (16, -12), (12, 16), (7, 38), (0, 46), (-7, 38), (-12, 16),
                     (-16, -12), (-16, -36), (-11, -54)], 6, closed=True)
    tail_f = [[(0, 30), (-18, 100)], [(0, 30), (-6, 104)], [(0, 30), (6, 104)], [(0, 30), (18, 100)]]
    head = ao_curve([(0, -84), (9, -78), (12, -66), (9, -55), (0, -52), (-9, -55), (-12, -66), (-9, -78)], 6, closed=True)
    sil = P.poly(body) + P.poly(head)
    for prim, sec, cov, _, _ in parts:
        sil = np.maximum(sil, P.poly(cov))
        for f in prim:
            sil = np.maximum(sil, P.tube(f, 17, 5))
        for f in sec:
            sil = np.maximum(sil, P.tube(f, 17, 19))
    for f in tail_f:
        sil = np.maximum(sil, P.tube(f, 12, 16))
    sil = np.maximum(sil, P.poly([(0, -93), (-6, -82), (6, -82)]))
    sil = np.clip(sil, 0, 1)
    full = P.grow(P.grow(sil, 9.0), -3.0)                       # a smooth outline round the bird
    P.fill(full, '#9CCFE6', ang=30 - rot, pitch=1.8, L=6.5, up=0.4)
    # the tail, barred, its feathers stitched along their length
    for i, f in enumerate(tail_f):
        P.satin(P.tube(f, 12, 16), f, '#8D6B4C' if i % 2 else '#7E5F43', slant=90, edge=2.6, up=1.1, split=9)
    for yb in (60, 78):
        bar = P.poly([(-30, yb), (30, yb), (30, yb + 6), (-30, yb + 6)]) * sil * (P.Y > 34)
        P.satin(bar, ao_lin((0, yb + 3), 90), '#3E2C22', edge=1.4, up=0.5, lift=1.0, cast=False)
    tip = P.poly([(-30, 93), (30, 93), (30, 112), (-30, 112)]) * sil * (P.Y > 34)
    P.satin(tip, ao_lin((0, 98), 90), '#EFE2C6', edge=1.4, up=0.5, lift=1.0, cast=False)
    # the wings: secondaries and primaries first, the coverts over their roots
    for prim, sec, cov, lead_, covl_ in parts:
        for i, f in enumerate(sec):
            P.satin(P.tube(f, 17, 19), f, '#6E4932' if i % 2 else '#7C553B', slant=90, edge=3.0, up=1.4, split=8)
        for i, f in enumerate(prim[::-1]):
            P.satin(P.tube(f, 17, 5), f, '#3F2D23' if i % 2 else '#4B362B', slant=90, edge=2.6, up=1.5, split=10)
        P.satin(P.poly(cov), lead_, '#B07A45', edge=3.5, up=1.6, slant=-8)
        P.run(ao_curve(covl_.tolist(), 8), '#EBD8B4', w=1.6, st=3.2)
    # body and head
    bm = P.poly(body)
    P.satin(bm * (P.X < 0), ao_lin((-8, -10), -62), '#8F5E38', edge=4.0, up=1.8, split=10)
    P.satin(bm * (P.X >= 0), ao_lin((8, -10), -118), '#8F5E38', edge=4.0, up=1.8, split=10)
    hm = P.poly(head)
    P.satin(hm * (P.X < 0), ao_lin((-5, -68), -62), '#46342A', edge=3.0, up=1.9)
    P.satin(hm * (P.X >= 0), ao_lin((5, -68), -118), '#46342A', edge=3.0, up=1.9)
    P.satin(P.poly([(0, -94), (-6.5, -82), (6.5, -82)]), ao_lin((0, -86), 0), '#E9B23C', edge=1.4, up=1.2)
    P.satin(P.poly([(0, -95), (-2.6, -90), (2.6, -90)]), ao_lin((0, -92), 0), '#3B3634', edge=0.8, up=0.6, lift=0.8)
    # the border: a cream satin edge round the whole shape
    ring = full * (1 - P.grow(full, -5.0))
    P.satin(ring, P.outline(full, -2.5), '#EDA93C', pitch=1.5, closed=True, edge=2.6, up=2.0, shine=0.45)
    return P


def mk_arch(rot, seed, zoom=1.0):
    """An arched patch of a desert sunset: banded sky, a big sun sinking behind the dunes, a date palm heavy with
    dates, all in a green merrowed edge."""
    w2, top, bot = 112.0, -150.0, 150.0
    rr = w2
    cy0 = top + rr
    P = Patch(2 * w2 + 6, bot - top + 6, rot, seed, zoom)

    def arch_pts(inset):
        a = np.linspace(np.pi, 2 * np.pi, 90)
        r_ = rr - inset
        arc = np.stack([np.cos(a) * r_, cy0 + np.sin(a) * r_], 1)
        return np.vstack([[(-w2 + inset, bot - inset)], arc, [(w2 - inset, bot - inset)]])
    shape = P.poly(arch_pts(0))
    inner = P.poly(arch_pts(9))
    # the sky in bands, each a fill of horizontal stitches
    yb = [-160, -70, -28, 8, 160]
    cols = ['#9B7BD0', '#EE6E95', '#F58A5E', '#F8B556']
    for i in range(4):
        band = inner * np.clip((P.Y - yb[i]) * P.S + 0.5, 0, 1) * np.clip((yb[i + 1] - P.Y) * P.S + 0.5, 0, 1)
        P.fill(band, cols[i], ang=-2, pitch=1.8, L=7.5, up=0.45)
    # a retro sun sinking behind the dunes, its lower half cut by bands of sky
    sc, srad = (32.0, 40.0), 41.0
    sun = P.disc(sc, srad) * inner
    for yg, hg in ((20.0, 3.2), (30.0, 4.4), (41.0, 5.8)):
        y0 = sc[1] - srad + yg + srad * 0.55
        sun = sun * (1 - np.clip((P.Y - y0) * P.S + 0.5, 0, 1) * np.clip((y0 + hg - P.Y) * P.S + 0.5, 0, 1))
    P.satin(sun, ao_lin(sc, 72 - rot), '#FFEFB5', edge=2.4, up=1.2, split=12)
    # the dunes: a far one in deep orange, and a near one whose sharp ridge parts a sunlit face from a shaded one
    xs = np.linspace(-w2 - 4, w2 + 4, 48)
    far_top = 64 - 20 * np.exp(-((xs + 34) / 64) ** 2) + 5 * np.sin(xs / 34 + 0.6)
    far = P.poly(np.vstack([np.stack([xs, far_top], 1), [(w2 + 4, 170), (-w2 - 4, 170)]])) * inner
    P.fill(far, '#DD7A36', ang=12, pitch=1.8, L=6.5, up=0.6, cast=True)
    peak = (34.0, 80.0)
    near_top = np.where(xs < peak[0], peak[1] + (118 - peak[1]) * np.clip((peak[0] - xs) / (peak[0] + w2 + 4), 0, 1) ** 1.6,
                        peak[1] + (100 - peak[1]) * np.clip((xs - peak[0]) / (w2 + 4 - peak[0]), 0, 1) ** 1.3)
    near = P.poly(np.vstack([np.stack([xs, near_top], 1), [(w2 + 4, 170), (-w2 - 4, 170)]])) * inner
    ridge = ao_curve([peak, (24, 104), (2, 130), (-24, 160)], 8)
    lit = P.poly(np.vstack([ridge, [(-w2 - 10, 170), (-w2 - 10, 60)]]))
    P.fill(near * lit, '#F7C66C', ang=-16, pitch=1.8, L=6.5, up=0.7, cast=True)
    P.fill(near * (1 - lit), '#C4662C', ang=28, pitch=1.8, L=6.5, up=0.7)
    P.run(ridge, '#FBE3B2', w=1.6, st=3.0)
    # the date palm: a leaning trunk, a crown of fronds, clusters of dates
    trunk = ao_curve([(-58, 150), (-56, 90), (-50, 30), (-42, -26)], 8)
    P.satin(P.tube(trunk, 13, 9), trunk, '#7A4A28', slant=32, edge=2.6, up=1.4)
    for t in np.linspace(0.06, 0.92, 11):
        i = int(t * (len(trunk) - 1))
        c = trunk[i]
        P.run([(c[0] - 6, c[1] + 1), (c[0] + 6, c[1] - 1)], '#4E2D17', w=1.1, st=12)
    crown = np.array([-42.0, -30.0], F)
    for j, (ang, L_, droop) in enumerate(((-172, 72, 32), (-146, 66, 26), (-118, 50, 14), (-88, 44, 8), (-58, 58, 18),
                                          (-26, 70, 30), (4, 64, 32), (158, 58, 30))):
        a = np.deg2rad(ang)
        tip = crown + np.array([np.cos(a), np.sin(a)], F) * L_ + np.array([0, droop], F)
        mid = crown + np.array([np.cos(a), np.sin(a)], F) * L_ * 0.55 + np.array([0, -abs(np.cos(a)) * 10], F)
        pts = ao_curve([crown, mid, tip], 12)
        P.satin(P.tube(pts, 12, 1.6) * inner, pts, '#2E8A4F' if j % 2 else '#3FA35E', slant=50 if np.cos(a) < 0 else -50,
                edge=2.0, up=1.2)
    P.satin(P.disc(crown, 6.5), ao_lin(crown, 0), '#2A6E3E', edge=2.0, up=1.4)
    r = rng(seed + 5)
    for (cx_, cy_) in ((-55.0, -18.0), (-31.0, -17.0)):
        for i_ in range(11):
            x = cx_ + r.normal(0, 1) * (4.2 - i_ * 0.25)
            y = cy_ + i_ * 1.6 + r.normal(0, 0.8)
            P.satin(P.ell((x, y), 3.0, 3.6, r.uniform(0, 180)), ao_lin((x, y), r.uniform(0, 180)),
                    '#E07A22' if r.random() < 0.55 else '#93401A', edge=1.2, up=1.0)
    # the merrowed edge
    ring = shape * (1 - inner)
    P.satin(ring, arch_pts(4.5), '#1F7A4D', pitch=1.5, slant=18, closed=True, edge=4.5, up=2.5, shine=0.45)
    return P


def mk_rose(rot, seed, zoom=1.0):
    """A chenille Taif rose: a cupped bloom on a stem with two leaves, its pile puffy and fuzzy, the petals drawn into
    it in a deeper rose chain stitch, all sewn on cream felt."""
    P = Patch(240, 270, rot, seed, zoom)
    head = ao_curve([(-46, -78), (-29, -94), (-12, -86), (1, -98), (16, -88), (33, -95), (49, -76), (57, -52),
                     (53, -26), (40, -4), (20, 9), (0, 13), (-20, 9), (-40, -4), (-53, -26), (-57, -52)], 6, closed=True)
    stem = ao_curve([(0, 6), (-3, 40), (-7, 76), (-6, 108)], 8)
    leaves = []
    for (x0, y0, x1, y1, bend) in ((-4, 52, -74, 30, 0.30), (-5, 80, 64, 62, -0.30)):
        L_ = np.hypot(x1 - x0, y1 - y0)
        ux, uy = (x1 - x0) / L_, (y1 - y0) / L_
        tt = np.linspace(0, 1, 30)
        wdt = 19 * np.sin(np.pi * tt) ** 0.85
        bow = bend * 34 * np.sin(np.pi * tt)
        cxs, cys = x0 + ux * L_ * tt - uy * bow, y0 + uy * L_ * tt + ux * bow
        s1_ = np.stack([cxs - uy * wdt, cys + ux * wdt], 1)
        s2_ = np.stack([cxs + uy * wdt, cys - ux * wdt], 1)
        leaves.append((np.vstack([s1_, s2_[::-1]]), np.stack([cxs, cys], 1)))
    hm = P.poly(head)
    sm = P.tube(stem, 10, 8)
    lm = [P.poly(l) for l, _ in leaves]
    allm = np.clip(hm + sm + lm[0] + lm[1], 0, 1)
    felt = P.grow(P.grow(allm, 13.0), -3.0)
    P.felt(felt, '#FBF3E3', seed + 1, up=1.5)
    P.chenille(sm, '#3F8C42', seed + 2, up=1.8, edge=4.0)
    for j, ((_, mid), m_) in enumerate(zip(leaves, lm)):
        P.chenille(m_, '#4C9A4A', seed + 3 + j, up=2.3, edge=7.0)
        P.satin(P.tube(mid[3:-4], 2.6), mid[3:-4], '#2C6532', slant=45, edge=1.0, up=0.6, lift=0.6, cast=False)
    P.chenille(hm, '#EF7AA0', seed + 7, up=3.4, edge=12.0)
    DEEP = '#A9285A'
    lines = [
        ao_curve([(-30, -68), (-14, -80), (6, -80), (24, -72), (30, -60)], 10),          # the cup's open rim
        ao_curve([(-18, -62), (-4, -72), (12, -66), (12, -54), (0, -50), (-8, -58), (0, -62)], 10),   # the curled heart
        ao_curve([(-32, -58), (-28, -38), (-12, -26), (10, -26), (28, -38), (34, -56)], 10),  # the inner cupped petal
        ao_curve([(-50, -50), (-44, -22), (-26, -4), (-4, 4)], 10),                       # the outer left petal
        ao_curve([(52, -48), (48, -24), (32, -8), (12, 2)], 10),                          # the outer right petal
    ]
    for ln in lines:
        P.satin(P.tube(ln, 4.0, 3.2), ln, DEEP, slant=45, edge=1.4, up=0.8, lift=0.8, cast=False)
    P.run(P.outline(felt, -4.0), '#E5D3B8', w=1.3, st=4.5, closed=True, up=0.4)
    return P


def mk_label(rot, seed, zoom=1.0):
    """A woven label: Najdi crenellations top and bottom, a row of diamonds between, its ends folded under."""
    lw, lh = 290.0, 50.0
    P = Patch(lw + 8, lh + 8, rot, seed, zoom)
    idx = np.zeros((P.ph, P.pw), np.uint8)
    hw, hh = lw / 2, lh / 2

    def put(pts, v):
        cv2.fillPoly(idx, [P.q(pts)], int(v), cv2.LINE_8, 4)
    step = 17.0
    xs = np.arange(-hw - step, hw + step, step)
    for x in xs:
        # stepped triangles (crenellations) hanging from the top edge and standing on the bottom edge
        for sgn, y0, v in ((1, -hh, 1), (-1, hh, 2)):
            pts = [(x, y0), (x + step, y0)]
            for kk in range(1, 4):
                ins = kk * step / 8
                pts += [(x + step - ins, y0 + sgn * (kk - 1) * 4.3), (x + step - ins, y0 + sgn * kk * 4.3)]
            pts += [(x + step / 2 + 0.01, y0 + sgn * 13.5)]
            pts += [(x + step / 2 - 0.01, y0 + sgn * 13.5)]
            for kk in range(3, 0, -1):
                ins = kk * step / 8
                pts += [(x + ins, y0 + sgn * kk * 4.3), (x + ins, y0 + sgn * (kk - 1) * 4.3)]
            put(pts, v)
    for i, x in enumerate(np.arange(-hw + 8.5, hw, step)):
        put([(x, -6.5), (x + 6.5, 0), (x, 6.5), (x - 6.5, 0)], 3 if i % 2 else 4)
    put([(-hw, -hh), (hw, -hh), (hw, -hh + 2.2), (-hw, -hh + 2.2)], 5)
    put([(-hw, hh - 2.2), (hw, hh - 2.2), (hw, hh), (-hw, hh)], 5)
    pal = ['#F3E8D2', '#B02F2B', '#1E6A45', '#E8A93A', '#2B2523', '#B02F2B']
    m = P.poly([(-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh)])
    P.woven(m, pal, idx)
    # the folded ends: a soft roll of the cloth and a crease
    for sgn in (-1, 1):
        d = (hw - sgn * P.X) if sgn > 0 else (hw + P.X)
        roll = np.exp(-((d - 2.2) / 1.6) ** 2) * m
        crease = np.exp(-((d - 0.4) / 0.6) ** 2) * m
        P.rgb *= (1 - 0.30 * crease)[..., None]
        P.rgb = P.rgb + (0.10 * roll)[..., None] * (1 - np.clip(P.rgb, 0, 1))
        P.run([(sgn * (hw - 6), -hh + 3), (sgn * (hw - 6), hh - 3)], '#EADBC0', w=1.2, st=3.6, up=0.4)
    return P


def mk_finjan(rot, seed, zoom=1.0):
    """A soft-enamel pin: a finjan with a turquoise band and three gold wisps of steam."""
    P = Patch(100, 112, rot, seed, zoom)
    cup = ao_curve([(-31, -12), (-29, 0), (-24, 12), (-15, 21), (0, 23), (15, 21), (24, 12), (29, 0), (31, -12)], 8)
    cm = P.poly(cup)
    foot = P.poly([(-14, 20), (14, 20), (16, 29), (-16, 29)])
    steam = []
    for x0 in (-11, 0, 11):
        pts = ao_curve([(x0, -18), (x0 - 4, -26), (x0 + 3, -34), (x0 - 2, -44)], 8)
        steam.append(P.tube(pts, 3.4, 2.0))
    body = np.clip(cm + foot + sum(steam), 0, 1)
    inner = P.grow(cm, -2.2) * (P.Y > -9.5)
    band = inner * np.clip((P.Y - 1.0) * P.S + 0.5, 0, 1) * np.clip((9.5 - P.Y) * P.S + 0.5, 0, 1)
    wall = P.grow(band, 1.4)
    white = inner * (1 - wall)
    dots = sum(P.disc((x, 5.2), 1.6) for x in (-18, -9, 0, 9, 18)) * band
    P.pin(body, [(white, '#F8F4EA'), (P.grow(band, -1.1) * (1 - P.grow(dots, 1.0)), '#20A59D'), (dots, '#E2453C')])
    return P


def mk_crescent(rot, seed, zoom=1.0):
    """A soft-enamel pin: a white crescent hugging a saffron star."""
    P = Patch(104, 104, rot, seed, zoom)
    outer = P.disc((0, 0), 40)
    inner = P.disc((13, -9), 33)
    cres = outer * (1 - inner)
    sc = np.array([13, -9], F) + np.array([-0.55, 0.83], F) * 22.0
    star = []
    for i in range(10):
        a = -np.pi / 2 + i * np.pi / 5 + 0.25
        rr = 15 if i % 2 == 0 else 6.2
        star.append((sc[0] + rr * np.cos(a), sc[1] + rr * np.sin(a)))
    sm = P.poly(star)
    body = np.clip(P.grow(cres, 1.0) + P.grow(sm, 1.6), 0, 1)
    P.pin(body, [(P.grow(cres, -2.0) * (1 - P.grow(sm, 1.8)), '#F7F2E4'), (P.grow(sm, -0.6), '#F4B52E')])
    return P


def mk_spark(rot, seed, zoom=1.0):
    """A chenille sparkle in sunny yellow on white felt."""
    P = Patch(120, 120, rot, seed, zoom)
    st = ao_star4((0, 0), 42, 0.06, ry=52)
    sm = P.poly(st)
    felt = P.grow(P.grow(sm, 9.0), -2.5)
    P.felt(felt, '#FBF6EC', seed + 1, up=1.3)
    P.chenille(sm, '#F6C437', seed + 2, up=2.8, edge=7.0)
    P.run(P.outline(felt, -3.5), '#E7DCC8', w=1.2, st=4.2, closed=True, up=0.4)
    return P


def mk_twinkle(rot, seed, zoom=1.0):
    """A little sparkle stitched straight onto the denim in gold metallic thread."""
    P = Patch(40, 40, rot, seed, zoom)
    P.satin(P.poly(ao_star4((0, 0), 15, 0.08, ry=17)), ao_lin((0, 0), 52 - rot), '#F0C35A', edge=1.3, up=0.9, metal=True,
            cast=False)
    return P


def mk_button(rot, seed, zoom=1.0):
    """A copper shank button on the waistband: a domed cap with a rolled rim and a ring of tiny struck dots."""
    P = Patch(40, 40, rot, seed, zoom)
    body = P.disc((0, 0), 13.5)
    rim = body * (1 - P.disc((0, 0), 10.5))
    dots = sum(P.disc((7.6 * np.cos(a), 7.6 * np.sin(a)), 0.9) for a in np.linspace(0, 2 * np.pi, 16, endpoint=False))
    P.pin(body, [], metal='copper', up=3.0, rim=rim, dots=dots * (1 - rim))
    return P


# ------------------------------------------------------------------ the card
def d_badges():
    seed = 4107
    yy = (np.arange(HH, dtype=F) + 0.5) / S
    calm = (ao_ss(500.0, 640.0, yy) * (1 - ao_ss(1010.0, 1140.0, yy)))[:, None] * np.ones((1, WW), F)
    img = ao_jacket(seed, calm)
    # a photograph's softness on the yarns (and a little more where the text sits): the twill stays, the fizz goes
    k = (0.65 * calm)[..., None]
    img = blur(img, 0.55 * S) * (1 - k) + blur(img, 0.90 * S) * k
    del calm, k
    # topstitching: twin rows along the yoke, down the panel seams and along the waistband
    xs = np.linspace(-12, 912, 300)
    for k, off in enumerate((-5.0, -12.0)):
        ao_topstitch(img, np.stack([xs, ao_yoke_y(xs) + off], 1), seed + 20 + k)
    ys = np.linspace(150, BAND - 3, 300)
    for side in (-1, 1):
        for k, off in enumerate((-5.0, -12.0)):
            ao_topstitch(img, np.stack([ao_panel_x(ys, side) - side * off, ys], 1), seed + 30 + k + 3 * side)
    for k, off in enumerate((6.0, 13.0)):
        ao_topstitch(img, [(-12, BAND + off), (912, BAND + off)], seed + 40 + k)
    # the patches, pins and label, from the back of the pile to the front
    for name, cx, cy, rot, lift, zoom in (('twinkle', 758, 476, 8, 0.6, 1.0), ('twinkle', 452, 118, -6, 0.6, 0.8),
                                          ('twinkle', 126, 1132, 4, 0.6, 0.9),
                                          ('button', 132, 1552, 0, 2.2, 1.0), ('button', 768, 1552, 30, 2.2, 1.0),
                                          ('falcon', 302, 270, 14, 2.0, 1.15), ('dallah', 640, 282, 8, 2.4, 1.18),
                                          ('spark', 150, 410, 12, 2.0, 1.0), ('finjan', 516, 418, -14, 3.4, 1.4),
                                          ('label', 630, 1188, -8, 1.4, 1.12), ('arch', 246, 1322, -6, 2.4, 1.12),
                                          ('rose', 632, 1354, 9, 2.4, 1.15), ('crescent', 384, 1196, 16, 3.4, 1.22)):
        P = globals()['mk_' + name](rot, seed + len(name) * 7 + cx, zoom)
        P.place(img, cx, cy, lift=lift)
    out = cv2.resize(np.clip(img, 0, 1), (W, H), interpolation=cv2.INTER_AREA)
    return finish(out, 0.12, 0.003, seed + 40)
