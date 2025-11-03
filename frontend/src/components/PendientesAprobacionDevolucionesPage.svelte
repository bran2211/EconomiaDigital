<script lang="ts">
  import { onMount } from 'svelte';
  import {
    Eye,
    CheckCircle,
    XCircle,
    ChevronLeft,
    ChevronRight,
    ArrowLeft,
    Clock,
    Image as ImageIcon,
    AlertCircle
  } from 'lucide-svelte';
  import {
    devolucionesAPI,
    type Devolucion,
    type DevolucionPaginatedResponse
  } from '../lib/api/devoluciones';
  import { notifications } from '../lib/stores/notifications';
  import LoadingSpinner from './LoadingSpinner.svelte';

  let devoluciones: Devolucion[] = [];
  let pagination = {
    page: 1,
    limit: 10,
    total: 0,
    total_pages: 1,
    has_next: false,
    has_prev: false
  };

  let loading = false;
  let showRejectModal = false;
  let showConfirmApprovalModal = false;
  let processingDevolucion: Devolucion | null = null;
  let motivoRechazo = '';

  const motivoLabels = {
    PRODUCTO_DEFECTUOSO: 'Producto Defectuoso',
    TALLA_INCORRECTA: 'Talla Incorrecta',
    COLOR_INCORRECTO: 'Color Incorrecto',
    NO_ES_LO_ESPERADO: 'No es lo Esperado',
    LLEGO_DANIADO: 'Llegó Dañado',
    ENVIO_INCORRECTO: 'Envío Incorrecto',
    CAMBIO_DE_OPINION: 'Cambio de Opinión',
    DUPLICADO: 'Duplicado',
    OTRO: 'Otro'
  };

  const metodoReembolsoLabels = {
    EFECTIVO: 'Efectivo',
    CREDITO_TIENDA: 'Crédito en Tienda',
    TRANSFERENCIA_BANCARIA: 'Transferencia Bancaria',
    TARJETA_CREDITO: 'Tarjeta de Crédito',
    CAMBIO_PRODUCTO: 'Cambio de Producto'
  };

  const formatDate = (dateString?: string) => {
    if (!dateString) return '-';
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

  async function loadDevoluciones() {
    if (loading) return;

    loading = true;
    try {
      const response = await devolucionesAPI.getPendientesAprobacion({
        page: pagination.page,
        limit: pagination.limit
      });
      devoluciones = response.devoluciones || [];
      pagination = response.pagination;
    } catch (error) {
      notifications.add({
        type: 'error',
        title: 'Error',
        message:
          error instanceof Error
            ? error.message
            : 'Error al cargar devoluciones pendientes',
        duration: 5000
      });
    } finally {
      loading = false;
    }
  }

  function goToPage(page: number) {
    pagination.page = page;
    loadDevoluciones();
  }

  function openViewDevolucion(devolucion: Devolucion) {
    window.location.href = `/panel/devoluciones/${devolucion.id}`;
  }

  function openConfirmApprovalModal(devolucion: Devolucion) {
    processingDevolucion = devolucion;
    showConfirmApprovalModal = true;
  }

  async function handleAprobar() {
    if (!processingDevolucion) return;

    try {
      await devolucionesAPI.aprobarDevolucion(processingDevolucion.id!);
      notifications.add({
        type: 'success',
        title: 'Éxito',
        message:
          'Devolución aprobada y procesada exitosamente. El inventario y reembolso han sido actualizados.',
        duration: 5000
      });
      showConfirmApprovalModal = false;
      processingDevolucion = null;
      loadDevoluciones();
    } catch (error) {
      notifications.add({
        type: 'error',
        title: 'Error',
        message:
          error instanceof Error ? error.message : 'Error al aprobar la devolución',
        duration: 5000
      });
    }
  }

  function openRejectModal(devolucion: Devolucion) {
    processingDevolucion = devolucion;
    motivoRechazo = '';
    showRejectModal = true;
  }

  async function handleRechazar() {
    if (!processingDevolucion || !motivoRechazo.trim()) {
      notifications.add({
        type: 'warning',
        title: 'Advertencia',
        message: 'Debe ingresar un motivo de rechazo',
        duration: 3000
      });
      return;
    }

    try {
      await devolucionesAPI.rechazarDevolucion(processingDevolucion.id!, {
        motivo_rechazo: motivoRechazo
      });
      notifications.add({
        type: 'success',
        title: 'Éxito',
        message: 'Devolución rechazada exitosamente',
        duration: 3000
      });
      showRejectModal = false;
      processingDevolucion = null;
      motivoRechazo = '';
      loadDevoluciones();
    } catch (error) {
      notifications.add({
        type: 'error',
        title: 'Error',
        message:
          error instanceof Error ? error.message : 'Error al rechazar la devolución',
        duration: 5000
      });
    }
  }

  onMount(() => {
    loadDevoluciones();
  });
</script>

<div>
  <!-- Header -->
  <div class="mb-6">
    <div class="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
      <div class="space-y-1">
        <div class="flex items-center gap-3">
          <a
            href="/panel/devoluciones"
            class="p-2 text-slate-600 hover:bg-slate-100 rounded-lg transition-colors"
          >
            <ArrowLeft class="h-5 w-5" />
          </a>
          <div>
            <h1
              class="text-2xl font-bold bg-gradient-to-r from-green-900 to-green-700 bg-clip-text text-transparent"
            >
              Devoluciones Pendientes de Aprobación Final
            </h1>
            <p class="text-slate-600 text-sm">
              Aprueba y procesa las devoluciones autorizadas
            </p>
          </div>
        </div>
      </div>
      <div
        class="inline-flex items-center gap-2 px-4 py-2.5 bg-green-50 text-green-700 rounded-xl border border-green-200"
      >
        <Clock class="h-5 w-5" />
        <span class="font-semibold">{pagination.total}</span>
        <span class="text-sm">pendientes</span>
      </div>
    </div>
  </div>

  <!-- Info Banner -->
  <div class="mb-6 bg-amber-50 border border-amber-200 rounded-lg p-4">
    <div class="flex gap-3">
      <AlertCircle class="h-5 w-5 text-amber-600 flex-shrink-0 mt-0.5" />
      <div class="text-sm text-amber-800">
        <p class="font-medium mb-1">Importante:</p>
        <p>
          Al aprobar una devolución, el sistema procesará automáticamente el
          reembolso y actualizará el inventario. Esta acción no se puede deshacer.
        </p>
      </div>
    </div>
  </div>

  <!-- Table Card -->
  <div class="bg-white rounded-lg border border-gray-200 shadow-sm overflow-hidden">
    {#if loading}
      <div class="flex justify-center items-center p-12">
        <LoadingSpinner />
      </div>
    {:else if devoluciones.length === 0}
      <div class="text-center py-12 px-4">
        <CheckCircle class="mx-auto h-12 w-12 text-green-400 mb-4" />
        <h3 class="text-sm font-medium text-slate-900 mb-2">¡Todo al día!</h3>
        <p class="text-sm text-slate-500">
          No hay devoluciones pendientes de aprobación
        </p>
      </div>
    {:else}
      <div class="overflow-x-auto">
        <table class="min-w-full divide-y divide-slate-200">
          <thead class="bg-slate-50">
            <tr>
              <th
                class="px-6 py-3 text-left text-xs font-medium text-slate-700 uppercase tracking-wider"
                >Número</th
              >
              <th
                class="px-6 py-3 text-left text-xs font-medium text-slate-700 uppercase tracking-wider"
                >Venta</th
              >
              <th
                class="px-6 py-3 text-left text-xs font-medium text-slate-700 uppercase tracking-wider"
                >Cliente</th
              >
              <th
                class="px-6 py-3 text-left text-xs font-medium text-slate-700 uppercase tracking-wider"
                >Autorizado Por</th
              >
              <th
                class="px-6 py-3 text-left text-xs font-medium text-slate-700 uppercase tracking-wider"
                >Motivo</th
              >
              <th
                class="px-6 py-3 text-left text-xs font-medium text-slate-700 uppercase tracking-wider"
                >Método Reembolso</th
              >
              <th
                class="px-6 py-3 text-right text-xs font-medium text-slate-700 uppercase tracking-wider"
                >Total</th
              >
              <th
                class="px-6 py-3 text-center text-xs font-medium text-slate-700 uppercase tracking-wider"
                >Evidencias</th
              >
              <th
                class="px-6 py-3 text-right text-xs font-medium text-slate-700 uppercase tracking-wider"
                >Acciones</th
              >
            </tr>
          </thead>
          <tbody class="bg-white divide-y divide-slate-200">
            {#each devoluciones as devolucion}
              <tr class="hover:bg-slate-50 transition-colors">
                <td class="px-6 py-4 whitespace-nowrap">
                  <div class="text-sm font-medium text-slate-900">
                    {devolucion.numero_devolucion || '-'}
                  </div>
                </td>
                <td class="px-6 py-4 whitespace-nowrap">
                  <div class="text-sm text-slate-900">
                    {devolucion.venta_numero || '-'}
                  </div>
                </td>
                <td class="px-6 py-4 whitespace-nowrap">
                  <div class="text-sm text-slate-900">
                    {devolucion.cliente_nombre || '-'}
                  </div>
                </td>
                <td class="px-6 py-4 whitespace-nowrap">
                  <div class="text-xs text-slate-600">
                    {devolucion.usuario_autoriza_nombre || '-'}
                  </div>
                  <div class="text-xs text-slate-400">
                    {formatDate(devolucion.fecha_autorizacion)}
                  </div>
                </td>
                <td class="px-6 py-4 whitespace-nowrap">
                  <div class="text-xs text-slate-600">
                    {motivoLabels[devolucion.motivo_devolucion] || devolucion.motivo_devolucion}
                  </div>
                </td>
                <td class="px-6 py-4 whitespace-nowrap">
                  <div class="text-xs text-slate-600">
                    {metodoReembolsoLabels[devolucion.metodo_reembolso] ||
                      devolucion.metodo_reembolso}
                  </div>
                </td>
                <td class="px-6 py-4 whitespace-nowrap text-right">
                  <div class="text-sm font-semibold text-slate-900">
                    {formatCurrency(devolucion.total)}
                  </div>
                </td>
                <td class="px-6 py-4 whitespace-nowrap text-center">
                  {#if devolucion.evidencias_urls && devolucion.evidencias_urls.length > 0}
                    <div class="inline-flex items-center gap-1 text-blue-600 text-xs">
                      <ImageIcon class="h-3 w-3" />
                      <span>{devolucion.evidencias_urls.length}</span>
                    </div>
                  {:else}
                    <span class="text-slate-400 text-xs">-</span>
                  {/if}
                </td>
                <td class="px-6 py-4 whitespace-nowrap text-right">
                  <div class="flex items-center justify-end gap-2">
                    <!-- View Button -->
                    <button
                      on:click={() => openViewDevolucion(devolucion)}
                      class="p-2 text-slate-600 hover:bg-slate-50 rounded-lg transition-colors"
                      title="Ver detalles"
                    >
                      <Eye class="h-4 w-4" />
                    </button>

                    <!-- Approve Button -->
                    <button
                      on:click={() => openConfirmApprovalModal(devolucion)}
                      class="px-3 py-1.5 text-sm font-medium text-white bg-green-600 hover:bg-green-700 rounded-lg transition-colors"
                      title="Aprobar y Procesar"
                    >
                      <div class="flex items-center gap-1.5">
                        <CheckCircle class="h-4 w-4" />
                        <span>Aprobar</span>
                      </div>
                    </button>

                    <!-- Reject Button -->
                    <button
                      on:click={() => openRejectModal(devolucion)}
                      class="px-3 py-1.5 text-sm font-medium text-white bg-red-600 hover:bg-red-700 rounded-lg transition-colors"
                      title="Rechazar"
                    >
                      <div class="flex items-center gap-1.5">
                        <XCircle class="h-4 w-4" />
                        <span>Rechazar</span>
                      </div>
                    </button>
                  </div>
                </td>
              </tr>
            {/each}
          </tbody>
        </table>
      </div>

      <!-- Pagination -->
      {#if pagination.total_pages > 1}
        <div
          class="px-6 py-4 bg-slate-50 border-t border-slate-200 flex items-center justify-between"
        >
          <div class="text-sm text-slate-700">
            Mostrando <span class="font-medium"
              >{(pagination.page - 1) * pagination.limit + 1}</span
            >
            a
            <span class="font-medium"
              >{Math.min(pagination.page * pagination.limit, pagination.total)}</span
            >
            de <span class="font-medium">{pagination.total}</span> resultados
          </div>
          <div class="flex gap-2">
            <button
              on:click={() => goToPage(pagination.page - 1)}
              disabled={!pagination.has_prev}
              class="px-3 py-2 border border-slate-200 rounded-lg text-sm font-medium text-slate-700 hover:bg-white disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
            >
              <ChevronLeft class="h-4 w-4" />
            </button>
            <button
              on:click={() => goToPage(pagination.page + 1)}
              disabled={!pagination.has_next}
              class="px-3 py-2 border border-slate-200 rounded-lg text-sm font-medium text-slate-700 hover:bg-white disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
            >
              <ChevronRight class="h-4 w-4" />
            </button>
          </div>
        </div>
      {/if}
    {/if}
  </div>
</div>

<!-- Confirm Approval Modal -->
{#if showConfirmApprovalModal}
  <div
    class="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4"
    on:click={() => (showConfirmApprovalModal = false)}
    on:keydown={(e) => e.key === 'Escape' && (showConfirmApprovalModal = false)}
  >
    <div
      class="bg-white rounded-xl shadow-2xl max-w-md w-full p-6"
      on:click|stopPropagation
    >
      <div class="flex items-center gap-3 mb-4">
        <div class="p-2 bg-green-100 rounded-lg">
          <CheckCircle class="h-6 w-6 text-green-600" />
        </div>
        <h3 class="text-lg font-semibold text-slate-900">
          Confirmar Aprobación
        </h3>
      </div>

      <div class="mb-6 space-y-3">
        <p class="text-sm text-slate-600">
          ¿Está seguro de aprobar la devolución <strong
            >{processingDevolucion?.numero_devolucion}</strong
          >?
        </p>

        <div class="bg-amber-50 border border-amber-200 rounded-lg p-3">
          <p class="text-sm text-amber-800 font-medium mb-2">
            Esta acción realizará automáticamente:
          </p>
          <ul class="text-sm text-amber-700 space-y-1 list-disc list-inside">
            <li>Actualización del inventario</li>
            <li>
              Procesamiento del reembolso por {formatCurrency(
                processingDevolucion?.total || 0
              )}
            </li>
            <li>
              Método: {metodoReembolsoLabels[
                processingDevolucion?.metodo_reembolso || 'EFECTIVO'
              ]}
            </li>
          </ul>
        </div>

        <p class="text-xs text-slate-500 italic">
          Esta operación no se puede deshacer.
        </p>
      </div>

      <div class="flex gap-3 justify-end">
        <button
          on:click={() => (showConfirmApprovalModal = false)}
          class="px-4 py-2 border border-slate-200 rounded-lg text-sm font-medium text-slate-700 hover:bg-slate-50 transition-colors"
        >
          Cancelar
        </button>
        <button
          on:click={handleAprobar}
          class="px-4 py-2 bg-green-600 text-white rounded-lg text-sm font-medium hover:bg-green-700 transition-colors"
        >
          Confirmar Aprobación
        </button>
      </div>
    </div>
  </div>
{/if}

<!-- Reject Modal -->
{#if showRejectModal}
  <div
    class="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4"
    on:click={() => (showRejectModal = false)}
    on:keydown={(e) => e.key === 'Escape' && (showRejectModal = false)}
  >
    <div
      class="bg-white rounded-xl shadow-2xl max-w-md w-full p-6"
      on:click|stopPropagation
    >
      <div class="flex items-center gap-3 mb-4">
        <div class="p-2 bg-red-100 rounded-lg">
          <XCircle class="h-6 w-6 text-red-600" />
        </div>
        <h3 class="text-lg font-semibold text-slate-900">Rechazar Devolución</h3>
      </div>

      <p class="text-sm text-slate-600 mb-4">
        Ingrese el motivo por el cual rechaza la devolución <strong
          >{processingDevolucion?.numero_devolucion}</strong
        >
      </p>

      <div class="mb-6">
        <label class="block text-sm font-medium text-slate-700 mb-2"
          >Motivo de Rechazo</label
        >
        <textarea
          bind:value={motivoRechazo}
          rows="4"
          class="block w-full px-3 py-2 border border-slate-200 rounded-lg focus:ring-2 focus:ring-red-500/20 focus:border-red-500 text-sm"
          placeholder="Describa el motivo del rechazo..."
        ></textarea>
      </div>

      <div class="flex gap-3 justify-end">
        <button
          on:click={() => (showRejectModal = false)}
          class="px-4 py-2 border border-slate-200 rounded-lg text-sm font-medium text-slate-700 hover:bg-slate-50 transition-colors"
        >
          Cancelar
        </button>
        <button
          on:click={handleRechazar}
          class="px-4 py-2 bg-red-600 text-white rounded-lg text-sm font-medium hover:bg-red-700 transition-colors"
        >
          Confirmar Rechazo
        </button>
      </div>
    </div>
  </div>
{/if}
