"""The hand work behind paid add-ons («الخدمات»), end to end on a fresh local server (node source/dev.mjs 8790), with a
stand-in push service on a free local port.
Server: only the team (owner or staff) moves an add-on along; it has to be one the invitation has (at checkout, or bought
later and switched on), a known status, on a live invitation; the note is trimmed, capped at 240 and kept when left out;
the team sees who updated it, the hosts never do; the hosts' phones hear once when it's delivered, in their language, and
again only after it was reopened, and not at all once the event is over.
Admin, on a phone and a desktop: the home alert line and the daily summary, the new tab after «الطلبات», its counts, what's
still to do by the event (passed ones on top, flagged), the countdown and change-of-plans badges, the status buttons and
the note, who updated it, the WhatsApp message for each status and the invitation link, a card moving to «اتسلّمت».
«دعواتي»: a line for every add-on (not started: for its first 30 days and until the event is over; being worked on;
delivered, gone 30 days after delivery) and the heading when nothing is left to add, in Arabic and English, with no
sideways scrolling on a phone.
python3 source/tests/addon_work.py [base_url] [screenshot_dir]   (or TALLA_BASE=http://127.0.0.1:8794)"""
import base64
import datetime
import hashlib
import http.server
import json
import os
import re
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from cryptography.hazmat.primitives import hashes, hmac, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ARGS = sys.argv[1:]
B = next((a for a in ARGS if a.startswith('http')), os.environ.get('TALLA_BASE', 'http://127.0.0.1:8790')).rstrip('/')
OUT = next((a for a in ARGS if not a.startswith('http')), '/tmp/addon_work')
os.makedirs(OUT, exist_ok=True)
PNG = 'data:image/png;base64,' + 'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=='
AR = re.compile('[؀-ۿ]')
ADDONS = ['vip', 'custom', 'video', 'domain']
fails = []


def check(name, cond, extra=''):
    print(('ok   ' if cond else 'FAIL ') + name, '' if cond else extra, flush=True)
    if not cond:
        fails.append(name)


# ---------------------------------------------------------------- a stand-in push service
got = []


class Push(http.server.BaseHTTPRequestHandler):
    def do_POST(self):
        got.append((self.path, self.rfile.read(int(self.headers.get('Content-Length', 0)))))
        self.send_response(201)
        self.end_headers()

    def log_message(self, *a):
        pass


srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Push)
PUSH = 'http://127.0.0.1:%d' % srv.server_address[1]
threading.Thread(target=srv.serve_forever, daemon=True).start()
b64e = lambda b: base64.urlsafe_b64encode(b).decode().rstrip('=')


def hm(key, data):
    h = hmac.HMAC(key, hashes.SHA256())
    h.update(data)
    return h.finalize()


class Device:
    def __init__(self, path):
        self.k, self.auth, self.path = ec.generate_private_key(ec.SECP256R1()), os.urandom(16), path
        self.pub = self.k.public_key().public_bytes(serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint)
        self.sub = {'endpoint': PUSH + path, 'keys': {'p256dh': b64e(self.pub), 'auth': b64e(self.auth)}}

    def inbox(self):
        """Every message this device received since the last look, decrypted."""
        out = []
        for path, body in [g for g in got if g[0] == self.path]:
            salt, as_pub, ct = body[:16], body[21:86], body[86:]
            secret = self.k.exchange(ec.ECDH(), ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), as_pub))
            prk = hm(salt, hm(hm(self.auth, secret), b'WebPush: info\x00' + self.pub + as_pub + b'\x01'))
            pt = AESGCM(hm(prk, b'Content-Encoding: aes128gcm\x00\x01')[:16]).decrypt(hm(prk, b'Content-Encoding: nonce\x00\x01')[:12], ct, None)
            out.append(json.loads(pt[:-1]))
        got[:] = [g for g in got if g[0] != self.path]
        return out


# ---------------------------------------------------------------- the server
def redis(*cmd):
    r = urllib.request.urlopen(urllib.request.Request(B + '/__redis', json.dumps(list(cmd)).encode(), {'Content-Type': 'application/json'}))
    return json.loads(r.read())['result']


def api(a, body=None, tok=None, q=''):
    h = {'Content-Type': 'application/json'}
    if tok:
        h['Authorization'] = 'Bearer ' + tok
    req = urllib.request.Request(f'{B}/api/t?a={a}{q}', json.dumps(body).encode() if body is not None else None, h, method='POST' if body is not None else 'GET')
    try:
        r = urllib.request.urlopen(req)
        return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b'{}')


