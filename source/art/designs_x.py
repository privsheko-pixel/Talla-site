"""Invitation backgrounds, part X: the pearl merchant's red cloth with brass grading sieves full of Gulf pearls and a
graduated strand (Kuwaiti; wedding, katb), a Mamluk illuminated manuscript page with a lapis and gold headpiece
(Egyptian; katb, graduation), and a sambuk under lateen sail drawn as a cyanotype blueprint (Emirati; graduation,
wedding)."""
import numpy as np
import cv2
from kit import *  # noqa: F401,F403
from kit import H, W, C, F, P, M, fbm, blur, comp, grid, rng, hexc, ramp, norm01, normals, GOLD, BRASS, finish, bez3, line, paint
from designs_g import sstep
from designs_j import unit3
from designs_s import face


def x_line_dist(pts, ss=1):
    """Distance in px from every pixel to a polyline."""
    m = np.full((H * ss, W * ss), 255, np.uint8)
    p = np.array([[x * ss, y * ss] for x, y in pts], np.int32)
    cv2.polylines(m, [p], False, 0, 1, cv2.LINE_AA)
    d = cv2.distanceTransform((m > 128).astype(np.uint8), cv2.DIST_L2, 5).astype(F)
    if ss > 1:
        d = cv2.resize(d, (W, H), interpolation=cv2.INTER_AREA) / ss
    return d


def x_paste(img, rgb, al, x0, y0):
    """Composite a small rgb/alpha tile onto the card with its top-left corner at (x0, y0)."""
    h, w = al.shape
    xa, ya, xb, yb = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
    if xb <= xa or yb <= ya:
        return img
    s = (slice(ya - y0, yb - y0), slice(xa - x0, xb - x0))
    d = (slice(ya, yb), slice(xa, xb))
    a = al[s][..., None]
    img[d] = img[d] * (1 - a) + rgb[s] * a
    return img


def x_mul(img, k, x0, y0):
    """Multiply a small tile of shade factors onto the card (shadows)."""
    h, w = k.shape
    xa, ya, xb, yb = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
    if xb <= xa or yb <= ya:
        return img
    img[ya:yb, xa:xb] *= k[ya - y0:yb - y0, xa - x0:xb - x0][..., None]
    return img


# ------------------------------------------------------------------ Kuwaiti: the pearl merchant's red cloth
TW_LIGHT = unit3((-0.42, -0.55, 0.72))
TW_OFF = np.array([-TW_LIGHT[0] / TW_LIGHT[2], -TW_LIGHT[1] / TW_LIGHT[2]], F)   # shadow travel per px of height
CRIMSON = [(0.0, hexc('12020A')), (0.20, hexc('320510')), (0.42, hexc('590C1C')), (0.62, hexc('7C1426')),
           (0.80, hexc('9E2235')), (0.92, hexc('BE3E50')), (1.0, hexc('DE7A82'))]


def tw_cloth(seed):
    """Deep garnet wool laid flat on the merchant's floor: a few slack folds and a nap that lifts on their slopes."""
    x, y = grid(H, W)
    hgt = fbm(H, W, 2.5, 3, seed) * 46.0
    folds = [  # (path, width, height): long slack folds running in from the edges, kept out of the middle
        ([(-60, 600), (90, 560), (190, 470), (250, 400)], 70, 30),
        ([(-40, 1120), (110, 1210), (210, 1330), (300, 1640)], 86, 36),
        ([(960, 1040), (840, 1150), (730, 1280), (690, 1640)], 80, 32),
        ([(960, 470), (880, 560), (850, 680), (930, 820)], 60, 20),
        ([(380, 1650), (420, 1560), (520, 1520), (600, 1560)], 50, 14),
    ]
    for pts, wd, amp in folds:
        d = x_line_dist(bez3(*pts, n=60))
        hgt += amp * np.exp(-(d / wd) ** 2) - amp * 0.30 * np.exp(-((d - wd * 1.35) / (wd * 0.6)) ** 2)
    hgt += (fbm(H, W, 34, 3, seed + 3) - 0.5) * 4.0
    N = normals(hgt, 0.075)
    dif = np.clip((N * TW_LIGHT).sum(2), 0, 1)
    flat = float(TW_LIGHT[2])
    nap = np.clip(1 - N[..., 2], 0, 1) ** 0.8
    t = 0.60 + 1.25 * (dif - flat) + 0.32 * nap
    # light from a window at the top left, falling away to the bottom right
    t = t + 0.13 * (1 - np.clip((x * 0.5 + y * 0.6) / 1250, 0, 1)) - 0.08
    img = ramp(np.clip(t, 0, 1), CRIMSON)
    fib = fbm(H, W, 240, 2, seed + 5)
    tw = 0.5 + 0.5 * np.sin((x + y) * np.pi / 2.2 + fbm(H, W, 30, 2, seed + 6) * 2.0)
    img = img * (0.94 + 0.09 * fib + 0.012 * tw)[..., None]
    return np.clip(img, 0, 1)


