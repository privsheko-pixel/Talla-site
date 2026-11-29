// Minimal runtime that renders a Design Component (.dc.html) template as a normal website.
// The page markup lives in <template id="dc-template">, the logic class in #dc-code,
// and the default props in #dc-props. React does the rendering and state updates.
import React from 'react';
import { createRoot } from 'react-dom/client';

const NAME_MAP = {
  class: 'className', for: 'htmlFor', tabindex: 'tabIndex', readonly: 'readOnly', maxlength: 'maxLength',
  autocomplete: 'autoComplete', crossorigin: 'crossOrigin', viewbox: 'viewBox', preserveaspectratio: 'preserveAspectRatio',
  'stroke-width': 'strokeWidth', 'stroke-linecap': 'strokeLinecap', 'stroke-linejoin': 'strokeLinejoin',
  'stroke-dasharray': 'strokeDasharray', 'stroke-dashoffset': 'strokeDashoffset', 'stroke-opacity': 'strokeOpacity',
  'fill-rule': 'fillRule', 'fill-opacity': 'fillOpacity', 'clip-rule': 'clipRule', 'shape-rendering': 'shapeRendering',
  'stop-color': 'stopColor', 'stop-opacity': 'stopOpacity', 'text-anchor': 'textAnchor', 'font-size': 'fontSize'
};
const EVENTS = {
  onclick: 'onClick', onchange: 'onChange', oninput: 'onInput', onsubmit: 'onSubmit', onfocus: 'onFocus', onblur: 'onBlur',
  onmouseenter: 'onMouseEnter', onmouseleave: 'onMouseLeave', onpointerdown: 'onPointerDown', onkeydown: 'onKeyDown'
};
const HOLE = /\{\{\s*([^}]+?)\s*\}\}/g;
const WHOLE = /^\s*\{\{\s*([^}]+?)\s*\}\}\s*$/;

function splitParts(str) {
  const parts = [];
  let last = 0;
  str.replace(HOLE, (m, path, idx) => {
    if (idx > last) parts.push(str.slice(last, idx));
    parts.push({ path });
    last = idx + m.length;
    return m;
  });
  if (last < str.length) parts.push(str.slice(last));
  return parts;
}

function lookup(path, scope) {
  if (path === 'true') return true;
  if (path === 'false') return false;
  if (path === 'null') return null;
  if (/^-?\d+(\.\d+)?$/.test(path)) return Number(path);
  if (/^'.*'$|^".*"$/.test(path)) return path.slice(1, -1);
  const segs = path.split('.');
  let v = scope[segs[0]];
  for (let i = 1; i < segs.length && v != null; i++) v = v[segs[i]];
  return v;
}

const toStr = (v) => (v == null || v === false ? '' : String(v));
const join = (parts, scope) => parts.map((p) => (typeof p === 'string' ? p : toStr(lookup(p.path, scope)))).join('');

const styleCache = new Map();
function parseStyle(css) {
  const hit = styleCache.get(css);
  if (hit) return hit;
  const out = {};
  let depth = 0, start = 0;
  const decls = [];
  for (let i = 0; i < css.length; i++) {
    const ch = css[i];
    if (ch === '(') depth++;
    else if (ch === ')') depth--;
    else if (ch === ';' && depth === 0) { decls.push(css.slice(start, i)); start = i + 1; }
  }
  decls.push(css.slice(start));
  for (const d of decls) {
    const c = d.indexOf(':');
    if (c < 0) continue;
    const prop = d.slice(0, c).trim();
    const val = d.slice(c + 1).trim();
    if (!prop) continue;
    let key = prop;
    if (!prop.startsWith('--')) {
      key = prop.replace(/^-(webkit|moz|ms)-/, (m, v) => v.charAt(0).toUpperCase() + v.slice(1) + '-')
        .replace(/-([a-z])/g, (m, ch) => ch.toUpperCase());
      if (prop.startsWith('-ms-')) key = 'ms' + key.slice(2);
    }
    out[key] = val;
  }
  if (styleCache.size > 4000) styleCache.clear();
  styleCache.set(css, out);
  return out;
}