def session(email, role, name):
    tok = 'T' + os.urandom(20).hex()
    redis('SET', 't:usr:' + email, json.dumps({'email': email, 'name': name, 'role': role, 'salt': 'x', 'ph': 'x', 'created': 1}))
    redis('SET', 't:ses:' + hashlib.sha256(tok.encode()).hexdigest(), email)
    return tok


def work_of(sid, k):
    return ([z for z in api('orders', tok=staff)[1]['orders'] if z['id'] == sid][0].get('work') or {}).get(k) or {}


def unthrottle():
    # orders and add-on purchases share a per-minute limit; this test makes many in one minute
    m = int(time.time() * 1000) // 60000
    for k in (m - 1, m, m + 1):
        redis('DEL', f't:rl:submit:ip:{k}')


today = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=2)).date()  # Cairo, like the admin
day = lambda n: (today + datetime.timedelta(days=n)).isoformat()
owner = session('owner-work@example.com', 'owner', 'سامي')
staff = session('staff-work@example.com', 'staff', 'منى')
partner = session('partner-work@example.com', 'partner', 'شريك')
api('setconfig', {'auto': False}, owner)


def make(occ, n1, n2, date, addons, live=True, payer='Test payer', phone='01000000000'):
    unthrottle()
    inv = {'occ': occ, 'n1': n1, 'n2': n2, 'design': 'jawab', 'date': date, 'time': '20:00', 'venue': 'قاعة النيل', 'lang': 'ar'}
    st, r = api('submit', {'inv': inv, 'proof': PNG, 'pay': {'method': 'instapay', 'payer': payer, 'phone': phone, 'amount': 765, 'cur': 'EGP', 'addons': addons}})
    assert st == 200, (st, r)
    if live:
        api('decide', {'id': r['id'], 'action': 'approve'}, owner)
    return r['id'], r['key']


A, akey = make('engage', 'مريم', 'يوسف', day(1), ['custom', 'video'], payer='Mariam', phone='01011112222')
unthrottle()
api('more', {'id': A, 'key': akey, 'ids': ['vip'], 'proof': PNG, 'pay': {'method': 'vf', 'payer': 'يوسف', 'phone': '01033334444', 'amount': 1499, 'cur': 'EGP'}})
api('mdecide', {'id': A, 'n': 1, 'action': 'approve'}, staff)          # the VIP team, bought later
Bw, bkey = make('wedding', 'سلمى', 'آدم', day(-2), ['vip'])              # the event was two days ago
C, ckey = make('katb', 'نور', 'عمر', day(20), ['domain'])
api('news', {'id': C, 'key': ckey, 'k': 'moved', 'to': {'date': day(12)}})
D, dkey = make('engage', 'هنا', 'كريم', day(5), ['video'], live=False)  # still waiting for its transfer check
E, ekey = make('bday', 'ملك', '', day(3), ['video'])
F, fkey = make('sebou', 'يونس', '', day(0), ['custom'])
G, gkey = make('henna', 'سلمى', '', day(9), ['video'])
api('news', {'id': G, 'key': gkey, 'k': 'wait'})                        # postponed, no date for now
I, ikey = make('wedding', 'ليلى', 'حسن', day(30), ADDONS)               # every add-on, at checkout

st, r = api('work', {'id': A, 'k': 'video', 'st': 'doing'})
check('no admin: 403', st == 403, str(st))
st, r = api('work', {'id': A, 'k': 'video', 'st': 'doing'}, partner)
check('a partner account: 403', st == 403, str(st))
st, r = api('work', tok=owner, q=f'&id={A}&k=video&st=doing')
check('a change is a POST', st == 405, str(st))
st, r = api('work', {'id': A, 'k': 'domain', 'st': 'doing'}, owner)
check('an add-on the invitation does not have: 400', st == 400, str(st))
st, r = api('work', {'id': A, 'k': 'bogus', 'st': 'doing'}, owner)
check('an unknown add-on: 400', st == 400, str(st))
st, r = api('work', {'id': A, 'k': 'video', 'st': 'finished'}, owner)
check('an unknown status: 400', st == 400, str(st))
st, r = api('work', {'id': D, 'k': 'video', 'st': 'doing'}, owner)
check('an invitation that is not live: 409', st == 409, str(st))

