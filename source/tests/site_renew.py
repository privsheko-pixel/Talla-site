"""Website subscription renewal, end to end on the local server (node source/dev.mjs 8790).
Checks: first payment and approval, renewal near the end (site stays up, year added on top), the public site never shows
payment details, a refused renewal keeps the old end date, automatic renewal and its undo, and renewing a site that ended.
python3 source/tests/site_renew.py"""
import hashlib
import json
import os
import time
import urllib.request

B = 'http://127.0.0.1:8790'
DAY = 86400 * 1000
YEAR = 365 * DAY
PNG = 'data:image/png;base64,' + 'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=='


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


def session(email, role, sites=None):
    tok = 'T' + os.urandom(20).hex()
    u = {'email': email, 'name': role, 'role': role, 'salt': 'x', 'ph': 'x', 'created': 1}
    if sites is not None:
        u['sites'] = sites
    redis('SET', 't:usr:' + email, json.dumps(u))
    redis('SET', 't:ses:' + hashlib.sha256(tok.encode()).hexdigest(), email)
    return tok


def site(h):
    return json.loads(redis('GET', 't:site:' + h))


def put(h, **kw):
    s = site(h)
    s.update(kw)
    redis('SET', 't:site:' + h, json.dumps(s))


def pay(h, tok, amount=1000):
    return api('spay', {'h': h, 'proof': PNG, 'pay': {'method': 'instapay', 'payer': 'Test payer', 'phone': '01000000000', 'amount': amount, 'cur': 'EGP'}}, tok)


fails = []
def check(name, cond, extra=''):
    print(('ok   ' if cond else 'FAIL ') + name, extra)
    if not cond:
        fails.append(name)


def near(a, b, tol=60 * 1000):
    return abs(a - b) < tol


redis('SET', 't:cfg', json.dumps({'auto': False}))
owner = session('owner@example.com', 'owner')
h = 'renew-' + os.urandom(3).hex()
cust = session('customer@example.com', 'customer', [])
st, s = api('ssave', {'h': h, 'site': {'type': 'biz', 'name': 'Test bakery', 'phone': '01000000000'}}, cust)
check('customer makes a site', st == 200 and s.get('status') == 'draft', st)

# first year
st, s = pay(h, cust)
check('first transfer waits for review', st == 200 and s['status'] == 'pending' and not s.get('renew'), s.get('status'))
st, s = api('sdecide', {'h': h, 'action': 'approve'}, owner)
check('approval publishes for a year', s['status'] == 'live' and near(s['until'], time.time() * 1000 + YEAR), s.get('until'))

# renewal 10 days before the end
end = int(time.time() * 1000) + 10 * DAY
put(h, until=end)
st, s = pay(h, cust, 1000)
check('renewal keeps the site live', st == 200 and s['status'] == 'live', s.get('status'))
check('renewal waits for review', s.get('renew') and s['renew']['auto'] is False, s.get('renew'))
check('end date unchanged until approved', s['until'] == end)
check('first payment kept in the history', len(s.get('paid') or []) == 1 and s['paid'][0]['amount'] == 1000)
st, pub = api('sget', q='&h=' + h)
check('public site still opens during review', pub.get('status') == 'live', pub.get('status'))
check('public site hides payments and notes', not any(k in pub['site'] for k in ('pay', 'paid', 'owner', 'renew', 'rnote', 'note')), list(pub['site'].keys()))
st, s = pay(h, cust, 1000)
check('a second screenshot replaces the pending one', len(s.get('paid') or []) == 1)
st, s = api('sdecide', {'h': h, 'action': 'approve'}, owner)
check('approved renewal adds a year on top of the old end', s['until'] == end + YEAR and not s.get('renew') and s['status'] == 'live', (s['until'] - end) / DAY)

# refused renewal
end2 = s['until']
st, s = pay(h, cust, 999)
st, s = api('sdecide', {'h': h, 'action': 'reject', 'note': 'المبلغ ناقص'}, owner)
check('refused renewal keeps the end date and the site', s['until'] == end2 and s['status'] == 'live' and not s.get('renew'))
check('refusal reason goes to the customer', s.get('rnote') == 'المبلغ ناقص')
check('last accepted payment is back on record', s['pay']['amount'] == 1000 and len(s.get('paid') or []) == 1, s.get('pay'))

# automatic renewal and its undo
redis('SET', 't:cfg', json.dumps({'auto': True}))
st, s = pay(h, cust, 1000)
check('automatic renewal adds the year at once', s['until'] == end2 + YEAR and s['renew']['auto'] is True and not s.get('rnote'))
st, s = api('sdecide', {'h': h, 'action': 'reject', 'note': 'مفيش تحويل'}, owner)
check('refusing an automatic renewal takes the year back', s['until'] == end2 and not s.get('renew'), (s['until'] - end2) / DAY)
st, s = pay(h, cust, 1000)
st, s = api('sdecide', {'h': h, 'action': 'approve'}, owner)
check('confirming an automatic renewal adds nothing more', s['until'] == end2 + YEAR and not s.get('renew'))
redis('SET', 't:cfg', json.dumps({'auto': False}))

# a site whose year already ended
put(h, until=int(time.time() * 1000) - 2 * DAY)
st, pub = api('sget', q='&h=' + h)
check('ended site is closed to the public', pub.get('status') == 'expired', pub.get('status'))
st, s = pay(h, cust)
check('ended site can renew', s['status'] == 'live' and s['renew']['auto'] is False)
st, pub = api('sget', q='&h=' + h)
check('still closed until the renewal is approved', pub.get('status') == 'expired')
st, s = api('sdecide', {'h': h, 'action': 'approve'}, owner)
check('approved renewal of an ended site runs a year from today', near(s['until'], time.time() * 1000 + YEAR))
st, pub = api('sget', q='&h=' + h)
check('site opens again', pub.get('status') == 'live')

# someone else cannot pay for this site
other = session('other@example.com', 'customer', [])
st, _ = pay(h, other)
check('another customer cannot renew this site', st == 403, st)

print('\nALL GOOD' if not fails else '\nFAILED: ' + ', '.join(fails))
