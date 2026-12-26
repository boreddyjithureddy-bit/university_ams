// Tables, forms and approval actions generated from GET /api/meta.
import { api, ask, attempt, badge, can, dialog, download, format, h, state, title, toast } from './core.js';

const lookups = new Map();
export function lookup(table) {
  if (!lookups.has(table)) lookups.set(table, api(`/api/lookup/${table}`).catch(() => []));
  return lookups.get(table);
}

const ATTACHMENTS = ['persons', 'person_documents', 'employee_qualifications', 'employee_experience', 'employee_joinings',
  'employee_duty_assignments', 'leave_applications', 'employee_disciplinary_records', 'employee_training', 'professional_development'];
const STATUS_FIELDS = ['status', 'approval_status', 'verification_status', 'result_status', 'review_status', 'eligibility_status', 'employment_status', 'completion_status', 'payment_status'];

export const url = (name) => `/api/${state.meta[name].module}/${name}`;

export function show(record, field) {
  const value = record[field.name];
  if (field.ref) return record._labels?.[field.name] ?? (value === null ? '—' : `#${value}`);
  if (STATUS_FIELDS.includes(field.name) && value) return badge(value);
  return format(value, field.kind);
}

function columnsFor(name, wanted) {
  const fields = state.meta[name].fields;
  // full_name comes with employee rows but is not a stored column.
  const virtual = name === 'employees' ? [{ name: 'full_name', label: 'Name', kind: 'string' }] : [];
  if (wanted) return wanted.map((w) => [...virtual, ...fields].find((f) => f.name === w)).filter(Boolean);
  const visible = fields.filter((f) => !['text', 'json'].includes(f.kind));
  const status = visible.filter((f) => STATUS_FIELDS.includes(f.name)).slice(0, 1);
  return [...visible.filter((f) => !STATUS_FIELDS.includes(f.name)).slice(0, status.length ? 5 : 6), ...status];
}

async function control(field, value, required) {
  const attrs = { name: field.name, id: `f-${field.name}`, required };
  let input;
  if (field.ref) {
    const items = await lookup(field.ref);
    if (items.length) {
      input = h('select', attrs, h('option', { value: '' }, '— Select —'), items.map((i) => h('option', { value: i.id }, i.label)));
    } else input = h('input', { ...attrs, type: 'number', min: 1, placeholder: 'Record number' });
  } else if (field.options?.length) {
    input = h('select', attrs, h('option', { value: '' }, '— Select —'), field.options.map((o) => h('option', { value: o }, title(o))));
  } else if (field.kind === 'boolean') {
    return h('input', { ...attrs, type: 'checkbox', required: false, checked: Boolean(value) });
  } else if (field.kind === 'text' || field.kind === 'json') {
    input = h('textarea', attrs);
  } else {
    const type = { date: 'date', datetime: 'datetime-local', time: 'time', integer: 'number', number: 'number', email: 'email' }[field.kind] || 'text';
    input = h('input', { ...attrs, type, step: field.kind === 'number' ? 'any' : null });
  }
  if (value !== null && value !== undefined) {
    input.value = field.kind === 'json' ? JSON.stringify(value) : field.kind === 'time' ? String(value).slice(0, 5)
      : field.kind === 'datetime' ? String(value).slice(0, 16) : value;
  }
  return input;
}

export function readForm(form, fields, original) {
  const data = {};
  for (const field of fields) {
    const input = form.elements[field.name];
    if (!input) continue;
    let value = field.kind === 'boolean' ? input.checked : input.value.trim();
    if (value === '') {
      if (!original || original[field.name] === null) continue;
      value = null;
    } else if (field.kind === 'json') {
      try { value = JSON.parse(value); } catch { throw new Error(`${field.label} must be valid JSON`); }
    } else if (field.ref || field.kind === 'integer') value = Number(value);
    data[field.name] = value;
  }
  return data;
}

