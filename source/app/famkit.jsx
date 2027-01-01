/* «أسامي من أهلكم»: each side of the family brings its own guests. The hosts send a relative (the groom's mother, an
   aunt…) a link; the relative adds their guests' names and numbers from their own phone (/add/<id>#<link>.<secret>); the
   names wait here at the top of «الضيوف» until the hosts add them to their list with one tap.
   The link's secret comes back from the server once, so this device keeps it (talla.fam.<id>) to share the link again. */
import React, { useMemo, useState } from 'react';
import { Icon, copyText } from './components.jsx';
import { api, errText } from './api.js';
import { arNum, occById } from './designs.js';
import { t } from './i18n.js';
import { ls, mergeGuests, phoneKey, pushGuests } from './store.js';

export const FAM_LINKS = 10;
const keysOf = (inv) => ls.read('talla.fam.' + inv.sid, {}) || {};
const keepKey = (inv, id, tok) => ls.write('talla.fam.' + inv.sid, { ...keysOf(inv), [id]: tok });
export const famUrl = (inv, id, tok) => `${location.origin}/add/${inv.sid}#${id}.${tok}`;
// «اسم واحد، اسمين، ٥ أسامي، ١٢ اسم»
export const namesAr = (n) => (n === 1 ? 'اسم واحد' : n === 2 ? 'اسمين' : n % 100 >= 3 && n % 100 <= 10 ? `${arNum(n)} أسامي` : `${arNum(n)} اسم`);
const namesEn = (n) => (n === 1 ? '1 name' : `${n} names`);
// the ready WhatsApp message to the relative, in the invitation's voice
const ASK = {
  eg: 'ممكن تبعتولنا أسامي ضيوفكم ل{title}؟ اكتبوها أو اختاروها من جهات الاتصال من اللينك ده، وهتوصلنا على طول 🤍\n{link}',
  gulf: 'ممكن ترسلون لنا أسماء ضيوفكم ل{title}؟ اكتبوها أو اختاروها من جهات الاتصال من هالرابط، وبتوصلنا على طول 🤍\n{link}',
  en: 'Could you send us the names of your guests for {title}? Type them in or pick them from your contacts at this link, and they\'ll come straight to us 🤍\n{link}'
};
export const famMsg = (voice, title, link) => (ASK[voice] || ASK.eg).replace('{title}', title).replace('{link}', link);
// seats for a name: what the relative wrote for them, up to the link's limit, or the link's own number
const seatsOf = (e, l) => (e.c ? (l.max ? Math.min(e.c, l.max) : e.c) : l.max || 0);
// can this invitation have links? It has to be on the server, not the sample
export const famOk = (inv) => !!(inv && inv.sid && inv.key && !inv.demo);

