<script lang="ts">
  import { createEventDispatcher } from 'svelte';
  import { X, CreditCard, Building, User, MapPin } from 'lucide-svelte';
  import { cuentasBancariasAPI, type CuentaBancariaCreate } from '../lib/api/cuentasBancarias';
  import { notifications } from '../lib/stores/notifications';
  import LoadingSpinner from './LoadingSpinner.svelte';

  const dispatch = createEventDispatcher();

  let loading = false;

  // Form data
  let formData: CuentaBancariaCreate = {
    banco: '',
    numero_cuenta: '',
    tipo: 'monetaria',
    titular: '',
    moneda: 'GTQ',
    sucursal_id: undefined,
    observaciones: ''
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
      await cuentasBancariasAPI.createCuenta(formData);
      
      notifications.add({
        type: 'success',
        title: 'Cuenta creada',
        message: `La cuenta ${formData.numero_cuenta} en ${formData.banco} ha sido creada exitosamente`,
        duration: 3000
      });
      
      dispatch('created');
    } catch (error) {
      notifications.add({
        type: 'error',
        title: 'Error al crear cuenta',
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
          <CreditCard class="h-5 w-5 text-white" />
        </div>
        <div>
          <h2 id="modal-title" class="text-xl font-semibold text-gray-900">Nueva Cuenta Bancaria</h2>
          <p class="text-sm text-gray-500">Crear una nueva cuenta bancaria en el sistema</p>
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
          class="block w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 disabled:opacity-50 disabled:bg-gray-50"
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
              class="px-2 py-1 text-xs bg-gray-100 text-gray-700 rounded hover:bg-gray-200 focus:outline-none focus:ring-2 focus:ring-blue-500 disabled:opacity-50"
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
            class="block w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 disabled:opacity-50 disabled:bg-gray-50"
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
            class="block w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 disabled:opacity-50 disabled:bg-gray-50"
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
          class="block w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 disabled:opacity-50 disabled:bg-gray-50"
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
            class="block w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 disabled:opacity-50 disabled:bg-gray-50"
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
            class="block w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 disabled:opacity-50 disabled:bg-gray-50"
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
          class="block w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 disabled:opacity-50 disabled:bg-gray-50 resize-none"
        ></textarea>
      </div>

      <!-- Info Box -->
      <div class="bg-blue-50 border border-blue-200 rounded-lg p-4">
        <div class="flex">
          <div class="flex-shrink-0">
            <svg class="h-5 w-5 text-blue-400" fill="currentColor" viewBox="0 0 20 20">
              <path fill-rule="evenodd" d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-7-4a1 1 0 11-2 0 1 1 0 012 0zM9 9a1 1 0 000 2v3a1 1 0 001 1h1a1 1 0 100-2v-3a1 1 0 00-1-1H9z" clip-rule="evenodd" />
            </svg>
          </div>
          <div class="ml-3">
            <h3 class="text-sm font-medium text-blue-800">
              Información importante
            </h3>
            <div class="mt-2 text-sm text-blue-700">
              <p>La cuenta se creará con saldo inicial de Q 0.00. Los movimientos se registrarán desde el módulo de movimientos de cuenta.</p>
            </div>
          </div>
        </div>
      </div>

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
            <span>Creando...</span>
          {:else}
            <span>Crear Cuenta</span>
          {/if}
        </button>
      </div>
    </form>
  </div>
</div>