"""The host's invitation as a story or post picture, in «دعواتي» on the local server (node source/dev.mjs 8790).
Checks: the button opens the window for a live invitation, the story and post render at their
real sizes with the invitation's own design, the QR opens the invitation (with Save the date when chosen) and its opens
are counted as their own source, the QR can be left out, the picture downloads, a bilingual invitation can be drawn in
either language, and the window is fully in English for English visitors.
python3 source/tests/story_pic.py [shots_dir]"""
import base64
import json
import re
import sys
import urllib.request

import cv2
import numpy as np
from playwright.sync_api import sync_playwright

B = 'http://127.0.0.1:8790'
KEY = 'talla.invites.v1'
PNG = 'data:image/png;base64,' + 'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=='
OUT = sys.argv[1] if len(sys.argv) > 1 else ''
AR = re.compile('[؀-ۿ]')
fails = []


def check(ok, what):
    print(('ok   ' if ok else 'FAIL ') + what, flush=True)
    if not ok:
        fails.append(what)


def redis(*cmd):
    r = urllib.request.urlopen(urllib.request.Request(B + '/__redis', json.dumps(list(cmd)).encode(), {'Content-Type': 'application/json'}))
    return json.loads(r.read())['result']


def api(a, body=None, q=''):
    req = urllib.request.Request(f'{B}/api/t?a={a}{q}', json.dumps(body).encode() if body is not None else None, {'Content-Type': 'application/json'}, method='POST' if body is not None else 'GET')
    try:
        r = urllib.request.urlopen(req)
        return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b'{}')


def live_invite(content):
    st, r = api('submit', {'inv': content, 'pay': {'method': 'instapay', 'payer': 'test', 'amount': 100, 'cur': 'EGP'}, 'proof': PNG})
    assert st == 200, r
    raw = json.loads(redis('GET', 't:inv:' + r['id']))
    raw['st'] = 'live'
    redis('SET', 't:inv:' + r['id'], json.dumps(raw))
    return r['id'], r['key']


def qr_of(png_bytes):
    img = cv2.imdecode(np.frombuffer(png_bytes, np.uint8), cv2.IMREAD_COLOR)
    det = cv2.QRCodeDetector()
    val, pts, _ = det.detectAndDecode(img)
    return val, img.shape[1], img.shape[0]


LAST = {}


def preview_bytes(pg):
    """The preview once it has been drawn again after the last change."""
    prev = LAST.get(id(pg), '')
    pg.wait_for_function("(prev) => { const i = document.querySelector('.pic .pk-pv img'); return i && i.complete && i.naturalWidth > 0 && i.src !== prev; }", arg=prev, timeout=20000)
    src = pg.eval_on_selector('.pic .pk-pv img', 'i => i.src')
    LAST[id(pg)] = src
    return base64.b64decode(src.split(',', 1)[1])


C1 = {'occ': 'wedding', 'n1': 'سلمى', 'n2': 'آدم', 'design': 'shamadan', 'opener': 'curtain', 'date': '2027-06-10', 'time': '20:00', 'venue': 'قاعة النيل، المعادي', 'lang': 'ar'}
sid, hkey = live_invite(C1)
LOCAL = dict(C1, id='pic1', sid=sid, key=hkey, status='live', createdAt=1, guests=[], addons=[])
C2 = {'occ': 'sebou', 'n1': 'Yunus', 'n2': '', 'design': 'shera', 'opener': 'ribbon', 'date': '2027-03-02', 'time': '17:00', 'venue': '', 'lang': 'both'}
sid2, hkey2 = live_invite(C2)
LOCAL2 = dict(C2, id='pic2', sid=sid2, key=hkey2, status='live', createdAt=2, guests=[], addons=['video'])

