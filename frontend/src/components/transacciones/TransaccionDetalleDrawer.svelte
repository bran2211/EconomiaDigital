<script lang="ts">
  import { createEventDispatcher, onMount } from 'svelte';
  import {
    X, CheckCircle, XCircle, Clock, Wallet, Building2, Users, Package,
    Calendar, FileText, ExternalLink, Edit, Trash2, RotateCcw, AlertTriangle,
    Hash, CreditCard, Globe, Receipt, MessageSquare
  } from 'lucide-svelte';
  import { formatPrecio } from '../../lib/utils/currency';
  import {
    type Transaccion,
    transaccionesAPI,
    getEstadoBadgeColor,
    getTipoBadgeColor,
    canEdit,
    canConfirm,
    canCancel,
    canDelete,
    canRestore,
    formatTransaccionNumber
  } from '../../lib/api/transacciones';
  import { notifications } from '../../lib/stores/notifications';
  import LoadingSpinner from '../LoadingSpinner.svelte';

  export let show: boolean = false;
  export let transaccionId: number | null = null;

  let loading: boolean = false;
  let transaccion: Transaccion | null = null;

  const dispatch = createEventDispatcher<{
    close: void;
    edit: { id: number };
    delete: { id: number };
    restore: { id: number };
    confirm: { id: number };
    cancel: { id: number };
  }>();

  let drawer: HTMLElement;

  // Cargar datos cuando cambia el transaccionId
  $: if (transaccionId && show) {
    loadTransaccion();
  }

  async function loadTransaccion() {
    if (!transaccionId) return;

    loading = true;
    try {
      transaccion = await transaccionesAPI.getById(transaccionId);
    } catch (error) {
      notifications.add({
        type: 'error',
        title: 'Error',
        message: error instanceof Error ? error.message : 'Error al cargar la transacción',
        duration: 5000
      });
      handleClose();
    } finally {
      loading = false;
    }
  }

  $: if (drawer && show) {
    drawer.focus();
    document.body.style.overflow = 'hidden';
  } else if (drawer && !show) {
    document.body.style.overflow = '';
    transaccion = null; // Limpiar datos al cerrar
  }

  function handleClose() {
    dispatch('close');
  }

  function handleKeydown(event: KeyboardEvent) {
    if (event.key === 'Escape') {
      handleClose();
    }
  }

  function handleBackdropClick(event: MouseEvent) {
    if (event.target === event.currentTarget) {
      handleClose();
    }
  }

  function formatDate(dateStr: string): string {
    return new Date(dateStr).toLocaleString('es-GT', {
      year: 'numeric',
      month: 'long',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    });
  }

  function formatJSON(obj: any): string {
    if (!obj) return '';
    try {
      return JSON.stringify(obj, null, 2);
    } catch {
      return String(obj);
    }
  }

  function getImpactoDescription(transaccion: Transaccion): string[] {
    const impactos: string[] = [];

    if (transaccion.caja_origen_id && transaccion.caja_destino_id) {
      impactos.push(`Transferencia: Caja ${transaccion.caja_origen_id} → Caja ${transaccion.caja_destino_id}`);
    } else if (transaccion.caja_origen_id) {
      const movimiento = ['ingreso', 'venta'].includes(transaccion.tipo) ? 'Ingreso a' : 'Egreso de';
      impactos.push(`${movimiento} Caja ${transaccion.caja_origen_id}`);
    }

    const productosAfectados = transaccion.detalles?.filter(d => d.producto_id && d.movimiento_inventario !== 'ninguno').length || 0;
    if (productosAfectados > 0) {
      impactos.push(`Inventario: ${productosAfectados} producto(s) afectado(s)`);
    }

    return impactos;
  }

  $: actions = transaccion ? {
    canEdit: canEdit(transaccion),
    canConfirm: canConfirm(transaccion),
    canCancel: canCancel(transaccion),
    canDelete: canDelete(transaccion),
    canRestore: canRestore(transaccion)
  } : null;
</script>

