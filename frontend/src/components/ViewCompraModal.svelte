<script lang="ts">
  import { createEventDispatcher, onMount } from 'svelte';
  import { X, ShoppingBag, User, Calendar, Package, Download } from 'lucide-svelte';
  import { comprasAPI, type CompraCompleta } from '../lib/api/compras';
  import { notifications } from '../lib/stores/notifications';
  import LoadingSpinner from './LoadingSpinner.svelte';

  export let compra: any;

  const dispatch = createEventDispatcher();

  let compraCompleta: CompraCompleta | null = null;
  let loading = true;

  const estadoLabels = {
    CREADO: 'Creado',
    VALIDADO: 'Validado',
    AUTORIZADO: 'Autorizado',
    RECIBIDO: 'Recibido',
    CERRADO: 'Cerrado',
    ANULADO: 'Anulado'
  };

  const tipoCompraLabels = {
    CONTADO: 'Contado',
    CREDITO: 'Crédito',
    TRANSFERENCIA: 'Transferencia'
  };

  const getEstadoBadgeClass = (estado: string) => {
    switch (estado) {
      case 'CREADO': return 'bg-yellow-50 text-yellow-700 ring-yellow-600/20';
      case 'VALIDADO': return 'bg-blue-50 text-blue-700 ring-blue-600/20';
      case 'AUTORIZADO': return 'bg-green-50 text-green-700 ring-green-600/20';
      case 'RECIBIDO': return 'bg-purple-50 text-purple-700 ring-purple-600/20';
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

  async function loadCompraCompleta() {
    if (!compra?.id) {
      return;
    }

    loading = true;
    try {
      compraCompleta = await comprasAPI.getCompraCompleta(compra.id);
    } catch (error) {
      console.error('Error loading compra completa:', error);
      notifications.add({
        type: 'error',
        title: 'Error',
        message: error instanceof Error ? error.message : 'Error al cargar los detalles de la compra',
        duration: 5000
      });
      // Fallback: use the basic compra data if available
      if (compra) {
        compraCompleta = { ...compra, detalles: [] };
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
    if (!compra?.id) return;

    try {
      notifications.add({
        type: 'info',
        title: 'Generando PDF',
        message: 'Generando documento PDF...',
        duration: 2000
      });

      const pdfBlob = await comprasAPI.generateCompraPDF(compra.id);

      // Create download link
      const url = window.URL.createObjectURL(pdfBlob);
      const link = document.createElement('a');
      link.href = url;
      link.download = `compra_${compra.numero_compra || compra.id}.pdf`;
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
    loadCompraCompleta();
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
          <LoadingSpinner message="Cargando detalles de la compra..." />
        </div>
      {:else if compraCompleta}
        <!-- Header -->
        <div class="bg-white px-6 py-4 border-b border-gray-200">
          <div class="flex items-center justify-between">
            <div class="flex items-center space-x-3">
              <div class="flex-shrink-0">
                <div class="h-12 w-12 rounded-full bg-gradient-to-br from-primary-500 to-primary-600 flex items-center justify-center">
                  <ShoppingBag class="h-6 w-6 text-white" />
                </div>
              </div>
              <div>
                <h3 class="text-lg font-medium text-gray-900" id="modal-title">
                  Compra #{compraCompleta.numero_compra || compraCompleta.id}
                </h3>
                <p class="text-sm text-gray-500">
                  ID: {compraCompleta.id} • {compraCompleta.created_at ? formatDate(compraCompleta.created_at) : ''}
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
                <span class="inline-flex px-3 py-1 text-sm font-medium rounded-full ring-1 ring-inset {getEstadoBadgeClass(compraCompleta.estado || '')} mt-1">
                  {estadoLabels[compraCompleta.estado] || compraCompleta.estado || 'Sin estado'}
                </span>
              </div>

              <div>
                <label class="block text-sm font-medium text-gray-700">Tipo de Compra</label>
                <p class="mt-1 text-sm text-gray-900">{tipoCompraLabels[compraCompleta.tipo_compra] || compraCompleta.tipo_compra || 'Sin tipo'}</p>
              </div>

              <div>
                <label class="block text-sm font-medium text-gray-700">Proveedor</label>
                <div class="mt-1 flex items-center text-sm text-gray-900">
                  <User class="h-4 w-4 text-gray-400 mr-2" />
                  {compraCompleta.proveedor_nombre || `Proveedor #${compraCompleta.proveedor_id}`}
                </div>
              </div>

              <div>
                <label class="block text-sm font-medium text-gray-700">Comprador</label>
                <p class="mt-1 text-sm text-gray-900">
                  {compraCompleta.comprador_nombre || `Comprador #${compraCompleta.comprador_id}`}
                </p>
              </div>
            </div>

            <!-- Right Column -->
            <div class="space-y-4">
              <div>
                <label class="block text-sm font-medium text-gray-700">Fecha de Compra</label>
                <div class="mt-1 flex items-center text-sm text-gray-900">
                  <Calendar class="h-4 w-4 text-gray-400 mr-2" />
                  {compraCompleta.created_at ? formatDate(compraCompleta.created_at) : '-'}
                </div>
              </div>

              <div>
                <label class="block text-sm font-medium text-gray-700">Sucursal</label>
                <p class="mt-1 text-sm text-gray-900">
                  {compraCompleta.sucursal_nombre || `Sucursal #${compraCompleta.sucursal_id}`}
                </p>
              </div>

              <div>
                <label class="block text-sm font-medium text-gray-700">Caja</label>
                <p class="mt-1 text-sm text-gray-900">
                  {compraCompleta.caja_nombre || `Caja #${compraCompleta.caja_id}`}
                </p>
              </div>

              <div>
                <label class="block text-sm font-medium text-gray-700">Impuesto</label>
                <p class="mt-1 text-sm text-gray-900">{compraCompleta.porcentaje_impuesto}%</p>
              </div>
            </div>
          </div>

          <!-- Observaciones -->
          {#if compraCompleta.observaciones}
            <div class="mb-6">
              <label class="block text-sm font-medium text-gray-700 mb-2">Observaciones</label>
              <div class="bg-gray-50 rounded-lg p-3">
                <p class="text-sm text-gray-900">{compraCompleta.observaciones}</p>
              </div>
            </div>
          {/if}

          <!-- Products Table -->
          <div class="mb-6">
            <h4 class="text-lg font-medium text-gray-900 mb-4 flex items-center">
              <Package class="h-5 w-5 text-gray-400 mr-2" />
              Productos ({compraCompleta.detalles?.length || 0})
            </h4>

            {#if compraCompleta.detalles && compraCompleta.detalles.length > 0}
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
                        Costo Unit.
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
                    {#each compraCompleta.detalles as detalle}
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
                          {formatCurrency(detalle.costo_unitario)}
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
                <p class="text-sm text-gray-500">No hay productos en esta compra</p>
              </div>
            {/if}
          </div>

          <!-- Totals Summary -->
          <div class="bg-gray-50 rounded-lg p-4">
            <div class="space-y-2">
              <div class="flex justify-between text-sm">
                <span class="text-gray-600">Subtotal:</span>
                <span class="font-medium text-gray-900">{formatCurrency(compraCompleta.subtotal || 0)}</span>
              </div>
              {#if (compraCompleta.total_descuento || 0) > 0}
                <div class="flex justify-between text-sm">
                  <span class="text-gray-600">Descuentos:</span>
                  <span class="font-medium text-red-600">-{formatCurrency(compraCompleta.total_descuento || 0)}</span>
                </div>
              {/if}
              <div class="flex justify-between text-sm">
                <span class="text-gray-600">Impuestos ({compraCompleta.porcentaje_impuesto || 0}%):</span>
                <span class="font-medium text-gray-900">{formatCurrency(compraCompleta.total_impuesto || 0)}</span>
              </div>
              <div class="border-t border-gray-200 pt-2">
                <div class="flex justify-between text-lg font-semibold">
                  <span class="text-gray-900">Total:</span>
                  <span class="text-gray-900">{formatCurrency(compraCompleta.total || 0)}</span>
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
          <p class="text-sm text-gray-500">No se pudo cargar la información de la compra</p>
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
