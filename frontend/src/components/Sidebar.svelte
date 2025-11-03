<script lang="ts">
  import { onMount } from 'svelte';
  import { fade } from 'svelte/transition';
  import { authStore, currentUser } from '../lib/stores/auth';
  import { authAPI } from '../lib/api/auth';
  import { notifications } from '../lib/stores/notifications';
  import { systemNotifications } from '../lib/stores/systemNotifications';
  import { loadUserPermissions, clearUserPermissions, createPermissionStore, createAnyPermissionStore } from '../lib/stores/permissions';
  import NotificationBell from './NotificationBell.svelte';

  // Permission stores for menu items
  const canViewRoles = createPermissionStore('roles.read');
  const canViewPermissions = createPermissionStore('permissions.read');
  const canViewUsers = createPermissionStore('users.read');
  const canViewReports = createAnyPermissionStore(['reportes.ventas', 'reportes.inventario', 'reportes.clientes', 'reportes.financieros']);
  const canViewProducts = createPermissionStore('productos.read');
  const canViewSales = createPermissionStore('ventas.read');
  const canViewPurchases = createPermissionStore('compras.read');
  const canViewDevoluciones = createPermissionStore('devoluciones.read');
  const canViewCustomers = createPermissionStore('clientes.read');
  const canViewSuppliers = createPermissionStore('proveedores.read');
  const canViewCashbox = createPermissionStore('cajas.read');
  const canViewTransactions = createPermissionStore('transacciones.read');
  const canViewBranches = createPermissionStore('sucursales.read');
  const canViewConfiguration = createPermissionStore('configuracion.read');
  const canApproveSales = createPermissionStore('ventas.authorize');
  const canValidateSales = createPermissionStore('ventas.authorize');
  const canApprovePurchases = createPermissionStore('compras.authorize');
  const canValidatePurchases = createPermissionStore('compras.authorize');
  const canViewTipos = createPermissionStore('tipos.read');
  const canViewClases = createPermissionStore('clases.read');
  const canViewStock = createPermissionStore('stock.read');
  const canViewPedidos = createPermissionStore('pedidos.read');


  import {
    Home,
    User,
    Users,
    Building2,
    Settings,
    LogOut,
    Menu,
    X,
    ShoppingBag,
    Folder,
    Package,
    UserCheck,
    Truck,
    ShoppingCart,
    Wallet,
    Receipt,
    ArrowLeftRight,
    BarChart3,
    Calculator,
    CreditCard,
    TrendingUp,
    FileText,
    Activity,
    PackageCheck,
    PackageX,
    AlertTriangle,
    Shield,
    Key
  } from 'lucide-svelte';

  let isMobileMenuOpen = false;

  // Navigation items with dynamic active state
  let currentPath = '';

  const navItems = [
    // Dashboard
    { name: 'Inicio', icon: Home, href: '/panel/' },

    // Operaciones principales
    { name: 'Ventas', icon: ShoppingCart, href: '/panel/ventas' },
    { name: 'Compras', icon: PackageCheck, href: '/panel/compras' },
    { name: 'Devoluciones', icon: PackageX, href: '/panel/devoluciones' },
    { name: 'Pedidos en Línea', icon: Activity, href: '/panel/ventas-online' },

    // Catálogo
    { name: 'Productos', icon: Package, href: '/panel/productos' },
    { name: 'Notificaciones de Stock', icon: AlertTriangle, href: '/panel/umbrales-stock' },
    { name: 'Tipos de Categoría', icon: Folder, href: '/panel/categorias/tipos' },
    { name: 'Clases de Categoría', icon: ShoppingBag, href: '/panel/categorias/clases' },

    // Terceros
    { name: 'Clientes', icon: UserCheck, href: '/panel/clientes' },
    { name: 'Proveedores', icon: Truck, href: '/panel/proveedores' },

    // Finanzas
    { name: 'Cajas', icon: Wallet, href: '/panel/cajas' },
    { name: 'Transacciones', icon: ArrowLeftRight, href: '/panel/transacciones' },

    // Reportes
    { name: 'Reportes', icon: FileText, href: '/panel/reportes' },

    // Administración
    { name: 'Roles', icon: Shield, href: '/panel/roles' },
    { name: 'Permisos', icon: Key, href: '/panel/permisos' },
    { name: 'Usuarios', icon: Users, href: '/panel/usuarios' },
    { name: 'Sucursales', icon: Building2, href: '/panel/sucursales' },
    { name: 'Configuración', icon: Settings, href: '/panel/configuracion' },

    // Usuario
    { name: 'Mi Perfil', icon: User, href: '/panel/perfil' },
  ];

  // Function to check if a navigation item is active
  const isActive = (href: string) => {
    if (typeof window !== 'undefined') {
      const path = window.location.pathname;
      if (href === '/panel/') {
        return path === '/panel/' || path === '/panel';
      }
      // Para reportes, activar si la ruta empieza con /panel/reportes
      if (href === '/panel/reportes') {
        return path.startsWith('/panel/reportes');
      }
      return path === href;
    }
    return false;
  };

  // Update current path when component mounts
  onMount(() => {
    if (typeof window !== 'undefined') {
      currentPath = window.location.pathname;
    }
  });

  const handleLogout = async () => {
    try {
      await authAPI.logout();
      authStore.logout();
      clearUserPermissions(); // Clear permissions on logout

      notifications.add({
        type: 'success',
        title: 'Sesión cerrada',
        message: '¡Hasta luego!',
        duration: 3000
      });
    } catch (error) {
      // Even if API call fails, logout locally
      authStore.logout();
      clearUserPermissions(); // Clear permissions on logout

      notifications.add({
        type: 'info',
        title: 'Sesión cerrada',
        message: 'Has cerrado sesión correctamente',
        duration: 3000
      });
    }
  };

  const toggleMobileMenu = () => {
    isMobileMenuOpen = !isMobileMenuOpen;
  };

  // Close mobile menu when clicking outside
  const handleClickOutside = (event: MouseEvent) => {
    const target = event.target as HTMLElement;
    if (!target.closest('.sidebar') && !target.closest('.mobile-menu-button') && isMobileMenuOpen) {
      isMobileMenuOpen = false;
    }
  };

  // Get user initials for avatar
  $: userInitials = $currentUser
    ? `${$currentUser.first_name.charAt(0)}${$currentUser.last_name.charAt(0)}`.toUpperCase()
    : 'U';

  // Initialize system notifications and permissions when user is authenticated
  $: if ($currentUser && $authStore.tokens?.access_token) {
    systemNotifications.initialize($authStore.tokens.access_token);
    loadUserPermissions();
  }
