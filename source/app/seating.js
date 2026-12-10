// Seating plan for «دعواتي»: which table each guest sits at, how many chairs each table needs, and a
// quick auto-arrange that keeps each group (the bride's family, the friends…) together where it fits.
// Tables are the guests' own `table` values plus empty ones the host added; settings live in inv.seating.

export const PER = 10;
export const MAX_PER = 30;

// chairs a guest takes: what they confirmed, or for someone who hasn't replied the seats they're allowed (at least one)
export const seatsOf = (g) => (g.status === 'no' ? 0 : g.status === 'yes' ? Math.max(1, g.count || 1) : Math.max(1, g.max || 1));
export const isNum = (t) => /^\d+$/.test(String(t));
export function sortTables(a, b) {
  const na = isNum(a);
  const nb = isNum(b);
  if (na && nb) return Number(a) - Number(b);
  if (na !== nb) return na ? -1 : 1;
  return String(a).localeCompare(String(b), 'ar');
}

export function seatCfg(inv) {
  const s = (inv && inv.seating) || {};
  return { per: Math.min(MAX_PER, Math.max(1, parseInt(s.per, 10) || PER)), cap: s.cap || {}, extra: s.extra || [], at: s.at || 0 };
}
export const capOf = (cfg, t) => Math.max(1, parseInt(cfg.cap[t], 10) || cfg.per);

// every table: the labels guests are sitting at plus empty tables the host added, 1, 2, 3… then named ones
export function tableList(guests, cfg) {
  const s = new Set((cfg.extra || []).filter(Boolean).map(String));
  guests.forEach((g) => { if (g.table) s.add(String(g.table)); });
  return [...s].sort(sortTables);
}
export function nextLabel(tables) {
  const nums = tables.filter(isNum).map(Number);
  return String((nums.length ? Math.max(...nums) : 0) + 1);
}

// chairs in use at a table, and how many of them are confirmed
export function usage(guests, t) {
  let seats = 0;
  let yes = 0;
  guests.forEach((g) => {
    if (String(g.table || '') !== t) return;
    seats += seatsOf(g);
    if (g.status === 'yes') yes += seatsOf(g);
  });
  return { seats, yes };
}

/* Seat everyone without a table (only those who confirmed, or everyone who hasn't declined).
   A group that fits on one table goes to the table that already has some of them, otherwise the
   tightest table with room, otherwise a new one. A group bigger than a table gets tables of its own
   (after any that already have some of them). Guests with no group fill the gaps.
   Returns { out: {guestId: table}, added: [new table labels] }. */
export function autoSeat(guests, cfg, onlyYes) {
  const all = tableList(guests, cfg);
  const used = {};
  all.forEach((t) => { used[t] = 0; });
  guests.forEach((g) => { if (g.table) used[g.table] = (used[g.table] || 0) + seatsOf(g); });
  const free = (t) => capOf(cfg, t) - used[t];
  const out = {};
  const added = [];
  const groupOf = (g) => (g.group || '').trim();
  const has = (t, k) => (k && guests.some((g) => (String(g.table || '') === t || out[g.id] === t) && groupOf(g) === k) ? 1 : 0);
  const fresh = () => { const l = nextLabel(all); all.push(l); used[l] = 0; added.push(l); return l; };
  const put = (g, t) => { out[g.id] = t; used[t] += seatsOf(g); };
  const todo = guests.filter((g) => !g.table && g.status !== 'no' && (!onlyYes || g.status === 'yes'));
  const groups = new Map();
  todo.forEach((g) => { const k = groupOf(g); if (!groups.has(k)) groups.set(k, []); groups.get(k).push(g); });
  // groups with someone already seated go first so they can join them, then the biggest groups
  const anchored = (k) => (guests.some((g) => g.table && groupOf(g) === k) ? 1 : 0);
  const byNeed = [...groups.entries()]
    .filter(([k]) => k)
    .map(([k, list]) => ({ k, list: list.slice().sort((a, b) => seatsOf(b) - seatsOf(a)), need: list.reduce((n, g) => n + seatsOf(g), 0) }))
    .sort((a, b) => anchored(b.k) - anchored(a.k) || b.need - a.need);
  for (const { k, list, need } of byNeed) {
    if (need <= cfg.per) {
      const home = all.filter((t) => free(t) >= need).sort((a, b) => has(b, k) - has(a, k) || free(a) - free(b))[0] || fresh();
      list.forEach((g) => put(g, home));
      continue;
    }
    // too big for one table: its own tables, joining any table that already has some of them
    const own = all.filter((t) => has(t, k));
    for (const g of list) {
      let t = own.find((x) => free(x) >= seatsOf(g));
      if (!t) { t = all.find((x) => used[x] === 0 && free(x) >= seatsOf(g)) || fresh(); own.push(t); }
      put(g, t);
    }
  }
  const loose = (groups.get('') || []).slice().sort((a, b) => seatsOf(b) - seatsOf(a));
  for (const g of loose) {
    const t = all.filter((x) => free(x) >= seatsOf(g)).sort((a, b) => free(a) - free(b))[0] || fresh();
    put(g, t);
  }
  return { out, added };
}

// "find your table" board: everyone with a table who hasn't declined, A to Z
export function seatBoard(guests, lang = 'ar') {
  return guests
    .filter((g) => g.table && g.status !== 'no')
    .map((g) => ({ id: g.id, name: g.name, table: String(g.table) }))
    .sort((a, b) => a.name.localeCompare(b.name, lang === 'en' ? 'en' : 'ar'));
}
