<script lang="ts">
  import { createEventDispatcher } from 'svelte';
  import { X, AlertTriangle, Trash2, Image as ImageIcon } from 'lucide-svelte';
  import type { ProductoImagen } from '../lib/api/productos';

  const dispatch = createEventDispatcher<{
    confirm: void;
    cancel: void;
  }>();

  export let imagen: ProductoImagen;
  export let loading = false;

  function handleConfirm() {
    if (!loading) {
      dispatch('confirm');
    }
  }

  function handleCancel() {
    if (!loading) {
      dispatch('cancel');
    }
  }

  function handleKeydown(event: KeyboardEvent) {
    if (event.key === 'Escape') {
      handleCancel();
    } else if (event.key === 'Enter') {
      handleConfirm();
    }
  }

  function handleBackdropClick(event: MouseEvent) {
    if (event.target === event.currentTarget) {
      handleCancel();
    }
  }
</script>

<svelte:window on:keydown={handleKeydown} />

<!-- Modal Backdrop -->
<div 
  class="fixed inset-0 bg-gray-900 bg-opacity-75 transition-opacity z-50 flex items-center justify-center p-4" 
  on:click={handleBackdropClick}
  aria-hidden="true"
>
  <!-- Modal -->
  <div class="relative bg-white rounded-xl shadow-2xl max-w-md w-full mx-auto transform transition-all">
    <!-- Header -->
    <div class="px-6 pt-6 pb-4">
      <div class="flex items-center justify-between">
        <div class="flex items-center gap-3">
          <div class="flex h-12 w-12 items-center justify-center rounded-full bg-red-100">
            <AlertTriangle class="h-6 w-6 text-red-600" />
          </div>
          <div>
            <h3 class="text-lg font-semibold text-gray-900">
              Eliminar imagen
            </h3>
            <p class="text-sm text-gray-500">
              Esta acción no se puede deshacer
            </p>
          </div>
        </div>
        <button
          type="button"
          on:click={handleCancel}
          disabled={loading}
          class="rounded-md p-2 text-gray-400 hover:text-gray-600 hover:bg-gray-100 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
        >
          <X class="h-5 w-5" />
        </button>
      </div>
    </div>

    <!-- Content -->
    <div class="px-6 pb-6">
      <!-- Image Preview -->
      <div class="mb-4">
        <div class="relative w-full h-32 bg-gray-100 rounded-lg overflow-hidden">
          <img 
            src={imagen.url} 
            alt="Imagen a eliminar"
            class="w-full h-full object-cover"
            loading="lazy"
          />
          <!-- Principal Badge -->
          {#if imagen.es_principal}
            <div class="absolute top-2 left-2">
              <span class="inline-flex items-center gap-1 px-2 py-1 rounded-full text-xs font-medium bg-yellow-100 text-yellow-800">
                <ImageIcon class="w-3 h-3" />
                Principal
              </span>
            </div>
          {/if}
          <!-- Order Badge -->
          <div class="absolute bottom-2 right-2">
            <span class="inline-flex items-center justify-center w-6 h-6 bg-white text-xs font-medium text-gray-600 rounded-full shadow-sm">
              {imagen.orden}
            </span>
          </div>
        </div>
      </div>

      <!-- Warning Message -->
      <div class="bg-red-50 border border-red-200 rounded-lg p-4 mb-6">
        <div class="flex items-start gap-3">
          <AlertTriangle class="h-5 w-5 text-red-600 mt-0.5 flex-shrink-0" />
          <div class="text-sm">
            <p class="text-red-800 font-medium mb-1">
              ¿Estás seguro de que deseas eliminar esta imagen?
            </p>
            <p class="text-red-700">
              {#if imagen.es_principal}
                <strong>Atención:</strong> Esta es la imagen principal del producto. Al eliminarla, otra imagen se establecerá automáticamente como principal.
              {:else}
                Esta imagen se eliminará permanentemente del producto y no podrá ser recuperada.
              {/if}
            </p>
          </div>
        </div>
      </div>

      <!-- Actions -->
      <div class="flex flex-col-reverse sm:flex-row sm:justify-end gap-3">
        <button
          type="button"
          on:click={handleCancel}
          disabled={loading}
          class="w-full sm:w-auto px-4 py-2.5 text-sm font-medium text-gray-700 bg-white border border-gray-300 rounded-lg hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:ring-offset-2 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
        >
          Cancelar
        </button>
        <button
          type="button"
          on:click={handleConfirm}
          disabled={loading}
          class="w-full sm:w-auto inline-flex items-center justify-center gap-2 px-4 py-2.5 text-sm font-medium text-white bg-red-600 border border-transparent rounded-lg hover:bg-red-700 focus:outline-none focus:ring-2 focus:ring-red-500 focus:ring-offset-2 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
        >
          {#if loading}
            <div class="animate-spin rounded-full h-4 w-4 border-2 border-white border-t-transparent"></div>
            Eliminando...
          {:else}
            <Trash2 class="h-4 w-4" />
            Eliminar imagen
          {/if}
        </button>
      </div>
    </div>
  </div>
</div>