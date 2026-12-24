import React, { useEffect, useRef, useState } from 'react';
import { Icon, copyText } from './components.jsx';

// Website looks. Each one sets colours and a font for the whole site.
export const SITE_THEMES = [
  { id: 'warm', ar: 'دافي', bg: '#FFFBF5', card: '#FFFFFF', ink: '#2B1A0E', soft: '#7A6A58', acc: '#C2185B', line: '#EFE6DA', hero: 'linear-gradient(160deg,#FFE3D3,#FFF6EC)', font: 'var(--ui)' },
  { id: 'bold', ar: 'جريء', bg: '#121018', card: '#1C1925', ink: '#FFF4E6', soft: '#B9B1C9', acc: '#FFC53D', line: '#2A2636', hero: 'linear-gradient(160deg,#2B1D4A,#121018)', font: 'var(--ui)' },
  { id: 'calm', ar: 'هادي', bg: '#F3F6F4', card: '#FFFFFF', ink: '#1F2A26', soft: '#5E6B66', acc: '#2E7D64', line: '#E2E9E5', hero: 'linear-gradient(160deg,#DCEBE4,#F3F6F4)', font: 'var(--serif)' },
  { id: 'rose', ar: 'وردي', bg: '#FFF5F7', card: '#FFFFFF', ink: '#4A2232', soft: '#8A6070', acc: '#D6457A', line: '#F5DDE5', hero: 'linear-gradient(160deg,#FFD6E2,#FFF5F7)', font: 'var(--ui)' },
  { id: 'gulf', ar: 'خليجي', bg: '#F7F0E4', card: '#FFFBF4', ink: '#3A2416', soft: '#7A5E48', acc: '#8A2A2A', line: '#E8DAC4', hero: 'linear-gradient(160deg,#E9D6B6,#F7F0E4)', font: 'var(--serif)' },
  { id: 'mono', ar: 'أبيض وأسود', bg: '#FFFFFF', card: '#F6F6F6', ink: '#111111', soft: '#666666', acc: '#111111', line: '#E6E6E6', hero: 'linear-gradient(160deg,#EDEDED,#FFFFFF)', font: 'var(--ui)' }
];
export const themeOf = (id) => SITE_THEMES.find((t) => t.id === id) || SITE_THEMES[0];

export const LINKS = [['instagram', 'إنستجرام', 'Instagram'], ['tiktok', 'تيك توك', 'TikTok'], ['facebook', 'فيسبوك', 'Facebook'], ['snapchat', 'سناب شات', 'Snapchat'], ['x', 'إكس', 'X'], ['youtube', 'يوتيوب', 'YouTube'], ['website', 'موقع', 'Website']];

