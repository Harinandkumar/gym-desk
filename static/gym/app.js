'use strict';
const workerReady = window.isSecureContext && 'serviceWorker' in navigator
  ? navigator.serviceWorker.register('/gym-worker.js').catch(() => null) : Promise.resolve(null);
document.querySelectorAll('[data-print]').forEach(button => button.addEventListener('click', () => window.print()));
const alertPanel = document.querySelector('[data-alert-day]');
if (alertPanel && alertPanel.querySelector('[data-alert-enable]')) {
  const button = alertPanel.querySelector('[data-alert-enable]');
  const status = alertPanel.querySelector('[data-alert-message]');
  const notify = async () => {
    const key = `gymdesk-alert-${alertPanel.dataset.alertDay}`;
    if (Number(alertPanel.dataset.alertCount) < 1 || document.hidden) return;
    try {
      if (localStorage.getItem('gymdesk-last-alert') === key) return;
      const worker = await workerReady;
      const registration = worker ? await navigator.serviceWorker.ready : null;
      const body = 'Open Gym Desk to review today’s reminders.';
      if (registration) await registration.showNotification('Gym Desk reminders', {body, tag: key});
      else new Notification('Gym Desk reminders', {body, tag: key});
      localStorage.setItem('gymdesk-last-alert', key);
    } catch (_) {
      status.textContent = 'This browser could not show a device alert. Dashboard reminders still work.';
    }
  };
  if (window.isSecureContext && 'Notification' in window) {
    if (Notification.permission === 'default') {
      button.hidden = false;
      button.addEventListener('click', async () => {
        try {
          const result = await Notification.requestPermission();
          if (result === 'granted') {
            button.hidden = true;
            status.textContent = 'Browser alerts enabled for this device.';
            await notify();
          } else if (result === 'denied') {
            button.hidden = true;
            status.textContent = 'Browser alerts blocked. Dashboard reminders still work.';
          }
        } catch (_) { status.textContent = 'Browser alerts are unavailable. Dashboard reminders still work.'; }
      });
    } else if (Notification.permission === 'granted') {
      status.textContent = 'Browser alerts enabled for this device.';
      notify();
      document.addEventListener('visibilitychange', notify);
    }
  }
}
// Visually acknowledge a normal form submission without changing its values.
document.querySelectorAll('form[method="post"]').forEach(form => {
  form.addEventListener('submit', () => form.classList.add('submitting'));
});
window.addEventListener('pageshow', () => {
  document.querySelectorAll('.submitting').forEach(form => form.classList.remove('submitting'));
});
