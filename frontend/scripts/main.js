// Configuration
const CONFIG = {
  API_BASE_URL: 'http://localhost:5000',
  ENDPOINTS: {
    health: '/api/health',
    stats: '/api/stats',
    detailedSearch: '/api/detailed-search',
    patentsByCountry: '/api/Patents-by-country',
    expiringPatents: '/api/patents/expiring-soon',
    recentFilings: '/api/patents/recent-filings',
    topInventors: '/api/inventors/top-inventors',
    customQuery: '/api/custom_query'
  }
};

// API Service - handles all API calls
class APIService {
  static async get(endpoint, params = {}) {
    const url = new URL(`${CONFIG.API_BASE_URL}${endpoint}`);
    Object.entries(params).forEach(([key, value]) => {
      if (value) url.searchParams.append(key, value);
    });

    try {
      const response = await fetch(url);
      return await response.json();
    } catch (error) {
      console.error(`API Error (${endpoint}):`, error);
      throw error;
    }
  }
}

// UI Service - handles all UI updates
class UIService {
  static showLoading() {
    document.getElementById('loading').style.display = 'block';
    document.getElementById('results').innerHTML = '';
  }

  static hideLoading() {
    document.getElementById('loading').style.display = 'none';
  }

  static showError(message) {
    this.hideLoading();
    document.getElementById('results').innerHTML = 
      `<p class="no-results">Error: ${message}</p>`;
  }

  static showAPIWarning() {
    document.getElementById('results').innerHTML = 
      `<div style="background: #fff3cd; border: 1px solid #ffeaa7; padding: 15px; border-radius: 8px; margin: 20px 0;">
        <strong>⚠️ API Connection Issue</strong><br>
        Run: <code>python app.py</code>
      </div>`;
  }

  static displayTable(data, headers) {
    this.hideLoading();
    const resultsDiv = document.getElementById('results');
    
    if (!data || data.length === 0) {
      resultsDiv.innerHTML = '<p class="no-results">No results found</p>';
      return;
    }

    const headerRow = headers.map(h => `<th>${h}</th>`).join('');
    const dataRows = data.map(row => {
      const cells = headers.map(header => {
        const key = header.toLowerCase().replace(/ /g, '_');
        return `<td>${row[key] || row[header] || 'N/A'}</td>`;
      }).join('');
      return `<tr>${cells}</tr>`;
    }).join('');

    resultsDiv.innerHTML = `
      <table class="results-table">
        <thead><tr>${headerRow}</tr></thead>
        <tbody>${dataRows}</tbody>
      </table>
    `;
  }

  static updateStats(stats) {
    document.getElementById('totalCases').textContent = stats.total_cases ?? 0;
    document.getElementById('patents').textContent = stats.patents ?? 0;
    document.getElementById('trademarks').textContent = stats.trademarks ?? 0;
    document.getElementById('inventors').textContent = stats.inventors ?? 0;
  }
}

// Data Formatters
class DataFormatter {
  static formatDate(dateString) {
    return dateString ? dateString.split('T')[0] : 'N/A';
  }

  static buildCaseInfoTable(caseInfo) {
    return `
      <h4>Case Information</h4>
      <table class="results-table">
        <thead><tr>
          <th>Case Number</th>
          <th>Case Type</th>
          <th>Country</th>
          <th>Case State</th>
        </tr></thead>
        <tbody>
          <tr>
            <td>${caseInfo.case_number}</td>
            <td>${caseInfo.case_type}</td>
            <td>${caseInfo.country}</td>
            <td>${caseInfo.case_state}</td>
          </tr>
        </tbody>
      </table>
    `;
  }

  static buildUSPTOTable(d) {
    if (!d) return '';
    const inventors = Array.isArray(d.inventors) ? d.inventors.join(', ') : '—';
    return `
        <div class="result-section">
            <h4>Patent Details <span class="source-badge source-uspto">USPTO</span></h4>
            <table class="result-table">
                <tbody>
                    <tr><th>Title</th><td>${d.title || '—'}</td></tr>
                    <tr><th>Patent Number</th><td>${d.patent_number || '—'}</td></tr>
                    <tr><th>Application Number</th><td>${d.application_number || '—'}</td></tr>
                    <tr><th>Status</th><td>${d.status || '—'}</td></tr>
                    <tr><th>Filing Date</th><td>${d.filing_date || '—'}</td></tr>
                    <tr><th>Grant Date</th><td>${d.grant_date || '—'}</td></tr>
                    <tr><th>Inventors</th><td>${inventors}</td></tr>
                    <tr><th>Assignee</th><td>${d.assignee || '—'}</td></tr>
                    ${d.abstract ? `<tr><th>Abstract</th><td>${d.abstract}…</td></tr>` : ''}
                </tbody>
            </table>
        </div>
    `;
  }
  
