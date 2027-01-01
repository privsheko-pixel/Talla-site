"""«أسامي من أهلكم»: relatives add their own guests by link, end to end on the local server (node source/dev.mjs 8794),
with a stand-in push service on 127.0.0.1:8796.
Server: only the hosts' key makes or stops a link, the secret comes back once and only its hash is kept; a relative's read
has the invitation's names, occasion and date and their own names, nothing else (no place, no guests, no other link's
names); a wrong secret, an unknown link or invitation and a stopped link get 403; names are cleaned (+ and digits, Arabic
digits read, capped), the same number (+20 / 0020 / 010) or the same name without a number isn't added twice in their
list; 400 names per link and 1500 per invitation; 10 links; a relative removes only their own waiting names; the hosts
mark names added or passed on; the hosts' phones hear about new names (Egyptian and English, quiet after the first);
the event being over or cancelled closes the links; the hidden bride's name stays hidden; rate limits; deleting the
invitation deletes the names.
Pages: «الضيوف» › «اطلبوا أسامي من أهلكم» makes a link and the WhatsApp message in Egyptian, Gulf and English; the
relative's page in Arabic, Gulf and English (names and date, nothing private) adds by paste, .vcf with Arabic names,
Android contacts and typing, ignores a number already sent and removes a waiting name; the hosts' review card flags a
guest they already have and leaves it unticked, «ضيفهم» adds the rest with the link's group and seats and they survive a
reload, «مش عايزهم» clears the rest; the relative then sees «اتضاف»; the overview line; a wrong or stopped link and the
event being over show their messages; English dashboard; no JS errors; no sideways scroll at 390px.
python3 source/tests/family_names.py [BASE_URL] [OUT_DIR for screenshots]"""
import base64
import hashlib
import http.server
import json
import os
import re
import sys
import tempfile
import threading
import urllib.error
import urllib.request
from urllib.parse import unquote
from cryptography.hazmat.primitives import hashes, hmac, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from playwright.sync_api import sync_playwright

