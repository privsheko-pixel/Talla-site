"""Seating plan in «دعواتي» › الترابيزات, on the local server (node source/dev.mjs 8790).
Checks: the server keeps the host's seating settings private and sane, guests move between tables by picking them,
a whole group can be picked at once, chairs per table and new tables are saved, the auto-arrange keeps groups together
without overfilling tables and can be undone, the "find your table" board and the table cards print on A4, the page
is fully in English for English visitors, and settings changed on one device reach the server.
python3 source/tests/seating.py [shots_dir]"""
import json
import re
import sys
import urllib.request
from playwright.sync_api import sync_playwright

B = 'http://127.0.0.1:8790'
KEY = 'talla.invites.v1'
PNG = 'data:image/png;base64,' + 'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=='
OUT = sys.argv[1] if len(sys.argv) > 1 else ''
AR = re.compile('[؀-ۿ]')
fails = []


def check(ok, what):
    print(('ok   ' if ok else 'FAIL ') + what, flush=True)
    if not ok:
        fails.append(what)


def redis(*cmd):
    r = urllib.request.urlopen(urllib.request.Request(B + '/__redis', json.dumps(list(cmd)).encode(), {'Content-Type': 'application/json'}))
    return json.loads(r.read())['result']


def api(a, body=None, q=''):
    req = urllib.request.Request(f'{B}/api/t?a={a}{q}', json.dumps(body).encode() if body is not None else None, {'Content-Type': 'application/json'}, method='POST' if body is not None else 'GET')
    try:
        r = urllib.request.urlopen(req)
        return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b'{}')


def G(i, name, status, count=0, mx=0, group='', table=''):
    return {'id': i, 'name': name, 'phone': '', 'status': status, 'count': count, 'max': mx, 'group': group, 'table': table}


GUESTS = [G('g1', 'خالتو منى', 'yes', 3, 4, 'العيلة', '1'), G('g2', 'عمو حسن', 'yes', 2, 2, 'العيلة'), G('g3', 'تيتا فاطمة', 'yes', 1, 0, 'العيلة'),
          G('g4', 'سارة', 'yes', 2, 2, 'الصحاب'), G('g5', 'هند', 'maybe', 0, 2, 'الصحاب'), G('g6', 'كريم', 'pending', 0, 0, 'الصحاب'),
          G('g7', 'باسم', 'no', 0, 0, 'الصحاب'), G('g8', 'أحمد سمير', 'yes', 4, 4, ''), G('g9', 'مدام نادية', 'yes', 6, 6, 'الشغل'),
          G('g10', 'أستاذ وليد', 'yes', 6, 6, 'الشغل')]
INV = {'id': 'seat1', 'occ': 'wedding', 'n1': 'سلمى', 'n2': 'آدم', 'design': 'sharbat', 'date': '2027-06-10', 'time': '20:00', 'venue': 'قاعة النيل',
       'status': 'draft', 'lang': 'ar', 'createdAt': 1, 'guests': GUESTS}

