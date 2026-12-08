"""Invitation backgrounds, part L: a Hejazi roshan on a sunlit Jeddah house, an Egyptian classroom chalkboard, an Emirati tulle canopy with talli trim."""
import numpy as np
import cv2
from PIL import Image, ImageDraw
from kit import *  # noqa: F401,F403
from kit import shadow, shift, PAL, H, W, C, F, P, M, rgba, foil, paint, layer, vgrad, glow, star_points, ellipse, line, bez, bez3, leaf_pts, emboss, finish, fbm, blur, grain, comp, gold_render, grid, rng, warp, hexc, normals, lambert, spec, ramp, norm01
from designs_g import sstep, path_frame, resample, limewash, Pile
from designs_h import ystops
from designs_k import mix, put, local_draw


def rect(x0, y0, x1, y1):
    return M(lambda d, s: d.rectangle([x0 * s, y0 * s, x1 * s - 1, y1 * s - 1], fill=255))


def poly(pts):
    return M(lambda d, s: d.polygon(P(pts, s), fill=255))


def streaks(seed, sx, sy, cells=40, oct_=3):
    """Directional grain: noise smeared along x (sx>sy) or y."""
    n = fbm(H, W, cells, oct_, seed)
    return blur_xy(n, sx, sy)


def blur_xy(a, sx, sy):
    kx = int(sx * 3) * 2 + 1
    ky = int(sy * 3) * 2 + 1
    return cv2.GaussianBlur(a.astype(F), (kx, ky), sigmaX=max(sx, 0.1), sigmaY=max(sy, 0.1))


# ------------------------------------------------------------------ Saudi (Hejaz): a carved roshan on an old Jeddah house, late-afternoon sun and its lattice shadow
def coral_stone(seed, base='#CBBB9B'):
    """Porous coral-stone blocks laid in courses, for where the plaster has worn away."""
    r = rng(seed)
    img = np.zeros((H, W, 3), F) + C(base)
    img = img * (0.92 + 0.12 * fbm(H, W, 14, 4, seed))[..., None]
    pores = (fbm(H, W, 300, 2, seed + 1) > 0.69).astype(F)
    pores = blur(pores, 0.6)
    fossil = (fbm(H, W, 70, 3, seed + 2) > 0.74).astype(F)
    img = img * (1 - 0.2 * pores - 0.06 * blur(fossil, 1.0))[..., None]
    joints = np.zeros((H, W), F)
    y = 0
    while y < H:
        hgt = int(r.integers(54, 78))
        joints[y:y + 3, :] = 1
        x = -int(r.integers(0, 120))
        while x < W:
            w = int(r.integers(90, 170))
            joints[y:y + hgt, max(0, x):max(0, x) + 3] = 1
            x += w
        y += hgt
    joints = blur(joints, 1.2)
    img = img * (1 - 0.35 * joints)[..., None]
    return np.clip(img, 0, 1)


def wood_tex(seed, vertical):
    g = streaks(seed, 0.6, 14) if vertical else streaks(seed, 14, 0.6)
    return 0.9 + 0.2 * norm01(g)