export async function buildFields(fields, record = {}) {
  return Promise.all(fields.map(async (field) => {
    const required = field.required && field.kind !== 'boolean';
    const input = await control(field, record[field.name], required);
    return h('label', { class: ['text', 'json'].includes(field.kind) ? 'wide' : field.kind === 'boolean' ? 'check' : '' },
      h('span', {}, field.label, required ? h('em', {}, ' *') : null), input);
  }));
}

export async function editor(name, record, onSaved, defaults = {}) {
  const meta = state.meta[name];
  const fields = meta.fields.filter((f) => f.writable && (!meta.self_only || (record ? f.self_writable : !['employee_id', 'person_id'].includes(f.name))));
  if (!record && meta.self_only) {
    for (const f of fields) if (['employee_id', 'person_id'].includes(f.name)) f.required = false;
  }
  const error = h('p', { class: 'form-error' });
  const form = h('form', { class: 'form-grid' }, await buildFields(fields, record || defaults), error,
    h('div', { class: 'form-actions' }, h('button', { class: 'button primary' }, record ? 'Save changes' : 'Create')));
  const node = dialog(`${record ? 'Edit' : 'New'} — ${meta.label}`, form);
  form.addEventListener('submit', async (event) => {
    event.preventDefault();
    error.textContent = '';
    try {
      let data = readForm(form, fields, record);
      // Employees' own records take their identity from the signed-in account.
      if (!record && meta.self_only) {
        if (meta.fields.some((f) => f.name === 'employee_id')) data.employee_id = state.me.employee_id;
        else if (meta.fields.some((f) => f.name === 'person_id')) data.person_id = 0;
      }
      if (record) data = Object.fromEntries(Object.entries(data).filter(([k, v]) => String(v) !== String(record[k])));
      await api(record ? `${url(name)}/${record.id}` : url(name), { method: record ? 'PATCH' : 'POST', body: data });
      node.close();
      toast('Saved');
      onSaved?.();
    } catch (failure) {
      error.textContent = failure.message;
    }
  });
}

export async function approvalPanel(name, id, onChange) {
  const host = h('div', { class: 'approvals' });
  async function load() {
    const info = await api(`${url(name)}/${id}/approvals`);
    const remarks = h('textarea', { placeholder: 'Remarks (required to reject)', 'aria-label': 'Remarks' });
    const decide = async (action) => {
      if (await attempt(() => api(`${url(name)}/${id}/${action}`, { method: 'POST', body: { remarks: remarks.value || null } }),
        action === 'approve' ? 'Approved' : 'Rejected')) { await load(); onChange?.(); }
    };
    host.replaceChildren(...[
      h('h3', {}, 'Approval chain ', badge(info.status)),
      h('ol', { class: 'timeline' }, info.steps.map((s) => h('li', { class: s.decision || '' },
        h('b', {}, s.label), h('small', {}, s.decision ? `${title(s.decision)} by ${s.by} · ${format(s.at, 'datetime')}${s.remarks ? ` · ${s.remarks}` : ''}` : 'Waiting')))),
      ['draft', 'rejected'].includes(info.status) ? h('button', { class: 'button primary', onclick: async () => {
        if (await attempt(() => api(`${url(name)}/${id}/submit`, { method: 'POST' }), 'Submitted for approval')) { await load(); onChange?.(); }
      } }, 'Submit for approval') : null,
      info.can_decide ? h('div', { class: 'decision' }, remarks,
        h('button', { class: 'button primary', onclick: () => decide('approve') }, 'Approve'),
        h('button', { class: 'button danger', onclick: () => decide('reject') }, 'Reject')) : null,
      !info.can_decide && info.status === 'pending' ? h('p', { class: 'muted' }, info.reason) : null,
    ].filter(Boolean));
  }
  await load().catch((e) => host.replaceChildren(h('p', { class: 'muted' }, e.message)));
  return host;
}

