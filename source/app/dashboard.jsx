import React, { useEffect, useMemo, useRef, useState } from 'react';
import { createRoot } from 'react-dom/client';
import { Page, Invitation, Icon, useToast, copyText, useNow } from './components.jsx';
import { occById, fmtDate, arNum } from './designs.js';
import { listInvites, saveInvite, deleteInvite, demoInvite, shareUrl, addGuests } from './store.js';
import { qrPath } from './qr.js';

const ST = { pending: ['لسه ماتبعتش', '#8F80BF'], sent: ['اتبعت', '#7FB2FF'], opened: ['فتح الدعوة', '#B79CFF'], yes: ['جاي', '#FFC53D'], maybe: ['يمكن', '#FF9AC4'], no: ['مش جاي', '#8E8AA8'] };
const normPhone = (p) => { let d = (p || '').replace(/[^\d+]/g, ''); if (d.startsWith('+')) d = d.slice(1); if (d.startsWith('00')) d = d.slice(2); if (d.startsWith('0')) d = '20' + d.slice(1); return d; };
const title = (inv) => { const o = occById(inv.occ); return `${o.ar} ${inv.n1 || o.d1}${o.two ? ' و' + (inv.n2 || o.d2) : ''}`; };

function Stat({ n, l, c }) { return <div className="db-stat"><b style={{ color: c }}>{n}</b><span>{l}</span></div>; }

function QrModal({ inv, g, onClose }) {
  const { d, size } = useMemo(() => qrPath(`T:${inv.id}:${g.id}`), [inv.id, g.id]);
  return (
    <div className="modal" role="dialog" aria-modal="true" aria-label={'كود ' + g.name} onClick={onClose}>
      <div className="modal__box" style={{ textAlign: 'center', maxWidth: 380 }} onClick={(e) => e.stopPropagation()}>
        <p className="dim" style={{ margin: 0 }}>كود الدخول</p>
        <h3 style={{ margin: '4px 0 16px', fontSize: 24 }}>{g.name}</h3>
        <svg viewBox={`0 0 ${size} ${size}`} style={{ width: 240, height: 240, background: '#fff', borderRadius: 16 }} shapeRendering="crispEdges" role="img" aria-label="QR"><path d={d} fill="#140A33" /></svg>
        <p className="dim" style={{ fontSize: 13 }}>الضيف بيوري الكود ده على الباب، واللي على الباب بيمسحه من «وضع الباب».</p>
        <button type="button" className="btn btn--ghost btn--sm" onClick={onClose}>اقفل</button>
      </div>
    </div>
  );
}

