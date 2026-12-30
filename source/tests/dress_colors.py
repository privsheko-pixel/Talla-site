"""«ألوان الحفلة»: the colours hosts ask guests to wear (up to 4) and the ones nobody should wear (up to 2), end to end on
the local server (node source/dev.mjs 8794).
Checks: the server keeps only #RRGGBB colours with short names, each colour once (the wear list wins), at most 4 and 2,
and nothing at all when none is left, on submit and on save; the guest page shows them under the dress code as round
swatches with their names (the ones to avoid crossed out, a ring that fits light and dark cards), once even with two
parties, in Egyptian, Gulf (Gulf designs) or English, also with no venue, and nothing when empty or in the demo; the guest
assistant answers what to wear and which colour with them; the reminder before the event gets a dress code and colours
line and the transport line, in the three voices, each left out when empty, and a host's own text can add them; «مناسبة
تانية» carries them with «نفس المكان»; the create page picks up to 4 and 2, moves a colour between the lists, removes
one, adds a colour of its own (named after the nearest colour, or as typed), keeps them in the draft and the preview, in
Arabic and English; and no sideways scroll on a phone.
python3 source/tests/dress_colors.py [BASE_URL] [OUT_DIR for screenshots]"""
import json
import re
import sys
import urllib.request
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from playwright.sync_api import sync_playwright