const L = {
  ar: { wa: 'كلّمني واتساب', photos: 'الصور', videos: 'الفيديوهات', about: 'عنّي', aboutBiz: 'عن الشغل', services: 'الخدمات والأسعار', visit: 'المواعيد والعنوان', map: 'افتح الخريطة', ask: 'ابعت استفسار', name: 'اسمك', phone: 'رقمك', msg: 'رسالتك', send: 'ابعت', sent: 'وصلت رسالتك، هنرد عليك قريب.', made: 'اعمل موقعك على طلّة', watch: 'شوف الفيديو',
    save: 'احفظ رقمي', saveBiz: 'احفظ رقمنا', share: 'شارك', copied: 'اتنسخ اللينك، الزقه لأي حد.', saved: 'افتح الملف اللي نزل، والرقم هيتحفظ في جهات الاتصال.', inApp: 'لو الرقم ماتحفظش، افتح الصفحة في المتصفح (من ⋯) ودوس تاني.', soon: 'الزرارين دول بيشتغلوا للزوار بعد ما الموقع يتنشر.',
    add: 'ضيف', less: 'شيل واحد', more: 'زوّد واحد', bag: 'طلبك', total: 'الإجمالي', noTotal: 'الإجمالي بيتأكد معاك على واتساب.', bagName: 'اسمك (اختياري)', bagNote: 'ملاحظات: العنوان، الميعاد، أو أي تفاصيل (اختياري)',
    sendBag: 'ابعت الطلب على واتساب', send1: 'ابعت', clear: 'امسح الطلب', bagSent: 'اتفتح الواتساب برسالة طلبك. دوس «إرسال» من هناك.', sentDone: 'اتبعت؟ امسح الطلب',
    bagSoon: 'ده شكل الطلب اللي هيوصلك على واتساب. الزرار بيبعته للزوار بعد ما الموقع يتنشر.',
    items: (n) => (n === 1 ? 'حاجة واحدة' : n === 2 ? 'حاجتين' : n <= 10 ? `${n.toLocaleString('ar-EG')} حاجات` : `${n.toLocaleString('ar-EG')} حاجة`),
    head: 'أهلًا، ده طلبي من موقعكم:', tLine: 'الإجمالي: ', nLine: 'الاسم: ', mLine: 'ملاحظات: ' },
  en: { wa: 'Chat on WhatsApp', photos: 'Photos', videos: 'Videos', about: 'About me', aboutBiz: 'About us', services: 'Services & prices', visit: 'Hours & address', map: 'Open map', ask: 'Send an enquiry', name: 'Your name', phone: 'Your number', msg: 'Your message', send: 'Send', sent: 'Your message was sent. We will reply soon.', made: 'Make your own site on Talla', watch: 'Watch video',
    save: 'Save contact', saveBiz: 'Save contact', share: 'Share', copied: 'Link copied. Paste it to anyone.', saved: 'Open the file that downloaded and the contact is saved.', inApp: "If it didn't save, open this page in your browser (from the ⋯ menu) and tap again.", soon: 'These two buttons work for visitors once the site is live.',
    add: 'Add', less: 'One less', more: 'One more', bag: 'Your order', total: 'Total', noTotal: 'The final price is confirmed on WhatsApp.', bagName: 'Your name (optional)', bagNote: 'Notes: address, date or any details (optional)',
    sendBag: 'Send the order on WhatsApp', send1: 'Send', clear: 'Clear the order', bagSent: 'WhatsApp is open with your order. Tap send there.', sentDone: 'Sent? Clear the order',
    bagSoon: 'This is how the order will reach you on WhatsApp. The button sends it for visitors once the site is live.',
    items: (n) => (n === 1 ? '1 item' : `${n} items`),
    head: 'Hi, here is my order from your website:', tLine: 'Total: ', nLine: 'Name: ', mLine: 'Notes: ' }
};

export const waNum = (p) => { let d = String(p || '').replace(/\D/g, ''); if (d.startsWith('00')) d = d.slice(2); if (/^01\d{9}$/.test(d)) d = '2' + d; return d; };

export function embedOf(url) {
  let m;
  if ((m = url.match(/tiktok\.com\/@[^/]+\/video\/(\d+)/))) return { kind: 'tall', src: `https://www.tiktok.com/embed/v2/${m[1]}` };
  if ((m = url.match(/instagram\.com\/(?:p|reel|reels|tv)\/([A-Za-z0-9_-]+)/))) return { kind: 'tall', src: `https://www.instagram.com/p/${m[1]}/embed` };
  if ((m = url.match(/youtube\.com\/shorts\/([A-Za-z0-9_-]{6,})/))) return { kind: 'tall', src: `https://www.youtube.com/embed/${m[1]}` };
  if ((m = url.match(/(?:youtu\.be\/|youtube\.com\/(?:watch\?v=|embed\/))([A-Za-z0-9_-]{6,})/))) return { kind: 'wide', src: `https://www.youtube.com/embed/${m[1]}` };
  return null;
}

export const photoUrl = (mid, local) => (local && local[mid]) || `/api/t?a=m&mid=${mid}`;

