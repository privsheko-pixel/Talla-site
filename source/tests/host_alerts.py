"""Alerts on the hosts' own phones, end to end on the local server (node source/dev.mjs 8790), with a stand-in push
service on 127.0.0.1:8798.
Server: a device joins with the host key only, a reply / a changed reply / a wish / photos / activation / a refused
transfer / an add-on each reach it decrypted with the right words and link, the same answer sent twice doesn't, a burst
arrives silently after the first, answers to the hosts' questions come along, a yes repeated after a change of plans, two devices can differ (language, wishes on or off), gone devices are dropped,
turning it off stops it, deleting the invitation clears the list, and the team's own order alerts still work.
Page: the suggestion, the control, the test alert, wishes on/off, off again, the "tell me when it's live" button after
paying, the iPhone steps and its home-screen manifest, pasting a management link, English, and no sideways scrolling.
Worker: a real push through the real service worker shows the alert, and tapping it opens the replies.
python3 source/tests/host_alerts.py [screenshot_dir]"""
import base64
import hashlib
import http.server
import json
import os
import sys
import threading
import time
import urllib.error
import urllib.request
from cryptography.hazmat.primitives import hashes, hmac, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from playwright.sync_api import sync_playwright

B = 'http://127.0.0.1:8790'
OUT = sys.argv[1] if len(sys.argv) > 1 else ''
PNG = 'data:image/png;base64,' + 'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=='
got = []
fails = []


def check(ok, what, extra=''):
    print(('ok   ' if ok else 'FAIL ') + what, '' if ok else extra, flush=True)
    if not ok:
        fails.append(what)


class Push(http.server.BaseHTTPRequestHandler):
    def do_POST(self):
        body = self.rfile.read(int(self.headers.get('Content-Length', 0)))
        got.append((self.path, dict(self.headers), body))
        self.send_response(410 if self.path.endswith('/gone') else 201)
        self.end_headers()

    def log_message(self, *a):
        pass


srv = http.server.ThreadingHTTPServer(('127.0.0.1', 8798), Push)
threading.Thread(target=srv.serve_forever, daemon=True).start()
b64e = lambda b: base64.urlsafe_b64encode(b).decode().rstrip('=')


def redis(*cmd):
    r = urllib.request.urlopen(urllib.request.Request(B + '/__redis', json.dumps(list(cmd)).encode(), {'Content-Type': 'application/json'}))
    return json.loads(r.read())['result']


def api(a, body=None, tok=None, q=''):
    h = {'Content-Type': 'application/json', 'X-Forwarded-For': '10.0.0.%d' % (len(got) % 200 + 1)}
    if tok:
        h['Authorization'] = 'Bearer ' + tok
    req = urllib.request.Request(f'{B}/api/t?a={a}{q}', json.dumps(body).encode() if body is not None else None, h, method='POST' if body is not None else 'GET')
    try:
        r = urllib.request.urlopen(req)
        return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b'{}')


def session(email, role):
    tok = 'T' + os.urandom(20).hex()
    redis('SET', 't:usr:' + email, json.dumps({'email': email, 'name': role, 'role': role, 'salt': 'x', 'ph': 'x', 'created': 1}))
    redis('SET', 't:ses:' + hashlib.sha256(tok.encode()).hexdigest(), email)
    return tok


def hm(key, data):
    h = hmac.HMAC(key, hashes.SHA256())
    h.update(data)
    return h.finalize()


class Device:
    def __init__(self, path):
        self.k, self.auth, self.path = ec.generate_private_key(ec.SECP256R1()), os.urandom(16), path
        self.pub = self.k.public_key().public_bytes(serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint)
        self.sub = {'endpoint': 'http://127.0.0.1:8798' + path, 'keys': {'p256dh': b64e(self.pub), 'auth': b64e(self.auth)}}

    def inbox(self):
        """Every message this device received since the last look, decrypted."""
        out = []
        for g in [g for g in got if g[0] == self.path]:
            body = g[2]
            salt, as_pub, ct = body[:16], body[21:86], body[86:]
            secret = self.k.exchange(ec.ECDH(), ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), as_pub))
            prk = hm(salt, hm(hm(self.auth, secret), b'WebPush: info\x00' + self.pub + as_pub + b'\x01'))
            pt = AESGCM(hm(prk, b'Content-Encoding: aes128gcm\x00\x01')[:16]).decrypt(hm(prk, b'Content-Encoding: nonce\x00\x01')[:12], ct, None)
            out.append(json.loads(pt[:-1]))
        got[:] = [g for g in got if g[0] != self.path]
        return out


