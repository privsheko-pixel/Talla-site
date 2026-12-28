"""Invitation background, part AJ: «ديسكو الطعوس», mirror balls on Liwa's dunes at sunset (Emirati; birthday,
gathering).

An editorial, fashion-photo take on a desert party. Liwa's crescent dunes just as the sun touches the horizon: the sun
sits low on the left, half behind the shoulder of a far dune, and the dunes sweep away in smooth ridges with knife-edge
crests, their sunlit faces warm apricot-orange and their shaded faces dusky rose-violet, the great dunes on the skyline
paled by the glowing haze. We stand on the windward slope of a near dune, combed into fine wind ripples that meander
and fork, a faint sparkle of grains in the low sun. Half sunk in the sand on that slope, just below its brink and a
little right of centre, rests a big mirror ball; a smaller one lies lower and to the left down the slope, and a tiny
third sits far off on another crest. The balls are covered in small square mirror tiles on a latitude/longitude grid
(fewer, staggered tiles per row toward the poles) with dark grout between, each tile a flat mirror tilted a touch
differently, so each ball shows a broken-up reflection of the world: the lilac-to-apricot sky and a few sunlit clouds
behind us above its equator, the orange and violet dunes below, all darker and more foreshortened toward the rim; a
few tiles flash the sun as four-point starbursts. Each ball throws a long soft shadow to the right across the sand and
sprays the sun back onto it as small warm oval spots, dense round the ball and thinning out. The sky above is a clean
gradient from pale lilac to peach for the text.

How it is drawn. A level camera a person's height above the slope, so every column of the card is a vertical plane
through it. The sand is one height field in metres: the near dune is a windward plane bending over to a brink, a slip
face beyond and horns that sink away; behind it three families of crescent dunes (tens of metres apart, a few hundred,
and the great dunes near a kilometre), each a sawtooth across the wind (a gentle windward rise, a sharp brink, a slip
face at the angle of repose) bowed into crescents and warped by smooth noise made of plane waves, so the slopes that
light them have no creases. The sand is ray-cast column by column at three times the card's size: march out in depth,
keep the highest row reached so far, and give each sub-pixel row the depth where the sand first rises to it. Each
sub-pixel then gets the dune's normal plus the wind ripples (a meandering phase with pairs of dislocations where a
ripple forks, faded wherever they get finer than the sub-pixel's footprint on the dune), the sun with the soft shadows
of the crests toward it (marched over the height field resampled on a polar grid round the camera, whose cells grow
with the distance as the pixels do) and of the balls, the sky's light (lilac overhead, warm on the sun's side, pink
away from it), light off the sunlit sand, the sand's tone (broad patches, avalanche streaks down the slip faces) and
the haze. The balls are ray-traced per sub-pixel: the hit on the sphere finds its tile (the row from the latitude, the
column from the longitude in that row's staggered count), the tile's flat normal with its own small tilt reflects the
view ray into a model of the world round the ball (the sky with the sun's disc and glow, warm-lit clouds behind the
camera, the dunes banded light and shade by bearing), and the grout comes from the distance to the tile's edges; a few
tiles are turned to throw the sun straight at the camera. So low in so wide a frame a sphere would draw as an egg, so
each ball is squeezed a little along the lens's axis to show round, as a photographer would frame it. Every tile the
sun reaches sends a small square beam of sunlight; each is followed to the sand and drawn there as a soft rounded spot,
stretched where it strikes at a slant, as bright as the sun at that angle and spreading and fading with its length.
Then the starbursts, a bloom round the brightest light, a film's shoulder that runs the highlights to a warm white with
violet-leaning shadows, and grain."""
import numpy as np
import cv2
from PIL import Image, ImageDraw
from kit import *  # noqa: F401,F403
from kit import H, W, F, fbm, blur, grid, rng, hexc, finish
from lib import tile_fbm

# ------------------------------------------------------------------ the camera and the sun
DS_F = 1000.0                  # focal length in card pixels
DS_HZ = 868.0                  # the horizon row (the camera is level)
DS_CX = 450.0
DS_HC = 1.5                    # the camera's height above the sand at its feet, in metres
DS_SUN_XY = (170.0, 842.0)     # where the sun's disc sits in the card
DS_SUN_R = 20.0


def ds_unit(v):
    v = np.asarray(v, np.float64)
    return v / np.linalg.norm(v)


def ds_lin(c):
    return np.power(np.clip(np.asarray(c, F), 0, None), 2.2).astype(F)


def ds_hex(h):
    return ds_lin(np.array(hexc(h), F) / 255.0)


def ds_disp(x):
    return np.power(np.clip(x, 0, None), 1 / 2.2).astype(F)


def ds_sstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# the sun as the sand and the mirrors feel it: lower in the frame's left than drawn, and more from the side, so the
# long shadows run to the right across the slope (the drawn disc only marks where it sets)
DS_SUN = ds_unit((-np.sin(np.radians(70)) * np.cos(np.radians(5.5)), np.sin(np.radians(5.5)),
                  np.cos(np.radians(70)) * np.cos(np.radians(5.5))))
DS_SUNV = ds_unit(((DS_SUN_XY[0] - DS_CX) / DS_F, (DS_HZ - DS_SUN_XY[1]) / DS_F, 1.0))


def ds_dirs(x, y):
    """Unit view directions for card pixel coordinates."""
    dx = (x - DS_CX) / DS_F
    dy = (DS_HZ - y) / DS_F
    n = np.sqrt(dx * dx + dy * dy + 1)
    return (dx / n).astype(F), (dy / n).astype(F), (1 / n).astype(F)


# ------------------------------------------------------------------ the sky
# elevation (degrees) -> colour, on the side away from the sun; the sun's side is warmed by its glow
DS_SKY = [(0.0, 'F4B487'), (1.2, 'F6BE93'), (3.0, 'F7C8A2'), (6.0, 'F5CFB0'), (10.0, 'F0D0BC'), (15.0, 'E9CDC6'),
          (21.0, 'E0C9D0'), (28.0, 'D9C8DD'), (36.0, 'D2C5E3'), (46.0, 'CBC1E4'), (90.0, 'B9B3DF')]
DS_SKY_E = np.array([e for e, _ in DS_SKY], F)
DS_SKY_C = np.array([ds_hex(h) for _, h in DS_SKY], F)
DS_GLOW = ds_hex('FFD9A4')
DS_GLOW2 = ds_hex('FFC27E')


def ds_sky(dx, dy, dz, sun=DS_SUNV):
    """Linear radiance of the sky in a direction: lilac overhead, peach low down, apricot along the horizon and a
    warm glow round the sun that spreads along the horizon."""
    e = np.degrees(np.arcsin(np.clip(dy, 0, 1))).astype(F)
    col = np.stack([np.interp(e, DS_SKY_E, DS_SKY_C[:, c]) for c in range(3)], -1).astype(F)
    cosg = dx * sun[0] + dy * sun[1] + dz * sun[2]
    g = np.arccos(np.clip(cosg, -1, 1)).astype(F)
    az = np.arctan2(dx, dz) - np.arctan2(sun[0], sun[2])
    az = (az + np.pi) % (2 * np.pi) - np.pi
    flat = np.sqrt((az * 0.55) ** 2 + (np.radians(e) - np.arcsin(sun[1])) ** 2)
    glow = 1.1 * np.exp(-g / 0.016) + 0.40 * np.exp(-g / 0.06) + 0.30 * np.exp(-flat / 0.17) + 0.16 * np.exp(-flat / 0.55)
    low = np.exp(-e / 8.0)
    col = col + (glow * (0.4 + 0.6 * low))[..., None] * DS_GLOW * 0.55
    col = col + (np.exp(-flat / 0.35) * low * 0.14)[..., None] * DS_GLOW2
    return col.astype(F)


