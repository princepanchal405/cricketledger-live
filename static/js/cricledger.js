/* CricLedger - Main JavaScript */

'use strict';

// ========================
// CSRF Token Helper
// ========================
function getCsrfToken() {
  const name = 'csrftoken';
  const cookies = document.cookie.split(';');
  for (let c of cookies) {
    c = c.trim();
    if (c.startsWith(name + '=')) {
      return decodeURIComponent(c.slice(name.length + 1));
    }
  }
  return '';
}

// ========================
// AJAX POST Helper
// ========================
async function ajaxPost(url, data) {
  const response = await fetch(url, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'X-CSRFToken': getCsrfToken(),
      'X-Requested-With': 'XMLHttpRequest',
    },
    body: JSON.stringify(data),
  });
  if (!response.ok) {
    throw new Error(`HTTP ${response.status}`);
  }
  return response.json();
}

// ========================
// Toast Notifications
// ========================
function showToast(message, type = 'success') {
  const icons = {
    success: 'fa-check-circle',
    error: 'fa-exclamation-circle',
    info: 'fa-info-circle',
    warning: 'fa-exclamation-triangle',
  };

  let container = document.getElementById('toastContainer');
  if (!container) {
    container = document.createElement('div');
    container.id = 'toastContainer';
    container.className = 'toast-container';
    document.body.appendChild(container);
  }

  const toast = document.createElement('div');
  toast.className = `toast toast-${type}`;
  toast.innerHTML = `
    <i class="fas ${icons[type] || icons.info}"></i>
    <span>${message}</span>
    <button onclick="this.parentElement.remove()"
      style="margin-left:auto;background:none;border:none;cursor:pointer;color:inherit;font-size:16px;">&times;</button>
  `;

  container.appendChild(toast);

  setTimeout(() => {
    toast.style.opacity = '0';
    toast.style.transform = 'translateX(100px)';
    toast.style.transition = 'all 0.3s ease';
    setTimeout(() => toast.remove(), 300);
  }, 4000);
}

// ========================
// Auto-dismiss Django messages
// ========================
document.addEventListener('DOMContentLoaded', () => {
  document.querySelectorAll('.toast').forEach(toast => {
    setTimeout(() => {
      toast.style.opacity = '0';
      toast.style.transform = 'translateX(100px)';
      toast.style.transition = 'all 0.3s ease';
      setTimeout(() => toast.remove(), 300);
    }, 4500);
  });
});

// ========================
// Mobile sidebar
// ========================
function toggleSidebar() {
  const sidebar = document.getElementById('sidebar');
  const overlay = document.getElementById('sidebarOverlay');
  if (sidebar) sidebar.classList.toggle('open');
  if (overlay) overlay.classList.toggle('open');
}

function closeSidebar() {
  const sidebar = document.getElementById('sidebar');
  const overlay = document.getElementById('sidebarOverlay');
  if (sidebar) sidebar.classList.remove('open');
  if (overlay) overlay.classList.remove('open');
}

// ========================
// Confirm delete helper
// ========================
function confirmDelete(url, name) {
  if (confirm(`Delete "${name}"? This cannot be undone.`)) {
    window.location.href = url;
  }
}

// ========================
// Score animation
// ========================
function animateScore(elementId) {
  const el = document.getElementById(elementId);
  if (el) {
    el.classList.add('score-flash');
    setTimeout(() => el.classList.remove('score-flash'), 500);
  }
}

// ========================
// Live score polling (used on dashboard)
// ========================
function startLiveScorePolling(matchId, intervalMs = 6000) {
  const poll = async () => {
    try {
      const data = await fetch(`/matches/${matchId}/score-api/`).then(r => r.json());
      return data;
    } catch (e) {
      console.warn('Live score fetch failed:', e);
      return null;
    }
  };

  return setInterval(async () => {
    const data = await poll();
    if (data) {
      // Dispatch custom event for page-specific handlers
      document.dispatchEvent(new CustomEvent('liveScoreUpdate', { detail: data }));
    }
  }, intervalMs);
}
