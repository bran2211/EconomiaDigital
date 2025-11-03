<script lang="ts">
  import { onMount } from 'svelte';
  import SearchBar from './SearchBar.svelte';
  import Navigation from './Navigation.svelte';
  import CartIcon from './CartIcon.svelte';
  import CartDrawer from './CartDrawer.svelte';
  import AuthHeader from '../AuthHeader.svelte';
  import WhatsAppLink from './WhatsAppLink.svelte';
  import { currentUser } from '../../lib/stores/auth';

  let isCartOpen = false;
  let isMobileMenuOpen = false;

  onMount(() => {
    updateActiveNav();
  });

  function updateActiveNav() {
    const currentPath = window.location.pathname;
    const navItems = document.querySelectorAll('.nav-item');

    navItems.forEach((item) => {
      const itemPath = item.getAttribute('data-nav-item');
      const isOfertas = item.classList.contains('nav-ofertas');

      // Remover clases activas
      item.classList.remove('text-primary-600', 'bg-primary-50', 'text-accent-700', 'bg-accent-50');

      // Restaurar clases por defecto
      if (isOfertas) {
        item.classList.add('text-accent-600');
      } else {
        item.classList.add('text-surface-700');
      }

      // Aplicar clases activas si corresponde
      if (itemPath === '/tienda' && (currentPath === '/' || currentPath === '/tienda')) {
        item.classList.remove('text-surface-700');
        item.classList.add('text-primary-600', 'bg-primary-50');
      } else if (itemPath && itemPath !== '/tienda' && currentPath.startsWith(itemPath)) {
        if (isOfertas) {
          item.classList.remove('text-accent-600');
          item.classList.add('text-accent-700', 'bg-accent-50');
        } else {
          item.classList.remove('text-surface-700');
          item.classList.add('text-primary-600', 'bg-primary-50');
        }
      }
    });
  }

  function openCart() {
    isCartOpen = true;
  }

  function closeCart() {
    isCartOpen = false;
  }

  function toggleMobileMenu() {
    isMobileMenuOpen = !isMobileMenuOpen;
  }
</script>

<header class="bg-white shadow-sm border-b border-surface-200 sticky top-0 z-40">
  <!-- Header principal -->
  <div class="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
    <div class="flex items-center justify-between h-16 lg:h-20">

      <!-- Mobile: Hamburger + Logo -->
      <div class="flex items-center lg:hidden">
        <button
          type="button"
          class="p-2 text-surface-600 hover:text-primary-600 transition-colors"
          aria-label="Abrir menú de navegación"
          on:click={toggleMobileMenu}
        >
          <svg class="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 6h16M4 12h16M4 18h16" />
          </svg>
        </button>
      </div>

      <!-- Logo -->
      <div class="flex-shrink-0">
        <a href="/" class="flex items-center">
          <div class="text-2xl lg:text-3xl font-bold text-primary-600">
            INSSA
          </div>
          <div class="hidden sm:block ml-2 text-xs text-surface-500 font-medium">
            Guatemala
          </div>
        </a>
      </div>

      <!-- Desktop: SearchBar -->
      <div class="hidden lg:block flex-1 max-w-lg mx-8">
        <SearchBar />
      </div>

      <!-- Actions -->
      <div class="flex items-center space-x-2 lg:space-x-4">

        <!-- Mobile: Search icon -->
        <div class="lg:hidden">
          <SearchBar compact={true} />
        </div>

        <!-- Mobile: Panel Admin Button (solo si está autenticado) -->
        {#if $currentUser}
          <a
            href="/panel"
            class="lg:hidden inline-flex items-center justify-center p-2 text-white bg-blue-600 hover:bg-blue-700 rounded-lg transition-all duration-200"
            title="Panel Administrativo"
          >
            <svg class="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z" />
            </svg>
          </a>
        {/if}

        <!-- Autenticación -->
        <div class="hidden lg:block">
          <AuthHeader />
        </div>

        <!-- Cart -->
        <CartIcon on:open-cart={openCart} />
      </div>
    </div>
  </div>

  <!-- Desktop: Navegación principal -->
  <div class="desktop-nav-debug hidden lg:block border-t border-surface-100 bg-surface-50">
    <div class="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
      <div class="flex items-center justify-between h-12">
        <nav class="flex items-center space-x-1">
          <a href="/tienda" data-nav-item="/tienda" class="nav-item font-medium px-4 py-2 rounded-md transition-all duration-200 text-surface-700 hover:text-primary-600 hover:bg-primary-50">
            Tienda
          </a>
          <a href="/productos" data-nav-item="/productos" class="nav-item font-medium px-4 py-2 rounded-md transition-all duration-200 text-surface-700 hover:text-primary-600 hover:bg-primary-50">
            Productos
          </a>
          <a href="/categorias" data-nav-item="/categorias" class="nav-item font-medium px-4 py-2 rounded-md transition-all duration-200 text-surface-700 hover:text-primary-600 hover:bg-primary-50">
            Categorías
          </a>
          <a href="/ofertas" data-nav-item="/ofertas" class="nav-item nav-ofertas font-medium px-4 py-2 rounded-md transition-all duration-200 text-accent-600 hover:text-accent-700 hover:bg-accent-50">
            🔥 Ofertas
          </a>
          <a href="/servicios" data-nav-item="/servicios" class="nav-item font-medium px-4 py-2 rounded-md transition-all duration-200 text-surface-700 hover:text-primary-600 hover:bg-primary-50">
            Servicios
          </a>
          <a href="/garantias" data-nav-item="/garantias" class="nav-item font-medium px-4 py-2 rounded-md transition-all duration-200 text-surface-700 hover:text-primary-600 hover:bg-primary-50">
            Garantías
          </a>
          <a href="/nosotros" data-nav-item="/nosotros" class="nav-item font-medium px-4 py-2 rounded-md transition-all duration-200 text-surface-700 hover:text-primary-600 hover:bg-primary-50">
            Nosotros
          </a>
        </nav>

        <!-- Enlaces rápidos -->
        <div class="flex items-center space-x-4 text-sm">
          {#if $currentUser}
            <a
              href="/panel"
              class="inline-flex items-center gap-2 text-white bg-gradient-to-r from-blue-600 to-blue-700 hover:from-blue-700 hover:to-blue-800 px-4 py-2 rounded-lg font-medium shadow-sm hover:shadow-md transition-all duration-200"
            >
              <svg class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z" />
              </svg>
              Panel Admin
            </a>
          {/if}
          <WhatsAppLink
            message="¡Hola! Necesito ayuda con mi compra en su tienda online."
            className="text-surface-600 hover:text-primary-600 hover:bg-primary-50 px-3 py-2 rounded-md transition-all duration-200"
            children="💬 Ayuda por WhatsApp"
          />
        </div>
      </div>
    </div>
  </div>
</header>

<!-- Mobile Navigation -->
<div class="mobile-nav-debug">
  <Navigation isMobile={true} isOpen={isMobileMenuOpen} isAuthenticated={$currentUser ? true : false} />
</div>

<!-- Cart Drawer -->
<CartDrawer isOpen={isCartOpen} on:close={closeCart} />