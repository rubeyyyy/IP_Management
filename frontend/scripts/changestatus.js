import { requestAPI } from './api.js';
import { formValues, monitorConnection, saveForm } from './common.js';

const form = document.getElementById('statusForm');
const dialog = document.getElementById('confirmModal');
const result = document.getElementById('result');
const type = form.elements.type;
const number = form.elements.number;
let pendingUpdate;

function showResult(message = '', state = '') {
  result.textContent = message;
  result.className = state ? `feedback ${state}` : 'feedback';
}

type.addEventListener('change', () => {
  document.getElementById('number-label').textContent = type.selectedOptions[0].textContent;
  number.inputMode = type.value === 'patent_id' ? 'numeric' : 'text';
});

form.addEventListener('submit', event => {
  event.preventDefault();
  if (form.hasAttribute('aria-busy') || dialog.open) return;

  pendingUpdate = formValues(form);
  if (!pendingUpdate.number || !pendingUpdate.status) {
    showResult('Enter the record number and its new status.', 'error');
    return;
  }

  showResult();
  document.getElementById('confirmMessage').textContent =
    `Update ${type.selectedOptions[0].textContent.toLowerCase()} ${pendingUpdate.number} to “${pendingUpdate.status}”?`;
  dialog.returnValue = '';
  dialog.showModal();
});

dialog.querySelector('form').addEventListener('submit', event => {
  event.preventDefault();
  const confirmed = event.submitter?.value === 'confirm';
  dialog.close();
  const body = pendingUpdate;
  pendingUpdate = undefined;
  if (!confirmed || !body) return;

  saveForm(form, async () => {
    showResult('Saving…');
    try {
      const response = await requestAPI('/change-status', { body });
      showResult(response.message, 'success');
    } catch (error) {
      showResult(error.message, 'error');
    }
  });
});

monitorConnection();
