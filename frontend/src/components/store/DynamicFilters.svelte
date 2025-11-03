<script lang="ts">
  import { createEventDispatcher } from 'svelte';
  import { writable } from 'svelte/store';
  import Card from '../ui/Card.svelte';
  import Button from '../ui/Button.svelte';
  import Badge from '../ui/Badge.svelte';

  export let categories: Array<{id: string, name: string, count: number}> = [];
  export let brands: Array<{id: string, name: string, count: number}> = [];
  export let priceRanges: Array<{id: string, label: string, min: number, max: number, count: number}> = [];
  export let features: Array<{id: string, name: string, count: number}> = [];
  export let products: Array<any> = []; // Array de productos para filtrar en tiempo real

  // Reactive filter state
  const selectedCategory = writable('');
  const selectedBrands = writable([]);
  const selectedPriceRange = writable('');
  const selectedFeatures = writable([]);
  const minPrice = writable(0);
  const maxPrice = writable(0);
  const sortBy = writable('relevance');
  const showOnSale = writable(false);
  const showInStock = writable(false);
  const showNew = writable(false);
  const searchQuery = writable('');

  // Filtered results store
  const filteredProducts = writable([]);
  const filterStats = writable({
    totalProducts: 0,
    activeFilters: 0,
    priceRange: { min: 0, max: 0 }
  });

  const dispatch = createEventDispatcher<{
    filtersChange: {
      products: any[];
      filters: any;
      stats: any;
    };
  }>();

  // Sort options
  const sortOptions = [
    { value: 'relevance', label: 'Más relevantes' },
    { value: 'price-asc', label: 'Precio: menor a mayor' },
    { value: 'price-desc', label: 'Precio: mayor a menor' },
    { value: 'name-asc', label: 'Nombre: A a Z' },
    { value: 'name-desc', label: 'Nombre: Z a A' },
    { value: 'rating', label: 'Mejor valorados' },
    { value: 'newest', label: 'Más nuevos' },
    { value: 'bestsellers', label: 'Más vendidos' }
  ];

  // Reactive filter computation
  $: {
    const filtered = applyFilters(products, {
      category: $selectedCategory,
      brands: $selectedBrands,
      priceRange: $selectedPriceRange,
      features: $selectedFeatures,
      minPrice: $minPrice,
      maxPrice: $maxPrice,
      sortBy: $sortBy,
      showOnSale: $showOnSale,
      showInStock: $showInStock,
      showNew: $showNew,
      searchQuery: $searchQuery
    });

    filteredProducts.set(filtered);

    const stats = calculateStats(filtered, {
      category: $selectedCategory,
      brands: $selectedBrands,
      priceRange: $selectedPriceRange,
      features: $selectedFeatures,
      minPrice: $minPrice,
      maxPrice: $maxPrice,
      showOnSale: $showOnSale,
      showInStock: $showInStock,
      showNew: $showNew,
      searchQuery: $searchQuery
    });

    filterStats.set(stats);

    // Emit change event
    dispatch('filtersChange', {
      products: filtered,
      filters: {
        category: $selectedCategory,
        brands: $selectedBrands,
        priceRange: $selectedPriceRange,
        features: $selectedFeatures,
        minPrice: $minPrice,
        maxPrice: $maxPrice,
        sortBy: $sortBy,
        showOnSale: $showOnSale,
        showInStock: $showInStock,
        showNew: $showNew,
        searchQuery: $searchQuery
      },
      stats
    });
  }

  function applyFilters(productList: any[], filters: any) {
    let result = [...productList];

    // Search query
    if (filters.searchQuery?.trim()) {
      const query = filters.searchQuery.toLowerCase();
      result = result.filter(product =>
        product.name.toLowerCase().includes(query) ||
        product.description.toLowerCase().includes(query) ||
        product.brand.toLowerCase().includes(query) ||
        product.category.toLowerCase().includes(query)
      );
    }

    // Category filter
    if (filters.category) {
      result = result.filter(product => product.category === filters.category);
    }

    // Brand filter
    if (filters.brands.length > 0) {
      result = result.filter(product =>
        filters.brands.some(brand => product.brand.toLowerCase() === brand.toLowerCase())
      );
    }

    // Price range filter
    if (filters.priceRange) {
      const range = priceRanges.find(r => r.id === filters.priceRange);
      if (range) {
        result = result.filter(product =>
          product.price >= range.min && product.price <= range.max
        );
      }
    }

    // Custom price filter
    if (filters.minPrice > 0) {
      result = result.filter(product => product.price >= filters.minPrice * 100);
    }
    if (filters.maxPrice > 0) {
      result = result.filter(product => product.price <= filters.maxPrice * 100);
    }

    // Quick filters
    if (filters.showOnSale) {
      result = result.filter(product => product.originalPrice);
    }
    if (filters.showInStock) {
      result = result.filter(product => product.inStock);
    }
    if (filters.showNew) {
      result = result.filter(product => product.isNew);
    }

    // Feature filters
    if (filters.features.length > 0) {
      // This would need product feature data
      // For now, we'll use some basic logic
      result = result.filter(product => {
        if (filters.features.includes('high-rated')) {
          return product.rating >= 4.5;
        }
        if (filters.features.includes('bestseller')) {
          return product.reviewCount > 100;
        }
        return true;
      });
    }

    // Sorting
    switch (filters.sortBy) {
      case 'price-asc':
        result.sort((a, b) => a.price - b.price);
        break;
      case 'price-desc':
        result.sort((a, b) => b.price - a.price);
        break;
      case 'name-asc':
        result.sort((a, b) => a.name.localeCompare(b.name));
        break;
      case 'name-desc':
        result.sort((a, b) => b.name.localeCompare(a.name));
        break;
      case 'rating':
        result.sort((a, b) => b.rating - a.rating);
        break;
      case 'newest':
        result.sort((a, b) => (b.isNew ? 1 : 0) - (a.isNew ? 1 : 0));
        break;
      case 'bestsellers':
        result.sort((a, b) => b.reviewCount - a.reviewCount);
        break;
      default: // relevance
        // Keep original order or implement relevance scoring
        break;
    }

    return result;
  }

  function calculateStats(filtered: any[], filters: any) {
    const activeFilters = [
      filters.category ? 1 : 0,
      filters.brands.length,
      filters.priceRange ? 1 : 0,
      filters.features.length,
      (filters.minPrice > 0 || filters.maxPrice > 0) ? 1 : 0,
      filters.showOnSale ? 1 : 0,
      filters.showInStock ? 1 : 0,
      filters.showNew ? 1 : 0,
      filters.searchQuery ? 1 : 0
    ].reduce((a, b) => a + b, 0);

    const prices = filtered.map(p => p.price);
    const priceRange = {
      min: prices.length > 0 ? Math.min(...prices) : 0,
      max: prices.length > 0 ? Math.max(...prices) : 0
    };

    return {
      totalProducts: filtered.length,
      activeFilters,
      priceRange
    };
  }

  function clearAllFilters() {
    selectedCategory.set('');
    selectedBrands.set([]);
    selectedPriceRange.set('');
    selectedFeatures.set([]);
    minPrice.set(0);
    maxPrice.set(0);
    showOnSale.set(false);
    showInStock.set(false);
    showNew.set(false);
    searchQuery.set('');
  }

  function toggleBrand(brandId: string) {
    selectedBrands.update(brands => {
      if (brands.includes(brandId)) {
        return brands.filter(id => id !== brandId);
      } else {
        return [...brands, brandId];
      }
    });
  }

  function toggleFeature(featureId: string) {
    selectedFeatures.update(features => {
      if (features.includes(featureId)) {
        return features.filter(id => id !== featureId);
      } else {
        return [...features, featureId];
      }
    });
  }

  // Update counts dynamically based on current filters
  $: updatedCategories = categories.map(cat => ({
    ...cat,
    count: products.filter(p => {
      // Apply all filters except category
      const tempFilters = {
        category: '', // Don't apply category filter for counting
        brands: $selectedBrands,
        priceRange: $selectedPriceRange,
        features: $selectedFeatures,
        minPrice: $minPrice,
        maxPrice: $maxPrice,
        showOnSale: $showOnSale,
        showInStock: $showInStock,
        showNew: $showNew,
        searchQuery: $searchQuery
      };
      const filtered = applyFilters(products, tempFilters);
      return filtered.filter(product => product.category === cat.id).length;
    }).length
  }));

  $: updatedBrands = brands.map(brand => ({
    ...brand,
    count: products.filter(p => {
      const tempFilters = {
        category: $selectedCategory,
        brands: [], // Don't apply brand filter for counting
        priceRange: $selectedPriceRange,
        features: $selectedFeatures,
        minPrice: $minPrice,
        maxPrice: $maxPrice,
        showOnSale: $showOnSale,
        showInStock: $showInStock,
        showNew: $showNew,
        searchQuery: $searchQuery
      };
      const filtered = applyFilters(products, tempFilters);
      return filtered.filter(product => product.brand.toLowerCase() === brand.id.toLowerCase()).length;
    }).length
  }));
