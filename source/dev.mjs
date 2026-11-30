// Local dev/test server: static site with Vercel-style clean URLs and rewrites,
// the /api/t function, and an in-memory stand-in for the Upstash Redis REST API.
//   node source/dev.mjs [port]
import http from 'http';
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';
import { createRequire } from 'module';

const here = path.dirname(fileURLToPath(import.meta.url));
const root = path.resolve(here, '..');
const port = Number(process.argv[2] || 8790);
process.env.KV_REST_API_URL = `http://127.0.0.1:${port}/__redis`;
process.env.KV_REST_API_TOKEN = 'dev';
process.env.TALLA_DEV = '1'; // lets local tests point order alerts at a 127.0.0.1 stand-in push service
const require = createRequire(import.meta.url);
const handler = require(path.join(root, 'api', 't.js'));
const vercel = JSON.parse(fs.readFileSync(path.join(root, 'vercel.json'), 'utf8'));

// ---------------------------------------------------------------- fake redis
const S = new Map();
const now = () => Date.now();
function get(k) { const e = S.get(k); if (!e) return null; if (e.exp && e.exp < now()) { S.delete(k); return null; } return e; }
function need(k, type, make) { let e = get(k); if (!e) { e = { type, v: make() }; S.set(k, e); } if (e.type !== type) throw new Error('WRONGTYPE'); return e; }
const idx = (i, n) => (i < 0 ? n + i : i);
function run(cmd) {
  const [c0, ...a] = cmd; const c = String(c0).toUpperCase();
  switch (c) {
    case 'PING': return 'PONG';
    case 'GET': { const e = get(a[0]); return e ? e.v : null; }
    case 'EXISTS': return a.filter((k) => get(k)).length;
    case 'SET': {
      const [k, v, ...opt] = a; const o = opt.map((x) => String(x).toUpperCase());
      if (o.includes('NX') && get(k)) return null;
      const e = { type: 'str', v: String(v) };
      const ex = o.indexOf('EX'); if (ex >= 0) e.exp = now() + Number(opt[ex + 1]) * 1000;
      S.set(k, e); return 'OK';
    }
    case 'MGET': return a.map((k) => { const e = get(k); return e && e.type === 'str' ? e.v : null; });
    case 'DEL': { let n = 0; for (const k of a) if (S.delete(k)) n++; return n; }
    case 'EXPIRE': { const e = get(a[0]); if (!e) return 0; e.exp = now() + Number(a[1]) * 1000; return 1; }
    case 'INCR': { const e = get(a[0]) || { type: 'str', v: '0' }; e.v = String(Number(e.v) + 1); S.set(a[0], e); return Number(e.v); }
    case 'HSET': { const e = need(a[0], 'hash', () => new Map()); let n = 0; for (let i = 1; i + 1 < a.length; i += 2) { if (!e.v.has(String(a[i]))) n++; e.v.set(String(a[i]), String(a[i + 1])); } return n; }
    case 'HSETNX': { const e = need(a[0], 'hash', () => new Map()); if (e.v.has(String(a[1]))) return 0; e.v.set(String(a[1]), String(a[2])); return 1; }
    case 'HGET': { const e = get(a[0]); return e && e.v.has(String(a[1])) ? e.v.get(String(a[1])) : null; }
    case 'HEXISTS': { const e = get(a[0]); return e && e.v.has(String(a[1])) ? 1 : 0; }
    case 'HMGET': { const e = get(a[0]); return a.slice(1).map((f) => (e && e.v.has(String(f)) ? e.v.get(String(f)) : null)); }
    case 'HGETALL': { const e = get(a[0]); if (!e) return []; const out = []; for (const [f, v] of e.v) out.push(f, v); return out; }
    case 'HINCRBY': { const e = need(a[0], 'hash', () => new Map()); const v = Number(e.v.get(String(a[1])) || 0) + Number(a[2]); e.v.set(String(a[1]), String(v)); return v; }
    case 'HDEL': { const e = get(a[0]); if (!e) return 0; let n = 0; for (const f of a.slice(1)) if (e.v.delete(String(f))) n++; return n; }
    case 'RPUSH': { const e = need(a[0], 'list', () => []); for (const v of a.slice(1)) e.v.push(String(v)); return e.v.length; }
    case 'LPUSH': { const e = need(a[0], 'list', () => []); for (const v of a.slice(1)) e.v.unshift(String(v)); return e.v.length; }
    case 'LLEN': { const e = get(a[0]); return e ? e.v.length : 0; }
    case 'LRANGE': { const e = get(a[0]); if (!e) return []; const n = e.v.length; return e.v.slice(idx(Number(a[1]), n), idx(Number(a[2]), n) + 1); }
    case 'LREM': { const e = get(a[0]); if (!e) return 0; const before = e.v.length; e.v = e.v.filter((x) => x !== String(a[2])); return before - e.v.length; }
    case 'ZADD': { const e = need(a[0], 'zset', () => new Map()); let n = 0; for (let i = 1; i + 1 < a.length; i += 2) { if (!e.v.has(String(a[i + 1]))) n++; e.v.set(String(a[i + 1]), Number(a[i])); } return n; }
    case 'ZRANGE': {
      const e = get(a[0]); if (!e) return [];
      let arr = [...e.v.entries()].sort((x, y) => x[1] - y[1]).map((x) => x[0]);
      if (a.slice(3).map((x) => String(x).toUpperCase()).includes('REV')) arr.reverse();
      const n = arr.length; return arr.slice(idx(Number(a[1]), n), idx(Number(a[2]), n) + 1);
    }
    case 'HLEN': { const e = get(a[0]); return e ? e.v.size : 0; }
    case 'ZREM': { const e = get(a[0]); if (!e) return 0; let n = 0; for (const m of a.slice(1)) if (e.v.delete(String(m))) n++; return n; }
    case 'PFADD': { const e = need(a[0], 'hll', () => new Set()); const b4 = e.v.size; for (const m of a.slice(1)) e.v.add(String(m)); return e.v.size > b4 ? 1 : 0; }
    case 'PFCOUNT': { const u = new Set(); for (const k of a) { const e = get(k); if (e) for (const m of e.v) u.add(m); } return u.size; }
    default: throw new Error('ERR unknown command ' + c);
  }
}

