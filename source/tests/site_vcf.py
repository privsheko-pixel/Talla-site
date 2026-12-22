"""«احفظ رقمي» on customers' websites, end to end on the local server (node source/dev.mjs 8790).
Checks: the contact card (vCard 3.0) a visitor saves holds the owner's name, number, site link, accounts, address and a
small photo, with lines folded the way phones expect; iPhone gets it inline and others as a file; saves are counted for
the owner apart from the visits; the share button shares (or copies) the site link; drafts and the editor's preview
don't hand out a card; and the owner sees the count in «الزيارات والرسايل», in Arabic and English.
python3 source/tests/site_vcf.py [screenshot_dir]"""
import base64
import hashlib
import io
import json
import os
import sys
import time
import urllib.request

from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright

B = 'http://127.0.0.1:8790'
OUT = sys.argv[1] if len(sys.argv) > 1 else ''
YEAR = 365 * 86400 * 1000
ANDROID = 'Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Mobile Safari/537.36'
IPHONE = 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 Mobile/15E148 Safari/604.1'
INSTA = IPHONE.replace('Safari/604.1', 'Instagram 330.0.0.0 (iPhone15,2; iOS 17_5; ar_EG)')


def redis(*cmd):
    r = urllib.request.urlopen(urllib.request.Request(B + '/__redis', json.dumps(list(cmd)).encode(), {'Content-Type': 'application/json'}))
    return json.loads(r.read())['result']


def api(a, body=None, tok=None, q='', raw=False):
    h = {'Content-Type': 'application/json'}
    if tok:
        h['Authorization'] = 'Bearer ' + tok
    req = urllib.request.Request(f'{B}/api/t?a={a}{q}', json.dumps(body).encode() if body is not None else None, h, method='POST' if body is not None else 'GET')
    try:
        r = urllib.request.urlopen(req)
        data = r.read()
        return (r.status, r.headers, data) if raw else (r.status, json.loads(data))
    except urllib.error.HTTPError as e:
        data = e.read()
        return (e.code, e.headers, data) if raw else (e.code, json.loads(data or b'{}'))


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


def jpeg_b64(size, q=85, noise=False):
    im = Image.new('RGB', (size, size), (255, 214, 226))
    d = ImageDraw.Draw(im)
    d.ellipse([size * 0.15, size * 0.15, size * 0.85, size * 0.85], fill=(214, 69, 122))
    if noise:
        im = Image.frombytes('RGB', (size, size), os.urandom(size * size * 3))
    b = io.BytesIO()
    im.save(b, 'JPEG', quality=q)
    return base64.b64encode(b.getvalue()).decode()


def card(text):
    """vCard text -> (physical lines, {name: [(params, value)]}) after unfolding."""
    phys = text.split('\r\n')
    logical = []
    for ln in phys:
        if ln.startswith(' ') and logical:
            logical[-1] += ln[1:]
        elif ln:
            logical.append(ln)
    out = {}
    for ln in logical:
        k, _, v = ln.partition(':')
        name, *params = k.split(';')
        out.setdefault(name, []).append((params, v))
    return phys, out


def go_live(h):
    s = json.loads(redis('GET', 't:site:' + h))
    s.update(status='live', until=int(time.time() * 1000) + YEAR)
    redis('SET', 't:site:' + h, json.dumps(s))


tag = os.urandom(3).hex()
cust = session(f'vcf-{tag}@example.com', 'customer', [])
h = 'noor-' + tag
st, s = api('ssave', {'h': h, 'site': {'type': 'biz', 'name': 'حلويات نور; وبس', 'phone': '01000000000', 'theme': 'rose', 'bio': 'تورت وحلويات بيتي، الطلب قبلها بيومين.',
                                        'hours': 'كل يوم من 12 الضهر لـ 10 بالليل', 'address': 'مدينة نصر، القاهرة', 'links': {'instagram': '@noorbakes', 'website': 'noorbakes.com', 'tiktok': 'https://www.tiktok.com/@noor'}}}, cust)
check('customer makes a business site', st == 200, st)
big = jpeg_b64(420, 85, noise=True)     # about 180k of base64: under the upload limit, too big for a card
thumb = jpeg_b64(200)
st, s = api('sphoto', {'h': h, 'kind': 'avatar', 'mime': 'image/jpeg', 'data': big, 'thumb': thumb}, cust)
check('avatar uploads with its small copy', st == 200 and redis('GET', 't:m:' + s['avatar'] + 'v') is not None, st)
first_avatar = s['avatar']

# a draft can't be saved as a contact yet
st, _, _ = api('svcf', q=f'&h={h}', raw=True)
check('a site that is not live has no contact card', st == 404, st)
go_live(h)