B = (sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:8794').rstrip('/')
OUT = sys.argv[2] if len(sys.argv) > 2 else ''
PNG = 'data:image/png;base64,' + 'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=='
KEY = 'talla.invites.v1'
fails = []
got = []
n_ip = [0]


def check(ok, what, extra=''):
    print(('ok   ' if ok else 'FAIL ') + what, '' if ok else extra, flush=True)
    if not ok:
        fails.append(what)


class Push(http.server.BaseHTTPRequestHandler):
    def do_POST(self):
        body = self.rfile.read(int(self.headers.get('Content-Length', 0)))
        got.append((self.path, dict(self.headers), body))
        self.send_response(201)
        self.end_headers()

    def log_message(self, *a):
        pass


srv = http.server.ThreadingHTTPServer(('127.0.0.1', 8796), Push)
threading.Thread(target=srv.serve_forever, daemon=True).start()
b64e = lambda b: base64.urlsafe_b64encode(b).decode().rstrip('=')


def redis(*cmd):
    r = urllib.request.urlopen(urllib.request.Request(B + '/__redis', json.dumps(list(cmd)).encode(), {'Content-Type': 'application/json'}))
    return json.loads(r.read())['result']


def api(a, body=None, q='', tok=None, ip=None):
    # each call from its own address, so the per-minute limits only bite where a check wants them to
    n_ip[0] += 1
    h = {'Content-Type': 'application/json', 'X-Forwarded-For': ip or '10.1.%d.%d' % (n_ip[0] // 200, n_ip[0] % 200 + 1)}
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
        self.sub = {'endpoint': 'http://127.0.0.1:8796' + path, 'keys': {'p256dh': b64e(self.pub), 'auth': b64e(self.auth)}}

    def inbox(self):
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


GUESTS = [{'id': 'g1', 'name': 'خالتو منى', 'phone': '01012345678', 'group': 'العيلة'}, {'id': 'g2', 'name': 'عمرو', 'phone': ''}]


def make(live=True, guests=GUESTS, **extra):
    inv = {'occ': 'wedding', 'n1': 'سلمى', 'n2': 'آدم', 'design': 'velvet', 'opener': 'seal', 'date': '2027-05-13', 'time': '20:00', 'venue': 'قاعة النيل', 'address': 'كورنيش المعادي', 'album': True, 'lang': 'ar'}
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
    return json.loads(redis('GET', 't:inv:' + sid))


def inbox(sid):
    raw = redis('HGETALL', 't:hx:' + sid) or []
    return {raw[i]: json.loads(raw[i + 1]) for i in range(0, len(raw), 2)}


def rel(a, sid, lid, tok, body=None, ip=None):
    return api(a, {'id': sid, 'h': lid, 't': tok, **(body or {})}, ip=ip)


# ================================================================ the server
sid, key = make()
st, _ = api('famnew', {'id': sid, 'key': 'wrong', 'name': 'ماما'})
check(st == 403, 'a link needs the hosts\' key')
st, _ = api('famnew', q=f'&id={sid}&key={key}&name=x')
check(st == 405, 'making a link is POST only')
st, _ = api('famnew', {'id': sid, 'key': key, 'name': '   '})
check(st == 400, 'a link needs a name')
st, r = api('famnew', {'id': sid, 'key': key, 'name': '  ماما  ', 'group': 'أهل العروسة', 'max': 3})
tok, link = r.get('t', ''), r.get('link', {})
lid = link.get('id', '')
check(st == 200 and re.fullmatch(r'[A-Za-z0-9]{20,}', tok or '') and link.get('name') == 'ماما' and link.get('group') == 'أهل العروسة' and link.get('max') == 3, 'the hosts make a link: a 20+ character secret comes back once', r)
check(set(link) == {'id', 'name', 'group', 'max', 'at', 'off'}, 'the link comes back without its hash', link)
raw = redis('GET', 't:inv:' + sid)
h0 = json.loads(raw)['helpers'][0]
check(h0['th'] == hashlib.sha256(tok.encode()).hexdigest() and tok not in raw, 'only the secret\'s hash is kept on the invitation')
st, r2 = api('famnew', {'id': sid, 'key': key, 'name': 'ماما', 'group': ''})
check(st == 200 and r2['t'] != tok and r2['link']['id'] != lid, 'each link gets its own id and secret')
st, h = api('host', q=f'&id={sid}&key={key}')
links = h.get('fam', {}).get('links', [])
check(len(links) == 2 and all(set(x) == {'id', 'name', 'group', 'max', 'at', 'off', 'sent', 'wait', 'added'} for x in links), 'the hosts\' pull lists the links with counts and no hashes', links)

# ---- the relative's read
st, g = rel('famget', sid, lid, tok)
check(st == 200 and set(g) == {'inv', 'name', 'max', 'over', 'off', 'mine'} and set(g['inv']) == {'occ', 'n1', 'n2', 'date', 'lang', 'design'}, 'the relative\'s read has only the invitation summary, their name and their own names', g)
check(g['inv']['n1'] == 'سلمى' and g['inv']['n2'] == 'آدم' and g['inv']['occ'] == 'wedding' and g['inv']['date'] == '2027-05-13' and g['name'] == 'ماما' and g['max'] == 3 and g['mine'] == [] and g['over'] is False, 'names, occasion, date and the relative\'s name', g)
text = json.dumps(g, ensure_ascii=False)
check(not any(s in text for s in ['قاعة النيل', 'كورنيش', 'خالتو منى', 'عمرو', 'أهل العروسة', key, h0['th']]), 'no place, guests, group, key or hash in the relative\'s read', text)
for what, body in [('a wrong secret', {'t': tok[:-1] + ('a' if tok[-1] != 'a' else 'b')}), ('the secret in the wrong case', {'t': tok.swapcase()}), ('no secret', {'t': ''}),
                   ('another link\'s secret', {'t': r2['t']}), ('an unknown link', {'h': 'zzzzzz'})]:
    st, _ = api('famget', {'id': sid, 'h': lid, 't': tok, **body})
    check(st == 403, f'{what} is refused (403)')
st, _ = api('famget', {'id': 'nothere1', 'h': lid, 't': tok})
check(st == 403, 'an unknown invitation is refused (403)')
st, _ = api('famget', q=f'&id={sid}&h={lid}&t={tok}')
check(st == 405, 'the relative\'s read is POST only (the secret never goes in a URL)')

# ---- adding names
LIST = [{'n': 'هند', 'p': '01098765432'}, {'n': 'هند (رقم تاني)', 'p': '+20 109 876 5432'}, {'n': 'سارة', 'p': ''}, {'n': 'سارة', 'p': ''},
        {'n': '', 'p': '+20 100 555 4444'}, {'n': '  كريم   ومراته ', 'p': '٠١٢٣٤٥٦٧٨٩٠', 'c': 4}, {'n': 'خ' * 100, 'p': 'call me', 'c': 99},
        {'n': 'خالتو منى', 'p': '+201012345678'}, 'junk', None, {'n': '', 'p': ''}]
st, a = rel('famadd', sid, lid, tok, {'list': LIST})
mine = a.get('mine', [])
check(st == 200 and a.get('added') == 6 and a.get('dup') == 2, 'six names added; the same number (+20 / 010) and the same name without a number are not added twice', a)
by = {x['n']: x for x in mine}
check(by.get('هند', {}).get('p') == '01098765432' and '+201005554444' in by and by['+201005554444']['p'] == '+201005554444', 'a number with no name is kept under its number')
check(by.get('كريم ومراته', {}).get('p') == '01234567890' and by['كريم ومراته'].get('c') == 4, 'Arabic digits read, spaces tidied, people kept')
long = next((x for x in mine if x['n'].startswith('خخ')), {})
check(len(long.get('n', '')) == 60 and long.get('p') == '' and long.get('c') == 20, 'a long name is capped at 60, letters are no number, people at most 20', long)
check(all(set(x) == {'id', 'n', 'p', 'c', 'st', 'rm'} and x['st'] == 'new' and x['rm'] is True for x in mine), 'each of their names: waiting and removable', mine[:2])
check(all(re.fullmatch(r'\+?\d*', e['p']) for e in inbox(sid).values()), 'stored numbers are + and digits only')
st, a2 = rel('famadd', sid, lid, tok, {'list': [{'n': 'هند', 'p': '0020 109 876 5432'}]})
check(st == 200 and a2.get('added') == 0 and a2.get('dup') == 1, 'a number they already sent is ignored (0020 form)', a2)
st, h = api('host', q=f'&id={sid}&key={key}')
fam = h['fam']
check(len(fam['wait']) == 6 and all(set(x) == {'id', 'h', 'n', 'p', 'c', 'at'} for x in fam['wait']) and fam['links'][0]['sent'] == 6 and fam['links'][0]['wait'] == 6, 'the hosts see the six waiting names and the counts', fam['links'])
# another link cannot see, nor remove, these names
l2, t2 = r2['link']['id'], r2['t']
st, g2 = rel('famget', sid, l2, t2)
check(st == 200 and g2['mine'] == [], 'another link sees none of these names')
hind = by['هند']['id']
st, _ = rel('famdel', sid, l2, t2, {'e': hind})
check(hind in inbox(sid), 'another link cannot remove them')
sara = by['سارة']['id']
st, d = rel('famdel', sid, lid, tok, {'e': sara})
check(st == 200 and sara not in inbox(sid) and len(d['mine']) == 5, 'the relative removes their own waiting name')
# the hosts review
st, _ = api('famset', {'id': sid, 'key': 'wrong', 'in': [hind]})
check(st == 403, 'reviewing needs the hosts\' key')
karim = by['كريم ومراته']['id']
st, s = api('famset', {'id': sid, 'key': key, 'in': [hind, 'nothere'], 'no': [karim]})
check(st == 200 and len(s['fam']['wait']) == 3 and inbox(sid)[hind]['st'] == 'in' and inbox(sid)[karim]['st'] == 'no', 'the hosts mark names added and passed on', s.get('fam', {}).get('links'))
st, g = rel('famget', sid, lid, tok)
gm = {x['id']: x for x in g['mine']}
check(gm[hind]['st'] == 'in' and gm[hind]['rm'] is False and gm[karim]['st'] == 'new' and gm[karim]['rm'] is False, 'the relative sees «added», and a name passed on still reads as received')
st, _ = rel('famdel', sid, lid, tok, {'e': hind})
check(st == 409 and hind in inbox(sid), 'a name already added cannot be removed by the relative')
st, s2 = api('famset', {'id': sid, 'key': key, 'no': [hind]})
check(inbox(sid)[hind]['st'] == 'in', 'a reviewed name stays reviewed')
# stopping a link
st, o = api('famoff', {'id': sid, 'key': key, 'h': l2})
check(st == 200 and next(x for x in o['fam']['links'] if x['id'] == l2)['off'] > 0, 'the hosts stop a link')
check(rel('famget', sid, l2, t2)[0] == 403 and rel('famadd', sid, l2, t2, {'list': [{'n': 'x', 'p': ''}]})[0] == 403, 'a stopped link is refused (403)')
check(api('famoff', {'id': sid, 'key': 'wrong', 'h': lid})[0] == 403, 'stopping needs the hosts\' key')

# ---- caps
sid3, key3 = make(guests=None)
a3 = api('famnew', {'id': sid3, 'key': key3, 'name': 'عمتو'})[1]
big = [{'n': f'ضيف {i}', 'p': f'010{i:08d}'} for i in range(420)]
st, c1 = rel('famadd', sid3, a3['link']['id'], a3['t'], {'list': big})
st, c2 = rel('famadd', sid3, a3['link']['id'], a3['t'], {'list': [{'n': 'كمان', 'p': ''}, {'n': 'وكمان', 'p': ''}]})
check(c1.get('added') == 400 and c2.get('added') == 0 and c2.get('full') == 2, '400 names per link at most', (c1.get('added'), c2))
b3 = api('famnew', {'id': sid3, 'key': key3, 'name': 'خالو'})[1]
fill = []
for i in range(1098):
    fill += [f'f{i:07d}', json.dumps({'h': 'zzzzzz', 'n': f'x{i}', 'p': '', 'c': 0, 'at': 1, 'st': 'in'})]
redis('HSET', 't:hx:' + sid3, *fill)
st, c3 = rel('famadd', sid3, b3['link']['id'], b3['t'], {'list': [{'n': f'ن {i}', 'p': ''} for i in range(5)]})
check(c3.get('added') == 2 and c3.get('full') == 3 and len(inbox(sid3)) == 1500, '1500 names per invitation at most', c3.get('added'))
sid4, key4 = make(guests=None)
made = [api('famnew', {'id': sid4, 'key': key4, 'name': f'قريب {i}'}) for i in range(10)]
st, r11 = api('famnew', {'id': sid4, 'key': key4, 'name': 'الحادي عشر'})
check(all(m[0] == 200 for m in made) and st == 409, '10 links at most', st)
api('famoff', {'id': sid4, 'key': key4, 'h': made[0][1]['link']['id']})
st, r12 = api('famnew', {'id': sid4, 'key': key4, 'name': 'مكان اللي وقف'})
check(st == 200 and len(stored(sid4)['helpers']) == 10 and made[0][1]['link']['id'] not in [x['id'] for x in stored(sid4)['helpers']], 'a stopped link with nothing waiting makes room for a new one')
# rate limit on the relative's writes
codes = [rel('famadd', sid4, r12['link']['id'], r12['t'], {'list': []}, ip='10.99.99.99')[0] for _ in range(62)]
check(codes[0] == 200 and codes[-1] == 429, 'the relative\'s writes are rate-limited', codes[-3:])

# ---- the hidden bride, the event over, cancelled
sidh, keyh = make(guests=None, hideBride=True)
ah = api('famnew', {'id': sidh, 'key': keyh, 'name': 'ماما'})[1]
gh = rel('famget', sidh, ah['link']['id'], ah['t'])[1]
check(gh['inv']['n1'] == 'آدم' and gh['inv']['n2'] == '' and 'سلمى' not in json.dumps(gh, ensure_ascii=False), 'a hidden bride\'s name stays hidden from the relative')
sido, keyo = make(guests=None)
ao = api('famnew', {'id': sido, 'key': keyo, 'name': 'ماما'})[1]
rel('famadd', sido, ao['link']['id'], ao['t'], {'list': [{'n': 'قبل الفرح', 'p': ''}]})
raw = stored(sido)
raw['data']['date'] = '2025-01-10'
redis('SET', 't:inv:' + sido, json.dumps(raw))
go = rel('famget', sido, ao['link']['id'], ao['t'])[1]
check(go.get('over') is True and len(go.get('mine', [])) == 1, 'after the event the relative\'s read says it is over, with their names')
check(rel('famadd', sido, ao['link']['id'], ao['t'], {'list': [{'n': 'بعد الفرح', 'p': ''}]})[0] == 409, 'after the event no names are taken')
check(rel('famdel', sido, ao['link']['id'], ao['t'], {'e': go['mine'][0]['id']})[0] == 409, 'after the event nothing is removed')
check(api('famnew', {'id': sido, 'key': keyo, 'name': 'خالتو'})[0] == 409, 'after the event no new links')
sidc, keyc = make(guests=None)
ac = api('famnew', {'id': sidc, 'key': keyc, 'name': 'ماما'})[1]
api('news', {'id': sidc, 'key': keyc, 'k': 'off', 'note': ''})
gc = rel('famget', sidc, ac['link']['id'], ac['t'])[1]
check(gc.get('off') is True and gc['inv']['date'] == '' and rel('famadd', sidc, ac['link']['id'], ac['t'], {'list': [{'n': 'x', 'p': ''}]})[0] == 409, 'a cancelled event closes the link and shows no date')

# ---- the hosts' phones
sidp, keyp = make(guests=None)
phone, en = Device('/fam/phone'), Device('/fam/en')
api('hpush', {'id': sidp, 'key': keyp, 'sub': phone.sub})
api('hpush', {'id': sidp, 'key': keyp, 'sub': en.sub, 'en': True})
ap = api('famnew', {'id': sidp, 'key': keyp, 'name': 'ماما'})[1]
rel('famadd', sidp, ap['link']['id'], ap['t'], {'list': [{'n': f'ضيف {i}', 'p': ''} for i in range(3)]})
m, e = phone.inbox(), en.inbox()
check(len(m) == 1 and m[0]['title'] == 'وصلكم ٣ أسامي من ماما لضيوفكم' and m[0]['url'] == f'/dashboard?id={sidp}&tab=gs' and 'quiet' not in m[0] and m[0]['lang'] == 'ar', 'the hosts\' phone hears about the new names, opening «الضيوف»', m)
check(len(e) == 1 and e[0]['title'] == 'ماما sent 3 names for your guest list' and e[0]['lang'] == 'en', 'in English on an English device', e)
rel('famadd', sidp, ap['link']['id'], ap['t'], {'list': [{'n': f'ضيف {i}', 'p': ''} for i in range(3, 12)]})
m = phone.inbox()
check(len(m) == 1 and m[0]['title'] == 'وصلكم ١٢ اسم من ماما لضيوفكم' and m[0].get('quiet') == 1 and m[0]['tag'] == f'f-{sidp}-{ap["link"]["id"]}', 'more names soon after update the same alert quietly', m)
rel('famadd', sidp, ap['link']['id'], ap['t'], {'list': [{'n': 'ضيف 1', 'p': ''}]})
check(not phone.inbox(), 'nothing new, no alert')

# ---- deleting the invitation
owner = session('owner-fam@example.com', 'owner')
check(redis('EXISTS', 't:hx:' + sid3) == 1, 'the names are there before')
st, _ = api('adel', {'id': sid3}, tok=owner)
check(st == 200 and redis('EXISTS', 't:hx:' + sid3) == 0, 'deleting the invitation deletes its names')

# ================================================================ the pages
PICKER = """
window.ContactsManager = function () {};
Object.defineProperty(navigator, 'contacts', { configurable: true, value: { select: async (props, opts) => {
  window.__picked = { props, opts };
  return [{ name: ['سارة'], tel: ['+20 122 555 6677'] }, { name: ['هند'], tel: ['02 2345 6789', '0109 876 5432'] }];
} } });
"""
VCF = '\r\n'.join([
    'BEGIN:VCARD', 'VERSION:3.0', 'N:;جدو محمود;;;', 'FN:جدو محمود', 'TEL;TYPE=CELL:+20 100 777 8888', 'END:VCARD',
    'BEGIN:VCARD', 'VERSION:2.1', 'N;CHARSET=UTF-8;ENCODING=QUOTED-PRINTABLE:=D9=88=D9=87=D8=A8=D8=A9;=D8=B9=D9=85=D8=B1=D9=88;;;',
    'FN;CHARSET=UTF-8;ENCODING=QUOTED-PRINTABLE:=D8=B9=D9=85=D8=B1=D9=88 =D9=88=D9=87=', '=D8=A8=D8=A9', 'TEL;CELL:011-1222-3334', 'END:VCARD',
    'BEGIN:VCARD', 'VERSION:3.0', 'FN:خالتو منى', 'TEL;TYPE=CELL:+20 101 234 5678', 'END:VCARD',
    'BEGIN:VCARD', 'VERSION:3.0', 'FN:مدام نادية (تاني)', 'TEL;TYPE=CELL:+201055556666', 'END:VCARD', ''])
ANDROID = 'Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Mobile Safari/537.36'
sidA, keyA = make()
sidG, keyG = make(design='najdi')
sidE, keyE = make(lang='en', n1='Salma', n2='Adam', guests=[{'id': 'e1', 'name': 'Aunt Mona', 'phone': '01012345678'}])

with sync_playwright() as p:
    br = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    PHONE = dict(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
    errs = []

    def watch(pg, tag):
        pg.on('pageerror', lambda e: errs.append(f'{tag}: {e}'))
        pg.on('console', lambda m: errs.append(f'{tag} console: {m.text}') if m.type == 'error' and 'Failed to load resource' not in m.text else None)
        pg.on('dialog', lambda d: d.accept())
        return pg

    def no_sideways(pg, what):
        sw = pg.evaluate('document.documentElement.scrollWidth')
        check(sw <= 391, f'{what}: no sideways scroll ({sw})')

    def dashboard(ctx, sid_, key_, q=''):
        pg = watch(ctx.new_page(), 'dashboard')
        pg.goto(f'{B}/dashboard{q}#k={sid_}.{key_}', wait_until='networkidle')
        pg.wait_for_timeout(1500)
        pg.evaluate('() => { window.__wa = []; window.open = (u) => { window.__wa.push(u); return null; }; window.__copied = ""; navigator.clipboard.writeText = (t) => { window.__copied = t; return Promise.resolve(); }; }')
        return pg

    def make_link(pg, who, group=None, seats=None, tab='الضيوف'):
        pg.locator('.db-tabs button', has_text=tab).click()
        pg.wait_for_timeout(500)
        pg.locator('.fm-ask__btn').click()
        pg.wait_for_timeout(300)
        pg.locator('.fm-name').fill(who)
        if group:
            pg.locator('.fm__sugg button', has_text=group).click()
        if seats:
            pg.locator('.fm-max').select_option(str(seats))
        pg.locator('.fm-make').click()
        pg.wait_for_timeout(900)
        pg.locator('.fm__links li.is-new .fm-wa').click()
        pg.wait_for_timeout(200)
        msg = unquote(pg.evaluate('window.__wa')[-1].split('text=')[1])
        pg.locator('.fm__links li.is-new .fm-copy').click()
        pg.wait_for_timeout(200)
        return msg, pg.evaluate('window.__copied')

    # ---- the hosts make a link from «الضيوف»
    hctx = br.new_context(**PHONE, locale='ar-EG')
    pg = dashboard(hctx, sidA, keyA)
    pg.locator('.db-tabs button', has_text='الضيوف').click()
    pg.wait_for_timeout(400)
    check(pg.locator('.fm-ask__btn', has_text='اطلبوا أسامي من أهلكم').count() == 1, 'hosts: «اطلبوا أسامي من أهلكم» in «الضيوف»')
    msg, url = make_link(pg, 'ماما', group='أهل العروسة', seats=3)
    m = re.search(r'/add/([a-z0-9]+)#([a-z0-9]+)\.([A-Za-z0-9]+)$', url or '')
    check(m and m.group(1) == sidA, 'hosts: «انسخ اللينك» copies /add/<id>#<link>.<secret>', url)
    check(msg.startswith('ممكن تبعتولنا أسامي ضيوفكم لفرح سلمى وآدم؟ اكتبوها أو اختاروها من جهات الاتصال من اللينك ده، وهتوصلنا على طول 🤍') and msg.endswith(url), 'hosts: the WhatsApp message in Egyptian, with the link', msg)
    li = pg.locator('.fm__links li').first.inner_text()
    check('ماما' in li and 'أهل العروسة' in li and 'لسه مفيش أسامي' in li, 'hosts: the link in the list with its group', li)
    if OUT:
        pg.locator('.modal__box').screenshot(path=OUT + '/fam-host-panel.png')
    no_sideways(pg, 'hosts panel')
    aid, atok = m.group(2), m.group(3)
    check(json.loads(redis('GET', 't:inv:' + sidA))['helpers'][0]['group'] == 'أهل العروسة', 'hosts: the group is kept on the server')
    pg.locator('.modal .btn--ghost', has_text='اقفل').last.click()
    pg.close()
    # Gulf and English messages
    pgg = dashboard(hctx, sidG, keyG)
    msg_g, url_g = make_link(pgg, 'أم سعد')
    check(msg_g.startswith('ممكن ترسلون لنا أسماء ضيوفكم لفرح سلمى وآدم؟ اكتبوها أو اختاروها من جهات الاتصال من هالرابط، وبتوصلنا على طول 🤍') and url_g in msg_g, 'hosts: the WhatsApp message in Gulf wording for a Gulf design', msg_g)
    pgg.close()
    pge = dashboard(hctx, sidE, keyE)
    msg_e, url_e = make_link(pge, 'Mum')
    check(msg_e.startswith("Could you send us the names of your guests for Salma & Adam's wedding? Type them in or pick them from your contacts at this link") and url_e in msg_e, 'hosts: the WhatsApp message in English for an English invitation', msg_e)
    pge.close()

    # ---- the relative's page (an Android phone)
    rctx = br.new_context(**PHONE, locale='ar-EG', user_agent=ANDROID)
    rctx.add_init_script(PICKER)
    rp = watch(rctx.new_page(), 'relative')
    rp.goto(url, wait_until='networkidle')
    rp.wait_for_selector('.fm-hero', timeout=8000)
    hero = rp.locator('.fm-hero').inner_text()
    check('أهلًا يا ماما 🤍' in hero and 'سلمى وآدم' in hero and 'فرح' in hero and 'الخميس ١٣ مايو ٢٠٢٧' in hero and 'ضيفوا أسامي ضيوفكم لفرح سلمى وآدم' in hero, 'relative: greeted by name, the names, occasion and date', hero)
    body = rp.locator('body').inner_text()
    check(not any(s in body for s in ['قاعة النيل', 'كورنيش', 'عمرو', 'أهل العروسة']), 'relative: no place, guests or group on the page')
    check(rp.evaluate('document.documentElement.dir') == 'rtl' and rp.evaluate('document.documentElement.lang') == 'ar', 'relative: Arabic, right to left')
    check(rp.locator('.fm-hint').count() == 0 and rp.locator('.fm-contacts').count() == 1, 'relative: «من جهات الاتصال» on Android')
    # paste a list: the same number twice counts once
    rp.locator('.fm-paste').click()
    rp.locator('.fm-in-paste').fill('مدام نادية 01055556666\nأستاذ حسن 01133334444\nنادية تاني 010 5555 6666')
    rp.locator('.fm-in-pasteadd').click()
    rp.wait_for_timeout(700)
    names = rp.locator('.fm-mine__list li b').all_inner_texts()
    check(names == ['مدام نادية', 'أستاذ حسن'], 'relative: pasted list added, the repeated number ignored', names)
    check(rp.get_by_text('وصل اسمين · اسم واحد كان في لستتكم').count() >= 1, 'relative: says how many arrived and how many were there already')
    # a contacts file with Arabic names
    with tempfile.NamedTemporaryFile('w', suffix='.vcf', delete=False, encoding='utf-8') as f:
        f.write(VCF)
        vpath = f.name
    rp.locator('input[type=file]').set_input_files(vpath)
    rp.wait_for_timeout(800)
    names = rp.locator('.fm-mine__list li b').all_inner_texts()
    check(names == ['مدام نادية', 'أستاذ حسن', 'جدو محمود', 'عمرو وهبة', 'خالتو منى'], 'relative: .vcf with Arabic names (quoted-printable too), the number already sent ignored', names)
    # Android contacts
    rp.locator('.fm-contacts').click()
    rp.wait_for_timeout(800)
    names = rp.locator('.fm-mine__list li b').all_inner_texts()
    check(names[-2:] == ['سارة', 'هند'] and rp.evaluate('window.__picked.opts.multiple') is True, 'relative: picked from the phone\'s contacts', names)
    # typed one by one, with how many people
    rp.locator('.fm-in-name').fill('عم فتحي')
    rp.locator('.fm-in-phone').fill('0122 222 3333')
    rp.locator('.fm-in-c').select_option('2')
    rp.locator('.fm-in-add').click()
    rp.wait_for_timeout(700)
    last = rp.locator('.fm-mine__list li').last.inner_text()
    check('عم فتحي' in last and '01222223333' in last and 'فردين' in last and 'وصل' in last, 'relative: typed a name, number and people', last)
    check(rp.locator('.fm-in-name').input_value() == '', 'relative: the form is ready for the next name')
    rp.locator('.fm-in-name').fill('رقم غلط')
    rp.locator('.fm-in-phone').fill('12')
    rp.locator('.fm-in-add').click()
    rp.wait_for_timeout(300)
    check(rp.get_by_text('الرقم مش مظبوط. اكتبوه بالأرقام.').count() >= 1 and len(rp.locator('.fm-mine__list li').all()) == 8, 'relative: a broken number is caught before sending')
    rp.locator('.fm-in-name').fill('')
    rp.locator('.fm-in-phone').fill('')
    # remove one that is still waiting
    rp.locator('.fm-mine__list li', has_text='أستاذ حسن').locator('.fm-rm').click()
    rp.wait_for_timeout(700)
    names = rp.locator('.fm-mine__list li b').all_inner_texts()
    check('أستاذ حسن' not in names and len(names) == 7 and not any(x['n'] == 'أستاذ حسن' for x in inbox(sidA).values()), 'relative: removed a waiting name, on the server too', names)
    if OUT:
        rp.screenshot(path=OUT + '/fam-relative-ar.png', full_page=True)
    no_sideways(rp, 'relative page')
    rp.reload(wait_until='networkidle')
    rp.wait_for_selector('.fm-mine__list', timeout=8000)
    check(len(rp.locator('.fm-mine__list li').all()) == 7 and rp.locator('.fm-st--in').count() == 0, 'relative: after a reload their list is still there, all waiting')

    # ---- the hosts review
    pg = dashboard(hctx, sidA, keyA)
    line = pg.locator('.fm-line')
    check(line.count() == 1 and 'وصلكم ٧ أسامي من ماما لضيوفكم' in line.inner_text(), 'hosts: a line on the overview while names wait', line.inner_text() if line.count() else '')
    line.locator('button').click()
    pg.wait_for_timeout(600)
    card = pg.locator('.fm-card')
    check(card.count() == 1 and 'وصلكم ٧ أسامي من ماما — راجعوهم' in card.inner_text(), 'hosts: the review card at the top of «الضيوف»', card.inner_text() if card.count() else '')
    card.locator('.fm-open').click()
    pg.wait_for_timeout(300)
    mona = card.locator('.fm-rev li', has_text='خالتو منى')
    check(mona.locator('.fm-dup', has_text='موجود عندكم').count() == 1 and not mona.locator('input').is_checked(), 'hosts: a guest already on the list (same number, +20 form) is flagged and unticked')
    check(card.locator('.fm-rev li.is-dup').count() == 1 and card.locator('.fm-rev input:checked').count() == 6, 'hosts: the other six are ticked')
    check('ضيفهم (٦)' in card.locator('.fm-add').inner_text() and 'مش عايزهم (١)' in card.locator('.fm-drop').inner_text(), 'hosts: «ضيفهم (٦)» and «مش عايزهم (١)»')
    if OUT:
        pg.evaluate("() => document.querySelectorAll('header, .sale').forEach((h) => { h.style.position = 'static'; })")
        card.screenshot(path=OUT + '/fam-review.png')
    no_sideways(pg, 'review card')
    card.locator('.fm-add').click()
    pg.wait_for_timeout(1200)
    gl = next(x for x in pg.evaluate(f"JSON.parse(localStorage.getItem('{KEY}'))") if x.get('sid') == sidA)['guests']
    new = {x['name']: x for x in gl if x['id'] not in ('g1', 'g2')}
    check(sorted(new) == sorted(['مدام نادية', 'جدو محمود', 'عمرو وهبة', 'سارة', 'هند', 'عم فتحي']) and len(gl) == 8, 'hosts: «ضيفهم» added the six, not the guest they had', sorted(new))
    check(all(x['group'] == 'أهل العروسة' for x in new.values()) and new['عم فتحي']['max'] == 2 and new['جدو محمود']['max'] == 3, 'hosts: with the link\'s group and seats (the relative\'s own number when smaller)', [(k, v['group'], v['max']) for k, v in new.items()])
    check(pg.locator('table.tbl tbody tr', has_text='جدو محمود').count() == 1, 'hosts: they show in the guest table')
    card = pg.locator('.fm-card')
    check(card.count() == 1 and 'وصلكم اسم واحد من ماما' in card.inner_text(), 'hosts: the card now holds only the one they already had')
    card.locator('.fm-drop').click()
    pg.wait_for_timeout(900)
    check(pg.locator('.fm-card').count() == 0, 'hosts: «مش عايزهم» clears the rest')
    srv_guests = json.loads(redis('GET', 't:hd:' + sidA))
    check(len(srv_guests) == 8 and any(x['name'] == 'هند' and x['group'] == 'أهل العروسة' for x in srv_guests), 'hosts: the guest list was pushed to the server')
    pg.reload(wait_until='networkidle')
    pg.wait_for_timeout(1500)
    pg.locator('.db-tabs button', has_text='الضيوف').click()
    pg.wait_for_timeout(500)
    check(pg.locator('table.tbl tbody tr').count() == 8 and pg.locator('.fm-card').count() == 0 and pg.locator('.fm-line').count() == 0, 'hosts: after a reload the new guests are there and nothing waits')
    # the relative now sees «اتضاف»
    rp.reload(wait_until='networkidle')
    rp.wait_for_selector('.fm-mine__list', timeout=8000)
    check(rp.locator('.fm-st--in').count() == 7 and rp.locator('.fm-rm').count() == 0, 'relative: every name reads «اتضاف» and can no longer be removed')
    check('اتضاف' in rp.locator('.fm-mine__list li').first.inner_text(), 'relative: «اتضاف» on the name')
    # the hosts stop the link: the page closes politely
    pg.locator('.fm-ask__btn').click()
    pg.wait_for_timeout(300)
    pg.locator('.fm__links li', has_text='ماما').locator('.fm-stop').click()
    pg.wait_for_timeout(800)
    check(pg.locator('.fm__links li', has_text='ماما').locator('.fm__off').count() == 1, 'hosts: «وقّف اللينك» marks it stopped')
    pg.close()
    rp.reload(wait_until='networkidle')
    rp.wait_for_timeout(800)
    check('اللينك ده مبقاش شغال' in rp.locator('body').inner_text() and rp.locator('.fm-one').count() == 0, 'relative: a stopped link shows the closed message')
    rp.goto('about:blank')
    rp.goto(url.rsplit('.', 1)[0] + '.WrongSecretWrongSecret12', wait_until='networkidle')
    rp.wait_for_timeout(800)
    check('اللينك ده مبقاش شغال' in rp.locator('body').inner_text() and 'This link isn\'t open anymore' in rp.locator('body').inner_text(), 'relative: a wrong secret shows the closed message (both languages)')
    no_sideways(rp, 'closed page')
    rp.goto(f'{B}/add/{sidA}', wait_until='networkidle')
    rp.wait_for_timeout(500)
    check('اللينك ده مبقاش شغال' in rp.locator('body').inner_text(), 'relative: a link with no secret shows the closed message')

    # ---- Gulf and English pages
    gp = watch(rctx.new_page(), 'relative gulf')
    gp.goto(url_g, wait_until='networkidle')
    gp.wait_for_selector('.fm-hero', timeout=8000)
    gh = gp.locator('main').inner_text()
    check('هلا أم سعد 🤍' in gh and 'أضيفوا أسماء ضيوفكم لفرح سلمى وآدم' in gh and 'الأسماء اللي أرسلتوها' in gh, 'relative: Gulf wording for a Gulf design', gh[:200])
    gp.close()
    ectx = br.new_context(**PHONE, locale='en-US')
    ep = watch(ectx.new_page(), 'relative en')
    ep.goto(url_e, wait_until='networkidle')
    ep.wait_for_selector('.fm-hero', timeout=8000)
    eh = ep.locator('main').inner_text()
    check('Hello Mum 🤍' in eh and 'Salma & Adam' in eh and 'Thursday, May 13, 2027' in eh and "Add your guests' names for Salma & Adam's wedding" in eh and ep.evaluate('document.documentElement.dir') == 'ltr', 'relative: English page, left to right', eh[:200])
    check(not re.search(r'[\u0600-\u06FF]', eh), 'relative: no Arabic on the English page', re.findall(r'[\u0600-\u06FF]+', eh)[:5])
    ep.locator('.fm-in-name').fill('Uncle Sami')
    ep.locator('.fm-in-phone').fill('+971 50 123 4567')
    ep.locator('.fm-in-add').click()
    ep.wait_for_timeout(700)
    check('Uncle Sami' in ep.locator('.fm-mine__list').inner_text() and 'Received' in ep.locator('.fm-mine__list').inner_text(), 'relative: English list says «Received»')
    if OUT:
        ep.screenshot(path=OUT + '/fam-relative-en.png', full_page=True)
    no_sideways(ep, 'English relative page')
    ep.close()
    # the event is over
    raw = stored(sidE)
    raw['data']['date'] = '2025-01-10'
    redis('SET', 't:inv:' + sidE, json.dumps(raw))
    ep = watch(ectx.new_page(), 'relative over')
    ep.goto(url_e, wait_until='networkidle')
    ep.wait_for_selector('.fm-over', timeout=8000)
    check('The celebration is over' in ep.locator('main').inner_text() and ep.locator('.fm-one').count() == 0 and 'Uncle Sami' in ep.locator('.fm-mine__list').inner_text(), 'relative: after the event the page says it is over and keeps their list')
    ep.close()
    raw = stored(sidG)
    raw['data']['date'] = '2025-01-10'
    redis('SET', 't:inv:' + sidG, json.dumps(raw))
    gp = watch(rctx.new_page(), 'relative gulf over')
    gp.goto(url_g, wait_until='networkidle')
    gp.wait_for_selector('.fm-over', timeout=8000)
    check('المناسبة خلصت' in gp.locator('main').inner_text(), 'relative: «المناسبة خلصت» in Arabic')
    gp.close()

    # ---- English dashboard
    dctx = br.new_context(**PHONE, locale='en-US')
    sidD, keyD = make()
    aD = api('famnew', {'id': sidD, 'key': keyD, 'name': 'ماما', 'group': 'أهل العريس'})[1]
    rel('famadd', sidD, aD['link']['id'], aD['t'], {'list': [{'n': 'خالتو منى', 'p': '01012345678'}, {'n': 'هالة', 'p': '01155554444'}]})
    pd = dashboard(dctx, sidD, keyD, '?lang=en')
    check('Your family sent' in (pd.locator('.fm-line').inner_text() if pd.locator('.fm-line').count() else '') or 'ماما sent 2 names' in (pd.locator('.fm-line').inner_text() if pd.locator('.fm-line').count() else ''), 'English dashboard: the overview line')
    pd.locator('.db-tabs button', has_text='Guests').click()
    pd.wait_for_timeout(500)
    ct = pd.locator('.fm-card').inner_text()
    check('ماما sent 2 names — review them' in ct and 'Review them' in ct, 'English dashboard: the review card', ct)
    pd.locator('.fm-open').click()
    pd.wait_for_timeout(300)
    ct = pd.locator('.fm-card').inner_text()
    check('Already on your list' in ct and 'Add them (1)' in ct and "We don't want them (1)" in ct, 'English dashboard: the review list', ct)
    check('Ask your family for names' in pd.locator('.fm-ask').inner_text(), 'English dashboard: the button')
    pd.locator('.fm-ask__btn').click()
    pd.wait_for_timeout(300)
    mt = pd.locator('.modal__box').inner_text()
    check('Names from your family' in mt and 'Who will send the names?' in mt and 'Make the link' in mt and '2 to review' in mt, 'English dashboard: the links panel', mt[:300])
    no_sideways(pd, 'English dashboard')
    pd.close()
    # the sample invitation has no links
    sp = watch(br.new_context(**PHONE, locale='ar-EG').new_page(), 'demo')
    sp.goto(f'{B}/dashboard', wait_until='domcontentloaded')
    sp.evaluate(f"localStorage.setItem('{KEY}', JSON.stringify([{{id: 'demo', demo: true, status: 'live', occ: 'wedding', n1: 'سلمى', n2: 'آدم', design: 'velvet', date: '2027-05-13', time: '20:00', guests: [], program: [], story: [], faq: [], asks: [], gifts: []}}]))")
    sp.goto(f'{B}/dashboard?id=demo', wait_until='domcontentloaded')
    sp.wait_for_selector('.db-tabs', timeout=10000)
    sp.locator('.db-tabs button', has_text='الضيوف').click()
    sp.wait_for_timeout(300)
    check(sp.locator('.fm-ask').count() == 0, 'the sample invitation has no «اطلبوا أسامي من أهلكم»')
    sp.close()
    check(not errs, 'no JS errors' + ('' if not errs else ': ' + ' | '.join(errs[:4])))
    br.close()

print('\n' + ('ALL GOOD' if not fails else f'{len(fails)} FAILED'))
sys.exit(1 if fails else 0)
