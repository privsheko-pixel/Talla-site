"""QR card for a customer's website, end to end on the local server (node source/dev.mjs 8790).
Checks: the card opens from /mysite for a live site in all three sizes, the downloaded PNG holds a QR that decodes to the
site's link, the print sheet has the right number of cards, and scans are counted apart from other visits.
python3 source/tests/site_qr.py [screenshot_dir]"""
import base64
import hashlib
import io
import json
import os
import re
import sys
import time
import urllib.request

import cv2
import numpy as np
from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright

B = 'http://127.0.0.1:8790'
OUT = sys.argv[1] if len(sys.argv) > 1 else ''
YEAR = 365 * 86400 * 1000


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


fails = []
def check(name, cond, extra=''):
    print(('ok   ' if cond else 'FAIL ') + name, extra)
    if not cond:
        fails.append(name)


def avatar_b64():
    im = Image.new('RGB', (400, 400), (255, 214, 226))
    d = ImageDraw.Draw(im)
    d.ellipse([60, 60, 340, 340], fill=(255, 246, 236))
    d.rounded_rectangle([130, 200, 270, 300], radius=18, fill=(214, 69, 122))
    d.ellipse([120, 120, 280, 230], fill=(255, 190, 120))
    d.ellipse([188, 92, 212, 118], fill=(214, 69, 122))
    b = io.BytesIO()
    im.save(b, 'JPEG', quality=85)
    return base64.b64encode(b.getvalue()).decode()


# a customer with a live business site
h = 'noor-' + os.urandom(3).hex()
cust = session('qr-customer@example.com', 'customer', [])
st, s = api('ssave', {'h': h, 'site': {'type': 'biz', 'name': 'حلويات نور', 'phone': '01000000000', 'theme': 'rose', 'bio': 'تورت وحلويات بيتي.'}}, cust)
check('customer makes a site', st == 200, st)
st, _ = api('sphoto', {'h': h, 'kind': 'avatar', 'mime': 'image/jpeg', 'data': avatar_b64()}, cust)
check('avatar uploads', st == 200, st)
s = json.loads(redis('GET', 't:site:' + h))
s.update(status='live', until=int(time.time() * 1000) + YEAR)
redis('SET', 't:site:' + h, json.dumps(s))

errs = []
with sync_playwright() as p:
    br = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    ctx = br.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ar-EG', accept_downloads=True)
    ctx.add_init_script("localStorage.setItem('talla.ctok', JSON.stringify(%s))" % json.dumps(cust))
    pg = ctx.new_page()
    pg.on('pageerror', lambda e: errs.append(f'pageerror {e}'))
    pg.on('console', lambda m: errs.append(f'console {m.text}') if m.type == 'error' and 'Failed to load resource' not in m.text else None)
    pg.goto(B + '/mysite', wait_until='domcontentloaded')
    pg.get_by_role('button', name='كارت QR').click()
    pg.wait_for_selector('.ms-qr__pv img', timeout=8000)
    check('card preview renders', pg.locator('.ms-qr__pv img').count() == 1)
    check('phone is on by default when the site has one', pg.locator('.ms-qr__chk input').is_checked())
    if OUT:
        pg.wait_for_timeout(300)
        pg.screenshot(path=f'{OUT}/qr-stand.png')
    for label, kind, n in (('ستيكر مربع', 'square', 6), ('كارت بيزنس', 'biz', 10), ('كارت للكاونتر', 'stand', 2)):
        pg.get_by_role('button', name=label).click()
        pg.wait_for_selector('.ms-qr__pv--' + kind + ' img', timeout=8000)
        pg.wait_for_timeout(400)
        check(f'{kind}: print sheet holds {n} cards', pg.locator('body > .ms-qrprint img').count() == n, pg.locator('body > .ms-qrprint img').count())
        if OUT and kind != 'stand':
            pg.screenshot(path=f'{OUT}/qr-{kind}.png')
        with pg.expect_download() as dl:
            pg.get_by_role('button', name='نزّل الصورة').click()
        f = dl.value.path()
        img = cv2.imread(str(f))
        check(f'{kind}: download is a {dl.value.suggested_filename}', img is not None and dl.value.suggested_filename == f'{h}-qr-{kind}.png')
        txt, _, _ = cv2.QRCodeDetector().detectAndDecode(img)
        check(f'{kind}: QR decodes to the site link', txt == f'{B}/s/{h}?s=qr', txt)
    # the line on the card can be changed, and the phone left off
    pg.locator('.ms-qr .input').fill('اطلب تورتتك من هنا')
    pg.locator('.ms-qr__chk input').uncheck()
    pg.wait_for_timeout(600)
    check('edited card still renders', pg.locator('.ms-qr__pv img').count() == 1)
    pg.emulate_media(media='print')
    if OUT:
        pg.screenshot(path=f'{OUT}/qr-print.png', full_page=True)
    vis = pg.evaluate("() => [...document.body.children].filter((e) => getComputedStyle(e).display !== 'none').map((e) => e.className)")
    check('print shows only the card sheet', vis == ['ms-qrprint'], vis)
    pg.emulate_media(media='screen')
    # the real A4 sheet: business cards fit ten to a page
    pg.get_by_role('button', name='كارت بيزنس').click()
    pg.wait_for_selector('.ms-qr__pv--biz img', timeout=8000)
    pg.wait_for_timeout(500)
    pg.emulate_media(media='print')
    pdf = pg.pdf(format='A4', print_background=True, prefer_css_page_size=True)
    pg.emulate_media(media='screen')
    pages = len(re.findall(rb'/Type\s*/Page(?!s)', pdf))
    check('ten business cards print on one A4 page', pages == 1, pages)
    if OUT:
        open(f'{OUT}/qr-print.pdf', 'wb').write(pdf)
    pg.keyboard.press('Escape')
    check('Escape closes the card', pg.locator('.ms-qr').count() == 0 and pg.locator('body > .ms-qrprint').count() == 0)

    # visits: one from the printed card, one typed in
    v = ctx.new_page()
    v.on('pageerror', lambda e: errs.append(f'site pageerror {e}'))
    v.goto(f'{B}/s/{h}?s=qr', wait_until='domcontentloaded')
    v.wait_for_selector('.sv-hero', timeout=8000)
    v.wait_for_timeout(400)
    check('scan link is tidied after it is counted', v.url == f'{B}/s/{h}', v.url)
    v.goto(f'{B}/s/{h}', wait_until='domcontentloaded')
    v.wait_for_selector('.sv-hero', timeout=8000)
    v.wait_for_timeout(400)
    br.close()

st, r = api('sinbox', None, cust, f'&h={h}')
total = sum(r.get('views', {}).values())
check('both visits counted, one of them from the QR card', st == 200 and total == 2 and r.get('qr') == 1, (total, r.get('qr')))
check('the QR count stays out of the daily visits', 'qr' not in r.get('views', {}))
check('no JS errors', not errs, errs[:5])
print('\nALL GOOD' if not fails else f'\n{len(fails)} FAILED')
sys.exit(1 if fails else 0)
