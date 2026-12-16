"""Questions the hosts ask their guests in the RSVP (need the bus? what will you eat?), end to end on the local server
(node source/dev.mjs 8790).
Server: questions and choices are tidied and capped, only real choices to real questions are kept, declining clears them.
Guest page: the questions follow «جاي» and «يمكن» but not «مش هقدر», answers are saved and shown, a guest who replied
before the questions existed is asked, #rsvp opens straight on them, a reworded choice is asked again, English.
Dashboard: people per choice and who they are, written answers, copying names, the WhatsApp question for whoever hasn't
answered (Egyptian and Gulf) and its mark, the guest list, the Excel sheet, the report, and the suggestion when there are none.
Create page: ready questions in the invitation's own dialect, your own question, choices or a written answer, at most 4,
and the preview. No sideways scrolling on a phone.
python3 source/tests/guest_asks.py [screenshot_dir]"""
import json
import sys
import urllib.error
import urllib.request
from urllib.parse import unquote
from playwright.sync_api import sync_playwright

B = 'http://127.0.0.1:8790'
OUT = sys.argv[1] if len(sys.argv) > 1 else ''
PNG = 'data:image/png;base64,' + 'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=='
fails = []


def check(ok, what, extra=''):
    print(('ok   ' if ok else 'FAIL ') + what, '' if ok else extra, flush=True)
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


BUS = {'id': 'a1', 'q': 'محتاجين أوتوبيس للقاعة؟', 'o': ['أيوه', 'لأ، هنيجي لوحدنا']}
FOOD = {'id': 'a2', 'q': 'تحبوا تاكلوا إيه؟', 'o': ['لحمة', 'فراخ', 'نباتي']}
ALLERGY = {'id': 'a3', 'q': 'فيه حساسية من أكل معيّن؟', 'o': []}
GUESTS = [{'id': 'g1', 'name': 'خالتو منى', 'phone': '01012345678'}, {'id': 'g2', 'name': 'عمرو', 'phone': '01112345678', 'max': 4}, {'id': 'g3', 'name': 'دينا', 'phone': '01212345678'},
          {'id': 'g4', 'name': 'كريم', 'phone': ''}, {'id': 'g5', 'name': 'سارة', 'phone': '01512345678'}]


def make(asks, guests=GUESTS, **extra):
    inv = {'occ': 'wedding', 'n1': 'سلمى', 'n2': 'آدم', 'design': 'salsal', 'opener': 'seal', 'date': '2027-05-13', 'time': '20:00', 'venue': 'قاعة النيل', 'address': 'المعادي', 'album': True, 'lang': 'ar', 'asks': asks}
    inv.update(extra)
    st, r = api('submit', {'inv': inv, 'pay': {'method': 'instapay', 'payer': 'test', 'amount': 100, 'cur': 'EGP'}, 'proof': PNG})
    raw = json.loads(redis('GET', 't:inv:' + r['id']))
    raw['st'] = 'live'
    redis('SET', 't:inv:' + r['id'], json.dumps(raw))
    api('save', {'id': r['id'], 'key': r['key'], 'guests': guests})
    return r['id'], r['key']


def stored(sid):
    return json.loads(redis('GET', 't:inv:' + sid))['data'].get('asks')


def reply(sid, gid):
    return json.loads(redis('HGET', 't:rsvp:' + sid, gid) or '{}')


def rsvp(sid, gid, s, c=1, a=None, name=''):
    return api('rsvp', {'id': sid, 'gid': gid, 'name': name, 's': s, 'c': c, 'a': a})


# ---------------------------------------------------------------- the server
messy, _ = make([BUS, {'id': 'BAD!', 'q': 'x', 'o': []}, {'id': 'a1', 'q': 'نفس الرقم', 'o': []}, {'id': 'a5', 'q': '   ', 'o': ['1']},
                 {'id': 'a6', 'q': 'س' * 300, 'o': ['واحد', ' واحد ', '', 'اتنين', '3', '4', '5', '6', '7', {'x': 1}]}, ALLERGY, FOOD, {'id': 'a9', 'q': 'خامس', 'o': []}])
