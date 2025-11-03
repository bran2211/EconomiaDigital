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
    Power,
    PowerOff,
    Shield,
    Eye,
    Building
  } from 'lucide-svelte';
  import { proveedoresAPI, type Proveedor, type PaginatedResponse, type ProveedorListParams } from '../lib/api/proveedores';
  import { notifications } from '../lib/stores/notifications';
  import CreateProveedorModal from './CreateProveedorModal.svelte';
  import EditProveedorModal from './EditProveedorModal.svelte';
  import ConfirmModal from './ConfirmModal.svelte';
  import LoadingSpinner from './LoadingSpinner.svelte';
  
  let proveedores: Proveedor[] = [];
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
  let categoriaFilter: string = '';
  
  // Modals
  let showCreateModal = false;
  let showEditModal = false;
  let editingProveedor: Proveedor | null = null;
  let showConfirmModal = false;
  let confirmAction = '';
  let confirmItem: Proveedor | null = null;
  
  onMount(() => {
    loadProveedores();
  });
  
  async function loadProveedores() {
    try {
      loading = true;
      const params: ProveedorListParams = {
        page: pagination.page,
        limit: pagination.limit,
        search: searchTerm || undefined,
        activo: statusFilter === '' ? undefined : statusFilter,
        categoria: categoriaFilter || undefined
      };
      
      const response: PaginatedResponse<Proveedor> = await proveedoresAPI.getAll(params);
      proveedores = response.items;
      pagination = {
        page: response.page,
        limit: response.limit,
        total: response.total,
        total_pages: response.total_pages,
        has_next: response.has_next,
        has_prev: response.has_prev
      };
    } catch (error) {
      console.error('Error loading proveedores:', error);
      notifications.add({
        type: 'error',
        message: 'Error al cargar proveedores'
      });
    } finally {
      loading = false;
    }
  }
  
  function handleSearch(event: Event) {
    const target = event.target as HTMLInputElement;
    searchTerm = target.value;
    pagination.page = 1;
    loadProveedores();
  }
  
  function handleStatusFilter(event: Event) {
    const target = event.target as HTMLSelectElement;
    statusFilter = target.value === '' ? '' : target.value === 'true';
    pagination.page = 1;
    loadProveedores();
  }
  
  function handleCategoriaFilter(event: Event) {
    const target = event.target as HTMLSelectElement;
    categoriaFilter = target.value;
    pagination.page = 1;
    loadProveedores();
  }
  
  function openCreateModal() {
    showCreateModal = true;
  }
  
  function openEditModal(proveedor: Proveedor) {
    editingProveedor = proveedor;
    showEditModal = true;
  }
  
  function openConfirmModal(action: string, proveedor: Proveedor) {
    confirmAction = action;
    confirmItem = proveedor;
    showConfirmModal = true;
  }
  
  function handleProveedorCreated() {
    showCreateModal = false;
    loadProveedores();
  }
  
  function handleProveedorUpdated() {
    showEditModal = false;
    editingProveedor = null;
    loadProveedores();
  }
  
  async function handleConfirmedAction() {
    if (!confirmItem) return;
    
    try {
      switch (confirmAction) {
        case 'delete':
          await proveedoresAPI.delete(confirmItem.id);
          notifications.add({
            type: 'success',
            message: 'Proveedor eliminado exitosamente'
          });
          break;
        case 'activate':
          await proveedoresAPI.activate(confirmItem.id);
          notifications.add({
            type: 'success',
            message: 'Proveedor activado exitosamente'
          });
          break;
        case 'deactivate':
          await proveedoresAPI.deactivate(confirmItem.id);
          notifications.add({
            type: 'success',
            message: 'Proveedor desactivado exitosamente'
          });
          break;
        case 'block':
          await proveedoresAPI.block(confirmItem.id);
          notifications.add({
            type: 'success',
            message: 'Proveedor bloqueado exitosamente'
          });
          break;
        case 'unblock':
          await proveedoresAPI.unblock(confirmItem.id);
          notifications.add({
            type: 'success',
            message: 'Proveedor desbloqueado exitosamente'
          });
          break;
      }
      loadProveedores();
    } catch (error) {
      console.error('Error:', error);
      notifications.add({
        type: 'error',
        message: 'Error al realizar la acción'
      });
    }
    
    showConfirmModal = false;
    confirmItem = null;
  }
  
  function changePage(newPage: number) {
    pagination.page = newPage;
    loadProveedores();
  }
  
  function formatCurrency(amount: number): string {
    return new Intl.NumberFormat('es-GT', {
      style: 'currency',
      currency: 'GTQ',
      minimumFractionDigits: 2
    }).format(amount);
  }
  
  function getStatusBadgeClass(proveedor: Proveedor): string {
    if (proveedor.bloqueado) return 'bg-red-100 text-red-800';
    if (!proveedor.activo) return 'bg-gray-100 text-gray-800';
    return 'bg-green-100 text-green-800';
  }
  
  function getStatusText(proveedor: Proveedor): string {
    if (proveedor.bloqueado) return 'Bloqueado';
    if (!proveedor.activo) return 'Inactivo';
    return 'Activo';
  }
  
  function getCategoriaText(categoria: string): string {
    const categorias: Record<string, string> = {
      'fabricante': 'Fabricante',
      'distribuidor': 'Distribuidor',
      'mayorista': 'Mayorista',
      'servicios': 'Servicios',
      'logistica': 'Logística',
      'otro': 'Otro'
    };
    return categorias[categoria] || categoria;
  }
