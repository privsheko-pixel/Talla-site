import React, { useEffect, useState } from 'react';
import { createRoot } from 'react-dom/client';
import { Icon, Mark, useToast, Invitation } from './components.jsx';
import { occById, fmtDate } from './designs.js';
import { api, errText } from './api.js';
import { ls } from './store.js';

const ST = { pending: 'مستني مراجعة', live: 'شغالة', rejected: 'مرفوضة' };
const title = (o) => { const x = occById(o.occ); return `${x.ar} ${o.n1 || ''}${x.two && o.n2 ? ' و' + o.n2 : ''}`; };

function Proof({ id, k }) {
  const [src, setSrc] = useState(null);
  const [open, setOpen] = useState(false);
  useEffect(() => { api('proof', { q: { id }, admin: k }).then((r) => setSrc(r.proof)).catch(() => setSrc('')); }, [id]);
  if (src === null) return <div className="ad-proof ad-proof--load">بنحمّل الصورة…</div>;
  if (!src) return <div className="ad-proof ad-proof--load">مفيش صورة</div>;
  return (
    <>
      <button type="button" className="ad-proof" onClick={() => setOpen(true)} aria-label="كبّر صورة التحويل"><img src={src} alt="صورة التحويل" /></button>
      {open && <div className="ig-lightbox" role="dialog" aria-modal="true" onClick={() => setOpen(false)}><img src={src} alt="صورة التحويل" /></div>}
    </>
  );
}

function Order({ o, k, onDone, show }) {
  const [busy, setBusy] = useState(false);
  const [note, setNote] = useState('');
  const decide = async (action) => {
    if (action === 'reject' && !note.trim() && !confirm('ترفض من غير ما تكتب السبب؟')) return;
    setBusy(true);
    try { const r = await api('decide', { body: { id: o.id, action, note }, admin: k }); onDone(r); show(action === 'approve' ? 'اتفعّلت' : 'اترفضت'); } catch (e) { show(errText(e)); }
    setBusy(false);
  };
  const p = o.pay || {};
  return (
    <article className="ad-order panel">
      <div className="ad-order__inv"><Invitation design={o.design || 'velvet'} occ={o.occ} n1={o.n1} n2={o.n2} date="" time="" small still /></div>
      <div className="ad-order__body">
        <p className="dim" style={{ margin: 0, fontSize: 13 }}>{ST[o.status]} · {new Date(o.created).toLocaleString('ar-EG', { dateStyle: 'medium', timeStyle: 'short' })}</p>
        <h3 style={{ margin: '4px 0 8px', fontSize: 20 }}>{title(o)}</h3>
        <ul className="ad-kv">
          <li><span>المبلغ</span><b>{(p.amount || 0).toLocaleString('en-US')} {p.cur === 'EGP' ? 'ج.م' : p.cur}</b></li>
          <li><span>الطريقة</span><b>{p.method === 'vf' ? 'فودافون كاش' : p.method === 'intl' ? 'تحويل دولي' : 'إنستاباي'}</b></li>
          <li><span>اسم المحوّل</span><b>{p.payer || '—'}</b></li>
          <li><span>رقمه</span><b dir="ltr">{p.phone || '—'}</b></li>
          <li><span>ميعاد الفرح</span><b>{o.date ? fmtDate(o.date) : '—'}</b></li>
          {p.addons && p.addons.length > 0 && <li><span>خدمات زيادة</span><b>{p.addons.join('، ')}</b></li>}
        </ul>
        {o.status !== 'live' && (
          <>
            <input className="input" placeholder="سبب الرفض (بيظهر للعميل)" value={note} onChange={(e) => setNote(e.target.value)} style={{ marginTop: 10 }} />
            <div className="chips" style={{ marginTop: 10 }}>
              <button type="button" className="btn btn--gold btn--sm" disabled={busy} onClick={() => decide('approve')}><Icon n="check" size={16} />التحويل وصل، فعّلها</button>
              {o.status !== 'rejected' && <button type="button" className="btn btn--ghost btn--sm" disabled={busy} onClick={() => decide('reject')}>ارفض</button>}
            </div>
          </>
        )}
        {o.status === 'live' && <a className="btn btn--ghost btn--sm" style={{ marginTop: 10 }} href={`/i/${o.id}?p=1`} target="_blank" rel="noopener"><Icon n="eye" size={16} />افتح الدعوة</a>}
      </div>
      <Proof id={o.id} k={k} />
    </article>
  );
}

