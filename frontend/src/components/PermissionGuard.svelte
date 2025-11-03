<script lang="ts">
  import { onMount } from 'svelte';
  import { goto } from '$app/navigation';
  import { isAuthenticated } from '$lib/stores/auth';
  import { userPermissions, loadUserPermissions, permissionsLoading, createAnyPermissionStore, createAllPermissionsStore } from '$lib/stores/permissions';
  import { getLoginUrl } from '$lib/utils/auth-redirect';

  /**
   * Permisos requeridos (al menos uno si se usa 'any', todos si se usa 'all')
   */
  export let permissions: string[] = [];

  /**
   * Modo de verificación: 'any' = al menos uno, 'all' = todos los permisos
   */
  export let mode: 'any' | 'all' = 'any';

  /**
   * Página a redirigir si no tiene permisos (default: panel principal)
   */
  export let redirectTo: string = '/panel';

  /**
   * Mostrar mensaje de error en vez de redirigir
   */
  export let showError: boolean = false;

  // Stores reactivos según el modo
  $: hasRequiredPermissions = mode === 'any'
    ? createAnyPermissionStore(permissions)
    : createAllPermissionsStore(permissions);

  let isChecking = true;

  onMount(async () => {
    // Si no está autenticado, redirigir a la página de login apropiada
    if (!$isAuthenticated) {
      goto(getLoginUrl());
      return;
    }

    // Si los permisos no están cargados, cargarlos
    if ($userPermissions.length === 0 && !$permissionsLoading) {
      await loadUserPermissions();
    }

    isChecking = false;

    // Verificar permisos después de cargar
    setTimeout(() => {
      if (!$hasRequiredPermissions && !showError) {
        goto(redirectTo);
      }
    }, 100);
  });
</script>

{#if $permissionsLoading || isChecking}
  <!-- Mostrar loader mientras se cargan los permisos -->
  <div class="flex items-center justify-center min-h-screen">
    <div class="text-center">
      <div class="inline-block animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600"></div>
      <p class="mt-4 text-gray-600">Verificando permisos...</p>
    </div>
  </div>
{:else if !$hasRequiredPermissions}
  <!-- Mostrar error si no tiene permisos y showError es true -->
  {#if showError}
    <div class="flex items-center justify-center min-h-screen bg-gray-50">
      <div class="max-w-md w-full bg-white shadow-lg rounded-lg p-8">
        <div class="text-center">
          <svg class="mx-auto h-16 w-16 text-red-500" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
          </svg>
          <h2 class="mt-4 text-2xl font-bold text-gray-900">Acceso Denegado</h2>
          <p class="mt-2 text-gray-600">
            No tienes los permisos necesarios para acceder a esta página.
          </p>
          <div class="mt-6">
            <button
              on:click={() => goto(redirectTo)}
              class="inline-flex items-center px-4 py-2 border border-transparent text-sm font-medium rounded-md text-white bg-blue-600 hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500"
            >
              Volver al Panel
            </button>
          </div>
          <div class="mt-4 text-xs text-gray-500">
            Permisos requeridos: {permissions.join(', ')}
          </div>
        </div>
      </div>
    </div>
  {/if}
{:else}
  <!-- El usuario tiene los permisos necesarios, mostrar contenido -->
  <slot />
{/if}
