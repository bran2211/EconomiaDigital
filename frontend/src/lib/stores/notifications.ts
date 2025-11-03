import { writable } from 'svelte/store';

export interface Notification {
  id: string;
  type: 'success' | 'error' | 'warning' | 'info';
  title?: string;
  message: string;
  duration?: number;
}

function createNotificationStore() {
  const { subscribe, update } = writable<Notification[]>([]);

  const store = {
    subscribe,
    
    add: (notification: Omit<Notification, 'id'>) => {
      const id = Math.random().toString(36).substring(2, 11);
      const newNotification = {
        id,
        duration: 5000, // 5 seconds default
        ...notification,
      };

      update(notifications => [...notifications, newNotification]);

      // Auto remove after duration
      if (newNotification.duration && newNotification.duration > 0) {
        setTimeout(() => {
          update(notifications => 
            notifications.filter(n => n.id !== id)
          );
        }, newNotification.duration);
      }

      return id;
    },

    remove: (id: string) => {
      update(notifications => 
        notifications.filter(n => n.id !== id)
      );
    },

    clear: () => {
      update(() => []);
    },

    // Convenience methods that use the add method with auto-dismiss
    success: (message: string, duration?: number) => {
      store.add({
        type: 'success',
        message,
        duration: duration || 3000
      });
    },

    error: (message: string, duration?: number) => {
      store.add({
        type: 'error',
        message,
        duration: duration || 5000
      });
    },

    warning: (message: string, duration?: number) => {
      store.add({
        type: 'warning',
        message,
        duration: duration || 4000
      });
    },

    info: (message: string, duration?: number) => {
      store.add({
        type: 'info',
        message,
        duration: duration || 3000
      });
    },
  };

  return store;
}

export const notifications = createNotificationStore();