<script lang="ts">
  import { onMount } from 'svelte';
  import { Plus, RefreshCw, Filter, AlertCircle } from 'lucide-svelte';
  import {
    transaccionesAPI,
    type TransaccionListItem,
    type TransaccionFilters,
    type Transaccion,
    generateIdempotencyKey
  } from '../lib/api/transacciones';
  import { notifications } from '../lib/stores/notifications';
  import TransaccionesFilters from './transacciones/TransaccionesFilters.svelte';
  import TransaccionesTableFixed from './transacciones/TransaccionesTableFixed.svelte';
  import TransaccionDetalleDrawer from './transacciones/TransaccionDetalleDrawer.svelte';
  import CreateTransaccionModal from './transacciones/CreateTransaccionModal.svelte';
  // import EditTransaccionModal from './transacciones/EditTransaccionModal.svelte';
  import ConfirmDialog from './shared/ConfirmDialog.svelte';
  import Pagination from './shared/Pagination.svelte';

  // State management
  let loading = false;
  let transacciones: TransaccionListItem[] = [];
  let totalItems = 0;
  let currentPage = 1;
  let pageSize = 20;
  let sortBy = 'fecha';
  let sortOrder: 'asc' | 'desc' = 'desc';

  // Filters
  let filters: TransaccionFilters = {
    search: '',
    fecha_desde: undefined,
    fecha_hasta: undefined,
    tipo: undefined,
    estado: undefined,
    sucursal_id: undefined,
    caja_id: undefined,
    cliente_id: undefined,
    proveedor_id: undefined
  };

  // Modal states
  let showCreateModal = false;
  let showEditModal = false;
  let showDetailDrawer = false;
  let showConfirmDialog = false;

  // Modal data
  let selectedTransaccionId: number | null = null;
  let selectedTransaccion: Transaccion | null = null;
  let editTransaccionId: number | null = null;
  let confirmAction: { type: string; id: number; title: string; message: string } | null = null;
  let motivoAnulacion: string = '';

  // Error state
  let error: string | null = null;

  // Load data on mount
  onMount(() => {
    loadTransacciones();
  });

  // Load transacciones
  async function loadTransacciones() {
    loading = true;
    error = null;

    try {
      // Crear filtros compatibles con el backend (solo campos definidos)
      const backendFilters: any = {};

      // Solo agregar campos que tienen valor
      if (filters.fecha_desde) backendFilters.fecha_desde = filters.fecha_desde;
      if (filters.fecha_hasta) backendFilters.fecha_hasta = filters.fecha_hasta;
      if (filters.tipo) backendFilters.tipo = filters.tipo;
      if (filters.estado) backendFilters.estado = filters.estado;
      if (filters.sucursal_id) backendFilters.sucursal_id = filters.sucursal_id;
      if (filters.caja_id) backendFilters.caja_id = filters.caja_id;
      if (filters.cliente_id) backendFilters.cliente_id = filters.cliente_id;
      if (filters.proveedor_id) backendFilters.proveedor_id = filters.proveedor_id;
      if (filters.numero_transaccion) backendFilters.numero_transaccion = filters.numero_transaccion;
      if (filters.referencia_tipo) backendFilters.referencia_tipo = filters.referencia_tipo;
      if (filters.referencia_id) backendFilters.referencia_id = filters.referencia_id;
      if (filters.moneda) backendFilters.moneda = filters.moneda;

      const response = await transaccionesAPI.search(backendFilters, pageSize);

      transacciones = response;
      totalItems = response.length; // Sin paginación real por ahora
    } catch (err: any) {
      error = err.message || 'Error al cargar las transacciones';
      console.error('Error loading transacciones:', err);
    } finally {
      loading = false;
    }
  }

  // Event handlers
  function handleRefresh() {
    loadTransacciones();
  }

  function handleCreateNew() {
    showCreateModal = true;
  }

  function handleFilter(event: CustomEvent<TransaccionFilters>) {
    filters = { ...event.detail };
    currentPage = 1; // Reset to first page
    loadTransacciones();
  }

  function handleSort(event: CustomEvent<{ field: string }>) {
    const field = event.detail.field;
    if (sortBy === field) {
      sortOrder = sortOrder === 'asc' ? 'desc' : 'asc';
    } else {
      sortBy = field;
      sortOrder = 'desc';
    }
    loadTransacciones();
  }

  function handlePageChange(event: CustomEvent<{ page: number }>) {
    currentPage = event.detail.page;
    loadTransacciones();
  }

  function handleView(event: CustomEvent<{ id: number }>) {
    selectedTransaccionId = event.detail.id;
    showDetailDrawer = true;
  }

  function handleEdit(event: CustomEvent<{ id: number }>) {
    notifications.add({
      type: 'info',
      message: 'Función de edición temporalmente deshabilitada - reiniciando servidor'
    });
  }

  function handleConfirm(event: CustomEvent<{ id: number }>) {
    const id = event.detail.id;
    confirmAction = {
      type: 'confirm',
      id,
      title: 'Confirmar Transacción',
      message: '¿Estás seguro de que deseas confirmar esta transacción? Esta acción no se puede deshacer.'
    };
    showConfirmDialog = true;
  }

  function handleCancel(event: CustomEvent<{ id: number }>) {
    const id = event.detail.id;
    confirmAction = {
      type: 'cancel',
      id,
      title: 'Anular Transacción',
      message: 'Ingresa el motivo de la anulación:'
    };
    motivoAnulacion = '';
    showConfirmDialog = true;
  }

  function handleDelete(event: CustomEvent<{ id: number }>) {
    const id = event.detail.id;
    confirmAction = {
      type: 'delete',
      id,
      title: 'Eliminar Transacción',
      message: '¿Estás seguro de que deseas eliminar esta transacción? Esta acción no se puede deshacer.'
    };
    showConfirmDialog = true;
  }

  async function executeConfirmAction() {
    if (!confirmAction) return;

    try {
      let result: Transaccion;

      switch (confirmAction.type) {
        case 'confirm':
          result = await transaccionesAPI.confirm(confirmAction.id);
          notifications.add({
            type: 'success',
            message: `Transacción ${result.numero_transaccion} confirmada correctamente`
          });
          break;

        case 'cancel':
          if (!motivoAnulacion.trim()) {
            notifications.add({ type: 'error', message: 'Motivo de anulación requerido' });
            return;
          }
          result = await transaccionesAPI.cancel(confirmAction.id, motivoAnulacion);
          notifications.add({
            type: 'success',
            message: `Transacción ${result.numero_transaccion} anulada correctamente`
          });
          break;

        case 'delete':
          await transaccionesAPI.delete(confirmAction.id);
          notifications.add({
            type: 'success',
            message: 'Transacción eliminada correctamente'
          });
          break;

        default:
          throw new Error('Acción no válida');
      }

      // Reload data
      await loadTransacciones();
    } catch (error: any) {
      notifications.add({
        type: 'error',
        message: error.message || 'Error al ejecutar la acción'
      });
    } finally {
      showConfirmDialog = false;
      confirmAction = null;
      motivoAnulacion = '';
    }
  }

  function handleCloseConfirm() {
    showConfirmDialog = false;
    confirmAction = null;
    motivoAnulacion = '';
  }

  function handleTransaccionCreated(event: CustomEvent<{ transaccion: Transaccion }>) {
    showCreateModal = false;
    loadTransacciones(); // Refresh the list
    notifications.add({
      type: 'success',
      message: `Transacción ${event.detail.transaccion.numero_transaccion} creada correctamente`
    });
  }

  function handleCloseCreate() {
    showCreateModal = false;
  }

  function handleCloseDetail() {
    showDetailDrawer = false;
    selectedTransaccionId = null;
  }

  function handleCloseEdit() {
    showEditModal = false;
    editTransaccionId = null;
  }

  function handleTransaccionUpdated(event: CustomEvent<{ transaccion: Transaccion }>) {
    showEditModal = false;
    editTransaccionId = null;
    loadTransacciones(); // Refresh the list
    notifications.add({
      type: 'success',
      message: `Transacción ${event.detail.transaccion.numero_transaccion} actualizada correctamente`
    });
  }
