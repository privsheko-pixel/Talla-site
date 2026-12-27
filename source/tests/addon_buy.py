"""Buying add-ons after payment, end to end on the local server (node source/dev.mjs 8790).
Checks: only a live invitation can buy, only with its host key; an add-on being checked or already owned can't be bought
twice; unknown ids are dropped; the admin sees the request with its own screenshot and approves or refuses it with a
reason the host sees; automatic activation switches it on at once; revenue and partner commission are untouched;
deleting the invitation removes the screenshots. Then the «دعواتي» panel and shop in Arabic and English, and the admin card.
python3 source/tests/addon_buy.py"""
import hashlib
import json
import os
import sys
import time
import urllib.request

B = 'http://127.0.0.1:8790'
PNG = 'data:image/png;base64,' + 'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=='
OUT = sys.argv[1] if len(sys.argv) > 1 else '/tmp/addon_buy'
os.makedirs(OUT, exist_ok=True)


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


def session(email, role):
    tok = 'T' + os.urandom(20).hex()
    redis('SET', 't:usr:' + email, json.dumps({'email': email, 'name': role, 'role': role, 'salt': 'x', 'ph': 'x', 'created': 1}))
    redis('SET', 't:ses:' + hashlib.sha256(tok.encode()).hexdigest(), email)
    return tok


def unthrottle():
    # the add-on requests share the order screenshot's per-minute limit; a test makes many in one minute
    m = int(time.time() * 1000) // 60000
    for k in (m - 1, m, m + 1):
        redis('DEL', f't:rl:submit:ip:{k}')


fails = []
def check(name, cond, extra=''):
    print(('ok   ' if cond else 'FAIL ') + name, extra)
    if not cond:
        fails.append(name)


owner = session('owner-test@example.com', 'owner')
staff = session('staff-test@example.com', 'staff')
api('setconfig', {'auto': False}, owner)
unthrottle()
inv = {'occ': 'engage', 'n1': 'مريم', 'n2': 'يوسف', 'design': 'jawab', 'date': '2027-05-13', 'time': '20:00', 'venue': 'قاعة النيل', 'lang': 'ar'}
st, r = api('submit', {'inv': inv, 'proof': PNG, 'pay': {'method': 'instapay', 'payer': 'Test payer', 'phone': '01000000000', 'amount': 765, 'cur': 'EGP', 'addons': []}})
check('invitation submitted', st == 200 and r.get('status') == 'pending', str(st))
iid, key = r['id'], r['key']

st, r = api('more', {'id': iid, 'key': key, 'ids': ['video'], 'proof': PNG, 'pay': {'method': 'instapay', 'payer': 'A', 'phone': '0100', 'amount': 199, 'cur': 'EGP'}})
check('a pending invitation cannot buy add-ons yet', st == 409, str(st))
api('decide', {'id': iid, 'action': 'approve'}, owner)

st, r = api('more', {'id': iid, 'key': 'wrong', 'ids': ['video'], 'proof': PNG, 'pay': {}})
check('wrong host key is refused', st == 403, str(st))
st, r = api('more', {'id': iid, 'key': key, 'ids': ['video'], 'proof': 'nope', 'pay': {}})
check('a request without a screenshot is refused', st == 400, str(st))
st, r = api('more', {'id': iid, 'key': key, 'ids': ['bogus'], 'proof': PNG, 'pay': {}})
check('unknown add-ons are refused', st == 400, str(st))

st, r = api('more', {'id': iid, 'key': key, 'ids': ['video', 'video', 'bogus'], 'proof': PNG, 'pay': {'method': 'vf', 'payer': 'Mariam', 'phone': '01011112222', 'amount': 199, 'cur': 'EGP'}})
x = (r.get('extras') or [{}])[-1]
check('story video bought: waiting for review', st == 200 and x.get('ids') == ['video'] and x.get('st') == 'pending' and not x.get('auto') and x.get('n') == 1, json.dumps(x, ensure_ascii=False)[:200])
check('the method and amount are kept', x.get('method') == 'vf' and x.get('amount') == 199 and x.get('cur') == 'EGP')
st, r = api('more', {'id': iid, 'key': key, 'ids': ['video'], 'proof': PNG, 'pay': {'amount': 199}})
check('the same add-on cannot be bought twice while it is checked', st == 400, str(st))

st, h = api('host', q=f'&id={iid}&key={key}')
check('the host sees the request', st == 200 and h['extras'][0]['st'] == 'pending')
st, o = api('orders', tok=staff)
mine = [z for z in o.get('orders', []) if z['id'] == iid]
check('the admin list carries the request', st == 200 and mine and mine[0]['extras'][0]['ids'] == ['video'])
check('the invitation moved to the top of the admin list', o['orders'][0]['id'] == iid)
st, p = api('proof', q=f'&id={iid}&n=1', tok=staff)
check('the add-on screenshot is kept on its own', st == 200 and p.get('proof') == PNG)
st, p = api('proof', q=f'&id={iid}', tok=staff)
check('the order screenshot is still there', st == 200 and p.get('proof') == PNG)
st, p = api('proof', q=f'&id={iid}&n=1')
check('screenshots need an admin', st == 403, str(st))

