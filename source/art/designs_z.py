"""Invitation backgrounds, part Z: an Alexandrian floor mosaic of two doves drinking from a gold kantharos, in a
guilloche frame with a Nile lotus-and-bud frieze (Egyptian; wedding, katb), pressed Kuwaiti spring flowers (arfaj,
the national flower, with qahwiyan daisies and red shiqara) mounted with paper tape on a herbarium sheet (Kuwaiti;
sebou, engagement), and afternoon sun through an arched window onto an Emirati mud-plaster wall, with date-palm
fronds in its shade and a woven palm fan hanging on a peg (Emirati; graduation, gathering)."""
import numpy as np
import cv2
from kit import *  # noqa: F401,F403
from kit import H, W, C, F, P, M, fbm, blur, comp, grid, rng, hexc, ramp, norm01, normals, finish, bez, bez3, line, leaf_pts, lambert, spec, plaster, shift, shadow, rgba, ellipse
from designs_b import paper
from designs_s import Press


def z_clip(a):
    return np.clip(a, 0, 1)


def z_fill(col):
    return np.zeros((H, W, 3), F) + (C(col) if isinstance(col, str) else np.array(col, F))


def z_smooth(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def z_curve(pts, n=16, closed=True):
    """Catmull-Rom curve through the points (a smooth outline from a few control points)."""
    p = np.array(pts, F)
    if closed:
        p = np.vstack([p[-1:], p, p[:2]])
    else:
        p = np.vstack([p[:1], p, p[-1:]])
    out = []
    for i in range(1, len(p) - 2):
        p0, p1, p2, p3 = p[i - 1], p[i], p[i + 1], p[i + 2]
        for t in np.linspace(0, 1, n, endpoint=False):
            t2, t3 = t * t, t * t * t
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    if not closed:
        out.append(p[-2])
    return [tuple(v) for v in out]


def z_xf(pts, ox, oy, flip=1, rot=0.0, sc=1.0):
    """Place local points (facing right, origin at the feet) on the card: mirror, turn and move."""
    c, s = np.cos(rot), np.sin(rot)
    out = []
    for x, y in pts:
        x, y = x * sc, y * sc
        x, y = x * c - y * s, x * s + y * c
        out.append((ox + flip * x, oy + y))
    return out


# ------------------------------------------------------------------ mosaic engine
# A picture is painted as flat "classes" (each with a tessera size and a material); every connected piece of a class
# is laid with tesserae in rows that follow its outline (opus vermiculatum), then each tessera is one stone or glass
# colour, set in grout, with its own small tilt catching the light.
class Mos:
    STONE, GLASS, GOLD = 0, 1, 2

    def __init__(self, bg, size, mat=0):
        self.cls = np.zeros((H, W), np.int32)
        self.col = z_fill(bg)
        self.props = [(float(size), mat, 0.035)]

    def put(self, mask, col, size, mat=0, jit=0.035):
        """Paint a class over mask; col is a hex colour or a full (H, W, 3) colour field read inside the mask."""
        k = len(self.props)
        self.props.append((float(size), mat, jit))
        m = mask > 0.5
        self.cls[m] = k
        self.col[m] = C(col) if isinstance(col, str) else col[m]
        return k

    @staticmethod
    def _seeds(m, s, r):
        """Tile centres for one region (uint8 mask in a crop): rows at half a tile, 1.5 tiles... from its edge."""
        d = cv2.distanceTransform(m, cv2.DIST_L2, 5)
        dmax = float(d.max())
        pts = []
        levels = [(k + 0.5) * s for k in range(int(dmax / s + 0.5) + 1)]
        if dmax < 0.5 * s:
            levels = [dmax * 0.55]
        for lev in levels:
            lv = (d > lev).astype(np.uint8)
            if not lv.any():
                break
            cs, _ = cv2.findContours(lv, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
            for c in cs:
                c = c[:, 0, :].astype(F)
                if len(c) < 4:
                    pts.append(c.mean(0)[None])
                    continue
                cc = np.vstack([c, c[:1]])
                seg = np.hypot(*np.diff(cc, axis=0).T)
                L = float(seg.sum())
                n = max(1, int(round(L / s)))
                t = (np.arange(n) + r.random()) * L / n
                cum = np.concatenate([[0.0], np.cumsum(seg)])
                i = np.clip(np.searchsorted(cum, t, side='right') - 1, 0, len(seg) - 1)
                f = ((t - cum[i]) / np.maximum(seg[i], 1e-6))[:, None]
                pts.append(cc[i] + (cc[i + 1] - cc[i]) * f)
        p = np.vstack(pts) if pts else np.zeros((0, 2), F)
        p = p + r.normal(0, 0.11 * s, p.shape)
        h, w = m.shape
        p[:, 0] = np.clip(p[:, 0], 0, w - 1)
        p[:, 1] = np.clip(p[:, 1], 0, h - 1)
        # fill any gap the rows left (narrow necks, sharp corners)
        for _ in range(3):
            src = np.full((h, w), 255, np.uint8)
            src[p[:, 1].astype(int), p[:, 0].astype(int)] = 0
            dd = cv2.distanceTransform(src, cv2.DIST_L2, 5) * (m > 0)
            peak = (dd >= cv2.dilate(dd, np.ones((int(s) | 1, int(s) | 1), np.uint8))) & (dd > 0.8 * s)
            ys, xs = np.nonzero(peak)
            if not len(xs):
                break
            p = np.vstack([p, np.stack([xs, ys], 1).astype(F)])
        return p

    def render(self, seed, light=(-0.55, -0.62, 0.56), grout=None, gk=0.5):
        r = rng(seed)
        T = np.full((H, W), -1, np.int64)
        seeds_col, tile_mat, tile_jit = [], [], []
        nt = 0
        for k, (s, mat, jit) in enumerate(self.props):
            cm = (self.cls == k).astype(np.uint8)
            if not cm.any():
                continue
            n, lab, stats, _ = cv2.connectedComponentsWithStats(cm, connectivity=4)
            for j in range(1, n):
                x, y, w, h, area = stats[j]
                x0, y0, x1, y1 = max(0, x - 2), max(0, y - 2), min(W, x + w + 2), min(H, y + h + 2)
                m = (lab[y0:y1, x0:x1] == j).astype(np.uint8)
                if area < 3:
                    continue
                p = self._seeds(m, s, r)
                if not len(p):
                    continue
                src = np.full(m.shape, 255, np.uint8)
                pi = np.round(p).astype(int)
                pi[:, 0] = np.clip(pi[:, 0], 0, m.shape[1] - 1)
                pi[:, 1] = np.clip(pi[:, 1], 0, m.shape[0] - 1)
                src[pi[:, 1], pi[:, 0]] = 0
                _, lb = cv2.distanceTransformWithLabels(src, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
                zy, zx = np.nonzero(src == 0)              # raster order = label order
                nz = len(zx)
                sub = T[y0:y1, x0:x1]
                sub[m > 0] = nt + lb[m > 0] - 1
                cy = np.clip(zy + y0, 0, H - 1)
                cx = np.clip(zx + x0, 0, W - 1)
                seeds_col.append(self.col[cy, cx])
                tile_mat += [mat] * nz
                tile_jit += [jit] * nz
                nt += nz
        cols = np.vstack(seeds_col).astype(F)
        tile_mat = np.array(tile_mat)
        tile_jit = np.array(tile_jit, F)
        # every stone a little different
        v = 1 + r.normal(0, 1, nt).astype(F) * tile_jit
        hue = r.normal(0, 1, (nt, 3)).astype(F) * tile_jit[:, None] * 0.35
        cols = np.clip(cols * v[:, None] + hue, 0, 1)
        g = tile_mat == self.GOLD
        cols[g] = np.clip(cols[g] * (1 + r.normal(0, 0.10, g.sum()).astype(F))[:, None], 0, 1)
        Tc = np.maximum(T, 0)
        base = cols[Tc]
        # grout lines between tesserae, and each tessera's rounded edge and tilt
        edge = np.zeros((H, W), bool)
        edge[:, 1:] |= T[:, 1:] != T[:, :-1]
        edge[1:, :] |= T[1:, :] != T[:-1, :]
        dist = cv2.distanceTransform((~edge).astype(np.uint8), cv2.DIST_L2, 3).astype(F)
        gm = z_clip(1.05 - dist / 0.95)
        hgt = z_smooth(dist / 1.7)
        n = normals(blur(hgt, 0.5), 1.0)
        tilt = r.normal(0, 1, (nt, 2)).astype(F) * np.where(tile_mat == self.GOLD, 0.14, np.where(tile_mat == self.GLASS, 0.07, 0.045))[:, None]
        n = n + np.dstack([tilt[Tc, 0], tilt[Tc, 1], np.zeros((H, W), F)])
        n = n / np.linalg.norm(n, axis=2, keepdims=True)
        Lv = np.array(light, F) / np.linalg.norm(light)
        dif = np.clip((n * Lv).sum(2), 0, 1) / Lv[2]
        shade = 1 + 0.42 * (dif - 1)
        sp = spec(n, light, 90)
        matm = tile_mat[Tc]
        ks = np.where(matm == self.GOLD, 0.75, np.where(matm == self.GLASS, 0.22, 0.05)).astype(F)
        grain = 1 + 0.05 * (fbm(H, W, 220, 2, seed + 7) - 0.5)
        img = base * (shade * grain)[..., None] + (sp * ks)[..., None] * C('#FFF3DA')
        gc = blur(base, 3) * 0.45 + 0.55 * (C(grout) if grout else blur(base, 3) * 0.5)
        img = comp(img, gc, gm * gk)
        return z_clip(img)


# ------------------------------------------------------------------ Egyptian: «فسيفساء إسكندرية»
def mz_dove(drink):
    """A rock dove facing right, feet on the perch at the origin; parts as local point lists."""
    body = z_curve([(-46, -50), (-26, -70), (0, -78), (22, -74), (38, -62), (40, -44), (28, -26), (8, -18), (-16, -20), (-38, -30), (-50, -40)], 10)
    tail = [(-40, -58), (-92, -50), (-104, -42), (-100, -31), (-90, -27), (-44, -36)]
    wing = z_curve([(20, -66), (-4, -74), (-36, -68), (-66, -56), (-90, -44), (-66, -38), (-36, -35), (-8, -35), (14, -42), (24, -54)], 10)
    head = (50, -50) if drink else (30, -98)
    neck_a = (22, -62)
    return {'body': body, 'tail': tail, 'wing': wing, 'head': head, 'neck': neck_a}


def d_fusayfisa(seed=121):
    mo = Mos('#1B1D24', 12)
    x, y = grid(H, W)
    S6, S8 = 6.2, 8.0

    # ---- the frame: a two-strand guilloche between cream fillets, with rosettes in the corners
    X0, Y0, X1, Y1, BW = 92, 52, 808, 1548, 50
    band = np.zeros((H, W), bool)
    band[Y0:Y1, X0:X1] = True
    band[Y0 + BW:Y1 - BW, X0 + BW:X1 - BW] = False
    fil_o = band & ((x < X0 + 7) | (x >= X1 - 7) | (y < Y0 + 7) | (y >= Y1 - 7))
    fil_i = band & ((x >= X0 + BW - 7) & (x < X1 - BW + 7) & (y >= Y0 + BW - 7) & (y < Y1 - BW + 7))
    # band coordinates: t along the band, n across it (+ towards the outside)
    tq = np.zeros((H, W), F)
    nq = np.full((H, W), 99, F)
    per = np.ones((H, W), F)
    sides = [((x >= X0 + BW) & (x < X1 - BW) & (y < Y0 + BW), x - (X0 + BW), (Y0 + BW / 2) - y, X1 - X0 - 2 * BW),
             ((x >= X0 + BW) & (x < X1 - BW) & (y >= Y1 - BW), x - (X0 + BW), y - (Y1 - BW / 2), X1 - X0 - 2 * BW),
             ((y >= Y0 + BW) & (y < Y1 - BW) & (x < X0 + BW), y - (Y0 + BW), (X0 + BW / 2) - x, Y1 - Y0 - 2 * BW),
             ((y >= Y0 + BW) & (y < Y1 - BW) & (x >= X1 - BW), y - (Y0 + BW), x - (X1 - BW / 2), Y1 - Y0 - 2 * BW)]
    for m, t, nn, L in sides:
        m = m & band
        tq[m], nq[m] = t[m], nn[m]
        per[m] = L / max(1, round(L / 62))
    A, SW = 11.5, 17.0
    ph = 2 * np.pi * tq / per
    slope = A * 2 * np.pi / per * np.cos(ph)
    dA = (nq - A * np.sin(ph)) / np.sqrt(1 + slope ** 2)
    dB = (nq + A * np.sin(ph)) / np.sqrt(1 + slope ** 2)
    inA, inB = (np.abs(dA) < SW / 2) & band, (np.abs(dB) < SW / 2) & band
    top_is_a = (np.round(tq / (per / 2)).astype(int) % 2) == 0
    showA = inA & (~inB | top_is_a)
    showB = inB & ~showA

    def rope(d, c3):
        u = d / (SW / 2)
        return np.where((u < -0.34)[..., None], C(c3[0]), np.where((u < 0.34)[..., None], C(c3[1]), C(c3[2])))
    mo.put(band & ~fil_o & ~fil_i, '#16171C', S6)
    mo.put(showA & ~fil_o & ~fil_i, rope(dA, ('#F1E6CE', '#C8813F', '#7E2F1F')), S6)
    mo.put(showB & ~fil_o & ~fil_i, rope(dB, ('#E5EEE8', '#4F8E8A', '#1F4A55')), S6)
    mo.put(fil_o, '#E9DFC8', S6)
    mo.put(fil_i, '#E9DFC8', S6)
    for cx, cy in ((X0 + BW / 2, Y0 + BW / 2), (X1 - BW / 2, Y0 + BW / 2), (X0 + BW / 2, Y1 - BW / 2), (X1 - BW / 2, Y1 - BW / 2)):
        sq = (np.abs(x - cx) < BW / 2 - 7) & (np.abs(y - cy) < BW / 2 - 7)
        mo.put(sq, '#16171C', S6)
        pet = np.zeros((H, W), bool)
        for a in range(4):
            ang = a * np.pi / 2 + np.pi / 4
            px, py = cx + 9 * np.cos(ang), cy + 9 * np.sin(ang)
            pet |= ((x - px) ** 2 + (y - py) ** 2) < 7.5 ** 2
        mo.put(pet, '#C8813F', S6)
        mo.put((x - cx) ** 2 + (y - cy) ** 2 < 5.0 ** 2, '#F1E6CE', S6)

    # ---- the emblema: a roundel with a sawtooth ring, two doves at a gold kantharos
    RX, RY, R0 = 450.0, 362.0, 228.0
    rr = np.hypot(x - RX, y - RY)
    an = np.arctan2(y - RY, x - RX)
    mo.put((rr < R0) & (rr >= R0 - 8), '#E9DFC8', S6)
    ring = (rr < R0 - 8) & (rr >= R0 - 32)
    mo.put(ring, '#16171C', S6)
    nteeth = 44
    fr = ((an / (2 * np.pi) * nteeth) % 1.0)
    tooth = ring & ((R0 - 8 - rr) < 22 * (1 - np.abs(fr - 0.5) * 2))
    mo.put(tooth & (np.floor(an / (2 * np.pi) * nteeth).astype(int) % 2 == 0), '#C8813F', S6)
    mo.put(tooth & (np.floor(an / (2 * np.pi) * nteeth).astype(int) % 2 == 1), '#D9B25A', S6, Mos.GOLD)
    mo.put((rr < R0 - 32) & (rr >= R0 - 40), '#E9DFC8', S6)
    R1 = R0 - 40
    ground = rr < R1
    gcol = ramp(z_clip((y - (RY - R1)) / (2 * R1)), [(0, hexc('F2ECE0')), (1, hexc('E2D7C3'))])
    mo.put(ground, gcol, S8)

    # the cup's shadow on the floor of the roundel
    mo.put(ground & (((x - 452) / 70) ** 2 + ((y - 563) / 11) ** 2 < 1), '#C9BBA3', S8)

    # kantharos
    def cup_masks():
        bowl = z_curve([(374, 432), (382, 478), (410, 504), (450, 512), (490, 504), (518, 478), (526, 432)], 10, closed=False)
        bowl = bowl + [(526, 432), (374, 432)]
        stem = [(441, 510), (459, 510), (455, 540), (445, 540)]
        knob = ((x - 450) / 14) ** 2 + ((y - 526) / 6) ** 2 < 1
        foot = z_curve([(404, 558), (450, 544), (496, 558), (450, 566)], 10)

        def poly(pts):
            return M(lambda d, s: d.polygon(P(pts, s), fill=255)) > 0.5

        def stroke(pts, w):
            return M(lambda d, s: line(d, s, pts, w)) > 0.5
        hL = stroke(bez3((378, 442), (330, 440), (336, 492), (392, 494), 24), 9)
        hR = stroke(bez3((522, 442), (570, 440), (564, 492), (508, 494), 24), 9)
        return poly(bowl), poly(stem) | knob, poly(foot), hL, hR
    bowl, stem, foot, hL, hR = cup_masks()
    gold3 = lambda: ramp(z_clip((x - 372) / 156), [(0, hexc('F4DC93')), (0.3, hexc('E2BD62')), (0.62, hexc('B9893A')), (1, hexc('6E4C1C'))])
    rim = ((x - 450) / 76) ** 2 + ((y - 432) / 12) ** 2 < 1
    water = ((x - 450) / 66) ** 2 + ((y - 433) / 8) ** 2 < 1
    outline = cv2.dilate((bowl | stem | foot | hL | hR | rim).astype(np.uint8), np.ones((9, 9), np.uint8)) > 0
    mo.put(outline & ground, '#5A4A3A', S6)
    mo.put(hL | hR, gold3(), S6, Mos.GOLD)
    mo.put(foot, gold3(), S6, Mos.GOLD)
    mo.put(stem, gold3(), S6, Mos.GOLD)
    mo.put(bowl, gold3(), S6, Mos.GOLD)
    band_ = bowl & (np.abs(y - 470) < 5)
    mo.put(band_, '#8C6526', S6, Mos.GOLD)
    mo.put(rim, '#F6E3A6', S6, Mos.GOLD)
    wcol = ramp(z_clip((x - 386) / 128), [(0, hexc('9CC9D8')), (0.5, hexc('5F97B4')), (1, hexc('2F5E79'))])
    mo.put(water, wcol, S6, Mos.GLASS)

    # two doves: the left one drinks, the right one stands up and looks across
    def dove(ox, oy, flip, rot, drink):
        g = mz_dove(drink)
        tf = lambda pts: z_xf(pts, ox, oy, flip, rot)

        def poly(pts):
            return M(lambda d, s: d.polygon(P(tf(pts), s), fill=255)) > 0.5
        body, tail, wing = poly(g['body']), poly(g['tail']), poly(g['wing'])
        hx, hy = tf([g['head']])[0]
        nx_, ny_ = tf([g['neck']])[0]
        neck = M(lambda d, s: line(d, s, [(nx_, ny_), ((nx_ + hx) / 2 + flip * 3, (ny_ + hy) / 2), (hx, hy)], 25)) > 0.5
        head = (x - hx) ** 2 + (y - hy) ** 2 < 15.5 ** 2
        if drink:
            bk = [(hx + flip * 6, hy + 10), (hx + flip * 14, hy + 4), (hx + flip * 17, hy + 27)]
        else:
            bk = [(hx + flip * 11, hy - 5), (hx + flip * 12, hy + 5), (hx + flip * 27, hy + 2)]
        beak = M(lambda d, s: d.polygon(P(bk, s), fill=255)) > 0.5
        legs = M(lambda d, s: [line(d, s, tf([(-6, -20), (-4, 0), (-14, 2)]), 4.2), line(d, s, tf([(6, -20), (8, 0), (18, 2)]), 4.2)]) > 0.5
        allm = body | tail | wing | neck | head | beak | legs
        mo.put(cv2.dilate(allm.astype(np.uint8), np.ones((9, 9), np.uint8)) > 0, '#4B4C52', S6)
        mo.put(legs, '#C9655C', S6)
        tcol = ramp(z_clip((tf([(-60, -40)])[0][0] - x) * flip / 62), [(0, hexc('A9ABB3')), (0.75, hexc('8C8F99')), (1, hexc('3E4048'))])
        mo.put(tail, tcol, S6)
        by = ramp(z_clip((y - (oy - 74)) / 60), [(0, hexc('D9D9DC')), (0.45, hexc('EEEDEA')), (1, hexc('A6A4A3'))])
        mo.put(body, by, S6)
        mo.put(neck, ramp(z_clip(((x - nx_) * (hx - nx_) + (y - ny_) * (hy - ny_)) / max(1, (hx - nx_) ** 2 + (hy - ny_) ** 2)),
                          [(0, hexc('5E8E72')), (0.45, hexc('7A6C9C')), (0.8, hexc('B9B8C2')), (1, hexc('CFCFD3'))]), S6, Mos.GLASS)
        wy = ramp(z_clip((tf([(18, -60)])[0][0] - x) * flip / 120), [(0, hexc('C9CAD0')), (0.55, hexc('9DA0AA')), (0.85, hexc('6D707A')), (1, hexc('3A3C44'))])
        mo.put(wing, wy, S6)
        bars = M(lambda d, s: [line(d, s, tf([(-12, -70), (-20, -38)]), 7), line(d, s, tf([(-32, -66), (-40, -36)]), 7)]) > 0.5
        mo.put(bars & wing, '#33353C', S6)
        tips = M(lambda d, s: d.polygon(P(tf([(-60, -60), (-96, -44), (-64, -36), (-56, -48)]), s), fill=255)) > 0.5
        mo.put(tips & wing, '#4E515B', S6)
        tband = M(lambda d, s: line(d, s, tf([(-90, -54), (-94, -26)]), 9)) > 0.5
        mo.put(tband & tail, '#2E3036', S6)
        mo.put(head, ramp(z_clip((y - (hy - 15)) / 30), [(0, hexc('D6D6DA')), (1, hexc('A4A5AC'))]), S6)
        mo.put(beak, '#3C3A3C', S6)
        ex, ey = hx + flip * 5, hy - 4
        mo.put((x - ex) ** 2 + (y - ey) ** 2 < 5.2 ** 2, '#C0562F', S6)
        mo.put((x - ex) ** 2 + (y - ey) ** 2 < 2.6 ** 2, '#141416', S6)
    dove(388, 432, 1, 0.42, True)
    dove(514, 432, -1, -0.42, False)

    # ---- the Nile frieze: lotus flowers and buds on a black band between cream fillets
    FY0, FY1, IX0, IX1 = 1352, 1466, X0 + BW, X1 - BW
    mo.put((y >= FY0) & (y < FY0 + 8) & (x >= IX0) & (x < IX1), '#E9DFC8', S6)
    mo.put((y >= FY1 - 8) & (y < FY1) & (x >= IX0) & (x < IX1), '#E9DFC8', S6)
    fb = (y >= FY0 + 8) & (y < FY1 - 8) & (x >= IX0) & (x < IX1)
    mo.put(fb, '#16171C', S6)
    base_y = FY1 - 12
    nmot = 8
    step = (IX1 - IX0) / nmot
    arcs = M(lambda d, s: [line(d, s, bez((IX0 + step * (k + 0.5), base_y - 4), (IX0 + step * (k + 1), base_y - 34), (IX0 + step * (k + 1.5), base_y - 4), 20), 5)
                           for k in range(nmot - 1)]) > 0.5
    mo.put(arcs & fb, '#C99B45', S6, Mos.GOLD)
    for k in range(nmot):
        cx = IX0 + step * (k + 0.5)
        if k % 2 == 0:
            sep = M(lambda d, s, cx=cx: [d.polygon(P(z_curve([(cx, base_y - 2), (cx + kk * 14, base_y - 14), (cx + kk * 30, base_y - 40), (cx + kk * 16, base_y - 30), (cx + kk * 4, base_y - 22)], 8), s), fill=255) for kk in (-1, 1)]) > 0.5
            pets = M(lambda d, s, cx=cx: [d.polygon(P(leaf_pts(cx + dx * 0.15, base_y - 12, cx + dx, base_y - ht, 8.5, 10), s), fill=255) for dx, ht in ((-27, 66), (27, 66), (-13, 78), (13, 78))]) > 0.5
            mid = M(lambda d, s, cx=cx: d.polygon(P(leaf_pts(cx, base_y - 12, cx, base_y - 84, 8.5, 10), s), fill=255)) > 0.5
            mo.put(pets & fb, ramp(z_clip((base_y - 14 - y) / 66), [(0, hexc('27467E')), (0.55, hexc('4C7BB8')), (1, hexc('C9E0F2'))]), S6, Mos.GLASS)
            mo.put(mid & fb, ramp(z_clip((base_y - 14 - y) / 70), [(0, hexc('7E2F1F')), (0.45, hexc('C8813F')), (1, hexc('F1D9A6'))]), S6)
            mo.put(sep & fb, ramp(z_clip((base_y - y) / 40), [(0, hexc('3F6B34')), (1, hexc('7FA85E'))]), S6)
        else:
            bud = M(lambda d, s, cx=cx: d.polygon(P(leaf_pts(cx, base_y - 2, cx, base_y - 58, 15, 12), s), fill=255)) > 0.5
            tip = bud & (y < base_y - 30)
            mo.put(bud & fb, '#5C8A47', S6)
            mo.put(tip & fb, ramp(z_clip((base_y - 30 - y) / 28), [(0, hexc('4C7BB8')), (1, hexc('BBD6EE'))]), S6, Mos.GLASS)
            mo.put(((x - cx) ** 2 + (y - (base_y - 66)) ** 2 < 4.5 ** 2) & fb, '#D9B25A', S6, Mos.GOLD)

    img = mo.render(seed, grout='#0E0F12', gk=0.55)
    # raking light from the upper left, the room falling into shadow at the far corner
    lit = 0.80 + 0.30 * np.exp(-(((x - 250) / 900) ** 2 + ((y - 300) / 1300) ** 2))
    img = img * lit[..., None]
    return finish(img, 0.26, 0.008, seed + 9)


# ------------------------------------------------------------------ Kuwaiti: «ربيع العرفج», pressed spring flowers
def hb_petal(x0, y0, ang, L, w, n=12, bend=0.0):
    """A strap-shaped petal or leaf from its base along `ang`, rounded at the tip; `bend` curves it sideways."""
    ux, uy = np.cos(ang), np.sin(ang)
    nx, ny = -uy, ux
    a, b = [], []
    for i in range(n + 1):
        t = i / n
        hw = w / 2 * np.sin(np.pi * t ** 0.7) ** 0.55
        off = bend * L * t * t
        px, py = x0 + ux * L * t + nx * off, y0 + uy * L * t + ny * off
        a.append((px + nx * hw, py + ny * hw))
        b.append((px - nx * hw, py - ny * hw))
    return a + b[::-1]


def hb_fan(cx, cy, ang, R, spread, r, n=18, claw=0.18):
    """A broad poppy petal: a narrow claw at the centre opening into a wavy rounded fan."""
    pts = [(cx + np.cos(ang + 1.5708) * R * claw * 0.5, cy + np.sin(ang + 1.5708) * R * claw * 0.5)]
    for i in range(n + 1):
        a = ang - spread + 2 * spread * i / n
        rr_ = R * (1 + 0.06 * np.sin(i * 1.9 + r) + 0.035 * np.sin(i * 4.1 + 2 * r)) * (0.86 + 0.14 * np.cos((i / n - 0.5) * np.pi))
        pts.append((cx + np.cos(a) * rr_, cy + np.sin(a) * rr_))
    pts.append((cx + np.cos(ang - 1.5708) * R * claw * 0.5, cy + np.sin(ang - 1.5708) * R * claw * 0.5))
    return pts


class Herb:
    """Pressed plant parts laid on paper: each layer a little see-through, with browner margins, fine veins and the
    thinnest shadow, because a pressed flower is almost flat."""

    def __init__(self, img, seed):
        self.img = img
        self.paper = np.clip(img.mean(2) / max(1e-3, float(img.mean())), 0.85, 1.12)
        self.seed = seed

    def lay(self, fn, op=0.93, rim=0.22, rim_col='#6B4A22', sh=(1.2, 2.0, 1.8, 0.26), veins=None, vk=0.35):
        rgb, a = rgba(fn, 2)
        if sh:
            self.img = shadow(self.img, a, sh[0], sh[1], sh[2], sh[3])
        if rim:
            dt = cv2.distanceTransform((a > 0.5).astype(np.uint8), cv2.DIST_L2, 3).astype(F)
            e = np.exp(-dt / 1.6) * rim
            rgb = rgb * (1 - e[..., None]) + C(rim_col) * e[..., None]
        rgb = rgb * (0.93 + 0.07 * self.paper)[..., None]
        self.img = comp(self.img, rgb, a * op)
        if veins is not None:
            vr, va = rgba(veins, 2)
            self.img = comp(self.img, vr, va * vk * (a > 0.3))
        return a


def hb_arfaj(r, x, y, ang, L, depth, heads, leaves, stems, ymin=-1e9, ymax=1e9):
    """Arfaj: a woody, much-branched little shrub with grey-green needle leaves and small yellow heads at the tips."""
    bend = r.uniform(-0.25, 0.25)
    pts = bez((x, y), (x + np.cos(ang + bend) * L * 0.55, y + np.sin(ang + bend) * L * 0.55), (x + np.cos(ang) * L, y + np.sin(ang) * L), 10)
    ex, ey = pts[-1]
    if ey < ymin or ey > ymax:
        return
    stems.append((pts, 1.3 + depth * 0.8))
    for k in range(1, len(pts) - 1, 2):
        if r.random() < 0.75:
            px, py = pts[k]
            sd = 1 if r.random() < 0.5 else -1
            la = ang + sd * r.uniform(0.6, 1.0)
            leaves.append((px, py, la, r.uniform(14, 22), r.uniform(3.0, 4.0)))
    if depth == 0:
        heads.append((ex, ey, r.uniform(12.5, 16.5), r.random() * 6.28))
        return
    nb = 2 if r.random() < 0.7 else 3
    for i in range(nb):
        da = (i - (nb - 1) / 2) * r.uniform(0.38, 0.62) + r.uniform(-0.12, 0.12)
        hb_arfaj(r, ex, ey, ang + da, L * r.uniform(0.62, 0.8), depth - 1, heads, leaves, stems, ymin, ymax)


def d_arfaj(seed=131):
    r = rng(seed)
    x, y = grid(H, W)
    img = paper(H, W, seed, 'F3EDE0')
    # the sheet has dried a little wavy (cockled) and is lit from the upper left
    ck = blur(fbm(H, W, 3, 2, seed + 1), 8)
    n_ = normals(ck, 7)
    img = img * (0.965 + 0.05 * np.clip((n_ * np.array([-0.45, -0.6, 0.66], F)).sum(2), 0, 1))[..., None]
    img = img * (1.02 - 0.05 * (y / H))[..., None]
    hb = Herb(img, seed)

    # ---- stains the flowers left on the paper while pressing
    def stain(pts_list, col, k, b):
        m = M(lambda d, s: [d.ellipse([(px - rad) * s, (py - rad) * s, (px + rad) * s, (py + rad) * s], fill=255) for px, py, rad in pts_list])
        hb.img = comp(hb.img, C(col), blur(m, b) * k)

    # ---- the posy at the bottom: stems gathered under a strip of tape
    GX, GY = 404, 1566
    stems_g, leaves_g, heads_g = [], [], []
    for ang, L, dep in ((-2.42, 168, 3), (-2.02, 196, 3), (-1.62, 150, 3), (-1.22, 190, 3), (-0.86, 162, 3)):
        hb_arfaj(r, GX + r.uniform(-8, 8), GY, ang, L, dep, heads_g, leaves_g, stems_g, ymin=1088)
    # a smaller sprig of arfaj from the top right, falling towards the text
    stems_t, leaves_t, heads_t = [], [], []
    for ang, L, dep in ((2.45, 128, 3), (2.92, 118, 2), (2.08, 104, 3)):
        hb_arfaj(r, 818 + r.uniform(-6, 6), 84 + r.uniform(-6, 6), ang, L, dep, heads_t, leaves_t, stems_t, ymax=318)

    # qahwiyan daisies, shiqara poppies, grass
    daisies = [(236, 1232, 36, 0.2), (486, 1136, 34, 1.1), (598, 1290, 31, 2.0), (676, 246, 28, 0.6)]
    poppies = [(326, 1340, 50, 0.4), (660, 1170, 45, 1.7)]
    dstem = [bez((GX - 6, GY), (300, 1420), (236, 1232), 16), bez((GX + 2, GY), (450, 1330), (486, 1136), 16),
             bez((GX + 8, GY), (560, 1420), (598, 1290), 16), bez((826, 112), (756, 150), (676, 246), 14)]
    pstem = [bez((GX - 2, GY), (350, 1450), (326, 1340), 14), bez((GX + 6, GY), (610, 1340), (660, 1170), 18)]
    grass = [bez((GX - 10, GY), (190, 1420), (126, 1150), 18), bez((GX + 12, GY), (720, 1420), (784, 1120), 18)]
    bud = bez((GX + 4, GY), (470, 1440), (520, 1372), 14)

    stain([(px, py, rad * 1.1) for px, py, rad, _ in daisies + poppies] + [(px, py, 10) for px, py, _, _ in heads_g + heads_t], '#E2C68A', 0.10, 9)

    # stems and leaves
    def draw_stems(d, s):
        for pts, w in stems_g + stems_t:
            d.line(P(pts, s), fill=(146, 128, 96, 255), width=max(1, int(w * s)), joint='curve')
        for pts in dstem:
            d.line(P(pts, s), fill=(122, 138, 82, 255), width=int(3.2 * s), joint='curve')
        for pts in pstem:
            d.line(P(pts, s), fill=(132, 146, 96, 255), width=int(2.8 * s), joint='curve')
        d.line(P(bud, s), fill=(132, 146, 96, 255), width=int(2.4 * s), joint='curve')
        for pts in grass:
            d.line(P(pts, s), fill=(205, 184, 132, 255), width=int(2.2 * s), joint='curve')
    hb.lay(draw_stems, op=0.95, rim=0.12, sh=(0.9, 1.6, 1.4, 0.24))

    def draw_leaves(d, s):
        for px, py, la, L, w in leaves_g + leaves_t:
            g = int(r.integers(-10, 10))
            d.polygon(P(hb_petal(px, py, la, L, w, 8), s), fill=(140 + g, 156 + g, 112 + g, 255))
        # feathery qahwiyan leaves along the daisy stems
        for pts in dstem[:3]:
            for t in (0.35, 0.55):
                px, py = pts[int(t * (len(pts) - 1))]
                for sd in (-1, 1):
                    base = np.arctan2(pts[-1][1] - pts[0][1], pts[-1][0] - pts[0][0]) + sd * 0.9
                    for k in range(6):
                        qx, qy = px + np.cos(base) * k * 5, py + np.sin(base) * k * 5
                        for sd2 in (-1, 1):
                            d.line(P([(qx, qy), (qx + np.cos(base + sd2 * 0.8) * (9 - k), qy + np.sin(base + sd2 * 0.8) * (9 - k))], s), fill=(118, 138, 80, 255), width=int(1.6 * s))
                    d.line(P([(px, py), (px + np.cos(base) * 30, py + np.sin(base) * 30)], s), fill=(118, 138, 80, 255), width=int(1.8 * s))
        # grass seed heads
        for pts in grass:
            for k in range(7):
                qx, qy = pts[len(pts) - 1 - k * 2]
                for sd in (-1, 1):
                    d.polygon(P(hb_petal(qx, qy, -1.57 + sd * 0.5 + (pts[-1][0] - pts[0][0]) / 900, 12, 4.2, 8), s), fill=(214, 194, 140, 255))
        # the poppy's bud: a hairy, nodding oval
        bx, by = bud[-1]
        d.polygon(P(hb_petal(bx, by, 0.6, 26, 15, 12), s), fill=(150, 160, 112, 255))
    hb.lay(draw_leaves, op=0.92, rim=0.18, rim_col='#5A5230', sh=(0.9, 1.6, 1.4, 0.22))

    # arfaj heads: small suns of yellow rays round an orange disc
    def heads(d, s, hs):
        for cx, cy, R, rot in hs:
            nr = int(r.integers(10, 13))
            for k in range(nr):
                if r.random() < 0.1:
                    continue
                a0 = rot + k * 6.283 / nr + r.uniform(-0.12, 0.12)
                g = int(r.integers(-14, 8))
                d.polygon(P(hb_petal(cx + np.cos(a0) * R * 0.3, cy + np.sin(a0) * R * 0.3, a0, R * r.uniform(0.62, 0.8), R * 0.38, 8), s), fill=(242 + min(g, 13), 192 + g, 46 + g, 255))
            ellipse(d, s, cx, cy, R * 0.38, R * 0.38, fill=(205, 128, 26, 255))
            for j in range(10):
                aa, rr_ = r.random() * 6.28, R * 0.34 * np.sqrt(r.random())
                ellipse(d, s, cx + np.cos(aa) * rr_, cy + np.sin(aa) * rr_, 0.9, 0.9, fill=(150, 84, 20, 255))
    hb.lay(lambda d, s: heads(d, s, heads_g + heads_t), op=0.95, rim=0.25, rim_col='#9A6614', sh=(0.8, 1.4, 1.3, 0.26))

    # shiqara: four translucent crimson petals laid one over another, dark blotches at the base, a dark pod
    for i, (cx, cy, R, rot) in enumerate(poppies):
        for k, (da, sc) in enumerate(((0, 1.0), (3.14, 0.98), (1.57, 0.9), (4.71, 0.92))):
            a0 = rot + da
            pet = hb_fan(cx, cy, a0, R * sc, 0.95, r.random() * 9)

            def fn(d, s, pet=pet, k=k):
                c = (206 - 8 * k, 58 + 6 * (k % 2), 44, 255)
                d.polygon(P(pet, s), fill=c)
            def vn(d, s, a0=a0, R=R * sc, cx=cx, cy=cy):
                for j in range(9):
                    aa = a0 - 0.8 + 1.6 * j / 8
                    d.line(P(bez((cx, cy), (cx + np.cos(aa) * R * 0.5, cy + np.sin(aa) * R * 0.5 + 2), (cx + np.cos(aa) * R * 0.92, cy + np.sin(aa) * R * 0.92), 8), s), fill=(120, 24, 24, 255), width=max(1, int(0.8 * s)))
            hb.lay(fn, op=0.72, rim=0.25, rim_col='#7A1E1A', sh=(1.0, 1.6, 1.6, 0.14), veins=vn, vk=0.28)
        def ctr(d, s, cx=cx, cy=cy, R=R):
            ellipse(d, s, cx, cy, R * 0.34, R * 0.34, fill=(40, 22, 26, 235))
            ellipse(d, s, cx, cy, R * 0.18, R * 0.18, fill=(92, 104, 82, 255))
            for j in range(8):
                aa = j * 0.785
                d.line(P([(cx, cy), (cx + np.cos(aa) * R * 0.16, cy + np.sin(aa) * R * 0.16)], s), fill=(40, 34, 40, 255), width=max(1, int(1.1 * s)))
            for j in range(26):
                aa = r.random() * 6.28
                rr_ = R * (0.22 + 0.12 * r.random())
                ellipse(d, s, cx + np.cos(aa) * rr_, cy + np.sin(aa) * rr_, 1.6, 1.6, fill=(26, 18, 22, 255))
        hb.lay(ctr, op=0.95, rim=0.0, sh=(0.8, 1.2, 1.2, 0.2))

    # qahwiyan: white rays, some folded as they were pressed, round yellow discs
    for cx, cy, R, rot in daisies:
        nr = 15

        def rays(d, s, cx=cx, cy=cy, R=R, rot=rot):
            for k in range(nr):
                if r.random() < 0.08:
                    continue
                a0 = rot + k * 6.283 / nr + r.uniform(-0.09, 0.09)
                L = R * r.uniform(0.85, 1.05)
                g = int(r.integers(-6, 4))
                d.polygon(P(hb_petal(cx + np.cos(a0) * R * 0.26, cy + np.sin(a0) * R * 0.26, a0, L, R * 0.36, 12, r.uniform(-0.08, 0.08)), s), fill=(250 + g, 247 + g, 238 + g, 255))

        def rv(d, s, cx=cx, cy=cy, R=R, rot=rot):
            for k in range(nr):
                a0 = rot + k * 6.283 / nr
                for o in (-0.05, 0.05):
                    d.line(P([(cx + np.cos(a0 + o) * R * 0.4, cy + np.sin(a0 + o) * R * 0.4), (cx + np.cos(a0 + o * 0.6) * R * 1.0, cy + np.sin(a0 + o * 0.6) * R * 1.0)], s), fill=(150, 146, 136, 255), width=max(1, int(0.7 * s)))
        hb.lay(rays, op=0.9, rim=0.28, rim_col='#A89F88', sh=(1.0, 1.8, 1.6, 0.24), veins=rv, vk=0.22)

        def disc(d, s, cx=cx, cy=cy, R=R):
            ellipse(d, s, cx, cy, R * 0.33, R * 0.33, fill=(226, 168, 44, 255))
            for j in range(60):
                aa, rr_ = r.random() * 6.28, R * 0.31 * np.sqrt(r.random())
                c = (196, 126, 30, 255) if r.random() < 0.6 else (246, 202, 82, 255)
                ellipse(d, s, cx + np.cos(aa) * rr_, cy + np.sin(aa) * rr_, 1.3, 1.3, fill=c)
        hb.lay(disc, op=0.97, rim=0.3, rim_col='#8A5A16', sh=(0.8, 1.4, 1.4, 0.3))

    # a few loose florets and a fallen ray
    loose = [(170, 1106, 10, 0.0), (566, 1096, 9, 1.0), (760, 1300, 9, 2.0), (560, 300, 8, 0.5)]
    hb.lay(lambda d, s: heads(d, s, loose), op=0.9, rim=0.25, rim_col='#9A6614', sh=(0.8, 1.4, 1.3, 0.22))

    # ---- paper tape over the gathered stems and the sprig
    def tape(cx, cy, w, h, ang, seed_):
        rt = rng(seed_)
        ca, sa = np.cos(ang), np.sin(ang)
        top = [(-w / 2 + i * w / 12, -h / 2 + rt.uniform(-0.6, 0.6)) for i in range(13)]
        rgt = [(w / 2 + rt.uniform(-2.2, 2.2), -h / 2 + j * h / 6) for j in range(1, 6)]
        bot = [(w / 2 - i * w / 12, h / 2 + rt.uniform(-0.6, 0.6)) for i in range(13)]
        lft = [(-w / 2 + rt.uniform(-2.2, 2.2), h / 2 - j * h / 6) for j in range(1, 6)]
        return [(cx + px * ca - py * sa, cy + px * sa + py * ca) for px, py in top + rgt + bot + lft]
    tapes = [tape(GX + 2, GY - 58, 124, 32, -0.06, seed + 5), tape(784, 132, 90, 27, 0.72, seed + 6)]
    ta = hb.lay(lambda d, s: [d.polygon(P(t_, s), fill=(236, 226, 204, 255)) for t_ in tapes], op=0.58, rim=0.0, sh=(0.8, 1.6, 2.2, 0.18))
    hb.img = hb.img * (1 + 0.05 * (fbm(H, W, 160, 2, seed + 8) - 0.5) * ta)[..., None]

    # ---- the specimen label, set in ink and stuck down with tape
    from PIL import Image as _I, ImageDraw as _D
    from designs_s import face
    ss = 3
    lw, lh = 258, 140
    lab = _I.new('RGBA', (lw * ss, lh * ss), (251, 247, 236, 255))
    dd = _D.Draw(lab)
    ink = (92, 52, 34, 255)
    dd.rectangle([6 * ss, 6 * ss, (lw - 6) * ss, (lh - 6) * ss], outline=ink, width=int(1.6 * ss))
    dd.rectangle([10 * ss, 10 * ss, (lw - 10) * ss, (lh - 10) * ss], outline=ink, width=int(0.8 * ss))
    dd.text((lw / 2 * ss, 38 * ss), 'عرفج', font=face('ArefRuqaa-Bold', 34 * ss), fill=(54, 40, 28, 255), anchor='mm', direction='rtl', language='ar')
    dd.text((lw / 2 * ss, 84 * ss), 'زهرة الكويت · من ربيع البر', font=face('Amiri-Regular', 16 * ss), fill=ink, anchor='mm', direction='rtl', language='ar')
    dd.line([(44 * ss, 101 * ss), ((lw - 44) * ss, 101 * ss)], fill=(150, 120, 96, 255), width=int(0.8 * ss))
    dd.text((lw / 2 * ss, 117 * ss), 'Rhanterium epapposum', font=face('Cormorant-Italic', 16 * ss), fill=ink, anchor='mm')
    lab = lab.rotate(3.2, resample=_I.BICUBIC, expand=True)
    lab = lab.resize((lab.width // ss, lab.height // ss), _I.LANCZOS)
    la = np.asarray(lab).astype(F) / 255
    LX, LY = 516, 1398
    full_rgb, full_a = np.zeros((H, W, 3), F), np.zeros((H, W), F)
    h_, w_ = la.shape[:2]
    full_rgb[LY:LY + h_, LX:LX + w_] = la[..., :3]
    full_a[LY:LY + h_, LX:LX + w_] = la[..., 3]
    hb.img = shadow(hb.img, full_a, 2, 4, 4, 0.24)
    hb.img = comp(hb.img, full_rgb * (0.96 + 0.04 * hb.paper)[..., None], full_a)
    lt = [tape(LX + 40, LY + 14, 70, 22, -0.62, seed + 7), tape(LX + w_ - 34, LY + h_ - 16, 70, 22, -0.66, seed + 9)]
    ta2 = hb.lay(lambda d, s: [d.polygon(P(t_, s), fill=(236, 226, 204, 255)) for t_ in lt], op=0.58, rim=0.0, sh=(0.8, 1.6, 2.2, 0.18))
    hb.img = hb.img * (1 + 0.05 * (fbm(H, W, 160, 2, seed + 10) - 0.5) * ta2)[..., None]
    return finish(hb.img, 0.14, 0.008, seed + 11)


# ------------------------------------------------------------------ Emirati: «فيّ النخل», palm shade on a mud wall
def fy_frond(pts, n_leaf, L0, L1, ang, w, seed, side_skip=0.0):
    """A date-palm frond as a list of quads: the rachis along `pts`, stiff leaflets in a V pointing to the tip."""
    r = rng(seed)
    out = []
    p = np.array(pts, F)
    seg = np.hypot(*np.diff(p, axis=0).T)
    cum = np.concatenate([[0], np.cumsum(seg)])
    L = cum[-1]
    for k in range(n_leaf):
        t = 0.08 + 0.9 * k / max(1, n_leaf - 1)
        d = t * L
        i = min(len(seg) - 1, int(np.searchsorted(cum, d) - 1))
        f = (d - cum[i]) / max(seg[i], 1e-6)
        px, py = p[i] + (p[i + 1] - p[i]) * f
        tx, ty = (p[i + 1] - p[i]) / max(seg[i], 1e-6)
        ta = np.arctan2(ty, tx)
        ll = (L0 + (L1 - L0) * t) * r.uniform(0.85, 1.12) * np.sin(np.pi * (0.15 + 0.85 * t)) ** 0.4
        for sd in (-1, 1):
            if r.random() < side_skip:
                continue
            a = ta + sd * (ang + r.uniform(-0.12, 0.12))
            out.append(('leaf', px, py, a, ll, w * r.uniform(0.85, 1.15)))
    return out


def d_fayy(seed=141):
    r = rng(seed)
    x, y = grid(H, W)
    # ---- the wall: hand-laid mud plaster with straw in it, trowel sweeps and pits
    alb = plaster('#DDBC95', seed, 0.022)
    alb = alb * (1 + 0.06 * (fbm(H, W, 4, 3, seed + 2) - 0.5))[..., None]
    straw = np.zeros((H, W), F)
    for _ in range(1500):
        x0_, y0_ = r.uniform(0, W), r.uniform(0, H)
        a = r.uniform(0, np.pi)
        L = r.uniform(4, 11)
        cv2.line(straw, (int(x0_), int(y0_)), (int(x0_ + L * np.cos(a)), int(y0_ + L * np.sin(a))), float(r.uniform(0.5, 1.0)), 1, cv2.LINE_AA)
    straw = blur(straw, 0.5)
    alb = alb * (1 + 0.05 * straw)[..., None] * (1 - 0.03 * blur(straw, 3))[..., None]
    # trowel sweeps: long shallow arcs; then fine grit and a few pits
    sweep = cv2.filter2D(fbm(H, W, 16, 3, seed + 3), -1, np.ones((3, 41), F) / 123)
    hgt = 1.0 * sweep + 0.10 * fbm(H, W, 220, 2, seed + 4) + 0.08 * blur(straw, 0.8)
    pts_ = np.zeros((H, W), F)
    np.add.at(pts_, (r.integers(0, H, 900), r.integers(0, W, 900)), 1.0)
    hgt = hgt - 0.5 * blur(pts_, 1.1)
    nrm = normals(blur(hgt, 0.7), 2.2)
    SUN = np.array([-0.62, -0.55, 0.56], F)
    SUN = SUN / np.linalg.norm(SUN)
    dif = np.clip((nrm * SUN).sum(2), 0, 1) / SUN[2]
    amb_n = 0.85 + 0.15 * nrm[..., 2]

    # ---- the sunlit arch: a round-headed window thrown onto the wall, a little sheared and stretched
    def patch_mask():
        def wpt(u, v):
            return (170 + u + (1340 - v) * -0.075, v)
        pts = [wpt(0, 1336), wpt(0, 560)]
        cx, cy, rad = 325, 560, 325
        for t in np.linspace(np.pi, 0, 80):
            u = cx + rad * np.cos(t)
            v = cy - rad * np.sin(t) * 0.95
            pts.append(wpt(u, v))
        pts += [wpt(650, 560), wpt(650, 1336)]
        return M(lambda d, s: d.polygon(P(pts, s), fill=255))
    sunlit = blur(patch_mask(), 7)
    # the window's fanlight: a transom and five radial glazing bars in the round head
    def bars(d, s):
        def wpt(u, v):
            return (170 + u + (1340 - v) * -0.075, v)
        d.line(P([wpt(0, 560), wpt(650, 560)], s), fill=255, width=int(9 * s))
        for k in range(1, 6):
            t = np.pi * k / 6
            d.line(P([wpt(325, 560), wpt(325 + 330 * np.cos(t), 560 - 330 * np.sin(t) * 0.95)], s), fill=255, width=int(6 * s))
        cx_, cy_ = wpt(325, 560)
        d.ellipse([(cx_ - 34) * s, (cy_ - 32) * s, (cx_ + 34) * s, (cy_ + 32) * s], outline=255, width=int(6 * s))
    sunlit = sunlit * (1 - 0.9 * blur(M(bars, 2), 3.2))

    # ---- the fronds of a date palm outside the window, near and far
    near, far = [], []
    fA = z_curve([(-90, 116), (110, 206), (300, 312), (466, 444), (548, 548)], 12, closed=False)
    fB = z_curve([(-80, 760), (90, 820), (250, 900), (380, 1010)], 12, closed=False)
    fC = z_curve([(990, 120), (820, 230), (690, 330), (600, 430)], 12, closed=False)
    fD = z_curve([(-60, 1280), (120, 1250), (290, 1240)], 10, closed=False)
    fE = z_curve([(-70, 420), (110, 470), (260, 560), (360, 650)], 12, closed=False)
    leavesA = fy_frond(fA, 34, 126, 74, 0.58, 12, seed + 11, 0.05)
    leavesB = fy_frond(fB, 22, 110, 60, 0.70, 12, seed + 12, 0.1)
    leavesC = fy_frond(fC, 18, 120, 70, 0.62, 15, seed + 13, 0.1)
    leavesD = fy_frond(fD, 14, 100, 60, 0.75, 12, seed + 14, 0.1)
    leavesE = fy_frond(fE, 20, 110, 66, 0.66, 12, seed + 15, 0.12)

    def frond_mask(rach, leaves, rw):
        def fn(d, s):
            d.line(P(rach, s), fill=255, width=int(rw * s), joint='curve')
            for _, px, py, a, ll, w in leaves:
                d.polygon(P(leaf_pts(px, py, px + np.cos(a) * ll, py + np.sin(a) * ll, w / 2, 10), s), fill=255)
        return M(fn, 2)
    occ = np.zeros((H, W), F)
    for rach, lv, rw, b, k in ((fA, leavesA, 8, 2.0, 0.88), (fE, leavesE, 8, 6.5, 0.62), (fC, leavesC, 10, 5.0, 0.7), (fB, leavesB, 8, 5.5, 0.62), (fD, leavesD, 8, 8.0, 0.5)):
        m = blur(frond_mask(rach, lv, rw), b)
        occ = 1 - (1 - occ) * (1 - m * k)
    # the fronds stir: a faint second, softer copy a little to the side
    sun = sunlit * (1 - occ)

    # ---- the woven palm fan (mahaffa) on a wooden peg, with its own crisp shadow
    PX, PY, TH = 752, 1086, -0.10
    ct, st_ = np.cos(TH), np.sin(TH)
    lx, ly = (x - PX) * ct + (y - PY) * st_, -(x - PX) * st_ + (y - PY) * ct      # the fan's own frame, hanging from the peg
    FW, FH, F0 = 186, 176, 56
    uu, vv = lx + FW - 2, ly - F0
    fan = blur(((uu >= 0) & (uu <= FW) & (vv >= 0) & (vv <= FH)).astype(F), 0.7)
    stick = blur(((np.abs(lx - 7) <= 5.5) & (ly >= 26) & (ly <= 318)).astype(F), 0.7)
    peg = blur((((x - PX) / 8.5) ** 2 + ((y - PY) / 8.5) ** 2 < 1).astype(F), 0.7)
    loop = M(lambda d, s: d.line(P(z_curve([(PX, PY), (PX - 4, PY + 12), (PX + 6, PY + 26), (PX + 9, PY + 30)], 6, closed=False), s), fill=255, width=int(2.2 * s)))
    obj = np.clip(fan + stick + peg + loop, 0, 1)
    cast = blur(shift(obj, 15, 19), 2.4)
    sun = sun * (1 - 0.88 * cast)

    # ---- light it: warm sun in the arch, a cool skylight everywhere else
    SUNC = C('#FFE1B4') * 0.84
    AMB = C('#BBA799') * 0.80
    img = alb * (AMB * amb_n[..., None] + SUNC * (sun * (0.62 + 0.38 * dif))[..., None])
    # light bounced back from the sunlit floor warms the bottom of the wall
    img = img * (1 + 0.10 * z_clip((y - 900) / 700)[..., None] * C('#FFB878') / C('#FFB878').max())

    # the fan itself: diagonal plait of palm-leaf strips in natural, magenta and green bands, bound in red
    sw = 6.5
    a_ = (uu + vv) / np.sqrt(2) / sw
    b_ = (uu - vv) / np.sqrt(2) / sw
    ia, ib = np.floor(a_), np.floor(b_)
    fa, fb = a_ - ia, b_ - ib
    top_a = ((ia + ib) % 2) == 0
    band = lambda i: np.select([(i % 14) < 3, (i % 14) == 7, (i % 14) == 8], [1, 2, 2], 0)
    pal = np.array([C('#DDC18A'), C('#A8285A'), C('#3D7A50')], F)
    ca = pal[band(ia.astype(int))] * (0.94 + 0.12 * fbm(H, W, 30, 2, seed + 22))[..., None]
    cb = pal[np.where((ib.astype(int) % 14) == 6, 1, 0)] * (0.94 + 0.12 * fbm(H, W, 30, 2, seed + 23))[..., None]
    prof_a = (0.70 + 0.30 * np.sin(np.pi * fa)) * (0.94 + 0.06 * np.cos(2 * np.pi * 3 * fa))
    prof_b = (0.70 + 0.30 * np.sin(np.pi * fb)) * (0.94 + 0.06 * np.cos(2 * np.pi * 3 * fb))
    wcol = np.where(top_a[..., None], ca * prof_a[..., None], cb * prof_b[..., None])
    edge = np.where(top_a, np.minimum(fb, 1 - fb), np.minimum(fa, 1 - fa))
    wcol = wcol * (0.80 + 0.20 * z_clip(edge * 6))[..., None]
    rim_ = ((uu < 7) | (uu > FW - 7) | (vv < 7) | (vv > FH - 7))
    braid = 0.86 + 0.14 * np.sin((uu + vv) * 1.3) ** 2
    wcol = np.where(rim_[..., None], C('#8E2128') * braid[..., None], wcol)
    # light from the window falls on the fan's upper left
    wcol = wcol * (1.06 - 0.16 * z_clip((uu + vv) / (FW + FH)))[..., None]
    # it hangs with a gentle belly: lighter where it bulges towards the window
    wcol = wcol * (0.90 + 0.14 * np.sin(np.clip(uu / FW, 0, 1) * np.pi) * np.sin(np.clip(vv / FH, 0, 1) * np.pi))[..., None]
    fan_light = 0.70 + 0.42 * sunlit
    img = comp(img, wcol * fan_light[..., None] * (0.9 + 0.1 * fbm(H, W, 200, 2, seed + 20))[..., None], fan)
    stk = ramp(z_clip((lx - 1.5) / 11), [(0, hexc('C08A52')), (0.45, hexc('8C5A2E')), (1, hexc('4A2C14'))])
    img = comp(img, stk * fan_light[..., None], stick)
    img = comp(img, C('#5A3820') * fan_light[..., None], peg)
    img = comp(img, C('#C9A97A') * fan_light[..., None], loop)

    # a few motes of dust in the beam, just inside the arch
    acc = np.zeros((H, W), F)
    k_ = 90
    xs, ys = r.uniform(180, 760, k_), r.uniform(300, 1300, k_)
    np.add.at(acc, (ys.astype(int), xs.astype(int)), (r.random(k_) ** 3 * 1.4 + 0.2).astype(F))
    img = img + (blur(acc, 1.0) * 0.9)[..., None] * C('#FFE9C2') * sunlit[..., None] * 0.5
    img = np.where(img < 0.86, img, 0.86 + 0.14 * (1 - np.exp(-(img - 0.86) / 0.14)))
    return finish(img, 0.22, 0.010, seed + 21)
