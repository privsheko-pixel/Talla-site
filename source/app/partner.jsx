import React, { useEffect, useState } from 'react';
import { createRoot } from 'react-dom/client';
import { Icon, Mark, useToast, copyText } from './components.jsx';
import { occById, fmtDate } from './designs.js';
import { errText } from './api.js';
import { qrPath } from './qr.js';
import { call, SignIn, useMe, Kpi, Bars, money, moneyMap, num, when, flag, country } from './adminkit.jsx';
import { PromoKit, kitDesigns } from './promokit.jsx';
import { artOf } from './designs.js';

const ST = { pending: 'مستني مراجعة التحويل', live: 'اتفعّلت', rejected: 'اترفضت' };

const sumBy = (rows, f) => { const m = {}; rows.forEach((x) => { const [c, v] = f(x); m[c] = (m[c] || 0) + v; }); return m; };
const minus = (a, b) => { const m = {}; new Set([...Object.keys(a), ...Object.keys(b)]).forEach((c) => { m[c] = Math.round(((a[c] || 0) - (b[c] || 0)) * 100) / 100; }); return m; };

function captions(p, link) {
  const off = p.disc ? ` وخدي خصم ${p.disc}%` : '';
  const offG = p.disc ? ` وخذي خصم ${p.disc}%` : '';
  const offE = p.disc ? ` and get ${p.disc}% off` : '';
  return [
    ['مصري', `بتجهزي لفرحك أو خطوبتك؟ 💌\nدعوتك الديجيتال من طلّة بتتفتح زي الهدية، وفيها تأكيد الحضور والخريطة والموسيقى، وبتوصل لكل ضيف باسمه.\nادخلي من اللينك ده${off}:\n${link}`],
    ['خليجي', `تجهزين لعرسك أو ملكتك؟ 💌\nدعوتك الإلكترونية من طلّة تنفتح مثل الهدية، فيها تأكيد الحضور وموقع القاعة وموسيقى، وتوصل لكل ضيف باسمه.\nادخلي من الرابط${offG}:\n${link}`],
    ['قصير للستوري', `دعوة فرحك تتفتح زي الهدية 🎁\nاعمليها من هنا${off}: ${link}`],
    ['English', `Planning your wedding? 💌\nTalla invitations open like a gift, with RSVP, maps and music, and every guest gets their own link.\nUse my link${offE}:\n${link}`]
  ];
}

function QrCard({ link, code, show }) {
  const { d, size } = qrPath(link);
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${size} ${size}" shape-rendering="crispEdges"><rect width="${size}" height="${size}" fill="#fff"/><path d="${d}" fill="#140A33"/></svg>`;
  const save = () => {
    const img = new Image();
    img.onload = () => {
      const c = document.createElement('canvas'); c.width = 1024; c.height = 1024;
      const g = c.getContext('2d'); g.imageSmoothingEnabled = false; g.drawImage(img, 0, 0, 1024, 1024);
      c.toBlob((b) => { const a = document.createElement('a'); a.href = URL.createObjectURL(b); a.download = 'talla-' + code + '-qr.png'; a.click(); });
    };
    img.onerror = () => show('مقدرناش نعمل الصورة. خد سكرين شوت للكود.');
    img.src = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(svg);
  };
  return (
    <div className="pp-qrbox">
      <div className="pp-qr" dangerouslySetInnerHTML={{ __html: svg }} role="img" aria-label="كود QR للينك بتاعك" />
      <button type="button" className="btn btn--ghost btn--sm btn--block" onClick={save}><Icon n="qr" size={16} />نزّل الـ QR</button>
    </div>
  );
}

function Password({ show }) {
  const [pw, setPw] = useState({ old: '', password: '', again: '' });
  const change = async () => {
    if (pw.password !== pw.again) { show('الباسورد الجديد مش زي التأكيد.'); return; }
    try { await call('passwd', { body: { old: pw.old, password: pw.password } }); setPw({ old: '', password: '', again: '' }); show('الباسورد اتغيّر'); } catch (e) { show(e.status === 403 ? 'الباسورد الحالي مش صح.' : e.message === 'password' ? 'الجديد لازم 8 حروف أو أرقام على الأقل.' : errText(e)); }
  };
  return (
    <section className="ak-card">
      <h3>غيّر الباسورد</h3>
      <div className="cr-fields ak-fields">
        <label className="field cr-wide">الباسورد الحالي<input className="input" type="password" dir="ltr" value={pw.old} onChange={(e) => setPw({ ...pw, old: e.target.value })} autoComplete="current-password" /></label>
        <label className="field">الجديد<input className="input" type="password" dir="ltr" value={pw.password} onChange={(e) => setPw({ ...pw, password: e.target.value })} autoComplete="new-password" /></label>
        <label className="field">اكتبه تاني<input className="input" type="password" dir="ltr" value={pw.again} onChange={(e) => setPw({ ...pw, again: e.target.value })} autoComplete="new-password" /></label>
      </div>
      <button type="button" className="btn btn--gold btn--sm" onClick={change}>غيّر الباسورد</button>
    </section>
  );
}

