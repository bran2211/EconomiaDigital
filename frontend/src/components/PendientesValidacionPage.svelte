<script lang="ts">
  import { onMount } from 'svelte';
  import {
    Search,
    Eye,
    CheckCircle,
    XCircle,
    Calendar,
    User,
    Receipt,
    Clock,
    ArrowLeft,
    ChevronLeft,
    ChevronRight,
    Home
  } from 'lucide-svelte';
  import { ventasAPI, type Venta, type VentaPaginatedResponse } from '../lib/api/ventas';
  import { notifications } from '../lib/stores/notifications';
  import ViewVentaModal from './ViewVentaModal.svelte';
  import ConfirmStatusChangeModal from './ConfirmStatusChangeModal.svelte';
  import LoadingSpinner from './LoadingSpinner.svelte';

  let ventas: Venta[] = [];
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

  // Modals
  let showViewModal = false;
  let viewingVenta: Venta | null = null;
  let showConfirmStatusChange = false;
  let statusChangeData: { venta: Venta; action: string; newStatus: string } | null = null;

  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleDateString('es-ES', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    });
  };

  const formatCurrency = (amount: number) => {
    return new Intl.NumberFormat('es-GT', {
      style: 'currency',
      currency: 'GTQ',
      minimumFractionDigits: 2
    }).format(amount);
  };

  async function loadVentas() {
    if (loading) return;

    loading = true;
    try {
      const params = {
        page: pagination.page,
        limit: pagination.limit,
        search: searchTerm || undefined
      };

      const response = await ventasAPI.getPendientesValidacion(params);
      ventas = response.ventas || [];
      pagination = {
        page: response.pagination.page || 1,
        limit: response.pagination.limit || 10,
        total: response.pagination.total || 0,
        total_pages: response.pagination.total_pages || 1,
        has_next: response.pagination.has_next || false,
        has_prev: response.pagination.has_prev || false
      };
    } catch (error) {
      notifications.add({
        type: 'error',
        title: 'Error',
        message: error instanceof Error ? error.message : 'Error al cargar ventas pendientes',
        duration: 5000
      });
    } finally {
      loading = false;
    }
  }

  function handleSearch() {
    pagination.page = 1;
    loadVentas();
  }

  function goToPage(page: number) {
    pagination.page = page;
    loadVentas();
  }

  function openViewModal(venta: Venta) {
    viewingVenta = venta;
    showViewModal = true;
  }

  function openStatusChange(venta: Venta, action: string, newStatus: string) {
    statusChangeData = { venta, action, newStatus };
    showConfirmStatusChange = true;
  }

  async function handleStatusChange() {
    if (!statusChangeData) return;

    try {
      const { venta, action } = statusChangeData;

      if (action === 'validar') {
        await ventasAPI.validarVenta(venta.id!);
      } else if (action === 'anular') {
        await ventasAPI.anularVenta(venta.id!);
      }

      notifications.add({
        type: 'success',
        title: 'Estado actualizado',
        message: `La venta ${venta.numero_venta} ha sido ${action === 'anular' ? 'anulada' : 'validada'} exitosamente`,
        duration: 3000
      });

      showConfirmStatusChange = false;
      statusChangeData = null;
      loadVentas();
    } catch (error) {
      notifications.add({
        type: 'error',
        title: 'Error',
        message: error instanceof Error ? error.message : 'Error al cambiar estado de la venta',
        duration: 5000
      });
    }
  }

  function goBack() {
    window.location.href = '/panel/ventas';
  }

  function goHome() {
    window.location.href = '/panel/';
  }

  onMount(() => {
    loadVentas();
  });
</script>

