// Add-ons bought after the invitation is live, from «دعواتي»: pick what's missing, transfer, upload the screenshot.
// It's checked like any order (or switched on at once when automatic activation is on), and shows up in /admin.
import React, { useEffect, useRef, useState } from 'react';
import { Icon, ADDONS, CUR, money, useCur, copyText, wa, HELP_URL } from './components.jsx';
import { api, getConfig, shrinkImage, errText, track } from './api.js';
import { t } from './i18n.js';
import { arNum } from './designs.js';

const SHORT = { vip: ['فريق VIP', 'VIP team'], custom: ['تصميم مخصوص', 'Custom design'], video: ['فيديو الستوري', 'Story video'], domain: ['لينك باسمكم', 'Your own link'] };
export const addonNames = (ids) => (ids || []).filter((x) => SHORT[x]).map((x) => t(SHORT[x][0], SHORT[x][1])).join(t(' و', ' and '));
// what happens once it's on, so nobody is left wondering
const NEXT = {
  vip: ['فريقنا هيبدأ يكلّم الضيوف اللي مردّوش، والتقرير يوصلك على الواتساب.', 'Our team will start calling the guests who haven\'t replied and send you the report on WhatsApp.'],
  custom: ['المصمم هيكلّمك على الواتساب ياخد ذوقكم ويبعتلكم أول شكل.', 'The designer will message you on WhatsApp for your taste and send the first draft.'],
  video: ['فيديو الستوري بيوصلك على الواتساب جاهز للنشر.', 'Your story video arrives on WhatsApp, ready to post.'],
  domain: ['هنكلّمك على الواتساب تختاروا اسم اللينك.', 'We\'ll message you on WhatsApp to pick the link name.']
};

const amt = (n, cur) => { const c = CUR.find((x) => x.id === cur) || CUR[0]; const v = (Math.round((n || 0) * 100) / 100).toLocaleString('en-US'); return c.sym ? c.sym + v : v + ' ' + c.name; };
const extraOn = (x) => x.st === 'ok' || (x.st === 'pending' && x.auto);
// chosen at checkout, or bought later and approved (or switched on automatically)
export function addonState(inv, host) {
  const pay = (host && host.pay) || inv.pay || {};
  const extras = (host && host.extras) || inv.extras || [];
  const owned = [...new Set([...((pay.addons && pay.addons.length ? pay.addons : inv.addons) || []), ...extras.filter(extraOn).flatMap((x) => x.ids || [])])];
  const waiting = [...new Set(extras.filter((x) => x.st === 'pending' && !x.auto).flatMap((x) => x.ids || []))];
  // what was paid for as the server knows it (never an add-on only ticked on this device), for the work our team owes
  const paid = host ? [...new Set([...(pay.addons || []), ...extras.filter(extraOn).flatMap((x) => x.ids || [])])] : owned;
  return { owned, waiting, extras, paid, free: ADDONS.filter((a) => !owned.includes(a.id) && !waiting.includes(a.id)) };
}

const startMsg = (inv, title, ids) => wa(t(`أهلًا، اشتريت ${addonNames(ids)} لدعوة ${title}${inv.sid ? ' (' + inv.sid + ')' : ''}، عايز نبدأ.`, `Hi, I bought the ${addonNames(ids)} for my invitation${inv.sid ? ' (' + inv.sid + ')' : ''}. Let's get started.`));

/* the panel in the overview: what's on and how far our team got with it, what's being checked, what was refused, and
   what can be added */
