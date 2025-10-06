// Sample data to simulate database responses
        const sampleData = {
            activePatents: [
                { patent_name: "Advanced AI Algorithm", status: "Active", filing_date: "2023-01-15", inventor: "Dr. Smith" },
                { patent_name: "Quantum Computing Method", status: "Active", filing_date: "2023-03-22", inventor: "Prof. Johnson" },
                { patent_name: "Blockchain Security", status: "Active", filing_date: "2023-05-10", inventor: "Jane Doe" }
            ],
           
           
            
            topInventors: [
                { inventor_name: "Dr. Smith", patent_count: 12, active_patents: 8 },
                { inventor_name: "Prof. Johnson", patent_count: 9, active_patents: 7 },
                { inventor_name: "Jane Doe", patent_count: 7, active_patents: 5 }
            ]
        };

        function showLoading() {
            document.getElementById('loading').style.display = 'block';
            document.getElementById('results').innerHTML = '';
        }

        function hideLoading() {
            document.getElementById('loading').style.display = 'none';
        }

        function displayResults(data, headers) {
            hideLoading();
            const resultsDiv = document.getElementById('results');
            
            if (!data || data.length === 0) {
                resultsDiv.innerHTML = '<p class="no-results">No results found</p>';
                return;
            }

            let html = '<table class="results-table"><thead><tr>';
            headers.forEach(header => {
                html += `<th>${header}</th>`;
            });
            html += '</tr></thead><tbody>';

            data.forEach(row => {
                html += '<tr>';
                headers.forEach(header => {
                    const key = header.toLowerCase().replace(/ /g, '_');
                    html += `<td>${row[key] || row[header] || 'N/A'}</td>`;
                });
                html += '</tr>';
            });

            html += '</tbody></table>';
            resultsDiv.innerHTML = html;
        }

        function runPresetQuery(queryType) {
            showLoading();
            
            // Simulate API delay
            setTimeout(() => {
                switch(queryType) {
                    case 'activePatents':
                        displayResults(sampleData.activePatents, ['Patent Name', 'Status', 'Filing Date', 'Inventor']);
                        break;
                    
                    case 'topInventors':
                        displayResults(sampleData.topInventors, ['Inventor Name', 'Patent Count', 'Active Patents']);
                        break;
                    case 'pendingCases':
                        displayResults([
                            { case_number: "IP-2024-003", assignee: "TechCorp", status: "Pending", filed_date: "2024-07-10" },
                            { case_number: "IP-2024-004", assignee: "InnovateInc", status: "Under Review", filed_date: "2024-06-25" }
                        ], ['Case Number', 'Assignee', 'Status', 'Filed Date']);
                        break;
                }
            }, 1000);
        }


        function runSQLQuery() {
            const sqlQuery = document.getElementById('sqlQuery').value.trim();
            
            if (!sqlQuery) {
                alert('Please enter a SQL query');
                return;
            }

            showLoading();
            
            // Simulate SQL execution
            setTimeout(() => {
                const mockResults = [
                    { column1: 'Result 1', column2: 'Data A', column3: '2024-01-01' },
                    { column1: 'Result 2', column2: 'Data B', column3: '2024-01-02' }
                ];
                
                displayResults(mockResults, ['Column 1', 'Column 2', 'Column 3']);
            }, 1500);
        }

        // Initialize the application
        document.addEventListener('DOMContentLoaded', function() {
            // Load real statistics from database
            loadStatistics();
            
            // Test API connection
            apiGet('/health').then(response => {
                if (response.error) {
                    console.warn('API connection failed:', response.error);
                    document.getElementById('results').innerHTML = 
                        '<div style="background: #fff3cd; border: 1px solid #ffeaa7; padding: 15px; border-radius: 8px; margin: 20px 0;">' +
                        '<strong>⚠️ API Connection Issue</strong><br>' +
                        'Make sure your Flask backend is running on http://localhost:5000<br>' +
                        'Run: <code>python app.py</code>' +
                        '</div>';
                } else {
                    console.log('API connected successfully:', response.message);
                }
            });
        });

            async function loadStats() {
        try {
            const response = await fetch("http://localhost:5000/api/stats"); 
            const data = await response.json();

            document.getElementById('totalCases').textContent = data.total_cases ?? 0;
            document.getElementById('patents').textContent = data.patents ?? 0;
            document.getElementById('trademarks').textContent = data.trademarks ?? 0;
            document.getElementById('inventors').textContent = data.inventors ?? 0;
        } catch (error) {
            console.error("Error loading stats:", error);
        }
    }

   