function attachmentPanel(name, record) {
  const file = h('input', { type: 'file', accept: '.pdf,.png,.jpg,.jpeg,.doc,.docx', 'aria-label': 'Choose a file' });
  return h('div', { class: 'attachment' }, h('h3', {}, name === 'persons' ? 'Photograph' : 'Attachment'), file,
    h('button', { class: 'button', onclick: () => {
      if (!file.files[0]) return toast('Choose a file first', 'bad');
      const form = new FormData();
      form.append('file', file.files[0]);
      attempt(() => api(`/api/files/${name}/${record.id}`, { method: 'POST', form }), 'File uploaded');
    } }, 'Upload'),
    h('button', { class: 'button', onclick: () => attempt(() => download(`/api/files/${name}/${record.id}`, `${name}-${record.id}`)) }, 'Download'));
}

export async function details(name, record, onChange, actions = []) {
  const meta = state.meta[name];
  const body = h('div', {});
  const node = dialog(`${meta.label} #${record.id}`, body);
  const refresh = () => { node.close(); onChange?.(); };
  body.append(
    h('dl', { class: 'facts' }, meta.fields.map((f) => h('div', { class: f.kind === 'text' ? 'wide' : '' }, h('dt', {}, f.label), h('dd', {}, show(record, f))))),
    h('div', { class: 'form-actions start' },
      actions.filter((a) => !a.when || a.when(record)).map((a) => h('button', { class: 'button primary', onclick: () => a.run(record, refresh) }, a.label)),
      meta.update && !(meta.workflow && !['draft', 'rejected'].includes(record.status) && name !== 'retirement_cases')
        ? h('button', { class: 'button', onclick: () => { node.close(); editor(name, record, onChange); } }, 'Edit') : null,
      meta.delete && !(meta.workflow && record.status !== 'draft')
        ? h('button', { class: 'button danger', onclick: async () => {
          if (confirm('Delete this record?') && await attempt(() => api(`${url(name)}/${record.id}`, { method: 'DELETE' }), 'Deleted')) refresh();
        } }, 'Delete') : null));
  if (ATTACHMENTS.includes(name) && can('documents.create')) body.append(attachmentPanel(name, record));
  if (meta.workflow) {
    body.append(await approvalPanel(name, record.id, async () => {
      onChange?.();
      // Show the record's new status. An approver without read access simply keeps the old view.
      const fresh = await api(`${url(name)}/${record.id}`).catch(() => null);
      if (fresh && node.open) { node.close(); details(name, fresh, onChange, actions); }
    }));
  }
}

