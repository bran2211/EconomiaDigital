<script lang="ts">
  import { createEventDispatcher } from 'svelte';
  import { X, DollarSign, MapPin, CreditCard } from 'lucide-svelte';
  import { cajasAPI, type CajaCreate } from '../lib/api/cajas';
  import { notifications } from '../lib/stores/notifications';
  import CurrencyInput from './shared/CurrencyInput.svelte';
  import LoadingSpinner from './LoadingSpinner.svelte';

  const dispatch = createEventDispatcher();

  let loading = false;

  // Form data
  let formData: CajaCreate = {
    codigo: '',
    nombre: '',
    sucursal_id: 1, // TODO: Get from sucursales API
    moneda: 'GTQ',
    saldo_inicial: '0.00',
    limite_efectivo: '',
    observaciones: ''
  };

  // Validation errors
  let errors: Record<string, string> = {};

  const monedaOptions = [
    { value: 'GTQ', label: 'Quetzales (GTQ)' },
    { value: 'USD', label: 'Dólares (USD)' }
  ];

  function validateForm() {
    errors = {};

    // Código validation
    if (!formData.codigo) {
      errors.codigo = 'El código es obligatorio';
    } else if (formData.codigo.length < 2) {
      errors.codigo = 'El código debe tener al menos 2 caracteres';
    } else if (!/^[A-Z0-9-]+$/.test(formData.codigo)) {
      errors.codigo = 'El código solo puede contener letras mayúsculas, números y guiones';
    }

    // Nombre validation
    if (!formData.nombre) {
      errors.nombre = 'El nombre es obligatorio';
    } else if (formData.nombre.length < 3) {
      errors.nombre = 'El nombre debe tener al menos 3 caracteres';
    }

    // Sucursal validation
    if (!formData.sucursal_id || formData.sucursal_id <= 0) {
      errors.sucursal_id = 'Debe seleccionar una sucursal';
    }

    // Saldo inicial validation
    if (formData.saldo_inicial) {
      const saldo = parseFloat(formData.saldo_inicial);
      if (isNaN(saldo) || saldo < 0) {
        errors.saldo_inicial = 'El saldo inicial debe ser un número positivo';
      }
    }

    // Límite efectivo validation
    if (formData.limite_efectivo) {
      const limite = parseFloat(formData.limite_efectivo);
      if (isNaN(limite) || limite <= 0) {
        errors.limite_efectivo = 'El límite debe ser un número positivo';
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
      await cajasAPI.createCaja(formData);
      
      notifications.add({
        type: 'success',
        title: 'Caja creada',
        message: `La caja ${formData.codigo} ha sido creada exitosamente`,
        duration: 3000
      });
      
      dispatch('created');
    } catch (error) {
      notifications.add({
        type: 'error',
        title: 'Error al crear caja',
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

  function handleSaldoChange(event: CustomEvent<string>) {
    formData.saldo_inicial = event.detail;
  }

  function handleLimiteChange(event: CustomEvent<string>) {
    formData.limite_efectivo = event.detail;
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
    class="bg-white rounded-xl shadow-2xl w-full max-w-md transform transition-all"
    on:click|stopPropagation
  >
    <!-- Header -->
    <div class="flex items-center justify-between p-6 border-b border-gray-200">
      <div class="flex items-center space-x-3">
        <div class="h-10 w-10 bg-gradient-to-br from-green-500 to-green-600 rounded-lg flex items-center justify-center">
          <DollarSign class="h-5 w-5 text-white" />
        </div>
        <div>
          <h2 id="modal-title" class="text-xl font-semibold text-gray-900">Nueva Caja</h2>
          <p class="text-sm text-gray-500">Crear una nueva caja en el sistema</p>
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
    <form on:submit|preventDefault={handleSubmit} class="p-6 space-y-4">
      <!-- Código -->
      <div>
        <label for="codigo" class="block text-sm font-medium text-gray-700 mb-2">
          Código <span class="text-red-500">*</span>
        </label>
        <div class="relative">
          <div class="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
            <CreditCard class="h-4 w-4 text-gray-400" />
          </div>
          <input
            id="codigo"
            bind:value={formData.codigo}
            type="text"
            placeholder="CAJ-01"
            disabled={loading}
            class="block w-full pl-10 pr-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-green-500 focus:border-green-500 disabled:opacity-50 disabled:bg-gray-50"
            class:border-red-300={errors.codigo}
            class:focus:ring-red-500={errors.codigo}
            class:focus:border-red-500={errors.codigo}
          />
        </div>
        {#if errors.codigo}
          <p class="mt-1 text-sm text-red-600">{errors.codigo}</p>
        {/if}
      </div>

      <!-- Nombre -->
      <div>
        <label for="nombre" class="block text-sm font-medium text-gray-700 mb-2">
          Nombre <span class="text-red-500">*</span>
        </label>
        <input
          id="nombre"
          bind:value={formData.nombre}
          type="text"
          placeholder="Caja Principal"
          disabled={loading}
          class="block w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-green-500 focus:border-green-500 disabled:opacity-50 disabled:bg-gray-50"
          class:border-red-300={errors.nombre}
          class:focus:ring-red-500={errors.nombre}
          class:focus:border-red-500={errors.nombre}
        />
        {#if errors.nombre}
          <p class="mt-1 text-sm text-red-600">{errors.nombre}</p>
        {/if}
      </div>

      <!-- Sucursal -->
      <div>
        <label for="sucursal_id" class="block text-sm font-medium text-gray-700 mb-2">
          Sucursal <span class="text-red-500">*</span>
        </label>
        <div class="relative">
          <div class="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
            <MapPin class="h-4 w-4 text-gray-400" />
          </div>
          <select
            id="sucursal_id"
            bind:value={formData.sucursal_id}
            disabled={loading}
            class="block w-full pl-10 pr-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-green-500 focus:border-green-500 disabled:opacity-50 disabled:bg-gray-50"
            class:border-red-300={errors.sucursal_id}
            class:focus:ring-red-500={errors.sucursal_id}
            class:focus:border-red-500={errors.sucursal_id}
          >
            <option value={1}>Sucursal Principal</option>
            <!-- TODO: Load from sucursales API -->
          </select>
        </div>
        {#if errors.sucursal_id}
          <p class="mt-1 text-sm text-red-600">{errors.sucursal_id}</p>
        {/if}
      </div>

      <!-- Moneda -->
      <div>
        <label for="moneda" class="block text-sm font-medium text-gray-700 mb-2">
          Moneda
        </label>
        <select
          id="moneda"
          bind:value={formData.moneda}
          disabled={loading}
          class="block w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-green-500 focus:border-green-500 disabled:opacity-50 disabled:bg-gray-50"
        >
          {#each monedaOptions as option}
            <option value={option.value}>{option.label}</option>
          {/each}
        </select>
      </div>

      <!-- Saldo Inicial -->
      <CurrencyInput
        bind:value={formData.saldo_inicial}
        label="Saldo Inicial"
        placeholder="Q 0.00"
        disabled={loading}
        error={errors.saldo_inicial}
        id="saldo_inicial"
        on:change={handleSaldoChange}
      />

      <!-- Límite de Efectivo -->
      <CurrencyInput
        bind:value={formData.limite_efectivo}
        label="Límite de Efectivo (Opcional)"
        placeholder="Q 0.00"
        disabled={loading}
        error={errors.limite_efectivo}
        id="limite_efectivo"
        on:change={handleLimiteChange}
      />

      <!-- Observaciones -->
      <div>
        <label for="observaciones" class="block text-sm font-medium text-gray-700 mb-2">
          Observaciones
        </label>
        <textarea
          id="observaciones"
          bind:value={formData.observaciones}
          rows="3"
          placeholder="Observaciones adicionales..."
          disabled={loading}
          class="block w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-green-500 focus:border-green-500 disabled:opacity-50 disabled:bg-gray-50 resize-none"
        ></textarea>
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
            <span>Creando...</span>
          {:else}
            <span>Crear Caja</span>
          {/if}
        </button>
      </div>
    </form>
  </div>
</div>