<script lang="ts">
  import { createEventDispatcher } from 'svelte';
  import {
    Edit,
    Trash2,
    MoreVertical,
    ChevronLeft,
    ChevronRight,
    Package,
    Power,
    PowerOff,
    RotateCcw,
    Eye,
    AlertTriangle,
    BarChart3
  } from 'lucide-svelte';
  import { type Producto, type PaginatedResponse } from '../lib/api/productos';
  import ProductoStatusBadge from './ProductoStatusBadge.svelte';
  import LoadingSpinner from './LoadingSpinner.svelte';

  const dispatch = createEventDispatcher<{
    edit: Producto;
    delete: Producto;
    activate: Producto;
    deactivate: Producto;
    restore: Producto;
    view: Producto;
    kardex: Producto;
    pageChange: number;
  }>();

  export let productos: Producto[] = [];
  export let pagination: PaginatedResponse<Producto>['pages'] extends number ? PaginatedResponse<Producto> : any = {
    page: 1,
    limit: 20,
    total: 0,
    pages: 0,
    has_next: false,
    has_prev: false
  };
  export let loading = false;
  export let showDeleted = false;

  // Dropdown menu state
  let openDropdown: number | null = null;

  function formatCurrency(value: number): string {
    return value.toLocaleString('es-GT', {
      style: 'currency',
      currency: 'GTQ',
      minimumFractionDigits: 2
    });
  }

  function formatDate(dateString?: string): string {
    if (!dateString) return '';
    return new Date(dateString).toLocaleDateString('es-ES', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    });
  }

  function toggleDropdown(productoId: number) {
    openDropdown = openDropdown === productoId ? null : productoId;
  }

  function closeDropdown() {
    openDropdown = null;
  }

  // Handle clicks outside dropdown
  function handleClickOutside(event: Event) {
    if (openDropdown && !event.target?.closest?.('.dropdown-menu')) {
      closeDropdown();
    }
  }

  function handleEdit(producto: Producto) {
    dispatch('edit', producto);
    closeDropdown();
  }

  function handleKardex(producto: Producto) {
    dispatch('kardex', producto);
    closeDropdown();
  }

  function handleDelete(producto: Producto) {
    dispatch('delete', producto);
    closeDropdown();
  }

  function handleActivate(producto: Producto) {
    dispatch('activate', producto);
    closeDropdown();
  }

  function handleDeactivate(producto: Producto) {
    dispatch('deactivate', producto);
    closeDropdown();
  }

  function handleRestore(producto: Producto) {
    dispatch('restore', producto);
    closeDropdown();
  }

  function handleView(producto: Producto) {
    dispatch('view', producto);
    closeDropdown();
  }

  function goToPage(page: number) {
    dispatch('pageChange', page);
  }

  function getPaginationRange(): number[] {
    const current = pagination.page;
    const total = pagination.pages;
    const delta = 2;
    
    const range = [];
    const start = Math.max(1, current - delta);
    const end = Math.min(total, current + delta);
    
    for (let i = start; i <= end; i++) {
      range.push(i);
    }
    
    return range;
  }
</script>

<svelte:window on:click={handleClickOutside} />

