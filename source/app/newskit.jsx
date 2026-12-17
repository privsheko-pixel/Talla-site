/* A change of plans from «دعواتي»: a new date or place, a postponement with no date yet, or a cancellation. The hosts set it
   once; the invitation says so to anyone who opens it, whoever had replied is asked to confirm again, and each guest gets a
   WhatsApp message with their own name and link. */
import React, { useState } from 'react';
import { Icon } from './components.jsx';
import { arNum, fmtDate } from './designs.js';
import { api, errText } from './api.js';
import { LANG } from './i18n.js';
import { newsOf, movesOf, newsHead, dateOf, placeOf } from './news.js';

const PLAN = ['date', 'time', 'venue', 'address', 'map'];
const pick = (x) => Object.fromEntries(PLAN.map((k) => [k, (x && x[k]) || '']));
const same = (a, b) => ['date', 'time', 'venue', 'address'].every((k) => (a[k] || '').trim() === (b[k] || '').trim());
// the second party's empty date or time means "the same as the first"
const pick2 = (inv) => (inv.split ? { ...pick(inv.split), date: inv.split.date || inv.date || '', time: inv.split.time || inv.time || '' } : null);

// has this guest been told about the notice that's up now?
export const toldOf = (g, news) => !!news && (g.newsAt || 0) >= news.at;
// people who know the old plan: the invitation reached them, they opened it, or they replied
export const knowsOf = (g) => g.status !== 'pending';

function Fields({ v, set, label }) {
  const f = (k) => ({ value: v[k], onChange: (e) => set({ ...v, [k]: e.target.value }) });
  return (
    <fieldset className="nw-f">
      {label && <legend className="notr">{label}</legend>}
      <div className="nw-f__two">
        <label className="field">التاريخ<input className="input" type="date" {...f('date')} /></label>
        <label className="field">الساعة<input className="input" type="time" {...f('time')} /></label>
      </div>
      <label className="field">المكان<input className="input" maxLength={120} placeholder="قاعة النيل" {...f('venue')} /></label>
      <label className="field">العنوان<input className="input" maxLength={160} placeholder="كورنيش المعادي، القاهرة" {...f('address')} /></label>
      <label className="field">لينك الخريطة (اختياري)<input className="input" dir="ltr" maxLength={400} placeholder="https://maps.app.goo.gl/…" {...f('map')} /></label>
    </fieldset>
  );
}

/* old plan struck out, new plan under it */
export function Moves({ d, g, lang }) {
  return movesOf(d, g).map((m, i) => (
    <div className="nw-m" key={i}>
      {m.label && <b className="nw-m__l notr">{m.label}</b>}
      {(m.day || m.hour || m.set) && <p><Icon n="cal" size={16} /><span>{(m.day || m.hour) && m.was.date && <s>{dateOf(m.was, lang)}</s>}<b>{dateOf(m.now, lang)}</b></span></p>}
      {m.place && <p className="notr"><Icon n="pin" size={16} /><span>{placeOf(m.was, lang) && <s>{placeOf(m.was, lang)}</s>}<b>{placeOf(m.now, lang)}</b></span></p>}
    </div>
  ));
}

const KINDS = [
  ['moved', 'ميعاد أو مكان جديد', 'نعدّل الدعوة، ونقول لضيوفك إيه اللي اتغيّر.'],
  ['wait', 'اتأجلت، ولسه هنحدد', 'الدعوة هتقول إن الميعاد اتأجل، وتأكيد الحضور بيقف لحد ما تحدد ميعاد.'],
  ['off', 'اتلغت', 'الدعوة هتتحول لرسالة اعتذار هادية، من غير موسيقى ولا تأكيد حضور. تقدر ترجّعها في أي وقت.']
];