function Portal({ me, out, show }) {
  const [days, setDays] = useState(30);
  const [r, setR] = useState(null);
  const [err, setErr] = useState('');
  const [kit, setKit] = useState(false);
  useEffect(() => { setR(null); call('pstats', { q: { days } }).then((x) => { setR(x); setErr(''); }).catch((e) => { if (e.status === 403) out(); else setErr(errText(e)); }); }, [days]);
  if (err) return <p className="cr-err" role="alert">{err}</p>;
  if (!r) return <p className="dim">بنحمّل أرقامك…</p>;
  const p = r.partner;
  const link = location.origin + '/?ref=' + p.code;
  const views = r.clicks.reduce((t, x) => t + x.views, 0);
  const started = r.clicks.reduce((t, x) => t + x.start, 0);
  const live = r.orders.filter((o) => o.st === 'live');
  const earned = sumBy(live, (o) => [o.cur, o.comm]);
  const paid = sumBy(r.payouts, (x) => [x.cur, x.amt]);
  const due = minus(earned, paid);
  const waShare = 'https://wa.me/?text=' + encodeURIComponent(captions(p, link)[0][1]);
  return (
    <>
      <div className="ak-head">
        <div><h1>أهلًا {p.name}</h1><p className="dim">كودك <b className="ak-code" dir="ltr">{p.code}</b>{p.on ? '' : ' · حسابك موقوف دلوقتي، كلّم فريق طلّة.'}</p></div>
        <div className="chips" role="group" aria-label="المدة">{[[7, '7 أيام'], [30, '30 يوم'], [90, '90 يوم']].map(([d, l]) => <button key={d} type="button" className="chip" aria-pressed={days === d} onClick={() => setDays(d)}>{l}</button>)}</div>
      </div>
      <section className="ak-card pp-link">
        <div>
          <h3>لينكك</h3>
          <p className="dim ak-hint">حطه في البايو أو في الستوري. أي حد يدخل منه بياخد خصم {p.disc}% على دعوته، وانت بتاخد {p.comm}% من المبلغ اللي دفعه، بنفس عملته. ولو حد كتب كودك <b dir="ltr">{p.code}</b> وهو بيدفع، بيتحسبلك برضه.</p>
          <div className="pp-url"><code>{link}</code></div>
          <div className="chips">
            <button type="button" className="btn btn--gold btn--sm" onClick={async () => { await copyText(link); show('اتنسخ اللينك'); }}><Icon n="copy" size={16} />انسخ اللينك</button>
            <a className="btn btn--ghost btn--sm" href={waShare} target="_blank" rel="noopener"><Icon n="chat" size={16} />ابعته واتساب</a>
          </div>
        </div>
        <QrCard link={link} code={p.code} show={show} />
      </section>
      <div className="ak-kpis">
        <Kpi label="زيارات من لينكك" value={num(views)} sub={'آخر ' + days + ' يوم'} />
        <Kpi label="بدأوا يعملوا دعوة" value={num(started)} />
        <Kpi label="طلبات بكودك" value={num(r.orders.length)} sub={num(live.length) + ' اتفعّلت'} />
        <Kpi label="عمولتك" value={moneyMap(earned)} sub="من الدعوات اللي اتفعّلت" tone="gold" />
        <Kpi label="اتحوّلك" value={moneyMap(paid)} tone="mint" />
        <Kpi label="باقي ليك" value={moneyMap(due)} tone="gold" />
      </div>
      <section className="ak-card"><h3>الزيارات من لينكك كل يوم</h3><Bars data={r.clicks} keys={[['views', 'زيارات', '#B79CFF'], ['start', 'بدأوا يعملوا دعوة', '#FFC53D']]} label="الزيارات من لينكك كل يوم" /></section>
      <div className="ak-grid2">
        <section className="ak-card">
          <h3>الطلبات اللي جت منك</h3>
          {!r.orders.length && <p className="dim">لسه مفيش طلبات. انشر لينكك، وأول ما حد يطلب هيظهر هنا.</p>}
          <ul className="ak-rows">{r.orders.map((o) => <li key={o.id}><span><b>{occById(o.occ).ar}{o.country ? ' · ' + flag(o.country) + ' ' + country(o.country) : ''}</b><small>{when(o.at)}{o.event ? ' · المناسبة ' + fmtDate(o.event) : ''}</small></span><span className="ak-rows__end"><span className="pp-amt"><b>{money(o.comm, o.cur)}</b><small>من {money(o.amount, o.cur)}</small></span><em className={'ak-st ak-st--' + o.st}>{ST[o.st]}</em></span></li>)}</ul>
        </section>
        <section className="ak-card">
          <h3>الفلوس اللي اتحوّلتلك</h3>
          {!r.payouts.length && <p className="dim">لسه متحوّلكش حاجة. كل تحويل فريق طلّة بيعمله بيتسجّل هنا.</p>}
          <ul className="ak-rows">{r.payouts.map((x, i) => <li key={i}><span><b>{money(x.amt, x.cur)}</b><small>{when(x.at)}{x.note ? ' · ' + x.note : ''}</small></span></li>)}</ul>
          <p className="dim ak-hint">العمولة بتتحسب على الدعوات اللي اتفعّلت بس. لو عندك سؤال عن حسابك كلّمنا واتساب على <a href="https://wa.me/201090858139" target="_blank" rel="noopener" dir="ltr">01090858139</a>.</p>
        </section>
      </div>
      <section className="ak-card pp-kit">
        <div>
          <h3>مواد دعاية جاهزة باسمك</h3>
          <p className="dim ak-hint">ستوري وبوست بتصاميم طلّة الحقيقية وكودك <b dir="ltr">{p.code}</b> عليهم، وفلاير A4 فيه QR بلينكك تطبعه وتحطه في مكانك. اختار اللهجة والمناسبات، ونزّلها صورة أو احفظها PDF.</p>
          <button type="button" className="btn btn--gold btn--sm" onClick={() => setKit(true)}><Icon n="photo" size={16} />اعمل مواد الدعاية</button>
        </div>
        <div className="pp-kit__fan" aria-hidden="true">{kitDesigns('wedding', 'eg').map((x) => <img key={x.d.id} src={artOf(x.d, true)} alt="" loading="lazy" />)}</div>
      </section>
      {kit && <PromoKit p={p} show={show} onClose={() => setKit(false)} />}
      <section className="ak-card">
        <h3>كلام جاهز تنشره</h3>
        <p className="dim ak-hint">انسخ وانشر في البوست أو الستوري أو الواتساب. اللينك بتاعك جوه الكلام.</p>
        <div className="pp-caps">{captions(p, link).map(([l, t]) => <div key={l} className="pp-cap"><b>{l}</b><p dir={l === 'English' ? 'ltr' : 'rtl'}>{t}</p><button type="button" className="btn btn--ghost btn--sm" onClick={async () => { await copyText(t); show('اتنسخ'); }}><Icon n="copy" size={16} />انسخ</button></div>)}</div>
      </section>
      <Password show={show} />
    </>
  );
}

function App() {
  const [me, setMe, out] = useMe();
  const [toast, show] = useToast();
  if (me === undefined) return <main className="ak-login"><p className="dim">بنحمّل…</p></main>;
  if (!me) return <SignIn onIn={setMe} partner />;
  if (me.role !== 'partner') return <main className="ak-login"><div className="ak-login__box"><Mark size={34} /><h1>ده حساب إدارة</h1><p className="dim">تقرير كل شريك موجود في لوحة الإدارة، قسم «الشركاء».</p><a className="btn btn--gold btn--block" href="/admin#partners">افتح لوحة الإدارة</a><button type="button" className="btn btn--ghost btn--block" onClick={out}>اخرج</button></div></main>;
  return (
    <div className="pp">
      <header className="pp-top"><a className="logo" href="/"><Mark size={28} /><b>طلّة</b></a><span className="pp-tag">لوحة الشركاء</span><button type="button" className="ak-link" onClick={out}>اخرج</button></header>
      <Portal me={me} out={out} show={show} />
      {toast}
    </div>
  );
}

createRoot(document.getElementById('app')).render(<App />);
