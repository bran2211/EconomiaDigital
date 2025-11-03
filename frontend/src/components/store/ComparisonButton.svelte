<script lang="ts">
  import { createEventDispatcher } from 'svelte';
  import { comparisonStore } from '../../lib/stores/comparison';
  import Badge from '../ui/Badge.svelte';

  const dispatch = createEventDispatcher<{
    open: {};
  }>();

  let comparisonProducts: any[] = [];

  // Subscribe to comparison store
  comparisonStore.subscribe(products => {
    comparisonProducts = products;
  });

  $: itemCount = comparisonStore.getCount(comparisonProducts);
  $: hasItems = itemCount > 0;

  function openComparison() {
    // Navegar a la página de comparación
    window.location.href = '/comparar';
  }
</script>

<!-- Floating Comparison Button -->
{#if hasItems}
  <div class="fixed bottom-6 right-6 z-40">
    <button
      type="button"
      class="relative bg-white rounded-full shadow-lg border border-surface-200 p-4 hover:shadow-xl transition-all duration-300 hover:scale-105 group"
      on:click={openComparison}
      title="Ver comparación de productos"
    >
      <!-- Balance Icon -->
      <svg
        class="w-6 h-6 text-primary-600 group-hover:text-primary-700 transition-colors"
        fill="none"
        viewBox="0 0 24 24"
        stroke="currentColor"
        stroke-width="2"
      >
        <path stroke-linecap="round" stroke-linejoin="round" d="M3 6l3 1m0 0l-3 9a5.002 5.002 0 006.001 0M6 7l3 9M6 7l6-2m6 2l3-1m-3 1l-3 9a5.002 5.002 0 006.001 0M18 7l3 9m-3-9l-6-2m0-2v2m0 16V5m0 16H9m3 0h3" />
      </svg>

      <!-- Badge with count -->
      <div class="absolute -top-2 -right-2">
        <Badge variant="primary" size="sm">
          {itemCount}
        </Badge>
      </div>

      <!-- Pulse animation -->
      <div class="absolute inset-0 rounded-full bg-primary-500 opacity-20 animate-ping"></div>
    </button>

    <!-- Tooltip -->
    <div class="absolute bottom-full right-0 mb-2 opacity-0 group-hover:opacity-100 transition-opacity duration-200 pointer-events-none">
      <div class="bg-surface-900 text-white text-xs px-2 py-1 rounded whitespace-nowrap">
        Comparar {itemCount} producto{itemCount !== 1 ? 's' : ''}
      </div>
    </div>
  </div>
{/if}

<!-- Preview mini cuando hay productos -->
{#if hasItems && comparisonProducts.length > 0}
  <div class="fixed bottom-24 right-6 z-30 opacity-0 hover:opacity-100 transition-opacity duration-300">
    <div class="bg-white rounded-lg shadow-lg border border-surface-200 p-3 max-w-xs">
      <div class="text-xs font-medium text-surface-900 mb-2">
        Productos en comparación:
      </div>
      <div class="space-y-1">
        {#each comparisonProducts.slice(0, 3) as product}
          <div class="flex items-center space-x-2">
            <img
              src={product.image}
              alt={product.name}
              class="w-6 h-6 object-cover rounded"
              on:error={(e) => {
                e.target.src = '/placeholder-product.svg';
              }}
            />
            <span class="text-xs text-surface-700 truncate flex-1">
              {product.name}
            </span>
          </div>
        {/each}
        {#if comparisonProducts.length > 3}
          <div class="text-xs text-surface-500">
            +{comparisonProducts.length - 3} más...
          </div>
        {/if}
      </div>
    </div>
  </div>
{/if}

<style>
  .animate-ping {
    animation: ping 1s cubic-bezier(0, 0, 0.2, 1) infinite;
  }

  @keyframes ping {
    75%, 100% {
      transform: scale(2);
      opacity: 0;
    }
  }
</style>