import React, { useEffect, useMemo, useState } from 'react';
import { createRoot } from 'react-dom/client';
import { Icon, Mark, useToast, Invitation, copyText } from './components.jsx';
import { occById, fmtDate, arNum, DESIGNS, OCCASIONS, OPENERS, loadDesigns } from './designs.js';
import { errText, shrinkImage } from './api.js';
import { ls } from './store.js';
import { call, getToken, setToken, SignIn, useMe, Kpi, Bars, TopList, sorted, Modal, money, moneyMap, num, day, when, flag, country, source } from './adminkit.jsx';
import { PromoKit } from './promokit.jsx';
import { pushCan, onIOS, installed, keyBytes, keyText, within } from './push.js';

// keep someone who used the old admin key on this device signed in, until they make an email and password
if (!getToken() && ls.read('talla.admin', '')) setToken(ls.read('talla.admin', ''));

const ST = { pending: 'مستني مراجعة', live: 'شغالة', rejected: 'مرفوضة' };
const METHOD = { instapay: 'إنستاباي', vf: 'فودافون كاش', intl: 'تحويل دولي' };
const CURS = ['EGP', 'SAR', 'AED', 'KWD', 'QAR', 'OMR', 'BHD', 'USD', 'EUR', 'GBP'];
const title = (o) => { const x = occById(o.occ); return `${x.ar} ${o.n1 || ''}${x.two && o.n2 ? ' و' + o.n2 : ''}`; };
const cairoDay = (t) => new Date(t + 2 * 3600e3).toISOString().slice(0, 10);
const wa = (p) => 'https://wa.me/' + String(p || '').replace(/\D/g, '').replace(/^00/, '').replace(/^0/, '20');
// add-ons: chosen at checkout (pay.addons) or bought later from «دعواتي» (o.extras)
const ADD_AR = { vip: 'فريق VIP', custom: 'تصميم مخصوص', video: 'فيديو الستوري', domain: 'لينك باسمكم' };
const addNames = (ids) => (ids || []).map((x) => ADD_AR[x] || x).join('، ');
// a change of plans the hosts announced: worth knowing before calling their guests or finishing a design or a video
const PLAN_AR = { moved: 'الميعاد أو المكان اتغيّر', wait: 'متأجلة', off: 'ملغية' };
const extraOn = (x) => x.st === 'ok' || (x.st === 'pending' && x.auto);
const extrasWaiting = (o) => (o.extras || []).filter((x) => x.st === 'pending');
// the hand work behind each paid add-on: one item per live invitation and add-on it has (at checkout, or bought later and
// switched on), with where the team stands (o.work[k].st: todo, doing, done; no entry yet = todo)
const WST = [['todo', 'لسه'], ['doing', 'شغالين عليها'], ['done', 'اتسلّمت']];
const ADD_IDS = Object.keys(ADD_AR);
// days to the event in Cairo: 0 today, 1 tomorrow, below 0 passed; null with no date, or postponed or cancelled
const daysTo = (o) => ((o.news && o.news.k !== 'moved') || !/^\d{4}-\d{2}-\d{2}$/.test(o.date || '') ? null : Math.round((Date.parse(o.date) - Date.parse(cairoDay(Date.now()))) / 864e5));
const countdown = (n) => (n < 0 ? 'عدّت' : n === 0 ? 'النهارده' : n === 1 ? 'بكرة' : n === 2 ? 'بعد يومين' : `بعد ${arNum(n)} ${n <= 10 ? 'أيام' : 'يوم'}`);
function workItems(orders) {
  const out = [];
  orders.filter((o) => o.status === 'live').forEach((o) => {
    const p = o.pay || {};
    const later = (o.extras || []).filter(extraOn);
    ADD_IDS.forEach((k) => {
      const atPay = (p.addons || []).includes(k);
      const x = atPay ? null : later.find((e) => (e.ids || []).includes(k));
      if (!atPay && !x) return;
      const w = (o.work || {})[k] || null;
      out.push({ o, k, x, w, st: (w && w.st) || 'todo', days: daysTo(o) });
    });
  });
  return out;
}
const workOpen = (it) => it.st !== 'done';
const workLate = (it) => workOpen(it) && it.days !== null && it.days <= 3;
// what's still to do goes by the event, soonest first (so the passed ones lead); no date or on hold, last
const evAt = (it) => { const t = it.days === null ? NaN : Date.parse(`${it.o.date}T${/^\d\d:\d\d$/.test(it.o.time || '') ? it.o.time : '20:00'}:00+02:00`); return Number.isNaN(t) ? 1e15 : t; };
const byEvent = (a, b) => evAt(a) - evAt(b) || ADD_IDS.indexOf(a.k) - ADD_IDS.indexOf(b.k);
const openWork = (orders) => workItems(orders).filter(workOpen).sort(byEvent);
// money from add-ons bought later, by the day they were bought
function extraRev(orders, from, to = Infinity, into = {}) {
  orders.forEach((o) => (o.extras || []).forEach((x) => { if (extraOn(x) && x.at >= from && x.at < to) into[x.cur || 'EGP'] = (into[x.cur || 'EGP'] || 0) + (x.amount || 0); }));
  return into;
}
const NAV = [['home', 'الرئيسية', 'chart'], ['orders', 'الطلبات', 'card'], ['work', 'الخدمات', 'spark'], ['sites', 'المواقع', 'globe'], ['customers', 'العملاء', 'users'], ['partners', 'الشركاء', 'share'], ['promos', 'أكواد الخصم', 'gift'], ['designs', 'التصاميم', 'photo'], ['team', 'الفريق', 'user'], ['settings', 'الإعدادات', 'lock']];
const EMPTY_AN = { series: [], uniq: 0, countries: {}, sources: {}, pages: {}, refs: {} };

/* ================================================================== overview */
function Overview({ orders, an, days, setDays, go, nudge }) {
  const start = Date.now() - days * 864e5;
  const inRange = orders.filter((o) => o.created >= start);
  const live = inRange.filter((o) => o.status === 'live');
  const rev = {};
  live.forEach((o) => { const p = o.pay || {}; rev[p.cur || 'EGP'] = (rev[p.cur || 'EGP'] || 0) + (p.amount || 0); });
  extraRev(orders, start, Infinity, rev);
  const xWait = orders.reduce((t, o) => t + extrasWaiting(o).filter((x) => !x.auto).length, 0);
  const xAuto = orders.reduce((t, o) => t + extrasWaiting(o).filter((x) => x.auto).length, 0);
  const work = openWork(orders);
  const soon = work.find((it) => it.days !== null);
  const byDay = {};
  inRange.forEach((o) => { const d = cairoDay(o.created); byDay[d] = (byDay[d] || 0) + 1; });
  const a = an || EMPTY_AN;
  const series = a.series.map((x) => ({ ...x, orders: byDay[x.d] || 0 }));
  const sum = (k) => a.series.reduce((t, x) => t + (x[k] || 0), 0);
  const pending = orders.filter((o) => o.status === 'pending').length;
  const autoCheck = orders.filter((o) => o.auto && o.status === 'live').length;
  const conv = a.uniq ? Math.round((inRange.length / a.uniq) * 1000) / 10 : 0;
  const funnel = [['زاروا الموقع', a.uniq], ['بدأوا يعملوا دعوة', sum('start')], ['وصلوا لصفحة الدفع', sum('pay')], ['بعتوا التحويل', inRange.length], ['دعوتهم اتفعّلت', live.length]];
  const fmax = Math.max(1, ...funnel.map((x) => x[1]));
  const byCountry = {};
  inRange.forEach((o) => { const c = (o.pay && o.pay.country) || 'XX'; byCountry[c] = (byCountry[c] || 0) + 1; });
  return (
    <>
      <div className="ak-head">
        <div><h1>أهلًا بيك في طلّة</h1><p className="dim">عدّاد الزيارات شغال من 29 نوفمبر 2026، فالأيام اللي قبله هتبان صفر.</p></div>
        <div className="chips" role="group" aria-label="المدة">{[[1, 'النهارده'], [7, '7 أيام'], [30, '30 يوم'], [90, '90 يوم']].map(([d, l]) => <button key={d} type="button" className="chip" aria-pressed={days === d} onClick={() => setDays(d)}>{l}</button>)}</div>
      </div>
      {(pending > 0 || autoCheck > 0 || xWait > 0 || xAuto > 0 || work.length > 0) && (
        <div className="ak-alert">
          {pending > 0 && <button type="button" onClick={() => go('orders', 'pending')}><b>{num(pending)}</b> طلب مستني تراجع التحويل</button>}
          {autoCheck > 0 && <button type="button" onClick={() => go('orders', 'auto')}><b>{num(autoCheck)}</b> دعوة اتفعّلت تلقائي ومحتاجة تبص على تحويلها</button>}
          {xWait > 0 && <button type="button" onClick={() => go('orders', 'extras')}><b>{num(xWait)}</b> طلب خدمة زيادة مستني تراجع التحويل</button>}
          {xAuto > 0 && <button type="button" onClick={() => go('orders', 'extras')}><b>{num(xAuto)}</b> خدمة زيادة اتفعّلت تلقائي ومحتاجة تبص على تحويلها</button>}
          {work.length > 0 && <button type="button" onClick={() => go('work')}><b>{num(work.length)}</b> خدمة مدفوعة لسه محتاجة شغل{soon && <em className={'ak-st' + (workLate(soon) ? ' ak-st--rejected' : '')}>{soon.days < 0 ? 'فيه مناسبة عدّت' : 'أقربها ' + countdown(soon.days)}</em>}</button>}
        </div>
      )}
      {nudge}
      <DailySummary orders={orders} an={a} />
      <div className="ak-kpis">
        <Kpi label="زيارات" value={num(sum('views'))} sub={num(a.uniq) + ' زائر مختلف'} />
        <Kpi label="بدأوا يعملوا دعوة" value={num(sum('start'))} />
        <Kpi label="طلبات" value={num(inRange.length)} sub={num(live.length) + ' اتفعّلت'} tone="gold" onClick={() => go('orders', 'all')} />
        <Kpi label="الإيرادات" value={moneyMap(rev)} sub="من الدعوات والخدمات اللي اتفعّلت" tone="mint" />
        <Kpi label="نسبة الشراء" value={conv + '%'} sub="طلبات ÷ زوار مختلفين" />
      </div>
      <div className="ak-grid2">
        <section className="ak-card"><h3>الزيارات كل يوم</h3>{an ? <Bars data={series} keys={[['views', 'زيارات', '#B79CFF'], ['uniq', 'زوار مختلفين', '#38E0C2']]} label="الزيارات كل يوم" /> : <p className="dim">بنحمّل…</p>}</section>
        <section className="ak-card"><h3>الطلبات كل يوم</h3>{an ? <Bars data={series} keys={[['orders', 'طلبات', '#FFC53D']]} label="الطلبات كل يوم" /> : <p className="dim">بنحمّل…</p>}</section>
      </div>
      <section className="ak-card">
        <h3>من الزيارة للشراء</h3>
        <ol className="ak-funnel">
          {funnel.map(([l, v], i) => (
            <li key={l}><span>{l}</span><span className="ak-bar"><i style={{ width: Math.max(1.5, (v / fmax) * 100) + '%' }} /></span><b>{num(v)}</b><small>{i > 0 && funnel[i - 1][1] ? Math.round((v / funnel[i - 1][1]) * 100) + '%' : ''}</small></li>
          ))}
        </ol>
      </section>
      <div className="ak-grid3">
        <TopList title="الزوار من أنهي بلد" rows={sorted(a.countries)} fmt={(k) => <>{flag(k)} {country(k)}</>} />
        <TopList title="الطلبات من أنهي بلد" rows={sorted(byCountry)} fmt={(k) => <>{flag(k)} {country(k)}</>} empty="لسه مفيش طلبات في المدة دي." />
        <TopList title="جايين منين" rows={sorted(a.sources)} fmt={source} />
      </div>
      <div className="ak-grid2">
        <TopList title="زيارات من لينكات الشركاء" rows={sorted(a.refs)} empty="لسه محدش دخل من لينك شريك." />
        <TopList title="أكتر الصفحات زيارة" rows={sorted(a.pages)} fmt={(k) => <span dir="ltr">{k}</span>} />
      </div>
      <section className="ak-card">
        <h3>آخر الطلبات</h3>
        {!orders.length && <p className="dim">لسه مفيش طلبات. أول ما حد يرفع تحويل هيظهر هنا.</p>}
        <ul className="ak-rows">{orders.slice(0, 6).map((o) => <li key={o.id}><span><b>{title(o)}</b><small>{when(o.created)}{o.pay && o.pay.country ? ' · ' + flag(o.pay.country) + ' ' + country(o.pay.country) : ''}</small></span><span className="ak-rows__end">{o.pay && <b>{money(o.pay.amount, o.pay.cur)}</b>}<em className={'ak-st ak-st--' + o.status}>{ST[o.status]}</em></span></li>)}</ul>
        {orders.length > 0 && <button type="button" className="ak-link" onClick={() => go('orders', 'all')}>كل الطلبات</button>}
      </section>
    </>
  );
}

