import React, { useEffect, useMemo, useRef, useState } from 'react';
import { designById, occById, fmtDate, fmtTime, artOf, dateParts, styleOf } from './designs.js';
import { initPixels, track, captureRef, hit } from './api.js';
import { EN, t, tr, enOf, setLang } from './i18n.js';
import { gulfDate, gulfTime, gulfDay } from './when.js';
import { gulfLine } from './wording.js';

const GULF_ST = ['sa', 'kw', 'ae', 'gulf'];

if (typeof location !== 'undefined') captureRef();

export const PHONE = '201090858139';
export const PHONE_SHOW = '0109 085 8139';
export const wa = (text, phone = PHONE) => `https://wa.me/${phone}?text=${encodeURIComponent(text)}`;
export const HELP_URL = wa(t('محتاج مساعدة في طلّة', 'Hi, I need help with Talla'));

/* ---------- icons ---------- */
const P = {
  check: 'M5 12.5l4.2 4.2L19 7',
  send: 'M21 3L10 14M21 3l-6.5 18-4.5-7-7-4.5z',
  chat: 'M21 11.5a8.5 8.5 0 0 1-12.6 7.4L3 20.5l1.6-5.2A8.5 8.5 0 1 1 21 11.5z',
  ask: 'M21 11.5a8.5 8.5 0 0 1-12.6 7.4L3 20.5l1.6-5.2A8.5 8.5 0 1 1 21 11.5zM9.9 9.4a2.5 2.5 0 1 1 3.6 2.3c-.8.4-1.2.9-1.2 1.7M12.3 16.2h.01',
  menu: 'M4 7h16M4 12h16M4 17h16',
  close: 'M6 6l12 12M18 6L6 18',
  arrow: 'M19 12H5M11 6l-6 6 6 6',
  next: 'M5 12h14M13 6l6 6-6 6',
  plus: 'M12 5v14M5 12h14',
  minus: 'M5 12h14',
  bag: 'M5 8h14l-1.2 12H6.2zM9 8V6.5a3 3 0 0 1 6 0V8',
  heart: 'M12 21s-7-4.4-9.3-9A5.3 5.3 0 0 1 12 6.6 5.3 5.3 0 0 1 21.3 12C19 16.6 12 21 12 21z',
  cal: 'M4 5h16v15H4zM4 10h16M9 3v4M15 3v4',
  pin: 'M12 22s7-6.5 7-12a7 7 0 0 0-14 0c0 5.5 7 12 7 12zM12 12.5a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5z',
  clock: 'M12 21a8 8 0 1 0 0-16 8 8 0 0 0 0 16zM12 9v4l2.5 2.5M9 2h6',
  photo: 'M4 5h16v14H4zM4 15l4.5-4.5 4 4 3-3L20 16',
  music: 'M9 18V5l11-2v13M6 21a3 3 0 1 0 0-6 3 3 0 0 0 0 6zM17 19a3 3 0 1 0 0-6 3 3 0 0 0 0 6z',
  video: 'M3 6h13v12H3zM16 10l5-3v10l-5-3',
  globe: 'M3 12a9 9 0 1 0 18 0 9 9 0 0 0-18 0zM3.6 9h16.8M3.6 15h16.8M12 3a14 14 0 0 1 0 18M12 3a14 14 0 0 0 0 18',
  qr: 'M4 4h6v6H4zM14 4h6v6h-6zM4 14h6v6H4zM14 14h2v2h-2zM18 18h2v2h-2zM18 14h2M14 18h2',
  users: 'M16 20v-1.5a4 4 0 0 0-4-4H7a4 4 0 0 0-4 4V20M9.5 11a3.5 3.5 0 1 0 0-7 3.5 3.5 0 0 0 0 7zM21 20v-1.5a4 4 0 0 0-3-3.9M15.5 4.2a3.5 3.5 0 0 1 0 6.7',
  link: 'M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1 1M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1',
  copy: 'M9 9h11v11H9zM5 15H4V4h11v1',
  eye: 'M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12zM12 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6z',
  edit: 'M4 20l4-1L19 8l-3-3L5 16zM14 7l3 3',
  trash: 'M4 7h16M10 11v6M14 11v6M6 7l1 13h10l1-13M9 7V4h6v3',
  bell: 'M6 16V11a6 6 0 0 1 12 0v5l2 2H4zM10 20a2 2 0 0 0 4 0',
  spark: 'M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8zM19 16l.8 2.2L22 19l-2.2.8L19 22l-.8-2.2L16 19l2.2-.8z',
  store: 'M4 9l1.5-5h13L20 9M4 9v11h16V9M4 9h16M9 20v-6h6v6',
  user: 'M20 21v-1.5a4.5 4.5 0 0 0-4.5-4.5h-7A4.5 4.5 0 0 0 4 19.5V21M12 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8z',
  lock: 'M6 11h12v10H6zM8 11V7a4 4 0 0 1 8 0v4',
  play: 'M8 5v14l11-7z',
  pause: 'M7 5h4v14H7zM13 5h4v14h-4z',
  share: 'M18 8a3 3 0 1 0 0-6 3 3 0 0 0 0 6zM6 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6zM18 22a3 3 0 1 0 0-6 3 3 0 0 0 0 6zM8.6 13.5l6.8 4M15.4 6.5l-6.8 4',
  table: 'M3 10h18M6 10v9M18 10v9M8 6h8a2 2 0 0 1 2 2v2H6V8a2 2 0 0 1 2-2z',
  chart: 'M4 20V10M10 20V4M16 20v-7M22 20H2',
  gift: 'M4 11h16v10H4zM2 7h20v4H2zM12 7v14M12 7S10 3 7.5 3a2 2 0 0 0 0 4M12 7s2-4 4.5-4a2 2 0 0 1 0 4',
  repeat: 'M20 12a8 8 0 0 1-14.3 4.9M4 12A8 8 0 0 1 18.3 7.1M18 3v4.5h-4.5M6 21v-4.5h4.5',
  card: 'M3 6h18v12H3zM3 10h18M7 15h4',
  print: 'M7 9V3h10v6M7 18H5a2 2 0 0 1-2-2v-5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2v5a2 2 0 0 1-2 2h-2M7 14h10v7H7z',
  wallet: 'M3 7h16v12H3zM3 7l12-3v3M15 13h3',
  download: 'M12 3v12M7 10l5 5 5-5M4 17v3h16v-3',
  camera: 'M4 8h3l2-3h6l2 3h3v11H4zM12 16.5a3.5 3.5 0 1 0 0-7 3.5 3.5 0 0 0 0 7z',
  bed: 'M3 5v14M21 19v-5H3M6.5 11.6a1.8 1.8 0 1 0 0-3.6 1.8 1.8 0 0 0 0 3.6zM10 14v-4h8.5a2.5 2.5 0 0 1 2.5 2.5',
  bus: 'M6 3h12a2 2 0 0 1 2 2v12H4V5a2 2 0 0 1 2-2zM4 11h16M7 17v3M17 17v3M8 14h.01M16 14h.01',
  phone: 'M22 16.9v3a2 2 0 0 1-2.2 2 19.8 19.8 0 0 1-8.6-3.1 19.5 19.5 0 0 1-6-6A19.8 19.8 0 0 1 2.1 4.2 2 2 0 0 1 4.1 2h3a2 2 0 0 1 2 1.7c.1.9.4 1.8.7 2.7a2 2 0 0 1-.5 2.1L8 9.8a16 16 0 0 0 6 6l1.3-1.3a2 2 0 0 1 2.1-.4c.9.3 1.8.6 2.7.7a2 2 0 0 1 1.7 2z'
};
export function Icon({ n, size = 20, sw = 2, color, className = 'icon', style }) {
  return (
    <svg aria-hidden="true" viewBox="0 0 24 24" width={size} height={size} className={className} style={{ color, ...style }} fill="none" stroke="currentColor" strokeWidth={sw} strokeLinecap="round" strokeLinejoin="round">
      <path d={P[EN && n === 'arrow' ? 'next' : EN && n === 'next' ? 'arrow' : n] || ''} />
    </svg>
  );
}