  static buildPatentsTable(patents) {
    if (!patents.length) return '<p class="no-results">No patents found.</p>';

    const rows = patents.map(p => `
      <tr>
        <td>${p.patent_id}</td>
        <td>${p.patent_number || 'N/A'}</td>
        <td>${p.application_number || 'N/A'}</td>
        <td>${p.patent_name || 'N/A'}</td>
        <td>${p.status || 'N/A'}</td>
        <td>${p.assignee || 'N/A'}</td>
        <td>${this.formatDate(p.filing_date)}</td>
        <td>${this.formatDate(p.issue_date)}</td>
        <td>${this.formatDate(p.expiration_date)}</td>
        <td>${this.formatDate(p.priority_date)}</td>
      </tr>
    `).join('');

    return `
      <h4>Patents (${patents.length})</h4>
      <table class="results-table">
        <thead><tr>
          <th>Patent ID</th>
          <th>Patent Number</th>
          <th>Application Number</th>
          <th>Patent Name</th>
          <th>Status</th>
          <th>Assignee</th>
          <th>Filing Date</th>
          <th>Issue Date</th>
          <th>Expiration Date</th>
          <th>Priority Date</th>
        </tr></thead>
        <tbody>${rows}</tbody>
      </table>
    `;
  }

  static buildTrademarksTable(trademarks) {
    if (!trademarks.length) return '<p class="no-results">No trademarks found.</p>';

    const rows = trademarks.map(t => `
      <tr>
        <td>${t.trademark_name || 'N/A'}</td>
        <td>${t.status || 'N/A'}</td>
        <td>${t.filing_date || 'N/A'}</td>
      </tr>
    `).join('');

    return `
      <h4>Trademarks (${trademarks.length})</h4>
      <table class="results-table">
        <thead><tr>
          <th>Name</th>
          <th>Status</th>
          <th>Filing Date</th>
        </tr></thead>
        <tbody>${rows}</tbody>
      </table>
    `;
  }

  static buildInventorsTable(inventors) {
    if (!inventors.length) return '<p class="no-results">No inventors found.</p>';

    const rows = inventors.map(inv => `
      <tr>
        <td>${inv.inventor_id}</td>
        <td>${inv.inventor_name || 'N/A'}</td>
        <td>${inv.is_active ? 'Yes' : 'No'}</td>
        <td>${inv.is_lead_inventor ? 'Lead Inventor' : '—'}</td>
      </tr>
    `).join('');

    return `
      <h4>Inventors (${inventors.length})</h4>
      <table class="results-table">
        <thead><tr>
          <th>Inventor ID</th>
          <th>Name</th>
          <th>Active</th>
          <th>Lead Inventor</th>
        </tr></thead>
        <tbody>${rows}</tbody>
      </table>
    `;
  }
}

// Application Controller
class AppController {
  static async init() {
    await this.loadStats();
    await this.checkAPIHealth();
    this.setupEventListeners();
  }

  static async loadStats() {
    try {
      const stats = await APIService.get(CONFIG.ENDPOINTS.stats);
      UIService.updateStats(stats);
    } catch (error) {
      console.error('Error loading stats:', error);
    }
  }

  static async checkAPIHealth() {
    try {
      const response = await APIService.get(CONFIG.ENDPOINTS.health);
      if (response.error) {
        UIService.showAPIWarning();
      } else {
        console.log('API connected successfully:', response.message);
      }
    } catch (error) {
      console.warn('API connection failed:', error);
      UIService.showAPIWarning();
    }
  }

  static async runDetailedSearch() {
    const term = document.getElementById('detailSearch').value.trim();
    if (!term) {
        alert('Please enter a case or patent number.');
        return;
    }

    UIService.showLoading();

    try {
        const data = await APIService.get(CONFIG.ENDPOINTS.detailedSearch, { search_term: term });

        if (data.source === 'not_found') {
            UIService.hideLoading();
            document.getElementById('results').innerHTML =
                '<p class="no-results">No matching record found in University Database or USPTO.</p>';
            return;
        }

        // Build source badge
        const sourceBadge = data.source === 'university'
            ? `<span class="source-badge source-university">🎓 University Database</span>`
            : `<span class="source-badge source-uspto">🏛️ USPTO Public Database</span>`;

        let html = `<h3>Results for: <em>${term}</em> ${sourceBadge}</h3>`;

        if (data.source === 'university') {
            html += DataFormatter.buildCaseInfoTable(data.case_info);
            html += DataFormatter.buildPatentsTable(data.patents);
            html += DataFormatter.buildTrademarksTable(data.trademarks);
            html += DataFormatter.buildInventorsTable(data.inventors);
        } else {
            html += DataFormatter.buildUSPTOTable(data.uspto_data);
        }

        UIService.hideLoading();
        document.getElementById('results').innerHTML = html;

    } catch (error) {
        UIService.showError(error.message);
    }
  }
  
