"""Invitation backgrounds, part M: an old Cairo picture palace on premiere night, a Kuwaiti bride's mandoos chest, a grandmother's cross-stitch in an embroidery hoop."""
import numpy as np
import cv2
from PIL import Image, ImageDraw
from kit import *  # noqa: F401,F403
from kit import shadow, shift, PAL, H, W, C, F, P, M, rgba, foil, paint, layer, vgrad, glow, star_points, sparkle_pts, ellipse, line, bez, bez3, leaf_pts, emboss, finish, fbm, blur, grain, comp, gold_render, grid, rng, warp, hexc, normals, lambert, spec, ramp, norm01, BRASS, SILVER
from designs_g import sstep, path_frame, resample, Pile
from designs_h import ystops, bulbs_on
from designs_j import revolve, metal_shade, unit3
from designs_k import mix
from designs_l import rect, poly, streaks, blur_xy, smooth_curve


def add_light(img, a, col, k=1.0):
    """Additive light (glow) of colour col with strength map a."""
    return img + (a * k)[..., None] * np.array(C(col), F)


def ring_band(pts_out, pts_in):
    return np.clip(poly(pts_out) - poly(pts_in), 0, 1)


# ------------------------------------------------------------------ Egyptian: a golden-age Cairo picture palace on premiere night
def marquee_outline(x0, x1, ys, yb, rise, rc, n=90):
    """Board with an elliptical arch on top (springing at ys, rising `rise`) and rounded bottom corners at yb."""
    cx, hw = (x0 + x1) / 2, (x1 - x0) / 2
    pts = []
    for t in np.linspace(np.pi, 0, n):
        pts.append((cx + hw * np.cos(t), ys - rise * np.sin(t)))
    for t in np.linspace(0, np.pi / 2, 10):
        pts.append((x1 - rc + rc * np.cos(t), yb - rc + rc * np.sin(t)))
    for t in np.linspace(np.pi / 2, np.pi, 10):
        pts.append((x0 + rc + rc * np.cos(t), yb - rc + rc * np.sin(t)))
    return pts


def inset_outline(x0, x1, ys, yb, rise, rc, d):
    return marquee_outline(x0 + d, x1 - d, ys, yb - d, rise - d * 0.85, max(4, rc - d * 0.6))


def wing_masks(cx, cy, side, L=262):
    """One wing of the winged sun: coverts, secondaries and long scalloped primaries sweeping up to the tip.
    Returns body mask, engraved lines mask."""
    step = 0.043

    def top(t):
        return cy - 20 - 30 * t ** 1.5

    def thick(t):
        return 70 * (1 - min(t, 1.0)) ** 0.85 + 9

    def at(t, v):
        t = min(max(t, 0.0), 1.0)
        return cx + side * (34 + L * t), top(t) + thick(t) * v

    ts = np.linspace(0, 1, 240)
    def bot(t):
        x, y = at(t, 1.0)
        return x, y - 7 * (1 - abs(np.sin(np.pi * t / step))) * (1 - t) ** 0.4
    outline = [at(t, 0) for t in ts] + [bot(t) for t in ts[::-1]]
    body = poly(outline)

    def eng(d, s):
        line(d, s, [at(t, 0.27) for t in ts[:-8]], 1.7)
        line(d, s, [at(t, 0.55) for t in ts[:-4]], 1.7)
        # coverts: rows of little scales
        for t in np.arange(0.0, 0.93, 0.036):
            a, b = at(t, 0.04), at(t + 0.036, 0.04)
            mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2 + thick(t) * 0.2
            line(d, s, bez(a, (mx, my), b, 10), 1.3)
        # secondaries
        for t in np.arange(0.03, 0.97, 0.055):
            line(d, s, [at(t, 0.29), at(t + 0.035, 0.53)], 1.4)
        # primaries: a line up each feather from the notch between tips
        for k in range(1, int(1 / step)):
            t = k * step
            line(d, s, [at(t - 0.022, 0.57), bot(t)], 1.4)
            # a quill down the middle of each feather
            tm = t - step / 2
            line(d, s, [at(tm - 0.012, 0.6), at(tm, 0.92)], 0.8)
    return body, M(eng)


def stanchion(cx, base_y, h, r_base, r_pole, r_ball):
    """Brass rope post: domed base, tapered pole, collar and ball top. Profile for revolve()."""
    top = base_y - h
    prof = [(top - r_ball * 2, 0.0)]
    for t in np.linspace(-np.pi / 2, np.pi / 2, 16):
        prof.append((top - r_ball + r_ball * np.sin(t), r_ball * np.cos(t) + 0.01))
    prof += [(top + 2, r_pole * 1.6), (top + 8, r_pole * 1.6), (top + 10, r_pole * 1.05), (base_y - h * 0.16, r_pole * 1.2),
             (base_y - h * 0.13, r_pole * 2.0), (base_y - h * 0.1, r_pole * 1.4)]
    for t in np.linspace(0, 1, 12):
        prof.append((base_y - h * 0.09 + h * 0.07 * t, r_pole * 1.4 + (r_base - r_pole * 1.4) * np.sin(t * np.pi / 2) ** 0.7))
    prof += [(base_y - 2, r_base), (base_y, r_base * 0.97)]
    return prof


