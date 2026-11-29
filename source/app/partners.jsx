import React, { useEffect, useState } from 'react';
import { createRoot } from 'react-dom/client';
import { Page, Icon, PRICES, copyText, useToast, reduceMotion } from './components.jsx';
import { qrPath } from './qr.js';

const REFS = [['دعوة فرح', 'سلمى وآدم', 153], ['دعوة خطوبة وإرسال واتساب', 'مريم ويوسف', 203], ['موقع لشغلك', 'حلويات نور', 677], ['دعوة سبوع', 'يونس', 153], ['دعوة فرح ووضع الباب', 'نور وعمر', 213], ['موقع شخصي', 'زياد', 440]];

function Dash() {
  const [refs, setRefs] = useState(REFS.slice(0, 3).map((r, i) => ({ r, id: i })));
  const [earn, setEarn] = useState(4860);
  const [toast, show] = useToast();
  const qr = qrPath('https://talla-ochre.vercel.app/?ref=OMAR20');
  useEffect(() => { if (reduceMotion()) return undefined; let id = 3; const t = setInterval(() => { const r = REFS[id % REFS.length]; setRefs((x) => [{ r, id }, ...x].slice(0, 4)); setEarn((e) => (e > 14000 ? 4860 : e + r[2])); id++; }, 3200); return () => clearInterval(t); }, []);
  const ready = Math.round(earn * 0.64);
  return (
    <div className="pt-dash">
      <div className="pt-dash__head"><div><small>لوحة الشريك</small><b>عمر للتصوير</b></div>
        <button type="button" className="pt-code" onClick={async () => { await copyText('OMAR20'); show('اتنسخ الكود'); }}><span dir="ltr">OMAR20</span><Icon n="copy" size={16} /></button></div>
      <div className="pt-bal"><small>رصيدك</small><p><b>{earn.toLocaleString('en-US')}</b> ج.م</p>
        <div><span>جاهز للسحب<b>{ready.toLocaleString('en-US')} ج.م</b></span><span>محجوز لحد المناسبة<b>{(earn - ready).toLocaleString('en-US')} ج.م</b></span></div></div>
      <small className="pt-k">آخر طلبات بكودك</small>
      {refs.map(({ r, id }, i) => <div key={id} className="pt-ref" style={i === 0 ? { animation: 'rise .5s ease both' } : undefined}><span><b>{r[0]}</b><small>{r[1]}</small></span><em>+{r[2]} ج.م</em></div>)}
      <div className="pt-qr"><svg viewBox={`0 0 ${qr.size} ${qr.size}`} shapeRendering="crispEdges" role="img" aria-label="كارت QR"><path d={qr.d} fill="#140A33" /></svg><span><b>كارت QR للترابيزة</b><small>اطبعه وحطه في مكانك. أي حد يمسحه يدخل بكودك.</small></span></div>
      <p className="pt-note">الأرقام دي مثال.</p>
      {toast}
    </div>
  );
}

