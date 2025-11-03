<script lang="ts">
  import { createEventDispatcher, onMount } from 'svelte';
  import { X, Receipt, User, Calendar, Package, Download } from 'lucide-svelte';
  import { ventasAPI, type VentaCompleta } from '../lib/api/ventas';
  import { notifications } from '../lib/stores/notifications';
  import LoadingSpinner from './LoadingSpinner.svelte';

  export let venta: any;

  const dispatch = createEventDispatcher();

  let ventaCompleta: VentaCompleta | null = null;
  let loading = true;

  const estadoLabels = {
    CREADO: 'Creado',
    VALIDADO: 'Validado',
    AUTORIZADO: 'Autorizado',
    EN_CAMINO: 'En Camino',
    ENTREGADO: 'Entregado',
    CERRADO: 'Cerrado',
    ANULADO: 'Anulado'
  };

  const tipoVentaLabels = {
    CONTADO: 'Contado',
    CREDITO: 'Crédito',
    TRANSFERENCIA: 'Transferencia'
  };

  const getEstadoBadgeClass = (estado: string) => {
    switch (estado) {
      case 'CREADO': return 'bg-yellow-50 text-yellow-700 ring-yellow-600/20';
      case 'VALIDADO': return 'bg-blue-50 text-blue-700 ring-blue-600/20';
      case 'AUTORIZADO': return 'bg-green-50 text-green-700 ring-green-600/20';
      case 'EN_CAMINO': return 'bg-orange-50 text-orange-700 ring-orange-600/20';
      case 'ENTREGADO': return 'bg-purple-50 text-purple-700 ring-purple-600/20';
      case 'CERRADO': return 'bg-gray-50 text-gray-700 ring-gray-600/20';
      case 'ANULADO': return 'bg-red-50 text-red-700 ring-red-600/20';
      default: return 'bg-slate-50 text-slate-700 ring-slate-600/20';
    }
  };

  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleDateString('es-ES', {
      year: 'numeric',
      month: 'long',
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

  async function loadVentaCompleta() {
    if (!venta?.id) {
      console.log('No venta ID provided:', venta);
      return;
    }

    loading = true;
    try {
      ventaCompleta = await ventasAPI.getVentaCompleta(venta.id);
    } catch (error) {
      console.error('Error loading venta completa:', error);
      notifications.add({
        type: 'error',
        title: 'Error',
        message: error instanceof Error ? error.message : 'Error al cargar los detalles de la venta',
        duration: 5000
      });
      // Fallback: use the basic venta data if available
      if (venta) {
        ventaCompleta = { ...venta, detalles: [] };
      }
    } finally {
      loading = false;
    }
  }

  function close() {
    dispatch('close');
  }

  function handleKeydown(event: KeyboardEvent) {
    if (event.key === 'Escape') {
      close();
    }
  }


  async function handleExport() {
    if (!venta?.id) return;

    try {
      notifications.add({
        type: 'info',
        title: 'Generando PDF',
        message: 'Generando documento PDF...',
        duration: 2000
      });

      const pdfBlob = await ventasAPI.generateVentaPDF(venta.id);

      // Create download link
      const url = window.URL.createObjectURL(pdfBlob);
      const link = document.createElement('a');
      link.href = url;
      link.download = `venta_${venta.numero_venta || venta.id}.pdf`;
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      window.URL.revokeObjectURL(url);

      notifications.add({
        type: 'success',
        title: 'PDF generado',
        message: 'El PDF se ha descargado correctamente',
        duration: 3000
      });
    } catch (error) {
      console.error('Error generating PDF:', error);
      notifications.add({
        type: 'error',
        title: 'Error',
        message: error instanceof Error ? error.message : 'Error al generar el PDF',
        duration: 5000
      });
    }
  }

  onMount(() => {
    loadVentaCompleta();
  });
</script>

<svelte:window on:keydown={handleKeydown} />

<!-- Modal Overlay -->
<div class="fixed inset-0 z-50 overflow-y-auto" aria-labelledby="modal-title" role="dialog" aria-modal="true">
  <div class="flex items-end justify-center min-h-screen pt-4 px-4 pb-20 text-center sm:block sm:p-0">
    <!-- Background overlay -->
    <div class="fixed inset-0 bg-gray-500 bg-opacity-75 transition-opacity" on:click={close}></div>

    <!-- Modal Panel -->
    <div class="inline-block align-bottom bg-white rounded-lg text-left overflow-hidden shadow-xl transform transition-all sm:my-8 sm:align-middle sm:max-w-4xl sm:w-full">
      {#if loading}
        <div class="px-6 py-8">
          <LoadingSpinner message="Cargando detalles de la venta..." />
        </div>
      {:else if ventaCompleta}
        <!-- Header -->
        <div class="bg-white px-6 py-4 border-b border-gray-200">
          <div class="flex items-center justify-between">
            <div class="flex items-center space-x-3">
              <div class="flex-shrink-0">
                <div class="h-12 w-12 rounded-full bg-gradient-to-br from-primary-500 to-primary-600 flex items-center justify-center">
                  <Receipt class="h-6 w-6 text-white" />
                </div>
              </div>
              <div>
                <h3 class="text-lg font-medium text-gray-900" id="modal-title">
                  Venta #{ventaCompleta.numero_venta || ventaCompleta.id}
                </h3>
                <p class="text-sm text-gray-500">
                  ID: {ventaCompleta.id} • {ventaCompleta.created_at ? formatDate(ventaCompleta.created_at) : ''}
                </p>
              </div>
            </div>
            <div class="flex items-center space-x-2">
              <button
                on:click={handleExport}
                class="inline-flex items-center gap-2 px-3 py-2 bg-primary-600 text-white text-sm font-medium rounded-md hover:bg-primary-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-primary-500"
              >
                <Download class="h-4 w-4" />
                Descargar PDF
              </button>
              <button
                on:click={close}
                class="rounded-md text-gray-400 hover:text-gray-500 focus:outline-none focus:ring-2 focus:ring-primary-500"
              >
                <X class="h-6 w-6" />
              </button>
            </div>
          </div>
        </div>

        <!-- Content -->
        <div class="px-6 py-6 max-h-96 overflow-y-auto">
          <!-- Basic Info Grid -->
          <div class="grid grid-cols-1 md:grid-cols-2 gap-6 mb-6">
            <!-- Left Column -->
            <div class="space-y-4">
              <div>
                <label class="block text-sm font-medium text-gray-700">Estado</label>
                <span class="inline-flex px-3 py-1 text-sm font-medium rounded-full ring-1 ring-inset {getEstadoBadgeClass(ventaCompleta.estado || '')} mt-1">
                  {estadoLabels[ventaCompleta.estado] || ventaCompleta.estado || 'Sin estado'}
                </span>
              </div>

              <div>
                <label class="block text-sm font-medium text-gray-700">Tipo de Venta</label>
                <p class="mt-1 text-sm text-gray-900">{tipoVentaLabels[ventaCompleta.tipo_venta] || ventaCompleta.tipo_venta || 'Sin tipo'}</p>
              </div>

              <div>
                <label class="block text-sm font-medium text-gray-700">Cliente</label>
                <div class="mt-1 flex items-center text-sm text-gray-900">
                  <User class="h-4 w-4 text-gray-400 mr-2" />
                  {ventaCompleta.cliente_nombre || `Cliente #${ventaCompleta.cliente_id}`}
                </div>
              </div>

              <div>
                <label class="block text-sm font-medium text-gray-700">Vendedor</label>
                <p class="mt-1 text-sm text-gray-900">
                  {ventaCompleta.vendedor_nombre || `Vendedor #${ventaCompleta.vendedor_id}`}
                </p>
              </div>
            </div>

            <!-- Right Column -->
            <div class="space-y-4">
              <div>
                <label class="block text-sm font-medium text-gray-700">Fecha de Venta</label>
                <div class="mt-1 flex items-center text-sm text-gray-900">
                  <Calendar class="h-4 w-4 text-gray-400 mr-2" />
                  {ventaCompleta.created_at ? formatDate(ventaCompleta.created_at) : '-'}
                </div>
              </div>

              <div>
                <label class="block text-sm font-medium text-gray-700">Sucursal</label>
                <p class="mt-1 text-sm text-gray-900">
                  {ventaCompleta.sucursal_nombre || `Sucursal #${ventaCompleta.sucursal_id}`}
                </p>
              </div>

              <div>
                <label class="block text-sm font-medium text-gray-700">Caja</label>
                <p class="mt-1 text-sm text-gray-900">
                  {ventaCompleta.caja_nombre || `Caja #${ventaCompleta.caja_id}`}
                </p>
              </div>

              <div>
                <label class="block text-sm font-medium text-gray-700">Impuesto</label>
                <p class="mt-1 text-sm text-gray-900">{ventaCompleta.porcentaje_impuesto}%</p>
              </div>
            </div>
          </div>

          <!-- Observaciones -->
          {#if ventaCompleta.observaciones}
            <div class="mb-6">
              <label class="block text-sm font-medium text-gray-700 mb-2">Observaciones</label>
              <div class="bg-gray-50 rounded-lg p-3">
                <p class="text-sm text-gray-900">{ventaCompleta.observaciones}</p>
              </div>
            </div>
          {/if}

          <!-- Products Table -->
          <div class="mb-6">
            <h4 class="text-lg font-medium text-gray-900 mb-4 flex items-center">
              <Package class="h-5 w-5 text-gray-400 mr-2" />
              Productos ({ventaCompleta.detalles?.length || 0})
            </h4>

            {#if ventaCompleta.detalles && ventaCompleta.detalles.length > 0}
              <div class="overflow-x-auto">
                <table class="min-w-full divide-y divide-gray-200">
                  <thead class="bg-gray-50">
                    <tr>
                      <th class="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                        Producto
                      </th>
                      <th class="px-4 py-3 text-right text-xs font-medium text-gray-500 uppercase tracking-wider">
                        Cantidad
                      </th>
                      <th class="px-4 py-3 text-right text-xs font-medium text-gray-500 uppercase tracking-wider">
                        Precio Unit.
                      </th>
                      <th class="px-4 py-3 text-right text-xs font-medium text-gray-500 uppercase tracking-wider">
                        Descuento
                      </th>
                      <th class="px-4 py-3 text-right text-xs font-medium text-gray-500 uppercase tracking-wider">
                        Subtotal
                      </th>
                    </tr>
                  </thead>
                  <tbody class="bg-white divide-y divide-gray-200">
                    {#each ventaCompleta.detalles as detalle}
                      <tr>
                        <td class="px-4 py-3">
                          <div>
                            <p class="text-sm font-medium text-gray-900">
                              {detalle.descripcion_producto}
                            </p>
                            <p class="text-xs text-gray-500">ID: {detalle.producto_id}</p>
                          </div>
                        </td>
                        <td class="px-4 py-3 text-right text-sm text-gray-900">
                          {detalle.cantidad}
                        </td>
                        <td class="px-4 py-3 text-right text-sm text-gray-900">
                          {formatCurrency(detalle.precio_unitario)}
                        </td>
                        <td class="px-4 py-3 text-right text-sm text-gray-900">
                          {detalle.porcentaje_descuento}%
                          {#if detalle.valor_descuento > 0}
                            <br><span class="text-xs text-red-600">-{formatCurrency(detalle.valor_descuento)}</span>
                          {/if}
                        </td>
                        <td class="px-4 py-3 text-right text-sm font-medium text-gray-900">
                          {formatCurrency(detalle.subtotal_item)}
                        </td>
                      </tr>
                    {/each}
                  </tbody>
                </table>
              </div>
            {:else}
              <div class="bg-gray-50 rounded-lg p-6 text-center">
                <Package class="h-12 w-12 text-gray-400 mx-auto mb-2" />
                <p class="text-sm text-gray-500">No hay productos en esta venta</p>
              </div>
            {/if}
          </div>

          <!-- Totals Summary -->
          <div class="bg-gray-50 rounded-lg p-4">
            <div class="space-y-2">
              <div class="flex justify-between text-sm">
                <span class="text-gray-600">Subtotal:</span>
                <span class="font-medium text-gray-900">{formatCurrency(ventaCompleta.subtotal || 0)}</span>
              </div>
              {#if (ventaCompleta.total_descuento || 0) > 0}
                <div class="flex justify-between text-sm">
                  <span class="text-gray-600">Descuentos:</span>
                  <span class="font-medium text-red-600">-{formatCurrency(ventaCompleta.total_descuento || 0)}</span>
                </div>
              {/if}
              <div class="flex justify-between text-sm">
                <span class="text-gray-600">Impuestos ({ventaCompleta.porcentaje_impuesto || 0}%):</span>
                <span class="font-medium text-gray-900">{formatCurrency(ventaCompleta.total_impuesto || 0)}</span>
              </div>
              <div class="border-t border-gray-200 pt-2">
                <div class="flex justify-between text-lg font-semibold">
                  <span class="text-gray-900">Total:</span>
                  <span class="text-gray-900">{formatCurrency(ventaCompleta.total || 0)}</span>
                </div>
              </div>
            </div>
          </div>
        </div>

        <!-- Footer -->
        <div class="bg-gray-50 px-6 py-3 flex justify-end">
          <button
            on:click={close}
            class="inline-flex items-center px-4 py-2 border border-gray-300 shadow-sm text-sm font-medium rounded-md text-gray-700 bg-white hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-primary-500"
          >
            Cerrar
          </button>
        </div>
      {:else}
        <div class="px-6 py-8 text-center">
          <p class="text-sm text-gray-500">No se pudo cargar la información de la venta</p>
          <button
            on:click={close}
            class="mt-4 inline-flex items-center px-4 py-2 border border-gray-300 shadow-sm text-sm font-medium rounded-md text-gray-700 bg-white hover:bg-gray-50"
          >
            Cerrar
          </button>
        </div>
      {/if}
    </div>
  </div>
</div>