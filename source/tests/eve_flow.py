"""Reminder of the date before the event, end to end on the local server (node source/dev.mjs 8790).
Checks: the server keeps eveAt on guests, the dashboard offers the reminder only in the last 3 days, the message says
the day, time, place, map and table in Egyptian (Gulf wording for Gulf designs), lines with nothing to say are left out,
the WhatsApp queue marks guests as reminded, the guest list offers a per-guest reminder, and a #pass link skips the
opener and lands on the guest's entry pass.
python3 source/tests/eve_flow.py [screenshot_dir]"""
import json
import sys
import urllib.request
from datetime import datetime, timedelta
from urllib.parse import unquote
from zoneinfo import ZoneInfo
from playwright.sync_api import sync_playwright

B = 'http://127.0.0.1:8790'
PNG = 'data:image/png;base64,' + 'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=='
OUT = sys.argv[1] if len(sys.argv) > 1 else ''
TZ = 'Africa/Cairo'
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


def make(design, days, guests, extra=None):
    day = (datetime.now(ZoneInfo(TZ)) + timedelta(days=days)).strftime('%Y-%m-%d')
    inv = {'occ': 'wedding', 'n1': 'سلمى', 'n2': 'آدم', 'design': design, 'opener': 'seal', 'date': day, 'time': '20:00', 'venue': 'قاعة النيل', 'address': 'المعادي', 'album': True, 'lang': 'ar'}
    inv.update(extra or {})
    st, r = api('submit', {'inv': inv, 'pay': {'method': 'instapay', 'payer': 'test', 'amount': 100, 'cur': 'EGP'}, 'proof': PNG})
    sid, key = r['id'], r['key']
    raw = json.loads(redis('GET', 't:inv:' + sid))
    raw['st'] = 'live'
    redis('SET', 't:inv:' + sid, json.dumps(raw))
    api('save', {'id': sid, 'key': key, 'guests': guests})
    return sid, key


GUESTS = [{'id': 'g1', 'name': 'خالتو منى', 'phone': '01012345678', 'status': 'yes', 'count': 2, 'table': '5'},
          {'id': 'g2', 'name': 'عمرو', 'phone': '01112345678', 'status': 'yes', 'count': 1, 'eveAt': 1764000000000},
          {'id': 'g3', 'name': 'دينا', 'phone': '01212345678', 'status': 'maybe'},
          {'id': 'g4', 'name': 'كريم', 'phone': '', 'status': 'no'}]
sid, key = make('balcony', 1, GUESTS)
st, h = api('host', q=f'&id={sid}&key={key}')
kept = {g['id']: g.get('eveAt', 0) for g in (h.get('guests') or [])}
check(kept.get('g2') == 1764000000000 and kept.get('g1') == 0, 'server keeps eveAt per guest')

