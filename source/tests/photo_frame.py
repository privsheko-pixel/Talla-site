"""«كادر الفرح»: the guests' photo frame, on the local server (node source/dev.mjs 8790).
Checks: the album on the guest page offers it under the occasion's own name; the window opens on the body (not trapped
in the album card) with a stand-in photo, the camera input asks for the front camera; a chosen photo fills the window,
the guest drags it to place it (a red/blue photo shows all red, then all blue) and zooms; the window frame has the names
and the date under the photo, the card frame keeps the photo full-bleed with the invitation card in the reading-side
corner; story 1080x1920 and post 1080x1350; the download is that JPEG; the demo says uploading needs the real
invitation; on a live invitation the photo goes to the album under the guest's name (asked for when it is not known),
once per look; the hosts try it from their album tab and their upload lands there; English; the scroll-down pill is
centred; no sideways scroll on a phone; no JS errors.
python3 source/tests/photo_frame.py [screenshot dir]"""
import io
import json
import sys
import tempfile
import urllib.request
from PIL import Image
from playwright.sync_api import sync_playwright

B = 'http://127.0.0.1:8790'
PNG = 'data:image/png;base64,' + 'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=='
OUT = sys.argv[1] if len(sys.argv) > 1 else ''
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


def live_invite(inv):
    st, r = api('submit', {'inv': inv, 'pay': {'method': 'instapay', 'payer': 'test', 'amount': 100, 'cur': 'EGP'}, 'proof': PNG})
    assert st == 200, r
    raw = json.loads(redis('GET', 't:inv:' + r['id']))
    raw['st'] = 'live'
    redis('SET', 't:inv:' + r['id'], json.dumps(raw))
    return r['id'], r['key']


tmp = tempfile.mkdtemp()
# a landscape photo: left half red, right half blue, so where it sits in the window shows in the pixels
PHOTO = tmp + '/redblue.jpg'
im = Image.new('RGB', (2400, 1200), (220, 30, 40))
im.paste((30, 60, 220), (1200, 0, 2400, 1200))
im.save(PHOTO, 'JPEG', quality=92)


def pixels(pg):
    """The frame as the guest sees it, read back from the canvas at full size."""
    url = pg.evaluate("() => document.querySelector('.fk canvas').toDataURL('image/png')")
    import base64
    return Image.open(io.BytesIO(base64.b64decode(url.split(',', 1)[1]))).convert('RGB')


def near(c, ref, tol=40):
    return all(abs(a - b) <= tol for a, b in zip(c, ref))


RED, BLUE = (220, 30, 40), (30, 60, 220)


def drawn(pg, prev=None, timeout=8000):
    """Wait until the canvas shows something new (the frame is drawn after fonts and art load)."""
    pg.wait_for_function("() => { const c = document.querySelector('.fk canvas'); return c && !document.querySelector('.fk__wait'); }", timeout=timeout)
    pg.wait_for_timeout(250)
    return pixels(pg)


def open_frame(pg, path):
    pg.goto(B + path, wait_until='networkidle')
    if pg.locator('.op').count():
        pg.click('.op')
        pg.wait_for_timeout(2600)
    pg.locator('.ig-frame').scroll_into_view_if_needed()
    pg.click('.ig-frame')
    pg.wait_for_selector('.fk canvas', timeout=10000)


def pick(pg, label):
    with pg.expect_file_chooser() as fc:
        pg.locator('.fk__btn', has_text=label).click()
    fc.value.set_files(PHOTO)
    pg.wait_for_function("() => !!document.querySelector('.fk__zoom')", timeout=8000)


def drag(pg, dx):
    box = pg.locator('.fk canvas').bounding_box()
    x, y = box['x'] + box['width'] / 2, box['y'] + box['height'] / 2
    pg.mouse.move(x, y)
    pg.mouse.down()
    for i in range(1, 9):
        pg.mouse.move(x + dx * i / 8, y)
    pg.mouse.up()
    pg.wait_for_timeout(250)