async function runDetailedSearch() {
    const term = document.getElementById('detailSearch').value.trim();
    if (!term) {
        alert("Please enter a case number.");
        return;
    }

    // Show loading spinner
    document.getElementById("loading").style.display = "block";
    document.getElementById("results").innerHTML = "";

    try {
        const response = await fetch(`http://localhost:5000/api/detailed-search?search_term=${encodeURIComponent(term)}`);
        const data = await response.json();

        let html = `<h3>Results for: ${term}</h3>`; 

        if (data.case_info) {
            // Case Info Table
            html += `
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
                            <td>${data.case_info.case_number}</td>
                            <td>${data.case_info.case_type}</td>
                            <td>${data.case_info.country}</td>
                            <td>${data.case_info.case_state}</td>
                        </tr>
                    </tbody>
                </table>
            `;

            // Patents Table
            html += `<h4>Patents (${data.patents.length})</h4>`;
            if (data.patents.length) {
                html += `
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
                        <tbody>
                `;
                data.patents.forEach(p => {
                    html += `
                        <tr>
                            <td>${p.patent_id}</td>
                            <td>${p.patent_number || "N/A"}</td>
                            <td>${p.application_number || "N/A"}</td>
                            <td>${p.patent_name || "N/A"}</td>
                            <td>${p.status || "N/A"}</td>
                            <td>${p.assignee || "N/A"}</td>
                            <td>${p.filing_date ? p.filing_date.split("T")[0] : "N/A"}</td>
                            <td>${p.issue_date ? p.issue_date.split("T")[0] : "N/A"}</td>
                            <td>${p.expiration_date ? p.expiration_date.split("T")[0] : "N/A"}</td>
                            <td>${p.priority_date ? p.priority_date.split("T")[0] : "N/A"}</td>
                        </tr>
                    `;
                });
                html += `</tbody></table>`;
            } else {
                html += `<p class="no-results">No patents found.</p>`;
            }

            // Trademarks Table
            html += `<h4>Trademarks (${data.trademarks.length})</h4>`;
            if (data.trademarks.length) {
                html += `
                    <table class="results-table">
                        <thead><tr>
                            <th>Name</th>
                            <th>Status</th>
                            <th>Filing Date</th>
                        </tr></thead>
                        <tbody>
                `;
                data.trademarks.forEach(t => {
                    html += `
                        <tr>
                            <td>${t.trademark_name || "N/A"}</td>
                            <td>${t.status || "N/A"}</td>
                            <td>${t.filing_date || "N/A"}</td>
                        </tr>
                    `;
                });
                html += `</tbody></table>`;
            } else {
                html += `<p class="no-results">No trademarks found.</p>`;
            }

            // Inventors Table
            html += `<h4>Inventors (${data.inventors.length})</h4>`;
            if (data.inventors.length) {
                html += `
                    <table class="results-table">
                        <thead><tr>
                            <th>Inventor ID</th>
                            <th>Name</th>
                            <th>Active</th>
                            <th>Lead Inventor</th>
                        </tr></thead>
                        <tbody>
                `;
                data.inventors.forEach(inv => {
                    html += `
                        <tr>
                            <td>${inv.inventor_id}</td>
                            <td>${inv.inventor_name || "N/A"}</td>
                            <td>${inv.is_active ? "Yes" : "No"}</td>
                             <td>${inv.is_lead_inventor ? "Lead Inventor" : "—"}</td>
                        </tr>
                    `;
                });
                html += `</tbody></table>`;
            } else {
                html += `<p class="no-results">No inventors found.</p>`;
            }

        } else {
            html += `<p class="no-results">No matching case found.</p>`;
        }

        document.getElementById("results").innerHTML = html;
    } catch (err) {
        document.getElementById("results").innerHTML = `<p class="no-results">Error: ${err.message}</p>`;
    } finally {
        // Hide loading spinner
        document.getElementById("loading").style.display = "none";
    }
}

