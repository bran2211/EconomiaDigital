<script lang="ts">
  import { createEventDispatcher } from 'svelte';
  import { X, TrendingUp, TrendingDown, FileText, CreditCard, Building } from 'lucide-svelte';
  import { cuentasBancariasAPI, type CuentaBancaria, type MovimientoCuentaRequest } from '../lib/api/cuentasBancarias';
  import { notifications } from '../lib/stores/notifications';
  import CurrencyInput from './shared/CurrencyInput.svelte';
  import LoadingSpinner from './LoadingSpinner.svelte';

  export let cuenta: CuentaBancaria;

  const dispatch = createEventDispatcher();

  let loading = false;

  // Form data
  let formData: MovimientoCuentaRequest = {
    tipo: 'deposito',
    monto: '0.00',
    descripcion: '',
    fecha_valor: new Date().toISOString().split('T')[0],
    referencia: '',
    cuenta_destino_id: undefined
  };

  // Validation errors
  let errors: Record<string, string> = {};

  const tipoOptions = [
    { value: 'deposito', label: 'Depósito', icon: TrendingUp, color: 'text-green-600', description: 'Ingreso de fondos a la cuenta' },
    { value: 'retiro', label: 'Retiro', icon: TrendingDown, color: 'text-red-600', description: 'Salida de fondos de la cuenta' },
    { value: 'transferencia_interna', label: 'Transferencia Interna', icon: TrendingUp, color: 'text-blue-600', description: 'Transferencia entre cuentas propias' },
    { value: 'cargo', label: 'Cargo', icon: TrendingDown, color: 'text-orange-600', description: 'Cargo por servicios bancarios' },
    { value: 'abono', label: 'Abono', icon: TrendingUp, color: 'text-purple-600', description: 'Abono de intereses o bonificaciones' },
    { value: 'ajuste', label: 'Ajuste', icon: TrendingUp, color: 'text-gray-600', description: 'Ajuste contable o corrección' }
  ];

  function validateForm() {
    errors = {};

    // Tipo validation
    if (!formData.tipo || !tipoOptions.find(opt => opt.value === formData.tipo)) {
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

    // Descripción validation
    if (!formData.descripcion) {
      errors.descripcion = 'La descripción es obligatoria';
    } else if (formData.descripcion.length < 5) {
      errors.descripcion = 'La descripción debe tener al menos 5 caracteres';
    }

    // Fecha valor validation
    if (!formData.fecha_valor) {
      errors.fecha_valor = 'La fecha valor es obligatoria';
    } else {
      const fechaValor = new Date(formData.fecha_valor);
      const hoy = new Date();
      hoy.setHours(0, 0, 0, 0);
      
      if (fechaValor > hoy) {
        errors.fecha_valor = 'La fecha valor no puede ser futura';
      }
    }

    // Transfer validation
    if (formData.tipo === 'transferencia_interna' && !formData.cuenta_destino_id) {
      errors.cuenta_destino_id = 'Debe seleccionar una cuenta destino para transferencias';
    }

    return Object.keys(errors).length === 0;
  }

  async function handleSubmit() {
    if (!validateForm()) {
      return;
    }

    loading = true;
    try {
      await cuentasBancariasAPI.registrarMovimiento(cuenta.id, formData);
      
      const tipoLabel = tipoOptions.find(opt => opt.value === formData.tipo)?.label || formData.tipo;
      const montoText = formatCurrency(parseFloat(formData.monto), cuenta.moneda);
      
      notifications.add({
        type: 'success',
        title: 'Movimiento registrado',
        message: `Se registró un ${tipoLabel.toLowerCase()} de ${montoText} en la cuenta ${cuenta.numero_cuenta}`,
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

  // Get selected tipo info
  $: selectedTipo = tipoOptions.find(opt => opt.value === formData.tipo);
  $: isDebit = ['retiro', 'cargo', 'transferencia_interna'].includes(formData.tipo);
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
    class="bg-white rounded-xl shadow-2xl w-full max-w-2xl transform transition-all max-h-[90vh] overflow-y-auto"
    on:click|stopPropagation
  >
    <!-- Header -->
    <div class="flex items-center justify-between p-6 border-b border-gray-200 sticky top-0 bg-white">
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
          <p class="text-sm text-gray-500">Cuenta {cuenta.numero_cuenta} - {cuenta.banco}</p>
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

    <!-- Cuenta Info -->
    <div class="p-6 bg-gray-50 border-b">
      <div class="grid grid-cols-1 md:grid-cols-3 gap-4 text-sm">
        <div>
          <span class="text-gray-500">Saldo actual:</span>
          <span class="ml-2 font-medium text-gray-900">
            {formatCurrency(parseFloat(cuenta.saldo_actual), cuenta.moneda)}
          </span>
        </div>
        <div>
          <span class="text-gray-500">Titular:</span>
          <span class="ml-2 font-medium text-gray-900">{cuenta.titular}</span>
        </div>
        <div>
          <span class="text-gray-500">Tipo / Moneda:</span>
          <span class="ml-2 font-medium text-gray-900">{cuenta.tipo} - {cuenta.moneda}</span>
        </div>
      </div>
    </div>

    <!-- Form -->
    <form on:submit|preventDefault={handleSubmit} class="p-6 space-y-6">
      <!-- Tipo de Movimiento -->
      <div>
        <label class="block text-sm font-medium text-gray-700 mb-3">
          Tipo de Movimiento <span class="text-red-500">*</span>
        </label>
        <div class="grid grid-cols-1 md:grid-cols-2 gap-3">
          {#each tipoOptions as option}
            <label class="relative cursor-pointer">
              <input
                type="radio"
                bind:group={formData.tipo}
                value={option.value}
                disabled={loading}
                class="sr-only"
              />
              <div class="flex items-start p-4 border-2 rounded-lg transition-all
                          {formData.tipo === option.value 
                            ? 'border-blue-500 bg-blue-50' 
                            : 'border-gray-300 hover:border-gray-400'}
                          {loading ? 'opacity-50 cursor-not-allowed' : ''}">
                <svelte:component this={option.icon} class="h-5 w-5 mr-3 mt-0.5 {option.color}" />
                <div class="flex-1">
                  <div class="font-medium text-gray-900">{option.label}</div>
                  <div class="text-xs text-gray-500 mt-1">{option.description}</div>
                </div>
              </div>
            </label>
          {/each}
        </div>
        {#if errors.tipo}
          <p class="mt-1 text-sm text-red-600">{errors.tipo}</p>
        {/if}
      </div>

      <div class="grid grid-cols-1 md:grid-cols-2 gap-6">
        <!-- Monto -->
        <div>
          <CurrencyInput
            bind:value={formData.monto}
            label="Monto"
            placeholder={cuenta.moneda === 'GTQ' ? 'Q 0.00' : '$ 0.00'}
            disabled={loading}
            error={errors.monto}
            id="monto"
            required={true}
            on:change={handleMontoChange}
          />
        </div>

        <!-- Fecha Valor -->
        <div>
          <label for="fecha_valor" class="block text-sm font-medium text-gray-700 mb-2">
            Fecha Valor <span class="text-red-500">*</span>
          </label>
          <input
            id="fecha_valor"
            bind:value={formData.fecha_valor}
            type="date"
            max={new Date().toISOString().split('T')[0]}
            disabled={loading}
            class="block w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 disabled:opacity-50 disabled:bg-gray-50"
            class:border-red-300={errors.fecha_valor}
            class:focus:ring-red-500={errors.fecha_valor}
            class:focus:border-red-500={errors.fecha_valor}
          />
          {#if errors.fecha_valor}
            <p class="mt-1 text-sm text-red-600">{errors.fecha_valor}</p>
          {/if}
        </div>
      </div>

      <!-- Cuenta Destino (only for transfers) -->
      {#if formData.tipo === 'transferencia_interna'}
        <div>
          <label for="cuenta_destino_id" class="block text-sm font-medium text-gray-700 mb-2">
            <Building class="h-4 w-4 inline mr-1" />
            Cuenta Destino <span class="text-red-500">*</span>
          </label>
          <select
            id="cuenta_destino_id"
            bind:value={formData.cuenta_destino_id}
            disabled={loading}
            class="block w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 disabled:opacity-50 disabled:bg-gray-50"
            class:border-red-300={errors.cuenta_destino_id}
            class:focus:ring-red-500={errors.cuenta_destino_id}
            class:focus:border-red-500={errors.cuenta_destino_id}
          >
            <option value={undefined}>Selecciona una cuenta destino</option>
            <!-- TODO: Load other accounts from API -->
            <option value={999}>Cuenta Ejemplo - 123456789</option>
          </select>
          {#if errors.cuenta_destino_id}
            <p class="mt-1 text-sm text-red-600">{errors.cuenta_destino_id}</p>
          {/if}
        </div>
      {/if}

      <!-- Descripción -->
      <div>
        <label for="descripcion" class="block text-sm font-medium text-gray-700 mb-2">
          <FileText class="h-4 w-4 inline mr-1" />
          Descripción <span class="text-red-500">*</span>
        </label>
        <textarea
          id="descripcion"
          bind:value={formData.descripcion}
          rows="3"
          placeholder="Describe el motivo del movimiento..."
          disabled={loading}
          class="block w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 disabled:opacity-50 disabled:bg-gray-50 resize-none"
          class:border-red-300={errors.descripcion}
          class:focus:ring-red-500={errors.descripcion}
          class:focus:border-red-500={errors.descripcion}
        ></textarea>
        {#if errors.descripcion}
          <p class="mt-1 text-sm text-red-600">{errors.descripcion}</p>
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
          placeholder="Número de documento, cheque, transferencia, etc."
          disabled={loading}
          class="block w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 disabled:opacity-50 disabled:bg-gray-50"
        />
      </div>

      <!-- Warning for debit movements -->
      {#if isDebit}
        <div class="bg-amber-50 border border-amber-200 rounded-lg p-4">
          <div class="flex">
            <div class="flex-shrink-0">
              <svg class="h-5 w-5 text-amber-400" fill="currentColor" viewBox="0 0 20 20">
                <path fill-rule="evenodd" d="M8.257 3.099c.765-1.36 2.722-1.36 3.486 0l5.58 9.92c.75 1.334-.213 2.98-1.742 2.98H4.42c-1.53 0-2.493-1.646-1.743-2.98l5.58-9.92zM11 13a1 1 0 11-2 0 1 1 0 012 0zm-1-8a1 1 0 00-1 1v3a1 1 0 002 0V6a1 1 0 00-1-1z" clip-rule="evenodd" />
              </svg>
            </div>
            <div class="ml-3">
              <h3 class="text-sm font-medium text-amber-800">
                {selectedTipo?.label}
              </h3>
              <div class="mt-2 text-sm text-amber-700">
                <p>Este movimiento reducirá el saldo de la cuenta. Verifica que el monto y los detalles sean correctos.</p>
              </div>
            </div>
          </div>
        </div>
      {/if}

      <!-- Actions -->
      <div class="flex justify-end space-x-3 pt-4 sticky bottom-0 bg-white border-t border-gray-200 -mx-6 px-6 py-4">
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