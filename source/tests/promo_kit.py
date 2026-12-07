"""Partner promo kit (story, post, A4 flyer) on the local server (node source/dev.mjs 8790).
Checks: the partner opens the kit from their portal, every format renders at its real size and downloads, the flyer's QR
opens the partner's link, print shows only the flyer on one A4 page, dialects and colours re-render, the owner can open
the same kit for any partner from the admin, and the QR link keeps the partner code for the visitor.
python3 source/tests/promo_kit.py [screenshot_dir]"""
import hashlib
import json
import os
import re
import sys
import urllib.request

import cv2
from playwright.sync_api import sync_playwright

B = 'http://127.0.0.1:8790'
OUT = sys.argv[1] if len(sys.argv) > 1 else ''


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


def session(email, role=None):
    tok = 'T' + os.urandom(20).hex()
    if role:
        redis('SET', 't:usr:' + email, json.dumps({'email': email, 'name': role, 'role': role, 'salt': 'x', 'ph': 'x', 'created': 1}))
    redis('SET', 't:ses:' + hashlib.sha256(tok.encode()).hexdigest(), email)
    return tok


fails = []
def check(name, cond, extra=''):
    print(('ok   ' if cond else 'FAIL ') + name, extra)
    if not cond:
        fails.append(name)


owner = session('kit-owner@example.com', 'owner')
code = 'KIT' + os.urandom(2).hex().upper()
st, row = api('partnerput', {'code': code, 'name': 'ستوديو لينس', 'disc': 10, 'comm': 15, 'email': 'kit-partner@example.com', 'password': 'local-test-only-1'}, owner)
check('owner adds a partner with a login', st == 200 and row.get('code') == code, st)
ptok = session('kit-partner@example.com')