def make(live=True, **extra):
    inv = {'occ': 'wedding', 'n1': 'سلمى', 'n2': 'آدم', 'design': 'khabar', 'opener': 'seal', 'date': '2027-05-13', 'time': '20:00', 'venue': 'قاعة النيل', 'address': 'المعادي', 'album': True, 'lang': 'ar'}
    inv.update(extra)
    st, r = api('submit', {'inv': inv, 'pay': {'method': 'instapay', 'payer': 'test', 'amount': 100, 'cur': 'EGP'}, 'proof': PNG})
    if live:
        raw = json.loads(redis('GET', 't:inv:' + r['id']))
        raw['st'] = 'live'
        redis('SET', 't:inv:' + r['id'], json.dumps(raw))
    api('save', {'id': r['id'], 'key': r['key'], 'guests': [{'id': 'g1', 'name': 'خالتو منى', 'phone': '01012345678'}, {'id': 'g2', 'name': 'عمرو', 'phone': ''}, {'id': 'g3', 'name': 'Laila', 'phone': ''}]})
    return r['id'], r['key']


owner = session('owner-ha@example.com', 'owner')

# ---------------------------------------------------------------- the server
sid, key = make()
phone, mum, gone = Device('/host/phone'), Device('/host/mum'), Device('/host/gone')
check(api('hpush', {'id': sid, 'key': 'wrong', 'sub': phone.sub})[0] == 403, 'a wrong host key cannot join')
check(api('hpushq', {'id': sid, 'key': 'wrong'})[0] == 403, 'a wrong host key cannot ask')
check(api('hpush', {'id': sid, 'key': key, 'sub': {'endpoint': 'https://example.com/x', 'keys': {}}})[0] == 400, 'only real push services are accepted')
st, r = api('hpushq', {'id': sid, 'key': key, 'endpoint': phone.sub['endpoint']})
check(st == 200 and r['on'] is False and len(r['key']) == 87, 'not on yet, and the public key comes back', r)
check(api('rsvp', {'id': sid, 'gid': 'g2', 'name': 'عمرو', 's': 'no', 'c': 0})[0] == 200 and not got, 'a reply with no devices sends nothing')
st, r = api('hpush', {'id': sid, 'key': key, 'sub': phone.sub, 'album': True})
check(st == 200 and r == {'on': True, 'album': True}, 'the host phone joins', r)
api('hpush', {'id': sid, 'key': key, 'sub': mum.sub, 'en': True})
api('hpush', {'id': sid, 'key': key, 'sub': gone.sub})
check(api('hpushq', {'id': sid, 'key': key, 'endpoint': phone.sub['endpoint']})[1]['on'] is True, 'and is remembered')

check(api('hpushtest', {'id': sid, 'key': key, 'endpoint': phone.sub['endpoint']})[1] == {'ok': True}, 'test alert accepted')
m = phone.inbox()
check(len(m) == 1 and m[0]['title'].startswith('التنبيهات شغالة') and m[0]['url'] == f'/dashboard?id={sid}' and not mum.inbox(), 'test alert goes to that device only', m)