function compileKids(node) {
  const kids = [];
  node.childNodes.forEach((ch) => {
    const c = compile(ch);
    if (c) kids.push(c);
  });
  return kids;
}

function compile(node) {
  if (node.nodeType === 3) {
    const t = node.nodeValue;
    if (!t.trim() && t.includes('\n')) return null;
    return t.includes('{{') ? { k: 'textT', parts: splitParts(t) } : { k: 'text', v: t };
  }
  if (node.nodeType !== 1) return null;
  const tag = node.localName;
  if (tag === 'helmet') return null;
  if (tag === 'sc-for') {
    const m = (node.getAttribute('list') || '').match(WHOLE);
    return { k: 'for', list: m ? m[1] : '', as: node.getAttribute('as') || 'item', kids: compileKids(node) };
  }
  if (tag === 'sc-if') {
    const m = (node.getAttribute('value') || '').match(WHOLE);
    return { k: 'if', value: m ? m[1] : 'false', kids: compileKids(node) };
  }
  const attrs = [];
  for (const a of Array.from(node.attributes)) {
    const name = a.name;
    if (name.startsWith('hint-')) continue;
    const prop = EVENTS[name] || NAME_MAP[name] || name;
    const raw = a.value;
    const whole = raw.match(WHOLE);
    if (whole) attrs.push({ prop, kind: 'raw', path: whole[1] });
    else if (raw.includes('{{')) attrs.push({ prop, kind: 'str', parts: splitParts(raw) });
    else attrs.push({ prop, kind: 'lit', v: raw });
  }
  return { k: 'el', tag, attrs, kids: compileKids(node) };
}

function renderKids(kids, scope) {
  const out = [];
  for (let i = 0; i < kids.length; i++) {
    const r = renderNode(kids[i], scope, i);
    if (r !== null && r !== undefined) out.push(r);
  }
  return out;
}

function renderNode(n, scope, key) {
  switch (n.k) {
    case 'text': return n.v;
    case 'textT': return join(n.parts, scope);
    case 'if':
      return lookup(n.value, scope) ? React.createElement(React.Fragment, { key }, ...renderKids(n.kids, scope)) : null;
    case 'for': {
      const list = lookup(n.list, scope) || [];
      return React.createElement(React.Fragment, { key }, list.map((item, i) => {
        const sc = Object.create(scope);
        sc[n.as] = item;
        sc.$index = i;
        return React.createElement(React.Fragment, { key: item && item.id != null ? 'id' + item.id : i }, ...renderKids(n.kids, sc));
      }));
    }
    case 'el': {
      const props = { key };
      for (const a of n.attrs) {
        let v = a.kind === 'lit' ? a.v : a.kind === 'raw' ? lookup(a.path, scope) : join(a.parts, scope);
        if (a.prop === 'style') v = typeof v === 'string' ? parseStyle(v) : v;
        props[a.prop] = v;
      }
      return React.createElement(n.tag, props, ...renderKids(n.kids, scope));
    }
    default: return null;
  }
}

function boot() {
  const tpl = document.getElementById('dc-template');
  const codeEl = document.getElementById('dc-code');
  const propsEl = document.getElementById('dc-props');
  const mount = document.getElementById('app');
  if (!tpl || !codeEl || !mount) return;
  const tree = compileKids(tpl.content);
  class DCLogic extends React.Component {
    render() {
      const vals = typeof this.renderVals === 'function' ? this.renderVals() : {};
      return React.createElement(React.Fragment, null, ...renderKids(tree, vals));
    }
  }
  // eslint-disable-next-line no-new-func
  const Component = new Function('DCLogic', 'React', codeEl.textContent + '\nreturn Component;')(DCLogic, React);
  let props = {};
  try {
    const decl = JSON.parse(propsEl ? propsEl.textContent : '{}');
    Object.keys(decl).forEach((k) => { if (k[0] !== '$' && decl[k] && 'default' in decl[k]) props[k] = decl[k].default; });
  } catch (e) { props = {}; }
  createRoot(mount).render(React.createElement(Component, props));
  document.documentElement.classList.add('dc-ready');
}

if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot);
else boot();
