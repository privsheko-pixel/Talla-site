/* «مناسبة تانية؟» in «دعواتي»: a new draft for another occasion, made from an invitation the hosts already have, so a
   couple who did their katb here starts the wedding (or the henna) in a minute: the same names when it's the same
   people, the guest list without its replies, and the details that don't change between the two days. Nothing is sent
   anywhere: the draft is saved on this device, and the create page takes it from there (design, date, payment). */
import React, { useMemo, useState } from 'react';
import { Invitation, Icon } from './components.jsx';
import { OCCASIONS, occById, designById, designsFor, styleOf, musicForDesign, arNum, eventOver, HIDDEN } from './designs.js';
import { blankInvite, listInvites, newId } from './store.js';
import { EN } from './i18n.js';
import { cleanColors } from './partycolors.js';

const COUPLE = ['engage', 'katb', 'henna', 'wedding'];   // n1 is the bride (the henna is her night), n2 the groom
const PERSON = ['sebou', 'bday', 'grad'];                  // n1 is one person: the baby, the birthday, the graduate
// what usually comes next on the way to the wedding; the henna is the night before the wedding
export const NEXT = { engage: 'katb', katb: 'wedding', henna: 'wedding', wedding: 'henna' };

// the names carry over only when they're the same people in the new occasion
export function namesFor(inv, occ) {
  const from = inv.occ;
  const two = occById(occ).two;
  if (COUPLE.includes(from) && COUPLE.includes(occ)) return { n1: inv.n1 || '', n2: two ? inv.n2 || '' : '', hideBride: two && !!inv.hideBride, same: true };
  if (PERSON.includes(from) && PERSON.includes(occ)) return { n1: inv.n1 || '', n2: '', hideBride: false, same: true };
  if (from === occ) return { n1: inv.n1 || '', n2: inv.n2 || '', hideBride: !!inv.hideBride, same: true };
  return { n1: '', n2: '', hideBride: false, same: false };
}

// the design stays when it's made for the new occasion too, otherwise the first one in the same style
function designFor(inv, occ) {
  const d = designById(inv.design);
  if (d.occ.includes(occ) && !HIDDEN.has(d.id)) return d;
  return designsFor(occ, styleOf(d))[0] || designsFor(occ)[0] || d;
}

const filled = (v) => (Array.isArray(v) ? v.some((x) => x && Object.values(x).some((y) => String(y || '').trim())) : !!String(v || '').trim());
// what each choice would bring along, as short labels, only for what this invitation has
function detailTags(inv, same) {
  return [['hosts', 'بدعوة من'], ['contact', 'رقم الاستفسار'], ['message', 'كلمة لضيوفكم'], ['faq', 'أسئلة المساعد'], ['asks', 'أسئلة تأكيد الحضور'], ['cash', 'الهدية النقدي'], ...(same ? [['story', 'حكايتكم']] : [])].filter(([k]) => filled(inv[k]));
}
function placeTags(inv) {
  return [['venue', 'المكان'], ['address', 'العنوان'], ['map', 'لينك الخريطة'], ['dress', 'الدريس كود'], ['colors', 'ألوان الحفلة'], ['split', 'الحفلتين (رجال ونساء)'], ['stay', 'أماكن الإقامة'], ['ride', 'المواصلات']]
    .filter(([k]) => (k === 'split' ? !!inv.split : k === 'colors' ? !!cleanColors(inv.colors) : filled(inv[k])));
}

// the new draft; only what's asked for comes along, and nothing that belongs to the first invitation's own day
export function copyFor(inv, occ, { guests = true, details = true, place = false } = {}) {
  const b = blankInvite(occ);
  const d = designFor(inv, occ);
  const nm = namesFor(inv, occ);
  const keepDesign = d.id === inv.design;
  const x = {
    ...b,
    n1: nm.n1, n2: nm.n2, hideBride: nm.hideBride,
    design: d.id, opener: keepDesign ? inv.opener || d.opener : d.opener, still: !!inv.still, font: inv.font || '',
    // an uploaded song belongs to the first invitation; a picked one stays only for the same occasion and design
    music: inv.occ === occ && keepDesign && inv.music && inv.music !== 'custom' ? inv.music : musicForDesign(d, occ),
    lang: inv.lang || b.lang, hijri: inv.hijri !== false, album: inv.album !== false,
    from: inv.id
  };
  if (details) {
    for (const [k] of detailTags(inv, nm.same)) x[k] = JSON.parse(JSON.stringify(inv[k]));
  }
  const split = place && inv.split ? { ...inv.split, date: x.date, time: x.time } : null;
  if (place) {
    // «جايين من بعيد؟» comes too: the same hotels (without rows left empty) and the same way there; and the party's
    // colours with the dress code
    for (const [k] of placeTags(inv)) {
      if (k === 'stay') x.stay = inv.stay.filter((s) => filled([s])).map((s) => ({ ...s }));
      else if (k === 'colors') x.colors = cleanColors(inv.colors);
      else if (k !== 'split') x[k] = inv[k];
    }
    if (split) x.split = split;
  }
  if (guests) {
    x.guests = (inv.guests || []).filter((g) => g && g.name).map((g) => ({
      id: newId(6), name: g.name, phone: g.phone || '', group: g.group || '', table: '', max: g.max || 0, status: 'pending', count: 0,
      ...(split && g.party ? { party: g.party } : null)
    }));
  }
  return x;
}