export function ExtrasPanel({ inv, host, title, onOpen, waitingGuests = 0, over = false }) {
  const [cur] = useCur();
  const m = money(cur);
  const { owned, waiting, extras, paid, free } = addonState(inv, host);
  const pend = extras.filter((x) => x.st === 'pending' && !x.auto);
  const rej = extras.filter((x) => x.st === 'no' && (x.ids || []).some((id) => !owned.includes(id) && !waiting.includes(id)) && Date.now() - (x.done || x.at) < 30 * 864e5);
  // every add-on they have, at checkout or later: being worked on until it's delivered, delivered for 30 days more, and not
  // started yet for its first 30 days and only until the event is over (it says what happens next, which is moot then)
  const work = (host && host.work) || inv.work || {};
  const onAt = (id) => { const x = extras.find((e) => extraOn(e) && (e.ids || []).includes(id)); return x ? x.done || x.at : (host && host.paidAt) || inv.paidAt || 0; };
  const mine = ADDONS.filter((a) => paid.includes(a.id)).map((a) => ({ id: a.id, w: work[a.id] || {} }))
    .filter(({ id, w }) => (w.st === 'done' ? Date.now() - (w.at || 0) < 30 * 864e5 : w.st === 'doing' || (!over && Date.now() - onAt(id) < 30 * 864e5)));
  // after the event there's nothing left to add; what's being checked or worked on still shows
  const offer = over ? [] : free;
  const vip = waitingGuests >= 3 && offer.some((a) => a.id === 'vip');
  if (!offer.length && !pend.length && !rej.length && !mine.length) return null;
  const name = (id) => t(SHORT[id][0], SHORT[id][1]);
  const said = (w) => (w.note ? <>{' '}<bdi className="notr">{w.note}</bdi></> : null); // the team's own words, as written
  return (
    <div className="panel xs-panel" style={{ marginTop: 20 }}>
      <div className="xs-panel__head">
        <div>
          <h3 style={{ margin: '0 0 4px', fontSize: 18 }}>{offer.length ? 'خدمات تقدر تزوّدها' : 'خدماتكم'}</h3>
          <p className="dim" style={{ margin: 0, fontSize: 14 }}>{offer.length ? 'حتى بعد ما الدعوة اشتغلت: اختار، حوّل، وارفع صورة التحويل.' : 'هنا بتتابعوا كل خدمة لحد ما تتسلّم.'}</p>
        </div>
        {offer.length > 0 && <button type="button" className="btn btn--gold btn--sm" onClick={() => onOpen([])}><Icon n="plus" size={16} />زوّد دعوتك</button>}
      </div>
      {vip && (
        <p className="xs-line xs-line--tip"><Icon n="phone" size={16} /><span>{t(`فيه ${arNum(waitingGuests)} ضيف لسه مردّوش. فريقنا يكلّمهم ويأكد حضورهم ويبعتلك التقرير.`, `${waitingGuests} guests haven't replied yet. Our team can call them, confirm who's coming and send you the report.`)}</span><button type="button" className="xs-link" onClick={() => onOpen(['vip'])}>زوّد فريق VIP</button></p>
      )}
      {pend.map((x) => <p key={x.n} className="xs-line"><Icon n="clock" size={16} /><span>{t(`استلمنا تحويل ${addonNames(x.ids)}، وبنراجعه. أول ما نتأكد هتتفعّل هنا.`, `We got the transfer for the ${addonNames(x.ids)} and we're checking it. It switches on here once confirmed.`)}</span></p>)}
      {rej.map((x) => <p key={x.n} className="xs-line xs-line--bad"><Icon n="bell" size={16} /><span>{t(`تحويل ${addonNames(x.ids)} محتاج مراجعة: ${x.note}`, `The transfer for the ${addonNames(x.ids)} needs another look: ${x.note}`)}</span>{!over && <button type="button" className="xs-link" onClick={() => onOpen(x.ids.filter((id) => !owned.includes(id)))}>ابعت صورة تانية</button>}</p>)}
      {mine.map(({ id, w }) => (w.st === 'done'
        ? <p key={id} className="xs-line xs-line--ok"><Icon n="check" size={16} /><span>{t(`اتسلّمت: ${name(id)}.`, `Delivered: ${name(id)}.`)}{said(w)}</span></p>
        : w.st === 'doing'
          ? <p key={id} className="xs-line"><Icon n="clock" size={16} /><span>{t(`بنشتغل على ${name(id)} دلوقتي.`, `We're working on it now: ${name(id)}.`)}{said(w)}</span></p>
          : <p key={id} className="xs-line xs-line--ok"><Icon n="check" size={16} /><span>{t(`اتفعّلت: ${name(id)}. ${NEXT[id][0]}`, `Switched on: ${name(id)}. ${NEXT[id][1]}`)}</span><a className="xs-link" href={startMsg(inv, title, [id])} target="_blank" rel="noopener">كلّمنا نبدأ</a></p>))}
      {offer.length > 0 && (
        <div className="chips xs-chips">
          {offer.map((a) => <button key={a.id} type="button" className="chip" onClick={() => onOpen([a.id])}><Icon n={a.icon} size={14} />{t(SHORT[a.id][0], SHORT[a.id][1])} · {m.str(m.val(a.p))}</button>)}
        </div>
      )}
    </div>
  );
}

