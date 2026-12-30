import React, { useEffect, useMemo, useRef, useState } from 'react';
import { createRoot } from 'react-dom/client';
import { Invitation, PhoneScreen, Icon, Mark, HelpButton, HELP_URL, useToast, copyText, ADDONS, INCLUDED, PRICES, money, useCur, saleOn, FULL, ColorChips } from './components.jsx';
import { LINES, MESSAGES, TAGS } from './wording.js';
import { OCCASIONS, DESIGNS, OPENERS, MUSIC, FAQ_IDEAS, HIDDEN, designsFor, stylesFor, colorsFor, designCount, occById, designById, musicFor, musicForDesign, musicUrl, loadDesigns, homeStyle, styleOf, artOf, arNum } from './designs.js';
import { blankInvite, getInvite, saveInvite, submitInvite, pushContent, setPreview, newId, streamOk, fixStream, platformOf, STAY_MAX, telOf } from './store.js';
import { api, getConfig, initPixels, track, shrinkImage, errText, savedRef, saveRef, clearRef, hit } from './api.js';
import { t, EN } from './i18n.js';
import { FAV_MAX, voteLink, voteTitle } from './votelink.js';
import { AlertsAfterPay } from './hostalerts.jsx';
import { ASK_IDEAS, ASK_MAX, OPT_MAX, YES_NO } from './asks.js';
import { Moves } from './newskit.jsx';
import { newsOf, onHold } from './news.js';
import { PARTY_COLORS, WEAR_MAX, AVOID_MAX, NAME_MAX, colorsOf, colorName, autoName } from './partycolors.js';

const STEPS = ['المناسبة', 'الأسامي', 'التصميم', 'التفاصيل', 'الدفع والنشر'];
const OCC_ICON = { wedding: 'heart', engage: 'spark', katb: 'edit', henna: 'spark', sebou: 'gift', bday: 'gift', grad: 'user', gather: 'users' };
const GULF_ST = ['sa', 'kw', 'ae', 'gulf'];
const FONTS = [['', 'خط التصميم'], ['ruqaa', 'رقعة'], ['naskh', 'نسخ'], ['modern', 'حديث']];

function initial() {
  const q = new URLSearchParams(location.search);
  const id = q.get('id');
  const ex = id && getInvite(id);
  const pick = q.get('design') && DESIGNS.some((d) => d.id === q.get('design')) ? designById(q.get('design')) : null;
  // a pick sent back from the "which design is nicer?" link reopens this draft on that design (never one already paid for)
  if (ex && pick && (!ex.status || ex.status === 'draft')) return [{ ...ex, design: pick.id, opener: pick.opener, ...(ex.music !== 'custom' ? { music: musicForDesign(pick, ex.occ) } : {}) }, 2];
  if (ex) return [ex, q.get('step') ? Number(q.get('step')) : ex.status === 'live' ? 3 : 4];
  const b = blankInvite(q.get('occ') || 'wedding');
  if (q.get('design')) { b.design = q.get('design'); b.opener = designById(b.design).opener; }
  if (q.get('n1')) b.n1 = q.get('n1');
  if (q.get('n2')) b.n2 = q.get('n2');
  if (q.get('hb') === '1') b.hideBride = true;
  const PKG = { vip: ['vip'], royal: ['custom', 'vip', 'video', 'domain'] };
  const add = PKG[q.get('pkg')] || (q.get('add') || '').split(',').filter((x) => ADDONS.some((a) => a.id === x));
  if (add.length) b.addons = add;
  return [b, q.get('design') || q.get('occ') ? 1 : 0];
}

const PKGS = [['full', 'الكاملة', [], 'كل مزايا الدعوة، وضيوف من غير حد.'], ['vip', 'المميّزة', ['vip'], 'الكاملة، وفريقنا بيتصل باللي مردّوش ويأكد حضورهم.'], ['royal', 'الملكية', ['custom', 'vip', 'video', 'domain'], 'المميّزة، ومصمم بيرسم دعوتكم مخصوص، وفيديو للستوري، ولينك باسمكم.']];
function PackagePick({ inv, upd, m }) {
  const ids = inv.addons || [];
  const key = [...ids].sort().join();
  const cur = PKGS.find(([, , a]) => [...a].sort().join() === key);
  const price = (a) => m.val(PRICES.inv) + ADDONS.filter((x) => a.includes(x.id)).reduce((t, x) => t + m.val(x.p), 0);
  return (
    <div className="cr-pkg">
      <p className="cr-label" style={{ marginTop: 0 }}>اختاروا الباقة</p>
      <div className="cr-pkg__list" role="radiogroup" aria-label="الباقة">
        {PKGS.map(([id, name, a]) => {
          const on = !!cur && cur[0] === id;
          return <button key={id} type="button" role="radio" aria-checked={on} className={'cr-pkg__i' + (on ? ' on' : '')} onClick={() => upd({ addons: a })}><b>{name}</b><span>{m.str(price(a))}</span></button>;
        })}
      </div>
      <p className="dim cr-pkg__note">{cur ? cur[3] : 'الكاملة، ومعاها الخدمات اللي اخترتوها تحت.'} <a href="/#compare" target="_blank" rel="noopener">قارنوا الباقات</a></p>
    </div>
  );
}

const card = (inv, extra = {}) => ({ design: designById(inv.design), occ: inv.occ, n1: inv.n1, n2: inv.n2, date: inv.date, time: inv.time, venue: inv.venue, lang: inv.lang === 'en' ? 'en' : 'ar', font: inv.font, still: inv.still, hideBride: inv.hideBride, line: (inv.lang === 'en' ? inv.lineEn : inv.line) || undefined, ...extra });

function Wording({ items, lang, value, onPick }) {
  const en = lang === 'en';
  const [tag, setTag] = useState('all');
  const tags = ['all', ...new Set(items.map(([k]) => k))];
  const shown = items.filter(([k]) => tag === 'all' || k === tag);
  return (
    <div className="cr-words">
      {!en && <div className="chips">{tags.map((k) => <button key={k} type="button" className="chip chip--sm" aria-pressed={tag === k} onClick={() => setTag(k)}>{k === 'all' ? 'الكل' : TAGS[k]}</button>)}</div>}
      <div className="cr-words__list">
        {shown.map(([k, ar, eng]) => {
          const txt = en ? eng : ar;
          const on = value === txt;
          return <button key={ar} type="button" className={'cr-word' + (on ? ' on' : '')} aria-pressed={on} onClick={() => onPick(ar, eng)}><small>{TAGS[k]}</small><span translate="no" dir={en ? 'ltr' : 'rtl'}>{txt}</span></button>;
        })}
      </div>
    </div>
  );
}

function Preview({ inv, big, onFull }) {
  const d = designById(inv.design);
  return (
    <div className="cr-prev">
      <div className={'phone' + (big ? ' phone--big' : '')}>
        <PhoneScreen design={d}><Invitation {...card(inv)} /></PhoneScreen>
      </div>
      <button type="button" className="btn btn--ghost btn--sm" onClick={onFull}><Icon n="play" size={16} />افتحها كاملة زي الضيف</button>
    </div>
  );
}

function MiniPreview({ inv, onOpen }) {
  const d = designById(inv.design);
  return (
    <button type="button" className="cr-mini" onClick={onOpen} aria-label="افتح المعاينة كاملة">
      <span className="cr-mini__inv"><Invitation {...card(inv)} /></span>
      <span className="cr-mini__txt">
        <b>{d.ar}</b>
        <small>المعاينة بتتغيّر وانتو بتكتبوا.</small>
        <em><Icon n="eye" size={16} />افتحها كاملة زي الضيف</em>
      </span>
    </button>
  );
}

function Rows({ items, setItems, a, b, pa, pb, typeA = 'text', add, wideA }) {
  return (
    <div className="cr-rows">
      {items.map((it, i) => (
        <div key={i} className="cr-row">
          <input className="input" type={typeA} value={it[a] || ''} placeholder={pa} aria-label={pa} onChange={(e) => setItems(items.map((x, j) => (j === i ? { ...x, [a]: e.target.value } : x)))} style={wideA ? { flex: 1 } : { maxWidth: typeA === 'time' ? 150 : 120 }} />
          <input className="input" value={it[b] || ''} placeholder={pb} aria-label={pb} onChange={(e) => setItems(items.map((x, j) => (j === i ? { ...x, [b]: e.target.value } : x)))} />
          <button type="button" className="cr-x" aria-label="امسح" onClick={() => setItems(items.filter((_, j) => j !== i))}><Icon n="trash" size={18} /></button>
        </div>
      ))}
      <button type="button" className="btn btn--ghost btn--sm" onClick={() => setItems([...items, typeof add === 'function' ? add() : add])}><Icon n="plus" size={16} />ضيف سطر</button>
    </div>
  );
}

