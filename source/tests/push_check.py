"""Check api/_push.js (order alerts) against the Web Push specs, with an independent Python decoder.
  1. RFC 8291 appendix A: the exact encrypted message for the published keys and salt.
  2. Round trip: Node encrypts for fresh device keys, Python decrypts (cryptography lib).
  3. VAPID (RFC 8292): the JWT claims and its ES256 signature verify with the public key in k=.
python3 source/tests/push_check.py"""
import base64
import json
import os
import subprocess
from cryptography.hazmat.primitives import hashes, hmac, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import encode_dss_signature
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

HERE = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.join(HERE, '..', '..', 'api', '_push.js')


def b64d(s):
    return base64.urlsafe_b64decode(s + '=' * (-len(s) % 4))


def b64e(b):
    return base64.urlsafe_b64encode(b).decode().rstrip('=')


def node(js, *args):
    out = subprocess.run(['node', '-e', f'const P = require({json.dumps(MOD)}); const a = process.argv.slice(1); {js}', *args], capture_output=True, text=True, check=True)
    return out.stdout.strip()


def H(key, data):
    h = hmac.HMAC(key, hashes.SHA256())
    h.update(data)
    return h.finalize()


def decrypt(msg, ua_priv, auth):
    salt, rs, idlen = msg[:16], int.from_bytes(msg[16:20], 'big'), msg[20]
    as_pub = msg[21:21 + idlen]
    ct = msg[21 + idlen:]
    assert rs == 4096 and idlen == 65, (rs, idlen)
    ua_pub = ua_priv.public_key().public_bytes(serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint)
    secret = ua_priv.exchange(ec.ECDH(), ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), as_pub))
    ikm = H(H(auth, secret), b'WebPush: info\x00' + ua_pub + as_pub + b'\x01')
    prk = H(salt, ikm)
    cek = H(prk, b'Content-Encoding: aes128gcm\x00\x01')[:16]
    nonce = H(prk, b'Content-Encoding: nonce\x00\x01')[:12]
    pt = AESGCM(cek).decrypt(nonce, ct, None)
    assert pt.endswith(b'\x02'), 'last-record delimiter'
    return pt[:-1].decode()


ok = True
# 1. RFC 8291 appendix A
vec = dict(
    plain='V2hlbiBJIGdyb3cgdXAsIEkgd2FudCB0byBiZSBhIHdhdGVybWVsb24',
    as_priv='yfWPiYE-n46HLnH0KqZOF1fJJU3MYrct3AELtAQ-oRw',
    ua_pub='BCVxsr7N_eNgVRqvHtD0zTZsEc6-VV-JvLexhqUzORcxaOzi6-AYWXvTBHm4bjyPjs7Vd8pZGH6SRpkNtoIAiw4',
    ua_priv='q1dXpw3UpT5VOmu_cf_v6ih07Aems3njxI-JWgLcM94',
    salt='DGv6ra1nlYgDCS1FRnbzlw',
    auth='BTBZMqHH6r4Tts7J_aSIgg',
    final='DGv6ra1nlYgDCS1FRnbzlwAAEABBBP4z9KsN6nGRTbVYI_c7VJSPQTBtkgcy27mlmlMoZIIgDll6e3vCYLocInmYWAmS6TlzAC8wEqKK6PBru3jl7A_yl95bQpu6cVPTpK4Mqgkf1CXztLVBSt2Ks3oZwbuwXPXLWyouBWLVWGNWQexSgSxsj_Qulcy4a-fN')
got = node("const unb = (s) => Buffer.from(s.replace(/-/g, '+').replace(/_/g, '/'), 'base64'); process.stdout.write(P.b64u(P.encrypt({ p256dh: a[0], auth: a[1] }, unb(a[2]).toString('utf8'), { priv: unb(a[3]), salt: unb(a[4]) })));",
           vec['ua_pub'], vec['auth'], vec['plain'], vec['as_priv'], vec['salt'])
same = got == vec['final']
ok &= same
print('RFC 8291 test vector:', 'match' if same else 'MISMATCH')
ua_priv_v = ec.derive_private_key(int.from_bytes(b64d(vec['ua_priv']), 'big'), ec.SECP256R1())
print('  decrypts with the RFC device key:', decrypt(b64d(got), ua_priv_v, b64d(vec['auth'])))

# 2. round trip with fresh device keys and Arabic text
ua = ec.generate_private_key(ec.SECP256R1())
ua_pub = b64e(ua.public_key().public_bytes(serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint))
auth = os.urandom(16)
text = json.dumps({'title': 'طلب جديد مستني مراجعة', 'body': 'فرح سلمى وآدم · 1,250 ج.م إنستاباي', 'url': '/admin#orders'}, ensure_ascii=False)
enc = node("process.stdout.write(P.b64u(P.encrypt({ p256dh: a[0], auth: a[1] }, a[2])));", ua_pub, b64e(auth), text)
back = decrypt(b64d(enc), ua, auth)
ok &= back == text
print('round trip:', 'ok' if back == text else 'FAILED', '|', back)

# 3. VAPID header
hdr = node("const v = P.newVapid(); process.stdout.write(P.vapidAuth(v, 'https://fcm.googleapis.com/fcm/send/abc:def', 'https://talla-ochre.vercel.app'));")
t_part, k_part = [x.strip() for x in hdr[len('vapid '):].split(',')]
jwt, k = t_part[2:], k_part[2:]
h64, c64, s64 = jwt.split('.')
claims = json.loads(b64d(c64))
pub = ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), b64d(k))
sig = b64d(s64)
try:
    pub.verify(encode_dss_signature(int.from_bytes(sig[:32], 'big'), int.from_bytes(sig[32:], 'big')), f'{h64}.{c64}'.encode(), ec.ECDSA(hashes.SHA256()))
    good = True
except Exception:
    good = False
good &= json.loads(b64d(h64)) == {'typ': 'JWT', 'alg': 'ES256'} and claims['aud'] == 'https://fcm.googleapis.com' and claims['sub'].startswith('https://') and len(b64d(k)) == 65
ok &= good
print('VAPID JWT:', 'valid' if good else 'INVALID', claims)
print('ALL OK' if ok else 'SOMETHING FAILED')
raise SystemExit(0 if ok else 1)
