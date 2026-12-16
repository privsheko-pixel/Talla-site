/* What guests answered to the hosts' own questions: how many people per choice, who they are, and who still has to answer. */
import React, { useState } from 'react';
import { Icon, copyText } from './components.jsx';
import { arNum } from './designs.js';
import { EN, t } from './i18n.js';
import { asksOf, answerOf, unanswered, tally } from './asks.js';

export const peopleN = (n) => (EN ? `${n} ${n === 1 ? 'person' : 'people'}` : n === 1 ? 'فرد واحد' : n === 2 ? 'فردين' : `${arNum(n)} ${n % 100 >= 3 && n % 100 <= 10 ? 'أفراد' : 'فرد'}`);
// the questions guests see right now: the server's copy when it's here, this device's otherwise
export const asksFor = (inv, host) => asksOf((host && host.data) || inv);

// every reply, from the guest list and from the public link
function repliesOf(gs, host) {
  if (!host) return gs.map((g) => ({ name: g.name, s: g.status, c: g.count, a: g.ans || {} }));
  const names = new Map(gs.map((g) => [g.id, g.name]));
  return Object.entries(host.rsvps || {}).map(([k, r]) => ({ name: names.get(k) || r.n || t('ضيف', 'A guest'), s: r.s, c: r.c, a: r.a || {} }));
}
const nameOf = (r) => r.name + (r.s === 'maybe' ? t(' (يمكن)', ' (maybe)') : r.c > 1 ? ` ×${EN ? r.c : arNum(r.c)}` : '');
const countOf = (row) => {
  const maybe = row.who.filter((r) => r.s === 'maybe').length;
  return [row.people ? peopleN(row.people) : '', maybe ? t(`يمكن ${arNum(maybe)}`, `maybe ${maybe}`) : ''].filter(Boolean).join(' · ') || t('محدش', 'No one');
};
const listText = (a, row) => `${a.q} ${row.o} (${countOf(row)})\n${row.who.map(nameOf).join('\n')}`;
const allText = (asks, replies) => asks.map((a) => {
  const x = tally(a, replies);
  return a.o.length ? `${a.q}\n${x.rows.filter((r) => r.n).map((r) => `- ${r.o}: ${countOf(r)}\n  ${r.who.map(nameOf).join(t('، ', ', '))}`).join('\n')}` : `${a.q}\n${x.written.map((w) => `- ${w.name}: ${w.text}`).join('\n')}`;
}).join('\n\n');

/* one guest's answers, under their name */
export function AnswerLines({ asks, ans }) {
  const said = asks.filter((a) => answerOf(a, ans));
  return said.length ? <small className="db-ans notr">{said.map((a) => <span key={a.id}>{a.q} <b>{answerOf(a, ans)}</b></span>)}</small> : null;
}

function Choice({ a, row, max, open, onOpen, show }) {
  return (
    <li>
      <button type="button" className="db-askbar" aria-expanded={open} disabled={!row.n} onClick={onOpen}>
        <span className="notr">{row.o}</span>
        <i aria-hidden="true"><em style={{ width: (row.people / max) * 100 + '%' }} /></i>
        <b className="notr">{countOf(row)}</b>
      </button>
      {open && (
        <div className="db-askwho">
          <ul className="notr">{row.who.map((r, i) => <li key={i}>{nameOf(r)}</li>)}</ul>
          <button type="button" className="btn btn--ghost btn--sm" onClick={async () => { await copyText(listText(a, row)); show('اتنسخت الأسامي'); }}><Icon n="copy" size={14} />انسخ الأسامي</button>
        </div>
      )}
    </li>
  );
}

