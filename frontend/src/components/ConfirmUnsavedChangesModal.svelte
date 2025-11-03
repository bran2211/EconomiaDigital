<script lang="ts">
  import { createEventDispatcher } from 'svelte';
  import { X, AlertTriangle, Save, XCircle } from 'lucide-svelte';

  const dispatch = createEventDispatcher<{
    save: void;
    discard: void;
    cancel: void;
  }>();

  export let title: string = 'Cambios sin guardar';
  export let hasChanges: boolean = false;

  function handleSave() {
    dispatch('save');
  }

  function handleDiscard() {
    dispatch('discard');
  }

  function handleCancel() {
    dispatch('cancel');
  }

  function handleKeydown(event: KeyboardEvent) {
    if (event.key === 'Escape') {
      handleCancel();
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
          <div class="flex h-12 w-12 items-center justify-center rounded-full bg-yellow-100">
            <AlertTriangle class="h-6 w-6 text-yellow-600" />
          </div>
          <div>
            <h3 class="text-lg font-semibold text-gray-900">
              {title}
            </h3>
            <p class="text-sm text-gray-500">
              Tienes cambios sin guardar
            </p>
          </div>
        </div>
        <button
          type="button"
          on:click={handleCancel}
          class="rounded-md p-2 text-gray-400 hover:text-gray-600 hover:bg-gray-100 transition-colors"
        >
          <X class="h-5 w-5" />
        </button>
      </div>
    </div>

    <!-- Content -->
    <div class="px-6 pb-6">
      <!-- Warning Message -->
      <div class="bg-yellow-50 border border-yellow-200 rounded-lg p-4 mb-6">
        <div class="flex items-start gap-3">
          <AlertTriangle class="h-5 w-5 text-yellow-600 mt-0.5 flex-shrink-0" />
          <div class="text-sm">
            <p class="text-yellow-800 font-medium mb-1">
              ¿Qué deseas hacer con los cambios?
            </p>
            <p class="text-yellow-700">
              Tienes modificaciones sin guardar que se perderán si cierras el formulario.
            </p>
          </div>
        </div>
      </div>

      <!-- Actions -->
      <div class="flex flex-col gap-3">
        <!-- Save button -->
        <button
          type="button"
          on:click={handleSave}
          class="w-full inline-flex items-center justify-center gap-2 px-4 py-2.5 text-sm font-medium text-white bg-blue-600 border border-transparent rounded-lg hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:ring-offset-2 transition-colors"
        >
          <Save class="h-4 w-4" />
          Guardar cambios y cerrar
        </button>
        
        <!-- Discard button -->
        <button
          type="button"
          on:click={handleDiscard}
          class="w-full inline-flex items-center justify-center gap-2 px-4 py-2.5 text-sm font-medium text-red-700 bg-red-50 border border-red-200 rounded-lg hover:bg-red-100 hover:border-red-300 focus:outline-none focus:ring-2 focus:ring-red-500 focus:ring-offset-2 transition-colors"
        >
          <XCircle class="h-4 w-4" />
          Descartar cambios y cerrar
        </button>
        
        <!-- Cancel button -->
        <button
          type="button"
          on:click={handleCancel}
          class="w-full px-4 py-2.5 text-sm font-medium text-gray-700 bg-white border border-gray-300 rounded-lg hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:ring-offset-2 transition-colors"
        >
          Continuar editando
        </button>
      </div>
    </div>
  </div>
</div>