SIZES = {'story': (1080, 1920), 'post': (1080, 1350), 'flyer': (1240, 1754)}
errs = []
with sync_playwright() as p:
    br = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    ctx = br.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ar-EG', accept_downloads=True)
    ctx.add_init_script("localStorage.setItem('talla.atok', %s)" % json.dumps(ptok))
    pg = ctx.new_page()
    pg.on('pageerror', lambda e: errs.append(f'pageerror {e}'))
    pg.on('console', lambda m: errs.append(f'console {m.text}') if m.type == 'error' and 'Failed to load resource' not in m.text else None)
    pg.goto(B + '/partner', wait_until='domcontentloaded')
    pg.get_by_role('button', name='اعمل مواد الدعاية').click()
    pg.wait_for_selector('.pk-pv img', timeout=10000)
    check('kit opens with a story preview', pg.locator('.pk-pv--story img').count() == 1)
    if OUT:
        pg.wait_for_timeout(300)
        pg.screenshot(path=f'{OUT}/kit-partner-story.png')
    for label, kind in (('ستوري', 'story'), ('بوست', 'post'), ('فلاير A4', 'flyer')):
        pg.locator('.pk-row').first.get_by_role('button', name=label).click()
        pg.wait_for_selector('.pk-pv--' + kind + ' img', timeout=10000)
        pg.wait_for_timeout(300)
        with pg.expect_download() as dl:
            pg.get_by_role('button', name='نزّل الصورة').click()
        f = dl.value.path()
        img = cv2.imread(str(f))
        h_, w_ = img.shape[:2] if img is not None else (0, 0)
        check(f'{kind}: downloads {dl.value.suggested_filename} at {w_}x{h_}', img is not None and (w_, h_) == SIZES[kind] and dl.value.suggested_filename == f'talla-{code}-{kind}.png')
        if kind == 'flyer':
            txt, _, _ = cv2.QRCodeDetector().detectAndDecode(img)
            check('flyer QR opens the partner link', txt == f'{B}/?ref={code}&src=kit', txt)
            if OUT:
                cv2.imwrite(f'{OUT}/kit-flyer-eg.png', img)
        elif OUT:
            cv2.imwrite(f'{OUT}/kit-{kind}-eg.png', img)
    check('flyer has a print sheet', pg.locator('body > .pk-print img').count() == 1)
    pg.emulate_media(media='print')
    vis = pg.evaluate("() => [...document.body.children].filter((e) => getComputedStyle(e).display !== 'none').map((e) => e.className)")
    check('print shows only the flyer', vis == ['pk-print'], vis)
    pdf = pg.pdf(format='A4', print_background=True, prefer_css_page_size=True)
    pg.emulate_media(media='screen')
    pages = len(re.findall(rb'/Type\s*/Page(?!s)', pdf))
    check('the flyer prints on one A4 page', pages == 1, pages)
    if OUT:
        open(f'{OUT}/kit-flyer.pdf', 'wb').write(pdf)
    # other dialects, sets and colours re-render
    for grp, label in ((1, 'خليجي'), (2, 'سبوع وأعياد ميلاد'), (3, 'غامق'), (1, 'English'), (2, 'تخرّج ولمّات')):
        before = pg.locator('.pk-pv img').get_attribute('src')
        pg.locator('.pk-row').nth(grp).get_by_role('button', name=label).click()
        pg.wait_for_function("(b) => { const i = document.querySelector('.pk-pv img'); return i && i.src !== b; }", arg=before, timeout=10000)
        check(f'switching to {label} redraws the flyer', True)
        if OUT and label in ('خليجي', 'English'):
            pg.locator('.pk-row').first.get_by_role('button', name='ستوري').click()
            pg.wait_for_selector('.pk-pv--story img', timeout=10000)
            pg.wait_for_timeout(200)
            with pg.expect_download() as dl:
                pg.get_by_role('button', name='نزّل الصورة').click()
            cv2.imwrite(f'{OUT}/kit-story-{"gulf" if label == "خليجي" else "en"}.png', cv2.imread(str(dl.value.path())))
            pg.locator('.pk-row').first.get_by_role('button', name='فلاير A4').click()
            pg.wait_for_selector('.pk-pv--flyer img', timeout=10000)
    pg.locator('.pk-chk input').uncheck()
    pg.wait_for_timeout(500)
    check('the name can be taken off', pg.locator('.pk-pv img').count() == 1)
    pg.keyboard.press('Escape')
    pg.wait_for_timeout(200)
    check('Escape closes the kit and its print sheet', pg.locator('.pk').count() == 0 and pg.locator('body > .pk-print').count() == 0)

    # the owner opens the same kit for this partner from the admin
    actx = br.new_context(viewport={'width': 1280, 'height': 900}, locale='ar-EG')
    actx.add_init_script("localStorage.setItem('talla.atok', %s)" % json.dumps(owner))
    ap = actx.new_page()
    ap.on('pageerror', lambda e: errs.append(f'admin pageerror {e}'))
    ap.goto(B + '/admin#partners', wait_until='domcontentloaded')
    card = ap.locator('.ak-partner', has_text=code)
    card.wait_for(timeout=10000)
    card.get_by_role('button', name='مواد دعاية').click()
    ap.wait_for_selector('.pk-pv img', timeout=10000)
    check('owner opens the kit for the partner', 'ستوديو لينس' in ap.locator('.ak-modal__box h2').inner_text())
    if OUT:
        ap.wait_for_timeout(300)
        ap.screenshot(path=f'{OUT}/kit-admin.png')

    # a visitor who scans the QR keeps the partner code
    v = ctx.new_page()
    v.goto(f'{B}/?ref={code}&src=kit', wait_until='domcontentloaded')
    v.wait_for_timeout(800)
    saved = v.evaluate("() => JSON.parse(localStorage.getItem('talla.ref') || 'null')")
    check('the QR link keeps the partner code', bool(saved) and saved.get('c') == code, saved)
    br.close()

check('no JS errors', not errs, errs[:3])
print('\nALL OK' if not fails else f'\n{len(fails)} FAILED')
sys.exit(1 if fails else 0)
