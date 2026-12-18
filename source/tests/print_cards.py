"""Paper cards to print for the guests, in «دعواتي» on the local server (node source/dev.mjs 8790).
Checks: the button opens the window from the header, the share panel and the guest list; guests with no phone number
are picked first and the quick choices and ticks change who gets a card; each card is the invitation's own design over a
stub whose QR opens that guest's own link (or the invitation for cards with no names), counted as its own source; the
cards print two to an A4 page and nothing else on the page prints; the card downloads as an image; a light design and a
bilingual invitation work; the window is all English for English visitors and fits a phone.
python3 source/tests/print_cards.py [shots_dir]"""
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
PNG = 'data:image/png;base64,' + 'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAAABJRU5ErkJggg=='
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


def decode(img):
    """The QR on a card: it sits in the stub under the design."""
    h = img.shape[0]
    stub = img[int(h * 0.835):, :]
    val, _, _ = cv2.QRCodeDetector().detectAndDecode(stub)
    return val


def card_of(b):
    img = cv2.imdecode(np.frombuffer(b, np.uint8), cv2.IMREAD_COLOR)
    return img, decode(img)


LAST = {}


def preview(pg, fresh=False):
    """The preview once it has been drawn again after the last change (or at all, in a window just opened)."""
    prev = '' if fresh else LAST.get(id(pg), '')
    pg.wait_for_function("(prev) => { const i = document.querySelector('.pc .pk-pv img'); return i && i.complete && i.naturalWidth > 0 && i.src !== prev; }", arg=prev, timeout=20000)
    src = pg.eval_on_selector('.pc .pk-pv img', 'i => i.src')
    LAST[id(pg)] = src
    return base64.b64decode(src.split(',', 1)[1])


BLOB = "async (src) => { const r = await fetch(src); const b = await r.blob(); return await new Promise((ok) => { const fr = new FileReader(); fr.onload = () => ok(fr.result); fr.readAsDataURL(b); }); }"

GUESTS = [
    {'id': 'pa1', 'name': 'خالتو منى', 'phone': '', 'group': 'العيلة', 'table': '5', 'max': 3, 'status': 'pending'},
    {'id': 'pa2', 'name': 'عم صبحي', 'phone': '', 'group': 'العيلة', 'table': '', 'max': 0, 'status': 'pending'},
    {'id': 'pa3', 'name': 'أحمد سمير', 'phone': '01012345678', 'group': 'الصحاب', 'table': '2', 'max': 2, 'status': 'pending'},
    {'id': 'pa4', 'name': 'سارة علي', 'phone': '01112345678', 'group': 'الصحاب', 'table': '', 'max': 0, 'status': 'sent', 'sentAt': 1},
    {'id': 'pa5', 'name': 'ندى', 'phone': '01212345678', 'group': '', 'table': '', 'max': 0, 'status': 'pending'},
]
C1 = {'occ': 'wedding', 'n1': 'سلمى', 'n2': 'آدم', 'design': 'sadaf', 'opener': 'door', 'date': '2027-06-10', 'time': '20:00', 'venue': 'قاعة النيل، المعادي', 'lang': 'ar'}
sid, hkey = live_invite(C1)
LOCAL = dict(C1, id='pc1', sid=sid, key=hkey, status='live', createdAt=1, guests=GUESTS, addons=[])
C2 = {'occ': 'katb', 'n1': 'Nour', 'n2': 'Omar', 'design': 'flamingo', 'opener': 'ribbon', 'date': '2027-04-02', 'time': '19:00', 'venue': 'Al Bustan Hall', 'lang': 'both'}
sid2, hkey2 = live_invite(C2)
LOCAL2 = dict(C2, id='pc2', sid=sid2, key=hkey2, status='live', createdAt=2, guests=[], addons=[])
link = lambda g=None, s=sid: f'{B}/i/{s}?g={g}&s=pc' if g else f'{B}/i/{s}?s=pc'

