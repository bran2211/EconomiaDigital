<script lang="ts">
  import { onMount } from 'svelte';
  import { ArrowLeft, Package, User, Calendar, FileText, AlertCircle } from 'lucide-svelte';
  import { devolucionesAPI, type Devolucion } from '../lib/api/devoluciones';
  import { notifications } from '../lib/stores/notifications';
  import LoadingSpinner from './LoadingSpinner.svelte';

  let devolucionId: number;
  let devolucion: Devolucion | null = null;
  let loading = true;
  let error = '';

  onMount(async () => {
    // Obtener ID de la URL
    const pathParts = window.location.pathname.split('/');
    devolucionId = parseInt(pathParts[pathParts.length - 1]);

    if (isNaN(devolucionId)) {
      error = 'ID de devolución inválido';
      loading = false;
      return;
    }

    await loadDevolucion();
  });

  async function loadDevolucion() {
    loading = true;
    error = '';

    try {
      devolucion = await devolucionesAPI.getDevolucion(devolucionId);
    } catch (err) {
      error = err instanceof Error ? err.message : 'Error al cargar la devolución';
      notifications.add({
        type: 'error',
        title: 'Error',
        message: error,
        duration: 5000
      });
    } finally {
      loading = false;
    }
  }

  function goBack() {
    window.location.href = '/panel/devoluciones';
  }

  const formatCurrency = (amount: number) => {
    return new Intl.NumberFormat('es-GT', {
      style: 'currency',
      currency: 'GTQ'
    }).format(amount);
  };

  const formatDate = (dateString?: string) => {
    if (!dateString) return '-';
    return new Date(dateString).toLocaleDateString('es-ES', {
      year: 'numeric',
      month: 'long',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    });
  };
</script>

<div class="min-h-screen bg-slate-50 py-8 px-4">
  <div class="max-w-6xl mx-auto">
    <!-- Header -->
    <div class="mb-6">
      <button
        on:click={goBack}
        class="inline-flex items-center gap-2 text-sm text-slate-600 hover:text-slate-900 transition-colors mb-4"
      >
        <ArrowLeft class="h-4 w-4" />
        Volver a Devoluciones
      </button>
      <h1 class="text-3xl font-bold text-slate-900">Detalle de Devolución</h1>
    </div>

    {#if loading}
      <div class="flex items-center justify-center py-12">
        <LoadingSpinner />
      </div>
    {:else if error}
      <div class="bg-red-50 border border-red-200 rounded-lg p-6">
        <div class="flex items-center gap-3">
          <AlertCircle class="h-6 w-6 text-red-600" />
          <div>
            <h3 class="font-semibold text-red-900">Error</h3>
            <p class="text-sm text-red-700">{error}</p>
          </div>
        </div>
      </div>
    {:else if devolucion}
      <!-- Información General -->
      <div class="bg-white rounded-lg border border-gray-200 p-6 shadow-sm mb-6">
        <h2 class="text-lg font-semibold text-slate-900 mb-4">Información General</h2>
        <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          <div>
            <div class="text-xs text-slate-500 mb-1">Número de Devolución</div>
            <div class="font-medium text-slate-900">{devolucion.numero_devolucion || 'N/A'}</div>
          </div>
          <div>
            <div class="text-xs text-slate-500 mb-1">Número de Venta</div>
            <div class="font-medium text-slate-900">{devolucion.venta_numero || 'N/A'}</div>
          </div>
          <div>
            <div class="text-xs text-slate-500 mb-1">Cliente</div>
            <div class="font-medium text-slate-900">{devolucion.cliente_nombre || 'N/A'}</div>
          </div>
          <div>
            <div class="text-xs text-slate-500 mb-1">Estado</div>
            <div class="font-medium text-slate-900">{devolucion.estado}</div>
          </div>
          <div>
            <div class="text-xs text-slate-500 mb-1">Motivo</div>
            <div class="font-medium text-slate-900">{devolucion.motivo_devolucion}</div>
          </div>
          <div>
            <div class="text-xs text-slate-500 mb-1">Método de Reembolso</div>
            <div class="font-medium text-slate-900">{devolucion.metodo_reembolso}</div>
          </div>
          <div>
            <div class="text-xs text-slate-500 mb-1">Fecha</div>
            <div class="font-medium text-slate-900">{formatDate(devolucion.fecha_devolucion)}</div>
          </div>
          <div>
            <div class="text-xs text-slate-500 mb-1">Total</div>
            <div class="font-semibold text-lg text-green-600">{formatCurrency(devolucion.total)}</div>
          </div>
        </div>
      </div>

      <!-- Detalles de Productos -->
      {#if devolucion.detalles && devolucion.detalles.length > 0}
        <div class="bg-white rounded-lg border border-gray-200 p-6 shadow-sm">
          <h2 class="text-lg font-semibold text-slate-900 mb-4">Productos Devueltos</h2>
          <div class="space-y-3">
            {#each devolucion.detalles as detalle}
              <div class="border border-slate-200 rounded-lg p-4">
                <div class="flex justify-between items-start">
                  <div>
                    <div class="font-medium text-slate-900">{detalle.producto_nombre || `Producto #${detalle.producto_id}`}</div>
                    <div class="text-sm text-slate-600 mt-1">
                      Cantidad: {detalle.cantidad} | Precio: {formatCurrency(detalle.precio_unitario)}
                    </div>
                    <div class="text-sm text-slate-600">
                      Estado: {detalle.estado_producto}
                    </div>
                    {#if detalle.monto_reembolso_ajustado !== undefined && detalle.monto_reembolso_ajustado !== null}
                      <div class="text-xs text-green-600 mt-1">
                        Reembolso ajustado: {formatCurrency(detalle.monto_reembolso_ajustado)}
                      </div>
                    {/if}
                  </div>
                  <div class="text-right">
                    <div class="font-semibold text-slate-900">
                      {formatCurrency(detalle.monto_reembolso_ajustado ?? detalle.subtotal)}
                    </div>
                  </div>
                </div>
              </div>
            {/each}
          </div>
        </div>
      {/if}
    {/if}
  </div>
</div>
