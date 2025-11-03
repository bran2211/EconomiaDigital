<script lang="ts">
  import { onMount } from 'svelte';
  import { Plus, Search, User, Edit, Trash2, Eye, Shield, ShieldOff, RotateCcw, Building2, CreditCard, ExternalLink, Filter, X } from 'lucide-svelte';
  import { proveedoresAPI, type Proveedor, type ProveedorListParams } from '../lib/api/proveedores';
  import { branchesAPI } from '../lib/api/branches';
  import { notifications } from '../lib/stores/notifications';
  import { authStore } from '../lib/stores/auth';
  import CreateProveedorModal from './CreateProveedorModal.svelte';
  import EditProveedorModal from './EditProveedorModal.svelte';
  import ProveedorEstadoCuentaModal from './ProveedorEstadoCuentaModal.svelte';
  import VincularSucursalModal from './VincularSucursalModal.svelte';
  import ConfirmModal from './ConfirmModal.svelte';

  let proveedores: Proveedor[] = [];
  let sucursales: any[] = [];
  let loading = false;
  let modalLoading = false;
  let searchTerm = '';
  let searchTimeout: NodeJS.Timeout;

  // Pagination
  let currentPage = 1;
  let itemsPerPage = 20;
  let totalItems = 0;
  let totalPages = 0;
  let hasNext = false;
  let hasPrev = false;

  // Filters
  let showFilters = false;
  let filters: ProveedorListParams = {
    page: 1,
    limit: 20,
    order_by: 'nombre_legal',
    order: 'asc'
  };

  // Modals
  let showCreateModal = false;
  let showEditModal = false;
  let showEstadoCuentaModal = false;
  let showVincularSucursalModal = false;
  let showConfirmModal = false;
  
  let selectedProveedor: Proveedor | null = null;
  let confirmAction = '';
  let confirmTitle = '';
  let confirmMessage = '';


  // Load data on mount
  onMount(() => {
    loadProveedores();
    loadSucursales();
  });

  async function loadProveedores() {
    loading = true;
    try {
      const params = {
        ...filters,
        search: searchTerm.trim() || undefined,
        page: currentPage,
        limit: itemsPerPage
      };
      
      const response = await proveedoresAPI.getAll(params);
      proveedores = response.items || [];
      totalItems = response.total;
      totalPages = response.total_pages;
      hasNext = response.has_next;
      hasPrev = response.has_prev;
    } catch (error) {
      console.error('Error loading proveedores:', error);
      notifications.add({
        type: 'error',
        message: 'Error al cargar los proveedores'
      });
    } finally {
      loading = false;
    }
  }

  async function loadSucursales() {
    try {
      const response = await branchesAPI.getAll();
      sucursales = response.items || [];
    } catch (error) {
      console.error('Error loading sucursales:', error);
    }
  }

  // Search with debounce
  function handleSearchInput(event: Event) {
    const target = event.target as HTMLInputElement;
    searchTerm = target.value;
    
    if (searchTimeout) clearTimeout(searchTimeout);
    searchTimeout = setTimeout(() => {
      currentPage = 1;
      loadProveedores();
    }, 500);
  }

  // Filter functions
  function toggleFilters() {
    showFilters = !showFilters;
  }

  function clearFilters() {
    filters = {
      page: 1,
      limit: 20,
      order_by: 'nombre_legal',
      order: 'asc'
    };
    searchTerm = '';
    currentPage = 1;
    loadProveedores();
  }

  function applyFilters() {
    currentPage = 1;
    loadProveedores();
  }

  // Pagination
  function goToPage(page: number) {
    currentPage = page;
    loadProveedores();
  }

  function changeItemsPerPage(event: Event) {
    const target = event.target as HTMLSelectElement;
    itemsPerPage = parseInt(target.value);
    filters.limit = itemsPerPage;
    currentPage = 1;
    loadProveedores();
  }

  // Modal functions
  function openCreateModal() {
    showCreateModal = true;
  }

  function closeCreateModal() {
    showCreateModal = false;
  }

  async function openEditModal(proveedor: Proveedor) {
    try {
      selectedProveedor = await proveedoresAPI.getById(proveedor.id);
      showEditModal = true;
    } catch (error) {
      notifications.add({
        type: 'error',
        message: 'Error al cargar los datos del proveedor'
      });
    }
  }

  function closeEditModal() {
    showEditModal = false;
    selectedProveedor = null;
  }

  function openEstadoCuentaModal(proveedor: Proveedor) {
    selectedProveedor = proveedor;
    showEstadoCuentaModal = true;
  }

  function closeEstadoCuentaModal() {
    showEstadoCuentaModal = false;
    selectedProveedor = null;
  }

  function openVincularSucursalModal(proveedor: Proveedor) {
    selectedProveedor = proveedor;
    showVincularSucursalModal = true;
  }

  function closeVincularSucursalModal() {
    showVincularSucursalModal = false;
    selectedProveedor = null;
  }

  // Confirm modal functions
  function openConfirmModal(proveedor: Proveedor, action: string) {
    selectedProveedor = proveedor;
    confirmAction = action;
    
    switch (action) {
      case 'delete':
        confirmTitle = 'Eliminar Proveedor';
        confirmMessage = `¿Está seguro que desea eliminar el proveedor "${proveedor.nombre_legal}"?`;
        break;
      case 'restore':
        confirmTitle = 'Restaurar Proveedor';
        confirmMessage = `¿Está seguro que desea restaurar el proveedor "${proveedor.nombre_legal}"?`;
        break;
      case 'block':
        confirmTitle = 'Bloquear Proveedor';
        confirmMessage = `¿Está seguro que desea bloquear el proveedor "${proveedor.nombre_legal}"?`;
        break;
      case 'unblock':
        confirmTitle = 'Desbloquear Proveedor';
        confirmMessage = `¿Está seguro que desea desbloquear el proveedor "${proveedor.nombre_legal}"?`;
        break;
      case 'activate':
        confirmTitle = 'Activar Proveedor';
        confirmMessage = `¿Está seguro que desea activar el proveedor "${proveedor.nombre_legal}"?`;
        break;
      case 'deactivate':
        confirmTitle = 'Desactivar Proveedor';
        confirmMessage = `¿Está seguro que desea desactivar el proveedor "${proveedor.nombre_legal}"?`;
        break;
    }
    
    showConfirmModal = true;
  }

  function closeConfirmModal() {
    showConfirmModal = false;
    selectedProveedor = null;
    confirmAction = '';
    confirmTitle = '';
    confirmMessage = '';
    modalLoading = false;
  }


  // Action functions
  async function toggleActivation(proveedor: Proveedor) {
    try {
      if (proveedor.activo) {
        await proveedoresAPI.deactivate(proveedor.id);
        notifications.add({
          type: 'success',
          message: 'Proveedor desactivado exitosamente'
        });
      } else {
        await proveedoresAPI.activate(proveedor.id);
        notifications.add({
          type: 'success',
          message: 'Proveedor activado exitosamente'
        });
      }
      await loadProveedores();
    } catch (error) {
      notifications.add({
        type: 'error',
        message: 'Error al cambiar el estado del proveedor'
      });
    }
  }

  async function handleConfirm() {
    if (!selectedProveedor || modalLoading) {
      return;
    }

    try {
      modalLoading = true; // Show loading in modal
      
      switch (confirmAction) {
        case 'delete':
          await proveedoresAPI.delete(selectedProveedor.id);
          notifications.add({
            type: 'success',
            message: 'Proveedor eliminado exitosamente'
          });
          break;
        case 'restore':
          await proveedoresAPI.restore(selectedProveedor.id);
          notifications.add({
            type: 'success',
            message: 'Proveedor restaurado exitosamente'
          });
          break;
        case 'block':
          await proveedoresAPI.block(selectedProveedor.id);
          notifications.add({
            type: 'success',
            message: 'Proveedor bloqueado exitosamente'
          });
          break;
        case 'unblock':
          await proveedoresAPI.unblock(selectedProveedor.id);
          notifications.add({
            type: 'success',
            message: 'Proveedor desbloqueado exitosamente'
          });
          break;
        case 'activate':
          await proveedoresAPI.activate(selectedProveedor.id);
          notifications.add({
            type: 'success',
            message: 'Proveedor activado exitosamente'
          });
          break;
        case 'deactivate':
          await proveedoresAPI.deactivate(selectedProveedor.id);
          notifications.add({
            type: 'success',
            message: 'Proveedor desactivado exitosamente'
          });
          break;
      }
      
      await loadProveedores();
    } catch (error) {
      console.error(`Error executing ${confirmAction}:`, error);
      notifications.add({
        type: 'error',
        message: error instanceof Error ? error.message : 'Error al ejecutar la acción'
      });
    } finally {
      // Always close modal and reset loading state
      modalLoading = false;
      showConfirmModal = false;
      selectedProveedor = null;
      confirmAction = '';
      confirmTitle = '';
      confirmMessage = '';
    }
  }

  // Event handlers
  async function handleProveedorCreated() {
    closeCreateModal();
    await loadProveedores();
    notifications.add({
      type: 'success',
      message: 'Proveedor creado exitosamente'
    });
  }

  async function handleProveedorUpdated() {
    closeEditModal();
    await loadProveedores();
    notifications.add({
      type: 'success',
      message: 'Proveedor actualizado exitosamente'
    });
  }

  async function handleSucursalLinked() {
    closeVincularSucursalModal();
    await loadProveedores();
    notifications.add({
      type: 'success',
      message: 'Sucursal vinculada exitosamente'
    });
  }

  // Helper functions
  function getBadgeClass(status: boolean, type: 'active' | 'blocked'): string {
    if (type === 'active') {
      return status ? 'bg-green-100 text-green-800' : 'bg-red-100 text-red-800';
    }
    return status ? 'bg-red-100 text-red-800' : 'bg-green-100 text-green-800';
  }

  function formatCurrency(amount: number): string {
    return proveedoresAPI.formatCurrency(amount);
  }

  function canBlockUnblock(): boolean {
    return $authStore.user?.role === 'admin' || $authStore.user?.role === 'manager';
  }

  // Generate pagination numbers
  function getPaginationNumbers(): number[] {
    const delta = 2;
    const range = [];
    
    for (let i = Math.max(2, currentPage - delta); 
         i <= Math.min(totalPages - 1, currentPage + delta); 
         i++) {
      range.push(i);
    }

    if (currentPage - delta > 2) {
      range.unshift(-1);
    }
    if (currentPage + delta < totalPages - 1) {
      range.push(-1);
    }

    if (totalPages > 1) {
      range.unshift(1);
      if (totalPages > 1) {
        range.push(totalPages);
      }
    }

    return range;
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

  <!-- Search and filters -->
  <div class="space-y-4">
    <div class="flex flex-col sm:flex-row gap-4">
      <!-- Search -->
      <div class="flex-1 relative">
        <div class="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
          <Search class="h-4 w-4 text-gray-400" />
        </div>
        <input
          type="text"
          placeholder="Buscar por código, nombre, NIT, email, teléfono..."
          class="block w-full pl-10 pr-3 py-2 border border-gray-300 rounded-md leading-5 bg-white placeholder-gray-500 focus:outline-none focus:placeholder-gray-400 focus:ring-1 focus:ring-blue-500 focus:border-blue-500"
          bind:value={searchTerm}
          on:input={handleSearchInput}
        />
      </div>
      
      <!-- Filter toggle -->
      <button
        on:click={toggleFilters}
        class="inline-flex items-center px-4 py-2 border border-gray-300 rounded-md shadow-sm text-sm font-medium text-gray-700 bg-white hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500"
      >
        <Filter class="h-4 w-4 mr-2" />
        Filtros
        {#if Object.keys(filters).some(key => key !== 'page' && key !== 'limit' && key !== 'order_by' && key !== 'order' && filters[key] !== undefined)}
          <span class="ml-2 inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-blue-100 text-blue-800">
            Activos
          </span>
        {/if}
      </button>
    </div>

    <!-- Advanced filters -->
    {#if showFilters}
      <div class="bg-gray-50 p-4 rounded-lg border border-gray-200">
        <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
          <!-- Estado -->
          <div>
            <label class="block text-sm font-medium text-gray-700 mb-1">Estado</label>
            <select
              bind:value={filters.activo}
              class="block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500 text-sm"
            >
              <option value={undefined}>Todos</option>
              <option value={true}>Activo</option>
              <option value={false}>Inactivo</option>
            </select>
          </div>

          <!-- Bloqueado -->
          <div>
            <label class="block text-sm font-medium text-gray-700 mb-1">Bloqueado</label>
            <select
              bind:value={filters.bloqueado}
              class="block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500 text-sm"
            >
              <option value={undefined}>Todos</option>
              <option value={true}>Bloqueado</option>
              <option value={false}>No bloqueado</option>
            </select>
          </div>

          <!-- Categoría -->
          <div>
            <label class="block text-sm font-medium text-gray-700 mb-1">Categoría</label>
            <select
              bind:value={filters.categoria}
              class="block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500 text-sm"
            >
              <option value="">Todas</option>
              <option value="fabricante">Fabricante</option>
              <option value="distribuidor">Distribuidor</option>
              <option value="mayorista">Mayorista</option>
              <option value="servicios">Servicios</option>
              <option value="logistica">Logística</option>
              <option value="otro">Otro</option>
            </select>
          </div>

          <!-- Término de pago -->
          <div>
            <label class="block text-sm font-medium text-gray-700 mb-1">Término de Pago</label>
            <select
              bind:value={filters.termino_pago}
              class="block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500 text-sm"
            >
              <option value="">Todos</option>
              <option value="contado">Contado</option>
              <option value="credito">Crédito</option>
              <option value="transferencia_anticipada">Transferencia Anticipada</option>
            </select>
          </div>

          <!-- Crédito habilitado -->
          <div>
            <label class="block text-sm font-medium text-gray-700 mb-1">Crédito</label>
            <select
              bind:value={filters.credito_habilitado}
              class="block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500 text-sm"
            >
              <option value={undefined}>Todos</option>
              <option value={true}>Con crédito</option>
              <option value={false}>Sin crédito</option>
            </select>
          </div>
        </div>

        <div class="flex justify-between mt-4">
          <button
            on:click={clearFilters}
            class="inline-flex items-center px-3 py-2 border border-gray-300 shadow-sm text-sm font-medium rounded-md text-gray-700 bg-white hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500"
          >
            <X class="h-4 w-4 mr-2" />
            Limpiar
          </button>
          <button
            on:click={applyFilters}
            class="inline-flex items-center px-4 py-2 border border-transparent shadow-sm text-sm font-medium rounded-md text-white bg-blue-600 hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500"
          >
            Aplicar Filtros
          </button>
        </div>
      </div>
    {/if}
  </div>

  <!-- Content -->
  {#if loading}
    <div class="flex justify-center items-center py-12">
      <div class="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600"></div>
    </div>
  {:else if proveedores.length === 0}
    <div class="text-center py-12">
      <User class="mx-auto h-12 w-12 text-gray-400" />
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
              <th scope="col" class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                Código/Nombre
              </th>
              <th scope="col" class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider hidden sm:table-cell">
                NIT/Contacto
              </th>
              <th scope="col" class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider hidden lg:table-cell">
                Categoría
              </th>
              <th scope="col" class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider hidden md:table-cell">
                Estado
              </th>
              <th scope="col" class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider hidden lg:table-cell">
                Crédito
              </th>
              <th scope="col" class="relative px-6 py-3">
                <span class="sr-only">Acciones</span>
              </th>
            </tr>
          </thead>
          <tbody class="bg-white divide-y divide-gray-200">
            {#each proveedores as proveedor}
              <tr class="hover:bg-gray-50">
                <td class="px-6 py-4 whitespace-nowrap">
                  <div class="flex flex-col">
                    <div class="text-sm font-medium text-gray-900">
                      {proveedor.codigo}
                    </div>
                    <div class="text-sm text-gray-500">
                      {proveedor.nombre_legal}
                    </div>
                    {#if proveedor.nombre_comercial}
                      <div class="text-xs text-gray-400">
                        {proveedor.nombre_comercial}
                      </div>
                    {/if}
                    <!-- Info mobile only -->
                    <div class="sm:hidden mt-1 space-y-1">
                      <div class="text-xs text-gray-500">{proveedor.nit}</div>
                      {#if proveedor.telefono}
                        <div class="text-xs text-gray-500">{proveedor.telefono}</div>
                      {/if}
                    </div>
                  </div>
                </td>
                <td class="px-6 py-4 whitespace-nowrap hidden sm:table-cell">
                  <div class="flex flex-col">
                    <div class="text-sm text-gray-900">
                      {proveedor.nit}
                    </div>
                    {#if proveedor.telefono}
                      <div class="text-sm text-gray-500">
                        {proveedor.telefono}
                      </div>
                    {/if}
                    {#if proveedor.email}
                      <div class="text-xs text-gray-400">
                        {proveedor.email}
                      </div>
                    {/if}
                  </div>
                </td>
                <td class="px-6 py-4 whitespace-nowrap hidden lg:table-cell">
                  <span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-gray-100 text-gray-800 capitalize">
                    {proveedor.categoria}
                  </span>
                </td>
                <td class="px-6 py-4 whitespace-nowrap hidden md:table-cell">
                  <div class="flex flex-col space-y-1">
                    <span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium {getBadgeClass(proveedor.activo, 'active')}">
                      {proveedor.activo ? 'Activo' : 'Inactivo'}
                    </span>
                    {#if proveedor.bloqueado}
                      <span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-red-100 text-red-800">
                        Bloqueado
                      </span>
                    {/if}
                    {#if proveedor.deleted_at}
                      <span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-gray-100 text-gray-800">
                        Eliminado
                      </span>
                    {/if}
                  </div>
                </td>
                <td class="px-6 py-4 whitespace-nowrap hidden lg:table-cell">
                  <div class="flex flex-col space-y-1">
                    <span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium {proveedor.credito_habilitado ? 'bg-green-100 text-green-800' : 'bg-gray-100 text-gray-800'}">
                      {proveedor.credito_habilitado ? 'Con crédito' : 'Sin crédito'}
                    </span>
                    {#if proveedor.credito_habilitado && proveedor.dias_credito}
                      <div class="text-xs text-gray-500">
                        {proveedor.dias_credito} días
                      </div>
                      <div class="text-xs text-gray-500">
                        {formatCurrency(proveedor.limite_credito || 0)}
                      </div>
                    {/if}
                  </div>
                </td>
                <td class="px-6 py-4 whitespace-nowrap text-right text-sm font-medium">
                  <div class="flex items-center space-x-2">
                    {#if proveedor.deleted_at}
                      <!-- Restore button -->
                      <button
                        on:click={() => openConfirmModal(proveedor, 'restore')}
                        class="text-green-600 hover:text-green-900"
                        title="Restaurar"
                      >
                        <RotateCcw class="h-4 w-4" />
                      </button>
                    {:else}
                      <!-- Edit button -->
                      <button
                        on:click={() => openEditModal(proveedor)}
                        class="text-blue-600 hover:text-blue-900"
                        title="Editar"
                      >
                        <Edit class="h-4 w-4" />
                      </button>

                      <!-- Estado de cuenta button (if credit enabled) -->
                      {#if proveedor.credito_habilitado}
                        <button
                          on:click={() => openEstadoCuentaModal(proveedor)}
                          class="text-green-600 hover:text-green-900"
                          title="Estado de Cuenta"
                        >
                          <CreditCard class="h-4 w-4" />
                        </button>
                      {/if}

                      <!-- Vincular sucursal button -->
                      <button
                        on:click={() => openVincularSucursalModal(proveedor)}
                        class="text-purple-600 hover:text-purple-900"
                        title="Vincular Sucursal"
                      >
                        <Building2 class="h-4 w-4" />
                      </button>

                      <!-- Block/Unblock button (if authorized) -->
                      {#if canBlockUnblock()}
                        <button
                          on:click={() => openConfirmModal(proveedor, proveedor.bloqueado ? 'unblock' : 'block')}
                          class="{proveedor.bloqueado ? 'text-green-600 hover:text-green-900' : 'text-orange-600 hover:text-orange-900'}"
                          title="{proveedor.bloqueado ? 'Desbloquear' : 'Bloquear'}"
                        >
                          {#if proveedor.bloqueado}
                            <ShieldOff class="h-4 w-4" />
                          {:else}
                            <Shield class="h-4 w-4" />
                          {/if}
                        </button>
                      {/if}

                      <!-- Delete button -->
                      <button
                        on:click={() => openConfirmModal(proveedor, 'delete')}
                        class="text-red-600 hover:text-red-900"
                        title="Eliminar"
                      >
                        <Trash2 class="h-4 w-4" />
                      </button>
                    {/if}
                  </div>
                </td>
              </tr>
            {/each}
          </tbody>
        </table>
      </div>

      <!-- Pagination -->
      {#if totalPages > 1}
        <div class="bg-white px-4 py-3 flex items-center justify-between border-t border-gray-200 sm:px-6">
          <div class="flex-1 flex justify-between sm:hidden">
            <button
              on:click={() => goToPage(currentPage - 1)}
              disabled={!hasPrev}
              class="relative inline-flex items-center px-4 py-2 border border-gray-300 text-sm font-medium rounded-md text-gray-700 bg-white hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed"
            >
              Anterior
            </button>
            <button
              on:click={() => goToPage(currentPage + 1)}
              disabled={!hasNext}
              class="ml-3 relative inline-flex items-center px-4 py-2 border border-gray-300 text-sm font-medium rounded-md text-gray-700 bg-white hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed"
            >
              Siguiente
            </button>
          </div>
          <div class="hidden sm:flex-1 sm:flex sm:items-center sm:justify-between">
            <div class="flex items-center space-x-2">
              <p class="text-sm text-gray-700">
                Mostrando
                <span class="font-medium">{((currentPage - 1) * itemsPerPage) + 1}</span>
                a
                <span class="font-medium">{Math.min(currentPage * itemsPerPage, totalItems)}</span>
                de
                <span class="font-medium">{totalItems}</span>
                resultados
              </p>
              <select
                on:change={changeItemsPerPage}
                class="ml-2 border border-gray-300 rounded-md text-sm"
              >
                <option value="10">10 por página</option>
                <option value="20" selected>20 por página</option>
                <option value="50">50 por página</option>
                <option value="100">100 por página</option>
              </select>
            </div>
            <div>
              <nav class="relative z-0 inline-flex rounded-md shadow-sm -space-x-px" aria-label="Pagination">
                <button
                  on:click={() => goToPage(currentPage - 1)}
                  disabled={!hasPrev}
                  class="relative inline-flex items-center px-2 py-2 rounded-l-md border border-gray-300 bg-white text-sm font-medium text-gray-500 hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed"
                >
                  ‹
                </button>
                
                {#each getPaginationNumbers() as pageNum}
                  {#if pageNum === -1}
                    <span class="relative inline-flex items-center px-4 py-2 border border-gray-300 bg-white text-sm font-medium text-gray-700">
                      ...
                    </span>
                  {:else}
                    <button
                      on:click={() => goToPage(pageNum)}
                      class="relative inline-flex items-center px-4 py-2 border text-sm font-medium {pageNum === currentPage ? 'z-10 bg-blue-50 border-blue-500 text-blue-600' : 'bg-white border-gray-300 text-gray-500 hover:bg-gray-50'}"
                    >
                      {pageNum}
                    </button>
                  {/if}
                {/each}
                
                <button
                  on:click={() => goToPage(currentPage + 1)}
                  disabled={!hasNext}
                  class="relative inline-flex items-center px-2 py-2 rounded-r-md border border-gray-300 bg-white text-sm font-medium text-gray-500 hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed"
                >
                  ›
                </button>
              </nav>
            </div>
          </div>
        </div>
      {/if}
    </div>
  {/if}
</div>

<!-- Modals -->
{#if showCreateModal}
  <CreateProveedorModal
    on:created={handleProveedorCreated}
    on:close={closeCreateModal}
  />
{/if}

{#if showEditModal && selectedProveedor}
  <EditProveedorModal
    proveedor={selectedProveedor}
    on:updated={handleProveedorUpdated}
    on:close={closeEditModal}
  />
{/if}

{#if showEstadoCuentaModal && selectedProveedor}
  <ProveedorEstadoCuentaModal
    proveedorId={selectedProveedor.id}
    proveedorNombre={selectedProveedor.nombre_legal}
    on:close={closeEstadoCuentaModal}
  />
{/if}

{#if showVincularSucursalModal && selectedProveedor}
  <VincularSucursalModal
    proveedor={selectedProveedor}
    {sucursales}
    on:linked={handleSucursalLinked}
    on:close={closeVincularSucursalModal}
  />
{/if}

{#if showConfirmModal}
  <ConfirmModal
    title={confirmTitle}
    message={confirmMessage}
    confirmText="Confirmar"
    cancelText="Cancelar"
    loading={modalLoading}
    on:confirm={handleConfirm}
    on:cancel={closeConfirmModal}
  />
{/if}