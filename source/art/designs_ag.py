"""Invitation backgrounds, part AG: «تحت الجاكرندا», under a jacaranda in full bloom (Egyptian; wedding, engagement).

Lying on the grass of a garden street in Zamalek on a late-April morning and looking straight up into a jacaranda.
Dark, slightly twisting limbs come in from the corners and edges of the card and fork toward the middle, their bare
twigs carrying loose panicles of lilac-to-violet trumpet flowers and a few fresh, fern-fine bipinnate leaves. The
canopy is thickest round the edges and in the top corners and opens in the middle onto a soft, hazy morning sky
(warm ivory with a breath of lilac and peach), where the names go. The sun sits behind the blossoms up on the right:
the petals there glow as it shines through them and a warm haze spills into the clearing. Far clusters are small and
pale in the haze, the middle ones crisp, and a few blossoms right by the lens in the corners melt into soft bokeh;
a few fallen flowers drift in the air.

How it is drawn. Every flower is a little 3D corolla (a narrow tube that swells into a curved bell and opens into
five rounded lobes, two up and three down, with a pale throat streaked with violet) rendered once as dense points into
sprites at a few tilts and rolls, each keeping a reflected-light part and a light-through-the-petal part. The tree
grows from a few hand-placed limbs; seen from below everything converges on the zenith, so each branch keeps toward
the middle with a gentle drift, forks now and then and ends where it meets the opening. The limbs are spheres swept
along their paths in a height buffer (forks and crossings join cleanly), shaded as cylinders of bark lit from the
ground and wrapped in sky light, brighter on the side toward the sun; the twigs are antialiased lines. Panicles (a
rachis with side cymes, longest at the base) sit on the twig ends and spurs, thick toward the card's edges and thinning
to single clusters against the sky; their flowers are stamped back to front with a turn, a size and a colour jitter,
darker deep in the canopy and glowing near the sun. Leaves are drawn leaflet by leaflet. The tree is painted in depth
slabs: a far tree small, hazed toward the sky and softened; the middle sharp, at twice the card's size, its limbs
woven between the panicles at their own depth; the nearest blossoms blurred with a disc kernel. Then sky light
wrapping round the edges, a few out-of-focus sun glints, bloom round the sun, a soft shoulder, grain."""
import numpy as np
import cv2
from kit import *  # noqa: F401,F403
from kit import H, W, F, fbm, blur, grid, rng
from designs_g import sstep
from designs_w import w_disc

JC_S = 2                                    # the sharp middle of the tree is drawn at twice the card's size
JC_SUN = (640.0, 250.0)                     # the sun, hidden behind the blossoms up on the right


# ------------------------------------------------------------------ small helpers
def jc_unit(v):
    v = np.asarray(v, np.float64)
    return v / np.linalg.norm(v, axis=-1, keepdims=True)


def jc_down(a, n):
    """Area-average a square sprite plane to n x n."""
    return cv2.resize(a.astype(F), (n, n), interpolation=cv2.INTER_AREA)


# ------------------------------------------------------------------ the flower: a 3D corolla rendered into sprites
JC_LOBES = [(np.deg2rad(54), 0.155, 0.95), (np.deg2rad(126), 0.155, 0.95),        # (angle, length, reflex) two up
            (np.deg2rad(198), 0.175, 1.0), (np.deg2rad(270), 0.19, 1.05), (np.deg2rad(342), 0.175, 1.0)]   # three down


