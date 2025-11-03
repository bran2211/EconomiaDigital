<script lang="ts">
  import { onMount } from 'svelte';
  import {
    Plus, Edit3, Trash2, RotateCcw, Play, Square, ArrowRightLeft,
    ArrowDownCircle, Lock, Unlock, Power, PowerOff,
    Wallet, ExternalLink, AlertTriangle, BarChart3
  } from 'lucide-svelte';
  import { cajasAPI, type Caja, type CajaPaginatedResponse, type CajaListParams } from '../../lib/api/cajas';
  import { notifications } from '../../lib/stores/notifications';
  import { currentUser } from '../../lib/stores/auth';
  import { createPermissionStore, createAnyPermissionStore } from '../../lib/stores/permissions';

  import LoadingSpinner from '../LoadingSpinner.svelte';
  import Pagination from '../shared/Pagination.svelte';
  import ConfirmDialog from '../shared/ConfirmDialog.svelte';
  import CajaFilters from './CajaFilters.svelte';
  import CreateCajaModal from './CreateCajaModal.svelte';
  import EditCajaModal from './EditCajaModal.svelte';
  import AbrirCajaModal from './AbrirCajaModal.svelte';
  import CerrarCajaModal from './CerrarCajaModal.svelte';
  import MovimientoCajaModal from './MovimientoCajaModal.svelte';
  import TransferenciaCajaModal from './TransferenciaCajaModal.svelte';
  import KardexCajaDrawer from './KardexCajaDrawer.svelte';

  // Permission stores
  const canCreate = createPermissionStore('cajas.create');
  const canEdit = createPermissionStore('cajas.update');
  const canDelete = createPermissionStore('cajas.delete');
  const canActivate = createAnyPermissionStore(['cajas.activate', 'cajas.update']);
  const canOperate = createAnyPermissionStore(['cajas.abrir', 'cajas.cerrar', 'cajas.movimientos', 'cajas.update']);

  // State
  let loading = true;
  let cajas: Caja[] = [];
  let pagination = {
    page: 1,
    limit: 10,
    total: 0,
    total_pages: 0,
    has_next: false,
    has_prev: false
  };

  // Filters
  let filters: CajaListParams = {
    page: 1,
    limit: 10,
    order_by: 'created_at',
    order_direction: 'desc'
  };

  // Modals
  let showCreateModal = false;
  let showEditModal = false;
  let showAbrirModal = false;
  let showCerrarModal = false;
  let showMovimientoModal = false;
  let showTransferenciaModal = false;
  let showKardexDrawer = false;
  let selectedCaja: Caja | null = null;

  // Confirm dialogs
  let showConfirmDialog = false;
  let confirmDialog = {
    title: '',
    message: '',
    type: 'danger' as 'danger' | 'warning' | 'info',
    action: null as (() => Promise<void>) | null,
    loading: false
  };

  async function loadCajas() {
    loading = true;
    try {
      const response = await cajasAPI.getCajas(filters);
      cajas = response.cajas || [];
      pagination = response.pagination || {
        page: 1,
        limit: 10,
        total: 0,
        total_pages: 0,
        has_next: false,
        has_prev: false
      };
    } catch (error) {
      notifications.add({
        type: 'error',
        title: 'Error',
        message: error instanceof Error ? error.message : 'Error al cargar cajas',
        duration: 5000
      });
    } finally {
      loading = false;
    }
  }

  function handleFilter(event: CustomEvent<CajaListParams>) {
    filters = { ...filters, ...event.detail };
    loadCajas();
  }

  function handleResetFilters() {
    filters = {
      page: 1,
      limit: 10,
      order_by: 'created_at',
      order_direction: 'desc'
    };
    loadCajas();
  }

  function handlePageChange(event: CustomEvent<{ page: number }>) {
    filters.page = event.detail.page;
    loadCajas();
  }

  function handleCreate() {
    showCreateModal = true;
  }

  function handleEdit(caja: Caja) {
    selectedCaja = caja;
    showEditModal = true;
  }

  function handleCloseModals() {
    showCreateModal = false;
    showEditModal = false;
    showAbrirModal = false;
    showCerrarModal = false;
    showMovimientoModal = false;
    showTransferenciaModal = false;
    showKardexDrawer = false;
    selectedCaja = null;
  }

  function handleCreated() {
    handleCloseModals();
    loadCajas();
  }

  function handleUpdated() {
    handleCloseModals();
    loadCajas();
  }

  // Action modal handlers
  function handleAbrir(caja: Caja) {
    selectedCaja = caja;
    showAbrirModal = true;
  }

  function handleCerrar(caja: Caja) {
    selectedCaja = caja;
    showCerrarModal = true;
  }

  function handleMovimiento(caja: Caja) {
    selectedCaja = caja;
    showMovimientoModal = true;
  }

  function handleTransferencia(caja: Caja) {
    selectedCaja = caja;
    showTransferenciaModal = true;
  }

  function handleKardex(caja: Caja) {
    selectedCaja = caja;
    showKardexDrawer = true;
  }

  function handleActionCompleted() {
    handleCloseModals();
    loadCajas();
  }

  // Action handlers
  function handleDelete(caja: Caja) {
    if (caja.estado === 'abierta') {
      notifications.add({
        type: 'warning',
        title: 'No se puede eliminar',
        message: 'No se puede eliminar una caja que está abierta. Cierre la caja primero.',
        duration: 5000
      });
      return;
    }

    showConfirmDialog = true;
    confirmDialog = {
      title: 'Eliminar Caja',
      message: `¿Está seguro de que desea eliminar la caja "${caja.codigo}"? Esta acción se puede revertir posteriormente.`,
      type: 'danger',
      action: async () => {
        try {
          confirmDialog.loading = true;
          await cajasAPI.deleteCaja(caja.id, $currentUser?.id || 1);
          notifications.add({
            type: 'success',
            title: 'Caja eliminada',
            message: `La caja ${caja.codigo} ha sido eliminada`,
            duration: 3000
          });
          loadCajas();
        } catch (error) {
          notifications.add({
            type: 'error',
            title: 'Error',
            message: error instanceof Error ? error.message : 'Error al eliminar caja',
            duration: 5000
          });
        } finally {
          confirmDialog.loading = false;
          showConfirmDialog = false;
        }
      },
      loading: false
    };
  }

  function handleRestore(caja: Caja) {
    showConfirmDialog = true;
    confirmDialog = {
      title: 'Restaurar Caja',
      message: `¿Está seguro de que desea restaurar la caja "${caja.codigo}"?`,
      type: 'info',
      action: async () => {
        try {
          confirmDialog.loading = true;
          await cajasAPI.restoreCaja(caja.id);
          notifications.add({
            type: 'success',
            title: 'Caja restaurada',
            message: `La caja ${caja.codigo} ha sido restaurada`,
            duration: 3000
          });
          loadCajas();
        } catch (error) {
          notifications.add({
            type: 'error',
            title: 'Error',
            message: error instanceof Error ? error.message : 'Error al restaurar caja',
            duration: 5000
          });
        } finally {
          confirmDialog.loading = false;
          showConfirmDialog = false;
        }
      },
      loading: false
    };
  }

  function handleActivateDeactivate(caja: Caja, activate: boolean) {
    const action = activate ? 'activar' : 'desactivar';
    showConfirmDialog = true;
    confirmDialog = {
      title: `${activate ? 'Activar' : 'Desactivar'} Caja`,
      message: `¿Está seguro de que desea ${action} la caja "${caja.codigo}"?`,
      type: 'warning',
      action: async () => {
        try {
          confirmDialog.loading = true;
          if (activate) {
            await cajasAPI.activateCaja(caja.id);
          } else {
            await cajasAPI.deactivateCaja(caja.id);
          }
          notifications.add({
            type: 'success',
            title: `Caja ${activate ? 'activada' : 'desactivada'}`,
            message: `La caja ${caja.codigo} ha sido ${activate ? 'activada' : 'desactivada'}`,
            duration: 3000
          });
          loadCajas();
        } catch (error) {
          notifications.add({
            type: 'error',
            title: 'Error',
            message: error instanceof Error ? error.message : `Error al ${action} caja`,
            duration: 5000
          });
        } finally {
          confirmDialog.loading = false;
          showConfirmDialog = false;
        }
      },
      loading: false
    };
  }

  function formatCurrency(amount: string): string {
    const num = parseFloat(amount);
    return `Q ${num.toLocaleString('es-GT', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
  }

  function formatDate(dateString: string): string {
    return new Date(dateString).toLocaleDateString('es-GT', {
      year: 'numeric',
      month: '2-digit',
      day: '2-digit',
      hour: '2-digit',
      minute: '2-digit'
    });
  }

  function getEstadoBadgeClass(estado: string): string {
    switch (estado) {
      case 'abierta':
        return 'bg-green-100 text-green-800';
      case 'cerrada':
        return 'bg-gray-100 text-gray-800';
      case 'bloqueada':
        return 'bg-red-100 text-red-800';
      case 'arqueo_pendiente':
        return 'bg-yellow-100 text-yellow-800';
      default:
        return 'bg-gray-100 text-gray-800';
    }
  }

  function canPerformAction(caja: Caja, action: string): boolean {
    switch (action) {
      case 'abrir':
        return caja.estado === 'cerrada' && caja.activa && $canOperate;
      case 'cerrar':
        return caja.estado === 'abierta' && $canOperate;
      case 'movimiento':
        return caja.estado === 'abierta' && caja.activa && $canOperate;
      case 'transferir':
        return caja.estado === 'abierta' && caja.activa && $canOperate;
      case 'bloquear':
        return caja.estado !== 'bloqueada' && $canActivate;
      case 'desbloquear':
        return caja.estado === 'bloqueada' && $canActivate;
      default:
        return false;
    }
  }


  onMount(() => {
    loadCajas();
  });
</script>

<div>
  <!-- Header -->
  <div class="mb-6">
    <div class="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
      <div class="space-y-1">
        <h1 class="text-2xl font-bold bg-gradient-to-r from-slate-900 to-slate-700 bg-clip-text text-transparent">
          Gestión de Cajas
        </h1>
        <p class="text-slate-600 text-sm">Administra las cajas del sistema y sus operaciones</p>
      </div>
      {#if $canCreate}
        <button
          type="button"
          on:click={handleCreate}
          class="inline-flex items-center gap-2 px-4 py-2 bg-primary-600 text-white rounded-lg hover:bg-primary-700 focus:outline-none focus:ring-2 focus:ring-primary-500 transition-colors"
        >
          <Plus class="h-4 w-4" />
          Nueva Caja
        </button>
      {/if}
    </div>
  </div>

  <!-- Filters -->
  <CajaFilters {filters} on:filter={handleFilter} on:reset={handleResetFilters} />

  <!-- Content -->
  {#if loading}
    <LoadingSpinner message="Cargando cajas..." />
  {:else if cajas && cajas.length === 0}
    <div class="bg-white rounded-lg border border-gray-200 p-12 shadow-sm">
      <div class="text-center">
        <Wallet class="mx-auto h-12 w-12 text-gray-400" />
        <h3 class="mt-4 text-lg font-medium text-gray-900">No hay cajas</h3>
        <p class="mt-2 text-sm text-gray-500">
          {filters.search || filters.sucursal_id || filters.estado || filters.moneda || filters.activa !== undefined
            ? 'No se encontraron cajas con los filtros aplicados.'
            : 'Comienza creando tu primera caja.'}
        </p>
        {#if $canCreate && !filters.search && !filters.sucursal_id}
          <div class="mt-6">
            <button
              type="button"
              on:click={handleCreate}
              class="inline-flex items-center gap-2 px-4 py-2 bg-primary-600 text-white rounded-lg hover:bg-primary-700 focus:outline-none focus:ring-2 focus:ring-primary-500 transition-colors"
            >
              <Plus class="h-4 w-4" />
              Crear Primera Caja
            </button>
          </div>
        {/if}
      </div>
    </div>
  {:else if cajas && cajas.length > 0}
    <!-- Table -->
    <div class="bg-white rounded-lg border border-gray-200 shadow-sm overflow-hidden">
      <div class="overflow-x-auto">
        <table class="min-w-full divide-y divide-gray-200">
          <thead class="bg-gray-50">
            <tr>
              <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                Caja
              </th>
              <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                Sucursal
              </th>
              <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                Estado
              </th>
              <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                Tipo
              </th>
              <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                Moneda
              </th>
              <th class="px-6 py-3 text-right text-xs font-medium text-gray-500 uppercase tracking-wider">
                Saldo Actual
              </th>
              <th class="px-6 py-3 text-center text-xs font-medium text-gray-500 uppercase tracking-wider">
                Activa
              </th>
              <th class="px-6 py-3 text-right text-xs font-medium text-gray-500 uppercase tracking-wider">
                Acciones
              </th>
            </tr>
          </thead>
          <tbody class="bg-white divide-y divide-gray-200">
            {#each cajas as caja (caja.id)}
              <tr class="hover:bg-gray-50 {caja.deleted_at ? 'opacity-60' : ''}">
                <td class="px-6 py-4 whitespace-nowrap">
                  <div>
                    <div class="text-sm font-medium text-gray-900">{caja.codigo}</div>
                    <div class="text-sm text-gray-500">{caja.nombre}</div>
                  </div>
                </td>
                <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                  Sucursal {caja.sucursal_id}
                </td>
                <td class="px-6 py-4 whitespace-nowrap">
                  <span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium {getEstadoBadgeClass(caja.estado)}">
                    {caja.estado.replace('_', ' ')}
                  </span>
                </td>
                <td class="px-6 py-4 whitespace-nowrap">
                  <span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium {caja.tipo_caja === 'operativa' ? 'bg-blue-100 text-blue-800' : 'bg-purple-100 text-purple-800'}">
                    {caja.tipo_caja === 'operativa' ? 'Operativa' : 'Cuenta Receptora'}
                  </span>
                </td>
                <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                  {caja.moneda}
                </td>
                <td class="px-6 py-4 whitespace-nowrap text-right text-sm font-mono text-gray-900">
                  {formatCurrency(caja.saldo_actual)}
                </td>
                <td class="px-6 py-4 whitespace-nowrap text-center">
                  <span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium {caja.activa ? 'bg-green-100 text-green-800' : 'bg-gray-100 text-gray-800'}">
                    {caja.activa ? 'Sí' : 'No'}
                  </span>
                </td>
                <td class="px-6 py-4 whitespace-nowrap text-center">
                  <div class="flex items-center justify-center space-x-1">
                    <!-- Edit -->
                    {#if $canEdit && !caja.deleted_at}
                      <button
                        on:click={() => handleEdit(caja)}
                        class="p-2 text-slate-400 hover:text-primary-600 hover:bg-primary-50 rounded-lg transition-all duration-150"
                        title="Editar caja"
                      >
                        <Edit3 class="h-4 w-4" />
                      </button>
                    {/if}

                    <!-- Abrir -->
                    {#if canPerformAction(caja, 'abrir')}
                      <button
                        on:click={() => handleAbrir(caja)}
                        class="p-2 text-slate-400 hover:text-green-600 hover:bg-green-50 rounded-lg transition-all duration-150"
                        title="Abrir caja"
                      >
                        <Play class="h-4 w-4" />
                      </button>
                    {/if}

                    <!-- Cerrar -->
                    {#if canPerformAction(caja, 'cerrar')}
                      <button
                        on:click={() => handleCerrar(caja)}
                        class="p-2 text-slate-400 hover:text-orange-600 hover:bg-orange-50 rounded-lg transition-all duration-150"
                        title="Cerrar caja"
                      >
                        <Square class="h-4 w-4" />
                      </button>
                    {/if}

                    <!-- Movimiento -->
                    {#if canPerformAction(caja, 'movimiento')}
                      <button
                        on:click={() => handleMovimiento(caja)}
                        class="p-2 text-slate-400 hover:text-blue-600 hover:bg-blue-50 rounded-lg transition-all duration-150"
                        title="Registrar movimiento"
                      >
                        <ArrowDownCircle class="h-4 w-4" />
                      </button>
                    {/if}

                    <!-- Transferir -->
                    {#if canPerformAction(caja, 'transferir')}
                      <button
                        on:click={() => handleTransferencia(caja)}
                        class="p-2 text-slate-400 hover:text-purple-600 hover:bg-purple-50 rounded-lg transition-all duration-150"
                        title="Transferir"
                      >
                        <ArrowRightLeft class="h-4 w-4" />
                      </button>
                    {/if}

                    <!-- Kardex -->
                    {#if !caja.deleted_at}
                      <button
                        on:click={() => handleKardex(caja)}
                        class="p-2 text-slate-400 hover:text-teal-600 hover:bg-teal-50 rounded-lg transition-all duration-150"
                        title="Ver Kardex"
                      >
                        <BarChart3 class="h-4 w-4" />
                      </button>
                    {/if}

                    <!-- Activate/Deactivate -->
                    {#if $canActivate && !caja.deleted_at}
                      <button
                        on:click={() => handleActivateDeactivate(caja, !caja.activa)}
                        class="p-2 text-slate-400 hover:text-indigo-600 hover:bg-indigo-50 rounded-lg transition-all duration-150"
                        title={caja.activa ? 'Desactivar caja' : 'Activar caja'}
                      >
                        {#if caja.activa}
                          <PowerOff class="h-4 w-4" />
                        {:else}
                          <Power class="h-4 w-4" />
                        {/if}
                      </button>
                    {/if}

                    <!-- Delete/Restore -->
                    {#if $canDelete}
                      {#if !caja.deleted_at}
                        <button
                          on:click={() => handleDelete(caja)}
                          class="p-2 text-slate-400 hover:text-red-600 hover:bg-red-50 rounded-lg transition-all duration-150"
                          title="Eliminar caja"
                        >
                          <Trash2 class="h-4 w-4" />
                        </button>
                      {:else}
                        <button
                          on:click={() => handleRestore(caja)}
                          class="p-2 text-slate-400 hover:text-green-600 hover:bg-green-50 rounded-lg transition-all duration-150"
                          title="Restaurar caja"
                        >
                          <RotateCcw class="h-4 w-4" />
                        </button>
                      {/if}
                    {/if}
                  </div>
                </td>
              </tr>
            {/each}
          </tbody>
        </table>
      </div>
    </div>

    <!-- Pagination -->
    <div class="mt-6">
      <Pagination
        currentPage={pagination.page}
        totalPages={pagination.total_pages}
        hasNext={pagination.has_next}
        hasPrev={pagination.has_prev}
        total={pagination.total}
        limit={pagination.limit}
        on:pageChange={handlePageChange}
      />
    </div>
  {/if}
</div>

<!-- Modals -->
{#if showCreateModal}
  <CreateCajaModal on:close={handleCloseModals} on:created={handleCreated} />
{/if}

{#if showEditModal && selectedCaja}
  <EditCajaModal caja={selectedCaja} on:close={handleCloseModals} on:updated={handleUpdated} />
{/if}

{#if showAbrirModal && selectedCaja}
  <AbrirCajaModal caja={selectedCaja} on:close={handleCloseModals} on:opened={handleActionCompleted} />
{/if}

{#if showCerrarModal && selectedCaja}
  <CerrarCajaModal caja={selectedCaja} montoTeorico={selectedCaja.saldo_actual} on:close={handleCloseModals} on:closed={handleActionCompleted} />
{/if}

{#if showMovimientoModal && selectedCaja}
  <MovimientoCajaModal caja={selectedCaja} on:close={handleCloseModals} on:movement_registered={handleActionCompleted} />
{/if}

{#if showTransferenciaModal && selectedCaja}
  <TransferenciaCajaModal caja={selectedCaja} on:close={handleCloseModals} on:transfer_completed={handleActionCompleted} />
{/if}

<!-- Kardex Drawer -->
<KardexCajaDrawer
  bind:open={showKardexDrawer}
  cajaId={selectedCaja?.id || null}
  on:close={handleCloseModals}
/>

<!-- Confirm Dialog -->
<ConfirmDialog
  bind:show={showConfirmDialog}
  title={confirmDialog.title}
  message={confirmDialog.message}
  type={confirmDialog.type}
  loading={confirmDialog.loading}
  on:confirm={() => confirmDialog.action?.()}
  on:cancel={() => { showConfirmDialog = false; }}
  on:close={() => { showConfirmDialog = false; }}
/>