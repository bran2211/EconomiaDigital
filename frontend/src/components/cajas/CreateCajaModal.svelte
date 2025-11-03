<script lang="ts">
  import { createEventDispatcher } from 'svelte';
  import { X, Wallet, Building2, DollarSign } from 'lucide-svelte';
  import { cajasAPI, type CajaCreate } from '../../lib/api/cajas';
  import { notifications } from '../../lib/stores/notifications';
  import CurrencyInput from '../shared/CurrencyInput.svelte';
  import LoadingSpinner from '../LoadingSpinner.svelte';

  const dispatch = createEventDispatcher();

  let loading = false;
  let sucursales: any[] = []; // TODO: Import proper type when sucursales API is ready

  // Form data
  let formData: CajaCreate = {
    codigo: '',
    nombre: '',
    sucursal_id: 1, // Default to first sucursal
    moneda: 'GTQ',
    tipo_caja: 'operativa',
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

  const tipoCajaOptions = [
    { value: 'operativa', label: 'Operativa (Abre/Cierra Diariamente)', description: 'Caja que se abre y cierra al finalizar el día' },
    { value: 'cuenta_receptora', label: 'Cuenta Receptora', description: 'Cuenta que recibe transferencias de cierres de cajas operativas' }
  ];

  // Mock sucursales - replace with real API call
  const mockSucursales = [
    { id: 1, nombre: 'Sucursal Central' },
    { id: 2, nombre: 'Sucursal Norte' },
    { id: 3, nombre: 'Sucursal Sur' }
  ];

  function validateForm() {
    errors = {};

    // Código validation
    if (!formData.codigo) {
      errors.codigo = 'El código es obligatorio';
    } else if (!/^[A-Z0-9_-]+$/.test(formData.codigo)) {
      errors.codigo = 'El código solo puede contener letras mayúsculas, números, guiones y guiones bajos';
    } else if (formData.codigo.length < 2) {
      errors.codigo = 'El código debe tener al menos 2 caracteres';
    }

    // Nombre validation
    if (!formData.nombre) {
      errors.nombre = 'El nombre es obligatorio';
    } else if (formData.nombre.length < 3) {
      errors.nombre = 'El nombre debe tener al menos 3 caracteres';
    }

    // Sucursal validation
    if (!formData.sucursal_id) {
      errors.sucursal_id = 'La sucursal es obligatoria';
    }

    // Saldo inicial validation
    if (formData.saldo_inicial && parseFloat(formData.saldo_inicial) < 0) {
      errors.saldo_inicial = 'El saldo inicial no puede ser negativo';
    }

    // Límite efectivo validation
    if (formData.limite_efectivo && parseFloat(formData.limite_efectivo) < 0) {
      errors.limite_efectivo = 'El límite de efectivo no puede ser negativo';
    }

    return Object.keys(errors).length === 0;
  }

  async function handleSubmit() {
    if (!validateForm()) {
      return;
    }

    loading = true;
    try {
      // Ensure codigo is uppercase
      formData.codigo = formData.codigo.toUpperCase();

      await cajasAPI.createCaja(formData);

      notifications.add({
        type: 'success',
        title: 'Caja creada',
        message: `La caja ${formData.codigo} ha sido creada exitosamente`,
        duration: 3000
      });

      dispatch('created');
    } catch (error) {
      // Handle 422 validation errors from backend
      if (error instanceof Error && error.message.includes('código ya existe')) {
        errors.codigo = 'El código ya existe en esta sucursal';
      } else {
        notifications.add({
          type: 'error',
          title: 'Error',
          message: error instanceof Error ? error.message : 'Error al crear caja',
          duration: 5000
        });
      }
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

  function handleCodigoBlur() {
    if (formData.codigo) {
      formData.codigo = formData.codigo.toUpperCase();
    }
  }

  // Initialize mock sucursales
  sucursales = mockSucursales;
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
            Crear Nueva Caja
          </h3>
          <button
            type="button"
            on:click={handleClose}
            class="rounded-md text-gray-400 hover:text-gray-500 focus:outline-none focus:ring-2 focus:ring-primary-500"
          >
            <X class="h-6 w-6" />
          </button>
        </div>

        <!-- Form -->
        <form on:submit|preventDefault={handleSubmit} class="space-y-4">
          <!-- Código -->
          <div>
            <label for="codigo" class="block text-sm font-medium text-gray-700 mb-1">
              Código *
            </label>
            <div class="relative">
              <div class="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
                <Wallet class="h-4 w-4 text-gray-400" />
              </div>
              <input
                id="codigo"
                bind:value={formData.codigo}
                on:blur={handleCodigoBlur}
                type="text"
                required
                class="block w-full pl-10 pr-3 py-2 border border-gray-300 rounded-lg focus:ring-primary-500 focus:border-primary-500 text-sm uppercase {errors.codigo ? 'border-red-300' : ''}"
                placeholder="CAJA01"
                style="text-transform: uppercase;"
              />
            </div>
            {#if errors.codigo}
              <p class="mt-1 text-sm text-red-600">{errors.codigo}</p>
            {/if}
          </div>

          <!-- Nombre -->
          <div>
            <label for="nombre" class="block text-sm font-medium text-gray-700 mb-1">
              Nombre *
            </label>
            <input
              id="nombre"
              bind:value={formData.nombre}
              type="text"
              required
              class="block w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-primary-500 focus:border-primary-500 text-sm {errors.nombre ? 'border-red-300' : ''}"
              placeholder="Caja Principal"
            />
            {#if errors.nombre}
              <p class="mt-1 text-sm text-red-600">{errors.nombre}</p>
            {/if}
          </div>

          <!-- Sucursal -->
          <div>
            <label for="sucursal_id" class="block text-sm font-medium text-gray-700 mb-1">
              Sucursal *
            </label>
            <div class="relative">
              <div class="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
                <Building2 class="h-4 w-4 text-gray-400" />
              </div>
              <select
                id="sucursal_id"
                bind:value={formData.sucursal_id}
                required
                class="block w-full pl-10 pr-3 py-2 border border-gray-300 rounded-lg focus:ring-primary-500 focus:border-primary-500 text-sm {errors.sucursal_id ? 'border-red-300' : ''}"
              >
                <option value="">Seleccionar sucursal</option>
                {#each sucursales as sucursal}
                  <option value={sucursal.id}>{sucursal.nombre}</option>
                {/each}
              </select>
            </div>
            {#if errors.sucursal_id}
              <p class="mt-1 text-sm text-red-600">{errors.sucursal_id}</p>
            {/if}
          </div>

          <!-- Tipo de Caja -->
          <div>
            <label for="tipo_caja" class="block text-sm font-medium text-gray-700 mb-1">
              Tipo de Caja *
            </label>
            <select
              id="tipo_caja"
              bind:value={formData.tipo_caja}
              required
              class="block w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-primary-500 focus:border-primary-500 text-sm"
            >
              {#each tipoCajaOptions as option}
                <option value={option.value}>{option.label}</option>
              {/each}
            </select>
            <p class="mt-1 text-xs text-gray-500">
              {tipoCajaOptions.find(o => o.value === formData.tipo_caja)?.description}
            </p>
          </div>

          <!-- Moneda -->
          <div>
            <label for="moneda" class="block text-sm font-medium text-gray-700 mb-1">
              Moneda *
            </label>
            <div class="relative">
              <div class="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
                <DollarSign class="h-4 w-4 text-gray-400" />
              </div>
              <select
                id="moneda"
                bind:value={formData.moneda}
                required
                class="block w-full pl-10 pr-3 py-2 border border-gray-300 rounded-lg focus:ring-primary-500 focus:border-primary-500 text-sm"
              >
                {#each monedaOptions as option}
                  <option value={option.value}>{option.label}</option>
                {/each}
              </select>
            </div>
          </div>

          <!-- Saldo Inicial -->
          <div>
            <CurrencyInput
              label="Saldo Inicial"
              bind:value={formData.saldo_inicial}
              error={errors.saldo_inicial}
              min="0.00"
              placeholder="Q 0.00"
              id="saldo_inicial"
            />
          </div>

          <!-- Límite Efectivo -->
          <div>
            <CurrencyInput
              label="Límite de Efectivo"
              bind:value={formData.limite_efectivo}
              error={errors.limite_efectivo}
              min="0.00"
              placeholder="Q 0.00 (opcional)"
              id="limite_efectivo"
            />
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
              placeholder="Notas adicionales sobre la caja..."
            ></textarea>
          </div>
        </form>
      </div>

      <!-- Footer -->
      <div class="bg-gray-50 px-4 py-3 sm:px-6 sm:flex sm:flex-row-reverse">
        <button
          type="button"
          on:click={handleSubmit}
          disabled={loading}
          class="w-full inline-flex justify-center items-center rounded-md border border-transparent shadow-sm px-6 py-2 bg-primary-600 text-base font-medium text-white hover:bg-primary-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-primary-500 sm:ml-3 sm:w-auto sm:text-sm disabled:opacity-50 disabled:cursor-not-allowed transition-all duration-200 min-w-[120px]"
        >
          {#if loading}
            <div class="relative">
              <div class="h-5 w-5 border-2 border-white/30 rounded-full"></div>
              <div class="absolute top-0 left-0 h-5 w-5 border-2 border-white rounded-full border-t-transparent animate-spin"></div>
            </div>
          {:else}
            Crear Caja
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