</script>

<svelte:body on:click={handleClickOutside} />

<!-- Mobile menu button (only visible on small screens) -->
<div class="lg:hidden fixed top-4 left-4 z-50">
  <button
    on:click={toggleMobileMenu}
    type="button"
    class="mobile-menu-button bg-white p-3 rounded-lg shadow-lg border border-gray-200 hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-primary-500 transition-all duration-200 active:scale-95 flex items-center justify-center"
    aria-label="Toggle menu"
  >
    {#if isMobileMenuOpen}
      <X class="h-6 w-6 text-gray-700 pointer-events-none" />
    {:else}
      <Menu class="h-6 w-6 text-gray-700 pointer-events-none" />
    {/if}
  </button>
</div>

<!-- Sidebar -->
<aside class="sidebar fixed top-0 left-0 z-40 h-screen w-64 bg-white border-r border-gray-200 transform transition-transform duration-300 ease-in-out lg:translate-x-0 {isMobileMenuOpen ? 'translate-x-0' : '-translate-x-full'} flex flex-col">
  <!-- Logo/Brand -->
  <div class="flex items-center justify-center h-16 border-b border-gray-200 bg-gradient-to-r from-primary-600 to-primary-700">
    <div class="flex items-center">
      <ShoppingBag class="h-8 w-8 text-white mr-2" />
      <h1 class="text-xl font-bold text-white">CompraFácil</h1>
    </div>
  </div>

  <!-- User Profile Section -->
  <div class="p-4 border-b border-gray-200">
    <div class="flex items-center space-x-3">
      <!-- Avatar -->
      <div class="flex-shrink-0">
        <div class="w-10 h-10 bg-gradient-to-r from-primary-500 to-primary-600 rounded-full flex items-center justify-center text-white font-semibold text-sm">
          {userInitials}
        </div>
      </div>
      <!-- User Info -->
      <div class="flex-1 min-w-0">
        <p class="text-sm font-medium text-gray-900 truncate">
          {$currentUser?.first_name} {$currentUser?.last_name}
        </p>
        <p class="text-xs text-gray-500 truncate">
          {$currentUser?.email}
        </p>
      </div>
      <!-- Notification Bell -->
      <div class="flex-shrink-0">
        <NotificationBell />
      </div>
    </div>
  </div>

  <!-- Navigation -->
  <nav class="flex-1 px-4 py-6 space-y-2 overflow-y-auto">
    {#each navItems as item}
      <!-- Determinar si mostrar el item según permisos -->
      {#if (
        item.href === '/panel/' ||
        item.href === '/panel/perfil' ||
        (item.href === '/panel/ventas' && $canViewSales) ||
        (item.href === '/panel/compras' && $canViewPurchases) ||
        (item.href === '/panel/devoluciones' && $canViewDevoluciones) ||
        (item.href === '/panel/ventas-online' && ($canViewPedidos || $canViewSales)) ||
        (item.href === '/panel/productos' && $canViewProducts) ||
        (item.href === '/panel/umbrales-stock' && ($canViewProducts || $canViewStock)) ||
        (item.href === '/panel/categorias/tipos' && ($canViewTipos || $canViewProducts)) ||
        (item.href === '/panel/categorias/clases' && ($canViewClases || $canViewProducts)) ||
        (item.href === '/panel/clientes' && $canViewCustomers) ||
        (item.href === '/panel/proveedores' && $canViewSuppliers) ||
        (item.href === '/panel/cajas' && $canViewCashbox) ||
        (item.href === '/panel/transacciones' && $canViewTransactions) ||
        (item.href === '/panel/reportes' && $canViewReports) ||
        (item.href === '/panel/roles' && $canViewRoles) ||
        (item.href === '/panel/permisos' && $canViewPermissions) ||
        (item.href === '/panel/usuarios' && $canViewUsers) ||
        (item.href === '/panel/sucursales' && $canViewBranches) ||
        (item.href === '/panel/configuracion' && $canViewConfiguration)
      )}
        <a
          href={item.href}
          class="group flex items-center justify-between px-3 py-2.5 text-sm font-medium rounded-lg transition-colors {isActive(item.href)
            ? 'bg-primary-50 text-primary-700 border-r-2 border-primary-700'
            : 'text-gray-700 hover:bg-gray-50 hover:text-gray-900'}"
        >
          <div class="flex items-center">
            <svelte:component
              this={item.icon}
              class="mr-3 h-5 w-5 {isActive(item.href) ? 'text-primary-500' : 'text-gray-400 group-hover:text-gray-500'}"
            />
            {item.name}
          </div>
          {#if item.badge}
            <span class="inline-flex items-center justify-center px-2 py-0.5 text-xs font-bold leading-none text-white bg-blue-600 rounded-full">
              Online
            </span>
          {/if}
        </a>
      {/if}
    {/each}
  </nav>

  <!-- Logout Button -->
  <div class="p-4 border-t border-gray-200">
    <button
      on:click={handleLogout}
      class="group flex items-center w-full px-3 py-2.5 text-sm font-medium text-gray-700 rounded-lg hover:bg-red-50 hover:text-red-700 transition-colors"
    >
      <LogOut class="mr-3 h-5 w-5 text-gray-400 group-hover:text-red-500" />
      Cerrar Sesión
    </button>
  </div>
</aside>

<!-- Mobile overlay (only on small screens) -->
{#if isMobileMenuOpen}
  <div
    class="fixed inset-0 z-30 bg-black bg-opacity-50 lg:hidden transition-opacity duration-300"
    role="button"
    tabindex="0"
    on:click={toggleMobileMenu}
    on:keydown={(e) => e.key === 'Escape' && toggleMobileMenu()}
    aria-label="Cerrar menú"
    in:fade={{duration: 300}}
    out:fade={{duration: 300}}
  ></div>
{/if}

<style>
  /* Ensure smooth transitions */
  .sidebar {
    transition-property: transform;
    transition-timing-function: cubic-bezier(0.4, 0, 0.2, 1);
    transition-duration: 300ms;
  }

  /* Custom scrollbar for navigation */
  nav::-webkit-scrollbar {
    width: 4px;
  }

  nav::-webkit-scrollbar-track {
    background: transparent;
  }

  nav::-webkit-scrollbar-thumb {
    background: #d1d5db;
    border-radius: 2px;
  }

  nav::-webkit-scrollbar-thumb:hover {
    background: #9ca3af;
  }
</style>