/* the shop itself, inside a modal */
export function ExtrasShop({ inv, host, title, pre = [], onDone, show }) {
  const { owned, waiting, extras, free } = addonState(inv, host);
  const [pick, setPick] = useState(() => pre.filter((id) => free.some((a) => a.id === id)));
  const [cur] = useCur();
  const m = money(cur);
  const [cfg, setCfg] = useState(null);
  const [method, setMethod] = useState('instapay');
  const [payer, setPayer] = useState((inv.pay && inv.pay.payer) || '');
  const [phone, setPhone] = useState((inv.pay && inv.pay.phone) || '');
  const [proof, setProof] = useState(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState('');
  const [sent, setSent] = useState(null);
  const fileRef = useRef();
  useEffect(() => { getConfig().then(setCfg); }, []);
  const intl = cfg && cfg.pay.intl;
  useEffect(() => { if (cfg && cur !== 'EGP' && cfg.pay.intl) setMethod('intl'); }, [cfg, cur]);
  const chosen = ADDONS.filter((a) => pick.includes(a.id));
  const egp = chosen.reduce((s, a) => s + a.p[0], 0);
  const total = Math.round(chosen.reduce((s, a) => s + m.val(a.p), 0) * 100) / 100;
  const number = cfg ? (method === 'vf' ? cfg.pay.vf : cfg.pay.instapay) : '';
  const pickFile = async (f) => {
    if (!f) return;
    setErr('');
    try { const s = await shrinkImage(f, 1600, 0.82, 900000); setProof(s.url); } catch (e) { setErr('الصورة دي مش راضية تفتح. جرّب سكرين شوت تاني.'); }
  };
  const submit = async () => {
    if (!chosen.length) { setErr('اختار خدمة واحدة على الأقل.'); return; }
    if (!payer.trim() || !phone.trim()) { setErr('اكتب اسم صاحب التحويل والرقم اللي حوّلت منه.'); return; }
    if (!proof) { setErr('ارفع صورة التحويل.'); return; }
    if (inv.demo || !inv.sid) { show('ده مثال تجريبي. في دعوتك الحقيقية التحويل بيوصلنا على طول.'); return; }
    setBusy(true); setErr('');
    try {
      const isIntl = method === 'intl';
      const r = await api('more', { body: { id: inv.sid, key: inv.key, ids: pick, proof, pay: { method, payer: payer.trim(), phone: phone.trim(), amount: isIntl ? total : egp, cur: isIntl ? cur : 'EGP' } } });
      track('purchase', { value: isIntl ? total : egp, currency: isIntl ? cur : 'EGP', content_type: 'product', content_name: 'addon' });
      setSent((r.extras || [])[(r.extras || []).length - 1] || { ids: pick, st: 'pending' });
      onDone && onDone(r);
    } catch (e) { setErr(e.status === 400 ? 'الخدمة دي عندك أو بنراجع تحويلها. حدّث الصفحة.' : errText(e)); }
    setBusy(false);
  };

  if (sent) {
    const on = extraOn(sent);
    return (
      <div className="xs">
        <span className="ig-check" style={{ margin: '0 auto 10px' }}><Icon n="check" size={28} /></span>
        <h3 style={{ margin: '0 0 6px', fontSize: 22, textAlign: 'center' }}>{on ? 'الخدمة اتفعّلت' : 'استلمنا تحويلك'}</h3>
        <p className="dim" style={{ textAlign: 'center', margin: '0 0 12px' }}>{on ? t(`${addonNames(sent.ids)} اتفعّلت على دعوتك. ${(sent.ids || []).map((id) => (NEXT[id] ? NEXT[id][0] : '')).join(' ')}`, `The ${addonNames(sent.ids)} is on for your invitation. ${(sent.ids || []).map((id) => (NEXT[id] ? NEXT[id][1] : '')).join(' ')}`) : t(`بنراجع التحويل ونفعّل ${addonNames(sent.ids)}. الحالة بتبان في «نظرة عامة» وبتتحدّث لوحدها.`, `We're checking the transfer and will switch on the ${addonNames(sent.ids)}. You'll see it in the overview; it updates by itself.`)}</p>
        <div className="chips" style={{ justifyContent: 'center' }}><a className="btn btn--ghost btn--sm" href={startMsg(inv, title, sent.ids)} target="_blank" rel="noopener"><Icon n="chat" size={16} />كلّمنا على الواتساب</a></div>
      </div>
    );
  }

  return (
    <div className="xs">
      <h3 style={{ margin: '0 0 4px', fontSize: 22 }}>زوّد دعوتك بخدمة</h3>
      <p className="dim" style={{ margin: '0 0 14px', fontSize: 14 }}>اختار اللي محتاجه، حوّل، وارفع صورة التحويل. بنفعّل الخدمة أول ما نراجع التحويل.</p>
      <div className="cr-addons">
        {ADDONS.map((a) => {
          const own = owned.includes(a.id);
          const wait = waiting.includes(a.id);
          const on = pick.includes(a.id);
          return (
            <button type="button" key={a.id} className={'cr-addon' + (on ? ' on' : '') + (own || wait ? ' xs-off' : '')} aria-pressed={on} disabled={own || wait} onClick={() => { setErr(''); setPick(on ? pick.filter((x) => x !== a.id) : [...pick, a.id]); }}>
              <Icon n={own ? 'check' : a.icon} size={22} /><span><b>{a.title}</b><small>{a.desc}</small></span><em>{own ? 'عندك' : wait ? 'بنراجع التحويل' : '+' + m.str(m.val(a.p))}</em>
            </button>
          );
        })}
      </div>
      {!free.length && <p className="dim" style={{ margin: '14px 0 0' }}>كل الخدمات عندك أو بنراجع تحويلها.</p>}
      {chosen.length > 0 && (
        <>
          <div className="cr-total"><span>الإجمالي</span><b>{m.str(total)}</b></div>
          <div className="cr-paybox">
            <p className="cr-label" style={{ marginTop: 0 }}>ادفع بالتحويل</p>
            <div className="chips" role="radiogroup" aria-label="طريقة الدفع">
              {[['instapay', 'إنستاباي'], ['vf', 'فودافون كاش']].concat(intl ? [['intl', 'من برّه مصر']] : []).map(([k, l]) => <button type="button" key={k} role="radio" className="chip" aria-checked={method === k} aria-pressed={method === k} onClick={() => setMethod(k)}>{l}</button>)}
            </div>
            {method === 'intl' ? (
              <ol className="cr-howpay">
                <li>{t(`حوّل ${m.str(total)} بالطريقة دي:`, `Transfer ${m.str(total)} this way:`)}<span className="cr-intl">{intl}</span></li>
                <li>ارفع صورة إيصال التحويل هنا.</li>
              </ol>
            ) : (
              <ol className="cr-howpay">
                <li>{t(`حوّل ${egp.toLocaleString('en-US')} جنيه ${method === 'vf' ? 'بفودافون كاش' : 'بإنستاباي'} على:`, `Send EGP ${egp.toLocaleString('en-US')} by ${method === 'vf' ? 'Vodafone Cash' : 'InstaPay'} to:`)}
                  <span className="cr-num"><b dir="ltr">{number || '…'}</b><button type="button" className="btn btn--ghost btn--sm" onClick={async () => { await copyText(number); show('اتنسخ الرقم'); }}><Icon n="copy" size={14} />انسخ</button></span>
                  {cfg && cfg.pay.name && <small className="dim">{t(`باسم ${cfg.pay.name}`, `In the name of ${cfg.pay.name}`)}</small>}
                </li>
                <li>خد سكرين شوت لرسالة التحويل وارفعها هنا.</li>
              </ol>
            )}
            {cur !== 'EGP' && method !== 'intl' && <p className="dim" style={{ fontSize: 13 }}>{t(`المبلغ بعملتك حوالي ${m.str(total)}. الدفع بإنستاباي وفودافون كاش بالجنيه المصري.`, `That's about ${m.str(total)} in your currency. InstaPay and Vodafone Cash payments are in Egyptian pounds.`)}{!intl && <> لو برّه مصر <a href={HELP_URL} target="_blank" rel="noopener">كلّمنا</a> ونظبطلك طريقة تانية.</>}</p>}
            <div className="cr-fields">
              <label className="field">اسم صاحب التحويل<input className="input" value={payer} onChange={(e) => setPayer(e.target.value)} autoComplete="name" /></label>
              <label className="field">الرقم اللي حوّلت منه<input className="input" dir="ltr" inputMode="tel" value={phone} onChange={(e) => setPhone(e.target.value)} placeholder="01xxxxxxxxx" /></label>
            </div>
            <button type="button" className={'cr-proof' + (proof ? ' has' : '')} onClick={() => fileRef.current.click()}>
              {proof ? <img src={proof} alt="صورة التحويل" /> : <Icon n="camera" size={26} />}
              <span><b>{proof ? 'غيّر الصورة' : 'ارفع صورة التحويل'}</b><small>{method === 'intl' ? 'صورة الإيصال' : 'سكرين شوت من ' + (method === 'vf' ? 'فودافون كاش' : 'إنستاباي')}</small></span>
            </button>
            <input ref={fileRef} type="file" accept="image/*" hidden onChange={(e) => { pickFile(e.target.files[0]); e.target.value = ''; }} />
          </div>
        </>
      )}
      {err && <p className="cr-err" role="alert">{err}</p>}
      {chosen.length > 0 && <button type="button" className="btn btn--gold btn--lg btn--block" disabled={busy} onClick={submit}>{busy ? 'بيتبعت…' : 'ابعت للمراجعة'}</button>}
      {extras.length > 0 && (
        <div className="xs-hist">
          <p className="cr-label">اللي طلبته قبل كده</p>
          <ul className="db-list">
            {[...extras].reverse().map((x) => (
              <li key={x.n}><span><b>{addonNames(x.ids)}</b><small>{amt(x.amount, x.cur)} · {new Date(x.at).toLocaleDateString(t('ar-EG', 'en-GB'), { day: 'numeric', month: 'short' })}{x.st === 'no' && x.note ? t(` · «${x.note}»`, ` · "${x.note}"`) : ''}</small></span><em className={'xs-st xs-st--' + (extraOn(x) ? 'ok' : x.st)}>{extraOn(x) ? 'اتفعّلت' : x.st === 'no' ? 'محتاجة مراجعة' : 'بنراجع التحويل'}</em></li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}