</script>

<div class="space-y-6">
  <!-- Filter Header -->
  <div class="flex items-center justify-between">
    <div class="flex items-center space-x-3">
      <h2 class="text-lg font-semibold text-surface-900">Filtros</h2>
      {#if $filterStats.activeFilters > 0}
        <Badge variant="primary" size="sm">{$filterStats.activeFilters}</Badge>
      {/if}
    </div>

    <!-- Results summary -->
    <div class="text-sm text-surface-600">
      {$filterStats.totalProducts} producto{$filterStats.totalProducts !== 1 ? 's' : ''}
    </div>

    {#if $filterStats.activeFilters > 0}
      <Button variant="ghost" size="sm" on:click={clearAllFilters}>
        Limpiar todo
      </Button>
    {/if}
  </div>

  <!-- Search -->
  <Card padding="sm">
    <h3 class="font-medium text-surface-900 mb-3">Buscar</h3>
    <input
      type="text"
      placeholder="Buscar productos..."
      bind:value={$searchQuery}
      class="w-full px-3 py-2 border border-surface-300 rounded-md focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-primary-500"
    />
  </Card>

  <!-- Quick Filters -->
  <Card padding="sm">
    <h3 class="font-medium text-surface-900 mb-3">Filtros rápidos</h3>
    <div class="space-y-2">
      <label class="flex items-center">
        <input
          type="checkbox"
          bind:checked={$showOnSale}
          class="rounded border-surface-300 text-primary-600 focus:ring-primary-500"
        />
        <span class="ml-2 text-sm text-surface-700">En oferta</span>
      </label>

      <label class="flex items-center">
        <input
          type="checkbox"
          bind:checked={$showInStock}
          class="rounded border-surface-300 text-primary-600 focus:ring-primary-500"
        />
        <span class="ml-2 text-sm text-surface-700">En stock</span>
      </label>

      <label class="flex items-center">
        <input
          type="checkbox"
          bind:checked={$showNew}
          class="rounded border-surface-300 text-primary-600 focus:ring-primary-500"
        />
        <span class="ml-2 text-sm text-surface-700">Productos nuevos</span>
      </label>
    </div>
  </Card>

  <!-- Sort -->
  <Card padding="sm">
    <h3 class="font-medium text-surface-900 mb-3">Ordenar por</h3>
    <select
      bind:value={$sortBy}
      class="w-full border border-surface-300 rounded-md px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-primary-500"
    >
      {#each sortOptions as option}
        <option value={option.value}>{option.label}</option>
      {/each}
    </select>
  </Card>

  <!-- Categories -->
  {#if updatedCategories.length > 0}
    <Card padding="sm">
      <h3 class="font-medium text-surface-900 mb-3">Categorías</h3>
      <div class="space-y-2">
        <label class="flex items-center justify-between">
          <div class="flex items-center">
            <input
              type="radio"
              bind:group={$selectedCategory}
              value=""
              class="text-primary-600 focus:ring-primary-500"
            />
            <span class="ml-2 text-sm text-surface-700">Todas</span>
          </div>
        </label>

        {#each updatedCategories as category}
          <label class="flex items-center justify-between">
            <div class="flex items-center">
              <input
                type="radio"
                bind:group={$selectedCategory}
                value={category.id}
                class="text-primary-600 focus:ring-primary-500"
              />
              <span class="ml-2 text-sm text-surface-700">{category.name}</span>
            </div>
            <span class="text-xs text-surface-500 bg-surface-100 px-2 py-0.5 rounded-full">
              {category.count}
            </span>
          </label>
        {/each}
      </div>
    </Card>
  {/if}

  <!-- Brands -->
  {#if updatedBrands.length > 0}
    <Card padding="sm">
      <h3 class="font-medium text-surface-900 mb-3">Marcas</h3>
      <div class="space-y-2 max-h-48 overflow-y-auto">
        {#each updatedBrands as brand}
          <label class="flex items-center justify-between">
            <div class="flex items-center">
              <input
                type="checkbox"
                checked={$selectedBrands.includes(brand.id)}
                on:change={() => toggleBrand(brand.id)}
                class="rounded border-surface-300 text-primary-600 focus:ring-primary-500"
              />
              <span class="ml-2 text-sm text-surface-700">{brand.name}</span>
            </div>
            <span class="text-xs text-surface-500 bg-surface-100 px-2 py-0.5 rounded-full">
              {brand.count}
            </span>
          </label>
        {/each}
      </div>
    </Card>
  {/if}

  <!-- Price Range -->
  <Card padding="sm">
    <h3 class="font-medium text-surface-900 mb-3">Precio</h3>

    <!-- Predefined ranges -->
    {#if priceRanges.length > 0}
      <div class="space-y-2 mb-4">
        <label class="flex items-center justify-between">
          <div class="flex items-center">
            <input
              type="radio"
              bind:group={$selectedPriceRange}
              value=""
              class="text-primary-600 focus:ring-primary-500"
            />
            <span class="ml-2 text-sm text-surface-700">Cualquier precio</span>
          </div>
        </label>

        {#each priceRanges as range}
          <label class="flex items-center justify-between">
            <div class="flex items-center">
              <input
                type="radio"
                bind:group={$selectedPriceRange}
                value={range.id}
                class="text-primary-600 focus:ring-primary-500"
              />
              <span class="ml-2 text-sm text-surface-700">{range.label}</span>
            </div>
            <span class="text-xs text-surface-500 bg-surface-100 px-2 py-0.5 rounded-full">
              {range.count}
            </span>
          </label>
        {/each}
      </div>
    {/if}

    <!-- Custom price range -->
    <div class="border-t border-surface-200 pt-3">
      <p class="text-xs text-surface-600 mb-2">Precio personalizado (Q)</p>
      <div class="flex space-x-2">
        <input
          type="number"
          placeholder="Mín"
          bind:value={$minPrice}
          class="flex-1 border border-surface-300 rounded px-2 py-1 text-sm focus:outline-none focus:ring-1 focus:ring-primary-500"
        />
        <span class="text-surface-400 self-center">-</span>
        <input
          type="number"
          placeholder="Máx"
          bind:value={$maxPrice}
          class="flex-1 border border-surface-300 rounded px-2 py-1 text-sm focus:outline-none focus:ring-1 focus:ring-primary-500"
        />
      </div>

      <!-- Price range display -->
      {#if $filterStats.priceRange.min > 0}
        <div class="mt-2 text-xs text-surface-500">
          Rango disponible: Q{($filterStats.priceRange.min / 100).toLocaleString()} - Q{($filterStats.priceRange.max / 100).toLocaleString()}
        </div>
      {/if}
    </div>
  </Card>

  <!-- Features -->
  {#if features.length > 0}
    <Card padding="sm">
      <h3 class="font-medium text-surface-900 mb-3">Características</h3>
      <div class="space-y-2 max-h-48 overflow-y-auto">
        {#each features as feature}
          <label class="flex items-center justify-between">
            <div class="flex items-center">
              <input
                type="checkbox"
                checked={$selectedFeatures.includes(feature.id)}
                on:change={() => toggleFeature(feature.id)}
                class="rounded border-surface-300 text-primary-600 focus:ring-primary-500"
              />
              <span class="ml-2 text-sm text-surface-700">{feature.name}</span>
            </div>
            <span class="text-xs text-surface-500 bg-surface-100 px-2 py-0.5 rounded-full">
              {feature.count}
            </span>
          </label>
        {/each}
      </div>
    </Card>
  {/if}

  <!-- Active Filters Summary -->
  {#if $filterStats.activeFilters > 0}
    <Card padding="sm" variant="flat">
      <div class="flex items-center justify-between mb-2">
        <h3 class="font-medium text-surface-900 text-sm">Filtros activos</h3>
        <Button variant="ghost" size="sm" on:click={clearAllFilters}>
          Limpiar
        </Button>
      </div>

      <div class="flex flex-wrap gap-2">
        {#if $searchQuery}
          <Badge variant="outline" size="sm">Búsqueda: "{$searchQuery}"</Badge>
        {/if}
        {#if $selectedCategory}
          <Badge variant="outline" size="sm">
            {categories.find(c => c.id === $selectedCategory)?.name}
          </Badge>
        {/if}
        {#each $selectedBrands as brandId}
          <Badge variant="outline" size="sm">
            {brands.find(b => b.id === brandId)?.name}
          </Badge>
        {/each}
        {#if $selectedPriceRange}
          <Badge variant="outline" size="sm">
            {priceRanges.find(r => r.id === $selectedPriceRange)?.label}
          </Badge>
        {/if}
        {#if $showOnSale}
          <Badge variant="outline" size="sm">En oferta</Badge>
        {/if}
        {#if $showInStock}
          <Badge variant="outline" size="sm">En stock</Badge>
        {/if}
        {#if $showNew}
          <Badge variant="outline" size="sm">Nuevos</Badge>
        {/if}
      </div>
    </Card>
  {/if}
</div>

<!-- Usage Example:
<DynamicFilters
  {categories}
  {brands}
  {priceRanges}
  {features}
  {products}
  on:filtersChange={(e) => {
    filteredProducts = e.detail.products;
    filterStats = e.detail.stats;
  }}
/>
-->