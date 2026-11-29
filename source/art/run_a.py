import sys
import time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from lib import save_jpg, GOLD, hexc  # noqa: E402
import designs_a as A  # noqa: E402

OUT = Path(sys.argv[1] if len(sys.argv) > 1 else '/home/claude/work/talla/art_out')
OUT.mkdir(parents=True, exist_ok=True)
which = sys.argv[2:] or ['marble', 'marble_black', 'velvet', 'cairo_night', 'foil']
for name in which:
    t = time.time()
    if name == 'foil':
        save_jpg(A.foil_tile(), OUT / 'foil-gold.jpg', q=88)
        rose = [(0.0, hexc('3A1A14')), (0.25, hexc('7A3B2E')), (0.5, hexc('B76E5A')), (0.7, hexc('E3A58E')), (0.88, hexc('F6D3C2')), (1.0, hexc('FFF1EA'))]
        save_jpg(A.foil_tile(palette=rose, seed=9), OUT / 'foil-rose.jpg', q=88)
        silver = [(0.0, hexc('1E2126')), (0.25, hexc('4A4F57')), (0.5, hexc('8D939C')), (0.72, hexc('C9CED6')), (0.9, hexc('EEF1F5')), (1.0, hexc('FFFFFF'))]
        save_jpg(A.foil_tile(palette=silver, seed=13), OUT / 'foil-silver.jpg', q=88)
    else:
        img = getattr(A, 'd_' + name)()
        save_jpg(img, OUT / f'{name}.jpg', q=86)
    print(name, round(time.time() - t, 1), 's')
