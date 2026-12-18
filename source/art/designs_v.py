"""Invitation backgrounds, part V: a desert rose of gypsum crystal on rippled sand at dusk (Saudi; engagement,
newborn), the lid of a Khan el-Khalili box inlaid with mother-of-pearl stars, bone and ebony (Egyptian; wedding,
gathering), and a pair of flamingos at dawn on a khor, their necks curving into a heart (Emirati; katb ketab, henna)."""
import numpy as np
import cv2
from PIL import Image, ImageDraw
from kit import *  # noqa: F401,F403
from kit import H, W, C, F, fbm, blur, comp, grid, rng, hexc, ramp, norm01, normals, star_points, finish
from lib import tile_fbm, bevel
from designs_g import sstep
from designs_j import crspline, unit3
from designs_l import blur_xy

# ------------------------------------------------------------------ Saudi: a desert rose on rippled sand at dusk
ROSE_HZ = 940.0                          # the horizon on the card (px)
ROSE_F = 1200.0                          # focal length (px)
ROSE_PITCH = 21.0                        # the camera looks down this much (degrees)
ROSE_Z0 = 2.35                           # how far ahead the cluster stands (it is about one unit across)
ROSE_EYE = ROSE_Z0 * np.tan(np.radians(19.5))
ROSE_FOCUS = float(np.hypot(ROSE_Z0, ROSE_EYE))
ROSE_BOKEH = 40.0                        # blur on the card (px) = ROSE_BOKEH * |1/focus - 1/distance|
ROSE_SUN = unit3((-0.78, 0.50, -0.36))   # toward the sun: low, from the left and a little in front
ROSE_SUNC = np.array([1.0, 0.75, 0.50], F)
ROSE_SKYC = np.array([0.67, 0.60, 0.71], F)
ROSE_BOUNCE = np.array([1.0, 0.71, 0.52], F)


def rose_C(h):
    return np.array(hexc(h), F) / 255.0


def rose_tex(t, u, v):
    """Bilinear lookup in a square tiling texture at texture coordinates u, v (1 = one tile)."""
    n = t.shape[0]
    x = (u % 1.0) * n
    y = (v % 1.0) * n
    x0 = np.floor(x).astype(np.int32)
    y0 = np.floor(y).astype(np.int32)
    fx = (x - x0).astype(F)
    fy = (y - y0).astype(F)
    x0 %= n
    y0 %= n
    x1 = (x0 + 1) % n
    y1 = (y0 + 1) % n
    return t[y0, x0] * (1 - fx) * (1 - fy) + t[y0, x1] * fx * (1 - fy) + t[y1, x0] * (1 - fx) * fy + t[y1, x1] * fx * fy


class rose_Cam:
    """Pinhole camera at (0, eye, 0) looking along +z, tipped down; the lens is shifted so the horizon sits at ROSE_HZ."""

    def __init__(self, ss):
        p = np.radians(ROSE_PITCH)
        self.f = ROSE_F * ss
        self.fwd = np.array([0, -np.sin(p), np.cos(p)], F)
        self.up = np.array([0, np.cos(p), np.sin(p)], F)
        self.right = np.array([1, 0, 0], F)
        self.cx = W * ss / 2
        self.cy = (ROSE_HZ + ROSE_F * np.tan(p)) * ss
        self.eye = np.array([0, ROSE_EYE, 0], F)

    def dirs(self, x0, y0, x1, y1):
        ys, xs = np.mgrid[y0:y1, x0:x1].astype(F)
        a = (xs + 0.5 - self.cx) / self.f
        b = (ys + 0.5 - self.cy) / self.f
        d = a[..., None] * self.right - b[..., None] * self.up + self.fwd
        return d / np.linalg.norm(d, axis=-1, keepdims=True)

    def rays(self, x0, y0, x1, y1):
        return self.eye, self.dirs(x0, y0, x1, y1).reshape(-1, 3)

    def project(self, P):
        v = np.asarray(P, F) - self.eye
        z = v @ self.fwd
        return self.cx + self.f * (v @ self.right) / z, self.cy - self.f * (v @ self.up) / z


class rose_Ground:
    """Wind ripples (gentle windward slope, steep lee) bent by noise, and low mounds of sand round the crystals."""

    def __init__(self, seed):
        self.w1 = tile_fbm(512, 5, 4, seed)
        self.w2 = tile_fbm(512, 9, 3, seed + 1)
        self.patch = tile_fbm(512, 4, 3, seed + 2)
        self.lam = 0.078
        b = np.radians(58.0)
        self.c, self.s = np.cos(b), np.sin(b)
        self.mounds = []

    def ripple(self, x, z):
        ph = (x * self.c + z * self.s) / self.lam
        ph = ph + 3.4 * (rose_tex(self.w1, x * 0.2, z * 0.2) - 0.5) + 0.55 * (rose_tex(self.w2, x * 0.7 + 0.3, z * 0.7) - 0.5)
        p = ph % 1.0
        rise = 0.74
        h = np.where(p < rise, p / rise, (1 - p) / (1 - rise))
        h = h * h * (3 - 2 * h)
        amp = 0.0085 * (0.5 + 0.9 * sstep(0.32, 0.62, rose_tex(self.patch, x * 0.25, z * 0.25)))
        return h * amp

    def mound(self, x, z):
        m = np.zeros_like(x)
        for (mx, mz, mh, mr) in self.mounds:
            m = m + mh * np.exp(-((x - mx) ** 2 + (z - mz) ** 2) / (mr * mr))
        return m

    def height(self, x, z):
        m = self.mound(x, z)
        return m + self.ripple(x, z) * np.clip(1 - m / 0.04, 0.3, 1)

    def __call__(self, x, z):
        return self.height(x, z)

    def grad(self, x, z, eps=0.0018):
        hx = (self.height(x + eps, z) - self.height(x - eps, z)) / (2 * eps)
        hz = (self.height(x, z + eps) - self.height(x, z - eps)) / (2 * eps)
        return hx, hz


# ------------------------------------------------------------------ blades of crystal: flat lenses with wavy rims
def rose_blade(c, n, R, th, r, tint, grp, core, wav=0.055):
    n = unit3(n)
    a = np.array([0, 1, 0], F) if abs(n[1]) < 0.9 else np.array([1, 0, 0], F)
    e1 = unit3(np.cross(n, a))
    e2 = np.cross(n, e1).astype(F)
    k = np.arange(2, 9).astype(F)
    amp = (r.normal(0, 1, len(k)) * wav / k ** 0.7).astype(F)
    ph = (r.random(len(k)) * 2 * np.pi).astype(F)
    return dict(c=np.array(c, F), n=n, e1=e1, e2=e2, R=float(R), th=float(th), amp=amp, ph=ph, k=k,
                tint=np.array(tint, F), grp=grp, core=np.array(core, F), off=r.random(2).astype(F))


def rose_rad(b, phi):
    return b['R'] * (1 + (b['amp'][None, :] * np.cos(b['k'][None, :] * phi[:, None] + b['ph'][None, :])).sum(1))


def rose_hit(O, D, b, ground):
    """Rays against one blade, a flattened spheroid (radius R(angle), half thickness th/2): nearest hit and its normal."""
    c = b['c'].astype(np.float64)
    e1, e2, n = (b[k].astype(np.float64) for k in ('e1', 'e2', 'n'))
    O = np.asarray(O, np.float64)
    D = D.astype(np.float64)
    Oc = O - c
    ou, ov, ow = Oc @ e1, Oc @ e2, Oc @ n
    du, dv, dw = D @ e1, D @ e2, D @ n
    h = b['th'] / 2
    steep = np.abs(dw) > 0.06
    tm = np.where(steep, -ow / np.where(steep, dw, 1.0), -(ou * du + ov * dv) / np.maximum(du * du + dv * dv, 1e-12))
    pu, pv, pw = ou + tm * du, ov + tm * dv, ow + tm * dw
    R = rose_rad(b, np.arctan2(pv, pu))
    su, sv, sw = pu / R, pv / R, pw / h
    xu, xv, xw = du / R, dv / R, dw / h
    a = xu * xu + xv * xv + xw * xw
    bb = su * xu + sv * xv + sw * xw
    cc = su * su + sv * sv + sw * sw - 1
    disc = bb * bb - a * cc
    t = tm + (-bb - np.sqrt(np.maximum(disc, 0))) / a
    ok = (disc >= 0) & (t > 1e-3)
    u, v, w = ou + t * du, ov + t * dv, ow + t * dw
    N = (u / R ** 2)[:, None] * e1 + (v / R ** 2)[:, None] * e2 + (w / h ** 2)[:, None] * n
    N /= np.linalg.norm(N, axis=1, keepdims=True)
    P = O + t[:, None] * D
    hit = ok & (P[:, 1] > ground(P[:, 0], P[:, 2]))
    return hit, t.astype(F), N.astype(F), (np.hypot(u, v) / R).astype(F), u.astype(F), v.astype(F)


def rose_raster(blades, proj, rays, box, ground):
    """Z-buffer of a set of blades over a pixel box. proj(points) -> px, py; rays(box) -> origins, directions."""
    x0, y0, x1, y1 = box
    hh, ww = y1 - y0, x1 - x0
    zb = np.full(hh * ww, np.inf, F)
    bid = np.full(hh * ww, -1, np.int32)
    NN = np.zeros((hh * ww, 3), F)
    qq = np.zeros(hh * ww, F)
    uu = np.zeros(hh * ww, F)
    vv = np.zeros(hh * ww, F)
    ang = np.linspace(0, 2 * np.pi, 40, endpoint=False).astype(F)
    for i, b in enumerate(blades):
        ring = b['c'] + 1.3 * b['R'] * (np.cos(ang)[:, None] * b['e1'] + np.sin(ang)[:, None] * b['e2'])
        ring = np.concatenate([ring + b['n'] * b['th'], ring - b['n'] * b['th']])
        px, py = proj(ring)
        bx0, bx1 = max(x0, int(np.floor(px.min())) - 2), min(x1, int(np.ceil(px.max())) + 2)
        by0, by1 = max(y0, int(np.floor(py.min())) - 2), min(y1, int(np.ceil(py.max())) + 2)
        if bx1 <= bx0 or by1 <= by0:
            continue
        O, D = rays(bx0, by0, bx1, by1)
        hit, t, N, q, u, v = rose_hit(O, D, b, ground)
        ys, xs = np.mgrid[by0 - y0:by1 - y0, bx0 - x0:bx1 - x0]
        idx = (ys * ww + xs).ravel()
        m = hit & (t < zb[idx])
        sel = idx[m]
        zb[sel] = t[m]
        bid[sel] = i
        NN[sel] = N[m]
        qq[sel] = q[m]
        uu[sel] = u[m]
        vv[sel] = v[m]
    sh = (hh, ww)
    return dict(zb=zb.reshape(sh), bid=bid.reshape(sh), N=NN.reshape(sh + (3,)), q=qq.reshape(sh), u=uu.reshape(sh), v=vv.reshape(sh))


class rose_Light:
    """An orthographic depth map seen from the sun, for the shadows of the crystals on themselves and on the sand."""

    def __init__(self, blades, ground, res=1600):
        self.lz = (-ROSE_SUN).astype(F)
        self.lx = unit3(np.cross(np.array([0, 1, 0], F), self.lz))
        self.ly = np.cross(self.lz, self.lx).astype(F)
        pts = np.concatenate([b['c'] + b['R'] * 1.3 * np.array([[1, 1, 1], [-1, -1, -1], [1, -1, 1], [-1, 1, -1]], F) for b in blades])
        a, c = pts @ self.lx, pts @ self.ly
        pad = 0.05
        self.a0, self.c0 = a.min() - pad, c.min() - pad
        span = max(a.max() - a.min(), c.max() - c.min()) + 2 * pad
        self.k = res / span
        self.res = res
        buf = rose_raster(blades, self.proj, self.rays, (0, 0, res, res), ground)
        self.depth = np.where(np.isfinite(buf['zb']), buf['zb'] - 40.0, np.inf).astype(F)

    def proj(self, P):
        P = np.asarray(P, F)
        return (P @ self.lx - self.a0) * self.k, (P @ self.ly - self.c0) * self.k

    def rays(self, x0, y0, x1, y1):
        ys, xs = np.mgrid[y0:y1, x0:x1].astype(F)
        a = (xs.ravel() + 0.5) / self.k + self.a0
        c = (ys.ravel() + 0.5) / self.k + self.c0
        O = a[:, None] * self.lx + c[:, None] * self.ly - 40.0 * self.lz
        return O, np.broadcast_to(self.lz, O.shape)

    def lit(self, P, soft=2.0, bias=0.012, pen=40.0):
        """Fraction of the sun that reaches each point (N,3): soft-edged, wider the further the shadow falls."""
        px, py = self.proj(P)
        d = P @ self.lz
        n = self.res
        out = np.ones(len(P), F)
        inside = (px > -40) & (px < n + 40) & (py > -40) & (py < n + 40)
        if not inside.any():
            return out
        px, py, d = px[inside], py[inside], d[inside]
        dm = self.depth
        r = rng(5)
        bsum = np.zeros(len(px), F)
        bcnt = np.zeros(len(px), F)
        for ox, oy in r.normal(0, 1, (12, 2)).astype(F) * 7:
            xi = np.clip((px + ox).astype(np.int32), 0, n - 1)
            yi = np.clip((py + oy).astype(np.int32), 0, n - 1)
            z = dm[yi, xi]
            blk = z < d - bias
            bsum += np.where(blk, z, 0)
            bcnt += blk
        gap = np.where(bcnt > 0, d - bsum / np.maximum(bcnt, 1), 0)
        rad = np.clip(soft + gap * pen * self.k / 100.0, soft, 30.0)
        lit = np.zeros(len(px), F)
        offs = r.normal(0, 0.6, (24, 2)).astype(F)
        for ox, oy in offs:
            xi = np.clip((px + ox * rad).astype(np.int32), 0, n - 1)
            yi = np.clip((py + oy * rad).astype(np.int32), 0, n - 1)
            lit += dm[yi, xi] >= d - bias
        out[inside] = lit / len(offs)
        return out


