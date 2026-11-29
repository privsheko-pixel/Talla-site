import React, { useEffect, useMemo, useState } from 'react';
import { createRoot } from 'react-dom/client';
import { Invitation, Opener, PhoneScreen, Icon, Mark, HelpButton, HELP_URL, useToast, copyText, wa, ADDONS, PRICES, money, useCur, CurrencyPicker } from './components.jsx';
import { OCCASIONS, DESIGNS, OPENERS, designsFor, occById, designById } from './designs.js';
import { blankInvite, getInvite, saveInvite, shareUrl } from './store.js';

const PAYMENTS_LIVE = false; // flip when a payment provider is connected
const STEPS = ['المناسبة', 'الأسامي', 'التصميم', 'التفاصيل', 'المعاينة والنشر'];
const OCC_ICON = { wedding: 'heart', engage: 'spark', katb: 'edit', henna: 'spark', sebou: 'gift', bday: 'gift', grad: 'user', gather: 'users' };
const PAY = [['instapay', 'إنستاباي'], ['wallet', 'محفظة موبايل'], ['fawry', 'فوري'], ['card', 'كارت'], ['apple', 'Apple Pay']];

function initial() {
  const q = new URLSearchParams(location.search);
  const id = q.get('id');
  const ex = id && getInvite(id);
  if (ex) return [ex, 4];
  const b = blankInvite(q.get('occ') || 'wedding');
  if (q.get('design')) { b.design = q.get('design'); b.opener = designById(b.design).opener; }
  if (q.get('n1')) b.n1 = q.get('n1');
  if (q.get('n2')) b.n2 = q.get('n2');
  return [b, q.get('design') ? 1 : 0];
}

function Preview({ inv, big }) {
  const [k, setK] = useState(0);
  const d = designById(inv.design);
  return (
    <div className="cr-prev">
      <div className={'phone' + (big ? ' phone--big' : '')}>
        <PhoneScreen design={d} overlay={k > 0 ? <Opener key={k} kind={inv.opener} seal={d.seal} title="افتح دعوتك" /> : null}>
          <Invitation design={d} occ={inv.occ} n1={inv.n1} n2={inv.n2} date={inv.date} time={inv.time} venue={inv.venue} lang={inv.lang === 'en' ? 'en' : 'ar'} />
        </PhoneScreen>
      </div>
      <button type="button" className="btn btn--ghost btn--sm" onClick={() => setK(k + 1)}><Icon n="play" size={16} />جرّب الفتح زي الضيف</button>
    </div>
  );
}

function MiniPreview({ inv, onOpen }) {
  const d = designById(inv.design);
  return (
    <button type="button" className="cr-mini" onClick={onOpen} aria-label="شوف المعاينة بالشاشة الكاملة">
      <span className="cr-mini__inv"><Invitation design={d} occ={inv.occ} n1={inv.n1} n2={inv.n2} date={inv.date} time={inv.time} venue={inv.venue} lang={inv.lang === 'en' ? 'en' : 'ar'} /></span>
      <span className="cr-mini__txt">
        <b>{d.ar}</b>
        <small>المعاينة بتتغيّر وانتو بتكتبوا.</small>
        <em><Icon n="eye" size={16} />شوفها كبيرة وجرّب الفتح</em>
      </span>
    </button>
  );
}

function Rows({ items, setItems, a, b, pa, pb, typeA = 'text', add }) {
  return (
    <div className="cr-rows">
      {items.map((it, i) => (
        <div key={i} className="cr-row">
          <input className="input" type={typeA} value={it[a]} placeholder={pa} aria-label={pa} onChange={(e) => setItems(items.map((x, j) => (j === i ? { ...x, [a]: e.target.value } : x)))} style={{ maxWidth: typeA === 'time' ? 150 : 120 }} />
          <input className="input" value={it[b]} placeholder={pb} aria-label={pb} onChange={(e) => setItems(items.map((x, j) => (j === i ? { ...x, [b]: e.target.value } : x)))} />
          <button type="button" className="cr-x" aria-label="امسح" onClick={() => setItems(items.filter((_, j) => j !== i))}><Icon n="trash" size={18} /></button>
        </div>
      ))}
      <button type="button" className="btn btn--ghost btn--sm" onClick={() => setItems([...items, add])}><Icon n="plus" size={16} />ضيف سطر</button>
    </div>
  );
}