// Searchable, sortable, filterable, paginated table of one record type.
export function recordTable(name, { columns, filters = {}, actions = [], toolbar = [], open, size = 10, defaults } = {}) {
  const meta = state.meta[name];
  const cols = columnsFor(name, columns);
  const query = { q: '', sort: 'id', order: 'desc', offset: 0, ...filters };
  const head = h('tr', {});
  const body = h('tbody', {});
  const pager = h('div', { class: 'pager' });
  let timer;

  const search = h('input', { type: 'search', placeholder: `Search ${meta.label.toLowerCase()}…`, 'aria-label': 'Search', oninput: (e) => {
    clearTimeout(timer);
    timer = setTimeout(() => { query.q = e.target.value; query.offset = 0; load(); }, 250);
  } });
  const selects = meta.fields.filter((f) => (f.options?.length && !(f.name in filters)) || (f.ref === 'departments' && !(f.name in filters))).slice(0, 3).map((f) => {
    const select = h('select', { 'aria-label': `Filter by ${f.label}`, onchange: (e) => { query[f.name] = e.target.value; query.offset = 0; load(); } },
      h('option', { value: '' }, `All: ${f.label.toLowerCase()}`));
    (f.ref ? lookup(f.ref) : Promise.resolve(f.options.map((o) => ({ id: o, label: title(o) }))))
      .then((items) => select.append(...items.map((i) => h('option', { value: i.id }, i.label))));
    return select;
  });

  async function exportCsv() {
    const params = new URLSearchParams(Object.entries({ ...query, offset: 0, limit: 200 }).filter(([, v]) => v !== ''));
    const rows = [];
    for (let offset = 0; ; offset += 200) {
      params.set('offset', offset);
      const page = await api(`${url(name)}?${params}`);
      rows.push(...page.items);
      if (rows.length >= page.total) break;
    }
    const cell = (v) => `"${String(v ?? '').replace(/^[=+\-@]/, "'$&").replace(/"/g, '""')}"`;
    const csv = [meta.fields.map((f) => cell(f.label)), ...rows.map((r) => meta.fields.map((f) => cell(r._labels?.[f.name] ?? r[f.name])))].join('\n');
    const link = h('a', { href: URL.createObjectURL(new Blob([csv], { type: 'text/csv' })), download: `${name}.csv` });
    link.click();
  }

  function header() {
    head.replaceChildren(...cols.map((f) => h('th', { 'aria-sort': query.sort === f.name ? (query.order === 'asc' ? 'ascending' : 'descending') : null },
      f.name === 'full_name' ? f.label : h('button', { onclick: () => { query.order = query.sort === f.name && query.order === 'asc' ? 'desc' : 'asc'; query.sort = f.name; load(); } },
        f.label, query.sort === f.name ? (query.order === 'asc' ? ' ↑' : ' ↓') : ''))));
  }

  async function load() {
    header();
    const params = new URLSearchParams(Object.entries({ ...query, limit: size }).filter(([, v]) => v !== ''));
    let page;
    try {
      page = await api(`${url(name)}?${params}`);
    } catch (error) {
      body.replaceChildren(h('tr', {}, h('td', { class: 'empty', colspan: cols.length }, error.message)));
      return;
    }
    body.replaceChildren(...(page.items.length ? page.items.map((record) => {
      const view = () => (open ? open(record) : details(name, record, load, actions));
      return h('tr', { tabindex: 0, onclick: view, onkeydown: (e) => e.key === 'Enter' && view() },
        cols.map((f) => h('td', { 'data-label': f.label }, show(record, f))));
    }) : [h('tr', {}, h('td', { class: 'empty', colspan: cols.length }, 'No records yet'))]));
    pager.replaceChildren(
      h('span', {}, page.total ? `${query.offset + 1}–${Math.min(query.offset + size, page.total)} of ${page.total}` : '0 records'),
      h('button', { class: 'button', disabled: query.offset === 0, onclick: () => { query.offset -= size; load(); } }, 'Previous'),
      h('button', { class: 'button', disabled: query.offset + size >= page.total, onclick: () => { query.offset += size; load(); } }, 'Next'));
  }

  const root = h('section', { class: 'card' },
    h('div', { class: 'toolbar' }, search, selects,
      h('span', { class: 'spacer' }),
      toolbar.map((t) => h('button', { class: 'button', onclick: () => t.run(load) }, t.label)),
      meta.export ? h('button', { class: 'button', onclick: () => attempt(exportCsv) }, 'Export CSV') : null,
      meta.create ? h('button', { class: 'button primary', onclick: () => editor(name, null, load, defaults) }, '+ New') : null),
    h('div', { class: 'table-wrap' }, h('table', {}, h('thead', {}, head), body)),
    pager);
  load();
  return root;
}

// Page section switching between several record types; hides what the user may not read.
export function tabs(items) {
  const allowed = items.filter((i) => i.render || state.meta[i.name]);
  if (!allowed.length) return h('section', { class: 'card empty' }, 'Your access level has no records on this page.');
  const panel = h('div', {});
  const bar = h('div', { class: 'tabs', role: 'tablist' }, allowed.map((item, index) => h('button', {
    role: 'tab', 'data-tab': item.name, onclick: () => select(index),
  }, item.label || state.meta[item.name]?.label)));
  function select(index) {
    const item = allowed[index];
    [...bar.children].forEach((b, i) => b.setAttribute('aria-selected', i === index));
    panel.replaceChildren(item.render ? item.render() : recordTable(item.name, item));
    history.replaceState(null, '', `${location.pathname}${location.search}#${item.name}`);
  }
  select(Math.max(0, allowed.findIndex((i) => `#${i.name}` === location.hash)));
  return h('div', {}, bar, panel);
}

export { ask };