B = (sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:8794').rstrip('/')
OUT = sys.argv[2] if len(sys.argv) > 2 else ''
PNG = 'data:image/png;base64,' + 'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=='
AR = re.compile(r'[\u0600-\u06FF]')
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


TOMORROW = (datetime.now(ZoneInfo(TZ)) + timedelta(days=1)).strftime('%Y-%m-%d')


def make(extra, guests=None, live=True):
    inv = {'occ': 'wedding', 'n1': 'سلمى', 'n2': 'آدم', 'design': 'velvet', 'opener': 'seal', 'date': TOMORROW, 'time': '20:00',
           'venue': 'قاعة النيل', 'address': 'المعادي', 'album': True, 'lang': 'ar'}
    inv.update(extra)
    st, r = api('submit', {'inv': inv, 'pay': {'method': 'instapay', 'payer': 'test', 'amount': 100, 'cur': 'EGP'}, 'proof': PNG})
    if st != 200:
        raise SystemExit(f'submit failed: {st} {r}')
    if live:
        raw = json.loads(redis('GET', 't:inv:' + r['id']))
        raw['st'] = 'live'
        redis('SET', 't:inv:' + r['id'], json.dumps(raw))
    if guests:
        api('save', {'id': r['id'], 'key': r['key'], 'guests': guests})
    return r['id'], r['key']


def stored(sid):
    return json.loads(redis('GET', 't:inv:' + sid))['data']


# ---------------------------------------------------------------- the server
MESSY = {
    'wear': [{'c': 'red'}, {'c': '#12345'}, {'c': '#GGGGGG', 'n': 'غلط'}, {'c': ' #e4649a ', 'n': '  بينك   فاتح  ', 'e': 'Pink', 'evil': '<b>x</b>'},
             {'c': '#E4649A', 'n': 'مكرر'}, {'c': '#FFFFFF', 'n': 'ب' * 40, 'e': 'W' * 40}, {'c': '#c8a048', 'n': 'دهبي', 'e': 'Gold'},
             {'c': '#141414', 'n': 42, 'e': None}, {'c': '#0E7A5F', 'n': 'زمردي'}, 'not a colour', None],
    'avoid': [{'c': '#ffffff', 'n': 'أبيض'}, {'c': '#7B1E3C', 'n': 'نبيتي', 'e': 'Burgundy'}, 'x', None, {'c': '#1E2A55', 'n': 'كحلي'}, {'c': '#A6CBEB', 'n': 'لبني'}],
    'extra': 'not kept'}
sid0, key0 = make({'colors': MESSY}, live=False)
c0 = stored(sid0).get('colors') or {}
w0, a0 = c0.get('wear') or [], c0.get('avoid') or []
check(set(c0.keys()) == {'wear', 'avoid'}, 'server keeps only the two lists')
check([x['c'] for x in w0] == ['#E4649A', '#FFFFFF', '#C8A048', '#141414'], f'wear: bad hex dropped, upper case, each colour once, 4 at most ({[x["c"] for x in w0]})')
check(w0[0]['n'] == 'بينك فاتح' and len(w0[1]['n']) == 24 and len(w0[1]['e']) == 24 and w0[3]['n'] == '42' and w0[3]['e'] == '', 'names trimmed, capped at 24, not text made text or empty')
check(all(set(x.keys()) == {'c', 'n', 'e'} for x in w0 + a0), 'a colour keeps only c, n and e')
check([x['c'] for x in a0] == ['#7B1E3C', '#1E2A55'], f'avoid: a colour already worn is dropped, 2 at most ({[x["c"] for x in a0]})')
d0 = stored(sid0)
st, _ = api('save', {'id': sid0, 'key': key0, 'inv': {**d0, 'colors': {'wear': [{'c': 'nope'}], 'avoid': [{'c': '#FFF'}]}}})
check(st == 200 and 'colors' not in stored(sid0), 'save: nothing left, nothing kept')
st, _ = api('save', {'id': sid0, 'key': key0, 'inv': {**d0, 'colors': 'pink'}})
check(st == 200 and 'colors' not in stored(sid0), 'save: not a list, nothing kept')
st, _ = api('save', {'id': sid0, 'key': key0, 'inv': {**d0, 'colors': {'avoid': [{'c': '#abcdef'}]}}})
check(st == 200 and stored(sid0).get('colors') == {'wear': [], 'avoid': [{'c': '#ABCDEF', 'n': '', 'e': ''}]}, 'save: a colour with no name is kept, the other list empty')

# ---------------------------------------------------------------- invitations
PINK = {'c': '#E4649A', 'n': 'بينك', 'e': 'Pink'}
GOLD = {'c': '#C8A048', 'n': 'دهبي', 'e': 'Gold'}
OFFW = {'c': '#F3EDE1', 'n': 'أوف وايت', 'e': 'Off-white'}
WHITE = {'c': '#FFFFFF', 'n': 'أبيض', 'e': 'White'}
COLS = {'wear': [PINK, GOLD, OFFW], 'avoid': [WHITE]}
RIDE = 'الأوتوبيس بيتحرك من قدام النادي الساعة ٤ العصر.\n\nأقرب محطة قطر: الغردقة.'
FAQ = [{'q': 'الدريس كود إيه؟', 'a': 'سواريه، وياريت ألوان فاتحة.'}, {'q': 'فيه مكان للعربيات؟', 'a': 'أيوه، فيه جراج قدام القاعة.'}]
YES = [{'id': 'g1', 'name': 'خالتو منى', 'phone': '01012345678', 'status': 'yes', 'count': 2}]
sid_ar, key_ar = make({'dress': 'سواريه', 'colors': COLS, 'ride': RIDE, 'faq': FAQ, 'map': 'https://maps.app.goo.gl/venue'}, YES)
sid_gulf, key_gulf = make({'design': 'roshan', 'occ': 'katb', 'dress': 'سواريه', 'colors': {'wear': [PINK, GOLD], 'avoid': [WHITE]},
                           'faq': [{'q': 'فيه مواقف؟', 'a': 'إيه، فيه مواقف.'}]}, [{'id': 'g1', 'name': 'نوره', 'phone': '0501234567', 'status': 'yes'}])
sid_en, key_en = make({'lang': 'en', 'n1': 'Salma', 'n2': 'Adam', 'design': 'nile', 'occ': 'engage', 'venue': 'Nile Hall', 'address': 'Maadi',
                       'dress': 'Evening wear', 'colors': {'wear': [PINK, GOLD], 'avoid': [WHITE, {'c': '#141414', 'n': 'أسود', 'e': 'Black'}]},
                       'ride': 'A shuttle leaves Tahrir Square at 4 pm.\nFree parking at the hotel.', 'faq': [{'q': 'Is there parking?', 'a': 'Yes, free parking.'}]},
                      [{'id': 'g1', 'name': 'Sara', 'phone': '01112345678', 'status': 'yes'}])
sid_none, key_none = make({'colors': {'wear': [{'c': 'nope'}]}, 'faq': FAQ}, YES)
sid_split, _ = make({'colors': COLS, 'dress': 'سواريه', 'split': {'l1': 'حفل النساء', 'l2': 'حفل الرجال', 'date': TOMORROW, 'time': '21:00', 'venue': 'مجلس العائلة', 'address': 'حولي', 'map': ''}},
                    [{'id': 'm1', 'name': 'أحمد', 'phone': '01012340000', 'status': 'pending', 'party': 2}])
sid_nov, _ = make({'venue': '', 'address': '', 'dress': 'كاجوال', 'colors': {'wear': [PINK], 'avoid': []}})

with sync_playwright() as p:
    br = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    PHONE = dict(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
    ctx = br.new_context(**PHONE, locale='ar-EG', timezone_id=TZ)
    ctx.route('https://maps.google.com/**', lambda route: route.fulfill(status=200, body=''))
    ctx.route('https://wa.me/**', lambda route: route.fulfill(status=200, body='wa'))
    errs = []
    pg = ctx.new_page()
    pg.on('pageerror', lambda e: errs.append(str(e)))

    def guest(sid, q=''):
        pg.goto(f'{B}/i/{sid}{q}#pass', wait_until='domcontentloaded')
        pg.wait_for_selector('.ig-body', timeout=8000)
        pg.wait_for_timeout(500)
        return pg.locator('.ig-body .ig-cols:not(.ig-cols--sm)')

    def swatches(kind):
        return pg.evaluate("""(k) => [...document.querySelectorAll('.ig-body .ig-cols:not(.ig-cols--sm) .ig-cols__g--' + k + ' li')].map((li) => {
          const sw = li.querySelector('.ig-sw'); const cs = getComputedStyle(sw); const a = getComputedStyle(sw, '::after');
          return { n: li.innerText.trim(), bg: cs.backgroundColor, ring: cs.boxShadow, cross: a.content !== 'none' && a.content !== 'normal', w: sw.getBoundingClientRect().width }; })""", kind)

    def heads():
        return [x.strip() for x in pg.locator('.ig-body .ig-cols:not(.ig-cols--sm) .ig-cols__k').all_inner_texts()]

    def ask(text):
        f = pg.locator('.ig-faq form.ig-ask')
        f.locator('input').fill(text)
        f.locator('button').click()
        pg.wait_for_timeout(150)
        b = pg.locator('.ig-faq .ig-bubble').last
        return b.inner_text() if b.count() else ''

    def no_sideways(what, page=None):
        sw = (page or pg).evaluate('document.scrollingElement.scrollWidth')
        check(sw <= 391, f'{what}: no sideways scroll ({sw})')

    def top_at(sel, gap, page=None):
        page = page or pg
        page.wait_for_timeout(1200)
        page.evaluate("([s, g]) => window.scrollTo({ top: document.querySelector(s).getBoundingClientRect().top + window.scrollY - g, behavior: 'instant' })", [sel, gap])
        page.wait_for_timeout(300)

    # ---- Egyptian guest page (a light design)
    cols = guest(sid_ar)
    check(cols.count() == 1, 'guest page shows the colours once')
    check(pg.evaluate("() => { const c = document.querySelector('.ig-body .ig-cols'); const p = c && c.previousElementSibling; return !!p && p.classList.contains('ig-dress') && !!c.closest('section').querySelector('.ig-venue'); }"), 'right under the dress code, in the place card')
    check(heads() == ['ألوان الحفلة', 'ياريت محدش يلبس'], f'Egyptian: «ألوان الحفلة» and «ياريت محدش يلبس» ({heads()})')
    w, a = swatches('wear'), swatches('avoid')
    check([x['n'] for x in w] == ['بينك', 'دهبي', 'أوف وايت'] and [x['n'] for x in a] == ['أبيض'], 'the colours by name, in the hosts\' order')
    check([x['bg'] for x in w] == ['rgb(228, 100, 154)', 'rgb(200, 160, 72)', 'rgb(243, 237, 225)'] and a[0]['bg'] == 'rgb(255, 255, 255)', 'round swatches in the colours themselves')
    check(all(not x['cross'] for x in w) and a[0]['cross'], 'only the colours to avoid are crossed by a line')
    check(all('rgba(58, 44, 34' in x['ring'] for x in w + a), 'a light card: a dark ring, so white shows')
    check(all(x['w'] >= 28 for x in w + a), 'swatches big enough to see')
    no_sideways('Arabic guest page')
    if OUT:
        top_at('.ig-body .ig-cols', 360)
        pg.screenshot(path=f'{OUT}/colors-guest-ar.png')
        pg.locator('.ig-body section.ig-card', has=pg.locator('.ig-venue')).first.screenshot(path=f'{OUT}/colors-card-ar.png')

    # ---- the assistant
    t = ask('ألبس إيه؟')
    check('سواريه، وياريت ألوان فاتحة.' in t and 'ألوان الحفلة:' in t and 'بينك' in t and 'ياريت محدش يلبس:' in t and 'أبيض' in t, f'«ألبس إيه؟»: the hosts\' answer and the colours ({t[:60]})')
    check(pg.locator('.ig-faq .ig-bubble').last.locator('.ig-sw').count() == 4, 'the answer shows the swatches too')
    if OUT:
        pg.locator('.ig-faq').screenshot(path=f'{OUT}/colors-assistant-ar.png')
    t = ask('ينفع ألبس أبيض؟')
    check('ياريت محدش يلبس:' in t and 'أبيض' in t, '«ينفع ألبس أبيض؟»: the colours to avoid')
    t = ask('الألوان إيه؟')
    check('ألوان الحفلة:' in t and 'دهبي' in t, '«الألوان إيه؟»: the party\'s colours')
    t = ask('فيه بينك؟')
    check('ألوان الحفلة:' in t, 'a colour of the party by name')
    t = ask('فيه مكان للعربيات؟')
    check('جراج' in t and 'ألوان الحفلة' not in t, 'parking: the hosts\' answer, no colours')
    t = ask('الموسيقى حلوة؟')
    check('السؤال ده مالوش رد جاهز.' in t, 'anything else: no ready answer, as before')
    pg.locator('.ig-faq .ig-chip').nth(0).click()
    pg.wait_for_timeout(150)
    t = pg.locator('.ig-faq .ig-bubble').first.inner_text()
    check('سواريه' in t and 'ألوان الحفلة:' in t, 'the dress code question\'s chip shows the colours too')
    pg.locator('.ig-faq .ig-chip').nth(1).click()
    pg.wait_for_timeout(150)
    check('ألوان الحفلة' not in pg.locator('.ig-faq .ig-bubble').first.inner_text(), 'the parking chip does not')

    # ---- nothing to show: none, the demo; once with two parties; no venue
    check(guest(sid_none).count() == 0 and pg.locator('.ig-dress').count() == 0, 'no colours (all bad): nothing shows')
    t = ask('الألوان إيه؟')
    check('ألوان الحفلة' not in t, 'and the assistant has no colours')
    pg.goto(f'{B}/i?demo=velvet&occ=wedding#pass', wait_until='domcontentloaded')
    pg.wait_for_selector('.ig-body', timeout=8000)
    pg.wait_for_timeout(400)
    check(pg.locator('.ig-cols').count() == 0, 'the demo shows no colours')
    cols = guest(sid_split)
    check(pg.locator('.ig-venue').count() == 2 and cols.count() == 1, 'two parties: the colours once')
    cols = guest(sid_split, '?g=m1')
    check(cols.count() == 1 and 'مجلس العائلة' in pg.locator('.ig-body').inner_text(), 'a guest of the second party sees them once too')
    cols = guest(sid_nov)
    check(cols.count() == 1 and pg.locator('.ig-venue').count() == 0 and 'كاجوال' in pg.locator('.ig-body').inner_text(), 'no venue: the dress code and colours in a card of their own')

    # ---- Gulf design
    cols = guest(sid_gulf)
    check(heads() == ['ألوان الحفل', 'نرجو عدم لبس'], f'Gulf: «ألوان الحفل» and «نرجو عدم لبس» ({heads()})')
    check([x['n'] for x in swatches('wear')] == ['وردي', 'ذهبي'] and [x['n'] for x in swatches('avoid')] == ['أبيض'], 'Gulf: the colours\' Gulf names')
    if OUT:
        top_at('.ig-body .ig-cols', 360)
        pg.screenshot(path=f'{OUT}/colors-guest-gulf.png')
    t = ask('وش ألبس؟')
    check('الدريس كود: سواريه' in t and 'ألوان الحفل:' in t and 'وردي' in t and 'نرجو عدم لبس:' in t, f'Gulf assistant: the dress code and colours with no question of the hosts\' own ({t[:60]})')

    # ---- English invitation (a dark design)
    cols = guest(sid_en)
    check(heads() == ['Colours', 'Please avoid'], f'English: "Colours" and "Please avoid" ({heads()})')
    w, a = swatches('wear'), swatches('avoid')
    check([x['n'] for x in w] == ['Pink', 'Gold'] and [x['n'] for x in a] == ['White', 'Black'], 'English: the English names')
    check(all('rgba(255, 244, 230' in x['ring'] for x in w + a), 'a dark card: a light ring, so black shows')
    check(not AR.search(cols.inner_text()), 'English: no Arabic in the colours')
    no_sideways('English guest page')
    if OUT:
        top_at('.ig-body .ig-cols', 360)
        pg.screenshot(path=f'{OUT}/colors-guest-en.png')
    t = ask('What should I wear?')
    check('Dress code: Evening wear' in t and 'Colours:' in t and 'Pink' in t and 'Please avoid:' in t and 'Black' in t and not AR.search(t), f'English assistant ({t[:60]})')
    t = ask('Can I wear white?')
    check('Please avoid:' in t and 'White' in t, 'English: "Can I wear white?"')

    # ---- the reminder before the event
    def eve_text(sid, key):
        pg.goto(f'{B}/dashboard#k={sid}.{key}', wait_until='domcontentloaded')
        pg.wait_for_selector('.db-eve', timeout=8000)
        pg.wait_for_timeout(600)
        pg.locator('.db-eve button', has_text='نص رسالة التفكير').click()
        pg.wait_for_timeout(300)
        return pg.locator('.db-eve__pv').inner_text()

    pv = eve_text(sid_ar, key_ar)
    lines = pv.split('\n')
    dl = '👗 الدريس كود: سواريه · الألوان: بينك ودهبي وأوف وايت · ياريت محدش يلبس أبيض'
    check(dl in lines, f'reminder: the dress code and colours line ({[x for x in lines if "👗" in x]})')
    check('🚌 المواصلات: الأوتوبيس بيتحرك من قدام النادي الساعة ٤ العصر.\nأقرب محطة قطر: الغردقة.' in pv, 'reminder: the transport note, its lines kept and the blank one dropped')
    check(lines.index(dl) > [i for i, x in enumerate(lines) if x.startswith('📍')][0] and lines.index(dl) > lines.index('https://maps.app.goo.gl/venue'), 'after the place and the map')
    hint = pg.locator('.db-eve').inner_text()
    check('{dress}' in hint and '{ride}' in hint and 'الدريس كود والألوان' in hint, 'the text\'s hint names {dress} and {ride}')
    check(pg.locator('.db-eve__add').count() == 0, 'the ready text needs no buttons to add them')
    if OUT:
        pg.locator('.db-eve').screenshot(path=f'{OUT}/colors-reminder-panel.png')
        top_at('.db-eve__pv', 170)
        pg.screenshot(path=f'{OUT}/colors-reminder.png')
    # a host who wrote their own text before: it stays theirs, and the lines are a tap away
    OLD = 'أهلًا {name} 🤍\nبنفكّرك إن {title} {when}، ومستنيينك.\n📍 {place}\n{map}\nترابيزتك رقم {table}.\nكود دخولك وكل التفاصيل في لينكك:\n{link}'
    pg.locator('.db-eve textarea').fill(OLD)
    pg.wait_for_timeout(300)
    pv = pg.locator('.db-eve__pv').inner_text()
    check('👗' not in pv and '🚌' not in pv, 'a host\'s own text keeps its own lines')
    add = pg.locator('.db-eve__add button')
    check(add.count() == 2 and 'ضيف سطر الدريس كود والألوان' in add.nth(0).inner_text() and 'ضيف سطر المواصلات' in add.nth(1).inner_text(), 'and gets a button for each new line')
    add.nth(1).click()
    pg.wait_for_timeout(200)
    pg.locator('.db-eve__add button').first.click()
    pg.wait_for_timeout(300)
    tv = pg.locator('.db-eve textarea').input_value().split('\n')
    check(tv[4:6] == ['👗 {dress}', '🚌 المواصلات: {ride}'] and tv[3] == '{map}', f'the lines go after the place and map, the dress code first ({tv[3:7]})')
    pv = pg.locator('.db-eve__pv').inner_text()
    check(dl in pv and '🚌 المواصلات: الأوتوبيس' in pv and pg.locator('.db-eve__add').count() == 0, 'and the message has them')
    pg.locator('.db-eve textarea').fill('')   # back to the ready text
    pg.wait_for_timeout(200)

    pv = eve_text(sid_none, key_none)
    check('👗' not in pv and '🚌' not in pv and '📍 قاعة النيل، المعادي' in pv and 'ترابيزتك' not in pv, 'no dress code, colours or transport: both lines left out')
    pv = eve_text(sid_gulf, key_gulf)
    check('👗 الدريس كود: سواريه · الألوان: وردي وذهبي · نرجو عدم لبس: أبيض' in pv and '🚌' not in pv, f'Gulf reminder: Gulf names and wording ({[x for x in pv.split(chr(10)) if "👗" in x]})')
    pv = eve_text(sid_en, key_en)
    check('👗 Dress code: Evening wear · Colours: Pink and Gold · Please avoid: White or Black' in pv and '🚌 Getting there: A shuttle leaves Tahrir Square at 4 pm.\nFree parking at the hotel.' in pv, 'English reminder')

    # ---- «مناسبة تانية»: with «نفس المكان»
    pg.goto(f'{B}/dashboard#k={sid_ar}.{key_ar}', wait_until='domcontentloaded')
    pg.wait_for_selector('.db-head', timeout=8000)
    pg.wait_for_timeout(800)
    src = next(x for x in pg.evaluate("() => JSON.parse(localStorage.getItem('talla.invites.v1') || '[]')") if x.get('sid') == sid_ar)
    check(src.get('colors') == {'wear': [{**PINK}, {**GOLD}, {**OFFW}], 'avoid': [{**WHITE}]}, 'the dashboard brings the colours onto the device')

    def next_draft(place):
        pg.goto(f"{B}/dashboard?id={src['id']}", wait_until='domcontentloaded')
        pg.wait_for_selector('.db-head', timeout=8000)
        pg.wait_for_timeout(600)
        pg.locator('.db-head button', has_text='مناسبة تانية').click()
        box = pg.locator('.modal .nx')
        box.wait_for()
        box.locator('.nx-occ button', has_text='حنّة').click()
        po = box.locator('label.nx-opt', has_text='نفس المكان')
        tags = po.locator('.nx-tags em').all_inner_texts()
        if place:
            po.locator('input').check()
        before = {x['id'] for x in pg.evaluate("() => JSON.parse(localStorage.getItem('talla.invites.v1') || '[]')")}
        box.locator('button.nx-go').click()
        pg.wait_for_url('**/create?id=*&step=1', timeout=8000)
        allv = pg.evaluate("() => JSON.parse(localStorage.getItem('talla.invites.v1') || '[]')")
        return tags, next(x for x in allv if x['id'] not in before)

    tags, nd = next_draft(False)
    check('ألوان الحفلة' in tags and tags.index('ألوان الحفلة') == tags.index('الدريس كود') + 1, f'«نفس المكان» lists the colours right after the dress code ({tags})')
    check(not nd.get('colors') and not nd.get('dress'), 'not ticked: the new draft starts without them')
    tags, nd = next_draft(True)
    check(nd.get('colors') == src['colors'] and nd.get('dress') == 'سواريه', 'ticked: the same colours with the dress code')
    pg.goto(f"{B}/create?id={nd['id']}&step=3", wait_until='domcontentloaded')
    pg.wait_for_selector('.cr-cols', timeout=8000)
    check(pg.locator('.cr-colchip').count() == 4, 'the new draft opens with the colours picked')

    # ---- create page: pick, limits, move, remove, a colour of their own
    pg.goto(f'{B}/create?occ=wedding&design=velvet&n1=ليلى&n2=كريم', wait_until='domcontentloaded')
    pg.wait_for_selector('.cr-steps button', timeout=8000)
    pg.locator('.cr-steps button').nth(3).click()
    pg.wait_for_timeout(500)
    box = pg.locator('.cr-cols')
    check(box.count() == 1 and 'ألوان الحفلة (اختياري)' in box.inner_text(), 'create: «ألوان الحفلة (اختياري)»')
    check(pg.evaluate("() => { const b = document.querySelector('.cr-cols'); const p = b.previousElementSibling; return !!p && p.textContent.includes('الدريس كود (اختياري)'); }"), 'create: right under the dress code')
    grid = box.locator('.cr-cols__grid .cr-sw')
    check(grid.count() == 17 and box.locator('.cr-sw--own').count() == 1, f'create: 16 swatches and «لون تاني» ({grid.count()})')
    modes = box.locator('.cr-cols__modes button')
    check(modes.nth(0).get_attribute('aria-pressed') == 'true' and modes.nth(1).get_attribute('aria-pressed') == 'false', 'create: «ألوان الحفلة» is picked first')

    def sw(name):
        return box.locator('.cr-cols__grid .cr-sw').filter(has_text=name).first

    def chips(k):
        return [x.strip() for x in box.locator(f'.cr-cols__line--{k} .cr-colchip > span').all_inner_texts()]

    for n in ['بينك', 'دهبي', 'أوف وايت', 'شامبين']:
        sw(n).click()
    pg.wait_for_timeout(150)
    check(chips('wear') == ['بينك', 'دهبي', 'أوف وايت', 'شامبين'] and sw('بينك').get_attribute('aria-pressed') == 'true', 'create: four colours picked, shown as chips')
    check(box.locator('.cr-cols__grid .cr-sw:disabled').count() == 13 and 'أربع ألوان كفاية' in box.inner_text(), 'create: then the rest wait (4 at most)')
    sw('أحمر').click(force=True)
    check(len(chips('wear')) == 4, 'create: a fifth does not get in')
    box.locator('.cr-colchip button[aria-label="شيل شامبين"]').click()
    pg.wait_for_timeout(150)
    check(chips('wear') == ['بينك', 'دهبي', 'أوف وايت'] and box.locator('.cr-cols__grid .cr-sw:disabled').count() == 0 and sw('شامبين').get_attribute('aria-pressed') == 'false', 'create: × removes one, and the others are free again')
    sw('بينك').click()
    pg.wait_for_timeout(100)
    check(chips('wear') == ['دهبي', 'أوف وايت'], 'create: tapping a picked colour again removes it')
    sw('بينك').click()
    modes.nth(1).click()
    pg.wait_for_timeout(100)
    check(modes.nth(1).get_attribute('aria-pressed') == 'true' and sw('بينك').get_attribute('aria-pressed') == 'false', 'create: «ياريت محدش يلبس» has its own picks')
    sw('أبيض').click()
    sw('دهبي').click()
    pg.wait_for_timeout(100)
    check(chips('avoid') == ['أبيض', 'دهبي'] and chips('wear') == ['أوف وايت', 'بينك'], 'create: a worn colour moves to the other list, not in both')
    check(box.locator('.cr-cols__grid .cr-sw:disabled').count() == 15 and 'لونين كفاية' in box.inner_text(), 'create: 2 to avoid at most')
    box.locator('.cr-colchip button[aria-label="شيل دهبي"]').click()
    modes.nth(0).click()
    sw('دهبي').click()
    pg.wait_for_timeout(100)
    # a colour of their own: named after the nearest colour, or as typed
    box.locator('.cr-sw--own').click()
    own = box.locator('.cr-cols__own')
    own.locator('input[type=color]').fill('#40e0d0')
    pg.wait_for_timeout(150)
    check(own.locator('.input').get_attribute('placeholder') == 'تركواز' and 'تركواز' in own.inner_text(), 'create: a colour of their own gets a sensible name («تركواز»)')
    own.locator('button').click()
    pg.wait_for_timeout(150)
    check(chips('wear') == ['أوف وايت', 'بينك', 'دهبي', 'تركواز'] and box.locator('.cr-cols__own').count() == 0, 'create: added with that name')
    bg = pg.evaluate("() => getComputedStyle([...document.querySelectorAll('.cr-cols__line--wear .cr-colchip > i')].pop()).backgroundColor")
    check(bg == 'rgb(64, 224, 208)', f'create: in its own colour ({bg})')
    box.locator('.cr-colchip button[aria-label="شيل أوف وايت"]').click()
    box.locator('.cr-sw--own').click()
    own.locator('input[type=color]').fill('#b76e79')
    own.locator('.input').fill('  روز   جولد ')
    if OUT:
        own.locator('.input').blur()
        top_at('.cr-cols', 76)
        pg.screenshot(path=f'{OUT}/colors-create.png')
        tag = pg.add_style_tag(content='.cr-top,.cr-nav{position:static!important}')
        box.screenshot(path=f'{OUT}/colors-create-picker.png')
        tag.evaluate('(n) => n.remove()')
    own.locator('.input').press('Enter')
    pg.wait_for_timeout(200)
    check(chips('wear') == ['بينك', 'دهبي', 'تركواز', 'روز جولد'], 'create: or with the name they type')
    no_sideways('create page')
    drafts = pg.evaluate("() => JSON.parse(localStorage.getItem('talla.invites.v1') || '[]')")
    dr = next((x for x in drafts if x.get('n1') == 'ليلى' and not x.get('sid')), None)
    dc = (dr or {}).get('colors') or {}
    check([x['c'] for x in dc.get('wear', [])] == ['#E4649A', '#C8A048', '#40E0D0', '#B76E79'] and [x['c'] for x in dc.get('avoid', [])] == ['#FFFFFF'], 'create: the draft keeps the colours')
    check(dc['wear'][2] == {'c': '#40E0D0', 'n': 'تركواز', 'e': 'Turquoise'} and dc['wear'][3]['n'] == 'روز جولد' and dc['wear'][3]['e'] and not AR.search(dc['wear'][3]['e']), 'create: names in Arabic and English (an English one worked out for a typed Arabic name)')
    if OUT:
        tag = pg.add_style_tag(content='.cr-top,.cr-nav{position:static!important}')
        box.screenshot(path=f'{OUT}/colors-create-full.png')
        tag.evaluate('(n) => n.remove()')
    pg.locator('.cr-mini, .cr-prev button').first.click()
    pg.wait_for_selector('.cr-fullpv iframe', timeout=5000)
    pv = pg.evaluate("() => JSON.parse(localStorage.getItem('talla.preview') || 'null')")
    check(pv and [x['c'] for x in pv['colors']['wear']] == ['#E4649A', '#C8A048', '#40E0D0', '#B76E79'], 'preview: the draft\'s colours go to the preview')
    pp = ctx.new_page()
    pp.goto(f'{B}/i?preview=1#pass', wait_until='domcontentloaded')
    pp.wait_for_selector('.ig-body', timeout=8000)
    pp.wait_for_timeout(400)
    check(pp.locator('.ig-cols .ig-cols__g--wear li').count() == 4 and 'روز جولد' in pp.locator('.ig-cols').inner_text(), 'preview: the guest page shows them')
    pp.close()
    # cleared: nothing kept in the draft
    pg.goto(f"{B}/create?id={dr['id']}&step=3", wait_until='domcontentloaded')
    pg.wait_for_selector('.cr-cols', timeout=8000)
    while pg.locator('.cr-colchip button').count():
        pg.locator('.cr-colchip button').first.click()
        pg.wait_for_timeout(80)
    pg.wait_for_timeout(300)
    dr2 = next(x for x in pg.evaluate("() => JSON.parse(localStorage.getItem('talla.invites.v1') || '[]')") if x['id'] == dr['id'])
    check(not dr2.get('colors') and pg.locator('.cr-cols__picked').count() == 0, 'create: all removed, nothing kept')
    check(not errs, 'no JS errors' + (': ' + '; '.join(errs[:3]) if errs else ''))
    ctx.close()

    # ---- the create page in English
    ce = br.new_context(**PHONE, locale='en-US', timezone_id=TZ)
    pe = ce.new_page()
    pe.on('pageerror', lambda e: errs.append('en: ' + str(e)))
    pe.goto(f'{B}/create?lang=en&occ=wedding&design=velvet&n1=Salma&n2=Adam', wait_until='domcontentloaded')
    pe.wait_for_selector('.cr-steps button', timeout=8000)
    pe.locator('.cr-steps button').nth(3).click()
    pe.wait_for_timeout(500)
    eb = pe.locator('.cr-cols')

    def arabic_left():
        pe.wait_for_timeout(300)
        return ''.join(AR.findall(pe.evaluate("""() => { const el = document.querySelector('.cr-cols'); const bits = [el.innerText];
          el.querySelectorAll('[placeholder],[aria-label],[title]').forEach((n) => bits.push(n.getAttribute('placeholder') || '', n.getAttribute('aria-label') || '', n.getAttribute('title') || ''));
          return bits.join(' '); }""")))

    check('Party colours (optional)' in eb.inner_text() and not arabic_left(), f'English create page: all English ({arabic_left()[:30]})')
    eb.locator('.cr-sw').filter(has_text='Pink').first.click()
    eb.locator('.cr-cols__modes button').nth(1).click()
    eb.locator('.cr-sw').filter(has_text='White').first.click()
    eb.locator('.cr-sw--own').click()
    eb.locator('.cr-cols__own input[type=color]').fill('#000080')
    left = arabic_left()
    check([x.strip() for x in eb.locator('.cr-colchip > span').all_inner_texts()] == ['Pink', 'White'] and 'Dark blue' in eb.inner_text() and not left, f'English create page: picks, chips and a colour of their own in English ({left[:30]})')
    check(eb.locator('.cr-colchip button').first.get_attribute('aria-label') == 'Remove Pink', 'English create page: "Remove Pink"')
    no_sideways('English create page', pe)
    if OUT:
        tag = pe.add_style_tag(content='.cr-top,.cr-nav{position:static!important}')
        eb.screenshot(path=f'{OUT}/colors-create-en.png')
        tag.evaluate('(n) => n.remove()')
    ce.close()
    check(not errs, 'no JS errors (English)' + (': ' + '; '.join(errs[:3]) if errs else ''))
    br.close()

print('\n' + ('ALL OK' if not fails else f'{len(fails)} FAILED\n' + '\n'.join(fails)))
sys.exit(1 if fails else 0)
