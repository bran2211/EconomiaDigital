<script lang="ts">
  import { createEventDispatcher } from 'svelte';
  import { X, Play, Wallet } from 'lucide-svelte';
  import { cajasAPI, type Caja, type CajaAbrirRequest } from '../../lib/api/cajas';
  import { notifications } from '../../lib/stores/notifications';
  import CurrencyInput from '../shared/CurrencyInput.svelte';

  export let caja: Caja;

  const dispatch = createEventDispatcher();

  let loading = false;

  // Form data
  let formData: CajaAbrirRequest = {
    monto_apertura: '0.00',
    observaciones: ''
  };

  // Validation errors
  let errors: Record<string, string> = {};

  function validateForm() {
    errors = {};

    // Monto apertura validation
    if (!formData.monto_apertura) {
      errors.monto_apertura = 'El monto de apertura es obligatorio';
    } else if (parseFloat(formData.monto_apertura) < 0) {
      errors.monto_apertura = 'El monto de apertura no puede ser negativo';
    }

    return Object.keys(errors).length === 0;
  }

  async function handleSubmit() {
    if (!validateForm()) {
      return;
    }

    loading = true;
    try {
      await cajasAPI.abrirCaja(caja.id, formData);

      notifications.add({
        type: 'success',
        title: 'Caja abierta',
        message: `La caja ${caja.codigo} ha sido abierta exitosamente`,
        duration: 3000
      });

      dispatch('opened');
    } catch (error) {
      notifications.add({
        type: 'error',
        title: 'Error',
        message: error instanceof Error ? error.message : 'Error al abrir caja',
        duration: 5000
      });
    } finally {
      loading = false;
    }
  }

  function handleClose() {
    dispatch('close');
  }

  function handleBackdropClick(event: MouseEvent) {
    if (event.target === event.currentTarget) {
      handleClose();
    }
  }

  function handleKeydown(event: KeyboardEvent) {
    if (event.key === 'Escape') {
      handleClose();
    }
  }

  function formatCurrency(amount: string): string {
    const num = parseFloat(amount);
    return `Q ${num.toLocaleString('es-GT', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
  }

  // Initialize monto_apertura with saldo_inicial if available
  if (caja.saldo_inicial && parseFloat(caja.saldo_inicial) > 0) {
    formData.monto_apertura = caja.saldo_inicial;
  }
</script>

<svelte:window on:keydown={handleKeydown} />

<div
  class="fixed inset-0 z-50 overflow-y-auto"
  on:click={handleBackdropClick}
  role="dialog"
  aria-modal="true"
  aria-labelledby="modal-title"
>
  <div class="flex items-center justify-center min-h-screen pt-4 px-4 pb-20 text-center sm:block sm:p-0">
    <div class="fixed inset-0 bg-gray-500 bg-opacity-75 transition-opacity"></div>

    <!-- This element is to trick the browser into centering the modal contents. -->
    <span class="hidden sm:inline-block sm:align-middle sm:h-screen" aria-hidden="true">&#8203;</span>

    <div class="inline-block align-bottom bg-white rounded-lg text-left overflow-hidden shadow-xl transform transition-all sm:my-8 sm:align-middle sm:max-w-lg sm:w-full">
      <!-- Header -->
      <div class="bg-white px-4 pt-5 pb-4 sm:p-6 sm:pb-4">
        <div class="flex items-center justify-between mb-4">
          <h3 class="text-lg leading-6 font-medium text-gray-900" id="modal-title">
            Abrir Caja - {caja.codigo}
          </h3>
          <button
            type="button"
            on:click={handleClose}
            class="rounded-md text-gray-400 hover:text-gray-500 focus:outline-none focus:ring-2 focus:ring-primary-500"
          >
            <X class="h-6 w-6" />
          </button>
        </div>

        <!-- Caja Info -->
        <div class="bg-blue-50 border border-blue-200 rounded-lg p-4 mb-6">
          <div class="flex items-center gap-3 mb-3">
            <div class="h-10 w-10 rounded-full bg-blue-100 flex items-center justify-center">
              <Wallet class="h-5 w-5 text-blue-600" />
            </div>
            <div>
              <h4 class="font-medium text-blue-900">{caja.nombre}</h4>
              <p class="text-sm text-blue-700">Estado: {caja.estado} • Moneda: {caja.moneda}</p>
            </div>
          </div>
          <div class="grid grid-cols-2 gap-4 text-sm">
            <div>
              <span class="font-medium text-blue-800">Saldo Actual:</span>
              <span class="ml-2 text-blue-900 font-mono">{formatCurrency(caja.saldo_actual)}</span>
            </div>
            <div>
              <span class="font-medium text-blue-800">Saldo Inicial:</span>
              <span class="ml-2 text-blue-900 font-mono">{formatCurrency(caja.saldo_inicial)}</span>
            </div>
          </div>
        </div>

        <!-- Warning -->
        {#if caja.estado !== 'cerrada'}
          <div class="bg-yellow-50 border border-yellow-200 rounded-lg p-4 mb-6">
            <div class="flex">
              <div class="flex-shrink-0">
                <svg class="h-5 w-5 text-yellow-400" viewBox="0 0 20 20" fill="currentColor">
                  <path fill-rule="evenodd" d="M8.257 3.099c.765-1.36 2.722-1.36 3.486 0l5.58 9.92c.75 1.334-.213 2.98-1.742 2.98H4.42c-1.53 0-2.493-1.646-1.743-2.98l5.58-9.92zM11 13a1 1 0 11-2 0 1 1 0 012 0zm-1-8a1 1 0 00-1 1v3a1 1 0 002 0V6a1 1 0 00-1-1z" clip-rule="evenodd" />
                </svg>
              </div>
              <div class="ml-3">
                <p class="text-sm text-yellow-800">
                  <strong>Advertencia:</strong> La caja no está en estado "cerrada". Solo se pueden abrir cajas que estén cerradas.
                </p>
              </div>
            </div>
          </div>
        {/if}

        <!-- Form -->
        <form on:submit|preventDefault={handleSubmit} class="space-y-4">
          <!-- Monto de Apertura -->
          <div>
            <CurrencyInput
              label="Monto de Apertura *"
              bind:value={formData.monto_apertura}
              error={errors.monto_apertura}
              min="0.00"
              placeholder="Q 0.00"
              id="monto_apertura"
              required
            />
            <p class="mt-1 text-xs text-gray-500">
              Este será el monto inicial disponible en la caja al momento de abrirla.
            </p>
          </div>

          <!-- Observaciones -->
          <div>
            <label for="observaciones" class="block text-sm font-medium text-gray-700 mb-1">
              Observaciones
            </label>
            <textarea
              id="observaciones"
              bind:value={formData.observaciones}
              rows="3"
              class="block w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-primary-500 focus:border-primary-500 text-sm"
              placeholder="Notas sobre la apertura de caja..."
            ></textarea>
          </div>

          <!-- Information -->
          <div class="bg-gray-50 border border-gray-200 rounded-lg p-3">
            <p class="text-sm text-gray-600">
              <strong>Nota:</strong> Al abrir la caja, el estado cambiará a "abierta" y se registrará la transacción de apertura con el monto especificado.
            </p>
          </div>
        </form>
      </div>

      <!-- Footer -->
      <div class="bg-gray-50 px-4 py-3 sm:px-6 sm:flex sm:flex-row-reverse">
        <button
          type="button"
          on:click={handleSubmit}
          disabled={loading || caja.estado !== 'cerrada'}
          class="w-full inline-flex justify-center items-center rounded-md border border-transparent shadow-sm px-6 py-2 bg-green-600 text-base font-medium text-white hover:bg-green-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-green-500 sm:ml-3 sm:w-auto sm:text-sm disabled:opacity-50 disabled:cursor-not-allowed transition-all duration-200 min-w-[120px]"
        >
          {#if loading}
            <div class="relative">
              <div class="h-5 w-5 border-2 border-white/30 rounded-full"></div>
              <div class="absolute top-0 left-0 h-5 w-5 border-2 border-white rounded-full border-t-transparent animate-spin"></div>
            </div>
          {:else}
            <Play class="h-4 w-4 mr-2" />
            Abrir Caja
          {/if}
        </button>

        <button
          type="button"
          on:click={handleClose}
          disabled={loading}
          class="mt-3 w-full inline-flex justify-center rounded-md border border-gray-300 shadow-sm px-4 py-2 bg-white text-base font-medium text-gray-700 hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-primary-500 sm:mt-0 sm:ml-3 sm:w-auto sm:text-sm disabled:opacity-50 transition-all duration-200"
        >
          Cancelar
        </button>
      </div>
    </div>
  </div>
</div>