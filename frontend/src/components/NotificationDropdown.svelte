<script lang="ts">
  import { createEventDispatcher } from 'svelte';
  import { systemNotifications } from '../lib/stores/systemNotifications';
  import type { Notificacion } from '../lib/api/notificaciones';

  const dispatch = createEventDispatcher();

  let loading = false;
  let notificaciones: Notificacion[] = [];
  let noLeidas = 0;

  // Suscribirse al store
  systemNotifications.subscribe(state => {
    notificaciones = state.notificaciones;
    noLeidas = state.noLeidas;
    loading = state.loading;
  });

  async function handleMarkAsRead(notificacionId: number) {
    try {
      await systemNotifications.markAsRead(notificacionId);
    } catch (error) {
      console.error('Error al marcar como leída:', error);
    }
  }

  async function handleMarkAllAsRead() {
    try {
      await systemNotifications.markAllAsRead();
    } catch (error) {
      console.error('Error al marcar todas como leídas:', error);
    }
  }

  async function handleDelete(notificacionId: number) {
    try {
      await systemNotifications.deleteNotification(notificacionId);
    } catch (error) {
      console.error('Error al eliminar notificación:', error);
    }
  }

  function getNotificationIcon(tipo: string): string {
    switch (tipo) {
      case 'stock_critico':
        return '⚠️';
      case 'stock_bajo':
        return '📊';
      case 'success':
        return '✅';
      case 'error':
        return '❌';
      case 'warning':
        return '⚠️';
      case 'info':
        return 'ℹ️';
      default:
        return '🔔';
    }
  }

  function getNotificationClass(tipo: string): string {
    switch (tipo) {
      case 'stock_critico':
        return 'border-red-500 bg-red-50';
      case 'stock_bajo':
        return 'border-orange-500 bg-orange-50';
      case 'success':
        return 'border-green-500 bg-green-50';
      case 'error':
        return 'border-red-500 bg-red-50';
      case 'warning':
        return 'border-yellow-500 bg-yellow-50';
      case 'info':
        return 'border-blue-500 bg-blue-50';
      default:
        return 'border-gray-300 bg-white';
    }
  }

  function formatFecha(fecha: string): string {
    const date = new Date(fecha);
    const now = new Date();
    const diff = now.getTime() - date.getTime();
    const minutes = Math.floor(diff / 60000);
    const hours = Math.floor(diff / 3600000);
    const days = Math.floor(diff / 86400000);

    if (minutes < 1) return 'Hace un momento';
    if (minutes < 60) return `Hace ${minutes} min`;
    if (hours < 24) return `Hace ${hours}h`;
    if (days < 7) return `Hace ${days}d`;

    return date.toLocaleDateString('es-GT', { day: '2-digit', month: 'short' });
  }
</script>

