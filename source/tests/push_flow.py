"""Order alerts end to end on the local server (node source/dev.mjs 8790), with a stand-in push service on 127.0.0.1:8799.
Checks: subscribe, test alert, a real order upload, gone devices dropped, alerts stop for a switched-off team account.
python3 source/tests/push_flow.py"""
import base64
import hashlib
import http.server
import json
import os
import threading
import urllib.request
from cryptography.hazmat.primitives import hashes, hmac, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import encode_dss_signature
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

B = 'http://127.0.0.1:8790'
got = []


class Push(http.server.BaseHTTPRequestHandler):
    def do_POST(self):
        body = self.rfile.read(int(self.headers.get('Content-Length', 0)))
        got.append((self.path, dict(self.headers), body))
        self.send_response(410 if self.path.endswith('/gone') else 201)
        self.end_headers()

    def log_message(self, *a):
        pass


srv = http.server.HTTPServer(('127.0.0.1', 8799), Push)
threading.Thread(target=srv.serve_forever, daemon=True).start()


def b64d(s):
    return base64.urlsafe_b64decode(s + '=' * (-len(s) % 4))


def b64e(b):
    return base64.urlsafe_b64encode(b).decode().rstrip('=')


def redis(*cmd):
    r = urllib.request.urlopen(urllib.request.Request(B + '/__redis', json.dumps(list(cmd)).encode(), {'Content-Type': 'application/json'}))
    return json.loads(r.read())['result']


def api(a, body=None, tok=None):
    h = {'Content-Type': 'application/json'}
    if tok:
        h['Authorization'] = 'Bearer ' + tok
    req = urllib.request.Request(f'{B}/api/t?a={a}', json.dumps(body).encode() if body is not None else None, h, method='POST' if body is not None else 'GET')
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


def H(key, data):
    h = hmac.HMAC(key, hashes.SHA256())
    h.update(data)
    return h.finalize()


def device():
    k = ec.generate_private_key(ec.SECP256R1())
    return k, os.urandom(16)


def sub_of(k, auth, path):
    pub = k.public_key().public_bytes(serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint)
    return {'endpoint': 'http://127.0.0.1:8799' + path, 'keys': {'p256dh': b64e(pub), 'auth': b64e(auth)}}


def open_msg(k, auth, body):
    salt, as_pub, ct = body[:16], body[21:86], body[86:]
    ua_pub = k.public_key().public_bytes(serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint)
    secret = k.exchange(ec.ECDH(), ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), as_pub))
    prk = H(salt, H(H(auth, secret), b'WebPush: info\x00' + ua_pub + as_pub + b'\x01'))
    pt = AESGCM(H(prk, b'Content-Encoding: aes128gcm\x00\x01')[:16]).decrypt(H(prk, b'Content-Encoding: nonce\x00\x01')[:12], ct, None)
    return json.loads(pt[:-1])


def jwt_ok(auth_header, server_key):
    t, k = [x.strip()[2:] for x in auth_header[len('vapid '):].split(',')]
    h64, c64, s64 = t.split('.')
    sig = b64d(s64)
    pub = ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), b64d(k))
    pub.verify(encode_dss_signature(int.from_bytes(sig[:32], 'big'), int.from_bytes(sig[32:], 'big')), f'{h64}.{c64}'.encode(), ec.ECDSA(hashes.SHA256()))
    return k == server_key and json.loads(b64d(c64))['aud'] == 'http://127.0.0.1:8799'


fails = []
def check(name, cond, extra=''):
    print(('ok   ' if cond else 'FAIL ') + name, extra)
    if not cond:
        fails.append(name)


owner = session('owner@example.com', 'owner')
staff = session('team@example.com', 'staff')
st, k0 = api('pushkey', tok=owner)
check('pushkey for the owner', st == 200 and len(b64d(k0['key'])) == 65, k0)
check('pushkey needs a login', api('pushkey')[0] == 403)
check('a non-push host is refused', api('pushsub', {'sub': {'endpoint': 'https://example.com/x', 'keys': {}}}, owner)[0] == 400)

