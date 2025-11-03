<script lang="ts">
  import { createEventDispatcher, onMount } from 'svelte';
  import { catalogAPI, type ProductoCatalogo } from '../../lib/api/catalog';
  import { debounce } from '../../lib/utils/debounce';

  const dispatch = createEventDispatcher();

  export let placeholder = 'Buscar productos...';
  export let compact = false;

  let searchQuery = '';
  let isOpen = false;
  let searchInput: HTMLInputElement;
  let suggestions: ProductoCatalogo[] = [];
  let showSuggestions = false;
  let selectedIndex = -1;
  let isLoading = false;

  // Función debounced para búsqueda en tiempo real
  const debouncedSearch = debounce(async (query: string) => {
    if (!query || query.trim().length < 2) {
      suggestions = [];
      showSuggestions = false;
      isLoading = false;
      return;
    }

    try {
      isLoading = true;
      const response = await catalogAPI.buscarProductos(query.trim(), 5);
      suggestions = response.resultados || response.productos || [];
      showSuggestions = suggestions.length > 0;
      selectedIndex = -1;
    } catch (error) {
      // Solo mostrar error si no es un 422 (validation error) para evitar spam en consola
      if (!error.message?.includes('422')) {
        console.error('Error en búsqueda:', error);
      }
      suggestions = [];
      showSuggestions = false;
    } finally {
      isLoading = false;
    }
  }, 200);

  function handleInput() {
    if (searchQuery.length >= 2) {
      isLoading = true;
      debouncedSearch(searchQuery);
    } else {
      suggestions = [];
      showSuggestions = false;
      isLoading = false;
    }
  }

  function handleKeydown(event: KeyboardEvent) {
    if (!showSuggestions) return;

    switch (event.key) {
      case 'ArrowDown':
        event.preventDefault();
        selectedIndex = Math.min(selectedIndex + 1, suggestions.length - 1);
        break;
      case 'ArrowUp':
        event.preventDefault();
        selectedIndex = Math.max(selectedIndex - 1, -1);
        break;
      case 'Enter':
        event.preventDefault();
        if (selectedIndex >= 0) {
          selectSuggestion(suggestions[selectedIndex]);
        } else {
          performSearch();
        }
        break;
      case 'Escape':
        showSuggestions = false;
        selectedIndex = -1;
        searchInput.blur();
        break;
    }
  }

  function selectSuggestion(producto: ProductoCatalogo) {
    searchQuery = producto.nombre;
    showSuggestions = false;
    selectedIndex = -1;
    // Solo actualizar el texto, no navegar automáticamente
  }

  function performSearch() {
    if (searchQuery.trim()) {
      const params = new URLSearchParams({ q: searchQuery.trim() });
      window.location.href = `/buscar?${params}`;
      showSuggestions = false;
      dispatch('search', { query: searchQuery.trim() });

      // En mobile, cerrar el searchbar si es compacto
      if (compact) {
        isOpen = false;
      }
    }
  }

  function handleClickOutside(event: MouseEvent) {
    const target = event.target as Element;
    if (!target.closest('.search-container')) {
      showSuggestions = false;
      selectedIndex = -1;
    }
  }

  onMount(() => {
    document.addEventListener('click', handleClickOutside);
    return () => document.removeEventListener('click', handleClickOutside);
  });
</script>

<div class="search-container relative {compact ? 'w-full' : ''}">
  {#if compact}
    <!-- Versión compacta para mobile -->
    <div class="flex items-center">
      {#if !isOpen}
        <button
          type="button"
          class="p-2 text-surface-600 hover:text-primary-600 transition-colors"
          on:click={() => { isOpen = true; setTimeout(() => searchInput?.focus(), 100); }}
          aria-label="Abrir búsqueda"
        >
          <svg class="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
          </svg>
        </button>
      {:else}
        <div class="flex items-center w-full bg-white border border-surface-300 rounded-lg">
          <input
            bind:this={searchInput}
            bind:value={searchQuery}
            type="search"
            {placeholder}
            class="flex-1 px-4 py-2 text-sm border-none focus:outline-none focus:ring-0"
            on:input={handleInput}
            on:keydown={handleKeydown}
            autocomplete="off"
            spellcheck="false"
          />

          <!-- Botón de búsqueda (aparece cuando hay texto) -->
          {#if searchQuery.trim()}
            <button
              type="button"
              class="px-3 py-2 text-primary-600 hover:text-primary-700"
              on:click={performSearch}
              aria-label="Buscar"
            >
              <svg class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
              </svg>
            </button>
          {/if}

          <!-- Botón cerrar -->
          <button
            type="button"
            class="px-3 py-2 text-surface-400 hover:text-surface-600"
            on:click={() => { isOpen = false; searchQuery = ''; showSuggestions = false; }}
            aria-label="Cerrar búsqueda"
          >
            <svg class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>
      {/if}
    </div>
  {:else}
    <!-- Versión completa para desktop -->
    <div class="relative">
      <div class="relative">
        <input
          bind:this={searchInput}
          bind:value={searchQuery}
          type="search"
          {placeholder}
          class="w-full pl-10 pr-4 py-3 text-sm border border-surface-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-primary-500 bg-white"
          on:input={handleInput}
          on:keydown={handleKeydown}
          autocomplete="off"
          spellcheck="false"
        />

        <!-- Ícono de búsqueda -->
        <div class="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
          <svg class="h-5 w-5 text-surface-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
          </svg>
        </div>

        <!-- Botón de búsqueda -->
        {#if searchQuery}
          <button
            type="button"
            class="absolute inset-y-0 right-0 pr-3 flex items-center text-primary-600 hover:text-primary-700"
            on:click={performSearch}
            aria-label="Buscar"
          >
            <svg class="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 7l5 5m0 0l-5 5m5-5H6" />
            </svg>
          </button>
        {/if}
      </div>
    </div>
  {/if}

  <!-- Sugerencias dropdown -->
  {#if showSuggestions}
    <div class="absolute top-full left-0 right-0 mt-1 bg-white border border-surface-200 rounded-lg shadow-lg z-50 max-h-64 overflow-y-auto">
      {#if suggestions.length > 0}
        {#each suggestions as producto, index}
          <button
            type="button"
            class="w-full px-4 py-3 text-left text-sm hover:bg-surface-50 focus:bg-surface-50 focus:outline-none border-b border-surface-100 last:border-b-0 {selectedIndex === index ? 'bg-primary-50 text-primary-700' : 'text-surface-700'}"
            on:click={() => selectSuggestion(producto)}
          >
            <div class="flex items-center">
              <svg class="w-4 h-4 mr-3 text-surface-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
              </svg>
              {producto.nombre}
            </div>
          </button>
        {/each}
      {:else if searchQuery.length >= 2}
        <div class="px-4 py-3 text-center text-surface-500">
          <svg class="w-6 h-6 mx-auto mb-2 text-surface-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
          </svg>
          No se encontraron productos para "{searchQuery}"
        </div>
      {/if}
    </div>
  {/if}
</div>