<div class="notification-dropdown">
  <!-- Header -->
  <div class="dropdown-header">
    <h3 class="dropdown-title">Notificaciones</h3>
    {#if noLeidas > 0}
      <button
        type="button"
        on:click={handleMarkAllAsRead}
        class="mark-all-button"
      >
        Marcar todas como leídas
      </button>
    {/if}
  </div>

  <!-- Lista de notificaciones -->
  <div class="notifications-list">
    {#if loading}
      <div class="loading-state">
        <div class="spinner"></div>
        <p>Cargando notificaciones...</p>
      </div>
    {:else if notificaciones.length === 0}
      <div class="empty-state">
        <svg
          xmlns="http://www.w3.org/2000/svg"
          class="empty-icon"
          fill="none"
          viewBox="0 0 24 24"
          stroke="currentColor"
        >
          <path
            stroke-linecap="round"
            stroke-linejoin="round"
            stroke-width="2"
            d="M20 13V6a2 2 0 00-2-2H6a2 2 0 00-2 2v7m16 0v5a2 2 0 01-2 2H6a2 2 0 01-2-2v-5m16 0h-2.586a1 1 0 00-.707.293l-2.414 2.414a1 1 0 01-.707.293h-3.172a1 1 0 01-.707-.293l-2.414-2.414A1 1 0 006.586 13H4"
          />
        </svg>
        <p>No tienes notificaciones</p>
      </div>
    {:else}
      {#each notificaciones as notif (notif.id)}
        <div
          class="notification-item {getNotificationClass(notif.tipo)}"
          class:unread={!notif.leida}
        >
          <div class="notification-content">
            <div class="notification-icon">
              {getNotificationIcon(notif.tipo)}
            </div>
            <div class="notification-text">
              <div class="notification-title">{notif.titulo}</div>
              <div class="notification-message">{notif.mensaje}</div>
              <div class="notification-meta">
                {formatFecha(notif.fecha_creacion)}
              </div>
            </div>
          </div>

          <div class="notification-actions">
            {#if !notif.leida}
              <button
                type="button"
                on:click={() => handleMarkAsRead(notif.id)}
                class="action-button"
                title="Marcar como leída"
              >
                <svg
                  xmlns="http://www.w3.org/2000/svg"
                  class="action-icon"
                  fill="none"
                  viewBox="0 0 24 24"
                  stroke="currentColor"
                >
                  <path
                    stroke-linecap="round"
                    stroke-linejoin="round"
                    stroke-width="2"
                    d="M5 13l4 4L19 7"
                  />
                </svg>
              </button>
            {/if}
            <button
              type="button"
              on:click={() => handleDelete(notif.id)}
              class="action-button delete"
              title="Eliminar"
            >
              <svg
                xmlns="http://www.w3.org/2000/svg"
                class="action-icon"
                fill="none"
                viewBox="0 0 24 24"
                stroke="currentColor"
              >
                <path
                  stroke-linecap="round"
                  stroke-linejoin="round"
                  stroke-width="2"
                  d="M6 18L18 6M6 6l12 12"
                />
              </svg>
            </button>
          </div>
        </div>
      {/each}
    {/if}
  </div>

  <!-- Footer -->
  {#if notificaciones.length > 0}
    <div class="dropdown-footer">
      <button
        type="button"
        on:click={() => dispatch('close')}
        class="footer-button"
      >
        Ver todas las notificaciones
      </button>
    </div>
  {/if}
</div>

<style>
  .notification-dropdown {
    width: 380px;
    max-width: 100vw;
    background-color: white;
    border-radius: 8px;
    box-shadow:
      0 10px 15px -3px rgba(0, 0, 0, 0.1),
      0 4px 6px -2px rgba(0, 0, 0, 0.05);
    overflow: hidden;
  }

  .dropdown-header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 16px;
    border-bottom: 1px solid #e5e7eb;
  }

  .dropdown-title {
    font-size: 16px;
    font-weight: 600;
    color: #111827;
    margin: 0;
  }

  .mark-all-button {
    font-size: 12px;
    color: #3b82f6;
    background: none;
    border: none;
    cursor: pointer;
    padding: 4px 8px;
    border-radius: 4px;
    transition: background-color 0.2s;
  }

  .mark-all-button:hover {
    background-color: #eff6ff;
  }

  .notifications-list {
    max-height: 400px;
    overflow-y: auto;
  }

  .loading-state,
  .empty-state {
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    padding: 48px 24px;
    color: #6b7280;
  }

  .spinner {
    width: 40px;
    height: 40px;
    border: 3px solid #e5e7eb;
    border-top-color: #3b82f6;
    border-radius: 50%;
    animation: spin 1s linear infinite;
    margin-bottom: 16px;
  }

  @keyframes spin {
    to {
      transform: rotate(360deg);
    }
  }

  .empty-icon {
    width: 48px;
    height: 48px;
    color: #d1d5db;
    margin-bottom: 12px;
  }

  .notification-item {
    display: flex;
    align-items: flex-start;
    justify-content: space-between;
    padding: 12px 16px;
    border-bottom: 1px solid #e5e7eb;
    border-left: 3px solid transparent;
    transition: background-color 0.2s;
  }

  .notification-item:hover {
    background-color: #f9fafb;
  }

  .notification-item.unread {
    background-color: #eff6ff;
  }

  .notification-content {
    display: flex;
    gap: 12px;
    flex: 1;
  }

  .notification-icon {
    font-size: 24px;
    flex-shrink: 0;
  }

  .notification-text {
    flex: 1;
    min-width: 0;
  }

  .notification-title {
    font-size: 14px;
    font-weight: 600;
    color: #111827;
    margin-bottom: 4px;
  }

  .notification-message {
    font-size: 13px;
    color: #6b7280;
    line-height: 1.4;
    margin-bottom: 4px;
    white-space: pre-wrap;
  }

  .notification-meta {
    font-size: 12px;
    color: #9ca3af;
  }

  .notification-actions {
    display: flex;
    gap: 4px;
    flex-shrink: 0;
  }

  .action-button {
    width: 28px;
    height: 28px;
    display: flex;
    align-items: center;
    justify-content: center;
    background: none;
    border: none;
    border-radius: 4px;
    cursor: pointer;
    color: #6b7280;
    transition: all 0.2s;
  }

  .action-button:hover {
    background-color: #e5e7eb;
    color: #374151;
  }

  .action-button.delete:hover {
    background-color: #fee2e2;
    color: #dc2626;
  }

  .action-icon {
    width: 16px;
    height: 16px;
  }

  .dropdown-footer {
    padding: 12px 16px;
    border-top: 1px solid #e5e7eb;
    background-color: #f9fafb;
  }

  .footer-button {
    width: 100%;
    padding: 8px;
    font-size: 14px;
    font-weight: 500;
    color: #3b82f6;
    background: none;
    border: none;
    border-radius: 4px;
    cursor: pointer;
    transition: background-color 0.2s;
  }

  .footer-button:hover {
    background-color: #eff6ff;
  }

  /* Scrollbar personalizado */
  .notifications-list::-webkit-scrollbar {
    width: 6px;
  }

  .notifications-list::-webkit-scrollbar-track {
    background: #f3f4f6;
  }

  .notifications-list::-webkit-scrollbar-thumb {
    background: #d1d5db;
    border-radius: 3px;
  }

  .notifications-list::-webkit-scrollbar-thumb:hover {
    background: #9ca3af;
  }

  /* Responsive */
  @media (max-width: 640px) {
    .notification-dropdown {
      width: 100vw;
      max-height: 70vh;
      border-radius: 16px 16px 0 0;
    }
  }
</style>
