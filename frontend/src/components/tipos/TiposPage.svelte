<script lang="ts">
  import { onMount } from 'svelte';
  import { 
    Plus, 
    Search, 
    Edit, 
    Trash2, 
    RotateCcw,
    ToggleRight,
    ToggleLeft,
    ChevronLeft,
    ChevronRight,
    Folder,
    Hash,
    Calendar,
    Filter,
    ArrowUpDown,
    Badge,
    AlertTriangle
  } from 'lucide-svelte';
  import { tiposAPI, type TipoCategoria, type TipoListParams, type TipoPaginatedResponse } from '../../lib/api/tipos';
  import { notifications } from '../../lib/stores/notifications';
  import { debounce } from '../../lib/utils/validators';
  import CreateTipoModal from './CreateTipoModal.svelte';
  import EditTipoModal from './EditTipoModal.svelte';
  import ConfirmModal from '../ConfirmModal.svelte';
  import LoadingSpinner from '../LoadingSpinner.svelte';

  let tipos: TipoCategoria[] = [];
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
  let sortBy: 'orden' | 'nombre' | 'created_at' = 'orden';
  let sortOrder: 'asc' | 'desc' = 'asc';
  
  // Modals
  let showCreateModal = false;
  let showEditModal = false;
  let editingTipo: TipoCategoria | null = null;
  let showConfirmDialog = false;
  let confirmAction: (() => void) | null = null;
  let confirmTitle = '';
  let confirmMessage = '';

  const statusOptions = [
    { value: '', label: 'Todos los estados' },
    { value: true, label: 'Solo activos' },
    { value: false, label: 'Solo inactivos' }
  ];

  const sortOptions = [
    { value: 'orden', label: 'Orden' },
    { value: 'nombre', label: 'Nombre' },
    { value: 'created_at', label: 'Fecha creación' }
  ];

  const getStatusBadgeClass = (isActive: boolean, deletedAt?: string | null) => {
    if (deletedAt) {
      return 'bg-red-100 text-red-800 border-red-200';
    }
    return isActive 
      ? 'bg-green-100 text-green-800 border-green-200' 
      : 'bg-gray-100 text-gray-800 border-gray-200';
  };

  const getStatusText = (isActive: boolean, deletedAt?: string | null) => {
    if (deletedAt) return 'Eliminado';
    return isActive ? 'Activo' : 'Inactivo';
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

  // Debounced search function
  const debouncedSearch = debounce(() => {
    pagination.page = 1; // Reset to first page when searching
    loadTipos();
  }, 300);

  $: if (searchTerm !== undefined) {
    debouncedSearch();
  }

  // Reactive statements for filters and sorting
  $: if (statusFilter !== undefined || sortBy || sortOrder) {
    pagination.page = 1;
    loadTipos();
  }

  async function loadTipos() {
    if (loading) return;
    
    loading = true;
    try {
      const params: TipoListParams = {
        page: pagination.page,
        limit: pagination.limit,
        search: searchTerm || undefined,
        is_active: statusFilter !== '' ? statusFilter : undefined,
        sort_by: sortBy,
        order: sortOrder
      };

      const response: TipoPaginatedResponse = await tiposAPI.getAll(params);
      tipos = response.tipos;
      pagination = {
        page: response.pagination.page,
        limit: response.pagination.limit,
        total: response.pagination.total,
        total_pages: response.pagination.total_pages,
        has_next: response.pagination.has_next,
        has_prev: response.pagination.has_prev
      };
    } catch (error) {
      notifications.add({
        type: 'error',
        title: 'Error al cargar tipos',
        message: error instanceof Error ? error.message : 'Ocurrió un error inesperado'
      });
    } finally {
      loading = false;
    }
  }

  function handleEdit(tipo: TipoCategoria) {
    editingTipo = tipo;
    showEditModal = true;
  }

  function confirmDelete(tipo: TipoCategoria) {
    confirmTitle = 'Eliminar tipo';
    confirmMessage = `¿Estás seguro de que quieres eliminar el tipo "${tipo.nombre}"? Esta acción se puede revertir posteriormente.`;
    confirmAction = () => deleteTipo(tipo);
    showConfirmDialog = true;
  }

  function confirmRestore(tipo: TipoCategoria) {
    confirmTitle = 'Restaurar tipo';
    confirmMessage = `¿Estás seguro de que quieres restaurar el tipo "${tipo.nombre}"?`;
    confirmAction = () => restoreTipo(tipo);
    showConfirmDialog = true;
  }

  function confirmToggleStatus(tipo: TipoCategoria) {
    const action = tipo.is_active ? 'desactivar' : 'activar';
    confirmTitle = `${action.charAt(0).toUpperCase() + action.slice(1)} tipo`;
    confirmMessage = `¿Estás seguro de que quieres ${action} el tipo "${tipo.nombre}"?`;
    confirmAction = () => toggleTipoStatus(tipo);
    showConfirmDialog = true;
  }

  async function deleteTipo(tipo: TipoCategoria) {
    try {
      await tiposAPI.delete(tipo.id_tipo);
      notifications.add({
        type: 'success',
        title: 'Tipo eliminado',
        message: `El tipo "${tipo.nombre}" ha sido eliminado.`
      });
      await loadTipos();
    } catch (error) {
      notifications.add({
        type: 'error',
        title: 'Error al eliminar tipo',
        message: error instanceof Error ? error.message : 'Ocurrió un error inesperado'
      });
    }
  }

  async function restoreTipo(tipo: TipoCategoria) {
    try {
      await tiposAPI.restore(tipo.id_tipo);
      notifications.add({
        type: 'success',
        title: 'Tipo restaurado',
        message: `El tipo "${tipo.nombre}" ha sido restaurado.`
      });
      await loadTipos();
    } catch (error) {
      notifications.add({
        type: 'error',
        title: 'Error al restaurar tipo',
        message: error instanceof Error ? error.message : 'Ocurrió un error inesperado'
      });
    }
  }

  async function toggleTipoStatus(tipo: TipoCategoria) {
    try {
      if (tipo.is_active) {
        await tiposAPI.deactivate(tipo.id_tipo);
        notifications.add({
          type: 'success',
          title: 'Tipo desactivado',
          message: `El tipo "${tipo.nombre}" ha sido desactivado.`
        });
      } else {
        await tiposAPI.activate(tipo.id_tipo);
        notifications.add({
          type: 'success',
          title: 'Tipo activado',
          message: `El tipo "${tipo.nombre}" ha sido activado.`
        });
      }
      await loadTipos();
    } catch (error) {
      notifications.add({
        type: 'error',
        title: 'Error al cambiar estado',
        message: error instanceof Error ? error.message : 'Ocurrió un error inesperado'
      });
    }
  }

  function changePage(newPage: number) {
    pagination.page = newPage;
    loadTipos();
  }

  function toggleSort(field: typeof sortBy) {
    if (sortBy === field) {
      sortOrder = sortOrder === 'asc' ? 'desc' : 'asc';
    } else {
      sortBy = field;
      sortOrder = 'asc';
    }
  }

  onMount(() => {
    loadTipos();
  });
</script>

<div class="space-y-6">
  <!-- Header -->
  <div class="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
    <div class="flex items-center space-x-3">
      <div class="p-2 bg-blue-50 rounded-lg">
        <Folder class="h-6 w-6 text-blue-600" />
      </div>
      <div>
        <h1 class="text-2xl font-bold text-gray-900">Tipos de Categoría</h1>
        <p class="text-gray-600">Gestiona los tipos de categoría del sistema</p>
      </div>
    </div>
    <button
      on:click={() => showCreateModal = true}
      class="inline-flex items-center px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 focus:ring-2 focus:ring-blue-500 focus:ring-offset-2 transition-colors"
      disabled={loading}
    >
      <Plus class="h-4 w-4 mr-2" />
      Nuevo Tipo
    </button>
  </div>

  <!-- Filters -->
  <div class="bg-white rounded-2xl shadow-sm border border-gray-200 p-6">
    <div class="grid grid-cols-1 md:grid-cols-3 gap-4">
      <!-- Search -->
      <div class="relative">
        <Search class="absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-gray-400" />
        <input
          type="text"
          placeholder="Buscar por nombre o slug..."
          bind:value={searchTerm}
          class="w-full pl-10 pr-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
          disabled={loading}
        />
      </div>

      <!-- Status Filter -->
      <div class="relative">
        <Filter class="absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-gray-400" />
        <select
          bind:value={statusFilter}
          class="w-full pl-10 pr-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 appearance-none"
          disabled={loading}
        >
          {#each statusOptions as option}
            <option value={option.value}>{option.label}</option>
          {/each}
        </select>
      </div>

      <!-- Sort -->
      <div class="flex space-x-2">
        <div class="relative flex-1">
          <ArrowUpDown class="absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-gray-400" />
          <select
            bind:value={sortBy}
            class="w-full pl-10 pr-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 appearance-none"
            disabled={loading}
          >
            {#each sortOptions as option}
              <option value={option.value}>{option.label}</option>
            {/each}
          </select>
        </div>
        <button
          on:click={() => sortOrder = sortOrder === 'asc' ? 'desc' : 'asc'}
          class="px-3 py-2 border border-gray-300 rounded-lg hover:bg-gray-50 focus:ring-2 focus:ring-blue-500 transition-colors"
          disabled={loading}
          title={sortOrder === 'asc' ? 'Ascendente' : 'Descendente'}
        >
          <ArrowUpDown class="h-4 w-4 transform transition-transform {sortOrder === 'desc' ? 'rotate-180' : ''}" />
        </button>
      </div>
    </div>
  </div>

  <!-- Table -->
  <div class="bg-white rounded-2xl shadow-sm border border-gray-200 overflow-hidden">
    {#if loading}
      <div class="flex items-center justify-center py-12">
        <LoadingSpinner />
        <span class="ml-3 text-gray-600">Cargando tipos...</span>
      </div>
    {:else if tipos.length === 0}
      <!-- Empty state -->
      <div class="text-center py-12">
        <div class="mx-auto w-24 h-24 bg-gray-50 rounded-full flex items-center justify-center mb-4">
          <Folder class="h-12 w-12 text-gray-400" />
        </div>
        <h3 class="text-lg font-medium text-gray-900 mb-2">No hay tipos de categoría</h3>
        <p class="text-gray-600 mb-6">
          {searchTerm || statusFilter !== '' ? 'No se encontraron tipos que coincidan con los filtros.' : 'Comienza creando tu primer tipo de categoría.'}
        </p>
        {#if !searchTerm && statusFilter === ''}
          <button
            on:click={() => showCreateModal = true}
            class="inline-flex items-center px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 focus:ring-2 focus:ring-blue-500 focus:ring-offset-2 transition-colors"
          >
            <Plus class="h-4 w-4 mr-2" />
            Crear Primer Tipo
          </button>
        {/if}
      </div>
    {:else}
      <!-- Table content -->
      <div class="overflow-x-auto">
        <table class="w-full">
          <thead class="bg-gray-50">
            <tr>
              <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider cursor-pointer hover:bg-gray-100"
                  on:click={() => toggleSort('orden')}>
                <div class="flex items-center space-x-1">
                  <Hash class="h-4 w-4" />
                  <span>ID</span>
                  {#if sortBy === 'orden'}
                    <ArrowUpDown class="h-3 w-3 transform transition-transform {sortOrder === 'desc' ? 'rotate-180' : ''}" />
                  {/if}
                </div>
              </th>
              <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider cursor-pointer hover:bg-gray-100"
                  on:click={() => toggleSort('nombre')}>
                <div class="flex items-center space-x-1">
                  <span>Nombre</span>
                  {#if sortBy === 'nombre'}
                    <ArrowUpDown class="h-3 w-3 transform transition-transform {sortOrder === 'desc' ? 'rotate-180' : ''}" />
                  {/if}
                </div>
              </th>
              <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Slug</th>
              <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Orden</th>
              <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Estado</th>
              <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider cursor-pointer hover:bg-gray-100"
                  on:click={() => toggleSort('created_at')}>
                <div class="flex items-center space-x-1">
                  <Calendar class="h-4 w-4" />
                  <span>Creado</span>
                  {#if sortBy === 'created_at'}
                    <ArrowUpDown class="h-3 w-3 transform transition-transform {sortOrder === 'desc' ? 'rotate-180' : ''}" />
                  {/if}
                </div>
              </th>
              <th class="px-6 py-3 text-right text-xs font-medium text-gray-500 uppercase tracking-wider">Acciones</th>
            </tr>
          </thead>
          <tbody class="bg-white divide-y divide-gray-200">
            {#each tipos as tipo}
              <tr class="hover:bg-gray-50">
                <td class="px-6 py-4 whitespace-nowrap text-sm font-medium text-gray-900">
                  {tipo.id_tipo}
                </td>
                <td class="px-6 py-4 whitespace-nowrap">
                  <div class="text-sm font-medium text-gray-900">{tipo.nombre}</div>
                  {#if tipo.descripcion}
                    <div class="text-sm text-gray-500 truncate max-w-xs" title={tipo.descripcion}>
                      {tipo.descripcion}
                    </div>
                  {/if}
                </td>
                <td class="px-6 py-4 whitespace-nowrap">
                  <code class="text-sm bg-gray-100 px-2 py-1 rounded text-gray-700">{tipo.slug}</code>
                </td>
                <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                  {tipo.orden}
                </td>
                <td class="px-6 py-4 whitespace-nowrap">
                  <span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium border {getStatusBadgeClass(tipo.is_active, tipo.deleted_at)}">
                    {getStatusText(tipo.is_active, tipo.deleted_at)}
                  </span>
                </td>
                <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                  {#if tipo.created_at}
                    {formatDate(tipo.created_at)}
                  {:else}
                    N/A
                  {/if}
                </td>
                <td class="px-6 py-4 whitespace-nowrap text-right text-sm font-medium">
                  <div class="flex items-center justify-end space-x-2">
                    <!-- Edit -->
                    <button
                      on:click={() => handleEdit(tipo)}
                      class="p-1.5 text-gray-400 hover:text-blue-600 hover:bg-blue-50 rounded transition-colors"
                      title="Editar"
                      disabled={loading}
                    >
                      <Edit class="h-4 w-4" />
                    </button>

                    <!-- Toggle Status -->
                    {#if !tipo.deleted_at}
                      <button
                        on:click={() => confirmToggleStatus(tipo)}
                        class="p-1.5 hover:bg-gray-50 rounded transition-colors"
                        class:text-green-600={!tipo.is_active}
                        class:text-gray-400={tipo.is_active}
                        title={tipo.is_active ? 'Desactivar' : 'Activar'}
                        disabled={loading}
                      >
                        {#if tipo.is_active}
                          <ToggleLeft class="h-4 w-4" />
                        {:else}
                          <ToggleRight class="h-4 w-4" />
                        {/if}
                      </button>
                    {/if}

                    <!-- Delete/Restore -->
                    {#if tipo.deleted_at}
                      <button
                        on:click={() => confirmRestore(tipo)}
                        class="p-1.5 text-gray-400 hover:text-green-600 hover:bg-green-50 rounded transition-colors"
                        title="Restaurar"
                        disabled={loading}
                      >
                        <RotateCcw class="h-4 w-4" />
                      </button>
                    {:else}
                      <button
                        on:click={() => confirmDelete(tipo)}
                        class="p-1.5 text-gray-400 hover:text-red-600 hover:bg-red-50 rounded transition-colors"
                        title="Eliminar"
                        disabled={loading}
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
      <div class="px-6 py-4 border-t border-gray-200">
        <div class="flex items-center justify-between">
          <div class="text-sm text-gray-700">
            Mostrando {Math.min((pagination.page - 1) * pagination.limit + 1, pagination.total)} a {Math.min(pagination.page * pagination.limit, pagination.total)} de {pagination.total} tipos
          </div>
          <div class="flex items-center space-x-2">
            <button
              on:click={() => changePage(pagination.page - 1)}
              disabled={!pagination.has_prev || loading}
              class="p-2 border border-gray-300 rounded-lg hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
            >
              <ChevronLeft class="h-4 w-4" />
            </button>
            <span class="px-3 py-1 text-sm font-medium bg-blue-50 text-blue-700 rounded-lg">
              {pagination.page}
            </span>
            <button
              on:click={() => changePage(pagination.page + 1)}
              disabled={!pagination.has_next || loading}
              class="p-2 border border-gray-300 rounded-lg hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
            >
              <ChevronRight class="h-4 w-4" />
            </button>
          </div>
        </div>
      </div>
    {/if}
  </div>
</div>

<!-- Modals -->
{#if showCreateModal}
  <CreateTipoModal
    on:created={loadTipos}
    on:close={() => showCreateModal = false}
  />
{/if}

{#if showEditModal && editingTipo}
  <EditTipoModal
    tipo={editingTipo}
    on:updated={loadTipos}
    on:close={() => {
      showEditModal = false;
      editingTipo = null;
    }}
  />
{/if}

{#if showConfirmDialog}
  <ConfirmModal
    title={confirmTitle}
    message={confirmMessage}
    on:confirm={() => {
      if (confirmAction) confirmAction();
      showConfirmDialog = false;
      confirmAction = null;
    }}
    on:cancel={() => {
      showConfirmDialog = false;
      confirmAction = null;
    }}
  />
{/if}