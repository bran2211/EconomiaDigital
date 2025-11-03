<script lang="ts">
  import { createEventDispatcher } from 'svelte';

  export let currentPage: number = 1;
  export let totalPages: number = 1;
  export let hasNext: boolean = false;
  export let hasPrev: boolean = false;
  export let total: number = 0;
  export let limit: number = 10;
  export let loading: boolean = false;

  const dispatch = createEventDispatcher<{ 
    pageChange: number;
    limitChange: number;
  }>();

  // Calculate visible page range
  $: visiblePages = getVisiblePages(currentPage, totalPages);
  
  // Calculate current showing range
  $: showingFrom = (currentPage - 1) * limit + 1;
  $: showingTo = Math.min(currentPage * limit, total);

  // Limit options
  const limitOptions = [10, 25, 50, 100];

  function getVisiblePages(current: number, total: number): number[] {
    if (total <= 7) {
      return Array.from({ length: total }, (_, i) => i + 1);
    }

    if (current <= 4) {
      return [1, 2, 3, 4, 5, -1, total];
    }

    if (current >= total - 3) {
      return [1, -1, total - 4, total - 3, total - 2, total - 1, total];
    }

    return [1, -1, current - 1, current, current + 1, -1, total];
  }

  function goToPage(page: number) {
    if (loading || page < 1 || page > totalPages || page === currentPage) return;
    dispatch('pageChange', page);
  }

  function goToPrevious() {
    if (hasPrev) {
      goToPage(currentPage - 1);
    }
  }

  function goToNext() {
    if (hasNext) {
      goToPage(currentPage + 1);
    }
  }

  function handleLimitChange(event: Event) {
    const target = event.target as HTMLSelectElement;
    const newLimit = parseInt(target.value);
    dispatch('limitChange', newLimit);
  }
</script>

<div class="flex flex-col sm:flex-row sm:items-center sm:justify-between space-y-3 sm:space-y-0">
  <!-- Results info -->
  <div class="flex items-center space-x-4">
    <div class="text-sm text-gray-700">
      {#if total > 0}
        Mostrando <span class="font-medium">{showingFrom}</span> a <span class="font-medium">{showingTo}</span> de <span class="font-medium">{total}</span> resultados
      {:else}
        No hay resultados
      {/if}
    </div>
    
    <!-- Page size selector -->
    {#if total > 10}
      <div class="flex items-center space-x-2">
        <label for="page-size" class="text-sm text-gray-700">Mostrar:</label>
        <select
          id="page-size"
          bind:value={limit}
          on:change={handleLimitChange}
          class="border border-gray-300 rounded-md px-2 py-1 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
          disabled={loading}
        >
          {#each limitOptions as option}
            <option value={option}>{option}</option>
          {/each}
        </select>
      </div>
    {/if}
  </div>

  <!-- Pagination controls -->
  {#if totalPages > 1}
    <div class="flex items-center space-x-1">
      <!-- Previous button -->
      <button
        type="button"
        class="relative inline-flex items-center px-2 py-2 border border-gray-300 bg-white text-sm font-medium text-gray-500 hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500 rounded-md
               disabled:opacity-50 disabled:cursor-not-allowed"
        disabled={!hasPrev || loading}
        on:click={goToPrevious}
        aria-label="Página anterior"
      >
        <svg class="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 19l-7-7 7-7" />
        </svg>
      </button>

      <!-- Page numbers -->
      {#each visiblePages as page}
        {#if page === -1}
          <span class="relative inline-flex items-center px-4 py-2 border border-gray-300 bg-white text-sm font-medium text-gray-700">
            ...
          </span>
        {:else}
          <button
            type="button"
            class="relative inline-flex items-center px-4 py-2 border text-sm font-medium focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500 rounded-md
                   {page === currentPage 
                     ? 'bg-blue-600 border-blue-600 text-white' 
                     : 'bg-white border-gray-300 text-gray-700 hover:bg-gray-50'}
                   disabled:opacity-50 disabled:cursor-not-allowed"
            disabled={loading}
            on:click={() => goToPage(page)}
            aria-label="Página {page}"
            aria-current={page === currentPage ? 'page' : undefined}
          >
            {page}
          </button>
        {/if}
      {/each}

      <!-- Next button -->
      <button
        type="button"
        class="relative inline-flex items-center px-2 py-2 border border-gray-300 bg-white text-sm font-medium text-gray-500 hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500 rounded-md
               disabled:opacity-50 disabled:cursor-not-allowed"
        disabled={!hasNext || loading}
        on:click={goToNext}
        aria-label="Página siguiente"
      >
        <svg class="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5l7 7-7 7" />
        </svg>
      </button>
    </div>
  {/if}
</div>