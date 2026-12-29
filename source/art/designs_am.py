"""Invitation background, part AM: «كنوز السيف», shore treasures at low tide (Kuwaiti; engagement, sebou).

Early morning on a Kuwaiti beach at low tide, seen from straight above, the sun still low over the sea at the upper
left. Smooth wet sand, very finely grained, with gentle ripple marks that run parallel to the water (a few of them fork
in a Y) and scattered pin-prick bubble holes where air escaped as the water drained; its thin film of water keeps a
faint mirror sheen of the dawn sky: apricot toward the sun, pearl overhead, sea-foam away from it. Across the top a wave
has just pulled back: a sheet of glassy sea-foam water a few millimetres deep, the sun's caustic net trembling on the
sand under it, ends in a bright rim of packed foam that opens seaward into a lace of thin strands round wavy cells,
torn in places; behind the rim a band of darker, just-drained sand. Along the tide line lies a loose, uneven scatter of
treasures, rising from left to right with the water's edge: frosted sea glass worn round by the sea (sea-foam green,
aqua, pale celadon, frosted white, a little amber, one cobalt chip), each piece glowing where light passes through and
throwing a short coloured shadow with a soft caustic of its colour inside it; a glossy cowrie, caramel with chestnut
spots, a ribbed cockle with apricot and rose growth bands, a small tower-shaped auger shell and a sprig of sargassum
(narrow olive-amber blades and little round air bladders). In the lower right corner a few more have gathered: a larger
cockle, sea glass (a second rare cobalt among them), a little cowrie and another sprig of sargassum reaching in from the
edge. The middle of the card is open sand for the names.

How it is drawn. The sand is a height field (ripples from a wandering phase along the shore normal, with phase
singularities for the forks, faded out near the water where the backwash smoothed them, plus fine unevenness), lit by
the low sun and a cool sky fill; its albedo darkens with wetness (troughs hold water longer than crests) and it mirrors
the dawn sky seen through a wide lens, so the reflection shifts across the card and with the ripples, more where a film
of water still lies smooth. The water film refracts the sand below by the slope of its wavelets; their caustics come
from shooting a dense grid of light rays through the wavelets and counting where they land. The foam lies along the
walls of cells seeded on a jittered grid that follows the edge, small cells at the edge and bigger ones seaward (a
nearest-neighbour query on bent coordinates gives each pixel its distance to the closest wall and to the closest
junction of three cells, where the foam gathers thicker): nearly solid at the rim, thin strands in the lace, gone
further out; tiny bubbles in it and a soft shadow on the sand beneath. Every treasure is modelled at three times the
card's size over its own box: a coverage, a height and normals (sea glass: a rounded polygon, blurred and cut, with a
rounded bevel from its distance transform and a little of the bottle's curve; shells from analytic domes, ribs and
whorls; the sargassum from a stem curve with blades and beads set along it). The shadows march toward the sun over the
height of all of them, the penumbra widening with distance, and keep the colour of what they pass through, so sea glass
casts tinted light. Then each piece is shaded over the shadowed sand: glass as a frosted translucent body (the sand
under it diffused and seen through its colour by Beer-Lambert, a frost that scatters the light, a glow on the side away
from the sun, deeper colour where the bevel turns from it, a frosty lip where it faces it and a wet sheen of the sky);
shells as glossy or satin bodies with their own patterns; the weed's blades glow golden over the sand. Seeded
throughout, so it renders the same every time. SAIF_SS=1 SAIF_STEPS=12 gives a quick look."""
import os
import numpy as np
import cv2
from scipy.spatial import cKDTree
from kit import H, W, C, F, fbm, blur, rng, grid, finish

SF_SS = int(os.environ.get('SAIF_SS', '3'))           # supersampling of the treasures (1 for a quick look)
SF_STEPS = int(os.environ.get('SAIF_STEPS', '36'))    # steps of the shadow march (12 for a quick look)


def sf_unit(v):
    v = np.asarray(v, F)
    return v / np.linalg.norm(v)


def sf_ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


SF_L = sf_unit((-0.40, -0.78, 0.46))                   # the low sun over the sea, up and to the left
SF_LH = (SF_L[:2] / np.hypot(SF_L[0], SF_L[1])).astype(F)  # toward the sun along the sand
SF_SD = -SF_LH                                         # the way shadows fall
SF_TAN = float(SF_L[2] / np.hypot(SF_L[0], SF_L[1]))   # rise of a sun ray per px along the sand
SF_HV = sf_unit(SF_L + np.array([0, 0, 1], F))         # half vector to the camera overhead
SF_SUN = np.array([1.0, 0.94, 0.86], F)                # warm dawn sun
SF_FILL = np.array([0.86, 0.92, 1.0], F)               # cool light from the open sky
SF_KS, SF_KF = 0.60, 0.40                              # their shares of the light on flat sand


def sf_norm(h, step=1.0):
    """Unit normals of a height field sampled every `step` card px."""
    gx = cv2.Sobel(h.astype(F), cv2.CV_32F, 1, 0, ksize=3) / (8.0 * step)
    gy = cv2.Sobel(h.astype(F), cv2.CV_32F, 0, 1, ksize=3) / (8.0 * step)
    n = np.dstack([-gx, -gy, np.ones_like(gx)])
    return n / np.linalg.norm(n, axis=2, keepdims=True)


def sf_dot(n, v):
    return n[..., 0] * v[0] + n[..., 1] * v[1] + n[..., 2] * v[2]


def sf_mix(a, b, t):
    t = np.asarray(t, F)
    if t.ndim == 2:
        t = t[..., None]
    return a * (1 - t) + b * t


# ------------------------------------------------------------------ the sky and how things see it
def sf_sky(r):
    """The dawn sky in direction r (x right, y down, z up; r_z < 0 sees the sand): pearl overhead, apricot round the
    low sun, sea-foam and pale aqua away from it, the sun itself as a hot small disc."""
    rz = r[..., 2]
    cs = sf_dot(r, SF_L)
    ang = np.arccos(np.clip(cs, -1, 1))
    low = (1 - np.clip(rz, 0, 1)) ** 1.5
    w_apr = np.exp(-(ang / 1.05) ** 2)
    col = np.zeros(r.shape, F) + C('#ECEFEE')
    col = sf_mix(col, np.zeros_like(col) + C('#CBE6DF'), np.clip(0.85 * low * (1 - w_apr) + 0.25 * (1 - w_apr), 0, 1))
    col = sf_mix(col, np.zeros_like(col) + C('#F7D3B7'), np.clip(w_apr * (0.45 + 0.55 * low), 0, 1))
    col = sf_mix(col, np.zeros_like(col) + C('#CDBFAD'), sf_ss(0.02, -0.25, rz))
    col = col + (np.exp((cs - 1) / 0.0012) * 5.0 + np.exp((cs - 1) / 0.025) * 0.55)[..., None] * SF_SUN
    return col


def sf_reflect_up(n):
    """Where a surface with normal n, seen from straight above, mirrors the world."""
    nz = n[..., 2:3]
    r = 2 * nz * n
    r[..., 2] -= 1
    return r


