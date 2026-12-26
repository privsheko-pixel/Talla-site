"""Invitation background, part AD: «طوق فرعوني», a royal broad collar of ancient Egypt (Egyptian; wedding, katb).

The collar lies as if worn, a broad U across the lower part of the card, on finely pleated linen dyed a deep night
indigo. Concentric rows of tubular beads in polished gold, translucent carnelian, lapis lazuli flecked with pyrite and
turquoise faience are parted by thin rows of gold granules; an outer row of drop pendants, lotus petals in gold
cloisonné inlaid with stone, hangs from the last row, and a lotus-shaped gold terminal plate with inlay closes each end.
The pleats gather a little toward the collar; raking light from the upper left picks them out and throws every bead's
small soft shadow on the cloth. The upper part of the card stays calm for the text.

Everything is worked at twice the card's size (S = 2, or TAWQ_S=1 for quick previews) and brought down at the end. The
beads are not drawn one by one: every pixel of a row finds its bead from its angle round the collar, and its place on
that bead gives the surface normal of a cylinder (tubes) or a sphere (granules), so every highlight follows its own
bead. Pendants and terminals are height fields (cloisonné walls, domed inlays) shaded with the same lights."""
import os
import numpy as np
import cv2
from PIL import Image, ImageDraw
from kit import H, W, F, fbm, blur, rng, hexc, ramp, finish, shift

S = int(os.environ.get('TAWQ_S', '2'))
HH, WW = H * S, W * S


def tq_unit(v):
    v = np.asarray(v, F)
    return v / np.linalg.norm(v)


KEY = tq_unit((-0.45, -0.55, 0.70))            # the key light, a big softbox up to the left
HALF = tq_unit(KEY + np.array([0, 0, 1], F))
FILL = tq_unit((0.80, -0.30, 0.52))             # a narrow strip light low on the right
RAKE = tq_unit((-0.80, -0.36, 0.48))            # the same window seen grazing across the pleats
SH_OFF = np.array([-KEY[0] / KEY[2], -KEY[1] / KEY[2]], F)   # how far a shadow travels per px of height

GOLD22 = [(0.0, hexc('1C0E02')), (0.15, hexc('482A06')), (0.32, hexc('84570F')), (0.50, hexc('C29026')),
          (0.66, hexc('E5BB4B')), (0.80, hexc('F6D978')), (0.92, hexc('FFEEB4')), (1.0, hexc('FFFCEE'))]
INDIGO = [(0.0, hexc('02030A')), (0.20, hexc('070A18')), (0.40, hexc('0E1329')), (0.58, hexc('171E3B')),
          (0.76, hexc('222B4E')), (0.90, hexc('313C66')), (1.0, hexc('475484'))]
CARN = [(0.0, hexc('170301')), (0.22, hexc('420A02')), (0.42, hexc('761804')), (0.58, hexc('A22C0A')),
        (0.73, hexc('C94614')), (0.86, hexc('E86A2A')), (0.95, hexc('F8924C')), (1.0, hexc('FFB475'))]
LAPIS = [(0.0, hexc('03061A')), (0.28, hexc('0A1448')), (0.52, hexc('14247A')), (0.74, hexc('2238A0')), (1.0, hexc('5A72C8'))]
FAI = [(0.0, hexc('03282C')), (0.30, hexc('0B5654')), (0.55, hexc('168680')), (0.78, hexc('34ADA2')), (1.0, hexc('8EE0D2'))]

# ------------------------------------------------------------------ where the collar lies (card px)
CX, CY = 450.0, 1170.0
A = np.deg2rad(106.0)                          # half the sweep: the ends rise a little above the centre on each side
R_IN = 152.0


def tq_dot(N, v):
    return N[..., 0] * v[0] + N[..., 1] * v[1] + N[..., 2] * v[2]


def tq_ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def tq_env(N):
    """The mirror direction of a surface with normal N (seen from straight above): its cosine to the key softbox, to the
    strip light, and its height (toward the dim tent overhead; toward the horizon it sees only dark cloth and room)."""
    nz = N[..., 2]
    rx, ry, rz = 2 * nz * N[..., 0], 2 * nz * N[..., 1], 2 * nz * nz - 1
    ck = rx * KEY[0] + ry * KEY[1] + rz * KEY[2]
    cf = rx * FILL[0] + ry * FILL[1] + rz * FILL[2]
    dome = tq_ss(0.05, 1.0, rz) * (0.80 + 0.20 * np.clip(-(0.6 * rx + 0.8 * ry), -1, 1))
    return ck, cf, dome


def tq_gold(N):
    """Polished yellow gold: the big softbox as a broad bright band with a hot core, deep warm darks where it sees the room."""
    dif = np.clip(tq_dot(N, KEY), 0, 1)
    ck, cf, dome = tq_env(N)
    key, core, strip = tq_ss(0.40, 0.95, ck), tq_ss(0.70, 0.98, ck), tq_ss(0.84, 0.97, cf)
    t = 0.11 + 0.18 * dome + 0.24 * key + 0.45 * core + 0.24 * strip + 0.10 * dif
    col = ramp(np.clip(t, 0, 1), GOLD22)
    return col + (tq_ss(0.93, 0.995, ck) * 0.22)[..., None]


