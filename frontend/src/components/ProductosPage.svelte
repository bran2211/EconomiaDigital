<script lang="ts">
  import { onMount } from 'svelte';
  import {
    Plus,
    Search,
    Edit,
    Trash2,
    MoreVertical,
    ChevronLeft,
    ChevronRight,
    Package,
    Calendar,
    Shield,
    Power,
    PowerOff,
    AlertTriangle,
    Eye,
    BarChart3,
    Settings,
    Warehouse
  } from 'lucide-svelte';
  import { productosAPI, type Producto, type PaginatedResponse, type ProductoListParams } from '../lib/api/productos';
  import { notifications } from '../lib/stores/notifications';
  import { currentUser } from '../lib/stores/auth';
  import { createPermissionStore } from '../lib/stores/permissions';
  import CreateProductoModal from './CreateProductoModal.svelte';
  import EditProductoModal from './EditProductoModal.svelte';
  import ConfirmModal from './ConfirmModal.svelte';
  import LoadingSpinner from './LoadingSpinner.svelte';
  import SimpleStockModal from './SimpleStockModal.svelte';
  import KardexDrawer from './KardexDrawer.svelte';

  // Permisos reactivos
  const canCreateProducts = createPermissionStore('productos.create');
  const canUpdateProducts = createPermissionStore('productos.update');
  const canDeleteProducts = createPermissionStore('productos.delete');

  let productos: Producto[] = [];
  let pagination = {
    page: 1,
    limit: 10,
    total: 0,
    total_pages: 1,
    has_next: false,
    has_prev: false
  };
  
  let loading = false;
  let searchTerm = '';
  let statusFilter: boolean | '' = '';
  let tipoFilter: number | '' = '';
  let claseFilter: number | '' = '';
  
  // Modals
  let showCreateModal = false;
  let showEditModal = false;
  let editingProduct: Producto | null = null;
  let showKardexDrawer = false;
  let kardexProductId: number | null = null;
  let showConfirmDelete = false;
  let productToDelete: Producto | null = null;
  let showStockModal = false;
  let stockProductId: number | null = null;

  // Catalogs
  let tipos: any[] = [];
  let clases: any[] = [];

  const getStatusBadgeClass = (isActive: boolean) => {
    return isActive 
      ? 'bg-green-100 text-green-800' 
      : 'bg-red-100 text-red-800';
  };

  const formatCurrency = (value: string | number) => {
    const numValue = typeof value === 'string' ? parseFloat(value) : value;
    return numValue.toLocaleString('es-GT', {
      style: 'currency',
      currency: 'GTQ',
      minimumFractionDigits: 2
    });
  };

  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleDateString('es-ES', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    });
  };

  async function loadCatalogs() {
    try {
      const [tiposResponse, clasesResponse] = await Promise.all([
        productosAPI.getTipos(),
        productosAPI.getClases()
      ]);
      tipos = tiposResponse;
      clases = clasesResponse;
    } catch (error) {
      console.warn('Error loading catalogs:', error);
    }
  }

  async function loadProductos() {
    if (loading) return;
    
    loading = true;
    try {
      const params: ProductoListParams = {
        page: pagination.page,
        limit: pagination.limit,
        search: searchTerm || undefined,
        tipo_id: tipoFilter || undefined,
        clase_id: claseFilter || undefined,
        is_status: statusFilter === '' ? undefined : statusFilter,
        order_by: 'created_at',
        order: 'desc'
      };

      const response = await productosAPI.getAll(params);
      
      if (response.productos && Array.isArray(response.productos)) {
        productos = response.productos;
      } else if (response.items && Array.isArray(response.items)) {
        productos = response.items;
      } else {
        productos = [];
      }
      
      pagination = {
        page: response.page,
        limit: response.limit,
        total: response.total,
        total_pages: response.pages,
        has_next: response.has_next || false,
        has_prev: response.has_prev || false
      };
    } catch (error) {
      notifications.add({
        type: 'error',
        title: 'Error',
        message: error instanceof Error ? error.message : 'Error al cargar productos',
        duration: 5000
      });
      productos = [];
    } finally {
      loading = false;
    }
  }

  function handleSearch() {
    pagination.page = 1;
    loadProductos();
  }

  function handleFilterChange() {
    pagination.page = 1;
    loadProductos();
  }

  function goToPage(page: number) {
    pagination.page = page;
    loadProductos();
  }

  function openCreateModal() {
    showCreateModal = true;
  }

  function openEditModal(product: Producto) {
    editingProduct = product;
    showEditModal = true;
  }

  function openDeleteConfirm(product: Producto) {
    productToDelete = product;
    showConfirmDelete = true;
  }

  async function handleDeleteProduct() {
    if (!productToDelete) return;

    try {
      await productosAPI.delete(productToDelete.id);
      
      notifications.add({
        type: 'success',
        title: 'Producto eliminado',
        message: `El producto ${productToDelete.nombre} ha sido eliminado exitosamente`,
        duration: 3000
      });
      
      showConfirmDelete = false;
      productToDelete = null;
      loadProductos();
    } catch (error) {
      notifications.add({
        type: 'error',
        title: 'Error',
        message: error instanceof Error ? error.message : 'Error al eliminar producto',
        duration: 5000
      });
    }
  }

  async function toggleProductStatus(product: Producto) {
    try {
      if (product.is_status) {
        await productosAPI.deactivate(product.id);
        notifications.add({
          type: 'success',
          title: 'Producto desactivado',
          message: `El producto ${product.nombre} ha sido desactivado`,
          duration: 3000
        });
      } else {
        await productosAPI.activate(product.id);
        notifications.add({
          type: 'success',
          title: 'Producto activado',
          message: `El producto ${product.nombre} ha sido activado`,
          duration: 3000
        });
      }
      
      loadProductos();
    } catch (error) {
      notifications.add({
        type: 'error',
        title: 'Error',
        message: error instanceof Error ? error.message : 'Error al cambiar estado del producto',
        duration: 5000
      });
    }
  }

  function handleProductCreated() {
    showCreateModal = false;
    loadProductos();
  }

  async function handleProductUpdated(event: CustomEvent<Producto>) {
    const updatedProduct = event.detail;
    
    // Update the product in the current list (optimistic update)
    const index = productos.findIndex(p => p.id === updatedProduct.id);
    if (index !== -1) {
      productos[index] = updatedProduct;
      productos = [...productos]; // Trigger reactivity
    }
    
    showEditModal = false;
    editingProduct = null;
  }

  function openStockManagementModal(producto_id: number) {
    stockProductId = producto_id;
    showStockModal = true;
  }

  function closeStockModal() {
    showStockModal = false;
    stockProductId = null;
  }

  function handleStockUpdated() {
    // Recargar productos para actualizar la información de stock
    loadProductos();
  }

  function getTipoName(tipoId: number) {
    const tipo = tipos.find(t => t.id_tipo === tipoId);
    return tipo?.nombre || 'Sin tipo';
  }

  function getClaseName(claseId: number) {
    const clase = clases.find(c => c.id_clase === claseId);
    return clase?.nombre || 'Sin clase';
  }

  function handleKardex(producto: Producto) {
    kardexProductId = producto.id;
    showKardexDrawer = true;
  }

  onMount(() => {
    loadCatalogs();
    loadProductos();
  });
