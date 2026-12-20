"""Keepsakes after the day, on the local server (node source/dev.mjs 8790; start a fresh one for this test).
Checks: the album tab shows what the guests left with a ZIP of everything (photos and voice notes named by who sent them,
in order, plus a text file of the wishes) that opens cleanly and matches what was uploaded; an expired photo is skipped
and counted; a big album comes in parts whose numbering carries on; the guestbook prints a cover in the invitation's
design, every wish and the photos on A4 pages, in Egyptian, Gulf or English wording; the overview points to it after
the event; English pages; no sideways scroll on a phone.
python3 source/tests/keepsakes.py [screenshot dir]"""
import base64
import io
import json
import re
import sys
import tempfile
import urllib.request
import zipfile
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


def jpeg(color, size=(240, 320)):
    b = io.BytesIO()
    Image.new('RGB', size, color).save(b, 'JPEG', quality=80)
    return b.getvalue()


def live_invite(inv):
    st, r = api('submit', {'inv': inv, 'pay': {'method': 'instapay', 'payer': 'test', 'amount': 100, 'cur': 'EGP'}, 'proof': PNG})
    assert st == 200, r
    raw = json.loads(redis('GET', 't:inv:' + r['id']))
    raw['st'] = 'live'
    redis('SET', 't:inv:' + r['id'], json.dumps(raw))
    return r['id'], r['key']


# --- an Egyptian wedding that is over, with photos, a voice note and wishes from the guests
sid, key = live_invite({'occ': 'wedding', 'n1': 'سلمى', 'n2': 'آدم', 'design': 'alexrain', 'opener': 'seal', 'date': '2026-11-20', 'time': '20:00', 'venue': 'قاعة النيل', 'album': True, 'lang': 'ar'})
photos = [('خالتو منى', jpeg((200, 80, 90))), ('عمرو: الصاحب/الأنتيم', jpeg((60, 120, 200))), ('دينا', jpeg((90, 170, 90))), ('جيران الدور التالت', jpeg((120, 90, 60)))]
mids = []
for by, data in photos:
    st, r = api('media', {'id': sid, 'kind': 'p', 'by': by, 'mime': 'image/jpeg', 'data': base64.b64encode(data).decode()})
    mids.append(r.get('mid'))
check(all(mids), 'guests upload four photos')
voice = bytes(range(256)) * 8
st, r = api('media', {'id': sid, 'kind': 'v', 'by': 'تيتا فاطمة', 'mime': 'audio/webm', 'dur': 6, 'data': base64.b64encode(voice).decode()})
check(st == 200, 'a guest leaves a voice note')
wishes = [('كريم ومراته', 'ألف مبروك يا عرسان، ربنا يتمم بخير ❤️'), ('Sara', 'Congratulations! So happy for you both.'), ('هند', 'مبروك يا سلمى\nتستاهلي كل خير')]
for by, text in wishes:
    api('media', {'id': sid, 'kind': 'w', 'by': by, 'text': text})
st, h = api('host', q=f'&id={sid}&key={key}')
check(h.get('albumCount') == 8, 'the host sees 8 things in the album')
st, a = api('album', q=f'&id={sid}')
st, a_all = api('album', q=f'&id={sid}&all=1')
check(len(a.get('items', [])) == 8 and len(a_all.get('items', [])) == 8, 'album lists everything, with or without all=1')
# the last photo has run out its days on the server
redis('DEL', 't:m:' + mids[3])

# --- a big album straight into the store: 160 photos, to check the ZIP comes in parts
sid2, key2 = live_invite({'occ': 'sebou', 'n1': 'يونس', 'design': 'rutab', 'opener': 'door', 'date': '2026-11-25', 'time': '18:00', 'venue': 'البيت', 'album': True, 'lang': 'both'})
tiny = base64.b64encode(jpeg((230, 200, 120), (8, 8))).decode()
for i in range(160):
    mid = sid2 + 'k%07d' % i
    redis('SET', 't:m:' + mid, json.dumps({'mime': 'image/jpeg', 'd': tiny}))
    redis('HSET', 't:mm:' + sid2, mid, json.dumps({'k': 'p', 'by': 'ضيف %d' % (i + 1), 'at': 1764000000000 + i * 1000}))
    redis('LPUSH', 't:al:' + sid2, mid)
redis('HSET', 't:mm:' + sid2, sid2 + 'wish0001', json.dumps({'k': 'w', 'by': 'أم يونس', 'text': 'الحمد لله على السلامة', 'at': 1764000500000}))
redis('LPUSH', 't:al:' + sid2, sid2 + 'wish0001')
st, a2 = api('album', q=f'&id={sid2}')
st, a2all = api('album', q=f'&id={sid2}&all=1')
check(len(a2['items']) == 161 and len(a2all['items']) == 161, 'a 161-item album is listed whole')