errs = []
with sync_playwright() as p:
    br = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    ctx = br.new_context(viewport={'width': 1280, 'height': 900}, accept_downloads=True, locale='ar-EG', timezone_id='Africa/Cairo')
    pg = ctx.new_page()
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(B + '/dashboard')
    pg.evaluate(f"localStorage.setItem('{KEY}', JSON.stringify({json.dumps([LOCAL, LOCAL2])}))")
    pg.goto(B + '/dashboard?id=pic1')
    pg.wait_for_selector('text=صورة للستوري', timeout=15000)

    # ---- opens from the header, story by default, Save the date by default
    pg.click('.db-head >> text=صورة للستوري')
    pg.wait_for_selector('.pic', timeout=5000)
    b = preview_bytes(pg)
    val, w, h = qr_of(b)
    check((w, h) == (1080, 1920), f'story is 1080x1920 ({w}x{h})')
    check(val == f'{B}/i/{sid}?s=st&std=1', f'story QR opens Save the date with its own source ({val})')
    if OUT:
        open(f'{OUT}/pic-story-std.png', 'wb').write(b)
        pg.screenshot(path=f'{OUT}/pic-window.png')
    # the art behind the card is the invitation's own design: compare the card centre with the design's art
    img = cv2.imdecode(np.frombuffer(b, np.uint8), cv2.IMREAD_COLOR)
    art = cv2.imread('assets/art/shamadan.jpg')
    card = cv2.resize(img[290:290 + 1244, 190:890], (450, 800))
    ref = cv2.resize(art, (450, 800))
    diff = float(np.mean(np.abs(card[600:800].astype(int) - ref[600:800].astype(int))))
    check(diff < 22, f'the card shows the design art (lower part differs by {diff:.1f})')

    # ---- full invitation, post
    pg.click('.pic >> button:has-text("الدعوة كاملة")')
    b = preview_bytes(pg)
    val, w, h = qr_of(b)
    check(val == f'{B}/i/{sid}?s=st', f'full invitation QR has no Save the date ({val})')
    if OUT:
        open(f'{OUT}/pic-story-invite.png', 'wb').write(b)
    pg.click('.pic >> button:has-text("بوست")')
    b = preview_bytes(pg)
    val, w, h = qr_of(b)
    check((w, h) == (1080, 1350) and val == f'{B}/i/{sid}?s=st', f'post is 1080x1350 with the QR ({w}x{h}, {val})')
    if OUT:
        open(f'{OUT}/pic-post-invite.png', 'wb').write(b)

    # ---- the QR can be left out
    pg.uncheck('.pic >> text=كود QR بيفتح الدعوة')
    b = preview_bytes(pg)
    val, w, h = qr_of(b)
    check(val == '', 'without the QR there is no code in the picture')
    pg.check('.pic >> text=كود QR بيفتح الدعوة')

    # ---- download
    with pg.expect_download() as dl:
        pg.click('.pic >> text=نزّل الصورة')
    d = dl.value
    path = d.path()
    data = open(path, 'rb').read()
    val, w, h = qr_of(data)
    check(d.suggested_filename == f'talla-{sid}-invitation-post.png' and (w, h) == (1080, 1350), f'download is the post PNG ({d.suggested_filename}, {w}x{h})')
    check(pg.locator('.pic-up').count() == 1, 'invitation without the video add-on is offered the story video')

    # ---- the QR link opens the invitation and counts as the story source
    pg2 = ctx.new_page()
    pg2.goto(val)
    pg2.wait_for_timeout(1200)
    st, hst = api('host', q=f'&id={sid}&key={hkey}')
    check((hst.get('opens') or {}).get('s:st') == 1, f"an open from the picture is counted as its own source ({(hst.get('opens') or {}).get('s:st')})")
    pg2.close()
    pg.keyboard.press('Escape')
    pg.wait_for_selector('.pic', state='detached', timeout=3000)

    # ---- the share panel opens it too; the opens chart names the source
    pg.reload()
    pg.wait_for_selector('text=صورة للستوري والبوست', timeout=15000)
    check(pg.locator('.db-bars >> text=صورة الستوري').count() == 1, 'the opens chart shows «صورة الستوري»')
    pg.click('text=صورة للستوري والبوست')
    pg.wait_for_selector('.pic', timeout=5000)
    preview_bytes(pg)
    pg.keyboard.press('Escape')

    # ---- a bilingual invitation: language choice, English picture, and the video add-on already bought
    pg.goto(B + '/dashboard?id=pic2')
    pg.click('.db-head >> text=صورة للستوري')
    pg.wait_for_selector('.pic', timeout=5000)
    check(pg.locator('.pic >> button:has-text("English")').count() == 1, 'bilingual invitation offers both languages')
    check(pg.locator('.pic-up').count() == 0, 'no story video offer when it is already bought')
    pg.click('.pic >> button:has-text("English")')
    b = preview_bytes(pg)
    val, w, h = qr_of(b)
    check(val == f'{B}/i/{sid2}?s=st&std=1', f'English story keeps its QR ({val})')
    if OUT:
        open(f'{OUT}/pic-story-en.png', 'wb').write(b)
    pg.keyboard.press('Escape')

    # ---- English visitors: nothing left in Arabic in the window
    pg.evaluate(f"localStorage.setItem('{KEY}', JSON.stringify({json.dumps([LOCAL])}))")
    pg.goto(B + '/dashboard?id=pic1&lang=en')
    pg.wait_for_selector('text=Story picture', timeout=15000)
    pg.click('.db-head >> text=Story picture')
    pg.wait_for_selector('.pic', timeout=5000)
    preview_bytes(pg)
    pg.wait_for_timeout(300)
    txt = pg.eval_on_selector('.modal__box', 'e => e.innerText')
    left = [ln for ln in txt.split('\n') if AR.search(ln)]
    check(not left, 'window is all English for English visitors' + (f' (left: {left})' if left else ''))
    if OUT:
        pg.screenshot(path=f'{OUT}/pic-window-en.png')
    pg.evaluate("localStorage.setItem('talla.lang', 'ar')")

    # ---- phone: the window fits and the preview comes first
    m = br.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ar-EG', timezone_id='Africa/Cairo')
    mp = m.new_page()
    mp.on('pageerror', lambda e: errs.append(str(e)))
    mp.goto(B + '/dashboard')
    mp.evaluate(f"localStorage.setItem('{KEY}', JSON.stringify({json.dumps([LOCAL])}))")
    mp.goto(B + '/dashboard?id=pic1')
    mp.wait_for_selector('text=صورة للستوري', timeout=15000)
    mp.click('.db-head >> text=صورة للستوري')
    preview_bytes(mp)
    sw = mp.evaluate('document.documentElement.scrollWidth')
    check(sw <= 390, f'no sideways scrolling on a phone ({sw})')
    if OUT:
        mp.screenshot(path=f'{OUT}/pic-phone.png')
    br.close()

check(not errs, 'no JS errors' + (f': {errs[:3]}' if errs else ''))
print('\n' + ('ALL OK' if not fails else f'{len(fails)} FAILED: {fails}'))
sys.exit(1 if fails else 0)
