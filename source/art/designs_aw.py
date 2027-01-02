"""Invitation background, part AW: «شرار الفرح», sparkler light-painting in the courtyard of an old Kuwaiti house at
night (Kuwaiti; wedding, graduation).

At Kuwaiti weddings and graduation parties held at home, the family gathers in the courtyard («الحوش») after dark and
someone writes in the air with a sparkler while a camera on a tripod keeps its shutter open. This card is such a
photograph. Golden trails of sparkler light run in flowing, calligraphic loops round the middle of the picture, like a
flourish drawn with a pen of fire: along the top, a wide sweep that throws a big loop into the top-left corner, a
small twist near the middle and a second loop at the top right before running down the right side and dying away;
along the bottom the same hand came back the other way, a big loop in the bottom-right corner, a small double twist
and a curl at the bottom left, the tail climbing the left side. Each trail is a white-hot core in a gold and then
orange glow; it is brighter and thicker where the sparkler slowed (in the tight turns, and in a few beads where the
hand paused) and thin where it swept fast, and because the hand moved in and out a little, one side of each loop is
nearer the camera than the other, thicker and brighter, like a ribbon turning in the air. Fine sparks shoot off the
whole path as short thin streaks in every direction, drooping a little, cooling from yellow to orange, some of them
bursting at the end into little forks; tiny embers fall from the trail in short dim orange drips, and the smoke of
the sparklers hangs round the trails as a faint haze lit gold from inside. The middle is left dark and calm for the
words. Behind, far out of focus, is the courtyard: a deep indigo night sky with a faint warm haze above the wall; a
string of small bulbs hung across the top, which the lens turns into round discs of warm light, large and faint where
they pass close to the camera, smaller and brighter toward the far end, squeezed into cat's eyes toward the corners;
a date palm on the right with its fronds against the sky; and at the bottom the mud-plastered back wall of the house
with its parapet, washed warm by two hurricane lanterns on brackets either side of an arched wooden door studded with
rows of iron nails. One leaf of the door stands ajar and the lit room inside spills warm light out through the gap
and across the sandy floor; on the left a low plastered bench («دچة») carries a long Sadu cushion in red, black and
cream.

How it is drawn. The background is built first as a sharp 2.5D scene in linear light: a sky gradient; the wall, its
parapet, the door (its opening and arch, the closed leaf with its studs, the gap and the room beyond, the open leaf
seen edge-on), the bench and cushion, the floor, all lit by the two lanterns (irradiance falling off as cos/d² from a
point just off the wall, cut above by each lantern's cap), by the light from the door and by a cool ambient light from
the sky; lights are left far brighter than white (the lantern glass, the flames, the room, a lamp inside, glints on
the studs). Then it is defocused with a disc-shaped kernel, so every light becomes a round disc, the wall and door in
one layer and the nearer palm (trunk and fronds) in a second, composited premultiplied. The bulbs are drawn directly
as bokeh discs whose radius follows their distance from the plane of focus (a faintly brighter rim, a soft edge, and
an intersection with a second disc offset toward the centre for the cat's eye). Each sparkler trail is a centripetal
Catmull-Rom baseline through hand-placed points with loops thrown out to one side (an offset that turns once round a
circle over a window of the path, smoothed so the path stays smooth), resampled every 0.4 px. The sparkler's speed
follows the two-thirds power law of hand movement (slower in tight turns), so its light per unit length is the
cube root of the curvature, times a flicker, a few pauses and fading ends; the samples are splatted in linear light and
blurred into a narrow core (wider on the near side of each loop) and three wider glows. Sparks are short streaks sent
from points drawn along the path in proportion to the time spent there, with isotropic 3D directions (so many are
foreshortened), drag, a little gravity, cooling colour and forks at the ends of some; embers fall in short drips.
Sparks and embers die out before the text block. The smoke is warped noise with wispy ridges, gathered round the
trails, risen a little and lit by the blurred trail light. Then a bloom of four widths, a soft filmic shoulder per
channel (so the gold runs to white in the cores), a touch of grading toward indigo in the shadows, grain and a
vignette. Seeded throughout. SHARAR_SS=1 gives a quick look."""
import os
import numpy as np
import cv2
from PIL import Image, ImageDraw
from kit import H, W, F, fbm, rng, hexc, finish
from lib import warp

SS = max(1, int(os.environ.get('SHARAR_SS', '2')))   # drawing scale of the scene (1: a quick look with fewer sparks)
QK = 1.0 if SS > 1 else 0.4                          # share of the sparks and embers drawn

# the text block keeps clear of this rounded box (card px): no trail crosses it and the sparks die out before it
KX0, KX1, KY0, KY1, KR = 150.0, 750.0, 380.0, 1130.0, 70.0

HOT = np.array([1.0, 0.72, 0.34], F)      # the sparkler's white-hot core (linear)
GLD = np.array([1.0, 0.48, 0.09], F)      # its gold glow
ORG = np.array([1.0, 0.30, 0.04], F)      # its orange halo
EMB = np.array([1.0, 0.30, 0.06], F)      # cooling sparks and embers
LAMP = np.array([1.0, 0.55, 0.22], F)     # lantern flames
BULB = np.array([1.0, 0.64, 0.30], F)     # the string bulbs


