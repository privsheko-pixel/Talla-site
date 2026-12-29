"""«جايين من بعيد؟»: places to stay and getting there, for guests from out of town (node source/dev.mjs 8794).
Checks: the server keeps at most 4 named places with a plain web link and a phone of + and digits, caps the text and
drops empty rows, on submit and on save; the guest page shows the card after the venue with the names, notes and buttons
(the link named for what it opens, a call, WhatsApp only for a mobile) and the note on getting there, and nothing when
the hosts left it empty, after the day or in the demo; English invitations are in English; the guest assistant answers
where to stay and how to get there from it (and still answers its own questions, a vegetarian dish is not a hotel and
Qatar is not the train); the create page opens the folded section, adds and removes places (up to 4), fixes a bare
link, flags a broken one and keeps it all in the draft and the preview, in Arabic and English; «مناسبة تانية» carries
it only with «نفس المكان»; and no sideways scroll on a phone.
python3 source/tests/stay_info.py [BASE_URL] [OUT_DIR for screenshots]"""
import json
import re
import sys
import urllib.request
from playwright.sync_api import sync_playwright

B = (sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:8794').rstrip('/')
OUT = sys.argv[2] if len(sys.argv) > 2 else ''
PNG = 'data:image/png;base64,' + 'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAAABJRU5ErkJggg=='
AR = re.compile(r'[\u0600-\u06FF]')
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


def make(extra, live=True):
    inv = {'occ': 'wedding', 'n1': 'سلمى', 'n2': 'آدم', 'design': 'velvet', 'opener': 'seal', 'date': '2027-05-13', 'time': '20:00',
           'venue': 'فندق الشيراتون', 'address': 'الغردقة', 'album': True, 'lang': 'ar'}
    inv.update(extra)
    st, r = api('submit', {'inv': inv, 'pay': {'method': 'instapay', 'payer': 'test', 'amount': 100, 'cur': 'EGP'}, 'proof': PNG})
    if st != 200:
        raise SystemExit(f'submit failed: {st} {r}')
    if live:
        raw = json.loads(redis('GET', 't:inv:' + r['id']))
        raw['st'] = 'live'
        redis('SET', 't:inv:' + r['id'], json.dumps(raw))
    return r['id'], r['key']


def stored(sid):
    return json.loads(redis('GET', 't:inv:' + sid))['data']


def shot(el, name):
    if OUT:
        el.screenshot(path=f'{OUT}/{name}.png')


# ---------------------------------------------------------------- the server
MESSY = [
    {'name': '  فندق   الصفوة  ', 'note': 'ن' * 300, 'link': 'javascript:alert(1)', 'phone': '٠١٠-١٢٣٤-٥٦٧٨'},
    {'name': '', 'note': 'من غير اسم', 'link': 'https://a.com', 'phone': '01112345678'},
    {'name': '   ', 'note': '', 'link': '', 'phone': ''},
    {'name': 'ب' * 200, 'link': 'https://x.com/"><script>alert(1)</script>', 'phone': 'call me'},
    {'name': 'شاليهات', 'link': 'data:text/html;base64,PHNjcmlwdD4=', 'phone': '+20 010 1234 5678'},
    {'name': 'منتجع', 'link': 'https://maps.app.goo.gl/abc', 'phone': '(+966) 50-123-4567'},
    {'name': 'خامس', 'link': 'https://five.com', 'phone': '19555'},
    'not a place', None, 42]
sid0, key0 = make({'stay': MESSY, 'ride': '  الأوتوبيس   من التحرير\r\n\r\n\r\n\r\nالساعة ٤  ' + 'و' * 700}, live=False)
d0 = stored(sid0)
s0 = d0.get('stay') or []
check(len(s0) == 4, f'server keeps 4 places at most, named ones only ({len(s0)})')
check([x['name'] for x in s0][0] == 'فندق الصفوة' and len(s0[1]['name']) == 80 and s0[2]['name'] == 'شاليهات' and s0[3]['name'] == 'منتجع', 'names trimmed and capped at 80; rows without a name dropped')
check(len(s0[0]['note']) == 160, 'a long note is capped at 160')
check(s0[0]['link'] == '' and s0[1]['link'] == '' and s0[2]['link'] == '', 'javascript:, data: and links with markup are dropped')
check(s0[3]['link'] == 'https://maps.app.goo.gl/abc', 'a plain https link is kept')
check(s0[0]['phone'] == '01012345678' and s0[1]['phone'] == '' and s0[2]['phone'] == '+201012345678' and s0[3]['phone'] == '+966501234567', 'phones: Arabic digits read, only + and digits kept, letters dropped, +20 010 is +20 10')
check(set(s0[0].keys()) == {'name', 'note', 'link', 'phone'}, 'a place keeps only name, note, link and phone')
ride0 = d0.get('ride') or ''
check(ride0.startswith('الأوتوبيس من التحرير\n\nالساعة ٤') and len(ride0) == 500 and '\r' not in ride0, 'the transport note: spaces and blank lines tidied, capped at 500')
st, _ = api('save', {'id': sid0, 'key': key0, 'inv': {**d0, 'stay': [{'name': 'فندق', 'link': 'vbscript:x', 'phone': '12'}] * 6, 'ride': 42}})
d1 = stored(sid0)
check(st == 200 and d1['stay'] == [{'name': 'فندق', 'note': '', 'link': '', 'phone': ''}] * 4 and d1['ride'] == '', 'save cleans the same way (bad link, short number, not text)')

# ---------------------------------------------------------------- invitations for the guest page
STAY = [
    {'name': 'فندق النخيل', 'note': '١٠ دقايق من القاعة، قولوا إنكم من فرح سلمى وآدم', 'link': 'https://www.booking.com/hotel/eg/nakheel.html', 'phone': '01012345678'},
    {'name': 'شاليهات البحر', 'note': 'للعائلات، فيها مطبخ', 'link': 'https://maps.app.goo.gl/abc123', 'phone': '0653440000'},
    {'name': 'شقق فندقية', 'note': '', 'link': '', 'phone': '+966 50 123 4567'},
    {'name': 'استراحة الكورنيش', 'note': 'الحجز بالتليفون بس', 'link': 'https://instagram.com/rest', 'phone': ''}]
RIDE = 'الأوتوبيس بيتحرك من قدام نادي الشمس الساعة ٤ العصر.\nأقرب محطة قطر: الغردقة.'
FAQ = [{'q': 'فيه أكل نباتي؟', 'a': 'أيوه، فيه أطباق نباتي.'}, {'q': 'فيه مكان للعربيات؟', 'a': 'أيوه، فيه جراج قدام القاعة.'}]
sid_ar, _ = make({'stay': STAY, 'ride': RIDE, 'faq': FAQ, 'contact': '01099999999'})
sid_en, _ = make({'lang': 'en', 'n1': 'Salma', 'n2': 'Adam', 'design': 'nile', 'occ': 'engage', 'venue': 'Sheraton Hotel', 'address': 'Hurghada', 'faq': [],
                  'stay': [{'name': 'Palm Hotel', 'note': '10 minutes away, mention Salma & Adam', 'link': 'https://www.airbnb.com/rooms/1', 'phone': '+201012345678'}],
                  'ride': 'A shuttle leaves Tahrir Square at 4 pm.\nFree parking at the hotel.'})
sid_none, _ = make({'stay': [{'name': ' ', 'note': '', 'link': '', 'phone': ''}], 'ride': '   ', 'faq': FAQ})
sid_past, _ = make({'date': '2025-01-10', 'stay': STAY, 'ride': RIDE})
sid_next, key_next = make({'occ': 'katb', 'stay': STAY[:2] + [{'name': '', 'note': '', 'link': '', 'phone': ''}], 'ride': RIDE, 'dress': 'سواريه', 'map': 'https://maps.app.goo.gl/venue'})

with sync_playwright() as p:
    br = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    PHONE = dict(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
    ctx = br.new_context(**PHONE, locale='ar-EG')
    ctx.route('https://maps.google.com/**', lambda route: route.fulfill(status=200, body=''))
    errs = []
    pg = ctx.new_page()
    pg.on('pageerror', lambda e: errs.append(str(e)))

    def guest(sid, q=''):
        pg.goto(f'{B}/i/{sid}{q}#pass', wait_until='domcontentloaded')
        pg.wait_for_selector('.ig-body', timeout=8000)
        pg.wait_for_timeout(500)
        return pg.locator('#stay')

    def ask(text):
        f = pg.locator('.ig-faq form.ig-ask')
        f.locator('input').fill(text)
        f.locator('button').click()
        pg.wait_for_timeout(150)
        b = pg.locator('.ig-faq .ig-bubble').last
        return b.inner_text() if b.count() else ''

    def no_sideways(what):
        sw = pg.evaluate('document.scrollingElement.scrollWidth')
        check(sw <= 391, f'{what}: no sideways scroll ({sw})')

    def top_at(sel, gap):
        # the page scrolls smoothly (and #pass jumps there first): wait, then put the element near the top at once
        pg.wait_for_timeout(1200)
        pg.evaluate("([s, g]) => window.scrollTo({ top: document.querySelector(s).getBoundingClientRect().top + window.scrollY - g, behavior: 'instant' })", [sel, gap])
        pg.wait_for_timeout(300)

    def bare_shot(page, el, name):
        # an element shot without the create page's fixed header and bottom bar across it
        if OUT:
            tag = page.add_style_tag(content='.cr-top,.cr-nav{position:static!important}')
            el.screenshot(path=f'{OUT}/{name}.png')
            tag.evaluate('(n) => n.remove()')

    # ---- Arabic guest page
    card = guest(sid_ar)
    check(card.count() == 1, 'guest page shows «جايين من بعيد؟»')
    check(card.locator('h3').inner_text().strip() == 'جايين من بعيد؟', 'the card is titled «جايين من بعيد؟»')
    check(pg.evaluate("() => { const s = document.getElementById('stay').previousElementSibling; return !!(s && s.querySelector('.ig-venue')); }"), 'the card comes right after the venue and directions')
    txt = card.inner_text()
    check('أماكن للإقامة' in txt and 'المواصلات' in txt, 'places to stay, then getting there')
    items = card.locator('.ig-far__list li')
    check(items.count() == 4, f'four places ({items.count()})')
    check([items.nth(i).locator('.ig-far__n').inner_text() for i in range(4)] == [x['name'] for x in STAY], 'the places in the hosts\' order, by name')
    check(items.nth(0).locator('.ig-far__note').inner_text() == STAY[0]['note'] and items.nth(2).locator('.ig-far__note').count() == 0, 'the notes, and none where there is no note')
    a0 = items.nth(0).locator('a')
    check([a0.nth(i).inner_text().strip() for i in range(a0.count())] == ['احجز', 'اتصل', 'واتساب'], 'booking site, mobile: «احجز», «اتصل», «واتساب»')
    check(a0.nth(0).get_attribute('href') == STAY[0]['link'] and a0.nth(0).get_attribute('target') == '_blank' and 'noopener' in (a0.nth(0).get_attribute('rel') or ''), 'the booking link opens in a new tab')
    check(a0.nth(1).get_attribute('href') == 'tel:01012345678' and a0.nth(2).get_attribute('href') == 'https://wa.me/201012345678', 'tel: and wa.me built from the Egyptian mobile')
    a1 = items.nth(1).locator('a')
    check([a1.nth(i).inner_text().strip() for i in range(a1.count())] == ['الخريطة', 'اتصل'] and a1.nth(1).get_attribute('href') == 'tel:0653440000', 'a map link reads «الخريطة»; a landline gets a call, no WhatsApp')
    a2 = items.nth(2).locator('a')
    check([a2.nth(i).inner_text().strip() for i in range(a2.count())] == ['اتصل', 'واتساب'] and a2.nth(1).get_attribute('href') == 'https://wa.me/966501234567', 'no link: call and WhatsApp for a Saudi mobile with its code')
    a3 = items.nth(3).locator('a')
    check(a3.count() == 1 and a3.first.inner_text().strip() == 'شوف المكان', 'any other link reads «شوف المكان», and no number means no call')
    rt = card.locator('.ig-far__txt').inner_text()
    check(rt.split('\n') == RIDE.split('\n'), 'the transport note keeps its lines')
    no_sideways('Arabic guest page')
    if OUT:
        top_at('#stay', 12)
        pg.screenshot(path=f'{OUT}/far-guest-ar.png')
        shot(card, 'far-card-ar')

    # ---- the assistant
    t = ask('فين نبات؟')
    check('أصحاب الدعوة مرشّحين الأماكن دي للإقامة:' in t and all(x['name'] in t for x in STAY) and STAY[0]['note'] in t and 'المواصلات:' not in t, '«فين نبات؟» lists the places with their notes')
    if OUT:
        shot(pg.locator('.ig-faq'), 'far-assistant-ar')
    see = pg.locator('.ig-faq .ig-bubble a', has_text='شوف الأرقام واللينكات')
    check(see.count() == 1, 'the answer points to the numbers and links')
    t = ask('فيه فنادق قريبة؟')
    check('فندق النخيل' in t, '«فيه فنادق قريبة؟» lists the places')
    t = ask('فيه أوتوبيس؟')
    check(t.startswith('المواصلات:') and 'نادي الشمس' in t and 'فندق النخيل' not in t, '«فيه أوتوبيس؟» gives the transport note')
    t = ask('هنروح بالقطر ولا الطيارة؟')
    check('المواصلات:' in t, 'the train and the plane are about getting there')
    t = ask('فيه أكل نباتي؟')
    check('أطباق نباتي' in t and 'فندق' not in t, 'a vegetarian dish is not a hotel: the hosts\' own answer')
    t = ask('فيه باركينج؟')
    check('جراج قدام القاعة' in t, 'parking: the hosts\' own answer still wins')
    t = ask('احنا جايين من قطر، فيه فنادق؟')
    check('فندق النخيل' in t and 'المواصلات:' not in t, 'Qatar is not the train')
    t = ask('الموسيقى حلوة؟')
    check('السؤال ده مالوش رد جاهز.' in t, 'anything else: no ready answer, as before')

    # ---- nothing to show: empty, after the day, the demo
    card = guest(sid_none)
    check(card.count() == 0, 'no card when the hosts left it empty')
    check('مرشّحين' not in ask('فين نبات؟'), 'and the assistant has no hotel answer')
    card = guest(sid_past)
    check(card.count() == 0, 'no card after the day')
    pg.goto(f'{B}/i?demo=velvet&occ=wedding#pass', wait_until='domcontentloaded')
    pg.wait_for_selector('.ig-body', timeout=8000)
    pg.wait_for_timeout(400)
    check(pg.locator('#stay').count() == 0, 'the demo shows no card')

    # ---- English invitation
    card = guest(sid_en)
    txt = card.inner_text()
    check(card.locator('h3').inner_text().strip() == 'Coming from out of town?' and 'Places to stay' in txt and 'Getting there' in txt, 'English: title and headings in English')
    a = card.locator('.ig-far__list li a')
    check([a.nth(i).inner_text().strip() for i in range(a.count())] == ['Book', 'Call', 'WhatsApp'] and a.nth(2).get_attribute('href') == 'https://wa.me/201012345678', 'English: Book, Call, WhatsApp')
    check(not AR.search(txt), 'English: no Arabic in the card')
    no_sideways('English guest page')
    if OUT:
        top_at('#stay', 12)
        pg.screenshot(path=f'{OUT}/far-guest-en.png')
        shot(card, 'far-card-en')
    check(pg.locator('.ig-faq').count() == 1, 'English: the assistant is there for the travel info even with no questions of its own')
    t = ask('Any hotels nearby?')
    check(t.startswith('The hosts suggest these places to stay:') and 'Palm Hotel' in t, 'English: a hotel question lists the places')
    t = ask('Is there a shuttle?')
    check(t.startswith('Getting there:') and 'Tahrir Square' in t, 'English: a shuttle question gives the transport note')
    t = ask('How do we get there?')
    check(t.startswith('Getting there:'), 'English: "how do we get there" too')
    t = ask('Is there parking?')
    check('Free parking at the hotel' in t, 'English: parking, from the transport note when no answer has it')
    if OUT:
        shot(pg.locator('.ig-faq'), 'far-assistant-en')

    # ---- create page: fold, add, remove, fix, flag, keep
    pg.goto(f'{B}/create?occ=wedding&design=velvet&n1=سلمى&n2=آدم', wait_until='domcontentloaded')
    pg.wait_for_selector('.cr-steps button', timeout=8000)
    pg.locator('.cr-steps button').nth(3).click()
    pg.wait_for_timeout(500)
    op = pg.locator('.cr-far__open')
    check(op.count() == 1 and pg.locator('.cr-far').count() == 0 and 'جايين من بعيد؟ أماكن الإقامة والمواصلات (اختياري)' in op.inner_text(), 'create: the section is one folded line until opened')
    check(pg.evaluate("() => { const o = document.querySelector('.cr-far__open'); const m = [...document.querySelectorAll('.cr-fields .field')].find((x) => x.textContent.includes('لينك الخريطة')); return !!m && m.nextElementSibling === o; }"), 'create: it sits right after the venue, address and map link')
    if OUT:
        top_at('.cr-far__open', 300)
        pg.screenshot(path=f'{OUT}/far-create-folded.png')
    op.click()
    far = pg.locator('.cr-far')
    rows = far.locator('.cr-far__i')
    check(far.count() == 1 and rows.count() == 1, 'create: opening it shows one place to fill')

    def fill_row(i, name, note, link, phone):
        r = rows.nth(i)
        r.locator('input').nth(0).fill(name)
        r.locator('input').nth(1).fill(note)
        r.locator('input').nth(2).fill(link)
        r.locator('input').nth(2).blur()
        r.locator('input').nth(3).fill(phone)

    fill_row(0, 'فندق النخيل', 'قولوا إنكم من فرح سلمى وآدم', 'booking.com/hotel/eg/nakheel', '01012345678')
    pg.wait_for_timeout(150)
    check(rows.nth(0).locator('input').nth(2).input_value() == 'https://booking.com/hotel/eg/nakheel', 'create: a link typed without https:// is fixed')
    add = far.locator('button', has_text='ضيف مكان')
    for i, x in enumerate([('شاليهات البحر', 'للعائلات', 'https://maps.app.goo.gl/abc', '0653440000'), ('شقق فندقية', '', 'not a link', '0501234567'), ('مؤقت', 'هيتشال', '', '')], start=1):
        add.click()
        fill_row(i, *x)
    pg.wait_for_timeout(150)
    check(rows.count() == 4 and far.locator('button', has_text='ضيف مكان').count() == 0 and 'أربع أماكن كفاية' in far.inner_text(), 'create: four places, then no more')
    check(rows.nth(2).locator('.cr-far__err').inner_text() == 'اكتبوا اللينك كامل، بيبدأ بـ https://', 'create: a broken link is flagged')
    rows.nth(2).locator('input').nth(2).fill('')
    check('موبايل من الخليج؟' in rows.nth(2).inner_text(), 'create: a Gulf mobile without its code gets a WhatsApp tip')
    rows.nth(2).locator('input').nth(3).fill('+966501234567')
    rows.nth(3).locator('.cr-x').click()
    pg.wait_for_timeout(150)
    check(rows.count() == 3 and far.locator('button', has_text='ضيف مكان').count() == 1, 'create: a place is removed, and another can be added again')
    add.click()
    rows.nth(3).locator('input').nth(1).fill('ملاحظة من غير اسم')
    check(rows.nth(3).locator('.cr-far__err').inner_text() == 'اكتبوا اسم المكان عشان يظهر للضيوف.', 'create: a place with no name says so')
    rows.nth(3).locator('.cr-x').click()
    far.locator('textarea').fill('الأوتوبيس من التحرير الساعة ٤\nوفيه باركينج')
    pg.wait_for_timeout(400)
    no_sideways('create page')
    if OUT:
        bare_shot(pg, far, 'far-create')
        top_at('.cr-far', 84)
        pg.screenshot(path=f'{OUT}/far-create-page.png')
    drafts = pg.evaluate("() => JSON.parse(localStorage.getItem('talla.invites.v1') || '[]')")
    dr = next((x for x in drafts if x.get('n1') == 'سلمى' and not x.get('sid')), None)
    check(dr is not None and [x['name'] for x in dr.get('stay', [])] == ['فندق النخيل', 'شاليهات البحر', 'شقق فندقية'] and dr['stay'][2]['phone'] == '+966501234567' and dr.get('ride') == 'الأوتوبيس من التحرير الساعة ٤\nوفيه باركينج', 'create: the draft keeps the places and the transport note')
    # opened again later: the section is open with what was typed
    pg.goto(f"{B}/create?id={dr['id']}&step=3", wait_until='domcontentloaded')
    pg.wait_for_selector('.cr-far', timeout=8000)
    check(pg.locator('.cr-far .cr-far__i').count() == 3 and pg.locator('.cr-far__i input').nth(0).input_value() == 'فندق النخيل' and pg.locator('.cr-far textarea').input_value().startswith('الأوتوبيس'), 'create: reopened, the section shows what was typed')
    # the preview is the guest page with the draft
    pg.locator('.cr-mini, .cr-prev button').first.click()
    pg.wait_for_selector('.cr-fullpv iframe', timeout=5000)
    pv = pg.evaluate("() => JSON.parse(localStorage.getItem('talla.preview') || 'null')")
    check(pv and [x['name'] for x in pv['stay']] == ['فندق النخيل', 'شاليهات البحر', 'شقق فندقية'] and pv['stay'][0]['link'] == 'https://booking.com/hotel/eg/nakheel' and pv['ride'].startswith('الأوتوبيس'), 'preview: the draft\'s places and note go to the preview')
    pp = ctx.new_page()
    pp.goto(f'{B}/i?preview=1#pass', wait_until='domcontentloaded')
    pp.wait_for_selector('#stay', timeout=8000)
    check(pp.locator('#stay .ig-far__list li').count() == 3 and 'الأوتوبيس من التحرير' in pp.locator('#stay').inner_text(), 'preview: the guest page shows the card')
    pp.close()

    # ---- «مناسبة تانية»: only with «نفس المكان»
    pg.goto(f'{B}/dashboard#k={sid_next}.{key_next}', wait_until='domcontentloaded')
    pg.wait_for_selector('.db-head', timeout=8000)
    pg.wait_for_timeout(1200)
    src = next(x for x in pg.evaluate("() => JSON.parse(localStorage.getItem('talla.invites.v1') || '[]')") if x.get('sid') == sid_next)

    def next_draft(place):
        pg.goto(f"{B}/dashboard?id={src['id']}", wait_until='domcontentloaded')
        pg.wait_for_selector('.db-head', timeout=8000)
        pg.wait_for_timeout(600)
        pg.locator('.db-head button', has_text='مناسبة تانية').click()
        box = pg.locator('.modal .nx')
        box.wait_for()
        box.locator('.nx-occ button', has_text='حنّة').click()
        po = box.locator('label.nx-opt', has_text='نفس المكان')
        tags = po.inner_text()
        if place:
            po.locator('input').check()
        before = {x['id'] for x in pg.evaluate("() => JSON.parse(localStorage.getItem('talla.invites.v1') || '[]')")}
        box.locator('button.nx-go').click()
        pg.wait_for_url('**/create?id=*&step=1', timeout=8000)
        allv = pg.evaluate("() => JSON.parse(localStorage.getItem('talla.invites.v1') || '[]')")
        return tags, next(x for x in allv if x['id'] not in before)

    tags, nd = next_draft(False)
    check('أماكن الإقامة' in tags and 'المواصلات' in tags, '«نفس المكان» lists the places to stay and getting there')
    check(nd.get('stay') == [] and nd.get('ride') == '', 'not ticked: the new draft starts without them')
    tags, nd = next_draft(True)
    check(nd.get('stay') == STAY[:2] and nd.get('ride') == RIDE and nd.get('venue') == 'فندق الشيراتون', 'ticked: the same places (no empty rows) and the same note, with the venue')
    still = next(x for x in pg.evaluate("() => JSON.parse(localStorage.getItem('talla.invites.v1') || '[]')") if x['id'] == src['id'])
    check(still.get('stay') == src.get('stay') and still.get('ride') == RIDE, 'the first invitation keeps its own')
    pg.goto(f"{B}/create?id={nd['id']}&step=3", wait_until='domcontentloaded')
    pg.wait_for_selector('.cr-far', timeout=8000)
    check(pg.locator('.cr-far .cr-far__i').count() == 2, 'the new draft opens with the places filled in')
    check(not errs, 'no JS errors' + (': ' + '; '.join(errs[:3]) if errs else ''))
    ctx.close()

    # ---- the create page in English
    ce = br.new_context(**PHONE, locale='en-US')
    pe = ce.new_page()
    pe.on('pageerror', lambda e: errs.append('en: ' + str(e)))
    pe.goto(f'{B}/create?lang=en&occ=wedding&design=velvet&n1=Salma&n2=Adam', wait_until='domcontentloaded')
    pe.wait_for_selector('.cr-steps button', timeout=8000)
    pe.locator('.cr-steps button').nth(3).click()
    pe.wait_for_timeout(500)
    op = pe.locator('.cr-far__open')
    check('Coming from out of town? Places to stay and getting there (optional)' in op.inner_text(), 'English create page: the folded line')
    op.click()
    ins = pe.locator('.cr-far .cr-far__i input')

    def arabic_left():
        pe.wait_for_timeout(300)
        return ''.join(AR.findall(pe.evaluate("""() => { const el = document.querySelector('.cr-far'); const bits = [el.innerText];
          el.querySelectorAll('[placeholder],[aria-label],[title]').forEach((n) => bits.push(n.getAttribute('placeholder') || '', n.getAttribute('aria-label') || '', n.getAttribute('title') || ''));
          return bits.join(' '); }""")))

    left = arabic_left()
    check(not left, f'English create page: the empty section is all English ({left[:30]})')
    ins.nth(3).fill('0501234567')
    left = arabic_left()
    check('name so guests' in pe.locator('.cr-far__err').inner_text() and not left, f'English create page: the missing name, in English ({left[:30]})')
    ins.nth(0).fill('Palm Hotel')
    ins.nth(2).fill('javascript:alert(1)')
    left = arabic_left()
    check('full link' in pe.locator('.cr-far__err').inner_text() and not left, f'English create page: the broken link, in English ({left[:30]})')
    ins.nth(2).fill('https://www.booking.com/hotel/eg/palm.html')
    left = arabic_left()
    check('Gulf mobile' in pe.locator('.cr-far__i').inner_text() and not left, f'English create page: the WhatsApp tip, in English ({left[:30]})')
    ins.nth(3).fill('+966501234567')
    ins.nth(1).fill('10 minutes away, mention Salma & Adam')
    pe.locator('.cr-far textarea').fill('A shuttle leaves Tahrir Square at 4 pm.')
    if OUT:
        bare_shot(pe, pe.locator('.cr-far'), 'far-create-en')
    ce.close()
    check(not errs, 'no JS errors (English)' + (': ' + '; '.join(errs[:3]) if errs else ''))
    br.close()

print('\n' + ('ALL OK' if not fails else f'{len(fails)} FAILED\n' + '\n'.join(fails)))
sys.exit(1 if fails else 0)