api('rsvp', {'id': sid, 'gid': 'g1', 'name': 'أي اسم', 's': 'yes', 'c': 3, 'note': 'ألف مبروك يا حبايبي'})
m, e = phone.inbox(), mum.inbox()
check(len(m) == 1 and m[0]['title'] == 'تأكيد حضور من خالتو منى' and m[0]['body'] == '٣ أفراد · أكدوا لحد دلوقتي ٣ · «ألف مبروك يا حبايبي»' and m[0]['url'] == f'/dashboard?id={sid}&tab=rp' and m[0]['lang'] == 'ar' and 'quiet' not in m[0], 'a yes: the guest list name, how many, the total and the note', m)
check(len(e) == 1 and e[0]['title'] == 'خالتو منى is coming' and e[0]['body'].startswith('3 people · 3 confirmed so far') and e[0]['lang'] == 'en', 'the English phone gets English', e)
check(redis('HLEN', 't:hp:' + sid) == 2, 'a phone that is gone is dropped')
api('rsvp', {'id': sid, 'gid': 'g1', 'name': 'أي اسم', 's': 'yes', 'c': 3, 'note': 'ألف مبروك يا حبايبي'})
check(not phone.inbox(), 'the same answer again is not news')
api('rsvp', {'id': sid, 'gid': 'g1', 'name': 'أي اسم', 's': 'no', 'c': 0})
m = phone.inbox()
check(len(m) == 1 and m[0]['title'] == 'تعديل في رد خالتو منى: اعتذار' and m[0]['body'] == '' and m[0].get('quiet') == 1, 'a changed reply says so, and arrives quietly on the heels of the first', m)
api('rsvp', {'id': sid, 'gid': '', 'name': 'كريم', 's': 'maybe', 'c': 0})
m = phone.inbox()
check(len(m) == 1 and m[0]['title'] == 'رد من كريم: لسه مش متأكد', 'someone from the public link counts too', m)
api('rsvp', {'id': sid, 'gid': 'g3', 'name': '', 's': 'yes', 'c': 2})
m = phone.inbox()
check(m and m[0]['title'] == 'تأكيد حضور من Laila' and m[0]['body'] == 'فردين · أكدوا لحد دلوقتي ٢', 'two people, and the running total', m)
redis('DEL', f't:hpq:{sid}:r')
mum.inbox()

# answers to the hosts' own questions come with the reply, and changing one is news
sid3, key3 = make(asks=[{'id': 'a1', 'q': 'محتاجين أوتوبيس؟', 'o': ['أيوه', 'لأ']}])
api('hpush', {'id': sid3, 'key': key3, 'sub': phone.sub})
api('rsvp', {'id': sid3, 'gid': 'g2', 'name': '', 's': 'yes', 'c': 1, 'a': {'a1': 'أيوه'}})
m = phone.inbox()
check(len(m) == 1 and m[0]['body'] == 'فرد واحد · أكدوا لحد دلوقتي ١ · محتاجين أوتوبيس؟ أيوه', 'the alert says what the guest answered', m)
api('rsvp', {'id': sid3, 'gid': 'g2', 'name': '', 's': 'yes', 'c': 1, 'a': {'a1': 'أيوه'}})
check(not phone.inbox(), 'the same answers again are not news')
api('rsvp', {'id': sid3, 'gid': 'g2', 'name': '', 's': 'yes', 'c': 1, 'a': {'a1': 'لأ'}})
m = phone.inbox()
check(len(m) == 1 and m[0]['title'] == 'تعديل في رد عمرو: تأكيد حضور' and 'محتاجين أوتوبيس؟ لأ' in m[0]['body'], 'a changed answer is', m)

# after a change of plans the hosts wait to hear "still coming", so the same answer is news once more
st, r = api('news', {'id': sid3, 'key': key3, 'k': 'moved', 'to': {'date': '2027-05-20'}})
same = {'id': sid3, 'gid': 'g2', 'name': '', 's': 'yes', 'c': 1, 'a': {'a1': 'لأ'}, 'v': r['news']['at']}
api('rsvp', same)
m = phone.inbox()
check(len(m) == 1 and m[0]['title'] == 'تأكيد بعد التغيير من عمرو', 'the same yes after a change of plans is news', m)
api('rsvp', same)
check(not phone.inbox(), 'but only the first time')
api('rsvp', {**same, 's': 'no', 'c': 0})
m = phone.inbox()
check(len(m) == 1 and m[0]['title'] == 'تعديل في رد عمرو: اعتذار', 'and a later change is a change again', m)

