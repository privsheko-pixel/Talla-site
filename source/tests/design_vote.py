"""Shortlisting designs and asking someone to pick, on the local server (node source/dev.mjs 8790).
Checks: hearts on the create page keep up to four favourites for the occasion, the favourites filter, the "ask
someone" panel and its WhatsApp message and link; the /i?vote= page shows those designs with the host's names and no
date, won't send before a pick, sends the pick (and a note) with a link back; that link reopens the host's own draft on
the picked design without making a second draft and never changes a live invitation; a broken link, the English and
the Gulf wording, and no sideways scrolling on a phone.
python3 source/tests/design_vote.py [shots_dir]"""
import json
import re
import sys
from urllib.parse import urlparse, parse_qs, unquote
from playwright.sync_api import sync_playwright

B = 'http://127.0.0.1:8790'
KEY = 'talla.invites.v1'
OUT = sys.argv[1] if len(sys.argv) > 1 else ''
fails = []


def check(ok, what):
    print(('ok   ' if ok else 'FAIL ') + what, flush=True)
    if not ok:
        fails.append(what)


def wa_text(href):
    q = parse_qs(urlparse(href).query)
    return q.get('text', [''])[0]


def link_in(text):
    m = re.search(r'https?://\S+', text)
    return m.group(0) if m else ''


