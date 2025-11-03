<script lang="ts">
  import { notifications } from '../lib/stores/notifications';
  import { CheckCircle, AlertCircle, AlertTriangle, Info, X } from 'lucide-svelte';
  
  const iconMap = {
    success: CheckCircle,
    error: AlertCircle,
    warning: AlertTriangle,
    info: Info,
  };

  const colorMap = {
    success: {
      bg: 'bg-green-50',
      border: 'border-green-200',
      icon: 'text-green-400',
      title: 'text-green-800',
      message: 'text-green-700',
      button: 'text-green-500 hover:bg-green-100'
    },
    error: {
      bg: 'bg-red-50',
      border: 'border-red-200', 
      icon: 'text-red-400',
      title: 'text-red-800',
      message: 'text-red-700',
      button: 'text-red-500 hover:bg-red-100'
    },
    warning: {
      bg: 'bg-yellow-50',
      border: 'border-yellow-200',
      icon: 'text-yellow-400', 
      title: 'text-yellow-800',
      message: 'text-yellow-700',
      button: 'text-yellow-500 hover:bg-yellow-100'
    },
    info: {
      bg: 'bg-blue-50',
      border: 'border-blue-200',
      icon: 'text-blue-400',
      title: 'text-blue-800', 
      message: 'text-blue-700',
      button: 'text-blue-500 hover:bg-blue-100'
    }
  };
</script>

<!-- Notification Container -->
<div class="fixed top-4 right-4 z-50 space-y-4 w-full max-w-sm">
  {#each $notifications as notification (notification.id)}
    <div 
      class="transform transition-all duration-300 ease-in-out translate-x-0 opacity-100"
      class:translate-x-full={false}
      class:opacity-0={false}
    >
      <div class="rounded-lg shadow-lg border {colorMap[notification.type]?.bg || colorMap.success.bg} {colorMap[notification.type]?.border || colorMap.success.border} p-4">
        <div class="flex items-start">
          <!-- Icon -->
          <div class="flex-shrink-0">
            <svelte:component
              this={iconMap[notification.type] || iconMap.success}
              class="h-5 w-5 {colorMap[notification.type]?.icon || colorMap.success.icon}"
            />
          </div>

          <!-- Content -->
          <div class="ml-3 w-0 flex-1">
            {#if notification.title}
              <p class="text-sm font-medium {colorMap[notification.type]?.title || colorMap.success.title}">
                {notification.title}
              </p>
            {/if}
            {#if notification.message}
              <p class="{notification.title ? 'mt-1' : ''} text-sm {notification.title ? (colorMap[notification.type]?.message || colorMap.success.message) : (colorMap[notification.type]?.title || colorMap.success.title)}">
                {notification.message}
              </p>
            {/if}
          </div>
          
          <!-- Close button -->
          <div class="ml-4 flex-shrink-0 flex">
            <button
              class="rounded-md inline-flex {colorMap[notification.type]?.button || colorMap.success.button} focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-offset-green-50 focus:ring-green-600 p-1"
              on:click={() => notifications.remove(notification.id)}
            >
              <span class="sr-only">Cerrar</span>
              <X class="h-4 w-4" />
            </button>
          </div>
        </div>
      </div>
    </div>
  {/each}
</div>