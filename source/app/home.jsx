import React, { useEffect, useMemo, useRef, useState } from 'react';
import { createRoot } from 'react-dom/client';
import { Page, Invitation, Opener, PhoneScreen, Icon, useNow, reduceMotion, ADDONS, INCLUDED, PRICES, money, useCur, useToast, saleOn, FULL, ColorChips } from './components.jsx';
import { track } from './api.js';
import { OCCASIONS, DESIGNS, designsFor, stylesFor, colorsFor, occById, arNum, loadDesigns, homeStyle, styleOf } from './designs.js';
import { qrPath } from './qr.js';
import { EN, LANG, t, tr, tzCountry, GULF } from './i18n.js';

/* ---------- markets (Gulf landing pages use their own dialect and currency) ---------- */
const MARKETS = {
  sa: { cur: 'SAR', h: <>الفرحة تبدأ<br />من الدعوة.</>, lead: 'دعوة تنفتح مثل الهدية، توصل كل ضيف باسمه، وتحسب الردود لين يوصلون الباب. سوّها كاملة ببلاش في دقايق، وادفع بس لما تنشرها.', tick: 'التاريخ الهجري والميلادي، وبالريال' },
  kw: { cur: 'KWD', h: <>حياكم الله،<br />الفرحة تبدي من الدعوة.</>, lead: 'دعوة تنفتح مثل الهدية، توصل لكل ضيف باسمه، وتعد الردود لين يوصلون الباب. سوّوها كاملة ببلاش، وادفعوا بس لما تنشرونها.', tick: 'بالدينار الكويتي، وتاريخ هجري' },
  om: { cur: 'OMR', h: <>الفرحة تبدأ<br />من الدعوة.</>, lead: 'دعوة تنفتح مثل الهدية، توصل كل ضيف باسمه، وتحسب الردود لين يوصلون الباب. سوّوها كاملة ببلاش، وادفعوا بس لما تنشرونها.', tick: 'بالريال العماني، وتاريخ هجري' },
  ae: { cur: 'AED', h: <>الفرحة تبدأ<br />من الدعوة.</>, lead: 'دعوة تنفتح مثل الهدية، توصل كل ضيف باسمه، وتحسب الردود لين يوصلون الباب. سوّها كاملة ببلاش، وادفع بس لما تنشرها.', tick: 'بالدرهم، وتاريخ هجري' },
  qa: { cur: 'QAR', h: <>الفرحة تبدأ<br />من الدعوة.</>, lead: 'دعوة تنفتح مثل الهدية، توصل كل ضيف باسمه، وتحسب الردود لين يوصلون الباب. سوّها كاملة ببلاش، وادفع بس لما تنشرها.', tick: 'بالريال القطري، وتاريخ هجري' },
  bh: { cur: 'BHD', h: <>الفرحة تبدأ<br />من الدعوة.</>, lead: 'دعوة تنفتح مثل الهدية، توصل كل ضيف باسمه، وتحسب الردود لين يوصلون الباب. سوّها كاملة ببلاش، وادفع بس لما تنشرها.', tick: 'بالدينار البحريني، وتاريخ هجري' }
};
const MARKET = MARKETS[(typeof document !== 'undefined' && document.body.dataset.market) || (GULF.includes(tzCountry()) ? tzCountry().toLowerCase() : '')] || null;
if (MARKET) { try { if (!localStorage.getItem('talla.cur')) localStorage.setItem('talla.cur', MARKET.cur); } catch (e) { /* ignore */ } }

/* ---------- small helpers ---------- */
function seeded(n, seed) { let s = seed; const r = () => { s = (s * 9301 + 49297) % 233280; return s / 233280; }; return Array.from({ length: n }, r); }
function useInView(ref, margin = '0px') {
  const [v, setV] = useState(false);
  useEffect(() => { if (!ref.current || !('IntersectionObserver' in window)) { setV(true); return undefined; } const io = new IntersectionObserver(([e]) => setV(e.isIntersecting), { rootMargin: margin }); io.observe(ref.current); return () => io.disconnect(); }, []);
  return v;
}

/* ---------- hero ---------- */
function Lights() {
  const bulbs = useMemo(() => {
    const r = seeded(200, 11); let k = 0; const out = []; const cols = ['#FFC53D', '#FF2E88', '#FFF4E6', '#FFC53D', '#B79CFF'];
    const swag = (x0, x2, y0, n, dim, w) => { for (let i = 0; i < n; i++) { const t = (i + 0.5) / n, u = 1 - t, x1 = (x0 + x2) / 2, y1 = y0 + 150; const x = u * u * x0 + 2 * u * t * x1 + t * t * x2; const y = u * u * y0 + 2 * u * t * y1 + t * t * y0; out.push({ l: (x / 1440) * 100, t: ((y + 2) / 170) * 100, c: cols[(i + out.length) % 5], d: r[k++] * 2.6, dim, w }); } };
    swag(0, 720, 8, 13, 1, 10); swag(720, 1440, 8, 13, 1, 10); swag(0, 480, 30, 8, 0.55, 8); swag(480, 960, 30, 8, 0.55, 8); swag(960, 1440, 30, 8, 0.55, 8);
    return out;
  }, []);
  return (
    <div className="hm-lights" aria-hidden="true">
      <svg viewBox="0 0 1440 170" preserveAspectRatio="none"><path d="M0 8 Q360 158 720 8 Q1080 158 1440 8" /><path d="M0 30 Q240 180 480 30 Q720 180 960 30 Q1200 180 1440 30" opacity=".6" /></svg>
      {bulbs.map((b, i) => <span key={i} style={{ left: b.l + '%', top: b.t + '%', width: b.w, height: b.w * 1.4, background: b.c, boxShadow: `0 0 14px 2px ${b.c}`, opacity: b.dim, animationDelay: b.d + 's' }} />)}
    </div>
  );
}