errs = []
with sync_playwright() as p:
    br = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    ctx = br.new_context(viewport={'width': 1280, 'height': 900}, accept_downloads=True, locale='ar-EG', timezone_id='Africa/Cairo')
    pg = ctx.new_page()
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(B + '/dashboard')
    pg.evaluate(f"localStorage.setItem('{KEY}', JSON.stringify({json.dumps([LOCAL, LOCAL2])}))")
    pg.goto(B + '/dashboard?id=pc1')
    pg.wait_for_selector('.db-head >> text=كروت ورق', timeout=15000)

    # ---- opens from the header; guests with no phone number are picked first
    pg.click('.db-head >> text=كروت ورق')
    pg.wait_for_selector('.pc', timeout=5000)
    b = preview(pg)
    img, val = card_of(b)
    check(img.shape[1] == 990 and img.shape[0] == 2100, f'a card is 990x2100 ({img.shape[1]}x{img.shape[0]})')
    check(val == link('pa1'), f"the first card's QR opens that guest's own link ({val})")
    cnt = pg.inner_text('.pc-count')
    check(cnt == '٢ كارت، ١ ورقة A4', f'guests with no number are picked first ({cnt})')
    # the card is the design itself: compare the card's upper part with the art
    art = cv2.imread('assets/art/sadaf.jpg')
    top = cv2.resize(img[:1760], (450, 800))
    ref = cv2.resize(art, (450, 800))
    diff = float(np.mean(np.abs(top[:150].astype(int) - ref[:150].astype(int))))
    check(diff < 20, f'the card shows the design art (top differs by {diff:.1f})')
    if OUT:
        open(f'{OUT}/card-named.png', 'wb').write(b)
        pg.screenshot(path=f'{OUT}/cards-window.png')

    # ---- quick choices and ticks
    pg.click('.pc >> button:has-text("كل الضيوف")')
    check(pg.inner_text('.pc-count').startswith('٥ كارت') and '٣ ورقة' in pg.inner_text('.pc-count'), 'all guests: 5 cards on 3 pages')
    pg.click('.pc >> button:has-text("العيلة")')
    check(pg.inner_text('.pc-count').startswith('٢ كارت'), 'a group picks its guests')
    pg.click('.pc >> button:has-text("اللي لسه ماتبعتلهمش")')
    check(pg.inner_text('.pc-count').startswith('٤ كارت'), 'not sent yet: 4 guests')
    pg.click('.pc-list >> text=ندى')
    check(pg.inner_text('.pc-count').startswith('٣ كارت'), 'a tick takes a guest off')
    pg.click('.pc >> text=شيل الكل')
    check(pg.locator('.pc >> button:has-text("اطبع الكروت")').is_disabled(), 'nothing to print with nobody picked')
    pg.click('.pc >> button:has-text("كل الضيوف")')

    # ---- printing: two cards to an A4 page, each QR to its own guest, nothing else printed
    pg.evaluate("() => { window.print = () => { window.__printed = (window.__printed || 0) + 1; }; }")
    pg.click('.pc >> button:has-text("اطبع الكروت")')
    pg.wait_for_function('window.__printed === 1', timeout=30000)
    cards = pg.locator('body > .pc-print .pc-card')
    check(cards.count() == 5 and pg.locator('body > .pc-print .pc-sheet').count() == 3, f'5 cards on 3 sheets ({cards.count()})')
    seen = []
    for i in range(cards.count()):
        data = pg.evaluate(BLOB, cards.nth(i).get_attribute('src'))
        im, v = card_of(base64.b64decode(data.split(',', 1)[1]))
        seen.append(v)
        if OUT and i == 0:
            cv2.imwrite(f'{OUT}/card-print-1.jpg', im)
    check(seen == [link(g['id']) for g in GUESTS], f'each printed card opens its own guest ({seen})')
    pg.emulate_media(media='print')
    pdf = pg.pdf(format='A4', print_background=True, prefer_css_page_size=True)
    pages = len(re.findall(rb'/Type\s*/Page(?!s)', pdf))
    check(pages == 3, f'the print is 3 A4 pages ({pages})')
    box = re.search(rb'/MediaBox\s*\[\s*0\s+0\s+([\d.]+)\s+([\d.]+)', pdf)
    check(box and abs(float(box.group(1)) - 595.9) < 2 and abs(float(box.group(2)) - 842.9) < 2, f'pages are A4 ({box.group(1) if box else None})')
    vis = pg.evaluate("[...document.body.children].filter((e) => getComputedStyle(e).display !== 'none').map((e) => e.className)")
    check(vis == ['pc-print'], f'only the cards print ({vis})')
    if OUT:
        open(f'{OUT}/cards.pdf', 'wb').write(pdf)
        pg.set_viewport_size({'width': 900, 'height': 1270})
        pg.screenshot(path=f'{OUT}/cards-print.png')
        pg.set_viewport_size({'width': 1280, 'height': 900})
    pg.emulate_media(media='screen')
    pg.evaluate("window.dispatchEvent(new Event('afterprint'))")
    pg.wait_for_selector('body > .pc-print', state='detached', timeout=3000)
    check(True, 'the print sheets go away after printing')

    # ---- cards with no names
    pg.click('.pc >> button:has-text("من غير أسامي")')
    b = preview(pg)
    _, val = card_of(b)
    check(val == link(), f'a card with no name opens the invitation for anyone ({val})')
    check(pg.inner_text('.pc-count').startswith('٤ كارت') and '٢ ورقة' in pg.inner_text('.pc-count'), '4 cards with no names by default, on 2 pages')
    pg.click('.pc >> button:has-text("١٠")')
    check(pg.inner_text('.pc-count').startswith('١٠ كارت'), 'the number of cards can change')
    if OUT:
        open(f'{OUT}/card-blank.png', 'wb').write(b)

    # ---- download
    with pg.expect_download() as dl:
        pg.click('.pc >> text=نزّل الكارت صورة')
    d = dl.value
    data = open(d.path(), 'rb').read()
    im, v = card_of(data)
    check(d.suggested_filename == f'talla-{sid}-card.png' and im.shape[:2] == (2100, 990) and v == link(), f'the card downloads as an image ({d.suggested_filename}, {v})')
    pg.keyboard.press('Escape')
    pg.wait_for_selector('.pc', state='detached', timeout=3000)

    # ---- opening a card's QR counts as its own source, and the chart names it
    pg2 = ctx.new_page()
    pg2.goto(link('pa1'))
    pg2.wait_for_timeout(1200)
    st, hst = api('host', q=f'&id={sid}&key={hkey}')
    check((hst.get('opens') or {}).get('s:pc') == 1, f"an open from a card is counted as its own source ({(hst.get('opens') or {}).get('s:pc')})")
    pg2.close()
    pg.reload()
    pg.wait_for_selector('text=كروت ورق للطباعة', timeout=15000)
    check(pg.locator('.db-bars >> text=الكروت المطبوعة').count() == 1, 'the opens chart shows «الكروت المطبوعة»')
    pg.click('text=كروت ورق للطباعة')
    pg.wait_for_selector('.pc', timeout=5000)
    preview(pg, True)
    pg.keyboard.press('Escape')
    # and from the guest list
    pg.click('.db-tabs >> text=الضيوف')
    pg.click('text=اطبع كروت ورق')
    pg.wait_for_selector('.pc', timeout=5000)
    preview(pg, True)
    pg.keyboard.press('Escape')

    # ---- a light design on a bilingual invitation with no guests yet
    pg.goto(B + '/dashboard?id=pc2')
    pg.click('.db-head >> text=كروت ورق')
    pg.wait_for_selector('.pc', timeout=5000)
    b = preview(pg, True)
    _, val = card_of(b)
    check(val == link(None, sid2), f'with no guests the window starts on cards with no names ({val})')
    check(pg.locator('.pc >> button:has-text("English")').count() == 1, 'a bilingual invitation offers both languages')
    pg.click('.pc >> button:has-text("English")')
    b = preview(pg)
    _, val = card_of(b)
    check(val == link(None, sid2), f'the English card keeps its QR ({val})')
    if OUT:
        open(f'{OUT}/card-light-en.png', 'wb').write(b)
    pg.keyboard.press('Escape')

    # ---- English visitors: nothing left in Arabic in the window but the guests' own names and groups
    pg.goto(B + '/dashboard?id=pc1&lang=en')
    pg.wait_for_selector('.db-head >> text=Paper cards', timeout=15000)
    pg.click('.db-head >> text=Paper cards')
    pg.wait_for_selector('.pc', timeout=5000)
    preview(pg, True)
    pg.wait_for_timeout(300)
    txt = pg.eval_on_selector('.modal__box', 'e => e.innerText')
    names = {g['name'] for g in GUESTS} | {g['group'] for g in GUESTS if g['group']}
    left = [ln for ln in txt.split('\n') if AR.search(ln) and not any(n in ln for n in names)]
    check(not left, 'window is all English for English visitors' + (f' (left: {left})' if left else ''))
    if OUT:
        pg.screenshot(path=f'{OUT}/cards-window-en.png')
    pg.evaluate("localStorage.setItem('talla.lang', 'ar')")

    # ---- phone: the window fits
    m = br.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ar-EG', timezone_id='Africa/Cairo')
    mp = m.new_page()
    mp.on('pageerror', lambda e: errs.append(str(e)))
    mp.goto(B + '/dashboard')
    mp.evaluate(f"localStorage.setItem('{KEY}', JSON.stringify({json.dumps([LOCAL])}))")
    mp.goto(B + '/dashboard?id=pc1')
    mp.wait_for_selector('.db-head >> text=كروت ورق', timeout=15000)
    mp.click('.db-head >> text=كروت ورق')
    preview(mp)
    sw = mp.evaluate('document.documentElement.scrollWidth')
    check(sw <= 390, f'no sideways scrolling on a phone ({sw})')
    if OUT:
        mp.screenshot(path=f'{OUT}/cards-phone.png')
    br.close()

check(not errs, 'no JS errors' + (f': {errs[:3]}' if errs else ''))
print('\n' + ('ALL OK' if not fails else f'{len(fails)} FAILED: {fails}'))
sys.exit(1 if fails else 0)
