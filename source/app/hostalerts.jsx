/* Alerts on the hosts' own phones: each guest's reply as it comes in, the moment the invitation goes live (or its
   transfer needs another look), and wishes and photos if they want them. Works with the page closed. */
import React, { useEffect, useRef, useState } from 'react';
import { Icon, copyText } from './components.jsx';
import { api, errText } from './api.js';
import { EN } from './i18n.js';
import { ls } from './store.js';
import { pushCan, onIOS, installed, keyBytes, keyText, within } from './push.js';

const SCOPE = '/dashboard';
const hostReg = () => (pushCan() ? navigator.serviceWorker.getRegistration(SCOPE).catch(() => null) : Promise.resolve(null));
// a worker has to be active before it can subscribe. /create is outside its scope, so navigator.serviceWorker.ready is no help there
async function activeReg() {
  const reg = await navigator.serviceWorker.register('/sw.js', { scope: SCOPE });
  const w = reg.active ? null : reg.installing || reg.waiting;
  if (w) await within(new Promise((ok) => { const f = () => { if (w.state === 'activated') ok(); }; w.addEventListener('statechange', f); f(); }), 15000);
  return reg;
}
const serverKey = (sub) => keyText(sub.options && sub.options.applicationServerKey);

// s: load | on | off | denied | ios (needs the home-screen app) | no (this browser can't) | none (not sent to us yet)
export function useHostAlerts(inv) {
  const id = inv && !inv.demo ? inv.sid : '';
  const key = inv ? inv.key : '';
  const [st, setSt] = useState({ s: 'load', album: false });
  const run = useRef(0);
  const check = async () => {
    const mine = ++run.current;
    const set = (x) => { if (mine === run.current) setSt({ album: false, ...x }); };
    if (!id || !key) { set({ s: 'none' }); return; }
    if (!pushCan()) { set({ s: onIOS() && !installed() ? 'ios' : 'no' }); return; }
    if (Notification.permission === 'denied') { set({ s: 'denied' }); return; }
    const reg = await hostReg();
    const sub = reg && (await reg.pushManager.getSubscription().catch(() => null));
    if (!sub || Notification.permission !== 'granted') { set({ s: 'off' }); return; }
    try {
      const r = await api('hpushq', { body: { id, key, endpoint: sub.endpoint } });
      if (serverKey(sub) !== r.key) { await sub.unsubscribe(); set({ s: 'off' }); } else set({ s: r.on ? 'on' : 'off', album: r.album });
    } catch (e) { set({ s: 'off' }); }
  };
  useEffect(() => { setSt({ s: 'load', album: false }); check(); }, [id, key]);
  // the permission question has to come straight from a tap, so it goes first
  const enable = async (album = false) => {
    const perm = await Notification.requestPermission();
    if (perm !== 'granted') { await check(); return perm === 'denied' ? 'denied' : 'later'; }
    const reg = await activeReg();
    const { key: pub } = await api('hpushq', { body: { id, key } });
    let sub = await reg.pushManager.getSubscription();
    if (sub && serverKey(sub) !== pub) { await sub.unsubscribe(); sub = null; }
    if (!sub) sub = await within(reg.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: keyBytes(pub) }), 25000);
    const r = await api('hpush', { body: { id, key, sub: sub.toJSON(), album, en: EN } });
    run.current++;
    setSt({ s: 'on', album: r.album });
    return 'on';
  };
  const endpoint = async () => { const reg = await hostReg(); const sub = reg && (await reg.pushManager.getSubscription().catch(() => null)); return sub ? sub.endpoint : ''; };
  // off for this invitation only: the same phone may be following another one
  const disable = async () => {
    const ep = await endpoint();
    if (ep) await api('hpushdel', { body: { id, key, endpoint: ep } });
    run.current++;
    setSt({ s: 'off', album: false });
  };
  const test = async () => api('hpushtest', { body: { id, key, endpoint: await endpoint() } });
  return { ...st, check, enable, disable, test };
}

export async function alertsOn(al, show, album) {
  show('بنفعّل التنبيهات…');
  try {
    const r = await al.enable(album);
    show(r === 'on' ? 'اتفعّلت. كل رد جديد هيوصلك على الجهاز ده.' : r === 'denied' ? 'المتصفح قفل التنبيهات. افتحها من إعدادات الموقع.' : 'محتاج توافق على التنبيهات عشان تشتغل.');
    return r;
  } catch (e) { show(e && e.status ? errText(e) : 'الجهاز ده مقدرش يفعّل التنبيهات. جرّب تاني، أو من متصفح كروم.'); return ''; }
}