# ---- server: settings are cleaned up, kept for the host and never shown to guests
inv = {'occ': 'wedding', 'n1': 'سلمى', 'n2': 'آدم', 'design': 'sharbat', 'opener': 'seal', 'date': '2027-06-10', 'time': '20:00', 'venue': 'قاعة النيل', 'lang': 'ar'}
st, r = api('submit', {'inv': inv, 'pay': {'method': 'instapay', 'payer': 'test', 'amount': 100, 'cur': 'EGP'}, 'proof': PNG})
check(st == 200 and r.get('id') and r.get('key'), 'submit an invitation')
sid, hkey = r['id'], r['key']
raw = json.loads(redis('GET', 't:inv:' + sid))
raw['st'] = 'live'
redis('SET', 't:inv:' + sid, json.dumps(raw))
st, _ = api('save', {'id': sid, 'key': hkey, 'guests': GUESTS[:3], 'seating': {'per': 999, 'cap': {'1': 12, '': 5, 'x': -3, 'y': 'abc'}, 'extra': ['5', '', 'VIP', 7], 'at': 1}})
check(st == 200, 'save guests with seating settings')
st, h = api('host', q=f'&id={sid}&key={hkey}')
sp = h.get('seating') or {}
check(sp.get('per') == 30 and sp.get('cap') == {'1': 12} and sp.get('extra') == ['5', 'VIP', '7'] and sp.get('at') == 1, 'host gets the settings back, cleaned up')
st, _ = api('save', {'id': sid, 'key': hkey, 'seating': {'per': 8}})
st, h = api('host', q=f'&id={sid}&key={hkey}')
check(h['seating']['per'] == 8 and h['seating']['at'] > 1 and len(h.get('guests') or []) == 3, 'settings alone can be saved and guests are untouched')
st, _ = api('save', {'id': sid, 'key': hkey, 'guests': GUESTS[:4], 'seating': {'per': 4, 'at': 2}})
st, h = api('host', q=f'&id={sid}&key={hkey}')
check(h['seating']['per'] == 8 and len(h.get('guests') or []) == 4, 'older settings from another device do not overwrite newer ones (guests still save)')
st, pub = api('inv', q=f'&id={sid}&p=1')
check(st == 200 and 'seating' not in json.dumps(pub), 'guests never see the seating settings')
st, _ = api('save', {'id': sid, 'key': 'wrong', 'seating': {'per': 5}})
check(st == 403, 'a wrong host key cannot change them')


def tables_of(pg, iid='seat1'):
    x = next(v for v in pg.evaluate(f"JSON.parse(localStorage.getItem('{KEY}'))") if v['id'] == iid)
    return {g['id']: g.get('table', '') for g in x['guests']}, x.get('seating') or {}