def tq_glaze(N, alb, gloss=1.0, amb=0.10, kd=0.95):
    """Polished stone or glaze: coloured diffuse light, and white reflections of the lights (Fresnel: stronger at rims)."""
    ndl = tq_dot(N, KEY)
    wrap = np.clip((ndl + 0.30) / 1.30, 0, 1)
    ck, cf, dome = tq_env(N)
    hl, broad, strip = tq_ss(0.80, 0.975, ck), tq_ss(0.40, 0.95, ck), tq_ss(0.86, 0.97, cf)
    fres = 0.04 + 0.96 * np.clip(1 - N[..., 2], 0, 1) ** 5
    col = alb * (amb + kd * wrap)[..., None]
    refl = (16.0 * hl + 1.5 * broad + 4.0 * strip + 0.6 * dome) * fres * gloss
    return col + np.clip(refl, 0, 1.5)[..., None]


def tq_norm(nx, ny, nz):
    N = np.stack([nx, ny, nz], -1).astype(F)
    N /= np.maximum(np.linalg.norm(N, axis=-1, keepdims=True), 1e-6)
    return N


# ------------------------------------------------------------------ the pleated linen
def tq_streaks(n_rows, n_cols, seed):
    a = rng(seed).random((n_rows, n_cols)).astype(F)
    return cv2.resize(a, (WW, HH), interpolation=cv2.INTER_CUBIC)


def tq_noise1(n, period, seed):
    """Smooth 1-D noise in -0.5..0.5, one random value every `period` samples."""
    k = int(n / period) + 4
    v = rng(seed).random(k).astype(F) - 0.5
    return cv2.resize(v[None, :], (n + int(3 * period), 1), interpolation=cv2.INTER_CUBIC)[0, int(period):int(period) + n]


def tq_linen(seed, calm=(150.0, 930.0), fan=None):
    """Fine accordion pleats pressed into linen dyed a deep night indigo, running down the card and wandering a little;
    each pleat a broad face turned to the window and a narrow one in shade, so the raking light draws fine dark creases."""
    r = rng(seed)
    yy, xx = np.mgrid[0:HH, 0:WW].astype(F)
    X = (xx + 0.5) / S
    Y = (yy + 0.5) / S
    del xx, yy
    if fan:                                          # the pleats gather a little toward a point far below the card
        fx, fy = fan
        xa = fx + np.arctan2(X - fx, fy - Y) * (fy - 800.0)
    else:
        xa = X
    xm = xa + (fbm(HH, WW, 1.6, 3, seed) - 0.5) * 20.0 + (fbm(HH, WW, 6, 2, seed + 1) - 0.5) * 2.5
    del xa
    grid1 = np.arange(-120, 1040, 0.25, dtype=F)
    irr = tq_noise1(len(grid1), 60, seed + 2) * 1.1 + tq_noise1(len(grid1), 13, seed + 3) * 0.45
    ph = xm / 8.6 + np.interp(xm, grid1, irr).astype(F)
    amp = np.interp(ph, np.arange(-60, 196, dtype=F), (0.55 + 0.75 * r.random(256)).astype(F)).astype(F)
    del xm
    f = ph - np.floor(ph)
    q = 0.70
    saw = np.where(f < q, f / q, (1 - f) / (1 - q))
    del ph
    calm_k = 1 - 0.30 * tq_ss(calm[0] - 120, calm[0] + 60, Y) * (1 - tq_ss(calm[1] - 60, calm[1] + 120, Y))
    depth = amp * (0.75 + 0.5 * fbm(HH, WW, 5, 2, seed + 4)) * calm_k
    hgt = 1.10 * depth * saw
    # the pressed edge of every pleat catches a thread of light; the fold under it stays in shade
    crest = np.exp(-((f - q + 0.035) / 0.040) ** 2) * depth
    crease = np.exp(-(np.minimum(f, 1 - f) / 0.035) ** 2) * depth
    del saw, amp, calm_k, f, depth
    hgt = blur(hgt, 0.40 * S) + fbm(HH, WW, 3.0, 3, seed + 5) * 22.0         # and the cloth is not quite flat
    gy, gx = np.gradient(hgt)
    del hgt
    N = tq_norm(-gx * S, -gy * S, np.ones_like(gx))
    del gx, gy
    rel = tq_dot(N, RAKE) - RAKE[2]
    del N
    pool = np.exp(-(((X - 200) / 780) ** 2 + ((Y - 120) / 1200) ** 2))         # the window is up on the left
    spot = np.exp(-(((X - 450) / 470) ** 2 + ((Y - 1250) / 360) ** 2))         # and a spot is kept on the collar
    warp_ = tq_streaks(int(H / 16), int(W / 1.6), seed + 6)
    weft = tq_streaks(int(H / 1.6), int(W / 16), seed + 7)
    slub = np.clip((tq_streaks(int(H / 1.7), int(W / 40), seed + 8) - 0.78) * 4, 0, 1)
    threads = (warp_ + weft) * 0.5 - 0.5 + 0.45 * slub
    del warp_, weft, slub
    t = (0.15 + 0.26 * pool + 0.22 * spot + 0.80 * rel + 0.06 * threads + 0.05 * (fbm(HH, WW, 3, 3, seed + 9) - 0.5)
         + (0.035 + 0.05 * pool) * crest - 0.05 * crease)
    del rel, pool, spot, crest, crease
    img = ramp(np.clip(t, 0, 1), INDIGO)
    img *= (1 + 0.08 * threads)[..., None]
    return img.astype(F)