export function AnswersBoard({ inv, gs, host, over, show, left, onAsk, children }) {
  const asks = asksFor(inv, host);
  const [open, setOpen] = useState('');
  const [all, setAll] = useState({});
  if (!asks.length) {
    if (over || inv.demo) return null;
    return (
      <div className="xs-line xs-line--tip db-asktip">
        <Icon n="ask" size={18} />
        <span>عايز تعرف مين محتاج أوتوبيس، أو هياكلوا إيه؟ ضيف سؤال، والضيوف يجاوبوا عليه وهما بيأكدوا حضورهم.</span>
        <a className="xs-link" href={'/create?id=' + inv.id + '&step=3#asks'}>ضيف سؤال</a>
      </div>
    );
  }
  const replies = repliesOf(gs, host);
  const any = asks.some((a) => replies.some((r) => r.s !== 'no' && answerOf(a, r.a)));
  return (
    <div className="panel db-asks">
      <h3><Icon n="ask" size={20} />إجابات ضيوفكم</h3>
      {asks.map((a) => {
        const x = tally(a, replies);
        const max = Math.max(1, ...x.rows.map((r) => r.people));
        const shown = all[a.id] ? x.written : x.written.slice(0, 6);
        return (
          <section key={a.id} className="db-askq">
            <h4 className="notr">{a.q}</h4>
            {a.o.length > 0
              ? <ul className="db-askbars">{x.rows.map((r) => <Choice key={r.o} a={a} row={r} max={max} open={open === a.id + r.o} onOpen={() => setOpen(open === a.id + r.o ? '' : a.id + r.o)} show={show} />)}</ul>
              : <ul className="db-askw">{shown.map((w, i) => <li key={i} className="notr"><b>{w.name}</b><span>{w.text}</span></li>)}{!x.written.length && <li className="dim">لسه مفيش إجابات.</li>}</ul>}
            {x.written.length > shown.length && <button type="button" className="xs-link" onClick={() => setAll({ ...all, [a.id]: true })}>{t(`شوف الإجابات كلها (${arNum(x.written.length)})`, `See all the answers (${x.written.length})`)}</button>}
          </section>
        );
      })}
      {!over && left.length > 0 && <p className="dim db-asks__left">{left.length === 1 ? t('ضيف واحد من اللي أكدوا أو قالوا يمكن لسه مجاوبش.', 'One guest who said yes or maybe hasn\'t answered yet.') : t(`${arNum(left.length)} من اللي أكدوا أو قالوا يمكن لسه مجاوبوش.`, `${left.length} guests who said yes or maybe haven't answered yet.`)}</p>}
      <div className="chips">
        {!over && left.length > 0 && <button type="button" className="btn btn--gold btn--sm" onClick={() => onAsk(left.some((g) => !g.askAt) ? left.filter((g) => !g.askAt) : left)}><Icon n="send" size={16} />{left.some((g) => !g.askAt) ? t(`اسألهم على واتساب (${arNum(left.filter((g) => !g.askAt).length)})`, `Ask them on WhatsApp (${left.filter((g) => !g.askAt).length})`) : t(`اسألهم تاني (${arNum(left.length)})`, `Ask them again (${left.length})`)}</button>}
        {any && <button type="button" className="btn btn--ghost btn--sm" onClick={async () => { await copyText(allText(asks, replies)); show('اتنسخت الإجابات'); }}><Icon n="copy" size={16} />انسخ الإجابات كلها</button>}
        {!over && !inv.demo && <a className="btn btn--ghost btn--sm" href={'/create?id=' + inv.id + '&step=3#asks'}><Icon n="edit" size={16} />عدّل الأسئلة</a>}
      </div>
      {children}
    </div>
  );
}

/* the same answers laid out for the printed report, with every name */
export function AnswersReport({ inv, gs, host }) {
  const asks = asksFor(inv, host);
  const replies = repliesOf(gs, host);
  const full = asks.map((a) => [a, tally(a, replies)]).filter(([, x]) => x.written.length || x.rows.some((r) => r.n));
  if (!full.length) return null;
  return (
    <div className="db-two">
      {full.map(([a, x]) => (
        <div className="panel" key={a.id}>
          <h3 className="notr" style={{ marginTop: 0, fontSize: 18 }}>{a.q}</h3>
          <ul className="db-list notr">
            {x.rows.filter((r) => r.n).map((r) => <li key={r.o}><span><b>{r.o}: {countOf(r)}</b><small>{r.who.map(nameOf).join(t('، ', ', '))}</small></span></li>)}
            {x.written.map((w, i) => <li key={i}><span><b>{w.name}</b><small>{w.text}</small></span></li>)}
          </ul>
        </div>
      ))}
    </div>
  );
}

export const stillToAnswer = (asks, gs) => (asks.length ? gs.filter((g) => ['yes', 'maybe'].includes(g.status) && unanswered(asks, g.status, g.ans).length) : []);
