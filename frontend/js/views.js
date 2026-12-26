// Screens that are more than a list of records.
import { api, ask, attempt, badge, can, dialog, download, format, h, scope, state, title, toast } from './core.js';
import { buildFields, details, editor, lookup, readForm, recordTable, show, tabs, url } from './records.js';

const card = (heading, ...content) => h('section', { class: 'card' }, heading ? h('h2', {}, heading) : null, content);
const loading = () => h('p', { class: 'muted' }, 'Loading…');

// Renders a placeholder now and replaces it when the data arrives.
export function later(work) {
  const host = h('div', {}, loading());
  work().then((node) => host.replaceChildren(...[node].flat().filter(Boolean)))
    .catch((error) => host.replaceChildren(h('section', { class: 'card empty' }, error.message)));
  return host;
}

export function figures(view) {
  return later(async () => {
    const data = await api(`/api/dashboard?view=${view}`);
    return [
      h('div', { class: 'stats' }, data.cards.map((c) => h('a', { class: 'stat', href: c.link ? `/pages/${c.link}.html` : null },
        h('strong', {}, String(c.value)), h('span', {}, c.label)))),
      h('div', { class: 'split' }, Object.entries(data.breakdowns).filter(([, rows]) => rows.length).map(([name, rows]) => {
        const top = Math.max(...rows.map((r) => Number(r.value)), 1);
        return card(name, rows.map((r) => h('div', { class: 'bar' }, h('span', {}, r.label),
          h('i', {}, h('b', { style: `width:${(Number(r.value) / top) * 100}%` })), h('em', {}, format(r.value, 'number')))));
      })),
    ];
  });
}

export function inbox() {
  return later(async () => {
    const items = await api('/api/approvals/inbox');
    return card(`Waiting for your approval (${items.length})`, items.length ? h('ul', { class: 'list' }, items.map((item) => h('li', {},
      h('div', {}, h('b', {}, `${item.label} #${item.record.id}`),
        h('small', {}, [item.record._labels?.employee_id, item.step].filter(Boolean).join(' · '))),
      h('button', { class: 'button', onclick: async () => {
        await state.metaReady;
        if (state.meta[item.table]) details(item.table, item.record, () => location.reload());
      } }, 'Review')))) : h('p', { class: 'muted' }, 'Nothing is waiting for you.'));
  });
}

export function notices() {
  return later(async () => {
    const data = await api('/api/me/notifications');
    return card(`Notifications (${data.unread} unread)`,
      data.items.length ? h('ul', { class: 'list' }, data.items.slice(0, 8).map((n) => h('li', { class: n.read_at ? 'read' : '' },
        h('div', {}, h('b', {}, n.title), h('small', {}, n.message || n.body || ''))))) : h('p', { class: 'muted' }, 'No notifications.'),
      data.unread ? h('button', { class: 'button', onclick: () => attempt(async () => {
        await api('/api/me/notifications/read', { method: 'POST' });
        location.reload();
      }) }, 'Mark all as read') : null);
  });
}

const PORTAL = [
  ['My profile', 'employee-profile'], ['Professional profile', 'professional-details'], ['My duties', 'duties'],
  ['Attendance', 'attendance'], ['Leave', 'leave'], ['Salary slips', 'payroll'], ['Increments', 'salary-increments'],
  ['Promotions', 'promotions'], ['Transfers', 'transfers'], ['Training', 'training'], ['Appraisal', 'performance'],
  ['Grievances', 'grievances'], ['Retirement', 'retirement'], ['Account security', 'settings'],
];

const DASHBOARDS = [
  ['default', 'Overview', null], ['chancellor', 'Chancellor', 'Chancellor Office'], ['vice-chancellor', 'Vice-Chancellor', 'Vice-Chancellor Office'],
  ['registrar', 'Registrar', 'Registrar Office'], ['hr', 'HR', 'HR'], ['finance', 'Finance', 'Finance Administration'], ['hod', 'HOD', 'HOD'],
];

