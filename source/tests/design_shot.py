"""Screenshot a design's sample invitation on a phone (and optionally a desktop) with the opener tapped away, to check
that the text sits in a clean part of the art. Start the dev server first (node source/dev.mjs 8790).

python3 source/tests/design_shot.py BASE_URL OUT_DIR DESIGN_ID CASE [CASE ...] [--scale 2] [--desk]
  CASE = occ:lang:n1[:n2]      e.g. wedding:ar:سلمى:آدم   grad:en:Alexandra   bday:ar:ملك
Writes OUT_DIR/{design}-{occ}-{lang}.png (phone 390x844) and -desk.png with --desk, and prints where the text block
sits (top and bottom as % of the card height, its x in art pixels of 900, the part of the art the screen shows) and
any page errors.
"""
import sys
from pathlib import Path
from urllib.parse import urlencode
from playwright.sync_api import sync_playwright

args = [a for a in sys.argv[1:] if not a.startswith('--')]
scale = 2 if '--scale' in sys.argv and sys.argv[sys.argv.index('--scale') + 1] == '2' else 1
if '--scale' in sys.argv:
    args.remove(sys.argv[sys.argv.index('--scale') + 1])
desk = '--desk' in sys.argv
base, out, did, cases = args[0].rstrip('/'), Path(args[1]), args[2], args[3:]
out.mkdir(parents=True, exist_ok=True)

MEASURE = """() => {
  const inv = document.querySelector('.inv');
  const img = inv && inv.querySelector('.inv__bg');
  if (!inv || !img) return null;
  const box = img.getBoundingClientRect();            // the artwork as shown (object-fit may crop its sides)
  const kids = [...inv.querySelectorAll('.inv__text > *')];
  let top = 1e9, bot = -1e9, left = 1e9, right = -1e9;
  for (const e of kids) { const r = e.getBoundingClientRect(); if (!r.height) continue; top = Math.min(top, r.top); bot = Math.max(bot, r.bottom); left = Math.min(left, r.left); right = Math.max(right, r.right); }
  // the art is 900 wide; on a phone only the middle part shows. Report the text block in art pixels (900x1600)
  const nw = img.naturalWidth || 900, nh = img.naturalHeight || 1600;
  const sc = Math.max(box.width / nw, box.height / nh);
  const ox = box.left + (box.width - nw * sc) / 2, oy = box.top + (box.height - nh * sc) / 2;
  const ax = (x) => Math.round((x - ox) / sc * 900 / nw), ay = (y) => +(100 * (y - oy) / (nh * sc)).toFixed(1);
  return { text_top_pct: ay(top), text_bottom_pct: ay(bot), text_x_art_px: [ax(left), ax(right)], visible_x_art_px: [ax(Math.max(box.left, 0)), ax(Math.min(box.right, innerWidth))], visible_y_pct: [ay(Math.max(box.top, 0)), ay(Math.min(box.bottom, innerHeight))] };
}"""

with sync_playwright() as p:
    br = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    for case in cases:
        parts = case.split(':')
        occ, lang, n1 = parts[0], parts[1], parts[2]
        n2 = parts[3] if len(parts) > 3 else ''
        q = {'demo': did, 'occ': occ, 'n1': n1}
        if n2:
            q['n2'] = n2
        if lang == 'en':
            q['lang'] = 'en'
        url = f'{base}/i?{urlencode(q)}'
        views = [('phone', dict(viewport={'width': 390, 'height': 844}, device_scale_factor=scale, is_mobile=True, has_touch=True))]
        if desk:
            views.append(('desk', dict(viewport={'width': 1280, 'height': 900}, device_scale_factor=1)))
        for vname, vp in views:
            ctx = br.new_context(**vp, locale='ar-EG')
            pg = ctx.new_page()
            errs = []
            pg.on('pageerror', lambda e: errs.append(str(e)))
            pg.goto(url, wait_until='networkidle')
            pg.wait_for_timeout(900)
            if pg.locator('button.op').count():
                pg.locator('button.op').first.click()
                pg.wait_for_timeout(3200)
            pg.evaluate('document.fonts.ready')
            pg.wait_for_timeout(600)
            name = f'{did}-{occ}-{lang}' + ('-desk' if vname == 'desk' else '') + '.png'
            pg.screenshot(path=str(out / name))
            m = None
            try:
                m = pg.evaluate(MEASURE)
            except Exception as e:  # noqa: BLE001
                m = f'measure failed: {e}'
            print(name, 'text block:', m, 'errors:', errs or 'none', flush=True)
            ctx.close()
    br.close()
