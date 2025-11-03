<script lang="ts">
  import { createEventDispatcher } from 'svelte';
  import { AlertTriangle, CheckCircle, Clock, Truck, Package, XCircle } from 'lucide-svelte';
  import type { Venta } from '../lib/api/ventas';

  export let venta: Venta;
  export let action: string;
  export let newStatus: string;

  const dispatch = createEventDispatcher();

  const actionConfig = {
    validar: {
      title: 'Validar Venta',
      description: 'Al validar esta venta, estás confirmando que todos los datos son correctos y la venta puede proceder al siguiente paso.',
      icon: CheckCircle,
      iconClass: 'text-blue-600',
      confirmText: 'Validar Venta',
      confirmClass: 'bg-blue-600 hover:bg-blue-700',
      newStatusLabel: 'VALIDADO'
    },
    autorizar: {
      title: 'Autorizar Venta',
      description: 'Al autorizar esta venta, estás aprobando que puede proceder a la fase de preparación y envío.',
      icon: CheckCircle,
      iconClass: 'text-green-600',
      confirmText: 'Autorizar Venta',
      confirmClass: 'bg-green-600 hover:bg-green-700',
      newStatusLabel: 'AUTORIZADO'
    },
    anular: {
      title: 'Anular Venta',
      description: 'Al anular esta venta, se cancelará completamente y no podrá ser procesada. Esta acción puede revertirse posteriormente si es necesario.',
      icon: XCircle,
      iconClass: 'text-red-600',
      confirmText: 'Anular Venta',
      confirmClass: 'bg-red-600 hover:bg-red-700',
      newStatusLabel: 'ANULADO'
    },
    cambiar_estado: {
      title: `Cambiar Estado a ${newStatus?.replace('_', ' ')}`,
      description: getStatusChangeDescription(newStatus),
      icon: getStatusIcon(newStatus),
      iconClass: getStatusIconClass(newStatus),
      confirmText: `Cambiar a ${newStatus?.replace('_', ' ')}`,
      confirmClass: getStatusConfirmClass(newStatus),
      newStatusLabel: newStatus
    }
  };

  function getStatusChangeDescription(status: string) {
    switch (status) {
      case 'EN_CAMINO':
        return 'La venta será marcada como en camino, indicando que los productos están siendo enviados al cliente.';
      case 'ENTREGADO':
        return 'La venta será marcada como entregada, indicando que los productos han llegado al cliente.';
      case 'CERRADO':
        return 'La venta será marcada como cerrada, completando todo el proceso de venta.';
      default:
        return 'Se cambiará el estado de la venta según la acción seleccionada.';
    }
  }

  function getStatusIcon(status: string) {
    switch (status) {
      case 'EN_CAMINO': return Truck;
      case 'ENTREGADO': return Package;
      case 'CERRADO': return CheckCircle;
      default: return Clock;
    }
  }

  function getStatusIconClass(status: string) {
    switch (status) {
      case 'EN_CAMINO': return 'text-orange-600';
      case 'ENTREGADO': return 'text-purple-600';
      case 'CERRADO': return 'text-gray-600';
      default: return 'text-blue-600';
    }
  }

  function getStatusConfirmClass(status: string) {
    switch (status) {
      case 'EN_CAMINO': return 'bg-orange-600 hover:bg-orange-700';
      case 'ENTREGADO': return 'bg-purple-600 hover:bg-purple-700';
      case 'CERRADO': return 'bg-gray-600 hover:bg-gray-700';
      default: return 'bg-blue-600 hover:bg-blue-700';
    }
  }

  const config = actionConfig[action] || actionConfig.cambiar_estado;

  const formatCurrency = (amount: number) => {
    return new Intl.NumberFormat('es-GT', {
      style: 'currency',
      currency: 'GTQ',
      minimumFractionDigits: 2
    }).format(amount);
  };

  function confirm() {
    dispatch('confirm');
  }

  function cancel() {
    dispatch('cancel');
  }

  function handleKeydown(event: KeyboardEvent) {
    if (event.key === 'Escape') {
      cancel();
    } else if (event.key === 'Enter' && event.ctrlKey) {
      confirm();
    }
  }
</script>