function Door({ inv, setInv, show }) {
  const [q, setQ] = useState('');
  const [scan, setScan] = useState(false);
  const vid = useRef();
  const stop = useRef(false);
  const confirmed = inv.guests.filter((g) => g.status === 'yes');
  const expected = confirmed.reduce((t, g) => t + Math.max(1, g.count || 1), 0);
  const arrived = confirmed.filter((g) => g.checkedIn).reduce((t, g) => t + Math.max(1, g.count || 1), 0);
  const toggle = (id, v) => setInv({ ...inv, guests: inv.guests.map((g) => (g.id === id ? { ...g, checkedIn: v ?? !g.checkedIn } : g)) });
  const startScan = async () => {
    if (!('BarcodeDetector' in window) || !navigator.mediaDevices) { show('المتصفح ده مش بيدعم المسح. استخدم البحث بالاسم.'); return; }
    try {
      const det = new window.BarcodeDetector({ formats: ['qr_code'] });
      const stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: 'environment' } });
      setScan(true); stop.current = false;
      setTimeout(async () => {
        const v = vid.current; if (!v) return;
        v.srcObject = stream; await v.play();
        const tick = async () => {
          if (stop.current) { stream.getTracks().forEach((t) => t.stop()); return; }
          try {
            const r = await det.detect(v);
            const raw = r[0] && r[0].rawValue;
            if (raw && raw.startsWith('T:' + inv.id + ':')) {
              const gid = raw.split(':')[2];
              const g = inv.guests.find((x) => x.id === gid);
              if (g) { toggle(gid, true); show(`${g.name} وصل${g.count > 1 ? ' ومعاه ' + (g.count - 1) : ''}`); }
            }
          } catch (e) { /* keep scanning */ }
          setTimeout(tick, 350);
        };
        tick();
      }, 50);
    } catch (e) { show('محتاجين إذن الكاميرا عشان نمسح.'); }
  };
  useEffect(() => () => { stop.current = true; }, []);
  const list = confirmed.filter((g) => !q || g.name.includes(q));
  return (
    <div className="db-door">
      <div className="db-door__top panel">
        <div><p className="dim" style={{ margin: 0 }}>في القاعة دلوقتي</p><p className="kpi" style={{ margin: 0 }}>{arrived} <span className="dim" style={{ fontSize: 20 }}>من {expected}</span></p></div>
        <div className="db-bar"><span style={{ width: (expected ? (arrived / expected) * 100 : 0) + '%' }} /></div>
        <button type="button" className="btn btn--gold" onClick={() => (scan ? (stop.current = true, setScan(false)) : startScan())}><Icon n="qr" size={18} />{scan ? 'وقّف المسح' : 'امسح كود ضيف'}</button>
      </div>
      {scan && <video ref={vid} className="db-video" playsInline muted />}
      <input className="input" placeholder="دوّر باسم الضيف" value={q} onChange={(e) => setQ(e.target.value)} style={{ marginTop: 16 }} aria-label="دوّر باسم الضيف" />
      <ul className="db-list">
        {list.map((g) => (
          <li key={g.id}><span><b>{g.name}</b><small>{g.count > 1 ? `ومعاه ${g.count - 1}` : 'لوحده'}</small></span>
            <button type="button" className={'btn btn--sm ' + (g.checkedIn ? 'btn--gold' : 'btn--ghost')} aria-pressed={!!g.checkedIn} onClick={() => toggle(g.id)}>{g.checkedIn ? 'وصل' : 'سجّل وصوله'}</button></li>
        ))}
        {!list.length && <li className="dim">مفيش ضيوف أكدوا لسه.</li>}
      </ul>
    </div>
  );
}

