"""Invitation backgrounds, part Q: an Egyptian love letter rising out of an airmail envelope (katb, engagement),
fireworks over a Kuwaiti dhow harbour at blue hour (graduation, gatherings), and floating candles among lotus
flowers on a pond at dusk (Egyptian; newborn, henna night)."""
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont
from kit import *  # noqa: F401,F403
from kit import shadow, shift, H, W, C, F, P, M, foil, ellipse, line, bez, bez3, leaf_pts, finish, fbm, blur, grain, comp, grid, rng, hexc, ramp, norm01, linen, stars_field
from designs_b import paper
from designs_g import sstep, Pile, resample
from designs_j import unit3
from designs_l import poly, blur_xy, smooth_curve

SERIF_B = '/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf'


def lmask(w, h, fn, ss=3):
    """Mask of a local w x h patch from a PIL drawing function fn(draw, scale)."""
    im = Image.new('L', (int(w * ss), int(h * ss)), 0)
    fn(ImageDraw.Draw(im), ss)
    return np.asarray(im.resize((int(w), int(h)), Image.LANCZOS)).astype(F) / 255.0


def place(img, rgb, a, cx, cy, ang, sh=None):
    """Rotate a local layer by ang degrees (counter-clockwise) about its centre and composite it centred on (cx, cy)."""
    h, w = a.shape
    T = cv2.getRotationMatrix2D((w / 2, h / 2), ang, 1.0)
    T[0, 2] += cx - w / 2
    T[1, 2] += cy - h / 2
    A = cv2.warpAffine(a.astype(F), T, (W, H), flags=cv2.INTER_LINEAR, borderValue=0)
    R = cv2.warpAffine((rgb * a[..., None]).astype(F), T, (W, H), flags=cv2.INTER_LINEAR, borderValue=0)
    R = R / np.maximum(A[..., None], 1e-4)
    if sh:
        img = shadow(img, A, *sh)
    return comp(img, np.clip(R, 0, 1), np.clip(A, 0, 1)), A


def lcomp(dst, rgb, a, x0, y0):
    """Composite a local layer into a local canvas at (x0, y0)."""
    h, w = a.shape
    H2, W2 = dst.shape[:2]
    xs, ys, xe, ye = max(0, x0), max(0, y0), min(W2, x0 + w), min(H2, y0 + h)
    if xs >= xe or ys >= ye:
        return dst
    aa = np.clip(a[ys - y0:ye - y0, xs - x0:xe - x0], 0, 1)[..., None]
    dst[ys:ye, xs:xe] = dst[ys:ye, xs:xe] * (1 - aa) + rgb[ys - y0:ye - y0, xs - x0:xe - x0] * aa
    return dst


def lshadow(dst, a, x0, y0, dx, dy, s, k, col=(0.12, 0.14, 0.2)):
    h, w = a.shape
    H2, W2 = dst.shape[:2]
    full = np.zeros((H2, W2), F)
    xs, ys, xe, ye = max(0, x0 + dx), max(0, y0 + dy), min(W2, x0 + dx + w), min(H2, y0 + dy + h)
    if xs < xe and ys < ye:
        full[ys:ye, xs:xe] = a[ys - y0 - dy:ye - y0 - dy, xs - x0 - dx:xe - x0 - dx]
    sh = blur(full, s) * k
    return dst * (1 - sh[..., None]) + np.array(col, F) * sh[..., None]


# ------------------------------------------------------------------ Egyptian: a love letter rising out of an airmail envelope, stamps, postmark and a jasmine sprig
def stamp_paper(w, h, per=9.5, rad=3.2):
    """Postage stamp outline with perforation bites along every edge."""
    def fn(d, s):
        d.rectangle([0, 0, w * s - 1, h * s - 1], fill=255)
        for (L, horiz) in ((w, True), (h, False)):
            n = max(2, int(round(L / per)))
            for i in range(n + 1):
                t = i * L / n
                for edge in (0, (h if horiz else w)):
                    x, y = (t, edge) if horiz else (edge, t)
                    d.ellipse([(x - rad) * s, (y - rad) * s, (x + rad) * s, (y + rad) * s], fill=0)
    return lmask(w, h, fn, 4)


def art_felucca(aw, ah):
    """Stamp picture: a felucca on the Nile at sunset, palms on the far bank."""
    yy, xx = np.mgrid[0:ah, 0:aw].astype(F)
    hz = ah * 0.66
    sky = ramp(np.clip(yy / hz, 0, 1), [(0, hexc('E9A04E')), (0.5, hexc('EF8E5A')), (1, hexc('F6C59A'))])
    sun = np.clip(12.5 - np.hypot(xx - aw * 0.68, yy - hz * 0.74) + 0.5, 0, 1)
    sky = comp(sky, np.zeros_like(sky) + C('#FFF1CF'), sun)
    water = ramp(np.clip((yy - hz) / (ah - hz), 0, 1), [(0, hexc('3F7EA2')), (1, hexc('1E4B72'))])
    glit = np.exp(-((xx - aw * 0.68) / 5.0) ** 2) * (0.5 + 0.5 * np.sin(yy * 1.9)) ** 3
    water = water + glit[..., None] * np.array([0.95, 0.62, 0.3], F) * 0.55
    img = np.where((yy < hz)[..., None], sky, water)

    def bank(d, s):
        d.polygon(P([(0, hz - 5), (aw * 0.35, hz - 3), (aw * 0.42, hz), (0, hz)], s), fill=255)
        for (px, ph) in ((aw * 0.1, 22), (aw * 0.2, 17)):
            tx, ty = px + 1.5, hz - ph
            d.line(P([(px, hz - 3), (tx, ty)], s), fill=255, width=int(1.8 * s))
            for a in np.linspace(-2.9, -0.25, 6):
                d.line(P(bez((tx, ty), (tx + 5 * np.cos(a), ty + 5 * np.sin(a)), (tx + 8.5 * np.cos(a), ty + 8.5 * np.sin(a) + 4), 8), s), fill=255, width=int(1.5 * s))

    img = comp(img, np.zeros_like(img) + C('#5B3A2E'), lmask(aw, ah, bank))
    sail = lmask(aw, ah, lambda d, s: d.polygon(P([(aw * 0.27, hz - 6), (aw * 0.6, ah * 0.1), (aw * 0.71, hz - 7)], s), fill=255))
    sh = 0.86 + 0.14 * np.clip((xx - aw * 0.27) / (aw * 0.44), 0, 1)
    img = comp(img, np.clip(C('#FBF1E2') * sh[..., None], 0, 1), sail)
    rig = lmask(aw, ah, lambda d, s: (d.line(P([(aw * 0.22, hz - 2), (aw * 0.64, ah * 0.05)], s), fill=255, width=int(1.6 * s)),
                                       d.polygon(P([(aw * 0.16, hz - 4), (aw * 0.84, hz - 4), (aw * 0.74, hz + 5), (aw * 0.27, hz + 5)], s), fill=255)))
    img = comp(img, np.zeros_like(img) + C('#3A261D'), rig)
    return np.clip(img, 0, 1)