export function dashboard() {
  const admin = state.me.roles.some((r) => ['System Super Administrator', 'University Administrator', 'Read-Only Auditor'].includes(r));
  const views = DASHBOARDS.filter(([, , role]) => !role || admin || state.me.roles.includes(role));
  const panel = h('div', {});
  const bar = h('div', { class: 'tabs', role: 'tablist' }, views.map(([key, label]) => h('button', { role: 'tab', onclick: () => select(key) }, label)));
  function select(key) {
    [...bar.children].forEach((b, i) => b.setAttribute('aria-selected', views[i][0] === key));
    panel.replaceChildren(figures(key));
  }
  const own = views.find(([, , role]) => role && state.me.roles.includes(role));
  select(own ? own[0] : 'default');
  return h('div', {}, views.length > 1 ? bar : null, panel,
    h('div', { class: 'split' }, inbox(), notices()),
    state.me.employee_id ? card('My self-service portal', h('div', { class: 'tiles' },
      PORTAL.map(([label, page]) => h('a', { href: `/pages/${page}.html` }, label)))) : null);
}

export function hierarchy() {
  return later(async () => {
    const data = await api('/api/organization/hierarchy');
    const branch = (parent) => {
      const children = data.units.filter((u) => u.parent_id === parent);
      return children.length ? h('ul', { class: 'tree' }, children.map((u) => h('li', {}, h('span', {}, u.name, h('small', {}, title(u.unit_type))), branch(u.id)))) : null;
    };
    const levels = [...new Set(data.designations.map((d) => d.hierarchy_level))];
    return [
      card('Organization tree', branch(null) || h('p', { class: 'muted' }, 'Add organizational units below to draw the tree.')),
      card('Designations by level', levels.map((level) => h('div', { class: 'level' },
        h('h3', {}, `Level ${level ?? '—'} · ${data.designations.find((d) => d.hierarchy_level === level).category ?? ''}`),
        h('div', { class: 'chips' }, data.designations.filter((d) => d.hierarchy_level === level)
          .map((d) => h('span', { class: d.employees ? 'chip filled' : 'chip' }, d.name, d.employees ? h('b', {}, String(d.employees)) : null)))))),
    ];
  });
}

export function directory() {
  return recordTable('employees', {
    columns: ['employee_number', 'full_name', 'designation', 'department_id', 'employment_category', 'employment_status'],
    size: 15,
    open: (record) => { location.href = `/pages/employee-profile.html?id=${record.id}`; },
    toolbar: can('employees.create') && scope('employees.create') === 'all' ? [{ label: 'Import CSV', run: (reload) => {
      const file = h('input', { type: 'file', accept: '.csv' });
      const result = h('div', {});
      dialog('Import employees from CSV', h('div', {},
        h('p', { class: 'muted' }, 'Columns: first_name, last_name, employee_number, designation, employment_category, and any other employee or personal field. Either every row imports or none do.'),
        file, result, h('div', { class: 'form-actions' }, h('button', { class: 'button primary', onclick: async () => {
          if (!file.files[0]) return toast('Choose a CSV file', 'bad');
          const form = new FormData();
          form.append('file', file.files[0]);
          const outcome = await attempt(() => api('/api/employees/import', { method: 'POST', form }));
          if (!outcome) return;
          result.replaceChildren(h('p', {}, `Imported ${outcome.imported}.`),
            h('ul', {}, outcome.errors.map((e) => h('li', { class: 'form-error' }, `Row ${e.row}: ${e.error}`))));
          reload();
        } }, 'Import'))));
    } }] : [],
  });
}

const SECTION_LABELS = {
  person_addresses: 'Addresses', person_contacts: 'Contacts', emergency_contacts: 'Emergency contacts', employee_dependents: 'Dependents',
  employee_nominees: 'Nominees', identity_verifications: 'Identity', document_registry: 'Documents', employee_service_history: 'Employment history',
  designation_history: 'Designations', employee_duty_assignments: 'Duties', employee_salary: 'Salary',
};

