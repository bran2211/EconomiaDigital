<script lang="ts">
  import { createEventDispatcher, onMount } from 'svelte';

  const dispatch = createEventDispatcher();

  export let isMobile = false;
  export let isOpen = false;
  export let isAuthenticated = false;

  // Variable para detectar la página actual
  let currentPath = '';




  function closeMenu() {
    isOpen = false;
    dispatch('close');
  }

  function handleClickOutside(event: MouseEvent) {
    const target = event.target as Element;
    if (!target.closest('.navigation-container')) {
      // Ya no hay categorías que cerrar
    }
  }

  // Función para verificar si una ruta está activa
  function isActive(path: string): boolean {
    // Normalizar rutas para comparación
    const normalizedCurrent = currentPath.endsWith('/') && currentPath !== '/' ?
      currentPath.slice(0, -1) : currentPath;
    const normalizedPath = path.endsWith('/') && path !== '/' ?
      path.slice(0, -1) : path;

    // Casos especiales
    if (path === '/tienda') {
      return normalizedCurrent === '/' || normalizedCurrent === '/tienda';
    }

    // Comparación exacta o con prefijo
    return normalizedCurrent === normalizedPath ||
           (path === '/productos' && normalizedCurrent.startsWith('/productos')) ||
           (path === '/categorias' && normalizedCurrent.startsWith('/categorias')) ||
           (path === '/ofertas' && normalizedCurrent.startsWith('/ofertas')) ||
           (path === '/servicios' && normalizedCurrent.startsWith('/servicios')) ||
           (path === '/garantias' && normalizedCurrent.startsWith('/garantias')) ||
           (path === '/nosotros' && normalizedCurrent.startsWith('/nosotros'));
  }

  function updateCurrentPath() {
    currentPath = window.location.pathname;
  }

  onMount(() => {
    // Obtener la ruta actual al montar el componente
    updateCurrentPath();

    // Función para manejar cambios de navegación
    const handleNavigation = () => {
      // Usar setTimeout para asegurar que la URL ya cambió
      setTimeout(() => {
        updateCurrentPath();
      }, 10);
    };

    // Escuchar múltiples eventos de navegación
    window.addEventListener('popstate', handleNavigation);
    window.addEventListener('hashchange', handleNavigation);

    // Para Astro, escuchar eventos específicos
    document.addEventListener('astro:page-load', handleNavigation);
    document.addEventListener('astro:after-swap', handleNavigation);

    // Observar cambios en la URL usando MutationObserver como fallback
    const observer = new MutationObserver(() => {
      const newPath = window.location.pathname;
      if (newPath !== currentPath) {
        updateCurrentPath();
      }
    });

    observer.observe(document, {
      subtree: true,
      childList: true
    });

    // Verificar cambios cada segundo como último recurso
    const interval = setInterval(() => {
      const newPath = window.location.pathname;
      if (newPath !== currentPath) {
        updateCurrentPath();
      }
    }, 1000);

    document.addEventListener('click', handleClickOutside);

    return () => {
      document.removeEventListener('click', handleClickOutside);
      window.removeEventListener('popstate', handleNavigation);
      window.removeEventListener('hashchange', handleNavigation);
      document.removeEventListener('astro:page-load', handleNavigation);
      document.removeEventListener('astro:after-swap', handleNavigation);
      observer.disconnect();
      clearInterval(interval);
    };
  });
</script>

