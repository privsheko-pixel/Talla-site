"""The colour filter in the design picker («فلتر الألوان»), on the local server (node source/dev.mjs 8790).
Checks, on the create page (design step) and on the home page's design gallery: the colour chips show only the
families that have designs for that occasion and style, picking a colour shows exactly the designs whose palette
(source/app/palette.js) has it, with the right count line on the create page; style and colour combine, a style
without the chosen colour goes back to every colour, a new occasion starts again with every colour, the favourites
view still works and ignores the colour; English labels and count, no sideways page scrolling on a phone (the chip
row scrolls inside itself), the dots' ring and the «ملوّن» gradient, a desktop pass, and no JS errors.
python3 source/tests/design_colors.py [shots_dir]"""
import json
import re
import subprocess
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
B = 'http://127.0.0.1:8790'
OUT = sys.argv[1] if len(sys.argv) > 1 else ''
fails = []

# what the page should show, worked out from the catalogue itself (designs.js reads palette.js)
JS = r"""
import * as m from './source/app/designs.js';
const out = { colors: m.COLORS.map((c) => [c.key, c.ar]), styles: m.STYLES, names: Object.fromEntries(m.DESIGNS.map((d) => [d.ar, d.id])), occ: {} };
for (const o of m.OCCASIONS.map((x) => x.id)) {
  out.occ[o] = {};
  for (const [s] of m.STYLES) {
    out.occ[o][s] = { colors: m.colorsFor(o, s).map((c) => c.key), styles: m.stylesFor(o).map(([k]) => k), ids: {} };
    for (const c of ['all', ...m.COLORS.map((x) => x.key)]) out.occ[o][s].ids[c] = m.designsFor(o, s, c).map((d) => d.id);
  }
}
console.log(JSON.stringify(out));
"""
CAT = json.loads(subprocess.run(['node', '--input-type=module', '-e', JS], cwd=ROOT, capture_output=True, text=True, check=True).stdout)
STYLE_AR = {k: v for k, v in CAT['styles']}
AR_D = '٠١٢٣٤٥٦٧٨٩'
ARABIC = re.compile('[\u0600-\u06ff]')


def check(ok, what):
    print(('ok   ' if ok else 'FAIL ') + what, flush=True)
    if not ok:
        fails.append(what)


def count_text(n):
    a = ''.join(AR_D[int(c)] for c in str(n))
    return 'تصميم واحد' if n == 1 else 'تصميمين' if n == 2 else f'{a} تصاميم' if 3 <= n <= 10 else f'{a} تصميم'


def expect(occ, st, col):
    return set(CAT['occ'][occ][st]['ids'][col])


def chips(page, scope):
    return [b.get_attribute('data-color') for b in page.locator(scope + ' .cchips button').all()]


def pressed(page, scope):
    return [b.get_attribute('data-color') for b in page.locator(scope + ' .cchips button[aria-pressed="true"]').all()]


def shown_create(page):
    return {CAT['names'].get(t.strip(), '?' + t.strip()) for t in page.locator('.cr-designs .cr-design__name').all_inner_texts()}


def shown_home(page):
    return {CAT['names'].get(t.strip(), '?' + t.strip()) for t in page.locator('#designs .hm-card__cap b').all_inner_texts()}


def no_side_scroll(page, what):
    w = page.evaluate('[document.documentElement.scrollWidth, document.body.scrollWidth, window.innerWidth]')
    check(max(w[0], w[1]) <= w[2], f'{what}: no sideways page scroll ({w[0]}/{w[1]} vs {w[2]})')


def watch(page, errs):
    page.on('pageerror', lambda e: errs.append(f'pageerror {e}'))
    page.on('console', lambda m: errs.append(f'console {m.text}') if m.type == 'error' and 'Failed to load resource' not in m.text else None)


def to_design_step(page, occ, n1, extra=''):
    page.goto(f'{B}/create?occ={occ}&n1={n1}{extra}', wait_until='networkidle')
    page.locator('.cr-nav .btn--gold').click()
    page.wait_for_selector('.cr-designs .cr-dwrap')
    page.wait_for_timeout(500)


def pick_style(page, scope, st):
    page.locator(f'{scope} button', has_text=re.compile('^' + STYLE_AR[st] + '$')).first.click()
    page.wait_for_timeout(250)


def pick_color(page, scope, col):
    page.locator(f'{scope} .cchips button[data-color="{col}"]').click()
    page.wait_for_timeout(250)


