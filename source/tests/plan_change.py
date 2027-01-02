"""A change of plans, end to end on the local server (node source/dev.mjs 8790).
Server: an edited date or place is remembered until the hosts announce it or say there's no need, editing it back forgets
it, announcing keeps what guests knew, a postponed or cancelled event has no date for guests, a new date brings it back,
a reply sent from a page that doesn't know the change is turned away, a cancelled event takes no replies, only the host's
key can do any of it, and who was told is kept per guest.
Guest page: old and new plan, one tap to confirm again (or not), declined guests pointed at the form, only the part that
moved, only the guest's own party, postponed, cancelled, English, and a page that was open while the plan changed.
«دعواتي»: the form, the panel with who was told and who confirmed again, the WhatsApp message in Egyptian, Gulf and English
with the right request for each guest, postponing, cancelling, bringing it back, the question after editing on the create
page, the demo, English, the admin's order card, and no sideways scrolling.
python3 source/tests/plan_change.py [screenshot_dir]"""
import hashlib
import json
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import date, timedelta
from urllib.parse import unquote
from playwright.sync_api import sync_playwright

B = 'http://127.0.0.1:8790'
PNG = 'data:image/png;base64,' + 'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=='
OUT = sys.argv[1] if len(sys.argv) > 1 else ''
TZ = 'Africa/Cairo'
fails = []
AR = '٠١٢٣٤٥٦٧٨٩'
MONTHS = ['يناير', 'فبراير', 'مارس', 'أبريل', 'مايو', 'يونيو', 'يوليو', 'أغسطس', 'سبتمبر', 'أكتوبر', 'نوفمبر', 'ديسمبر']


def check(what, ok, extra=''):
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


def day(n):
    return (date.today() + timedelta(days=n)).isoformat()


def ar_day(iso):
    y, m, d = map(int, iso.split('-'))
    return ''.join(AR[int(c)] for c in str(d)) + ' ' + MONTHS[m - 1]


D1, D2, D3 = day(40), day(47), day(61)
GUESTS = [{'id': 'g1', 'name': 'خالتو منى', 'phone': '01012345678', 'sentAt': 1}, {'id': 'g2', 'name': 'عمرو', 'phone': '01112345678', 'sentAt': 1},
          {'id': 'g3', 'name': 'دينا', 'phone': '01212345678', 'sentAt': 1}, {'id': 'g4', 'name': 'كريم', 'phone': '01512345678'}]
BASE = {'occ': 'wedding', 'n1': 'سلمى', 'n2': 'آدم', 'design': 'velvet', 'opener': 'none', 'date': D1, 'time': '20:00', 'venue': 'قاعة النيل', 'address': 'المعادي', 'album': True, 'lang': 'both', 'contact': '01090000000',
        'program': [{'time': '20:00', 'title': 'الزفّة'}], 'stream': 'https://www.youtube.com/live/x'}
n_sub = 0


def make(extra=None, guests=GUESTS, addons=None, reply=True):
    """A live invitation whose first guest said yes (3 people) and second said no."""
    global n_sub
    n_sub += 1
    if n_sub % 11 == 0:
        time.sleep(61)                                      # the server takes 12 orders a minute from one place
    inv = {**BASE, **(extra or {})}
    st, r = api('submit', {'inv': inv, 'pay': {'method': 'instapay', 'payer': 'test', 'amount': 100, 'cur': 'EGP', 'addons': addons or []}, 'proof': PNG})
    sid, key = r['id'], r['key']
    raw = json.loads(redis('GET', 't:inv:' + sid))
    raw['st'] = 'live'
    redis('SET', 't:inv:' + sid, json.dumps(raw))
    if guests:
        api('save', {'id': sid, 'key': key, 'guests': guests})
        if reply:
            api('rsvp', {'id': sid, 'gid': 'g1', 's': 'yes', 'c': 3, 'v': 0})
            api('rsvp', {'id': sid, 'gid': 'g2', 's': 'no', 'v': 0})
            time.sleep(0.02)
    return sid, key


def host(sid, key):
    return api('host', q=f'&id={sid}&key={key}')[1]


def put(sid, key, **kw):
    """Save the invitation's details the way the create page does."""
    d = host(sid, key)['data']
    d.update(kw)
    return api('save', {'id': sid, 'key': key, 'inv': d})[1]