window.onload = () => {
    loadStats();
    //document.getElementById('detailSearch').value = "";  // clears search box on refresh
};

//patents by country
async function fetchPatentsByCountry(queryType) {
    if (queryType === 'PatentsByCountry') {
        try {
            const response = await fetch("http://localhost:5000/api/Patents-by-country");
            const data = await response.json();

            // Format for your displayResults function
            displayResults(data, ['Country', 'Count']);
        } catch (error) {
            console.error("Error fetching Patents data:", error);
        }
    }
}
//expiring soon
async function fetchExpiringPatents() {
    try {
        const response = await fetch('http://localhost:5000/api/patents/expiring-soon');
        const result = await response.json();
        
        if (result.success) {
            displayResults(result.data, ['Patent Number', 'Patent Name', 'Expiration Date', 'Status']);
        } else {
            console.error('Error fetching expiring patents');
        }
    } catch (error) {
        console.error('Error:', error);
    }
}


async function fetchRecentFilings() {
    try {
        const response = await fetch('http://localhost:5000/api/patents/recent-filings');
        const result = await response.json();
        
        if (result.success) {
            displayResults(result.data, ['Patent Number', 'Patent Name', 'Filing Date', 'Status']);
        } else {
            console.error('Error fetching expiring patents');
        }
    } catch (error) {
        console.error('Error:', error);
    }
}



// Run custon query

async function runCustomQuery() {
    const table = document.getElementById('tableSelect').value;
    const searchTerm = document.getElementById('searchTerm').value;
    const status = document.getElementById('statusFilter').value;

    if (!table) {
        alert('Please select a table first');
        return;
    }

    showLoading();

    try {
        const url = new URL("http://localhost:5000/api/custom_query");
        url.searchParams.append("table", table);
        if (searchTerm) url.searchParams.append("search_term", searchTerm);
        if (status) url.searchParams.append("status", status);

        const response = await fetch(url);
        const result = await response.json();

        if (result.error) {
            alert("Error: " + result.error);
            hideLoading();
            return;
        }

        // Extract rows and columns from API response
        const rows = result.data || [];
        const columns = result.columns || [];

        // Reformat to your displayResults format
        const formatted = rows.map(r => {
            return {
                name: r.name || r.patent_name || r.case_number || r.inventor || "N/A",
                status: r.status || r.case_state || "N/A",
                date: r.filing_date || r.created_at || r.updated_at || "N/A"
            };
        });

        displayResults(formatted, ['Name', 'Status', 'Date']);
    } catch (err) {
        console.error("Error:", err);
        alert("Something went wrong. Check console.");
    } finally {
        hideLoading();
    }
}


// Hamburger menu toggle
        const hamburger = document.getElementById('hamburger');
        const navbarMenu = document.getElementById('navbarMenu');

        hamburger.addEventListener('click', () => {
            hamburger.classList.toggle('active');
            navbarMenu.classList.toggle('active');
        });

        // Close menu when clicking outside
        document.addEventListener('click', (e) => {
            if (!hamburger.contains(e.target) && !navbarMenu.contains(e.target)) {
                hamburger.classList.remove('active');
                navbarMenu.classList.remove('active');
            }
        });

        // Close menu when a link is clicked
        const navLinks = document.querySelectorAll('.navbar-menu a');
        navLinks.forEach(link => {
            link.addEventListener('click', () => {
                hamburger.classList.remove('active');
                navbarMenu.classList.remove('active');
            });
        });