with sync_playwright() as p:
    br = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    ctx = br.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ar-EG', timezone_id=TZ)
    errs = []
    wa_urls = []
    ctx.route('https://wa.me/**', lambda route: (wa_urls.append(route.request.url), route.fulfill(status=200, body='wa')))
    ctx.route('https://maps.google.com/**', lambda route: route.fulfill(status=200, body=''))
    pg = ctx.new_page()
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(f'{B}/dashboard#k={sid}.{key}', wait_until='domcontentloaded')
    pg.wait_for_timeout(2200)
    panel = pg.locator('.db-eve')
    check(panel.count() == 1, 'overview offers the reminder the day before')
    txt = panel.inner_text() if panel.count() else ''
    check('اللي أكدوا (٢)' in txt and 'أكدوا ويمكن (٣)' in txt, 'audience counts: 2 confirmed, 3 with maybe')
    check('اتفكّر ١ من ٢' in txt, 'progress counts the guest already reminded')
    pg.locator('.db-eve button', has_text='نص رسالة التفكير').click()
    pg.wait_for_timeout(300)
    pv = pg.locator('.db-eve__pv').inner_text() if pg.locator('.db-eve__pv').count() else ''
    check('بنفكّرك إن فرح سلمى وآدم بكرة' in pv and 'الساعة ٨ بالليل' in pv, 'preview: Egyptian wording, tomorrow and the time')
    check('📍 قاعة النيل، المعادي' in pv and 'maps' not in pv, 'preview: place, and no map line when no map link was added')
    check('ترابيزتك رقم ٥' in pv and f'/i/{sid}?g=g1&s=wa#pass' in pv, 'preview: table and the #pass link')
    if OUT:
        panel.screenshot(path=OUT + '/eve-panel.png')
    pg.locator('.db-eve .btn--gold').first.click()
    pg.wait_for_timeout(500)
    mt = pg.locator('.modal').inner_text() if pg.locator('.modal').count() else ''
    check('خالتو منى' in mt and 'ابعت التفكير' in mt and 'عمرو' not in mt, 'queue starts with the guest not yet reminded')
    if OUT:
        pg.locator('.modal .modal__box').screenshot(path=OUT + '/eve-queue.png')
    with ctx.expect_page() as wa:
        pg.locator('.modal .btn--gold').click()
    w = wa.value
    w.wait_for_load_state()
    url = unquote(wa_urls[-1]) if wa_urls else ''
    check(url.startswith('https://wa.me/201012345678') and 'بكرة' in url and f'/i/{sid}?g=g1&s=wa#pass' in url, 'WhatsApp message: number, day and #pass link')
    w.close()
    pg.wait_for_timeout(600)
    check('خلصت القايمة' in pg.locator('.modal').inner_text(), 'queue finishes after the last guest')
    pg.keyboard.press('Escape')
    pg.wait_for_timeout(1800)
    check('كلهم اتفكّروا' in pg.locator('.db-eve').inner_text(), 'panel shows everyone confirmed was reminded')
    st, h = api('host', q=f'&id={sid}&key={key}')
    g1 = [g for g in h['guests'] if g['id'] == 'g1'][0]
    check(g1.get('eveAt', 0) > 1764000000000, 'eveAt reached the server')
    pg.locator('.db-tabs button', has_text='الضيوف').click()
    pg.wait_for_timeout(400)
    rows = pg.locator('.tbl tbody tr')
    r1, r2, r3 = rows.nth(0).inner_text(), rows.nth(1).inner_text(), rows.nth(2).inner_text()
    check('اتفكّر ✓' in r1 and 'فكّره تاني' in r1, 'guest list marks the reminded guest')
    check('فكّره' not in r3, 'guest who said maybe keeps the normal button')
    with ctx.expect_page() as wa:
        rows.nth(1).locator('button', has_text='فكّره تاني').click()
    wa.value.close()
    url = unquote(wa_urls[-1])
    check('عمرو' in url and 'ترابيزتك' not in url and '📍 قاعة النيل' in url, 'no table, no table line')
    if OUT:
        pg.locator('.db-tabs button', has_text='نظرة عامة').click()
        pg.wait_for_timeout(300)
        pg.screenshot(path=OUT + '/eve-dashboard.png', full_page=False)
    pg.close()

    # Gulf design: Gulf wording and time
    sid2, key2 = make('roshan', 1, [{'id': 'g1', 'name': 'نوره', 'phone': '0501234567', 'status': 'yes', 'table': '12'}], {'map': 'https://maps.app.goo.gl/talla123'})
    pg = ctx.new_page()
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(f'{B}/dashboard#k={sid2}.{key2}', wait_until='domcontentloaded')
    pg.wait_for_timeout(2200)
    pg.locator('.db-eve button', has_text='نص رسالة التفكير').click()
    pg.wait_for_timeout(300)
    pv = pg.locator('.db-eve__pv').inner_text() if pg.locator('.db-eve__pv').count() else ''
    check('نذكّرك بموعد فرح سلمى وآدم غدًا' in pv and 'الساعة ٨ مساءً' in pv and 'طاولتك رقم ١٢' in pv, 'Gulf design: Gulf wording, time and table')
    check('https://maps.app.goo.gl/talla123' in pv, 'the map link the host added goes in the message')
    if OUT:
        pg.locator('.db-eve').screenshot(path=OUT + '/eve-panel-gulf.png')
    pg.close()

    # far from the date: nothing offered, guest list unchanged
    sid3, key3 = make('balcony', 10, GUESTS[:1])
    pg = ctx.new_page()
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(f'{B}/dashboard#k={sid3}.{key3}', wait_until='domcontentloaded')
    pg.wait_for_timeout(2200)
    check(pg.locator('.db-eve').count() == 0, 'no reminder panel 10 days before')
    pg.locator('.db-tabs button', has_text='الضيوف').click()
    pg.wait_for_timeout(400)
    check('فكّره' not in pg.locator('.tbl tbody tr').nth(0).inner_text(), 'guest list keeps the normal button 10 days before')
    pg.close()

    # the guest opens the reminder link: no opener, straight to the entry pass
    api('rsvp', {'id': sid, 'gid': 'g1', 'name': 'خالتو منى', 's': 'yes', 'c': 2})
    g = ctx.new_page()
    g.on('pageerror', lambda e: errs.append('guest: ' + str(e)))
    g.goto(f'{B}/i/{sid}?g=g1&s=wa#pass', wait_until='domcontentloaded')
    g.wait_for_timeout(2600)
    check(g.locator('.op').count() == 0, '#pass link skips the opener')
    top = g.evaluate("(document.getElementById('pass') || {getBoundingClientRect: () => ({top: 9999})}).getBoundingClientRect().top")
    check(-30 < top < 300, f'page scrolled to the entry pass (top={round(top)})')
    if OUT:
        g.screenshot(path=OUT + '/guest-pass.png')
    g.close()
    check(not errs, 'no JS errors' + (': ' + '; '.join(errs) if errs else ''))
    br.close()
print('ALL OK' if not fails else f'{len(fails)} FAILED')
sys.exit(1 if fails else 0)