api('media', {'id': sid, 'kind': 'w', 'text': 'ربنا يتمم بخير', 'by': 'تيتا'})
m, e = phone.inbox(), mum.inbox()
check(len(m) == 1 and m[0]['title'] == 'تهنئة من تيتا' and m[0]['body'] == 'ربنا يتمم بخير' and m[0]['url'].endswith('tab=al'), 'a wish reaches the phone that asked for them', m)
check(not e, 'and not the one that only wants replies', e)
for _ in range(3):
    api('media', {'id': sid, 'kind': 'p', 'mime': 'image/png', 'data': PNG.split(',')[1], 'by': 'سارة'})
m = phone.inbox()
check(len(m) == 1 and m[0]['title'] == 'صور جديدة في الألبوم' and m[0]['body'] == 'من سارة', 'three photos from one guest are one alert', m)

# where the order stands
sid2, key2 = make(live=False)
api('hpush', {'id': sid2, 'key': key2, 'sub': phone.sub})
api('decide', {'id': sid2, 'action': 'reject', 'note': 'الصورة مش واضحة'}, owner)
m = phone.inbox()
check(len(m) == 1 and m[0]['title'] == 'التحويل محتاج مراجعة' and m[0]['body'] == 'الصورة مش واضحة', 'a refused transfer tells the host why', m)
api('decide', {'id': sid2, 'action': 'approve'}, owner)
m = phone.inbox()
check(len(m) == 1 and m[0]['title'] == 'دعوتكم اتفعّلت 🤍' and 'فرح سلمى وآدم' in m[0]['body'] and m[0]['url'] == f'/dashboard?id={sid2}&tab=gs', 'going live tells them to send it', m)
api('decide', {'id': sid2, 'action': 'approve'}, owner)
check(not phone.inbox(), 'approving again is silent')
st, r = api('more', {'id': sid2, 'key': key2, 'ids': ['vip'], 'proof': PNG, 'pay': {'method': 'vf', 'payer': 'x', 'phone': '010', 'amount': 1499, 'cur': 'EGP'}})
api('mdecide', {'id': sid2, 'n': 1, 'action': 'approve'}, owner)
m = phone.inbox()
check(len(m) == 1 and m[0]['title'] == 'الخدمة اتفعّلت: فريق VIP', 'an add-on going on', m)
api('aedit', {'id': sid2, 'st': 'rejected', 'note': 'وقفناها شوية'}, owner)
m = phone.inbox()
check(len(m) == 1 and m[0]['title'] == 'الدعوة وقفت مؤقتًا' and m[0]['body'] == 'وقفناها شوية', 'pausing a live invitation', m)

st, r = api('hpushdel', {'id': sid, 'key': key, 'endpoint': phone.sub['endpoint']})
api('rsvp', {'id': sid, 'gid': 'g2', 'name': 'عمرو', 's': 'yes', 'c': 1})
check(st == 200 and not phone.inbox() and len(mum.inbox()) == 1, 'off on one phone, still on for the other')
for i in range(10):
    api('hpush', {'id': sid, 'key': key, 'sub': Device(f'/host/extra{i}').sub})
check(redis('HLEN', 't:hp:' + sid) == 8, 'at most 8 devices for an invitation')
api('adel', {'id': sid}, owner)
check(not redis('EXISTS', 't:hp:' + sid), 'deleting the invitation clears its devices')

# the team's own alerts are untouched
team = Device('/team/phone')
check(api('pushsub', {'sub': team.sub}, owner)[0] == 200, 'the team can still join')
got.clear()
make(live=False)
m = team.inbox()
check(len(m) == 1 and m[0]['title'] == 'طلب جديد مستني مراجعة' and m[0]['url'] == '/admin#orders' and 'lang' not in m[0], 'a new order still reaches the team', m)
api('pushdel', {'endpoint': team.sub['endpoint']}, owner)

