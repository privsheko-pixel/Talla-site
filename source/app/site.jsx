import React, { useEffect, useState } from 'react';
import { createRoot } from 'react-dom/client';
import { Mark } from './components.jsx';
import { api } from './api.js';
import { SiteView } from './sitekit.jsx';

const handle = decodeURIComponent(location.pathname.split('/').filter(Boolean).pop() || '').toLowerCase();
// ?s=qr marks a visit that came from scanning the site's printed QR card
const src = new URLSearchParams(location.search).get('s') === 'qr' ? 'qr' : '';
const tok = (() => { try { return JSON.parse(localStorage.getItem('talla.ctok') || '""') || JSON.parse(localStorage.getItem('talla.atok') || '""'); } catch (e) { return ''; } })();

function App() {
  const [r, setR] = useState(null);
  useEffect(() => {
    api('sget', { q: { h: handle, s: src }, admin: tok || undefined }).then((x) => {
      setR(x);
      if (src) try { history.replaceState(null, '', location.pathname + location.hash); } catch (e) { /* keep the address as it is */ }
      if (x.site) document.title = (x.site.name || handle) + ' | طلّة';
    }).catch(() => setR({ status: 'nf' }));
  }, []);
  if (!r) return <main className="sv-msg"><Mark size={46} /></main>;
  if (r.status === 'live' || r.status === 'preview') {
    return (
      <>
        {r.status === 'preview' && <div className="sv-banner">ده شكل موقعك. هيظهر للناس بعد الدفع والتفعيل. <a href="/mysite">ارجع للتعديل</a></div>}
        <SiteView s={r.site} draft={r.status === 'preview'} onAsk={(f) => api('smsg', { body: { h: handle, ...f } })} onOrder={() => api('sord', { body: { h: handle } })} />
      </>
    );
  }
  return (
    <main className="sv-msg">
      <Mark size={46} />
      <h1>{r.status === 'soon' ? (r.name || handle) : 'الصفحة دي مش موجودة'}</h1>
      <p>{r.status === 'soon' ? 'الموقع ده هيفتح قريب.' : r.status === 'expired' ? 'الموقع ده واقف دلوقتي.' : 'اتأكد من اللينك.'}</p>
      <a className="btn btn--gold" href="/sites">اعمل موقعك على طلّة</a>
    </main>
  );
}

createRoot(document.getElementById('app')).render(<App />);