// the colour filter under the design styles: «كل الألوان», then a chip with a colour dot for each family (COLORS)
export function ColorChips({ cols, value, onPick, small }) {
  const cls = 'chip cchip' + (small ? ' chip--sm' : '');
  return (
    <div className="chips cchips" role="group" aria-label="لون التصميم">
      <button type="button" className={cls} data-color="all" aria-pressed={value === 'all'} onClick={() => onPick('all')}>كل الألوان</button>
      {cols.map((c) => (
        <button key={c.key} type="button" className={cls} data-color={c.key} aria-pressed={value === c.key} aria-label={c.ar} onClick={() => onPick(c.key)}>
          <i className={'cdot' + (c.c === 'multi' ? ' cdot--multi' : '')} style={c.c === 'multi' ? undefined : { background: c.c }} aria-hidden="true" />{c.ar}
        </button>
      ))}
    </div>
  );
}

export function Mark({ size = 30, bg = '#140A33' }) {
  return (
    <svg aria-hidden="true" viewBox="0 0 40 40" width={size} height={size}>
      <rect x="9" y="9" width="22" height="22" fill="#FFC53D" />
      <rect x="9" y="9" width="22" height="22" fill="#FFC53D" transform="rotate(45 20 20)" />
      <circle cx="20" cy="20" r="5" fill={bg} />
    </svg>
  );
}

