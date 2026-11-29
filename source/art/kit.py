"""Shared helpers for invitation designs, parts C-E (regional and occasion designs)."""
import numpy as np
import cv2
from PIL import Image, ImageDraw
from lib import *  # noqa: F401,F403
from lib import F, GOLD, hexc, fbm, blur, grain, vignette, comp, shadow, gold_render, draw_mask, grid, ramp, rng, normals, lambert, spec, warp, norm01
from designs_a import H, W, smooth, satin, pearls_on, catenary_pts, velvet, marble, arch_mask, skyline_mask  # noqa: F401
from designs_b import C, paper, paste, leather, deckle_mask  # noqa: F401

def shift(a, dx, dy):
    """Shift an array without wrapping around the edges."""
    out = np.zeros_like(a)
    h, w = a.shape[:2]
    ys, yd = (slice(0, h - dy), slice(dy, h)) if dy >= 0 else (slice(-dy, h), slice(0, h + dy))
    xs, xd = (slice(0, w - dx), slice(dx, w)) if dx >= 0 else (slice(-dx, w), slice(0, w + dx))
    out[yd, xd] = a[ys, xs]
    return out


def shadow(base, alpha, dx=0, dy=6, s=8, k=0.45, color=(0, 0, 0)):
    a = blur(shift(alpha, int(dx), int(dy)), s) * k
    col = np.zeros_like(base) + np.array(color, F)
    return comp(base, col, np.clip(a, 0, 1))


SILVER = [(0.0, hexc('1E2126')), (0.25, hexc('4A4F57')), (0.5, hexc('8D939C')), (0.72, hexc('C9CED6')), (0.9, hexc('EEF1F5')), (1.0, hexc('FFFFFF'))]
ROSE = [(0.0, hexc('3A1A14')), (0.25, hexc('7A3B2E')), (0.5, hexc('B76E5A')), (0.7, hexc('E3A58E')), (0.88, hexc('F6D3C2')), (1.0, hexc('FFF1EA'))]
BRASS = [(0.0, hexc('24160A')), (0.25, hexc('5C3D17')), (0.5, hexc('9C6E2C')), (0.7, hexc('C99A4B')), (0.86, hexc('E9C982')), (1.0, hexc('FFF0C4'))]
PAL = {'gold': GOLD, 'silver': SILVER, 'rose': ROSE, 'brass': BRASS}


def M(fn, ss=3):
    """Mask from a PIL drawing function fn(draw, scale)."""
    return draw_mask(H, W, fn, ss)


def P(pts, s):
    return [(float(x) * s, float(y) * s) for x, y in pts]


def rgba(fn, ss=2):
    """Colour layer from a PIL drawing function fn(draw, scale) using RGBA fills. Returns rgb, alpha."""
    im = Image.new('RGBA', (W * ss, H * ss), (0, 0, 0, 0))
    fn(ImageDraw.Draw(im), ss)
    im = im.resize((W, H), Image.LANCZOS)
    a = np.asarray(im).astype(F) / 255
    return a[..., :3], a[..., 3]


def foil(img, mask, pal='gold', width=4, seed=5, sh=(2, 5, 5, 0.38), rough=0.35):
    rgb, a = gold_render(mask, width=width, seed=seed, palette=PAL[pal] if isinstance(pal, str) else pal, rough=rough)
    if sh:
        img = shadow(img, a, dx=sh[0], dy=sh[1], s=sh[2], k=sh[3])
    return comp(img, rgb, a)


def paint(img, mask, col, k=1.0):
    c = C(col) if isinstance(col, str) else col
    return comp(img, c, np.clip(mask * k, 0, 1))


def layer(img, rgb, a, tex=None, sh=None):
    """Composite a colour layer, optionally modulated by a texture and with a soft shadow."""
    if sh:
        img = shadow(img, a, dx=sh[0], dy=sh[1], s=sh[2], k=sh[3])
    if tex is not None:
        rgb = rgb * tex[..., None]
    return comp(img, np.clip(rgb, 0, 1), a)