def d_cinema():
    X, Y = grid(H, W)
    r = rng(7101)

    # ---- night sky over the city: plum at the top, warm with light pollution near the marquee
    img = ystops([(0, '#0C0716'), (300, '#170A1E'), (760, '#2A0C1F'), (1240, '#3B1020'), (1600, '#1A080C')])
    haze = fbm(H, W, 3, 5, 7102)
    img = img * (0.9 + 0.2 * haze)[..., None]

    # ---- city lights far behind, out of focus
    bk = np.zeros((H, W), F)
    bc = np.zeros((H, W, 3), F)
    for k in range(46):
        bx, by = r.uniform(-20, 920), r.uniform(40, 1180) ** 1.0
        rad = r.uniform(7, 24)
        col = C('#FFB866') if r.random() < 0.7 else C('#A9B9FF')
        m_ = M(lambda d, s, bx=bx, by=by, rad=rad: ellipse(d, s, bx, by, rad, rad, fill=255), 2)
        m_ = blur(m_, 1.6) * r.uniform(0.05, 0.16) * (0.5 + 0.5 * sstep(0, 900, by))
        bc = bc + m_[..., None] * col
    img = img + bc

    # ---- premiere searchlights sweeping up from behind the marquee and crossing above it
    beams = np.zeros((H, W), F)
    for (ox, oy, tx, ty, wd, k) in ((60, 1300, 520, 40, 0.030, 1.0), (840, 1300, 380, 40, 0.030, 1.0),
                                    (250, 1300, 10, 0, 0.026, 0.7), (650, 1300, 890, 0, 0.026, 0.7)):
        ang = np.arctan2(ty - oy, tx - ox)
        vx, vy = X - ox, Y - oy
        dist = np.hypot(vx, vy)
        da = np.angle(np.exp(1j * (np.arctan2(vy, vx) - ang)))
        w_ = wd * (0.55 + dist / 1400)
        cone = np.exp(-(da / w_) ** 4) * 0.7 + np.exp(-(da / (w_ * 0.35)) ** 2) * 0.5
        beams = beams + cone * np.clip(1.15 - dist / 1700, 0, 1) * k
    smoke = 0.5 + 0.5 * fbm(H, W, 7, 4, 7103)
    beams = np.clip(beams, 0, 1.4) * smoke * sstep(1210, 1080, Y)
    img = add_light(img, beams, '#F7DDB0', 0.36)

    # ---- the marquee board: an arched sign of polished gold, a channel of bulbs, a backlit ivory panel
    X0, X1, YS, YB, RISE, RC = 84, 816, 548, 1214, 196, 26
    outer = marquee_outline(X0, X1, YS, YB, RISE, RC)
    m_out = poly(outer)
    img = shadow(img, m_out, 0, 16, 24, 0.55)
    # warm spill from the bulbs onto the sky round the board
    spill = blur(m_out, 40)
    img = add_light(img, np.clip(spill - m_out, 0, 1), '#FF9E4A', 0.5)

    rim1 = inset_outline(X0, X1, YS, YB, RISE, RC, 9)
    chan_in = inset_outline(X0, X1, YS, YB, RISE, RC, 53)
    rim2 = inset_outline(X0, X1, YS, YB, RISE, RC, 62)
    panel_o = inset_outline(X0, X1, YS, YB, RISE, RC, 66)

    # channel: red lacquer, recessed
    chan = np.clip(poly(rim1) - poly(chan_in), 0, 1)
    lac = np.zeros((H, W, 3), F) + C('#5E0C18')
    lac = lac * (0.8 + 0.3 * fbm(H, W, 30, 3, 7104))[..., None]
    img = comp(img, lac, chan)
    # gold rims either side of the channel
    rims = np.clip(ring_band(outer, rim1) + ring_band(chan_in, rim2), 0, 1)
    img = foil(img, rims, 'gold', width=4, seed=7105, sh=None)
    # inner shadow line between rim and panel
    gap = ring_band(rim2, panel_o)
    img = comp(img, np.zeros((H, W, 3), F) + C('#1A0A08'), gap)

    # backlit panel: warm ivory diffuser, brightest in the middle
    pm = poly(panel_o)
    cxp, cyp = 450, 800
    lit = np.exp(-(((X - cxp) / 470) ** 2 + ((Y - cyp) / 560) ** 2))
    pan = np.zeros((H, W, 3), F) + C('#F3E3C3')
    pan = pan * (0.9 + 0.13 * lit)[..., None]
    pan = pan + (lit ** 2 * 0.06)[..., None] * C('#FFFFFF')
    pan = pan * (1 + 0.018 * (fbm(H, W, 160, 2, 7106) - 0.5))[..., None]
    # the frame casts a soft shade on the panel's edge; bulbs warm it
    edge_sh = np.clip(blur(1 - pm, 14) * pm, 0, 1)
    pan = pan * (1 - 0.32 * edge_sh)[..., None]
    img = comp(img, np.clip(pan, 0, 1), pm)

    # ---- bulbs along the middle of the channel
    mid = inset_outline(X0, X1, YS, YB, RISE, RC, 31)
    pts = bulbs_on(mid + [mid[0]], 45.5)
    sock = M(lambda d, s: [ellipse(d, s, bx, by, 13.5, 13.5, fill=255) for bx, by in pts])
    srgb, sa = gold_render(sock, width=3, seed=7107, palette=PAL['brass'])
    img = shadow(img, sock, 0, 3, 3, 0.5)
    img = comp(img, srgb * 0.85, sa)
    bm = M(lambda d, s: [ellipse(d, s, bx, by, 9.6, 9.6, fill=255) for bx, by in pts])
    glow_m = blur(bm, 7) * 0.9 + blur(bm, 20) * 0.6 + blur(bm, 46) * 0.35
    img = add_light(img, glow_m, '#FFB055', 0.62)
    bulbs = Pile()
    for bx, by in pts:
        bulbs.add(bx, by, 9.6, 9.6, 0, '#FFE9B8', hs=0.7, gloss=1.0, pw=24)
    img = comp(img, np.clip(bulbs.rgb * 1.05 + 0.12, 0, 1), bulbs.a)
    core = M(lambda d, s: [ellipse(d, s, bx + 1, by + 1, 4.2, 4.2, fill=255) for bx, by in pts])
    img = add_light(img, blur(core, 1.6), '#FFFFFF', 0.85)
    # a few bulbs catch a star of light
    fl = np.zeros((H, W), F)
    for i, (bx, by) in enumerate(pts):
        if i % 6 == 2:
            fl = np.maximum(fl, M(lambda d, s, bx=bx, by=by: d.polygon(P(sparkle_pts(bx, by, 30, 0.06, 0.2), s), fill=255)))
    img = add_light(img, blur(fl, 1.0), '#FFF3D6', 0.7)

    # ---- winged sun disc crowning the arch, Egyptian-revival style
    dcx, dcy = 450, 302
    wings = np.zeros((H, W), F)
    engr = np.zeros((H, W), F)
    for side in (-1, 1):
        b, e = wing_masks(dcx, dcy, side)
        wings = np.maximum(wings, b)
        engr = np.maximum(engr, e * b)
    disc = M(lambda d, s: ellipse(d, s, dcx, dcy, 40, 40, fill=255))
    crown = np.maximum(wings, disc)
    img = shadow(img, crown, 0, 8, 8, 0.5)
    img = add_light(img, np.clip(blur(crown, 26) - crown, 0, 1), '#FFB860', 0.35)
    img = foil(img, crown, 'gold', width=5, seed=7108, sh=None)
    img = img * (1 - 0.42 * engr)[..., None]
    ring = np.clip(M(lambda d, s: ellipse(d, s, dcx, dcy, 30, 30, fill=255)) - M(lambda d, s: ellipse(d, s, dcx, dcy, 26, 26, fill=255)), 0, 1)
    img = img * (1 - 0.45 * ring)[..., None]
    # a carnelian sun in the disc
    gem = Pile()
    gem.add(dcx, dcy, 21, 21, 0, '#B8341F', hs=0.9, gloss=0.9, pw=40)
    img = comp(img, gem.rgb, gem.a)

    # ---- the entrance floor: dark polished stone that mirrors the bulbs
    FY = 1236
    floor = ystops([(FY, '#1F0C10'), (1400, '#160A0C'), (1600, '#0E0608')])
    fm = sstep(FY - 2, FY + 2, Y)
    img = comp(img, floor, fm)
    refl = np.zeros((H, W), F)
    for bx, by in pts:
        if by > 1150:
            refl = np.maximum(refl, M(lambda d, s, bx=bx: ellipse(d, s, bx, FY + 52, 6, 50, fill=255)))
    refl = blur_xy(refl, 4, 16) * sstep(FY + 150, FY, Y)
    img = add_light(img, refl * fm, '#FFB262', 0.32)
    img = add_light(img, blur(m_out, 30) * fm * sstep(1500, FY, Y), '#FF9A48', 0.16)

    # ---- red carpet running up to the doors
    def car(v, yy):
        # v -1..1 across, yy depth row -> x
        t = (yy - FY) / (H - FY)
        half = 92 + 300 * t
        return 450 + v * half
    cpts = [(car(-1, FY), FY), (car(1, FY), FY), (car(1, H + 40), H + 40), (car(-1, H + 40), H + 40)]
    cm = poly(cpts)
    t_ = np.clip((Y - FY) / (H - FY), 0, 1)
    half = 92 + 300 * t_
    u = (X - 450) / half
    pile_ = 0.92 + 0.16 * fbm(H, W, 140, 2, 7110) + 0.05 * (streaks(7111, 0.6, 6) - 0.5)
    carpet = np.zeros((H, W, 3), F) + C('#8A1220')
    carpet = carpet * pile_[..., None]
    carpet = carpet * (0.6 + 0.55 * t_ ** 0.8)[..., None] * (1.06 - 0.22 * u ** 2)[..., None]
    carpet = carpet + (np.exp(-(u / 0.35) ** 2) * 0.08 * (1 - t_))[..., None] * C('#FF8A5A')
    img = shadow(img, cm, 0, 4, 6, 0.4)
    img = comp(img, np.clip(carpet, 0, 1), cm)
    trim = np.clip((np.abs(u) > 0.9) * (np.abs(u) < 0.955), 0, 1).astype(F) * cm
    trim = blur(trim, 0.7)
    img = comp(img, np.zeros((H, W, 3), F) + C('#C99A3E') * (0.6 + 0.5 * t_)[..., None], trim * 0.85)

    # ---- brass rope posts with red velvet ropes along both sides of the carpet
    posts = [(300, 1356, 118, 0.5), (600, 1356, 118, 0.5), (166, 1586, 236, 1.0), (734, 1586, 236, 1.0)]
    LGT = unit3((-0.55, -0.6, 0.62))
    tops = {}
    for (px, py, ph, sc) in posts:
        prof = stanchion(px, py, ph, 34 * sc + 8, 5.5 * sc + 2.4, 10 * sc + 4)
        m, Nn, S = revolve(px, prof)
        sh_m = M(lambda d, s, px=px, py=py, sc=sc: ellipse(d, s, px + 14 * sc, py + 3, 60 * sc + 12, 9 * sc + 3, fill=255))
        img = comp(img, np.zeros((H, W, 3), F), blur(sh_m, 6) * 0.6)
        rgb_ = metal_shade(Nn, BRASS, LGT, amb=0.24, k=0.66, env=0.22, sp=1.0, pw=50)
        # the marquee lights the brass from behind and above
        rim_l = np.clip(-Nn[..., 1], 0, 1) ** 2 * 0.35
        rgb_ = rgb_ + rim_l[..., None] * C('#FFC27A')
        img = comp(img, np.clip(rgb_, 0, 1), m)
        tops[(px, py)] = (px, py - ph + 10 * sc + 10)

    for (a_, b_) in (((300, 1356), (166, 1586)), ((600, 1356), (734, 1586))):
        p0, p1 = tops[a_], tops[b_]
        q = [(p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t + 92 * 4 * t * (1 - t)) for t in np.linspace(0, 1, 60)]
        wid0, wid1 = 10, 21
        def rp(d, s, q=q):
            for i in range(len(q) - 1):
                w_ = wid0 + (wid1 - wid0) * i / (len(q) - 1)
                d.line(P([q[i], q[i + 1]], s), fill=255, width=max(1, int(w_ * s)))
                ellipse(d, s, q[i][0], q[i][1], w_ / 2, w_ / 2, fill=255)
        rm = M(rp)
        hgt = blur(rm, 3.2)
        nn = normals(hgt, 9)
        dif = np.clip((nn * LGT).sum(2), 0, 1)
        vel = np.zeros((H, W, 3), F) + C('#8E1626')
        vel = vel * (0.45 + 0.75 * dif)[..., None]
        sheen = np.clip(1 - np.abs(nn[..., 2] - 0.55) / 0.25, 0, 1) * 0.18
        vel = vel + sheen[..., None] * C('#FF9AA4')
        img = shadow(img, rm, 4, 10, 6, 0.45)
        img = comp(img, np.clip(vel, 0, 1), rm)
        # brass hook ends
        for (hx, hy) in (q[0], q[-1]):
            cap = M(lambda d, s, hx=hx, hy=hy: ellipse(d, s, hx, hy, 7, 7, fill=255))
            img = foil(img, cap, 'brass', width=3, seed=7120, sh=None)

    return finish(img, 0.2, 0.012, 7190)


