// Door staff page: /door#<id>.<doorKey> saves the key on this phone.
// Guest entry codes open /q/<id>/<gid>: with a saved key it checks the guest in, otherwise it shows the pass.
import React, { useEffect, useState } from 'react';
import { createRoot } from 'react-dom/client';
import { Mark, Icon } from './components.jsx';
import { occById, arNum } from './designs.js';
import { api, errText } from './api.js';
import { ls } from './store.js';

function CheckIn({ id, gid, dk }) {
  const [r, setR] = useState(null);
  const [err, setErr] = useState('');
  useEffect(() => {
    (dk ? api('checkin', { body: { id, gid, key: dk } }) : api('gate', { q: { id, g: gid } })).then(setR).catch((e) => setErr(errText(e)));
  }, []);
  if (err) return <div className="door-big door-big--bad"><Icon n="close" size={54} /><h1>{err}</h1></div>;
  if (!r) return <div className="door-big"><Mark size={50} /></div>;
  if (!dk) {
    return (
      <div className="door-big door-big--pass">
        <Mark size={40} />
        <p>كود دخول</p>
        <h1>{r.name}</h1>
        {r.count > 1 && <p>{arNum(r.count)} أفراد</p>}
        {r.table && <p>ترابيزة {arNum(r.table)}</p>}
        <small>وريه للي على الباب يوم الفرح.</small>
      </div>
    );
  }
  return (
    <div className="door-big door-big--ok">
      <span className="ig-check"><Icon n="check" size={44} sw={2.6} /></span>
      <p>أهلًا وسهلًا</p>
      <h1>{r.name}</h1>
      <p>{r.count > 1 ? `${arNum(r.count)} أفراد` : 'فرد واحد'}{r.table ? ` · ترابيزة ${arNum(r.table)}` : ''}</p>
      <a className="btn btn--ghost" href={`/door#${id}`}>قايمة الضيوف</a>
    </div>
  );
}

function List({ id, dk }) {
  const [data, setData] = useState(null);
  const [q, setQ] = useState('');
  const [err, setErr] = useState('');
  const load = () => api('door', { q: { id, key: dk } }).then(setData).catch((e) => setErr(errText(e)));
  useEffect(() => { load(); const iv = setInterval(load, 15000); return () => clearInterval(iv); }, []);
  const toggle = async (g) => { try { await api('checkin', { body: { id, gid: g.gid, key: dk, v: !g.ci } }); load(); } catch (e) { setErr(errText(e)); } };
  if (err) return <div className="door-big door-big--bad"><h1>{err}</h1></div>;
  if (!data) return <div className="door-big"><Mark size={50} /></div>;
  const o = occById(data.occ);
  const yes = data.guests.filter((g) => g.s === 'yes');
  const expected = yes.reduce((t, g) => t + (g.c || 1), 0);
  const arrived = data.guests.filter((g) => g.ci).reduce((t, g) => t + (g.c || 1), 0);
  const list = data.guests.filter((g) => (!q || g.n.includes(q))).sort((a, b) => (b.s === 'yes') - (a.s === 'yes'));
  return (
    <main className="door wrap">
      <header className="door__head"><Mark size={28} /><div><p className="dim" style={{ margin: 0 }}>{o.ar}</p><h1 style={{ margin: 0, fontSize: 24 }}>{data.n1}{o.two ? ' و' + data.n2 : ''}</h1></div></header>
      <div className="panel door__count"><b>{arrived}</b><span>وصلوا من {expected}</span></div>
      <p className="dim" style={{ fontSize: 14 }}>امسح كود الضيف بكاميرا الموبايل العادية، وهيتسجّل وصوله لوحده.</p>
      <input className="input" placeholder="دوّر باسم الضيف" value={q} onChange={(e) => setQ(e.target.value)} aria-label="دوّر باسم الضيف" />
      <ul className="db-list">
        {list.map((g) => (
          <li key={g.gid}><span><b>{g.n}</b><small>{g.s === 'yes' ? (g.c > 1 ? `${arNum(g.c)} أفراد` : 'فرد') : 'ماأكدش'}{g.t ? ` · ترابيزة ${arNum(g.t)}` : ''}</small></span>
            <button type="button" className={'btn btn--sm ' + (g.ci ? 'btn--gold' : 'btn--ghost')} aria-pressed={!!g.ci} onClick={() => toggle(g)}>{g.ci ? 'وصل' : 'سجّل وصوله'}</button></li>
        ))}
      </ul>
    </main>
  );
}

function App() {
  const q = location.pathname.match(/^\/q\/([a-z0-9]+)\/([a-z0-9]+)/);
  const h = location.hash.match(/^#([a-z0-9]+)(?:\.([a-z0-9]+))?/);
  if (h && h[2]) ls.write('talla.door.' + h[1], h[2]);
  if (q) return <CheckIn id={q[1]} gid={q[2]} dk={ls.read('talla.door.' + q[1], '') || ''} />;
  if (h) {
    const k = ls.read('talla.door.' + h[1], '');
    if (!k) return <div className="door-big door-big--bad"><h1>اللينك ده ناقص المفتاح. اطلب لينك الباب من أصحاب الفرح.</h1></div>;
    return <List id={h[1]} dk={k} />;
  }
  return <div className="door-big"><Mark size={50} /><h1>افتح لينك الباب اللي وصلك من أصحاب الفرح.</h1></div>;
}

createRoot(document.getElementById('app')).render(<App />);
