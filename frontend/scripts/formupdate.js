        // API Configuration
        const API_BASE_URL = 'http://localhost:5000/api';

        // Show/hide tabs
        function showTab(tabName) {
            // Hide all tab contents
            document.querySelectorAll('.tab-content').forEach(tab => {
                tab.classList.remove('active');
            });
            
            // Remove active class from all tabs
            document.querySelectorAll('.tab').forEach(tab => {
                tab.classList.remove('active');
            });
            
            // Show selected tab
            document.getElementById(`${tabName}-tab`).classList.add('active');
            
            // Add active class to clicked tab
            event.target.classList.add('active');
            
            // Load cases for dropdowns if needed
            if (tabName === 'patents' || tabName === 'trademarks') {
                loadCases();
            }
        }

        // API Helper Functions
        async function apiPost(endpoint, data) {
            try {
                const response = await fetch(`${API_BASE_URL}${endpoint}`, {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                    },
                    body: JSON.stringify(data)
                });
                return await response.json();
            } catch (error) {
                return { error: error.message };
            }
        }

        async function apiGet(endpoint) {
            try {
                const response = await fetch(`${API_BASE_URL}${endpoint}`);
                return await response.json();
            } catch (error) {
                return { error: error.message };
            }
        }

        // Show alerts
        function showAlert(message, type = 'success') {
            const alertContainer = document.getElementById('alert-container');
            const alertClass = type === 'success' ? 'alert-success' : 'alert-error';
            
            alertContainer.innerHTML = `
                <div class="alert ${alertClass}">
                    ${message}
                </div>
            `;
            
            // Auto-hide after 5 seconds
            setTimeout(() => {
                alertContainer.innerHTML = '';
            }, 5000);
        }

        // Reset form
        function resetForm(formId) {
            document.getElementById(formId).reset();
            document.getElementById('alert-container').innerHTML = '';
        }

        // Load cases for dropdowns
        async function loadCases() {
            const result = await apiGet('/cases');
            
            if (result.data) {
                const patentSelect = document.getElementById('patent_case_id');
                const trademarkSelect = document.getElementById('trademark_case_id');
                
                // Clear existing options
                patentSelect.innerHTML = '<option value="">Select Case</option>';
                trademarkSelect.innerHTML = '<option value="">Select Case</option>';
                
                // Add case options
                result.data.forEach(case_ => {
                    const option = `<option value="${case_.case_id}">${case_.case_number} - ${case_.country}</option>`;
                    patentSelect.innerHTML += option;
                    trademarkSelect.innerHTML += option;
                });
            }
        }

        // Form Handlers
        document.getElementById('case-form').addEventListener('submit', async function(e) {
            e.preventDefault();
            
            const formData = new FormData(this);
            const data = Object.fromEntries(formData.entries());
            
            const result = await apiPost('/AddCases', data);
            
            if (result.success) {
                showAlert('✅ Case added successfully!');
                this.reset();
                loadCases(); // Refresh case dropdowns
            } else {
                showAlert(`❌ Error: ${result.error}`, 'error');
            }
        });

        document.getElementById('patent-form').addEventListener('submit', async function(e) {
            e.preventDefault();
            
            const formData = new FormData(this);
            const data = Object.fromEntries(formData.entries());
            
            const result = await apiPost('/AddPatents', data);
            
            if (result.success) {
                showAlert('✅ Patent added successfully!');
                this.reset();

            } else {
                showAlert(`❌ Error: ${result.error}`, 'error');
            }
        });
        document.getElementById('trademark-form').addEventListener('submit', async function(e) {
            e.preventDefault();
            
            const formData = new FormData(this);
            const data = Object.fromEntries(formData.entries());
            
            const result = await apiPost('/AddTrademarks', data);
            
            if (result.success) {
                showAlert('✅ Trademark added successfully!');
                this.reset();

            } else {
                showAlert(`❌ Error: ${result.error}`, 'error');
            }
        });


        function addInventor() {
            const container = document.getElementById("inventors-container");
            const newEntry = document.createElement("div");
            newEntry.classList.add("inventor-entry");
            newEntry.innerHTML = `
                <br>
                <input type="text" name="inventor_name[]" placeholder="Inventor Name" class="form-control" required>
                <input type="text" name="email[]" placeholder="Email" class="form-control" required>
                <input type="checkbox" name="lead_inventor[]" value="0"> Lead Inventor
            `;
            container.appendChild(newEntry);
        }
