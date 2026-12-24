"""«طلبك», the order basket on customers' business websites, end to end on the local server (node source/dev.mjs 8790).
Checks: visitors add services and change quantities; the basket and the bar at the bottom show the lines and the total
(only when every price is one plain number in the same currency, in the seller's own digits); the WhatsApp message
holds each line, the total, the visitor's name and notes and goes to the site's number; the basket survives a reload
and can be cleared; each order is counted for the owner apart from the visits and shown in «الزيارات والرسايل» in
Arabic and English; drafts and the editor's preview show the message instead of sending it and count nothing; English
sites read in English; a site without a number has no basket; no sideways scroll on the phone.
python3 source/tests/site_bag.py [screenshot_dir]"""
import hashlib
import json
import os
import sys
import time
import urllib.request
from urllib.parse import unquote

from playwright.sync_api import sync_playwright

B = 'http://127.0.0.1:8790'
OUT = sys.argv[1] if len(sys.argv) > 1 else ''
YEAR = 365 * 86400 * 1000
ANDROID = 'Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Mobile Safari/537.36'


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
    print(('ok   ' if cond else 'FAIL ') + name, extra if not cond else '')
    if not cond:
        fails.append(name)


def go_live(h):
    s = json.loads(redis('GET', 't:site:' + h))
    s.update(status='live', until=int(time.time() * 1000) + YEAR)
    redis('SET', 't:site:' + h, json.dumps(s))


tag = os.urandom(3).hex()
cust = session(f'bag-{tag}@example.com', 'customer', [])
h = 'noorbag-' + tag
svc = [{'t': 'تورتة شوكولاتة', 'p': '250 ج.م', 'd': 'تكفي ٨ أفراد'}, {'t': 'علبة كب كيك', 'p': '١٥٠ ج.م', 'd': ''},
       {'t': 'كيكة بالاسم', 'p': 'من 400 ج.م', 'd': 'حسب الحجم'}, {'t': '', 'p': '', 'd': ''}]
ABOUT = 'تورت وحلويات بيتي بنعملها بإيدينا كل يوم من غير مواد حافظة. تورت وحلويات بيتي بنعملها بإيدينا كل يوم من غير مواد حافظة. تورت وحلويات بيتي بنعملها بإيدينا كل يوم من غير مواد حافظة. تورت وحلويات بيتي بنعملها بإيدينا كل يوم من غير مواد حافظة. تورت وحلويات بيتي بنعملها بإيدينا كل يوم من غير مواد حافظة. تورت وحلويات بيتي بنعملها بإيدينا كل يوم من غير مواد حافظة. تورت وحلويات بيتي بنعملها بإيدينا كل يوم من غير مواد حافظة. تورت وحلويات بيتي بنعملها بإيدينا كل يوم من غير مواد حافظة. تورت وحلويات بيتي بنعملها بإيدينا كل يوم من غير مواد حافظة.'
st, _ = api('ssave', {'h': h, 'site': {'type': 'biz', 'name': 'حلويات نور', 'phone': '01000000000', 'theme': 'rose', 'bio': 'تورت وحلويات بيتي في مدينة نصر.', 'about': ABOUT, 'services': svc}}, cust)
check('customer makes a business site with services', st == 200, st)
go_live(h)
cust2 = session(f'bag2-{tag}@example.com', 'customer', [])
he = 'omarbag-' + tag
api('ssave', {'h': he, 'site': {'type': 'biz', 'name': 'Omar Studio', 'lang': 'en', 'phone': '+966 50 123 4567', 'theme': 'calm', 'about': 'Portraits, weddings and family albums in Riyadh. ' * 12,
                                'services': [{'t': 'Portrait session', 'p': 'SAR 300', 'd': ''}, {'t': 'Wedding album', 'p': 'SAR 1,200', 'd': ''}]}}, cust2)
go_live(he)
hn = 'nonum-' + tag
api('ssave', {'h': hn, 'site': {'type': 'biz', 'name': 'من غير رقم', 'services': [{'t': 'حاجة', 'p': '10 ج.م', 'd': ''}]}}, cust2)
go_live(hn)
hd_ = 'bagdraft-' + tag
api('ssave', {'h': hd_, 'site': {'type': 'biz', 'name': 'لسه بنجهّز', 'phone': '01011111111', 'services': [{'t': 'بسبوسة', 'p': '90 ج.م', 'd': ''}]}}, cust)

