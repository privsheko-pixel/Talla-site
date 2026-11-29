import sys
import time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from lib import save_jpg, save_webp  # noqa: E402
import designs_b as B  # noqa: E402

OUT = Path(sys.argv[1])
OUT.mkdir(parents=True, exist_ok=True)
which = sys.argv[2:] or ['silk', 'leather', 'paper_seal', 'nile', 'glass', 'clouds', 'balloons', 'openers']
for name in which:
    t = time.time()
    if name == 'openers':
        save_jpg(B.wood_leaf(), OUT / 'door-leaf.jpg', q=84)
        save_jpg(B.curtain_leaf(), OUT / 'curtain-leaf.jpg', q=84)
        save_jpg(B.ribbon_band(), OUT / 'ribbon-band.jpg', q=88)
        rgb, a = B.bow()
        save_webp(rgb, OUT / 'bow.webp', q=88, alpha=a)
        for nm, col, em in [('wine', '8E1B2E', 'star'), ('gold', 'B98A2E', 'star'), ('navy', '1F2E5A', 'flower'), ('blush', 'C7707F', 'flower')]:
            rgb, a = B.wax_seal(360, col, 3, em)
            save_webp(rgb, OUT / f'seal-{nm}.webp', q=90, alpha=a)
        save_jpg(B.paper(1600, 900, 4), OUT / 'paper.jpg', q=84)
    else:
        img = getattr(B, 'd_' + name)()
        save_jpg(img, OUT / f'{name}.jpg', q=86)
    print(name, round(time.time() - t, 1), 's')