function Settings({ k, show }) {
  const [c, setC] = useState(null);
  useEffect(() => { api('config').then((r) => setC({ meta: r.meta || '', tiktok: r.tiktok || '', pay: r.pay || { instapay: '01090858139', vf: '01090858139', name: 'طلّة' } })).catch(() => setC({ meta: '', tiktok: '', pay: { instapay: '01090858139', vf: '01090858139', name: 'طلّة' } })); }, []);
  if (!c) return null;
  const save = async () => { try { await api('setconfig', { body: c, admin: k }); show('اتحفظ. ممكن ياخد دقيقتين ويظهر في الموقع.'); } catch (e) { show(errText(e)); } };
  return (
    <div className="panel ad-set">
      <h2 style={{ marginTop: 0, fontSize: 22 }}>الإعدادات</h2>
      <h3 className="cr-label">أرقام الدفع اللي بتظهر للعملاء</h3>
      <div className="cr-fields">
        <label className="field">رقم أو عنوان إنستاباي<input className="input" dir="ltr" value={c.pay.instapay} onChange={(e) => setC({ ...c, pay: { ...c.pay, instapay: e.target.value } })} /></label>
        <label className="field">رقم فودافون كاش<input className="input" dir="ltr" value={c.pay.vf} onChange={(e) => setC({ ...c, pay: { ...c.pay, vf: e.target.value } })} /></label>
        <label className="field">الاسم اللي هيظهر على التحويل<input className="input" value={c.pay.name} onChange={(e) => setC({ ...c, pay: { ...c.pay, name: e.target.value } })} /></label>
        <label className="field cr-wide">الدفع من برّه مصر (حساب بنكي، IBAN، أو أي طريقة)<textarea className="textarea" rows="3" value={c.pay.intl || ''} placeholder="مثال: تحويل بنكي على IBAN ... باسم ..." onChange={(e) => setC({ ...c, pay: { ...c.pay, intl: e.target.value } })} /></label>
      </div>
      <h3 className="cr-label">بكسل الإعلانات</h3>
      <div className="cr-fields">
        <label className="field">Meta Pixel ID (فيسبوك وإنستجرام)<input className="input" dir="ltr" inputMode="numeric" value={c.meta} placeholder="123456789012345" onChange={(e) => setC({ ...c, meta: e.target.value })} /></label>
        <label className="field">TikTok Pixel ID<input className="input" dir="ltr" value={c.tiktok} placeholder="CXXXXXXXXXXXXXXXXX" onChange={(e) => setC({ ...c, tiktok: e.target.value })} /></label>
      </div>
      <p className="dim" style={{ fontSize: 13 }}>بعد الحفظ، البكسل بيشتغل في كل صفحات الموقع، وبيسجّل: مشاهدة تصميم، بداية الدفع، رفع صورة التحويل، والشراء بقيمته.</p>
      <button type="button" className="btn btn--gold" onClick={save}>احفظ الإعدادات</button>
    </div>
  );
}

function App() {
  const [k, setK] = useState(() => ls.read('talla.admin', ''));
  const [input, setInput] = useState('');
  const [orders, setOrders] = useState(null);
  const [stats, setStats] = useState(null);
  const [tab, setTab] = useState('pending');
  const [err, setErr] = useState('');
  const [toast, show] = useToast();
  const load = async (key = k) => {
    try {
      const [o, s] = await Promise.all([api('orders', { admin: key }), api('stats', { admin: key })]);
      setOrders(o.orders); setStats(s); setErr('');
      return true;
    } catch (e) { setErr(e.status === 403 ? 'المفتاح مش صح.' : errText(e)); return false; }
  };
  useEffect(() => { if (k) { load(); const iv = setInterval(() => !document.hidden && load(), 30000); return () => clearInterval(iv); } }, [k]);
  if (!k) {
    return (
      <main className="ad-login">
        <form className="panel" onSubmit={async (e) => { e.preventDefault(); if (await load(input.trim())) { ls.write('talla.admin', input.trim()); setK(input.trim()); } }}>
          <Mark size={40} />
          <h1 style={{ fontSize: 26 }}>إدارة طلّة</h1>
          <label className="field">مفتاح الإدارة<input className="input" type="password" dir="ltr" value={input} onChange={(e) => setInput(e.target.value)} autoComplete="current-password" /></label>
          {err && <p className="cr-err" role="alert">{err}</p>}
          <button type="submit" className="btn btn--gold btn--block" style={{ marginTop: 12 }}>ادخل</button>
        </form>
      </main>
    );
  }
  const shown = (orders || []).filter((o) => tab === 'all' || o.status === tab);
  return (
    <main className="wrap ad">
      <header className="ad-head">
        <a className="logo" href="/"><Mark size={28} /><b>طلّة</b></a>
        <h1 style={{ margin: 0, fontSize: 24 }}>الإدارة</h1>
        <button type="button" className="btn btn--ghost btn--sm" onClick={() => { ls.write('talla.admin', ''); setK(''); }}>اخرج</button>
      </header>
      {stats && (
        <div className="db-stats">
          <div className="db-stat"><b style={{ color: 'var(--gold)' }}>{stats.pending}</b><span>مستني مراجعة</span></div>
          <div className="db-stat"><b>{stats.live}</b><span>دعوة شغالة</span></div>
          <div className="db-stat"><b>{stats.rejected}</b><span>مرفوضة</span></div>
          <div className="db-stat"><b>{(stats.revenueEGP || 0).toLocaleString('en-US')}</b><span>جنيه اتحصّلت</span></div>
        </div>
      )}
      {err && <p className="cr-err" role="alert">{err}</p>}
      <div className="chips db-tabs" role="tablist">
        {[['pending', 'مستني مراجعة'], ['live', 'شغالة'], ['rejected', 'مرفوضة'], ['all', 'الكل'], ['set', 'الإعدادات']].map(([t, l]) => <button key={t} type="button" role="tab" className="chip" aria-selected={tab === t} aria-pressed={tab === t} onClick={() => setTab(t)}>{l}</button>)}
      </div>
      {tab === 'set' ? <Settings k={k} show={show} /> : (
        <div className="ad-list">
          {orders === null && <p className="dim">بنحمّل…</p>}
          {orders && !shown.length && <p className="dim">مفيش طلبات هنا.</p>}
          {shown.map((o) => <Order key={o.id} o={o} k={k} show={show} onDone={(r) => { setOrders(orders.map((x) => (x.id === r.id ? r : x))); load(); }} />)}
        </div>
      )}
      {toast}
    </main>
  );
}

createRoot(document.getElementById('app')).render(<App />);
