<script lang="ts">
  import { createEventDispatcher } from 'svelte';
  import Button from './Button.svelte';

  export let currentPage: number = 1;
  export let totalPages: number = 1;
  export let totalItems: number = 0;
  export let itemsPerPage: number = 10;
  export let showInfo: boolean = true;
  export let showFirstLast: boolean = true;
  export let showPrevNext: boolean = true;
  export let maxVisiblePages: number = 5;
  export let size: 'sm' | 'md' | 'lg' = 'md';
  export let disabled: boolean = false;

  const dispatch = createEventDispatcher<{
    pageChange: { page: number };
    itemsPerPageChange: { itemsPerPage: number };
  }>();

  // Calcular páginas visibles
  $: visiblePages = calculateVisiblePages(currentPage, totalPages, maxVisiblePages);
  $: startItem = (currentPage - 1) * itemsPerPage + 1;
  $: endItem = Math.min(currentPage * itemsPerPage, totalItems);

  function calculateVisiblePages(current: number, total: number, maxVisible: number): number[] {
    if (total <= maxVisible) {
      return Array.from({ length: total }, (_, i) => i + 1);
    }

    const half = Math.floor(maxVisible / 2);
    let start = Math.max(1, current - half);
    let end = Math.min(total, start + maxVisible - 1);

    if (end - start + 1 < maxVisible) {
      start = Math.max(1, end - maxVisible + 1);
    }

    return Array.from({ length: end - start + 1 }, (_, i) => start + i);
  }

  function goToPage(page: number) {
    if (page < 1 || page > totalPages || page === currentPage || disabled) return;
    dispatch('pageChange', { page });
  }

  function changeItemsPerPage(newItemsPerPage: number) {
    if (newItemsPerPage === itemsPerPage || disabled) return;
    dispatch('itemsPerPageChange', { itemsPerPage: newItemsPerPage });
  }

  const sizeClasses = {
    sm: {
      button: 'text-xs px-2 py-1',
      gap: 'gap-1',
      select: 'text-xs'
    },
    md: {
      button: 'text-sm px-3 py-2',
      gap: 'gap-2',
      select: 'text-sm'
    },
    lg: {
      button: 'text-base px-4 py-2',
      gap: 'gap-3',
      select: 'text-base'
    }
  };

  $: currentSizeClasses = sizeClasses[size];
</script>

<nav class="flex items-center justify-between" aria-label="Paginación">
  <!-- Info de resultados -->
  {#if showInfo && totalItems > 0}
    <div class="flex-1 flex justify-between text-surface-600 {currentSizeClasses.select}">
      <div>
        Mostrando <span class="font-medium text-surface-900">{startItem}</span>
        a <span class="font-medium text-surface-900">{endItem}</span>
        de <span class="font-medium text-surface-900">{totalItems}</span> resultados
      </div>

      <!-- Items per page -->
      <div class="flex items-center space-x-2">
        <span>Mostrar:</span>
        <select
          class="border border-surface-300 rounded px-2 py-1 {currentSizeClasses.select} focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-primary-500"
          value={itemsPerPage}
          on:change={(e) => changeItemsPerPage(Number(e.currentTarget.value))}
          {disabled}
        >
          <option value={10}>10</option>
          <option value={25}>25</option>
          <option value={50}>50</option>
          <option value={100}>100</option>
        </select>
      </div>
    </div>
  {/if}

  <!-- Controles de paginación -->
  <div class="flex items-center {currentSizeClasses.gap}" class:ml-auto={!showInfo}>
    <!-- Primera página -->
    {#if showFirstLast && currentPage > 2}
      <Button
        variant="outline"
        size={size}
        {disabled}
        on:click={() => goToPage(1)}
        aria-label="Primera página"
      >
        ««
      </Button>
    {/if}

    <!-- Página anterior -->
    {#if showPrevNext}
      <Button
        variant="outline"
        size={size}
        disabled={disabled || currentPage <= 1}
        on:click={() => goToPage(currentPage - 1)}
        aria-label="Página anterior"
      >
        ‹
      </Button>
    {/if}

    <!-- Números de página -->
    <div class="flex {currentSizeClasses.gap}">
      {#if visiblePages[0] > 1}
        <Button
          variant="outline"
          size={size}
          {disabled}
          on:click={() => goToPage(1)}
        >
          1
        </Button>
        {#if visiblePages[0] > 2}
          <span class="flex items-center px-2 text-surface-500">...</span>
        {/if}
      {/if}

      {#each visiblePages as page}
        <Button
          variant={page === currentPage ? 'primary' : 'outline'}
          size={size}
          {disabled}
          on:click={() => goToPage(page)}
          aria-label="Página {page}"
          aria-current={page === currentPage ? 'page' : undefined}
        >
          {page}
        </Button>
      {/each}

      {#if visiblePages[visiblePages.length - 1] < totalPages}
        {#if visiblePages[visiblePages.length - 1] < totalPages - 1}
          <span class="flex items-center px-2 text-surface-500">...</span>
        {/if}
        <Button
          variant="outline"
          size={size}
          {disabled}
          on:click={() => goToPage(totalPages)}
        >
          {totalPages}
        </Button>
      {/if}
    </div>

    <!-- Página siguiente -->
    {#if showPrevNext}
      <Button
        variant="outline"
        size={size}
        disabled={disabled || currentPage >= totalPages}
        on:click={() => goToPage(currentPage + 1)}
        aria-label="Página siguiente"
      >
        ›
      </Button>
    {/if}

    <!-- Última página -->
    {#if showFirstLast && currentPage < totalPages - 1}
      <Button
        variant="outline"
        size={size}
        {disabled}
        on:click={() => goToPage(totalPages)}
        aria-label="Última página"
      >
        »»
      </Button>
    {/if}
  </div>
</nav>

<!-- Usage Examples:
Basic pagination:
<Pagination
  currentPage={1}
  totalPages={10}
  totalItems={245}
  itemsPerPage={25}
  on:pageChange={(e) => handlePageChange(e.detail.page)}
  on:itemsPerPageChange={(e) => handleItemsPerPageChange(e.detail.itemsPerPage)}
/>

Compact pagination:
<Pagination
  currentPage={5}
  totalPages={20}
  totalItems={500}
  showInfo={false}
  showFirstLast={false}
  size="sm"
  maxVisiblePages={3}
  on:pageChange={handlePageChange}
/>

Large pagination with all features:
<Pagination
  currentPage={12}
  totalPages={50}
  totalItems={1250}
  itemsPerPage={25}
  size="lg"
  maxVisiblePages={7}
  on:pageChange={handlePageChange}
  on:itemsPerPageChange={handleItemsPerPageChange}
/>
-->