function App() {
  const [f, setF] = useState({ name: '', kind: 'مصوّر', city: '', phone: '', social: '' });
  const [clients, setClients] = useState(6);
  const upd = (p) => setF((v) => ({ ...v, ...p }));
  const monthly = Math.round(clients * PRICES.inv[0] * 0.2);
  const mail = `mailto:privsheko@gmail.com?subject=${encodeURIComponent('طلب انضمام لشركاء طلّة')}&body=${encodeURIComponent(`الاسم: ${f.name}\nالشغل: ${f.kind}\nالمدينة: ${f.city}\nالموبايل: ${f.phone}\nالحساب: ${f.social}`)}`;
  return (
    <Page current="/partners">
      <section className="section">
        <div className="wrap hm-split">
          <div>
            <h1 className="h1" style={{ fontSize: 'clamp(48px,7vw,96px)' }}>كل فرح بيعدّي عليك،<br />ليك نصيب منه.</h1>
            <p className="lead">برنامج شركاء طلّة لمنظمي الأفراح، المصورين، القاعات، الاستوديوهات، وصنّاع المحتوى. لينك وكود باسمك، وكارت QR لمكانك، ونسبة من كل طلب بييجي من عندك.</p>
            <div className="hm-ctas"><a className="btn btn--gold btn--lg" href="#join">انضم دلوقتي</a><a className="btn btn--ghost btn--lg" href="#how">بتكسب إزاي</a></div>
          </div>
          <div style={{ display: 'flex', justifyContent: 'center' }}><Dash /></div>
        </div>
      </section>
      <section className="section" id="how" style={{ background: 'var(--night2)' }}>
        <div className="wrap">
          <h2 className="h2">أربع خطوات، وفلوسك في لوحتك.</h2>
          <ol className="pt-steps">
            {[['شارك لينكك أو كودك', 'حطه في البايو، ابعته بعد أول مقابلة، أو اطبع كارت الـQR على الكاونتر.'], ['العميل يعمل دعوته', 'أي طلب مدفوع بييجي من لينكك أو بكودك بيتحسب ليك، وعميلك ياخد خصم.'], ['نصيبك بيتسجّل', 'بيظهر «محجوز» لحد تاريخ المناسبة.'], ['اسحب فلوسك', 'بعد المناسبة بيبقى «جاهز»، وتطلب سحبه لمحفظتك أو حسابك.']].map(([t, s], i) => <li key={t}><span>{i + 1}</span><b>{t}</b><p>{s}</p></li>)}
          </ol>
          <div className="pt-calc panel">
            <label className="field" style={{ color: 'var(--text)', fontSize: 16 }}>لو بتبعت <b style={{ color: 'var(--gold)' }}>{clients}</b> عملاء في الشهر
              <input type="range" min="1" max="40" value={clients} onChange={(e) => setClients(+e.target.value)} /></label>
            <p className="kpi" style={{ margin: '8px 0 0' }}>{monthly.toLocaleString('en-US')} ج.م <span className="dim" style={{ fontSize: 16 }}>في الشهر من الدعوات بس</span></p>
            <p className="dim" style={{ fontSize: 13, margin: '6px 0 0' }}>الحساب على سعر الدعوة الأساسي ونسبة 20%. الخدمات الإضافية والمواقع بتزوّد نصيبك.</p>
          </div>
        </div>
      </section>
      <section className="section" id="join">
        <div className="wrap" style={{ maxWidth: 760 }}>
          <h2 className="h2">انضم لشركاء طلّة.</h2>
          <p className="lead">املأ بياناتك، وهنراجع طلبك ونبعتلك لينكك وكودك.</p>
          <form className="panel pt-form" onSubmit={(e) => { e.preventDefault(); location.href = mail; }}>
            <label className="field">الاسم<input className="input" required value={f.name} onChange={(e) => upd({ name: e.target.value })} /></label>
            <div className="field">شغلك<div className="chips">{['مصوّر', 'منظم أفراح', 'قاعة', 'استوديو', 'صانع محتوى', 'حاجة تانية'].map((k) => <button key={k} type="button" className="chip" aria-pressed={f.kind === k} onClick={() => upd({ kind: k })}>{k}</button>)}</div></div>
            <div className="hm-names">
              <label className="field">المدينة<input className="input" value={f.city} onChange={(e) => upd({ city: e.target.value })} /></label>
              <label className="field">الموبايل<input className="input" dir="ltr" required inputMode="tel" value={f.phone} onChange={(e) => upd({ phone: e.target.value })} /></label>
            </div>
            <label className="field">لينك حسابك أو موقعك<input className="input" dir="ltr" value={f.social} onChange={(e) => upd({ social: e.target.value })} /></label>
            <button className="btn btn--gold btn--lg btn--block" type="submit">ابعت طلب الانضمام</button>
          </form>
        </div>
      </section>
    </Page>
  );
}

createRoot(document.getElementById('app')).render(<App />);
