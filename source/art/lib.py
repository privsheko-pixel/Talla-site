"""Shared helpers for procedural texture rendering (noise, normals, lighting, bevels)."""
import numpy as np
import cv2
from PIL import Image

F = np.float32


def rng(seed):
    return np.random.default_rng(seed)


def vnoise(h, w, cells, seed):
    """Smooth value noise. `cells` = grid cells across the longer side."""
    r = rng(seed)
    big = max(h, w)
    gh = max(2, int(np.ceil(cells * h / big))) + 3
    gw = max(2, int(np.ceil(cells * w / big))) + 3
    g = r.random((gh, gw)).astype(F)
    sy = h / max(1, gh - 3)
    sx = w / max(1, gw - 3)
    out = cv2.resize(g, (int(gw * sx), int(gh * sy)), interpolation=cv2.INTER_CUBIC)
    oy = int(1.5 * sy)
    ox = int(1.5 * sx)
    out = out[oy:oy + h, ox:ox + w]
    if out.shape != (h, w):
        out = cv2.resize(out, (w, h), interpolation=cv2.INTER_LINEAR)
    return out


def fbm(h, w, cells, octaves, seed, gain=0.5, lac=2.0):
    total = np.zeros((h, w), F)
    amp, norm, c = 1.0, 0.0, cells
    for i in range(octaves):
        total += amp * vnoise(h, w, c, seed + 101 * i)
        norm += amp
        amp *= gain
        c *= lac
    return total / norm


def tile_fbm(n, cells, octaves, seed, gain=0.5):
    """Seamlessly tiling fbm (n x n)."""
    total = np.zeros((n, n), F)
    amp, norm, c = 1.0, 0.0, cells
    r = rng(seed)
    for i in range(octaves):
        k = int(c)
        g = r.random((k, k)).astype(F)
        g3 = np.tile(g, (3, 3))
        up = cv2.resize(g3, (n * 3, n * 3), interpolation=cv2.INTER_CUBIC)
        total += amp * up[n:2 * n, n:2 * n]
        norm += amp
        amp *= gain
        c *= 2
    return total / norm


def norm01(a):
    a = a.astype(F)
    lo, hi = np.percentile(a, 0.5), np.percentile(a, 99.5)
    return np.clip((a - lo) / max(1e-6, hi - lo), 0, 1)


def grid(h, w):
    y, x = np.mgrid[0:h, 0:w].astype(F)
    return x, y