const UA = typeof navigator !== 'undefined' ? navigator.userAgent || '' : '';
const IOS = /iPhone|iPad|iPod/.test(UA) || (typeof navigator !== 'undefined' && navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);
const IN_APP = /Instagram|FBAN|FBAV|FB_IAB|TikTok|musical_ly|BytedanceWebview|Snapchat/i.test(UA);
// the owner as a contact card: on iPhone it opens straight in Contacts, elsewhere it downloads as a file to open
export const vcfUrl = (h) => `/api/t?a=svcf&h=${encodeURIComponent(h || '')}${IOS ? '&i=1' : ''}`;

// «طلبك»: the order basket. A visitor picks several services with quantities and sends them as one WhatsApp message.
const latinNum = (v) => String(v || '').replace(/[٠-٩]/g, (c) => String(c.charCodeAt(0) - 0x660)).replace(/[۰-۹]/g, (c) => String(c.charCodeAt(0) - 0x6f0));
// the unit price when the price is one plain number ("250 ج.م", "٣٠٠ جنيه", "15 KWD"); ranges and "from" prices have none
export function unitPrice(p) {
  const raw = String(p || '').trim();
  if (!raw || /(^|\s)من(\s|$)|يبدأ|حوالي|تقريب|from|start|approx|\+|~/i.test(raw)) return null;
  const t = latinNum(raw).replace(/(\d)[,٬](\d{3})(?!\d)/g, '$1$2').replace(/٫/g, '.');
  const nums = t.match(/\d+(?:\.\d+)?/g);
  if (!nums || nums.length !== 1) return null;
  const v = parseFloat(nums[0]);
  if (!(v > 0)) return null;
  const i = t.indexOf(nums[0]);
  return { v, pre: t.slice(0, i), post: t.slice(i + nums[0].length), ar: /[٠-٩]/.test(raw) };
}
// the total in the sellers' own words ("680 ج.م"), only when every line has a plain price in the same currency
export function bagTotal(lines) {
  let unit = null;
  let sum = 0;
  let ar = false;
  for (const { p, n } of lines) {
    const u = unitPrice(p);
    if (!u) return '';
    const key = (u.pre + '|' + u.post).replace(/\s+/g, ' ').trim();
    if (unit === null) unit = { key, pre: u.pre, post: u.post };
    else if (unit.key !== key) return '';
    sum += u.v * n;
    ar = ar || u.ar;
  }
  if (!unit) return '';
  const v = Math.round(sum * 100) / 100;
  const num = Number.isInteger(v) ? v.toLocaleString(ar ? 'ar-EG' : 'en-US') : (ar ? v.toLocaleString('ar-EG', { maximumFractionDigits: 2 }) : String(v));
  return (unit.pre + num + unit.post).replace(/\s+/g, ' ').trim();
}
export function bagText(x, lines, total, name, note) {
  const out = [x.head, ...lines.map((l) => `• ${l.t} × ${l.n}${l.p ? ` (${l.p})` : ''}`)];
  if (total) out.push(x.tLine + total);
  if (name.trim()) out.push(x.nLine + name.trim());
  if (note.trim()) out.push(x.mLine + note.trim());
  return out.join('\n');
}
function readBag(h) {
  try {
    const b = JSON.parse(localStorage.getItem('talla.bag.' + h) || 'null');
    if (!b || typeof b !== 'object' || !b.q || typeof b.q !== 'object') return null;
    const q = {};
    for (const [k, n] of Object.entries(b.q)) if (Number.isInteger(n) && n > 0) q[k] = Math.min(99, n);
    return { q, n: String(b.n || '').slice(0, 60), m: String(b.m || '').slice(0, 400) };
  } catch (e) { return null; }
}