phone, en_phone = Device('/host/phone'), Device('/host/en')
api('hpush', {'id': A, 'key': akey, 'sub': phone.sub})
api('hpush', {'id': A, 'key': akey, 'sub': en_phone.sub, 'en': True})
st, r = api('work', {'id': A, 'k': 'video', 'st': 'doing', 'note': '  هيوصلك بكرة  '}, staff)
w = (r.get('work') or {}).get('video') or {}
check('staff can move it along; the note is trimmed and who did it is kept', st == 200 and w.get('st') == 'doing' and w.get('note') == 'هيوصلك بكرة' and w.get('by') == 'منى' and abs(w.get('at', 0) / 1000 - time.time()) < 120, json.dumps(w, ensure_ascii=False))
check('being worked on is not an alert', not phone.inbox() and not en_phone.inbox())
st, r = api('work', {'id': A, 'k': 'video', 'st': 'done'}, owner)
w = r['work']['video']
check('a note left out stays as it was', st == 200 and w['st'] == 'done' and w['note'] == 'هيوصلك بكرة' and w['by'] == 'سامي', json.dumps(w, ensure_ascii=False))
m, e = phone.inbox(), en_phone.inbox()
check('delivered: the hosts hear it, with the note and the overview link', len(m) == 1 and m[0]['title'] == 'فيديو الستوري جاهز' and m[0]['body'] == 'هيوصلك بكرة' and m[0]['url'] == f'/dashboard?id={A}&tab=ov' and m[0]['tag'] == f'w-{A}-video' and m[0]['lang'] == 'ar', m)
check('an English phone gets English', len(e) == 1 and e[0]['title'] == 'Your story video is ready' and e[0]['body'] == 'هيوصلك بكرة' and e[0]['lang'] == 'en', e)
st, r = api('work', {'id': A, 'k': 'video', 'st': 'done', 'note': 'الفيديو اتبعتلك على الواتساب'}, owner)
check('delivered once more (a new note): no second alert', st == 200 and r['work']['video']['note'] == 'الفيديو اتبعتلك على الواتساب' and not phone.inbox() and not en_phone.inbox())
api('work', {'id': A, 'k': 'custom', 'st': 'done'}, owner)
m, e = phone.inbox(), en_phone.inbox()
check('with no note, the alert says to open the invitation', len(m) == 1 and m[0]['title'] == 'تصميمكم المخصوص جاهز' and m[0]['body'] == 'افتح دعوتك تشوف التفاصيل.' and m[0]['tag'] == f'w-{A}-custom' and len(e) == 1 and e[0]['title'] == 'Your custom design is ready' and e[0]['body'] == 'Open your invitation to see the details.', [m, e])
st, r = api('work', {'id': A, 'k': 'custom', 'st': 'doing', 'note': 'المصمم هيبعتلك أول شكل بكرة'}, staff)
check('reopened: quiet', st == 200 and r['work']['custom']['st'] == 'doing' and not phone.inbox())
api('work', {'id': A, 'k': 'vip', 'st': 'done', 'note': 'كلّمنا ٤٠ ضيف'}, staff)
m = phone.inbox()
en_phone.inbox()
check('the VIP team bought later', len(m) == 1 and m[0]['title'] == 'فريقنا خلّص مكالمات ضيوفكم' and m[0]['body'] == 'كلّمنا ٤٠ ضيف', m)
api('work', {'id': A, 'k': 'vip', 'st': 'todo', 'note': ''}, staff)
api('work', {'id': A, 'k': 'vip', 'st': 'done'}, staff)
m = phone.inbox()
en_phone.inbox()
check('reopened and delivered again: heard again', len(m) == 1 and m[0]['title'] == 'فريقنا خلّص مكالمات ضيوفكم' and m[0]['body'] == 'افتح دعوتك تشوف التفاصيل.', m)
st, r = api('work', {'id': A, 'k': 'vip', 'st': 'todo'}, staff)
check('back to not started, quietly', st == 200 and r['work']['vip']['st'] == 'todo' and not phone.inbox())