function Guests({ inv, setInv, show }) {
  const [txt, setTxt] = useState('');
  const [qr, setQr] = useState(null);
  const [filter, setFilter] = useState('all');
  const o = occById(inv.occ);
  const add = () => { const lines = txt.split(/\n/); setInv(addGuests(inv, lines)); setTxt(''); show('اتضافوا'); };
  const link = (g) => shareUrl(inv, g.name);
  const send = async (g) => {
    const url = await link(g);
    const msg = `أهلًا يا ${g.name}، دي دعوة ${title(inv)}. افتحها من هنا:\n${url}`;
    const ph = normPhone(g.phone);
    window.open(ph ? `https://wa.me/${ph}?text=${encodeURIComponent(msg)}` : `https://wa.me/?text=${encodeURIComponent(msg)}`, '_blank');
    if (g.status === 'pending') setInv({ ...inv, guests: inv.guests.map((x) => (x.id === g.id ? { ...x, status: 'sent' } : x)) });
  };
  const setStatus = (g, s) => setInv({ ...inv, guests: inv.guests.map((x) => (x.id === g.id ? { ...x, status: s, count: s === 'yes' ? Math.max(1, x.count || 1) : 0 } : x)) });
  const setCount = (g, c) => setInv({ ...inv, guests: inv.guests.map((x) => (x.id === g.id ? { ...x, count: Math.max(1, c) } : x)) });
  const remove = (g) => setInv({ ...inv, guests: inv.guests.filter((x) => x.id !== g.id) });
  const shown = inv.guests.filter((g) => filter === 'all' || (filter === 'waiting' ? ['pending', 'sent', 'opened'].includes(g.status) : g.status === filter));
  return (
    <div>
      <div className="panel">
        <label className="field" style={{ color: 'var(--text)', fontSize: 15, fontWeight: 700 }}>ضيف ضيوفك
          <textarea className="textarea" rows="4" placeholder={'اكتب كل ضيف في سطر، والرقم جنبه لو عايز تبعتله واتساب:\nخالتو منى 01012345678\nعمرو وهبة 01198765432'} value={txt} onChange={(e) => setTxt(e.target.value)} />
        </label>
        <div className="chips" style={{ marginTop: 12 }}>
          <button type="button" className="btn btn--gold btn--sm" disabled={!txt.trim()} onClick={add}><Icon n="plus" size={16} />ضيفهم</button>
          <span className="dim" style={{ fontSize: 13, alignSelf: 'center' }}>كل ضيف هيبقاله لينك باسمه، وكود دخول للباب.</span>
        </div>
      </div>
      <div className="chips" style={{ margin: '20px 0 12px' }}>
        {[['all', 'الكل'], ['yes', 'جايين'], ['maybe', 'يمكن'], ['no', 'مش جايين'], ['waiting', 'لسه مردّوش']].map(([k, l]) => <button key={k} type="button" className="chip" aria-pressed={filter === k} onClick={() => setFilter(k)}>{l}</button>)}
      </div>
      <div className="scrollx">
        <table className="tbl">
          <thead><tr><th>الضيف</th><th>الحالة</th><th>العدد</th><th>إرسال</th><th><span className="sr">خيارات</span></th></tr></thead>
          <tbody>
            {shown.map((g) => (
              <tr key={g.id}>
                <td><b>{g.name}</b>{g.group && <small className="dim" style={{ display: 'block' }}>{g.group}</small>}</td>
                <td><select className="db-st" value={g.status} onChange={(e) => setStatus(g, e.target.value)} style={{ color: ST[g.status][1] }} aria-label={'حالة ' + g.name}>{Object.entries(ST).map(([k, [l]]) => <option key={k} value={k}>{l}</option>)}</select></td>
                <td className={'db-cnt' + (g.status === 'yes' ? '' : ' db-cnt--none')}>{g.status === 'yes' ? <span className="db-num"><span className="dim db-cnt__l">العدد</span><button type="button" aria-label="أقل" onClick={() => setCount(g, (g.count || 1) - 1)}>−</button>{g.count || 1}<button type="button" aria-label="أكتر" onClick={() => setCount(g, (g.count || 1) + 1)}>+</button></span> : <span className="dim">—</span>}</td>
                <td><button type="button" className="btn btn--ghost btn--sm" onClick={() => send(g)}><Icon n="send" size={16} />واتساب</button></td>
                <td><div className="db-acts">
                  <button type="button" aria-label="انسخ لينك الضيف" title="انسخ اللينك" onClick={async () => { await copyText(await link(g)); show('اتنسخ لينك ' + g.name); }}><Icon n="link" size={18} /></button>
                  <button type="button" aria-label="كود الدخول" title="كود الدخول" onClick={() => setQr(g)}><Icon n="qr" size={18} /></button>
                  <button type="button" aria-label="امسح الضيف" title="امسح" onClick={() => remove(g)}><Icon n="trash" size={18} /></button>
                </div></td>
              </tr>
            ))}
            {!shown.length && <tr><td colSpan="5" className="dim">مفيش ضيوف هنا لسه.</td></tr>}
          </tbody>
        </table>
      </div>
      {qr && <QrModal inv={inv} g={qr} onClose={() => setQr(null)} />}
    </div>
  );
}

function Overview({ inv, show }) {
  const now = useNow(60000);
  const gs = inv.guests || [];
  const yes = gs.filter((g) => g.status === 'yes');
  const people = yes.reduce((t, g) => t + Math.max(1, g.count || 1), 0);
  const days = Math.max(0, Math.ceil((new Date(inv.date + 'T' + (inv.time || '20:00')).getTime() - now) / 864e5));
  const c = (s) => gs.filter((g) => g.status === s).length;
  const waiting = c('pending') + c('sent') + c('opened');
  const total = gs.length || 1;
  return (
    <div className="db-ov">
      <div className="db-stats">
        <Stat n={people} l="هيحضروا" c="var(--gold)" /><Stat n={c('maybe')} l="يمكن" c="#FF9AC4" /><Stat n={c('no')} l="مش جايين" c="#B4AECD" /><Stat n={waiting} l="لسه مردّوش" c="#7FB2FF" /><Stat n={days} l="يوم فاضل" />
      </div>
      <div className="db-seg" aria-hidden="true">
        <span style={{ flex: c('yes') / total, background: 'var(--gold)' }} /><span style={{ flex: c('maybe') / total, background: '#FF9AC4' }} /><span style={{ flex: c('no') / total, background: '#6C6690' }} /><span style={{ flex: waiting / total, background: 'rgba(255,244,230,.15)' }} />
      </div>
      <div className="panel" style={{ marginTop: 20 }}>
        <h3 style={{ margin: '0 0 10px', fontSize: 18 }}>آخر الردود</h3>
        <ul className="db-list">{yes.concat(gs.filter((g) => ['maybe', 'no'].includes(g.status))).slice(0, 6).map((g) => <li key={g.id}><span><b>{g.name}</b><small>{ST[g.status][0]}{g.status === 'yes' && g.count > 1 ? ` ومعاه ${g.count - 1}` : ''}</small></span><span className="db-dot" style={{ background: ST[g.status][1] }} /></li>)}{!gs.length && <li className="dim">ضيف ضيوفك وابعتلهم، والردود هتظهر هنا.</li>}</ul>
      </div>
    </div>
  );
}

