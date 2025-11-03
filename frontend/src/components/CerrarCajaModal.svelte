<script lang="ts">
  import { createEventDispatcher } from 'svelte';
  import { X, Square, Calculator, FileText, AlertTriangle } from 'lucide-svelte';
  import { cajasAPI, type Caja, type CajaCerrarRequest } from '../lib/api/cajas';
  import { notifications } from '../lib/stores/notifications';
  import CurrencyInput from './shared/CurrencyInput.svelte';
  import DenominacionesInput from './shared/DenominacionesInput.svelte';
  import LoadingSpinner from './LoadingSpinner.svelte';

  export let caja: Caja;

  const dispatch = createEventDispatcher();

  let loading = false;
  let useDenominaciones = false;

  // Form data
  let formData: CajaCerrarRequest = {
    monto_declarado: '0.00',
    detalle_denom: {},
    observaciones: ''
  };

  let denominacionesData: Record<string, number> = {};

  // Validation errors
  let errors: Record<string, string> = {};

  // Computed values
  $: saldoEsperado = parseFloat(caja.saldo_actual);
  $: montoDeclarado = parseFloat(formData.monto_declarado || '0');
  $: diferencia = montoDeclarado - saldoEsperado;
  $: hasDiferencia = Math.abs(diferencia) > 0.01; // Allow 1 cent tolerance

  function validateForm() {
    errors = {};

    // Monto declarado validation
    if (!formData.monto_declarado) {
      errors.monto_declarado = 'El monto declarado es obligatorio';
    } else {
      const monto = parseFloat(formData.monto_declarado);
      if (isNaN(monto) || monto < 0) {
        errors.monto_declarado = 'El monto debe ser un número positivo';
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
      // If using denominaciones, include the detail
      if (useDenominaciones && Object.keys(denominacionesData).length > 0) {
        formData.detalle_denom = denominacionesData;
      }

      await cajasAPI.cerrarCaja(caja.id, formData);
      
      notifications.add({
        type: 'success',
        title: 'Caja cerrada',
        message: `La caja ${caja.codigo} ha sido cerrada exitosamente`,
        duration: 3000
      });
      
      dispatch('closed');
    } catch (error) {
      notifications.add({
        type: 'error',
        title: 'Error al cerrar caja',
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
    formData.monto_declarado = event.detail;
  }

  function handleDenominacionesChange(event: CustomEvent<{ denominaciones: Record<string, number>; total: string }>) {
    denominacionesData = event.detail.denominaciones;
    if (useDenominaciones) {
      formData.monto_declarado = event.detail.total;
    }
  }

  function toggleDenominaciones() {
    useDenominaciones = !useDenominaciones;
    if (useDenominaciones) {
      // Reset denominaciones if switching to manual mode
      denominacionesData = {};
      formData.monto_declarado = '0.00';
    }
  }

  const formatCurrency = (amount: number, currency: string) => {
    if (currency === 'GTQ') {
      return `Q ${amount.toLocaleString('es-GT', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
    } else {
      return `$ ${amount.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
    }
  };

  const getDiferenciaClass = (diff: number) => {
    if (Math.abs(diff) < 0.01) return 'text-green-600';
    return diff > 0 ? 'text-blue-600' : 'text-red-600';
  };

  const getDiferenciaText = (diff: number) => {
    if (Math.abs(diff) < 0.01) return 'Sin diferencia';
    return diff > 0 ? 'Sobrante' : 'Faltante';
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
    class="bg-white rounded-xl shadow-2xl w-full max-w-4xl max-h-[90vh] overflow-hidden transform transition-all"
    on:click|stopPropagation
  >
    <!-- Header -->
    <div class="flex items-center justify-between p-6 border-b border-gray-200">
      <div class="flex items-center space-x-3">
        <div class="h-10 w-10 bg-gradient-to-br from-red-500 to-red-600 rounded-lg flex items-center justify-center">
          <Square class="h-5 w-5 text-white" />
        </div>
        <div>
          <h2 id="modal-title" class="text-xl font-semibold text-gray-900">Cerrar Caja</h2>
          <p class="text-sm text-gray-500">Cerrar la caja {caja.codigo} - {caja.nombre}</p>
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

    <div class="flex flex-col h-full max-h-[calc(90vh-80px)] overflow-hidden">
      <!-- Caja Info & Summary -->
      <div class="p-6 bg-gray-50 border-b">
        <div class="grid grid-cols-1 md:grid-cols-3 gap-6">
          <!-- Caja Info -->
          <div class="space-y-3">
            <h3 class="text-sm font-medium text-gray-700">Información de la caja</h3>
            <div class="space-y-2 text-sm">
              <div>
                <span class="text-gray-500">Código:</span>
                <span class="ml-2 font-medium text-gray-900">{caja.codigo}</span>
              </div>
              <div>
                <span class="text-gray-500">Moneda:</span>
                <span class="ml-2 font-medium text-gray-900">{caja.moneda}</span>
              </div>
              <div>
                <span class="text-gray-500">Correlativo:</span>
                <span class="ml-2 font-medium text-gray-900">{caja.correlativo_recibo}</span>
              </div>
            </div>
          </div>

          <!-- Saldo Expected -->
          <div class="space-y-3">
            <h3 class="text-sm font-medium text-gray-700">Saldo del sistema</h3>
            <div class="bg-white p-4 rounded-lg border">
              <div class="text-2xl font-bold text-gray-900">
                {formatCurrency(saldoEsperado, caja.moneda)}
              </div>
              <div class="text-sm text-gray-500">Saldo esperado en caja</div>
            </div>
          </div>

          <!-- Diferencia -->
          <div class="space-y-3">
            <h3 class="text-sm font-medium text-gray-700">Diferencia</h3>
            <div class="bg-white p-4 rounded-lg border">
              <div class="text-2xl font-bold {getDiferenciaClass(diferencia)}">
                {formatCurrency(Math.abs(diferencia), caja.moneda)}
              </div>
              <div class="text-sm {getDiferenciaClass(diferencia)}">
                {getDiferenciaText(diferencia)}
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- Scrollable Form Content -->
      <div class="flex-1 overflow-y-auto">
        <form on:submit|preventDefault={handleSubmit} class="p-6 space-y-6">
          <!-- Denominaciones Toggle -->
          <div class="flex items-center justify-between p-4 bg-blue-50 rounded-lg border border-blue-200">
            <div>
              <h3 class="text-sm font-medium text-blue-900">Conteo por denominaciones</h3>
              <p class="text-sm text-blue-700">Usa el conteo detallado de billetes y monedas</p>
            </div>
            <label class="relative inline-flex items-center cursor-pointer">
              <input
                type="checkbox"
                bind:checked={useDenominaciones}
                on:change={toggleDenominaciones}
                disabled={loading}
                class="sr-only"
              >
              <div class="w-11 h-6 bg-gray-200 peer-focus:outline-none peer-focus:ring-4 peer-focus:ring-blue-300 rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-gray-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-blue-600"></div>
            </label>
          </div>

          {#if useDenominaciones && caja.moneda === 'GTQ'}
            <!-- Denominaciones Input -->
            <DenominacionesInput
              bind:value={denominacionesData}
              label="Conteo de efectivo"
              disabled={loading}
              id="denominaciones"
              on:change={handleDenominacionesChange}
            />
          {:else}
            <!-- Manual Amount Input -->
            <CurrencyInput
              bind:value={formData.monto_declarado}
              label="Monto Declarado"
              placeholder={caja.moneda === 'GTQ' ? 'Q 0.00' : '$ 0.00'}
              disabled={loading}
              error={errors.monto_declarado}
              id="monto_declarado"
              required={true}
              on:change={handleMontoChange}
            />
          {/if}

          {#if hasDiferencia}
            <!-- Diferencia Alert -->
            <div class="bg-amber-50 border border-amber-200 rounded-lg p-4">
              <div class="flex">
                <div class="flex-shrink-0">
                  <AlertTriangle class="h-5 w-5 text-amber-400" />
                </div>
                <div class="ml-3">
                  <h3 class="text-sm font-medium text-amber-800">
                    Diferencia detectada
                  </h3>
                  <div class="mt-2 text-sm text-amber-700">
                    <p>
                      Hay una diferencia de <strong>{formatCurrency(Math.abs(diferencia), caja.moneda)}</strong> 
                      ({getDiferenciaText(diferencia).toLowerCase()}). Por favor verifica el conteo y agrega observaciones sobre esta diferencia.
                    </p>
                  </div>
                </div>
              </div>
            </div>
          {/if}

          <!-- Observaciones -->
          <div>
            <label for="observaciones" class="block text-sm font-medium text-gray-700 mb-2">
              <FileText class="h-4 w-4 inline mr-1" />
              Observaciones {hasDiferencia ? '(Requeridas por diferencia)' : ''}
            </label>
            <textarea
              id="observaciones"
              bind:value={formData.observaciones}
              rows="4"
              placeholder={hasDiferencia 
                ? 'Explica la razón de la diferencia encontrada...' 
                : 'Observaciones sobre el cierre de caja...'}
              disabled={loading}
              required={hasDiferencia}
              class="block w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-red-500 focus:border-red-500 disabled:opacity-50 disabled:bg-gray-50 resize-none"
              class:border-red-300={hasDiferencia && !formData.observaciones}
            ></textarea>
            {#if hasDiferencia && !formData.observaciones}
              <p class="mt-1 text-sm text-red-600">Las observaciones son obligatorias cuando hay diferencias</p>
            {/if}
          </div>
        </form>
      </div>

      <!-- Fixed Footer -->
      <div class="p-6 bg-gray-50 border-t">
        <div class="flex justify-end space-x-3">
          <button
            type="button"
            on:click={handleClose}
            disabled={loading}
            class="px-4 py-2 text-sm font-medium text-gray-700 bg-white border border-gray-300 rounded-lg hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-red-500 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
          >
            Cancelar
          </button>
          <button
            type="button"
            on:click={handleSubmit}
            disabled={loading || (hasDiferencia && !formData.observaciones)}
            class="px-4 py-2 text-sm font-medium text-white bg-gradient-to-r from-red-600 to-red-700 rounded-lg hover:from-red-700 hover:to-red-800 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-red-500 disabled:opacity-50 disabled:cursor-not-allowed transition-all flex items-center space-x-2"
          >
            {#if loading}
              <LoadingSpinner />
              <span>Cerrando...</span>
            {:else}
              <Square class="h-4 w-4" />
              <span>Cerrar Caja</span>
            {/if}
          </button>
        </div>
      </div>
    </div>
  </div>
</div>

<style>
  /* Custom scrollbar for the form content */
  .overflow-y-auto::-webkit-scrollbar {
    width: 6px;
  }
  
  .overflow-y-auto::-webkit-scrollbar-track {
    background: #f1f1f1;
    border-radius: 3px;
  }
  
  .overflow-y-auto::-webkit-scrollbar-thumb {
    background: #c1c1c1;
    border-radius: 3px;
  }
  
  .overflow-y-auto::-webkit-scrollbar-thumb:hover {
    background: #a8a8a8;
  }
</style>