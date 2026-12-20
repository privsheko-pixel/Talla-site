/* Keepsakes after the day: everything the guests left in the album, to keep for good.
   - One ZIP with every photo and voice message (named by who sent them, in the order they came) and a text file
     with all the wishes. Built in the browser, stored without compression (photos and voice notes are already
     compressed), in parts of up to PART items so a phone never holds hundreds of megabytes at once.
   - A guestbook to print or save as a PDF: a cover in the invitation's own design, every wish with its writer's name,
     and the guests' photos, on A4 pages, in Egyptian, Gulf or English wording.
   Album photos and voice messages are kept on the server for 400 days from their upload, so this is how a host keeps them. */
import React, { useEffect, useMemo, useState } from 'react';
import { Icon } from './components.jsx';
import { designById, arNum, fmtDate } from './designs.js';
import { t, EN } from './i18n.js';
import { drawCard, fontsReady, isGulfDesign } from './storykit.jsx';

export const PART = 150;              // photos and voice notes in one ZIP
export const BOOK_PHOTOS = 120;       // photos in the printed book; the rest are in the ZIP

/* ---------- a small ZIP writer (stored entries, UTF-8 names) ---------- */
const CRC = (() => {
  const tb = new Uint32Array(256);
  for (let n = 0; n < 256; n++) { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xEDB88320 ^ (c >>> 1) : c >>> 1; tb[n] = c >>> 0; }
  return tb;
})();
export function crc32(buf) {
  let c = 0xFFFFFFFF;
  for (let i = 0; i < buf.length; i++) c = CRC[(c ^ buf[i]) & 0xFF] ^ (c >>> 8);
  return (c ^ 0xFFFFFFFF) >>> 0;
}
export function zipBlob(files, when = new Date()) {
  const enc = new TextEncoder();
  const tm = ((when.getHours() << 11) | (when.getMinutes() << 5) | (when.getSeconds() >> 1)) & 0xFFFF;
  const dt = (((Math.max(1980, when.getFullYear()) - 1980) << 9) | ((when.getMonth() + 1) << 5) | when.getDate()) & 0xFFFF;
  const out = [];
  const dir = [];
  let at = 0;
  for (const f of files) {
    const name = enc.encode(f.name);
    const data = f.data;
    const crc = crc32(data);
    const lh = new DataView(new ArrayBuffer(30));
    lh.setUint32(0, 0x04034b50, true); lh.setUint16(4, 20, true); lh.setUint16(6, 0x0800, true); lh.setUint16(8, 0, true);
    lh.setUint16(10, tm, true); lh.setUint16(12, dt, true); lh.setUint32(14, crc, true); lh.setUint32(18, data.length, true);
    lh.setUint32(22, data.length, true); lh.setUint16(26, name.length, true); lh.setUint16(28, 0, true);
    out.push(new Uint8Array(lh.buffer), name, data);
    const ch = new DataView(new ArrayBuffer(46));
    ch.setUint32(0, 0x02014b50, true); ch.setUint16(4, 20, true); ch.setUint16(6, 20, true); ch.setUint16(8, 0x0800, true); ch.setUint16(10, 0, true);
    ch.setUint16(12, tm, true); ch.setUint16(14, dt, true); ch.setUint32(16, crc, true); ch.setUint32(20, data.length, true);
    ch.setUint32(24, data.length, true); ch.setUint16(28, name.length, true); ch.setUint32(42, at, true);
    dir.push(new Uint8Array(ch.buffer), name);
    at += 30 + name.length + data.length;
  }
  const size = dir.reduce((n, a) => n + a.length, 0);
  const end = new DataView(new ArrayBuffer(22));
  end.setUint32(0, 0x06054b50, true); end.setUint16(8, files.length, true); end.setUint16(10, files.length, true);
  end.setUint32(12, size, true); end.setUint32(16, at, true);
  return new Blob([...out, ...dir, new Uint8Array(end.buffer)], { type: 'application/zip' });
}