function DailySummary({ orders, an }) {
  const today = cairoDay(Date.now());
  const todays = orders.filter((o) => cairoDay(o.created) === today);
  const live = todays.filter((o) => o.status === 'live');
  const rev = {};
  live.forEach((o) => { const p = o.pay || {}; rev[p.cur || 'EGP'] = (rev[p.cur || 'EGP'] || 0) + (p.amount || 0); });
  const t0 = Date.parse(today + 'T00:00:00+02:00');
  extraRev(orders, t0, t0 + 864e5, rev);
  const row = an.series.find((x) => x.d === today) || { views: 0, uniq: 0, start: 0 };
  const pending = orders.filter((o) => o.status === 'pending').length;
  const xWait = orders.reduce((t, o) => t + extrasWaiting(o).filter((x) => !x.auto).length, 0);
  const work = openWork(orders).length;
  const byC = {};
  todays.forEach((o) => { const c = (o.pay && o.pay.country) || 'XX'; byC[c] = (byC[c] || 0) + 1; });
  const text = ['ملخص طلّة النهارده (' + today + ')', 'زيارات: ' + num(row.views) + ' (' + num(row.uniq) + ' زائر)', 'بدأوا يعملوا دعوة: ' + num(row.start), 'طلبات جديدة: ' + num(todays.length) + '، اتفعّل منها ' + num(live.length), 'الإيرادات: ' + moneyMap(rev), 'مستني مراجعة: ' + num(pending)].concat(xWait ? ['خدمات زيادة مستنية مراجعة: ' + num(xWait)] : []).concat(work ? ['خدمات محتاجة شغل: ' + num(work)] : []).concat(Object.keys(byC).length ? ['من: ' + Object.entries(byC).map(([c, n]) => country(c) + ' ' + n).join('، ')] : []).join('\n');
  return (
    <section className="ak-card ak-today">
      <div><h3>النهارده</h3><p className="dim">{num(row.views)} زيارة · {num(todays.length)} طلب · {moneyMap(rev)}</p></div>
      <a className="btn btn--gold btn--sm" href={'https://wa.me/201090858139?text=' + encodeURIComponent(text)} target="_blank" rel="noopener"><Icon n="chat" size={16} />ابعت ملخص النهارده على واتساب</a>
    </section>
  );
}

/* ================================================================== orders */
function Proof({ id, n }) {
  const [src, setSrc] = useState(null);
  const [big, setBig] = useState(false);
  useEffect(() => { call('proof', { q: { id, n } }).then((r) => setSrc(r.proof || '')).catch(() => setSrc('')); }, [id, n]);
  if (src === null) return <p className="dim">بنحمّل الصورة…</p>;
  if (!src) return <p className="dim">مفيش صورة تحويل.</p>;
  return (
    <>
      <button type="button" className="ak-proof" onClick={() => setBig(true)} aria-label="كبّر صورة التحويل"><img src={src} alt="صورة التحويل" /></button>
      {big && <div className="ig-lightbox" role="dialog" aria-modal="true" onClick={() => setBig(false)}><img src={src} alt="صورة التحويل" /></div>}
    </>
  );
}

function EditInv({ id, onClose, onSaved, show, owner }) {
  const [x, setX] = useState(null);
  const [f, setF] = useState(null);
  useEffect(() => {
    call('ainv', { q: { id } }).then((r) => {
      setX(r);
      setF({ n1: r.data.n1 || '', n2: r.data.n2 || '', date: r.data.date || '', time: r.data.time || '', venue: r.data.venue || '', address: r.data.address || '', message: r.data.message || '', st: r.status, note: r.note || '' });
    }).catch((e) => { show(errText(e)); onClose(); });
  }, [id]);
  const save = async () => {
    try { const { st, note, ...data } = f; const r = await call('aedit', { body: { id, data, st, note } }); onSaved(r); show('اتحفظت التعديلات'); onClose(); } catch (e) { show(errText(e)); }
  };
  const del = async () => {
    if (!confirm('تمسح الدعوة دي نهائي، بضيوفها وصورها وردودهم؟ مش هترجع تاني.')) return;
    try { await call('adel', { body: { id } }); onSaved(null, id); show('الدعوة اتمسحت'); onClose(); } catch (e) { show(errText(e)); }
  };
  const up = (k) => (e) => setF({ ...f, [k]: e.target.value });
  const two = x && occById(x.occ).two;
  return (
    <Modal title="تفاصيل الدعوة وتعديلها" onClose={onClose} wide>
      {!x || !f ? <p className="dim">بنحمّل…</p> : (
        <>
          <div className="ak-kpis ak-kpis--sm">
            <Kpi label="ضيوف في القايمة" value={num(x.guests)} /><Kpi label="فتحوا الدعوة" value={num(x.opens)} /><Kpi label="جايين" value={num(x.rsvp.yes)} sub={num(x.rsvp.people) + ' فرد'} /><Kpi label="لسه مش متأكدين" value={num(x.rsvp.maybe)} /><Kpi label="مش جايين" value={num(x.rsvp.no)} /><Kpi label="وصلوا القاعة" value={num(x.checkins)} />
          </div>
          <div className="cr-fields">
            <label className="field">{two ? 'الاسم الأول' : 'الاسم'}<input className="input" value={f.n1} onChange={up('n1')} /></label>
            {two && <label className="field">الاسم التاني<input className="input" value={f.n2} onChange={up('n2')} /></label>}
            <label className="field">التاريخ<input className="input" type="date" value={f.date} onChange={up('date')} /></label>
            <label className="field">الساعة<input className="input" type="time" value={f.time} onChange={up('time')} /></label>
            <label className="field">المكان<input className="input" value={f.venue} onChange={up('venue')} /></label>
            <label className="field">العنوان<input className="input" value={f.address} onChange={up('address')} /></label>
            <label className="field cr-wide">رسالة للضيوف<textarea className="textarea" rows="3" value={f.message} onChange={up('message')} /></label>
            <label className="field">الحالة<select className="input" value={f.st} onChange={up('st')}><option value="live">شغالة</option><option value="pending">مستني مراجعة</option><option value="rejected">موقوفة أو مرفوضة</option></select></label>
            <label className="field">ملحوظة بتظهر لصاحب الدعوة<input className="input" value={f.note} onChange={up('note')} placeholder="مثلًا: التحويل ناقص 100 جنيه" /></label>
          </div>
          <div className="chips ak-actions">
            <button type="button" className="btn btn--gold btn--sm" onClick={save}><Icon n="check" size={16} />احفظ التعديلات</button>
            <a className="btn btn--ghost btn--sm" href={`/i/${id}?p=1`} target="_blank" rel="noopener"><Icon n="eye" size={16} />افتح الدعوة</a>
            {owner && <button type="button" className="btn btn--ghost btn--sm ak-danger" onClick={del}><Icon n="trash" size={16} />امسح الدعوة</button>}
          </div>
        </>
      )}
    </Modal>
  );
}

function OrderCard({ o, onChange, show, owner }) {
  const [busy, setBusy] = useState(false);
  const [note, setNote] = useState('');
  const [proof, setProof] = useState(o.status === 'pending' || o.auto);
  const [edit, setEdit] = useState(false);
  const p = o.pay || {};
  const decide = async (action) => {
    if (action === 'reject' && !note.trim() && !confirm(o.status === 'live' ? 'توقّف الدعوة من غير ما تكتب السبب؟' : 'ترفض من غير ما تكتب السبب؟')) return;
    setBusy(true);
    try { const r = await call('decide', { body: { id: o.id, action, note } }); onChange(r); show(action === 'approve' ? (o.status === 'live' ? 'تمام، التحويل اتراجع' : 'الدعوة اتفعّلت') : (o.status === 'live' ? 'الدعوة اتوقّفت' : 'الطلب اترفض')); } catch (e) { show(errText(e)); }
    setBusy(false);
  };
  return (
    <article className={'ak-order' + (proof ? ' ak-order--proof' : '')}>
      <div className="ak-order__inv"><Invitation design={o.design || 'velvet'} occ={o.occ} n1={o.n1} n2={o.n2} date="" time="" small still /></div>
      <div className="ak-order__body">
        <div className="ak-order__top">
          <h3>{title(o)}</h3>
          <em className={'ak-st ak-st--' + o.status}>{ST[o.status]}</em>
          {o.auto && o.status === 'live' && <em className="ak-st ak-st--auto">اتفعّلت تلقائي</em>}
          {o.news && <em className={'ak-st ak-st--' + (o.news.k === 'moved' ? 'pending' : 'rejected')}>{PLAN_AR[o.news.k]}</em>}
        </div>
        <p className="dim ak-order__meta">اتطلبت {when(o.created)}{o.news && o.news.k === 'wait' ? ' · كانت ' + fmtDate(o.date) + ' واتأجلت' : o.news && o.news.k === 'off' ? ' · كانت ' + fmtDate(o.date) + ' واتلغت' : o.date ? ' · المناسبة ' + fmtDate(o.date) : ''}{o.news && o.news.k === 'moved' && o.news.was && o.news.was.date && o.news.was.date !== o.date ? ' (كانت ' + fmtDate(o.news.was.date) + ')' : ''}{p.country ? ' · ' + flag(p.country) + ' ' + country(p.country) : ''}</p>
        <ul className="ak-kv">
          <li><span>المبلغ</span><b>{money(p.amount, p.cur)}</b></li>
          <li><span>الطريقة</span><b>{METHOD[p.method] || '—'}</b></li>
          <li><span>اسم المحوّل</span><b>{p.payer || '—'}</b></li>
          <li><span>رقمه</span><b dir="ltr">{p.phone ? <a href={wa(p.phone)} target="_blank" rel="noopener">{p.phone}</a> : '—'}</b></li>
          {p.addons && p.addons.length > 0 && <li className="ak-kv__wide"><span>خدمات زيادة</span><b>{addNames(p.addons)}</b></li>}
          {p.ref && <li className="ak-kv__wide"><span>{p.kind === 'promo' ? 'كود خصم' : 'من شريك'}</span><b>{p.ref} · خصم {p.disc || 0}%{p.comm ? ' · عمولته ' + p.comm + '% = ' + money(((p.amount || 0) * p.comm) / 100, p.cur) : ''}</b></li>}
          {o.note && <li className="ak-kv__wide"><span>ملحوظة للعميل</span><b>{o.note}</b></li>}
        </ul>
        {o.status !== 'rejected' && !(o.status === 'live' && !o.auto) && <input className="input ak-reason" placeholder={o.status === 'live' ? 'سبب الإيقاف (بيظهر للعميل)' : 'سبب الرفض (بيظهر للعميل)'} value={note} onChange={(e) => setNote(e.target.value)} />}
        <div className="chips ak-actions">
          {o.status !== 'live' && <button type="button" className="btn btn--gold btn--sm" disabled={busy} onClick={() => decide('approve')}><Icon n="check" size={16} />التحويل وصل، فعّلها</button>}
          {o.status === 'live' && o.auto && <button type="button" className="btn btn--gold btn--sm" disabled={busy} onClick={() => decide('approve')}><Icon n="check" size={16} />التحويل تمام</button>}
          {o.status === 'pending' && <button type="button" className="btn btn--ghost btn--sm" disabled={busy} onClick={() => decide('reject')}>ارفض</button>}
          {o.status === 'live' && <button type="button" className="btn btn--ghost btn--sm" disabled={busy} onClick={() => decide('reject')}>وقّف الدعوة</button>}
          <button type="button" className="btn btn--ghost btn--sm" onClick={() => setProof(!proof)}><Icon n="photo" size={16} />{proof ? 'اخفي التحويل' : 'صورة التحويل'}</button>
          <button type="button" className="btn btn--ghost btn--sm" onClick={() => setEdit(true)}><Icon n="edit" size={16} />التفاصيل والتعديل</button>
        </div>
      </div>
      {proof && <div className="ak-order__proof"><Proof id={o.id} /></div>}
      {(o.extras || []).length > 0 && (
        <div className="ak-order__extras">
          {[...o.extras].reverse().filter((x, i) => x.st === 'pending' || i < 3).map((x) => <ExtraBox key={x.n} o={o} x={x} onChange={onChange} show={show} />)}
        </div>
      )}
      {edit && <EditInv id={o.id} owner={owner} show={show} onClose={() => setEdit(false)} onSaved={onChange} />}
    </article>
  );
}

