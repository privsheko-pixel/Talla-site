"""«مناسبة تانية» in «دعواتي»: a new draft for another occasion made from an invitation (node source/dev.mjs 8790).
Checks: the button in the header and the nudge on a live katb (the wedding is next) and none on the sample; the form's
choices (occasion, names that carry for the same people, the design kept or swapped for one made for the new occasion,
the guests, the same details, the same place) and only the labels for what the invitation has; the new draft itself
(a draft with no server id or key, a fresh date, the guests without their replies, tables or sends, nothing of the
first day's programme, gifts, add-ons or song) and the first invitation untouched; the create page opening on the
names; the nudge gone once the wedding draft exists; henna (one name, same design, same place) and a birthday (no
names); English; and no sideways scroll on a phone.
python3 source/tests/copy_invite.py [OUT_DIR for screenshots]"""
import json
import re
import sys
import urllib.request
from playwright.sync_api import sync_playwright

B = 'http://127.0.0.1:8790'
PNG = 'data:image/png;base64,' + 'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=='
OUT = sys.argv[1] if len(sys.argv) > 1 else ''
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


def shot(pg, name):
    if OUT:
        pg.screenshot(path=f'{OUT}/{name}.png')


inv = {'occ': 'katb', 'n1': 'نور', 'n2': 'عمر', 'design': 'kadi', 'opener': 'ribbon', 'font': 'naskh', 'music': 'tarab',
       'date': '2027-03-10', 'time': '19:00', 'venue': 'مسجد الشرطة', 'address': 'الشيخ زايد', 'map': 'https://maps.app.goo.gl/abc',
       'dress': 'كاجوال شيك', 'hosts': 'عائلتي الشافعي والمصري', 'contact': '01012345678', 'message': 'بحضوركم تكتمل فرحتنا',
       'line': 'بنتشرّف بدعوتكم لعقد قران', 'rsvpBy': '2027-03-01', 'stream': 'https://youtube.com/live/abc', 'lang': 'ar',
       'faq': [{'q': 'فيه ركنة؟', 'a': 'أيوه، جراج القاعة'}], 'asks': [{'id': 'bus', 'q': 'محتاجين أوتوبيس للقاعة؟', 'o': ['أيوه', 'لأ']}],
       'cash': 'noor@instapay', 'story': [{'year': '2024', 'text': 'اتقابلنا في الجامعة'}], 'program': [{'time': '19:00', 'title': 'كتب الكتاب'}],
       'gifts': [{'id': 'cups', 'name': 'طقم فناجين', 'link': ''}],
       'split': {'l1': 'حفل النساء', 'l2': 'حفل الرجال', 'date': '2027-03-10', 'time': '20:00', 'venue': 'قاعة الياسمين', 'address': '', 'map': ''}}
st, r = api('submit', {'inv': inv, 'pay': {'method': 'instapay', 'payer': 'test', 'amount': 100, 'cur': 'EGP'}, 'proof': PNG})
check(st == 200 and r.get('id') and r.get('key'), 'submit a katb invitation with every detail')
sid, key = r['id'], r['key']
raw = json.loads(redis('GET', 't:inv:' + sid))
raw['st'] = 'live'
redis('SET', 't:inv:' + sid, json.dumps(raw))
guests = [{'id': 'ga', 'name': 'خالتو منى', 'phone': '01012345678', 'group': 'أهل العروسة', 'max': 3, 'status': 'yes', 'count': 2, 'table': '1', 'sentAt': 1700000000000, 'party': 2},
          {'id': 'gb', 'name': 'عمرو', 'phone': '01112345678', 'group': 'الصحاب', 'status': 'no', 'table': '2', 'sentAt': 1700000000000},
          {'id': 'gc', 'name': 'دينا', 'phone': '', 'group': '', 'status': 'pending'}]
st, _ = api('save', {'id': sid, 'key': key, 'guests': guests})
check(st == 200, 'save three guests with replies, tables and sends')

LS = "() => JSON.parse(localStorage.getItem('talla.invites.v1') || '[]')"
DJS = open(__file__.rsplit('/tests/', 1)[0] + '/app/designs.js', encoding='utf-8').read()