errs = []
PHONE = dict(viewport={'width': 390, 'height': 844}, device_scale_factor=1, is_mobile=True, has_touch=True, accept_downloads=True)
with sync_playwright() as p:
    br = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    ctx = br.new_context(**PHONE, locale='ar-EG', timezone_id='Africa/Cairo')

    # ---- the demo invitation, Egyptian wedding
    pg = ctx.new_page()
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(B + '/i?demo=tawq&occ=wedding&n1=سلمى&n2=آدم', wait_until='networkidle')
    pg.click('.op')
    pg.wait_for_timeout(2600)
    pill = pg.locator('.ig-more').bounding_box()
    check(pill and abs(pill['x'] + pill['width'] / 2 - 195) <= 2, f"the scroll-down pill is centred ({pill and round(pill['x'] + pill['width'] / 2)} of 390)")
    btn = pg.locator('.ig-frame')
    check(btn.count() == 1 and 'صوّر بكادر الفرح' in btn.inner_text(), 'the album offers «صوّر بكادر الفرح»')
    btn.scroll_into_view_if_needed()
    btn.click()
    pg.wait_for_selector('.fk canvas', timeout=10000)
    check(pg.evaluate("() => document.querySelector('.fk').parentElement === document.body"), 'the window sits on the page body, not inside the album card')
    check(pg.locator('.fk h3').inner_text() == 'كادر الفرح', 'titled «كادر الفرح»')
    img = drawn(pg)
    check(img.size == (1080, 1920), f'a story-sized frame from the start ({img.size})')
    check(not near(img.getpixel((540, 700)), (0, 0, 0), 20), 'a stand-in photo shows what the frame will look like')
    cam = pg.locator('.fk input[type=file][capture]')
    check(cam.count() == 1 and cam.get_attribute('capture') == 'user' and cam.get_attribute('accept') == 'image/*', 'the camera button opens the front camera')
    if OUT:
        pg.screenshot(path=OUT + '/frame-start.png')

    pick(pg, 'اختار من صورك')
    img = drawn(pg)
    # window frame: x 60..1020, y 150..1400
    cl, cr = img.getpixel((300, 775)), img.getpixel((800, 775))
    check(near(cl, RED) and near(cr, BLUE), f'the photo fills the window, centred: red on the left, blue on the right ({cl}, {cr})')
    below = img.crop((140, 1440, 940, 1600)).convert('L')
    lo, hi = below.getextrema()
    check(hi - lo > 80, 'the names are written under the photo')
    if OUT:
        pg.screenshot(path=OUT + '/frame-window.png')
    drag(pg, 400)                                     # drag right: the photo's left (red) side comes into view
    img = pixels(pg)
    check(all(near(img.getpixel((x, 775)), RED) for x in (100, 540, 980)), 'dragging right shows the red half across the window')
    drag(pg, -800)
    img = pixels(pg)
    check(all(near(img.getpixel((x, 775)), BLUE) for x in (100, 540, 980)), 'dragging left shows the blue half across the window')
    pg.locator('.fk__zoom input').fill('3')
    pg.wait_for_timeout(250)
    check(pg.locator('.fk__zoom input').input_value() == '3', 'the zoom goes to 3x')

    # card frame: photo full-bleed, the invitation card in the bottom right corner (Arabic reads from the right)
    pg.locator('.fk__chip', has_text='كارت الدعوة').click()
    img = drawn(pg)
    check(img.size == (1080, 1920), 'the card frame is a story too')
    check(near(img.getpixel((60, 120)), RED) or near(img.getpixel((60, 120)), BLUE), 'the photo runs to the edges')
    corner = img.crop((620, 980, 1020, 1660))
    light = sum(1 for px in corner.get_flattened_data() if px[0] > 235 and px[1] > 235 and px[2] > 225)
    check(light > 3000, f'the invitation card sits in the bottom right corner with its light border ({light})')
    left = img.crop((60, 980, 460, 1600))
    light_l = sum(1 for px in left.get_flattened_data() if px[0] > 235 and px[1] > 235 and px[2] > 225)
    check(light_l < 500, 'nothing of the card on the left side')
    if OUT:
        pg.screenshot(path=OUT + '/frame-card.png')
    pg.locator('.fk__chip', has_text='بوست').click()
    img = drawn(pg)
    check(img.size == (1080, 1350), f'a post is 1080x1350 ({img.size})')
    pg.locator('.fk__chip', has_text='برواز').click()
    img = drawn(pg)
    with pg.expect_download() as dl:
        pg.locator('.fk__btn', has_text='نزّل الصورة').click()
    path = tmp + '/dl.jpg'
    dl.value.save_as(path)
    got = Image.open(path)
    check(dl.value.suggested_filename == 'talla-demo-post.jpg' and got.format == 'JPEG' and got.size == (1080, 1350), f'the download is the post as a JPEG ({dl.value.suggested_filename}, {got.format}, {got.size})')
    check(pg.locator('.fk__msg').inner_text() == 'اتنزّلت الصورة.', 'it says the photo is saved')
    pg.locator('.fk__btn', has_text='حطّها في الألبوم').click()
    check('الدعوة الحقيقية' in pg.locator('.fk__msg').inner_text(), 'the demo says adding to the album works on the real invitation')
    check(pg.evaluate('document.documentElement.scrollWidth') <= 390 and pg.evaluate("document.querySelector('.fk__box').scrollWidth <= document.querySelector('.fk__box').clientWidth"), 'no sideways scroll on a phone')
    pg.keyboard.press('Escape')
    pg.wait_for_timeout(200)
    check(pg.locator('.fk').count() == 0, 'Escape closes it')
    pg.close()

    # ---- a live Egyptian sebou: the photo goes to the album under the guest's name
    sid, key = live_invite({'occ': 'sebou', 'n1': 'يونس', 'design': 'quill', 'opener': 'none', 'date': '2027-03-02', 'time': '17:00', 'venue': 'البيت', 'album': True, 'lang': 'ar'})
    pg = ctx.new_page()
    pg.on('pageerror', lambda e: errs.append(str(e)))
    open_frame(pg, f'/i/{sid}')
    check(pg.locator('.fk h3').inner_text() == 'كادر السبوع', 'a sebou gets «كادر السبوع»')
    pick(pg, 'افتح الكاميرا')
    drawn(pg)
    up = pg.locator('.fk__btn', has_text='حطّها في الألبوم')
    up.click()
    check('اكتب اسمك' in pg.locator('.fk__msg').inner_text(), 'asks for the name first')
    pg.locator('.fk__name input').fill('خالتو منى')
    up.click()
    pg.wait_for_function("() => (document.querySelector('.fk__msg') || {}).textContent === 'اتحطّت في الألبوم، شكرًا!'", timeout=15000)
    st, a = api('album', q=f'&id={sid}')
    items = [x for x in a.get('items', []) if x.get('k') == 'p']
    check(len(items) == 1 and items[0].get('by') == 'خالتو منى', f'the framed photo is in the album under her name ({items})')
    if items:
        raw = urllib.request.urlopen(f"{B}/api/t?a=m&mid={items[0]['mid']}").read()
        ph = Image.open(io.BytesIO(raw))
        check(ph.format == 'JPEG' and ph.size == (900, 1600), f'it is the framed story, shrunk for the album ({ph.format}, {ph.size})')
    done = pg.locator('.fk__btn', has_text='اتحطّت في الألبوم')
    check(done.count() == 1 and done.is_disabled(), 'the same look cannot go up twice')
    pg.locator('.fk__chip', has_text='كارت الدعوة').click()
    drawn(pg)
    check(pg.locator('.fk__btn', has_text='حطّها في الألبوم').is_enabled(), 'a new look can go up')
    pg.locator('.fk__x').click()
    pg.wait_for_timeout(300)
    check(pg.locator('.fk').count() == 0, 'the close button closes it')
    check(pg.locator('#album input').first.input_value() == 'خالتو منى', 'the album keeps the name she typed')
    pg.close()

    # ---- English guest page
    pg = ctx.new_page()
    pg.on('pageerror', lambda e: errs.append(str(e)))
    open_frame(pg, '/i?demo=anwar&occ=grad&n1=Reem&lang=en')
    check(pg.locator('.fk h3').inner_text() == 'Photo frame' and pg.locator('.fk').get_attribute('dir') == 'ltr', 'English window, left to right')
    pick(pg, 'Choose a photo')
    img = drawn(pg)
    check(img.size == (1080, 1920), 'English frame drawn')
    pg.locator('.fk__chip', has_text='Invitation card').click()
    img = drawn(pg)
    corner = img.crop((60, 980, 460, 1660))
    light = sum(1 for px in corner.get_flattened_data() if px[0] > 235 and px[1] > 235 and px[2] > 225)
    check(light > 3000, f'in English the card sits in the bottom left corner ({light})')
    if OUT:
        pg.screenshot(path=OUT + '/frame-en.png')
    pg.close()

    # ---- the hosts try it from their album tab, and their photo lands there
    pg = ctx.new_page()
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(f'{B}/dashboard#k={sid}.{key}', wait_until='domcontentloaded')
    pg.wait_for_selector('.db-tabs', timeout=20000)
    pg.wait_for_timeout(800)
    pg.locator('.db-tabs button', has_text='الألبوم').click()
    pg.wait_for_selector('.db-frame', timeout=8000)
    check('كادر الصور لضيوفكم' in pg.locator('.db-frame').inner_text(), 'the album tab tells the hosts about the frame')
    pg.locator('.db-frame button').click()
    pg.wait_for_selector('.fk canvas', timeout=10000)
    check(pg.locator('.fk h3').inner_text() == 'كادر السبوع', 'it opens with their own invitation')
    pick(pg, 'اختار من صورك')
    drawn(pg)
    pg.locator('.fk__name input').fill('أم يونس')
    pg.locator('.fk__btn', has_text='حطّها في الألبوم').click()
    pg.wait_for_function("() => (document.querySelector('.fk__msg') || {}).textContent === 'اتحطّت في الألبوم، شكرًا!'", timeout=15000)
    pg.keyboard.press('Escape')
    pg.wait_for_timeout(1500)
    check(pg.locator('.db-album figure').count() == 2, 'their photo shows in the album tab with the guest\'s')
    if OUT:
        pg.screenshot(path=OUT + '/frame-dashboard.png')
    pg.close()

    # ---- the dashboard in English
    ectx = br.new_context(viewport={'width': 1280, 'height': 900}, locale='en-US', timezone_id='Asia/Dubai')
    pg = ectx.new_page()
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(f'{B}/dashboard?lang=en#k={sid}.{key}', wait_until='domcontentloaded')
    pg.wait_for_selector('.db-tabs', timeout=20000)
    pg.wait_for_timeout(800)
    pg.locator('.db-tabs button', has_text='Album').click()
    pg.wait_for_selector('.db-frame', timeout=8000)
    t = pg.locator('.db-frame').inner_text()
    check('A photo frame for your guests' in t and 'Try the frame' in t, 'the album tab card is in English')
    pg.locator('.db-frame button').click()
    pg.wait_for_selector('.fk canvas', timeout=10000)
    check(pg.locator('.fk h3').inner_text() == 'Photo frame', 'the window is in English on the English dashboard')
    pg.close()
    br.close()

print('errors:', errs)
if errs:
    fails.append('JS errors')
print('FAILED: ' + '; '.join(fails) if fails else 'ALL OK')
sys.exit(1 if fails else 0)
