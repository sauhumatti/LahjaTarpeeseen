// Main JavaScript for Lahjakauppa Manager

document.addEventListener('DOMContentLoaded', function() {
    console.log("Initializing web manager");

    // Initialize Socket.IO if available
    if (typeof io !== 'undefined') {
        initializeSocketIO();
    }

    // Initialize server control buttons
    initializeServerControls();

    // Initialize product scraper
    initializeProductScraper();

    // Initialize database controls
    initializeDatabaseControls();

    // Initialize product refresh
    initializeProductRefresh();
});

// Helper to show alerts
function showAlert(message, type = 'info') {
    const alertsContainer = document.getElementById('alerts-container');
    if (!alertsContainer) {
        console.error("Alerts container not found");
        return;
    }
    
    const alert = document.createElement('div');
    alert.className = `alert alert-${type} alert-dismissible fade show`;
    alert.innerHTML = `
        ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert" aria-label="Close"></button>
    `;
    
    alertsContainer.appendChild(alert);
    
    // Auto-dismiss after 5 seconds
    setTimeout(() => {
        alert.classList.remove('show');
        setTimeout(() => {
            if (alertsContainer.contains(alert)) {
                alertsContainer.removeChild(alert);
            }
        }, 150);
    }, 5000);
}

// Socket.IO initialization
function initializeSocketIO() {
    const socket = io();
    console.log("Initializing Socket.IO");
    
    const consolePanel = document.getElementById('console-panel');
    if (!consolePanel) {
        console.log("Console panel not found, skipping Socket.IO setup");
        return;
    }
    
    // Clear console button
    const clearConsoleBtn = document.getElementById('clear-console');
    if (clearConsoleBtn) {
        clearConsoleBtn.addEventListener('click', function() {
            consolePanel.innerHTML = '';
        });
    }
    
    // Socket.IO event listeners
    socket.on('connect', function() {
        addConsoleMessage('Connected to server', 'info');
    });
    
    socket.on('disconnect', function() {
        addConsoleMessage('Disconnected from server', 'error');
    });
    
    socket.on('status', function(data) {
        addConsoleMessage(data.message, data.error ? 'error' : 'info');
    });
    
    socket.on('task_progress', function(data) {
        updateProgressBar(data);
    });
    
    socket.on('task_complete', function(data) {
        handleTaskComplete(data);
    });
}

// Helper to add console messages
function addConsoleMessage(message, type = 'info') {
    const consolePanel = document.getElementById('console-panel');
    if (!consolePanel) return;
    
    const line = document.createElement('div');
    line.className = `console-line console-${type}`;
    
    // Add timestamp
    const now = new Date();
    const timestamp = `[${now.getHours().toString().padStart(2, '0')}:${now.getMinutes().toString().padStart(2, '0')}:${now.getSeconds().toString().padStart(2, '0')}]`;
    
    line.innerText = `${timestamp} ${message}`;
    consolePanel.appendChild(line);
    
    // Auto-scroll to bottom
    consolePanel.scrollTop = consolePanel.scrollHeight;
}

// Update progress bar
function updateProgressBar(data) {
    const progressBar = document.querySelector('.progress-bar');
    if (!progressBar) return;
    
    const percent = Math.round((data.completed / data.total) * 100);
    progressBar.style.width = `${percent}%`;
    progressBar.setAttribute('aria-valuenow', percent);
    progressBar.textContent = `${percent}%`;
    
    // Update counters
    updateCounters(data);
}

// Update task counters
function updateCounters(data) {
    const counters = {
        'success': document.getElementById('success-count'),
        'failed': document.getElementById('failed-count'),
        'total': document.getElementById('total-count')
    };
    
    for (const [key, element] of Object.entries(counters)) {
        if (element && data[key] !== undefined) {
            element.textContent = data[key];
        }
    }
}

// Handle task completion
function handleTaskComplete(data) {
    showAlert(`Task completed: ${data.success} successful, ${data.failed} failed`, 'info');
    
    if (data.reload) {
        setTimeout(() => {
            window.location.reload();
        }, 2000);
    }
}

