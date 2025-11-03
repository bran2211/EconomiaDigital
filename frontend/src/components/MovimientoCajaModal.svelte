<script lang="ts">
  import { createEventDispatcher } from 'svelte';
  import { X, TrendingUp, TrendingDown, FileText, Tag, CreditCard } from 'lucide-svelte';
  import { cajasAPI, type Caja, type CajaMovimientoRequest } from '../lib/api/cajas';
  import { notifications } from '../lib/stores/notifications';
  import CurrencyInput from './shared/CurrencyInput.svelte';
  import LoadingSpinner from './LoadingSpinner.svelte';

  export let caja: Caja;

  const dispatch = createEventDispatcher();

  let loading = false;

  // Form data
  let formData: CajaMovimientoRequest = {
    tipo: 'ingreso',
    monto: '0.00',
    concepto: '',
    origen: 'otros',
    referencia: ''
  };

  // Validation errors
  let errors: Record<string, string> = {};

  const tipoOptions = [
    { value: 'ingreso', label: 'Ingreso', icon: TrendingUp, color: 'text-green-600' },
    { value: 'egreso', label: 'Egreso', icon: TrendingDown, color: 'text-red-600' }
  ];

  const origenOptions = [
    { value: 'venta', label: 'Venta' },
    { value: 'devolucion', label: 'Devolución' },
    { value: 'ajuste', label: 'Ajuste' },
    { value: 'otros', label: 'Otros' }
  ];

  function validateForm() {
    errors = {};

    // Tipo validation
    if (!formData.tipo || !['ingreso', 'egreso'].includes(formData.tipo)) {
      errors.tipo = 'Debe seleccionar un tipo válido';
    }

    // Monto validation
    if (!formData.monto) {
      errors.monto = 'El monto es obligatorio';
    } else {
      const monto = parseFloat(formData.monto);
      if (isNaN(monto) || monto <= 0) {
        errors.monto = 'El monto debe ser un número positivo';
      }
    }

    // Concepto validation
    if (!formData.concepto) {
      errors.concepto = 'El concepto es obligatorio';
    } else if (formData.concepto.length < 5) {
      errors.concepto = 'El concepto debe tener al menos 5 caracteres';
    }

    // Origen validation
    if (!formData.origen || !['venta', 'devolucion', 'ajuste', 'otros'].includes(formData.origen)) {
      errors.origen = 'Debe seleccionar un origen válido';
    }

    return Object.keys(errors).length === 0;
  }

  async function handleSubmit() {
    if (!validateForm()) {
      return;
    }

    loading = true;
    try {
      await cajasAPI.registrarMovimiento(caja.id, formData);
      
      const tipoText = formData.tipo === 'ingreso' ? 'ingreso' : 'egreso';
      const montoText = formatCurrency(parseFloat(formData.monto), caja.moneda);
      
      notifications.add({
        type: 'success',
        title: 'Movimiento registrado',
        message: `Se registró un ${tipoText} de ${montoText} en la caja ${caja.codigo}`,
        duration: 3000
      });
      
      dispatch('registered');
    } catch (error) {
      notifications.add({
        type: 'error',
        title: 'Error al registrar movimiento',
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

  // Get icon and color for selected tipo
  $: selectedTipo = tipoOptions.find(opt => opt.value === formData.tipo);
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
        <div class="h-10 w-10 bg-gradient-to-br from-blue-500 to-blue-600 rounded-lg flex items-center justify-center">
          {#if selectedTipo}
            <svelte:component this={selectedTipo.icon} class="h-5 w-5 text-white" />
          {:else}
            <TrendingUp class="h-5 w-5 text-white" />
          {/if}
        </div>
        <div>
          <h2 id="modal-title" class="text-xl font-semibold text-gray-900">Registrar Movimiento</h2>
          <p class="text-sm text-gray-500">Caja {caja.codigo} - {caja.nombre}</p>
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
          <span class="text-gray-500">Saldo actual:</span>
          <span class="ml-2 font-medium text-gray-900">
            {formatCurrency(parseFloat(caja.saldo_actual), caja.moneda)}
          </span>
        </div>
        <div>
          <span class="text-gray-500">Moneda:</span>
          <span class="ml-2 font-medium text-gray-900">{caja.moneda}</span>
        </div>
      </div>
    </div>

    <!-- Form -->
    <form on:submit|preventDefault={handleSubmit} class="p-6 space-y-4">
      <!-- Tipo de Movimiento -->
      <div>
        <label class="block text-sm font-medium text-gray-700 mb-3">
          Tipo de Movimiento <span class="text-red-500">*</span>
        </label>
        <div class="grid grid-cols-2 gap-3">
          {#each tipoOptions as option}
            <label class="relative cursor-pointer">
              <input
                type="radio"
                bind:group={formData.tipo}
                value={option.value}
                disabled={loading}
                class="sr-only"
              />
              <div class="flex items-center justify-center p-4 border-2 rounded-lg transition-all
                          {formData.tipo === option.value 
                            ? 'border-blue-500 bg-blue-50 text-blue-700' 
                            : 'border-gray-300 hover:border-gray-400 text-gray-700'}
                          {loading ? 'opacity-50 cursor-not-allowed' : ''}">
                <svelte:component this={option.icon} class="h-5 w-5 mr-2 {option.color}" />
                <span class="font-medium">{option.label}</span>
              </div>
            </label>
          {/each}
        </div>
        {#if errors.tipo}
          <p class="mt-1 text-sm text-red-600">{errors.tipo}</p>
        {/if}
      </div>

      <!-- Monto -->
      <CurrencyInput
        bind:value={formData.monto}
        label="Monto"
        placeholder={caja.moneda === 'GTQ' ? 'Q 0.00' : '$ 0.00'}
        disabled={loading}
        error={errors.monto}
        id="monto"
        required={true}
        on:change={handleMontoChange}
      />

      <!-- Origen -->
      <div>
        <label for="origen" class="block text-sm font-medium text-gray-700 mb-2">
          <Tag class="h-4 w-4 inline mr-1" />
          Origen <span class="text-red-500">*</span>
        </label>
        <select
          id="origen"
          bind:value={formData.origen}
          disabled={loading}
          class="block w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 disabled:opacity-50 disabled:bg-gray-50"
          class:border-red-300={errors.origen}
          class:focus:ring-red-500={errors.origen}
          class:focus:border-red-500={errors.origen}
        >
          {#each origenOptions as option}
            <option value={option.value}>{option.label}</option>
          {/each}
        </select>
        {#if errors.origen}
          <p class="mt-1 text-sm text-red-600">{errors.origen}</p>
        {/if}
      </div>

      <!-- Concepto -->
      <div>
        <label for="concepto" class="block text-sm font-medium text-gray-700 mb-2">
          <FileText class="h-4 w-4 inline mr-1" />
          Concepto <span class="text-red-500">*</span>
        </label>
        <textarea
          id="concepto"
          bind:value={formData.concepto}
          rows="3"
          placeholder="Describe el motivo del movimiento..."
          disabled={loading}
          class="block w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 disabled:opacity-50 disabled:bg-gray-50 resize-none"
          class:border-red-300={errors.concepto}
          class:focus:ring-red-500={errors.concepto}
          class:focus:border-red-500={errors.concepto}
        ></textarea>
        {#if errors.concepto}
          <p class="mt-1 text-sm text-red-600">{errors.concepto}</p>
        {/if}
      </div>

      <!-- Referencia -->
      <div>
        <label for="referencia" class="block text-sm font-medium text-gray-700 mb-2">
          <CreditCard class="h-4 w-4 inline mr-1" />
          Referencia (Opcional)
        </label>
        <input
          id="referencia"
          bind:value={formData.referencia}
          type="text"
          placeholder="Número de documento, factura, etc."
          disabled={loading}
          class="block w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 disabled:opacity-50 disabled:bg-gray-50"
        />
      </div>

      <!-- Warning for egreso -->
      {#if formData.tipo === 'egreso'}
        <div class="bg-amber-50 border border-amber-200 rounded-lg p-4">
          <div class="flex">
            <div class="flex-shrink-0">
              <svg class="h-5 w-5 text-amber-400" fill="currentColor" viewBox="0 0 20 20">
                <path fill-rule="evenodd" d="M8.257 3.099c.765-1.36 2.722-1.36 3.486 0l5.58 9.92c.75 1.334-.213 2.98-1.742 2.98H4.42c-1.53 0-2.493-1.646-1.743-2.98l5.58-9.92zM11 13a1 1 0 11-2 0 1 1 0 012 0zm-1-8a1 1 0 00-1 1v3a1 1 0 002 0V6a1 1 0 00-1-1z" clip-rule="evenodd" />
              </svg>
            </div>
            <div class="ml-3">
              <h3 class="text-sm font-medium text-amber-800">
                Egreso de caja
              </h3>
              <div class="mt-2 text-sm text-amber-700">
                <p>Este movimiento reducirá el saldo de la caja. Verifica que el monto y concepto sean correctos.</p>
              </div>
            </div>
          </div>
        </div>
      {/if}

      <!-- Actions -->
      <div class="flex justify-end space-x-3 pt-4">
        <button
          type="button"
          on:click={handleClose}
          disabled={loading}
          class="px-4 py-2 text-sm font-medium text-gray-700 bg-white border border-gray-300 rounded-lg hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
        >
          Cancelar
        </button>
        <button
          type="submit"
          disabled={loading}
          class="px-4 py-2 text-sm font-medium text-white bg-gradient-to-r from-blue-600 to-blue-700 rounded-lg hover:from-blue-700 hover:to-blue-800 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500 disabled:opacity-50 disabled:cursor-not-allowed transition-all flex items-center space-x-2"
        >
          {#if loading}
            <LoadingSpinner />
            <span>Registrando...</span>
          {:else if selectedTipo}
            <svelte:component this={selectedTipo.icon} class="h-4 w-4" />
            <span>Registrar {selectedTipo.label}</span>
          {:else}
            <span>Registrar Movimiento</span>
          {/if}
        </button>
      </div>
    </form>
  </div>
</div>