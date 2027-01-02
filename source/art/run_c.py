"""Render designs from parts C-J.  python3 run_c.py OUT_DIR name [name ...]"""
import sys
import time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from lib import save_jpg  # noqa: E402
import designs_c as DC  # noqa: E402
mods = [DC]
for m in ('designs_d', 'designs_e', 'designs_f', 'designs_g', 'designs_h', 'designs_i', 'designs_j', 'designs_k', 'designs_l', 'designs_m', 'designs_n', 'designs_o', 'designs_p', 'designs_q', 'designs_r', 'designs_s', 'designs_t', 'designs_u', 'designs_v', 'designs_w', 'designs_x', 'designs_y', 'designs_z', 'designs_aa', 'designs_ab', 'designs_ac', 'designs_ad', 'designs_ae', 'designs_af', 'designs_ag', 'designs_ah', 'designs_ai', 'designs_aj', 'designs_ak', 'designs_al', 'designs_am', 'designs_an', 'designs_ao', 'designs_ap', 'designs_aq', 'designs_ar', 'designs_as', 'designs_at', 'designs_au', 'designs_av', 'designs_aw', 'designs_ax'):
    try:
        mods.append(__import__(m))
    except ModuleNotFoundError:
        pass

OUT = Path(sys.argv[1])
OUT.mkdir(parents=True, exist_ok=True)
for name in sys.argv[2:]:
    t = time.time()
    fn = next(getattr(m, 'd_' + name) for m in mods if hasattr(m, 'd_' + name))
    img = fn()
    save_jpg(img, OUT / f'{name}.jpg', q=86)
    save_jpg(img, OUT / f'{name}-sm.jpg', q=82, size=(450, 800))
    print(name, round(time.time() - t, 1), 's', flush=True)
