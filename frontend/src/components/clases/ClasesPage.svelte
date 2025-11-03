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
    Package,
    Hash,
    Calendar,
    Filter,
    ArrowUpDown,
    Folder,
    AlertTriangle
  } from 'lucide-svelte';
  import { clasesAPI, type ClaseCategoria, type ClaseListParams, type ClasePaginatedResponse } from '../../lib/api/clases';
  import { tiposAPI, type TipoCategoria } from '../../lib/api/tipos';
  import { notifications } from '../../lib/stores/notifications';
  import { debounce } from '../../lib/utils/validators';
  import CreateClaseModal from './CreateClaseModal.svelte';
  import EditClaseModal from './EditClaseModal.svelte';
  import ConfirmModal from '../ConfirmModal.svelte';
  import LoadingSpinner from '../LoadingSpinner.svelte';

  let clases: ClaseCategoria[] = [];
  let availableTipos: TipoCategoria[] = [];
  let pagination = {
    page: 1,
    limit: 10,
    total: 0,
    total_pages: 1,
    has_next: false,
    has_prev: false
  };
  
  let loading = false;
  let loadingTipos = false;
  let searchTerm = '';
  let statusFilter: boolean | '' = '';
  let tipoFilter: number | '' = '';
  let sortBy: 'orden' | 'nombre' | 'created_at' = 'orden';
  let sortOrder: 'asc' | 'desc' = 'asc';
  
  // Modals
  let showCreateModal = false;
  let showEditModal = false;
  let editingClase: ClaseCategoria | null = null;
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

  const getTipoBadgeClass = (tipoId: number) => {
    // Different colors for different tipos for visual distinction
    const colors = [
      'bg-blue-100 text-blue-800 border-blue-200',
      'bg-purple-100 text-purple-800 border-purple-200',
      'bg-indigo-100 text-indigo-800 border-indigo-200',
      'bg-teal-100 text-teal-800 border-teal-200',
      'bg-orange-100 text-orange-800 border-orange-200'
    ];
    return colors[tipoId % colors.length];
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

  function getTipoName(tipoId: number): string {
    const tipo = availableTipos.find(t => t.id_tipo === tipoId);
    return tipo ? tipo.nombre : `Tipo ${tipoId}`;
  }

  // Debounced search function
  const debouncedSearch = debounce(() => {
    pagination.page = 1; // Reset to first page when searching
    loadClases();
  }, 300);

  $: if (searchTerm !== undefined) {
    debouncedSearch();
  }

  // Reactive statements for filters and sorting
  $: if (statusFilter !== undefined || tipoFilter !== undefined || sortBy || sortOrder) {
    pagination.page = 1;
    loadClases();
  }

  async function loadTipos() {
    loadingTipos = true;
    try {
      const response = await tiposAPI.getAll({ 
        sort_by: 'nombre', 
        order: 'asc',
        limit: 100 // Get all tipos
      });
      availableTipos = response.tipos;
    } catch (error) {
      notifications.add({
        type: 'error',
        title: 'Error al cargar tipos',
        message: 'No se pudieron cargar los tipos de categoría para filtrar'
      });
    } finally {
      loadingTipos = false;
    }
  }

  async function loadClases() {
    if (loading) return;
    
    loading = true;
    try {
      const params: ClaseListParams = {
        page: pagination.page,
        limit: pagination.limit,
        search: searchTerm || undefined,
        is_active: statusFilter !== '' ? statusFilter : undefined,
        tipo_id: tipoFilter !== '' ? tipoFilter : undefined,
        sort_by: sortBy,
        order: sortOrder
      };

      const response: ClasePaginatedResponse = await clasesAPI.getAll(params);
      clases = response.clases;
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
        title: 'Error al cargar clases',
        message: error instanceof Error ? error.message : 'Ocurrió un error inesperado'
      });
    } finally {
      loading = false;
    }
  }

  function handleEdit(clase: ClaseCategoria) {
    editingClase = clase;
    showEditModal = true;
  }

  function confirmDelete(clase: ClaseCategoria) {
    confirmTitle = 'Eliminar clase';
    confirmMessage = `¿Estás seguro de que quieres eliminar la clase "${clase.nombre}"? Esta acción se puede revertir posteriormente.`;
    confirmAction = () => deleteClase(clase);
    showConfirmDialog = true;
  }

  function confirmRestore(clase: ClaseCategoria) {
    confirmTitle = 'Restaurar clase';
    confirmMessage = `¿Estás seguro de que quieres restaurar la clase "${clase.nombre}"?`;
    confirmAction = () => restoreClase(clase);
    showConfirmDialog = true;
  }

  function confirmToggleStatus(clase: ClaseCategoria) {
    const action = clase.is_active ? 'desactivar' : 'activar';
    confirmTitle = `${action.charAt(0).toUpperCase() + action.slice(1)} clase`;
    confirmMessage = `¿Estás seguro de que quieres ${action} la clase "${clase.nombre}"?`;
    confirmAction = () => toggleClaseStatus(clase);
    showConfirmDialog = true;
  }

  async function deleteClase(clase: ClaseCategoria) {
    try {
      await clasesAPI.delete(clase.id_clase);
      notifications.add({
        type: 'success',
        title: 'Clase eliminada',
        message: `La clase "${clase.nombre}" ha sido eliminada.`
      });
      await loadClases();
    } catch (error) {
      notifications.add({
        type: 'error',
        title: 'Error al eliminar clase',
        message: error instanceof Error ? error.message : 'Ocurrió un error inesperado'
      });
    }
  }

  async function restoreClase(clase: ClaseCategoria) {
    try {
      await clasesAPI.restore(clase.id_clase);
      notifications.add({
        type: 'success',
        title: 'Clase restaurada',
        message: `La clase "${clase.nombre}" ha sido restaurada.`
      });
      await loadClases();
    } catch (error) {
      notifications.add({
        type: 'error',
        title: 'Error al restaurar clase',
        message: error instanceof Error ? error.message : 'Ocurrió un error inesperado'
      });
    }
  }

  async function toggleClaseStatus(clase: ClaseCategoria) {
    try {
      if (clase.is_active) {
        await clasesAPI.deactivate(clase.id_clase);
        notifications.add({
          type: 'success',
          title: 'Clase desactivada',
          message: `La clase "${clase.nombre}" ha sido desactivada.`
        });
      } else {
        await clasesAPI.activate(clase.id_clase);
        notifications.add({
          type: 'success',
          title: 'Clase activada',
          message: `La clase "${clase.nombre}" ha sido activada.`
        });
      }
      await loadClases();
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
    loadClases();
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
    loadClases();
  });
