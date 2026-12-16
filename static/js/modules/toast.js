import { elements } from './state.js';

let _toastTimer = null;

/**
 * Displays a studio toast notification.
 */
export function showToast(message, type = 'success') {
    elements.toastMessage.textContent = message;
    const icon = document.getElementById('toastIcon');
    if (icon) {
        if (type === 'error') {
            icon.setAttribute('data-lucide', 'alert-circle');
            icon.setAttribute('class', 'w-4 h-4 text-rose-400');
        } else if (type === 'info') {
            icon.setAttribute('data-lucide', 'info');
            icon.setAttribute('class', 'w-4 h-4 text-indigo-400');
        } else {
            icon.setAttribute('data-lucide', 'check-circle');
            icon.setAttribute('class', 'w-4 h-4 text-emerald-400');
        }
    }
    if (window.lucide && typeof window.lucide.createIcons === 'function') {
        window.lucide.createIcons();
    }

    elements.systemToast.classList.remove('opacity-0', 'pointer-events-none');
    if (_toastTimer) clearTimeout(_toastTimer);
    _toastTimer = setTimeout(() => {
        elements.systemToast.classList.add('opacity-0', 'pointer-events-none');
    }, 3200);
}