/* the form, inside a modal. onDone(what the server kept) updates the page */
export function NewsForm({ inv, onDone, show }) {
  const cur = newsOf(inv);
  const held = !!cur && cur.k !== 'moved';
  const [k, setK] = useState('moved');
  const [a, setA] = useState(() => pick(inv));
  const [b, setB] = useState(() => pick2(inv));
  const [note, setNote] = useState((cur && cur.note) || '');
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState('');
  const moved = !same(a, pick(inv)) || (b && !same(b, pick2(inv)));
  // a postponed event may well be back on its old date; otherwise something has to move (or the words of a standing notice)
  const ready = k !== 'moved' ? !cur || cur.k !== k || note.trim() !== (cur.note || '') : held || moved || (cur && note.trim() !== (cur.note || ''));
  const save = async () => {
    if (k === 'moved' && !a.date) { setErr('اكتب التاريخ الجديد.'); return; }
    setBusy(true); setErr('');
    const to = k === 'moved' ? { ...a, ...(b ? { split: b } : null) } : undefined;
    try {
      if (inv.demo) {
        const was = { ...pick(inv), ...(inv.split ? { split: pick(inv.split) } : null) };
        onDone({ news: { k, at: Date.now(), n: 1, note: note.trim(), was: held ? cur.was : was, ...(k === 'moved' && held ? { from: cur.k } : null) }, prev: null, data: to ? { ...a, ...(b ? { split: { ...inv.split, ...b } } : null) } : {} });
      } else onDone(await api('news', { body: { id: inv.sid, key: inv.key, k, note: note.trim(), to } }));
    } catch (e) { setErr(e && e.message === 'same' ? 'الميعاد والمكان زي ما هما. غيّر حاجة الأول.' : errText(e)); setBusy(false); }
  };
  return (
    <div className="nw">
      <h3>حصل تغيير في المناسبة؟</h3>
      <div className="nw-k" role="radiogroup" aria-label="إيه اللي حصل؟">
        {KINDS.map(([id, t1, t2]) => <button key={id} type="button" role="radio" aria-checked={k === id} className={'nw-k__i' + (k === id ? ' on' : '')} onClick={() => { setK(id); setErr(''); }}><b>{t1}</b><small>{t2}</small></button>)}
      </div>
      {k === 'moved' && <Fields v={a} set={setA} label={b ? inv.split.l1 || 'الحفلة الأولى' : ''} />}
      {k === 'moved' && b && <Fields v={b} set={setB} label={inv.split.l2 || 'الحفلة التانية'} />}
      <label className="field">كلمة لضيوفك (اختياري)<textarea className="textarea" rows="2" maxLength={240} value={note} placeholder={k === 'off' ? 'مثلًا: ظروف عائلية، وهنفرح سوا في وقت تاني إن شاء الله.' : 'مثلًا: القاعة غيّرت ميعادنا، ومعلش على اللخبطة.'} onChange={(e) => setNote(e.target.value)} /></label>
      {err && <p className="cr-err" role="alert">{err}</p>}
      <button type="button" className="btn btn--gold btn--block" disabled={busy || !ready} onClick={save}>{busy ? 'بيتحفظ…' : k === 'moved' ? 'احفظ، وجهّز رسالة الضيوف' : k === 'wait' ? 'أجّلها، وجهّز رسالة الضيوف' : 'الغيها، وجهّز رسالة الاعتذار'}</button>
      <p className="dim nw__s">مفيش رسايل بتتبعت لوحدها. بعد الحفظ بتبعت لكل ضيف على واتساب برسالة باسمه.</p>
    </div>
  );
}

const PANEL = {
  moved: ['بلّغ ضيوفك بالتغيير', 'رسالة باسم كل ضيف فيها القديم والجديد، ولينك يأكّد منه تاني. والدعوة نفسها بقى فيها التغيير.', 'ابعت التغيير'],
  set: ['بلّغ ضيوفك بالميعاد', 'رسالة باسم كل ضيف فيها الميعاد، ولينك يأكّد منه حضوره. والدعوة رجعت فيها العدّاد وتأكيد الحضور.', 'ابعت الميعاد'],
  wait: ['بلّغ ضيوفك بالتأجيل', 'رسالة باسم كل ضيف إن الميعاد اتأجل. الدعوة دلوقتي بتقول كده لأي حد يفتحها.', 'ابعت التأجيل'],
  off: ['بلّغ ضيوفك بالإلغاء', 'رسالة اعتذار باسم كل ضيف. الدعوة دلوقتي بتقول إن المناسبة اتلغت.', 'ابعت الاعتذار']
};