def art_lotus(aw, ah):
    """Stamp picture: a Pharaonic lotus rising from the water on a teal ground."""
    yy, xx = np.mgrid[0:ah, 0:aw].astype(F)
    img = ramp(np.clip(yy / ah, 0, 1), [(0, hexc('2E8A86')), (1, hexc('1D5F63'))])
    halo = np.exp(-((xx - aw / 2) ** 2 + (yy - ah * 0.42) ** 2) / (aw * 0.42) ** 2)
    img = img + halo[..., None] * np.array([0.12, 0.16, 0.12], F)
    cx, by = aw / 2, ah * 0.62

    def stem(d, s):
        d.line(P(bez((cx, by), (cx - 3, ah * 0.78), (cx + 2, ah * 0.9)), s), fill=255, width=int(2.4 * s))
        d.polygon(P(leaf_pts(cx, by + 2, cx - aw * 0.3, by - ah * 0.14, 6), s), fill=255)
        d.polygon(P(leaf_pts(cx, by + 2, cx + aw * 0.3, by - ah * 0.14, 6), s), fill=255)

    img = comp(img, np.zeros_like(img) + C('#7CC08F'), lmask(aw, ah, stem))
    for (tip, w_, col) in (((cx - aw * 0.31, ah * 0.2), 10, '#F2A3BD'), ((cx + aw * 0.31, ah * 0.2), 10, '#F2A3BD'), ((cx, ah * 0.1), 11, '#F8C3D3')):
        m = lmask(aw, ah, lambda d, s, tip=tip, w_=w_: d.polygon(P(leaf_pts(cx, by, tip[0], tip[1], w_), s), fill=255))
        g = 0.82 + 0.25 * np.clip((by - yy) / (by - ah * 0.1), 0, 1)
        img = comp(img, np.clip(C(col) * g[..., None], 0, 1), m)
    vein = lmask(aw, ah, lambda d, s: d.line(P([(cx, by - 4), (cx, ah * 0.2)], s), fill=255, width=int(1.2 * s)))
    img = comp(img, np.zeros_like(img) + C('#D9668E'), vein * 0.8)
    wl = lmask(aw, ah, lambda d, s: [d.line(P([(aw * 0.12 + k * 7, ah * (0.86 + 0.045 * k)), (aw * 0.88 - k * 7, ah * (0.86 + 0.045 * k))], s), fill=255, width=int(1.3 * s)) for k in range(3)])
    img = comp(img, np.zeros_like(img) + C('#9FD8D0'), wl * 0.7)
    return np.clip(img, 0, 1)