/* questions the hosts ask their guests in the RSVP: pick a ready one or write your own, with choices or a written answer */
function AskRows({ inv, upd }) {
  const list = inv.asks || [];
  const set = (asks) => upd({ asks });
  const edit = (i, p) => set(list.map((a, j) => (j === i ? { ...a, ...p } : a)));
  const kind = inv.lang === 'en' ? 'en' : GULF_ST.includes(homeStyle()) || GULF_ST.includes(styleOf(designById(inv.design))) ? 'gulf' : 'eg';
  const ideas = ASK_IDEAS[kind].filter(([q]) => !list.some((a) => a.q === q));
  const add = (q, o) => set([...list, { id: newId(5), q, o }]);
  return (
    <div className="cr-asks" id="asks">
      <p className="cr-label">اسألوا ضيوفكم وهما بيأكدوا (اختياري)</p>
      <p className="dim cr-hint">السؤال بيظهر للضيف مع تأكيد الحضور، والإجابات بتتعدّلكم في «دعواتي» ← «الردود»: كام فرد محتاج أوتوبيس، وكام واحد عايز فراخ.</p>
      {list.length < ASK_MAX && <div className="chips cr-asks__ideas">{ideas.map(([q, o]) => <button type="button" key={q} className="chip notr" onClick={() => add(q, o)}><Icon n="plus" size={14} />{q}</button>)}</div>}
      {list.map((a, i) => (
        <div className="cr-askq" key={a.id}>
          <div className="cr-row">
            <input className="input" value={a.q} maxLength={120} placeholder="اكتبوا السؤال" aria-label="السؤال" onChange={(e) => edit(i, { q: e.target.value })} />
            <button type="button" className="cr-x" aria-label="شيل السؤال" onClick={() => set(list.filter((_, j) => j !== i))}><Icon n="trash" size={18} /></button>
          </div>
          <div className="chips" role="group" aria-label="نوع الإجابة">
            <button type="button" className="chip chip--sm" aria-pressed={a.o.length > 0} onClick={() => !a.o.length && edit(i, { o: [...YES_NO[kind]] })}>يختار من إجابات</button>
            <button type="button" className="chip chip--sm" aria-pressed={!a.o.length} onClick={() => edit(i, { o: [] })}>يكتب إجابته</button>
          </div>
          {a.o.length > 0 && (
            <div className="cr-askq__o">
              {a.o.map((o, j) => (
                <span key={j}>
                  <input className="input" value={o} maxLength={60} placeholder={t(`إجابة ${j + 1}`, `Choice ${j + 1}`)} aria-label={t(`إجابة ${j + 1}`, `Choice ${j + 1}`)} onChange={(e) => edit(i, { o: a.o.map((x, k) => (k === j ? e.target.value : x)) })} />
                  {a.o.length > 1 && <button type="button" aria-label="شيل الإجابة" onClick={() => edit(i, { o: a.o.filter((_, k) => k !== j) })}><Icon n="close" size={14} sw={2.6} /></button>}
                </span>
              ))}
              {a.o.length < OPT_MAX && <button type="button" className="btn btn--ghost btn--sm" onClick={() => edit(i, { o: [...a.o, ''] })}><Icon n="plus" size={14} />إجابة</button>}
            </div>
          )}
        </div>
      ))}
      {list.length < ASK_MAX ? <button type="button" className="btn btn--ghost btn--sm" onClick={() => add('', ['', ''])}><Icon n="plus" size={16} />اكتبوا سؤال تاني</button> : <p className="dim cr-hint" style={{ margin: '10px 0 0' }}>أربع أسئلة كفاية عشان الضيف يرد بسرعة.</p>}
    </div>
  );
}

/* «جايين من بعيد؟»: where guests from another city or country can stay (up to STAY_MAX places: a name, a short note, a
   booking or map link, a phone) and how they get there. One folded line until the hosts open it or fill something in. */
const NO_STAY = { name: '', note: '', link: '', phone: '' };
const stayFilled = (x) => !!x && ['name', 'note', 'link', 'phone'].some((k) => String(x[k] || '').trim());
// a Gulf mobile typed without its country code still calls, but WhatsApp needs the code
const gulfLocal = (p) => /^(05\d{8}|[3569]\d{7})$/.test(telOf(p));
function FarRows({ inv, upd }) {
  const list = inv.stay || [];
  const has = list.some(stayFilled) || !!String(inv.ride || '').trim();
  const [open, setOpen] = useState(has);
  const set = (stay) => upd({ stay });
  const edit = (i, p) => set(list.map((x, j) => (j === i ? { ...x, ...p } : x)));
  if (!open && !has) {
    return (
      <button type="button" className="cr-far__open cr-wide" aria-expanded="false" onClick={() => { setOpen(true); if (!list.length) set([{ ...NO_STAY }]); }}>
        <Icon n="bed" size={20} />
        <span><b>جايين من بعيد؟ أماكن الإقامة والمواصلات (اختياري)</b><small>لو المناسبة في مدينة تانية: فنادق قريبة، وأوتوبيس أو باركينج.</small></span>
        <Icon n="plus" size={18} />
      </button>
    );
  }
  return (
    <div className="cr-far cr-wide" id="stay">
      <p className="cr-far__h"><Icon n="bed" size={18} /><span>جايين من بعيد؟ أماكن الإقامة والمواصلات (اختياري)</span></p>
      <p className="dim cr-hint">للضيوف اللي جايين من مدينة أو بلد تانية. بيظهروا في الدعوة تحت المكان، والمساعد بيرد بيهم لو حد سأل «فين نبات؟».</p>
      {list.map((x, i) => {
        const badLink = !!String(x.link || '').trim() && !streamOk(fixStream(x.link));
        const badTel = !!String(x.phone || '').trim() && !telOf(x.phone);
        const noName = !String(x.name || '').trim() && stayFilled(x);
        return (
          <div className="cr-far__i" key={i}>
            <div className="cr-row">
              <input className="input" value={x.name || ''} maxLength={80} placeholder="اسم الفندق أو المكان" aria-label="اسم المكان" onChange={(e) => edit(i, { name: e.target.value })} />
              <button type="button" className="cr-x" aria-label="شيل المكان" onClick={() => set(list.filter((_, j) => j !== i))}><Icon n="trash" size={18} /></button>
            </div>
            <input className="input" value={x.note || ''} maxLength={160} placeholder="المسافة، السعر، نصيحة للحجز" aria-label="ملاحظة للضيوف" onChange={(e) => edit(i, { note: e.target.value })} />
            <div className="cr-far__two">
              <input className="input" dir="ltr" inputMode="url" value={x.link || ''} placeholder="لينك الحجز أو الخريطة" aria-label="لينك الحجز أو الخريطة" onChange={(e) => edit(i, { link: e.target.value })} onBlur={(e) => { const v = fixStream(e.target.value); if (v !== (x.link || '')) edit(i, { link: v }); }} />
              <input className="input" dir="ltr" inputMode="tel" value={x.phone || ''} placeholder="رقم التليفون" aria-label="رقم التليفون" onChange={(e) => edit(i, { phone: e.target.value })} />
            </div>
            {noName ? <small className="cr-far__err">اكتبوا اسم المكان عشان يظهر للضيوف.</small>
              : badLink ? <small className="cr-far__err">اكتبوا اللينك كامل، بيبدأ بـ https://</small>
                : badTel ? <small className="cr-far__err">الرقم مش مظبوط. اكتبوه بالأرقام.</small>
                  : gulfLocal(x.phone) ? <small className="dim">موبايل من الخليج؟ اكتبوه بكود البلد (زي +966) عشان يظهر زرار واتساب.</small> : null}
          </div>
        );
      })}
      {list.length < STAY_MAX ? <button type="button" className="btn btn--ghost btn--sm" onClick={() => set([...list, { ...NO_STAY }])}><Icon n="plus" size={16} />ضيف مكان</button> : <p className="dim cr-hint" style={{ margin: 0 }}>أربع أماكن كفاية للضيوف يختاروا منها.</p>}
      <label className="field cr-far__ride"><span><Icon n="bus" size={15} /> المواصلات (اختياري)</span><textarea className="textarea" value={inv.ride || ''} maxLength={500} placeholder="الأوتوبيس بيتحرك من قدام النادي الساعة ٤ العصر ويرجع بعد العشا. فيه باركينج ببلاش في الفندق، وأقرب محطة قطر …" onChange={(e) => upd({ ride: e.target.value })} /></label>
    </div>
  );
}