def jc_corolla(e, roll, seed, M=480, kind='open'):
    """One flower seen from below: its axis points to +x on the sprite and tilts toward the camera by e (radians;
    positive shows the mouth), turned about its own axis by roll. Rendered as dense points into an M x M canvas,
    nearest point wins. Returns per-pixel reflected colour B, light let through G, coverage A, and the place of the
    flower's base relative to the canvas centre (canvas px)."""
    r_ = rng(seed)
    kap = 0.15 + 0.07 * r_.random()           # how much the tube bends down
    L = 0.56 * M                             # tube length in canvas px
    cam = np.array([0.0, 0.0, -1.0])         # toward the camera (z runs up into the sky)
    ax = np.array([np.cos(e), 0.0, -np.sin(e)])
    up0 = np.array([0.0, -1.0, 0.0])
    side0 = np.cross(ax, up0)
    up = np.cos(roll) * up0 + np.sin(roll) * side0           # the flower's dorsal side
    side = np.cross(ax, up)
    bud = kind == 'bud'
    tube_len = 0.55 if bud else 1.0
    # tube: s along, f round; radius narrow at the base, widening into the bell; the lower side a touch fuller
    ns, nf = (120, 220) if bud else (230, 380)
    s = np.linspace(-0.05, 1.0, ns)[:, None] * np.ones((1, nf))
    f = np.linspace(0, 2 * np.pi, nf, endpoint=False)[None, :] * np.ones((ns, 1))
    if bud:
        rad = 0.085 * np.sin(np.pi * np.clip((s + 0.05) / 1.05, 0, 1) ** 0.75) ** 0.8 + 0.012
    else:
        rad = 0.040 + 0.096 * sstep(0.12, 0.62, s) + 0.022 * sstep(0.55, 1.0, s)
        rad = rad * (1 + 0.14 * np.clip(-np.sin(f), 0, 1) * sstep(0.25, 1.0, s)) * (1 + 0.04 * np.cos(2 * f))
    sl = s * tube_len

    def axis_frame(sv):
        pa = sv[..., None] * ax - kap * (sv ** 2)[..., None] * up
        tg = jc_unit(ax[None, None, :] - 2 * kap * sv[..., None] * up[None, None, :])
        upl = jc_unit(up[None, None, :] + 2 * kap * sv[..., None] * ax[None, None, :])
        return pa * L, tg, upl
    pa, tg, upl = axis_frame(sl)
    rdir = np.cos(f)[..., None] * side + np.sin(f)[..., None] * upl
    P_t = pa + (rad * L)[..., None] * rdir
    pts = [P_t]
    # colour per point: outside, inside (the throat), reflected part and light-through part
    lil = np.array([0.77, 0.66, 0.92])
    pale = np.array([0.92, 0.88, 0.96])
    if bud:
        out_col = np.array([0.56, 0.44, 0.82]) * (0.85 + 0.15 * sstep(0.1, 0.9, s))[..., None]
        in_col = out_col * 0.6
    else:
        tt = sstep(0.05, 1.0, s)[..., None]
        out_col = pale * (1 - tt) + lil * tt
        vein = np.exp(-(((f * 10 / (2 * np.pi)) % 1.0 - 0.5) / 0.07) ** 2)
        out_col = out_col * (1 - 0.07 * vein * sstep(0.3, 1.0, s))[..., None]
        # the throat: near white, violet nectar guides on its lower side, dark deep down
        guide = np.clip(np.cos(f * 13) * 1.6 - 0.6, 0, 1) * np.clip(-np.sin(f) * 1.6, 0, 1) * sstep(0.45, 0.95, s)
        in_col = np.array([0.97, 0.95, 0.98]) * (1 - 0.45 * guide)[..., None] + np.array([0.55, 0.42, 0.82]) * (0.45 * guide)[..., None]
        deep = 1 - sstep(0.05, 0.95, s) ** 1.2
        in_col = in_col * (1 - 0.7 * deep)[..., None] + np.array([0.80, 0.72, 0.90]) * (0.7 * deep)[..., None]
    # calyx: the first little bit of the tube is a small green-brown cup
    cal = (s < 0.022)[..., None]
    out_col = np.where(cal, np.array([0.55, 0.51, 0.44]), out_col)
    in_col = np.where(cal, np.array([0.42, 0.39, 0.33]), in_col)
    thin_t = np.where(s < 0.022, 0.25, 0.55 if not bud else 0.35)
    cols_o, cols_i, thin = [out_col], [in_col], [np.broadcast_to(thin_t, s.shape)]
    # the five lobes: from the mouth they flare out and curl back, rounded, with shallow sinuses between them
    if not bud:
        nt, nfl = 46, 760
        t = np.linspace(0, 1, nt)[:, None] * np.ones((1, nfl))
        fl = np.linspace(0, 2 * np.pi, nfl, endpoint=False)[None, :] * np.ones((nt, 1))
        ext = np.zeros_like(fl)
        rfx = np.zeros_like(fl)
        for ang, ln, rf in JC_LOBES:
            d = np.angle(np.exp(1j * (fl - ang)))
            u = np.clip(1 - (d / np.deg2rad(37)) ** 2, 0, 1)
            sh = ln * (1 + 0.06 * r_.normal()) * (0.20 + 0.80 * np.sqrt(u))
            take = sh > ext
            ext = np.where(take, sh, ext)
            rfx = np.where(take, rf, rfx)
        ext = ext * (1 + 0.025 * np.sin(fl * 23 + r_.random() * 6))
        b0, b1 = np.deg2rad(38), np.deg2rad(118)
        tv = np.linspace(0, 1, nt)
        beta = b0 + (b1 - b0) * tv ** 1.25
        dt = 1.0 / (nt - 1)
        Is = np.concatenate([[0.0], np.cumsum((np.sin(beta[1:]) + np.sin(beta[:-1])) / 2 * dt)])
        Ic = np.concatenate([[0.0], np.cumsum((np.cos(beta[1:]) + np.cos(beta[:-1])) / 2 * dt)])
        r1 = (0.040 + 0.118) * (1 + 0.14 * np.clip(-np.sin(fl), 0, 1)) * (1 + 0.04 * np.cos(2 * fl))
        pa1, tg1, up1 = axis_frame(np.full_like(fl, tube_len))
        rd1 = np.cos(fl)[..., None] * side + np.sin(fl)[..., None] * up1
        rho = r1 + ext * Is[:, None] * rfx
        zz = ext * Ic[:, None] * (2.0 - rfx)
        P_l = pa1 + (rho * L)[..., None] * rd1 + (zz * L)[..., None] * tg1
        pts.append(P_l)
        lob = np.array([0.71, 0.56, 0.90])
        tip = np.array([0.63, 0.48, 0.86])
        tl = sstep(0.0, 1.0, t)[..., None]
        face = lob * (1 - tl) + tip * tl
        vein = np.exp(-(((fl * 34 / (2 * np.pi)) % 1.0 - 0.5) / 0.10) ** 2) * sstep(0.1, 0.6, t)
        face = face * (1 - 0.10 * vein)[..., None]
        # pale streaks at the base of the lower lobes, running into the throat
        streak = np.clip(np.cos(fl * 13) * 1.4 - 0.25, 0, 1) * np.clip(-np.sin(fl) * 1.6, 0, 1) * (1 - sstep(0.0, 0.35, t))
        face = face * (1 - 0.5 * (1 - sstep(0.0, 0.3, t)))[..., None] + np.array([0.96, 0.94, 0.98]) * (0.5 * (1 - sstep(0.0, 0.3, t)))[..., None]
        face = face * (1 - 0.35 * streak)[..., None] + np.array([0.50, 0.36, 0.80]) * (0.35 * streak)[..., None]
        back = np.array([0.72, 0.64, 0.90]) * (1 - 0.06 * vein)[..., None] * np.ones_like(face)
        cols_o.append(back)
        cols_i.append(face)
        thin.append(np.ones_like(t))
    # normals by finite differences on each parameter grid, made to point outward
    B_all, G_all, P_all = [], [], []
    for k, P in enumerate(pts):
        du = np.gradient(P, axis=0)
        dv = np.gradient(P, axis=1)
        n = np.cross(du, dv)
        n = n / (np.linalg.norm(n, axis=-1, keepdims=True) + 1e-12)
        if k == 0:
            out_ref = rdir
        else:                                # the lobe's back: across its run (sin b along the radius, cos b along the axis)
            out_ref = np.cos(beta)[:, None, None] * rd1 - np.sin(beta)[:, None, None] * tg1
        sgn = np.sign((n * out_ref).sum(-1, keepdims=True) + 1e-9)
        n = n * sgn
        facing = (n * cam).sum(-1)
        see_out = facing > 0
        col = np.where(see_out[..., None], cols_o[k], cols_i[k])
        nf = n * np.where(see_out, 1.0, -1.0)[..., None]
        fill = np.clip((nf * jc_unit([0.25, 0.35, -1.0])).sum(-1), 0, 1)
        rim = (1 - np.abs(facing)) ** 2
        Bc = col * (0.50 + 0.50 * fill)[..., None]
        sat = np.clip(col ** 1.35 / np.maximum(col.max(-1, keepdims=True), 1e-3) ** 0.35 * np.array([1.05, 0.95, 1.0]), 0, 1)
        Gc = sat * (thin[k] * (0.75 + 0.55 * rim))[..., None]
        if k == 0 and not bud:
            # the inside of the tube is lit only through its walls
            Gc = np.where(see_out[..., None], Gc, Gc * 0.95 + 0.12)
        B_all.append(Bc.reshape(-1, 3))
        G_all.append(Gc.reshape(-1, 3))
        P_all.append(P.reshape(-1, 3))
    Pp = np.concatenate(P_all)
    Bp = np.concatenate(B_all)
    Gp = np.concatenate(G_all)
    # centre the flower: the middle of its axis at the canvas centre
    ctr = axis_frame(np.array([[0.55 * tube_len]]))[0][0, 0]
    base = axis_frame(np.array([[0.0]]))[0][0, 0]
    c0 = M / 2.0
    px = Pp[:, 0] - ctr[0] + c0
    py = Pp[:, 1] - ctr[1] + c0
    # every point covers the 2 x 2 pixels round it; all the writes go far to near, so the nearest point wins
    ix0 = np.floor(px - 0.5).astype(int)
    iy0 = np.floor(py - 0.5).astype(int)
    idx = np.concatenate([(iy0 + dy) * M + (ix0 + dx) for dy in (0, 1) for dx in (0, 1)])
    ok = np.concatenate([(ix0 + dx >= 0) & (ix0 + dx < M) & (iy0 + dy >= 0) & (iy0 + dy < M) for dy in (0, 1) for dx in (0, 1)])
    src = np.tile(np.arange(len(px)), 4)
    zz = np.tile(Pp[:, 2], 4)
    order = np.argsort(-zz[ok], kind='stable')
    idx, src = idx[ok][order], src[ok][order]
    Bc = np.zeros((M * M, 3), F)
    Gc = np.zeros((M * M, 3), F)
    Ac = np.zeros(M * M, F)
    Bc[idx] = Bp[src]
    Gc[idx] = Gp[src]
    Ac[idx] = 1.0
    Bc = Bc.reshape(M, M, 3)
    Gc = Gc.reshape(M, M, 3)
    Ac = Ac.reshape(M, M)
    return Bc, Gc, Ac, (base[0] - ctr[0], base[1] - ctr[1]), L


