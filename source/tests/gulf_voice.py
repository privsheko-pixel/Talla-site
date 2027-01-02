"""«طلّة بالخليجي»: Gulf invitations speak Gulf Arabic, and the demo of a Gulf design is a Gulf celebration. On the local
server (node source/dev.mjs 8794).
Checks: the demo of a Saudi, a Kuwaiti, an Emirati and a pan-Gulf design (names of that country or, for a pan-Gulf one,
the visitor's, the Gulf line above the names, a hall in a city of that country, the Gulf day and time on the card and
the page, a late Gulf program, the RSVP, gifts and assistant in Gulf words, and none of the Egyptian-only words); the
opener, the reply and the thank-you in Gulf words; an Egyptian design's demo and a classic design's demo as before;
?v=gulf on a classic design, ?v=eg on a Gulf one, and a Gulf visitor (time zone) on a classic design; the English demo of
a Gulf design (English, in a Gulf city); a real Gulf invitation made on the server (the Gulf page with the Gulf weekday
and time, the guest's table, seats and entry pass, a reply in Gulf words that reaches the hosts, «save the date», a
postponement and a cancellation in Gulf words) and a real Egyptian one unchanged; the phone demo on the Gulf market pages
opens a design of that country; no JS errors and no sideways scroll on a phone.
python3 source/tests/gulf_voice.py [BASE_URL] [OUT_DIR for screenshots]"""
import json
import sys
import urllib.request
from datetime import date, timedelta
from playwright.sync_api import sync_playwright