// The public website. Used for the live site and the editor's preview (and `draft`: the owner's own look before it's live).
export function SiteView({ s, local, onAsk, onOrder, preview, draft }) {
  const t = themeOf(s.theme);
  const lang = s.lang === 'en' ? 'en' : 'ar';
  const x = L[lang];
  const [big, setBig] = useState(null);
  const [form, setForm] = useState({ name: '', phone: '', text: '' });
  const [sent, setSent] = useState(false);
  const [note, setNote] = useState('');
  const soon = preview || draft;
  const biz = s.type !== 'me';
  const num = waNum(s.phone);
  const waUrl = (text) => `https://wa.me/${num}?text=${encodeURIComponent(text)}`;
  const photos = s.photos || [];
  const vids = (s.videos || []).map((u) => ({ u, e: embedOf(u) }));
  const links = LINKS.filter(([k]) => s.links && s.links[k]);
  const href = (k, v) => (/^https?:\/\//.test(v) ? v : k === 'website' ? 'https://' + v : { instagram: 'https://instagram.com/', tiktok: 'https://www.tiktok.com/@', facebook: 'https://facebook.com/', snapchat: 'https://snapchat.com/add/', x: 'https://x.com/', youtube: 'https://youtube.com/@' }[k] + v.replace(/^@/, ''));
  const saveContact = (e) => {
    if (soon) { e.preventDefault(); setNote(x.soon); return; }
    setNote(IN_APP ? x.inApp : IOS ? '' : x.saved);
  };
  const share = async () => {
    if (soon) { setNote(x.soon); return; }
    const url = location.origin + '/s/' + s.handle;
    if (navigator.share) {
      try { await navigator.share({ title: s.name || s.handle, url }); return; } catch (err) { if (err && err.name === 'AbortError') return; }
    }
    setNote((await copyText(url)) ? x.copied : url);
  };
  // the basket: kept on the visitor's phone per site, so it is still there when they come back
  const svc = biz ? s.services || [] : [];
  const [bag, setBag] = useState(() => (!preview && readBag(s.handle)) || { q: {}, n: '', m: '' });
  const [bagNote, setBagNote] = useState('');
  const [bagIn, setBagIn] = useState(false);
  const bagRef = useRef(null);
  const keyOf = (i, v) => i + '|' + v.t;
  const lines = svc.map((v, i) => (v && v.t ? { k: keyOf(i, v), t: v.t, p: v.p || '', n: bag.q[keyOf(i, v)] || 0 } : null)).filter((l) => l && l.n > 0);
  const total = bagTotal(lines);
  const text = bagText(x, lines, total, bag.n, bag.m);
  const setQty = (k, n) => { setBagNote(''); setBag((b) => { const q = { ...b.q }; if (n > 0) q[k] = Math.min(99, n); else delete q[k]; return { ...b, q }; }); };
  const nf = (n) => (lang === 'en' ? String(n) : n.toLocaleString('ar-EG'));
  useEffect(() => { if (!preview) try { localStorage.setItem('talla.bag.' + s.handle, JSON.stringify(bag)); } catch (e) { /* private mode: the basket lives for this visit */ } }, [bag]);
  useEffect(() => {
    const el = bagRef.current;
    if (!el || typeof IntersectionObserver === 'undefined') return undefined;
    const io = new IntersectionObserver(([en]) => setBagIn(en.isIntersecting), { threshold: 0.2 });
    io.observe(el);
    return () => io.disconnect();
  }, [lines.length > 0]);
  const sendBag = (e) => {
    if (soon) { e.preventDefault(); setBagNote('pv'); if (bagRef.current) bagRef.current.scrollIntoView({ behavior: 'smooth', block: 'center' }); return; }
    setBagNote('sent');
    try { const r = onOrder && onOrder(); if (r && r.catch) r.catch(() => {}); } catch (err) { /* counting is best effort */ }
  };
  const clearBag = () => { setBag((b) => ({ q: {}, n: b.n, m: '' })); setBagNote(''); };
  const ask = async (e) => {
    e.preventDefault();
    if (preview) { setSent(true); return; }
    try { await onAsk(form); setSent(true); } catch (err) { setSent(false); }
  };
  return (
    <div className="sv" dir={lang === 'en' ? 'ltr' : 'rtl'} lang={lang} style={{ '--sv-bg': t.bg, '--sv-card': t.card, '--sv-ink': t.ink, '--sv-soft': t.soft, '--sv-acc': t.acc, '--sv-line': t.line, '--sv-hero': t.hero, fontFamily: t.font }}>
      <header className="sv-hero">
        <span className="sv-av">{s.avatar ? <img src={photoUrl(s.avatar, local)} alt="" /> : <b>{(s.name || '؟').trim().charAt(0)}</b>}</span>
        <h1>{s.name || (lang === 'en' ? 'Your name' : 'اسمك هنا')}</h1>
        {s.bio && <p className="sv-bio">{s.bio}</p>}
        <div className="sv-ctas">
          {num && <a className="sv-btn sv-btn--wa" href={waUrl(s.name ? (lang === 'en' ? 'Hi ' : 'أهلًا ') + s.name : '')} target="_blank" rel="noopener"><Icon n="chat" size={18} />{x.wa}</a>}
        </div>
        <div className="sv-ctas sv-ctas--more">
          {num && <a className="sv-btn sv-btn--soft" href={vcfUrl(s.handle)} onClick={saveContact}><Icon n="user" size={17} />{biz ? x.saveBiz : x.save}</a>}
          <button type="button" className="sv-btn sv-btn--soft" onClick={share}><Icon n="share" size={17} />{x.share}</button>
        </div>
        {note && <p className="sv-note" role="status">{note}</p>}
        {links.length > 0 && <nav className="sv-links">{links.map(([k, ar, en]) => <a key={k} href={href(k, s.links[k])} target="_blank" rel="noopener"><Icon n={k === 'website' ? 'globe' : 'link'} size={15} />{lang === 'en' ? en : ar}</a>)}</nav>}
      </header>
      {photos.length > 0 && (
        <section className="sv-sec"><h2>{x.photos}</h2>
          <div className="sv-grid">{photos.map((mid, i) => <button key={mid} type="button" onClick={() => setBig(i)} aria-label={x.photos + ' ' + (i + 1)}><img src={photoUrl(mid, local)} alt="" loading="lazy" /></button>)}</div>
        </section>
      )}
      {vids.length > 0 && (
        <section className="sv-sec"><h2>{x.videos}</h2>
          <div className="sv-vids">{vids.map(({ u, e }) => e ? <div key={u} className={'sv-vid sv-vid--' + e.kind}><iframe src={e.src} title={x.videos} loading="lazy" allow="autoplay; encrypted-media; picture-in-picture" allowFullScreen /></div> : <a key={u} className="sv-vlink" href={u} target="_blank" rel="noopener"><Icon n="play" size={18} />{x.watch}</a>)}</div>
        </section>
      )}
      {s.about && <section className="sv-sec"><h2>{biz ? x.aboutBiz : x.about}</h2><p className="sv-about">{s.about}</p></section>}
      {biz && (s.services || []).length > 0 && (
        <section className="sv-sec"><h2>{x.services}</h2>
          <ul className="sv-svc">{s.services.map((v, i) => {
            const k = keyOf(i, v);
            const n = bag.q[k] || 0;
            return (
              <li key={i}><div><b>{v.t}</b>{v.d && <small>{v.d}</small>}</div><span>{v.p && <em>{v.p}</em>}
                {num && v.t && (n ? (
                  <span className="sv-step" role="group" aria-label={v.t}>
                    <button type="button" aria-label={x.less + ': ' + v.t} onClick={() => setQty(k, n - 1)}><Icon n="minus" size={16} /></button>
                    <b>{nf(n)}</b>
                    <button type="button" aria-label={x.more + ': ' + v.t} onClick={() => setQty(k, n + 1)}><Icon n="plus" size={16} /></button>
                  </span>
                ) : <button type="button" className="sv-add" aria-label={x.add + ': ' + v.t} onClick={() => setQty(k, 1)}><Icon n="plus" size={15} />{x.add}</button>)}
              </span></li>
            );
          })}</ul>
          {num && lines.length > 0 && (
            <div className="sv-bag" ref={bagRef} id="order">
              <h3><Icon n="bag" size={19} />{x.bag}</h3>
              <ul>{lines.map((l) => <li key={l.k}><span>{l.t} <em>× {nf(l.n)}</em></span>{l.p && <small>{l.p}</small>}</li>)}</ul>
              {total ? <p className="sv-bag__tot"><span>{x.total}</span><b>{total}</b></p> : <p className="sv-bag__hint">{x.noTotal}</p>}
              <input value={bag.n} maxLength={60} placeholder={x.bagName} aria-label={x.bagName} onChange={(e) => setBag({ ...bag, n: e.target.value })} />
              <textarea value={bag.m} maxLength={400} rows="2" placeholder={x.bagNote} aria-label={x.bagNote} onChange={(e) => setBag({ ...bag, m: e.target.value })} />
              <a className="sv-btn sv-btn--wa" href={waUrl(text)} target="_blank" rel="noopener" onClick={sendBag}><Icon n="chat" size={18} />{x.sendBag}</a>
              {bagNote === 'sent' && <p className="sv-note" role="status">{x.bagSent} <button type="button" className="sv-link" onClick={clearBag}>{x.sentDone}</button></p>}
              {bagNote === 'pv' && <><p className="sv-note" role="status">{x.bagSoon}</p><pre className="sv-bag__pv">{text}</pre></>}
              {bagNote !== 'sent' && <button type="button" className="sv-link" onClick={clearBag}>{x.clear}</button>}
            </div>
          )}
        </section>
      )}
      {biz && (s.hours || s.address) && (
        <section className="sv-sec"><h2>{x.visit}</h2>
          {s.hours && <p className="sv-info"><Icon n="clock" size={18} />{s.hours}</p>}
          {s.address && <p className="sv-info"><Icon n="pin" size={18} />{s.address}</p>}
          {(s.map || s.address) && <a className="sv-btn" href={s.map || 'https://www.google.com/maps/search/?api=1&query=' + encodeURIComponent(s.address)} target="_blank" rel="noopener"><Icon n="pin" size={18} />{x.map}</a>}
        </section>
      )}
      {biz && (
        <section className="sv-sec"><h2>{x.ask}</h2>
          {sent ? <p className="sv-info"><Icon n="check" size={18} />{x.sent}</p> : (
            <form className="sv-form" onSubmit={ask}>
              <input placeholder={x.name} value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} aria-label={x.name} />
              <input placeholder={x.phone} dir="ltr" value={form.phone} onChange={(e) => setForm({ ...form, phone: e.target.value })} aria-label={x.phone} />
              <textarea placeholder={x.msg} rows="3" required value={form.text} onChange={(e) => setForm({ ...form, text: e.target.value })} aria-label={x.msg} />
              <button type="submit" className="sv-btn sv-btn--acc">{x.send}</button>
            </form>
          )}
        </section>
      )}
      <footer className="sv-foot"><a href="/sites">{x.made}</a></footer>
      {num && lines.length > 0 && (
        // hidden, not removed, while the basket itself is on screen: the page keeps its height, so nothing jumps
        <div className={'sv-bagbar' + (bagIn ? ' is-off' : '')} aria-hidden={bagIn || undefined}>
          <div className="sv-bagbar__in">
            <button type="button" className="sv-bagbar__sum" tabIndex={bagIn ? -1 : undefined} onClick={() => bagRef.current && bagRef.current.scrollIntoView({ behavior: 'smooth', block: 'center' })}><Icon n="bag" size={18} /><span>{x.bag}: {x.items(lines.length)}{total ? ' · ' + total : ''}</span></button>
            <a className="sv-bagbar__go" tabIndex={bagIn ? -1 : undefined} href={waUrl(text)} target="_blank" rel="noopener" onClick={sendBag}><Icon n="chat" size={16} />{x.send1}</a>
          </div>
        </div>
      )}
      {big !== null && (
        <div className="ig-lightbox" role="dialog" aria-modal="true" onClick={() => setBig(null)}>
          <img src={photoUrl(photos[big], local)} alt="" />
        </div>
      )}
    </div>
  );
}