# ---------------------------------------------------------------- the server
a, ak = make()
r = put(a, ak, message='أهلًا بيكم')
check('an edit that moves nothing is not a change of plans', r['prev'] is None and r['news'] is None, str(r))
r = put(a, ak, date=D2)
check('a moved date is remembered with what guests knew', r['prev'] and r['prev']['was']['date'] == D1 and r['news'] is None, str(r))
r = put(a, ak, venue='فندق سميراميس')
check('a second edit still remembers the first plan', r['prev'] and r['prev']['was']['date'] == D1 and r['prev']['was']['venue'] == 'قاعة النيل', str(r))
r = put(a, ak, date=D1, venue='قاعة النيل')
check('editing it back forgets it', r['prev'] is None, str(r))
put(a, ak, date=D2)
st, r = api('news', {'id': a, 'key': 'nope', 'k': 'moved'})
check("announcing needs the host's key", st == 403, str(st))
st, r = api('inv', q=f'&id={a}&g=g1')
check('guests see no notice before it is announced', st == 200 and r['news'] is None and r['data']['date'] == D2 and 'prev' not in r)
st, r = api('news', {'id': a, 'key': ak, 'k': 'skip'})
check('"no need" forgets the edit and keeps the new date', r['prev'] is None and r['news'] is None and r['data']['date'] == D2, str(r))
st, r = api('news', {'id': a, 'key': ak, 'k': 'moved'})
check('nothing moved: nothing to announce', st == 400 and r['error'] == 'same', f'{st} {r}')
put(a, ak, date=D3)
st, r = api('news', {'id': a, 'key': ak, 'k': 'moved', 'note': 'القاعة غيّرت ميعادنا'})
check('announcing the saved edit', st == 200 and r['news']['k'] == 'moved' and r['news']['was']['date'] == D2 and r['news']['note'] == 'القاعة غيّرت ميعادنا' and r['prev'] is None, str(r))
first_at = r['news']['at']
st, r = api('news', {'id': a, 'key': ak, 'k': 'moved', 'note': 'كلام تاني'})
check('new words for the same notice do not make it new', r['news']['at'] == first_at and r['news']['note'] == 'كلام تاني', str(r))
st, r = api('news', {'id': a, 'key': ak, 'k': 'moved', 'to': {'venue': 'نادي الجزيرة', 'time': '21:30', 'date': 'soon', 'map': 'https://maps.app.goo.gl/x'}})
check('a further change is a new notice on top of the current plan', r['news']['n'] == 2 and r['news']['at'] > first_at and r['news']['was']['date'] == D3 and r['data']['venue'] == 'نادي الجزيرة' and r['data']['time'] == '21:30' and r['data']['date'] == D3, str(r))
at2 = r['news']['at']
st, r = api('rsvp', {'id': a, 'gid': 'g3', 's': 'yes', 'c': 1, 'v': 0})
check("a reply from a page that doesn't know is turned away", st == 409 and r['error'] == 'news', f'{st} {r}')
st, r = api('rsvp', {'id': a, 'gid': 'g3', 's': 'yes', 'c': 1, 'v': at2})
check('a reply that knows the plan is kept', st == 200, str(st))
st, r = api('rsvp', {'id': a, 'gid': 'g4', 's': 'yes', 'c': 1})
check('a page from before this feature still works', st == 200, str(st))
api('save', {'id': a, 'key': ak, 'guests': [{**g, 'newsAt': 1765000000000 if g['id'] == 'g1' else 0} for g in GUESTS]})
kept = {g['id']: g.get('newsAt', 0) for g in host(a, ak)['guests']}
check('who was told is kept per guest', kept['g1'] == 1765000000000 and kept['g2'] == 0, str(kept))

w, wk = make()
st, r = api('news', {'id': w, 'key': wk, 'k': 'wait', 'note': 'ظروف عائلية'})
check('postponing', st == 200 and r['news']['k'] == 'wait' and r['news']['was']['date'] == D1, str(r))
st, r = api('inv', q=f'&id={w}')
check('a postponed event has no date for guests', r['data']['date'] == '' and r['data']['time'] == '' and r['news']['k'] == 'wait')
check('the hosts still see it', host(w, wk)['data']['date'] == D1)
html = urllib.request.urlopen(f'{B}/i/{w}').read().decode()
check('the WhatsApp preview says it is postponed', 'الميعاد اتأجل' in html and D1 not in html)
r = put(w, wk, venue='مكان تاني')
check('a new place alone does not end the postponement', r['news']['k'] == 'wait', str(r))
r = put(w, wk, date=D3)
check('setting a date on the create page ends it and is news by itself', r['news']['k'] == 'moved' and r['news']['from'] == 'wait' and r['news']['was']['date'] == D1 and r['prev'] is None, str(r))
api('news', {'id': w, 'key': wk, 'k': 'wait'})
st, r = api('news', {'id': w, 'key': wk, 'k': 'moved', 'to': {'date': D3}})
check('back on its old date is still news after a postponement', st == 200 and r['news']['from'] == 'wait', f'{st} {r}')

c, ck = make()
st, r = api('news', {'id': c, 'key': ck, 'k': 'off'})
st2, r2 = api('rsvp', {'id': c, 'gid': 'g3', 's': 'yes', 'c': 1, 'v': r['news']['at']})
check('a cancelled event takes no replies', st == 200 and st2 == 409, f'{st} {st2}')
html = urllib.request.urlopen(f'{B}/i/{c}').read().decode()
check('the WhatsApp preview says it is cancelled', 'المناسبة اتلغت' in html)
st, r = api('news', {'id': c, 'key': ck, 'k': 'clear'})
check('taking it back puts everything as it was', r['news'] is None and api('inv', q=f'&id={c}')[1]['data']['date'] == D1)
st, r = api('news', {'id': c, 'key': ck, 'k': 'party'})
check('an unknown kind is refused', st == 400, str(st))