/* the notice that's up, who has been told, and who has confirmed the new plan */
export function NewsPanel({ inv, gs, msgFor, tpl, setTpl, onQueue, onEdit, onClear, dir }) {
  const n = newsOf(inv);
  const know = gs.filter(knowsOf);
  const said = gs.filter((g) => ['yes', 'maybe'].includes(g.status));
  const old = gs.filter((g) => g.stale);
  const asked = old.filter((g) => toldOf(g, n));
  const [pickW, setWho] = useState('');
  const who = pickW || (know.length ? 'know' : 'all');
  const [edit, setEdit] = useState(false);
  const pool = who === 'know' ? know : who === 'said' ? said : who === 'old' ? asked : gs;
  const left = who === 'old' ? pool : pool.filter((g) => !toldOf(g, n));
  const done = pool.length - left.length;
  const [h, p, b] = PANEL[n.k === 'moved' && n.from ? 'set' : n.k];
  const again = said.length - old.length;
  const first = pool[0] || gs[0];
  return (
    <div className={'panel db-thx nw-p nw-p--' + n.k} id="news">
      <div className="nw-p__h">
        <h3><Icon n={n.k === 'off' ? 'bell' : 'cal'} size={18} /> {h}</h3>
        <button type="button" className="xs-link" onClick={onEdit}>{n.k === 'wait' ? 'حدد الميعاد الجديد' : n.k === 'off' ? 'رجّعها أو حدد ميعاد' : 'غيّر تاني'}</button>
      </div>
      <p className="dim nw-p__d">{p}</p>
      {n.k === 'moved' ? <Moves d={inv} lang={LANG} /> : n.was && n.was.date && <p className="nw-p__was">{newsHead(inv, null, LANG)} · <s>{fmtDate(n.was.date, LANG)}</s></p>}
      {n.note && <p className="nw-p__note notr">«{n.note}»</p>}
      <div className="chips" role="group" aria-label="مين يوصله الخبر">
        {[['know', 'اللي وصلتهم الدعوة', know.length], ['said', 'أكدوا ويمكن', said.length], ...(asked.length ? [['old', 'لسه مأكدوش تاني', asked.length]] : []), ['all', 'كل المعزومين', gs.length]].map(([id, l, c]) => <button key={id} type="button" className="chip" aria-pressed={who === id} onClick={() => setWho(id)}>{l} ({arNum(c)})</button>)}
      </div>
      {pool.length > 0 && done > 0 && <p className="dim db-thx__n">{left.length ? `اتبلّغ ${arNum(done)} من ${arNum(pool.length)}` : 'كلهم اتبلّغوا 🤍'}</p>}
      {!pool.length && <p className="dim db-thx__n">مفيش ضيوف هنا لسه.</p>}
      {n.k === 'moved' && said.length > 0 && <p className="dim db-thx__n">{again ? `أكدوا بعد التغيير ${arNum(again)} من ${arNum(said.length)}` : 'محدش أكد بعد التغيير لسه. الردود القديمة محسوبة لحد ما يغيّروها.'}</p>}
      <div className="chips" style={{ marginTop: 12 }}>
        <button type="button" className="btn btn--gold btn--sm" disabled={!left.length} onClick={() => onQueue(left)}><Icon n="send" size={16} />{who === 'old' ? 'فكّرهم يأكدوا' : b} ({arNum(left.length)})</button>
        <button type="button" className="btn btn--ghost btn--sm" onClick={() => setEdit(!edit)} aria-expanded={edit}><Icon n="edit" size={16} />نص الرسالة</button>
        <button type="button" className="btn btn--ghost btn--sm" onClick={onClear}>{n.k === 'moved' ? 'شيل الإعلان من الدعوة' : 'رجّع الدعوة زي ما كانت'}</button>
      </div>
      {edit && (
        <div style={{ marginTop: 12 }}>
          <label className="field">نص الرسالة<textarea className="textarea" rows="7" value={tpl} onChange={(e) => setTpl(e.target.value)} /></label>
          <p className="dim" style={{ fontSize: 13, margin: '8px 0 0' }}>{n.k === 'moved' ? <>{'{changes}'} اللي اتغيّر، {'{cta}'} طلب التأكيد حسب رد الضيف، </> : null}{'{note}'} كلمتك لضيوفك، {'{name}'} اسم الضيف، {'{link}'} لينكه الشخصي.</p>
          {first && <><p className="dim" style={{ fontSize: 13, margin: '12px 0 6px' }}>كده هتوصل لـ{first.name}:</p><pre className="db-eve__pv notr" dir={dir}>{msgFor(first)}</pre></>}
        </div>
      )}
    </div>
  );
}

/* the date or place was edited from the create page and nobody has been told */
export function NewsNudge({ prev, inv, onTell, onSkip }) {
  const d = { ...inv, news: { k: 'moved', at: 1, was: prev.was } };
  return (
    <div className="xs-line xs-line--tip nw-n" id="news">
      <Icon n="bell" size={16} />
      <span><b>غيّرت الميعاد أو المكان، وضيوفك لسه مايعرفوش.</b><Moves d={d} lang={LANG} /></span>
      <span className="ha-nudge__acts">
        <button type="button" className="btn btn--gold btn--sm" onClick={onTell}>بلّغهم</button>
        <button type="button" className="xs-link" onClick={onSkip}>مش محتاج</button>
      </span>
    </div>
  );
}