k = stored(messy)
check([a['id'] for a in k] == ['a1', 'a6', 'a3', 'a2'], 'unfinished, repeated and extra questions are dropped, four at most', k)
check(len(k[1]['q']) == 120 and k[1]['o'] == ['واحد', 'اتنين', '3', '4', '5', '6'], 'a long question is cut, choices are unique and six at most', k[1])
plain, _ = make('nonsense')
check(stored(plain) == [], 'anything that is not a list of questions becomes none')

sid, key = make([BUS, FOOD, ALLERGY])
rsvp(sid, 'g1', 'yes', 3, {'a1': 'أيوه', 'a2': 'حمام محشي', 'a3': '  فول   سوداني ', 'zz': 'x', '__proto__': 'x'})
r = reply(sid, 'g1')
check(r.get('a') == {'a1': 'أيوه', 'a3': 'فول سوداني'}, 'only real choices to real questions are kept, and written answers are tidied', r)
rsvp(sid, 'g1', 'no', 0, {'a1': 'أيوه'})
check('a' not in reply(sid, 'g1'), 'declining clears the answers')
rsvp(sid, 'g1', 'yes', 3, {'a1': 'أيوه', 'a2': 'لحمة', 'a3': 'فول سوداني'})
rsvp(sid, 'g3', 'yes', 2)                              # replied before the questions were there
rsvp(sid, '', 'yes', 2, {'a1': 'أيوه', 'a2': 'فراخ'}, 'طنط هالة')     # from the public link
rsvp(sid, 'g5', 'maybe', 0, {'a1': 'أيوه'})
api('save', {'id': sid, 'key': key, 'guests': [dict(g, askAt=1764000000000 if g['id'] == 'g5' else 0) for g in GUESTS]})
h = api('host', q=f'&id={sid}&key={key}')[1]
check({g['id']: g['askAt'] for g in h['guests']}['g5'] == 1764000000000, 'who was asked is kept per guest')
check(h['rsvps']['g1']['a']['a2'] == 'لحمة' and h['data']['asks'][0]['q'] == BUS['q'], 'the hosts get the answers with the replies')


