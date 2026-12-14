/* Shared pieces for the admin page and the partner page: sign-in, charts, numbers. */
import React, { useEffect, useState } from 'react';
import { Icon, Mark } from './components.jsx';
import { api, errText } from './api.js';

export const TOKEN_KEY = 'talla.atok';
export const getToken = () => { try { return localStorage.getItem(TOKEN_KEY) || ''; } catch (e) { return ''; } };
export const setToken = (t) => { try { if (t) localStorage.setItem(TOKEN_KEY, t); else localStorage.removeItem(TOKEN_KEY); } catch (e) { /* ignore */ } };
export const call = (a, opts = {}) => api(a, { ...opts, admin: getToken() });

/* ---------- numbers ---------- */
const CUR = { EGP: 'ج.م', SAR: 'ر.س', AED: 'د.إ', KWD: 'د.ك', QAR: 'ر.ق', OMR: 'ر.ع', BHD: 'د.ب', USD: '$', EUR: '€', GBP: '£' };
export const num = (n) => (Math.round((Number(n) || 0) * 100) / 100).toLocaleString('en-US');
export const money = (n, cur = 'EGP') => (['USD', 'EUR', 'GBP'].includes(cur) ? CUR[cur] + num(n) : num(n) + ' ' + (CUR[cur] || cur));
export const moneyMap = (m) => { const e = Object.entries(m || {}).filter(([, v]) => v); return e.length ? e.map(([c, v]) => money(v, c)).join(' + ') : '0'; };
export const day = (t) => new Date(t).toLocaleDateString('ar-EG', { day: 'numeric', month: 'short' });
export const when = (t) => new Date(t).toLocaleString('ar-EG', { day: 'numeric', month: 'short', hour: 'numeric', minute: '2-digit' });

const COUNTRY = { EG: 'مصر', SA: 'السعودية', AE: 'الإمارات', KW: 'الكويت', QA: 'قطر', OM: 'عُمان', BH: 'البحرين', JO: 'الأردن', LB: 'لبنان', IQ: 'العراق', MA: 'المغرب', TN: 'تونس', DZ: 'الجزائر', LY: 'ليبيا', SD: 'السودان', US: 'أمريكا', GB: 'بريطانيا', DE: 'ألمانيا', FR: 'فرنسا', IT: 'إيطاليا', NL: 'هولندا', ES: 'إسبانيا', CA: 'كندا', AU: 'أستراليا', TR: 'تركيا', XX: 'مش معروف' };
export const flag = (cc) => (/^[A-Z]{2}$/.test(cc || '') && cc !== 'XX' ? String.fromCodePoint(...[...cc].map((c) => 127397 + c.charCodeAt(0))) : '🌐');
export const country = (cc) => COUNTRY[cc] || cc || 'مش معروف';
const SRC = { direct: 'مباشر', instagram: 'إنستجرام', facebook: 'فيسبوك', tiktok: 'تيك توك', google: 'جوجل', whatsapp: 'واتساب', snapchat: 'سناب شات', x: 'إكس', partner: 'لينك شريك', kit: 'فلاير شريك', vote: 'رأي في التصاميم' };
export const source = (s) => SRC[s] || s;

/* ---------- small UI ---------- */
export function Kpi({ label, value, sub, tone, onClick }) {
  const T = onClick ? 'button' : 'div';
  return (
    <T type={onClick ? 'button' : undefined} className={'ak-kpi' + (tone ? ' ak-kpi--' + tone : '') + (onClick ? ' ak-kpi--btn' : '')} onClick={onClick}>
      <span>{label}</span><b>{value}</b>{sub && <small>{sub}</small>}
    </T>
  );
}

export function Bars({ data, keys, height = 180, label }) {
  const max = Math.max(1, ...data.map((d) => Math.max(...keys.map(([k]) => d[k] || 0))));
  const w = 100 / Math.max(1, data.length);
  const step = Math.max(1, Math.ceil(data.length / 8));
  return (
    <figure className="ak-chart" aria-label={label}>
      <div className="ak-legend">{keys.map(([k, name, c]) => <span key={k}><i style={{ background: c }} />{name}</span>)}</div>
      <svg viewBox={`0 0 100 ${height / 3}`} preserveAspectRatio="none" style={{ height }} role="img" aria-label={label}>
        {[0.25, 0.5, 0.75].map((f) => <line key={f} x1="0" x2="100" y1={(height / 3) * f} y2={(height / 3) * f} className="ak-grid" />)}
        {data.map((d, i) => keys.map(([k, , c], j) => {
          const h = ((d[k] || 0) / max) * (height / 3 - 2);
          const bw = (w * 0.72) / keys.length;
          return <rect key={k + i} x={i * w + w * 0.14 + j * bw} y={height / 3 - h} width={Math.max(bw - 0.2, 0.3)} height={h} fill={c} rx="0.4"><title>{`${d.d}: ${d[k] || 0}`}</title></rect>;
        }))}
      </svg>
      <div className="ak-x">{data.map((d, i) => (i % step === 0 ? <span key={d.d} style={{ insetInlineStart: (i * w) + '%' }}>{d.d.slice(5).replace('-', '/')}</span> : null))}</div>
      <p className="ak-max">أعلى يوم: {num(max)}</p>
    </figure>
  );
}