# ---------------------------------------------------------------- the page, with the browser's push service stood in
dev = Device('/host/browser')
FAKE = '''
(() => {
  const S = JSON.parse(%s);
  let sub = null; let perm = localStorage.getItem('fake.perm') || 'default';
  const bytes = (k) => Uint8Array.from(atob(k.replace(/-/g, '+').replace(/_/g, '/') + '==='.slice((k.length + 3) %% 4)), (c) => c.charCodeAt(0)).buffer;
  const mk = (key) => ({ endpoint: S.endpoint, options: { applicationServerKey: key }, toJSON: () => S, unsubscribe: async () => { sub = null; localStorage.removeItem('fake.sub'); return true; } });
  if (localStorage.getItem('fake.sub')) sub = mk(bytes(localStorage.getItem('fake.sub')));
  Object.defineProperty(Notification, 'permission', { get: () => perm, configurable: true });
  Notification.requestPermission = async () => { perm = window.__deny ? 'denied' : 'granted'; localStorage.setItem('fake.perm', perm); return perm; };
  PushManager.prototype.getSubscription = async () => sub;
  PushManager.prototype.subscribe = async (o) => { const b = o.applicationServerKey; const u = new Uint8Array(b.buffer || b); localStorage.setItem('fake.sub', btoa(String.fromCharCode(...u)).replace(/\\+/g, '-').replace(/\\//g, '_').replace(/=+$/, '')); sub = mk(u.buffer.slice(0)); return sub; };
})();
''' % json.dumps(json.dumps(dev.sub))
IOS = "delete window.PushManager; delete window.Notification; Object.defineProperty(navigator, 'standalone', { value: false });"
IPHONE = 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.5 Mobile/15E148 Safari/604.1'


def shot(pg, name):
    if OUT:
        pg.screenshot(path=f'{OUT}/{name}.png')


def wide(pg):
    return pg.evaluate('document.documentElement.scrollWidth - document.documentElement.clientWidth')