function HeroPhone() {
  const [cycle, setCycle] = useState(1);
  const [count, setCount] = useState(0);
  useEffect(() => { if (reduceMotion()) { setCount(96); return undefined; } const t = setInterval(() => setCycle((c) => c + 1), 9000); let v = 0; const c = setInterval(() => { v = Math.min(96, v + 3); setCount(v); if (v >= 96) clearInterval(c); }, 50); return () => { clearInterval(t); clearInterval(c); }; }, []);
  return (
    <div className="hm-phonewrap">
      <div className="hm-glow" />
      <div className="phone hm-phone">
        <PhoneScreen design="velvet" overlay={<Opener key={cycle} kind="curtain" guest={tr('خالتو منى')} lang={LANG} autoOpenMs={reduceMotion() ? 1 : 2200} />}>
          <Invitation design="velvet" occ="wedding" n1={tr('سلمى')} n2={tr('آدم')} date="2027-05-13" time="20:00" venue={tr('قاعة النيل، القاهرة')} lang={LANG} />
        </PhoneScreen>
      </div>
      <div className="hm-chip hm-chip--a"><span className="hm-chip__ic" style={{ background: 'var(--rose)' }}><Icon n="send" size={18} color="#140A33" /></span><span><b>اتبعتت لـ 140 ضيف</b><small>كل واحد باسمه، على واتساب</small></span></div>
      <div className="hm-chip hm-chip--b"><b className="hm-big">{count}</b><small>هيحضروا لحد دلوقتي</small></div>
      <div className="hm-chip hm-chip--c"><span className="hm-chip__ic" style={{ background: 'var(--gold)' }}><Icon n="check" size={18} sw={2.6} color="#140A33" /></span><span><b>خالتو منى ردّت: جاية</b><small>ومعاها 2</small></span></div>
    </div>
  );
}

function Hero() {
  const [intro, setIntro] = useState(false);
  useEffect(() => { try { if (!sessionStorage.getItem('talla.intro') && !reduceMotion()) { setIntro(true); sessionStorage.setItem('talla.intro', '1'); } } catch (e) { /* ignore */ } }, []);
  const d = intro ? 1.45 : 0.1;
  return (
    <section className="hm-hero" id="top">
      <Lights />
      <div className="wrap hm-hero__in">
        <div className="hm-hero__text">
          <h1 className="h1 hm-write" style={{ animationDelay: d + 's' }}>{MARKET ? MARKET.h : <>الفرحة بتبدأ<br />من الدعوة.</>}</h1>
          <p className="lead" style={{ animation: `rise .9s ease ${d + 0.35}s both` }}>{MARKET ? MARKET.lead : 'دعوة بتتفتح زي الهدية بموسيقى، بتوصل كل ضيف باسمه، وبتعدّ الردود لحد ما الضيوف يوصلوا الباب. ابنوها كاملة ببلاش في دقايق، وادفعوا بس لما تنشروا.'}</p>
          <div className="hm-ctas" style={{ animation: `rise .9s ease ${d + 0.6}s both` }}>
            <a className="btn btn--gold btn--lg" href="/create">ابدأ دعوتك ببلاش</a>
            <a className="btn btn--ghost btn--lg" href="#designs">شوف التصاميم</a>
          </div>
          <ul className="hm-ticks" style={{ animation: `rise .9s ease ${d + 0.85}s both` }}>
            <li><Icon n="check" size={18} color="var(--gold)" sw={2.4} />{MARKET ? 'تدفع بس لما تنشر' : 'بتدفع بس لما تنشر'}</li>
            <li><Icon n="check" size={18} color="var(--gold)" sw={2.4} />{MARKET ? 'الضيف ما يحتاج تطبيق' : 'الضيف مش محتاج أبلكيشن'}</li>
            <li><Icon n="check" size={18} color="var(--gold)" sw={2.4} />{MARKET ? MARKET.tick : 'في مصر والخليج وأوروبا، وبعملة بلدك'}</li>
          </ul>
        </div>
        <div className="hm-hero__phone" style={{ animation: `rise 1s ease ${d + 0.3}s both` }}><HeroPhone /></div>
      </div>
      {intro && (
        <div className="hm-doors" aria-hidden="true">
          <div className="hm-bloom" />
          <div className="hm-door hm-door--l" />
          <div className="hm-door hm-door--r" />
          <div className="hm-seam" />
        </div>
      )}
    </section>
  );
}

/* ---------- designs with live names ---------- */
function Designs() {
  const [ex, setEx] = useState(null);
  const [occ, setOcc] = useState('wedding');
  const [a, setA] = useState('');
  const [b, setB] = useState('');
  const o = occById(occ);
  const [st, setSt] = useState('all');
  // the colour filter: back to every colour with a new occasion, or when the style has none in the chosen colour
  const [col, setCol] = useState('all');
  const cols = useMemo(() => colorsFor(occ, st), [occ, st]);
  const c = cols.some((x) => x.key === col) ? col : 'all';
  useEffect(() => { if (c !== col) setCol('all'); }, [c, col]);
  const list = useMemo(() => designsFor(occ, st, c), [occ, st, c]);
  const rail = useRef(null);
  useEffect(() => { if (rail.current) rail.current.scrollLeft = 0; }, [occ, st, c]);
  const href = (d) => `/create?occ=${occ}&design=${d.id}${a ? '&n1=' + encodeURIComponent(a) : ''}${b && o.two ? '&n2=' + encodeURIComponent(b) : ''}`;
  return (
    <section className="section hm-designs" id="designs">
      <div className="wrap">
        <div className="hm-split">
          <div>
            <h2 className="h2">اكتبوا أساميكم،<br />وشوفوها على كل تصميم.</h2>
            <p className="lead">تصاميم مختلفة لكل مناسبة، من تراث مصر والخليج: سدو، وتلّي إماراتي، وقط عسيري، ومشربية، وخيامية، ولوتس فرعوني، وكمان مخمل ورخام وحرير. دوسوا على أي تصميم وشوفوه دعوة كاملة بالموسيقى، زي ما الضيف هيشوفها.</p>
          </div>
          <div className="hm-form">
            <div className="chips" role="group" aria-label="المناسبة">{OCCASIONS.map((x) => <button key={x.id} type="button" className="chip" aria-pressed={occ === x.id} onClick={() => { setOcc(x.id); setSt('all'); setCol('all'); }}>{x.ar}</button>)}</div>
            <div className="hm-filters">
              <div className="chips hm-styles" role="group" aria-label="ستايل التصميم">{stylesFor(occ).map(([k, l]) => <button key={k} type="button" className="chip chip--sm" aria-pressed={st === k} onClick={() => setSt(k)}>{l}</button>)}</div>
              <ColorChips cols={cols} value={c} onPick={setCol} small />
            </div>
            <div className="hm-names">
              <label className="field">{o.l1}<input className="input" value={a} placeholder={o.d1} maxLength={20} onChange={(e) => setA(e.target.value)} /></label>
              {o.two && <label className="field">{o.l2}<input className="input" value={b} placeholder={o.d2} maxLength={20} onChange={(e) => setB(e.target.value)} /></label>}
            </div>
          </div>
        </div>
        <div className="hm-rail" ref={rail}>
          {list.map((d) => (
            <div key={d.id} className="hm-card">
              <button type="button" className="hm-card__inv" onClick={() => { setEx(d); track('view', { content_type: 'design', content_name: d.id }); }} aria-label={`شوف مثال كامل بتصميم ${d.ar}`}><Invitation design={d} occ={occ} n1={a || tr(o.d1)} n2={b || tr(o.d2)} lang={LANG} small /><span className="hm-card__play"><Icon n="play" size={18} />شوف الدعوة كاملة</span></button>
              <span className="hm-card__cap"><b>{d.ar}</b><a href={href(d)}>ابدأ بيه</a></span>
            </div>
          ))}
        </div>
      </div>
      {ex && <Example d={ex} occ={occ} a={a} b={b} href={href(ex)} onClose={() => setEx(null)} />}
    </section>
  );
}

