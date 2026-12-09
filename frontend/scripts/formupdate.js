import { requestAPI } from './api.js';
import { formValues, monitorConnection, saveForm } from './common.js';

const status = document.getElementById('alert-container');
const tabList = document.querySelector('[role="tablist"]');
const tabs = [...tabList.querySelectorAll('[role="tab"]')];
const inventorEntries = document.getElementById('inventors-container');
const inventorTemplate = document.getElementById('inventor-template');
const optionRequests = new Map();

const routes = {
  'case-form': { path: '/AddCases', message: 'Case saved', invalidate: '/cases' },
  'patent-form': { path: '/AddPatents', message: 'Patent saved', invalidate: '/patents' },
  'trademark-form': { path: '/AddTrademarks', message: 'Trademark saved' },
  'inventor-form': { path: '/patents/add-inventors', message: 'Inventors saved and linked' },
  'publication-form': { path: '/AddPublications', message: 'Publication saved' }
};

function showFeedback(message = '', className = '') {
  status.textContent = message;
  status.className = className ? `feedback ${className}` : 'feedback';
}

function loadOptions(path) {
  if (!optionRequests.has(path)) {
    const request = requestAPI(path)
      .then(result => result.data)
      .catch(error => {
        if (optionRequests.get(path) === request) optionRequests.delete(path);
        throw error;
      });
    optionRequests.set(path, request);
  }
  return optionRequests.get(path);
}

async function populateOptions(tab, showError = true) {
  const panel = tab.getAttribute('aria-controls');
  const usesCases = ['patents-tab', 'trademarks-tab'].includes(panel);
  const usesPatents = ['inventors-tab', 'publications-tab'].includes(panel);
  try {
    if (usesCases) {
      const cases = await loadOptions('/cases');
      document.getElementById('case-options').replaceChildren(...cases
        .filter(record => record.case_number)
        .map(record => new Option(record.country ?? '', record.case_number)));
    }
    if (usesPatents) {
      const patents = await loadOptions('/patents');
      const select = document.querySelector(`#${panel} .patent-selector`);
      const selection = select.value;
      select.replaceChildren(new Option(patents.length ? 'Select a patent' : 'No patents available', ''), ...patents.map(patent => {
        const label = [
          patent.patent_number || patent.application_number,
          patent.patent_name,
          patent.case_number,
          'ID ' + patent.patent_id
        ].filter(Boolean).join(' · ');
        return new Option(label, patent.patent_id);
      }));
      select.value = [...select.options].some(option => option.value === selection) ? selection : '';
    }
  } catch (error) {
    if (showError && tab.getAttribute('aria-selected') === 'true') showFeedback(error.message, 'error');
  }
}

function activateTab(selected, focus = false) {
  for (const tab of tabs) {
    const active = tab === selected;
    tab.setAttribute('aria-selected', String(active));
    tab.tabIndex = active ? 0 : -1;
    document.getElementById(tab.getAttribute('aria-controls')).hidden = !active;
  }
  if (focus) selected.focus();
  showFeedback();
  populateOptions(selected);
}

tabList.addEventListener('click', event => {
  const tab = event.target.closest('[role="tab"]');
  if (tab) activateTab(tab);
});

tabList.addEventListener('keydown', event => {
  const index = tabs.indexOf(event.target);
  if (index < 0) return;
  const targets = {
    ArrowLeft: (index + tabs.length - 1) % tabs.length,
    ArrowRight: (index + 1) % tabs.length,
    Home: 0,
    End: tabs.length - 1
  };
  if (!Object.hasOwn(targets, event.key)) return;
  event.preventDefault();
  activateTab(tabs[targets[event.key]], true);
});

function addInventor(focus = false) {
  inventorEntries.append(inventorTemplate.content.cloneNode(true));
  if (focus) inventorEntries.lastElementChild.querySelector('[name="inventor_name"]').focus();
}

const addButton = document.querySelector('[data-add-inventor]');
addButton.addEventListener('click', () => addInventor(true));
inventorEntries.addEventListener('click', event => {
  const button = event.target.closest('.remove-inventor');
  if (!button || inventorEntries.children.length < 2) return;
  button.closest('fieldset').remove();
  addButton.focus();
});

function entryValues(form) {
  if (form.id !== 'inventor-form') return formValues(form);

  return {
    patent_id: Number(form.elements.patent_id.value),
    inventors: [...inventorEntries.children].map(entry => ({
      inventor_name: entry.querySelector('[name="inventor_name"]').value.trim(),
      email: entry.querySelector('[name="email"]').value.trim() || null,
      is_lead_inventor: entry.querySelector('[name="is_lead_inventor"]').checked
    }))
  };
}

for (const [id, { path, message, invalidate }] of Object.entries(routes)) {
  const form = document.getElementById(id);

  form.addEventListener('reset', () => {
    if (id === 'inventor-form') {
      inventorEntries.replaceChildren();
      addInventor();
    }
    if (!form.closest('[role="tabpanel"]').hidden) showFeedback();
  });

  form.addEventListener('submit', event => {
    event.preventDefault();
    saveForm(form, async () => {
      const panel = form.closest('[role="tabpanel"]');
      const body = entryValues(form);
      showFeedback('Saving…');
      try {
        await requestAPI(path, { body });
        optionRequests.delete(invalidate);
        form.reset();
        if (!panel.hidden) showFeedback(message, 'success');
      } catch (error) {
        if (!panel.hidden) showFeedback(error.message, 'error');
      }
    });
  });
}

addInventor();
monitorConnection(() => populateOptions(tabs.find(tab => tab.getAttribute('aria-selected') === 'true'), false));