with sync_playwright() as p:
    br = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    errs = []

    def ctx_of(init='', **kw):
        c = br.new_context(**{**dict(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ar-EG', timezone_id='Africa/Cairo'), **kw})
        c.route('https://**', lambda r: r.abort())
        if init:
            c.add_init_script(init)
        pg_ = c.new_page()
        pg_.on('pageerror', lambda e: errs.append(str(e)))
        return c, pg_

    sid, key = make()
    ctx, pg = ctx_of(FAKE)
    pg.goto(f'{B}/dashboard#k={sid}.{key}', wait_until='domcontentloaded')
    pg.wait_for_selector('.ha-nudge')
    check('خلّي كل رد من ضيوفكم يوصلك' in pg.locator('.ha-nudge').inner_text(), 'a live invitation suggests the alerts')
    check(wide(pg) <= 0, 'no sideways scrolling with the suggestion')
    shot(pg, 'ha-nudge')
    pg.locator('.ha-btn').click()
    pg.wait_for_selector('.ha__bell')
    pg.wait_for_timeout(500)
    check(pg.locator('.ha button', has_text='فعّل التنبيهات').count() == 1, 'the control offers to turn them on')
    shot(pg, 'ha-off')
    pg.locator('.ha button', has_text='فعّل التنبيهات').click()
    pg.wait_for_selector('.ha__on', timeout=20000)
    check(api('hpushq', {'id': sid, 'key': key, 'endpoint': dev.sub['endpoint']})[1] == {**api('hpushq', {'id': sid, 'key': key})[1], 'on': True}, 'turning it on from the page reaches the server')
    pg.wait_for_timeout(2600)
    shot(pg, 'ha-on')
    got.clear()
    pg.locator('.ha button', has_text='جرّب تنبيه').click()
    pg.wait_for_timeout(700)
    check(len(dev.inbox()) == 1, 'the test button sends one')
    pg.locator('.ha__opt input').click()
    pg.wait_for_timeout(700)
    check(api('hpushq', {'id': sid, 'key': key, 'endpoint': dev.sub['endpoint']})[1]['album'] is True, 'wishes and photos can be added')
    pg.keyboard.press('Escape')
    pg.reload(wait_until='domcontentloaded')
    pg.wait_for_selector('.ha-btn.is-on')
    check(pg.locator('.ha-nudge').count() == 0, 'still on after a reload, and the suggestion is gone')
    api('rsvp', {'id': sid, 'gid': 'g1', 'name': '', 's': 'yes', 'c': 2})
    m = dev.inbox()
    check(len(m) == 1 and m[0]['title'] == 'تأكيد حضور من خالتو منى', 'and a reply arrives', m)
    # a tapped alert: the worker tells the open page where to go
    pg.evaluate("u => navigator.serviceWorker.dispatchEvent(new MessageEvent('message', { data: { go: location.origin + u } }))", f'/dashboard?id={sid}&tab=rp')
    pg.wait_for_timeout(700)
    check(pg.locator('.db-tabs [aria-selected=true]').inner_text() == 'الردود' and 'خالتو منى' in pg.locator('.db-main').inner_text(), 'a tapped alert opens the replies with the new one in them')
    pg.locator('.ha-btn').click()
    pg.locator('.ha button', has_text='وقّف على الجهاز ده').click()
    pg.wait_for_selector('.ha button:has-text("فعّل التنبيهات")')
    check(api('hpushq', {'id': sid, 'key': key, 'endpoint': dev.sub['endpoint']})[1]['on'] is False, 'and off again')
    ctx.close()

    # said no to the browser's question
    ctx, pg = ctx_of(FAKE + 'window.__deny = true;')
    pg.goto(f'{B}/dashboard#k={sid}.{key}', wait_until='domcontentloaded')
    pg.locator('.ha-nudge .btn').click()
    pg.wait_for_timeout(600)
    pg.locator('.ha-btn').click()
    check('مقفولة للموقع ده' in pg.locator('.ha').inner_text(), 'a blocked browser explains how to allow it')
    ctx.close()

    # «not now» is remembered
    ctx, pg = ctx_of(FAKE)
    pg.goto(f'{B}/dashboard#k={sid}.{key}', wait_until='domcontentloaded')
    pg.locator('.ha-nudge .xs-link').click()
    pg.reload(wait_until='domcontentloaded')
    pg.wait_for_selector('.ha-btn')
    pg.wait_for_timeout(500)
    check(pg.locator('.ha-nudge').count() == 0, '«not now» is remembered')
    ctx.close()

    # an invitation still waiting for its transfer, and the button right after paying
    sid3, key3 = make(live=False)
    ctx, pg = ctx_of(FAKE)
    pg.goto(f'{B}/dashboard#k={sid3}.{key3}', wait_until='domcontentloaded')
    pg.wait_for_selector('.ha-nudge')
    check('أول ما الدعوة تتفعّل' in pg.locator('.ha-nudge').inner_text(), 'while waiting it offers to say when it goes live')
    pg.locator('.ha-nudge .btn').click()
    pg.wait_for_selector('.ha-btn.is-on', timeout=20000)
    api('decide', {'id': sid3, 'action': 'approve'}, owner)
    m = dev.inbox()
    check(len(m) == 1 and m[0]['title'].startswith('دعوتكم اتفعّلت'), 'and does', m)
    ctx.close()

    ctx, pg = ctx_of(FAKE)
    pg.goto(f'{B}/create?occ=engage&design=khabar', wait_until='domcontentloaded')
    pg.locator('.cr-fields input').first.fill('مريم')
    pg.locator('.cr-fields input').nth(1).fill('يوسف')
    pg.wait_for_timeout(300)
    pg.locator('.cr-steps button').nth(4).click()
    pg.locator('.cr-paybox .field input').first.fill('يوسف')
    pg.locator('.cr-paybox .field input').nth(1).fill('01012345678')
    pg.locator('.cr-paybox input[type=file]').set_input_files({'name': 'p.png', 'mimeType': 'image/png', 'buffer': base64.b64decode(PNG.split(',')[1])})
    pg.wait_for_selector('.cr-proof.has')
    pg.locator('.cr-paybox .btn--lg').click()
    pg.wait_for_selector('.ha-after button', timeout=8000)
    pg.wait_for_timeout(500)
    shot(pg, 'ha-afterpay')
    pg.locator('.ha-after button').click()
    pg.wait_for_selector('.ha-after .ha__on', timeout=20000)
    new = pg.evaluate("JSON.parse(localStorage.getItem('talla.invites.v1'))[0]")
    got.clear()
    api('decide', {'id': new['sid'], 'action': 'approve'}, owner)
    m = dev.inbox()
    check(len(m) == 1 and 'خطوبة مريم ويوسف' in m[0]['body'], '«tell me when it goes live» right after paying works from the create page', m)
    ctx.close()

    # iPhone: the home-screen steps, and an app that opens on this invitation
    ctx, pg = ctx_of(IOS, user_agent=IPHONE)
    pg.goto(f'{B}/dashboard#k={sid}.{key}', wait_until='domcontentloaded')
    pg.wait_for_selector('.ha-nudge')
    pg.locator('.ha-nudge .btn').click()
    pg.wait_for_selector('.ha__steps')
    pg.wait_for_timeout(500)
    check(pg.locator('.ha__steps li').count() == 3, 'iPhone gets the three steps')
    check(wide(pg) <= 0, 'no sideways scrolling on iPhone')
    shot(pg, 'ha-iphone')
    href = pg.evaluate("document.querySelector('link[rel=manifest]').getAttribute('href')")
    man = json.loads(urllib.request.urlopen(B + href).read())
    check(man['start_url'] == f'/dashboard#k={sid}.{key}' and man['display'] == 'standalone', 'its home-screen app opens on this invitation', man)
    check(api('hman', q=f'&id={sid}&key=wrong')[0] == 403, 'and only with the host key')
    ctx.close()

    # an installed app with nothing in it: paste the link
    ctx, pg = ctx_of(FAKE)
    pg.goto(f'{B}/dashboard', wait_until='domcontentloaded')
    pg.wait_for_selector('.db-paste')
    shot(pg, 'ha-paste')
    pg.locator('.db-paste input').fill('حاجة غلط')
    pg.locator('.db-paste button').click()
    pg.wait_for_timeout(200)
    check('مش كامل' in pg.locator('.toast').inner_text(), 'a wrong link is explained')
    pg.locator('.db-paste input').fill(f'https://talla-ochre.vercel.app/dashboard#k={sid}.{key}')
    pg.locator('.db-paste button').click()
    pg.wait_for_selector('.db-head')
    check('سلمى' in pg.locator('.db-head').inner_text(), 'a pasted management link opens the invitation')
    ctx.close()

    # English
    ctx, pg = ctx_of(FAKE, locale='en-GB', timezone_id='Asia/Dubai')
    pg.goto(f'{B}/dashboard?lang=en#k={sid}.{key}', wait_until='domcontentloaded')
    pg.wait_for_selector('.ha-nudge')
    txt = pg.locator('.ha-nudge').inner_text()
    pg.locator('.ha-btn').click()
    pg.wait_for_selector('.ha__bell')
    txt += pg.locator('.ha').inner_text()
    check(not any('؀' <= c <= 'ۿ' for c in txt) and "Your guests' replies on your phone" in txt, 'all English for English hosts', txt)
    pg.locator('.ha button', has_text='Turn on alerts').click()
    pg.wait_for_selector('.ha__on', timeout=20000)
    shot(pg, 'ha-en')
    api('rsvp', {'id': sid, 'gid': 'g2', 'name': '', 's': 'yes', 'c': 1})
    m = dev.inbox()
    check(len(m) == 1 and m[0]['title'] == 'عمرو is coming' and m[0]['body'] == '1 person · 3 confirmed so far', 'and their alerts are in English', m)
    ctx.close()

    # ------------------------------------------------------------ the real worker: a push shows the alert, tapping it opens the page
    ctx, pg = ctx_of()
    ctx.grant_permissions(['notifications'], origin=B)
    pg.goto(f'{B}/dashboard#k={sid}.{key}', wait_until='domcontentloaded')
    pg.evaluate("""async () => { const r = await navigator.serviceWorker.register('/sw.js', { scope: '/dashboard' }); if (!r.active) await new Promise((ok) => { const w = r.installing || r.waiting; w.addEventListener('statechange', () => w.state === 'activated' && ok()); }); }""")
    cdp = ctx.new_cdp_session(pg)
    regs = {}
    cdp.on('ServiceWorker.workerRegistrationUpdated', lambda e: [regs.__setitem__(x['scopeURL'], x['registrationId']) for x in e['registrations']])
    cdp.send('ServiceWorker.enable')
    pg.wait_for_timeout(500)
    rid = next((v for k, v in regs.items() if k.endswith('/dashboard')), None)
    check(rid is not None, 'the worker registers under /dashboard', regs)
    if rid:
        msg = {'title': 'تأكيد حضور من خالتو منى', 'body': '٣ أفراد', 'url': f'/dashboard?id={sid}&tab=rp', 'tag': 'r-x', 'lang': 'ar'}
        cdp.send('ServiceWorker.deliverPushMessage', {'origin': B, 'registrationId': rid, 'data': json.dumps(msg)})
        cdp.send('ServiceWorker.deliverPushMessage', {'origin': B, 'registrationId': rid, 'data': json.dumps({**msg, 'title': 'Laila is coming', 'lang': 'en', 'tag': 'r-y', 'quiet': 1})})
        pg.wait_for_timeout(900)
        ns = pg.evaluate("""async () => { const r = await navigator.serviceWorker.getRegistration('/dashboard'); return (await r.getNotifications()).map((n) => ({ t: n.title, b: n.body, d: n.dir, l: n.lang, s: n.silent, u: n.data.url })); }""")
        by = {n['t']: n for n in ns}
        a, b = by.get('تأكيد حضور من خالتو منى'), by.get('Laila is coming')
        check(a and a['b'] == '٣ أفراد' and a['d'] == 'rtl' and a['u'].endswith('tab=rp') and not a['s'], 'a push shows the alert, right to left', ns)
        check(b and b['d'] == 'ltr' and b['l'] == 'en' and b['s'] is True, 'English left to right, and a quiet one is silent', ns)
    ctx.close()
    # what a tap does, with the worker's own code: focus the right open page and tell it where to go, or open it
    node = '''
const fs = require('fs'), vm = require('vm');
const run = async (open, url) => {
  const h = {}; const log = [];
  const clients = { claim() {}, matchAll: async () => open.map((u) => ({ url: 'https://t.test' + u, focus: async () => log.push('focus ' + u), postMessage: (m) => log.push('go ' + m.go) })), openWindow: async (u) => log.push('open ' + u) };
  const self = { addEventListener: (k, f) => { h[k] = f; }, skipWaiting() {}, clients, location: { origin: 'https://t.test' }, registration: {} };
  vm.runInNewContext(fs.readFileSync('sw.js', 'utf8'), { self, URL });
  let p; h.notificationclick({ notification: { close() { log.push('close'); }, data: { url } }, waitUntil: (x) => { p = x; } }); await p; return log.join(' | ');
};
(async () => { console.log(JSON.stringify([
  await run(['/admin#orders', '/dashboard?id=1'], '/dashboard?id=2&tab=rp'), await run(['/admin#orders'], '/dashboard?id=2&tab=rp'),
  await run(['/dashboard?id=1', '/admin'], '/admin#sites'), await run([], undefined)])); })();'''
    import subprocess
    taps = json.loads(subprocess.run(['node', '-e', node], capture_output=True, text=True, cwd=os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')).stdout or '[]')
    T = 'https://t.test'
    check(taps == [f'close | go {T}/dashboard?id=2&tab=rp | focus /dashboard?id=1', f'close | open {T}/dashboard?id=2&tab=rp', f'close | go {T}/admin#sites | focus /admin', f'close | open {T}/admin#orders'], 'a tap goes to the hosts page or the admin, whichever the alert is for', taps)
    check(not errs, 'no JS errors', errs)
    br.close()
srv.shutdown()
print('ALL OK' if not fails else 'FAILED: ' + ', '.join(fails))
raise SystemExit(1 if fails else 0)