// an add-on bought after payment: approve (or confirm an automatic one) or refuse it with a reason the customer sees
function ExtraBox({ o, x, onChange, show }) {
  const [busy, setBusy] = useState(false);
  const [note, setNote] = useState('');
  const [proof, setProof] = useState(x.st === 'pending');
  const waiting = x.st === 'pending';
  const act = async (action) => {
    if (action === 'reject' && !note.trim() && !confirm('ترفض من غير ما تكتب السبب؟')) return;
    setBusy(true);
    try { const r = await call('mdecide', { body: { id: o.id, n: x.n, action, note } }); onChange(r); show(action === 'approve' ? (x.auto ? 'تمام، التحويل اتراجع' : 'الخدمة اتفعّلت') : 'طلب الخدمة اترفض'); } catch (e) { show(errText(e)); }
    setBusy(false);
  };
  const hello = `أهلًا${x.payer ? ' ' + x.payer : ''}، معاك طلّة. ${addNames(x.ids)} اتفعّلت على ${title(o)}، وهنبدأ معاك على طول.`;
  return (
    <div className={'ak-extra' + (waiting ? ' ak-extra--pending' : '')}>
      <h4><span>خدمة زيادة بعد الدفع: {addNames(x.ids)}</span><em className={'ak-st ak-st--' + (x.st === 'ok' ? 'live' : x.st === 'no' ? 'rejected' : x.auto ? 'auto' : 'pending')}>{x.st === 'ok' ? 'اتفعّلت' : x.st === 'no' ? 'مرفوضة' : x.auto ? 'اتفعّلت تلقائي' : 'مستنية مراجعة'}</em></h4>
      <ul className="ak-kv">
        <li><span>المبلغ</span><b>{money(x.amount, x.cur)}</b></li>
        <li><span>الطريقة</span><b>{METHOD[x.method] || '—'}</b></li>
        <li><span>اسم المحوّل</span><b>{x.payer || '—'}</b></li>
        <li><span>رقمه</span><b dir="ltr">{x.phone ? <a href={wa(x.phone)} target="_blank" rel="noopener">{x.phone}</a> : '—'}</b></li>
        <li className="ak-kv__wide"><span>اتطلبت</span><b>{when(x.at)}</b></li>
        {x.st === 'no' && x.note && <li className="ak-kv__wide"><span>سبب الرفض</span><b>{x.note}</b></li>}
      </ul>
      {waiting && <input className="input ak-reason" placeholder="سبب الرفض (بيظهر للعميل)" value={note} onChange={(e) => setNote(e.target.value)} />}
      <div className="chips ak-actions">
        {waiting && <button type="button" className="btn btn--gold btn--sm" disabled={busy} onClick={() => act('approve')}><Icon n="check" size={16} />{x.auto ? 'التحويل تمام' : 'التحويل وصل، فعّل الخدمة'}</button>}
        {waiting && <button type="button" className="btn btn--ghost btn--sm" disabled={busy} onClick={() => act('reject')}>{x.auto ? 'وقّف الخدمة' : 'ارفض'}</button>}
        <button type="button" className="btn btn--ghost btn--sm" onClick={() => setProof(!proof)}><Icon n="photo" size={16} />{proof ? 'اخفي التحويل' : 'صورة التحويل'}</button>
        {extraOn(x) && x.phone && <a className="btn btn--ghost btn--sm" href={wa(x.phone) + '?text=' + encodeURIComponent(hello)} target="_blank" rel="noopener"><Icon n="chat" size={16} />كلّمه نبدأ</a>}
      </div>
      {proof && <div className="ak-order__proof"><Proof id={o.id} n={x.n} /></div>}
    </div>
  );
}

function Orders({ orders, setOrders, filter, setFilter, show, owner, reload }) {
  const [q, setQ] = useState('');
  const t = q.trim().toLowerCase();
  const match = (o, s) => s === 'all' || (s === 'auto' ? o.auto && o.status === 'live' : s === 'extras' ? extrasWaiting(o).length > 0 : o.status === s);
  const shown = orders.filter((o) => match(o, filter) && (!t || [o.id, o.n1, o.n2, o.pay && o.pay.payer, o.pay && o.pay.phone, o.pay && o.pay.ref, ...(o.extras || []).flatMap((x) => [x.payer, x.phone])].some((v) => String(v || '').toLowerCase().includes(t))));
  const change = (r, delId) => { setOrders(delId ? orders.filter((x) => x.id !== delId) : orders.map((x) => (x.id === r.id ? { ...x, ...r } : x))); };
  const tabs = [['pending', 'مستني مراجعة'], ['auto', 'اتفعّلت تلقائي'], ['extras', 'خدمات زيادة مستنية'], ['live', 'شغالة'], ['rejected', 'مرفوضة'], ['all', 'الكل']];
  return (
    <>
      <div className="ak-head">
        <h1>الطلبات</h1>
        <div className="ak-head__tools"><input className="input ak-search" type="search" placeholder="دوّر بالاسم أو الموبايل أو الكود" value={q} onChange={(e) => setQ(e.target.value)} aria-label="دوّر في الطلبات" /><button type="button" className="btn btn--ghost btn--sm" onClick={reload}><Icon n="repeat" size={16} />حدّث</button></div>
      </div>
      <div className="chips" role="group" aria-label="نوع الطلبات">{tabs.filter(([s]) => !['auto', 'extras'].includes(s) || s === filter || orders.some((o) => match(o, s))).map(([s, l]) => <button key={s} type="button" className="chip" aria-pressed={filter === s} onClick={() => setFilter(s)}>{l} ({orders.filter((o) => match(o, s)).length})</button>)}</div>
      <div className="ak-list">
        {!shown.length && <p className="dim">{t ? 'مفيش طلب بالكلام ده.' : filter === 'pending' ? 'مفيش طلبات مستنية. كله متراجع.' : 'مفيش طلبات هنا.'}</p>}
        {shown.slice(0, 120).map((o) => <OrderCard key={o.id} o={o} onChange={change} show={show} owner={owner} />)}
      </div>
    </>
  );
}

/* ================================================================== the work behind paid add-ons */
// a ready WhatsApp message for where it stands: starting, in progress, delivered
const WORK_ASK = { vip: 'هنكلّم الضيوف اللي لسه مردّوش، والتقرير هيوصلك هنا.', custom: 'ابعتلنا ذوقكم والألوان اللي بتحبوها، والمصمم هيبعتلكم أول شكل.', video: 'الفيديو هيوصلك هنا أول ما يجهز.', domain: 'ابعتلنا الاسم اللي تحبوه للينك.' };
const WORK_WHAT = { vip: (t) => 'مكالمات ضيوف ' + t, custom: (t) => 'التصميم المخصوص لـ' + t, video: (t) => 'فيديو الستوري لـ' + t, domain: (t) => 'اللينك اللي باسمكم لـ' + t };
function workMsg(o, k, st, payer) {
  const hi = `أهلًا${payer ? ' ' + payer : ''}، معاك طلّة. `;
  if (st === 'done') return `${hi}خلّصنا ${WORK_WHAT[k](title(o))}. لو محتاجين أي حاجة إحنا معاكم.`;
  if (st === 'doing') return `${hi}بنشتغل دلوقتي على ${WORK_WHAT[k](title(o))}، وهنبلّغك أول ما نخلّص.`;
  return `${hi}خدمة ${ADD_AR[k]} اتفعّلت على ${title(o)}، وهنبدأ فيها على طول. ${WORK_ASK[k]}`;
}

function WorkCard({ it, onChange, show }) {
  const { o, k, x, w, st, days } = it;
  const p = o.pay || {};
  const saved = (w && w.note) || '';
  const [note, setNote] = useState(saved);
  const [busy, setBusy] = useState(false);
  useEffect(() => { setNote(saved); }, [w && w.at]);
  const payer = (x ? x.payer : p.payer) || '';
  const phone = (x ? x.phone : p.phone) || p.phone || '';
  const late = workLate(it);
  const save = async (s) => {
    // a note written while it was being worked on («هيوصلك بكرة») would reach the customer, and their phone, as delivered
    if (s === 'done' && st !== 'done' && saved && note.trim() === saved && !confirm(`هتبعت للعميل مع «اتسلّمت» نفس الملحوظة: «${saved}». تمام كده؟`)) return;
    setBusy(true);
    try {
      const r = await call('work', { body: { id: o.id, k, st: s, note: note.trim() } });
      onChange(r);
      show(s !== st ? { todo: 'رجعت «لسه»', doing: 'اتحفظت: شغالين عليها', done: 'اتسلّمت. العميل هيشوفها في «دعواتي»' }[s] : note.trim() !== saved ? 'اتحفظت الملحوظة' : 'اتحفظ');
    } catch (e) { show(e.status === 409 ? 'الدعوة دي مش شغالة دلوقتي.' : errText(e)); }
    setBusy(false);
  };
  return (
    <article className={'ak-card ak-work' + (late ? ' ak-work--late' : '')}>
      <header>
        <h3>{ADD_AR[k]}</h3>
        {days !== null && <em className={'ak-st' + (late ? ' ak-st--rejected' : '')}>{countdown(days)}</em>}
        {o.news && <em className={'ak-st ak-st--' + (o.news.k === 'moved' ? 'pending' : 'rejected')}>{PLAN_AR[o.news.k]}</em>}
      </header>
      <p className="ak-work__inv"><b>{title(o)}</b><span className="dim">{o.date ? (o.news && o.news.k !== 'moved' ? 'كانت ' : '') + fmtDate(o.date) : 'من غير تاريخ'}</span></p>
      <ul className="ak-kv">
        <li><span>اللي دفع</span><b>{payer || '—'}</b></li>
        <li><span>رقمه</span><b dir="ltr">{phone ? <a href={wa(phone)} target="_blank" rel="noopener">{phone}</a> : '—'}</b></li>
        <li className="ak-kv__wide"><span>اتشرت</span><b>{when(x ? x.at : p.at || o.created)} · {x ? 'بعد ما الدعوة اشتغلت' : 'مع الدعوة'}</b></li>
      </ul>
      <div className="chips" role="group" aria-label={'حالة ' + ADD_AR[k]}>
        {WST.map(([s, l]) => <button key={s} type="button" className="chip chip--sm" aria-pressed={st === s} disabled={busy} onClick={() => save(s)}>{l}</button>)}
      </div>
      <label className="field">ملحوظة للعميل (اختياري)<input className="input" value={note} maxLength={240} placeholder="مثلًا: الفيديو اتبعتلك على الواتساب" onChange={(e) => setNote(e.target.value)} /></label>
      {w && <p className="dim ak-work__at">آخر تحديث {when(w.at)}{w.by ? ' · ' + w.by : ''}</p>}
      <div className="chips">
        {note.trim() !== saved && <button type="button" className="btn btn--gold btn--sm" disabled={busy} onClick={() => save(st)}><Icon n="check" size={16} />احفظ الملحوظة</button>}
        {phone && <a className="btn btn--ghost btn--sm" href={wa(phone) + '?text=' + encodeURIComponent(workMsg(o, k, st, payer))} target="_blank" rel="noopener"><Icon n="chat" size={16} />كلّمه</a>}
        <a className="btn btn--ghost btn--sm" href={`/i/${o.id}?p=1`} target="_blank" rel="noopener"><Icon n="eye" size={16} />افتح الدعوة</a>
      </div>
    </article>
  );
}

function Services({ orders, setOrders, show }) {
  const [f, setF] = useState('open');
  const all = workItems(orders);
  const open = all.filter(workOpen).sort(byEvent);
  const done = all.filter((it) => !workOpen(it)).sort((a, b) => (b.w.at || 0) - (a.w.at || 0));
  const lists = { open, done, all: [...open, ...done] };
  const shown = lists[f];
  const change = (r) => setOrders((list) => list.map((o) => (o.id === r.id ? { ...o, ...r } : o)));
  return (
    <>
      <div className="ak-head"><div><h1>الخدمات</h1><p className="dim">كل خدمة مدفوعة على دعوة شغالة، من وقت الدفع أو بعده. العميل بيشوف الحالة والملحوظة في «دعواتي»، ولما تبقى «اتسلّمت» قبل ما المناسبة تخلص بيوصله تنبيه لو مفعّل التنبيهات.</p></div></div>
      <div className="chips" role="group" aria-label="حالة الخدمات">{[['open', 'محتاجة شغل'], ['done', 'اتسلّمت'], ['all', 'الكل']].map(([s, l]) => <button key={s} type="button" className="chip" aria-pressed={f === s} onClick={() => setF(s)}>{l} ({lists[s].length})</button>)}</div>
      {shown.length > 0 && <div className="ak-cards">{shown.map((it) => <WorkCard key={it.o.id + '.' + it.k} it={it} onChange={change} show={show} />)}</div>}
      {!shown.length && <p className="dim">{f === 'open' ? 'مفيش خدمات مستنية شغل. كله اتسلّم.' : f === 'done' ? 'لسه مفيش خدمات اتسلّمت.' : 'لسه مفيش خدمات مدفوعة على دعوات شغالة.'}</p>}
    </>
  );
}