/* ---------- layout ---------- */
const NAV = [
  ['/#designs', 'التصاميم'], ['/#how', 'بتشتغل إزاي'], ['/sites', 'المواقع'], ['/#pricing', 'الأسعار'], ['/partners', 'الشركاء']
];
export function Header({ current }) {
  const [open, setOpen] = useState(false);
  return (
    <header className="hdr">
      <div className="wrap hdr__in">
        <a className="logo" href="/" aria-label="طلّة، الصفحة الرئيسية"><Mark /><b>طلّة</b></a>
        <nav className="nav" aria-label="الأقسام">
          {NAV.map(([h, t]) => <a key={h} href={h} aria-current={current === h ? 'page' : undefined}>{t}</a>)}
        </nav>
        <div className="hdr__act">
          <LangButton className="hdr__lang" />
          <a className="btn btn--ghost btn--sm hdr__login" href="/dashboard">دعواتي</a>
          <a className="btn btn--gold btn--sm" href="/create">ابدأ ببلاش</a>
          <button type="button" className="burger" aria-label="القائمة" aria-expanded={open} onClick={() => setOpen(!open)}><Icon n={open ? 'close' : 'menu'} size={22} /></button>
        </div>
      </div>
      <nav className={'mnav' + (open ? ' open' : '')} aria-label="القائمة">
        {NAV.map(([h, t]) => <a key={h} href={h} onClick={() => setOpen(false)}>{t}</a>)}
        <a href="/dashboard">دعواتي</a>
        <a href="/create">ابدأ دعوتك</a>
        <LangButton className="mnav__lang" />
      </nav>
    </header>
  );
}

export function LangButton({ className = '' }) {
  return <button type="button" className={'lang-btn notr ' + className} lang={EN ? 'ar' : 'en'} onClick={() => setLang(EN ? 'ar' : 'en')}><Icon n="globe" size={16} />{EN ? 'العربية' : 'English'}</button>;
}