class JcSprites:
    """A set of flower sprites (premultiplied reflected and through-light planes plus coverage), each kept at a few
    sizes, with where its base is (for the pedicel) and its tube length, both at the largest size."""

    def __init__(self, seed, n=160):
        self.n = n
        self.items = {}
        r_ = rng(seed)
        elev = [np.deg2rad(a) for a in (78, 52, 26, 4, -24, -50)]
        rolls = [0.0, 0.9, -0.9]
        k = 0
        for ie, e in enumerate(elev):
            for ir, ro in enumerate(rolls):
                self.items[('open', ie, ir)] = self._make(e, ro + 0.2 * r_.normal(), seed + k, 'open')
                k += 1
        for ie, e in enumerate((np.deg2rad(40), np.deg2rad(5), np.deg2rad(-35))):
            self.items[('bud', ie, 0)] = self._make(e, 0.0, seed + 100 + ie, 'bud')
        self.elev = elev

    def _make(self, e, roll, seed, kind):
        M = self.n * 3
        Bc, Gc, Ac, base, L = jc_corolla(e, roll, seed, M, kind)
        n = self.n
        A = jc_down(Ac, n)
        Bp = np.dstack([jc_down(Bc[..., i] * Ac, n) for i in range(3)])
        Gp = np.dstack([jc_down(Gc[..., i] * Ac, n) for i in range(3)])
        lv = []
        pa = np.dstack([Bp, A])
        pg = np.dstack([Gp, A])
        size = n
        while size >= 12:
            lv.append((size, pa, pg))
            size //= 2
            pa = cv2.resize(pa, (size, size), interpolation=cv2.INTER_AREA)
            pg = cv2.resize(pg, (size, size), interpolation=cv2.INTER_AREA)
        return dict(levels=lv, base=(base[0] / 3.0, base[1] / 3.0), L=L / 3.0)


# ------------------------------------------------------------------ the clear middle, where the text goes
def jc_sd_safe(x, y):
    """Signed distance (card px) from the edge of the clear middle where the text goes (a rounded rectangle):
    negative inside."""
    cx, cy, hx, hy, rr = 450.0, 842.0, 345.0, 380.0, 190.0
    qx = np.abs(np.asarray(x, np.float64) - cx) - (hx - rr)
    qy = np.abs(np.asarray(y, np.float64) - cy) - (hy - rr)
    return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - rr


JC_SDF = {'mid': True}


def jc_sd(x, y):
    """Where the tree may not go. The far tree only keeps out of the clear middle; the nearer one also leaves
    the sides of the card open between the upper and the lower canopy."""
    d = jc_sd_safe(x, y)
    if JC_SDF['mid']:
        d = np.minimum(d, np.abs(np.asarray(y, np.float64) - 842.0) - 205.0)
    return d


def jc_fringe(x, y, base=16.0):
    """How far out from the kept-out region the blossoms stay here (px): bays and promontories round the edge."""
    a = np.arctan2(np.asarray(y, np.float64) - 842.0, np.asarray(x, np.float64) - 450.0)
    w = 0.5 + 0.5 * (0.55 * np.sin(2 * a + 1.3) + 0.45 * np.sin(3 * a + 0.4))
    bay = 78 * sstep(0.45, 0.95, w)
    return np.maximum(base + bay + 10 * np.sin(5 * a + 0.7) + 6 * np.sin(9 * a + 2.0), 8.0)


def jc_sunk(x, y):
    """How strongly the sun shines through the leaves here (it sits behind the blossoms up on the right)."""
    d = np.hypot(np.asarray(x, np.float64) - JC_SUN[0], np.asarray(y, np.float64) - JC_SUN[1])
    return np.exp(-(d / 190.0) ** 2) + 0.42 * np.exp(-(d / 430.0) ** 2)


def jc_dir(a):
    return np.array([np.cos(a), np.sin(a)])


# ------------------------------------------------------------------ the sky
def jc_sky(seed):
    """A hazy spring morning straight overhead: warm ivory, lilac away from the sun, peach and near-white round it."""
    X, Y = grid(H, W)
    sx, sy = JC_SUN
    d = np.hypot(X - sx, (Y - sy) * 0.92)
    t = np.clip(d / 1250.0, 0, 1)
    stops = [(0.0, 'FFFBF2'), (0.08, 'FFF1DF'), (0.22, 'FDF2E6'), (0.42, 'FBF4EE'), (0.62, 'F7EFF2'), (0.85, 'F2E8F3'), (1.0, 'EDE2F2')]
    sky = ramp(t, [(p, hexc(h)) for p, h in stops])
    hz = fbm(H, W, 3, 4, seed) - 0.5
    sky = sky * (1 + 0.012 * hz)[..., None]
    g = np.exp(-(d / 120.0) ** 2) * 0.9 + np.exp(-(d / 300.0) ** 2) * 0.25
    sky = sky + g[..., None] * np.array([0.10, 0.085, 0.06], F)
    return sky.astype(F)


# ------------------------------------------------------------------ the tree
class JcTree:
    """Branches grown from given limbs. Seen from below, everything converges on the zenith (the middle of the
    clearing): each branch keeps roughly toward it with a slow, gentle drift, forks now and then (the child going off
    to one side, the parent swinging a little the other way and thinning), and ends where it reaches the clear
    middle or leaves the card. Keeps every branch as a polyline with its radius and depth, the twig ends, and spurs
    along the thin branches."""

    def __init__(self, seed, keep=26.0, pad=60.0, pull=0.004, vary=30.0, bays=False):
        self.r = rng(seed)
        self.segs, self.tips, self.spurs = [], [], []
        self.keep, self.pad, self.pull, self.vary, self.bays = keep, pad, pull, vary, bays

    def grow(self, p, th, r, z, budget, dz, fork=(60, 115), spread=(0.32, 0.72), rmin=0.7, wig=0.0025, gen=0,
             kids=(0.35, 0.65), spur=(38, 75), spur_r=2.3):
        R = self.r
        p = np.array(p, np.float64)
        pts, rads, zs = [p.copy()], [r], [z]
        nxt = R.uniform(*fork) * (0.55 + 0.45 * min(1.0, r / 5.0))
        run, side, om = 0.0, (1 if R.random() < 0.5 else -1), 0.0
        spur_at = R.uniform(*spur) * 0.6
        stop = self.keep + R.uniform(0, self.vary)
        bays = self.bays and not (gen >= 2 and R.random() < 0.2)          # a few twigs reach in further
        while budget > 0 and r > rmin:
            step = float(np.clip(r * 0.8, 1.2, 4.0))
            om = 0.96 * om + R.normal(0, wig) * step / (1 + r / 9.0)
            tgt = np.arctan2(842.0 - p[1], 450.0 - p[0])
            th = th + om + self.pull * step * np.angle(np.exp(1j * (tgt - th)))
            q = p + step * jc_dir(th)
            near = stop + (float(jc_fringe(q[0], q[1], 0.0)) * 1.4 if bays else 0.0)
            if jc_sd(q[0], q[1]) < near or not (-self.pad < q[0] < W + self.pad and -self.pad < q[1] < H + self.pad):
                break
            p = q
            r *= 1 - step / 760.0
            z += dz * step
            budget -= step
            run += step
            pts.append(p.copy())
            rads.append(r)
            zs.append(z)
            if run > nxt and budget > 25:
                ang = R.uniform(*spread) * side
                rc = r * R.uniform(0.52, 0.8)
                self.grow(p, th + ang, rc, z, budget * R.uniform(*kids), dz, fork, spread, rmin, wig, gen + 1, kids, spur, spur_r)
                th -= ang * R.uniform(0.2, 0.5)
                r = float(np.sqrt(max(r * r - 0.55 * rc * rc, (0.62 * r) ** 2)))
                side = -side
                run = 0.0
                nxt = R.uniform(*fork) * (0.55 + 0.45 * min(1.0, r / 5.0))
            spur_at -= step
            if spur_at <= 0:
                if r < spur_r:
                    self.spurs.append((p[0], p[1], th + R.choice([-1, 1]) * R.uniform(0.5, 1.2), z, r))
                spur_at = R.uniform(*spur)
        if len(pts) > 1:
            self.segs.append((np.array(pts, F), np.array(rads, F), np.array(zs, F), gen))
            self.tips.append((p[0], p[1], th, z, gen, r))


# ------------------------------------------------------------------ panicles and leaves (geometry only)
JC_ELEV_P = np.array([0.08, 0.17, 0.27, 0.25, 0.15, 0.08])