def make_stamp(w, h, art, value, seed, val_col='#FFFFFF'):
    """A whole stamp: perforated paper, a thin frame and the picture, with a little denomination."""
    m = stamp_paper(w, h)
    rgb = np.zeros((h, w, 3), F) + C('#FBF8F0')
    rgb = rgb * (0.97 + 0.05 * fbm(h, w, 20, 2, seed))[..., None]
    mg = 8
    pic = art(w - 2 * mg, h - 2 * mg)
    rgb[mg:h - mg, mg:w - mg] = pic
    im = Image.fromarray((np.clip(rgb, 0, 1) * 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    try:
        f = ImageFont.truetype(SERIF_B, 13)
        d.text((mg + 5, mg + 3), value, font=f, fill=val_col)
    except OSError:
        pass
    d.rectangle([mg - 3, mg - 3, w - mg + 2, h - mg + 2], outline=(214, 204, 186), width=1)
    rgb = np.asarray(im).astype(F) / 255
    return rgb, m


def plane_icon(d, s, cx, cy, k):
    """A small airliner seen from above, nose to the right."""
    def T(pts):
        return P([(cx + x * k, cy + y * k) for x, y in pts], s)
    d.polygon(T([(-14, -1.6), (11, -1.8), (15, 0), (11, 1.8), (-14, 1.6)]), fill=255)
    d.polygon(T([(-1, -1.5), (-6, -12), (-3.5, -12), (5, -1.5)]), fill=255)
    d.polygon(T([(-1, 1.5), (-6, 12), (-3.5, 12), (5, 1.5)]), fill=255)
    d.polygon(T([(-12, -1), (-15, -5.5), (-13.5, -5.5), (-9, -1)]), fill=255)
    d.polygon(T([(-12, 1), (-15, 5.5), (-13.5, 5.5), (-9, 1)]), fill=255)


def ink(dst, m, col, seed, k=0.78):
    """Rubber-stamp ink: patchy coverage with a little bleed."""
    h, w = m.shape
    patch = sstep(0.28, 0.62, fbm(h, w, 34, 3, seed)) * 0.55 + 0.45
    speck = (fbm(h, w, 160, 1, seed + 1) > 0.36).astype(F) * 0.25 + 0.75
    a = np.clip(blur(m, 0.5) * patch * speck * k, 0, 1)
    return comp(dst, np.zeros_like(dst) + C(col), a)


def leaf_layer(img, p0, p1, wd, col, seed, sh=(3, 5, 3, 0.25)):
    """A pointed leaf with a lit and a shaded half and a pale midrib."""
    (x0, y0), (x1, y1) = p0, p1
    m = poly(leaf_pts(x0, y0, x1, y1, wd))
    X, Y = grid(H, W)
    side = ((x1 - x0) * (Y - y0) - (y1 - y0) * (X - x0)) > 0
    L = np.hypot(x1 - x0, y1 - y0)
    t = np.clip(((X - x0) * (x1 - x0) + (Y - y0) * (y1 - y0)) / (L * L), 0, 1)
    base = C(col)
    shade = np.where(side, 1.08, 0.84) * (0.9 + 0.16 * t)
    rgb = base[None, None, :] * shade[..., None] * (0.96 + 0.06 * fbm(H, W, 40, 2, seed))[..., None]
    img = shadow(img, m, *sh)
    img = comp(img, np.clip(rgb, 0, 1), m)
    rib = M(lambda d, s: line(d, s, [(x0, y0), (x0 + (x1 - x0) * 0.86, y0 + (y1 - y0) * 0.86)], 1.1))
    return comp(img, np.clip(base * 1.35, 0, 1)[None, None, :] + np.zeros_like(img), rib * m * 0.55)


def jasmine(pile, cx, cy, R, rot, col='#FFFDF7'):
    """Five-petalled jasmine seen from above, with a creamy centre."""
    for i in range(5):
        a = rot + i * 2 * np.pi / 5
        pile.add(cx + 0.5 * R * np.cos(a), cy + 0.5 * R * np.sin(a), 0.56 * R, 0.33 * R, a, C(col) * (1.2 + 0.03 * np.cos(a * 3)), 0.4, 0.25, crease=0.08)
    pile.add(cx, cy, 0.18 * R, 0.18 * R, 0, C('#F4E2A8') * 1.1, 0.6, 0.2)


def d_jawab():
    X, Y = grid(H, W)
    r = rng(9601)
    # ---- a powder-blue linen cloth, window light from the top left
    img = linen('#C6D4DE', 9602, 0.075)
    img = img * (1.06 - 0.13 * ((X / W) * 0.35 + (Y / H) * 0.65))[..., None]
    img = img * (1 + 0.035 * (fbm(H, W, 3, 3, 9603) - 0.5))[..., None]

    # ---- the letter: an ivory card with a gold double rule and a little heart flourish
    cx0, cx1, cy0, cy1 = 118, 782, 118, 1250
    card = M(lambda d, s: d.rounded_rectangle([cx0 * s, cy0 * s, cx1 * s, cy1 * s], radius=7 * s, fill=255))
    img = shadow(img, card, 7, 14, 16, 0.3, (0.08, 0.13, 0.22))
    img = shadow(img, card, 1, 2, 2, 0.18, (0.08, 0.13, 0.22))
    sheet = paper(H, W, 9604, 'FBF6EA')
    chain = 1 - 0.016 * np.exp(-(((X - cx0) % 27.0) - 13.5) ** 2 / 1.2)
    laid = 1 - 0.007 * (0.5 + 0.5 * np.sin(Y * 2 * np.pi / 3.1))
    sheet = sheet * (chain * laid)[..., None]
    sheet = sheet * (1.02 - 0.05 * ((Y - cy0) / (cy1 - cy0)) - 0.02 * ((X - cx0) / (cx1 - cx0)))[..., None]
    img = comp(img, np.clip(sheet, 0, 1), card)
    rules = M(lambda d, s: (d.rounded_rectangle([(cx0 + 20) * s, (cy0 + 20) * s, (cx1 - 20) * s, (cy1 + 60) * s], radius=4 * s, outline=255, width=int(2.2 * s)),
                            d.rounded_rectangle([(cx0 + 28) * s, (cy0 + 28) * s, (cx1 - 28) * s, (cy1 + 60) * s], radius=3 * s, outline=255, width=int(1.0 * s))))
    img = foil(img, rules * card, 'gold', width=1.4, seed=9605, sh=(1, 1, 1.2, 0.16))
    hx, hy = 450, 166

    def flourish(d, s):
        heart = []
        for t in np.linspace(0, 2 * np.pi, 80):
            x = 16 * np.sin(t) ** 3
            y = -(13 * np.cos(t) - 5 * np.cos(2 * t) - 2 * np.cos(3 * t) - np.cos(4 * t))
            heart.append((hx + x * 0.62, hy + y * 0.62))
        d.polygon(P(heart, s), fill=255)
        for sg in (-1, 1):
            pts = bez3((hx + sg * 16, hy + 1), (hx + sg * 50, hy + 10), (hx + sg * 80, hy - 14), (hx + sg * 112, hy + 2), 40)
            line(d, s, pts, 1.8)
            curl = [(hx + sg * (112 + 9 * np.sin(a)), hy - 6 + 9 * np.cos(a)) for a in np.linspace(0.3, 5.2, 24)]
            line(d, s, curl, 1.5)
            line(d, s, bez((hx + sg * 52, hy + 6), (hx + sg * 62, hy + 22), (hx + sg * 78, hy + 18), 16), 1.3)
            ellipse(d, s, hx + sg * 136, hy + 2, 2.6, 2.6, fill=255)
    img = foil(img, M(flourish), 'gold', width=1.6, seed=9606, sh=(1, 2, 1.5, 0.2))

    # ---- the airmail envelope, drawn flat and then laid down at a slight angle
    EW, EH = 800, 560
    U, V = np.meshgrid(np.arange(EW, dtype=F), np.arange(EH, dtype=F))
    env_m = lmask(EW, EH, lambda d, s: d.rounded_rectangle([3 * s, 3 * s, (EW - 3) * s, (EH - 3) * s], radius=5 * s, fill=255))
    env = paper(EH, EW, 9607, 'F6F0E4')
    env = env * (1.03 - 0.06 * (V / EH) - 0.03 * (U / EW))[..., None]
    de = np.minimum(np.minimum(U - 3, EW - 3 - U), np.minimum(V - 3, EH - 3 - V))
    band = sstep(6.0, 7.5, de) * sstep(31.5, 30.0, de)
    ph = ((U + V) / 31.0) % 1.0
    red = sstep(0.0, 0.03, ph) * sstep(0.4, 0.37, ph)
    navy = sstep(0.5, 0.53, ph) * sstep(0.9, 0.87, ph)
    pr = 0.93 + 0.1 * fbm(EH, EW, 70, 2, 9608)
    env = comp(env, np.clip(C('#C3352F') * pr[..., None], 0, 1), band * red)
    env = comp(env, np.clip(C('#20397A') * pr[..., None], 0, 1), band * navy)
    # address lines, waiting for a name
    lines = lmask(EW, EH, lambda d, s: [d.line([(300 * s, (y + 0.5) * s), (700 * s, (y + 0.5) * s)], fill=255, width=int(1.3 * s)) for y in (352, 404, 456)])
    env = comp(env, np.zeros_like(env) + C('#8D99B2'), lines * 0.55)
    # airmail label: navy with a white plane
    lx = 236
    lab = lmask(EW, EH, lambda d, s: d.rounded_rectangle([lx * s, 62 * s, (lx + 168) * s, 118 * s], radius=5 * s, fill=255))
    env = comp(env, np.clip(C('#213F8F') * (0.95 + 0.08 * fbm(EH, EW, 30, 2, 9609))[..., None], 0, 1), lab)
    lab_w = lmask(EW, EH, lambda d, s: (d.rounded_rectangle([(lx + 5) * s, 67 * s, (lx + 163) * s, 113 * s], radius=4 * s, outline=255, width=int(1.2 * s)),
                                        plane_icon(d, s, lx + 46, 90, 1.25),
                                        d.line([((lx + 76) * s, 84 * s), ((lx + 148) * s, 84 * s)], fill=255, width=int(2.4 * s)),
                                        d.line([((lx + 76) * s, 97 * s), ((lx + 132) * s, 97 * s)], fill=255, width=int(2.4 * s))))
    env = comp(env, np.zeros_like(env) + C('#F7F4EC'), lab_w * 0.95)
    # two stamps, slightly askew
    s1, a1 = make_stamp(132, 162, art_felucca, '25', 9610)
    s2, a2 = make_stamp(112, 138, art_lotus, '10', 9611)
    for (rgb_, a_, x0, y0, ang) in ((s2, a2, 520, 78, 5.0), (s1, a1, 628, 52, -3.0)):
        hh, ww = a_.shape
        T = cv2.getRotationMatrix2D((ww / 2, hh / 2), ang, 1.0)
        pad = 14
        T[0, 2] += pad
        T[1, 2] += pad
        A_ = cv2.warpAffine(a_, T, (ww + 2 * pad, hh + 2 * pad))
        R_ = cv2.warpAffine(rgb_ * a_[..., None], T, (ww + 2 * pad, hh + 2 * pad)) / np.maximum(A_[..., None], 1e-4)
        env = lshadow(env, A_, x0 - pad, y0 - pad, 2, 3, 2.5, 0.28)
        env = lcomp(env, np.clip(R_, 0, 1), A_, x0 - pad, y0 - pad)
    # postmark rings over the stamps, wavy cancellation lines running left
    pcx, pcy = 612, 222

    def mark(d, s):
        for rr in (60, 51):
            d.ellipse([(pcx - rr) * s, (pcy - rr) * s, (pcx + rr) * s, (pcy + rr) * s], outline=255, width=int(2.6 * s))
        d.rectangle([(pcx - 50) * s, (pcy - 11) * s, (pcx + 50) * s, (pcy - 9) * s], fill=255)
        d.rectangle([(pcx - 50) * s, (pcy + 9) * s, (pcx + 50) * s, (pcy + 11) * s], fill=255)
        for k, w_ in enumerate((14, 22, 14)):
            x = pcx - 34 + k * 26
            d.rectangle([x * s, (pcy - 4) * s, (x + w_) * s, (pcy + 4) * s], fill=255)
        for a in np.linspace(np.pi * 1.15, np.pi * 1.85, 9):
            ellipse(d, s, pcx + 38 * np.cos(a), pcy + 38 * np.sin(a), 3.2, 1.8, fill=255)
        for a in np.linspace(np.pi * 0.2, np.pi * 0.8, 7):
            ellipse(d, s, pcx + 38 * np.cos(a), pcy + 38 * np.sin(a), 3.0, 1.8, fill=255)
        for k in range(5):
            y0_ = pcy - 30 + k * 15
            pts = [(x, y0_ + 4.5 * np.sin((x - 300) / 13.0)) for x in np.arange(300, pcx - 58, 2.0)]
            d.line(P(pts, s), fill=255, width=int(2.4 * s), joint='curve')
    env = ink(env, lmask(EW, EH, mark), '#283456', 9612, 0.8)
    # paper relief: a soft fold shadow across the middle and the edges catching light
    env = env * (1 - 0.035 * np.exp(-((V - EH * 0.55) / 70) ** 2))[..., None]
    env = env * (1 - 0.06 * sstep(10, 0, de))[..., None]
    img, env_a = place(img, env, env_m, 452, 1346, 2.2, sh=(5, 12, 14, 0.32))

    # ---- a jasmine sprig tied with a red satin ribbon, laid across the corner
    base = (52, 1606)
    stems = [(base, (120, 1420), (200, 1250), (262, 1150)), (base, (84, 1450), (120, 1330), (150, 1232)), (base, (150, 1500), (220, 1440), (268, 1418))]
    stm = M(lambda d, s: [line(d, s, bez3(*st, 50), (3.4, 2.6, 2.2)[i]) for i, st in enumerate(stems)])
    img = shadow(img, stm, 3, 5, 3, 0.25, (0.1, 0.13, 0.2))
    img = comp(img, np.zeros_like(img) + C('#66793F'), stm)
    leaves = [((196, 1262), (138, 1214), 9), ((200, 1256), (258, 1282), 9), ((160, 1350), (102, 1318), 10), ((166, 1340), (226, 1352), 10),
              ((126, 1300), (82, 1262), 8), ((132, 1296), (170, 1262), 8), ((210, 1440), (262, 1470), 9), ((236, 1426), (282, 1392), 8),
              ((104, 1430), (52, 1404), 10), ((118, 1452), (170, 1478), 9)]
    for i, (p0, p1, wd) in enumerate(leaves):
        img = leaf_layer(img, p0, p1, wd, '#557F43' if i % 2 else '#628E4D', 9621 + i)
    pile = Pile()
    for (bx, by, ba) in ((262, 1104, -1.0), (290, 1118, -0.55), (232, 1112, -1.4), (156, 1196, -1.5), (128, 1214, -2.0), (300, 1150, -0.15)):
        pile.add(bx, by, 11, 3.8, ba, C('#F8DCE2'), 0.7, 0.3)
        pile.add(bx - 8 * np.cos(ba), by - 8 * np.sin(ba), 4.2, 3.2, ba, C('#D4879A'), 0.6, 0.2)
    for (fx, fy, R_, rot) in ((252, 1150, 25, 0.3), (214, 1176, 22, 1.1), (284, 1186, 21, 0.7), (240, 1214, 19, 0.2), (176, 1222, 21, 0.9), (148, 1258, 18, 0.4), (204, 1124, 17, 1.3)):
        jasmine(pile, fx, fy, R_, rot)
    for (fx, fy, R_, rot) in ((70, 392, 16, 0.5), (846, 820, 17, 1.4), (838, 330, 14, 0.2)):
        jasmine(pile, fx, fy, R_, rot)
    img = shadow(img, pile.a, 3, 5, 3, 0.3, (0.1, 0.13, 0.2))
    img = comp(img, pile.rgb, pile.a)
    # the ribbon: a band round the stems, two loops and two tails cut in a V
    kx, ky = 92, 1500

    def bow(d, s):
        for sg in (-1, 1):
            loop = [(kx + sg * (8 + 44 * np.sin(t) ** 0.9 * (1 - 0.15 * np.cos(t))), ky - 6 * sg + 22 * np.sin(2 * t) * 0.9 - 4) for t in np.linspace(0, np.pi, 40)]
            d.polygon(P(loop, s), fill=255)
        for (ex, ey) in ((kx - 30, ky + 74), (kx + 26, ky + 80)):
            d.polygon(P([(kx - 5, ky + 4), (kx + 5, ky + 6), (ex + 9, ey), (ex + 2, ey - 9), (ex - 8, ey + 1)], s), fill=255)
        ellipse(d, s, kx, ky, 10, 9, fill=255)
    bm = M(bow)
    sat = 0.72 + 0.42 * (0.5 + 0.5 * np.sin((X - kx) * 0.11 + (Y - ky) * 0.05)) * np.exp(-((Y - ky) / 60) ** 2) + 0.1 * (Y < ky)
    img = shadow(img, bm, 3, 6, 3, 0.32, (0.1, 0.13, 0.2))
    img = comp(img, np.clip(C('#B8232E') * sat[..., None], 0, 1), bm)
    knot = M(lambda d, s: ellipse(d, s, kx, ky, 10, 9, fill=255))
    img = comp(img, np.clip(C('#D2353F') * (0.8 + 0.35 * np.clip((ky - Y) / 9 + 0.5, 0, 1))[..., None], 0, 1), knot)
    return finish(img, 0.14, 0.008, 9690)


# ------------------------------------------------------------------ Kuwaiti: fireworks over the dhow harbour at blue hour, booms strung with lights
def splat(acc, xs, ys, ws):
    """Add point lights into acc with bilinear weights."""
    m = (xs >= 0) & (xs < W - 1) & (ys >= 0) & (ys < H - 1)
    xs, ys, ws = xs[m], ys[m], ws[m]
    xi, yi = np.floor(xs).astype(int), np.floor(ys).astype(int)
    fx, fy = (xs - xi).astype(F), (ys - yi).astype(F)
    np.add.at(acc, (yi, xi), ws * (1 - fx) * (1 - fy))
    np.add.at(acc, (yi, xi + 1), ws * fx * (1 - fy))
    np.add.at(acc, (yi + 1, xi), ws * (1 - fx) * fy)
    np.add.at(acc, (yi + 1, xi + 1), ws * fx * fy)


def shell(cx, cy, R, n, seed, kind='peony', droop=0.18, tilt=0.55, step=0.9):
    """One firework shell at its peak: n stars flung out on a sphere (or a ring), drooping under gravity.
    Returns the sampled trail points (xs, ys, weights) and the star heads."""
    r = rng(seed)
    xs, ys, ws, hx, hy = [], [], [], [], []
    for i in range(n):
        if kind == 'ring':
            a = 2 * np.pi * i / n + r.normal(0, 0.02)
            dx, dy = np.cos(a), np.sin(a) * tilt
        else:
            v = r.normal(0, 1, 3)
            v /= np.linalg.norm(v)
            dx, dy = v[0], v[1]
        sp = R * (0.9 + 0.1 * r.random())
        L = sp * np.hypot(dx, dy) + R * droop + 4
        k = max(10, int(L / step))
        t = np.linspace(0, 1, k)
        f = 1 - (1 - t) ** 2
        g = droop * R * t ** 2 * (1.6 if kind == 'willow' else 1.0)
        px = cx + dx * sp * f
        py = cy + dy * sp * f + g
        if kind == 'willow':
            I = sstep(0.02, 0.35, t) * (0.55 + 0.45 * t) * (1 - 0.65 * sstep(0.75, 1.0, t))
        elif kind == 'crackle':
            I = sstep(0.4, 1.0, t) ** 2
        else:
            I = sstep(0.05, 0.9, t) ** 2.2
        flick = 0.55 + 0.45 * (r.random(k) > 0.25)
        xs.append(px)
        ys.append(py)
        ws.append((I * flick * step).astype(F))
        hx.append(px[-1])
        hy.append(py[-1])
    return np.concatenate(xs), np.concatenate(ys), np.concatenate(ws), np.array(hx), np.array(hy)


def boom_dhow(d, s, x0, wl, L, mast=0.52, yard=True):
    """Silhouette of a Kuwaiti boom facing right: double-ended hull, the long straight stem, a raked mast and the lowered yard."""
    def T(u, v):
        return (x0 + u * L, wl + v * L)
    hull = [T(0.0, -0.15), T(0.03, -0.11)] + [T(u, 0.012 * np.sin(np.pi * (u - 0.07) / 0.8)) for u in np.linspace(0.07, 0.86, 20)] + [T(0.93, -0.06), T(1.07, -0.25), T(1.085, -0.24), T(0.99, -0.14)]
    sheer = [T(u, -0.155 + 0.05 * np.sin(np.pi * u) ** 1.4) for u in np.linspace(0.99, 0.0, 24)]
    d.polygon(P(hull + sheer, s), fill=255)
    d.polygon(P([T(0.02, -0.15), T(0.02, -0.2), T(0.24, -0.19), T(0.24, -0.135)], s), fill=255)
    for u in np.linspace(0.04, 0.22, 7):
        d.line(P([T(u, -0.2), T(u, -0.225)], s), fill=255, width=max(1, int(0.004 * L * s)))
    d.line(P([T(0.02, -0.225), T(0.24, -0.225)], s), fill=255, width=max(1, int(0.004 * L * s)))
    mx = 0.55
    top = T(mx + 0.05, -0.1 - mast)
    d.line(P([T(mx, -0.11), top], s), fill=255, width=max(1, int(0.013 * L * s)))
    if yard:
        d.line(P([T(0.14, -0.2), T(1.0, -0.1 - mast * 0.78)], s), fill=255, width=max(1, int(0.016 * L * s)))
        d.polygon(P([T(0.3, -0.21), T(0.97, -0.1 - mast * 0.76), T(0.95, -0.1 - mast * 0.74), T(0.32, -0.19)], s), fill=255)
    for (a, b) in ((top, T(0.02, -0.2)), (top, T(1.07, -0.25))):
        d.line(P([a, b], s), fill=255, width=max(1, int(0.0035 * L * s)))
    fl = T(mx + 0.05, -0.1 - mast)
    d.polygon(P([fl, (fl[0] + 0.07 * L, fl[1] + 0.01 * L), (fl[0] + 0.065 * L, fl[1] + 0.045 * L), (fl[0], fl[1] + 0.04 * L)], s), fill=255)
    return top, T(1.07, -0.25), T(0.02, -0.2), T(0.14, -0.2), T(1.0, -0.1 - mast * 0.78)


def bulbs_on(p0, p1, sag, step):
    """Light bulbs every `step` px along a sagging string between p0 and p1."""
    n = max(2, int(np.hypot(p1[0] - p0[0], p1[1] - p0[1]) / step))
    t = np.linspace(0, 1, n)
    x = p0[0] + (p1[0] - p0[0]) * t
    y = p0[1] + (p1[1] - p0[1]) * t + sag * 4 * t * (1 - t)
    return x, y


def d_farda():
    X, Y = grid(H, W)
    r = rng(9701)
    hz = 1240
    # ---- blue-hour sky: deep navy above, violet, the last rose glow along the horizon
    sky = vgrad([(0, '0A1131'), (0.3, '131D52'), (0.55, '1E2663'), (0.7, '33296E'), (0.76, '5A3673'), (0.785, 'A35577'), (0.8, 'E2907A')], 0, 1550)
    img = sky.copy()
    img = img + stars_field(260, 9702, 0, 760, 0.9)[..., None] * np.array([0.8, 0.85, 1.0], F) * 0.5 * (1 - Y / 900).clip(0, 1)[..., None]
    # ---- the shells
    light = np.zeros((H, W, 3), F)
    shells = [(530, 236, 236, 120, 'willow', 0.42, '#FFC765', 9710), (212, 204, 150, 96, 'peony', 0.16, '#FF5FA8', 9711),
              (748, 150, 118, 84, 'peony', 0.14, '#6FE6FF', 9712), (356, 500, 64, 48, 'crackle', 0.1, '#FFF4E0', 9713),
              (706, 468, 90, 70, 'ring', 0.08, '#C79BFF', 9714), (112, 520, 56, 40, 'peony', 0.12, '#FFD27A', 9715),
              (166, 1146, 40, 44, 'peony', 0.1, '#FF8FB8', 9716), (792, 1118, 46, 50, 'peony', 0.12, '#FFD27A', 9717)]
    heads_all = []
    for (cx, cy, R, n, kind, droop, col, sd) in shells:
        acc = np.zeros((H, W), F)
        xs, ys, ws, hx, hy = shell(cx, cy, R, n, sd, kind, droop)
        splat(acc, xs, ys, ws)
        if kind in ('peony', 'ring', 'crackle'):
            splat(acc, hx, hy, np.full(hx.shape, 2.4 if kind != 'crackle' else 1.6, F))
        core = blur(acc, 0.7)
        halo = blur(acc, 3.5)
        wide = blur(acc, 18)
        c = C(col)
        light = light + c * (core * 0.9 + halo * 1.2 + wide * 1.6)[..., None] + (np.clip(core - 0.55, 0, None) * 0.9)[..., None]
        heads_all.append((hx, hy, col))
        # a puff of smoke lit by the shell
        sm = fbm(H, W, 9, 3, sd + 50) * np.exp(-((X - cx) ** 2 + (Y - cy - R * 0.2) ** 2) / (1.2 * R) ** 2)
        light = light + c * (sm * 0.06)[..., None]
    # crackling glitter around the big willow and the white shell
    for (cx, cy, R, k, sd) in ((530, 300, 250, 260, 9720), (356, 500, 90, 90, 9721), (212, 240, 170, 80, 9722)):
        rr = rng(sd)
        a = rr.random(k) * 2 * np.pi
        d_ = np.sqrt(rr.random(k)) * R
        gx, gy = cx + d_ * np.cos(a), cy + d_ * np.sin(a) * 0.9 + 0.2 * d_
        acc = np.zeros((H, W), F)
        splat(acc, gx, gy, (rr.random(k) ** 3 * 2.2).astype(F))
        light = light + (blur(acc, 0.6) * 1.3 + blur(acc, 2.2) * 0.8)[..., None] * C('#FFF0C8')
    # two rockets still climbing at the edges
    for (x0, y0, x1, y1, sd) in ((842, hz - 10, 818, 860, 9730), (66, hz - 8, 86, 930, 9731)):
        t = np.linspace(0, 1, 500)
        rx = x0 + (x1 - x0) * t + 3 * np.sin(t * 19 + sd)
        ry = y0 + (y1 - y0) * t
        acc = np.zeros((H, W), F)
        splat(acc, rx, ry, (sstep(0, 1, t) ** 1.5 * 0.9).astype(F))
        rr = rng(sd)
        k = 60
        tt = rr.random(k) ** 0.5
        splat(acc, x0 + (x1 - x0) * tt + rr.normal(0, 4, k), y0 + (y1 - y0) * tt + rr.random(k) * 14, (rr.random(k) * 0.9).astype(F))
        light = light + (blur(acc, 0.8) * 1.2 + blur(acc, 4) * 1.0)[..., None] * C('#FFD08A')
    light = light * sstep(hz + 4, hz - 30, Y)[..., None]
    img = img + light

    # ---- the old town along the shore: flat roofs, a dome and a minaret, palms, warm windows
    def town(d, s):
        x = 0.0
        rr = rng(9740)
        while x < W:
            w_ = 22 + rr.random() * 60
            h_ = 10 + rr.random() ** 1.6 * 34
            d.rectangle([x * s, (hz - h_) * s, (x + w_) * s, hz * s], fill=255)
            kind = rr.random()
            if kind < 0.45:
                for k in range(int(w_ // 7)):
                    d.polygon(P([(x + k * 7, hz - h_), (x + k * 7 + 3.5, hz - h_ - 4), (x + k * 7 + 7, hz - h_)], s), fill=255)
            elif kind < 0.7:
                d.rectangle([(x + 2) * s, (hz - h_ - 3) * s, (x + w_ - 2) * s, (hz - h_) * s], fill=255)
            elif kind < 0.82 and w_ > 30:
                d.rectangle([(x + w_ * 0.3) * s, (hz - h_ - 22) * s, (x + w_ * 0.3 + 12) * s, (hz - h_) * s], fill=255)
            x += w_ + rr.random() * 10
        ellipse(d, s, 566, hz - 40, 26, 24, fill=255)
        d.rectangle([540 * s, (hz - 40) * s, 592 * s, hz * s], fill=255)
        d.polygon(P([(566, hz - 70), (563, hz - 62), (569, hz - 62)], s), fill=255)
        d.rectangle([606 * s, (hz - 118) * s, 616 * s, hz * s], fill=255)
        d.rectangle([602 * s, (hz - 96) * s, 620 * s, (hz - 91) * s], fill=255)
        d.polygon(P([(604, hz - 118), (611, hz - 142), (618, hz - 118)], s), fill=255)
        for (px, ph, lean) in ((238, 74, -6), (268, 60, 5), (704, 66, -4)):
            tx, ty = px + lean, hz - ph
            line(d, s, bez((px, hz), (px + lean * 0.3, hz - ph * 0.5), (tx, ty), 16), 3.4)
            for a in np.linspace(-3.0, -0.15, 8):
                line(d, s, bez((tx, ty), (tx + 14 * np.cos(a), ty + 14 * np.sin(a) - 2), (tx + 26 * np.cos(a), ty + 26 * np.sin(a) + 9), 12), 2.6)
    tm = M(town)
    img = comp(img, np.zeros_like(img) + C('#141434'), tm)
    rr = rng(9741)
    k = 70
    wx, wy = rr.random(k) * W, hz - 4 - rr.random(k) * 26
    ok = tm[wy.astype(int), wx.astype(int)] > 0.9
    acc = np.zeros((H, W), F)
    splat(acc, wx[ok], wy[ok], (0.6 + 0.6 * rr.random(ok.sum())).astype(F))
    img = img + (blur(acc, 0.6) * 1.4 + blur(acc, 3) * 0.8)[..., None] * C('#FFC56E')

    # ---- the harbour water: the sky and the fireworks mirrored, broken by ripples
    dw = Y - hz
    water = sstep(-0.5, 0.5, dw)
    yy = np.clip(2 * hz - Y - dw * 0.15, 0, H - 1)
    rip = (fbm(H, W, 40, 3, 9750) - 0.5) * (6 + dw * 0.05) + 3 * np.sin(Y * 0.55 + 4 * fbm(H, W, 8, 2, 9751))
    xx = np.clip(X + rip * 1.6, 0, W - 1)
    src = np.clip(img, 0, 3)
    mir = cv2.remap(src.astype(F), xx.astype(F), yy.astype(F), cv2.INTER_LINEAR)
    mir = np.dstack([blur_xy(mir[..., i], 1.2, 3.5) for i in range(3)])
    band = norm01(blur_xy(fbm(H, W, 120, 2, 9752), 14, 0.7))
    deep = vgrad([(0, '2A2463'), (0.5, '151A44'), (1, '0B0F2C')], hz, H)
    wat = deep * 0.8 + mir * (0.38 + 0.36 * band ** 1.5)[..., None] * np.exp(-np.clip(dw, 0, None) / 420)[..., None]
    img = comp(img, np.clip(wat, 0, 3), water)
    img = img + (np.exp(-(dw / 2.5) ** 2) * 0.25)[..., None] * C('#E79A86')

    # ---- the boats: a far one at the horizon, a mid one, and a big boom in front, all strung with bulbs
    glows = np.zeros((H, W), F)
    bulbs = []
    for (x0, wl, L, mast) in ((372, hz + 22, 96, 0.5), (560, 1356, 252, 0.5), (66, 1482, 418, 0.5)):
        bm = M(lambda d, s, x0=x0, wl=wl, L=L, mast=mast: boom_dhow(d, s, x0, wl, L, mast))
        tmp_top = {}

        def geo(d, s, x0=x0, wl=wl, L=L, mast=mast):
            tmp_top['p'] = boom_dhow(d, s, x0, wl, L, mast)
        lmask(4, 4, geo, 1)
        top, stem, stern, y0p, y1p = tmp_top['p']
        # its reflection, stretched and broken
        refl = np.zeros((H, W), F)
        Hb = int(L * 0.32)
        ys0 = int(wl)
        for dy in range(0, Hb):
            yd = ys0 + dy
            ysrc = int(wl - dy * 0.85)
            if 0 <= yd < H and 0 <= ysrc < H:
                refl[yd] = np.roll(bm[ysrc], int(2.5 * np.sin(dy * 0.5)))
        img = img * (1 - blur_xy(refl, 1.5, 2) * 0.55 * (dw > 0))[..., None]
        img = comp(img, np.zeros_like(img) + C('#0A0A1C'), bm)
        rim = np.clip(bm - shift(bm, 0, 2) - 0.0, 0, 1) * (Y < wl - 2)
        img = img + (blur(rim, 0.6) * 0.22)[..., None] * C('#B9A6FF')
        sc = L / 418
        for (p0, p1, sag) in ((top, stem, 22 * sc), (top, stern, 26 * sc), (y0p, y1p, 6 * sc)):
            bx, by = bulbs_on(p0, p1, sag, max(7.0, 12 * sc))
            bulbs.append((bx, by, sc, wl))
    pal = [C('#FFD98C'), C('#FFB0C8'), C('#A8EEFF'), C('#FFF4DA')]
    acc_rgb = np.zeros((H, W, 3), F)
    acc_ref = np.zeros((H, W, 3), F)
    i = 0
    for (bx, by, sc, wl) in bulbs:
        for (x, y) in zip(bx, by):
            c = pal[i % 4]
            i += 1
            for ch in range(3):
                splat(acc_rgb[..., ch], np.array([x]), np.array([y]), np.array([c[ch] * (2.6 + 1.4 * sc)], F))
                ry = wl + (wl - y) * 0.85
                splat(acc_ref[..., ch], np.array([x, x, x]), np.array([ry - 3, ry, ry + 3]), np.array([c[ch] * 0.35] * 3, F))
    for ch in range(3):
        img[..., ch] += blur(acc_rgb[..., ch], 1.0) * 1.7 + blur(acc_rgb[..., ch], 6) * 2.2 + blur(acc_ref[..., ch], 1.2) * 0.9 + blur_xy(acc_ref[..., ch], 1.5, 6) * 1.6
    # highlights roll off softly instead of clipping hard
    img = np.where(img < 0.82, img, 0.82 + 0.18 * (1 - np.exp(-(img - 0.82) / 0.18)))
    return finish(img, 0.22, 0.01, 9790)


# ------------------------------------------------------------------ Egyptian: floating candles among lotus flowers and lily pads on a pond at dusk, seen from above
LTP = unit3((-0.45, -0.55, 0.7))


def wrap_pi(a):
    return (a + np.pi) % (2 * np.pi) - np.pi


def lily_pad(img, X, Y, cx, cy, R, notch, seed, tint=0.0):
    """A floating lily pad: notched disc, radial veins, waxy sheen, an upturned lit rim and a soft shadow on the water."""
    x0, x1 = int(max(0, cx - R - 4)), int(min(W, cx + R + 5))
    y0, y1 = int(max(0, cy - R - 4)), int(min(H, cy + R + 5))
    if x1 <= x0 or y1 <= y0:
        return img
    dx, dy = X[y0:y1, x0:x1] - cx, Y[y0:y1, x0:x1] - cy
    rr = np.hypot(dx, dy)
    th = np.arctan2(dy, dx)
    rs = rng(seed)
    wob = 1 + 0.022 * np.sin(th * 3 + rs.random() * 6) + 0.012 * np.sin(th * 7 + rs.random() * 6)
    edge = R * wob
    m = np.clip(edge - rr + 0.5, 0, 1)
    dth = np.abs(wrap_pi(th - notch))
    cut = sstep(0.0, 1.2, dth * rr - 0.07 * rr - 1.0) + (rr < 0.06 * R)
    m = m * np.clip(cut, 0, 1)
    full = np.zeros((H, W), F)
    full[y0:y1, x0:x1] = m
    img = shadow(img, full, 9, 12, 9, 0.22, (0.3, 0.22, 0.36))
    q = np.clip(rr / R, 0, 1)
    lift = sstep(0.82, 1.0, q) * 0.9
    nx, ny = np.cos(th) * lift, np.sin(th) * lift
    N = np.dstack([-nx, -ny, np.ones_like(nx)])
    N /= np.linalg.norm(N, axis=2, keepdims=True)
    lit = np.clip((N * LTP).sum(2), 0, 1)
    base = ramp(q, [(0, hexc('A9BE78')), (0.45, hexc('8CA866')), (1, hexc('6F8E52'))])
    if tint:
        base = base * (1 - tint * q[..., None]) + C('#A3675C') * (tint * q)[..., None]
    mott = fbm(y1 - y0, x1 - x0, 14, 3, seed + 1)
    nv = 22
    ph = ((th - notch) * nv / (2 * np.pi)) % 1.0
    vein = np.exp(-((np.minimum(ph, 1 - ph) * 2 * np.pi / nv * rr) / 1.1) ** 2) * sstep(0.08, 0.2, q) * (1 - 0.6 * q)
    col = base * (0.86 + 0.2 * mott)[..., None] * (1 - 0.16 * vein)[..., None]
    col = col * (0.72 + 0.4 * lit)[..., None]
    sheen = np.exp(-(((dx + 0.35 * R) ** 2 + (dy + 0.4 * R) ** 2) / (0.9 * R) ** 2)) * 0.16
    col = col + (sheen * (0.7 + 0.3 * mott))[..., None] * C('#FBE9F0')
    col = col + (np.exp(-((rr - edge + 2.0) / 1.6) ** 2) * np.clip(-(np.cos(th) + np.sin(th)) * 0.7, 0, 1) * 0.22)[..., None]
    img[y0:y1, x0:x1] = comp(img[y0:y1, x0:x1], np.clip(col, 0, 1), m)
    return img


def lotus_layer(R, rot, seed, tip='#F2B3C4', body='#FFF9F2', heart='#F1C84B', rings=((11, 1.0, 0.34), (9, 0.76, 0.33), (7, 0.52, 0.32))):
    """A water lily seen from above, as a local layer (rgb, alpha) of size 2.3R: rings of cupped petals,
    each ring shading the one below, around a golden crown of stamens."""
    S = int(R * 2.3) | 1
    c = S / 2
    yy, xx = np.mgrid[0:S, 0:S].astype(F)
    rgb = np.zeros((S, S, 3), F)
    A = np.zeros((S, S), F)
    rs = rng(seed)
    for li, (n, Lk, wk) in enumerate(rings):
        ring_m = np.zeros((S, S), F)
        ring_rgb = np.zeros((S, S, 3), F)
        wk = wk * 1.32
        off = rot + li * np.pi / n * 1.1
        for i in range(n):
            a = off + 2 * np.pi * i / n + rs.normal(0, 0.05)
            L = R * Lk * (0.94 + 0.08 * rs.random())
            wd = L * wk * 0.5 * (1.4 if li == 2 else 1.0)
            tx, ty = c + L * np.cos(a), c + L * np.sin(a)
            pm = lmask(S, S, lambda d, s, tx=tx, ty=ty, wd=wd: d.polygon(P(leaf_pts(c, c, tx, ty, wd, 18), s), fill=255), 2)
            u = ((xx - c) * np.cos(a) + (yy - c) * np.sin(a)) / L
            v = (-(xx - c) * np.sin(a) + (yy - c) * np.cos(a)) / max(wd, 1)
            t = np.clip(u, 0, 1)
            col = C(body)[None, None, :] * (1 - sstep(0.55, 1.0, t))[..., None] + C(tip)[None, None, :] * sstep(0.55, 1.0, t)[..., None]
            cup = 1 - 0.16 * np.clip(np.abs(v), 0, 1) ** 2 - 0.12 * sstep(0.35, 0.0, t)
            side = 1 + 0.07 * np.clip(v * np.sign(np.sin(a - 2.4)), -1, 1)
            rib = 1 + 0.05 * np.exp(-(v / 0.12) ** 2) * sstep(0.1, 0.5, t)
            col = col * (cup * side * rib)[..., None]
            edge = 1 - 0.1 * sstep(0.6, 1.0, np.abs(v)) * (pm < 0.999)
            ring_rgb = ring_rgb * (1 - pm[..., None]) + col * (edge * pm)[..., None]
            ring_m = ring_m * (1 - pm) + pm
        # this ring shades what lies under it, then lies on top (premultiplied, so edges stay clean)
        sh_ = blur(np.roll(np.roll(ring_m, 3, 0), 2, 1), 3) * 0.3
        rgb = rgb * (1 - sh_[..., None])
        rgb = rgb * (1 - ring_m[..., None]) + ring_rgb
        A = A * (1 - ring_m) + ring_m
    rr = np.hypot(xx - c, yy - c)
    th = np.arctan2(yy - c, xx - c)
    crown = sstep(0.27 * R, 0.25 * R, rr)
    fil = 0.5 + 0.5 * np.sin(th * 34 + rs.random() * 3)
    hcol = C(heart)[None, None, :] * (0.78 + 0.3 * fil * sstep(0.1 * R, 0.24 * R, rr))[..., None]
    rgb = rgb / np.maximum(A[..., None], 1e-4)
    rgb = rgb * (1 - blur(crown, 2)[..., None] * 0.25)
    rgb = rgb * (1 - crown[..., None]) + hcol * crown[..., None]
    pod = sstep(0.13 * R, 0.11 * R, rr)
    dots = (np.sin(xx * 1.3) * np.sin(yy * 1.3) > 0.6) * 0.15
    rgb = rgb * (1 - pod[..., None]) + (C('#C9C25A') * (0.92 - dots + 0.12 * np.clip(-(xx - c + yy - c) / R, -1, 1))[..., None]) * pod[..., None]
    A = np.maximum(A, crown)
    return np.clip(rgb, 0, 1), np.clip(A, 0, 1)


def put_layer(img, rgb, a, cx, cy, sh=(6, 9, 7, 0.24), shcol=(0.3, 0.22, 0.36)):
    S = a.shape[0]
    x0, y0 = int(round(cx - S / 2)), int(round(cy - S / 2))
    if sh:
        full = np.zeros((H, W), F)
        xs, ys, xe, ye = max(0, x0), max(0, y0), min(W, x0 + S), min(H, y0 + S)
        if xs < xe and ys < ye:
            full[ys:ye, xs:xe] = a[ys - y0:ye - y0, xs - x0:xe - x0]
        img = shadow(img, full, *sh, color=shcol)
    xs, ys, xe, ye = max(0, x0), max(0, y0), min(W, x0 + S), min(H, y0 + S)
    if xs < xe and ys < ye:
        aa = a[ys - y0:ye - y0, xs - x0:xe - x0][..., None]
        img[ys:ye, xs:xe] = img[ys:ye, xs:xe] * (1 - aa) + rgb[ys - y0:ye - y0, xs - x0:xe - x0] * aa
    return img


def candle(img, X, Y, cx, cy, Rc, wax='#FFF6EA', cup=None):
    """A floating candle seen from above: wax disc (in a metal cup for tealights), glossy melt pool, wick and flame."""
    rr = np.hypot(X - cx, Y - cy)
    m = np.clip(Rc - rr + 0.5, 0, 1)
    img = shadow(img, m, 6, 8, 6, 0.28, (0.3, 0.22, 0.36))
    q = np.clip(rr / Rc, 0, 1)
    if cup:
        metal = ramp(np.clip(0.5 + 0.5 * ((X - cx) * -0.6 + (Y - cy) * -0.8) / Rc, 0, 1), [(0, hexc('8C8C96')), (0.6, hexc('D8D8DE')), (1, hexc('FFFFFF'))])
        img = comp(img, metal, m)
        inner = np.clip(Rc * 0.8 - rr + 0.5, 0, 1)
    else:
        inner = m
        side = np.clip((Rc - rr) / 5.0, 0, 1)
        img = comp(img, np.clip(C(wax) * (0.8 + 0.2 * side)[..., None], 0, 1), m)
        inner = np.clip(Rc - 4 - rr + 0.5, 0, 1)
    top = C(wax)[None, None, :] * (0.96 + 0.06 * np.clip(-((X - cx) + (Y - cy)) / (Rc * 1.4), -1, 1))[..., None]
    img = comp(img, np.clip(top, 0, 1), inner)
    pool = np.clip(Rc * 0.42 - rr + 0.5, 0, 1)
    img = comp(img, np.clip(C(wax) * 0.9 + 0.06, 0, 1) + np.zeros_like(img), pool * 0.6)
    img = comp(img, np.zeros_like(img) + C('#3A2A22'), np.clip(1.8 - rr + 0.5, 0, 1))
    fx, fy = cx + 0.5, cy - Rc * 0.12
    fl = np.exp(-(((X - fx) / (Rc * 0.11)) ** 2 + ((Y - fy) / (Rc * 0.2)) ** 2))
    img = img + fl[..., None] * np.array([1.0, 0.85, 0.55], F) * 1.2 + (np.exp(-(((X - fx) / (Rc * 0.05)) ** 2 + ((Y - fy) / (Rc * 0.1)) ** 2)) * 0.8)[..., None]
    return img


def d_bashnin():
    X, Y = grid(H, W)
    r = rng(9801)
    # ---- the pond at dusk: still water holding a rose and lilac sky
    img = vgrad([(0, 'E9CED3'), (0.4, 'DCC5D3'), (0.75, 'CBB8CF'), (1, 'B9A8C8')], 0, H)
    img = img + (np.exp(-((X * 0.55 + Y * 0.45 - 760) / 300) ** 2) * 0.06)[..., None] * C('#FFF3EC')
    wv = np.sin((X * 0.3 + Y * 0.95) / 16.0 + 14 * fbm(H, W, 5, 3, 9802))
    img = img * (1 + 0.0045 * wv * (0.3 + fbm(H, W, 4, 2, 9803)))[..., None]
    img = img * (1 + 0.012 * (norm01(blur_xy(fbm(H, W, 30, 2, 9805), 6, 2)) - 0.5))[..., None]
    img = img * (1 + 0.02 * (fbm(H, W, 3, 3, 9804) - 0.5))[..., None]
    # rings spreading on the water from what floats on it
    for (cx, cy, r0, n) in ((430, 300, 52, 3), (472, 1462, 58, 3), (150, 1530, 50, 2), (612, 214, 112, 2), (300, 1384, 118, 2), (850, 640, 30, 3)):
        rr = np.hypot(X - cx, Y - cy)
        for k in range(n):
            R_ = r0 + 26 + k * 24
            img = img * (1 + (0.05 * np.exp(-((rr - R_) / 2.2) ** 2) - 0.035 * np.exp(-((rr - R_ - 4) / 2.6) ** 2)) * (1 - k / (n + 0.5)))[..., None]
    # ---- lily pads, back to front
    pads = [(330, 4, 116, 2.1, 0.0), (120, 66, 134, 0.6, 0.15), (760, 34, 142, 2.6, 0.0), (888, 232, 98, 3.6, 0.25), (556, 116, 92, 1.2, 0.0),
            (40, 300, 82, 5.6, 0.0), (250, 262, 64, 4.4, 0.3), (14, 770, 70, 0.2, 0.2), (906, 990, 92, 3.0, 0.0),
            (200, 1612, 96, 1.4, 0.0), (700, 1640, 124, 4.8, 0.1), (90, 1346, 122, 5.2, 0.0), (858, 1300, 84, 2.2, 0.3), (618, 1420, 110, 0.9, 0.0),
            (336, 1534, 150, 3.9, 0.0), (840, 1560, 136, 1.7, 0.2), (484, 1304, 66, 2.9, 0.0)]
    for i, (cx, cy, R_, nt, tint) in enumerate(pads):
        img = lily_pad(img, X, Y, cx, cy, R_, nt, 9810 + i, tint)
    # ---- floating petals
    pile = Pile()
    for (px, py, ang) in ((380, 360, 0.4), (520, 330, 1.9), (700, 300, 2.6), (150, 420, 1.1), (802, 470, 0.3), (110, 1180, 2.2), (240, 1250, 0.9),
                          (560, 1240, 1.4), (760, 1222, 2.9), (420, 1590, 0.5), (880, 1440, 1.2), (40, 1460, 2.0)):
        pile.add(px, py, 13 + r.random() * 4, 8.5 + r.random() * 2, ang, C('#FAD6DE') * (1.22 + 0.08 * r.random()), 0.08, 0.06, crease=0.05)
    img = shadow(img, pile.a, 4, 6, 4, 0.2, (0.3, 0.22, 0.36))
    img = comp(img, pile.rgb, pile.a)
    # ---- the lotus flowers and a closed bud
    for (cx, cy, R_, rot, sd, tip, body) in ((612, 214, 96, 0.2, 9830, '#F2AFC2', '#FFF9F3'), (232, 150, 72, 0.9, 9831, '#F4BFCD', '#FFFBF6'),
                                             (300, 1384, 104, 0.5, 9832, '#EFA6BB', '#FFF8F2'), (646, 1530, 92, 1.3, 9833, '#F2B3C4', '#FFFAF4'),
                                             (826, 1318, 68, 0.7, 9834, '#9AA6E2', '#EEF0FF')):
        rgb, a = lotus_layer(R_, rot, sd, tip=tip, body=body)
        img = put_layer(img, rgb, a, cx, cy)
    # ---- floating candles: big wax discs and tealights in silver cups
    cands = [(430, 300, 42, '#FFF5E8', None), (790, 306, 24, '#FFF8EE', 1), (62, 170, 22, '#FFF8EE', 1), (472, 1462, 46, '#F9DCE2', None),
             (150, 1530, 40, '#FFF5E8', None), (760, 1236, 24, '#FFF8EE', 1), (566, 1296, 22, '#FFF8EE', 1), (850, 640, 20, '#FFF8EE', 1)]
    warm = np.zeros((H, W), F)
    for (cx, cy, Rc, wx, cup) in cands:
        img = candle(img, X, Y, cx, cy, Rc, wx, cup)
        d2 = (X - cx) ** 2 + (Y - cy) ** 2
        warm = warm + np.exp(-d2 / (Rc * 3.2) ** 2) * 0.5 + np.exp(-d2 / (Rc * 1.4) ** 2) * 0.35
    img = img + warm[..., None] * np.array([0.32, 0.16, 0.02], F)
    img = np.where(img < 0.86, img, 0.86 + 0.14 * (1 - np.exp(-(img - 0.86) / 0.14)))
    return finish(img, 0.12, 0.008, 9890)