# ------------------------------------------------------------------ the collar
class Collar:
    """G-buffer of the collar on a window of the working canvas: colour, coverage and height (for the shadows)."""

    def __init__(self, seed, top):
        self.seed = seed
        self.y0 = int(top * S)
        h, w = HH - self.y0, WW
        yy, xx = np.mgrid[self.y0:HH, 0:WW].astype(F)
        self.X = (xx + 0.5) / S
        self.Y = (yy + 0.5) / S
        del xx, yy
        dx, dy = self.X - CX, self.Y - CY
        self.R = np.hypot(dx, dy)
        self.PHI = np.arctan2(dx, dy)          # 0 straight down, + to the right
        self.rgb = np.zeros((h, w, 3), F)
        self.a = np.zeros((h, w), F)
        self.shape = (h, w)
        # lying on pleated cloth, the rows are not quite true circles: a slow sway of the radius round the collar, the
        # same for every row, dying away at the two ends where the terminals hold it
        self.wob_phi = np.linspace(-A - 0.2, A + 0.2, 400)
        self.wob_r = tq_noise1(400, 40, seed + 3) * 3.0 * np.clip((A - np.abs(self.wob_phi)) / 0.35, 0, 1)
        # pyrite in the lapis: tiny gold flecks, one card px, each with its own tilt
        fr = rng(seed + 900)
        fl = (fr.random((h // S + 1, w // S + 1)) > 0.972).astype(F) * (0.35 + 0.65 * fr.random((h // S + 1, w // S + 1)))
        self.fleck = np.repeat(np.repeat(fl, S, 0), S, 1)[:h, :w].astype(F)
        self.mott = (fbm(h, w, 260, 3, seed + 901) - 0.5).astype(F)
        self.mott2 = (fbm(h, w, 70, 3, seed + 902) - 0.5).astype(F)

    def wob(self, phi):
        return np.interp(phi, self.wob_phi, self.wob_r).astype(F)

    def band(self, ra, rb, amax):
        return np.nonzero((self.R > ra - 1.6) & (self.R < rb + 1.6) & (np.abs(self.PHI) < amax))

    def put(self, idx, rgb, al):
        cur = self.a[idx]
        self.rgb[idx] = self.rgb[idx] * (1 - al[:, None]) + rgb * al[:, None]
        self.a[idx] = cur + al * (1 - cur)

    # ---- a row of tubular beads standing out from the centre
    def tubes(self, ra, rb, kinds, d=6.4, gap=1.4, seed=0, amax=A):
        r = rng(self.seed + seed)
        rc, L = (ra + rb) / 2, rb - ra
        n = int(round(2 * amax * rc / (d + gap)))
        slot = 2 * amax / n
        jphi = (r.random(n) - 0.5) * 0.24 * slot
        jr = (r.random(n) - 0.5) * 1.3
        dk = d * (1 + (r.random(n) - 0.5) * 0.10)
        lk = L * (1 + (r.random(n) - 0.5) * 0.07)
        tilt = (r.random(n) - 0.5) * np.deg2rad(4.0)
        tone = r.random(n)
        kind = np.array([kinds[min(i, n - 1 - i) % len(kinds)] for i in range(n)])   # symmetric about the middle
        idx = self.band(ra - 3, rb + 3, amax)
        X, Y, PHI = self.X[idx], self.Y[idx], self.PHI[idx]
        k = np.clip(np.floor((PHI + amax) / slot).astype(int), 0, n - 1)
        pc = -amax + (k + 0.5) * slot + jphi[k]
        ang = pc + tilt[k]
        rr = rc + jr[k] + self.wob(pc)
        cx, cy = CX + rr * np.sin(pc), CY + rr * np.cos(pc)
        ax, ay = np.sin(ang), np.cos(ang)
        bx, by = np.cos(ang), -np.sin(ang)
        ddx, ddy = X - cx, Y - cy
        t = ddx * ax + ddy * ay
        w = ddx * bx + ddy * by
        hd, hl = dk[k] / 2, lk[k] / 2
        rcn = 1.1
        qx, qy = np.abs(w) - (hd - rcn), np.abs(t) - (hl - rcn)
        dist = np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - rcn
        al = np.clip(0.5 - dist * S, 0, 1)
        keep = al > 0
        idx = (idx[0][keep], idx[1][keep])
        al, t, w, k = al[keep], t[keep], w[keep], k[keep]
        ax, ay, bx, by, hd, hl = ax[keep], ay[keep], bx[keep], by[keep], hd[keep], hl[keep]
        u = np.clip(w / hd, -1, 1)
        nz = np.sqrt(np.clip(1 - u * u, 0, 1))
        de = hl - np.abs(t)
        be = np.clip(1 - de / 1.7, 0, 1) * 1.05
        sg = np.sign(t)
        cb, sb = np.cos(be), np.sin(be)
        N = tq_norm(u * bx * cb + sg * ax * sb, u * by * cb + sg * ay * sb, nz * cb)
        v = t / hl
        rgb = np.zeros((len(al), 3), F)
        for kd in set(kinds):
            m = kind[k] == kd
            if m.any():
                sub = (idx[0][m], idx[1][m])
                rgb[m] = self.material(kd, N[m], u[m], v[m], tone[k[m]], sub, (bx[m], by[m]))
        # tubes packed side by side keep each other from the ambient light at their flanks (gold mirrors the room anyway)
        isg = (kind[k] == 'gold')
        ao = np.where(isg, 0.80 + 0.20 * nz ** 0.6, 0.62 + 0.38 * nz ** 0.6)
        rgb *= ao[:, None]
        self.put(idx, rgb, al)

    def material(self, kd, N, u, v, tone, sub, across=None):
        if kd == 'gold':
            return tq_gold(N)
        if kd == 'carnelian':
            # translucent: the light scattered inside glows through the thick of the bead, strongest a little away from
            # the lit flank; the rims, where it has the least stone to pass through, go deep red
            kb = KEY[0] * across[0] + KEY[1] * across[1]
            ug = -0.38 * kb / np.sqrt(kb * kb + KEY[2] ** 2)
            thick = np.sqrt(np.clip(1 - u * u, 0, 1))
            glow = np.exp(-((u - ug) / 0.62) ** 2) * thick * (0.88 + 0.12 * (1 - np.abs(v) ** 4))
            t = 0.12 + 0.10 * tone + 0.62 * glow + 0.08 * self.mott2[sub] + 0.05 * self.mott[sub]
            alb = ramp(np.clip(t, 0, 1), CARN)
            return tq_glaze(N, alb, gloss=1.0, amb=0.70, kd=0.40)
        if kd == 'lapis':
            mo = self.mott[sub] + 0.7 * self.mott2[sub]
            t = 0.52 + 0.14 * (tone - 0.5) + 0.60 * mo
            alb = ramp(np.clip(t, 0, 1), LAPIS)
            calc = np.clip((self.mott2[sub] - 0.34) * 6, 0, 1) * 0.40        # a rare wisp of pale calcite
            alb = alb * (1 - calc[:, None]) + np.array([0.55, 0.60, 0.72], F) * calc[:, None]
            col = tq_glaze(N, alb * 1.15, gloss=0.9)
            fl = self.fleck[sub]
            if fl.any():
                spark = np.clip(tq_dot(N, HALF), 0, 1) ** 8
                fc = np.array([0.92, 0.74, 0.36], F) * (0.30 + 1.9 * spark * fl)[:, None]
                on = (fl > 0)[:, None] * 0.85
                col = col * (1 - on) + fc * on
            return col
        if kd == 'faience':
            t = 0.50 + 0.14 * np.clip(1 - np.abs(v), 0, 1) - 0.14 * np.abs(v) ** 3 + 0.30 * self.mott2[sub] + 0.10 * (tone - 0.5)
            alb = ramp(np.clip(t, 0, 1), FAI)
            green = np.array([1.08, 1.04, 0.82], F)
            blue = np.array([0.86, 0.98, 1.12], F)
            hue = np.clip(tone * 1.2 - 0.1, 0, 1)
            alb = alb * (green * (1 - hue)[:, None] + blue * hue[:, None])
            pale = np.clip((self.mott[sub] - 0.30) * 5, 0, 1) * 0.30              # where the glaze ran thin
            alb = alb * (1 - pale[:, None]) + np.array([0.62, 0.80, 0.74], F) * pale[:, None]
            return tq_glaze(N, alb * 1.08, gloss=0.8)
        raise ValueError(kd)

    # ---- a row of gold granules between the rows of tubes
    def granules(self, rs, d=4.6, gap=0.55, seed=0, amax=A):
        r = rng(self.seed + seed)
        n = int(round(2 * amax * rs / (d + gap)))
        slot = 2 * amax / n
        jphi = (r.random(n) - 0.5) * 0.12 * slot
        jr = (r.random(n) - 0.5) * 0.6
        dk = d * (1 + (r.random(n) - 0.5) * 0.12)
        idx = self.band(rs - d, rs + d, amax)
        X, Y, PHI = self.X[idx], self.Y[idx], self.PHI[idx]
        k = np.clip(np.floor((PHI + amax) / slot).astype(int), 0, n - 1)
        pc = -amax + (k + 0.5) * slot + jphi[k]
        rr = rs + jr[k] + self.wob(pc)
        cx, cy = CX + rr * np.sin(pc), CY + rr * np.cos(pc)
        ddx, ddy = X - cx, Y - cy
        rad = dk[k] / 2
        dd = np.hypot(ddx, ddy)
        al = np.clip((rad - dd) * S + 0.5, 0, 1)
        keep = al > 0
        idx = (idx[0][keep], idx[1][keep])
        al, ddx, ddy, rad, dd = al[keep], ddx[keep], ddy[keep], rad[keep], dd[keep]
        rho = np.clip(dd / rad, 0, 1)
        nz = np.sqrt(np.clip(1 - rho * rho, 0, 1))
        N = tq_norm(ddx / rad, ddy / rad, nz + 0.02)
        rgb = tq_gold(N) * (0.70 + 0.30 * nz ** 0.5)[:, None]
        self.put(idx, rgb, al)

    # ---- drop pendants in gold cloisonné, hanging from the last row
    def pendants(self, r0, n, kinds, seed=0, amax=A, sc=1.0, shape=(2.0, 6.3, 31.5)):
        """kinds: (outer inlay, inner) per pendant in turn; inner is a stone (an inner drop), 'gold' (a gold drop) or
        'rib' (a gold midrib down the petal)."""
        r = rng(self.seed + seed)
        slot = 2 * amax / n
        r1, r2, hh, c1 = shape[0] * sc, shape[1] * sc, shape[2] * sc, 4.2 * sc
        Lp = c1 + hh + r2
        idx = self.band(r0 - 5, r0 + Lp + 3, amax + slot)
        X, Y, PHI = self.X[idx], self.Y[idx], self.PHI[idx]
        k = np.clip(np.round((PHI + amax) / slot - 0.5).astype(int), 0, n - 1)
        jphi = (r.random(n) - 0.5) * 0.10 * slot
        tilt = (r.random(n) - 0.5) * np.deg2rad(3.0)
        pc = -amax + (k + 0.5) * slot + jphi[k]
        ang = pc + tilt[k]
        rp = r0 + self.wob(pc)
        ox, oy = CX + rp * np.sin(pc), CY + rp * np.cos(pc)
        ax, ay = np.sin(ang), np.cos(ang)
        bx, by = np.cos(ang), -np.sin(ang)
        ddx, ddy = X - ox, Y - oy
        py = ddx * ax + ddy * ay
        px = ddx * bx + ddy * by
        sd = tq_capsule(px, py - c1, r1, r2, hh)
        sdi = tq_capsule(px, py - c1 - 0.43 * hh, 0.40 * r1, 0.48 * r2, 0.40 * hh)   # the inner cell
        inner = np.array([kinds[min(i, n - 1 - i) % len(kinds)][1] for i in range(n)])
        rib = inner[k] == 'rib'
        sdi = np.where(rib, np.maximum(np.abs(px), c1 + 0.18 * hh - py), sdi)       # the midrib, from near the top down
        bail = np.hypot(px / 3.0, (py - 0.8) / 2.2) - 1                  # the little gold tube the thread runs through
        rim = 1.15
        ph = np.clip(-sd / rim, 0, 1)
        hrim = 1.3 + 1.2 * np.sqrt(np.clip(1 - (2 * ph - 1) ** 2, 0, 1))
        inl = sd < -rim
        din = np.clip((-sd - rim) / 3.5, 0, 1)
        hin = 1.80 + 0.32 * tq_ss(0.0, 1.0, din)
        wall = np.abs(sdi) < np.where(rib, 0.60, 0.55)
        hw_ = 1.75 + 0.75 * np.sqrt(np.clip(1 - (sdi / 0.55) ** 2, 0, 1))
        dii = np.clip(-sdi / 1.6, 0, 1)
        hgt = np.where(inl, np.where(wall, np.maximum(hin, hw_), np.where((sdi < 0) & ~rib, 1.80 + 0.6 * np.sqrt(dii), hin)), hrim)
        hb = 1.2 + 1.8 * np.sqrt(np.clip(-bail, 0, 1))
        a_s = np.clip(0.5 - sd * S, 0, 1)
        a_b = np.clip(0.5 - bail * 2.2 * S, 0, 1)
        hgt = np.where(a_b > a_s, hb, hgt)
        a_ = np.maximum(a_s, a_b)
        outer = np.array([kinds[min(i, n - 1 - i) % len(kinds)][0] for i in range(n)])
        isgold = ((~inl) | wall | (a_b > a_s) | ((sdi < 0) & (inner[k] == 'gold'))).astype(F)
        ins = (sdi < 0) & ~rib
        kk = np.where(ins, inner[k], outer[k])
        dd_ = np.where(ins, dii, din)
        h, w = self.shape
        flat = idx[0] * w + idx[1]
        keep = a_ > 0
        flat, hgt, isgold, kk, dd_, a_ = flat[keep], hgt[keep], isgold[keep], kk[keep], dd_[keep], a_[keep]
        hm = np.zeros(h * w, F)
        alb = np.zeros((h * w, 3), F)
        met = np.zeros(h * w, F)
        tr = np.zeros(h * w, F)
        cov = np.zeros(h * w, F)
        for kd in ('carnelian', 'lapis', 'faience'):
            m = kk == kd
            if m.any():
                alb[flat[m]] = tq_inlay(kd, dd_[m])
                if kd == 'carnelian':
                    tr[flat[m]] = 1.0
        hm[flat] = hgt
        met[flat] = isgold
        cov[flat] = a_
        self.relief(hm.reshape(h, w), alb.reshape(h, w, 3), met.reshape(h, w), cov.reshape(h, w), tr.reshape(h, w))

    def relief(self, hm, alb, met, cov, tr=None):
        """Shade a height field of gold and inlay into the collar."""
        rows_ = np.nonzero(cov.max(1) > 0)[0]
        if not len(rows_):
            return
        ya, yb = max(0, rows_[0] - 4), min(cov.shape[0], rows_[-1] + 5)
        hm, alb, met, cov = hm[ya:yb], alb[ya:yb], met[ya:yb], cov[ya:yb]
        tr = np.zeros_like(cov) if tr is None else tr[ya:yb]
        gy, gx = np.gradient(blur(hm, 0.5 * S))
        N = tq_norm(-gx * S, -gy * S, np.ones_like(gx))
        rgb = tq_gold(N) * met[..., None] + tq_glaze(N, alb, gloss=1.0, amb=0.10 + 0.45 * tr, kd=0.95 - 0.40 * tr) * (1 - met)[..., None]
        m = cov > 0
        nz_ = np.nonzero(m)
        self.put((nz_[0] + ya, nz_[1]), rgb[m], cov[m])

    # ---- the lotus terminal plates
    def terminal(self, side, r_a, r_b, rows, seed=0):
        """side = +1 right end, -1 left end. The plate spans the rows r_a..r_b and rises beyond the end of the arc;
        rows = [(inner r, outer r, stone)] gives the little inlaid cell on its bar for every row it holds."""
        u0 = (r_b - r_a) / 2 + 3.0            # half-width across the rows
        vt = 88.0                             # how far it reaches beyond the end
        bar = 13.0                            # the bar the threads go into
        ss = 3
        sw, sh_ = int(round((2 * u0 + 8) * S)), int(round((vt + 16) * S))
        U0, V0 = u0 + 4, 5.0                   # sprite px = (u + U0, v + V0) * S
        K = S * ss

        def P(pts):
            return [((x + U0) * K, (y + V0) * K) for x, y in pts]

        def mask(fn):
            im = Image.new('L', (sw * ss, sh_ * ss), 0)
            fn(ImageDraw.Draw(im))
            im = im.resize((sw, sh_), Image.LANCZOS)
            return np.asarray(im).astype(F) / 255

        def dist_in(m):
            return cv2.distanceTransform((m > 0.5).astype(np.uint8), cv2.DIST_L2, 5).astype(F) / S

        def half_ell(du, dv, n=120):
            return [((u0 - du) * np.cos(t), bar + (vt - bar - dv) * np.sin(t)) for t in np.linspace(0, np.pi, n)]

        plate = mask(lambda d: d.polygon(P([(u0, -3.0)] + half_ell(0, 0) + [(-u0, -3.0)]), fill=255))
        field = mask(lambda d: d.polygon(P([(u0 - 4.6, bar + 1.6)] + half_ell(4.6, 4.6) + [(-(u0 - 4.6), bar + 1.6)]), fill=255))
        ys_, xs_ = np.mgrid[0:sh_, 0:sw].astype(F)
        uu, vv = (xs_ + 0.5) / S - U0, (ys_ + 0.5) / S - V0
        del xs_, ys_
        # the lotus: a fan of petals sharing gold walls, out of a calyx at the middle of the bar, buds in the notches
        cells = {kd: np.zeros((sh_, sw), F) for kd in ('lapis', 'carnelian', 'faience')}
        dts = {kd: np.zeros((sh_, sw), F) for kd in cells}
        wl = 1.25                                                   # gold wall between cells
        cb_v = bar + 1.4
        du, dv = uu, vv - cb_v
        rho = np.hypot(du, dv)
        th = np.arctan2(du, dv)                                     # 0 = straight on, beyond the end of the collar
        n_s, span = 7, np.deg2rad(84.0)
        dth = 2 * span / n_s
        i_s = np.clip(np.floor((th + span) / dth), 0, n_s - 1).astype(int)
        x = th - (-span + (i_s + 0.5) * dth)
        RI = np.array([46.0, 53.0, 58.0, 61.0, 58.0, 53.0, 46.0], F)
        Ri = RI[i_s]
        prof = Ri * (1 - 0.36 * (np.abs(x) / (dth / 2)) ** 1.35)
        r_cal = 15.5
        d_out = prof - rho
        d_side = (dth / 2 - np.abs(x)) * rho
        d_in = rho - r_cal
        upper = np.clip((vv - bar - 0.8) * S + 0.5, 0, 1)
        fan_a = np.clip(np.minimum(d_out, (span - np.abs(th)) * rho) * S + 0.5, 0, 1) * upper
        d_cell = np.minimum(np.minimum(d_out - wl, d_side - wl / 2), d_in - wl)
        cell_a = np.clip(d_cell * S + 0.5, 0, 1) * (np.abs(th) < span) * upper
        kinds_s = ['faience', 'lapis', 'carnelian', 'lapis', 'carnelian', 'lapis', 'faience']
        for j, kd in enumerate(kinds_s):
            m_ = cell_a * (i_s == j)
            cells[kd] = np.maximum(cells[kd], m_)
            dts[kd] = np.maximum(dts[kd], np.clip(d_cell, 0, None) * (m_ > 0))
        walls = np.clip(fan_a - cell_a, 0, 1)
        for j in range(1, n_s):
            tb = -span + j * dth
            rb_ = 0.64 * (RI[j - 1] + RI[j]) / 2 + 6.0
            bx_, by_ = rb_ * np.sin(tb), cb_v + rb_ * np.cos(tb)
            dd = np.hypot(uu - bx_, vv - by_)
            kd = 'carnelian' if j in (1, 6, 3, 4) else 'faience'
            om = np.clip((2.8 - dd) * S + 0.5, 0, 1)
            im_ = np.clip((1.9 - dd) * S + 0.5, 0, 1)
            cells[kd] = np.maximum(cells[kd], im_)
            dts[kd] = np.maximum(dts[kd], np.clip(1.9 - dd, 0, None) * (im_ > 0))
            walls = np.maximum(walls, np.clip(om - im_, 0, 1))
        cal_o = np.clip((r_cal - rho) * S + 0.5, 0, 1) * upper
        cal_i = np.clip((r_cal - wl - rho) * S + 0.5, 0, 1) * np.clip((vv - bar - 0.8 - wl) * S + 0.5, 0, 1)
        walls = np.maximum(walls, np.clip(cal_o - cal_i, 0, 1))
        cells['carnelian'] = np.maximum(cells['carnelian'], cal_i)
        dts['carnelian'] = np.maximum(dts['carnelian'], np.clip(np.minimum(r_cal - wl - rho, vv - bar - 0.8 - wl), 0, None) * (cal_i > 0))
        del du, dv, rho, th, i_s, x, Ri, prof, d_out, d_side, d_in, d_cell, fan_a, cell_a
        # the bar: a band of little inlaid cells, one for every row it holds
        bar_m = np.clip((np.minimum(vv - 1.6, bar - 1.4 - vv)) * S + 0.5, 0, 1) * (np.abs(uu) < u0 - 2.0)
        rm = (r_a + r_b) / 2
        for (ra_, rb_, kd) in rows:
            ua, ub = (ra_ - rm, rb_ - rm) if side > 0 else (rm - rb_, rm - ra_)
            if kd not in cells:
                continue
            cm = bar_m * np.clip((np.minimum(uu - ua - 0.8, ub - 0.8 - uu)) * S + 0.5, 0, 1)
            cells[kd] = np.maximum(cells[kd], cm)
            dts[kd] = np.maximum(dts[kd], dist_in(cm) * cm)
        # height: a gently domed, hammered plate; raised rim; cell walls; domed inlays; granules inside the rim
        rimz = np.clip(plate - field, 0, 1)
        dtr = dist_in(plate)
        dome = 1 - np.clip((uu / (u0 + 6)) ** 2 + ((vv - bar * 0.5) / (vt + 4)) ** 2, 0, 1)
        hm = plate * (1.9 + 4.0 * dome + 0.12 * (fbm(sh_, sw, 18, 3, self.seed + seed + 5) - 0.5))
        hm = hm + 1.3 * np.sqrt(np.clip(np.minimum(dtr, 4.6 - np.minimum(dtr, 4.6)) / 2.3, 0, 1)) * rimz
        ridge = np.clip(1 - np.abs(vv - bar) / 1.4, 0, 1) * (np.abs(uu) < u0 - 3)
        hm = hm + 0.9 * np.sqrt(ridge)
        hm = hm + 0.55 * walls
        alb = np.zeros((sh_, sw, 3), F)
        tr = np.zeros((sh_, sw), F)
        met = plate.copy()
        var = fbm(sh_, sw, 40, 3, self.seed + seed + 9) - 0.5
        for kd in cells:
            cm = cells[kd] * plate
            dmz = tq_ss(0.0, 1.0, np.clip(dts[kd] / 3.2, 0, 1))
            base_h = 1.9 + 4.0 * dome
            hm = hm * (1 - cm) + (base_h + 0.25 + 0.32 * dmz) * cm
            alb = alb + tq_inlay(kd, dmz, var) * cm[..., None]
            if kd == 'carnelian':
                tr = tr + cm
            met = met - cm
        met = np.clip(met, 0, 1)
        gr = np.zeros((sh_, sw), F)
        for t in np.linspace(0.035, np.pi - 0.035, 50):
            gx_, gy_ = (u0 - 7.4) * np.cos(t), bar + (vt - bar - 7.4) * np.sin(t)
            dd = np.hypot(uu - gx_, vv - gy_)
            gr = np.maximum(gr, 1.3 * np.sqrt(np.clip(1 - (dd / 1.55) ** 2, 0, 1)))
        hm = np.where(gr > 0, np.maximum(hm, 2.2 + 4.0 * dome + gr), hm)
        met = np.maximum(met, (gr > 0).astype(F))
        # a ring at the top for the tie
        dl = np.hypot(uu, (vv - vt - 3.6) * 1.0)
        loop = np.clip(1 - np.abs(dl - 3.6) / 1.5, 0, 1)
        loop_a = np.clip((1.5 - np.abs(dl - 3.6)) * S + 0.5, 0, 1) * (vv > vt - 2.0)
        hm = np.where(loop_a > 0, np.maximum(hm, 1.0 + 1.6 * np.sqrt(loop)), hm)
        cov = np.maximum(plate, loop_a)
        met = np.maximum(met, loop_a * (1 - plate))
        hm *= (cov > 0.02)
        # into the card: u along the radius at the end, v on beyond the end of the arc
        pe = side * A
        ur = np.array([np.sin(pe), np.cos(pe)])                       # radial
        vv_ = side * np.array([np.cos(pe), -np.sin(pe)])               # onward
        o = np.array([CX + rm * np.sin(pe), CY + rm * np.cos(pe)])
        uu_ = ur if side > 0 else -ur
        Mx = np.array([[uu_[0], vv_[0], (o[0] - U0 * uu_[0] - V0 * vv_[0]) * S + 0.5 * (uu_[0] + vv_[0]) - 0.5],
                       [uu_[1], vv_[1], (o[1] - U0 * uu_[1] - V0 * vv_[1]) * S - self.y0 + 0.5 * (uu_[1] + vv_[1]) - 0.5]], np.float64)
        h, w = self.shape

        def wp(a):
            return cv2.warpAffine(a.astype(F), Mx, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
        self.relief(wp(hm), np.dstack([wp(alb[..., i]) for i in range(3)]), wp(met), wp(cov), wp(tr))


def tq_inlay(kd, dome, var=0.0):
    """Colour of a polished inlay; dome = 0 at its gold wall .. 1 in the middle (carnelian glows there)."""
    if kd == 'carnelian':
        return ramp(np.clip(0.18 + 0.56 * dome + 0.10 * var, 0, 1), CARN)
    if kd == 'lapis':
        return ramp(np.clip(0.40 + 0.16 * dome + 0.30 * var, 0, 1), LAPIS)
    return ramp(np.clip(0.42 + 0.16 * dome + 0.25 * var, 0, 1), FAI)


def tq_capsule(px, py, r1, r2, h):
    """Signed distance to a drop: a circle r1 at the origin joined by tangents to a circle r2 at (0, h)."""
    px = np.abs(px)
    b = (r1 - r2) / h
    a = np.sqrt(1 - b * b)
    k = -b * px + a * py
    d1 = np.hypot(px, py) - r1
    d2 = np.hypot(px, py - h) - r2
    d3 = a * px + b * py - r1
    return np.where(k < 0, d1, np.where(k > a * h, d2, d3))


# ------------------------------------------------------------------ the design
def d_tawq(seed=211):
    img = tq_linen(seed, fan=(450.0, 3600.0))
    top = CY - 205
    col = Collar(seed + 20, top)
    rows = [  # (inner r, outer r, bead diameter, beads)  -- a row of granules runs in the 7 px between rows
        (158.0, 179.0, 5.9, ['carnelian']),
        (186.0, 208.5, 6.2, ['lapis']),
        (215.5, 238.0, 6.5, ['faience']),
        (245.0, 266.0, 6.3, ['carnelian', 'gold', 'faience', 'gold']),
        (273.0, 293.0, 6.0, ['gold']),
    ]
    for i, (ra, rb, d, kd) in enumerate(rows):
        col.tubes(ra, rb, kd, d=d, seed=10 + i)
    for i, rs in enumerate([154.8, 182.5, 212.0, 241.5, 269.5, 296.5]):
        col.granules(rs, d=4.3, seed=40 + i)
    col.pendants(300.5, 66, [('lapis', 'rib'), ('carnelian', 'rib'), ('faience', 'rib')], seed=60, amax=A - 0.035, sc=0.95, shape=(2.3, 7.8, 30.0))
    for side in (1, -1):
        col.terminal(side, R_IN - 1.0, 299.5, [(ra, rb, kd[0]) for ra, rb, _, kd in rows], seed=70 + side)
    # shadows of the collar on the linen: a tight contact shadow, the cast shadow, and the broad occlusion
    y0 = col.y0
    a = col.a
    sh1 = blur(shift(a, int(round(1.0 * S)), int(round(1.3 * S))), 0.9 * S)
    sh2 = blur(shift(a, int(round(SH_OFF[0] * 5.5 * S)), int(round(SH_OFF[1] * 5.5 * S))), 3.4 * S)
    sh3 = blur(shift(a, int(round(SH_OFF[0] * 9 * S)), int(round(SH_OFF[1] * 9 * S))), 12.0 * S)
    k = np.clip(0.50 * sh1 + 0.78 * sh2 + 0.45 * sh3, 0, 0.95)
    del sh1, sh2, sh3
    base = img[y0:] * (1 - k[..., None])
    # a little warm light thrown back onto the cloth by the gold
    bounce = blur(col.rgb.mean(-1) * a, 12.0 * S)
    base = base + (bounce * (1 - a) * 0.10)[..., None] * np.array([1.0, 0.72, 0.36], F)
    # the softbox is near: the collar is a touch brighter toward the upper left than at its lower right
    fall = 1.05 - 0.10 * tq_ss(-0.6, 1.0, ((col.X - CX) * 0.55 + (col.Y - CY) * 0.85) / 340.0)
    img[y0:] = base * (1 - a[..., None]) + col.rgb * (a * fall)[..., None]
    del fall
    # the hottest highlights on the gold bloom a little, as they do through a lens
    lum = img[y0:].max(-1)
    bloom = blur(np.clip(lum - 0.86, 0, None), 2.5 * S) * 0.9 + blur(np.clip(lum - 0.90, 0, None), 7.0 * S) * 0.6
    img[y0:] += bloom[..., None] * np.array([1.0, 0.86, 0.62], F)
    del lum, bloom
    if os.environ.get('TAWQ_RAW'):                    # debugging: keep the working-size picture too
        np.save(os.environ['TAWQ_RAW'], (np.clip(img[int(950 * S):], 0, 1) * 255).astype(np.uint8))
    out = cv2.resize(np.clip(img, 0, 1), (W, H), interpolation=cv2.INTER_AREA) if S > 1 else np.clip(img, 0, 1)
    return finish(out, 0.24, 0.008, seed + 40)
