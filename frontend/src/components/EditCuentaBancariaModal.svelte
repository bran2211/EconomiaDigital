<script lang="ts">
  import { createEventDispatcher } from 'svelte';
  import { X, CreditCard, Building, User, MapPin } from 'lucide-svelte';
  import { cuentasBancariasAPI, type CuentaBancaria, type CuentaBancariaUpdate } from '../lib/api/cuentasBancarias';
  import { notifications } from '../lib/stores/notifications';
  import LoadingSpinner from './LoadingSpinner.svelte';

  export let cuenta: CuentaBancaria;

  const dispatch = createEventDispatcher();

  let loading = false;

  // Form data
  let formData: CuentaBancariaUpdate = {
    banco: cuenta.banco,
    numero_cuenta: cuenta.numero_cuenta,
    tipo: cuenta.tipo,
    titular: cuenta.titular,
    moneda: cuenta.moneda,
    sucursal_id: cuenta.sucursal_id,
    observaciones: cuenta.observaciones || ''
  };

  // Validation errors
  let errors: Record<string, string> = {};

  const tipoOptions = [
    { value: 'monetaria', label: 'Cuenta Monetaria' },
    { value: 'ahorro', label: 'Cuenta de Ahorro' },
    { value: 'cheques', label: 'Cuenta de Cheques' }
  ];

  const monedaOptions = [
    { value: 'GTQ', label: 'Quetzales (GTQ)' },
    { value: 'USD', label: 'Dólares (USD)' }
  ];

  const bancosComunes = [
    'Banrural',
    'Banco Industrial',
    'Banco G&T Continental',
    'BAC Credomatic',
    'Bantrab',
    'Banco Agromercantil',
    'Banco Inmobiliario',
    'Vivibanco',
    'Banco Internacional',
    'Banco de Antigua'
  ];

  function validateForm() {
    errors = {};

    // Banco validation
    if (!formData.banco) {
      errors.banco = 'El banco es obligatorio';
    } else if (formData.banco.length < 3) {
      errors.banco = 'El nombre del banco debe tener al menos 3 caracteres';
    }

    // Número cuenta validation
    if (!formData.numero_cuenta) {
      errors.numero_cuenta = 'El número de cuenta es obligatorio';
    } else if (formData.numero_cuenta.length < 8) {
      errors.numero_cuenta = 'El número de cuenta debe tener al menos 8 caracteres';
    } else if (!/^[0-9-]+$/.test(formData.numero_cuenta)) {
      errors.numero_cuenta = 'El número de cuenta solo puede contener números y guiones';
    }

    // Titular validation
    if (!formData.titular) {
      errors.titular = 'El titular es obligatorio';
    } else if (formData.titular.length < 3) {
      errors.titular = 'El nombre del titular debe tener al menos 3 caracteres';
    }

    // Sucursal validation (optional)
    if (formData.sucursal_id && formData.sucursal_id <= 0) {
      errors.sucursal_id = 'Debe seleccionar una sucursal válida';
    }

    return Object.keys(errors).length === 0;
  }

  async function handleSubmit() {
    if (!validateForm()) {
      return;
    }

    loading = true;
    try {
      await cuentasBancariasAPI.updateCuenta(cuenta.id, formData);
      
      notifications.add({
        type: 'success',
        title: 'Cuenta actualizada',
        message: `La cuenta ${formData.numero_cuenta} ha sido actualizada exitosamente`,
        duration: 3000
      });
      
      dispatch('updated');
    } catch (error) {
      notifications.add({
        type: 'error',
        title: 'Error al actualizar cuenta',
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

  function selectBanco(banco: string) {
    formData.banco = banco;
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
    class="bg-white rounded-xl shadow-2xl w-full max-w-2xl transform transition-all max-h-[90vh] overflow-y-auto"
    on:click|stopPropagation
  >
    <!-- Header -->
    <div class="flex items-center justify-between p-6 border-b border-gray-200 sticky top-0 bg-white">
      <div class="flex items-center space-x-3">
        <div class="h-10 w-10 bg-gradient-to-br from-purple-500 to-purple-600 rounded-lg flex items-center justify-center">
          <CreditCard class="h-5 w-5 text-white" />
        </div>
        <div>
          <h2 id="modal-title" class="text-xl font-semibold text-gray-900">Editar Cuenta Bancaria</h2>
          <p class="text-sm text-gray-500">Actualizar información de la cuenta bancaria</p>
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

    <!-- Current Info (Read-only) -->
    <div class="p-6 bg-gray-50 border-b">
      <h3 class="text-sm font-medium text-gray-700 mb-3">Información actual</h3>
      <div class="grid grid-cols-1 md:grid-cols-2 gap-4 text-sm">
        <div>
          <span class="text-gray-500">Saldo actual:</span>
          <span class="ml-2 font-semibold text-gray-900">
            {formatCurrency(cuenta.saldo_actual, cuenta.moneda)}
          </span>
        </div>
        <div>
          <span class="text-gray-500">Estado:</span>
          <span class="ml-2 font-medium {cuenta.activa ? 'text-green-600' : 'text-red-600'}">
            {cuenta.activa ? 'Activa' : 'Inactiva'}
          </span>
        </div>
        <div>
          <span class="text-gray-500">Creado:</span>
          <span class="ml-2 font-medium text-gray-900">
            {new Date(cuenta.created_at).toLocaleDateString('es-ES')}
          </span>
        </div>
        {#if cuenta.updated_at}
          <div>
            <span class="text-gray-500">Última actualización:</span>
            <span class="ml-2 font-medium text-gray-900">
              {new Date(cuenta.updated_at).toLocaleDateString('es-ES')}
            </span>
          </div>
        {/if}
      </div>
    </div>

    <!-- Form -->
    <form on:submit|preventDefault={handleSubmit} class="p-6 space-y-6">
      <!-- Banco -->
      <div>
        <label for="banco" class="block text-sm font-medium text-gray-700 mb-2">
          <Building class="h-4 w-4 inline mr-1" />
          Banco <span class="text-red-500">*</span>
        </label>
        <input
          id="banco"
          bind:value={formData.banco}
          type="text"
          placeholder="Nombre del banco"
          disabled={loading}
          list="bancos-list"
          class="block w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-purple-500 focus:border-purple-500 disabled:opacity-50 disabled:bg-gray-50"
          class:border-red-300={errors.banco}
          class:focus:ring-red-500={errors.banco}
          class:focus:border-red-500={errors.banco}
        />
        <datalist id="bancos-list">
          {#each bancosComunes as banco}
            <option value={banco}></option>
          {/each}
        </datalist>
        
        <!-- Quick bank selection -->
        <div class="mt-2 flex flex-wrap gap-1">
          {#each bancosComunes.slice(0, 5) as banco}
            <button
              type="button"
              on:click={() => selectBanco(banco)}
              disabled={loading}
              class="px-2 py-1 text-xs bg-gray-100 text-gray-700 rounded hover:bg-gray-200 focus:outline-none focus:ring-2 focus:ring-purple-500 disabled:opacity-50"
            >
              {banco}
            </button>
          {/each}
        </div>
        
        {#if errors.banco}
          <p class="mt-1 text-sm text-red-600">{errors.banco}</p>
        {/if}
      </div>

      <div class="grid grid-cols-1 md:grid-cols-2 gap-6">
        <!-- Número de Cuenta -->
        <div>
          <label for="numero_cuenta" class="block text-sm font-medium text-gray-700 mb-2">
            <CreditCard class="h-4 w-4 inline mr-1" />
            Número de Cuenta <span class="text-red-500">*</span>
          </label>
          <input
            id="numero_cuenta"
            bind:value={formData.numero_cuenta}
            type="text"
            placeholder="1234567890"
            disabled={loading}
            class="block w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-purple-500 focus:border-purple-500 disabled:opacity-50 disabled:bg-gray-50"
            class:border-red-300={errors.numero_cuenta}
            class:focus:ring-red-500={errors.numero_cuenta}
            class:focus:border-red-500={errors.numero_cuenta}
          />
          {#if errors.numero_cuenta}
            <p class="mt-1 text-sm text-red-600">{errors.numero_cuenta}</p>
          {/if}
        </div>

        <!-- Tipo de Cuenta -->
        <div>
          <label for="tipo" class="block text-sm font-medium text-gray-700 mb-2">
            Tipo de Cuenta
          </label>
          <select
            id="tipo"
            bind:value={formData.tipo}
            disabled={loading}
            class="block w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-purple-500 focus:border-purple-500 disabled:opacity-50 disabled:bg-gray-50"
          >
            {#each tipoOptions as option}
              <option value={option.value}>{option.label}</option>
            {/each}
          </select>
        </div>
      </div>

      <!-- Titular -->
      <div>
        <label for="titular" class="block text-sm font-medium text-gray-700 mb-2">
          <User class="h-4 w-4 inline mr-1" />
          Titular <span class="text-red-500">*</span>
        </label>
        <input
          id="titular"
          bind:value={formData.titular}
          type="text"
          placeholder="Nombre completo del titular"
          disabled={loading}
          class="block w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-purple-500 focus:border-purple-500 disabled:opacity-50 disabled:bg-gray-50"
          class:border-red-300={errors.titular}
          class:focus:ring-red-500={errors.titular}
          class:focus:border-red-500={errors.titular}
        />
        {#if errors.titular}
          <p class="mt-1 text-sm text-red-600">{errors.titular}</p>
        {/if}
      </div>

      <div class="grid grid-cols-1 md:grid-cols-2 gap-6">
        <!-- Moneda -->
        <div>
          <label for="moneda" class="block text-sm font-medium text-gray-700 mb-2">
            Moneda
          </label>
          <select
            id="moneda"
            bind:value={formData.moneda}
            disabled={loading}
            class="block w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-purple-500 focus:border-purple-500 disabled:opacity-50 disabled:bg-gray-50"
          >
            {#each monedaOptions as option}
              <option value={option.value}>{option.label}</option>
            {/each}
          </select>
        </div>

        <!-- Sucursal -->
        <div>
          <label for="sucursal_id" class="block text-sm font-medium text-gray-700 mb-2">
            <MapPin class="h-4 w-4 inline mr-1" />
            Sucursal (Opcional)
          </label>
          <select
            id="sucursal_id"
            bind:value={formData.sucursal_id}
            disabled={loading}
            class="block w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-purple-500 focus:border-purple-500 disabled:opacity-50 disabled:bg-gray-50"
            class:border-red-300={errors.sucursal_id}
            class:focus:ring-red-500={errors.sucursal_id}
            class:focus:border-red-500={errors.sucursal_id}
          >
            <option value={undefined}>Sin asignar</option>
            <option value={1}>Sucursal Principal</option>
            <!-- TODO: Load from sucursales API -->
          </select>
          {#if errors.sucursal_id}
            <p class="mt-1 text-sm text-red-600">{errors.sucursal_id}</p>
          {/if}
        </div>
      </div>

      <!-- Observaciones -->
      <div>
        <label for="observaciones" class="block text-sm font-medium text-gray-700 mb-2">
          Observaciones
        </label>
        <textarea
          id="observaciones"
          bind:value={formData.observaciones}
          rows="3"
          placeholder="Observaciones adicionales sobre la cuenta..."
          disabled={loading}
          class="block w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-purple-500 focus:border-purple-500 disabled:opacity-50 disabled:bg-gray-50 resize-none"
        ></textarea>
      </div>

      <!-- Warning for sensitive changes -->
      <div class="bg-amber-50 border border-amber-200 rounded-lg p-4">
        <div class="flex">
          <div class="flex-shrink-0">
            <svg class="h-5 w-5 text-amber-400" fill="currentColor" viewBox="0 0 20 20">
              <path fill-rule="evenodd" d="M8.257 3.099c.765-1.36 2.722-1.36 3.486 0l5.58 9.92c.75 1.334-.213 2.98-1.742 2.98H4.42c-1.53 0-2.493-1.646-1.743-2.98l5.58-9.92zM11 13a1 1 0 11-2 0 1 1 0 012 0zm-1-8a1 1 0 00-1 1v3a1 1 0 002 0V6a1 1 0 00-1-1z" clip-rule="evenodd" />
          </svg>
        </div>
        <div class="ml-3">
          <h3 class="text-sm font-medium text-amber-800">
            Cambios sensibles
          </h3>
          <div class="mt-2 text-sm text-amber-700">
            <p>Los cambios en el número de cuenta o banco pueden afectar la integridad de los movimientos históricos. Verifica cuidadosamente antes de guardar.</p>
          </div>
        </div>
      </div>

      <!-- Actions -->
      <div class="flex justify-end space-x-3 pt-4 sticky bottom-0 bg-white border-t border-gray-200 -mx-6 px-6 py-4">
        <button
          type="button"
          on:click={handleClose}
          disabled={loading}
          class="px-4 py-2 text-sm font-medium text-gray-700 bg-white border border-gray-300 rounded-lg hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-purple-500 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
        >
          Cancelar
        </button>
        <button
          type="submit"
          disabled={loading}
          class="px-4 py-2 text-sm font-medium text-white bg-gradient-to-r from-purple-600 to-purple-700 rounded-lg hover:from-purple-700 hover:to-purple-800 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-purple-500 disabled:opacity-50 disabled:cursor-not-allowed transition-all flex items-center space-x-2"
        >
          {#if loading}
            <LoadingSpinner />
            <span>Actualizando...</span>
          {:else}
            <span>Actualizar Cuenta</span>
          {/if}
        </button>
      </div>
    </form>
  </div>
</div>