with sync_playwright() as p:
    br = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    ctx = br.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2 if OUT else 1, is_mobile=True, has_touch=True, locale='ar-EG')
    pg = ctx.new_page()
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(f'{B}/dashboard#k={sid}.{key}', wait_until='networkidle')
    pg.wait_for_timeout(900)
    old = next(x for x in pg.evaluate(LS) if x.get('sid') == sid)
    check(old['occ'] == 'katb' and len(old['guests']) == 3, 'the invitation is on this device')

    # ---- the header button and the nudge
    hb = pg.locator('.db-head button', has_text='مناسبة تانية')
    check(hb.count() == 1, 'the header has «مناسبة تانية»')
    nudge = pg.locator('.nx-nudge')
    check(nudge.count() == 1 and 'جاي بعدها الفرح؟' in nudge.inner_text() and 'دعوة الفرح' in nudge.inner_text(), 'a live katb suggests the wedding next')
    nudge.scroll_into_view_if_needed()
    shot(pg, 'copy-nudge')

    # ---- the form, opened from the nudge on the wedding
    nudge.locator('button').click()
    box = pg.locator('.modal .nx')
    box.wait_for()
    check(box.locator('.nx-occ button[aria-pressed=true]').inner_text().strip() == 'فرح', 'the form opens on the wedding')
    t = box.inner_text()
    check('الأسامي:' in t and 'نور وعمر' in t, 'the same couple: both names carry over')
    check('التصميم:' in t and 'تقدروا تغيّروه' in t and 'حنّاء وكادي' not in t, 'a design that is not made for weddings is swapped, and says so')
    g_opt = box.locator('label.nx-opt', has_text='الضيوف')
    check(g_opt.count() == 1 and 'الضيوف (٣)' in g_opt.inner_text() and g_opt.locator('input').is_checked(), 'the guests (3) are ticked')
    d_opt = box.locator('label.nx-opt', has_text='نفس التفاصيل')
    dt = d_opt.inner_text()
    check(d_opt.locator('input').is_checked() and all(w in dt for w in ['بدعوة من', 'رقم الاستفسار', 'كلمة لضيوفكم', 'أسئلة المساعد', 'أسئلة تأكيد الحضور', 'الهدية النقدي', 'حكايتكم']), 'the same details are ticked and say what they bring')
    p_opt = box.locator('label.nx-opt', has_text='نفس المكان')
    pt = p_opt.inner_text()
    check(not p_opt.locator('input').is_checked() and all(w in pt for w in ['المكان', 'العنوان', 'لينك الخريطة', 'الدريس كود', 'الحفلتين (رجال ونساء)']), 'the same place is not ticked unless asked')
    sw = pg.evaluate('document.scrollingElement.scrollWidth')
    check(sw <= 391, f'no sideways scroll with the form open ({sw})')
    shot(pg, 'copy-form')
    box.locator('button.nx-go').click()
    pg.wait_for_url('**/create?id=*&step=1', timeout=8000)
    pg.wait_for_timeout(700)
    allv = pg.evaluate(LS)
    new = next((x for x in allv if x.get('from') == old['id'] and x['occ'] == 'wedding'), None)
    check(new is not None and f"id={new['id']}" in pg.url, 'it lands on the create page with the new draft')
    check(new['status'] == 'draft' and not new.get('sid') and not new.get('key') and not new.get('pay') and new.get('addons') == [], 'a plain draft: no server id, key, payment or add-ons')
    check(new['n1'] == 'نور' and new['n2'] == 'عمر', 'the names carried over')
    occ_of = lambda did: (re.search(r"id: '" + re.escape(did) + r"'[^\n]*?occ: \[([^\]]*)\]", DJS) or [None, ''])[1]
    check(new['design'] != 'kadi' and "'wedding'" in occ_of(new['design']) and new['opener'], 'a design made for weddings instead of the katb-and-henna one')
    check(new['date'] != '2027-03-10' and new['time'] == '20:00' and not new.get('rsvpBy'), 'a fresh date and time, no reply-by date')
    check(not new.get('line') and not new.get('lineEn'), 'the katb line above the names is not carried to the wedding')
    check(new['hosts'] == inv['hosts'] and new['contact'] == inv['contact'] and new['message'] == inv['message'] and new['cash'] == inv['cash'], 'hosts, contact, message and cash gift carried')
    check(new['faq'] == inv['faq'] and [a['q'] for a in new['asks']] == ['محتاجين أوتوبيس للقاعة؟'] and new['story'] == inv['story'], 'the assistant, the RSVP questions and the story carried')
    check(not new['venue'] and not new['address'] and not new['map'] and not new.get('dress') and not new.get('split'), 'no place, dress code or second party unless asked')
    check(new['program'] == [] and new['gifts'] == [] and not new.get('stream'), 'no programme, gift list or live stream from the first day')
    check(new['music'] and new['music'] != 'custom', 'music picked for the new occasion')
    ng = new['guests']
    check([g['name'] for g in ng] == ['خالتو منى', 'عمرو', 'دينا'] and [g['phone'] for g in ng] == ['01012345678', '01112345678', ''], 'the guests, with their numbers')
    check(ng[0]['group'] == 'أهل العروسة' and ng[0]['max'] == 3 and ng[1]['group'] == 'الصحاب', 'groups and party sizes carried')
    check(all(g['status'] == 'pending' and g['count'] == 0 and g['table'] == '' and 'sentAt' not in g and 'party' not in g for g in ng), 'replies, counts, tables, sends and parties start afresh')
    check(not ({g['id'] for g in ng} & {'ga', 'gb', 'gc'}) and len({g['id'] for g in ng}) == 3, 'every guest has a new id')
    still = next(x for x in allv if x['id'] == old['id'])
    check({k: v for k, v in still.items() if k != 'updatedAt'} == {k: v for k, v in old.items() if k != 'updatedAt'}, 'the katb invitation is untouched')
    check(pg.locator('.cr-step h1').inner_text().strip() == 'الأسامي على الدعوة' and pg.locator('.cr-fields input').nth(0).input_value() == 'نور' and pg.locator('.cr-fields input').nth(1).input_value() == 'عمر', 'the create page opens on the names, filled in')
    shot(pg, 'copy-create')

    # ---- back on the katb: the wedding exists now, so no more nudge; then the henna, with the same place
    pg.goto(f"{B}/dashboard?id={old['id']}", wait_until='networkidle')
    pg.wait_for_timeout(700)
    check(pg.locator('.nx-nudge').count() == 0, 'the nudge is gone once the wedding draft exists')
    check(pg.locator('.db-invs li').count() == 2, 'both invitations are listed')
    pg.locator('.db-head button', has_text='مناسبة تانية').click()
    box = pg.locator('.modal .nx')
    box.wait_for()
    box.locator('.nx-occ button', has_text='حنّة').click()
    t = box.inner_text()
    check('الاسم:' in t and 'نور' in t and 'عمر' not in t.split('التصميم')[0], 'henna: the bride\'s name only')
    check('حنّاء وكادي' in t and 'نفس تصميمكم' in t, 'henna: the same design, as it is made for henna too')
    box.locator('label.nx-opt', has_text='الضيوف').locator('input').uncheck()
    box.locator('label.nx-opt', has_text='نفس المكان').locator('input').check()
    box.locator('button.nx-go').click()
    pg.wait_for_url('**/create?id=*&step=1', timeout=8000)
    allv = pg.evaluate(LS)
    hn = next((x for x in allv if x.get('from') == old['id'] and x['occ'] == 'henna'), None)
    check(hn is not None and hn['n1'] == 'نور' and not hn['n2'] and hn['design'] == 'kadi' and hn['opener'] == 'ribbon' and hn['font'] == 'naskh', 'henna draft: the bride, the same design, opener and font')
    check(hn['music'] != 'tarab' and hn['music'] != 'custom', 'henna draft: music for the henna, not the katb\'s')
    check(hn['venue'] == inv['venue'] and hn['address'] == inv['address'] and hn['map'] == inv['map'] and hn['dress'] == inv['dress'], 'henna draft: the same place and dress code when asked')
    check(hn.get('split') and hn['split']['venue'] == 'قاعة الياسمين' and hn['split']['date'] == hn['date'], 'henna draft: the second party comes along, on the new date')
    check(hn['guests'] == [], 'henna draft: no guests when unticked')

    # ---- a birthday from the katb: not the same people
    pg.goto(f"{B}/dashboard?id={old['id']}", wait_until='networkidle')
    pg.wait_for_timeout(600)
    pg.locator('.db-head button', has_text='مناسبة تانية').click()
    box = pg.locator('.modal .nx')
    box.wait_for()
    box.locator('.nx-occ button', has_text='عيد ميلاد').click()
    t = box.inner_text()
    check('الاسم هتكتبوه في أول خطوة.' in t and 'حكايتكم' not in t, 'birthday: no names and no story from the couple')
    box.locator('button.nx-go').click()
    pg.wait_for_url('**/create?id=*&step=1', timeout=8000)
    bd = next((x for x in pg.evaluate(LS) if x.get('from') == old['id'] and x['occ'] == 'bday'), None)
    check(bd is not None and not bd['n1'] and not bd['n2'] and bd['story'] == [] and bd['hosts'] == inv['hosts'] and len(bd['guests']) == 3, 'birthday draft: empty name, no story, the rest as ticked')
    check(not errs, 'no page errors: ' + '; '.join(errs[:3]))

    # ---- the sample invitation has no such button
    ps = ctx.new_page()
    ps.goto(f'{B}/dashboard', wait_until='domcontentloaded')
    ps.evaluate("""() => { const all = JSON.parse(localStorage.getItem('talla.invites.v1') || '[]'); all.unshift({ id: 'demo', demo: true, status: 'live', occ: 'wedding', n1: 'سلمى', n2: 'آدم', design: 'velvet', date: '2027-05-13', time: '20:00', guests: [], program: [], story: [], faq: [], asks: [], gifts: [] }); localStorage.setItem('talla.invites.v1', JSON.stringify(all)); }""")
    ps.goto(f'{B}/dashboard?id=demo', wait_until='networkidle')
    ps.wait_for_timeout(600)
    check(ps.locator('.db-head button', has_text='مناسبة تانية').count() == 0 and ps.locator('.nx-nudge').count() == 0, 'the sample invitation has no button and no nudge')
    ps.evaluate("""() => { const all = JSON.parse(localStorage.getItem('talla.invites.v1') || '[]').filter((x) => x.id !== 'demo'); localStorage.setItem('talla.invites.v1', JSON.stringify(all)); }""")
    ps.close()

    # ---- English
    pe = ctx.new_page()
    pe.on('pageerror', lambda e: errs.append('en: ' + str(e)))
    pe.goto(f"{B}/dashboard?lang=en&id={old['id']}", wait_until='networkidle')
    pe.wait_for_timeout(800)
    hb = pe.locator('.db-head button', has_text='Another occasion')
    check(hb.count() == 1, 'English: the header button')
    hb.click()
    box = pe.locator('.modal .nx')
    box.wait_for()
    pe.wait_for_timeout(300)
    t = box.evaluate("(el) => { const c = el.cloneNode(true); c.querySelectorAll('.nx-card').forEach((n) => n.remove()); return c.innerText; }")  # the card itself is in the invitation's own language
    left = AR.findall(t.replace('نور', '').replace('عمر', ''))
    check(not left and 'Wedding' in t and 'Names:' in t and 'Guests (3)' in t and 'Make the draft and continue' in t, f'English: the form is all English ({"".join(left)[:30]})')
    sw = pe.evaluate('document.scrollingElement.scrollWidth')
    check(sw <= 391, f'English: no sideways scroll ({sw})')
    shot(pe, 'copy-form-en')
    pe.close()
    br.close()

print('\n'.join(['', f'{len(fails)} failed'] + fails) if fails else '\nALL OK')
sys.exit(1 if fails else 0)
