"""Colour families of every invitation design, for the colour filter in the design picker.

    python3 source/art/palette.py            # writes source/app/palette.js
    python3 source/art/palette.py --why      # also prints the measured shares of each design

Each design's small artwork (assets/art/<id>-sm.jpg) is measured over the part a phone shows (x 80..820 of 900):
how much of it is near-white or ivory, how much is dark, and how much of its coloured area falls in each hue family
(Lab lightness and chroma decide white, dark and light-red-is-pink; HSV hue decides the family). A design gets its
strongest family and up to two more that cover a good share of the card, plus «ملوّن» (multi) when three or more
strong, saturated hues each take a real part of it. Hand fixes in OVERRIDES below always win, so a rerun after new
designs keeps them; add the new designs there if the measure gets one wrong."""
import json
import re
import sys
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
ART = ROOT / 'assets' / 'art'
SRC = ROOT / 'source' / 'app' / 'designs.js'
OUT = ROOT / 'source' / 'app' / 'palette.js'
ORDER = ['white', 'beige', 'pink', 'red', 'blue', 'green', 'purple', 'dark', 'multi']

# hand fixes: id -> the families a customer would see in it (checked on contact sheets of every family)
OVERRIDES = {
    'hadaya': ['white', 'pink'],                   # ivory backdrop going blush, rose and blush gifts (the pastels measure white)
    'siwa': ['blue', 'white', 'pink'],             # powder-blue sky and turquoise lake, white salt, a peach-pink glow (the salt measures lilac)
    'nile': ['purple', 'pink'],                     # a purple and pink sunset
    'marble_black': ['dark', 'beige'],              # black and gold
    'confetti_noir': ['dark', 'beige'],
    'clouds': ['purple', 'blue', 'pink'],           # lilac sky, pink clouds
    'marble_rose': ['white', 'pink'],
    'najdi': ['white', 'beige'],
    'dunes': ['pink'],                              # a pink sky over rosy dunes
    'ibrik': ['white', 'blue'],                     # baby blue
    'crescent_baby': ['white', 'beige'],            # cream with a gold moon, not pink
    'bunting': ['white', 'multi'],
    'sprinkles': ['pink', 'multi'],
    'full_yasmin': ['green', 'dark'],
    'nuba': ['blue', 'multi'],
    'reef': ['blue', 'multi'],
    'kites': ['blue', 'multi'],
    'camp': ['blue', 'purple', 'dark'],             # a night sky, its warm lights are not red
    'deco': ['white', 'beige', 'green'],            # green-teal columns
    'roshan': ['white', 'green'],
    'tulle': ['white', 'blue'],
    'cinema': ['beige', 'red', 'dark'],
    'khuzama': ['white', 'purple'],                 # lavender
    'sahel': ['white', 'blue', 'multi'],
    'nakheel': ['white', 'beige', 'pink'],          # a blush arch
    'bashnin': ['pink', 'purple', 'green'],
    'najdmod': ['white', 'multi'],
    'tannoura': ['purple', 'dark', 'multi'],
    'thuraya': ['white', 'blue'],
    # a colour that is only a small accent does not put a design in that family
    'mandoos': ['white', 'beige'],
    'jidariya': ['white', 'beige'],
    'tawwash': ['red', 'beige'],                    # a rich red cloth, not a dark card
    'paper_seal': ['white', 'blue'],
    'asiri': ['white', 'multi'],
    'sadu_heritage': ['white', 'red'],
    'khayamiya': ['white', 'red'],
    'andalus_arch': ['white', 'red'],               # the red and white arch
    'bakhoor': ['purple', 'dark'],
    'balcony': ['white', 'pink'],
    'shera': ['white', 'blue'],
    'salsal': ['blue', 'multi'],
    'snowglobe': ['blue', 'dark'],
    'tatreez': ['white'],
    'cotton': ['white', 'blue'],
    'arfaj': ['white'],
    'sidr': ['beige'],                              # honeycomb gold all over
    'diploma': ['beige', 'green'],
    'kairam': ['red', 'beige'],                     # a red rug round a pale board: not a dark card
    'qazayez': ['white', 'beige', 'multi'],         # a cream wall with a row of jewel-coloured bottles
    'saif': ['white', 'beige'],                     # pale wet sand; the sea glass is only a small accent
    'badges': ['blue', 'multi'],                    # indigo denim under bright patches in green, gold, pink and sunset
    'duff': ['beige', 'purple', 'dark'],            # an aubergine night over drum heads glowing gold; the wine rug is only the dark floor
}


def designs():
    """(id, tone) of every design in DESIGNS, in catalogue order."""
    s = SRC.read_text(encoding='utf-8')
    block = s[s.index('export const DESIGNS = ['):]
    block = block[:block.index('\n];')]
    out = []
    for line in block.splitlines():
        m = re.search(r"\{ id: '([a-z0-9_]+)'", line)
        if m:
            t = re.search(r"tone: '(light|dark)'", line)
            out.append((m.group(1), t.group(1) if t else 'light'))
    return out


