<script lang="ts">
  import { cartStore } from '../../lib/stores/cart';
  import { createEventDispatcher } from 'svelte';

  const dispatch = createEventDispatcher();

  export let showLabel = true;
  export let size: 'sm' | 'md' | 'lg' = 'md';

  const sizes = {
    sm: 'w-5 h-5',
    md: 'w-6 h-6',
    lg: 'w-8 h-8'
  };

  function openCart() {
    dispatch('open-cart');
  }
</script>

<button
  type="button"
  class="relative flex items-center space-x-2 p-2 text-surface-700 hover:text-primary-600 transition-colors focus:outline-none focus:ring-2 focus:ring-primary-500 focus:ring-offset-2 rounded-md"
  on:click={openCart}
  aria-label="Abrir carrito de compras ({$cartStore.itemCount} productos)"
>
  <!-- Ícono carrito -->
  <div class="relative">
    <svg class="{sizes[size]}" fill="none" viewBox="0 0 24 24" stroke="currentColor">
      <path
        stroke-linecap="round"
        stroke-linejoin="round"
        stroke-width="2"
        d="M3 3h2l.4 2M7 13h10l4-8H5.4m0 0L7 13m0 0l-1.5 6M7 13l-1.5 6m0 0h9m-9 0V19a2 2 0 002 2h6a2 2 0 002-2v-2.5"
      />
    </svg>

    <!-- Contador de productos -->
    {#if $cartStore.itemCount > 0}
      <span class="absolute -top-2 -right-2 bg-accent-500 text-white text-xs font-bold rounded-full h-5 w-5 flex items-center justify-center min-w-[20px]">
        {$cartStore.itemCount > 99 ? '99+' : $cartStore.itemCount}
      </span>
    {/if}
  </div>

  <!-- Label opcional -->
  {#if showLabel}
    <div class="hidden sm:block">
      <div class="text-sm font-medium">Carrito</div>
      {#if $cartStore.total > 0}
        <div class="text-xs text-surface-500">
          {new Intl.NumberFormat('es-GT', {
            style: 'currency',
            currency: 'GTQ'
          }).format($cartStore.total / 100)}
        </div>
      {/if}
    </div>
  {/if}
</button>