/* ================================================================== websites */
const SST = { draft: 'لسه بيتبني', pending: 'مستني مراجعة', live: 'منشور', rejected: 'مرفوض', off: 'موقوف' };
const SOON_DAYS = 45;
const dayY = (t) => new Date(t).toLocaleDateString('ar-EG', { day: 'numeric', month: 'short', year: 'numeric' });
const daysLeft = (t) => Math.ceil((t - Date.now()) / 86400000);
const renewing = (s) => !!(s.renew && !s.renew.auto);
const endingSoon = (s) => s.status === 'live' && !!s.until && daysLeft(s.until) <= SOON_DAYS;
// a ready WhatsApp message reminding the site's owner to renew
function remindLink(s) {
  const n = daysLeft(s.until);
  const ph = String(s.phone || '').replace(/\D/g, '').replace(/^00/, '').replace(/^0/, '20');
  const txt = `أهلًا${s.name ? ' ' + s.name : ''}، معاك طلّة. اشتراك موقعك ${location.host}/s/${s.handle} ${n <= 0 ? 'خلص يوم' : 'بيخلص يوم'} ${dayY(s.until)}. تقدر تجدّده في دقيقة من صفحة «موقعي»: ${location.origin}/mysite والسنة الجديدة بتبدأ من آخر يوم في اشتراكك، فمش هتخسر ولا يوم.`;
  return 'https://wa.me/' + ph + '?text=' + encodeURIComponent(txt);
}
function SiteRow({ s, onChange, show }) {
  const [proof, setProof] = useState(null);
  const [note, setNote] = useState('');
  const p = s.pay || {};
  const rn = s.renew;
  const left = s.status === 'live' && s.until ? daysLeft(s.until) : null;
  const act = async (action) => {
    if ((action === 'reject' || action === 'off') && !note.trim() && !confirm('من غير ما تكتب السبب؟')) return;
    const done = rn && action === 'approve' ? (rn.auto ? 'تمام، التجديد اتأكد' : 'الموقع اتجدّد سنة كمان') : rn && action === 'reject' ? 'التجديد اترفض، والموقع شغال لحد آخر يوم في اشتراكه' : { approve: 'الموقع اتنشر لمدة سنة', reject: 'اترفض', off: 'الموقع اتوقف', on: 'الموقع رجع' }[action];
    try { const r = await call('sdecide', { body: { h: s.handle, action, note } }); onChange(r); setNote(''); show(done); } catch (e) { show(errText(e)); }
  };
  const loadProof = async () => { if (proof) { setProof(null); return; } try { const r = await call('sproof', { q: { h: s.handle } }); setProof(r.proof || ''); } catch (e) { show(errText(e)); } };
  return (
    <article className="ak-card ak-site">
      <header><h3>{s.name || s.handle}</h3><em className={'ak-st ak-st--' + (s.status === 'live' ? 'live' : s.status === 'pending' ? 'pending' : 'rejected')}>{SST[s.status] || s.status}</em>{s.auto && s.status === 'live' && <em className="ak-st ak-st--auto">اتفعّل تلقائي</em>}
        {rn && <em className={'ak-st ak-st--' + (rn.auto ? 'auto' : 'pending')}>{rn.auto ? 'اتجدّد تلقائي' : 'طلب تجديد'}</em>}
        {left !== null && left <= 0 && <em className="ak-st ak-st--rejected">الاشتراك خلص</em>}
        {left !== null && left > 0 && left <= SOON_DAYS && <em className="ak-st ak-st--pending">{left === 1 ? 'فاضل يوم' : left === 2 ? 'فاضل يومين' : `فاضل ${num(left)} ${left <= 10 ? 'أيام' : 'يوم'}`}</em>}</header>
      <ul className="ak-kv">
        <li><span>اللينك</span><b dir="ltr"><a href={'/s/' + s.handle} target="_blank" rel="noopener">/s/{s.handle}</a></b></li>
        <li><span>النوع</span><b>{s.type === 'me' ? 'موقع شخصي' : 'موقع لشغل'}</b></li>
        <li><span>صاحبه</span><b dir="ltr">{s.owner}</b></li>
        <li><span>اتعمل</span><b>{day(s.created)}</b></li>
        <li><span>المحتوى</span><b>{(s.photos || []).length} صورة · {s.nvid} فيديو · {s.nsvc} خدمة</b></li>
        {s.until && <li><span>شغال لحد</span><b>{dayY(s.until)}</b></li>}
        {p.amount ? <li className="ak-kv__wide"><span>{rn ? 'تحويل التجديد' : 'التحويل'}</span><b>{money(p.amount, p.cur)} · {METHOD[p.method] || p.method} · {p.payer || '—'} <span dir="ltr">{p.phone}</span>{p.country ? ' · ' + flag(p.country) : ''}{p.at ? ' · ' + day(p.at) : ''}</b></li> : null}
        {(s.paid || []).length > 0 && <li className="ak-kv__wide"><span>دفع قبل كده</span><b>{s.paid.map((x) => money(x.amount, x.cur) + (x.at ? ' (' + dayY(x.at) + ')' : '')).join('، ')}</b></li>}
        {s.note && <li className="ak-kv__wide"><span>ملحوظة</span><b>{s.note}</b></li>}
        {s.rnote && <li className="ak-kv__wide"><span>سبب رفض التجديد</span><b>{s.rnote}</b></li>}
      </ul>
      {s.status !== 'draft' && <input className="input ak-reason" placeholder="السبب (بيظهر لصاحب الموقع)" value={note} onChange={(e) => setNote(e.target.value)} />}
      <div className="chips ak-actions">
        {rn ? <>
          <button type="button" className="btn btn--gold btn--sm" onClick={() => act('approve')}><Icon n="check" size={16} />{rn.auto ? 'تحويل التجديد تمام' : 'التحويل وصل، جدّده سنة'}</button>
          <button type="button" className="btn btn--ghost btn--sm" onClick={() => act('reject')}>ارفض التجديد</button>
        </> : <>
          {(s.status === 'pending' || (s.status === 'live' && s.auto)) && <button type="button" className="btn btn--gold btn--sm" onClick={() => act('approve')}><Icon n="check" size={16} />{s.auto ? 'التحويل تمام' : 'التحويل وصل، انشره'}</button>}
          {s.status === 'pending' && <button type="button" className="btn btn--ghost btn--sm" onClick={() => act('reject')}>ارفض</button>}
        </>}
        {endingSoon(s) && !renewing(s) && s.phone && <a className="btn btn--ghost btn--sm" href={remindLink(s)} target="_blank" rel="noopener"><Icon n="chat" size={16} />فكّره يجدّد على واتساب</a>}
        {s.status === 'live' && <button type="button" className="btn btn--ghost btn--sm" onClick={() => act('off')}>وقّف الموقع</button>}
        {s.status === 'off' && <button type="button" className="btn btn--ghost btn--sm" onClick={() => act('on')}>رجّعه</button>}
        {p.amount ? <button type="button" className="btn btn--ghost btn--sm" onClick={loadProof}><Icon n="photo" size={16} />{proof ? 'اخفي التحويل' : 'صورة التحويل'}</button> : null}
      </div>
      {proof && <a href={proof} target="_blank" rel="noopener"><img className="ak-proof" src={proof} alt="صورة التحويل" style={{ maxWidth: 260 }} /></a>}
    </article>
  );
}

function Sites({ show }) {
  const [list, setList] = useState(null);
  const [f, setF] = useState('pending');
  useEffect(() => { call('asites').then((r) => setList(r.sites)).catch((e) => show(errText(e))); }, []);
  if (!list) return <p className="dim">بنحمّل…</p>;
  // "waiting for review" covers new sites and renewals; "ending soon" is live sites in their last weeks or already ended
  const is = (s, k) => (k === 'all' ? true : k === 'pending' ? s.status === 'pending' || renewing(s) : k === 'soon' ? endingSoon(s) : s.status === k);
  const match = (s) => is(s, f);
  return (
    <>
      <div className="ak-head"><div><h1>المواقع</h1><p className="dim">المواقع اللي العملاء بيبنوها من <a href="/mysite">/mysite</a>. بعد ما العميل يرفع التحويل، بتنشر موقعه لمدة سنة. ولما يجدّد، السنة الجديدة بتبدأ من آخر يوم في اشتراكه.</p></div></div>
      <div className="chips" role="group" aria-label="نوع المواقع">{[['pending', 'مستني مراجعة'], ['soon', 'قرب يخلص'], ['live', 'منشور'], ['draft', 'لسه بيتبني'], ['off', 'موقوف'], ['all', 'الكل']].map(([k, l]) => <button key={k} type="button" className="chip" aria-pressed={f === k} onClick={() => setF(k)}>{l} ({list.filter((s) => is(s, k)).length})</button>)}</div>
      <div className="ak-cards">{list.filter(match).map((s) => <SiteRow key={s.handle} s={s} show={show} onChange={(r) => setList(list.map((x) => (x.handle === r.handle ? { ...x, ...r } : x)))} />)}</div>
      {!list.filter(match).length && <p className="dim">مفيش مواقع هنا.</p>}
    </>
  );
}