def measure(path):
    """Shares of the card (0..1) in each family, and of vivid colour in each hue band."""
    im = cv2.imread(str(path))
    if im is None:
        return None
    h, w = im.shape[:2]
    im = im[:, int(w * 80 / 900):int(w * 820 / 900)]
    im = cv2.resize(im, (185, 400), interpolation=cv2.INTER_AREA)
    lab = cv2.cvtColor(im, cv2.COLOR_BGR2LAB).astype(np.float32)
    hsv = cv2.cvtColor(im, cv2.COLOR_BGR2HSV_FULL).astype(np.float32)
    L = lab[..., 0] * 100.0 / 255.0
    C = np.hypot(lab[..., 1] - 128.0, lab[..., 2] - 128.0)
    hue = hsv[..., 0] * 360.0 / 256.0
    sat = hsv[..., 1] / 255.0
    val = hsv[..., 2] / 255.0
    n = float(L.size)
    light = L >= 70
    # white and ivory: pale and nearly neutral, or a pale cream (warm tint, little chroma)
    white = (L >= 78) & ((C < 7) | ((hue >= 15) & (hue < 72) & (C < 14)) | ((hue >= 28) & (hue < 72) & (C < 17)))
    # a pixel has a colour when it has enough chroma for its lightness; very dark but saturated (velvet, night) counts
    col = ~white & (((L >= 6) & (C >= np.where(light, 5.0, 9.0))) | ((L < 22) & (sat >= 0.5) & (val >= 0.03)))
    redz = (hue >= 345) | (hue < 15)
    orz = (hue >= 15) & (hue < 42)
    magz = (hue >= 300) & (hue < 345)
    pink = col & ((redz & (L >= 60)) | (magz & (L >= 40)))
    red = col & ((redz & (L < 60)) | (orz & (hue < 20) & (sat > 0.6) & (L >= 30) & (L < 60) & (C > 35)) | (magz & (L < 40) & (hue >= 330)))
    pb = np.where(L < 35, 262.0, 245.0)                    # dark indigo night skies read as navy, pale ones as lilac
    fam = {
        'white': white,
        'dark': L < 22,
        'pink': pink,
        'red': red,
        'beige': col & ~pink & ~red & (orz | ((hue >= 42) & (hue < 75))),
        'green': col & (hue >= 75) & (hue < 170),
        'blue': col & (hue >= 170) & (hue < pb),
        'purple': col & (((hue >= pb) & (hue < 300)) | (magz & (L < 40) & (hue < 330))),
    }
    share = {k: float(v.sum()) / n for k, v in fam.items()}
    vivid = (sat > 0.45) & (val > 0.45)
    bands = {'red': redz, 'gold': (hue >= 15) & (hue < 70), 'green': (hue >= 70) & (hue < 170), 'cyan': (hue >= 170) & (hue < 200),
             'blue': (hue >= 200) & (hue < 255), 'purple': (hue >= 255) & (hue < 300), 'pink': magz}
    vshare = {k: float((vivid & v).sum()) / n for k, v in bands.items()}
    return share, vshare


def classify(share, vshare, tone):
    """Dark and white first when they cover the card, then its main colour and the colours beside it."""
    fams = []
    if share['dark'] >= 0.40 or (tone == 'dark' and share['dark'] >= 0.25):
        fams.append('dark')
    if share['white'] >= 0.35:
        fams.append('white')
    ranked = sorted(['beige', 'pink', 'red', 'blue', 'green', 'purple'], key=lambda k: -share[k])
    main = ranked[0]
    pale = share['white'] >= 0.55                          # on a mostly white card, small colour accents count
    for k in ranked:
        if len(fams) >= 3:
            break
        v = share[k]
        ok = (v >= 0.06 or not fams) if k == main else v >= 0.06 if pale else (v >= 0.10 and v >= 0.2 * share[main])
        if ok:
            fams.append(k)
    strong = [k for k, v in vshare.items() if v >= 0.025]
    if len(strong) >= 3 and sum(vshare.values()) >= 0.10 and any(k in strong for k in ('green', 'cyan', 'blue', 'purple')):
        fams = fams[:2] + ['multi']
    return [k for k in ORDER if k in fams]


def main():
    why = '--why' in sys.argv
    out = {}
    for did, tone in designs():
        m = measure(ART / f'{did}-sm.jpg')
        if m is None:
            print('no art for', did, file=sys.stderr)
            continue
        share, vshare = m
        got = classify(share, vshare, tone)
        if did in OVERRIDES:
            got = [k for k in ORDER if k in OVERRIDES[did]]
        out[did] = got
        if why:
            print(f'{did:16s} {",".join(got):24s} ' + ' '.join(f'{k[:2]}{share[k]:.2f}' for k in ['white', 'beige', 'pink', 'red', 'blue', 'green', 'purple', 'dark'])
                  + '  vivid ' + ' '.join(f'{k[:2]}{v:.2f}' for k, v in vshare.items() if v >= 0.02))
    body = ',\n'.join(f'  {json.dumps(k)}: {json.dumps(v)}' for k, v in out.items())
    OUT.write_text('// generated by source/art/palette.py (colour families of each design, for the colour filter)\n'
                   'export const PALETTE = {\n' + body + '\n};\n', encoding='utf-8')
    print(f'wrote {OUT.relative_to(ROOT)}: {len(out)} designs, {len(OVERRIDES)} hand fixes')


if __name__ == '__main__':
    main()