# ------------------------------------------------------------------ the shore
def sf_edge(x):
    """The foam edge of the wave that has just pulled back: its y on the card for each x. Higher on the right; a row
    of shallow lobes bulging up the beach with small cusps between them."""
    x = np.asarray(x, F)
    y = 300.0 - 0.19 * x + 15 * np.sin(x / 210 + 0.8)
    cuts = (-70, 115, 280, 445, 598, 760, 980)
    amp = (13, 19, 11, 17, 13, 12)
    lob = np.zeros_like(x)
    for i in range(len(cuts) - 1):
        t = (x - cuts[i]) / (cuts[i + 1] - cuts[i])
        lob = np.where((t >= 0) & (t <= 1), amp[i] * np.clip(np.sin(np.pi * np.clip(t, 0, 1)), 0, 1) ** 0.75, lob)
    return y + lob + 2.2 * np.sin(x / 17 + 1.3) + 1.4 * np.sin(x / 7.3)


def sf_sand(seed, X, Y, s):
    """The wet sand: albedo, normals, wetness and ripple crest field."""
    wn = (fbm(H, W, 3, 3, seed + 1) - 0.5) * 70 + (fbm(H, W, 10, 2, seed + 2) - 0.5) * 10
    ph = 2 * np.pi * (s + wn) / 150.0
    fade = np.ones((H, W), F)
    for jx, jy, sg in ((210, 760, 1), (640, 1020, -1), (330, 1390, 1), (790, 640, -1), (560, 1500, 1)):
        ph = ph + sg * np.arctan2(Y - jy, X - jx)
        fade *= 1 - np.exp(-((X - jx) ** 2 + (Y - jy) ** 2) / 45.0 ** 2)   # a fork fades out where it starts
    c = 0.5 + 0.5 * np.cos(ph)
    crest = c ** 1.8                                     # sharper crests, broad troughs
    amp = sf_ss(30, 460, s) * (0.65 + 0.5 * fbm(H, W, 4, 2, seed + 3)) * (0.35 + 0.65 * fade)
    hs = 1.35 * crest * amp
    hs = hs + 0.40 * (fbm(H, W, 24, 3, seed + 4) - 0.5) + 0.16 * (fbm(H, W, 110, 2, seed + 5) - 0.5)
    n = sf_norm(blur(hs, 0.7))
    # wetness: the water's film itself, the just-drained band behind the foam, then damp sand that drains on the
    # crests first and in slow patches
    band = 70 + 34 * (fbm(1, W, 6, 2, seed + 6)[0] - 0.5)
    wet_band = np.exp(-(np.clip(s, 0, None) / band[None, :]) ** 1.6) * 0.95
    damp = 0.26 + 0.16 * (fbm(H, W, 4, 3, seed + 7) - 0.5) + 0.10 * np.exp(-np.clip(s, 0, None) / 420)
    damp = damp * (1 - 0.30 * crest * amp)
    wet = np.where(s < 0, 1.0, np.maximum(wet_band + damp * (1 - wet_band), 0)).astype(F)
    # albedo: pale warm-grey sand darkened by water, with very fine grains of every shade
    dry = np.array(C('#ECE5D9'), F)
    wetc = np.array(C('#ADA191'), F)
    tone = (fbm(H, W, 7, 3, seed + 8) - 0.5)
    alb = dry * (1 - wet[..., None] * 0.92) + wetc * (wet[..., None] * 0.92)
    alb = alb * (1 + 0.035 * tone)[..., None] * np.array([1.0, 1.0, 0.985], F) ** (tone[..., None] * 4)
    r = rng(seed + 9)
    g = r.normal(0, 1, (H, W)).astype(F)
    gr = g * 0.020 + blur(g, 0.9) * 0.040
    sp = r.random((H, W)).astype(F)
    gr = gr - 0.20 * (sp < 0.0035) + 0.10 * (sp > 0.9975)
    warm = blur(r.normal(0, 1, (H, W)).astype(F), 0.6) * 0.018
    alb = alb * (1 + gr)[..., None] + warm[..., None] * np.array([0.6, 0.0, -0.8], F)
    return alb, n, wet, crest * amp


def sf_holes(seed, s):
    """Pin-prick holes where air bubbled out of the draining sand: a dark pit, its sunward lip in shade and the far
    wall lit."""
    r = rng(seed)
    dens = 0.0010 * np.exp(-((s - 150) / 170) ** 2) + 0.00010 * (s > 0)
    dens = dens * (s > 10) * (0.4 + 1.2 * fbm(H, W, 6, 2, seed + 1))
    pick = r.random((H, W)).astype(F) < dens
    acc = np.zeros((H, W), F)
    acc[pick] = r.uniform(0.5, 1.0, int(pick.sum())).astype(F)
    yk, xk = np.mgrid[-5:6, -5:6].astype(F)
    out = np.zeros((H, W), F)
    for rad, share in ((0.8, 0.65), (1.4, 0.35)):
        sub = acc * (r.random((H, W)) < share)
        dark = np.exp(-(((xk - SF_LH[0] * rad * 0.3) ** 2 + (yk - SF_LH[1] * rad * 0.3) ** 2) / (rad * 0.9) ** 2))
        lit = np.exp(-(((xk - SF_SD[0] * rad * 1.1) ** 2 + (yk - SF_SD[1] * rad * 1.1) ** 2) / (rad * 0.6) ** 2))
        out += cv2.filter2D(sub, -1, (dark * -0.45 + lit * 0.16).astype(F))
    return out


def sf_view(X, Y):
    """Unit rays from a camera a little above the card (a wide lens), so a flat mirror shows a different part of the
    sky across the card."""
    f = 980.0
    v = np.dstack([(X - 450) / f, (Y - 800) / f, -np.ones_like(X)]).astype(F)
    return v / np.linalg.norm(v, axis=2, keepdims=True)


def sf_mirror(v, n):
    return v - 2 * (v * n).sum(2, keepdims=True) * n


def sf_ground(seed, X, Y, s):
    alb, n, wet, crest = sf_sand(seed, X, Y, s)
    v = sf_view(X, Y)
    ndl = np.clip(sf_dot(n, SF_L), 0, 1) / SF_L[2]
    light = SF_KS * SF_SUN * (1 + 0.75 * (ndl - 1))[..., None] + SF_KF * SF_FILL
    base = alb * light
    sky = sf_sky(sf_mirror(v, n))
    # soft dawn clouds drifting in the reflection
    cl = fbm(H, W, 2.2, 4, seed + 11)
    sky = sf_mix(sky, np.zeros_like(sky) + C('#F6D2BC'), 0.55 * sf_ss(0.52, 0.80, cl))
    sky = sf_mix(sky, np.zeros_like(sky) + C('#C8E7DF'), 0.65 * sf_ss(0.50, 0.16, cl))
    # the sheen: where a film of water still lies smooth (in patches, in the troughs) the sand mirrors more
    film = sf_ss(0.35, 0.75, fbm(H, W, 3.5, 3, seed + 13))
    kr = 0.16 + 0.20 * film + 0.08 * wet - 0.06 * crest
    img = base * (1 - kr[..., None]) + sky * kr[..., None]
    img = img * (1 + sf_holes(seed + 12, s))[..., None]
    return img, alb, wet


