// Initialize Socket.IO connection
const socket = io();

// Function to add a message to the console panel
function addConsoleMessage(message, type = 'info') {
    const consolePanel = document.getElementById('console-panel');
    if (!consolePanel) {
        console.warn('Console panel not found in DOM');
        return;
    }

    const logEntry = document.createElement('div');
    logEntry.className = `log-entry log-${type}`;
    
    // Format timestamp
    const timestamp = new Date().toLocaleTimeString();
    
    // Create log content with timestamp
    logEntry.innerHTML = `<span class="log-time">[${timestamp}]</span> ${message}`;
    
    // Add to console
    consolePanel.appendChild(logEntry);
    
    // Auto-scroll to bottom
    consolePanel.scrollTop = consolePanel.scrollHeight;
    
    // Limit number of messages (optional)
    while (consolePanel.children.length > 1000) {
        consolePanel.removeChild(consolePanel.firstChild);
    }
}

// Listen for log messages from server
socket.on('log_message', function(data) {
    let messageType = 'info';
    if (data.type === 'stderr') {
        messageType = 'error';
    } else if (data.message && (
        data.message.toLowerCase().includes('warning') ||
        data.message.toLowerCase().includes('warn')
    )) {
        messageType = 'warning';
    }
    
    addConsoleMessage(data.message, messageType);
});

// Function to clear the console
function clearConsole() {
    const consolePanel = document.getElementById('console-panel');
    if (consolePanel) {
        consolePanel.innerHTML = '';
    }
}

// Function to download logs
function downloadLogs() {
    const consolePanel = document.getElementById('console-panel');
    if (!consolePanel) return;
    
    const logs = Array.from(consolePanel.children)
        .map(entry => entry.textContent)
        .join('\n');
    
    const blob = new Blob([logs], { type: 'text/plain' });
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    
    a.href = url;
    a.download = `server-logs-${new Date().toISOString()}.txt`;
    document.body.appendChild(a);
    a.click();
    
    window.URL.revokeObjectURL(url);
    document.body.removeChild(a);
}