def ds_sky_image(y0, y1, seed):
    """The sky over card rows y0..y1, the sun drawn in."""
    x, y = np.meshgrid(np.arange(W, dtype=F), np.arange(y0, y1, dtype=F))
    dx, dy, dz = ds_dirs(x, y)
    sky = ds_sky(dx, np.maximum(dy, 0), dz)
    drift = cv2.resize(fbm(max(8, (y1 - y0) // 10), W // 2, 5, 4, seed), (W, y1 - y0), interpolation=cv2.INTER_CUBIC) - 0.5
    sky = sky * (1 + 0.012 * drift)[..., None]
    sx, sy = DS_SUN_XY
    r = np.hypot(x - sx, y - sy)
    disc = np.clip(DS_SUN_R - r + 0.5, 0, 1)
    limb = 1 - 0.25 * np.clip(r / DS_SUN_R, 0, 1) ** 2
    sun = ds_hex('FFF1D2')[None, None, :] * (6.0 * limb)[..., None]
    sky = sky * (1 - disc)[..., None] + sun * disc[..., None]
    return sky.astype(F)


def ds_smooth_tex(n, cells, octaves, seed, sig):
    """A tiling noise texture blurred well below its finest octave, so a bicubic look-up of it has no creases
    even in its slopes (the dunes' normals come from its derivatives)."""
    t = tile_fbm(n, cells, octaves, seed).astype(F)
    sd = float(t.std())
    b = cv2.GaussianBlur(np.tile(t, (3, 3)), (0, 0), sig)[n:2 * n, n:2 * n]
    return (0.5 + (b - b.mean()) * (sd / max(float(b.std()), 1e-6))).astype(F)


def ds_remap(t, u, v):
    """Bicubic look-up of a wrapping texture at arrays of (fractional) texel coordinates of any shape."""
    sh = u.shape
    if u.ndim == 2 and max(sh) < 32000:
        return cv2.remap(t, u.astype(F), v.astype(F), cv2.INTER_CUBIC, borderMode=cv2.BORDER_WRAP)
    n = u.size
    m = -(-n // 1024) * 1024
    uu = np.zeros(m, F)
    vv = np.zeros(m, F)
    uu[:n] = u.ravel()
    vv[:n] = v.ravel()
    out = cv2.remap(t, uu.reshape(-1, 1024), vv.reshape(-1, 1024), cv2.INTER_CUBIC, borderMode=cv2.BORDER_WRAP)
    return out.reshape(-1)[:n].reshape(sh)


class Wavy:
    """Smooth noise as a sum of plane waves of random bearing and wavelength (lo..hi m): exact, crease-free
    slopes, which the dunes' normals need. Values about 0.5 +- 0.12."""

    def __init__(self, seed, n, lo, hi):
        r = rng(seed)
        lam = np.exp(r.uniform(np.log(lo), np.log(hi), n))
        ang = r.uniform(0, np.pi, n)
        self.kx = (2 * np.pi / lam * np.cos(ang)).astype(F)
        self.kz = (2 * np.pi / lam * np.sin(ang)).astype(F)
        self.ph = r.uniform(0, 2 * np.pi, n).astype(F)
        a = (lam / hi) ** 0.8
        self.a = (a * 0.12 / np.sqrt(0.5 * np.sum(a * a))).astype(F)

    def __call__(self, X, Z):
        out = np.full(np.shape(X), 0.5, F)
        for kx, kz, ph, a in zip(self.kx, self.kz, self.ph, self.a):
            out += a * np.sin(kx * X + kz * Z + ph)
        return out


# ------------------------------------------------------------------ the sand: a height field in metres
DS_WIND = ds_unit((0.832, 0.0, 0.555))[[0, 2]]          # up the near windward slope (to the right and away)
DS_ALONG = np.array([-DS_WIND[1], DS_WIND[0]])
DS_RIP = 0.092                                           # wind ripples' wavelength (m)


class Sands:
    """The dunes as a height field Y(X, Z): the near dune we stand on (a windward slope rising to the right to a
    knife-edge brink, its slip face beyond), a field of crescent dunes behind it, and Liwa's great dunes far off."""

    def __init__(self, seed):
        self.t1 = tile_fbm(256, 4, 4, seed).astype(F)
        self.t2 = tile_fbm(256, 6, 4, seed + 1).astype(F)
        self.t3 = tile_fbm(256, 3, 5, seed + 2).astype(F)
        self.s1 = ds_smooth_tex(512, 3, 3, seed + 3, 7.0)
        self.s2 = ds_smooth_tex(512, 4, 3, seed + 4, 6.0)
        self.nb = Wavy(seed + 6, 4, 7.0, 40.0)
        self.beds = []
        r = rng(seed + 5)
        self.forks = [(float(r.uniform(-3.5, 3.5)), float(r.uniform(1.2, 9.0)), float(r.uniform(0.25, 0.8)),
                       float(r.choice([-1.0, 1.0]))) for _ in range(26)]
        # (wavelength m, height m, wind bearing, crest at, crescent bow, its period across, warp, noise scale, offset)
        self.lay = {'mid': (36.0, 3.6, np.radians(118), 0.80, 0.40, 95.0, 0.7, 300.0, 0.0),
                    'big': (170.0, 11.0, np.radians(112), 0.80, 0.35, 420.0, 0.55, 1400.0, 71.0),
                    'mega': (900.0, 56.0, np.radians(105), 0.80, 0.30, 2300.0, 0.45, 7000.0, 333.0)}
        self.nz = {}
        for k, (lam, Hd, ang, fc, curv, lamb, warp, L, ox) in self.lay.items():
            sd = seed + 50 + int(ox)
            self.nz[k] = (Wavy(sd, 7, L / 14.0, L / 1.6), Wavy(sd + 1, 7, L / 10.0, L / 1.4))

    def tex(self, t, X, Z, L, ox=0.0, oz=0.0):
        n = float(t.shape[0])
        u = ((X + ox) * (n / L)) % n
        v = ((Z + oz) * (n / L)) % n
        return ds_remap(t, u, v)

    # -- the near dune
    def near(self, X, Z):
        """The dune we stand on: s runs up its windward slope (to the right and away), c along its brink."""
        s = X * DS_WIND[0] + Z * DS_WIND[1]
        c = X * DS_ALONG[0] + Z * DS_ALONG[1]
        st = -5.0                                                   # its trough, behind us
        sb = 3.75 + 0.010 * (c - 7.0) ** 2 + 0.35 * (self.nb(c, 0 * c) - 0.5) * 2.0
        sb = np.minimum(sb, 6.5)
        g = 0.216
        env = 0.30 + 0.70 * ds_sstep(17.0, 9.0, c) * ds_sstep(-9.0, -4.0, c)    # the horns sink away
        amp = g * (sb - st) * env
        d = 1.6 * env + 0.2
        t = np.clip(s - st, 0, None)
        k = amp / (sb - st)                                          # the slope of the windward face
        hw = g * st + k * t - k * np.maximum(s - sb + d, 0) ** 2 / (4 * d)
        hb = g * st + amp - k * d / 4
        return np.where(s < sb, hw, hb - 0.66 * (s - sb))

    # -- one family of crescent dunes
    def crescents(self, X, Z, lam, Hd, ang, fc, curv, lamb, warp, L, ox, key):
        """A field of crescent dunes lam metres apart and up to Hd high, the wind blowing along bearing ang: a sawtooth
        across the wind (windward rise up to the brink at fc of the period, then the slip face), bowed into crescents
        across it and warped by smooth noise of scale L; the dunes' heights vary with another noise."""
        ca, sa = np.cos(ang), np.sin(ang)
        a = X * sa + Z * ca
        b = X * ca - Z * sa
        nw = self.nz[key][0](X, Z) - 0.5
        a2 = a + warp * lam * nw - curv * lam * (0.5 - 0.5 * np.cos(2 * np.pi * b / lamb + 3 * nw))
        u = a2 / lam
        f = u - np.floor(u)
        amp = Hd * np.clip(0.25 + 1.6 * (self.nz[key][1](X, Z) - 0.5) + 0.5, 0.0, 1.25)
        t = np.clip(f / fc, 0, 1)
        hw = amp * (0.22 * t + 0.78 * t * t * (3 - 2 * t))
        hs = amp - 0.64 * (f - fc) * lam
        return np.where(f < fc, hw, np.maximum(hs, 0))

    def field(self, X, Z):
        """The dunes beyond the near one: the small ones fade in past it and out far away, the great ones far off."""
        dist = np.sqrt(X * X + Z * Z)
        h = -2.3 + 0.0 * X
        a = self.lay
        mid = self.crescents(X, Z, *a['mid'], 'mid')
        h = h + mid * (ds_sstep(9.0, 22.0, dist) * ds_sstep(700.0, 300.0, dist))
        big = self.crescents(X, Z, *a['big'], 'big')
        h = h + big * (ds_sstep(60.0, 160.0, dist) * ds_sstep(4000.0, 1800.0, dist))
        mega = self.crescents(X, Z, *a['mega'], 'mega')
        h = h + mega * ds_sstep(300.0, 1100.0, dist)
        return h

    def ripple_phase(self, X, Z):
        """Phase (in ripple wavelengths) of the wind ripples: crests across the wind, meandering, with pairs of
        dislocations where a ripple forks in two (each pair cancels away from itself, so it stays local)."""
        s = X * DS_WIND[0] + Z * DS_WIND[1]
        ph = s / DS_RIP + 1.5 * (self.tex(self.s1, X, Z, 3.4, 5.0, 3.0) - 0.5) + 0.45 * (self.tex(self.s2, X, Z, 0.9, 2.0, 9.0) - 0.5)
        for (px, pz, L, sg) in self.forks:
            ax, az = X - px, Z - pz
            r2 = ax * ax + az * az
            if np.all(r2 > 9.0):
                continue
            cu = ax * DS_ALONG[0] + az * DS_ALONG[1]
            cw = ax * DS_WIND[0] + az * DS_WIND[1]
            w = ds_sstep(2.4, 1.1, np.sqrt(r2))
            ph = ph + sg * w * (np.arctan2(cw, cu + 0.5 * L) - np.arctan2(cw, cu - 0.5 * L)) / (2 * np.pi)
        return ph

    def ripples(self, X, Z):
        """The ripples' height gradient (hx, hz), the phase's gradient (wavelengths per metre) and amplitude."""
        e = 0.0012
        p0 = self.ripple_phase(X, Z)
        px = self.ripple_phase(X + e, Z) - p0
        pz = self.ripple_phase(X, Z + e) - p0
        px = (px - np.round(px)) / e
        pz = (pz - np.round(pz)) / e
        f = p0 - np.floor(p0)
        k = 0.68
        g = np.where(f < k, f / k, 1 + (f - k) / (1 - k))
        dg = np.where(f < k, 1 / k, 1 / (1 - k))
        dp = 0.5 * np.pi * np.sin(np.pi * g) * dg
        amp = 0.0043 * (0.45 + 1.1 * self.tex(self.t3, X, Z, 3.3, 1.0, 2.0))
        return amp * dp * px, amp * dp * pz, px, pz, f

    def height(self, X, Z):
        h = np.maximum(self.near(X, Z), self.field(X, Z))
        for bx, bz, r, dh, ring in self.beds:
            q = ((X - bx) ** 2 + (Z - bz) ** 2) / (r * r)
            near = q < 9.0
            if np.any(near):
                h = h + dh * np.exp(-q) + ring[0] * np.exp(-((np.sqrt(q) * r - ring[1]) / ring[2]) ** 2)
        return h


# ------------------------------------------------------------------ the sand as the camera sees it
def ds_columns(sands, ssx, ssy, y0, zs, chunk=48):
    """Ray-cast the height field column by column (the camera is level, so each column of the card is a vertical
    plane through it): march out in depth, keep the highest row reached so far, and give every sub-pixel row the
    depth where the sand first rises to it. Returns Z of the hit (inf where the sky shows) for rows y0..H at ssx by
    ssy sub-pixels, and the top row of the sand in each sub-column."""
    ncol = W * ssx
    nrow = int((H - y0) * ssy)
    rows = (y0 + (np.arange(nrow) + 0.5) / ssy).astype(np.float64)
    zh = np.full((nrow, ncol), np.inf, F)
    top = np.zeros(ncol, F)
    us = ((np.arange(ncol) + 0.5) / ssx - DS_CX) / DS_F
    nz = len(zs)
    for c0 in range(0, ncol, chunk):
        c1 = min(ncol, c0 + chunk)
        u = us[c0:c1, None].astype(np.float64)
        X = (u * zs[None, :]).astype(F)
        Zb = np.broadcast_to(zs[None, :], X.shape).astype(F)
        hgt = sands.height(X, Zb).astype(np.float64)
        y = DS_HZ - DS_F * (hgt - DS_HC) / zs[None, :]
        m = np.minimum.accumulate(y, axis=1)
        top[c0:c1] = m[:, -1]
        for i in range(c1 - c0):
            k = np.searchsorted(-m[i], -rows, side='left')
            ok = k < nz
            k1 = np.clip(k, 1, nz - 1)
            ya, yb = y[i, k1 - 1], y[i, k1]
            t = np.clip((ya - rows) / np.maximum(ya - yb, 1e-9), 0, 1)
            zz = zs[k1 - 1] + t * (zs[k1] - zs[k1 - 1])
            col = zh[:, c0 + i]
            col[ok] = zz[ok]
    return zh, top


def ds_depths(z0=0.8, z1=14000.0, r=1.0012):
    """The depths the columns are marched through: each a fixed ratio past the last."""
    n = int(np.ceil(np.log(z1 / z0) / np.log(r)))
    return z0 * r ** np.arange(n, dtype=np.float64)


# ------------------------------------------------------------------ sun shadows over the sand
class Horizon:
    """The height field resampled on a polar grid round the camera (bearing, log of the distance), so cells grow
    with the distance as the card's pixels do; shadow rays toward the sun are marched over it."""

    def __init__(self, sands, q=1, th0=-1.95, th1=0.75, r0=0.4, r1=16000.0):
        self.dth, self.drho = (0.0012, 0.0025) if q else (0.004, 0.008)
        self.th0, self.rho0 = th0, np.log(r0)
        nth = int((th1 - th0) / self.dth) + 2
        nr = int((np.log(r1) - self.rho0) / self.drho) + 2
        th = th0 + np.arange(nth) * self.dth
        r = r0 * np.exp(np.arange(nr) * self.drho)
        self.grid = np.zeros((nr, nth), F)
        for c0 in range(0, nth, 96):
            c1 = min(nth, c0 + 96)
            X = (r[:, None] * np.sin(th[None, c0:c1])).astype(F)
            Z = (r[:, None] * np.cos(th[None, c0:c1])).astype(F)
            self.grid[:, c0:c1] = sands.height(X, Z)

    def lookup(self, X, Z):
        r = np.sqrt(X * X + Z * Z) + 1e-4
        u = (np.arctan2(X, Z) - self.th0) / self.dth
        v = (np.log(r) - self.rho0) / self.drho
        sh = u.shape
        n = u.size
        m = -(-n // 1024) * 1024
        uu = np.zeros(m, F)
        vv = np.zeros(m, F)
        uu[:n] = u.ravel()
        vv[:n] = v.ravel()
        out = cv2.remap(self.grid, uu.reshape(-1, 1024), vv.reshape(-1, 1024), cv2.INTER_LINEAR,
                        borderMode=cv2.BORDER_REPLICATE)
        return out.reshape(-1)[:n].reshape(sh)

    def sun(self, X, Y, Z, t0=0.04, q=1.28, n=40, soft=0.0075):
        """How much of the sun a point sees (0..1), the edge softened like the sun's disc seen past a crest."""
        v = np.ones_like(X)
        t = t0
        for _ in range(n):
            hh = self.lookup(X + t * DS_SUN[0], Z + t * DS_SUN[2])
            ry = Y + t * DS_SUN[1] + 0.004 + 0.0015 * t
            v = np.minimum(v, np.clip(0.5 + (ry - hh) / (2 * soft * t), 0, 1))
            t *= q
        return v


# ------------------------------------------------------------------ the sand's light
DS_ALB = ds_hex('EDB07A')                  # Liwa sand, red-gold
DS_ESUN = np.array([5.7, 3.15, 1.22], F)   # the low sun
DS_CUP = ds_hex('9A8BE6') * 0.70           # the lilac sky overhead
DS_CWARM = ds_hex('F6B07C') * 0.40         # the bright sky round the sun
DS_CPINK = ds_hex('D4A0BE') * 0.30         # the pink sky away from it
DS_CBNC = ds_hex('E69A62') * 0.12          # light off the sunlit sand


def ds_ambient(nx, ny, nz):
    """Light reaching sand facing (nx, ny, nz) from the sky and the sunlit sand round it."""
    sh = np.array([DS_SUN[0], DS_SUN[2]], F)
    sh = sh / np.linalg.norm(sh)
    hl = np.sqrt(nx * nx + nz * nz) + 1e-6
    t = (nx * sh[0] + nz * sh[1]) / hl
    side = (1 - ny)
    amb = (DS_CUP[None, :] * (0.5 + 0.5 * ny)[:, None]
           + DS_CWARM[None, :] * (np.maximum(t, 0) * side)[:, None]
           + DS_CPINK[None, :] * (np.maximum(-t, 0) * side)[:, None]
           + DS_CBNC[None, :] * (0.5 - 0.5 * ny)[:, None])
    return amb


def ds_haze(X, Z):
    """Aerial perspective: how much of the sand's own light gets through, and the glowing haze in front of it."""
    d = np.sqrt(X * X + Z * Z)
    T = np.exp(-d / 2600.0) * (0.25 + 0.75 * np.exp(-d / 9000.0))
    n = np.sqrt(X * X + Z * Z) + 1e-6
    dx, dz = X / n, Z / n
    dy = np.full_like(dx, 0.008)
    hz = ds_sky(dx, dy, dz) * 0.92
    return T.astype(F), hz


def ds_ground(sands, hor, balls, zh, y0, ssx, ssy, q, seed, step=48):
    """Shade every sub-pixel where the sand shows: its normal (the dune's, plus the wind ripples where they are
    coarser than the sub-pixels), the sun on it (and the shadows of the crests and the balls toward the sun), the
    sky and the sand around it, a few glinting grains, and the haze. Returns linear rgb (zeros where the sky shows)."""
    nrow, ncol = zh.shape
    out = np.zeros((nrow, ncol, 3), F)
    cols = ((np.arange(ncol) + 0.5) / ssx - DS_CX) / DS_F
    gr = rng(seed + 31)
    for r0 in range(0, nrow, step):
        r1 = min(nrow, r0 + step)
        Zb = zh[r0:r1]
        g = np.isfinite(Zb)
        if not g.any():
            continue
        rows = (DS_HZ - (y0 + (np.arange(r0, r1) + 0.5) / ssy)) / DS_F
        ii, jj = np.nonzero(g)
        Z = Zb[g].astype(F)
        X = (cols[jj] * Z).astype(F)
        e = np.maximum(0.002, Z * 0.0005).astype(F)
        h0 = sands.height(X, Z)
        hx = (sands.height(X + e, Z) - h0) / e
        hz = (sands.height(X, Z + e) - h0) / e
        hx0, hz0 = hx.copy(), hz.copy()
        # ripples, where the dune is not too steep and they are coarse enough to show: a sub-pixel's footprint
        # on the dune's tangent plane (how far apart neighbouring sub-pixels land on it) fades the finer ones
        near = Z < 60.0
        if near.any():
            Xn, Zn = X[near], Z[near]
            rx, rz, kx, kz, fph = sands.ripples(Xn, Zn)
            u = cols[jj][near]
            v = rows[ii][near]
            n0 = np.sqrt(hx[near] ** 2 + hz[near] ** 2 + 1)
            Nx, Ny, Nz = -hx[near] / n0, 1 / n0, -hz[near] / n0
            nd = Nx * u + Ny * v + Nz
            nd = np.where(np.abs(nd) < 1e-3, 1e-3, nd)
            sc = Zn / (DS_F * ssx)
            jcx = sc * (1 - Nx / nd * u)
            jcz = sc * (-Nx / nd)
            jrx = sc * (Ny / nd * u)
            jrz = sc * (Ny / nd)
            k2 = 2 * np.pi
            sig2 = (k2 * (kx * jcx + kz * jcz)) ** 2 + (k2 * (kx * jrx + kz * jrz)) ** 2
            att = np.exp(-1.2 * sig2)
            slope = np.sqrt(hx[near] ** 2 + hz[near] ** 2)
            att = att * ds_sstep(0.50, 0.34, slope)
            hx[near] += (rx * att).astype(F)
            hz[near] += (rz * att).astype(F)
        nn = np.sqrt(hx * hx + hz * hz + 1)
        nx, ny, nz = -hx / nn, 1 / nn, -hz / nn
        ndl = nx * DS_SUN[0] + ny * DS_SUN[1] + nz * DS_SUN[2]
        lit = ndl > 0
        vis = np.zeros_like(Z)
        if lit.any():
            vis[lit] = hor.sun(X[lit], h0[lit], Z[lit], n=40 if q else 26, q=1.28 if q else 1.45)
        ao = np.ones_like(Z)
        for b in balls:
            sv, sa = b.shadow(X, h0, Z)
            vis = vis * sv
            ao = ao * sa
        sunl = np.maximum(ndl, 0) * vis
        E = DS_ESUN[None, :] * sunl[:, None] + ds_ambient(nx, ny, nz) * ao[:, None]
        # the sand's tone: broad patches, and on the slip faces the streaks of little avalanches down the fall line
        slope0 = np.sqrt(hx0 * hx0 + hz0 * hz0)
        ca, sa = np.cos(np.radians(118)), np.sin(np.radians(118))
        bb = X * ca - Z * sa
        aa = X * sa + Z * ca
        stk = sands.tex(sands.t2, bb * 0.35, aa * 0.035, 1.0) - 0.5
        sf = ds_sstep(0.42, 0.56, slope0)
        tone = (1 + 0.05 * (sands.tex(sands.t3, X, Z, 23.0, 4.0, 4.0) - 0.5) + 0.07 * (sands.tex(sands.t1, X, Z, 140.0, 9.0, 1.0) - 0.5)
                + 0.09 * stk * sf)
        alb = DS_ALB[None, :] * tone[:, None]
        col = alb * E
        # glinting grains in the sunlit sand close by
        gl = (gr.random(len(Z)) < 0.0018) & (Z < 9.0) & (sunl > 0.04)
        if gl.any():
            col[gl] += (DS_ESUN[None, :] * (sunl[gl] * (2.0 + 6.0 * gr.random(int(gl.sum()))))[:, None]
                        * ds_sstep(9.0, 3.0, Z[gl])[:, None])
        T, hz_col = ds_haze(X, Z)
        col = col * T[:, None] + hz_col * (1 - T)[:, None]
        blk = out[r0:r1]
        blk[ii, jj] = col
    return out


def ds_down(a, ssx, ssy):
    """Average sub-pixels down to card pixels."""
    h, w = a.shape[:2]
    return cv2.resize(a, (w // ssx, h // ssy), interpolation=cv2.INTER_AREA)


def ds_tone(x, k=0.78):
    """A soft shoulder above k."""
    return np.where(x < k, x, k + (1 - k) * (1 - np.exp(-(x - k) / (1 - k)))).astype(F)


def ds_film(img, expo=1.0):
    """A film's response: a soft shoulder on the luminance, the brightest light running to a warm white instead of
    clipping to yellow, shadows a touch cooler and lifted, highlights a touch warmer."""
    img = img * expo
    L = 0.2126 * img[..., 0] + 0.7152 * img[..., 1] + 0.0722 * img[..., 2]
    Lt = ds_tone(L, 0.72)
    c = img * (Lt / np.maximum(L, 1e-6))[..., None]
    over = np.clip((L - 0.8) / 2.5, 0, 1) ** 0.8
    c = c * (1 - over)[..., None] + (Lt[..., None] * ds_hex('FFF3E2')[None, None, :] / 0.93) * over[..., None]
    sh = np.clip(1 - Lt / 0.32, 0, 1)[..., None] ** 1.2
    c = c * (1 - 0.22 * sh) + sh * 0.22 * Lt[..., None] * np.array([0.95, 0.82, 1.35], F) + 0.006
    return np.clip(c, 0, None).astype(F)


# ------------------------------------------------------------------ what the mirrors see
def ds_hash(*a):
    """Deterministic 0..1 noise for integer arrays."""
    v = np.zeros(np.broadcast(*a).shape, np.float64)
    for k, x in enumerate(a):
        v = v + np.asarray(x, np.float64) * (12.9898 + 31.4159 * k)
    return (np.sin(v) * 43758.5453) % 1.0


def ds_env(dx, dy, dz, seed=0):
    """Linear radiance the world sends along a direction, as a mirror on the sand sees it: the sky (lilac above,
    apricot low, the sun's glow, the pink band opposite the sun, and a few clouds behind the camera lit pink and gold
    from below, which the frame itself never shows), the sun's disc, and below the horizon the dunes: far ones hazy,
    nearer ones bright orange where we look away from the sun (their sunlit faces) and rose-violet toward it, banded
    crest by crest."""
    up = dy >= 0
    sky = ds_sky(dx, np.maximum(dy, 0), dz, sun=DS_SUN)
    el_u = np.degrees(np.arcsin(np.clip(dy, 0, 1)))
    shh = np.array([DS_SUN[0], DS_SUN[2]]) / np.hypot(DS_SUN[0], DS_SUN[2])
    hl0 = np.sqrt(dx * dx + dz * dz) + 1e-6
    anti = np.clip(-(dx * shh[0] + dz * shh[1]) / hl0, 0, 1)
    belt = np.exp(-((el_u - 7.0) / 6.0) ** 2) * anti
    sky = sky * (1 - 0.35 * belt)[..., None] + (belt * 0.35)[..., None] * ds_hex('F2A9BE')[None, None, :]
    az = np.arctan2(dx, dz)
    cl = (np.sin(az * 5.0 + 1.1 + seed) * np.sin(el_u * 0.21 + 0.4) + 0.6 * np.sin(az * 11.0 - el_u * 0.33 + 2.0)
          + 0.35 * np.sin(az * 23.0 + el_u * 0.5) + 0.25 * np.sin(az * 41.0 - el_u * 0.9 + 0.7))
    cmask = ds_sstep(0.15, 0.95, cl) * ds_sstep(3.0, 10.0, el_u) * ds_sstep(62.0, 34.0, el_u) * (0.35 + 0.65 * anti)
    warm = 0.5 + 0.5 * np.sin(az * 3.0 + el_u * 0.12 + 0.6)
    ccol = (ds_hex('FFC2A6') * (1 - warm)[..., None] + ds_hex('FFD9A0') * warm[..., None]) * (1.15 + 0.5 * anti)[..., None]
    ccol = ccol * (1 - 0.35 * ds_sstep(18.0, 50.0, el_u))[..., None] + ds_hex('E6C3DA') * (0.35 * ds_sstep(18.0, 50.0, el_u))[..., None]
    sky = sky * (1 - 0.85 * cmask)[..., None] + ccol * (0.85 * cmask)[..., None]
    cosg = dx * DS_SUN[0] + dy * DS_SUN[1] + dz * DS_SUN[2]
    g = np.arccos(np.clip(cosg, -1, 1))
    sun = 60.0 * ds_sstep(0.0125, 0.0085, g) + 5.0 * np.exp(-g / 0.02)
    # the dunes below the horizon
    el = np.degrees(np.arcsin(np.clip(-dy, 0, 1)))
    sh = np.array([DS_SUN[0], DS_SUN[2]]) / np.hypot(DS_SUN[0], DS_SUN[2])
    hl = np.sqrt(dx * dx + dz * dz) + 1e-6
    c = (dx * sh[0] + dz * sh[1]) / hl
    az = np.arctan2(dx, dz)
    band = 0.5 + 0.5 * np.sin(az * 7.0 + 2.3 * np.sin(az * 3.0 + 1.3) + np.log1p(el) * 2.7 + seed)
    band2 = 0.5 + 0.5 * np.sin(az * 15.0 + np.log1p(el) * 5.1 + 1.7 + seed)
    litf = np.clip(0.55 - 0.55 * c + 0.45 * (band - 0.5) + 0.25 * (band2 - 0.5), 0, 1)
    litf = ds_sstep(0.25, 0.75, litf)
    lit = DS_ALB * (DS_ESUN * 0.20 + DS_CUP * 0.9 + DS_CBNC)
    shade = DS_ALB * (DS_CUP * 0.95 + DS_CPINK * 0.6)
    gnd = shade[None, :] * (1 - litf)[..., None] + lit[None, :] * litf[..., None]
    gnd = gnd * (1 - 0.25 * ds_sstep(25, 80, el))[..., None]
    hz = ds_sky(dx, np.full_like(dy, 0.01), dz, sun=DS_SUN)
    hzk = np.exp(-el / 2.5)[..., None]
    gnd = gnd * (1 - hzk) + hz * 0.95 * hzk
    out = np.where(up[..., None], sky, gnd)
    return out.astype(F), (sun * up).astype(F)


# ------------------------------------------------------------------ mirror balls
def ds_at(sx, sy, rp, R):
    """The centre of a ball of radius R (m) that shows at card point (sx, sy) with a radius of rp pixels."""
    d = ds_unit(((sx - DS_CX) / DS_F, (DS_HZ - sy) / DS_F, 1.0))
    D = np.sqrt((DS_F * R / rp) ** 2 + R * R)
    return np.array([0.0, DS_HC, 0.0]) + D * d


class Ball:
    """A mirror ball of radius R (m) resting in the sand, covered in square mirror tiles on a latitude/longitude
    grid (rows from pole to pole, fewer tiles per row toward the poles, each row staggered), dark grout between."""

    def __init__(self, C, R, rows, axis, seed, sink=0.4, tilt=0.055, grout=0.085):
        self.C = np.asarray(C, np.float64)
        self.R, self.rows, self.seed, self.sink = R, rows, seed, sink
        self.tilt, self.grout = tilt, grout
        # the axis: given in the frame of the view (x to the right, y up the card, z toward the camera)
        dc = ds_unit(self.C - np.array([0.0, DS_HC, 0.0]))
        up = ds_unit(np.array([0.0, 1.0, 0.0]) - dc[1] * dc)
        rt = np.cross(up, -dc)
        A = ds_unit(axis[0] * rt + axis[1] * up - axis[2] * dc)
        B1 = ds_unit(np.cross(A, [0.3, 0.1, 1.0]))
        B2 = np.cross(A, B1)
        self.A, self.B1, self.B2 = A, B1, B2
        self.dlat = np.pi / rows
        # a lens this wide draws a ball low in the frame as an egg; squeeze it a little across the line of sight
        # (in the plane of the lens's axis) so it shows round, as a photographer would
        ct = float(dc[2])
        e = np.array([0.0, 0.0, 1.0]) - ct * dc
        e = e / max(np.linalg.norm(e), 1e-9)
        self.Mi = np.eye(3) + (1 / ct - 1) * np.outer(e, e)
        self.ct = ct
        self.over = {}

    def plant(self, n, seed, spread=3):
        """Turn a few tiles near where the sun's reflection falls so they throw it straight at the camera (the
        flashes), each a hair off so they are not all equally bright."""
        r = rng(seed)
        O = np.array([0.0, DS_HC, 0.0])
        Vc = ds_unit(O - self.C)
        Ns = ds_unit(DS_SUN + Vc)
        la = np.arcsin(np.clip(Ns @ self.A, -1, 1))
        lo = np.arctan2(Ns @ self.B2, Ns @ self.B1) % (2 * np.pi)
        i0 = int(np.clip(np.floor((la + np.pi / 2) / self.dlat), 0, self.rows - 1))
        offs = [0.1, 0.6, 1.3, 2.0, 2.8, 3.5][:n]
        got = 0
        tries = 0
        while got < n and tries < 200:
            tries += 1
            i = int(np.clip(i0 + r.integers(-spread, spread + 1), 1, self.rows - 2))
            nn = int(self.row_n(np.array(i)))
            off = float(ds_hash(np.array(i), self.seed))
            jc = int(np.floor(lo / (2 * np.pi) * nn + off)) % nn
            j = (jc + int(r.integers(-spread, spread + 1))) % nn
            if (i, j) in self.over:
                continue
            _, Nc = self.tile_normal(np.array([i]), np.array([j]))
            P = self.C + self.R * np.linalg.solve(self.Mi, Nc[0])
            V = ds_unit(O - P)
            if Nc[0] @ V < 0.12:
                continue
            Ni = ds_unit(DS_SUN + V)
            a = np.radians(offs[got]) * 0.5
            q = ds_unit(np.cross(Ni, r.normal(size=3)))
            Ni = ds_unit(Ni + np.tan(a) * q)
            # store the normal in the sphere's frame (before the squeeze)
            self.over[(i, j)] = ds_unit(np.linalg.solve(self.Mi, Ni))
            got += 1

    # -- the tile grid
    def row_n(self, i):
        """Tiles in row i: as many as fit round that latitude; one round cap at each pole."""
        latc = -np.pi / 2 + (i + 0.5) * self.dlat
        n = np.maximum(1, np.round(2 * np.pi * np.cos(latc) / self.dlat)).astype(np.int64)
        n = np.where((i == 0) | (i == self.rows - 1), 1, n)
        return n

    def tile_normal(self, i, j):
        """The flat tile's normal (world), a little tilted at random, and its centre's normal on the sphere."""
        n = self.row_n(i)
        off = ds_hash(i, self.seed)
        latc = -np.pi / 2 + (i + 0.5) * self.dlat
        lonc = (j + 0.5 - off) / n * 2 * np.pi
        cl, sl = np.cos(latc), np.sin(latc)
        co, so = np.cos(lonc), np.sin(lonc)
        A, B1, B2 = self.A, self.B1, self.B2
        Nc = (cl * co)[..., None] * B1 + (cl * so)[..., None] * B2 + sl[..., None] * A
        el = (-sl * co)[..., None] * B1 + (-sl * so)[..., None] * B2 + cl[..., None] * A
        eo = (-so)[..., None] * B1 + co[..., None] * B2
        r1 = (ds_hash(i, j, self.seed + 1) - 0.5) * 2 * self.tilt
        r2 = (ds_hash(i, j, self.seed + 2) - 0.5) * 2 * self.tilt
        Nt = Nc + r1[..., None] * el + r2[..., None] * eo
        Nt = Nt / np.linalg.norm(Nt, axis=-1, keepdims=True)
        for (io, jo), nv in self.over.items():
            m = (i == io) & (j == jo)
            if np.any(m):
                Nt[m] = nv
        return Nt, Nc

    def bbox(self):
        """The card box the ball can cover."""
        C = self.C - np.array([0.0, DS_HC, 0.0])
        x = DS_CX + DS_F * C[0] / C[2]
        y = DS_HZ - DS_F * C[1] / C[2]
        r = DS_F * self.R / np.sqrt(max(C @ C - self.R ** 2, 1e-6)) / self.ct * 1.06 + 3
        return int(np.floor(x - r)), int(np.floor(y - r)), int(np.ceil(x + r)), int(np.ceil(y + r))

    def render(self, ss, zground, gy0, strip=96):
        """Trace the ball over its box at ss sub-pixels per pixel, a strip of rows at a time. zground(x0, y0, x1,
        y1) gives the sand's depth there. Returns the box, rgb, coverage (where the ball is nearer than the sand),
        the sun's part of the light and the tile id of every sub-pixel."""
        x0, y0, x1, y1 = self.bbox()
        x0, y0 = max(x0, 0), max(y0, gy0)
        x1, y1 = min(x1, W), min(y1, H)
        nx_, ny_ = (x1 - x0) * ss, (y1 - y0) * ss
        zg_all = zground(x0, y0, x1, y1)
        rgb = np.zeros((ny_, nx_, 3), F)
        cov = np.zeros((ny_, nx_), F)
        sunk = np.zeros((ny_, nx_), F)
        tid = np.full((ny_, nx_), -1, np.int64)
        xs = x0 + (np.arange(nx_) + 0.5) / ss
        for r0 in range(0, ny_, strip):
            r1 = min(ny_, r0 + strip)
            ys = y0 + (np.arange(r0, r1) + 0.5) / ss
            out = self.trace(xs, ys, ss, zg_all[r0:r1])
            rgb[r0:r1], cov[r0:r1], sunk[r0:r1], tid[r0:r1] = out
        return (x0, y0, x1, y1), rgb, cov, sunk, tid

    def trace(self, xs, ys, ss, zg):
        """The ball's colour over a grid of card points (xs by ys), where it is nearer than the sand (depth zg)."""
        X, Y = np.meshgrid(xs, ys)
        dx, dy, dz = ds_dirs(X.astype(np.float64), Y.astype(np.float64))
        O = np.array([0.0, DS_HC, 0.0])
        Mi = self.Mi
        oc = Mi @ (O - self.C)
        ex = Mi[0, 0] * dx + Mi[0, 1] * dy + Mi[0, 2] * dz
        ey = Mi[1, 0] * dx + Mi[1, 1] * dy + Mi[1, 2] * dz
        ez = Mi[2, 0] * dx + Mi[2, 1] * dy + Mi[2, 2] * dz
        a = ex * ex + ey * ey + ez * ez
        b = ex * oc[0] + ey * oc[1] + ez * oc[2]
        c = oc @ oc - self.R ** 2
        disc = b * b - a * c
        hit = disc > 0
        t = (-b - np.sqrt(np.maximum(disc, 0))) / a
        Px, Py, Pz = O[0] + t * dx, O[1] + t * dy, O[2] + t * dz
        hit = hit & (t > 0) & (Pz < zg)
        # on the unit sphere (the tile grid) and the squeezed surface's normal
        Nx, Ny, Nz = (oc[0] + t * ex) / self.R, (oc[1] + t * ey) / self.R, (oc[2] + t * ez) / self.R
        Sx = Mi[0, 0] * Nx + Mi[0, 1] * Ny + Mi[0, 2] * Nz
        Sy = Mi[1, 0] * Nx + Mi[1, 1] * Ny + Mi[1, 2] * Nz
        Sz = Mi[2, 0] * Nx + Mi[2, 1] * Ny + Mi[2, 2] * Nz
        sn = np.sqrt(Sx * Sx + Sy * Sy + Sz * Sz)
        Sx, Sy, Sz = Sx / sn, Sy / sn, Sz / sn
        A, B1, B2 = self.A, self.B1, self.B2
        la = np.arcsin(np.clip(Nx * A[0] + Ny * A[1] + Nz * A[2], -1, 1))
        lo = np.arctan2(Nx * B2[0] + Ny * B2[1] + Nz * B2[2], Nx * B1[0] + Ny * B1[1] + Nz * B1[2]) % (2 * np.pi)
        fi = (la + np.pi / 2) / self.dlat
        i = np.clip(np.floor(fi).astype(np.int64), 0, self.rows - 1)
        n = self.row_n(i)
        off = ds_hash(i, self.seed)
        fj = lo / (2 * np.pi) * n + off
        j = np.floor(fj).astype(np.int64) % n
        Nt, Nc = self.tile_normal(i, j)
        Nt = Nt @ Mi.T
        Nt = Nt / np.linalg.norm(Nt, axis=-1, keepdims=True)
        # grout: distance to the tile's edges along the sphere, against the sub-pixel's size there
        pix = Pz / DS_F / ss
        dl = np.minimum(fi - np.floor(fi), np.ceil(fi) - fi) * self.dlat * self.R
        fj2 = fj - np.floor(fj)
        dw = np.minimum(fj2, 1 - fj2) * (2 * np.pi / n) * np.cos(la) * self.R
        dw = np.where(n == 1, 1.0, dw)
        mu = np.clip(-(dx * Sx + dy * Sy + dz * Sz), 0, 1)
        gw = self.grout * self.dlat * self.R * 0.5 * (1 + 1.2 * (1 - mu) ** 3)
        de = np.minimum(dl, dw)
        tile = ds_sstep(gw - 0.6 * pix, gw + 0.6 * pix, de)
        # each tile mirrors the world along its own normal
        dd = dx * Nt[..., 0] + dy * Nt[..., 1] + dz * Nt[..., 2]
        rx, ry, rz = dx - 2 * dd * Nt[..., 0], dy - 2 * dd * Nt[..., 1], dz - 2 * dd * Nt[..., 2]
        env, sun = ds_env(rx.astype(F), ry.astype(F), rz.astype(F), seed=self.seed % 7)
        tint = 0.74 + 0.24 * ds_hash(i, j, self.seed + 3) ** 0.7
        rim = 0.50 + 0.50 * np.power(mu, 0.55)
        # the sand near the contact darkens what the low tiles see
        hgt = (Py - (self.C[1] - self.sink * self.R)) / self.R
        ao = 0.45 + 0.55 * ds_sstep(0.0, 0.55, hgt)
        k = (tint * rim * ao)[..., None]
        mir = env * k
        sunk = sun * tint * rim * ao
        mir = mir + sunk[..., None] * ds_hex('FFE7C0')[None, None, :]
        # the grout, a dark filler lit a little by the sun and the sky
        ndl = np.maximum(Sx * DS_SUN[0] + Sy * DS_SUN[1] + Sz * DS_SUN[2], 0)
        gro = ds_hex('2A2426')[None, None, :] * (0.35 + 1.6 * ndl)[..., None] * ao[..., None]
        rgb = mir * tile[..., None] + gro * (1 - tile)[..., None]
        cov = hit.astype(F)
        tid = np.where(hit, i * 4096 + j, -1)
        return (rgb * cov[..., None]).astype(F), cov, (sunk * tile * cov).astype(F), tid

    # -- the sun the tiles throw onto the sand
    def spots(self, sands):
        """Every tile the sun reaches throws a little square beam of sunlight; follow each to the sand. Returns a
        list of (point, beam direction, tile size, strength, path length)."""
        out = []
        for i in range(self.rows):
            n = int(self.row_n(np.array(i)))
            ii = np.full(n, i)
            jj = np.arange(n)
            Nt, Nc = self.tile_normal(ii, jj)
            P = self.C[None, :] + self.R * Nc
            ndl = Nt @ DS_SUN
            ok = ndl > 0.02
            if not ok.any():
                continue
            hs = sands.height(P[:, 0].astype(F), P[:, 2].astype(F))
            ok &= P[:, 1] > hs + 0.01
            for k in np.nonzero(ok)[0]:
                Rd = 2 * ndl[k] * Nt[k] - DS_SUN
                if Rd[1] > 0.30:
                    continue
                out.append((P[k], Rd, ndl[k]))
        res = []
        if not out:
            return res
        Ps = np.array([o[0] for o in out])
        Rs = np.array([o[1] for o in out])
        nd = np.array([o[2] for o in out])
        # march every beam over the sand at once, then bisect each to where it meets it
        t = np.full(len(Ps), 0.01)
        done = np.zeros(len(Ps), bool)
        th = np.full(len(Ps), np.nan)
        prev_t = t.copy()
        for _ in range(240):
            Q = Ps + t[:, None] * Rs
            hq = sands.height(Q[:, 0].astype(F), Q[:, 2].astype(F))
            below = (Q[:, 1] < hq) & ~done
            idx = np.nonzero(below)[0]
            if len(idx):
                lo, hi = prev_t[idx].copy(), t[idx].copy()
                for _ in range(18):
                    mid = 0.5 * (lo + hi)
                    q = Ps[idx] + mid[:, None] * Rs[idx]
                    under = q[:, 1] < sands.height(q[:, 0].astype(F), q[:, 2].astype(F))
                    hi = np.where(under, mid, hi)
                    lo = np.where(under, lo, mid)
                th[idx] = 0.5 * (lo + hi)
            done |= below
            prev_t = t.copy()
            t = np.where(done, t, t * 1.045 + 0.004)
            if done.all() or (t > 60).all():
                break
        a = self.dlat * self.R
        for k in np.nonzero(done)[0]:
            Q = Ps[k] + th[k] * Rs[k]
            res.append((Q, Rs[k], a, nd[k], th[k]))
        return res

    def shadow(self, X, Y, Z, soft=0.011):
        """How much of the sun the ball leaves to sand points (its soft shadow, widening with the distance), and
        how much of the sky it leaves them."""
        wx, wy, wz = self.C[0] - X, self.C[1] - Y, self.C[2] - Z
        tc = wx * DS_SUN[0] + wy * DS_SUN[1] + wz * DS_SUN[2]
        d2 = wx * wx + wy * wy + wz * wz
        dp = np.sqrt(np.maximum(d2 - tc * tc, 0))
        pen = np.maximum(tc, 0) * soft + 0.012 * self.R
        occ = ds_sstep(self.R + pen, self.R - pen, dp) * (tc > 0)
        dist = np.sqrt(d2)
        ao = 1 - 0.55 * np.clip(self.R / np.maximum(dist, self.R), 0, 1) ** 2.2
        return (1 - occ).astype(F), ao.astype(F)


def ds_beds(sands, balls):
    """Settle each ball into the sand: a soft hollow or heap under it so the sand meets it at the right height,
    and a little ridge of pushed sand round it."""
    sands.beds = [[b.C[0], b.C[2], 2.4 * b.R, 0.0, (0.06 * b.R, np.sqrt(1 - b.sink ** 2) * b.R + 0.05 * b.R, 0.13 * b.R)]
                  for b in balls]
    for _ in range(4):
        for k, b in enumerate(balls):
            h = float(sands.height(np.array([[b.C[0]]], F), np.array([[b.C[2]]], F))[0, 0])
            sands.beds[k][3] += (b.C[1] - b.sink * b.R) - h
    sands.beds = [tuple(v) for v in sands.beds]
    return [v[3] for v in sands.beds]


def ds_proj(P):
    """Card position of world points."""
    P = np.asarray(P, np.float64)
    return DS_CX + DS_F * P[..., 0] / P[..., 2], DS_HZ - DS_F * (P[..., 1] - DS_HC) / P[..., 2]


def ds_splat_spots(gnd, zh, ys, ss, sands, spots):
    """Add the patches of sunlight the mirrors throw onto the sand: each a soft square beam stretched along its
    way where it meets the slope, as bright as the sun striking at that angle."""
    nrow, ncol = zh.shape
    cnt = 0
    if not spots:
        return cnt
    e = 0.004
    QQ = np.array([sp[0] for sp in spots])
    qx, qz = QQ[:, 0].astype(F), QQ[:, 2].astype(F)
    H0 = sands.height(qx, qz).astype(np.float64)
    HX = (sands.height(qx + e, qz) - H0) / e
    HZ = (sands.height(qx, qz + e) - H0) / e
    for k, (Q, Rd, a, nd, th) in enumerate(spots):
        h0 = H0[k]
        Ng = ds_unit((-HX[k], 1.0, -HZ[k]))
        cosi = -float(Rd @ Ng)
        if cosi < 0.04:
            continue
        u = Rd - (Rd @ Ng) * Ng
        u = u / np.linalg.norm(u)
        v = np.cross(Ng, u)
        side = a * np.sqrt(nd)
        el = min(1.0 / cosi, 4.0) ** 0.7
        au, av = 0.5 * side * el, 0.5 * side
        pen = th * 0.0047 + 0.002
        spread = (side / (side + 1.6 * pen)) ** 2
        Qs = np.array([Q[0], h0, Q[2]])
        cx, cy = ds_proj(Qs)
        ux, uy = ds_proj(Qs + au * u)
        vx, vy = ds_proj(Qs + av * v)
        Mu = np.array([ux - cx, uy - cy]) * ss
        Mv = np.array([vx - cx, vy - cy]) * ss
        px, py = cx * ss, (cy - ys) * ss
        ext = (np.abs(Mu) + np.abs(Mv)) * (1.0 + 2.5 * pen / min(au, av)) + 2
        i0, i1 = int(py - ext[1]), int(py + ext[1]) + 2
        j0, j1 = int(px - ext[0]), int(px + ext[0]) + 2
        if i1 <= 0 or j1 <= 0 or i0 >= nrow or j0 >= ncol:
            continue
        i0, j0 = max(i0, 0), max(j0, 0)
        i1, j1 = min(i1, nrow), min(j1, ncol)
        yy, xx = np.mgrid[i0:i1, j0:j1].astype(np.float64)
        dxp, dyp = xx + 0.5 - px, yy + 0.5 - py
        M = np.array([[Mu[0], Mv[0]], [Mu[1], Mv[1]]])
        if abs(np.linalg.det(M)) < 1e-6:
            continue
        Mi = np.linalg.inv(M)
        s_ = Mi[0, 0] * dxp + Mi[0, 1] * dyp
        t_ = Mi[1, 0] * dxp + Mi[1, 1] * dyp
        wu = pen / au + 0.7 / max(np.hypot(*Mu), 0.7)
        wv = pen / av + 0.7 / max(np.hypot(*Mv), 0.7)
        dd = (np.abs(s_) ** 2.6 + np.abs(t_) ** 2.6) ** (1 / 2.6)
        m = ds_sstep(1 + 0.5 * (wu + wv), 1 - 0.5 * (wu + wv), dd)
        zz = zh[i0:i1, j0:j1]
        m = m * (np.abs(zz - Q[2]) < 0.03 + 0.03 * Q[2])
        if m.max() <= 0:
            continue
        if spread < 0.04:
            continue
        E = DS_ALB * DS_ESUN * 0.82 * cosi ** 0.6 * (0.7 + 0.45 * ds_hash(np.array(cnt), 77.0)) * spread
        gnd[i0:i1, j0:j1] += m[..., None].astype(F) * E[None, None, :]
        cnt += 1
    return cnt


def ds_star(img, x, y, k, L, ang=np.radians(14), col=None):
    """A four-point starburst (as through a cross-screen filter) with a soft bloom, added to a linear image."""
    col = ds_hex('FFF0D6') if col is None else col
    r = int(L * 1.05) + 8
    x0, y0 = int(x) - r, int(y) - r
    x1, y1 = int(x) + r + 1, int(y) + r + 1
    xa, ya = max(x0, 0), max(y0, 0)
    xb, yb = min(x1, img.shape[1]), min(y1, img.shape[0])
    if xb <= xa or yb <= ya:
        return
    yy, xx = np.mgrid[ya:yb, xa:xb].astype(np.float64)
    dx, dy = xx + 0.5 - x, yy + 0.5 - y
    rr = np.hypot(dx, dy)
    f = 3.0 * np.exp(-(rr / 1.6) ** 2) + 0.8 * np.exp(-(rr / 4.5) ** 2) + 0.22 * np.exp(-rr / (0.16 * L)) + 0.05 * np.exp(-rr / (0.45 * L))
    for a in (ang, ang + np.pi / 2):
        ca, sa = np.cos(a), np.sin(a)
        s_ = dx * ca + dy * sa
        n_ = -dx * sa + dy * ca
        wid = 0.5 + 0.9 * np.exp(-np.abs(s_) / (0.12 * L))
        ray = np.exp(-np.abs(s_) / (0.33 * L)) * (0.7 + 0.3 * np.exp(-np.abs(s_) / (0.05 * L)))
        f = f + 2.4 * ray * np.exp(-(n_ / wid) ** 2) * ds_sstep(L, 0.45 * L, np.abs(s_))
    img[ya:yb, xa:xb] += (k * f)[..., None].astype(F) * col[None, None, :]


def ds_bloom(img):
    """A soft glow round the brightest light."""
    lum = img.mean(2)
    ex = np.clip(lum - 0.92, 0, None)
    bl = 0.28 * blur(ex, 2.0) + 0.20 * blur(ex, 8) + 0.12 * blur(ex, 26)
    return img + bl[..., None] * ds_hex('FFE2C0')[None, None, :]


DS_BALLS = [  # (card x, card y, radius px, radius m, rows, axis (right, up, toward us), seed, sink, flashes)
    (534, 1262, 162, 0.45, 44, (-0.22, 0.62, 0.75), 11, 0.40, 5),
    (236, 1462, 74, 0.20, 20, (0.35, 0.60, 0.72), 23, 0.36, 2),
]


def ds_crest(sands, xs, target_y, z0=22.0, z1=75.0):
    """A visible crest top (where the sand peaks against what lies behind it) along one of the card columns xs,
    between z0 and z1 metres away, the one showing nearest to card row target_y. Returns its world point."""
    best = None
    for sx in xs:
        u = (sx - DS_CX) / DS_F
        zs = np.exp(np.linspace(np.log(4.0), np.log(z1 * 1.5), 9000))
        h = sands.height((u * zs)[None, :].astype(F), zs[None, :].astype(F))[0].astype(np.float64)
        y = DS_HZ - DS_F * (h - DS_HC) / zs
        m = np.minimum.accumulate(y)
        for k in range(1, len(zs) - 1):
            if zs[k] < z0 or zs[k] > z1:
                continue
            if y[k] <= y[k - 1] and y[k] < y[k + 1] and y[k] <= m[k] + 1e-9:
                sc = abs(y[k] - target_y)
                if best is None or sc < best[0]:
                    best = (sc, np.array([u * zs[k], h[k], zs[k]]), y[k], sx)
    return best[1], best[2], best[3]


def d_disco(seed=263, q=1):
    ss = 3 if q else 1
    sands = Sands(seed)
    balls = []
    for x, y, rp, R, rows, ax, sd, sk, nf in DS_BALLS:
        b = Ball(ds_at(x, y, rp, R), R, rows, ax, sd, sink=sk)
        b.plant(nf, sd + 5)
        balls.append(b)
    # the tiny one on a crest far off to the right, against the shaded face of the great dune behind
    P, _, _ = ds_crest(sands, np.arange(690.0, 781.0, 6.0), 890.0, 60.0, 120.0)
    Rt = 0.85
    far = Ball(P + np.array([0.0, 0.30 * Rt, 0.0]), Rt, 52, (0.1, 0.7, 0.7), 41, sink=0.30)
    balls.append(far)
    ds_beds(sands, balls)
    # ---- the sand, column by column, then shaded
    y0 = 700
    zh, top = ds_columns(sands, ss, ss, y0, ds_depths(r=1.0012 if q else 1.003))
    ys = int(np.floor(top.min())) - 2
    zh = zh[(ys - y0) * ss:]
    hor = Horizon(sands, q)
    img = ds_sky_image(0, H, seed + 3)
    gnd = ds_ground(sands, hor, balls, zh, ys, ss, ss, q, seed)
    # ---- the sun the near balls' tiles throw onto the sand
    spots = []
    for b in balls[:-1]:
        spots += b.spots(sands)
    ds_splat_spots(gnd, zh, ys, ss, sands, spots)
    cov = np.isfinite(zh).astype(F)
    sky_ss = cv2.resize(img[ys:], (W * ss, (H - ys) * ss), interpolation=cv2.INTER_LINEAR)
    lay = gnd + sky_ss * (1 - cov)[..., None]
    # ---- the balls, each over its box, where they are nearer than the sand; note the tiles that flash the sun
    flashes = []
    for bi, b in enumerate(balls):
        zg = lambda x0, y0_, x1, y1: zh[(y0_ - ys) * ss:(y1 - ys) * ss, x0 * ss:x1 * ss]
        (x0, by0, x1, by1), rgb, bc, sunk, tid = b.render(ss, zg, ys)
        sl = lay[(by0 - ys) * ss:(by1 - ys) * ss, x0 * ss:x1 * ss]
        sl[:] = sl * (1 - bc)[..., None] + rgb
        if b is far or not (tid >= 0).any():
            continue
        uniq, inv = np.unique(tid.ravel(), return_inverse=True)
        cnt = np.bincount(inv)
        wsum = np.bincount(inv, weights=sunk.ravel())
        sv = wsum / np.maximum(cnt, 1)
        yy, xx = np.mgrid[0:tid.shape[0], 0:tid.shape[1]]
        cx = np.bincount(inv, weights=(xx * sunk).ravel()) / (wsum + 1e-9)
        cy = np.bincount(inv, weights=(yy * sunk).ravel()) / (wsum + 1e-9)
        for k in np.argsort(-sv)[:4]:
            if uniq[k] >= 0 and sv[k] > 1.0:
                flashes.append((x0 + (cx[k] + 0.5) / ss, by0 + (cy[k] + 0.5) / ss, sv[k], b.R))
    img[ys:] = ds_down(lay, ss, ss)
    del lay, gnd, sky_ss, zh
    # ---- the flashes through a cross-screen filter: the tiles', the far ball's (too small to find among its tiles,
    # so where its sun reflection falls) and the sun's own where its rim shows over the dune
    for fx, fy, sv, R in sorted(flashes, key=lambda f: -f[2])[:9]:
        k = min(1.0, sv / 30.0) * min(1.0, 0.35 + R / 0.45)
        ds_star(img, fx, fy, 1.3 * k, 24 + 150 * k ** 1.5)
    Pn = far.C + far.R * 0.97 * ds_unit(DS_SUN + ds_unit(np.array([0.0, DS_HC, 0.0]) - far.C))
    fx, fy = ds_proj(Pn)
    ds_star(img, float(fx), float(fy), 0.55, 34)
    ds_star(img, DS_SUN_XY[0], DS_SUN_XY[1] - 0.55 * DS_SUN_R, 0.5, 70, col=ds_hex('FFE6C2'))
    # ---- a bloom round the brightest light, the foreground falling off a little, the film's response and grain
    img = ds_bloom(img)
    img = img * (1 - 0.16 * ds_sstep(1280.0, 1600.0, np.arange(H, dtype=F)[:, None, None]))
    out = ds_disp(ds_film(img))
    return finish(out, 0.08, 0.010, seed + 9)
