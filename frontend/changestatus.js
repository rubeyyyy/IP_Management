const modal = document.getElementById('confirmModal');
    const confirmBtn = document.getElementById('confirmBtn');
    const cancelBtn = document.getElementById('cancelBtn');
    const resultDiv = document.getElementById('result');
    let pendingData = null;

    document.getElementById('statusForm').addEventListener('submit', (e) => {
      e.preventDefault();
      
      const type = document.getElementById('type').value;
      const number = document.getElementById('number').value;
      const status = document.getElementById('status').value;

      pendingData = {
        type: type,
        number: number,
        status: status
      };

      document.getElementById('confirmMessage').textContent = 
        `Are you sure you want to update this ${type} (${number}) status to "${status}"?`;
      
      modal.style.display = 'block';
      resultDiv.textContent = '';
      resultDiv.className = '';
    });

    confirmBtn.addEventListener('click', async () => {
      modal.style.display = 'none';
      
      try {
        const response = await fetch('http://localhost:5000/api/change-status', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(pendingData)
        });

        const result = await response.json();
        resultDiv.textContent = result.message;
        resultDiv.className = result.success ? 'success' : 'error';
      } catch (error) {
        resultDiv.textContent = 'Error: Could not connect to server';
        resultDiv.className = 'error';
      }
      
      pendingData = null;
    });

    cancelBtn.addEventListener('click', () => {
      modal.style.display = 'none';
      pendingData = null;
    });

    window.addEventListener('click', (e) => {
      if (e.target === modal) {
        modal.style.display = 'none';
        pendingData = null;
      }
    });