def warp(img, dx, dy):
    h, w = img.shape[:2]
    x, y = grid(h, w)
    return cv2.remap(img.astype(F), (x + dx).astype(F), (y + dy).astype(F), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


def blur(a, s):
    if s <= 0:
        return a
    k = int(s * 3) * 2 + 1
    return cv2.GaussianBlur(a.astype(F), (k, k), s)


def normals(hgt, strength):
    dx = cv2.Sobel(hgt.astype(F), cv2.CV_32F, 1, 0, ksize=3) * strength
    dy = cv2.Sobel(hgt.astype(F), cv2.CV_32F, 0, 1, ksize=3) * strength
    n = np.dstack([-dx, -dy, np.ones_like(dx)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    return n


def unit(v):
    v = np.array(v, F)
    return v / np.linalg.norm(v)


def lambert(n, light):
    return np.clip((n * unit(light)).sum(2), 0, 1)


def spec(n, light, power, view=(0, 0, 1)):
    hv = unit(unit(light) + unit(view))
    return np.power(np.clip((n * hv).sum(2), 0, 1), power)


def ramp(t, stops):
    """t in 0..1 -> color by linear interpolation between (pos, (r,g,b)) stops (0..255)."""
    t = np.clip(t, 0, 1)
    pos = np.array([p for p, _ in stops], F)
    cols = np.array([c for _, c in stops], F) / 255.0
    out = np.zeros(t.shape + (3,), F)
    for ch in range(3):
        out[..., ch] = np.interp(t, pos, cols[:, ch])
    return out


def hexc(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


GOLD = [(0.0, hexc('2E1F08')), (0.22, hexc('6B4A12')), (0.45, hexc('A87A24')), (0.62, hexc('D4A643')),
        (0.78, hexc('F0CF77')), (0.9, hexc('FBE7A6')), (1.0, hexc('FFF8DC'))]


def bevel(mask, width, profile='round'):
    """Height field from a 0..1 mask: rises over `width` px from the edge."""
    m = (mask > 0.5).astype(np.uint8)
    d = cv2.distanceTransform(m, cv2.DIST_L2, 5).astype(F)
    t = np.clip(d / max(1e-3, width), 0, 1)
    if profile == 'round':
        hgt = np.sqrt(1 - (1 - t) ** 2)
    elif profile == 'flat':
        hgt = t * t * (3 - 2 * t)
    else:
        hgt = t
    return hgt * (mask.astype(F))


def gold_render(mask, width=6, light=(-0.45, -0.6, 0.75), seed=7, palette=GOLD, rough=0.35):
    """Shade a mask as polished/brushed gold. Returns rgb, alpha."""
    h, w = mask.shape
    hgt = bevel(mask, width)
    hgt = hgt + rough * 0.06 * fbm(h, w, 60, 3, seed) * (mask > 0.5)
    n = normals(blur(hgt, 0.6), 4.5)
    dif = lambert(n, light)
    env = 0.5 + 0.5 * np.sin(n[..., 0] * 5.0 + n[..., 1] * 2.5)
    t = 0.18 + 0.62 * dif + 0.18 * env
    col = ramp(t, palette)
    s = spec(n, light, 90)
    col = np.clip(col + s[..., None] * 0.9, 0, 1)
    alpha = np.clip(blur(mask.astype(F), 0.5), 0, 1)
    return col, alpha


def comp(base, rgb, alpha):
    a = alpha[..., None] if alpha.ndim == 2 else alpha
    return base * (1 - a) + rgb * a


def shadow(base, alpha, dx=0, dy=6, s=8, k=0.45, color=(0, 0, 0)):
    a = blur(np.roll(np.roll(alpha, dy, 0), dx, 1), s) * k
    col = np.zeros_like(base) + np.array(color, F)
    return comp(base, col, np.clip(a, 0, 1))


def grain(h, w, amt, seed):
    r = rng(seed)
    return (r.random((h, w)).astype(F) - 0.5) * amt


def vignette(img, amt=0.35, power=2.2):
    h, w = img.shape[:2]
    x, y = grid(h, w)
    dx = (x - w / 2) / (w / 2)
    dy = (y - h / 2) / (h / 2)
    r = np.sqrt(dx * dx * 0.9 + dy * dy * 0.6)
    v = 1 - amt * np.clip(r, 0, 1.6) ** power
    return img * v[..., None]


def save_jpg(img, path, q=86, size=None):
    im = Image.fromarray((np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8))
    if size:
        im = im.resize(size, Image.LANCZOS)
    im.save(path, 'JPEG', quality=q, optimize=True, progressive=True, subsampling=0 if q >= 90 else 2)


def save_webp(img, path, q=84, size=None, alpha=None):
    arr = (np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8)
    if alpha is not None:
        a = (np.clip(alpha, 0, 1) * 255 + 0.5).astype(np.uint8)
        im = Image.fromarray(np.dstack([arr, a]), 'RGBA')
    else:
        im = Image.fromarray(arr)
    if size:
        im = im.resize(size, Image.LANCZOS)
    im.save(path, 'WEBP', quality=q, method=6)


def draw_mask(h, w, fn, ss=3):
    """Draw with PIL at ss x supersampling; fn(draw, scale) draws in white. Returns float mask."""
    from PIL import ImageDraw
    im = Image.new('L', (w * ss, h * ss), 0)
    d = ImageDraw.Draw(im)
    fn(d, ss)
    im = im.resize((w, h), Image.LANCZOS)
    return np.asarray(im).astype(F) / 255.0


def rounded_rect_ring(d, s, box, radius, width):
    x0, y0, x1, y1 = [v * s for v in box]
    d.rounded_rectangle([x0, y0, x1, y1], radius=radius * s, outline=255, width=max(1, int(width * s)))


def star8(cx, cy, r, rot=0.0):
    pts = []
    for i in range(16):
        a = rot + i * np.pi / 8
        rr = r if i % 2 == 0 else r * 0.62
        pts.append((cx + rr * np.cos(a), cy + rr * np.sin(a)))
    return pts