st, _ = api('sord', {'h': hd_})
check('a draft site counts no orders', st == 404, st)
st, _ = api('sord', {'h': 'nope-' + tag})
check('an unknown site counts no orders', st == 404, st)

errs = []
with sync_playwright() as p:
    br = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])

    def ctx_for(**kw):
        ctx = br.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ar-EG', user_agent=ANDROID, **kw)
        return ctx

    def page(ctx):
        pg = ctx.new_page()
        pg.on('pageerror', lambda e: errs.append(f'pageerror {e}'))
        pg.on('console', lambda m: errs.append(f'console {m.text}') if m.type == 'error' and 'Failed to load resource' not in m.text else None)
        return pg

    wa = []
    ctx = ctx_for()
    ctx.route('https://wa.me/**', lambda route: (wa.append(unquote(route.request.url)), route.fulfill(status=200, body='wa')))
    v = page(ctx)
    v.goto(f'{B}/s/{h}', wait_until='domcontentloaded')
    v.wait_for_selector('.sv-svc', timeout=8000)
    adds = v.locator('.sv-svc .sv-add')
    check('every named service has «ضيف», the empty one has none', adds.count() == 3, adds.count())
    check('no basket and no bar before anything is picked', v.locator('.sv-bag').count() == 0 and v.locator('.sv-bagbar').count() == 0)
    BAR = '.sv-bagbar:not(.is-off)'
    v.get_by_role('button', name='ضيف: تورتة شوكولاتة').click()
    check('picking a cake turns its button into a counter at ١', v.locator('.sv-step b').first.inner_text() == '١')
    v.evaluate('window.scrollTo(0, 0)')
    v.wait_for_timeout(250)
    bar = v.locator(BAR)
    check('the bar at the bottom shows the order and its total', bar.count() == 1 and 'طلبك: حاجة واحدة · 250 ج.م' in bar.inner_text(), bar.inner_text() if bar.count() else '')
    v.get_by_role('button', name='زوّد واحد: تورتة شوكولاتة').click()
    v.get_by_role('button', name='ضيف: علبة كب كيك').click()
    v.evaluate('window.scrollTo(0, 0)')
    v.wait_for_timeout(250)
    check('two lines: the total adds up in the seller\'s Arabic digits', 'طلبك: حاجتين · ٦٥٠ ج.م' in bar.inner_text(), bar.inner_text())
    check('no sideways scroll with the bar showing', v.evaluate('document.documentElement.scrollWidth <= innerWidth'))
    if OUT:
        v.screenshot(path=f'{OUT}/bag-bar.png')
    box = v.locator('.sv-bag')
    v.locator('.sv-bagbar__sum').click()
    v.wait_for_timeout(700)
    check('the bar takes you to the basket, and hides while it shows', box.is_visible() and v.locator(BAR).count() == 0 and not v.locator('.sv-bagbar').is_visible())
    rows = box.locator('li')
    check('the basket lists each line with its count and price', rows.count() == 2 and 'تورتة شوكولاتة × ٢' in rows.nth(0).inner_text() and '250 ج.م' in rows.nth(0).inner_text() and 'علبة كب كيك × ١' in rows.nth(1).inner_text(), [rows.nth(i).inner_text() for i in range(rows.count())])
    check('and the total', box.locator('.sv-bag__tot').inner_text().replace('\n', ' ') == 'الإجمالي ٦٥٠ ج.م', box.locator('.sv-bag__tot').inner_text())
    box.get_by_placeholder('اسمك (اختياري)').fill('سارة')
    box.locator('textarea').fill('التوصيل يوم الخميس')
    if OUT:
        v.screenshot(path=f'{OUT}/bag-box.png')
    with ctx.expect_page() as pop:
        box.get_by_role('link', name='ابعت الطلب على واتساب').click()
    pop.value.wait_for_load_state()
    pop.value.close()
    v.wait_for_timeout(400)
    msg = wa[-1] if wa else ''
    want = ['https://wa.me/201000000000?text=', 'أهلًا، ده طلبي من موقعكم:', '• تورتة شوكولاتة × 2 (250 ج.م)', '• علبة كب كيك × 1 (١٥٠ ج.م)', 'الإجمالي: ٦٥٠ ج.م', 'الاسم: سارة', 'ملاحظات: التوصيل يوم الخميس']
    check('WhatsApp opens on the site\'s number with the whole order', all(w in msg for w in want), msg)
    check('the visitor is told to tap send there', 'دوس «إرسال» من هناك' in box.locator('.sv-note').inner_text())
    st, r = api('sinbox', None, cust, f'&h={h}')
    check('the order is counted for the owner, apart from the visits', st == 200 and r.get('ord') == 1 and 'ord' not in r.get('views', {}), r)

    # the basket is still there after a reload, then a «from» price drops the total
    v.reload(wait_until='domcontentloaded')
    v.wait_for_selector('.sv-bag', timeout=8000)
    check('the basket survives a reload, name and all', v.locator('.sv-bag li').count() == 2 and v.locator('.sv-bag input').input_value() == 'سارة')
    v.get_by_role('button', name='ضيف: كيكة بالاسم').click()
    v.wait_for_timeout(200)
    check('a «from» price: no total, a line saying it is settled on WhatsApp', v.locator('.sv-bag__tot').count() == 0 and 'بيتأكد معاك على واتساب' in v.locator('.sv-bag__hint').inner_text())
    v.evaluate('window.scrollTo(0, 0)')
    v.wait_for_timeout(250)
    check('the bar shows three lines and no total', 'طلبك: ٣ حاجات' in v.locator(BAR).inner_text() and 'ج.م' not in v.locator(BAR).inner_text(), v.locator(BAR).inner_text())
    with ctx.expect_page() as pop:
        v.locator('.sv-bagbar__go').click()
    pop.value.close()
    v.wait_for_timeout(400)
    msg = wa[-1]
    check('the quick «ابعت» in the bar sends the same order', '• كيكة بالاسم × 1 (من 400 ج.م)' in msg and 'الإجمالي' not in msg and 'الاسم: سارة' in msg, msg)
    st, r = api('sinbox', None, cust, f'&h={h}')
    check('two orders counted', r.get('ord') == 2, r.get('ord'))
    # taking items out, then clearing
    v.get_by_role('button', name='شيل واحد: كيكة بالاسم').click()
    v.wait_for_timeout(150)
    check('taking the last one out removes the line', v.locator('.sv-bag li').count() == 2 and v.get_by_role('button', name='ضيف: كيكة بالاسم').count() == 1)
    check('changing the order after sending drops the «sent» note', v.locator('.sv-bag .sv-note').count() == 0)
    v.locator('.sv-bag').get_by_role('button', name='امسح الطلب', exact=True).click()
    v.wait_for_timeout(150)
    check('clearing empties the basket and brings back «ضيف»', v.locator('.sv-bag').count() == 0 and v.locator('.sv-bagbar').count() == 0 and v.locator('.sv-svc .sv-add').count() == 3)
    v.reload(wait_until='domcontentloaded')
    v.wait_for_selector('.sv-svc', timeout=8000)
    check('and it stays empty after a reload', v.locator('.sv-bag').count() == 0)

    # an English site, prices with a thousands comma
    v.goto(f'{B}/s/{he}', wait_until='domcontentloaded')
    v.wait_for_selector('.sv-svc', timeout=8000)
    v.get_by_role('button', name='Add: Portrait session').click()
    v.get_by_role('button', name='Add: Wedding album').click()
    v.evaluate('window.scrollTo(0, 0)')
    v.wait_for_timeout(250)
    check('english bar: items and total', 'Your order: 2 items · SAR 1,500' in v.locator(BAR).inner_text(), v.locator(BAR).inner_text())
    with ctx.expect_page() as pop:
        v.locator('.sv-bagbar__go').click()
    pop.value.close()
    v.wait_for_timeout(300)
    msg = wa[-1]
    check('english message, to the Saudi number', msg.startswith('https://wa.me/966501234567?text=') and 'Hi, here is my order from your website:' in msg and '• Wedding album × 1 (SAR 1,200)' in msg and 'Total: SAR 1,500' in msg, msg)
    if OUT:
        v.locator('.sv-bagbar__sum').click()
        v.wait_for_timeout(600)
        v.screenshot(path=f'{OUT}/bag-en.png')
    # no number: nothing to order through
    v.goto(f'{B}/s/{hn}', wait_until='domcontentloaded')
    v.wait_for_selector('.sv-svc', timeout=8000)
    check('a site without a number has no basket buttons', v.locator('.sv-add').count() == 0)
    ctx.close()

    # the owner: their draft and the editor's preview show the message instead of sending it
    sent_before = len(wa)
    ctx = ctx_for()
    ctx.route('https://wa.me/**', lambda route: (wa.append(unquote(route.request.url)), route.fulfill(status=200, body='wa')))
    ctx.add_init_script("localStorage.setItem('talla.ctok', JSON.stringify(%s))" % json.dumps(cust))
    o = page(ctx)
    o.goto(f'{B}/s/{hd_}', wait_until='domcontentloaded')
    o.wait_for_selector('.sv-banner', timeout=8000)
    o.get_by_role('button', name='ضيف: بسبوسة').click()
    o.locator('.sv-bag').get_by_role('link', name='ابعت الطلب على واتساب').click()
    o.wait_for_timeout(500)
    check('owner\'s draft: the order is shown, not sent', len(wa) == sent_before and len(ctx.pages) == 1 and '• بسبوسة × 1 (90 ج.م)' in o.locator('.sv-bag__pv').inner_text() and 'بعد ما الموقع يتنشر' in o.locator('.sv-bag .sv-note').inner_text())
    o.goto(f'{B}/mysite', wait_until='domcontentloaded')
    o.wait_for_selector('.ms-pv .sv-hero', timeout=8000)
    o.locator('.ms-sites').get_by_role('button', name='حلويات نور').click() if o.locator('.ms-sites').count() else None
    o.wait_for_timeout(500)
    pv = o.locator('.ms-pv')
    pv.get_by_role('button', name='ضيف: تورتة شوكولاتة').click()
    pv.locator('.sv-bag').get_by_role('link', name='ابعت الطلب على واتساب').click()
    o.wait_for_timeout(500)
    check('editor preview: the order is shown inside the phone, nothing sent', len(wa) == sent_before and 'الإجمالي: 250 ج.م' in pv.locator('.sv-bag__pv').inner_text())
    check('the editor explains the basket under the services', 'يختاروا كذا خدمة بالعدد' in o.locator('.ms-form').inner_text())
    st, r = api('sinbox', None, cust, f'&h={h}')
    check('the owner\'s own tries are not counted', r.get('ord') == 2, r.get('ord'))
    o.get_by_role('button', name='الزيارات والرسايل').click()
    o.wait_for_selector('.ms-orders', timeout=8000)
    check('owner sees the orders that came from the site', 'جالك طلبين على واتساب من موقعك' in o.locator('.ms-orders').inner_text(), o.locator('.ms-orders').inner_text())
    if OUT:
        o.locator('.ms-orders').scroll_into_view_if_needed()
        o.screenshot(path=f'{OUT}/bag-owner.png')
    o.goto(f'{B}/mysite?lang=en', wait_until='domcontentloaded')
    o.wait_for_selector('.ms-pv .sv-hero', timeout=8000)
    o.wait_for_timeout(400)
    o.get_by_role('button', name='Visits and messages').click()
    o.wait_for_selector('.ms-orders', timeout=8000)
    o.wait_for_timeout(300)
    en = o.locator('.ms-orders').inner_text()
    check('and in English', '2 orders came to your WhatsApp from your site' in en and 'Services & prices' in en, en)
    o.close()
    ctx.close()
    br.close()

check('no JS errors', not errs, errs[:5])
print('\n' + ('ALL OK' if not fails else f'{len(fails)} FAILED: ' + '; '.join(fails)))
sys.exit(1 if fails else 0)