</script>

<div class="space-y-6">
  <!-- Header -->
  <div class="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
    <div class="flex items-center space-x-3">
      <div class="p-2 bg-green-50 rounded-lg">
        <Package class="h-6 w-6 text-green-600" />
      </div>
      <div>
        <h1 class="text-2xl font-bold text-gray-900">Clases de Categoría</h1>
        <p class="text-gray-600">Gestiona las clases de categoría del sistema</p>
      </div>
    </div>
    <button
      on:click={() => showCreateModal = true}
      class="inline-flex items-center px-4 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700 focus:ring-2 focus:ring-green-500 focus:ring-offset-2 transition-colors"
      disabled={loading}
    >
      <Plus class="h-4 w-4 mr-2" />
      Nueva Clase
    </button>
  </div>

  <!-- Filters -->
  <div class="bg-white rounded-2xl shadow-sm border border-gray-200 p-6">
    <div class="grid grid-cols-1 md:grid-cols-4 gap-4">
      <!-- Search -->
      <div class="relative">
        <Search class="absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-gray-400" />
        <input
          type="text"
          placeholder="Buscar por nombre, slug o ID..."
          bind:value={searchTerm}
          class="w-full pl-10 pr-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-green-500 focus:border-green-500"
          disabled={loading}
        />
      </div>

      <!-- Tipo Filter -->
      <div class="relative">
        <Folder class="absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-gray-400" />
        <select
          bind:value={tipoFilter}
          class="w-full pl-10 pr-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-green-500 focus:border-green-500 appearance-none"
          disabled={loading || loadingTipos}
        >
          <option value="">Todos los tipos</option>
          {#each availableTipos as tipo}
            <option value={tipo.id_tipo}>
              {tipo.id_tipo} - {tipo.nombre}
              {#if !tipo.is_active || tipo.deleted_at}
                (Inactivo/Eliminado)
              {/if}
            </option>
          {/each}
        </select>
      </div>

      <!-- Status Filter -->
      <div class="relative">
        <Filter class="absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-gray-400" />
        <select
          bind:value={statusFilter}
          class="w-full pl-10 pr-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-green-500 focus:border-green-500 appearance-none"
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
            class="w-full pl-10 pr-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-green-500 focus:border-green-500 appearance-none"
            disabled={loading}
          >
            {#each sortOptions as option}
              <option value={option.value}>{option.label}</option>
            {/each}
          </select>
        </div>
        <button
          on:click={() => sortOrder = sortOrder === 'asc' ? 'desc' : 'asc'}
          class="px-3 py-2 border border-gray-300 rounded-lg hover:bg-gray-50 focus:ring-2 focus:ring-green-500 transition-colors"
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
        <span class="ml-3 text-gray-600">Cargando clases...</span>
      </div>
    {:else if clases.length === 0}
      <!-- Empty state -->
      <div class="text-center py-12">
        <div class="mx-auto w-24 h-24 bg-gray-50 rounded-full flex items-center justify-center mb-4">
          <Package class="h-12 w-12 text-gray-400" />
        </div>
        <h3 class="text-lg font-medium text-gray-900 mb-2">No hay clases de categoría</h3>
        <p class="text-gray-600 mb-6">
          {searchTerm || statusFilter !== '' || tipoFilter !== '' 
            ? 'No se encontraron clases que coincidan con los filtros.' 
            : 'Comienza creando tu primera clase de categoría.'}
        </p>
        {#if !searchTerm && statusFilter === '' && tipoFilter === ''}
          <button
            on:click={() => showCreateModal = true}
            class="inline-flex items-center px-4 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700 focus:ring-2 focus:ring-green-500 focus:ring-offset-2 transition-colors"
          >
            <Plus class="h-4 w-4 mr-2" />
            Crear Primera Clase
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
              <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Tipo</th>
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
            {#each clases as clase}
              <tr class="hover:bg-gray-50">
                <td class="px-6 py-4 whitespace-nowrap text-sm font-medium text-gray-900">
                  {clase.id_clase}
                </td>
                <td class="px-6 py-4 whitespace-nowrap">
                  <span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium border {getTipoBadgeClass(clase.tipo_id)}">
                    {clase.tipo_id} - {getTipoName(clase.tipo_id)}
                  </span>
                </td>
                <td class="px-6 py-4 whitespace-nowrap">
                  <div class="text-sm font-medium text-gray-900">{clase.nombre}</div>
                  {#if clase.descripcion}
                    <div class="text-sm text-gray-500 truncate max-w-xs" title={clase.descripcion}>
                      {clase.descripcion}
                    </div>
                  {/if}
                </td>
                <td class="px-6 py-4 whitespace-nowrap">
                  <code class="text-sm bg-gray-100 px-2 py-1 rounded text-gray-700">{clase.slug}</code>
                </td>
                <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                  {clase.orden}
                </td>
                <td class="px-6 py-4 whitespace-nowrap">
                  <span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium border {getStatusBadgeClass(clase.is_active, clase.deleted_at)}">
                    {getStatusText(clase.is_active, clase.deleted_at)}
                  </span>
                </td>
                <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                  {#if clase.created_at}
                    {formatDate(clase.created_at)}
                  {:else}
                    N/A
                  {/if}
                </td>
                <td class="px-6 py-4 whitespace-nowrap text-right text-sm font-medium">
                  <div class="flex items-center justify-end space-x-2">
                    <!-- Edit -->
                    <button
                      on:click={() => handleEdit(clase)}
                      class="p-1.5 text-gray-400 hover:text-green-600 hover:bg-green-50 rounded transition-colors"
                      title="Editar"
                      disabled={loading}
                    >
                      <Edit class="h-4 w-4" />
                    </button>

                    <!-- Toggle Status -->
                    {#if !clase.deleted_at}
                      <button
                        on:click={() => confirmToggleStatus(clase)}
                        class="p-1.5 hover:bg-gray-50 rounded transition-colors"
                        class:text-green-600={!clase.is_active}
                        class:text-gray-400={clase.is_active}
                        title={clase.is_active ? 'Desactivar' : 'Activar'}
                        disabled={loading}
                      >
                        {#if clase.is_active}
                          <ToggleLeft class="h-4 w-4" />
                        {:else}
                          <ToggleRight class="h-4 w-4" />
                        {/if}
                      </button>
                    {/if}

                    <!-- Delete/Restore -->
                    {#if clase.deleted_at}
                      <button
                        on:click={() => confirmRestore(clase)}
                        class="p-1.5 text-gray-400 hover:text-green-600 hover:bg-green-50 rounded transition-colors"
                        title="Restaurar"
                        disabled={loading}
                      >
                        <RotateCcw class="h-4 w-4" />
                      </button>
                    {:else}
                      <button
                        on:click={() => confirmDelete(clase)}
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
            Mostrando {Math.min((pagination.page - 1) * pagination.limit + 1, pagination.total)} a {Math.min(pagination.page * pagination.limit, pagination.total)} de {pagination.total} clases
          </div>
          <div class="flex items-center space-x-2">
            <button
              on:click={() => changePage(pagination.page - 1)}
              disabled={!pagination.has_prev || loading}
              class="p-2 border border-gray-300 rounded-lg hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
            >
              <ChevronLeft class="h-4 w-4" />
            </button>
            <span class="px-3 py-1 text-sm font-medium bg-green-50 text-green-700 rounded-lg">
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
  <CreateClaseModal
    on:created={loadClases}
    on:close={() => showCreateModal = false}
  />
{/if}

{#if showEditModal && editingClase}
  <EditClaseModal
    clase={editingClase}
    on:updated={loadClases}
    on:close={() => {
      showEditModal = false;
      editingClase = null;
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