# ------------------------------------------------------------------ small helpers
def sh_ss(a, b, x):
    t = np.clip((np.asarray(x, F) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def sh_lin(h):
    return ((np.array(hexc(h), F) / 255.0) ** 2.2).astype(F)


def sh_blur(a, sx, sy=None):
    """Gaussian blur; the wide ones on a smaller copy."""
    sy = sx if sy is None else sy
    m = max(sx, sy)
    if m <= 0:
        return a
    if m < 8:
        return cv2.GaussianBlur(a, (0, 0), sigmaX=max(sx, 0.05), sigmaY=max(sy, 0.05))
    k = int(m // 4)
    h, w = a.shape[:2]
    sm = cv2.resize(a, (max(2, w // k), max(2, h // k)), interpolation=cv2.INTER_AREA)
    sm = cv2.GaussianBlur(sm, (0, 0), sigmaX=max(sx / k, 0.05), sigmaY=max(sy / k, 0.05))
    return cv2.resize(sm, (w, h), interpolation=cv2.INTER_LINEAR)


def sh_disc(r):
    """A round aperture: a disc of radius r px with a soft edge and a faintly brighter rim, summing to 1."""
    n = int(np.ceil(r)) + 1
    yy, xx = np.mgrid[-n:n + 1, -n:n + 1].astype(F)
    d = np.hypot(xx, yy)
    k = np.clip(r - d + 0.5, 0, 1) * (1 + 0.22 * np.clip(d / r, 0, 1) ** 5)
    return (k / k.sum()).astype(F)


def sh_defocus(img, r):
    return cv2.filter2D(img.astype(F), -1, sh_disc(r), borderType=cv2.BORDER_REFLECT)


def sh_keep(x, y):
    """Signed distance (px) from the text block's box, positive outside."""
    cx, cy = (KX0 + KX1) / 2, (KY0 + KY1) / 2
    hx, hy = (KX1 - KX0) / 2 - KR, (KY1 - KY0) / 2 - KR
    qx = np.abs(x - cx) - hx
    qy = np.abs(y - cy) - hy
    return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - KR


def sh_splat(x, y, w):
    """Add weights at sub-pixel points into a card-sized image (bilinear)."""
    x = np.asarray(x, np.float64) - 0.5
    y = np.asarray(y, np.float64) - 0.5
    ix, iy = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64)
    fx, fy = x - ix, y - iy
    out = np.zeros(H * W, np.float64)
    for ox, oy, ww in ((0, 0, (1 - fx) * (1 - fy)), (1, 0, fx * (1 - fy)), (0, 1, (1 - fx) * fy), (1, 1, fx * fy)):
        jx, jy = ix + ox, iy + oy
        ok = (jx >= 0) & (jx < W) & (jy >= 0) & (jy < H)
        out += np.bincount(jy[ok] * W + jx[ok], weights=(w * ww)[ok], minlength=H * W)
    return out.reshape(H, W).astype(F)


def sh_noise1(n, corr, seed):
    """Smooth 1D noise, zero mean and unit spread, with a correlation length of `corr` samples."""
    r = rng(seed)
    k = max(2, int(n / corr) + 4)
    g = r.normal(0, 1, k)
    x = np.linspace(1, k - 3, n)
    i = np.floor(x).astype(int)
    t = x - i
    p0, p1, p2, p3 = g[i - 1], g[i], g[i + 1], g[i + 2]
    v = 0.5 * (2 * p1 + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3)
    return (v / max(1e-6, v.std())).astype(np.float64)


# ------------------------------------------------------------------ the flourishes' paths
def sh_catmull(pts, n=48):
    """Centripetal Catmull-Rom spline through the points; returns a dense polyline."""
    P = np.array(pts, np.float64)
    P = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        t0 = 0.0
        t1 = t0 + np.linalg.norm(p1 - p0) ** 0.5
        t2 = t1 + np.linalg.norm(p2 - p1) ** 0.5
        t3 = t2 + np.linalg.norm(p3 - p2) ** 0.5
        t = np.linspace(t1, t2, n, endpoint=False)[:, None]
        a1 = (t1 - t) / (t1 - t0) * p0 + (t - t0) / (t1 - t0) * p1
        a2 = (t2 - t) / (t2 - t1) * p1 + (t - t1) / (t2 - t1) * p2
        a3 = (t3 - t) / (t3 - t2) * p2 + (t - t2) / (t3 - t2) * p3
        b1 = (t2 - t) / (t2 - t0) * a1 + (t - t0) / (t2 - t0) * a2
        b2 = (t3 - t) / (t3 - t1) * a2 + (t - t1) / (t3 - t1) * a3
        out.append((t2 - t) / (t2 - t1) * b1 + (t - t1) / (t2 - t1) * b2)
    out.append(P[-2][None])
    return np.vstack(out)


def sh_resample(P, step, *extra):
    """Points every `step` px along a polyline (and any per-point values carried along)."""
    d = np.hypot(*np.diff(P, axis=0).T)
    s = np.concatenate([[0], np.cumsum(d)])
    n = max(2, int(s[-1] / step) + 1)
    q = np.linspace(0, s[-1], n)
    out = np.stack([np.interp(q, s, P[:, 0]), np.interp(q, s, P[:, 1])], 1)
    return (out, s[-1]) + tuple(np.interp(q, s, e) for e in extra)


def sh_smoother(t):
    t = np.clip(t, 0, 1)
    return t * t * t * (t * (6 * t - 15) + 10)


def sh_flourish(ctrl, loops, seed, tremor=1.2):
    """A light-painted flourish: a smooth baseline through the control points with loops thrown out to its outer side
    (away from the text). loops: (u, w, r, tilt, squash) = where along the baseline (0..1), over how much of it, the
    loop's radius (px), its slant (rad) and its flattening. Returns points every 0.4 px, their depth (-1 far .. 1 near:
    one side of each loop is nearer the camera) and the path's length."""
    B, L = sh_resample(sh_catmull(ctrl), 1.0)
    n = len(B)
    T = np.gradient(B, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True)
    N = np.stack([-T[:, 1], T[:, 0]], 1)
    u = np.linspace(0, 1, n)
    off = np.zeros_like(B)
    dep = np.zeros(n)
    cx, cy = (KX0 + KX1) / 2, (KY0 + KY1) / 2
    for (u0, w, r, tilt, sq) in loops:
        i0 = int(np.clip(u0 * (n - 1), 0, n - 1))
        side = 1.0 if (N[i0, 0] * (B[i0, 0] - cx) / (KX1 - KX0) + N[i0, 1] * (B[i0, 1] - cy) / (KY1 - KY0)) > 0 else -1.0
        ph = 2 * np.pi * sh_smoother((u - u0) / w + 0.5)
        a, b = np.sin(ph), side * sq * (1 - np.cos(ph))
        ct, st = np.cos(tilt), np.sin(tilt)
        oT, oN = a * ct - b * st * side, a * st * side + b * ct
        off += r * (oT[:, None] * T + oN[:, None] * N)
        inside = (ph > 1e-3) & (ph < 2 * np.pi - 1e-3)
        dep += np.where(inside, np.sin(ph), 0.0)
    # a slow drift in and out between the loops, and the hand's tremor
    dep = np.clip(dep + 0.35 * sh_noise1(n, 260, seed), -1, 1)
    P = B + off
    P[:, 0] += tremor * sh_noise1(n, 22, seed + 1)
    P[:, 1] += tremor * sh_noise1(n, 22, seed + 2)
    P, L, dep = sh_resample(P, 0.4, dep)
    return P, dep, L


def sh_arc(cx, cy, r0, r1, a0, a1, n, sq=1.0, tilt=0.0):
    """Control points round a (spiral) arc from angle a0 to a1 (radians; on the card, with y down, a falling angle
    turns anticlockwise), the radius going from r0 to r1, flattened by sq and slanted by tilt."""
    a = np.linspace(a0, a1, n)
    r = np.linspace(r0, r1, n)
    x, y = r * np.cos(a), r * np.sin(a) * sq
    ct, st = np.cos(tilt), np.sin(tilt)
    return [(cx + u * ct - v * st, cy + u * st + v * ct) for u, v in zip(x, y)]


def sh_turn(pts, c=(450.0, 755.0)):
    """The same points turned half a turn about the middle of the text block (for the bottom flourish)."""
    return [(2 * c[0] - x, 2 * c[1] - y) for x, y in pts]


# the top flourish: up the left side into a cursive loop in the top-left corner, a long sweep across the top and a
# spiral curl at the top right where the sparkler was drawn away
TOP = dict(
    ctrl=[(114, 612), (105, 530), (103, 448), (112, 376), (142, 318)]
    + sh_arc(216, 214, 60, 64, 1.05, -5.05, 13, 0.96, 0.25)
    + [(330, 300), (440, 298), (548, 282), (632, 262)]
    + sh_arc(700, 204, 60, 13, 1.75, 1.75 - 2 * np.pi * 1.32, 18, 0.92, -0.20),
    loops=[], beads=[0.31, 0.72, 0.995], seed=11)
# the bottom flourish: the hand came back the other way: down the right side, a loop in the bottom-right corner, a
# sweep along the bottom and a curl at the bottom left
BOT = dict(
    ctrl=sh_turn([(112, 640), (104, 548), (103, 460), (112, 384), (140, 330)]
                 + sh_arc(214, 226, 56, 60, 1.05, -5.05, 13, 0.94, 0.30)
                 + [(326, 306), (436, 300), (548, 288), (626, 268)]
                 + sh_arc(696, 212, 56, 12, 1.75, 1.75 - 2 * np.pi * 1.30, 18, 0.90, -0.25)),
    loops=[], beads=[0.30, 0.70, 0.995], seed=23)


def sh_light(P, dep, L, beads, seed):
    """Light per sample along a trail: the time the sparkler spent there (the two-thirds power law: slower in the
    turns), a flicker and a few crackles, beads where the hand paused, and fading ends."""
    n = len(P)
    sm = cv2.GaussianBlur(P.astype(np.float64)[:, None, :], (1, 0), sigmaX=0.1, sigmaY=6.0)[:, 0, :] if n > 50 else P
    d1 = np.gradient(sm, axis=0)
    d2 = np.gradient(d1, axis=0)
    k = np.abs(d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]) / np.maximum(np.hypot(d1[:, 0], d1[:, 1]) ** 3, 1e-9)
    k = cv2.GaussianBlur(k[:, None], (1, 0), sigmaX=0.1, sigmaY=20.0)[:, 0]
    tau = (k + 0.004) ** (1 / 3)
    tau = tau / np.median(tau)
    s = np.linspace(0, L, n)
    fl = np.exp(0.28 * sh_noise1(n, 30, seed) + 0.12 * sh_noise1(n, 6, seed + 1))
    r = rng(seed + 2)
    pops = np.zeros(n)
    for c in r.uniform(0, L, int(L / 55)):
        pops += r.uniform(0.6, 1.6) * np.exp(-((s - c) / 1.6) ** 2)
    bead = np.zeros(n)
    for u in beads:
        c = u * L + r.normal(0, 4)
        bead += r.uniform(2.0, 3.2) * np.exp(-((s - c) / 3.2) ** 2)
    ends = sh_ss(0, 150, s) * sh_ss(L, L - 260, s) ** 1.3
    lam = tau * fl * (1 + pops) * (1 + bead) * (0.66 + 0.42 * dep) * (0.08 + 0.92 * ends)
    return lam


def sh_trails(specs, seed):
    """The trails' light (linear RGB), their line density (for the smoke) and the samples (for the sparks). The
    sparkler's burning part is a few centimetres long and held at a slant, so like a broad pen nib it leaves a wide
    band where it moves across its length and a thin line where it moves along it."""
    near = np.zeros((H, W), F)
    far = np.zeros((H, W), F)
    band = np.zeros((H, W), F)
    samples = []
    K = 9
    for sp in specs:
        P, dep, L = sh_flourish(sp['ctrl'], sp['loops'], sp['seed'])
        lam = sh_light(P, dep, L, sp['beads'], sp['seed'] + 5)
        n = len(P)
        w = lam * 0.4
        wn = 0.5 + 0.5 * dep
        near += sh_splat(P[:, 0], P[:, 1], w * wn * 0.55)
        far += sh_splat(P[:, 0], P[:, 1], w * (1 - wn) * 0.55)
        # the band swept by the burning part: K points along the stick at each sample
        th = np.radians(sp.get('nib', 38.0)) + 0.30 * sh_noise1(n, 900, sp['seed'] + 7)
        ln = 7.5 * (0.85 + 0.3 * wn)
        for k in range(K):
            o = (k / (K - 1) - 0.5) * ln
            band += sh_splat(P[:, 0] + o * np.cos(th), P[:, 1] + o * np.sin(th), w * 0.45 / K * (1 - 0.6 * abs(2 * k / (K - 1) - 1) ** 2))
        samples.append((P, lam, dep))
    dens = near + far + band
    core = cv2.GaussianBlur(near, (0, 0), 1.15) + cv2.GaussianBlur(far, (0, 0), 0.62) + cv2.GaussianBlur(band, (0, 0), 0.9)
    g1 = cv2.GaussianBlur(dens, (0, 0), 2.4)
    g2 = cv2.GaussianBlur(dens, (0, 0), 7.0)
    g3 = sh_blur(dens, 22.0)
    E = (core * 30.0)[..., None] * HOT + (g1 * 4.2)[..., None] * GLD + (g2 * 3.6)[..., None] * ORG + (g3 * 2.6)[..., None] * ORG
    return E.astype(F), dens, samples


def sh_streaks(x0, y0, ang, L, b0, c0, droop, seed):
    """Points along straight-ish streaks (with drag and a droop) and their weights and cooling (0 hot .. 1 cool)."""
    m = np.ceil(L / 0.45).astype(np.int64) + 1
    sid = np.repeat(np.arange(len(L)), m)
    st = np.cumsum(m) - m
    k = np.arange(m.sum()) - np.repeat(st, m)
    t = k / np.repeat(m - 1, m)
    Ls = L[sid]
    sd = (1 - np.exp(-1.6 * t)) / (1 - np.exp(-1.6))
    x = x0[sid] + np.cos(ang)[sid] * Ls * sd
    y = y0[sid] + np.sin(ang)[sid] * Ls * sd + droop[sid] * t * t
    wt = b0[sid] * (1 - t) ** 1.25 * (Ls / np.repeat(m - 1, m)) * np.gradient(sd)[0:1].clip(1, 1)
    c = np.clip(c0[sid] + (1 - c0[sid]) * t ** 0.8, 0, 1)
    return x, y, wt, c, sid, t


def sh_sparks(samples, seed):
    """Sparks flying off the trails: thin streaks with forks, and embers falling in short drips. Returns linear RGB."""
    r = rng(seed)
    hot = np.zeros((H, W), F)
    cool = np.zeros((H, W), F)
    for j, (P, lam, dep) in enumerate(samples):
        L = len(P) * 0.4
        n = int(L * 2.8 * QK)
        p = lam / lam.sum()
        idx = r.choice(len(P), n, p=p)
        x0, y0 = P[idx, 0] + r.normal(0, 0.6, n), P[idx, 1] + r.normal(0, 0.6, n)
        ang = r.uniform(0, 2 * np.pi, n)
        mu = r.uniform(-1, 1, n)
        fs = np.sqrt(1 - mu * mu)
        ln = np.minimum(2.0 + 11.0 * fs * r.exponential(1.0, n) ** 1.35, 85.0)
        b0 = (0.35 + 0.65 * r.random(n) ** 2) * 0.55
        droop = 0.004 * ln * ln * r.uniform(0.3, 1.2, n)
        fork = (r.random(n) < 0.22) & (ln > 10)
        lf = np.where(fork, ln * r.uniform(0.55, 0.85, n), ln)
        x, y, wt, c, sid, t = sh_streaks(x0, y0, ang, lf, b0, np.zeros(n), droop * (lf / ln) ** 2, seed)
        kp = sh_ss(0, 45, sh_keep(x, y))
        hot += sh_splat(x, y, wt * (1 - c) * kp)
        cool += sh_splat(x, y, wt * c * kp)
        # the forks: a burst at the end of the streak and two to four short branches
        fi = np.nonzero(fork)[0]
        sd = (1 - np.exp(-1.6)) / (1 - np.exp(-1.6))
        ex = x0[fi] + np.cos(ang[fi]) * lf[fi] * sd
        ey = y0[fi] + np.sin(ang[fi]) * lf[fi] * sd + droop[fi] * (lf[fi] / ln[fi]) ** 2
        kb = r.integers(2, 5, len(fi))
        pid = np.repeat(np.arange(len(fi)), kb)
        nb = len(pid)
        ba = ang[fi][pid] + r.uniform(-1.3, 1.3, nb)
        bl = (ln[fi][pid] - lf[fi][pid]) * r.uniform(0.6, 1.4, nb) + 2.0
        bb = b0[fi][pid] * r.uniform(0.5, 0.9, nb)
        x, y, wt, c, _, _ = sh_streaks(ex[pid], ey[pid], ba, bl, bb, np.full(nb, 0.45), 0.004 * bl * bl, seed + 1)
        kp = sh_ss(0, 45, sh_keep(x, y))
        hot += sh_splat(x, y, wt * (1 - c) * kp)
        cool += sh_splat(x, y, wt * c * kp)
        hot += sh_splat(ex, ey, b0[fi] * 1.4 * sh_ss(0, 45, sh_keep(ex, ey)))
        # embers falling in short drips, wavering a little
        ne = int(L * 0.16 * QK)
        idx = r.choice(len(P), ne, p=p)
        ex, ey = P[idx, 0], P[idx, 1] + r.uniform(2, 14, ne)
        room = np.where((ex > KX0 - 40) & (ex < KX1 + 40) & (ey < KY0), KY0 - 30 - ey, 400.0)
        el = np.clip(np.minimum(8 + 60 * r.exponential(0.7, ne), room), 0, 160)
        ok = el > 4
        ex, ey, el = ex[ok], ey[ok], el[ok]
        ne = len(el)
        m = np.ceil(el / 0.45).astype(np.int64) + 1
        sid = np.repeat(np.arange(ne), m)
        k = np.arange(m.sum()) - np.repeat(np.cumsum(m) - m, m)
        t = k / np.repeat(m - 1, m)
        drift = r.normal(0, 0.12, ne)
        ph = r.uniform(0, 6.3, ne)
        x = ex[sid] + drift[sid] * el[sid] * t + 1.2 * np.sin(ph[sid] + t * el[sid] / 9.0) * t
        y = ey[sid] + el[sid] * t ** 1.3
        b = r.uniform(0.15, 0.5, ne) ** 1.5 * 0.9
        wt = b[sid] * (1 - t) ** 1.6 * 0.45 * (0.35 + 0.65 * np.exp(-((t - 0.08) / 0.2) ** 2))
        cool += sh_splat(x, y, wt * sh_ss(0, 30, sh_keep(x, y)))
    hot = cv2.GaussianBlur(hot, (0, 0), 0.62)
    cool = cv2.GaussianBlur(cool, (0, 0), 0.70)
    E = (hot * 5.0)[..., None] * HOT + (cool * 3.2)[..., None] * EMB
    E += (cv2.GaussianBlur(hot, (0, 0), 3.0) * 1.5)[..., None] * GLD
    return E.astype(F)


# ------------------------------------------------------------------ the courtyard behind, drawn sharp, then defocused
YW = 1150.0            # the top of the back wall (its parapet)
YF = 1525.0            # where the wall meets the floor
DOOR = (376.0, 524.0, 1322.0)       # the door's opening: left, right, springing line of its arch
GAP = (452.0, 503.0)                # the open gap between the closed leaf and the one swung inward
LANTS = ((300.0, 1300.0), (600.0, 1300.0))   # the lanterns' flames
AMB = np.array([0.010, 0.012, 0.030], F)     # the sky's cool light on the walls and ground


def sh_canvas():
    im = Image.new('L', (W * SS, H * SS), 0)
    return im, ImageDraw.Draw(im)


def sh_mask(im):
    a = np.asarray(im, F) / 255.0
    return cv2.resize(a, (W, H), interpolation=cv2.INTER_AREA) if SS > 1 else a


def sh_P(pts):
    return [(x * SS, y * SS) for x, y in pts]


def sh_arch_pts(x0, x1, ys, yb, n=40):
    cx, r = (x0 + x1) / 2, (x1 - x0) / 2
    pts = [(x0, yb), (x0, ys)]
    pts += [(cx - r * np.cos(a), ys - r * np.sin(a)) for a in np.linspace(0, np.pi, n)]
    return pts + [(x1, ys), (x1, yb)]


def sh_sky(seed):
    y = np.arange(H, dtype=F) + 0.5
    stops = [(0, '070B26'), (300, '080D29'), (620, '0A1031'), (950, '10173D'), (1150, '1B1D48'), (1600, '1B1D48')]
    ys = np.array([a for a, _ in stops], F)
    cs = np.array([sh_lin(c) for _, c in stops], F)
    sky = np.stack([np.interp(y, ys, cs[:, c]) for c in range(3)], -1).astype(F)[:, None, :] * np.ones((1, W, 1), F)
    haze = np.exp(-np.clip(YW - y, 0, None) / 130.0)[:, None] * np.ones((1, W), F)
    sky += haze[..., None] * np.array([0.020, 0.010, 0.011], F)
    sky *= (0.90 + 0.20 * fbm(H, W, 3, 3, seed))[..., None]
    return sky


def sh_lantern_light(X, Y, P=1.0, h=78.0):
    """Irradiance on the wall from the two lanterns: cos/d² from a point h px off the wall, with a wider soft spill,
    cut above by each lantern's cap and a little below by its fuel tank."""
    E = np.zeros(X.shape, F)
    for lx, ly in LANTS:
        dx, dy = X - lx, Y - ly
        r2 = dx * dx + dy * dy
        e = h ** 3 / (h * h + r2) ** 1.5 + 0.05 * np.exp(-r2 / 240.0 ** 2)
        above = sh_ss(-12, -26, dy)
        cone = sh_ss(0.95, 0.40, np.abs(dx) / np.maximum(-dy, 1.0))
        below = sh_ss(20, 34, dy) * sh_ss(0.8, 0.3, np.abs(dx) / np.maximum(dy, 1.0))
        E += P * e * (1 - 0.72 * above * cone) * (1 - 0.35 * below)
    return E


def sh_back(seed):
    """The sharp far layer (linear RGB, lights far brighter than white): sky, wall, door, lanterns, bench, floor."""
    r = rng(seed)
    x, y = np.meshgrid(np.arange(W, dtype=F) + 0.5, np.arange(H, dtype=F) + 0.5)
    img = sh_sky(seed + 1)
    # the wall and its parapet of low merlons
    im, d = sh_canvas()
    top = []
    for x0 in np.arange(-20, W + 64, 64):
        top += [(x0, YW), (x0 + 12, YW), (x0 + 12, YW - 13), (x0 + 52, YW - 13), (x0 + 52, YW)]
    d.polygon(sh_P(top + [(W + 80, YW), (W + 80, H + 10), (-30, H + 10)]), fill=255)
    wall = sh_mask(im)
    alb = sh_lin('#B98E60') * (0.80 + 0.40 * fbm(H, W, 6, 4, seed + 2))[..., None]
    alb = alb * (1 - 0.10 * (fbm(H, W, 60, 2, seed + 3) - 0.5))[..., None]
    alb = alb * (1 - 0.18 * sh_ss(1460, 1525, y))[..., None]
    corn = sh_ss(1163, 1166, y) * sh_ss(1174, 1171, y)
    shade = 1 - 0.45 * sh_ss(1174, 1176, y) * sh_ss(1186, 1178, y)
    E = sh_lantern_light(x, y) * 3.0
    fill = 0.045 * np.exp(-np.clip(y - YW, 0, None) / 150.0)
    rad = alb * (AMB[None, None, :] * 1.6 + (E * shade * (1 + 0.25 * corn))[..., None] * LAMP + fill[..., None] * BULB)
    img = img * (1 - wall[..., None]) + rad * wall[..., None]
    # the floor: packed sand, lit by the room's light through the door gap and by the lanterns
    fl = sh_ss(YF - 1, YF + 1, y)
    fa = sh_lin('#8C7658') * (0.85 + 0.3 * fbm(H, W, 30, 3, seed + 4))[..., None]
    gx0, gx1 = GAP
    src = 1385.0
    xl = gx0 + (gx0 - 478.0) / (YF - src) * (y - YF)
    xr = gx1 + (gx1 - 478.0) / (YF - src) * (y - YF)
    wedge = sh_ss(xl - 5, xl + 7, x) * sh_ss(xr + 5, xr - 7, x) * np.exp(-np.clip(y - YF, 0, None) / 160.0)
    ground = sh_lantern_light(x, YF - (y - YF) * 0.35 - 180, 0.6, 140.0)
    frad = fa * (AMB[None, None, :] * 2.0 + (wedge * 1.5)[..., None] * np.array([1.0, 0.58, 0.26], F) + (ground * 0.9)[..., None] * LAMP)
    img = img * (1 - fl[..., None]) + frad * fl[..., None]
    # the door: its opening with the reveal, the closed leaf with rows of studs, the gap onto the lit room
    x0, x1, ys = DOOR
    im, d = sh_canvas()
    d.polygon(sh_P(sh_arch_pts(x0, x1, ys, YF + 1)), fill=255)
    hole = sh_mask(im)
    im, d = sh_canvas()
    d.polygon(sh_P(sh_arch_pts(x0 + 7, x1 - 7, ys, YF + 1)), fill=255)
    inner = sh_mask(im)
    reveal = np.clip(hole - inner, 0, 1)
    room_t = np.clip((y - (ys - 74)) / (YF - ys + 74), 0, 1)
    room = np.array([1.0, 0.44, 0.13], F)[None, None, :] * (0.34 + 0.46 * np.exp(-((y - 1330) / 80.0) ** 2))[..., None]
    room = room * (0.50 + 0.50 * sh_ss(1462, 1440, y))[..., None] * (0.8 + 0.4 * fbm(H, W, 12, 2, seed + 8))[..., None]
    room = np.where((y > 1496)[..., None], np.array([0.42, 0.06, 0.03], F) * (0.9 + 0.5 * sh_ss(1500, 1525, y))[..., None], room)
    room = room * (1 - 0.35 * room_t)[..., None]
    gapm = inner * sh_ss(gx0 - 1, gx0 + 1, x) * sh_ss(gx1 + 1, gx1 - 1, x)
    leafL = inner * sh_ss(gx0 + 1, gx0 - 1, x)
    leafR = inner * sh_ss(gx1 - 1, gx1 + 1, x)
    wood = sh_lin('#6A4428') * (0.8 + 0.4 * fbm(H, W, 40, 2, seed + 5))[..., None]
    plank = 0.82 + 0.18 * (np.abs(np.sin((x - x0) * np.pi / 17.0)) ** 0.2)
    Ed = sh_lantern_light(x, y) * 2.2
    door = wood * (AMB * 1.5 + (Ed * plank)[..., None] * LAMP)
    edge = np.exp(-np.abs(x - gx0) / 2.5) * leafL
    door = door + (edge * 0.9)[..., None] * np.array([1.0, 0.66, 0.34], F)
    leafr = wood * 0.5 * (AMB * 1.5)[None, None, :] + (np.exp(-np.abs(x - gx1) / 3.0) * 0.9)[..., None] * np.array([1.0, 0.66, 0.34], F)
    rev = sh_lin('#B08A64') * (AMB * 2.0 + 2.2 * np.array([1.0, 0.60, 0.28], F) * sh_ss(x1 + 10, x0 - 10, x)[..., None]
                               + (sh_lantern_light(x, y) * 0.8)[..., None] * LAMP)
    img = img * (1 - hole[..., None]) + rev * reveal[..., None]
    img += room * gapm[..., None] + door * leafL[..., None] + leafr * leafR[..., None]
    # a threshold stone, lit from the room
    sill = sh_ss(x0 - 8, x0 - 6, x) * sh_ss(x1 + 8, x1 + 6, x) * sh_ss(YF - 3, YF - 1, y) * sh_ss(YF + 9, YF + 7, y)
    img = img * (1 - sill[..., None]) + (sh_lin('#B49A7A') * (AMB * 2 + 0.9 * np.exp(-((x - 478) / 40.0) ** 2)[..., None]
                                                              * np.array([1.0, 0.66, 0.34], F)))[...] * sill[..., None]
    # lights: glints on the studs (rows of iron nails), a lamp in the room, the lanterns' glass and flames
    pts = []
    for row in range(8):
        yy = 1344 + row * 22.0
        for xx in (392.0, 416.0, 440.0):
            ee = float(sh_lantern_light(np.array([xx]), np.array([yy]))[0])
            pts.append((xx, yy, 14.0 * ee, np.array([1.0, 0.72, 0.42], F)))
    for xx, yy in ((x0 + 20, ys - 40), (x1 - 20, ys - 40), ((x0 + x1) / 2, ys - 66)):
        pts.append((xx, yy, 60.0, np.array([1.0, 0.72, 0.42], F)))
    pts.append((482.0, 1268.0, 700.0, np.array([1.0, 0.66, 0.34], F)))
    # the lanterns
    im, d = sh_canvas()
    im2, d2 = sh_canvas()
    for lx, ly in LANTS:
        d.polygon(sh_P([(lx - 13, ly - 20), (lx + 13, ly - 20), (lx + 9, ly - 29), (lx - 9, ly - 29)]), fill=255)
        d.ellipse(sh_P([(lx - 4, ly - 36), (lx + 4, ly - 28)]), outline=255, width=max(1, SS))
        d.rectangle(sh_P([(lx - 15, ly + 14), (lx + 15, ly + 24)]), fill=255)
        d.line(sh_P([(lx, ly - 36), (lx, ly - 46), (lx + (22 if lx > 450 else -22), ly - 46), (lx + (22 if lx > 450 else -22), ly - 30)]),
               fill=255, width=max(1, int(2.5 * SS)))
        d2.ellipse(sh_P([(lx - 11, ly - 20), (lx + 11, ly + 15)]), fill=255)
        pts.append((lx, ly + 2, 2600.0, LAMP))
    metal = sh_mask(im)
    glass = sh_mask(im2)
    gl = np.zeros((H, W), F)
    for lx, ly in LANTS:
        gl += np.exp(-(((x - lx) / 9.0) ** 2 + ((y - ly) / 13.0) ** 2))
    img = img * (1 - glass[..., None]) + ((1.6 + 5.0 * gl) * glass)[..., None] * LAMP
    img = img * (1 - metal[..., None]) + (metal * 0.03)[..., None] * LAMP
    # the bench («دچة») and its Sadu cushion, lit by the left lantern
    bx0, bx1, by0 = 40.0, 330.0, 1462.0
    bench = sh_ss(bx0 - 1, bx0 + 1, x) * sh_ss(bx1 + 1, bx1 - 1, x) * sh_ss(by0 - 1, by0 + 1, y) * sh_ss(YF + 5, YF + 3, y)
    bl = sh_lantern_light(x, y - 20) * 2.6
    brad = sh_lin('#C8AE8C') * (AMB * 2.5 + (bl * (0.7 + 0.9 * sh_ss(by0 + 8, by0 + 2, y)))[..., None] * LAMP)
    img = img * (1 - bench[..., None]) + brad * bench[..., None]
    im, d = sh_canvas()
    d.rounded_rectangle(sh_P([(52, 1404), (322, 1464)]), radius=22 * SS, fill=255)
    cush = sh_mask(im)
    yc, hh = 1434.0, 30.0
    v = np.clip((y - yc) / hh, -1, 1)
    red, blk, crm = sh_lin('#9A2A1C'), sh_lin('#1A1210'), sh_lin('#E8D8BA')
    band = np.abs(y - yc)
    dia = np.abs(np.mod(x - 52, 22.0) - 11.0) + band * 1.15
    col = np.where((band < 11.5)[..., None], np.where((dia < 7.5)[..., None], crm, np.where((dia < 11.0)[..., None], blk, red)), red)
    col = np.where(((band > 13.5) & (band < 16.5))[..., None], blk, col)
    col = np.where(((band > 19.0) & (band < 21.0))[..., None], crm, col)
    shade = np.sqrt(np.clip(1 - v * v, 0, 1)) * (0.55 + 0.45 * np.clip(-v + 0.3, 0, 1)) + 0.05
    cl = (sh_lantern_light(x, y) * 3.6 + 0.06) * shade
    img = img * (1 - cush[..., None]) + (col * (AMB * 2 + cl[..., None] * LAMP)) * cush[..., None]
    # a row of the ends of the mangrove roof poles («چندل») standing out of the wall under the parapet
    im, d = sh_canvas()
    for bx in np.arange(34, W, 52.0):
        d.ellipse(sh_P([(bx - 6, 1184), (bx + 6, 1196)]), fill=255)
    poles = sh_mask(im)
    pl = sh_lantern_light(x, y) * 2.0 + 0.02
    img = img * (1 - 0.85 * poles[..., None]) + (poles * 0.85)[..., None] * sh_lin('#5A3C24') * (AMB * 1.5 + pl[..., None] * LAMP * 0.6)
    return img.astype(F), pts


def sh_palm(seed):
    """The date palm at the right edge, nearer than the wall (premultiplied colour and coverage): its trunk ringed with
    old leaf bases, its fronds arching over the top right, lit from below by the courtyard's lights."""
    r = rng(seed)
    X, Y = np.meshgrid(np.arange(W, dtype=F) + 0.5, np.arange(H, dtype=F) + 0.5)
    yb, yt = 1640.0, 150.0
    tx = lambda t: 872 - 46 * t + 20 * np.sin(t * 2.2)
    ts = np.linspace(0, 1, 60)
    im, d = sh_canvas()
    left = [(tx(t) - (30 - 9 * t), yb + (yt - yb) * t) for t in ts]
    right = [(tx(t) + (30 - 9 * t), yb + (yt - yb) * t) for t in ts]
    d.polygon(sh_P(left + right[::-1]), fill=255)
    trunk = sh_mask(im)
    rings = 0.70 + 0.45 * np.abs(np.sin((Y + 0.45 * (X - 840)) * np.pi / 16.0)) ** 0.5
    im, d = sh_canvas()
    im2, d2 = sh_canvas()
    cx, cy = tx(1.0), yt
    for a in (-200, -186, -170, -156, -140, -124, -108, -92, -74, 150, 166, 136, 122):
        a = np.radians(a + r.normal(0, 4))
        ln = r.uniform(230, 300) * (0.8 if np.cos(a) > 0 else 1.0)
        droop = r.uniform(0.30, 0.60) * ln * (1.3 if np.sin(a) > 0 else 1.0)
        p0 = np.array([cx, cy])
        p1 = p0 + 0.55 * ln * np.array([np.cos(a), np.sin(a)])
        p2 = p0 + ln * np.array([np.cos(a), np.sin(a)]) + np.array([0, droop])
        t = np.linspace(0, 1, 44)[:, None]
        c = (1 - t) ** 2 * p0 + 2 * (1 - t) * t * p1 + t * t * p2
        d.line(sh_P([tuple(v) for v in c]), fill=255, width=max(1, int(4.0 * SS)), joint='curve')
        tg = np.gradient(c, axis=0)
        tg /= np.linalg.norm(tg, axis=1, keepdims=True)
        nm = np.stack([-tg[:, 1], tg[:, 0]], 1)
        for j in range(3, 44):
            tt = j / 43.0
            ll = (16 + 34 * np.sin(np.pi * min(1.0, tt * 1.1)) ** 0.7) * (1 - 0.4 * tt)
            for sgn in (-1, 1):
                dv = 0.50 * tg[j] + sgn * 0.85 * nm[j] + np.array([0, 0.55])
                dv /= np.linalg.norm(dv)
                q = c[j] + dv * ll
                d.line(sh_P([tuple(c[j]), tuple(q)]), fill=255, width=max(1, int(1.6 * SS)))
                if dv[1] > 0.2:
                    d2.line(sh_P([tuple(c[j] + dv * ll * 0.3), tuple(q)]), fill=255, width=max(1, int(1.6 * SS)))
    fr = sh_mask(im)
    low = sh_mask(im2)
    a = np.clip(trunk + fr, 0, 1)
    side = sh_ss(10, -20, X - np.interp(Y, [yt, yb], [tx(1.0), tx(0.0)]))
    E = sh_lantern_light(X, Y) * 0.8 + 0.10 * sh_ss(700, 1500, Y)
    tcol = sh_lin('#5A4028') * rings[..., None] * (AMB * 1.6 + (E * (0.5 + 2.2 * side))[..., None] * LAMP)
    up = 0.22 + 0.45 * sh_ss(320, 60, Y)
    fcol = sh_lin('#4A4628') * (AMB * 3.0 + ((0.25 + 1.6 * low) * up)[..., None] * BULB)
    col = tcol * trunk[..., None] + fcol * (fr * (1 - trunk))[..., None]
    return col.astype(F), a.astype(F)


def sh_bulbs(img, seed):
    """The string of bulbs across the top as bokeh discs, big and faint near the camera (top left), smaller and
    brighter toward the palm; cat's eyes toward the corners."""
    r = rng(seed)
    A_, B_ = np.array([-30.0, 46.0]), np.array([842.0, 140.0])
    n = 13
    X, Y = np.meshgrid(np.arange(W, dtype=F) + 0.5, np.arange(H, dtype=F) + 0.5)
    for j in range(n):
        t = (j + 0.35) / n
        s = t * 1.5 / (1 + 0.5 * t)                        # nearer at the left: spaced wider there
        p = A_ + (B_ - A_) * s + np.array([0, 132.0 * 4 * s * (1 - s)])
        rr = 21.0 - 10.0 * s + r.uniform(-0.6, 0.6)
        k = 2.3 * (11.0 / rr) ** 1.3 * r.uniform(0.85, 1.1)
        col = BULB * np.array([1.0, r.uniform(0.9, 1.05), r.uniform(0.85, 1.1)], F)
        n_ = int(rr + 4)
        xs, xe = max(0, int(p[0]) - n_), min(W, int(p[0]) + n_ + 1)
        ys_, ye = max(0, int(p[1]) - n_), min(H, int(p[1]) + n_ + 1)
        if xs >= xe or ys_ >= ye:
            continue
        xx, yy = X[ys_:ye, xs:xe], Y[ys_:ye, xs:xe]
        dd = np.hypot(xx - p[0], yy - p[1])
        m = np.clip(rr - dd + 0.6, 0, 1)
        o = -(p - np.array([450.0, 800.0])) / 900.0 * rr * 0.9
        m = m * np.clip(rr * 1.12 - np.hypot(xx - p[0] - o[0], yy - p[1] - o[1]) + 0.6, 0, 1)
        rim = 1 + 0.30 * np.clip(dd / rr, 0, 1) ** 6
        img[ys_:ye, xs:xe] += (m * rim * k)[..., None] * col
    return img


# ------------------------------------------------------------------ smoke, and putting it together
def sh_smoke(dens, seed):
    """The sparklers' smoke: warped noise with wispy ridges, gathered round the trails and risen a little (density)."""
    wx = (fbm(H, W, 3, 3, seed + 1) - 0.5) * 110
    wy = (fbm(H, W, 3, 3, seed + 2) - 0.5) * 110
    n1 = warp(fbm(H, W, 5, 5, seed), wx, wy)
    rid = warp(1 - np.abs(2 * fbm(H, W, 8, 4, seed + 3) - 1), wx * 0.7, wy * 0.7)
    tex = np.clip(0.9 * (n1 - 0.35) + 0.8 * rid ** 4, 0, 1)
    env = sh_blur(np.roll(dens, -60, axis=0), 46.0, 80.0)
    env = np.clip(env / (np.percentile(env, 99.7) + 1e-6), 0, 1) ** 0.9
    return (tex * env).astype(F)


def sh_points(img, pts):
    """Add point lights (energy per light) into an image, bilinearly."""
    for px, py, e, col in pts:
        ix, iy = int(np.floor(px - 0.5)), int(np.floor(py - 0.5))
        fx, fy = px - 0.5 - ix, py - 0.5 - iy
        for ox, oy, w in ((0, 0, (1 - fx) * (1 - fy)), (1, 0, fx * (1 - fy)), (0, 1, (1 - fx) * fy), (1, 1, fx * fy)):
            if 0 <= iy + oy < H and 0 <= ix + ox < W:
                img[iy + oy, ix + ox] += e * w * col
    return img


def sh_tone(img):
    """A soft shoulder per channel: bright gold runs to pale yellow and then white, as on film."""
    return 1.0 - np.exp(-np.maximum(img, 0))


def d_sharar(seed=331):
    back, pts = sh_back(seed)
    back = sh_defocus(sh_points(back, pts), 10.5)
    pc, pa = sh_palm(seed + 20)
    pc, pa = sh_defocus(pc, 5.5), sh_defocus(pa, 5.5)
    img = back * (1 - pa[..., None]) + pc
    del back, pc, pa
    img = sh_bulbs(img, seed + 30)
    E, dens, S = sh_trails([TOP, BOT], seed + 40)
    Sp = sh_sparks(S, seed + 50)
    D = sh_smoke(dens, seed + 60)
    lit = sh_blur(dens, 26.0) * 2.4 + sh_blur(dens, 70.0) * 2.4
    img = img * (1 - 0.15 * D[..., None]) + D[..., None] * (lit[..., None] * GLD * 3.4 + AMB * 3.0)
    L = E + Sp
    src = L + np.maximum(img - 0.5, 0)
    bloom = sh_blur(src, 2.5) * 0.20 + sh_blur(src, 9.0) * 0.14 + sh_blur(src, 28.0) * 0.10 + sh_blur(src, 80.0) * 0.06
    img = img + L + bloom
    del L, src, bloom, E, Sp
    img = np.power(sh_tone(img), 1 / 2.2)
    return finish(img.astype(F), 0.16, 0.012, seed + 9)