st, r = api('work', {'id': E, 'k': 'video', 'st': 'doing', 'note': 'ن' * 300}, owner)
check('a long note is cut at 240', st == 200 and len(r['work']['video']['note']) == 240)
st, r = api('work', {'id': E, 'k': 'video', 'st': 'doing', 'note': '   '}, owner)
check('an empty note clears it', st == 200 and r['work']['video']['note'] == '')
unthrottle()
st, r = api('more', {'id': E, 'key': ekey, 'ids': ['vip'], 'proof': PNG, 'pay': {'method': 'instapay', 'payer': 'ملك', 'phone': '01055556666', 'amount': 1499, 'cur': 'EGP'}})
check('buying more answers the hosts without who on the team did what', st == 200 and 'video' in (r.get('work') or {}) and all(set(v) == {'st', 'at', 'note'} for v in r['work'].values()), json.dumps(r.get('work'), ensure_ascii=False))
st, r = api('work', {'id': E, 'k': 'vip', 'st': 'doing'}, owner)
check('an add-on whose transfer is still being checked: 400', st == 400, str(st))

st, h = api('host', q=f'&id={A}&key={akey}')
hw = h.get('work') or {}
check('the hosts see each of their add-ons: status, time and note only', st == 200 and set(hw) == {'video', 'custom', 'vip'} and all(set(v) == {'st', 'at', 'note'} for v in hw.values()) and hw['video']['note'] == 'الفيديو اتبعتلك على الواتساب' and hw['custom']['st'] == 'doing', json.dumps(hw, ensure_ascii=False))
check('and no team name anywhere in what the hosts get', 'منى' not in json.dumps(h, ensure_ascii=False) and 'سامي' not in json.dumps(h, ensure_ascii=False))
st, o = api('orders', tok=staff)
oa = [z for z in o['orders'] if z['id'] == A][0]
check('the admin orders carry the work, with who did it', oa['work']['video']['by'] == 'سامي' and oa['work']['custom']['by'] == 'منى' and oa['work']['custom']['note'] == 'المصمم هيبعتلك أول شكل بكرة')

dev_i = Device('/host/i')
api('hpush', {'id': I, 'key': ikey, 'sub': dev_i.sub})
api('work', {'id': I, 'k': 'domain', 'st': 'done', 'note': 'talla.app/laila-hassan'}, owner)
m = dev_i.inbox()
check('your own link', len(m) == 1 and m[0]['title'] == 'لينك باسمكم جاهز' and m[0]['body'] == 'talla.app/laila-hassan' and m[0]['tag'] == f'w-{I}-domain', m)
api('work', {'id': I, 'k': 'vip', 'st': 'doing', 'note': 'بنكلّم الضيوف من النهارده'}, staff)
api('work', {'id': I, 'k': 'video', 'st': 'done', 'note': 'من زمان'}, owner)
dev_i.inbox()
raw = json.loads(redis('GET', 't:inv:' + I))
raw['work']['video']['at'] -= 31 * 86400 * 1000                         # delivered a month ago
redis('SET', 't:inv:' + I, json.dumps(raw))

dev_b = Device('/host/b')
api('hpush', {'id': Bw, 'key': bkey, 'sub': dev_b.sub})
st, r = api('work', {'id': Bw, 'k': 'vip', 'st': 'done'}, owner)
check('delivered after the event: saved, but no alert (it would come too late to matter)', st == 200 and r['work']['vip']['st'] == 'done' and not dev_b.inbox())
raw = json.loads(redis('GET', 't:inv:' + Bw))
raw.pop('work', None)                                                   # back to not started, for the tab below
redis('SET', 't:inv:' + Bw, json.dumps(raw))
raw = json.loads(redis('GET', 't:inv:' + C))
raw['paidAt'] -= 31 * 86400 * 1000                                      # switched on a month ago, never started
redis('SET', 't:inv:' + C, json.dumps(raw))

# what the tab should count, worked out here from the orders themselves
st, o = api('orders', tok=owner)
def owned(z):
    ids = ((z.get('pay') or {}).get('addons') or []) + [i for x in z.get('extras') or [] if x.get('st') == 'ok' or (x.get('st') == 'pending' and x.get('auto')) for i in x.get('ids') or []]
    return [k for k in ADDONS if k in ids]
items = [(z, k) for z in o['orders'] if z['status'] == 'live' for k in owned(z)]
n_open = sum(1 for z, k in items if ((z.get('work') or {}).get(k) or {}).get('st') != 'done')
n_done = len(items) - n_open
print(f'     ({n_open} still to do, {n_done} delivered)')