def jc_panicle(p0, th, fs, R, fringe=16.0, fore=None):
    """A loose panicle from a twig end: a curved rachis with side cymes (longest near its base), each ending in a few
    flowers on short pedicels, buds at the top. Turned away from the clear middle if it would reach in; flowers
    that still would are left off. Returns lines [(pts, width, tone)] and flowers [x, y, angle, size, key, order]."""
    p0 = np.asarray(p0, np.float64)
    fore = R.uniform(0.5, 1.0) if fore is None else fore
    Lp = fs * R.uniform(3.2, 5.4) * fore
    best, best_m = th, -1e9
    for da in (0.0, 0.45, -0.45, 0.9, -0.9, 1.4, -1.4, 2.0, -2.0, np.pi):
        e = p0 + Lp * jc_dir(th + da)
        m = float(jc_sd(e[0], e[1]) - jc_fringe(e[0], e[1], fringe))
        if m > 0.3 * fs:
            best = th + da
            break
        if m > best_m:
            best, best_m = th + da, m
    th = best
    bend = R.normal(0, 0.35)
    k = 14
    angs = th + bend * np.linspace(0, 1, k)
    rach = [p0]
    for i in range(1, k):
        rach.append(rach[-1] + Lp / (k - 1) * jc_dir(angs[i]))
    rach = np.array(rach)
    lines = [(rach, 0.06 * fs, 0.85)]
    fl = []
    n = max(4, int(round(Lp / (0.36 * fs))))
    side = 1 if R.random() < 0.5 else -1
    for i in range(n):
        u = (i + R.uniform(0.25, 0.75)) / n
        j = min(int(u * (k - 1)), k - 2)
        f_ = u * (k - 1) - j
        q = rach[j] * (1 - f_) + rach[j + 1] * f_
        sp = R.uniform(0.55, 1.25) if fore > 0.72 else R.uniform(0.45, 2.5)
        a = angs[j] + side * sp
        side = -side
        lc = fs * (0.22 + 1.0 * (1 - u) ** 1.1) * R.uniform(0.7, 1.15) * (0.55 + 0.45 * fore)
        qc = q + lc * jc_dir(a)
        mid = (q + qc) / 2 + R.normal(0, 0.08 * lc) * jc_dir(a + np.pi / 2)
        lines.append((np.array([q, mid, qc]), 0.04 * fs, 0.9))
        nfl = int(R.integers(2, 5)) if u < 0.75 else int(R.integers(1, 3))
        for _ in range(nfl):
            b = a + R.normal(0, 0.8)
            q0 = qc - fs * R.uniform(0.0, 0.12) * jc_dir(a)          # pedicels leave the peduncle at slightly different points
            pb = q0 + fs * R.uniform(0.12, 0.34) * jc_dir(b)
            lines.append((np.array([q0, pb]), 0.026 * fs, 1.0))
            if u > 0.8 and R.random() < 0.45:
                fl.append([pb[0], pb[1], b, fs * R.uniform(0.42, 0.55), ('bud', int(R.integers(0, 3)), 0), R.normal(0, 1.0) - 2])
            else:
                ie = int(R.choice(6, p=JC_ELEV_P))
                fl.append([pb[0], pb[1], b, fs * R.uniform(0.86, 1.14), ('open', ie, int(R.integers(0, 3))), -ie + R.normal(0, 1.3)])
    tip = rach[-1]
    for _ in range(int(R.integers(2, 5))):
        b = angs[-1] + R.normal(0, 0.7)
        pb = tip + fs * R.uniform(0.04, 0.28) * jc_dir(b)
        fl.append([pb[0], pb[1], b, fs * R.uniform(0.38, 0.52), ('bud', int(R.integers(0, 3)), 0), R.normal(0, 1.0) - 1])
    keep = []
    for f in fl:
        cx = f[0] + 0.5 * f[3] * np.cos(f[2])
        cy = f[1] + 0.5 * f[3] * np.sin(f[2])
        if jc_sd(cx, cy) - jc_fringe(cx, cy, fringe) > 0.4 * f[3]:
            keep.append(f)
    keep.sort(key=lambda f: f[5])
    return lines, keep


def jc_leaf(p0, th, Ll, R):
    """A bipinnate leaf (fern-fine): a rachis, opposite pinnae longest in the middle, each set with pairs of tiny
    oblong leaflets and one at its end; the leaf's plane tilted, so it shows foreshortened across. Returns lines
    [(pts, width)] and leaflets (cx, cy, length, width, angle), in card px."""
    tilt = R.uniform(0.45, 1.0)
    bend = R.normal(0, 0.25)
    ca, sa = np.cos(th), np.sin(th)

    def place(u, v):                         # leaf frame (u along the rachis, v across) -> card
        v = v * tilt
        return np.stack([p0[0] + u * ca - v * sa, p0[1] + u * sa + v * ca], -1)

    def rach_at(t):
        a = bend * t
        return Ll * t, Ll * 0.25 * bend * t * t, a
    ts = np.linspace(0, 1, 16)
    ru = np.array([rach_at(t)[0] for t in ts])
    rv = np.array([rach_at(t)[1] for t in ts])
    lines = [(place(ru, rv), 0.012 * Ll + 0.5)]
    leaflets = []
    n_p = int(R.integers(8, 12))
    ll0 = 0.030 * Ll
    for i in range(n_p):
        t = 0.10 + 0.90 * i / (n_p - 1)
        u0, v0, a0 = rach_at(t)
        lp = Ll * 0.23 * np.sin(np.pi * (0.12 + 0.80 * t)) ** 0.75 * R.uniform(0.88, 1.08)
        for sg in (-1, 1):
            pa = a0 + sg * R.uniform(1.0, 1.25)
            cv = R.normal(0, 0.12)
            ps = np.linspace(0, 1, 6)
            pu = u0 + lp * ps * np.cos(pa + cv * ps)
            pv = v0 + lp * ps * np.sin(pa + cv * ps)
            lines.append((place(pu, pv), 0.006 * Ll + 0.35))
            nl = max(3, int(lp / (0.62 * ll0)))
            for kk in range(nl):
                q = (kk + 0.8) / (nl + 0.3)
                cu = u0 + lp * q * np.cos(pa + cv * q)
                cvv = v0 + lp * q * np.sin(pa + cv * q)
                d_ = pa + cv * q
                ll = ll0 * (1 - 0.45 * q ** 2) * R.uniform(0.9, 1.1)
                for s2 in (-1, 1):
                    la = d_ + s2 * 1.18
                    leaflets.append((cu + 0.55 * ll * np.cos(la), cvv + 0.55 * ll * np.sin(la), ll, 0.28 * ll, la))
            leaflets.append((pu[-1] + 0.5 * ll0 * 0.6 * np.cos(pa), pv[-1] + 0.5 * ll0 * 0.6 * np.sin(pa), ll0 * 0.6, 0.28 * ll0 * 0.6, pa))
    out = []
    for cu, cvv, ll, lw, la in leaflets:        # to card: centre, and the long axis through the tilt
        c = place(np.array(cu), np.array(cvv))
        if jc_sd(c[0], c[1]) < jc_fringe(c[0], c[1]) + 4:
            continue
        e = place(np.array(cu + 0.5 * ll * np.cos(la)), np.array(cvv + 0.5 * ll * np.sin(la)))
        d = e - c
        L2 = float(np.hypot(*d)) * 2
        out.append((float(c[0]), float(c[1]), max(L2, 0.6), lw * (0.55 + 0.45 * tilt), float(np.arctan2(d[1], d[0]))))
    lines = [(p_, w_) for p_, w_ in lines if (jc_sd(p_[:, 0], p_[:, 1]) > jc_fringe(p_[:, 0], p_[:, 1]) + 4).all()]
    return lines, out