// Initialize server controls
function initializeServerControls() {
    const buttons = {
        'start-api': document.getElementById('start-api-btn'),
        'stop-api': document.getElementById('stop-api-btn')
    };
    
    // Add event listeners to buttons
    for (const [action, button] of Object.entries(buttons)) {
        if (button) {
            button.addEventListener('click', () => handleServerAction(action));
        }
    }
    
    // Initialize status refresh
    refreshServerStatus();
    setInterval(refreshServerStatus, 5000);
}

// Handle server actions
function handleServerAction(action) {
    // Parse the action to get server and command
    const [command, server] = action.split('-');
    if (!server || !command || server !== 'api') {
        console.error('Invalid action format:', action);
        return;
    }

    const button = document.getElementById(`${action}-btn`);
    if (button) {
        button.disabled = true;
        const originalText = button.innerHTML;
        button.innerHTML = '<span class="spinner-border spinner-border-sm" role="status" aria-hidden="true"></span> Processing...';
    }
    
    console.log(`Sending request to: /api/servers/${command}?server=${server}`);
    
    fetch(`/api/servers/${command}?server=${server}`)
        .then(response => {
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            return response.json();
        })
        .then(data => {
            if (button) {
                button.disabled = false;
                button.innerHTML = originalText;
            }
            
            if (data.status === 'success') {
                showAlert(data.message, 'success');
            } else {
                showAlert(data.message || 'Operation failed', 'danger');
            }
            
            // Update server status UI
            updateServerStatusUI(data);
            
            // Refresh status after a delay
            setTimeout(refreshServerStatus, 1000);
        })
        .catch(error => {
            if (button) {
                button.disabled = false;
                button.innerHTML = originalText;
            }
            showAlert(`Error: ${error.message}`, 'danger');
            console.error('Server action error:', error);
            refreshServerStatus();
        });
}

// Refresh server status
function refreshServerStatus() {
    fetch('/api/servers/status')
        .then(response => response.json())
        .then(updateServerStatusUI)
        .catch(error => {
            console.error('Error fetching server status:', error);
            showAlert('Failed to fetch server status', 'danger');
        });
}

// Update server status UI
function updateServerStatusUI(data) {
    // API server elements
    const statusIndicator = document.getElementById('api-status-indicator');
    const statusText = document.getElementById('api-status-text');
    const statusLink = document.getElementById('api-url-link');
    const startButton = document.getElementById('start-api-btn');
    const stopButton = document.getElementById('stop-api-btn');

    // Check if API server is running
    const running = data.api;
    const port = 8000;

    // Update status indicator and text
    if (statusIndicator && statusText) {
        // Update indicator
        statusIndicator.className = `server-status-indicator server-status-${running ? 'running' : 'stopped'}`;
        
        // Update text
        statusText.textContent = running ? 'Käynnissä' : 'Pysäytetty';
        statusText.className = `text-${running ? 'success' : 'danger'}`;
    }

    // Update URL link
    if (statusLink) {
        const url = `http://localhost:${port}`;
        if (running) {
            statusLink.href = url;
            statusLink.textContent = url;
            statusLink.classList.remove('d-none');
        } else {
            statusLink.href = '#';
            statusLink.textContent = '';
            statusLink.classList.add('d-none');
        }
    }

    // Update button states
    if (startButton) {
        startButton.disabled = running;
        if (data.status === 'error' && data.api_message) {
            startButton.title = data.api_message;
        } else {
            startButton.title = running ? 'Server is already running' : 'Start server';
        }
    }

    if (stopButton) {
        stopButton.disabled = !running;
        if (data.status === 'error' && data.api_message) {
            stopButton.title = data.api_message;
        } else {
            stopButton.title = running ? 'Stop server' : 'Server is not running';
        }
    }

    // Show any error messages
    if (data.status === 'error' || data.message) {
        const alertType = data.status === 'error' ? 'danger' :
                       data.status === 'partial' ? 'warning' : 'success';
        showAlert(data.message, alertType);
    }
}

