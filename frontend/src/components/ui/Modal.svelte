<script lang="ts">
  import { createEventDispatcher } from 'svelte';

  export let isOpen = false;
  export let title = '';
  export let size: 'sm' | 'md' | 'lg' | 'xl' = 'md';
  export let closeOnBackdrop = true;

  const dispatch = createEventDispatcher();

  const sizes = {
    sm: 'max-w-md',
    md: 'max-w-lg',
    lg: 'max-w-2xl',
    xl: 'max-w-4xl'
  };

  function closeModal() {
    isOpen = false;
    dispatch('close');
  }

  function handleBackdropClick(event: MouseEvent) {
    if (closeOnBackdrop && event.target === event.currentTarget) {
      closeModal();
    }
  }

  function handleKeydown(event: KeyboardEvent) {
    if (event.key === 'Escape' && isOpen) {
      closeModal();
    }
  }
</script>

<svelte:window on:keydown={handleKeydown} />

{#if isOpen}
  <div
    class="fixed inset-0 z-50 overflow-y-auto"
    aria-labelledby="modal-title"
    role="dialog"
    aria-modal="true"
  >
    <!-- Backdrop -->
    <div
      class="flex items-end justify-center min-h-screen pt-4 px-4 pb-20 text-center sm:block sm:p-0"
      on:click={handleBackdropClick}
    >
      <div class="fixed inset-0 bg-surface-500 bg-opacity-75 transition-opacity" aria-hidden="true"></div>

      <!-- Center modal -->
      <span class="hidden sm:inline-block sm:align-middle sm:h-screen" aria-hidden="true">&#8203;</span>

      <!-- Modal content -->
      <div class="inline-block align-bottom bg-white rounded-lg px-4 pt-5 pb-4 text-left overflow-hidden shadow-xl transform transition-all sm:my-8 sm:align-middle {sizes[size]} sm:w-full sm:p-6">
        <!-- Header -->
        {#if title}
          <div class="flex items-center justify-between mb-4">
            <h3 class="text-lg font-medium text-surface-900" id="modal-title">
              {title}
            </h3>
            <button
              type="button"
              class="text-surface-400 hover:text-surface-500 focus:outline-none focus:text-surface-500 transition ease-in-out duration-150"
              on:click={closeModal}
            >
              <svg class="h-6 w-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
              </svg>
            </button>
          </div>
        {/if}

        <!-- Body -->
        <div class="mt-2">
          <slot />
        </div>

        <!-- Footer -->
        {#if $$slots.footer}
          <div class="mt-5 sm:mt-6 sm:flex sm:flex-row-reverse">
            <slot name="footer" />
          </div>
        {/if}
      </div>
    </div>
  </div>
{/if}