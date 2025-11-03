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
  import TransaccionesTable from './transacciones/TransaccionesTable.svelte';
  import TransaccionDetalleDrawer from './transacciones/TransaccionDetalleDrawer.svelte';
  import CreateTransaccionModal from './transacciones/CreateTransaccionModal.svelte';
  import EditTransaccionModal from './transacciones/EditTransaccionModal.svelte';
  import ConfirmDialog from './shared/ConfirmDialog.svelte';
  import Pagination from './shared/Pagination.svelte';

  // State management
  let loading = false;
  let transacciones: TransaccionListItem[] = [];
  let totalItems = 0;
  let currentPage = 1;
  let pageSize = 20;
  let totalPages = 0;
  let sortBy = 'fecha';
  let sortOrder: 'asc' | 'desc' = 'desc';

  // Filters
  let filters: TransaccionFilters = {};

  // Modal states
  let showCreateModal = false;
  let showEditModal = false;
  let showDetailDrawer = false;
  let showConfirmDialog = false;

  // Modal data
  let selectedTransaccionId: number | null = null;
  let selectedTransaccion: Transaccion | null = null;
  let confirmAction: { type: string; id: number; title: string; message: string; data?: any } | null = null;
  let motivoAnulacion: string = '';

  // Error state
  let error: string | null = null;

  onMount(() => {
    loadTransacciones();

    // URL state management
    updateFromURL();
    window.addEventListener('popstate', updateFromURL);

    return () => {
      window.removeEventListener('popstate', updateFromURL);
    };
  });

  function updateFromURL() {
    const url = new URL(window.location.href);
    const params = url.searchParams;

    // Update pagination
    currentPage = parseInt(params.get('page') || '1');
    pageSize = parseInt(params.get('limit') || '20');

    // Update filters
    filters = {
      search: params.get('search') || undefined,
      tipo: params.get('tipo') || undefined,
      estado: params.get('estado') || undefined,
      sucursal_id: params.get('sucursal_id') ? parseInt(params.get('sucursal_id')!) : undefined,
      caja_id: params.get('caja_id') ? parseInt(params.get('caja_id')!) : undefined,
      cliente_id: params.get('cliente_id') ? parseInt(params.get('cliente_id')!) : undefined,
      proveedor_id: params.get('proveedor_id') ? parseInt(params.get('proveedor_id')!) : undefined,
      fecha_desde: params.get('fecha_desde') || undefined,
      fecha_hasta: params.get('fecha_hasta') || undefined,
      moneda: params.get('moneda') || undefined,
      include_deleted: params.get('include_deleted') === 'true',
      sort_by: params.get('sort_by') || 'fecha',
      order: (params.get('order') as 'asc' | 'desc') || 'desc'
    };

    sortBy = filters.sort_by || 'fecha';
    sortOrder = filters.order || 'desc';
  }

  function updateURL() {
    const url = new URL(window.location.href);
    const params = url.searchParams;

    // Clear existing params
    params.delete('page');
    params.delete('limit');
    params.delete('search');
    params.delete('tipo');
    params.delete('estado');
    params.delete('sucursal_id');
    params.delete('caja_id');
    params.delete('cliente_id');
    params.delete('proveedor_id');
    params.delete('fecha_desde');
    params.delete('fecha_hasta');
    params.delete('moneda');
    params.delete('include_deleted');
    params.delete('sort_by');
    params.delete('order');

    // Set current values
    if (currentPage > 1) params.set('page', currentPage.toString());
    if (pageSize !== 20) params.set('limit', pageSize.toString());
    if (filters.search) params.set('search', filters.search);
    if (filters.tipo) params.set('tipo', filters.tipo);
    if (filters.estado) params.set('estado', filters.estado);
    if (filters.sucursal_id) params.set('sucursal_id', filters.sucursal_id.toString());
    if (filters.caja_id) params.set('caja_id', filters.caja_id.toString());
    if (filters.cliente_id) params.set('cliente_id', filters.cliente_id.toString());
    if (filters.proveedor_id) params.set('proveedor_id', filters.proveedor_id.toString());
    if (filters.fecha_desde) params.set('fecha_desde', filters.fecha_desde);
    if (filters.fecha_hasta) params.set('fecha_hasta', filters.fecha_hasta);
    if (filters.moneda) params.set('moneda', filters.moneda);
    if (filters.include_deleted) params.set('include_deleted', 'true');
    if (sortBy !== 'fecha') params.set('sort_by', sortBy);
    if (sortOrder !== 'desc') params.set('order', sortOrder);

    // Update URL without page reload
    window.history.replaceState({}, '', url.toString());
  }

  async function loadTransacciones() {
    loading = true;
    error = null;

    try {
      const response = await transaccionesAPI.getAll({
        ...filters,
        page: currentPage,
        limit: pageSize,
        sort_by: sortBy,
        order: sortOrder
      });

      transacciones = response.items || response.transacciones || [];
      totalItems = response.total;
      totalPages = response.total_pages;

      updateURL();
    } catch (err: any) {
      console.error('Error loading transactions:', err);
      error = err.message || 'Error al cargar las transacciones';
      notifications.add({
        type: 'error',
        message: error
      });
    } finally {
      loading = false;
    }
  }

  // Event handlers
  function handleFilter(event: CustomEvent<TransaccionFilters>) {
    filters = event.detail;
    currentPage = 1; // Reset to first page
    loadTransacciones();
  }

  function handleClearFilters() {
    filters = {};
    currentPage = 1;
    loadTransacciones();
  }

  function handleSort(event: CustomEvent<{ field: string; order: 'asc' | 'desc' }>) {
    sortBy = event.detail.field;
    sortOrder = event.detail.order;
    loadTransacciones();
  }

  function handlePageChange(event: CustomEvent<{ page: number }>) {
    currentPage = event.detail.page;
    loadTransacciones();
  }

  function handlePageSizeChange(event: CustomEvent<{ pageSize: number }>) {
    pageSize = event.detail.pageSize;
    currentPage = 1;
    loadTransacciones();
  }

  // Modal handlers
  function handleView(event: CustomEvent<{ id: number }>) {
    selectedTransaccionId = event.detail.id;
    showDetailDrawer = true;
  }

  function handleEdit(event: CustomEvent<{ id: number }>) {
    selectedTransaccionId = event.detail.id;
    showEditModal = true;
  }

  function handleCreate() {
    showCreateModal = true;
  }

  function handleCreated(event: CustomEvent<{ transaccion: Transaccion }>) {
    showCreateModal = false;
    loadTransacciones(); // Refresh the list

    // Optionally show the created transaction
    selectedTransaccionId = event.detail.transaccion.id;
    showDetailDrawer = true;
  }

  function handleUpdated(event: CustomEvent<{ transaccion: Transaccion }>) {
    showEditModal = false;
    loadTransacciones(); // Refresh the list

    // Update selected transaction if drawer is open
    if (showDetailDrawer && selectedTransaccionId === event.detail.transaccion.id) {
      selectedTransaccion = event.detail.transaccion;
    }
  }

  // Confirmation handlers
  function handleConfirm(event: CustomEvent<{ id: number }>) {
    confirmAction = {
      type: 'confirm',
      id: event.detail.id,
      title: 'Confirmar Transacción',
      message: '¿Está seguro de que desea confirmar esta transacción? Esta acción afectará los saldos y el inventario.'
    };
    showConfirmDialog = true;
  }

  function handleCancel(event: CustomEvent<{ id: number }>) {
    confirmAction = {
      type: 'cancel',
      id: event.detail.id,
      title: 'Anular Transacción',
      message: 'Ingrese el motivo de la anulación:'
    };
    showConfirmDialog = true;
  }

  function handleDelete(event: CustomEvent<{ id: number }>) {
    confirmAction = {
      type: 'delete',
      id: event.detail.id,
      title: 'Eliminar Transacción',
      message: '¿Está seguro de que desea eliminar esta transacción? Esta acción puede deshacerse.'
    };
    showConfirmDialog = true;
  }

  function handleRestore(event: CustomEvent<{ id: number }>) {
    confirmAction = {
      type: 'restore',
      id: event.detail.id,
      title: 'Restaurar Transacción',
      message: '¿Está seguro de que desea restaurar esta transacción?'
    };
    showConfirmDialog = true;
  }

  async function executeConfirmAction() {
    if (!confirmAction) return;

    try {
      let result: any;
      const idempotencyKey = generateIdempotencyKey();

      switch (confirmAction.type) {
        case 'confirm':
          result = await transaccionesAPI.confirm(confirmAction.id, { idempotencyKey });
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
          result = await transaccionesAPI.delete(confirmAction.id);
          notifications.add({
            type: 'success',
            message: 'Transacción eliminada correctamente'
          });
          break;

        case 'restore':
          result = await transaccionesAPI.restore(confirmAction.id);
          notifications.add({
            type: 'success',
            message: 'Transacción restaurada correctamente'
          });
          break;
      }

      // Refresh the list
      loadTransacciones();

      // Update drawer if open
      if (showDetailDrawer && selectedTransaccionId === confirmAction.id && result) {
        selectedTransaccion = result;
      }
    } catch (error: any) {
      console.error('Error executing action:', error);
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

  // Export handler
  async function handleExport(event: CustomEvent<{ format: 'csv' | 'json' }>) {
    try {
      const blob = await transaccionesAPI.exportData({
        ...filters,
        format: event.detail.format
      });

      // Download the file
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `transacciones_${new Date().toISOString().split('T')[0]}.${event.detail.format}`;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      URL.revokeObjectURL(url);

      notifications.add({
        type: 'success',
        message: `Archivo ${event.detail.format.toUpperCase()} descargado correctamente`
      });
    } catch (error: any) {
      console.error('Error exporting data:', error);
      notifications.add({
        type: 'error',
        message: error.message || 'Error al exportar los datos'
      });
    }
  }

  function handleRefresh() {
    loadTransacciones();
  }

  // Close handlers
  function handleCloseDrawer() {
    showDetailDrawer = false;
    selectedTransaccionId = null;
    selectedTransaccion = null;
  }

  function handleCloseCreateModal() {
    showCreateModal = false;
  }

  function handleCloseEditModal() {
    showEditModal = false;
    selectedTransaccionId = null;
  }

  function handleCloseConfirm() {
    showConfirmDialog = false;
    confirmAction = null;
    motivoAnulacion = '';
  }

  function handleCancelDialogPrompt() {
    if (confirmAction && motivoAnulacion.trim()) {
      executeConfirmAction();
    }
  }
</script>

<div class="min-h-screen bg-gray-50">
  <!-- Header -->
  <div class="bg-white shadow-sm border-b border-gray-200">
    <div class="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
      <div class="flex flex-col gap-4 sm:flex-row sm:justify-between sm:items-center py-6">
        <div>
          <h1 class="text-2xl font-bold text-gray-900">Transacciones</h1>
          <p class="mt-1 text-sm text-gray-500">
            Gestión de transacciones económicas y operativas
          </p>
        </div>

        <div class="flex gap-3">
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
            on:click={handleCreate}
            class="inline-flex items-center px-4 py-2 border border-transparent text-sm font-medium rounded-md text-white bg-blue-600 hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500"
          >
            <Plus class="h-4 w-4 mr-2" />
            <span class="hidden sm:inline">Nueva Transacción</span>
            <span class="sm:hidden">Nueva</span>
          </button>
        </div>
      </div>
    </div>
  </div>

  <!-- Content -->
  <div class="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
    <!-- Filters -->
    <TransaccionesFilters
      {filters}
      {loading}
      total={totalItems}
      on:filter={handleFilter}
      on:export={handleExport}
      on:clear={handleClearFilters}
    />

    <!-- Error State -->
    {#if error}
      <div class="bg-red-50 border-l-4 border-red-400 p-4 mb-6">
        <div class="flex">
          <div class="flex-shrink-0">
            <AlertCircle class="h-5 w-5 text-red-400" />
          </div>
          <div class="ml-3">
            <h3 class="text-sm font-medium text-red-800">Error al cargar transacciones</h3>
            <p class="mt-1 text-sm text-red-700">{error}</p>
            <div class="mt-3">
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
    {/if}

    <!-- Table -->
    <TransaccionesTable
      {transacciones}
      {loading}
      {sortBy}
      {sortOrder}
      on:view={handleView}
      on:edit={handleEdit}
      on:delete={handleDelete}
      on:restore={handleRestore}
      on:confirm={handleConfirm}
      on:cancel={handleCancel}
      on:sort={handleSort}
    />

    <!-- Pagination -->
    {#if totalItems > 0}
      <div class="mt-6">
        <Pagination
          currentPage={currentPage}
          totalPages={totalPages}
          totalItems={totalItems}
          pageSize={pageSize}
          on:pageChange={handlePageChange}
          on:pageSizeChange={handlePageSizeChange}
        />
      </div>
    {/if}
  </div>
</div>

<!-- Modals and Drawers -->
<CreateTransaccionModal
  bind:show={showCreateModal}
  on:close={handleCloseCreateModal}
  on:created={handleCreated}
/>

<EditTransaccionModal
  bind:show={showEditModal}
  {selectedTransaccionId}
  on:close={handleCloseEditModal}
  on:updated={handleUpdated}
/>

<TransaccionDetalleDrawer
  bind:show={showDetailDrawer}
  {selectedTransaccionId}
  transaccion={selectedTransaccion}
  on:close={handleCloseDrawer}
  on:edit={handleEdit}
  on:delete={handleDelete}
  on:restore={handleRestore}
  on:confirm={handleConfirm}
  on:cancel={handleCancel}
/>

<!-- Confirmation Dialog -->
{#if confirmAction}
  {#if confirmAction.type === 'cancel'}
    <!-- Special dialog for cancel with motivo input -->
    <div class="fixed inset-0 z-50 overflow-y-auto" role="dialog" aria-modal="true">
      <div class="flex items-end justify-center min-h-screen pt-4 px-4 pb-20 text-center sm:block sm:p-0">
        <div class="fixed inset-0 bg-gray-500 bg-opacity-75 transition-opacity"></div>
        <div class="inline-block align-bottom bg-white rounded-lg text-left overflow-hidden shadow-xl transform transition-all sm:my-8 sm:align-middle sm:max-w-lg sm:w-full">
          <div class="bg-white px-4 pt-5 pb-4 sm:p-6 sm:pb-4">
            <div class="sm:flex sm:items-start">
              <div class="mx-auto flex-shrink-0 flex items-center justify-center h-12 w-12 rounded-full bg-red-100 sm:mx-0 sm:h-10 sm:w-10">
                <AlertCircle class="h-6 w-6 text-red-600" />
              </div>
              <div class="mt-3 text-center sm:mt-0 sm:ml-4 sm:text-left flex-1">
                <h3 class="text-lg font-medium text-gray-900">{confirmAction.title}</h3>
                <div class="mt-2">
                  <p class="text-sm text-gray-500 mb-4">{confirmAction.message}</p>
                  <textarea
                    bind:value={motivoAnulacion}
                    placeholder="Motivo de la anulación..."
                    rows="3"
                    class="block w-full border border-gray-300 rounded-md px-3 py-2 focus:ring-1 focus:ring-red-500 focus:border-red-500"
                    required
                  ></textarea>
                </div>
              </div>
            </div>
          </div>
          <div class="bg-gray-50 px-4 py-3 sm:px-6 sm:flex sm:flex-row-reverse">
            <button
              type="button"
              on:click={executeConfirmAction}
              disabled={!motivoAnulacion?.trim()}
              class="w-full inline-flex justify-center rounded-md border border-transparent shadow-sm px-4 py-2 bg-red-600 text-base font-medium text-white hover:bg-red-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-red-500 sm:ml-3 sm:w-auto sm:text-sm disabled:opacity-50 disabled:cursor-not-allowed"
            >
              Anular
            </button>
            <button
              type="button"
              on:click={handleCloseConfirm}
              class="mt-3 w-full inline-flex justify-center rounded-md border border-gray-300 shadow-sm px-4 py-2 bg-white text-base font-medium text-gray-700 hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-indigo-500 sm:mt-0 sm:ml-3 sm:w-auto sm:text-sm"
            >
              Cancelar
            </button>
          </div>
        </div>
      </div>
    </div>
  {:else}
    <ConfirmDialog
      bind:show={showConfirmDialog}
      title={confirmAction.title}
      message={confirmAction.message}
      type={confirmAction.type === 'delete' ? 'danger' : 'warning'}
      confirmText={confirmAction.type === 'delete' ? 'Eliminar' : confirmAction.type === 'confirm' ? 'Confirmar' : 'Restaurar'}
      on:confirm={executeConfirmAction}
      on:cancel={handleCloseConfirm}
      on:close={handleCloseConfirm}
    />
  {/if}
{/if}

<style>
  /* Ensure smooth page transitions */
  .min-h-screen {
    transition: all 0.3s ease-in-out;
  }

  /* Loading animation for refresh button */
  .animate-spin {
    animation: spin 1s linear infinite;
  }

  @keyframes spin {
    from {
      transform: rotate(0deg);
    }
    to {
      transform: rotate(360deg);
    }
  }
</style>