export function Footer() {
  return (
    <footer className="ftr">
      <div className="wrap">
        <div className="ftr__grid">
          <div>
            <a className="logo" href="/"><Mark bg="#0D0624" /><b>طلّة</b></a>
            <p className="dim" style={{ margin: '14px 0 0', fontSize: 15, maxWidth: 300 }}>دعوات ديجيتال لكل مناسبة حلوة، ومواقع لشغلك ولنفسك. من مصر للخليج.</p>
          </div>
          <div><h4>المنتج</h4><a href="/create">اعمل دعوة</a><a href="/#designs">التصاميم</a><a href="/sites">المواقع</a><a href="/#pricing">الأسعار</a></div>
          <div><h4>طلّة</h4><a href="/about">عن طلّة</a><a href="/partners">برنامج الشركاء</a><a href="/dashboard">دعواتي</a><a href="/contact">تواصل معانا</a></div>
          <div><h4>قانوني</h4><a href="/privacy">سياسة الخصوصية</a><a href="/terms">الشروط والأحكام</a><a href="/refund">سياسة الاسترجاع</a></div>
        </div>
        <div className="ftr__bot"><span>© 2026 طلّة. كل الحقوق محفوظة.</span><span>الأسعار بتظهر بعملة بلدك.</span><LangButton className="ftr__lang" /></div>
      </div>
    </footer>
  );
}

export function HelpButton() {
  return <a className="help" href={HELP_URL} target="_blank" rel="noopener" onClick={() => track('contact')}><Icon n="chat" size={22} /><span>محتاج مساعدة؟</span></a>;
}

export function Page({ current, children, help = true, footer = true }) {
  useEffect(() => { hit('view'); }, []);
  useEffect(() => { initPixels(); }, []);
  return (
    <>
      <SaleBar />
      <Header current={current} />
      <main id="main">{children}</main>
      {footer && <Footer />}
      {help && <HelpButton />}
    </>
  );
}

/* ---------- hooks ---------- */
export function useNow(ms = 1000) {
  const [now, setNow] = useState(Date.now());
  useEffect(() => { const t = setInterval(() => setNow(Date.now()), ms); return () => clearInterval(t); }, [ms]);
  return now;
}
export function useToast() {
  const [msg, setMsg] = useState('');
  const t = useRef();
  const show = (m) => { setMsg(m); clearTimeout(t.current); t.current = setTimeout(() => setMsg(''), 2400); };
  const node = msg ? <div className="toast" role="status">{msg}</div> : null;
  return [node, show];
}
export const reduceMotion = () => typeof window !== 'undefined' && window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

export async function copyText(t) {
  try { await navigator.clipboard.writeText(t); return true; } catch (e) {
    const ta = document.createElement('textarea'); ta.value = t; document.body.appendChild(ta); ta.select();
    try { document.execCommand('copy'); return true; } catch (e2) { return false; } finally { ta.remove(); }
  }
}

/* ---------- invitation card ---------- */
function seeded(n, seed) {
  let s = seed;
  const r = () => { s = (s * 9301 + 49297) % 233280; return s / 233280; };
  return Array.from({ length: n }, () => ({ l: r() * 100, t: 20 + r() * 75, d: r() * 6, s: 0.6 + r() * 1.2 }));
}
const nameSize = (t) => { const L = (t || '').length; return L <= 4 ? 16 : L <= 6 ? 14 : L <= 9 ? 11.5 : L <= 13 ? 9 : 7.5; };