st, r = api('mdecide', {'id': iid, 'n': 1, 'action': 'approve'}, staff)
check('staff can approve it', st == 200 and r['extras'][0]['st'] == 'ok' and r['extras'][0].get('done'))
st, r = api('more', {'id': iid, 'key': key, 'ids': ['video'], 'proof': PNG, 'pay': {'amount': 199}})
check('an owned add-on cannot be bought again', st == 400, str(st))

st, r = api('more', {'id': iid, 'key': key, 'ids': ['vip', 'video'], 'proof': PNG, 'pay': {'method': 'instapay', 'payer': 'Mariam', 'phone': '01011112222', 'amount': 1499, 'cur': 'EGP'}})
x = r['extras'][-1]
check('only what is not owned is bought', st == 200 and x['ids'] == ['vip'] and x['n'] == 2, json.dumps(x['ids']))
st, r = api('mdecide', {'id': iid, 'n': 2, 'action': 'reject', 'note': 'المبلغ ناقص 100 جنيه'}, owner)
check('refused with a reason', st == 200 and r['extras'][1]['st'] == 'no' and r['extras'][1]['note'] == 'المبلغ ناقص 100 جنيه')
st, h = api('host', q=f'&id={iid}&key={key}')
check('the host sees the reason', h['extras'][1]['note'] == 'المبلغ ناقص 100 جنيه')
st, r = api('more', {'id': iid, 'key': key, 'ids': ['vip'], 'proof': PNG, 'pay': {'method': 'instapay', 'payer': 'Mariam', 'phone': '01011112222', 'amount': 1499, 'cur': 'EGP'}})
check('a refused add-on can be sent again with a new screenshot', st == 200 and r['extras'][-1]['n'] == 3 and r['extras'][-1]['st'] == 'pending')
st, r = api('mdecide', {'id': iid, 'n': 9, 'action': 'approve'}, owner)
check('an unknown request is a 404', st == 404, str(st))
st, r = api('mdecide', {'id': iid, 'n': 3, 'action': 'approve'})
check('deciding needs an admin', st == 403, str(st))

api('setconfig', {'auto': True}, owner)
unthrottle()
st, r = api('more', {'id': iid, 'key': key, 'ids': ['custom'], 'proof': PNG, 'pay': {'method': 'intl', 'payer': 'Mariam', 'phone': '+9665000', 'amount': 49, 'cur': 'USD'}})
x = r['extras'][-1]
check('automatic activation switches it on at once', st == 200 and x['auto'] and x['st'] == 'pending' and x['cur'] == 'USD')
st, r = api('more', {'id': iid, 'key': key, 'ids': ['custom'], 'proof': PNG, 'pay': {'amount': 49}})
check('an automatic one counts as owned', st == 400, str(st))
st, r = api('mdecide', {'id': iid, 'n': 4, 'action': 'reject', 'note': 'مفيش تحويل'}, owner)
check('the admin can still refuse an automatic one', st == 200 and r['extras'][-1]['st'] == 'no' and not r['extras'][-1]['auto'])
api('setconfig', {'auto': False}, owner)

st, o = api('orders', tok=owner)
mine = [z for z in o['orders'] if z['id'] == iid][0]
check('the order payment itself is untouched', mine['pay']['amount'] == 765 and mine['pay']['addons'] == [] and mine['status'] == 'live')