<div class="bg-white shadow-sm border rounded-lg overflow-hidden">
  <!-- Header -->
  <div class="px-6 py-4 border-b border-gray-200">
    <div class="flex items-center justify-between">
      <h3 class="text-lg font-semibold text-gray-900 flex items-center gap-2">
        <Package class="h-5 w-5" />
        Productos
        {#if pagination.total > 0}
          <span class="text-sm font-normal text-gray-500">
            ({pagination.total} {pagination.total === 1 ? 'producto' : 'productos'})
          </span>
        {/if}
      </h3>
      {#if !showDeleted}
        <div class="text-sm text-gray-500">
          Mostrando {Math.min((pagination.page - 1) * pagination.limit + 1, pagination.total)}–{Math.min(pagination.page * pagination.limit, pagination.total)} de {pagination.total}
        </div>
      {/if}
    </div>
  </div>

  <!-- Table -->
  <div class="overflow-x-auto">
    <table class="min-w-full divide-y divide-gray-200">
      <thead class="bg-gray-50">
        <tr>
          <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
            Producto
          </th>
          <th class="hidden md:table-cell px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
            Marca/Modelo
          </th>
          <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
            Precio
          </th>
          <th class="hidden lg:table-cell px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
            Saldo
          </th>
          <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
            Estado
          </th>
          <th class="hidden xl:table-cell px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
            Creado
          </th>
          <th class="px-6 py-3 text-right text-xs font-medium text-gray-500 uppercase tracking-wider">
            Acciones
          </th>
        </tr>
      </thead>
      <tbody class="bg-white divide-y divide-gray-200">
        {#if loading}
          <tr>
            <td colspan="7" class="px-6 py-12 text-center">
              <LoadingSpinner />
              <p class="mt-2 text-sm text-gray-500">Cargando productos...</p>
            </td>
          </tr>
        {:else if productos.length === 0}
          <tr>
            <td colspan="7" class="px-6 py-12 text-center">
              <Package class="mx-auto h-12 w-12 text-gray-400 mb-4" />
              <p class="text-sm text-gray-500 mb-2">
                {showDeleted ? 'No hay productos eliminados' : 'No se encontraron productos'}
              </p>
              {#if !showDeleted}
                <p class="text-xs text-gray-400">
                  Intenta ajustar los filtros de búsqueda
                </p>
              {/if}
            </td>
          </tr>
        {:else}
          {#each productos as producto (producto.id)}
            <tr class="hover:bg-gray-50 transition-colors">
              <!-- Producto Info -->
              <td class="px-6 py-4">
                <div class="flex flex-col">
                  <div class="flex items-center">
                    <div class="flex-1 min-w-0">
                      <div class="text-sm font-medium text-gray-900 truncate">
                        {producto.nombre}
                      </div>
                      <div class="text-xs text-gray-500 font-mono">
                        {producto.codigo}
                      </div>
                      <!-- Mobile: Show marca/modelo here -->
                      <div class="md:hidden text-xs text-gray-500 mt-1">
                        {#if producto.marca || producto.modelo}
                          {producto.marca || ''} {producto.modelo || ''}
                        {:else}
                          <span class="text-gray-400">Sin marca/modelo</span>
                        {/if}
                      </div>
                    </div>
                    <!-- Image preview -->
                    {#if producto.imagenes && producto.imagenes.length > 0}
                      {@const principalImage = producto.imagenes.find(imagen => imagen.es_principal)}
                      {#if principalImage}
                        <img 
                          src={principalImage.url} 
                          alt={producto.nombre}
                          class="ml-3 h-10 w-10 rounded-md object-cover flex-shrink-0"
                          loading="lazy"
                        />
                      {/if}
                    {:else}
                      <div class="ml-3 h-10 w-10 bg-gray-100 rounded-md flex items-center justify-center flex-shrink-0">
                        <Package class="h-4 w-4 text-gray-400" />
                      </div>
                    {/if}
                  </div>
                </div>
              </td>

              <!-- Marca/Modelo -->
              <td class="hidden md:table-cell px-6 py-4">
                <div class="text-sm text-gray-900">
                  {producto.marca || '-'}
                </div>
                <div class="text-xs text-gray-500">
                  {producto.modelo || '-'}
                </div>
              </td>

              <!-- Precio -->
              <td class="px-6 py-4">
                <div class="text-sm font-medium text-gray-900">
                  {formatCurrency(producto.precio_unitario)}
                </div>
              </td>

              <!-- Saldo -->
              <td class="hidden lg:table-cell px-6 py-4">
                <div class="text-sm text-gray-900">
                  {producto.saldo}
                  <span class="text-xs text-gray-500">unidades</span>
                </div>
                {#if producto.saldo === 0}
                  <div class="text-xs text-red-500 font-medium">
                    Sin stock
                  </div>
                {:else if producto.saldo < 10}
                  <div class="text-xs text-yellow-600 font-medium">
                    Stock bajo
                  </div>
                {/if}
              </td>

              <!-- Estado -->
              <td class="px-6 py-4">
                {#if producto.deleted_at}
                  <span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-red-100 text-red-800">
                    <AlertTriangle class="w-3 h-3 mr-1" />
                    Eliminado
                  </span>
                {:else}
                  <ProductoStatusBadge is_status={producto.is_status} size="sm" />
                {/if}
              </td>

              <!-- Fecha creación -->
              <td class="hidden xl:table-cell px-6 py-4 text-sm text-gray-500">
                {formatDate(producto.created_at)}
              </td>

              <!-- Acciones -->
              <td class="px-6 py-4 text-right">
                <div class="relative inline-block text-left dropdown-menu">
                  <button
                    type="button"
                    on:click={() => toggleDropdown(producto.id)}
                    class="inline-flex items-center p-2 text-gray-400 hover:text-gray-600 hover:bg-gray-100 rounded-md transition-colors"
                    aria-expanded={openDropdown === producto.id}
                    aria-haspopup="true"
                  >
                    <MoreVertical class="h-4 w-4" />
                  </button>

                  {#if openDropdown === producto.id}
                    <div class="absolute right-0 z-10 mt-2 w-56 origin-top-right bg-white rounded-md shadow-lg ring-1 ring-black ring-opacity-5 focus:outline-none">
                      <div class="py-1">
                        <!-- View -->
                        <button
                          type="button"
                          on:click={() => handleView(producto)}
                          class="flex items-center gap-3 w-full px-4 py-2 text-sm text-gray-700 hover:bg-gray-100"
                        >
                          <Eye class="h-4 w-4" />
                          Ver detalles
                        </button>

                        {#if !producto.deleted_at}
                          <!-- Edit -->
                          <button
                            type="button"
                            on:click={() => handleEdit(producto)}
                            class="flex items-center gap-3 w-full px-4 py-2 text-sm text-gray-700 hover:bg-gray-100"
                          >
                            <Edit class="h-4 w-4" />
                            Editar
                          </button>

                          <!-- Kardex -->
                          <button
                            type="button"
                            on:click={() => handleKardex(producto)}
                            class="flex items-center gap-3 w-full px-4 py-2 text-sm text-blue-700 hover:bg-blue-50"
                          >
                            <BarChart3 class="h-4 w-4" />
                            Kardex
                          </button>

                          <!-- Activate/Deactivate -->
                          {#if producto.is_status}
                            <button
                              type="button"
                              on:click={() => handleDeactivate(producto)}
                              class="flex items-center gap-3 w-full px-4 py-2 text-sm text-gray-700 hover:bg-gray-100"
                            >
                              <PowerOff class="h-4 w-4" />
                              Desactivar
                            </button>
                          {:else}
                            <button
                              type="button"
                              on:click={() => handleActivate(producto)}
                              class="flex items-center gap-3 w-full px-4 py-2 text-sm text-gray-700 hover:bg-gray-100"
                            >
                              <Power class="h-4 w-4" />
                              Activar
                            </button>
                          {/if}

                          <div class="border-t border-gray-100"></div>

                          <!-- Delete -->
                          <button
                            type="button"
                            on:click={() => handleDelete(producto)}
                            class="flex items-center gap-3 w-full px-4 py-2 text-sm text-red-700 hover:bg-red-50"
                          >
                            <Trash2 class="h-4 w-4" />
                            Eliminar
                          </button>
                        {:else}
                          <!-- Restore -->
                          <button
                            type="button"
                            on:click={() => handleRestore(producto)}
                            class="flex items-center gap-3 w-full px-4 py-2 text-sm text-green-700 hover:bg-green-50"
                          >
                            <RotateCcw class="h-4 w-4" />
                            Restaurar
                          </button>
                        {/if}
                      </div>
                    </div>
                  {/if}
                </div>
              </td>
            </tr>
          {/each}
        {/if}
      </tbody>
    </table>
  </div>

  <!-- Pagination -->
  {#if pagination.pages > 1}
    <div class="bg-white px-4 py-3 border-t border-gray-200 sm:px-6">
      <div class="flex items-center justify-between">
        <!-- Mobile pagination -->
        <div class="flex justify-between flex-1 sm:hidden">
          <button
            type="button"
            disabled={!pagination.has_prev}
            on:click={() => goToPage(pagination.page - 1)}
            class="relative inline-flex items-center px-4 py-2 text-sm font-medium text-gray-700 bg-white border border-gray-300 rounded-md hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed"
          >
            Anterior
          </button>
          <span class="text-sm text-gray-700">
            Página {pagination.page} de {pagination.pages}
          </span>
          <button
            type="button"
            disabled={!pagination.has_next}
            on:click={() => goToPage(pagination.page + 1)}
            class="relative ml-3 inline-flex items-center px-4 py-2 text-sm font-medium text-gray-700 bg-white border border-gray-300 rounded-md hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed"
          >
            Siguiente
          </button>
        </div>

        <!-- Desktop pagination -->
        <div class="hidden sm:flex sm:items-center sm:justify-between sm:flex-1">
          <div>
            <p class="text-sm text-gray-700">
              Mostrando 
              <span class="font-medium">{Math.min((pagination.page - 1) * pagination.limit + 1, pagination.total)}</span>
              a 
              <span class="font-medium">{Math.min(pagination.page * pagination.limit, pagination.total)}</span>
              de 
              <span class="font-medium">{pagination.total}</span>
              resultados
            </p>
          </div>
          <div>
            <nav class="relative z-0 inline-flex rounded-md shadow-sm -space-x-px" aria-label="Pagination">
              <!-- Previous -->
              <button
                type="button"
                disabled={!pagination.has_prev}
                on:click={() => goToPage(pagination.page - 1)}
                class="relative inline-flex items-center px-2 py-2 rounded-l-md border border-gray-300 bg-white text-sm font-medium text-gray-500 hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed"
              >
                <ChevronLeft class="h-5 w-5" />
              </button>

              <!-- Page numbers -->
              {#each getPaginationRange() as page}
                <button
                  type="button"
                  on:click={() => goToPage(page)}
                  class="relative inline-flex items-center px-4 py-2 border text-sm font-medium {page === pagination.page 
                    ? 'z-10 bg-blue-50 border-blue-500 text-blue-600' 
                    : 'bg-white border-gray-300 text-gray-500 hover:bg-gray-50'}"
                >
                  {page}
                </button>
              {/each}

              <!-- Next -->
              <button
                type="button"
                disabled={!pagination.has_next}
                on:click={() => goToPage(pagination.page + 1)}
                class="relative inline-flex items-center px-2 py-2 rounded-r-md border border-gray-300 bg-white text-sm font-medium text-gray-500 hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed"
              >
                <ChevronRight class="h-5 w-5" />
              </button>
            </nav>
          </div>
        </div>
      </div>
    </div>
  {/if}
</div>