// Initialize product scraper
function initializeProductScraper() {
    const form = document.getElementById('scraper-form');
    if (!form) return;
    
    form.addEventListener('submit', async function(e) {
        e.preventDefault();
        
        const urlInput = form.querySelector('input[name="url"]');
        if (!urlInput || !urlInput.value.trim()) {
            showAlert("Please enter a valid URL", "danger");
            return;
        }
        
        // Add to console
        if (typeof addConsoleMessage === 'function') {
            addConsoleMessage(`Processing URL: ${urlInput.value.trim()}`, 'info');
        }
        
        // Disable form and store original button state
        const submitBtn = form.querySelector('button[type="submit"]');
        const originalButtonHtml = submitBtn ? submitBtn.innerHTML : '';
        if (submitBtn) {
            submitBtn.disabled = true;
            submitBtn.innerHTML = '<span class="spinner-border spinner-border-sm" role="status" aria-hidden="true"></span> Processing...';
        }
        
        try {
            // Make API call
            if (typeof addConsoleMessage === 'function') {
                addConsoleMessage("Sending request to API server...", 'info');
            }
            
            const response = await fetch('/api/scrape_url', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({ url: urlInput.value.trim() })
            });
            
            // Check for non-200 response before trying to parse JSON
            if (!response.ok) {
                const errorText = await response.text();
                let errorMessage = `Server returned ${response.status}`;
                
                try {
                    // Try to parse error as JSON
                    const errorJson = JSON.parse(errorText);
                    errorMessage = errorJson.detail || errorJson.error || errorMessage;
                } catch (e) {
                    // If not JSON, use text response if available
                    if (errorText) errorMessage = errorText;
                }
                
                throw new Error(errorMessage);
            }

            const data = await response.json();
            
            if (data.status === "success" || data.product_info) {
                const productName = data.product_info?.name || "Unknown product";
                if (typeof addConsoleMessage === 'function') {
                    addConsoleMessage(`Successfully scraped product: ${productName}`, 'success');
                }
                showAlert(`Successfully scraped product: ${productName}`, 'success');
                urlInput.value = '';  // Clear the input
            } else {
                throw new Error(data.detail || data.error || 'Unknown error occurred');
            }
            
        } catch (error) {
            console.error('Scraping error:', error);
            if (typeof addConsoleMessage === 'function') {
                addConsoleMessage(`Error: ${error.message}`, 'error');
            }
            showAlert(`Failed to process URL: ${error.message}`, 'danger');
            
        } finally {
            // Always re-enable form with original button state
            if (submitBtn) {
                submitBtn.disabled = false;
                submitBtn.innerHTML = originalButtonHtml;
            }
        }
    });
}

// Initialize database controls
function initializeDatabaseControls() {
    // Delete product buttons
    document.querySelectorAll('[data-action="delete"]').forEach(button => {
        button.addEventListener('click', () => {
            const productId = button.dataset.productId;
            const productName = button.dataset.productName;
            
            if (confirm(`Are you sure you want to delete "${productName}"?`)) {
                deleteProduct(productId);
            }
        });
    });
}

// Delete product
function deleteProduct(productId) {
    fetch(`/api/product/${productId}`, { method: 'DELETE' })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                const row = document.querySelector(`tr[data-product-id="${productId}"]`);
                if (row) row.remove();
                showAlert('Product deleted successfully', 'success');
            } else {
                showAlert(data.message || 'Failed to delete product', 'danger');
            }
        })
        .catch(error => {
            showAlert(`Error: ${error}`, 'danger');
            console.error('Delete error:', error);
        });
}

// Initialize product refresh functionality
function initializeProductRefresh() {
    const refreshBtn = document.getElementById('refresh-all-btn');
    if (!refreshBtn) return;
    
    refreshBtn.addEventListener('click', function() {
        if (!confirm('Are you sure you want to refresh all products? This may take a while.')) return;
        
        refreshBtn.disabled = true;
        refreshBtn.innerHTML = '<span class="spinner-border spinner-border-sm" role="status" aria-hidden="true"></span> Starting...';
        
        fetch('/api/refresh', { method: 'POST' })
            .then(response => response.json())
            .then(data => {
                if (data.error) {
                    showAlert(data.error, 'danger');
                    refreshBtn.disabled = false;
                    refreshBtn.innerHTML = 'Refresh All Products';
                } else {
                    showAlert('Refresh task started', 'success');
                    refreshBtn.innerHTML = 'Processing...';
                }
            })
            .catch(error => {
                showAlert(`Error: ${error}`, 'danger');
                refreshBtn.disabled = false;
                refreshBtn.innerHTML = 'Refresh All Products';
            });
    });
}