# ------------------------------------------------------------------ the canvas the tree is painted on
class JcLayer:
    """A premultiplied colour layer with coverage at s times the card's size, painted back to front."""

    def __init__(self, s):
        self.s = s
        self.h, self.w = H * s, W * s
        self.rgb = np.zeros((self.h, self.w, 3), F)
        self.a = np.zeros((self.h, self.w), F)

    def over(self, x0, y0, prem, a):
        sl = (slice(y0, y0 + a.shape[0]), slice(x0, x0 + a.shape[1]))
        self.rgb[sl] = self.rgb[sl] * (1 - a[..., None]) + prem
        self.a[sl] = self.a[sl] + a * (1 - self.a[sl])

    def flower(self, spr, key, x, y, ang, size, kb, kg, tint=None, haze=0.0, hcol=None):
        """Stamp a flower whose base is at (x, y) card px, pointing along ang, tube length size card px."""
        it = spr.items[key]
        s = self.s
        Lt = size * s
        lv = it['levels']
        n0 = lv[0][0]
        lev = lv[0]
        for cand in lv:
            if it['L'] * cand[0] / n0 >= Lt * 0.95:
                lev = cand
        n, pa, pg = lev
        sc = Lt / (it['L'] * n / n0)
        bx, by = it['base'][0] * n / n0, it['base'][1] * n / n0
        ca, sa = np.cos(ang) * sc, np.sin(ang) * sc
        X, Y = x * s, y * s
        cx = X - (ca * bx - sa * by)
        cy = Y - (sa * bx + ca * by)
        half = 0.72 * n * sc + 2
        xa, ya = max(0, int(cx - half)), max(0, int(cy - half))
        xb, yb = min(self.w, int(cx + half) + 1), min(self.h, int(cy + half) + 1)
        if xb <= xa + 1 or yb <= ya + 1:
            return
        c0 = n / 2.0
        Mx = np.array([[ca, -sa, cx - xa - ca * c0 + sa * c0], [sa, ca, cy - ya - sa * c0 - ca * c0]], np.float32)
        A4 = cv2.warpAffine(pa, Mx, (xb - xa, yb - ya), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
        G4 = cv2.warpAffine(pg, Mx, (xb - xa, yb - ya), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
        a = np.clip(A4[..., 3], 0, 1)
        c = A4[..., :3] * kb + G4[..., :3] * kg
        if tint is not None:
            c = c * np.asarray(tint, F)
        if haze > 0:
            c = c * (1 - haze) + np.asarray(hcol, F)[None, None, :] * (a * haze)[..., None]
        self.over(xa, ya, c.astype(F), a)

    def _patch(self, P, pad):
        x0, y0 = int(np.floor(P[:, 0].min() - pad)), int(np.floor(P[:, 1].min() - pad))
        x1, y1 = int(np.ceil(P[:, 0].max() + pad)) + 1, int(np.ceil(P[:, 1].max() + pad)) + 1
        return x0, y0, x1, y1

    def _put_mask(self, m, x0, y0, col, alpha=1.0):
        h_, w_ = m.shape
        xa, ya, xb, yb = max(0, x0), max(0, y0), min(self.w, x0 + w_), min(self.h, y0 + h_)
        if xb <= xa or yb <= ya:
            return
        a = m[ya - y0:yb - y0, xa - x0:xb - x0].astype(F) * (alpha / 255.0)
        prem = (a[..., None] * np.asarray(col, F)[None, None, :]) if np.ndim(col) == 1 else col[ya - y0:yb - y0, xa - x0:xb - x0] * a[..., None]
        self.over(xa, ya, prem.astype(F), a)

    def polyline(self, pts, width, col, alpha=1.0):
        s = self.s
        P = np.asarray(pts, np.float64) * s
        w = width * s
        t = max(1, int(round(w)))
        k = alpha * (min(1.0, w / t))
        x0, y0, x1, y1 = self._patch(P, t + 2)
        if x1 < 0 or y1 < 0 or x0 > self.w or y0 > self.h:
            return
        m = np.zeros((y1 - y0, x1 - x0), np.uint8)
        q = np.round((P - [x0, y0]) * 16).astype(np.int32)
        cv2.polylines(m, [q], False, 255, t, cv2.LINE_AA, 4)
        self._put_mask(m, x0, y0, col, k)

    def leaf(self, lines, leaflets, base, glow, kb, kg, haze=0.0, hcol=None, seed=0):
        s = self.s
        P = np.array([[c[0], c[1]] for c in leaflets] + [p for ln in lines for p in ln[0]], np.float64) * s
        x0, y0, x1, y1 = self._patch(P, 12 * s)
        if x1 < 0 or y1 < 0 or x0 > self.w or y0 > self.h:
            return
        m = np.zeros((y1 - y0, x1 - x0), np.uint8)
        tone = np.zeros((y1 - y0, x1 - x0), np.uint8)
        r_ = rng(seed)
        for cx, cy, ll, lw, la in leaflets:
            c = (int(round((cx * s - x0) * 16)), int(round((cy * s - y0) * 16)))
            ax = (max(1, int(round(ll * s * 8))), max(1, int(round(lw * s * 8))))
            cv2.ellipse(m, c, ax, float(np.degrees(la)), 0, 360, 255, -1, cv2.LINE_AA, 4)
            cv2.ellipse(tone, c, ax, float(np.degrees(la)), 0, 360, int(150 + 105 * r_.random()), -1, cv2.LINE_AA, 4)
        for pts, w in lines:
            q = np.round((np.asarray(pts) * s - [x0, y0]) * 16).astype(np.int32)
            cv2.polylines(m, [q], False, 255, max(1, int(round(w * s))), cv2.LINE_AA, 4)
            cv2.polylines(tone, [q], False, 110, max(1, int(round(w * s))), cv2.LINE_AA, 4)
        a = m.astype(F) / 255.0
        tv = tone.astype(F) / np.maximum(m.astype(F), 1.0)
        col = (np.asarray(base, F)[None, None, :] * (kb * (0.75 + 0.35 * tv))[..., None] + np.asarray(glow, F)[None, None, :] * (kg * tv)[..., None])
        if haze > 0:
            col = col * (1 - haze) + np.asarray(hcol, F)[None, None, :] * haze
        xa, ya, xb, yb = max(0, x0), max(0, y0), min(self.w, x1), min(self.h, y1)
        if xb <= xa or yb <= ya:
            return
        sl = (slice(ya - y0, yb - y0), slice(xa - x0, xb - x0))
        self.over(xa, ya, (col[sl] * a[sl][..., None]).astype(F), a[sl])

    def down(self):
        """The layer at the card's size."""
        if self.s == 1:
            return self.rgb, self.a
        return cv2.resize(self.rgb, (W, H), interpolation=cv2.INTER_AREA), cv2.resize(self.a, (W, H), interpolation=cv2.INTER_AREA)


# ------------------------------------------------------------------ branches: swept spheres shaded as bark
JC_BARK = np.array([0.235, 0.200, 0.188], F)          # #3B3330
JC_TWIG = np.array([0.25, 0.21, 0.20], F)
JC_STALK = np.array([0.42, 0.35, 0.40], F)


def jc_bark(seed):
    """A strip of bark to wrap round the branches (64 round x 1024 along): fissures running along, a scaly mottle."""
    a = cv2.resize(fbm(64, 128, 9, 3, seed), (1024, 64), interpolation=cv2.INTER_CUBIC)
    fis = np.exp(-((a - 0.5) / 0.04) ** 2)
    mot = fbm(64, 1024, 60, 3, seed + 1)
    return np.clip(0.96 + 0.22 * (mot - 0.5) - 0.18 * fis, 0.5, 1.2).astype(F)


def jc_split_runs(seg, zlo, zhi):
    """The parts of a branch whose depth falls in [zlo, zhi), each with a point of overlap at both ends."""
    pts, rads, zs, gen = seg
    sel = (zs >= zlo) & (zs < zhi)
    if not sel.any():
        return []
    idx = np.where(sel)[0]
    out = []
    for run in np.split(idx, np.where(np.diff(idx) != 1)[0] + 1):
        i0, i1 = max(0, run[0] - 1), min(len(pts), run[-1] + 2)
        if i1 - i0 >= 2:
            out.append((pts[i0:i1].astype(np.float64), rads[i0:i1].astype(np.float64), zs[i0:i1].astype(np.float64)))
    return out


def jc_limbs(layer, segs, zlo, zhi, bark, haze_of_z, seed):
    """Branches between depths zlo and zhi. Where they are thicker than about two pixels: a sphere swept along
    each (the nearest surface wins, so forks and crossings join cleanly), shaded as bark: a soft fill from the
    ground below, sky light wrapping round the edges, a bright edge on the side toward the sun, the bark strip
    wrapped round the cylinder. Thinner twigs become antialiased lines."""
    s = layer.s
    h, w = layer.h, layer.w
    Hb = np.full((h, w), -1e9, F)
    TX = np.zeros((h, w), F)
    TY = np.zeros((h, w), F)
    SU = np.zeros((h, w), F)
    SV = np.zeros((h, w), F)
    ZZ = np.zeros((h, w), F)
    CV = np.zeros((h, w), F)
    bb = [w, h, 0, 0]
    thin = []
    arc_base = 0.0
    for seg in segs:
        for P, Rr, Z in jc_split_runs(seg, zlo, zhi):
            thick = Rr * s >= 1.7
            if not thick.all():
                k = int(np.argmin(thick)) if thick.any() else 0
                if len(P) - k >= 2:
                    thin.append((P[max(0, k - 1):], Rr[max(0, k - 1):], Z[max(0, k - 1):]))
                P, Rr, Z = P[:k + 1], Rr[:k + 1], Z[:k + 1]
                if len(P) < 2:
                    continue
            cum = np.concatenate([[0.0], np.cumsum(np.hypot(*np.diff(P, axis=0).T))])
            Lt = cum[-1]
            sv, t = [], 0.0
            while t <= Lt:
                sv.append(t)
                t += max(0.45, np.interp(t, cum, Rr) * s / 2.6) / s
            sv = np.array(sv)
            xs, ys = np.interp(sv, cum, P[:, 0]) * s, np.interp(sv, cum, P[:, 1]) * s
            rs, zz = np.interp(sv, cum, Rr) * s, np.interp(sv, cum, Z)
            tx, ty = np.gradient(xs), np.gradient(ys)
            tn = np.hypot(tx, ty) + 1e-9
            tx, ty = tx / tn, ty / tn
            arc_base += 977.0
            zrun = float(Z[0])
            for i in range(len(sv)):
                cx, cy, R_ = xs[i], ys[i], rs[i]
                x0, y0 = max(0, int(cx - R_ - 1)), max(0, int(cy - R_ - 1))
                x1, y1 = min(w, int(cx + R_ + 2)), min(h, int(cy + R_ + 2))
                if x1 <= x0 or y1 <= y0:
                    continue
                dx = (np.arange(x0, x1, dtype=F) + 0.5 - cx)[None, :]
                dy = (np.arange(y0, y1, dtype=F) + 0.5 - cy)[:, None]
                d2 = dx * dx + dy * dy
                cov = np.clip(R_ + 0.5 - np.sqrt(d2), 0, 1)
                hg = -zrun * 4000.0 + np.sqrt(np.clip(R_ * R_ - d2, 0, None))
                sub = Hb[y0:y1, x0:x1]
                win = (hg > sub) & (cov > 0)
                if not win.any():
                    continue
                sub[win] = hg[win]
                TX[y0:y1, x0:x1][win] = tx[i]
                TY[y0:y1, x0:x1][win] = ty[i]
                SU[y0:y1, x0:x1][win] = ((dx * -ty[i] + dy * tx[i]) / R_)[win]
                SV[y0:y1, x0:x1][win] = (arc_base + sv[i] * s + dx * tx[i] + dy * ty[i])[win]
                ZZ[y0:y1, x0:x1][win] = zz[i]
                CV[y0:y1, x0:x1] = np.maximum(CV[y0:y1, x0:x1], cov)
                bb = [min(bb[0], x0), min(bb[1], y0), max(bb[2], x1), max(bb[3], y1)]
    if bb[2] > bb[0]:
        x0, y0, x1, y1 = bb
        lich_all = sstep(0.58, 0.72, fbm(y1 - y0, x1 - x0, max(4, (x1 - x0) // 60), 3, seed))
        sky_c = np.array([0.98, 0.95, 0.93], F)
        for ya in range(y0, y1, 256):                  # in strips, to keep the memory down
            yb = min(y1, ya + 256)
            sl = (slice(ya, yb), slice(x0, x1))
            cv = CV[sl]
            if not cv.any():
                continue
            su, sv, zz = np.clip(SU[sl], -1, 1), SV[sl], ZZ[sl]
            nx, ny = -su * TY[sl], su * TX[sl]           # a cylinder: the normal turns only across the branch
            nz = np.sqrt(np.clip(1 - su * su, 0, 1))
            X = (np.arange(x0, x1, dtype=F)[None, :] + 0.5) / s
            Y = (np.arange(ya, yb, dtype=F)[:, None] + 0.5) / s
            sdx, sdy = JC_SUN[0] - X, JC_SUN[1] - Y
            sn = np.hypot(sdx, sdy) + 1e-6
            sunward = np.clip((nx * sdx + ny * sdy) / sn, 0, 1)
            sk = np.clip(jc_sunk(X, Y), 0, 1.3).astype(F)
            rim = (1 - nz) ** 1.6
            fill = 0.45 + 0.55 * nz ** 0.8
            mu = ((np.arcsin(su) / (np.pi / 2) + 1) * 0.5 * 63).astype(F)
            mv = np.mod(sv * (0.55 / s), 1024).astype(F)
            tex = cv2.remap(bark, mv, mu, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
            lich = lich_all[ya - y0:yb - y0]
            alb = JC_BARK[None, None, :] * (1 - 0.35 * lich)[..., None] + np.array([0.43, 0.41, 0.39], F)[None, None, :] * (0.35 * lich)[..., None]
            col = alb * (tex * fill)[..., None]
            col = col + sky_c[None, None, :] * (0.20 * rim + 0.95 * (sunward ** 1.4) * rim ** 0.6 * sk)[..., None]
            hz = haze_of_z(zz)
            col = col * (1 - hz)[..., None] + sky_c[None, None, :] * hz[..., None]
            layer.over(x0, ya, (col * cv[..., None]).astype(F), cv.astype(F))
    del Hb, TX, TY, SU, SV, ZZ, CV
    for P, Rr, Z in thin:
        # in pieces, so the width can fall along the twig
        n = len(P)
        for a0 in range(0, n - 1, 6):
            a1 = min(n, a0 + 7)
            rr = float(Rr[a0:a1].mean())
            hz = float(haze_of_z(np.array([Z[a0]]))[0])
            col = JC_TWIG * (1 - hz) + np.array([0.98, 0.95, 0.93], F) * hz
            layer.polyline(P[a0:a1], max(0.5, 2 * rr), col)


# ------------------------------------------------------------------ the scene
JC_LEAVES = 24                              # in full bloom the tree has only a few new leaves
JC_LIMBS = [  # start (card px), heading (deg, y down), radius, length budget, depth at the start
    ((-30, 60), 38, 13.0, 980, 0.30),        # top-left corner, toward the middle
    ((935, 175), 150, 10.5, 900, 0.32),      # top right
    ((585, -30), 102, 7.0, 640, 0.40),       # down from the top edge
    ((-30, 360), 18, 5.0, 560, 0.40),        # in from the left edge, under the first
    ((-45, 1595), -46, 15.5, 1000, 0.30),    # bottom-left corner, the nearest limb
    ((945, 1545), -138, 11.5, 900, 0.32),    # bottom right
    ((420, 1630), -84, 6.0, 560, 0.40),      # up from the bottom edge
    ((930, 1300), -170, 4.6, 480, 0.42),     # in from the right edge, over the bottom-right limb
]
JC_FAR_LIMBS = [
    ((-20, 330), 8, 3.4, 760), ((920, 430), 176, 3.0, 700), ((300, -20), 72, 3.0, 640), ((720, -20), 106, 3.0, 640),
    ((-20, 1330), -22, 3.4, 700), ((920, 1290), -158, 3.4, 700), ((330, 1620), -78, 3.0, 560), ((640, 1620), -104, 3.0, 560),
    ((-20, 800), -14, 2.2, 360), ((920, 760), 168, 2.0, 300), ((90, -20), 60, 2.6, 520), ((860, 1620), -120, 2.6, 520),
]
JC_NEAR = [  # big blossoms by the lens: base, heading (deg), flower size, blur radius
    ((-25, 1625), -52, 82, 13.0), ((925, 1630), -128, 76, 12.0), ((-30, 25), 32, 66, 11.0), ((935, -20), 148, 60, 10.0),
]
JC_FLOAT = [  # loose flowers in the air: x, y, heading, size, blur
    (138, 520, 0.7, 34, 0.9), (812, 600, 2.3, 30, 0.7), (96, 700, -0.9, 27, 0.6), (842, 935, 1.8, 36, 1.4),
    (88, 1110, 0.3, 32, 1.1), (790, 1235, -2.5, 38, 1.8),
]


def jc_haze_mid(z):
    return (0.16 * sstep(0.42, 0.80, np.asarray(z, np.float64))).astype(F)


def jc_density(flowers, cell=8):
    """How deep in the canopy each place is: flowers counted on a coarse grid, smoothed, 0 (open) .. 1 (dense)."""
    acc = np.zeros((H // cell + 1, W // cell + 1), F)
    for x, y, a, sz in flowers:
        ix, iy = int(np.clip(x / cell, 0, W // cell)), int(np.clip(y / cell, 0, H // cell))
        acc[iy, ix] += sz / 30.0
    acc = blur(acc, 3.2)
    ref = float(np.percentile(acc[acc > 1e-3], 88)) if (acc > 1e-3).any() else 1.0
    return np.clip(acc / max(ref, 1e-6), 0, 1.3), cell


def jc_paint_panicle(layer, spr, lines, fl, kb0, kg0, dens, cell, sky, R, haze=0.0, stalk=JC_STALK):
    """Stalks first, then the flowers back to front, each lit by where it is: darker deep in the canopy and at the back
    of its own cluster, glowing where the sun is behind it."""
    for pts, wd, tone in lines:
        hc = sky[int(np.clip(pts[0][1], 0, H - 1)), int(np.clip(pts[0][0], 0, W - 1))]
        layer.polyline(pts, wd * 0.85, stalk * tone * (1 - haze) + hc * haze, 1.0 if tone < 0.88 else 0.8 if tone < 0.95 else 0.6)
    n = len(fl)
    for i, (x, y, a, sz, key, order) in enumerate(fl):
        dn = float(dens[int(np.clip(y / cell, 0, dens.shape[0] - 1)), int(np.clip(x / cell, 0, dens.shape[1] - 1))])
        # deep in the canopy (thick overhead, far from the opening) the light comes through more layers of petals
        dn = min(1.0, 0.6 * min(dn, 1.0) + 0.55 * float(sstep(60, 420, jc_sd_safe(x, y))))
        sk = float(jc_sunk(x, y))
        back = 0.80 + 0.20 * (i + 1) / max(n, 1)
        kb = kb0 * (1 - 0.36 * dn) * back * R.uniform(0.9, 1.08)
        kg = kg0 * (0.44 + 0.95 * sk) * (1 - 0.50 * dn) * back * R.uniform(0.85, 1.15)
        tn = R.normal(0, 1)
        tint = (1 + 0.05 * tn, 1 + 0.015 * R.normal(), 1 - 0.035 * tn)
        hc = sky[int(np.clip(y, 0, H - 1)), int(np.clip(x, 0, W - 1))]
        layer.flower(spr, key, x, y, a, sz, kb, kg, tint, haze, hc)


def jc_tone(img):
    """A soft shoulder near white so the light through the petals and round the sun rolls off instead of clipping."""
    k = 0.95
    hi = k + (1 - k) * (1 - np.exp(-(np.maximum(img, k) - k) / (1 - k)))
    return np.where(img > k, hi, img).astype(F)


JC_LOG = False


def jc_log(*a):
    if JC_LOG:
        import time
        print('%7.1f s' % (time.time() - JC_T0[0]), *a, flush=True)


JC_T0 = [0.0]


def d_jacaranda(seed=185, S=JC_S):
    import time
    JC_T0[0] = time.time()
    Rf, Rm, Rs, Rn, Rg = (rng(seed + k) for k in (21, 22, 23, 24, 25))    # far, middle, shading, near, glints
    sky = jc_sky(seed)
    spr = JcSprites(seed + 1, n=160)
    bark = jc_bark(seed + 2)
    # ---- the far tree: thin limbs from every side, small hazy panicles
    JC_SDF['mid'] = False
    far = JcTree(seed + 3, keep=30.0)
    for (x, y), deg, r0, budget in JC_FAR_LIMBS:
        far.grow((x, y), np.deg2rad(deg), r0, 0.80, budget, 0.14 / budget, fork=(30, 60), spread=(0.4, 0.9), rmin=0.5,
                 spur=(14, 30), spur_r=3.0, wig=0.004)
    fl_far = []
    for x, y, th, z, gen, r in far.tips + [(sx_, sy_, th_, z_, 9, r_) for sx_, sy_, th_, z_, r_ in far.spurs if Rf.random() < 0.45]:
        fl_far.append(jc_panicle((x, y), th + Rf.normal(0, 0.6), Rf.uniform(12.5, 16.5), Rf, fringe=10.0))
    farL = JcLayer(1)
    for seg in far.segs:
        P, Rr, Z, g = seg
        for a0 in range(0, len(P) - 1, 8):
            a1 = min(len(P), a0 + 9)
            farL.polyline(P[a0:a1], max(0.5, 2 * float(Rr[a0:a1].mean())), JC_TWIG * 0.42 + np.array([0.88, 0.83, 0.93], F) * 0.58, 0.8)
    dens_f, cell = jc_density([(f[0], f[1], f[2], f[3]) for _, fl in fl_far for f in fl])
    for lines, fl in fl_far:
        jc_paint_panicle(farL, spr, lines, fl, 0.80, 0.95, dens_f * 0.6, cell, sky, Rs, haze=0.46)
    jc_log('far tree', len(far.segs), 'branches', len(fl_far), 'panicles', sum(len(f) for _, f in fl_far), 'flowers')
    frgb, fa = farL.down()
    frgb, fa = blur(frgb, 0.9), blur(fa, 0.9)
    img = sky * (1 - fa[..., None]) + frgb
    cover = fa.copy()
    del farL, frgb, fa
    # ---- the middle tree: the limbs, their panicles and leaves, sharp, at S times the card's size
    JC_SDF['mid'] = True
    mid = JcTree(seed + 4, keep=40.0, vary=70.0, bays=True)
    for (x, y), deg, r0, budget, z0 in JC_LIMBS:
        mid.grow((x, y), np.deg2rad(deg), r0, z0, budget, (0.74 - z0) / budget, fork=(45, 95), spur=(13, 28), spur_r=4.2,
                 wig=0.0035)
    items = []
    # panicles on the twig ends and spurs: thick toward the card's edges, thinning to single clusters against the sky
    # at the edge of the clearing, never crowded on top of one another
    cand = [(x, y, th, z, r, 0) for x, y, th, z, gen, r in mid.tips] + [(x, y, th, z, r, 1) for x, y, th, z, r in mid.spurs]
    order = Rm.permutation(len(cand))
    taken = np.zeros((0, 2))
    n_leaf = 0
    for i in order:
        x, y, th, z, r, sp = cand[i]
        fs = 31.0 * (0.62 / z) ** 0.9
        deep = float(sstep(30, 300, jc_sd(x, y) - jc_fringe(x, y)))
        if Rm.random() > 0.32 + 0.68 * deep:
            continue
        if sp and Rm.random() < 0.25:
            if Rm.random() < 0.25 and n_leaf < JC_LEAVES and deep > 0.3:
                items.append((z + 0.005, 'leaf', jc_leaf(np.array([x, y]), th, fs * Rm.uniform(3.8, 5.0), Rm)))
                n_leaf += 1
            continue
        c = np.array([x, y]) + 1.8 * fs * jc_dir(th)
        gap = fs * (0.85 + 1.7 * (1 - deep))
        if len(taken) and np.min(np.hypot(*(taken - c).T)) < gap:
            continue
        taken = np.vstack([taken, c])
        if sp:
            q = np.array([x, y]) + Rm.uniform(6, 16) * jc_dir(th)
            ln, fl = jc_panicle(q, th + Rm.normal(0, 0.4), fs * Rm.uniform(0.85, 1.05), Rm, fringe=10.0)
            ln = [(np.array([[x, y], q]), max(0.6, r * 1.2), 0.8)] + ln
        else:
            ln, fl = jc_panicle((x, y), th + Rm.normal(0, 0.5), fs * Rm.uniform(0.9, 1.1), Rm, fringe=10.0)
            if Rm.random() < 0.3:
                ln2, fl2 = jc_panicle((x, y), th + Rm.choice([-1, 1]) * Rm.uniform(0.6, 1.2), fs * Rm.uniform(0.8, 1.0), Rm)
                items.append((z + Rm.normal(0, 0.012), 'pan', (ln2, fl2)))
        items.append((z + Rm.normal(0, 0.012), 'pan', (ln, fl)))
        if not sp and Rm.random() < 0.10 and n_leaf < JC_LEAVES and deep > 0.3:
            items.append((z + 0.01, 'leaf', jc_leaf(np.array([x, y]), th + Rm.normal(0, 0.8), fs * Rm.uniform(4.2, 5.4), Rm)))
            n_leaf += 1
    dens, cell = jc_density([(f[0], f[1], f[2], f[3]) for z, k, d in items if k == 'pan' for f in d[1]])
    jc_log('mid tree', len(mid.segs), 'branches', len(mid.tips), 'tips', len(mid.spurs), 'spurs',
           sum(1 for it in items if it[1] == 'pan'), 'panicles', sum(len(d[1]) for z, k, d in items if k == 'pan'), 'flowers',
           sum(1 for it in items if it[1] == 'leaf'), 'leaves')
    midL = JcLayer(S)
    bins = [(0.62, 2.0), (0.48, 0.62), (0.0, 0.48)]
    def paint(it):
        z, kind, data = it
        hz = float(jc_haze_mid(z))
        if kind == 'pan':
            v = 1.12 - 0.48 * Rs.random() ** 1.6
            jc_paint_panicle(midL, spr, data[0], data[1], 0.95 * v, 1.1 * v, dens, cell, sky, Rs, haze=hz)
            return
        lines, lf = data
        if len(lf) < 20:
            return
        x_, y_ = lf[0][0], lf[0][1]
        sk = float(jc_sunk(x_, y_))
        dn = float(dens[int(np.clip(y_ / cell, 0, dens.shape[0] - 1)), int(np.clip(x_ / cell, 0, dens.shape[1] - 1))])
        midL.leaf(lines, lf, (0.43, 0.50, 0.25), (0.55, 0.63, 0.30), 0.85 * (1 - 0.3 * min(dn, 1)),
                  (0.30 + 0.42 * min(sk, 1.2)) * (1 - 0.35 * min(dn, 1)),
                  hz, sky[int(np.clip(y_, 0, H - 1)), int(np.clip(x_, 0, W - 1))], seed=int(Rs.integers(1 << 30)))
    for zlo, zhi in bins:
        sel = sorted([it for it in items if zlo <= it[0] < zhi], key=lambda it: -it[0])
        # about half of what hangs at the limbs' own depth is behind them, half in front
        behind = [it for it in sel if Rm.random() < 0.5]
        ids = set(id(it) for it in behind)
        for it in behind:
            paint(it)
        jc_limbs(midL, mid.segs, zlo, zhi, bark, jc_haze_mid, seed + 5)
        for it in sel:
            if id(it) not in ids:
                paint(it)
    jc_log('mid painted')
    mrgb, ma = midL.down()
    del midL
    img = img * (1 - ma[..., None]) + mrgb
    cover = 1 - (1 - cover) * (1 - ma)
    del mrgb, ma
    # sky light wrapping round the edges of the leaves and blossoms against the bright sky
    lit = blur(sky * (1 - cover)[..., None], 4.0)
    img = img + lit * (cover * 0.20)[..., None]
    del lit
    # ---- loose flowers drifting in the air
    for x, y, a, sz, bl in JC_FLOAT:
        L1 = JcLayer(1)
        key = ('open', int(Rn.choice([2, 3, 4])), int(Rn.integers(0, 3)))
        L1.flower(spr, key, x, y, a, sz, 0.85, 0.24 + 1.25 * float(jc_sunk(x, y)), None, 0.10, sky[int(y), int(x)])
        img = img * (1 - blur(L1.a, bl)[..., None]) + blur(L1.rgb, bl)
        del L1
    # ---- blossoms right by the lens, melted into bokeh
    for (x, y), deg, fs, rb in JC_NEAR:
        L1 = JcLayer(1)
        ln, fl = jc_panicle((x, y), np.deg2rad(deg), fs, Rn, fringe=40.0, fore=Rn.uniform(0.55, 0.7))
        jc_paint_panicle(L1, spr, [], fl, 0.80, 0.95, dens * 0 + 0.3, cell, sky, Rn, haze=0.04)
        k = w_disc(rb)
        a = cv2.filter2D(L1.a, -1, k, borderType=cv2.BORDER_REFLECT)
        c = cv2.filter2D(L1.rgb, -1, k, borderType=cv2.BORDER_REFLECT)
        img = img * (1 - a[..., None]) + c
        del L1
    jc_log('near painted')
    # ---- the sun glinting through small gaps in the canopy, out of focus: soft discs round the sun
    X, Y = grid(H, W)
    glint = np.zeros((H, W), F)
    n_g = 0
    for _ in range(400):
        if n_g >= 16:
            break
        ang, rad = Rg.uniform(0, 2 * np.pi), 300 * Rg.random() ** 0.7
        gx, gy = JC_SUN[0] + rad * np.cos(ang), JC_SUN[1] + rad * 0.8 * np.sin(ang)
        if not (10 < gx < W - 10 and 10 < gy < H - 10) or jc_sd_safe(gx, gy) < 70:
            continue
        cv_ = float(cover[int(gy), int(gx)])
        if not 0.25 < cv_ < 0.9:
            continue
        rr = Rg.uniform(5, 13)
        d = np.hypot(X - gx, Y - gy)
        glint += np.clip(rr + 0.8 - d, 0, 1.6) / 1.6 * (0.10 + 0.22 * Rg.random()) * float(np.clip(jc_sunk(gx, gy), 0, 1))
        n_g += 1
    img = img + blur(glint, 1.2)[..., None] * np.array([1.0, 0.94, 0.86], F)
    del glint, cover
    # ---- light: bloom round the bright parts, a warm grade, grain
    br = np.clip(img - 0.88, 0, None) * np.clip(jc_sunk(X, Y), 0.15, 1.0).astype(F)[..., None]
    img = img + blur(br, 12.0) * 0.6 + blur(br, 44.0) * 0.6
    img = jc_tone(img)
    img = np.clip(img, 0, 1) ** np.array([0.98, 1.0, 1.01], F)
    return finish(img, vig=0.10, gr=0.012, seed=seed + 9)
