import { requestAPI } from './api.js';
import { formValues, monitorConnection } from './common.js';

const results = document.getElementById('results');
const loading = document.getElementById('loading');
const exportActions = document.getElementById('export-actions');
const exportStatus = document.getElementById('export-status');
const exportTypes = {
  csv: 'text/csv',
  pdf: 'application/pdf',
  xlsx: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
};

let activeQuery;
let currentExport;

exportActions.addEventListener('click', async event => {
  const format = event.target.closest('[data-export]')?.dataset.export;
  const report = currentExport;
  if (!format || !report?.tables.length) return;

  const buttons = [...exportActions.querySelectorAll('button')];
  buttons.forEach(button => { button.disabled = true; });
  exportStatus.className = 'feedback';
  exportStatus.textContent = 'Preparing download…';
  try {
    const file = await requestAPI('/exports/' + format, { body: report, downloadType: exportTypes[format] });
    const url = URL.createObjectURL(file);
    const link = document.createElement('a');
    const basename = report.title.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '').slice(0, 100);
    link.href = url;
    link.download = `${basename || 'portfolio-results'}.${format}`;
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
    if (report === currentExport) exportStatus.textContent = 'Download ready.';
  } catch (error) {
    if (report === currentExport) {
      exportStatus.className = 'feedback error';
      exportStatus.textContent = error.message;
    }
  } finally {
    buttons.forEach(button => { button.disabled = false; });
  }
});

function element(tag, text, className) {
  const node = document.createElement(tag);
  node.textContent = text;
  if (className) node.className = className;
  return node;
}

function formatDate(value) {
  return value ? value.split('T')[0] : null;
}

function displayTable(container, heading, headers, rows) {
  if (heading) container.append(element('h3', heading));
  if (!rows.length) {
    container.append(element('p', 'No results found.', 'empty-state'));
    return;
  }

  currentExport.tables.push({ heading, headers, rows });

  const table = element('table', '', 'results-table');
  const header = table.createTHead().insertRow();
  headers.forEach(label => {
    const cell = element('th', label);
    cell.scope = 'col';
    header.append(cell);
  });
  const body = table.createTBody();
  rows.forEach(values => {
    const row = body.insertRow();
    values.forEach((value, index) => {
      const cell = row.insertCell();
      cell.textContent = value === '' || value == null ? 'N/A' : value;
      if (['Patent Name', 'Notes'].includes(headers[index])) cell.classList.add('wrapped-cell');
    });
  });
  const scroller = element('div', '', 'table-scroll');
  scroller.tabIndex = 0;
  scroller.setAttribute('role', 'region');
  scroller.setAttribute('aria-label', heading || 'Results table');
  scroller.append(table);
  container.append(scroller);
}

async function fetchResults(path, render, { params, title } = {}) {
  activeQuery?.abort();
  const query = new AbortController();
  activeQuery = query;
  currentExport = { title, tables: [] };
  exportActions.hidden = true;
  exportStatus.textContent = '';
  loading.hidden = false;
  results.setAttribute('aria-busy', 'true');
  results.replaceChildren();
  try {
    const data = await requestAPI(path, { params, signal: query.signal });
    if (!query.signal.aborted) {
      render(data);
      exportActions.hidden = currentExport.tables.length === 0;
    }
  } catch (error) {
    if (!query.signal.aborted) results.append(element('p', error.message, 'feedback error'));
  } finally {
    if (activeQuery === query) {
      loading.hidden = true;
      results.removeAttribute('aria-busy');
      activeQuery = undefined;
    }
  }
}

async function loadStats() {
  const status = document.getElementById('dashboard-status');
  status.textContent = '';
  try {
    const stats = await requestAPI('/stats');
    const cards = { totalCases: 'total_cases', patents: 'patents', trademarks: 'trademarks', inventors: 'inventors' };
    Object.entries(cards).forEach(([id, key]) => {
      document.getElementById(id).textContent = stats[key];
    });
  } catch (error) {
    status.textContent = error.message;
  }
}

function fetchPatentsByCountry() {
  return fetchResults('/Patents-by-country', rows => {
    displayTable(results, 'Patents by Country', ['Country', 'Count'], rows.map(row => [row.country, row.count]));
  }, { title: 'Patents by Country' });
}

function showReport(path, heading) {
  return fetchResults(path, ({ columns, data }) => {
    displayTable(results, heading, columns, data.map(row => columns.map(key => row[key])));
  }, { title: heading });
}

