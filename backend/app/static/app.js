/**
 * Common JavaScript utilities
 */

// Logout function
function logout() {
    localStorage.removeItem('access_token');
    window.location.href = '/login';
}

// Check authentication on page load
document.addEventListener('DOMContentLoaded', function() {
    const token = localStorage.getItem('access_token');
    const currentPath = window.location.pathname;
    
    // Allow login and register pages without token
    if (currentPath === '/login' || currentPath === '/register') {
        return;
    }
    
    // Redirect to login if no token
    if (!token && currentPath !== '/login' && currentPath !== '/register') {
        window.location.href = '/login';
    }
});

// Helper to get auth headers
function getAuthHeaders() {
    const token = localStorage.getItem('access_token');
    return {
        'Authorization': `Bearer ${token}`,
        'Content-Type': 'application/json'
    };
}