/* ---------- what is in the album ---------- */
const EXT = { 'image/jpeg': 'jpg', 'image/png': 'png', 'image/webp': 'webp', 'audio/webm': 'webm', 'audio/mp4': 'm4a', 'audio/x-m4a': 'm4a', 'audio/aac': 'm4a', 'audio/mpeg': 'mp3', 'audio/ogg': 'ogg' };
const extOf = (type, kind) => EXT[String(type || '').split(';')[0].trim()] || (kind === 'p' ? 'jpg' : 'webm');
export const cleanName = (s, fallback) => (String(s || '').replace(/[\u0000-\u001f\u007f/\\:*?"<>|]+/g, ' ').replace(/\s+/g, ' ').trim().slice(0, 40) || fallback);
const pad3 = (n) => String(n).padStart(3, '0');
// Arabic counted nouns: one, two, three to ten, eleven and up
export const arCount = (n, [one, two, few, many]) => (n === 1 ? one : n === 2 ? two : `${arNum(n)} ${n <= 10 ? few : many}`);
const PHOTOS = ['صورة', 'صورتين', 'صور', 'صورة'];
const VOICES = ['رسالة صوتية', 'رسالتين صوتيين', 'رسايل صوتية', 'رسالة صوتية'];
const WISHES = ['تهنئة', 'تهنئتين', 'تهاني', 'تهنئة'];
const PAGES = ['صفحة A4', 'صفحتين A4', 'صفحات A4', 'صفحة A4'];
const plural = (n, one, many) => `${n} ${n === 1 ? one : many}`;
export const byTime = (items) => [...items].sort((a, b) => (a.at || 0) - (b.at || 0));
export const mediaUrl = (mid) => `/api/t?a=m&mid=${encodeURIComponent(mid)}`;
export const KEEP_DAYS = 400;         // how long the server keeps a photo or voice note after its upload
const alive = (x, now = Date.now()) => x.k === 'w' || !x.at || now - x.at < KEEP_DAYS * 864e5;
const stamp = (ms, en) => { try { return new Date(ms).toLocaleString(en ? 'en-GB' : 'ar-EG', { dateStyle: 'medium', timeStyle: 'short' }); } catch (e) { return ''; } };

export function wishesText(items, title, en) {
  const ws = byTime(items.filter((x) => x.k === 'w'));
  const head = `${title}\n${en ? 'Wishes from your guests' : 'تهاني ضيوفكم'} (${ws.length})\n\n`;
  return '\uFEFF' + head + ws.map((w) => `${w.by || ''} · ${stamp(w.at, en)}\n${w.text || ''}\n`).join('\n');
}

/* the ZIP for one part: [from, to) of the photos and voice notes in time order; the wishes ride in the first part */
export async function buildZip({ media, wishes, from, to, title, onStep }) {
  const enc = new TextEncoder();
  const files = [];
  let missing = 0;
  // numbered by kind across all the parts, so part two's photos carry on from part one's
  const seen = { p: 0, v: 0 };
  media.slice(0, from).forEach((x) => { seen[x.k] += 1; });
  const slice = media.slice(from, to);
  for (let i = 0; i < slice.length; i++) {
    const x = slice[i];
    seen[x.k] += 1;
    onStep && onStep(i + 1, slice.length);
    let r = null;
    try { r = await fetch(mediaUrl(x.mid)); } catch (e) { r = null; }
    if (!r || !r.ok) { missing++; continue; }
    const data = new Uint8Array(await r.arrayBuffer());
    const folder = x.k === 'p' ? t('الصور', 'Photos') : t('الرسايل الصوتية', 'Voice messages');
    files.push({ name: `${folder}/${pad3(seen[x.k])} - ${cleanName(x.by, t('ضيف', 'Guest'))}.${extOf(r.headers.get('content-type'), x.k)}`, data });
  }
  if (from === 0 && wishes.length) files.push({ name: t('التهاني.txt', 'Wishes.txt'), data: enc.encode(wishesText(wishes, title, EN)) });
  return { blob: zipBlob(files), count: files.length, missing };
}

function save(blob, name) {
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = name;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(a.href), 60000);
}

/* ---------- the album tab's panel ---------- */
export function KeepPanel({ inv, items, title, show, onBook }) {
  const media = useMemo(() => byTime(items.filter((x) => (x.k === 'p' || x.k === 'v') && alive(x))), [items]);
  const wishes = useMemo(() => items.filter((x) => x.k === 'w'), [items]);
  const photos = media.filter((x) => x.k === 'p').length;
  const voices = media.length - photos;
  const parts = Math.max(1, Math.ceil(media.length / PART));
  const [busy, setBusy] = useState('');
  const [done, setDone] = useState(() => new Set());
  if (!items.length) return null;
  const counts = [
    photos ? t(arCount(photos, PHOTOS), plural(photos, 'photo', 'photos')) : '',
    voices ? t(arCount(voices, VOICES), plural(voices, 'voice message', 'voice messages')) : '',
    wishes.length ? t(arCount(wishes.length, WISHES), plural(wishes.length, 'wish', 'wishes')) : ''
  ].filter(Boolean).join(t('، ', ', '));
  const get = async (k) => {
    if (busy) return;
    const from = k * PART;
    try {
      const r = await buildZip({ media, wishes, from, to: from + PART, title, onStep: (i, n) => setBusy(t(`بنجهّز ${arNum(i)} من ${arNum(n)}…`, `Preparing ${i} of ${n}…`)) });
      setBusy('');
      if (!r.count) { show(t('مقدرناش نلاقي الحاجات دي عندنا. ممكن تكون مدتها خلصت.', 'We couldn\'t find these any more. They may have expired.')); return; }
      save(r.blob, `talla-${inv.sid || 'album'}${parts > 1 ? '-' + (k + 1) : ''}.zip`);
      setDone((s) => new Set(s).add(k));
      const gone = r.missing === 2 ? 'من غير حاجتين قدام مدتهم خلصت' : `من غير ${arCount(r.missing, ['حاجة قديمة', '', 'حاجات قديمة', 'حاجة قديمة'])} مدتها خلصت`;
      show(r.missing ? t(`اتنزّل الملف، ${gone}.`, `Downloaded, except ${plural(r.missing, 'older item that has', 'older items that have')} expired.`) : t('اتنزّل الملف. افتحه وهتلاقي كل حاجة جواه.', 'Downloaded. Open the file to find everything inside.'));
    } catch (e) {
      setBusy('');
      show(t('مقدرناش نجهّز الملف. جرّب تاني.', 'We couldn\'t prepare the file. Try again.'));
    }
  };
  return (
    <div className="panel kp" id="keep">
      <h3 className="kp-h"><Icon n="heart" size={18} />احتفظوا بذكريات اليوم</h3>
      <p className="kp-n">{counts}</p>
      <p className="dim kp-d">نزّلوا كل الصور والرسايل الصوتية والتهاني اللي ضيوفكم سابوها في ملف واحد، واطبعوا كتاب التهاني للذكرى.</p>
      <div className="chips kp-acts">
        {parts === 1 ? (
          <button type="button" className="btn btn--gold btn--sm" disabled={!!busy} onClick={() => get(0)}><Icon n="download" size={16} />{busy || 'نزّل كل حاجة (ZIP)'}</button>
        ) : Array.from({ length: parts }, (_, k) => (
          <button key={k} type="button" className={'btn btn--sm ' + (done.has(k) ? 'btn--ghost' : 'btn--gold')} disabled={!!busy} onClick={() => get(k)}><Icon n={done.has(k) ? 'check' : 'download'} size={16} />{t(`الجزء ${arNum(k + 1)} من ${arNum(parts)}`, `Part ${k + 1} of ${parts}`)}</button>
        ))}
        {wishes.length + photos > 0 && <button type="button" className="btn btn--ghost btn--sm" onClick={onBook}><Icon n="print" size={16} />كتاب التهاني للطباعة</button>}
      </div>
      {parts > 1 && busy && <p className="kp-busy" role="status">{busy}</p>}
      {parts > 1 && <p className="dim kp-hint">{t(`الصور كتير، فقسمناها ${arNum(parts)} ملفات. نزّلهم واحد ورا التاني، والتهاني جوه أول ملف.`, `There are a lot of photos, so they come in ${parts} files. Download them one after the other; the wishes are in the first.`)}</p>}
      <p className="dim kp-hint"><Icon n="clock" size={14} />الصور والرسايل الصوتية بتفضل محفوظة هنا سنة وشهر تقريبًا من يوم ما اترفعت، فنزّلوها عندكم عشان تفضل معاكم على طول.</p>
    </div>
  );
}

/* ---------- the guestbook to print ---------- */
const BOOK = {
  eg: { h: 'كتاب التهاني', wishes: 'التهاني', photos: 'صور ضيوفنا', from: 'من', made: 'اتعملت بحب على طلّة', voices: (n) => `و${arCount(n, VOICES)} في ملف الذكريات.` },
  gulf: { h: 'كتاب التهاني', wishes: 'التهاني', photos: 'صور ضيوفنا', from: 'من', made: 'صُممت بحب على طلّة', voices: (n) => `و${arCount(n, VOICES)} في ملف الذكريات.` },
  en: { h: 'Guestbook', wishes: 'Wishes', photos: 'Our guests\' photos', from: 'From', made: 'Made with love on Talla', voices: (n) => `And ${n} voice message${n === 1 ? '' : 's'}, kept in the memories file.` }
};
export const bookWords = (inv, lang) => (lang === 'en' ? BOOK.en : isGulfDesign(designById(inv.design)) ? BOOK.gulf : BOOK.eg);

export async function bookCover(inv, lang) {
  const d = designById(inv.design);
  const cv = document.createElement('canvas');
  cv.width = 900; cv.height = 1600;
  await fontsReady();
  const g = cv.getContext('2d');
  const en = lang === 'en';
  await drawCard(g, d, { occ: inv.occ, n1: inv.n1, n2: inv.n2, date: inv.date, time: '', venue: '', lang: en ? 'en' : 'ar', font: inv.font, hideBride: inv.hideBride, line: (en ? inv.lineEn : inv.line) || '' }, 0, 0, 900, 1600, 0);
  return cv;
}

const el = (tag, cls, text) => { const n = document.createElement(tag); if (cls) n.className = cls; if (text != null) n.textContent = text; return n; };

/* builds the pages in the document and returns them, with a promise for when every picture is ready */
export async function bookPages(inv, items, o) {
  const words = bookWords(inv, o.lang);
  const en = o.lang === 'en';
  document.querySelectorAll('body>.kb-print').forEach((n) => n.remove());
  const root = el('div', 'kb-print');
  root.setAttribute('translate', 'no');
  root.setAttribute('aria-hidden', 'true');
  root.dir = en ? 'ltr' : 'rtl';
  root.lang = en ? 'en' : 'ar';
  const wishes = byTime(items.filter((x) => x.k === 'w'));
  const photos = o.photos ? byTime(items.filter((x) => x.k === 'p' && alive(x))).slice(0, BOOK_PHOTOS) : [];
  const voices = items.filter((x) => x.k === 'v' && alive(x)).length;
  // the cover: the invitation itself, the title and the day
  const cover = el('section', 'kb-cover');
  cover.appendChild(el('p', 'kb-kicker', o.title));
  cover.appendChild(el('h1', 'kb-title', words.h));
  const cimg = el('img', 'kb-card');
  cimg.alt = '';
  const cv = await bookCover(inv, o.lang);
  const blob = await new Promise((ok) => { try { cv.toBlob((b) => ok(b), 'image/jpeg', 0.9); } catch (e) { ok(null); } });
  const curl = blob ? URL.createObjectURL(blob) : '';
  cimg.src = curl;
  cover.appendChild(cimg);
  if (inv.date) cover.appendChild(el('p', 'kb-date', fmtDate(inv.date, en ? 'en' : 'ar')));
  root.appendChild(cover);
  // the wishes, two columns, each with its writer
  if (wishes.length) {
    const sec = el('section', 'kb-sec');
    sec.appendChild(el('h2', 'kb-h', words.wishes));
    const list = el('div', 'kb-wishes');
    for (const w of wishes) {
      const b = el('article', 'kb-wish');
      const p = el('p', 'kb-wish__t', w.text || '');
      p.dir = 'auto';
      b.appendChild(p);
      const by = el('b', 'kb-wish__by', w.by || '');
      by.dir = 'auto';
      b.appendChild(by);
      list.appendChild(b);
    }
    sec.appendChild(list);
    root.appendChild(sec);
  }
  // the guests' photos, twelve to a page
  const imgs = [cimg];
  if (photos.length) {
    const sec = el('section', 'kb-sec kb-sec--ph');
    sec.appendChild(el('h2', 'kb-h', words.photos));
    const grid = el('div', 'kb-photos');
    for (const ph of photos) {
      const f = el('figure', 'kb-ph');
      const im = el('img');
      im.alt = '';
      im.src = mediaUrl(ph.mid);
      im.loading = 'eager';
      f.appendChild(im);
      const cap = el('figcaption', '', ph.by || '');
      cap.dir = 'auto';
      f.appendChild(cap);
      grid.appendChild(f);
      imgs.push(im);
    }
    sec.appendChild(grid);
    root.appendChild(sec);
  }
  const end = el('footer', 'kb-end');
  if (voices && o.photos) end.appendChild(el('p', '', words.voices(voices)));
  if (o.brand) end.appendChild(el('p', 'kb-made', words.made));
  if (end.childNodes.length) root.appendChild(end);
  document.body.appendChild(root);
  const ready = Promise.race([
    Promise.all(imgs.map((im) => (im.complete && im.naturalWidth ? Promise.resolve() : new Promise((ok) => { im.onload = ok; im.onerror = () => { const f = im.closest('figure'); if (f) f.remove(); ok(); }; })))),
    new Promise((ok) => setTimeout(ok, 15000))
  ]);
  return { root, ready, cleanup: () => { root.remove(); if (curl) URL.revokeObjectURL(curl); } };
}

export function KeepBook({ inv, items, title, titleEn, show }) {
  const langs = inv.lang === 'both' ? [['ar', 'عربي'], ['en', 'English']] : null;
  const [lang, setLang] = useState(inv.lang === 'en' ? 'en' : 'ar');
  const [withPhotos, setWithPhotos] = useState(true);
  const [brand, setBrand] = useState(true);
  const [img, setImg] = useState('');
  const [busy, setBusy] = useState(false);
  const wishes = items.filter((x) => x.k === 'w').length;
  const photos = items.filter((x) => x.k === 'p' && alive(x)).length;
  const inBook = withPhotos ? Math.min(photos, BOOK_PHOTOS) : 0;
  // a rough page count: the cover, about eight wishes a page, twelve photos a page
  const pages = 1 + Math.ceil(wishes / 8) + Math.ceil(inBook / 12);
  useEffect(() => {
    let live = true;
    setImg('');
    bookCover(inv, lang).then((cv) => { if (live) setImg(cv.toDataURL('image/jpeg', 0.85)); }).catch(() => {});
    return () => { live = false; };
  }, [lang, inv.design, inv.n1, inv.n2, inv.date]);
  const print = async () => {
    if (busy) return;
    setBusy(true);
    try {
      const b = await bookPages(inv, items, { lang, photos: withPhotos, brand, title: lang === 'en' ? titleEn : title });
      await b.ready;
      setBusy(false);
      const done = () => { window.removeEventListener('afterprint', done); setTimeout(b.cleanup, 400); };
      window.addEventListener('afterprint', done);
      window.print();
    } catch (e) {
      setBusy(false);
      show(t('مقدرناش نجهّز الكتاب. جرّب تاني.', 'We couldn\'t prepare the book. Try again.'));
    }
  };
  const chips = (label, opts, val, set_) => (
    <div className="pk-row"><span className="pk-lbl">{label}</span><div className="chips" role="group" aria-label={label}>{opts.map(([k, l]) => <button key={k} type="button" className="chip" aria-pressed={val === k} onClick={() => set_(k)}>{l}</button>)}</div></div>
  );
  return (
    <div className="pic kb">
      <h3 style={{ margin: '0 0 4px', fontSize: 22 }}>كتاب التهاني</h3>
      <p className="dim" style={{ margin: '0 0 16px', fontSize: 14 }}>كل التهاني اللي ضيوفكم كتبوها، ومعاها صورهم، في كتاب صغير بتصميم دعوتكم. اطبعوه أو احفظوه PDF.</p>
      <div className="pk">
        <div className="pk-opts">
          {langs && chips('اللغة', langs, lang, setLang)}
          {photos > 0 && chips('الصور', [[true, 'معاها صور الضيوف'], [false, 'التهاني بس']], withPhotos, setWithPhotos)}
          <label className="pk-chk"><input type="checkbox" checked={brand} onChange={(e) => setBrand(e.target.checked)} />اسم طلّة صغير في الآخر</label>
          <p className="pc-count">{t([wishes ? arCount(wishes, WISHES) : '', inBook ? arCount(inBook, PHOTOS) : '', `حوالي ${arCount(pages, PAGES)}`].filter(Boolean).join('، '), [wishes ? plural(wishes, 'wish', 'wishes') : '', inBook ? plural(inBook, 'photo', 'photos') : '', `about ${plural(pages, 'A4 page', 'A4 pages')}`].filter(Boolean).join(', '))}</p>
          {withPhotos && photos > BOOK_PHOTOS && <p className="dim pic-hint">{t(`الكتاب فيه أول ${arNum(BOOK_PHOTOS)} صورة، وكل الصور في ملف الـZIP.`, `The book has the first ${BOOK_PHOTOS} photos; all of them are in the ZIP.`)}</p>}
          <p className="dim pic-hint">من نافذة الطباعة اختاروا «حفظ PDF» عشان يفضل معاكم على الموبايل، أو اطبعوه على ورق تقيل في أي مطبعة.</p>
          <div className="chips pk-acts">
            <button type="button" className="btn btn--gold btn--sm" disabled={busy || (!wishes && !inBook)} onClick={print}><Icon n="print" size={16} />{busy ? 'بنجهّز الكتاب…' : 'اطبعه أو احفظه PDF'}</button>
          </div>
        </div>
        <div className="pk-pv kb-pv">{img ? <img src={img} alt="غلاف الكتاب" /> : <span className="dim">بنجهّز الغلاف…</span>}</div>
      </div>
    </div>
  );
}