function App() {
  const [[inv0, s0]] = useState(initial);
  const [inv, setInv] = useState(inv0);
  const [step, setStep] = useState(s0);
  const [full, setFull] = useState(false);
  const [done, setDone] = useState(null);
  const [pay, setPay] = useState('instapay');
  const [cur, setCur] = useCur();
  const [toast, show] = useToast();
  const m = money(cur);
  const o = occById(inv.occ);
  const upd = (p) => setInv((v) => ({ ...v, ...p }));
  useEffect(() => { if (step > 0 || inv.n1) saveInvite(inv); }, [inv, step]);
  useEffect(() => { window.scrollTo({ top: 0, behavior: 'smooth' }); }, [step]);
  const designs = useMemo(() => designsFor(inv.occ), [inv.occ]);
  const chosen = ADDONS.filter((a) => (inv.addons || []).includes(a.id));
  const total = m.val(PRICES.inv) + chosen.reduce((t, a) => t + m.val(a.p), 0);
  const canNext = step !== 1 || (inv.n1 || '').trim().length > 0;

  const publish = async () => {
    const next = saveInvite({ ...inv, status: 'published', publishedAt: Date.now(), pay });
    setInv(next);
    const url = await shareUrl(next);
    setDone(url);
  };

  return (
    <div className={'cr' + (step === 0 ? ' cr--first' : '')}>
      <header className="cr-top">
        <div className="wrap cr-top__in">
          <a className="logo" href="/" aria-label="طلّة"><Mark size={26} /><b style={{ fontSize: 26 }}>طلّة</b></a>
          <ol className="cr-steps" aria-label="خطوات">
            {STEPS.map((s, i) => (
              <li key={s}><button type="button" aria-current={i === step ? 'step' : undefined} className={i < step ? 'done' : i === step ? 'on' : ''} onClick={() => (i <= step || (inv.n1 && i <= 4)) && setStep(i)}><span>{i + 1}</span><em>{s}</em></button></li>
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
              <p className="lead">اختاروا المناسبة، وهنرتّبلكم التصاميم اللي تناسبها.</p>
              <div className="cr-occ">
                {OCCASIONS.map((x) => (
                  <button type="button" key={x.id} className={'cr-tile' + (inv.occ === x.id ? ' on' : '')} aria-pressed={inv.occ === x.id} onClick={() => { upd({ occ: x.id }); setStep(1); }}>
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
              <p className="lead">اكتبوها زي ما تحبوا تظهر. تقدروا تغيّروها في أي وقت قبل وبعد النشر.</p>
              <MiniPreview inv={inv} onOpen={() => setFull(true)} />
              <div className="cr-fields">
                <label className="field">{o.l1}<input className="input" value={inv.n1} placeholder={o.d1} maxLength={24} onChange={(e) => upd({ n1: e.target.value })} autoFocus /></label>
                {o.two && <label className="field">{o.l2}<input className="input" value={inv.n2} placeholder={o.d2} maxLength={24} onChange={(e) => upd({ n2: e.target.value })} /></label>}
              </div>
              <p className="cr-label">لغة الدعوة</p>
              <div className="chips">
                {[['ar', 'عربي'], ['en', 'English'], ['both', 'الاتنين، والضيف يختار']].map(([k, l]) => <button type="button" key={k} className="chip" aria-pressed={inv.lang === k} onClick={() => upd({ lang: k })}>{l}</button>)}
              </div>
            </div>
          )}

          {step === 2 && (
            <div className="cr-step">
              <h1 className="h3">اختاروا التصميم</h1>
              <p className="lead">كل تصميم بيتحرك، وأساميكم عليه. اللي فوق هما الأنسب لـ{o.ar}.</p>
              <div className="cr-designs">
                {designs.map((d) => (
                  <button type="button" key={d.id} className={'cr-design' + (inv.design === d.id ? ' on' : '')} aria-pressed={inv.design === d.id} onClick={() => upd({ design: d.id, opener: d.opener })}>
                    <span className="cr-design__card"><Invitation design={d} occ={inv.occ} n1={inv.n1} n2={inv.n2} date={inv.date} time="" small lang={inv.lang === 'en' ? 'en' : 'ar'} /></span>
                    <span className="cr-design__name">{d.ar}</span>
                    {inv.design === d.id && <span className="cr-design__tick"><Icon n="check" size={16} sw={3} /></span>}
                  </button>
                ))}
              </div>
              <p className="cr-label">الضيف يفتحها إزاي؟</p>
              <div className="chips">
                {OPENERS.map((x) => <button type="button" key={x.id} className="chip" aria-pressed={inv.opener === x.id} onClick={() => upd({ opener: x.id })}>{x.ar}</button>)}
                <button type="button" className="chip" aria-pressed={inv.opener === 'none'} onClick={() => upd({ opener: 'none' })}>من غير</button>
              </div>
              <button type="button" className="btn btn--ghost" style={{ marginTop: 22 }} onClick={() => setFull(true)}><Icon n="eye" size={18} />شوفها بالشاشة الكاملة</button>
            </div>
          )}

          {step === 3 && (
            <div className="cr-step">
              <h1 className="h3">تفاصيل اليوم</h1>
              <p className="lead">اللي هتكتبوه هنا هيظهر في صفحة الدعوة تحت التصميم.</p>
              <MiniPreview inv={inv} onOpen={() => setFull(true)} />
              <div className="cr-fields">
                <label className="field">التاريخ<input className="input" type="date" value={inv.date} onChange={(e) => upd({ date: e.target.value })} /></label>
                <label className="field">الساعة<input className="input" type="time" value={inv.time} onChange={(e) => upd({ time: e.target.value })} /></label>
                <label className="field">المكان<input className="input" value={inv.venue} placeholder="قاعة النيل" onChange={(e) => upd({ venue: e.target.value })} /></label>
                <label className="field">العنوان<input className="input" value={inv.address} placeholder="كورنيش المعادي، القاهرة" onChange={(e) => upd({ address: e.target.value })} /></label>
                <label className="field cr-wide">لينك الخريطة (اختياري)<input className="input" dir="ltr" value={inv.map} placeholder="https://maps.google.com/…" onChange={(e) => upd({ map: e.target.value })} /></label>
                <label className="field cr-wide">بدعوة من (اختياري)<input className="input" value={inv.hosts} placeholder="عائلتي الشافعي والمصري" onChange={(e) => upd({ hosts: e.target.value })} /></label>
                <label className="field cr-wide">كلمة لضيوفكم (اختياري)<textarea className="textarea" value={inv.message} placeholder="بكل الحب، بندعوكم تشاركونا فرحتنا." onChange={(e) => upd({ message: e.target.value })} /></label>
              </div>
              <p className="cr-label">برنامج اليوم (اختياري)</p>
              <Rows items={inv.program || []} setItems={(v) => upd({ program: v })} a="time" b="title" pa="الساعة" pb="كتب الكتاب، الزفّة…" typeA="time" add={{ time: '20:00', title: '' }} />
              <p className="cr-label">حكايتكم (اختياري)</p>
              <Rows items={inv.story || []} setItems={(v) => upd({ story: v })} a="year" b="text" pa="السنة" pb="اتقابلنا أول مرة…" add={{ year: '', text: '' }} />
            </div>
          )}

          {step === 4 && (
            <div className="cr-step">
              <h1 className="h3">جاهزة؟ انشروها.</h1>
              <p className="lead">دي دعوتكم زي ما الضيوف هيشوفوها. بعد النشر هتضيفوا ضيوفكم ويوصل كل واحد لينك باسمه.</p>
              <div className="cr-only-m"><Preview inv={inv} /></div>
              <div className="cr-pay panel">
                <div className="cr-pay__head">
                  <div><p className="dim" style={{ margin: 0, fontSize: 14 }}>الدعوة، دفعة واحدة</p><p className="kpi" style={{ margin: '4px 0 0' }}>{m.str(m.val(PRICES.inv))}</p></div>
                  <CurrencyPicker cur={cur} setCur={setCur} />
                </div>
                <p className="cr-label">خدمات زيادة</p>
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
                <p className="cr-label">طريقة الدفع</p>
                <div className="chips">{PAY.map(([k, l]) => <button type="button" key={k} className="chip" aria-pressed={pay === k} onClick={() => setPay(k)}>{l}</button>)}</div>
                <div className="cr-total"><span>الإجمالي</span><b>{m.str(total)}</b></div>
                <button type="button" className="btn btn--gold btn--lg btn--block" onClick={publish}>{PAYMENTS_LIVE ? `ادفع ${m.str(total)} وانشر` : 'انشر الدعوة'}</button>
                {!PAYMENTS_LIVE && <p className="dim" style={{ fontSize: 13, margin: '10px 0 0', textAlign: 'center' }}>الدفع الأونلاين بيتفعّل قريب. لحد كده النشر ببلاش.</p>}
              </div>
            </div>
          )}

          <div className={'cr-nav' + (step === 0 ? ' cr-nav--first' : '')}>
            {step > 0 && <button type="button" className="btn btn--ghost" onClick={() => setStep(step - 1)}><Icon n="next" size={18} />رجوع</button>}
            <a className="cr-help" href={HELP_URL} target="_blank" rel="noopener"><Icon n="chat" size={18} /><span>مساعدة</span></a>
            {step < 4 && step > 0 && <button type="button" className="btn btn--gold" disabled={!canNext} onClick={() => setStep(step + 1)}>التالي<Icon n="arrow" size={18} /></button>}
          </div>
        </section>

        <aside className="cr-side" aria-label="معاينة">
          <Preview inv={inv} big={step === 4} />
        </aside>
      </div>

      {full && (
        <div className="modal" role="dialog" aria-modal="true" aria-label="معاينة" onClick={() => setFull(false)}>
          <div className="cr-full" onClick={(e) => e.stopPropagation()}>
            <button type="button" className="cr-close" aria-label="اقفل" onClick={() => setFull(false)}><Icon n="close" size={22} /></button>
            <Preview inv={inv} big />
          </div>
        </div>
      )}

      {done && (
        <div className="modal" role="dialog" aria-modal="true" aria-label="الدعوة اتنشرت">
          <div className="modal__box" style={{ textAlign: 'center' }}>
            <span className="ig-check" style={{ margin: '0 auto' }}><Icon n="check" size={30} sw={2.6} /></span>
            <h2 className="h3" style={{ marginTop: 14 }}>دعوتكم جاهزة!</h2>
            <p className="muted">ده لينك الدعوة. ضيفوا ضيوفكم من لوحة التحكم عشان يوصل كل واحد لينك باسمه.</p>
            <div className="cr-link"><input className="input" dir="ltr" readOnly value={done} onFocus={(e) => e.target.select()} /><button type="button" className="btn btn--gold btn--sm" onClick={async () => { await copyText(done); show('اتنسخ اللينك'); }}><Icon n="copy" size={16} />انسخ</button></div>
            <div className="chips" style={{ justifyContent: 'center', marginTop: 16 }}>
              <a className="btn btn--ghost btn--sm" href={done} target="_blank" rel="noopener"><Icon n="eye" size={16} />افتح الدعوة</a>
              <a className="btn btn--ghost btn--sm" href={'https://wa.me/?text=' + encodeURIComponent(done)} target="_blank" rel="noopener"><Icon n="send" size={16} />شاركها</a>
              <a className="btn btn--gold btn--sm" href={'/dashboard?id=' + inv.id}><Icon n="users" size={16} />ضيف ضيوفك</a>
            </div>
          </div>
        </div>
      )}
      {toast}
      <HelpButton />
    </div>
  );
}

createRoot(document.getElementById('app')).render(<App />);