SPLIT = {'split': {'l1': 'حفل النساء', 'l2': 'حفل الرجال', 'date': D2, 'time': '18:00', 'venue': 'مجلس العائلة', 'address': 'حولي', 'map': ''}}
sp, spk = make({**SPLIT, 'design': 'jalwa', 'occ': 'katb', 'lang': 'ar'}, [{'id': 'w1', 'name': 'نورة', 'phone': '0096590000001', 'party': 1, 'sentAt': 1}, {'id': 'm1', 'name': 'فهد', 'phone': '0096590000002', 'party': 2, 'sentAt': 1}, {'id': 'b1', 'name': 'أم خالد', 'phone': '', 'sentAt': 1}], reply=False)
st, r = api('news', {'id': sp, 'key': spk, 'k': 'moved', 'to': {'split': {'time': '19:00'}}})
check('the second party can move on its own', st == 200 and r['data']['split']['time'] == '19:00' and r['data']['split']['l2'] == 'حفل الرجال' and r['news']['was']['split']['time'] == '18:00', str(r))
vip, vipk = make(addons=['vip', 'video'])
st, r = api('news', {'id': vip, 'key': vipk, 'k': 'moved', 'to': {'date': D2}})
check('an invitation our team works on can change too', st == 200, str(st))


# ---------------------------------------------------------------- in a browser
with sync_playwright() as p:
    br = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    errs, sent = [], []

    def ctx_(**kw):
        x = br.new_context(**{**dict(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ar-EG', timezone_id=TZ), **kw})
        x.route('https://wa.me/**', lambda route: (sent.append(unquote(route.request.url)), route.fulfill(status=200, body='wa')))
        x.route('https://maps.google.com/**', lambda route: route.fulfill(status=200, body=''))
        return x

    def page(x):
        pg = x.new_page()
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.on('dialog', lambda d: d.accept())
        return pg

    wide = lambda pg: pg.evaluate('document.documentElement.scrollWidth - document.documentElement.clientWidth')

    def shot(pg, name, sel=None):
        if OUT:
            (pg.locator(sel).first if sel else pg).screenshot(path=f'{OUT}/{name}.png')

    # ---- guests
    m, mk = make({'map': ''})
    api('news', {'id': m, 'key': mk, 'k': 'moved', 'note': 'معلش على اللخبطة', 'to': {'date': D2, 'venue': 'فندق سميراميس', 'address': 'جاردن سيتي'}})
    pg = page(ctx_())
    pg.goto(f'{B}/i/{m}?g=g1#news', wait_until='networkidle')
    pg.wait_for_timeout(900)
    card = pg.locator('#news')
    txt = card.inner_text()
    check('guest: the card names what changed', 'الميعاد والمكان اتغيّروا' in txt, txt[:200])
    struck = ' '.join(card.locator('s').all_inner_texts())
    check('guest: the old plan is struck out', ar_day(D1) in struck and 'قاعة النيل' in struck, struck)
    check("guest: the new plan and the hosts' words", ar_day(D2) in txt and 'فندق سميراميس، جاردن سيتي' in txt and 'معلش على اللخبطة' in txt, txt)
    check('guest: whoever replied before is asked again', 'ردّك كان قبل التغيير' in txt)
    check('guest: the saved reply says it was before the change', 'رديت قبل التغيير' in pg.locator('#rsvp-done').inner_text())
    check('guest: the new date can go in the calendar', D2.replace('-', '') in (card.locator('a.ig-news__cal').get_attribute('href') or ''))
    shot(pg, 'guest-moved')
    card.locator('button', has_text='أيوه، لسه جاي').click()
    pg.wait_for_timeout(900)
    rs = host(m, mk)['rsvps']['g1']
    check('guest: one tap confirms again, with the same number of people', rs['s'] == 'yes' and rs['c'] == 3 and rs['at'] > host(m, mk)['news']['at'], str(rs))
    check('guest: and the question goes away', 'ردّك كان قبل التغيير' not in card.inner_text() and 'اتسجّل ردّك على الميعاد الجديد' in card.inner_text(), card.inner_text())
    check('guest: the reply below follows', 'مستنيينكم' in pg.locator('#rsvp-done').inner_text())
    check('guest: no sideways scrolling', wide(pg) <= 0, str(wide(pg)))
    pg.reload(wait_until='networkidle')
    pg.wait_for_timeout(700)
    check('guest: still confirmed after reloading', 'ردّك كان قبل التغيير' not in pg.locator('#news').inner_text())

    pg.goto(f'{B}/i/{m}?g=g2#news', wait_until='networkidle')
    pg.wait_for_timeout(700)
    check('guest who had declined: may think again', 'لو التغيير ده يناسبك' in pg.locator('#news').inner_text())
    pg.locator('#news button', has_text='غيّر ردّي').click()
    pg.wait_for_timeout(600)
    check('guest who had declined: the button opens the form', pg.locator('form#rsvp').count() == 1)
    pg.locator('.ig-opt', has_text='جاي إن شاء الله').click()
    pg.locator('form#rsvp button[type=submit]').click()
    pg.wait_for_timeout(800)
    check('guest who had declined: and can come after all', host(m, mk)['rsvps']['g2']['s'] == 'yes')
    pg.goto(f'{B}/i/{m}?g=g4', wait_until='networkidle')
    pg.wait_for_timeout(900)
    check('an invitation with no opening shows its details straight away', pg.locator('.ig-body').count() == 1)
    check('guest who never replied: told, not asked', pg.locator('#news').count() == 1 and pg.locator('.ig-news__q').count() == 0 and pg.locator('form#rsvp').count() == 1)
    check('the button on the cover says something changed', 'الميعاد والمكان اتغيّروا' in pg.locator('.ig-more').inner_text())

    # a guest on the public link, whose reply is only on their phone
    q, qk = make()
    pg.goto(f'{B}/i/{q}', wait_until='networkidle')
    pg.locator('form#rsvp input').first.fill('ضيف من اللينك العام')
    api('news', {'id': q, 'key': qk, 'k': 'moved', 'to': {'time': '21:30'}})
    pg.locator('form#rsvp button[type=submit]').click()
    pg.wait_for_timeout(500)
    check('open page: the reply is held back and the page says why', 'حصل تغيير في المناسبة' in pg.locator('form#rsvp').inner_text(), pg.locator('form#rsvp').inner_text()[-200:])
    pg.wait_for_timeout(3200)
    txt = pg.locator('#news').inner_text()
    check('open page: it loads again on the change', 'الساعة اتغيّرت' in txt and '٩:٣٠' in txt, txt)
    pg.locator('form#rsvp input').first.fill('ضيف من اللينك العام')
    pg.locator('form#rsvp button[type=submit]').click()
    pg.wait_for_timeout(700)
    check('open page: the reply goes through now', any(v.get('n') == 'ضيف من اللينك العام' for v in host(q, qk)['rsvps'].values()))
    time.sleep(0.05)
    api('news', {'id': q, 'key': qk, 'k': 'moved', 'to': {'venue': 'حديقة الأزهر'}})
    pg.goto(f'{B}/i/{q}?x=1#news', wait_until='networkidle')
    pg.wait_for_timeout(900)
    txt = pg.locator('#news').inner_text()
    check('public link: a reply kept on the phone is asked again too', 'المكان اتغيّر' in txt and 'ردّك كان قبل التغيير' in txt and 'الميعاد' not in txt, txt)
    check('only the place moved: no calendar button', pg.locator('.ig-news__cal').count() == 0)
    pg.locator('#news button', has_text='مش هقدر').click()
    pg.wait_for_timeout(800)
    check('public link: "can\'t make it" is one tap as well', all(v['s'] == 'no' for v in host(q, qk)['rsvps'].values() if v.get('n') == 'ضيف من اللينك العام'))

    # only the guest's own party
    pg.goto(f'{B}/i/{sp}?g=m1#news', wait_until='networkidle')
    pg.wait_for_timeout(700)
    t_m = pg.locator('#news').inner_text()
    pg.goto(f'{B}/i/{sp}?g=b1#news', wait_until='networkidle')
    pg.wait_for_timeout(700)
    t_b = pg.locator('#news').inner_text()
    check("two parties: the guest sees their own party's change (a Kuwaiti design: Gulf words)", 'تغيّر الوقت' in t_m and '٧' in t_m and 'مساءً' in t_m, t_m)
    check('two parties: invited to both, the one that moved is named', 'حفل الرجال' in t_b and 'حفل النساء' not in t_b, t_b)

    # postponed
    h_, hk = make()
    api('news', {'id': h_, 'key': hk, 'k': 'wait', 'note': 'ظروف عائلية'})
    pg.goto(f'{B}/i/{h_}?g=g1', wait_until='networkidle')
    pg.wait_for_timeout(900)
    body = pg.locator('.ig-body').inner_text()
    check('postponed: says so, with the old date struck out', 'الميعاد اتأجل' in body and ar_day(D1) in ' '.join(pg.locator('#news s').all_inner_texts()) and 'ظروف عائلية' in body, body[:300])
    check('postponed: the cover has no date', ar_day(D1) not in pg.locator('.inv').inner_text() and 'الميعاد الجديد هيتبلّغ قريب' in pg.locator('.inv').inner_text(), pg.locator('.inv').inner_text())
    check('postponed: no countdown, reply form, stream, schedule or calendar', pg.locator('.ig-count, form#rsvp, #rsvp-done, #live, .ig-prog').count() == 0 and 'تقويم' not in body, body[:400])
    shot(pg, 'guest-postponed', '#news')
    pg.locator('.ig-pill', has_text='English').click()
    pg.wait_for_timeout(400)
    check('postponed: in English too', 'The date is postponed' in pg.locator('#news').inner_text())
    pg.goto(f'{B}/i/{h_}?std=1', wait_until='networkidle')
    pg.wait_for_timeout(700)
    check('postponed: "save the date" opens the news instead', pg.locator('#news').count() == 1 and pg.locator('.ig-std').count() == 0)

    # cancelled
    api('news', {'id': h_, 'key': hk, 'k': 'off', 'note': 'وهنفرح سوا قريب'})
    pg.goto(f'{B}/i/{h_}?g=g1', wait_until='networkidle')
    pg.wait_for_timeout(900)
    txt = pg.locator('.ig').inner_text()
    check('cancelled: a quiet page with the apology', 'المناسبة اتلغت' in txt and 'بنعتذرلكم' in txt and 'وهنفرح سوا قريب' in txt, txt)
    check('cancelled: no opening, music, form or album', pg.locator('.op, audio, form, #album, .ig-count').count() == 0)
    shot(pg, 'guest-cancelled')

    # English invitation
    e_, ek = make({'lang': 'en', 'n1': 'Salma', 'n2': 'Adam', 'venue': 'Nile Hall', 'address': ''}, [{'id': 'e1', 'name': 'Sara', 'phone': '00447700900000', 'sentAt': 1}], reply=False)
    api('rsvp', {'id': e_, 'gid': 'e1', 's': 'maybe', 'v': 0})
    time.sleep(0.02)
    api('news', {'id': e_, 'key': ek, 'k': 'moved', 'to': {'date': D2}})
    pg.goto(f'{B}/i/{e_}?g=e1#news', wait_until='networkidle')
    pg.wait_for_timeout(700)
    txt = pg.locator('#news').inner_text()
    check('English invitation: in English', 'New date' in txt and 'You replied before the change' in txt and not re.search('[\u0600-\u06ff]', txt), txt)

    # ---- «دعواتي»
    d_, dk = make()
    x = ctx_()
    pg = page(x)
    pg.goto(f'{B}/dashboard#k={d_}.{dk}', wait_until='networkidle')
    pg.wait_for_timeout(1200)
    check('dashboard: a quiet line offers it', 'الميعاد أو المكان اتغيّر؟' in pg.locator('.nw-start').inner_text())
    shot(pg, 'dash-start', '.db-ov')
    pg.locator('.nw-start button').click()
    pg.wait_for_timeout(300)
    save = pg.locator('.nw .btn--block')
    check('form: nothing changed, nothing to save', save.is_disabled())
    pg.locator('.nw input[type=date]').first.fill(D2)
    pg.locator('.nw textarea').fill('القاعة غيّرت ميعادنا')
    check('form: no sideways scrolling', wide(pg) <= 0)
    shot(pg, 'dash-form')
    save.click()
    pg.wait_for_timeout(1500)
    pn = pg.locator('.nw-p')
    txt = pn.inner_text()
    check('panel: what changed', 'بلّغ ضيوفك بالتغيير' in txt and ar_day(D1) in txt and ar_day(D2) in txt and 'القاعة غيّرت ميعادنا' in txt, txt)
    check('panel: who knows the old plan', 'اللي وصلتهم الدعوة (٣)' in txt and 'أكدوا ويمكن (١)' in txt and 'كل المعزومين (٤)' in txt, txt)
    check('panel: nobody has confirmed the new date yet', 'محدش أكد بعد التغيير لسه' in txt, txt)
    check('the header shows the new date', ar_day(D2) in pg.locator('.db-head').inner_text())
    pn.locator('button', has_text='نص الرسالة').click()
    pv = pn.locator('pre').inner_text()
    check('message: Egyptian, old and new', pv.startswith('أهلًا خالتو منى') and 'حصل تغيير في فرح سلمى وآدم' in pv and 'الميعاد الجديد' in pv and ar_day(D2) in pv and 'بدل' in pv and ar_day(D1) in pv and 'القاعة غيّرت ميعادنا' in pv, pv)
    check('message: no line about the place, which did not move', 'المكان الجديد' not in pv and '📍' not in pv, pv)
    shot(pg, 'dash-panel', '.nw-p')
    pn.locator('button', has_text='ابعت التغيير').click()
    for _ in range(3):
        pg.wait_for_timeout(350)
        pg.locator('.modal .btn--gold').click()
    pg.wait_for_timeout(600)
    by = {k: next((s for s in sent if k in s.split('?')[0]), '') for k in ('201012345678', '201112345678', '201212345678')}
    check('message: whoever confirmed is asked to confirm again', 'ياريت تأكّد إنك لسه جاي' in by['201012345678'] and f'/i/{d_}?g=g1&s=wa#news' in by['201012345678'], by['201012345678'])
    check('message: whoever declined is asked to think again', 'لو الميعاد الجديد يناسبك' in by['201112345678'], by['201112345678'])
    check('message: whoever has not replied is asked to reply', 'أكّد حضورك من هنا' in by['201212345678'], by['201212345678'])
    pg.keyboard.press('Escape')
    pg.wait_for_timeout(1800)
    h1 = host(d_, dk)
    check('who was told is on the server', all(g.get('newsAt', 0) >= h1['news']['at'] for g in h1['guests'] if g['id'] != 'g4') and not next(g for g in h1['guests'] if g['id'] == 'g4').get('newsAt'))
    check('panel: everyone has been told', 'كلهم اتبلّغوا' in pn.inner_text(), pn.inner_text())
    check('panel: whoever was told but has not confirmed can be reminded', 'لسه مأكدوش تاني (١)' in pn.inner_text(), pn.inner_text())
    pg.locator('.db-tabs button', has_text='الضيوف').click()
    pg.wait_for_timeout(400)
    row = pg.locator('tr', has_text='خالتو منى')
    check('guest list: an old yes is marked', 'قبل التغيير' in row.inner_text() and 'اتبلّغ بالتغيير ✓' in row.inner_text(), row.inner_text())
    api('rsvp', {'id': d_, 'gid': 'g1', 's': 'yes', 'c': 3, 'v': h1['news']['at']})
    pg.reload(wait_until='networkidle')
    pg.wait_for_timeout(1200)
    check('panel: counts who confirmed again', 'أكدوا بعد التغيير ١ من ١' in pg.locator('.nw-p').inner_text(), pg.locator('.nw-p').inner_text())
    pg.locator('.nw-p button', has_text='شيل الإعلان').click()
    pg.wait_for_timeout(900)
    check('the notice comes down, the new date stays', host(d_, dk)['news'] is None and host(d_, dk)['data']['date'] == D2 and pg.locator('.nw-p').count() == 0)

    # postpone, cancel, and bring it back
    pg.locator('.nw-start button').click()
    pg.locator('.nw-k__i', has_text='اتأجلت').click()
    pg.locator('.nw .btn--block').click()
    pg.wait_for_timeout(1300)
    txt = pg.locator('.nw-p').inner_text()
    check('postponed: the panel and the header say so', 'بلّغ ضيوفك بالتأجيل' in txt and 'متأجلة' in pg.locator('.db-head').inner_text() and ar_day(D2) not in pg.locator('.db-head').inner_text(), txt)
    check('postponed: no story picture or "save the date" with the old date', pg.locator('.db-head', has_text='صورة للستوري').count() == 0 and pg.locator('.db-head', has_text='احفظ الميعاد').count() == 0)
    pg.locator('.nw-p button', has_text='نص الرسالة').click()
    pv = pg.locator('.nw-p pre').inner_text()
    check('postponed: the message', 'اتأجل' in pv and 'هنبعتلك الميعاد الجديد' in pv and '{' not in pv, pv)
    pg.locator('.db-tabs button', has_text='الضيوف').click()
    pg.wait_for_timeout(400)
    gl = pg.locator('section.db-main, .db').first.inner_text()
    check('postponed: the guest list sends no invitations or reminders', pg.locator('.db-bulk').count() == 0 and 'فإرسال الدعوة والتذكير واقف' in gl and 'ذكّر' not in gl and pg.locator('tr button', has_text='واتساب').count() == 0 and pg.locator('tr button', has_text='بلّغه بالتغيير').count() == 3, gl)
    shot(pg, 'dash-guests-held', '.scrollx')
    pg.locator('.db-tabs button', has_text='نظرة عامة').click()
    pg.wait_for_timeout(400)
    pg.locator('.nw-p button', has_text='نص الرسالة').click()
    pg.locator('.nw-p button', has_text='ابعت التأجيل').click()
    pg.wait_for_timeout(300)
    pg.locator('.modal .btn--gold').click()
    pg.wait_for_timeout(300)
    pg.keyboard.press('Escape')
    pg.wait_for_timeout(1500)
    pg.locator('.nw-p button', has_text='رجّع الدعوة').click()
    pg.wait_for_timeout(500)
    check('someone was told: putting it back goes through a date and a message', pg.locator('.nw input[type=date]').count() == 1 and host(d_, dk)['news']['k'] == 'wait')
    pg.locator('.nw .btn--block').click()
    pg.wait_for_timeout(1300)
    txt = pg.locator('.nw-p').inner_text()
    check('back on: the panel offers to send the date', 'بلّغ ضيوفك بالميعاد' in txt and host(d_, dk)['news'].get('from') == 'wait', txt)
    pg.locator('.nw-p button', has_text='نص الرسالة').click()
    pv = pg.locator('.nw-p pre').inner_text()
    check('back on: the message', 'اتحدد ميعاد فرح سلمى وآدم' in pv and ar_day(D2) in pv and 'قاعة النيل، المعادي' in pv, pv)
    pg.locator('.nw-p button', has_text='غيّر تاني').click()
    pg.locator('.nw-k__i', has_text='اتلغت').click()
    pg.locator('.nw .btn--block').click()
    pg.wait_for_timeout(1300)
    pg.locator('.nw-p button', has_text='نص الرسالة').click()
    pv = pg.locator('.nw-p pre').inner_text()
    check('cancelled: an apology with no link and no festive touch', 'اضطرينا نلغي' in pv and 'http' not in pv and '🤍' not in pv, pv)
    check('cancelled: nothing else is offered', pg.locator('.db-live, .db-eve').count() == 0 and 'ملغية' in pg.locator('.db-head').inner_text())
    check('dashboard: no sideways scrolling', wide(pg) <= 0)

    # Gulf wording, both parties
    pg.goto(f'{B}/dashboard#k={sp}.{spk}', wait_until='networkidle')
    pg.reload(wait_until='networkidle')
    pg.wait_for_timeout(1200)
    pg.locator('.nw-p button', has_text='نص الرسالة').click()
    pg.locator('.nw-p .chip', has_text='كل المعزومين').click()
    pv = pg.locator('.nw-p pre').inner_text()
    api('news', {'id': sp, 'key': spk, 'k': 'moved', 'to': {'date': D3, 'split': {'venue': 'صالة الراية'}}})
    pg.reload(wait_until='networkidle')
    pg.wait_for_timeout(1200)
    pg.locator('.nw-p button', has_text='ابعت التغيير').click()
    n0 = len(sent)
    for _ in range(3):
        pg.wait_for_timeout(300)
        pg.locator('.modal .btn--gold').click()
    pg.wait_for_timeout(500)
    wm, mn, both = (sent[n0:] + ['', '', ''])[:3]
    check('Gulf: the words', wm.split('text=')[-1].startswith('هلا نورة') and 'صار تغيير في كتب كتاب' in wm and 'الموعد الجديد' in wm and 'بدلًا من' in wm, wm)
    check('Gulf: each party hears about its own change', 'صالة الراية' not in wm and 'صالة الراية' in mn and 'الموعد الجديد' not in mn and 'حفل النساء · ' in both and 'حفل الرجال · ' in both, mn + '\n' + both)
    pg.keyboard.press('Escape')

    # editing the date on the create page asks the question
    f_, fk = make()
    pg.goto(f'{B}/dashboard#k={f_}.{fk}', wait_until='networkidle')
    pg.reload(wait_until='networkidle')
    pg.wait_for_timeout(1000)
    href = pg.locator('.db-head a', has_text='عدّل').get_attribute('href')
    pg.goto(B + href + '&step=3', wait_until='networkidle')
    pg.locator('.cr-fields input[type=date]').first.fill(D3)
    pg.locator('.cr-nav .btn--gold').click()
    pg.wait_for_timeout(400)
    pg.locator('button', has_text='احفظ التعديلات').click()
    pg.wait_for_timeout(900)
    box = pg.locator('.cr-tell')
    check('create page: a moved date asks whether to tell the guests', box.count() == 1 and ar_day(D1) in box.inner_text() and ar_day(D3) in box.inner_text(), box.inner_text() if box.count() else 'no box')
    check('create page: no sideways scrolling', wide(pg) <= 0)
    pg.wait_for_timeout(400)
    shot(pg, 'create-ask')
    box.locator('button', has_text='تعديل بسيط').click()
    pg.wait_for_timeout(700)
    check('create page: "just a small edit" tells nobody', host(f_, fk)['prev'] is None and host(f_, fk)['news'] is None and host(f_, fk)['data']['date'] == D3)
    pg.goto(B + href + '&step=3', wait_until='networkidle')
    pg.locator('.cr-fields input').nth(2).fill('فندق الماسة')
    pg.locator('.cr-nav .btn--gold').click()
    pg.wait_for_timeout(300)
    pg.locator('button', has_text='احفظ التعديلات').click()
    pg.wait_for_timeout(900)
    pg.goto(f'{B}/dashboard?id={href.split("id=")[1].split("&")[0]}', wait_until='networkidle')
    pg.wait_for_timeout(1000)
    nd = pg.locator('.nw-n')
    check('left unanswered, the dashboard asks', nd.count() == 1 and 'فندق الماسة' in nd.inner_text(), nd.inner_text() if nd.count() else 'no nudge')
    shot(pg, 'dash-nudge', '.nw-n')
    nd.locator('button', has_text='بلّغهم').click()
    pg.wait_for_timeout(1000)
    check('and announcing from there works', pg.locator('.nw-p').count() == 1 and host(f_, fk)['news']['was']['venue'] == 'قاعة النيل')

    # and «بلّغ ضيوفي» goes straight there
    b_, bk = make()
    pg.goto(f'{B}/dashboard#k={b_}.{bk}', wait_until='networkidle')
    pg.reload(wait_until='networkidle')
    pg.wait_for_timeout(1000)
    href = pg.locator('.db-head a', has_text='عدّل').get_attribute('href')
    pg.goto(B + href + '&step=3', wait_until='networkidle')
    pg.locator('.cr-fields input[type=time]').first.fill('18:30')
    pg.locator('.cr-nav .btn--gold').click()
    pg.wait_for_timeout(300)
    pg.locator('button', has_text='احفظ التعديلات').click()
    pg.wait_for_timeout(900)
    pg.bring_to_front()                                     # a tab behind the WhatsApp ones doesn't animate its scrolling
    pg.locator('.cr-tell button', has_text='بلّغ ضيوفي').click()
    pg.wait_for_timeout(3200)
    box = pg.locator('.nw-p').bounding_box() if pg.locator('.nw-p').count() else None
    check('create page: "tell my guests" opens the panel, clear of the header, with the message ready', bool(box) and 60 < box['y'] < 400 and host(b_, bk)['news']['k'] == 'moved', str(box))
    shot(pg, 'dash-after-create')

    # the demo
    pg = page(ctx_())
    pg.goto(B + '/dashboard', wait_until='networkidle')
    if pg.locator('.db-empty').count() == 0:
        pg.wait_for_timeout(600)
        if pg.locator('.nw-start').count():
            pg.locator('.nw-start button').click()
            pg.locator('.nw input[type=date]').first.fill(D2)
            pg.locator('.nw .btn--block').click()
            pg.wait_for_timeout(600)
            check('demo: works without a server', pg.locator('.nw-p').count() == 1)

    # English dashboard
    pg = page(ctx_(locale='en-GB', timezone_id='Europe/London'))
    pg.add_init_script("Object.defineProperty(navigator, 'webdriver', { get: () => false }); localStorage.setItem('talla.lang', 'en')")
    g_, gk = make({'lang': 'en', 'n1': 'Salma', 'n2': 'Adam', 'venue': 'Nile Hall', 'address': ''}, [{'id': 'e1', 'name': 'Sara', 'phone': '00447700900000', 'sentAt': 1}], reply=False)
    api('rsvp', {'id': g_, 'gid': 'e1', 's': 'yes', 'c': 2, 'v': 0})
    pg.goto(f'{B}/dashboard#k={g_}.{gk}', wait_until='networkidle')
    pg.wait_for_timeout(1200)
    arabic = lambda s: re.findall('[\u0600-\u06ff][\u0600-\u06ff ،؟!.]*', s)
    left = arabic(pg.locator('.nw-start').inner_text())
    pg.locator('.nw-start button').click()
    for kind in (1, 2, 0):
        pg.locator('.nw-k__i').nth(kind).click()
        pg.wait_for_timeout(150)
        left += arabic(pg.locator('.nw').inner_text()) + arabic(' '.join(pg.eval_on_selector_all('.nw [placeholder]', 'l => l.map((e) => e.placeholder)')))
    pg.locator('.nw input[type=date]').first.fill(D2)
    pg.locator('.nw .btn--block').click()
    pg.wait_for_timeout(1300)
    pg.locator('.nw-p button[aria-expanded]').click()
    pg.wait_for_timeout(200)
    left += arabic(pg.locator('.nw-p').inner_text())
    pv = pg.locator('.nw-p pre').inner_text()
    check('English: the form and the panel', not left, str(left[:8]))
    check('English: the message', pv.startswith('Hello Sara') and "change of plans for Salma & Adam's wedding" in pv and 'New date' in pv and 'instead of' in pv and 'let us know you can still come' in pv, pv)
    shot(pg, 'dash-english', '.nw-p')

    # the admin's order card
    tok = 'planchangeadmin' + 'x' * 25
    redis('SET', 't:usr:plan@talla.test', json.dumps({'email': 'plan@talla.test', 'name': 'اختبار', 'role': 'staff', 'created': 1, 'off': False}))
    redis('SET', 't:ses:' + hashlib.sha256(tok.encode()).hexdigest(), 'plan@talla.test')
    ad = page(ctx_())
    key = re.search(r"TOKEN_KEY = '([^']+)'", open(__file__.replace('tests/plan_change.py', 'app/adminkit.jsx'), encoding='utf8').read()).group(1)
    ad.add_init_script(f"localStorage.setItem('{key}', '{tok}')")
    ad.goto(B + '/admin#orders', wait_until='networkidle')
    ad.wait_for_timeout(900)
    allb = ad.locator('.chips button', has_text='الكل').first
    if allb.count():
        allb.click()
        ad.wait_for_timeout(400)
    tags = ' '.join(ad.locator('.ak-order__top').all_inner_texts())
    ad.locator('.ak-order', has_text='الميعاد أو المكان اتغيّر').first.scroll_into_view_if_needed()
    shot(ad, 'admin-card')
    check('admin: the order card shows a change of plans', 'الميعاد أو المكان اتغيّر' in tags and 'ملغية' in tags, tags[:300])

    check('no JS errors', not errs, '; '.join(errs[:4]))
    br.close()

print('\n' + ('ALL OK' if not fails else f'{len(fails)} FAILED: ' + ' | '.join(fails)))
sys.exit(1 if fails else 0)