</script>

<div class="min-h-screen bg-gray-50">
  <!-- Header -->
  <div class="bg-white shadow-sm border-b border-gray-200">
    <div class="px-4 sm:px-6 lg:px-8">
      <div class="flex justify-between items-center py-6">
        <div class="flex-1">
          <h1 class="text-2xl font-bold text-gray-900">Transacciones</h1>
          <p class="mt-1 text-sm text-gray-500">
            Gestión de transacciones económicas y operativas
          </p>
        </div>
        <div class="flex items-center space-x-3">
          <button
            type="button"
            on:click={handleRefresh}
            disabled={loading}
            class="inline-flex items-center px-3 py-2 border border-gray-300 shadow-sm text-sm leading-4 font-medium rounded-md text-gray-700 bg-white hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500 disabled:opacity-50"
            title="Actualizar"
          >
            <RefreshCw class="h-4 w-4 {loading ? 'animate-spin' : ''}" />
          </button>

          <button
            type="button"
            on:click={handleCreateNew}
            class="inline-flex items-center px-4 py-2 border border-transparent text-sm font-medium rounded-md shadow-sm text-white bg-blue-600 hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500"
          >
            <Plus class="h-4 w-4 mr-2" />
            Nueva Transacción
          </button>
        </div>
      </div>
    </div>
  </div>

  <!-- Content -->
  <div class="px-4 sm:px-6 lg:px-8 py-6">
    <!-- Filters -->
    <div class="mb-6">
      <TransaccionesFilters {filters} on:filter={handleFilter} />
    </div>

    <!-- Error State -->
    {#if error}
      <div class="mb-6">
        <div class="bg-red-50 border border-red-200 rounded-md p-4">
          <div class="flex">
            <div class="flex-shrink-0">
              <AlertCircle class="h-5 w-5 text-red-400" />
            </div>
            <div class="ml-3 flex-1">
              <h3 class="text-sm font-medium text-red-800">Error al cargar transacciones</h3>
              <div class="mt-2 text-sm text-red-700">
                <p>{error}</p>
              </div>
              <div class="mt-4">
                <button
                  type="button"
                  on:click={handleRefresh}
                  class="text-sm font-medium text-red-800 hover:text-red-600"
                >
                  Intentar nuevamente
                </button>
              </div>
            </div>
          </div>
        </div>
      </div>
    {/if}

    <!-- Table -->
    <TransaccionesTableFixed
      {transacciones}
      {loading}
      {sortBy}
      {sortOrder}
      on:view={handleView}
      on:edit={handleEdit}
      on:confirm={handleConfirm}
      on:cancel={handleCancel}
      on:delete={handleDelete}
      on:sort={handleSort}
    />

    <!-- Pagination -->
    {#if totalItems > pageSize}
      <div class="mt-6">
        <Pagination
          {currentPage}
          {pageSize}
          {totalItems}
          on:page-change={handlePageChange}
        />
      </div>
    {/if}
  </div>
</div>

<!-- Modals and Drawers -->
{#if showCreateModal}
  <CreateTransaccionModal
    show={showCreateModal}
    on:created={handleTransaccionCreated}
    on:close={handleCloseCreate}
  />
{/if}

<!-- Edit modal temporarily disabled due to syntax error
{#if showEditModal && editTransaccionId}
  <EditTransaccionModal
    show={showEditModal}
    transaccionId={editTransaccionId}
    on:updated={handleTransaccionUpdated}
    on:close={handleCloseEdit}
  />
{/if}
-->

{#if showDetailDrawer && selectedTransaccionId}
  <TransaccionDetalleDrawer
    show={showDetailDrawer}
    transaccionId={selectedTransaccionId}
    on:close={handleCloseDetail}
    on:edit={handleEdit}
    on:confirm={handleConfirm}
    on:cancel={handleCancel}
    on:delete={handleDelete}
  />
{/if}

{#if showConfirmDialog && confirmAction}
  <ConfirmDialog
    show={showConfirmDialog}
    title={confirmAction.title}
    message={confirmAction.message}
    type={confirmAction.type === 'delete' || confirmAction.type === 'cancel' ? 'danger' : 'warning'}
    confirmText={confirmAction.type === 'confirm' ? 'Confirmar' : confirmAction.type === 'cancel' ? 'Anular' : 'Eliminar'}
    on:confirm={executeConfirmAction}
    on:cancel={handleCloseConfirm}
  >
    {#if confirmAction.type === 'cancel'}
      <div class="mt-4">
        <label for="motivo" class="block text-sm font-medium text-gray-700 mb-2">
          Motivo de la anulación
        </label>
        <textarea
          id="motivo"
          bind:value={motivoAnulacion}
          placeholder="Describe el motivo de la anulación..."
          rows="3"
          class="block w-full border-gray-300 rounded-md shadow-sm focus:ring-red-500 focus:border-red-500 sm:text-sm"
          required
        ></textarea>
      </div>
    {/if}
  </ConfirmDialog>
{/if}