# ------------------------------------------------------------------ Kuwaiti: the bride's mandoos chest studded with brass, her green zari cloth, a silver mirash and jasmine
def jasmine(pile, cx, cy, R, rot, tilt=1.0, col='#FFFDF6'):
    """Five-petal jasmine flower seen from above (tilt < 1 squashes it for the perspective)."""
    for k in range(5):
        a = rot + k * 2 * np.pi / 5
        px, py = cx + np.cos(a) * R * 0.55, cy + np.sin(a) * R * 0.55 * tilt
        pile.add(px, py, R * 0.55, R * 0.3 * (0.6 + 0.4 * tilt), np.arctan2(np.sin(a) * tilt, np.cos(a)), col, hs=0.25, gloss=0.05, pw=8)
    pile.add(cx, cy, R * 0.16, R * 0.14 * tilt, 0, '#E9D9A0', hs=0.5, gloss=0.1, pw=10)


def sadu_rug(seed):
    """Flat Sadu rug (rgb), bands across it, to be laid on the floor in perspective."""
    from designs_c import sadu_rows
    cw = 7
    cols = 1100 // cw
    band = sadu_rows(cols, T=9, D=11)
    field = []
    for rr_ in range(34):
        row = []
        for x in range(cols):
            p = (x + (rr_ // 6) * 3) % 12
            row.append(1 if (rr_ % 6 in (2, 3) and p in (5, 6)) else 2)
        field.append(row)
    g = np.vstack([band, np.array(field, np.int32), band[::-1], np.array(field, np.int32)])
    pal = ['#2A1712', '#EDE2CC', '#9E2A25', '#D9A441', '#C9B08A']
    colors = np.array([C(c) for c in pal], F)
    small = colors[g]
    big = cv2.resize(small, (cols * cw, g.shape[0] * cw), interpolation=cv2.INTER_NEAREST)
    hh, ww = big.shape[:2]
    yy, xx = np.mgrid[0:hh, 0:ww].astype(F)
    thread = 1 - 0.12 * (0.5 - 0.5 * np.cos((xx % cw) / cw * 2 * np.pi)) - 0.08 * (0.5 - 0.5 * np.cos((yy % cw) / cw * 2 * np.pi))
    fib = 1 - 0.08 * (fbm(hh, ww, 90, 2, seed) - 0.5)
    return np.clip(big * (thread * fib)[..., None], 0, 1)


def medallion(cx, cy, R, n=12):
    """Repousse brass medallion: scalloped disc, a raised eight-petal rosette and a boss. Returns disc, petals masks."""
    th = np.linspace(0, 2 * np.pi, 240)
    rim = [(cx + (R + 0.07 * R * np.cos(n * t)) * np.cos(t), cy + (R + 0.07 * R * np.cos(n * t)) * np.sin(t)) for t in th]
    pet = [(cx + R * 0.74 * abs(np.cos(4 * t)) ** 0.7 * np.cos(t), cy + R * 0.74 * abs(np.cos(4 * t)) ** 0.7 * np.sin(t)) for t in th]
    return poly(rim), poly(pet)


def d_mandoos():
    X, Y = grid(H, W)
    r = rng(7201)
    LGT = unit3((-0.55, -0.62, 0.58))
    from designs_g import limewash

    # ---- wall: aqua-white lime plaster, warm sun from a window off to the left
    img = limewash('#E5ECE5', 7202, 0.03)
    img = img * (1 - 0.08 * sstep(560, 1330, Y))[..., None]
    # soft daylight from the upper left
    day = np.exp(-(((X - 120) / 700) ** 2 + ((Y - 200) / 900) ** 2))
    img = img * (0.95 + 0.08 * day)[..., None] + (day * 0.02)[..., None] * C('#FFE1B8')

    # ---- floor and Sadu rug in perspective
    WALL = 1330
    floor = ystops([(WALL, '#B9A58C'), (1600, '#8C7660')])
    img = comp(img, floor, sstep(WALL - 1, WALL + 2, Y))
    img = img * (1 - 0.16 * np.exp(-((Y - WALL) / 10) ** 2) * (Y > WALL - 20))[..., None]
    rug = sadu_rug(7203)
    hh, ww = rug.shape[:2]
    src = np.float32([[0, 0], [ww, 0], [ww, hh], [0, hh]])
    dst = np.float32([[54, 1366], [846, 1366], [1260, 1940], [-360, 1940]])
    Mx = cv2.getPerspectiveTransform(src, dst)
    rug_w = cv2.warpPerspective(rug, Mx, (W, H), flags=cv2.INTER_AREA)
    rug_a = cv2.warpPerspective(np.ones((hh, ww), F), Mx, (W, H), flags=cv2.INTER_LINEAR)
    rug_w = rug_w * (0.7 + 0.3 * sstep(1366, 1600, Y))[..., None] * 0.9
    img = shadow(img, rug_a, 0, 3, 3, 0.3)
    img = comp(img, rug_w, rug_a)

    # ---- the chest, a little left of centre
    CX0, CX1, BT, BB = 104, 656, 1090, 1414
    LX0, LX1, LT, LB = 90, 670, 1010, 1090
    TOPB = 974
    body = rect(CX0, BT, CX1, BB)
    lidf = M(lambda d, s: d.rounded_rectangle([LX0 * s, LT * s, LX1 * s, LB * s], radius=8 * s, fill=255))
    lidt = poly([(LX0 + 22, TOPB), (LX1 - 22, TOPB), (LX1 - 2, LT + 4), (LX0 + 2, LT + 4)])
    base = M(lambda d, s: d.rounded_rectangle([(LX0 + 6) * s, BB * s, (LX1 - 6) * s, (BB + 26) * s], radius=9 * s, fill=255))
    feet = M(lambda d, s: [ellipse(d, s, fx, BB + 44, 38, 25, fill=255) for fx in (140, 620)])
    chest = np.clip(body + lidf + lidt + base + feet, 0, 1)
    img = shadow(img, chest, 36, -8, 28, 0.3)
    contact = M(lambda d, s: ellipse(d, s, 390, BB + 64, 320, 20, fill=255))
    img = comp(img, np.zeros((H, W, 3), F) + C('#1B0E08'), blur(contact, 12) * 0.55)

    grain_h = streaks(7204, 22, 0.7, cells=60)
    teak = np.zeros((H, W, 3), F) + C('#5B3019')
    teak = teak * (0.84 + 0.3 * norm01(grain_h))[..., None]
    teak = teak * (1.1 - 0.24 * sstep(100, 700, X))[..., None]
    fn = normals(blur(feet, 6), 30)
    fsh = np.clip((fn * LGT).sum(2), 0, 1)
    img = comp(img, np.clip(teak * (0.5 + 0.7 * fsh)[..., None], 0, 1), feet)
    basec = teak * 0.92 + (np.exp(-((Y - BB - 6) / 6) ** 2) * 0.12)[..., None] * C('#FFD9A8')
    img = comp(img, np.clip(basec, 0, 1), base)
    seams = np.zeros((H, W), F)
    for sy in (BT + 108, BT + 216):
        seams = np.maximum(seams, np.exp(-((Y - sy) / 1.3) ** 2))
    bodyc = teak * (1 - 0.5 * seams)[..., None]
    for sy in (BT + 6, BT + 114, BT + 222):
        bodyc = bodyc + (np.exp(-((Y - sy) / 9) ** 2) * 0.07)[..., None] * C('#FFE0B0')
    img = comp(img, np.clip(bodyc, 0, 1), body)
    topc = np.zeros((H, W, 3), F) + C('#7A4526')
    topc = topc * (0.9 + 0.2 * norm01(streaks(7205, 1.2, 10, cells=50)))[..., None] * (1.08 - 0.2 * sstep(100, 700, X))[..., None]
    img = comp(img, np.clip(topc, 0, 1), lidt)
    lidc = teak * (0.96 + 0.18 * np.exp(-((Y - LT - 8) / 9) ** 2))[..., None] - (np.exp(-((Y - LB + 4) / 5) ** 2) * 0.1)[..., None]
    img = comp(img, np.clip(lidc, 0, 1), lidf)
    img = img * (1 - (0.38 * np.exp(-((Y - BT) / 5) ** 2) + 0.12 * np.exp(-((Y - BT) / 26) ** 2)) * body)[..., None]
    img = img * (1 - 0.25 * sstep(BB - 120, BB, Y) * body)[..., None]

    # ---- brass: strips framing three panels, repousse medallions, corner brackets, hasp and padlock
    PW = (CX1 - CX0) / 3
    strips = np.zeros((H, W), F)
    for (a0, b0, a1, b1) in ((CX0 + 10, BT + 12, CX1 - 10, BT + 22), (CX0 + 10, BB - 22, CX1 - 10, BB - 12),
                             (CX0 + 10, BT + 12, CX0 + 20, BB - 12), (CX1 - 20, BT + 12, CX1 - 10, BB - 12),
                             (CX0 + PW - 5, BT + 12, CX0 + PW + 5, BB - 12), (CX0 + 2 * PW - 5, BT + 12, CX0 + 2 * PW + 5, BB - 12),
                             (LX0 + 14, LT + 34, LX1 - 14, LT + 44)):
        strips = np.maximum(strips, rect(a0, b0, a1, b1))
    meds, pets = np.zeros((H, W), F), np.zeros((H, W), F)
    leaves = np.zeros((H, W), F)
    for k in range(3):
        mcx, mcy = CX0 + PW * (k + 0.5), (BT + BB) / 2 + (14 if k == 1 else 0)
        Rm = 50 if k != 1 else 44
        dm, pm_ = medallion(mcx, mcy, Rm)
        meds, pets = np.maximum(meds, dm), np.maximum(pets, pm_)
        for j in range(4):
            a = np.pi / 4 + j * np.pi / 2
            x0_, y0_ = mcx + np.cos(a) * (Rm + 10), mcy + np.sin(a) * (Rm + 10)
            leaves = np.maximum(leaves, poly(leaf_pts(x0_, y0_, mcx + np.cos(a) * (Rm + 52), mcy + np.sin(a) * (Rm + 52), 10)))
    def corner(cx, cy, sx, sy, L=70):
        pts = [(cx, cy), (cx + sx * L, cy)]
        for t in np.linspace(0, 1, 24):
            a = t * np.pi / 2
            pts.append((cx + sx * L * (1 - np.sin(a)) + sx * 10 * np.sin(a * 2), cy + sy * L * (1 - np.cos(a)) + sy * 10 * np.sin(a * 2)))
        pts.append((cx, cy + sy * L))
        return pts
    cps, holes = np.zeros((H, W), F), np.zeros((H, W), F)
    for (cx, cy, sx, sy) in ((CX0, BT, 1, 1), (CX1, BT, -1, 1), (CX0, BB, 1, -1), (CX1, BB, -1, -1)):
        cps = np.maximum(cps, poly(corner(cx, cy, sx, sy, 70)))
        holes = np.maximum(holes, M(lambda d, s, cx=cx, cy=cy, sx=sx, sy=sy: [ellipse(d, s, cx + sx * a, cy + sy * b, 3.6, 3.6, fill=255) for a, b in ((20, 20), (40, 12), (12, 40))]))
    HX = (CX0 + CX1) / 2
    hasp = poly([(HX - 22, LT + 20), (HX + 22, LT + 20), (HX + 22, BT + 44), (HX, BT + 74), (HX - 22, BT + 44)])
    hasp_hole = M(lambda d, s: d.rounded_rectangle([(HX - 7) * s, (BT + 28) * s, (HX + 7) * s, (BT + 52) * s], radius=4 * s, fill=255))
    plates = np.clip(np.maximum(np.maximum(strips, cps), np.maximum(meds, leaves)) + hasp, 0, 1) * (1 - holes)
    img = shadow(img, plates, 2, 4, 3, 0.45)
    rgb_, a_ = gold_render(plates, width=3.5, seed=7206, palette=PAL['brass'], rough=0.5)
    img = comp(img, rgb_, a_)
    # raised petals and bosses on the medallions
    rgb_, a_ = gold_render(pets, width=7, seed=7207, palette=PAL['brass'], rough=0.3)
    img = shadow(img, pets, 1, 2, 2, 0.35)
    img = comp(img, np.clip(rgb_ * 1.05, 0, 1), a_)
    eng = M(lambda d, s: [line(d, s, bez((cx + sx * 8, cy + sy * 56), (cx + sx * 18, cy + sy * 18), (cx + sx * 56, cy + sy * 8), 14), 1.2) for (cx, cy, sx, sy) in ((CX0, BT, 1, 1), (CX1, BT, -1, 1), (CX0, BB, 1, -1), (CX1, BB, -1, -1))])
    img = img * (1 - 0.35 * eng * cps)[..., None]
    img = comp(img, np.zeros((H, W, 3), F) + C('#2A170C'), hasp_hole * 0.9)
    st = Pile()
    for k in range(3):
        mcx, mcy = CX0 + PW * (k + 0.5), (BT + BB) / 2 + (14 if k == 1 else 0)
        st.add(mcx, mcy, 11, 11, 0, '#D4AE62', hs=0.9, gloss=0.95, pw=40)
    # nail heads along every strip
    def row(p0, p1, step, rr_=3.4):
        n = max(1, int(np.hypot(p1[0] - p0[0], p1[1] - p0[1]) // step))
        for k in range(n + 1):
            st.add(p0[0] + (p1[0] - p0[0]) * k / n, p0[1] + (p1[1] - p0[1]) * k / n, rr_, rr_, 0, '#C9A253', hs=0.9, gloss=0.85, pw=36)
    row((CX0 + 78, BT + 17), (CX1 - 78, BT + 17), 15)
    row((CX0 + 78, BB - 17), (CX1 - 78, BB - 17), 15)
    row((CX0 + 15, BT + 78), (CX0 + 15, BB - 78), 15)
    row((CX1 - 15, BT + 78), (CX1 - 15, BB - 78), 15)
    for dx in (CX0 + PW, CX0 + 2 * PW):
        row((dx, BT + 30), (dx, BB - 30), 15)
    row((LX0 + 70, LT + 39), (HX - 34, LT + 39), 15)
    row((HX + 34, LT + 39), (LX1 - 70, LT + 39), 15)
    row((LX0 + 30, LT + 14), (LX1 - 30, LT + 14), 22, 3.0)
    img = shadow(img, st.a, 1, 2, 1.6, 0.55)
    img = comp(img, np.clip(st.rgb, 0, 1), st.a)
    # padlock through the hasp
    lock_sh = M(lambda d, s: d.arc([(HX - 14) * s, (BT + 22) * s, (HX + 14) * s, (BT + 68) * s], 180, 360, fill=255, width=int(6 * s)))
    lock_b = M(lambda d, s: d.rounded_rectangle([(HX - 23) * s, (BT + 48) * s, (HX + 23) * s, (BT + 92) * s], radius=9 * s, fill=255))
    img = shadow(img, np.clip(lock_sh + lock_b, 0, 1), 3, 6, 4, 0.5)
    rgb_, a_ = gold_render(lock_sh, width=3, seed=7208, palette=PAL['brass'])
    img = comp(img, rgb_, a_)
    rgb_, a_ = gold_render(lock_b, width=6, seed=7209, palette=PAL['brass'])
    img = comp(img, rgb_, a_)
    kh = M(lambda d, s: (ellipse(d, s, HX, BT + 67, 4, 4, fill=255), d.polygon(P([(HX - 3, BT + 69), (HX + 3, BT + 69), (HX + 5, BT + 81), (HX - 5, BT + 81)], s), fill=255)))
    img = comp(img, np.zeros((H, W, 3), F) + C('#20120A'), kh)

    # ---- the bride's green thobe falling over the left end of the lid, hem worked in gold zari with a coin fringe
    XL, XR = 104, 330
    def hem_y(x):
        return 1170 + 40 * (1 - (x - XL) / (XR - XL)) + 8 * np.sin((x - XL) / 21.0)
    top_pts = [(XL - 4, TOPB + 18), (XL + 60, TOPB + 6), (XR - 30, TOPB + 10), (XR - 4, TOPB + 22)]
    drape_pts = top_pts + [(XR + 6, LT + 2)] + [(x, hem_y(x)) for x in np.linspace(XR + 8, XL - 12, 60)] + [(XL - 12, LT - 4)]
    cloth = poly(drape_pts)
    img = shadow(img, cloth, 10, 12, 10, 0.4)
    green = np.zeros((H, W, 3), F) + C('#17634A')
    depth = np.clip((Y - LT) / 170, 0, 1)
    ph = (X - XL) / 34.0 + 0.35 * np.sin((X - XL) / 57.0) + 0.6 * fbm(H, W, 5, 3, 7210)
    folds = 0.65 * np.cos(2 * np.pi * ph) + 0.35 * np.cos(2 * np.pi * ph * 2.1 + 1.1)
    amp = (0.15 + 0.85 * depth)
    lum = 0.86 + 0.24 * folds * amp - 0.12 * depth
    lum = lum + 0.25 * np.exp(-((Y - LT) / 9) ** 2) * (1 - 0.3 * folds)
    top_part = (Y < LT - 2).astype(F)
    lum = lum * (1 - top_part) + top_part * (1.12 + 0.06 * np.cos((X - XL) / 26.0 + 2 * fbm(H, W, 8, 2, 7211)) - 0.18 * sstep(LT - 40, LT - 2, Y) * 0)
    sheen = np.clip(folds, 0, 1) ** 5 * 0.2 * depth
    gc = green * lum[..., None] + sheen[..., None] * C('#9FE0C4')
    img = comp(img, np.clip(gc, 0, 1), cloth)
    seq = M(lambda d, s: [d.polygon(P(star_points(x0_ + (8 if (int((y0_ - LT) // 32) % 2) else 0), y0_, 4.8, 4, 0.35), s), fill=255) for x0_ in np.arange(XL + 14, XR - 6, 30) for y0_ in np.arange(LT + 24, 1240, 32) if y0_ < hem_y(x0_) - 44])
    seq = seq * cloth
    img = foil(img, seq, 'gold', width=1.4, seed=7212, sh=None)
    hy = hem_y(X)
    across = (hy - Y) / 30.0
    band = ((across > 0.02) & (across < 1.0)).astype(F) * cloth
    tri = (np.abs(((X - XL) / 18.0) % 1.0 - 0.5) * 2 < (1 - np.clip(across, 0, 1) * 1.1)).astype(F)
    zari = blur(band * np.maximum(tri * (across > 0.12) * (across < 0.86), (across < 0.12) | (across > 0.86)), 0.6)
    img = foil(img, zari, 'gold', width=2, seed=7213, sh=(0, 1, 1, 0.3))
    coins = Pile()
    cthr = []
    for x in np.arange(XL - 6, XR + 6, 15):
        y = hem_y(x)
        coins.add(x, y + 12, 5.4, 5.6, 0, '#D9B04C', hs=0.6, gloss=0.8, pw=30)
        cthr.append([(x, y - 1), (x, y + 7)])
    thr = M(lambda d, s: [line(d, s, q, 1.2) for q in cthr])
    img = paint(img, thr, '#B8902E', 0.9)
    img = shadow(img, coins.a, 2, 4, 2.5, 0.45)
    img = comp(img, np.clip(coins.rgb, 0, 1), coins.a)

    # ---- gold on the lid: stacked bangles, and a necklace hung over the front edge
    for k, (bx, by) in enumerate(((418, 1002), (422, 995), (416, 988))):
        ring = np.clip(M(lambda d, s, bx=bx, by=by: ellipse(d, s, bx, by, 38, 10.5, fill=255)) - M(lambda d, s, bx=bx, by=by: ellipse(d, s, bx, by - 1, 32, 7, fill=255)), 0, 1)
        img = shadow(img, ring, 2, 3, 2.5, 0.4)
        img = foil(img, ring, 'gold', width=2.4, seed=7220 + k, sh=None)
    ch = Pile()
    p0, p1 = (478, LT + 1), (612, LT + 3)
    q = [(p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t + 58 * 4 * t * (1 - t)) for t in np.linspace(0, 1, 40)]
    pp = resample(q, 5.2)
    for k in range(len(pp) - 1):
        a = np.arctan2(pp[k + 1][1] - pp[k][1], pp[k + 1][0] - pp[k][0])
        ch.add(pp[k][0], pp[k][1], 3.4, 2.0 if k % 2 else 1.4, a, '#D8B24E', hs=0.8, gloss=0.9, pw=30)
    lo = max(pp, key=lambda v: v[1])
    img = shadow(img, ch.a, 2, 4, 2.5, 0.45)
    img = comp(img, np.clip(ch.rgb, 0, 1), ch.a)
    pend = poly([(lo[0], lo[1] + 2), (lo[0] + 15, lo[1] + 22), (lo[0], lo[1] + 46), (lo[0] - 15, lo[1] + 22)])
    img = shadow(img, pend, 2, 5, 3, 0.45)
    img = foil(img, pend, 'gold', width=4, seed=7225, sh=None)
    gm = Pile()
    gm.add(lo[0], lo[1] + 24, 6.5, 8.5, 0, '#B3122E', hs=0.9, gloss=0.95, pw=40)
    for k in range(6):
        gm.add(lo[0] - 15 + k * 6, lo[1] + 50 + (3 if k % 2 else 0), 2.4, 2.4, 0, '#D8B24E', hs=0.7, gloss=0.8, pw=30)
    img = comp(img, np.clip(gm.rgb, 0, 1), gm.a)

    # ---- silver mirash (rosewater sprinkler) standing on the rug beside the chest
    mx_, base_y = 742, 1500
    hgt_ = 370
    top = base_y - hgt_
    sc = hgt_ / 264.0
    raw = [(0, 0.0), (3, 4.5), (8, 6.5), (14, 4.0), (16, 4.5), (22, 10), (32, 15), (44, 15.5), (52, 11), (57, 7.8), (64, 7.0), (120, 7.4), (148, 9.0),
           (164, 12.5), (171, 17), (181, 30), (195, 40), (209, 45), (221, 44), (231, 38), (239, 27), (245, 16), (248, 12.5), (251, 13), (255, 21), (260, 27), (264, 27.5)]
    prof = [(top + a * sc, b * sc) for a, b in raw]
    m_, Nn, S = revolve(mx_, prof)
    cast = M(lambda d, s: ellipse(d, s, mx_ + 34, base_y + 4, 62, 10, fill=255))
    img = comp(img, np.zeros((H, W, 3), F) + C('#1B0E08'), blur(cast, 7) * 0.5)
    img = shadow(img, m_, 28, -6, 16, 0.22)
    sil = metal_shade(Nn, SILVER, LGT, amb=0.3, k=0.6, env=0.25, sp=1.0, pw=70)
    sil = sil * (1 - 0.32 * np.clip(-S - 0.3, 0, 1))[..., None] + (np.clip(-S - 0.45, 0, 1) * 0.2)[..., None] * C('#8A4A2A')
    sil = sil * (1 - 0.28 * np.clip(Nn[..., 1], 0, 1))[..., None] + (np.clip(Nn[..., 1], 0, 1) ** 2 * 0.15)[..., None] * C('#B03A30')
    yy_ = (Y - top) / sc
    leafband = ((yy_ > 192) & (yy_ < 224)).astype(F) * (np.abs(((S + 1) * 7 + (yy_ - 192) / 32.0) % 1.0 - 0.5) < 0.12)
    rings = (np.abs(((yy_ - 70) % 22) - 11) < 0.9).astype(F) * (yy_ > 70) * (yy_ < 150)
    holes_ = ((yy_ > 24) & (yy_ < 46)).astype(F) * (np.abs(((S + 1) * 4) % 1.0 - 0.5) < 0.16) * (np.abs(((yy_ - 24) / 7) % 1.0 - 0.5) < 0.28)
    sil = sil * (1 - (0.28 * leafband + 0.25 * rings + 0.5 * holes_) * m_)[..., None]
    img = comp(img, np.clip(sil, 0, 1), m_)
    # a string of jasmine buds tied round its neck
    buds = Pile()
    for k, t in enumerate(np.linspace(0.06, 0.94, 15)):
        a = np.pi * t
        buds.add(mx_ + np.cos(a) * 15 * sc, top + 158 * sc + np.sin(a) * 9 * sc + 4 * t, 4.8, 3.6, a + np.pi / 2, '#FFFBF0', hs=0.5, gloss=0.15, pw=10)
    for k in range(7):
        buds.add(mx_ - 13 * sc - k * 1.5, top + 166 * sc + k * 11, 4.8, 3.5, 1.5, '#FFFBF0', hs=0.5, gloss=0.15, pw=10)
    img = shadow(img, buds.a, 2, 3, 2, 0.3)
    img = comp(img, np.clip(buds.rgb, 0, 1), buds.a)

    # ---- jasmine flowers on the lid and the rug
    js = Pile()
    for (fx, fy, R_, rot) in ((470, 994, 13, 0.3), (362, 1000, 11, 1.1), (560, 988, 12, 0.7), (626, 998, 10, 2.1),
                              (90, 1520, 16, 0.4), (520, 1546, 15, 1.4), (300, 1566, 14, 2.0), (660, 1574, 13, 0.9), (180, 1590, 12, 2.6), (830, 1556, 14, 1.9)):
        jasmine(js, fx, fy, R_, rot, tilt=0.62)
    img = shadow(img, js.a, 2, 4, 2.5, 0.3)
    img = comp(img, np.clip(js.rgb, 0, 1), js.a)

    return finish(img, 0.14, 0.01, 7290)


# ------------------------------------------------------------------ Egyptian: grandma's cross-stitch, a qolla of flowers worked in a wooden hoop, a border still being stitched below
CS = 9  # one stitch = one Aida square, px
THREAD = {'R': '#A93A52', 'r': '#D86A84', 'p': '#F2AEBE', 'g': '#5E8C5E', 'G': '#3F6B45', 'l': '#8DB57F', 'b': '#5585C0', 'B': '#2F5A94',
          's': '#9FC3E8', 'y': '#E8BE5C', 't': '#C46A45', 'T': '#9A4B31', 'h': '#E09A6C', 'k': '#5A3A2A', 'w': '#FFF6F0'}
ROSE = ['.prr.', 'prrRr', 'rRprR', 'rrRRr', '.rRr.']
FMN = ['.s.', 'sys', '.s.']


def qolla_motif():
    """Cells {(i, j): colour key}: a stitched qolla jug holding a posy, with a heart either side. j grows downward."""
    cells = {}
    def put_(i, j, k):
        cells[(i, j)] = k
    def seg(i0, j0, i1, j1, k):
        n = max(abs(i1 - i0), abs(j1 - j0), 1)
        for t in range(n + 1):
            put_(int(round(i0 + (i1 - i0) * t / n)), int(round(j0 + (j1 - j0) * t / n)), k)
    def pat(ci, cj, rows, keys=None):
        h_, w_ = len(rows), len(rows[0])
        for j, rowt in enumerate(rows):
            for i, ch in enumerate(rowt):
                if ch != '.':
                    put_(ci - w_ // 2 + i, cj - h_ // 2 + j, (keys or {}).get(ch, ch))
    roses = [(-6, -8), (0, -11), (6, -8), (-4, -16), (4, -16), (0, -20), (-10, -13), (10, -13)]
    fmns = [(-11, -7), (11, -7), (-8, -19), (8, -19), (-13, -17), (13, -17), (-3, -5), (3, -5), (0, -15)]
    buds = [(-4, -22), (4, -22), (-14, -11), (14, -11), (-10, -21), (10, -21)]
    for (i, j) in roses + fmns + buds:
        if j > -12:
            seg(0, -3, i, j, 'g')
    for (i, j) in buds:
        seg(0, -10, i, j + 1, 'g')
    # leaves all round the posy
    for (i, j, di, dj) in ((-8, -4, -1, 1), (8, -4, 1, 1), (-13, -9, -1, 1), (13, -9, 1, 1), (-12, -15, -1, -1), (12, -15, 1, -1),
                           (-7, -13, -1, -1), (7, -13, 1, -1), (-2, -8, -1, 1), (2, -8, 1, 1), (-7, -22, -1, -1), (7, -22, 1, -1),
                           (-15, -14, -1, 1), (15, -14, 1, 1), (-2, -24, -1, -1), (2, -24, 1, -1)):
        put_(i, j, 'l'); put_(i + di, j, 'g'); put_(i + di, j + dj, 'G'); put_(i + 2 * di, j + dj, 'l')
    for (i, j) in buds:
        put_(i, j, 'r'); put_(i, j - 1, 'p'); put_(i - 1, j, 'p'); put_(i, j + 1, 'G')
    for (i, j) in fmns:
        pat(i, j, FMN)
        for di, dj in ((1, 1), (-1, -1), (1, -1), (-1, 1)):
            put_(i + di, j + dj, 'b')
    for (i, j) in roses:
        pat(i, j, ROSE)
    # the qolla: rim, neck, round belly with a blue band, foot
    for i in range(-4, 5):
        put_(i, -2, 'T')
    for j in (-1, 0, 1):
        for i in range(-2, 3):
            put_(i, j, 'h' if i == -2 else 't')
    for j in range(2, 15):
        hw = int(round(8.4 * np.sqrt(max(0.0, 1 - ((j - 8.0) / 7.0) ** 2))))
        for i in range(-hw, hw + 1):
            k = 'h' if i < -hw * 0.45 else ('T' if i > hw * 0.68 else 't')
            if j in (6, 10):
                k = 'B'
            elif j in (7, 8, 9):
                k = 'y' if (abs(i) + (j - 7)) % 4 == 0 else 'b'
            elif j == 12 and i % 2 == 0 and abs(i) < hw:
                k = 'h'
            put_(i, j, k)
    for i in range(-4, 5):
        put_(i, 15, 'T')
        put_(i, 16, 'T')
    # little hearts either side
    heart = ['.x.x.', 'xxxxx', 'xxxxx', '.xxx.', '..x..']
    for ox_ in (-19, 15):
        for j, rowt in enumerate(heart):
            for i, ch in enumerate(rowt):
                if ch == 'x':
                    put_(ox_ + i, 3 + j, 'r' if (i, j) in ((1, 1), (1, 0)) else 'R')
    return cells


def border_motif(n_rep):
    """A stitched border: little hearts and four-petal flowers."""
    cells = {}
    flower = ['.s.', 'sys', '.s.']
    heart = ['x.x', 'xxx', '.x.']
    for k in range(n_rep):
        x0 = k * 7
        pat = flower if k % 2 == 0 else heart
        for j, rowt in enumerate(pat):
            for i, ch in enumerate(rowt):
                if ch != '.':
                    cells[(x0 + 2 + i, 1 + j)] = {'s': 'b', 'y': 'y', 'x': 'R'}[ch]
        cells[(x0 + 5, 2)] = 'g'
        cells[(x0 + 6, 2)] = 'l'
    return cells


def stitches(img, cells, ox, oy, seed, half=()):
    """Render cross stitches: cell (i, j) covers [ox + i*CS, ox + (i+1)*CS) x [oy + j*CS, ...). Cells in `half` get only the first leg."""
    r = rng(seed)
    X, Y = grid(H, W)
    tints = {c: 0.94 + 0.1 * r.random() for c in cells}
    for leg in (0, 1):
        def fn(d, s):
            for (i, j), k in cells.items():
                if leg == 1 and (i, j) in half:
                    continue
                x0, y0 = ox + i * CS, oy + j * CS
                c = np.array(C(THREAD[k]), F) * tints[(i, j)]
                col = tuple(int(v * 255) for v in np.clip(c, 0, 1)) + (255,)
                if leg == 0:
                    a, b = (x0 + 1.3, y0 + 1.3), (x0 + CS - 1.3, y0 + CS - 1.3)
                else:
                    a, b = (x0 + CS - 1.3, y0 + 1.3), (x0 + 1.3, y0 + CS - 1.3)
                d.line(P([a, b], s), fill=col, width=int(3.3 * s))
                for q in (a, b):
                    d.ellipse([(q[0] - 1.5) * s, (q[1] - 1.5) * s, (q[0] + 1.5) * s, (q[1] + 1.5) * s], fill=col)
        rgb_, a_ = rgba(fn, 3)
        hgt = blur(a_, 1.0)
        n = normals(hgt, 3.4)
        lt = np.clip((n * unit3((-0.5, -0.6, 0.62))).sum(2), 0, 1)
        twist = 0.9 + 0.1 * np.sin(((X + Y) if leg == 0 else (X - Y)) * 1.7)
        rgb_ = rgb_ * (0.64 + 0.5 * lt)[..., None] * twist[..., None]
        img = shadow(img, a_, 1, 1, 0.9, 0.3)
        img = comp(img, np.clip(rgb_, 0, 1), a_)
    return img


def spool(img, cx, cy, ang, L, R, col, seed, tail=None):
    """A wooden spool of thread lying on its side, seen from above, with an optional loose end trailing off it."""
    ca, sa = np.cos(ang), np.sin(ang)
    X, Y = grid(H, W)
    u = (X - cx) * ca + (Y - cy) * sa
    v = -(X - cx) * sa + (Y - cy) * ca
    fl = 13
    body = np.clip((L / 2 - fl - np.abs(u)) * 1.5, 0, 1) * np.clip((R - np.abs(v)) * 1.5, 0, 1)
    flange = np.clip((L / 2 - np.abs(u)) * 1.5, 0, 1) * (np.abs(u) > L / 2 - fl - 1) * np.clip((R + 7 - np.abs(v)) * 1.5, 0, 1)
    allm = np.clip(body + flange, 0, 1)
    img = shadow(img, allm, 5, 8, 6, 0.35)
    cyl = np.cos(np.clip(v / (R + 7), -1, 1) * np.pi / 2)
    turns = 0.93 + 0.07 * np.sin(u * 2.4 + 0.3 * np.sin(v * 0.4))
    th = np.array(C(col), F) * ((0.5 + 0.62 * cyl) * turns * (1 - 0.18 * np.clip(v / R, 0, 1)))[..., None]
    th = th + (np.clip(cyl, 0, 1) ** 12 * 0.14 * np.exp(-((v + R * 0.35) / (R * 0.25)) ** 2))[..., None]
    img = comp(img, np.clip(th, 0, 1), body)
    wd = np.zeros((H, W, 3), F) + C('#D9B587')
    wd = wd * ((0.55 + 0.6 * cyl) * (0.94 + 0.06 * np.sin(v * 0.9 + fbm(H, W, 20, 2, seed) * 4)))[..., None]
    img = comp(img, np.clip(wd, 0, 1), flange)
    if tail:
        tm = M(lambda d, s: line(d, s, tail, 2.4))
        img = shadow(img, tm, 1, 2, 1.5, 0.28)
        img = paint(img, tm, col, 1.0)
    return img


def d_tatreez():
    X, Y = grid(H, W)
    r = rng(7301)
    HX, HY, R_OUT, R_IN = 454, 300, 228, 201

    # ---- cream Aida cloth: little woven squares with holes at the corners, softly creased
    gx, gy = X % CS, Y % CS
    hx, hy = np.minimum(gx, CS - gx), np.minimum(gy, CS - gy)
    hole = np.exp(-(hx ** 2 + hy ** 2) / 1.1)
    wx = 0.5 + 0.5 * np.cos(2 * np.pi * (gx / CS) * 2)
    wy = 0.5 + 0.5 * np.cos(2 * np.pi * (gy / CS) * 2)
    lum = 1 - 0.085 * hole - 0.02 * (wx * (1 - wy)) - 0.015 * (wy * (1 - wx)) + 0.03 * (fbm(H, W, 220, 2, 7302) - 0.5)
    img = np.zeros((H, W, 3), F) + C('#F3EBDB')
    img = img * lum[..., None]
    dist = np.hypot(X - HX, Y - HY)
    inside = (dist < R_IN).astype(F)
    creases = fbm(H, W, 3, 4, 7303) - 0.5
    ang = np.arctan2(Y - HY, X - HX)
    pull = np.cos(ang * 11 + 1.0) * np.exp(-((dist - R_OUT) / 55) ** 2) * (dist > R_OUT)
    img = img * (1 + (0.06 * creases + 0.022 * pull) * (1 - inside))[..., None]
    img = img * (1 + 0.028 * inside * (1 - dist / R_IN))[..., None]
    img = img * (1 - 0.05 * sstep(800, 1600, Y))[..., None]

    # ---- the stitched posy inside the hoop
    img = stitches(img, qolla_motif(), 450, 333, 7304)

    # ---- the beech hoop and its brass screw
    ring = np.clip(M(lambda d, s: ellipse(d, s, HX, HY, R_OUT, R_OUT, fill=255)) - M(lambda d, s: ellipse(d, s, HX, HY, R_IN, R_IN, fill=255)), 0, 1)
    tabs = M(lambda d, s: d.rounded_rectangle([(HX - 30) * s, (HY - R_OUT - 34) * s, (HX + 30) * s, (HY - R_OUT + 12) * s], radius=6 * s, fill=255))
    gap = rect(HX - 3, HY - R_OUT - 36, HX + 3, HY - R_OUT + 14)
    hoop = np.clip(ring + tabs, 0, 1) * (1 - gap)
    img = shadow(img, hoop, 9, 12, 12, 0.3)
    img = shadow(img, hoop, 2, 3, 3, 0.22)
    rm_, hw2 = (R_OUT + R_IN) / 2, (R_OUT - R_IN) / 2
    prof = np.sqrt(np.clip(1 - ((dist - rm_) / hw2) ** 2, 0, 1)) * ring
    tab_h = blur(tabs, 4) * (1 - ring)
    hgt = np.maximum(prof, tab_h)
    nrm = normals(blur(hgt, 0.8), 14)
    lt = np.clip((nrm * unit3((-0.5, -0.65, 0.58))).sum(2), 0, 1)
    gr_ = 0.5 + 0.5 * np.sin(dist * 0.85 + 7 * fbm(H, W, 10, 3, 7305))
    fleck = fbm(H, W, 120, 2, 7306)
    wood = np.zeros((H, W, 3), F) + C('#E2C08E')
    woodc = wood * (0.9 + 0.1 * gr_ + 0.06 * (fleck - 0.5))[..., None] * (0.58 + 0.55 * lt)[..., None]
    sp = np.clip((nrm * unit3((-0.3, -0.5, 0.81))).sum(2), 0, 1) ** 24 * 0.16
    woodc = woodc + sp[..., None]
    img = comp(img, np.clip(woodc, 0, 1), hoop)
    sx0, sy0 = HX, HY - R_OUT - 11
    screw = M(lambda d, s: d.rounded_rectangle([(sx0 - 46) * s, (sy0 - 4.5) * s, (sx0 + 46) * s, (sy0 + 4.5) * s], radius=3 * s, fill=255))
    nut = M(lambda d, s: d.rounded_rectangle([(sx0 + 40) * s, (sy0 - 12) * s, (sx0 + 58) * s, (sy0 + 12) * s], radius=5 * s, fill=255))
    head = M(lambda d, s: d.rounded_rectangle([(sx0 - 58) * s, (sy0 - 10) * s, (sx0 - 44) * s, (sy0 + 10) * s], radius=4 * s, fill=255))
    hw_ = np.clip(screw + nut + head, 0, 1)
    img = shadow(img, hw_, 3, 5, 3, 0.4)
    img = foil(img, hw_, 'brass', width=3, seed=7307, sh=None)
    knurl = (np.abs(((Y - sy0) / 3.0) % 1.0 - 0.5) < 0.18).astype(F) * nut
    img = img * (1 - 0.3 * knurl)[..., None]

    # ---- a border being stitched along the bottom; the needle is still threaded
    BY, bx0 = 1431, 108
    bcells = border_motif(12)
    NDONE = 60
    done = {k: v for k, v in bcells.items() if k[0] < NDONE}
    halfs = {k for k in done if k[0] >= NDONE - 3}
    img = stitches(img, done, bx0, BY, 7310, half=halfs)
    def back(d, s):
        for jrow in (0, 5):
            for i in range(1, NDONE + 1, 2):
                x0, y0 = bx0 + i * CS, BY + jrow * CS + CS / 2
                d.line(P([(x0 - CS + 1.6, y0), (x0 + CS - 1.6, y0)], s), fill=255, width=int(2.6 * s))
    bm = M(back)
    img = shadow(img, bm, 1, 1, 0.8, 0.3)
    nb = normals(blur(bm, 0.9), 3)
    img = comp(img, np.zeros((H, W, 3), F) + C(THREAD['G']) * (0.7 + 0.45 * np.clip((nb * unit3((-0.5, -0.6, 0.62))).sum(2), 0, 1))[..., None], bm)
    ex, ey = bx0 + (NDONE - 1) * CS + CS - 1, BY + 2 * CS + 1
    nx0, ny0, nx1, ny1 = 668, 1372, 800, 1300
    thread = bez3((ex, ey), (ex + 50, ey + 96), (nx0 - 110, ny0 + 50), (nx0 - 2, ny0 + 1), 60)
    tm = M(lambda d, s: line(d, s, thread, 2.8))
    img = shadow(img, tm, 2, 3, 2, 0.3)
    img = paint(img, tm, THREAD['r'], 1.0)
    img = img + (M(lambda d, s: line(d, s, [(x - 0.6, y - 0.8) for x, y in thread], 0.9)) * 0.14)[..., None]
    L_ = np.hypot(nx1 - nx0, ny1 - ny0)
    ux, uy = (nx1 - nx0) / L_, (ny1 - ny0) / L_
    vx, vy = -uy, ux
    needle_pts = [(nx0 + vx * 2.8, ny0 + vy * 2.8), (nx1 - ux * 18 + vx * 2.3, ny1 - uy * 18 + vy * 2.3), (nx1, ny1), (nx1 - ux * 18 - vx * 2.3, ny1 - uy * 18 - vy * 2.3), (nx0 - vx * 2.8, ny0 - vy * 2.8)]
    nm = poly(needle_pts)
    eye = M(lambda d, s: ellipse(d, s, nx0 + ux * 9, ny0 + uy * 9, 4.2, 1.2, fill=255))
    nm = np.clip(nm - eye, 0, 1)
    img = shadow(img, nm, 3, 5, 3, 0.35)
    img = foil(img, nm, 'silver', width=2, seed=7311, sh=None)

    # ---- floss skeins on the left, gold embroidery scissors on the right
    img = spool(img, 214, 1532, -0.28, 128, 30, '#E58FA3', 7320, tail=bez3((262, 1518), (330, 1500), (370, 1560), (430, 1546), 40))
    img = spool(img, 330, 1584, 0.2, 120, 28, '#8DB2DE', 7321)
    img = spool(img, 136, 1596, 0.05, 116, 27, '#9CC08C', 7322)
    sc_cx, sc_cy, sc_a = 676, 1530, -0.42
    ca, sa = np.cos(sc_a), np.sin(sc_a)
    def T_(x, y):
        return (sc_cx + x * ca - y * sa, sc_cy + x * sa + y * ca)
    blade1 = [T_(x, y) for x, y in ((0, -4), (92, -2), (132, 0), (92, 5), (0, 6))]
    blade2 = [T_(x, y) for x, y in ((0, 4), (92, 2), (128, -1), (92, -6), (0, -6))]
    def loops(d, s):
        for (lx, ly, rx_) in ((-46, -22, 22), (-46, 24, 22)):
            cx_, cy_ = T_(lx, ly)
            d.ellipse([(cx_ - rx_) * s, (cy_ - rx_) * s, (cx_ + rx_) * s, (cy_ + rx_) * s], outline=255, width=int(7 * s))
        line(d, s, [T_(-26, -14), T_(4, -3)], 8)
        line(d, s, [T_(-26, 16), T_(4, 3)], 8)
    sm = np.clip(poly(blade1) + poly(blade2) + M(loops), 0, 1)
    img = shadow(img, sm, 6, 9, 6, 0.35)
    img = foil(img, sm, 'gold', width=3, seed=7312, sh=None)
    piv = Pile()
    pcx, pcy = T_(2, 0)
    piv.add(pcx, pcy, 5.5, 5.5, 0, '#E2C27A', hs=0.9, gloss=0.9, pw=40)
    img = comp(img, np.clip(piv.rgb, 0, 1), piv.a)

    return finish(img, 0.12, 0.008, 7390)