<!-- Backdrop and Drawer -->
{#if show}
  <div
    class="fixed inset-0 z-50 overflow-hidden"
    on:click={handleBackdropClick}
    on:keydown={handleKeydown}
    role="dialog"
    aria-modal="true"
    aria-labelledby="drawer-title"
  >
    <!-- Backdrop -->
    <div class="absolute inset-0 bg-gray-500 bg-opacity-75 transition-opacity"></div>

    <!-- Drawer -->
    <div
      bind:this={drawer}
      class="absolute right-0 top-0 h-full w-full max-w-2xl bg-white shadow-xl transform transition-transform duration-300 ease-in-out focus:outline-none"
      tabindex="-1"
    >
      <div class="flex h-full flex-col">
        <!-- Header -->
        <div class="bg-white px-6 py-4 shadow-sm border-b border-gray-200">
          <div class="flex items-center justify-between">
            <div class="flex items-center gap-3">
              <h2 id="drawer-title" class="text-lg font-semibold text-gray-900">
                {#if loading}
                  Cargando transacción...
                {:else if transaccion}
                  {formatTransaccionNumber(transaccion.numero_transaccion)}
                {:else}
                  Detalles de Transacción
                {/if}
              </h2>
              {#if transaccion}
                <span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium {getEstadoBadgeColor(transaccion.estado)}">
                  {#if transaccion.estado === 'registrado'}
                    <Clock class="h-3 w-3 mr-1" />
                  {:else if transaccion.estado === 'confirmado'}
                    <CheckCircle class="h-3 w-3 mr-1" />
                  {:else if transaccion.estado === 'anulado'}
                    <XCircle class="h-3 w-3 mr-1" />
                  {/if}
                  {transaccion.estado}
                </span>
              {/if}
            </div>
            <button
              type="button"
              on:click={handleClose}
              class="rounded-md text-gray-400 hover:text-gray-600 focus:outline-none focus:ring-2 focus:ring-blue-500"
            >
              <X class="h-6 w-6" />
            </button>
          </div>

          <!-- Action Buttons -->
          {#if actions && transaccion}
            <div class="mt-4 flex gap-2">
              {#if actions.canEdit}
                <button
                  type="button"
                  on:click={() => dispatch('edit', { id: transaccion.id })}
                  class="inline-flex items-center px-3 py-2 border border-gray-300 shadow-sm text-sm leading-4 font-medium rounded-md text-gray-700 bg-white hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500"
                >
                  <Edit class="h-4 w-4 mr-2" />
                  Editar
                </button>
              {/if}

              {#if actions.canConfirm}
                <button
                  type="button"
                  on:click={() => dispatch('confirm', { id: transaccion.id })}
                  class="inline-flex items-center px-3 py-2 border border-transparent text-sm leading-4 font-medium rounded-md text-white bg-green-600 hover:bg-green-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-green-500"
                >
                  <CheckCircle class="h-4 w-4 mr-2" />
                  Confirmar
                </button>
              {/if}

              {#if actions.canCancel}
                <button
                  type="button"
                  on:click={() => dispatch('cancel', { id: transaccion.id })}
                  class="inline-flex items-center px-3 py-2 border border-transparent text-sm leading-4 font-medium rounded-md text-white bg-red-600 hover:bg-red-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-red-500"
                >
                  <XCircle class="h-4 w-4 mr-2" />
                  Anular
                </button>
              {/if}

              {#if actions.canDelete}
                <button
                  type="button"
                  on:click={() => dispatch('delete', { id: transaccion.id })}
                  class="inline-flex items-center px-3 py-2 border border-gray-300 shadow-sm text-sm leading-4 font-medium rounded-md text-red-700 bg-white hover:bg-red-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-red-500"
                >
                  <Trash2 class="h-4 w-4 mr-2" />
                  Eliminar
                </button>
              {/if}

              {#if actions.canRestore}
                <button
                  type="button"
                  on:click={() => dispatch('restore', { id: transaccion.id })}
                  class="inline-flex items-center px-3 py-2 border border-gray-300 shadow-sm text-sm leading-4 font-medium rounded-md text-gray-700 bg-white hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500"
                >
                  <RotateCcw class="h-4 w-4 mr-2" />
                  Restaurar
                </button>
              {/if}
            </div>
          {/if}
        </div>

        <!-- Content -->
        <div class="flex-1 overflow-y-auto">
          {#if loading}
            <div class="p-6 flex justify-center">
              <LoadingSpinner />
            </div>
          {:else if transaccion}
            <div class="p-6 space-y-6">
              <!-- Basic Information -->
              <div class="bg-gray-50 rounded-lg p-4">
                <h3 class="text-sm font-medium text-gray-900 mb-3 flex items-center">
                  <FileText class="h-4 w-4 mr-2" />
                  Información Básica
                </h3>
                <div class="grid grid-cols-2 gap-4 text-sm">
                  <div>
                    <span class="text-gray-500">Tipo:</span>
                    <span class="ml-2 inline-flex items-center px-2 py-1 rounded-full text-xs font-medium {getTipoBadgeColor(transaccion.tipo)}">
                      {transaccion.tipo}
                    </span>
                  </div>
                  {#if transaccion.subtipo}
                    <div>
                      <span class="text-gray-500">Subtipo:</span>
                      <span class="ml-2 font-medium">{transaccion.subtipo}</span>
                    </div>
                  {/if}
                  <div>
                    <span class="text-gray-500">Origen:</span>
                    <span class="ml-2 font-medium">{transaccion.origen}</span>
                  </div>
                  <div>
                    <span class="text-gray-500">Fecha:</span>
                    <span class="ml-2 font-medium">{formatDate(transaccion.fecha)}</span>
                  </div>
                </div>
              </div>

              <!-- Amount and Currency -->
              <div class="bg-blue-50 rounded-lg p-4">
                <h3 class="text-sm font-medium text-gray-900 mb-3 flex items-center">
                  <CreditCard class="h-4 w-4 mr-2" />
                  Monto y Moneda
                </h3>
                <div class="grid grid-cols-2 gap-4 text-sm">
                  <div>
                    <span class="text-gray-500">Monto Total:</span>
                    <span class="ml-2 text-lg font-bold text-blue-600">
                      {formatPrecio(transaccion.monto_total)} {transaccion.moneda}
                    </span>
                  </div>
                  {#if transaccion.tipo_cambio && transaccion.moneda !== 'GTQ'}
                    <div>
                      <span class="text-gray-500">Tipo de Cambio:</span>
                      <span class="ml-2 font-medium">{transaccion.tipo_cambio?.toFixed(4)}</span>
                    </div>
                  {/if}
                </div>
              </div>

              <!-- Entities Involved -->
              <div class="bg-gray-50 rounded-lg p-4">
                <h3 class="text-sm font-medium text-gray-900 mb-3 flex items-center">
                  <Building2 class="h-4 w-4 mr-2" />
                  Entidades Involucradas
                </h3>
                <div class="grid grid-cols-2 gap-4 text-sm">
                  <div>
                    <span class="text-gray-500">Sucursal:</span>
                    <span class="ml-2 font-medium">Sucursal {transaccion.sucursal_id}</span>
                  </div>
                  {#if transaccion.caja_origen_id}
                    <div>
                      <span class="text-gray-500">Caja Origen:</span>
                      <span class="ml-2 font-medium">Caja {transaccion.caja_origen_id}</span>
                    </div>
                  {/if}
                  {#if transaccion.caja_destino_id}
                    <div>
                      <span class="text-gray-500">Caja Destino:</span>
                      <span class="ml-2 font-medium">Caja {transaccion.caja_destino_id}</span>
                    </div>
                  {/if}
                  {#if transaccion.cliente_id}
                    <div>
                      <span class="text-gray-500">Cliente:</span>
                      <span class="ml-2 font-medium">Cliente {transaccion.cliente_id}</span>
                    </div>
                  {/if}
                  {#if transaccion.proveedor_id}
                    <div>
                      <span class="text-gray-500">Proveedor:</span>
                      <span class="ml-2 font-medium">Proveedor {transaccion.proveedor_id}</span>
                    </div>
                  {/if}
                </div>
              </div>

              <!-- Impact Summary -->
              {#if getImpactoDescription(transaccion).length > 0}
                <div class="bg-yellow-50 border-l-4 border-yellow-400 p-4">
                  <div class="flex">
                    <div class="flex-shrink-0">
                      <AlertTriangle class="h-5 w-5 text-yellow-400" />
                    </div>
                    <div class="ml-3">
                      <h3 class="text-sm font-medium text-yellow-800">Impacto de la Transacción</h3>
                      <ul class="mt-2 text-sm text-yellow-700 space-y-1">
                        {#each getImpactoDescription(transaccion) as impacto}
                          <li>• {impacto}</li>
                        {/each}
                      </ul>
                    </div>
                  </div>
                </div>
              {/if}

              <!-- Transaction Details -->
              {#if transaccion.detalles && transaccion.detalles.length > 0}
                <div>
                  <h3 class="text-sm font-medium text-gray-900 mb-3 flex items-center">
                    <Package class="h-4 w-4 mr-2" />
                    Detalles de la Transacción
                  </h3>
                  <div class="overflow-x-auto">
                    <table class="min-w-full divide-y divide-gray-200">
                      <thead class="bg-gray-50">
                        <tr>
                          <th class="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Concepto</th>
                          <th class="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Producto</th>
                          <th class="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Movimiento</th>
                          <th class="px-4 py-3 text-right text-xs font-medium text-gray-500 uppercase tracking-wider">Cantidad</th>
                          <th class="px-4 py-3 text-right text-xs font-medium text-gray-500 uppercase tracking-wider">P. Unit.</th>
                          <th class="px-4 py-3 text-right text-xs font-medium text-gray-500 uppercase tracking-wider">Total</th>
                        </tr>
                      </thead>
                      <tbody class="bg-white divide-y divide-gray-200">
                        {#each transaccion.detalles as detalle}
                          <tr>
                            <td class="px-4 py-3 text-sm text-gray-900">{detalle.concepto}</td>
                            <td class="px-4 py-3 text-sm text-gray-500">
                              {detalle.producto_id ? `Producto ${detalle.producto_id}` : '-'}
                            </td>
                            <td class="px-4 py-3 text-sm">
                              {#if detalle.movimiento_inventario === 'ingreso'}
                                <span class="inline-flex items-center px-2 py-1 rounded-full text-xs font-medium bg-green-100 text-green-800">
                                  Ingreso
                                </span>
                              {:else if detalle.movimiento_inventario === 'egreso'}
                                <span class="inline-flex items-center px-2 py-1 rounded-full text-xs font-medium bg-red-100 text-red-800">
                                  Egreso
                                </span>
                              {:else}
                                <span class="text-gray-400">-</span>
                              {/if}
                            </td>
                            <td class="px-4 py-3 text-sm text-right text-gray-900">{detalle.cantidad}</td>
                            <td class="px-4 py-3 text-sm text-right text-gray-900">{formatPrecio(detalle.precio_unitario)}</td>
                            <td class="px-4 py-3 text-sm text-right font-medium text-gray-900">{formatPrecio(detalle.total_linea)}</td>
                          </tr>
                        {/each}
                      </tbody>
                    </table>
                  </div>
                </div>
              {/if}

              <!-- References -->
              {#if transaccion.referencia_tipo || transaccion.referencia_id || transaccion.comprobante_url}
                <div class="bg-gray-50 rounded-lg p-4">
                  <h3 class="text-sm font-medium text-gray-900 mb-3 flex items-center">
                    <Hash class="h-4 w-4 mr-2" />
                    Referencias
                  </h3>
                  <div class="grid grid-cols-2 gap-4 text-sm">
                    {#if transaccion.referencia_tipo}
                      <div>
                        <span class="text-gray-500">Tipo de Referencia:</span>
                        <span class="ml-2 font-medium">{transaccion.referencia_tipo}</span>
                      </div>
                    {/if}
                    {#if transaccion.referencia_id}
                      <div>
                        <span class="text-gray-500">ID de Referencia:</span>
                        <span class="ml-2 font-medium">{transaccion.referencia_id}</span>
                      </div>
                    {/if}
                    {#if transaccion.comprobante_url}
                      <div class="col-span-2">
                        <span class="text-gray-500">Comprobante:</span>
                        <a
                          href={transaccion.comprobante_url}
                          target="_blank"
                          rel="noopener noreferrer"
                          class="ml-2 text-blue-600 hover:text-blue-800 inline-flex items-center"
                        >
                          Ver comprobante
                          <ExternalLink class="h-3 w-3 ml-1" />
                        </a>
                      </div>
                    {/if}
                  </div>
                </div>
              {/if}

              <!-- Description and Notes -->
              {#if transaccion.descripcion}
                <div class="bg-gray-50 rounded-lg p-4">
                  <h3 class="text-sm font-medium text-gray-900 mb-3 flex items-center">
                    <MessageSquare class="h-4 w-4 mr-2" />
                    Descripción
                  </h3>
                  <p class="text-sm text-gray-700 whitespace-pre-wrap">{transaccion.descripcion}</p>
                </div>
              {/if}

              <!-- Metadata -->
              {#if transaccion.metadata && Object.keys(transaccion.metadata).length > 0}
                <div class="bg-gray-50 rounded-lg p-4">
                  <h3 class="text-sm font-medium text-gray-900 mb-3 flex items-center">
                    <Globe class="h-4 w-4 mr-2" />
                    Metadatos
                  </h3>
                  <pre class="text-xs text-gray-600 whitespace-pre-wrap font-mono bg-white p-3 rounded border">{formatJSON(transaccion.metadata)}</pre>
                </div>
              {/if}

              <!-- Audit Information -->
              <div class="bg-gray-50 rounded-lg p-4">
                <h3 class="text-sm font-medium text-gray-900 mb-3 flex items-center">
                  <Clock class="h-4 w-4 mr-2" />
                  Información de Auditoría
                </h3>
                <div class="grid grid-cols-2 gap-4 text-sm">
                  <div>
                    <span class="text-gray-500">Creado:</span>
                    <span class="ml-2 font-medium">{formatDate(transaccion.created_at)}</span>
                  </div>
                  {#if transaccion.updated_at}
                    <div>
                      <span class="text-gray-500">Actualizado:</span>
                      <span class="ml-2 font-medium">{formatDate(transaccion.updated_at)}</span>
                    </div>
                  {/if}
                  <div>
                    <span class="text-gray-500">Versión:</span>
                    <span class="ml-2 font-medium">{transaccion.version}</span>
                  </div>
                  {#if transaccion.idempotency_key}
                    <div class="col-span-2">
                      <span class="text-gray-500">Clave de Idempotencia:</span>
                      <span class="ml-2 font-mono text-xs">{transaccion.idempotency_key}</span>
                    </div>
                  {/if}
                </div>
              </div>
            </div>
          {:else}
            <div class="p-6 text-center text-gray-500">
              No se pudo cargar la información de la transacción.
            </div>
          {/if}
        </div>
      </div>
    </div>
  </div>
{/if}

<style>
  /* Drawer animations */
  .transform {
    transition: transform 0.3s ease-in-out;
  }

  /* Smooth scrolling for content */
  .overflow-y-auto {
    scroll-behavior: smooth;
  }

  /* Custom scrollbar for the drawer content */
  .overflow-y-auto::-webkit-scrollbar {
    width: 4px;
  }

  .overflow-y-auto::-webkit-scrollbar-track {
    background: #f1f5f9;
  }

  .overflow-y-auto::-webkit-scrollbar-thumb {
    background: #cbd5e1;
    border-radius: 2px;
  }

  .overflow-y-auto::-webkit-scrollbar-thumb:hover {
    background: #94a3b8;
  }
</style>