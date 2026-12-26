// Page shell: sign-in check, navigation by access level, and the content of each page.
import { api, ask, attempt, can, download, h, loginUrl, session, state, title, toast } from './core.js';
import { recordTable, tabs } from './records.js';
import * as views from './views.js';

// permission: what a user needs to see the page in the menu (null = everyone signed in)
const NAV = [
  ['Home', [['dashboard', 'Dashboard', null], ['employee-profile', 'My profile', 'self'], ['reports', 'Reports', 'reports.read']]],
  ['University', [['university-profile', 'University profile', 'university.read'], ['hierarchy', 'Hierarchy', 'organization.read'],
    ['chancellor', 'Chancellor', 'university.read'], ['vice-chancellor', 'Vice-Chancellor', 'approve.authority'],
    ['registrar', 'Registrar', 'appointments.create'], ['deans', 'Deans', 'employees.read:wide'], ['faculties', 'Faculties', 'university.read'],
    ['departments', 'Departments', 'university.read']]],
  ['People', [['employee-directory', 'Directory', 'employees.read:wide'], ['employee-registration', 'Registration', 'employees.create'],
    ['professional-details', 'Professional details', 'professional.read'], ['recruitment', 'Recruitment', 'recruitment.read'],
    ['appointments', 'Appointments', 'appointments.read'], ['probation', 'Probation', 'appointments.read'], ['duties', 'Duties', 'duties.read']]],
  ['Service', [['attendance', 'Attendance', 'attendance.read'], ['leave', 'Leave', 'leave.read'], ['performance', 'Performance', 'performance.read'],
    ['training', 'Training', 'training.read'], ['promotions', 'Promotions', 'promotions.read'], ['transfers', 'Transfers', 'transfers.read'],
    ['disciplinary', 'Disciplinary', 'disciplinary.read'], ['grievances', 'Grievances', 'grievances.read']]],
  ['Pay and exit', [['salary', 'Salary', 'salary.read'], ['payroll', 'Payroll', 'payroll.read'], ['salary-increments', 'Increments', 'increments.read'],
    ['retirement', 'Retirement', 'retirement.read'], ['pension', 'Pension', 'pension.read'], ['employee-exit', 'Employee exit', 'retirement.read']]],
  ['System', [['permissions', 'Permissions', 'permissions.read'], ['audit-logs', 'Audit logs', 'audit.read'], ['settings', 'Settings', null]]],
];

const post = (path, body) => api(path, { method: 'POST', body });
const t = (name, options = {}) => ({ name, ...options });
const result = (heading, data) => ask(heading, [{ name: 'out', label: 'Result', kind: 'text', value: data }], async () => {}, 'Close');

const eligibility = (kind) => ({ label: 'Check eligibility', run: (record) => attempt(async () => {
  const list = await post(`/api/${kind}/${kind === 'increments' ? 'increment' : 'promotion'}_policies/${record.id}/eligibility`);
  const eligible = list.filter((x) => x.eligibility_status === 'eligible').length;
  toast(`${eligible} eligible of ${list.length} checked. See the eligibility tab.`);
}) });