with sync_playwright() as p:
    br = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    ctx = br.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ar-EG', timezone_id='Africa/Cairo', accept_downloads=True)
    ctx.grant_permissions(['clipboard-read', 'clipboard-write'], origin=B)
    errs, wa = [], []
    ctx.route('https://wa.me/**', lambda route: (wa.append(unquote(route.request.url)), route.fulfill(status=200, body='wa')))
    ctx.route('https://maps.google.com/**', lambda route: route.fulfill(status=200, body=''))
    ctx.on('page', lambda g: g.on('pageerror', lambda e: errs.append(f'{g.url} {e}')))
    pg = ctx.new_page()

    def go(url, wait=1500, page=None):
        g = page or pg
        g.goto('about:blank')
        g.goto(B + url, wait_until='domcontentloaded')
        g.wait_for_timeout(wait)

    def wide(g):
        return g.evaluate('document.documentElement.scrollWidth - document.documentElement.clientWidth')

    def shot(loc, name):
        if OUT:
            loc.scroll_into_view_if_needed()
            loc.page.wait_for_timeout(250)
            loc.screenshot(path=f'{OUT}/{name}.png')

    # ------------------------------------------------------------ the guest
    go(f'/i/{sid}?g=g2#rsvp')
    form = pg.locator('#rsvp')
    check(form.count() == 1 and form.locator('.ig-hask').count() == 2 and form.locator('.ig-hask__w').count() == 1, 'the three questions come with the RSVP')
    top = form.bounding_box()['y']
    check(-20 < top < 300, 'the #rsvp link lands on the form', top)
    form.locator('.ig-opt', has_text='مش هقدر').click()
    check(form.locator('.ig-hask').count() == 0, 'someone who cannot come is not asked')
    form.locator('.ig-opt', has_text='جاي').click()
    bus = form.locator('.ig-hask').nth(0)
    bus.locator('button', has_text='أيوه').click()
    check(bus.locator('button', has_text='أيوه').get_attribute('aria-pressed') == 'true', 'a choice is picked')
    bus.locator('button', has_text='أيوه').click()
    check(bus.locator('.on').count() == 0, 'tapping it again takes it back')
    bus.locator('button', has_text='أيوه').click()
    form.locator('.ig-hask').nth(1).locator('button', has_text='فراخ').click()
    form.locator('button[aria-label="أكتر"]').click()
    check(wide(pg) <= 0, 'guest form: no sideways scrolling', wide(pg))
    shot(form, 'asks-guest-form')
    form.locator('button[type=submit]').click()
    pg.wait_for_timeout(900)
    done = pg.locator('#rsvp-done')
    txt = done.inner_text()
    check('محتاجين أوتوبيس للقاعة؟ أيوه' in txt and 'تحبوا تاكلوا إيه؟ فراخ' in txt, 'the saved reply shows the answers', txt)
    check('فاضل سؤال من أصحاب الدعوة' in txt, 'and that one question is left', txt)
    check(reply(sid, 'g2').get('a') == {'a1': 'أيوه', 'a2': 'فراخ'} and reply(sid, 'g2')['c'] == 2, 'the server has them', reply(sid, 'g2'))
    shot(done, 'asks-guest-saved')
    done.locator('button', has_text='جاوب دلوقتي').click()
    pg.wait_for_timeout(200)
    check(pg.locator('#rsvp .ig-hask').nth(1).locator('.on').inner_text() == 'فراخ', 'answering the rest starts from what was already answered')
    pg.locator('#rsvp .ig-hask__w input').fill('لبن')
    pg.locator('#rsvp button[type=submit]').click()
    pg.wait_for_timeout(900)
    check(reply(sid, 'g2')['a'].get('a3') == 'لبن' and 'فاضل' not in pg.locator('#rsvp-done').inner_text(), 'and nothing is left after that')
    go(f'/i/{sid}?g=g2#rsvp')
    check(pg.locator('#rsvp').count() == 0 and pg.locator('#rsvp-done').count() == 1, 'with nothing left to answer, #rsvp shows the saved reply')

    # replied before the questions were there
    go(f'/i/{sid}?g=g3#pass')
    check('فاضل أسئلة من أصحاب الدعوة' in pg.locator('#rsvp-done').inner_text(), 'a guest who replied earlier is told there are questions')
    go(f'/i/{sid}?g=g3#rsvp')
    check(pg.locator('#rsvp .ig-opt.on').inner_text().startswith('جاي') and pg.locator('#rsvp .ig-step b').inner_text() == '٢', 'their link opens on the form, with the reply they gave', pg.locator('#rsvp').inner_text()[:80] if pg.locator('#rsvp').count() else 'no form')

    # a choice reworded later is asked again, and the old answer still counts for the hosts
    api('save', {'id': sid, 'key': key, 'inv': {**json.loads(redis('GET', 't:inv:' + sid))['data'], 'asks': [BUS, dict(FOOD, o=['لحمة مشوية', 'فراخ', 'نباتي']), ALLERGY]}})
    go(f'/i/{sid}?g=g1#rsvp')
    check(pg.locator('#rsvp .ig-hask').nth(1).locator('.on').count() == 0 and pg.locator('#rsvp .ig-hask').nth(0).locator('.on').count() == 1, 'a reworded choice is asked again, the others stay answered')

    # the public link, on another phone
    c2 = br.new_context(viewport={'width': 320, 'height': 640}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ar-EG')
    c2.route('https://maps.google.com/**', lambda route: route.fulfill(status=200, body=''))
    p2 = c2.new_page()
    p2.on('pageerror', lambda e: errs.append(str(e)))
    go(f'/i/{sid}#rsvp', page=p2)
    p2.locator('#rsvp input').first.fill('عم صلاح')
    p2.locator('#rsvp .ig-hask').nth(0).locator('button').nth(1).click()
    check(wide(p2) <= 0, 'no sideways scrolling on a 320px phone', wide(p2))
    p2.locator('#rsvp button[type=submit]').click()
    p2.wait_for_timeout(900)
    pub = [json.loads(v) for v in (redis('HGETALL', 't:rsvp:' + sid) or [])[1::2]]
    check(any(x['n'] == 'عم صلاح' and x.get('a') == {'a1': 'لأ، هنيجي لوحدنا'} for x in pub), 'the public link answers too')

    # English
    en, en_key = make([{'id': 'a1', 'q': 'Do you need a seat on the bus?', 'o': ['Yes', "No, we'll drive"]}], lang='en', n1='Salma', n2='Adam')
    go(f'/i/{en}?g=g1#rsvp', page=p2)
    check('Do you need a seat on the bus?' in p2.locator('#rsvp').inner_text(), 'English invitation: the question')
    p2.locator('#rsvp button[type=submit]').click()
    p2.wait_for_timeout(900)
    check('One question left from the hosts' in p2.locator('#rsvp-done').inner_text() and 'Answer now' in p2.locator('#rsvp-done').inner_text(), 'English invitation: what is left')
    # no questions: the form is what it always was
    none_, none_key = make([])
    go(f'/i/{none_}?g=g1#rsvp', page=p2)
    check(p2.locator('#rsvp').count() == 1 and p2.locator('.ig-hask').count() == 0, 'no questions: the RSVP is unchanged')
    # the demo asks one and keeps the answer on the phone
    go('/i?demo=salsal&occ=sebou#rsvp', page=p2)
    check('معاكم أطفال؟' in p2.locator('#rsvp').inner_text(), 'the demo shows a question')
    c2.close()

    # ------------------------------------------------------------ the hosts
    go(f'/dashboard#k={sid}.{key}', 2400)
    check(pg.locator('.db-feedh button', has_text='إجابات ضيوفكم').count() == 1, 'the overview points to the answers')
    pg.locator('.db-feedh button', has_text='إجابات ضيوفكم').click()
    pg.wait_for_timeout(400)
    board = pg.locator('.db-asks')
    bars = board.locator('.db-askq').nth(0).locator('.db-askbar')
    # yes: منى 3 + عمرو 2 + طنط هالة 2 = 7 people, and سارة maybe; no: عم صلاح 1
    check('٧ أفراد · يمكن ١' in bars.nth(0).inner_text() and 'فرد واحد' in bars.nth(1).inner_text(), 'people per choice, with the maybes apart', [bars.nth(i).inner_text() for i in range(bars.count())])
    food = board.locator('.db-askq').nth(1).locator('.db-askbar')
    labels = [food.nth(i).locator('span').inner_text() for i in range(food.count())]
    check(labels == ['لحمة مشوية', 'فراخ', 'نباتي', 'لحمة'] and '٤ أفراد' in food.nth(1).inner_text() and 'محدش' in food.nth(2).inner_text() and food.nth(2).is_disabled(), 'an older wording keeps its own row, and nobody is nobody', labels)
    check('خالتو منى' in board.locator('.db-askw').inner_text() and 'فول سوداني' in board.locator('.db-askw').inner_text() and 'لبن' in board.locator('.db-askw').inner_text(), 'written answers with their names')
    bars.nth(0).click()
    who = board.locator('.db-askwho').inner_text()
    check('خالتو منى ×٣' in who and 'طنط هالة ×٢' in who and 'سارة (يمكن)' in who, 'a choice opens to who they are', who)
    board.locator('.db-askwho button').click()
    pg.wait_for_timeout(200)
    clip = pg.evaluate('navigator.clipboard.readText()')
    check(clip.startswith('محتاجين أوتوبيس للقاعة؟ أيوه (٧ أفراد · يمكن ١)') and 'عمرو ×٢' in clip, 'copying the names', clip)
    board.locator('button', has_text='انسخ الإجابات كلها').click()
    pg.wait_for_timeout(200)
    clip = pg.evaluate('navigator.clipboard.readText()')
    check('- فراخ: ٤ أفراد' in clip and '- خالتو منى: فول سوداني' in clip, 'copying everything', clip)
    check(wide(pg) <= 0, 'answers: no sideways scrolling', wide(pg))
    shot(board, 'asks-dashboard')
    # who still has to answer: دينا (nothing), سارة (asked already, two left); خالتو منى answered all three
    check('٢ من اللي أكدوا أو قالوا يمكن لسه مجاوبوش.' in board.inner_text() and 'اسألهم على واتساب (١)' in board.inner_text(), 'who has not answered, leaving out the one already asked', board.inner_text()[-200:])
    board.locator('button', has_text='نص الرسالة').click()
    pv = board.locator('pre').inner_text()
    check(pv.startswith('أهلًا دينا') and 'محتاجين منك حاجة صغيرة عشان نجهّز فرح سلمى وآدم' in pv and pv.count('• ') == 3, 'the message: Egyptian, with the questions left', pv)
    board.locator('button', has_text='اسألهم على واتساب').click()
    pg.wait_for_timeout(300)
    modal = pg.locator('.modal')
    check('دينا' in modal.inner_text(), 'the queue starts with the guest who has not been asked')
    modal.locator('button', has_text='ابعت السؤال').click()
    pg.wait_for_timeout(900)
    m = [u for u in wa if '201212345678' in u]
    check(len(m) == 1 and f'/i/{sid}?g=g3&s=wa#rsvp' in m[0] and '• محتاجين أوتوبيس للقاعة؟' in m[0], 'WhatsApp opens with the questions and a link straight to them', m)
    pg.bring_to_front()
    pg.keyboard.press('Escape')
    pg.wait_for_timeout(2200)
    h = api('host', q=f'&id={sid}&key={key}')[1]
    check({g['id']: g['askAt'] for g in h['guests']}['g3'] > 1764000000000, 'the guest is marked as asked on the server')
    check('اسألهم تاني (٢)' in pg.locator('.db-asks').inner_text(), 'then the button offers to ask again')
    check('محتاجين أوتوبيس للقاعة؟ أيوه' in pg.locator('.db-list').last.inner_text(), 'each reply lists its answers')
    # guest list and sheet
    pg.locator('.db-tabs button', has_text='الضيوف').click()
    pg.wait_for_timeout(400)
    check('تحبوا تاكلوا إيه؟ فراخ' in pg.locator('tr', has_text='عمرو').inner_text(), 'the guest list shows them under the name')
    with pg.expect_download() as dl:
        pg.locator('button', has_text='نزّل القايمة Excel').click()
    rows = open(dl.value.path(), encoding='utf-8-sig', newline='').read().split('\r\n')
    check(rows[0].endswith('"اللينك","محتاجين أوتوبيس للقاعة؟","تحبوا تاكلوا إيه؟","فيه حساسية من أكل معيّن؟"') and any('عمرو' in x and x.endswith('"أيوه","فراخ","لبن"') for x in rows), 'the Excel sheet has a column for each question', rows[:3])
    pg.locator('.db-tabs button', has_text='التقرير').click()
    pg.wait_for_timeout(400)
    rep = pg.locator('.db-report').inner_text()
    check('أيوه: ٧ أفراد · يمكن ١' in rep and 'خالتو منى ×٣، ' in rep, 'the report lists them with every name', rep[-400:])

    # an invitation without questions suggests adding one, and the link lands on them
    go(f'/dashboard#k={none_}.{none_key}', 2200)
    pg.locator('.db-tabs button', has_text='الردود').click()
    tip = pg.locator('.db-asktip')
    check(tip.count() == 1 and 'مين محتاج أوتوبيس' in tip.inner_text(), 'no questions yet: a suggestion')
    tip.locator('a').click()
    pg.wait_for_timeout(2600)
    y = pg.locator('#asks').bounding_box()['y']
    check('/create' in pg.url and 0 <= y < 300 and '#asks' not in pg.url, 'which opens the details step on the questions', (pg.url, y))

    # Gulf wording for a Gulf design
    gulf, gulf_key = make([{'id': 'a1', 'q': 'تحتاجون مواصلات للقاعة؟', 'o': ['نعم', 'لا']}], design='sarawat')
    rsvp(gulf, 'g1', 'yes', 2)
    go(f'/dashboard#k={gulf}.{gulf_key}', 2200)
    pg.locator('.db-tabs button', has_text='الردود').click()
    pg.locator('.db-asks button', has_text='نص الرسالة').click()
    pv = pg.locator('.db-asks pre').inner_text()
    check(pv.startswith('هلا خالتو منى') and 'نحتاج منك شي بسيط' in pv, 'Gulf design: Gulf wording', pv)

    # the dashboard in English
    c3 = br.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='en-US')
    p3 = c3.new_page()
    p3.on('pageerror', lambda e: errs.append(str(e)))
    rsvp(en, 'g2', 'yes', 4, {'a1': 'Yes'})
    p3.goto(f'{B}/dashboard?lang=en#k={en}.{en_key}', wait_until='domcontentloaded')
    p3.wait_for_timeout(2400)
    p3.locator('.db-tabs button', has_text='Replies').click()
    p3.wait_for_timeout(400)
    bt = p3.locator('.db-asks').inner_text()
    ui = p3.evaluate("(() => { const b = document.querySelector('.db-asks').cloneNode(true); b.querySelectorAll('.notr').forEach((x) => x.remove()); return b.textContent; })()")
    check("Your guests' answers" in bt and '4 people' in bt and 'No one' in bt and 'Ask them on WhatsApp (1)' in bt and not any('؀' <= ch <= 'ۿ' for ch in ui), 'the board in English', bt)
    shot(p3.locator('.db-asks'), 'asks-dashboard-en')
    c3.close()

    # ------------------------------------------------------------ the create page
    go('/create?occ=wedding&design=khabar&n1=سلمى&n2=آدم', 1300)
    pg.locator('.cr-steps button').nth(3).click()
    pg.wait_for_timeout(500)
    box = pg.locator('#asks')
    check(box.locator('.cr-asks__ideas .chip').count() == 6 and 'محتاجين أوتوبيس للقاعة؟' in box.inner_text(), 'ready questions in Egyptian')
    box.locator('.chip', has_text='تحبوا تاكلوا إيه؟').click()
    check(box.locator('.cr-askq').count() == 1 and [box.locator('.cr-askq__o input').nth(i).input_value() for i in range(3)] == ['لحمة', 'فراخ', 'نباتي'], 'a ready question comes with its choices')
    box.locator('.chip', has_text='فيه حساسية').click()
    check(box.locator('.cr-askq').nth(1).locator('.cr-askq__o').count() == 0, 'or asks for a written answer')
    box.locator('button', has_text='اكتبوا سؤال تاني').click()
    q3 = box.locator('.cr-askq').nth(2)
    q3.locator('.cr-row input').fill('هتيجوا كتب الكتاب ولا الفرح؟')
    q3.locator('.cr-askq__o input').nth(0).fill('الاتنين')
    q3.locator('.cr-askq__o input').nth(1).fill('الفرح بس')
    q3.locator('.cr-askq__o button', has_text='إجابة').click()
    q3.locator('.cr-askq__o input').nth(2).fill('غلط')
    q3.locator('button[aria-label="شيل الإجابة"]').nth(2).click()
    check(q3.locator('.cr-askq__o input').count() == 2, 'choices are added and removed')
    q3.locator('button', has_text='يكتب إجابته').click()
    check(q3.locator('.cr-askq__o').count() == 0, 'a question can switch to a written answer')
    q3.locator('button', has_text='يختار من إجابات').click()
    check([q3.locator('.cr-askq__o input').nth(i).input_value() for i in range(2)] == ['أيوه', 'لأ'], 'and back to choices')
    check(wide(pg) <= 0, 'create page: no sideways scrolling', wide(pg))
    shot(box, 'asks-create')
    box.locator('button', has_text='اكتبوا سؤال تاني').click()
    check(box.locator('.cr-asks__ideas').count() == 0 and 'أربع أسئلة كفاية' in box.inner_text(), 'four at most')
    saved = pg.evaluate("JSON.parse(localStorage.getItem('talla.invites.v1')).find((x) => x.n1 === 'سلمى' && x.design === 'khabar').asks")
    check(len(saved) == 4 and saved[2]['q'] == 'هتيجوا كتب الكتاب ولا الفرح؟', 'kept with the draft', saved)
    pg.locator('.cr-mini').click()
    fr = pg.frame_locator('.cr-fullpv iframe')
    fr.locator('.op').click()
    pg.wait_for_timeout(2600)
    t_ = fr.locator('#rsvp').inner_text()
    check('تحبوا تاكلوا إيه؟' in t_ and 'هتيجوا كتب الكتاب ولا الفرح؟' in t_ and fr.locator('.ig-hask').count() == 2 and fr.locator('.ig-hask__w').count() == 1, 'the preview shows the finished questions only', t_)
    pg.locator('.cr-close--pv').click()
    box.locator('button[aria-label="شيل السؤال"]').first.click()
    check(box.locator('.cr-askq').count() == 3, 'a question can be removed')
    go('/create?occ=wedding&design=thuraya&n1=نوف&n2=بدر', 1300)
    pg.locator('.cr-steps button').nth(3).click()
    pg.wait_for_timeout(400)
    check('تحتاجون مواصلات للقاعة؟' in pg.locator('#asks').inner_text(), 'ready questions in Gulf wording for a Gulf design')

    check(not errs, 'no JS errors', errs[:4])
    br.close()

print('\n' + ('ALL OK' if not fails else f'{len(fails)} FAILED: ' + '; '.join(fails)))
sys.exit(1 if fails else 0)
