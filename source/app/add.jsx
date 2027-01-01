// «أسامي من أهلكم», the relative's side: /add/<invitation id>#<link id>.<secret>. The hosts sent this link to one person
// (the groom's mother, an aunt…), who adds their own guests' names and numbers here: typed one by one, pasted as a list,
// picked from the phone's contacts (Android) or from a contacts file. The secret stays after the # (never in a server log
// or a referrer) and goes only in POST bodies. The page speaks the invitation's voice (Egyptian, Gulf or English) and
// shows only its names, occasion and date, and the names this person sent.
import React, { useEffect, useMemo, useRef, useState } from 'react';
import { createRoot } from 'react-dom/client';
import { Mark, Icon, useToast } from './components.jsx';
import { occById, designById, styleOf, fmtDate, arNum } from './designs.js';
import { api } from './api.js';
import { parseGuests, canPickContacts, pickContacts, isVcf, parseVcf, telOf } from './store.js';

const countAr = (n, gulf) => (n === 1 ? 'اسم واحد' : n === 2 ? 'اسمين' : n % 100 >= 3 && n % 100 <= 10 ? `${arNum(n)} ${gulf ? 'أسماء' : 'أسامي'}` : `${arNum(n)} اسم`);
const peopleAr = (n, gulf) => (n === 1 ? (gulf ? 'شخص واحد' : 'فرد واحد') : n === 2 ? (gulf ? 'شخصين' : 'فردين') : `${arNum(n)} ${gulf ? (n <= 10 ? 'أشخاص' : 'شخص') : n <= 10 ? 'أفراد' : 'فرد'}`);
const TX = {
  eg: {
    hi: (n) => `أهلًا يا ${n} 🤍`, lead: (title) => `ضيفوا أسامي ضيوفكم ل${title}`,
    how: 'اكتبوها أو اختاروها من جهات الاتصال، وهتوصل لأصحاب المناسبة على طول.',
    one: 'ضيفوا ضيف', name: 'الاسم', namePh: 'خالتو منى', phone: 'رقم الموبايل (اختياري)', people: 'كام فرد؟', any: 'مش مهم', add: 'ضيف',
    list: 'عندكم لستة؟', paste: 'الصقوا لستة', pastePh: 'كل ضيف في سطر، والرقم جنبه:\nخالتو منى 01012345678\nعمو سامي 01112345678', addAll: 'ضيفهم',
    contacts: 'من جهات الاتصال', file: 'من ملف (جهات اتصال أو Excel)',
    ios: 'على الآيفون: من «جهات الاتصال» افتحوا «القوائم»، ودوسوا مطوّل على القايمة واختاروا «تصدير»، وارفعوا الملف من «من ملف».',
    mine: 'الأسامي اللي بعتوها', none: 'لسه مبعتوش أسامي.', got: 'وصل', inList: 'اتضاف', remove: 'شيل الاسم',
    sent: (n, d) => `وصل ${countAr(n)}${d ? ` · ${d === 1 ? 'اسم واحد كان' : countAr(d) + ' كانوا'} في لستتكم` : ''}`, dup: 'الأسامي دي في لستتكم من قبل.', full: 'وصلتوا لأكتر عدد أسامي من اللينك ده.',
    noName: 'اكتبوا الاسم الأول.', badPhone: 'الرقم مش مظبوط. اكتبوه بالأرقام.', empty: 'مفيش أسامي هنا.', removed: 'اتشال الاسم.',
    err: 'حصلت مشكلة. جرّبوا تاني.', net: 'النت فصل. اتأكدوا من الاتصال وجرّبوا تاني.', slow: 'استنوا دقيقة وجرّبوا تاني.', noContacts: 'مقدرناش نفتح جهات الاتصال. ارفعوا ملف جهات الاتصال بدلها.',
    closedT: 'اللينك ده مبقاش شغال', closedP: 'لو لسه عايزين تبعتوا أسامي، اطلبوا لينك جديد من أصحاب المناسبة.',
    overT: 'المناسبة خلصت 🤍', overP: 'شكرًا إنكم شاركتونا. اللينك ده مبقاش بياخد أسامي.',
    count: (n) => countAr(n), people_: (n) => peopleAr(n), load: 'بنفتح اللينك…', brand: 'طلّة'
  },
  gulf: {
    hi: (n) => `هلا ${n} 🤍`, lead: (title) => `أضيفوا أسماء ضيوفكم ل${title}`,
    how: 'اكتبوها أو اختاروها من جهات الاتصال، وبتوصل لأصحاب المناسبة على طول.',
    one: 'أضيفوا ضيف', name: 'الاسم', namePh: 'أم محمد', phone: 'رقم الجوال (اختياري)', people: 'كم شخص؟', any: 'مو مهم', add: 'أضف',
    list: 'عندكم قائمة؟', paste: 'الصقوا قائمة', pastePh: 'كل ضيف في سطر، والرقم جنبه:\nأم محمد 0501234567\nأبو سعد 0551234567', addAll: 'أضيفوهم',
    contacts: 'من جهات الاتصال', file: 'من ملف (جهات اتصال أو Excel)',
    ios: 'على الآيفون: من «جهات الاتصال» افتحوا «القوائم»، واضغطوا مطوّل على القائمة واختاروا «تصدير»، وارفعوا الملف من «من ملف».',
    mine: 'الأسماء اللي أرسلتوها', none: 'ما أرسلتوا أسماء للحين.', got: 'وصل', inList: 'انضاف', remove: 'احذف الاسم',
    sent: (n, d) => `وصل ${countAr(n, true)}${d ? ` · ${d === 1 ? 'اسم واحد كان' : countAr(d, true) + ' كانت'} موجودة في قائمتكم` : ''}`, dup: 'هالأسماء موجودة في قائمتكم من قبل.', full: 'وصلتوا لأكثر عدد أسماء من هالرابط.',
    noName: 'اكتبوا الاسم أول.', badPhone: 'الرقم مو صحيح. اكتبوه بالأرقام.', empty: 'ما فيه أسماء هنا.', removed: 'انحذف الاسم.',
    err: 'صارت مشكلة. جرّبوا مرة ثانية.', net: 'انقطع الإنترنت. تأكدوا من الاتصال وجرّبوا مرة ثانية.', slow: 'انتظروا دقيقة وجرّبوا مرة ثانية.', noContacts: 'ما قدرنا نفتح جهات الاتصال. ارفعوا ملف جهات الاتصال بدالها.',
    closedT: 'هالرابط ما عاد يشتغل', closedP: 'إذا تبون ترسلون أسماء، اطلبوا رابط جديد من أصحاب المناسبة.',
    overT: 'المناسبة خلصت 🤍', overP: 'شكرًا على مشاركتكم. هالرابط ما عاد يستقبل أسماء.',
    count: (n) => countAr(n, true), people_: (n) => peopleAr(n, true), load: 'نفتح الرابط…', brand: 'طلّة'
  },
  en: {
    hi: (n) => `Hello ${n} 🤍`, lead: (title) => `Add your guests' names for ${title}`,
    how: 'Type them in or pick them from your contacts, and they go straight to the hosts.',
    one: 'Add a guest', name: 'Name', namePh: 'Aunt Mona', phone: 'Mobile number (optional)', people: 'How many people?', any: 'Any', add: 'Add',
    list: 'Have a list?', paste: 'Paste a list', pastePh: 'One guest per line, with the number next to it:\nAunt Mona 01012345678\nUncle Sami 01112345678', addAll: 'Add them',
    contacts: 'From contacts', file: 'From a file (contacts or Excel)',
    ios: 'On iPhone: in Contacts open Lists, press and hold the list, choose Export, then upload the file with “From a file”.',
    mine: 'Names you sent', none: 'No names sent yet.', got: 'Received', inList: 'Added', remove: 'Remove the name',
    sent: (n, d) => `${n === 1 ? '1 name' : n + ' names'} sent${d ? ` · ${d} already on your list` : ''}`, dup: 'These names are already on your list.', full: 'You have reached the most names this link can take.',
    noName: 'Type the name first.', badPhone: 'That number doesn\'t look right. Use digits.', empty: 'No names here.', removed: 'Name removed.',
    err: 'Something went wrong. Please try again.', net: 'You seem to be offline. Check your connection and try again.', slow: 'Please wait a minute and try again.', noContacts: 'We couldn\'t open your contacts. Upload a contacts file instead.',
    closedT: 'This link isn\'t open anymore', closedP: 'If you still want to send names, ask the hosts for a new link.',
    overT: 'The celebration is over 🤍', overP: 'Thank you for being part of it. This link no longer takes names.',
    count: (n) => (n === 1 ? '1 name' : n + ' names'), people_: (n) => (n === 1 ? '1 person' : n + ' people'), load: 'Opening the link…', brand: 'Talla'
  }
};