// the guest page can't see the market page it was opened from: a classic design's sample there speaks Gulf, with the
// names and city of that country
const gulfDemo = (d) => { const h = homeStyle(); return ['sa', 'kw', 'ae', 'gulf'].includes(h) && styleOf(d) === 'intl' ? '&v=' + h : ''; };
function Example({ d, occ, a, b, href, onClose }) {
  useEffect(() => { const k = (e) => e.key === 'Escape' && onClose(); window.addEventListener('keydown', k); document.body.style.overflow = 'hidden'; return () => { window.removeEventListener('keydown', k); document.body.style.overflow = ''; }; }, []);
  const src = `/i?demo=${d.id}&occ=${occ}${a ? '&n1=' + encodeURIComponent(a) : ''}${b ? '&n2=' + encodeURIComponent(b) : ''}${EN ? '&lang=en' : ''}${gulfDemo(d)}`;
  return (
    <div className="cr-fullpv" role="dialog" aria-modal="true" aria-label={'دعوة بتصميم ' + d.ar}>
      <div className="cr-fullpv__frame"><iframe src={src} title={'دعوة بتصميم ' + d.ar} allow="autoplay" /></div>
      <div className="hm-exbar"><a className="btn btn--gold" href={href}>اعمل دعوتك بالتصميم ده</a></div>
      <button type="button" className="cr-close cr-close--pv" aria-label="اقفل الدعوة" onClick={onClose}><Icon n="close" size={22} /></button>
    </div>
  );
}