<svelte:window on:keydown={handleKeydown} />

<!-- Modal Overlay -->
<div class="fixed inset-0 z-50 overflow-y-auto" aria-labelledby="modal-title" role="dialog" aria-modal="true">
  <div class="flex items-end justify-center min-h-screen pt-4 px-4 pb-20 text-center sm:block sm:p-0">
    <!-- Background overlay -->
    <div class="fixed inset-0 bg-gray-500 bg-opacity-75 transition-opacity" on:click={cancel}></div>

    <!-- Modal Panel -->
    <div class="inline-block align-bottom bg-white rounded-lg text-left overflow-hidden shadow-xl transform transition-all sm:my-8 sm:align-middle sm:max-w-lg sm:w-full">
      <div class="bg-white px-4 pt-5 pb-4 sm:p-6 sm:pb-4">
        <div class="sm:flex sm:items-start">
          <div class="mx-auto flex-shrink-0 flex items-center justify-center h-12 w-12 rounded-full {action === 'anular' ? 'bg-red-100' : 'bg-blue-100'} sm:mx-0 sm:h-10 sm:w-10">
            <svelte:component this={config.icon} class="h-6 w-6 {config.iconClass}" />
          </div>
          <div class="mt-3 text-center sm:mt-0 sm:ml-4 sm:text-left">
            <h3 class="text-lg leading-6 font-medium text-gray-900" id="modal-title">
              {config.title}
            </h3>
            <div class="mt-2">
              <p class="text-sm text-gray-500 mb-4">
                {config.description}
              </p>

              <!-- Venta Details -->
              <div class="bg-gray-50 rounded-lg p-4 space-y-2">
                <div class="flex justify-between text-sm">
                  <span class="text-gray-600">Venta:</span>
                  <span class="font-medium text-gray-900">#{venta.numero_venta || venta.id}</span>
                </div>
                <div class="flex justify-between text-sm">
                  <span class="text-gray-600">Cliente:</span>
                  <span class="font-medium text-gray-900">{venta.cliente_nombre || `Cliente #${venta.cliente_id}`}</span>
                </div>
                <div class="flex justify-between text-sm">
                  <span class="text-gray-600">Total:</span>
                  <span class="font-medium text-gray-900">{formatCurrency(venta.total)}</span>
                </div>
                <div class="flex justify-between text-sm">
                  <span class="text-gray-600">Estado actual:</span>
                  <span class="font-medium text-gray-900">{venta.estado}</span>
                </div>
                <div class="flex justify-between text-sm border-t border-gray-200 pt-2">
                  <span class="text-gray-600">Nuevo estado:</span>
                  <span class="font-semibold text-gray-900">{config.newStatusLabel}</span>
                </div>
              </div>

              {#if action === 'anular'}
                <div class="mt-4 p-3 bg-red-50 border border-red-200 rounded-md">
                  <div class="flex">
                    <AlertTriangle class="h-5 w-5 text-red-400" />
                    <div class="ml-3">
                      <h3 class="text-sm font-medium text-red-800">
                        Importante
                      </h3>
                      <div class="mt-2 text-sm text-red-700">
                        <p>Esta acción anulará la venta, pero puede ser revertida posteriormente si es necesario.</p>
                      </div>
                    </div>
                  </div>
                </div>
              {/if}
            </div>
          </div>
        </div>
      </div>
      <div class="bg-gray-50 px-4 py-3 sm:px-6 sm:flex sm:flex-row-reverse">
        <button
          on:click={confirm}
          type="button"
          class="w-full inline-flex justify-center rounded-md border border-transparent shadow-sm px-4 py-2 text-base font-medium text-white {config.confirmClass} focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500 sm:ml-3 sm:w-auto sm:text-sm transition-colors"
        >
          {config.confirmText}
        </button>
        <button
          on:click={cancel}
          type="button"
          class="mt-3 w-full inline-flex justify-center rounded-md border border-gray-300 shadow-sm px-4 py-2 bg-white text-base font-medium text-gray-700 hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500 sm:mt-0 sm:ml-3 sm:w-auto sm:text-sm transition-colors"
        >
          Cancelar
        </button>
      </div>
    </div>
  </div>
</div>