export function profile() {
  return later(async () => {
    const id = Number(new URLSearchParams(location.search).get('id')) || state.me.employee_id;
    if (!id) return h('section', { class: 'card empty' }, h('p', {}, 'Your account is not linked to an employee record.'),
      h('a', { class: 'button primary', href: '/pages/employee-directory.html' }, 'Open the directory'));
    const data = await api(`/api/employees/${id}/profile`);
    const { employee, person } = data;
    const own = id === state.me.employee_id;
    const facts = (record, name, names) => h('dl', { class: 'facts' }, names.map((n) => {
      const field = state.meta[name]?.fields.find((f) => f.name === n) || { name: n, label: title(n), kind: 'string' };
      return h('div', {}, h('dt', {}, field.label), h('dd', {}, show(record, field)));
    }));
    const head = h('section', { class: 'card profile-head' },
      h('div', { class: 'avatar large' }, employee.full_name.split(' ').map((w) => w[0]).slice(0, 2).join('')),
      h('div', {}, h('h2', {}, employee.full_name), h('p', { class: 'muted' }, `${employee.designation} · ${employee.employee_number}`), badge(employee.employment_status)),
      h('span', { class: 'spacer' }),
      person && state.meta.persons?.update && (own || scope('persons.update') === 'all')
        ? h('button', { class: 'button', onclick: () => editor('persons', person, () => location.reload()) }, own ? 'Edit contact details' : 'Edit personal record') : null,
      !own && state.meta.employees?.update
        ? h('button', { class: 'button primary', onclick: () => editor('employees', employee, () => location.reload()) }, 'Edit employment') : null,
      own || can('documents.create') ? h('button', { class: 'button', onclick: () => uploadDocument(id) }, 'Upload document') : null);
    const sections = Object.entries(data.sections).map(([name, rows]) => ({
      name, label: `${SECTION_LABELS[name] || state.meta[name]?.label || title(name)} (${rows.length})`,
      render: () => recordTable(name, {
        filters: name.startsWith('person_') || name === 'emergency_contacts' ? { person_id: employee.person_id } : { employee_id: id },
        defaults: { employee_id: id, person_id: employee.person_id },
        actions: name === 'document_registry' ? [{ label: 'Download', run: (r) => attempt(() => download(`/api/files/registry/${r.id}`, r.original_filename)) }] : [],
      }),
    }));
    if (state.meta.profile_correction_requests) sections.push({ name: 'profile_correction_requests', label: 'Correction requests',
      render: () => recordTable('profile_correction_requests', { filters: { employee_id: id }, defaults: { employee_id: id } }) });
    return [head,
      card('Employment', facts(employee, 'employees', ['official_email', 'designation', 'department_id', 'campus_id', 'reporting_employee_id', 'employment_category', 'pay_level', 'joining_date'])),
      person ? card('Personal', facts(person, 'persons', ['date_of_birth', 'gender', 'nationality', 'marital_status', 'personal_email', 'phone', 'present_address', 'district', 'state', 'postal_code'])) : null,
      tabs(sections)];
  });
}

function uploadDocument(employeeId) {
  const type = h('input', { required: true, placeholder: 'e.g. Appointment order, Address proof' });
  const file = h('input', { type: 'file', required: true, accept: '.pdf,.png,.jpg,.jpeg,.doc,.docx' });
  const form = h('form', { class: 'form-grid' }, h('label', {}, 'Document type', type), h('label', {}, 'File', file),
    h('div', { class: 'form-actions' }, h('button', { class: 'button primary' }, 'Upload')));
  const node = dialog('Upload document', form);
  form.addEventListener('submit', async (event) => {
    event.preventDefault();
    const body = new FormData();
    body.append('document_type', type.value);
    body.append('file', file.files[0]);
    body.append('employee_id', employeeId);
    if (await attempt(() => api('/api/files/registry', { method: 'POST', form: body }), 'Document uploaded')) { node.close(); location.reload(); }
  });
}