/* the whole control, inside a modal */
export function AlertsBox({ inv, al, show }) {
  const [busy, setBusy] = useState(false);
  const [album, setAlbum] = useState(false);
  const run = (fn) => async () => { setBusy(true); try { await fn(); } catch (e) { show(errText(e)); } finally { setBusy(false); } };
  const on = al.s === 'on';
  const ticked = on ? al.album : album;
  const tick = (v) => { if (!on) { setAlbum(v); return; } run(async () => { await al.enable(v); show(v ? 'تمام، هننبّهك بالتهاني والصور كمان.' : 'تمام، هننبّهك بالردود بس.'); })(); };
  const test = async () => { const r = await al.test(); show(r.ok ? 'اتبعت تنبيه تجريبي. لو ماظهرش خلال دقيقة، وقّف التنبيهات وفعّلها تاني.' : 'خدمة التنبيهات مارضيتش تستلم. وقّف التنبيهات وفعّلها تاني.'); };
  return (
    <div className="ha">
      <span className={'ha__bell' + (on ? ' is-on' : '')} aria-hidden="true"><Icon n="bell" size={26} /></span>
      <h3>ردود ضيوفكم على موبايلك</h3>
      <p className="dim">{(inv.gifts || []).some((g) => g && g.name) ? 'أول ما ضيف يأكّد أو يعتذر هيوصلك تنبيه باسمه وعدد أفراده، حتى لو الصفحة مقفولة. وكمان أول ما الدعوة تتفعّل، ولما حد يحجز هدية من قايمتكم.' : 'أول ما ضيف يأكّد أو يعتذر هيوصلك تنبيه باسمه وعدد أفراده، حتى لو الصفحة مقفولة. وكمان أول ما الدعوة تتفعّل.'}</p>
      {al.s === 'load' && <p className="dim">بنشوف…</p>}
      {(on || al.s === 'off') && <label className="ha__opt"><input type="checkbox" checked={ticked} disabled={busy} onChange={(e) => tick(e.target.checked)} /><span>نبّهني كمان بالتهاني، وبالصور اللي الضيوف بيرفعوها</span></label>}
      {al.s === 'off' && <button type="button" className="btn btn--gold" disabled={busy} onClick={run(() => alertsOn(al, show, album))}><Icon n="bell" size={18} />فعّل التنبيهات</button>}
      {on && (
        <>
          <p className="ha__on" role="status"><Icon n="check" size={16} sw={2.6} />التنبيهات شغالة على الجهاز ده</p>
          <div className="chips" style={{ justifyContent: 'center' }}>
            <button type="button" className="btn btn--gold btn--sm" disabled={busy} onClick={run(test)}>جرّب تنبيه</button>
            <button type="button" className="btn btn--ghost btn--sm" disabled={busy} onClick={run(async () => { await al.disable(); show('وقفت التنبيهات على الجهاز ده.'); })}>وقّف على الجهاز ده</button>
          </div>
        </>
      )}
      {al.s === 'denied' && <><p className="ha__note">التنبيهات مقفولة للموقع ده من المتصفح. افتحها من إعدادات الموقع (علامة القفل جنب اللينك فوق)، وبعدين دوس «جرّب تاني».</p><button type="button" className="btn btn--ghost btn--sm" onClick={al.check}>جرّب تاني</button></>}
      {al.s === 'no' && <p className="ha__note">المتصفح ده مش بيدعم التنبيهات. افتح «دعواتي» من كروم على أندرويد أو الكمبيوتر، أو من سفاري على الآيفون.</p>}
      {al.s === 'ios' && (
        <>
          <p className="ha__note">على الآيفون التنبيهات بتشتغل من أيقونة على الشاشة الرئيسية:</p>
          <ol className="ha__steps">
            <li>افتح الصفحة دي في سفاري، ودوس زرار المشاركة.</li>
            <li>اختار «إضافة إلى الشاشة الرئيسية».</li>
            <li>افتح «دعواتي» من الأيقونة الجديدة، ودوس «التنبيهات» وفعّلها.</li>
          </ol>
          <p className="dim ha__small">لو دعوتك مظهرتش هناك، انسخ لينك الإدارة من هنا والصقه فيها.</p>
          <button type="button" className="btn btn--ghost btn--sm" onClick={async () => { await copyText(`${location.origin}/dashboard#k=${inv.sid}.${inv.key}`); show('اتنسخ لينك الإدارة'); }}><Icon n="copy" size={16} />انسخ لينك الإدارة</button>
        </>
      )}
      {(on || al.s === 'off') && <p className="dim ha__small">حد بيتابع معاك؟ ابعتله «لينك الإدارة»، ومن عنده يفعّل التنبيهات على موبايله هو كمان.</p>}
    </div>
  );
}

/* a one-line suggestion until alerts are on or the host says not now */
export function AlertsNudge({ inv, al, show, onMore }) {
  const [hide, setHide] = useState(() => !!ls.read('talla.hostnudge', ''));
  const [busy, setBusy] = useState(false);
  if (hide || !(al.s === 'off' || al.s === 'ios')) return null;
  const waiting = inv.status === 'pending';
  return (
    <div className="xs-line xs-line--tip ha-nudge">
      <Icon n="bell" size={16} />
      <span>{waiting ? 'تحب ننبّهك على موبايلك أول ما الدعوة تتفعّل، ومع كل رد من ضيوفكم؟' : 'خلّي كل رد من ضيوفكم يوصلك تنبيه على موبايلك، من غير ما تفتح الصفحة.'}</span>
      <span className="ha-nudge__acts">
        {al.s === 'off' ? <button type="button" className="btn btn--gold btn--sm" disabled={busy} onClick={async () => { setBusy(true); await alertsOn(al, show, false); setBusy(false); }}>{waiting ? 'نبّهني' : 'فعّل التنبيهات'}</button> : <button type="button" className="btn btn--gold btn--sm" onClick={onMore}>إزاي؟</button>}
        <button type="button" className="xs-link" onClick={() => { ls.write('talla.hostnudge', '1'); setHide(true); }}>مش دلوقتي</button>
      </span>
    </div>
  );
}

/* right after the transfer is sent: hear about it the moment the invitation goes live */
export function AlertsAfterPay({ inv, show }) {
  const al = useHostAlerts(inv);
  const [busy, setBusy] = useState(false);
  if (al.s === 'on') return <p className="ha__on" role="status"><Icon n="check" size={16} sw={2.6} />هننبّهك على الجهاز ده أول ما تتفعّل</p>;
  if (al.s !== 'off') return null;
  return <button type="button" className="btn btn--ghost btn--sm" disabled={busy} onClick={async () => { setBusy(true); await alertsOn(al, show, false); setBusy(false); }}><Icon n="bell" size={16} />نبّهني أول ما تتفعّل</button>;
}