const PAGES = {
  dashboard: ['Dashboard', views.dashboard],
  'university-profile': ['University profile', () => tabs([t('universities'), t('campuses'), t('offices'), t('statutory_authorities'), t('committees'), t('committee_members'), t('holiday_calendar')])],
  hierarchy: ['Organization hierarchy', () => h('div', {}, views.hierarchy(), tabs([t('organizational_units'), t('designations'), t('reporting_relationships')]))],
  chancellor: ['Chancellor', () => h('div', {}, views.figures('chancellor'), views.inbox(), tabs([t('statutory_authorities'), t('committees')]))],
  'vice-chancellor': ['Vice-Chancellor', () => h('div', {}, views.figures('vice-chancellor'), views.inbox(), tabs([t('delegation_of_powers'), t('approval_authorities'), t('approval_records')]))],
  registrar: ['Registrar', () => h('div', {}, views.figures('registrar'), views.inbox(), tabs([t('appointment_orders'), t('transfer_requests'), t('profile_correction_requests')]))],
  deans: ['Deans', () => h('div', {}, recordTable('employees', { filters: { designation: 'Dean' }, columns: ['employee_number', 'full_name', 'department_id', 'official_email', 'joining_date'], open: (r) => { location.href = `/pages/employee-profile.html?id=${r.id}`; } }), tabs([t('faculties')]))],
  faculties: ['Faculties and schools', () => tabs([t('faculties'), t('schools')])],
  departments: ['Departments', () => tabs([t('departments'), t('offices')])],
  'employee-directory': ['Employee directory', views.directory],
  'employee-profile': ['Employee profile', views.profile],
  'employee-registration': ['Employee registration', views.registration],
  'professional-details': ['Professional details', () => tabs(['employee_qualifications', 'employee_experience', 'employee_certifications', 'employee_skills', 'employee_publications', 'employee_awards', 'employee_projects', 'employee_memberships'].map((n) => t(n, { label: title(n.replace('employee_', '')) })))],
  recruitment: ['Recruitment', () => tabs([t('recruitment_notifications'), t('vacancies', { actions: [{ label: 'Build merit list', run: (r) => attempt(async () => {
    const list = await post(`/api/recruitment/vacancies/${r.id}/merit-list`);
    result('Merit list', list.map((x) => `${x.rank}. ${x.application_number} — ${x.marks} (${x.result_status})`).join('\n'));
  }) }] }), t('persons', { label: 'Candidate persons' }), t('recruitment_candidates'), t('job_applications'), t('selection_committees'), t('interview_records'), t('selection_results')])],
  appointments: ['Appointments', () => tabs([t('appointment_orders', { actions: [{ label: 'Record joining', when: (r) => r.status === 'approved' && can('appointments.create'), run: (r, done) => ask('Record joining', [
    { name: 'employee_number', label: 'Employee ID', required: true }, { name: 'joining_date', label: 'Joining date', kind: 'date', required: true }, { name: 'official_email', label: 'Official email', kind: 'email' },
  ], async (values) => { await post(`/api/appointments/appointment_orders/${r.id}/join`, values); toast('Employee record created'); done(); }) }] }), t('employee_joinings'), t('employment_contracts')])],
  probation: ['Probation and confirmation', () => tabs([t('probation_records')])],
  duties: ['Duties and responsibilities', () => tabs([t('employee_duty_assignments', { label: 'Assignments' }), t('duty_master', { label: 'Duty master' }), t('responsibility_categories')])],
  permissions: ['Permissions and authority', () => tabs([{ name: 'logins', label: 'Logins and access', render: views.users }, { name: 'levels', label: 'Access levels', render: views.roles }, t('approval_workflows'), t('approval_authorities'), t('delegation_of_powers'), t('approval_records')])],
  attendance: ['Attendance', () => tabs([t('employee_attendance', { label: 'Attendance' }), t('attendance_corrections', { label: 'Corrections' }), t('overtime_records', { label: 'Overtime' })])],
  leave: ['Leave', () => tabs([t('leave_applications', { label: 'Applications' }), t('employee_leave_balances', { label: 'Balances' }), t('leave_types'), t('holiday_calendar'), t('leave_approvals', { label: 'Approval history' })])],
  salary: ['Salary', () => tabs([t('employee_salary', { label: 'Salaries' }), t('salary_structures'), t('salary_components'), t('employee_allowances', { label: 'Allowances' }), t('employee_deductions', { label: 'Deductions' }), t('salary_revisions', { label: 'Revision history' }), t('salary_arrears', { label: 'Arrears' })])],
  payroll: ['Payroll and salary slips', () => tabs([
    t('payroll', { label: 'Monthly payroll', toolbar: can('payroll.create') ? [{ label: 'Run payroll', run: (reload) => ask('Run payroll', [
      { name: 'month', label: 'Month (1–12)', kind: 'number', required: true, value: new Date().getMonth() + 1 }, { name: 'year', label: 'Year', kind: 'number', required: true, value: new Date().getFullYear() },
    ], async (v) => { const out = await post('/api/payroll/run', { month: Number(v.month), year: Number(v.year) }); toast(`Calculated ${out.employees} employees`); reload(); }, 'Calculate') }] : [],
    actions: [{ label: 'Mark as paid', when: (r) => r.status === 'approved' && can('payroll.update'), run: (r, done) => ask('Record bank payment', [
      { name: 'payment_date', label: 'Payment date', kind: 'date', required: true }, { name: 'reference', label: 'Bank reference', required: true },
    ], async (v) => { await post(`/api/payroll/${r.id}/pay`, v); done(); }) }] }),
    t('salary_slips', { actions: [{ label: 'Download PDF', when: () => can('payroll.download'), run: (r) => attempt(() => download(`/api/payroll/salary_slips/${r.id}/pdf`, `${r.slip_number}.pdf`)) }] }),
    t('payroll_details', { label: 'Pay lines', columns: ['employee_id', 'payroll_id', 'basic_pay', 'allowances', 'deductions', 'gross_pay', 'net_pay'] }),
    t('bank_payment_records', { label: 'Bank payments' })])],
  'salary-increments': ['Salary increments', () => tabs([t('increment_proposals', { label: 'Proposals' }), t('increment_policies', { label: 'Policies', actions: [eligibility('increments'), { label: 'Create proposals', when: () => can('increments.create'), run: (r) => attempt(async () => {
    const out = await post(`/api/increments/increment_policies/${r.id}/propose`);
    toast(`${out.created} proposals created`);
  }) }] }), t('increment_eligibility', { label: 'Eligibility' }), t('increment_approvals', { label: 'Approval history' })])],
  promotions: ['Promotions', () => tabs([t('promotion_proposals', { label: 'Proposals' }), t('promotion_policies', { label: 'Policies', actions: [eligibility('promotions')] }), t('promotion_eligibility', { label: 'Eligibility' }), t('promotion_committee_records', { label: 'Committee' }), t('promotion_orders', { label: 'Orders' }), t('designation_history')])],
  transfers: ['Transfers', () => tabs([t('transfer_requests', { label: 'Requests' }), t('transfer_orders', { label: 'Orders' })])],
  performance: ['Performance appraisal', () => tabs([t('employee_appraisals', { label: 'Appraisals', actions: [{ label: 'Acknowledge', when: (r) => r.status === 'approved' && r.employee_id === state.me.employee_id && !r.acknowledged_at, run: async (r, done) => {
    if (await attempt(() => post(`/api/performance/employee_appraisals/${r.id}/acknowledge`), 'Acknowledged')) done();
  } }] }), t('appraisal_cycles', { label: 'Cycles' }), t('appraisal_criteria', { label: 'Criteria' }), t('appraisal_scores', { label: 'Scores' })])],
  training: ['Training and development', () => tabs([t('training_programs', { label: 'Programs' }), t('employee_training', { label: 'Enrolments' }), t('professional_development')])],
  disciplinary: ['Disciplinary cases', () => tabs([t('employee_disciplinary_records', { label: 'Cases' }), t('employee_inquiries', { label: 'Inquiries' })])],
  grievances: ['Grievances', () => tabs([t('employee_grievances', { label: 'Grievances' }), t('grievance_resolutions', { label: 'Resolutions' })])],
  retirement: ['Retirement', () => tabs([t('retirement_eligibility', { label: 'Upcoming', toolbar: can('retirement.create') ? [{ label: 'Refresh dates', run: (reload) => attempt(async () => { await post('/api/retirement/refresh'); reload(); }, 'Retirement dates updated') }] : [],
    actions: [{ label: 'Benefit estimate', when: () => can('retirement.verify'), run: (r) => attempt(async () => {
      const s = await api(`/api/retirement/settlement/${r.employee_id}`);
      result('Benefit estimate', Object.entries(s).map(([k, v]) => `${title(k)}: ${v}`).join('\n'));
    }) }] }), t('retirement_cases', { label: 'Cases' }), t('retirement_clearances', { label: 'Clearances' })])],
  pension: ['Pension and benefits', () => tabs([t('pension_records', { label: 'Pension' }), t('gratuity_records', { label: 'Gratuity' }), t('provident_fund_records', { label: 'Provident fund' })])],
  'employee-exit': ['Employee exit', () => tabs([t('employee_exit_records', { label: 'Exits' }), t('final_settlements', { label: 'Final settlements' })])],
  reports: ['Reports', views.reportsView],
  settings: ['Settings and account security', () => tabs([{ name: 'security', label: 'Account security', render: views.security },
    ...(can('settings.read') ? [t('system_settings', { label: 'University rules' }), t('data_retention_policies'), t('document_categories')] : [])])],
  'audit-logs': ['Audit logs', () => tabs([t('audit_logs', { label: 'Changes' }), t('access_audit_logs', { label: 'Access' }), t('login_history', { label: 'Sign-ins' })])],
};