# ------------------------------------------------------------------ the water's film
def sf_water(img, alb, seed, X, Y, s, ye):
    """The glassy sheet of the wave pulling back: the sand under it refracted by its wavelets, the sun's caustic net on
    the sand, a sea-foam tint and the sky's reflection."""
    y1 = int(min(H, ye.max() + 24))
    sl = slice(0, y1)
    sx, sy, ss_ = X[sl], Y[sl], s[sl]
    dep = sf_ss(0, 170, -ss_)
    # wavelets, long along the shore
    hw = cv2.resize(fbm(y1, W // 2, 15, 2, seed + 1), (W, y1), interpolation=cv2.INTER_CUBIC)
    hw = hw + 0.35 * cv2.resize(fbm(y1, W // 2, 34, 2, seed + 2), (W, y1), interpolation=cv2.INTER_CUBIC)
    gx = cv2.Sobel(hw, cv2.CV_32F, 1, 0, ksize=3) / 8.0
    gy = cv2.Sobel(hw, cv2.CV_32F, 0, 1, ksize=3) / 8.0
    gsd = float(np.sqrt((gx ** 2 + gy ** 2).mean())) + 1e-6
    gx, gy = gx / gsd, gy / gsd                          # unit-spread slopes
    # caustics: shoot two rays per pixel each way through the wavelets and count where they land on the sand
    k = 2
    gxu = cv2.resize(gx, (W * k, y1 * k), interpolation=cv2.INTER_LINEAR)
    gyu = cv2.resize(gy, (W * k, y1 * k), interpolation=cv2.INTER_LINEAR)
    du = cv2.resize(dep, (W * k, y1 * k), interpolation=cv2.INTER_LINEAR)
    yy, xx = np.mgrid[0:y1 * k, 0:W * k].astype(F)
    foc = 7.5 * (0.15 + 0.85 * du)
    lx = (xx + 0.5) / k - 0.5 + foc * gxu
    ly = (yy + 0.5) / k - 0.5 + foc * gyu
    ix = np.clip(np.floor(lx + 0.5).astype(np.int64), 0, W - 1)
    iy = np.clip(np.floor(ly + 0.5).astype(np.int64), 0, y1 - 1)
    cnt = np.bincount((iy * W + ix).ravel(), minlength=y1 * W).astype(F).reshape(y1, W) / (k * k)
    caus = np.clip(blur(cnt, 0.9) - 1.0, -0.7, 2.5)
    # the sand under the water: wet, refracted
    under = alb[sl] * (SF_KS * SF_SUN + SF_KF * SF_FILL) * 1.05
    mx = (sx - gx * 2.2 * dep).astype(F)
    my = (sy - gy * 2.2 * dep).astype(F)
    under = cv2.remap(under.astype(F), mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    tint = np.exp(-np.array([0.24, 0.05, 0.0], F) * (0.4 + 1.6 * dep)[..., None])
    col = under * tint * (1 + 0.45 * caus * sf_ss(0.0, 0.5, dep))[..., None] * np.array([1.0, 0.985, 0.95], F) ** caus[..., None]
    # the surface mirrors the sky, more where the sheet is deeper; a few hot glints
    nw = np.dstack([-gx * 0.035, -gy * 0.035, np.ones_like(gx)])
    nw /= np.linalg.norm(nw, axis=2, keepdims=True)
    sky = sf_sky(sf_mirror(sf_view(sx, sy), nw))
    kr = (0.26 + 0.24 * dep) * sf_ss(-1, -8, ss_)
    col = col * (1 - kr[..., None]) + sky * kr[..., None]
    gl = np.power(np.clip(sf_dot(nw, SF_HV), 0, 1), 3000) * sf_ss(0.05, 0.6, dep)
    col = col + (gl * 0.8)[..., None] * SF_SUN
    on = sf_ss(1.5, -3.0, ss_)
    img[sl] = img[sl] * (1 - on[..., None]) + col * on[..., None]
    return img


def sf_foam(img, seed, X, Y, s, ye):
    """The foam of the retreating wave: a bright rim of packed bubbles at its edge that opens seaward into a lace of
    thin strands round wavy cells, thickened where three cells meet and torn in places, with tiny bubbles in it and a
    soft shadow on the sand under the water."""
    r = rng(seed)
    y1 = int(min(H, ye.max() + 30))
    sl = slice(0, y1)
    sx, sy, ss_ = X[sl], Y[sl], s[sl]
    # cell centres on a jittered grid that follows the edge, the cells growing seaward
    hx, hd = [], []
    dd = 1.0
    while dd < 360:
        c = 6.0 + 0.17 * dd
        n = int((W + 140) / c) + 2
        hx.append(-70 + (np.arange(n) + r.uniform(0, 1)) * c + r.uniform(-0.40, 0.40, n) * c)
        hd.append(dd + r.uniform(-0.40, 0.40, n) * c)
        dd += c * 0.86
    hx = np.concatenate(hx).astype(F)
    hd = np.concatenate(hd).astype(F)
    hy = sf_edge(hx) - hd
    keep = hy > -90
    hx, hy, hd = hx[keep], hy[keep], hd[keep]
    tree = cKDTree(np.c_[hx, hy])
    # bend the cell walls
    wx = (fbm(y1, W, 34, 2, seed + 6) - 0.5) * 9
    wy = (fbm(y1, W, 34, 2, seed + 7) - 0.5) * 9
    d, idx = tree.query(np.c_[(sx + wx).ravel(), (sy + wy).ravel()], k=3)
    e = (0.5 * (d[:, 1] - d[:, 0])).reshape(sx.shape).astype(F)          # distance to the nearest wall
    j3 = (0.5 * (d[:, 2] - d[:, 0])).reshape(sx.shape).astype(F)         # small near a junction of three cells
    hdc = hd[idx[:, 0]].reshape(sx.shape)
    half = 0.5 * (6.0 + 0.17 * hdc)
    # how much of each cell is foam: nearly all of it in the packed rim, thin strands in the lace (wider in patches,
    # torn in others), then nothing
    patch = fbm(1, W + 200, 7, 2, seed + 3)[0]
    pa = patch[np.clip((sx + 100).astype(np.int32), 0, W + 199)]
    tear = fbm(y1, W, 26, 2, seed + 8)
    phi = 0.88 * np.exp(-hdc / 12.0) + 0.20 * sf_ss(250 * (0.45 + 0.9 * pa), 60, hdc) * sf_ss(0.30, 0.55, tear)
    phi = phi + 0.12 * sf_ss(0.62, 0.80, tear) * sf_ss(300, 80, hdc)
    wall = phi * half                                                     # half-width of the strands, px
    cov = np.maximum(wall - e, (wall * 1.9 - j3) * 0.9)
    env = sf_ss(-360, -240, ss_)
    a = np.clip(cov / 0.9 + 0.5, 0, 1) * env
    thick = np.clip(cov / 2.2, 0, 1) * env
    # the rim: a solid, slightly wavy band right at the edge, its land side crisp
    edge_n = (fbm(y1, W, 60, 2, seed + 4) - 0.5) * 2.5
    rimw = 3.5 + 4.5 * fbm(1, W, 14, 2, seed + 5)[0][None, :]
    rim = sf_ss(-rimw - 2.5, -rimw + 1.0, ss_)
    a = np.maximum(a, rim * 0.98) * sf_ss(1.0, -1.0, ss_ + edge_n)
    thick = np.maximum(thick, rim * 0.85) * sf_ss(1.0, -1.0, ss_ + edge_n)
    # shading: domed strands lit from the sun's side; tiny bubbles glinting in them
    nf = sf_norm(blur(thick, 0.7) * 2.0)
    ndl = np.clip(sf_dot(nf, SF_L), 0, 1) / SF_L[2]
    lum = 0.86 + 0.14 * np.clip(ndl, 0, 1.6)
    bub = np.zeros_like(a)
    pick = r.random(a.shape) < 0.14 * (a > 0.4)
    bub[pick] = 1.0
    yk, xk = np.mgrid[-3:4, -3:4].astype(F)
    ring = np.exp(-((np.hypot(xk, yk) - 1.3) / 0.5) ** 2) * -0.07 + np.exp(-((xk + 0.5) ** 2 + (yk + 0.6) ** 2) / 0.35) * 0.18
    lum = lum + cv2.filter2D(bub, -1, ring.astype(F)) * a
    foam = np.array(C('#FCFCF9'), F) * lum[..., None]
    foam = foam * sf_mix(np.array([0.93, 0.965, 1.0], F), np.array([1.0, 1.0, 1.0], F), np.clip(ndl, 0, 1))
    # its shadow on the sand under the thin water, then the foam itself
    shf = np.float32([[1, 0, SF_SD[0] * 4.0], [0, 1, SF_SD[1] * 4.0]])
    sh = cv2.warpAffine(blur(a * (0.5 + 0.5 * thick), 1.5), shf, (W, y1), borderMode=cv2.BORDER_REPLICATE)
    base = img[sl] * (1 - 0.20 * sh * (1 - a))[..., None]
    img[sl] = base * (1 - a[..., None]) + foam * a[..., None]
    # a few loose bubbles left on the sand just above the edge
    bb = np.zeros((y1, W), F)
    m = r.random((y1, W)) < 0.006 * np.exp(-np.clip(ss_, 0, None) / 16) * (ss_ > 0.5)
    bb[m] = r.uniform(0.5, 1.0, int(m.sum())).astype(F)
    dot = np.exp(-(xk ** 2 + yk ** 2) / 0.9) * 0.50 - np.exp(-((xk - SF_SD[0]) ** 2 + (yk - SF_SD[1]) ** 2) / 1.2) * 0.12
    img[sl] = img[sl] + cv2.filter2D(bb, -1, dot.astype(F))[..., None]
    return img


# ------------------------------------------------------------------ treasures: geometry over their own boxes
class Piece:
    """One thing on the sand, worked out at SF_SS x over its box: coverage a, height h (card px), normals n, the
    sample positions X, Y in card px, and how it is to be shaded."""

    def __init__(self, x0, y0, x1, y1):
        S = SF_SS
        self.x0, self.y0, self.x1, self.y1 = int(x0), int(y0), int(x1), int(y1)
        hh, ww = (self.y1 - self.y0) * S, (self.x1 - self.x0) * S
        j, i = np.mgrid[0:hh, 0:ww].astype(F)
        self.X = self.x0 - 0.5 + (i + 0.5) / S
        self.Y = self.y0 - 0.5 + (j + 0.5) / S
        self.shape = (hh, ww)

    def down(self, a):
        w, h = self.x1 - self.x0, self.y1 - self.y0
        if a.ndim == 2:
            return cv2.resize(a.astype(F), (w, h), interpolation=cv2.INTER_AREA)
        return np.dstack([cv2.resize(a[..., i].astype(F), (w, h), interpolation=cv2.INTER_AREA) for i in range(a.shape[2])])

    def up(self, img):
        hh, ww = self.shape
        return cv2.resize(img[self.y0:self.y1, self.x0:self.x1].astype(F), (ww, hh), interpolation=cv2.INTER_LINEAR)

    def finish_geo(self, h):
        self.h = blur(h, 0.45 * SF_SS) * (self.a > 0.001)
        self.n = sf_norm(blur(h, 0.45 * SF_SS), 1.0 / SF_SS)


def sf_box(cx, cy, rad, pad=6):
    return cx - rad - pad, cy - rad - pad, cx + rad + pad + 1, cy + rad + pad + 1


def sf_glass(cx, cy, R, ang, seed, thick, tint, nv=5, elong=1.2, rnd=0.21):
    """A piece of sea glass: a rounded polygon (blurred and cut), a rounded bevel from its inside distance and the faint
    curve of the bottle it was."""
    r = rng(seed)
    th = np.linspace(0, 2 * np.pi, nv, endpoint=False) + r.uniform(-0.28, 0.28, nv) * 2 * np.pi / nv
    rad = R * r.uniform(0.82, 1.12, nv)
    px, py = rad * np.cos(th) * elong, rad * np.sin(th) / elong
    ca, sa = np.cos(ang), np.sin(ang)
    vx, vy = cx + px * ca - py * sa, cy + px * sa + py * ca
    p = Piece(*sf_box(cx, cy, R * max(elong, 1.0) * 1.15))
    S = SF_SS
    hh, ww = p.shape
    m = np.zeros((hh, ww), np.uint8)
    q = np.round(np.c_[(vx - p.x0 + 0.5) * S - 0.5, (vy - p.y0 + 0.5) * S - 0.5] * 16).astype(np.int32)
    cv2.fillPoly(m, [q], 255, lineType=cv2.LINE_AA, shift=4)
    sg = rnd * R * S
    g = cv2.GaussianBlur(m.astype(F) / 255, (0, 0), sg)
    p.a = np.clip((g - 0.5) * sg * 2.5066 / 1.2 + 0.5, 0, 1)
    d = cv2.distanceTransform((g > 0.5).astype(np.uint8), cv2.DIST_L2, 5).astype(F) / S
    d = d + np.clip((g - 0.5) * sg * 2.5066, -1, 1) / S * 0.5
    bw = min(thick * 1.25, R * 0.62)
    t = np.clip(d / bw, 0, 1)
    prof = np.sqrt(np.clip(1 - (1 - t) ** 2, 0, 1))
    u = ((p.X - cx) * ca + (p.Y - cy) * sa) / R
    v = (-(p.X - cx) * sa + (p.Y - cy) * ca) / R
    side = r.choice([-1, 1])
    bend = 1 - 0.22 * (v - 0.15 * side) ** 2 + 0.06 * u * side
    wav = fbm(hh, ww, max(2, ww / (S * 14)), 3, seed + 1) - 0.5
    h = thick * prof * (0.86 + 0.14 * bend) + 0.9 * wav * prof
    p.finish_geo(h)
    # the frost: fine pits and the odd C-shaped bruise, as a roughness that scatters more light
    p.frost = 0.78 + 0.22 * fbm(hh, ww, max(2, ww / (S * 3)), 3, seed + 2)
    p.kind, p.tint, p.R, p.cx, p.cy, p.thick = 'glass', np.array(tint, F), R, cx, cy, thick
    tn = np.array(tint, F)
    p.T = np.clip(0.30 + 0.62 * tn, 0, 1)                 # what light gets through it, for its shadow
    return p


def sf_cowrie(cx, cy, L, Wd, ang, seed, hgt=None, pal=None):
    """A glossy cowrie lying on its belly: an egg-shaped dome like porcelain, honey-fawn with a darker band across and
    small round chestnut spots, the margins pale with a few dark dots, a pale line down the back where the mantle met."""
    r = rng(seed)
    p = Piece(*sf_box(cx, cy, L * 0.55))
    ca, sa = np.cos(ang), np.sin(ang)
    u = ((p.X - cx) * ca + (p.Y - cy) * sa) / (L / 2)
    v = (-(p.X - cx) * sa + (p.Y - cy) * ca) / (Wd / 2)
    v = v * (1 + 0.07 * u)                               # a touch broader toward one end
    q = np.sqrt(u * u + v * v)
    p.a = np.clip((1 - q) * Wd / 2 * SF_SS * 0.9 + 0.5, 0, 1)
    hgt = hgt or Wd * 0.44
    h = hgt * np.sqrt(np.clip(1 - q ** 2.4, 0, 1))
    p.finish_geo(h)
    pal = pal or ('#C99A68', '#F2E8D8', '#4E2E1E', '#3E271C', '#A97A4E')
    back, marg, spot, dotc, bandc = [np.array(C(c), F) for c in pal]
    col = np.zeros(p.shape + (3,), F) + back * (0.94 + 0.10 * fbm(*p.shape, 5, 2, seed + 1))[..., None]
    col = sf_mix(col, np.zeros_like(col) + bandc, 0.50 * np.exp(-((u - 0.02) / 0.24) ** 2) * (q < 0.85))
    col = sf_mix(col, np.zeros_like(col) + marg, sf_ss(0.74, 0.92, q))
    sp = np.zeros(p.shape, F)
    halo = np.zeros(p.shape, F)
    for _ in range(105):
        a_ = r.uniform(0, 2 * np.pi)
        rr = np.sqrt(r.uniform(0, 1)) * 0.86
        su, sv = rr * np.cos(a_), rr * np.sin(a_)
        rs = r.uniform(0.032, 0.070) * (1.10 - 0.45 * rr)
        dist = np.hypot(u - su, (v - sv) * Wd / L)
        sp = np.maximum(sp, np.clip((rs - dist) / 0.008 + 0.5, 0, 1) * r.uniform(0.70, 1.0))
        halo = np.maximum(halo, np.clip((rs * 1.55 - dist) / 0.010 + 0.5, 0, 1))
    sp, halo = sp * sf_ss(0.88, 0.76, q), halo * sf_ss(0.88, 0.76, q)
    col = sf_mix(col, np.minimum(col * 1.22, 1.0), halo * 0.55)
    col = sf_mix(col, np.zeros_like(col) + spot, sp * 0.90)
    dt = np.zeros(p.shape, F)
    for _ in range(46):
        a_ = r.uniform(0, 2 * np.pi)
        rr = r.uniform(0.90, 0.97)
        su, sv = rr * np.cos(a_), rr * np.sin(a_)
        dist = np.hypot(u - su, (v - sv) * Wd / L)
        dt = np.maximum(dt, np.clip((r.uniform(0.016, 0.026) - dist) / 0.007 + 0.5, 0, 1))
    col = sf_mix(col, np.zeros_like(col) + dotc, dt * 0.70)
    col = sf_mix(col, marg * 1.02, 0.65 * np.exp(-((v + 0.14 + 0.05 * u * u) / 0.030) ** 2) * (q < 0.86))
    p.alb = col
    p.kind, p.gloss, p.T = 'shell', 1.0, np.array([0.05, 0.05, 0.05], F)
    p.porcelain = True
    return p


def sf_cockle(cx, cy, R, ang, seed, hgt=None, nrib=18, pal=None):
    """A ribbed cockle lying hollow side down: a rounded fan from a little beak, its radial ribs crimping the margin,
    with concentric growth bands in apricot and rose, rosier toward the beak."""
    p = Piece(*sf_box(cx, cy, R * 1.25))
    ca, sa = np.cos(ang), np.sin(ang)
    u = (p.X - cx) * ca + (p.Y - cy) * sa
    v = -(p.X - cx) * sa + (p.Y - cy) * ca              # the beak toward -v
    dv = v + 1.02 * R
    rho = np.hypot(u, dv)
    psi = np.arctan2(u, dv)
    pm = 1.12
    rib = np.cos((psi + pm) / (2 * pm) * nrib * 2 * np.pi)
    dc = R - np.hypot(u * 1.02, v - 0.10 * R) + 1.5 * (0.5 + 0.5 * rib) * sf_ss(0.9 * R, 1.6 * R, rho)
    dw = (pm - np.abs(psi)) * rho * 0.85
    k = 0.30 * R
    hk = np.clip(k - np.abs(dc - dw), 0, None) / k
    d = np.minimum(dc, dw) - hk * hk * k / 4
    p.a = np.clip(d * SF_SS + 0.5, 0, 1)
    hgt = hgt or R * 0.40
    t = np.clip(d / (0.62 * R), 0, 1)
    h = hgt * np.sqrt(np.clip(1 - (1 - t) ** 2, 0, 1)) * (1 - 0.28 * np.clip(rho / (2.0 * R), 0, 1))
    h = h + 0.08 * hgt * (0.5 + 0.5 * rib) ** 1.4 * sf_ss(0.15 * R, 0.9 * R, rho) * t ** 0.3
    gl = fbm(*p.shape, 5, 2, seed + 1)
    gro = np.sin(rho * 2 * np.pi / 4.0 + 4 * gl)
    h = h + 0.010 * hgt * gro * t
    p.finish_geo(h)
    pal = pal or ('#F4E9DC', '#EDB996', '#D9958C', '#B9879A')
    base, apr, rose, umb = [np.array(C(c), F) for c in pal]
    bands = fbm(1, 500, 34, 3, seed + 2)[0]
    bnd = bands[np.clip((rho / (2.2 * R) * 499).astype(np.int32), 0, 499)]
    col = np.zeros(p.shape + (3,), F) + base
    col = sf_mix(col, np.zeros_like(col) + apr, np.clip((bnd - 0.44) * 3.2, 0, 0.80))
    col = sf_mix(col, np.zeros_like(col) + rose, np.clip((bnd - 0.60) * 4.0, 0, 0.65))
    col = sf_mix(col, np.zeros_like(col) + umb, sf_ss(0.55 * R, 0.08 * R, rho) * 0.85)
    col = col * (0.92 + 0.10 * (0.5 + 0.5 * rib) * sf_ss(0.1 * R, 0.5 * R, rho))[..., None]
    col = col * (1 - 0.07 * (gro > 0.8))[..., None]
    p.alb = col
    p.kind, p.gloss, p.T = 'shell', 0.40, np.array([0.12, 0.10, 0.09], F)
    return p


def sf_auger(cx, cy, L, Wd, ang, seed, nwh=12):
    """A small auger shell: a long slim spire of whorls from the apex to the body whorl, cream with a chestnut band
    under each suture and pale flames."""
    p = Piece(*sf_box(cx, cy, L * 0.56))
    ca, sa = np.cos(ang), np.sin(ang)
    u = ((p.X - cx) * ca + (p.Y - cy) * sa) / L + 0.5     # 0 at the apex, 1 at the base
    v = (-(p.X - cx) * sa + (p.Y - cy) * ca)
    w = Wd / 2 * np.clip(u, 0, 1) ** 0.85
    w = np.where(u > 0.86, Wd / 2 * np.sqrt(np.clip(1 - ((u - 0.86) / 0.15) ** 2, 0, 1)) * 0.86 ** 0.85 + 0 * u, w)
    p.a = np.clip((w - np.abs(v)) * SF_SS * 0.9 + 0.5, 0, 1) * (u > -0.01) * (u < 1.02)
    vv = np.clip(np.abs(v) / np.maximum(w, 0.3), 0, 1)
    phase = nwh * np.clip(u, 0, 1) ** 0.8 + 0.18 * v / np.maximum(w, 0.3)
    fr = phase - np.floor(phase)
    bulge = 0.70 + 0.30 * np.sin(np.pi * fr) ** 0.6
    h = w * 0.9 * np.sqrt(np.clip(1 - vv ** 2, 0, 1)) * bulge
    p.finish_geo(h)
    cream, band, flame = np.array(C('#EFE2CC'), F), np.array(C('#8E5E40'), F), np.array(C('#C69A72'), F)
    col = np.zeros(p.shape + (3,), F) + cream
    col = sf_mix(col, np.zeros_like(col) + band, np.exp(-((fr - 0.16) / 0.09) ** 2) * 0.80)
    col = sf_mix(col, np.zeros_like(col) + flame, (np.sin(phase * 2 * np.pi * 0.5 + v * 1.2) > 0.55) * 0.35 * (fr > 0.3))
    col = col * (1 - 0.35 * np.exp(-(fr / 0.035) ** 2))[..., None]
    p.alb = col
    p.kind, p.gloss, p.T = 'shell', 0.85, np.array([0.06, 0.06, 0.06], F)
    return p


def sf_curve(pts, n=16):
    """Catmull-Rom curve through points."""
    P = np.array(pts, F)
    Q = np.vstack([P[:1], P, P[-1:]])
    out = []
    for i in range(1, len(Q) - 2):
        for t in np.linspace(0, 1, n, endpoint=False):
            t2, t3 = t * t, t * t * t
            out.append(0.5 * ((2 * Q[i]) + (-Q[i - 1] + Q[i + 1]) * t + (2 * Q[i - 1] - 5 * Q[i] + 4 * Q[i + 1] - Q[i + 2]) * t2
                              + (-Q[i - 1] + 3 * Q[i] - 3 * Q[i + 1] + Q[i + 2]) * t3))
    out.append(P[-1])
    return np.array(out, F)


def sf_weed(pts, seed, scale=1.0):
    """A sprig of sargassum washed up: a thin wiry stem with narrow olive-amber blades along it and clusters of little
    round air bladders, all lying flat and wet; the light comes through the blades golden."""
    r = rng(seed)
    main = sf_curve(pts)
    seg = np.diff(main, axis=0)
    cum = np.concatenate([[0.0], np.cumsum(np.hypot(seg[:, 0], seg[:, 1]))]).astype(F)
    parts = []                                          # ('stem', pts, rad) / ('leaf', p0, ang, L, Wd) / ('bead', c, rad)
    parts.append(('stem', main, 1.25 * scale))
    side = 1
    sv = 10.0
    while sv < cum[-1] - 6:
        i = int(np.clip(np.searchsorted(cum, sv) - 1, 0, len(seg) - 1))
        P0 = main[i] + seg[i] * (sv - cum[i]) / max(np.hypot(*seg[i]), 1e-6)
        ta = np.arctan2(seg[i][1], seg[i][0])
        if r.random() < 0.72:
            L = r.uniform(13, 21) * scale * (0.7 + 0.3 * (1 - sv / cum[-1]))
            parts.append(('leaf', P0, ta + side * r.uniform(0.55, 0.95), L, r.uniform(3.4, 4.6) * scale))
        else:
            a2 = ta + side * r.uniform(0.6, 1.1)
            for k in range(int(r.integers(2, 4))):
                c = P0 + np.array([np.cos(a2 + k * 0.6 * side), np.sin(a2 + k * 0.6 * side)], F) * (4.5 + 3.2 * k) * scale
                parts.append(('stem', np.array([P0, c], F), 0.6 * scale))
                parts.append(('bead', c, r.uniform(2.2, 3.1) * scale))
        side = -side
        sv += r.uniform(9, 14) * scale
    allp = np.vstack([main] + [p_[1][None, :] if p_[0] != 'stem' else p_[1] for p_ in parts[1:]])
    x0, y0 = allp.min(0) - 26 * scale
    x1, y1 = allp.max(0) + 26 * scale
    p = Piece(x0, y0, x1, y1)
    S = SF_SS
    hh, ww = p.shape
    h = np.zeros((hh, ww), F)
    kind = np.zeros((hh, ww), np.int8)
    rib = np.zeros((hh, ww), F)
    for pt in parts:
        if pt[0] == 'stem':
            m = np.full((hh, ww), 255, np.uint8)
            q = np.round(np.c_[(pt[1][:, 0] - p.x0 + 0.5) * S - 0.5, (pt[1][:, 1] - p.y0 + 0.5) * S - 0.5] * 16).astype(np.int32)
            cv2.polylines(m, [q], False, 0, 1, cv2.LINE_8, shift=4)
            d = cv2.distanceTransform(m, cv2.DIST_L2, 5).astype(F) / S
            hp = pt[2] * np.sqrt(np.clip(1 - (d / pt[2]) ** 2, 0, 1))
            code = 1
        elif pt[0] == 'leaf':
            _, P0, ang, L, Wd = pt
            ca, sa = np.cos(ang), np.sin(ang)
            a_ = (p.X - P0[0]) * ca + (p.Y - P0[1]) * sa
            b_ = -(p.X - P0[0]) * sa + (p.Y - P0[1]) * ca
            t = np.clip(a_ / L, 0, 1)
            w = Wd / 2 * np.clip(np.sin(np.pi * t), 0, 1) ** 0.6 * (1 + 0.10 * np.sin(t * 40)) * ((a_ > 0) & (a_ < L))
            bb = np.abs(b_ - 1.2 * np.sin(np.pi * t) * (1 if ang > 0 else -1))
            hp = 1.1 * np.sqrt(np.clip(1 - (bb / np.maximum(w, 1e-3)) ** 2, 0, 1)) * (w > 0.05) + 0.35 * np.exp(-(bb / 0.5) ** 2) * (w > 0.3)
            rib = np.maximum(rib, np.exp(-(bb / 0.45) ** 2) * (w > 0.3) * (hp >= h))
            code = 2
        else:
            _, c, rb = pt
            d = np.hypot(p.X - c[0], p.Y - c[1])
            hp = (rb * 0.9) * np.sqrt(np.clip(1 - (d / rb) ** 2, 0, 1)) + 0.3 * (d < rb)
            code = 3
        top = hp > h
        kind[top] = code
        h = np.maximum(h, hp)
    p.a = np.clip(h * 2.2 * S / 3.0, 0, 1)
    p.finish_geo(h)
    tone = fbm(hh, ww, 4, 2, seed + 1)
    olive = sf_mix(np.zeros((hh, ww, 3), F) + C('#8E7A3C'), np.zeros((hh, ww, 3), F) + C('#7A5A2E'), tone)
    col = olive.copy()
    col = np.where((kind == 1)[..., None], olive * 0.82, col)
    col = np.where((kind == 3)[..., None], sf_mix(olive, np.zeros_like(olive) + C('#A88A44'), 0.5), col)
    col = col * (1 - 0.25 * rib)[..., None]
    p.alb = col
    p.leafmask = (kind == 2).astype(F)
    p.kind, p.gloss, p.T = 'weed', 0.9, np.array([0.42, 0.36, 0.20], F)
    p.rad = 1.25 * scale
    return p


# ------------------------------------------------------------------ the scene
GLASS = {
    'foam': (0.70, 0.90, 0.80),       # sea-foam green
    'aqua': (0.64, 0.87, 0.90),
    'celadon': (0.80, 0.89, 0.75),
    'white': (0.94, 0.96, 0.95),
    'amber': (0.93, 0.68, 0.36),
    'cobalt': (0.26, 0.44, 0.88),
}


def sf_scene(seed):
    e = lambda x: float(sf_edge(np.array([x], F))[0])   # noqa: E731
    G = GLASS
    P = []
    # along the tide line, rising to the right with the water's edge
    P.append(sf_glass(112, e(112) + 78, 31, 0.5, seed + 1, 10, G['celadon'], nv=5, elong=1.25))
    P.append(sf_weed([(186, e(186) + 40), (224, e(224) + 50), (262, e(262) + 44), (304, e(304) + 58), (344, e(344) + 50)], seed + 2, 0.9))
    P.append(sf_glass(226, e(226) + 104, 44, -0.35, seed + 3, 13, G['foam'], nv=6, elong=1.18))
    P.append(sf_auger(150, e(150) + 156, 70, 17, 0.35, seed + 4))
    P.append(sf_glass(318, e(318) + 140, 22, 1.1, seed + 5, 8, G['white'], nv=4, elong=1.1))
    P.append(sf_cowrie(390, e(390) + 92, 78, 52, -0.20, seed + 6))
    P.append(sf_glass(474, e(474) + 54, 35, 0.9, seed + 7, 11, G['aqua'], nv=5, elong=1.3))
    P.append(sf_glass(498, e(498) + 142, 20, -0.6, seed + 8, 8, G['amber'], nv=4, elong=1.15))
    P.append(sf_glass(578, e(578) + 92, 24, 0.2, seed + 9, 9, G['cobalt'], nv=5, elong=1.2))
    P.append(sf_cockle(664, e(664) + 64, 40, 0.55, seed + 10))
    P.append(sf_glass(742, e(742) + 132, 19, -0.9, seed + 11, 7, G['foam'], nv=4, elong=1.2))
    P.append(sf_glass(790, e(790) + 52, 33, 1.4, seed + 12, 11, G['aqua'], nv=6, elong=1.25))
    P.append(sf_glass(846, e(846) + 128, 25, 0.3, seed + 13, 9, G['white'], nv=5, elong=1.15))
    # a few small chips straying below the line
    P.append(sf_glass(282, e(282) + 196, 11, 0.7, seed + 14, 5, G['foam'], nv=4))
    P.append(sf_glass(612, e(612) + 186, 10, -0.3, seed + 15, 5, G['celadon'], nv=4))
    P.append(sf_glass(426, e(426) + 186, 9, 0.2, seed + 16, 4, G['white'], nv=4))
    # a little cluster gathered in the lower right corner
    P.append(sf_weed([(918, 1352), (856, 1370), (800, 1400), (752, 1424), (722, 1462)], seed + 20, 1.0))
    P.append(sf_cockle(778, 1478, 52, -0.35, seed + 21, pal=('#F5ECE0', '#EDC0A0', '#DFA39A', '#B8909E')))
    P.append(sf_glass(682, 1392, 33, 0.25, seed + 22, 11, G['foam'], nv=5, elong=1.25))
    P.append(sf_glass(618, 1478, 19, -0.5, seed + 23, 8, G['cobalt'], nv=4, elong=1.2))
    P.append(sf_glass(846, 1572, 26, 0.9, seed + 24, 9, G['white'], nv=5, elong=1.2))
    P.append(sf_cowrie(560, 1554, 46, 31, 0.5, seed + 25, pal=('#D2A676', '#F4EBDD', '#5A3424', '#45291E', '#B08656')))
    P.append(sf_glass(708, 1574, 15, 1.2, seed + 26, 6, G['amber'], nv=4))
    P.append(sf_glass(860, 1420, 15, 0.4, seed + 27, 6, G['aqua'], nv=4))
    return P


# ------------------------------------------------------------------ shadows, caustics and contact shade on the sand
def sf_stack(P):
    """The height of everything on the sand and what light gets through it, over the whole card."""
    Hh = np.zeros((H, W), F)
    T = np.ones((H, W, 3), F)
    for p in P:
        sl = (slice(max(p.y0, 0), min(p.y1, H)), slice(max(p.x0, 0), min(p.x1, W)))
        oy, ox = sl[0].start - p.y0, sl[1].start - p.x0
        hh, ww = sl[0].stop - sl[0].start, sl[1].stop - sl[1].start
        a = p.down(p.a)[oy:oy + hh, ox:ox + ww]
        h = p.down(p.h * p.a)[oy:oy + hh, ox:ox + ww]
        Hh[sl] = np.maximum(Hh[sl], h)
        T[sl] = np.where((a > 0.02)[..., None], p.T[None, None, :], T[sl])
    return Hh, T


def sf_cast(img, P, Hh, T, bands):
    """Shadows: march toward the sun over the height of everything, keeping the colour of what the light went through;
    a little contact shade round each thing, and the soft caustic each glass piece focuses beyond itself."""
    for y0, y1 in bands:
        hb, tb = Hh[y0:y1], T[y0:y1]
        hgt, wid = hb.shape
        dmax = float(hb.max()) / SF_TAN * 1.05 + 2
        shade = np.ones((hgt, wid, 3), F)
        for t in np.geomspace(0.6, max(2.0, dmax), SF_STEPS):
            M_ = np.float32([[1, 0, -t * SF_LH[0]], [0, 1, -t * SF_LH[1]]])
            hd = cv2.warpAffine(hb, M_, (wid, hgt), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT) - t * SF_TAN
            occ = blur(np.clip(hd / (0.8 + 0.06 * t), 0, 1), 0.5 + 0.07 * t)
            td = cv2.warpAffine(tb, M_, (wid, hgt), flags=cv2.INTER_NEAREST, borderMode=cv2.BORDER_CONSTANT, borderValue=(1, 1, 1))
            shade = np.minimum(shade, 1 - occ[..., None] * (1 - td))
        # contact shade where the sand meets a thing
        ao = 1 - 0.30 * np.clip(blur(hb, 2.0) / 5.0, 0, 1) - 0.14 * np.clip(blur(hb, 7.0) / 9.0, 0, 1)
        lit = (SF_KS * SF_SUN * shade + SF_KF * SF_FILL) / (SF_KS * SF_SUN + SF_KF * SF_FILL)
        img[y0:y1] = img[y0:y1] * lit * ao[..., None]
    # caustics: the light each glass piece gathers lands as a soft bright spot of its colour beyond its middle
    X, Y = grid(H, W)
    for p in P:
        if p.kind != 'glass':
            continue
        off = p.R * 0.30 + p.thick / SF_TAN * 0.65
        cx, cy = p.cx + SF_SD[0] * off, p.cy + SF_SD[1] * off
        b = (slice(max(0, int(cy - 3 * p.R)), min(H, int(cy + 3 * p.R))), slice(max(0, int(cx - 3 * p.R)), min(W, int(cx + 3 * p.R))))
        lx, ly = X[b] - cx, Y[b] - cy
        pa = lx * SF_SD[0] + ly * SF_SD[1]
        pb = -lx * SF_SD[1] + ly * SF_SD[0]
        spot = np.exp(-((pa / (0.55 * p.R)) ** 2 + (pb / (0.36 * p.R)) ** 2))
        sat = np.clip(p.tint * 1.35 - 0.30, 0.02, 1.2)
        img[b] = img[b] + (spot * 0.16)[..., None] * sat * SF_SUN
    return img


# ------------------------------------------------------------------ shading the treasures
def sf_render_glass(img, p):
    S = SF_SS
    n, h = p.n, p.h
    under = p.up(img)
    jj, ii = np.mgrid[0:p.shape[0], 0:p.shape[1]].astype(F)
    und = cv2.remap(under, ii - n[..., 0] * 6 * S, jj - n[..., 1] * 6 * S, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    und = 0.25 * und + 0.75 * blur(und, 3.5 * S)          # frosted: the sand under it is seen diffused
    tint = p.tint
    ab = -np.log(np.clip(tint, 0.02, 0.999))
    ht = np.clip(h / p.thick, 0, 1)
    trans = und * np.exp(-ab[None, None, :] * (0.45 + 0.9 * ht)[..., None]) * 1.06
    nz = np.clip(n[..., 2], 0, 1)
    ndl = np.clip(sf_dot(n, SF_L), 0, 1) / SF_L[2]
    # the frost scatters light inside: a pale body of the glass's own colour
    pastel = np.clip(0.50 + 0.52 * tint, 0, 1.02)
    lightc = SF_KS * SF_SUN + SF_KF * SF_FILL
    scat = pastel * (0.70 + 0.22 * np.clip(ndl, 0, 1.8))[..., None] * lightc * (0.96 + 0.08 * p.frost)[..., None]
    fr_ = np.clip(0.55 + 0.25 * (p.frost - 0.78) / 0.22, 0, 1) * (0.85 + 0.15 * (1 - nz))
    col = trans * (1 - fr_[..., None]) + scat * fr_[..., None]
    # light comes in on the sun's side and glows out of the far side, deep in the glass
    u = ((p.X - p.cx) * SF_SD[0] + (p.Y - p.cy) * SF_SD[1]) / p.R
    sat = np.clip(tint * 1.3 - 0.22, 0.02, 1.1)
    col = col + (sf_ss(-0.2, 0.7, u) * ht ** 0.5 * 0.16)[..., None] * sat * SF_SUN
    # the bevel: deeper colour where it turns from the sun, a bright frosty lip where it faces it
    lh = sf_dot(n, (SF_LH[0], SF_LH[1], 0.0))
    deep = np.clip(-lh * 1.6, 0, 1)[..., None] * (1 - tint)[None, None, :] * 0.6
    col = col * (1 - deep) * (1 - 0.10 * (1 - nz))[..., None]
    col = col + (np.clip(lh * 1.4, 0, 1) * 0.30)[..., None] * np.clip(pastel + 0.12, 0, 1.1) * lightc
    # a wet sheen of the sky over the frost and a soft glint of the sun
    fres = 0.03 + 0.30 * (1 - nz) ** 3
    col = col * (1 - fres[..., None]) + sf_sky(sf_reflect_up(n)) * fres[..., None]
    hn = np.clip(sf_dot(n, SF_HV), 0, 1)
    col = col + ((hn ** 16) * 0.07 + (hn ** 140) * 0.22)[..., None] * SF_SUN
    return sf_put(img, p, col)


def sf_render_opaque(img, p):
    n = p.n
    nz = np.clip(n[..., 2], 0, 1)
    ndl = sf_dot(n, SF_L)
    wrap = np.clip((ndl + 0.20) / 1.20, 0, 1) / ((SF_L[2] + 0.20) / 1.20)
    sky = 0.55 + 0.45 * nz
    lit = SF_KS * SF_SUN * (0.12 + 0.88 * (1 + 0.55 * (wrap - 1)))[..., None] + SF_KF * SF_FILL * sky[..., None]
    col = p.alb * lit
    if p.kind == 'weed':
        # the sun through the thin blades: they glow golden over the bright sand
        under = blur(p.up(img), 2.0 * SF_SS)
        col = col * 0.80 + p.leafmask[..., None] * under * np.array([0.50, 0.42, 0.18], F) * 0.55
    base_r = 0.06 if getattr(p, 'porcelain', False) else 0.04
    fres = p.gloss * (base_r + 0.60 * (1 - nz) ** 5)
    col = col * (1 - fres[..., None]) + sf_sky(sf_reflect_up(n)) * fres[..., None]
    hn = np.clip(sf_dot(n, SF_HV), 0, 1)
    if getattr(p, 'porcelain', False):
        sp = (hn ** 220) * 1.1 + (hn ** 24) * 0.10
    else:
        sp = p.gloss * ((hn ** 70) * 0.55 + (hn ** 12) * 0.05)
    col = col + sp[..., None] * SF_SUN
    return sf_put(img, p, col)


def sf_put(img, p, col):
    rgb, a = p.down(col), p.down(p.a)
    sl = (slice(max(p.y0, 0), min(p.y1, H)), slice(max(p.x0, 0), min(p.x1, W)))
    oy, ox = sl[0].start - p.y0, sl[1].start - p.x0
    hh, ww = sl[0].stop - sl[0].start, sl[1].stop - sl[1].start
    rgb, a = rgb[oy:oy + hh, ox:ox + ww], a[oy:oy + hh, ox:ox + ww]
    img[sl] = img[sl] * (1 - a[..., None]) + rgb * a[..., None]
    return img


def sf_tone(img):
    """Highlights roll off softly instead of clipping."""
    k = 0.86
    return np.where(img < k, img, k + (1 - k) * (1 - np.exp(-(img - k) / (1 - k))))


def d_saif(seed=263):
    X, Y = grid(H, W)
    ye = sf_edge(np.arange(W, dtype=F))
    s = Y - ye[None, :]
    img, alb, wet = sf_ground(seed, X, Y, s)
    img = sf_water(img, alb, seed + 30, X, Y, s, ye)
    img = sf_foam(img, seed + 40, X, Y, s, ye)
    P = sf_scene(seed + 50)
    Hh, T = sf_stack(P)
    img = sf_cast(img, P, Hh, T, ((0, 720), (1200, H)))
    for p in P:
        img = sf_render_glass(img, p) if p.kind == 'glass' else sf_render_opaque(img, p)
    # the low sun warms the sand nearest the sea a little; the far corner stays cool
    g = np.exp(-((X + 100) ** 2 + (Y + 100) ** 2) / 760 ** 2)
    img = img * (1 + 0.035 * g)[..., None] * np.array([1.0, 0.985, 0.96], F) ** g[..., None]
    img = img * 1.035
    img = sf_tone(img)
    return finish(img, 0.06, 0.008, seed + 5)
