"""Invitation background, part AI: «مراكب ورق», paper boats setting out across Kuwait Bay at sunrise (Kuwaiti;
newborn, graduation).

The bay is perfectly calm at sunrise. A soft peach-to-cream sky rises over a still sea; the low sun sits just above
a hazy horizon, right of the middle, and lays a glittering path across the water. A little fleet of folded paper boats
sets out toward it. In front, a larger boat of cream paper with a raised bow and a high stern carries a tall lateen
sail like a dhow's: one triangle of paper folded once from the peak to the foot, its head hemmed over a yard of rolled
paper that overhangs both ends, a rolled-paper mast raked forward behind it, and a band of Kuwaiti Sadu weave printed
across it (red borders, sawtooth teeth on black lines, a row of «eye» diamonds in deep red, black and white). Behind
it three plain paper boats of the classic kind, with a folded fin for a sail, in soft white, blush coral and pale
sand, each farther off, the last one tiny against the sun's path. The sun is behind the fleet, so the paper glows: the
big sail is lit through like a lantern, the print shows through it (the red glows, the black stays dark), the mast's
shadow falls across it from behind, and the cloudy fibres of the sheet show; single layers glow warm while folded
stacks of paper stay cool lilac-grey, the facets turned to the sun are warm, and the folded edges catch a thin rim of
light. Each boat sits in the water with a dark wet line and a broken reflection, and trails a gentle V of ripples and
a few rings. Three gulls far off near the sun. The sky above the horizon is left clean for the text.

How it is drawn. A camera stands a hand's height above the water looking level across it (the horizon is a straight
row of the card). Each boat is a small mesh of flat facets in centimetres, the way the paper is folded: on each side a
wall and a triangular panel up to the bow or stern tip, with the cuff of the brim folded up along the top; the sail in
two facets; the sticks as thin prisms. A z-buffer rasteriser draws the facets at three times the card's size; every
pixel finds its point on its facet, so it knows where it lies on the flat sheet (the paper's tooth and the cloudy
formation of its fibres, the printed band, how many layers of paper it is there), and is lit by the sun on its own
side, by the sun shining through the paper from behind (less through more layers, warmer and deeper through the red
ink, not at all through the black, cut off where the mast or the yard is in the way), and by the sky and the water
around it. Creases, the folded edges and the edges of the folded layers are drawn on top where they show, and the part
of a hull under water is dropped. The water is a height field of many small wave trains, mostly running toward us,
the fine ones only in patches, plus each boat's wake and rings; every train fades where it gets finer than a pixel,
and the slope it loses roughens the water there instead (rough water mirrors less and lets the glitter spread). Each
water pixel bends its view ray off the rippled surface: the ray picks up the sky, or a boat (each boat is drawn a
second time as the water mirrors it, from below), mixed with the colour of the water by the Fresnel law; where the
surface faces just right the sun flashes back as glitter, from the ripples we see and from the sparkles of the ones too
fine to see. Then the gulls, a soft bloom round the brightest light, a film's shoulder, and grain."""
import numpy as np
import cv2
from PIL import Image, ImageDraw
from kit import *  # noqa: F401,F403
from kit import H, W, F, fbm, blur, grid, rng, hexc, finish
from lib import tile_fbm

# ------------------------------------------------------------------ the camera and the sun
MK_F = 1400.0                  # focal length in card pixels
MK_HZ = 995.0                  # the horizon row
MK_CX = 450.0
MK_HC = 18.6                   # the camera's height above the water, in cm
MK_SUN_XY = (650.0, 953.0)     # where the sun's centre sits in the card
MK_SUN_R = 21.0


def mk_unit(v):
    v = np.asarray(v, np.float64)
    return v / np.linalg.norm(v)


def mk_lin(c):
    return np.power(np.clip(np.asarray(c, F), 0, None), 2.2).astype(F)


def mk_hex(h):
    return mk_lin(np.array(hexc(h), F) / 255.0)


def mk_disp(x):
    return np.power(np.clip(x, 0, None), 1 / 2.2).astype(F)


MK_SUN = mk_unit(((MK_SUN_XY[0] - MK_CX) / MK_F, (MK_HZ - MK_SUN_XY[1]) / MK_F, 1.0))
# the light on the paper comes from the sun but a little more from the side (it reads better on the facets)
MK_LIGHT = mk_unit((np.sin(np.radians(36)) * np.cos(np.radians(6)), np.sin(np.radians(6)),
                    np.cos(np.radians(36)) * np.cos(np.radians(6))))


def mk_sstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# ------------------------------------------------------------------ the sky
MK_SKY = [(0.0, 'FBE2C8'), (0.7, 'F9D5B7'), (2.0, 'F7CAAA'), (4.5, 'F6CDB0'), (9.0, 'F6D6BE'), (16.0, 'F6DFCB'),
          (25.0, 'F5E6D8'), (40.0, 'F3E8DF')]
MK_SKY_E = np.array([e for e, _ in MK_SKY], F)
MK_SKY_C = np.array([mk_hex(h) for _, h in MK_SKY], F)
MK_GLOW = mk_hex('FFEBCB')
MK_GLOW2 = mk_hex('FFD9AE')


def mk_sky(dx, dy, dz):
    """Linear radiance of the sky in a direction (unit vectors as arrays): peach low down, cream higher, a warm glow
    round the sun that spreads along the horizon."""
    e = np.degrees(np.arcsin(np.clip(dy, 0, 1))).astype(F)
    col = np.stack([np.interp(e, MK_SKY_E, MK_SKY_C[:, c]) for c in range(3)], -1).astype(F)
    cosg = dx * MK_SUN[0] + dy * MK_SUN[1] + dz * MK_SUN[2]
    g = np.arccos(np.clip(cosg, -1, 1)).astype(F)
    # the glow: tight round the disc, then broad, flattened along the horizon
    az = np.arctan2(dx, dz) - np.arctan2(MK_SUN[0], MK_SUN[2])
    flat = np.sqrt((az * 0.62) ** 2 + (np.radians(e) - np.arcsin(MK_SUN[1])) ** 2)
    glow = 0.9 * np.exp(-g / 0.018) + 0.32 * np.exp(-g / 0.06) + 0.22 * np.exp(-flat / 0.16) + 0.10 * np.exp(-flat / 0.5)
    low = np.exp(-e / 7.0)
    col = col + (glow * (0.45 + 0.55 * low))[..., None] * MK_GLOW * 0.55
    col = col + (np.exp(-flat / 0.3) * low * 0.10)[..., None] * MK_GLOW2
    return col.astype(F)


def mk_dirs(x, y):
    """Unit view directions for card pixel coordinates (camera level, principal point on the horizon)."""
    dx = (x - MK_CX) / MK_F
    dy = (MK_HZ - y) / MK_F
    n = np.sqrt(dx * dx + dy * dy + 1)
    return (dx / n).astype(F), (dy / n).astype(F), (1 / n).astype(F)