/* ================================================================== customers */
function Customers({ orders }) {
  const [q, setQ] = useState('');
  const rows = useMemo(() => {
    const m = {};
    orders.forEach((o) => {
      const p = o.pay || {};
      const k = (p.phone || '').replace(/\D/g, '') || p.payer || o.id;
      const r = m[k] || (m[k] = { name: p.payer || '—', phone: p.phone || '', country: p.country || '', orders: 0, live: 0, paid: {}, last: 0, codes: new Set(), occ: new Set() });
      r.orders++; r.occ.add(occById(o.occ).ar);
      if (o.status === 'live') { r.live++; r.paid[p.cur || 'EGP'] = (r.paid[p.cur || 'EGP'] || 0) + (p.amount || 0); }
      (o.extras || []).filter(extraOn).forEach((x) => { r.paid[x.cur || 'EGP'] = (r.paid[x.cur || 'EGP'] || 0) + (x.amount || 0); });
      r.last = Math.max(r.last, o.created); if (p.ref) r.codes.add(p.ref);
    });
    return Object.values(m).sort((a, b) => b.last - a.last);
  }, [orders]);
  const t = q.trim().toLowerCase();
  const shown = rows.filter((r) => !t || (r.name + ' ' + r.phone).toLowerCase().includes(t));
  const csv = () => {
    const lines = [['الاسم', 'الموبايل', 'البلد', 'الطلبات', 'الشغالة', 'المناسبات', 'المدفوع', 'آخر طلب', 'الأكواد'], ...rows.map((r) => [r.name, r.phone, country(r.country), r.orders, r.live, [...r.occ].join(' و'), moneyMap(r.paid), new Date(r.last).toISOString().slice(0, 10), [...r.codes].join(' ')])];
    const blob = new Blob(['﻿' + lines.map((l) => l.map((v) => '"' + String(v).replace(/"/g, '""') + '"').join(',')).join('\n')], { type: 'text/csv;charset=utf-8' });
    const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = 'talla-customers.csv'; a.click();
  };
  return (
    <>
      <div className="ak-head">
        <div><h1>العملاء</h1><p className="dim">{num(rows.length)} عميل، متجمّعين برقم الموبايل اللي حوّلوا منه.</p></div>
        <div className="ak-head__tools"><input className="input ak-search" type="search" placeholder="دوّر بالاسم أو الموبايل" value={q} onChange={(e) => setQ(e.target.value)} aria-label="دوّر في العملاء" /><button type="button" className="btn btn--ghost btn--sm" onClick={csv} disabled={!rows.length}><Icon n="table" size={16} />نزّلهم Excel</button></div>
      </div>
      <div className="ak-table-wrap">
        <table className="ak-table">
          <thead><tr><th>الاسم</th><th>الموبايل</th><th>البلد</th><th>الطلبات</th><th>المناسبات</th><th>المدفوع</th><th>آخر طلب</th><th>كود</th></tr></thead>
          <tbody>{shown.map((r, i) => (
            <tr key={i}><td>{r.name}</td><td dir="ltr">{r.phone ? <a href={wa(r.phone)} target="_blank" rel="noopener">{r.phone}</a> : '—'}</td><td>{r.country ? flag(r.country) + ' ' + country(r.country) : '—'}</td><td>{r.orders} ({r.live} شغالة)</td><td>{[...r.occ].join('، ')}</td><td>{moneyMap(r.paid)}</td><td>{day(r.last)}</td><td>{[...r.codes].join('، ') || '—'}</td></tr>
          ))}</tbody>
        </table>
        {!shown.length && <p className="dim ak-pad">{t ? 'مفيش عميل بالاسم ده.' : 'لسه مفيش عملاء.'}</p>}
      </div>
    </>
  );
}

/* ================================================================== partners */
const PERR = { password: 'الباسورد لازم 8 حروف أو أرقام على الأقل.', code: 'الكود لازم 3 حروف إنجليزي أو أرقام على الأقل.', email: 'الإيميل مش صحيح.', 'email taken': 'الإيميل ده لحساب في الفريق. استخدم إيميل تاني.' };

function PartnerForm({ p, onClose, onSaved, show }) {
  const [f, setF] = useState({ code: p ? p.code : '', name: p ? p.name : '', phone: p ? p.phone || '' : '', email: p ? p.email || '' : '', password: '', disc: p ? p.disc : 10, comm: p ? p.comm : 20, on: p ? p.on !== false : true });
  const [busy, setBusy] = useState(false);
  const up = (k) => (e) => setF({ ...f, [k]: e.target.type === 'checkbox' ? e.target.checked : e.target.value });
  const save = async () => {
    setBusy(true);
    const cap = (v) => Math.min(60, Math.max(0, Math.round(Number(v) || 0)));
    if (Number(f.disc) > 60 || Number(f.comm) > 60) show('أقصى نسبة 60%، اتظبطت على 60.');
    try { const r = await call('partnerput', { body: { ...f, disc: cap(f.disc), comm: cap(f.comm) } }); onSaved(r); show(p ? 'اتحفظ الشريك' : 'الشريك اتعمل. ابعتله اللينك والإيميل والباسورد.'); onClose(); } catch (e) { show(PERR[e.message] || errText(e)); }
    setBusy(false);
  };
  return (
    <Modal title={p ? 'تعديل ' + p.name : 'شريك جديد'} onClose={onClose}>
      <div className="cr-fields ak-fields">
        <label className="field">اسم الشريك<input className="input" value={f.name} onChange={up('name')} placeholder="ندى للتصوير" /></label>
        <label className="field">الكود (حروف إنجليزي أو أرقام)<input className="input" dir="ltr" value={f.code} disabled={!!p} maxLength={16} onChange={(e) => setF({ ...f, code: e.target.value.toUpperCase().replace(/[^A-Z0-9]/g, '') })} placeholder="NADA" /></label>
        <label className="field">خصم للعميل % (لحد 60)<input className="input" type="number" min="0" max="60" dir="ltr" value={f.disc} onChange={up('disc')} /></label>
        <label className="field">عمولة الشريك % (لحد 60)<input className="input" type="number" min="0" max="60" dir="ltr" value={f.comm} onChange={up('comm')} /></label>
        <label className="field">موبايل الشريك<input className="input" dir="ltr" value={f.phone} onChange={up('phone')} placeholder="01…" /></label>
        <label className="field">إيميل دخوله للوحة الشركاء<input className="input" type="email" dir="ltr" value={f.email} onChange={up('email')} placeholder="name@gmail.com" /></label>
        <label className="field cr-wide">{p && p.email ? 'باسورد جديد (سيبه فاضي لو مش هتغيّره)' : 'باسورد دخوله'}<input className="input" dir="ltr" value={f.password} onChange={up('password')} placeholder="8 حروف أو أرقام على الأقل" autoComplete="new-password" /></label>
        <label className="ak-check cr-wide"><input type="checkbox" checked={f.on} onChange={up('on')} />الشريك شغال (لو قفلته، كوده ولينكه هيقفوا ولوحته هتتقفل)</label>
      </div>
      <p className="dim ak-hint">العمولة بتتحسب من المبلغ اللي العميل دفعه فعلًا، بعملته. يعني لو العميل دفع 1,000 ريال والعمولة {Number(f.comm) || 0}%، الشريك ليه {num((1000 * (Number(f.comm) || 0)) / 100)} ريال. الشريك بيشوف زياراته وطلباته وعمولته من <span dir="ltr">{location.host}/partner</span>.</p>
      <button type="button" className="btn btn--gold" disabled={busy} onClick={save}>{p ? 'احفظ' : 'اعمل الشريك'}</button>
    </Modal>
  );
}

function Payout({ p, onClose, show }) {
  const [r, setR] = useState(null);
  const [f, setF] = useState({ amt: '', cur: 'EGP', note: '' });
  useEffect(() => {
    call('pstats', { q: { code: p.code, days: 90 } }).then((x) => {
      setR(x);
      const due = dueOf(x);
      const c = Object.keys(due).find((k) => due[k] > 0) || 'EGP';
      setF((s) => ({ ...s, cur: c, amt: due[c] > 0 ? Math.round(due[c] * 100) / 100 : '' }));
    }).catch((e) => show(errText(e)));
  }, [p.code]);
  const save = async () => {
    if (!(Number(f.amt) > 0)) { show('اكتب المبلغ اللي اتحوّل.'); return; }
    try { await call('payout', { body: { code: p.code, ...f, amt: Number(f.amt) } }); show('اتسجّل التحويل للشريك'); onClose(); } catch (e) { show(errText(e)); }
  };
  const earned = r ? earnedOf(r) : {};
  const paid = r ? paidOf(r) : {};
  const due = r ? dueOf(r) : {};
  return (
    <Modal title={'حساب ' + p.name} onClose={onClose}>
      {!r ? <p className="dim">بنحمّل…</p> : (
        <>
          <div className="ak-kpis ak-kpis--sm">
            <Kpi label="عمولته من الدعوات الشغالة" value={moneyMap(earned)} />
            <Kpi label="اتحوّله" value={moneyMap(paid)} />
            <Kpi label="باقي ليه" value={moneyMap(due)} tone="gold" />
          </div>
          <h3 className="ak-sub">سجّل فلوس حوّلتها له</h3>
          <div className="cr-fields ak-fields">
            <label className="field">المبلغ<input className="input" type="number" min="0" step="any" dir="ltr" value={f.amt} onChange={(e) => setF({ ...f, amt: e.target.value })} /></label>
            <label className="field">العملة<select className="input" value={f.cur} onChange={(e) => setF({ ...f, cur: e.target.value })}>{CURS.map((c) => <option key={c}>{c}</option>)}</select></label>
            <label className="field cr-wide">ملحوظة<input className="input" value={f.note} onChange={(e) => setF({ ...f, note: e.target.value })} placeholder="مثلًا: إنستاباي، عمولة نوفمبر" /></label>
          </div>
          <button type="button" className="btn btn--gold" onClick={save}>سجّل التحويل</button>
          {r.payouts.length > 0 && (<><h3 className="ak-sub">تحويلات قبل كده</h3><ul className="ak-rows">{r.payouts.map((x, i) => <li key={i}><span><b>{money(x.amt, x.cur)}</b><small>{when(x.at)}{x.note ? ' · ' + x.note : ''}</small></span></li>)}</ul></>)}
        </>
      )}
    </Modal>
  );
}
const earnedOf = (r) => { const m = {}; r.orders.filter((o) => o.st === 'live').forEach((o) => { m[o.cur] = (m[o.cur] || 0) + o.comm; }); return m; };
const paidOf = (r) => { const m = {}; r.payouts.forEach((x) => { m[x.cur] = (m[x.cur] || 0) + x.amt; }); return m; };
const dueOf = (r) => { const e = earnedOf(r); const p = paidOf(r); const m = {}; new Set([...Object.keys(e), ...Object.keys(p)]).forEach((c) => { m[c] = Math.round(((e[c] || 0) - (p[c] || 0)) * 100) / 100; }); return m; };

function PartnerReport({ p, onClose, show }) {
  const [days, setDays] = useState(30);
  const [r, setR] = useState(null);
  useEffect(() => { call('pstats', { q: { code: p.code, days } }).then(setR).catch((e) => show(errText(e))); }, [p.code, days]);
  return (
    <Modal title={'تقرير ' + p.name} onClose={onClose} wide>
      <div className="chips" role="group" aria-label="المدة">{[[7, '7 أيام'], [30, '30 يوم'], [90, '90 يوم']].map(([d, l]) => <button key={d} type="button" className="chip" aria-pressed={days === d} onClick={() => setDays(d)}>{l}</button>)}</div>
      {!r ? <p className="dim">بنحمّل…</p> : (
        <>
          <div className="ak-kpis ak-kpis--sm">
            <Kpi label="زيارات من لينكه" value={num(r.clicks.reduce((t, x) => t + x.views, 0))} />
            <Kpi label="بدأوا يعملوا دعوة" value={num(r.clicks.reduce((t, x) => t + x.start, 0))} />
            <Kpi label="طلبات بكوده" value={num(r.orders.length)} sub={num(r.orders.filter((o) => o.st === 'live').length) + ' شغالة'} />
            <Kpi label="باقي ليه" value={moneyMap(dueOf(r))} tone="gold" />
          </div>
          <Bars data={r.clicks} keys={[['views', 'زيارات من لينكه', '#B79CFF'], ['start', 'بدأوا يعملوا دعوة', '#FFC53D']]} label="زيارات لينك الشريك" />
          <h3 className="ak-sub">طلباته</h3>
          {!r.orders.length && <p className="dim">لسه مفيش طلبات بكوده.</p>}
          <ul className="ak-rows">{r.orders.map((o) => <li key={o.id}><span><b>{occById(o.occ).ar} · {when(o.at)}</b><small>{ST[o.st]}{o.country ? ' · ' + flag(o.country) + ' ' + country(o.country) : ''}{o.event ? ' · المناسبة ' + fmtDate(o.event) : ''}</small></span><span className="ak-rows__end"><b>{money(o.amount, o.cur)}</b><small>عمولته {money(o.comm, o.cur)}</small></span></li>)}</ul>
        </>
      )}
    </Modal>
  );
}

function Partners({ cfg, setCfg, orders, an, show }) {
  const [form, setForm] = useState(null);
  const [pay, setPay] = useState(null);
  const [report, setReport] = useState(null);
  const [kit, setKit] = useState(null);
  const list = [...(cfg.partners || [])].sort((a, b) => (b.since || 0) - (a.since || 0));
  const stats = (code) => {
    const mine = orders.filter((o) => o.pay && o.pay.ref === code && o.pay.kind !== 'promo');
    const live = mine.filter((o) => o.status === 'live');
    const earned = {};
    live.forEach((o) => { const p = o.pay; earned[p.cur] = (earned[p.cur] || 0) + ((p.amount || 0) * (p.comm || 0)) / 100; });
    return { mine, live, earned, clicks: (an && an.refs && an.refs[code]) || 0 };
  };
  const del = async (p) => {
    if (!confirm('تمسح ' + p.name + '؟ كوده ولينكه هيقفوا وحسابه هيتمسح. الطلبات اللي جت منه هتفضل زي ما هي.')) return;
    try { await call('partnerdel', { body: { code: p.code } }); setCfg({ ...cfg, partners: (cfg.partners || []).filter((x) => x.code !== p.code) }); show('الشريك اتمسح'); } catch (e) { show(errText(e)); }
  };
  return (
    <>
      <div className="ak-head">
        <div><h1>الشركاء</h1><p className="dim">بلوجرز، تيم ليدرز، منظمين أفراح، مصورين وقاعات. كل شريك ليه كود ولينك يحطه في البايو، وخصم لعملائه، ونسبة من كل طلب، ولوحة يتابع فيها شغله.</p></div>
        <button type="button" className="btn btn--gold btn--sm" onClick={() => setForm({})}><Icon n="plus" size={16} />شريك جديد</button>
      </div>
      {!list.length && <div className="ak-card ak-empty"><p>لسه مفيش شركاء. اعمل أول شريك، وهتطلعله لينك زي <span dir="ltr">{location.host}/?ref=NADA</span> يحطه في البايو.</p></div>}
      <div className="ak-cards">
        {list.map((p) => {
          const s = stats(p.code);
          const link = location.origin + '/?ref=' + p.code;
          return (
            <article key={p.code} className={'ak-card ak-partner' + (p.on === false ? ' off' : '')}>
              <header><h3>{p.name}</h3><span className="ak-code" dir="ltr">{p.code}</span>{p.on === false && <em className="ak-st ak-st--rejected">موقوف</em>}</header>
              <div className="ak-kpis ak-kpis--sm">
                <Kpi label="زيارات من لينكه" value={num(s.clicks)} sub={'آخر ' + ((an && an.series.length) || 30) + ' يوم'} />
                <Kpi label="طلبات" value={num(s.mine.length)} sub={num(s.live.length) + ' شغالة'} />
                <Kpi label="عمولته" value={moneyMap(s.earned)} sub={p.comm + '% من كل طلب'} tone="gold" />
              </div>
              <ul className="ak-kv">
                <li><span>خصم العميل</span><b>{p.disc}%</b></li>
                <li><span>دخول لوحته</span><b dir="ltr">{p.email || 'من غير حساب'}</b></li>
                <li className="ak-kv__wide"><span>اللينك</span><b dir="ltr" className="ak-ellip">{link}</b></li>
              </ul>
              <div className="chips ak-actions">
                <button type="button" className="btn btn--ghost btn--sm" onClick={async () => { await copyText(link); show('اتنسخ لينك ' + p.name); }}><Icon n="copy" size={16} />انسخ اللينك</button>
                <button type="button" className="btn btn--ghost btn--sm" onClick={() => setReport(p)}><Icon n="chart" size={16} />التقرير</button>
                <button type="button" className="btn btn--ghost btn--sm" onClick={() => setKit(p)}><Icon n="photo" size={16} />مواد دعاية</button>
                <button type="button" className="btn btn--ghost btn--sm" onClick={() => setPay(p)}><Icon n="wallet" size={16} />الحساب والتحويلات</button>
                <button type="button" className="btn btn--ghost btn--sm" onClick={() => setForm(p)}><Icon n="edit" size={16} />عدّل</button>
                <button type="button" className="btn btn--ghost btn--sm ak-danger" onClick={() => del(p)} aria-label={'امسح ' + p.name}><Icon n="trash" size={16} /></button>
              </div>
            </article>
          );
        })}
      </div>
      {form && <PartnerForm p={form.code ? form : null} show={show} onClose={() => setForm(null)} onSaved={(r) => setCfg({ ...cfg, partners: [...(cfg.partners || []).filter((x) => x.code !== r.code), r] })} />}
      {pay && <Payout p={pay} show={show} onClose={() => setPay(null)} />}
      {report && <PartnerReport p={report} show={show} onClose={() => setReport(null)} />}
      {kit && <PromoKit p={kit} show={show} admin onClose={() => setKit(null)} />}
    </>
  );
}

/* ================================================================== promo codes */
function Promos({ cfg, setCfg, orders, show }) {
  const [rows, setRows] = useState(cfg.promos || []);
  const [busy, setBusy] = useState(false);
  const usedBy = (c) => orders.filter((o) => o.pay && o.pay.ref === c && o.pay.kind === 'promo');
  const setR = (i, patch) => setRows(rows.map((x, j) => (j === i ? { ...x, ...patch } : x)));
  const taken = new Set((cfg.partners || []).map((x) => x.code));
  const save = async () => {
    const bad = rows.find((x) => x.code.length < 3);
    if (bad) { show('كل كود لازم 3 حروف أو أرقام على الأقل.'); return; }
    const clash = rows.find((x) => taken.has(x.code));
    if (clash) { show('الكود ' + clash.code + ' متاخد لشريك. اختار كود تاني.'); return; }
    setBusy(true);
    if (rows.some((x) => Number(x.disc) > 60)) show('أقصى خصم 60%، اتظبط على 60.');
    try { const r = await call('setconfig', { body: { promos: rows.map((x) => ({ ...x, disc: Math.min(60, Number(x.disc) || 0), max: Number(x.max) || 0 })) } }); setCfg({ ...cfg, promos: r.promos || [] }); setRows(r.promos || []); show('اتحفظت الأكواد'); } catch (e) { show(errText(e)); }
    setBusy(false);
  };
  return (
    <>
      <div className="ak-head">
        <div><h1>أكواد الخصم</h1><p className="dim">كود لأي حد، زي عرض الافتتاح أو كود لعميل زعلان. أكواد البلوجرز اللي بياخدوا عليها نسبة اعملها من «الشركاء».</p></div>
        <button type="button" className="btn btn--gold btn--sm" onClick={() => setRows([...rows, { code: '', disc: 10, max: 0, until: '', note: '', on: true }])}><Icon n="plus" size={16} />كود جديد</button>
      </div>
      <div className="ak-table-wrap">
        <table className="ak-table ak-table--edit">
          <thead><tr><th>الكود</th><th>الخصم % (لحد 60)</th><th>أقصى عدد مرات</th><th>شغال لحد يوم</th><th>وصف</th><th>اتستخدم</th><th>شغال</th><th><span className="ak-sr">امسح</span></th></tr></thead>
          <tbody>{rows.map((x, i) => {
            const used = usedBy(x.code);
            return (
              <tr key={i}>
                <td><input className="input" dir="ltr" value={x.code} maxLength={16} onChange={(e) => setR(i, { code: e.target.value.toUpperCase().replace(/[^A-Z0-9]/g, '') })} placeholder="WELCOME" aria-label="الكود" /></td>
                <td><input className="input" type="number" min="1" max="60" dir="ltr" value={x.disc} onChange={(e) => setR(i, { disc: e.target.value })} aria-label="الخصم %" /></td>
                <td><input className="input" type="number" min="0" dir="ltr" value={x.max || ''} placeholder="من غير حد" onChange={(e) => setR(i, { max: e.target.value })} aria-label="أقصى عدد مرات" /></td>
                <td><input className="input" type="date" value={x.until || ''} onChange={(e) => setR(i, { until: e.target.value })} aria-label="شغال لحد يوم" /></td>
                <td><input className="input" value={x.note || ''} onChange={(e) => setR(i, { note: e.target.value })} placeholder="عرض الافتتاح" aria-label="وصف" /></td>
                <td title={used.map((o) => (o.pay.payer || '') + ' ' + day(o.created)).join('\n')}>{used.length}{x.max ? ' من ' + x.max : ''}</td>
                <td><input type="checkbox" checked={x.on !== false} onChange={(e) => setR(i, { on: e.target.checked })} aria-label="الكود شغال" /></td>
                <td><button type="button" className="ak-x-btn" aria-label={'امسح الكود ' + x.code} onClick={() => setRows(rows.filter((_, j) => j !== i))}><Icon n="trash" size={16} /></button></td>
              </tr>
            );
          })}</tbody>
        </table>
        {!rows.length && <p className="dim ak-pad">لسه مفيش أكواد. دوس «كود جديد».</p>}
      </div>
      {rows.length > 0 && <button type="button" className="btn btn--gold" disabled={busy} onClick={save}>احفظ الأكواد</button>}
      {rows.some((x) => usedBy(x.code).length) && (
        <section className="ak-card">
          <h3>مين استخدم الأكواد</h3>
          <ul className="ak-rows">{orders.filter((o) => o.pay && o.pay.kind === 'promo').slice(0, 50).map((o) => <li key={o.id}><span><b>{o.pay.payer || '—'} · {o.pay.ref}</b><small>{when(o.created)} · {title(o)}</small></span><span className="ak-rows__end"><b>{money(o.pay.amount, o.pay.cur)}</b><em className={'ak-st ak-st--' + o.status}>{ST[o.status]}</em></span></li>)}</ul>
        </section>
      )}
    </>
  );
}

/* ================================================================== designs */
const FOILS = [['gold', 'دهبي'], ['silver', 'فضي'], ['rose', 'روز جولد'], ['none', 'نفس لون الكلام']];
const SEALS = [['gold', 'دهبي'], ['wine', 'نبيتي'], ['blush', 'وردي'], ['navy', 'كحلي']];

function DesignForm({ d, onClose, onSaved, show }) {
  const [f, setF] = useState(d ? { ...d, occ: [...d.occ], zone: [...d.zone] } : { ar: '', en: '', tone: 'light', ink: '#3A3128', soft: '#6E655B', base: '#EDEBE7', foil: 'gold', opener: 'seal', seal: 'gold', zone: [30, 75], occ: ['wedding'] });
  const [img, setImg] = useState(null);
  const [busy, setBusy] = useState(false);
  const pick = async (file) => {
    if (!file) return;
    try {
      const big = await shrinkImage(file, 1920, 0.85, 900000);
      const sm = await shrinkImage(file, 640, 0.8, 150000);
      setImg({ big: big.url, sm: sm.url });
    } catch (e) { show('الصورة دي مش راضية تفتح. جرّب JPG أو PNG.'); }
  };
  const preview = { ...f, id: f.id || 'new', img: img ? img.big : f.img, local: !!img };
  const save = async () => {
    if (!img && !d) { show('ارفع صورة الخلفية الأول.'); return; }
    if (!f.ar.trim()) { show('اكتب اسم التصميم.'); return; }
    if (!f.occ.length) { show('اختار مناسبة واحدة على الأقل.'); return; }
    setBusy(true);
    try {
      const body = { ...f };
      delete body.img; delete body.local; delete body.custom;
      if (img) { body.img = img.big; body.sm = img.sm; }
      const r = await call('dzput', { body });
      onSaved(r); show(d ? 'اتحفظ التصميم' : 'التصميم اتضاف وظاهر للعملاء'); onClose();
    } catch (e) { show(e.message === 'image' ? 'الصورة تقيلة. جرّب صورة أصغر.' : errText(e)); }
    setBusy(false);
  };
  const up = (k) => (e) => setF({ ...f, [k]: e.target.value });
  const tone = (e) => { const v = e.target.value; const dark = v === 'dark'; setF({ ...f, tone: v, ink: dark ? '#F4EBD8' : '#3A3128', soft: dark ? '#CFC5B2' : '#6E655B' }); };
  const z0 = (v) => setF({ ...f, zone: [v, Math.max(v + 15, f.zone[1])] });
  const z1 = (v) => setF({ ...f, zone: [Math.min(f.zone[0], v - 15), v] });
  return (
    <Modal title={d ? 'تعديل ' + d.ar : 'تصميم جديد'} onClose={onClose} wide>
      <div className="ak-dz">
        <div className="ak-dz__pv">
          <Invitation design={preview} occ={f.occ[0] || 'wedding'} small />
          <p className="dim ak-hint">ده شكل الكارت قبل الفتح. الكلام بيتحط في المساحة اللي محددها تحت.</p>
        </div>
        <div>
          <label className="field">صورة الخلفية (طولية، يُفضّل 1080×1920)<input className="input ak-file" type="file" accept="image/*" onChange={(e) => pick(e.target.files[0])} /></label>
          <div className="cr-fields ak-fields">
            <label className="field">اسم التصميم بالعربي<input className="input" value={f.ar} onChange={up('ar')} placeholder="نخيل ذهبي" /></label>
            <label className="field">اسمه بالإنجليزي<input className="input" dir="ltr" value={f.en} onChange={up('en')} placeholder="Golden Palms" /></label>
            <label className="field">الخلفية<select className="input" value={f.tone} onChange={tone}><option value="light">فاتحة (كلام غامق)</option><option value="dark">غامقة (كلام فاتح)</option></select></label>
            <label className="field">لون الأسامي<select className="input" value={f.foil} onChange={up('foil')}>{FOILS.map(([k, l]) => <option key={k} value={k}>{l}</option>)}</select></label>
            <label className="field">لون الكلام<input className="input ak-color" type="color" value={f.ink} onChange={up('ink')} /></label>
            <label className="field">لون الكلام الصغير<input className="input ak-color" type="color" value={f.soft} onChange={up('soft')} /></label>
            <label className="field">طريقة الفتح<select className="input" value={f.opener} onChange={up('opener')}>{OPENERS.map((o) => <option key={o.id} value={o.id}>{o.ar}</option>)}</select></label>
            <label className="field">لون الستارة أو الباب<input className="input ak-color" type="color" value={f.base} onChange={up('base')} /></label>
            {f.opener === 'seal' && <label className="field">لون الختم<select className="input" value={f.seal} onChange={up('seal')}>{SEALS.map(([k, l]) => <option key={k} value={k}>{l}</option>)}</select></label>}
            <label className="field">الكلام يبدأ من {f.zone[0]}% من فوق<input type="range" min="0" max="85" value={f.zone[0]} onChange={(e) => z0(Number(e.target.value))} /></label>
            <label className="field">ويخلص عند {f.zone[1]}%<input type="range" min="15" max="100" value={f.zone[1]} onChange={(e) => z1(Number(e.target.value))} /></label>
          </div>
          <p className="cr-label">يظهر في أنهي مناسبات</p>
          <div className="chips">{OCCASIONS.map((o) => { const on = f.occ.includes(o.id); return <button key={o.id} type="button" className="chip" aria-pressed={on} onClick={() => setF({ ...f, occ: on ? f.occ.filter((x) => x !== o.id) : [...f.occ, o.id] })}>{o.ar}</button>; })}</div>
          <button type="button" className="btn btn--gold ak-save" disabled={busy} onClick={save}>{busy ? 'بنرفع الصورة…' : d ? 'احفظ التصميم' : 'ضيف التصميم'}</button>
        </div>
      </div>
    </Modal>
  );
}

function Designs({ cfg, setCfg, show }) {
  const [form, setForm] = useState(null);
  const [occ, setOcc] = useState('all');
  const [, force] = useState(0);
  const hidden = new Set(cfg.hidden || []);
  const toggle = async (d) => {
    const was = hidden.has(d.id);
    const next = was ? [...hidden].filter((x) => x !== d.id) : [...hidden, d.id];
    try { const r = await call('setconfig', { body: { hidden: next } }); setCfg({ ...cfg, hidden: r.hidden || [] }); show(was ? d.ar + ' رجع يظهر للعملاء' : d.ar + ' اتخفى من الموقع'); } catch (e) { show(errText(e)); }
  };
  const del = async (d) => {
    if (!confirm('تمسح تصميم ' + d.ar + '؟ الدعوات اللي اتعملت بيه هتفضل شغالة.')) return;
    try { await call('dzdel', { body: { id: d.id } }); const i = DESIGNS.findIndex((x) => x.id === d.id); if (i >= 0) DESIGNS.splice(i, 1); force((n) => n + 1); show('التصميم اتمسح'); } catch (e) { show(errText(e)); }
  };
  const saved = (r) => { const i = DESIGNS.findIndex((x) => x.id === r.id); if (i >= 0) DESIGNS[i] = r; else DESIGNS.push(r); force((n) => n + 1); };
  const shown = DESIGNS.filter((d) => occ === 'all' || d.occ.includes(occ));
  return (
    <>
      <div className="ak-head">
        <div><h1>التصاميم</h1><p className="dim">{num(DESIGNS.length)} تصميم، منهم {num(DESIGNS.filter((d) => hidden.has(d.id)).length)} مخفي. ضيف تصميم بصورة خلفية من عندك، أو اخفي أي تصميم. الدعوات اللي اتعملت بتصميم مخفي أو ممسوح بتفضل شغالة.</p></div>
        <button type="button" className="btn btn--gold btn--sm" onClick={() => setForm({})}><Icon n="plus" size={16} />تصميم جديد</button>
      </div>
      <div className="chips" role="group" aria-label="المناسبة">{[['all', 'الكل'], ...OCCASIONS.map((o) => [o.id, o.ar])].map(([k, l]) => <button key={k} type="button" className="chip" aria-pressed={occ === k} onClick={() => setOcc(k)}>{l} ({k === 'all' ? DESIGNS.length : DESIGNS.filter((d) => d.occ.includes(k)).length})</button>)}</div>
      <div className="ak-dzgrid">
        {shown.map((d) => (
          <article key={d.id} className={'ak-dzcard' + (hidden.has(d.id) ? ' off' : '')}>
            <Invitation design={d} occ={occ !== 'all' ? occ : d.occ[0] || 'wedding'} n1="" n2="" date="" time="" small still />
            <div className="ak-dzcard__cap"><b>{d.ar}</b><small>{hidden.has(d.id) ? 'مخفي' : d.custom ? 'من عندك' : d.occ.map((x) => occById(x).ar).join('، ')}</small></div>
            <div className="ak-dzcard__act">
              <button type="button" className="btn btn--ghost btn--sm" onClick={() => toggle(d)}><Icon n="eye" size={16} />{hidden.has(d.id) ? 'اظهره' : 'اخفيه'}</button>
              {d.custom && <button type="button" className="ak-x-btn" aria-label={'عدّل ' + d.ar} onClick={() => setForm(d)}><Icon n="edit" size={16} /></button>}
              {d.custom && <button type="button" className="ak-x-btn ak-danger" aria-label={'امسح ' + d.ar} onClick={() => del(d)}><Icon n="trash" size={16} /></button>}
            </div>
          </article>
        ))}
      </div>
      {form && <DesignForm d={form.id ? form : null} show={show} onClose={() => setForm(null)} onSaved={saved} />}
    </>
  );
}

/* ================================================================== team */
const ROLE = { owner: 'المالك', staff: 'الفريق', partner: 'شريك', customer: 'عميل موقع' };
function Team({ me, show }) {
  const [users, setUsers] = useState(null);
  const [f, setF] = useState({ name: '', email: '', password: '' });
  const [pw, setPw] = useState({ old: '', password: '', again: '' });
  const load = () => call('users').then((r) => setUsers(r.users)).catch((e) => show(errText(e)));
  useEffect(() => { load(); }, []);
  const add = async () => {
    try { await call('useradd', { body: { ...f, role: 'staff' } }); setF({ name: '', email: '', password: '' }); load(); show('اتضاف. ابعتله الإيميل والباسورد ولينك ' + location.host + '/admin'); } catch (e) { show(PERR[e.message] || errText(e)); }
  };
  const del = async (u) => { if (!confirm('تمسح حساب ' + u.name + '؟ مش هيقدر يدخل تاني.')) return; try { await call('userdel', { body: { email: u.email } }); load(); show('الحساب اتمسح'); } catch (e) { show(errText(e)); } };
  const change = async () => {
    if (pw.password !== pw.again) { show('الباسورد الجديد مش زي التأكيد.'); return; }
    try { await call('passwd', { body: { old: pw.old, password: pw.password } }); setPw({ old: '', password: '', again: '' }); show('الباسورد اتغيّر'); } catch (e) { show(e.status === 403 ? 'الباسورد الحالي مش صح.' : PERR[e.message] || errText(e)); }
  };
  return (
    <>
      <div className="ak-head"><div><h1>الفريق والحسابات</h1><p className="dim">كل اللي يقدروا يدخلوا لوحة طلّة. الشركاء بتتعمل حساباتهم من «الشركاء».</p></div></div>
      <div className="ak-grid2">
        <section className="ak-card">
          <h3>كل الحسابات</h3>
          {!users ? <p className="dim">بنحمّل…</p> : (
            <ul className="ak-rows">{users.map((u) => (
              <li key={u.email}>
                <span><b>{u.name}</b><small dir="ltr">{u.email}</small><small>{u.last ? 'آخر دخول ' + when(u.last) : 'لسه مادخلش'}</small></span>
                <span className="ak-rows__end"><em className="ak-st">{ROLE[u.role]}{u.code ? ' · ' + u.code : ''}</em>{me.role === 'owner' && u.role === 'staff' && <button type="button" className="ak-x-btn ak-danger" aria-label={'امسح ' + u.name} onClick={() => del(u)}><Icon n="trash" size={16} /></button>}</span>
              </li>
            ))}</ul>
          )}
        </section>
        <div className="ak-stack">
          {me.role === 'owner' && (
            <section className="ak-card">
              <h3>ضيف حد من فريقك</h3>
              <p className="dim ak-hint">بيقدر يراجع التحويلات ويفعّل ويعدّل الدعوات ويدير الشركاء والأكواد والتصاميم. مايقدرش يمسح دعوات، ولا يغيّر أرقام الدفع، ولا يضيف حد للفريق. ولو كتبت إيميل موجود، الباسورد بتاعه بيتغيّر.</p>
              <div className="cr-fields ak-fields">
                <label className="field">الاسم<input className="input" value={f.name} onChange={(e) => setF({ ...f, name: e.target.value })} /></label>
                <label className="field">الإيميل<input className="input" type="email" dir="ltr" value={f.email} onChange={(e) => setF({ ...f, email: e.target.value })} /></label>
                <label className="field cr-wide">الباسورد<input className="input" dir="ltr" value={f.password} onChange={(e) => setF({ ...f, password: e.target.value })} placeholder="8 حروف أو أرقام على الأقل" autoComplete="new-password" /></label>
              </div>
              <button type="button" className="btn btn--gold btn--sm" onClick={add}><Icon n="plus" size={16} />ضيف للفريق</button>
            </section>
          )}
          {me.viaKey ? (
            <section className="ak-card"><h3>غيّر الباسورد</h3><p className="dim ak-hint">انت داخل بمفتاح الإدارة القديم. اخرج، ومن صفحة الدخول دوس «أول مرة؟» واعمل إيميل وباسورد. بعدها تقدر تغيّر الباسورد من هنا.</p></section>
          ) : (
            <section className="ak-card">
              <h3>غيّر الباسورد بتاعك</h3>
              <div className="cr-fields ak-fields">
                <label className="field cr-wide">الباسورد الحالي<input className="input" type="password" dir="ltr" value={pw.old} onChange={(e) => setPw({ ...pw, old: e.target.value })} autoComplete="current-password" /></label>
                <label className="field">الباسورد الجديد<input className="input" type="password" dir="ltr" value={pw.password} onChange={(e) => setPw({ ...pw, password: e.target.value })} autoComplete="new-password" /></label>
                <label className="field">اكتبه تاني<input className="input" type="password" dir="ltr" value={pw.again} onChange={(e) => setPw({ ...pw, again: e.target.value })} autoComplete="new-password" /></label>
              </div>
              <button type="button" className="btn btn--gold btn--sm" onClick={change}>غيّر الباسورد</button>
            </section>
          )}
        </div>
      </div>
    </>
  );
}

/* ================================================================== settings */
function Settings({ cfg, setCfg, show, owner, me }) {
  const PAY0 = { instapay: '01090858139', vf: '01090858139', name: 'طلّة', intl: '' };
  const [c, setC] = useState({ meta: cfg.meta || '', tiktok: cfg.tiktok || '', pay: { ...PAY0, ...(cfg.pay || {}) }, auto: !!cfg.auto });
  const [busy, setBusy] = useState(false);
  if (!owner) return <><div className="ak-head"><h1>الإعدادات</h1></div><PushCard me={me} show={show} /><div className="ak-card ak-empty"><p>باقي الإعدادات وأرقام الدفع بيغيّرها المالك بس.</p></div></>;
  const save = async () => { setBusy(true); try { const r = await call('setconfig', { body: c }); setCfg(r); show('اتحفظ. ممكن ياخد دقيقة ويظهر في الموقع.'); } catch (e) { show(errText(e)); } setBusy(false); };
  const pay = (k) => (e) => setC({ ...c, pay: { ...c.pay, [k]: e.target.value } });
  return (
    <>
      <div className="ak-head"><h1>الإعدادات</h1></div>
      <PushCard me={me} show={show} />
      <section className="ak-card">
        <h3>تفعيل الدعوات</h3>
        <label className="ak-check"><input type="checkbox" checked={c.auto} onChange={(e) => setC({ ...c, auto: e.target.checked })} />فعّل الدعوة على طول أول ما العميل يرفع صورة التحويل</label>
        <p className="dim ak-hint">العميل مش هيستنى، ودعوته هتشتغل في ساعتها. الطلب هيظهرلك في «الطلبات» تحت «اتفعّلت تلقائي»، ولو التحويل طلع مش صح توقّف الدعوة من هناك بزرار.</p>
      </section>
      <section className="ak-card">
        <h3>أرقام الدفع اللي بتظهر للعملاء</h3>
        <div className="cr-fields ak-fields">
          <label className="field">رقم أو عنوان إنستاباي<input className="input" dir="ltr" value={c.pay.instapay} onChange={pay('instapay')} /></label>
          <label className="field">رقم فودافون كاش<input className="input" dir="ltr" value={c.pay.vf} onChange={pay('vf')} /></label>
          <label className="field">الاسم اللي هيظهر على التحويل<input className="input" value={c.pay.name} onChange={pay('name')} /></label>
          <label className="field cr-wide">الدفع من برّه مصر (حساب بنكي أو IBAN أو أي طريقة)<textarea className="textarea" rows="4" value={c.pay.intl || ''} onChange={pay('intl')} placeholder="مثال: تحويل بنكي على IBAN EG… باسم … في بنك مصر" /></label>
        </div>
      </section>
      <section className="ak-card">
        <h3>بكسل الإعلانات</h3>
        <div className="cr-fields ak-fields">
          <label className="field">Meta Pixel ID (فيسبوك وإنستجرام)<input className="input" dir="ltr" inputMode="numeric" value={c.meta} placeholder="123456789012345" onChange={(e) => setC({ ...c, meta: e.target.value })} /></label>
          <label className="field">TikTok Pixel ID<input className="input" dir="ltr" value={c.tiktok} placeholder="CXXXXXXXXXXXXXXXXX" onChange={(e) => setC({ ...c, tiktok: e.target.value })} /></label>
        </div>
        <p className="dim ak-hint">البكسل بيشتغل في كل صفحات الموقع، وبيسجّل: مشاهدة تصميم، بداية الدفع، رفع صورة التحويل، والشراء بقيمته.</p>
      </section>
      <button type="button" className="btn btn--gold" disabled={busy} onClick={save}>احفظ الإعدادات</button>
    </>
  );
}

/* ================================================================== order alerts on this device (Web Push) */
const pushReg = () => (pushCan() ? navigator.serviceWorker.getRegistration('/admin').catch(() => null) : Promise.resolve(null));

// s: load | on | off | denied | ios (needs the home-screen app) | no (browser can't) | key (signed in with the old admin key)
function usePush(me) {
  const [st, setSt] = useState({ s: 'load' });
  const check = async () => {
    if (!pushCan()) { setSt({ s: onIOS() && !installed() ? 'ios' : 'no' }); return; }
    if (Notification.permission === 'denied') { setSt({ s: 'denied' }); return; }
    if (me.viaKey) { setSt({ s: 'key' }); return; }
    const reg = await pushReg();
    const sub = reg && (await reg.pushManager.getSubscription().catch(() => null));
    setSt({ s: sub && Notification.permission === 'granted' ? 'on' : 'off', sub });
    if (sub && Notification.permission === 'granted') {
      // keep the server's list in step with this device (new key, cleared database)
      try {
        const { key } = await call('pushkey');
        if (keyText(sub.options && sub.options.applicationServerKey) === key) await call('pushsub', { body: { sub: sub.toJSON() } });
        else { await sub.unsubscribe(); setSt({ s: 'off' }); }
      } catch (e) { /* offline: try again next time */ }
    }
  };
  useEffect(() => { check(); }, [me.email]);
  const enable = async () => {
    const perm = await Notification.requestPermission();
    if (perm !== 'granted') { await check(); return perm === 'denied' ? 'denied' : 'later'; }
    const reg = await navigator.serviceWorker.register('/sw.js', { scope: '/admin' });
    await within(navigator.serviceWorker.ready, 15000);
    const { key } = await call('pushkey');
    let sub = await reg.pushManager.getSubscription();
    if (sub && keyText(sub.options && sub.options.applicationServerKey) !== key) { await sub.unsubscribe(); sub = null; }
    if (!sub) sub = await within(reg.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: keyBytes(key) }), 25000);
    await call('pushsub', { body: { sub: sub.toJSON() } });
    setSt({ s: 'on', sub });
    return 'on';
  };
  const disable = async () => {
    const sub = st.sub || (await pushReg().then((r) => r && r.pushManager.getSubscription()));
    if (sub) { try { await call('pushdel', { body: { endpoint: sub.endpoint } }); } catch (e) { /* removed on the next alert anyway */ } await sub.unsubscribe().catch(() => {}); }
    setSt({ s: 'off' });
  };
  return { st, check, enable, disable };
}

const PUSH_NOTE = {
  denied: 'التنبيهات مقفولة للموقع ده من المتصفح. افتحها من إعدادات الموقع (علامة القفل جنب اللينك فوق)، وبعدين دوس «جرّب تاني».',
  ios: 'على الآيفون التنبيهات بتشتغل من أيقونة على الشاشة الرئيسية: افتح الصفحة دي في سفاري، دوس زرار المشاركة واختار «إضافة إلى الشاشة الرئيسية». افتح «إدارة طلّة» من الأيقونة الجديدة، وفعّل التنبيهات من هنا.',
  no: 'المتصفح ده مش بيدعم التنبيهات. افتح الإدارة من كروم على موبايل أندرويد، أو من الكمبيوتر.',
  key: 'التنبيهات محتاجة حساب بإيميل وباسورد. اخرج، ومن صفحة الدخول دوس «أول مرة؟» واعمل حسابك.'
};

async function turnOn(push, show) {
  try {
    const r = await push.enable();
    show(r === 'on' ? 'اتفعّلت. أي طلب جديد هيوصلك تنبيه على الجهاز ده.' : r === 'denied' ? 'المتصفح قفل التنبيهات. افتحها من إعدادات الموقع.' : 'محتاج توافق على التنبيهات عشان تشتغل.');
  } catch (e) { show(e && e.status ? errText(e) : 'الجهاز ده مقدرش يفعّل التنبيهات. جرّب تاني، أو من متصفح كروم.'); }
}

function PushCard({ me, show }) {
  const push = usePush(me);
  const [busy, setBusy] = useState(false);
  const s = push.st.s;
  const run = (fn) => async () => { setBusy(true); try { await fn(); } finally { setBusy(false); } };
  const test = async () => {
    try {
      const r = await call('pushtest', { body: {} });
      show(r.ok ? 'اتبعت تنبيه تجريبي. لو ماظهرش خلال دقيقة، وقّف التنبيهات وفعّلها تاني.' : r.devices ? 'خدمة التنبيهات مارضيتش تستلم. وقّف التنبيهات وفعّلها تاني.' : 'مفيش جهاز متفعّل عليه التنبيهات لسه.');
    } catch (e) { show(errText(e)); }
  };
  return (
    <section className="ak-card ak-push" id="push">
      <h3><Icon n="bell" size={18} /> تنبيهات الطلبات على موبايلك</h3>
      <p className="dim ak-hint">أول ما عميل يرفع صورة تحويل لدعوة أو موقع، هيوصلك تنبيه على الجهاز ده حتى لو الإدارة مقفولة. كل واحد في الفريق يفعّلها على موبايله.</p>
      {s === 'load' && <p className="dim">بنشوف…</p>}
      {s === 'on' && <>
        <p className="ak-push__on"><Icon n="check" size={16} /> التنبيهات شغالة على الجهاز ده</p>
        <div className="ak-actions">
          <button type="button" className="btn btn--gold btn--sm" disabled={busy} onClick={run(test)}>جرّب تنبيه</button>
          <button type="button" className="btn btn--ghost btn--sm" disabled={busy} onClick={run(async () => { await push.disable(); show('وقفت التنبيهات على الجهاز ده.'); })}>وقّف على الجهاز ده</button>
        </div>
      </>}
      {s === 'off' && <button type="button" className="btn btn--gold" disabled={busy} onClick={run(() => { show('بنفعّل التنبيهات…'); return turnOn(push, show); })}>{busy ? 'بنفعّل…' : 'فعّل التنبيهات على الجهاز ده'}</button>}
      {PUSH_NOTE[s] && <p className="ak-note ak-push__note"><span>{PUSH_NOTE[s]}</span></p>}
      {s === 'denied' && <button type="button" className="btn btn--ghost btn--sm" onClick={push.check}>جرّب تاني</button>}
    </section>
  );
}

// a one-time suggestion on the home tab, until alerts are on or the person says not now
function PushNudge({ me, show, go }) {
  const push = usePush(me);
  const [hide, setHide] = useState(() => !!ls.read('talla.pushnudge', ''));
  const [busy, setBusy] = useState(false);
  const s = push.st.s;
  if (hide || !(s === 'off' || s === 'ios')) return null;
  const later = () => { ls.write('talla.pushnudge', '1'); setHide(true); };
  const on = async () => { setBusy(true); show('بنفعّل التنبيهات…'); await turnOn(push, show); setBusy(false); };
  return (
    <div className="ak-note ak-push__nudge">
      <Icon n="bell" size={18} />
      <span>خلّي الطلبات الجديدة توصلك تنبيه على موبايلك، من غير ما تفتح الإدارة.</span>
      <span className="ak-actions">
        {s === 'off' ? <button type="button" className="btn btn--gold btn--sm" disabled={busy} onClick={on}>فعّل التنبيهات</button> : <button type="button" className="btn btn--gold btn--sm" onClick={() => go('settings')}>إزاي؟</button>}
        <button type="button" className="ak-link" onClick={later}>مش دلوقتي</button>
      </span>
    </div>
  );
}

/* ================================================================== app */
function App() {
  const [me, setMe, out] = useMe();
  const first = location.hash.slice(1);
  const [tab, setTab] = useState(NAV.some(([k]) => k === first) ? first : 'home');
  const [filter, setFilter] = useState('pending');
  const [orders, setOrders] = useState(null);
  const [cfg, setCfg] = useState(null);
  const [an, setAn] = useState(null);
  const [days, setDays] = useState(30);
  const [, setDz] = useState(false);
  const [menu, setMenu] = useState(false);
  const [toast, show] = useToast();
  const staff = !!me && (me.role === 'owner' || me.role === 'staff');
  const load = async () => {
    try { const [o, c] = await Promise.all([call('orders'), call('adminconfig')]); setOrders(o.orders); setCfg(c); }
    catch (e) { if (e.status === 403) out(); else show(errText(e)); }
  };
  useEffect(() => {
    if (!staff) return undefined;
    load(); loadDesigns().then(() => setDz(true));
    const iv = setInterval(() => !document.hidden && load(), 45000);
    return () => clearInterval(iv);
  }, [staff]);
  useEffect(() => { if (staff) { setAn(null); call('analytics', { q: { days } }).then(setAn).catch(() => setAn(EMPTY_AN)); } }, [staff, days]);
  // a tapped order alert brings the open admin to the right section with fresh orders
  useEffect(() => {
    if (!staff || !pushCan()) return undefined;
    const onMsg = (e) => { const u = e.data && e.data.go; if (!u) return; const t = String(u).split('#')[1] || 'orders'; if (NAV.some(([k]) => k === t)) go(t, t === 'orders' ? 'pending' : null); load(); };
    navigator.serviceWorker.addEventListener('message', onMsg);
    return () => navigator.serviceWorker.removeEventListener('message', onMsg);
  }, [staff]);
  // signing out also stops this device's order alerts, so the next person on it doesn't get them
  const logout = async () => {
    try {
      const reg = await within(pushReg(), 2000);
      const sub = reg && (await within(reg.pushManager.getSubscription(), 2000));
      if (sub) { await within(call('pushdel', { body: { endpoint: sub.endpoint } }), 3000).catch(() => {}); await sub.unsubscribe(); }
    } catch (e) { /* signing out matters more */ }
    ls.write('talla.admin', ''); out();
  };
  const go = (t, f) => { setTab(t); if (f) setFilter(f); setMenu(false); history.replaceState(null, '', '#' + t); window.scrollTo(0, 0); };
  if (me === undefined) return <main className="ak-login"><p className="dim">بنحمّل…</p></main>;
  if (!me) return <SignIn onIn={setMe} />;
  if (!staff) return <main className="ak-login"><div className="ak-login__box"><Mark size={34} /><h1>{me.role === 'customer' ? 'ده حساب عميل' : 'ده حساب شريك'}</h1><p className="dim">{me.role === 'customer' ? <>موقعك هنا: <a href="/mysite" dir="ltr">{location.host}/mysite</a></> : <>لوحتك هنا: <a href="/partner" dir="ltr">{location.host}/partner</a></>}</p><button type="button" className="btn btn--ghost btn--block" onClick={logout}>اخرج</button></div></main>;
  const pending = orders ? orders.filter((o) => o.status === 'pending').length : 0;
  const owner = me.role === 'owner';
  return (
    <div className="ak">
      <aside className={'ak-side' + (menu ? ' open' : '')}>
        <div className="ak-side__top">
          <a className="logo" href="/"><Mark size={28} /><b>طلّة</b></a>
          <button type="button" className="ak-burger" aria-expanded={menu} aria-label="الأقسام" onClick={() => setMenu(!menu)}><Icon n={menu ? 'close' : 'menu'} size={22} /></button>
        </div>
        <nav aria-label="أقسام الإدارة">
          {NAV.map(([k, l, ic]) => <button key={k} type="button" className={'ak-nav' + (tab === k ? ' on' : '')} aria-current={tab === k ? 'page' : undefined} onClick={() => go(k, k === 'orders' ? 'pending' : null)}><Icon n={ic} size={18} /><span>{l}</span>{k === 'orders' && pending > 0 && <i className="ak-badge">{pending}</i>}</button>)}
        </nav>
        <div className="ak-me"><b>{me.name || 'المالك'}</b><small dir="ltr">{me.email || 'مفتاح الإدارة'}</small><button type="button" className="ak-link" onClick={logout}>اخرج</button></div>
      </aside>
      <main className="ak-main">
        {me.viaKey && <div className="ak-note"><Icon n="lock" size={18} /><span>انت داخل بمفتاح الإدارة القديم. اعمل إيميل وباسورد: اخرج، ومن صفحة الدخول دوس «أول مرة؟».</span></div>}
        {!orders || !cfg ? <p className="dim">بنحمّل…</p> : (
          <>
            {tab === 'home' && <Overview orders={orders} an={an} days={days} setDays={setDays} go={go} nudge={<PushNudge me={me} show={show} go={go} />} />}
            {tab === 'orders' && <Orders orders={orders} setOrders={setOrders} filter={filter} setFilter={setFilter} show={show} owner={owner} reload={load} />}
            {tab === 'work' && <Services orders={orders} setOrders={setOrders} show={show} />}
            {tab === 'sites' && <Sites show={show} />}
            {tab === 'customers' && <Customers orders={orders} />}
            {tab === 'partners' && <Partners cfg={cfg} setCfg={setCfg} orders={orders} an={an} show={show} />}
            {tab === 'promos' && <Promos cfg={cfg} setCfg={setCfg} orders={orders} show={show} />}
            {tab === 'designs' && <Designs cfg={cfg} setCfg={setCfg} show={show} />}
            {tab === 'team' && <Team me={me} show={show} />}
            {tab === 'settings' && <Settings cfg={cfg} setCfg={setCfg} show={show} owner={owner} me={me} />}
          </>
        )}
      </main>
      {toast}
    </div>
  );
}

createRoot(document.getElementById('app')).render(<App />);