function visible(permission) {
  if (!permission) return true;
  if (permission === 'self') return Boolean(state.me.employee_id);
  const [code, reach] = permission.split(':');
  if (reach === 'wide') return Boolean(state.me.scopes[code]) && state.me.scopes[code] !== 'self';
  return can(code);
}

async function start() {
  const page = document.body.dataset.page;
  if (!session.token) { location.href = loginUrl(); return; }
  state.me = await api('/api/auth/me');
  if (state.me.must_change_password && page !== 'settings') { location.href = '/pages/settings.html'; return; }
  state.meta = state.me.must_change_password ? {} : await api('/api/meta');
  state.metaReady = Promise.resolve();
  const [heading, render] = PAGES[page] || PAGES.dashboard;
  document.title = `${heading} · University AMS`;

  const sidebar = h('nav', { class: 'sidebar', 'aria-label': 'Main' },
    h('a', { class: 'brand', href: '/pages/dashboard.html' }, h('img', { src: '/assets/logo.svg', alt: '' }), h('span', {}, 'University AMS', h('small', {}, 'Administration'))),
    NAV.map(([group, links]) => {
      const allowed = links.filter((l) => visible(l[2]));
      return allowed.length ? [h('p', {}, group), allowed.map(([key, label]) => h('a', { href: `/pages/${key}.html`, 'aria-current': key === page ? 'page' : null }, label))] : null;
    }));
  const menu = h('button', { class: 'menu-button', 'aria-label': 'Menu', 'aria-expanded': 'false', onclick: () => {
    menu.setAttribute('aria-expanded', document.body.classList.toggle('nav-open'));
  } }, '☰');
  const content = h('main', {}, h('header', { class: 'topbar' }, menu, h('h1', {}, heading), h('span', { class: 'spacer' }),
    h('div', { class: 'who' }, h('b', {}, state.me.email), h('small', {}, state.me.roles.join(', '))),
    h('button', { class: 'button', onclick: async () => {
      await api('/api/auth/logout', { method: 'POST' }).catch(() => {});
      session.token = null;
      location.href = '/pages/login.html';
    } }, 'Sign out')));
  document.getElementById('app').replaceChildren(sidebar, content);
  content.querySelector('h1').setAttribute('tabindex', '-1');
  sidebar.querySelector('[aria-current]')?.scrollIntoView({ block: 'center' });
  try {
    content.append(render());
  } catch (error) {
    content.append(h('section', { class: 'card empty' }, 'Your access level cannot open this page.'));
  }
}

start().catch((error) => { document.getElementById('app').textContent = error.message; });
