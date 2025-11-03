<script lang="ts">
  import { createEventDispatcher } from 'svelte';
  import { AlertTriangle, CheckCircle, Clock, Truck, Package, XCircle } from 'lucide-svelte';
  import type { Compra } from '../lib/api/compras';

  export let compra: Compra;
  export let action: string;
  export let newStatus: string;

  const dispatch = createEventDispatcher();

  const actionConfig = {
    validar: {
      title: 'Validar Compra',
      description: 'Al validar esta compra, estás confirmando que todos los datos son correctos. El inventario se incrementará automáticamente.',
      icon: CheckCircle,
      iconClass: 'text-blue-600',
      confirmText: 'Validar Compra',
      confirmClass: 'bg-blue-600 hover:bg-blue-700',
      newStatusLabel: 'VALIDADO'
    },
    autorizar: {
      title: 'Autorizar Compra',
      description: 'Al autorizar esta compra, estás aprobando el pago. Se registrará automáticamente el egreso de caja.',
      icon: CheckCircle,
      iconClass: 'text-green-600',
      confirmText: 'Autorizar Compra',
      confirmClass: 'bg-green-600 hover:bg-green-700',
      newStatusLabel: 'AUTORIZADO'
    },
    anular: {
      title: 'Anular Compra',
      description: 'Al anular esta compra, se cancelará completamente y se revertirán los cambios en inventario y caja si aplica.',
      icon: XCircle,
      iconClass: 'text-red-600',
      confirmText: 'Anular Compra',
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
      case 'RECIBIDO':
        return 'La compra será marcada como recibida, indicando que la mercancía ha llegado físicamente al almacén.';
      case 'CERRADO':
        return 'La compra será marcada como cerrada, completando todo el proceso de compra.';
      default:
        return 'Se cambiará el estado de la compra según la acción seleccionada.';
    }
  }

  function getStatusIcon(status: string) {
    switch (status) {
      case 'RECIBIDO': return Package;
      case 'CERRADO': return CheckCircle;
      default: return Clock;
    }
  }

  function getStatusIconClass(status: string) {
    switch (status) {
      case 'RECIBIDO': return 'text-purple-600';
      case 'CERRADO': return 'text-gray-600';
      default: return 'text-blue-600';
    }
  }

  function getStatusConfirmClass(status: string) {
    switch (status) {
      case 'RECIBIDO': return 'bg-purple-600 hover:bg-purple-700';
      case 'CERRADO': return 'bg-gray-600 hover:bg-gray-700';
      default: return 'bg-blue-600 hover:bg-blue-700';
    }
  }

  const config = actionConfig[action] || actionConfig.cambiar_estado;

  function handleConfirm() {
    dispatch('confirm');
  }

  function handleCancel() {
    dispatch('cancel');
  }
</script>

<div class="fixed inset-0 z-50 flex items-center justify-center bg-black bg-opacity-50">
  <div class="bg-white rounded-lg shadow-xl max-w-md w-full mx-4 overflow-hidden">
    <!-- Header -->
    <div class="bg-gradient-to-r from-slate-600 to-slate-700 px-6 py-4">
      <div class="flex items-center gap-3">
        <svelte:component this={config.icon} class="h-6 w-6 text-white" />
        <h3 class="text-lg font-semibold text-white">{config.title}</h3>
      </div>
    </div>

    <!-- Content -->
    <div class="px-6 py-4">
      <div class="mb-4">
        <p class="text-sm text-slate-600 mb-4">
          {config.description}
        </p>

        <!-- Compra Info -->
        <div class="bg-slate-50 rounded-lg p-4 space-y-2">
          <div class="flex justify-between items-center">
            <span class="text-sm font-medium text-slate-700">Número de Compra:</span>
            <span class="text-sm text-slate-900 font-semibold">{compra.numero_compra || 'N/A'}</span>
          </div>
          <div class="flex justify-between items-center">
            <span class="text-sm font-medium text-slate-700">Proveedor:</span>
            <span class="text-sm text-slate-900">{compra.proveedor_nombre || 'N/A'}</span>
          </div>
          <div class="flex justify-between items-center">
            <span class="text-sm font-medium text-slate-700">Total:</span>
            <span class="text-sm text-slate-900 font-semibold">
              {new Intl.NumberFormat('es-GT', {
                style: 'currency',
                currency: 'GTQ'
              }).format(compra.total || 0)}
            </span>
          </div>
          <div class="flex justify-between items-center">
            <span class="text-sm font-medium text-slate-700">Estado Actual:</span>
            <span class="text-sm text-slate-900">{compra.estado}</span>
          </div>
        </div>
      </div>

      <!-- Warning for irreversible actions -->
      {#if action === 'anular'}
        <div class="flex items-start gap-2 bg-red-50 border border-red-200 rounded-lg p-3 mb-4">
          <AlertTriangle class="h-5 w-5 text-red-600 flex-shrink-0 mt-0.5" />
          <p class="text-sm text-red-700">
            Esta acción revertirá los cambios en inventario y caja si aplican. Asegúrate de que esta es la acción correcta.
          </p>
        </div>
      {/if}

      {#if action === 'validar'}
        <div class="flex items-start gap-2 bg-blue-50 border border-blue-200 rounded-lg p-3 mb-4">
          <AlertTriangle class="h-5 w-5 text-blue-600 flex-shrink-0 mt-0.5" />
          <p class="text-sm text-blue-700">
            Al validar, el inventario se incrementará automáticamente con los productos de esta compra.
          </p>
        </div>
      {/if}

      {#if action === 'autorizar'}
        <div class="flex items-start gap-2 bg-green-50 border border-green-200 rounded-lg p-3 mb-4">
          <AlertTriangle class="h-5 w-5 text-green-600 flex-shrink-0 mt-0.5" />
          <p class="text-sm text-green-700">
            Al autorizar, se registrará el egreso de caja correspondiente al total de la compra.
          </p>
        </div>
      {/if}
    </div>

    <!-- Actions -->
    <div class="bg-slate-50 px-6 py-4 flex justify-end gap-3">
      <button
        on:click={handleCancel}
        class="px-4 py-2 text-sm font-medium text-slate-700 bg-white border border-slate-300 rounded-lg hover:bg-slate-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-slate-500"
      >
        Cancelar
      </button>
      <button
        on:click={handleConfirm}
        class="px-4 py-2 text-sm font-medium text-white rounded-lg focus:outline-none focus:ring-2 focus:ring-offset-2 {config.confirmClass}"
      >
        {config.confirmText}
      </button>
    </div>
  </div>
</div>