st, hd, body = api('svcf', q=f'&h={h}', raw=True)
text = body.decode('utf-8')
phys, c = card(text)
check('card is served as a vCard file', st == 200 and hd['Content-Type'].startswith('text/vcard') and hd['Content-Disposition'].startswith('attachment;') and f'filename="{h}.vcf"' in hd['Content-Disposition'], (st, hd['Content-Type'], hd['Content-Disposition']))
check('vCard 3.0 with CRLF line endings', text.startswith('BEGIN:VCARD\r\nVERSION:3.0\r\n') and text.endswith('END:VCARD\r\n') and '\n' not in text.replace('\r\n', ''))
check('every physical line is at most 75 bytes', all(len(ln.encode('utf-8')) <= 75 for ln in phys), max(len(ln.encode('utf-8')) for ln in phys))
check('name is escaped and shown as the business', c['FN'][0][1] == 'حلويات نور\\; وبس' and c['ORG'][0][1] == 'حلويات نور\\; وبس' and c.get('X-ABShowAs', [([], '')])[0][1] == 'COMPANY', (c.get('FN'), c.get('ORG')))
check('the WhatsApp number in international form', c['TEL'][0][1] == '+201000000000' and 'TYPE=CELL,VOICE' in c['TEL'][0][0], c.get('TEL'))
urls = [v for _, v in c.get('URL', [])]
check('the site link and the website', any(u.endswith(f'/s/{h}') for u in urls) and 'https://noorbakes.com' in urls, urls)
soc = {p[0]: v for p, v in c.get('X-SOCIALPROFILE', [])}
check('accounts as social profiles', soc.get('TYPE=instagram') == 'https://instagram.com/noorbakes' and soc.get('TYPE=tiktok') == 'https://www.tiktok.com/@noor', soc)
check('address and a note with the bio and the hours', c['ADR'][0][1] == ';;مدينة نصر، القاهرة;;;;' and c['NOTE'][0][1] == 'تورت وحلويات بيتي، الطلب قبلها بيومين.\\nكل يوم من 12 الضهر لـ 10 بالليل', (c.get('ADR'), c.get('NOTE')))
ph = c.get('PHOTO', [([], '')])[0]
im = Image.open(io.BytesIO(base64.b64decode(ph[1]))) if ph[1] else None
check('the small photo goes in, not the big one', im is not None and im.size == (200, 200) and 'TYPE=JPEG' in ph[0] and 'ENCODING=b' in ph[0], im and im.size)
st, hd, _ = api('svcf', q=f'&h={h}&i=1', raw=True)
check('iPhone gets the card inline', st == 200 and hd['Content-Disposition'].startswith('inline;'), hd['Content-Disposition'])

# a new profile photo replaces the old one and its small copy; removing it takes both away
st, s = api('sphoto', {'h': h, 'kind': 'avatar', 'mime': 'image/jpeg', 'data': jpeg_b64(300), 'thumb': jpeg_b64(120)}, cust)
check('replacing the photo removes the old small copy', st == 200 and redis('GET', 't:m:' + first_avatar + 'v') is None and redis('GET', 't:m:' + first_avatar) is None and redis('GET', 't:m:' + s['avatar'] + 'v') is not None)
st, s2 = api('sphdel', {'h': h, 'mid': s['avatar']}, cust)
check('removing the photo removes its small copy', st == 200 and not s2['avatar'] and redis('GET', 't:m:' + s['avatar'] + 'v') is None)
_, _, body = api('svcf', q=f'&h={h}', raw=True)
check('no photo, no PHOTO line', 'PHOTO' not in card(body.decode())[1])
# photos uploaded before today have no small copy: a small one still goes in, a big one is left out
api('sphoto', {'h': h, 'kind': 'avatar', 'mime': 'image/jpeg', 'data': jpeg_b64(160)}, cust)
_, _, body = api('svcf', q=f'&h={h}', raw=True)
check('an older small photo is used as it is', 'PHOTO' in card(body.decode())[1])
api('sphoto', {'h': h, 'kind': 'avatar', 'mime': 'image/jpeg', 'data': big}, cust)
_, _, body = api('svcf', q=f'&h={h}', raw=True)
check('an older big photo is left out of the card', 'PHOTO' not in card(body.decode())[1])
api('sphoto', {'h': h, 'kind': 'avatar', 'mime': 'image/jpeg', 'data': big, 'thumb': thumb}, cust)