</script>

<div class="space-y-6">
  <!-- Header -->
  <div class="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
    <div>
      <h1 class="text-3xl font-bold text-gray-900">Gestión de Proveedores</h1>
      <p class="mt-2 text-sm text-gray-700">
        Administra todos los proveedores de tu empresa
      </p>
    </div>
    <button
      on:click={openCreateModal}
      class="inline-flex items-center justify-center rounded-md bg-blue-600 px-4 py-2 text-sm font-medium text-white shadow-sm hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:ring-offset-2"
    >
      <Plus class="h-4 w-4 mr-2" />
      Nuevo Proveedor
    </button>
  </div>

  <!-- Filters -->
  <div class="flex flex-col sm:flex-row gap-4">
    <div class="flex-1 relative">
      <div class="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
        <Search class="h-4 w-4 text-gray-400" />
      </div>
      <input
        type="text"
        placeholder="Buscar por código, nombre, NIT, email, teléfono..."
        class="block w-full pl-10 pr-3 py-2 border border-gray-300 rounded-md leading-5 bg-white placeholder-gray-500 focus:outline-none focus:placeholder-gray-400 focus:ring-1 focus:ring-blue-500 focus:border-blue-500"
        bind:value={searchTerm}
        on:input={handleSearch}
      />
    </div>
    
    <select 
      class="rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500"
      on:change={handleStatusFilter}
    >
      <option value="">Todos los estados</option>
      <option value="true">Activos</option>
      <option value="false">Inactivos</option>
    </select>
    
    <select 
      class="rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500"
      on:change={handleCategoriaFilter}
    >
      <option value="">Todas las categorías</option>
      <option value="fabricante">Fabricante</option>
      <option value="distribuidor">Distribuidor</option>
      <option value="mayorista">Mayorista</option>
      <option value="servicios">Servicios</option>
      <option value="logistica">Logística</option>
      <option value="otro">Otro</option>
    </select>
  </div>

  <!-- Content -->
  {#if loading}
    <LoadingSpinner />
  {:else if proveedores.length === 0}
    <div class="text-center py-12">
      <Building class="mx-auto h-12 w-12 text-gray-400" />
      <h3 class="mt-2 text-sm font-medium text-gray-900">No hay proveedores</h3>
      <p class="mt-1 text-sm text-gray-500">Comienza creando un nuevo proveedor.</p>
      <div class="mt-6">
        <button
          on:click={openCreateModal}
          class="inline-flex items-center px-4 py-2 border border-transparent shadow-sm text-sm font-medium rounded-md text-white bg-blue-600 hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500"
        >
          <Plus class="h-4 w-4 mr-2" />
          Nuevo Proveedor
        </button>
      </div>
    </div>
  {:else}
    <!-- Table -->
    <div class="bg-white shadow overflow-hidden sm:rounded-lg">
      <div class="overflow-x-auto">
        <table class="min-w-full divide-y divide-gray-200">
          <thead class="bg-gray-50">
            <tr>
              <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                Proveedor
              </th>
              <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                Contacto
              </th>
              <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                Categoría
              </th>
              <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                Crédito
              </th>
              <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                Estado
              </th>
              <th class="relative px-6 py-3">
                <span class="sr-only">Acciones</span>
              </th>
            </tr>
          </thead>
          <tbody class="bg-white divide-y divide-gray-200">
            {#each proveedores as proveedor}
              <tr class="hover:bg-gray-50">
                <td class="px-6 py-4 whitespace-nowrap">
                  <div class="text-sm font-medium text-gray-900">{proveedor.codigo}</div>
                  <div class="text-sm text-gray-500">{proveedor.nombre_legal}</div>
                  {#if proveedor.nombre_comercial}
                    <div class="text-xs text-gray-400">{proveedor.nombre_comercial}</div>
                  {/if}
                </td>
                <td class="px-6 py-4 whitespace-nowrap">
                  <div class="text-sm text-gray-900">NIT: {proveedor.nit}</div>
                  {#if proveedor.email}
                    <div class="text-sm text-gray-500">{proveedor.email}</div>
                  {/if}
                  {#if proveedor.telefono}
                    <div class="text-sm text-gray-500">{proveedor.telefono}</div>
                  {/if}
                </td>
                <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                  {getCategoriaText(proveedor.categoria)}
                </td>
                <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                  {#if proveedor.credito_habilitado}
                    <div class="text-green-600">Habilitado</div>
                    <div class="text-xs text-gray-500">
                      {formatCurrency(proveedor.limite_credito || 0)}
                    </div>
                    <div class="text-xs text-gray-500">
                      {proveedor.dias_credito} días
                    </div>
                  {:else}
                    <div class="text-gray-500">No habilitado</div>
                  {/if}
                </td>
                <td class="px-6 py-4 whitespace-nowrap">
                  <span class="inline-flex px-2 py-1 text-xs font-semibold rounded-full {getStatusBadgeClass(proveedor)}">
                    {getStatusText(proveedor)}
                  </span>
                </td>
                <td class="px-6 py-4 whitespace-nowrap text-right text-sm font-medium">
                  <div class="flex items-center justify-end space-x-2">
                    <button
                      on:click={() => openEditModal(proveedor)}
                      class="text-blue-600 hover:text-blue-900 p-1 rounded-md hover:bg-blue-50"
                      title="Editar"
                    >
                      <Edit class="h-4 w-4" />
                    </button>
                    
                    {#if proveedor.activo && !proveedor.bloqueado}
                      <button
                        on:click={() => openConfirmModal('deactivate', proveedor)}
                        class="text-orange-600 hover:text-orange-900 p-1 rounded-md hover:bg-orange-50"
                        title="Desactivar"
                      >
                        <PowerOff class="h-4 w-4" />
                      </button>
                    {:else if !proveedor.activo}
                      <button
                        on:click={() => openConfirmModal('activate', proveedor)}
                        class="text-green-600 hover:text-green-900 p-1 rounded-md hover:bg-green-50"
                        title="Activar"
                      >
                        <Power class="h-4 w-4" />
                      </button>
                    {/if}
                    
                    {#if !proveedor.bloqueado}
                      <button
                        on:click={() => openConfirmModal('block', proveedor)}
                        class="text-red-600 hover:text-red-900 p-1 rounded-md hover:bg-red-50"
                        title="Bloquear"
                      >
                        <Shield class="h-4 w-4" />
                      </button>
                    {:else}
                      <button
                        on:click={() => openConfirmModal('unblock', proveedor)}
                        class="text-blue-600 hover:text-blue-900 p-1 rounded-md hover:bg-blue-50"
                        title="Desbloquear"
                      >
                        <Shield class="h-4 w-4" />
                      </button>
                    {/if}
                    
                    <button
                      on:click={() => openConfirmModal('delete', proveedor)}
                      class="text-red-600 hover:text-red-900 p-1 rounded-md hover:bg-red-50"
                      title="Eliminar"
                    >
                      <Trash2 class="h-4 w-4" />
                    </button>
                  </div>
                </td>
              </tr>
            {/each}
          </tbody>
        </table>
      </div>
    </div>

    <!-- Pagination -->
    {#if pagination.total_pages > 1}
      <div class="bg-white px-4 py-3 flex items-center justify-between border-t border-gray-200 sm:px-6">
        <div class="flex-1 flex justify-between sm:hidden">
          <button
            on:click={() => changePage(pagination.page - 1)}
            disabled={!pagination.has_prev}
            class="relative inline-flex items-center px-4 py-2 border border-gray-300 text-sm font-medium rounded-md text-gray-700 bg-white hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed"
          >
            Anterior
          </button>
          <button
            on:click={() => changePage(pagination.page + 1)}
            disabled={!pagination.has_next}
            class="ml-3 relative inline-flex items-center px-4 py-2 border border-gray-300 text-sm font-medium rounded-md text-gray-700 bg-white hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed"
          >
            Siguiente
          </button>
        </div>
        <div class="hidden sm:flex-1 sm:flex sm:items-center sm:justify-between">
          <div>
            <p class="text-sm text-gray-700">
              Mostrando
              <span class="font-medium">{(pagination.page - 1) * pagination.limit + 1}</span>
              a
              <span class="font-medium">{Math.min(pagination.page * pagination.limit, pagination.total)}</span>
              de
              <span class="font-medium">{pagination.total}</span>
              resultados
            </p>
          </div>
          <div>
            <nav class="relative z-0 inline-flex rounded-md shadow-sm -space-x-px">
              <button
                on:click={() => changePage(pagination.page - 1)}
                disabled={!pagination.has_prev}
                class="relative inline-flex items-center px-2 py-2 rounded-l-md border border-gray-300 bg-white text-sm font-medium text-gray-500 hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed"
              >
                <ChevronLeft class="h-5 w-5" />
              </button>
              
              {#each Array(Math.min(5, pagination.total_pages)) as _, i}
                {@const pageNum = i + 1}
                <button
                  on:click={() => changePage(pageNum)}
                  class="relative inline-flex items-center px-4 py-2 border text-sm font-medium {pageNum === pagination.page ? 'z-10 bg-blue-50 border-blue-500 text-blue-600' : 'bg-white border-gray-300 text-gray-500 hover:bg-gray-50'}"
                >
                  {pageNum}
                </button>
              {/each}
              
              <button
                on:click={() => changePage(pagination.page + 1)}
                disabled={!pagination.has_next}
                class="relative inline-flex items-center px-2 py-2 rounded-r-md border border-gray-300 bg-white text-sm font-medium text-gray-500 hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed"
              >
                <ChevronRight class="h-5 w-5" />
              </button>
            </nav>
          </div>
        </div>
      </div>
    {/if}
  {/if}
</div>

<!-- Modals -->
{#if showCreateModal}
  <CreateProveedorModal 
    on:close={() => showCreateModal = false}
    on:created={handleProveedorCreated}
  />
{/if}

{#if showEditModal && editingProveedor}
  <EditProveedorModal 
    proveedor={editingProveedor}
    on:close={() => { showEditModal = false; editingProveedor = null; }}
    on:updated={handleProveedorUpdated}
  />
{/if}

{#if showConfirmModal && confirmItem}
  <ConfirmModal
    title="Confirmar acción"
    message="¿Estás seguro de que deseas {confirmAction} este proveedor?"
    confirmText="Confirmar"
    cancelText="Cancelar"
    on:confirm={handleConfirmedAction}
    on:cancel={() => { showConfirmModal = false; confirmItem = null; }}
  />
{/if}