// Web Push without dependencies: VAPID signing (RFC 8292) and aes128gcm payload encryption (RFC 8291).
// Used by api/t.js for order alerts. The underscore keeps Vercel from turning this file into its own function.
const crypto = require('crypto');

const b64u = (buf) => Buffer.from(buf).toString('base64').replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
const unb64u = (v) => Buffer.from(String(v || '').replace(/-/g, '+').replace(/_/g, '/'), 'base64');

// browsers' own push services only (Chrome/Android, Firefox, Safari/iOS, Edge)
const PUSH_HOST = /(^|\.)(fcm\.googleapis\.com|android\.googleapis\.com|push\.services\.mozilla\.com|push\.apple\.com|notify\.windows\.com)$/;
function endpointOk(ep, dev) {
  let u;
  try { u = new URL(String(ep || '')); } catch (e) { return false; }
  if (u.protocol === 'https:' && PUSH_HOST.test(u.hostname)) return true;
  return !!dev && u.protocol === 'http:' && u.hostname === '127.0.0.1';
}

// a new VAPID key pair: the public key as browsers want it, the private key as JWK
function newVapid() {
  const { privateKey } = crypto.generateKeyPairSync('ec', { namedCurve: 'prime256v1' });
  const jwk = privateKey.export({ format: 'jwk' });
  return { pub: b64u(Buffer.concat([Buffer.from([4]), unb64u(jwk.x), unb64u(jwk.y)])), jwk };
}

// Authorization header for one push service (the JWT audience is the endpoint's origin)
function vapidAuth(v, endpoint, contact, now = Date.now()) {
  const head = b64u(JSON.stringify({ typ: 'JWT', alg: 'ES256' }));
  const claims = b64u(JSON.stringify({ aud: new URL(endpoint).origin, exp: Math.floor(now / 1000) + 12 * 3600, sub: contact }));
  const key = crypto.createPrivateKey({ key: v.jwk, format: 'jwk' });
  const sig = crypto.sign('sha256', Buffer.from(head + '.' + claims), { key, dsaEncoding: 'ieee-p1363' });
  return `vapid t=${head}.${claims}.${b64u(sig)}, k=${v.pub}`;
}

// one aes128gcm record for the device keys from PushSubscription.toJSON().keys.
// `fixed` ({ priv, salt }) is only for checking against the RFC 8291 test vector.
function encrypt(keys, text, fixed) {
  const uaPub = unb64u(keys && keys.p256dh);
  const auth = unb64u(keys && keys.auth);
  if (uaPub.length !== 65 || auth.length !== 16) throw new Error('push keys');
  const ecdh = crypto.createECDH('prime256v1');
  if (fixed) ecdh.setPrivateKey(fixed.priv); else ecdh.generateKeys();
  const asPub = ecdh.getPublicKey();
  const secret = ecdh.computeSecret(uaPub);
  const salt = fixed ? fixed.salt : crypto.randomBytes(16);
  const hmac = (k, d) => crypto.createHmac('sha256', k).update(d).digest();
  const ikm = hmac(hmac(auth, secret), Buffer.concat([Buffer.from('WebPush: info\0'), uaPub, asPub, Buffer.from([1])]));
  const prk = hmac(salt, ikm);
  const cek = hmac(prk, Buffer.from('Content-Encoding: aes128gcm\0\x01')).subarray(0, 16);
  const nonce = hmac(prk, Buffer.from('Content-Encoding: nonce\0\x01')).subarray(0, 12);
  const c = crypto.createCipheriv('aes-128-gcm', cek, nonce);
  const body = Buffer.concat([c.update(Buffer.concat([Buffer.from(text, 'utf8'), Buffer.from([2])])), c.final(), c.getAuthTag()]);
  const head = Buffer.alloc(21);
  salt.copy(head, 0);
  head.writeUInt32BE(4096, 16);
  head[20] = 65;
  return Buffer.concat([head, asPub, body]);
}

// POST one message; resolves to the push service's HTTP status (0 when it could not be reached)
async function send(v, sub, msg, contact, ms = 4000) {
  const ctl = new AbortController();
  const t = setTimeout(() => ctl.abort(), ms);
  try {
    const r = await fetch(sub.endpoint, {
      method: 'POST', signal: ctl.signal, body: encrypt(sub.keys, JSON.stringify(msg)),
      headers: { Authorization: vapidAuth(v, sub.endpoint, contact), 'Content-Encoding': 'aes128gcm', 'Content-Type': 'application/octet-stream', TTL: '86400', Urgency: 'high' }
    });
    return r.status;
  } catch (e) { return 0; } finally { clearTimeout(t); }
}

module.exports = { b64u, unb64u, endpointOk, newVapid, vapidAuth, encrypt, send };
