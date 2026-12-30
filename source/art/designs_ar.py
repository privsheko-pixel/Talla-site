"""Invitation background, part AR: «حبل الذكريات», a string of memories on a bedroom wall (Egyptian; graduation,
birthday).

A warm off-white wall of hand-trowelled lime plaster, lit softly by a window up to the left, the kind of wall a young
person makes their own. Across the top a string of warm fairy lights swags from nail to nail, on fine twisted copper
wire with little frosted globe bulbs; three instant-film photos hang from it on small birch clothespins, each at its own
slight angle: white sails of feluccas on the Nile at sunset, the pyramids at blue hour under a thin crescent moon, and
the turquoise sea of the North Coast with a striped umbrella on white sand. Low on the wall a second, shorter string runs
in from the left to a brass pushpin, its loose end falling to the floor with a few more bulbs on it; on it hang a photo
of a glass of mint tea on an old marble café table, a coral ticket stub, and a ginger street cat asleep on a sunny
windowsill in front of a green louvred shutter. Each photo has a short caption in Egyptian Arabic written in a felt-tip
on its wide bottom border, in a Ruqaa hand («سهرة النيل»، «أحلى أيام»، «الساحل»، «أحلى قعدة»، «ونس»). The middle of
the wall is left calm and clear for the words.

How it is drawn. Everything that hangs on the wall is worked out at three times the card's size (DHIKRA_SS) in its own
upright frame, as a lit colour, a coverage and a height off the wall (Sprite), then turned about the point where it
hangs and set down on the card (dk_place), so every piece knows how far it stands from the plaster. The strings hang in
real catenaries: each one is solved as a cable under its own weight with the clips as point loads (dk_hang), so it sags
smoothly between them and kinks a little where a photo pulls it down. The photos are painted scenes (feluccas and the
far bank in silhouette with the sky mirrored and broken by ripples, pyramids with lit and shadowed faces and stone
courses, an umbrella canopy ray-traced as a scalloped spherical cap so its gores wrap round the dome, a tea glass with
amber tea, mint, refraction and a caustic on the marble, a cat modelled as one rounded body from its distance field and
lit by the sun with its shadow on the slats), then given an instant-film look (dk_film): soft lens, halation round highlights, lifted blacks, warm
highlights and cool shadows, a faded cream cast, a vignette, a light leak and grain. Prints bow a little, so they shade
across; the pegs have rounded arrises, wood grain and a steel spring. All shadows come from one march toward the window
over the height of everything on the wall (dk_shadows), so their offset and softness grow with the distance from the
plaster, with a little contact shade underneath. The bulbs light the wall and the photos near them with warm pools of
light, then are drawn as glowing frosted glass with a soft bloom. Seeded throughout. DHIKRA_SS=1 DHIKRA_STEPS=8 gives a
quick look."""
import os
import numpy as np
import cv2
from PIL import Image, ImageDraw
from kit import H, W, C, F, fbm, blur, rng, grid, hexc, ramp, finish
from designs_s import face

SS = int(os.environ.get('DHIKRA_SS', '3'))            # supersampling of everything on the wall (1 for a quick look)
STEPS = int(os.environ.get('DHIKRA_STEPS', '26'))     # steps of the shadow march (8 for a quick look)


def dk_unit(v):
    v = np.asarray(v, F)
    return v / np.linalg.norm(v)


def dk_ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


LIGHT = dk_unit((-0.42, -0.56, 0.71))                      # a window up to the left
LH = (LIGHT[:2] / np.hypot(LIGHT[0], LIGHT[1])).astype(F)  # toward the window, along the wall
TAN = float(LIGHT[2] / np.hypot(LIGHT[0], LIGHT[1]))       # rise of a ray of window light per px along the wall
WARM = np.array([1.0, 0.74, 0.42], F)                      # the fairy lights
INK = '#23273B'                                            # the felt-tip


def dk_rot(ang):
    c, s = np.cos(ang), np.sin(ang)
    return np.array([[c, -s], [s, c]], F)


def dk_light_local(ang):
    """The window light in the frame of something turned by ang (clockwise on the card)."""
    xy = dk_rot(-ang) @ LIGHT[:2]
    return np.array([xy[0], xy[1], LIGHT[2]], F)


def dk_normals(h, step):
    """Unit normals of a height field sampled every `step` card px."""
    gx = cv2.Sobel(h.astype(F), cv2.CV_32F, 1, 0, ksize=3) / (8.0 * step)
    gy = cv2.Sobel(h.astype(F), cv2.CV_32F, 0, 1, ksize=3) / (8.0 * step)
    n = np.dstack([-gx, -gy, np.ones_like(gx)])
    return n / np.linalg.norm(n, axis=2, keepdims=True)


def dk_dot(n, v):
    return n[..., 0] * v[0] + n[..., 1] * v[1] + n[..., 2] * v[2]


def dk_mix(a, b, t):
    t = np.asarray(t, F)
    if t.ndim == 2:
        t = t[..., None]
    return a * (1 - t) + b * t


def dk_curve(pts, n=16):
    """Catmull-Rom curve through points."""
    P_ = np.asarray(pts, F)
    Q = np.vstack([2 * P_[0] - P_[1], P_, 2 * P_[-1] - P_[-2]])
    out = []
    for i in range(1, len(Q) - 2):
        for t in np.linspace(0, 1, n, endpoint=False):
            t2, t3 = t * t, t * t * t
            out.append(0.5 * ((2 * Q[i]) + (-Q[i - 1] + Q[i + 1]) * t + (2 * Q[i - 1] - 5 * Q[i] + 4 * Q[i + 1] - Q[i + 2]) * t2
                              + (-Q[i - 1] + 3 * Q[i] - 3 * Q[i + 1] + Q[i + 2]) * t3))
    out.append(P_[-1])
    return np.array(out, F)


def dk_arclen(pts):
    seg = np.hypot(*np.diff(pts, axis=0).T)
    return np.concatenate([[0.0], np.cumsum(seg)]).astype(F)


def dk_at(pts, cum, s):
    """Point and unit tangent at arc length s along a polyline."""
    x = np.interp(s, cum, pts[:, 0])
    y = np.interp(s, cum, pts[:, 1])
    i = int(np.clip(np.searchsorted(cum, s) - 1, 0, len(pts) - 2))
    t = pts[i + 1] - pts[i]
    return np.array([x, y], F), t / max(np.hypot(*t), 1e-6)


