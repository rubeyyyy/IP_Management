import { requestAPI } from './api.js';

const notice = document.getElementById('connection-status');
const message = notice.querySelector('[data-connection-message]');
const retry = notice.querySelector('button');
const serverLink = notice.querySelector('a');

export async function checkConnection() {
  retry.disabled = true;
  try {
    await requestAPI('/health');
    notice.hidden = true;
    return true;
  } catch (error) {
    message.textContent = error.message;
    serverLink.hidden = !['localhost', '127.0.0.1'].includes(location.hostname);
    notice.hidden = false;
    return false;
  } finally {
    retry.disabled = false;
  }
}

const hamburger = document.getElementById('hamburger');
const menu = document.getElementById('navbarMenu');

function setMenu(open) {
  hamburger.setAttribute('aria-expanded', String(open));
  menu.classList.toggle('active', open);
}

hamburger.addEventListener('click', () => setMenu(!menu.classList.contains('active')));
document.addEventListener('click', event => {
  if (!hamburger.contains(event.target) && !menu.contains(event.target)) setMenu(false);
});
document.addEventListener('keydown', event => {
  if (event.key === 'Escape' && menu.classList.contains('active')) {
    setMenu(false);
    hamburger.focus();
  }
});
menu.addEventListener('click', event => {
  if (event.target.closest('a')) setMenu(false);
});

export function monitorConnection(onReady) {
  async function refresh() {
    if (await checkConnection()) onReady?.();
  }

  retry.hidden = false;
  retry.addEventListener('click', refresh);
  refresh();
}

export function formValues(form) {
  return Object.fromEntries(
    [...new FormData(form)]
      .map(([field, value]) => [field, value.trim()])
      .filter(([, value]) => value !== '')
  );
}

export async function saveForm(form, callback) {
  if (form.hasAttribute('aria-busy')) return;
  const submit = form.querySelector('button[type="submit"]');
  submit.disabled = true;
  form.setAttribute('aria-busy', 'true');
  try {
    await callback();
  } finally {
    form.removeAttribute('aria-busy');
    submit.disabled = false;
  }
}
