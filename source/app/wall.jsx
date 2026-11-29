// Live photo wall for the venue screen: /w/<id>
import React, { useEffect, useMemo, useState } from 'react';
import { createRoot } from 'react-dom/client';
import { Mark } from './components.jsx';
import { occById, ART, loadDesigns } from './designs.js';
import { api } from './api.js';
import { qrPath } from './qr.js';

function App() {
  const id = (location.pathname.match(/^\/w\/([a-z0-9]+)/) || [])[1];
  const [d, setD] = useState(null);
  const [items, setItems] = useState([]);
  const [i, setI] = useState(0);
  const [err, setErr] = useState('');
  useEffect(() => {
    if (!id) { setErr('اللينك ناقص.'); return; }
    api('inv', { q: { id, p: '1' } }).then((r) => (r.status === 'live' ? setD(r.data) : setErr('الدعوة لسه مش شغالة.'))).catch(() => setErr('مش لاقيين الدعوة.'));
    const load = () => api('album', { q: { id } }).then((r) => setItems((r.items || []).filter((x) => x.k === 'p' || x.k === 'w'))).catch(() => {});
    load();
    const iv = setInterval(load, 10000);
    return () => clearInterval(iv);
  }, []);
  useEffect(() => { const t = setInterval(() => setI((x) => x + 1), 7000); return () => clearInterval(t); }, []);
  const link = `${location.origin}/i/${id}?s=qr#album`;
  const qr = useMemo(() => qrPath(link), [link]);
  if (err) return <main className="wall wall--msg"><Mark size={48} /><p>{err}</p></main>;
  if (!d) return <main className="wall wall--msg"><Mark size={48} /></main>;
  const o = occById(d.occ);
  const cur = items.length ? items[i % items.length] : null;
  return (
    <main className="wall" style={{ backgroundImage: `url(${ART(d.design)})` }}>
      <div className="wall__dim" />
      <header className="wall__head"><p>{o.ar}</p><h1>{d.hideBride && o.two ? d.n2 : d.n1}{o.two && !d.hideBride ? ' و ' + d.n2 : ''}</h1></header>
      <section className="wall__stage" aria-live="polite">
        {!cur && <p className="wall__empty">أول صورة هترفعوها هتظهر هنا</p>}
        {cur && cur.k === 'p' && <figure key={cur.mid} className="wall__photo"><img src={`/api/t?a=m&mid=${cur.mid}`} alt={cur.by} /><figcaption>{cur.by}</figcaption></figure>}
        {cur && cur.k === 'w' && <blockquote key={cur.mid} className="wall__wish"><p>{cur.text}</p><cite>{cur.by}</cite></blockquote>}
      </section>
      <aside className="wall__qr">
        <svg viewBox={`0 0 ${qr.size} ${qr.size}`} shapeRendering="crispEdges" role="img" aria-label="QR"><path d={qr.d} fill="#140A33" /></svg>
        <p>صوّر الكود وارفع صورك</p>
      </aside>
      <footer className="wall__foot"><Mark size={22} />طلّة</footer>
    </main>
  );
}

Promise.race([loadDesigns(), new Promise((r) => setTimeout(r, 1500))]).then(() => createRoot(document.getElementById('app')).render(<App />));