export function NextForm({ inv, occ0, onMake }) {
  const [occ, setOcc] = useState(occ0 || NEXT[inv.occ] || inv.occ);
  const n = (inv.guests || []).filter((g) => g && g.name).length;
  const [guests, setGuests] = useState(n > 0);
  const [details, setDetails] = useState(true);
  const [place, setPlace] = useState(false);
  const o = occById(occ);
  const nm = namesFor(inv, occ);
  const dTags = detailTags(inv, nm.same);
  const pTags = placeTags(inv);
  const d = useMemo(() => designFor(inv, occ), [inv.design, occ]);
  // the names as they'll be on the card: a groom alone when the bride's name is hidden
  const names = (o.two ? (nm.hideBride ? [nm.n2] : [nm.n1, nm.n2]) : [nm.n1]).filter((s) => s.trim());
  const half = o.two && !nm.hideBride && names.length === 1;
  const sep = EN ? ', ' : '، ';
  return (
    <div className="nx">
      <h3 className="nx-h">دعوة لمناسبة تانية</h3>
      <p className="dim nx-lead">بنعمل مسودة جديدة فيها اللي تختاروه من الدعوة دي، وتكمّلوها وتدفعوها لوحدها. الدعوة دي مش هتتغيّر.</p>
      <p className="cr-label">المناسبة الجديدة</p>
      <div className="chips nx-occ" role="group" aria-label="المناسبة الجديدة">
        {OCCASIONS.map((x) => <button key={x.id} type="button" className="chip chip--sm" aria-pressed={occ === x.id} onClick={() => setOcc(x.id)}>{x.ar}</button>)}
      </div>
      <div className="nx-sum">
        <span className="nx-card"><Invitation design={d} occ={occ} n1={nm.n1} n2={nm.n2} hideBride={nm.hideBride} lang={inv.lang === 'en' ? 'en' : 'ar'} date="" time="" small still /></span>
        <div className="nx-what">
          {names.length > 0
            ? <p className="nx-names"><span>{names.length > 1 ? 'الأسامي:' : 'الاسم:'}</span> <b>{names.join(EN ? ' & ' : ' و')}</b>{half && <small className="dim">والاسم التاني هتكتبوه في أول خطوة.</small>}</p>
            : <p className="nx-names dim">{o.two ? 'الأسامي هتكتبوها في أول خطوة.' : 'الاسم هتكتبوه في أول خطوة.'}</p>}
          <p className="nx-design"><span className="dim">التصميم:</span> <b>{EN ? d.en : d.ar}</b> <small className="dim">{d.id === inv.design ? 'نفس تصميمكم' : 'تقدروا تغيّروه'}</small></p>
        </div>
      </div>
      <p className="cr-label">تنقلوا معاها</p>
      <label className={'cr-check nx-opt' + (n ? '' : ' is-off')}>
        <input type="checkbox" checked={guests && n > 0} disabled={!n} onChange={(e) => setGuests(e.target.checked)} />
        <span><b>{`الضيوف (${arNum(n)})`}</b><small className="dim">{n ? 'الأسامي والأرقام والمجموعات وعدد الأفراد. الردود والترابيزات بتبدأ من جديد.' : 'لسه مفيش ضيوف في الدعوة دي.'}</small></span>
      </label>
      {dTags.length > 0 && (
        <label className="cr-check nx-opt">
          <input type="checkbox" checked={details} onChange={(e) => setDetails(e.target.checked)} />
          <span><b>نفس التفاصيل</b><small className="nx-tags">{dTags.map(([k, l], i) => <React.Fragment key={k}>{i > 0 && <i aria-hidden="true">{sep}</i>}<em>{l}</em></React.Fragment>)}</small></span>
        </label>
      )}
      {pTags.length > 0 && (
        <label className="cr-check nx-opt">
          <input type="checkbox" checked={place} onChange={(e) => setPlace(e.target.checked)} />
          <span><b>نفس المكان</b><small className="dim">لو المناسبة الجديدة في نفس المكان.</small><small className="nx-tags">{pTags.map(([k, l], i) => <React.Fragment key={k}>{i > 0 && <i aria-hidden="true">{sep}</i>}<em>{l}</em></React.Fragment>)}</small></span>
        </label>
      )}
      <p className="dim nx-note">الميعاد والبرنامج وقايمة الهدايا والصور بيتعملوا من جديد للدعوة الجديدة.</p>
      <button type="button" className="btn btn--gold nx-go" onClick={() => onMake(copyFor(inv, occ, { guests: guests && n > 0, details, place }))}><Icon n="plus" size={18} />اعملوا المسودة وكمّلوا</button>
    </div>
  );
}

const NUDGE = {
  katb: ['جاي بعدها كتب الكتاب؟ اعملوا دعوته من دي، بنفس الأسامي والضيوف.', 'دعوة كتب الكتاب'],
  wedding: ['جاي بعدها الفرح؟ اعملوا دعوته من دي، بنفس الأسامي والضيوف.', 'دعوة الفرح'],
  henna: ['عاملين حنّة قبل الفرح؟ اعملوا دعوتها من دي، بنفس الاسم والضيوف.', 'دعوة الحنّة']
};
// on a live invitation on the way to the wedding, until the next one has been made on this device
export function NextNudge({ inv, onOpen }) {
  const nx = NEXT[inv.occ];
  if (!nx || inv.demo || inv.status !== 'live' || (nx === 'henna' && eventOver(inv))) return null;
  const who = (inv.n1 || '').trim();
  if (listInvites().some((x) => x.id !== inv.id && x.occ === nx && (x.from === inv.id || (who && (x.n1 || '').trim() === who)))) return null;
  const [txt, btn] = NUDGE[nx];
  return <p className="nx-nudge"><Icon n="plus" size={18} /><span><span>{txt}</span> <button type="button" className="xs-link" onClick={() => onOpen(nx)}>{btn}</button></span></p>;
}