with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, locale='ar-EG', timezone_id='Africa/Cairo')
    page = ctx.new_page()
    errs = []
    page.on('pageerror', lambda e: errs.append(str(e)))

    # ---- the create page, design step, with names
    page.goto(B + '/create?occ=katb&n1=' + 'نور' + '&n2=' + 'عمر', wait_until='networkidle')
    page.locator('.cr-nav .btn--gold').click()
    page.wait_for_selector('.cr-designs .cr-dwrap')
    check(page.locator('.cr-favhint').count() == 1, 'hint about the hearts shows before any favourite')
    check(page.locator('.cr-ask').count() == 0, 'no ask panel without favourites')
    favs = page.locator('.cr-fav')
    n_designs = favs.count()
    check(n_designs >= 6, f'every design has a heart ({n_designs})')
    favs.nth(0).click()
    check(page.locator('.cr-ask').count() == 1, 'the ask panel appears with one favourite')
    check(page.locator('.cr-ask a[href^="https://wa.me"]').count() == 0, 'one favourite is not enough to ask')
    check('ضيفوا تصميم كمان' in page.locator('.cr-ask').inner_text(), 'it asks for one more design')
    for i in (1, 2, 3):
        favs.nth(i).click()
    check(page.locator('.cr-fav.on').count() == 4, 'four favourites')
    favs.nth(4).click()
    page.wait_for_timeout(200)
    check(page.locator('.cr-fav.on').count() == 4, 'a fifth heart is refused')
    check('المفضّلة مليانة' in (page.locator('.toast').inner_text() if page.locator('.toast').count() else ''), 'with a toast saying favourites are full')
    chip = page.locator('.cr-favchip')
    check(chip.count() == 1 and '4' in chip.inner_text(), 'favourites chip with the count')
    chip.click()
    check(page.locator('.cr-designs .cr-dwrap').count() == 4, 'the favourites filter shows only them')
    page.locator('.cr-styles .chip').first.click()
    check(page.locator('.cr-designs .cr-dwrap').count() == n_designs, 'a style chip shows every design again')
    fav_ids = page.evaluate(f"(JSON.parse(localStorage.getItem('{KEY}'))||[])[0].fav")
    draft_id = page.evaluate(f"(JSON.parse(localStorage.getItem('{KEY}'))||[])[0].id")
    check(isinstance(fav_ids, list) and len(fav_ids) == 4, f'favourites kept with the draft {fav_ids}')
    # remove one from the panel and add it back
    page.locator('.cr-ask__t').first.click()
    check(page.locator('.cr-fav.on').count() == 3, 'a thumbnail in the panel removes it')
    favs.nth(0).click()
    page.locator('.cr-ask input').fill('نور')
    href = page.locator('.cr-ask a[href^="https://wa.me"]').get_attribute('href')
    msg = wa_text(href)
    check('محتاجين رأيك' in msg and 'لدعوة كتب كتاب نور وعمر' in msg, 'Egyptian message names the katb and the couple')
    vote = link_in(msg)
    q = parse_qs(urlparse(vote).query)
    check(urlparse(vote).path == '/i' and len(q.get('vote', [''])[0].split('.')) == 4, 'the link carries the four designs')
    check(q.get('occ') == ['katb'] and q.get('n1') == ['نور'] and q.get('n2') == ['عمر'] and q.get('from') == ['نور'], 'and the occasion, names and sender')
    check(q.get('k') == [draft_id] and q.get('src') == ['vote'], 'and the draft id and the source')
    check('date' not in q and 'venue' not in q, 'no date or place in the link')
    if OUT:
        page.locator('.cr-ask').scroll_into_view_if_needed()
        page.screenshot(path=f'{OUT}/vote-create.png')

    # ---- the vote page
    page.goto(vote.replace('https://talla-ochre.vercel.app', B).replace('http://localhost:8790', B), wait_until='networkidle')
    page.wait_for_selector('.vt-card')
    check(page.locator('.vt-card').count() == 4, 'four designs to pick from')
    check(page.locator('.vt-h').inner_text().strip() == 'أنهي تصميم أحلى؟', 'Egyptian question')
    check('سؤال من نور' in page.locator('.vt-kicker').inner_text(), 'says who is asking')
    check('لدعوة كتب كتاب نور وعمر' in page.locator('.vt-for').inner_text(), 'and for which invitation')
    names = page.locator('.vt-card .inv__name').all_inner_texts()
    check(names.count('نور') == 4 and names.count('عمر') == 4, 'every design carries the names')
    check(page.locator('.vt-card .inv__date, .vt-card .inv__big, .vt-card .inv__venue').count() == 0, 'no date or place on them')
    check(page.locator('a.vt-send').count() == 0, 'no WhatsApp link before a pick')
    page.locator('button.vt-send').click(force=True)
    check('اختار تصميم الأول' in page.locator('.vt-hint').inner_text(), 'asks to pick first')
    sw = page.evaluate('document.scrollingElement.scrollWidth')
    check(sw <= 390, f'no sideways scrolling on a phone ({sw})')
    if OUT:
        page.screenshot(path=f'{OUT}/vote-page.png', full_page=True)
    page.locator('.vt-card').nth(1).click()
    check(page.locator('.vt-card.on').count() == 1 and page.locator('.vt-tick').count() == 1, 'the pick is marked')
    page.locator('.vt-note input').fill('ده أشيك واحد')
    href = page.locator('a.vt-send').get_attribute('href')
    msg = wa_text(href)
    picked = fav_ids[1] if len(fav_ids) > 1 else ''
    names_ar = page.evaluate("[...document.querySelectorAll('.vt-card__name')].map(e => e.textContent)")
    check(f'اخترت «{names_ar[1]}» لدعوة كتب كتاب نور وعمر' in msg, 'the reply names the picked design and the invitation')
    check('«ده أشيك واحد»' in msg, 'with the note')
    back = link_in(msg)
    bq = parse_qs(urlparse(back).query)
    check(urlparse(back).path == '/create' and bq.get('id') == [draft_id] and bq.get('occ') == ['katb'], 'the reply links back to the draft')
    picked = bq.get('design', [''])[0]
    check(picked in fav_ids, f'with the picked design {picked}')
    if OUT:
        page.screenshot(path=f'{OUT}/vote-picked.png')
    opens = page.locator('.vt-open').first.get_attribute('href')
    check(opens.startswith('/i?demo=') and 'occ=katb' in opens, 'each design opens in full as a sample')

    # ---- back on the host's phone: the draft opens on the picked design
    page.goto(back.replace('https://talla-ochre.vercel.app', B).replace('http://localhost:8790', B), wait_until='networkidle')
    page.wait_for_selector('.cr-designs')
    on = page.locator('.cr-design.on')
    all_inv = page.evaluate(f"JSON.parse(localStorage.getItem('{KEY}'))")
    check(len(all_inv) == 1 and all_inv[0]['id'] == draft_id and all_inv[0]['design'] == picked, 'the same draft now has the picked design')
    check(on.count() == 1 and page.locator('.cr-steps [aria-current="step"]').count() == 1 and 'التصميم' in page.locator('.cr-steps [aria-current="step"]').text_content(), 'and opens on the design step')

    # ---- a live invitation is never changed by such a link
    live = dict(all_inv[0], id='livetest1', status='live', design='velvet', sid='abcd1234', key='k')
    page.evaluate(f"localStorage.setItem('{KEY}', JSON.stringify([{json.dumps(live)}]))")
    page.goto(B + '/create?id=livetest1&design=' + picked + '&occ=katb', wait_until='networkidle')
    after = page.evaluate(f"JSON.parse(localStorage.getItem('{KEY}'))[0].design")
    check(after == 'velvet', 'a live invitation keeps its design')
    pend = dict(all_inv[0], id='pendtest1', status='pending', design='velvet', sid='abcd5678', key='k')
    page.evaluate(f"localStorage.setItem('{KEY}', JSON.stringify([{json.dumps(pend)}]))")
    page.goto(B + '/create?id=pendtest1&design=' + picked + '&occ=katb', wait_until='networkidle')
    after = page.evaluate(f"JSON.parse(localStorage.getItem('{KEY}'))[0].design")
    check(after == 'velvet', 'one waiting for its payment check keeps its design too')

    # ---- a broken link, English and Gulf wording
    page.goto(B + '/i?vote=nope.missing&occ=katb', wait_until='networkidle')
    check(page.locator('.vt-empty').count() == 1 and page.locator('.vt-card').count() == 0, 'a broken link explains itself')
    page.goto(B + '/i?vote=sidr.najdmod&occ=bday&n1=Malak&lang=en&from=Sara', wait_until='networkidle')
    check(page.locator('.vt-h').inner_text().strip() == 'Which design is nicer?' and page.locator('html').get_attribute('lang') in ('ar', 'en'), 'English question')
    check(page.locator('.vt').get_attribute('dir') == 'ltr' and "For Malak's birthday invitation" in page.locator('.vt-for').inner_text(), 'English page reads left to right with the title')
    page.locator('.vt-card').first.click()
    msg = wa_text(page.locator('a.vt-send').get_attribute('href'))
    check(msg.startswith('I picked “Sidr Honey” for Malak\'s birthday invitation'), 'English reply')
    page.goto(B + '/i?vote=sidr.malbas&occ=sebou&n1=' + 'يونس' + '&d=g', wait_until='networkidle')
    check(page.locator('.vt-h').inner_text().strip() == 'أي تصميم أحلى؟' and 'نبي رأيك' in page.locator('.vt-kicker').inner_text(), 'Gulf wording')
    page.goto(B + '/i?vote=sidr.malbas.najdmod&occ=gather&n1=' + 'لمّة العيلة', wait_until='networkidle')
    check('لدعوة لمّة العيلة' in page.locator('.vt-for').inner_text(), 'a gathering goes by its own name')
    sw = page.evaluate('document.scrollingElement.scrollWidth')
    check(sw <= 390, f'three designs fit a phone ({sw})')

    # ---- the create page in English
    ctx2 = b.new_context(viewport={'width': 390, 'height': 844}, locale='en-US', timezone_id='Asia/Dubai')
    p2 = ctx2.new_page()
    p2.on('pageerror', lambda e: errs.append(str(e)))
    p2.goto(B + '/create?occ=bday&n1=Malak&lang=en', wait_until='networkidle')
    p2.locator('.cr-nav .btn--gold').click()
    p2.wait_for_selector('.cr-fav')
    p2.locator('.cr-fav').nth(0).click()
    p2.locator('.cr-fav').nth(1).click()
    txt = p2.locator('.cr-ask').inner_text()
    check('Ask someone before you choose' in txt and 'Send on WhatsApp' in txt, 'the panel is in English')
    msg = wa_text(p2.locator('.cr-ask a[href^="https://wa.me"]').get_attribute('href'))
    check(msg.startswith("Hi 🤍\nWe'd love your opinion") and 'lang=en' in msg, 'English message and an English page for them')
    check(not re.search('[؀-ۿ]', p2.locator('.cr-favchip').inner_text()), 'the favourites chip is in English')
    check(not errs, f'no page errors {errs}')
    b.close()

print('\n' + ('ALL OK' if not fails else f'{len(fails)} FAILED: ' + '; '.join(fails)))
sys.exit(1 if fails else 0)