function App() {
  const [list, setList] = useState([]);
  const [sel, setSel] = useState(null);
  const [tab, setTab] = useState('ov');
  const [toast, show] = useToast();
  useEffect(() => {
    const l = listInvites();
    const all = l.length ? l : [demoInvite()];
    setList(all);
    const q = new URLSearchParams(location.search).get('id');
    setSel((all.find((x) => x.id === q) || all[0]).id);
  }, []);
  const inv = list.find((x) => x.id === sel);
  const setInv = (next) => { setList(list.map((x) => (x.id === next.id ? next : x))); if (!next.demo) saveInvite(next); };
  if (!inv) return <Page><div className="wrap section"><p className="dim">بنحمّل…</p></div></Page>;
  const copyMain = async () => { await copyText(await shareUrl(inv)); show('اتنسخ لينك الدعوة'); };
  return (
    <Page>
      <div className="wrap db">
        <aside className="db-side" aria-label="دعواتي">
          <div className="db-side__head"><h1 style={{ margin: 0, fontSize: 22 }}>دعواتي</h1><a className="btn btn--gold btn--sm" href="/create"><Icon n="plus" size={16} />دعوة جديدة</a></div>
          <ul className="db-invs">
            {list.map((x) => (
              <li key={x.id}><button type="button" aria-current={x.id === sel} onClick={() => setSel(x.id)}>
                <span className="db-thumb"><Invitation design={x.design} occ={x.occ} n1={x.n1} n2={x.n2} date="" time="" small /></span>
                <span><b>{title(x)}</b><small>{x.demo ? 'مثال تجريبي' : x.status === 'published' ? 'منشورة' : 'مسودة'} · {fmtDate(x.date)}</small></span>
              </button></li>
            ))}
          </ul>
        </aside>
        <section className="db-main">
          {inv.demo && <div className="db-demo"><Icon n="spark" size={18} />دي دعوة تجريبية عشان تشوف لوحة التحكم. <a href="/create">اعمل دعوتك الحقيقية</a></div>}
          <div className="db-head">
            <div><h2 style={{ margin: 0, fontSize: 28 }}>{title(inv)}</h2><p className="dim" style={{ margin: '4px 0 0' }}>{fmtDate(inv.date)}{inv.venue ? ' · ' + inv.venue : ''}</p></div>
            <div className="chips">
              <button type="button" className="btn btn--ghost btn--sm" onClick={copyMain}><Icon n="link" size={16} />لينك الدعوة</button>
              <a className="btn btn--ghost btn--sm" href={'/i?id=' + inv.id} target="_blank" rel="noopener" onClick={async (e) => { e.preventDefault(); window.open(await shareUrl(inv), '_blank'); }}><Icon n="eye" size={16} />افتحها</a>
              {!inv.demo && <a className="btn btn--ghost btn--sm" href={'/create?id=' + inv.id}><Icon n="edit" size={16} />عدّل</a>}
              {!inv.demo && <button type="button" className="btn btn--ghost btn--sm" onClick={() => { if (confirm('تمسح الدعوة دي؟')) { deleteInvite(inv.id); location.href = '/dashboard'; } }}><Icon n="trash" size={16} /></button>}
            </div>
          </div>
          <div className="chips db-tabs" role="tablist">
            {[['ov', 'نظرة عامة'], ['gs', `الضيوف (${inv.guests.length})`], ['door', 'وضع الباب']].map(([k, l]) => <button key={k} type="button" role="tab" aria-selected={tab === k} className="chip" aria-pressed={tab === k} onClick={() => setTab(k)}>{l}</button>)}
          </div>
          {tab === 'ov' && <Overview inv={inv} show={show} />}
          {tab === 'gs' && <Guests inv={inv} setInv={setInv} show={show} />}
          {tab === 'door' && <Door inv={inv} setInv={setInv} show={show} />}
        </section>
      </div>
      {toast}
    </Page>
  );
}

createRoot(document.getElementById('app')).render(<App />);