/* «ألوان الحفلة»: colours the hosts ask guests to wear (up to WEAR_MAX) and ones nobody should wear (up to AVOID_MAX, like
   the bride's white). One set of swatches: the two buttons above it choose which list a tap adds to, a colour sits in one
   list at most, and «لون تاني» adds a colour of their own, named as they type it or after the nearest colour. */
const AR_LETTERS = /[\u0600-\u06FF]/;
function PartyColors({ inv, upd }) {
  const cols = colorsOf(inv.colors);
  const [mode, setMode] = useState('wear');
  const [own, setOwn] = useState(null);
  const voice = EN ? 'en' : GULF_ST.includes(homeStyle()) || GULF_ST.includes(styleOf(designById(inv.design))) ? 'gulf' : 'eg';
  const nameOf = (x) => colorName(x, voice);
  const max = mode === 'wear' ? WEAR_MAX : AVOID_MAX;
  const list = cols[mode];
  const full = list.length >= max;
  const other = mode === 'wear' ? 'avoid' : 'wear';
  const set = (next) => upd({ colors: next.wear.length || next.avoid.length ? next : null });
  const add = (x) => set({ ...cols, [mode]: [...list.filter((y) => y.c !== x.c), x].slice(0, max), [other]: cols[other].filter((y) => y.c !== x.c) });
  const drop = (k, c) => set({ ...cols, [k]: cols[k].filter((y) => y.c !== c) });
  const tap = (p) => { if (list.some((y) => y.c === p.c)) drop(mode, p.c); else if (!full) add({ c: p.c, n: p.n, e: p.e }); };
  const auto = own ? autoName(own.c) : null;
  const addOwn = () => {
    const typed = own.name.replace(/\s+/g, ' ').trim().slice(0, NAME_MAX);
    // a name typed in Arabic gets its English from the colour; one in Latin letters reads the same in both
    add({ c: own.c.toUpperCase(), n: typed || auto.n, e: typed && !AR_LETTERS.test(typed) ? typed : auto.e });
    setOwn(null);
  };
  return (
    <div className="cr-cols cr-wide" id="colors">
      <p className="cr-cols__h">ألوان الحفلة (اختياري)</p>
      <p className="dim cr-hint">لو عايزين الضيوف يلبسوا ألوان معيّنة، أو في لون محدش يلبسه (زي الأبيض للعروسة). بيظهروا في الدعوة تحت الدريس كود.</p>
      <div className="cr-cols__modes" role="group" aria-label="ألوان الحفلة (اختياري)">
        <button type="button" className="chip chip--sm" aria-pressed={mode === 'wear'} onClick={() => setMode('wear')}>ألوان الحفلة <small>{arNum(cols.wear.length)}/{arNum(WEAR_MAX)}</small></button>
        <button type="button" className="chip chip--sm" aria-pressed={mode === 'avoid'} onClick={() => setMode('avoid')}>ياريت محدش يلبس <small>{arNum(cols.avoid.length)}/{arNum(AVOID_MAX)}</small></button>
      </div>
      <div className="cr-cols__grid">
        {PARTY_COLORS.map((p) => {
          const w = cols.wear.some((y) => y.c === p.c);
          const a = cols.avoid.some((y) => y.c === p.c);
          const on = mode === 'wear' ? w : a;
          return (
            <button key={p.c} type="button" className={'cr-sw' + (w ? ' is-wear' : '') + (a ? ' is-avoid' : '')} aria-pressed={on} disabled={full && !on} onClick={() => tap(p)}>
              <i style={{ background: p.c }} aria-hidden="true" />
              <span className="notr">{nameOf(p)}</span>
            </button>
          );
        })}
        <button type="button" className="cr-sw cr-sw--own" aria-expanded={!!own} disabled={full && !own} onClick={() => setOwn(own ? null : { c: '#D98BA8', name: '' })}>
          <i aria-hidden="true"><Icon n="plus" size={16} sw={2.6} /></i>
          <span>لون تاني</span>
        </button>
      </div>
      {own && (
        <div className="cr-cols__own">
          <input type="color" value={own.c} aria-label="اختاروا اللون" onChange={(e) => setOwn({ ...own, c: e.target.value })} />
          <input className="input" value={own.name} maxLength={NAME_MAX} placeholder={nameOf(auto)} aria-label="اسم اللون (اختياري)" onChange={(e) => setOwn({ ...own, name: e.target.value })} onKeyDown={(e) => { if (e.key === 'Enter') { e.preventDefault(); if (!full) addOwn(); } }} />
          <button type="button" className="btn btn--gold btn--sm" disabled={full} onClick={addOwn}>ضيف اللون</button>
          <small className="dim notr">{t(`اكتبوا اسمه، أو هيظهر للضيوف «${nameOf(auto)}».`, `Name it, or guests will see “${nameOf(auto)}”.`)}</small>
        </div>
      )}
      {full && <p className="dim cr-hint cr-cols__full">{mode === 'wear' ? 'أربع ألوان كفاية. شيلوا لون عشان تختاروا غيره.' : 'لونين كفاية. شيلوا لون عشان تختاروا غيره.'}</p>}
      {(cols.wear.length > 0 || cols.avoid.length > 0) && (
        <div className="cr-cols__picked">
          {[['wear', 'ألوان الحفلة:'], ['avoid', 'ياريت محدش يلبس:']].filter(([k]) => cols[k].length).map(([k, l]) => (
            <div className={'cr-cols__line cr-cols__line--' + k} key={k}>
              <span className="dim">{l}</span>
              {cols[k].map((x) => (
                <span className="cr-colchip notr" key={x.c}>
                  <i className={k === 'avoid' ? 'is-no' : ''} style={{ background: x.c }} aria-hidden="true" />
                  <span dir="auto">{nameOf(x)}</span>
                  <button type="button" aria-label={t('شيل ' + nameOf(x), 'Remove ' + nameOf(x))} title={t('شيل ' + nameOf(x), 'Remove ' + nameOf(x))} onClick={() => drop(k, x.c)}><Icon n="close" size={13} sw={2.6} /></button>
                </span>
              ))}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

function MusicPicker({ value, onChange }) {
  const [playing, setPlaying] = useState('');
  const a = useRef();
  useEffect(() => () => a.current && a.current.pause(), []);
  const toggle = (id) => {
    if (!a.current) a.current = new Audio();
    if (playing === id) { a.current.pause(); setPlaying(''); return; }
    a.current.src = musicUrl(id); a.current.currentTime = 0; a.current.volume = 0.7;
    a.current.play().then(() => setPlaying(id)).catch(() => setPlaying(''));
    a.current.onended = () => setPlaying('');
  };
  return (
    <div className="cr-music" role="radiogroup" aria-label="الموسيقى">
      {MUSIC.map((m) => (
        <div key={m.id} className={'cr-track' + (value === m.id ? ' on' : '')}>
          <button type="button" role="radio" aria-checked={value === m.id} className="cr-track__pick" onClick={() => onChange(m.id)}>
            <b>{m.ar}</b>{m.note && <small>{m.note}</small>}
          </button>
          {m.id !== 'none' && <button type="button" className="cr-track__play" aria-label={(playing === m.id ? 'وقّف ' : 'اسمع ') + m.ar} onClick={() => toggle(m.id)}><Icon n={playing === m.id ? 'pause' : 'play'} size={16} /></button>}
        </div>
      ))}
    </div>
  );
}

function FullPreview({ inv, onClose }) {
  const [k] = useState(() => { setPreview(inv); return Date.now(); });
  useEffect(() => { const esc = (e) => e.key === 'Escape' && onClose(); window.addEventListener('keydown', esc); document.body.style.overflow = 'hidden'; return () => { window.removeEventListener('keydown', esc); document.body.style.overflow = ''; }; }, []);
  return (
    <div className="cr-fullpv" role="dialog" aria-modal="true" aria-label="المعاينة الكاملة">
      <div className="cr-fullpv__frame"><iframe key={k} src={`/i?preview=1&k=${k}`} title="معاينة الدعوة" allow="autoplay" /></div>
      <button type="button" className="cr-close cr-close--pv" aria-label="اقفل المعاينة" onClick={onClose}><Icon n="close" size={22} /></button>
    </div>
  );
}

function RefCode({ refc, setRefc }) {
  const [open, setOpen] = useState(false);
  const [code, setCode] = useState('');
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState('');
  const check = async () => {
    const c = code.trim();
    if (!c) return;
    setBusy(true); setMsg('');
    try {
      const r = await api('ref', { q: { code: c } });
      if (r.ok) { setRefc(r); saveRef(r.code); } else setMsg('الكود ده مش شغال. اتأكد منه.');
    } catch (e) { setMsg(errText(e)); }
    setBusy(false);
  };
  if (refc) {
    return (
      <div className="cr-ref cr-ref--ok">
        <Icon n="check" size={18} />
        <span>{saleOn() ? t(`كود ${refc.code} اتسجّل. خصم الافتتاح ٥٠٪ أكبر، فهو اللي متحسب.`, `Code ${refc.code} saved. The 50% launch offer is bigger, so that is applied.`) : t(`كود ${refc.code} من ${refc.name}: خصم ${refc.disc}%`, `Code ${refc.code} from ${refc.name}: ${refc.disc}% off`)}</span>
        <button type="button" className="cr-ref__x" onClick={() => { setRefc(null); clearRef(); setCode(''); }}>شيل الكود</button>
      </div>
    );
  }
  if (!open) return <button type="button" className="cr-ref__open" onClick={() => setOpen(true)}>معاك كود شريك؟</button>;
  return (
    <div className="cr-ref">
      <div className="cr-row">
        <input className="input" dir="ltr" value={code} maxLength={16} placeholder="كود الشريك" aria-label="كود الشريك" onChange={(e) => setCode(e.target.value.toUpperCase())} onKeyDown={(e) => { if (e.key === 'Enter') { e.preventDefault(); check(); } }} />
        <button type="button" className="btn btn--ghost btn--sm" disabled={busy || !code.trim()} onClick={check}>{busy ? 'بنتأكد…' : 'طبّق الكود'}</button>
      </div>
      {msg && <p className="cr-err" role="alert">{msg}</p>}
    </div>
  );
}

function Payment({ inv, upd, total, egp, cur, m, onSubmitted, show, refc }) {
  const [cfg, setCfg] = useState(null);
  const [method, setMethod] = useState('instapay');
  const [payer, setPayer] = useState(inv.pay ? inv.pay.payer : '');
  const [phone, setPhone] = useState(inv.pay ? inv.pay.phone : '');
  const [proof, setProof] = useState(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState('');
  const fileRef = useRef();
  useEffect(() => { getConfig().then(setCfg); }, []);
  const number = cfg ? (method === 'vf' ? cfg.pay.vf : cfg.pay.instapay) : '';
  const intl = cfg && cfg.pay.intl;
  useEffect(() => { if (cfg && cur !== 'EGP' && cfg.pay.intl) setMethod('intl'); }, [cfg]);
  const pick = async (f) => {
    if (!f) return;
    setErr('');
    try { const s = await shrinkImage(f, 1600, 0.82, 900000); setProof(s.url); track('payinfo', { value: egp, currency: 'EGP' }); } catch (e) { setErr('الصورة دي مش راضية تفتح. جرّب سكرين شوت تاني.'); }
  };
  const submit = async () => {
    if (!(inv.n1 || '').trim()) { setErr('اكتبوا الاسم على الدعوة الأول.'); return; }
    if (!payer.trim() || !phone.trim()) { setErr('اكتب اسم صاحب التحويل والرقم اللي حوّلت منه.'); return; }
    if (!proof) { setErr('ارفع صورة التحويل.'); return; }
    setBusy(true); setErr('');
    try {
      const isIntl = method === 'intl';
      const next = await submitInvite(inv, { method, payer: payer.trim(), phone: phone.trim(), amount: isIntl ? total : egp, cur: isIntl ? cur : 'EGP', addons: inv.addons || [], ref: refc ? refc.code : '', base: isIntl ? m.val(PRICES.inv) : PRICES.inv[0] }, proof);
      hit('submit');
      track('purchase', { value: isIntl ? total : egp, currency: isIntl ? cur : 'EGP', content_type: 'product', content_name: 'invitation' });
      onSubmitted(next);
    } catch (e) { setErr(errText(e)); }
    setBusy(false);
  };
  return (
    <div className="cr-paybox">
      <p className="cr-label" style={{ marginTop: 0 }}>ادفع بالتحويل</p>
      <div className="chips" role="radiogroup" aria-label="طريقة الدفع">
        {[['instapay', 'إنستاباي'], ['vf', 'فودافون كاش']].concat(intl ? [['intl', 'من برّه مصر']] : []).map(([k, l]) => <button type="button" key={k} role="radio" className="chip" aria-checked={method === k} aria-pressed={method === k} onClick={() => setMethod(k)}>{l}</button>)}
      </div>
      {method === 'intl' ? (
        <ol className="cr-howpay">
          <li>حوّل <b>{m.str(total)}</b> بالطريقة دي:<span className="cr-intl">{intl}</span></li>
          <li>ارفع صورة إيصال التحويل هنا.</li>
          <li>بنراجع التحويل ونفعّل الدعوة، وبتوصلك في «دعواتي» على طول.</li>
        </ol>
      ) : (
      <ol className="cr-howpay">
        <li>حوّل <b>{egp.toLocaleString('en-US')} جنيه</b> {method === 'vf' ? 'بفودافون كاش' : 'بإنستاباي'} على:
          <span className="cr-num"><b dir="ltr">{number || '…'}</b><button type="button" className="btn btn--ghost btn--sm" onClick={async () => { await copyText(number); show('اتنسخ الرقم'); }}><Icon n="copy" size={14} />انسخ</button></span>
          {cfg && cfg.pay.name && <small className="dim">باسم {cfg.pay.name}</small>}
        </li>
        <li>خد سكرين شوت لرسالة التحويل وارفعها هنا.</li>
        <li>بنراجع التحويل ونفعّل الدعوة، وبتوصلك في «دعواتي» على طول.</li>
      </ol>
      )}
      {cur !== 'EGP' && method !== 'intl' && <p className="dim" style={{ fontSize: 13 }}>{t(`المبلغ بعملتك حوالي ${m.str(total)}. الدفع بإنستاباي وفودافون كاش بالجنيه المصري.`, `That's about ${m.str(total)} in your currency. InstaPay and Vodafone Cash payments are in Egyptian pounds.`)}{!intl && <> لو برّه مصر <a href={HELP_URL} target="_blank" rel="noopener">كلّمنا</a> ونظبطلك طريقة تانية.</>}</p>}
      <div className="cr-fields">
        <label className="field">اسم صاحب التحويل<input className="input" value={payer} onChange={(e) => setPayer(e.target.value)} autoComplete="name" /></label>
        <label className="field">الرقم اللي حوّلت منه<input className="input" dir="ltr" inputMode="tel" value={phone} onChange={(e) => setPhone(e.target.value)} placeholder="01xxxxxxxxx" /></label>
      </div>
      <button type="button" className={'cr-proof' + (proof ? ' has' : '')} onClick={() => fileRef.current.click()}>
        {proof ? <img src={proof} alt="صورة التحويل" /> : <Icon n="camera" size={26} />}
        <span><b>{proof ? 'غيّر الصورة' : 'ارفع صورة التحويل'}</b><small>{method === 'intl' ? 'صورة الإيصال' : 'سكرين شوت من ' + (method === 'vf' ? 'فودافون كاش' : 'إنستاباي')}</small></span>
      </button>
      <input ref={fileRef} type="file" accept="image/*" hidden onChange={(e) => { pick(e.target.files[0]); e.target.value = ''; }} />
      {err && <p className="cr-err" role="alert">{err}</p>}
      <button type="button" className="btn btn--gold btn--lg btn--block" disabled={busy} onClick={submit}>{busy ? 'بيتبعت…' : 'ابعت للمراجعة'}</button>
      <p className="dim" style={{ fontSize: 13, margin: '10px 0 0', textAlign: 'center' }}>لو حصلت أي مشكلة في التحويل، فلوسك بترجعلك. <a href="/refund">سياسة الاسترجاع</a></p>
    </div>
  );
}

/* shortlisted designs: send them with the names on them to someone, who picks one and sends the pick back on WhatsApp */
function AskPanel({ inv, upd, favs, onRemove, show }) {
  const en = EN || inv.lang === 'en';
  const gulf = !en && (GULF_ST.includes(homeStyle()) || favs.every((id) => GULF_ST.includes(styleOf(designById(id)))));
  const link = voteLink({ origin: location.origin, ids: favs, occ: inv.occ, n1: inv.n1, n2: inv.n2, hideBride: inv.hideBride, lang: en ? 'en' : 'ar', gulf, from: inv.askFrom, draft: inv.id });
  const ttl = voteTitle(inv, en ? 'en' : 'ar');
  const msg = en ? `Hi 🤍\nWe'd love your opinion: which design is nicer for ${ttl} invitation?\nThe designs are here, and your pick reaches us in one tap:\n${link}`
    : gulf ? `هلا 🤍\nنبي رأيك: أي تصميم أحلى لدعوة ${ttl}؟\nالتصاميم هنا، واختيارك يوصلنا بضغطة:\n${link}`
      : `أهلًا 🤍\nمحتاجين رأيك: أنهي تصميم أحلى لدعوة ${ttl}؟\nالتصاميم هنا، واختيارك هيوصلنا بضغطة:\n${link}`;
  return (
    <div className="cr-ask" id="ask">
      <div className="cr-ask__head"><Icon n="heart" size={18} /><b>خدوا رأي حد قبل ما تختاروا</b></div>
      <div className="cr-ask__thumbs">
        {favs.map((id) => { const d = designById(id); return (
          <button key={id} type="button" className="cr-ask__t" aria-label="شيله من المفضّلة" title={d.ar} onClick={() => onRemove(id)}>
            <img src={artOf(d, true)} alt="" loading="lazy" />
            <span className="cr-ask__x"><Icon n="close" size={12} sw={3} /></span>
          </button>
        ); })}
      </div>
      {favs.length < 2 ? <p className="dim">ضيفوا تصميم كمان على الأقل عشان حد يقارن بينهم.</p> : (
        <>
          <p className="dim">التصاميم دي هتوصل بأساميكم، واللي يختار يرجعلكم اختياره على واتساب. التاريخ والمكان مش بيظهروا.</p>
          <label className="field">اسمك في الرسالة (اختياري)<input className="input" value={inv.askFrom || ''} maxLength={24} placeholder="مثلًا: نور" onChange={(e) => upd({ askFrom: e.target.value })} /></label>
          <div className="chips">
            <a className="btn btn--gold btn--sm" href={`https://wa.me/?text=${encodeURIComponent(msg)}`} target="_blank" rel="noopener"><Icon n="send" size={16} />ابعتها على واتساب</a>
            <button type="button" className="btn btn--ghost btn--sm" onClick={async () => { if (await copyText(link)) show('اتنسخ اللينك'); }}><Icon n="copy" size={16} />انسخ اللينك</button>
            <a className="btn btn--ghost btn--sm" href={link} target="_blank" rel="noopener"><Icon n="eye" size={16} />شوف اللي هيوصلهم</a>
          </div>
        </>
      )}
    </div>
  );
}

function App() {
  const [[inv0, s0]] = useState(initial);
  const [inv, setInv] = useState(inv0);
  const [step, setStep] = useState(s0);
  const [full, setFull] = useState(false);
  const [done, setDone] = useState(null);
  const [showAll, setShowAll] = useState(false);
  const [saving, setSaving] = useState(false);
  const [cur, setCur] = useCur();
  const [toast, show] = useToast();
  const m = money(cur);
  const o = occById(inv.occ);
  const live = inv.status === 'live';
  const upd = (p) => setInv((v) => ({ ...v, ...p }));
  useEffect(() => { initPixels(); hit('view'); }, []);
  const sent = useRef({});
  useEffect(() => { const e = step >= 1 && step < 4 ? 'start' : step === 4 ? 'pay' : ''; if (e && !sent.current[e]) { sent.current[e] = 1; hit(e); } }, [step]);
  useEffect(() => { if (step > 0 || inv.n1) saveInvite(inv); }, [inv, step]);
  useEffect(() => { window.scrollTo({ top: 0, behavior: 'smooth' }); if (step === 4 && !live) track('start', { value: PRICES.inv[0], currency: 'EGP' }); }, [step]);
  // «ضيف سؤال» and «عدّل القايمة» in «دعواتي» open the details step right on the guests' questions or the gift list
  useEffect(() => {
    const at = { '#asks': 'asks', '#gifts': 'gifts' }[location.hash];
    if (!at) return undefined;
    const tm = setTimeout(() => { const el = document.getElementById(at); if (el) el.scrollIntoView({ behavior: 'smooth', block: 'start' }); history.replaceState(null, '', location.pathname + location.search); }, 600);
    return () => clearTimeout(tm);
  }, []);
  const [dstyle, setDstyle] = useState('all');
  // the colour filter: a new occasion starts with every colour, and a style without the chosen colour drops it
  const [dcol, setDcol] = useState('all');
  const dcols = useMemo(() => colorsFor(inv.occ, dstyle), [inv.occ, dstyle]);
  const col = dcols.some((c) => c.key === dcol) ? dcol : 'all';
  useEffect(() => { setDcol('all'); }, [inv.occ]);
  useEffect(() => { if (col !== dcol) setDcol('all'); }, [col, dcol]);
  const designs = useMemo(() => designsFor(inv.occ, dstyle, col), [inv.occ, dstyle, col]);
  // shortlisted designs for this occasion, at most FAV_MAX, kept with the draft on this device only
  const favs = (inv.fav || []).filter((id) => !HIDDEN.has(id) && DESIGNS.some((d) => d.id === id && d.occ.includes(inv.occ)));
  const [favOnly, setFavOnly] = useState(false);
  const toggleFav = (id) => {
    if (favs.includes(id)) { upd({ fav: favs.filter((x) => x !== id) }); return; }
    if (favs.length >= FAV_MAX) { show('المفضّلة مليانة. شيلوا تصميم الأول'); return; }
    upd({ fav: [...favs, id] });
  };
  const list = favOnly && favs.length ? favs.map(designById) : designs;
  const chosen = ADDONS.filter((a) => (inv.addons || []).includes(a.id));
  const [refc, setRefc] = useState(null);
  useEffect(() => { const c = savedRef(); if (c) api('ref', { q: { code: c } }).then((r) => r.ok && setRefc(r)).catch(() => {}); }, []);
  const invPrice = m.val(PRICES.inv);
  const rdisc = refc && !saleOn() ? refc.disc : 0;
  const off = rdisc ? (cur === 'EGP' ? Math.round((invPrice * rdisc) / 100) : Math.round(invPrice * rdisc) / 100) : 0;
  const total = Math.round((invPrice - off + chosen.reduce((s2, a) => s2 + m.val(a.p), 0)) * 100) / 100;
  const egp = PRICES.inv[0] - (rdisc ? Math.round((PRICES.inv[0] * rdisc) / 100) : 0) + chosen.reduce((s2, a) => s2 + a.p[0], 0);
  const canNext = step !== 1 || (inv.n1 || '').trim().length > 0 || (inv.hideBride && (inv.n2 || '').trim());
  const go = (s) => setStep(s);

  // a date or place that moved is something the guests have to hear about: we ask, and the message is ready in «دعواتي»
  const [tell, setTell] = useState(null);
  const saveLive = async () => {
    setSaving(true);
    try {
      const r = await pushContent(inv);
      const next = { ...inv, news: r.news || null, prev: r.prev || null };
      const fresh = r.news && r.news.at !== ((inv.news && inv.news.at) || 0);
      saveInvite(next); setInv(next);
      if (r.prev || fresh) setTell(next); else show('اتحفظت. الضيوف هيشوفوا التعديل على نفس اللينك.');
    } catch (e) { show(errText(e)); }
    setSaving(false);
  };
  const answerTell = async (yes) => {
    const x = tell;
    if (x.prev) {
      try { const r = await api('news', { body: { id: x.sid, key: x.key, k: yes ? 'moved' : 'skip' } }); const next = { ...x, news: r.news || null, prev: null }; saveInvite(next); setInv(next); } catch (e) { show(errText(e)); return; }
    }
    if (yes) location.href = '/dashboard?id=' + x.id + '#news'; else { setTell(null); show('تمام، اتحفظت من غير ما نبلّغ حد.'); }
  };

  return (
    <div className={'cr' + (step === 0 ? ' cr--first' : '')}>
      <header className="cr-top">
        <div className="wrap cr-top__in">
          <a className="logo" href="/" aria-label="طلّة"><Mark size={26} /><b style={{ fontSize: 26 }}>طلّة</b></a>
          <ol className="cr-steps" aria-label="خطوات">
            {STEPS.map((s, i) => (
              <li key={s}><button type="button" aria-current={i === step ? 'step' : undefined} className={i < step ? 'done' : i === step ? 'on' : ''} onClick={() => (i <= step || (inv.n1 && i <= 4)) && go(i)}><span>{i + 1}</span><em>{live && i === 4 ? 'الحفظ' : s}</em></button></li>
            ))}
          </ol>
          <a className="cr-exit" href="/dashboard">دعواتي</a>
        </div>
      </header>

      <div className="wrap cr-grid">
        <section className="cr-main" aria-live="polite">
          {step === 0 && (
            <div className="cr-step">
              <h1 className="h3">إيه مناسبتكم؟</h1>
              <p className="lead">اختاروا المناسبة، وهنرتّبلكم التصاميم والموسيقى اللي تناسبها.</p>
              <div className="cr-occ">
                {OCCASIONS.map((x) => (
                  <button type="button" key={x.id} className={'cr-tile' + (inv.occ === x.id ? ' on' : '')} aria-pressed={inv.occ === x.id} onClick={() => { upd({ occ: x.id, music: musicFor(x.id) }); go(1); }}>
                    <Icon n={OCC_ICON[x.id]} size={26} />
                    <b>{x.ar}</b>
                    <span>{DESIGNS.filter((d) => d.occ.includes(x.id)).length} تصاميم مناسبة</span>
                  </button>
                ))}
              </div>
            </div>
          )}

          {step === 1 && (
            <div className="cr-step">
              <h1 className="h3">{o.two ? 'الأسامي على الدعوة' : 'الاسم على الدعوة'}</h1>
              <p className="lead">{live ? 'الأسامي مقفولة بعد تفعيل الدعوة. لو محتاجين تعديل كلّمونا.' : 'اكتبوها زي ما تحبوا تظهر، وممكن تكتبوا اللقب كمان: المهندس، الدكتورة.'}</p>
              <MiniPreview inv={inv} onOpen={() => setFull(true)} />
              <div className="cr-fields">
                <label className="field">{o.l1}<input className="input" value={inv.n1} placeholder={o.d1} maxLength={28} disabled={live} onChange={(e) => upd({ n1: e.target.value })} /></label>
                {o.two && <label className="field">{o.l2}<input className="input" value={inv.n2} placeholder={o.d2} maxLength={28} disabled={live} onChange={(e) => upd({ n2: e.target.value })} /></label>}
              </div>
              {o.two && (
                <label className="cr-check"><input type="checkbox" checked={!!inv.hideBride} onChange={(e) => upd({ hideBride: e.target.checked })} /><span>اخفي اسم العروسة من الدعوة <small className="dim">(بيظهر اسم العريس بس)</small></span></label>
              )}
              <p className="cr-label">لغة الدعوة</p>
              <div className="chips">
                {[['ar', 'عربي'], ['en', 'English'], ['both', 'الاتنين، والضيف يختار']].map(([k, l]) => <button type="button" key={k} className="chip" aria-pressed={inv.lang === k} onClick={() => upd({ lang: k })}>{l}</button>)}
              </div>
              <p className="cr-label">الجملة اللي فوق الأسامي</p>
              <p className="dim cr-hint">اختاروا جملة جاهزة أو اكتبوا جملتكم.</p>
              <Wording items={LINES[inv.occ] || []} lang={inv.lang} value={(inv.lang === 'en' ? inv.lineEn : inv.line) || ''} onPick={(ar, eng) => upd({ line: ar, lineEn: eng })} />
              <div className="cr-fields cr-fields--tight">
                <label className="field cr-wide">جملتكم انتو<input className="input" value={(inv.lang === 'en' ? inv.lineEn : inv.line) || ''} maxLength={90} dir={inv.lang === 'en' ? 'ltr' : 'rtl'} placeholder={inv.lang === 'en' ? o.lineEn : o.line} onChange={(e) => upd(inv.lang === 'en' ? { lineEn: e.target.value } : { line: e.target.value })} /></label>
              </div>
              {(inv.line || inv.lineEn) && <button type="button" className="ig-link" onClick={() => upd({ line: '', lineEn: '' })}>رجّعوا الجملة الأصلية</button>}
            </div>
          )}

          {step === 2 && (
            <div className="cr-step">
              <h1 className="h3">اختاروا التصميم</h1>
              <p className="lead">كل تصميم عليه أساميكم، وكلهم معمولين لـ{o.ar}.</p>
              <div className="chips cr-styles" role="group" aria-label="ستايل التصميم">
                {stylesFor(inv.occ).map(([k, l]) => <button key={k} type="button" className="chip" aria-pressed={!favOnly && dstyle === k} onClick={() => { setDstyle(k); setFavOnly(false); }}>{l}</button>)}
                {favs.length > 0 && <button type="button" className="chip cr-favchip" aria-pressed={favOnly} onClick={() => setFavOnly(!favOnly)}><Icon n="heart" size={15} /><span>المفضّلة</span><b>{favs.length}</b></button>}
              </div>
              <ColorChips cols={dcols} value={favOnly ? '' : col} onPick={(k) => { setDcol(k); setFavOnly(false); }} small />
              {!favOnly && <p className="dim cr-count" aria-live="polite">{designCount(list.length)}</p>}
              {favs.length === 0 && <p className="dim cr-favhint"><Icon n="heart" size={15} /><span>عاجبكم أكتر من تصميم؟ دوسوا على القلب، وابعتوهم لحد بتحبوه يختار.</span></p>}
              <div className="cr-designs">
                {list.map((d) => {
                  const fav = favs.includes(d.id);
                  return (
                    <div className="cr-dwrap" key={d.id}>
                      <button type="button" className={'cr-design' + (inv.design === d.id ? ' on' : '')} aria-pressed={inv.design === d.id} onClick={() => upd({ design: d.id, opener: d.opener, ...(inv.music !== 'custom' ? { music: musicForDesign(d, inv.occ) } : {}) })}>
                        <span className="cr-design__card"><Invitation {...card(inv, { design: d, time: '', small: true, still: true })} /></span>
                        <span className="cr-design__name">{d.ar}</span>
                        {inv.design === d.id && <span className="cr-design__tick"><Icon n="check" size={16} sw={3} /></span>}
                      </button>
                      <button type="button" className={'cr-fav' + (fav ? ' on' : '')} aria-pressed={fav} aria-label={fav ? 'شيله من المفضّلة' : 'ضيفه للمفضّلة'} title={fav ? 'شيله من المفضّلة' : 'ضيفه للمفضّلة'} onClick={() => toggleFav(d.id)}><Icon n="heart" size={18} /></button>
                    </div>
                  );
                })}
              </div>
              {favs.length > 0 && <AskPanel inv={inv} upd={upd} favs={favs} show={show} onRemove={(id) => upd({ fav: favs.filter((x) => x !== id) })} />}
              <p className="cr-label">الضيف يفتحها إزاي؟</p>
              <div className="chips">{OPENERS.map((x) => <button type="button" key={x.id} className="chip" aria-pressed={inv.opener === x.id} onClick={() => upd({ opener: x.id })}>{x.ar}</button>)}</div>
              <p className="cr-label">التصميم</p>
              <div className="chips">
                <button type="button" className="chip" aria-pressed={!inv.still} onClick={() => upd({ still: false })}>متحرك</button>
                <button type="button" className="chip" aria-pressed={!!inv.still} onClick={() => upd({ still: true })}>ثابت</button>
              </div>
              <p className="cr-label">خط الأسامي</p>
              <div className="chips">{FONTS.map(([k, l]) => <button type="button" key={k || 'r'} className={'chip cr-font cr-font--' + (k || 'ruqaa')} aria-pressed={(inv.font || '') === k} onClick={() => upd({ font: k })}>{l}</button>)}</div>
              <p className="cr-label">الموسيقى</p>
              <MusicPicker value={inv.music} onChange={(id) => upd({ music: id })} />
              <p className="dim" style={{ fontSize: 13, margin: '8px 0 0' }}>عايزين أغنيتكم انتو؟ ترفعوها من «دعواتي» بعد التفعيل.</p>
              <button type="button" className="btn btn--ghost" style={{ marginTop: 22 }} onClick={() => setFull(true)}><Icon n="eye" size={18} />افتحها كاملة زي الضيف</button>
            </div>
          )}

          {step === 3 && (
            <div className="cr-step">
              <h1 className="h3">تفاصيل اليوم</h1>
              <p className="lead">{live ? 'أي تعديل هنا بيظهر للضيوف على نفس اللينك.' : 'اللي هتكتبوه هنا بيظهر في صفحة الدعوة تحت التصميم.'}</p>
              {live && onHold(inv) && <p className="cr-held"><Icon n="cal" size={18} /><span>{newsOf(inv).k === 'wait' ? 'المناسبة متأجلة. حط الميعاد الجديد هنا واحفظ، وهنجهّزلك رسالة لضيوفك.' : 'المناسبة ملغية. لو رجعت، حط ميعادها هنا واحفظ، وهنجهّزلك رسالة لضيوفك.'}</span></p>}
              <MiniPreview inv={inv} onOpen={() => setFull(true)} />
              <div className="cr-fields">
                <label className="field">التاريخ<input className="input" type="date" value={inv.date} onChange={(e) => upd({ date: e.target.value })} /></label>
                <label className="field">الساعة<input className="input" type="time" value={inv.time} onChange={(e) => upd({ time: e.target.value })} /></label>
                <label className="field">المكان<input className="input" value={inv.venue} placeholder="قاعة النيل" onChange={(e) => upd({ venue: e.target.value })} /></label>
                <label className="field">العنوان<input className="input" value={inv.address} placeholder="كورنيش المعادي، القاهرة" onChange={(e) => upd({ address: e.target.value })} /></label>
                <label className="field cr-wide">لينك الخريطة (اختياري)<input className="input" dir="ltr" value={inv.map} placeholder="https://maps.app.goo.gl/…" onChange={(e) => upd({ map: e.target.value })} /></label>
                <FarRows inv={inv} upd={upd} />
                <label className="field cr-wide cr-stream"><span><Icon n="video" size={15} /> لينك البث المباشر (اختياري)</span><input className="input" dir="ltr" inputMode="url" value={inv.stream || ''} placeholder="https://youtube.com/live/…" onChange={(e) => upd({ stream: e.target.value })} onBlur={(e) => { const v = fixStream(e.target.value); if (v !== (inv.stream || '')) upd({ stream: v }); }} />
                  {inv.stream && !streamOk(fixStream(inv.stream)) ? <small className="cr-stream__err">اكتبوا اللينك كامل، بيبدأ بـ https://</small> : <small>{inv.stream && platformOf(inv.stream) ? <>بث على {platformOf(inv.stream, t('ar', 'en'))}. </> : null}للي مش هيقدروا ييجوا: لينك بث من يوتيوب أو فيسبوك أو إنستجرام أو زووم. بيظهر للضيوف جوه الدعوة، ووقت الحفلة بيتعلّم «مباشر دلوقتي».</small>}
                </label>
                <label className="field">بدعوة من (اختياري)<input className="input" value={inv.hosts} placeholder="عائلتي الشافعي والمصري" onChange={(e) => upd({ hosts: e.target.value })} /></label>
                <label className="field">الدريس كود (اختياري)<input className="input" value={inv.dress || ''} placeholder="سواريه" onChange={(e) => upd({ dress: e.target.value })} /></label>
                <PartyColors inv={inv} upd={upd} />
                <label className="field">آخر ميعاد للرد (اختياري)<input className="input" type="date" value={inv.rsvpBy || ''} onChange={(e) => upd({ rsvpBy: e.target.value })} /></label>
                <label className="field">رقم للاستفسار (اختياري)<input className="input" dir="ltr" inputMode="tel" value={inv.contact || ''} placeholder="01xxxxxxxxx" onChange={(e) => upd({ contact: e.target.value })} /></label>
                <label className="field cr-wide">كلمة لضيوفكم (اختياري)<textarea className="textarea" value={inv.message} placeholder="بكل الحب، بندعوكم تشاركونا فرحتنا." onChange={(e) => upd({ message: e.target.value })} /></label>
              </div>
              <p className="cr-label">كلام جاهز لضيوفكم</p>
              <Wording items={MESSAGES[inv.occ] || []} lang={inv.lang} value={inv.message || ''} onPick={(ar, eng) => upd({ message: inv.lang === 'en' ? eng : ar })} />
              <p className="dim cr-hint" style={{ marginTop: 12 }}><Icon n="photo" size={16} /> صوركم (خطوبة، سيشن، أو أي صور بتحبوها) بترفعوها من «دعواتي» بعد ما تبعتوا الدعوة، وبتظهر للضيوف جوه الدعوة.</p>
              <label className="cr-check"><input type="checkbox" checked={!!inv.split} onChange={(e) => upd({ split: e.target.checked ? { l1: 'حفل النساء', l2: 'حفل الرجال', date: inv.date, time: inv.time, venue: '', address: '', map: '' } : null })} /><span>الحفلة على مكانين (رجال ونساء) <small className="dim">كل ضيف بيشوف حفلته بس</small></span></label>
              {inv.split && (
                <div className="panel cr-split">
                  <div className="cr-fields cr-fields--tight">
                    <label className="field">اسم الحفلة الأولى (التفاصيل اللي فوق)<input className="input" value={inv.split.l1} onChange={(e) => upd({ split: { ...inv.split, l1: e.target.value } })} /></label>
                    <label className="field">اسم الحفلة التانية<input className="input" value={inv.split.l2} onChange={(e) => upd({ split: { ...inv.split, l2: e.target.value } })} /></label>
                    <label className="field">تاريخ الحفلة التانية<input className="input" type="date" value={inv.split.date || ''} onChange={(e) => upd({ split: { ...inv.split, date: e.target.value } })} /></label>
                    <label className="field">الساعة<input className="input" type="time" value={inv.split.time || ''} onChange={(e) => upd({ split: { ...inv.split, time: e.target.value } })} /></label>
                    <label className="field">المكان<input className="input" value={inv.split.venue || ''} placeholder="مجلس العائلة" onChange={(e) => upd({ split: { ...inv.split, venue: e.target.value } })} /></label>
                    <label className="field">العنوان<input className="input" value={inv.split.address || ''} onChange={(e) => upd({ split: { ...inv.split, address: e.target.value } })} /></label>
                    <label className="field cr-wide">لينك الخريطة (اختياري)<input className="input" dir="ltr" value={inv.split.map || ''} placeholder="https://maps.app.goo.gl/…" onChange={(e) => upd({ split: { ...inv.split, map: e.target.value } })} /></label>
                  </div>
                  <p className="dim cr-hint" style={{ margin: '10px 0 0' }}>من «دعواتي» بتحددوا كل ضيف معزوم على أنهي حفلة. اللي مش متحدد بيشوف الحفلتين.</p>
                </div>
              )}
              <label className="cr-check"><input type="checkbox" checked={inv.hijri !== false} onChange={(e) => upd({ hijri: e.target.checked })} /><span>اعرض التاريخ الهجري كمان</span></label>
              <label className="cr-check"><input type="checkbox" checked={inv.album !== false} onChange={(e) => upd({ album: e.target.checked })} /><span>ألبوم الضيوف: يرفعوا صور ورسايل صوتية</span></label>

              <p className="cr-label">برنامج اليوم (اختياري)</p>
              <Rows items={inv.program || []} setItems={(v) => upd({ program: v })} a="time" b="title" pa="الساعة" pb="كتب الكتاب، الزفّة…" typeA="time" add={{ time: '20:00', title: '' }} />
              <p className="cr-label">حكايتكم (اختياري)</p>
              <Rows items={inv.story || []} setItems={(v) => upd({ story: v })} a="year" b="text" pa="السنة" pb="اتقابلنا أول مرة…" add={{ year: '', text: '' }} />

              <p className="cr-label">أسئلة الضيوف (اختياري)</p>
              <p className="dim" style={{ fontSize: 13, margin: '-6px 0 10px' }}>المساعد بيرد بيها على الضيوف جوه الدعوة.</p>
              <div className="chips" style={{ marginBottom: 10 }}>
                {FAQ_IDEAS.filter(([q]) => !(inv.faq || []).some((f) => f.q === q)).map(([q, a]) => <button type="button" key={q} className="chip" onClick={() => upd({ faq: [...(inv.faq || []), { q, a }] })}><Icon n="plus" size={14} />{q}</button>)}
              </div>
              <Rows items={inv.faq || []} setItems={(v) => upd({ faq: v })} a="q" b="a" pa="السؤال" pb="الرد" wideA add={{ q: '', a: '' }} />

              <AskRows inv={inv} upd={upd} />

              <p className="cr-label" id="gifts">قايمة الهدايا (اختياري)</p>
              <Rows items={inv.gifts || []} setItems={(v) => upd({ gifts: v })} a="name" b="link" pa="الهدية" pb="لينك (اختياري)" wideA add={() => ({ id: newId(5), name: '', link: '' })} />
              <label className="field cr-wide" style={{ marginTop: 12 }}>هدية نقدي (اختياري)<input className="input" value={inv.cash || ''} placeholder="إنستاباي: name@instapay أو رقم محفظة" onChange={(e) => upd({ cash: e.target.value })} /></label>
            </div>
          )}

          {step === 4 && live && (
            <div className="cr-step">
              <h1 className="h3">احفظ التعديلات</h1>
              <p className="lead">دعوتكم شغالة. التعديلات بتوصل للضيوف على نفس اللينك، من غير ما تبعتوا حاجة تاني.</p>
              <div className="cr-only-m"><Preview inv={inv} onFull={() => setFull(true)} /></div>
              <div className="cr-pay panel">
                <button type="button" className="btn btn--gold btn--lg btn--block" disabled={saving} onClick={saveLive}>{saving ? 'بيتحفظ…' : 'احفظ التعديلات'}</button>
                <a className="btn btn--ghost btn--block" style={{ marginTop: 10 }} href={'/dashboard?id=' + inv.id}><Icon n="users" size={18} />ارجع لدعواتي</a>
              </div>
            </div>
          )}

          {step === 4 && !live && (
            <div className="cr-step">
              <h1 className="h3">{inv.status === 'pending' ? 'بنراجع التحويل' : 'جاهزة؟ ادفع وانشر.'}</h1>
              <p className="lead">{inv.status === 'pending' ? 'استلمنا صورة التحويل، وأول ما نتأكد هتتفعّل الدعوة. تقدروا تكمّلوا تعديل في التفاصيل.' : 'المعاينة ببلاش. بعد الدفع والمراجعة، كل ضيف هيوصله لينك باسمه.'}</p>
              {inv.status === 'rejected' && <p className="cr-err" role="alert">{inv.note || 'التحويل مش واضح. ارفع صورة تانية.'}</p>}
              <div className="cr-only-m"><Preview inv={inv} onFull={() => setFull(true)} /></div>
              <div className="cr-pay panel">
                <PackagePick inv={inv} upd={upd} m={m} />
                <p className="cr-label">في كل الباقات</p>
                <ul className="cr-incl">{(showAll ? INCLUDED : INCLUDED.slice(0, 6)).map(([ic, t]) => <li key={t}><Icon n={ic} size={18} />{t}</li>)}</ul>
                {!showAll && <button type="button" className="ig-link" onClick={() => setShowAll(true)}>وكمان {INCLUDED.length - 6} حاجات تانية جوه الباقة</button>}
                <p className="cr-label">خدمات زيادة (اختياري)</p>
                <div className="cr-addons">
                  {ADDONS.map((a) => {
                    const on = (inv.addons || []).includes(a.id);
                    return (
                      <button type="button" key={a.id} className={'cr-addon' + (on ? ' on' : '')} aria-pressed={on} onClick={() => upd({ addons: on ? inv.addons.filter((x) => x !== a.id) : [...(inv.addons || []), a.id] })}>
                        <Icon n={a.icon} size={22} /><span><b>{a.title}</b><small>{a.desc}</small></span><em>+{m.str(m.val(a.p))}</em>
                      </button>
                    );
                  })}
                </div>
                {!live && inv.status !== 'pending' && <RefCode refc={refc} setRefc={setRefc} />}
                {saleOn() && <div className="cr-total cr-total--off"><span>{t('عرض الافتتاح: خصم ٥٠٪ محسوب في السعر', 'Launch offer: 50% off already applied')}</span><b><s>{m.str(m.val(FULL.inv) + chosen.reduce((s2, a) => s2 + m.val(FULL[a.id]), 0))}</s></b></div>}
                {rdisc > 0 && <div className="cr-total cr-total--off"><span>{t(`خصم ${refc.name}`, `${refc.name} discount`)} ({rdisc}%)</span><b>−{m.str(off)}</b></div>}
                <div className="cr-total"><span>الإجمالي</span><b>{m.str(total)}</b></div>
                {inv.status === 'pending' ? (
                  <div className="cr-wait"><Icon n="clock" size={22} /><span>بنراجع تحويلكم. هتلاقوا الدعوة اتفعّلت في <a href={'/dashboard?id=' + inv.id}>دعواتي</a>.</span></div>
                ) : (
                  <Payment inv={inv} upd={upd} total={total} egp={egp} cur={cur} m={m} show={show} refc={refc} onSubmitted={(next) => { setInv(next); setDone(next); }} />
                )}
              </div>
            </div>
          )}

          <div className={'cr-nav' + (step === 0 ? ' cr-nav--first' : '')}>
            {step > 0 && <button type="button" className="btn btn--ghost" onClick={() => go(step - 1)}><Icon n="next" size={18} />رجوع</button>}
            <a className="cr-help" href={HELP_URL} target="_blank" rel="noopener" onClick={() => track('contact')}><Icon n="chat" size={18} /><span>مساعدة</span></a>
            {step < 4 && step > 0 && <button type="button" className="btn btn--gold" disabled={!canNext} onClick={() => go(step + 1)}>التالي<Icon n="arrow" size={18} /></button>}
          </div>
        </section>

        <aside className="cr-side" aria-label="معاينة">
          <Preview inv={inv} big={step === 4} onFull={() => setFull(true)} />
        </aside>
      </div>

      {full && <FullPreview inv={inv} onClose={() => setFull(false)} />}

      {done && (
        <div className="modal" role="dialog" aria-modal="true" aria-label="استلمنا طلبك">
          <div className="modal__box" style={{ textAlign: 'center' }}>
            <span className="ig-check" style={{ margin: '0 auto' }}><Icon n="check" size={30} sw={2.6} /></span>
            <h2 className="h3" style={{ marginTop: 14 }}>استلمنا طلبكم!</h2>
            <p className="muted">بنراجع التحويل ونفعّل الدعوة في أسرع وقت. لحد ما تتفعّل، جهّزوا قايمة ضيوفكم من «دعواتي»، وأول ما تشتغل ابعتوا لكل ضيف لينكه.</p>
            <div className="chips" style={{ justifyContent: 'center', marginTop: 16 }}>
              <a className="btn btn--gold" href={'/dashboard?id=' + done.id}><Icon n="users" size={18} />جهّز ضيوفك</a>
              <button type="button" className="btn btn--ghost" onClick={() => setDone(null)}>كمّل تعديل</button>
            </div>
            <div className="ha-after"><AlertsAfterPay inv={done} show={show} /></div>
          </div>
        </div>
      )}
      {tell && (
        <div className="modal" role="dialog" aria-modal="true" aria-label="بلّغ ضيوفك بالتغيير">
          <div className="modal__box cr-tell">
            <span className="ig-check" style={{ margin: '0 auto' }}><Icon n="check" size={30} sw={2.6} /></span>
            <h2 className="h3">{tell.prev ? 'اتحفظت. نبلّغ ضيوفكم؟' : 'اتحدد الميعاد!'}</h2>
            <p className="muted">{tell.prev ? 'الميعاد أو المكان اتغيّر، واللي وصلتهم الدعوة لسه عارفين القديم. نكتب التغيير جوه الدعوة، ونجهّزلكم رسالة واتساب باسم كل ضيف.' : 'الدعوة رجعت فيها العدّاد وتأكيد الحضور. ابعتوا لضيوفكم الميعاد برسالة باسم كل واحد.'}</p>
            <Moves d={tell.prev ? { ...tell, news: { k: 'moved', at: 1, was: tell.prev.was } } : tell} lang={t('ar', 'en')} />
            <div className="chips" style={{ justifyContent: 'center', marginTop: 16 }}>
              <button type="button" className="btn btn--gold" onClick={() => answerTell(true)}><Icon n="send" size={18} />بلّغ ضيوفي</button>
              <button type="button" className="btn btn--ghost" onClick={() => answerTell(false)}>{tell.prev ? 'لأ، تعديل بسيط' : 'بعدين'}</button>
            </div>
          </div>
        </div>
      )}
      {toast}
      <HelpButton />
    </div>
  );
}

Promise.race([loadDesigns(), new Promise((r) => setTimeout(r, 1500))]).then(() => createRoot(document.getElementById('app')).render(<App />));