with sync_playwright() as p:
    br = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    errs = []
    phone = dict(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ar-EG', timezone_id='Africa/Cairo')

    # ---------------------------------------------------------------- create page, design step, phone, Arabic
    ctx = br.new_context(**phone)
    page = ctx.new_page()
    watch(page, errs)
    to_design_step(page, 'sebou', 'يونس')
    want = ['all'] + CAT['occ']['sebou']['all']['colors']
    check(chips(page, '.cr-step') == want, f'create: the colour chips are the families with sebou designs ({len(want) - 1})')
    check(pressed(page, '.cr-step') == ['all'], 'create: every colour is picked at first')
    check(page.locator('.cr-count').inner_text().strip() == count_text(len(expect('sebou', 'all', 'all'))), 'create: the count line counts every design')
    check(page.locator('.cchips').get_attribute('aria-label') == 'لون التصميم' and page.locator('.cchips').get_attribute('role') == 'group', 'create: the row is a labelled group')
    ring = page.evaluate("getComputedStyle(document.querySelector('.cchips [data-color=white] .cdot')).boxShadow")
    multi = page.evaluate("(() => { const d = document.querySelector('.cchips [data-color=multi] .cdot'); return d ? getComputedStyle(d).backgroundImage : 'none' })()")
    check(ring not in ('', 'none'), 'create: the white dot has a ring so it shows on any background')
    check('multi' not in want or 'conic-gradient' in multi, 'create: the «ملوّن» dot is a little colour wheel')
    row = page.evaluate("(() => { const c = document.querySelector('.cr-step .cchips'); return [c.scrollWidth, c.clientWidth, getComputedStyle(c).overflowX] })()")
    check(row[0] > row[1] and row[2] == 'auto', f'create: on a phone the chip row scrolls inside itself ({row[0]} > {row[1]})')
    no_side_scroll(page, 'create design step')
    for col in CAT['occ']['sebou']['all']['colors']:
        pick_color(page, '.cr-step', col)
        got = shown_create(page)
        exp = expect('sebou', 'all', col)
        check(got == exp, f'create: «{dict(CAT["colors"])[col]}» shows exactly its {len(exp)} designs' + ('' if got == exp else f' (extra {sorted(got - exp)}, missing {sorted(exp - got)})'))
        check(pressed(page, '.cr-step') == [col], f'create: «{dict(CAT["colors"])[col]}» is the pressed chip')
        check(page.locator('.cr-count').inner_text().strip() == count_text(len(exp)), f'create: count line for «{dict(CAT["colors"])[col]}» is {count_text(len(exp))}')
    no_side_scroll(page, 'create after the colours')
    if OUT:
        pick_color(page, '.cr-step', 'blue')
        page.locator('.cr-styles').scroll_into_view_if_needed()
        page.evaluate('window.scrollBy(0, -80)')
        page.wait_for_timeout(300)
        page.screenshot(path=f'{OUT}/create-colour-phone.png')

    # style and colour combine; a style without the chosen colour goes back to every colour
    sts = CAT['occ']['sebou']['all']['styles']
    combo = next(((s1, c, s2) for s1 in sts if s1 != 'all' for c in CAT['occ']['sebou'][s1]['colors'] for s2 in sts
                  if s2 not in ('all', s1) and c not in CAT['occ']['sebou'][s2]['colors']), None)
    check(combo is not None, 'test setup: a style with a colour another style lacks')
    if combo:
        s1, c, s2 = combo
        pick_style(page, '.cr-styles', s1)
        pick_color(page, '.cr-step', c)
        check(shown_create(page) == expect('sebou', s1, c), f'create: style {s1} + colour {c} combine')
        check(chips(page, '.cr-step') == ['all'] + CAT['occ']['sebou'][s1]['colors'], f'create: style {s1} only offers its own colours')
        pick_style(page, '.cr-styles', s2)
        check(pressed(page, '.cr-step') == ['all'], f'create: style {s2} has no {c}, so every colour is picked again')
        check(shown_create(page) == expect('sebou', s2, 'all'), f'create: and all {s2} designs show')
        check(c not in chips(page, '.cr-step'), f'create: {c} is not offered for {s2}')
        pick_style(page, '.cr-styles', s1)
        check(pressed(page, '.cr-step') == ['all'], f'create: back on {s1} the dropped colour stays off')
    pick_style(page, '.cr-styles', 'all')

    # the favourites view ignores the colour, and a colour chip leaves it
    first = sorted(CAT['occ']['sebou']['all']['colors'], key=lambda k: len(expect('sebou', 'all', k)))[0]
    pick_color(page, '.cr-step', first)
    page.locator('.cr-fav').first.click()
    page.wait_for_timeout(200)
    page.locator('.cr-favchip').click()
    page.wait_for_timeout(300)
    check(page.locator('.cr-favchip[aria-pressed="true"]').count() == 1, 'create: the favourites view opens')
    check(pressed(page, '.cr-step') == [], 'create: no colour is pressed in the favourites view')
    check(page.locator('.cr-count').count() == 0, 'create: no count line in the favourites view')
    check(page.locator('.cr-designs .cr-dwrap').count() == 1, 'create: the favourites view shows the one favourite')
    pick_color(page, '.cr-step', 'all')
    check(page.locator('.cr-favchip[aria-pressed="true"]').count() == 0 and pressed(page, '.cr-step') == ['all'], 'create: a colour chip leaves the favourites view')
    check(shown_create(page) == expect('sebou', 'all', 'all'), 'create: and every design shows again')

    # a new occasion starts with every colour
    pick_color(page, '.cr-step', first)
    page.locator('.cr-steps button').nth(0).click()
    page.wait_for_timeout(400)
    page.locator('.cr-tile', has_text='عيد ميلاد').click()
    page.wait_for_timeout(400)
    page.locator('.cr-nav .btn--gold').click()
    page.wait_for_selector('.cr-designs .cr-dwrap')
    page.wait_for_timeout(400)
    check(pressed(page, '.cr-step') == ['all'], 'create: a new occasion starts with every colour')
    check(chips(page, '.cr-step') == ['all'] + CAT['occ']['bday']['all']['colors'], 'create: and offers that occasion\'s colours')
    check(shown_create(page) == expect('bday', 'all', 'all'), 'create: and shows all its designs')
    ctx.close()

    # ---------------------------------------------------------------- home page gallery, phone, Arabic
    ctx = br.new_context(**phone)
    page = ctx.new_page()
    watch(page, errs)
    page.goto(B + '/', wait_until='networkidle')
    page.locator('#designs').scroll_into_view_if_needed()
    page.wait_for_timeout(400)
    occ_chips = page.locator('#designs .hm-form > .chips').first
    check(chips(page, '#designs') == ['all'] + CAT['occ']['wedding']['all']['colors'], 'home: the colour chips are the families with wedding designs')
    check(pressed(page, '#designs') == ['all'], 'home: every colour is picked at first')
    check(shown_home(page) == expect('wedding', 'all', 'all'), 'home: every wedding design shows')
    for col in CAT['occ']['wedding']['all']['colors']:
        pick_color(page, '#designs', col)
        got = shown_home(page)
        exp = expect('wedding', 'all', col)
        check(got == exp, f'home: «{dict(CAT["colors"])[col]}» shows exactly its {len(exp)} wedding designs' + ('' if got == exp else f' (extra {sorted(got - exp)}, missing {sorted(exp - got)})'))
    sts = CAT['occ']['wedding']['all']['styles']
    combo = next(((s1, c, s2) for s1 in sts if s1 != 'all' for c in CAT['occ']['wedding'][s1]['colors'] for s2 in sts
                  if s2 not in ('all', s1) and c not in CAT['occ']['wedding'][s2]['colors']), None)
    if combo:
        s1, c, s2 = combo
        pick_style(page, '#designs .hm-styles', s1)
        pick_color(page, '#designs', c)
        check(shown_home(page) == expect('wedding', s1, c), f'home: style {s1} + colour {c} combine')
        pick_style(page, '#designs .hm-styles', s2)
        check(pressed(page, '#designs') == ['all'] and shown_home(page) == expect('wedding', s2, 'all'), f'home: style {s2} without {c} goes back to every colour')
    pick_style(page, '#designs .hm-styles', 'all')
    # scroll the rail to its far end, then a new colour shows it from its first design again
    page.evaluate("(() => { const r = document.querySelector('#designs .hm-rail'); r.scrollLeft = (getComputedStyle(r).direction === 'rtl' ? -1 : 1) * 99999; })()")
    page.wait_for_timeout(500)
    far = page.evaluate("(() => { const r = document.querySelector('#designs .hm-rail').getBoundingClientRect(); const c = document.querySelector('#designs .hm-card').getBoundingClientRect(); return c.right > r.left + 4 && c.left < r.right - 4 })()")
    pick_color(page, '#designs', CAT['occ']['wedding']['all']['colors'][0])
    page.wait_for_timeout(500)
    first_in = page.evaluate("(() => { const r = document.querySelector('#designs .hm-rail').getBoundingClientRect(); const c = document.querySelector('#designs .hm-card').getBoundingClientRect(); return c.right > r.left + 4 && c.left < r.right - 4 })()")
    check(not far and first_in, f'home: a new filter shows the rail from its first design (scrolled away: {not far}, back: {first_in})')
    occ_chips.locator('button', has_text='سبوع').click()
    page.wait_for_timeout(300)
    check(pressed(page, '#designs') == ['all'], 'home: a new occasion starts with every colour')
    check(chips(page, '#designs') == ['all'] + CAT['occ']['sebou']['all']['colors'], 'home: and offers that occasion\'s colours')
    check(shown_home(page) == expect('sebou', 'all', 'all'), 'home: and shows all its designs')
    pick_color(page, '#designs', 'pink')
    check(shown_home(page) == expect('sebou', 'all', 'pink'), 'home: pink sebou designs')
    no_side_scroll(page, 'home')
    if OUT:
        page.locator('#designs .hm-form').scroll_into_view_if_needed()
        page.wait_for_timeout(300)
        page.screenshot(path=f'{OUT}/home-colour-phone.png')
    ctx.close()

    # ---------------------------------------------------------------- English
    ctx = br.new_context(**phone)
    page = ctx.new_page()
    watch(page, errs)
    to_design_step(page, 'sebou', 'Younes', '&lang=en')
    labels = {b.get_attribute('data-color'): b.inner_text().strip() for b in page.locator('.cr-step .cchips button').all()}
    check(labels.get('all') == 'All colours' and labels.get('pink') == 'Pink' and labels.get('blue') == 'Blue', f'English: chip labels ({labels.get("all")}, {labels.get("pink")}, {labels.get("blue")})')
    check(not any(ARABIC.search(v) for v in labels.values()), 'English: no Arabic left on the colour chips')
    check(page.locator('.cchips').get_attribute('aria-label') == 'Design colour', 'English: the group label')
    pick_color(page, '.cr-step', 'blue')
    n = page.locator('.cr-designs .cr-dwrap').count()
    cnt = page.locator('.cr-count').inner_text().strip()
    check(n == len(expect('sebou', 'all', 'blue')) and cnt == (f'{n} designs' if n != 1 else '1 design'), f'English: blue shows {n} designs and says «{cnt}»')
    no_side_scroll(page, 'English create')
    page.goto(B + '/?lang=en', wait_until='networkidle')
    page.locator('#designs').scroll_into_view_if_needed()
    page.wait_for_timeout(400)
    texts = page.locator('#designs .cchips button').all_inner_texts()
    check(len(texts) > 3 and not any(ARABIC.search(v) for v in texts), f'English home: colour chips in English ({", ".join(texts[:4])}…)')
    pick_color(page, '#designs', 'green')
    check(page.locator('#designs .hm-card').count() == len(expect('wedding', 'all', 'green')), 'English home: green wedding designs')
    no_side_scroll(page, 'English home')
    ctx.close()

    # ---------------------------------------------------------------- desktop
    ctx = br.new_context(viewport={'width': 1366, 'height': 860}, locale='ar-EG', timezone_id='Africa/Cairo')
    page = ctx.new_page()
    watch(page, errs)
    to_design_step(page, 'wedding', 'سلمى', '&n2=آدم')
    row = page.evaluate("(() => { const c = document.querySelector('.cr-step .cchips'); return [c.scrollWidth, c.clientWidth] })()")
    check(row[0] <= row[1] + 1, 'desktop: the chips fit without scrolling')
    pick_color(page, '.cr-step', 'white')
    check(shown_create(page) == expect('wedding', 'all', 'white'), 'desktop: white & ivory wedding designs')
    page.goto(B + '/', wait_until='networkidle')
    page.locator('#designs').scroll_into_view_if_needed()
    pick_color(page, '#designs', 'red')
    check(shown_home(page) == expect('wedding', 'all', 'red'), 'desktop home: red & burgundy wedding designs')
    ctx.close()
    br.close()

errs = [e for e in errs if 'TUNNEL' not in e and '404' not in e]
check(not errs, 'no JS errors' + ('' if not errs else ': ' + ' | '.join(errs[:5])))
print('\nALL PASSED' if not fails else f'\n{len(fails)} FAILED')
sys.exit(1 if fails else 0)