dk, da = device()
st, r = api('pushsub', {'sub': sub_of(dk, da, '/push/owner-phone')}, owner)
check('owner subscribes a device', st == 200 and r.get('mine') == 1, r)
sk, sa = device()
api('pushsub', {'sub': sub_of(sk, sa, '/push/team-phone')}, staff)
gk, ga = device()
api('pushsub', {'sub': sub_of(gk, ga, '/push/gone')}, owner)

got.clear()
st, r = api('pushtest', {}, owner)
check('test alert goes only to the owner devices', st == 200 and r['devices'] == 2 and r['ok'] == 1 and r['gone'] == 1, r)
p0 = [g for g in got if g[0] == '/push/owner-phone']
check('test alert arrives', len(p0) == 1)
if p0:
    hdr = p0[0][1]
    check('headers', hdr.get('Content-Encoding') == 'aes128gcm' and hdr.get('TTL') == '86400' and hdr.get('Urgency') == 'high', {k: hdr.get(k) for k in ('Content-Encoding', 'TTL', 'Urgency')})
    check('VAPID signature and key', jwt_ok(hdr['Authorization'], k0['key']))
    m = open_msg(dk, da, p0[0][2])
    check('test alert decrypts on the device', m['title'].startswith('طلّة') and m['url'] == '/admin#orders', m)
check('gone device was dropped', api('pushkey', tok=owner)[1]['mine'] == 1)

# a real order upload alerts the owner and the team
got.clear()
png = 'data:image/png;base64,' + base64.b64encode(b'\x89PNG\r\n\x1a\n' + b'0' * 64).decode()
inv = {'occ': 'wedding', 'n1': 'سلمى', 'n2': 'آدم', 'design': 'velvet', 'date': '2027-05-13', 'time': '20:00', 'venue': 'قاعة النيل'}
st, r = api('submit', {'inv': inv, 'pay': {'method': 'instapay', 'payer': 'Test', 'phone': '0100', 'amount': 1250, 'cur': 'EGP', 'base': 1250}, 'proof': png})
check('order submitted', st == 200 and r.get('status') == 'pending', r)
paths = sorted(g[0] for g in got)
check('order alert reaches owner and team', paths == ['/push/owner-phone', '/push/team-phone'], paths)
for path, k, a in (('/push/owner-phone', dk, da), ('/push/team-phone', sk, sa)):
    for g in got:
        if g[0] == path:
            m = open_msg(k, a, g[2])
            check('order alert text ' + path, m['title'] == 'طلب جديد مستني مراجعة' and 'فرح سلمى وآدم' in m['body'] and '1,250 ج.م' in m['body'] and m['tag'].startswith('o-'), m)

# a switched-off team account stops getting alerts and its device is dropped
u = json.loads(redis('GET', 't:usr:team@example.com'))
u['off'] = True
redis('SET', 't:usr:team@example.com', json.dumps(u))
got.clear()
api('submit', {'inv': inv, 'pay': {'method': 'vf', 'amount': 900, 'cur': 'EGP'}, 'proof': png})
check('switched-off team gets nothing', sorted(g[0] for g in got) == ['/push/owner-phone'], sorted(g[0] for g in got))
check('their device is removed', redis('HLEN', 't:push') == 1)

# switching off on the device removes it
st, r = api('pushdel', {'endpoint': 'http://127.0.0.1:8799/push/owner-phone'}, owner)
check('owner turns alerts off', st == 200 and api('pushkey', tok=owner)[1]['mine'] == 0)
got.clear()
api('submit', {'inv': inv, 'pay': {'method': 'vf', 'amount': 900, 'cur': 'EGP'}, 'proof': png})
check('no devices, no alerts, order still saved', got == [])
srv.shutdown()
print('ALL OK' if not fails else 'FAILED: ' + ', '.join(fails))
raise SystemExit(1 if fails else 0)