function useLink() {
  return useMemo(() => {
    const p = location.pathname.match(/^\/add\/([a-z0-9]{4,16})\/?$/);
    const h = location.hash.match(/^#([a-z0-9]{4,12})\.([A-Za-z0-9]{16,80})$/);
    return p && h ? { id: p[1], h: h[1], t: h[2] } : null;
  }, []);
}

function Closed({ title, text }) {
  return (
    <main className="fm-page fm-page--closed">
      <Mark size={44} />
      <h1>{title}</h1>
      <p>{text}</p>
    </main>
  );
}

function App() {
  const link = useLink();
  const [st, setSt] = useState(link ? 'load' : 'closed');
  const [d, setD] = useState(null);
  const [mine, setMine] = useState([]);
  const [toast, show] = useToast();
  const [name, setName] = useState('');
  const [phone, setPhone] = useState('');
  const [c, setC] = useState('');
  const [pasteOn, setPasteOn] = useState(false);
  const [txt, setTxt] = useState('');
  const [busy, setBusy] = useState(false);
  const fileRef = useRef();
  const nameRef = useRef();
  const canPick = useMemo(canPickContacts, []);
  const ios = useMemo(() => /iPhone|iPad|iPod/.test(navigator.userAgent || '') || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1), []);
  const body = (x) => ({ id: link.id, h: link.h, t: link.t, ...x });
  const load = () => api('famget', { body: body({}) }).then((r) => { setD(r); setMine(r.mine || []); setSt(r.off ? 'closed' : r.over ? 'over' : 'ok'); }).catch((e) => setSt(e.status === 403 || e.status === 404 ? 'closed' : (s) => (s === 'load' ? 'err' : s)));
  useEffect(() => {
    if (!link) return undefined;
    load();
    // back on the page later (after WhatsApp, say): the hosts may have added some of the names by now
    const back = () => { if (!document.hidden) load(); };
    document.addEventListener('visibilitychange', back);
    return () => document.removeEventListener('visibilitychange', back);
  }, []);
  // the invitation's voice: English, Gulf (a Saudi, Kuwaiti, Emirati or Gulf design) or Egyptian
  const inv = (d && d.inv) || {};
  const voice = inv.lang === 'en' ? 'en' : ['sa', 'kw', 'ae', 'gulf'].includes(styleOf(designById(inv.design))) ? 'gulf' : 'eg';
  const T = TX[voice];
  const en = voice === 'en';
  useEffect(() => {
    document.documentElement.lang = en ? 'en' : 'ar';
    document.documentElement.dir = en ? 'ltr' : 'rtl';
    if (d) document.title = (en ? 'Add your guests' : voice === 'gulf' ? 'أضيفوا ضيوفكم' : 'ضيفوا ضيوفكم') + ' | ' + T.brand;
  }, [voice, d]);
  const fail = (e) => {
    if (e.status === 403 || e.status === 404) { setSt('closed'); return; }
    if (e.status === 409) { setSt('over'); return; }
    show(!e.status ? T.net : e.status === 429 ? T.slow : T.err);
  };
  const send = async (list) => {
    const clean = list.map((x) => ({ n: String(x.name || '').trim(), p: x.phone || '', c: Number(x.c) || 0 })).filter((x) => x.n || x.p);
    if (!clean.length) { show(T.empty); return false; }
    setBusy(true);
    try {
      const r = await api('famadd', { body: body({ list: clean }) });
      setMine(r.mine || []);
      show(r.added ? T.sent(r.added, r.dup) : r.full ? T.full : T.dup);
      return true;
    } catch (e) { fail(e); return false; } finally { setBusy(false); }
  };
  const addOne = async (e) => {
    e.preventDefault();
    if (!name.trim()) { show(T.noName); return; }
    if (phone.trim() && !telOf(phone)) { show(T.badPhone); return; }
    if (await send([{ name, phone: telOf(phone), c }])) { setName(''); setPhone(''); setC(''); if (nameRef.current) nameRef.current.focus(); }
  };
  const addPaste = async () => { if (await send(parseGuests(txt))) { setTxt(''); setPasteOn(false); } };
  const fromContacts = async () => {
    try { const people = await pickContacts(); if (people.length) await send(people); } catch (e) { show(T.noContacts); }
  };
  const fromFile = async (f) => {
    const text = await f.text();
    await send(isVcf(text) || /\.vcf$/i.test(f.name) ? parseVcf(text) : parseGuests(text));
  };
  const remove = async (x) => {
    try { const r = await api('famdel', { body: body({ e: x.id }) }); setMine(r.mine || []); show(T.removed); } catch (e) { fail(e); }
  };

  if (st === 'closed') {
    // before the invitation is known the page can't know its voice: both languages, Arabic first
    if (!d) return <Closed title={`${TX.eg.closedT} · ${TX.en.closedT}`} text={`${TX.eg.closedP} · ${TX.en.closedP}`} />;
    return <Closed title={T.closedT} text={T.closedP} />;
  }
  if (st === 'err') return <Closed title={TX.eg.err} text={TX.en.err} />;
  if (st === 'load' || !d) return <main className="fm-page fm-page--closed"><Mark size={44} /><p>{TX.eg.load}</p></main>;

  const o = occById(inv.occ);
  const names = inv.n2 ? (en ? `${inv.n1} & ${inv.n2}` : `${inv.n1} و${inv.n2}`) : inv.n1;
  const title = en ? `${names}'s ${o.en.toLowerCase()}` : `${o.ar} ${names}`;
  const over = st === 'over';
  const most = d.max || 10;
  return (
    <main className={'fm-page' + (en ? ' fm-page--en' : '')} dir={en ? 'ltr' : 'rtl'} lang={en ? 'en' : 'ar'}>
      <header className="fm-top"><Mark size={28} /><span>{T.brand}</span></header>
      <section className="fm-hero">
        <p className="fm-hero__hi notr">{T.hi(d.name)}</p>
        <p className="fm-hero__occ">{en ? o.en : o.ar}</p>
        <h1 className="fm-hero__names notr">{names}</h1>
        {inv.date && <p className="fm-hero__date">{fmtDate(inv.date, en ? 'en' : 'ar')}</p>}
        {!over && <p className="fm-hero__lead"><b>{T.lead(title)}</b><span>{T.how}</span></p>}
      </section>
      {over ? (
        <section className="panel fm-box fm-over"><h2>{T.overT}</h2><p className="dim">{T.overP}</p></section>
      ) : (
        <>
          <form className="panel fm-box fm-one" onSubmit={addOne}>
            <h2>{T.one}</h2>
            <label className="field">{T.name}<input ref={nameRef} className="input fm-in-name" value={name} maxLength={60} placeholder={T.namePh} onChange={(e) => setName(e.target.value)} autoComplete="off" /></label>
            <div className="fm-one__row">
              <label className="field fm-one__tel">{T.phone}<input className="input fm-in-phone" type="tel" inputMode="tel" dir="ltr" value={phone} maxLength={24} placeholder="01012345678" onChange={(e) => setPhone(e.target.value)} autoComplete="off" /></label>
              <label className="field fm-one__c">{T.people}
                <select className="select fm-in-c" value={c} onChange={(e) => setC(e.target.value)}>
                  <option value="">{T.any}</option>
                  {Array.from({ length: Math.min(20, most) }, (_, i) => <option key={i} value={i + 1}>{en ? i + 1 : arNum(i + 1)}</option>)}
                </select>
              </label>
            </div>
            <button type="submit" className="btn btn--gold fm-in-add" disabled={busy}><Icon n="plus" size={18} />{T.add}</button>
          </form>
          <section className="panel fm-box fm-tools">
            <h2>{T.list}</h2>
            <div className="chips">
              <button type="button" className="btn btn--ghost btn--sm fm-paste" aria-expanded={pasteOn} onClick={() => setPasteOn(!pasteOn)}><Icon n="copy" size={16} />{T.paste}</button>
              {canPick && <button type="button" className="btn btn--gold btn--sm fm-contacts" onClick={fromContacts} disabled={busy}><Icon n="phone" size={16} />{T.contacts}</button>}
              <button type="button" className="btn btn--ghost btn--sm fm-file" onClick={() => fileRef.current.click()} disabled={busy}><Icon n="card" size={16} />{T.file}</button>
              <input ref={fileRef} type="file" accept=".vcf,.vcard,.csv,.txt,text/vcard,text/x-vcard,text/csv,text/plain" hidden onChange={async (e) => { const f = e.target.files[0]; if (f) await fromFile(f); e.target.value = ''; }} />
            </div>
            {pasteOn && (
              <div className="fm-pastebox">
                <textarea className="textarea fm-in-paste" rows="5" dir="auto" placeholder={T.pastePh} value={txt} onChange={(e) => setTxt(e.target.value)} />
                <button type="button" className="btn btn--gold btn--sm fm-in-pasteadd" disabled={busy || !txt.trim()} onClick={addPaste}><Icon n="plus" size={16} />{T.addAll}</button>
              </div>
            )}
            {!canPick && ios && <p className="dim fm-hint">{T.ios}</p>}
          </section>
        </>
      )}
      <section className="panel fm-box fm-mine">
        <h2>{T.mine}{mine.length > 0 && <span className="fm-mine__n">{T.count(mine.length)}</span>}</h2>
        {mine.length ? (
          <ul className="db-list fm-mine__list">
            {mine.map((x) => (
              <li key={x.id} className={x.st === 'in' ? 'is-in' : ''}>
                <span className="fm-mine__who"><b className="notr">{x.n}</b><small>{x.p ? <bdi dir="ltr">{x.p}</bdi> : null}{x.p && x.c ? ' · ' : ''}{x.c ? T.people_(x.c) : ''}</small></span>
                <span className="fm-mine__end">
                  <span className={'fm-st fm-st--' + x.st}>{x.st === 'in' ? <><Icon n="check" size={14} sw={2.6} />{T.inList}</> : T.got}</span>
                  {x.rm && !over && <button type="button" className="fm-rm" aria-label={T.remove + ' ' + x.n} title={T.remove} onClick={() => remove(x)}><Icon n="trash" size={17} /></button>}
                </span>
              </li>
            ))}
          </ul>
        ) : <p className="dim">{T.none}</p>}
      </section>
      <p className="fm-foot"><a href="/" className="dim">{en ? 'Digital invitations by Talla' : voice === 'gulf' ? 'دعوات إلكترونية من طلّة' : 'دعوات ديجيتال من طلّة'}</a></p>
      {toast}
    </main>
  );
}

createRoot(document.getElementById('app')).render(<App />);