def frond_mask(p0, p1, p2, p3, L0, seed, n=46, droop=0.18):
    """Silhouette of a date-palm frond: a curved rachis with narrow leaflets either side, shrinking to the tip."""
    r = rng(seed)
    rach = bez3(p0, p1, p2, p3, 80)
    p, t, nrm, s = path_frame(rach)
    segs = []
    for i in range(4, len(rach) - 2, max(1, len(rach) // n)):
        k = 1 - i / len(rach)
        for sg in (-1, 1):
            ang = np.arctan2(t[i, 1], t[i, 0]) + sg * (0.95 + r.normal() * 0.08)
            L = L0 * (0.35 + 0.65 * k ** 0.6) * (0.85 + 0.3 * r.random())
            ex = p[i, 0] + np.cos(ang) * L
            ey = p[i, 1] + np.sin(ang) * L + droop * L
            mx = p[i, 0] + np.cos(ang) * L * 0.5
            my = p[i, 1] + np.sin(ang) * L * 0.5 + droop * L * 0.2
            segs.append(([tuple(p[i]), (mx, my), (ex, ey)], 6.5 * (0.5 + 0.5 * k)))
    def fn(d, sc):
        d.line(P(rach, sc), fill=255, width=int(7 * sc), joint='curve')
        for pts, w in segs:
            d.line(P(bez(*pts, 10), sc), fill=255, width=max(1, int(w * sc)), joint='curve')
    return M(fn, 2)


def d_roshan():
    X, Y = grid(H, W)
    LGT = (-0.62, -0.5, 0.6)

    # ---- the wall: lime plaster over coral stone, warm sun from the upper left
    wall = limewash('#EFE4D1', 4402, 0.035)
    wall = wall * (1 + 0.02 * (fbm(H, W, 120, 2, 4403) - 0.5))[..., None]
    sun = np.exp(-(((X - 60) / 820) ** 2 + ((Y - 240) / 1300) ** 2))
    wall = wall * (0.9 + 0.13 * sun)[..., None]
    wall = wall * (1 - 0.06 * sstep(950, 1600, Y))[..., None]
    wall = wall * (1 + (sun * 0.22)[..., None] * (C('FFE6C2') - 1))

    # plaster worn through to the coral stone at the foot of the wall
    stone = coral_stone(4404)
    wear = fbm(H, W, 8, 5, 4405) + 0.62 * sstep(1440, 1600, Y) + 0.3 * sstep(1330, 1440, Y) * sstep(0.55, 1.0, np.abs(X - 450) / 450)
    worn = sstep(0.8, 0.82, wear) * sstep(1330, 1400, Y)
    lip = np.clip(blur(worn, 2.2) - worn, 0, 1)
    img = comp(wall, stone, worn)
    img = img * (1 - 0.3 * lip)[..., None]

    # ---- soft shadows of palm fronds from a tree out of frame, upper right
    fr = frond_mask((990, 60), (840, 150), (700, 300), (610, 560), 120, 4440)
    fr = np.maximum(fr, frond_mask((1010, 380), (900, 470), (830, 640), (790, 860), 96, 4441, n=40))
    fr = 0.6 * blur(fr, 5) + 0.4 * blur(fr, 12)
    img = img * (1 - (fr * 0.2)[..., None] * (1 - C('#7D84A0') * 0.7))

    # ---- tie beams (takaleel) running through the wall: one under the crown, one near the foot
    for y0, y1, seed in ((36, 58, 4410), (1438, 1462, 4411)):
        bm = rect(-10, y0, W + 10, y1)
        wt = wood_tex(seed + 1, False)
        col = np.zeros((H, W, 3), F) + C('#6A4630')
        tt = np.clip((Y - y0) / max(1, y1 - y0), 0, 1)
        col = col * wt[..., None] * (1.1 - 0.32 * tt)[..., None]
        img = shadow(img, bm, 3, 5, 3, 0.3)
        img = comp(img, col, bm)

    # ---- the roshan, left of centre so its lattice shadow falls on open wall
    x0, x1 = 112, 566
    yt, yb = 156, 616
    st = 20                      # stile width
    mul = 13
    inner = (x1 - x0 - 2 * st - 2 * mul) / 3
    bays = []
    a = x0 + st
    for i in range(3):
        bays.append((a, a + inner))
        a += inner + mul
    y_lat0, y_lat1 = yt + 20, 384
    y_lou0, y_lou1 = 398, 532
    y_pan0, y_pan1 = 546, yb - 18
    hgt = np.zeros((H, W), F)
    sil = np.zeros((H, W), F)
    holes = np.zeros((H, W), F)
    lat_holes = np.zeros((H, W), F)
    lou_holes = np.zeros((H, W), F)

    def put_h(mask, h):
        nonlocal hgt
        hgt = np.where(mask > 0.5, h, hgt)

    box = rect(x0, yt, x1, yb)
    sil = np.maximum(sil, box)
    put_h(box, 0.5)

    for (a, b) in bays:
        cx, hw = (a + b) / 2, (b - a) / 2
        spr = y_lat0 + 44
        pts = [(a, y_lat1), (a, spr)]
        for t in np.linspace(np.pi, 0, 80):
            pts.append((cx + hw * np.cos(t), spr - (spr - y_lat0 - 5) * np.sin(t) ** 0.85 - 2.2 * np.cos(9 * t) * np.sin(t)))
        pts += [(b, spr), (b, y_lat1)]
        win = poly(pts)
        spand = rect(a, y_lat0, b, y_lat1) * (1 - win)
        put_h(spand, 0.8)
        for sx in (a + 14, b - 14):
            ros = M(lambda d, s, sx=sx: d.ellipse([(sx - 7) * s, (y_lat0 + 10) * s, (sx + 7) * s, (y_lat0 + 24) * s], fill=255))
            put_h(ros * spand, 0.62)
        u = (X - cx + Y) / 12.0
        v = (X - cx - Y) / 12.0
        su = np.abs(u - np.round(u)) * 12
        sv = np.abs(v - np.round(v)) * 12
        slat = np.clip(2.4 - np.minimum(su, sv), 0, 1)
        knot = np.clip(3.3 - np.hypot(su, sv), 0, 1)
        lat = np.maximum(slat, knot) * win
        put_h(win, 0.0)
        hgt = np.where(lat > 0.5, 0.7 + 0.14 * knot, hgt)
        hole = win * (1 - np.clip(lat * 1.6, 0, 1))
        holes = np.maximum(holes, hole)
        lat_holes = np.maximum(lat_holes, hole)
        bw = blur(win, 1.8)
        ring = ((bw > 0.1) & (bw < 0.9)).astype(F)
        hgt = np.where(ring > 0.5, 0.9, hgt)

    for i, (a, b) in enumerate(bays):
        mid = (a + b) / 2
        for (la, lb) in ((a, mid - 3), (mid + 3, b)):
            put_h(rect(la, y_lou0, lb, y_lou1), 0.9)
            leaf = rect(la + 4, y_lou0 + 4, lb - 4, y_lou1 - 4)
            pitch = 10.0
            ph = ((Y - y_lou0 - 4) % pitch) / pitch
            slat = 0.86 - 0.28 * ph
            gap = (ph > 0.8).astype(F)
            hgt = np.where(leaf > 0.5, np.where(gap > 0.5, 0.06, slat), hgt)
            holes = np.maximum(holes, leaf * gap * (1.0 if i == 1 else 0.6))
            lou_holes = np.maximum(lou_holes, leaf * gap)
        put_h(rect(mid - 3, y_lou0, mid + 3, y_lou1), 0.95)

    for (a, b) in bays:
        put_h(rect(a, y_pan0, b, y_pan1), 0.52)
        fld = rect(a + 9, y_pan0 + 8, b - 9, y_pan1 - 8)
        ff = blur(fld, 2.2)
        hgt = np.where(fld > 0.5, 0.58 + 0.16 * ff, hgt)
        cx, cy = (a + b) / 2, (y_pan0 + y_pan1) / 2
        star = M(lambda d, s, cx=cx, cy=cy: d.polygon(P(star_points(cx, cy, 12, 8, 0.55, np.pi / 8), s), fill=255))
        hgt = np.where(star > 0.5, 0.6, hgt)
        for sx in (a + 26, b - 26):
            lz = poly([(sx, cy - 8), (sx + 8, cy), (sx, cy + 8), (sx - 8, cy)])
            hgt = np.where(lz > 0.5, 0.62, hgt)

    frame = [rect(x0, yt, x0 + st, yb), rect(x1 - st, yt, x1, yb), rect(x0, yt, x1, yt + 20), rect(x0, y_lat1, x1, y_lou0), rect(x0, y_lou1, x1, y_pan0), rect(x0, y_pan1, x1, yb)]
    for (a, b) in bays[:-1]:
        frame.append(rect(b, yt, b + mul, yb))
    for m in frame:
        put_h(m, 1.0)
    for k in range(11):
        cx = x0 + 24 + k * (x1 - x0 - 48) / 10
        ro = M(lambda d, s, cx=cx: d.ellipse([(cx - 4.5) * s, (yt + 6) * s, (cx + 4.5) * s, (yt + 15) * s], fill=255))
        hgt = np.where(ro > 0.5, 0.86, hgt)

    # cornice, pierced cresting and a turned finial
    corn = rect(x0 - 14, yt - 22, x1 + 14, yt)
    sil = np.maximum(sil, corn)
    hgt = np.where(corn > 0.5, 1.02 + 0.14 * np.clip((Y - yt + 22) / 22, 0, 1), hgt)
    put_h(rect(x0 - 14, yt - 4, x1 + 14, yt), 0.92)
    ct0, ct1 = yt - 50, yt - 22
    crest = rect(x0 - 4, ct0, x1 + 4, ct1)
    sil = np.maximum(sil, crest)
    put_h(crest, 0.95)
    nA = 12
    for k in range(nA):
        cx = x0 + 14 + k * (x1 - x0 - 28) / (nA - 1)
        arch = M(lambda d, s, cx=cx: (d.rectangle([(cx - 6) * s, (ct0 + 10) * s, (cx + 6) * s, (ct1 - 4) * s], fill=255), d.ellipse([(cx - 6) * s, (ct0 + 4) * s, (cx + 6) * s, (ct0 + 16) * s], fill=255)))
        sil = sil * (1 - arch)
    nM = 13
    for k in range(nM):
        cx = x0 - 4 + k * (x1 - x0 + 8) / (nM - 1)
        mer = poly([(cx - 11, ct0), (cx - 11, ct0 - 6), (cx - 5, ct0 - 6), (cx - 5, ct0 - 12), (cx, ct0 - 20), (cx + 5, ct0 - 12), (cx + 5, ct0 - 6), (cx + 11, ct0 - 6), (cx + 11, ct0)])
        sil = np.maximum(sil, mer)
        put_h(mer, 0.92)
    fx = (x0 + x1) / 2
    fin = M(lambda d, s: (d.ellipse([(fx - 13) * s, (ct0 - 44) * s, (fx + 13) * s, (ct0 - 16) * s], fill=255), d.polygon(P([(fx, ct0 - 64), (fx + 6, ct0 - 40), (fx - 6, ct0 - 40)], s), fill=255), d.rectangle([(fx - 6) * s, (ct0 - 20) * s, (fx + 6) * s, ct0 * s], fill=255)))
    sil = np.maximum(sil, fin)
    hgt = np.where(fin > 0.5, 0.9 + 0.15 * blur(fin, 4), hgt)

    # sill moulding and a carved apron with turned drops
    sill = rect(x0 - 10, yb, x1 + 10, yb + 13)
    sil = np.maximum(sil, sill)
    hgt = np.where(sill > 0.5, 1.04 - 0.2 * np.clip((Y - yb) / 13, 0, 1), hgt)
    ap0, ap1 = yb + 13, yb + 46
    apts = [(x0, ap0), (x1, ap0)]
    nS = 9
    for k in range(nS * 12, -1, -1):
        t = k / (nS * 12)
        xx = x0 + t * (x1 - x0)
        ph = (t * nS) % 1
        apts.append((xx, ap1 - 22 + 22 * np.sin(np.pi * ph) ** 0.7))
    apron = poly(apts)
    sil = np.maximum(sil, apron)
    put_h(apron, 0.78)
    for k in range(nS):
        cx = x0 + (k + 0.5) * (x1 - x0) / nS
        hole = M(lambda d, s, cx=cx: d.ellipse([(cx - 5) * s, (ap0 + 8) * s, (cx + 5) * s, (ap0 + 18) * s], fill=255))
        sil = sil * (1 - hole)
    for k in range(nS + 1):
        cx = x0 + k * (x1 - x0) / nS
        dr = M(lambda d, s, cx=cx: (d.ellipse([(cx - 7) * s, (ap1 - 26) * s, (cx + 7) * s, (ap1 - 10) * s], fill=255), d.polygon(P([(cx - 4, ap1 - 14), (cx + 4, ap1 - 14), (cx, ap1 + 10)], s), fill=255), d.ellipse([(cx - 4) * s, (ap1 - 2) * s, (cx + 4) * s, (ap1 + 6) * s], fill=255)))
        sil = np.maximum(sil, dr)
        hgt = np.where(dr > 0.5, 0.86 + 0.12 * blur(dr, 2.5), hgt)

    # ---- light the carved wood
    hs = blur(hgt, 0.9)
    n = normals(hs, 7.0)
    dif = lambert(n, LGT)
    flat = lambert(np.dstack([np.zeros_like(hs), np.zeros_like(hs), np.ones_like(hs)]), LGT)
    shade = 1 + 1.2 * (dif - flat)
    ao = np.clip(blur(hs, 6) - hs, 0, 1)
    cast = blur(np.clip(shift(hs, 5, 4) - hs - 0.04, 0, 1), 1.6)
    base = C('#2E6B66')
    teal = np.zeros((H, W, 3), F) + base
    fade = fbm(H, W, 9, 4, 4420)
    teal = teal * (0.95 + 0.1 * fade)[..., None] + (C('#86B8AC') - base) * (sstep(0.93, 1.0, hs) * 0.45 * sstep(0.5, 0.8, fade))[..., None]
    teal = teal * (1.06 - 0.12 * np.clip((X - 128) / 420 + (Y - 160) / 900, 0, 1))[..., None]
    vgrain = wood_tex(4421, True)
    hgrain = wood_tex(4422, False)
    horiz = np.zeros((H, W), F)
    for m in (rect(x0, yt, x1, yt + 20), rect(x0, y_lat1, x1, y_lou0), rect(x0, y_lou1, x1, y_pan0), rect(x0, y_pan1, x1, yb), corn, crest, sill, apron, rect(x0, y_lou0, x1, y_lou1)):
        horiz = np.maximum(horiz, m)
    gr = np.where(horiz > 0.5, hgrain, vgrain)
    teal = teal * gr[..., None]
    edge = np.clip(np.hypot(*np.gradient(hs)) * 6, 0, 1)
    solid = np.ones((H, W), F)
    for (a, b) in bays:
        solid = solid * (1 - rect(a, y_lat0, b, y_lou1))
    chip = sstep(0.5, 0.72, edge * fbm(H, W, 45, 3, 4423) * 1.6) * (holes < 0.5) * solid
    teal = comp(teal, C('#7A5537') * gr[..., None], chip * 0.75)
    wood = teal * np.clip(shade, 0.35, 1.5)[..., None]
    wood = wood * (1 - 0.55 * ao)[..., None] * (1 - 0.45 * cast)[..., None]
    wood = wood + (spec(n, LGT, 30) * 0.07)[..., None]
    room = np.zeros((H, W, 3), F) + C('#1C1814')
    room = room + (np.exp(-(((X - (x0 + x1) / 2) / 130) ** 2 + ((Y - 330) / 150) ** 2)) * 0.08)[..., None] * C('FFC68A')
    wood = comp(wood, room, np.clip(holes, 0, 1))

    # ---- its shadow on the wall: solid where the box is, dappled where the lattice and louvres let the sun through
    caster = np.clip(sil - 0.85 * lat_holes - 0.6 * lou_holes, 0, 1)
    dx_, dy_ = 92, 62
    far = shift(caster, dx_, dy_)
    sh = 0.55 * blur(far, 2.6) + 0.45 * blur(far, 8)
    sh = sh * (0.46 - 0.1 * np.clip((Y - 200) / 500, 0, 1))
    sh = np.maximum(sh, blur(shift(sil, 6, 6), 3) * 0.26) * (1 - sil)
    shc = C('#6A6F86')
    img = img * (1 - sh[..., None] * (1 - shc * 0.8))
    # contact shadow where the roshan meets the wall
    img = img * (1 - 0.22 * np.clip(blur(sil, 2.5) - sil, 0, 1))[..., None]
    img = comp(img, np.clip(wood, 0, 1), np.clip(sil, 0, 1))
    img = img * (1 + 0.04 * sun)[..., None]
    return finish(img, 0.14, 0.011, 4430)


# ------------------------------------------------------------------ Egyptian: a classroom chalkboard in a wooden frame, chalk doodles round a clean middle
CHALK = {'w': '#F3F1E8', 'y': '#F4D774', 'p': '#F3A9BC', 'b': '#A3D2F0', 'o': '#F6B46C', 'g': '#AED9A6'}


def ruqaa_font(size, bold=True):
    """Aref Ruqaa from the site's own fonts (woff -> ttf in a temp file) for hand-lettered chalk."""
    import tempfile
    from pathlib import Path
    from PIL import ImageFont
    from fontTools.ttLib import TTFont
    name = 'ArefRuqaa-Bold' if bold else 'ArefRuqaa-Regular'
    out = Path(tempfile.gettempdir()) / f'talla-{name}.ttf'
    if not out.exists():
        f = TTFont(str(Path(__file__).resolve().parents[2] / 'fonts' / f'{name}.woff'))
        f.flavor = None
        f.save(str(out))
    return ImageFont.truetype(str(out), size, layout_engine=ImageFont.Layout.RAQM)


def wobble(pts, seed, amp=1.6, step=6.0):
    """Resample a path and nudge it sideways with smooth noise, like a hand-drawn line."""
    p = resample(pts, step) if len(pts) > 1 else np.array(pts, F)
    if len(p) < 3:
        return [tuple(v) for v in p]
    r = rng(seed)
    k = max(3, len(p) // 6)
    knots = r.normal(0, amp, (k, 2))
    t = np.linspace(0, 1, len(p))
    off = np.stack([np.interp(t, np.linspace(0, 1, k), knots[:, i]) for i in range(2)], 1)
    off = cv2.GaussianBlur(off.astype(F)[:, None, :], (1, 5), 1.2)[:, 0, :]
    return [tuple(v) for v in (p + off)]


def chalk_layer(paths, width, seed, dots=(), text=()):
    """Mask of chalk strokes: each path drawn twice with a slight shift, plus dots and lettering."""
    def fn(d, s):
        for i, pth in enumerate(paths):
            pts = pth[0] if isinstance(pth, tuple) else pth
            w = (pth[1] if isinstance(pth, tuple) else width)
            for k, (dx, dy, ww) in enumerate(((0, 0, 1.0), (0.8, -0.6, 0.7))):
                q = wobble(pts, seed + i * 7 + k, amp=1.1 if k else 1.4)
                d.line([((x + dx) * s, (y + dy) * s) for x, y in q], fill=255, width=max(1, int(w * ww * s)), joint='curve')
        for (x, y, rr) in dots:
            d.ellipse([(x - rr) * s, (y - rr) * s, (x + rr) * s, (y + rr) * s], fill=255)
    m = M(fn, 2)
    for (txt, x, y, size, ang) in text:
        S = int(size * 2.4)
        im = Image.new('L', (S * 2, S), 0)
        ImageDraw.Draw(im).text((S, S // 2), txt, font=ruqaa_font(size), fill=255, anchor='mm')
        im = im.rotate(ang, resample=Image.BICUBIC, expand=False)
        a = np.asarray(im).astype(F) / 255
        h_, w_ = a.shape
        xs, ys = int(x - w_ / 2), int(y - h_ / 2)
        sub = m[max(0, ys):ys + h_, max(0, xs):xs + w_]
        sub[:] = np.maximum(sub, a[:sub.shape[0], :sub.shape[1]])
    return m


def chalk_on(img, mask, col, seed, k=0.92, rough=0.6):
    tooth = fbm(H, W, 420, 2, seed)
    t = np.clip((tooth - 0.3) * 2.6, 0, 1)
    rim = warp(mask, (fbm(H, W, 200, 2, seed + 1) - 0.5) * 1.6, (fbm(H, W, 200, 2, seed + 2) - 0.5) * 1.6)
    body = rim * (rough * t + (1 - rough))
    halo = blur(rim, 3.0) * 0.16
    a = np.clip(body * k + halo, 0, 1)
    return comp(img, C(col), a)


def star4(cx, cy, r):
    return [(cx, cy - r), (cx + r * 0.22, cy - r * 0.22), (cx + r, cy), (cx + r * 0.22, cy + r * 0.22), (cx, cy + r), (cx - r * 0.22, cy + r * 0.22), (cx - r, cy), (cx - r * 0.22, cy - r * 0.22), (cx, cy - r)]


def star5(cx, cy, r, rot=0.0):
    pts = star_points(cx, cy, r, 5, 0.45, rot - np.pi / 2)
    return pts + [pts[0]]


def circle_pts(cx, cy, rx, ry, a0=0.0, a1=2 * np.pi, n=60):
    t = np.linspace(a0, a1, n)
    return [(cx + rx * np.cos(v), cy + ry * np.sin(v)) for v in t]


def laurel(cx, cy, side, L, seed):
    """One laurel branch curving up from (cx, cy) to the side (side=-1 left, 1 right): stem plus leaf outlines."""
    r = rng(seed)
    stem = bez3((cx, cy), (cx + side * L * 0.55, cy + 10), (cx + side * L * 0.95, cy - L * 0.35), (cx + side * L * 0.92, cy - L * 0.9), 40)
    paths = [stem]
    p, t, nrm, s = path_frame(stem)
    for i in range(3, len(stem) - 2, 4):
        for sg in (-1, 1):
            base = p[i]
            dirv = t[i] * 0.8 + nrm[i] * sg * 0.75 * side
            dirv = dirv / np.linalg.norm(dirv)
            ln = 30 - 8 * (i / len(stem)) + r.normal() * 2
            tip = base + dirv * ln
            nn = np.array([-dirv[1], dirv[0]])
            mid = base + dirv * ln * 0.5
            leaf = [tuple(base), tuple(mid + nn * ln * 0.28), tuple(tip), tuple(mid - nn * ln * 0.28), tuple(base)]
            paths.append(bez3(leaf[0], leaf[1], leaf[1], leaf[2], 10) + bez3(leaf[2], leaf[3], leaf[3], leaf[4], 10)[1:])
    top = p[-1] + t[-1] * 26
    paths.append(bez3(tuple(p[-1]), tuple(p[-1] + t[-1] * 10 + np.array([8, 0])), tuple(top + np.array([4, 6])), tuple(top), 10) + bez3(tuple(top), tuple(top - np.array([6, -4])), tuple(p[-1] + t[-1] * 12 - np.array([8, 0])), tuple(p[-1]), 10)[1:])
    return paths


def d_sabbora():
    X, Y = grid(H, W)
    r = rng(5501)
    fw = 38
    bx0, by0, bx1, by1 = fw, fw, W - fw, 1494

    # ---- slate: deep green, a little lighter where the light falls, with a fine tooth
    img = ystops([(0, '#203A31'), (700, '#25423A'), (1500, '#1D352D')])
    img = img * (1 + 0.05 * np.exp(-(((X - 430) / 520) ** 2 + ((Y - 620) / 760) ** 2)))[..., None]
    img = img * (1 + 0.035 * (fbm(H, W, 6, 4, 5502) - 0.5))[..., None]
    img = img + (grain(H, W, 0.022, 5503))[..., None]

    # ghost of old lessons and wide eraser sweeps
    ghost = []
    for row in range(14):
        y = 400 + row * 62 + r.normal() * 6
        x = r.uniform(150, 300)
        while x < r.uniform(560, 760):
            L = r.uniform(26, 90)
            q = [(x + t, y + 5 * np.sin(t * 0.35 + r.uniform(0, 6)) + r.normal() * 1.2) for t in np.linspace(0, L, max(4, int(L / 5)))]
            ghost.append(q)
            x += L + r.uniform(14, 30)
    gm = chalk_layer(ghost, 4, 5504)
    img = comp(img, C(CHALK['w']), blur(gm, 2.6) * 0.022 * (0.4 + 0.6 * fbm(H, W, 12, 3, 5507)))
    sweep = np.zeros((H, W), F)
    for k in range(7):
        cx, cy = r.uniform(200, 700), r.uniform(420, 1200)
        rx, ry = r.uniform(160, 300), r.uniform(50, 110)
        a0 = r.uniform(0, np.pi)
        pts = circle_pts(cx, cy, rx, ry, a0, a0 + r.uniform(1.6, 2.6), 50)
        sweep = np.maximum(sweep, M(lambda d, s, pts=pts: d.line(P(pts, s), fill=255, width=int(60 * s), joint='curve'), 1))
    sweep = blur(sweep, 18) * (0.5 + 0.5 * fbm(H, W, 30, 3, 5505))
    img = comp(img, C('#C9D3CC'), sweep * 0.07)
    edge_dust = sstep(1380, 1494, Y) * (0.6 + 0.4 * fbm(H, W, 50, 3, 5506))
    img = comp(img, C('#D8DDD6'), edge_dust * 0.07)

    # ---- a hand-drawn border with curls in the corners
    bl, bt, br_, bb = 104, 92, 796, 1436
    border = [[(bl + 30, bt), (br_ - 30, bt)], [(br_, bt + 30), (br_, bb - 30)], [(br_ - 30, bb), (bl + 30, bb)], [(bl, bb - 30), (bl, bt + 30)]]
    inner = []
    for (xa, ya, xb, yb_) in ((bl + 14, bt + 14, br_ - 14, bt + 14), (br_ - 14, bt + 14, br_ - 14, bb - 14), (br_ - 14, bb - 14, bl + 14, bb - 14), (bl + 14, bb - 14, bl + 14, bt + 14)):
        n = int(np.hypot(xb - xa, yb_ - ya) / 16)
        for i in range(n):
            t0, t1 = i / n, (i + 0.45) / n
            inner.append([(xa + (xb - xa) * t0, ya + (yb_ - ya) * t0), (xa + (xb - xa) * t1, ya + (yb_ - ya) * t1)])
    curls = []
    for (cx, cy, sx, sy) in ((bl, bt, 1, 1), (br_, bt, -1, 1), (br_, bb, -1, -1), (bl, bb, 1, -1)):
        curls.append(bez3((cx + sx * 30, cy), (cx + sx * 2, cy), (cx, cy + sy * 2), (cx, cy + sy * 30), 20))
        curls.append(circle_pts(cx + sx * 4, cy + sy * 4, 9, 9, 0, 2 * np.pi, 24))
    img = chalk_on(img, chalk_layer(border + curls, 3.2, 5510), CHALK['w'], 5511, k=0.8)
    img = chalk_on(img, chalk_layer(inner, 2.4, 5512), CHALK['w'], 5513, k=0.55)

    # ---- top: a mortarboard between two laurel branches, with sparkles
    cx, cy = 450, 196
    top = [(cx - 118, cy), (cx, cy - 44), (cx + 118, cy), (cx, cy + 44), (cx - 118, cy)]
    skull = bez3((cx - 70, cy + 22), (cx - 74, cy + 70), (cx + 74, cy + 70), (cx + 70, cy + 22), 30)
    cap_m = chalk_layer([top, skull, [(cx - 70, cy + 22), (cx - 70, cy + 34)], [(cx + 70, cy + 22), (cx + 70, cy + 34)]], 4.4, 5520, dots=[(cx, cy, 5)])
    fill = poly(top)
    img = comp(img, C(CHALK['w']), fill * 0.10 * np.clip((fbm(H, W, 200, 2, 5521) - 0.2) * 2, 0, 1))
    img = chalk_on(img, cap_m, CHALK['w'], 5522)
    tas = chalk_layer([bez3((cx, cy), (cx + 40, cy - 4), (cx + 84, cy + 4), (cx + 96, cy + 14), 20), [(cx + 96, cy + 14), (cx + 98, cy + 64)]] + [[(cx + 98 + k * 3.2, cy + 64), (cx + 98 + k * 4.2, cy + 96)] for k in range(-3, 4)], 3.4, 5523)
    img = chalk_on(img, tas, CHALK['y'], 5524)
    lau = laurel(cx - 30, cy + 102, -1, 112, 5525) + laurel(cx + 30, cy + 102, 1, 112, 5526)
    img = chalk_on(img, chalk_layer(lau, 3.0, 5527), CHALK['g'], 5528, k=0.85)
    sp = [star4(cx - 150, cy - 50, 13), star4(cx + 150, cy - 62, 10), star4(cx + 178, cy + 8, 7), star4(cx - 172, cy + 4, 8)]
    img = chalk_on(img, chalk_layer(sp, 3.0, 5529), CHALK['y'], 5530)

    # ---- top corners: alif-ba-ta in ruqaa, and the pyramids under a sun
    letters = chalk_layer([], 3, 5540, text=[('أ  ب  ت', 196, 176, 66, 5)])
    img = chalk_on(img, letters, CHALK['w'], 5541, k=0.88)
    img = chalk_on(img, chalk_layer([[(146, 226), (254, 232)]], 3.0, 5542), CHALK['p'], 5543, k=0.8)
    pyr = [[(618, 244), (666, 182), (714, 244)], [(666, 182), (680, 244)], [(690, 244), (726, 200), (762, 244)], [(726, 200), (736, 244)], [(600, 246), (774, 246)]]
    img = chalk_on(img, chalk_layer(pyr, 3.4, 5544), CHALK['w'], 5545)
    sun = [circle_pts(724, 150, 18, 18, 0, 2 * np.pi, 30)] + [[(724 + 26 * np.cos(a), 150 + 26 * np.sin(a)), (724 + 37 * np.cos(a), 150 + 37 * np.sin(a))] for a in np.linspace(0, 2 * np.pi, 9)[:-1] + 0.2]
    img = chalk_on(img, chalk_layer(sun, 3.2, 5546), CHALK['o'], 5547)

    # ---- bottom: a stack of books with a pencil, a paper plane on a looping trail, a few stars
    bk = []
    for (x0_, y0_, w_, h_, sk) in ((150, 1390, 170, 34, 0), (162, 1356, 150, 34, -4), (146, 1322, 160, 34, 3)):
        q = [(x0_, y0_ + sk), (x0_ + w_, y0_ - sk), (x0_ + w_, y0_ + h_ - sk), (x0_, y0_ + h_ + sk), (x0_, y0_ + sk)]
        bk.append(q)
        bk.append([(x0_ + 22, y0_ + sk * 0.8 + 3), (x0_ + 22, y0_ + h_ + sk * 0.8 - 3)])
        bk.append([(x0_ + w_ - 12, y0_ - sk + 8), (x0_ + w_ - 12, y0_ + h_ - sk - 8)])
    cols_b = [CHALK['b'], CHALK['p'], CHALK['y']]
    for i in range(3):
        img = chalk_on(img, chalk_layer(bk[i * 3:i * 3 + 3], 3.4, 5550 + i), cols_b[i], 5555 + i)
    pen = [[(170, 1300), (300, 1272)], [(170, 1312), (300, 1284)], [(170, 1300), (170, 1312)], [(300, 1272), (322, 1281), (300, 1284)], [(194, 1295), (194, 1307)]]
    img = chalk_on(img, chalk_layer(pen, 3.0, 5560), CHALK['o'], 5561)
    trail = bez3((520, 1414), (420, 1380), (500, 1290), (560, 1330), 40) + bez3((560, 1330), (610, 1366), (640, 1330), (668, 1306), 30)[1:]
    dashes = []
    tp = resample(trail, 4)
    for i in range(0, len(tp) - 4, 8):
        dashes.append([tuple(tp[i]), tuple(tp[i + 4])])
    img = chalk_on(img, chalk_layer(dashes, 2.8, 5562), CHALK['b'], 5563, k=0.8)
    px, py = 700, 1290
    plane = [[(px - 34, py + 22), (px + 54, py - 20), (px - 8, py + 40), (px - 34, py + 22)], [(px - 8, py + 40), (px - 2, py + 24), (px + 54, py - 20)], [(px - 2, py + 24), (px - 34, py + 22)]]
    img = chalk_on(img, chalk_layer(plane, 3.4, 5564), CHALK['w'], 5565)
    st_ = [star5(600, 1418, 13, 0.2), star5(380, 1300, 10, -0.3), star4(760, 1390, 10)]
    img = chalk_on(img, chalk_layer(st_, 2.8, 5566), CHALK['y'], 5567)

    # ---- the frame: four mitred oak rails with a bevel, then the chalk ledge
    oak = np.zeros((H, W, 3), F) + C('#8E5F38')
    gv, gh = wood_tex(5570, True), wood_tex(5571, False)
    rings_v = 0.94 + 0.08 * np.sin(X * 0.21 + 9 * fbm(H, W, 16, 3, 5572))
    rings_h = 0.94 + 0.08 * np.sin(Y * 0.21 + 9 * fbm(H, W, 16, 3, 5573))
    top_r = poly([(0, 0), (W, 0), (W - fw, fw), (fw, fw)])
    left_r = poly([(0, 0), (fw, fw), (fw, by1), (0, by1)])
    right_r = poly([(W, 0), (W, by1), (W - fw, by1), (W - fw, fw)])
    fr = np.clip(top_r + left_r + right_r, 0, 1)
    wood = np.where((top_r > 0.5)[..., None], oak * (gh * rings_h)[..., None], oak * (gv * rings_v)[..., None])
    hgt = np.zeros((H, W), F)
    dl = np.minimum.reduce([X, Y, W - X]) / fw
    hgt = np.where(fr > 0.5, np.clip(1 - np.abs(dl - 0.5) * 1.4, 0, 1) ** 0.6, 0)
    nn = normals(blur(hgt, 1.2), 9)
    sh_ = 0.75 + 0.5 * lambert(nn, (-0.5, -0.6, 0.62))
    wood = wood * sh_[..., None]
    board = rect(bx0, by0, bx1, by1)
    inset = np.clip(blur(1 - board, 5) * board, 0, 1)
    img = img * (1 - 0.55 * inset)[..., None]
    img = comp(img, np.clip(wood, 0, 1), fr)
    # ledge: the trough seen from a little above, its front lip, and the bottom rail under it
    trough = rect(0, by1, W, by1 + 12)
    tcol = C('#B6845A') * (gh * rings_h)[..., None] * (0.86 + 0.18 * np.clip((Y - by1) / 12, 0, 1))[..., None]
    tcol = tcol * (1 - 0.35 * np.exp(-((Y - by1) / 2.5) ** 2))[..., None]
    lip_ = rect(0, by1 + 12, W, 1540)
    lt = np.clip((Y - by1 - 12) / 34, 0, 1)
    lcol = C('#9A6A40') * (gh * rings_h)[..., None] * (1.16 - 0.42 * lt + 0.22 * np.exp(-((Y - by1 - 13) / 2.5) ** 2))[..., None]
    img = comp(img, np.clip(tcol, 0, 1), trough)
    img = comp(img, np.clip(lcol, 0, 1), lip_)
    rail = rect(0, 1540, W, H)
    rcol = oak * (gh * rings_h)[..., None] * (0.8 + 0.12 * np.clip((Y - 1540) / 60, 0, 1))[..., None]
    img = comp(img, np.clip(rcol, 0, 1), rail)
    img = img * (1 - 0.5 * np.exp(-((Y - 1541) / 4) ** 2) * (Y > 1536))[..., None]
    # ---- on the ledge: chalk sticks, a felt eraser, dust
    dust = np.zeros((H, W), F)
    sticks = np.zeros((H, W, 3), F)
    sa = np.zeros((H, W), F)
    for (x0_, x1_, col, rr) in ((150, 232, CHALK['w'], 8.5), (252, 300, CHALK['y'], 8.0), (590, 652, CHALK['p'], 8.5), (676, 712, CHALK['b'], 8.0), (318, 342, CHALK['w'], 7.5)):
        cyy = by1 + 9 - rr
        body = M(lambda d, s, a=x0_, b=x1_, cyy=cyy, rr=rr: d.rounded_rectangle([a * s, (cyy - rr) * s, b * s, (cyy + rr) * s], radius=2.5 * s, fill=255), 3)
        v = np.clip((Y - cyy) / rr, -1, 1)
        shade = 0.62 + 0.42 * np.sqrt(np.clip(1 - v * v, 0, 1)) - 0.16 * v
        tex = 0.93 + 0.1 * fbm(H, W, 140, 2, 5575 + x0_)
        c = C(col) * (shade * tex)[..., None]
        cap = M(lambda d, s, b=x1_, cyy=cyy, rr=rr: d.ellipse([(b - 4) * s, (cyy - rr) * s, (b + 3) * s, (cyy + rr) * s], fill=255), 3)
        c = comp(c, C(col) * 1.04, cap * 0.8)
        sticks = comp(sticks, np.clip(c, 0, 1), body)
        sa = np.maximum(sa, body)
        dust += M(lambda d, s, a=x0_, b=x1_: d.ellipse([(a - 18) * s, (by1 + 2) * s, (b + 18) * s, (by1 + 12) * s], fill=255), 1)
    img = shadow(img, sa, 2, 3, 2.5, 0.45)
    img = comp(img, sticks, sa)
    ex0, ex1 = 404, 548
    felt = rect(ex0, by1 - 6, ex1, by1 + 10)
    back = M(lambda d, s: d.rounded_rectangle([ex0 * s, (by1 - 36) * s, ex1 * s, (by1 - 4) * s], radius=8 * s, fill=255))
    img = shadow(img, np.clip(felt + back, 0, 1), 3, 5, 5, 0.45)
    ecol = C('#B98252') * (gh * rings_h)[..., None] * (1.12 - 0.3 * np.clip((Y - by1 + 36) / 32, 0, 1))[..., None]
    img = comp(img, np.clip(ecol, 0, 1), back)
    fcol = C('#5B5F66') * (0.9 + 0.2 * fbm(H, W, 160, 2, 5580))[..., None]
    fcol = comp(fcol, C('#E8E8E2'), np.clip((fbm(H, W, 60, 3, 5581) - 0.35) * 1.6, 0, 1) * 0.55)
    img = comp(img, fcol, felt)
    dust = blur(np.clip(dust, 0, 1), 2.0) * (fbm(H, W, 90, 2, 5582) > 0.45)
    img = comp(img, C('#EDEDE6'), np.clip(dust * 0.55, 0, 1) * ((Y > by1 + 1) & (Y < by1 + 12)))
    return finish(img, 0.16, 0.012, 5590)


# ------------------------------------------------------------------ Emirati newborn: a sheer canopy falling from a gold crown, hems edged in talli braid
def panel_u(out_pts, in_pts, nq=260, sc=4):
    """Fabric panel between two edge curves sampled top to bottom at matching points.
    Returns coverage and u (0 at the outer edge, 1 at the inner hem) so folds can follow the cloth."""
    a = np.array(out_pts, F)
    b = np.array(in_pts, F)
    acc = np.zeros((H * 2, W * 2), F)
    cov = np.zeros((H * 2, W * 2), F)
    for i in range(nq):
        u0, u1 = i / nq, (i + 1) / nq
        ca = a + (b - a) * u0
        cb = a + (b - a) * u1
        pts = np.concatenate([ca, cb[::-1]]) * 2 * sc
        pts = np.round(pts).astype(np.int32)
        tmp = np.zeros_like(acc)
        cv2.fillPoly(tmp, [pts], 1.0, lineType=cv2.LINE_AA, shift=int(np.log2(sc)))
        acc += tmp * (u0 + u1) / 2
        cov += tmp
    cov2 = cv2.resize(cov, (W, H), interpolation=cv2.INTER_AREA)
    acc2 = cv2.resize(acc, (W, H), interpolation=cv2.INTER_AREA)
    u = acc2 / np.maximum(cov2, 1e-4)
    return np.clip(cov2, 0, 1), np.clip(u, 0, 1)


def smooth_curve(pts, n=200):
    """Catmull-Rom through control points, resampled to n points."""
    p = np.array(pts, F)
    p = np.vstack([p[0] * 2 - p[1], p, p[-1] * 2 - p[-2]])
    out = []
    for i in range(1, len(p) - 2):
        p0, p1, p2, p3 = p[i - 1], p[i], p[i + 1], p[i + 2]
        for t in np.linspace(0, 1, 24, endpoint=False):
            t2, t3 = t * t, t * t * t
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    out.append(p[-2])
    out = np.array(out, F)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(out, axis=0), axis=1))])
    q = np.linspace(0, s[-1], n)
    return np.stack([np.interp(q, s, out[:, 0]), np.interp(q, s, out[:, 1])], 1)


def talli_band(img, path, wid, seed, X, Y, gold='#D9B25E', base='#FBF7EE', silver='#C9CDD3'):
    """Talli braid along a path: a woven band with small gold diamonds between silver ticks and gold rims."""
    from designs_i import ribbon_strip, nearest_on
    m, p, t, n, s, edges = ribbon_strip([tuple(v) for v in path], wid, 0)
    ys, xs = np.where(m > 0.01)
    if not len(ys):
        return img
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    Xs, Ys = X[y0:y1, x0:x1], Y[y0:y1, x0:x1]
    idx = nearest_on(p, Xs, Ys, 1)
    along = s[idx]
    dx, dy = Xs - p[idx, 0], Ys - p[idx, 1]
    across = (dx * n[idx, 0] + dy * n[idx, 1]) / (wid / 2)
    per = wid * 0.9
    ph = (along / per) % 1.0
    dia = (np.abs(ph - 0.5) * 2 * 1.1 + np.abs(across) * 1.15) < 0.95
    inner_d = (np.abs(ph - 0.5) * 2 * 1.1 + np.abs(across) * 1.15) < 0.45
    tick = (np.abs(((along / per + 0.5) % 1.0) - 0.5) < 0.08) & (np.abs(across) < 0.55)
    rim = np.abs(across) > 0.78
    weave = 0.9 + 0.1 * np.sin((along + across * wid * 0.5) * 1.6) * np.sin((along - across * wid * 0.5) * 1.6)
    col = np.zeros(Xs.shape + (3,), F) + C(base)
    col = np.where(tick[..., None], C(silver), col)
    col = np.where(dia[..., None], C(gold), col)
    col = np.where(inner_d[..., None], C('#F4DFA6'), col)
    col = np.where(rim[..., None], C(gold) * 0.92, col)
    col = col * weave[..., None] * (1.0 - 0.12 * np.abs(across))[..., None]
    sub = img[y0:y1, x0:x1]
    mm = m[y0:y1, x0:x1]
    sub = shadow(sub, mm, 0, 2, 2, 0.18) if False else sub
    img[y0:y1, x0:x1] = comp(sub, np.clip(col, 0, 1), mm)
    return img


def d_tulle():
    from designs_i import draw_rose, gyps, leaf
    X, Y = grid(H, W)
    r = rng(6601)

    # ---- powder-blue nursery wall, lit from above the crown
    img = ystops([(0, '#C3D3E0'), (800, '#B8CADA'), (1600, '#A9BDCE')])
    img = img * (1 + 0.1 * np.exp(-(((X - 450) / 420) ** 2 + ((Y - 260) / 620) ** 2)))[..., None]
    lin = 1 + 0.025 * (fbm(H, W, 220, 2, 6602) - 0.5) + 0.02 * (fbm(H, W, 5, 4, 6603) - 0.5)
    img = img * lin[..., None]
    # a faint tone-on-tone diamond lattice on the wallpaper
    u = (X + Y * 0.58) / 64.0
    v = (X - Y * 0.58) / 64.0
    lat = np.minimum(np.abs(u - np.round(u)), np.abs(v - np.round(v)))
    img = img * (1 + 0.022 * np.clip(1 - lat * 18, 0, 1))[..., None]

    # ---- the two sheer panels
    LIGHT_ = np.array([-0.2, -0.75, 0.62], F)
    fab = C('#FFFBF1')
    hems = []
    for side in (-1, 1):
        def mx(x):
            return 450 + side * (450 - x)
        inner = smooth_curve([(mx(446), 152), (mx(322), 232), (mx(214), 352), (mx(160), 540), (mx(138), 760), (mx(134), 930), (mx(146), 1070), (mx(196), 1290), (mx(240), 1612)], 240)
        outer = smooth_curve([(mx(398), 148), (mx(250), 176), (mx(96), 250), (mx(4), 380), (mx(-12), 560), (mx(0), 760), (mx(14), 930), (mx(40), 1070), (mx(-16), 1290), (mx(-40), 1612)], 240)
        cov, uu = panel_u(outer, inner)
        nf = 8.5
        uw = uu + 0.03 * np.sin(2 * np.pi * 3.3 * uu + 1.3 + side) + 0.025 * (fbm(H, W, 5, 3, 6612 + side) - 0.5)
        phi = uw * nf + 0.45 * (fbm(H, W, 4, 3, 6610 + side) - 0.5)
        ang = 2 * np.pi * phi
        prof = 0.62 * np.cos(ang) + 0.38 * np.cos(2.07 * ang + 0.9)
        slope = np.clip(np.abs(0.62 * np.sin(ang) + 0.38 * 2.07 * np.sin(2.07 * ang + 0.9)) / 1.4, 0, 1)
        alpha = (0.25 + 0.38 * slope ** 1.3 + 0.14 * (1 - uu) + 0.1 * (uu > 0.975)) * cov
        bright = 0.9 + 0.12 * prof - 0.05 * sstep(1300, 1612, Y) + 0.07 * sstep(0.62, 0.95, prof)
        tint = fab * bright[..., None] + (1 - bright)[..., None] * C('#C9D6E2') * 0.3
        img = shadow(img, cov * 0.6, side * -6, 12, 14, 0.12)
        img = img * (1 - alpha[..., None]) + np.clip(tint, 0, 1) * alpha[..., None]
        # a little extra density where the cloth is gathered under the crown and at the tie
        gath = cov * (np.exp(-((Y - 170) / 70) ** 2) + np.exp(-((Y - 1070) / 60) ** 2) * 0.8)
        img = comp(img, fab * 0.97, np.clip(gath * 0.25 * (0.6 + 0.4 * slope), 0, 1))
        hems.append(inner)

    # ---- talli braid along both inner hems
    for side, inner in zip((-1, 1), hems):
        p = np.array(inner, F)
        _, t, nrm, _ = path_frame(p)
        sgn = 1 if side < 0 else -1
        path = p - nrm * 7 * sgn
        img = talli_band(img, path[3:-1], 13, 6620 + side, X, Y)

    # ---- tie-backs: a twisted gold cord round each panel with a tassel
    for side in (-1, 1):
        def mx(x):
            return 450 + side * (450 - x)
        x_in = mx(156)
        xa, xb = (mx(-10), x_in + side * -4) if side < 0 else (x_in + side * -4, mx(-10))
        xa, xb = min(xa, xb), max(xa, xb)
        cord_pts = [(x, 1064 + 10 * np.sin(np.pi * (x - xa) / (xb - xa))) for x in np.linspace(xa, xb, 40)]
        cm = M(lambda d, s: line(d, s, cord_pts, 15))
        tw = 0.5 + 0.5 * np.sin((X * 0.55 + Y * 0.9) * 0.9)
        img = shadow(img, cm, side * -2, 5, 4, 0.3)
        rgb, a = gold_render(cm, width=5, seed=6630 + side)
        rgb = rgb * (0.82 + 0.25 * tw)[..., None]
        img = comp(img, np.clip(rgb, 0, 1), a)
        hx, hy = x_in - side * 4, 1076
        bell = [(hx - 5, hy + 20)] + [(hx - 5 - 9 * sstep(0, 1, t) ** 0.8, hy + 20 + 26 * t) for t in np.linspace(0, 1, 12)] + [(hx + 5 + 9 * sstep(0, 1, t) ** 0.8, hy + 20 + 26 * t) for t in np.linspace(1, 0, 12)] + [(hx + 5, hy + 20)]
        head = M(lambda d, s: (ellipse(d, s, hx, hy + 9, 9, 9, fill=255), d.rectangle([(hx - 4) * s, (hy + 14) * s, (hx + 4) * s, (hy + 22) * s], fill=255), d.polygon(P(bell, s), fill=255), ellipse(d, s, hx, hy + 46, 15, 4, fill=255)))
        fr = M(lambda d, s: [line(d, s, [(hx + k * 2.1, hy + 48), (hx + k * 2.5 + 2 * np.sin(k), hy + 118 + 6 * np.cos(k * 1.7))], 1.5) for k in range(-6, 7)])
        img = shadow(img, np.clip(head + fr, 0, 1), side * -2, 6, 5, 0.3)
        rgb, a = gold_render(np.clip(head, 0, 1), width=6, seed=6640 + side)
        img = comp(img, rgb, a)
        rgb, a = gold_render(fr, width=1.2, seed=6645 + side, rough=0.6)
        img = comp(img, rgb * 0.95, a)

    # ---- the gold coronet the canopy falls from
    cx = 450
    band_t = lambda x: 124 + 12 * (1 - ((x - cx) / 104) ** 2)
    xs_ = np.linspace(cx - 104, cx + 104, 60)
    band = [(x, band_t(x)) for x in xs_] + [(x, band_t(x) + 24) for x in xs_[::-1]]
    crown = poly(band)
    tips = [(-88, 86), (-46, 70), (0, 52), (46, 70), (88, 86)]
    cut = np.zeros((H, W), F)
    for (dx, ty) in tips:
        x = cx + dx
        b = band_t(x) + 2
        wd = 13 if dx == 0 else 11
        crown = np.maximum(crown, poly(leaf_pts(x, b, x, ty, wd)))
        cut = np.maximum(cut, poly(leaf_pts(x, b - 8, x, ty + (b - ty) * 0.42, wd * 0.36)))
    for i in range(4):
        xa_, xb_ = cx + tips[i][0], cx + tips[i + 1][0]
        arc = [(x, band_t(x) - 14 * np.sin(np.pi * (x - xa_) / (xb_ - xa_))) for x in np.linspace(xa_, xb_, 24)]
        crown = np.maximum(crown, M(lambda d, s, arc=arc: line(d, s, arc, 4.5)))
    crown = crown * (1 - cut)
    orb = M(lambda d, s: ellipse(d, s, cx, 38, 10, 10, fill=255))
    crown = np.maximum(crown, orb)
    img = shadow(img, crown, 0, 10, 9, 0.32)
    img = foil(img, crown, 'gold', width=5, seed=6650, sh=None)
    gems = Pile()
    for k, x in enumerate(np.linspace(cx - 66, cx + 66, 5)):
        gems.add(x, band_t(x) + 12, 5.5, 7.0, 0, '#2FA39A' if k % 2 == 0 else '#D9614E', hs=0.9, gloss=0.8, pw=40)
    for (dx, ty) in tips:
        gems.add(cx + dx, ty - 4, 5.5, 5.5, 0, '#FBF7F0', hs=0.95, gloss=0.9, pw=30)
    for i in range(4):
        xm = cx + (tips[i][0] + tips[i + 1][0]) / 2
        gems.add(xm, band_t(xm) - 18, 4.2, 4.2, 0, '#FBF7F0', hs=0.95, gloss=0.9, pw=30)
    gems.add(cx, 24, 5.0, 5.0, 0, '#FBF7F0', hs=0.95, gloss=0.9, pw=30)
    for k, x in enumerate(np.linspace(cx - 100, cx + 100, 17)):
        gems.add(x, band_t(x) + 27, 3.4, 3.4, 0, '#FBF7F0', hs=0.95, gloss=0.8, pw=30)
        gems.add(x, band_t(x) - 1, 2.6, 2.6, 0, '#FBF7F0', hs=0.95, gloss=0.8, pw=30)
    img = shadow(img, gems.a, 1, 2, 2, 0.3)
    img = comp(img, np.clip(gems.rgb, 0, 1), gems.a)

    # ---- a low spray of white roses, blush buds and baby's breath along the foot
    rr = rng(6660)
    lv, ribs = Pile(), []
    fl, stems = Pile(), []
    for k in range(34):
        px = rr.uniform(190, 710)
        py = 1560 - 70 * np.exp(-((px - 450) / 190) ** 2) + rr.normal() * 10
        a = -np.pi / 2 + rr.normal() * 0.9
        leaf(lv, ribs, px, py, 34 + 14 * rr.random(), a, '#93AE9F', rr, wid=0.36)
    for k in range(9):
        px = rr.uniform(200, 700)
        py = 1540 - 60 * np.exp(-((px - 450) / 200) ** 2)
        gyps(fl, stems, px, py, 3, 40, 6670 + k, -np.pi / 2 + rr.normal() * 0.6)
    ribm = M(lambda d, s: [line(d, s, pts, 1.0) for pts in ribs])
    img = shadow(img, lv.a, 2, 6, 5, 0.25)
    img = comp(img, lv.rgb, lv.a)
    img = comp(img, np.zeros((H, W, 3), F) + C('D6E2D8'), ribm * lv.a * 0.5)
    stem_m = M(lambda d, s: [line(d, s, pts, 1.1) for pts in stems])
    img = paint(img, stem_m, '#A9B8A6', 0.85)
    img = shadow(img, fl.a, 1, 3, 2, 0.22)
    img = comp(img, fl.rgb, fl.a)
    roses = [(450, 1528, 44, '#FBF6EE'), (372, 1548, 36, '#F2D5D3'), (530, 1546, 38, '#FBF6EE'), (300, 1572, 30, '#FBF6EE'), (604, 1570, 31, '#F2D5D3'), (236, 1590, 24, '#F2D5D3'), (668, 1592, 25, '#FBF6EE'), (414, 1588, 26, '#FBF6EE'), (494, 1592, 27, '#F2D5D3')]
    for (px, py, Rr, col) in roses:
        img = shadow(img, M(lambda d, s, px=px, py=py, Rr=Rr: ellipse(d, s, px, py, Rr * 1.02, Rr * 1.02, fill=255)), 2, 6, 6, 0.3)
        img = draw_rose(img, X, Y, px, py, Rr, col, int(px * 3 + py), rr.random() * np.pi)
    return finish(img, 0.15, 0.01, 6690)