# a personal site: no company, no address; no number, no button
hp = 'omar-' + tag
api('ssave', {'h': hp, 'site': {'type': 'me', 'name': 'Omar Photography', 'phone': '+966 50 123 4567', 'lang': 'en', 'address': 'Riyadh', 'bio': 'Weddings, portraits'}}, cust)
go_live(hp)
_, _, body = api('svcf', q=f'&h={hp}', raw=True)
c2 = card(body.decode())[1]
check('personal card: name and number, no company or address', c2['FN'][0][1] == 'Omar Photography' and 'ORG' not in c2 and 'ADR' not in c2 and c2['TEL'][0][1] == '+966501234567', c2.keys())
hn = 'nophone-' + tag
cust2 = session(f'vcf2-{tag}@example.com', 'customer', [])          # three sites to an account: this one is someone else's
api('ssave', {'h': hn, 'site': {'type': 'biz', 'name': 'من غير رقم'}}, cust2)
go_live(hn)
hd_ = 'draft-' + tag
api('ssave', {'h': hd_, 'site': {'type': 'biz', 'name': 'لسه بنجهّز', 'phone': '01011111111'}}, cust)

errs = []
with sync_playwright() as p:
    br = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])

    def ctx_for(ua, **kw):
        ctx = br.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ar-EG', user_agent=ua, accept_downloads=True, **kw)
        return ctx

    def page(ctx):
        pg = ctx.new_page()
        pg.on('pageerror', lambda e: errs.append(f'pageerror {e}'))
        pg.on('console', lambda m: errs.append(f'console {m.text}') if m.type == 'error' and 'Failed to load resource' not in m.text else None)
        return pg

    # Android visitor: save downloads the card; share uses the phone's share sheet
    ctx = ctx_for(ANDROID)
    ctx.add_init_script("window.__shared = []; navigator.share = (d) => { window.__shared.push(d); return Promise.resolve(); };")
    v = page(ctx)
    v.goto(f'{B}/s/{h}', wait_until='domcontentloaded')
    v.wait_for_selector('.sv-hero', timeout=8000)
    save = v.get_by_role('link', name='احفظ رقمنا')
    check('business site shows «احفظ رقمنا» and «شارك»', save.count() == 1 and v.get_by_role('button', name='شارك').count() == 1)
    check('android link asks for the file, not inline', save.get_attribute('href') == f'/api/t?a=svcf&h={h}', save.get_attribute('href'))
    with v.expect_download() as dl:
        save.click()
    f = dl.value
    got = open(f.path(), 'rb').read().decode('utf-8')
    check('tapping it downloads the contact card, named after the business', f.suggested_filename == 'حلويات نور وبس.vcf' and got.startswith('BEGIN:VCARD') and 'TEL;TYPE=CELL,VOICE:+201000000000' in got, f.suggested_filename)
    v.wait_for_timeout(200)
    check('and says how to finish on Android', 'افتح الملف اللي نزل' in v.locator('.sv-note').inner_text())
    if OUT:
        v.screenshot(path=f'{OUT}/vcf-android.png')
    v.get_by_role('button', name='شارك').click()
    v.wait_for_timeout(200)
    shared = v.evaluate('window.__shared')
    check('share opens the share sheet with the site link', len(shared) == 1 and shared[0]['url'] == f'{B}/s/{h}' and shared[0]['title'] == 'حلويات نور; وبس', shared)
    check('no sideways scroll on the phone', v.evaluate('document.documentElement.scrollWidth <= innerWidth'))
    # without a share sheet the link is copied
    v.evaluate('() => { delete navigator.share; Object.defineProperty(navigator, "share", { value: undefined, configurable: true }); }')
    ctx.grant_permissions(['clipboard-read', 'clipboard-write'], origin=B)
    v.get_by_role('button', name='شارك').click()
    v.wait_for_timeout(300)
    check('no share sheet: the link is copied', 'اتنسخ اللينك' in v.locator('.sv-note').inner_text() and v.evaluate('navigator.clipboard.readText()') == f'{B}/s/{h}')
    # a personal site says «احفظ رقمي», in English when the site is English; no number, no save button
    v.goto(f'{B}/s/{hp}', wait_until='domcontentloaded')
    v.wait_for_selector('.sv-hero', timeout=8000)
    check('english personal site shows «Save contact» and «Share»', v.get_by_role('link', name='Save contact').count() == 1 and v.get_by_role('button', name='Share').count() == 1)
    v.goto(f'{B}/s/{hn}', wait_until='domcontentloaded')
    v.wait_for_selector('.sv-hero', timeout=8000)
    check('a site with no number has no save button but can be shared', v.locator('.sv-ctas--more a').count() == 0 and v.get_by_role('button', name='شارك').count() == 1)
    ctx.close()

    # iPhone: the card opens inline in Contacts, nothing else to say
    ctx = ctx_for(IPHONE)
    v = page(ctx)
    v.goto(f'{B}/s/{h}', wait_until='domcontentloaded')
    v.wait_for_selector('.sv-hero', timeout=8000)
    check('iPhone link opens the card inline', v.get_by_role('link', name='احفظ رقمنا').get_attribute('href') == f'/api/t?a=svcf&h={h}&i=1')
    if OUT:
        v.screenshot(path=f'{OUT}/vcf-iphone.png')
    ctx.close()

    # Instagram's browser can't always hand a card over: the visitor is told how to open the page in the browser
    ctx = ctx_for(INSTA)
    v = page(ctx)
    v.route(f'**/api/t?a=svcf*', lambda r: r.fulfill(status=204, body=''))
    v.goto(f'{B}/s/{h}', wait_until='domcontentloaded')
    v.wait_for_selector('.sv-hero', timeout=8000)
    v.get_by_role('link', name='احفظ رقمنا').click()
    v.wait_for_timeout(300)
    check('inside Instagram the visitor is told to open it in the browser', v.locator('.sv-note').count() == 1 and 'افتح الصفحة في المتصفح' in v.locator('.sv-note').inner_text())
    ctx.close()

    # the owner: their own draft and the editor's preview don't hand out cards
    ctx = ctx_for(ANDROID)
    ctx.add_init_script("localStorage.setItem('talla.ctok', JSON.stringify(%s))" % json.dumps(cust))
    o = page(ctx)
    o.goto(f'{B}/s/{hd_}', wait_until='domcontentloaded')
    o.wait_for_selector('.sv-banner', timeout=8000)
    o.get_by_role('link', name='احفظ رقمنا').click()
    o.wait_for_timeout(300)
    check('owner\'s draft: the button explains it works once live', 'بعد ما الموقع يتنشر' in o.locator('.sv-note').inner_text())
    o.goto(f'{B}/mysite', wait_until='domcontentloaded')
    o.wait_for_selector('.ms-pv .sv-hero', timeout=8000)
    o.locator('.ms-pv').get_by_role('link', name='احفظ رقمنا').click()
    o.wait_for_timeout(300)
    check('editor preview: no card, a short note instead', 'بعد ما الموقع يتنشر' in o.locator('.ms-pv .sv-note').inner_text())
    # a photo picked in the editor goes up with its small copy
    pic = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'assets', 'art', 'tawwash.jpg')
    with o.expect_response(lambda r: 'a=sphoto' in r.url) as resp:
        o.locator('.ms-photos + input[type=file]').set_input_files(pic)
    av = resp.value.json().get('avatar', '')
    small = json.loads(redis('GET', 't:m:' + av + 'v') or 'null')
    sim = Image.open(io.BytesIO(base64.b64decode(small['d']))) if small else None
    check('editor uploads the profile photo with a small copy for the card', sim is not None and max(sim.size) <= 256, sim and sim.size)
    o.close()
    ctx.close()

    # saves counted for the owner, apart from visits
    st, r = api('sinbox', None, cust, f'&h={h}')
    n = r.get('vcf')
    check('saves are counted apart from visits', st == 200 and n == 6 and 'vcf' not in r.get('views', {}), (n, r.get('views')))
    ctx = ctx_for(ANDROID)
    ctx.add_init_script("localStorage.setItem('talla.ctok', JSON.stringify(%s))" % json.dumps(cust))
    o = page(ctx)
    o.goto(f'{B}/mysite', wait_until='domcontentloaded')
    o.get_by_role('button', name='الزيارات والرسايل').click()
    o.wait_for_selector('.ms-saves', timeout=8000)
    want = f'اتحفظ رقمك {n:,} مرة'.translate(str.maketrans('0123456789', '٠١٢٣٤٥٦٧٨٩'))
    check('owner sees how many saved the number', want in o.locator('.ms-saves').inner_text(), o.locator('.ms-saves').inner_text())
    if OUT:
        o.screenshot(path=f'{OUT}/vcf-owner.png')
    o.goto(f'{B}/mysite?lang=en', wait_until='domcontentloaded')
    o.get_by_role('button', name='Visits and messages').click()
    o.wait_for_selector('.ms-saves', timeout=8000)
    o.wait_for_timeout(300)
    en = o.locator('.ms-saves').inner_text()
    check('and in English', f'Your number was saved {n} times' in en and 'Save contact' in en, en)
    o.evaluate("localStorage.setItem('talla.lang', 'ar')")
    ctx.close()
    br.close()

check('no JS errors', not errs, errs[:5])
print('\nALL GOOD' if not fails else f'\n{len(fails)} FAILED')
sys.exit(1 if fails else 0)