export function TopList({ title, rows, fmt = (k) => k, empty = 'لسه مفيش بيانات.' }) {
  const total = rows.reduce((t, [, v]) => t + v, 0) || 1;
  return (
    <section className="ak-card">
      <h3>{title}</h3>
      {!rows.length && <p className="dim">{empty}</p>}
      <ul className="ak-top">
        {rows.slice(0, 8).map(([k, v]) => (
          <li key={k}><span className="ak-top__k">{fmt(k)}</span><span className="ak-top__bar"><i style={{ width: Math.max(3, (v / total) * 100) + '%' }} /></span><b>{num(v)}</b></li>
        ))}
      </ul>
    </section>
  );
}

export const sorted = (o) => Object.entries(o || {}).filter(([k]) => !k.includes(':')).sort((a, b) => b[1] - a[1]);

export function Modal({ title, onClose, children, wide }) {
  useEffect(() => { const f = (e) => e.key === 'Escape' && onClose(); window.addEventListener('keydown', f); return () => window.removeEventListener('keydown', f); }, []);
  return (
    <div className="ak-modal" role="dialog" aria-modal="true" aria-label={title} onClick={(e) => e.target === e.currentTarget && onClose()}>
      <div className={'ak-modal__box' + (wide ? ' ak-modal__box--wide' : '')}>
        <header><h2>{title}</h2><button type="button" className="ak-x-btn" aria-label="اقفل" onClick={onClose}><Icon n="close" size={20} /></button></header>
        {children}
      </div>
    </div>
  );
}

/* ---------- sign in ---------- */
export function SignIn({ onIn, partner }) {
  const [mode, setMode] = useState('in');
  const [f, setF] = useState({ email: '', password: '', key: '', name: '' });
  const [err, setErr] = useState('');
  const [busy, setBusy] = useState(false);
  const go = async (e) => {
    e.preventDefault(); setErr(''); setBusy(true);
    try {
      const r = await api(mode === 'in' ? 'login' : 'setup', { body: mode === 'in' ? { email: f.email, password: f.password } : f });
      setToken(r.token); onIn(r.user);
    } catch (x) {
      setErr(x.status === 403 ? (mode === 'in' ? 'الإيميل أو الباسورد مش صح.' : 'مفتاح الإدارة مش صح.') : x.message === 'password' ? 'الباسورد لازم يبقى 8 حروف أو أرقام على الأقل.' : x.message === 'email' ? 'اكتب إيميل صحيح.' : errText(x));
    }
    setBusy(false);
  };
  const up = (k) => (e) => setF({ ...f, [k]: e.target.value });
  return (
    <main className="ak-login">
      <form className="ak-login__box" onSubmit={go}>
        <a className="logo" href="/"><Mark size={34} /><b>طلّة</b></a>
        <h1>{partner ? 'لوحة الشركاء' : mode === 'in' ? 'لوحة الإدارة' : 'حساب المالك'}</h1>
        {mode === 'setup' && <p className="dim">مرة واحدة بس: اكتب مفتاح الإدارة القديم، واعمل إيميل وباسورد تدخل بيهم بعد كده.</p>}
        {mode === 'setup' && <label className="field">مفتاح الإدارة<input className="input" type="password" dir="ltr" value={f.key} onChange={up('key')} autoComplete="off" /></label>}
        {mode === 'setup' && <label className="field">اسمك<input className="input" value={f.name} onChange={up('name')} /></label>}
        <label className="field">الإيميل<input className="input" type="email" dir="ltr" value={f.email} onChange={up('email')} autoComplete="username" required /></label>
        <label className="field">الباسورد<input className="input" type="password" dir="ltr" value={f.password} onChange={up('password')} autoComplete={mode === 'in' ? 'current-password' : 'new-password'} required minLength={mode === 'in' ? 1 : 8} /></label>
        {err && <p className="cr-err" role="alert">{err}</p>}
        <button type="submit" className="btn btn--gold btn--block" disabled={busy}>{busy ? 'لحظة…' : mode === 'in' ? 'ادخل' : 'اعمل الحساب وادخل'}</button>
        {!partner && <button type="button" className="ak-link" onClick={() => { setMode(mode === 'in' ? 'setup' : 'in'); setErr(''); }}>{mode === 'in' ? 'أول مرة؟ اعمل حساب المالك بمفتاح الإدارة' : 'عندي حساب، ارجع للدخول'}</button>}
        {partner && <p className="dim" style={{ fontSize: 13 }}>حسابك بيعمله فريق طلّة. لو نسيت الباسورد كلمنا على واتساب.</p>}
      </form>
    </main>
  );
}

export function useMe() {
  const [me, setMe] = useState(undefined);
  useEffect(() => {
    if (!getToken()) { setMe(null); return; }
    call('me').then(setMe).catch(() => { setToken(''); setMe(null); });
  }, []);
  const out = async () => { try { await call('logout', { body: {} }); } catch (e) { /* ignore */ } setToken(''); setMe(null); };
  return [me, setMe, out];
}