<div class="navigation-container">
  {#if isMobile}
    <!-- Navegación móvil -->
    {#if isOpen}
      <div class="fixed inset-0 z-50 overflow-y-auto bg-white">
        <!-- Header del menú móvil -->
        <div class="flex items-center justify-between p-4 border-b border-surface-200">
          <h2 class="text-lg font-semibold text-surface-900">Menú</h2>
          <button
            type="button"
            class="p-2 text-surface-400 hover:text-surface-600"
            on:click={closeMenu}
            aria-label="Cerrar menú"
          >
            <svg class="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>

        <!-- Enlaces de navegación -->
        <nav class="flex flex-col py-2">
          <a href="/tienda" class="block px-4 py-3 hover:bg-surface-50 {isActive('/tienda') ? 'text-primary-600 bg-primary-50 font-medium' : 'text-surface-700'}" on:click={closeMenu}>
            🏪 Tienda
          </a>
          <a href="/productos" class="block px-4 py-3 hover:bg-surface-50 {isActive('/productos') ? 'text-primary-600 bg-primary-50 font-medium' : 'text-surface-700'}" on:click={closeMenu}>
            📱 Productos
          </a>
          <a href="/categorias" class="block px-4 py-3 hover:bg-surface-50 {isActive('/categorias') ? 'text-primary-600 bg-primary-50 font-medium' : 'text-surface-700'}" on:click={closeMenu}>
            📂 Categorías
          </a>
          <a href="/ofertas" class="block px-4 py-3 font-medium hover:bg-surface-50 {isActive('/ofertas') ? 'text-accent-700 bg-accent-50' : 'text-accent-600'}" on:click={closeMenu}>
            🔥 Ofertas
          </a>
          <a href="/servicios" class="block px-4 py-3 hover:bg-surface-50 {isActive('/servicios') ? 'text-primary-600 bg-primary-50 font-medium' : 'text-surface-700'}" on:click={closeMenu}>
            🔧 Servicios
          </a>
          <a href="/garantias" class="block px-4 py-3 hover:bg-surface-50 {isActive('/garantias') ? 'text-primary-600 bg-primary-50 font-medium' : 'text-surface-700'}" on:click={closeMenu}>
            🛡️ Garantías
          </a>
          <a href="/nosotros" class="block px-4 py-3 hover:bg-surface-50 {isActive('/nosotros') ? 'text-primary-600 bg-primary-50 font-medium' : 'text-surface-700'}" on:click={closeMenu}>
            🏢 Nosotros
          </a>
        </nav>

        <!-- Enlaces adicionales (Mi cuenta, Ayuda) -->
        <div class="border-t border-surface-200 mt-4 py-2">
          {#if isAuthenticated}
            <a href="/cuenta/perfil" class="block px-4 py-3 text-surface-700 hover:bg-surface-50" on:click={closeMenu}>
              👤 Mi perfil
            </a>
            <a href="/cuenta/pedidos" class="block px-4 py-3 text-surface-700 hover:bg-surface-50" on:click={closeMenu}>
              📦 Mis pedidos
            </a>
          {:else}
            <a href="/auth" class="block px-4 py-3 text-surface-700 hover:bg-surface-50" on:click={closeMenu}>
              👤 Iniciar sesión
            </a>
          {/if}

        </div>
      </div>
    {/if}
  {:else}
    <!-- Navegación desktop -->
    <nav class="hidden lg:flex items-center space-x-8">
      <!-- Enlaces rápidos -->
      <a href="/tienda" class="font-medium transition-colors relative {isActive('/tienda') ? 'text-primary-600 font-bold' : 'text-surface-700 hover:text-primary-600'}">
        Tienda
        {#if isActive('/tienda')}
          <span class="absolute bottom-[-8px] left-0 right-0 h-1 bg-primary-600 rounded-full"></span>
        {/if}
      </a>
      <a href="/productos" class="font-medium transition-colors relative {isActive('/productos') ? 'text-primary-600 font-bold' : 'text-surface-700 hover:text-primary-600'}">
        Productos
        {#if isActive('/productos')}
          <span class="absolute bottom-[-8px] left-0 right-0 h-1 bg-primary-600 rounded-full"></span>
        {/if}
      </a>
      <a href="/categorias" class="font-medium transition-colors relative {isActive('/categorias') ? 'text-primary-600 font-bold' : 'text-surface-700 hover:text-primary-600'}">
        Categorías
        {#if isActive('/categorias')}
          <span class="absolute bottom-[-8px] left-0 right-0 h-1 bg-primary-600 rounded-full"></span>
        {/if}
      </a>
      <a href="/ofertas" class="font-medium transition-colors relative {isActive('/ofertas') ? 'text-accent-700 font-bold' : 'text-accent-600 hover:text-accent-700'}">
        🔥 Ofertas
        {#if isActive('/ofertas')}
          <span class="absolute bottom-[-8px] left-0 right-0 h-1 bg-accent-600 rounded-full"></span>
        {/if}
      </a>

      <!-- Enlaces corporativos -->
      <a href="/servicios" class="font-medium transition-colors relative {isActive('/servicios') ? 'text-primary-600 font-bold' : 'text-surface-700 hover:text-primary-600'}">
        Servicios
        {#if isActive('/servicios')}
          <span class="absolute bottom-[-8px] left-0 right-0 h-1 bg-primary-600 rounded-full"></span>
        {/if}
      </a>
      <a href="/garantias" class="font-medium transition-colors relative {isActive('/garantias') ? 'text-primary-600 font-bold' : 'text-surface-700 hover:text-primary-600'}">
        Garantías
        {#if isActive('/garantias')}
          <span class="absolute bottom-[-8px] left-0 right-0 h-1 bg-primary-600 rounded-full"></span>
        {/if}
      </a>
      <a href="/nosotros" class="font-medium transition-colors relative {isActive('/nosotros') ? 'text-primary-600 font-bold' : 'text-surface-700 hover:text-primary-600'}">
        Nosotros
        {#if isActive('/nosotros')}
          <span class="absolute bottom-[-8px] left-0 right-0 h-1 bg-primary-600 rounded-full"></span>
        {/if}
      </a>

    </nav>
  {/if}
</div>