export function registration() {
  return later(async () => {
    if (!state.meta.employees?.create) return h('section', { class: 'card empty' }, 'Your access level cannot register employees.');
    const pick = (name, names) => names.map((n) => state.meta[name].fields.find((f) => f.name === n)).filter(Boolean);
    const personal = pick('persons', ['first_name', 'middle_name', 'last_name', 'date_of_birth', 'gender', 'nationality', 'blood_group', 'marital_status', 'personal_email', 'phone', 'alternate_phone', 'present_address', 'permanent_address', 'village_town', 'mandal', 'district', 'state', 'postal_code', 'country']);
    const work = pick('employees', ['employee_number', 'official_email', 'designation_id', 'designation', 'employment_category', 'department_id', 'campus_id', 'office_id', 'pay_level', 'joining_date', 'reporting_employee_id']);
    for (const f of work) if (f.name === 'designation') { f.required = false; f.label = 'Designation (if not in the list)'; }
    const account = can('permissions.create');
    const roles = account ? await api('/api/admin/roles') : [];
    const login = h('input', { type: 'email', name: 'login_email', autocomplete: 'off' });
    const password = h('input', { type: 'password', name: 'login_password', autocomplete: 'new-password', minlength: 12 });
    const role = h('select', { name: 'role' }, roles.map((r) => h('option', { value: r.name }, r.name)));
    role.value = 'Employee Self-Service';
    const error = h('p', { class: 'form-error' });
    const form = h('form', {},
      card('Personal details', h('div', { class: 'form-grid three' }, await buildFields(personal))),
      card('Appointment details', h('div', { class: 'form-grid three' }, await buildFields(work))),
      account ? card('Portal login (optional)', h('p', { class: 'muted' }, 'The employee signs in with this and is asked to change the password. At least 12 characters.'),
        h('div', { class: 'form-grid three' }, h('label', {}, 'Login email', login), h('label', {}, 'Temporary password', password), h('label', {}, 'Access level', role))) : null,
      error, h('div', { class: 'form-actions' }, h('button', { class: 'button primary' }, 'Register employee')));
    form.addEventListener('submit', async (event) => {
      event.preventDefault();
      error.textContent = '';
      try {
        const employee = readForm(form, work);
        if (!employee.designation) {
          const chosen = form.elements.designation_id?.selectedOptions?.[0];
          if (chosen?.value) employee.designation = chosen.textContent;
        }
        const body = { person: readForm(form, personal), employee };
        if (account && login.value) Object.assign(body, { login_email: login.value, login_password: password.value, role: role.value });
        const created = await api('/api/employees/register', { method: 'POST', body });
        location.href = `/pages/employee-profile.html?id=${created.id}`;
      } catch (failure) {
        error.textContent = failure.message;
      }
    });
    return form;
  });
}

export function reportsView() {
  return later(async () => {
    const list = await api('/api/reports');
    const departments = await lookup('departments');
    const key = h('select', { 'aria-label': 'Report' }, list.map((r) => h('option', { value: r.key }, r.title)));
    const from = h('input', { type: 'date' });
    const to = h('input', { type: 'date' });
    const department = h('select', {}, h('option', { value: '' }, 'All departments'), departments.map((d) => h('option', { value: d.id }, d.label)));
    const output = h('div', {});
    const query = (kind) => new URLSearchParams(Object.entries({ format: kind, from: from.value, to: to.value, department_id: department.value }).filter(([, v]) => v));
    async function preview() {
      const data = await api(`/api/reports/${key.value}?${query('json')}`);
      output.replaceChildren(card(`${data.title} — ${data.rows.length} rows`, h('div', { class: 'table-wrap' }, h('table', {},
        h('thead', {}, h('tr', {}, data.headers.map((x) => h('th', {}, x)))),
        h('tbody', {}, data.rows.slice(0, 100).map((r) => h('tr', {}, r.map((v, i) => h('td', { 'data-label': data.headers[i] }, format(v)))))))),
      data.rows.length > 100 ? h('p', { class: 'muted' }, 'Showing the first 100 rows. Exports include every row.') : null));
    }
    key.addEventListener('change', () => attempt(preview));
    attempt(preview);
    return [h('section', { class: 'card' }, h('div', { class: 'toolbar' },
      h('label', {}, 'Report', key), h('label', {}, 'From', from), h('label', {}, 'To', to), h('label', {}, 'Department', department),
      h('span', { class: 'spacer' }), h('button', { class: 'button', onclick: () => attempt(preview) }, 'Preview'),
      can('reports.export') ? [['pdf', 'PDF'], ['xlsx', 'Excel'], ['csv', 'CSV']].map(([ext, label]) =>
        h('button', { class: 'button primary', onclick: () => attempt(() => download(`/api/reports/${key.value}?${query(ext)}`, `${key.value}.${ext}`)) }, label)) : null)), output];
  });
}

