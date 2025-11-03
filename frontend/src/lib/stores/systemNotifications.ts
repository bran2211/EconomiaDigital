/**
 * Store de notificaciones del sistema backend
 *
 * Maneja el estado global de las notificaciones del usuario,
 * incluyendo polling automático y actualizaciones en tiempo real.
 */

import { writable, derived, get } from 'svelte/store';
import type { Notificacion, NotificacionListResponse } from '../api/notificaciones';
import { notificacionesAPI } from '../api/notificaciones';

interface NotificationsState {
  notificaciones: Notificacion[];
  noLeidas: number;
  loading: boolean;
  error: string | null;
  lastFetch: Date | null;
}

const initialState: NotificationsState = {
  notificaciones: [],
  noLeidas: 0,
  loading: false,
  error: null,
  lastFetch: null,
};

// Store principal
const notificationsStore = writable<NotificationsState>(initialState);

// Intervalo de polling (en milisegundos)
const POLLING_INTERVAL = 30000; // 30 segundos
let pollingInterval: number | null = null;

// Flag para controlar si el polling está activo
// CRÍTICO: Previene peticiones durante shutdown/logout
let isPollingActive = false;

/**
 * Inicializar el store de notificaciones
 */
async function initialize(token: string) {
  notificacionesAPI.setToken(token);

  try {
    await fetchNotificaciones();
  } catch (error) {
    console.error('[SystemNotifications] Error al cargar notificaciones iniciales:', error);
  }

  startPolling();
}

/**
 * Obtener notificaciones del servidor
 */
async function fetchNotificaciones(soloNoLeidas: boolean = false) {
  notificationsStore.update(state => ({ ...state, loading: true, error: null }));

  try {
    const response: NotificacionListResponse = await notificacionesAPI.getNotificaciones(
      soloNoLeidas,
      100,
      0
    );

    notificationsStore.update(state => ({
      ...state,
      notificaciones: response.notificaciones,
      noLeidas: response.no_leidas,
      loading: false,
      lastFetch: new Date(),
    }));

    return response;
  } catch (error) {
    const errorMessage = error instanceof Error ? error.message : 'Error al cargar notificaciones';

    notificationsStore.update(state => ({
      ...state,
      loading: false,
      error: errorMessage,
    }));

    throw error;
  }
}

/**
 * Actualizar contador de notificaciones no leídas
 */
async function updateUnreadCount() {
  // CRÍTICO 1: Verificar que el polling está activo
  // Previene peticiones durante logout/cleanup
  if (!isPollingActive) {
    return 0;
  }

  // CRÍTICO 2: No hacer peticiones si no hay token configurado
  // Esto previene errores 401 después del logout
  if (!notificacionesAPI.hasToken()) {
    return 0;
  }

  try {
    const response = await notificacionesAPI.countNoLeidas();

    notificationsStore.update(state => ({
      ...state,
      noLeidas: response.no_leidas,
    }));

    return response.no_leidas;
  } catch (error) {
    // CRÍTICO: Si el polling ya no está activo, suprimir COMPLETAMENTE el error
    // Esto previene logs de errores 401 durante logout
    if (!isPollingActive) {
      return 0;
    }

    // CRÍTICO: Verificar de nuevo si hay token antes de loguear
    // La petición pudo fallar porque el token se limpió mientras estaba en curso
    if (!notificacionesAPI.hasToken()) {
      return 0;
    }

    // Solo loguear errores legítimos (no relacionados con logout)
    console.error('Error al actualizar contador de notificaciones:', error);
    return 0;
  }
}

/**
 * Marcar una notificación como leída
 */
async function markAsRead(notificacionId: number) {
  try {
    const updatedNotif = await notificacionesAPI.marcarComoLeida(notificacionId);

    notificationsStore.update(state => {
      const notificaciones = state.notificaciones.map(n =>
        n.id === notificacionId ? { ...n, leida: true, fecha_lectura: updatedNotif.fecha_lectura } : n
      );

      const noLeidas = notificaciones.filter(n => !n.leida).length;

      return {
        ...state,
        notificaciones,
        noLeidas,
      };
    });

    return updatedNotif;
  } catch (error) {
    console.error('Error al marcar notificación como leída:', error);
    throw error;
  }
}

/**
 * Marcar todas las notificaciones como leídas
 */
async function markAllAsRead() {
  try {
    const response = await notificacionesAPI.marcarTodasLeidas();

    notificationsStore.update(state => {
      const notificaciones = state.notificaciones.map(n => ({
        ...n,
        leida: true,
        fecha_lectura: new Date().toISOString(),
      }));

      return {
        ...state,
        notificaciones,
        noLeidas: 0,
      };
    });

    return response;
  } catch (error) {
    console.error('Error al marcar todas como leídas:', error);
    throw error;
  }
}

/**
 * Eliminar una notificación
 */
async function deleteNotification(notificacionId: number) {
  try {
    await notificacionesAPI.eliminarNotificacion(notificacionId);

    notificationsStore.update(state => {
      const notificaciones = state.notificaciones.filter(n => n.id !== notificacionId);
      const noLeidas = notificaciones.filter(n => !n.leida).length;

      return {
        ...state,
        notificaciones,
        noLeidas,
      };
    });
  } catch (error) {
    console.error('Error al eliminar notificación:', error);
    throw error;
  }
}

/**
 * Iniciar polling automático
 */
function startPolling() {
  // Limpiar polling existente
  stopPolling();

  // Marcar polling como activo
  isPollingActive = true;

  // Iniciar nuevo polling
  pollingInterval = window.setInterval(async () => {
    try {
      await updateUnreadCount();
    } catch (error) {
      console.error('Error en polling de notificaciones:', error);
    }
  }, POLLING_INTERVAL);
}

/**
 * Detener polling automático
 */
function stopPolling() {
  // CRÍTICO: Desactivar flag PRIMERO para cancelar peticiones en curso
  isPollingActive = false;

  if (pollingInterval !== null) {
    clearInterval(pollingInterval);
    pollingInterval = null;
  }
}

/**
 * Limpiar el store y detener polling
 */
function cleanup() {
  stopPolling();
  notificationsStore.set(initialState);

  // CRÍTICO: Limpiar el token del API para prevenir peticiones después del logout
  notificacionesAPI.setToken('');
}

/**
 * Agregar una nueva notificación (útil para notificaciones push en el futuro)
 */
function addNotification(notificacion: Notificacion) {
  notificationsStore.update(state => ({
    ...state,
    notificaciones: [notificacion, ...state.notificaciones],
    noLeidas: state.noLeidas + (notificacion.leida ? 0 : 1),
  }));
}

// Derived stores
export const unreadCount = derived(
  notificationsStore,
  $store => $store.noLeidas
);

export const hasUnread = derived(
  unreadCount,
  $count => $count > 0
);

export const recentNotifications = derived(
  notificationsStore,
  $store => $store.notificaciones.slice(0, 5)
);

// Exportar store y funciones
export const systemNotifications = {
  subscribe: notificationsStore.subscribe,
  initialize,
  fetch: fetchNotificaciones,
  updateUnreadCount,
  markAsRead,
  markAllAsRead,
  deleteNotification,
  startPolling,
  stopPolling,
  cleanup,
  addNotification,
};
