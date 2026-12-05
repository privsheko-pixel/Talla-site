"""Thank-you after the event, end to end on the local server (node source/dev.mjs 8790).
Checks: the server keeps thankedAt on guests, the dashboard shows the thank-you panel once the event is over and sends
through the WhatsApp queue with the album link, guests get marked as thanked, the guest page swaps the countdown and RSVP
for a thank-you card, and a #album link skips the opener and lands on the album.
python3 source/tests/thanks_flow.py"""
import json
import sys
import urllib.request
from urllib.parse import unquote
from playwright.sync_api import sync_playwright

B = 'http://127.0.0.1:8790'
PNG = 'data:image/png;base64,' + 'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=='
OUT = sys.argv[1] if len(sys.argv) > 1 else ''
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


inv = {'occ': 'wedding', 'n1': 'سلمى', 'n2': 'آدم', 'design': 'ghorbal', 'opener': 'seal', 'date': '2026-11-20', 'time': '20:00', 'venue': 'قاعة النيل', 'album': True, 'lang': 'ar'}
st, r = api('submit', {'inv': inv, 'pay': {'method': 'instapay', 'payer': 'test', 'amount': 100, 'cur': 'EGP'}, 'proof': PNG})
check(st == 200 and r.get('id') and r.get('key'), 'submit an invitation')
sid, key = r['id'], r['key']
raw = json.loads(redis('GET', 't:inv:' + sid))
raw['st'] = 'live'
redis('SET', 't:inv:' + sid, json.dumps(raw))
guests = [{'id': 'g1', 'name': 'خالتو منى', 'phone': '01012345678', 'status': 'yes', 'count': 2},
          {'id': 'g2', 'name': 'عمرو', 'phone': '01112345678', 'status': 'yes', 'count': 1, 'thankedAt': 1764000000000},
          {'id': 'g3', 'name': 'دينا', 'phone': '', 'status': 'no'}]
st, _ = api('save', {'id': sid, 'key': key, 'guests': guests})
check(st == 200, 'save guests')
st, h = api('host', q=f'&id={sid}&key={key}')
kept = {g['id']: g.get('thankedAt', 0) for g in (h.get('guests') or [])}
check(kept.get('g2') == 1764000000000 and kept.get('g1') == 0, 'server keeps thankedAt per guest')
redis('HSET', 't:ci:' + sid, 'g1', '1764000000000')

with sync_playwright() as p:
    br = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    ctx = br.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ar-EG')
    errs = []
    pg = ctx.new_page()
    pg.on('pageerror', lambda e: errs.append(str(e)))
    wa_urls = []
    ctx.route('https://wa.me/**', lambda route: (wa_urls.append(route.request.url), route.fulfill(status=200, body='wa')))
    pg.goto(f'{B}/dashboard#k={sid}.{key}', wait_until='networkidle')
    pg.wait_for_timeout(1500)
    panel = pg.locator('.db-thx')
    check(panel.count() == 1, 'overview shows the thank-you panel after the event')
    txt = panel.inner_text() if panel.count() else ''
    check('اللي حضروا (١)' in txt and 'اللي أكدوا (٢)' in txt, 'audience counts: 1 came, 2 confirmed')
    if OUT:
        panel.screenshot(path=OUT + '/thanks-panel.png')
    pg.locator('.db-thx .btn--gold').first.click()
    pg.wait_for_timeout(500)
    modal_txt = pg.locator('.modal').inner_text() if pg.locator('.modal').count() else ''
    check('خالتو منى' in modal_txt and 'ابعت الشكر' in modal_txt, 'queue opens on the guest who came')
    if OUT:
        pg.locator('.modal').screenshot(path=OUT + '/thanks-queue.png')
    with ctx.expect_page() as wa:
        pg.locator('.modal .btn--gold').click()
    w = wa.value
    w.wait_for_load_state()
    url = unquote(wa_urls[-1]) if wa_urls else ''
    check(url.startswith('https://wa.me/201012345678') and 'شكرًا إنك نوّرت فرح سلمى وآدم' in url and f'/i/{sid}?g=g1&s=wa#album' in url, 'WhatsApp message: number, wording and album link')
    w.close()
    pg.wait_for_timeout(600)
    check('خلصت القايمة' in pg.locator('.modal').inner_text(), 'queue finishes after the last guest')
    pg.keyboard.press('Escape')
    pg.wait_for_timeout(1800)
    ptxt = pg.locator('.db-thx').inner_text()
    check('كلهم اتشكروا' in ptxt, 'panel shows everyone who came was thanked' + ('' if 'كلهم اتشكروا' in ptxt else ' :: ' + ptxt.replace(chr(10), ' | ')))
    st, h = api('host', q=f'&id={sid}&key={key}')
    g1 = [g for g in h['guests'] if g['id'] == 'g1'][0]
    check(g1.get('thankedAt', 0) > 1764000000000, 'thankedAt reached the server')
    pg.locator('.db-tabs button', has_text='الضيوف').click()
    pg.wait_for_timeout(400)
    rows = pg.locator('.tbl tbody tr')
    first = rows.nth(0).inner_text()
    third = rows.nth(2).inner_text()
    check('اتشكر ✓' in first and 'اشكره تاني' in first, 'guest list marks the thanked guest')
    check('اشكره' not in third, 'guest who declined keeps the normal button')
    pg.locator('.db-tabs button', has_text='التقرير').click()
    pg.wait_for_timeout(400)
    check(pg.locator('.db-report .db-thx').count() == 1 and 'الفرح خلص' in pg.locator('.db-report').inner_text(), 'report says the event is over and offers the thank-you')

    # guest page after the event
    g = ctx.new_page()
    g.on('pageerror', lambda e: errs.append('guest: ' + str(e)))
    g.goto(f'{B}/i/{sid}?g=g1&s=wa#album', wait_until='networkidle')
    g.wait_for_timeout(1500)
    check(g.locator('.op').count() == 0, '#album link skips the opener')
    check(g.locator('.ig-after').count() == 1, 'guest page shows the thank-you card')
    check(g.locator('form#rsvp').count() == 0 and g.locator('.ig-count').count() == 0, 'no RSVP form or countdown after the event')
    top, at_end = g.evaluate("[document.getElementById('album').getBoundingClientRect().top, scrollY >= document.scrollingElement.scrollHeight - innerHeight - 2]")
    check(-5 < top < 300 or (at_end and top < 844), f'page scrolled to the album (top={round(top)}, at end={at_end})')
    if OUT:
        g.evaluate("window.scrollTo(0, document.querySelector('.ig-after').getBoundingClientRect().top + scrollY - 80)")
        g.wait_for_timeout(400)
        g.screenshot(path=OUT + '/guest-after.png')
    g.close()
    # an invitation still to come keeps its countdown and RSVP
    d = ctx.new_page()
    d.goto(f'{B}/i?demo=ghorbal&occ=sebou', wait_until='networkidle')
    d.locator('.op').first.click()
    d.wait_for_timeout(2600)
    check(d.locator('.ig-count').count() == 1 and d.locator('form#rsvp').count() == 1 and d.locator('.ig-after').count() == 0, 'future invitation unchanged: countdown and RSVP')
    d.close()
    check(not errs, 'no JS errors' + (': ' + '; '.join(errs) if errs else ''))
    br.close()
print('ALL OK' if not fails else f'{len(fails)} FAILED')
sys.exit(1 if fails else 0)
