<script lang="ts">
  import { onMount } from 'svelte';
  import SearchBar from './SearchBar.svelte';
  import Navigation from './Navigation.svelte';
  import CartIcon from './CartIcon.svelte';

  let mobileMenuOpen = false;
  let mobileSearchOpen = false;

  // Instancias de componentes
  let cartIconComponent: CartIcon;
  let mobileSearchComponent: SearchBar;
  let desktopSearchComponent: SearchBar;
  let mobileNavigationComponent: Navigation;
  let desktopNavigationComponent: Navigation;

  function toggleMobileMenu() {
    mobileMenuOpen = !mobileMenuOpen;
  }

  function toggleMobileSearch() {
    mobileSearchOpen = !mobileSearchOpen;
    // Sincronizar con el elemento del header
    const searchExpanded = document.getElementById('mobile-search-expanded');
    if (searchExpanded) {
      if (mobileSearchOpen) {
        searchExpanded.classList.remove('hidden');
      } else {
        searchExpanded.classList.add('hidden');
      }
    }
  }

  function closeMobileMenu() {
    mobileMenuOpen = false;
  }

  function openCart() {
    // Aquí implementaremos el drawer del carrito más adelante
    console.log('Abrir carrito');
  }

  onMount(() => {
    // Escuchar eventos globales del header
    const handleToggleMobileMenu = () => toggleMobileMenu();

    window.addEventListener('toggle-mobile-menu', handleToggleMobileMenu);

    return () => {
      window.removeEventListener('toggle-mobile-menu', handleToggleMobileMenu);
    };
  });
</script>

<!-- Desktop Navigation (en header secundario) -->
<div id="desktop-navigation-mount" style="display: none;">
  <Navigation bind:this={desktopNavigationComponent} isMobile={false} />
</div>

<!-- Desktop Search -->
<div id="desktop-search-mount" style="display: none;">
  <SearchBar bind:this={desktopSearchComponent} />
</div>

<!-- Mobile Search Icon -->
<div id="mobile-search-mount" style="display: none;">
  <SearchBar bind:this={mobileSearchComponent} compact={true} on:search={toggleMobileSearch} />
</div>

<!-- Mobile Search Full -->
<div id="mobile-search-full-mount" style="display: none;">
  <SearchBar placeholder="¿Qué estás buscando?" />
</div>

<!-- Cart Icon -->
<div id="cart-icon-mount" style="display: none;">
  <CartIcon bind:this={cartIconComponent} on:open-cart={openCart} />
</div>

<!-- Mobile Navigation -->
<div id="mobile-navigation-mount" style="display: none;">
  <Navigation
    bind:this={mobileNavigationComponent}
    isMobile={true}
    bind:isOpen={mobileMenuOpen}
    on:close={closeMobileMenu}
  />
</div>

<script>
  // Función para montar componentes en el DOM una vez que esté listo
  function mountComponents() {
    // Desktop navigation
    const desktopNavTarget = document.getElementById('desktop-navigation-full');
    const desktopNavMount = document.getElementById('desktop-navigation-mount');
    if (desktopNavTarget && desktopNavMount) {
      desktopNavTarget.appendChild(desktopNavMount);
      desktopNavMount.style.display = 'block';
    }

    // Desktop search
    const desktopSearchTarget = document.getElementById('desktop-search');
    const desktopSearchMount = document.getElementById('desktop-search-mount');
    if (desktopSearchTarget && desktopSearchMount) {
      desktopSearchTarget.appendChild(desktopSearchMount);
      desktopSearchMount.style.display = 'block';
    }

    // Mobile search icon
    const mobileSearchTarget = document.getElementById('mobile-search');
    const mobileSearchMount = document.getElementById('mobile-search-mount');
    if (mobileSearchTarget && mobileSearchMount) {
      mobileSearchTarget.appendChild(mobileSearchMount);
      mobileSearchMount.style.display = 'block';
    }

    // Mobile search full
    const mobileSearchFullTarget = document.getElementById('mobile-search-full');
    const mobileSearchFullMount = document.getElementById('mobile-search-full-mount');
    if (mobileSearchFullTarget && mobileSearchFullMount) {
      mobileSearchFullTarget.appendChild(mobileSearchFullMount);
      mobileSearchFullMount.style.display = 'block';
    }

    // Cart icon
    const cartTarget = document.getElementById('cart-icon');
    const cartMount = document.getElementById('cart-icon-mount');
    if (cartTarget && cartMount) {
      cartTarget.appendChild(cartMount);
      cartMount.style.display = 'block';
    }

    // Mobile navigation
    const mobileNavTarget = document.getElementById('mobile-navigation');
    const mobileNavMount = document.getElementById('mobile-navigation-mount');
    if (mobileNavTarget && mobileNavMount) {
      mobileNavTarget.appendChild(mobileNavMount);
      mobileNavMount.style.display = 'block';
    }
  }

  // Montar cuando el componente esté listo
  onMount(() => {
    // Pequeño delay para asegurar que el DOM del header esté listo
    setTimeout(mountComponents, 10);
  });
</script>