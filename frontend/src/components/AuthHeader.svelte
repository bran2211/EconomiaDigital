<script>
  import { onMount } from 'svelte';
  import { clienteAuth } from '../lib/stores/clienteAuth';

  let isAuthenticated = false;
  let cliente = null;
  let loading = false;
  let showDropdown = false;

  // Suscribirse a cambios en la autenticación
  clienteAuth.subscribe(auth => {
    isAuthenticated = auth.isAuthenticated;
    cliente = auth.cliente;
    loading = auth.loading;
  });

  onMount(() => {
    // Inicializar autenticación desde localStorage
    clienteAuth.init();
    console.log('AuthHeader inicializado');
  });

  function handleLogout() {
    clienteAuth.logout();
    showDropdown = false;
    // Opcional: mostrar mensaje de logout exitoso
    window.location.href = '/tienda';
  }

  function handleMiCuentaClick() {
    // Guardar la intención de ir a cuenta después del login
    localStorage.setItem('returnAfterAuth', '/cuenta/perfil');
    localStorage.setItem('postAuthAction', 'cuenta');
    window.location.href = '/auth';
  }

  function toggleDropdown() {
    showDropdown = !showDropdown;
  }

  function closeDropdown() {
    showDropdown = false;
  }

  // Cerrar dropdown al hacer click fuera
  function handleClickOutside(event) {
    if (!event.target.closest('.auth-dropdown')) {
      showDropdown = false;
    }
  }

  onMount(() => {
    document.addEventListener('click', handleClickOutside);
    return () => {
      document.removeEventListener('click', handleClickOutside);
    };
  });
</script>

<div class="flex items-center space-x-4">
  {#if loading}
    <div class="flex items-center text-gray-600">
      <svg class="animate-spin h-4 w-4 mr-2" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
        <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
        <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
      </svg>
      <span class="text-sm">Verificando...</span>
    </div>
  {:else if isAuthenticated && cliente}
    <!-- Usuario autenticado -->
    <div class="relative auth-dropdown">
      <button
        on:click={toggleDropdown}
        class="flex items-center space-x-2 text-sm font-medium text-gray-700 hover:text-blue-600 transition-colors"
      >
        <div class="w-8 h-8 bg-blue-500 text-white rounded-full flex items-center justify-center text-sm font-semibold">
          {cliente.nombres.charAt(0)}{cliente.apellidos.charAt(0)}
        </div>
        <span class="hidden sm:inline">{cliente.nombres}</span>
        <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 9l-7 7-7-7" />
        </svg>
      </button>

      {#if showDropdown}
        <div class="absolute right-0 mt-2 w-56 bg-white rounded-md shadow-lg border border-gray-200 py-1 z-50">
          <!-- Información del usuario -->
          <div class="px-4 py-3 border-b border-gray-100">
            <div class="text-sm font-medium text-gray-900">{cliente.nombres} {cliente.apellidos}</div>
            <div class="text-sm text-gray-500 truncate">{cliente.email}</div>
          </div>

          <!-- Opciones del menú -->
          <div class="py-1">
            <a
              href="/cuenta/perfil"
              class="w-full text-left px-4 py-2 text-sm text-gray-700 hover:bg-gray-50 flex items-center space-x-2 transition-colors"
              on:click={closeDropdown}
            >
              <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z" />
              </svg>
              <span>Mi perfil</span>
            </a>

            <a
              href="/cuenta/pedidos"
              class="w-full text-left px-4 py-2 text-sm text-gray-700 hover:bg-gray-50 flex items-center space-x-2 transition-colors"
              on:click={closeDropdown}
            >
              <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M20 13V6a2 2 0 00-2-2H6a2 2 0 00-2 2v7m16 0v5a2 2 0 01-2 2H6a2 2 0 01-2 2v-5m16 0h-2.586a1 1 0 00-.707.293l-2.414 2.414a1 1 0 01-.707.293h-3.172a1 1 0 01-.707-.293l-2.414-2.414A1 1 0 006.586 13H4" />
              </svg>
              <span>Mis pedidos</span>
            </a>

            <div class="border-t border-gray-100 mt-1 pt-1">
              <button
                on:click={handleLogout}
                class="w-full text-left px-4 py-2 text-sm text-red-600 hover:bg-red-50 flex items-center space-x-2"
              >
                <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M17 16l4-4m0 0l-4-4m4 4H7m6 4v1a3 3 0 01-3 3H6a3 3 0 01-3-3V7a3 3 0 013-3h4a3 3 0 013 3v1" />
                </svg>
                <span>Cerrar sesión</span>
              </button>
            </div>
          </div>
        </div>
      {/if}
    </div>
  {:else}
    <!-- Usuario no autenticado -->
    <div class="flex items-center space-x-2">
      <button
        on:click={handleMiCuentaClick}
        class="flex items-center space-x-1 text-sm text-gray-600 hover:text-blue-600 font-medium transition-colors"
      >
        <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z" />
        </svg>
        <span>Mi cuenta</span>
      </button>
    </div>
  {/if}
</div>