class rose_Foot:
    """How much of the sky the crystals hide from the sand around their feet, seen from above."""

    def __init__(self, blades, ground, n=700):
        self.x0, self.x1 = -2.0, 2.0
        self.z0, self.z1 = ROSE_Z0 - 2.4, ROSE_Z0 + 3.2
        acc = np.zeros((n, n), F)
        rr = np.sqrt(np.linspace(0.02, 1, 9))
        aa = np.linspace(0, 2 * np.pi, 40, endpoint=False)
        for b in blades:
            pts = b['c'] + (rr[:, None, None] * b['R']) * (np.cos(aa)[None, :, None] * b['e1'] + np.sin(aa)[None, :, None] * b['e2'])
            pts = pts.reshape(-1, 3)
            hgt = pts[:, 1] - ground(pts[:, 0], pts[:, 2])
            wgt = np.clip(1 - hgt / 0.16, 0, 1) * (hgt > -0.03) * b['R'] ** 2 * 900
            ix = ((pts[:, 0] - self.x0) / (self.x1 - self.x0) * n).astype(int)
            iz = ((pts[:, 2] - self.z0) / (self.z1 - self.z0) * n).astype(int)
            ok = (ix >= 0) & (ix < n) & (iz >= 0) & (iz < n) & (wgt > 0)
            np.add.at(acc, (iz[ok], ix[ok]), wgt[ok])
        cell = (self.x1 - self.x0) / n
        self.ao = np.clip(blur(acc, 0.05 / cell) * 0.9 + blur(acc, 0.016 / cell) * 0.6, 0, 1)
        self.n = n

    def __call__(self, x, z):
        ix = np.clip(((x - self.x0) / (self.x1 - self.x0) * self.n).astype(int), 0, self.n - 1)
        iz = np.clip(((z - self.z0) / (self.z1 - self.z0) * self.n).astype(int), 0, self.n - 1)
        inside = (x > self.x0) & (x < self.x1) & (z > self.z0) & (z < self.z1)
        return np.where(inside, self.ao[iz, ix], 0)


# ------------------------------------------------------------------ the rosettes
def rose_rosette(r, C0, axis, s, layers, tint, grp, out, twist=0.09):
    a = unit3(axis)
    ref = np.array([0, 0, 1], F) if abs(a[2]) < 0.9 else np.array([1, 0, 0], F)
    xa = unit3(np.cross(a, ref))
    ya = np.cross(a, xa)
    ang0 = r.random() * 2 * np.pi
    C0 = np.array(C0, F)
    for (nb, R, rho, h, alpha) in layers:
        off = r.random() * 2 * np.pi
        for j in range(nb):
            th_ = ang0 + off + j * 2 * np.pi / nb + r.normal(0, 0.16)
            rr = np.cos(th_) * xa + np.sin(th_) * ya
            al = np.radians(alpha + r.normal(0, 4.5))
            n = np.cos(al) * rr - np.sin(al) * a + np.cross(a, rr) * r.normal(0, twist)
            Rb = R * s * (1 + r.normal(0, 0.10))
            c = C0 + (rho * s * (1 + r.normal(0, 0.08))) * rr + (h * s) * a
            tn = np.array(tint, F) * (1 + r.normal(0, 0.03, 3)).astype(F)
            out.append(rose_blade(c, n, Rb, 0.020 * s + 0.006, r, tn, grp, C0))


def rose_cluster(r):
    """The main cluster (group 1), a rosette out of focus behind it (group 0) and one in front (group 2)."""
    bl = []
    Z0 = ROSE_Z0
    rosy = rose_C('E8AE8B')
    tan = rose_C('E2AB80')
    pale = rose_C('EEC39F')
    main = [(4, 0.095, 0.015, 0.07, 22), (6, 0.135, 0.06, 0.045, 34), (8, 0.170, 0.11, 0.01, 48), (10, 0.195, 0.17, -0.03, 61), (11, 0.205, 0.23, -0.08, 72)]
    rose_rosette(r, (0.0, 0.26, Z0), (0.02, 1, -0.58), 1.0, main, rosy, 1, bl)
    side = [(4, 0.09, 0.015, 0.06, 22), (6, 0.13, 0.06, 0.03, 38), (8, 0.16, 0.12, -0.01, 54), (9, 0.17, 0.18, -0.05, 68)]
    rose_rosette(r, (-0.47, 0.17, Z0 + 0.16), (-0.8, 1, -0.3), 0.8, side, tan, 1, bl)
    rose_rosette(r, (0.46, 0.14, Z0 - 0.04), (0.85, 1, -0.5), 0.72, side, pale, 1, bl)
    # the base: bigger, flatter blades half in the sand that hold the rosettes together
    for i in range(16):
        a = r.random() * 2 * np.pi
        rad = 0.18 + 0.34 * r.random()
        c = (np.cos(a) * rad * 1.3, 0.02 + 0.05 * r.random(), Z0 + np.sin(a) * rad * 0.65 + 0.05)
        n = unit3((r.normal(0, 1), 0.5 + r.random(), r.normal(0, 1)))
        bl.append(rose_blade(c, n, 0.13 + 0.10 * r.random(), 0.026, r, tan * (0.93 + 0.08 * r.random()), 1, (0.0, 0.1, Z0)))
    # a few broken blades and pebbles lying on the sand
    for i in range(9):
        a = r.random() * 2 * np.pi
        rad = 0.72 + 0.4 * r.random()
        c = (np.cos(a) * rad * 1.05, 0.010, Z0 + np.sin(a) * rad * 0.5 - 0.12)
        n = unit3((r.normal(0, 0.35), 1, r.normal(0, 0.35)))
        bl.append(rose_blade(c, n, 0.022 + 0.03 * r.random(), 0.014, r, pale * (0.95 + 0.06 * r.random()), 1, c))
    for i in range(24):
        a = r.random() * 2 * np.pi
        rad = 0.55 + 0.75 * r.random() ** 0.8
        R = 0.009 + 0.012 * r.random() ** 2
        c = (np.cos(a) * rad * 1.1, R * 0.45, Z0 + np.sin(a) * rad * 0.6 - 0.05)
        n = unit3((r.normal(0, 0.4), 1, r.normal(0, 0.4)))
        tone = rose_C(['D8B190', 'C9A07E', 'E4C2A2', 'BF9575', 'EDD0B2'][int(r.integers(0, 5))])
        bl.append(rose_blade(c, n, R, R * 1.35, r, tone, 1, c, wav=0.12))
    # out of focus: one further back on the right, one close in front on the left
    small = [(4, 0.09, 0.015, 0.06, 22), (6, 0.13, 0.06, 0.03, 38), (8, 0.16, 0.12, -0.01, 54), (9, 0.17, 0.18, -0.05, 68)]
    rose_rosette(r, (1.02, 0.12, Z0 + 2.3), (0.3, 1, -0.4), 0.85, small, tan, 0, bl)
    rose_rosette(r, (-0.40, 0.07, Z0 - 0.82), (-0.4, 1, -0.5), 0.55, small, rosy, 2, bl)
    return bl


def rose_mounds(ground):
    ground.mounds = [(0.0, ROSE_Z0 + 0.05, 0.05, 0.46), (-0.44, ROSE_Z0 + 0.16, 0.03, 0.26), (0.44, ROSE_Z0 - 0.04, 0.028, 0.24),
                     (1.02, ROSE_Z0 + 2.3, 0.03, 0.26), (-0.40, ROSE_Z0 - 0.82, 0.03, 0.2)]


# ------------------------------------------------------------------ shading the crystals
def rose_shade_blades(cam, buf, blades, box, light, ground, texs, sand_depth):
    x0, y0, x1, y1 = box
    hit = buf['bid'] >= 0
    bid = np.where(hit, buf['bid'], 0)
    D = cam.dirs(x0, y0, x1, y1)
    t = np.where(hit, buf['zb'], 0)
    P = cam.eye + t[..., None] * D
    Nn = np.array([b['n'] for b in blades], F)[bid]
    E1 = np.array([b['e1'] for b in blades], F)[bid]
    E2 = np.array([b['e2'] for b in blades], F)[bid]
    TINT = np.array([b['tint'] for b in blades], F)[bid]
    CORE = np.array([b['core'] for b in blades], F)[bid]
    OFF = np.array([b['off'] for b in blades], F)[bid]
    RB = np.array([b['R'] for b in blades], F)[bid]
    u, v, q = buf['u'], buf['v'], buf['q']
    N = buf['N']
    grain, gx, gy, mott, mx, my, spk, dots = texs
    tu = u * 2.5 + OFF[..., 0]
    tv = v * 2.5 + OFF[..., 1]
    g = rose_tex(grain, tu, tv)
    bx = rose_tex(gx, tu, tv)
    by = rose_tex(gy, tu, tv)
    lu = u * 0.8 + OFF[..., 1] * 3
    lv = v * 0.8 + OFF[..., 0] * 3
    mo = rose_tex(mott, lu, lv)
    wx = rose_tex(mx, lu, lv)
    wy = rose_tex(my, lu, lv)
    dk = rose_tex(dots, tu * 0.7, tv * 0.7)
    N = N + (1.0 * bx + 1.5 * wx)[..., None] * E1 + (1.0 * by + 1.5 * wy)[..., None] * E2
    N = N / np.linalg.norm(N, axis=-1, keepdims=True)
    face = Nn * np.sign(-(Nn * D).sum(-1))[..., None]          # the blade's side we see
    # albedo: sandy, with darker grains and inclusions, paler thin edges, and sand settled on what faces up
    alb = TINT * (0.90 + 0.28 * (mo - 0.5))[..., None] * (0.92 + 0.22 * (g - 0.5))[..., None]
    alb = alb * (1 - 0.16 * sstep(0.64, 0.92, dk))[..., None]
    edge = sstep(0.80, 1.0, q) * (RB > 0.03)
    alb = alb * (1 - 0.32 * edge[..., None]) + rose_C('F4DEC4') * (0.32 * edge[..., None])
    dust = sstep(0.55, 0.95, N[..., 1]) * sstep(0.40, 0.70, g) * 0.5
    alb = alb * (1 - dust[..., None]) + rose_C('EAC39C') * dust[..., None]
    # light
    flat = P.reshape(-1, 3)
    vis = np.ones(len(flat), F)
    m = hit.ravel()
    vis[m] = light.lit(flat[m], soft=1.5, bias=0.010, pen=22.0)
    vis = vis.reshape(hit.shape)
    ndl = (N * ROSE_SUN).sum(-1)
    sun = np.clip((ndl + 0.16) / 1.16, 0, 1) * vis
    back = np.clip(-(face * ROSE_SUN).sum(-1), 0, 1)
    thin = 0.22 + 0.78 * sstep(0.55, 1.0, q)
    trans = back * thin * vis * 0.5 * (RB > 0.03)
    # occlusion: deep in a rosette, near the sand, and in the gaps between blades
    ao_core = 0.48 + 0.52 * sstep(0.0, 0.34, np.linalg.norm(P - CORE, axis=-1))
    ao_gnd = 0.5 + 0.5 * sstep(0.0, 0.10, P[..., 1] - ground(P[..., 0], P[..., 2]))
    dall = np.where(hit, buf['zb'], np.minimum(sand_depth, ROSE_FOCUS + 3))
    ss_ = cam.f / ROSE_F
    occ = np.clip(dall - blur(dall, 5 * ss_), 0, 0.09) / 0.09
    ao = ao_core * ao_gnd * (1 - 0.55 * occ)
    sky = (0.55 + 0.45 * N[..., 1]) * ao
    bnc = np.clip(0.5 - 0.5 * N[..., 1], 0, 1) * ao
    V = -D
    hv = ROSE_SUN + V
    hv = hv / np.linalg.norm(hv, axis=-1, keepdims=True)
    sp = np.clip((N * hv).sum(-1), 0, 1)
    sheen = 0.08 * sp ** 16 * vis
    glint = (rose_tex(spk, tu * 2.0, tv * 2.0) > 0.93) * sp ** 30 * vis * 1.3
    col = alb * (ROSE_SUNC * (1.85 * sun * (0.75 + 0.25 * ao))[..., None] + ROSE_SKYC * (0.48 * sky)[..., None] + ROSE_BOUNCE * (0.34 * bnc)[..., None])
    col = col + rose_C('FFB98A') * (trans * (0.55 + 0.45 * alb.mean(-1)))[..., None]
    col = col + ROSE_SUNC * (sheen + glint)[..., None]
    return col.astype(F), hit, buf['zb']


# ------------------------------------------------------------------ sky, dunes and sand
def rose_sky(ss):
    hh, ww = H * ss, W * ss
    y = np.arange(hh, dtype=F)[:, None].repeat(ww, 1) / ss
    x = np.arange(ww, dtype=F)[None, :].repeat(hh, 0) / ss
    t = np.clip(y / ROSE_HZ, 0, 1.2)
    sky = ramp(t, [(0.0, hexc('BCA9CC')), (0.22, hexc('CDB2C8')), (0.48, hexc('E0B9BA')), (0.74, hexc('F0C6AF')), (0.92, hexc('F8D4B0')), (1.0, hexc('FADCB8'))])
    # the low sun is off the card to the left
    d = np.hypot(x + 260, (y - ROSE_HZ + 60) * 1.25)
    sky = sky + rose_C('FFD6A6') * (0.26 * np.exp(-(d / 520) ** 2) + 0.10 * np.exp(-(d / 1100) ** 2))[..., None]
    return np.clip(sky, 0, 1)