  static async fetchPatentsByCountry() {
    try {
      const data = await APIService.get(CONFIG.ENDPOINTS.patentsByCountry);
      UIService.displayTable(data, ['Country', 'Count']);
    } catch (error) {
      UIService.showError(error.message);
    }
  }

  static async fetchExpiringPatents() {
    try {
      const result = await APIService.get(CONFIG.ENDPOINTS.expiringPatents);
      if (result.success) {
        UIService.displayTable(result.data, ['Patent Number', 'Patent Name', 'Expiration Date', 'Status']);
      }
    } catch (error) {
      UIService.showError(error.message);
    }
  }

  static async fetchRecentFilings() {
    try {
      const result = await APIService.get(CONFIG.ENDPOINTS.recentFilings);
      if (result.success) {
        UIService.displayTable(result.data, ['Patent Number', 'Patent Name', 'Filing Date', 'Status']);
      }
    } catch (error) {
      UIService.showError(error.message);
    }
  }

  static async fetchTopInventors() {
    try {
      const result = await APIService.get(CONFIG.ENDPOINTS.topInventors);
      if (result.success) {
        UIService.displayTable(result.data, ['Inventor Name', 'Patent Count', 'Granted Patents']);
      }
    } catch (error) {
      UIService.showError(error.message);
    }
  }

  static async runCustomQuery() {
    const table = document.getElementById('tableSelect').value;
    const searchTerm = document.getElementById('searchTerm').value;
    const status = document.getElementById('statusFilter').value;

    if (!table) {
      alert('Please select a table first');
      return;
    }

    UIService.showLoading();

    try {
      const result = await APIService.get(CONFIG.ENDPOINTS.customQuery, {
        table,
        search_term: searchTerm,
        status
      });

      if (result.error) {
        alert('Error: ' + result.error);
        UIService.hideLoading();
        return;
      }

      const formatted = (result.data || []).map(r => ({
        name: r.name || r.patent_name || r.case_number || r.inventor || 'N/A',
        status: r.status || r.case_state || 'N/A',
        date: r.filing_date || r.created_at || r.updated_at || 'N/A'
      }));

      UIService.displayTable(formatted, ['Name', 'Status', 'Date']);
    } catch (error) {
      UIService.showError(error.message);
    }
  }

  static setupEventListeners() {
    // Hamburger menu
    const hamburger = document.getElementById('hamburger');
    const navbarMenu = document.getElementById('navbarMenu');

    hamburger?.addEventListener('click', () => {
      hamburger.classList.toggle('active');
      navbarMenu.classList.toggle('active');
    });

    // Close menu when clicking outside
    document.addEventListener('click', (e) => {
      if (hamburger && navbarMenu && 
          !hamburger.contains(e.target) && 
          !navbarMenu.contains(e.target)) {
        hamburger.classList.remove('active');
        navbarMenu.classList.remove('active');
      }
    });

    // Close menu when a link is clicked
    document.querySelectorAll('.navbar-menu a').forEach(link => {
      link.addEventListener('click', () => {
        hamburger?.classList.remove('active');
        navbarMenu?.classList.remove('active');
      });
    });
  }
}

// Legacy function wrappers for backward compatibility
function showLoading() { UIService.showLoading(); }
function hideLoading() { UIService.hideLoading(); }
function displayResults(data, headers) { UIService.displayTable(data, headers); }
function loadStats() { return AppController.loadStats(); }
function runDetailedSearch() { return AppController.runDetailedSearch(); }
function fetchPatentsByCountry() { return AppController.fetchPatentsByCountry(); }
function fetchExpiringPatents() { return AppController.fetchExpiringPatents(); }
function fetchRecentFilings() { return AppController.fetchRecentFilings(); }
function fetchTopInventors() { return AppController.fetchTopInventors(); }
function runCustomQuery() { return AppController.runCustomQuery(); }

// Initialize app
document.addEventListener('DOMContentLoaded', () => AppController.init());
window.onload = () => loadStats();