def zip_of(dl, tmp, name):
    p = tmp + '/' + name
    dl.save_as(p)
    return zipfile.ZipFile(p)


with sync_playwright() as p, tempfile.TemporaryDirectory() as tmp:
    br = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    ctx = br.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ar-EG', accept_downloads=True)
    errs = []
    pg = ctx.new_page()
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(f'{B}/dashboard#k={sid}.{key}', wait_until='networkidle')
    pg.wait_for_timeout(1500)
    nudge = pg.locator('.kp-nudge')
    check(nudge.count() == 1 and 'ذكريات حلوة' in nudge.inner_text(), 'the overview points to the album after the event')
    if OUT and nudge.count():
        nudge.screenshot(path=OUT + '/keep-nudge.png')
    nudge.locator('button').click()
    pg.wait_for_timeout(800)
    panel = pg.locator('.kp')
    check(panel.count() == 1, 'the button opens the album tab with the keepsakes panel')
    txt = panel.inner_text() if panel.count() else ''
    check('٤ صور، رسالة صوتية، ٣ تهاني' in txt, 'counts: 4 photos, 1 voice message, 3 wishes')
    check('سنة وشهر' in txt, 'tells how long photos are kept')
    sw = pg.evaluate('() => document.documentElement.scrollWidth - window.innerWidth')
    check(sw <= 1, 'no sideways scroll on a phone')
    if OUT:
        panel.screenshot(path=OUT + '/keep-panel.png')
    # the ZIP
    with pg.expect_download() as dl:
        panel.locator('.btn--gold').first.click()
    z = zip_of(dl.value, tmp, 'a.zip')
    names = z.namelist()
    check(z.testzip() is None, 'the ZIP opens cleanly (every CRC right)')
    check(names[:3] == ['الصور/001 - خالتو منى.jpg', 'الصور/002 - عمرو الصاحب الأنتيم.jpg', 'الصور/003 - دينا.jpg'], 'photos named in order, by who sent them, slashes and colons cleaned: %s' % names[:3])
    check('الرسايل الصوتية/001 - تيتا فاطمة.webm' in names, 'the voice note is in its own folder as .webm')
    check(z.read('الصور/002 - عمرو الصاحب الأنتيم.jpg') == photos[1][1], 'photo bytes come back exactly as uploaded')
    check(z.read('الرسايل الصوتية/001 - تيتا فاطمة.webm') == voice, 'voice note bytes come back exactly')
    wtxt = z.read('التهاني.txt').decode('utf-8-sig')
    check(all(w in wtxt for _, w in wishes) and 'كريم ومراته' in wtxt and 'فرح سلمى وآدم' in wtxt, 'the wishes file has every wish, its writer and the title')
    check(all(i.flag_bits & 0x800 for i in z.infolist()), 'file names are flagged UTF-8')
    check(len(names) == 5 and not any(n.startswith('الصور/004') for n in names), 'the photo that expired on the server is left out')
    pg.wait_for_timeout(300)
    toast = pg.locator('.toast').inner_text() if pg.locator('.toast').count() else ''
    check('من غير حاجة قديمة مدتها خلصت' in toast, 'and the host is told one item is gone: ' + toast)
    # the guestbook
    pg.locator('.kp button', has_text='كتاب التهاني').click()
    pg.wait_for_timeout(1500)
    modal = pg.locator('.modal')
    check(modal.count() == 1 and pg.locator('.kb-pv img').count() == 1, 'the guestbook window opens with a cover preview')
    mtxt = modal.inner_text()
    check('٣ تهاني، ٤ صور، حوالي ٣ صفحات A4' in mtxt, 'it counts the wishes, the photos and the pages')
    if OUT:
        modal.screenshot(path=OUT + '/keep-book.png')
    pg.evaluate('() => { window.__printed = 0; window.print = () => { window.__printed += 1; }; }')
    modal.locator('.btn--gold').click()
    pg.wait_for_function('() => window.__printed > 0', timeout=20000)
    kb = pg.locator('body>.kb-print')
    check(kb.count() == 1, 'the book is laid out for printing')
    check(kb.locator('.kb-wish').count() == 3 and kb.locator('.kb-ph').count() == 3, 'three wishes, and the photo that expired drops out of the book')
    check(pg.evaluate("() => { const i = document.querySelector('.kb-card'); return !!i && i.naturalWidth === 900; }"), 'the cover is the invitation drawn at full size')
    check(kb.locator('.kb-made').inner_text() == 'اتعملت بحب على طلّة' and kb.get_attribute('dir') == 'rtl', 'Egyptian wording, right to left')
    check(kb.locator('.kb-title').inner_text() == 'كتاب التهاني' and 'فرح سلمى وآدم' in kb.locator('.kb-kicker').inner_text(), 'cover title and the occasion')
    pdf = pg.pdf(format='A4', print_background=True)
    pages = len(re.findall(rb'/Type\s*/Page[^s]', pdf))
    check(pages == 3, f'prints on 3 A4 pages: cover, wishes, photos ({pages})')
    if OUT:
        open(OUT + '/keep-book.pdf', 'wb').write(pdf)
    pg.close()

    # the big Gulf album: two parts, numbering carries on, the wishes ride in the first; English book
    pg = ctx.new_page()
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(f'{B}/dashboard#k={sid2}.{key2}', wait_until='networkidle')
    pg.wait_for_timeout(1200)
    pg.locator('.db-tabs button', has_text='الألبوم').click()
    pg.wait_for_timeout(1200)
    btns = pg.locator('.kp .kp-acts .btn--gold')
    check(btns.count() == 2 and 'الجزء ٢ من ٢' in btns.nth(1).inner_text(), 'a 160-photo album comes in two parts')
    with pg.expect_download() as dl:
        btns.nth(1).click()
    z3 = zip_of(dl.value, tmp, 'c.zip')
    n3 = z3.namelist()
    check(len(n3) == 10 and n3[0].startswith('الصور/151 - ') and n3[-1].startswith('الصور/160 - ') and not any(n.endswith('.txt') for n in n3), 'part two holds photos 151 to 160 and no wishes file')
    pg.wait_for_timeout(300)
    with pg.expect_download() as dl:
        pg.locator('.kp .kp-acts .btn--gold').first.click()
    z4 = zip_of(dl.value, tmp, 'd.zip')
    check(len(z4.namelist()) == 151 and 'التهاني.txt' in z4.namelist(), 'part one holds 150 photos and the wishes')
    pg.locator('.kp button', has_text='كتاب التهاني').click()
    pg.wait_for_timeout(1200)
    modal = pg.locator('.modal')
    check('١٢٠' in modal.inner_text(), 'the book keeps to the first 120 photos and says so')
    modal.locator('button.chip', has_text='English').click()
    pg.wait_for_timeout(800)
    pg.evaluate('() => { window.__printed = 0; window.print = () => { window.__printed += 1; }; }')
    modal.locator('.btn--gold').click()
    pg.wait_for_function('() => window.__printed > 0', timeout=30000)
    kb = pg.locator('body>.kb-print')
    check(kb.get_attribute('lang') == 'en' and kb.locator('.kb-title').inner_text() == 'Guestbook' and kb.locator('.kb-made').inner_text() == 'Made with love on Talla', 'English book for a two-language invitation')
    check(kb.locator('.kb-ph').count() == 120, '120 photos in the book')
    modal.locator('button.chip', has_text='عربي').click()
    pg.wait_for_timeout(600)
    pg.evaluate('() => { window.__printed = 0; }')
    modal.locator('button.chip', has_text='التهاني بس').click()
    modal.locator('.btn--gold').click()
    pg.wait_for_function('() => window.__printed > 0', timeout=20000)
    kb = pg.locator('body>.kb-print')
    check(kb.locator('.kb-made').inner_text() == 'صُممت بحب على طلّة' and kb.locator('.kb-ph').count() == 0, 'Gulf wording for a Gulf design, and a wishes-only book')
    pg.close()

    # English pages
    pg = ctx.new_page()
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(f'{B}/dashboard?lang=en#k={sid}.{key}', wait_until='networkidle')
    pg.wait_for_timeout(1200)
    check('Your guests left you lovely memories' in pg.locator('.kp-nudge').inner_text(), 'English nudge on the overview')
    pg.locator('.kp-nudge button').click()
    pg.wait_for_timeout(1000)
    et = pg.locator('.kp').inner_text()
    check('Keep the memories of the day' in et and '4 photos, 1 voice message, 3 wishes' in et and 'Download everything (ZIP)' in et, 'English panel')
    with pg.expect_download() as dl:
        pg.locator('.kp .btn--gold').first.click()
    z5 = zip_of(dl.value, tmp, 'e.zip')
    check('Wishes.txt' in z5.namelist() and any(n.startswith('Photos/002 - ') for n in z5.namelist()), 'English folder names in the ZIP')
    if OUT:
        pg.locator('.kp').screenshot(path=OUT + '/keep-panel-en.png')
    pg.close()
    check(not errs, 'no JS errors: %s' % errs[:3])
    br.close()

print('\n%d failed' % len(fails) if fails else '\nall passed')
sys.exit(1 if fails else 0)
