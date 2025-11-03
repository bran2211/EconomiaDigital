/**
 * Sistema de notificaciones toast para la aplicación
 * Proporciona notificaciones bonitas y animadas que reemplazan los alerts
 */

export type NotificationType = 'success' | 'error' | 'warning' | 'info';

export interface NotificationOptions {
  message: string;
  type?: NotificationType;
  duration?: number; // en milisegundos, 0 para que no se cierre automáticamente
  position?: 'top-right' | 'top-center' | 'top-left' | 'bottom-right' | 'bottom-center' | 'bottom-left';
}

const DEFAULT_DURATION = 5000;
const DEFAULT_POSITION = 'top-right';

/**
 * Muestra una notificación toast
 */
export function showNotification(options: NotificationOptions): void {
  const {
    message,
    type = 'info',
    duration = DEFAULT_DURATION,
    position = DEFAULT_POSITION
  } = options;

  // Obtener o crear el contenedor de notificaciones
  let container = document.getElementById('notification-container');

  if (!container) {
    container = document.createElement('div');
    container.id = 'notification-container';
    container.className = getContainerClass(position);
    document.body.appendChild(container);
  }

  // Crear la notificación
  const notification = document.createElement('div');
  notification.className = getNotificationClass(type);

  const icon = getIcon(type);

  notification.innerHTML = `
    <div class="flex items-start gap-3 p-4 rounded-lg shadow-lg border backdrop-blur-sm transition-all duration-300 ease-in-out transform translate-x-0 opacity-100"
         style="min-width: 300px; max-width: 500px;">
      <div class="flex-shrink-0 text-2xl">
        ${icon}
      </div>
      <div class="flex-1 pt-0.5">
        <p class="text-sm font-medium leading-relaxed">${escapeHtml(message)}</p>
      </div>
      <button
        class="flex-shrink-0 ml-2 text-gray-400 hover:text-gray-600 transition-colors focus:outline-none"
        onclick="this.closest('[data-notification]').remove()"
      >
        <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12"/>
        </svg>
      </button>
    </div>
  `;

  notification.setAttribute('data-notification', 'true');

  // Animar entrada
  const innerDiv = notification.firstElementChild as HTMLElement;
  if (innerDiv) {
    innerDiv.style.transform = 'translateX(100%)';
    innerDiv.style.opacity = '0';
  }

  container.appendChild(notification);

  // Trigger animation
  setTimeout(() => {
    if (innerDiv) {
      innerDiv.style.transform = 'translateX(0)';
      innerDiv.style.opacity = '1';
    }
  }, 10);

  // Auto-remover si tiene duración
  if (duration > 0) {
    setTimeout(() => {
      removeNotification(notification);
    }, duration);
  }
}

/**
 * Remueve una notificación con animación
 */
function removeNotification(notification: HTMLElement): void {
  const innerDiv = notification.firstElementChild as HTMLElement;

  if (innerDiv) {
    innerDiv.style.transform = 'translateX(100%)';
    innerDiv.style.opacity = '0';

    setTimeout(() => {
      notification.remove();

      // Limpiar contenedor si está vacío
      const container = document.getElementById('notification-container');
      if (container && container.children.length === 0) {
        container.remove();
      }
    }, 300);
  } else {
    notification.remove();
  }
}

/**
 * Obtiene la clase CSS del contenedor según la posición
 */
function getContainerClass(position: string): string {
  const baseClass = 'fixed z-50 flex flex-col gap-3 pointer-events-none';

  const positions: Record<string, string> = {
    'top-right': 'top-4 right-4',
    'top-center': 'top-4 left-1/2 -translate-x-1/2',
    'top-left': 'top-4 left-4',
    'bottom-right': 'bottom-4 right-4',
    'bottom-center': 'bottom-4 left-1/2 -translate-x-1/2',
    'bottom-left': 'bottom-4 left-4',
  };

  return `${baseClass} ${positions[position] || positions['top-right']}`;
}

/**
 * Obtiene las clases CSS según el tipo de notificación
 */
function getNotificationClass(type: NotificationType): string {
  const baseClass = 'pointer-events-auto';

  const typeClasses: Record<NotificationType, string> = {
    success: 'notification-success',
    error: 'notification-error',
    warning: 'notification-warning',
    info: 'notification-info',
  };

  return `${baseClass} ${typeClasses[type]}`;
}

/**
 * Obtiene el icono según el tipo
 */
function getIcon(type: NotificationType): string {
  const icons: Record<NotificationType, string> = {
    success: '✅',
    error: '❌',
    warning: '⚠️',
    info: 'ℹ️',
  };

  return icons[type];
}

/**
 * Escapa HTML para prevenir XSS
 */
function escapeHtml(text: string): string {
  const div = document.createElement('div');
  div.textContent = text;
  return div.innerHTML;
}

// Helpers para tipos específicos
export function showSuccess(message: string, duration?: number): void {
  showNotification({ message, type: 'success', duration });
}

export function showError(message: string, duration?: number): void {
  showNotification({ message, type: 'error', duration });
}

export function showWarning(message: string, duration?: number): void {
  showNotification({ message, type: 'warning', duration });
}

export function showInfo(message: string, duration?: number): void {
  showNotification({ message, type: 'info', duration });
}