# ------------------------------------------------------------------ the wall
def dk_wall(seed):
    """Hand-trowelled lime plaster, warm off-white: broad soft undulations, trowel sweeps and a fine sandy tooth, lit by
    the window; the light falls off a little across the room."""
    X, Y = grid(H, W)
    h = 3.2 * fbm(H, W, 3, 4, seed) + 0.8 * fbm(H, W, 12, 3, seed + 1)
    k = 41
    kern = np.zeros((k, k), F)
    cv2.line(kern, (0, k // 2 + 5), (k - 1, k // 2 - 5), 1.0, 1)
    kern /= kern.sum()
    h = h + 0.55 * cv2.filter2D(fbm(H, W, 26, 3, seed + 2), -1, kern)          # the trowel's long sweeps
    h = h + 0.22 * fbm(H, W, 150, 2, seed + 3)                                 # sand in the lime
    n = dk_normals(blur(h, 0.8) * 1.5, 1.0)
    lum = 1 + 0.45 * (np.clip(dk_dot(n, LIGHT), 0, 1) / LIGHT[2] - 1)
    alb = np.zeros((H, W, 3), F) + C('#EFE6D9')
    tone = fbm(H, W, 4, 3, seed + 4) - 0.5
    alb = alb * (1 + 0.035 * tone)[..., None] * np.array([1.0, 0.995, 0.985], F) ** (tone[..., None] * 6)
    r = rng(seed + 5)
    g = r.normal(0, 1, (H, W)).astype(F)
    alb = alb * (1 + 0.010 * g + 0.012 * blur(g, 0.8))[..., None]
    fall = 1.035 - 0.085 * np.clip((X / W) * 0.35 + (Y / H) * 0.65, 0, 1) ** 1.3
    return alb * (lum * fall)[..., None]


class Wall:
    """The card as it is built up: lit colour and the height off the plaster of whatever is on top at each pixel."""

    def __init__(self, img):
        self.img = img
        self.h = np.zeros((H, W), F)

    def lay(self, x0, y0, rgb, a, h):
        hh, ww = a.shape
        X0, Y0 = max(x0, 0), max(y0, 0)
        X1, Y1 = min(x0 + ww, W), min(y0 + hh, H)
        if X1 <= X0 or Y1 <= Y0:
            return
        sl = (slice(Y0, Y1), slice(X0, X1))
        ls = (slice(Y0 - y0, Y1 - y0), slice(X0 - x0, X1 - x0))
        a_ = a[ls]
        self.img[sl] = self.img[sl] * (1 - a_[..., None]) + rgb[ls] * a_[..., None]
        self.h[sl] = self.h[sl] * (1 - a_) + h[ls] * a_


class Sprite:
    """Something hanging on the wall, worked out at SS x in its own upright frame: X, Y are card px in that frame."""

    def __init__(self, w, h):
        S = SS
        self.w, self.h = w, h
        j, i = np.mgrid[0:int(round(h * S)), 0:int(round(w * S))].astype(F)
        self.X = (i + 0.5) / S
        self.Y = (j + 0.5) / S
        self.shape = self.X.shape


def dk_place(wall, rgb, a, hgt, pivot, at, ang):
    """Turn a sprite (SS x arrays) by ang about its pivot (card px in its own frame) and lay it on the card at `at`."""
    S = SS
    hs, ws = a.shape
    R = dk_rot(ang)
    piv = np.asarray(pivot, F)
    corners = np.array([[0, 0], [ws / S, 0], [0, hs / S], [ws / S, hs / S]], F) - piv
    cc = corners @ R.T + np.asarray(at, F)
    x0, y0 = (np.floor(cc.min(0)) - 2).astype(int)
    x1, y1 = (np.ceil(cc.max(0)) + 2).astype(int)
    ww, wh = int(x1 - x0), int(y1 - y0)
    b = S * (np.asarray(at, F) - np.array([x0, y0], F)) + R @ (np.array([0.5, 0.5], F) - S * piv) - 0.5
    M_ = np.hstack([R, b[:, None]]).astype(np.float32)

    def wp(z):
        return cv2.warpAffine(z.astype(F), M_, (ww * S, wh * S), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)

    def down(z):
        return cv2.resize(z, (ww, wh), interpolation=cv2.INTER_AREA) if S > 1 else z

    A = down(wp(a))
    RGB = np.dstack([down(wp(rgb[..., k] * a)) for k in range(3)])
    HG = down(wp(hgt * a))
    rgb_c = RGB / np.maximum(A, 1e-4)[..., None]
    h_c = HG / np.maximum(A, 1e-4)
    wall.lay(int(x0), int(y0), np.clip(rgb_c, 0, 2), np.clip(A, 0, 1), h_c)


# ------------------------------------------------------------------ strings
def dk_hang(a, b, loads, low, q=1.0, n=1400):
    """A light string between two nails, weighed down by its clips: a cable under its own weight q per px and point
    loads [(x, P)], solved for the horizontal tension that brings its lowest point to `low`. Returns its points."""
    (xa, ya), (xb, yb) = a, b
    x = np.linspace(xa, xb, n)
    L = q * (x - xa)
    for xi, P in loads:
        L = L + P * (x >= xi)
    IL = np.concatenate([[0.0], np.cumsum(0.5 * (L[1:] + L[:-1]) * np.diff(x))])

    def shape(T):
        V0 = (T * (yb - ya) + IL[-1]) / (xb - xa)
        return ya + (V0 * (x - xa) - IL) / T
    lo, hi = 1e-2, 1e7
    for _ in range(90):
        T = np.sqrt(lo * hi)
        if shape(T).max() > low:
            lo = T
        else:
            hi = T
    return np.stack([x, shape(T)], 1).astype(F)


def dk_wire(wall, paths, seed, height=11.0):
    """Fine twisted copper wire along the paths: a dark core, a warm sheen on the side toward the window and the twist
    of its two strands catching the light."""
    S = SS
    base = Image.new('L', (W * S, H * S), 0)
    hi = Image.new('L', (W * S, H * S), 0)
    lo = Image.new('L', (W * S, H * S), 0)
    db, dh, dl = ImageDraw.Draw(base), ImageDraw.Draw(hi), ImageDraw.Draw(lo)
    lx, ly = LH
    for pts in paths:
        db.line([(float(x) * S, float(y) * S) for x, y in pts], fill=255, width=max(1, int(round(2.3 * S))), joint='curve')
        cum = dk_arclen(pts)
        s = 0.0
        while s < cum[-1]:
            p, t = dk_at(pts, cum, s)
            nrm = np.array([-t[1], t[0]], F)
            if nrm[0] * lx + nrm[1] * ly < 0:
                nrm = -nrm
            c = p + nrm * 0.42
            q0, q1 = c - t * 0.85 + nrm * 0.30, c + t * 0.85 - nrm * 0.30           # the twist runs across the wire
            dh.line([(q0[0] * S, q0[1] * S), (q1[0] * S, q1[1] * S)], fill=255, width=max(1, int(round(0.75 * S))))
            d0 = p - nrm * 0.55
            dl.ellipse([(d0[0] - 0.5) * S, (d0[1] - 0.5) * S, (d0[0] + 0.5) * S, (d0[1] + 0.5) * S], fill=255)
            s += 2.7
    rs = lambda im: np.asarray(im.resize((W, H), Image.BOX) if S > 1 else im).astype(F) / 255   # noqa: E731
    a, ah, al = rs(base), rs(hi), rs(lo)
    col = np.zeros((H, W, 3), F) + C('#8A4E2B')
    col = dk_mix(col, np.zeros_like(col) + C('#F3BE8C'), np.clip(ah * 1.3, 0, 1) * 0.85)
    col = dk_mix(col, np.zeros_like(col) + C('#4A2614'), np.clip(al, 0, 1) * 0.55)
    wall.lay(0, 0, col, a, np.full((H, W), height, F))


# ------------------------------------------------------------------ painting the photos
def dk_uv(N):
    v, u = np.mgrid[0:N, 0:N].astype(F)
    return (u + 0.5) / N, (v + 0.5) / N


def dk_draw(N, fn, ss=2):
    """A mask drawn with PIL in unit coordinates: fn(draw, k) with k px per unit."""
    im = Image.new('L', (N * ss, N * ss), 0)
    fn(ImageDraw.Draw(im), N * ss)
    return np.asarray(im.resize((N, N), Image.BOX)).astype(F) / 255


def dk_poly(N, pts, ss=2):
    return dk_draw(N, lambda d, k: d.polygon([(x * k, y * k) for x, y in pts], fill=255), ss)


def dk_streaks(N, cells, seed, stretch=8, octaves=3):
    """Noise stretched along x: ripples, streaks, long clouds."""
    n = fbm(N, max(4, N // stretch), cells, octaves, seed)
    return cv2.resize(n, (N, N), interpolation=cv2.INTER_CUBIC)


def dk_sample(img, uu, vv):
    N = img.shape[0]
    return cv2.remap(img.astype(F), (uu * N - 0.5).astype(F), (vv * N - 0.5).astype(F), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


def dk_bez(p0, p1, p2, n=24):
    t = np.linspace(0, 1, n)[:, None]
    p0, p1, p2 = np.asarray(p0, F), np.asarray(p1, F), np.asarray(p2, F)
    return [tuple(v) for v in (1 - t) ** 2 * p0 + 2 * (1 - t) * t * p1 + t * t * p2]


def dk_film(img, seed, leak=('r', 0.3, 0.55, '#FF8A3D'), fade=0.06, warm=1.0):
    """The instant-film look: a soft lens, halation round the highlights, lifted blacks and gently rolled whites,
    warm highlights over cooler shadows, a faded cream cast, a vignette, a light leak and grain."""
    N = img.shape[0]
    u, v = dk_uv(N)
    r = rng(seed)
    img = np.clip(img, 0, 1.4)
    img = img * 0.75 + blur(img, N * 0.0035) * 0.25
    hi = np.clip(img.max(2) - 0.78, 0, 1)
    img = img + blur(hi, N * 0.018)[..., None] * np.array([0.55, 0.30, 0.12], F)
    L = img @ np.array([0.30, 0.59, 0.11], F)
    img = img + (L[..., None] - img) * 0.06                                    # a little less saturated
    img = img * (1 + 0.10 * warm * (L - 0.45)[..., None] * np.array([0.9, 0.25, -1.1], F))
    img = img + 0.10 * (img - 0.5) * (1 - np.abs(img - 0.5) * 2)                  # a touch of contrast in the mids
    img = 0.05 + 0.92 * np.clip(img, 0, 1.3)
    img = np.where(img < 0.8, img, 0.8 + 0.2 * (1 - np.exp(-(img - 0.8) / 0.2)))
    img = img * (1 - fade) + fade * C('#F4E2C2')
    rr = np.hypot(u - 0.5, v - 0.5) / 0.7071
    img = img * (1 - 0.26 * rr ** 2.4)[..., None]
    if leak:
        side, at, k, col = leak
        e, al = {'r': (1 - u, v), 'l': (u, v), 't': (v, u), 'b': (1 - v, u)}[side]
        reach = 0.16 + 0.10 * np.exp(-((al - at) / 0.22) ** 2)
        m = np.exp(-e / reach) * k * (0.35 + 0.65 * np.exp(-((al - at) / 0.30) ** 2))
        c2 = dk_mix(np.zeros((N, N, 3), F) + C('#FFE2A8'), np.zeros((N, N, 3), F) + C(col), np.clip(e / reach * 0.9, 0, 1))
        img = 1 - (1 - img) * (1 - np.clip(c2 * m[..., None], 0, 1))
    g = r.normal(0, 1, (N, N)).astype(F)
    gc = r.normal(0, 1, (N, N, 3)).astype(F)
    s_ = max(0.5, N / 528 * 1.1)
    img = img + (blur(g, s_) * 0.040 + 0.010 * g)[..., None] + blur(gc, s_) * 0.010
    return np.clip(img, 0, 1)


def sc_palm(d, k, x, base, h, lean, seed, wd=0.006):
    """A date palm in silhouette: a slim leaning trunk and a starburst crown, the side fronds arching down."""
    r = rng(seed)
    top = (x + lean, base - h)
    d.line([(x * k, base * k), ((x + lean * 0.45) * k, (base - h * 0.55) * k), (top[0] * k, top[1] * k)], fill=255, width=max(1, int(wd * 0.8 * k)), joint='curve')
    for i in range(11):
        a = -np.pi + (i + 0.5) * np.pi / 11 + r.uniform(-0.08, 0.08)
        side = abs(np.cos(a))
        L = h * r.uniform(0.36, 0.46) * (0.75 + 0.35 * side)
        pts = []
        for t in np.linspace(0, 1, 9):
            px = top[0] + np.cos(a) * L * t
            py = top[1] + np.sin(a) * L * t * (1 - 0.55 * side) + side ** 1.5 * L * t * t * 0.95
            pts.append((px * k, py * k))
        d.line(pts, fill=255, width=max(1, int(wd * (0.55 + 0.25 * (1 - side)) * k)), joint='curve')
    d.ellipse([(top[0] - h * 0.035) * k, (top[1] - h * 0.03) * k, (top[0] + h * 0.035) * k, (top[1] + h * 0.04) * k], fill=255)


def sc_nile(N, seed):
    """Feluccas with white sails on the Nile at sunset: the sun low over the far bank of palms and low houses, the sky
    mirrored in the river and broken by long ripples, a glitter path under the sun."""
    u, v = dk_uv(N)
    r = rng(seed)
    hz = 0.62
    su, sv, sr = 0.70, 0.555, 0.050
    sky = ramp(np.clip(v / hz, 0, 1), [(0.0, hexc('7C77A6')), (0.28, hexc('BE8BA8')), (0.55, hexc('EC9C86')),
                                        (0.80, hexc('F8BF7D')), (1.0, hexc('FFDC9E'))])
    d = np.hypot(u - su, (v - sv) * 1.1)
    sky = sky + (np.exp(-(d / 0.075) ** 2) * 0.55 + np.exp(-(d / 0.25) ** 2) * 0.22)[..., None] * np.array([1.0, 0.80, 0.48], F)
    st = dk_streaks(N, 8, seed + 1, 7)
    cm = np.clip((st - 0.53) / 0.10, 0, 1) * np.exp(-((v - 0.27) / 0.12) ** 2)
    sky = sky * (1 - 0.40 * cm)[..., None] + (0.40 * cm)[..., None] * C('#FFC9A6')
    cm2 = np.clip((dk_streaks(N, 12, seed + 4, 9) - 0.58) / 0.08, 0, 1) * np.exp(-((v - 0.45) / 0.05) ** 2)
    sky = sky * (1 - 0.30 * cm2)[..., None] + (0.30 * cm2)[..., None] * C('#C98798')
    sun = np.clip((sr - d) * N * 0.6 + 0.5, 0, 1)
    sky = dk_mix(sky, np.zeros_like(sky) + C('#FFF6E0'), sun)
    img = sky.copy()

    # the far bank: palms and low houses in a warm haze
    def bank(dr, k):
        x = -0.02
        while x < 1.02:
            w_ = r.uniform(0.025, 0.07)
            h_ = r.uniform(0.006, 0.026) * (1.0 if r.random() < 0.7 else 0.4)
            dr.rectangle([x * k, (hz - h_) * k, (x + w_) * k, (hz + 0.01) * k], fill=255)
            x += w_ * r.uniform(0.6, 1.0)
        for px, ph, pl in ((0.05, 0.115, 0.010), (0.115, 0.085, -0.006), (0.47, 0.105, -0.008), (0.90, 0.12, -0.010), (0.965, 0.09, 0.006)):
            sc_palm(dr, k, px, hz, ph, pl, seed + int(px * 100), 0.0075)
        # a low line of trees along the bank
        x = -0.02
        while x < 1.02:
            rw = r.uniform(0.018, 0.035)
            rh = r.uniform(0.012, 0.024)
            dr.ellipse([(x - rw) * k, (hz - rh * 1.6) * k, (x + rw) * k, (hz + rh * 0.4) * k], fill=255)
            x += rw * r.uniform(0.9, 1.6)
    bm = dk_draw(N, bank)
    bcol = dk_mix(np.zeros((N, N, 3), F) + C('#5E3D56'), sky, 0.22 + 0.25 * np.exp(-((u - su) / 0.25) ** 2))
    img = dk_mix(img, bcol, bm)
    # the river
    rip = dk_streaks(N, 30, seed + 2, 12) - 0.5
    depth = np.clip(v - hz, 0, 1)
    vm = np.clip(2 * hz - v + rip * 0.06 * depth, 0.0, hz - 0.002)
    um = u + rip * 0.015
    refl = dk_sample(img, um, vm)
    water = refl * np.array([0.82, 0.70, 0.70], F) * (0.94 + 0.20 * rip)[..., None]
    water = water * (1 - 0.30 * np.clip(depth / 0.38, 0, 1))[..., None]
    wpath = 0.012 + 0.20 * depth
    spark = np.clip((dk_streaks(N, 46, seed + 3, 14) - 0.52) / 0.12, 0, 1)
    gl = np.exp(-((u - su + 0.03 * rip) / wpath) ** 2) * spark
    water = water + (gl * 0.85)[..., None] * C('#FFE3A8')
    img = np.where((v > hz)[..., None], water, img)
    img = dk_mix(img, sky * 0.9, np.exp(-((v - hz) / 0.004) ** 2) * 0.5)        # a bright seam at the water line

    # the feluccas
    def boat(cx, wl, s, sd):
        hull = [(cx - 0.17 * s, wl - 0.024 * s), (cx + 0.16 * s, wl - 0.046 * s), (cx + 0.13 * s, wl + 0.004 * s),
                (cx - 0.13 * s, wl + 0.010 * s)]
        luff = dk_bez((cx + 0.10 * s, wl - 0.034 * s), (cx + 0.02 * s, wl - 0.30 * s), (cx - 0.12 * s, wl - 0.47 * s))
        leech = dk_bez((cx - 0.12 * s, wl - 0.47 * s), (cx - 0.085 * s, wl - 0.24 * s), (cx - 0.150 * s, wl - 0.048 * s))
        foot = dk_bez((cx - 0.150 * s, wl - 0.048 * s), (cx - 0.02 * s, wl - 0.026 * s), (cx + 0.10 * s, wl - 0.034 * s))
        sail = dk_poly(N, luff + leech[1:] + foot[1:])
        hm = dk_poly(N, hull)
        mast = dk_draw(N, lambda dr, k: dr.line([((cx - 0.012 * s) * k, (wl - 0.01 * s) * k), ((cx - 0.012 * s) * k, (wl - 0.33 * s) * k)],
                                                 fill=255, width=max(1, int(0.006 * s * k))))
        yard = dk_draw(N, lambda dr, k: dr.line([((cx + 0.125 * s) * k, (wl - 0.012 * s) * k), ((cx + 0.02 * s) * k, (wl - 0.30 * s) * k),
                                                  ((cx - 0.135 * s) * k, (wl - 0.495 * s) * k)], fill=255, width=max(1, int(0.0055 * s * k)), joint='curve'))
        band = dk_poly(N, [(cx - 0.17 * s, wl - 0.024 * s), (cx + 0.16 * s, wl - 0.046 * s), (cx + 0.155 * s, wl - 0.034 * s),
                           (cx - 0.165 * s, wl - 0.013 * s)])
        # the sail glows with the low sun behind it: creamy toward the luff, warmer and a little shaded toward the leech
        lu = (u - (cx - 0.13 * s)) / (0.23 * s)
        sc = ramp(np.clip(lu, 0, 1), [(0.0, hexc('EBC3A3')), (0.35, hexc('F8DCC0')), (0.75, hexc('FFF0DC')), (1.0, hexc('FFF8EC'))])
        seams = np.exp(-((np.mod((u - cx) / s * 60 + (v - wl) / s * 14, 1.0) - 0.5) / 0.07) ** 2) * 0.05
        belly = np.exp(-((lu - 0.28) / 0.16) ** 2) * 0.07
        sc = sc * (1 - seams - belly)[..., None]
        col = np.zeros((N, N, 3), F) + C('#3A2631')
        col = dk_mix(col, np.zeros_like(col) + C('#3F7D86'), band * 0.85)
        lay_a = np.clip(hm + mast * 0.95, 0, 1)
        col = dk_mix(col, sc, sail)
        lay_a = np.maximum(lay_a, sail)
        col = dk_mix(col, np.zeros_like(col) + C('#4A3236'), yard)
        lay_a = np.maximum(lay_a, yard)
        return col, lay_a
    for cx, wl, s, sd in ((0.86, 0.668, 0.46, 1), (0.33, 0.815, 1.0, 2)):
        col, a = boat(cx, wl, s, sd)
        # its reflection, broken by the ripples
        vv = np.clip(2 * wl - v + rip * 0.05 * np.clip(v - wl, 0, 1), 0, 1)
        rc = dk_sample(col, u + rip * 0.02 * s, vv)
        ra = dk_sample(a, u + rip * 0.02 * s, vv) * (v > wl) * np.exp(-np.clip(v - wl, 0, 1) / (0.22 * s)) * 0.55
        img = dk_mix(img, rc * np.array([0.72, 0.64, 0.66], F), ra)
        img = dk_mix(img, col, a)
    return img


def sc_giza(N, seed):
    """The pyramids at blue hour: an indigo sky warming to the last of the afterglow on the horizon, a thin crescent
    moon and the first stars, the faces of the pyramids lit by the glow on one side and in deep blue shade on the
    other, the lights of the town small and warm at the foot of the plateau."""
    u, v = dk_uv(N)
    r = rng(seed)
    hz = 0.775
    sky = ramp(np.clip(v / hz, 0, 1), [(0.0, hexc('18204E')), (0.36, hexc('2C407F')), (0.64, hexc('6578B0')),
                                        (0.84, hexc('B394B6')), (1.0, hexc('F2B793'))])
    g = np.exp(-(((u - 0.18) / 0.5) ** 2 + ((v - hz) / 0.11) ** 2))
    sky = sky + g[..., None] * 0.22 * C('#FFB487')
    st = np.zeros((N, N), F)
    for _ in range(26):
        x_, y_ = r.uniform(0.02, 0.98), r.uniform(0.03, 0.46)
        st[min(N - 1, int(y_ * N)), min(N - 1, int(x_ * N))] += r.uniform(0.3, 1.0) ** 2 * (1.2 - y_)
    sg = N / 528 * 1.2
    st = blur(st, sg) * (2 * np.pi * sg * sg) * 0.9
    sky = sky + st[..., None] * C('#FFF3DA')
    mx, my, mr = 0.77, 0.19, 0.054
    d1 = np.hypot(u - mx, v - my)
    d2 = np.hypot(u - (mx + 0.021), v - (my - 0.014))
    e = N * 0.6
    moon = np.clip((mr - d1) * e + 0.5, 0, 1) * np.clip((d2 - mr * 0.96) * e + 0.5, 0, 1)
    sky = sky + (np.exp(-(d1 / 0.11) ** 2) * 0.13)[..., None] * C('#C9D3F2')
    sky = dk_mix(sky, np.zeros_like(sky) + C('#FFF5DE'), moon)
    img = sky
    hz_col = sky[int(hz * N) - 3:int(hz * N) - 1].mean(axis=(0, 1))
    courses = 0.5 + 0.5 * np.cos(v / 0.0125 * 2 * np.pi)

    def pyramid(img, A, Lb, Fr, Rb, lit, shade, haze, sd):
        la = dk_poly(N, [A, Lb, Fr])
        ra = dk_poly(N, [A, Fr, Rb])
        tv = np.clip((v - A[1]) / (Fr[1] - A[1]), 0, 1)
        lc = dk_mix(np.zeros((N, N, 3), F) + C(lit) * 1.04, np.zeros((N, N, 3), F) + C(lit) * 0.80, tv)
        rc = dk_mix(np.zeros((N, N, 3), F) + C(shade) * 1.08, np.zeros((N, N, 3), F) + C(shade) * 0.86, tv)
        tex = (1 - 0.03 * courses - 0.06 * (fbm(N, N, 22, 3, sd) - 0.5))[..., None]
        lc, rc = lc * tex, rc * tex
        lc, rc = dk_mix(lc, np.zeros_like(lc) + hz_col, haze), dk_mix(rc, np.zeros_like(rc) + hz_col, haze * 0.8)
        img = dk_mix(img, lc, la)
        img = dk_mix(img, rc, ra)
        ridge = A[0] + (Fr[0] - A[0]) * tv
        edge = np.clip(1 - np.abs(u - ridge) * N / 1.6, 0, 1) * (v > A[1]) * (v < Fr[1])
        return dk_mix(img, np.zeros_like(img) + C(lit) * 1.15, edge * 0.30)
    img = pyramid(img, (0.075, 0.665), (-0.05, hz + 0.003), (0.10, hz + 0.012), (0.19, hz + 0.003), '#8F7486', '#2D3565', 0.40, seed + 1)
    img = pyramid(img, (0.80, 0.50), (0.56, hz + 0.003), (0.86, hz + 0.018), (1.03, hz + 0.003), '#957A8C', '#2C3463', 0.24, seed + 2)
    img = pyramid(img, (0.40, 0.39), (0.09, hz + 0.004), (0.49, hz + 0.034), (0.77, hz + 0.004), '#A3828F', '#2A3260', 0.05, seed + 3)
    # the desert in the dusk, a soft crest lit by the afterglow, and the town's lights along the foot
    crest = hz + 0.040 + 0.012 * np.sin(u * 4.2 + 0.6) + 0.006 * np.sin(u * 11 + 2.0)
    gnd = ramp(np.clip((v - crest) / (1 - crest), 0, 1), [(0.0, hexc('4A4466')), (0.3, hexc('34324F')), (1.0, hexc('1F203C'))])
    gnd = gnd * (0.95 + 0.08 * (fbm(N, N, 9, 3, seed + 5) - 0.5))[..., None]
    gm = np.clip((v - crest) * N * 0.6 + 0.5, 0, 1)
    flat = np.clip((v - hz - 0.012) * N * 0.6 + 0.5, 0, 1) * (1 - gm)
    img = dk_mix(img, np.zeros_like(img) + C('#3B3A5C'), flat)
    img = dk_mix(img, gnd, gm)
    img = dk_mix(img, img * 1.35 + 0.02, np.exp(-((v - crest - 0.002) / 0.003) ** 2) * 0.6 * (u < 0.7))
    lights = np.zeros((N, N), F)
    for _ in range(55):
        x_ = r.uniform(0.0, 1.0)
        y_ = hz + 0.016 + 0.018 * r.random() ** 2
        if y_ < float(np.interp(x_, np.linspace(0, 1, N), crest[0])) - 0.004:
            lights[min(N - 1, int(y_ * N)), min(N - 1, int(x_ * N))] += r.uniform(0.3, 1.0)
    sg = N / 528 * 0.7
    lp = blur(lights, sg) * (2 * np.pi * sg * sg)
    halo = blur(lights, sg * 9) * (2 * np.pi * (sg * 9) ** 2) * 0.035
    img = img + (lp * 0.9)[..., None] * C('#FFD08A') + halo[..., None] * C('#FF9F52')
    return img


def sc_sahel(N, seed):
    """The North Coast: a pale summer sky, the sea in bands from deep blue to turquoise to clear aqua over white sand,
    a lace of surf, and a coral-and-white beach umbrella, its domed canopy seen from just under its rim, with a
    striped towel in its shade."""
    u, v = dk_uv(N)
    hz = 0.36
    sky = ramp(np.clip(v / hz, 0, 1), [(0.0, hexc('86C6E3')), (0.65, hexc('BEE3F0')), (1.0, hexc('E6F5F4'))])
    wisp = np.clip((dk_streaks(N, 7, seed + 1, 6) - 0.55) / 0.15, 0, 1) * np.exp(-((v - 0.15) / 0.07) ** 2)
    sky = dk_mix(sky, np.zeros_like(sky) + C('#F7FBFB'), wisp * 0.6)
    shore = 0.625 + 0.018 * np.sin(u * 6.5 + 0.8) + 0.010 * np.sin(u * 17 + 2.0)
    ts = np.clip((v - hz) / (shore - hz), 0, 1)
    sea = ramp(ts, [(0.0, hexc('1D6797')), (0.10, hexc('2088AE')), (0.40, hexc('22B2BC')), (0.75, hexc('63D7CC')), (1.0, hexc('B6EEDD'))])
    wv = dk_streaks(N, 34, seed + 2, 10) - 0.5
    sea = sea * (1 + 0.10 * wv * (0.4 + ts))[..., None]
    glint = np.clip((dk_streaks(N, 70, seed + 3, 6) - 0.70) / 0.08, 0, 1) * (ts < 0.55) * np.exp(-((u - 0.62) / 0.35) ** 2)
    sea = sea + (glint * 0.55)[..., None]
    img = np.where((v > hz)[..., None], sea, sky)
    sand = ramp(np.clip((v - shore) / (1 - shore), 0, 1), [(0.0, hexc('E0CFB2')), (0.12, hexc('F3E7D3')), (1.0, hexc('ECDAC0'))])
    sand = sand * (1 + 0.025 * (fbm(N, N, 50, 2, seed + 4) - 0.5) + 0.05 * (fbm(N, N, 6, 3, seed + 5) - 0.5))[..., None]
    wet = np.exp(-np.clip(v - shore, 0, 1) / 0.03)
    sand = dk_mix(sand, np.zeros_like(sand) + C('#CFE0DC'), wet * 0.35)
    landm = np.clip((v - shore) * N * 0.6 + 0.5, 0, 1)
    img = dk_mix(img, sand, landm)
    lace = np.clip((fbm(N, N, 40, 3, seed + 6) - 0.45) / 0.1, 0, 1)
    foam = np.exp(-((v - shore + 0.006) / 0.007) ** 2) + 0.6 * lace * np.exp(-((v - shore + 0.025) / 0.016) ** 2)
    img = dk_mix(img, np.zeros_like(img) + C('#FBFEFC'), np.clip(foam, 0, 1) * 0.9)
    # the umbrella's shade, and a towel in it
    sh = np.exp(-(((u - 0.56) / 0.21) ** 2 + ((v - 0.845) / 0.045) ** 2) ** 2)
    tw = [(0.33, 0.815), (0.63, 0.80), (0.70, 0.885), (0.29, 0.905)]
    tm = dk_poly(N, tw)
    stripe = (np.mod((v - 0.80 - 0.06 * (u - 0.30)) / 0.0215, 1.0) < 0.5).astype(F)
    tcol = dk_mix(np.zeros((N, N, 3), F) + C('#F4BE45'), np.zeros((N, N, 3), F) + C('#FFF7EA'), stripe)
    img = dk_mix(img, tcol, tm)
    img = img * (1 - 0.24 * sh)[..., None] * (1 - 0.07 * sh[..., None] * np.array([1.0, 0.6, -0.4], F))
    # the canopy: a spherical cap of eight gores, scalloped between its ribs, tipped a little, seen from just below
    cxs, cys, Rs, tilt, el = 0.475, 0.585, 0.255, np.radians(-9.0), -0.12
    du, dv_ = (u - cxs) / Rs, (v - cys) / Rs
    ct, st_ = np.cos(-tilt), np.sin(-tilt)
    sx = du * ct - dv_ * st_
    sy = -(du * st_ + dv_ * ct)
    q = np.sqrt(np.clip(1 - sx * sx - sy * sy, 0, 1))
    inside = (sx * sx + sy * sy) < 1
    se, ce = np.sin(el), np.cos(el)
    p1 = np.stack([sx, -sy * se + q * ce, sy * ce + q * se], -1)
    p2 = np.stack([sx, -sy * se - q * ce, sy * ce - q * se], -1)
    gore = 2 * np.pi / 8

    def hem(p):
        ph = np.arctan2(p[..., 1], p[..., 0]) + 0.21
        fr = np.mod(ph / gore, 1.0)
        return 0.52 + 0.05 * np.sin(np.pi * fr), ph, fr
    z1, ph1, fr1 = hem(p1)
    z2, ph2, _ = hem(p2)
    outer = inside & (p1[..., 2] >= z1)
    inner = inside & ~outer & (p2[..., 2] >= z2)
    Ls = dk_unit((-0.55, 0.40, 0.73))
    lum_o = 0.40 + 0.66 * np.clip(dk_dot(p1, Ls), 0, 1)
    ga = (np.floor(ph1 / gore) % 2).astype(F)
    gb = (np.floor(ph2 / gore) % 2).astype(F)
    red, white = C('#EC5D48'), C('#FFF6EA')
    co = dk_mix(np.zeros((N, N, 3), F) + red, np.zeros((N, N, 3), F) + white, ga) * lum_o[..., None]
    seam = np.exp(-(np.minimum(fr1, 1 - fr1) / 0.012) ** 2) * 0.12
    co = co * (1 - seam)[..., None]
    co = co * (1 - 0.10 * dk_ss(0.62, 0.52, p1[..., 2]))[..., None]
    ci = dk_mix(np.zeros((N, N, 3), F) + C('#B2412F'), np.zeros((N, N, 3), F) + C('#E9D6BE'), gb) * 0.82
    col = np.where(outer[..., None], co, np.where(inner[..., None], ci, img))
    edge_a = np.clip((1 - np.sqrt(np.clip(sx * sx + sy * sy, 0, 4))) * Rs * N * 0.7 + 0.5, 0, 1)
    cov = (outer | inner).astype(F)
    cov = blur(cov, 0.5) * np.where(inside, edge_a, 0)
    # the pole first, from the middle of the hem to the sand, then the canopy over it
    top = (cxs - Rs * 0.52 * np.sin(-tilt), cys - Rs * 0.50 * np.cos(tilt))
    bot = (top[0] - (0.86 - top[1]) * np.tan(tilt), 0.86)
    pm = dk_draw(N, lambda d, k: d.line([(top[0] * k, top[1] * k), (bot[0] * k, bot[1] * k)], fill=255, width=max(1, int(0.009 * k))))
    pmd = dk_draw(N, lambda d, k: d.line([((top[0] + 0.003) * k, top[1] * k), ((bot[0] + 0.003) * k, bot[1] * k)], fill=255, width=max(1, int(0.003 * k))))
    img = dk_mix(img, np.zeros_like(img) + C('#F2EDE4'), pm)
    img = dk_mix(img, np.zeros_like(img) + C('#A39686'), pmd)
    img = dk_mix(img, col, cov)
    return img


def sc_tea(N, seed):
    """A glass of tea with mint on an old marble café table: the café behind out of focus (warm lamps as soft discs, a
    bright doorway), afternoon light from the left, amber tea glowing in the slim glass, steam, and the glass's shadow
    on the marble with an amber caustic in it."""
    u, v = dk_uv(N)
    r = rng(seed)
    bg = ramp(np.clip(v / 0.62, 0, 1), [(0.0, hexc('4C3426')), (0.6, hexc('6A4831')), (1.0, hexc('86613F'))])
    door = np.exp(-(((u - 0.06) / 0.13) ** 2 + ((v - 0.25) / 0.30) ** 4))
    bg = dk_mix(bg, np.zeros_like(bg) + C('#F3D9AE'), door * 0.85)
    plant = np.clip((fbm(N, N, 6, 3, seed + 1) - 0.42) / 0.2, 0, 1) * np.exp(-(((u - 0.92) / 0.14) ** 2 + ((v - 0.30) / 0.22) ** 2))
    bg = dk_mix(bg, np.zeros_like(bg) + C('#4F5B2E'), plant * 0.7)
    for i in range(16):
        bx, by = r.uniform(0.15, 1.0), r.uniform(0.02, 0.52)
        br = r.uniform(0.025, 0.065)
        d = np.hypot(u - bx, v - by)
        disc = np.clip((br - d) * N * 0.25 + 0.5, 0, 1)
        ring = np.exp(-((d - br * 0.92) / (br * 0.12)) ** 2) * disc
        col = C(['#F7C77E', '#F2B062', '#FFE2AE', '#E89A55'][i % 4])
        bg = bg + (disc * 0.6 + ring * 0.4)[..., None] * col * r.uniform(0.18, 0.45)
    img = bg
    # the marble table top, receding, lit from the left
    tb = 0.605
    tv = np.clip((v - tb) / (1 - tb), 0, 1)
    vein_u = (u - 0.5) / (0.55 + 0.45 * tv)
    vw = fbm(N, N, 4, 4, seed + 2)
    veins = np.exp(-((np.mod(vein_u * 1.6 + tv * 1.1 + 2.2 * vw, 1.0) - 0.5) / 0.022) ** 2)
    veins2 = np.exp(-((np.mod(vein_u * 3.6 - tv * 1.5 + 2.4 * fbm(N, N, 7, 3, seed + 3), 1.0) - 0.5) / 0.018) ** 2) * 0.5
    marble = np.zeros((N, N, 3), F) + C('#EEE8DE')
    marble = dk_mix(marble, np.zeros_like(marble) + C('#B9B0A6'), np.clip(veins * 0.22 + veins2 * 0.12, 0, 1))
    marble = marble * (0.95 + 0.05 * fbm(N, N, 10, 2, seed + 4))[..., None]
    sun = 1.05 - 0.28 * np.clip(u, 0, 1) - 0.10 * tv
    marble = marble * sun[..., None] * np.array([1.0, 0.95, 0.86], F)
    tm = np.clip((v - tb) * N * 0.6 + 0.5, 0, 1)
    img = dk_mix(img, marble, tm)
    img = dk_mix(img, img * 1.15, np.exp(-((v - tb - 0.004) / 0.004) ** 2) * 0.6)
    # the glass: a slim tea glass, a little flared, on a thick foot
    gx, gt, gb = 0.52, 0.43, 0.865

    def half(vy):
        t_ = np.clip((vy - gt) / (gb - gt), 0, 1)
        return 0.112 - 0.024 * t_ + 0.004 * np.sin(np.pi * t_)
    hwv = half(v)
    du, dv = u - (gx + 0.20), v - (gb - 0.002)
    shd = np.exp(-((du / 0.18) ** 2 + (dv / 0.024) ** 2) ** 1.5) * (u > gx - 0.03)
    img = img * (1 - 0.45 * shd * tm)[..., None]
    caus = np.exp(-(((u - (gx + 0.13)) / 0.055) ** 2 + ((v - (gb - 0.003)) / 0.011) ** 2))
    img = img + (caus * 0.60 * tm)[..., None] * C('#F7A23C')
    inside = (np.abs(u - gx) < hwv) & (v > gt) & (v < gb)
    gm = np.clip((hwv - np.abs(u - gx)) * N * 0.6 + 0.5, 0, 1) * np.clip((v - gt) * N * 0.6 + 0.5, 0, 1) * np.clip((gb - v) * N * 0.6 + 0.5, 0, 1)
    xr = np.clip((u - gx) / hwv, -1, 1)
    seen = dk_sample(img, gx - xr * hwv * 0.8, v)                       # the view behind, flipped by the glass
    tea_t = 0.505
    ell = 0.017
    tea_top = tea_t + ell * np.sqrt(np.clip(1 - xr ** 2, 0, 1))
    tea = (v > tea_top) & inside & (v < gb - 0.04)
    depth = np.clip((v - tea_t) / (gb - 0.04 - tea_t), 0, 1)
    tcol = ramp(np.clip(np.abs(xr) * 0.8 + depth * 0.35, 0, 1), [(0.0, hexc('E8992F')), (0.45, hexc('C46A1A')), (0.85, hexc('8A3C10')), (1.0, hexc('5E260C'))])
    tcol = tcol * (0.85 + 0.30 * np.clip(xr * 0.5 + 0.5, 0, 1))[..., None]
    tcol = tcol + (np.exp(-((xr - 0.40) / 0.30) ** 2) * np.exp(-((v - 0.70) / 0.12) ** 2) * 0.32)[..., None] * C('#FFC46A')
    tcol = dk_mix(tcol, seen * np.array([1.0, 0.55, 0.20], F), 0.18)
    sub = blur(dk_draw(N, lambda d, k: [d.ellipse([(x0 - 0.03) * k, (y0 - 0.015) * k, (x0 + 0.03) * k, (y0 + 0.015) * k], fill=255)
                                        for x0, y0 in ((gx - 0.02, 0.62), (gx + 0.03, 0.70))]), N * 0.006)
    tcol = dk_mix(tcol, tcol * np.array([0.62, 0.70, 0.35], F), sub * 0.55)
    glass = seen * 0.90 + 0.05
    glass = np.where(tea[..., None], tcol, glass)
    surf = np.exp(-((v - tea_top) / 0.0035) ** 2) * inside
    glass = dk_mix(glass, np.zeros_like(glass) + C('#F7CB86'), surf * 0.75)
    foot = (v > gb - 0.04) & inside
    fcol = seen * 0.75 + 0.18 + (np.exp(-((xr + 0.3) / 0.25) ** 2) * 0.25)[..., None] + (np.exp(-((v - (gb - 0.02)) / 0.006) ** 2) * 0.2)[..., None]
    glass = np.where(foot[..., None], fcol, glass)
    edge = np.clip((np.abs(xr) - 0.84) / 0.16, 0, 1)
    glass = glass * (1 - 0.30 * edge)[..., None] + (edge * 0.10)[..., None]
    hl = np.exp(-((xr + 0.60) / 0.075) ** 2) * dk_ss(gt + 0.01, gt + 0.07, v) * dk_ss(gb - 0.005, gb - 0.06, v)
    hl2 = np.exp(-((xr - 0.84) / 0.035) ** 2) * dk_ss(gt, gt + 0.1, v) * 0.7
    glass = glass + ((hl * 0.70 + hl2 * 0.40) * inside)[..., None]
    img = dk_mix(img, glass, gm)
    rim = np.exp(-((np.hypot((u - gx) / 0.112, (v - gt) / 0.016) - 1.0) / 0.08) ** 2) * (np.abs(u - gx) < 0.114)
    img = img + (rim * 0.45)[..., None]

    # a sprig of mint standing in the glass, leaning on its rim
    def leaf(cx, cy, L, wd, ang):
        ca, sa = np.cos(ang), np.sin(ang)
        pts = []
        for t_ in np.linspace(0, 1, 16):
            w_ = wd * np.sin(np.pi * t_ ** 0.8) ** 0.9 * (1 + 0.08 * np.sin(t_ * 30))
            pts.append((cx + ca * L * t_ - sa * w_, cy + sa * L * t_ + ca * w_))
        for t_ in np.linspace(1, 0, 16):
            w_ = wd * np.sin(np.pi * t_ ** 0.8) ** 0.9 * (1 + 0.08 * np.sin(t_ * 30 + 1))
            pts.append((cx + ca * L * t_ + sa * w_, cy + sa * L * t_ - ca * w_))
        return pts
    stem_pts = [(gx + 0.0, 0.64), (gx + 0.02, 0.47), (gx + 0.045, 0.36), (gx + 0.06, 0.29)]
    stem = dk_draw(N, lambda d, k: d.line([(x * k, y * k) for x, y in stem_pts], fill=255, width=max(1, int(0.007 * k)), joint='curve'))
    img = dk_mix(img, np.zeros_like(img) + C('#5F7A34'), stem * (v < tea_t + 0.005))
    img = dk_mix(img, img * np.array([0.6, 0.62, 0.3], F), stem * (v >= tea_t + 0.005) * 0.6)
    for (cx, cy, L, wd, ang, c1) in ((gx + 0.05, 0.315, 0.085, 0.028, -2.55, '#4C9645'), (gx + 0.055, 0.30, 0.08, 0.026, -0.55, '#3E863C'),
                                     (gx + 0.035, 0.37, 0.075, 0.025, -2.85, '#5AA64E'), (gx + 0.04, 0.385, 0.07, 0.024, -0.2, '#468F40'),
                                     (gx + 0.06, 0.29, 0.055, 0.019, -1.75, '#6DB85C')):
        lm = dk_poly(N, leaf(cx, cy, L, wd, ang))
        ca, sa = np.cos(ang), np.sin(ang)
        lu = ((u - cx) * ca + (v - cy) * sa) / L
        lv = (-(u - cx) * sa + (v - cy) * ca) / wd
        lc = np.zeros((N, N, 3), F) + C(c1)
        lc = lc * (0.80 + 0.35 * np.clip(-lv * 0.5 + 0.5, 0, 1))[..., None] * (1.06 - 0.12 * np.clip(u - gx, 0, 1) * 5)[..., None]
        vein = np.exp(-(lv / 0.08) ** 2) + 0.6 * np.exp(-((np.mod(lu * 5 - np.abs(lv) * 0.9, 1.0) - 0.5) / 0.08) ** 2) * (np.abs(lv) < 0.8)
        lc = dk_mix(lc, lc * 1.30, np.clip(vein, 0, 1) * 0.40)
        img = dk_mix(img, lc, lm)

    def steam(d, k):
        for ox, ph in ((0.0, 0.0), (0.045, 1.7)):
            pts = [((gx - 0.06 + ox + 0.03 * np.sin(t_ * 9 + ph)) * k, (0.40 - t_ * 0.30) * k) for t_ in np.linspace(0, 1, 30)]
            d.line(pts, fill=255, width=max(1, int(0.016 * k)), joint='curve')
    sm = blur(dk_draw(N, steam), N * 0.012) * np.exp(-((v - 0.24) / 0.11) ** 2)
    img = img + (sm * 0.32)[..., None] * C('#FFF4E4')
    return img


def sc_cat(N, seed):
    """An Egyptian street cat asleep on a sunny windowsill: a ginger tabby curled into a loaf on the stone sill, its
    tail wrapped round its paws, in front of an old louvred shutter in faded green; the afternoon sun from the left
    lays its shadow on the slats."""
    u, v = dk_uv(N)
    # the shutter: a frame and louvres, each slat lit along its top and shaded under its lip
    sill_t, sill_f, sill_b = 0.70, 0.775, 0.835
    sh_col = np.zeros((N, N, 3), F) + C('#7FA287')
    pitch = 0.042
    fr = np.mod(v / pitch, 1.0)
    slat = 0.90 + 0.16 * fr - 0.30 * np.exp(-(fr / 0.10) ** 2) - 0.12 * np.exp(-((fr - 1) / 0.06) ** 2)
    stile = (u < 0.06) | (u > 0.94) | (np.abs(u - 0.5) < 0.022) | (v < 0.035)
    sh_col = sh_col * np.where(stile, 0.98 + 0.04 * (fbm(N, N, 20, 2, seed) - 0.5), slat)[..., None]
    sh_col = sh_col * (1 - 0.16 * np.exp(-((np.abs(u - 0.5) - 0.022) / 0.006) ** 2) * (v < sill_t))[..., None]
    wear = np.clip((fbm(N, N, 26, 4, seed + 1) - 0.68) / 0.10, 0, 1)
    sh_col = dk_mix(sh_col, np.zeros_like(sh_col) + C('#C9C0A2'), wear * 0.40)
    sh_col = sh_col * (1.08 - 0.30 * u)[..., None] * np.array([1.0, 0.98, 0.92], F)
    img = sh_col
    # the sill: its top in sun, its front in shade, the wall under it
    top = (v >= sill_t) & (v < sill_f)
    front = (v >= sill_f) & (v < sill_b)
    stone = np.zeros((N, N, 3), F) + C('#EADCC2')
    stone = stone * (0.94 + 0.08 * fbm(N, N, 18, 3, seed + 2))[..., None] * (1.06 - 0.20 * u)[..., None]
    img = np.where(top[..., None], stone, img)
    img = np.where(front[..., None], stone * 0.72 * np.array([0.98, 0.95, 1.0], F), img)
    wall = np.zeros((N, N, 3), F) + C('#E2B27A')
    wall = wall * (0.92 + 0.10 * fbm(N, N, 8, 3, seed + 3))[..., None] * (1.04 - 0.22 * u)[..., None]
    img = np.where((v >= sill_b)[..., None], wall * (0.80 + 0.2 * dk_ss(sill_b, sill_b + 0.08, v))[..., None], img)
    img = dk_mix(img, img * 1.18, np.exp(-((v - sill_f) / 0.004) ** 2) * 0.8)
    # the cat, as one rounded body: a loaf, the head turned toward us, ears up, the tail wrapped round the front
    def cat(d, k):
        d.ellipse([0.33 * k, 0.505 * k, 0.80 * k, 0.745 * k], fill=255)                       # body
        d.ellipse([0.205 * k, 0.41 * k, 0.435 * k, 0.615 * k], fill=255)                      # head
        d.polygon([(0.224 * k, 0.468 * k), (0.236 * k, 0.372 * k), (0.300 * k, 0.428 * k)], fill=255)   # ears
        d.polygon([(0.340 * k, 0.428 * k), (0.404 * k, 0.372 * k), (0.416 * k, 0.468 * k)], fill=255)
        d.ellipse([0.25 * k, 0.53 * k, 0.45 * k, 0.70 * k], fill=255)                        # chest
        d.line([(0.80 * k, 0.70 * k), (0.70 * k, 0.742 * k), (0.52 * k, 0.75 * k), (0.36 * k, 0.742 * k), (0.30 * k, 0.715 * k)],
               fill=255, width=int(0.05 * k), joint='curve')
    cm = dk_draw(N, cat)
    dist = cv2.distanceTransform((cm > 0.5).astype(np.uint8), cv2.DIST_L2, 5).astype(F) / N
    hgt = np.sqrt(np.clip(dist / 0.09, 0, 1)) * 0.09 + 0.25 * np.clip(dist, 0, 0.12)
    n = dk_normals(blur(hgt, N * 0.006) * N, 1.0)
    Ls = dk_unit((-0.62, -0.40, 0.68))
    ndl = np.clip(dk_dot(n, Ls), 0, 1)
    # its shadow, thrown right onto the shutter and the sill
    shadow = blur(np.roll(np.roll(cm, int(N * 0.07), 1), int(N * 0.012), 0), N * 0.014)
    img = img * (1 - 0.42 * shadow * (1 - cm))[..., None] * (1 - 0.05 * shadow[..., None] * np.array([1.0, 0.4, -0.6], F))
    # fur: ginger with darker tabby bands, a cream bib and paws
    bands = np.sin((u * 30 + 3.2 * fbm(N, N, 5, 3, seed + 4) + 0.9 * np.abs(v - 0.62) * 10) * np.pi)
    stripe = np.clip((bands - 0.25) / 0.5, 0, 1) * dk_ss(0.70, 0.56, v) * (u > 0.40)
    head_str = np.exp(-((np.mod((u - 0.296) / 0.024, 1.0) - 0.5) / 0.16) ** 2) * (np.abs(u - 0.32) < 0.036) * dk_ss(0.485, 0.44, v) * (v > 0.425)
    fur = np.zeros((N, N, 3), F) + C('#E09245')
    fur = dk_mix(fur, np.zeros_like(fur) + C('#B6652A'), np.clip(stripe * 0.75 + head_str * 0.30, 0, 1))
    bib = np.exp(-(((u - 0.335) / 0.075) ** 2 + ((v - 0.635) / 0.075) ** 2) ** 2)
    paws = np.exp(-(((u - 0.32) / 0.045) ** 2 + ((v - 0.725) / 0.02) ** 2)) + np.exp(-(((u - 0.39) / 0.045) ** 2 + ((v - 0.73) / 0.02) ** 2))
    muzzle = np.exp(-(((u - 0.315) / 0.04) ** 2 + ((v - 0.55) / 0.028) ** 2))
    fur = dk_mix(fur, np.zeros_like(fur) + C('#F6E7D2'), np.clip(bib + paws + muzzle * 0.9, 0, 1))
    fl = 0.36 + 0.78 * ndl
    rim = np.clip(1 - n[..., 2], 0, 1) ** 1.5 * np.clip(-n[..., 0], 0, 1) * 0.5
    col = fur * fl[..., None] + (rim * 0.45)[..., None] * C('#FFE2B0')
    hair = fbm(N, N, 90, 2, seed + 5) - 0.5
    col = col * (1 + 0.10 * hair)[..., None]
    # closed eyes, a pink nose
    face = np.zeros((N, N), F)
    for ex in (0.285, 0.355):
        dd = np.abs(np.hypot((u - ex) / 0.026, (v - 0.505) / 0.02) - 1.0) * (v > 0.505)
        face = np.maximum(face, np.clip(1 - dd / 0.16, 0, 1) * (np.abs(u - ex) < 0.022))
    col = dk_mix(col, np.zeros_like(col) + C('#5A3420'), face * 0.75)
    nose = np.exp(-(((u - 0.318) / 0.011) ** 2 + ((v - 0.548) / 0.007) ** 2))
    col = dk_mix(col, np.zeros_like(col) + C('#D98478'), nose)
    ear_in = dk_draw(N, lambda d, k: [d.polygon([(0.236 * k, 0.458 * k), (0.242 * k, 0.392 * k), (0.284 * k, 0.436 * k)], fill=255),
                                      d.polygon([(0.356 * k, 0.436 * k), (0.398 * k, 0.392 * k), (0.404 * k, 0.458 * k)], fill=255)])
    col = dk_mix(col, col * np.array([1.0, 0.72, 0.68], F), ear_in * 0.6)
    img = dk_mix(img, col, cm)
    return img


# ------------------------------------------------------------------ the prints, pegs, ticket and pin
PW, BS, BT, IM, BB = 196, 10, 12, 176, 50                  # instant print: width, side and top borders, picture, foot
PH = BT + IM + BB


def dk_rrect(X, Y, x0, y0, x1, y1, rad):
    cx, cy, hx, hy = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2
    qx, qy = np.abs(X - cx) - (hx - rad), np.abs(Y - cy) - (hy - rad)
    return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - rad


def dk_text_mask(shape, text, cx, cy, size, rot, font, ltr=False):
    S = SS
    im = Image.new('L', (shape[1], shape[0]), 0)
    d = ImageDraw.Draw(im)
    d.text((cx * S, cy * S), text, font=face(font, size * S), fill=255, anchor='mm', direction='ltr' if ltr else 'rtl', language='en' if ltr else 'ar')
    if rot:
        im = im.rotate(rot, resample=Image.BICUBIC, center=(cx * S, cy * S))
    return np.asarray(im).astype(F) / 255


def dk_print(scene, caption, seed, ang, cap=(0.0, 0.0, 25.0)):
    """An instant print: the picture in a white frame with a wide foot carrying a caption in felt-tip. It hangs with its
    top off the wall and its foot nearer it, bowed a little across, so it shades from the window side."""
    S = SS
    sp = Sprite(PW, PH)
    X, Y = sp.X, sp.Y
    alb = np.zeros(sp.shape + (3,), F) + C('#F7F3EB')
    alb = alb * (0.988 + 0.022 * fbm(*sp.shape, 7, 3, seed))[..., None]
    i0, j0 = int(round(BT * S)), int(round(BS * S))
    n_ = int(round(IM * S))
    pic = scene if scene.shape[0] == n_ else cv2.resize(scene, (n_, n_), interpolation=cv2.INTER_AREA)
    alb[i0:i0 + n_, j0:j0 + n_] = pic
    sd = dk_rrect(X, Y, BS, BT, BS + IM, BT + IM, 0.6)
    alb = alb * (1 - 0.16 * np.exp(-((sd - 0.25) / 0.45) ** 2))[..., None]   # the emulsion edge sits a hair below
    dx, rot, size = cap
    cm = dk_text_mask(sp.shape, caption, PW / 2 + dx, BT + IM + BB * 0.50, size, rot, 'ArefRuqaa-Regular')
    cm = blur(cm, 0.35 * S)
    alb = dk_mix(alb, np.zeros_like(alb) + C(INK), np.clip(cm * 1.05, 0, 0.93))
    od = dk_rrect(X, Y, 0, 0, PW, PH, 2.0)
    a = np.clip(-od * S + 0.5, 0, 1)
    u = (X - PW / 2) / (PW / 2)
    t = Y / PH
    hgt = 10.5 - 6.5 * t + 1.6 * (1 - u * u)
    n = dk_normals(hgt, 1.0 / S)
    Ll = dk_light_local(ang)
    shade = 0.62 + 0.38 * np.clip(dk_dot(n, Ll), 0, 1) / Ll[2]
    col = alb * shade[..., None]
    pm = (sd < 0).astype(F)
    sheen = np.exp(-(((X * 0.55 + Y * 0.45) - (PW * 0.30 + 14)) / 26.0) ** 2) * 0.045 * pm
    col = col + sheen[..., None]
    edge = np.exp(-((od + 0.5) / 0.6) ** 2)
    col = col * (1 - 0.12 * edge)[..., None]
    return col, a, hgt


def dk_peg(seed, ang, tone='#DDBC92'):
    """A small birch clothespin seen face on: one leg, rounded along its arrises, with its grain, and the steel spring's
    coil across it and its arm lying up the leg. Its pivot is the notch where the string runs."""
    S = SS
    LP, WP, pad = 58.0, 12.4, 3.0
    sp = Sprite(WP + 2 * pad, LP + 2 * pad)
    x = sp.X - (WP / 2 + pad)
    y = sp.Y - pad
    hw = WP / 2 * (1 - 0.14 * dk_ss(0.68 * LP, LP, y))
    rr = 2.6
    qx, qy = np.abs(x) - (hw - rr), np.abs(y - LP / 2) - (LP / 2 - rr)
    sdf = np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - rr
    a = np.clip(-sdf * S + 0.5, 0, 1)
    ins = np.clip(-sdf / 2.0, 0, 1)
    hgt = 13.0 + 2.6 * np.sqrt(np.clip(1 - (1 - ins) ** 2, 0, 1))
    r = rng(seed)
    gw = fbm(*sp.shape, 3, 3, seed) - 0.5
    grain = 0.5 + 0.5 * np.sin((x * 1.25 + 2.4 * gw + r.uniform(0, 6)) * np.pi)
    alb = np.zeros(sp.shape + (3,), F) + C(tone)
    alb = alb * (0.94 + 0.10 * (fbm(*sp.shape, 2, 2, seed + 1) - 0.5) - 0.07 * grain ** 6)[..., None]
    alb = alb * np.array([1.0, 0.985, 0.96], F) ** (grain[..., None] * 3)
    # the spring: three turns across the leg and the arm up toward the grip
    ys = 0.43 * LP
    wire = np.zeros(sp.shape, F)
    for k in (-1, 0, 1):
        dd = np.abs(y - (ys + k * 1.45 + 0.22 * x))
        wire = np.maximum(wire, np.sqrt(np.clip(1 - (dd / 0.62) ** 2, 0, 1)) * (np.abs(x) < hw + 1.1))
    dd = np.abs(x - 0.6 - 0.04 * (y - ys))
    arm = np.sqrt(np.clip(1 - (dd / 0.55) ** 2, 0, 1)) * (y > 0.12 * LP) * (y < ys)
    hook = np.sqrt(np.clip(1 - (np.abs(np.hypot(x - 1.6, y - 0.12 * LP) - 1.0) / 0.5) ** 2, 0, 1)) * (y < 0.12 * LP + 0.3) * (x > 0.4)
    steel = np.maximum(np.maximum(wire, arm), hook)
    hgt = np.maximum(hgt, (hgt + 0.9 * steel) * (steel > 0.01) + 13.0 * (steel > 0.01) * (a < 0.5))
    a = np.maximum(a, np.clip(steel * 3, 0, 1))
    n = dk_normals(blur(hgt, 0.35 * S), 1.0 / S)
    Ll = dk_light_local(ang)
    ndl = np.clip(dk_dot(n, Ll), 0, 1) / Ll[2]
    hv = dk_unit(Ll + np.array([0, 0, 1], F))
    sp_ = np.clip(dk_dot(n, hv), 0, 1)
    col = alb * (0.50 + 0.52 * ndl)[..., None] + (sp_ ** 18 * 0.05)[..., None]
    sc = np.zeros(sp.shape + (3,), F) + C('#7C8084')
    sc = sc * (0.45 + 0.6 * ndl)[..., None] + (sp_ ** 40 * 0.9 + sp_ ** 8 * 0.15)[..., None]
    sm = np.clip(steel * 2.2, 0, 1)
    col = dk_mix(col, sc, sm)
    return col, a, hgt, (WP / 2 + pad, pad + 0.70 * LP)


def dk_ticket(seed, ang):
    """A ticket stub: thin card in a dusty coral, printed in brick red, torn along its perforation at one end."""
    S = SS
    TW, TH = 116, 56
    sp = Sprite(TW, TH)
    X, Y = sp.X, sp.Y
    alb = np.zeros(sp.shape + (3,), F) + C('#E99A82')
    alb = alb * (0.97 + 0.05 * fbm(*sp.shape, 10, 3, seed))[..., None]
    od = dk_rrect(X, Y, 0, 0, TW, TH, 1.2)
    # the torn end: the perforation's little bites and loose fibres
    bites = np.zeros(sp.shape, F)
    for yy in np.arange(2.5, TH, 5.0):
        bites = np.maximum(bites, np.clip(1.25 - np.hypot(X - TW, Y - yy), 0, 1))
    rough = (fbm(*sp.shape, 40, 2, seed + 1) - 0.5) * 2.2
    od = np.maximum(od, -(TW - 1.2 - X + rough) * (X > TW - 4))
    a = np.clip(-od * S + 0.5, 0, 1) * (1 - np.clip(bites * 2, 0, 1))
    ink = np.zeros(sp.shape, F)
    b1 = np.abs(dk_rrect(X, Y, 5, 5, TW - 12, TH - 5, 2.0))
    ink = np.maximum(ink, np.clip(0.55 - b1, 0, 1) * 1.6)
    b2 = np.abs(dk_rrect(X, Y, 7.5, 7.5, TW - 14.5, TH - 7.5, 1.0))
    ink = np.maximum(ink, np.clip(0.35 - b2, 0, 1) * 2.0)
    ink = np.maximum(ink, dk_text_mask(sp.shape, 'تذكرة دخول', (TW - 12) / 2 + 2, 18, 13.0, 0, 'Amiri-Bold'))
    ink = np.maximum(ink, dk_text_mask(sp.shape, 'صف ٧  ·  كرسي ١٤', (TW - 12) / 2 + 2, 36.5, 9.0, 0, 'Alexandria'))
    ink = np.maximum(ink, dk_text_mask(sp.shape, '٠٠٤٧٣', (TW - 12) / 2 + 2, 47, 6.8, 0, 'Alexandria'))
    ink = np.clip(ink, 0, 1) * (0.80 + 0.2 * fbm(*sp.shape, 30, 2, seed + 2))
    alb = dk_mix(alb, np.zeros_like(alb) + C('#8E2E2A'), ink * 0.88)
    wear = np.exp(-np.clip(-od, 0, None) / 1.6) * 0.10
    alb = alb * (1 - wear)[..., None]
    u = (X - TW / 2) / (TW / 2)
    hgt = 9.0 - 3.0 * (Y / TH) + 1.0 * (1 - u * u)
    n = dk_normals(hgt, 1.0 / S)
    Ll = dk_light_local(ang)
    col = alb * (0.62 + 0.38 * np.clip(dk_dot(n, Ll), 0, 1) / Ll[2])[..., None]
    return col, a, hgt


def dk_pushpin(wall, at):
    """A brass pushpin with a domed head."""
    S = SS
    R_ = 7.5
    sp = Sprite(2 * R_ + 6, 2 * R_ + 6)
    x, y = sp.X - (R_ + 3), sp.Y - (R_ + 3)
    d = np.hypot(x, y)
    a = np.clip((R_ - d) * S + 0.5, 0, 1)
    hgt = 9.0 + 4.0 * np.sqrt(np.clip(1 - (d / R_) ** 2, 0, 1)) + 1.0 * np.exp(-((d - R_ * 0.78) / 0.8) ** 2)
    n = dk_normals(hgt, 1.0 / S)
    ndl = np.clip(dk_dot(n, LIGHT), 0, 1) / LIGHT[2]
    hv = dk_unit(LIGHT + np.array([0, 0, 1], F))
    sp_ = np.clip(dk_dot(n, hv), 0, 1)
    col = ramp(np.clip(0.15 + 0.62 * ndl * 0.8 + 0.12 * (0.5 + 0.5 * np.sin(n[..., 0] * 4 + n[..., 1] * 2)), 0, 1),
               [(0.0, hexc('3A2610')), (0.35, hexc('8A6224')), (0.65, hexc('C99A48')), (0.85, hexc('EDCB85')), (1.0, hexc('FFF2CF'))])
    col = col + (sp_ ** 60 * 0.9)[..., None]
    dk_place(wall, col, a, hgt, (R_ + 3, R_ + 3), at, 0.0)


# ------------------------------------------------------------------ light and shadow
def dk_shadows(wall, k=0.44):
    """March from every point toward the window over the height of everything on the wall: whatever rises above the
    ray shades it, softer the further away it is; a little contact shade where things meet the plaster."""
    Hh = wall.h
    tmax = float(Hh.max()) / TAN * 1.15 + 2
    sh = np.zeros((H, W), F)
    for t in np.geomspace(0.6, tmax, STEPS):
        M_ = np.float32([[1, 0, -t * LH[0]], [0, 1, -t * LH[1]]])
        hd = cv2.warpAffine(Hh, M_, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT) - (Hh + t * TAN)
        occ = np.clip(hd / (0.5 + 0.12 * t), 0, 1)
        sh = np.maximum(sh, blur(occ, 0.5 + 0.30 * t))
    ao = np.clip(blur(Hh, 4.0) - Hh, 0, None)
    tint = np.array([0.93, 1.0, 1.10], F)
    return wall.img * (1 - k * sh[..., None] * tint) * (1 - np.clip(0.022 * ao, 0, 0.18))[..., None]


def dk_bulb_points(pts, skip, start, step):
    """Where the bulbs sit along a string: every `step` px of its length, not too close to a peg."""
    cum = dk_arclen(pts)
    out = []
    s = start
    while s < cum[-1]:
        p, t = dk_at(pts, cum, s)
        if -12 < p[0] < W + 12 and -12 < p[1] < H + 12 and all(abs(p[0] - x) > 21 or abs(p[1] - y) > 40 for x, y in skip):
            out.append((p, t))
        s += step
    return out


def dk_bulbs(img, bulbs, seed):
    """The bulbs: a small bronze cap on the wire and a frosted glass globe glowing warm, hottest at its heart, darker
    toward its rim where the frosting is seen edge on, with a glint of the window; round each a warm halo that tints the
    wall (on a pale wall light shows as colour, not as more white) and a soft bloom."""
    S = SS
    r = rng(seed)
    imp = np.zeros((H, W), F)
    for p, _t in bulbs:
        tilt = r.uniform(-0.22, 0.22)
        dn = np.array([np.sin(-tilt), np.cos(tilt)], F)
        glb = p + dn * 10.8
        if 0 <= int(glb[1]) < H and 0 <= int(glb[0]) < W:
            imp[int(glb[1]), int(glb[0])] += r.uniform(0.9, 1.05)
    halo_in = blur(imp, 8.5) * (2 * np.pi * 8.5 ** 2)
    halo_out = blur(imp, 24.0) * (2 * np.pi * 24.0 ** 2)
    img = dk_mix(img, np.zeros_like(img) + C('#FFC775'), np.clip(halo_out * 0.30, 0, 0.5))
    img = dk_mix(img, np.zeros_like(img) + C('#FFDC96'), np.clip(halo_in * 0.62, 0, 0.8))
    r = rng(seed)
    for p, _t in bulbs:
        tilt = r.uniform(-0.22, 0.22)
        dn = np.array([np.sin(-tilt), np.cos(tilt)], F)
        hot = r.uniform(0.9, 1.05)
        cap_c = p + dn * 2.6
        glb = p + dn * 10.8
        x0, y0 = int(p[0] - 14), int(p[1] - 8)
        sp = Sprite(28, 34)
        X, Y = sp.X + x0, sp.Y + y0
        ux, uy = X - cap_c[0], Y - cap_c[1]
        au = ux * dn[1] - uy * dn[0]
        av = ux * dn[0] + uy * dn[1]
        cap = np.clip((2.9 - np.abs(au)) * S + 0.5, 0, 1) * np.clip((3.3 - np.abs(av)) * S + 0.5, 0, 1)
        capc = ramp(np.clip(0.60 - au / 2.9 * 0.50, 0, 1), [(0.0, hexc('2E1C0E')), (0.5, hexc('6E4A24')), (1.0, hexc('D2A866'))])
        gx_, gy_ = X - glb[0], Y - glb[1]
        rr_ = np.hypot(gx_ / 6.2, gy_ / 7.0)
        ga = np.clip((1 - rr_) * 6.2 * S + 0.5, 0, 1)
        rc = np.hypot(gx_ / 6.2, (gy_ + 0.8) / 7.0)
        gc = ramp(np.clip(rc, 0, 1), [(0.0, hexc('FFFBEA')), (0.30, hexc('FFF0BE')), (0.62, hexc('FFD06A')), (0.86, hexc('F7AE47')), (1.0, hexc('DE8A36'))])
        gc = gc * hot
        glint = np.exp(-(((gx_ + 2.4) / 1.3) ** 2 + ((gy_ + 3.0) / 1.1) ** 2)) * 0.5
        gc = gc + glint[..., None]
        rgb = dk_mix(np.zeros(sp.shape + (3,), F), capc, cap)
        a = np.maximum(cap, ga)
        rgb = dk_mix(rgb, gc, ga)
        hh, ww = sp.shape[0] // S, sp.shape[1] // S
        if S > 1:
            A = cv2.resize(a, (ww, hh), interpolation=cv2.INTER_AREA)
            RGB = cv2.resize(rgb * a[..., None], (ww, hh), interpolation=cv2.INTER_AREA) / np.maximum(A, 1e-4)[..., None]
        else:
            A, RGB = a, rgb
        X0, Y0, X1, Y1 = max(x0, 0), max(y0, 0), min(x0 + ww, W), min(y0 + hh, H)
        if X1 > X0 and Y1 > Y0:
            ls = (slice(Y0 - y0, Y1 - y0), slice(X0 - x0, X1 - x0))
            img[Y0:Y1, X0:X1] = dk_mix(img[Y0:Y1, X0:X1], RGB[ls], A[ls])
    core = blur(imp, 3.2) * (2 * np.pi * 3.2 ** 2)
    img = img + (np.clip(core, 0, 1.5) * 0.22)[..., None] * C('#FFE6B0')
    return img


def dk_pools(img, bulbs, k=0.20):
    """The warm light each bulb throws on the wall and the photos near it: the plaster warms toward amber rather than
    whitening."""
    imp = np.zeros((H, W), F)
    for p, _t in bulbs:
        x, y = int(p[0]), int(p[1] + 10)
        if 0 <= x < W and 0 <= y < H:
            imp[y, x] += 1
    pool = blur(imp, 30.0) * (2 * np.pi * 900) * 1.0 + blur(imp, 85.0) * (2 * np.pi * 85.0 ** 2) * 0.35
    return img * (1 + k * np.clip(pool, 0, 2.5)[..., None] * np.array([0.07, -0.025, -0.15], F))


def dk_tone(img):
    k = 0.86
    return np.where(img < k, img, k + (1 - k) * (1 - np.exp(-(img - k) / (1 - k))))


# ------------------------------------------------------------------ the card
def d_dhikra(seed=307):
    S = SS
    N = IM * S
    wall = Wall(dk_wall(seed))
    # ---- the top string: three photos hang from it
    tops = ((206, np.radians(4.0), sc_nile, 'سهرة النيل', (2.0, -2.5, 25.0), ('r', 0.2, 0.55, '#FF7A3A')),
            (452, np.radians(-2.5), sc_giza, 'أحلى أيام', (-6.0, 2.0, 25.0), ('l', 0.8, 0.45, '#FF5E3A')),
            (694, np.radians(3.0), sc_sahel, 'الساحل', (4.0, -3.0, 27.0), ('b', 0.85, 0.50, '#FF9440')))
    top = dk_hang((-60, 52), (960, 72), [(x, 125) for x, *_ in tops], low=196)
    # ---- the low string: from the left to a pushpin, its loose end falling to the floor
    pin = (796.0, 1248.0)
    lows = ((228, np.radians(-3.0), sc_tea, 'أحلى قعدة', (-3.0, 2.5, 25.0), ('t', 0.15, 0.50, '#FF6A3A')),
            (432, np.radians(12.0), None, None, None, None),
            (640, np.radians(2.5), sc_cat, 'ونس', (5.0, -3.0, 28.0), ('r', 0.75, 0.50, '#FF7040')))
    low = dk_hang((-60, 1226), pin, [(228, 125), (432, 45), (640, 125)], low=1304)
    tail = dk_curve([pin, (799, 1290), (805, 1370), (811, 1460), (815, 1550), (818, 1650)], 12)
    clips = []
    yat = lambda pts, x: float(np.interp(x, pts[:, 0], pts[:, 1]))  # noqa: E731

    pegs = []
    for i, (x, ang, scene, cap, capp, leak) in enumerate(tops + lows):
        y = yat(top if i < len(tops) else low, x)
        if scene is None:
            col, a, hgt = dk_ticket(seed + 10 * i + 3, ang)
            dk_place(wall, col, a, hgt, (28.0, -6.0), (x, y), ang)
        else:
            pic = dk_film(scene(N, seed + 10 * i + 1), seed + 10 * i + 2, leak=leak)
            col, a, hgt = dk_print(pic, cap, seed + 10 * i + 3, ang, capp)
            dk_place(wall, col, a, hgt, (PW / 2 - 120 * np.tan(ang), -6.0), (x, y), ang)
        pegs.append((x, y, ang, seed + 10 * i + 4))
        clips.append((x, y))
    # ---- the wires, the pegs and the pin
    dk_wire(wall, [top, low, tail], seed + 60)
    tones = ('#DDBC92', '#E2C59E', '#D6B287', '#DFC096', '#D9B68C')
    for k_, (x, y, ang, sd) in enumerate(pegs):
        col, a, hgt, piv = dk_peg(sd, ang, tones[k_ % len(tones)])
        dk_place(wall, col, a, hgt, piv, (x, y), ang)
    dk_pushpin(wall, pin)
    img = dk_shadows(wall)
    # ---- the fairy lights
    bulbs = dk_bulb_points(top, clips, 18.0, 63.0) + dk_bulb_points(low, clips + [pin], 30.0, 63.0) + dk_bulb_points(tail, [pin], 52.0, 66.0)
    img = dk_pools(img, bulbs)
    img = dk_tone(img)
    img = dk_bulbs(img, bulbs, seed + 70)
    return finish(img, 0.10, 0.008, seed + 9)