# ---------------------------------------------------------------- the admin, on a phone and a desktop
from playwright.sync_api import sync_playwright
NAME = {'vip': 'فريق VIP', 'custom': 'تصميم مخصوص', 'video': 'فيديو الستوري', 'domain': 'لينك باسمكم'}
WANT = [('فرح سلمى وآدم', 'vip', 'عدّت', True), ('سبوع يونس', 'custom', 'النهارده', True), ('خطوبة مريم ويوسف', 'vip', 'بكرة', True), ('خطوبة مريم ويوسف', 'custom', 'بكرة', True),
        ('عيد ميلاد ملك', 'video', 'بعد ٣ أيام', True), ('كتب كتاب نور وعمر', 'domain', 'بعد ١٢ يوم', False), ('فرح ليلى وحسن', 'vip', 'بعد ٣٠ يوم', False), ('فرح ليلى وحسن', 'custom', 'بعد ٣٠ يوم', False), ('حنّة سلمى', 'video', None, False)]
CARDS = """els => els.map((e) => ({ k: e.querySelector('h3').textContent, t: e.querySelector('.ak-work__inv b').textContent, d: e.querySelector('.ak-work__inv span').textContent,
  badges: [...e.querySelectorAll('header .ak-st')].map((b) => [b.textContent, b.className]), late: e.classList.contains('ak-work--late'),
  on: [...e.querySelectorAll('[aria-pressed=true]')].map((b) => b.textContent), note: e.querySelector('input').value, at: (e.querySelector('.ak-work__at') || {}).textContent || '',
  wa: (e.querySelector('a.btn[href^="https://wa.me"]') || {}).href || '', open: e.querySelector('a[href^="/i/"]').getAttribute('href'), kv: e.querySelector('.ak-kv').innerText }))"""