// voice: 'gulf' or 'ar' when the page has decided (the guest page); otherwise an Arabic card speaks Gulf on a Gulf design:
// the Gulf line above the names when none was picked, and the day and time said the Gulf way («الأربعاء»، «الساعة ٨ مساءً»)
export function Invitation({ design, occ = 'wedding', n1, n2, date = '2027-05-13', time = '20:00', venue, lang = 'ar', small = false, line, style, className = '', font = '', still = false, hideBride = false, voice = '' }) {
  const d = typeof design === 'string' ? designById(design) : design;
  const o = occById(occ);
  const hide = hideBride && o.two;
  const two = o.two && n2 !== null && !hide;
  const d1 = lang === 'en' ? enOf(o.d1) : o.d1;
  const d2 = lang === 'en' ? enOf(o.d2) : o.d2;
  const a = hide ? ((n2 || '').trim() || d2) : (n1 || '').trim() || d1;
  const b = (n2 || '').trim() || d2 || '';
  if (hide && !line) line = lang === 'en' ? 'invite you to celebrate the wedding of' : 'يتشرّفون بدعوتكم لحفل زفاف';
  const dust = useMemo(() => seeded(d.fx === 'snow' ? 46 : d.fx === 'rain' ? 34 : 14, d.id.length * 7 + 3), [d.id]);
  const en = lang === 'en';
  const gulf = !en && (voice ? voice === 'gulf' : GULF_ST.includes(styleOf(d)));
  if (gulf && !line) line = gulfLine(occ) || undefined;
  const nameCls = 'inv__name foil foil--' + d.foil + (en ? ' inv__en' : '');
  const f = font || d.font || '';
  const look = d.look || 'classic';
  const parts = look === 'bigdate' && date ? dateParts(date, lang) : null;
  if (parts && gulf) parts.wd = gulfDay(date);
  return (
    <div className={`inv inv--${d.tone} inv--look-${look}${f ? ' inv--f-' + f : ''}${still ? ' inv--still' : ''} ${className}`} style={{ '--ink': d.ink, '--soft': d.soft, '--base': d.base, ...style }} dir={en ? 'ltr' : 'rtl'} lang={en ? 'en' : 'ar'}>
      <img className="inv__bg" src={artOf(d, small)} alt="" loading={small ? 'lazy' : 'eager'} decoding="async" />
      <div className="inv__sheen" />
      {d.tone === 'dark' && !still && !d.fx && <div className="dust" aria-hidden="true">{dust.map((p, i) => <i key={i} style={{ left: p.l + '%', top: p.t + '%', animationDelay: p.d + 's', transform: `scale(${p.s})` }} />)}</div>}
      {d.fx && !still && !small && <div className={'fx fx--' + d.fx} style={d.fxin ? { clipPath: `circle(${d.fxin[2]}cqw at ${d.fxin[0]}% ${d.fxin[1]}%)` } : undefined} aria-hidden="true">{dust.map((p, i) => <i key={i} style={{ left: p.l + '%', top: d.fx === 'sparkle' ? p.t * 0.95 + '%' : undefined, animationDelay: -(p.d * 1.9) + 's', animationDuration: (d.fx === 'sparkle' ? 2.6 + p.s * 2 : d.fx === 'rain' ? 0.9 + p.s * 0.5 : 8 + p.s * 5) + 's', '--c': (d.fxc || ['#fff'])[i % (d.fxc || ['#fff']).length], '--r': Math.round(p.s * 300) + 'deg', '--x': ((p.l % 7) - 3) * 2 + 'cqw', '--z': p.s }} />)}</div>}
      <div className="inv__text" style={{ top: d.zone[0] + '%', height: d.zone[1] - d.zone[0] + '%', ...(d.pad ? { left: d.pad + '%', right: d.pad + '%' } : null), ...(d.ts ? { transform: `scale(${d.ts})` } : null) }}>
        <p className="inv__line" style={d.bal ? { textWrap: 'balance' } : undefined}>{line || (en ? o.lineEn : o.line)}</p>
        <p className={nameCls} style={{ '--nsize': nameSize(a) + 'cqw' }}>{a}</p>
        {two && b && <><p className={'inv__amp foil foil--' + d.foil + (en ? ' inv__en' : '')}>{en ? '&' : 'و'}</p><p className={nameCls} style={{ '--nsize': nameSize(b) + 'cqw' }}>{b}</p></>}
        {parts ? <div className="inv__big"><span className="inv__bigwd">{parts.wd}</span><b className="inv__bigday">{parts.day}</b><span className="inv__bigmy">{parts.my}</span></div> : date && <p className="inv__date">{gulf ? gulfDate(date) : fmtDate(date, lang)}</p>}
        {time && <p className="inv__time">{gulf ? gulfTime(time) : fmtTime(time, lang)}</p>}
        {venue && <p className="inv__venue">{venue}</p>}
      </div>
    </div>
  );
}

/* ---------- phone screen with blurred art behind a centred card ---------- */
export function PhoneScreen({ design, children, overlay }) {
  const d = typeof design === 'string' ? designById(design) : design;
  return (
    <div className="phone__scr">
      <div className="phone__blur" style={{ backgroundImage: `url(${artOf(d, true)})` }} aria-hidden="true" />
      <div className="phone__center">{children}</div>
      {overlay}
    </div>
  );
}

