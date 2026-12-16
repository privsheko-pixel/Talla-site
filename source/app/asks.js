// Questions the hosts put to their guests inside the RSVP form: do you need the bus, what will you eat, any children?
// inv.asks = [{ id, q, o }]: o is the list of choices, and an empty list means the guest writes the answer.
// A guest's answers travel with the reply as { [question id]: answer }, and the server keeps only real choices.
export const ASK_MAX = 4;
export const OPT_MAX = 6;
export const YES_NO = { eg: ['أيوه', 'لأ'], gulf: ['نعم', 'لا'], en: ['Yes', 'No'] };

// ready-made questions in the invitation's own wording: [question, choices]
export const ASK_IDEAS = {
  eg: [
    ['محتاجين أوتوبيس للقاعة؟', ['أيوه', 'لأ، هنيجي لوحدنا']],
    ['تحبوا تاكلوا إيه؟', ['لحمة', 'فراخ', 'نباتي']],
    ['معاكم أطفال؟', ['أيوه', 'لأ']],
    ['هتباتوا معانا؟', ['أيوه', 'لأ']],
    ['فيه حساسية من أكل معيّن؟', []],
    ['نفسكم تسمعوا أغنية إيه؟', []]
  ],
  gulf: [
    ['تحتاجون مواصلات للقاعة؟', ['نعم', 'لا، بنجي بسيارتنا']],
    ['أي طبق تفضلون للعشاء؟', ['لحم', 'دجاج', 'نباتي']],
    ['بيكون معكم أطفال؟', ['نعم', 'لا']],
    ['تحتاجون غرفة في الفندق؟', ['نعم', 'لا']],
    ['عندكم حساسية من أكل معيّن؟', []],
    ['أي أغنية تحبون تسمعونها؟', []]
  ],
  en: [
    ['Do you need a seat on the bus?', ['Yes', 'No, we\'ll drive']],
    ['What would you like for dinner?', ['Meat', 'Chicken', 'Vegetarian']],
    ['Are you bringing children?', ['Yes', 'No']],
    ['Will you stay the night?', ['Yes', 'No']],
    ['Any food allergies?', []],
    ['Which song gets you dancing?', []]
  ]
};

const tidy = (v, max) => String(v == null ? '' : v).replace(/\s+/g, ' ').trim().slice(0, max);
// finished questions only: something to ask, and no empty or repeated choices
export function cleanAsks(list) {
  const out = [];
  for (const a of Array.isArray(list) ? list : []) {
    const q = tidy(a && a.q, 120);
    if (!q || out.length >= ASK_MAX) continue;
    out.push({ id: String(a.id), q, o: [...new Set((a.o || []).map((x) => tidy(x, 60)).filter(Boolean))].slice(0, OPT_MAX) });
  }
  return out;
}
export const asksOf = (d) => cleanAsks(d && d.asks);
export const answerOf = (a, ans) => String((ans && ans[a.id]) || '').trim();
// the questions this reply still has to answer; someone who can't come isn't asked. On the guest's own page a choice
// that has since been reworded counts as unanswered (strict); the hosts still see it as an answer.
export const unanswered = (asks, status, ans, strict) => (status === 'no' ? [] : asks.filter((a) => !answerOf(a, ans) || (strict && a.o.length > 0 && !a.o.includes(answerOf(a, ans)))));

/* What guests said to one question. replies: [{ name, s, c, a }].
   rows: one per choice (and one per older wording still found in replies), with how many replied and how many people that is;
   written: the answers to a written question. Only people who said yes are counted as people. */
export function tally(ask, replies) {
  const said = replies.filter((r) => r.s !== 'no' && answerOf(ask, r.a));
  const people = (l) => l.reduce((n, r) => n + (r.s === 'yes' ? Math.max(1, r.c || 1) : 0), 0);
  if (!ask.o.length) return { rows: [], written: said.map((r) => ({ name: r.name, s: r.s, c: r.c, text: answerOf(ask, r.a) })), people: people(said) };
  const old = [...new Set(said.map((r) => answerOf(ask, r.a)))].filter((x) => !ask.o.includes(x));
  const rows = [...ask.o, ...old].map((o) => { const who = said.filter((r) => answerOf(ask, r.a) === o); return { o, old: old.includes(o), who, n: who.length, people: people(who) }; });
  return { rows, written: [], people: people(said) };
}
