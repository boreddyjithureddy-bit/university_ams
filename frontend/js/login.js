import { api, attempt, h, session, toast } from './core.js';

const params = new URLSearchParams(location.search);
const host = document.getElementById('login');
const reset = params.get('reset');
const error = h('p', { class: 'form-error', role: 'alert' });
const field = (label, attrs) => h('label', {}, label, h('input', { required: true, ...attrs }));

// Only return to a path on this site.
const next = () => {
  const target = new URL(params.get('next') || '/pages/dashboard.html', location.origin);
  return target.origin === location.origin ? target.pathname + target.search : '/pages/dashboard.html';
};

const form = reset
  ? h('form', {}, field('New password (12+ characters)', { type: 'password', name: 'new_password', minlength: 12, autocomplete: 'new-password' }),
    error, h('button', { class: 'button primary block' }, 'Set password'))
  : h('form', {}, field('Email', { type: 'email', name: 'email', autocomplete: 'username' }),
    field('Password', { type: 'password', name: 'password', autocomplete: 'current-password' }),
    h('label', { class: 'otp', hidden: true }, 'Authenticator code', h('input', { name: 'otp', inputmode: 'numeric', autocomplete: 'one-time-code' })),
    error, h('button', { class: 'button primary block' }, 'Sign in'),
    h('button', { class: 'link', type: 'button', onclick: async () => {
      const email = form.elements.email.value;
      if (!email) return toast('Enter your email first', 'bad');
      const out = await attempt(() => api('/api/auth/forgot-password', { method: 'POST', body: { email } }));
      if (out) toast(out.message);
    } }, 'Forgot password?'));

form.addEventListener('submit', async (event) => {
  event.preventDefault();
  error.textContent = '';
  const data = Object.fromEntries([...new FormData(form)].filter(([, v]) => v));
  try {
    if (reset) {
      await api('/api/auth/reset-password', { method: 'POST', body: { ...data, token: reset } });
      location.href = '/pages/login.html';
      return;
    }
    const out = await api('/api/auth/token', { method: 'POST', body: data });
    session.token = out.access_token;
    location.href = out.must_change_password ? '/pages/settings.html' : next();
  } catch (failure) {
    if (/authenticator/i.test(failure.message)) form.querySelector('.otp').hidden = false;
    error.textContent = failure.message;
  }
});
host.append(h('h1', {}, reset ? 'Choose a new password' : 'Sign in'), h('p', { class: 'muted' }, 'University Administration Management System'), form);
