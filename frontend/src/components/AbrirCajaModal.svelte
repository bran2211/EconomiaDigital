<script lang="ts">
  import { createEventDispatcher } from 'svelte';
  import { X, DollarSign, Play, FileText } from 'lucide-svelte';
  import { cajasAPI, type Caja, type CajaAbrirRequest } from '../lib/api/cajas';
  import { notifications } from '../lib/stores/notifications';
  import CurrencyInput from './shared/CurrencyInput.svelte';
  import LoadingSpinner from './LoadingSpinner.svelte';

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
    } else {
      const monto = parseFloat(formData.monto_apertura);
      if (isNaN(monto) || monto < 0) {
        errors.monto_apertura = 'El monto debe ser un número positivo';
      }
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
        message: `La caja ${caja.codigo} ha sido abierta exitosamente con ${caja.moneda} ${parseFloat(formData.monto_apertura).toLocaleString()}`,
        duration: 3000
      });
      
      dispatch('opened');
    } catch (error) {
      notifications.add({
        type: 'error',
        title: 'Error al abrir caja',
        message: error instanceof Error ? error.message : 'Error desconocido',
        duration: 5000
      });
    } finally {
      loading = false;
    }
  }

  function handleClose() {
    if (!loading) {
      dispatch('close');
    }
  }

  function handleKeydown(event: KeyboardEvent) {
    if (event.key === 'Escape' && !loading) {
      handleClose();
    }
  }

  function handleMontoChange(event: CustomEvent<string>) {
    formData.monto_apertura = event.detail;
  }

  const formatCurrency = (amount: string, currency: string) => {
    const num = parseFloat(amount);
    if (currency === 'GTQ') {
      return `Q ${num.toLocaleString('es-GT', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
    } else {
      return `$ ${num.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
    }
  };
</script>

<!-- svelte-ignore a11y-no-noninteractive-element-interactions -->
<div 
  class="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50 p-4"
  on:keydown={handleKeydown}
  role="dialog"
  aria-modal="true"
  aria-labelledby="modal-title"
>
  <!-- svelte-ignore a11y-click-events-have-key-events -->
  <!-- svelte-ignore a11y-no-static-element-interactions -->
  <div 
    class="bg-white rounded-xl shadow-2xl w-full max-w-md transform transition-all"
    on:click|stopPropagation
  >
    <!-- Header -->
    <div class="flex items-center justify-between p-6 border-b border-gray-200">
      <div class="flex items-center space-x-3">
        <div class="h-10 w-10 bg-gradient-to-br from-green-500 to-green-600 rounded-lg flex items-center justify-center">
          <Play class="h-5 w-5 text-white" />
        </div>
        <div>
          <h2 id="modal-title" class="text-xl font-semibold text-gray-900">Abrir Caja</h2>
          <p class="text-sm text-gray-500">Abrir la caja {caja.codigo} - {caja.nombre}</p>
        </div>
      </div>
      <button
        on:click={handleClose}
        disabled={loading}
        class="p-2 hover:bg-gray-100 rounded-lg transition-colors disabled:opacity-50"
      >
        <X class="h-5 w-5 text-gray-500" />
      </button>
    </div>

    <!-- Caja Info -->
    <div class="p-6 bg-gray-50 border-b">
      <div class="grid grid-cols-2 gap-4 text-sm">
        <div>
          <span class="text-gray-500">Código:</span>
          <span class="ml-2 font-medium text-gray-900">{caja.codigo}</span>
        </div>
        <div>
          <span class="text-gray-500">Moneda:</span>
          <span class="ml-2 font-medium text-gray-900">{caja.moneda}</span>
        </div>
        <div>
          <span class="text-gray-500">Saldo actual:</span>
          <span class="ml-2 font-medium text-gray-900">
            {formatCurrency(caja.saldo_actual, caja.moneda)}
          </span>
        </div>
        <div>
          <span class="text-gray-500">Estado:</span>
          <span class="ml-2 px-2 py-1 text-xs bg-gray-200 text-gray-700 rounded-full">
            {caja.estado.charAt(0).toUpperCase() + caja.estado.slice(1).replace('_', ' ')}
          </span>
        </div>
        {#if caja.limite_efectivo}
          <div class="col-span-2">
            <span class="text-gray-500">Límite de efectivo:</span>
            <span class="ml-2 font-medium text-gray-900">
              {formatCurrency(caja.limite_efectivo, caja.moneda)}
            </span>
          </div>
        {/if}
      </div>
    </div>

    <!-- Form -->
    <form on:submit|preventDefault={handleSubmit} class="p-6 space-y-4">
      <!-- Monto de Apertura -->
      <CurrencyInput
        bind:value={formData.monto_apertura}
        label="Monto de Apertura"
        placeholder={caja.moneda === 'GTQ' ? 'Q 0.00' : '$ 0.00'}
        disabled={loading}
        error={errors.monto_apertura}
        id="monto_apertura"
        required={true}
        on:change={handleMontoChange}
      />

      <!-- Observaciones -->
      <div>
        <label for="observaciones" class="block text-sm font-medium text-gray-700 mb-2">
          <FileText class="h-4 w-4 inline mr-1" />
          Observaciones
        </label>
        <textarea
          id="observaciones"
          bind:value={formData.observaciones}
          rows="3"
          placeholder="Observaciones sobre la apertura de caja..."
          disabled={loading}
          class="block w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-green-500 focus:border-green-500 disabled:opacity-50 disabled:bg-gray-50 resize-none"
        ></textarea>
      </div>

      <!-- Warning notice -->
      <div class="bg-amber-50 border border-amber-200 rounded-lg p-4">
        <div class="flex">
          <div class="flex-shrink-0">
            <svg class="h-5 w-5 text-amber-400" fill="currentColor" viewBox="0 0 20 20">
              <path fill-rule="evenodd" d="M8.257 3.099c.765-1.36 2.722-1.36 3.486 0l5.58 9.92c.75 1.334-.213 2.98-1.742 2.98H4.42c-1.53 0-2.493-1.646-1.743-2.98l5.58-9.92zM11 13a1 1 0 11-2 0 1 1 0 012 0zm-1-8a1 1 0 00-1 1v3a1 1 0 002 0V6a1 1 0 00-1-1z" clip-rule="evenodd" />
            </svg>
          </div>
          <div class="ml-3">
            <h3 class="text-sm font-medium text-amber-800">
              Importante
            </h3>
            <div class="mt-2 text-sm text-amber-700">
              <p>Una vez abierta la caja, podrás registrar movimientos y ventas. Asegúrate de que el monto de apertura sea correcto.</p>
            </div>
          </div>
        </div>
      </div>

      <!-- Actions -->
      <div class="flex justify-end space-x-3 pt-4">
        <button
          type="button"
          on:click={handleClose}
          disabled={loading}
          class="px-4 py-2 text-sm font-medium text-gray-700 bg-white border border-gray-300 rounded-lg hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-green-500 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
        >
          Cancelar
        </button>
        <button
          type="submit"
          disabled={loading}
          class="px-4 py-2 text-sm font-medium text-white bg-gradient-to-r from-green-600 to-green-700 rounded-lg hover:from-green-700 hover:to-green-800 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-green-500 disabled:opacity-50 disabled:cursor-not-allowed transition-all flex items-center space-x-2"
        >
          {#if loading}
            <LoadingSpinner />
            <span>Abriendo...</span>
          {:else}
            <Play class="h-4 w-4" />
            <span>Abrir Caja</span>
          {/if}
        </button>
      </div>
    </form>
  </div>
</div>