</script>

<div>
  <!-- Header -->
  <div class="mb-6">
    <div class="">
      <div class="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div class="space-y-1">
          <h1 class="text-2xl font-bold bg-gradient-to-r from-slate-900 to-slate-700 bg-clip-text text-transparent">
            Gestión de Productos
          </h1>
          <p class="text-slate-600 text-sm">Administra el catálogo de productos de manera eficiente</p>
        </div>
        {#if $canCreateProducts}
          <button
            on:click={openCreateModal}
            class="inline-flex items-center gap-2 px-4 py-2.5 bg-gradient-to-r from-primary-600 to-primary-700 text-white text-sm font-medium rounded-xl hover:from-primary-700 hover:to-primary-800 focus:outline-none focus:ring-2 focus:ring-primary-500 focus:ring-offset-2 transition-all duration-200 shadow-lg hover:shadow-xl transform hover:-translate-y-0.5"
          >
            <Plus class="h-4 w-4" />
            <span class="hidden sm:inline">Nuevo Producto</span>
            <span class="sm:hidden">Nuevo</span>
          </button>
        {/if}
      </div>
    </div>
  </div>

  <!-- Main Content -->
  <div class="space-y-6">

    <!-- Modern Filters Card -->
    <div class="bg-white rounded-lg border border-gray-200 p-6 shadow-sm">
      <div class="grid grid-cols-1 md:grid-cols-5 gap-4 items-end">
        <!-- Search with modern styling -->
        <div class="md:col-span-2">
          <label class="block text-sm font-medium text-slate-700 mb-2">Buscar productos</label>
          <div class="relative">
            <div class="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
              <Search class="h-4 w-4 text-slate-400" />
            </div>
            <input
              bind:value={searchTerm}
              on:keyup={(e) => e.key === 'Enter' && handleSearch()}
              type="text"
              placeholder="Nombre, código, marca..."
              class="block w-full pl-10 pr-3 py-2.5 border border-slate-200 rounded-xl focus:ring-2 focus:ring-primary-500/20 focus:border-primary-500 text-sm transition-all duration-200 bg-white/50"
            />
          </div>
        </div>

        <!-- Tipo Filter -->
        <div>
          <label class="block text-sm font-medium text-slate-700 mb-2">Tipo</label>
          <select
            bind:value={tipoFilter}
            on:change={handleFilterChange}
            class="block w-full px-3 py-2.5 border border-slate-200 rounded-xl focus:ring-2 focus:ring-primary-500/20 focus:border-primary-500 text-sm transition-all duration-200 bg-white/50"
          >
            <option value="">Todos</option>
            {#each tipos as tipo}
              <option value={tipo.id_tipo}>{tipo.nombre}</option>
            {/each}
          </select>
        </div>

        <!-- Clase Filter -->
        <div>
          <label class="block text-sm font-medium text-slate-700 mb-2">Clase</label>
          <select
            bind:value={claseFilter}
            on:change={handleFilterChange}
            class="block w-full px-3 py-2.5 border border-slate-200 rounded-xl focus:ring-2 focus:ring-primary-500/20 focus:border-primary-500 text-sm transition-all duration-200 bg-white/50"
          >
            <option value="">Todas</option>
            {#each clases as clase}
              <option value={clase.id_clase}>{clase.nombre}</option>
            {/each}
          </select>
        </div>

        <!-- Status Filter -->
        <div>
          <label class="block text-sm font-medium text-slate-700 mb-2">Estado</label>
          <select
            bind:value={statusFilter}
            on:change={handleFilterChange}
            class="block w-full px-3 py-2.5 border border-slate-200 rounded-xl focus:ring-2 focus:ring-2 focus:ring-primary-500/20 focus:border-primary-500 text-sm transition-all duration-200 bg-white/50"
          >
            <option value="">Todos</option>
            <option value={true}>Activos</option>
            <option value={false}>Inactivos</option>
          </select>
        </div>
      </div>
    </div>

  <!-- Loading -->
  {#if loading}
    <div class="flex justify-center items-center h-64">
      <LoadingSpinner />
    </div>
  {:else}
    <!-- Modern Products Table -->
    <div class="bg-white rounded-lg border border-gray-200 overflow-hidden shadow-sm">
      <div class="overflow-x-auto">
        <table class="min-w-full">
          <thead class="bg-gradient-to-r from-slate-50 to-slate-100/80 border-b border-slate-200/60">
            <tr>
              <th class="px-6 py-4 text-left text-xs font-semibold text-slate-600 uppercase tracking-wider">
                Producto
              </th>
              <th class="px-6 py-4 text-left text-xs font-semibold text-slate-600 uppercase tracking-wider hidden sm:table-cell">
                Detalles
              </th>
              <th class="px-6 py-4 text-left text-xs font-semibold text-slate-600 uppercase tracking-wider">
                Precio
              </th>
              <th class="px-6 py-4 text-left text-xs font-semibold text-slate-600 uppercase tracking-wider">
                Stock
              </th>
              <th class="px-6 py-4 text-left text-xs font-semibold text-slate-600 uppercase tracking-wider hidden lg:table-cell">
                Estado
              </th>
              <th class="px-6 py-4 text-left text-xs font-semibold text-slate-600 uppercase tracking-wider hidden lg:table-cell">
                Creado
              </th>
              <th class="px-6 py-4 text-center text-xs font-semibold text-slate-600 uppercase tracking-wider">
                Acciones
              </th>
            </tr>
          </thead>
          <tbody class="bg-white/50 divide-y divide-slate-200/60">
            {#each (productos || []) as producto (producto.id)}
              <tr class="hover:bg-slate-50/50 transition-colors duration-150">
                <!-- Product Info -->
                <td class="px-6 py-4">
                  <div class="flex items-center">
                    <div class="flex-shrink-0">
                      <div class="h-11 w-11 rounded-full bg-gradient-to-br from-blue-500 to-blue-600 flex items-center justify-center ring-2 ring-white shadow-sm">
                        <Package class="h-5 w-5 text-white" />
                      </div>
                    </div>
                    <div class="ml-4">
                      <div class="text-sm font-semibold text-slate-900">
                        {producto.nombre}
                      </div>
                      <div class="text-xs text-slate-500">#{producto.codigo}</div>
                      <!-- Show details on mobile when details column is hidden -->
                      <div class="text-xs text-slate-500 sm:hidden mt-1">
                        {#if producto.marca}
                          <span class="mr-2">{producto.marca}</span>
                        {/if}
                        <span class="inline-block px-2 py-1 text-xs font-medium bg-blue-100 text-blue-800 rounded">
                          {getTipoName(producto.tipo_id)}
                        </span>
                      </div>
                    </div>
                  </div>
                </td>
                
                <!-- Details (hidden on mobile) -->
                <td class="px-6 py-4 hidden sm:table-cell">
                  <div class="space-y-1">
                    {#if producto.marca}
                      <div class="text-sm text-slate-700">
                        <span class="font-medium">Marca:</span> {producto.marca}
                      </div>
                    {/if}
                    {#if producto.modelo}
                      <div class="text-sm text-slate-600">
                        <span class="font-medium">Modelo:</span> {producto.modelo}
                      </div>
                    {/if}
                    <div class="flex items-center space-x-2">
                      <span class="inline-block px-2 py-1 text-xs font-medium bg-blue-100 text-blue-800 rounded">
                        {getTipoName(producto.tipo_id)}
                      </span>
                      <span class="inline-block px-2 py-1 text-xs font-medium bg-green-100 text-green-800 rounded">
                        {getClaseName(producto.clase_id)}
                      </span>
                    </div>
                  </div>
                </td>
                
                <!-- Price -->
                <td class="px-6 py-4">
                  <div class="text-sm font-semibold text-slate-900">
                    {formatCurrency(producto.precio_unitario)}
                  </div>
                </td>
                
                <!-- Stock -->
                <td class="px-6 py-4">
                  <div class="text-sm font-semibold text-slate-900">
                    {producto.saldo}
                  </div>
                </td>
                
                <!-- Status (hidden on mobile) -->
                <td class="px-6 py-4 hidden lg:table-cell">
                  <div class="flex items-center">
                    <div class="h-2 w-2 rounded-full mr-2 {producto.is_status ? 'bg-green-400' : 'bg-red-400'}"></div>
                    <span class="text-sm font-medium {producto.is_status ? 'text-green-700' : 'text-red-700'}">
                      {producto.is_status ? 'Activo' : 'Inactivo'}
                    </span>
                  </div>
                </td>
                
                <!-- Created Date (hidden on mobile) -->
                <td class="px-6 py-4 hidden lg:table-cell">
                  <div class="text-sm text-slate-500">
                    <Calendar class="h-3.5 w-3.5 inline mr-1" />
                    {formatDate(producto.created_at || new Date().toISOString())}
                  </div>
                </td>
                
                <!-- Modern Actions -->
                <td class="px-6 py-4 text-center">
                  <div class="flex items-center justify-center space-x-1">
                    {#if $canUpdateProducts}
                      <button
                        on:click={() => openEditModal(producto)}
                        class="p-2 text-slate-400 hover:text-primary-600 hover:bg-primary-50 rounded-lg transition-all duration-150 tooltip"
                        title="Editar producto"
                      >
                        <Edit class="h-4 w-4" />
                      </button>
                    {/if}

                    {#if $canUpdateProducts}
                      <button
                        on:click={() => toggleProductStatus(producto)}
                        class="p-2 text-slate-400 hover:text-blue-600 hover:bg-blue-50 rounded-lg transition-all duration-150"
                        title={producto.is_status ? 'Desactivar producto' : 'Activar producto'}
                      >
                        {#if producto.is_status}
                          <PowerOff class="h-4 w-4" />
                        {:else}
                          <Power class="h-4 w-4" />
                        {/if}
                      </button>
                    {/if}

                    <button
                      on:click={() => openStockManagementModal(producto.id)}
                      class="p-2 text-slate-400 hover:text-green-600 hover:bg-green-50 rounded-lg transition-all duration-150"
                      title="Stock por Sucursales"
                    >
                      <Warehouse class="h-4 w-4" />
                    </button>

                    <button
                      on:click={() => handleKardex(producto)}
                      class="p-2 text-slate-400 hover:text-purple-600 hover:bg-purple-50 rounded-lg transition-all duration-150"
                      title="Ver Kardex"
                    >
                      <BarChart3 class="h-4 w-4" />
                    </button>

                    {#if $canDeleteProducts}
                      <button
                        on:click={() => openDeleteConfirm(producto)}
                        class="p-2 text-slate-400 hover:text-red-600 hover:bg-red-50 rounded-lg transition-all duration-150"
                        title="Eliminar producto"
                      >
                        <Trash2 class="h-4 w-4" />
                      </button>
                    {/if}
                  </div>
                </td>
              </tr>
            {:else}
              <tr>
                <td colspan="7" class="px-6 py-16 text-center">
                  <div class="flex flex-col items-center">
                    <div class="h-16 w-16 rounded-full bg-slate-100 flex items-center justify-center mb-4">
                      <Package class="h-8 w-8 text-slate-400" />
                    </div>
                    <h3 class="text-sm font-semibold text-slate-900 mb-1">No se encontraron productos</h3>
                    <p class="text-sm text-slate-500 mb-4">
                      {searchTerm || statusFilter !== '' || tipoFilter || claseFilter ? 'Intenta cambiar los filtros o crear un nuevo producto' : 'Comienza creando tu primer producto'}
                    </p>
                    {#if !searchTerm && statusFilter === '' && !tipoFilter && !claseFilter}
                      <button
                        on:click={openCreateModal}
                        class="inline-flex items-center gap-2 px-4 py-2 bg-primary-600 text-white text-sm font-medium rounded-lg hover:bg-primary-700 transition-colors"
                      >
                        <Plus class="h-4 w-4" />
                        Crear Producto
                      </button>
                    {/if}
                  </div>
                </td>
              </tr>
            {/each}
          </tbody>
        </table>
      </div>

      <!-- Modern Pagination -->
      {#if pagination.total_pages > 1}
        <div class="bg-white/50 backdrop-blur-sm px-6 py-4 flex items-center justify-between border-t border-slate-200/60">
          <!-- Mobile pagination -->
          <div class="flex-1 flex justify-between sm:hidden">
            <button
              on:click={() => goToPage(pagination.page - 1)}
              disabled={!pagination.has_prev}
              class="inline-flex items-center gap-2 px-4 py-2 border border-slate-300 text-sm font-medium rounded-xl text-slate-700 bg-white/80 hover:bg-white disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
            >
              <ChevronLeft class="h-4 w-4" />
              Anterior
            </button>
            <button
              on:click={() => goToPage(pagination.page + 1)}
              disabled={!pagination.has_next}
              class="inline-flex items-center gap-2 px-4 py-2 border border-slate-300 text-sm font-medium rounded-xl text-slate-700 bg-white/80 hover:bg-white disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
            >
              Siguiente
              <ChevronRight class="h-4 w-4" />
            </button>
          </div>
          
          <!-- Desktop pagination -->
          <div class="hidden sm:flex-1 sm:flex sm:items-center sm:justify-between">
            <div>
              <p class="text-sm text-slate-600">
                Mostrando
                <span class="font-semibold text-slate-900">{(pagination.page - 1) * pagination.limit + 1}</span>
                -
                <span class="font-semibold text-slate-900">{Math.min(pagination.page * pagination.limit, pagination.total)}</span>
                de
                <span class="font-semibold text-slate-900">{pagination.total}</span>
                productos
              </p>
            </div>
            
            <nav class="flex items-center space-x-1">
              <button
                on:click={() => goToPage(pagination.page - 1)}
                disabled={!pagination.has_prev}
                class="p-2 rounded-lg border border-slate-300 bg-white/80 hover:bg-white text-slate-500 hover:text-slate-700 disabled:opacity-50 disabled:cursor-not-allowed transition-all"
              >
                <ChevronLeft class="h-4 w-4" />
              </button>
              
              {#each Array(Math.min(5, pagination.total_pages)).fill(0) as _, i}
                {@const page = i + Math.max(1, pagination.page - 2)}
                {#if page <= pagination.total_pages}
                  <button
                    on:click={() => goToPage(page)}
                    class="px-3 py-2 text-sm font-medium rounded-lg transition-all {page === pagination.page 
                      ? 'bg-primary-600 text-white shadow-sm' 
                      : 'bg-white/80 border border-slate-300 text-slate-700 hover:bg-white hover:text-slate-900'}"
                  >
                    {page}
                  </button>
                {/if}
              {/each}
              
              <button
                on:click={() => goToPage(pagination.page + 1)}
                disabled={!pagination.has_next}
                class="p-2 rounded-lg border border-slate-300 bg-white/80 hover:bg-white text-slate-500 hover:text-slate-700 disabled:opacity-50 disabled:cursor-not-allowed transition-all"
              >
                <ChevronRight class="h-4 w-4" />
              </button>
            </nav>
          </div>
        </div>
      {/if}
    </div>
  {/if}
  </div>
</div>

<!-- Modals -->
{#if showCreateModal}
  <CreateProductoModal 
    on:created={handleProductCreated}
    on:close={() => showCreateModal = false} 
  />
{/if}

{#if showEditModal && editingProduct}
  <EditProductoModal 
    productoId={editingProduct.id}
    on:updated={handleProductUpdated}
    on:close={() => { showEditModal = false; editingProduct = null; }} 
  />
{/if}

{#if showConfirmDelete && productToDelete}
  <ConfirmModal
    title="Confirmar eliminación"
    message="¿Estás seguro de que deseas eliminar el producto {productToDelete.nombre}? Esta acción se puede deshacer más tarde."
    confirmText="Eliminar"
    confirmClass="bg-red-600 hover:bg-red-700"
    icon={AlertTriangle}
    iconClass="text-red-600"
    on:confirm={handleDeleteProduct}
    on:cancel={() => { showConfirmDelete = false; productToDelete = null; }}
  />
{/if}

{#if showStockModal && stockProductId}
  <SimpleStockModal
    producto_id={stockProductId}
    on:close={closeStockModal}
    on:stockUpdated={handleStockUpdated}
  />
{/if}

<!-- Kardex Drawer -->
<KardexDrawer
  bind:open={showKardexDrawer}
  bind:productoId={kardexProductId}
  on:close={() => {
    showKardexDrawer = false;
    kardexProductId = null;
  }}
/>