def mk_sky_image(seed):
    x, y = grid(H, W)
    dx, dy, dz = mk_dirs(x, y)
    sky = mk_sky(dx, np.maximum(dy, 0), dz)
    # the faintest drift of high haze, quiet where the words go
    drift = cv2.resize(fbm(H // 10, W // 2, 5, 4, seed), (W, H), interpolation=cv2.INTER_CUBIC) - 0.5
    sky = sky * (1 + 0.018 * drift)[..., None]
    # long thin strands of cloud low in the sky, lit from below near the sun
    st = cv2.resize(fbm(H // 14, W, 7, 5, seed + 1), (W, H), interpolation=cv2.INTER_CUBIC)
    band = np.exp(-((y - 930) / 26) ** 2) + 0.7 * np.exp(-((y - 885) / 16) ** 2)
    cl = np.clip((st - 0.52) * 3.2, 0, 1) * band
    cl = cv2.GaussianBlur(cl, (0, 0), sigmaX=9, sigmaY=1.6)
    near = np.exp(-((x - MK_SUN_XY[0]) / 300) ** 2)
    sky = sky * (1 - 0.05 * cl)[..., None] + (cl * near * 0.14)[..., None] * MK_GLOW
    # the sun: a pale gold disc, the bottom of it dimmed and warmed by the haze
    sx, sy = MK_SUN_XY
    r = np.hypot(x - sx, y - sy)
    disc = np.clip(MK_SUN_R - r + 0.5, 0, 1)
    limb = 1 - 0.22 * np.clip(r / MK_SUN_R, 0, 1) ** 2
    dim = 1 - 0.45 * mk_sstep(sy - 4, MK_HZ, y)
    sun = mk_hex('FFF4DE')[None, None, :] * (5.0 * limb * dim)[..., None]
    sun = sun * np.stack([np.ones_like(dim), 1 - 0.06 * (1 - dim), 1 - 0.22 * (1 - dim)], -1)
    sky = sky * (1 - disc)[..., None] + sun * disc[..., None]
    return sky.astype(F)


# ------------------------------------------------------------------ the water's height field
class Waves:
    """Wave trains on the bay in cm: long low swells, ripples and fine capillary ripples (in patches), each faded where
    it gets finer than a pixel; the slope that fades goes into a variance that widens the sun's glitter."""

    def __init__(self, seed):
        r = rng(seed)
        comps = []
        # (shortest, longest wavelength in cm, slope, spread of directions, count, patchy)
        groups = [(80, 260, 0.006, 0.30, 5, False), (22, 70, 0.007, 0.32, 8, False),
                  (6.5, 20, 0.008, 0.45, 10, True), (2.0, 6.0, 0.014, 0.9, 10, True)]
        for lo, hi, slope, spread, n, patchy in groups:
            for _ in range(n):
                lam = float(np.exp(r.uniform(np.log(lo), np.log(hi))))
                k = 2 * np.pi / lam
                ang = float(r.normal(0, spread)) + (np.pi if r.random() < 0.35 else 0.0)
                s = slope * float(r.uniform(0.6, 1.25))
                comps.append((k * np.sin(ang), k * np.cos(ang), s / k, float(r.uniform(0, 2 * np.pi)), patchy))
        self.comps = comps
        self.patch = tile_fbm(256, 4, 4, seed + 7).astype(F)
        self.wakes = []

    def patchiness(self, X, Z):
        """0..1: where a breath of wind roughens the fine ripples (cat's paws), smooth glassy water between."""
        u = (X / 420.0 * 256.0) % 256.0
        v = (Z / 260.0 * 256.0) % 256.0
        p = cv2.remap(self.patch, u.astype(F), v.astype(F), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
        return mk_sstep(0.38, 0.68, p)

    def field(self, X, Z, fx, fz):
        """Slopes (hx, hz) of the surface and the variance of the slopes too fine to resolve, at world points X, Z where
        one sample covers fx by fz cm."""
        hx = np.zeros_like(X)
        hz = np.zeros_like(X)
        var = np.zeros_like(X)
        pat = self.patchiness(X, Z)
        for kx, kz, a, ph, patchy in self.comps:
            att = np.exp(-0.6 * ((kx * fx) ** 2 + (kz * fz) ** 2))
            amp = a * (0.12 + 0.88 * pat if patchy else 1.0)
            c = np.cos(kx * X + kz * Z + ph)
            g = amp * att * c
            hx += g * kx
            hz += g * kz
            var += 0.5 * (amp * np.hypot(kx, kz)) ** 2 * (1 - att * att)
        for wk in self.wakes:
            wk.add(X, Z, fx, fz, hx, hz, var)
        return hx, hz, var


class Wake:
    """A boat's gentle V of ripples off the bow, a few rings round the hull, and short transverse ripples behind."""

    def __init__(self, bow, centre, heading, scale, amp=1.0, lam=1.7):
        self.bx, self.bz = bow
        self.cx, self.cz = centre
        self.fx, self.fz = np.sin(heading), np.cos(heading)
        self.lx, self.lz = -self.fz, self.fx
        self.s = scale
        self.amp = amp
        self.lam = lam

    def add(self, X, Z, fx, fz, hx, hz, var):
        s = self.s
        dx, dz = X - self.bx, Z - self.bz
        u = -(dx * self.fx + dz * self.fz)                 # distance behind the bow
        w = dx * self.lx + dz * self.lz
        far = u > -0.5 * s
        if not far.any():
            return
        tanA = np.tan(np.radians(19.5))
        sg = np.sign(w)
        q = np.abs(w) - np.maximum(u, 0) * tanA          # across the arm of the V
        k = 2 * np.pi / (self.lam * s / 12.0)
        gx = sg * self.lx + tanA * self.fx                 # gradient of q
        gz = sg * self.lz + tanA * self.fz
        att = np.exp(-0.6 * k * k * ((gx * fx) ** 2 + (gz * fz) ** 2))
        env = self.amp * 0.030 * (s / 12.0) * np.exp(-np.maximum(u, 0) / (6.0 * s)) * mk_sstep(0.0, 0.25 * s, u)
        inner = (0.22 * s + 0.10 * np.maximum(u, 0))               # several crests inside each arm, spreading
        env = env * np.exp(-(np.minimum(q, 0) / inner) ** 2) * np.exp(-np.maximum(q, 0) / (0.12 * s))
        sn = np.sin(k * q) * env * att * k
        hx -= sn * gx
        hz -= sn * gz
        var += 0.5 * (env * k) ** 2 * (1 - att * att) * (gx * gx + gz * gz)
        # transverse ripples inside the V
        kt = k * 0.8
        inside = mk_sstep(0.2 * s, -0.1 * s, q) * mk_sstep(0.0, 0.6 * s, u)
        envt = self.amp * 0.010 * (s / 12.0) * np.exp(-np.maximum(u, 0) / (3.0 * s)) * inside
        attt = np.exp(-0.6 * kt * kt * ((self.fx * fx) ** 2 + (self.fz * fz) ** 2))
        st = np.sin(kt * u) * envt * attt * kt
        hx -= st * (-self.fx)
        hz -= st * (-self.fz)
        var += 0.5 * (envt * kt) ** 2 * (1 - attt * attt)
        # rings round the hull from its bobbing (an ellipse stretched along the course)
        ex, ez = X - self.cx, Z - self.cz
        a_ = ex * self.fx + ez * self.fz
        b_ = ex * self.lx + ez * self.lz
        rho = np.sqrt((a_ / 1.0) ** 2 + (b_ / 0.42) ** 2) - 0.9 * s
        kr = k * 0.9
        envr = self.amp * 0.0045 * (s / 12.0) * np.exp(-np.maximum(rho, 0) / (0.6 * s)) * mk_sstep(-0.05 * s, 0.1 * s, rho)
        gax = (a_ * self.fx + b_ / 0.42 ** 2 * self.lx)
        gaz = (a_ * self.fz + b_ / 0.42 ** 2 * self.lz)
        gn = np.sqrt(gax ** 2 + gaz ** 2) + 1e-6
        gax, gaz = gax / gn, gaz / gn
        attr = np.exp(-0.6 * kr * kr * ((gax * fx) ** 2 + (gaz * fz) ** 2))
        sr = np.sin(kr * rho) * envr * attr * kr
        hx -= sr * gax
        hz -= sr * gaz
        var += 0.5 * (envr * kr) ** 2 * (1 - attr * attr)


# ------------------------------------------------------------------ the water
MK_BODY_FAR = mk_hex('78A2AC')     # the colour that comes up out of the water: pale far off
MK_BODY_NEAR = mk_hex('3B7889')    # a deeper teal close by


def mk_water(waves, mirror, ss, seed):
    """The sea below the horizon at ss times the card's size (rows from the horizon down), linear RGB.
    mirror = (y0, rgb premultiplied, alpha) of the boats seen in the mirror, at 2x the card's size."""
    my0, mrgb, ma = mirror
    rows = int(round((H - MK_HZ) * ss))
    cols = W * ss
    out = np.zeros((rows, cols, 3), F)
    xs = ((np.arange(cols, dtype=F) + 0.5) / ss)
    r_ = rng(seed)
    body_n = cv2.resize(fbm(max(8, rows // 6), cols // 6, 6, 4, seed + 3), (cols, rows), interpolation=cv2.INTER_CUBIC)
    step = 160
    for j0 in range(0, rows, step):
        j1 = min(rows, j0 + step)
        y = (MK_HZ + (np.arange(j0, j1, dtype=F) + 0.5) / ss)[:, None]
        x = xs[None, :]
        dyp = (y - MK_HZ) / MK_F                      # tangent of the angle below the horizon
        dxp = (x - MK_CX) / MK_F
        Z = MK_HC / dyp
        X = dxp * Z
        Zb = np.broadcast_to(Z, (j1 - j0, cols)).astype(F)
        Xb = X.astype(F)
        fx = (Zb / MK_F / ss).astype(F)
        fz = (Zb * Zb / (MK_F * MK_HC) / ss).astype(F)
        hx, hz, var = waves.field(Xb, Zb, fx, fz)
        nn = np.sqrt(hx * hx + hz * hz + 1)
        nx, ny, nz = -hx / nn, 1 / nn, -hz / nn
        dn = np.sqrt(dxp * dxp + dyp * dyp + 1)
        dx, dy, dz = dxp / dn, -dyp / dn, 1 / dn
        dx = np.broadcast_to(dx, nx.shape)
        dy = np.broadcast_to(dy, nx.shape)
        dz = np.broadcast_to(dz, nx.shape)
        dd = dx * nx + dy * ny + dz * nz
        rx, ry, rz = dx - 2 * dd * nx, dy - 2 * dd * ny, dz - 2 * dd * nz
        ry = np.maximum(ry, 2e-4)
        rn = np.sqrt(rx * rx + ry * ry + rz * rz)
        rx, ry, rz = rx / rn, ry / rn, rz / rn
        refl = mk_sky(rx, ry, rz)
        # the boats in the mirror, where the bent ray finds them
        mx = (MK_CX + MK_F * rx / rz) * 2 - 0.5
        myy = (MK_HZ + MK_F * ry / rz - my0) * 2 - 0.5
        brgb = cv2.remap(mrgb, mx.astype(F), myy.astype(F), cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
        ba = cv2.remap(ma, mx.astype(F), myy.astype(F), cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
        refl = brgb + refl * (1 - ba)[..., None]
        cosi = np.clip(-dd, 0, 1)
        th = np.arccos(cosi) - 1.3 * np.sqrt(var)
        fr = 0.02 + 0.98 * (1 - np.cos(th)) ** 5
        dist = np.clip(1 - (y - MK_HZ) / (H - MK_HZ), 0, 1) ** 2.5
        body = MK_BODY_NEAR * (1 - dist)[..., None] + MK_BODY_FAR * dist[..., None]
        body = body * (1 + 0.06 * (body_n[j0:j1] - 0.5))[..., None]
        # light from the sun scattered up out of the water along its path
        az = np.abs(x - MK_SUN_XY[0]) / (40 + 0.55 * (y - MK_HZ))
        body = body + (np.exp(-az ** 2) * 0.05)[..., None] * MK_GLOW
        col = refl * fr[..., None] + body * (1 - fr)[..., None]
        # the sun's glitter: where the surface leans just right to throw the sun back
        vx, vy, vz = -dx, -dy, -dz
        hxs, hys, hzs = MK_SUN[0] + vx, MK_SUN[1] + vy, MK_SUN[2] + vz
        hnorm = np.sqrt(hxs * hxs + hys * hys + hzs * hzs)
        hxs, hys, hzs = hxs / hnorm, hys / hnorm, hzs / hnorm
        sx_ = -hxs / hys
        sz_ = -hzs / hys
        ci = np.clip(vx * hxs + vy * hys + vz * hzs, 0, 1)
        frs = 0.02 + 0.98 * (1 - ci) ** 5
        geo = 1.0 / (4 * np.maximum(dyp / dn, 0.02))            # grazing views see the glitter brightest
        d2 = (hx - sx_) ** 2 + (hz - sz_) ** 2
        v1 = var + 0.00015                                       # ripples we resolve, a little micro-roughness
        v2 = var + 0.0024                                        # plus the capillary ripples finer than a pixel
        lam = np.clip(fx * fz / 0.22, 0.02, 80.0)                # glints expected in one sample
        S = r_.poisson(lam).astype(F) / lam
        S = cv2.GaussianBlur(S, (0, 0), sigmaX=1.1, sigmaY=0.55)
        pdf = 0.35 * np.exp(-d2 / (2 * v1)) / (6.283 * v1) + 0.65 * S * np.exp(-d2 / (2 * v2)) / (6.283 * v2)
        gl = 0.0042 * frs * geo * pdf
        gl = gl * (1 - ba)
        col = col + gl[..., None] * mk_hex('FFF1D6')
        out[j0:j1] = col
        del hx, hz, var, refl, brgb, ba, col
    return out


# ------------------------------------------------------------------ paper
class Paper:
    """Tileable paper textures, 64 px to the cm: the tooth seen on the surface, and the cloudy formation of the fibres
    that shows when the sheet is lit from behind."""
    PX = 64.0
    N = 512

    def __init__(self, seed):
        n = self.N
        tooth = tile_fbm(n, 96, 3, seed) - 0.5
        fib = np.zeros((n * 3, n * 3), F)
        r = rng(seed + 1)
        for _ in range(2600):
            x0, y0 = r.random() * n + n, r.random() * n + n
            a = r.random() * np.pi
            L = 18 + r.random() * 46
            bend = r.normal(0, 0.3)
            t = np.linspace(0, 1, 6)
            pts = np.stack([x0 + L * t * np.cos(a + bend * t), y0 + L * t * np.sin(a + bend * t)], 1)
            v = float(r.choice([-1.0, 1.0]) * (0.4 + 0.6 * r.random()))
            for ox in (-n, 0, n):
                for oy in (-n, 0, n):
                    cv2.polylines(fib, [np.round((pts + (ox, oy)) * 16).astype(np.int32)], False, v, 1, cv2.LINE_AA, 4)
        fib = fib[n:2 * n, n:2 * n]
        self.surf = (tooth * 0.05 + cv2.GaussianBlur(fib, (0, 0), 0.8) * 0.035).astype(F)
        form = tile_fbm(n, 14, 4, seed + 2) - 0.5
        self.form = (form * 0.42 + cv2.GaussianBlur(fib, (0, 0), 1.2) * 0.10).astype(F)

    def level(self, px_per_cm):
        """Copies blurred for a sheet seen at px_per_cm (so a far boat does not shimmer)."""
        s = max(0.0, 0.5 * (self.PX / max(px_per_cm, 1e-3) - 1.0))
        if s < 0.3:
            return self.surf, self.form
        k = lambda a: cv2.GaussianBlur(np.tile(a, (3, 3)), (0, 0), s)[self.N:2 * self.N, self.N:2 * self.N]
        return k(self.surf), k(self.form)

    def sample(self, tex, s, t, off):
        """Texture values at flat arrays of sheet points (cm)."""
        n = len(s)
        m = -(-n // 1024) * 1024
        u = np.zeros(m, F)
        v = np.zeros(m, F)
        u[:n] = (s * self.PX + off[0]) % self.N
        v[:n] = (t * self.PX + off[1]) % self.N
        out = cv2.remap(tex, u.reshape(-1, 1024), v.reshape(-1, 1024), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
        return out.reshape(-1)[:n]


# ------------------------------------------------------------------ the Sadu band printed on the big sail
MK_INK = {'r': (mk_hex('9A1E22'), np.array([0.92, 0.16, 0.10], F)),       # (reflectance, transmittance)
          'k': (mk_hex('1E1718'), np.array([0.035, 0.03, 0.03], F)),
          'w': (mk_hex('FAF6EE'), np.array([0.62, 0.62, 0.60], F))}


def mk_sadu_rows():
    """Rows of the band, top to bottom, each a 12-cell repeat: r red, k black, w white. Red borders, rows of
    sawtooth teeth on a black line, and the main row of «eye» diamonds (concentric black, red, white, black)."""
    rows = ['r' * 12, 'w' * 12]
    rows += [''.join('k' if (i % 4) <= j else 'w' for i in range(12)) for j in range(3)] + ['k' * 12]
    rows += ['w' * 12]
    for r in range(11):
        row = ''
        for i in range(12):
            d = abs(i - 5.5) + abs(r - 5)
            row += 'k' if d <= 1.0 else 'w' if d <= 2.5 else 'r' if d <= 4.5 else 'k' if d <= 5.5 else 'w'
        rows.append(row)
    rows += ['w' * 12]
    rows += ['k' * 12] + [''.join('k' if (i % 4) >= 1 + j else 'w' for i in range(12)) for j in range(3)]
    rows += ['w' * 12, 'r' * 12]
    return rows


MK_ROWS = mk_sadu_rows()
MK_ROWIDX = np.array([[' rkw'.index(c) for c in row] for row in MK_ROWS], np.int8)


class SaduBand:
    """The printed band in sheet coordinates (cm): parallel to the line a->b, from p0 cm under it, cells of c cm."""

    def __init__(self, a, b, p0, c):
        a, b = np.asarray(a, F), np.asarray(b, F)
        self.a = a
        self.u = (b - a) / np.linalg.norm(b - a)
        self.n = np.array([-self.u[1], self.u[0]], F)       # into the sail, which hangs below the yard a -> b
        self.p0, self.c = p0, c

    def inks(self, s, t):
        """Coverage of each ink (red, black, white) at sheet points."""
        ds, dt = s - self.a[0], t - self.a[1]
        al = ds * self.u[0] + dt * self.u[1]
        pe = ds * self.n[0] + dt * self.n[1]
        ri = np.floor((pe - self.p0) / self.c).astype(np.int32)
        ci = np.floor(al / self.c).astype(np.int32) % 12
        inside = (ri >= 0) & (ri < len(MK_ROWS))
        idx = np.where(inside, MK_ROWIDX[np.clip(ri, 0, len(MK_ROWS) - 1), ci], 0)
        return [(idx == 1).astype(F), (idx == 2).astype(F), (idx == 3).astype(F)]


# ------------------------------------------------------------------ boats: meshes of flat facets
def mk_rot(axis, ang):
    """Rotation matrix about a unit axis (Rodrigues)."""
    k = mk_unit(axis)
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + np.sin(ang) * K + (1 - np.cos(ang)) * K @ K


class Boat:
    """Facets in the boat's own units (half its length is 1; x to the bow, y up, z across), then placed on the bay."""

    def __init__(self):
        self.facets, self.edges = [], []

    def facet(self, pts, out=None, sheet=None, **kw):
        P = np.array(pts, np.float64)
        n = mk_unit(np.cross(P[1] - P[0], P[2] - P[0]))
        if out is not None and np.dot(n, out) < 0:
            n = -n
        if sheet is None:                       # a frame on the facet for its paper texture
            eu = mk_unit(P[1] - P[0])
            ev = np.cross(n, eu)
            A = np.stack([eu, ev])
            sheet = (A, -A @ P[0])
        self.facets.append(dict(P=P, n=n, sheet=sheet, **kw))
        return len(self.facets) - 1

    def edge(self, a, b, faces, kind):
        self.edges.append((np.array(a, np.float64), np.array(b, np.float64), faces, kind))

    def place(self, X, Z, heading, u, draft, heel=0.0, pitch=0.0):
        """Put the boat on the water: bow toward heading (radians from straight away, positive to the right), half its
        length u cm, keel draft (boat units) under the surface, heeled and pitched a little."""
        f = np.array([np.sin(heading), 0.0, np.cos(heading)])
        up = np.array([0.0, 1.0, 0.0])
        lat = np.array([-np.cos(heading), 0.0, np.sin(heading)])
        Rh = mk_rot(f, heel)
        up, lat = Rh @ up, Rh @ lat
        Rp = mk_rot(lat, pitch)
        f, up = Rp @ f, Rp @ up
        R = np.stack([f, up, lat], 1)               # local -> world (columns)
        T = np.array([X, -draft * u, Z])
        b = Boat()
        b.R, b.T, b.u, b.draft = R, T, u, draft
        for fc in self.facets:
            g = dict(fc)
            g['P'] = (R @ (fc['P'] * u).T).T + T
            g['n'] = R @ fc['n']
            A, bb = fc['sheet']
            Aw = A @ R.T
            g['sheet'] = (Aw, -Aw @ T + u * bb)
            g['bands'] = [((R @ (np.array(p0) * u)) + T, (R @ (np.array(p1) * u)) + T, wd * u) for p0, p1, wd in fc.get('bands', [])]
            if 'print_n' in fc:
                g['print_n'] = R @ np.asarray(fc['print_n'], np.float64)
            b.facets.append(g)
        for a, c, faces, kind in self.edges:
            b.edges.append(((R @ (a * u)) + T, (R @ (c * u)) + T, faces, kind))
        b.casters = [((R @ (np.asarray(a) * u)) + T, (R @ (np.asarray(c) * u)) + T, r * u) for a, c, r in getattr(self, 'casters', [])]
        return b


def mk_hull(bt, Tb, Ts, Kb, Ks, Gb, Gs, mat, cuff=0.12):
    """A folded paper hull: on each side a wall (keel to gunwale) and a triangular panel up to the raised bow and
    stern tips, a cuff of the brim folded up along the top. Tb, Ts, Kb, Ks: (x, y) on the centreline; Gb, Gs: the
    gunwale corners (x, y, half beam)."""
    tb, ts, kb, ks = (Tb[0], Tb[1], 0.0), (Ts[0], Ts[1], 0.0), (Kb[0], Kb[1], 0.0), (Ks[0], Ks[1], 0.0)
    ids = {}
    for sd in (1, -1):
        gb, gs = (Gb[0], Gb[1], sd * Gb[2]), (Gs[0], Gs[1], sd * Gs[2])
        fw = bt.facet([ks, kb, gb, gs], out=(0, -0.45, sd), hull=True, bands=[(gs, gb, cuff)], **mat)
        fb = bt.facet([kb, tb, gb], out=(1, -0.3, 0.9 * sd), hull=True, bands=[(gb, tb, cuff)], **mat)
        fs = bt.facet([ks, gs, ts], out=(-1, -0.3, 0.9 * sd), hull=True, bands=[(gs, ts, cuff)], **mat)
        ids[sd] = (fw, fb, fs)
        bt.edge(kb, gb, (fw, fb), 'fold')
        bt.edge(ks, gs, (fw, fs), 'fold')
        bt.edge(gs, gb, (fw, -1), 'rim')
        bt.edge(gb, tb, (fb, -1), 'rim')
        bt.edge(gs, ts, (fs, -1), 'rim')
    bt.edge(ks, kb, (ids[1][0], ids[-1][0]), 'fold')
    bt.edge(kb, tb, (ids[1][1], ids[-1][1]), 'stem')
    bt.edge(ks, ts, (ids[1][2], ids[-1][2]), 'stem')
    return ids


def mk_rod(bt, a, b, r, alb, seed, n=8):
    """A thin stick of tightly rolled paper: an n-sided prism from a to b."""
    a, b = np.asarray(a, np.float64), np.asarray(b, np.float64)
    ax = mk_unit(b - a)
    e1 = mk_unit(np.cross(ax, [0.3, 0.2, 1.0]))
    e2 = np.cross(ax, e1)
    for k in range(n):
        t0, t1 = 2 * np.pi * k / n, 2 * np.pi * (k + 1) / n
        c0 = r * (np.cos(t0) * e1 + np.sin(t0) * e2)
        c1 = r * (np.cos(t1) * e1 + np.sin(t1) * e2)
        mid = 0.5 * (c0 + c1)
        bt.facet([a + c0, b + c0, b + c1, a + c1], out=mid, rod=True, alb=alb, T1=0.3, layers=6, seed=seed + k)


def mk_classic(alb, seed):
    """The classic paper boat: a hull with pointed raised ends and a folded fin of two layers standing in the middle,
    the seam of its two folded-in corners down the centre."""
    bt = Boat()
    mat = dict(alb=alb, T1=0.42, layers=3, seed=seed)
    mk_hull(bt, (1.0, 0.60), (-1.0, 0.60), (0.44, 0.0), (-0.44, 0.0), (0.41, 0.46, 0.29), (-0.41, 0.46, 0.29), mat, cuff=0.13)
    apex = (0.0, 1.16, 0.0)
    for sd in (1, -1):
        a, b = (-0.43, 0.36, 0.035 * sd), (0.43, 0.36, 0.035 * sd)
        fi = bt.facet([a, b, apex], out=(0, 0, sd), fin=True, alb=alb, T1=0.42, layers=2, seed=seed + 5 + sd,
                      seam=((0.0, 0.36, 0.035 * sd), apex))
        bt.edge(a, apex, (fi, -1), 'rim')
        bt.edge(b, apex, (fi, -1), 'rim')
    return bt


def mk_dhow(alb, seed, band_cm):
    """The big boat: a longer hull with a raked bow and a high stern, and a tall lateen sail folded once from the peak
    to the foot, a hem folded over along the yard and the Sadu band printed across it."""
    bt = Boat()
    mat = dict(alb=alb, T1=0.42, layers=2, seed=seed)
    mk_hull(bt, (1.06, 0.62), (-0.97, 0.74), (0.47, 0.0), (-0.53, 0.0), (0.40, 0.45, 0.30), (-0.45, 0.45, 0.30), mat, cuff=0.12)
    tack, peak, clew = np.array([0.97, 0.57]), np.array([-1.00, 1.98]), np.array([-0.62, 0.30])
    fm = tack + 0.45 * (clew - tack)                  # the fold runs from the peak to here on the foot
    q0 = np.array([peak[0], peak[1], 0.0])
    q1 = np.array([fm[0], fm[1], 0.0])
    axis = q1 - q0
    out = []
    for pts2, ang, nm in (([tack, peak, fm], 0.0, 'fore'), ([fm, peak, clew], np.radians(-11), 'aft')):
        Rf = mk_rot(axis, ang)
        P3 = [(Rf @ (np.array([p[0], p[1], 0.0]) - q0)) + q0 for p in pts2]
        A = np.array([[1.0, 0, 0], [0, 1.0, 0]]) @ Rf.T            # world -> flat sheet (boat units)
        bsh = np.array([q0[0], q0[1]]) - A @ q0
        hem = [(P3[0], P3[1], 0.035)] if nm == 'fore' else []
        fi = bt.facet(P3, out=Rf @ np.array([0, 0, -1.0]), sheet=(A, bsh), sail=True, alb=alb, T1=0.45, layers=1,
                      seed=seed + (11 if nm == 'fore' else 12), bands=hem, hem=bool(hem),
                      print_n=Rf @ np.array([0, 0, -1.0]))
        out.append((fi, P3))
    (ff, Pf), (fa, Pa) = out
    bt.edge(Pf[1], Pf[2], (ff, fa), 'fold')               # the fold, peak to foot
    bt.edge(Pf[0], Pf[1], (ff, -1), 'rim')                # the yard: the hem's folded edge
    bt.edge(Pa[1], Pa[2], (fa, -1), 'raw')                # the leech
    # a yard of rolled paper along the head of the sail, longer than it at both ends, and a mast behind the sail
    # raked forward, its head just above the yard (the sun throws its shadow through the paper)
    yd = mk_unit(np.array([peak[0] - tack[0], peak[1] - tack[1], 0.0]))
    y0 = np.array([tack[0], tack[1], -0.016]) - 0.10 * yd
    y1 = np.array([peak[0], peak[1], -0.016]) + 0.15 * yd
    mk_rod(bt, y0, y1, 0.012, alb * np.array([0.93, 0.90, 0.84], F), seed + 30)
    yp = np.array([tack[0], tack[1], 0.0]) + 0.42 * np.array([peak[0] - tack[0], peak[1] - tack[1], 0.0])
    m0 = np.array([0.03, 0.06, 0.045])
    m1 = np.array([yp[0] + 0.02, yp[1] + 0.11, 0.045])
    mk_rod(bt, m0, m1, 0.011, alb * np.array([0.90, 0.86, 0.79], F), seed + 40)
    bt.casters = [(m0, m1, 0.011), (y0, y1, 0.012)]
    bt.ink = SaduBand(tack, peak, 0.0, 1.0)               # filled in once the scale is known
    bt.ink_geom = (tack, peak, band_cm)
    return bt


# ------------------------------------------------------------------ rendering the boats
MK_SUN_T = mk_hex('FFD7A3')            # sunlight coming through the paper (warmed by it)
MK_SUN_D = mk_hex('FFE6C4')            # sunlight falling on the paper
MK_AMB_UP = mk_hex('D6D3E4')           # the sky overhead
MK_AMB_W = mk_hex('C3BDD4')            # the sky behind us, away from the sun: cool lilac
MK_AMB_E = mk_hex('F8DCC0')            # the bright sky round the sun
MK_AMB_DN = mk_hex('A9BCBF')           # light off the water
MK_HAZE = mk_hex('FBE3CB')


def mk_proj(P, mirror=False):
    X, Y, Z = P[..., 0], P[..., 1], P[..., 2]
    if mirror:
        Y = -Y
    return MK_CX + MK_F * X / Z, MK_HZ - MK_F * (Y - MK_HC) / Z


def mk_ambient(n):
    """Light from the sky and the water reaching a surface facing n (a single unit vector)."""
    ny = n[1]
    h = np.array([n[0], 0.0, n[2]])
    hn = np.linalg.norm(h)
    sh = np.array([MK_LIGHT[0], 0.0, MK_LIGHT[2]])
    sh /= np.linalg.norm(sh)
    t = 0.5 + 0.5 * (np.dot(h, sh) / hn if hn > 1e-6 else 0.0)
    side = MK_AMB_W * (1 - t) + MK_AMB_E * t
    return (MK_AMB_UP * max(ny, 0) * 0.80 + MK_AMB_DN * max(-ny, 0) * 0.58 + side * (1 - abs(ny)) * 0.82).astype(F)


def mk_render(boat, paper, ss=3, out_ss=1, mirror=False, haze=0.0, light=1.0, wet=0.45, amb_k=1.0):
    """Draw a placed boat. Returns (x0, y0, premultiplied linear rgb, alpha) at out_ss times the card's size, the
    origin in card pixels. mirror: the boat as the still water would mirror it (seen from under the surface)."""
    fcs = boat.facets
    allp = np.concatenate([f['P'] for f in fcs])
    xs, ys = mk_proj(allp, mirror)
    x0, x1 = max(0, int(np.floor(xs.min())) - 2), min(W, int(np.ceil(xs.max())) + 3)
    y0, y1 = int(np.floor(ys.min())) - 2, int(np.ceil(ys.max())) + 3
    if mirror:
        y0, y1 = max(y0, int(MK_HZ)), min(y1, H + 240)
    else:
        y0, y1 = max(y0, 0), min(y1, H)
    if x1 <= x0 or y1 <= y0:
        return x0, y0, np.zeros((1, 1, 3), F), np.zeros((1, 1), F)
    bw, bh = (x1 - x0) * ss, (y1 - y0) * ss
    zb = np.full((bh, bw), np.inf, F)
    ib = np.full((bh, bw), -1, np.int16)
    rdx = ((x0 + (np.arange(bw, dtype=F) + 0.5) / ss) - MK_CX) / MK_F
    rdy = -((y0 + (np.arange(bh, dtype=F) + 0.5) / ss) - MK_HZ) / MK_F
    C = np.array([0.0, MK_HC, 0.0])
    msign = np.array([1.0, -1.0, 1.0]) if mirror else np.ones(3)
    for k, f in enumerate(fcs):
        P = f['P'] * msign
        n = f['n'] * msign
        fx, fy = mk_proj(f['P'], mirror)
        qx, qy = (fx - x0) * ss, (fy - y0) * ss
        i0, i1 = max(int(np.floor(qy.min())) - 1, 0), min(int(np.ceil(qy.max())) + 2, bh)
        j0, j1 = max(int(np.floor(qx.min())) - 1, 0), min(int(np.ceil(qx.max())) + 2, bw)
        if i1 <= i0 or j1 <= j0:
            continue
        m = np.zeros((i1 - i0, j1 - j0), np.uint8)
        pts = np.round(np.stack([qx - j0 - 0.5, qy - i0 - 0.5], 1) * 16).astype(np.int32)
        cv2.fillPoly(m, [pts], 1, cv2.LINE_8, 4)
        num = float(np.dot(n, P[0]) - np.dot(n, C))
        den = n[0] * rdx[None, j0:j1] + n[1] * rdy[i0:i1, None] + n[2]
        with np.errstate(divide='ignore', invalid='ignore'):
            t = (num / den).astype(F)
        Yw = MK_HC + t * rdy[i0:i1, None]
        ok = (m > 0) & (t > 0) & ((Yw <= 0) if mirror else (Yw >= 0))
        cur = zb[i0:i1, j0:j1]
        upd = ok & (t < cur)
        cur[upd] = t[upd]
        ib[i0:i1, j0:j1][upd] = k
    # ---- shade every covered pixel
    rgb = np.zeros((bh, bw, 3), F)
    zc = float(np.median(allp[:, 2]))
    pxcm = MK_F / zc * ss                                 # pixels (at ss) per cm on the boat
    lw = 0.55 * ss / pxcm                                 # half a card pixel, in cm
    surf, form = paper.level(pxcm)
    ink = getattr(boat, 'ink', None)
    for k, f in enumerate(fcs):
        sel = ib == k
        if not sel.any():
            continue
        ii, jj = np.nonzero(sel)
        t = zb[ii, jj]
        P = np.stack([t * rdx[jj], MK_HC + t * rdy[ii], t], -1)
        if mirror:
            P[:, 1] = -P[:, 1]                            # back to the real point
        n = f['n']
        Pm0 = f['P'][0] * msign
        facing = np.dot(n * msign, C - Pm0) > 0           # do we see the side n points to?
        nc = n if facing else -n                          # the normal on the side we see
        inside = f.get('hull', False) and not facing
        A, b0 = f['sheet']
        st = P @ A.T + b0
        off = (f['seed'] * 37.0 % 512, f['seed'] * 91.0 % 512)
        sv = paper.sample(surf, st[:, 0], st[:, 1], off).reshape(-1)
        fv = paper.sample(form, st[:, 0], st[:, 1], off).reshape(-1)
        lay = np.full(len(t), float(f['layers']), F)
        line_dk = np.zeros(len(t), F)
        line_hi = np.zeros(len(t), F)
        for a, c, wd in f.get('bands', []):
            e = (c - a) / np.linalg.norm(c - a)
            d = np.linalg.norm(np.cross(P - a, e), axis=1)
            lay += (d < wd).astype(F)
            line_dk += np.exp(-((d - wd - 0.6 * lw) / lw) ** 2)
            line_hi += np.exp(-((d - wd + 0.5 * lw) / (0.8 * lw)) ** 2)
        if 'seam' in f:
            a, c = (np.array(v) for v in f['seam'])
            a = boat.R @ (a * boat.u) + boat.T
            c = boat.R @ (c * boat.u) + boat.T
            e = (c - a) / np.linalg.norm(c - a)
            d = np.linalg.norm(np.cross(P - a, e), axis=1)
            line_dk += 0.8 * np.exp(-(d / (0.9 * lw)) ** 2)
        alb = np.broadcast_to(f['alb'], (len(t), 3)).astype(F)
        Tl = np.power(f['T1'], lay)[:, None] * np.ones(3, F)
        if ink is not None and 'print_n' in f and np.dot(nc, f['print_n']) > 0:
            covs = ink.inks(st[:, 0], st[:, 1])
            tot = covs[0] + covs[1] + covs[2]
            alb = alb * (1 - tot)[:, None]
            Tk = (1 - tot)[:, None] * np.ones(3, F)
            for cov, key in zip(covs, 'rkw'):
                R_, T_ = MK_INK[key]
                alb = alb + cov[:, None] * R_
                Tk = Tk + cov[:, None] * T_
            Tl = Tl * Tk
        # light on the side we see, and through the paper from the other side
        amb = mk_ambient(nc) * amb_k
        dirl = max(float(np.dot(nc, MK_LIGHT)), 0.0)
        back = max(float(-np.dot(nc, MK_LIGHT)), 0.0) ** 0.8
        hgt = (P[:, 1] + boat.draft * boat.u) / (0.46 * boat.u)          # 0 at the keel, 1 at the gunwale
        if f.get('hull'):
            if inside:
                ao = (0.42 + 0.58 * mk_sstep(-0.1, 1.05, hgt)).astype(F)
                vis = 1.0
            else:
                ao = np.ones(len(t), F)
                vis = (0.10 + 0.62 * mk_sstep(0.40, 1.02, hgt)).astype(F)
        else:
            ao = np.ones(len(t), F)
            vis = 1.0
        if f.get('sail') and boat.casters:
            shd = np.zeros(len(t), F)
            L = MK_LIGHT
            for ca, cb, cr in boat.casters:
                m_ = cb - ca
                w0 = P - ca
                bb_ = float(np.dot(L, m_))
                cc_ = float(np.dot(m_, m_))
                dd_ = w0 @ L
                ee_ = w0 @ m_
                den_ = max(cc_ - bb_ * bb_, 1e-9)
                sp = np.clip((ee_ - bb_ * dd_) / den_, 0, 1)
                tp = np.maximum(sp * bb_ - dd_, 0)
                q = w0 + tp[:, None] * L[None, :] - sp[:, None] * m_[None, :]
                dist = np.linalg.norm(q, axis=1)
                soft = cr * (1.0 + 0.05 * tp / max(cr, 1e-3))   # the paper spreads it, more the farther the stick
                shd = np.maximum(shd, mk_sstep(soft * 1.25, soft * 0.70, dist) * (tp > 0.05))
            vis = (1 - 0.78 * shd).astype(F) * vis
        tint = np.power(np.asarray(f['alb'], F), 0.6)
        tint = tint / max(float(tint.max()), 1e-3)
        E = (amb[None, :] + MK_SUN_D[None, :] * dirl * 1.35) * ao[:, None]
        refl = alb * (1 + sv)[:, None] * E
        trans = Tl * tint[None, :] * MK_SUN_T[None, :] * (back * 2.9 * light) * (np.asarray(vis) * ao)[..., None] * (1 + 1.4 * fv)[:, None]
        col = refl + trans
        # the cuff's edge: a hair of shadow under it and a glint on it
        col = col * (1 - 0.38 * np.clip(line_dk, 0, 1))[:, None] + (0.16 * np.clip(line_hi, 0, 1))[:, None] * MK_SUN_T
        # wet paper just above the water: darker and more see-through
        wv = mk_sstep(wet * 1.0, 0.0, P[:, 1]) * (0 if f.get('sail') else 1)
        col = col * (1 - 0.30 * wv)[:, None] * np.array([1.0, 0.97, 0.93], F)
        cl = mk_sstep(2.2 * ss / pxcm, 0.0, P[:, 1]) * (0 if f.get('sail') else 1)
        col = col * (1 - 0.40 * cl)[:, None]
        rgb[ii, jj] = col
    # ---- creases and edges where they show
    cov = (ib >= 0).astype(F)
    th = max(1, int(round(0.62 * ss)))
    for a, c, faces, kind in boat.edges:
        pa = np.array(mk_proj(a, mirror)) - (x0, y0)
        pc = np.array(mk_proj(c, mirror)) - (x0, y0)
        L = np.zeros((bh, bw), F)
        p1 = tuple(np.round((pa * ss - 0.5) * 16).astype(int))
        p2 = tuple(np.round((pc * ss - 0.5) * 16).astype(int))
        cv2.line(L, p1, p2, 1.0, th, cv2.LINE_AA, 4)
        vis = (ib == faces[0]) | (ib == faces[1]) if faces[1] >= 0 else (ib == faces[0])
        L = L * vis
        if kind == 'fold':
            rgb *= (1 - 0.22 * L)[..., None]
        elif kind == 'stem':
            rgb = rgb * (1 - 0.10 * L)[..., None] + (0.16 * L)[..., None] * MK_SUN_T
        elif kind == 'rim':
            rgb = rgb + (0.55 * L)[..., None] * MK_SUN_T
        else:
            rgb = rgb + (0.42 * L)[..., None] * MK_SUN_T
    if haze > 0:
        rgb = rgb * (1 - haze) + MK_HAZE * haze
    rgb = rgb * cov[..., None]
    if ss != out_ss:
        size = ((x1 - x0) * out_ss, (y1 - y0) * out_ss)
        rgb = cv2.resize(rgb, size, interpolation=cv2.INTER_AREA)
        cov = cv2.resize(cov, size, interpolation=cv2.INTER_AREA)
    return x0, y0, rgb, cov


# ------------------------------------------------------------------ the picture
MK_PAPER = {'cream': 'F2E8D4', 'white': 'F5F2ED', 'coral': 'EEA893', 'sand': 'E5D1AE'}


def mk_target(x, y):
    """World X, Z (cm) of the water point seen at card pixel (x, y)."""
    Z = MK_F * MK_HC / (y - MK_HZ)
    return (x - MK_CX) * Z / MK_F, Z


def mk_tone(x, k=0.80):
    return np.where(x < k, x, k + (1 - k) * (1 - np.exp(-(x - k) / (1 - k)))).astype(F)


def mk_over(dst_rgb, dst_a, x0, y0, rgb, a):
    """Premultiplied 'over' of a patch into a canvas (with alpha), clipped to the canvas."""
    h, w = a.shape
    ys, xs = max(0, y0), max(0, x0)
    ye, xe = min(dst_a.shape[0], y0 + h), min(dst_a.shape[1], x0 + w)
    if ye <= ys or xe <= xs:
        return
    pa = a[ys - y0:ye - y0, xs - x0:xe - x0]
    pr = rgb[ys - y0:ye - y0, xs - x0:xe - x0]
    dst_rgb[ys:ye, xs:xe] = pr + dst_rgb[ys:ye, xs:xe] * (1 - pa)[..., None]
    dst_a[ys:ye, xs:xe] = pa + dst_a[ys:ye, xs:xe] * (1 - pa)


# (kind, paper, centre x, waterline y in the card, half length cm, heading deg, heel deg, haze)
MK_FLEET = [('classic', 'sand', 642, 1036, 8.0, 74, 0.0, 0.10),
            ('classic', 'white', 148, 1068, 9.0, 47, 1.0, 0.17),
            ('classic', 'coral', 742, 1140, 8.6, -27, -1.5, 0.08),
            ('dhow', 'cream', 422, 1332, 12.3, 62, 2.0, 0.0)]


def mk_fleet(seed):
    boats = []
    for i, (kind, pap, x, y, u, hd, hl, hz) in enumerate(MK_FLEET):
        X, Z = mk_target(x, y)
        alb = mk_hex(MK_PAPER[pap])
        draft = 0.15
        if kind == 'dhow':
            m = mk_dhow(alb, seed + 10 * i, 4.4)
        else:
            m = mk_classic(alb, seed + 10 * i)
        # the hull's centre (keel middle) goes to the target; the boat stands draft under the surface
        b = m.place(X, Z, np.radians(hd), u, draft, heel=np.radians(hl))
        if kind == 'dhow':
            tack, peak, bcm = m.ink_geom
            n_rows = len(MK_ROWS)
            cell = bcm / n_rows
            b.ink = SaduBand(tack * u, peak * u, 2.6, cell)
        b.heading, b.kind, b.haze = np.radians(hd), kind, hz
        b.amb_k = 0.5 if i == 0 else 1.0           # the farthest one, in the glare
        boats.append(b)
    return boats


def mk_gulls(img, gulls, ss=4):
    """Small gliding gulls, dark against the bright sky and softened by the haze: (x, y, span, tilt, haze)."""
    for cx, cy, sp, tilt, hz in gulls:
        x0, y0 = int(cx - sp), int(cy - sp)
        n = int(2 * sp)
        im = Image.new('L', (n * ss, n * ss), 0)
        d = ImageDraw.Draw(im)
        # an M of two wings, raised at the wrist, tips swept a little down, the body a fleck in the middle
        pts = [(-0.50, 0.02), (-0.36, -0.10), (-0.20, -0.17), (-0.08, -0.06), (0.0, 0.02),
               (0.08, -0.06), (0.20, -0.17), (0.36, -0.11), (0.50, 0.0)]
        ca, sa = np.cos(tilt), np.sin(tilt)
        P = [((x * ca - y * sa) * sp + sp) * ss for x, y in pts], [((x * sa + y * ca) * sp + sp) * ss for x, y in pts]
        for i in range(len(pts) - 1):
            w = 0.085 - 0.06 * abs((i + 0.5) / (len(pts) - 1) - 0.5) * 2
            d.line([(P[0][i], P[1][i]), (P[0][i + 1], P[1][i + 1])], fill=255, width=max(1, int(w * sp * ss)), joint='curve')
        d.ellipse([(sp - 0.05 * sp) * ss, (sp - 0.02 * sp) * ss, (sp + 0.05 * sp) * ss, (sp + 0.07 * sp) * ss], fill=255)
        a = np.asarray(im.resize((n, n), Image.LANCZOS)).astype(F) / 255.0
        patch = img[y0:y0 + n, x0:x0 + n]
        col = mk_hex('5E5357') * (1 - hz) + patch * hz
        img[y0:y0 + n, x0:x0 + n] = patch * (1 - a)[..., None] + col * a[..., None]
    return img


def d_marakeb(seed=251, q=1):
    ssb, ssw = (3, 2) if q else (1, 1)
    paper = Paper(seed)
    boats = mk_fleet(seed + 1)
    waves = Waves(seed + 2)
    for b in boats:
        bow = b.R @ (np.array([1.0, 0.0, 0.0]) * b.u) + b.T
        amp = 1.0 if b.kind == 'dhow' else 0.8
        waves.wakes.append(Wake((bow[0], bow[2]), (b.T[0], b.T[2]), b.heading, b.u, amp))
    # ---- the boats as the water mirrors them
    my0 = int(MK_HZ)
    mrgb = np.zeros(((H + 240 - my0) * 2, W * 2, 3), F)
    ma = np.zeros(((H + 240 - my0) * 2, W * 2), F)
    for b in boats:
        x0, y0, rgb, a = mk_render(b, paper, ss=2, out_ss=2, mirror=True, haze=b.haze, amb_k=b.amb_k)
        mk_over(mrgb, ma, x0 * 2, (y0 - my0) * 2, rgb, a)
    mrgb = cv2.GaussianBlur(mrgb, (0, 0), sigmaX=0.8, sigmaY=1.8)
    ma = cv2.GaussianBlur(ma, (0, 0), sigmaX=0.8, sigmaY=1.8)
    # ---- sky and sea
    img = mk_sky_image(seed + 3)
    wat = mk_water(waves, (my0, mrgb, ma), ssw, seed + 4)
    if ssw != 1:
        wat = cv2.resize(wat, (W, H - my0), interpolation=cv2.INTER_AREA)
    img[my0:] = wat
    del wat, mrgb, ma
    # ---- the boats, far to near
    alpha = np.zeros((H, W), F)
    for b in boats:
        x0, y0, rgb, a = mk_render(b, paper, ss=ssb, out_ss=1, haze=b.haze, amb_k=b.amb_k)
        mk_over(img, alpha, x0, y0, rgb, a)
    # ---- two gulls far off over the water, and a third farther still
    img = mk_gulls(img, [(552, 902, 15, 0.1, 0.55), (589, 887, 12, -0.15, 0.6), (712, 914, 8, 0.2, 0.7)])
    # ---- a soft bloom round the brightest light, then the film's shoulder
    lum = img.mean(2)
    ex = np.clip(lum - 0.95, 0, None)
    bl = 0.30 * blur(ex, 2.5) + 0.22 * blur(ex, 9) + 0.12 * blur(ex, 30)
    img = img + bl[..., None] * mk_hex('FFE9CC')
    out = mk_disp(mk_tone(img))
    return finish(out, 0.08, 0.010, seed + 9)