/* ---------- opener ---------- */
export function Opener({ kind = 'curtain', seal = 'wine', guest, title, onOpen, autoOpenMs, fixed = false, mono = '', lang = 'ar', voice = '' }) {
  const [state, setState] = useState(0); // 0 closed, 1 opening, 2 done
  const open = () => {
    if (state) return;
    setState(1);
    onOpen && onOpen();
    setTimeout(() => setState(2), kind === 'seal' ? 2000 : 1800);
  };
  useEffect(() => { if (autoOpenMs) { const t = setTimeout(open, autoOpenMs); return () => clearTimeout(t); } }, [autoOpenMs]);
  if (kind === 'none' || state === 2) return null;
  const cls = `op op--${kind}${fixed ? ' op--fixed' : ''}${state ? ' is-open' : ''}`;
  return (
    <button type="button" className={cls} onClick={open} aria-label={lang === 'en' ? 'Open the invitation' : 'افتح الدعوة'}>
      {kind === 'curtain' && <>
        <span className="op__leaf op__leaf--l op__leaf--curtain" />
        <span className="op__leaf op__leaf--r op__leaf--curtain" />
        <span className="op__valance" />
      </>}
      {kind === 'door' && <>
        <span className="op__leaf op__leaf--l op__leaf--door" />
        <span className="op__leaf op__leaf--r op__leaf--door" />
      </>}
      {kind === 'seal' && <span className="op__env"><span className="op__envin">
        <span className="op__paper" />
        <span className="op__flap" />
        <span className="op__seal"><img className="half-l" src={`/assets/art/seal-${seal}.webp`} alt="" /><img className="half-r" src={`/assets/art/seal-${seal}.webp`} alt="" />{mono && <em className="op__mono" aria-hidden="true">{mono}</em>}</span>
      </span></span>}
      {kind === 'ribbon' && <>
        <span className="op__wrap" />
        <span className="op__rib op__rib--v" />
        <span className="op__rib op__rib--h" />
        <img className="op__bow" src="/assets/art/bow.webp" alt="" />
      </>}
      <span className="op__hint">
        <span className="op__card">{guest ? <><small>{lang === 'en' ? 'A special invitation for' : 'دعوة خاصة لـ'}</small><b>{guest}</b></> : <b>{title || (lang === 'en' ? 'Open your invitation' : 'افتح دعوتك')}</b>}</span>
        <span className="op__touch"><span className="op__tap" />{lang === 'en' ? 'Tap to open' : voice === 'gulf' ? 'المس لفتح الدعوة' : 'المس عشان تفتح'}</span>
      </span>
    </button>
  );
}