export function users() {
  return later(async () => {
    const [data, roles] = await Promise.all([api('/api/admin/users?limit=500'), api('/api/admin/roles')]);
    const names = roles.map((r) => r.name);
    const reload = () => location.reload();
    function manage(user) {
      const self = user.id === state.me.id;
      const body = h('div', {},
        h('p', { class: 'muted' }, user.employee || 'Not linked to an employee'),
        h('ul', { class: 'list' }, user.roles.map((r) => h('li', {}, h('div', {}, h('b', {}, r.name),
          r.expires_at ? h('small', {}, `Expires ${format(r.expires_at, 'datetime')}`) : null),
          !self && can('permissions.revoke') ? h('button', { class: 'button danger', onclick: async () => {
            if (await attempt(() => api(`/api/admin/users/${user.id}/roles/${encodeURIComponent(r.name)}`, { method: 'DELETE' }), 'Access removed')) reload();
          } }, 'Remove') : null))),
        self ? h('p', { class: 'muted' }, 'Someone else must change your own access.') : h('div', { class: 'form-actions start' },
          can('permissions.assign') ? h('button', { class: 'button primary', onclick: () => ask('Grant access', [
            { name: 'role', label: 'Access level', options: names },
            { name: 'expires_at', label: 'Expires (temporary or emergency access)', kind: 'datetime-local' },
            { name: 'reason', label: 'Reason', kind: 'text' },
          ], async (values) => { await api(`/api/admin/users/${user.id}/roles`, { method: 'POST', body: values }); reload(); }) }, 'Grant access') : null,
          can('permissions.update') ? h('button', { class: 'button', onclick: async () => {
            if (await attempt(() => api(`/api/admin/users/${user.id}`, { method: 'PATCH', body: { is_active: !user.is_active } }), 'Updated')) reload();
          } }, user.is_active ? 'Deactivate' : 'Activate') : null,
          can('permissions.update') && user.locked_until ? h('button', { class: 'button', onclick: async () => {
            if (await attempt(() => api(`/api/admin/users/${user.id}`, { method: 'PATCH', body: { unlock: true } }), 'Unlocked')) reload();
          } }, 'Unlock') : null,
          can('permissions.update') ? h('button', { class: 'button', onclick: async () => {
            const result = await attempt(() => api(`/api/admin/users/${user.id}/reset-link`, { method: 'POST' }));
            if (result) dialog('Password reset link', h('div', {}, h('p', { class: 'muted' }, 'Send this to the user privately. It works once, for one hour.'),
              h('input', { readonly: true, value: result.link, onfocus: (e) => e.target.select() })));
          } }, 'Reset password') : null));
      dialog(user.email, body);
    }
    const rows = h('tbody', {});
    const draw = (term = '') => rows.replaceChildren(...data.items.filter((u) => `${u.email} ${u.employee || ''} ${u.roles.map((r) => r.name).join(' ')}`.toLowerCase().includes(term.toLowerCase()))
      .map((u) => h('tr', { tabindex: 0, onclick: () => manage(u), onkeydown: (e) => e.key === 'Enter' && manage(u) },
        h('td', { 'data-label': 'Login' }, u.email), h('td', { 'data-label': 'Employee' }, u.employee || '—'),
        h('td', { 'data-label': 'Access' }, u.roles.map((r) => r.name).join(', ')), h('td', { 'data-label': 'Status' }, badge(u.is_active ? 'active' : 'suspended')))));
    draw();
    return card(null, h('div', { class: 'toolbar' }, h('input', { type: 'search', placeholder: 'Search logins…', 'aria-label': 'Search', oninput: (e) => draw(e.target.value) }),
      h('span', { class: 'spacer' }), can('permissions.create') ? h('button', { class: 'button primary', onclick: async () => {
        const employees = await lookup('employees');
        ask('New login', [
          { name: 'email', label: 'Email', kind: 'email', required: true },
          { name: 'password', label: 'Temporary password (12+ characters)', kind: 'password', required: true },
          { name: 'employee_id', label: 'Employee', options: [{ value: '', label: '— None —' }, ...employees.map((e) => ({ value: e.id, label: e.label }))] },
          { name: 'role', label: 'Access level', options: names },
        ], async ({ role, employee_id: employee, ...values }) => {
          await api('/api/admin/users', { method: 'POST', body: { ...values, employee_id: employee ? Number(employee) : null, roles: [role] } });
          reload();
        }, 'Create login');
      } }, '+ New login') : null),
    h('div', { class: 'table-wrap' }, h('table', {}, h('thead', {}, h('tr', {}, ['Login', 'Employee', 'Access', 'Status'].map((x) => h('th', {}, x)))), rows)));
  });
}