def vgrad(stops, y0=0, y1=H):
    y = np.arange(H, dtype=F)[:, None].repeat(W, 1)
    t = np.clip((y - y0) / max(1, (y1 - y0)), 0, 1)
    return ramp(t, [(p, hexc(h)) for p, h in stops])


def glow(img, cx, cy, r, col, k):
    x, y = grid(H, W)
    d = np.hypot(x - cx, y - cy)
    return img + (np.exp(-(d / r) ** 2) * k)[..., None] * C(col)


def plaster(base, seed, amt=0.07):
    """Hand-trowelled plaster wall."""
    img = np.zeros((H, W, 3), F) + C(base)
    m = fbm(H, W, 4, 6, seed)
    k = 31
    kern = np.zeros((k, k), F)
    cv2.line(kern, (0, k // 2), (k - 1, k // 2 - 6), 1.0, 1)
    kern /= kern.sum()
    strokes = cv2.filter2D(fbm(H, W, 22, 3, seed + 1), -1, kern)
    lum = 1 - amt * (m - 0.5) * 1.6 - amt * 0.7 * (norm01(strokes) - 0.5)
    pits = (fbm(H, W, 140, 2, seed + 2) > 0.74).astype(F) * 0.05
    img = img * (lum - pits)[..., None]
    return np.clip(img + grain(H, W, 0.018, seed + 3)[..., None], 0, 1)


def linen(base, seed, amt=0.05):
    """Woven cotton or linen."""
    x, y = grid(H, W)
    wx = 0.5 + 0.5 * np.sin(x * np.pi / 2.2 + fbm(H, W, 30, 2, seed) * 3)
    wy = 0.5 + 0.5 * np.sin(y * np.pi / 2.2 + fbm(H, W, 30, 2, seed + 1) * 3)
    slub = fbm(H, W, 90, 2, seed + 2)
    lum = 1 - amt * (wx * wy - 0.25) - amt * 0.8 * (slub - 0.5) - 0.04 * (fbm(H, W, 3, 4, seed + 3) - 0.5)
    img = (np.zeros((H, W, 3), F) + C(base)) * lum[..., None]
    return np.clip(img + grain(H, W, 0.012, seed + 4)[..., None], 0, 1)


def star_points(cx, cy, r, n=8, inner=0.62, rot=0.0):
    pts = []
    for i in range(n * 2):
        a = rot + i * np.pi / n
        rr = r if i % 2 == 0 else r * inner
        pts.append((cx + rr * np.cos(a), cy + rr * np.sin(a)))
    return pts


def sparkle_pts(cx, cy, r, thin=0.18, rot=0.0):
    return star_points(cx, cy, r, 4, thin, rot - np.pi / 2)


def ellipse(d, s, cx, cy, rx, ry, **kw):
    d.ellipse([(cx - rx) * s, (cy - ry) * s, (cx + rx) * s, (cy + ry) * s], **kw)


def line(d, s, pts, w, fill=255):
    d.line(P(pts, s), fill=fill, width=max(1, int(round(w * s))), joint='curve')


def bez(p0, p1, p2, n=24):
    t = np.linspace(0, 1, n)[:, None]
    p0, p1, p2 = np.array(p0, F), np.array(p1, F), np.array(p2, F)
    return [tuple(v) for v in ((1 - t) ** 2 * p0 + 2 * (1 - t) * t * p1 + t * t * p2)]


def bez3(p0, p1, p2, p3, n=32):
    t = np.linspace(0, 1, n)[:, None]
    p = [np.array(v, F) for v in (p0, p1, p2, p3)]
    return [tuple(v) for v in ((1 - t) ** 3 * p[0] + 3 * (1 - t) ** 2 * t * p[1] + 3 * (1 - t) * t * t * p[2] + t ** 3 * p[3])]


def leaf_pts(x0, y0, x1, y1, width, n=14):
    """Pointed almond leaf from (x0,y0) to (x1,y1)."""
    L = np.hypot(x1 - x0, y1 - y0)
    ux, uy = (x1 - x0) / L, (y1 - y0) / L
    nx, ny = -uy, ux
    side1, side2 = [], []
    for i in range(n + 1):
        t = i / n
        w = width * np.sin(np.pi * t) ** 0.8
        px, py = x0 + ux * L * t, y0 + uy * L * t
        side1.append((px + nx * w, py + ny * w))
        side2.append((px - nx * w, py - ny * w))
    return side1 + side2[::-1]


def stars_field(n, seed, y0=0, y1=H, size=1.0):
    """Soft twinkling star mask."""
    r = rng(seed)
    st = np.zeros((H, W), F)
    sx = r.integers(0, W, n)
    sy = r.integers(y0, y1, n)
    br = r.random(n) ** 6 * 2.0 * size + 0.1
    np.add.at(st, (sy, sx), br)
    return blur(st, 0.7) * 2.0 + blur(st, 2.4) * 0.8


def pointed_arch(x0, x1, ys, yb, k=0.82, n=60):
    """Pointed (two-centred) arch outline points, springing at ys, bottom at yb."""
    w = x1 - x0
    R = w * k
    c1, c2 = x0 + R, x1 - R
    # apex where both arcs meet at x = mid
    mid = (x0 + x1) / 2
    apex_y = ys - np.sqrt(max(R * R - (mid - c1) ** 2, 0))
    pts = [(x0, yb), (x0, ys)]
    a_end = np.arccos((mid - c1) / R)
    for t in np.linspace(np.pi, a_end, n):
        pts.append((c1 + R * np.cos(t), ys - R * np.sin(t)))
    for t in np.linspace(np.pi - a_end, 0, n):
        pts.append((c2 + R * np.cos(t), ys - R * np.sin(t)))
    pts += [(x1, ys), (x1, yb)]
    return pts, apex_y


def offset_poly(pts, d):
    """Rough inward/outward offset of a closed polygon using cv2 on a mask (returns mask-ready contour)."""
    return pts


def emboss(img, mask, k=0.35, light=(-0.5, -0.6, 0.6), width=3):
    """Raised (k>0) or pressed (k<0) shape in the surface, no colour change."""
    hgt = blur(mask, width)
    n = normals(hgt, 5)
    l = lambert(n, light)
    base = lambert(np.dstack([np.zeros_like(hgt), np.zeros_like(hgt), np.ones_like(hgt)]), light)
    shade = np.clip((l - base) * (1 if k > 0 else -1) * abs(k) * 1.6, -0.3, 0.3)
    return np.clip(img * (1 + shade)[..., None], 0, 1)


def finish(img, vig=0.2, gr=0.012, seed=1):
    img = img + grain(H, W, gr, seed)[..., None]
    return np.clip(vignette(img, vig), 0, 1)


def cells_to_img(idx, pal, cw, ch, x0, y0, tex_seed=1, ridge=0.10):
    """Woven band: index grid -> rgb at pixel size with thread texture. Returns rgb, alpha (full canvas)."""
    rows, cols = idx.shape
    colors = np.array([C(c) for c in pal], F)
    small = colors[idx]
    big = cv2.resize(small, (cols * cw, rows * ch), interpolation=cv2.INTER_NEAREST)
    hh, ww = big.shape[:2]
    yy, xx = np.mgrid[0:hh, 0:ww].astype(F)
    thread = 1 - ridge * (0.5 - 0.5 * np.cos((xx % cw) / cw * 2 * np.pi)) - ridge * 0.6 * (0.5 - 0.5 * np.cos((yy % ch) / ch * 2 * np.pi))
    r = rng(tex_seed)
    jit = r.random((rows, cols)).astype(F) * 0.08 + 0.96
    jit = cv2.resize(jit, (ww, hh), interpolation=cv2.INTER_NEAREST)
    fib = 1 - 0.05 * (fbm(hh, ww, 120, 2, tex_seed + 3) - 0.5)
    big = big * (thread * jit * fib)[..., None]
    rgb = np.zeros((H, W, 3), F)
    a = np.zeros((H, W), F)
    ys, xs = max(0, y0), max(0, x0)
    ye, xe = min(H, y0 + hh), min(W, x0 + ww)
    rgb[ys:ye, xs:xe] = big[ys - y0:ye - y0, xs - x0:xe - x0]
    a[ys:ye, xs:xe] = 1
    return np.clip(rgb, 0, 1), a