function showCase(data) {
  const current = data.case_info;
  displayTable(results, 'Case Information', ['Case Number', 'Case Type', 'Country', 'Case State'],
    [[current.case_number, current.case_type, current.country, current.case_state]]);
  displayTable(results, 'Patents',
    ['Patent ID', 'Patent Number', 'Application Number', 'Patent Name', 'Status', 'Assignee', 'Filing Date', 'Issue Date', 'Expiration Date', 'Priority Date'],
    data.patents.map(p => [p.patent_id, p.patent_number, p.application_number, p.patent_name, p.status, p.assignee,
      formatDate(p.filing_date), formatDate(p.issue_date), formatDate(p.expiration_date), formatDate(p.priority_date)]));
  displayTable(results, 'Trademarks', ['Name', 'Status', 'Filing Date'],
    data.trademarks.map(t => [t.trademark_name, t.status, formatDate(t.filing_date)]));
  displayTable(results, 'Publications', ['Publication Number', 'Publication Date', 'Type', 'Patent ID'],
    data.publications.map(p => [p.publication_number, formatDate(p.publication_date), p.publication_type, p.patent_id]));
  displayTable(results, 'Inventors', ['Inventor ID', 'Name', 'Active', 'Role'],
    data.inventors.map(i => [i.inventor_id, i.inventor_name, i.is_active ? 'Yes' : 'No', i.is_lead_inventor ? 'Lead Inventor' : 'Inventor']));
}

function showExternalPatent(patent) {
  displayTable(results, 'Patent Details', ['Field', 'Value'], [
    ['Title', patent.title],
    ['Patent Number', patent.patent_number],
    ['Application Number', patent.application_number],
    ['Status', patent.status],
    ['Filing Date', patent.filing_date],
    ['Grant Date', patent.grant_date],
    ['Inventors', patent.inventors?.join(', ')],
    ['Recorded Assignees', patent.assignee]
  ]);
}

function showPatentCenterLookup(term, message) {
  const section = element('section', '', 'external-lookup');
  section.append(
    element('h3', 'Search USPTO Patent Center'),
    element('p', message, 'feedback'),
    element('p', 'In Patent Center, choose Application # or Patent # and enter the number below.')
  );

  const number = element('input', '', 'form-control');
  number.value = term;
  number.readOnly = true;
  number.setAttribute('aria-label', 'Number to search in USPTO Patent Center');

  const copy = element('button', 'Copy Number', 'button button-secondary');
  copy.type = 'button';
  const feedback = element('p', '', 'feedback');
  feedback.setAttribute('role', 'status');
  copy.addEventListener('click', async () => {
    try {
      await navigator.clipboard.writeText(number.value);
      feedback.textContent = 'Number copied.';
    } catch {
      number.focus();
      number.select();
      feedback.textContent = 'Number selected. Use your device’s copy command.';
    }
  });

  const link = element('a', 'Open Patent Center', 'button button-primary');
  link.href = 'https://patentcenter.uspto.gov/';
  link.target = '_blank';
  link.rel = 'noopener noreferrer';
  const actions = element('div', '', 'external-lookup-actions');
  actions.append(number, copy, link);
  section.append(actions, feedback);
  results.append(section);
}

function runDetailedSearch(searchTerm) {
  const term = searchTerm.trim();
  if (!term) return;
  return fetchResults('/detailed-search', data => {
    if (data.source === 'multiple_cases') {
      results.append(element('h3', 'Matching cases'));
      currentExport.tables.push({
        heading: 'Matching Cases',
        headers: ['Case Number', 'Country', 'Case Type', 'Case State'],
        rows: data.cases.map(item => [item.case_number, item.country, item.case_type, item.case_state])
      });
      const list = element('ul', '', 'matching-cases');
      data.cases.forEach(item => {
        const entry = element('li', '');
        const button = element('button', [item.case_number, item.country, item.case_type].filter(Boolean).join(' · '), 'button button-secondary');
        button.type = 'button';
        button.addEventListener('click', () => runDetailedSearch(item.case_number));
        entry.append(button);
        list.append(entry);
      });
      results.append(list);
    } else if (data.source === 'university') {
      results.append(element('h3', 'University Database · ' + term));
      showCase(data);
    } else if (data.source === 'uspto') {
      results.append(element('h3', 'USPTO Open Data Portal · ' + term));
      showExternalPatent(data.uspto_data);
    } else if (data.source === 'uspto_unavailable') {
      showPatentCenterLookup(term, 'No local match. The automatic USPTO lookup is currently unavailable.');
    } else {
      const message = data.uspto_checked
        ? 'No matching record found in the university database or USPTO.'
        : 'No matching record found in the university database.';
      showPatentCenterLookup(term, message);
    }
  }, { params: { search_term: term }, title: `Search Results – ${term}` });
}