<div>
  <!-- Header -->
  <div class="mb-6">
    <div class="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
      <div class="space-y-1">
        <h1 class="text-2xl font-bold bg-gradient-to-r from-blue-900 to-blue-700 bg-clip-text text-transparent">
          Ventas Pendientes de Validación
        </h1>
        <p class="text-slate-600 text-sm">Ventas en estado CREADO que requieren validación para continuar el proceso</p>
      </div>
      <button
        on:click={goBack}
        class="inline-flex items-center gap-2 px-4 py-2.5 border border-gray-300 text-gray-700 text-sm font-medium rounded-xl hover:bg-gray-50 transition-all duration-200"
      >
        <ArrowLeft class="h-4 w-4" />
        Volver a Ventas
      </button>
    </div>
  </div>

  <!-- Search -->
  <div class="bg-white rounded-lg border border-gray-200 p-6 shadow-sm mb-6">
    <div class="max-w-md">
      <label class="block text-sm font-medium text-gray-700 mb-2">Buscar ventas</label>
      <div class="relative">
        <div class="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
          <Search class="h-4 w-4 text-gray-400" />
        </div>
        <input
          bind:value={searchTerm}
          on:keyup={(e) => e.key === 'Enter' && handleSearch()}
          type="text"
          placeholder="Número de venta, cliente..."
          class="block w-full pl-10 pr-3 py-2.5 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500/20 focus:border-blue-500 text-sm transition-all duration-200"
        />
      </div>
    </div>
  </div>

  <!-- Content -->
  {#if loading}
    <div class="flex justify-center items-center h-64">
      <LoadingSpinner />
    </div>
  {:else}
    <!-- Ventas Table -->
    <div class="bg-white rounded-lg border border-gray-200 overflow-hidden shadow-sm">
      <div class="overflow-x-auto">
        <table class="min-w-full">
          <thead class="bg-gradient-to-r from-blue-50 to-blue-100/80 border-b border-blue-200/60">
            <tr>
              <th class="px-6 py-4 text-left text-xs font-semibold text-blue-600 uppercase tracking-wider">
                Venta
              </th>
              <th class="px-6 py-4 text-left text-xs font-semibold text-blue-600 uppercase tracking-wider hidden sm:table-cell">
                Cliente
              </th>
              <th class="px-6 py-4 text-right text-xs font-semibold text-blue-600 uppercase tracking-wider">
                Total
              </th>
              <th class="px-6 py-4 text-left text-xs font-semibold text-blue-600 uppercase tracking-wider hidden lg:table-cell">
                Fecha
              </th>
              <th class="px-6 py-4 text-center text-xs font-semibold text-blue-600 uppercase tracking-wider">
                Acciones
              </th>
            </tr>
          </thead>
          <tbody class="bg-white/50 divide-y divide-gray-200/60">
            {#each ventas as venta (venta.id)}
              <tr class="hover:bg-blue-50/50 transition-colors duration-150">
                <!-- Venta Info -->
                <td class="px-6 py-4">
                  <div class="flex items-center">
                    <div class="flex-shrink-0">
                      <div class="h-11 w-11 rounded-full bg-gradient-to-br from-blue-500 to-blue-600 flex items-center justify-center ring-2 ring-white shadow-sm">
                        <Clock class="h-5 w-5 text-white" />
                      </div>
                    </div>
                    <div class="ml-4">
                      <div class="text-sm font-semibold text-gray-900">
                        #{venta.numero_venta || venta.id}
                      </div>
                      <div class="text-xs text-gray-500">
                        ID: {venta.id}
                      </div>
                    </div>
                  </div>
                </td>

                <!-- Cliente (hidden on mobile) -->
                <td class="px-6 py-4 hidden sm:table-cell">
                  <div class="text-sm text-gray-700">
                    <User class="h-3.5 w-3.5 inline mr-2 text-gray-400" />
                    {venta.cliente_nombre || `Cliente #${venta.cliente_id}`}
                  </div>
                </td>

                <!-- Total -->
                <td class="px-6 py-4 text-right">
                  <div class="text-sm font-semibold text-gray-900">
                    {formatCurrency(venta.total)}
                  </div>
                  {#if venta.total_descuento > 0}
                    <div class="text-xs text-red-600">
                      -{formatCurrency(venta.total_descuento)} desc.
                    </div>
                  {/if}
                </td>

                <!-- Fecha (hidden on mobile) -->
                <td class="px-6 py-4 hidden lg:table-cell">
                  <div class="text-sm text-gray-500">
                    <Calendar class="h-3.5 w-3.5 inline mr-1" />
                    {venta.created_at ? formatDate(venta.created_at) : '-'}
                  </div>
                </td>

                <!-- Actions -->
                <td class="px-6 py-4 text-center">
                  <div class="flex items-center justify-center space-x-1">
                    <button
                      on:click={() => openViewModal(venta)}
                      class="p-2 text-gray-400 hover:text-blue-600 hover:bg-blue-50 rounded-lg transition-all duration-150"
                      title="Ver detalle"
                    >
                      <Eye class="h-4 w-4" />
                    </button>

                    <button
                      on:click={() => openStatusChange(venta, 'validar', 'VALIDADO')}
                      class="p-2 text-gray-400 hover:text-green-600 hover:bg-green-50 rounded-lg transition-all duration-150"
                      title="Validar venta"
                    >
                      <CheckCircle class="h-4 w-4" />
                    </button>

                    <button
                      on:click={() => openStatusChange(venta, 'anular', 'ANULADO')}
                      class="p-2 text-gray-400 hover:text-red-600 hover:bg-red-50 rounded-lg transition-all duration-150"
                      title="Anular venta"
                    >
                      <XCircle class="h-4 w-4" />
                    </button>
                  </div>
                </td>
              </tr>
            {:else}
              <tr>
                <td colspan="5" class="px-6 py-16 text-center">
                  <div class="flex flex-col items-center">
                    <div class="h-16 w-16 rounded-full bg-blue-100 flex items-center justify-center mb-4">
                      <Clock class="h-8 w-8 text-blue-400" />
                    </div>
                    <h3 class="text-sm font-semibold text-gray-900 mb-1">No hay ventas pendientes de validación</h3>
                    <p class="text-sm text-gray-500">
                      {searchTerm ? 'No se encontraron ventas con los términos de búsqueda' : 'Todas las ventas han sido validadas o están en otros estados'}
                    </p>
                  </div>
                </td>
              </tr>
            {/each}
          </tbody>
        </table>
      </div>

      <!-- Pagination -->
      {#if pagination.total_pages > 1}
        <div class="bg-white/50 backdrop-blur-sm px-6 py-4 flex items-center justify-between border-t border-gray-200/60">
          <!-- Mobile pagination -->
          <div class="flex-1 flex justify-between sm:hidden">
            <button
              on:click={() => goToPage(pagination.page - 1)}
              disabled={!pagination.has_prev}
              class="inline-flex items-center gap-2 px-4 py-2 border border-gray-300 text-sm font-medium rounded-xl text-gray-700 bg-white/80 hover:bg-white disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
            >
              <ChevronLeft class="h-4 w-4" />
              Anterior
            </button>
            <button
              on:click={() => goToPage(pagination.page + 1)}
              disabled={!pagination.has_next}
              class="inline-flex items-center gap-2 px-4 py-2 border border-gray-300 text-sm font-medium rounded-xl text-gray-700 bg-white/80 hover:bg-white disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
            >
              Siguiente
              <ChevronRight class="h-4 w-4" />
            </button>
          </div>

          <!-- Desktop pagination -->
          <div class="hidden sm:flex-1 sm:flex sm:items-center sm:justify-between">
            <div>
              <p class="text-sm text-gray-600">
                Mostrando
                <span class="font-semibold text-gray-900">{(pagination.page - 1) * pagination.limit + 1}</span>
                -
                <span class="font-semibold text-gray-900">{Math.min(pagination.page * pagination.limit, pagination.total)}</span>
                de
                <span class="font-semibold text-gray-900">{pagination.total}</span>
                ventas
              </p>
            </div>

            <nav class="flex items-center space-x-1">
              <button
                on:click={() => goToPage(pagination.page - 1)}
                disabled={!pagination.has_prev}
                class="p-2 rounded-lg border border-gray-300 bg-white/80 hover:bg-white text-gray-500 hover:text-gray-700 disabled:opacity-50 disabled:cursor-not-allowed transition-all"
              >
                <ChevronLeft class="h-4 w-4" />
              </button>

              {#each Array(Math.min(5, pagination.total_pages)).fill(0) as _, i}
                {@const page = i + Math.max(1, pagination.page - 2)}
                {#if page <= pagination.total_pages}
                  <button
                    on:click={() => goToPage(page)}
                    class="px-3 py-2 text-sm font-medium rounded-lg transition-all {page === pagination.page
                      ? 'bg-blue-600 text-white shadow-sm'
                      : 'bg-white/80 border border-gray-300 text-gray-700 hover:bg-white hover:text-gray-900'}"
                  >
                    {page}
                  </button>
                {/if}
              {/each}

              <button
                on:click={() => goToPage(pagination.page + 1)}
                disabled={!pagination.has_next}
                class="p-2 rounded-lg border border-gray-300 bg-white/80 hover:bg-white text-gray-500 hover:text-gray-700 disabled:opacity-50 disabled:cursor-not-allowed transition-all"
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

<!-- Modals -->
{#if showViewModal && viewingVenta}
  <ViewVentaModal
    venta={viewingVenta}
    on:close={() => { showViewModal = false; viewingVenta = null; }}
  />
{/if}

{#if showConfirmStatusChange && statusChangeData}
  <ConfirmStatusChangeModal
    venta={statusChangeData.venta}
    action={statusChangeData.action}
    newStatus={statusChangeData.newStatus}
    on:confirm={handleStatusChange}
    on:cancel={() => { showConfirmStatusChange = false; statusChangeData = null; }}
  />
{/if}