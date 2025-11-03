<script lang="ts">
  import { onMount, onDestroy } from 'svelte';
  import { systemNotifications, unreadCount } from '../lib/stores/systemNotifications';
  import { userStore } from '../lib/stores/user';
  import NotificationDropdown from './NotificationDropdown.svelte';

  let showDropdown = false;
  let bellButton: HTMLButtonElement;
  let dropdownElement: HTMLDivElement;

  // Cerrar dropdown al hacer clic fuera
  function handleClickOutside(event: MouseEvent) {
    if (
      showDropdown &&
      bellButton &&
      dropdownElement &&
      !bellButton.contains(event.target as Node) &&
      !dropdownElement.contains(event.target as Node)
    ) {
      showDropdown = false;
    }
  }

  function toggleDropdown() {
    showDropdown = !showDropdown;

    // Si se abre el dropdown, cargar notificaciones
    if (showDropdown) {
      systemNotifications.fetch(false);
    }
  }

  onMount(() => {
    document.addEventListener('click', handleClickOutside);
  });

  onDestroy(() => {
    document.removeEventListener('click', handleClickOutside);
  });
</script>

<div class="notification-bell-container">
  <button
    bind:this={bellButton}
    type="button"
    on:click={toggleDropdown}
    class="notification-bell-button"
    aria-label="Notificaciones"
    class:active={showDropdown}
  >
    <!-- Icono de campana (SVG) -->
    <svg
      xmlns="http://www.w3.org/2000/svg"
      class="bell-icon"
      fill="none"
      viewBox="0 0 24 24"
      stroke="currentColor"
    >
      <path
        stroke-linecap="round"
        stroke-linejoin="round"
        stroke-width="2"
        d="M15 17h5l-1.405-1.405A2.032 2.032 0 0118 14.158V11a6.002 6.002 0 00-4-5.659V5a2 2 0 10-4 0v.341C7.67 6.165 6 8.388 6 11v3.159c0 .538-.214 1.055-.595 1.436L4 17h5m6 0v1a3 3 0 11-6 0v-1m6 0H9"
      />
    </svg>

    <!-- Badge con el contador de notificaciones no leídas -->
    {#if $unreadCount > 0}
      <span class="notification-badge" class:pulse={$unreadCount > 0}>
        {$unreadCount > 99 ? '99+' : $unreadCount}
      </span>
    {/if}
  </button>

  <!-- Dropdown de notificaciones -->
  {#if showDropdown}
    <div bind:this={dropdownElement} class="notification-dropdown-wrapper">
      <NotificationDropdown on:close={() => (showDropdown = false)} />
    </div>
  {/if}
</div>

<style>
  .notification-bell-container {
    position: relative;
    display: inline-block;
  }

  .notification-bell-button {
    position: relative;
    display: flex;
    align-items: center;
    justify-content: center;
    width: 40px;
    height: 40px;
    background-color: transparent;
    border: none;
    border-radius: 50%;
    cursor: pointer;
    transition: all 0.2s ease;
    color: #6b7280; /* gray-500 */
  }

  .notification-bell-button:hover {
    background-color: #f3f4f6; /* gray-100 */
    color: #374151; /* gray-700 */
  }

  .notification-bell-button.active {
    background-color: #e5e7eb; /* gray-200 */
    color: #1f2937; /* gray-800 */
  }

  .bell-icon {
    width: 24px;
    height: 24px;
  }

  .notification-badge {
    position: absolute;
    top: 2px;
    right: 2px;
    display: flex;
    align-items: center;
    justify-content: center;
    min-width: 18px;
    height: 18px;
    padding: 0 5px;
    font-size: 11px;
    font-weight: 600;
    color: white;
    background-color: #ef4444; /* red-500 */
    border-radius: 9px;
    border: 2px solid white;
  }

  .notification-badge.pulse {
    animation: pulse 2s cubic-bezier(0.4, 0, 0.6, 1) infinite;
  }

  @keyframes pulse {
    0%,
    100% {
      opacity: 1;
    }
    50% {
      opacity: 0.8;
    }
  }

  .notification-dropdown-wrapper {
    position: fixed;
    top: 180px;
    left: 270px;
    z-index: 9999;
    animation: slideDown 0.2s ease-out;
  }

  /* En pantallas grandes, posicionarlo cerca del sidebar */
  @media (min-width: 1024px) {
    .notification-dropdown-wrapper {
      left: 270px;
    }
  }

  @keyframes slideDown {
    from {
      opacity: 0;
      transform: translateY(-10px);
    }
    to {
      opacity: 1;
      transform: translateY(0);
    }
  }

  /* Responsive - En móvil usamos fixed para pantalla completa */
  @media (max-width: 640px) {
    .notification-dropdown-wrapper {
      position: fixed;
      top: auto;
      right: 0;
      left: 0;
      bottom: 0;
      transform: none;
    }
  }
</style>