/* the links panel, in a modal: make a link for one person, share it, see what came, stop it */
export function FamPanel({ inv, host, onFam, show, voice, title, closed }) {
  const fam = (host && host.fam) || { links: [], wait: [] };
  const [name, setName] = useState('');
  const [group, setGroup] = useState('');
  const [max, setMax] = useState('');
  const [busy, setBusy] = useState(false);
  const [keys, setKeys] = useState(() => keysOf(inv));
  const [fresh, setFresh] = useState('');
  const two = occById(inv.occ).two;
  const groups = useMemo(() => [...new Set([...(two ? [t('أهل العريس', "Groom's family"), t('أهل العروسة', "Bride's family")] : []), ...(inv.guests || []).map((g) => String(g.group || '').trim()).filter(Boolean)])].slice(0, 8), [inv.guests, two]);
  const active = fam.links.filter((l) => !l.off);
  const make = async (e) => {
    e.preventDefault();
    if (!name.trim() || busy) return;
    setBusy(true);
    try {
      const r = await api('famnew', { body: { id: inv.sid, key: inv.key, name: name.trim(), group: group.trim(), max: Number(max) || 0 } });
      keepKey(inv, r.link.id, r.t);
      setKeys(keysOf(inv));
      setFresh(r.link.id);
      onFam(r.fam);
      setName(''); setGroup(''); setMax('');
      show('اللينك جاهز. ابعتوه على واتساب.');
    } catch (x) { show(x.message === 'max links' ? 'وصلتوا لـ١٠ لينكات، ده الحد. وقّفوا لينك مش محتاجينه.' : x.message === 'over' ? 'المناسبة خلصت، فاللينكات مبقتش بتاخد أسامي.' : errText(x)); }
    setBusy(false);
  };
  const share = (l) => window.open('https://wa.me/?text=' + encodeURIComponent(famMsg(voice, title, famUrl(inv, l.id, keys[l.id]))), '_blank');
  const copy = async (l) => { await copyText(famUrl(inv, l.id, keys[l.id])); show('اتنسخ اللينك'); };
  const stop = async (l) => {
    if (!confirm(t(`نوقّف لينك ${l.name}؟ مش هيقدر يبعت أسامي تاني، واللي بعته هيفضل عندكم.`, `Stop ${l.name}'s link? No more names can come from it, and the ones already sent stay with you.`))) return;
    try { const r = await api('famoff', { body: { id: inv.sid, key: inv.key, h: l.id } }); onFam(r.fam); show('اللينك وقف.'); } catch (x) { show(errText(x)); }
  };
  const counts = (l) => (l.sent ? t(`الأسامي: ${arNum(l.sent)}${l.wait ? ` · مستنيين مراجعة: ${arNum(l.wait)}` : ''}`, `${namesEn(l.sent)}${l.wait ? ` · ${l.wait} to review` : ''}`) : t('لسه مفيش أسامي', 'No names yet'));
  return (
    <div className="fm">
      <span className="fm__icon" aria-hidden="true"><Icon n="users" size={26} /></span>
      <h3>أسامي من أهلكم</h3>
      <p className="dim fm__lead">ابعتوا لينك لحد من العيلة، ومن موبايله يكتب أسامي ضيوفه وأرقامهم أو يختارهم من جهات الاتصال. الأسامي بتوصلكم هنا في «الضيوف»، تراجعوها وتضيفوها بدوسة.</p>
      {closed ? <p className="xs-line"><Icon n="cal" size={16} /><span>المناسبة خلصت، فمفيش لينكات جديدة.</span></p>
        : active.length >= FAM_LINKS ? <p className="xs-line"><Icon n="users" size={16} /><span>وصلتوا لـ١٠ لينكات، ده الحد. وقّفوا لينك مش محتاجينه عشان تعملوا غيره.</span></p>
        : (
          <form className="fm__form" onSubmit={make}>
            <label className="field">مين هيبعت الأسامي؟<input className="input fm-name" value={name} maxLength={40} placeholder="ماما، خالتو منى، عمو سامي…" onChange={(e) => setName(e.target.value)} /></label>
            <label className="field">الأسامي هتدخل مجموعة<input className="input fm-group" value={group} maxLength={40} list="fm-groups" placeholder="أهل العريس، الجيران…" onChange={(e) => setGroup(e.target.value)} /></label>
            <datalist id="fm-groups">{groups.map((g) => <option key={g} value={g} />)}</datalist>
            {groups.length > 0 && <div className="chips fm__sugg">{groups.map((g) => <button key={g} type="button" className="chip chip--sm notr" aria-pressed={group === g} onClick={() => setGroup(group === g ? '' : g)}>{g}</button>)}</div>}
            <label className="field">المقاعد لكل ضيف (اختياري)
              <select className="select fm-max" value={max} onChange={(e) => setMax(e.target.value)}>
                <option value="">زي باقي الضيوف</option>
                {Array.from({ length: 10 }, (_, i) => <option key={i} value={i + 1}>{t(arNum(i + 1), String(i + 1))}</option>)}
              </select>
            </label>
            <button type="submit" className="btn btn--gold btn--sm fm-make" disabled={busy || !name.trim()}><Icon n="link" size={16} />{busy ? 'بنعمل اللينك…' : 'اعمل اللينك'}</button>
          </form>
        )}
      {fam.links.length > 0 && (
        <ul className="db-list fm__links">
          {fam.links.slice().reverse().map((l) => (
            <li key={l.id} className={(l.off ? 'is-off' : '') + (fresh === l.id ? ' is-new' : '')} data-link={l.id}>
              <span className="fm__who"><b className="notr">{l.name}</b><small>{l.group ? <bdi className="notr">{l.group}</bdi> : null}{l.group ? ' · ' : ''}{counts(l)}</small></span>
              {l.off ? <span className="db-pill fm__off">اللينك واقف</span> : (
                <span className="fm__acts">
                  {keys[l.id] ? (
                    <>
                      <button type="button" className={'btn btn--sm fm-wa ' + (fresh === l.id ? 'btn--gold' : 'btn--ghost')} onClick={() => share(l)}><Icon n="send" size={15} />ابعت على واتساب</button>
                      <button type="button" className="btn btn--ghost btn--sm fm-copy" onClick={() => copy(l)}><Icon n="copy" size={15} />انسخ اللينك</button>
                    </>
                  ) : <small className="dim fm__else">اللينك ده اتعمل من جهاز تاني، ابعتوه من هناك.</small>}
                  <button type="button" className="xs-link fm-stop" onClick={() => stop(l)}>وقّف اللينك</button>
                </span>
              )}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

/* at the top of «الضيوف»: one card per person whose names are waiting, with the review list */
export function FamReview({ inv, setInv, host, onFam, show }) {
  const fam = host && host.fam;
  if (!famOk(inv) || !fam || !fam.wait || !fam.wait.length) return null;
  return fam.links.filter((l) => fam.wait.some((e) => e.h === l.id)).map((l) => <FamCard key={l.id} inv={inv} setInv={setInv} link={l} list={fam.wait.filter((e) => e.h === l.id)} onFam={onFam} show={show} />);
}

function FamCard({ inv, setInv, link, list, onFam, show }) {
  const [open, setOpen] = useState(false);
  const [mark, setMark] = useState({});
  const [busy, setBusy] = useState(false);
  const have = useMemo(() => ({
    phones: new Set((inv.guests || []).map((g) => phoneKey(g.phone)).filter(Boolean)),
    names: new Set((inv.guests || []).map((g) => String(g.name || '').replace(/\s+/g, ' ').trim()))
  }), [inv.guests]);
  // already on the list: the same number (+20 / 0020 / 010 are one) or exactly the same name
  const dup = (e) => { const k = phoneKey(e.p); return (!!k && have.phones.has(k)) || have.names.has(e.n); };
  const on = (e) => (e.id in mark ? mark[e.id] : !dup(e));
  const picked = list.filter(on);
  const rest = list.filter((e) => !on(e));
  const add = async () => {
    if (!picked.length || busy) return;
    setBusy(true);
    const next = mergeGuests(inv, picked.map((e) => ({ name: e.n, phone: e.p, group: link.group, max: seatsOf(e, link) })), link.group);
    const n = next.guests.length - (inv.guests || []).length;
    setInv(next);
    try {
      await pushGuests(next);
      const r = await api('famset', { body: { id: inv.sid, key: inv.key, in: picked.map((e) => e.id) } });
      onFam(r.fam);
      setMark({});
      show(n ? `اتضاف ${arNum(n)} ضيف` : 'مفيش أسامي جديدة');
    } catch (x) { show(errText(x)); }
    setBusy(false);
  };
  // the ones not ticked: a name already on the list counts as added, the others are passed on
  const drop = async () => {
    if (!rest.length || busy) return;
    setBusy(true);
    try {
      const r = await api('famset', { body: { id: inv.sid, key: inv.key, in: rest.filter(dup).map((e) => e.id), no: rest.filter((e) => !dup(e)).map((e) => e.id) } });
      onFam(r.fam);
      setMark({});
      show('تمام، شيلناهم من المراجعة.');
    } catch (x) { show(errText(x)); }
    setBusy(false);
  };
  const all = picked.length === list.length;
  return (
    <div className="panel fm-card" data-link={link.id}>
      <div className="fm-card__head">
        <span className="fm-card__icon" aria-hidden="true"><Icon n="users" size={20} /></span>
        <p className="fm-card__t">{t(`وصلكم ${namesAr(list.length)} من ${link.name} — راجعوهم`, `${link.name} sent ${namesEn(list.length)} — review them`)}</p>
        <button type="button" className="btn btn--gold btn--sm fm-open" aria-expanded={open} onClick={() => setOpen(!open)}>{open ? 'اقفل' : 'راجعوهم'}</button>
      </div>
      {open && (
        <>
          <p className="dim fm-card__sub">{[link.group ? t(`هيدخلوا مجموعة «${link.group}»`, `They go into “${link.group}”`) : '', link.max ? t(`كل ضيف لحد ${arNum(link.max)} أفراد`, `up to ${link.max} people each`) : ''].filter(Boolean).join(' · ') || t('راجعوا الأسامي وضيفوا اللي عايزينه.', 'Review the names and add the ones you want.')}</p>
          <label className="fm-all"><input type="checkbox" checked={all} onChange={() => setMark(Object.fromEntries(list.map((e) => [e.id, !all])))} /><span>{all ? 'شيل العلامة من الكل' : 'علّم على الكل'}</span></label>
          <ul className="fm-rev">
            {list.map((e) => (
              <li key={e.id} className={dup(e) ? 'is-dup' : ''}>
                <label>
                  <input type="checkbox" checked={on(e)} onChange={() => setMark({ ...mark, [e.id]: !on(e) })} aria-label={e.n} />
                  <span className="fm-rev__who"><b className="notr">{e.n}</b><small>{e.p ? <bdi className="notr" dir="ltr">{e.p}</bdi> : t('من غير رقم', 'no number')}{seatsOf(e, link) ? t(` · ${arNum(seatsOf(e, link))} أفراد`, ` · ${seatsOf(e, link)} people`) : ''}</small></span>
                  {dup(e) && <span className="fm-dup">موجود عندكم</span>}
                </label>
              </li>
            ))}
          </ul>
          <div className="chips fm-card__acts">
            <button type="button" className="btn btn--gold btn--sm fm-add" disabled={busy || !picked.length} onClick={add}><Icon n="plus" size={16} />{t(`ضيفهم (${arNum(picked.length)})`, `Add them (${picked.length})`)}</button>
            <button type="button" className="btn btn--ghost btn--sm fm-drop" disabled={busy || !rest.length} onClick={drop}>{t(`مش عايزهم (${arNum(rest.length)})`, `We don't want them (${rest.length})`)}</button>
          </div>
        </>
      )}
    </div>
  );
}

/* one line on the overview while names are waiting */
export function FamLine({ inv, host, onGo }) {
  const fam = host && host.fam;
  const n = famOk(inv) && fam && fam.wait ? fam.wait.length : 0;
  if (!n) return null;
  const from = [...new Set(fam.wait.map((e) => e.h))];
  const one = from.length === 1 ? (fam.links.find((l) => l.id === from[0]) || {}).name : '';
  return (
    <p className="xs-line xs-line--tip fm-line">
      <Icon n="users" size={16} />
      <span>{one ? t(`وصلكم ${namesAr(n)} من ${one} لضيوفكم، مستنيين تراجعوهم.`, `${one} sent ${namesEn(n)} for your guest list, waiting for you to review.`) : t(`وصلكم ${namesAr(n)} من أهلكم لضيوفكم، مستنيين تراجعوهم.`, `Your family sent ${namesEn(n)} for your guest list, waiting for you to review.`)}</span>
      <button type="button" className="xs-link" onClick={onGo}>راجعوهم</button>
    </p>
  );
}