def rose_dunes(ss):
    """Far dune ridges standing on the horizon, lit from the left: returns colour and alpha."""
    hh, ww = H * ss, W * ss
    x = np.arange(ww, dtype=F) / ss
    y = np.arange(hh, dtype=F)[:, None] / ss
    col = np.zeros((hh, ww, 3), F)
    al = np.zeros((hh, ww), F)
    for (base, amp, lit, shade, haze, seed) in [(ROSE_HZ + 10, 26, 'EDC6A8', 'CAA6B0', 0.55, 3), (ROSE_HZ + 26, 44, 'EBB792', 'B78C96', 0.26, 7)]:
        rr = rng(seed)
        ridge = np.zeros_like(x)
        dr = np.zeros_like(x)
        for j in range(4):
            f = (0.004 + 0.007 * rr.random()) * (1 + j * 0.8)
            ph = rr.random() * 2 * np.pi
            a = amp / (1 + j * 1.3)
            s = 0.5 + 0.5 * np.sin(x * f + ph)
            ridge += a * s ** 1.6
            dr += a * 1.6 * s ** 0.6 * 0.5 * np.cos(x * f + ph) * f
        top = base - ridge
        m = np.clip((y - top[None, :]) + 0.5, 0, 1)
        litk = sstep(-0.05, 0.05, -dr)[None, :] * np.ones_like(y)
        body = ramp(litk, [(0, hexc(shade)), (1, hexc(lit))])
        body = body * (1 - haze) + rose_C('F3D2B6') * haze
        col = col * (1 - m[..., None]) + body * m[..., None]
        al = np.maximum(al, m)
    return col, al


def rose_sand(cam, ground, light, foot, ss, texs):
    """The sand from the horizon down: ripples in raking light, grains, shadows; colour and distance."""
    hh, ww = H * ss, W * ss
    y0 = int((ROSE_HZ + 2) * ss)
    D = cam.dirs(0, y0, ww, hh)
    t = -cam.eye[1] / np.minimum(D[..., 1], -1e-5)
    P = cam.eye + t[..., None] * D
    x, z = P[..., 0], P[..., 2]
    hx, hz = ground.grad(x, z)
    fade = np.clip(1.7 - t / 9.0, 0.12, 1)                # far ripples are too fine to see
    N = np.dstack([-hx * fade, np.ones_like(hx), -hz * fade])
    N /= np.linalg.norm(N, axis=-1, keepdims=True)
    grain, gx, gy, mott, mx, my, spk, dots = texs
    g = rose_tex(grain, x * 7.0, z * 7.0)
    pt = rose_tex(mott, x * 0.45, z * 0.45)
    gk = np.clip(1.5 - t / 7.0, 0, 1)
    alb = ramp(pt, [(0, hexc('DDB08A')), (0.5, hexc('E7BF99')), (1, hexc('EECBA6'))]) * (1 + 0.18 * (g - 0.5) * gk)[..., None]
    Pg = P.copy()
    Pg[..., 1] = ground.height(x, z)
    vis = light.lit(Pg.reshape(-1, 3), soft=2.5, bias=0.006, pen=60.0).reshape(t.shape)
    fo = foot(x, z)
    ndl = np.clip((N * ROSE_SUN).sum(-1), 0, 1)
    sun = ndl * vis * (1 - 0.35 * fo)
    amb = (0.6 + 0.4 * N[..., 1]) * (1 - 0.62 * fo)
    col = alb * (ROSE_SUNC * (1.42 * sun)[..., None] + ROSE_SKYC * (0.50 * amb)[..., None])
    sp = rose_tex(spk, x * 12.0, z * 12.0)
    col = col + ROSE_SUNC * ((sp > 0.93) * sun * gk * 0.7)[..., None]
    fog = 1 - np.exp(-np.maximum(t - 3.0, 0) / 11.0)
    col = col * (1 - fog[..., None] * 0.86) + rose_C('F2CFB4') * (fog[..., None] * 0.86)
    return col.astype(F), t.astype(F), y0


def rose_dof(img, depth, ss, zf=ROSE_FOCUS):
    """Blur by distance from the plane of focus: each pixel mixes the two nearest of a few blurred copies."""
    sig = ROSE_BOKEH * np.abs(1.0 / zf - 1.0 / np.maximum(depth, 1e-3)) * ss / 2.0
    levels = [l * ss for l in (0.0, 1.0, 2.0, 3.5, 5.5, 8.0, 12.0, 17.0)]
    s = np.clip(sig, 0, levels[-1])
    out = np.zeros_like(img)
    prev = img
    for i in range(len(levels) - 1):
        a, b = levels[i], levels[i + 1]
        nxt = blur(img, b)
        m = (s >= a) & ((s < b) | (i == len(levels) - 2))
        if m.any():
            w = ((s - a) / (b - a))[..., None]
            mix = prev * (1 - w) + nxt * w
            out[m] = mix[m]
        prev = nxt
    return out


def rose_textures(seed):
    grain = tile_fbm(512, 70, 2, seed, gain=0.6)
    grain = (grain - grain.min()) / (grain.max() - grain.min())
    gx = (np.roll(grain, -1, 1) - np.roll(grain, 1, 1)) * 0.5
    gy = (np.roll(grain, -1, 0) - np.roll(grain, 1, 0)) * 0.5
    mott = tile_fbm(512, 6, 5, seed + 1)
    mott = (mott - mott.min()) / (mott.max() - mott.min())
    mx = (np.roll(mott, -2, 1) - np.roll(mott, 2, 1)) * 0.5
    my = (np.roll(mott, -2, 0) - np.roll(mott, 2, 0)) * 0.5
    spk = rng(seed + 2).random((512, 512)).astype(F)
    dots = tile_fbm(512, 110, 1, seed + 3)
    dots = (dots - dots.min()) / (dots.max() - dots.min())
    return grain, gx, gy, mott, mx, my, spk, dots


def rose_group_box(cam, blades, ss):
    pts = np.concatenate([b['c'] + 1.3 * b['R'] * np.array([[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]], F) for b in blades])
    px, py = cam.project(pts)
    return int(max(0, px.min() - 8)), int(max(0, py.min() - 8)), int(min(W * ss, px.max() + 8)), int(min(H * ss, py.max() + 8))


def d_desertrose(ss=2):
    r = rng(20261218)
    texs = rose_textures(41)
    cam = rose_Cam(ss)
    ground = rose_Ground(77)
    rose_mounds(ground)
    blades = rose_cluster(r)
    light = rose_Light(blades, ground)
    foot = rose_Foot(blades, ground)
    hh, ww = H * ss, W * ss
    # backdrop: sky, dunes and sand, each blurred by its distance
    sky = rose_sky(ss)
    dcol, dal = rose_dunes(ss)
    bg = sky * (1 - dal[..., None]) + dcol * dal[..., None]
    depth = np.full((hh, ww), 400.0, F)
    scol, sdep, sy0 = rose_sand(cam, ground, light, foot, ss, texs)
    dune_cut = 40.0                                       # the dunes stand 40 units away: no sand beyond them
    keep = sdep < dune_cut
    bgs = bg[sy0:]
    bgs[keep] = scol[keep]
    bg[sy0:] = bgs
    depth[sy0:] = np.where(keep, sdep, 400.0)
    depth = np.where(dal > 0.5, np.minimum(depth, dune_cut), depth)
    layers = []
    for gi in (0, 1, 2):
        gb = [b for b in blades if b['grp'] == gi]
        box = rose_group_box(cam, gb, ss)
        x0, y0, x1, y1 = box
        buf = rose_raster(gb, cam.project, cam.rays, box, ground)
        col, hit, t = rose_shade_blades(cam, buf, gb, box, light, ground, texs, depth[y0:y1, x0:x1])
        layers.append((gi, box, col, hit, t))
    img = rose_dof(bg, depth, ss)
    # crystals, back to front, each blurred by its own distance
    for gi, box, col, hit, t in layers:
        x0, y0, x1, y1 = box
        a = hit.astype(F)
        tm = float(np.median(t[hit])) if hit.any() else ROSE_FOCUS
        s = ROSE_BOKEH * abs(1.0 / ROSE_FOCUS - 1.0 / tm) * ss / 2.0 if gi != 1 else 0.0
        pre = col * a[..., None]
        if s > 0.3:
            pad = int(4 * s) + 2
            big = np.zeros((y1 - y0 + 2 * pad, x1 - x0 + 2 * pad, 3), F)
            bal = np.zeros(big.shape[:2], F)
            big[pad:-pad, pad:-pad] = pre
            bal[pad:-pad, pad:-pad] = a
            big = blur(big, s)
            bal = blur(bal, s)
            X0, Y0 = x0 - pad, y0 - pad
            cx0, cy0 = max(0, X0), max(0, Y0)
            cx1, cy1 = min(ww, x1 + pad), min(hh, y1 + pad)
            pre = big[cy0 - Y0:cy1 - Y0, cx0 - X0:cx1 - X0]
            a = bal[cy0 - Y0:cy1 - Y0, cx0 - X0:cx1 - X0]
            x0, y0, x1, y1 = cx0, cy0, cx1, cy1
        img[y0:y1, x0:x1] = img[y0:y1, x0:x1] * (1 - a[..., None]) + pre
    img = np.clip(img, 0, None)
    # gentle filmic roll-off and a warm grade
    img = (1 - np.exp(-img * 1.2)) / (1 - np.exp(-1.2))
    img = np.clip(img, 0, 1) ** np.array([0.97, 1.0, 1.04], F)
    img = cv2.resize(img, (W, H), interpolation=cv2.INTER_AREA)
    img = finish(img, vig=0.14, gr=0.010, seed=12)
    return np.clip(img, 0, 1).astype(F)


# ------------------------------------------------------------------ Egyptian: a Khan el-Khalili box lid inlaid with mother-of-pearl
SADAF_SS = 2
SADAF_P = 88.75                      # pitch of the star-and-cross field (px on the card)
SADAF_PANEL = (140, 300, 760, 1300)  # the plain panel inside its frame
SADAF_IN = 22                        # width of the panel's frame bands


def sadaf_mask(fn, ss=SADAF_SS):
    im = Image.new('L', (W * ss, H * ss), 0)
    fn(ImageDraw.Draw(im), ss)
    return np.asarray(im).astype(F) / 255.0


def sadaf_poly(d, s, pts, fill=255):
    d.polygon([(float(x) * s, float(y) * s) for x, y in pts], fill=fill)