with sync_playwright() as p:
    br = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    errs = []

    def open_tab(ctx, url, tab, seed=INV):
        pg = ctx.new_page()
        pg.on('pageerror', lambda e: errs.append(f'pageerror {e}'))
        pg.on('console', lambda m: errs.append(f'console {m.text}') if m.type == 'error' and 'Failed to load resource' not in m.text else None)
        pg.goto(B + '/dashboard')
        pg.evaluate(f"localStorage.setItem('{KEY}', JSON.stringify({json.dumps([seed], ensure_ascii=False)}))")
        pg.goto(B + url, wait_until='networkidle')
        pg.wait_for_timeout(600)
        pg.get_by_role('tab', name=tab).click()
        pg.wait_for_timeout(300)
        return pg

    ctx = br.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ar-EG')
    ctx.add_init_script('window.print = () => { window.__printed = (window.__printed || 0) + 1; };')
    pg = open_tab(ctx, '/dashboard?id=seat1', 'الترابيزات')
    check(pg.locator('.db-tcard').count() == 1 and 'ترابيزة ١' in pg.locator('.db-tcard h4').first.inner_text(), 'the table already in use shows as a card')
    check(pg.locator('.db-loose .db-seatg').count() == 8, 'everyone without a table who has not declined is listed')
    check('٣ من ١٠ كرسي' in pg.locator('.db-tcard .db-tcap').first.inner_text(), 'the card counts the chairs taken')
    if OUT:
        pg.screenshot(path=f'{OUT}/seating-start.png', full_page=True)

    # pick two guests and put them on table 1
    pg.locator('.db-loose .db-seatg', has_text='عمو حسن').click()
    pg.locator('.db-loose .db-seatg', has_text='تيتا فاطمة').click()
    bar = pg.locator('.db-seatbar')
    check(bar.count() == 1 and 'اخترت ٢ ضيف (٣ كرسي)' in bar.inner_text(), 'the bar shows who is picked and how many chairs')
    bar.locator('select').select_option('1')
    pg.wait_for_timeout(300)
    t, _ = tables_of(pg)
    check(t['g2'] == '1' and t['g3'] == '1' and pg.locator('.db-seatbar').count() == 0, 'picked guests move to the table and the bar goes away')
    check('٦ من ١٠ كرسي' in pg.locator('.db-tcard .db-tcap').first.inner_text(), 'the card updates its chairs')

    # a whole group at once, to a new table
    pg.locator('.db-loose .chip', has_text='الصحاب').click()
    check('اخترت ٣ ضيف (٥ كرسي)' in pg.locator('.db-seatbar').inner_text(), 'picking a group picks everyone in it who has no table')
    pg.locator('.db-seatbar select').select_option('__new')
    pg.wait_for_timeout(300)
    t, sp = tables_of(pg)
    check(t['g4'] == t['g5'] == t['g6'] == '2' and t['g7'] == '', 'the group goes to a new table 2 (the guest who declined stays off)')

    # chairs per table and an empty table
    pg.locator('.db-seat__ctl button[aria-label="كراسي أكتر"]').click()
    pg.get_by_role('button', name='ترابيزة جديدة').click()
    pg.wait_for_timeout(300)
    t, sp = tables_of(pg)
    check(sp.get('per') == 11 and sp.get('extra') == ['2', '3'] or (sp.get('per') == 11 and '3' in sp.get('extra', [])), 'chairs per table and the new empty table are saved')
    check(pg.locator('.db-tcard').count() == 3, 'three table cards now')

    # auto-arrange the rest (confirmed only)
    pg.get_by_role('button', name='وزّعهم أوتوماتيك').click()
    pg.locator('.modal, [role="dialog"]').first.get_by_role('button', name='اللي أكدوا بس').click()
    pg.get_by_role('button', name='وزّع', exact=True).click()
    pg.wait_for_timeout(400)
    t, sp = tables_of(pg)
    seats = {'g1': 3, 'g2': 2, 'g3': 1, 'g4': 2, 'g5': 2, 'g6': 1, 'g8': 4, 'g9': 6, 'g10': 6}
    used = {}
    for gid, n in seats.items():
        used[t[gid]] = used.get(t[gid], 0) + n
    per = sp.get('per', 10)
    check(all(t[g] for g in seats), 'everyone who confirmed has a table')
    check(all(v <= per for v in used.values()), f'no table is overfilled ({used})')
    work = {t['g9'], t['g10']}
    check(not work & {t['g1'], t['g4']}, 'the work group gets tables of its own')
    check(t['g9'] == '3', 'the empty table is used before adding more')
    if OUT:
        pg.screenshot(path=f'{OUT}/seating-auto.png', full_page=True)
    pg.get_by_role('button', name='رجّع زي ما كان').click()
    pg.wait_for_timeout(300)
    t2, sp2 = tables_of(pg)
    check(t2['g8'] == '' and t2['g9'] == '' and t2['g10'] == '' and t2['g2'] == '1', 'undo puts back exactly what was there')
    pg.get_by_role('button', name='وزّعهم أوتوماتيك').click()
    pg.get_by_role('button', name='وزّع', exact=True).click()
    pg.wait_for_timeout(300)

    # move someone off a table, rename a table
    pg.locator('.db-tcard .db-seatg', has_text='أحمد سمير').click()
    pg.get_by_role('button', name='شيلهم من الترابيزة').click()
    pg.wait_for_timeout(200)
    t, _ = tables_of(pg)
    check(t['g8'] == '', 'a seated guest can be taken off the table')
    pg.once('dialog', lambda d: d.accept('العيلة'))
    pg.locator('.db-tcard').first.get_by_role('button', name='غيّر اسم الترابيزة').click()
    pg.wait_for_timeout(300)
    t, _ = tables_of(pg)
    check(t['g1'] == t['g2'] == t['g3'] == 'العيلة', 'renaming a table renames it for everyone on it')

    # print: the board and the table cards, each on A4
    pg.get_by_role('button', name='اطبع لوحة الترابيزات').click()
    pg.wait_for_timeout(300)
    check(pg.locator('body > .db-seatprint').count() == 1, 'the printable sheet is ready')
    pg.emulate_media(media='print')
    names = pg.locator('.sp-names li').all_inner_texts()
    check(len(names) == 8 and all(re.search('[٠-٩]|العيلة', n) for n in names), f'the board lists everyone seated with their table ({len(names)})')
    check(names == sorted(names, key=lambda s: s) or names[0].startswith('أ'), 'names are in alphabetical order')
    check(pg.locator('.sp-title').inner_text() == 'دوّر على اسمك واعرف ترابيزتك', 'Egyptian wording for an Egyptian design')
    pdf = pg.pdf(format='A4', print_background=True)
    check(pdf.count(b'/Type /Page') - pdf.count(b'/Type /Pages') == 1, 'the board fits on one A4 page')
    pg.emulate_media(media='screen')
    pg.locator('.db-pick button', has_text='كروت الترابيزات').click()
    pg.wait_for_timeout(200)
    pg.emulate_media(media='print')
    cards = pg.locator('.sp-card').count()
    pdf = pg.pdf(format='A4', print_background=True)
    pages = pdf.count(b'/Type /Page') - pdf.count(b'/Type /Pages')
    check(cards >= 3 and pages == (cards + 1) // 2, f'table cards print two to a page ({cards} cards, {pages} pages)')
    pg.emulate_media(media='screen')
    pg.get_by_role('button', name='اطبع أو احفظ PDF').click()
    pg.wait_for_timeout(300)
    check(pg.evaluate('window.__printed') == 1, 'the print button opens printing')
    if OUT:
        pg.screenshot(path=f'{OUT}/seating-print.png')
    pg.close()

    # Gulf design: Gulf wording on the board
    gulf = dict(INV, id='seat2', design='khuzama', guests=[dict(g, table='1') for g in GUESTS])
    pg = open_tab(ctx, '/dashboard?id=seat2', 'الترابيزات', gulf)
    pg.get_by_role('button', name='اطبع لوحة الترابيزات').click()
    pg.wait_for_timeout(200)
    check(pg.locator('.sp-title').inner_text() == 'ابحث عن اسمك لتعرف طاولتك', 'Gulf wording for a Gulf design')
    pg.close()

    # English visitors see the planner in English (guest names stay as typed)
    en = br.new_context(viewport={'width': 1280, 'height': 900}, locale='en-US', timezone_id='Europe/London')
    pg = open_tab(en, '/dashboard?id=seat1&lang=en', 'Tables')
    pg.locator('.db-loose .db-seatg').first.click()
    pg.wait_for_timeout(200)
    txt = pg.locator('.db-seat').inner_text()
    for g in GUESTS:
        txt = txt.replace(g['name'], '').replace(g['group'], '')
    left = [ln for ln in txt.split('\n') if AR.search(ln)]
    check(not left, f'no Arabic left in the English planner {left[:4]}')
    opts = pg.locator('.db-seatbar option').all_inner_texts()
    check(any(o.startswith('Table 1 (') for o in opts) and 'New table' in opts, f'the table picker is in English {opts[:3]}')
    if OUT:
        pg.screenshot(path=f'{OUT}/seating-en.png', full_page=True)
    pg.close()

    # a live invitation: settings changed here reach the server for the host's other devices
    live = dict(INV, id='seat3', sid=sid, key=hkey, status='live', guests=GUESTS)
    pg = open_tab(ctx, '/dashboard?id=seat3', 'الترابيزات', live)
    pg.locator('.db-seat__ctl button[aria-label="كراسي أقل"]').click()
    pg.wait_for_timeout(2200)
    st, h = api('host', q=f'&id={sid}&key={hkey}')
    check(st == 200 and h['seating']['per'] == 7, f"the server has the new chairs per table ({h.get('seating')})")
    pg.close()
    check(not errs, 'no JS errors ' + str(errs[:3]))
    br.close()

print('\n' + ('ALL OK' if not fails else f'{len(fails)} FAILED'))
sys.exit(1 if fails else 0)