/* ---------- pricing ---------- */
export const CUR = [
  { id: 'EGP', label: t('ج.م', 'EGP'), name: t('ج.م', 'EGP'), aria: t('جنيه مصري', 'Egyptian pound') },
  { id: 'SAR', label: t('ر.س', 'SAR'), name: t('ر.س', 'SAR'), aria: t('ريال سعودي', 'Saudi riyal'), rate: 3.75 },
  { id: 'AED', label: t('د.إ', 'AED'), name: t('د.إ', 'AED'), aria: t('درهم إماراتي', 'UAE dirham'), rate: 3.6725 },
  { id: 'KWD', label: t('د.ك', 'KWD'), name: t('د.ك', 'KWD'), aria: t('دينار كويتي', 'Kuwaiti dinar'), rate: 0.307 },
  { id: 'QAR', label: t('ر.ق', 'QAR'), name: t('ر.ق', 'QAR'), aria: t('ريال قطري', 'Qatari riyal'), rate: 3.64 },
  { id: 'OMR', label: t('ر.ع', 'OMR'), name: t('ر.ع', 'OMR'), aria: t('ريال عماني', 'Omani rial'), rate: 0.3845 },
  { id: 'BHD', label: t('د.ب', 'BHD'), name: t('د.ب', 'BHD'), aria: t('دينار بحريني', 'Bahraini dinar'), rate: 0.376 },
  { id: 'EUR', label: '€', name: '', sym: '€', aria: t('يورو', 'Euro'), rate: 0.86 },
  { id: 'GBP', label: '£', name: '', sym: '£', aria: t('جنيه إسترليني', 'British pound'), rate: 0.75 },
  { id: 'USD', label: '$', name: '', sym: '$', aria: t('دولار أمريكي', 'US dollar'), rate: 1 }
];
export const PRICES = { inv: [765, 29.5], per: [2199, 195], biz: [3385, 485] };
export const ADDONS = [
  { id: 'vip', title: 'فريق VIP بيكلّم ضيوفك', desc: 'فريقنا بيتصل بالضيوف اللي مردّوش ويأكد الحضور، وبيبعتلك التقرير.', p: [1499, 49], icon: 'phone' },
  { id: 'custom', title: 'تصميم مخصوص', desc: 'مصمم بيرسم دعوتكم من الأول على ذوقكم.', p: [1499, 49], icon: 'edit' },
  { id: 'video', title: 'فيديو دعوة للستوري', desc: 'نفس تصميمكم متحرك بالموسيقى، جاهز للواتساب والإنستجرام.', p: [199, 7], icon: 'video' },
  { id: 'domain', title: 'لينك باسمكم', desc: 'دومين خاص باسمكم لمدة سنة.', p: [449, 15], icon: 'link' }
];
// Everything below comes in every invitation, no extra charge.
// Launch sale: 50% off every package and add-on until the end of Wednesday 2 December 2026 (Cairo).
// Prices are halved once when the page loads; FULL keeps the original prices for the strike-through.
export const SALE = { pct: 50, until: Date.parse('2026-12-02T23:59:59+02:00') };
export const saleOn = () => Date.now() < SALE.until;
export const FULL = { inv: [...PRICES.inv], per: [...PRICES.per], biz: [...PRICES.biz] };
ADDONS.forEach((a) => { FULL[a.id] = [...a.p]; });
if (saleOn()) {
  const cut = (p) => { p[0] = Math.round(p[0] * (1 - SALE.pct / 100)); p[1] = Math.round(p[1] * (1 - SALE.pct / 100) * 100) / 100; };
  Object.values(PRICES).forEach(cut);
  ADDONS.forEach((a) => cut(a.p));
}

export function SaleBar() {
  const [now, setNow] = useState(Date.now());
  useEffect(() => { const iv = setInterval(() => setNow(Date.now()), 60000); return () => clearInterval(iv); }, []);
  if (now >= SALE.until) return null;
  const left = SALE.until - now;
  const d = Math.floor(left / 864e5);
  const h = Math.floor((left % 864e5) / 36e5);
  const en = EN;
  const rest = en ? `${d ? d + 'd ' : ''}${h}h left` : `باقي ${d ? arDays(d) + ' و' : ''}${arHours(h)}`;
  return (
    <a className="salebar" href="/create" data-notr>
      <b>{en ? 'Launch offer: 50% off everything' : 'عرض الافتتاح: خصم ٥٠٪ على كل حاجة'}</b>
      <span>{en ? 'until the end of Wednesday, 2 December' : 'لحد آخر يوم الأربعاء ٢ ديسمبر'} · {rest}</span>
    </a>
  );
}
const arDays = (d) => (d === 1 ? 'يوم' : d === 2 ? 'يومين' : d.toLocaleString('ar-EG') + ' أيام');
const arHours = (h) => (h === 1 ? 'ساعة' : h === 2 ? 'ساعتين' : h.toLocaleString('ar-EG') + (h >= 3 && h <= 10 ? ' ساعات' : ' ساعة'));

