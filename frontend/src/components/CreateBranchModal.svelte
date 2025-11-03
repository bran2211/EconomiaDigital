<script lang="ts">
  import { createEventDispatcher } from 'svelte';
  import { X, Building2, MapPin, Phone } from 'lucide-svelte';
  import { branchesAPI, type BranchCreate } from '../lib/api/branches';
  import { notifications } from '../lib/stores/notifications';
  import LoadingSpinner from './LoadingSpinner.svelte';

  const dispatch = createEventDispatcher();

  let loading = false;

  // Form data
  let formData: BranchCreate = {
    name: '',
    address: '',
    phone: ''
  };

  // Validation errors
  let errors: Record<string, string> = {};

  function validateForm() {
    errors = {};

    // Name validation
    if (!formData.name.trim()) {
      errors.name = 'El nombre es obligatorio';
    } else if (formData.name.trim().length < 2) {
      errors.name = 'El nombre debe tener al menos 2 caracteres';
    } else if (formData.name.trim().length > 100) {
      errors.name = 'El nombre no puede exceder 100 caracteres';
    }

    // Address validation
    if (!formData.address.trim()) {
      errors.address = 'La dirección es obligatoria';
    } else if (formData.address.trim().length < 5) {
      errors.address = 'La dirección debe tener al menos 5 caracteres';
    } else if (formData.address.trim().length > 500) {
      errors.address = 'La dirección no puede exceder 500 caracteres';
    }

    // Phone validation (optional)
    if (formData.phone && formData.phone.trim()) {
      const phoneRegex = /^[+]?[\d\s\-\(\)]{7,20}$/;
      if (!phoneRegex.test(formData.phone.trim())) {
        errors.phone = 'Formato de teléfono inválido';
      }
    }

    return Object.keys(errors).length === 0;
  }

  async function handleSubmit() {
    if (!validateForm()) return;

    try {
      loading = true;
      
      const branchData: BranchCreate = {
        name: formData.name.trim(),
        address: formData.address.trim(),
        phone: formData.phone?.trim() || undefined
      };

      await branchesAPI.createBranch(branchData);
      
      notifications.add({
        type: 'success',
        message: `Sucursal "${branchData.name}" creada exitosamente`
      });
      
      dispatch('created');
    } catch (error) {
      notifications.add({
        type: 'error',
        message: error instanceof Error ? error.message : 'Error al crear sucursal'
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
</script>

<svelte:window on:keydown={handleKeydown} />

<!-- Modal Overlay -->
<div 
  class="fixed inset-0 bg-gray-600 bg-opacity-50 flex items-center justify-center p-4 z-50"
  on:click={handleClose}
>
  <!-- Modal Content -->
  <div 
    class="bg-white rounded-lg shadow-xl max-w-md w-full max-h-[90vh] overflow-y-auto"
    on:click|stopPropagation
  >
    <!-- Modal Header -->
    <div class="flex items-center justify-between p-6 border-b border-gray-200">
      <div class="flex items-center">
        <div class="flex-shrink-0 h-8 w-8 rounded-full bg-blue-100 flex items-center justify-center mr-3">
          <Building2 class="w-4 h-4 text-blue-600" />
        </div>
        <h3 class="text-lg font-medium text-gray-900">Nueva Sucursal</h3>
      </div>
      <button
        type="button"
        class="text-gray-400 hover:text-gray-600 focus:outline-none"
        on:click={handleClose}
        disabled={loading}
      >
        <X class="w-6 h-6" />
      </button>
    </div>

    <!-- Modal Body -->
    <form on:submit|preventDefault={handleSubmit} class="p-6 space-y-6">
      <!-- Name Field -->
      <div>
        <label for="branch-name" class="block text-sm font-medium text-gray-700 mb-1">
          Nombre de la Sucursal *
        </label>
        <div class="relative">
          <div class="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
            <Building2 class="h-4 w-4 text-gray-400" />
          </div>
          <input
            id="branch-name"
            type="text"
            placeholder="Ej: Sucursal Centro"
            class="pl-10 pr-4 py-2 w-full border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent {errors.name ? 'border-red-300' : ''}"
            bind:value={formData.name}
            disabled={loading}
          />
        </div>
        {#if errors.name}
          <p class="mt-1 text-sm text-red-600">{errors.name}</p>
        {/if}
      </div>

      <!-- Address Field -->
      <div>
        <label for="branch-address" class="block text-sm font-medium text-gray-700 mb-1">
          Dirección *
        </label>
        <div class="relative">
          <div class="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
            <MapPin class="h-4 w-4 text-gray-400" />
          </div>
          <textarea
            id="branch-address"
            placeholder="Ej: Av. Principal 123, Centro, Ciudad"
            rows="3"
            class="pl-10 pr-4 py-2 w-full border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent resize-none {errors.address ? 'border-red-300' : ''}"
            bind:value={formData.address}
            disabled={loading}
          ></textarea>
        </div>
        {#if errors.address}
          <p class="mt-1 text-sm text-red-600">{errors.address}</p>
        {/if}
      </div>

      <!-- Phone Field -->
      <div>
        <label for="branch-phone" class="block text-sm font-medium text-gray-700 mb-1">
          Teléfono <span class="text-gray-500">(opcional)</span>
        </label>
        <div class="relative">
          <div class="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
            <Phone class="h-4 w-4 text-gray-400" />
          </div>
          <input
            id="branch-phone"
            type="tel"
            placeholder="Ej: +502 2345-6789"
            class="pl-10 pr-4 py-2 w-full border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent {errors.phone ? 'border-red-300' : ''}"
            bind:value={formData.phone}
            disabled={loading}
          />
        </div>
        {#if errors.phone}
          <p class="mt-1 text-sm text-red-600">{errors.phone}</p>
        {/if}
      </div>

      <!-- Form Actions -->
      <div class="flex items-center justify-end space-x-3 pt-4 border-t border-gray-200">
        <button
          type="button"
          class="px-4 py-2 border border-gray-300 rounded-md shadow-sm text-sm font-medium text-gray-700 bg-white hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500"
          on:click={handleClose}
          disabled={loading}
        >
          Cancelar
        </button>
        <button
          type="submit"
          class="inline-flex items-center px-4 py-2 border border-transparent rounded-md shadow-sm text-sm font-medium text-white bg-blue-600 hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500 disabled:opacity-50 disabled:cursor-not-allowed"
          disabled={loading}
        >
          {#if loading}
            <LoadingSpinner size="sm" class="mr-2" />
            Creando...
          {:else}
            <Building2 class="w-4 h-4 mr-2" />
            Crear Sucursal
          {/if}
        </button>
      </div>
    </form>
  </div>
</div>