wide = lambda pg: pg.evaluate('document.documentElement.scrollWidth - document.documentElement.clientWidth')
watext = lambda href: urllib.parse.unquote(href.split('?text=')[1]) if '?text=' in href else ''
errs = []
with sync_playwright() as p:
    br = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])

    def ctx_of(**kw):
        c = br.new_context(**{**dict(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ar-EG', timezone_id='Africa/Cairo'), **kw})
        c.route('https://**', lambda r: r.abort())
        return c

    def admin(**kw):
        c = ctx_of(**kw)
        c.add_init_script("localStorage.setItem('talla.atok', %s)" % json.dumps(owner))
        pg_ = c.new_page()
        pg_.on('pageerror', lambda e: errs.append(f'admin pageerror {e}'))
        return c, pg_

    actx, ap = admin()
    ap.goto(B + '/admin', wait_until='networkidle')
    ap.wait_for_selector('.ak-alert')
    line = ap.locator('.ak-alert button', has_text='خدمة مدفوعة لسه محتاجة شغل')
    txt = line.inner_text() if line.count() else ''
    pill = line.locator('.ak-st')
    check('home: one alert line with what is still to do', line.count() == 1 and txt.startswith(f'{n_open} خدمة مدفوعة لسه محتاجة شغل'), txt)
    check('with the soonest one flagged: an event already passed', pill.count() == 1 and pill.inner_text() == 'فيه مناسبة عدّت' and 'ak-st--rejected' in pill.get_attribute('class'), pill.inner_text() if pill.count() else '')
    summ = watext(ap.locator('.ak-today a').get_attribute('href'))
    check('the daily summary counts them', f'خدمات محتاجة شغل: {n_open}' in summ, summ[-160:])
    check('home: no sideways scrolling on a phone', wide(ap) <= 0, str(wide(ap)))
    ap.screenshot(path=f'{OUT}/admin-home-phone.png')
    line.click()
    ap.wait_for_selector('.ak-work')
    ap.wait_for_timeout(300)
    check('the line opens the tab', ap.evaluate('location.hash') == '#work' and ap.locator('.ak-head h1').inner_text() == 'الخدمات')
    chips = ap.locator('.ak-main > .chips button').all_inner_texts()
    check('counts: still to do, delivered, all', chips == [f'محتاجة شغل ({n_open})', f'اتسلّمت ({n_done})', f'الكل ({n_open + n_done})'], str(chips))
    cs = ap.eval_on_selector_all('.ak-work', CARDS)
    got_order = [(c['t'], c['k']) for c in cs]
    check('still to do, by the event: passed first, then the soonest; postponed last', got_order == [(t_, NAME[k]) for t_, k, _, _ in WANT], json.dumps(got_order, ensure_ascii=False))
    for c, (t_, k, cd, late) in zip(cs, WANT):
        bs = [b for b, _ in c['badges']]
        red = any('ak-st--rejected' in cls for b, cls in c['badges'] if b == cd)
        ok = (cd in bs if cd else not any(b.startswith('بعد') or b in ('بكرة', 'النهارده', 'عدّت') for b in bs)) and red == late and c['late'] == late
        check(f'{t_} · {NAME[k]}: «{cd or "no date"}»{" in red" if late else ""}', ok, json.dumps(c, ensure_ascii=False))
    by = {(c['t'], c['k']): c for c in cs}
    c = by[('كتب كتاب نور وعمر', 'لينك باسمكم')]
    check('a change of plans shows on the card', any(b == 'الميعاد أو المكان اتغيّر' for b, _ in c['badges']))
    c = by[('حنّة سلمى', 'فيديو الستوري')]
    check('a postponed one says so, with the old date', any(b == 'متأجلة' for b, _ in c['badges']) and c['d'].startswith('كانت '), json.dumps(c, ensure_ascii=False))
    c = by[('خطوبة مريم ويوسف', 'فريق VIP')]
    check('bought later: who paid for it, their number and when', 'يوسف' in c['kv'] and '01033334444' in c['kv'] and 'بعد ما الدعوة اشتغلت' in c['kv'], c['kv'])
    check('not started: «لسه», and a WhatsApp message to start', c['on'] == ['لسه'] and c['wa'].startswith('https://wa.me/201033334444?text=') and 'أهلًا يوسف، معاك طلّة. خدمة فريق VIP اتفعّلت على خطوبة مريم ويوسف' in watext(c['wa']), json.dumps(c, ensure_ascii=False))
    c = by[('خطوبة مريم ويوسف', 'تصميم مخصوص')]
    check('at checkout: the order payer and number', 'Mariam' in c['kv'] and '01011112222' in c['kv'] and 'مع الدعوة' in c['kv'], c['kv'])
    check('being worked on: pressed, with the note and who updated it last', c['on'] == ['شغالين عليها'] and c['note'] == 'المصمم هيبعتلك أول شكل بكرة' and c['at'].startswith('آخر تحديث') and c['at'].endswith('· منى'), json.dumps(c, ensure_ascii=False))
    check('its WhatsApp message says it is in progress', c['wa'].startswith('https://wa.me/201011112222?text=') and 'بنشتغل دلوقتي على التصميم المخصوص لـخطوبة مريم ويوسف' in watext(c['wa']), watext(c['wa']))
    check('and the invitation opens as a preview', c['open'] == f'/i/{A}?p=1')
    check('services: no sideways scrolling on a phone', wide(ap) <= 0, str(wide(ap)))
    ap.screenshot(path=f'{OUT}/admin-work-phone.png')

    # a note and a status, saved together; the card updates in place
    card = ap.locator('.ak-work').nth(1)
    card.locator('input').fill('بدأنا في التصميم')
    check('an edited note can be saved on its own', card.get_by_role('button', name='احفظ الملحوظة').count() == 1)
    card.get_by_role('button', name='شغالين عليها').click()
    ap.wait_for_timeout(700)
    w = work_of(F, 'custom')
    check('the status goes to the server with the note', w.get('st') == 'doing' and w.get('note') == 'بدأنا في التصميم' and w.get('by') == 'سامي', json.dumps(w, ensure_ascii=False))
    c = ap.eval_on_selector_all('.ak-work', CARDS)[1]
    check('and the card shows it right away', c['t'] == 'سبوع يونس' and c['on'] == ['شغالين عليها'] and c['at'].endswith('· سامي') and card.get_by_role('button', name='احفظ الملحوظة').count() == 0, json.dumps(c, ensure_ascii=False))
    card = ap.locator('.ak-work', has_text='عيد ميلاد ملك')
    card.locator('input').fill('هنبعته بكرة الصبح')
    card.get_by_role('button', name='احفظ الملحوظة').click()
    ap.wait_for_timeout(700)
    w = work_of(E, 'video')
    check('«احفظ الملحوظة» keeps the status', w['st'] == 'doing' and w['note'] == 'هنبعته بكرة الصبح', json.dumps(w, ensure_ascii=False))
    asked = []
    ap.once('dialog', lambda d: (asked.append(d.message), d.dismiss()))
    ap.locator('.ak-work').nth(1).get_by_role('button', name='اتسلّمت').click()
    ap.wait_for_timeout(500)
    check('delivering with the note from «شغالين عليها» asks first; saying no keeps it as it was', asked and 'بدأنا في التصميم' in asked[0] and work_of(F, 'custom').get('st') == 'doing', str(asked))
    ap.once('dialog', lambda d: d.accept())
    ap.locator('.ak-work').nth(1).get_by_role('button', name='اتسلّمت').click()
    ap.wait_for_timeout(800)
    chips = ap.locator('.ak-main > .chips button').all_inner_texts()
    check('delivered: it leaves «محتاجة شغل»', chips == [f'محتاجة شغل ({n_open - 1})', f'اتسلّمت ({n_done + 1})', f'الكل ({n_open + n_done})'] and ap.locator('.ak-work', has_text='سبوع يونس').count() == 0, str(chips))
    check('and says the customer will see it', 'اتسلّمت' in ap.locator('.toast').inner_text(), ap.locator('.toast').inner_text())
    ap.locator('.ak-main > .chips button', has_text='اتسلّمت').click()
    ap.wait_for_timeout(300)
    cs = ap.eval_on_selector_all('.ak-work', CARDS)
    done_order = [('سبوع يونس', 'تصميم مخصوص'), ('فرح ليلى وحسن', 'لينك باسمكم'), ('خطوبة مريم ويوسف', 'فيديو الستوري'), ('فرح ليلى وحسن', 'فيديو الستوري')]
    check('«اتسلّمت»: the latest update first, none flagged', [(c['t'], c['k']) for c in cs] == done_order and all(c['on'] == ['اتسلّمت'] and not c['late'] for c in cs), json.dumps([(c['t'], c['k']) for c in cs], ensure_ascii=False))
    c = [c for c in cs if c['t'] == 'خطوبة مريم ويوسف'][0]
    check('a delivered one has its own WhatsApp message', 'خلّصنا فيديو الستوري لـخطوبة مريم ويوسف' in watext(c['wa']), watext(c['wa']))
    ap.screenshot(path=f'{OUT}/admin-done-phone.png')
    actx.close()

    dctx, dp = admin(viewport={'width': 1280, 'height': 900}, device_scale_factor=1, is_mobile=False, has_touch=False)
    dp.goto(B + '/admin#work', wait_until='networkidle')
    dp.wait_for_selector('.ak-work')
    navs = dp.locator('.ak-nav span').all_inner_texts()
    check('the tab sits right after «الطلبات»', 'الخدمات' in navs and navs.index('الخدمات') == navs.index('الطلبات') + 1, str(navs))
    boxes = [dp.locator('.ak-work').nth(i).bounding_box() for i in (0, 1)]
    check('a desktop shows the cards two by two', abs(boxes[0]['y'] - boxes[1]['y']) < 2 and abs(boxes[0]['x'] - boxes[1]['x']) > 200, str(boxes))
    check('desktop: no sideways scrolling', wide(dp) <= 0)
    dp.screenshot(path=f'{OUT}/admin-work-desktop.png')
    dctx.close()

    # ------------------------------------------------------------ «دعواتي»
    def dash(lang='ar'):
        c = ctx_of(**({'locale': 'en-US', 'timezone_id': 'Asia/Dubai'} if lang == 'en' else {}))
        pg_ = c.new_page()
        pg_.on('pageerror', lambda e: errs.append(f'dash pageerror {e}'))
        return c, pg_

    def panel(pg_, sid, key, lang='ar'):
        pg_.goto(f'{B}/dashboard{"?lang=en" if lang == "en" else ""}#k={sid}.{key}', wait_until='networkidle')
        pg_.wait_for_selector('.xs-panel')
        pg_.wait_for_timeout(1200)
        return pg_.locator('.xs-panel')

    ctx, pg = dash()
    pn = panel(pg, A, akey)
    t = pn.inner_text()
    check('«دعواتي»: something still to add keeps the old heading', 'خدمات تقدر تزوّدها' in t and pn.locator('.xs-chips .chip').count() == 1 and 'لينك باسمكم' in pn.locator('.xs-chips').inner_text(), t[:300])
    check('delivered, with the team\'s note', 'اتسلّمت: فيديو الستوري. الفيديو اتبعتلك على الواتساب' in t, t)
    check('being worked on, with the note', 'بنشتغل على تصميم مخصوص دلوقتي. المصمم هيبعتلك أول شكل بكرة' in t, t)
    check('not started: switched on, what happens next, and «كلّمنا نبدأ»', 'اتفعّلت: فريق VIP. فريقنا هيبدأ يكلّم الضيوف' in t and pn.locator('a', has_text='كلّمنا نبدأ').count() == 1 and 'فريق VIP' in watext(pn.locator('a', has_text='كلّمنا نبدأ').get_attribute('href')), t)
    check('«دعواتي»: no sideways scrolling on a phone', wide(pg) <= 0, str(wide(pg)))
    pn.scroll_into_view_if_needed()
    pg.screenshot(path=f'{OUT}/dash-ar.png')
    pn = panel(pg, I, ikey)
    t = pn.inner_text()
    check('nothing left to add: «خدماتكم»', t.startswith('خدماتكم') and 'هنا بتتابعوا كل خدمة لحد ما تتسلّم.' in t and pn.locator('.xs-chips').count() == 0 and pn.get_by_role('button', name='زوّد دعوتك').count() == 0, t[:200])
    check('every add-on bought at checkout has its line', 'اتسلّمت: لينك باسمكم. talla.app/laila-hassan' in t and 'بنشتغل على فريق VIP دلوقتي. بنكلّم الضيوف من النهارده' in t and 'اتفعّلت: تصميم مخصوص.' in t, t)
    check('one delivered over 30 days ago is gone', 'فيديو الستوري' not in t, t)
    check('no sideways scrolling here either', wide(pg) <= 0)
    pn.scroll_into_view_if_needed()
    pg.screenshot(path=f'{OUT}/dash-ar-all.png')
    pn = panel(pg, C, ckey)
    t = pn.inner_text()
    check('not started a month after it was switched on: the line is gone, the offer stays', 'خدمات تقدر تزوّدها' in t and 'لينك باسمكم' not in t, t)
    pg.goto(f'{B}/dashboard#k={Bw}.{bkey}', wait_until='networkidle')
    pg.wait_for_selector('.db-stats')
    pg.wait_for_timeout(1200)
    check('after the event, nothing to add and nothing started: no add-ons panel', pg.locator('.xs-panel').count() == 0, pg.locator('.xs-panel').inner_text() if pg.locator('.xs-panel').count() else '')
    ctx.close()

    ctx, pg = dash('en')
    only = "el => { const c = el.cloneNode(true); c.querySelectorAll('.notr').forEach((n) => n.remove()); return c.textContent; }"
    pn = panel(pg, A, akey, 'en')
    t = pn.inner_text()
    check('English: the panel', 'Add-ons you can still add' in t and 'Delivered: Story video.' in t and "We're working on it now: Custom design." in t and 'Switched on: VIP team. Our team will start calling' in t and 'Message us to start' in t, t)
    check('English: the team\'s notes stay as written', 'الفيديو اتبعتلك على الواتساب' in t and 'المصمم هيبعتلك أول شكل بكرة' in t)
    rest = pn.evaluate(only)
    check('English: nothing else in Arabic', not AR.search(rest.replace('طلّة', '')), rest)
    check('English: no sideways scrolling', wide(pg) <= 0, str(wide(pg)))
    pn.scroll_into_view_if_needed()
    pg.screenshot(path=f'{OUT}/dash-en.png')
    pn = panel(pg, I, ikey, 'en')
    t = pn.inner_text()
    rest = pn.evaluate(only)
    check('English: «Your add-ons»', t.startswith('Your add-ons') and "Follow each of your add-ons here until it's delivered." in t and 'Delivered: Your own link.' in t and 'Switched on: Custom design.' in t and not AR.search(rest), t)
    pn.scroll_into_view_if_needed()
    pg.screenshot(path=f'{OUT}/dash-en-all.png')
    ctx.close()
    br.close()

check('no JS errors', not errs, '; '.join(errs))
for x in (A, Bw, C, D, E, F, G, I):
    api('adel', {'id': x}, owner)
srv.shutdown()
print(f'\nscreenshots in {OUT}')
print('ALL OK' if not fails else f'{len(fails)} FAILED: ' + ', '.join(fails))
sys.exit(1 if fails else 0)
