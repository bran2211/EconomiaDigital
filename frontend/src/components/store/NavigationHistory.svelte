<script lang="ts">
  import { onMount } from 'svelte';
  import { navigationHistoryStore, type HistoryItem } from '../../lib/stores/navigationHistory';

  export let showTitle = true;
  export let maxItems = 10;
  export let showCategories = true;
  export let compact = false;

  let history: HistoryItem[] = [];
  let selectedCategory = 'all';
  let searchQuery = '';
  let filteredHistory: HistoryItem[] = [];
  let categories: string[] = [];

  // Subscribe to store changes
  $: {
    navigationHistoryStore.subscribe(items => {
      history = items;
      categories = navigationHistoryStore.getCategories(items);
      filterHistory();
    });
  }

  // Filter history based on search and category
  $: {
    filterHistory();
  }

  function filterHistory() {
    let filtered = history;

    // Filter by category
    if (selectedCategory !== 'all') {
      filtered = navigationHistoryStore.getByCategory(selectedCategory, filtered);
    }

    // Filter by search query
    if (searchQuery.trim()) {
      filtered = navigationHistoryStore.search(searchQuery, filtered);
    }

    // Limit results
    filteredHistory = filtered.slice(0, maxItems);
  }

  function formatTimestamp(timestamp: Date): string {
    const now = new Date();
    const diffMs = now.getTime() - timestamp.getTime();
    const diffMins = Math.floor(diffMs / (1000 * 60));
    const diffHours = Math.floor(diffMs / (1000 * 60 * 60));
    const diffDays = Math.floor(diffMs / (1000 * 60 * 60 * 24));

    if (diffMins < 1) return 'Hace un momento';
    if (diffMins < 60) return `Hace ${diffMins} min`;
    if (diffHours < 24) return `Hace ${diffHours}h`;
    if (diffDays < 7) return `Hace ${diffDays}d`;
    return timestamp.toLocaleDateString('es-GT');
  }

  function removeItem(itemId: string) {
    navigationHistoryStore.removeItem(itemId);
  }

  function clearAllHistory() {
    if (confirm('¿Estás seguro de que quieres eliminar todo el historial de navegación?')) {
      navigationHistoryStore.clearAll();
    }
  }
</script>

<div class="navigation-history">
  {#if showTitle}
    <div class="flex items-center justify-between mb-4">
      <h3 class="text-lg font-semibold text-surface-900">
        🕒 Historial de navegación
      </h3>
      {#if history.length > 0}
        <button
          type="button"
          on:click={clearAllHistory}
          class="text-sm text-red-600 hover:text-red-700 font-medium"
        >
          Limpiar todo
        </button>
      {/if}
    </div>
  {/if}

  {#if !compact && history.length > 0}
    <!-- Controls -->
    <div class="space-y-3 mb-4">
      <!-- Search -->
      <div class="relative">
        <input
          type="text"
          bind:value={searchQuery}
          placeholder="Buscar en historial..."
          class="w-full pl-10 pr-4 py-2 border border-surface-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-primary-500"
        />
        <svg class="absolute left-3 top-2.5 w-4 h-4 text-surface-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
        </svg>
      </div>

      <!-- Category filter -->
      {#if showCategories && categories.length > 0}
        <select
          bind:value={selectedCategory}
          class="w-full border border-surface-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500"
        >
          <option value="all">Todas las categorías</option>
          {#each categories as category}
            <option value={category}>{category}</option>
          {/each}
        </select>
      {/if}
    </div>
  {/if}

  <!-- History items -->
  {#if filteredHistory.length === 0}
    <div class="text-center py-8">
      {#if history.length === 0}
        <div class="text-4xl mb-3">🔍</div>
        <p class="text-surface-600">No hay historial de navegación</p>
        <p class="text-sm text-surface-500 mt-1">
          Tu historial aparecerá aquí mientras navegas
        </p>
      {:else}
        <div class="text-4xl mb-3">🔍</div>
        <p class="text-surface-600">No se encontraron resultados</p>
        <p class="text-sm text-surface-500 mt-1">
          Intenta con otros términos de búsqueda
        </p>
      {/if}
    </div>
  {:else}
    <div class="space-y-3">
      {#each filteredHistory as item (item.id)}
        <div class="group border border-surface-200 rounded-lg overflow-hidden hover:shadow-sm transition-shadow bg-white">
          <div class="flex items-start space-x-3 p-4">
            <!-- Image -->
            {#if item.image}
              <div class="flex-shrink-0 w-12 h-12 bg-surface-100 rounded-lg overflow-hidden">
                <img
                  src={item.image}
                  alt={item.title}
                  class="w-full h-full object-cover"
                  loading="lazy"
                  onerror="this.src='/placeholder-product.svg'"
                />
              </div>
            {:else}
              <div class="flex-shrink-0 w-12 h-12 bg-surface-100 rounded-lg flex items-center justify-center">
                <svg class="w-6 h-6 text-surface-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                </svg>
              </div>
            {/if}

            <!-- Content -->
            <div class="flex-1 min-w-0">
              <div class="flex items-start justify-between">
                <div class="flex-1 min-w-0">
                  <h4 class="text-sm font-medium text-surface-900 truncate hover:text-primary-600 transition-colors">
                    <a href={item.url}>{item.title}</a>
                  </h4>
                  {#if item.description && !compact}
                    <p class="text-xs text-surface-600 mt-1 line-clamp-2">
                      {item.description}
                    </p>
                  {/if}
                  <div class="flex items-center space-x-2 mt-2">
                    <span class="text-xs text-surface-500">
                      {formatTimestamp(item.timestamp)}
                    </span>
                    {#if item.category}
                      <span class="inline-flex items-center px-2 py-0.5 rounded text-xs bg-surface-100 text-surface-700">
                        {item.category}
                      </span>
                    {/if}
                  </div>
                </div>

                <!-- Remove button -->
                <button
                  type="button"
                  on:click={() => removeItem(item.id)}
                  class="opacity-0 group-hover:opacity-100 p-1 text-surface-400 hover:text-red-500 transition-all"
                  title="Eliminar del historial"
                >
                  <svg class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
                  </svg>
                </button>
              </div>
            </div>
          </div>
        </div>
      {/each}
    </div>

    {#if history.length > maxItems && !searchQuery && selectedCategory === 'all'}
      <div class="text-center mt-4">
        <p class="text-sm text-surface-500">
          Mostrando {maxItems} de {history.length} elementos
        </p>
      </div>
    {/if}
  {/if}
</div>

<style>
  .line-clamp-2 {
    display: -webkit-box;
    -webkit-line-clamp: 2;
    -webkit-box-orient: vertical;
    overflow: hidden;
  }
</style>