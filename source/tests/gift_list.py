"""The gift list, end to end on the local server (node source/dev.mjs 8790).
Checks: a reservation keeps the guest's own id when it comes from their link and hands only that browser a token; the
hosts see who reserved what (never the token) and guests only see which gifts are taken; a guest can take back their
own reservation with the token and nobody else can; the hosts can free a gift with their key only; the guest page's
«غيّرت رأيي»; the dashboard's gift board (counts, names from the host's own list, «فكّ الحجز», copy), the gift under
the guest's name and in the Excel file, the {gift} line in the thank-you message, the report, and English.
python3 source/tests/gift_list.py [OUT_DIR for screenshots]"""
import csv
import io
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


GIFTS = [{'id': 'cups', 'name': 'طقم فناجين', 'link': ''}, {'id': 'mixer', 'name': 'خلاط كهربائي', 'link': ''}, {'id': 'rug', 'name': 'سجادة للصالة', 'link': ''}]
inv = {'occ': 'wedding', 'n1': 'سلمى', 'n2': 'آدم', 'design': 'khayal', 'opener': 'curtain', 'date': '2027-05-13', 'time': '20:00', 'venue': 'قاعة النيل', 'lang': 'ar', 'gifts': GIFTS}
st, r = api('submit', {'inv': inv, 'pay': {'method': 'instapay', 'payer': 'test', 'amount': 100, 'cur': 'EGP'}, 'proof': PNG})
check(st == 200 and r.get('id') and r.get('key'), 'submit an invitation with a gift list')
sid, key = r['id'], r['key']
raw = json.loads(redis('GET', 't:inv:' + sid))
raw['st'] = 'live'
redis('SET', 't:inv:' + sid, json.dumps(raw))
guests = [{'id': 'ga', 'name': 'خالتو منى', 'phone': '01012345678', 'status': 'yes', 'count': 2},
          {'id': 'gb', 'name': 'عمرو', 'phone': '01112345678', 'status': 'yes', 'count': 1},
          {'id': 'gc', 'name': 'دينا', 'phone': '01212345678', 'status': 'yes', 'count': 1}]
st, _ = api('save', {'id': sid, 'key': key, 'guests': guests})
check(st == 200, 'save guests')

# ---- the rules on the server
st, r1 = api('gift', {'id': sid, 'gift': 'cups', 'name': 'منى', 'gid': 'ga'})
check(st == 200 and r1.get('ok') and len(r1.get('k', '')) >= 16, 'a guest reserves from their own link and gets a token')
st, r2 = api('gift', {'id': sid, 'gift': 'cups', 'name': 'حد تاني'})
check(st == 200 and r2.get('taken') and 'k' not in r2, 'the same gift cannot be reserved twice, and no token for the loser')
st, r3 = api('gift', {'id': sid, 'gift': 'mixer', 'name': 'سارة', 'gid': 'nobody'})
check(st == 200 and r3.get('ok'), 'a guest from the public link reserves another gift')
st, r4 = api('gift', {'id': sid, 'gift': 'nothere', 'name': 'سارة'})
check(st == 404, 'a gift that is not on the list cannot be reserved')
stored = json.loads(redis('HGET', 't:gf:' + sid, 'mixer'))
check('gid' not in stored, 'an unknown guest id is not kept')
st, h = api('host', q=f'&id={sid}&key={key}')
g = h.get('gifts') or {}
check(g.get('cups', {}).get('gid') == 'ga' and g.get('cups', {}).get('by') == 'منى' and g.get('mixer', {}).get('by') == 'سارة', 'the hosts see who reserved what')
check(all('k' not in v for v in g.values()), 'the hosts never get the guests\' tokens')
st, pub = api('inv', q=f'&id={sid}&p=1')
check(pub.get('gifts') == {'cups': True, 'mixer': True}, 'guests only see which gifts are taken')
st, _ = api('giftoff', {'id': sid, 'gift': 'mixer', 'k': r1['k']})
check(st == 403, 'one guest\'s token cannot free another guest\'s gift')
st, _ = api('giftoff', {'id': sid, 'gift': 'mixer', 'k': ''})
check(st == 403, 'no token, no cancelling')
st, _ = api('giftoff', q=f'&id={sid}&gift=mixer&k={r3["k"]}')
check(st == 405, 'cancelling is POST only')
st, r5 = api('giftoff', {'id': sid, 'gift': 'mixer', 'k': r3['k']})
check(st == 200 and r5.get('ok') and redis('HGET', 't:gf:' + sid, 'mixer') is None, 'the guest who reserved takes it back with their token')
st, r6 = api('gift', {'id': sid, 'gift': 'mixer', 'name': 'عمرو', 'gid': 'gb'})
check(st == 200 and r6.get('ok'), 'a freed gift can be reserved again')
st, _ = api('giftrel', {'id': sid, 'key': 'wrong', 'gift': 'mixer'})
check(st == 403, 'freeing a gift needs the hosts\' key')
st, r7 = api('giftrel', {'id': sid, 'key': key, 'gift': 'mixer'})
check(st == 200 and 'mixer' not in (r7.get('gifts') or {}) and 'cups' in (r7.get('gifts') or {}), 'the hosts free a gift and get the list back')
st, r8 = api('gift', {'id': sid, 'gift': 'mixer', 'name': 'عمرو', 'gid': 'gb'})
check(st == 200 and r8.get('ok'), 'and it can be reserved again after that')