# ---------------------------------------------------------------- the dashboard and the admin, in a browser
from playwright.sync_api import sync_playwright
unthrottle()
st, r2 = api('submit', {'inv': {**inv, 'n1': 'نور', 'n2': 'عمر', 'occ': 'katb'}, 'proof': PNG, 'pay': {'method': 'instapay', 'payer': 'Nour', 'phone': '01022223333', 'amount': 765, 'cur': 'EGP', 'addons': ['domain']}})
iid2, key2 = r2['id'], r2['key']
api('decide', {'id': iid2, 'action': 'approve'}, owner)
proof_png = os.path.join(OUT, 'proof.png')
from PIL import Image
Image.new('RGB', (360, 640), (240, 240, 250)).save(proof_png)
errs = []
with sync_playwright() as p:
    br = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    ctx = br.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ar-EG')
    pg = ctx.new_page()
    pg.on('pageerror', lambda e: errs.append(f'dash pageerror {e}'))
    pg.goto(f'{B}/dashboard#k={iid2}.{key2}', wait_until='networkidle')
    pg.wait_for_timeout(1500)
    panel = pg.locator('.xs-panel')
    check('the overview shows the add-ons panel', panel.count() == 1)
    chips = panel.locator('.xs-chips .chip')
    check('the add-on bought at checkout is not offered again', chips.count() == 3 and 'لينك باسمكم' not in panel.locator('.xs-chips').inner_text(), str(chips.count()))
    panel.scroll_into_view_if_needed()
    pg.screenshot(path=f'{OUT}/panel.png')
    panel.locator('.xs-chips .chip', has_text='فيديو الستوري').click()
    pg.wait_for_timeout(500)
    shop = pg.locator('.xs')
    check('the shop opens with the story video picked', shop.count() == 1 and shop.locator('.cr-addon.on').count() == 1)
    check('the domain shows as owned', shop.locator('.cr-addon.xs-off', has_text='لينك باسمكم').count() == 1)
    check('the total is the add-on price', '199' in shop.locator('.cr-total').inner_text())
    shop.get_by_role('button', name='ابعت للمراجعة').click()
    pg.wait_for_timeout(300)
    check('the payer is asked for first', 'اكتب اسم صاحب التحويل' in shop.inner_text())
    shop.locator('input').nth(0).fill('نور')
    shop.locator('input').nth(1).fill('01022223333')
    shop.locator('input[type=file]').set_input_files(proof_png)
    pg.wait_for_timeout(800)
    pg.screenshot(path=f'{OUT}/shop.png', full_page=False)
    shop.get_by_role('button', name='ابعت للمراجعة').click()
    pg.wait_for_timeout(1500)
    check('the request is sent', 'استلمنا تحويلك' in pg.locator('.xs').inner_text())
    pg.screenshot(path=f'{OUT}/sent.png')
    pg.get_by_role('button', name='اقفل').last.click()
    pg.wait_for_timeout(1500)
    check('the panel says the transfer is being checked', 'استلمنا تحويل فيديو الستوري' in pg.locator('.xs-panel').inner_text())
    st, h = api('host', q=f'&id={iid2}&key={key2}')
    check('the server has it', h['extras'][-1]['ids'] == ['video'] and h['extras'][-1]['payer'] == 'نور' and h['extras'][-1]['amount'] == 199)

    # the admin reviews it on the order card
    actx = br.new_context(viewport={'width': 1280, 'height': 900}, locale='ar-EG')
    actx.add_init_script("localStorage.setItem('talla.atok', %s)" % json.dumps(owner))
    ap = actx.new_page()
    ap.on('pageerror', lambda e: errs.append(f'admin pageerror {e}'))
    ap.goto(B + '/admin', wait_until='networkidle')
    ap.wait_for_timeout(1500)
    alert = ap.locator('.ak-alert button', has_text='خدمة زيادة')
    check('the admin home flags the waiting add-on', alert.count() >= 1)
    alert.first.click()
    ap.wait_for_timeout(800)
    box = ap.locator('.ak-extra--pending').first
    check('the order card shows the add-on with its screenshot', box.count() == 1 and 'فيديو الستوري' in box.inner_text() and box.locator('img').count() == 1)
    box.scroll_into_view_if_needed()
    ap.screenshot(path=f'{OUT}/admin.png')
    box.get_by_role('button', name='التحويل وصل، فعّل الخدمة').click()
    ap.wait_for_timeout(1000)
    st, h = api('host', q=f'&id={iid2}&key={key2}')
    check('approved from the admin card', h['extras'][-1]['st'] == 'ok')

    pg.reload(wait_until='networkidle')
    pg.wait_for_timeout(1500)
    check('the dashboard shows it switched on', 'اتفعّلت: فيديو الستوري' in pg.locator('.xs-panel').inner_text())
    pg.get_by_role('button', name='صورة للستوري').first.click()
    pg.wait_for_timeout(1200)
    check('the story picture no longer offers the video', pg.locator('.pic-up').count() == 0)
    pg.keyboard.press('Escape')

    # English
    ectx = br.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='en-US')
    ep = ectx.new_page()
    ep.on('pageerror', lambda e: errs.append(f'en pageerror {e}'))
    ep.goto(f'{B}/dashboard?lang=en#k={iid2}.{key2}', wait_until='networkidle')
    ep.wait_for_timeout(1800)
    t = ep.locator('.xs-panel').inner_text()
    check('the panel is in English', 'Add-ons you can still add' in t and 'Switched on: Story video' in t, t[:200])
    ep.locator('.xs-panel').get_by_role('button', name='Add to your invitation').click()
    ep.wait_for_timeout(600)
    st_txt = ep.locator('.xs').inner_text()
    import re as _re
    check('the shop is in English', 'Add a service to your invitation' in st_txt and not _re.search('[؀-ۿ]', st_txt.replace('طلّة', '')), st_txt[:300])
    ep.screenshot(path=f'{OUT}/shop-en.png')
    br.close()

check('no JS errors', not errs, '; '.join(errs))
st, _ = api('adel', {'id': iid}, owner)
left = [redis('GET', f't:mproof:{iid}:{n}') for n in (1, 2, 3, 4)]
check('deleting the invitation removes the add-on screenshots', st == 200 and not any(left))
api('adel', {'id': iid2}, owner)
print('\nALL OK' if not fails else f'\n{len(fails)} FAILED: ' + ', '.join(fails))
sys.exit(1 if fails else 0)