def sadaf_wood(h, w, seed, cols, along='y', ring=26.0, k=1.0):
    """Polished wood: long grain streaks, growth rings bent by noise and fine pores."""
    r = rng(seed)
    if along == 'y':
        streak = cv2.resize(fbm(max(8, h // 40), w, 120, 4, seed), (w, h), interpolation=cv2.INTER_CUBIC)
        x, y = grid(h, w)
        bend = fbm(h, w, 5, 3, seed + 1) * 90 + fbm(h, w, 18, 2, seed + 2) * 14
        rings = 0.5 + 0.5 * np.sin((x + bend) / ring * 2 * np.pi + r.random() * 6)
    else:
        streak = cv2.resize(fbm(h, max(8, w // 40), 120, 4, seed), (w, h), interpolation=cv2.INTER_CUBIC)
        x, y = grid(h, w)
        bend = fbm(h, w, 5, 3, seed + 1) * 90 + fbm(h, w, 18, 2, seed + 2) * 14
        rings = 0.5 + 0.5 * np.sin((y + bend) / ring * 2 * np.pi + r.random() * 6)
    rings = rings ** 3
    t = np.clip(0.45 + 0.55 * (streak - 0.5) * 1.6 + 0.22 * (rings - 0.3) * k, 0, 1)
    img = ramp(t, [(p, hexc(c)) for p, c in cols])
    pores = (fbm(h, w, 260, 1, seed + 3) > 0.78).astype(F)
    pores = cv2.resize(cv2.resize(pores, (w, max(4, h // 3))), (w, h)) if along == 'y' else cv2.resize(cv2.resize(pores, (max(4, w // 3), h)), (w, h))
    return np.clip(img * (1 - 0.18 * pores[..., None] * k), 0, 1)


def sadaf_nacre(mask, seed, ss=SADAF_SS):
    """Mother-of-pearl: every piece has its own growth lines, shimmer and play of colour (thin-film interference)."""
    h, w = mask.shape
    n, lab = cv2.connectedComponents((mask > 0.5).astype(np.uint8), connectivity=4)
    r = rng(seed)
    ang = r.random(n) * np.pi
    lam = (2.2 + r.random(n) * 2.0) * ss
    hue = r.random(n) * 0.35
    bri = 0.90 + r.random(n) * 0.12
    flame = r.random(n) * 6.28
    x, y = grid(h, w)
    a = ang[lab]
    wob = fbm(h, w, 40, 3, seed + 1)
    # fine growth lines and the broader silky "flame" bands that move as the piece turns in the light
    g = 0.5 + 0.5 * np.sin((x * np.cos(a) + y * np.sin(a)) / lam[lab] * 2 * np.pi + wob * 7.0)
    band = 0.5 + 0.5 * np.sin((x * np.cos(a + 1.2) + y * np.sin(a + 1.2)) / (34.0 * ss) * 2 * np.pi + flame[lab] + wob * 4.0)
    patch = fbm(h, w, 12, 3, seed + 2)
    # the play of colour follows the light across the whole lid, shifted a little piece by piece
    view = (x / w) * 0.55 + (y / h) * 0.85
    t = view * 1.6 + hue[lab] + 0.30 * patch + 0.10 * band
    film = 0.5 + 0.5 * np.cos(2 * np.pi * (t[..., None] + np.array([0.0, 0.36, 0.70], F)))
    film = film / (film.mean(axis=2, keepdims=True) + 1e-3)
    fire = 0.07 + 0.10 * np.clip((band - 0.35) * 1.6, 0, 1) * np.clip((patch - 0.35) * 2.2, 0, 1)
    film = 1 + (film - 1) * fire[..., None]
    base = np.array([0.945, 0.94, 0.925], F)
    deep = np.array([0.80, 0.82, 0.86], F)                     # where the shell turns away it goes grey-blue
    k = np.clip(0.25 + 0.55 * band + 0.25 * (patch - 0.5) + 0.06 * g, 0, 1)[..., None]
    col = (deep * (1 - k) + base * k) * (0.86 + 0.16 * k) * bri[lab][..., None] * film
    return np.clip(col, 0, 1).astype(F), lab


def sadaf_layout(s):
    """Masks (at ss) of every material."""
    P = SADAF_P
    x0, y0, x1, y1 = SADAF_PANEL
    cx = W / 2

    # the star-and-cross field between the sawtooth band and the panel frame
    def field(d, s_):
        d.rectangle([50 * s_, 50 * s_, (W - 50) * s_, (H - 50) * s_], fill=255)
        d.rectangle([x0 * s_, y0 * s_, x1 * s_, y1 * s_], fill=0)
    region = sadaf_mask(field)
    stars, cross, rims = [], [], []
    cols = [95 + P * i for i in range(9)]
    rows = [800 + P * j for j in range(-9, 10)]
    for yy in rows:
        for xx in cols:
            stars.append((xx, yy))
            cross.append((xx + P / 2, yy + P / 2))
    R = 0.455 * P
    rose = [(cx, 800 - 7 * P), (cx, 800 + 7 * P)]

    def keep(px, py, r_):
        return all(np.hypot(px - rx, py - ry) > 128 + r_ for rx, ry in rose)

    def star_m(d, s_):
        for (xx, yy) in stars:
            if keep(xx, yy, -R * 0.2):
                sadaf_poly(d, s_, star_points(xx, yy, R, 8, 0.7654, 0.0))

    def star_rim(d, s_):
        for (xx, yy) in stars:
            if keep(xx, yy, -R * 0.2):
                sadaf_poly(d, s_, star_points(xx, yy, R + 3.2, 8, 0.7654, 0.0))

    def dia_m(d, s_):
        for (xx, yy) in cross:
            if keep(xx, yy, 0):
                sadaf_poly(d, s_, [(xx, yy - 10), (xx + 10, yy), (xx, yy + 10), (xx - 10, yy)])

    def dia_rim(d, s_):
        for (xx, yy) in cross:
            if keep(xx, yy, 0):
                sadaf_poly(d, s_, [(xx, yy - 13.5), (xx + 13.5, yy), (xx, yy + 13.5), (xx - 13.5, yy)])

    m = {}
    m['region'] = region
    m['star'] = sadaf_mask(star_m) * region
    m['bone'] = np.clip(sadaf_mask(star_rim) - sadaf_mask(star_m), 0, 1) * region
    m['lemon'] = sadaf_mask(dia_m) * region
    m['bone'] = np.maximum(m['bone'], np.clip(sadaf_mask(dia_rim) - sadaf_mask(dia_m), 0, 1) * region)

    # sawtooth band of bone and ebony round the edge, between two bone strings
    def saw(d, s_, kind):
        a, b = 23.0, 47.0                      # outer and inner edge of the band of teeth
        nx = int(round((W - 2 * a) / 16))
        ny = int(round((H - 2 * a) / 16))
        sx, sy = (W - 2 * a) / nx, (H - 2 * a) / ny
        for i in range(nx):                    # top and bottom: bone teeth point outwards
            u0 = a + i * sx
            tri = [(u0, b), (u0 + sx / 2, a), (u0 + sx, b)]
            sadaf_poly(d, s_, tri)
            sadaf_poly(d, s_, [(x, H - y) for x, y in tri])
        for i in range(ny):                    # left and right
            v0 = a + i * sy
            tri = [(b, v0), (a, v0 + sy / 2), (b, v0 + sy)]
            sadaf_poly(d, s_, tri)
            sadaf_poly(d, s_, [(W - x, y) for x, y in tri])

    def band(d, s_):
        d.rectangle([20 * s_, 20 * s_, (W - 20) * s_, (H - 20) * s_], fill=255)
        d.rectangle([50 * s_, 50 * s_, (W - 50) * s_, (H - 50) * s_], fill=0)

    def band_in(d, s_):
        d.rectangle([23 * s_, 23 * s_, (W - 23) * s_, (H - 23) * s_], fill=255)
        d.rectangle([47 * s_, 47 * s_, (W - 47) * s_, (H - 47) * s_], fill=0)
    bandm = sadaf_mask(band)
    teeth = sadaf_mask(band_in)
    tb = sadaf_mask(lambda d, s_: saw(d, s_, 'bone')) * teeth
    m['bone'] = np.maximum(m['bone'], np.clip(bandm - teeth, 0, 1))
    m['bone'] = np.maximum(m['bone'], tb)
    m['ebony'] = np.clip(teeth - tb, 0, 1)

    # corner squares of the band in pearl
    def corners(d, s_):
        for (xx, yy) in [(35, 35), (W - 35, 35), (35, H - 35), (W - 35, H - 35)]:
            d.rectangle([(xx - 12) * s_, (yy - 12) * s_, (xx + 12) * s_, (yy + 12) * s_], fill=255)
    cm = sadaf_mask(corners)
    m['ebony'] = m['ebony'] * (1 - cm)
    m['bone'] = m['bone'] * (1 - cm)
    m['star'] = np.maximum(m['star'], sadaf_mask(lambda d, s_: [d.rectangle([(xx - 9) * s_, (yy - 9) * s_, (xx + 9) * s_, (yy + 9) * s_], fill=255) for (xx, yy) in [(35, 35), (W - 35, 35), (35, H - 35), (W - 35, H - 35)]]))

    # the panel frame: bone string, a chain of pearl lozenges on ebony, bone string
    I = SADAF_IN

    def ring(d, s_, a_, b_):
        d.rectangle([(x0 - b_) * s_, (y0 - b_) * s_, (x1 + b_) * s_, (y1 + b_) * s_], fill=255)
        d.rectangle([(x0 + a_) * s_, (y0 + a_) * s_, (x1 - a_) * s_, (y1 - a_) * s_], fill=0)
    outer = sadaf_mask(lambda d, s_: ring(d, s_, 0, 3))
    chain = sadaf_mask(lambda d, s_: ring(d, s_, I - 3, 0))
    inner = sadaf_mask(lambda d, s_: ring(d, s_, I, -(I - 3)))
    m['bone'] = np.maximum(m['bone'], np.maximum(outer * (1 - chain), inner))

    def lozenges(d, s_):
        mid = I / 2 - 1.5
        for side in range(4):
            if side < 2:
                yy = y0 + mid if side == 0 else y1 - mid
                n = int((x1 - x0) / 15)
                st = (x1 - x0) / n
                for i in range(n):
                    xx = x0 + st * (i + 0.5)
                    sadaf_poly(d, s_, [(xx - st * 0.42, yy), (xx, yy - 5.5), (xx + st * 0.42, yy), (xx, yy + 5.5)])
            else:
                xx = x0 + mid if side == 2 else x1 - mid
                n = int((y1 - y0) / 15)
                st = (y1 - y0) / n
                for i in range(n):
                    yy = y0 + st * (i + 0.5)
                    sadaf_poly(d, s_, [(xx, yy - st * 0.42), (xx + 5.5, yy), (xx, yy + st * 0.42), (xx - 5.5, yy)])
    lz = sadaf_mask(lozenges) * chain * (1 - inner)
    m['star'] = np.maximum(m['star'], lz)
    m['ebony'] = np.maximum(m['ebony'], np.clip(chain - inner - lz, 0, 1) * (1 - sadaf_mask(lambda d, s_: ring(d, s_, I - 3, -(I - 6)))))

    # stars on the four corners of the frame
    def cstar(d, s_, r_):
        for (xx, yy) in [(x0, y0), (x1, y0), (x0, y1), (x1, y1)]:
            sadaf_poly(d, s_, star_points(xx + (I / 2 if xx == x0 else -I / 2), yy + (I / 2 if yy == y0 else -I / 2), r_, 8, 0.7654, np.pi / 8))
    cs_rim = sadaf_mask(lambda d, s_: cstar(d, s_, 33))
    cs = sadaf_mask(lambda d, s_: cstar(d, s_, 29))
    for k_ in ('bone', 'ebony', 'lemon'):
        m[k_] = m[k_] * (1 - cs_rim)
    m['star'] = np.maximum(m['star'] * (1 - cs_rim), cs)
    m['bone'] = np.maximum(m['bone'], cs_rim - cs)

    # a thin bone line inside the panel with cusped corners
    def inline(d, s_, o, w_):
        a_, b_, c_, e_ = x0 + I + o, y0 + I + o, x1 - I - o, y1 - I - o
        q = 16
        pts = [(a_ + q, b_), (c_ - q, b_), (c_ - q, b_ + q * 0.35), (c_ - q * 0.35, b_ + q * 0.35), (c_ - q * 0.35, b_ + q), (c_, b_ + q),
               (c_, e_ - q), (c_ - q * 0.35, e_ - q), (c_ - q * 0.35, e_ - q * 0.35), (c_ - q, e_ - q * 0.35), (c_ - q, e_),
               (a_ + q, e_), (a_ + q, e_ - q * 0.35), (a_ + q * 0.35, e_ - q * 0.35), (a_ + q * 0.35, e_ - q), (a_, e_ - q),
               (a_, b_ + q), (a_ + q * 0.35, b_ + q), (a_ + q * 0.35, b_ + q * 0.35), (a_ + q, b_ + q * 0.35)]
        d.line([(px * s_, py * s_) for px, py in pts + pts[:1]], fill=255, width=max(1, int(w_ * s_)), joint='curve')
    m['bone'] = np.maximum(m['bone'], sadaf_mask(lambda d, s_: inline(d, s_, 16, 2.2)))

    # small fans of pearl in the panel's corners and a pendant at the top and bottom of it
    a_, b_, c_, e_ = x0 + I + 16, y0 + I + 16, x1 - I - 16, y1 - I - 16

    def petal(d, s_, px, py, ang, L, w_):
        u = np.array([np.cos(ang), np.sin(ang)])
        v = np.array([-u[1], u[0]])
        pts = [tuple(np.array([px, py]) + u * L * t + v * w_ * np.sin(np.pi * t) ** 0.8) for t in np.linspace(0, 1, 16)]
        pts += [tuple(np.array([px, py]) + u * L * t - v * w_ * np.sin(np.pi * t) ** 0.8) for t in np.linspace(1, 0, 16)]
        sadaf_poly(d, s_, pts)

    def fans(d, s_, grow):
        for (px, py, sx, sy) in [(a_, b_, 1, 1), (c_, b_, -1, 1), (a_, e_, 1, -1), (c_, e_, -1, -1)]:
            for k_, ang in enumerate((0.0, np.pi / 4, np.pi / 2)):
                L = (40 if k_ == 1 else 30) + grow * 2
                angle = np.arctan2(sy * np.sin(ang), sx * np.cos(ang))
                petal(d, s_, px + sx * 7, py + sy * 7, angle, L, 6.5 + grow)
        for (px, py, sy) in [(W / 2, b_, 1), (W / 2, e_, -1)]:
            petal(d, s_, px, py + sy * 4, np.pi / 2 * sy, 34 + grow * 2, 7.5 + grow)
            petal(d, s_, px - 4, py + sy * 4, np.pi / 2 * sy + 1.0 * sy, 18 + grow * 2, 4.5 + grow)
            petal(d, s_, px + 4, py + sy * 4, np.pi / 2 * sy - 1.0 * sy, 18 + grow * 2, 4.5 + grow)
    fan = sadaf_mask(lambda d, s_: fans(d, s_, 0))
    fan_rim = sadaf_mask(lambda d, s_: fans(d, s_, 2.2))

    def dots(d, s_, r_):
        for (px, py, sx, sy) in [(a_, b_, 1, 1), (c_, b_, -1, 1), (a_, e_, 1, -1), (c_, e_, -1, -1)]:
            qx, qy = px + sx * 52, py + sy * 52
            sadaf_poly(d, s_, [(qx, qy - r_), (qx + r_, qy), (qx, qy + r_), (qx - r_, qy)])
        for (px, py, sy) in [(W / 2, b_, 1), (W / 2, e_, -1)]:
            qx, qy = px, py + sy * 50
            sadaf_poly(d, s_, [(qx, qy - r_), (qx + r_, qy), (qx, qy + r_), (qx - r_, qy)])
    dm = sadaf_mask(lambda d, s_: dots(d, s_, 6))
    dm_rim = sadaf_mask(lambda d, s_: dots(d, s_, 8.5))
    m['star'] = np.maximum(m['star'], fan)
    m['bone'] = np.maximum(m['bone'] * (1 - fan), np.clip(fan_rim - fan, 0, 1))
    m['lemon'] = np.maximum(m['lemon'], dm)
    m['bone'] = np.maximum(m['bone'], np.clip(dm_rim - dm, 0, 1))

    # two shamsa rosettes, top and bottom of the field
    m['rose'] = []
    for (rx, ry) in rose:
        m['rose'].append(sadaf_rosette(rx, ry))
    return m


def sadaf_rosette(cx, cy):
    """Masks of one rosette: pearl petals, lemonwood petals, bone rings and an ebony heart."""
    out = {}

    def disc(r_):
        return sadaf_mask(lambda d, s_: d.ellipse([(cx - r_) * s_, (cy - r_) * s_, (cx + r_) * s_, (cy + r_) * s_], fill=255))
    wood = disc(124)
    ring_o = np.clip(disc(124) - disc(119), 0, 1)
    ring_m = np.clip(disc(104) - disc(100.5), 0, 1)
    ring_i = np.clip(disc(56) - disc(52.5), 0, 1)

    def petals(d, s_, n, r0, r1, w_, rot, every=1, off=0):
        for i in range(off, n, every):
            a = rot + i * 2 * np.pi / n
            u = np.array([np.cos(a), np.sin(a)])
            v = np.array([-u[1], u[0]])
            pts = []
            for t in np.linspace(0, 1, 18):
                ww = w_ * np.sin(np.pi * t) ** 0.85
                p = np.array([cx, cy]) + u * (r0 + (r1 - r0) * t)
                pts.append(tuple(p + v * ww))
            for t in np.linspace(1, 0, 18):
                ww = w_ * np.sin(np.pi * t) ** 0.85
                p = np.array([cx, cy]) + u * (r0 + (r1 - r0) * t)
                pts.append(tuple(p - v * ww))
            sadaf_poly(d, s_, pts)
    pearl = sadaf_mask(lambda d, s_: petals(d, s_, 16, 60, 113, 15, 0.0, 2, 0))
    lemon = sadaf_mask(lambda d, s_: petals(d, s_, 16, 64, 104, 10.5, 0.0, 2, 1))
    small = sadaf_mask(lambda d, s_: petals(d, s_, 32, 106, 117, 4.2, np.pi / 32))
    star = sadaf_mask(lambda d, s_: sadaf_poly(d, s_, star_points(cx, cy, 47, 8, 0.7654, np.pi / 8)))
    star_rim = sadaf_mask(lambda d, s_: sadaf_poly(d, s_, star_points(cx, cy, 51, 8, 0.7654, np.pi / 8)))
    heart = disc(11)
    heart_rim = disc(14.5)
    out['wood'] = wood
    out['pearl'] = np.clip(pearl * (1 - ring_m) + small * 0.0 + (star - heart_rim).clip(0, 1), 0, 1)
    out['lemon'] = np.clip(lemon * (1 - ring_m) + small, 0, 1) * (1 - out['pearl'])
    out['bone'] = np.clip(ring_o + ring_m + ring_i * (1 - star_rim) + (star_rim - star) + (heart_rim - heart), 0, 1)
    out['ebony'] = heart
    return out


def d_sadaf(ss=SADAF_SS):
    h, w = H * ss, W * ss
    m = sadaf_layout(ss)
    x0, y0, x1, y1 = SADAF_PANEL
    # woods: walnut for the field, rosewood for the panel (grain across it, as a separate board)
    walnut = sadaf_wood(h, w, 11, [(0.0, '1A0F09'), (0.45, '3A2216'), (0.8, '5A3622'), (1.0, '6E4429')], 'y', 22.0)
    rosew = sadaf_wood(h, w, 23, [(0.0, '160C08'), (0.5, '2C1810'), (0.85, '43261A'), (1.0, '4F2E1F')], 'y', 34.0, 0.7)
    img = walnut.copy()
    panel = sadaf_mask(lambda d, s_: d.rectangle([(x0 + SADAF_IN) * s_, (y0 + SADAF_IN) * s_, (x1 - SADAF_IN) * s_, (y1 - SADAF_IN) * s_], fill=255))
    img = img * (1 - panel[..., None]) + rosew * panel[..., None]

    lemonwood = sadaf_wood(h, w, 37, [(0.0, 'A97B36'), (0.5, 'CFA458'), (1.0, 'E8C87E')], 'y', 9.0, 0.6)
    ebony = sadaf_wood(h, w, 41, [(0.0, '0B0604'), (0.6, '191009'), (1.0, '2A1B12')], 'y', 12.0, 0.5)
    bone_t = fbm(h, w, 90, 3, 51)
    bone = (np.array([0.93, 0.89, 0.80], F) * (0.92 + 0.10 * bone_t)[..., None])
    bone = bone * (1 - 0.12 * (fbm(h, w, 300, 1, 52) > 0.8)[..., None])

    pearl_mask = m['star']
    lem_mask = m['lemon']
    bone_mask = m['bone']
    eb_mask = m['ebony']
    for ro in m['rose']:
        img = img * (1 - ro['wood'][..., None]) + walnut * ro['wood'][..., None]
        pearl_mask = np.maximum(pearl_mask * (1 - ro['wood']), ro['pearl'])
        lem_mask = np.maximum(lem_mask * (1 - ro['wood']), ro['lemon'])
        bone_mask = np.maximum(bone_mask * (1 - ro['wood']), ro['bone'])
        eb_mask = np.maximum(eb_mask * (1 - ro['wood']), ro['ebony'])
    nac, lab = sadaf_nacre(pearl_mask, 61, ss)

    # each inlaid piece sits in a hair-line of dark mastic
    def lay(img_, rgb, a):
        gap = np.clip(blur(a, 1.2 * ss) * 1.35 - a, 0, 1) * 0.55
        img_ = img_ * (1 - gap[..., None] * 0.85)
        return img_ * (1 - a[..., None]) + rgb * a[..., None]
    img = lay(img, ebony, eb_mask)
    img = lay(img, lemonwood, lem_mask)
    img = lay(img, bone, bone_mask)
    img = lay(img, nac, pearl_mask)

    # French polish: a soft broad sheen from the window at top left, a darker fall-off to the bottom right
    X, Y = grid(h, w)
    u = (X / w * 0.55 + Y / h * 0.45)
    sheen = np.exp(-((u - 0.30) / 0.20) ** 2) * 0.10 + np.exp(-((u - 0.34) / 0.05) ** 2) * 0.035
    img = img * (1.0 + sheen[..., None]) + sheen[..., None] * np.array([1.0, 0.93, 0.85], F) * 0.06
    # the pearl catches the light more than the wood
    glint = np.clip((fbm(h, w, 60, 2, 71) - 0.70) * 5, 0, 1) * pearl_mask * (0.3 + sheen * 6)
    img = img + glint[..., None] * 0.10
    # a little depth under the panel frame: the panel is set a hair lower
    pin = panel
    edge = np.clip(blur(1 - pin, 5 * ss) * pin, 0, 1)
    img = img * (1 - 0.35 * edge[..., None])
    # quiet the middle of the panel a touch for the names
    pc = np.exp(-(((X / ss - W / 2) / 260) ** 2 + ((Y / ss - 800) / 520) ** 2))
    img = img * (1 - 0.10 * pc * pin)[..., None]
    img = cv2.resize(np.clip(img, 0, 1), (W, H), interpolation=cv2.INTER_AREA)
    return finish(img, vig=0.22, gr=0.010, seed=81)


# ------------------------------------------------------------------ Emirati: flamingos at dawn on a khor
FL_HZ = 1066.0                       # the horizon
FL_WL = 1456.0                       # where the pair's legs meet the water
FL_SUN = (450.0, FL_HZ + 4.0, 56.0)  # the sun, just rising inside the heart
FL_OY = 820                          # top of the canvas the pair is painted on, at twice the card's size
FL_S = 2
FL_LIGHT = unit3((-0.42, -0.66, 0.62))


# ------------------------------------------------------------------ helpers
def fl_shift_y(a, dy):
    """Shift down by dy rows (up if negative), repeating the edge row into the gap."""
    out = np.empty_like(a)
    if dy >= 0:
        out[dy:] = a[:a.shape[0] - dy]
        out[:dy] = a[:1]
    else:
        out[:dy] = a[-dy:]
        out[dy:] = a[-1:]
    return out


def fl_streaks(h, w, sx, sy, seed):
    """Noise drawn out in one direction, like the drag of a wide brush."""
    n = rng(seed).random((h, w)).astype(F)
    return norm01(blur_xy(n, sx, sy))


def fl_over(rgb, A, c, a):
    """Straight-alpha 'over': paint colour c (flat or per pixel) with coverage a onto rgb with coverage A."""
    out = a + A * (1 - a)
    c = np.broadcast_to(np.asarray(c, F), rgb.shape)
    res = (c * a[..., None] + rgb * (A * (1 - a))[..., None]) / np.maximum(out, 1e-5)[..., None]
    return res.astype(F), out.astype(F)


def fl_tube(pts, widths):
    """Outline of a stroke of varying width along a polyline."""
    p = np.array(pts, F)
    n = len(p)
    wv = np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(widths)), widths)
    tg = np.gradient(p, axis=0)
    tg /= np.maximum(np.linalg.norm(tg, axis=1, keepdims=True), 1e-6)
    nm = np.stack([-tg[:, 1], tg[:, 0]], 1)
    left = p + nm * (wv[:, None] / 2)
    right = p - nm * (wv[:, None] / 2)
    return [tuple(v) for v in left] + [tuple(v) for v in right[::-1]]


def fl_rot(v, a):
    c, s = np.cos(a), np.sin(a)
    return np.array([v[0] * c - v[1] * s, v[0] * s + v[1] * c], F)


def fl_hash(a, b):
    return np.mod(np.sin(a * 12.9898 + b * 78.233) * 43758.5453, 1.0)


# ------------------------------------------------------------------ sky, far shore and water
def fl_sky(X, Y, seed):
    t = np.clip(Y / FL_HZ, 0, 1)
    sky = ramp(t, [(0.0, hexc('C9C3E4')), (0.18, hexc('D5CBE8')), (0.4, hexc('E6D2E6')), (0.6, hexc('F3D7DE')),
                   (0.78, hexc('F9DCD3')), (0.92, hexc('FCE1CB')), (1.0, hexc('FFE8CC'))])
    sx, sy, sr = FL_SUN
    d = np.hypot(X - sx, (Y - sy) * 1.5)
    sky = comp(sky, C('#FFEFD2'), np.clip(np.exp(-(d / 230) ** 2) * 0.85, 0, 1))
    sky = comp(sky, C('#FFE2C4'), np.clip(np.exp(-(d / 520) ** 2) * 0.4, 0, 1))
    # wide soft brush washes across the sky, quiet behind the names
    quiet = 0.35 + 0.65 * np.clip((Y - 840) / 220, 0, 1)
    br = fl_streaks(H // 4, W // 4, 22, 2.2, seed)
    br = cv2.resize(br, (W, H), interpolation=cv2.INTER_CUBIC)
    sky = sky * (1 - 0.05 * (br - 0.5) * quiet)[..., None]
    bl = fbm(H, W, 4, 4, seed + 1)
    sky = sky * (1 - 0.03 * (bl - 0.5))[..., None]
    # long thin clouds low in the sky, violet, lit gold from below
    st = cv2.resize(fbm(H // 12, W, 6, 5, seed + 2), (W, H), interpolation=cv2.INTER_CUBIC)
    band = np.exp(-((Y - 930) / 95) ** 2) + 0.75 * np.exp(-((Y - 780) / 55) ** 2)
    cl = np.clip((st - 0.5) * 4.0, 0, 1) * band * (Y < FL_HZ - 20)
    cl = blur_xy(cl, 7, 1.8)
    under = np.clip(cl - fl_shift_y(cl, -6), 0, 1)
    sky = comp(sky, C('#DDB8D0'), np.clip(cl * 0.5, 0, 1))
    sky = comp(sky, C('#FFD9B4'), np.clip(under * 1.5, 0, 0.75) * np.exp(-((X - sx) / 380) ** 2))
    # the sun: a pale gold disc with a soft rim of light
    ds = np.hypot(X - sx, Y - sy)
    disc = np.clip((sr - ds) / 1.8, 0, 1)
    sky = comp(sky, ramp(np.clip(ds / sr, 0, 1), [(0, hexc('FFF9EA')), (0.65, hexc('FFF0D0')), (1, hexc('FFDFAE'))]), disc * 0.97)
    sky = comp(sky, C('#FFE9C6'), np.clip(np.exp(-((ds - sr) / 22) ** 2) * 0.45 * (ds > sr), 0, 1))
    return sky


def fl_profile(x0, x1, hmax, seed, bumps=7):
    """Top line of a stand of mangroves: rounded crowns with a leafy edge."""
    r = rng(seed)
    xs = np.arange(W, dtype=F)
    h = np.zeros(W, F)
    for _ in range(bumps):
        c = x0 + (x1 - x0) * r.random()
        w = (x1 - x0) * (0.07 + 0.12 * r.random())
        h = np.maximum(h, hmax * (0.45 + 0.55 * r.random()) * np.sqrt(np.clip(1 - ((xs - c) / w) ** 2, 0, 1)))
    leaf = fbm(1, W, 90, 3, seed + 1)[0]
    h = h * (0.88 + 0.24 * leaf) * (h > 0.5)
    taper = np.clip((xs - x0) / 18, 0, 1) * np.clip((x1 - xs) / 18, 0, 1)
    return h * taper


def fl_mangroves(img, X, Y, seed):
    """Low stands of mangrove on the far bank: dusky with the haze, rimmed warm where the sun catches them."""
    hz = FL_HZ
    sx = FL_SUN[0]
    stands = [(0, 122, 17, 1), (86, 256, 25, 2), (214, 336, 14, 3), (604, 704, 13, 4), (652, 816, 26, 5), (772, 900, 19, 6)]
    total = np.zeros((H, W), F)
    for x0, x1, hm, sd in stands:
        h = fl_profile(x0, x1, hm, seed + sd, bumps=11)
        m = np.clip((Y - (hz - h[None, :])) * 1.2, 0, 1) * (Y <= hz + 0.5)
        m = blur(m, 0.7)
        total = np.maximum(total, m)
        far = 0.5 + 0.5 * (sd % 3 == 1)
        col = ramp(np.clip((hz - Y) / max(hm, 1), 0, 1), [(0, hexc('4F625E')), (0.55, hexc('667A72')), (1, hexc('84978B'))])
        img = comp(img, col, m * (0.62 + 0.18 * far))
        rim = np.clip(m - fl_shift_y(m, 3), 0, 1) * np.exp(-((X - sx) / 300) ** 2)
        img = comp(img, C('#FFD3A8'), np.clip(rim * 0.7, 0, 1))
    # a thin bright line of the far shore, and the haze sitting on it
    shore = np.exp(-((Y - hz) / 1.4) ** 2)
    img = comp(img, C('#FFF0DE'), shore * 0.55)
    haze = np.exp(-((Y - hz + 8) / 18) ** 2)
    img = comp(img, C('#FCE2D2'), haze * 0.18)
    return img, total


def fl_water(sky, X, Y, seed):
    """The shallows mirror the sky, broken by slow ripples that grow toward us; a path of light under the sun."""
    hz = FL_HZ
    dist = np.clip((Y - hz) / (H - hz), 0, 1)
    rip = cv2.resize(fbm(H // 8, W, 22, 3, seed + 1), (W, H), interpolation=cv2.INTER_CUBIC)
    n1 = cv2.resize(fbm(H // 3, W, 40, 3, seed), (W, H), interpolation=cv2.INTER_CUBIC)
    dx = (rip - 0.5) * 12 * (0.1 + dist)
    dy = (n1 - 0.5) * 7 * (0.05 + dist)
    my = np.clip(2 * hz - Y + dy, 0, hz - 1)
    mx = np.clip(X + dx, 0, W - 1)
    refl = cv2.remap(sky.astype(F), mx.astype(F), my.astype(F), cv2.INTER_LINEAR)
    refl = blur_xy(refl, 0.8, 2.6)
    water = refl * np.array([0.94, 0.92, 0.965], F) + np.array([-0.012, -0.008, 0.014], F)
    water = comp(water, C('#E7CADB'), dist * 0.22)
    # ripple lines: pale crests and lilac troughs, finer and flatter toward the horizon
    yy = Y - hz
    freq = 0.5 / (0.1 + dist * 0.55)
    wav = np.sin(yy * freq + (rip - 0.5) * 10 + (n1 - 0.5) * 5)
    patch = np.clip((cv2.resize(fbm(H // 3, W // 2, 18, 3, seed + 2), (W, H), interpolation=cv2.INTER_CUBIC) - 0.4) * 2.6, 0, 1)
    crest = np.clip(wav - 0.6, 0, 1) * 2.4 * patch * (0.2 + 0.8 * dist)
    trough = np.clip(-wav - 0.65, 0, 1) * 2.4 * patch * (0.2 + 0.8 * dist)
    water = comp(water, C('#FFF2E6'), np.clip(crest * 0.3, 0, 1))
    water = comp(water, C('#AE90B6'), np.clip(trough * 0.15, 0, 1))
    # the path of light under the sun: broken dashes, widening toward us
    sx = FL_SUN[0]
    sp = rng(seed + 3)
    dash = np.zeros((H * 2, W * 2), F)
    for _ in range(1400):
        q = sp.random() ** 1.5
        yv = hz + 2 + (H - hz) * q
        hw = 22 + 110 * q ** 1.15
        xv = sx + sp.normal() * hw * 0.5
        L = 2 + 20 * q * sp.random() + 3 * sp.random()
        cv2.line(dash, (int(xv * 2 - L * 2), int(yv * 2)), (int(xv * 2 + L * 2), int(yv * 2)), float(0.35 + 0.65 * sp.random()), 2, cv2.LINE_AA)
    dash = cv2.resize(dash, (W, H), interpolation=cv2.INTER_AREA)
    core = np.exp(-((X - sx) / (26 + 110 * dist ** 1.15)) ** 2)
    dash = blur(dash, 0.5) * core * np.exp(-dist * 1.3)
    water = comp(water, C('#FFF6E4'), np.clip(dash * 1.3, 0, 0.92))
    water = comp(water, C('#FFE9D0'), np.clip(core * np.exp(-dist * 2.2) * 0.3, 0, 1))
    return np.where((Y > hz)[..., None], water, sky)


# ------------------------------------------------------------------ the far flamingos (small, at the card's own size)
FL_FAR = [(112, 1094, 40, 'feed', 1), (160, 1088, 46, 'stand', 1), (204, 1099, 42, 'stand', -1), (247, 1091, 36, 'rest', 1),
          (288, 1102, 40, 'feed', -1), (318, 1086, 30, 'stand', -1), (598, 1087, 32, 'stand', 1), (640, 1097, 44, 'feed', 1),
          (690, 1090, 40, 'stand', -1), (734, 1101, 46, 'stand', 1), (782, 1092, 38, 'rest', -1)]


def fl_far_birds(img, X, Y, seed):
    def draw(kind):
        def fn(d, s):
            for (x, y, h, pose, f) in FL_FAR:
                k = h / 46.0
                by = y - 27 * k
                bx = x
                if kind in ('body', 'wing', 'tail'):
                    if kind == 'body':
                        pts = [(bx + f * 10.5 * k * np.cos(t), by + 5.6 * k * np.sin(t) * (1 + 0.15 * np.cos(t)) - 0.9 * k * np.cos(t)) for t in np.linspace(0, 2 * np.pi, 40, endpoint=False)]
                    elif kind == 'wing':
                        pts = [(bx + f * 5 * k, by - 4.6 * k), (bx - f * 6 * k, by - 4.6 * k), (bx - f * 14 * k, by + 0.8 * k), (bx - f * 4 * k, by + 2.6 * k), (bx + f * 4 * k, by + 0.5 * k)]
                    else:
                        pts = [(bx - f * 7 * k, by + 0.5 * k), (bx - f * 15 * k, by + 2.5 * k), (bx - f * 8 * k, by + 3.4 * k)]
                    d.polygon([(px * s, py * s) for px, py in pts], fill=255)
                elif kind == 'legs':
                    for lx, jx in ((-2.0, -4.2), (1.2, -1.0)):
                        if pose == 'rest' and lx > 0:
                            d.line([((bx + f * lx * k) * s, (by + 4 * k) * s), ((bx - f * 4 * k) * s, (by + 12 * k) * s), ((bx - f * 1 * k) * s, (by + 6 * k) * s)], fill=255, width=max(1, int(1.2 * k * s)))
                            continue
                        d.line([((bx + f * lx * k) * s, (by + 4 * k) * s), ((bx + f * jx * k) * s, (by + 14.5 * k) * s), ((bx + f * (lx - 0.4) * k) * s, (y + 1) * s)], fill=255, width=max(1, int(1.3 * k * s)))
                elif kind in ('neck', 'tip'):
                    if pose == 'stand':
                        c = [(bx + f * 8 * k, by - 2 * k), (bx + f * 10.5 * k, by - 11 * k), (bx + f * 6.5 * k, by - 19 * k), (bx + f * 7 * k, by - 26 * k), (bx + f * 10.5 * k, by - 29 * k)]
                        hd = (bx + f * 12 * k, by - 29 * k)
                        bill = [(bx + f * 13.5 * k, by - 29.2 * k), (bx + f * 17 * k, by - 28.0 * k), (bx + f * 17.8 * k, by - 25.2 * k)]
                    elif pose == 'feed':
                        c = [(bx + f * 8 * k, by - 2 * k), (bx + f * 13 * k, by - 7 * k), (bx + f * 17 * k, by - 1 * k), (bx + f * 18.5 * k, by + 10 * k), (bx + f * 19 * k, y - 1.5 * k)]
                        hd = (bx + f * 19 * k, y - 1.5 * k)
                        bill = []
                    else:
                        c = [(bx + f * 7 * k, by - 2 * k), (bx + f * 6 * k, by - 7 * k), (bx + f * 1 * k, by - 7.8 * k), (bx - f * 3 * k, by - 5.6 * k)]
                        hd = (bx - f * 3 * k, by - 5.8 * k)
                        bill = []
                    if kind == 'neck':
                        pp = crspline(c, 6, closed=False)
                        d.line([(px * s, py * s) for px, py in pp], fill=255, width=max(1, int(2.6 * k * s)), joint='curve')
                        rr_ = 2.6 * k
                        d.ellipse([(hd[0] - rr_) * s, (hd[1] - rr_ * 0.85) * s, (hd[0] + rr_) * s, (hd[1] + rr_ * 0.85) * s], fill=255)
                        if bill:
                            d.line([(px * s, py * s) for px, py in bill[:2]], fill=255, width=max(1, int(2.0 * k * s)), joint='curve')
                    elif bill:
                        d.line([(px * s, py * s) for px, py in bill[1:]], fill=255, width=max(1, int(1.8 * k * s)), joint='curve')
        return fn

    m_body, m_neck, m_legs, m_wing, m_tail, m_tip = (M(draw(k_)) for k_ in ('body', 'neck', 'legs', 'wing', 'tail', 'tip'))
    bird = np.clip(m_body + m_neck + m_legs + m_tail, 0, 1)
    refl = np.zeros((H, W), F)
    for (x, y, h, pose, f) in FL_FAR:
        y0, y1 = int(y - h * 1.2), int(y + 1)
        x0, x1 = int(x - h * 0.8), int(x + h * 0.8)
        src = bird[y0:y1, x0:x1][::-1]
        hh = min(y1 - y0, H - (y1 + 1))
        refl[y1 + 1:y1 + 1 + hh, x0:x1] = np.maximum(refl[y1 + 1:y1 + 1 + hh, x0:x1], src[:hh])
    rip = cv2.resize(fbm(H // 6, W, 30, 2, seed), (W, H), interpolation=cv2.INTER_CUBIC)
    refl = cv2.remap(refl, (grid(H, W)[0] + (rip - 0.5) * 5).astype(F), grid(H, W)[1].astype(F), cv2.INTER_LINEAR)
    refl = blur_xy(refl, 0.6, 1.2)
    img = comp(img, C('#E8A3B0'), refl * 0.3)
    img = comp(img, C('#EFA0AC'), m_body * 0.95)
    img = comp(img, C('#F4B3B9'), m_neck * 0.95)
    img = comp(img, C('#3A2D36'), m_tail * 0.85)
    img = comp(img, C('#DE5C6C'), m_wing * 0.9)
    img = comp(img, C('#E38D9C'), m_legs * 0.85)
    img = comp(img, C('#3A2D36'), m_tip * 0.8)
    # the air between: far things take on its colour
    img = comp(img, C('#F9DDD3'), np.clip(bird + m_tip, 0, 1) * 0.2)
    return img


def fl_flyers(img, seed):
    """Three flamingos flying low over the water, necks and legs stretched out, black flight feathers at the wing tips."""
    birds = [(742, 944, 1.0, 0.0), (684, 972, 0.82, 0.6), (784, 994, 0.7, 0.25)]

    def part(kind):
        def fn(d, s):
            for (x, y, k, ph) in birds:
                P_ = lambda pts: [(px * s, py * s) for px, py in pts]  # noqa: E731
                if kind == 'body':
                    d.polygon(P_([(x + 8 * k * np.cos(t), y + 2.8 * k * np.sin(t)) for t in np.linspace(0, 2 * np.pi, 24, endpoint=False)]), fill=255)
                    d.line(P_([(x - 6 * k, y - 0.4 * k), (x - 17 * k, y + 0.2 * k), (x - 27 * k, y + 1.4 * k)]), fill=255, width=max(1, int(1.9 * k * s)), joint='curve')
                    d.ellipse([(x - 30.2 * k) * s, (y - 0.6 * k) * s, (x - 25.8 * k) * s, (y + 3.2 * k) * s], fill=255)
                elif kind == 'bill':
                    d.line(P_([(x - 29.5 * k, y + 2.0 * k), (x - 32.0 * k, y + 2.6 * k)]), fill=255, width=max(1, int(1.6 * k * s)))
                elif kind == 'billtip':
                    d.line(P_([(x - 32.0 * k, y + 2.6 * k), (x - 33.4 * k, y + 4.8 * k)]), fill=255, width=max(1, int(1.4 * k * s)))
                elif kind == 'legs':
                    d.line(P_([(x + 6 * k, y + 1.2 * k), (x + 19 * k, y + 2.0 * k), (x + 31 * k, y + 2.6 * k)]), fill=255, width=max(1, int(1.2 * k * s)))
                else:
                    up = 15 + 6 * np.sin(ph * 6.28)
                    for (dx_, sc_) in ((-1.0, 1.0), (2.5, 0.72)):
                        root = (x + dx_ * k, y - 1.0 * k)
                        tip = (x + (dx_ + 6) * k, y - up * sc_ * k)
                        mid = (x + (dx_ + 2.4) * k, y - up * sc_ * 0.55 * k)
                        w_ = 4.4 * k
                        if kind == 'wing':
                            d.polygon(P_([(root[0] - w_, root[1]), (mid[0] - w_ * 0.8, mid[1]), (mid[0] + w_ * 0.7, mid[1] + 0.5 * k), (root[0] + w_, root[1] + 0.8 * k)]), fill=255)
                        else:
                            d.polygon(P_([(mid[0] - w_ * 0.8, mid[1]), tip, (mid[0] + w_ * 0.7, mid[1] + 0.5 * k)]), fill=255)
        return fn
    m_body, m_bill, m_tip, m_legs, m_wing, m_prim = (M(part(k_)) for k_ in ('body', 'bill', 'billtip', 'legs', 'wing', 'prim'))
    img = comp(img, C('#E58E9E'), m_legs * 0.85)
    img = comp(img, C('#F0A2AE'), m_body * 0.95)
    img = comp(img, C('#E56676'), m_wing * 0.92)
    img = comp(img, C('#2E2430'), m_prim * 0.9)
    img = comp(img, C('#F6D9D6'), m_bill * 0.9)
    img = comp(img, C('#2E2430'), m_tip * 0.9)
    hz = np.clip(m_body + m_wing + m_prim + m_legs, 0, 1)
    return comp(img, C('#F9DDD5'), hz * 0.16)


def fl_corner_clouds(img, X, Y, seed):
    """Soft clouds tucked into the top corners, well away from the names."""
    n = fbm(H, W, 6, 5, seed)
    for cx in (-60, 960):
        d = np.hypot((X - cx) / 1.35, Y + 40)
        m = np.clip((n - 0.42) * 3.2, 0, 1) * np.exp(-(d / 250) ** 2)
        m = blur(m, 3)
        img = comp(img, C('#EDDDF0'), np.clip(m * 0.55, 0, 1))
        top = np.clip(m - fl_shift_y(m, 6), 0, 1)
        img = comp(img, C('#FBF1F6'), np.clip(top * 1.2, 0, 0.5))
    return img


def fl_feather(img, X, Y, cx, cy, L, ang, seed):
    """A pink feather drifting on the water, its shadow and a faint ring around it."""
    r = rng(seed)
    u = np.array([np.cos(ang), np.sin(ang)], F)
    n = np.array([-u[1], u[0]], F)
    c = np.array([cx, cy], F)
    shaft = [tuple(c + u * (t - 0.5) * L + n * 3.5 * ((t - 0.5) ** 2 - 0.25) * 4) for t in np.linspace(0, 1, 12)]
    vane = []
    for t in np.linspace(0.12, 1, 14):
        w = 0.17 * L * np.sin(np.pi * min(1, (t - 0.1) / 0.85)) ** 0.7
        vane.append(tuple(c + u * (t - 0.5) * L + n * (3.5 * ((t - 0.5) ** 2 - 0.25) * 4 + w)))
    for t in np.linspace(1, 0.12, 14):
        w = 0.15 * L * np.sin(np.pi * min(1, (t - 0.1) / 0.85)) ** 0.7
        vane.append(tuple(c + u * (t - 0.5) * L + n * (3.5 * ((t - 0.5) ** 2 - 0.25) * 4 - w)))
    m_v = M(lambda d, s: d.polygon([(x * s, y * s) for x, y in vane], fill=255))
    m_s = M(lambda d, s: d.line([(x * s, y * s) for x, y in shaft], fill=255, width=max(1, int(1.2 * s))))
    barbs = np.zeros((H, W), F)
    for t in np.linspace(0.16, 0.96, 22):
        p0 = c + u * (t - 0.5) * L + n * 3.5 * ((t - 0.5) ** 2 - 0.25) * 4
        for sg in (-1, 1):
            p1 = p0 + n * sg * 0.16 * L + u * 0.12 * L
            cv2.line(barbs, (int(p0[0] * 4), int(p0[1] * 4)), (int(p1[0] * 4), int(p1[1] * 4)), 1.0, 1, cv2.LINE_AA, 2)
    barbs = blur(barbs, 0.5) * m_v
    sh = blur(np.roll(np.roll(m_v, 3, 0), 2, 1), 2.0)
    img = comp(img, C('#B79AB9'), np.clip(sh * 0.3, 0, 1))
    tone = np.clip(((X - cx) * u[0] + (Y - cy) * u[1]) / L + 0.5, 0, 1)
    col = ramp(tone, [(0, hexc('FADADB')), (0.55, hexc('F4B0B9')), (1, hexc('E57A8B'))])
    img = comp(img, col, m_v * 0.95)
    img = comp(img, C('#FFF2F0'), barbs * 0.35)
    img = comp(img, C('#E58D9B'), m_s * 0.8)
    ring = np.zeros((H, W), F)
    for a0, a1, sc in ((200, 330, 1.0), (25, 150, 1.0), (215, 300, 1.45)):
        cv2.ellipse(ring, (int(cx * 4), int((cy + 2) * 4)), (int(L * 0.72 * sc * 4), int(L * 0.15 * sc * 4)), float(np.degrees(ang) * 0.3), a0, a1, 1.0 / sc, 2, cv2.LINE_AA, 2)
    return comp(img, C('#FFF0E4'), np.clip(blur(ring, 0.9) * 0.3, 0, 1))


# ------------------------------------------------------------------ the pair, painted at twice the card's size
class FlCanvas:
    def __init__(self, y0, y1):
        self.oy = y0
        self.h = int((y1 - y0) * FL_S)
        self.w = W * FL_S
        self.rgb = np.zeros((self.h, self.w, 3), F)
        self.a = np.zeros((self.h, self.w), F)
        yy, xx = np.mgrid[0:self.h, 0:self.w].astype(F)
        self.X = (xx + 0.5) / FL_S
        self.Y = (yy + 0.5) / FL_S + y0

    def mask(self, fn, ss=2):
        """fn(d, tp, k): draw in white; tp maps card points to drawing points, k scales widths."""
        k = FL_S * ss
        im = Image.new('L', (self.w * ss, self.h * ss), 0)
        d = ImageDraw.Draw(im)
        tp = lambda pts: [(float(x) * k, (float(y) - self.oy) * k) for x, y in pts]  # noqa: E731
        fn(d, tp, k)
        if ss > 1:
            im = im.resize((self.w, self.h), Image.LANCZOS)
        return np.asarray(im).astype(F) / 255.0

    def paint(self, m, col, k=1.0, sl=None):
        c = C(col) if isinstance(col, str) else np.asarray(col, F)
        sl = sl or (slice(None), slice(None))
        a = np.clip(m * k, 0, 1)
        self.rgb[sl], self.a[sl] = fl_over(self.rgb[sl], self.a[sl], c, a)

    def down(self):
        rgb = cv2.resize(self.rgb * self.a[..., None], (W, self.h // FL_S), interpolation=cv2.INTER_AREA)
        a = cv2.resize(self.a, (W, self.h // FL_S), interpolation=cv2.INTER_AREA)
        rgb = rgb / np.maximum(a, 1e-4)[..., None]
        return np.clip(rgb, 0, 1), np.clip(a, 0, 1)


class FlBird:
    """One of the pair, in card coordinates. side=+1: the left bird, facing right; -1: the right one, mirrored."""

    def __init__(self, side, seed):
        self.side, self.seed = side, seed
        self.r = rng(seed)
        self.cx, self.cy, self.a, self.b, self.th = 318.0, 1212.0, 116.0, 54.0, -0.1
        a, b = self.a, self.b
        body = []
        for t in np.linspace(0, 2 * np.pi, 160, endpoint=False):
            c, s = np.cos(t), np.sin(t)
            u = a * c
            v = b * s * (1 + 0.16 * c)
            if s < 0:
                v *= 1 - 0.1 * np.exp(-((c + 0.1) / 0.5) ** 2)       # a slightly flatter back
            if c < -0.55:
                v *= 1 - 0.3 * (-c - 0.55) / 0.45                       # the rump narrows toward the tail
            body.append(self.B(u, v))
        self.body = body
        nk = [(408, 1198), (424, 1166), (410, 1128), (376, 1085), (336, 1036), (306, 988), (300, 944), (318, 908), (354, 886),
              (396, 884), (424, 902), (431, 932)]
        self.neck = crspline([self.mx(p) for p in nk], 12, closed=False)
        self.neck_w = [44, 35, 27, 23, 21, 20, 19.5, 19, 18.5, 18, 18, 18]
        tip = np.array(self.neck[-1], F)
        dv = tip - np.array(self.neck[-5], F)
        dv /= np.linalg.norm(dv)
        self.dv = dv
        self.hc = tip + dv * 8
        self.face = self.hc + dv * 11
        self.d2 = fl_rot(dv, 0.78 * side)
        self.p1 = self.face + dv * 22
        self.tipb = self.p1 + self.d2 * 27
        legs = []
        for (u0, jdx, fdx) in ((-14.0, -10.0, 3.0), (9.0, -8.0, -1.0)):
            top = np.array(self.B(u0, b * 0.78), F)
            joint = np.array([top[0] + jdx * side, FL_WL - 100 + self.r.normal() * 3], F)
            foot = np.array([top[0] + fdx * side, FL_WL + 12], F)
            legs.append((top, joint, foot))
        self.legs = legs

    def mx(self, p):
        return (p[0], p[1]) if self.side > 0 else (900.0 - p[0], p[1])

    def B(self, u, v):
        x = self.cx + u * np.cos(self.th) - v * np.sin(self.th)
        y = self.cy + u * np.sin(self.th) + v * np.cos(self.th)
        return self.mx((x, y))

    def Binv(self, X, Y):
        Xl = X if self.side > 0 else 900.0 - X
        dx, dy = Xl - self.cx, Y - self.cy
        u = dx * np.cos(self.th) + dy * np.sin(self.th)
        v = -dx * np.sin(self.th) + dy * np.cos(self.th)
        return u, v


def fl_strokes(cv, paths, width, ss=1):
    """A mask of many thin strokes (lists of card points)."""
    def fn(d, tp, k):
        for p in paths:
            d.line(tp(p), fill=255, width=max(1, int(round(width * k))), joint='curve')
    return cv.mask(fn, ss)


def fl_paint_bird(cv, bd, seed):
    r = rng(seed)
    side, a, b = bd.side, bd.a, bd.b
    # --- masks
    m_body = cv.mask(lambda d, tp, k: d.polygon(tp(bd.body), fill=255))
    m_neck = cv.mask(lambda d, tp, k: d.polygon(tp(fl_tube(bd.neck, bd.neck_w)), fill=255))
    hc, dv = bd.hc, bd.dv
    nv = np.array([-dv[1], dv[0]], F)
    head = [tuple(hc + dv * (17.5 * np.cos(t)) + nv * (13.0 * np.sin(t) * (1 + 0.1 * np.cos(t)))) for t in np.linspace(0, 2 * np.pi, 48, endpoint=False)]
    m_head = cv.mask(lambda d, tp, k: d.polygon(tp(head), fill=255))
    face, p1, tipb, d1, d2 = bd.face, bd.p1, bd.tipb, dv, bd.d2
    n1 = np.array([-d1[1], d1[0]], F)
    n2 = np.array([-d2[1], d2[0]], F)
    sgn = side
    ven, ven2 = n1 * side, n2 * side                                         # toward the throat: the bill bends that way
    dor, dor2 = -ven, -ven2
    bill = [face + dor * 7.5, p1 + dor * 6.6, p1 + dor * 5.2 + d2 * 9, tipb + dor2 * 2.1, tipb + d2 * 2.2, tipb + ven2 * 2.3,
            p1 + ven * 4.0 + d2 * 7 + ven2 * 2.0, p1 + ven * 9.2 - d1 * 3, face + ven * 8.2]
    bill = [tuple(p) for p in bill]
    m_bill = cv.mask(lambda d, tp, k: d.polygon(tp(crspline(bill, 6)), fill=255))
    cut = p1 + d2 * 6.5
    m_tip = cv.mask(lambda d, tp, k: d.polygon(tp([tuple(cut + n2 * 30 - d2 * 3), tuple(cut + n2 * 30 + d2 * 60), tuple(cut - n2 * 30 + d2 * 60), tuple(cut - n2 * 30 + d2 * 6)]), fill=255)) * m_bill

    def leg_draw(d, tp, k):
        for top, joint, foot in bd.legs:
            d.polygon(tp(fl_tube([tuple(top), tuple((top + joint) / 2), tuple(joint)], [9.5, 7.6, 7.2])), fill=255)
            d.polygon(tp(fl_tube([tuple(joint), tuple((joint + foot) / 2), tuple(foot)], [6.8, 6.0, 6.2])), fill=255)
            jx, jy = tp([tuple(joint + np.array([-2.0 * sgn, 0.0], F))])[0]
            rr_ = 5.0 * k
            d.ellipse([jx - rr_, jy - rr_ * 1.2, jx + rr_, jy + rr_ * 1.2], fill=255)
    m_legs = cv.mask(leg_draw)

    # --- volume: each part bulges by its own thickness, lit from the upper left
    def bulge(m, w):
        return bevel(m, w * FL_S, 'round') * w * FL_S * 0.85
    hgt = np.maximum(bulge(m_body, 44), bulge(m_neck, 10.5))
    hgt = np.maximum(hgt, bulge(m_head, 12))
    hgt = np.maximum(hgt, bulge(m_bill, 7) * 0.9)
    nrm = normals(blur(hgt, 1.4), 1 / 8)
    dif = np.clip((nrm * FL_LIGHT).sum(2), 0, 1)
    up = np.clip(-nrm[..., 1], 0, 1)
    down = np.clip(nrm[..., 1], 0, 1)
    nrm_l = normals(blur(bulge(m_legs, 3.6), 0.8), 1 / 8)
    dif_l = np.clip((nrm_l * FL_LIGHT).sum(2), 0, 1)

    pink = [(0.0, hexc('B5506B')), (0.28, hexc('D6738A')), (0.52, hexc('EC97A4')), (0.74, hexc('F6B6BC')), (0.9, hexc('FCD3D1')), (1.0, hexc('FFE8E0'))]
    flesh = np.clip(m_body + m_neck + m_head, 0, 1)
    mott = 1 + 0.06 * (fbm(cv.h, cv.w, 40, 3, seed + 1) - 0.5)
    col = ramp(np.clip(dif * 0.9 + 0.07, 0, 1), pink) * mott[..., None]
    col = comp(col, C('#FFD9C2'), np.clip(down * 0.35, 0, 1) * 0.6)          # warm light bounced up from the water
    legc = ramp(np.clip(dif_l * 0.9 + 0.05, 0, 1), [(0, hexc('A94962')), (0.45, hexc('D46E84')), (0.8, hexc('EE98A6')), (1, hexc('FAC4C6'))])
    cv.paint(m_legs, legc)
    cv.paint(flesh, col)

    # --- soft feather strokes on the neck and body
    neck = np.array(bd.neck, F)
    seg = np.linalg.norm(np.diff(neck, axis=0), axis=1)
    sarc = np.concatenate([[0], np.cumsum(seg)])
    tg = np.gradient(neck, axis=0)
    tg /= np.maximum(np.linalg.norm(tg, axis=1, keepdims=True), 1e-6)
    nm = np.stack([-tg[:, 1], tg[:, 0]], 1)
    wv = np.interp(np.linspace(0, 1, len(neck)), np.linspace(0, 1, len(bd.neck_w)), bd.neck_w)
    lite, dark = [], []
    for _ in range(420):
        s0 = r.random() * sarc[-1] * 0.98
        L = 8 + r.random() * 16
        o = (r.random() * 2 - 1) * 0.42
        idx = np.searchsorted(sarc, np.linspace(s0, min(s0 + L, sarc[-1]), 6))
        idx = np.clip(idx, 0, len(neck) - 1)
        pts = [tuple(neck[i] + nm[i] * o * wv[i] / 2) for i in idx]
        (lite if r.random() < 0.55 else dark).append(pts)
    for _ in range(700):
        u0 = (r.random() * 2 - 1) * a * 0.95
        v0 = (r.random() * 2 - 1) * b * 0.95
        L = 9 + r.random() * 18
        bend = (v0 / b) * 4
        pts = [bd.B(u0 - L * q, v0 + bend * q * q) for q in np.linspace(0, 1, 5)]
        (lite if r.random() < 0.5 else dark).append(pts)
    sm_l = blur(fl_strokes(cv, lite, 1.1), 0.7) * flesh
    sm_d = blur(fl_strokes(cv, dark, 1.1), 0.7) * flesh
    cv.paint(sm_l, C('#FFE1DD'), 0.28)
    cv.paint(sm_d, C('#C75C76'), 0.16)

    # --- the folded wing: coral coverts in overlapping rows, a plume of long tertials and black primaries under it
    U, V = bd.Binv(cv.X, cv.Y)
    wing_uv = [(0.62 * a, -0.84 * b), (0.25 * a, -1.0 * b), (-0.35 * a, -1.0 * b), (-0.8 * a, -0.72 * b), (-1.0 * a, -0.3 * b),
               (-0.86 * a, 0.2 * b), (-0.4 * a, 0.46 * b), (0.1 * a, 0.42 * b), (0.44 * a, 0.18 * b), (0.62 * a, -0.36 * b)]
    m_wing = cv.mask(lambda d, tp, k: d.polygon(tp(crspline([bd.B(u, v) for u, v in wing_uv], 8)), fill=255)) * m_body
    m_wing = blur(m_wing, 1.2)
    # shadow the wing casts on the flank below it
    sh = np.clip(fl_shift_y(blur(m_wing, 5), 7) - m_wing, 0, 1) * m_body
    cv.paint(sh, C('#B65A72'), 0.45)
    # coverts: rows of scallops whose rounded tips point to the tail
    wob = fbm(cv.h, cv.w, 30, 2, seed + 5) - 0.5
    Uw, Vw = U + wob * 5, V + (fbm(cv.h, cv.w, 30, 2, seed + 6) - 0.5) * 4
    u_front = 0.66 * a
    wdist = np.maximum(u_front - Uw, 0)
    L0, gg = 11.0, 0.1
    cu = np.log1p(gg * wdist / L0) / gg
    Lv = 9.5 + 4.0 * np.clip((Vw + b) / (1.4 * b), 0, 1)
    rv = (Vw + 1.05 * b) / Lv
    row = np.floor(rv)
    cvv = rv - row - 0.5
    tt = cu + 0.5 * np.mod(row, 2) + 0.9 * cvv ** 2 + 0.18 * fl_hash(row, 3.1)
    n = np.floor(tt)
    f = tt - n
    hsh = fl_hash(row + 17 * side, n)
    shade = 0.8 + 0.2 * sstep(0.0, 0.55, f) - 0.04 * sstep(0.9, 1.0, f)
    rimf = np.exp(-((1 - f) / 0.09) ** 2)
    low = np.clip((V + 0.15 * b) / (0.55 * b), 0, 1)                        # the lower rows are paler
    front = np.clip((U - 0.1 * a) / (0.5 * a), 0, 1)                         # and so are the small ones at the shoulder
    cov = ramp(np.clip(hsh * 0.55 + low * 0.55 + front * 0.25, 0, 1), [(0, hexc('D63C55')), (0.3, hexc('E34F61')), (0.6, hexc('EC6C77')), (0.85, hexc('F38E96')), (1.0, hexc('F7A9AD'))])
    cov = cov * (shade * (0.88 + 0.2 * dif))[..., None]
    cov = comp(cov, C('#FFCFCB'), np.clip(blur(rimf, 0.8) * 0.4, 0, 1))
    soft_edge = blur(m_wing, 2.5) * m_body * np.clip(1 - 0.35 * low - 0.45 * front, 0, 1)
    cv.paint(soft_edge, cov, 0.96)
    # black primaries, mostly hidden: a dark wedge at the back, under the plume
    prim = []
    for (u0, v0, u1, v1, w_) in ((-0.5 * a, 0.2 * b, -a - 30, 0.52 * b, 15), (-0.62 * a, 0.3 * b, -a - 22, 0.66 * b, 11)):
        mid = bd.B((u0 + u1) / 2, (v0 + v1) / 2 + 5)
        prim.append((crspline([bd.B(u0, v0), mid, bd.B(u1, v1)], 10, closed=False), w_))
    m_prim = cv.mask(lambda d, tp, k: [d.polygon(tp(fl_tube(pp, [w_, w_ * 0.95, w_ * 0.6, 1.6])), fill=255) for pp, w_ in prim])
    cv.paint(m_prim, ramp(np.clip(dif * 0.8, 0, 1), [(0, hexc('140E16')), (0.6, hexc('2B2230')), (1, hexc('574A5A'))]))
    # the plume: long pink tertials falling over the tail, soft and feathery
    plume = []
    for (u0, v0, u1, v1, w_, bow) in ((-0.18 * a, -0.9 * b, -a - 22, 0.28 * b, 24, -14), (-0.3 * a, -0.62 * b, -a - 30, 0.42 * b, 24, -10),
                                      (-0.42 * a, -0.3 * b, -a - 34, 0.52 * b, 21, -5), (-0.24 * a, -0.2 * b, -a - 18, 0.56 * b, 20, -2),
                                      (-0.5 * a, 0.05 * b, -a - 26, 0.62 * b, 17, 2)):
        mid = bd.B((u0 + u1) / 2, (v0 + v1) / 2 + bow)
        plume.append((crspline([bd.B(u0, v0), mid, bd.B(u1, v1)], 14, closed=False), w_))
    m_plume = cv.mask(lambda d, tp, k: [d.polygon(tp(fl_tube(pp, [w_ * 0.5, w_ * 0.95, w_, w_ * 0.8, w_ * 0.45, 2])), fill=255) for pp, w_ in plume])
    m_plume = blur(m_plume, 0.8)
    pcol = ramp(np.clip(dif * 0.8 + 0.12, 0, 1), [(0, hexc('C64B64')), (0.45, hexc('E4697A')), (0.8, hexc('F39AA2')), (1, hexc('FBC4C4'))])
    cv.paint(m_plume, pcol, 0.94)
    barbs = []
    for pp, w_ in plume:
        pp = np.array(pp, F)
        for i in range(2, len(pp) - 2, 2):
            tgt = pp[i + 1] - pp[i - 1]
            tgt /= np.linalg.norm(tgt)
            nn = np.array([-tgt[1], tgt[0]], F)
            for sgn_ in (-1, 1):
                L = w_ * (0.5 + 0.15 * r.random())
                barbs.append([tuple(pp[i]), tuple(pp[i] + nn * sgn_ * L * 0.55 - tgt * L * 0.85)])
    m_barb = blur(fl_strokes(cv, barbs, 0.8), 0.6) * m_plume
    cv.paint(m_barb, C('#FFD9D5'), 0.3)
    shafts = blur(fl_strokes(cv, [pp for pp, _ in plume], 0.8), 0.6) * m_plume
    cv.paint(shafts, C('#C0465F'), 0.3)
    # each plume feather throws a soft shadow on the one under it
    psh = np.clip(fl_shift_y(blur(m_plume, 3), 4) - m_plume, 0, 1)
    cv.paint(psh * m_body, C('#B04A66'), 0.3)

    # --- head, face and bill
    cv.paint(m_head, ramp(np.clip(dif * 0.9 + 0.08, 0, 1), pink))
    fc = face - dv * 3
    m_face = cv.mask(lambda d, tp, k: d.ellipse([tp([tuple(fc)])[0][0] - 10 * k, tp([tuple(fc)])[0][1] - 9 * k, tp([tuple(fc)])[0][0] + 10 * k, tp([tuple(fc)])[0][1] + 9 * k], fill=255)) * m_head
    cv.paint(blur(m_face, 3), C('#FBE6DF'), 0.6)
    bcol = ramp(np.clip(dif * 0.85 + 0.1, 0, 1), [(0, hexc('C79298')), (0.5, hexc('EECACA')), (1, hexc('FFF2EE'))])
    cv.paint(m_bill, bcol)
    cv.paint(m_tip, ramp(np.clip(dif * 0.9, 0, 1), [(0, hexc('0E0A0E')), (0.7, hexc('2A2128')), (1, hexc('6E606A'))]))
    gape = [tuple(face + ven * 2.5), tuple(p1 + ven * 3.0 + d2 * 2), tuple(tipb + ven2 * 0.4 - d2 * 4)]
    m_gape = blur(fl_strokes(cv, [crspline(gape, 6, closed=False)], 0.7), 0.5) * m_bill
    cv.paint(m_gape, C('#6E4652'), 0.4)
    ec = hc + dv * 3.0 + dor * 4.6
    def dot(rr_):
        return cv.mask(lambda d, tp, k: d.ellipse([tp([tuple(ec)])[0][0] - rr_ * k, tp([tuple(ec)])[0][1] - rr_ * k, tp([tuple(ec)])[0][0] + rr_ * k, tp([tuple(ec)])[0][1] + rr_ * k], fill=255))
    cv.paint(dot(3.0), C('#F2C24E'))
    cv.paint(dot(1.45), C('#1C1418'))
    cv.paint(dot(0.6), C('#FFF8EC'), 0.8)

    # --- painterly finish: pigment pooled at the edges, and a warm rim where the sun is behind them
    allm = np.clip(flesh + m_prim + m_legs + m_bill + m_plume, 0, 1)
    edge = np.clip(allm - blur(allm, 2.6), 0, 1)
    sx, sy, _ = FL_SUN
    near = np.exp(-((np.hypot(cv.X - sx, cv.Y - sy)) / 320) ** 2)
    cv.paint(edge * (0.3 + 0.9 * near) * (cv.Y < FL_WL), C('#FFE4CB'), 0.75)
    return allm


def d_flamingo():
    X, Y = grid(H, W)
    seed = 9101
    sky = fl_sky(X, Y, seed)
    sky = fl_corner_clouds(sky, X, Y, seed + 5)
    sky, _ = fl_mangroves(sky, X, Y, seed + 10)
    img = fl_water(sky, X, Y, seed + 20)
    img = fl_far_birds(img, X, Y, seed + 30)
    img = fl_flyers(img, seed + 35)

    # --- the pair
    cv = FlCanvas(FL_OY, H)
    birds = [FlBird(1, seed + 40), FlBird(-1, seed + 50)]
    for bd in birds:
        fl_paint_bird(cv, bd, bd.seed)
    rgb, al = cv.down()
    y0 = FL_OY
    pair_rgb = np.zeros((H, W, 3), F)
    pair_a = np.zeros((H, W), F)
    pair_rgb[y0:] = rgb
    pair_a[y0:] = al
    # their reflection below their feet
    above = pair_a * (Y < FL_WL)
    n_ = fbm(H, W, 40, 2, seed + 60)
    rip = cv2.resize(fbm(H // 6, W, 30, 3, seed + 61), (W, H), interpolation=cv2.INTER_CUBIC)
    my = np.clip(2 * FL_WL - Y + (n_ - 0.5) * 6, 0, H - 1)
    mx = np.clip(X + (rip - 0.5) * 10 * np.clip((Y - FL_WL) / 110, 0, 1.6), 0, W - 1)
    ra = cv2.remap(above, mx.astype(F), my.astype(F), cv2.INTER_LINEAR) * (Y > FL_WL)
    rr = cv2.remap(pair_rgb, mx.astype(F), my.astype(F), cv2.INTER_LINEAR)
    ra = blur_xy(ra, 0.7, 1.8) * np.exp(-(Y - FL_WL) / 240)
    img = comp(img, rr * 0.84 + np.array([0.05, 0.03, 0.06], F), ra * 0.55)
    smear = np.zeros((H, W), F)
    for bd in birds:
        bx = bd.B(0, 0)[0]
        smear += np.exp(-((X - bx) / 70) ** 2) * np.clip((Y - 1520) / 70, 0, 1)
    sm_n = cv2.resize(fbm(H // 10, W // 2, 20, 3, seed + 62), (W, H), interpolation=cv2.INTER_CUBIC)
    smear = smear * np.clip((sm_n - 0.35) * 2.2, 0, 1)
    img = comp(img, C('#EFA3B2'), np.clip(smear * 0.32, 0, 1))
    # rings where the legs meet the water
    rings = np.zeros((H * 2, W * 2), F)
    for bd in birds:
        for top, joint, foot in bd.legs:
            x = float(foot[0])
            for k_, (rx, ry) in enumerate(((8, 2.0), (16, 3.4), (26, 5.2))):
                cv2.ellipse(rings, (int(x * 2), int((FL_WL + 1) * 2)), (int(rx * 2), int(ry * 2)), 0, 0, 360, 1.0 - 0.3 * k_, 2, cv2.LINE_AA)
    rings = blur(cv2.resize(rings, (W, H), interpolation=cv2.INTER_AREA), 0.5)
    img = comp(img, C('#FFF1E4'), np.clip(rings * 0.7, 0, 1))
    img = comp(img, C('#B193B6'), np.clip(fl_shift_y(rings, 2) * 0.22, 0, 1))
    img = fl_feather(img, X, Y, 196, 1546, 56, -0.32, seed + 66)
    # the birds themselves, the legs fading into the water
    sink = np.clip((FL_WL + 3 - Y) / 6, 0, 1)
    img = comp(img, pair_rgb, pair_a * sink)

    # paper: tooth and fibres over everything, as on a painted card
    tooth = norm01(fbm(H, W, 260, 2, seed + 70) * 0.6 + fbm(H, W, 80, 2, seed + 71) * 0.4)
    img = img * (1 - (0.035 + 0.025 * np.clip((Y - 860) / 300, 0, 1)) * (tooth - 0.5))[..., None]
    return finish(img, 0.05, 0.008, seed + 80)
