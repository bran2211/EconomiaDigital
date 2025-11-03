<script lang="ts">
  import { createEventDispatcher, onMount } from 'svelte';
  import { X, RotateCcw, ArrowRight, DollarSign, FileText } from 'lucide-svelte';
  import { cajasAPI, type Caja, type CajaTransferenciaRequest } from '../lib/api/cajas';
  import { notifications } from '../lib/stores/notifications';
  import CurrencyInput from './shared/CurrencyInput.svelte';
  import LoadingSpinner from './LoadingSpinner.svelte';

  export let cajaOrigen: Caja;

  const dispatch = createEventDispatcher();

  let loading = false;
  let loadingDestinos = false;
  let cajasDestino: Caja[] = [];

  // Form data
  let formData: CajaTransferenciaRequest = {
    caja_origen_id: cajaOrigen.id,
    caja_destino_id: 0,
    monto: '0.00',
    observaciones: ''
  };

  // Validation errors
  let errors: Record<string, string> = {};

  function validateForm() {
    errors = {};

    // Caja destino validation
    if (!formData.caja_destino_id || formData.caja_destino_id <= 0) {
      errors.caja_destino_id = 'Debe seleccionar una caja destino';
    } else if (formData.caja_destino_id === cajaOrigen.id) {
      errors.caja_destino_id = 'La caja destino debe ser diferente a la caja origen';
    }

    // Monto validation
    if (!formData.monto) {
      errors.monto = 'El monto es obligatorio';
    } else {
      const monto = parseFloat(formData.monto);
      if (isNaN(monto) || monto <= 0) {
        errors.monto = 'El monto debe ser un número positivo';
      } else if (monto > parseFloat(cajaOrigen.saldo_actual)) {
        errors.monto = 'El monto no puede ser mayor al saldo disponible';
      }
    }

    return Object.keys(errors).length === 0;
  }

  async function loadCajasDestino() {
    loadingDestinos = true;
    try {
      const response = await cajasAPI.getCajas({
        estado: 'abierta',
        activa: true,
        moneda: cajaOrigen.moneda, // Solo cajas de la misma moneda
        limit: 100 // Get all available open boxes
      });
      
      // Filter out the current caja
      cajasDestino = response.cajas.filter(caja => caja.id !== cajaOrigen.id);
    } catch (error) {
      notifications.add({
        type: 'error',
        title: 'Error',
        message: 'Error al cargar cajas destino disponibles',
        duration: 5000
      });
    } finally {
      loadingDestinos = false;
    }
  }

  async function handleSubmit() {
    if (!validateForm()) {
      return;
    }

    loading = true;
    try {
      await cajasAPI.transferir(formData);
      
      const cajaDestino = cajasDestino.find(c => c.id === formData.caja_destino_id);
      const montoText = formatCurrency(parseFloat(formData.monto), cajaOrigen.moneda);
      
      notifications.add({
        type: 'success',
        title: 'Transferencia realizada',
        message: `Se transfirió ${montoText} de ${cajaOrigen.codigo} a ${cajaDestino?.codigo}`,
        duration: 3000
      });
      
      dispatch('transferred');
    } catch (error) {
      notifications.add({
        type: 'error',
        title: 'Error en transferencia',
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
    formData.monto = event.detail;
  }

  const formatCurrency = (amount: number, currency: string) => {
    if (currency === 'GTQ') {
      return `Q ${amount.toLocaleString('es-GT', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
    } else {
      return `$ ${amount.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
    }
  };

  // Get selected caja destino
  $: cajaDestinoSeleccionada = cajasDestino.find(c => c.id === formData.caja_destino_id);

  onMount(() => {
    loadCajasDestino();
  });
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
    class="bg-white rounded-xl shadow-2xl w-full max-w-2xl transform transition-all"
    on:click|stopPropagation
  >
    <!-- Header -->
    <div class="flex items-center justify-between p-6 border-b border-gray-200">
      <div class="flex items-center space-x-3">
        <div class="h-10 w-10 bg-gradient-to-br from-purple-500 to-purple-600 rounded-lg flex items-center justify-center">
          <RotateCcw class="h-5 w-5 text-white" />
        </div>
        <div>
          <h2 id="modal-title" class="text-xl font-semibold text-gray-900">Transferencia entre Cajas</h2>
          <p class="text-sm text-gray-500">Transferir dinero entre cajas abiertas</p>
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

    <!-- Transfer Flow Visual -->
    <div class="p-6 bg-gray-50 border-b">
      <div class="flex items-center justify-center space-x-4">
        <!-- Caja Origen -->
        <div class="flex-1 bg-white p-4 rounded-lg border shadow-sm">
          <div class="text-center">
            <div class="h-12 w-12 bg-gradient-to-br from-blue-500 to-blue-600 rounded-lg flex items-center justify-center mx-auto mb-2">
              <DollarSign class="h-6 w-6 text-white" />
            </div>
            <h3 class="font-medium text-gray-900">Caja Origen</h3>
            <p class="text-sm text-gray-600">{cajaOrigen.codigo} - {cajaOrigen.nombre}</p>
            <p class="text-sm font-medium text-blue-600">
              {formatCurrency(parseFloat(cajaOrigen.saldo_actual), cajaOrigen.moneda)}
            </p>
          </div>
        </div>

        <!-- Arrow -->
        <div class="flex-shrink-0">
          <ArrowRight class="h-6 w-6 text-gray-400" />
        </div>

        <!-- Caja Destino -->
        <div class="flex-1 bg-white p-4 rounded-lg border shadow-sm">
          <div class="text-center">
            <div class="h-12 w-12 bg-gradient-to-br from-green-500 to-green-600 rounded-lg flex items-center justify-center mx-auto mb-2">
              <DollarSign class="h-6 w-6 text-white" />
            </div>
            <h3 class="font-medium text-gray-900">Caja Destino</h3>
            {#if cajaDestinoSeleccionada}
              <p class="text-sm text-gray-600">{cajaDestinoSeleccionada.codigo} - {cajaDestinoSeleccionada.nombre}</p>
              <p class="text-sm font-medium text-green-600">
                {formatCurrency(parseFloat(cajaDestinoSeleccionada.saldo_actual), cajaDestinoSeleccionada.moneda)}
              </p>
            {:else}
              <p class="text-sm text-gray-500">Selecciona una caja</p>
              <p class="text-sm text-gray-400">---</p>
            {/if}
          </div>
        </div>
      </div>
    </div>

    <!-- Form -->
    <form on:submit|preventDefault={handleSubmit} class="p-6 space-y-4">
      <!-- Caja Destino -->
      <div>
        <label for="caja_destino" class="block text-sm font-medium text-gray-700 mb-2">
          Caja Destino <span class="text-red-500">*</span>
        </label>
        {#if loadingDestinos}
          <div class="flex items-center justify-center py-4">
            <LoadingSpinner />
            <span class="ml-2 text-sm text-gray-500">Cargando cajas disponibles...</span>
          </div>
        {:else if cajasDestino.length === 0}
          <div class="bg-yellow-50 border border-yellow-200 rounded-lg p-4">
            <p class="text-sm text-yellow-800">
              No hay cajas abiertas disponibles para transferencia de moneda {cajaOrigen.moneda}.
              Para realizar una transferencia, debe haber al menos una caja abierta de la misma moneda.
            </p>
          </div>
        {:else}
          <select
            id="caja_destino"
            bind:value={formData.caja_destino_id}
            disabled={loading}
            class="block w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-purple-500 focus:border-purple-500 disabled:opacity-50 disabled:bg-gray-50"
            class:border-red-300={errors.caja_destino_id}
            class:focus:ring-red-500={errors.caja_destino_id}
            class:focus:border-red-500={errors.caja_destino_id}
          >
            <option value={0}>Selecciona una caja destino</option>
            {#each cajasDestino as caja}
              <option value={caja.id}>
                {caja.codigo} - {caja.nombre} ({formatCurrency(parseFloat(caja.saldo_actual), caja.moneda)})
              </option>
            {/each}
          </select>
          {#if errors.caja_destino_id}
            <p class="mt-1 text-sm text-red-600">{errors.caja_destino_id}</p>
          {/if}
        {/if}
      </div>

      <!-- Monto -->
      {#if cajasDestino.length > 0}
        <CurrencyInput
          bind:value={formData.monto}
          label="Monto a Transferir"
          placeholder={cajaOrigen.moneda === 'GTQ' ? 'Q 0.00' : '$ 0.00'}
          disabled={loading}
          error={errors.monto}
          id="monto"
          required={true}
          max={cajaOrigen.saldo_actual}
          on:change={handleMontoChange}
        />

        <!-- Available balance info -->
        <div class="bg-blue-50 border border-blue-200 rounded-lg p-3">
          <p class="text-sm text-blue-800">
            <strong>Saldo disponible:</strong> {formatCurrency(parseFloat(cajaOrigen.saldo_actual), cajaOrigen.moneda)}
          </p>
        </div>
      {/if}

      <!-- Observaciones -->
      {#if cajasDestino.length > 0}
        <div>
          <label for="observaciones" class="block text-sm font-medium text-gray-700 mb-2">
            <FileText class="h-4 w-4 inline mr-1" />
            Observaciones
          </label>
          <textarea
            id="observaciones"
            bind:value={formData.observaciones}
            rows="3"
            placeholder="Motivo o detalles de la transferencia..."
            disabled={loading}
            class="block w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-purple-500 focus:border-purple-500 disabled:opacity-50 disabled:bg-gray-50 resize-none"
          ></textarea>
        </div>
      {/if}

      <!-- Actions -->
      <div class="flex justify-end space-x-3 pt-4">
        <button
          type="button"
          on:click={handleClose}
          disabled={loading}
          class="px-4 py-2 text-sm font-medium text-gray-700 bg-white border border-gray-300 rounded-lg hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-purple-500 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
        >
          Cancelar
        </button>
        {#if cajasDestino.length > 0}
          <button
            type="submit"
            disabled={loading || formData.caja_destino_id === 0}
            class="px-4 py-2 text-sm font-medium text-white bg-gradient-to-r from-purple-600 to-purple-700 rounded-lg hover:from-purple-700 hover:to-purple-800 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-purple-500 disabled:opacity-50 disabled:cursor-not-allowed transition-all flex items-center space-x-2"
          >
            {#if loading}
              <LoadingSpinner />
              <span>Transfiriendo...</span>
            {:else}
              <RotateCcw class="h-4 w-4" />
              <span>Transferir</span>
            {/if}
          </button>
        {/if}
      </div>
    </form>
  </div>
</div>