// ---------------------------------------------------------------- static
const TYPES = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.css': 'text/css', '.svg': 'image/svg+xml', '.jpg': 'image/jpeg', '.png': 'image/png', '.webp': 'image/webp', '.woff': 'font/woff', '.mp3': 'audio/mpeg', '.json': 'application/json', '.xml': 'application/xml', '.txt': 'text/plain', '.webmanifest': 'application/manifest+json' };
function rewrite(p) {
  for (const r of vercel.rewrites || []) {
    const names = [...r.source.matchAll(/:([a-z]+)/g)].map((m) => m[1]);
    const re = new RegExp('^' + r.source.replace(/:[a-z]+/g, '([^/]+)') + '$');
    const m = p.match(re);
    if (m) { let d = r.destination; names.forEach((n, i) => { d = d.replace(':' + n, m[i + 1]); }); return d; }
  }
  return p;
}
function serveStatic(req, res, p) {
  p = rewrite(decodeURIComponent(p));
  let f = path.join(root, p);
  if (!f.startsWith(root)) { res.writeHead(403); return res.end(); }
  if (fs.existsSync(f) && fs.statSync(f).isDirectory()) f = path.join(f, 'index.html');
  if (!fs.existsSync(f) && fs.existsSync(f + '.html')) f += '.html';
  if (!fs.existsSync(f)) { res.writeHead(404, { 'Content-Type': TYPES['.html'] }); return res.end(fs.readFileSync(path.join(root, '404.html'))); }
  res.writeHead(200, { 'Content-Type': TYPES[path.extname(f)] || 'application/octet-stream' });
  fs.createReadStream(f).pipe(res);
}

const CITIES = [['Cairo', 'EG', 30.04, 31.24], ['Giza', 'EG', 30.01, 31.21], ['Alexandria', 'EG', 31.2, 29.92], ['Riyadh', 'SA', 24.71, 46.68], ['Kuwait City', 'KW', 29.37, 47.98]];

http.createServer((req, res) => {
  const u = new URL(req.url, 'http://x');
  const chunks = [];
  req.on('data', (c) => chunks.push(c));
  req.on('end', async () => {
    const body = Buffer.concat(chunks).toString('utf8');
    if (u.pathname === '/__redis' || u.pathname === '/__redis/pipeline') {
      let out;
      try {
        const cmd = JSON.parse(body);
        if (u.pathname.endsWith('pipeline')) out = cmd.map((c) => { try { return { result: run(c) }; } catch (e) { return { error: e.message }; } });
        else out = { result: run(cmd) };
      } catch (e) { out = { error: e.message }; }
      res.writeHead(200, { 'Content-Type': 'application/json' });
      return res.end(JSON.stringify(out));
    }
    const rw = rewrite(u.pathname);
    if (rw.startsWith('/api/t')) {
      const ru = new URL(rw, 'http://x');
      for (const [k, v] of ru.searchParams) u.searchParams.set(k, v);
      u.pathname = '/api/t';
    }
    if (u.pathname === '/api/t') {
      req.query = Object.fromEntries(u.searchParams);
      try { req.body = (req.headers['content-type'] || '').includes('json') && body ? JSON.parse(body) : body; } catch (e) { req.body = {}; }
      const c = CITIES[Math.floor(Math.random() * CITIES.length)];
      if (!req.headers['x-vercel-ip-country']) Object.assign(req.headers, { 'x-vercel-ip-city': encodeURIComponent(c[0]), 'x-vercel-ip-country': c[1], 'x-vercel-ip-latitude': String(c[2]), 'x-vercel-ip-longitude': String(c[3]) });
      res.status = (code) => { res.statusCode = code; return res; };
      res.json = (o) => { res.setHeader('Content-Type', 'application/json'); res.end(JSON.stringify(o)); return res; };
      res.send = (b) => { res.end(b); return res; };
      return handler(req, res);
    }
    serveStatic(req, res, u.pathname);
  });
}).listen(port, () => console.log('dev on', port));