export const INCLUDED = [
  ['spark', 'تصميم فاخر متحرك أو ثابت، وفتحة سينمائية باسم كل ضيف'],
  ['music', 'موسيقى خلفية، أو أغنيتكم انتو'],
  ['users', 'لينك خاص لكل ضيف باسمه، وضيوف من غير حد'],
  ['check', 'تأكيد حضور: جاي، مش جاي، يمكن، مع عدد الأفراد'],
  ['send', 'إرسال على واتساب برسالة باسم كل ضيف، وتذكير للي مردّوش، وتفكير بالميعاد قبلها بيوم'],
  ['qr', 'كود دخول لكل ضيف ووضع الباب بيسجّل الحضور'],
  ['table', 'كل ضيف يعرف ترابيزته من جوه الدعوة'],
  ['photo', 'ألبوم بيرفع فيه الضيوف صورهم ورسايل صوتية، وشاشة صور لايف للقاعة'],
  ['gift', 'قايمة هدايا وهدية نقدي'],
  ['chat', 'مساعد بيرد على أسئلة الضيوف: الدريس كود، الباركينج، الأطفال'],
  ['chart', 'داشبورد لايف: الردود، اللي فتح، مصدر كل فتحة، ومدن الضيوف'],
  ['edit', 'الميعاد أو المكان اتغيّر؟ عدّلهم على نفس اللينك، وبلّغ كل ضيف برسالة باسمه'],
  ['cal', 'عدّ تنازلي، تاريخ هجري، خريطة، وإضافة للتقويم'],
  ['globe', 'عربي وإنجليزي، والضيف يختار'],
  ['card', 'تقرير حضور بعد الفرح، وتصدير الضيوف Excel'],
  ['bell', 'تنبيه على موبايلك مع كل رد من ضيف، حتى لو الموقع مقفول'],
  ['ask', 'أسئلتكم للضيوف وهما بيأكدوا: محتاجين أوتوبيس؟ تاكلوا إيه؟ والإجابات بتتعدّ لوحدها']
];
export function detectCur() {
  try {
    const saved = localStorage.getItem('talla.cur');
    if (saved && CUR.some((c) => c.id === saved)) return saved;
    const tz = Intl.DateTimeFormat().resolvedOptions().timeZone || '';
    const map = { 'Africa/Cairo': 'EGP', 'Asia/Riyadh': 'SAR', 'Asia/Dubai': 'AED', 'Asia/Kuwait': 'KWD', 'Asia/Qatar': 'QAR', 'Asia/Muscat': 'OMR', 'Asia/Bahrain': 'BHD', 'Europe/London': 'GBP' };
    if (map[tz]) return map[tz];
    if (tz.startsWith('Europe/') && !/Istanbul|Moscow|Minsk|Kiev|Kyiv/.test(tz)) return 'EUR';
    return tz ? 'USD' : 'EGP';
  } catch (e) { return 'EGP'; }
}
export function useCur() {
  const [cur, setCurState] = useState('EGP');
  useEffect(() => { setCurState(detectCur()); }, []);
  const setCur = (c) => { setCurState(c); try { localStorage.setItem('talla.cur', c); } catch (e) { /* ignore */ } };
  return [cur, setCur];
}
export function money(cur) {
  const C = CUR.find((c) => c.id === cur) || CUR[0];
  const val = (p) => { if (C.id === 'EGP') return p[0]; if (C.id === 'USD') return p[1]; const v = p[1] * C.rate; return v >= 20 ? Math.round(v) : Math.round(v * 10) / 10; };
  const fmt = (n) => (Math.round(n * 10) / 10).toLocaleString('en-US');
  const str = (n) => (C.sym ? C.sym + fmt(n) : fmt(n) + ' ' + C.name);
  return { C, val, fmt, str, big: (p) => (C.sym ? C.sym + fmt(val(p)) : fmt(val(p))), unit: C.sym ? '' : C.name };
}
export function CurrencyPicker({ cur, setCur }) {
  return (
    <div role="group" aria-label="العملة" className="chips" style={{ padding: 6, borderRadius: 20, background: 'var(--card)', border: '1px solid var(--line)' }}>
      {CUR.map((c) => <button key={c.id} type="button" className="chip" style={{ minWidth: 52, border: 'none' }} aria-pressed={c.id === cur} aria-label={c.aria} onClick={() => setCur(c.id)}>{c.label}</button>)}
    </div>
  );
}