with sync_playwright() as p:
    br = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    ctx = br.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ar-EG')
    errs = []
    # ---- the guest page: reserve, see it is yours, change your mind
    pg = ctx.new_page()
    pg.on('pageerror', lambda e: errs.append('guest: ' + str(e)))
    pg.on('dialog', lambda d: d.accept())
    pg.goto(f'{B}/i/{sid}?g=gb#rsvp', wait_until='networkidle')
    pg.wait_for_timeout(1500)
    sec = pg.locator('.ig-gifts')
    sec.scroll_into_view_if_needed()
    row = sec.locator('li', has_text='سجادة للصالة')
    check(row.locator('button', has_text='هحجزها').count() == 1, 'guest page: a free gift has «هحجزها»')
    check(sec.locator('li', has_text='طقم فناجين').locator('.ig-tag', has_text='محجوزة').count() == 1, 'guest page: a gift someone else reserved shows «محجوزة»')
    row.locator('button', has_text='هحجزها').click()
    pg.wait_for_timeout(800)
    check(row.locator('.ig-tag--mine').count() == 1 and row.locator('button', has_text='غيّرت رأيي').count() == 1, 'guest page: after reserving, «حجزتها انت» and «غيّرت رأيي»')
    rug = json.loads(redis('HGET', 't:gf:' + sid, 'rug') or 'null')
    check(rug and rug.get('gid') == 'gb' and rug.get('by') == 'عمرو', 'the reservation is kept with the guest from the link')
    if OUT:
        sec.screenshot(path=OUT + '/gift-guest.png')
    row.locator('button', has_text='غيّرت رأيي').click()
    pg.wait_for_timeout(800)
    check(row.locator('button', has_text='هحجزها').count() == 1 and redis('HGET', 't:gf:' + sid, 'rug') is None, 'guest page: «غيّرت رأيي» frees it on the server')
    check('اتلغى الحجز' in sec.locator('xpath=..').inner_text(), 'guest page: says the reservation was cancelled')
    row.locator('button', has_text='هحجزها').click()
    pg.wait_for_timeout(800)
    pg.reload(wait_until='networkidle')
    pg.wait_for_timeout(1200)
    row = pg.locator('.ig-gifts li', has_text='سجادة للصالة')
    check(row.locator('button', has_text='غيّرت رأيي').count() == 1, 'guest page: after a reload the same browser can still take it back')
    sw = pg.evaluate('document.documentElement.scrollWidth')
    check(sw <= 391, f'guest page: no sideways scroll ({sw})')
    pg.close()
    # someone else's browser has no token: no «غيّرت رأيي»
    ctx2 = br.new_context(viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True, locale='ar-EG')
    p2 = ctx2.new_page()
    p2.goto(f'{B}/i/{sid}?g=gb#rsvp', wait_until='networkidle')
    p2.wait_for_timeout(1500)
    row2 = p2.locator('.ig-gifts li', has_text='سجادة للصالة')
    check(row2.locator('button', has_text='غيّرت رأيي').count() == 0 and row2.locator('.ig-tag').count() == 1, 'another phone cannot take back the reservation')
    ctx2.close()
    # the sample invitation in English: reserving and changing your mind work on this phone only
    pe = ctx.new_page()
    pe.on('pageerror', lambda e: errs.append('demo en: ' + str(e)))
    pe.on('dialog', lambda d: d.accept('Sara') if d.type == 'prompt' else d.accept())
    pe.goto(f'{B}/i?demo=khayal&occ=wedding&lang=en#rsvp', wait_until='networkidle')
    pe.wait_for_timeout(1500)
    rowe = pe.locator('.ig-gifts li').first
    rowe.locator('button', has_text='Reserve').click()
    pe.wait_for_timeout(400)
    check(rowe.locator('button', has_text='Changed my mind').count() == 1, 'sample invitation in English: «Changed my mind» after reserving')
    rowe.locator('button', has_text='Changed my mind').click()
    pe.wait_for_timeout(400)
    check(rowe.locator('button', has_text='Reserve').count() == 1, 'sample invitation: changing your mind frees it again')
    pe.close()

    # ---- the dashboard: the gift board
    pg = ctx.new_page()
    pg.on('pageerror', lambda e: errs.append('dashboard: ' + str(e)))
    pg.on('dialog', lambda d: d.accept())
    pg.goto(f'{B}/dashboard#k={sid}.{key}', wait_until='networkidle')
    pg.wait_for_timeout(1800)
    board = pg.locator('#gifts')
    check(board.count() == 1, 'dashboard: the overview has the gift board')
    bt = board.inner_text() if board.count() else ''
    check('اتحجز ٣ من ٣' in bt, 'dashboard: counts 3 of 3 reserved')
    cups = board.locator('li', has_text='طقم فناجين').inner_text()
    check('محجوزة باسم' in cups and 'خالتو منى' in cups, 'dashboard: a reservation from a guest\'s link shows the name from the hosts\' own list')
    if OUT:
        board.screenshot(path=OUT + '/gift-board.png')
    board.locator('li', has_text='خلاط كهربائي').locator('button', has_text='فكّ الحجز').click()
    pg.wait_for_timeout(1000)
    bt = board.inner_text()
    check('اتحجز ٢ من ٣' in bt and 'لسه متاحة' in board.locator('li', has_text='خلاط كهربائي').inner_text(), 'dashboard: «فكّ الحجز» frees it on the board')
    check(redis('HGET', 't:gf:' + sid, 'mixer') is None, 'dashboard: and on the server')
    pg.evaluate('() => { window.__copied = ""; navigator.clipboard.writeText = (t) => { window.__copied = t; return Promise.resolve(); }; }')
    board.locator('button', has_text='انسخ القايمة').click()
    pg.wait_for_timeout(400)
    copied = pg.evaluate('window.__copied')
    check('قايمة الهدايا' in copied and '✓ طقم فناجين' in copied and '○ خلاط كهربائي' in copied, 'dashboard: «انسخ القايمة» copies who reserved what')
    check(board.locator('a', has_text='عدّل القايمة').get_attribute('href').endswith('#gifts'), 'dashboard: «عدّل القايمة» opens the list on the create page')
    sw = pg.evaluate('document.documentElement.scrollWidth')
    check(sw <= 391, f'dashboard: no sideways scroll ({sw})')
    # the gift under the guest's name, and in the Excel file
    pg.locator('.db-tabs button', has_text='الضيوف').click()
    pg.wait_for_timeout(600)
    mona = pg.locator('tr', has_text='خالتو منى').inner_text()
    check('طقم فناجين' in mona, 'guest list: the gift under the guest\'s name')
    with pg.expect_download() as dl:
        pg.locator('button', has_text='نزّل القايمة Excel').click()
    rows = list(csv.reader(io.StringIO(open(dl.value.path(), encoding='utf-8-sig').read())))
    hi = rows[0].index('الهدية') if 'الهدية' in rows[0] else -1
    rmona = next((x for x in rows if x and x[0] == 'خالتو منى'), [])
    check(hi > 0 and rmona and rmona[hi] == 'طقم فناجين', 'Excel: a «الهدية» column with the gift')
    # the report prints the gift list
    pg.locator('.db-tabs button', has_text='التقرير').click()
    pg.wait_for_timeout(600)
    rep = pg.locator('.db-report .db-gifts')
    check(rep.count() == 1 and rep.locator('button').count() == 0 and 'خالتو منى' in rep.inner_text(), 'report: the gift list, without buttons')
    pg.close()

    # ---- the thank-you message: {gift} for the guests who reserved, the line left out for the others
    raw = json.loads(redis('GET', 't:inv:' + sid))
    raw['data']['date'] = '2026-11-20'
    redis('SET', 't:inv:' + sid, json.dumps(raw))
    redis('HSET', 't:ci:' + sid, 'ga', '1764000000000')
    redis('HSET', 't:ci:' + sid, 'gb', '1764000000000')
    redis('HSET', 't:ci:' + sid, 'gc', '1764000000000')
    pg = ctx.new_page()
    pg.on('pageerror', lambda e: errs.append('thanks: ' + str(e)))
    pg.goto(f'{B}/dashboard#k={sid}.{key}', wait_until='networkidle')
    pg.wait_for_timeout(1800)
    pg.evaluate("""() => { const all = JSON.parse(localStorage.getItem('talla.invites.v1')); all.forEach((x) => { x.waThanks = 'أهلًا {name} 🤍\\nشكرًا إنك نوّرت {title}.\\nوشكرًا على {gift} 🎁'; }); localStorage.setItem('talla.invites.v1', JSON.stringify(all)); }""")
    pg.reload(wait_until='networkidle')
    pg.wait_for_timeout(1800)
    hint = pg.locator('.db-thx button', has_text='نص رسالة الشكر')
    if hint.count():
        hint.first.click()
        pg.wait_for_timeout(300)
    check('{gift}' in pg.locator('.db-thx').inner_text(), 'thank-you: the hint names {gift}')
    pg.evaluate('() => { window.__wa = []; window.open = (u) => { window.__wa.push(u); return null; }; }')
    pg.locator('.db-thx .btn--gold').first.click()
    pg.wait_for_timeout(500)
    for _ in range(3):
        if pg.locator('.modal .btn--gold').count():
            pg.locator('.modal .btn--gold').click()
        pg.wait_for_timeout(400)
    msgs = [unquote(u.split('text=')[1]) if 'text=' in u else '' for u in pg.evaluate('window.__wa')]
    m_mona = next((m for m in msgs if 'خالتو منى' in m), '')
    m_amr = next((m for m in msgs if 'عمرو' in m), '')
    m_dina = next((m for m in msgs if 'دينا' in m), '')
    check('وشكرًا على طقم فناجين' in m_mona and 'وشكرًا على سجادة للصالة' in m_amr, 'thank-you: each guest who reserved is thanked for their own gift')
    check(m_dina and 'وشكرًا على' not in m_dina and 'شكرًا إنك نوّرت' in m_dina, 'thank-you: the line is left out for the guest who reserved nothing')
    if not m_dina or 'وشكرًا على' in m_dina:
        print('   messages:', msgs)
    pg.close()

    # ---- English dashboard
    pe = ctx.new_page()
    pe.on('pageerror', lambda e: errs.append('dashboard en: ' + str(e)))
    pe.goto(f'{B}/dashboard?lang=en#k={sid}.{key}', wait_until='networkidle')
    pe.wait_for_timeout(1800)
    bt = pe.locator('#gifts').inner_text() if pe.locator('#gifts').count() else ''
    check('Gift list' in bt and '2 of 3 reserved' in bt and 'Reserved by' in bt and 'Still free' in bt and 'Free it' in bt, 'dashboard in English')
    if OUT:
        pe.locator('#gifts').screenshot(path=OUT + '/gift-board-en.png')
    pe.close()
    check(not errs, 'no JS errors' + ('' if not errs else ': ' + '; '.join(errs[:3])))
    br.close()

print('\n' + ('ALL GOOD' if not fails else f'{len(fails)} FAILED'))
sys.exit(1 if fails else 0)