export function roles() {
  return later(async () => {
    const list = await api('/api/admin/roles');
    return list.map((role) => {
      const modules = {};
      for (const [code, reach] of Object.entries(role.permissions)) {
        const [module, action] = code.split('.');
        (modules[module] ||= []).push(reach === role.scope ? action : `${action} (${reach})`);
      }
      return h('details', { class: 'card' }, h('summary', {}, h('b', {}, role.name), h('small', {}, `${role.description} · ${role.scope} data`)),
        h('dl', { class: 'facts' }, Object.entries(modules).map(([m, actions]) => h('div', {}, h('dt', {}, title(m)), h('dd', {}, actions.join(', '))))));
    });
  });
}

export function security() {
  return later(async () => {
    const sessions = await api('/api/auth/sessions');
    const password = h('form', { class: 'form-grid' },
      h('label', {}, 'Current password', h('input', { type: 'password', name: 'current_password', required: true, autocomplete: 'current-password' })),
      h('label', {}, 'New password (12+ characters)', h('input', { type: 'password', name: 'new_password', required: true, minlength: 12, autocomplete: 'new-password' })),
      h('div', { class: 'form-actions start' }, h('button', { class: 'button primary' }, 'Change password')));
    password.addEventListener('submit', async (event) => {
      event.preventDefault();
      if (await attempt(() => api('/api/auth/password', { method: 'POST', body: Object.fromEntries(new FormData(password)) }), 'Password changed')) password.reset();
    });
    const toggle = async (action) => ask(action === 'enable' ? 'Confirm two-step sign-in' : 'Turn off two-step sign-in',
      [{ name: 'code', label: 'Code from your authenticator app', required: true }],
      async (values) => { await api(`/api/auth/mfa/${action}`, { method: 'POST', body: values }); location.reload(); }, 'Confirm');
    return [
      card('Password', state.me.must_change_password ? h('p', { class: 'form-error' }, 'Choose your own password to continue.') : null, password),
      card('Two-step sign-in', h('p', { class: 'muted' }, state.me.mfa_enabled ? 'On. Sign-in asks for a code from your authenticator app.' : 'Off. Add a code from an authenticator app to your sign-in.'),
        h('button', { class: 'button', onclick: async () => {
          if (state.me.mfa_enabled) return toggle('disable');
          const setup = await attempt(() => api('/api/auth/mfa/setup', { method: 'POST' }));
          if (!setup) return;
          dialog('Set up your authenticator', h('div', {}, h('p', {}, 'Add this key to your authenticator app:'), h('p', { class: 'code' }, setup.secret),
            h('a', { class: 'button', href: setup.otpauth_url }, 'Open in authenticator'), ' ',
            h('button', { class: 'button primary', onclick: () => toggle('enable') }, 'Enter code')));
        } }, state.me.mfa_enabled ? 'Turn off' : 'Turn on')),
      card('Signed-in devices', h('ul', { class: 'list' }, sessions.map((s) => h('li', {},
        h('div', {}, h('b', {}, s.current ? 'This device' : s.ip_address || 'Another device'), h('small', {}, `${s.user_agent || ''} · since ${format(s.created_at, 'datetime')}`)),
        s.current ? null : h('button', { class: 'button danger', onclick: async () => {
          if (await attempt(() => api(`/api/auth/sessions/${s.id}`, { method: 'DELETE' }), 'Signed out')) location.reload();
        } }, 'Sign out'))))),
    ];
  });
}

export { card, url };