def tw_pearl(d, tone, seed):
    """A loose Gulf pearl d px across: a soft luminous body, the window in its skin, the red cloth thrown back from below."""
    r = rng(seed)
    q = 4
    m = int(np.ceil(d * q)) + 2
    v, u = np.mgrid[0:m, 0:m].astype(F)
    u = (u + 0.5 - m / 2) / (d * q) * 2
    v = (v + 0.5 - m / 2) / (d * q) * 2
    ang = np.arctan2(v, u)
    wob = 1 + 0.03 * np.sin(2 * ang + r.random() * 6) * r.random() + 0.015 * np.sin(3 * ang + r.random() * 6) * r.random()
    rr = np.hypot(u, v) / wob
    nz = np.sqrt(np.clip(1 - rr * rr, 0, 1))
    N = np.dstack([u / wob, v / wob, nz])
    N /= np.maximum(np.linalg.norm(N, axis=2, keepdims=True), 1e-6)
    L = TW_LIGHT
    ndl = (N * L).sum(2)
    wrap = np.clip((ndl + 0.55) / 1.55, 0, 1)
    base = C(tone)
    col = base[None, None, :] * (0.40 + 0.72 * wrap ** 1.3)[..., None]
    col = col + base[None, None, :] * (0.08 * nz)[..., None]                 # nacre glows a little from inside
    fr = 0.06 + 0.94 * (1 - nz) ** 4
    down = np.clip(0.5 + 0.5 * (N[..., 1] * 0.9 + N[..., 0] * 0.3), 0, 1)
    env = (1 - down)[..., None] * C('#4E3734') + down[..., None] * C('#A3263A')
    col = col * (1 - 0.48 * fr)[..., None] + env * (0.48 * fr)[..., None]
    ov = 0.5 + 0.5 * np.sin(ang * 2 + rr * 4 + r.random() * 6)
    tint = np.dstack([1 + 0.05 * ov, 1 + 0.025 * (1 - ov), np.full_like(ov, 1.02)])
    col = col * (1 + (tint - 1) * (rr ** 1.5)[..., None])
    rdl = np.clip(2 * nz * ndl - L[2], 0, 1)
    col = col + (rdl ** 12 * 0.20)[..., None] + (rdl ** 320 * 1.3)[..., None] * C('#FFFDF8')
    col = col + (np.exp(-(((u - 0.46) / 0.13) ** 2 + ((v - 0.40) / 0.09) ** 2)) * 0.09)[..., None]
    al = np.clip((1 - rr) * d * 0.5 * 1.1 + 0.5, 0, 1)
    f = lambda a: cv2.resize(a.astype(F), (m // q, m // q), interpolation=cv2.INTER_AREA)
    return np.clip(np.dstack([f(col[..., i]) for i in range(3)]), 0, 1.2), f(al)


TONES = ['#FBF4EA', '#FCF6EE', '#F8EEDD', '#FAEDE8', '#F2EFEC', '#FBF0DA', '#F6EFEE', '#FDF4E4', '#F9E9E4']


def tw_drop_pearl(img, x, y, d, seed, tone=None, on=0.66, lift=0.5):
    """A pearl lying on a surface: a soft cast shadow away from the window, a tight dark contact, then the pearl."""
    r = rng(seed)
    tone = tone or TONES[r.integers(0, len(TONES))]
    k = int(d * 3.2) + 10
    yy, xx = np.mgrid[0:k, 0:k].astype(F)
    ox, oy = TW_OFF * d * lift
    cx, cy = k / 2 + ox, k / 2 + oy
    sh = np.exp(-(((xx - cx) / (d * 0.58)) ** 2 + ((yy - cy) / (d * 0.52)) ** 2) * 2.0) * on
    con = np.exp(-(((xx - k / 2 - d * 0.07) / (d * 0.34)) ** 2 + ((yy - k / 2 - d * 0.10) / (d * 0.30)) ** 2) * 2.2) * 0.5
    img = x_mul(img, 1 - np.clip(sh + con, 0, 0.92), int(round(x - k / 2)), int(round(y - k / 2)))
    rgb, al = tw_pearl(d, tone, seed)
    n = al.shape[0]
    return x_paste(img, rgb, al, int(round(x - n / 2)), int(round(y - n / 2)))


TW_BRASS = [(0.0, hexc('1E1206')), (0.2, hexc('4A2F10')), (0.42, hexc('7E5721')), (0.6, hexc('AE8236')),
            (0.76, hexc('D2A653')), (0.9, hexc('EDCB83')), (1.0, hexc('FFF1C8'))]


class Sieve:
    """A hand-beaten brass pearl sieve seen from straight above: a rolled rim, a sloping wall and a pierced floor."""

    def __init__(self, cx, cy, R, seed, pitch=15.0, hole=4.2):
        self.cx, self.cy, self.R, self.seed, self.pitch, self.hole = cx, cy, R, seed, pitch, hole
        self.wr = R * 0.065
        self.rb = R * 0.72
        self.hw = R * 0.30                            # wall height at the rim
        self.pad = int(R * 0.9) + 40
        self.x0, self.y0 = int(cx - R - self.pad), int(cy - R - self.pad)
        self.n = int(2 * (R + self.pad))

    def local(self):
        yy, xx = np.mgrid[0:self.n, 0:self.n].astype(F)
        return xx + self.x0 - self.cx, yy + self.y0 - self.cy

    def shadow(self, img):
        """Its shadow on the cloth: the whole bowl lifted off the floor by its own height."""
        dx, dy = self.local()
        ox, oy = TW_OFF * (self.hw + self.wr)
        far = np.clip(self.R - np.hypot(dx - ox * 0.85, dy - oy * 0.85) + 0.5, 0, 1)
        near = np.clip(self.R - np.hypot(dx - ox * 0.25, dy - oy * 0.25) + 0.5, 0, 1)
        sh = blur(np.maximum(far * 0.62, near * 0.8), 18) * 0.82
        return x_mul(img, 1 - sh, self.x0, self.y0)

    def body(self, img):
        R, wr, rb, hw = self.R, self.wr, self.rb, self.hw
        r = rng(self.seed)
        dx, dy = self.local()
        rad = np.hypot(dx, dy)
        n = self.n
        hgt = np.where(rad < rb, -0.0016 * (rb - np.minimum(rad, rb)) ** 1.5, 0.0)
        wall = np.clip((rad - rb) / (R - wr - rb), 0, 1)
        hgt = np.where((rad >= rb) & (rad < R - wr), hw * np.sin(wall * np.pi / 2) ** 1.4, hgt)
        tb = np.clip((rad - (R - wr)) / wr, 0, 1)
        bead = hw + wr * 0.6 * np.sqrt(np.clip(1 - (2 * tb - 1) ** 2, 0, 1))
        hgt = np.where((rad >= R - wr) & (rad <= R + 1), bead, hgt).astype(F)
        ham = blur(r.random((n, n)).astype(F) - 0.5, 2.6) * 18 + blur(r.random((n, n)).astype(F) - 0.5, 7) * 40
        hgt = hgt + ham * (rad < R - wr) * 0.12
        N = normals(hgt, 0.42)
        # the floor's piercing: rings of holes
        holes = np.zeros((n, n), F)
        pts = [(0.0, 0.0)]
        for k in range(1, int((rb * 0.93) // self.pitch) + 1):
            rr_ = k * self.pitch
            cnt = int(round(2 * np.pi * rr_ / self.pitch))
            ph = r.random() * np.pi * 2
            pts += [(rr_ * np.cos(ph + 2 * np.pi * i / cnt), rr_ * np.sin(ph + 2 * np.pi * i / cnt)) for i in range(cnt)]
        for px, py in pts:
            hx, hy = px + self.cx - self.x0, py + self.cy - self.y0
            hr = self.hole * (0.92 + 0.16 * r.random())
            x1, x2, y1, y2 = int(hx - hr - 2), int(hx + hr + 3), int(hy - hr - 2), int(hy + hr + 3)
            sub = np.hypot(dx[y1:y2, x1:x2] + self.cx - self.x0 - hx, dy[y1:y2, x1:x2] + self.cy - self.y0 - hy)
            holes[y1:y2, x1:x2] = np.maximum(holes[y1:y2, x1:x2], np.clip(hr - sub + 0.5, 0, 1))
        L = TW_LIGHT
        dif = np.clip((N * L).sum(2), 0, 1)
        hv = unit3(L + np.array([0, 0, 1], F))
        sp = np.clip((N * hv).sum(2), 0, 1)
        env = np.clip(0.5 + 0.5 * (N[..., 1] * 0.8 + N[..., 0] * 0.4), 0, 1)
        turn = 0.5 + 0.5 * np.sin(rad * 2 * np.pi / 2.6 + fbm(n, n, 24, 2, self.seed) * 6)
        t = 0.14 + 0.80 * dif + 0.16 * env + 0.05 * (turn - 0.5)
        col = ramp(np.clip(t, 0, 1), TW_BRASS)
        col = col + (sp ** 36)[..., None] * 0.45 * C('#FFE9B8') + (sp ** 260)[..., None] * 0.7
        # the red room in the reflections, strongest where the metal faces down toward the cloth
        redr = np.clip(N[..., 1] * 0.8 + N[..., 0] * 0.3, 0, 1) * np.clip(1 - N[..., 2], 0, 1) * 1.6
        col = col * (1 - 0.35 * np.clip(redr, 0, 1))[..., None] + (np.clip(redr, 0, 1) * 0.35)[..., None] * C('#7A1E26')
        # patina in the corner where the wall meets the floor, and engraved rings
        col = col * (1 - 0.30 * np.exp(-((rad - rb) / 5.0) ** 2))[..., None]
        for rr_, w_ in ((R - wr - 1.0, 0.9), (R - wr * 0.2, 0.7), (rb * 0.98 - 6, 0.7)):
            col = col * (1 - 0.40 * np.exp(-((rad - rr_) / w_) ** 2))[..., None]
        through = np.clip(holes, 0, 1) * (rad < rb)
        col = col * (1 - through[..., None]) + through[..., None] * C('#1C0408')
        # a bright lip on the far side of each hole
        lip = np.clip(holes - shift_px(holes, 1, 1), 0, 1) * (rad < rb)
        col = col + (lip * 0.25)[..., None]
        self.rad = rad
        al = np.clip(R - rad + 0.5, 0, 1)
        return x_paste(img, np.clip(col, 0, 1.2), al, self.x0, self.y0)

    def floor_shade(self, img):
        """The wall's own shadow on the floor (and on whatever lies in it), on the side the light comes from."""
        dx, dy = self.local()
        ox, oy = TW_OFF * self.hw
        lit = np.clip((self.R - self.wr) - np.hypot(dx - ox, dy - oy) + 0.5, 0, 1)
        inside = np.clip((self.R - self.wr * 0.5) - np.hypot(dx, dy) + 0.5, 0, 1)
        sh = blur((1 - lit) * inside, 5) * inside * 0.55
        return x_mul(img, 1 - sh, self.x0, self.y0)


def shift_px(a, dx, dy):
    out = np.zeros_like(a)
    h, w = a.shape
    out[max(0, dy):h + min(0, dy), max(0, dx):w + min(0, dx)] = a[max(0, -dy):h - max(0, dy), max(0, -dx):w - max(0, dx)]
    return out


def tw_heap(img, cx, cy, rb, count, dmin, dmax, seed, spread=0.9, top=0.25):
    """Pearls in a sieve: packed loosely on the floor, a few more resting on the others."""
    r = rng(seed)
    placed = []
    tries = 0
    while len(placed) < count and tries < count * 500:
        tries += 1
        d = dmin + (dmax - dmin) * r.random()
        a = r.random() * 2 * np.pi
        rr_ = np.sqrt(r.random()) * (rb * spread - d / 2)
        x, y = cx + rr_ * np.cos(a), cy + rr_ * np.sin(a)
        if all(np.hypot(x - px, y - py) > (d + pd) / 2 * 0.98 for px, py, pd in placed):
            placed.append((x, y, d))
    placed.sort(key=lambda p: p[1] + p[0] * 0.3)
    for i, (x, y, d) in enumerate(placed):
        img = tw_drop_pearl(img, x, y, d, seed * 31 + i, on=0.62, lift=0.45)
    # a second layer sits in the hollows of the first
    extra = []
    for i in range(int(count * top)):
        a = r.random() * 2 * np.pi
        rr_ = np.sqrt(r.random()) * rb * spread * 0.62
        d = dmin + (dmax - dmin) * r.random()
        x, y = cx + rr_ * np.cos(a), cy + rr_ * np.sin(a)
        if all(np.hypot(x - px, y - py) > (d + pd) / 2 * 0.98 for px, py, pd in extra):
            extra.append((x, y, d))
    for i, (x, y, d) in enumerate(sorted(extra, key=lambda p: p[1])):
        img = tw_drop_pearl(img, x, y, d * 1.02, seed * 53 + i, on=0.55, lift=0.8)
    return img


def tw_strand(img, path, dmin, dmax, seed, mid=0.55):
    """A graduated strand: the biggest pearl in the middle, each one just clear of the next on a silk thread."""
    pts = np.array(path, F)
    seg = np.hypot(*(pts[1:] - pts[:-1]).T)
    s = np.concatenate([[0], np.cumsum(seg)])
    L = s[-1]
    pos = []
    t = 0.0
    while t < L:
        u = t / L
        d = dmin + (dmax - dmin) * np.exp(-((u - mid) / 0.30) ** 2)
        pos.append((np.interp(t, s, pts[:, 0]), np.interp(t, s, pts[:, 1]), d))
        t += d * 1.03 + 1.5
    th = M(lambda dr, k: dr.line(P(path, k), fill=255, width=int(1.6 * k)))
    img = comp(img, C('#D9CBB6'), th * 0.7)
    for i, (x, y, d) in enumerate(pos):
        img = tw_drop_pearl(img, x, y, d, seed + i * 7, on=0.70, lift=0.5)
    return img


def d_tawwash(seed=61):
    img = tw_cloth(seed)
    big = Sieve(612, 168, 214, seed + 1, pitch=15.0, hole=4.4)
    small = Sieve(186, 352, 118, seed + 3, pitch=18.0, hole=5.8)
    corner = Sieve(800, 1580, 176, seed + 5, pitch=12.0, hole=3.2)
    for s_ in (big, small, corner):
        img = s_.shadow(img)
    for s_ in (big, small, corner):
        img = s_.body(img)
    img = tw_heap(img, big.cx, big.cy, big.rb, 72, 25, 31, seed + 2, top=0.35)
    img = tw_heap(img, small.cx, small.cy, small.rb, 6, 37, 42, seed + 4, spread=0.82, top=0.0)
    img = tw_heap(img, corner.cx, corner.cy, corner.rb, 40, 17, 21, seed + 6, top=0.2)
    for s_ in (big, small, corner):
        img = s_.floor_shade(img)
    # strays rolled out between them
    for i, (x, y, d) in enumerate([(372, 210, 24), (352, 470, 26), (424, 448, 21), (268, 498, 18), (522, 452, 24), (772, 430, 20), (96, 190, 22)]):
        img = tw_drop_pearl(img, x, y, d, seed * 7 + i)
    # a graduated strand across the foot of the cloth, running into the corner sieve
    strand = bez3((-30, 1350), (230, 1266), (380, 1520), (590, 1462), n=120) + bez3((590, 1462), (650, 1446), (690, 1440), (716, 1452), n=30)[1:]
    img = tw_strand(img, strand, 16, 30, seed + 9, mid=0.6)
    for i, (x, y, d) in enumerate([(150, 1486, 24), (232, 1548, 19), (520, 1566, 21), (60, 1296, 18)]):
        img = tw_drop_pearl(img, x, y, d, seed * 13 + i)
    return finish(img, vig=0.32, gr=0.010, seed=seed)


# ------------------------------------------------------------------ Egyptian: a Mamluk illuminated page
MK_INK = '#24160C'
MK_LAPIS = '#1D3C8E'
MK_RED = '#C0452A'
MK_GREEN = '#2E7A5E'
MK_FRAME = (118, 96, 782, 1504)


def mk_paper(seed):
    """Burnished cream paper: a little cockled, darker toward its edges, the odd fox mark in the margins."""
    x, y = grid(H, W)
    img = np.zeros((H, W, 3), F) + C('#EFE3C9')
    cock = fbm(H, W, 3, 3, seed) - 0.5
    fib = fbm(H, W, 160, 2, seed + 1) - 0.5
    streak = blur_dir(fbm(H, W, 60, 2, seed + 2) - 0.5, 9)
    img = img * (1 + 0.05 * cock + 0.035 * fib + 0.03 * streak)[..., None]
    edge = np.minimum(np.minimum(x, W - x), np.minimum(y, H - y))
    img = img * (1 - 0.16 * np.exp(-edge / 46.0))[..., None] + (np.exp(-edge / 46.0) * 0.05)[..., None] * C('#9C6A2E')
    x0, y0, x1, y1 = MK_FRAME
    out = 1 - ((x > x0) & (x < x1) & (y > y0) & (y < y1)).astype(F)
    r = rng(seed + 3)
    fox = np.zeros((H, W), F)
    for _ in range(26):
        fx, fy = r.integers(0, W), r.integers(0, H)
        rr = 2 + r.random() * 7
        fox += np.exp(-((x - fx) ** 2 + (y - fy) ** 2) / (2 * rr * rr)) * (0.3 + 0.5 * r.random())
    img = img * (1 - 0.10 * np.clip(fox * out, 0, 1))[..., None]
    return np.clip(img, 0, 1)


def blur_dir(a, n):
    k = np.zeros((n * 2 + 1, n * 2 + 1), F)
    k[n, :] = 1
    return cv2.filter2D(a.astype(F), -1, k / k.sum())


def mk_spiral_from(bx, by, cx, cy, turns, tan, k=0.26, n=70):
    """A scroll leaving the point (bx, by) and winding in round the centre (cx, cy), turning the way `tan` points."""
    r0 = np.hypot(bx - cx, by - cy)
    a0 = np.arctan2(by - cy, bx - cx)
    best = None
    for sense in (1, -1):
        tx, ty = -np.sin(a0) * sense, np.cos(a0) * sense
        dot = tx * tan[0] + ty * tan[1]
        if best is None or dot > best[0]:
            best = (dot, sense)
    sense = best[1]
    t = np.linspace(0, turns * 2 * np.pi, n)
    r = r0 * np.exp(-k * t)
    a = a0 + sense * t
    return list(zip(cx + r * np.cos(a), cy + r * np.sin(a)))


def mk_leaf_on(poly, i, L, w, turn):
    """A pointed leaf sprouting from point i of a stem, turned `turn` radians off its direction."""
    from kit import leaf_pts
    i = max(1, min(len(poly) - 1, i))
    (x0, y0), (x1, y1) = poly[i - 1], poly[i]
    a = np.arctan2(y1 - y0, x1 - x0) + turn
    return leaf_pts(x1, y1, x1 + L * np.cos(a), y1 + L * np.sin(a), w)


def mk_band(x0, x1, yc, hh, lam, phase=0.0, leafk=1.0, k=0.28, turns=1.3):
    """A running scroll: a wavy stem with a spiral curling into every hollow, each ending in a split palmette.
    Returns stems (polylines), leaves (polygons) and the spirals' eyes (for dots)."""
    A = hh * 0.34
    f = lambda xx: yc - A * np.cos(2 * np.pi * (xx - x0) / lam + phase)
    xs = np.arange(x0 - lam, x1 + lam, 2.0)
    stems = [list(zip(xs, f(xs)))]
    leaves, eyes = [], []
    m0 = int(np.floor(-1 - phase / np.pi))
    sc = hh * leafk
    for m in range(m0, int((x1 - x0) / (lam / 2)) + 3):
        xc = x0 + (m * np.pi - phase) / (2 * np.pi) * lam          # a crest (m even) or a trough (m odd)
        up = (m % 2 == 0)
        bxp = xc + 0.22 * lam
        cx, cy = xc + 0.05 * lam, yc + (0.40 if up else -0.40) * hh
        sp = mk_spiral_from(bxp, f(bxp), cx, cy, turns, (1, (1 if up else -1) * 0.6), k=k, n=90)
        stems.append(sp)
        eyes.append(sp[-1])
        leaves.append(mk_leaf_on(sp, len(sp) - 1, sc * 0.30, sc * 0.08, 0.6))
        leaves.append(mk_leaf_on(sp, len(sp) - 1, sc * 0.24, sc * 0.065, -0.8))
        leaves.append(mk_leaf_on(sp, 26, sc * 0.34, sc * 0.085, (-1 if up else 1) * 1.15))
        j = int(np.argmin(np.abs(xs - (xc - 0.06 * lam))))
        leaves.append(mk_leaf_on(stems[0], j, sc * 0.26, sc * 0.07, (-1 if up else 1) * 1.3))
    return stems, leaves, eyes


def mk_gold(img, mask, width=2.2, seed=5, outline=0.8, sh=True):
    """Burnished shell gold outlined in ink, the way the illuminator finished every gilded shape."""
    from lib import gold_render
    ol = np.clip(cv2.dilate(mask, np.ones((3, 3), np.uint8)) - mask, 0, 1)
    if sh:
        from kit import shadow as ksh
        img = ksh(img, mask, dx=1, dy=1.5, s=1.2, k=0.25)
    rgb, a = gold_render(mask, width=width, seed=seed, rough=0.25)
    img = comp(img, rgb, a)
    return comp(img, C(MK_INK), ol * outline)


def mk_lapis(img, mask, seed, col=MK_LAPIS):
    g = fbm(H, W, 120, 2, seed) - 0.5
    gr = fbm(H, W, 400, 1, seed + 1) - 0.5
    rgb = (np.zeros((H, W, 3), F) + C(col)) * (1 + 0.20 * g + 0.10 * gr)[..., None]
    return comp(img, np.clip(rgb, 0, 1), mask)


def mk_fringe(pts, normals_, L0, L1, every=1):
    """Fine blue hairlines radiating out from an illuminated shape, alternately long and short."""
    segs = []
    for i in range(0, len(pts), every):
        (x, y), (nx, ny) = pts[i], normals_[i]
        L = L0 if (i // every) % 2 == 0 else L1
        segs.append(((x + nx * 3, y + ny * 3), (x + nx * (3 + L), y + ny * (3 + L))))
    return segs


def resample(poly, step):
    p = np.array(poly, F)
    seg = np.hypot(*(p[1:] - p[:-1]).T)
    s = np.concatenate([[0], np.cumsum(seg)])
    t = np.arange(0, s[-1], step)
    return list(zip(np.interp(t, s, p[:, 0]), np.interp(t, s, p[:, 1])))


def outward(poly, cx, cy):
    out = []
    p = np.array(poly, F)
    for i in range(len(p)):
        a, b = p[max(0, i - 1)], p[min(len(p) - 1, i + 1)]
        tx, ty = b - a
        nx, ny = ty, -tx
        L = np.hypot(nx, ny) + 1e-6
        nx, ny = nx / L, ny / L
        if (p[i][0] - cx) * nx + (p[i][1] - cy) * ny < 0:
            nx, ny = -nx, -ny
        out.append((nx, ny))
    return out


def mk_rosette(d, s, cx, cy, r, n=8, inner=0.5, fill=255):
    """A lobed rosette: n round petals about a centre."""
    for i in range(n):
        a = i * 2 * np.pi / n
        px, py = cx + r * 0.62 * np.cos(a), cy + r * 0.62 * np.sin(a)
        rr = r * 0.40
        d.ellipse([(px - rr) * s, (py - rr) * s, (px + rr) * s, (py + rr) * s], fill=fill)
    d.ellipse([(cx - r * inner) * s, (cy - r * inner) * s, (cx + r * inner) * s, (cy + r * inner) * s], fill=fill)


def mk_leafgold(img, mask, seed, width=1.6, outline=0.85, sh=True, sheen=(-0.6, -0.8)):
    """Gold leaf laid and burnished: a broad soft sheen across it, faint crackle, and the ink outline."""
    from lib import gold_render
    x, y = grid(H, W)
    if sh:
        from kit import shadow as ksh
        img = ksh(img, mask, dx=0.8, dy=1.2, s=1.0, k=0.22)
    rgb, a = gold_render(mask, width=width, seed=seed, rough=0.25)
    g = (x * sheen[0] + y * sheen[1]) / 700.0
    band = 0.5 + 0.5 * np.sin(g * 6.0 + fbm(H, W, 6, 2, seed) * 3)
    crack = fbm(H, W, 90, 3, seed + 1)
    rgb = rgb * (0.90 + 0.16 * band + 0.06 * (crack - 0.5))[..., None]
    img = comp(img, np.clip(rgb, 0, 1), a)
    ol = np.clip(cv2.dilate(mask, np.ones((3, 3), np.uint8)) - mask, 0, 1)
    return comp(img, C(MK_INK), ol * outline)


def mk_draw_scroll(stems, leaves, w_stem, fill_leaves=True):
    def fn(dr, s):
        for poly in stems:
            dr.line(P(poly, s), fill=255, width=max(1, int(w_stem * s)), joint='curve')
        for poly in leaves:
            if fill_leaves:
                dr.polygon(P(poly, s), fill=255)
            else:
                dr.polygon(P(poly, s), outline=255, width=max(1, int(w_stem * 0.8 * s)))
    return M(fn)


def mk_dots(pts, r):
    return M(lambda dr, s: [dr.ellipse([(x - r) * s, (y - r) * s, (x + r) * s, (y + r) * s], fill=255) for x, y in pts])


def mk_lines(segs, w):
    return M(lambda dr, s: [dr.line([a[0] * s, a[1] * s, b[0] * s, b[1] * s], fill=255, width=max(1, int(w * s))) for a, b in segs])


def d_mamluk(seed=71):
    from kit import leaf_pts
    img = mk_paper(seed)
    fx0, fy0, fx1, fy1 = MK_FRAME
    r = rng(seed + 9)
    x, y = grid(H, W)
    # gold sprinkled in the margins (zar-afshan)
    out = ~((x > fx0 - 16) & (x < fx1 + 16) & (y > fy0 - 16) & (y < fy1 + 16))
    def flecks(dr, s):
        for _ in range(900):
            px, py = r.random() * W, r.random() * H
            rr = 0.6 + r.random() ** 3 * 3.2
            pts = [(px + rr * np.cos(a) * (0.6 + 0.8 * r.random()), py + rr * np.sin(a) * (0.6 + 0.8 * r.random())) for a in np.linspace(0, 2 * np.pi, 6, endpoint=False)]
            dr.polygon(P(pts, s), fill=255)
    from lib import gold_render
    frgb, fa = gold_render(M(flecks) * out, width=0.8, seed=seed, rough=0.5)
    img = comp(img, frgb, fa * 0.9)

    # the jadwal: a gold rule between ink hairlines, a blue line outside it and a red one inside
    def rect(o, w):
        return M(lambda dr, s: dr.rectangle([(fx0 - o) * s, (fy0 - o) * s, (fx1 + o) * s, (fy1 + o) * s], outline=255, width=max(1, int(w * s))))
    img = paint(img, rect(10, 2.0), '#2C4FA6', 0.9)
    img = mk_leafgold(img, rect(0, 6.5), seed + 1, width=1.4)
    img = paint(img, rect(-10, 1.3), MK_RED, 0.85)

    # ---- headpiece: a domed cupola over a long panel
    px0, py0, px1, py1 = 142, 250, 758, 452
    pc = (py0 + py1) / 2
    dome_l = bez3((250, py0), (250, 168), (380, 158), (450, 106), n=70)
    dome = dome_l + [(900 - xx, yy) for xx, yy in dome_l[::-1]][1:]
    dome_mask = M(lambda dr, s: dr.polygon(P(dome + [(650, py0), (250, py0)], s), fill=255))
    panel_mask = M(lambda dr, s: dr.rectangle([px0 * s, py0 * s, px1 * s, py1 * s], fill=255))
    # blue hairline fringe round the dome and along the panel's top
    fr_pts = resample(dome, 6.0)
    segs = mk_fringe(fr_pts, outward(fr_pts, 450, 260), 18, 10)
    segs += [((xx, py0 - 4), (xx, py0 - 4 - (14 if int((xx - px0) / 6.5) % 2 == 0 else 8))) for xx in np.arange(px0 + 4, px1 - 3, 6.5) if not 246 < xx < 654]
    segs += [((px0 - 4, yy), (px0 - 4 - (13 if int(yy / 6.5) % 2 == 0 else 7), yy)) for yy in np.arange(py0 + 4, py1 - 3, 6.5)]
    segs += [((px1 + 4, yy), (px1 + 4 + (13 if int(yy / 6.5) % 2 == 0 else 7), yy)) for yy in np.arange(py0 + 4, py1 - 3, 6.5)]
    img = paint(img, mk_lines(segs, 1.5), '#2C4FA6', 0.9)
    field = np.clip(dome_mask + panel_mask, 0, 1)
    img = mk_lapis(img, field, seed + 2)
    # panel: in each spandrel a pair of big scrolls springing from the cartouche, mirrored left and right
    inner = M(lambda dr, s: dr.rectangle([(px0 + 22) * s, (py0 + 22) * s, (px1 - 22) * s, (py1 - 22) * s], fill=255))
    st, lv, eyes = [], [], []
    for sgn in (1, -1):
        sp = mk_spiral_from(606, pc - 4 * sgn, 668, pc - 40 * sgn, 1.55, (1, -0.9 * sgn), k=0.15, n=110)
        st.append(sp)
        eyes.append(sp[-1])
        lv.append(mk_leaf_on(sp, len(sp) - 1, 26, 7, 0.7 * sgn))
        lv.append(mk_leaf_on(sp, len(sp) - 1, 22, 6, -0.9 * sgn))
        lv.append(mk_leaf_on(sp, 34, 30, 8, -1.2 * sgn))
        lv.append(mk_leaf_on(sp, 58, 22, 6, 1.3 * sgn))
        # a little scroll curling off the big one into the corner
        j = 30
        bx, by = sp[j]
        small = mk_spiral_from(bx, by, bx + 22, by - 30 * sgn, 1.3, (1, -sgn), k=0.2, n=60)
        st.append(small)
        lv.append(mk_leaf_on(small, len(small) - 1, 16, 4.5, 0.8))
        eyes.append(small[-1])
    st += [[(900 - xx, yy) for xx, yy in poly] for poly in st]
    lv += [[(900 - xx, yy) for xx, yy in poly] for poly in lv]
    eyes += [(900 - xx, yy) for xx, yy in eyes]
    img = mk_leafgold(img, mk_draw_scroll(st, lv, 3.4) * inner, seed + 3, width=1.1, outline=0.55, sh=False)
    img = paint(img, mk_dots(eyes, 3.6) * inner, MK_RED, 0.95)
    # white pearl dots along the blue just inside the panel's gold frame
    wd = [(xx, py0 + 15) for xx in np.arange(px0 + 20, px1 - 16, 11.0)] + [(xx, py1 - 15) for xx in np.arange(px0 + 20, px1 - 16, 11.0)]
    wd += [(px0 + 15, yy) for yy in np.arange(py0 + 26, py1 - 20, 11.0)] + [(px1 - 15, yy) for yy in np.arange(py0 + 26, py1 - 20, 11.0)]
    img = paint(img, mk_dots(wd, 1.8), '#F7F1E4', 0.92)
    # gold borders of panel and dome
    def pborder(dr, s):
        dr.rectangle([px0 * s, py0 * s, px1 * s, py1 * s], outline=255, width=int(9 * s))
        dr.rectangle([(px0 + 21) * s, (py0 + 21) * s, (px1 - 21) * s, (py1 - 21) * s], outline=255, width=int(2.4 * s))
    img = mk_leafgold(img, M(pborder), seed + 4, width=1.6)
    img = mk_leafgold(img, M(lambda dr, s: dr.line(P(dome, s), fill=255, width=int(8 * s), joint='curve')), seed + 5, width=1.8)

    # cartouche: polylobed, a red edge, gold ground worked with ink scrolls and a punched border
    ccx, cw, ch = 450, 138, 68
    def cart(grow=0.0):
        pts = []
        for t in np.linspace(0, 2 * np.pi, 360, endpoint=False):
            lob = 1 + 0.07 * np.abs(np.cos(t * 7)) ** 0.6
            pts.append((ccx + (cw + grow) * np.cos(t) * lob, pc + (ch + grow) * np.sin(t) * lob))
        return pts
    cm = M(lambda dr, s: dr.polygon(P(cart(), s), fill=255))
    ring = np.clip(M(lambda dr, s: dr.polygon(P(cart(9), s), fill=255)) - cm, 0, 1)
    img = paint(img, ring, MK_RED, 1.0)
    img = paint(img, np.clip(M(lambda dr, s: dr.polygon(P(cart(10.5), s), outline=255, width=int(1.6 * s))), 0, 1), MK_INK, 0.8)
    img = mk_leafgold(img, cm, seed + 6, width=3.2)
    st, lv, eyes = mk_band(ccx - cw * 0.92, ccx + cw * 0.92, pc, ch * 0.80, 100, phase=np.pi / 2, leafk=1.15, k=0.17, turns=1.45)
    ink = mk_draw_scroll(st, lv, 1.5, fill_leaves=False)
    ink_in = M(lambda dr, s: dr.polygon(P(cart(-9), s), fill=255))
    img = paint(img, ink * ink_in, MK_INK, 0.78)
    punch = [(xx, yy) for xx, yy in resample(cart(-4.5), 5.0)]
    img = paint(img, mk_dots(punch, 1.1), '#7A5216', 0.75)

    # the cupola: a palmette tree, scrolls mirrored either side of it
    dome_in = np.clip(dome_mask - M(lambda dr, s: dr.line(P(dome, s), fill=255, width=int(9 * s), joint='curve')) - panel_mask, 0, 1)
    sl, ll, el = [], [], []
    for (bx, by, cx, cy, tn, tr) in ((450, 244, 392, 214, (-1, -0.3), 1.5), (450, 184, 414, 162, (-1, -0.6), 1.4)):
        sp = mk_spiral_from(bx, by, cx, cy, tr, tn, k=0.16, n=100)
        sl.append(sp)
        el.append(sp[-1])
        ll.append(mk_leaf_on(sp, len(sp) - 1, 22, 6, 0.7))
        ll.append(mk_leaf_on(sp, len(sp) - 1, 18, 5, -0.8))
        ll.append(mk_leaf_on(sp, 30, 26, 7, 1.2))
    sl += [[(900 - xx, yy) for xx, yy in poly] for poly in sl]
    ll += [[(900 - xx, yy) for xx, yy in poly] for poly in ll]
    el += [(900 - xx, yy) for xx, yy in el]
    sl.append([(450, 250), (450, 128)])
    ll.append(leaf_pts(450, 160, 450, 112, 14))
    img = mk_leafgold(img, mk_draw_scroll(sl, ll, 3.2) * dome_in, seed + 7, width=1.1, outline=0.55, sh=False)
    img = paint(img, mk_dots(el, 3.4) * dome_in, MK_RED, 0.95)
    img = paint(img, M(lambda dr, s: dr.polygon(P(leaf_pts(450, 154, 450, 124, 6.5), s), fill=255)), MK_GREEN, 0.95)

    # finial above the dome, crossing the rule into the margin
    fin = leaf_pts(450, 116, 450, 40, 16)
    fpts = resample(fin, 6.0)
    img = paint(img, mk_lines(mk_fringe(fpts, outward(fpts, 450, 80), 12, 6), 1.4), '#2C4FA6', 0.9)
    img = mk_leafgold(img, M(lambda dr, s: (dr.polygon(P(fin, s), fill=255), dr.ellipse([438 * s, 98 * s, 462 * s, 122 * s], fill=255))), seed + 8, width=2.4)
    img = paint(img, M(lambda dr, s: dr.polygon(P(leaf_pts(450, 102, 450, 58, 7), s), fill=255)), MK_LAPIS, 0.95)
    img = paint(img, mk_dots([(450, 110)], 4.0), MK_RED, 1.0)

    # a twisted gold rope under the panel
    ry0, ry1 = py1 + 9, py1 + 25
    band = M(lambda dr, s: dr.rectangle([px0 * s, ry0 * s, px1 * s, ry1 * s], fill=255))
    img = paint(img, band, '#1A1410', 0.92)
    def rope(dr, s):
        for ph in (0, np.pi):
            xs = np.arange(px0 + 2, px1 - 1, 1.0)
            ys = (ry0 + ry1) / 2 + 5.0 * np.sin(xs * 2 * np.pi / 22 + ph)
            dr.line(P(list(zip(xs, ys)), s), fill=255, width=int(2.6 * s))
    img = mk_leafgold(img, M(rope) * band, seed + 9, width=1.0, outline=0.4, sh=False)

    # ---- tailpiece: a short panel with a gold sun on it and a pendant below
    tx0, ty0, tx1, ty1 = 236, 1400, 664, 1462
    tc = (ty0 + ty1) / 2
    tpanel = M(lambda dr, s: dr.rectangle([tx0 * s, ty0 * s, tx1 * s, ty1 * s], fill=255))
    segs = [((xx, ty1 + 4), (xx, ty1 + 4 + (12 if int((xx - tx0) / 6.5) % 2 == 0 else 6))) for xx in np.arange(tx0 + 3, tx1 - 2, 6.5)]
    segs += [((xx, ty0 - 4), (xx, ty0 - 4 - (12 if int((xx - tx0) / 6.5) % 2 == 0 else 6))) for xx in np.arange(tx0 + 3, tx1 - 2, 6.5)]
    img = paint(img, mk_lines(segs, 1.3), '#2C4FA6', 0.85)
    img = mk_lapis(img, tpanel, seed + 30)
    tin = M(lambda dr, s: dr.rectangle([(tx0 + 8) * s, (ty0 + 8) * s, (tx1 - 8) * s, (ty1 - 8) * s], fill=255))
    st, lv, eyes = mk_band(tx0 + 8, tx1 - 8, tc, (ty1 - ty0 - 16) / 2, 62, phase=0.0, leafk=1.1)
    img = mk_leafgold(img, mk_draw_scroll(st, lv, 1.9) * tin, seed + 31, width=1.0, outline=0.5, sh=False)
    img = mk_leafgold(img, M(lambda dr, s: dr.rectangle([tx0 * s, ty0 * s, tx1 * s, ty1 * s], outline=255, width=int(6.5 * s))), seed + 32, width=1.5)
    scx, scy, sr = 450, tc, 48
    sh_pts = [(scx + (sr + 4) * np.cos(t), scy + (sr + 4) * np.sin(t)) for t in np.linspace(0, 2 * np.pi, 130, endpoint=False)]
    img = paint(img, mk_lines(mk_fringe(sh_pts, outward(sh_pts, scx, scy), 17, 9), 1.4), '#2C4FA6', 0.9)
    img = mk_leafgold(img, M(lambda dr, s: mk_rosette(dr, s, scx, scy, sr, 12, 0.74)), seed + 33, width=2.6)
    img = paint(img, mk_dots([(scx, scy)], 26), MK_LAPIS, 1.0)
    img = mk_leafgold(img, M(lambda dr, s: mk_rosette(dr, s, scx, scy, 21, 8, 0.42)), seed + 34, width=1.4)
    img = paint(img, mk_dots([(scx, scy)], 6), MK_RED, 1.0)
    pen = leaf_pts(450, scy + sr - 3, 450, 1572, 14)
    ppts = resample(pen, 6.0)
    img = paint(img, mk_lines([sg for sg in mk_fringe(ppts, outward(ppts, 450, 1530), 11, 5) if sg[0][1] > ty1 + 10], 1.3), '#2C4FA6', 0.9)
    img = mk_leafgold(img, M(lambda dr, s: dr.polygon(P(pen, s), fill=255)), seed + 35, width=2.2)
    img = paint(img, M(lambda dr, s: dr.polygon(P(leaf_pts(450, scy + sr + 6, 450, 1550, 6), s), fill=255)), MK_LAPIS, 0.95)

    # small gold rosettes where the text block's corners are ruled
    for (qx, qy) in ((fx0 + 28, 496), (fx1 - 28, 496), (fx0 + 28, 1372), (fx1 - 28, 1372)):
        img = mk_leafgold(img, M(lambda dr, s, qx=qx, qy=qy: mk_rosette(dr, s, qx, qy, 10, 6, 0.4)), seed + 40, width=1.0)
        img = paint(img, mk_dots([(qx, qy)], 2.8), MK_RED, 1.0)
    return finish(img, vig=0.14, gr=0.008, seed=seed)


# ------------------------------------------------------------------ Emirati: a sambuk drawn as a cyanotype blueprint
class Ink:
    """White line work on the blueprint at 3x, in card px."""

    def __init__(self, ss=3):
        from PIL import Image, ImageDraw
        self.s = ss
        self.im = Image.new('L', (W * ss, H * ss), 0)
        self.d = ImageDraw.Draw(self.im)

    def poly(self, pts, w=1.4, closed=False):
        s = self.s
        p = P(pts + ([pts[0]] if closed else []), s)
        self.d.line(p, fill=255, width=max(1, int(round(w * s))), joint='curve')

    def dashed(self, pts, w=1.0, on=10, off=6):
        p = np.array(pts, F)
        seg = np.hypot(*(p[1:] - p[:-1]).T)
        s_ = np.concatenate([[0], np.cumsum(seg)])
        t = 0.0
        while t < s_[-1]:
            t1 = min(t + on, s_[-1])
            ts = np.linspace(t, t1, 6)
            self.poly(list(zip(np.interp(ts, s_, p[:, 0]), np.interp(ts, s_, p[:, 1]))), w)
            t = t1 + off

    def dashdot(self, pts, w=1.0):
        p = np.array(pts, F)
        seg = np.hypot(*(p[1:] - p[:-1]).T)
        s_ = np.concatenate([[0], np.cumsum(seg)])
        t = 0.0
        while t < s_[-1]:
            for ln, gap in ((22, 5), (3, 5)):
                t1 = min(t + ln, s_[-1])
                ts = np.linspace(t, t1, 4)
                self.poly(list(zip(np.interp(ts, s_, p[:, 0]), np.interp(ts, s_, p[:, 1]))), w)
                t = t1 + gap

    def arrow(self, x, y, ang, L=11, w=1.2):
        a1, a2 = ang + np.pi - 0.28, ang + np.pi + 0.28
        self.d.polygon(P([(x, y), (x + L * np.cos(a1), y + L * np.sin(a1)), (x + L * np.cos(a2), y + L * np.sin(a2))], self.s), fill=255)

    def dim(self, x0, y0, x1, y1, w=1.0):
        self.poly([(x0, y0), (x1, y1)], w)
        a = np.arctan2(y1 - y0, x1 - x0)
        self.arrow(x1, y1, a)
        self.arrow(x0, y0, a + np.pi)

    def text(self, x, y, t, size, anchor='mm', rtl=True, font='Alexandria'):
        s = self.s
        self.d.text((x * s, y * s), t, font=face(font, size * s), fill=255, anchor=anchor, direction='rtl' if rtl else 'ltr', language='ar' if rtl else 'en')

    def circle(self, x, y, r, w=1.0, fill=False):
        s = self.s
        if fill:
            self.d.ellipse([(x - r) * s, (y - r) * s, (x + r) * s, (y + r) * s], fill=255)
        else:
            self.d.ellipse([(x - r) * s, (y - r) * s, (x + r) * s, (y + r) * s], outline=255, width=max(1, int(round(w * s))))

    def mask(self):
        from PIL import Image
        return np.asarray(self.im.resize((W, H), Image.LANCZOS)).astype(F) / 255


def bp_paper(seed):
    """Cyanotype paper: Prussian blue that took the light a little unevenly, paler toward the worn edges."""
    x, y = grid(H, W)
    base = C('#1C4A82')
    mott = fbm(H, W, 4, 4, seed) - 0.5
    blot = fbm(H, W, 14, 3, seed + 1) - 0.5
    fib = fbm(H, W, 200, 2, seed + 2) - 0.5
    img = (np.zeros((H, W, 3), F) + base) * (1 + 0.10 * mott + 0.05 * blot + 0.05 * fib)[..., None]
    # under-exposed patches go a touch greener and paler
    pale = np.clip(sstep(0.62, 0.9, fbm(H, W, 5, 3, seed + 3)), 0, 1) * 0.35
    img = img * (1 - pale[..., None]) + pale[..., None] * C('#3C6D9A')
    edge = np.minimum(np.minimum(x, W - x), np.minimum(y, H - y))
    wear = np.exp(-edge / 22.0) * (0.5 + 0.5 * fbm(H, W, 40, 2, seed + 4))
    img = img * (1 - 0.35 * wear[..., None]) + (wear * 0.35)[..., None] * C('#6F93B8')
    return np.clip(img, 0, 1)


def bp_lerp(a, b, t):
    return [(xa + (xb - xa) * t, ya + (yb - ya) * t) for (xa, ya), (xb, yb) in zip(a, b)]


def d_sanbuk(seed=81):
    img = bp_paper(seed)
    strong, thin, ghost = Ink(), Ink(), Ink()
    # ---- sheet border with zone marks
    bx0, by0, bx1, by1 = 40, 40, 860, 1560
    strong.poly([(bx0, by0), (bx1, by0), (bx1, by1), (bx0, by1)], 2.0, closed=True)
    thin.poly([(bx0 + 12, by0 + 12), (bx1 - 12, by0 + 12), (bx1 - 12, by1 - 12), (bx0 + 12, by1 - 12)], 1.0, closed=True)
    cols, rows = 4, 6
    for i in range(1, cols):
        xx = bx0 + (bx1 - bx0) * i / cols
        for yy in (by0, by1 - 12):
            thin.poly([(xx, yy), (xx, yy + 12)], 1.0)
    for i in range(cols):
        xx = bx0 + (bx1 - bx0) * (i + 0.5) / cols
        thin.text(xx, by0 + 6.5, str(cols - i), 9, rtl=False)
        thin.text(xx, by1 - 5.5, str(cols - i), 9, rtl=False)
    for j in range(1, rows):
        yy = by0 + (by1 - by0) * j / rows
        for xx in (bx0, bx1 - 12):
            thin.poly([(xx, yy), (xx + 12, yy)], 1.0)
    for j in range(rows):
        yy = by0 + (by1 - by0) * (j + 0.5) / rows
        thin.text(bx0 + 6.5, yy, 'ABCDEF'[j], 9, rtl=False)
        thin.text(bx1 - 5.5, yy, 'ABCDEF'[j], 9, rtl=False)

    # ---- the sambuk in elevation
    WL, KEEL = 556, 598
    keel = bez3((204, 598), (360, 601), (560, 601), (642, 598), n=40)
    stem = bez3((642, 598), (724, 590), (786, 540), (818, 474), n=40)
    sheer = bez3((818, 474), (640, 514), (360, 516), (150, 440), n=80)
    transom = bez3((150, 440), (160, 486), (186, 536), (204, 598), n=30)
    hull = keel + stem[1:] + sheer[1:] + transom[1:]
    strong.poly(hull, 2.4, closed=True)
    # stem head post and the stern's high poop rail
    strong.poly([(818, 474), (834, 446)], 2.4)
    rail = bez3((812, 458), (640, 496), (360, 498), (262, 470), n=60)
    thin.poly(rail, 1.3)
    poop = bez3((262, 470), (230, 452), (190, 432), (146, 420), n=20)
    thin.poly(poop, 1.3)
    thin.poly([(146, 420), (150, 440)], 1.3)
    for t in np.linspace(0.04, 0.96, 26):
        i = int(t * (len(rail) - 1))
        px, py = rail[i]
        j = int(np.argmin([abs(sx - px) for sx, sy in sheer]))
        thin.poly([(px, py), (px, sheer[j][1])], 0.9)
    for t in np.linspace(0.1, 0.9, 6):
        i = int(t * (len(poop) - 1))
        px, py = poop[i]
        j = int(np.argmin([abs(sx - px) for sx, sy in sheer]))
        thin.poly([(px, py), (px, sheer[j][1])], 0.9)
    # planking: strakes run between the sheer and the keel
    top = bez3((812, 484), (640, 522), (360, 524), (158, 452), n=60)
    bot = bez3((700, 584), (560, 594), (360, 594), (200, 590), n=60)
    for t in np.linspace(0.18, 0.86, 6):
        thin.poly(bp_lerp(top, bot, t), 0.8)
    # rubbing strake and the carved band at the stern
    thin.poly(bez3((806, 492), (640, 530), (360, 532), (160, 462), n=60), 1.6)
    for k in range(5):
        thin.circle(176 + k * 18, 452 + k * 2, 4.2, 0.8)
    # rudder
    strong.poly([(188, 548), (162, 552), (158, 614), (206, 614), (204, 598)], 1.6)
    thin.poly([(178, 552), (178, 612)], 0.8)
    thin.poly([(176, 552), (168, 426)], 1.2)
    # waterline, dashed, with its triangle mark
    thin.dashed([(96, WL), (870, WL)], 1.1, 16, 7)
    thin.d.polygon(P([(860, WL - 3), (850, WL - 17), (870, WL - 17)], 3), outline=255, width=3)
    # stations
    for i in range(11):
        xx = 204 + (642 - 204) * i / 10
        ghost.poly([(xx, 470), (xx, 612)], 0.9)
        thin.poly([(xx, 612), (xx, 622)], 0.9)
        thin.text(xx, 632, str(i), 10, rtl=False)
    # mast, raked forward, and its step
    m0, m1 = (520, 512), (560, 292)
    strong.poly([(m0[0] - 6, m0[1]), (m1[0] - 3, m1[1])], 1.8)
    strong.poly([(m0[0] + 6, m0[1]), (m1[0] + 3, m1[1])], 1.8)
    thin.circle(m1[0] - 2, m1[1] - 6, 6, 1.0)
    # the yard hoisted at the masthead, and the lateen sail under it
    yA, yB = (852, 432), (96, 94)
    strong.poly([yA, yB], 2.6)
    tack, peak, clew = (842, 438), (104, 98), (214, 430)
    foot = bez3(tack, (640, 452), (380, 452), clew, n=60)
    leech = bez3(peak, (150, 200), (196, 330), clew, n=60)
    strong.poly(foot, 1.8)
    strong.poly(leech, 1.8)
    # seams parallel to the leech, cloth by cloth
    yv = np.array(yB, F) - np.array(yA, F)
    for k in range(1, 22):
        t = k / 22.0
        fx, fy = foot[int(t * (len(foot) - 1))]
        u = (fx - yA[0]) / yv[0]
        hx, hy = yA[0] + yv[0] * u * 1.0, yA[1] + yv[1] * u * 1.0
        # the seam leans like the leech
        thin.poly([(fx, fy - 3), (hx - (1 - t) * 18, hy + 4)], 0.7)
    # reef points along the foot
    for t in np.linspace(0.08, 0.92, 18):
        fx, fy = foot[int(t * (len(foot) - 1))]
        thin.poly([(fx, fy - 10), (fx, fy + 1)], 0.7)
    # rigging: halyard and shrouds to the rail, the sheet to the stern
    thin.poly([(m1[0], m1[1]), (300, 470)], 0.9)
    thin.poly([(m1[0], m1[1]), (612, 500)], 0.9)
    thin.poly([(m1[0], m1[1]), (468, 506)], 0.9)
    thin.poly([clew, (176, 424)], 0.9)
    thin.poly([tack, (820, 470)], 0.9)
    # pennant at the peak
    thin.poly([(96, 94), (78, 74)], 1.0)
    thin.d.polygon(P([(78, 74), (112, 66), (84, 84)], 3), outline=255, width=3)
    # yard angle, measured at the masthead
    ang = np.arctan2(yB[1] - yA[1], yB[0] - yA[0])
    th = np.linspace(np.pi, ang + 2 * np.pi, 30)
    cxa, cya = m1[0] - 2, m1[1] + 8
    thin.poly([(cxa + 84 * np.cos(t), cya + 84 * np.sin(t)) for t in th], 0.9)
    thin.arrow(cxa + 84 * np.cos(th[-1]), cya + 84 * np.sin(th[-1]), th[-1] + np.pi / 2, L=8)
    thin.poly([(cxa - 104, cya), (cxa - 10, cya)], 0.8)
    thin.text(cxa - 104, cya - 20, '24°', 14, rtl=False, font='Amiri-Regular')
    # overall length
    thin.poly([(150, 446), (150, 664)], 0.8)
    thin.poly([(834, 446), (834, 664)], 0.8)
    thin.dim(150, 656, 834, 656, 1.0)
    thin.text(492, 676, 'الطول الكلي 18.60 م', 13)
    # draught at the bow
    thin.dim(868, WL, 868, KEEL, 0.9)
    # faint construction lines left from the drawing: buttocks and a diagonal
    for yy in (572, 586):
        ghost.poly(bp_lerp(bez3((206, yy), (400, yy), (560, yy), (690, yy - 14), n=20), bez3((206, yy), (400, yy), (560, yy), (690, yy - 14), n=20), 0), 0.8)
    ghost.poly([(204, 470), (642, 612)], 0.8)
    ghost.poly([(m1[0], 120), (m1[0], 700)], 0.8)

    # ---- the body plan, small, bottom left: sections either side of the centre line
    cx0, wl0, kb = 190, 1478, 1518
    thin.dashdot([(cx0, 1426), (cx0, 1530)], 0.9)
    for yy in (1458, 1478, 1498):
        ghost.poly([(cx0 - 92, yy), (cx0 + 92, yy)], 0.8)
    thin.poly([(cx0 - 96, wl0), (cx0 + 96, wl0)], 0.9)
    for k, (b, deck, full) in enumerate([(80, 1436, 0.9), (72, 1440, 0.7), (58, 1446, 0.5), (40, 1452, 0.3), (20, 1458, 0.15)]):
        for sgn in (1, -1):
            pts = bez3((cx0, kb), (cx0 + sgn * b * (0.35 + 0.5 * full), kb), (cx0 + sgn * b, kb - 30 * (0.5 + full)), (cx0 + sgn * b * (1.04 - 0.04 * k), deck), n=30)
            (strong if k == 0 else thin).poly(pts, 1.4 if k == 0 else 0.9)
    thin.text(cx0, 1538, 'القطاعات', 11)

    # ---- a wind rose in the open sky, north marked in Arabic
    wx, wy, wr = 714, 186, 50
    thin.circle(wx, wy, wr, 1.0)
    thin.circle(wx, wy, wr - 7, 0.7)
    for i in range(32):
        a = i * np.pi / 16
        L = 7 if i % 4 else 0
        if L:
            thin.poly([(wx + (wr - 7) * np.cos(a), wy + (wr - 7) * np.sin(a)), (wx + wr * np.cos(a), wy + wr * np.sin(a))], 0.7)
    for i in range(8):
        a = -np.pi / 2 + i * np.pi / 4
        big = (i % 2 == 0)
        tip = wr + (14 if big else -6)
        side = 9 if big else 6
        p1 = (wx + tip * np.cos(a), wy + tip * np.sin(a))
        p2 = (wx + side * np.cos(a + np.pi / 2), wy + side * np.sin(a + np.pi / 2))
        p3 = (wx + side * np.cos(a - np.pi / 2), wy + side * np.sin(a - np.pi / 2))
        (strong if big else thin).poly([p2, p1, p3], 1.1 if big else 0.8)
        if i == 0:
            strong.d.polygon(P([(wx, wy), p1, p2], 3), fill=255)
    strong.text(wx, wy - wr - 26, 'ش', 15, font='Amiri-Bold')
    # ---- scale bar
    sx0, sy = 318, 1524
    for k in range(5):
        x0_, x1_ = sx0 + k * 40, sx0 + (k + 1) * 40
        if k % 2 == 0:
            strong.d.rectangle([x0_ * 3, (sy - 4) * 3, x1_ * 3, (sy + 4) * 3], fill=255)
        else:
            thin.d.rectangle([x0_ * 3, (sy - 4) * 3, x1_ * 3, (sy + 4) * 3], outline=255, width=3)
        thin.text(x0_, sy + 16, str(k), 10, rtl=False)
    thin.text(sx0 + 200, sy + 16, '5 م', 10)

    # ---- title block, bottom right
    tx0, ty0, tx1, ty1 = 560, 1448, 848, 1548
    strong.poly([(tx0, ty0), (tx1, ty0), (tx1, ty1), (tx0, ty1)], 1.6, closed=True)
    thin.poly([(tx0, ty0 + 44), (tx1, ty0 + 44)], 1.0)
    thin.poly([(tx0, ty0 + 72), (tx1, ty0 + 72)], 1.0)
    thin.poly([(tx0 + 150, ty0 + 44), (tx0 + 150, ty1)], 1.0)
    strong.text((tx0 + tx1) / 2, ty0 + 23, 'سنبوك', 24, font='Amiri-Bold')
    thin.text(tx1 - 70, ty0 + 58, 'المقياس 1:50', 11)
    thin.text(tx0 + 75, ty0 + 58, 'اللوحة 1 / 1', 11)
    thin.text(tx1 - 70, ty0 + 86, 'الواجهة الجانبية', 11)
    thin.text(tx0 + 75, ty0 + 86, 'دبي', 11)

    # ---- ink the sheet: lines bleed a little into the blue, as a print does
    line_col = C('#E8F1FB')
    for m, k in ((ghost.mask(), 0.16), (thin.mask(), 0.78), (strong.mask(), 0.94)):
        img = comp(img, line_col, np.clip(blur(m, 1.3) * 0.35 * k + m * k, 0, 1))
    return finish(img, vig=0.18, gr=0.012, seed=seed)