const reports = {
  expiring: () => showReport('/patents/expiring-soon', 'Expiring Soon'),
  countries: fetchPatentsByCountry,
  inventors: () => showReport('/inventors/top-inventors', 'Top Inventors'),
  recent: () => showReport('/patents/recent-filings', 'Recent Filings')
};

document.getElementById('reports').addEventListener('click', event => {
  const button = event.target.closest('[data-report]');
  if (button) reports[button.dataset.report]();
});

function inventorRole(lead) {
  return lead ? 'Lead Inventor' : 'Inventor';
}

function runInventorSearch(name) {
  return fetchResults('/inventors/search', ({ inventors, patents, publications, patent_inventors }) => {
    displayTable(results, 'Matching Inventors', ['Inventor ID', 'Name', 'Active', 'Patent Count'],
      inventors.map(i => [i.inventor_id, i.inventor_name, i.is_active ? 'Yes' : 'No', i.patent_count]));
    if (!inventors.length) return;

    displayTable(results, 'Linked Patents', [
      'Inventor ID', 'Inventor Name', 'Role', 'Patent ID', 'Patent Number', 'Application Number',
      'Patent Name', 'Status', 'Assignee', 'Case Number', 'Sub Case', 'Case Type', 'Country', 'Case State',
      'Filing Date', 'Issue Date', 'Expiration Date', 'Priority Date', 'Due Date', 'Publication Date', 'Notes'
    ], patents.map(p => [
      p.inventor_id, p.inventor_name, inventorRole(p.is_lead_inventor), p.patent_id,
      p.patent_number, p.application_number, p.patent_name, p.status, p.assignee,
      p.case_number, p.sub_case, p.case_type, p.country, p.case_state,
      formatDate(p.filing_date), formatDate(p.issue_date), formatDate(p.expiration_date),
      formatDate(p.priority_date), formatDate(p.due_date), formatDate(p.publication_date), p.notes
    ]));

    if (patents.length) {
      displayTable(results, 'Publications', ['Patent ID', 'Publication Number', 'Publication Date', 'Type'],
        publications.map(p => [p.patent_id, p.publication_number, formatDate(p.publication_date), p.publication_type]));
      displayTable(results, 'Patent Inventors', ['Patent ID', 'Inventor ID', 'Inventor Name', 'Role', 'Order'],
        patent_inventors.map(i => [i.patent_id, i.inventor_id, i.inventor_name, inventorRole(i.is_lead_inventor), i.inventor_order]));
    }
  }, { params: { name }, title: `Inventor Search – ${name}` });
}

document.getElementById('detail-mode').addEventListener('change', event => {
  document.getElementById('detail-term-label').textContent = event.target.selectedOptions[0].textContent;
});

document.getElementById('detail-search-form').addEventListener('submit', event => {
  event.preventDefault();
  const { mode, search_term } = formValues(event.currentTarget);
  if (!search_term) return;
  if (mode === 'inventor') runInventorSearch(search_term);
  else runDetailedSearch(search_term);
});

const searchColumns = {
  patents: [
    ['Patent Name', 'patent_name'], ['Patent Number', 'patent_number'],
    ['Application Number', 'application_number'], ['Status', 'status'], ['Filing Date', 'filing_date']
  ],
  trademarks: [
    ['Trademark Name', 'trademark_name'], ['Registration Number', 'registration_number'],
    ['Application Number', 'application_number'], ['Status', 'status'], ['Filing Date', 'filing_date']
  ],
  cases: [
    ['Case Number', 'case_number'], ['Case Type', 'case_type'],
    ['Country', 'country'], ['Status', 'case_state']
  ]
};

document.getElementById('custom-search-form').addEventListener('submit', event => {
  event.preventDefault();
  const params = formValues(event.currentTarget);
  const columns = searchColumns[params.table];
  if (!columns) return;

  const title = [params.status, params.table, params.search_term].filter(Boolean).join(' – ');
  fetchResults('/custom_query', ({ data }) => {
    displayTable(results, 'Custom Search Results', columns.map(([label]) => label),
      data.map(row => columns.map(([, key]) => key === 'filing_date' ? formatDate(row[key]) : row[key])));
  }, { params, title });
});

monitorConnection(loadStats);