/* ---------- openers ---------- */
function Openers() {
  const items = [['curtain', 'velvet', 'ستارة مخمل', 'wine'], ['seal', 'paper_seal', 'ظرف وختم شمع', 'wine'], ['door', 'glass', 'باب خشب محفور', 'gold'], ['ribbon', 'silk', 'شريطة حرير', 'blush']];
  const [keys, setKeys] = useState([1, 1, 1, 1]);
  return (
    <section className="section" id="openers" style={{ background: 'linear-gradient(180deg,var(--night),var(--night2))' }}>
      <div className="wrap">
        <h2 className="h2">أول لمسة من الضيف،<br />بتفتح الفرحة.</h2>
        <p className="lead">كل دعوة بتبدأ بلحظة فتح. المسوها وجرّبوا بنفسكم.</p>
        <div className="hm-openers">
          {items.map(([k, d, label, seal], i) => (
            <div key={k} className="hm-op">
              <div className="hm-op__card">
                <Invitation design={d} occ={k === 'ribbon' ? 'engage' : 'wedding'} n1={tr(k === 'ribbon' ? 'مريم' : 'سلمى')} n2={tr(k === 'ribbon' ? 'يوسف' : 'آدم')} lang={LANG} time="" small />
                <Opener key={keys[i]} kind={k} seal={seal} title={t('المسوها', 'Tap it')} lang={LANG} />
              </div>
              <div className="hm-op__cap"><b>{label}</b><button type="button" className="btn btn--ghost btn--sm" onClick={() => setKeys(keys.map((v, j) => (j === i ? v + 1 : v)))}><Icon n="repeat" size={16} />تاني</button></div>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}

/* ---------- live demo of the guest page ---------- */
// a Gulf visitor (a Gulf market page, or a Gulf time zone) tries a wedding on a design of their own country
const LIVE_DEMO = { sa: 'najdi', kw: 'pearl_sea', ae: 'talli', gulf: 'girih' };
function LiveDemo() {
  const ref = useRef();
  const vis = useInView(ref, '200px');
  const feats = [['music', 'موسيقى', 'بتبدأ أول ما الضيف يفتح.'], ['cal', 'برنامج اليوم', 'كتب الكتاب والزفّة والعشا.'], ['pin', 'خريطة جوه الدعوة', 'ضغطة والضيف يوصل.'], ['clock', 'عدّاد وتاريخ هجري', 'شغال بالثانية.'], ['check', 'الرد في ضغطتين', 'ومعاه عدد المرافقين.'], ['gift', 'قايمة هدايا', 'محدش يكرر هدية.'], ['photo', 'ألبوم وتهاني', 'صور ورسايل صوتية من الضيوف.'], ['chat', 'مساعد للأسئلة', 'الدريس كود والباركينج.']];
  return (
    <section className="section" id="how" ref={ref} style={{ background: 'radial-gradient(700px 500px at 80% 50%,rgba(255,46,136,.14),transparent 70%),var(--night2)' }}>
      <div className="wrap hm-split hm-split--demo">
        <div>
          <h2 className="h2">جرّبوا الدعوة<br />زي الضيف بالظبط.</h2>
          <p className="lead">دي دعوة حقيقية شغالة. افتحوها، اقروا التفاصيل، وردّوا عليها من جوه الموبايل.</p>
          <ul className="hm-feats">{feats.map(([ic, t, s]) => <li key={t}><Icon n={ic} size={24} color="var(--gold)" sw={1.8} /><span><b>{t}</b>{s}</span></li>)}</ul>
          <a className="btn btn--ghost" href="/i" target="_blank" rel="noopener" style={{ marginTop: 26 }}><Icon n="eye" size={18} />افتحها في صفحة لوحدها</a>
        </div>
        <div className="hm-demo"><div className="phone"><div className="phone__scr">{vis ? <iframe title="دعوة تقدروا تجربوها" src={`/i?demo=${LIVE_DEMO[homeStyle()] || 'velvet'}${EN ? '&lang=en' : ''}`} loading="lazy" allow="autoplay" /> : null}</div></div></div>
      </div>
    </section>
  );
}

/* ---------- everything in one package ---------- */
function Everything() {
  const cards = [
    ['photo', 'ألبوم الضيوف وشاشة القاعة', 'الضيوف بيرفعوا صورهم ورسايل صوتية من موبايلاتهم، والصور بتظهر لايف على شاشة في القاعة.'],
    ['qr', 'كود دخول لكل ضيف', 'اللي على الباب بيمسح الكود بكاميرا الموبايل، والحضور بيتسجّل لحظة بلحظة.'],
    ['chart', 'داشبورد لايف', 'مين فتح، مين رد، الفتحة جت من واتساب ولا إنستجرام ولا تيك توك، وضيوفك فاتحين من أنهي مدينة. وكل رد بيوصلك تنبيه على موبايلك.'],
    ['chat', 'مساعد بيرد على الضيوف', 'الدريس كود، الباركينج، الأطفال. الضيف يسأل جوه الدعوة وياخد الرد على طول.'],
    ['send', 'واتساب باسم كل ضيف', 'رسالة باسمه ولينكه الخاص، وتذكير بضغطة للي مردّوش، وتفكير بالميعاد والمكان قبلها بيوم.'],
    ['card', 'تقرير بعد الفرح', 'مين أكد ومين حضر فعلًا، جاهز تطبعه أو تنزّله.']
  ];
  return (
    <section className="section" id="all" style={{ background: 'radial-gradient(800px 500px at 85% 20%,rgba(255,197,61,.1),transparent 70%),var(--night)' }}>
      <div className="wrap">
        <h2 className="h2">كل اللي عند غيرنا متفرّق،<br />عندنا في دعوة واحدة.</h2>
        <p className="lead">من غير باقات متقطعة ولا عدد ضيوف محدود. دعوة واحدة فيها كل حاجة، بسعر واحد.</p>
        <div className="hm-every">{cards.map(([ic, t, s]) => <div key={t} className="hm-every__c"><Icon n={ic} size={28} color="var(--gold)" sw={1.8} /><h3>{t}</h3><p>{s}</p></div>)}</div>
        <ul className="hm-trust">
          <li><Icon n="lock" size={18} />كل تحويل بيتراجع بإيد بني آدم قبل التفعيل</li>
          <li><Icon n="repeat" size={18} />لو الدعوة متفعّلتش، فلوسك بترجع</li>
          <li><Icon n="users" size={18} />بيانات ضيوفك مش بتتباع ولا بتتشارك</li>
          <li><Icon n="chat" size={18} />دعم على واتساب لو احتجت مساعدة</li>
        </ul>
      </div>
    </section>
  );
}

/* ---------- host journey ---------- */
const JOURNEY = [
  ['ابعتوها لكل ضيف باسمه', 'رسالة واتساب لكل واحد، فيها لينك عليه اسمه. من غير جروبات ولا صور بتتلف.'],
  ['الردود بتتعدّ لوحدها', 'جاي، يمكن، أو مش هيقدر. وكل ضيف بيكتب معاه كام، فالعدد بيبقى مظبوط.'],
  ['فكّروا اللي لسه مردّش', 'بضغطة واحدة يوصلهم تفكير، كل واحد باسمه.'],
  ['على الباب، كود لكل ضيف', 'اللي على الباب بيمسح الكود، وانتو شايفين القاعة بتتملي لحظة بلحظة.'],
  ['صور الفرح من موبايلات الضيوف', 'كل ضيف يرفع صوره في ألبوم واحد، ويفضل معاكم بعد الفرح.']
];
function Journey() {
  const [i, setI] = useState(0);
  const [auto, setAuto] = useState(true);
  const [reminded, setReminded] = useState(false);
  const qr = useMemo(() => qrPath('T:demo:g0'), []);
  const photos = useMemo(() => { const r = seeded(60, 4); const pal = [['#3B1C86', '#FF6B8B'], ['#FF9A62', '#C2185B'], ['#1E3A8A', '#9B7BFF'], ['#7A1F5C', '#FFB067'], ['#0F5B4E', '#E9B44C'], ['#2A1670', '#38E0C2']]; return Array.from({ length: 12 }, (_, k) => { const c = pal[k % 6]; return `radial-gradient(circle at ${15 + r[k] * 70}% ${15 + r[k + 12] * 70}%,rgba(255,236,190,.95) 0 7%,transparent 8%),radial-gradient(circle at ${15 + r[k + 24] * 70}% ${15 + r[k + 36] * 70}%,rgba(255,255,255,.75) 0 5%,transparent 6%),linear-gradient(${Math.round(r[k + 48] * 360)}deg,${c[0]},${c[1]})`; }); }, []);
  useEffect(() => { if (!auto || reduceMotion()) return undefined; const t = setInterval(() => setI((x) => (x + 1) % 5), 5000); return () => clearInterval(t); }, [auto]);
  const pick = (k) => { setI(k); setAuto(false); setTimeout(() => setAuto(true), 15000); };
  const guests = [['م', 'خالتو منى', 1], ['ع', 'عمرو وهبة', 1.5], ['د', 'دينا وجوزها', 2], ['ص', 'عم صلاح', 2.5], ['م', 'مروة صاحبة سلمى', 3]];
  return (
    <section className="section" style={{ background: 'radial-gradient(800px 500px at 15% 60%,rgba(124,58,237,.2),transparent 70%),var(--night)' }}>
      <div className="wrap">
        <h2 className="h2">من أول رسالة،<br />لحد آخر صورة.</h2>
        <p className="lead">طلّة بتمشي مع دعوتكم خطوة بخطوة، وانتو متابعين كل حاجة من موبايلكم.</p>
        <div className="hm-journey">
          <ol className="hm-steps">
            {JOURNEY.map(([t, s], k) => (
              <li key={t}><button type="button" aria-pressed={i === k} className={i === k ? 'on' : ''} onClick={() => pick(k)}>
                <span className="hm-num">{arNum(k + 1)}</span><span><b>{t}</b><small>{s}</small></span>
                {i === k && auto && <span className="hm-prog" />}
              </button></li>
            ))}
          </ol>
          <div className="hm-jphone"><div className="phone"><div className="phone__scr hm-app">
            {i === 0 && <div className="hm-a">
              <div className="hm-a__head"><small>إرسال الدعوة</small><b>فرح سلمى وآدم</b><span className="hm-bar"><i style={{ width: '84%' }} /></span><small>اتبعتت لـ 118 من 140 ضيف</small></div>
              <div className="hm-bubble">أهلًا يا خالتو منى، دي دعوة فرح سلمى وآدم. افتحيها من هنا:<br /><span dir="ltr">…/salma-adam/mona</span></div>
              {guests.map(([ini, n, t], k) => <div key={k} className="hm-g" style={{ animationDelay: 0.4 + k * 0.2 + 's' }}><span className="hm-av">{ini}</span><b>{n}</b><svg viewBox="0 0 28 24" width="24" height="20" style={{ animationDelay: t + 's' }} className="hm-tick" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round"><path d="M2 13l5 5L18 6" /><path d="M11 17l1 1L23 6" /></svg></div>)}
            </div>}
            {i === 1 && <div className="hm-a hm-pad">
              <small className="hm-k">الردود لحد دلوقتي</small>
              <p className="hm-kpi">96 <small>هيحضروا</small></p>
              <div className="hm-seg"><span style={{ flex: 96, background: '#FFB800' }} /><span style={{ flex: 14, background: '#9B7BFF' }} /><span style={{ flex: 8, background: '#D6CCF0' }} /></div>
              {[['ع', 'عمرو', 'ردّ: جاي، ومعاه 1', 'دلوقتي'], ['د', 'دينا', 'ردّت: يمكن', 'من 5 دقايق'], ['ص', 'عم صلاح', 'ردّ: جاي، ومعاه 3', 'من ساعة']].map(([a1, n, s, t], k) => <div key={k} className="hm-rsvp" style={{ animationDelay: 0.5 + k * 0.3 + 's' }}><span className="hm-av">{a1}</span><span><b>{n}</b> {s}</span><small>{t}</small></div>)}
            </div>}
            {i === 2 && <div className="hm-a hm-pad">
              <small className="hm-k">لسه مردّوش</small><p className="hm-kpi">18</p>
              <button type="button" className="btn btn--dark btn--block" onClick={() => { setReminded(true); setAuto(false); setTimeout(() => setReminded(false), 6000); }}><Icon n="send" size={18} color="var(--gold)" />{reminded ? 'اتبعت التفكير' : 'ابعتلهم تفكير'}</button>
              {reminded && <div className="hm-ok">وصلهم تفكير على واتساب، كل واحد باسمه.</div>}
              <small className="hm-k" style={{ marginTop: 12 }}>جرّبوا تدوسوا على الزرار.</small>
            </div>}
            {i === 3 && <div className="hm-a hm-pad hm-darkapp">
              <small>وضع الباب</small><b style={{ fontSize: 18 }}>امسح كود الضيف</b>
              <div className="hm-qr"><svg viewBox={`0 0 ${qr.size} ${qr.size}`} shapeRendering="crispEdges"><path d={qr.d} fill="#140A33" /></svg><span className="hm-scan" /></div>
              <div className="hm-ok hm-ok--gold"><Icon n="check" size={18} sw={2.6} />عمرو وصل، ومعاه 1</div>
              <div className="hm-row"><span>في القاعة دلوقتي</span><b>71 من 96</b></div>
            </div>}
            {i === 4 && <div className="hm-a hm-pad">
              <small className="hm-k">ألبوم الفرح</small><b style={{ fontSize: 18 }}>248 صورة من 63 ضيف</b>
              <div className="hm-photos">{photos.map((bg, k) => <span key={k} style={{ background: bg, animationDelay: 0.15 + k * 0.1 + 's' }} />)}</div>
            </div>}
          </div></div></div>
        </div>
      </div>
    </section>
  );
}

/* ---------- websites teaser ---------- */
function Sites() {
  return (
    <section className="section" style={{ background: 'radial-gradient(800px 520px at 85% 25%,rgba(56,224,194,.12),transparent 70%),linear-gradient(180deg,var(--night),var(--night2))' }}>
      <div className="wrap hm-split">
        <div>
          <h2 className="h2">ومش بس دعوات.<br />موقعك من حسابك، في دقيقة.</h2>
          <p className="lead">حط لينك حسابك على إنستجرام أو تيك توك، وطلّة تبني موقع بصورك وشغلك وزرار واتساب. ليك أو لشغلك.</p>
          <div className="hm-ctas"><a className="btn btn--gold" href="/sites">اعرف أكتر عن المواقع</a></div>
        </div>
        <a className="hm-sitecard" href="/sites" aria-label="المواقع">
          <span className="hm-sitecard__bar"><i /><i /><i /><em>talla › noor.bakes</em></span>
          <span className="hm-sitecard__body"><span className="hm-sitecard__av">ن</span><span><b>حلويات نور</b><small>تورت وحلويات بيتي. الأوردرات قبلها بيومين.</small></span></span>
          <span className="hm-sitecard__grid">{['#F8C8D8', '#F3D9B1', '#FFE6C7', '#E7D3F5', '#FCE1E4', '#E3F2DA'].map((c) => <i key={c} style={{ background: `radial-gradient(circle at 50% 56%,#C2185B 0 14%,transparent 15%),radial-gradient(circle at 50% 60%,#fff 0 27%,transparent 28%),linear-gradient(160deg,${c},#fff)` }} />)}</span>
          <span className="hm-sitecard__btn"><Icon n="chat" size={18} />اطلب على واتساب</span>
        </a>
      </div>
    </section>
  );
}

/* ---------- pricing ---------- */
export const PACKAGES = [
  { id: 'full', name: 'الكاملة', sub: 'كل مزايا الدعوة، وضيوف من غير حد', add: [] },
  { id: 'vip', name: 'المميّزة', sub: 'الكاملة، وفريقنا بيكلّم ضيوفكم', add: ['vip'], hl: true },
  { id: 'royal', name: 'الملكية', sub: 'كل حاجة، ومصمم بيرسم دعوتكم مخصوص', add: ['custom', 'vip', 'video', 'domain'] }
];

// what each package has, row by row: true = included, an add-on id = can be added for its price
const CMP = [
  ['الدعوة', [[INCLUDED[0][1], true, true, true], [INCLUDED[1][1], true, true, true], [INCLUDED[13][1], true, true, true], [INCLUDED[12][1], true, true, true], [INCLUDED[11][1], true, true, true]]],
  ['الضيوف والردود', [[INCLUDED[2][1], true, true, true], [INCLUDED[4][1], true, true, true], [INCLUDED[3][1], true, true, true], [INCLUDED[16][1], true, true, true], [INCLUDED[15][1], true, true, true], [INCLUDED[9][1], true, true, true], [INCLUDED[8][1], true, true, true]]],
  ['يوم المناسبة', [[INCLUDED[5][1], true, true, true], [INCLUDED[6][1], true, true, true], [INCLUDED[7][1], true, true, true]]],
  ['المتابعة', [[INCLUDED[10][1], true, true, true], [INCLUDED[14][1], true, true, true], ['فريق بيتصل باللي مردّوش ويأكد حضورهم', 'vip', true, true]]],
  ['معمول مخصوص ليكم', [['تصميم مخصوص من مصمم، على ذوقكم', 'custom', 'custom', true], ['فيديو دعوة للستوري بالموسيقى', 'video', 'video', true], ['لينك باسمكم لمدة سنة', 'domain', 'domain', true]]]
];

function Compare({ m, sum }) {
  const price = (id) => (m.C.sym || '') + m.fmt(m.val(ADDONS.find((a) => a.id === id).p));
  return (
    <div className="hm-cmp" id="compare">
      <h3 className="h3">قارنوا الباقات.</h3>
      <p className="lead">كل باقة فيها كل اللي في اللي قبلها، وزيادة. العلامة يعني الميزة جوه الباقة، والرقم يعني تقدروا تضيفوها لوحدها بالسعر ده.</p>
      <div className="hm-cmp__wrap" role="region" aria-label="مقارنة الباقات" tabIndex={0}>
        <table>
          <colgroup><col className="hm-cmp__f" /><col /><col className="hl" /><col /></colgroup>
          <thead><tr><th scope="col"><span className="ak-sr">الميزة</span></th>{PACKAGES.map((k) => <th key={k.id} scope="col" className={k.hl ? 'hl' : ''}>{k.name}<small>{(m.C.sym || '') + m.fmt(sum(k.add))} {m.unit}</small></th>)}</tr></thead>
          <tbody>
            {CMP.map(([g, rows]) => (
              <React.Fragment key={g}>
                <tr className="hm-cmp__g"><th colSpan={4} scope="colgroup">{g}</th></tr>
                {rows.map(([label, ...cells]) => (
                  <tr key={label}>
                    <th scope="row">{label}</th>
                    {cells.map((c, i) => <td key={i} className={PACKAGES[i].hl ? 'hl' : ''}>{c === true ? <Icon n="check" size={20} sw={2.6} color={PACKAGES[i].hl ? 'var(--gold)' : 'var(--mint)'} /> : <span className="hm-cmp__add" dir="ltr">+{price(c)}</span>}<span className="ak-sr">{c === true ? 'موجودة' : 'إضافة'}</span></td>)}
                  </tr>
                ))}
              </React.Fragment>
            ))}
          </tbody>
        </table>
      </div>
      <p className="dim hm-cmp__note">الأسعار بعملة بلدك، ودفعة واحدة للمناسبة. والضيوف من غير حد في كل الباقات.</p>
    </div>
  );
}

function Pricing() {
  const [cur] = useCur();
  const [add, setAdd] = useState([]);
  const m = money(cur);
  const sum = (ids) => m.val(PRICES.inv) + ADDONS.filter((a) => ids.includes(a.id)).reduce((t, a) => t + m.val(a.p), 0);
  const chosen = ADDONS.filter((a) => add.includes(a.id));
  const total = sum(add);
  const feats = {
    full: { plus: INCLUDED.slice(0, 5).map(([, x]) => x) },
    vip: { base: 'كل اللي في الكاملة', plus: ['فريق بيتصل باللي مردّوش ويأكد حضورهم', 'تقرير الحضور بيوصلكم من الفريق', 'متابعة لحد يوم المناسبة'] },
    royal: { base: 'كل اللي في المميّزة', plus: ['تصميم مخصوص من مصمم، على ذوقكم', 'فيديو دعوة للستوري بالموسيقى', 'لينك باسمكم لمدة سنة'] }
  };
  const sites = [
    ['موقع شخصي', 'عرّف بنفسك وبشغلك، بلينك واحد.', PRICES.per, ['معرض صورك وفيديوهاتك', 'فيديوهاتك من تيك توك وإنستجرام جوه الموقع', 'زرار واتساب ولينك باسمك']],
    ['موقع لشغلك', 'مكان واحد عملاءك يلاقوك فيه ويطلبوا منه.', PRICES.biz, ['خدماتك وأسعارك ومواعيدك', 'زرار طلب على واتساب', 'صور وفيديوهات شغلك، ودومين باسمك']]
  ];
  return (
    <section className="section" id="pricing" style={{ background: 'linear-gradient(180deg,var(--night2),var(--night))' }}>
      <div className="wrap">
        <h2 className="h2">باقات الدعوات.</h2>
        <p className="lead">تلات باقات بدفعة واحدة لكل مناسبة، والضيوف من غير حد في كلهم. السعر بيظهر بعملة بلدك.</p>
        <div className="grid3 hm-plans">
          {PACKAGES.map((k) => (
            <div key={k.id} className={'hm-plan' + (k.hl ? ' hl' : '')}>
              {k.hl && <span className="badge" style={{ background: 'var(--gold)', color: 'var(--night)' }}>ننصح بيها</span>}
              <h3>{k.name}</h3><p className="dim">{k.sub}</p>
              <p className="hm-price" key={cur}><b>{(m.C.sym || '') + m.fmt(sum(k.add))}</b><span>{m.unit}</span></p>
              {saleOn() && <p className="hm-was"><s>{(m.C.sym || '') + m.fmt(m.val(FULL.inv) + k.add.reduce((t2, id) => t2 + m.val(FULL[id]), 0))} {m.unit}</s><em>خصم ٥٠٪</em></p>}
              <p className="dim" style={{ fontSize: 14, margin: 0 }}>للمناسبة، دفعة واحدة</p>
              <ul>
                {feats[k.id].base && <li className="hm-plan__base"><Icon n="check" size={18} sw={2.4} color={k.hl ? 'var(--gold)' : 'var(--mint)'} />{feats[k.id].base}</li>}
                {feats[k.id].base && <li className="hm-plan__plus">وزيادة عليها:</li>}
                {feats[k.id].plus.map((x) => <li key={x}><Icon n={feats[k.id].base ? 'plus' : 'check'} size={18} sw={2.4} color={k.hl ? 'var(--gold)' : 'var(--mint)'} />{x}</li>)}
                {k.id === 'full' && <li className="hm-plan__more"><a href="#compare">و12 ميزة تانية جوه الباقة</a></li>}
              </ul>
              <a className={'btn btn--block ' + (k.hl ? 'btn--gold' : 'btn--ghost')} href={'/create' + (k.id === 'full' ? '' : '?pkg=' + k.id)}>ابدأ بالباقة دي</a>
            </div>
          ))}
        </div>
        <Compare m={m} sum={sum} />
        <h2 className="h2" style={{ marginTop: 72 }}>باقات المواقع.</h2>
        <p className="lead">موقعك بفيديوهاتك وصورك، باشتراك سنوي وتبنيه ببلاش الأول.</p>
        <div className="grid2 hm-plans">
          {sites.map(([t2, s2, p2, f2]) => (
            <div key={t2} className="hm-plan">
              <h3>{t2}</h3><p className="dim">{s2}</p>
              <p className="hm-price" key={cur}><b>{m.big(p2)}</b><span>{m.unit}</span></p>{saleOn() && <p className="hm-was"><s>{m.big(p2 === PRICES.per ? FULL.per : FULL.biz)} {m.unit}</s><em>خصم ٥٠٪</em></p>}
              <p className="dim" style={{ fontSize: 14, margin: 0 }}>في السنة</p>
              <ul>{f2.map((x) => <li key={x}><Icon n="check" size={18} sw={2.4} color="var(--mint)" />{x}</li>)}</ul>
              <a className="btn btn--block btn--ghost" href="/sites">ابني موقعك</a>
            </div>
          ))}
        </div>
        <div className="hm-addwrap">
          <div>
            <h3 className="h3">أو ركّبوا باقتكم<br />بنفسكم.</h3>
            <p className="lead">ابدأوا بالكاملة، وضيفوا اللي محتاجينه بس.</p>
            <div className="hm-addons">
              {ADDONS.map((a) => { const on = add.includes(a.id); return (
                <button key={a.id} type="button" className={'cr-addon' + (on ? ' on' : '')} aria-pressed={on} onClick={() => setAdd(on ? add.filter((x) => x !== a.id) : [...add, a.id])}>
                  <Icon n={a.icon} size={22} /><span><b>{a.title}</b><small>{a.desc}</small></span><em>+{m.str(m.val(a.p))}</em>
                </button>); })}
            </div>
          </div>
          <aside className="hm-total" aria-label="حساب دعوتكم">
            <p className="dim" style={{ margin: 0 }}>دعوتكم</p>
            <div className="hm-line"><span>الباقة الكاملة</span><b>{m.str(m.val(PRICES.inv))}</b></div>
            {chosen.map((a) => <div className="hm-line" key={a.id} style={{ animation: 'rise .35s ease both' }}><span>{a.title}</span><b>{m.str(m.val(a.p))}</b></div>)}
            <div className="hm-line hm-line--total"><span>الإجمالي</span><b key={total}>{m.str(total)}</b></div>
            <a className="btn btn--dark btn--block" href={'/create' + (add.length ? '?add=' + add.join(',') : '')}>ابدأ دعوتك</a>
            <p style={{ fontSize: 13, margin: '10px 0 0', color: '#5B4A8B' }}>بتبنوا الدعوة الأول ببلاش، والدفع لما تنشروا.</p>
          </aside>
        </div>
      </div>
    </section>
  );
}

/* ---------- where we work ---------- */
const WHERE = [['🇪🇬', 'مصر', 'بالجنيه', '/'], ['🇸🇦', 'السعودية', 'بالريال', '/sa'], ['🇦🇪', 'الإمارات', 'بالدرهم', '/ae'], ['🇰🇼', 'الكويت', 'بالدينار', '/kw'], ['🇶🇦', 'قطر', 'بالريال', '/qa'], ['🇴🇲', 'عُمان', 'بالريال', '/om'], ['🇧🇭', 'البحرين', 'بالدينار', '/bh'], ['🇪🇺', 'أوروبا', 'باليورو والإسترليني', '/?lang=en']];
function Markets() {
  return (
    <section className="section hm-where" id="where">
      <div className="wrap">
        <h2 className="h2">من مصر للخليج وأوروبا.</h2>
        <p className="lead">بنشتغل مع عملاء في كل البلاد دي. السعر بيظهرلك بعملة بلدك، والدعوة بالعربي أو بالإنجليزي، والدفع من أي بلد. وضيوفك يفتحوا الدعوة من أي حتة في العالم.</p>
        <div className="hm-where__list">
          {WHERE.map(([f, n, c, h]) => <a key={n} className="hm-where__i" href={h}><span className="hm-where__f" aria-hidden="true">{f}</span><b>{n}</b><small>{c}</small></a>)}
        </div>
      </div>
    </section>
  );
}

/* ---------- partners teaser ---------- */
function Partners() {
  return (
    <section className="section" style={{ background: 'radial-gradient(800px 520px at 15% 45%,rgba(255,197,61,.1),transparent 70%),var(--night)' }}>
      <div className="wrap hm-split">
        <div>
          <h2 className="h2">شغّال في الأفراح؟<br />كل عميل بتبعته بيكسّبك.</h2>
          <p className="lead">لمنظمي الأفراح، المصورين، القاعات، وصنّاع المحتوى، في مصر وبرّه. لينك وكود باسمك، ونسبة من كل طلب بييجي من عندك.</p>
          <div className="hm-ctas"><a className="btn btn--gold" href="/partners">انضم للشركاء</a></div>
        </div>
        <ul className="hm-pts">
          <li><span>20%</span><p><b>من كل طلب بكودك أو لينكك</b>بتتحسب على اللي العميل دفعه، وتبان في لوحتك على طول.</p></li>
          <li><span>10%</span><p><b>من مبيعات الشركاء اللي تضيفهم</b>مصور شغال معاك أو قاعة، وهما بياخدوا نسبتهم كاملة.</p></li>
          <li><span><Icon n="repeat" size={24} /></span><p><b>نسبتك بتتجدد مع المواقع</b>كل ما عميل يجدّد موقعه، نسبتك بتنزل تاني.</p></li>
        </ul>
      </div>
    </section>
  );
}

/* ---------- FAQ ---------- */
const FAQ = [
  ['الضيف محتاج ينزّل أبلكيشن؟', 'لأ. الدعوة بتتفتح من أي موبايل، من لينك واتساب عادي.'],
  ['أقدر أعدّل الدعوة بعد ما أنشرها؟', 'أيوه، في أي وقت، وعلى نفس اللينك. ولو الميعاد أو المكان اتغيّر أو المناسبة اتأجلت، الدعوة بتقول كده لأي حد يفتحها، وبنجهّزلكم رسالة واتساب باسم كل ضيف.'],
  ['بدفع إمتى، وإزاي؟', 'بتبنوا الدعوة كاملة وتشوفوها ببلاش. لما تحبوا تنشروا، بتحوّلوا بإنستاباي أو فودافون كاش وترفعوا صورة التحويل، وبنفعّل الدعوة بعد ما نراجعه.'],
  ['فيه موسيقى؟', 'أيوه. اختاروا من مكتبتنا (بيانو، طرب، زفّة، فالس) أو ارفعوا أغنيتكم انتو، وبتشتغل أول ما الضيف يفتح الدعوة.'],
  ['أقدر أخفي اسم العروسة؟', 'أيوه، بضغطة. الدعوة بتظهر باسم العريس بس.'],
  ['بتشتغلوا برّه مصر؟', 'أيوه. طلّة شغالة في مصر والخليج وأي مكان، والسعر بيظهر بعملة بلدك. وضيوفكم يفتحوا الدعوة من أي بلد.'],
  ['لو الضيف جاي ومعاه حد؟', 'بيكتب عدد اللي معاه وهو بيرد، فالعدد اللي عندكم بيبقى مظبوط.'],
  ['إيه الفرق بين الدعوة والموقع؟', 'الدعوة لمناسبة واحدة، وبتدفعوها مرة واحدة. الموقع ليك أو لشغلك، وبيتجدد كل سنة.'],
  ['بعد الفرح الدعوة بتروح فين؟', 'بتفضل شغالة بألبوم الصور والتهاني اللي الضيوف رفعوها، وعندكم تقرير الحضور كامل.']
];
function Faq() {
  const [open, setOpen] = useState(0);
  return (
    <section className="section" id="faq" style={{ background: 'linear-gradient(180deg,var(--night),var(--night2))' }}>
      <div className="wrap" style={{ maxWidth: 860 }}>
        <h2 className="h2" style={{ textAlign: 'center' }}>أسئلة بتتسأل كتير.</h2>
        <div className="hm-faq">
          {FAQ.map(([q, a], i) => (
            <div key={q} className={'hm-q' + (open === i ? ' on' : '')}>
              <h3><button type="button" aria-expanded={open === i} onClick={() => setOpen(open === i ? -1 : i)}><span>{q}</span><Icon n="plus" size={22} color="var(--gold)" /></button></h3>
              <div className="hm-a2"><div><p>{a}</p></div></div>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}

/* ---------- final call with fireworks ---------- */
function useFireworks(ref) {
  const api = useRef({});
  useEffect(() => {
    const cv = ref.current; if (!cv || reduceMotion()) return undefined;
    const ctx = cv.getContext('2d'); const parts = []; let W = 0, H = 0, raf, vis = false;
    const resize = () => { const r = cv.getBoundingClientRect(); const dpr = Math.min(2, window.devicePixelRatio || 1); cv.width = r.width * dpr; cv.height = r.height * dpr; ctx.setTransform(dpr, 0, 0, dpr, 0, 0); W = r.width; H = r.height; };
    resize(); window.addEventListener('resize', resize);
    const cols = ['#FFC53D', '#FF2E88', '#FFF4E6', '#B79CFF', '#38E0C2'];
    const burst = (x, y) => { const c = cols[Math.floor(Math.random() * 5)]; for (let i = 0; i < 56; i++) { const a = (Math.PI * 2 * i) / 56 + Math.random() * 0.2; const s = 1.4 + Math.random() * 3.4; parts.push({ x, y, px: x, py: y, vx: Math.cos(a) * s, vy: Math.sin(a) * s, life: 1, c }); } };
    api.current.burst = (n = 3) => { for (let k = 0; k < n; k++) setTimeout(() => burst(W * (0.2 + Math.random() * 0.6), H * (0.15 + Math.random() * 0.35)), k * 260); };
    let acc = 900, last = 0;
    const loop = (t) => {
      raf = requestAnimationFrame(loop); const dt = Math.min(50, t - (last || t)); last = t;
      if (vis) { acc += dt; if (acc > 1300) { acc = 0; burst(W * (0.12 + Math.random() * 0.76), H * (0.14 + Math.random() * 0.32)); } }
      ctx.clearRect(0, 0, W, H); ctx.globalCompositeOperation = 'lighter'; ctx.lineCap = 'round';
      for (let i = parts.length - 1; i >= 0; i--) { const p = parts[i]; p.px = p.x; p.py = p.y; p.x += p.vx; p.y += p.vy; p.vy += 0.035; p.vx *= 0.986; p.vy *= 0.986; p.life -= 0.011; if (p.life <= 0) { parts.splice(i, 1); continue; } ctx.globalAlpha = p.life; ctx.strokeStyle = p.c; ctx.lineWidth = 2.2; ctx.beginPath(); ctx.moveTo(p.px, p.py); ctx.lineTo(p.x, p.y); ctx.stroke(); }
      ctx.globalAlpha = 1; ctx.globalCompositeOperation = 'source-over';
    };
    raf = requestAnimationFrame(loop);
    const io = new IntersectionObserver(([e]) => { vis = e.isIntersecting; }); io.observe(cv);
    return () => { cancelAnimationFrame(raf); io.disconnect(); window.removeEventListener('resize', resize); };
  }, []);
  return api;
}
function Final() {
  const ref = useRef();
  const fw = useFireworks(ref);
  return (
    <section className="section hm-final" id="start">
      <canvas ref={ref} aria-hidden="true" />
      <div className="wrap" style={{ position: 'relative', textAlign: 'center' }}>
        <h2 className="h1" style={{ lineHeight: 1.4, textShadow: '0 0 44px rgba(255,197,61,.4)' }}>يلا نعمل<br />طلّتكم؟</h2>
        <p className="lead" style={{ margin: '34px auto 0' }}>ابنوا الدعوة كاملة النهارده ببلاش، وشوفوها زي ما ضيوفكم هيشوفوها. وادفعوا بس لما تنشروا.</p>
        <div className="hm-ctas" style={{ justifyContent: 'center' }}>
          <a className="btn btn--gold btn--lg" href="/create">ابدأ دعوتك ببلاش</a>
          <button type="button" className="btn btn--ghost btn--lg" onClick={() => fw.current.burst && fw.current.burst(3)}><Icon n="spark" size={20} color="var(--gold)" />ولّعوها</button>
        </div>
      </div>
    </section>
  );
}

function App() {
  return (
    <Page current="/">
      <Hero />
      <Designs />
      <Openers />
      <LiveDemo />
      <Everything />
      <Journey />
      <Sites />
      <Markets />
      <Pricing />
      <Partners />
      <Faq />
      <Final />
    </Page>
  );
}

const root = createRoot(document.getElementById('app'));
root.render(<App />);
loadDesigns().then((ok) => ok && root.render(<App />));