B = (sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:8794').rstrip('/')
OUT = sys.argv[2] if len(sys.argv) > 2 else ''
PNG = 'data:image/png;base64,' + 'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=='
PHONE = dict(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
# words only Egyptian pages use: none of them may show on a Gulf page
EGYPTIAN = ['هتشرّفنا', 'دلوقتي', 'ترابيزتك', 'ابعت ردّي', 'لسه', 'عشان', 'بالليل', 'الأربع ', 'التلات', 'مستنيينك', 'اتسجّل', 'قايمة', 'هحجزها',
            'كود دخولك', 'فاضل', 'اتفرّج', 'قاعة النيل', 'المعادي', 'سلمى', 'آدم', 'الساعة ٨ بالليل', 'بندعوكم', 'حد حجزها', 'مالوش']
fails = []


def check(ok, what, detail=''):
    print(('ok   ' if ok else 'FAIL ') + what + ('' if ok or not detail else f'  [{str(detail)[:300]}]'), flush=True)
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


# a Wednesday about two months ahead: «الأربعاء» in Gulf words, «الأربع» in Egyptian
WED = date.today() + timedelta(days=60)
WED += timedelta(days=(2 - WED.weekday()) % 7)
WED = WED.isoformat()
AR_MONTHS = ['يناير', 'فبراير', 'مارس', 'أبريل', 'مايو', 'يونيو', 'يوليو', 'أغسطس', 'سبتمبر', 'أكتوبر', 'نوفمبر', 'ديسمبر']
ar = lambda v: str(v).translate(str.maketrans('0123456789', '٠١٢٣٤٥٦٧٨٩'))
y, m, d = map(int, WED.split('-'))
WED_GULF = f'الأربعاء {ar(d)} {AR_MONTHS[m - 1]} {ar(y)}'
WED_EG = f'الأربع {ar(d)} {AR_MONTHS[m - 1]} {ar(y)}'


def make(extra, guests=None):
    inv = {'occ': 'wedding', 'n1': 'هيا', 'n2': 'ناصر', 'design': 'palms', 'opener': 'seal', 'date': WED, 'time': '21:00', 'venue': 'قاعة السنبلة', 'address': 'البرشاء، دبي',
           'album': True, 'lang': 'ar', 'dress': 'رسمي', 'program': [{'time': '21:00', 'title': 'الاستقبال'}, {'time': '22:30', 'title': 'الزفّة'}],
           'gifts': [{'id': 'g1', 'name': 'طقم دلّة', 'link': ''}], 'faq': [{'q': 'فيه مواقف؟', 'a': 'إيه، جنب القاعة.'}], 'stream': 'https://www.youtube.com/live/abc'}
    inv.update(extra)
    st, r = api('submit', {'inv': inv, 'pay': {'method': 'instapay', 'payer': 'test', 'amount': 100, 'cur': 'EGP'}, 'proof': PNG})
    if st != 200:
        raise SystemExit(f'submit failed: {st} {r}')
    raw = json.loads(redis('GET', 't:inv:' + r['id']))
    raw['st'] = 'live'
    redis('SET', 't:inv:' + r['id'], json.dumps(raw))
    if guests:
        api('save', {'id': r['id'], 'key': r['key'], 'guests': guests})
    return r['id'], r['key']


GUESTS = [{'id': 'g1', 'name': 'أم محمد', 'phone': '0501234567', 'group': '', 'table': '5', 'max': 3, 'status': 'pending', 'count': 0}]
gulf_sid, gulf_key = make({}, GUESTS)
eg_sid, eg_key = make({'design': 'mashrabiya', 'n1': 'سلمى', 'n2': 'آدم', 'venue': 'قاعة النيل', 'address': 'المعادي', 'dress': 'سواريه'}, GUESTS)
off_sid, off_key = make({'design': 'najdi', 'occ': 'katb', 'n1': 'نورة', 'n2': 'بدر'})
errs = []


def page(ctx, name):
    pg = ctx.new_page()
    pg.on('pageerror', lambda e: errs.append(f'{name}: {e}'))
    return pg


def shot(pg, name, sel=None):
    if OUT:
        (pg.locator(sel).first if sel else pg).screenshot(path=f'{OUT}/{name}.png')


def sideways(pg):
    return pg.evaluate('() => document.scrollingElement.scrollWidth - window.innerWidth')


def open_demo(pg, q, hash='#rsvp'):
    pg.goto(f'{B}/i?{q}{hash}', wait_until='domcontentloaded')
    pg.wait_for_selector('.ig-cover .inv')
    pg.wait_for_timeout(1200)
    return pg.locator('.ig').inner_text()


def no_egyptian(txt, what):
    bad = [w for w in EGYPTIAN if w in txt]
    check(not bad, f'{what}: none of the Egyptian-only words', bad)


def ask(pg, q):
    pg.locator('.ig-ask input').fill(q)
    pg.locator('.ig-ask button').click()
    pg.wait_for_timeout(250)
    return pg.locator('.ig-faq .ig-bubble').last.inner_text()


with sync_playwright() as p:
    br = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    ctx = br.new_context(**PHONE, locale='ar-EG', timezone_id='Africa/Cairo')

    # ---------------------------------------------------------------- a Saudi design's demo (its own phone: the reply stays on it)
    sctx = br.new_context(**PHONE, locale='ar-EG', timezone_id='Africa/Cairo')
    pg = page(sctx, 'sa demo')
    pg.goto(f'{B}/i?demo=najdi&occ=wedding', wait_until='domcontentloaded')
    pg.wait_for_timeout(700)
    check('المس لفتح الدعوة' in pg.locator('.op').inner_text(), 'Saudi demo: the opener in Gulf words', pg.locator('.op').inner_text())
    card = pg.locator('.ig-cover .inv').inner_text()
    check('لمى' in card and 'فارس' in card, 'Saudi demo: Saudi names on the card', card)
    check('يتشرفون بدعوتكم لحضور حفل زواج' in card, 'Saudi demo: the Gulf line above the names', card)
    check('الساعة ٨:٣٠ مساءً' in card and 'الخميس ١٣ مايو ٢٠٢٧' in card, 'Saudi demo: the day and a late Gulf time on the card', card)
    check('قاعة ليالي الخزامى' in card, 'Saudi demo: the hall on the card', card)
    shot(pg, 'gulf-demo-opener')
    check(sideways(pg) <= 0, 'Saudi demo: no sideways scroll (cover)')
    pg.locator('.op').click()
    pg.wait_for_timeout(2200)
    shot(pg, 'gulf-demo-card', '.ig-cover')
    txt = pg.locator('.ig').inner_text()
    check('حي الملقا، الرياض' in txt, 'Saudi demo: a district of Riyadh', txt[:200])
    check('بدعوة من عائلتي الصالح والعمر' in txt, 'Saudi demo: the hosts', txt[:300])
    check('يسعدنا ويشرفنا حضوركم' in txt, 'Saudi demo: the Gulf message from the wording', txt[:400])
    prog = pg.locator('.ig-prog').inner_text()
    check('الاستقبال' in prog and '٨:٣٠ مساءً' in prog and 'الزفّة' in prog and '١٠ مساءً' in prog and 'العشاء' in prog and '١١ مساءً' in prog, 'Saudi demo: a late Gulf program, in Gulf time', prog)
    check('الخميس ١٣ مايو ٢٠٢٧، الساعة ٨:٣٠ مساءً' in txt, 'Saudi demo: the venue card in Gulf time')
    check('باقي على اليوم الكبير' in txt and 'برنامج الحفل' in txt, 'Saudi demo: the countdown and program headings in Gulf words')
    check('الدريس كود: رسمي' in txt, 'Saudi demo: the dress code')
    pg.locator('.ig-prog').scroll_into_view_if_needed()
    shot(pg, 'gulf-demo-program')
    form = pg.locator('#rsvp').inner_text()
    check(all(w in form for w in ['تشرّفونا؟', 'حاضرين بإذن الله', 'للحين ما ندري', 'نعتذر، ألف مبروك', 'كم عددكم؟', 'أرسل ردّي', 'تحتاجون مواصلات للقاعة؟']), 'Saudi demo: the reply form in Gulf words', form)
    gifts = pg.locator('section[aria-label="قائمة الهدايا"]')
    check(gifts.count() == 1 and 'أحجزها' in gifts.inner_text() and 'طقم دلّة وفناجين' in gifts.inner_text(), 'Saudi demo: «قائمة الهدايا» with «أحجزها» and Gulf gifts', gifts.inner_text() if gifts.count() else '')
    check('دفتر التهاني' in txt and 'ألبوم الحفل' in txt and 'صوّر بإطار العرس' in txt and 'خالتي نورة' in txt, 'Saudi demo: the guestbook, album and photo frame in Gulf words')
    check('تابعونا بث مباشر' in txt and 'ما تقدر تحضر؟' in txt, 'Saudi demo: the live stream card in Gulf words')
    check('هذي دعوة تجريبية. سوّ دعوتك' in txt, 'Saudi demo: the demo banner in Gulf words')
    no_egyptian(txt, 'Saudi demo')
    check('حكايتنا' in txt and 'بحر جدة' in txt, 'Saudi demo: the story, set in Saudi Arabia')
    # the assistant, asked the Gulf way
    a = ask(pg, 'كم سعر التذكرة؟')
    check('ما عندنا رد جاهز على هالسؤال.' in a, f'assistant: no answer, in Gulf words ({a})')
    a = ask(pg, 'وش ألبس؟')
    check('رسمي' in a, f'assistant: «وش ألبس؟» gets the dress code ({a})')
    a = ask(pg, 'فيه مواقف؟')
    check('مواقف' in a and 'صف السيارات' in a, f'assistant: «فيه مواقف؟» gets parking ({a})')
    a = ask(pg, 'البزران معزومين؟')
    check('حيّاهم الله' in a, f'assistant: «البزران» are children ({a})')
    a = ask(pg, 'فيه مواقف؟')
    pg.locator('.ig-faq').scroll_into_view_if_needed()
    shot(pg, 'gulf-demo-assistant', '.ig-faq')
    # a reply
    pg.locator('#rsvp input').first.fill('أبو فهد')
    pg.locator('#rsvp button[aria-label="أكثر"]').click()
    pg.locator('#rsvp .ig-chip', has_text='نعم').click()
    pg.locator('#rsvp').scroll_into_view_if_needed()
    shot(pg, 'gulf-demo-rsvp', '#rsvp')
    pg.locator('#rsvp button[type=submit]').click()
    pg.wait_for_timeout(600)
    done = pg.locator('#rsvp-done').inner_text()
    check('انحفظ ردّك، شكرًا!' in done and 'ننتظركم، شخصين!' in done, 'Saudi demo: the thank-you in Gulf words', done)
    shot(pg, 'gulf-demo-thanks', '#rsvp-done')
    check(sideways(pg) <= 0, 'Saudi demo: no sideways scroll (details)')
    pg.close()
    sctx.close()

    # ---------------------------------------------------------------- Kuwaiti, Emirati and pan-Gulf designs
    pg = page(ctx, 'kw demo')
    txt = open_demo(pg, 'demo=pearl_sea&occ=wedding')
    check('دانة' in txt and 'يوسف' in txt and 'قاعة نسيم الخليج' in txt and 'منطقة الروضة، الكويت' in txt, 'Kuwaiti demo: Kuwaiti names and a hall in Kuwait', txt[:200])
    check('الساعة ٨:٣٠ مساءً' in pg.locator('.ig-cover .inv').inner_text() and 'تشرّفونا؟' in txt, 'Kuwaiti demo: Gulf time and words')
    no_egyptian(txt, 'Kuwaiti demo')
    txt = open_demo(pg, 'demo=dunes&occ=engage')
    check('عفراء' in txt and 'مطر' in txt and 'البرشاء، دبي' in txt and 'يسعدنا دعوتكم لحفل خطوبة' in txt, 'Emirati demo: Emirati names, Dubai and the Gulf engagement line', txt[:200])
    check('تلبيس الشبكة' in txt and 'بحر الفجيرة' in txt, 'Emirati demo: the engagement program and story')
    no_egyptian(txt, 'Emirati demo')
    txt = open_demo(pg, 'demo=bahr&occ=bday')
    check('لين' in txt and 'ندعوكم لحضور حفل عيد ميلاد' in txt and 'الرياض' in txt and 'قص الكيكة' in txt and 'بيكون معكم أطفال؟' in txt, 'pan-Gulf demo from Egypt: Saudi names and Riyadh', txt[:200])
    no_egyptian(txt, 'pan-Gulf demo')
    txt = open_demo(pg, 'demo=dallah&occ=gather')
    check('جمعة العائلة' in txt and 'يسعدنا حضوركم في' in txt and 'غبقة' not in txt and 'رمضان' not in txt, 'gathering: the Gulf line that suits any time of year', txt[:200])
    pg.close()
    kctx = br.new_context(**PHONE, locale='ar-KW', timezone_id='Asia/Kuwait')
    pg = page(kctx, 'gulf demo kw visitor')
    txt = open_demo(pg, 'demo=girih&occ=katb')
    check('شيخة' in txt and 'يعقوب' in txt and 'الكويت' in txt and 'يتشرفون بدعوتكم لحضور عقد قران' in txt, 'pan-Gulf design, visitor in Kuwait: Kuwaiti names and city', txt[:200])
    check('عقد القران' in pg.locator('.ig-prog').inner_text(), 'katb: the Gulf program')
    no_egyptian(txt, 'pan-Gulf demo, Kuwait')
    pg.close()
    kctx.close()

    # ---------------------------------------------------------------- a classic design
    pg = page(ctx, 'intl demo')
    txt = open_demo(pg, 'demo=velvet&occ=wedding')
    card = pg.locator('.ig-cover .inv').inner_text()
    check('سلمى' in card and 'آدم' in card and 'بكل الحب، بندعوكم لحفل زفاف' in card and 'الساعة ٨ بالليل' in card, 'classic demo from Egypt: Egyptian as before', card)
    check(all(w in txt for w in ['هتشرّفنا؟', 'جاي إن شاء الله', 'لسه مش متأكد', 'ابعت ردّي', 'قاعة النيل، المعادي', 'كورنيش المعادي، القاهرة', 'قايمة الهدايا', 'هحجزها', 'فاضل على اليوم الكبير']), 'classic demo from Egypt: the Egyptian words', txt[:300])
    check(not any(w in txt for w in ['تشرّفونا', 'حاضرين بإذن الله', 'مساءً', 'أحجزها']), 'classic demo from Egypt: no Gulf words')
    gtxt = open_demo(pg, 'demo=velvet&occ=wedding&v=gulf')
    check('لمى' in gtxt and 'تشرّفونا؟' in gtxt and 'الرياض' in gtxt and 'الساعة ٨:٣٠ مساءً' in pg.locator('.ig-cover .inv').inner_text(), '?v=gulf on a classic design: the Gulf demo (Saudi)', gtxt[:200])
    no_egyptian(gtxt, '?v=gulf')
    etxt = open_demo(pg, 'demo=najdi&occ=wedding&v=eg')
    check('سلمى' in etxt and 'هتشرّفنا؟' in etxt and 'قاعة النيل، المعادي' in etxt and 'الساعة ٨ بالليل' in pg.locator('.ig-cover .inv').inner_text(), '?v=eg on a Gulf design: Egyptian', etxt[:200])
    # an Egyptian design's demo
    txt = open_demo(pg, 'demo=mashrabiya&occ=wedding', '')
    check('المس عشان تفتح' in pg.locator('.op').inner_text(), 'Egyptian demo: the opener as before')
    pg.locator('.op').click()
    pg.wait_for_timeout(2200)
    shot(pg, 'egypt-demo-card', '.ig-cover')
    txt = pg.locator('.ig').inner_text()
    check(all(w in txt for w in ['سلمى', 'آدم', 'قاعة النيل، المعادي', 'هتشرّفنا؟', 'جاي إن شاء الله', 'مش هقدر، ألف مبروك', 'هتكونوا كام فرد؟', 'ابعت ردّي', 'برنامج اليوم', 'كتب الكتاب', 'الساعة ٨ بالليل', 'خالتو منى', 'صوّر بكادر الفرح', 'دي دعوة تجريبية. اعمل دعوتك']), 'Egyptian demo: Egyptian as before', txt[:300])
    check('٦ بالليل' in pg.locator('.ig-prog').inner_text(), 'Egyptian demo: the program in Egyptian time')
    check(not any(w in txt for w in ['تشرّفونا', 'حاضرين بإذن الله', 'مساءً', 'أحجزها', 'للحين']), 'Egyptian demo: no Gulf words')
    pg.locator('#rsvp').scroll_into_view_if_needed()
    shot(pg, 'egypt-demo-rsvp', '#rsvp')
    pg.close()
    # a Gulf visitor on a classic design
    actx = br.new_context(**PHONE, locale='ar-AE', timezone_id='Asia/Dubai')
    pg = page(actx, 'intl demo ae visitor')
    txt = open_demo(pg, 'demo=velvet&occ=wedding')
    check('ميثاء' in txt and 'سيف' in txt and 'البرشاء، دبي' in txt and 'تشرّفونا؟' in txt, 'classic design, visitor in the UAE: the Emirati demo', txt[:200])
    no_egyptian(txt, 'classic design, UAE visitor')
    pg.close()
    actx.close()

    # ---------------------------------------------------------------- English demo of a Gulf design
    pg = page(ctx, 'en gulf demo')
    txt = open_demo(pg, 'demo=najdi&occ=wedding&lang=en')
    check(all(w in txt for w in ['Salma', 'Adam', 'Will you join us?', 'Joyfully accept', 'Send my reply', 'Lavender Nights Hall', 'Al Malqa, Riyadh', 'Gift list', 'Reserve']), 'English Gulf demo: English words, in Riyadh', txt[:300])
    check('8:00 PM' in pg.locator('.ig-cover .inv').inner_text() and 'Thursday, May 13, 2027' in pg.locator('.ig-cover .inv').inner_text(), 'English Gulf demo: the English date and time')
    arabic = [w for w in ['تشرّفونا', 'حاضرين', 'هتشرّفنا', 'قاعة', 'مساءً', 'بالليل'] if w in txt]
    check(not arabic, 'English Gulf demo: no Arabic words', arabic)
    check(sideways(pg) <= 0, 'English Gulf demo: no sideways scroll')
    pg.evaluate('window.scrollTo(0, 0)')
    pg.wait_for_timeout(300)
    shot(pg, 'english-gulf-demo-card', '.ig-cover')
    pg.locator('.ig-venue').scroll_into_view_if_needed()
    shot(pg, 'english-gulf-demo-venue')
    txt = open_demo(pg, 'demo=velvet&occ=wedding&lang=en')
    check('Nile Hall, Maadi' in txt and 'Maadi Corniche, Cairo' in txt, 'English classic demo from Egypt: as before')
    pg.close()

    # ---------------------------------------------------------------- a real Gulf invitation
    pg = page(ctx, 'real gulf')
    pg.goto(f'{B}/i/{gulf_sid}?g=g1', wait_until='domcontentloaded')
    pg.wait_for_timeout(800)
    card = pg.locator('.ig-cover .inv').inner_text()
    check('هيا' in card and 'يتشرفون بدعوتكم لحضور حفل زواج' in card, 'real Gulf invitation: the Gulf line when none was picked', card)
    check('الأربعاء' in card and 'الساعة ٩ مساءً' in card, 'real Gulf invitation: the Gulf weekday (big date) and time on the card', card)
    check('المس لفتح الدعوة' in pg.locator('.op').inner_text() and 'أم محمد' in pg.locator('.op').inner_text(), 'real Gulf invitation: the opener, with the guest\'s name')
    pg.locator('.op').click()
    pg.wait_for_timeout(2200)
    txt = pg.locator('.ig').inner_text()
    check('حيّاكم الله' in txt and 'محجوز لكم: ٣ أشخاص، طاولتك رقم ٥' in txt, 'real Gulf invitation: the welcome, seats and table', txt[:300])
    check(WED_GULF in txt and f'{WED_GULF}، الساعة ٩ مساءً' in txt, 'real Gulf invitation: the Gulf weekday and time on the page', WED_GULF)
    check('١٠:٣٠ مساءً' in pg.locator('.ig-prog').inner_text(), 'real Gulf invitation: the program in Gulf time')
    check('البث يبدأ ' + WED_GULF + '، الساعة ٩ مساءً' in txt, 'real Gulf invitation: the live card in Gulf words and time')
    no_egyptian(txt, 'real Gulf invitation')
    check('طقم دلّة' in txt and 'أحجزها' in txt, 'real Gulf invitation: the gift list in Gulf words')
    a = ask(pg, 'وين أوقف السيارة؟')
    check('جنب القاعة' in a, f'assistant: «وين أوقف السيارة؟» finds the parking answer ({a})')
    pg.locator('#rsvp button[aria-label="أكثر"]').click()
    pg.locator('#rsvp button[type=submit]').click()
    pg.wait_for_timeout(900)
    done = pg.locator('#rsvp-done').inner_text()
    check('انحفظ ردّك، شكرًا!' in done and 'ننتظركم، شخصين!' in done, 'real Gulf invitation: the reply in Gulf words', done)
    pas = pg.locator('#pass').inner_text()
    check('رمز الدخول' in pas and 'خذ صورة للشاشة' in pas and 'شخصين، طاولتك رقم ٥' in pas, 'real Gulf invitation: the entry pass in Gulf words', pas)
    st, h = api('host', q=f'&id={gulf_sid}&key={gulf_key}')
    r = (h.get('rsvps') or {}).get('g1') or {}
    check(r.get('s') == 'yes' and r.get('c') == 2, 'real Gulf invitation: the reply reaches the hosts', r)
    check(sideways(pg) <= 0, 'real Gulf invitation: no sideways scroll')
    shot(pg, 'gulf-real-pass', '#pass')
    check(pg.evaluate('document.title').startswith('زواج هيا وناصر'), 'real Gulf invitation: the title in Gulf words', pg.evaluate('document.title'))
    # save the date
    pg.goto(f'{B}/i/{gulf_sid}?std=1', wait_until='domcontentloaded')
    pg.wait_for_timeout(700)
    txt = pg.locator('.ig').inner_text()
    check('احفظوا الموعد' in txt and 'الدعوة الكاملة بتوصلكم قريب' in txt and 'الأربعاء' in txt and 'أضفها للتقويم' in txt, 'real Gulf invitation: «save the date» in Gulf words', txt[:200])
    pg.close()

    # a real Egyptian one, as before
    pg = page(ctx, 'real eg')
    pg.goto(f'{B}/i/{eg_sid}?g=g1#rsvp', wait_until='domcontentloaded')
    pg.wait_for_timeout(1200)
    txt = pg.locator('.ig').inner_text()
    check(WED_EG in txt and 'الساعة ٩ بالليل' in txt and 'أهلًا' in txt and 'معمول حسابك: ٣ أفراد، ترابيزتك رقم ٥' in txt, 'real Egyptian invitation: Egyptian as before', txt[:300])
    check(all(w in txt for w in ['هتشرّفنا؟', 'جاي إن شاء الله', 'ابعت ردّي', 'قايمة الهدايا', 'هحجزها']), 'real Egyptian invitation: the Egyptian words')
    check(not any(w in txt for w in ['تشرّفونا', 'حاضرين بإذن الله', 'مساءً', 'أحجزها', 'طاولتك']), 'real Egyptian invitation: no Gulf words')
    check('بكل الحب، بندعوكم لحفل زفاف' in pg.locator('.ig-cover .inv').inner_text(), 'real Egyptian invitation: the Egyptian line on the card')
    pg.locator('#rsvp button[aria-label="أكتر"]').click()
    pg.locator('#rsvp button[type=submit]').click()
    pg.wait_for_timeout(900)
    done = pg.locator('#rsvp-done').inner_text()
    check('اتسجّل ردّك، شكرًا!' in done and 'مستنيينكم، فردين!' in done, 'real Egyptian invitation: the reply as before', done)
    check('كود دخولك' in pg.locator('#pass').inner_text() and 'خد سكرين شوت عشان يبقى معاك' in pg.locator('#pass').inner_text(), 'real Egyptian invitation: the entry pass as before')
    pg.close()

    # postponed, then cancelled, in Gulf words
    api('news', {'id': off_sid, 'key': off_key, 'k': 'wait', 'note': 'ظروف عائلية'})
    pg = page(ctx, 'gulf postponed')
    pg.goto(f'{B}/i/{off_sid}#news', wait_until='domcontentloaded')
    pg.wait_for_timeout(1200)
    txt = pg.locator('.ig').inner_text()
    check('تأجّل الموعد' in txt and 'بنبلّغكم بالموعد الجديد أول ما يتحدد' in txt and 'الموعد الجديد قريبًا' in pg.locator('.ig-cover .inv').inner_text(), 'Gulf invitation postponed: in Gulf words', txt[:300])
    no_egyptian(txt, 'Gulf invitation postponed')
    api('news', {'id': off_sid, 'key': off_key, 'k': 'off', 'note': ''})
    pg.goto(f'{B}/i/{off_sid}', wait_until='domcontentloaded')
    pg.wait_for_timeout(900)
    txt = pg.locator('.ig').inner_text()
    check('تم إلغاء المناسبة' in txt and 'نعتذر منكم، اضطرينا نلغي المناسبة' in txt and 'ملكة نورة وبدر' in txt, 'Gulf invitation cancelled: in Gulf words', txt[:300])
    pg.close()

    # ---------------------------------------------------------------- the phone demo on the Gulf market pages
    pg = page(ctx, 'market pages')
    for mk, design in [('sa', 'najdi'), ('kw', 'pearl_sea'), ('ae', 'talli')]:
        pg.goto(f'{B}/{mk}.html', wait_until='domcontentloaded')
        pg.wait_for_timeout(600)
        pg.locator('#how').scroll_into_view_if_needed()
        pg.wait_for_timeout(700)
        src = pg.locator('.hm-demo iframe').get_attribute('src') if pg.locator('.hm-demo iframe').count() else ''
        check(src.startswith(f'/i?demo={design}'), f'{mk}.html: the phone demo opens a design of that country ({src})')
    pg.goto(f'{B}/', wait_until='domcontentloaded')
    pg.wait_for_timeout(600)
    pg.locator('#how').scroll_into_view_if_needed()
    pg.wait_for_timeout(700)
    src = pg.locator('.hm-demo iframe').get_attribute('src') if pg.locator('.hm-demo iframe').count() else ''
    check(src.startswith('/i?demo=velvet'), f'home page from Egypt: the phone demo as before ({src})')
    pg.close()

    check(not errs, 'no JS errors', errs[:5])
    br.close()

print(f'\n{len(fails)} failed' if fails else '\nall passed')
sys.exit(1 if fails else 0)
