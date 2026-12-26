// API access, session and small DOM helpers shared by every page.
const TOKEN = 'ams_token';

export const session = {
  get token() { return sessionStorage.getItem(TOKEN); },
  set token(value) { value ? sessionStorage.setItem(TOKEN, value) : sessionStorage.removeItem(TOKEN); },
};
export const state = { me: null, meta: {} };

export function loginUrl() {
  return '/pages/login.html?next=' + encodeURIComponent(location.pathname + location.search);
}

function message(detail) {
  if (Array.isArray(detail)) return detail.map((d) => `${title(String(d.loc?.at(-1) ?? ''))}: ${d.msg}`).join('; ');
  return detail || 'Something went wrong';
}

export async function api(path, { method = 'GET', body, form, raw } = {}) {
  const headers = {};
  if (session.token) headers.Authorization = `Bearer ${session.token}`;
  if (body !== undefined) headers['Content-Type'] = 'application/json';
  let response;
  try {
    response = await fetch(path, { method, headers, body: form ?? (body !== undefined ? JSON.stringify(body) : undefined) });
  } catch {
    throw new Error('The server cannot be reached');
  }
  if (response.status === 401 && session.token && !path.startsWith('/api/auth/token')) {
    session.token = null;
    location.href = loginUrl();
    throw new Error('Your session has ended');
  }
  if (!response.ok) {
    const data = await response.json().catch(() => ({}));
    throw Object.assign(new Error(message(data.detail) || response.statusText), { status: response.status });
  }
  if (response.status === 204) return null;
  if (raw) return response.blob();
  return response.headers.get('content-type')?.includes('json') ? response.json() : response.blob();
}

export async function download(path, filename) {
  const blob = await api(path, { raw: true });
  const link = h('a', { href: URL.createObjectURL(blob), download: filename });
  document.body.append(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(link.href), 1000);
}

export const can = (permission) => Boolean(state.me?.permissions.includes(permission));
export const scope = (permission) => state.me?.scopes[permission];

// h('div', {class: 'x', onclick}, child, ...) — strings are always inserted as text.
export function h(tag, attrs = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(attrs || {})) {
    if (value === null || value === undefined || value === false) continue;
    if (key.startsWith('on')) node.addEventListener(key.slice(2), value);
    else if (key === 'class') node.className = value;
    else if (key === 'value') node.value = value;
    else if (key === 'checked') node.checked = true;
    else node.setAttribute(key, value === true ? '' : value);
  }
  node.append(...children.flat(Infinity).filter((c) => c !== null && c !== undefined && c !== false));
  return node;
}

export const title = (text) => text.replace(/_id$/, '').replace(/_/g, ' ').replace(/^\w/, (c) => c.toUpperCase());

export function format(value, kind) {
  if (value === null || value === undefined || value === '') return '—';
  if (kind === 'boolean') return value ? 'Yes' : 'No';
  if (kind === 'number') return Number(value).toLocaleString('en-IN', { maximumFractionDigits: 2 });
  if (kind === 'datetime') return new Date(value + (/[zZ+]/.test(value) ? '' : 'Z')).toLocaleString();
  if (kind === 'time') return String(value).slice(0, 5);
  if (kind === 'json') return JSON.stringify(value);
  return String(value);
}

export function badge(value) {
  const good = ['active', 'approved', 'verified', 'completed', 'paid', 'cleared', 'eligible', 'present', 'open', 'published', 'resolved', 'confirmed', 'selected', 'appointed'];
  const bad = ['rejected', 'ineligible', 'absent', 'blocked', 'failed', 'suspended', 'terminated', 'cancelled', 'due'];
  const tone = good.includes(value) ? 'good' : bad.includes(value) ? 'bad' : 'wait';
  return h('span', { class: `badge ${tone}` }, title(String(value)));
}

export function toast(text, tone = 'good') {
  let host = document.querySelector('.toasts');
  if (!host) document.body.append((host = h('div', { class: 'toasts', role: 'status' })));
  const node = h('div', { class: `toast ${tone}` }, text);
  host.append(node);
  setTimeout(() => node.remove(), tone === 'bad' ? 7000 : 3500);
}

// Runs an action, reporting failures to the user instead of the console.
export async function attempt(action, done) {
  try {
    const result = await action();
    if (done) toast(done);
    return result ?? true;
  } catch (error) {
    toast(error.message, 'bad');
    return false;
  }
}

export function dialog(heading, content) {
  const node = h('dialog', {},
    h('div', { class: 'dialog-head' }, h('h2', {}, heading),
      h('button', { class: 'icon-button', type: 'button', 'aria-label': 'Close', onclick: () => node.close() }, '×')),
    h('div', { class: 'dialog-body' }, content));
  node.addEventListener('close', () => node.remove());
  document.body.append(node);
  node.showModal();
  return node;
}

// A small form in a dialog for one-off actions. fields: [{name, label, kind, required, value, options}]
export function ask(heading, fields, submit, label = 'Save') {
  const inputs = fields.map((f) => {
    const input = f.options
      ? h('select', { name: f.name, required: f.required }, f.options.map((o) => h('option', { value: o.value ?? o }, o.label ?? o)))
      : h(f.kind === 'text' ? 'textarea' : 'input', { name: f.name, type: f.kind === 'text' ? null : f.kind || 'text', required: f.required });
    if (f.value !== undefined) input.value = f.value;
    return h('label', { class: f.kind === 'text' ? 'wide' : '' }, f.label, input);
  });
  const error = h('p', { class: 'form-error' });
  const form = h('form', { class: 'form-grid' }, inputs, error,
    h('div', { class: 'form-actions' }, h('button', { class: 'button primary' }, label)));
  const node = dialog(heading, form);
  form.addEventListener('submit', async (event) => {
    event.preventDefault();
    const data = Object.fromEntries([...new FormData(form)].filter(([, v]) => v !== ''));
    try {
      await submit(data);
      node.close();
    } catch (failure) {
      error.textContent = failure.message;
    }
  });
  return node;
}
